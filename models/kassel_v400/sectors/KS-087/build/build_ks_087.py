#!/usr/bin/env python3
"""KS-087 — Oberzwehren Sued / Hannoversche Strasse (Cycle 2)

6 clean sub-block GLBs:
  1. ks087_west_rural    [4450, 4675, -2350, -1650] — meadow edge MASK hedgerows + dense native tree belts
  2. ks087_west_nord     [4675, 5020, -1890.5, -1650] — B17(11k), B20 Louis Scheuch, B25, B28 DEKRA
  3. ks087_west_sued     [4675, 5020, -2350, -1890.5] — B2, B6 Siemon, B7 Linss, B8, B10 Foerch, B22, B23, B27
  4. ks087_center_gewerbe[5020.5, 5260, -2350, -1850] — B15, B24 + yards/trailers
  5. ks087_joka_logistik [5260, 5780, -2350, -1850] — Jordan JOKA Kassel 21-edge hall + B12/B13 annexes,
                                                       rich roof HVAC/skylights, docks/canopies/aprons,
                                                       readable JOKA fascia signs, trailer/container yards
  6. ks087_north_handel  [5020.5, 5780, -1850, -1650] — B11, B18, B19, B26, B29 + Hannoversche/Stuttgarter
                                                       sidewalks, lamps, parking bays, NVV pylons/shelters, StVO signs, street trees
"""
import numpy as _np_preloaded  # Pre-load Blender's native numpy before ksh alters sys.path
import PIL as _pil_preloaded
import PIL.Image as _pil_image
import PIL.ImageDraw as _pil_draw
import PIL.ImageFont as _pil_font
import os
import sys
import math
import random

for p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk
from mapkit import MapScene
from mapkit import furniture_de
from mapkit import props as _mk_props

# Cycle 5/6: lean smooth-shaded wheel (8-seg tire bands, outer-only rim disc, single dark
# arch-backing quad instead of a 6-face box) cuts parked-car vertex bloat ~55-60% while
# keeping the rounded tire silhouette and visible alloy rim face on every parked car.
_ORIG_ADD_WHEEL = _mk_props._add_wheel


def _add_wheel_lean(scene, wx, wz, base_y, yaw_deg, lx, ly, lz_center, radius, width,
                    tire_mat="CarTireDE", rim_mat="CarRimDE", segs=10):
    # Cycle 6: 8-seg rounded tire (bottom vertex at 270 deg -> flush ground contact) +
    # lean 6-seg alloy rim & 3-spoke dark hub (cuts 21 verts/wheel vs Cycle 5, ~0.055 MiB in north_handel).
    segs = max(6, min(8, int(segs)))
    rim_segs = 6
    _xf = _mk_props._xform_point

    def to_loc(px, py, pz):
        return scene.to_local(*_xf(wx, wz, base_y, yaw_deg, px, py, pz))

    y_in = ly - width * 0.5
    y_out = ly + width * 0.5
    r_sh = radius * 0.90
    # Cycle 7: 3-ring / 2-band rounded tire profile (still 8-seg smooth silhouette,
    # keeps belly vertex flush at y_ground, saves 32 verts/wheel -> ~86 KiB across 21 cars)
    rings = [
        (y_in, r_sh),
        (y_in + width * 0.50, radius),
        (y_out, r_sh),
    ]
    ring_verts = []
    ring_pts = []
    for yy, rr in rings:
        rv, rp = [], []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            p = to_loc(lx + math.cos(ang) * rr, yy, lz_center + math.sin(ang) * rr)
            rp.append(p)
            rv.append(scene.mesh.add_vert(*p))
        ring_verts.append(rv)
        ring_pts.append(rp)
    for ri in range(len(rings) - 1):
        ra, rb = ring_verts[ri], ring_verts[ri + 1]
        for i in range(segs):
            jn = (i + 1) % segs
            scene.mesh.add_face((ra[i], rb[i], rb[jn], ra[jn]), tire_mat,
                                uvs=[(0, 0), (0.2, 0), (0.2, 0.4), (0, 0.4)], smooth=True)

    # Visible outward alloy rim disc only (inner rim disc is hidden inside wheel well -> skipped)
    out_sgn = 1.0 if ly >= 0.0 else -1.0
    yy = ly + out_sgn * (width * 0.5 - 0.015)
    c_loc = to_loc(lx, yy, lz_center)
    ref_in = to_loc(lx, ly, lz_center)
    rim_r = radius * 0.64
    # Only 3 hub spokes on lean rim (saves 36 verts/car while keeping visible alloy spokes)
    hub_r = radius * 0.24
    rim_pts = []
    hub_pts = []
    for i in range(rim_segs):
        ang = 2.0 * math.pi * i / rim_segs + math.pi / rim_segs
        rim_pts.append(to_loc(lx + math.cos(ang) * rim_r, yy, lz_center + math.sin(ang) * rim_r))
    n_spokes = 3
    for i in range(n_spokes):
        ang = 2.0 * math.pi * i / n_spokes
        hub_pts.append(to_loc(lx + math.cos(ang) * hub_r, yy + out_sgn * 0.012, lz_center + math.sin(ang) * hub_r))

    def emit_tri_oriented(pa, pb, pc, mat, uvf):
        cx = (pa[0] + pb[0] + pc[0]) / 3.0
        cy = (pa[1] + pb[1] + pc[1]) / 3.0
        cz = (pa[2] + pb[2] + pc[2]) / 3.0
        e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
        e2 = (pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * (cx - ref_in[0]) + ny * (cy - ref_in[1]) + nz * (cz - ref_in[2]) < 0.0:
            pb, pc = pc, pb
            uvf = [uvf[0], uvf[2], uvf[1]]
        idxs = [scene.mesh.add_vert(*pa), scene.mesh.add_vert(*pb), scene.mesh.add_vert(*pc)]
        scene.mesh.add_face(idxs, mat, uvs=uvf, smooth=False)

    for i in range(rim_segs):
        jn = (i + 1) % rim_segs
        emit_tri_oriented(c_loc, rim_pts[i], rim_pts[jn], rim_mat, [(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])
    for i in range(n_spokes):
        jn = (i + 1) % n_spokes
        emit_tri_oriented(c_loc, hub_pts[jn], hub_pts[i], "plinth_dark_de", [(0.5, 0.5), (1.0, 0.0), (0.0, 0.0)])

    # Single dark arch-backing quad behind the wheel face (replaces 24-vert 6-face inner box)
    y_back = ly + out_sgn * (width * 0.32)
    hw = radius * 1.04
    z0, z1 = 0.18, radius * 1.96
    p0 = to_loc(lx - hw, y_back, z0)
    p1 = to_loc(lx + hw, y_back, z0)
    p2 = to_loc(lx + hw, y_back, z1)
    p3 = to_loc(lx - hw, y_back, z1)
    q = [p0, p1, p2, p3]
    cx = sum(v[0] for v in q) * 0.25
    cy = sum(v[1] for v in q) * 0.25
    cz = sum(v[2] for v in q) * 0.25
    e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
    e2 = (q[3][0] - q[0][0], q[3][1] - q[0][1], q[3][2] - q[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * (cx - ref_in[0]) + ny * (cy - ref_in[1]) + nz * (cz - ref_in[2]) < 0.0:
        q = [q[0], q[3], q[2], q[1]]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in q], "plinth_dark_de",
                        uvs=[(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)], smooth=False)


_mk_props._add_wheel = _add_wheel_lean

# Cycle 7: lean recessed window emitter monkeypatch. Replaces mapkit's heavy 6-face boxes
# for every frame bar & mullion (24 verts per tiny bar) with crisp single-quad outward frame
# bars/mullions + 4 inward reveal jambs + 2-quad projecting sill, preserving true 3D recessed
# cavities and dark THA7 glazing while saving ~6,480 raw verts (~220 KiB in north_handel and
# similar headroom across all deep-window buildings in KS-087).
import mapkit.architecture as _mk_arch

def _emit_window_recessed_lean(scene, frame, u_center, y_bot, width, height,
                               recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
                               glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de"):
    if width < 0.15 or height < 0.15:
        return
    u0 = u_center - width * 0.5
    u1 = u_center + width * 0.5
    y0 = y_bot
    y1 = y_bot + height
    rec = float(recess)
    fw = 0.065
    efq = _mk_arch._emit_face_quad
    efpt = _mk_arch._face_pt

    # 1) Recessed glass pane at depth -rec
    efq(scene, frame, u0 + 0.02, u1 - 0.02, y0 + 0.02, y1 - 0.02, -rec,
        glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)

    # 2) 4 inward reveal jambs (from outer plane d=0.008 to back plane d=-rec)
    outer_d = 0.008
    inner_d = -rec
    c_loc = scene.to_local(*efpt(frame, u_center, 0.5 * (y0 + y1), -0.5 * rec))

    def emit_reveal(pa_w, pb_w, pc_w, pd_w):
        q = [scene.to_local(*p) for p in (pa_w, pb_w, pc_w, pd_w)]
        cx = sum(v[0] for v in q) * 0.25
        cy = sum(v[1] for v in q) * 0.25
        cz = sum(v[2] for v in q) * 0.25
        e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
        e2 = (q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * (c_loc[0] - cx) + ny * (c_loc[1] - cy) + nz * (c_loc[2] - cz) >= 0.0:
            pts = (q[0], q[1], q[2], q[3])
        else:
            pts = (q[0], q[3], q[2], q[1])
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, wall_mat,
                            uvs=[(0, 0), (rec * 0.6, 0), (rec * 0.6, 0.4), (0, 0.4)], smooth=False)

    emit_reveal(efpt(frame, u0, y0, outer_d), efpt(frame, u0, y1, outer_d),
                efpt(frame, u0, y1, inner_d), efpt(frame, u0, y0, inner_d))
    emit_reveal(efpt(frame, u1, y0, outer_d), efpt(frame, u1, y1, outer_d),
                efpt(frame, u1, y1, inner_d), efpt(frame, u1, y0, inner_d))
    emit_reveal(efpt(frame, u0, y0, outer_d), efpt(frame, u1, y0, outer_d),
                efpt(frame, u1, y0, inner_d), efpt(frame, u0, y0, inner_d))
    emit_reveal(efpt(frame, u0, y1, outer_d), efpt(frame, u1, y1, outer_d),
                efpt(frame, u1, y1, inner_d), efpt(frame, u0, y1, inner_d))

    # 3) Projecting sill (top face + front lip, 2 quads instead of 24-vert box)
    y_s1 = y0 + 0.015
    y_s0 = y0 - 0.055
    d_si = -rec * 0.7
    d_so = 0.14
    p_s0 = scene.to_local(*efpt(frame, u0 - 0.06, y_s1, d_si))
    p_s1 = scene.to_local(*efpt(frame, u1 + 0.06, y_s1, d_si))
    p_s2 = scene.to_local(*efpt(frame, u1 + 0.06, y_s1, d_so))
    p_s3 = scene.to_local(*efpt(frame, u0 - 0.06, y_s1, d_so))
    scene.mesh.add_quad_auto_uv(p_s0, p_s1, p_s2, p_s3, frame_mat, uv_scale=2.0, force_up=True)
    efq(scene, frame, u0 - 0.06, u1 + 0.06, y_s0, y_s1, d_so, frame_mat)

    # 4) Crisp 3D proud frame bars (4 outward quads around aperture)
    d_fr = 0.032
    efq(scene, frame, u0, u0 + fw, y0, y1, d_fr, frame_mat)
    efq(scene, frame, u1 - fw, u1, y0, y1, d_fr, frame_mat)
    efq(scene, frame, u0, u1, y1 - fw, y1, d_fr, frame_mat)
    efq(scene, frame, u0, u1, y0, y0 + fw, d_fr, frame_mat)

    # 5) Style-specific mullions / transoms
    inner_u0, inner_u1 = u0 + fw, u1 - fw
    inner_y0, inner_y1 = y0 + fw, y1 - fw
    iw = max(0.05, inner_u1 - inner_u0)
    ih = max(0.05, inner_y1 - inner_y0)
    mw = 0.048
    d_m = 0.036
    if style in ("casement_de", "raffstore_burgundy"):
        efq(scene, frame, u_center - mw * 0.5, u_center + mw * 0.5, inner_y0, inner_y1, d_m, frame_mat)
        if height > 1.55:
            y_tr = inner_y0 + ih * 0.78
            efq(scene, frame, inner_u0, inner_u1, y_tr - mw * 0.5, y_tr + mw * 0.5, d_m, frame_mat)
    elif style == "ribbon":
        n_mull = max(2, int(round(iw / 1.35)))
        for k in range(1, n_mull):
            um = inner_u0 + iw * k / n_mull
            efq(scene, frame, um - mw * 0.5, um + mw * 0.5, inner_y0, inner_y1, d_m, frame_mat)
        y_mid = 0.5 * (inner_y0 + inner_y1)
        efq(scene, frame, inner_u0, inner_u1, y_mid - mw * 0.5, y_mid + mw * 0.5, d_m, frame_mat)
    elif style == "curtain_wall":
        n_mull = max(2, int(round(iw / 1.10)))
        for k in range(1, n_mull):
            um = inner_u0 + iw * k / n_mull
            efq(scene, frame, um - mw * 0.45, um + mw * 0.45, inner_y0, inner_y1, d_m, frame_mat)
        for frac in (0.34, 0.68):
            yt = inner_y0 + ih * frac
            efq(scene, frame, inner_u0, inner_u1, yt - mw * 0.45, yt + mw * 0.45, d_m, frame_mat)
        efq(scene, frame, inner_u0, inner_u1, y0 + fw, y0 + min(0.38, ih * 0.22), -rec + 0.012, "SpandrelPanelDE")
    if style == "raffstore_burgundy":
        efq(scene, frame, u0 - 0.04, u1 + 0.04, y1, y1 + 0.22, 0.032, "RedSteelDE")
        slat_top = inner_y1 - 0.01
        slat_bot = inner_y1 - ih * 0.22
        efq(scene, frame, inner_u0, inner_u1, slat_bot, slat_top, -0.06, "RedSteelDE")

_mk_arch._emit_window_recessed = _emit_window_recessed_lean


def _add_hedge_lean(scene, pts_xz, height=1.15, width=0.80, style="privet_trimmed", seed=42):
    """Cycle 7: lean botanical alphaMode=MASK hedge (same organic silhouette as mapkit
    add_hedge), but tall wild hedgerows use 2 domed top-crown leaf cards (centered +/-0.26 w)
    instead of 3, reclaiming ~105 KiB in ks087_west_rural. Low sedge strips & trimmed privet
    keep the original 3-card top crown."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        raise ValueError("Hedge requires at least 2 polyline points")
    rng = random.Random(int(seed))
    height = float(height)
    width = float(width)
    is_wild = (style == "wild_shrub_slope")
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg_len = math.hypot(x1 - x0, z1 - z0)
        n_st = max(1, int(math.ceil(seg_len / 0.45)))
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            gy = float(scene.ground_y(wx, wz))
            samples.append((wx, wz, gy, x1 - x0, z1 - z0))
    if len(samples) < 2:
        return
    core_w = width * 0.52
    core_points = []
    for idx, (wx, wz, gy, tx, tz) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(len(samples) - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / tl, dx / tl
        h_scale = (0.88 + 0.18 * math.sin(idx * 0.55 + seed)) if is_wild else 0.94
        h_cur = height * h_scale
        hl = 0.5 * core_w
        y_bot = gy - 0.16
        y_top = gy + h_cur * 0.78
        core_points.append([
            (wx + nx * hl, y_bot, wz + nz * hl),
            (wx - nx * hl, y_bot, wz - nz * hl),
            (wx - nx * hl * 0.78, y_top, wz - nz * hl * 0.78),
            (wx + nx * hl * 0.78, y_top, wz + nz * hl * 0.78),
        ])
    inner_leaf_mat = "BotanicalLeafDarkDE"
    for i in range(len(core_points) - 1):
        a0, b0, c0, d0 = core_points[i]
        a1, b1, c1, d1 = core_points[i + 1]
        for pa0, pb0, pa1, pb1, sm in (
            (a0, d0, a1, d1, True),
            (b0, c0, b1, c1, True),
            (d0, c0, d1, c1, True),
        ):
            la0 = scene.to_local(*pa0); lb0 = scene.to_local(*pb0)
            la1 = scene.to_local(*pa1); lb1 = scene.to_local(*pb1)
            idxs = [scene.mesh.add_vert(*p) for p in (la0, la1, lb1, lb0)]
            scene.mesh.add_face(idxs, inner_leaf_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=sm)
    n_s = len(samples)
    lean_tall_wild = bool(is_wild and height >= 1.2)
    for idx, (wx, wz, gy, _, _) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        h_var = 1.0
        if is_wild:
            h_var = 0.78 + 0.42 * (0.5 + 0.5 * math.sin(idx * 0.62 + seed * 0.3)) + rng.uniform(-0.08, 0.10)
        h_cur = height * max(0.55, h_var)
        w_cur = width * (1.08 if is_wild else 1.0)
        card_sz = 0.48 if not is_wild else 0.56

        def emit_card(px, py, pz, yaw_rad, tilt_rad, size):
            cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
            ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
            u_vec = (cy * ct, sy * ct, st)
            v_vec = (-sy, cy, 0.0)
            v_vec = (v_vec[0], v_vec[1] * 0.92, 0.92)
            c_loc = scene.to_local(px, py, pz)
            mat_c = "BotanicalLeafMaskDE" if ((idx + int(yaw_rad * 10)) % 3 != 0) else "BotanicalLeafDarkDE"
            scene.add_foliage_card(c_loc, u_vec, v_vec, size * 0.55, size * 0.52, mat_name=mat_c)

        for side in (-1.0, 1.0):
            for tier in (0.28, 0.66, 0.94):
                lat = side * (0.5 * w_cur * (1.0 - 0.18 * max(0.0, tier - 0.7) / 0.3) + rng.uniform(-0.06, 0.08))
                y_cur = gy + h_cur * tier + rng.uniform(-0.05, 0.06)
                px = wx + nx * lat + ux * rng.uniform(-0.14, 0.14)
                pz = wz + nz * lat + uz * rng.uniform(-0.14, 0.14)
                yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.55, 0.55)
                tilt_c = rng.uniform(-0.36, 0.36)
                emit_card(px, y_cur, pz, yaw_c, tilt_c, card_sz * rng.uniform(0.86, 1.12))

        n_top = 2 if lean_tall_wild else (3 if w_cur >= 0.65 else 2)
        for kt in range(n_top):
            if n_top == 2:
                frac = -0.26 + 0.52 * kt
            else:
                frac = -0.32 + 0.64 * kt / max(1, n_top - 1)
            lat = frac * w_cur
            dome = -0.14 * (frac * 2.0) ** 2
            px = wx + nx * lat + ux * rng.uniform(-0.16, 0.16)
            pz = wz + nz * lat + uz * rng.uniform(-0.16, 0.16)
            y_cur = gy + h_cur + dome + rng.uniform(-0.04, 0.06)
            yaw_c = rng.uniform(0, math.tau)
            tilt_c = math.pi * 0.5 + rng.uniform(-0.55, 0.55)
            emit_card(px, y_cur, pz, yaw_c, tilt_c, card_sz * rng.uniform(0.90, 1.15))

        if idx in (0, n_s - 1):
            sgn = -1.0 if idx == 0 else 1.0
            for iw in (-0.28, 0.0, 0.28):
                for ih in (0.30, 0.70, 1.0):
                    ex = wx + ux * sgn * rng.uniform(0.02, 0.16) + nx * iw * w_cur
                    ez = wz + uz * sgn * rng.uniform(0.02, 0.16) + nz * iw * w_cur
                    ey = gy + h_cur * ih + rng.uniform(-0.04, 0.05)
                    yaw_c = math.atan2(-uz * sgn, ux * sgn) + rng.uniform(-0.5, 0.5)
                    emit_card(ex, ey, ez, yaw_c, rng.uniform(-0.35, 0.35), card_sz * rng.uniform(0.85, 1.05))


MapScene.add_hedge = _add_hedge_lean

SECTOR_ID = "KS-087"
SECTOR_BBOX = [4450.0, 5800.0, -2350.0, -1650.0]
DRY_RUN = os.environ.get("KS087_DRY_RUN", "") == "1"
TILES = [(408, 395), (408, 396), (409, 395), (409, 396), (410, 395), (410, 396), (411, 395), (411, 396)]

# Global tree registry shared across sub-blocks so spacing >= 7.5 m is guaranteed every run
GLOBAL_TREES: list[tuple[float, float]] = []


# ==============================================================================
# Geometry / polygon helpers
# ==============================================================================
def clean_poly(poly, eps_dup=0.25, collin_eps=0.9995):
    pts = []
    for x, z in poly:
        x, z = float(x), float(z)
        if not pts or math.hypot(x - pts[-1][0], z - pts[-1][1]) > eps_dup:
            pts.append((x, z))
    if len(pts) >= 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= eps_dup:
        pts.pop()
    out = []
    n = len(pts)
    for i in range(n):
        a = pts[(i - 1) % n]
        b = pts[i]
        c = pts[(i + 1) % n]
        v1 = (b[0] - a[0], b[1] - a[1])
        v2 = (c[0] - b[0], c[1] - b[1])
        l1 = math.hypot(*v1)
        l2 = math.hypot(*v2)
        if l1 < 1e-4 or l2 < 1e-4:
            continue
        if (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2) < collin_eps:
            out.append(b)
    return out


def clip_poly_zmax(poly, zmax):
    # Strip duplicate closing vertex first
    pts = []
    for x, z in poly:
        x, z = float(x), float(z)
        if not pts or math.hypot(x - pts[-1][0], z - pts[-1][1]) > 0.25:
            pts.append((x, z))
    if len(pts) >= 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 0.25:
        pts.pop()
    out = []
    n = len(pts)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        ina = a[1] <= zmax
        inb = b[1] <= zmax
        if ina:
            out.append(a)
        if ina != inb:
            t = (zmax - a[1]) / (b[1] - a[1])
            out.append((a[0] + (b[0] - a[0]) * t, zmax))
    return clean_poly(out)


def poly_contains(poly, x, z):
    n = len(poly)
    c = False
    for k in range(n):
        x1, z1 = poly[k]
        x2, z2 = poly[(k + 1) % n]
        if ((z1 > z) != (z2 > z)) and (x < (x2 - x1) * (z - z1) / (z2 - z1 + 1e-12) + x1):
            c = not c
    return c


def poly_inset_ok(poly, x, z, margin):
    if not poly_contains(poly, x, z):
        return False
    n = len(poly)
    for k in range(n):
        ax, az = poly[k]
        bx, bz = poly[(k + 1) % n]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 1e-6:
            continue
        dist = abs((x - ax) * dz - (z - az) * dx) / L
        if dist < margin:
            return False
    return True


def face_pt(fr, u, y, out_d=0.0):
    return (
        fr["p0"][0] + fr["ux"] * u + fr["nx"] * out_d,
        float(y),
        fr["p0"][1] + fr["uz"] * u + fr["nz"] * out_d,
    )


def emit_face_quad(sc, fr, u0, u1, y0, y1, out_d, mat_name, uv_rect=None, uv_scale=2.0):
    p_bl = sc.to_local(*face_pt(fr, u0, y0, out_d))
    p_br = sc.to_local(*face_pt(fr, u1, y0, out_d))
    p_tr = sc.to_local(*face_pt(fr, u1, y1, out_d))
    p_tl = sc.to_local(*face_pt(fr, u0, y1, out_d))
    onx = fr["nx"]
    ony = -fr["nz"]
    e1 = (p_br[0] - p_bl[0], p_br[1] - p_bl[1], p_br[2] - p_bl[2])
    e2 = (p_tl[0] - p_bl[0], p_tl[1] - p_bl[1], p_tl[2] - p_bl[2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    if uv_rect is None:
        u0v, v0v, u1v, v1v = 0.0, 0.0, (u1 - u0) / uv_scale, (y1 - y0) / uv_scale
    else:
        u0v, v0v, u1v, v1v = uv_rect
    uvs = [(u0v, v0v), (u1v, v0v), (u1v, v1v), (u0v, v1v)]
    if fnx * onx + fny * ony >= 0.0:
        pts = (p_bl, p_br, p_tr, p_tl)
    else:
        pts = (p_bl, p_tl, p_tr, p_br)
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat_name, uvs=uvs, smooth=False)


def emit_face_box(sc, fr, u0, u1, y0, y1, d0, d1, mat_name):
    """Projecting/recessed box attached to a face frame (out_d in [d0,d1])."""
    # 6 faces: outer, inner, left, right, top, bottom; quads oriented outward
    c_out = 0.5 * (d0 + d1)
    # outer & inner planes along normal
    def quad4(p0, p1, p2, p3, ref_pt):
        q = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
        cx = sum(v[0] for v in q) * 0.25
        cy = sum(v[1] for v in q) * 0.25
        cz = sum(v[2] for v in q) * 0.25
        e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
        e2 = (q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        ref_l = sc.to_local(*ref_pt)
        if nx * (ref_l[0] - cx) + ny * (ref_l[1] - cy) + nz * (ref_l[2] - cz) < 0.0:
            q = [q[0], q[3], q[2], q[1]]
        idxs = [sc.mesh.add_vert(*p) for p in q]
        sc.mesh.add_face(idxs, mat_name, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    p_u0d0_0 = face_pt(fr, u0, y0, d0)
    p_u1d0_0 = face_pt(fr, u1, y0, d0)
    p_u1d0_1 = face_pt(fr, u1, y1, d0)
    p_u0d0_1 = face_pt(fr, u0, y1, d0)
    p_u0d1_0 = face_pt(fr, u0, y0, d1)
    p_u1d1_0 = face_pt(fr, u1, y0, d1)
    p_u1d1_1 = face_pt(fr, u1, y1, d1)
    p_u0d1_1 = face_pt(fr, u0, y1, d1)
    # outer face at d1 (ref inside at d0)
    ref_in = face_pt(fr, 0.5 * (u0 + u1), 0.5 * (y0 + y1), d0)
    quad4(p_u0d1_0, p_u1d1_0, p_u1d1_1, p_u0d1_1, ref_in)
    # inner face at d0 (ref outside at d1)
    ref_out = face_pt(fr, 0.5 * (u0 + u1), 0.5 * (y0 + y1), d1)
    quad4(p_u0d0_0, p_u1d0_0, p_u1d0_1, p_u0d0_1, ref_out)
    # left side u0 (ref inside at u1)
    ref_u1 = face_pt(fr, u1, 0.5 * (y0 + y1), c_out)
    quad4(p_u0d0_0, p_u0d1_0, p_u0d1_1, p_u0d0_1, ref_u1)
    # right side u1
    ref_u0 = face_pt(fr, u0, 0.5 * (y0 + y1), c_out)
    quad4(p_u1d0_0, p_u1d1_0, p_u1d1_1, p_u1d0_1, ref_u0)
    # top y1 (ref below at y0)
    ref_y0 = face_pt(fr, 0.5 * (u0 + u1), y0, c_out)
    quad4(p_u0d0_1, p_u1d0_1, p_u1d1_1, p_u0d1_1, ref_y0)
    # bottom y0 (ref above at y1)
    ref_y1 = face_pt(fr, 0.5 * (u0 + u1), y1, c_out)
    quad4(p_u0d0_0, p_u1d0_0, p_u1d1_0, p_u0d1_0, ref_y1)


def emit_oriented_box(sc, cx, cz, yaw_rad, ou, ov, y0, y1, L, W, mat_name, skip_bottom=False):
    """Oriented box in world XZ: u-axis along (cos yaw, sin yaw) in (x,z), v-axis perpendicular."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    ux, uz = ca, sa
    vx, vz = -sa, ca

    def wpt(u, v, y):
        return (cx + ux * u + vx * v, y, cz + uz * u + vz * v)

    hl, hw = 0.5 * L, 0.5 * W
    c = [wpt(ou - hl, ov - hw, y0), wpt(ou + hl, ov - hw, y0), wpt(ou + hl, ov + hw, y0), wpt(ou - hl, ov + hw, y0),
         wpt(ou - hl, ov - hw, y1), wpt(ou + hl, ov - hw, y1), wpt(ou + hl, ov + hw, y1), wpt(ou - hl, ov + hw, y1)]
    center = wpt(ou, ov, 0.5 * (y0 + y1))
    center_l = sc.to_local(*center)

    def quad4(p0, p1, p2, p3):
        q = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
        cxq = sum(v[0] for v in q) * 0.25
        cyq = sum(v[1] for v in q) * 0.25
        czq = sum(v[2] for v in q) * 0.25
        e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
        e2 = (q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * (center_l[0] - cxq) + ny * (center_l[1] - cyq) + nz * (center_l[2] - czq) < 0.0:
            q = [q[0], q[3], q[2], q[1]]
        # metric UVs
        inv = 0.5
        idxs = [sc.mesh.add_vert(*p) for p in q]
        sc.mesh.add_face(idxs, mat_name, uvs=[(0, 0), (L * inv, 0), (L * inv, (y1 - y0) * inv), (0, (y1 - y0) * inv)], smooth=False)

    # top, bottom, 4 sides
    quad4(c[4], c[5], c[6], c[7])
    if not skip_bottom:
        quad4(c[0], c[1], c[2], c[3])
    quad4(c[0], c[1], c[5], c4_top := c[4]) if False else None
    quad4(c[0], c[1], c[5], c[4])
    quad4(c[2], c[3], c[7], c[6])
    quad4(c[1], c[2], c[6], c[5])
    quad4(c[3], c[0], c[4], c[7])


def emit_bar_between(sc, pa, pb, w, d, mat_name, ref=(0.0, 1.0, 0.0), end_scale=1.0,
                     cap_a=False, cap_b=False):
    """Cycle 8: lean 4-sided rectangular strut/rail/prism between two world points pa->pb.
    w spans the in-plane perpendicular (cross(a, ref)) and d spans depth (cross(a, e1)).
    end_scale tapers the cross-section at pb (used for weathered rail noses & beveled caps)."""
    ax_, ay_, az_ = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
    L = math.sqrt(ax_ * ax_ + ay_ * ay_ + az_ * az_)
    if L < 1e-4:
        return
    a = (ax_ / L, ay_ / L, az_ / L)
    rx, ry, rz = float(ref[0]), float(ref[1]), float(ref[2])
    rl = math.sqrt(rx * rx + ry * ry + rz * rz)
    if rl < 1e-6:
        rx, ry, rz = 0.0, 1.0, 0.0
    else:
        rx, ry, rz = rx / rl, ry / rl, rz / rl
    if abs(a[0] * rx + a[1] * ry + a[2] * rz) > 0.97:
        rx, ry, rz = (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 0.0, 1.0)
    e1x = a[1] * rz - a[2] * ry
    e1y = a[2] * rx - a[0] * rz
    e1z = a[0] * ry - a[1] * rx
    e1l = math.sqrt(e1x * e1x + e1y * e1y + e1z * e1z)
    if e1l < 1e-6:
        return
    e1x, e1y, e1z = e1x / e1l, e1y / e1l, e1z / e1l
    e2x = a[1] * e1z - a[2] * e1y
    e2y = a[2] * e1x - a[0] * e1z
    e2z = a[0] * e1y - a[1] * e1x
    hw0, hd0 = w * 0.5, d * 0.5
    hw1, hd1 = hw0 * end_scale, hd0 * end_scale

    def ring(px, py, pz, hwv, hdv):
        return [
            (px + e1x * hwv + e2x * hdv, py + e1y * hwv + e2y * hdv, pz + e1z * hwv + e2z * hdv),
            (px - e1x * hwv + e2x * hdv, py - e1y * hwv + e2y * hdv, pz - e1z * hwv + e2z * hdv),
            (px - e1x * hwv - e2x * hdv, py - e1y * hwv - e2y * hdv, pz - e1z * hwv - e2z * hdv),
            (px + e1x * hwv - e2x * hdv, py + e1y * hwv - e2y * hdv, pz + e1z * hwv - e2z * hdv),
        ]

    ra = ring(pa[0], pa[1], pa[2], hw0, hd0)
    rb = ring(pb[0], pb[1], pb[2], hw1, hd1)
    center = (0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1]), 0.5 * (pa[2] + pb[2]))
    cl = sc.to_local(*center)

    def quad4(p0, p1, p2, p3):
        q = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
        cxq = sum(v[0] for v in q) * 0.25
        cyq = sum(v[1] for v in q) * 0.25
        czq = sum(v[2] for v in q) * 0.25
        e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
        e2 = (q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * (cl[0] - cxq) + ny * (cl[1] - cyq) + nz * (cl[2] - czq) < 0.0:
            q = [q[0], q[3], q[2], q[1]]
        idxs = [sc.mesh.add_vert(*p) for p in q]
        sc.mesh.add_face(idxs, mat_name, uvs=[(0, 0), (L, 0), (L, 0.18), (0, 0.18)], smooth=False)

    for i in range(4):
        j = (i + 1) % 4
        quad4(ra[i], ra[j], rb[j], rb[i])
    if cap_a:
        quad4(ra[3], ra[2], ra[1], ra[0])
    if cap_b:
        quad4(rb[0], rb[1], rb[2], rb[3])


def register_mats(sc):
    for mname, col, rough, met in (
        ("IndCorrGrey087", (0.50, 0.52, 0.54), 0.55, 0.30),
        ("IndDockDark087", (0.12, 0.13, 0.15), 0.70, 0.20),
        ("IndHVAC087", (0.64, 0.66, 0.68), 0.50, 0.38),
        ("IndSkylight087", (0.55, 0.64, 0.72), 0.25, 0.10),
        ("IndSignNavy087", (0.03, 0.09, 0.26), 0.45, 0.10),
        ("IndSignYellow087", (0.78, 0.58, 0.06), 0.55, 0.10),
        ("IndTrailerWhite087", (0.78, 0.80, 0.82), 0.45, 0.15),
        ("IndContBlue087", (0.06, 0.18, 0.36), 0.55, 0.25),
        ("IndContRed087", (0.42, 0.09, 0.07), 0.55, 0.25),
        ("IndWood087", (0.16, 0.11, 0.06), 0.85, 0.0),
        ("IndSwaleGrass087", (0.20, 0.26, 0.12), 0.94, 0.0),
        ("IndSwaleBed087", (0.13, 0.16, 0.10), 0.96, 0.0),
        ("IndBollardGalv087", (0.52, 0.55, 0.58), 0.42, 0.72),
        ("RM_ZebraStripeDE", (0.88, 0.88, 0.86), 0.72, 0.0),
        ("RM_CycleRedDE", (0.40, 0.09, 0.08), 0.76, 0.0),
        ("RM_ParkingLineDE", (0.88, 0.88, 0.86), 0.72, 0.0),
        ("RM_LoadingArrowDE", (0.90, 0.88, 0.80), 0.72, 0.0),
        ("IndWalkway087", (0.22, 0.25, 0.28), 0.65, 0.45),
        ("IndAwningRed087", (0.42, 0.09, 0.08), 0.72, 0.02),
        ("IndAwningNavy087", (0.05, 0.14, 0.30), 0.72, 0.02),
        ("IndCabinetGrey087", (0.40, 0.43, 0.42), 0.62, 0.25),
        ("IndTelekomMagenta087", (0.72, 0.04, 0.38), 0.56, 0.05),
        ("IndApronSlab087", (0.64, 0.65, 0.64), 0.86, 0.02),
        ("FurnDE_CabinetVent087", (0.16, 0.18, 0.19), 0.60, 0.35),
        ("IndSignBlue087", (0.04, 0.22, 0.54), 0.44, 0.06),
        # Cycle 7 additions
        ("IndMossBasalt087", (0.15, 0.17, 0.13), 0.92, 0.02),
        ("IndForkliftYellow087", (0.82, 0.52, 0.04), 0.50, 0.15),
        ("IndCartRed087", (0.62, 0.10, 0.08), 0.66, 0.02),
        ("IndBinDark087", (0.10, 0.12, 0.14), 0.62, 0.35),
        ("IndCardboard087", (0.50, 0.37, 0.23), 0.82, 0.0),
        ("RM_LoadingYellow087", (0.90, 0.70, 0.05), 0.72, 0.0),
        # Cycle 8: weathered silver-brown timber for culvert post-top bevels & rail-end noses
        ("IndWoodWeathered087", (0.27, 0.22, 0.16), 0.90, 0.0),
    ):
        sc.mat_bank.register_solid_mat(mname, col, roughness=rough, metallic=met, spec=0.35)
    # Cycle 7: north_handel texture budget trim (256px secondary paving/concrete/plaster maps) to free
    # ~320 KiB for populated extra bays, cart corrals, bike racks, bins, cabinets & grates while
    # holding ks087_north_handel.glb <= 2.12 MiB. Plaster grey (primary street facades) & paver blocks stay 512.
    if sc.name == "ks087_north_handel":
        for _tn in ("cobble_cool_de", "block_warm_de", "granite_de", "concrete_conc",
                    "plaster_cream_de", "plaster_warm_de"):
            if _tn in sc.mat_bank._tex_specs:
                sc.mat_bank._tex_specs[_tn]["max_dim"] = 256
        # Cycle 10: reclaim ~30 KiB for the swale bollards by trimming the 18-tri cobble strip to 128px
        # and the concrete-block paver maps to 256px, while keeping 512px plaster_grey (street facades).
        if "cobble_cool_de" in sc.mat_bank._tex_specs:
            sc.mat_bank._tex_specs["cobble_cool_de"]["max_dim"] = 128
        if "concrete_block_de" in sc.mat_bank._tex_specs:
            sc.mat_bank._tex_specs["concrete_block_de"]["max_dim"] = 256
    if sc.name == "ks087_west_rural":
        # Cycle 7: 256px concrete headwall maps free ~95 KiB so west_rural holds <=2.12 MiB
        # at high JPEG quality while keeping the 512px alpha-mode leaf-mask PNG untouched.
        if "concrete_conc" in sc.mat_bank._tex_specs:
            sc.mat_bank._tex_specs["concrete_conc"]["max_dim"] = 256


# ------------------------------------------------------------------------------
# Cycle 3 helpers: textured MASK chain-link mesh, parcel fences, bollard lines,
# flush RM_* crosswalks, parked-car bay populate, rural swale strip.
# ------------------------------------------------------------------------------
_CL_CHAINLINK_PATH = None


def _ensure_chainlink_mat(sc):
    """Generate a baseline RGBA diamond chain-link PNG once and register via furniture_de."""
    global _CL_CHAINLINK_PATH
    if _CL_CHAINLINK_PATH is None or not os.path.exists(_CL_CHAINLINK_PATH):
        cache_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache")
        os.makedirs(cache_dir, exist_ok=True)
        path = os.path.join(cache_dir, "ks087_chainlink_mask.png")
        S = 256
        im = _pil_image.new("RGBA", (S, S), (0, 0, 0, 0))
        dr = _pil_draw.Draw(im)
        step = 16
        col = (158, 166, 172, 255)
        for k in range(-S, 2 * S, step):
            dr.line([(k, 0), (k + S, S)], fill=col, width=3)
            dr.line([(k, 0), (k - S, S)], fill=col, width=3)
        # thicker top/bottom selvedge wires tying panels to rails
        dr.line([(0, 0), (S, 0)], fill=(140, 148, 154, 255), width=4)
        dr.line([(0, S - 1), (S, S - 1)], fill=(140, 148, 154, 255), width=4)
        im.save(path, format="PNG", optimize=True)
        _CL_CHAINLINK_PATH = path
    furniture_de._ensure_all_furnde_textures()
    furniture_de._TEX_MAT_DEFS["ChainLinkMaskDE"] = (_CL_CHAINLINK_PATH, 0.42, 0.62, 0.30, True, "mask")
    furniture_de._bind_furniture_materials(sc)


def _seg_blocked(sc, ax, az, bx, bz, pad=0.55, coll_pad=0.35, extra_boxes=()):
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 1e-4:
        return True
    nx, nz = -dz / L, dx / L
    n = max(2, int(L / 0.75))
    for k in range(n + 1):
        t = k / float(n)
        cx, cz = ax + dx * t, az + dz * t
        for lat in (-pad, 0.0, pad):
            px, pz = cx + nx * lat, cz + nz * lat
            if px < SECTOR_BBOX[0] + 1.0 or px > SECTOR_BBOX[1] - 1.0:
                return True
            if pz < SECTOR_BBOX[2] + 1.0 or pz > SECTOR_BBOX[3] - 1.0:
                return True
            if sc.is_asphalt(px, pz):
                return True
            for t_inst in sc.tree_instances:
                if math.hypot(px - t_inst["x"], pz - t_inst["z"]) < 1.1:
                    return True
            for c in sc.collision_boxes:
                if _pt_in_coll(c, px, pz, coll_pad):
                    return True
            for (ex0, ex1, ez0, ez1) in extra_boxes:
                if ex0 - pad <= px <= ex1 + pad and ez0 - pad <= pz <= ez1 + pad:
                    return True
    return False


def _pt_in_coll(c, x, z, pad=0.0):
    rad = math.radians(c["yawDeg"])
    ca, sa = math.cos(rad), math.sin(rad)
    dx, dz = x - c["cx"], z - c["cz"]
    u = dx * ca + dz * sa
    v = -dx * sa + dz * ca
    return abs(u) <= c["length"] * 0.5 + pad and abs(v) <= c["width"] * 0.5 + pad


def _emit_vert_cyl(sc, cx, cz, y_bot, y_top, R, mat, segs=8, uv_v=1.0, cap=True, square=False):
    """Outward-wound low-poly cylinder/box (local Z up), buried bottom, optional top cap. square=True -> 4-sided box (20 verts)."""
    if square:
        ca, sa = R * 0.7071, R * 0.7071
        corners = [(cx + ca, cz + sa), (cx - ca, cz + sa), (cx - ca, cz - sa), (cx + ca, cz - sa)]
        rb = [sc.to_local(px, y_bot, pz) for px, pz in corners]
        rt = [sc.to_local(px, y_top, pz) for px, pz in corners]
        idx_b = [sc.mesh.add_vert(*p) for p in rb]
        idx_t = [sc.mesh.add_vert(*p) for p in rt]
        c_mid = sc.to_local(cx, 0.5 * (y_bot + y_top), cz)
        for vv in range(4):
            v2 = (vv + 1) % 4
            q = [idx_b[vv], idx_b[v2], idx_t[v2], idx_t[vv]]
            qpts = [rb[vv], rb[v2], rt[v2], rt[vv]]
            fc = [sum(p[i] for p in qpts) * 0.25 for i in range(3)]
            e1 = [qpts[1][i] - qpts[0][i] for i in range(3)]
            e2 = [qpts[3][i] - qpts[0][i] for i in range(3)]
            fn = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
            radial = [fc[0] - c_mid[0], fc[1] - c_mid[1], fc[2] - c_mid[2]]
            if fn[0] * radial[0] + fn[1] * radial[1] + fn[2] * radial[2] < 0.0:
                q = [q[0], q[3], q[2], q[1]]
            sc.mesh.add_face(q, mat, uvs=[(0, 0), (0.14, 0), (0.14, uv_v), (0, uv_v)], smooth=False)
        if cap:
            tq = [idx_t[0], idx_t[1], idx_t[2], idx_t[3]]
            tpts = [rt[0], rt[1], rt[2], rt[3]]
            e1 = [tpts[1][i] - tpts[0][i] for i in range(3)]
            e2 = [tpts[2][i] - tpts[0][i] for i in range(3)]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            if ny_ < 0.0:
                tq = [tq[0], tq[3], tq[2], tq[1]]
            sc.mesh.add_face(tq, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        return
    rings_b, rings_t = [], []
    for vv in range(segs):
        aa = vv * 2.0 * math.pi / segs
        wa, wz_ = cx + math.cos(aa) * R, cz + math.sin(aa) * R
        rings_b.append(sc.to_local(wa, y_bot, wz_))
        rings_t.append(sc.to_local(wa, y_top, wz_))
    c_mid = sc.to_local(cx, 0.5 * (y_bot + y_top), cz)
    idx_b = [sc.mesh.add_vert(*p) for p in rings_b]
    idx_t = [sc.mesh.add_vert(*p) for p in rings_t]
    for vv in range(segs):
        v2 = (vv + 1) % segs
        q = [idx_b[vv], idx_b[v2], idx_t[v2], idx_t[vv]]
        qpts = [rings_b[vv], rings_b[v2], rings_t[v2], rings_t[vv]]
        fc = [sum(p[i] for p in qpts) * 0.25 for i in range(3)]
        e1 = [qpts[1][i] - qpts[0][i] for i in range(3)]
        e2 = [qpts[3][i] - qpts[0][i] for i in range(3)]
        fn = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
        radial = [fc[0] - c_mid[0], fc[1] - c_mid[1], fc[2] - c_mid[2]]
        if fn[0] * radial[0] + fn[1] * radial[1] + fn[2] * radial[2] < 0.0:
            q = [q[0], q[3], q[2], q[1]]
        sc.mesh.add_face(q, mat, uvs=[(0, 0), (0.14, 0), (0.14, uv_v), (0, uv_v)], smooth=True)
    if cap:
        cap_local = sc.to_local(cx, y_top + 0.035, cz)
        ci = sc.mesh.add_vert(*cap_local)
        for vv in range(segs):
            v2 = (vv + 1) % segs
            tri = [ci, idx_t[vv], idx_t[v2]]
            pts = [cap_local, rings_t[vv], rings_t[v2]]
            e1 = [pts[1][i] - pts[0][i] for i in range(3)]
            e2 = [pts[2][i] - pts[0][i] for i in range(3)]
            fn = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
            if fn[2] < 0.0:
                tri = [tri[0], tri[2], tri[1]]
            sc.mesh.add_face(tri, mat, uvs=[(0, 0), (0.1, 0), (0.1, 0.1)], smooth=False)


def add_chainlink_fence(sc, pts_xz, height=1.85, post_step=3.0, mat="ChainLinkMaskDE", rail_mat="GalvSteelDE", post_mat="GalvSteelDE"):
    """Galvanized chain-link parcel fence along polyline: buried posts, top/bottom rails, MASK diamond-mesh panels.
    Automatically skips blocked segments (asphalt/collision boxes) so road_hits == 0."""
    _ensure_chainlink_mat(sc)
    panels = 0
    posts_total = 0
    for si in range(len(pts_xz) - 1):
        ax, az = float(pts_xz[si][0]), float(pts_xz[si][1])
        bx, bz = float(pts_xz[si + 1][0]), float(pts_xz[si + 1][1])
        L_full = math.hypot(bx - ax, bz - az)
        if L_full < 1.0:
            continue
        ux, uz = (bx - ax) / L_full, (bz - az) / L_full
        n_pan = max(1, int(round(L_full / post_step)))
        pan_len = L_full / n_pan
        nx, nz = -uz, ux
        ok_flags = []
        for k in range(n_pan):
            x0, z0 = ax + ux * pan_len * k, az + uz * pan_len * k
            x1, z1 = ax + ux * pan_len * (k + 1), az + uz * pan_len * (k + 1)
            ok_flags.append(not _seg_blocked(sc, x0, z0, x1, z1, pad=0.42, coll_pad=0.20))
        k = 0
        while k < n_pan:
            if not ok_flags[k]:
                k += 1
                continue
            k0 = k
            while k < n_pan and ok_flags[k]:
                k += 1
            k1 = k
            for pk in range(k0, k1 + 1):
                px = ax + ux * pan_len * pk
                pz = az + uz * pan_len * pk
                gy = float(sc.ground_y(px, pz))
                _emit_vert_cyl(sc, px, pz, gy - 0.42, gy + height + 0.06, 0.042, post_mat, segs=8, uv_v=height, square=True)
                posts_total += 1
            for pk in range(k0, k1):
                x0, z0 = ax + ux * pan_len * pk, az + uz * pan_len * pk
                x1, z1 = ax + ux * pan_len * (pk + 1), az + uz * pan_len * (pk + 1)
                g0 = float(sc.ground_y(x0, z0))
                g1 = float(sc.ground_y(x1, z1))
                m_bot0, m_bot1 = g0 + 0.14, g1 + 0.14
                m_top0, m_top1 = g0 + height - 0.04, g1 + height - 0.04
                u_tile = pan_len / 0.95
                v_tile = (height - 0.18) / 0.95
                p00 = sc.to_local(x0, m_bot0, z0)
                p10 = sc.to_local(x1, m_bot1, z1)
                p11 = sc.to_local(x1, m_top1, z1)
                p01 = sc.to_local(x0, m_top0, z0)
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p00, p10, p11, p01)], mat,
                                 uvs=[(0.0, 0.0), (u_tile, 0.0), (u_tile, v_tile), (0.0, v_tile)], smooth=False)
                # top galvanized horizontal rail bar as a single low-vertex upward quad (visible from street & aerial)
                yr = height + 0.025
                hw_r = 0.038
                xa0, za0 = x0 - ux * 0.03, z0 - uz * 0.03
                xa1, za1 = x1 + ux * 0.03, z1 + uz * 0.03
                y0_r, y1_r = g0 + yr, g1 + yr
                pts = [(xa0 - nx * hw_r, y0_r, za0 - nz * hw_r), (xa1 - nx * hw_r, y1_r, za1 - nz * hw_r),
                       (xa1 + nx * hw_r, y1_r, za1 + nz * hw_r), (xa0 + nx * hw_r, y0_r, za0 + nz * hw_r)]
                lq = [sc.to_local(*p) for p in pts]
                e1 = [lq[1][i] - lq[0][i] for i in range(3)]
                e2 = [lq[3][i] - lq[0][i] for i in range(3)]
                fn = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
                if fn[2] < 0.0:
                    lq = [lq[0], lq[3], lq[2], lq[1]]
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in lq], rail_mat, uvs=[(0, 0), (pan_len, 0), (pan_len, 0.08), (0, 0.08)], smooth=False)
                panels += 1
    return posts_total, panels


def add_bollard_line(sc, p0, p1, spacing=1.9, style="galv_cyl", skip_first=0, skip_last=0):
    """Low-poly galvanized or yellow steel bollard line between two clear points (buried -0.22m, 0.92m high)."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 0.8:
        return 0
    n = max(2, int(round(L / spacing)) + 1)
    mat = "IndBollardGalv087" if style == "galv_cyl" else "IndSignYellow087"
    placed = 0
    for k in range(skip_first, n - skip_last):
        t = k / float(n - 1)
        bx, bz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
        if sc.is_asphalt(bx, bz):
            continue
        blocked_c = False
        for c in sc.collision_boxes:
            if _pt_in_coll(c, bx, bz, 0.28):
                blocked_c = True
                break
        if blocked_c:
            continue
        gy = float(sc.ground_y(bx, bz))
        _emit_vert_cyl(sc, bx, bz, gy - 0.22, gy + 0.92, 0.075, mat, segs=6, uv_v=1.1, square=True)
        placed += 1
    return placed


def _scan_asphalt_span(sc, cx, cz, cross_yaw_deg, max_half=13.0, step=0.2):
    """Scan from (cx,cz) along cross_yaw axis to find exact asphalt road width (p0,p1)."""
    if not sc.is_asphalt(cx, cz):
        return None
    rad = math.radians(cross_yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    t_neg, t_pos = 0.0, 0.0
    t = 0.0
    while t < max_half:
        t += step
        if not sc.is_asphalt(cx - ux * t, cz - uz * t):
            t_neg = t - step
            break
        t_neg = t
    t = 0.0
    while t < max_half:
        t += step
        if not sc.is_asphalt(cx + ux * t, cz + uz * t):
            t_pos = t - step
            break
        t_pos = t
    L = t_pos + t_neg
    if L < 3.5:
        return None
    t0 = -t_neg + 0.25
    t1 = t_pos - 0.25
    if t1 - t0 < 3.0:
        return None
    return ((cx + ux * t0, cz + uz * t0), (cx + ux * t1, cz + uz * t1))


def add_rm_zebra_auto(sc, cx, cz, cross_yaw_deg, width=3.2, lift=0.021):
    span = _scan_asphalt_span(sc, cx, cz, cross_yaw_deg)
    if not span:
        return 0
    p0, p1 = span
    return add_rm_zebra(sc, p0, p1, width=width, lift=lift)


def add_rm_cycle_auto(sc, cx, cz, cross_yaw_deg, width=2.1, lift=0.021):
    span = _scan_asphalt_span(sc, cx, cz, cross_yaw_deg)
    if not span:
        return 0
    p0, p1 = span
    return add_rm_cycle_cross(sc, p0, p1, width=width, lift=lift)


def _rm_quad(sc, p0, p1, p2, p3, mat, lift=0.021):
    """Flush RM_* decal quad at exact live asphalt elevation + lift."""
    pts = []
    for (wx, wz) in (p0, p1, p2, p3):
        y = float(sc.road_y(wx, wz)) + lift
        pts.append(sc.to_local(wx, y, wz))
    # ensure upward normal
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
    e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
    idx = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idx, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def add_rm_zebra(sc, p0, p1, width=3.2, bar_w=0.50, gap=0.50, margin=None, lift=0.021, mat="RM_ZebraStripeDE"):
    """Flush RM_ZebraStripeDE zebra crossing across road. p0->p1 = pedestrian span, width = band along traffic."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.0:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    # only paint where the crossing actually lies on live asphalt
    if not sc.is_asphalt(x0 + dx * 0.5, z0 + dz * 0.5):
        return 0
    if margin is None:
        margin = max(0.30, (L - 5.0) * 0.15)
    usable = L - 2.0 * margin
    n_bars = max(3, int(usable / (bar_w + gap)))
    pitch = usable / n_bars
    W = float(width)
    cnt = 0
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch
        ua = max(0.05, uc - bar_w * 0.5)
        ub = min(L - 0.05, uc + bar_w * 0.5)
        # subdivide each bar along its length (traffic dir v) into 2 segments so terrain slope safe
        for jv in range(2):
            va = -W * 0.5 + W * jv / 2.0
            vb = -W * 0.5 + W * (jv + 1) / 2.0
            pa = (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va)
            pb = (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb)
            pc = (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb)
            pd = (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va)
            _rm_quad(sc, pa, pb, pc, pd, mat, lift=lift)
            cnt += 1
    return cnt


def add_rm_cycle_cross(sc, p0, p1, width=2.1, lift=0.021):
    """Flush brick-red RM_CycleRedDE cycle crossing band + crisp white RM_ZebraStripeDE edge lines/bike pictogram."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.0:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    if not sc.is_asphalt(x0 + dx * 0.5, z0 + dz * 0.5):
        return 0
    W = float(width)
    nu = max(3, int(math.ceil(L / 1.4)))
    # brick-red band
    for iu in range(nu):
        ua, ub = L * iu / nu, L * (iu + 1) / nu
        for jv in range(2):
            va = -W * 0.5 + W * jv / 2.0
            vb = -W * 0.5 + W * (jv + 1) / 2.0
            pa = (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va)
            pb = (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb)
            pc = (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb)
            pd = (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va)
            _rm_quad(sc, pa, pb, pc, pd, "RM_CycleRedDE", lift=lift)
    # white dashed edge lines along both sides of band (0.10m wide, 0.7m dash / 0.5m gap)
    for side in (-1.0, 1.0):
        s = 0.0
        while s + 0.85 <= L:
            ua, ub = s, s + 0.85
            va, vb = side * (W * 0.5 + 0.02), side * (W * 0.5 + 0.14)
            pa = (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va)
            pb = (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb)
            pc = (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb)
            pd = (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va)
            _rm_quad(sc, pa, pb, pc, pd, "RM_ZebraStripeDE", lift=lift + 0.001)
            s += 1.45
    # simple painted white bicycle chevron/pictogram blocks in center of band
    uc = L * 0.5
    for (du, dv, bw, bl) in ((0.0, 0.0, 0.14, 1.0), (-0.52, 0.0, 0.50, 0.12), (0.52, 0.0, 0.50, 0.12)):
        pa = (x0 + ux * (uc + du - bw * 0.5) + vx * (dv - bl * 0.5), z0 + uz * (uc + du - bw * 0.5) + vz * (dv - bl * 0.5))
        pb = (x0 + ux * (uc + du - bw * 0.5) + vx * (dv + bl * 0.5), z0 + uz * (uc + du - bw * 0.5) + vz * (dv + bl * 0.5))
        pc = (x0 + ux * (uc + du + bw * 0.5) + vx * (dv + bl * 0.5), z0 + uz * (uc + du + bw * 0.5) + vz * (dv + bl * 0.5))
        pd = (x0 + ux * (uc + du + bw * 0.5) + vx * (dv - bl * 0.5), z0 + uz * (uc + du + bw * 0.5) + vz * (dv - bl * 0.5))
        _rm_quad(sc, pa, pb, pc, pd, "RM_ZebraStripeDE", lift=lift + 0.001)
    return nu * 2


def populate_bay_cars(sc, cx, cz, yaw_deg, L, W, bays, slots, styles=None, colors=None, base_lift=0.020):
    """Populate selected bay slots (indices) with flush parked cars/vans, safe-checked against asphalt & existing colliders."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    bay_len = L / float(bays)
    styles = styles or ["sedan", "wagon", "sedan", "van", "wagon"]
    colors = colors or [(192, 195, 198), (34, 38, 44), (134, 36, 34), (36, 68, 122), (212, 208, 196)]
    # perpendicular parking nose along +v (same as add_parking_bay angle_deg=90)
    yaw_world = math.atan2(vz, vx)
    yaw_bl = math.degrees(math.atan2(-math.sin(yaw_world), math.cos(yaw_world)))
    placed = 0
    for n_i, b in enumerate(slots):
        if b >= bays:
            continue
        u_mid = (b + 0.5) * bay_len
        wx = cx - ux * L * 0.5 + ux * u_mid
        wz = cz - uz * L * 0.5 + uz * u_mid
        # verify footprint (3x3) off asphalt & clear of other colliders
        ok = True
        for iu in (-1.0, 0.0, 1.0):
            for iv in (-1.0, 0.0, 1.0):
                px = wx + vx * iv * 1.25 + ux * iu * 0.45
                pz = wz + vz * iv * 1.25 + uz * iu * 0.45
                if sc.is_asphalt(px, pz):
                    ok = False
                    break
                for c in sc.collision_boxes:
                    if c["kind"] in ("vehicle", "prop") and _pt_in_coll(c, px, pz, 0.12):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if not ok:
            continue
        gy = float(sc.ground_y(wx, wz)) + base_lift
        style = styles[(b + n_i) % len(styles)]
        col = colors[(b + n_i) % len(colors)]
        sc.add_parked_car((wx, wz), yaw_bl, style=style, color=col, base_y_override=gy)
        placed += 1
    return placed


def add_safe_parked_car(sc, wx, wz, yaw_bl, style="sedan", color=(192, 195, 198)):
    """Place a single parked car only if its footprint (+collision margin) is strictly off asphalt and clear."""
    for iu in (-2.1, -1.0, 0.0, 1.0, 2.1):
        for iv in (-1.0, 0.0, 1.0):
            px = wx + iu * 0.05 + iv * 0.05
            # exact footprint test using prop yaw
            rad = math.radians(yaw_bl)
            c, s = math.cos(rad), math.sin(rad)
            # world dx = lx*c - ly*s ; world dz = -(lx*s + ly*c) where lx along car, ly across
            lx, ly = iu * 1.05, iv * 0.95
            wx_p = wx + lx * c - ly * s
            wz_p = wz - (lx * s + ly * c)
            if sc.is_asphalt(wx_p, wz_p):
                return False
            for col_ in sc.collision_boxes:
                if col_["kind"] in ("vehicle", "prop", "bus_shelter", "nvv_stop_pylon", "hex_concrete_planter") and _pt_in_coll(col_, wx_p, wz_p, 0.30):
                    return False
    gy = float(sc.ground_y(wx, wz)) + 0.020
    sc.add_parked_car((wx, wz), yaw_bl, style=style, color=color, base_y_override=gy)
    return True


# ------------------------------------------------------------------------------
# Cycle 4 helpers: painted stall stripes, office entrance awnings/steps,
# JOKA roof walks, ladders & downspouts.
# ------------------------------------------------------------------------------
def _paint_ground_quad(sc, p0, p1, p2, p3, mat="RM_ParkingLineDE", lift=0.032):
    """Flush painted ground decal quad on off-asphalt apron, computed from live FSB ground_y."""
    pts_w = [p0, p1, p2, p3]
    for wx, wz in pts_w:
        if sc.is_asphalt(wx, wz):
            return False
    pts = [sc.to_local(wx, float(sc.ground_y(wx, wz)) + lift, wz) for wx, wz in pts_w]
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
    e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
    idx = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idx, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    return True


def _paint_stripe_line(sc, ax, az, bx, bz, width=0.11, lift=0.032, seg_len=2.2):
    """Painted stall line quad strip (subdivided along terrain)."""
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 0.2:
        return 0
    ux, uz = dx / L, dz / L
    nx, nz = -uz * width * 0.5, ux * width * 0.5
    nseg = max(1, int(math.ceil(L / seg_len)))
    cnt = 0
    for k in range(nseg):
        t0 = k / float(nseg)
        t1 = (k + 1) / float(nseg)
        x0, z0 = ax + dx * t0, az + dz * t0
        x1, z1 = ax + dx * t1, az + dz * t1
        p0 = (x0 - nx, z0 - nz)
        p1 = (x1 - nx, z1 - nz)
        p2 = (x1 + nx, z1 + nz)
        p3 = (x0 + nx, z0 + nz)
        if _paint_ground_quad(sc, p0, p1, p2, p3, "RM_ParkingLineDE", lift=lift):
            cnt += 1
    return cnt


def add_stall_markings(sc, stalls, lift=0.032):
    """Paint crisp white U-shaped parking stall stripes for each (cx, cz, yaw_len_deg) entry on yard aprons."""
    quads = 0
    for cx, cz, yaw_deg in stalls:
        rad = math.radians(float(yaw_deg))
        ux, uz = math.cos(rad), math.sin(rad)
        vx, vz = -uz, ux
        half_len = 2.85
        half_w = 1.42

        def wpt(u, v):
            return (cx + ux * u + vx * v, cz + uz * u + vz * v)

        for sgn in (-1.0, 1.0):
            a = wpt(-half_len, sgn * half_w)
            b = wpt(half_len, sgn * half_w)
            quads += _paint_stripe_line(sc, a[0], a[1], b[0], b[1], width=0.11, lift=lift)
        a = wpt(-half_len, -half_w)
        b = wpt(-half_len, half_w)
        quads += _paint_stripe_line(sc, a[0], a[1], b[0], b[1], width=0.11, lift=lift)
    return quads


def _clear_entry_spot(sc, fr, L, u_c, width=1.4):
    """True if portal/awning/steps footprint (u +/-width, out 0.25..1.9m) is asphalt-free & clear of colliders/trees."""
    for du in (-width, 0.0, width):
        u = max(0.6, min(L - 0.6, u_c + du))
        for d in (0.25, 0.8, 1.35, 1.9):
            px, _, pz = face_pt(fr, u, 0, d)
            if sc.is_asphalt(px, pz):
                return False
            for c in sc.collision_boxes:
                if c["kind"] in ("vehicle", "prop", "bus_shelter", "nvv_stop_pylon", "hex_concrete_planter"):
                    if _pt_in_coll(c, px, pz, 0.25):
                        return False
            for ti in sc.tree_instances:
                if math.hypot(px - ti["x"], pz - ti["z"]) < 1.2:
                    return False
    return True


def _emit_face_poly(sc, pts_world, mat, two_sided=False):
    """Emit a planar face polygon with outward orientation; one-sided uses upward/downward hint."""
    q = [sc.to_local(*p) for p in pts_world]
    cx = sum(v[0] for v in q) / float(len(q))
    cy = sum(v[1] for v in q) / float(len(q))
    cz = sum(v[2] for v in q) / float(len(q))
    e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
    e2 = (q[-1][0] - q[0][0], q[-1][1] - q[0][1], q[-1][2] - q[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    # ensure normal points away from centroid towards positive/outside: caller passes pts already ordered CCW seen from outside
    # If two_sided, emit reversed duplicate
    idxs = [sc.mesh.add_vert(*p) for p in q]
    sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    if two_sided:
        idxs2 = [sc.mesh.add_vert(*p) for p in reversed(q)]
        sc.mesh.add_face(idxs2, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def add_office_entry(sc, bh, fr, u_c, accent_mat="IndAwningNavy087", width=1.42):
    """Trade-office entrance: proud granite/anthracite portal, glazed dark double door,
    sloped fabric/metal entrance awning on grounded posts, and buried concrete/granite steps."""
    L = float(fr["L"])
    u_c = max(1.7, min(L - 1.7, float(u_c)))
    if not _clear_entry_spot(sc, fr, L, u_c):
        return False
    y0 = float(bh.plinth_top_y)
    avail = float(bh.eave_y) - y0
    door_h = min(2.15, avail - 0.34)
    if door_h < 1.62:
        return False
    u0, u1 = u_c - width * 0.5, u_c + width * 0.5

    # 1) Protruding granite portal surround
    emit_face_box(sc, fr, u0 - 0.16, u0, y0, y0 + door_h + 0.16, 0.0, 0.12, "granite_de")
    emit_face_box(sc, fr, u1, u1 + 0.16, y0, y0 + door_h + 0.16, 0.0, 0.12, "granite_de")
    emit_face_box(sc, fr, u0 - 0.20, u1 + 0.20, y0 + door_h, y0 + door_h + 0.18, 0.0, 0.15, "granite_de")
    emit_face_box(sc, fr, u0 - 0.02, u0 + 0.045, y0, y0 + door_h, 0.12, 0.16, "DarkMetalFrameDE")
    emit_face_box(sc, fr, u1 - 0.045, u1 + 0.02, y0, y0 + door_h, 0.12, 0.16, "DarkMetalFrameDE")

    # 2) Twin dark steel glazed door leaves
    mid = u_c
    for a_u, b_u in ((u0 + 0.05, mid - 0.025), (mid + 0.025, u1 - 0.05)):
        emit_face_quad(sc, fr, a_u, b_u, y0 + 0.03, y0 + door_h - 0.03, 0.055, "plinth_dark_de")
        gy0 = y0 + door_h * 0.46
        gy1 = y0 + door_h - 0.16
        if gy1 - gy0 > 0.35:
            emit_face_quad(sc, fr, a_u + 0.09, b_u - 0.09, gy0, gy1, 0.062, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            emit_face_box(sc, fr, a_u + 0.07, b_u - 0.07, gy0 - 0.04, gy0, 0.055, 0.078, "DarkMetalFrameDE")
            emit_face_box(sc, fr, a_u + 0.07, b_u - 0.07, gy1, gy1 + 0.04, 0.055, 0.078, "DarkMetalFrameDE")
    # Central stainless pull handles
    emit_face_box(sc, fr, mid - 0.075, mid - 0.045, y0 + 0.88, y0 + 1.32, 0.065, 0.125, "GalvSteelDE")
    emit_face_box(sc, fr, mid + 0.045, mid + 0.075, y0 + 0.88, y0 + 1.32, 0.065, 0.125, "GalvSteelDE")
    # Glazed transom above door if headroom
    if avail - door_h > 0.56:
        emit_face_quad(sc, fr, u0 + 0.02, u1 - 0.02, y0 + door_h + 0.03, y0 + door_h + 0.34, 0.055, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))

    # 3) Sloped projecting entrance awning with front valance & grounded corner posts
    proj = 1.52
    y_in = min(y0 + door_h + 0.42, float(bh.eave_y) - 0.05)
    if y_in < y0 + door_h + 0.08:
        y_in = y0 + door_h + 0.12
    y_out = y_in - 0.28
    au0, au1 = u0 - 0.26, u1 + 0.26

    # Awning top surface (accent color, upward facing)
    def quad_facing(p0, p1, p2, p3, mat, want_up=None, uv_rect=None):
        q = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
        if want_up is not None:
            e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1])
            e2 = (q[3][0] - q[0][0], q[3][1] - q[0][1])
            nz_l = e1[0] * e2[1] - e1[1] * e2[0]
            if (want_up and nz_l < 0.0) or (not want_up and nz_l > 0.0):
                q = [q[0], q[3], q[2], q[1]]
        idxs = [sc.mesh.add_vert(*p) for p in q]
        uvs = uv_rect or [(0, 0), (2, 0), (2, 1), (0, 1)]
        sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)

    a_in_l = face_pt(fr, au0, y_in, 0.08)
    a_in_r = face_pt(fr, au1, y_in, 0.08)
    a_out_r = face_pt(fr, au1, y_out, proj)
    a_out_l = face_pt(fr, au0, y_out, proj)
    quad_facing(a_in_l, a_in_r, a_out_r, a_out_l, accent_mat, want_up=True)
    b_in_l = face_pt(fr, au0, y_in - 0.07, 0.08)
    b_in_r = face_pt(fr, au1, y_in - 0.07, 0.08)
    b_out_r = face_pt(fr, au1, y_out - 0.07, proj)
    b_out_l = face_pt(fr, au0, y_out - 0.07, proj)
    quad_facing(b_in_l, b_in_r, b_out_r, b_out_l, "DarkMetalFrameDE", want_up=False, uv_rect=[(0, 0), (2, 0), (2, 0.1), (0, 0.1)])
    # Front fabric valance skirt (crisp both-sided quad facing outward)
    emit_face_quad(sc, fr, au0, au1, y_out - 0.27, y_out, proj, accent_mat, uv_scale=1.5)
    # Side triangular brackets between wall and awning outer corners
    for pu in (au0 + 0.05, au1 - 0.05):
        emit_face_box(sc, fr, pu - 0.04, pu + 0.04, y_out - 0.10, y_in + 0.02, 0.08, 0.22, "GalvSteelDE")
    # Grounded slim support posts at outer corners of awning
    for pu in (au0 + 0.14, au1 - 0.14):
        px, _, pz = face_pt(fr, pu, 0, proj - 0.12)
        gy_p = float(sc.ground_y(px, pz))
        _emit_vert_cyl(sc, px, pz, gy_p - 0.28, y_out - 0.03, 0.065, "GalvSteelDE", segs=8, uv_v=2.2, cap=True, square=True)
        # diagonal-style top strut linking post to wall
        emit_face_box(sc, fr, pu - 0.035, pu + 0.035, y_out - 0.06, y_out + 0.04, 0.10, proj - 0.10, "GalvSteelDE")

    # 4) Grounded entrance landing & steps (buried below local terrain at every sample)
    def local_ground_min(u_a, u_b, d_a, d_b):
        vals = []
        for uu in (u_a, 0.5 * (u_a + u_b), u_b):
            for dd in (d_a, 0.5 * (d_a + d_b), d_b):
                px, _, pz = face_pt(fr, uu, 0, dd)
                vals.append(float(sc.ground_y(px, pz)))
        return min(vals)

    g_land = local_ground_min(u0 - 0.25, u1 + 0.25, 0.0, 0.86)
    emit_face_box(sc, fr, u0 - 0.30, u1 + 0.30, g_land - 0.45, y0, 0.0, 0.86, "concrete_conc")
    for d_in, d_out, drop, side_ext in ((0.86, 1.20, 0.16, 0.42), (1.20, 1.56, 0.32, 0.42)):
        ok_s = True
        for uu in (u0 - side_ext, u_c, u1 + side_ext):
            for dd in (d_in, 0.5 * (d_in + d_out), d_out):
                px, _, pz = face_pt(fr, uu, 0, dd)
                if sc.is_asphalt(px, pz):
                    ok_s = False
                    break
            if not ok_s:
                break
        if not ok_s:
            break
        top_s = y0 - drop
        g_s = local_ground_min(u0 - side_ext, u1 + side_ext, d_in, d_out)
        if top_s <= g_s + 0.02:
            continue
        emit_face_box(sc, fr, u0 - side_ext, u1 + side_ext, g_s - 0.45, top_s, d_in, d_out, "granite_de" if drop >= 0.30 else "concrete_conc")
    return True


def add_wall_ladder(sc, fr, L, u_c, y_bot, y_top, out_d=0.26):
    """Galvanized vertical roof-access ladder with standoff brackets, rungs & safety hoops."""
    u_c = max(0.8, min(L - 0.8, float(u_c)))
    for du in (-0.45, 0.0, 0.45):
        for d in (0.05, out_d, out_d + 0.15):
            px, _, pz = face_pt(fr, u_c + du, 0, d)
            if sc.is_asphalt(px, pz):
                return False
    for su in (-0.23, 0.23):
        emit_face_box(sc, fr, u_c + su - 0.028, u_c + su + 0.028, y_bot, y_top, out_d - 0.03, out_d + 0.03, "GalvSteelDE")
    y = y_bot + 0.35
    while y < y_top - 0.30:
        emit_face_box(sc, fr, u_c - 0.23, u_c + 0.23, y - 0.018, y + 0.018, out_d - 0.018, out_d + 0.018, "GalvSteelDE")
        y += 0.38
    y = y_bot + 1.2
    while y < y_top - 0.4:
        for su in (-0.23, 0.23):
            emit_face_box(sc, fr, u_c + su - 0.025, u_c + su + 0.025, y - 0.025, y + 0.025, 0.0, out_d, "GalvSteelDE")
        y += 1.9
    for yy in (y_top - 2.4, y_top - 1.6, y_top - 0.8):
        emit_face_box(sc, fr, u_c - 0.37, u_c + 0.37, yy - 0.025, yy + 0.025, out_d + 0.14, out_d + 0.20, "IndCorrGrey087")
        for su in (-0.37, 0.37):
            emit_face_box(sc, fr, u_c + su - 0.025, u_c + su + 0.025, yy - 0.025, yy + 0.025, out_d - 0.02, out_d + 0.19, "IndCorrGrey087")
    return True


def add_wall_downspout(sc, fr, u, y_bot, y_eave):
    """Roof parapet rainwater downspout with hopper head & bottom shoe on a building wall."""
    for d in (0.05, 0.16, 0.28):
        px, _, pz = face_pt(fr, u, 0, d)
        if sc.is_asphalt(px, pz):
            return False
    emit_face_box(sc, fr, u - 0.055, u + 0.055, y_bot, y_eave + 0.15, 0.09, 0.20, "IndCorrGrey087")
    emit_face_box(sc, fr, u - 0.20, u + 0.20, y_eave - 0.18, y_eave + 0.28, 0.03, 0.30, "IndCorrGrey087")
    emit_face_box(sc, fr, u - 0.07, u + 0.07, y_bot + 0.04, y_bot + 0.28, 0.09, 0.38, "IndCorrGrey087")
    for yy in (y_bot + 2.2, y_bot + 5.2):
        if yy < y_eave - 1.0:
            emit_face_box(sc, fr, u - 0.085, u + 0.085, yy - 0.03, yy + 0.03, 0.05, 0.215, "GalvSteelDE")
    return True


# ------------------------------------------------------------------------------
# Cycle 5 helpers: oriented UV quads, shopfront awnings, directional billboard
# pylons, rural swale culvert headwalls/grates, JOKA SE chamfer trim/louvers.
# ------------------------------------------------------------------------------
def emit_oriented_quad_uv(sc, pts_world, mat_name, uvs, ref_center):
    """Emit a planar quad oriented away from `ref_center` (local Z-up aware) with custom UVs."""
    q = [sc.to_local(*p) for p in pts_world]
    cx = sum(v[0] for v in q) * 0.25
    cy = sum(v[1] for v in q) * 0.25
    cz = sum(v[2] for v in q) * 0.25
    e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
    e2 = (q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    ref_l = sc.to_local(*ref_center)
    if nx * (ref_l[0] - cx) + ny * (ref_l[1] - cy) + nz * (ref_l[2] - cz) < 0.0:
        q = [q[0], q[3], q[2], q[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in q]
    sc.mesh.add_face(idxs, mat_name, uvs=uvs, smooth=False)


def add_shopfront_awning(sc, fr, u0, u1, y_in, accent_mat="IndAwningNavy087",
                         proj=1.08, drop=0.26, valance=0.22):
    """Sloped fabric/metal shopfront awning below fascia with valance, side caps & grounded posts."""
    L = float(fr["L"])
    u0 = max(0.45, min(L - 0.45, float(u0)))
    u1 = max(u0 + 1.0, min(L - 0.45, float(u1)))
    # check ground clearance along outer awning edge (cannot overhang asphalt)
    for pu in (u0 + 0.16, 0.5 * (u0 + u1), u1 - 0.16):
        px, _, pz = face_pt(fr, pu, 0, proj + 0.15)
        if sc.is_asphalt(px, pz):
            return False
    y_out = y_in - drop

    def planar_quad(a, b, c, d, mat, want_up=None, uv_scale=1.6):
        q = [sc.to_local(*p) for p in (a, b, c, d)]
        if want_up is not None:
            e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
            e2 = (q[3][0] - q[0][0], q[3][1] - q[0][1], q[3][2] - q[0][2])
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            if (want_up and ny < 0.0) or (not want_up and ny > 0.0):
                q = [q[0], q[3], q[2], q[1]]
        idxs = [sc.mesh.add_vert(*p) for p in q]
        w = math.hypot(b[0] - a[0], b[2] - a[2]) / uv_scale
        h = math.hypot(d[0] - a[0], d[1] - a[1], d[2] - a[2]) / uv_scale
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)], smooth=False)

    a_in_l = face_pt(fr, u0, y_in, 0.06)
    a_in_r = face_pt(fr, u1, y_in, 0.06)
    a_out_r = face_pt(fr, u1, y_out, proj)
    a_out_l = face_pt(fr, u0, y_out, proj)
    planar_quad(a_in_l, a_in_r, a_out_r, a_out_l, accent_mat, want_up=True)
    b_in_l = face_pt(fr, u0, y_in - 0.065, 0.06)
    b_in_r = face_pt(fr, u1, y_in - 0.065, 0.06)
    b_out_r = face_pt(fr, u1, y_out - 0.065, proj)
    b_out_l = face_pt(fr, u0, y_out - 0.065, proj)
    planar_quad(b_in_l, b_in_r, b_out_r, b_out_l, "DarkMetalFrameDE", want_up=False)
    # front valance skirt
    emit_face_quad(sc, fr, u0, u1, y_out - valance, y_out - 0.005, proj, accent_mat, uv_scale=1.5)
    # side end caps closing gap between wall and outer edge
    c_ref = face_pt(fr, 0.5 * (u0 + u1), y_out, 0.5 * proj)
    for su in (u0 + 0.03, u1 - 0.03):
        cap_pts = [
            face_pt(fr, su, y_in, 0.06),
            face_pt(fr, su, y_out, proj),
            face_pt(fr, su, y_out - valance, proj),
            face_pt(fr, su, y_in - 0.065, 0.06),
        ]
        emit_oriented_quad_uv(sc, cap_pts, accent_mat, [(0, 0), (1, 0), (1, 1), (0, 1)], c_ref)
    # wall mounting rail + grounded outer corner posts
    emit_face_box(sc, fr, u0, u1, y_in - 0.10, y_in + 0.03, 0.0, 0.09, "DarkMetalFrameDE")
    for pu in (u0 + 0.16, u1 - 0.16):
        px, _, pz = face_pt(fr, pu, 0, proj - 0.13)
        gy_p = float(sc.ground_y(px, pz))
        _emit_vert_cyl(sc, px, pz, gy_p - 0.34, y_out - 0.01, 0.062, "GalvSteelDE",
                       segs=8, uv_v=2.2, cap=True, square=True)
        emit_face_box(sc, fr, pu - 0.035, pu + 0.035, y_out - 0.05, y_out + 0.05,
                      0.09, proj - 0.09, "GalvSteelDE")
    return True


def _emit_compact_windows_rows(sc, bh, fk, total_floors, rows, bays, frame_mat="WhiteFrameDE"):
    """Emit crisp framed THA7 windows + sills on selected floor rows (matching true floor spacing)."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, total_floors)
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def pt_l(u, y, out_d):
        return sc.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

    margin = min(0.85, L * 0.10)
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    win_w = min(1.55, bay_w * 0.56)
    win_h = min(1.55, fl_h * 0.54)
    for fl in rows:
        cy = y_base + fl * fl_h + fl_h * 0.54
        y0 = max(y_base + 0.35, cy - win_h * 0.5)
        y1 = min(y_top - 0.28, cy + win_h * 0.5)
        if y1 - y0 < 0.45:
            continue
        for b in range(bays):
            cu = margin + (b + 0.5) * bay_w
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            sc.mesh.add_quad_auto_uv(
                pt_l(u0 - 0.08, y0 - 0.06, 0.025),
                pt_l(u1 + 0.08, y0 - 0.06, 0.025),
                pt_l(u1 + 0.08, y1 + 0.06, 0.025),
                pt_l(u0 - 0.08, y1 + 0.06, 0.025),
                frame_mat, uv_scale=2.0,
            )
            sc.mesh.add_quad_auto_uv(
                pt_l(u0, y0, 0.042),
                pt_l(u1, y0, 0.042),
                pt_l(u1, y1, 0.042),
                pt_l(u0, y1, 0.042),
                "THA7WindowAtlasDE", uv_scale=1.6,
            )
            sc.mesh.add_quad_auto_uv(
                pt_l(u0 - 0.11, y0 - 0.06, 0.025),
                pt_l(u1 + 0.11, y0 - 0.06, 0.025),
                pt_l(u1 + 0.11, y0 - 0.06, 0.095),
                pt_l(u0 - 0.11, y0 - 0.06, 0.095),
                frame_mat, uv_scale=2.0, force_up=True,
            )


def add_secondary_shopfront(sc, bh, fr, u_center, width_m, accent_mat="IndAwningNavy087",
                            sign_text=None, bg_rgb=(30, 56, 78), fg_rgb=(246, 244, 236),
                            n_bays=4, with_door=True, sign_atlas=None):
    """Crisp ground-floor glazed shopfront band with dark anthracite framing, granite kick plinth,
    integrated twin glazed entrance doorway + grounded steps, sloped fabric awning & fascia sign."""
    L = float(fr["L"])
    width_m = min(width_m, L - 1.6)
    if width_m < 4.0:
        return False
    u_c = max(width_m * 0.5 + 0.8, min(L - width_m * 0.5 - 0.8, float(u_center)))
    u0, u1 = u_c - width_m * 0.5, u_c + width_m * 0.5
    # dense clearance check across full footprint (must be strictly off asphalt & free of props/trees)
    for fu in (u0 - 0.15, u0 + 0.5, u_c, u1 - 0.5, u1 + 0.15):
        for d in (0.25, 0.80, 1.30, 1.75):
            px, _, pz = face_pt(fr, fu, 0, d)
            if sc.is_asphalt(px, pz):
                return False
            for c in sc.collision_boxes:
                if c["kind"] in ("vehicle", "prop", "bus_shelter", "nvv_stop_pylon", "hex_concrete_planter"):
                    if _pt_in_coll(c, px, pz, 0.22):
                        return False
            for ti in sc.tree_instances:
                if math.hypot(px - ti["x"], pz - ti["z"]) < 1.25:
                    return False
    y0 = float(bh.plinth_top_y)
    y_kick = y0 + 0.34
    y_glass_top = y0 + 2.20

    def gmin_rect(ua, ub, da, db):
        vals = []
        for uu in (ua, 0.5 * (ua + ub), ub):
            for dd in (da, 0.5 * (da + db), db):
                px, _, pz = face_pt(fr, uu, 0, dd)
                vals.append(float(sc.ground_y(px, pz)))
        return min(vals)

    fmat = "DarkMetalFrameDE"
    # 1) Granite kick plinth & projecting sill ledge
    g_kick = gmin_rect(u0, u1, 0.0, 0.30)
    emit_face_box(sc, fr, u0 - 0.04, u1 + 0.04, g_kick - 0.42, y_kick, 0.0, 0.16, "granite_de")
    emit_face_box(sc, fr, u0 - 0.10, u1 + 0.10, y_kick, y_kick + 0.09, 0.0, 0.22, "granite_de")
    # 2) Dark anthracite storefront jambs, head & base rail
    emit_face_box(sc, fr, u0 - 0.14, u0, y_kick, y_glass_top + 0.14, 0.0, 0.13, fmat)
    emit_face_box(sc, fr, u1, u1 + 0.14, y_kick, y_glass_top + 0.14, 0.0, 0.13, fmat)
    emit_face_box(sc, fr, u0 - 0.14, u1 + 0.14, y_glass_top, y_glass_top + 0.16, 0.0, 0.15, fmat)
    emit_face_box(sc, fr, u0, u1, y_kick + 0.05, y_kick + 0.13, 0.0, 0.13, fmat)
    y_transom = y_kick + (y_glass_top - y_kick) * 0.76
    emit_face_box(sc, fr, u0, u1, y_transom - 0.04, y_transom + 0.04, 0.0, 0.125, fmat)

    # 3) Glazed spans + mullions + integrated entrance door bay
    bay_w = (u1 - u0) / float(n_bays)
    door_bay = (n_bays // 2) if with_door else -1
    for b in range(n_bays):
        ba = u0 + b * bay_w
        bb = ba + bay_w
        if b == door_bay:
            mid = 0.5 * (ba + bb)
            du0, du1 = mid - 0.86, mid + 0.86
            dy_bot = y0 + 0.02
            dy_top = y0 + 2.12
            emit_face_box(sc, fr, du0 - 0.08, du0, dy_bot, dy_top + 0.10, 0.0, 0.125, fmat)
            emit_face_box(sc, fr, du1, du1 + 0.08, dy_bot, dy_top + 0.10, 0.0, 0.125, fmat)
            emit_face_box(sc, fr, du0, du1, dy_top, dy_top + 0.11, 0.0, 0.13, fmat)
            for a_u, b_u in ((du0 + 0.04, mid - 0.02), (mid + 0.02, du1 - 0.04)):
                emit_face_quad(sc, fr, a_u, b_u, dy_bot + 0.02, dy_top - 0.02, 0.06, "plinth_dark_de")
                gy0 = dy_bot + 0.98
                gy1 = dy_top - 0.16
                emit_face_quad(sc, fr, a_u + 0.09, b_u - 0.09, gy0, gy1, 0.068, "THA7WindowAtlasDE",
                               uv_rect=(0.05, 0.05, 0.45, 0.95))
                emit_face_box(sc, fr, a_u + 0.07, b_u - 0.07, gy0 - 0.04, gy0, 0.06, 0.082, fmat)
                emit_face_box(sc, fr, a_u + 0.07, b_u - 0.07, gy1, gy1 + 0.04, 0.06, 0.082, fmat)
            # twin stainless pull handles
            emit_face_box(sc, fr, mid - 0.07, mid - 0.04, dy_bot + 0.85, dy_bot + 1.28, 0.07, 0.13, "GalvSteelDE")
            emit_face_box(sc, fr, mid + 0.04, mid + 0.07, dy_bot + 0.85, dy_bot + 1.28, 0.07, 0.13, "GalvSteelDE")
            # flanking sidelights inside the entrance bay
            for sa, sb in ((ba + 0.02, du0 - 0.10), (du1 + 0.10, bb - 0.02)):
                if sb - sa > 0.16:
                    emit_face_quad(sc, fr, sa, sb, y_kick + 0.13, y_glass_top - 0.02, 0.055, "THA7WindowAtlasDE")
            # grounded concrete landing & granite steps
            g_land = gmin_rect(du0 - 0.16, du1 + 0.16, 0.0, 0.88)
            emit_face_box(sc, fr, du0 - 0.20, du1 + 0.20, g_land - 0.45, y0, 0.0, 0.88, "concrete_conc")
            for d_in, d_out, drop, side_ext in ((0.88, 1.22, 0.15, 0.30), (1.22, 1.56, 0.30, 0.30)):
                top_s = y0 - drop
                g_s = gmin_rect(du0 - side_ext, du1 + side_ext, d_in, d_out)
                if top_s > g_s + 0.02:
                    emit_face_box(sc, fr, du0 - side_ext, du1 + side_ext, g_s - 0.40, top_s, d_in, d_out,
                                  "granite_de" if drop >= 0.30 else "concrete_conc")
        else:
            emit_face_quad(sc, fr, ba + 0.04, bb - 0.04, y_kick + 0.13, y_transom - 0.04, 0.055, "THA7WindowAtlasDE")
            emit_face_quad(sc, fr, ba + 0.04, bb - 0.04, y_transom + 0.04, y_glass_top - 0.02, 0.055, "THA7WindowAtlasDE")
            emit_face_box(sc, fr, ba + 0.04, bb - 0.04, y_kick + 0.13, y_kick + 0.28, 0.052, 0.066, "IndDockDark087")
        if b > 0:
            um = u0 + b * bay_w
            emit_face_box(sc, fr, um - 0.045, um + 0.045, y_kick, y_glass_top, 0.0, 0.128, fmat)

    # 4) Sloped fabric/metal awning with valance & grounded corner posts
    y_aw_in = y_glass_top + 0.30
    add_shopfront_awning(sc, fr, u0 - 0.18, u1 + 0.18, y_aw_in, accent_mat=accent_mat,
                         proj=1.14, drop=0.26, valance=0.21)
    # 5) Crisp fascia sign panel above awning
    if sign_text:
        sw = min(width_m * 0.72, 5.6)
        y_s_bot = y_aw_in + 0.18
        if sign_atlas and sign_text in sign_atlas.get("uvs", {}):
            add_fascia_sign(sc, fr, u_c, y_s_bot, sw, sign_text, bg_rgb, fg_rgb, out_d=0.17,
                            tex_key=sign_atlas["key"], uv_rect=sign_atlas["uvs"][sign_text])
        else:
            add_fascia_sign(sc, fr, u_c, y_s_bot, sw, sign_text, bg_rgb, fg_rgb, out_d=0.17)
    return True


def _make_billboard_tex(sc, key, title, sub, bg_rgb, fg_rgb, accent_rgb, arrow_right=True):
    """Generate crisp baseline SOF0 JPEG directional billboard texture & register on mat_bank."""
    if not key.startswith("ShopSign_"):
        key = "ShopSign_" + key
    cache_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache")
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, f"ks087_{key}.jpg")
    W, H = 512, 192
    im = _pil_image.new("RGB", (W, H), bg_rgb)
    dr = _pil_draw.Draw(im)
    # crisp outer border + accent header band
    dr.rectangle([4, 4, W - 5, H - 5], outline=fg_rgb, width=4)
    dr.rectangle([8, 8, W - 9, 46], fill=accent_rgb)
    # directional arrow block on right (or left)
    arr_cx = (W - 58) if arrow_right else 58
    arr_dir = 1 if arrow_right else -1
    sx0, sx1 = sorted((arr_cx - 40 * arr_dir, arr_cx + 10 * arr_dir))
    dr.rectangle((sx0, 98, sx1, 126), fill=accent_rgb)
    head = [
        (arr_cx + 36 * arr_dir, 112),
        (arr_cx + 2 * arr_dir, 78),
        (arr_cx + 2 * arr_dir, 146),
    ]
    dr.polygon(head, fill=accent_rgb)
    # text area (left of arrow for right arrow, right of arrow for left arrow)
    tx0 = 22 if arrow_right else 106
    tx1 = (W - 108) if arrow_right else (W - 22)
    fpath = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    try:
        f_big = _pil_font.truetype(fpath, 58 if len(title) <= 10 else 46)
        f_sml = _pil_font.truetype(fpath, 26)
        f_hdr = _pil_font.truetype(fpath, 24)
    except Exception:
        f_big = f_sml = f_hdr = _pil_font.load_default()

    def draw_ctr(box, text, font, fill):
        bb = dr.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((box[0] + box[2] - tw) // 2, (box[1] + box[3] - th) // 2 - bb[1]), text, font=font, fill=fill)

    draw_ctr((12, 10, W - 12, 45), "GEWERBEGEBIET  >>" if arrow_right else "<<  GEWERBEGEBIET",
             f_hdr, bg_rgb if bg_rgb != accent_rgb else fg_rgb)
    draw_ctr((tx0, 52, tx1, 128), title, f_big, fg_rgb)
    dr.rectangle([tx0, 136, tx1, 139], fill=fg_rgb)
    draw_ctr((tx0, 140, tx1, 182), sub, f_sml, accent_rgb)
    # Cycle 10: downscale sign atlas 512x192 -> 320x120 (same 8:3 aspect) to reclaim ~14 KiB in north_handel
    im = im.resize((320, 120), _pil_image.Resampling.LANCZOS)
    im.save(path, format="JPEG", quality=72, progressive=False, subsampling=0)
    with open(path, "rb") as f:
        assert b"\xff\xc2" not in f.read()
    sc.mat_bank._proc_files[key] = path
    return key


def add_directional_pylon(sc, wx, wz, yaw_deg, tex_key, width=5.4, board_h=1.68, height=6.95):
    """Tall commercial directional billboard pylon: grounded concrete plinth, twin galvanized posts,
    two-sided textured billboard panel, navy lower directional strip & roof LED spotlight hoods."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    ux, uz = ca, sa
    vx, vz = -sa, ca
    hw = width * 0.5
    # dense footprint clearance check (must be strictly off asphalt & clear of colliders/trees)
    g_vals = []
    for fu in (-1.0, -0.5, 0.0, 0.5, 1.0):
        for fv in (-0.5, 0.0, 0.5):
            px = wx + ux * (fu * (hw + 0.45)) + vx * (fv * 0.85)
            pz = wz + uz * (fu * (hw + 0.45)) + vz * (fv * 0.85)
            if sc.is_asphalt(px, pz):
                print(f"  [pylon] skipped ({wx:.1f},{wz:.1f}) yaw={yaw_deg}: asphalt at corner")
                return False
            g_vals.append(float(sc.ground_y(px, pz)))
    for c in sc.collision_boxes:
        if math.hypot(wx - c["cx"], wz - c["cz"]) < max(hw + 1.0, c["length"] * 0.5 + 1.2):
            if _pt_in_coll(c, wx, wz, hw + 0.6):
                print(f"  [pylon] skipped ({wx:.1f},{wz:.1f}): collider conflict")
                return False
    for ti in sc.tree_instances:
        if math.hypot(wx - ti["x"], wz - ti["z"]) < hw + 1.2:
            print(f"  [pylon] skipped ({wx:.1f},{wz:.1f}): tree conflict")
            return False
    g_min = min(g_vals)
    g_max = max(g_vals)
    # 1) Grounded concrete footing plinth (buried -0.45 m below lowest local ground)
    emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, g_min - 0.45, g_max + 0.34,
                      width + 0.50, 0.82, "concrete_conc")
    # 2) Twin galvanized steel support columns
    post_u = width * 0.30
    for su in (-post_u, post_u):
        emit_oriented_box(sc, wx, wz, rad, su, 0.0, g_min - 0.45, g_max + height,
                      0.22, 0.22, "GalvSteelDE")
    # 3) Horizontal cross-braces + rear maintenance ladder rungs between columns
    for y_rel in (2.35, 4.20):
        emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, g_max + y_rel, g_max + y_rel + 0.15,
                      post_u * 2.0, 0.12, "GalvSteelDE")
    for k in range(4):
        y_r = g_max + 2.62 + k * 0.38
        emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, y_r, y_r + 0.055,
                      post_u * 2.0 - 0.20, 0.075, "IndCorrGrey087")
    # 4) Main billboard panel frame + two-sided textured display faces
    y_b0 = g_max + 4.38
    y_b1 = y_b0 + board_h
    y_bc = 0.5 * (y_b0 + y_b1)
    emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, y_b0 - 0.08, y_b1 + 0.08,
                  width + 0.16, 0.24, "IndDockDark087")

    def wpt(u, v, y):
        return (wx + ux * u + vx * v, y, wz + uz * u + vz * v)

    uvs_sign = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    # +V face (ordered so outward normal points +V; helper auto-orients away from ref center)
    pts_pos = [wpt(-hw, 0.132, y_b0), wpt(hw, 0.132, y_b0), wpt(hw, 0.132, y_b1), wpt(-hw, 0.132, y_b1)]
    emit_oriented_quad_uv(sc, pts_pos, tex_key, uvs_sign, wpt(0.0, 0.0, y_bc))
    # -V face
    pts_neg = [wpt(hw, -0.132, y_b0), wpt(-hw, -0.132, y_b0), wpt(-hw, -0.132, y_b1), wpt(hw, -0.132, y_b1)]
    emit_oriented_quad_uv(sc, pts_neg, tex_key, uvs_sign, wpt(0.0, 0.0, y_bc))
    # 5) Lower secondary directional strip (navy + yellow accent bars)
    y_s0 = g_max + 3.42
    y_s1 = y_s0 + 0.64
    emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, y_s0, y_s1, width * 0.74, 0.16, "IndSignNavy087")
    emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, y_s1 - 0.01, y_s1 + 0.09, width * 0.74 + 0.08, 0.21, "IndCorrGrey087")
    emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, y_s0 - 0.09, y_s0 - 0.01, width * 0.74 + 0.08, 0.19, "IndSignYellow087")
    # 6) Top cap hood + twin directional LED spotlight boxes
    emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, g_max + height - 0.14, g_max + height + 0.08,
                  width * 0.42, 0.36, "IndCorrGrey087")
    for su in (-post_u, post_u):
        emit_oriented_box(sc, wx, wz, rad, su, 0.0, y_b1 + 0.14, y_b1 + 0.36, 0.78, 0.46, "IndDockDark087")
        emit_oriented_box(sc, wx, wz, rad, su, 0.0, y_b1 + 0.09, y_b1 + 0.15, 0.58, 0.34, "IndSkylight087")
    sc.register_collision_box(f"pylon_{round(wx)}_{round(wz)}", "prop", wx, wz, width, 0.82, yaw_deg, g_min, height)
    print(f"  [pylon] placed ({wx:.1f},{wz:.1f}) yaw={yaw_deg:.1f} h={height:.1f}m g=[{g_min:.2f},{g_max:.2f}]")
    return True


def add_telecom_cabinet(sc, wx, wz, yaw_deg, l_w=1.56, d_w=0.66, h_cab=1.42, kind="telekom", label_id=None):
    """Grounded German street telecom utility cabinet (Muffe / VeKa) on buried concrete plinth:
    grey powder-coated steel body with overhanging ventilated cap, dark plinth, recessed doors,
    Telekom magenta accent band, louver vents & ID plate. Footprint strictly checked off asphalt."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    ux, uz = ca, sa
    vx, vz = -sa, ca
    hx, hy = l_w * 0.5, d_w * 0.5
    # dense footprint clearance check (pad 0.24 m around cabinet)
    for fu in (-1.0, -0.5, 0.0, 0.5, 1.0):
        for fv in (-1.0, 0.0, 1.0):
            px = wx + ux * (fu * (hx + 0.24)) + vx * (fv * (hy + 0.24))
            pz = wz + uz * (fu * (hx + 0.24)) + vz * (fv * (hy + 0.24))
            if sc.is_asphalt(px, pz):
                print(f"  [cabinet] skipped ({wx:.1f},{wz:.1f}): asphalt hit")
                return False
            for c in sc.collision_boxes:
                if _pt_in_coll(c, px, pz, 0.10):
                    print(f"  [cabinet] skipped ({wx:.1f},{wz:.1f}): collider conflict")
                    return False
    # Grounded anchor across footprint (lowest ground under ~0.95 m radius)
    g_min = _mk_props.footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.92)
    g_max = max(float(sc.ground_y(wx + ux * su, wz + uz * su)) for su in (-hx, 0.0, hx))
    pod_h = max(0.12, g_max - g_min + 0.08)
    # 1) Buried concrete plinth / pad (cross-arm concrete base, buried -0.45 m)
    emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, g_min - 0.45, g_min + 0.09,
                      l_w + 0.26, d_w + 0.22, "concrete_conc", skip_bottom=True)
    # 2) Dark steel base skid frame
    emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, g_min + 0.06, g_min + 0.18,
                      l_w + 0.06, d_w + 0.04, "IndDockDark087", skip_bottom=True)
    y_body0 = g_min + 0.16
    y_body1 = y_body0 + h_cab
    # 3) Cabinet body shell (powder-coated grey/olive-grey)
    emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, y_body0, y_body1, l_w, d_w, "IndCabinetGrey087", skip_bottom=True)
    # 4) Twin front door panels with recessed dark shadow gaps + stainless T-handles
    for sgn_d in (-1.0, 1.0):
        # slightly proud grey door leaves (left/right) with central dark shadow seam
        for sgn_l in (-1.0, 1.0):
            du = sgn_l * (l_w * 0.235)
            emit_oriented_box(sc, wx, wz, rad, du, sgn_d * (hy + 0.022), y_body0 + 0.11, y_body1 - 0.09,
                              l_w * 0.435, 0.030, "IndCabinetGrey087", skip_bottom=True)
            # stainless lock handle near center seam
            emit_oriented_box(sc, wx, wz, rad, -sgn_l * (l_w * 0.052), sgn_d * (hy + 0.045),
                              y_body0 + 0.66, y_body0 + 0.84, 0.045, 0.032, "GalvSteelDE", skip_bottom=True)
        # single horizontal dark louver vent strip on each door side
        emit_oriented_box(sc, wx, wz, rad, 0.0, sgn_d * (hy + 0.036), y_body1 - 0.36, y_body1 - 0.17,
                          l_w * 0.62, 0.018, "FurnDE_CabinetVent087", skip_bottom=True)
        # Telekom magenta brand accent strip across upper door zone
        emit_oriented_box(sc, wx, wz, rad, 0.0, sgn_d * (hy + 0.040), y_body1 - 0.55, y_body1 - 0.44,
                          l_w * 0.66, 0.018, "IndTelekomMagenta087", skip_bottom=True)
    # 5) Overhanging ventilated weather-hood / roof cap (single dual-tone cap box + dark drip edge)
    emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, y_body1, y_body1 + 0.11,
                      l_w + 0.16, d_w + 0.18, "IndCorrGrey087", skip_bottom=True)
    emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, y_body1 + 0.11, y_body1 + 0.145,
                      l_w + 0.06, d_w + 0.08, "IndDockDark087", skip_bottom=True)
    # 6) Rear ventilation louver band (compact upper strip matching front so back isn't a dark slab)
    emit_oriented_box(sc, wx, wz, rad, 0.0, -(hy + 0.036), y_body1 - 0.36, y_body1 - 0.17,
                      l_w * 0.62, 0.018, "FurnDE_CabinetVent087", skip_bottom=True)
    # 7) Collision box (prop)
    cid = label_id or f"telecom_cab_{round(wx)}_{round(wz)}"
    sc.register_collision_box(cid, "prop", wx, wz, l_w + 0.24, d_w + 0.20, yaw_deg, g_min, 1.6)
    print(f"  [cabinet] placed {cid} ({wx:.1f},{wz:.1f}) yaw={yaw_deg:.1f} g=[{g_min:.2f},{g_max:.2f}]")
    return True


def add_cycleway_sign(sc, wx, wz, yaw_deg, height=2.42):
    """Grounded German StVO Z229-style blue cycleway sign (round blue disc with crisp white
    bicycle pictogram & white rim, on galvanized pole with dark back plate) near junction throats."""
    for dx in (-0.65, 0.0, 0.65):
        for dz in (-0.65, 0.0, 0.65):
            if sc.is_asphalt(wx + dx, wz + dz):
                print(f"  [cycleway sign] skipped ({wx:.1f},{wz:.1f}): asphalt")
                return False
    g_min = _mk_props.footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.40)
    anchor_y = _mk_props.ground_prop_safely(sc.fsb, wx, wz, footprint_r=0.40, embed_m=0.24)
    z_bot = anchor_y - sc.anchor_y
    z_g = g_min - sc.anchor_y
    c_loc = sc.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    pole_top = height + 0.08
    # galvanized post with buried skirt
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    rad = math.radians(float(yaw_deg))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    # Disc plate centre
    pc_h = height - 0.38
    cz = z_g + pc_h
    R = 0.32
    front_d = 0.030
    back_d = 0.012
    nseg = 8
    # Front blue disc face (fan triangles) with white bicycle pictogram painted into the blue disc via UVs?
    # Use procedural StvoSignsAtlasDE round blue Z215 cell? No - custom Z229 needs blue disc + white bike.
    # We build clean two-layer disc: blue front disc + white rim ring + 3D white bicycle bars on front.
    def disc_fan(cx0, cy0, cz0, rad_, mat, facing=True, uv_scale=1.0):
        center = (cx0, cy0, cz0)
        ring = []
        for i in range(nseg):
            aa = 2.0 * math.pi * i / nseg
            ring.append((cx0 + rx * math.cos(aa) * rad_, cy0 + ry * math.cos(aa) * rad_, cz0 + math.sin(aa) * rad_))
        # radial plane normal along facing (fx, fy, 0)
        for i in range(nseg):
            jn = (i + 1) % nseg
            tri = (center, ring[i], ring[jn])
            e1 = (tri[1][0] - tri[0][0], tri[1][1] - tri[0][1], tri[1][2] - tri[0][2])
            e2 = (tri[2][0] - tri[0][0], tri[2][1] - tri[0][1], tri[2][2] - tri[0][2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            want = (fx, fy, 0.0) if facing else (-fx, -fy, 0.0)
            if nx_ * want[0] + ny_ * want[1] + nz_ * want[2] < 0.0:
                tri = (tri[0], tri[2], tri[1])
            idxs = [sc.mesh.add_vert(*p) for p in tri]
            sc.mesh.add_face(idxs, mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)

    # Back white rim + dark back disc
    disc_fan(lx + fx * (back_d - 0.004), ly + fy * (back_d - 0.004), cz, R + 0.022, "WhiteFrameDE", facing=False)
    disc_fan(lx + fx * back_d, ly + fy * back_d, cz, R, "SignBackDE", facing=False)
    # Front white rim ring (slightly proud) + blue inner disc
    disc_fan(lx + fx * (front_d - 0.008), ly + fy * (front_d - 0.008), cz, R, "WhiteFrameDE", facing=True)
    disc_fan(lx + fx * front_d, ly + fy * front_d, cz, R - 0.032, "IndSignBlue087", facing=True)
    # White bicycle pictogram (2 wheels as thin 8-seg rings + frame bars) on front face
    pfront = 0.036
    for w_off_u, w_r in ((-0.115, 0.078), (0.115, 0.078)):
        wcx, wcy = lx + fx * pfront + rx * w_off_u, ly + fy * pfront + ry * w_off_u
        wcz = cz - 0.095
        for i in range(8):
            a0, a1 = 2.0 * math.pi * i / 8.0, 2.0 * math.pi * (i + 1) / 8.0
            p0 = (wcx + rx * math.cos(a0) * w_r, wcy + ry * math.cos(a0) * w_r, wcz + math.sin(a0) * w_r)
            p1 = (wcx + rx * math.cos(a1) * w_r, wcy + ry * math.cos(a1) * w_r, wcz + math.sin(a1) * w_r)
            p2 = (wcx + rx * math.cos(a1) * (w_r - 0.022), wcy + ry * math.cos(a1) * (w_r - 0.022), wcz + math.sin(a1) * (w_r - 0.022))
            p3 = (wcx + rx * math.cos(a0) * (w_r - 0.022), wcy + ry * math.cos(a0) * (w_r - 0.022), wcz + math.sin(a0) * (w_r - 0.022))
            # orient front
            idxs = [sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
            e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]; ny_ = e1[2] * e2[0] - e1[0] * e2[2]; nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            if nx_ * fx + ny_ * fy < 0.0:
                idxs = [idxs[0], idxs[3], idxs[2], idxs[1]]
            sc.mesh.add_face(idxs, "WhiteFrameDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    # bicycle frame triangles/bars (simple 3 white quads + seat/handle)
    def front_quad(u0, y0, u1, y1):
        pts = [
            (lx + fx * pfront + rx * u0, ly + fy * pfront + ry * u0, cz + y0),
            (lx + fx * pfront + rx * u1, ly + fy * pfront + ry * u1, cz + y0),
            (lx + fx * pfront + rx * u1, ly + fy * pfront + ry * u1, cz + y1),
            (lx + fx * pfront + rx * u0, ly + fy * pfront + ry * u0, cz + y1),
        ]
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
        e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1], pts[3][2] - pts[0][2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]; ny_ = e1[2] * e2[0] - e1[0] * e2[2]; nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        if nx_ * fx + ny_ * fy < 0.0:
            idxs = [idxs[0], idxs[3], idxs[2], idxs[1]]
        sc.mesh.add_face(idxs, "WhiteFrameDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    front_quad(-0.10, 0.015, 0.095, 0.055)
    front_quad(-0.035, -0.10, 0.005, 0.02)
    front_quad(0.065, -0.11, 0.105, 0.06)
    front_quad(0.085, 0.055, 0.135, 0.085)
    front_quad(-0.13, 0.045, -0.07, 0.075)
    # mounting clamps
    for dz_c in (-0.14, 0.14):
        sc.mesh.add_box_world(sc.to_local(wx - 0.035, g_min + pc_h + dz_c - 0.018, wz - 0.035),
                              sc.to_local(wx + 0.035, g_min + pc_h + dz_c + 0.018, wz + 0.035),
                              "GalvSteelDE", skip_bottom=True)
    sc.prop_anchors.append({
        "kind": "stvo_Z229",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(g_min, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.24,
    })
    print(f"  [cycleway sign] placed Z229 ({wx:.1f},{wz:.1f}) yaw={yaw_deg:.1f} h={height:.2f}")
    return True


def add_curb_inlet_grate(sc, wx, wz, yaw_deg, l_w=0.62, w_w=0.36):
    """Flush cast-iron stormwater curb inlet grate with concrete collar frame on apron/sidewalk edge.
    Grounded 0.6-1.5 cm above live FSB; emits dark slatted grille + steel frame; lifts 0."""
    for dx in (-0.4, 0.0, 0.4):
        for dz in (-0.3, 0.0, 0.3):
            if sc.is_asphalt(wx + dx, wz + dz):
                return False
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    g_vals = []
    for fu in (-0.5, 0.0, 0.5):
        for fv in (-0.5, 0.0, 0.5):
            px = wx + ca * (fu * l_w) - sa * (fv * w_w)
            pz = wz + sa * (fu * l_w) + ca * (fv * w_w)
            g_vals.append(float(sc.ground_y(px, pz)))
    g_min, g_max = min(g_vals), max(g_vals)
    # concrete surround collar (flush slab, +0.018 m)
    emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, g_min - 0.06, g_max + 0.022, l_w + 0.20, w_w + 0.20, "concrete_conc", skip_bottom=True)
    # dark cast-iron grate frame
    emit_oriented_box(sc, wx, wz, rad, 0.0, 0.0, g_max + 0.016, g_max + 0.036, l_w, w_w, "IndDockDark087", skip_bottom=True)
    # 3 parallel steel grate bars slightly proud
    for k in range(3):
        fu = (-0.34 + k * 0.34) * l_w
        emit_oriented_box(sc, wx, wz, rad, fu, 0.0, g_max + 0.030, g_max + 0.050, 0.052, w_w - 0.04, "GalvSteelDE", skip_bottom=True)
    return True


def add_swale_culvert(sc, cx, cz, swale_dir, road_dir, half_w=1.42):
    """Grounded concrete culvert headwalls + galvanized culvert grates at a farm-track swale crossing.
    Automatically nudges outward along the swale until footprint is strictly off GM_ASPHALT."""
    tx, tz = float(swale_dir[0]), float(swale_dir[1])
    tl = math.hypot(tx, tz)
    tx, tz = tx / tl, tz / tl
    nx, nz = float(road_dir[0]), float(road_dir[1])
    nl = math.hypot(nx, nz)
    nx, nz = nx / nl, nz / nl
    # ensure n is perpendicular to t (Gram-Schmidt orthogonalized)
    dot = nx * tx + nz * tz
    nx -= dot * tx
    nz -= dot * tz
    nl = math.hypot(nx, nz)
    nx, nz = nx / nl, nz / nl
    # find clear outward offset along +t (where +t points OUTWARD from crossing toward embankment)
    off_ok = None
    for k in range(2, 70):
        off = k * 0.10
        clear = True
        # generous footprint margin: wingwall ends reach half_w + 0.22, slab half-depth reaches off +/- 0.30
        for u in (-half_w - 0.28, -half_w, 0.0, half_w, half_w + 0.28):
            for v in (off - 0.30, off - 0.12, off + 0.14, off + 0.30):
                px = cx + nx * u + tx * v
                pz = cz + nz * u + tz * v
                if sc.is_asphalt(px, pz):
                    clear = False
                    break
            if not clear:
                break
        if clear:
            off_ok = off
            break
    if off_ok is None:
        print(f"  [culvert] skipped ({cx:.1f},{cz:.1f}): no clear bank")
        return False
    # oriented box yaw so local u = road_dir (wall width), local v = outward face normal (+t)
    yaw = math.atan2(nz, nx)
    ca, sa = math.cos(yaw), math.sin(yaw)
    lvx, lvz = -sa, ca  # local +v axis in world xz
    sign_v = 1.0 if (lvx * tx + lvz * tz) >= 0.0 else -1.0

    def wpt(u, v, y):
        return (cx + nx * u + tx * v, y, cz + nz * u + tz * v)

    # sample ground across bank span (9 points)
    gs = []
    for u in (-half_w, -half_w * 0.5, 0.0, half_w * 0.5, half_w):
        for v in (off_ok - 0.18, off_ok + 0.18):
            px, pz = cx + nx * u + tx * v, cz + nz * u + tz * v
            gs.append(float(sc.ground_y(px, pz)))
    g_min = min(gs)
    g_max = max(gs)
    # local box helper: ou along road_dir, ov along local +v * sign_v (outward)
    def box(ou, ov, y0, y1, L, W, mat, skip_bottom=False):
        emit_oriented_box(sc, cx + tx * off_ok, cz + tz * off_ok, yaw, ou, ov * sign_v,
                          y0, y1, L, W, mat, skip_bottom=skip_bottom)

    # 1) Bottom concrete invert/sill slab spanning full width (buried -0.45 below g_min)
    box(0.0, 0.0, g_min - 0.45, g_max + 0.06, 2.0 * half_w + 0.48, 0.44, "concrete_conc")
    # 2) Twin concrete wingwall piers at lateral ends (individually grounded)
    for su in (-(half_w + 0.03), (half_w + 0.03)):
        g_p = float(sc.ground_y(*wpt(su, off_ok, 0)[0::2]))
        box(su, 0.0, g_p - 0.42, g_p + 0.62, 0.34, 0.42, "concrete_conc")
    # 3) Top concrete headwall lintel beam + granite/steel coping slab
    box(0.0, 0.0, g_max + 0.32, g_max + 0.66, 2.0 * half_w + 0.42, 0.46, "concrete_conc")
    box(0.0, 0.0, g_max + 0.66, g_max + 0.74, 2.0 * half_w + 0.52, 0.52, "concrete_conc")
    # 4) Dark recessed culvert opening face + galvanized steel grate
    mouth_w = 2.0 * half_w - 0.56
    mouth_y0 = g_min - 0.06
    mouth_y1 = g_max + 0.34
    front_v = off_ok + 0.235
    p_ref = wpt(0.0, front_v - 0.30, 0.5 * (mouth_y0 + mouth_y1))
    # darker mouth shadow backing quad
    hwm = mouth_w * 0.5
    mouth_pts = [
        wpt(-hwm, front_v, mouth_y0),
        wpt(hwm, front_v, mouth_y0),
        wpt(hwm, front_v, mouth_y1),
        wpt(-hwm, front_v, mouth_y1),
    ]
    emit_oriented_quad_uv(sc, mouth_pts, "IndDockDark087", [(0, 0), (1, 0), (1, 1), (0, 1)], p_ref)
    # galvanized grate frame + vertical bars + mid tie bar (4.5 cm proud of dark mouth)
    gv = off_ok + 0.275
    g_th = 0.065
    # top & bottom horizontal grate rails
    for gy in (mouth_y0 + 0.03, mouth_y1 - 0.03):
        box(0.0, gv, gy - 0.032, gy + 0.032, mouth_w + 0.10, 0.07, "GalvSteelDE")
    # right & left vertical frame members
    for su in (-hwm + 0.025, hwm - 0.025):
        box(su, gv, mouth_y0, mouth_y1, 0.055, 0.075, "GalvSteelDE")
    # 4 evenly spaced vertical galvanized grate bars
    for k in range(1, 5):
        bu = -hwm + mouth_w * k / 5.0
        box(bu, gv, mouth_y0 + 0.02, mouth_y1 - 0.02, 0.042, 0.065, "GalvSteelDE")
    # single mid horizontal cross-bar
    ymid = 0.5 * (mouth_y0 + mouth_y1)
    box(0.0, gv + 0.004, ymid - 0.022, ymid + 0.022, mouth_w - 0.06, 0.062, "GalvSteelDE")
    print(f"  [culvert] bank ({wpt(0, off_ok, 0)[0]:.1f},{wpt(0, off_ok, 0)[2]:.1f}) off={off_ok:.2f}m g=[{g_min:.2f},{g_max:.2f}]")
    return True


# ------------------------------------------------------------------------------
# Cycle 7 helpers: rural culvert guardrails/boulders/sedge, JOKA freight yard
# (docked trailers, tractor cabs, forklifts, pallets, rooftop JOKA signs) and
# north commercial street furniture (bike racks, waste bins, cart corrals).
# ------------------------------------------------------------------------------
def _swale_frame(cx, cz, swale_dir, road_dir):
    """Orthonormal swale frame identical to add_swale_culvert: (cx,cz,nx,nz,tx,tz)."""
    tx, tz = float(swale_dir[0]), float(swale_dir[1])
    tl = math.hypot(tx, tz)
    tx, tz = tx / tl, tz / tl
    nx, nz = float(road_dir[0]), float(road_dir[1])
    nl = math.hypot(nx, nz)
    nx, nz = nx / nl, nz / nl
    dot = nx * tx + nz * tz
    nx -= dot * tx
    nz -= dot * tz
    nl = math.hypot(nx, nz)
    nx, nz = nx / nl, nz / nl
    return (float(cx), float(cz), nx, nz, tx, tz)


def _swale_pt(fr, u, v):
    cx, cz, nx, nz, tx, tz = fr
    return (cx + nx * u + tx * v, cz + nz * u + tz * v)


def emit_boulder(sc, wx, wz, radius, height, yaw_deg=0.0, seed=1, mat="IndMossBasalt087"):
    """Low-poly faceted mossy basalt boulder (6-sided irregular prism + apex), buried base."""
    for ang in range(0, 360, 60):
        rr = radius * 1.05
        if sc.is_asphalt(wx + math.cos(math.radians(ang)) * rr, wz + math.sin(math.radians(ang)) * rr):
            return 0
    gy = float(sc.ground_y(wx, wz))
    rng = random.Random(int(seed))
    rot = math.radians(float(yaw_deg))
    n = 6
    bot, top = [], []
    for i in range(n):
        a = rot + 2.0 * math.pi * i / n + rng.uniform(-0.16, 0.16)
        rb = radius * rng.uniform(0.84, 1.04)
        rt = radius * rng.uniform(0.42, 0.62)
        bot.append((wx + math.cos(a) * rb, gy - 0.30 * height, wz + math.sin(a) * rb))
        top.append((wx + math.cos(a + 0.12) * rt, gy + height * rng.uniform(0.76, 1.0), wz + math.sin(a + 0.12) * rt))
    apex = (wx + 0.08 * radius, gy + height * 1.05, wz + 0.05 * radius)
    ref = sc.to_local(wx, gy + 0.25 * height, wz)

    def add_poly(pts_w, uvs):
        q = [sc.to_local(*p) for p in pts_w]
        cxq = sum(v[0] for v in q) / len(q)
        cyq = sum(v[1] for v in q) / len(q)
        czq = sum(v[2] for v in q) / len(q)
        e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
        e2 = (q[-1][0] - q[0][0], q[-1][1] - q[0][1], q[-1][2] - q[0][2])
        fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        if fn[0] * (cxq - ref[0]) + fn[1] * (cyq - ref[1]) + fn[2] * (czq - ref[2]) >= 0.0:
            q = list(reversed(q))
            uvs = list(reversed(uvs))
        idxs = [sc.mesh.add_vert(*p) for p in q]
        sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)

    for i in range(n):
        j = (i + 1) % n
        add_poly([bot[i], bot[j], top[j], top[i]], [(0, 0), (0.5, 0), (0.5, 0.45), (0, 0.45)])
        add_poly([top[i], top[j], apex], [(0.0, 0.45), (0.5, 0.45), (0.25, 0.9)])
    return 1


def add_sedge_cluster(sc, wx, wz, height=0.60, width=0.42, n_cards=4, seed=7):
    """Grounded alphaMode=MASK riparian sedge/reed card cluster (crossed vertical leaf cards)."""
    for dx, dz in ((0, 0), (width * 0.55, 0), (-width * 0.55, 0), (0, width * 0.55), (0, -width * 0.55)):
        if sc.is_asphalt(wx + dx, wz + dz):
            return 0
    gy = float(sc.ground_y(wx, wz))
    hv = height * 0.5
    cy = gy + hv * 0.86 - 0.06
    c_loc = sc.to_local(wx, cy, wz)
    rng = random.Random(int(seed))
    base = rng.uniform(0.0, math.pi)
    for k in range(n_cards):
        a = base + k * math.pi / n_cards + rng.uniform(-0.12, 0.12)
        u_vec = (math.cos(a), math.sin(a), rng.uniform(-0.06, 0.14))
        v_vec = (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 1.0)
        hu = width * rng.uniform(0.82, 1.10)
        hv_k = hv * rng.uniform(0.86, 1.06)
        mat = "BotanicalLeafMaskDE" if ((k + seed) % 3 != 0) else "BotanicalLeafDarkDE"
        sc.add_foliage_card(c_loc, u_vec, v_vec, hu, hv_k, mat_name=mat)
    return 1


def add_timber_guardrail(sc, ax, az, bx, bz, post_spacing=2.1, rail_hs=(0.46, 0.78), post_top=0.92, mat="IndWood087"):
    """Weathered timber trail guardrail: buried square posts + 2 ground-following horizontal rails."""
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 1.2:
        return 0
    # verify clearance along both sides of line
    ux, uz = dx / L, dz / L
    px_, pz_ = -uz, ux
    n_chk = max(2, int(math.ceil(L / 0.25)))
    for k in range(n_chk + 1):
        t = k / float(n_chk)
        x, z = ax + dx * t, az + dz * t
        for off in (-0.16, 0.0, 0.16):
            if sc.is_asphalt(x + px_ * off, z + pz_ * off):
                return 0
    yaw = math.atan2(dz, dx)
    n_seg = max(1, int(math.ceil(L / post_spacing)))
    stations = []
    for k in range(n_seg + 1):
        t = k / float(n_seg)
        sx, sz = ax + dx * t, az + dz * t
        stations.append((sx, sz, float(sc.ground_y(sx, sz))))
    cnt = 0
    for st_i, (sx, sz, gy) in enumerate(stations):
        # Cycle 8: post body ends slightly below top; weathered beveled cap frustum on top
        emit_oriented_box(sc, sx, sz, yaw, 0.0, 0.0, gy - 0.34, gy + post_top - 0.03, 0.14, 0.14, mat, skip_bottom=False)
        skew_x = 0.010 * math.sin(st_i * 1.9 + 0.7)
        skew_z = 0.010 * math.cos(st_i * 1.3 + 0.4)
        emit_bar_between(sc, (sx, gy + post_top - 0.045, sz),
                         (sx + skew_x, gy + post_top + 0.042, sz + skew_z),
                         0.150, 0.150, "IndWoodWeathered087", ref=(1.0, 0.0, 0.0),
                         end_scale=0.52, cap_b=True)
        cnt += 1
    for k in range(n_seg):
        sxa, sza, gya = stations[k]
        sxb, szb, gyb = stations[k + 1]
        ls = math.hypot(sxb - sxa, szb - sza)
        mx, mz = 0.5 * (sxa + sxb), 0.5 * (sza + szb)
        g_mid = 0.5 * (gya + gyb)
        ldx, ldz = (sxb - sxa) / ls, (szb - sza) / ls
        a_end = (k == 0)
        b_end = (k == n_seg - 1)
        for h in rail_hs:
            yc = g_mid + h
            if a_end or b_end:
                # Cycle 8: shorten terminal rail segment & add tapered weathered end nose past post
                trim_a = 0.17 if a_end else 0.0
                trim_b = 0.17 if b_end else 0.0
                new_ls = max(0.25, ls - trim_a - trim_b)
                shift = 0.5 * (trim_a - trim_b)
                cmx, cmz = mx + ldx * shift, mz + ldz * shift
                emit_oriented_box(sc, cmx, cmz, yaw, 0.0, 0.0, yc - 0.058, yc + 0.058, new_ls, 0.085, mat, skip_bottom=False)
                if a_end:
                    p_in = (sxa + ldx * 0.16, yc, sza + ldz * 0.16)
                    p_out = (sxa - ldx * 0.34, yc - 0.012, sza - ldz * 0.34)
                    emit_bar_between(sc, p_in, p_out, 0.086, 0.086, "IndWoodWeathered087",
                                     ref=(0.0, 1.0, 0.0), end_scale=0.40, cap_b=True)
                if b_end:
                    p_in = (sxb - ldx * 0.16, yc, szb - ldz * 0.16)
                    p_out = (sxb + ldx * 0.34, yc - 0.012, szb + ldz * 0.34)
                    emit_bar_between(sc, p_in, p_out, 0.086, 0.086, "IndWoodWeathered087",
                                     ref=(0.0, 1.0, 0.0), end_scale=0.40, cap_b=True)
            else:
                emit_oriented_box(sc, mx, mz, yaw, 0.0, 0.0, yc - 0.06, yc + 0.06, ls + 0.14, 0.085, mat, skip_bottom=False)
            cnt += 1
    return cnt


def _rect_pts_clear(sc, cx, cz, yaw_rad, L, W, step=0.35, annex_polys=()):
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    vx, vz = -sa, ca
    nu = max(2, int(math.ceil(L / step)))
    nv = max(2, int(math.ceil(W / step)))
    for i in range(nu + 1):
        u = -L * 0.5 + L * i / nu
        for j in range(nv + 1):
            v = -W * 0.5 + W * j / nv
            px = cx + ca * u + vx * v
            pz = cz + sa * u + vz * v
            if sc.is_asphalt(px, pz):
                return False
            for pb in annex_polys:
                if pb and poly_contains(pb, px, pz):
                    return False
    return True


def _pt_blocked_by_colliders(sc, x, z, pad=0.12):
    for c in sc.collision_boxes:
        if c["kind"] in ("vehicle", "prop", "bus_shelter", "nvv_stop_pylon", "hex_concrete_planter"):
            if _pt_in_coll(c, x, z, pad):
                return True
    return False


def emit_wheel_oriented(sc, cx, cz, yaw, ou, ov, y_center, radius, width, segs=8,
                        tire_mat="IndDockDark087", rim_mat="GalvSteelDE"):
    """Lean oriented vehicle wheel: tire ring + sidewalls + rim discs on both faces."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    vx, vz = -sa, ca

    def wpt(du, y, dv):
        return (cx + ca * (ou + du) + vx * (ov + dv), y, cz + sa * (ou + du) + vz * (ov + dv))

    ref = sc.to_local(*wpt(0.0, y_center, 0.0))

    def add_face(pts_w, mat, uvs, smooth=False):
        q = [sc.to_local(*p) for p in pts_w]
        cxq = sum(v[0] for v in q) / len(q)
        cyq = sum(v[1] for v in q) / len(q)
        czq = sum(v[2] for v in q) / len(q)
        e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
        e2 = (q[-1][0] - q[0][0], q[-1][1] - q[0][1], q[-1][2] - q[0][2])
        fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        if fn[0] * (cxq - ref[0]) + fn[1] * (cyq - ref[1]) + fn[2] * (czq - ref[2]) < 0.0:
            q = list(reversed(q))
            uvs = list(reversed(uvs))
        idxs = [sc.mesh.add_vert(*p) for p in q]
        sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)

    ring_in_b, ring_out_b = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        du, dy = math.cos(a) * radius, math.sin(a) * radius
        ring_in_b.append(wpt(du, y_center + dy, -width * 0.5))
        ring_out_b.append(wpt(du, y_center + dy, +width * 0.5))
    for i in range(segs):
        j = (i + 1) % segs
        add_face([ring_in_b[i], ring_out_b[i], ring_out_b[j], ring_in_b[j]], tire_mat,
                 [(0, 0), (0.2, 0), (0.2, 0.3), (0, 0.3)], smooth=True)

    rr = radius * 0.60
    for dv_side, sign in ((-width * 0.5 - 0.004, -1.0), (width * 0.5 + 0.004, 1.0)):
        ring_t = ring_in_b if sign < 0 else ring_out_b
        ring_r = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ring_r.append(wpt(math.cos(a) * rr, y_center + math.sin(a) * rr, dv_side))
        for i in range(segs):
            j = (i + 1) % segs
            add_face([ring_t[i], ring_t[j], ring_r[j], ring_r[i]], tire_mat,
                     [(0, 0), (0.2, 0), (0.2, 0.15), (0, 0.15)], smooth=False)
        ctr = wpt(0.0, y_center, dv_side + sign * 0.006)
        for i in range(segs):
            j = (i + 1) % segs
            add_face([ctr, ring_r[i], ring_r[j]], rim_mat, [(0.5, 0.5), (0, 0), (1, 0)], smooth=False)


def add_docked_trailer(sc, fr, u_c, L_box, d0=0.48, height_top=3.42, chk_id=None, annex_polys=()):
    """Regional semi-trailer backed perpendicular to a JOKA dock door: rear doors + lock rods
    against dock, landing legs at front, rear bogie wheels & mudflaps, side underrun bars,
    red/white reflective strips, blue corporate side band & rear yellow underride bar."""
    n = (fr["nx"], fr["nz"])
    yaw = math.atan2(n[1], n[0])
    ca, sa = math.cos(yaw), math.sin(yaw)
    cxw, _, czw = face_pt(fr, u_c, 0, d0 + L_box * 0.5)
    if not _rect_pts_clear(sc, cxw, czw, yaw, L_box + 0.15, 2.62, step=0.30, annex_polys=annex_polys):
        print(f"  [docked trailer] skipped face u={u_c:.1f}: footprint conflict")
        return 0
    vx, vz = -sa, ca

    def bx(ou, ov, ya, yb, L, W, mat, skip_bottom=False):
        emit_oriented_box(sc, cxw, czw, yaw, ou, ov, ya, yb, L, W, mat, skip_bottom=skip_bottom)

    gvals = []
    for iu in range(5):
        uu = -L_box * 0.5 + L_box * iu / 4.0
        for iv in (-1.25, 0.0, 1.25):
            px = cxw + ca * uu + vx * iv
            pz = czw + sa * uu + vz * iv
            gvals.append(float(sc.ground_y(px, pz)))
    y0 = min(gvals) - 0.015
    yt = y0 + height_top
    hl = L_box * 0.5
    # bogie twin tyres (rear third of trailer)
    for sv in (-1.08, 1.08):
        for ua in (-hl + 1.55, -hl + 2.42):
            bx(ua, sv, y0 + 0.04, y0 + 0.92, 0.72, 0.42, "IndDockDark087")
    # landing legs + feet (front third)
    for lv in (-0.82, 0.82):
        bx(hl - 1.85, lv, y0 - 0.22, y0 + 1.02, 0.16, 0.16, "GalvSteelDE")
        bx(hl - 1.85, lv, y0 - 0.04, y0 + 0.05, 0.36, 0.32, "IndDockDark087")
    # chassis rails
    bx(0.0, 0.0, y0 + 0.94, y0 + 1.20, L_box - 0.25, 2.36, "IndDockDark087")
    # side underrun guard bars
    for sv in (-1.33, 1.33):
        bx(-0.15, sv, y0 + 0.52, y0 + 0.60, L_box - 3.6, 0.06, "GalvSteelDE")
        bx(-0.15, sv, y0 + 0.80, y0 + 0.88, L_box - 3.6, 0.06, "GalvSteelDE")
    # cargo box + roof trim
    bx(0.0, 0.0, y0 + 1.20, yt, L_box, 2.56, "IndTrailerWhite087")
    bx(0.0, 0.0, yt - 0.04, yt + 0.025, L_box + 0.02, 2.58, "IndCorrGrey087")
    # blue corporate side band
    for sv in (-1.294, 1.294):
        bx(0.0, sv, y0 + 2.30, y0 + 2.46, L_box - 1.0, 0.035, "IndContBlue087")
    # red/white reflective strips along cargo box bottom edges (both sides)
    n_seg = 6
    seg_l = (L_box - 1.5) / n_seg
    for sv in (-1.296, 1.296):
        for k in range(n_seg):
            ou_k = -hl + 0.75 + (k + 0.5) * seg_l
            mat_k = "IndContRed087" if (k % 2 == 0) else "IndTrailerWhite087"
            bx(ou_k, sv, y0 + 1.22, y0 + 1.34, seg_l - 0.03, 0.025, mat_k)
    # rear doors (towards dock wall, local -u end) + dark frame + lock rods
    bx(-hl - 0.035, 0.0, y0 + 1.20, yt - 0.02, 0.07, 2.54, "IndDockDark087")
    for sv in (-0.63, 0.63):
        bx(-hl - 0.080, sv, y0 + 1.24, yt - 0.07, 0.04, 1.18, "IndCorrGrey087")
    for sv in (-0.88, -0.18, 0.18, 0.88):
        bx(-hl - 0.105, sv, y0 + 1.24, yt - 0.08, 0.035, 0.035, "GalvSteelDE")
    # rear underride bar + alternating red/white reflective segments
    bx(-hl - 0.10, 0.0, y0 + 0.46, y0 + 0.62, 0.10, 2.34, "IndDockDark087")
    for k in range(6):
        ov_k = -1.12 + (k + 0.5) * (2.24 / 6.0)
        mat_k = "IndContRed087" if (k % 2 == 0) else "IndTrailerWhite087"
        bx(-hl - 0.145, ov_k, y0 + 0.47, y0 + 0.61, 0.025, 0.34, mat_k)
    # rear mudflaps behind bogie tyres
    for sv in (-1.06, 1.06):
        bx(-hl + 1.02, sv, y0 + 0.24, y0 + 0.94, 0.05, 0.64, "IndDockDark087")
    if chk_id:
        sc.register_collision_box(chk_id, "prop", cxw, czw, L_box, 2.62, math.degrees(yaw), y0, height_top)
    return 1


def add_tractor_cab(sc, cx, cz, yaw_deg, cab_mat="IndTrailerWhite087", chk_id=None):
    """Sculpted European cab-over tractor unit (Sattelzugmaschine) with blue accent stripe,
    wind deflector, mirrors, fuel tank, exhaust stack, fifth wheel & 6 lean wheels."""
    yaw = math.radians(yaw_deg)
    if not _rect_pts_clear(sc, cx, cz, yaw, 5.95, 2.48, step=0.30):
        print(f"  [tractor] skipped ({cx:.1f},{cz:.1f}): footprint conflict")
        return 0
    ca, sa = math.cos(yaw), math.sin(yaw)
    vx, vz = -sa, ca

    def bx(ou, ov, ya, yb, L, W, mat, skip_bottom=False):
        emit_oriented_box(sc, cx, cz, yaw, ou, ov, ya, yb, L, W, mat, skip_bottom=skip_bottom)

    gvals = []
    for iu in (-2.6, 0.0, 2.6):
        for iv in (-1.1, 0.0, 1.1):
            gvals.append(float(sc.ground_y(cx + ca * iu + vx * iv, cz + sa * iu + vz * iv)))
    y0 = min(gvals) - 0.015
    # chassis + fifth wheel
    bx(0.0, 0.0, y0 + 0.52, y0 + 0.92, 5.55, 1.02, "IndDockDark087")
    bx(-1.45, 0.0, y0 + 0.92, y0 + 1.06, 1.30, 1.16, "IndBinDark087")
    bx(-1.45, 0.0, y0 + 1.06, y0 + 1.14, 0.16, 0.16, "GalvSteelDE")
    # fuel tank & battery box
    bx(-0.15, 1.16, y0 + 0.56, y0 + 0.94, 1.25, 0.42, "GalvSteelDE")
    bx(-0.15, -1.16, y0 + 0.56, y0 + 0.94, 0.95, 0.42, "IndDockDark087")
    # cab lower + upper + roof deflector
    bx(1.90, 0.0, y0 + 0.82, y0 + 2.10, 1.72, 2.42, cab_mat)
    bx(1.82, 0.0, y0 + 2.10, y0 + 3.05, 1.52, 2.28, cab_mat)
    bx(1.28, 0.0, y0 + 2.78, y0 + 3.32, 1.15, 2.05, "IndCorrGrey087")
    # blue accent stripe wrapping cab
    bx(1.90, 0.0, y0 + 1.24, y0 + 1.52, 1.75, 2.45, "IndContBlue087")
    # windshield + side windows + mirrors
    bx(2.605, 0.0, y0 + 2.20, y0 + 2.98, 0.05, 2.02, "IndDockDark087")
    for sv in (-1.155, 1.155):
        bx(2.03, sv, y0 + 2.18, y0 + 2.92, 0.98, 0.045, "IndDockDark087")
    for sv in (-1.0, 1.0):
        bx(2.40, sv * 1.24, y0 + 2.12, y0 + 2.60, 0.15, 0.16, "IndBinDark087")
        bx(2.40, sv * 1.09, y0 + 2.33, y0 + 2.41, 0.07, 0.28, "IndBinDark087")
    # grille, bumper, headlights, exhaust stack
    bx(2.785, 0.0, y0 + 1.04, y0 + 1.82, 0.06, 1.78, "IndDockDark087")
    bx(2.84, 0.0, y0 + 0.46, y0 + 0.74, 0.24, 2.30, "IndBinDark087")
    for sv in (-0.90, 0.90):
        bx(2.80, sv, y0 + 0.86, y0 + 1.03, 0.07, 0.34, "GalvSteelDE")
    bx(1.10, 1.16, y0 + 0.96, y0 + 3.18, 0.13, 0.13, "GalvSteelDE")
    # 6 wheels (front single, rear dual-width)
    for w_ou, w_ov, w_w in ((2.05, 1.10, 0.30), (2.05, -1.10, 0.30),
                            (-0.95, 1.08, 0.44), (-0.95, -1.08, 0.44),
                            (-1.72, 1.08, 0.44), (-1.72, -1.08, 0.44)):
        emit_wheel_oriented(sc, cx, cz, yaw, w_ou, w_ov, y0 + 0.52, 0.52, w_w, segs=8)
    if chk_id:
        sc.register_collision_box(chk_id, "prop", cx, cz, 5.95, 2.48, yaw_deg, y0, 3.36)
    return 1


def add_forklift(sc, wx, wz, yaw_deg, label_id=None):
    """Sculpted yellow counterbalance forklift (Stapler): overhead guard, mast, carriage,
    twin forks, counterweight, seat, beacon & 4 lean wheels."""
    yaw = math.radians(yaw_deg)
    if not _rect_pts_clear(sc, wx, wz, yaw, 3.18, 1.34, step=0.25):
        print(f"  [forklift] skipped ({wx:.1f},{wz:.1f}): footprint conflict")
        return 0
    ca, sa = math.cos(yaw), math.sin(yaw)
    vx, vz = -sa, ca

    def bx(ou, ov, ya, yb, L, W, mat, skip_bottom=False):
        emit_oriented_box(sc, wx, wz, yaw, ou, ov, ya, yb, L, W, mat, skip_bottom=skip_bottom)

    gvals = []
    for iu in (-1.4, 0.0, 1.4):
        for iv in (-0.55, 0.0, 0.55):
            gvals.append(float(sc.ground_y(wx + ca * iu + vx * iv, wz + sa * iu + vz * iv)))
    y0 = min(gvals) - 0.015
    # chassis/body + dark counterweight
    bx(-0.55, 0.0, y0 + 0.30, y0 + 0.98, 1.45, 1.10, "IndForkliftYellow087")
    bx(-1.32, 0.0, y0 + 0.34, y0 + 1.04, 0.50, 1.16, "IndBinDark087")
    # seat + backrest + steering column/wheel
    bx(-0.20, 0.0, y0 + 0.98, y0 + 1.30, 0.50, 0.46, "IndBinDark087", skip_bottom=True)
    bx(-0.50, 0.0, y0 + 0.98, y0 + 1.55, 0.12, 0.46, "IndBinDark087", skip_bottom=True)
    bx(0.24, 0.0, y0 + 0.98, y0 + 1.38, 0.07, 0.07, "IndBinDark087", skip_bottom=True)
    bx(0.18, 0.0, y0 + 1.36, y0 + 1.42, 0.10, 0.38, "IndBinDark087", skip_bottom=True)
    # overhead guard posts + roof rails
    for pu in (-0.72, 0.28):
        for pv in (-0.48, 0.48):
            bx(pu, pv, y0 + 0.98, y0 + 2.08, 0.055, 0.055, "IndBinDark087", skip_bottom=True)
    for pv in (-0.48, 0.48):
        bx(-0.22, pv, y0 + 2.04, y0 + 2.11, 1.22, 0.065, "IndBinDark087", skip_bottom=True)
    for pu in (-0.72, 0.28):
        bx(pu, 0.0, y0 + 2.05, y0 + 2.12, 0.065, 1.02, "IndBinDark087", skip_bottom=True)
    # amber beacon
    bx(-0.55, -0.30, y0 + 2.12, y0 + 2.27, 0.10, 0.10, "IndSignYellow087", skip_bottom=True)
    # mast twin channels + cross ties
    for pv in (-0.42, 0.42):
        bx(0.52, pv, y0 + 0.32, y0 + 2.36, 0.15, 0.11, "IndBinDark087", skip_bottom=True)
    for yt in (0.42, 1.97, 2.31):
        bx(0.52, 0.0, y0 + yt - 0.045, y0 + yt + 0.045, 0.10, 0.94, "IndBinDark087", skip_bottom=True)
    # carriage + twin forks
    bx(0.68, 0.0, y0 + 0.34, y0 + 1.12, 0.08, 0.98, "IndBinDark087", skip_bottom=True)
    for pv in (-0.30, 0.30):
        bx(0.74, pv, y0 + 0.34, y0 + 1.02, 0.10, 0.14, "GalvSteelDE", skip_bottom=True)
        bx(1.18, pv, y0 + 0.16, y0 + 0.24, 0.84, 0.15, "GalvSteelDE", skip_bottom=True)
    # 4 wheels
    for w_ou in (0.28, -0.95):
        for w_ov in (-0.50, 0.50):
            emit_wheel_oriented(sc, wx, wz, yaw, w_ou, w_ov, y0 + 0.27, 0.27, 0.20, segs=6,
                                tire_mat="IndBinDark087", rim_mat="GalvSteelDE")
    if label_id:
        sc.register_collision_box(label_id, "prop", wx, wz, 3.18, 1.34, yaw_deg, y0, 2.42)
    return 1


def add_pallet_stack(sc, wx, wz, yaw_deg, variant=0, chk_id=None):
    """Grounded wooden Euro pallet stack with cargo: 0=cardboard cartons, 1=shrink-wrapped
    block, 2=red/blue plastic distribution crates."""
    yaw = math.radians(yaw_deg)
    if not _rect_pts_clear(sc, wx, wz, yaw, 1.42, 1.24, step=0.25):
        print(f"  [pallet] skipped ({wx:.1f},{wz:.1f}): footprint conflict")
        return 0
    ca, sa = math.cos(yaw), math.sin(yaw)
    vx, vz = -sa, ca

    def bx(ou, ov, ya, yb, L, W, mat, skip_bottom=False):
        emit_oriented_box(sc, wx, wz, yaw, ou, ov, ya, yb, L, W, mat, skip_bottom=skip_bottom)

    gvals = []
    for iu in (-0.6, 0.0, 0.6):
        for iv in (-0.5, 0.0, 0.5):
            gvals.append(float(sc.ground_y(wx + ca * iu + vx * iv, wz + sa * iu + vz * iv)))
    y0 = min(gvals) - 0.01
    # pallet runners & deck boards
    for ov in (-0.40, 0.0, 0.40):
        bx(0.0, ov, y0 - 0.005, y0 + 0.09, 1.14, 0.10, "IndWood087", skip_bottom=True)
    for ov in (-0.42, -0.21, 0.0, 0.21, 0.42):
        bx(0.0, ov, y0 + 0.09, y0 + 0.15, 1.16, 0.145, "IndWood087", skip_bottom=True)
    if variant == 0:
        bx(-0.22, -0.08, y0 + 0.15, y0 + 0.78, 0.70, 0.62, "IndCardboard087", skip_bottom=True)
        bx(0.26, 0.02, y0 + 0.15, y0 + 0.60, 0.52, 0.60, "IndCardboard087", skip_bottom=True)
        bx(-0.20, -0.06, y0 + 0.78, y0 + 1.20, 0.56, 0.52, "IndCardboard087", skip_bottom=True)
    elif variant == 1:
        bx(0.0, 0.0, y0 + 0.15, y0 + 1.24, 1.06, 0.86, "IndTrailerWhite087", skip_bottom=True)
        bx(0.0, 0.0, y0 + 0.36, y0 + 0.48, 1.10, 0.90, "IndContBlue087", skip_bottom=True)
        bx(0.0, 0.0, y0 + 0.84, y0 + 0.96, 1.10, 0.90, "IndContBlue087", skip_bottom=True)
    else:
        for ou, ov, mat in ((-0.28, -0.22, "IndCartRed087"), (0.28, -0.22, "IndCartRed087"),
                            (-0.28, 0.22, "IndContBlue087"), (0.28, 0.22, "IndCartRed087")):
            bx(ou, ov, y0 + 0.15, y0 + 0.46, 0.54, 0.40, mat, skip_bottom=True)
        for ou, mat in ((-0.28, "IndContBlue087"), (0.28, "IndCartRed087")):
            bx(ou, 0.0, y0 + 0.46, y0 + 0.77, 0.54, 0.40, mat, skip_bottom=True)
    if chk_id:
        sc.register_collision_box(chk_id, "prop", wx, wz, 1.42, 1.24, yaw_deg, y0, 1.28)
    return 1


def add_roof_billboard(sc, bh, poly, y_deck, fi, u_c, width=16.0, d_in=1.9, sign_key="ShopSign_9fcb4a6214", label=""):
    """Bold JOKA rooftop corporate billboard standing above the parapet: 4 H-columns on
    concrete plinths, truss beams, navy backing board, two-sided 512x96 JOKA KASSEL faces,
    and 3 LED spotlight hoods."""
    fr = bh.faces[str(fi)]
    L_face = float(fr["L"])
    if u_c - width * 0.5 < 0.3 or u_c + width * 0.5 > L_face - 0.3:
        return 0
    yaw = math.atan2(fr["uz"], fr["ux"])
    ca, sa = math.cos(yaw), math.sin(yaw)
    vx, vz = -sa, ca
    cxw, _, czw = face_pt(fr, u_c, 0, -d_in)
    # ensure entire truss footprint stays inside roof polygon
    for su in (-width * 0.5 - 0.25, 0.0, width * 0.5 + 0.25):
        for sv in (-0.60, 0.0, 0.60):
            if not poly_inset_ok(poly, cxw + ca * su + vx * sv, czw + sa * su + vz * sv, 0.55):
                print(f"  [roof sign] skipped f{fi} u={u_c}: outside roof inset")
                return 0

    def wpt(a, b, y):
        return (cxw + ca * a + vx * b, y, czw + sa * a + vz * b)

    def bx(ou, ov, ya, yb, L, W, mat, skip_bottom=False):
        emit_oriented_box(sc, cxw, czw, yaw, ou, ov, ya, yb, L, W, mat, skip_bottom=skip_bottom)

    brd_h = width / 5.3333
    y_b0 = y_deck + 0.95
    y_b1 = y_b0 + brd_h
    ym = 0.5 * (y_b0 + y_b1)
    hw = width * 0.5
    # 4 steel H-columns on concrete plinths + horizontal truss beams behind board
    post_as = (-0.40 * width, -0.135 * width, 0.135 * width, 0.40 * width)
    for pa in post_as:
        bx(pa, -0.34, y_deck - 0.05, y_b1 + 0.14, 0.20, 0.20, "IndDockDark087", skip_bottom=True)
        bx(pa, -0.34, y_deck - 0.04, y_deck + 0.15, 0.56, 0.56, "concrete_conc", skip_bottom=True)
    for yb in (y_b0 - 0.08, ym, y_b1 + 0.02):
        bx(0.0, -0.34, yb - 0.07, yb + 0.07, width + 0.24, 0.16, "IndDockDark087", skip_bottom=True)
    # navy backing board + two textured faces
    bx(0.0, 0.0, y_b0 - 0.07, y_b1 + 0.07, width + 0.30, 0.34, "IndSignNavy087", skip_bottom=True)
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    ref_c = wpt(0.0, 0.0, ym)
    pts_f = [wpt(-hw, 0.176, y_b0), wpt(hw, 0.176, y_b0), wpt(hw, 0.176, y_b1), wpt(-hw, 0.176, y_b1)]
    pts_b = [wpt(hw, -0.176, y_b0), wpt(-hw, -0.176, y_b0), wpt(-hw, -0.176, y_b1), wpt(hw, -0.176, y_b1)]
    emit_oriented_quad_uv(sc, pts_f, sign_key, uvs, ref_c)
    emit_oriented_quad_uv(sc, pts_b, sign_key, uvs, ref_c)
    # 3 top LED spotlight hoods + arms
    for pa in (-0.30 * width, 0.0, 0.30 * width):
        bx(pa, 0.34, y_b1 + 0.03, y_b1 + 0.10, 0.07, 0.44, "IndCorrGrey087", skip_bottom=True)
        bx(pa, 0.50, y_b1 + 0.04, y_b1 + 0.22, 0.66, 0.24, "IndCorrGrey087", skip_bottom=True)
        bx(pa, 0.50, y_b1 + 0.005, y_b1 + 0.045, 0.48, 0.18, "IndSkylight087", skip_bottom=True)
    # ---- Cycle 8: truss lattice diagonals, rear catwalk with guard rails & maintenance ladder ----
    y_lo_t = y_b0 - 0.08
    for bi in range(3):
        pa_l, pa_r = post_as[bi], post_as[bi + 1]
        ins_u = 0.14
        for ya_t, yb_t in ((y_lo_t, ym), (ym, y_b1 + 0.02)):
            p_a = wpt(pa_l + ins_u, -0.455, ya_t + 0.07)
            p_b = wpt(pa_r - ins_u, -0.455, yb_t - 0.07)
            p_c = wpt(pa_l + ins_u, -0.455, yb_t - 0.07)
            p_d = wpt(pa_r - ins_u, -0.455, ya_t + 0.07)
            emit_bar_between(sc, p_a, p_b, 0.060, 0.060, "IndDockDark087", ref=(vx, 0.0, vz))
            emit_bar_between(sc, p_c, p_d, 0.060, 0.060, "IndDockDark087", ref=(vx, 0.0, vz))
    # rear service catwalk deck (behind columns at ov -1.46..-0.60), yellow toe strip, cantilever arms + knee braces
    y_ck = y_b0 - 0.12
    y_ck_top = y_ck + 0.07
    bx(0.0, -1.03, y_ck, y_ck_top, width + 0.24, 0.86, "IndWalkway087", skip_bottom=True)
    bx(0.0, -1.44, y_ck_top, y_ck_top + 0.13, width + 0.24, 0.055, "IndSignYellow087", skip_bottom=True)
    arm_ov = -0.90
    for pa in list(post_as) + [-(hw + 0.10), hw + 0.10]:
        bx(pa, arm_ov, y_ck - 0.20, y_ck - 0.10, 0.105, 1.16, "IndDockDark087", skip_bottom=True)
        emit_bar_between(sc, wpt(pa, -0.42, y_ck - 0.84), wpt(pa, -1.32, y_ck - 0.18),
                         0.068, 0.068, "IndDockDark087", ref=(vx, 0.0, vz))
    # outer guard rails along catwalk rear edge + end returns
    rail_ov = -1.46
    bx(0.0, rail_ov, y_ck_top + 0.92, y_ck_top + 0.99, width + 0.20, 0.060, "GalvSteelDE", skip_bottom=True)
    bx(0.0, rail_ov, y_ck_top + 0.46, y_ck_top + 0.51, width + 0.20, 0.048, "GalvSteelDE", skip_bottom=True)
    n_rp = max(5, int(round(width / 2.2)) + 1)
    for k_r in range(n_rp):
        ru = -(hw + 0.08) + (width + 0.16) * k_r / float(n_rp - 1)
        bx(ru, rail_ov, y_ck_top, y_ck_top + 0.99, 0.058, 0.058, "GalvSteelDE", skip_bottom=True)
    for eu in (-(hw + 0.10), hw + 0.10):
        bx(eu, rail_ov, y_ck_top + 0.92, y_ck_top + 0.99, 0.060, 0.86, "GalvSteelDE", skip_bottom=True)
        bx(eu, rail_ov, y_ck_top + 0.46, y_ck_top + 0.51, 0.048, 0.86, "GalvSteelDE", skip_bottom=True)
    # small galvanized maintenance ladder between the two middle columns (including top grab bends)
    lad_ov = -0.55
    for lu in (-0.25, 0.25):
        bx(lu, lad_ov, y_deck - 0.04, y_ck_top + 1.18, 0.058, 0.058, "GalvSteelDE", skip_bottom=True)
        emit_bar_between(sc, wpt(lu, lad_ov, y_ck_top + 1.16), wpt(lu, lad_ov - 0.32, y_ck_top + 1.27),
                         0.058, 0.058, "GalvSteelDE")
    for kr in range(4):
        yr = y_deck + 0.22 + kr * 0.24
        if yr > y_ck_top - 0.04:
            break
        bx(0.0, lad_ov, yr, yr + 0.042, 0.54, 0.046, "GalvSteelDE", skip_bottom=True)
    # ---- Cycle 9: ladder wall-tie brackets + half-hoop safety cage on upper ladder run ----
    for yt in (y_ck_top + 0.28, y_ck_top + 0.74):
        bx(0.0, -0.445, yt - 0.028, yt + 0.028, 0.62, 0.24, "GalvSteelDE", skip_bottom=True)
    cage_r = 0.36
    for yh in (y_ck_top + 0.22, y_ck_top + 0.72):
        p_l = wpt(-cage_r, lad_ov - 0.02, yh)
        p_lf = wpt(-cage_r, lad_ov - cage_r, yh)
        p_rf = wpt(cage_r, lad_ov - cage_r, yh)
        p_r = wpt(cage_r, lad_ov - 0.02, yh)
        emit_bar_between(sc, p_l, p_lf, 0.042, 0.042, "GalvSteelDE", ref=(0.0, 1.0, 0.0))
        emit_bar_between(sc, p_lf, p_rf, 0.042, 0.042, "GalvSteelDE", ref=(0.0, 1.0, 0.0))
        emit_bar_between(sc, p_rf, p_r, 0.042, 0.042, "GalvSteelDE", ref=(0.0, 1.0, 0.0))
    print(f"  [roof sign C7/C8/C9] placed f{fi} u={u_c:.1f} w={width:.1f} {label}")
    return 1


def add_bike_rack(sc, wx, wz, yaw_deg, length=2.4, n_hoops=3, label_id=None):
    """Galvanized German Reihenbuegel bike rack: hoops of 2 posts + rounded top rail on 2 base rails."""
    yaw = math.radians(yaw_deg)
    if not _rect_pts_clear(sc, wx, wz, yaw, length + 0.1, 0.86, step=0.25):
        return 0
    ca, sa = math.cos(yaw), math.sin(yaw)
    vx, vz = -sa, ca
    for su in (-0.5, 0.0, 0.5):
        for sv in (-0.4, 0.0, 0.4):
            px = wx + ca * su * length + vx * sv
            pz = wz + sa * su * length + vz * sv
            if _pt_blocked_by_colliders(sc, px, pz, 0.2):
                return 0
    gvals = [float(sc.ground_y(wx + ca * (-length * 0.5 + length * i / 4.0) + vx * (-0.34 + 0.68 * j / 2.0),
                               wz + sa * (-length * 0.5 + length * i / 4.0) + vz * (-0.34 + 0.68 * j / 2.0)))
             for i in range(5) for j in range(3)]
    y0 = min(gvals) - 0.01

    def bx(ou, ov, ya, yb, L, W, mat, skip_bottom=False):
        emit_oriented_box(sc, wx, wz, yaw, ou, ov, ya, yb, L, W, mat, skip_bottom=skip_bottom)

    for k in range(n_hoops):
        ou = -length * 0.5 + 0.30 + k * (length - 0.60) / max(1, n_hoops - 1)
        for sv in (-0.33, 0.33):
            bx(ou, sv, y0 - 0.06, y0 + 0.84, 0.06, 0.06, "GalvSteelDE", skip_bottom=True)
        bx(ou, 0.0, y0 + 0.79, y0 + 0.86, 0.065, 0.74, "GalvSteelDE", skip_bottom=True)
    for sv in (-0.33, 0.33):
        bx(0.0, sv, y0 + 0.05, y0 + 0.11, length - 0.15, 0.06, "GalvSteelDE", skip_bottom=True)
    if label_id:
        sc.register_collision_box(label_id, "prop", wx, wz, length + 0.1, 0.86, yaw_deg, y0, 0.90)
    return 1


def add_waste_bin(sc, wx, wz, yaw_deg, label_id=None):
    """Two-bay German sidewalk waste/recycling bin station on concrete plinth with lids & labels."""
    yaw = math.radians(yaw_deg)
    if not _rect_pts_clear(sc, wx, wz, yaw, 0.96, 0.54, step=0.2):
        return 0
    ca, sa = math.cos(yaw), math.sin(yaw)
    vx, vz = -sa, ca
    for su in (-0.36, 0.0, 0.36):
        for sv in (-0.18, 0.0, 0.18):
            if _pt_blocked_by_colliders(sc, wx + ca * su + vx * sv, wz + sa * su + vz * sv, 0.15):
                return 0
    gvals = [float(sc.ground_y(wx + ca * su + vx * sv, wz + sa * su + vz * sv))
             for su in (-0.45, 0.0, 0.45) for sv in (-0.23, 0.0, 0.23)]
    y0 = min(gvals) - 0.015

    def bx(ou, ov, ya, yb, L, W, mat, skip_bottom=False):
        emit_oriented_box(sc, wx, wz, yaw, ou, ov, ya, yb, L, W, mat, skip_bottom=skip_bottom)

    bx(0.0, 0.0, y0 - 0.04, y0 + 0.075, 0.92, 0.48, "concrete_conc", skip_bottom=True)
    for ou, lab_mat in ((-0.225, "IndSignBlue087"), (0.225, "IndSignYellow087")):
        bx(ou, 0.0, y0 + 0.07, y0 + 0.86, 0.42, 0.40, "IndBinDark087", skip_bottom=True)
        bx(ou, 0.0, y0 + 0.86, y0 + 0.925, 0.45, 0.44, "IndCorrGrey087", skip_bottom=True)
        bx(ou, 0.205, y0 + 0.44, y0 + 0.64, 0.22, 0.018, lab_mat, skip_bottom=True)
    if label_id:
        sc.register_collision_box(label_id, "prop", wx, wz, 0.96, 0.54, yaw_deg, y0, 0.95)
    return 1


def add_cart_corral(sc, wx, wz, yaw_deg, len_m=3.2, wid_m=1.25, n_carts=3, label_id=None):
    """Supermarket shopping-cart corral: galvanized tubular frame + nested red-handle carts."""
    yaw = math.radians(yaw_deg)
    if not _rect_pts_clear(sc, wx, wz, yaw, len_m + 0.1, wid_m + 0.1, step=0.30):
        return 0
    ca, sa = math.cos(yaw), math.sin(yaw)
    vx, vz = -sa, ca
    for su in (-0.5, 0.0, 0.5):
        for sv in (-0.5, 0.0, 0.5):
            if _pt_blocked_by_colliders(sc, wx + ca * su * len_m + vx * sv * wid_m,
                                        wz + sa * su * len_m + vz * sv * wid_m, 0.15):
                return 0
    gvals = [float(sc.ground_y(wx + ca * (-len_m * 0.5 + len_m * i / 4.0) + vx * (-wid_m * 0.5 + wid_m * j / 2.0),
                               wz + sa * (-len_m * 0.5 + len_m * i / 4.0) + vz * (-wid_m * 0.5 + wid_m * j / 2.0)))
             for i in range(5) for j in range(3)]
    y0 = min(gvals) - 0.015

    def bx(ou, ov, ya, yb, L, W, mat, skip_bottom=False):
        emit_oriented_box(sc, wx, wz, yaw, ou, ov, ya, yb, L, W, mat, skip_bottom=skip_bottom)

    hl, hw = len_m * 0.5, wid_m * 0.5
    for su in (-hl + 0.07, hl - 0.07):
        for sv in (-hw + 0.07, hw - 0.07):
            bx(su, sv, y0 - 0.06, y0 + 0.94, 0.055, 0.055, "GalvSteelDE", skip_bottom=True)
    for sv in (-hw + 0.07, hw - 0.07):
        bx(0.0, sv, y0 + 0.88, y0 + 0.94, len_m, 0.055, "GalvSteelDE", skip_bottom=True)
        bx(0.0, sv, y0 + 0.46, y0 + 0.52, len_m, 0.045, "GalvSteelDE", skip_bottom=True)
    for su in (-hl + 0.07, hl - 0.07):
        bx(su, 0.0, y0 + 0.88, y0 + 0.94, 0.055, wid_m, "GalvSteelDE", skip_bottom=True)
    # nested carts (lean cart body: basket, handle bar, underframe & wheel plinth + Cycle 8 wire rails & child-seat flap)
    for k in range(n_carts):
        ou = -hl + 0.62 + k * 0.22
        bx(ou + 0.04, 0.02, y0 + 0.46, y0 + 0.84, 0.56, 0.44, "GalvSteelDE", skip_bottom=True)
        bx(ou - 0.27, 0.02, y0 + 0.78, y0 + 0.97, 0.06, 0.50, "IndCartRed087", skip_bottom=True)
        bx(ou - 0.03, 0.02, y0 + 0.17, y0 + 0.23, 0.52, 0.42, "IndDockDark087", skip_bottom=True)
        bx(ou - 0.02, 0.02, y0 + 0.08, y0 + 0.17, 0.08, 0.40, "IndDockDark087", skip_bottom=True)
        # Cycle 8: wire-basket side rails (twin horizontal wire bars per side)
        for sv in (-0.218, 0.258):
            bx(ou + 0.04, sv, y0 + 0.60, y0 + 0.635, 0.52, 0.032, "GalvSteelDE", skip_bottom=True)
            bx(ou + 0.04, sv, y0 + 0.725, y0 + 0.76, 0.52, 0.032, "GalvSteelDE", skip_bottom=True)
        # child-seat backrest flap inside rear (-u) of basket + support ledge bar
        bx(ou - 0.175, 0.02, y0 + 0.62, y0 + 0.82, 0.042, 0.34, "IndCartRed087", skip_bottom=True)
        bx(ou - 0.115, 0.02, y0 + 0.60, y0 + 0.625, 0.13, 0.36, "GalvSteelDE", skip_bottom=True)
    if label_id:
        sc.register_collision_box(label_id, "prop", wx, wz, len_m + 0.1, wid_m + 0.1, yaw_deg, y0, 0.95)
    return 1


def check_clear_points(sc, pts, margin=0.0):
    for x, z in pts:
        if sc.is_asphalt(x, z):
            return False
    return True


def check_rect_grid_clear(sc, corners4, nu=6, nv=4):
    p0, p1, p2, p3 = corners4
    for i in range(nu + 1):
        u = i / float(nu)
        for j in range(nv + 1):
            v = j / float(nv)
            x = (1 - u) * (1 - v) * p0[0] + u * (1 - v) * p1[0] + u * v * p2[0] + (1 - u) * v * p3[0]
            z = (1 - u) * (1 - v) * p0[1] + u * (1 - v) * p1[1] + u * v * p2[1] + (1 - u) * v * p3[1]
            if sc.is_asphalt(x, z):
                return False
    return True


def add_apron_quad(sc, corners4, mat="concrete_conc", lift=0.020, nu_step=2.5, nv_step=2.5):
    """Smooth concrete apron grid grounded +lift (<= +0.025) above FSB, strictly off asphalt."""
    if not check_rect_grid_clear(sc, corners4, 8, 6):
        return False
    p0, p1, p2, p3 = corners4
    Lu = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    Lv = math.hypot(p3[0] - p0[0], p3[1] - p0[1])
    nu = max(2, int(math.ceil(Lu / nu_step)))
    nv = max(2, int(math.ceil(Lv / nv_step)))
    inv = 1.0 / sc.mesh.uv_meters

    def bilin(u, v):
        x = (1 - u) * (1 - v) * p0[0] + u * (1 - v) * p1[0] + u * v * p2[0] + (1 - u) * v * p3[0]
        z = (1 - u) * (1 - v) * p0[1] + u * (1 - v) * p1[1] + u * v * p2[1] + (1 - u) * v * p3[1]
        return x, z

    grid = []
    for iu in range(nu + 1):
        row = []
        u = iu / float(nu)
        for iv in range(nv + 1):
            v = iv / float(nv)
            x, z = bilin(u, v)
            gy = float(sc.ground_y(x, z))
            row.append((x, gy + lift, z))
        grid.append(row)
    for iu in range(nu):
        for iv in range(nv):
            a = grid[iu][iv]
            b = grid[iu + 1][iv]
            c = grid[iu + 1][iv + 1]
            d = grid[iu][iv + 1]
            locs = [sc.to_local(*p) for p in (a, b, c, d)]
            uvs = [(a[0] * inv, a[2] * inv), (b[0] * inv, b[2] * inv), (c[0] * inv, c[2] * inv), (d[0] * inv, d[2] * inv)]
            e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
            e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                pts_loc, uv4 = [locs[0], locs[1], locs[2], locs[3]], [uvs[0], uvs[1], uvs[2], uvs[3]]
            else:
                pts_loc, uv4 = [locs[0], locs[3], locs[2], locs[1]], [uvs[0], uvs[3], uvs[2], uvs[1]]
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_loc], mat, uvs=uv4, smooth=True)
    return True


def add_bay_rect(sc, cx, cz, yaw_deg, L, W, bays=6, surface="concrete_conc", with_cars=False):
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    corners = [
        (cx - ux * L * 0.5 - vx * W * 0.5, cz - uz * L * 0.5 - vz * W * 0.5),
        (cx + ux * L * 0.5 - vx * W * 0.5, cz + uz * L * 0.5 - vz * W * 0.5),
        (cx + ux * L * 0.5 + vx * W * 0.5, cz + uz * L * 0.5 + vz * W * 0.5),
        (cx - ux * L * 0.5 + vx * W * 0.5, cz - uz * L * 0.5 + vz * W * 0.5),
    ]
    if not check_rect_grid_clear(sc, corners, 10, 6):
        return None
    return sc.add_parking_bay(corners, bays=bays, angle_deg=90, surface=surface, with_cars=with_cars)


def make_sign(sc, text, bg_rgb, fg_rgb):
    return sc.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)


def _make_handel_sign_atlas(sc, key="ShopSign_Ks087HandelAtlas"):
    """Cycle 6: shared 512x192 baseline-SOF0 sign atlas holding 2x2 fascia signs
    (HANDEL / GEWERBE / GEWERBE_BLUE / HANDWERK) in a single JPEG texture, replacing
    separate ShopSign_*.jpg images in ks087_north_handel.glb and trimming image payload + material count."""
    cache_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache")
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, f"ks087_{key}.jpg")
    W, H = 512, 192
    im = _pil_image.new("RGB", (W, H), (24, 34, 46))
    dr = _pil_draw.Draw(im)
    # 2x2 tiles: each 256 x 96 with 4px internal padding
    tiles = [
        (0, 0, "HANDEL", (30, 56, 78), (246, 244, 236)),
        (256, 0, "GEWERBE", (42, 48, 56), (246, 244, 236)),
        (0, 96, "GEWERBE", (18, 74, 134), (248, 248, 244)),
        (256, 96, "HANDWERK", (34, 46, 62), (244, 242, 236)),
    ]
    fpath = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    try:
        font = _pil_font.truetype(fpath, 40)
    except Exception:
        font = _pil_font.load_default()
    for tx0, ty0, label, bg, fg in tiles:
        dr.rectangle([tx0 + 3, ty0 + 3, tx0 + 252, ty0 + 92], fill=bg)
        dr.rectangle([tx0 + 4, ty0 + 4, tx0 + 251, ty0 + 91], outline=fg, width=2)
        bb = dr.textbbox((0, 0), label, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text((tx0 + (256 - tw) // 2, ty0 + (96 - th) // 2 - bb[1]), label, font=font, fill=fg)
    im.save(path, format="JPEG", quality=72, progressive=False, subsampling=0)
    with open(path, "rb") as f:
        assert b"\xff\xc2" not in f.read()
    sc.mat_bank._proc_files[key] = path
    uvs = {
        "HANDEL": (0.01, 0.51, 0.49, 0.99),
        "GEWERBE": (0.51, 0.51, 0.99, 0.99),
        "GEWERBE_BLUE": (0.01, 0.01, 0.49, 0.49),
        "HANDWERK": (0.51, 0.01, 0.99, 0.49),
    }
    return {"key": key, "uvs": uvs}


def add_fascia_sign(sc, fr, u_c, y_bot, width_m, text, bg_rgb, fg_rgb, out_d=0.14, tex_key=None, uv_rect=None):
    """Crisp readable fascia sign panel (5.33:1 aspect matching 512x96 PIL texture) with backing frame."""
    if tex_key is None:
        sign_key = make_sign(sc, text, bg_rgb, fg_rgb)
        u0v, v0v, u1v, v1v = 0.0, 0.0, 1.0, 1.0
    else:
        sign_key = tex_key
        u0v, v0v, u1v, v1v = uv_rect if uv_rect else (0.0, 0.0, 1.0, 1.0)
    h = width_m / 5.3333
    y0, y1 = y_bot, y_bot + h
    u0, u1 = u_c - width_m * 0.5, u_c + width_m * 0.5
    # backing navy board slightly larger (+0.16m border)
    emit_face_box(sc, fr, u0 - 0.16, u1 + 0.16, y0 - 0.14, y1 + 0.14, 0.0, out_d - 0.03, "IndSignNavy087")
    # crisp textured face (uv 0..1) slightly proud of backing
    emit_face_quad(sc, fr, u0, u1, y0, y1, out_d, sign_key, uv_rect=(u0v, v0v, u1v, v1v))


def add_trailer(sc, cx, cz, yaw_deg, chk_id):
    """Parked semi-trailer (12.2 x 2.55 x 3.9 m) grounded via landing legs & wheel bogies."""
    ca, sa = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    # verify clear footprint + margin
    for du in (-6.6, 0.0, 6.6):
        for dv in (-1.9, 0.0, 1.9):
            x = cx + ca * du - sa * dv
            z = cz + sa * du + ca * dv
            if sc.is_asphalt(x, z):
                return False
    y0 = float(sc.ground_y(cx, cz))
    # landing legs (grounded -0.18m)
    for lv in (-0.82, 0.82):
        emit_oriented_box(sc, cx, cz, math.radians(yaw_deg), 4.4, lv, y0 - 0.18, y0 + 0.98, 0.18, 0.18, "GalvSteelDE")
    # wheel bogies (rear tri-axle blocks) grounded -0.02
    for lv in (-1.05, 1.05):
        emit_oriented_box(sc, cx, cz, math.radians(yaw_deg), -3.6, lv, y0 + 0.02, y0 + 0.96, 1.55, 0.42, "IndDockDark087")
    # chassis rails
    emit_oriented_box(sc, cx, cz, math.radians(yaw_deg), 0.0, 0.0, y0 + 0.92, y0 + 1.22, 11.9, 2.45, "IndDockDark087")
    # cargo box body
    emit_oriented_box(sc, cx, cz, math.radians(yaw_deg), -0.1, 0.0, y0 + 1.22, y0 + 3.86, 12.0, 2.55, "IndTrailerWhite087")
    # rear doors dark frame + front bulkhead trim
    emit_oriented_box(sc, cx, cz, math.radians(yaw_deg), -6.16, 0.0, y0 + 1.16, y0 + 3.86, 0.14, 2.56, "IndDockDark087")
    emit_oriented_box(sc, cx, cz, math.radians(yaw_deg), 5.96, 0.0, y0 + 1.16, y0 + 3.86, 0.14, 2.56, "IndCorrGrey087")
    # underride bar
    emit_oriented_box(sc, cx, cz, math.radians(yaw_deg), -6.12, 0.0, y0 + 0.48, y0 + 0.66, 0.12, 2.35, "IndSignYellow087")
    sc.register_collision_box(chk_id, "prop", cx, cz, 12.2, 2.6, yaw_deg, y0, 3.9)
    return True


def add_container(sc, cx, cz, yaw_deg, mat="IndContBlue087", chk_id=None):
    """Shipping container 6.06 x 2.44 x 2.59 m grounded with corner feet."""
    ca, sa = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    for du in (-3.3, 0.0, 3.3):
        for dv in (-1.5, 0.0, 1.5):
            x = cx + ca * du - sa * dv
            z = cz + sa * du + ca * dv
            if sc.is_asphalt(x, z):
                return False
    y0 = float(sc.ground_y(cx, cz))
    # 4 corner feet embedded -0.15
    for fu in (-2.85, 2.85):
        for fv in (-1.05, 1.05):
            emit_oriented_box(sc, cx, cz, math.radians(yaw_deg), fu, fv, y0 - 0.15, y0 + 0.22, 0.28, 0.28, "IndDockDark087")
    # main body
    emit_oriented_box(sc, cx, cz, math.radians(yaw_deg), 0.0, 0.0, y0 + 0.20, y0 + 2.79, 6.06, 2.44, mat)
    # top/bottom rails
    emit_oriented_box(sc, cx, cz, math.radians(yaw_deg), 0.0, 0.0, y0 + 0.20, y0 + 0.34, 6.10, 2.48, "IndDockDark087")
    emit_oriented_box(sc, cx, cz, math.radians(yaw_deg), 0.0, 0.0, y0 + 2.66, y0 + 2.80, 6.10, 2.48, "IndDockDark087")
    # corrugation ribs on long sides
    for ru in (-2.0, -1.0, 0.0, 1.0, 2.0):
        emit_oriented_box(sc, cx, cz, math.radians(yaw_deg), ru, -1.23, y0 + 0.32, y0 + 2.68, 0.14, 0.06, "IndDockDark087")
        emit_oriented_box(sc, cx, cz, math.radians(yaw_deg), ru, 1.23, y0 + 0.32, y0 + 2.68, 0.14, 0.06, "IndDockDark087")
    if chk_id:
        sc.register_collision_box(chk_id, "prop", cx, cz, 6.1, 2.5, yaw_deg, y0, 2.8)
    return True


# ==============================================================================
# Detailed building builder (exact polygons where road-clear, deep windows on all faces)
# ==============================================================================
# Per-building metadata: (sign_text, bg_rgb, fg_rgb, wall_mat, roof_mat, shopfront, score)
BLD_META = {
    2:  (None, (24, 36, 52), (240, 240, 236), "plaster_grey_de", "roof_metal_de", False, None),
    6:  ("SCHLOSSEREI SIEMON", (34, 46, 62), (246, 244, 236), "plaster_warm_de", "roof_metal_de", True, None),
    7:  ("LINSS", (146, 24, 24), (252, 250, 244), "plaster_grey_de", "roof_metal_de", False, None),
    8:  ("HANDWERK", (28, 44, 68), (244, 242, 236), "concrete_conc", "roof_metal_de", False, None),
    10: ("FOERCH", (156, 26, 30), (252, 250, 244), "plaster_cream_de", "roof_metal_de", False, None),
    11: (None, (24, 36, 52), (240, 240, 236), "plaster_cream_de", "roof_metal_de", False, None),
    12: (None, (24, 36, 52), (240, 240, 236), "plaster_grey_de", "roof_metal_de", False, None),
    13: (None, (24, 36, 52), (240, 240, 236), "plaster_grey_de", "roof_metal_de", False, None),
    15: ("GEWERBEHOF", (26, 46, 82), (246, 244, 238), "plaster_grey_de", "roof_metal_de", False, None),
    16: ("JOKA KASSEL", (0, 74, 146), (255, 255, 255), "plaster_grey_de", "roof_metal_de", False, "joka"),
    17: ("GEWERBEPARK", (26, 50, 84), (246, 244, 238), "concrete_conc", "roof_metal_de", False, None),
    18: ("HANDEL", (30, 56, 78), (246, 244, 236), "plaster_grey_de", "roof_metal_de", False, None),
    19: ("GEWERBE", (42, 48, 56), (246, 244, 236), "plaster_warm_de", "roof_metal_de", False, None),
    20: ("LOUIS SCHEUCH", (22, 92, 58), (250, 250, 244), "plaster_warm_de", "roof_metal_de", True, None),
    22: ("LAGERHALLE", (26, 46, 82), (246, 244, 238), "concrete_conc", "roof_metal_de", False, None),
    23: (None, (24, 36, 52), (240, 240, 236), "plaster_grey_de", "roof_metal_de", False, None),
    24: ("LOGISTIK", (24, 44, 78), (246, 244, 238), "concrete_conc", "roof_metal_de", False, None),
    25: ("LOGISTIK", (28, 48, 82), (246, 244, 238), "plaster_grey_de", "roof_metal_de", False, None),
    26: ("HANDEL", (30, 56, 78), (246, 244, 236), "plaster_cream_de", "roof_metal_de", False, None),
    27: ("WERKSTATT", (32, 46, 64), (246, 244, 236), "plaster_warm_de", "roof_metal_de", False, None),
    28: ("DEKRA", (10, 58, 128), (255, 255, 255), "plaster_cream_de", "roof_metal_de", False, None),
    29: ("GEWERBE", (42, 48, 56), (246, 244, 236), "concrete_conc", "roof_metal_de", False, None),
}


def building_poly(sc, bld, bbox, idx):
    raw = [(float(x), float(z)) for x, z in bld["polygon_world"]]
    if idx == 17:
        return clip_poly_zmax(raw, -1650.8)
    if idx in (6, 7, 8, 24):
        corners, _m = kbk.oriented_rect_from_poly(raw)
        shr = kbk.shrink_rect_clear_of_asphalt(sc, corners, bbox, margin_m=0.8)
        return [(float(x), float(z)) for x, z in shr] if shr else None
    if idx in (12, 13):
        # Shrink slightly about centroid so original annexes do not overlap JOKA hall or the road
        corners, _m = kbk.oriented_rect_from_poly(raw)
        cs = [(float(x), float(z)) for x, z in corners]
        cx = sum(x for x, z in cs) / 4.0
        cz = sum(z for x, z in cs) / 4.0
        sc_f = 0.90 if idx == 12 else 0.92
        return [(cx + (x - cx) * sc_f, cz + (z - cz) * sc_f) for x, z in cs]
    return clean_poly(raw)


def add_detailed_building(sc, bld, bbox, idx, wall_override=None, sign_size="normal", compact_windows=False,
                          deep_primary=False, office_entry=False, office_accent="IndAwningNavy087",
                          add_ladder=False, add_downspouts=False, secondary_shopfront=None,
                          add_fascia_strip=False, sign_atlas=None):
    meta = BLD_META.get(idx, (None, (24, 36, 52), (240, 240, 236), "plaster_grey_de", "roof_metal_de", False, None))
    sign_text, bg_rgb, fg_rgb, wall_mat, roof_mat, want_shop, special = meta
    if wall_override:
        wall_mat = wall_override
    poly = building_poly(sc, bld, bbox, idx)
    if not poly or len(poly) < 4:
        print(f"  [warn] bld {idx} poly failed")
        return None

    area = float(bld.get("area_m2") or 0.0)
    h_total = float(bld.get("height_m") or 8.0)
    if h_total <= 4.0:
        plinth_h = 0.40
        floors = 1
        floor_h = max(2.15, min(3.4, h_total - 0.55 - plinth_h))
    else:
        plinth_h = 0.65
        floors = max(1, int(round((h_total - 1.2) / 3.15)))
        floor_h = max(2.70, min(3.85, (h_total - 0.55 - plinth_h) / floors))

    bname = f"b_{idx:02d}_{str(bld.get('name') or 'hall').replace(' ', '_')[:18]}"
    bh = sc.add_building(
        poly, floors=floors, floor_h=floor_h, roof="flat", roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=plinth_h, mask=False, collider=True, name=bname,
    )

    # Identify primary faces: sorted by length. For long warehouse pick the longest face(s).
    edges = [(i, bh.faces[str(i)]["L"]) for i in range(bh.n_edges)]
    edges_sorted = sorted(edges, key=lambda t: -t[1])
    primary_edges = set()
    if edges_sorted:
        primary_edges.add(edges_sorted[0][0])
        if len(edges_sorted) > 1 and edges_sorted[1][1] >= 0.72 * edges_sorted[0][1] and area >= 1000:
            primary_edges.add(edges_sorted[1][0])

    # Deep recessed windows on ALL substantial faces (or ultra-lean compact framed windows for Cycle 3 north block)
    if not compact_windows:
        for i, L in edges:
            if L < 4.2:
                continue
            is_prim = i in primary_edges
            bays = max(1, min(6, int(round(L / 6.0))))
            if special == "joka":
                # JOKA: deep ribbon windows on the big NW/NW-SW walls, recessed atelier on others
                if is_prim and L >= 90:
                    bh.add_window_grid(str(i), floors=2, bays=max(3, min(5, int(L / 28))), style="ribbon", recess=0.14)
                elif L >= 10:
                    bh.add_window_grid(str(i), floors=2, bays=max(1, min(3, int(L / 16))), style="atelier", recess=0.13)
                continue
            if is_prim and area >= 650 and L >= 20 and floors >= 2:
                # Primary facade of substantial hall: deep recessed ribbon windows (1 floor on big faces to save tris)
                if area >= 1500:
                    bh.add_window_grid(str(i), floors=1, bays=max(3, min(5, bays)), style="ribbon", recess=0.12)
                else:
                    bh.add_window_grid(str(i), floors=min(floors, 2), bays=max(2, min(4, bays)), style="casement_de", recess=0.12)
            elif is_prim and floors >= 2:
                bh.add_window_grid(str(i), floors=min(floors, 2), bays=max(2, min(4, bays)), style="casement_de", recess=0.11)
            else:
                # Non-primary faces: deep recessed windows (atelier for cheaper large spans, casement for smaller)
                nfl = min(floors, 2) if area >= 400 else 1
                nb = max(1, min(4, int(round(L / (11.0 if L >= 22 else 8.5)))))
                if L >= 22:
                    bh.add_window_grid(str(i), floors=nfl, bays=nb, style="atelier", recess=0.11)
                else:
                    bh.add_window_grid(str(i), floors=nfl, bays=nb, style="casement_de", recess=0.10)

    # Cycle 4: selected north Handel buildings get TRUE deep recessed 3D windows on the primary street facade
    # (registered BEFORE bh.flush_faces so walls are cut around recessed apertures), while secondary faces stay compact.
    deep_fi = None
    if compact_windows and deep_primary and edges_sorted:
        for fi, L in edges_sorted[:1]:
            if L >= 16.0:
                nfl_deep = min(floors, 3)
                nb_deep = max(3, min(4, int(round(L / 9.5))))
                bh.add_window_grid(str(fi), floors=nfl_deep, bays=nb_deep, style="ribbon", recess=0.135)
                deep_fi = fi
                break

    # Shopfront for named medium trade businesses with upper floors
    did_shop = False
    shop_fi = None
    if want_shop and floors >= 2 and edges_sorted:
        fk = str(edges_sorted[0][0])
        L = edges_sorted[0][1]
        if L >= 8.0:
            gh = min(floor_h + 0.15, 3.45)
            bh.add_shopfront(fk, ground_h=gh, sign_text=sign_text, awning_color=None)
            did_shop = True
            shop_fi = edges_sorted[0][0]

    # Flush building faces & roof BEFORE placing attachments
    bh.flush_faces()

    # Ultra-lean crisp framed windows + sills on ALL non-deep faces (6 tris/window, THA7WindowAtlasDE)
    shop_meta = secondary_shopfront or {}
    shop_sec_fi = shop_meta.get("fi", None)
    if compact_windows:
        for i, L in edges:
            if L < 4.0 or i == deep_fi:
                continue
            is_prim = i in primary_edges
            bays = max(2, min(6, int(round(L / (7.5 if is_prim else 9.0)))))
            nfl = min(floors, 2) if L >= 12 else 1
            if shop_sec_fi is not None and i == shop_sec_fi:
                # Ground floor is occupied by the secondary shopfront portal; emit crisp upper-floor windows only
                if floors > 1:
                    nfl_up = min(floors - 1, 2)
                    _emit_compact_windows_rows(sc, bh, str(i), floors, list(range(1, 1 + nfl_up)), max(3, min(5, bays)))
            else:
                kbk._emit_compact_facade_windows(sc, bh, str(i), floors=nfl, bays=bays, with_shop_ground=False)

    # Cycle 5: crisp secondary street-visible shopfront/portal with awning & glazing on B18/B19/B29
    if compact_windows and secondary_shopfront:
        s_fi = secondary_shopfront.get("fi", None)
        if s_fi is None:
            # pick best secondary face (largest face != deep_fi, preferring street-facing SE/E/S normals)
            cands = [(fi, L) for fi, L in edges_sorted if fi != deep_fi and L >= 14.0]
            cands.sort(key=lambda t: -(t[1] + 4.0 * max(0.0, bh.faces[str(t[0])]["nx"] + bh.faces[str(t[0])]["nz"] * 0.5)))
            s_fi = cands[0][0] if cands else None
        if s_fi is not None:
            fr_s = bh.faces[str(s_fi)]
            Ls = float(fr_s["L"])
            sw = secondary_shopfront.get("width", min(Ls - 2.2, 12.6))
            uc = float(secondary_shopfront.get("u_frac", 0.5)) * Ls
            ok_sh = add_secondary_shopfront(
                sc, bh, fr_s, uc, sw,
                accent_mat=secondary_shopfront.get("accent", "IndAwningNavy087"),
                sign_text=secondary_shopfront.get("sign", sign_text),
                bg_rgb=secondary_shopfront.get("bg", bg_rgb),
                fg_rgb=secondary_shopfront.get("fg", fg_rgb),
                n_bays=secondary_shopfront.get("n_bays", 4),
                with_door=True,
                sign_atlas=sign_atlas,
            )
            print(f"  [secondary shopfront] b_{idx:02d} e{s_fi} L={Ls:.1f}: placed={ok_sh}")
            if ok_sh:
                # Architectural corner pilasters framing secondary facade corners
                for su in (0.11, Ls - 0.11):
                    emit_face_box(sc, fr_s, su - 0.09, su + 0.09, float(bh.plinth_top_y) - 0.15,
                                  float(bh.eave_y) + 0.05, 0.0, 0.095, "IndCorrGrey087")
        # Subtle navy/grey eave fascia accent band on the deep primary facade
        if deep_fi is not None and add_fascia_strip:
            fr_d = bh.faces[str(deep_fi)]
            Ld = float(fr_d["L"])
            y_f = float(bh.eave_y) - 0.28
            emit_face_box(sc, fr_d, 0.35, Ld - 0.35, y_f - 0.06, y_f + 0.06, 0.0, 0.065, "IndSignNavy087")
            emit_face_box(sc, fr_d, 0.35, Ld - 0.35, y_f - 0.12, y_f - 0.06, 0.0, 0.085, "IndCorrGrey087")
            # Ground-floor granite base trim band along primary street facade
            emit_face_box(sc, fr_d, 0.25, Ld - 0.25, float(bh.plinth_top_y) - 0.12,
                          float(bh.plinth_top_y) + 0.16, 0.0, 0.085, "granite_de")
            # Rooftop parapet ladder on primary facade
            add_wall_ladder(sc, fr_d, Ld, Ld * 0.84, float(bh.plinth_top_y), float(bh.eave_y) + 0.58)

    # Primary face frame (longest edge, or street-facing)
    prim_fi = edges_sorted[0][0]
    fr_p = bh.faces[str(prim_fi)]
    L_p = float(fr_p["L"])
    gy_door = float(sc.ground_y(*face_pt(fr_p, L_p * 0.5, 0, 1.5)[0::2]))

    # Fascia sign for buildings without shopfront
    if sign_text and not did_shop:
        sw = 16.0 if special == "joka" else (12.0 if L_p >= 40 else (9.0 if L_p >= 20 else 6.5))
        sh = sw / 5.3333
        # place near top of wall below parapet
        y_top = bh.eave_y - 0.25
        y_bot = y_top - sh
        u_c = L_p * 0.5
        if not special == "joka":
            # verify sign projection is not blocked by anything (it's high up on wall)
            if sign_atlas and sign_text in sign_atlas.get("uvs", {}):
                add_fascia_sign(sc, fr_p, u_c, y_bot, sw, sign_text, bg_rgb, fg_rgb, out_d=0.16,
                                tex_key=sign_atlas["key"], uv_rect=sign_atlas["uvs"][sign_text])
            else:
                add_fascia_sign(sc, fr_p, u_c, y_bot, sw, sign_text, bg_rgb, fg_rgb, out_d=0.16)
        else:
            # JOKA big readable signs on multiple facades
            add_fascia_sign(sc, fr_p, u_c, y_bot, sw, "JOKA KASSEL", bg_rgb, fg_rgb, out_d=0.18)

    # Loading dock doors + canopies + concrete apron on best clear dock face
    dock_fi = None
    dock_clear_d = 0.0
    for fi, L in edges_sorted:
        if L < 12.0:
            continue
        fr = bh.faces[str(fi)]
        d_clear = 14.0
        for frac in (0.15, 0.35, 0.55, 0.75, 0.9):
            u = L * frac
            d = 0.4
            while d < 12.0:
                px, _, pz = face_pt(fr, u, 0.0, d)
                if sc.is_asphalt(px, pz):
                    break
                d += 0.5
            d_clear = min(d_clear, d)
        if d_clear >= 3.6:
            dock_fi = fi
            dock_clear_d = d_clear
            break

    # Special extra JOKA neon/blue signage on multiple faces
    if special == "joka":
        # additional crisp JOKA KASSEL boards on NW wall and SW wall
        for fi, L in edges_sorted[:6]:
            if L >= 30.0:
                fr = bh.faces[str(fi)]
                if fi == prim_fi:
                    continue
                sw = min(18.0, L * 0.45)
                sh = sw / 5.3333
                add_fascia_sign(sc, fr, L * 0.5, bh.eave_y - 0.35 - sh, sw, "JOKA KASSEL", bg_rgb, fg_rgb, out_d=0.18)
                break

    if dock_fi is not None and not special == "joka":
        fr = bh.faces[str(dock_fi)]
        L = float(fr["L"])
        n_doors = max(2, min(6, int(L / 13.0)))
        margin = min(4.0, L * 0.12)
        span = max(1.0, L - 2.0 * margin)
        door_w = 3.2
        door_h = min(3.5, bh.eave_y - bh.plinth_top_y - 0.5) if floors <= 1 else 3.6
        # door ground y
        g0 = float(sc.ground_y(*face_pt(fr, L * 0.5, 0, 2.5)[0::2]))
        base_y = g0 + 0.06
        proj = min(2.6, max(1.4, dock_clear_d - 0.8))
        placed_doors = []
        for k in range(n_doors):
            u_c = margin + (k + 0.5) * span / n_doors
            # check ground & canopy out point off asphalt
            px_in = face_pt(fr, u_c, 0, 1.2)
            px_out = face_pt(fr, u_c, 0, proj + 0.3)
            if sc.is_asphalt(px_in[0], px_in[2]) or sc.is_asphalt(px_out[0], px_out[2]):
                continue
            u0, u1 = u_c - door_w * 0.5, u_c + door_w * 0.5
            # ribbed dark sectional door slightly proud of wall
            emit_face_quad(sc, fr, u0, u1, base_y, base_y + door_h, 0.08, "GarageDoorSteelDE", uv_scale=2.2)
            # dark frame
            emit_face_box(sc, fr, u0 - 0.14, u1 + 0.14, base_y + door_h, base_y + door_h + 0.18, 0.0, 0.18, "IndDockDark087")
            emit_face_box(sc, fr, u0 - 0.14, u0, base_y, base_y + door_h, 0.0, 0.16, "IndDockDark087")
            emit_face_box(sc, fr, u1, u1 + 0.14, base_y, base_y + door_h, 0.0, 0.16, "IndDockDark087")
            # yellow dock bollards both sides
            for bu in (u0 - 0.55, u1 + 0.55):
                bp = face_pt(fr, bu, 0, 1.25)
                if not sc.is_asphalt(bp[0], bp[2]):
                    by = float(sc.ground_y(bp[0], bp[2]))
                    b_p0 = sc.to_local(bp[0] - 0.13, by - 0.18, bp[2] - 0.13)
                    b_p1 = sc.to_local(bp[0] + 0.13, by + 1.15, bp[2] + 0.13)
                    sc.mesh.add_box_world(b_p0, b_p1, "IndSignYellow087", skip_bottom=False)
            placed_doors.append((u0, u1, u_c))
        if placed_doors:
            # canopy over all doors
            cu0 = max(0.6, placed_doors[0][0] - 0.8)
            cu1 = min(L - 0.6, placed_doors[-1][1] + 0.8)
            cy = base_y + door_h + 0.55
            # verify canopy outer edge clear of asphalt
            ok_can = True
            for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
                cx_o, _, cz_o = face_pt(fr, cu0 + (cu1 - cu0) * frac, 0, proj)
                if sc.is_asphalt(cx_o, cz_o):
                    ok_can = False
                    break
            if ok_can:
                emit_face_box(sc, fr, cu0, cu1, cy - 0.22, cy, 0.0, proj, "IndCorrGrey087")
                # support posts at outer corners
                for pu in (cu0 + 0.4, cu1 - 0.4):
                    pp = face_pt(fr, pu, 0, proj - 0.35)
                    if not sc.is_asphalt(pp[0], pp[2]):
                        pgy = float(sc.ground_y(pp[0], pp[2]))
                        p0 = sc.to_local(pp[0] - 0.11, pgy - 0.25, pp[2] - 0.11)
                        p1 = sc.to_local(pp[0] + 0.11, cy - 0.22, pp[2] + 0.11)
                        sc.mesh.add_box_world(p0, p1, "GalvSteelDE", skip_bottom=False)
            # concrete dock apron in front of doors
            ad = min(max(2.2, proj + 0.4), dock_clear_d - 0.9)
            if ad >= 1.8 and (cu1 - cu0) >= 3.0:
                corners = [
                    face_pt(fr, cu0, 0, 0.35)[0::2],
                    face_pt(fr, cu1, 0, 0.35)[0::2],
                    face_pt(fr, cu1, 0, 0.35 + ad)[0::2],
                    face_pt(fr, cu0, 0, 0.35 + ad)[0::2],
                ]
                add_apron_quad(sc, corners, mat="concrete_conc", lift=0.020)

    # Rooftop HVAC units & skylight strips on all halls (area >= 300)
    y_deck = bh.eave_y + 0.14
    if area >= 300.0 and special != "joka":
        cx_b = sum(p[0] for p in poly) / len(poly)
        cz_b = sum(p[1] for p in poly) / len(poly)
        # building orientation from longest edge
        fr0 = bh.faces[str(edges_sorted[0][0])]
        ang = math.atan2(fr0["uz"], fr0["ux"])
        ca, sa = math.cos(ang), math.sin(ang)
        placed_hvac = []
        # try HVAC grid points
        for k in range(8 if area >= 1500 else 4):
            du = ((k % 3) - 1) * min(10.0, max(4.0, L_p * 0.16))
            dv = ((k / 3.0) - 0.8) * 7.5
            # vary offsets across k
            du2 = (-1 + (k % 3)) * (5.5 if area < 1500 else 9.0) + (k // 3) * 1.5
            dv2 = (((k // 3) % 2) * 2 - 1) * (4.0 if area < 1500 else 6.5)
            hx = cx_b + ca * du2 - sa * dv2
            hz = cz_b + sa * du2 + ca * dv2
            if not poly_inset_ok(poly, hx, hz, 3.2):
                continue
            if any(math.hypot(hx - ax, hz - az) < 7.0 for ax, az in placed_hvac):
                continue
            placed_hvac.append((hx, hz))
            emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck - 0.03, y_deck + 1.25, 3.2, 2.2, "IndHVAC087")
            emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck + 1.25, y_deck + 1.42, 1.8, 1.2, "IndDockDark087")
            if len(placed_hvac) >= (4 if area >= 1500 else 2):
                break
        # skylight strips parallel to building
        if area >= 700:
            n_strips = 3 if area >= 2000 else 2
            for si in range(n_strips):
                dv = (si - (n_strips - 1) * 0.5) * 6.5
                sx = cx_b - sa * dv
                sz = cz_b + ca * dv
                if not poly_inset_ok(poly, sx, sz, 4.0):
                    continue
                # verify endpoints inside roof
                pA = (sx - ca * 5.0, sz - sa * 5.0)
                pB = (sx + ca * 5.0, sz + sa * 5.0)
                if poly_inset_ok(poly, pA[0], pA[1], 2.0) and poly_inset_ok(poly, pB[0], pB[1], 2.0):
                    emit_oriented_box(sc, sx, sz, ang, 0, 0, y_deck - 0.04, y_deck + 0.40, 10.0, 1.9, "IndSkylight087")
                    emit_oriented_box(sc, sx, sz, ang, 0, 0, y_deck - 0.04, y_deck + 0.48, 10.3, 2.15, "IndCorrGrey087")

    # ---- Cycle 4: trade-office entrance awnings/steps, wall ladders & parapet downspouts ----
    if not compact_windows and (office_entry or add_ladder or add_downspouts):
        cand_faces = [fi for fi, L in edges_sorted if L >= 9.0 and fi != shop_fi]
        if office_entry and not did_shop:
            cand_faces_first = [fi for fi, L in edges_sorted if L >= 9.0]
        else:
            cand_faces_first = cand_faces
        if office_entry:
            placed_entry = False
            for fi in cand_faces_first + cand_faces:
                fr_e = bh.faces[str(fi)]
                Le = float(fr_e["L"])
                for frac in (0.5, 0.34, 0.66, 0.22, 0.78):
                    if add_office_entry(sc, bh, fr_e, Le * frac, accent_mat=office_accent):
                        placed_entry = True
                        break
                if placed_entry:
                    break
            print(f"  [office entry] b_{idx:02d}: placed={placed_entry}")
        if add_ladder:
            placed_l = False
            for fi, L in edges_sorted:
                if L < 12.0:
                    continue
                fr_l = bh.faces[str(fi)]
                for u_frac in (0.82, 0.18, 0.72, 0.28):
                    if add_wall_ladder(sc, fr_l, L, L * u_frac, float(bh.plinth_top_y), float(bh.eave_y) + 0.55):
                        placed_l = True
                        break
                if placed_l:
                    break
            print(f"  [wall ladder] b_{idx:02d}: placed={placed_l}")
        if add_downspouts:
            nd = 0
            for fi, L in edges_sorted:
                if L < 10.0:
                    continue
                fr_d = bh.faces[str(fi)]
                for u in (0.08 * L, 0.92 * L):
                    if nd < 4 and add_wall_downspout(sc, fr_d, u, float(bh.plinth_top_y), float(bh.eave_y)):
                        nd += 1

    return bh


# ==============================================================================
# Tree placement helper
# ==============================================================================
def place_tree_spaced(sc, x, z, species="linden", scale=0.95, yaw=0.0, min_sep=7.5, bbox_margin=2.0, clear_r=1.2):
    if x < SECTOR_BBOX[0] + bbox_margin or x > SECTOR_BBOX[1] - bbox_margin:
        return False
    if z < SECTOR_BBOX[2] + bbox_margin or z > SECTOR_BBOX[3] - bbox_margin:
        return False
    for dx in (-clear_r, 0.0, clear_r):
        for dz in (-clear_r, 0.0, clear_r):
            if sc.is_asphalt(x + dx, z + dz):
                return False
    for tx, tz in GLOBAL_TREES:
        if math.hypot(x - tx, z - tz) < min_sep:
            return False
    sc.add_tree((round(x, 2), round(z, 2)), species=species, scale=round(scale, 2), yaw_deg=float(yaw))
    GLOBAL_TREES.append((float(x), float(z)))
    return True


# ==============================================================================
# Sub-block builders
# ==============================================================================
def build_west_rural(spec):
    eid, title, bbox = "ks087_west_rural", "KS-087 West Meadow Langes Feld Edge", (4450.0, 4675.0, -2350.0, -1650.0)
    x0, x1, z0, z1 = bbox
    anc_x, anc_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    rad = min(460.0, max(180.0, math.hypot(x1 - x0, z1 - z0) * 0.55 + 30.0))
    sc = MapScene(name="ks087_west_rural", tiles=TILES, anchor_xz=(round(anc_x, 2), round(anc_z, 2)), radius=round(rad, 1), mask_bounds=bbox)
    register_mats(sc)

    # Organic alphaMode="MASK" wild hedgerows (field boundaries & Gewerbe edge), verified clear of asphalt
    hedge_lines = [
        # East meadow boundary (transition to Gewerbe) — segmented with natural farm-track gaps
        ([(4664.0, -1756.0), (4664.0, -1786.0)], 1.65, 1.15, "wild_shrub_slope", 101),
        ([(4664.0, -1800.0), (4664.0, -1836.0)], 1.55, 1.15, "wild_shrub_slope", 102),
        ([(4664.0, -1860.0), (4664.0, -1888.0)], 1.60, 1.20, "privet_trimmed", 103),
        ([(4664.0, -1910.0), (4664.0, -1924.0)], 1.55, 1.15, "wild_shrub_slope", 111),
        ([(4664.0, -1952.0), (4664.0, -1984.0)], 1.65, 1.20, "wild_shrub_slope", 104),
        ([(4664.0, -2002.0), (4664.0, -2040.0)], 1.65, 1.20, "wild_shrub_slope", 105),
        ([(4658.0, -2134.0), (4658.0, -2174.0)], 1.70, 1.25, "wild_shrub_slope", 106),
        ([(4658.0, -2212.0), (4656.0, -2248.0)], 1.60, 1.20, "privet_trimmed", 107),
        # Cross-field drainage/hedge lines in the meadow
        ([(4498.0, -2192.0), (4528.0, -2197.0)], 1.50, 1.15, "wild_shrub_slope", 108),
        ([(4508.0, -1858.0), (4534.0, -1862.0)], 1.45, 1.10, "wild_shrub_slope", 109),
        ([(4474.0, -1984.0), (4498.0, -1987.0)], 1.40, 1.05, "privet_trimmed", 110),
    ]
    hedge_tris_m = 0.0
    for pts, h, w, style, seed in hedge_lines:
        # sample safety
        safe = True
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(2, int(L / 1.2))
            dx, dz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            nx, nz = -dz, dx
            for k in range(n + 1):
                t = k / float(n)
                cx = a[0] + (b[0] - a[0]) * t
                cz = a[1] + (b[1] - a[1]) * t
                for lat in (-1.0, 0.0, 1.0):
                    if sc.is_asphalt(cx + nx * lat, cz + nz * lat):
                        safe = False
                        break
                if not safe:
                    break
            if not safe:
                break
        if safe:
            sc.add_hedge(pts, height=h, width=w, style=style, seed=seed)
            for i in range(len(pts) - 1):
                hedge_tris_m += math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        else:
            print(f"  [warn] rural hedge {seed} skipped (asphalt)")

    # Fence posts along field track edge (R2 corridor, clear ground)
    rng = random.Random(8702)
    for k in range(7):
        fx = 4482.0 + k * 14.0
        fz = -2170.0 + k * 1.5 + (3.0 if k % 2 else -3.0)
        if sc.is_asphalt(fx, fz):
            continue
        gy = float(sc.ground_y(fx, fz))
        p0 = sc.to_local(fx - 0.09, gy - 0.22, fz - 0.09)
        p1 = sc.to_local(fx + 0.09, gy + 1.05, fz + 0.09)
        sc.mesh.add_box_world(p0, p1, "IndWood087", skip_bottom=False)

    # Rural concrete drainage culvert headwalls & farm-track marker posts (adds PBR normalTexture + DOP20 field-edge detail)
    for ci, (cx, cz) in enumerate([
        (4650.0, -2112.0), (4640.0, -2128.0), (4662.0, -2108.0), (4622.0, -2134.0), (4596.0, -2150.0),
    ]):
        if sc.is_asphalt(cx, cz):
            continue
        gy = float(sc.ground_y(cx, cz))
        for dx in (-1.3, 0.0, 1.3):
            for dz in (-0.8, 0.0, 0.8):
                if sc.is_asphalt(cx + dx, cz + dz):
                    continue
        p0 = sc.to_local(cx - 1.1, gy - 0.35, cz - 0.6)
        p1 = sc.to_local(cx + 1.1, gy + 0.75, cz + 0.6)
        sc.mesh.add_box_world(p0, p1, "concrete_conc", skip_bottom=False)
        # twin wing walls angled outward
        for sx in (-1, 1):
            w0 = sc.to_local(cx + sx * 1.05 - 0.25, gy - 0.25, cz - 1.1)
            w1 = sc.to_local(cx + sx * 1.55 + 0.25, gy + 0.55, cz - 0.2)
            sc.mesh.add_box_world(w0, w1, "concrete_conc", skip_bottom=False)

    # Dense but well-spaced native tree belts (>= 7.5 m apart, zero baked tris)
    species_pool = ["oak", "birch", "linden", "oak", "linden", "birch", "conifer"]
    ti = 0
    # 1) West boundary belt along x ~ 4462..4492
    for k in range(32):
        zz = -1692.0 - k * 20.5 + rng.uniform(-4.0, 4.0)
        xx = 4462.0 + (k % 3) * 11.0 + rng.uniform(-3.0, 3.0)
        sp = species_pool[(k + 0) % len(species_pool)]
        if place_tree_spaced(sc, xx, zz, sp, 0.88 + 0.32 * rng.random(), rng.uniform(0, 360)):
            ti += 1
    # 2) South boundary belt along z ~ -2332..-2342, x 4462..4672
    for k in range(13):
        xx = 4462.0 + k * 17.0 + rng.uniform(-3.0, 3.0)
        zz = -2330.0 - (k % 2) * 7.0 + rng.uniform(-2.0, 2.0)
        sp = species_pool[(k + 3) % len(species_pool)]
        if place_tree_spaced(sc, xx, zz, sp, 0.85 + 0.35 * rng.random(), rng.uniform(0, 360)):
            ti += 1
    # 3) East transition belt along x ~ 4658..4672 (outside buildings, clear of R10 track gap)
    for k in range(24):
        zz = -1710.0 - k * 26.5 + rng.uniform(-5.0, 5.0)
        xx = 4660.0 + (k % 2) * 8.0 + rng.uniform(-2.5, 2.5)
        if -2125.0 < zz < -2095.0:
            continue  # keep farm track crossing open
        sp = species_pool[(k + 1) % len(species_pool)]
        if place_tree_spaced(sc, xx, zz, sp, 0.90 + 0.30 * rng.random(), rng.uniform(0, 360)):
            ti += 1
    # 4) Interior meadow copses / field-edge trees
    interior_pts = [
        (4535, -1770), (4560, -1805), (4585, -1845), (4550, -1915), (4610, -1948),
        (4565, -2020), (4615, -2058), (4530, -2125), (4580, -2225), (4615, -2265),
        (4565, -2290), (4505, -2230), (4520, -2040), (4595, -1885), (4630, -2150),
        (4540, -1965), (4625, -1765), (4495, -1915),
    ]
    for k, (xx, zz) in enumerate(interior_pts):
        sp = species_pool[(k + 2) % len(species_pool)]
        if place_tree_spaced(sc, xx + rng.uniform(-6, 6), zz + rng.uniform(-6, 6), sp, 0.90 + 0.35 * rng.random(), rng.uniform(0, 360)):
            ti += 1

    # ---- Cycle 3: subtle drainage swale strip winding across the meadow ----
    swale_pts = [
        (4538.0, -1738.0), (4572.0, -1788.0), (4558.0, -1842.0), (4592.0, -1892.0),
        (4568.0, -1952.0), (4602.0, -2002.0), (4578.0, -2062.0), (4548.0, -2118.0),
        (4522.0, -2172.0), (4546.0, -2232.0), (4538.0, -2292.0),
    ]
    swale_len = 0.0
    for si in range(len(swale_pts) - 1):
        ax, az = swale_pts[si]
        bx, bz = swale_pts[si + 1]
        L = math.hypot(bx - ax, bz - az)
        n_sub = max(2, int(math.ceil(L / 1.8)))
        ux, uz = (bx - ax) / L, (bz - az) / L
        nx, nz = -uz, ux
        # cross-section: outer shoulder (2.6m) -> inner ditch bed (1.15m) -> outer shoulder
        half_w = 1.65
        bed_hw = 0.62
        rows = []
        for k in range(n_sub + 1):
            t = k / float(n_sub)
            cx = ax + (bx - ax) * t
            cz = az + (bz - az) * t
            # gentle organic meander +/- 1.2m
            meander = math.sin((si * 1.7 + t * math.pi * 1.6)) * 0.9
            cx += nx * meander
            cz += nz * meander
            row = []
            for lat_frac in (-1.0, -0.45, 0.0, 0.45, 1.0):
                lat = lat_frac * half_w
                px, pz = cx + nx * lat, cz + nz * lat
                gy = float(sc.ground_y(px, pz))
                row.append((px, gy, pz, abs(lat_frac)))
            rows.append(row)
        for k in range(n_sub):
            r0, r1 = rows[k], rows[k + 1]
            # skip cell if any corner sits on asphalt
            if any(sc.is_asphalt(p[0], p[2]) for p in r0 + r1):
                continue
            for j in range(4):
                a, b, c, d = r0[j], r0[j + 1], r1[j + 1], r1[j]
                is_bed = (j == 1 or j == 2)
                mat = "IndSwaleBed087" if is_bed else "IndSwaleGrass087"
                lift = 0.016 if is_bed else 0.013
                pa = sc.to_local(a[0], a[1] + lift, a[2])
                pb = sc.to_local(b[0], b[1] + lift, b[2])
                pc = sc.to_local(c[0], c[1] + lift, c[2])
                pd = sc.to_local(d[0], d[1] + lift, d[2])
                lq = [pa, pb, pc, pd]
                e1 = [lq[1][i] - lq[0][i] for i in range(3)]
                e2 = [lq[3][i] - lq[0][i] for i in range(3)]
                # world y == local y? in mapkit local Y is up (w2b shifts x,z, y stays y)
                # ensure upward
                nxv = e1[2] * e2[0] - e1[0] * e2[2]
                if nxv < 0.0:
                    lq = [lq[0], lq[3], lq[2], lq[1]]
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in lq], mat,
                                 uvs=[(0.0, 0.0), (0.35, 0.0), (0.35, 0.9), (0.0, 0.9)], smooth=True)
            swale_len += math.hypot(r1[2][0] - r0[2][0], r1[2][2] - r0[2][2])
    # short sedge/reed fringe tufts along the swale banks (grounded MASK hedge strips)
    for pts, h, w, seed in [
        ([(4548.0, -1812.0), (4552.0, -1838.0)], 0.55, 1.05, 120),
        ([(4580.0, -1912.0), (4588.0, -1942.0)], 0.52, 1.00, 121),
        ([(4560.0, -2028.0), (4552.0, -2060.0)], 0.58, 1.10, 122),
        ([(4526.0, -2152.0), (4538.0, -2178.0)], 0.50, 1.00, 123),
        ([(4542.0, -2256.0), (4540.0, -2284.0)], 0.55, 1.05, 124),
    ]:
        ok_s = True
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            for k in range(5):
                t = k / 4.0
                px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                if sc.is_asphalt(px, pz) or sc.is_asphalt(px + 1.0, pz) or sc.is_asphalt(px - 1.0, pz):
                    ok_s = False
                    break
            if not ok_s:
                break
        if ok_s:
            sc.add_hedge(pts, height=h, width=w, style="wild_shrub_slope", seed=seed)
            hedge_tris_m += math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])

    def near_swale(x, z, r=3.2):
        for i in range(len(swale_pts) - 1):
            ax, az = swale_pts[i]
            bx, bz = swale_pts[i + 1]
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / (L * L)))
            if math.hypot(x - (ax + dx * t), z - (az + dz * t)) < r:
                return True
        return False

    # 5) Cycle 3: +22–25 native mixed-species trees in meadow copses & field margins
    copse_pts = [
        (4510, -1712), (4538, -1748), (4566, -1722), (4602, -1710), (4626, -1742),
        (4498, -1788), (4526, -1806), (4588, -1802), (4618, -1828), (4486, -1842),
        (4512, -1878), (4566, -1872), (4602, -1870), (4632, -1902), (4502, -1938),
        (4544, -1972), (4618, -1992), (4522, -2002), (4490, -2042), (4568, -2098),
        (4610, -2142), (4492, -2122), (4592, -2198), (4628, -2222), (4512, -2218),
    ]
    added_copse = 0
    for k, (xx, zz) in enumerate(copse_pts):
        jx = xx + rng.uniform(-3.5, 3.5)
        jz = zz + rng.uniform(-3.5, 3.5)
        if near_swale(jx, jz, 3.0):
            jx += 4.0
        sp = ["birch", "oak", "linden", "conifer", "alder" if False else "oak", "linden", "birch"][k % 7]
        if place_tree_spaced(sc, jx, jz, sp, 0.85 + 0.38 * rng.random(), rng.uniform(0, 360)):
            added_copse += 1
            ti += 1

    print(f"[KS-087] west_rural: hedges_len~{hedge_tris_m:.0f}m, trees={ti} (interior+{added_copse}), swale_len~{swale_len:.0f}m")

    # ---- Cycle 5: galvanized culvert grates & concrete headwalls at the 2 farm-track swale crossings ----
    # Crossing 1: swale seg (4592,-1892)->(4568,-1952) crosses R2 track (Am Keilsberg, dir=(+0.87,-0.49))
    add_swale_culvert(sc, 4588.1, -1901.8, swale_dir=(-0.37, -0.93), road_dir=(0.87, -0.49), half_w=1.42)
    # Crossing 2: swale seg (4578,-2062)->(4548,-2118) crosses Hamburger Strasse R30 (dir=(+0.99,-0.07))
    add_swale_culvert(sc, 4549.5, -2115.2, swale_dir=(0.47, 0.88), road_dir=(0.99, -0.07), half_w=1.42)

    # ---- Cycle 7: culvert flanking weathered timber trail guardrails, mossy basalt boulders & sedge/reed clusters ----
    # Identical swale frames to add_swale_culvert; every rail line/stone/reed verified off GM_ASPHALT.
    fr_c0 = _swale_frame(4588.1, -1901.8, (-0.37, -0.93), (0.87, -0.49))
    fr_c1 = _swale_frame(4549.5, -2115.2, (0.47, 0.88), (0.99, -0.07))
    rail_count = 0
    for fr_r, u0, v0, u1, v1 in [
        # Crossing 1 (Am Keilsberg farm track): roadside guardrail + both culvert-wing bank rails
        (fr_c0, -7.4, -3.05, 7.4, -3.05),
        (fr_c0, 2.40, 2.90, 2.40, 7.60),
        (fr_c0, -2.40, 2.90, -2.40, 7.60),
        # Crossing 2 (Hamburger Strasse R30): roadside rail + both bank rails
        (fr_c1, 0.50, -3.40, 8.20, -3.40),
        (fr_c1, 2.10, 4.80, 2.10, 9.80),
        (fr_c1, -2.20, 3.20, -2.20, 7.80),
    ]:
        a = _swale_pt(fr_r, u0, v0)
        b = _swale_pt(fr_r, u1, v1)
        rail_count += add_timber_guardrail(sc, a[0], a[1], b[0], b[1], post_spacing=2.9, rail_hs=(0.46, 0.78), post_top=0.92)
    boulder_count = 0
    for ci_b, fr_b, u_b, v_b, r_b, h_b in [
        (0, fr_c0, -4.2, 3.4, 0.75, 0.62), (1, fr_c0, -3.4, 6.4, 0.90, 0.74),
        (2, fr_c0, 4.4, 6.4, 0.95, 0.78), (3, fr_c0, 3.4, 8.6, 0.75, 0.62),
        (4, fr_c0, -3.6, 8.5, 0.70, 0.58), (5, fr_c0, 4.4, 5.2, 0.72, 0.60),
        (6, fr_c1, -4.0, 4.8, 0.85, 0.70), (7, fr_c1, -3.2, 7.0, 0.70, 0.56),
        (8, fr_c1, 3.6, 8.2, 0.90, 0.72), (9, fr_c1, -4.4, 8.0, 0.65, 0.54),
        (10, fr_c1, 4.6, 9.8, 0.70, 0.56),
        # Cycle 9: 4 extra mossy basalt boulders along outer culvert banks
        (11, fr_c0, -5.2, 4.9, 0.72, 0.60), (12, fr_c0, 0.2, 9.6, 0.68, 0.56),
        (13, fr_c1, -5.2, 6.2, 0.74, 0.62), (14, fr_c1, 0.2, 10.6, 0.66, 0.54),
    ]:
        x_b, z_b = _swale_pt(fr_b, u_b, v_b)
        boulder_count += emit_boulder(sc, x_b, z_b, r_b, h_b, yaw_deg=float(ci_b * 47 + 12), seed=871 + ci_b)
    sedge_count = 0
    for ci_s, fr_s, u_s, v_s, h_s, w_s in [
        (0, fr_c0, 1.95, 3.5, 0.62, 0.44), (1, fr_c0, -1.95, 3.6, 0.58, 0.42),
        (2, fr_c0, 1.95, 5.2, 0.66, 0.46), (3, fr_c0, -1.95, 5.3, 0.60, 0.42),
        (4, fr_c0, 1.90, 6.9, 0.64, 0.44), (5, fr_c0, -1.90, 7.0, 0.58, 0.42),
        (6, fr_c1, 1.78, 5.0, 0.60, 0.42), (7, fr_c1, -1.78, 5.0, 0.56, 0.40),
        (8, fr_c1, 1.78, 6.6, 0.64, 0.44), (9, fr_c1, -1.78, 6.7, 0.60, 0.42),
        (10, fr_c1, 1.76, 8.4, 0.58, 0.40),
    ]:
        x_s, z_s = _swale_pt(fr_s, u_s, v_s)
        sedge_count += add_sedge_cluster(sc, x_s, z_s, height=h_s, width=w_s, n_cards=4, seed=820 + ci_s)
    # Cycle 8: 3 taller meadow-edge riparian reed clumps (0.95-1.25 m) along the swale banks
    tall_reeds = 0
    for ci_t, fr_t, u_t, v_t, h_t, w_t in [
        (0, fr_c0, -1.95, 9.6, 1.14, 0.56),
        (1, fr_c0, 1.95, 10.4, 1.26, 0.60),
        (2, fr_c1, 1.78, 10.6, 1.20, 0.58),
    ]:
        x_t, z_t = _swale_pt(fr_t, u_t, v_t)
        tall_reeds += add_sedge_cluster(sc, x_t, z_t, height=h_t, width=w_t, n_cards=5, seed=840 + ci_t)
    # Cycle 9: weathered timber duckboard approach pad bridging the swale outlet at culvert c0
    pad_planks = 0
    cnx, cnz = fr_c0[2], fr_c0[3]
    pad_yaw = math.atan2(cnz, cnx)
    pad_org_x, pad_org_z = _swale_pt(fr_c0, 0.0, 3.80)
    for k_pl in range(6):
        v_pl = 3.34 + k_pl * 0.185
        px_pl, pz_pl = _swale_pt(fr_c0, 0.012 * math.sin(k_pl * 1.7), v_pl)
        ov_pl = 3.80 - v_pl
        g_pl = min(float(sc.ground_y(*_swale_pt(fr_c0, uu, v_pl))) for uu in (-1.05, 0.0, 1.05))
        mat_pl = "IndWoodWeathered087" if (k_pl % 2 == 0) else "IndWood087"
        skew = 0.004 * math.sin(k_pl * 2.3)
        emit_oriented_box(sc, pad_org_x, pad_org_z, pad_yaw + skew, 0.02, ov_pl, g_pl - 0.10, g_pl + 0.095, 2.36 + 0.04 * math.cos(k_pl * 1.9), 0.168, mat_pl, skip_bottom=False)
        pad_planks += 1
    for ru_p in (-0.82, 0.82):
        emit_oriented_box(sc, pad_org_x, pad_org_z, pad_yaw, ru_p, 0.02, g_pl - 0.20, g_pl + 0.032, 0.115, 1.16, "IndWood087", skip_bottom=False)
    print(f"[KS-087] west_rural C7/C8/C9: guardrail_boxes={rail_count}, boulders={boulder_count}, sedge_clusters={sedge_count}, tall_reeds={tall_reeds}, pad_planks={pad_planks}")
    return build_and_spec(sc, eid, title, bbox)


def add_yard_details_west_nord(sc, blds_by_id):
    # Trailer & container yards + concrete bays around Louis Scheuch / DEKRA / B17
    # 1) Louis Scheuch (B20): East/south clear yard apron + parked trailer
    add_apron_quad(sc, [(4812.0, -1858.0), (4828.0, -1865.0), (4820.0, -1882.0), (4804.0, -1875.0)])
    # parking bays along clear west side of B20 (Cycle 3: populated)
    populate_bay_cars(sc, 4695.0, -1775.0, 0.0, 18.0, 5.0, bays=6,
                      slots=[0, 3],
                      styles=["sedan", "wagon", "van", "sedan", "wagon", "sedan"],
                      colors=[(192, 195, 198), (34, 38, 44), (134, 36, 34), (36, 68, 122), (212, 208, 196), (94, 100, 106)])
    add_bay_rect(sc, 4695.0, -1775.0, 0.0, 18.0, 5.0, bays=6, surface="concrete_conc", with_cars=False)
    add_container(sc, 4818.0, -1868.0, 29.0, "IndContBlue087", "cont_wn_0")
    # 2) DEKRA (B28): front parking/apron + bays (Cycle 3: populated)
    add_apron_quad(sc, [(4866.0, -1790.0), (4878.0, -1796.0), (4872.0, -1808.0), (4860.0, -1802.0)])
    populate_bay_cars(sc, 4885.0, -1790.0, 0.0, 16.0, 4.8, bays=5,
                      slots=[1, 4],
                      styles=["wagon", "sedan", "van", "sedan", "wagon"],
                      colors=[(134, 36, 34), (212, 208, 196), (34, 38, 44), (192, 195, 198), (36, 68, 122)])
    add_bay_rect(sc, 4885.0, -1790.0, 0.0, 16.0, 4.8, bays=5, surface="concrete_conc", with_cars=False)
    add_container(sc, 4880.0, -1800.0, 30.0, "IndContRed087", "cont_wn_1")
    # 3) B17 south apron along z=-1738 clear stretch + bays (Cycle 3: populated)
    add_apron_quad(sc, [(4890.0, -1748.0), (4965.0, -1754.0), (4963.0, -1766.0), (4888.0, -1760.0)])
    populate_bay_cars(sc, 4925.0, -1788.0, 0.0, 18.0, 4.8, bays=6,
                      slots=[0, 3, 5],
                      styles=["van", "sedan", "wagon", "sedan", "van", "sedan"],
                      colors=[(36, 68, 122), (192, 195, 198), (34, 38, 44), (94, 100, 106), (134, 36, 34), (212, 208, 196)])
    add_bay_rect(sc, 4925.0, -1788.0, 0.0, 18.0, 4.8, bays=6, surface="concrete_conc", with_cars=False)
    # 4) B25 yard trailer/container bays
    add_bay_rect(sc, 5010.0, -1915.0, 58.0, 16.0, 4.8, bays=5, surface="concrete_conc", with_cars=False) if False else None
    add_container(sc, 5020.0, -1902.0, 58.0, "IndContBlue087", "cont_wn_2")
    # gravel/concrete yard pad around B25 south
    add_apron_quad(sc, [(4960.0, -1898.0), (5010.0, -1902.0), (5008.0, -1914.0), (4958.0, -1910.0)])

    # ---- Cycle 3: galvanized chain-link parcel perimeter fences between interior Gewerbe courtyards ----
    # (clear-run verified; blocked/asphalt panels are skipped automatically)
    _ensure_chainlink_mat(sc)
    fence_lines = [
        # south parcel boundary along z=-1883 (west portion) and interior yard dividers
        [(4680.0, -1883.0), (4780.0, -1883.0)],
        # west lease boundary along x=4702 (extended south past cleared B17 corner to south fence)
        [(4702.0, -1883.0), (4702.0, -1838.0)],
        # outer west parcel boundary along x=4682 (continuous long run replaced truncated segments)
        [(4682.0, -1883.0), (4682.0, -1760.0)],
        [(4682.0, -1860.0), (4702.0, -1860.0)],
        # west lease boundary north stub along x=4702
        [(4702.0, -1744.0), (4702.0, -1690.0)],
        [(4682.0, -1720.0), (4702.0, -1720.0)],
        # interior divider between DEKRA / B20 / B25 open yards
        [(4732.0, -1796.0), (4782.0, -1834.0)],
        # east/south parcel dividers near B25 (replaced prev fully-blocked diagonal)
        [(5008.0, -1888.0), (5016.0, -1888.0)],
        [(4950.0, -1885.0), (4966.0, -1885.0)],
        [(4960.0, -1888.0), (4960.0, -1864.0)],
    ]
    fp = total_pan = 0
    for pts in fence_lines:
        p_, q_ = add_chainlink_fence(sc, pts, height=1.90, post_step=3.0)
        fp += p_
        total_pan += q_
    print(f"  [west_nord fence] posts={fp}, panels={total_pan}")


def add_yard_details_west_sued(sc):
    # Parked trailers & containers in west_sued yards (all verified clear)
    add_trailer(sc, 4846.0, -1966.0, 26.0, "trailer_ws_0")
    add_container(sc, 4814.0, -1953.0, 30.0, "IndContBlue087", "cont_ws_0")
    add_container(sc, 4832.0, -1982.0, 26.0, "IndContRed087", "cont_ws_1")
    # Cycle 3: populate selected clear slots on Linss/Foerch yard bay
    populate_bay_cars(sc, 4870.0, -1982.0, 28.0, 16.0, 4.8, bays=5,
                      slots=[1, 4],
                      styles=["sedan", "wagon", "van", "sedan", "wagon"],
                      colors=[(192, 195, 198), (134, 36, 34), (34, 38, 44), (36, 68, 122), (212, 208, 196)])
    add_bay_rect(sc, 4870.0, -1982.0, 28.0, 16.0, 4.8, bays=5, surface="concrete_conc", with_cars=False)
    add_bay_rect(sc, 4844.0, -1918.0, 30.0, 15.0, 4.8, bays=5, surface="concrete_conc", with_cars=False) if False else None
    # concrete aprons near Linss / Förch
    add_apron_quad(sc, [(4760.0, -1978.0), (4805.0, -1998.0), (4800.0, -2008.0), (4755.0, -1988.0)])
    # Cycle 3: open south logistics yard — extra concrete apron + parked cars/vans
    add_apron_quad(sc, [(4736.0, -2032.0), (4812.0, -2032.0), (4812.0, -2062.0), (4736.0, -2062.0)], lift=0.018, nu_step=4.0, nv_step=4.0)
    ys_parked = 0
    for wx, wz, yaw_bl, st, col in [
        (4748.0, -2047.0, 0.0, "van", (212, 208, 196)),
        (4764.0, -2047.0, 0.0, "sedan", (34, 38, 44)),
        (4788.0, -2047.0, 0.0, "wagon", (134, 36, 34)),
        (4800.0, -2047.0, 0.0, "sedan", (36, 68, 122)),
        (4922.0, -2057.0, 0.0, "wagon", (34, 38, 44)),
        (4937.0, -2057.0, 0.0, "van", (212, 208, 196)),
    ]:
        if add_safe_parked_car(sc, wx, wz, yaw_bl, style=st, color=col):
            ys_parked += 1
    print(f"  [west_sued yard] extra_parked={ys_parked}")

    # Cycle 4: painted stall lines for west_sued yard cars (aprons lack built-in bay stripes)
    n_stalls = add_stall_markings(sc, [
        (4748.0, -2047.0, 90.0),
        (4764.0, -2047.0, 90.0),
        (4788.0, -2047.0, 90.0),
        (4800.0, -2047.0, 90.0),
        (4922.0, -2057.0, 90.0),
        (4937.0, -2057.0, 90.0),
        (4864.0, -1982.0, 28.0),
        (4873.0, -1977.0, 28.0),
        (4879.0, -1980.0, 28.0),
    ])
    print(f"  [west_sued stalls] line_quads={n_stalls}")

    # ---- Cycle 3/4: chain-link parcel fences between interior Gewerbe courtyards (closed remaining gaps) ----
    _ensure_chainlink_mat(sc)
    fence_lines = [
        # south parcel boundary separating active trade yards from open south meadow/logistics strip
        [(4690.0, -2016.0), (4790.0, -2016.0)],
        [(4940.0, -2016.0), (4998.0, -2016.0)],
        # west boundary fence (closed asphalt gap by linking south section to z=-1978 and adding long parcel line)
        [(4692.0, -2016.0), (4692.0, -1978.0)],
        [(4692.0, -1976.0), (4692.0, -1900.0)],
        [(4694.0, -1900.0), (4760.0, -1900.0)],
        # yard divider between Linss (B7) and Foerch (B10) / Siemon (B6) — shortened clear run before Linss wall
        [(4762.0, -1932.0), (4775.0, -1939.5)],
        [(4780.0, -1900.0), (4860.0, -1900.0)],
        # south-west annex fenced lot around z=-2120 & extended closed parcel box
        [(4700.0, -2120.0), (4770.0, -2120.0)],
        [(4700.0, -2120.0), (4700.0, -2084.0)],
        [(4700.0, -2084.0), (4770.0, -2084.0)],
        [(4700.0, -2084.0), (4700.0, -2068.0)],
        [(4770.0, -2084.0), (4770.0, -2120.0)],
        # south-east yard parcels along z=-2018 / x=4940
        [(4800.0, -2018.0), (4836.0, -2018.0)],
        [(4892.0, -2018.0), (4940.0, -2018.0)],
        [(4940.0, -2016.0), (4940.0, -1974.0)],
    ]
    fp = total_pan = 0
    for pts in fence_lines:
        p_, q_ = add_chainlink_fence(sc, pts, height=1.90, post_step=3.0)
        fp += p_
        total_pan += q_
    print(f"  [west_sued fence] posts={fp}, panels={total_pan}")


def add_yard_details_center(sc):
    # Center yards: concrete aprons + trailers + containers
    add_trailer(sc, 5140.0, -2025.0, 30.0, "trailer_c_0")
    add_container(sc, 5174.0, -2042.0, 30.0, "IndContBlue087", "cont_c_0")
    add_container(sc, 5108.0, -2044.0, 30.0, "IndContRed087", "cont_c_1")
    # Cycle 3: populate both center Gewerbehoff parking bays
    populate_bay_cars(sc, 5100.0, -1862.0, 0.0, 16.0, 4.8, bays=5,
                      slots=[0, 1, 4],
                      styles=["sedan", "van", "wagon", "sedan", "wagon"],
                      colors=[(192, 195, 198), (134, 36, 34), (34, 38, 44), (36, 68, 122), (212, 208, 196)])
    add_bay_rect(sc, 5100.0, -1862.0, 0.0, 16.0, 4.8, bays=5, surface="concrete_conc", with_cars=False)
    populate_bay_cars(sc, 5155.0, -1966.0, 30.0, 15.0, 4.8, bays=5,
                      slots=[0, 2, 4],
                      styles=["wagon", "sedan", "van", "sedan", "van"],
                      colors=[(94, 100, 106), (212, 208, 196), (134, 36, 34), (192, 195, 198), (34, 38, 44)])
    add_bay_rect(sc, 5155.0, -1966.0, 30.0, 15.0, 4.8, bays=5, surface="concrete_conc", with_cars=False)
    # open south center yard apron + parked vehicles
    add_apron_quad(sc, [(5042.0, -2084.0), (5118.0, -2084.0), (5118.0, -2110.0), (5042.0, -2110.0)], lift=0.018, nu_step=4.0, nv_step=4.0)
    yc_parked = 0
    for wx, wz, yaw_bl, st, col in [
        (5054.0, -2097.0, 0.0, "van", (192, 195, 198)),
        (5068.0, -2097.0, 0.0, "sedan", (34, 38, 44)),
        (5090.0, -2097.0, 0.0, "wagon", (134, 36, 34)),
        (5104.0, -2097.0, 0.0, "van", (212, 208, 196)),
        (5206.0, -2088.0, 30.0, "van", (94, 100, 106)),
        (5220.0, -2098.0, 30.0, "wagon", (192, 195, 198)),
    ]:
        if add_safe_parked_car(sc, wx, wz, yaw_bl, style=st, color=col):
            yc_parked += 1
    print(f"  [center yard] extra_parked={yc_parked}")

    # Cycle 4: painted white stall stripes for center yard cars
    n_stalls = add_stall_markings(sc, [
        (5054.0, -2097.0, 90.0),
        (5068.0, -2097.0, 90.0),
        (5090.0, -2097.0, 90.0),
        (5104.0, -2097.0, 90.0),
        (5206.0, -2088.0, 120.0),
        (5220.0, -2098.0, 120.0),
        (5093.6, -1862.0, 0.0),
        (5096.8, -1862.0, 0.0),
        (5106.4, -1862.0, 0.0),
        (5149.8, -1969.0, -30.0),
        (5155.0, -1966.0, -30.0),
        (5160.2, -1963.0, -30.0),
    ])
    print(f"  [center stalls] line_quads={n_stalls}")

    # ---- Cycle 3/4: chain-link parcel fences between interior Gewerbe courtyards (closed remaining gaps) ----
    _ensure_chainlink_mat(sc)
    fence_lines = [
        # divider between Gewerbehof (B24) and south open yard along z=-2022
        [(5030.0, -2022.0), (5098.0, -2022.0)],
        [(5098.0, -2022.0), (5128.0, -2022.0)],
        [(5128.0, -2022.0), (5134.0, -2022.0)],
        [(5148.0, -2022.0), (5170.0, -2022.0)],
        [(5182.0, -2022.0), (5222.0, -2022.0)],
        # west parcel boundary along x=5030 (continuous south extension)
        [(5030.0, -2022.0), (5030.0, -2118.0)],
        [(5030.0, -1930.0), (5030.0, -1976.0)],
        # east divider along x=5226 separating from JOKA yard (extended north)
        [(5226.0, -2124.0), (5226.0, -2074.0)],
        [(5226.0, -2124.0), (5226.0, -2178.0)],
        # far south lot lines (extended with clear connectors)
        [(5040.0, -2126.0), (5112.0, -2126.0)],
        [(5118.0, -2126.0), (5172.0, -2126.0)],
        [(5184.0, -2126.0), (5224.0, -2126.0)],
        [(5184.0, -2126.0), (5184.0, -2084.0)],
    ]
    fp = total_pan = 0
    for pts in fence_lines:
        p_, q_ = add_chainlink_fence(sc, pts, height=1.90, post_step=3.0)
        fp += p_
        total_pan += q_
    print(f"  [center fence] posts={fp}, panels={total_pan}")

    # ---- Cycle 3: galvanized bollard lines at interior yard entry throats ----
    nb = 0
    for p0, p1, st in [
        ((5060.0, -2078.0), (5104.0, -2078.0), "galv_cyl"),
        ((5048.0, -2116.0), (5110.0, -2116.0), "galv_cyl"),
        ((5184.0, -2048.0), (5228.0, -2072.0), "galv_cyl"),
        ((5142.0, -2010.0), (5158.0, -2002.0), "yellow"),
    ]:
        nb += add_bollard_line(sc, p0, p1, spacing=1.9, style=st)
    print(f"  [center bollards] placed={nb}")


def build_joka(sc):
    """JOKA Kassel signature upgrades: rich roof HVAC/skylights, docks, canopies, aprons, trailers, signage."""
    gt = kbk.load_sector_gt(SECTOR_ID)
    b16 = gt["buildings"][16]
    bh = add_detailed_building(sc, b16, SECTOR_BBOX, 16, wall_override="plaster_grey_de")
    if bh is None:
        return
    poly = building_poly(sc, b16, SECTOR_BBOX, 16)
    # B12/B13 annex footprints (same 0.90/0.92 shrink used in building_poly) for SE apron clearance
    b12_poly = building_poly(sc, gt["buildings"][12], SECTOR_BBOX, 12) or []
    b13_poly = building_poly(sc, gt["buildings"][13], SECTOR_BBOX, 13) or []
    cx_b = sum(p[0] for p in poly) / len(poly)
    cz_b = sum(p[1] for p in poly) / len(poly)
    y_deck = bh.eave_y + 0.14
    # Building frame: long edge ~203m from vertex 20->... use longest face frame
    edges = [(i, bh.faces[str(i)]["L"]) for i in range(bh.n_edges)]
    edges_sorted = sorted(edges, key=lambda t: -t[1])
    prim_fi = edges_sorted[0][0]
    fr0 = bh.faces[str(prim_fi)]
    ang = math.atan2(fr0["uz"], fr0["ux"])
    ca, sa = math.cos(ang), math.sin(ang)
    sx_u, sz_u = ca, sa
    nx_u, nz_u = -sa, ca

    # ---- ROOF: skylight strip rows (aligned to long axis) + large HVAC/AHU plant ----
    # Cycle 3: two rooftop mechanical penthouses placed cleanly inside flat chamfered core roof.
    pent_specs = [(-28.0, 8.0), (76.0, 4.0)]

    def near_penthouse(du, dv, pad_u=12.0, pad_v=7.0):
        for pu, pv in pent_specs:
            if abs(du - pu) < pad_u and abs(dv - pv) < pad_v:
                return True
        return False

    skylight_count = 0
    hvac_count = 0
    # skylight rows across width & along length
    for row in range(-4, 5):
        dv_row = row * 13.0
        for col in range(-3, 4):
            du_col = col * 25.0
            if near_penthouse(du_col, dv_row, 12.5, 6.2):
                continue
            hx = cx_b + sx_u * du_col + nx_u * dv_row
            hz = cz_b + sz_u * du_col + nz_u * dv_row
            if not (poly_inset_ok(poly, hx, hz, 4.0)
                    and poly_inset_ok(poly, hx - sx_u * 6.5, hz - sz_u * 6.5, 2.5)
                    and poly_inset_ok(poly, hx + sx_u * 6.5, hz + sz_u * 6.5, 2.5)):
                continue
            # skip a few cells where HVAC clusters sit
            if (row + col) % 4 == 2:
                continue
            emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck - 0.04, y_deck + 0.42, 13.0, 2.5, "IndSkylight087")
            emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck - 0.04, y_deck + 0.50, 13.3, 2.75, "IndCorrGrey087")
            skylight_count += 1
    # HVAC / AHU clusters distributed across roof interior
    for row in range(-4, 5):
        dv_row = row * 13.0 + 5.5
        for col in range(-4, 5):
            du_col = col * 21.0 + 7.0
            if near_penthouse(du_col, dv_row, 11.5, 6.8):
                continue
            hx = cx_b + sx_u * du_col + nx_u * dv_row
            hz = cz_b + sz_u * du_col + nz_u * dv_row
            if not (poly_inset_ok(poly, hx, hz, 4.5)
                    and poly_inset_ok(poly, hx - sx_u * 2.5, hz - sz_u * 2.5, 3.0)
                    and poly_inset_ok(poly, hx + sx_u * 2.5, hz + sz_u * 2.5, 3.0)):
                continue
            if (row * 3 + col) % 3 != 0:
                continue
            if (row + col) % 2 == 0:
                # large AHU
                emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck - 0.04, y_deck + 1.95, 5.4, 3.0, "IndHVAC087")
                emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck + 1.95, y_deck + 2.18, 4.6, 2.4, "IndDockDark087")
                # twin fan cowls
                for fu in (-1.4, 1.4):
                    emit_oriented_box(sc, hx, hz, ang, fu, 0, y_deck + 2.18, y_deck + 2.55, 1.7, 1.9, "IndCorrGrey087")
            else:
                emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck - 0.04, y_deck + 1.35, 3.4, 2.3, "IndHVAC087")
                emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck + 1.35, y_deck + 1.52, 2.3, 1.5, "IndDockDark087")
            hvac_count += 1
    # Two rooftop stair/elevator/mechanical penthouses cleanly inside chamfered flat roof core
    pent = 0
    for du_p, dv_p in pent_specs:
        hx = cx_b + sx_u * du_p + nx_u * dv_p
        hz = cz_b + sz_u * du_p + nz_u * dv_p
        corners_in = True
        for su in (-4.0, 0.0, 4.0):
            for sv in (-2.6, 0.0, 2.6):
                px = hx + sx_u * su + nx_u * sv
                pz = hz + sz_u * su + nz_u * sv
                if not poly_inset_ok(poly, px, pz, 2.6):
                    corners_in = False
        if not corners_in:
            continue
        # vertical mechanical penthouse shaft + overhanging dark cap + louver + door
        emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck - 0.05, y_deck + 2.70, 8.0, 5.2, "IndCorrGrey087")
        emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck + 2.70, y_deck + 2.92, 8.5, 5.7, "IndDockDark087")
        emit_oriented_box(sc, hx, hz, ang, 0, -2.61, y_deck - 0.05, y_deck + 2.18, 1.15, 0.12, "IndDockDark087")
        emit_oriented_box(sc, hx, hz, ang, 2.6, -2.61, y_deck + 1.45, y_deck + 2.28, 1.9, 0.12, "IndHVAC087")
        # twin roof exhaust stacks atop penthouse
        for su in (-2.2, 2.2):
            emit_oriented_box(sc, hx, hz, ang, su, 0.4, y_deck + 2.92, y_deck + 3.50, 1.0, 0.9, "IndHVAC087")
            emit_oriented_box(sc, hx, hz, ang, su, 0.4, y_deck + 3.50, y_deck + 3.62, 1.18, 1.08, "IndSkylight087")
        pent += 1
    print(f"  [JOKA roof] skylights={skylight_count}, HVAC={hvac_count}, penthouses={pent}")

    # ---- Cycle 4: JOKA roof access walkways, extra rooftop plant variety, parapet ladders & downspouts ----
    def roof_pt(du, dv):
        return (cx_b + sx_u * du + nx_u * dv, cz_b + sz_u * du + nz_u * dv)

    def can_walkway(du0, dv0, du1, dv1, half_w=0.75):
        along_u = abs(du1 - du0) >= abs(dv1 - dv0)
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            du = du0 + (du1 - du0) * t
            dv = dv0 + (dv1 - dv0) * t
            for sgn in (-half_w, 0.0, half_w):
                du_p = du if along_u else du + sgn
                dv_p = dv + sgn if along_u else dv
                x, z = roof_pt(du_p, dv_p)
                if not poly_inset_ok(poly, x, z, 2.3):
                    return False
        return True

    def emit_walkway(du0, dv0, du1, dv1, width=1.35):
        """Elevated galvanized-grate rooftop maintenance walkway strip with thin side curbs."""
        du_m, dv_m = 0.5 * (du0 + du1), 0.5 * (dv0 + dv1)
        Lw = math.hypot(du1 - du0, dv1 - dv0)
        if Lw < 1.0:
            return 0
        if abs(du1 - du0) >= abs(dv1 - dv0):
            w_ang = ang
        else:
            w_ang = ang + math.pi * 0.5
        hx, hz = roof_pt(du_m, dv_m)
        # elevated grate deck (6 cm above roof deck)
        emit_oriented_box(sc, hx, hz, w_ang, 0, 0, y_deck + 0.02, y_deck + 0.085, Lw, width, "IndWalkway087")
        # low side safety curbs (2 thin strips)
        for sv in (-width * 0.5 + 0.07, width * 0.5 - 0.07):
            emit_oriented_box(sc, hx, hz, w_ang, 0, sv, y_deck + 0.085, y_deck + 0.14, Lw, 0.10, "IndSignYellow087")
        # support feet along length (buried into deck)
        n_ft = max(2, int(Lw / 9.0))
        for k in range(n_ft + 1):
            fu = -Lw * 0.5 + Lw * k / float(n_ft)
            for sv in (-width * 0.5 + 0.16, width * 0.5 - 0.16):
                emit_oriented_box(sc, hx, hz, w_ang, fu, sv, y_deck - 0.02, y_deck + 0.03, 0.22, 0.22, "IndDockDark087")
        return 1

    wk_count = 0
    # Main spine walkway along south deck (parallel to long edge) + cross links to penthouses & north bays
    for (du0, dv0, du1, dv1) in [
        (-94.0, -8.0, 66.0, -8.0),      # main south spine (clear chamfered west/east)
        (-28.0, -14.0, -28.0, 4.8),     # cross link to west penthouse door
        (60.0, -8.0, 74.0, 4.0),        # diagonal link to east penthouse (verified inside roof)
        (74.0, 4.0, 74.0, 12.0),
        (-74.0, -8.0, -74.0, 24.0),
        (-52.0, -8.0, -52.0, 24.0),
        (-6.0, -8.0, -6.0, 24.0),
        (22.0, -8.0, 22.0, 24.0),
        (40.0, -8.0, 40.0, 24.0),
        (-84.0, 24.0, 40.0, 24.0),      # north secondary spine connecting bay branches
    ]:
        if can_walkway(du0, dv0, du1, dv1, 0.75):
            wk_count += emit_walkway(du0, dv0, du1, dv1)
        elif abs(du1 - du0) >= 20.0:
            mdu = 0.5 * (du0 + du1)
            half_du = abs(du1 - du0) * 0.5
            for shrink in (8.0, 16.0, 26.0):
                if can_walkway(mdu - half_du + shrink, dv0, mdu + half_du - shrink, dv1, 0.75):
                    wk_count += emit_walkway(mdu - half_du + shrink, dv0, mdu + half_du - shrink, dv1)
                    break
    # Extra rooftop mechanical variety: small exhaust blowers & condensers in clear roof cells
    extra_plant = 0
    for du_e, dv_e, kind in [(-68.0, 28.0, "ahu"), (-12.0, 34.0, "blower"), (18.0, 38.0, "ahu"),
                             (48.0, 28.0, "blower"), (84.0, 30.0, "ahu"), (-84.0, 12.0, "blower"),
                             (36.0, 12.0, "cond"), (-44.0, 46.0, "cond"), (4.0, 50.0, "blower")]:
        hx, hz = roof_pt(du_e, dv_e)
        if not (poly_inset_ok(poly, hx, hz, 4.0)
                and poly_inset_ok(poly, hx - sx_u * 2.5, hz - sz_u * 2.5, 2.5)
                and poly_inset_ok(poly, hx + sx_u * 2.5, hz + sz_u * 2.5, 2.5)
                and poly_inset_ok(poly, hx - nx_u * 2.0, hz - nz_u * 2.0, 2.5)
                and poly_inset_ok(poly, hx + nx_u * 2.0, hz + nz_u * 2.0, 2.5)):
            continue
        if kind == "ahu":
            emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck - 0.04, y_deck + 1.75, 4.4, 2.5, "IndHVAC087")
            emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck + 1.75, y_deck + 1.94, 3.7, 2.0, "IndDockDark087")
            for fu in (-1.15, 1.15):
                emit_oriented_box(sc, hx, hz, ang, fu, 0, y_deck + 1.94, y_deck + 2.25, 1.4, 1.6, "IndCorrGrey087")
        elif kind == "blower":
            emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck - 0.04, y_deck + 1.15, 2.2, 2.0, "IndHVAC087")
            emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck + 1.15, y_deck + 1.52, 1.5, 1.5, "IndCorrGrey087")
            emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck + 1.52, y_deck + 1.62, 1.2, 1.2, "IndDockDark087")
        else:
            emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck - 0.04, y_deck + 0.95, 2.6, 1.6, "IndDockDark087")
            emit_oriented_box(sc, hx, hz, ang, 0, 0, y_deck + 0.95, y_deck + 1.08, 2.3, 1.3, "IndHVAC087")
        extra_plant += 1
    # Parapet roof-access ladders & rainwater downspouts on JOKA perimeter faces
    jok_ladders = 0
    jok_spouts = 0
    for fi, L in edges_sorted:
        if L < 14.0:
            continue
        fr_l = bh.faces[str(fi)]
        if jok_ladders < 3:
            for frac in (0.86, 0.14, 0.72):
                if add_wall_ladder(sc, fr_l, L, L * frac, float(bh.plinth_top_y), float(bh.eave_y) + 0.55):
                    jok_ladders += 1
                    break
        if jok_spouts < 6:
            for frac in (0.05, 0.95):
                if jok_spouts < 6 and add_wall_downspout(sc, fr_l, L * frac, float(bh.plinth_top_y), float(bh.eave_y)):
                    jok_spouts += 1
    print(f"  [JOKA roof C4] walkways={wk_count}, extra_plant={extra_plant}, ladders={jok_ladders}, downspouts={jok_spouts}")

    # ---- Loading dock doors & canopies along flat NE faces (outward n ≈ (+0.49, +0.87)) ----
    # Identify long flat faces with outward normal aligned to NE/SE (nx>0.35 and nz>0.5)
    ne_faces = []
    for fi, L in edges_sorted:
        fr = bh.faces[str(fi)]
        if L >= 12.0 and fr["nx"] > 0.35 and fr["nz"] > 0.60:
            ne_faces.append((fi, L, fr))
    ne_faces.sort(key=lambda t: -t[1])
    chosen_dock_faces = ne_faces[:4]
    dock_doors_total = 0
    for fi, L, fr in chosen_dock_faces:
        # verify along-face clear depth for canopy/apron
        # sample min clear depth at 0.5..6.0m
        min_clear = 12.0
        for frac in (0.05, 0.2, 0.4, 0.6, 0.8, 0.95):
            u = L * frac
            d = 0.4
            while d < 8.0:
                px, _, pz = face_pt(fr, u, 0, d)
                if sc.is_asphalt(px, pz):
                    break
                d += 0.5
            min_clear = min(min_clear, d)
        if min_clear < 2.2:
            continue
        n_doors = max(2, min(5, int((L - 3.0) / 15.5)))
        margin = 2.4
        span = max(1.0, L - 2.0 * margin)
        door_w = 3.1
        door_h = 3.5
        proj = min(2.6, max(1.5, min_clear - 0.8))
        # ground y just outside mid face
        mid_x, _, mid_z = face_pt(fr, L * 0.5, 0, 1.5)
        g_base = float(sc.ground_y(mid_x, mid_z))
        # use per-door ground height
        placed_u = []
        for k in range(n_doors):
            u_c = margin + (k + 0.5) * span / n_doors
            px_in = face_pt(fr, u_c, 0, 1.2)
            px_out = face_pt(fr, u_c, 0, proj + 0.4)
            if sc.is_asphalt(px_in[0], px_in[2]) or sc.is_asphalt(px_out[0], px_out[2]):
                continue
            # Cycle 6 fix: skip dock door where B13 annex footprint sits in front of face 13 (u 38.3..59.1)
            if fi == 13 and 37.5 < u_c < 59.8:
                continue
            u0, u1 = u_c - door_w * 0.5, u_c + door_w * 0.5
            gy_d = float(sc.ground_y(*face_pt(fr, u_c, 0, 1.0)[0::2]))
            by = gy_d + 0.05
            # dark ribbed steel sectional dock door
            emit_face_quad(sc, fr, u0, u1, by, by + door_h, 0.09, "GarageDoorSteelDE", uv_scale=2.2)
            # dock shelter frame
            emit_face_box(sc, fr, u0 - 0.22, u1 + 0.22, by + door_h, by + door_h + 0.24, 0.0, 0.24, "IndDockDark087")
            emit_face_box(sc, fr, u0 - 0.22, u0, by, by + door_h, 0.0, 0.22, "IndDockDark087")
            emit_face_box(sc, fr, u1, u1 + 0.22, by, by + door_h, 0.0, 0.22, "IndDockDark087")
            # yellow protective bollards
            for bu in (u0 - 0.62, u1 + 0.62):
                bp = face_pt(fr, bu, 0, 1.35)
                if not sc.is_asphalt(bp[0], bp[2]):
                    by_g = float(sc.ground_y(bp[0], bp[2]))
                    p0 = sc.to_local(bp[0] - 0.14, by_g - 0.20, bp[2] - 0.14)
                    p1 = sc.to_local(bp[0] + 0.14, by_g + 1.20, bp[2] + 0.14)
                    sc.mesh.add_box_world(p0, p1, "IndSignYellow087", skip_bottom=False)
            placed_u.append((u0, u1, u_c))
            dock_doors_total += 1
        if placed_u:
            cu0 = max(0.8, placed_u[0][0] - 0.9)
            cu1 = min(L - 0.8, placed_u[-1][1] + 0.9)
            cy = g_base + door_h + 0.65
            ok_can = True
            for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
                cx_o, _, cz_o = face_pt(fr, cu0 + (cu1 - cu0) * frac, 0, proj)
                if sc.is_asphalt(cx_o, cz_o):
                    ok_can = False
                    break
            if ok_can:
                # Cycle 6: split canopy if any placed door/annex gap interrupts it (face 13 B13 gap)
                segs_c = []
                if fi == 13 and placed_u:
                    left = [t for t in placed_u if t[2] < 37.5]
                    right = [t for t in placed_u if t[2] > 59.8]
                    for grp in (left, right):
                        if grp:
                            segs_c.append((max(0.8, grp[0][0] - 0.9), min(L - 0.8, grp[-1][1] + 0.9)))
                else:
                    segs_c.append((cu0, cu1))
                for sc0, sc1 in segs_c:
                    emit_face_box(sc, fr, sc0, sc1, cy - 0.24, cy, 0.0, proj, "IndCorrGrey087")
                    # front fascia lip of canopy
                    emit_face_box(sc, fr, sc0, sc1, cy - 0.42, cy - 0.24, proj - 0.14, proj + 0.04, "IndSignNavy087")
                    for pu in (sc0 + 0.5, sc1 - 0.5):
                        pp = face_pt(fr, pu, 0, proj - 0.4)
                        if not sc.is_asphalt(pp[0], pp[2]):
                            pgy = float(sc.ground_y(pp[0], pp[2]))
                            p0 = sc.to_local(pp[0] - 0.12, pgy - 0.25, pp[2] - 0.12)
                            p1 = sc.to_local(pp[0] + 0.12, cy - 0.24, pp[2] + 0.12)
                            sc.mesh.add_box_world(p0, p1, "GalvSteelDE", skip_bottom=False)
                    # concrete dock apron in front of doors
                    ad_s = min(max(2.4, proj + 0.5), min_clear - 0.9)
                    if ad_s >= 2.0 and (sc1 - sc0) >= 3.0:
                        corners = [
                            face_pt(fr, sc0, 0, 0.35)[0::2],
                            face_pt(fr, sc1, 0, 0.35)[0::2],
                            face_pt(fr, sc1, 0, 0.35 + ad_s)[0::2],
                            face_pt(fr, sc0, 0, 0.35 + ad_s)[0::2],
                        ]
                        ok_ap = all(not sc.is_asphalt(*c) for c in corners)
                        if ok_ap:
                            add_apron_quad(sc, corners, mat="concrete_conc", lift=0.020)
    print(f"  [JOKA docks] faces={len(chosen_dock_faces)}, doors={dock_doors_total}")

    # ---- Additional aprons along NW wall (edge 2) & SW wall (edge 20) ----
    apron_count = 0
    for fi, L in edges_sorted:
        fr = bh.faces[str(fi)]
        if L < 25.0 or (fi, L, fr) in chosen_dock_faces:
            continue
        # check clear 6m band along middle 60%
        if not (fr["nx"] < -0.3 or fr["nz"] < -0.6):
            continue
        ok = True
        for frac in (0.15, 0.35, 0.5, 0.65, 0.85):
            for d in (0.5, 2.0, 4.0, 5.5):
                px, _, pz = face_pt(fr, L * frac, 0, d)
                if sc.is_asphalt(px, pz):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        span = min(L - 10.0, 90.0)
        u0 = L * 0.5 - span * 0.5
        u1 = L * 0.5 + span * 0.5
        corners = [
            face_pt(fr, u0, 0, 0.4)[0::2],
            face_pt(fr, u1, 0, 0.4)[0::2],
            face_pt(fr, u1, 0, 5.8)[0::2],
            face_pt(fr, u0, 0, 5.8)[0::2],
        ]
        if add_apron_quad(sc, corners, mat="concrete_conc", lift=0.020, nu_step=3.0, nv_step=3.0):
            apron_count += 1
    print(f"  [JOKA aprons] extra_side_aprons={apron_count}")

    # ---- Parked trailers & containers in verified clear JOKA NW/front yards ----
    # NW yard relative to edge 20 frame: p0=(5501.3,-2073.1), u=(-0.87,+0.49), n=(-0.49,-0.87)
    p0_20 = (5501.3, -2073.1)
    u20 = (-0.87, 0.49)
    n20 = (-0.49, -0.87)

    def nw_pt(s, d):
        return (p0_20[0] + u20[0] * s + n20[0] * d, p0_20[1] + u20[1] * s + n20[1] * d)

    trailers_ok = 0
    cont_ok = 0
    # trailer alignment: length along u20 => yaw = atan2(uz, ux)
    yaw20 = math.degrees(math.atan2(u20[1], u20[0]))
    # verified clear spots along NW yard (s, d) + truck bay concrete pad
    yak = math.degrees(math.atan2(n20[1], n20[0]))
    for idx_t, (s_t, d_t, kind, mat_c) in enumerate([
        (32.0, 13.0, "trailer", None),
        (76.0, 13.0, "trailer", None),
        (124.0, 12.5, "trailer", None),
        (168.0, 12.5, "trailer", None),
        (44.0, 23.0, "container", "IndContBlue087"),
        (58.0, 23.0, "container", "IndContRed087"),
        (88.0, 24.0, "container", "IndContBlue087"),
        (132.0, 24.0, "container", "IndContRed087"),
        # Cycle 8: extra NW container in verified clear mid-row slot
        (106.0, 23.5, "container", "IndContBlue087"),
    ]):
        tx, tz = nw_pt(s_t, d_t)
        if kind == "trailer":
            # place aligned with wall (u20)
            if add_trailer(sc, tx, tz, yaw20, f"trailer_joka_{idx_t}"):
                trailers_ok += 1
        else:
            # container long axis across (n20) or along; use yaw of n20
            if add_container(sc, tx, tz, yak, mat_c, f"cont_joka_{idx_t}"):
                cont_ok += 1
    # concrete trailer staging bays in NW yard (aligned with u20)
    for s_b, d_b in ((54.0, 13.0), (100.0, 13.0), (146.0, 12.5)):
        cx_b2, cz_b2 = nw_pt(s_b, d_b)
        add_bay_rect(sc, cx_b2, cz_b2, yaw20, 17.0, 5.2, bays=2, surface="concrete_conc", with_cars=False)
    # Front yard bays on NE apron (clear along edge 6 flat wall)
    print(f"  [JOKA yard] trailers={trailers_ok}, containers={cont_ok}")

    # ---- Cycle 5: JOKA SE chamfer corners architectural trim, louvers & subtle fascia accents ----
    trim_count = 0
    louver_count = 0
    accent_count = 0
    # 1) Chamfer bay nib faces (4.3 m): e05, e07, e10, e12 (middle SE) and e15, e17 (east SE)
    # Architectural vertical dark-metal corner pilasters + ground-level protective kick base + upper louvered vent panel + cap
    for fi, L in edges:
        fr = bh.faces[str(fi)]
        if 3.8 <= L <= 4.8 and fr["nx"] > 0.90:
            # Twin corner trim pilasters hugging both chamfer edges (protruding 0.14 m)
            for su in (0.11, L - 0.11):
                emit_face_box(sc, fr, su - 0.085, su + 0.085, float(bh.plinth_top_y) - 0.30,
                              float(bh.eave_y) + 0.22, 0.0, 0.13, "IndCorrGrey087")
                # darker recessed reveal strip on outer face of pilaster
                emit_face_box(sc, fr, su - 0.028, su + 0.028, float(bh.plinth_top_y) + 0.15,
                              float(bh.eave_y) - 0.10, 0.13, 0.155, "IndDockDark087")
                trim_count += 1
            # Steel corner guard at base between pilasters
            emit_face_box(sc, fr, 0.12, L - 0.12, float(bh.plinth_top_y), float(bh.plinth_top_y) + 0.72,
                          0.0, 0.055, "IndDockDark087")
            # Horizontal cornice/banding band tied into pilasters (near y=5.1)
            y_band = float(bh.plinth_top_y) + 4.95
            emit_face_box(sc, fr, 0.04, L - 0.04, y_band - 0.11, y_band + 0.11, 0.0, 0.085, "IndCorrGrey087")
            # Upper louvered ventilation grille panel (3 slanted horizontal blades)
            y_lv_top = float(bh.eave_y) - 0.55
            emit_face_box(sc, fr, 0.28, L - 0.28, y_lv_top - 1.04, y_lv_top + 0.04, 0.0, 0.055, "IndDockDark087")
            for k in range(4):
                yb = y_lv_top - 0.90 + k * 0.22
                emit_face_box(sc, fr, 0.34, L - 0.34, yb, yb + 0.085, 0.055, 0.11, "IndHVAC087")
            louver_count += 1
            # Low louvered intake panel on opposite lower-mid wall (above guard)
            y_lo = float(bh.plinth_top_y) + 1.55
            emit_face_box(sc, fr, 0.30, L - 0.30, y_lo, y_lo + 0.62, 0.0, 0.050, "IndDockDark087")
            for k in range(3):
                yb = y_lo + 0.11 + k * 0.16
                emit_face_box(sc, fr, 0.36, L - 0.36, yb, yb + 0.065, 0.050, 0.095, "IndCorrGrey087")
            accent_count += 1
    # 2) Subtle twin blue accent fascia stripes tying the SE chamfer flanks (e04/e06/e08 flank spans)
    for fi, L in edges:
        fr = bh.faces[str(fi)]
        if 12.5 <= L <= 16.8 and fr["nz"] > 0.85 and fr["nx"] > 0.15:
            # Thin crisp navy + light-grey fascia accent strip just under eave
            y_f = float(bh.eave_y) - 0.26
            emit_face_box(sc, fr, 0.35, L - 0.35, y_f - 0.07, y_f + 0.07, 0.0, 0.075, "IndSignNavy087")
            emit_face_box(sc, fr, 0.35, L - 0.35, y_f - 0.14, y_f - 0.07, 0.0, 0.095, "IndCorrGrey087")
            # Vertical pilaster rib tying accent stripe to eave at both ends of flank
            for su in (0.55, L - 0.55):
                emit_face_box(sc, fr, su - 0.07, su + 0.07, float(bh.plinth_top_y) + 0.18,
                              y_f - 0.12, 0.0, 0.105, "IndCorrGrey087")
            accent_count += 1
    # 3) SE roof-edge safety railing + slim solar/vent strip along cleared south deck rim (dv=-18..-19)
    def add_roof_guardrail(du0, dv0, du1, dv1, rail_h=1.05, step=3.8):
        x0r, z0r = roof_pt(du0, dv0)
        x1r, z1r = roof_pt(du1, dv1)
        Lr = math.hypot(x1r - x0r, z1r - z0r)
        if Lr < 1.0:
            return 0
        ang_r = math.atan2(z1r - z0r, x1r - x0r)
        mx_r, mz_r = 0.5 * (x0r + x1r), 0.5 * (z0r + z1r)
        # top rail + mid rail (long slim boxes)
        emit_oriented_box(sc, mx_r, mz_r, ang_r, 0.0, 0.0, y_deck + rail_h - 0.045, y_deck + rail_h + 0.025, Lr, 0.055, "GalvSteelDE")
        emit_oriented_box(sc, mx_r, mz_r, ang_r, 0.0, 0.0, y_deck + rail_h * 0.52, y_deck + rail_h * 0.52 + 0.04, Lr, 0.04, "GalvSteelDE")
        # vertical posts + intermediate infill bars
        n_posts = max(2, int(round(Lr / step)))
        for k in range(n_posts + 1):
            t = k / float(n_posts)
            px = x0r + (x1r - x0r) * t
            pz = z0r + (z1r - z0r) * t
            emit_oriented_box(sc, px, pz, ang_r, 0.0, 0.0, y_deck - 0.04, y_deck + rail_h + 0.02, 0.075, 0.075, "GalvSteelDE")
        n_infill = max(1, int(round(Lr / 0.95)))
        for k in range(1, n_infill):
            t = k / float(n_infill)
            if any(abs(t - j / float(n_posts)) < 0.025 for j in range(n_posts + 1)):
                continue
            px = x0r + (x1r - x0r) * t
            pz = z0r + (z1r - z0r) * t
            emit_oriented_box(sc, px, pz, ang_r, 0.0, 0.0, y_deck + 0.04, y_deck + rail_h - 0.04, 0.036, 0.036, "GalvSteelDE")
        return 1

    guard_count = 0
    # SE rim guardrail along cleared south deck edge (du 12..84 at dv=-18.6, well inside roof)
    for du_a, du_b in [(-58.0, -14.0), (14.0, 82.0)]:
        ok_g = all(poly_inset_ok(poly, *roof_pt(du_a + (du_b - du_a) * t, -18.4), 2.2)
                   for t in (0.0, 0.25, 0.5, 0.75, 1.0))
        if ok_g:
            guard_count += add_roof_guardrail(du_a, -18.4, du_b, -18.4, rail_h=1.02, step=4.5)
    # Slim tilted photovoltaic/vent strip modules along south roof band (dv=-15.8, clear of south spine dv=-8)
    for k, (du_s, dv_s, L_s) in enumerate([(-62.0, -16.2, 9.2), (-46.0, -16.2, 9.2), (-30.0, -16.2, 9.2),
                                            (34.0, -16.2, 9.2), (50.0, -16.2, 9.2), (66.0, -16.2, 9.2)]):
        hx, hz = roof_pt(du_s, dv_s)
        if (poly_inset_ok(poly, hx, hz, 2.6)
                and poly_inset_ok(poly, *roof_pt(du_s - L_s * 0.5, dv_s), 2.2)
                and poly_inset_ok(poly, *roof_pt(du_s + L_s * 0.5, dv_s), 2.2)):
            # dark tilted rack frame + blue reflective PV glass strip
            emit_oriented_box(sc, hx, hz, ang, 0.0, 0.0, y_deck - 0.02, y_deck + 0.14, L_s, 1.55, "IndDockDark087")
            emit_oriented_box(sc, hx, hz, ang, 0.0, 0.0, y_deck + 0.14, y_deck + 0.20, L_s - 0.24, 1.34, "IndSkylight087")
            trim_count += 1
    print(f"  [JOKA SE chamfers C5] pilasters/trims={trim_count}, louvers={louver_count}, accents={accent_count}, guards={guard_count}")
    # ---- Cycle 9: large dark solar PV array blocks matching DOP20 roof coverage ----
    # Verified obstacle-free roof zones (inset >= 1.2 m, clear of skylights/HVAC/penthouses/walkways/billboards/guardrails).
    furniture_de._bind_furniture_materials(sc)
    pv_blocks = 0
    pv_rows = 0
    tilt_pv = math.radians(16.0)
    for b_idx, (du0, du1, dv0, dv1) in enumerate([
        (-9.9, 14.1, 62.2, 74.2),      # central-west mid roof (DOP20 PV zone 5)
        (-68.1, -44.1, 60.8, 72.8),    # north-west roof (DOP20 PV zone 3)
        (-112.8, -88.8, 55.6, 67.6),   # far west roof (DOP20 PV zone 4)
        (56.2, 80.2, 69.3, 81.3),      # south-east roof (DOP20 PV zone 1)
        (73.8, 97.8, 33.0, 45.0),      # east chamfer block (DOP20 PV zone 6)
        (82.6, 96.6, 7.8, 17.8),       # east corner block (DOP20 PV zone 7)
    ]):
        cu_pv = 0.5 * (du0 + du1)
        L_pv = (du1 - du0) - 1.4
        n_rows = 4
        pitch = ((dv1 - dv0) - 1.2) / float(n_rows)
        row_w = pitch * 0.72
        rise = row_w * math.tan(tilt_pv)
        u_span_tex = L_pv / 5.6
        v_span_tex = row_w / 3.3
        for r in range(n_rows):
            dv_c = dv0 + 0.6 + (r + 0.5) * pitch
            dv_lo = dv_c - row_w * 0.5
            dv_hi = dv_c + row_w * 0.5
            y_lo = y_deck + 0.22
            y_hi = y_lo + rise
            # 2 galvanized rack rails under panel row
            for dv_r, dy in ((dv_lo + 0.22, 0.18), (dv_hi - 0.22, 0.18 + rise - 0.04)):
                rx, rz = roof_pt(cu_pv, dv_r)
                emit_oriented_box(sc, rx, rz, ang, 0.0, 0.0, y_deck - 0.02, y_deck + dy, L_pv, 0.080, "GalvSteelDE", skip_bottom=True)
            # tilted PV glass face with FurnDE_SolarPanel cell texture
            x_la, z_la = roof_pt(cu_pv - L_pv * 0.5, dv_lo)
            x_ra, z_ra = roof_pt(cu_pv + L_pv * 0.5, dv_lo)
            x_rb, z_rb = roof_pt(cu_pv + L_pv * 0.5, dv_hi)
            x_lb, z_lb = roof_pt(cu_pv - L_pv * 0.5, dv_hi)
            pts_pv = [(x_la, y_lo, z_la), (x_ra, y_lo, z_ra), (x_rb, y_hi, z_rb), (x_lb, y_hi, z_lb)]
            cx_pv, cz_pv = roof_pt(cu_pv, dv_c)
            emit_oriented_quad_uv(sc, pts_pv, "FurnDE_SolarPanel",
                                  [(0.0, 0.0), (u_span_tex, 0.0), (u_span_tex, v_span_tex), (0.0, v_span_tex)],
                                  (cx_pv, y_hi + 2.0, cz_pv))
            # dark low-edge frame lip
            emit_oriented_box(sc, *roof_pt(cu_pv, dv_lo + 0.04), ang, 0.0, 0.0, y_lo - 0.05, y_lo + 0.10, L_pv + 0.08, 0.085, "IndDockDark087", skip_bottom=True)
            pv_rows += 1
        pv_blocks += 1
    print(f"  [JOKA roof C9] pv_blocks={pv_blocks}, pv_rows={pv_rows}")
    # ---- Cycle 10: east-corner roof access hatch + 2 galvanized roof vent stacks (verified clear) ----
    c10_hatch_du, c10_hatch_dv = 88.0, 56.0
    hx_, hz_ = roof_pt(c10_hatch_du, c10_hatch_dv)
    c10_hatch_yaw = ang  # aligned with roof local u axis
    emit_oriented_box(sc, hx_, hz_, c10_hatch_yaw, 0.0, 0.0, y_deck - 0.04, y_deck + 0.46, 1.70, 1.40, "IndCorrGrey087", skip_bottom=True)
    emit_oriented_box(sc, hx_, hz_, c10_hatch_yaw, 0.0, 0.0, y_deck + 0.46, y_deck + 0.54, 1.86, 1.56, "IndDockDark087", skip_bottom=True)
    # hatch hinge knuckles + grab handle bar
    emit_oriented_box(sc, hx_, hz_, c10_hatch_yaw, 0.0, -0.60, y_deck + 0.54, y_deck + 0.62, 1.78, 0.08, "GalvSteelDE", skip_bottom=True)
    emit_oriented_box(sc, hx_, hz_, c10_hatch_yaw, 0.0, 0.42, y_deck + 0.54, y_deck + 0.64, 0.42, 0.045, "GalvSteelDE", skip_bottom=True)
    c10_vents = 0
    for v_du, v_dv in [(88.0, 92.0), (89.0, 101.0)]:
        vx_, vz_ = roof_pt(v_du, v_dv)
        _emit_vert_cyl(sc, vx_, vz_, y_deck - 0.03, y_deck + 0.86, 0.36, "GalvSteelDE", segs=6, cap=False)
        _emit_vert_cyl(sc, vx_, vz_, y_deck + 0.86, y_deck + 0.96, 0.48, "IndDockDark087", segs=6, cap=True)
        # outlet collar ring under mushroom cap
        _emit_vert_cyl(sc, vx_, vz_, y_deck + 0.80, y_deck + 0.87, 0.44, "IndDockDark087", segs=6, cap=False)
        c10_vents += 1
    print(f"  [JOKA roof C10] hatch=(88,56) vents={c10_vents}")
    # ---- Cycle 6: JOKA SE flank loading aprons, painted RM_ charging-zone arrows, yellow bollard lines ----
    # Verify apron spans strictly off asphalt, JOKA OBB collider & B12/B13 annex footprints.
    jok_coll = sc.collision_boxes[0] if sc.collision_boxes else None

    def _pt_in_jok_coll(x, z, pad=0.28):
        if not jok_coll:
            return False
        rad = math.radians(jok_coll["yawDeg"])
        ca, sa = math.cos(rad), math.sin(rad)
        dx, dz = x - jok_coll["cx"], z - jok_coll["cz"]
        u = dx * ca + dz * sa
        v = -dx * sa + dz * ca
        return abs(u) <= jok_coll["length"] * 0.5 + pad and abs(v) <= jok_coll["width"] * 0.5 + pad

    def _annex_blocked(x, z, pad=1.38):
        for pb in (b12_poly, b13_poly):
            if poly_contains(pb, x, z):
                return True
            for k in range(len(pb)):
                x1, z1 = pb[k]
                x2, z2 = pb[(k + 1) % len(pb)]
                ex_, ez_ = x2 - x1, z2 - z1
                l2 = ex_ * ex_ + ez_ * ez_
                tt = max(0.0, min(1.0, ((x - x1) * ex_ + (z - z1) * ez_) / l2)) if l2 > 1e-9 else 0.0
                if math.hypot(x - (x1 + tt * ex_), z - (z1 + tt * ez_)) < pad:
                    return True
        return False

    # Clearance helper for painted ground decals on JOKA apron
    def _paint_apron_quad(p0, p1, p2, p3, mat="RM_LoadingArrowDE", lift=0.032):
        for wx, wz in (p0, p1, p2, p3):
            if sc.is_asphalt(wx, wz) or _annex_blocked(wx, wz, 1.15):
                return False
        return _paint_ground_quad(sc, p0, p1, p2, p3, mat=mat, lift=lift)

    def add_loading_arrow(ax, az, bx, bz, width=0.58, head_len=1.35, head_w=1.18, lift=0.032,
                          mat="RM_LoadingArrowDE"):
        """Painted loading-zone arrow along a->b (shaft + triangular head) flush on concrete apron."""
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < head_len + 0.8:
            return 0
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux

        def pt(u, v):
            return (ax + ux * u + vx * v, az + uz * u + vz * v)

        cnt = 0
        # split shaft into 2 sub-quads for terrain safety
        shaft_len = L - head_len
        hw = width * 0.5
        for s_a, s_b in ((0.0, shaft_len * 0.5), (shaft_len * 0.5, shaft_len)):
            p0, p1, p2, p3 = pt(s_a, -hw), pt(s_b, -hw), pt(s_b, hw), pt(s_a, hw)
            if _paint_apron_quad(p0, p1, p2, p3, mat=mat, lift=lift):
                cnt += 1
        # arrowhead (triangulated as narrow quad + tip tri strip for clean bilinear paint)
        hh = head_w * 0.5
        p_b0, p_b1 = pt(shaft_len, -hh), pt(shaft_len, hh)
        p_m0, p_m1 = pt(shaft_len + head_len * 0.5, -hh * 0.5), pt(shaft_len + head_len * 0.5, hh * 0.5)
        p_tip = pt(L, 0.0)
        if _paint_apron_quad(p_b0, p_b1, p_m1, p_m0, mat=mat, lift=lift):
            cnt += 1
        # small tip quad near point (4 corners tightly around tip)
        if _paint_apron_quad(p_m0, p_m1, pt(L - 0.02, 0.06), pt(L - 0.02, -0.06), mat=mat, lift=lift):
            cnt += 1
        return cnt

    def _flush_concrete_patch(fr, u0, u1, d0, d1, mat="IndApronSlab087"):
        """Concrete loading apron slab (flagship IndApronSlab087 distinguishes from standard concrete_conc)."""
        corners = [
            face_pt(fr, u0, 0, d0)[0::2],
            face_pt(fr, u1, 0, d0)[0::2],
            face_pt(fr, u1, 0, d1)[0::2],
            face_pt(fr, u0, 0, d1)[0::2],
        ]
        return add_apron_quad(sc, corners, mat=mat, lift=0.021, nu_step=2.5, nv_step=2.5)

    se_apron_slabs = 0
    se_arrows = 0
    se_bollards = 0
    se_bay_lines = 0
    # 1) Flush concrete loading aprons on SE flank faces (wide spans clear of asphalt & B13)
    #    face 4,6,9,11,14,16: clear u 0.3..13.2; face 13: two clear spans (0.3..36.8 && 60.8..89.8); face 18: 0.3..29.8
    apron_plan = [
        (3, [(0.4, 15.8)]), (4, [(0.4, 13.2)]), (6, [(0.4, 13.8)]), (8, [(0.4, 14.8)]),
        (9, [(0.4, 13.2)]), (11, [(0.4, 13.8)]), (13, [(0.4, 36.5), (61.0, 89.8)]),
        (14, [(0.4, 13.8)]), (16, [(0.4, 13.8)]), (18, [(0.4, 29.8)]),
    ]
    # Keep slabs compact: d 0.35..5.15 (4.8 m wide loading strip) -> 2 grid strips along face
    for fi_a, spans_a in apron_plan:
        fr_a = bh.faces[str(fi_a)]
        # On dock faces the existing dock apron already covers d 0.35..3.45 -> only add outer loading strip 3.55..5.15 to avoid overlap.
        is_dock_face = any(fi_a == t[0] for t in chosen_dock_faces)
        d_start = 3.55 if is_dock_face else 0.35
        for ua, ub in spans_a:
            # shrink slightly against annex intrusion on face 13 (B13 at u 38.3..59.1)
            corners = [
                face_pt(fr_a, ua, 0, d_start)[0::2],
                face_pt(fr_a, ub, 0, d_start)[0::2],
                face_pt(fr_a, ub, 0, 5.15)[0::2],
                face_pt(fr_a, ua, 0, 5.15)[0::2],
            ]
            # verify corners & mids off asphalt (reject if any corner hits asphalt)
            okc = True
            for wx, wz in corners:
                if sc.is_asphalt(wx, wz) or _annex_blocked(wx, wz, 1.35):
                    okc = False
                    break
            if not okc:
                # trim toward center until clear
                trimmed = False
                for trim in (1.0, 2.0, 3.0):
                    ua2 = min(ub - 2.0, ua + trim)
                    ub2 = max(ua2 + 2.0, ub - trim)
                    c2 = [
                        face_pt(fr_a, ua2, 0, d_start)[0::2],
                        face_pt(fr_a, ub2, 0, d_start)[0::2],
                        face_pt(fr_a, ub2, 0, 5.15)[0::2],
                        face_pt(fr_a, ua2, 0, 5.15)[0::2],
                    ]
                    if all((not sc.is_asphalt(wx, wz)) and (not _annex_blocked(wx, wz, 1.35)) for wx, wz in c2):
                        corners = c2
                        ua, ub = ua2, ub2
                        trimmed = True
                        break
                if not trimmed:
                    continue
            if add_apron_quad(sc, corners, mat="IndApronSlab087", lift=0.021, nu_step=3.5, nv_step=2.4):
                se_apron_slabs += 1

    # 2) Painted loading-zone directional arrows + stall bay lines along inner SE flank aprons
    #    Each arrow centered in an apron bay, aligned along face tangent (u) pointing toward dock doors.
    arrow_plan = [
        (3, 8.0, 0.0, 5.0), (4, 6.8, 2.5, 11.0), (6, 7.0, 2.5, 11.0), (8, 7.5, 2.5, 11.0),
        (9, 6.8, 2.5, 11.0), (11, 7.0, 2.5, 11.0),
        (13, 9.0, 2.5, 13.0), (13, 24.0, 2.5, 13.0), (13, 70.0, 2.5, 13.0), (13, 83.0, 2.5, 13.0),
        (14, 7.0, 2.5, 11.0), (16, 7.0, 2.5, 11.0), (18, 8.0, 2.5, 13.0), (18, 22.0, 2.5, 13.0),
    ]
    for fi_a, u_c, d_in, d_out in arrow_plan:
        fr_a = bh.faces[str(fi_a)]
        # arrow lies on apron strip at fixed lateral depth d=3.35 pointing along +u
        pA = face_pt(fr_a, u_c - (d_out - d_in) * 0.5, 0, 3.35)[0::2]
        pB = face_pt(fr_a, u_c + (d_out - d_in) * 0.5, 0, 3.35)[0::2]
        # verify clear centerline off annex/asphalt
        mx, mz = face_pt(fr_a, u_c, 0, 3.35)[0::2]
        if sc.is_asphalt(mx, mz) or _annex_blocked(mx, mz, 1.3):
            continue
        se_arrows += add_loading_arrow(pA[0], pA[1], pB[0], pB[1], width=0.78, head_len=1.66, head_w=1.50, lift=0.032,
                                       mat="RM_LoadingYellow087")
    # Additional loading-bay black/yellow-ish white hatch divider stripes along selected SE loading apron fronts
    for fi_a, u_c, span in [(13, 16.5, 11.0), (13, 77.0, 12.0), (18, 15.0, 12.0), (3, 8.0, 9.0), (8, 7.5, 9.0)]:
        fr_a = bh.faces[str(fi_a)]
        u0, u1 = u_c - span * 0.5, u_c + span * 0.5
        for d_chk in (1.0, 3.35, 5.0):
            px_, _, pz_ = face_pt(fr_a, u0, 0, d_chk)
            if sc.is_asphalt(px_, pz_) or _annex_blocked(px_, pz_, 1.25):
                break
        else:
            # 2 edge boundary lines along depth + short end ticks (white painted loading stall)
            for u_l in (u0, u1):
                a0 = face_pt(fr_a, u_l, 0, 0.75)[0::2]
                a1 = face_pt(fr_a, u_l, 0, 4.95)[0::2]
                se_bay_lines += _paint_stripe_line(sc, a0[0], a0[1], a1[0], a1[1], width=0.12, lift=0.032, seg_len=2.0)
            for d_l in (0.75, 4.95):
                b0 = face_pt(fr_a, u0, 0, d_l)[0::2]
                b1 = face_pt(fr_a, u1, 0, d_l)[0::2]
                se_bay_lines += _paint_stripe_line(sc, b0[0], b0[1], b1[0], b1[1], width=0.12, lift=0.032, seg_len=2.5)

    # 2b) Cycle 7: bold yellow loading-lane edge banding along apron fronts (45-degree aerial readability)
    se_yellow_bands = 0
    for fi_b, ua_b, ub_b in [
        (3, 0.8, 15.2), (4, 0.8, 12.8), (6, 0.8, 13.4), (8, 0.8, 14.4), (9, 0.8, 12.8),
        (11, 0.8, 13.4), (13, 0.8, 36.0), (13, 61.5, 89.4), (14, 0.8, 13.4),
        (16, 0.8, 13.4), (18, 0.8, 29.4),
    ]:
        fr_b = bh.faces[str(fi_b)]
        uu = ua_b
        while uu < ub_b - 0.05:
            u2 = min(ub_b, uu + 2.0)
            p00 = face_pt(fr_b, uu, 0, 4.88)[0::2]
            p10 = face_pt(fr_b, u2, 0, 4.88)[0::2]
            p11 = face_pt(fr_b, u2, 0, 5.10)[0::2]
            p01 = face_pt(fr_b, uu, 0, 5.10)[0::2]
            if _paint_apron_quad(p00, p10, p11, p01, mat="RM_LoadingYellow087", lift=0.031):
                se_yellow_bands += 1
            uu = u2
    print(f"  [JOKA SE apron C7] yellow_bands={se_yellow_bands}")

    # 3) Protective yellow bollard lines along outer apron edges (d=5.08) and flank ends
    #    JOKA OBB collider boundary stops at d~4.4; d=5.08 keeps ALL bollards strictly outside collider.
    #    Each bollard: 4-sided square yellow steel (IndSignYellow087) with recessed dark band, buried -0.22m.
    def _add_safety_bollard(wx, wz, mat_body="IndSignYellow087", h=0.98, arm_pad=0.085):
        if sc.is_asphalt(wx, wz) or _pt_in_jok_coll(wx, wz, 0.30) or _annex_blocked(wx, wz, 0.95):
            return 0
        gy_b = float(sc.ground_y(wx, wz))
        _emit_vert_cyl(sc, wx, wz, gy_b - 0.22, gy_b + h, 0.088, mat_body, segs=6, uv_v=1.1, square=True, cap=True)
        return 1

    bollard_faces = [
        (3, [(0.9, 4.5), (11.5, 15.1)]),
        (4, [(0.8, 4.0), (9.8, 13.0)]),
        (6, [(0.8, 4.4), (10.0, 13.6)]),
        (8, [(0.8, 4.6), (11.0, 14.6)]),
        (9, [(0.8, 4.0), (9.8, 13.0)]),
        (11, [(0.8, 4.4), (10.0, 13.6)]),
        (13, [(0.9, 4.8), (12.4, 16.4), (25.2, 29.2), (65.0, 69.0), (81.2, 85.2)]),
        (14, [(0.8, 4.4), (10.0, 13.6)]),
        (16, [(0.8, 4.4), (10.0, 13.6)]),
        (18, [(0.9, 5.0), (11.5, 15.5), (23.5, 27.5)]),
    ]
    for fi_b, spans_b in bollard_faces:
        fr_b = bh.faces[str(fi_b)]
        for ua, ub in spans_b:
            n_b = max(2, int(round(abs(ub - ua) / 1.75)) + 1)
            for k in range(n_b):
                t = k / float(n_b - 1)
                u_b = ua + (ub - ua) * t
                px_, _, pz_ = face_pt(fr_b, u_b, 0, 5.08)
                se_bollards += _add_safety_bollard(px_, pz_)

    print(f"  [JOKA SE apron C6] slabs={se_apron_slabs}, arrows={se_arrows}, bay_lines={se_bay_lines}, bollards={se_bollards}")

    # ---- Cycle 7: JOKA active freight yard - docked semi-trailers, tractor cabs, forklifts, pallets, rooftop JOKA signage ----
    sign_key = make_sign(sc, "JOKA KASSEL", (0, 74, 146), (255, 255, 255))
    roof_signs = 0
    for fi_s, u_s, w_s in [
        (13, 24.0, 16.0), (13, 66.5, 16.0), (18, 15.0, 14.0),
        (20, 72.0, 16.0), (20, 101.4, 16.0), (19, 55.7, 16.0), (2, 50.0, 16.0),
    ]:
        roof_signs += add_roof_billboard(sc, bh, poly, y_deck, fi_s, u_s, width=w_s, d_in=1.9, sign_key=sign_key)
    docked_trailers = 0
    annex_polys = (b12_poly, b13_poly)
    # Cycle 8: lower face-13 u=62.17 docked trailer top by 0.15 m (height_top 3.42 -> 3.27)
    # for clean clearance under the canopy slab & navy fascia lip at low viewing angles.
    for idx_d, (fi_d, u_d, L_d, h_d) in enumerate([
        (13, 10.939, 8.4, 3.42), (13, 62.173, 8.4, 3.27), (13, 79.251, 8.2, 3.42), (18, 8.74, 8.0, 3.42),
    ]):
        docked_trailers += add_docked_trailer(sc, bh.faces[str(fi_d)], u_d, L_d, d0=0.48, height_top=h_d,
                                              chk_id=f"trailer_joka_docked_{idx_d}", annex_polys=annex_polys)
    tractors = 0
    # standalone tractor parked on SE face-13 loading bay between dock door 28.02 and B13 annex
    fr13 = bh.faces["13"]
    tx13, _, tz13 = face_pt(fr13, 33.65, 0, 3.55)
    yaw_tan13 = math.degrees(math.atan2(fr13["uz"], fr13["ux"]))
    tractors += add_tractor_cab(sc, tx13, tz13, yaw_tan13, cab_mat="IndTrailerWhite087", chk_id="tractor_joka_se_0")
    # tractor facing the face-18 apron between docked trailer at 8.74 and next door bay
    fr18 = bh.faces["18"]
    tx18, _, tz18 = face_pt(fr18, 15.75, 0, 3.40)
    yaw_tan18 = math.degrees(math.atan2(fr18["uz"], fr18["ux"]))
    tractors += add_tractor_cab(sc, tx18, tz18, yaw_tan18, cab_mat="IndContBlue087", chk_id="tractor_joka_ne_1")
    # tractors staged in JOKA NW concrete staging bays (aligned with u20)
    for idx_nw, (s_tr, d_tr, cab_m) in enumerate([(49.75, 13.0, "IndTrailerWhite087"),
                                                   (58.25, 13.0, "IndContBlue087"),
                                                   (95.75, 13.0, "IndContBlue087"),
                                                   (141.75, 12.5, "IndTrailerWhite087")]):
        tx_n, tz_n = nw_pt(s_tr, d_tr)
        tractors += add_tractor_cab(sc, tx_n, tz_n, yaw20, cab_mat=cab_m, chk_id=f"tractor_joka_nw_{idx_nw}")
    forklifts = 0
    for label_fl, fi_fl, u_fl, d_fl in [
        ("forklift_joka_0", 13, 70.02, 2.78), ("forklift_joka_1", 18, 14.85, 2.55),
    ]:
        fr_fl = bh.faces[str(fi_fl)]
        fx, _, fz = face_pt(fr_fl, u_fl, 0, d_fl)
        yaw_fl = math.degrees(math.atan2(fr_fl["uz"], fr_fl["ux"]))
        forklifts += add_forklift(sc, fx, fz, yaw_fl, label_id=label_fl)
    pallets = 0
    for label_p, fi_p, u_p, d_p, var_p in [
        ("pallet_0", 13, 66.01, 1.38, 0), ("pallet_1", 13, 73.25, 1.38, 2),
        ("pallet_2", 13, 86.15, 2.45, 1), ("pallet_3", 18, 18.85, 2.55, 0),
        ("pallet_4", 3, 8.00, 2.35, 1),
    ]:
        fr_p = bh.faces[str(fi_p)]
        px, _, pz = face_pt(fr_p, u_p, 0, d_p)
        yaw_p = math.degrees(math.atan2(fr_p["uz"], fr_p["ux"]))
        pallets += add_pallet_stack(sc, px, pz, yaw_p, variant=var_p, chk_id=label_p)
    print(f"  [JOKA C7 freight] roof_signs={roof_signs} docked_trailers={docked_trailers} tractors={tractors} forklifts={forklifts} pallets={pallets}")


def build_and_spec(sc, eid, title, bbox):
    glb_path = os.path.join(ksh.ASSETS_DIR, "landmarks", f"{eid}.glb")
    if DRY_RUN:
        print(f"[KS-087][DRY] {eid}: tris={sc.mesh.triangle_count()} verts={len(sc.mesh.verts)} trees={len(sc.tree_instances)} lamps={len(sc.lamp_positions)} masks={len(sc.masks)} coll={len(sc.collision_boxes)} mats={len(set(sc.mesh.face_mats))}")
        return {"scene": sc, "id": eid, "name": title, "glb": glb_path, "report": {"tris": sc.mesh.triangle_count(), "tree_instances": sc.tree_instances, "masks": sc.masks, "collision_boxes": sc.collision_boxes, "ok": True}}
    # Cycle 7: tightened per-GLB cap to 2.12 MiB (6/6 GLBs comfortably <= 2.12 MiB)
    ok, rep = sc.build_and_verify(glb_path, max_mib=2.12, raise_on_fail=False)
    print(f"[KS-087] {eid}: ok={ok} size_mib={rep.get('size_mib')} tris={rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation_m')} wavy={rep.get('wavy_curb_ok')} sink={rep.get('wheel_sink_m')} masks={len(rep.get('masks') or [])} trees={len(rep.get('tree_instances') or [])} lamps={rep.get('lamp_count')}")
    if rep.get("errors"):
        print(f"  [ERRORS] {rep['errors']}")
    return {"scene": sc, "id": eid, "name": title, "glb": glb_path, "report": rep}


def build_block_west_nord(gt):
    eid, title, bbox = "ks087_west_nord", "KS-087 West Gewerbe Nord (Scheuch / DEKRA)", (4675.0, 5020.0, -1890.5, -1650.0)
    x0, x1, z0, z1 = bbox
    anc_x, anc_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    rad = min(460.0, max(180.0, math.hypot(x1 - x0, z1 - z0) * 0.55 + 30.0))
    sc = MapScene(name="ks087_west_nord", tiles=TILES, anchor_xz=(round(anc_x, 2), round(anc_z, 2)), radius=round(rad, 1), mask_bounds=bbox)
    register_mats(sc)
    bl = [b for b in gt["buildings"] if int(b["_orig_idx"]) in (17, 20, 25, 28)]
    bl.sort(key=lambda b: b["_orig_idx"])
    for b in bl:
        add_detailed_building(sc, b, bbox, int(b["_orig_idx"]))
    add_yard_details_west_nord(sc, {int(b["_orig_idx"]): b for b in bl})

    # Trees in clear gaps around halls
    rng = random.Random(8711)
    for k, (tx, tz) in enumerate([
        (4700, -1760), (4780, -1770), (4810, -1752), (4880, -1760), (4960, -1758),
        (5010, -1790), (5035, -1830), (4750, -1802), (4900, -1905), (4810, -1900),
        (4895, -1850), (4690, -1880),
    ]):
        place_tree_spaced(sc, tx, tz, ["linden", "oak", "birch"][k % 3], 0.85 + 0.25 * rng.random(), rng.uniform(0, 360))
    # One parked trailer/container near Scheuch
    add_trailer(sc, 4820.0, -1892.0, 30.0, "trailer_wn_0")
    # Cycle 3: galvanized bollard lines at interior Gewerbe yard entry throats
    nb = 0
    for p0, p1, st in [
        ((4806.0, -1874.0), (4842.0, -1874.0), "galv_cyl"),
        ((4862.0, -1814.0), (4900.0, -1814.0), "galv_cyl"),
        ((4958.0, -1904.0), (4986.0, -1918.0), "galv_cyl"),
        ((4698.0, -1756.0), (4718.0, -1756.0), "yellow"),
    ]:
        nb += add_bollard_line(sc, p0, p1, spacing=1.8, style=st)
    print(f"  [west_nord bollards] placed={nb}")
    return build_and_spec(sc, eid, title, bbox)


def build_block_west_sued(gt):
    eid, title, bbox = "ks087_west_sued", "KS-087 West Gewerbe Sued (Linss / Foerch / Siemon)", (4675.0, 5020.0, -2350.0, -1890.5)
    x0, x1, z0, z1 = bbox
    anc_x, anc_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    rad = min(460.0, max(180.0, math.hypot(x1 - x0, z1 - z0) * 0.55 + 30.0))
    sc = MapScene(name="ks087_west_sued", tiles=TILES, anchor_xz=(round(anc_x, 2), round(anc_z, 2)), radius=round(rad, 1), mask_bounds=bbox)
    register_mats(sc)
    bl = [b for b in gt["buildings"] if int(b["_orig_idx"]) in (2, 6, 7, 8, 10, 22, 23, 27)]
    bl.sort(key=lambda b: b["_orig_idx"])
    for b in bl:
        i_ = int(b["_orig_idx"])
        # Cycle 4: entrance awnings/steps on medium trade offices; ladder/downspouts on larger halls
        _meta = BLD_META.get(i_, None)
        want_shop = bool(_meta[5]) if _meta else False
        accent = "IndAwningRed087" if i_ in (7, 10) else "IndAwningNavy087"
        add_detailed_building(
            sc, b, bbox, i_,
            office_entry=(not want_shop),
            office_accent=accent,
            add_ladder=(i_ in (2, 8)),
            add_downspouts=True,
        )
    add_yard_details_west_sued(sc)

    # Additional trees
    rng = random.Random(8722)
    for k, (tx, tz) in enumerate([
        (4720, -1960), (4700, -2040), (4760, -2030), (4840, -2040), (4950, -2050),
        (4990, -2010), (4975, -1960), (4870, -1925), (4790, -1995), (4910, -2070),
    ]):
        place_tree_spaced(sc, tx, tz, ["linden", "birch", "oak"][k % 3], 0.85 + 0.25 * rng.random(), rng.uniform(0, 360))
    # NVV stop Potsdamer Strasse pylon & shelter
    if not sc.is_asphalt(4967.6, -1909.0):
        furniture_de.add_nvv_stop_pylon(sc, (4967.6, -1909.0), yaw=0.0)
        if not sc.is_asphalt(4970.0, -1908.0):
            sc.add_bus_shelter((4970.0, -1908.0), yaw=150.0, bays=2, style="de_glass_dark")
    # StVO sign near courtyard entrance
    sc.add_stvo_sign((4852.0, -1898.0), yaw=30.0, code="Z274-30", height=2.2)
    # Cycle 3: galvanized bollard lines at yard entry throats
    nb = 0
    for p0, p1, st in [
        ((4738.0, -2026.0), (4808.0, -2026.0), "galv_cyl"),
        ((4814.0, -2038.0), (4842.0, -2038.0), "yellow"),
        ((4916.0, -2050.0), (4948.0, -2050.0), "galv_cyl"),
    ]:
        nb += add_bollard_line(sc, p0, p1, spacing=1.8, style=st)
    print(f"  [west_sued bollards] placed={nb}")
    return build_and_spec(sc, eid, title, bbox)


def build_block_center(gt):
    eid, title, bbox = "ks087_center_gewerbe", "KS-087 Center Gewerbe & Logistik", (5020.5, 5260.0, -2350.0, -1850.0)
    x0, x1, z0, z1 = bbox
    anc_x, anc_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    rad = min(460.0, max(180.0, math.hypot(x1 - x0, z1 - z0) * 0.55 + 30.0))
    sc = MapScene(name="ks087_center_gewerbe", tiles=TILES, anchor_xz=(round(anc_x, 2), round(anc_z, 2)), radius=round(rad, 1), mask_bounds=bbox)
    register_mats(sc)
    bl = [b for b in gt["buildings"] if int(b["_orig_idx"]) in (15, 24)]
    bl.sort(key=lambda b: b["_orig_idx"])
    for b in bl:
        i_ = int(b["_orig_idx"])
        add_detailed_building(
            sc, b, bbox, i_,
            office_entry=True,
            office_accent="IndAwningNavy087",
            add_ladder=True,
            add_downspouts=True,
        )
    add_yard_details_center(sc)
    rng = random.Random(8733)
    for k, (tx, tz) in enumerate([
        (5170, -2020), (5205, -1980), (5225, -1935), (5235, -1875), (5125, -1930),
        (5050, -1975), (5100, -2040), (5175, -2055), (5230, -2030), (5120, -1840),
    ]):
        place_tree_spaced(sc, tx, tz, ["linden", "oak", "birch"][k % 3], 0.88 + 0.22 * rng.random(), rng.uniform(0, 360))
    # Glass recycling bank & utility props in clear yard spot
    if not sc.is_asphalt(5110.0, -1975.0):
        furniture_de.add_hex_concrete_planter(sc, (5110.0, -1975.0), yaw=15.0, with_shrub=True)
    if not sc.is_asphalt(5145.0, -2010.0):
        furniture_de.add_stvo_bollard(sc, (5145.0, -2010.0), yaw=0.0, style="drop_post")
    return build_and_spec(sc, eid, title, bbox)


def build_block_joka(gt):
    eid, title, bbox = "ks087_joka_logistik", "KS-087 Jordan JOKA Kassel Logistik", (5260.0, 5780.0, -2350.0, -1850.0)
    x0, x1, z0, z1 = bbox
    anc_x, anc_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    rad = min(460.0, max(180.0, math.hypot(x1 - x0, z1 - z0) * 0.55 + 30.0))
    sc = MapScene(name="ks087_joka_logistik", tiles=TILES, anchor_xz=(round(anc_x, 2), round(anc_z, 2)), radius=round(rad, 1), mask_bounds=bbox)
    register_mats(sc)
    # JOKA main hall via custom builder
    build_joka(sc)
    # B12 & B13 annexes
    for b in sorted([b for b in gt["buildings"] if int(b["_orig_idx"]) in (12, 13)], key=lambda b: b["_orig_idx"]):
        add_detailed_building(sc, b, bbox, int(b["_orig_idx"]))
    # Trees around west/south perimeter (clear)
    rng = random.Random(8744)
    for k, (tx, tz) in enumerate([
        (5270, -2030), (5262, -2105), (5280, -2160), (5330, -2220), (5400, -2200),
        (5470, -2130), (5560, -2075), (5585, -2010), (5600, -1920), (5580, -1865),
        (5268, -1915), (5560, -2200), (5450, -2260),
    ]):
        place_tree_spaced(sc, tx, tz, ["linden", "oak", "birch", "conifer"][k % 4], 0.88 + 0.25 * rng.random(), rng.uniform(0, 360))
    return build_and_spec(sc, eid, title, bbox)


def build_block_north(gt):
    eid, title, bbox = "ks087_north_handel", "KS-087 Hannoversche Strasse Handel", (5020.5, 5780.0, -1850.0, -1650.0)
    x0, x1, z0, z1 = bbox
    anc_x, anc_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    rad = min(460.0, max(180.0, math.hypot(x1 - x0, z1 - z0) * 0.55 + 30.0))
    sc = MapScene(name="ks087_north_handel", tiles=TILES, anchor_xz=(round(anc_x, 2), round(anc_z, 2)), radius=round(rad, 1), mask_bounds=bbox)
    register_mats(sc)
    # Cycle 6: shared 2x2 fascia-sign atlas (HANDEL / GEWERBE / GEWERBE_BLUE / HANDWERK)
    # replaces separate ShopSign_*.jpg textures on B18/B19/B26/B29 to reclaim GLB headroom.
    sign_atlas = _make_handel_sign_atlas(sc)
    bl = [b for b in gt["buildings"] if int(b["_orig_idx"]) in (11, 18, 19, 26, 29)]
    bl.sort(key=lambda b: b["_orig_idx"])
    for b in bl:
        i_ = int(b["_orig_idx"])
        # Cycle 4: restore TRUE deep recessed windows on primary street facade of the 3 largest Handel buildings
        # (B18, B29, B19); smaller B11/B26 stay compact on all faces to preserve budget.
        deep_prim = i_ in (18, 19, 29)
        # Cycle 5: crisp secondary street-visible shopfront/portal glazing + awnings on B18, B19, B29
        if i_ == 18:
            sec_shop = {"fi": 0, "width": 11.2, "accent": "IndAwningNavy087", "sign": "HANDEL",
                        "bg": (30, 56, 78), "fg": (246, 244, 236), "n_bays": 4, "u_frac": 0.5}
            add_detailed_building(sc, b, bbox, i_, compact_windows=True, deep_primary=deep_prim,
                                  secondary_shopfront=sec_shop, add_fascia_strip=True, sign_atlas=sign_atlas)
        elif i_ == 19:
            sec_shop = {"fi": 1, "width": 11.4, "accent": "IndAwningRed087", "sign": "GEWERBE",
                        "bg": (42, 48, 56), "fg": (246, 244, 236), "n_bays": 4, "u_frac": 0.5}
            add_detailed_building(sc, b, bbox, i_, compact_windows=True, deep_primary=deep_prim,
                                  secondary_shopfront=sec_shop, add_fascia_strip=True, sign_atlas=sign_atlas)
        elif i_ == 29:
            sec_shop = {"fi": 1, "width": 13.2, "accent": "IndAwningNavy087", "sign": "GEWERBE",
                        "bg": (42, 48, 56), "fg": (246, 244, 236), "n_bays": 5, "u_frac": 0.5}
            add_detailed_building(sc, b, bbox, i_, compact_windows=True, deep_primary=deep_prim,
                                  secondary_shopfront=sec_shop, add_fascia_strip=True, sign_atlas=sign_atlas)
        else:
            add_detailed_building(sc, b, bbox, i_, compact_windows=True, deep_primary=deep_prim, sign_atlas=sign_atlas)

    # ---- Smooth sidewalks & beveled granite curbs along Hannoversche / Stuttgarter / Potsdamer frontage ----
    sidewalks = [
        # R13 Stuttgarter Strasse outer NE side (175 m)
        ([(5541.3, -1656.5), (5455.8, -1809.1)], +1),
        # R6 main road outer E side (179 m)
        ([(5633.7, -1845.0), (5722.6, -1689.9)], +1),
        # R21 Hannoversche connector (117 m)
        ([(5420.8, -1656.1), (5355.1, -1752.7)], +1),
        # R24 mid link (98 m)
        ([(5358.2, -1758.2), (5444.2, -1806.1)], +1),
        # R15 Hannoversche Strasse west wing (173 m)
        ([(5191.6, -1740.5), (5041.4, -1653.7)], +1),
        # R25 Potsdamer north link (93 m)
        ([(5119.7, -1874.7), (5165.4, -1793.8)], +1),
        # R16 Stuttgarter east link trimmed inside bbox (clipped z >= -1848)
        ([(5458.1, -1814.0), (5475.0, -1852.0)], +1),
        # R14 south link trimmed inside bbox (z >= -1849)
        ([(5341.0, -1815.6), (5397.0, -1849.0)], +1),
        # R38 west link
        ([(5349.7, -1761.1), (5323.7, -1799.1)], +1),
    ]
    for pts, side in sidewalks:
        # clip any endpoint slightly above z=-1651.2
        pts = [(x, min(-1651.2, z)) for x, z in pts]
        try:
            sc.add_sidewalk(pts, side=side, width=2.2, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
        except Exception as e:
            print(f"  [warn] sidewalk skipped {pts[0]}: {e}")

    # ---- Streetlamps at pre-verified clear sidewalk stations (>=1.35m from any GM_ASPHALT) ----
    lamp_stations = [
        # R13 Stuttgarter Strasse
        (5542.3, -1657.1), (5528.1, -1682.5), (5513.8, -1708.0), (5499.6, -1733.4), (5485.3, -1758.8),
        # R6 main corridor
        (5632.7, -1844.4), (5647.5, -1818.6), (5662.3, -1792.7), (5677.1, -1766.9), (5691.9, -1741.0), (5706.7, -1715.2), (5721.6, -1689.3),
        # R21 Hannoversche connector
        (5421.6, -1656.7), (5405.2, -1680.8), (5388.8, -1705.0), (5372.4, -1729.1), (5355.9, -1753.3),
        # R24 mid link
        (5358.8, -1757.2), (5387.5, -1773.1), (5416.1, -1789.1), (5444.8, -1805.1),
        # R15 Hannoversche Strasse west wing
        (5190.9, -1741.7), (5160.9, -1724.4), (5130.8, -1707.0), (5100.8, -1689.6), (5070.7, -1672.3), (5040.7, -1654.9),
        # R25 Potsdamer north link
        (5118.8, -1874.2), (5134.1, -1847.2), (5149.3, -1820.3), (5164.5, -1793.3),
        # R38 west connector
        (5350.7, -1761.8), (5324.7, -1799.8),
    ]
    for lx, lz in lamp_stations:
        # strict local clearance check (1.35 m radius) before placement
        ok_l = True
        for dx in (-1.35, -0.65, 0.0, 0.65, 1.35):
            for dz in (-1.35, -0.65, 0.0, 0.65, 1.35):
                if math.hypot(dx, dz) <= 1.38 and sc.is_asphalt(lx + dx, lz + dz):
                    ok_l = False
                    break
            if not ok_l:
                break
        if ok_l:
            sc.add_lamp_row([(lx, lz)], spacing=29.0, style="de_galv_led", min_dedup_m=11.0, height=8.2)

    # ---- Parking bays at verified clear spots ----
    # Cycle 3: all 5 north bays populated with curated parked cars/vans (seated flush, 0 sink)
    bay_defs = [
        # (cx, cz, yaw_deg, L, W, bays, slots, styles, colors)
        (5656.0, -1713.5, 0.0, 16.0, 5.0, 5, [0, 2, 3], ["sedan", "wagon", "van", "sedan", "wagon"],
         [(192, 195, 198), (34, 38, 44), (134, 36, 34), (36, 68, 122), (212, 208, 196)]),
        (5480.0, -1838.0, 150.0, 16.0, 5.0, 5, [1, 2, 4], ["wagon", "sedan", "van", "sedan", "wagon"],
         [(94, 100, 106), (212, 208, 196), (134, 36, 34), (192, 195, 198), (34, 38, 44)]),
        (5310.0, -1780.0, 0.0, 16.0, 5.0, 5, [0, 1, 3, 4], ["sedan", "van", "wagon", "sedan", "van"],
         [(192, 195, 198), (134, 36, 34), (34, 38, 44), (36, 68, 122), (212, 208, 196)]),
        (5475.0, -1757.0, 60.0, 15.0, 5.0, 4, [0, 2], ["van", "wagon", "sedan", "wagon"],
         [(36, 68, 122), (212, 208, 196), (34, 38, 44), (134, 36, 34)]),
        (5700.0, -1800.0, 0.0, 16.0, 5.0, 4, [0, 1, 2], ["sedan", "wagon", "van", "sedan"],
         [(192, 195, 198), (34, 38, 44), (134, 36, 34), (36, 68, 122)]),
    ]
    north_cars = 0
    for cx_, cz_, yaw_, L_, W_, nb_, slots_, st_, cl_ in bay_defs:
        north_cars += populate_bay_cars(sc, cx_, cz_, yaw_, L_, W_, bays=nb_, slots=slots_, styles=st_, colors=cl_)
        add_bay_rect(sc, cx_, cz_, yaw_, L_, W_, bays=nb_, surface="concrete_conc", with_cars=False)
    print(f"  [north_handel bays] curated parked cars={north_cars}")

    # ---- Cycle 6: 4 extra clear parking bays (14x4.8 m, concrete, white stall stripes) ----
    # Verified clear of asphalt, buildings, trees, lamps, props and existing 5 bays.
    # Cycle 6: bays kept empty (stripes only) to hold north_handel <= 2.20 MiB after cabinet/sign/tree additions.
    # Cycle 7: staggered 5-car (42%) occupancy across the 12 new stalls (40-60% occupancy band)
    extra_bay_defs = [
        (5240.0, -1700.0, 0.0, 14.0, 4.8, 3, [0, 2], ["sedan", "wagon", "van"],
         [(192, 195, 198), (36, 68, 122), (134, 36, 34)]),
        (5435.0, -1695.0, 0.0, 14.0, 4.8, 3, [1], ["wagon", "van", "sedan"],
         [(212, 208, 196), (94, 100, 106), (34, 38, 44)]),
        (5500.0, -1690.0, 0.0, 14.0, 4.8, 3, [0], ["van", "sedan", "wagon"],
         [(34, 38, 44), (212, 208, 196), (192, 195, 198)]),
        (5690.0, -1820.0, 0.0, 14.0, 4.8, 3, [2], ["sedan", "wagon", "van"],
         [(134, 36, 34), (36, 68, 122), (212, 208, 196)]),
    ]
    extra_bays_ok = 0
    extra_bays_cars = 0
    for cx_, cz_, yaw_, L_, W_, nb_, slots_, st_, cl_ in extra_bay_defs:
        extra_bays_cars += populate_bay_cars(sc, cx_, cz_, yaw_, L_, W_, bays=nb_, slots=slots_, styles=st_, colors=cl_)
        res_b = add_bay_rect(sc, cx_, cz_, yaw_, L_, W_, bays=nb_, surface="concrete_conc", with_cars=False)
        if res_b is not None:
            extra_bays_ok += 1
    print(f"  [north_handel bays C6/C7] extra_bays_ok={extra_bays_ok} extra_cars={extra_bays_cars}")

    # Cycle 4: north bays already get built-in white stall stripes from add_bay_rect/add_parking_bay; no extra overlay needed.

    # ---- NVV stop pylons & bus shelters (Cycle 4: restored 3 well-spaced stops; 3rd shelter relocated clear) ----
    furniture_de.add_nvv_stop_pylon(sc, (5031.6, -1670.6), yaw=0.0)
    furniture_de.add_nvv_stop_pylon(sc, (5182.67, -1760.06), yaw=0.0)
    sc.add_bus_shelter((5035.0, -1668.0), yaw=0.0, bays=2, style="de_glass_dark")
    sc.add_bus_shelter((5182.0, -1758.0), yaw=30.0, bays=2, style="de_glass_dark")
    # Cycle 4 3rd Hannoversche glass shelter moved to verified 42m-clear median/R15 spot (5090,-1688) yaw=30:
    # 0 asphalt hits, 5.6 m clear of road, 45+ m clear of sh1/sh2/pylon/planter cluster -> fully readable from R15 & aerial.
    sc.add_bus_shelter((5090.0, -1688.0), yaw=30.0, bays=2, style="de_glass_dark")

    # ---- Cycle 3: flush RM_* zebra & cycle-crossing markings at Stuttgarter / Hannoversche junction throats ----
    rm_z = 0
    rm_c = 0
    # Junction throats (verified live-asphalt spans in north_handel bbox):
    # 1) Stuttgarter/Hannoversche main junction throat (x~5196, z~-1742) — wide multi-lane zebra across junction mouth
    rm_z += add_rm_zebra_auto(sc, 5196.0, -1742.0, 90.0, width=3.2)
    # 2) Secondary throat just west on junction approach (cross yaw 70 around 5185,-1735)
    rm_z += add_rm_zebra_auto(sc, 5185.0, -1735.0, 70.0, width=3.0)
    # 3) Hannoversche Strasse west wing near NVV stop (across 4.0m road)
    rm_z += add_rm_zebra_auto(sc, 5102.0, -1688.0, 60.0, width=3.2)
    rm_z += add_rm_zebra_auto(sc, 5140.0, -1709.0, 60.0, width=3.0)
    # 4) Potsdamer north link throats (R25)
    rm_z += add_rm_zebra_auto(sc, 5151.0, -1824.0, 150.0, width=3.2)
    rm_z += add_rm_zebra_auto(sc, 5175.0, -1783.0, 150.0, width=3.0)
    # 5) Hannoversche spur (east stub) near north parking bays
    rm_z += add_rm_zebra_auto(sc, 5228.0, -1759.2, 90.0, width=3.0)
    # Cycle crossings (brick-red RM_CycleRedDE + white borders/pictogram)
    rm_c += add_rm_cycle_auto(sc, 5119.0, -1695.0, 60.0, width=2.1)
    rm_c += add_rm_cycle_auto(sc, 5163.0, -1805.0, 150.0, width=2.1)
    rm_c += add_rm_cycle_auto(sc, 5144.0, -1838.0, 150.0, width=2.1)
    rm_c += add_rm_cycle_auto(sc, 5184.5, -1735.0, 70.0, width=2.0)
    # subtle stop-line bars at junction throats (RM_ZebraStripeDE)
    for (cx_, cz_, yaw_, L_, W_) in [
        (5190.0, -1728.5, 20.0, 3.6, 0.35), (5144.0, -1704.5, 60.0, 4.2, 0.35),
        (5168.0, -1794.0, 150.0, 4.2, 0.35), (5234.0, -1762.0, 0.0, 4.4, 0.35),
    ]:
        rad = math.radians(yaw_)
        ux_, uz_ = math.cos(rad), math.sin(rad)
        vx_, vz_ = -uz_, ux_
        def qpt(u, v):
            return (cx_ + ux_ * u + vx_ * v, cz_ + uz_ * u + vz_ * v)
        if all(sc.is_asphalt(*qpt(u, v)) for u in (-L_ * 0.5, L_ * 0.5) for v in (-W_ * 0.5, W_ * 0.5)):
            _rm_quad(sc, qpt(-L_ * 0.5, -W_ * 0.5), qpt(-L_ * 0.5, W_ * 0.5), qpt(L_ * 0.5, W_ * 0.5), qpt(L_ * 0.5, -W_ * 0.5),
                     "RM_ZebraStripeDE", lift=0.021)
    print(f"  [north RM markings] zebra_quads={rm_z}, cycle_quads={rm_c}")

    # ---- StVO traffic signs at verified clear junctions ----
    for pos, yaw, code in [
        ((5447.0, -1805.0), 30.0, "Z205"),
        ((5357.0, -1755.0), 42.0, "Z205"),
        ((5577.0, -1845.0), 290.0, "Z274-30"),
        ((5717.0, -1675.0), 250.0, "H"),
        ((5445.6, -1814.5), 210.0, "Z350"),
        ((5032.6, -1670.6), 118.0, "H"),
        ((5140.0, -1730.0), 70.0, "Z215") if False else ((5350.0, -1750.0), 0.0, "Z274-30") if False else ((5420.0, -1654.0), 130.0, "Z205"),
    ]:
        if sc.is_asphalt(pos[0], pos[1]):
            continue
        sc.add_stvo_sign(pos, yaw=yaw, code=code, height=2.2)

    # ---- Street trees with Baumscheibe pits along sidewalks ----
    pit_trees = [
        (5364.7, -1828.0, "linden"),
        (5395.7, -1845.7, "linden"),
        (5512.2, -1710.4, "oak"),
        (5495.1, -1740.9, "linden"),
        (5478.0, -1771.4, "birch"),
        (5411.8, -1671.2, "linden"),
        (5398.6, -1690.5, "birch"),
        (5385.5, -1709.8, "linden"),
        (5372.4, -1729.1, "oak"),
        (5406.0, -1783.7, "linden"),
        (5423.2, -1793.3, "birch"),
        (5646.2, -1821.2, "linden"),
        (5718.0, -1688.0, "linden"),
    ]
    for tx, tz, sp in pit_trees:
        # verify clear square +/-1.2m
        ok = True
        for dx in (-1.2, 0.0, 1.2):
            for dz in (-1.2, 0.0, 1.2):
                if sc.is_asphalt(tx + dx, tz + dz):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        if any(math.hypot(tx - gx, tz - gz) < 7.5 for gx, gz in GLOBAL_TREES):
            continue
        sc.add_tree_pit_baumscheibe(tx, tz, size=1.4)
        sc.add_tree((tx, tz), species=sp, scale=0.92, yaw_deg=float((len(GLOBAL_TREES) * 53) % 360))
        GLOBAL_TREES.append((tx, tz))

    # ---- Additional green-buffer trees in clear north corners + Cycle 6 extra street trees (>=7.5m spacing) ----
    rng = random.Random(8755)
    for k, (tx, tz) in enumerate([
        (5262, -1662), (5300, -1735), (5580, -1665), (5755, -1770), (5760, -1850) if False else (5770, -1830),
        (5680, -1850) if False else (5660, -1842), (5325, -1795), (5380, -1800),
        # Cycle 6: additional verified clear green-buffer trees (0 asphalt/building/bay/prefix conflicts)
        (5560, -1668), (5470, -1680), (5320, -1755), (5620, -1800),
        (5745, -1810), (5560, -1825),
    ]):
        place_tree_spaced(sc, tx, tz, ["linden", "oak", "birch"][k % 3], 0.85 + 0.25 * rng.random(), rng.uniform(0, 360))

    # Cycle 6: extra Baumscheibe street tree pits along sidewalk segments (off asphalt, >=7.5m from trees)
    for tx, tz, sp in [(5473.7, -1779.1, "linden"), (5367.6, -1736.0, "birch"),
                        (5173.8, -1731.3, "linden"), (5467.0, -1836.3, "oak")]:
        ok = True
        for dx in (-1.2, 0.0, 1.2):
            for dz in (-1.2, 0.0, 1.2):
                if sc.is_asphalt(tx + dx, tz + dz):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        if any(math.hypot(tx - gx, tz - gz) < 7.5 for gx, gz in GLOBAL_TREES):
            continue
        sc.add_tree_pit_baumscheibe(tx, tz, size=1.4)
        sc.add_tree((tx, tz), species=sp, scale=0.92, yaw_deg=float((len(GLOBAL_TREES) * 53) % 360))
        GLOBAL_TREES.append((tx, tz))

    # Concrete planters & bollards near stops
    for px, pz in ((5048.0, -1664.0), (5196.0, -1754.0)):
        if not sc.is_asphalt(px, pz):
            furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=20.0, with_shrub=True)

    # ---- Cycle 6: StVO Z229 blue cycleway signs + telecom utility cabinets near Stuttgarter junction pylon cluster ----
    add_cycleway_sign(sc, 5236.0, -1735.5, yaw_deg=241.0, height=2.42)
    # Telecom cabinet: grey Telekom Muffe beside pylon2 (5227.8,-1746.0 yaw61)
    add_telecom_cabinet(sc, 5227.8, -1746.0, 61.0, l_w=1.78, d_w=0.72, h_cab=1.52, label_id="telecom_cab_stuttgarter_1")

    # ---- Cycle 6: flush cast-iron stormwater curb inlet grates along north basin/sidewalk edges ----
    inlet_grates = 0
    # First try known clear spot, then auto-probe sidewalk curb edges along R15/R13/R24/R21/R38
    grate_candidates = [(5238.5, -1738.5, 61.0)]
    sidewalk_spans = [
        ((5191.6, -1740.5), (5041.4, -1653.7)),  # R15 Hannoversche west
        ((5541.3, -1656.5), (5455.8, -1809.1)),  # R13 Stuttgarter
        ((5358.2, -1758.2), (5444.2, -1806.1)),  # R24 mid link
        ((5420.8, -1656.1), (5355.1, -1752.7)),  # R21 Hannoversche connector
        ((5349.7, -1761.1), (5323.7, -1799.1)),  # R38 west link
    ]
    for (ax_, az_), (bx_, bz_) in sidewalk_spans:
        dx_, dz_ = bx_ - ax_, bz_ - az_
        ll_ = math.hypot(dx_, dz_)
        if ll_ < 4.0:
            continue
        tx_, tz_ = dx_ / ll_, dz_ / ll_
        nx_, nz_ = -tz_, tx_
        gyaw_ = math.degrees(math.atan2(tz_, tx_))
        for frac in (0.22, 0.48, 0.74):
            px_, pz_ = ax_ + dx_ * frac, az_ + dz_ * frac
            for off_ in (0.35, -0.35, 0.70, -0.70):
                grate_candidates.append((round(px_ + nx_ * off_, 2), round(pz_ + nz_ * off_, 2), gyaw_))
    placed_grate_xz = []
    for gx, gz, gyaw in grate_candidates:
        if inlet_grates >= 3:
            break
        if any(math.hypot(gx - pg[0], gz - pg[1]) < 12.0 for pg in placed_grate_xz):
            continue
        if add_curb_inlet_grate(sc, gx, gz, gyaw, l_w=0.62, w_w=0.36):
            placed_grate_xz.append((gx, gz))
            inlet_grates += 1
    print(f"  [north_handel C6] inlet_grates={inlet_grates} at {placed_grate_xz}")

    # ---- Cycle 7: junction/commercial frontage furniture: 2nd/3rd Telekom cabinets, 3 more curb inlets,
    #      shopping-cart corrals, galvanized bike racks & two-bay waste/recycling bin stations ----
    add_telecom_cabinet(sc, 5254.0, -1741.0, 61.0, l_w=1.78, d_w=0.72, h_cab=1.52, label_id="telecom_cab_stuttgarter_2")
    add_telecom_cabinet(sc, 5478.0, -1740.0, 60.0, l_w=1.62, d_w=0.68, h_cab=1.44, label_id="telecom_cab_stuttgarter_3")
    c7_grates = 0
    for gx, gz, gyaw in [(5245.0, -1732.0, 61.0), (5176.0, -1738.0, 60.0), (5506.5, -1694.5, 0.0)]:
        if add_curb_inlet_grate(sc, gx, gz, gyaw, l_w=0.62, w_w=0.36):
            c7_grates += 1
    c7_corrals = 0
    for cc_i, (cx, cz, cyaw) in enumerate([(5250.8, -1695.2, 0.0), (5445.6, -1698.0, 0.0)]):
        c7_corrals += add_cart_corral(sc, cx, cz, cyaw, len_m=3.2, wid_m=1.25, n_carts=3,
                                      label_id=f"cart_corral_stuttgarter_{cc_i}")
    c7_racks = 0
    for br_i, (rx, rz, ryaw) in enumerate([(5221.5, -1697.5, 0.0), (5080.0, -1665.0, 30.0), (5112.0, -1698.0, 35.0)]):
        c7_racks += add_bike_rack(sc, rx, rz, ryaw, length=2.4, n_hoops=3, label_id=f"bike_rack_north_{br_i}")
    c7_bins = 0
    for bn_i, (bx_, bz_, byaw) in enumerate([(5044.5, -1672.5, 0.0), (5417.0, -1693.0, 0.0)]):
        c7_bins += add_waste_bin(sc, bx_, bz_, byaw, label_id=f"waste_bin_north_{bn_i}")
    print(f"  [north_handel C7] grates={c7_grates} corrals={c7_corrals} bike_racks={c7_racks} bins={c7_bins}")

    # ---- Cycle 5: tall commercial directional billboard pylons near Stuttgarter Strasse junction ----
    pylon_t1 = _make_billboard_tex(sc, "BbPylonGewerbe", "GEWERBE", "STUTTGARTER STR.", (18, 86, 152), (248, 248, 244), (242, 192, 28), arrow_right=True)
    pylon_t2 = _make_billboard_tex(sc, "BbPylonHandel", "HANDEL", "HANNOVERSCHE STR.", (24, 52, 92), (248, 248, 244), (232, 78, 34), arrow_right=False)
    # Verified endpoints clear of GM_ASPHALT & props (0/45 asphalt corner hits, 11.8m/38.4m from sidewalks)
    add_directional_pylon(sc, 5338.0, -1760.0, 35.0, pylon_t1, width=5.6, board_h=1.72, height=7.0)
    add_directional_pylon(sc, 5230.0, -1742.0, 61.0, pylon_t2, width=5.2, board_h=1.62, height=6.7)

    # ---- Cycle 9: north-frontage green buffer — gentle drainage swale ribbon, urban scrub clumps
    #      (reusing existing FurnDE_PlanterShrub MASK texture, 0 new textures) and 8 site-verified native trees ----
    swale_line = [(5258.0, -1718.0), (5272.0, -1732.0), (5292.0, -1742.0), (5312.0, -1750.0)]
    c9_swale_quads = 0
    swale_hw = 1.45
    for si_s in range(len(swale_line) - 1):
        ax_, az_ = swale_line[si_s]
        bx_, bz_ = swale_line[si_s + 1]
        L_s = math.hypot(bx_ - ax_, bz_ - az_)
        if L_s < 0.2:
            continue
        ux_, uz_ = (bx_ - ax_) / L_s, (bz_ - az_) / L_s
        nx_, nz_ = -uz_, ux_
        n_sub = max(2, int(math.ceil(L_s / 3.0)))
        prev_row = None
        for k in range(n_sub + 1):
            t = k / float(n_sub)
            mx_ = ax_ + (bx_ - ax_) * t
            mz_ = az_ + (bz_ - az_) * t
            meander = math.sin(si_s * 1.4 + t * math.pi * 1.4) * 0.55
            mx_ += nx_ * meander
            mz_ += nz_ * meander
            row = []
            for lat_f in (-1.0, -0.42, 0.0, 0.42, 1.0):
                lat = lat_f * swale_hw
                px_, pz_ = mx_ + nx_ * lat, mz_ + nz_ * lat
                gy_ = float(sc.ground_y(px_, pz_))
                row.append((px_, gy_, pz_, abs(lat_f)))
            if prev_row is not None:
                for q_i in range(4):
                    a0 = prev_row[q_i]
                    b0 = prev_row[q_i + 1]
                    a1 = row[q_i]
                    b1 = row[q_i + 1]
                    lats = (a0[3] + b0[3] + a1[3] + b1[3]) * 0.25
                    is_bed = lats < 0.30
                    mat_s = "IndSwaleBed087" if is_bed else "IndSwaleGrass087"
                    lift = 0.016 if is_bed else 0.013
                    # center the ribbon slightly lower across the inner bed
                    bed_dip = -0.16 * (1.0 - min(1.0, lats / 0.45)) if is_bed else -0.05 * max(0.0, 0.72 - lats)
                    pa = sc.to_local(a0[0], a0[1] + lift + bed_dip, a0[2])
                    pb = sc.to_local(b0[0], b0[1] + lift + bed_dip, b0[2])
                    pc = sc.to_local(b1[0], b1[1] + lift + bed_dip, b1[2])
                    pd = sc.to_local(a1[0], a1[1] + lift + bed_dip, a1[2])
                    lq = [pa, pb, pc, pd]
                    e1 = [lq[1][i] - lq[0][i] for i in range(3)]
                    e2 = [lq[3][i] - lq[0][i] for i in range(3)]
                    if e1[2] * e2[0] - e1[0] * e2[2] < 0.0:
                        lq = [lq[0], lq[3], lq[2], lq[1]]
                    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in lq], mat_s,
                                     uvs=[(0.0, 0.0), (0.35, 0.0), (0.35, 0.9), (0.0, 0.9)], smooth=True)
                    c9_swale_quads += 1
            prev_row = row
    # scrub/shrub clumps flanking the swale (reuse FurnDE_PlanterShrub MASK leaf card)
    c9_scrubs = []
    arc_pts = swale_line
    rng_s9 = random.Random(8909)
    for si_s in range(len(arc_pts) - 1):
        ax_, az_ = arc_pts[si_s]
        bx_, bz_ = arc_pts[si_s + 1]
        L_s = math.hypot(bx_ - ax_, bz_ - az_)
        ux_, uz_ = (bx_ - ax_) / L_s, (bz_ - az_) / L_s
        nx_, nz_ = -uz_, ux_
        n_s = max(1, int(round(L_s / 7.0)))
        for k in range(n_s):
            t = (k + 0.5) / float(n_s)
            cx_s = ax_ + ux_ * L_s * t
            cz_s = az_ + uz_ * L_s * t
            for side_s in (1, -1):
                sx_ = cx_s + nx_ * side_s * 1.85
                sz_ = cz_s + nz_ * side_s * 1.85
                ok_s = True
                for ddx in (-0.65, 0.0, 0.65):
                    for ddz in (-0.65, 0.0, 0.65):
                        if sc.is_asphalt(sx_ + ddx, sz_ + ddz):
                            ok_s = False
                            break
                    if not ok_s:
                        break
                if not ok_s:
                    continue
                gy_s = float(sc.ground_y(sx_, sz_))
                hv_s = rng_s9.uniform(0.62, 0.92)
                hw_s = hv_s * rng_s9.uniform(0.48, 0.62)
                for c_i in range(2):
                    ang_c = rng_s9.uniform(0.0, math.pi) + c_i * math.pi * 0.5
                    ox_s = rng_s9.uniform(-0.14, 0.14)
                    oz_s = rng_s9.uniform(-0.14, 0.14)
                    c_loc = sc.to_local(sx_ + ox_s, gy_s + hv_s * 0.86, sz_ + oz_s)
                    sc.add_foliage_card(c_loc, (math.cos(ang_c), 0.05, math.sin(ang_c)),
                                        (-math.sin(ang_c) * 0.06, 1.0, math.cos(ang_c) * 0.06),
                                        hw_s, hv_s, mat_name="FurnDE_PlanterShrub")
                c9_scrubs.append((round(sx_, 2), round(sz_, 2)))
    # 8 site-verified native trees in the open green buffer / east meadow edge (all >= 18 m from existing trees)
    c9_trees = 0
    for k, (tx, tz) in enumerate([
        (5276.0, -1716.0), (5300.0, -1712.0), (5340.0, -1700.0), (5356.0, -1720.0),
        (5440.0, -1665.0), (5452.0, -1684.0), (5465.0, -1662.0), (5488.0, -1668.0),
    ]):
        if place_tree_spaced(sc, tx, tz, ["linden", "birch", "oak", "linden"][k % 4], 0.92 + 0.22 * rng_s9.random(), rng_s9.uniform(0, 360)):
            c9_trees += 1
    print(f"  [north_handel C9 green buffer] swale_quads={c9_swale_quads}, scrubs={len(c9_scrubs)}, trees={c9_trees}")

    # ---- Cycle 10: 3 concrete bollards along the North Handel drainage swale edge (road-facing bank) ----
    # Positioned at lat +2.1 m outside the swale ribbon (hw 1.45 m), >2 m from scrub clumps, 0 asphalt hits.
    c10_bollards = 0
    for bx_, bz_ in ((5265.47, -1721.73), (5280.93, -1734.13), (5300.58, -1743.75)):
        if sc.is_asphalt(bx_, bz_) or any(_pt_in_coll(c, bx_, bz_, 0.35) for c in sc.collision_boxes):
            continue
        gy_ = float(sc.ground_y(bx_, bz_))
        # solid concrete bollard (buried -0.22 m, 0.90 m above grade) + dark reflective collar band
        _emit_vert_cyl(sc, bx_, bz_, gy_ - 0.22, gy_ + 0.90, 0.135, "concrete_conc", segs=8, uv_v=1.1, cap=True)
        _emit_vert_cyl(sc, bx_, bz_, gy_ + 0.58, gy_ + 0.74, 0.142, "IndDockDark087", segs=8, uv_v=0.4, cap=False)
        c10_bollards += 1
    print(f"  [north_handel C10 bollards] placed={c10_bollards}")

    return build_and_spec(sc, eid, title, bbox)


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    for i, b in enumerate(gt["buildings"]):
        b["_orig_idx"] = i
    print(f"[KS-087] loaded {len(gt['buildings'])} matched buildings | DRY_RUN={DRY_RUN}")

    specs = []
    specs.append(build_west_rural(None))
    specs.append(build_block_west_nord(gt))
    specs.append(build_block_west_sued(gt))
    specs.append(build_block_center(gt))
    specs.append(build_block_joka(gt))
    specs.append(build_block_north(gt))

    if DRY_RUN:
        tot_tris = sum(sp["report"]["tris"] for sp in specs)
        tot_trees = sum(len(sp["report"].get("tree_instances") or []) for sp in specs)
        print(f"[KS-087][DRY] TOTAL tris={tot_tris} trees={tot_trees} (spacing-checked >=7.5m)")
        return
    out = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=[])
    print(f"[KS-087] registered: {out}")


if __name__ == "__main__":
    main()
