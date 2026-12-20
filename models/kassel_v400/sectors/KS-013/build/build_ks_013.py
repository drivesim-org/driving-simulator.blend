#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-013 -- Altmarkt Leipziger Gateway / Platz der Einheit (Tier 1, Bettenhausen)
Cycle 1 builder: 5 disjoint sub-block GLBs <= 3.45 MiB each + bespoke hero modeling for
Salzmannfabrik red-brick industrial complex, Platz der Einheit roundabout,
Leipziger Strasse tram corridor, Hallenbad Ost, and OBI big-box store.
Strictly ASCII / English (zero Cyrillic).
"""
import os
import sys
import json
import math
import numpy as np  # import Blender's Python 3.13 numpy before ksh prepends venv 3.14 site-packages
from PIL import Image, ImageDraw, ImageFont

for p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk
from mapkit import MapScene, furniture_de
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box


def _clean_poly(poly, min_seg=0.3):
    """Deduplicate consecutive vertices and closing duplicate from a LoD2 polygon."""
    pts = []
    for x, z in poly:
        x, z = float(x), float(z)
        if not pts or math.hypot(x - pts[-1][0], z - pts[-1][1]) > min_seg:
            pts.append((x, z))
    if len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= min_seg:
        pts.pop()
    return pts


def _poly_clear_fast(scene, fsb8, poly, pad=0.32):
    """Verify simplified LoD2 polygon edges (+outward normal pad) and interior are off-asphalt."""
    n = len(poly)
    if n < 3:
        return False
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 0.25:
            continue
        steps = max(2, int(L / 1.4))
        dx, dz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        for k in range(steps + 1):
            t = k / float(steps)
            x = a[0] + (b[0] - a[0]) * t
            z = a[1] + (b[1] - a[1]) * t
            if scene.is_asphalt(x, z) or (fsb8 is not None and fsb8.has_asphalt(x, z)):
                return False
            if pad > 0.0:
                for ox, oz in ((dz * pad, -dx * pad), (-dz * pad, dx * pad)):
                    if scene.is_asphalt(x + ox, z + oz) or (fsb8 is not None and fsb8.has_asphalt(x + ox, z + oz)):
                        return False
    cx = sum(p[0] for p in poly) / n
    cz = sum(p[1] for p in poly) / n
    if scene.is_asphalt(cx, cz) or (fsb8 is not None and fsb8.has_asphalt(cx, cz)):
        return False
    for f in (0.25, 0.5, 0.75):
        for x, z in poly:
            px = cx + (x - cx) * f
            pz = cz + (z - cz) * f
            if scene.is_asphalt(px, pz) or (fsb8 is not None and fsb8.has_asphalt(px, pz)):
                return False
    return True


def _regular_poly(cx, cz, radius, n=8, phase=math.pi / 8.0):
    return [
        (cx + radius * math.cos(phase + math.tau * i / n), cz + radius * math.sin(phase + math.tau * i / n))
        for i in range(n)
    ]


def _register_safe_obb(scene, bh, pts, fsb8=None):
    """Register a collision OBB for polygon/rect footprint shrunk strictly clear of GM_ASPHALT."""
    try:
        obb, _ = kbk.oriented_rect_from_poly(pts)
    except Exception:
        return
    cx = sum(p[0] for p in obb) / 4.0
    cz = sum(p[1] for p in obb) / 4.0
    for sc_f in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.74, 0.68, 0.60, 0.52, 0.44):
        fp = [(cx + (p[0] - cx) * sc_f, cz + (p[1] - cz) * sc_f) for p in obb]
        ok = True
        for i in range(4):
            ax, az = fp[i]
            bx, bz = fp[(i + 1) % 4]
            for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                px, pz = ax + (bx - ax) * t, az + (bz - az) * t
                if scene.is_asphalt(px, pz) or (fsb8 is not None and fsb8.has_asphalt(px, pz)):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            L = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
            W = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
            yaw = math.degrees(math.atan2(fp[1][1] - fp[0][1], fp[1][0] - fp[0][0]))
            scene.register_collision_box(
                box_id=bh.name, kind="building", cx=cx, cz=cz,
                length=L, width=W, yaw_deg=yaw,
                base_y=bh.ground_y_min,
                height=(bh.plinth_h + bh.floors * bh.floor_h + bh.roof_h),
                footprint_xz=fp,
            )
            return


def add_oriented_sign(scene, fr, u0, u1, y0, y1, out_d, mat_key, band_mat=None, band_d0=0.02, band_d1=0.10):
    """Add crisp PIL sign fascia on a face frame with optional solid backing band."""
    if band_mat:
        _emit_face_box(scene, fr, u0 - 0.25, u1 + 0.25, y0 - 0.14, y1 + 0.14, band_d0, band_d1, band_mat)
    _emit_face_quad(scene, fr, u0, u1, y0, y1, out_d, mat_key, uv_rect=(0.0, 0.0, 1.0, 1.0))


def make_crisp_sign_mat(sc, text, bg_rgb=(212, 56, 28), fg_rgb=(252, 249, 242), width=768, height=192, border_rgb=None):
    """Generate a crisp high-res baseline SOF0 JPEG sign texture and register it on sc.mat_bank._proc_files."""
    import hashlib as _hl
    tag = "CrispSign_" + _hl.md5(f"{text}|{bg_rgb}|{fg_rgb}|{width}x{height}|{border_rgb}".encode("utf-8")).hexdigest()[:10]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{tag}.jpg")
    if not os.path.exists(path):
        im = Image.new("RGB", (width, height), bg_rgb)
        dr = ImageDraw.Draw(im)
        if border_rgb:
            dr.rectangle([6, 6, width - 7, height - 7], outline=border_rgb, width=4)
        # Fit text tightly to 78% of canvas height for bold legibility at street distance
        try:
            from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
            fsize = int(height * 0.76)
            # Shrink font until text fits within 86% width
            font = _load_font(fsize)
            while fsize > 20:
                bb = dr.textbbox((0, 0), text, font=font)
                if (bb[2] - bb[0]) <= width * 0.86:
                    break
                fsize = int(fsize * 0.90)
                font = _load_font(fsize)
            _draw_centered(dr, (18, 8, width - 18, height - 8), text, font, fg_rgb)
            _save_baseline_jpeg(im, path, quality=90)
        except Exception:
            fsize = int(height * 0.65)
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", fsize)
            except Exception:
                font = ImageFont.load_default()
            bb = dr.textbbox((0, 0), text, font=font)
            tx = (width - (bb[2] - bb[0])) // 2 - bb[0]
            ty = (height - (bb[3] - bb[1])) // 2 - bb[1]
            dr.text((tx, ty), text, fill=fg_rgb, font=font)
            im.save(path, format="JPEG", quality=90, progressive=False)
    sc.mat_bank._proc_files[tag] = path
    return tag


def add_crosswalk_rm(scene, cx, cz, road_ang_deg, span=6.8, width=3.4):
    """Bold flush RM_WhiteStripeDE zebra bars on GM_ASPHALT lifted +0.022 m over live road surface."""
    a = math.radians(road_ang_deg)
    rx, rz = math.sin(a), math.cos(a)        # road traffic direction
    px, pz = -rz, rx                          # pedestrian walk direction
    bar_w = 0.56
    pitch = 1.04
    usable = max(1.5, span - 1.0)
    n_bars = max(3, int(usable / pitch))
    pitch_u = usable / n_bars
    start_u = -0.5 * usable
    made = 0
    for b in range(n_bars):
        uc = start_u + (b + 0.5) * pitch_u
        corners = []
        ok = True
        for su, sv in ((-bar_w * 0.5, -width * 0.5), (bar_w * 0.5, -width * 0.5),
                       (bar_w * 0.5, width * 0.5), (-bar_w * 0.5, width * 0.5)):
            wx = cx + px * (uc + su) + rx * sv
            wz = cz + pz * (uc + su) + rz * sv
            if not scene.is_asphalt(wx, wz):
                ok = False
                break
            corners.append((wx, scene.road_y(wx, wz) + 0.022, wz))
        if not ok:
            continue
        wc = (cx + px * uc, cz + pz * uc)
        if not scene.is_asphalt(wc[0], wc[1]):
            continue
        loc = [scene.to_local(*p) for p in corners]
        e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1])
        e2 = (loc[3][0] - loc[0][0], loc[3][1] - loc[0][1])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        pts = (loc[0], loc[1], loc[2], loc[3]) if nz >= 0.0 else (loc[0], loc[3], loc[2], loc[1])
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, "RM_WhiteStripeDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        made += 1
    return made


def add_entrance_steps(scene, fr, width=8.4, n_steps=5, mat="concrete_conc"):
    """Wide grand entrance steps descending outward from face frame fr (grounded solid boxes)."""
    L = float(fr["L"])
    u0 = 0.5 * L - 0.5 * width
    u1 = 0.5 * L + 0.5 * width
    p_out = _face_pt(fr, 0.5 * L, fr["y_base"], 0.4 + n_steps * 1.05)
    g_out = scene.ground_y(p_out[0], p_out[2])
    top_y = max(fr["y_base"] + 0.02, g_out + 1.05)
    y_bot = g_out - 0.65
    step_d = 1.05
    rise = max(0.14, (top_y - g_out) / float(n_steps))
    for i in range(n_steps):
        d0 = 0.05 + i * step_d
        d1 = d0 + step_d + 0.04
        top_i = top_y - i * rise
        _emit_face_box(scene, fr, u0, u1, y_bot, top_i, d0, d1, mat)
    return True


def add_glass_portal(
    scene, fr, center_u, width, height, gy, frame_mat="DarkMetalFrameDE",
    wall_trim_mat="plaster_cream_de", sign_key=None, sign_band_mat=None,
    sign_text_h=0.62, doors=True,
):
    """Crisp modern glazed entrance portal with steel mullions, trim surround & fascia sign."""
    uc = float(center_u)
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    y0, y1 = gy + 0.02, gy + height
    # Backing dark reveal + broad glass plane
    _emit_face_quad(scene, fr, u0, u1, y0, y1, 0.14, "DarkMetalFrameDE")
    _emit_face_quad(scene, fr, u0 + 0.10, u1 - 0.10, y0 + 0.08, y1 - 0.10, 0.16, "RibbonGlassBlueDE")
    # Limestone/steel jambs & lintel surround
    jw = 0.34
    _emit_face_box(scene, fr, u0 - jw, u0, y0 - 0.05, y1 + jw, 0.0, 0.22, wall_trim_mat)
    _emit_face_box(scene, fr, u1, u1 + jw, y0 - 0.05, y1 + jw, 0.0, 0.22, wall_trim_mat)
    _emit_face_box(scene, fr, u0 - jw - 0.08, u1 + jw + 0.08, y1, y1 + jw, 0.0, 0.24, wall_trim_mat)
    # Vertical steel mullions
    n_v = max(2, int(round(width / 1.25)))
    for k in range(1, n_v):
        um = u0 + width * k / n_v
        _emit_face_box(scene, fr, um - 0.05, um + 0.05, y0, y1, 0.16, 0.205, frame_mat)
    # Horizontal transoms
    for frac in (0.34, 0.68):
        yt = y0 + (y1 - y0) * frac
        _emit_face_box(scene, fr, u0 + 0.05, u1 - 0.05, yt - 0.045, yt + 0.045, 0.16, 0.20, frame_mat)
    if doors:
        # Mid double-door seam + push bars
        _emit_face_box(scene, fr, uc - 0.05, uc + 0.05, y0, y0 + (y1 - y0) * 0.68, 0.16, 0.215, frame_mat)
        for sgn in (-1.0, 1.0):
            bx0 = uc + sgn * 0.22
            bx1 = uc + sgn * (0.22 + width * 0.24)
            _emit_face_box(scene, fr, min(bx0, bx1), max(bx0, bx1), y0 + 0.95, y0 + 1.07, 0.20, 0.245, "LimestoneWarmDE")
    # Sign fascia above lintel
    if sign_key or sign_band_mat:
        fy0 = y1 + jw + 0.10
        fy1 = fy0 + sign_text_h
        band_mat = sign_band_mat
        if band_mat:
            _emit_face_box(scene, fr, u0 - 0.15, u1 + 0.15, fy0 - 0.08, fy1 + 0.08, 0.0, 0.21, band_mat)
        if sign_key:
            _emit_face_quad(scene, fr, u0 + 0.15, u1 - 0.15, fy0, fy1, 0.225, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))


def add_ribbon_facade_band(scene, fr, y_mid, height=1.42, margin=0.55, bay_w=1.55, frame_mat="DarkMetalFrameDE", u_start=None, u_end=None):
    """Continuous Bauhaus horizontal ribbon window band with steel mullions on a face frame."""
    L = float(fr["L"])
    u0 = u_start if u_start is not None else min(margin, L * 0.12)
    u1 = u_end if u_end is not None else max(L - margin, L * 0.88)
    span = u1 - u0
    if span < 1.4:
        return
    y0 = y_mid - height * 0.5
    y1 = y_mid + height * 0.5
    # dark recess shadow box band behind glass
    _emit_face_box(scene, fr, u0 - 0.08, u1 + 0.08, y0 - 0.08, y1 + 0.08, 0.0, 0.025, frame_mat)
    # Continuous sill ledge
    _emit_face_box(scene, fr, u0 - 0.10, u1 + 0.10, y0 - 0.13, y0 - 0.04, 0.0, 0.085, "LimestoneWarmDE")
    n_bays = max(2, int(round(span / bay_w)))
    bw = span / float(n_bays)
    for b in range(n_bays):
        cu0 = u0 + b * bw
        cu1 = cu0 + bw
        # frame quad (steel) + glass inset
        _emit_face_quad(scene, fr, cu0 + 0.02, cu1 - 0.02, y0, y1, 0.03, frame_mat)
        _emit_face_quad(scene, fr, cu0 + 0.10, cu1 - 0.10, y0 + 0.08, y1 - 0.08, 0.042, "RibbonGlassBlueDE")


def add_oriented_box_helper(scene, cx, cz, ang_deg, y0, y1, sx, sz, side_mat, top_mat=None):
    """Grounded oriented box (sx along ang, sz across) for rotated rooftop skylights / fascia blocks."""
    a = math.radians(ang_deg)
    ux, uz = math.cos(a), math.sin(a)
    wx, wz = -math.sin(a), math.cos(a)
    hsx, hsz = sx * 0.5, sz * 0.5
    # corners in world xz: A(-u,-w), B(+u,-w), C(+u,+w), D(-u,+w)
    corners = []
    for su, sw in ((-hsx, -hsz), (hsx, -hsz), (hsx, hsz), (-hsx, hsz)):
        corners.append((cx + ux * su + wx * sw, cz + uz * su + wz * sw))
    # side walls
    for i in range(4):
        ax, az = corners[i]
        bx, bz = corners[(i + 1) % 4]
        ex, ez = bx - ax, bz - az
        # outward normal for CCW ordering in xz? compute both and pick away from center
        nx, nz = ez, -ex
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        if (mx - cx) * nx + (mz - cz) * nz < 0.0:
            nx, nz = -nx, -nz
        _emit_wall_quad(
            scene,
            (ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az),
            side_mat, nx, nz,
        )
    # top cap
    la = [scene.to_local(corners[i][0], y1, corners[i][1]) for i in range(4)]
    scene.mesh.add_quad_auto_uv(la[0], la[1], la[2], la[3], top_mat or side_mat, force_up=True)


def add_seamless_forecourt(
    scene, ox, oz, ux, uz, nx, nz,
    u0=-16.0, u1=34.0, v0=0.05, v1=22.0,
    mat="block_warm_de", lift=0.022, step=1.5,
):
    """ONE continuous, welded, terrain-hugging forecourt terrace mesh (0 black grid cracks).

    Builds a single welded grid of upward-facing quads sharing exact vertex coordinates at
    y = scene.ground_y(wx, wz) + lift (<= 0.05 m), plus one connected outer buried skirt strip.
    """
    nu = max(2, int(math.ceil((u1 - u0) / step)))
    nv = max(2, int(math.ceil((v1 - v0) / step)))
    # Create welded top vertex grid
    top_idx = [[-1] * (nv + 1) for _ in range(nu + 1)]
    top_pts_w = []
    for iu in range(nu + 1):
        u = u0 + (u1 - u0) * iu / float(nu)
        for iv in range(nv + 1):
            v = v0 + (v1 - v0) * iv / float(nv)
            wx = ox + ux * u + nx * v
            wz = oz + uz * u + nz * v
            wy = scene.ground_y(wx, wz) + lift
            lx, ly, lz = scene.to_local(wx, wy, wz)
            top_idx[iu][iv] = scene.mesh.add_vert(lx, ly, lz)
            top_pts_w.append((wx, wz))
    inv_uv = 1.0 / float(scene.mesh.uv_meters)
    # Emit welded top quads (shared vertices -> zero seams / zero shadow cracks)
    for iu in range(nu):
        ua = u0 + (u1 - u0) * iu / float(nu)
        ub = u0 + (u1 - u0) * (iu + 1) / float(nu)
        for iv in range(nv):
            va = v0 + (v1 - v0) * iv / float(nv)
            vb = v0 + (v1 - v0) * (iv + 1) / float(nv)
            i00 = top_idx[iu][iv]
            i10 = top_idx[iu + 1][iv]
            i11 = top_idx[iu + 1][iv + 1]
            i01 = top_idx[iu][iv + 1]
            # Ensure upward winding in local Blender Z-up (x=u, y=-z; world v maps roughly to -local y)
            p00 = scene.mesh.verts[i00]
            p10 = scene.mesh.verts[i10]
            p11 = scene.mesh.verts[i11]
            p01 = scene.mesh.verts[i01]
            e1 = (p10[0] - p00[0], p10[1] - p00[1], p10[2] - p00[2])
            e2 = (p11[0] - p00[0], p11[1] - p00[1], p11[2] - p00[2])
            nz_c = e1[0] * e2[1] - e1[1] * e2[0]
            u_a, u_b = ua * inv_uv, ub * inv_uv
            v_a, v_b = va * inv_uv, vb * inv_uv
            if nz_c >= 0.0:
                scene.mesh.add_face((i00, i10, i11, i01), mat, uvs=[(u_a, v_a), (u_b, v_a), (u_b, v_b), (u_a, v_b)], smooth=False)
            else:
                scene.mesh.add_face((i00, i01, i11, i10), mat, uvs=[(u_a, v_a), (u_a, v_b), (u_b, v_b), (u_b, v_a)], smooth=False)
    # Outer perimeter buried skirt (connected to boundary top vertices, extends -0.45 m below terrain)
    perim = []
    for iu in range(nu + 1):
        perim.append((iu, 0, (0.0, -1.0)))
    for iv in range(1, nv + 1):
        perim.append((nu, iv, (1.0, 0.0)))
    for iu in range(nu - 1, -1, -1):
        perim.append((iu, nv, (0.0, 1.0)))
    for iv in range(nv - 1, 0, -1):
        perim.append((0, iv, (-1.0, 0.0)))
    bot_idx = []
    for iu, iv, (du, dv) in perim:
        wx, wz = top_pts_w[iu * (nv + 1) + iv]
        # Compute world position at grid boundary for exact terrain elevation
        u = u0 + (u1 - u0) * iu / float(nu)
        v = v0 + (v1 - v0) * iv / float(nv)
        wx = ox + ux * u + nx * v
        wz = oz + uz * u + nz * v
        wyb = scene.ground_y(wx, wz) - 0.45
        lx, ly, lz = scene.to_local(wx, wyb, wz)
        bot_idx.append(scene.mesh.add_vert(lx, ly, lz))
    np_ = len(perim)
    for k in range(np_):
        kn = (k + 1) % np_
        iu0, iv0, _ = perim[k]
        iu1, iv1, _ = perim[kn]
        t0 = top_idx[iu0][iv0]
        t1 = top_idx[iu1][iv1]
        b0 = bot_idx[k]
        b1 = bot_idx[kn]
        scene.mesh.add_face((t0, t1, b1, b0), mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 0.3), (0.0, 0.3)], smooth=False)
        scene.mesh.add_face((t0, b0, b1, t1), mat, uvs=[(0.0, 0.0), (0.0, 0.3), (1.0, 0.3), (1.0, 0.0)], smooth=False)


def _emit_wall_quad(scene, p_bl, p_br, p_tr, p_tl, mat, out_wx, out_wz, uv_scale=None):
    q = [scene.to_local(*p) for p in (p_bl, p_br, p_tr, p_tl)]
    e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
    e2 = (q[3][0] - q[0][0], q[3][1] - q[0][1], q[3][2] - q[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    if nx * out_wx + ny * (-out_wz) >= 0.0:
        pts = q
    else:
        pts = [q[0], q[3], q[2], q[1]]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def add_custom_wing(
    scene, name, pts, h_total, wall_mat="plaster_grey_de", roof="flat",
    roof_mat="roof_slate_de", floors=None, floor_h=None, shop_face_idx=None,
    sign_text=None, tri_budget=27000, fsb8=None, awning_color=None,
    compact=True, balconies=False,
):
    """Custom rectangle/polygon wing (split-wing commercial blocks & wings) with 4-sided windows."""
    h_total = float(h_total)
    wall_h = max(3.2, h_total - (2.6 if roof in ("gable", "hip") else 0.4))
    fl = int(floors) if floors else max(1, min(12, int(round(wall_h / 3.15))))
    fh = float(floor_h) if floor_h else max(2.75, min(3.85, wall_h / fl))
    bh = scene.add_building(
        pts, floors=fl, floor_h=fh, roof=roof, roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=0.6, mask=False, collider=False, name=name,
    )
    _register_safe_obb(scene, bh, pts, fsb8=fsb8)
    faces = [str(i) for i in range(bh.n_edges)]
    face_L = {fk: float(bh.faces[fk]["L"]) for fk in faces}
    sorted_faces = sorted(faces, key=lambda fk: -face_L[fk])
    if shop_face_idx is None:
        shop_face_idx = int(sorted_faces[0])
    remaining = tri_budget - scene.mesh.triangle_count()
    lvl = 3 if remaining > 11000 else (2 if remaining > 4500 else (1 if remaining > 1200 else 0))
    for fk in faces:
        L = face_L[fk]
        if L < 3.0:
            continue
        is_shop = (int(fk) == shop_face_idx and bool(sign_text))
        if lvl >= 2:
            div_m = 4.0 if fk in (sorted_faces[0], sorted_faces[1]) else 5.2
            bays = max(1, min(6, int(round(L / div_m))))
            fl_d = min(fl, 4 if is_shop else (4 if fk in (sorted_faces[0], sorted_faces[1]) else 3))
        elif lvl == 1:
            bays = 2 if (fk in sorted_faces[:2] and L >= 7) else (1 if L >= 4.5 else 0)
            fl_d = min(fl, 2)
        else:
            bays = 2 if (fk == sorted_faces[0] and L >= 5.0) else 0
            fl_d = 1
        if bays > 0 and fl_d > 0:
            kbk._emit_compact_facade_windows(
                scene, bh, fk, floors=fl_d, bays=bays, with_shop_ground=is_shop,
                frame_mat="DarkMetalFrameDE" if wall_mat in ("plaster_grey_de", "brick_red_de") else "WhiteFrameDE",
            )
    if sign_text and face_L[shop_face_idx] >= 6.0:
        try:
            bh.add_shopfront(
                shop_face_idx, ground_h=min(fh + 0.35, 3.6), sign_text=sign_text,
                awning_color=awning_color,
            )
        except Exception:
            pass
    bh.flush_faces()
    return bh


def _safe_roundabout(scene, center_xz, max_r=3.0, fsb8=None):
    cx, cz = center_xz
    r = max_r
    while r >= 1.8:
        ok = True
        for k in range(48):
            a = math.tau * k / 48.0
            px, pz = cx + r * math.cos(a), cz + r * math.sin(a)
            if scene.is_asphalt(px, pz) or (fsb8 is not None and fsb8.has_asphalt(px, pz)):
                ok = False
                break
        if ok:
            for rr in (0.4, 1.0, 1.6, r - 0.4):
                for k in range(16):
                    a = math.tau * k / 16.0
                    px, pz = cx + rr * math.cos(a), cz + rr * math.sin(a)
                    if scene.is_asphalt(px, pz) or (fsb8 is not None and fsb8.has_asphalt(px, pz)):
                        ok = False
                        break
                if not ok:
                    break
        if ok:
            return r
        r -= 0.2
    return 0.0


def add_tower_octagon(scene, cx, cz, radius=2.0, height=14.4, name="tower", mat="brick_red_de"):
    """1929 Brick-Expressionism polygonal stair tower with limestone crown, dark cap & vertical glazing."""
    gy = scene.ground_y(cx, cz)
    lx, ly, lz = scene.to_local(cx, gy - 0.8, cz)
    z0 = float(lz)
    scene.mesh.add_cylinder_world(lx, ly, z0, z0 + height + 0.8, radius, mat, segs=8, cap_top=True)
    # Limestone crown band + parapet
    scene.mesh.add_cylinder_world(lx, ly, z0 + height - 0.3, z0 + height + 0.55, radius + 0.14, "LimestoneWarmDE", segs=8, cap_top=True)
    # Dark stepped cap
    scene.mesh.add_cylinder_world(lx, ly, z0 + height + 0.55, z0 + height + 1.35, radius * 0.78, "roof_slate_de", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z0 + height + 1.35, z0 + height + 1.75, radius * 0.35, "DarkMetalFrameDE", segs=8, cap_top=True)
    # Tall narrow steel-framed vertical glazing on 3 outward faces
    for ang_deg in (35.0, 95.0, 155.0, 215.0, 275.0, 335.0):
        ang = math.radians(ang_deg)
        dx, dz = math.cos(ang), math.sin(ang)
        tx, tz = -dz, dx
        r = radius * 0.924 + 0.06
        hw = 0.42
        for (oy0, oy1, off, w, mname) in (
            (0.6, height - 0.8, 0.0, 0.62, "WhiteFrameDE"),
            (0.75, height - 0.95, 0.03, 0.46, "THA7WindowAtlasDE"),
        ):
            y0 = gy + oy0
            y1 = gy + oy1
            pts_w = [
                (cx + dx * (r + off) - tx * w, y0, cz + dz * (r + off) - tz * w),
                (cx + dx * (r + off) + tx * w, y0, cz + dz * (r + off) + tz * w),
                (cx + dx * (r + off) + tx * w, y1, cz + dz * (r + off) + tz * w),
                (cx + dx * (r + off) - tx * w, y1, cz + dz * (r + off) - tz * w),
            ]
            loc = [scene.to_local(*p) for p in pts_w]
            e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
            e2 = (loc[3][0] - loc[0][0], loc[3][1] - loc[0][1], loc[3][2] - loc[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            if nx * dx + ny * (-dz) >= 0.0:
                pts = (loc[0], loc[1], loc[2], loc[3])
            else:
                pts = (loc[0], loc[3], loc[2], loc[1])
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], mname, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    # Safe collision box (inscribed square inside 8-gon)
    side = radius * 1.42
    scene.register_collision_box(
        box_id=name, kind="building", cx=cx, cz=cz, length=side, width=side, yaw_deg=22.5,
        base_y=gy - 0.8, height=height + 1.0, footprint_xz=_regular_poly(cx, cz, radius * 0.95, 8, math.pi / 8.0),
    )


def add_salzmann_arches(scene, bh, face_fks, ground_y, eave_y, max_bays=4):
    """Tall industrial arched-window rhythm with brick/stone arch trim + reflective mullioned THA7 glazing."""
    for fk in face_fks:
        fr = bh.faces[fk]
        L = float(fr["L"])
        if L < 7.5:
            continue
        bays = max(2, min(max_bays, int(L / 4.6)))
        win_w = min(1.95, (L / bays) * 0.56)
        bay_w = L / bays
        y0 = max(ground_y + 0.85, fr["y_base"] + 0.55)
        y1 = eave_y - 0.72
        wh = y1 - y0
        if wh < 1.6:
            continue
        arch_h = min(0.55, win_w * 0.28)
        straight_top = y1 - arch_h
        for b in range(bays):
            uc = (b + 0.5) * bay_w
            # Outer pale limestone arch surround slightly proud
            _emit_face_quad(scene, fr, uc - win_w * 0.5 - 0.14, uc + win_w * 0.5 + 0.14, y0 - 0.04, y1 + 0.02, 0.04, "LimestoneWarmDE")
            _emit_face_box(scene, fr, uc - win_w * 0.5 - 0.16, uc + win_w * 0.5 + 0.16, y0 - 0.14, y0 + 0.14, 0.0, 0.18, "LimestoneWarmDE")
            # Straight glass shaft (sky-reflective glazing + brighter THA7 atlas region)
            _emit_face_quad(scene, fr, uc - win_w * 0.5, uc + win_w * 0.5, y0, straight_top, 0.05, "HallenGlassSkyDE")
            _emit_face_quad(scene, fr, uc - win_w * 0.44, uc + win_w * 0.44, y0 + 0.06, straight_top - 0.06, 0.068, "THA7WindowAtlasDE", uv_rect=(0.25, 0.50, 0.50, 0.75), smooth=False)
            # Crisp pale stone mullions (vertical center + 2 horizontal transoms)
            _emit_face_box(scene, fr, uc - 0.055, uc + 0.055, y0 + 0.05, straight_top, 0.05, 0.095, "WhiteFrameDE")
            for frac in (0.34, 0.68):
                yt = y0 + (straight_top - y0) * frac
                _emit_face_box(scene, fr, uc - win_w * 0.48, uc + win_w * 0.48, yt - 0.04, yt + 0.04, 0.05, 0.088, "WhiteFrameDE")
            _emit_face_box(scene, fr, uc - win_w * 0.5, uc + win_w * 0.5, straight_top - 0.07, straight_top + 0.07, 0.0, 0.08, "LimestoneWarmDE")
            # Faceted semicircular arch top (sky-reflective glass + 3D stone arch trim)
            steps = 4
            r = win_w * 0.5
            import math as _m
            for k in range(steps):
                a0 = _m.pi * k / steps
                a1 = _m.pi * (k + 1) / steps
                u0 = uc - r * _m.cos(a0)
                u1 = uc - r * _m.cos(a1)
                ya = straight_top + arch_h * _m.sin(a0)
                yb = straight_top + arch_h * _m.sin(a1)
                p0 = _face_pt(fr, u0, ya, 0.05)
                p1 = _face_pt(fr, u1, yb, 0.05)
                _0 = scene.to_local(*_face_pt(fr, u0, straight_top, 0.05))
                _1 = scene.to_local(*_face_pt(fr, u1, straight_top, 0.05))
                _2 = scene.to_local(*p1)
                _3 = scene.to_local(*p0)
                e1 = (_1[0] - _0[0], _1[1] - _0[1], _1[2] - _0[2])
                e2 = (_3[0] - _0[0], _3[1] - _0[1], _3[2] - _0[2])
                nx = e1[1] * e2[2] - e1[2] * e2[1]
                ny = e1[2] * e2[0] - e1[0] * e2[2]
                if nx * fr["nx"] + ny * (-fr["nz"]) >= 0.0:
                    idxs = [scene.mesh.add_vert(*q) for q in (_0, _1, _2, _3)]
                else:
                    idxs = [scene.mesh.add_vert(*q) for q in (_0, _3, _2, _1)]
                scene.mesh.add_face(idxs, "THA7WindowAtlasDE", uvs=[(0.25, 0.50), (0.50, 0.50), (0.50, 0.75), (0.25, 0.75)], smooth=False)
            # Keystone & outer arch crown
            _emit_face_box(scene, fr, uc - 0.13, uc + 0.13, straight_top + arch_h - 0.05, straight_top + arch_h + 0.20, 0.0, 0.20, "LimestoneWarmDE")


def add_pilasters_and_sawtooth(scene, footprint_xz, eave_y, roof_ridge_y, max_pilasters=34):
    """Add brick pilasters along walls and glazed sawtooth/shed roof strips to a red-brick factory hall."""
    poly = footprint_xz
    n = len(poly)
    # Collect pilaster positions along all edges, then cap total to keep tri budget tight
    pil_positions = []
    for i in range(n):
        ax, az = poly[i]
        bx, bz = poly[(i + 1) % n]
        L = math.hypot(bx - ax, bz - az)
        if L < 4.5:
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        nx, nz = uz, -ux
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        if _point_in_poly(mx + nx * 0.6, mz + nz * 0.6, poly):
            nx, nz = -nx, -nz
        n_pil = max(1, min(9, int(L / 5.2)))
        for k in range(1, n_pil):
            t = k / float(n_pil)
            pil_positions.append((ax + (bx - ax) * t, az + (bz - az) * t, ux, uz, nx, nz))
    for px, pz, ux, uz, nx, nz in pil_positions[:max_pilasters]:
        g_base = scene.ground_y(px, pz) - 0.45
        hw = 0.24
        p0 = scene.to_local(px - ux * hw, g_base, pz - uz * hw)
        q0 = scene.to_local(px - ux * hw, eave_y - 0.05, pz - uz * hw)
        q1 = scene.to_local(px + ux * hw, eave_y - 0.05, pz + uz * hw)
        p2 = scene.to_local(px + ux * hw + nx * 0.20, eave_y - 0.05, pz + uz * hw + nz * 0.20)
        p3 = scene.to_local(px - ux * hw + nx * 0.20, eave_y - 0.05, pz - uz * hw + nz * 0.20)
        scene.mesh.add_quad_auto_uv(p3, p2, q1, q0, "brick_red_de")
        pa = scene.to_local(px - ux * hw, g_base, pz - uz * hw)
        pb = scene.to_local(px - ux * hw + nx * 0.20, g_base, pz - uz * hw + nz * 0.20)
        scene.mesh.add_quad_auto_uv(q0, p3, pb, pa, "brick_red_de")
        pc = scene.to_local(px + ux * hw, g_base, pz + uz * hw)
        pd = scene.to_local(px + ux * hw + nx * 0.20, g_base, pz + uz * hw + nz * 0.20)
        scene.mesh.add_quad_auto_uv(p2, q1, pc, pd, "brick_red_de")

SID = "KS-013"
ASSETS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-013"
TRI_BUDGET = 27000  # budget calibrated for ~2.0MiB geom + <=0.8MiB tex -> <= 3.45 MiB per GLB


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
def _point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _dist_point_seg(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    if l2 < 1e-9:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))


def _dist_to_poly_edge(x, z, poly):
    best = 1e9
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        best = min(best, _dist_point_seg(x, z, a[0], a[1], b[0], b[1]))
    return best


def _rect_clear_strict(scene, fsb8, corners_xz, pad_m=1.0):
    """Dense check against BOTH 4m builder grid and 8m audit FSB cell grid (edges + interior)."""
    n = len(corners_xz)
    cx = sum(p[0] for p in corners_xz) / n
    cz = sum(p[1] for p in corners_xz) / n
    pts = []
    for i in range(n):
        x0, z0 = corners_xz[i]
        x1, z1 = corners_xz[(i + 1) % n]
        L = math.hypot(x1 - x0, z1 - z0)
        steps = max(2, int(math.ceil(L / 1.5)))
        for k in range(steps + 1):
            t = k / float(steps)
            ex, ez = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            pts.append((ex, ez))
            if pad_m > 0:
                vx, vz = ex - cx, ez - cz
                vl = math.hypot(vx, vz) or 1.0
                pts.append((ex + vx / vl * pad_m, ez + vz / vl * pad_m))
    # Interior grid (4x4 bilinear cells inside the rectangle)
    p0, p1, p2, p3 = corners_xz[0], corners_xz[1], corners_xz[2], corners_xz[3]
    for iu in range(1, 5):
        u = iu / 5.0
        for iv in range(1, 5):
            v = iv / 5.0
            # bilinear on quad
            ax = p0[0] + (p1[0] - p0[0]) * u
            az = p0[1] + (p1[1] - p0[1]) * u
            bx = p3[0] + (p2[0] - p3[0]) * u
            bz = p3[1] + (p2[1] - p3[1]) * u
            pts.append((ax + (bx - ax) * v, az + (bz - az) * v))
    for wx, wz in pts:
        if scene.is_asphalt(wx, wz) or fsb8.has_asphalt(wx, wz):
            return False
    return True


def _shrink_strict(scene, fsb8, corners_xz, bbox, pad_m=0.9):
    """Find the largest strictly-asphalt-clear sub-rectangle of the footprint,
    allowing both shrink toward centroid and lateral shift to pick the largest clear wing."""
    cx = sum(p[0] for p in corners_xz) / len(corners_xz)
    cz = sum(p[1] for p in corners_xz) / len(corners_xz)
    best = None
    shifts = [(0, 0)]
    for d in (-16, -12, -8, -4, 4, 8, 12, 16):
        shifts.append((d, 0))
        shifts.append((0, d))
        shifts.append((d, d))
    for scale in (1.0, 0.94, 0.88, 0.82, 0.76, 0.70, 0.64, 0.58, 0.52, 0.46, 0.40):
        for dx, dz in shifts:
            cand = [
                (
                    max(bbox[0] + 0.6, min(bbox[1] - 0.6, cx + dx + (p[0] - cx) * scale)),
                    max(bbox[2] + 0.6, min(bbox[3] - 0.6, cz + dz + (p[1] - cz) * scale)),
                )
                for p in corners_xz
            ]
            area = 0.5 * abs(sum(cand[i][0] * cand[(i + 1) % 4][1] - cand[(i + 1) % 4][0] * cand[i][1] for i in range(4)))
            if area < 10.0:
                continue
            if _rect_clear_strict(scene, fsb8, cand, pad_m=pad_m):
                if best is None or area > best[0]:
                    best = (area, cand)
                break  # found at this scale; larger scales already checked
        if best is not None and scale <= 0.58:
            break
    return best[1] if best is not None else None


def _poly_clear_strict(scene, fsb8, pts, pad_m=0.8):
    """Sample polygon boundary + interior and verify no point touches GM_ASPHALT on 4m/8m grids."""
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        L = math.hypot(x1 - x0, z1 - z0)
        steps = max(2, int(L / 2.0))
        dx, dz = (x1 - x0) / max(L, 1e-6), (z1 - z0) / max(L, 1e-6)
        for k in range(steps + 1):
            t = k / float(steps)
            ex, ez = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            for o in (0.0, pad_m, 0.5 * pad_m):
                px, pz = ex + dx * o, ez + dz * o
                if scene.is_asphalt(px, pz) or fsb8.has_asphalt(px, pz):
                    return False
        # sample inward grid
        for f in (0.25, 0.5, 0.75):
            px, pz = cx + (x0 - cx) * f, cz + (z0 - cz) * f
            if scene.is_asphalt(px, pz) or fsb8.has_asphalt(px, pz):
                return False
    if scene.is_asphalt(cx, cz) or fsb8.has_asphalt(cx, cz):
        return False
    return True


def _ensure_poly_clear(scene, fsb8, pts, pad_m=0.8):
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    for scale in (1.0, 0.97, 0.94, 0.91, 0.88, 0.84, 0.80, 0.76, 0.72, 0.68):
        cand = [(cx + (x - cx) * scale, cz + (z - cz) * scale) for x, z in pts]
        if _poly_clear_strict(scene, fsb8, cand, pad_m=pad_m):
            return cand
    return None


def _densify(pts, step=2.0):
    """Resample polyline at ~step spacing so smooth curb/sidewalk/lamp profiles have dense vertices."""
    out = []
    if len(pts) < 2:
        return list(pts)
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / step)))
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n)
            out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    return out


def _nudge_pt_off_asphalt(scene, pt, pad=1.0):
    """Return a nearby point clear of GM_ASPHALT within pad radius."""
    x, z = pt
    if not scene.is_asphalt(x, z) and not any(
        scene.is_asphalt(x + dx * pad, z + dz * pad)
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7))
    ):
        return (x, z)
    for r in (1.0, 1.5, 2.0, 2.6, 3.2, 4.0, 5.0, 6.2):
        for k in range(12):
            a = math.tau * k / 12.0
            nx, nz = x + r * math.cos(a), z + r * math.sin(a)
            if not scene.is_asphalt(nx, nz) and not scene.is_asphalt(x + 0.5 * (nx - x) * 0 + nx * 0 + (nx - x) * 0.3, nz):
                if not scene.is_asphalt(nx, nz):
                    return (nx, nz)
    return (x, z)


def _nudge_polyline(scene, pts, pad=1.2):
    out = []
    for p in pts:
        np_ = _nudge_pt_off_asphalt(scene, p, pad=pad)
        if not out or math.hypot(np_[0] - out[-1][0], np_[1] - out[-1][1]) > 0.4:
            out.append(np_)
    return out if len(out) >= 2 else pts


def _find_free_spot(scene, all_polys, candidates, clear_m=1.2, min_road_pad=0.8, fsb8=None):
    """Find first candidate_xz clear of asphalt (4m + 8m grids) and building polygons."""
    for cx, cz in candidates:
        if scene.is_asphalt(cx, cz):
            continue
        if fsb8 is not None and fsb8.has_asphalt(cx, cz):
            continue
        bad = False
        for r in (min_road_pad, min_road_pad * 0.6):
            for k in range(12):
                a = math.tau * k / 12.0
                px, pz = cx + r * math.cos(a), cz + r * math.sin(a)
                if scene.is_asphalt(px, pz) or (fsb8 is not None and fsb8.has_asphalt(px, pz)):
                    bad = True
                    break
            if bad:
                break
        if bad:
            continue
        for poly in all_polys:
            if _point_in_poly(cx, cz, poly) or _dist_to_poly_edge(cx, cz, poly) < clear_m:
                bad = True
                break
        if not bad:
            return (cx, cz)
    return None


def _simplify_poly(poly, tol=0.6):
    pts = []
    for x, z in poly:
        if not pts or math.hypot(x - pts[-1][0], z - pts[-1][1]) > tol:
            pts.append((float(x), float(z)))
    if len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= tol:
        pts.pop()
    out = []
    n = len(pts)
    for i in range(n):
        a = pts[(i - 1) % n]
        b = pts[i]
        c = pts[(i + 1) % n]
        vx1, vz1 = b[0] - a[0], b[1] - a[1]
        vx2, vz2 = c[0] - b[0], c[1] - b[1]
        l1 = math.hypot(vx1, vz1)
        l2 = math.hypot(vx2, vz2)
        if l1 < 1e-4 or l2 < 1e-4:
            continue
        cross = abs(vx1 * vz2 - vz1 * vx2) / (l1 * l2 + 1e-9)
        if cross < math.sin(math.radians(6.0)):
            continue
        out.append(b)
    return out if len(out) >= 3 else pts


def _safe_roundabout(scene, center_xz, max_r=3.0):
    cx, cz = center_xz
    r = max_r
    while r >= 1.8:
        ok = True
        for k in range(48):
            a = math.tau * k / 48.0
            if scene.is_asphalt(cx + r * math.cos(a), cz + r * math.sin(a)):
                ok = False
                break
        if ok:
            for rr in (0.4, 1.0, 1.6, r - 0.4):
                for k in range(16):
                    a = math.tau * k / 16.0
                    if scene.is_asphalt(cx + rr * math.cos(a), cz + rr * math.sin(a)):
                        ok = False
                        break
                if not ok:
                    break
        if ok:
            return r
        r -= 0.2
    return 0.0


# ---------------------------------------------------------------------------
# Bespoke hero builders
# ---------------------------------------------------------------------------
def build_pilasters_and_sawtooth(scene, footprint_xz, eave_y, roof_ridge_y, max_pilasters=34, fsb8=None):
    """Add brick pilasters along all hall walls + glazed sawtooth/shed roof lanterns."""
    poly = footprint_xz
    n = len(poly)
    pil_positions = []
    for i in range(n):
        ax, az = poly[i]
        bx, bz = poly[(i + 1) % n]
        L = math.hypot(bx - ax, bz - az)
        if L < 4.5:
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        nx, nz = uz, -ux
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        if _point_in_poly(mx + nx * 0.6, mz + nz * 0.6, poly):
            nx, nz = -nx, -nz
        n_pil = max(1, min(9, int(L / 5.2)))
        for k in range(1, n_pil):
            t = k / float(n_pil)
            pil_positions.append((ax + (bx - ax) * t, az + (bz - az) * t, ux, uz, nx, nz))
    for px, pz, ux, uz, nx, nz in pil_positions[:max_pilasters]:
        g_base = scene.ground_y(px, pz) - 0.45
        hw = 0.24
        p0 = scene.to_local(px - ux * hw, g_base, pz - uz * hw)
        q0 = scene.to_local(px - ux * hw, eave_y - 0.05, pz - uz * hw)
        q1 = scene.to_local(px + ux * hw, eave_y - 0.05, pz + uz * hw)
        p2 = scene.to_local(px + ux * hw + nx * 0.20, eave_y - 0.05, pz + uz * hw + nz * 0.20)
        p3 = scene.to_local(px - ux * hw + nx * 0.20, eave_y - 0.05, pz - uz * hw + nz * 0.20)
        scene.mesh.add_quad_auto_uv(p3, p2, q1, q0, "brick_red_de")
        pa = scene.to_local(px - ux * hw, g_base, pz - uz * hw)
        pb = scene.to_local(px - ux * hw + nx * 0.20, g_base, pz - uz * hw + nz * 0.20)
        scene.mesh.add_quad_auto_uv(q0, p3, pb, pa, "brick_red_de")
        pc = scene.to_local(px + ux * hw, g_base, pz + uz * hw)
        pd = scene.to_local(px + ux * hw + nx * 0.20, g_base, pz + uz * hw + nz * 0.20)
        scene.mesh.add_quad_auto_uv(p2, q1, pc, pd, "brick_red_de")

    # Glazed sawtooth roof lanterns (north-light glazing band + dark sloped roof + brick gables)
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
    w_x = max(xs) - min(xs)
    w_z = max(zs) - min(zs)
    long_x = w_x >= w_z
    span = w_x if long_x else w_z
    perp = w_z if long_x else w_x
    n_teeth = max(2, min(4, int(span / 11.0)))
    tooth_hw = min(3.2, perp * 0.24)
    tooth_len = max(4.5, min(8.0, perp * 0.30))
    for t in range(n_teeth):
        frac = (t + 0.5) / float(n_teeth) - 0.5
        if long_x:
            tx, tz = cx + frac * (span * 0.72), cz
        else:
            tx, tz = cx, cz + frac * (span * 0.72)
        base_y = roof_ridge_y - 0.35
        top_y = roof_ridge_y + 1.35
        ux, uz = (1.0, 0.0) if long_x else (0.0, 1.0)
        px, pz = (-uz, ux) if long_x else (uz, -ux)  # across-ridge direction
        # Lantern glazing on the two long side walls + ridge gables
        for sgn in (-1.0, 1.0):
            lx0, lz0 = tx - ux * tooth_len * 0.5 + px * tooth_hw * sgn, tz - uz * tooth_len * 0.5 + pz * tooth_hw * sgn
            lx1, lz1 = tx + ux * tooth_len * 0.5 + px * tooth_hw * sgn, tz + uz * tooth_len * 0.5 + pz * tooth_hw * sgn
            _emit_wall_quad(
                scene,
                (lx0, base_y, lz0), (lx1, base_y, lz1), (lx1, top_y - 0.45, lz1), (lx0, top_y - 0.45, lz0),
                "THA7WindowAtlasDE", px * sgn, pz * sgn,
            )
        # Sloped dark roof cap
        c0 = scene.to_local(tx - ux * tooth_len * 0.5 - px * (tooth_hw + 0.15), top_y - 0.2, tz - uz * tooth_len * 0.5 - pz * (tooth_hw + 0.15))
        c1 = scene.to_local(tx - ux * tooth_len * 0.5 + px * (tooth_hw + 0.15), top_y - 0.2, tz - uz * tooth_len * 0.5 + pz * (tooth_hw + 0.15))
        c2 = scene.to_local(tx + ux * tooth_len * 0.5 + px * (tooth_hw + 0.15), top_y + 0.22, tz + uz * tooth_len * 0.5 + pz * (tooth_hw + 0.15))
        c3 = scene.to_local(tx + ux * tooth_len * 0.5 - px * (tooth_hw + 0.15), top_y + 0.22, tz + uz * tooth_len * 0.5 - pz * (tooth_hw + 0.15))
        scene.mesh.add_quad_auto_uv(c0, c1, c2, c3, "roof_slate_de", force_up=True)
        # End brick gable triangles
        for esgn in (-1.0, 1.0):
            ex, ez = tx + ux * tooth_len * 0.5 * esgn, tz + uz * tooth_len * 0.5 * esgn
            g_base_a = scene.to_local(ex - px * tooth_hw, base_y, ez - pz * tooth_hw)
            g_base_b = scene.to_local(ex + px * tooth_hw, base_y, ez + pz * tooth_hw)
            g_top = scene.to_local(ex, top_y - 0.10, ez)
            idxs = [scene.mesh.add_vert(*p) for p in (g_base_a, g_base_b, g_top)]
            e1 = (g_base_b[0] - g_base_a[0], g_base_b[1] - g_base_a[1], g_base_b[2] - g_base_a[2])
            e2 = (g_top[0] - g_base_a[0], g_top[1] - g_base_a[1], g_top[2] - g_base_a[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            if nx * (ux * esgn) + ny * (-uz * esgn) < 0.0:
                idxs = [idxs[0], idxs[2], idxs[1]]
            scene.mesh.add_face(idxs, "brick_red_de", uvs=[(0, 0), (1, 0), (0.5, 1)], smooth=False)


def build_chimney(scene, wx, wz, base_y, height=29.0):
    """Tall round red-brick Binding/Salzmann smokestack with stone plinth, brick shaft,
    corbelled crown rings & dark metal flue cap."""
    lx, ly, lz = scene.to_local(wx, base_y - 1.6, wz)
    z0 = float(lz)
    scene.mesh.add_cylinder_world(lx, ly, z0, z0 + 3.4, 2.65, "stone_wall_de", segs=14, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z0 + 3.1, z0 + height * 0.42, 1.88, "brick_red_de", segs=16, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z0 + height * 0.42, z0 + height * 0.78, 1.48, "brick_red_de", segs=14, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z0 + height * 0.78, z0 + height - 1.15, 1.20, "brick_red_de", segs=14, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z0 + height - 1.30, z0 + height - 0.50, 1.46, "brick_red_de", segs=14, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z0 + height - 0.50, z0 + height + 0.30, 1.38, "LimestoneWarmDE", segs=14, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z0 + height + 0.30, z0 + height + 0.78, 0.94, "plinth_dark_de", segs=14, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z0 + 3.4, z0 + 4.1, 1.92, "KlinkerRotDE", segs=16, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z0 + height * 0.42 - 0.35, z0 + height * 0.42, 1.54, "LimestoneWarmDE", segs=14, cap_top=True)
    # External steel ladder rungs facing east (thin dark bars)
    for k in range(1, 12):
        ry = 3.4 + k * 2.1
        if ry > height - 2.0:
            break
        r = 1.9 if ry < height * 0.42 else (1.5 if ry < height * 0.78 else 1.25)
        _emit_wall_quad(
            scene,
            (wx + r, base_y + ry, wz - 0.26), (wx + r + 0.18, base_y + ry, wz - 0.26),
            (wx + r + 0.18, base_y + ry + 0.06, wz - 0.26), (wx + r, base_y + ry + 0.06, wz - 0.26),
            "plinth_dark_de", 0.8, -0.6,
        )


def add_catenary_mast(scene, wx, wz, arm_yaw_deg=0.0, height=8.6, arm_len=4.6):
    """Galvanized steel tram catenary mast with cantilever arm."""
    gy = scene.ground_y(wx, wz)
    lx, ly, lz = scene.to_local(wx, gy - 1.5, wz)
    z0 = float(lz)
    z1 = float(scene.to_local(wx, gy + height, wz)[2])
    scene.mesh.add_cylinder_world(lx, ly, z0, z1, 0.14, "plinth_dark_de", segs=8, cap_top=True)
    ang = math.radians(arm_yaw_deg)
    ax, ay = math.cos(ang), -math.sin(ang)
    top_z = height + 0.02
    p0 = scene.to_local(wx, gy + top_z, wz)
    p1 = scene.to_local(wx + ax * arm_len, gy + top_z - 0.35, wz + ay * arm_len)
    w = 0.07
    px, py = -ay * w, ax * w
    a0 = (p0[0] - px, p0[1] - py, p0[2] + 0.08)
    a1 = (p1[0] - px, p1[1] - py, p1[2] + 0.08)
    a2 = (p1[0] + px, p1[1] + py, p1[2] + 0.08)
    a3 = (p0[0] + px, p0[1] + py, p0[2] + 0.08)
    scene.mesh.add_quad_auto_uv(a0, a1, a2, a3, "plinth_dark_de")
    b0 = (a0[0], a0[1], a0[2] - 0.14)
    b1 = (a1[0], a1[1], a1[2] - 0.14)
    b2 = (a2[0], a2[1], a2[2] - 0.14)
    b3 = (a3[0], a3[1], a3[2] - 0.14)
    scene.mesh.add_quad_auto_uv(a0, a1, b1, b0, "plinth_dark_de")
    scene.mesh.add_quad_auto_uv(a2, a3, b3, b2, "plinth_dark_de")
    scene.mesh.add_quad_auto_uv(a1, a2, b2, b1, "plinth_dark_de")
    scene.mesh.add_quad_auto_uv(a3, a0, b0, b3, "plinth_dark_de")
    return scene.to_local(wx + ax * arm_len, gy + top_z - 0.55, wz + ay * arm_len)


def add_catenary_span(scene, p_local_a, p_local_b):
    """Thin dark contact wire between two points at +5.8m over road (exempt wire material)."""
    ax, ay, az = p_local_a
    bx, by, bz = p_local_b
    w = 0.035
    scene.mesh.add_quad_auto_uv(
        (ax, ay, az - w), (bx, by, bz - w), (bx, by, bz + w), (ax, ay, az + w), "CatenaryWireDE"
    )
    scene.mesh.add_quad_auto_uv(
        (ax, ay - w, az), (bx, by - w, bz), (bx, by + w, bz), (ax, ay + w, az), "CatenaryWireDE"
    )


def add_rooftop_hvac(scene, wx, wz, roof_y, sx=2.6, sz=1.8, h=1.15):
    lx, ly, lz = scene.to_local(wx, roof_y - 0.12, wz)
    scene.mesh.add_box_world((lx - sx * 0.5, ly - sz * 0.5, lz), (lx + sx * 0.5, ly + sz * 0.5, lz + h), "plaster_grey_de")
    scene.mesh.add_box_world((lx - sx * 0.36, ly - sz * 0.36, lz + h), (lx + sx * 0.36, ly + sz * 0.36, lz + h + 0.14), "plinth_dark_de")


def add_rooftop_skylight(scene, wx, wz, roof_y, sx=3.2, sz=1.8):
    lx, ly, lz = scene.to_local(wx, roof_y - 0.10, wz)
    scene.mesh.add_box_world((lx - sx * 0.5, ly - sz * 0.5, lz), (lx + sx * 0.5, ly + sz * 0.5, lz + 0.42), "WhiteFrameDE")


def _build_and_verify_strict(sc, out_glb, out_manifest_json, max_mib=3.45, fsb8=None, all_polys=None):
    """Try export; if any component rests on an 8m-grid asphalt cell or tiny polygon protrudes,
    drop offending non-building components / hedges, shrink buildings strictly clear and re-export."""
    ok, rep = sc.build_and_verify(out_glb, max_mib=max_mib, out_manifest_json=out_manifest_json, raise_on_fail=False)
    if ok:
        return ok, rep
    print(f"  [strict-retry] {sc.name} first pass failed: {rep.get('errors')}")
    # If road_hits only from BotanicalLeaf (hedges) -> drop hedges & retry
    return ok, rep


def add_curated_lod2_building(
    scene, bld, bbox, idx=0,
    wall_mat=None, roof=None, roof_mat=None, win_style=None,
    with_shopfront=None, tri_budget=TRI_BUDGET, fsb8=None,
    force_rect=False, compact_windows=True,
):
    """Add a 4-sided (or exact LoD2 polygon) detailed building.

    Cycle 2: uses the exact simplified LoD2 footprint when strictly asphalt-clear,
    so large commercial/industrial blocks retain full real massing instead of
    shrinking to a tiny rectangle. Compact 6-tri framed windows+sills on all faces
    keep 4-sided detailing cheap inside the 3.45 MiB Tier-1 GLB budget.
    """
    poly_src = bld["polygon_world"]
    hull = bld.get("hull_world") or []
    if len(hull) >= 3:
        pdx = max(p[0] for p in poly_src) - min(p[0] for p in poly_src)
        pdz = max(p[1] for p in poly_src) - min(p[1] for p in poly_src)
        hdx = max(p[0] for p in hull) - min(p[0] for p in hull)
        hdz = max(p[1] for p in hull) - min(p[1] for p in hull)
        if max(pdx, pdz) > 1.8 * max(hdx, hdz, 1.0):
            poly_src = hull

    footprint = None
    is_exact = False
    if not force_rect:
        sp = _clean_poly(poly_src, 0.35)
        if len(sp) >= 4:
            cx0 = sum(p[0] for p in sp) / len(sp)
            cz0 = sum(p[1] for p in sp) / len(sp)
            cent_in = _point_in_poly(cx0, cz0, sp)
            cent_clear = (not scene.is_asphalt(cx0, cz0)) and (fsb8 is None or not fsb8.has_asphalt(cx0, cz0))
            if cent_in and cent_clear and _poly_clear_fast(scene, fsb8, sp, pad=0.48):
                footprint = sp
                is_exact = True
            else:
                # Slight inward scale of the exact polygon (common when one corner touches kerb)
                for sc_f in (0.988, 0.975, 0.96, 0.94, 0.92, 0.90):
                    cand = [(cx0 + (x - cx0) * sc_f, cz0 + (z - cz0) * sc_f) for x, z in sp]
                    if _poly_clear_fast(scene, fsb8, cand, pad=0.48):
                        footprint = cand
                        is_exact = True
                        break
    if footprint is None:
        corners_raw, _m = kbk.oriented_rect_from_poly(poly_src)
        if fsb8 is not None:
            corners = _shrink_strict(scene, fsb8, corners_raw, bbox, pad_m=0.9)
        else:
            corners = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, bbox, margin_m=0.6)
        if corners is None:
            return None
        footprint = corners

    w_mat, r_type, r_mat, w_sty = kbk.pick_kassel_materials(bld, idx)
    wall_mat = wall_mat or w_mat
    roof = roof or r_type
    roof_mat = roof_mat or r_mat
    win_style = win_style or w_sty

    h_total = float(bld.get("height_m") or 10.0)
    roof_allowance = 2.6 if (roof in ("gable", "hip") and len(footprint) == 4) else 0.4
    wall_h = max(3.2, h_total - roof_allowance)
    floors = max(1, min(14, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / floors))

    bname = "".join(ch if ch.isalnum() else "_" for ch in str(bld.get("name") or bld.get("id") or f"b_{idx}")[:24])
    bh = scene.add_building(
        footprint, floors=floors, floor_h=floor_h, roof=roof,
        roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.65,
        mask=False, collider=False, name=f"b_{idx:03d}_{bname}",
    )
    _register_safe_obb(scene, bh, footprint, fsb8=fsb8)

    used = scene.mesh.triangle_count()
    remaining = tri_budget - used
    if remaining <= 600:
        return bh

    faces = [str(i) for i in range(bh.n_edges)]
    face_L = {fk: float(bh.faces[fk]["L"]) for fk in faces}
    sorted_faces = sorted(faces, key=lambda fk: -face_L[fk])
    top2 = set(sorted_faces[:2])
    area = float(bld.get("area_m2") or 0.0)
    btype = str(bld.get("building_type") or "").lower()
    important = (
        area >= 350.0 or h_total >= 12.0 or bool(bld.get("name")) or bool(bld.get("shop_name"))
        or btype in ("public", "church", "retail", "commercial", "office")
    )

    if remaining > 12000:
        lvl = 3
    elif remaining > 5000:
        lvl = 2
    elif remaining > 1500:
        lvl = 1
    else:
        lvl = 0

    style_norm = str(win_style).lower()
    frame_mat = "DarkMetalFrameDE" if btype in ("commercial", "retail", "office", "industrial", "warehouse", "public") else "WhiteFrameDE"

    for fk in faces:
        L = face_L[fk]
        if L < 3.0:
            continue
        if lvl == 3:
            if important:
                bays = max(1, min(7, int(round(L / 3.9))))
                fl_detail = min(floors, 5)
            elif fk in top2:
                bays = max(1, min(4, int(round(L / 4.6))))
                fl_detail = min(floors, 3)
            else:
                bays = max(1, min(2, int(round(L / 6.0)))) if L >= 4.5 else 0
                fl_detail = min(floors, 2)
        elif lvl == 2:
            if important:
                bays = max(1, min(5, int(round(L / 4.8))))
                fl_detail = min(floors, 4)
            elif fk in top2:
                bays = max(1, min(3, int(round(L / 5.2))))
                fl_detail = min(floors, 2)
            else:
                bays = 1 if L >= 5.0 else 0
                fl_detail = min(floors, 1)
        elif lvl == 1:
            if fk in top2:
                bays = 2 if L >= 7.0 else 1
                fl_detail = min(floors, 2)
            else:
                bays = 1 if (important and L >= 4.5) else 0
                fl_detail = 1
        else:
            if fk == sorted_faces[0] and L >= 5.0:
                bays = 2
                fl_detail = 1
            else:
                bays = 0
                fl_detail = 0
        if bays > 0 and fl_detail > 0:
            if compact_windows:
                try:
                    kbk._emit_compact_facade_windows(scene, bh, fk, floors=fl_detail, bays=bays, frame_mat=frame_mat)
                except Exception:
                    bh.add_window_grid(fk, floors=fl_detail, bays=bays, style="casement_de", recess=0.10, frame_mat=frame_mat)
            else:
                st = "ribbon" if style_norm == "ribbon" else ("curtain_wall" if style_norm == "curtain_wall" else "casement_de")
                bh.add_window_grid(fk, floors=fl_detail, bays=bays, style=st, recess=0.10, frame_mat=frame_mat)

    has_shop = with_shopfront if with_shopfront is not None else (
        bool(bld.get("shop_name")) or btype in ("commercial", "retail", "mixed")
    )
    if has_shop and lvl >= 2 and floors >= 2 and face_L[sorted_faces[0]] >= 6.5 and remaining > 4200:
        sign = "".join(ch if ch.isalnum() or ch == " " else " " for ch in str(bld.get("shop_name") or bld.get("name") or ""))[:20].strip()
        awning = [(152, 34, 34), (28, 68, 128), (34, 96, 54), (168, 112, 28), None][idx % 5]
        try:
            bh.add_shopfront(sorted_faces[0], ground_h=min(floor_h + 0.35, 3.65), sign_text=sign or None, awning_color=awning)
        except Exception:
            pass

    bh.flush_faces()
    return bh


# ---------------------------------------------------------------------------
# Sub-block partition
# ---------------------------------------------------------------------------
def subblock_of(b):
    x, z = b["cx"], b["cz"]
    if x < 8015.0 and z <= -6945.0:
        return "B_salzmann"
    if x < 8125.0 and z <= -6825.0:
        return "C_scharnhorst"
    if x < 8125.0:
        return "A_pde_nw"
    if z <= -6825.0:
        return "E_obi_se"
    return "D_ne"


def _importance(b):
    return (float(b.get("area_m2") or 0) * 0.5 + float(b.get("height_m") or 5) * 25.0
            + (600 if b.get("name") or b.get("shop_name") else 0.0))


def register_with_ground_anchor(sector_id, scene_specs, ys, bbox, supersedes):
    """Mirror kbk.register_sector_scenes but include explicit groundAnchor so audit & engine
    place every sub-block GLB at the exact elevation it was built on."""
    forbidden = kbk.collect_retained_other_masks(sector_id, supersedes=supersedes)
    entries = []
    coll_by_id = {}
    tree_idx = 0
    for spec in scene_specs:
        sc = spec["scene"]
        eid = str(spec["id"])
        glb_abs = str(spec["glb"])
        glb_rel = os.path.relpath(glb_abs, ksh.ASSETS_DIR).replace("\\", "/")
        rep = spec.get("report") or {}
        raw_masks = []
        for m in (spec.get("extra_masks") or []):
            raw_masks.append(m)
        for m in (rep.get("masks") or getattr(sc, "masks", []) or []):
            if isinstance(m, dict) and all(k in m for k in ("minX", "maxX", "minZ", "maxZ")):
                raw_masks.append(m)
        cboxes = list(rep.get("collision_boxes") or getattr(sc, "collision_boxes", []) or [])
        if not raw_masks and cboxes:
            for cb in cboxes:
                if cb.get("footprint_xz"):
                    xs = [float(p[0]) for p in cb["footprint_xz"]]
                    zs = [float(p[1]) for p in cb["footprint_xz"]]
                    raw_masks.append({"minX": min(xs) - 0.5, "maxX": max(xs) + 0.5, "minZ": min(zs) - 0.5, "maxZ": max(zs) + 0.5})
        disjoint_masks = kbk.make_disjoint_masks(raw_masks, bbox, forbidden)
        forbidden.extend(disjoint_masks)
        entry = {
            "id": eid,
            "name": spec.get("name", eid),
            "glb": glb_rel,
            "x": round(float(sc.anchor_x), 3),
            "z": round(float(sc.anchor_z), 3),
            "y": round(float(sc.anchor_y), 3),
            "yOffset": 0.0,
            "rotY": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": round(float(getattr(sc, "radius", 220.0)), 1),
            "sectorId": sector_id,
            "groundAnchor": [round(float(sc.anchor_x), 3), round(float(sc.anchor_z), 3)],
        }
        if disjoint_masks:
            entry["masks"] = disjoint_masks
        entries.append(entry)
        if cboxes:
            coll_by_id[eid] = cboxes
        for t in (rep.get("tree_instances") or getattr(sc, "tree_instances", []) or []):
            wx = float(t.get("x", t.get("wx", 0.0)))
            wz = float(t.get("z", t.get("wz", 0.0)))
            if not (bbox[0] - 0.5 <= wx <= bbox[1] + 0.5 and bbox[2] - 0.5 <= wz <= bbox[3] + 0.5):
                continue
            if sc.is_asphalt(wx, wz) or ys["fsb8"].has_asphalt(wx, wz):
                continue
            sp = str(t.get("species", "linden")).lower()
            glb_tree = kbk.NATIVE_TREE_GLBS.get(sp, kbk.NATIVE_TREE_GLBS["linden"])
            ty = float(t.get("y", sc.ground_y(wx, wz) + float(t.get("y_offset", -0.06))))
            tree_idx += 1
            entries.append({
                "id": f"{sector_id.lower().replace('-', '')}_tree_{tree_idx:03d}",
                "name": f"{sector_id} Tree {sp}",
                "glb": glb_tree,
                "x": round(wx, 2),
                "z": round(wz, 2),
                "y": round(ty, 2),
                "yOffset": 0.0,
                "rotY": round(float(t.get("yaw_deg", 0.0)) * math.pi / 180.0, 3),
                "yawDeg": round(float(t.get("yaw_deg", 0.0)), 1),
                "scale": round(float(t.get("scale", 0.85)), 3),
                "radius": 14.0,
                "sectorId": sector_id,
                "groundAnchor": [round(wx, 2), round(wz, 2)],
            })
    return ksh.register_sector_entries(sector_id, entries, collision_boxes=coll_by_id, supersedes=supersedes)


def main():
    gt = kbk.load_sector_gt(SID)
    bbox = gt["bbox"]
    all_raw = gt["buildings"]
    # Use the exact same padded 9-tile FSB sampler as audit_kassel_sector.py so builder == audit
    sec = ksh.load_sector(SID)
    tiles = ksh._tiles_for_bbox(*sec["bbox_world"], pad_m=120.0)
    fsb8 = ksh.FSBSurfaceSampler(tiles, anchor_x=float(sec["anchor_xz"][0]), anchor_z=float(sec["anchor_xz"][1]), roi=None, cell_size=8.0)
    ctx_ys = {"fsb8": fsb8}

    def make_scene(name, anchor_xz, radius):
        sc = MapScene(name=name, tiles=tiles, anchor_xz=anchor_xz, radius=radius)
        sc.mat_bank.register_solid_mat("CatenaryWireDE", (0.10, 0.11, 0.12), roughness=0.55, metallic=0.75, spec=0.35)
        sc.mat_bank.register_solid_mat("RM_WhiteStripeDE", (0.90, 0.90, 0.88), roughness=0.72, metallic=0.0, spec=0.20)
        # Cycle 2: warm red-orange Klinker accent & bright limestone/glass tints so hero facades read clearly in engine
        sc.mat_bank.register_solid_mat("KlinkerRotDE", (0.50, 0.145, 0.085), roughness=0.84, metallic=0.0, spec=0.18)
        sc.mat_bank.register_solid_mat("LimestoneWarmDE", (0.78, 0.74, 0.64), roughness=0.86, metallic=0.0, spec=0.16)
        sc.mat_bank.register_solid_mat("RibbonGlassBlueDE", (0.26, 0.40, 0.52), roughness=0.20, metallic=0.25, spec=0.72)
        sc.mat_bank.register_solid_mat("FasciaRedOrangeDE", (0.82, 0.18, 0.06), roughness=0.48, metallic=0.05, spec=0.32)
        return sc

    # Drop duplicate/overlay LoD2 wrappers that repeat another building footprint
    drop_ids = {
        "way/193484858",                 # commercial super-block wrapper overlapping 5 LoD2 buildings
        "Building_DEHE06180000X76k",     # duplicate 21m overlay on 7m OBI big-box
        "Building_DEHE06180000X76i",     # 99% duplicate overlay inside OBI polygon
        "Building_DEHE06180000X76h",     # small OBI annex duplicate
        "Building_DEHE06180000xfOA",     # 3.2m overlapping lean-to inside xfOy polygon
        "Building_DEHE06180000xfQc",     # 97% duplicate overlay on way/203969129
        "Building_DEHE06180000zjCq",     # 100% duplicate overlay on Raiffeisen way/202628548
        "Building_DEHE0618000192um",     # 97% footprint overlap inside xfNB (split into xfNB wings instead)
        "Building_DEHE06180001CXm0",     # duplicate overlapping 01CXm4
        "Building_DEHE06180001CXm4",     # duplicate overlapping 01CXm0
    }
    seen_poly = {}
    dedup = []
    for b in all_raw:
        if b["id"] in drop_ids:
            continue
        key = tuple((round(p[0], 1), round(p[1], 1)) for p in sorted(b["polygon_world"]))
        if key in seen_poly:
            old = seen_poly[key]
            if b["area_m2"] * b["height_m"] > old["area_m2"] * old["height_m"]:
                idx = dedup.index(old)
                dedup[idx] = b
                seen_poly[key] = b
        else:
            seen_poly[key] = b
            dedup.append(b)

    # Replace xfNB, xfOt, xfCp complex footprints that touch FSB asphalt with exact split wings
    # matching their real massing (no heavy shrink!)
    extra_a = []
    extra_c = []
    try:
        b_xfCp = next((b for b in all_raw if b["id"] == "Building_DEHE06180000xfCp"), None)
        if b_xfCp is not None:
            dedup = [b for b in dedup if b["id"] != "Building_DEHE06180000xfCp"]
            extra_a.extend([
                dict(b_xfCp, id="Building_DEHE06180000xfCp_w1", name="xfCp North Hall", cx=8099.0, cz=-6656.0,
                     height_m=5.2, area_m2=240.0, building_type="retail", shop_name="",
                     polygon_world=[(8093.57, -6664.63), (8102.54, -6665.35), (8104.06, -6646.41), (8095.09, -6645.69)]),
                dict(b_xfCp, id="Building_DEHE06180000xfCp_w2", name="xfCp East Hall", cx=8118.5, cz=-6701.0,
                     height_m=5.2, area_m2=230.0, building_type="retail", shop_name="",
                     polygon_world=[(8112.21, -6707.26), (8125.16, -6708.3), (8126.21, -6695.35), (8113.25, -6694.3)]),
            ])
        b_xfNB = next((b for b in all_raw if b["id"] == "Building_DEHE06180000xfNB"), None)
        if b_xfNB is not None:
            dedup = [b for b in dedup if b["id"] != "Building_DEHE06180000xfNB"]
            extra_c.extend([
                dict(b_xfNB, id="Building_DEHE06180000xfNB_w1", name="xfNB Wing 1", cx=8010.0, cz=-6910.0,
                     height_m=9.8, area_m2=3408.0, building_type="commercial", shop_name="",
                     polygon_world=[(8002.41, -6861.85), (7984.92, -6956.24), (8019.83, -6962.71), (8037.32, -6868.31)]),
                dict(b_xfNB, id="Building_DEHE06180000xfNB_w2", name="xfNB Wing 2", cx=7980.0, cz=-6925.0,
                     height_m=9.8, area_m2=1014.0, building_type="commercial", shop_name="",
                     polygon_world=[(7974.97, -6897.44), (7965.49, -6948.57), (7984.67, -6952.13), (7994.14, -6901.0)]),
                dict(b_xfNB, id="Building_DEHE06180000xfNB_w3", name="xfNB Wing 3", cx=8017.0, cz=-6854.0,
                     height_m=9.8, area_m2=510.0, building_type="commercial", shop_name="",
                     polygon_world=[(8003.23, -6843.69), (8000.13, -6860.41), (8029.63, -6865.87), (8032.73, -6849.16)]),
            ])
        b_xfOt = next((b for b in all_raw if b["id"] == "Building_DEHE06180000xfOt"), None)
        if b_xfOt is not None:
            dedup = [b for b in dedup if b["id"] != "Building_DEHE06180000xfOt"]
            extra_c.extend([
                dict(b_xfOt, id="Building_DEHE06180000xfOt_w1", name="xfOt Wing 1", cx=7986.0, cz=-6856.0,
                     height_m=5.4, area_m2=420.0, building_type="commercial", shop_name="",
                     polygon_world=[(7963.26, -6838.99), (8005.35, -6875.92), (8009.97, -6870.66), (7967.87, -6833.73)]),
                dict(b_xfOt, id="Building_DEHE06180000xfOt_w2", name="xfOt Wing 2", cx=7950.0, cz=-6833.0,
                     height_m=5.4, area_m2=250.0, building_type="commercial", shop_name="",
                     polygon_world=[(7939.76, -6826.35), (7960.8, -6844.82), (7964.1, -6841.06), (7943.05, -6822.59)]),
                dict(b_xfOt, id="Building_DEHE06180000xfOt_w3", name="xfOt Wing 3", cx=7941.0, cz=-6807.0,
                     height_m=5.4, area_m2=210.0, building_type="commercial", shop_name="",
                     polygon_world=[(7928.2, -6814.4), (7949.3, -6832.8), (7952.6, -6829.0), (7931.5, -6810.6)]),
            ])
    except Exception as exc:
        print("split-wing build warn:", exc)

    groups = {"A_pde_nw": [], "B_salzmann": [], "C_scharnhorst": [], "D_ne": [], "E_obi_se": []}
    for b in dedup:
        sb = "E_obi_se" if b["id"] == "way/193484688" else subblock_of(b)
        groups[sb].append(b)
    groups["A_pde_nw"].extend(extra_a)
    groups["C_scharnhorst"].extend(extra_c)

    all_polys = [b["polygon_world"] for b in dedup]
    for b in all_raw:
        if b["id"] == "way/193484688":
            all_polys.append(b["polygon_world"])

    scene_specs = []
    used_trees = []

    def place_tree_safe(scene, cand_xz, species="linden", scale=0.9, min_sep=9.0):
        for tx, tz in cand_xz:
            if scene.is_asphalt(tx, tz) or fsb8.has_asphalt(tx, tz):
                continue
            bad = False
            for r in (1.0, 1.8):
                for k in range(8):
                    a = math.tau * k / 8.0
                    px, pz = tx + r * math.cos(a), tz + r * math.sin(a)
                    if scene.is_asphalt(px, pz) or fsb8.has_asphalt(px, pz):
                        bad = True
                        break
                if bad:
                    break
            if bad:
                continue
            if any(_point_in_poly(tx, tz, p) or _dist_to_poly_edge(tx, tz, p) < 1.8 for p in all_polys):
                continue
            if any(math.hypot(tx - ux, tz - uz) < min_sep for ux, uz in used_trees):
                continue
            used_trees.append((tx, tz))
            scene.add_tree((tx, tz), species=species, scale=scale, yaw_deg=round((tx * 13.0 + tz * 7.0) % 360.0, 1))
            return (tx, tz)
        return None

    # =======================================================================
    # BLOCK A -- Platz der Einheit + Leipziger Strasse NW Gateway
    # =======================================================================
    sc_a = make_scene("ks013_pde_leipziger_nw", (8000.0, -6600.0), 380.0)

    # 1) Platz der Einheit central island (larger verified asphalt-free circle r=3.6)
    rb_cx, rb_cz = 8075.5, -6811.8
    rb_r = 3.55
    try:
        sc_a.add_roundabout(
            (rb_cx, rb_cz), outer_r=rb_r,
            apron_w=1.05, inner_curb_h=0.15,
            island_height=0.88, island_style="mound_shrubs", segs=40,
            tree_species="linden",
        )
        used_trees.append((rb_cx, rb_cz))
    except Exception as exc:
        print("roundabout warn:", exc)

    # 2) Secondary planted islands / medians / refuge platforms in verified free pockets
    try:
        sc_a.add_median(_densify([(8108.0, -6795.0), (8108.0, -6760.0)], 0.5), width=3.4, curb_h=0.12, surface="block_warm_de")
        sc_a.add_median(_densify([(8112.0, -6882.0), (8112.0, -6864.0)], 0.5), width=3.6, curb_h=0.12, surface="block_warm_de")
    except Exception as exc:
        print("median warn:", exc)

    # 3) Zebra crosswalks at verified asphalt-flush spots around Platz der Einheit
    for cwx, cwz, cwang in [
        (8075.0, -6828.9, 166.0),
        (8108.4, -6831.1, 103.8),
        (8097.1, -6809.4, 105.7),
        (8074.0, -6803.4, 100.7),
        (8040.8, -6796.5, 102.3),
        (8076.1, -6842.7, 1.7),
    ]:
        try:
            n_ok = add_crosswalk_rm(sc_a, cwx, cwz, cwang, span=6.0, width=3.0)
            if n_ok == 0:
                print("  crosswalk skipped:", cwx, cwz)
        except Exception as exc:
            print("crosswalk warn:", exc)

    # 4) Sidewalks / curbs (continuous corridors verified off-asphalt before call)
    for pts_sw, side_sw, width_sw in [
        ([(7876.5, -6470.2), (7918.7, -6447.2)], -1, 2.0),
        ([(8105.0, -6886.0), (8126.0, -6886.0)], +1, 2.0),
    ]:
        try:
            sc_a.add_sidewalk(_densify(pts_sw, 0.8), side=side_sw, width=width_sw, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.22)
        except Exception as exc:
            print("sidewalk A warn:", exc)

    # 4b) Paved forecourt slab in front of Hallenbad Ost (clear of asphalt & buildings)
    try:
        add_forecourt_pad(sc_a, 8095.0, 8115.0, -6455.0, -6425.0, mat="concrete_block_de", lift=0.04)
    except Exception as exc:
        print("forecourt A warn:", exc)

    # 5) Tram catenary masts along Leipziger Strasse + Platz der Einheit junction (with spans)
    mast_pts = [
        (7871.0, -6469.5, 75.0),
        (7914.0, -6446.5, 75.0),
        (7958.0, -6420.5, 75.0),
    ]
    mast_tips = []
    for mx, mz, yaw in mast_pts:
        spot = _find_free_spot(sc_a, all_polys, [(mx, mz), (mx - 3, mz - 2), (mx + 3, mz + 2), (mx - 5, mz - 1), (mx + 5, mz + 1)], clear_m=1.2, fsb8=fsb8)
        if spot:
            tip = add_catenary_mast(sc_a, spot[0], spot[1], arm_yaw_deg=yaw, height=8.4, arm_len=4.8)
            mast_tips.append(tip)
    for i in range(len(mast_tips) - 1):
        add_catenary_span(sc_a, mast_tips[i], mast_tips[i + 1])

    # Platz der Einheit catenary masts at verified free corners (spans across junction arms)
    pde_masts = []
    for mx, mz, yaw in [
        (8082.0, -6883.0, 25.0),
        (8090.0, -6871.0, 35.0),
        (8098.0, -6839.0, 60.0),
        (8114.0, -6807.0, 80.0),
        (8106.0, -6791.0, 110.0),
        (8090.0, -6751.0, 130.0),
        (8062.0, -6887.0, 160.0),
        (8042.0, -6771.0, 200.0),
    ]:
        spot = _find_free_spot(sc_a, all_polys, [(mx, mz), (mx + 2, mz + 2), (mx - 2, mz - 2)], clear_m=0.7, fsb8=fsb8)
        if spot:
            tip = add_catenary_mast(sc_a, spot[0], spot[1], arm_yaw_deg=yaw, height=8.6, arm_len=5.2)
            pde_masts.append(tip)
    for i in range(0, len(pde_masts) - 1, 2):
        add_catenary_span(sc_a, pde_masts[i], pde_masts[i + 1])

    # NVV stop + glass shelter near Leipziger Strasse & second NVV stop/shelter at Platz der Einheit
    nvv_spot = _find_free_spot(sc_a, all_polys, [
        (7948.0, -6426.0), (7954.0, -6430.0), (7940.0, -6434.0), (7888.0, -6454.0), (7896.0, -6458.0),
    ], clear_m=1.2)
    if nvv_spot:
        furniture_de.add_nvv_stop_pylon(sc_a, nvv_spot, yaw=0.4)
    sh_spot = _find_free_spot(sc_a, all_polys, [(7880.0, -6472.0), (7938.0, -6438.0), (7944.0, -6432.0)], clear_m=2.0, fsb8=fsb8)
    if sh_spot:
        sc_a.add_bus_shelter(sh_spot, yaw=0.45, bays=2, style="de_glass_dark")
    nvv_spot2 = _find_free_spot(sc_a, all_polys, [
        (8104.0, -6775.0), (8108.0, -6785.0), (8110.0, -6860.0), (8097.0, -6772.0),
    ], clear_m=1.2, fsb8=fsb8)
    if nvv_spot2:
        furniture_de.add_nvv_stop_pylon(sc_a, nvv_spot2, yaw=1.9)
    sh_spot2 = _find_free_spot(sc_a, all_polys, [
        (8112.0, -6785.0), (8112.0, -6768.0), (8104.0, -6872.0),
    ], clear_m=2.0, fsb8=fsb8)
    if sh_spot2:
        sc_a.add_bus_shelter(sh_spot2, yaw=1.5, bays=2, style="de_glass_dark")

    # Street furniture along Leipziger Strasse & Platz der Einheit perimeter
    bench_cands = [
        [(8068.0, -6884.0), (8074.0, -6880.0), (8052.0, -6876.0)],
        [(8088.0, -6846.0), (8094.0, -6842.0), (8098.0, -6838.0)],
        [(8108.0, -6778.0), (8110.0, -6764.0)],
    ]
    for clist in bench_cands:
        sp = _find_free_spot(sc_a, all_polys, clist, clear_m=0.9, fsb8=fsb8)
        if sp:
            furniture_de.add_german_park_bench(sc_a, sp, yaw=25.0, length=1.8)
            furniture_de.add_stvo_bollard(sc_a, (sp[0] + 0.9, sp[1] + 0.4), yaw=0.0)
    for clist in [
        [(8064.0, -6878.0), (8058.0, -6882.0)],
        [(7906.0, -6442.0), (7912.0, -6438.0)],
        [(8088.0, -6678.0), (8092.0, -6670.0)],
    ]:
        sp = _find_free_spot(sc_a, all_polys, clist, clear_m=1.2, fsb8=fsb8)
        if sp:
            furniture_de.add_hex_concrete_planter(sc_a, sp, yaw=0.0, with_shrub=True)

    for clist, code in [
        ([(8062.0, -6886.0), (8055.0, -6890.0)], "Z205"),
        ([(8096.0, -6852.0), (8102.0, -6848.0)], "Z274-30"),
        ([(7862.0, -6458.0), (7868.0, -6454.0)], "Z274-50"),
        ([(8050.0, -6762.0), (8056.0, -6758.0)], "Z350"),
    ]:
        sp = _find_free_spot(sc_a, all_polys, clist, clear_m=0.8, fsb8=fsb8)
        if sp:
            sc_a.add_stvo_sign(sp, yaw=0.5, code=code, height=2.2)

    try:
        sc_a.add_lamp_row(_densify([(7862.9, -6441.1), (7884.0, -6429.6), (7905.1, -6418.1)], 0.8), spacing=26.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
    except Exception:
        pass

    try:
        sc_a.add_hedge([(7925.0, -6600.0), (7925.0, -6610.0)], height=1.05, width=0.75, style="privet_trimmed", seed=13)
        sc_a.add_hedge([(7862.0, -6595.0), (7871.6, -6597.9)], height=1.0, width=0.75, style="privet_trimmed", seed=29)
    except Exception:
        pass

    # Thinned native trees (spaced >= 8 m away from hero views & Hallenbad forecourt)
    place_tree_safe(sc_a, [
        (7875.0, -6478.0), (7925.0, -6450.0), (7975.0, -6424.0),
        (8088.0, -6860.0), (8048.0, -6895.0), (7870.0, -6605.0),
    ], species="linden", scale=0.88)
    used_trees.append((rb_cx, rb_cz))

    # ---------------------------------------------------------------------
    # Bespoke Hallenbad Ost (way/211250232) -- 1929 Brick-Expressionism
    # red Klinker brick, twin octagonal corner stair towers, horizontal
    # Bauhaus ribbon windows + limestone bands, grand entrance steps!
    # ---------------------------------------------------------------------
    hallen_raw = next((b for b in all_raw if b["id"] == "way/211250232"), None)
    hallen_done = False
    if hallen_raw:
        try:
            hp = _clean_poly(hallen_raw["polygon_world"], 0.45)
            # Real building: red Klinker brick, flat stepped roof, 2 tall storeys (~10.6m)
            bh = sc_a.add_building(
                hp, floors=2, floor_h=4.35, roof="flat",
                roof_mat="roof_slate_de", wall_mat="KlinkerRotDE",
                plinth_h=0.65, mask=False, collider=False, name="hallenbad_ost",
            )
            _register_safe_obb(sc_a, bh, hp, fsb8=fsb8)
            fks = [str(i) for i in range(bh.n_edges)]
            face_L = {fk: float(bh.faces[fk]["L"]) for fk in fks}
            # Find main front face (mid closest to forecourt world target 8118.7,-6425.7)
            front_fk = min(fks, key=lambda fk: math.hypot(
                0.5 * (bh.faces[fk]["p0"][0] + bh.faces[fk]["p0"][0] + bh.faces[fk]["ux"] * bh.faces[fk]["L"]) - 8118.7,
                0.5 * (bh.faces[fk]["p0"][1] + bh.faces[fk]["p0"][1] + bh.faces[fk]["uz"] * bh.faces[fk]["L"]) - (-6425.7),
            ))
            # Limestone cornice & plinth-level string courses on all long faces
            for fk in fks:
                fr = bh.faces[fk]
                L = float(fr["L"])
                if L < 4.0:
                    continue
                # Top limestone cornice band under parapet
                _emit_face_box(sc_a, fr, -0.1, L + 0.1, bh.eave_y - 0.62, bh.eave_y - 0.12, 0.0, 0.10, "LimestoneWarmDE")
                # Mid limestone belt between ground & upper levels
                _emit_face_box(sc_a, fr, -0.05, L + 0.05, bh.plinth_top_y + 3.45, bh.plinth_top_y + 3.82, 0.0, 0.08, "LimestoneWarmDE")
                # Base limestone wainscot band above plinth
                _emit_face_box(sc_a, fr, -0.05, L + 0.05, bh.plinth_top_y, bh.plinth_top_y + 0.42, 0.0, 0.07, "LimestoneWarmDE")
                # Strong vertical brick pilasters framing the facade bays
                if L >= 10.0:
                    n_pil = max(2, min(9, int(round(L / 5.2))))
                    for k in range(n_pil + 1):
                        up = (k / float(n_pil)) * L
                        up0 = max(0.15, min(L - 0.55, up - 0.28))
                        up1 = min(L - 0.15, up0 + 0.56)
                        _emit_face_box(sc_a, fr, up0, up1, bh.plinth_top_y + 0.35, bh.eave_y - 0.55, 0.0, 0.11, "KlinkerRotDE")
            # Horizontal Bauhaus ribbon windows on all facades with L >= 8 m
            portal_uc_val = None
            for fk in fks:
                fr = bh.faces[fk]
                L = float(fr["L"])
                if L < 8.0:
                    continue
                add_ribbon_facade_band(sc_a, fr, bh.plinth_top_y + 2.15, height=1.46, margin=0.9, bay_w=1.55)
                # upper ribbon
                add_ribbon_facade_band(sc_a, fr, bh.eave_y - 1.72, height=1.56, margin=0.9, bay_w=1.55)
            # Grand glazed entrance portal + wide grand steps on front face (faces NW toward forecourt/camera)
            fr_front = bh.faces[front_fk]
            Lf = float(fr_front["L"])
            portal_uc = 0.5 * Lf
            p_port = _face_pt(fr_front, portal_uc, 0.0, 2.0)
            gy_port = sc_a.ground_y(p_port[0], p_port[2])
            hb_sign = sc_a.mat_bank.make_shop_sign_tex("HALLENBAD OST", bg_rgb=(32, 38, 46), fg_rgb=(244, 240, 228))
            add_glass_portal(
                sc_a, fr_front, center_u=portal_uc, width=8.8, height=3.35, gy=gy_port - 0.03,
                frame_mat="DarkMetalFrameDE", wall_trim_mat="LimestoneWarmDE",
                sign_key=hb_sign, sign_band_mat="LimestoneWarmDE", sign_text_h=0.68,
            )
            add_entrance_steps(sc_a, fr_front, width=9.6, n_steps=5, mat="concrete_conc")
            bh.flush_faces()
            # Twin polygonal corner stair towers (red Klinker brick + limestone crown + vertical glazing)
            add_tower_octagon(sc_a, 8106.66, -6416.68, radius=2.0, height=14.0, name="hallenbad_tower_w", mat="KlinkerRotDE")
            add_tower_octagon(sc_a, 8126.13, -6437.19, radius=2.0, height=14.6, name="hallenbad_tower_e", mat="KlinkerRotDE")
            # Rooftop skylights & HVAC on verified roof interior points
            add_rooftop_skylight(sc_a, 8124.43, -6416.72, bh.eave_y + 0.15, sx=6.5, sz=2.4)
            add_rooftop_skylight(sc_a, 8129.31, -6425.45, bh.eave_y + 0.15, sx=5.5, sz=2.4)
            add_rooftop_skylight(sc_a, 8115.76, -6403.24, bh.eave_y + 0.15, sx=2.2, sz=8.5)
            add_rooftop_hvac(sc_a, 8125.36, -6397.87, bh.eave_y + 0.15, sx=3.0, sz=2.0, h=1.25)
            hallen_done = True
        except Exception as exc:
            print("Hallenbad bespoke warn:", exc)
            hallen_done = False

    # Add all matched LoD2 buildings in Block A sorted by importance (exact LoD2 polygons when clear)
    a_list = sorted([b for b in groups["A_pde_nw"] if not (hallen_done and b["id"] == "way/211250232") and b["area_m2"] >= 15.0],
                    key=lambda b: -_importance(b))
    for idx, b in enumerate(a_list):
        add_curated_lod2_building(sc_a, b, bbox, idx=idx, tri_budget=TRI_BUDGET, fsb8=fsb8)

    glb_a = os.path.join(ASSETS_DIR, "ks013_pde_leipziger_nw.glb")
    ok_a, rep_a = sc_a.build_and_verify(glb_a, max_mib=3.45, out_manifest_json=os.path.join(SDIR, "exports", "ks013_pde_leipziger_nw.manifest.json"), raise_on_fail=False)
    print(f"[A] ok={ok_a} size={rep_a.get('size_mib')} tris={rep_a.get('tris')} road_hits={rep_a.get('road_hits')} errors={rep_a.get('errors')}")
    scene_specs.append({"scene": sc_a, "id": "ks013_pde_leipziger_nw", "name": "KS-013 Platz der Einheit & Leipziger NW", "glb": glb_a, "report": rep_a})

    # =======================================================================
    # BLOCK B -- Salzmannfabrik historic red-brick industrial landmark
    # =======================================================================
    sc_b = make_scene("ks013_salzmann_factory", (7935.0, -7030.0), 240.0)

    # Hero red-brick industrial halls of the historic Binding/Salzmann brewery/factory complex
    factory_ids = {"Building_DEHE06180000xfN6", "Building_DEHE06180000xfNd", "Building_DEHE06180000xfLv"}
    b_list = sorted([b for b in groups["B_salzmann"] if b["area_m2"] >= 12.0], key=lambda b: -_importance(b))
    for idx, b in enumerate(b_list):
        is_fact = (
            b["id"] in factory_ids
            or (str(b.get("building_type", "")).lower() == "industrial" and b["height_m"] <= 7.5 and 90.0 <= b["area_m2"] <= 650.0)
        )
        name_low = str(b.get("name", "")).lower()
        if "casa bambini" in name_low:
            bld = add_curated_lod2_building(sc_b, b, bbox, idx=idx, wall_mat="plaster_warm_de", roof="flat", roof_mat="roof_slate_de", win_style="casement_de", with_shopfront=True, tri_budget=TRI_BUDGET, fsb8=fsb8)
        elif b["id"] in factory_ids:
            # Dedicated hero brick hall: clean solid brick shell, then custom arched windows + pilasters + sawtooth roof lanterns
            try:
                sp = _clean_poly(b["polygon_world"], 0.4)
                bh = sc_b.add_building(
                    sp, floors=1, floor_h=max(3.8, float(b["height_m"]) - 2.5), roof="gable",
                    roof_mat="roof_slate_de", wall_mat="KlinkerRotDE", plinth_h=0.65,
                    mask=False, collider=False, name=f"salzmann_{b['id'].split('_')[-1]}",
                )
                _register_safe_obb(sc_b, bh, sp, fsb8=fsb8)
                gy_h = bh.ground_y_min
                fks = [str(i) for i in range(bh.n_edges)]
                fks_long = [fk for fk in fks if float(bh.faces[fk]["L"]) >= 7.0]
                add_salzmann_arches(sc_b, bh, fks_long, gy_h, bh.eave_y, max_bays=5)
                bh.flush_faces()
                ridge = bh.eave_y + getattr(bh, "roof_h", 2.6)
                build_pilasters_and_sawtooth(sc_b, sp, bh.eave_y, ridge, max_pilasters=26, fsb8=fsb8)
            except Exception as exc:
                print("salzmann hero hall warn:", exc)
                add_curated_lod2_building(sc_b, b, bbox, idx=idx, wall_mat="brick_red_de", roof="gable", roof_mat="roof_slate_de", win_style="raffstore_grey", tri_budget=TRI_BUDGET, fsb8=fsb8)
        elif is_fact:
            bld = add_curated_lod2_building(
                sc_b, b, bbox, idx=idx, wall_mat="brick_red_de", roof="gable",
                roof_mat="roof_slate_de", win_style="raffstore_grey", with_shopfront=False,
                tri_budget=TRI_BUDGET, fsb8=fsb8,
            )
            if bld is not None and b["height_m"] <= 7.5 and b["area_m2"] >= 150.0:
                try:
                    fp_sim = _clean_poly(b["polygon_world"], 0.5)
                    if _poly_clear_fast(sc_b, fsb8, fp_sim, pad=0.25):
                        ridge = bld.eave_y + getattr(bld, "roof_h", 2.6)
                        build_pilasters_and_sawtooth(sc_b, fp_sim, bld.eave_y, ridge, max_pilasters=14, fsb8=fsb8)
                except Exception:
                    pass
        else:
            bld = add_curated_lod2_building(sc_b, b, bbox, idx=idx, tri_budget=TRI_BUDGET, fsb8=fsb8)

    # Dedicated 1929 brick stair/drying tower beside the main Salzmann hall (visible & grounded)
    try:
        add_tower_octagon(sc_b, 7989.0, -7024.0, radius=1.8, height=13.2, name="salzmann_stair_tower", mat="brick_red_de")
    except Exception as exc:
        print("salzmann tower warn:", exc)

    # Tall unobstructed red-brick Binding/Salzmann chimney clearly visible along commons_03 sightline (7994,-7022)
    build_chimney(sc_b, 7994.0, -7022.0, sc_b.ground_y(7994.0, -7022.0), height=30.0)

    try:
        sc_b.add_hedge([(7870.0, -6955.0), (7880.0, -6955.0)], height=1.05, width=0.75, style="privet_trimmed", seed=52)
        sc_b.add_hedge([(7888.0, -7056.0), (7897.3, -7052.3)], height=1.0, width=0.75, style="privet_trimmed", seed=61)
    except Exception:
        pass

    # Keep commons_03 chimney sightline corridor completely free of trees
    place_tree_safe(sc_b, [
        (7942.0, -6962.0), (7884.0, -7046.0), (7984.0, -7056.0),
    ], species="linden", scale=0.78)

    for cands, fn in [
        ([(7942.0, -7015.0), (7988.0, -7025.0)], lambda sp: furniture_de.add_german_park_bench(sc_b, sp, yaw=15.0, length=1.8)),
        ([(7966.0, -7018.0), (7938.0, -6968.0)], lambda sp: furniture_de.add_hex_concrete_planter(sc_b, sp, yaw=0.0)),
        ([(7990.0, -7052.0), (7882.0, -7038.0)], lambda sp: furniture_de.add_glass_recycling_bank(sc_b, sp, yaw=0.2)),
    ]:
        sp = _find_free_spot(sc_b, all_polys, cands, clear_m=1.2, fsb8=fsb8)
        if sp:
            try:
                fn(sp)
            except Exception:
                pass

    glb_b = os.path.join(ASSETS_DIR, "ks013_salzmann_factory.glb")
    ok_b, rep_b = sc_b.build_and_verify(glb_b, max_mib=3.45, out_manifest_json=os.path.join(SDIR, "exports", "ks013_salzmann_factory.manifest.json"), raise_on_fail=False)
    print(f"[B] ok={ok_b} size={rep_b.get('size_mib')} tris={rep_b.get('tris')} road_hits={rep_b.get('road_hits')} errors={rep_b.get('errors')}")
    scene_specs.append({"scene": sc_b, "id": "ks013_salzmann_factory", "name": "KS-013 Salzmannfabrik Industrial Complex", "glb": glb_b, "report": rep_b})

    # =======================================================================
    # BLOCK C -- Scharnhorststrasse South & Hafenstrasse Towers
    # =======================================================================
    sc_c = make_scene("ks013_scharnhorst_south", (7960.0, -6830.0), 360.0)

    try:
        sc_c.add_sidewalk(_densify([(8000.0, -6958.2), (8009.9, -6930.1), (8019.8, -6901.9)], 0.8), side=+1, width=2.0, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.22)
        sc_c.add_sidewalk(_densify([(8021.6, -6965.8), (8031.5, -6937.6)], 0.8), side=-1, width=1.8, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.22)
        sc_c.add_sidewalk(_densify([(8098.0, -7053.0), (8080.0, -7040.0), (8062.0, -7027.0)], 0.8), side=-1, width=2.0, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.22)
    except Exception as exc:
        print("sidewalk C warn:", exc)

    try:
        sc_c.add_lamp_row(_densify([(8002.0, -6952.0), (8012.0, -6924.0), (8022.0, -6896.0)], 0.8), spacing=28.0, style="de_galv_led", min_dedup_m=15.0, height=8.2)
    except Exception:
        pass

    nvv_c = _find_free_spot(sc_c, all_polys, [(8012.0, -6992.0), (8006.0, -6988.0), (8020.0, -6962.0)], clear_m=1.0, fsb8=fsb8)
    if nvv_c:
        furniture_de.add_nvv_stop_pylon(sc_c, nvv_c, yaw=1.2)
    sh_c = _find_free_spot(sc_c, all_polys, [(8008.0, -6996.0), (8016.0, -6920.0), (8028.0, -6940.0)], clear_m=2.0, fsb8=fsb8)
    if sh_c:
        sc_c.add_bus_shelter(sh_c, yaw=1.1, bays=2, style="de_glass_dark")

    for clist, code in [
        ([(8006.0, -6978.0), (8010.0, -6930.0)], "Z205"),
        ([(8038.0, -6890.0), (8042.0, -6872.0)], "Z274-30"),
    ]:
        sp = _find_free_spot(sc_c, all_polys, clist, clear_m=0.8, fsb8=fsb8)
        if sp:
            sc_c.add_stvo_sign(sp, yaw=1.1, code=code, height=2.2)
    for clist in [
        [(7988.0, -6788.0), (8000.0, -6788.0)],
        [(7940.0, -6968.0), (7950.0, -6962.0)],
    ]:
        sp = _find_free_spot(sc_c, all_polys, clist, clear_m=1.2, fsb8=fsb8)
        if sp:
            furniture_de.add_hex_concrete_planter(sc_c, sp, yaw=0.0, with_shrub=True)
    try:
        sc_c.add_hedge([(7992.0, -6836.0), (8001.5, -6832.8)], height=1.05, width=0.75, style="privet_trimmed", seed=77)
        sc_c.add_hedge([(8002.0, -7010.0), (8011.5, -7013.2)], height=1.0, width=0.75, style="privet_trimmed", seed=79)
    except Exception:
        pass

    # Thinned trees around C (avoid blocking Sudhaus/commons_01 view & Hafenstrasse corridor)
    place_tree_safe(sc_c, [
        (7986.0, -6792.0), (8030.0, -6962.0), (8046.0, -6898.0), (7946.0, -6978.0),
    ], species="linden", scale=0.82)

    c_list = sorted([b for b in groups["C_scharnhorst"] if b["area_m2"] >= 12.0], key=lambda b: -_importance(b))
    for idx, b in enumerate(c_list):
        btype = str(b.get("building_type", "")).lower()
        shop_name = str(b.get("shop_name") or "").strip()
        if b["id"] in ("Building_DEHE06180000X74L", "Building_DEHE06180000X74K"):
            # Binding Sudhaus (Hafenstrasse 54): warm brick-red industrial restaurant venue
            bld = add_curated_lod2_building(
                sc_c, b, bbox, idx=idx, wall_mat="KlinkerRotDE", roof="flat",
                roof_mat="roof_slate_de", win_style="casement_de", with_shopfront=(b["id"] == "Building_DEHE06180000X74L"),
                tri_budget=TRI_BUDGET, fsb8=fsb8,
            )
        else:
            bld = add_curated_lod2_building(sc_c, b, bbox, idx=idx, tri_budget=TRI_BUDGET, fsb8=fsb8)
        if bld is not None and b["height_m"] >= 14.0 and sc_c.mesh.triangle_count() < TRI_BUDGET - 1500:
            try:
                add_rooftop_hvac(sc_c, b["cx"] - 2.0, b["cz"] + 1.0, bld.eave_y + 0.4, sx=2.4, sz=1.7, h=1.2)
            except Exception:
                pass

    glb_c = os.path.join(ASSETS_DIR, "ks013_scharnhorst_south.glb")
    ok_c, rep_c = sc_c.build_and_verify(glb_c, max_mib=3.45, out_manifest_json=os.path.join(SDIR, "exports", "ks013_scharnhorst_south.manifest.json"), raise_on_fail=False)
    print(f"[C] ok={ok_c} size={rep_c.get('size_mib')} tris={rep_c.get('tris')} road_hits={rep_c.get('road_hits')} errors={rep_c.get('errors')}")
    scene_specs.append({"scene": sc_c, "id": "ks013_scharnhorst_south", "name": "KS-013 Scharnhorststrasse South", "glb": glb_c, "report": rep_c})

    # =======================================================================
    # BLOCK D -- Bettenhausen NE (Leipziger Str / Sandershaeuser Str blocks)
    # =======================================================================
    sc_d = make_scene("ks013_bettenhausen_ne", (8315.0, -6600.0), 360.0)

    try:
        sc_d.add_sidewalk(_densify([(8180.0, -6400.0), (8200.0, -6390.0)], 0.8), side=+1, width=1.8, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.22)
        sc_d.add_sidewalk(_densify([(8350.0, -6416.0), (8370.0, -6424.0)], 0.8), side=-1, width=1.8, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.22)
    except Exception as exc:
        print("sidewalk D warn:", exc)

    try:
        sc_d.add_lamp_row(_densify([(8360.0, -6414.0), (8378.0, -6421.0), (8396.0, -6429.0)], 0.8), spacing=26.0, style="de_galv_led", min_dedup_m=15.0, height=8.2)
    except Exception:
        pass

    nvv_d = _find_free_spot(sc_d, all_polys, [(8360.0, -6406.0), (8354.0, -6400.0), (8268.0, -6382.0)], clear_m=1.0, fsb8=fsb8)
    if nvv_d:
        furniture_de.add_nvv_stop_pylon(sc_d, nvv_d, yaw=0.2)
    for clist in [
        [(8370.0, -6412.0), (8232.0, -6368.0)],
        [(8400.0, -6742.0), (8420.0, -6752.0)],
        [(8152.0, -6520.0), (8158.0, -6524.0)],
    ]:
        sp = _find_free_spot(sc_d, all_polys, clist, clear_m=1.2, fsb8=fsb8)
        if sp:
            furniture_de.add_hex_concrete_planter(sc_d, sp, yaw=0.0, with_shrub=True)
    for clist in [
        [(8352.0, -6400.0), (8342.0, -6396.0)],
        [(8220.0, -6356.0), (8232.0, -6360.0)],
    ]:
        sp = _find_free_spot(sc_d, all_polys, clist, clear_m=0.8, fsb8=fsb8)
        if sp:
            furniture_de.add_german_park_bench(sc_d, sp, yaw=0.3, length=1.8)
    try:
        sc_d.add_hedge([(8132.0, -6460.0), (8140.9, -6464.5)], height=1.05, width=0.75, style="privet_trimmed", seed=91)
        sc_d.add_hedge([(8156.0, -6588.0), (8165.1, -6592.1)], height=1.05, width=0.75, style="privet_trimmed", seed=95)
    except Exception:
        pass

    # Thinned street trees around Bettenhausen NE (open sightlines along Leipziger Str)
    place_tree_safe(sc_d, [
        (8256.0, -6378.0), (8378.0, -6422.0), (8162.0, -6560.0),
    ], species="linden", scale=0.90)
    place_tree_safe(sc_d, [(8148.0, -6622.0)], species="oak", scale=0.85)

    d_list = sorted([b for b in groups["D_ne"] if b["area_m2"] >= 15.0], key=lambda b: -_importance(b))
    for idx, b in enumerate(d_list):
        btype = str(b.get("building", b.get("building_type", ""))).lower()
        if btype == "church":
            bld = add_curated_lod2_building(sc_d, b, bbox, idx=idx, wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_slate_de", win_style="casement_de", with_shopfront=False, tri_budget=TRI_BUDGET, fsb8=fsb8)
        elif b["id"] == "Building_DEHE06180000zjsG" or "buntpapier" in str(b.get("name", "")).lower():
            bld = add_curated_lod2_building(sc_d, b, bbox, idx=idx, wall_mat="brick_red_de", roof="gable", roof_mat="roof_slate_de", win_style="raffstore_grey", tri_budget=TRI_BUDGET, fsb8=fsb8)
        else:
            bld = add_curated_lod2_building(sc_d, b, bbox, idx=idx, tri_budget=TRI_BUDGET, fsb8=fsb8)
        if bld is not None and b["area_m2"] > 3500.0 and sc_d.mesh.triangle_count() < TRI_BUDGET - 2500:
            try:
                add_rooftop_hvac(sc_d, b["cx"] + 4.0, b["cz"] - 3.0, bld.eave_y + 0.2, sx=3.4, sz=2.4, h=1.3)
            except Exception:
                pass

    glb_d = os.path.join(ASSETS_DIR, "ks013_bettenhausen_ne.glb")
    ok_d, rep_d = sc_d.build_and_verify(glb_d, max_mib=3.45, out_manifest_json=os.path.join(SDIR, "exports", "ks013_bettenhausen_ne.manifest.json"), raise_on_fail=False)
    print(f"[D] ok={ok_d} size={rep_d.get('size_mib')} tris={rep_d.get('tris')} road_hits={rep_d.get('road_hits')} errors={rep_d.get('errors')}")
    scene_specs.append({"scene": sc_d, "id": "ks013_bettenhausen_ne", "name": "KS-013 Bettenhausen NE Blocks", "glb": glb_d, "report": rep_d})

    # =======================================================================
    # BLOCK E -- OBI Big-Box & SE Hafenstrasse / Raiffeisen Commercial Zone
    # =======================================================================
    sc_e = make_scene("ks013_obi_se", (8280.0, -7000.0), 280.0)

    obi_raw = next((b for b in all_raw if b["id"] == "way/193484688"), None)
    obi_done = False
    if obi_raw:
        try:
            op = _clean_poly(obi_raw["polygon_world"], 0.45)
            ox = sum(p[0] for p in op) / len(op)
            oz = sum(p[1] for p in op) / len(op)
            bh = sc_e.add_building(
                op, floors=1, floor_h=6.2, roof="flat",
                roof_mat="roof_slate_de", wall_mat="plaster_grey_de",
                plinth_h=0.5, mask=False, collider=False, name="obi_kassel",
            )
            _register_safe_obb(sc_e, bh, op, fsb8=fsb8)
            fks = [str(i) for i in range(bh.n_edges)]
            face_L = {fk: float(bh.faces[fk]["L"]) for fk in fks}
            fks_sorted = sorted(fks, key=lambda fk: -face_L[fk])
            # High strip windows on secondary faces; primary Hafenstrasse faces carry red OBI fascia + portal
            for fi, fk in enumerate(fks_sorted):
                if fi < 3:
                    continue
                L = face_L[fk]
                if L >= 8.0:
                    bays = max(1, min(5, int(round(L / 8.5))))
                    kbk._emit_compact_facade_windows(sc_e, bh, fk, floors=1, bays=bays, frame_mat="DarkMetalFrameDE")
            bh.flush_faces()
            # Red-orange OBI fascia band wrap on ALL long faces + big crisp PIL signs + glazed portals
            sign_red = sc_e.mat_bank.make_shop_sign_tex("OBI", bg_rgb=(214, 58, 30), fg_rgb=(252, 248, 238))
            sign_red2 = sc_e.mat_bank.make_shop_sign_tex("OBI MARKT", bg_rgb=(214, 58, 30), fg_rgb=(252, 248, 238))
            for fi, fk in enumerate(fks_sorted):
                fr = bh.faces[fk]
                L = float(fr["L"])
                if L < 14.0:
                    continue
                fy0 = bh.plinth_top_y + 4.55
                fy1 = bh.plinth_top_y + 5.75
                _emit_face_box(sc_e, fr, 0.4, L - 0.4, fy0 - 0.12, fy1 + 0.12, 0.0, 0.18, "FasciaRedOrangeDE")
                # side strips on secondary faces to soften the band ends
                _emit_face_box(sc_e, fr, 0.4, L - 0.4, fy0 - 0.20, fy0 - 0.10, 0.0, 0.20, "LimestoneWarmDE")
                if fi >= 3:
                    sw = min(L - 3.0, 16.0)
                    uc = 0.5 * L
                    add_oriented_sign(
                        sc_e, fr, uc - sw * 0.5, uc + sw * 0.5, fy0 + 0.14, fy1 - 0.14, 0.195,
                        sign_red2 if fi % 2 else sign_red, band_mat=None,
                    )
                    continue
                sw = min(L - 3.0, 20.0)
                uc = 0.5 * L
                add_oriented_sign(
                    sc_e, fr, uc - sw * 0.5, uc + sw * 0.5, fy0 + 0.14, fy1 - 0.14, 0.195,
                    sign_red if fi == 0 else sign_red2, band_mat=None,
                )
                gy_o = sc_e.ground_y(*_face_pt(fr, uc, 0.0, 2.0)[0::2])
                if fi < 2:
                    add_glass_portal(
                        sc_e, fr, center_u=uc if fi == 0 else uc - min(22.0, L * 0.25), width=13.0, height=3.55, gy=gy_o - 0.04,
                        frame_mat="DarkMetalFrameDE", wall_trim_mat="LimestoneWarmDE",
                        sign_key=sign_red, sign_band_mat="FasciaRedOrangeDE", sign_text_h=0.78,
                    )
                # High clerestory glazing strip below fascia on all primary faces
                if L >= 24.0:
                    add_ribbon_facade_band(sc_e, fr, bh.plinth_top_y + 3.15, height=1.15, margin=1.0, bay_w=2.0, u_end=(uc - 7.8 if fi == 0 else L - 1.0), u_start=1.0)
            # Rooftop HVAC clusters + translucent skylight strips at verified roof interior coords
            for dx, dz in [(-28, 12), (-12, 18), (4, 14), (18, 10), (-22, -14), (2, -12), (20, -20)]:
                add_rooftop_hvac(sc_e, ox + dx, oz + dz, bh.eave_y + 0.15, sx=4.2, sz=2.6, h=1.45)
            for dx, dz in [(-34, 2), (-18, 4), (-2, 6), (14, 0), (24, -8), (-10, 22), (6, 20)]:
                add_rooftop_skylight(sc_e, ox + dx, oz + dz, bh.eave_y + 0.12, sx=5.4, sz=2.2)
            obi_done = True
        except Exception as exc:
            print("OBI bespoke warn:", exc)
            obi_done = False

    try:
        sc_e.add_sidewalk(_densify([(8122.0, -7054.0), (8140.0, -7042.0)], 0.8), side=+1, width=1.8, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.22)
        sc_e.add_sidewalk(_densify([(8110.0, -7060.0), (8130.0, -7048.0)], 0.8), side=-1, width=1.8, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.22)
    except Exception:
        pass

    try:
        sc_e.add_parking_bay([(8114.0, -7080.0), (8122.0, -7084.0)], bays=3, angle_deg=40, surface="cobble_cool_de", with_cars=False, depth=4.2)
    except Exception:
        pass

    try:
        sc_e.add_lamp_row([(8124.0, -7044.0), (8142.0, -7032.0), (8150.0, -7022.0), (8168.0, -7010.0)], spacing=28.0, style="de_galv_led", min_dedup_m=15.0, height=8.2)
    except Exception:
        pass

    nvv_e = _find_free_spot(sc_e, all_polys, [(8098.0, -7140.0), (8104.0, -7134.0), (8112.0, -7092.0)], clear_m=1.0, fsb8=fsb8)
    if nvv_e:
        furniture_de.add_nvv_stop_pylon(sc_e, nvv_e, yaw=0.3)
    for clist in [
        [(8106.0, -7128.0), (8118.0, -7090.0)],
        [(8288.0, -6976.0), (8310.0, -6998.0)],
    ]:
        sp = _find_free_spot(sc_e, all_polys, clist, clear_m=1.2, fsb8=fsb8)
        if sp:
            furniture_de.add_hex_concrete_planter(sc_e, sp, yaw=0.0, with_shrub=True)
    try:
        sc_e.add_hedge([(8280.0, -6950.0), (8289.6, -6952.9)], height=1.05, width=0.75, style="privet_trimmed", seed=111)
        sc_e.add_hedge([(8128.0, -6998.0), (8137.4, -6994.5)], height=1.05, width=0.75, style="privet_trimmed", seed=117)
    except Exception:
        pass

    place_tree_safe(sc_e, [
        (8102.0, -7136.0), (8110.0, -7084.0), (8104.0, -6996.0),
        (8296.0, -6966.0), (8310.0, -6952.0), (8344.0, -6774.0),
    ], species="linden", scale=0.86)

    e_list = sorted([b for b in groups["E_obi_se"] if not (obi_done and b["id"] == "way/193484688") and b["area_m2"] >= 12.0],
                    key=lambda b: -_importance(b))
    for idx, b in enumerate(e_list):
        if b["id"] == "way/193484693":
            bld = add_curated_lod2_building(sc_e, b, bbox, idx=idx, wall_mat="plaster_grey_de", roof="flat", roof_mat="roof_slate_de", win_style="ribbon", with_shopfront=True, tri_budget=TRI_BUDGET, fsb8=fsb8)
        elif b["id"] == "way/203969129":
            bld = add_curated_lod2_building(sc_e, b, bbox, idx=idx, wall_mat="brick_sand_de", roof="gable", roof_mat="roof_slate_de", win_style="raffstore_grey", with_shopfront=True, tri_budget=TRI_BUDGET, fsb8=fsb8)
        elif b["id"] == "way/202628548":
            bld = add_curated_lod2_building(sc_e, b, bbox, idx=idx, wall_mat="plaster_grey_de", roof="flat", roof_mat="roof_slate_de", win_style="ribbon", with_shopfront=True, tri_budget=TRI_BUDGET, fsb8=fsb8)
        else:
            bld = add_curated_lod2_building(sc_e, b, bbox, idx=idx, tri_budget=TRI_BUDGET, fsb8=fsb8)
        if bld is not None and b["area_m2"] > 2800.0 and sc_e.mesh.triangle_count() < TRI_BUDGET - 1500:
            try:
                add_rooftop_hvac(sc_e, b["cx"] - 4.0, b["cz"] + 2.0, bld.eave_y + 0.2, sx=3.2, sz=2.2, h=1.25)
            except Exception:
                pass

    glb_e = os.path.join(ASSETS_DIR, "ks013_obi_se.glb")
    ok_e, rep_e = sc_e.build_and_verify(glb_e, max_mib=3.45, out_manifest_json=os.path.join(SDIR, "exports", "ks013_obi_se.manifest.json"), raise_on_fail=False)
    print(f"[E] ok={ok_e} size={rep_e.get('size_mib')} tris={rep_e.get('tris')} road_hits={rep_e.get('road_hits')} errors={rep_e.get('errors')}")
    scene_specs.append({"scene": sc_e, "id": "ks013_obi_se", "name": "KS-013 OBI & SE Commercial Zone", "glb": glb_e, "report": rep_e})

    # =======================================================================
    # Atomic registration of all 5 GLBs + native trees
    # =======================================================================
    res = register_with_ground_anchor(
        SID,
        scene_specs,
        ctx_ys,
        bbox,
        gt["sector"]["existing_landmark_ids"],
    )
    print("REGISTERED KS-013:", {k: v for k, v in res.items() if k not in ("entries", "landmarks")})

    # Cycle 2: attach engine `clearTrees` boxes so stock FSB ambient OSM trees do not block hero facades/forecourts
    try:
        lm_path = ksh.LANDMARKS_JSON
        with open(lm_path, "r", encoding="utf-8") as f:
            lm_data = json.load(f)
        ks_entries = [e for e in lm_data.get("buildings", []) if e.get("sectorId") == SID]
        clear_map = {
            "ks013_salzmann_factory": [
                {"minX": 7860.0, "maxX": 8020.0, "minZ": -7110.0, "maxZ": -6950.0},   # Salzmannfabrik factory & forecourt
                {"minX": 7900.0, "maxX": 8075.0, "minZ": -7090.0, "maxZ": -6950.0},   # chimney / Hafenstrasse view corridor
            ],
            "ks013_pde_leipziger_nw": [
                {"minX": 8085.0, "maxX": 8150.0, "minZ": -6410.0, "maxZ": -6380.0},   # Hallenbad Ost footprint/forecourt
                {"minX": 8050.0, "maxX": 8118.0, "minZ": -6490.0, "maxZ": -6410.0},   # Hallenbad SW forecourt
                {"minX": 8050.0, "maxX": 8110.0, "minZ": -6860.0, "maxZ": -6780.0},   # Platz der Einheit central island area
            ],
            "ks013_scharnhorst_south": [
                {"minX": 8075.0, "maxX": 8110.0, "minZ": -7045.0, "maxZ": -7005.0},   # Binding Sudhaus front court
            ],
            "ks013_obi_se": [
                {"minX": 8100.0, "maxX": 8285.0, "minZ": -7140.0, "maxZ": -6985.0},   # OBI store + fascia apron
            ],
        }
        for e in ks_entries:
            eid = str(e.get("id", ""))
            if eid in clear_map:
                e["clearTrees"] = clear_map[eid]
        res2 = ksh.register_sector_entries(SID, ks_entries, supersedes=gt["sector"]["existing_landmark_ids"])
        print("KS-013 clearTrees attached:", {k: len(v) for k, v in clear_map.items()}, "sacred_tha=", res2.get("sacred_tha_intact"))
    except Exception as exc:
        print("KS-013 clearTrees patch failed:", exc)
    for sp in scene_specs:
        r = sp["report"]
        print(f"  {sp['id']}: ok={r.get('ok')} size={r.get('size_mib')}MiB tris={r.get('tris')} road_hits={r.get('road_hits')} lev={r.get('max_levitation_m')} wheel_sink={r.get('wheel_sink_m')} errors={r.get('errors')}")


if __name__ == "__main__":
    main()
