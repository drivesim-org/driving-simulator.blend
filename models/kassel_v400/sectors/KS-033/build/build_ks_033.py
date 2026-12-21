#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-033 — Frankfurter Straße Nord (Tier 2, Südstadt) Cycle 1 Builder.

Splits KS-033 ([5100, 5800, -6000, -5450]) into 4 disjoint sub-block GLBs
(each <= 2.20 MiB) using mapkit + kassel_builder_kit:
  1. ks033_nw_quarter           — NW residential quarter + bespoke Markuskirche bell tower/spire
                                  & Auefeldschule Turnhalle, courtyards, trees, hedges, crosswalks.
  2. ks033_ne_institutional     — NE institutional & commercial corridor (Käthe-Richter-Haus,
                                  AWO complex, Ducati/Edeka/Aral shopfronts, north tram corridor).
  3. ks033_sw_residential       — SW dense Südstadt residential blocks along Heinrich-Heine-Str.
                                  & Tischbeinstraße, balconies, hedges, trees, benches.
  4. ks033_se_commercial_corridor — SE Frankfurter Straße tram/shopfront hero corridor:
                                  Heinrich-Heine-Straße/Universität tram stop (platforms, KVG
                                  glass shelters, NVV pylons), overhead catenary masts & wires,
                                  crosswalk, shopfronts (TEDi, FarmerTec, Asia-Imbiss), street trees.

Strictly ASCII / English (0 Cyrillic). Run via sector_pipeline.py --run.
"""
from __future__ import annotations

import math
import os
import random
import sys

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
for _p in (
    TOOLS_DIR,
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene, furniture_de
import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk

SECTOR_ID = "KS-033"
SDIR = ksh.sector_dir(SECTOR_ID)
ASSETS_DIR = ksh.ASSETS_DIR

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_sand_de", "brick_red_de", "stone_wall_de",
    "PlasterOchreDE", "PlasterRoseDE", "ConcreteLightDE",
]
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]
SHOP_NAMES = [
    "BACKEREI", "APOTHEKE", "OPTIK", "FRISEUR", "BLUMENHAUS",
    "KONDITOREI", "DROGERIE", "BUCHHANDLUNG", "CAFE", "MODEHAUS",
    "BANK", "RESTAURANT", "SPORT", "TEEHAUS", "EDEKA",
]


def _glb_path(eid: str) -> str:
    return os.path.join(ASSETS_DIR, "landmarks", f"{eid}.glb")


def _register_custom_mats(sc: MapScene) -> None:
    mb = sc.mat_bank
    for name, rgb, rough, metal, spec in [
        ("VerdigrisCopperDE", (0.16, 0.40, 0.33), 0.52, 0.18, 0.32),
        ("SandstoneTrimDE", (0.58, 0.47, 0.33), 0.82, 0.0, 0.20),
        ("ClockFaceDE", (0.82, 0.76, 0.54), 0.45, 0.10, 0.35),
        ("GoldFinialDE", (0.85, 0.66, 0.18), 0.28, 0.85, 0.55),
        ("WireDarkDE", (0.08, 0.08, 0.09), 0.55, 0.60, 0.30),
        ("TramRailSteelDE", (0.24, 0.26, 0.28), 0.38, 0.78, 0.45),
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        ("PlatformTactileDE", (0.86, 0.72, 0.12), 0.72, 0.0, 0.25),
        ("CatenaryWireSteelDE", (0.07, 0.075, 0.085), 0.48, 0.62, 0.32),
        ("CatenaryMastGreenDE", (0.16, 0.23, 0.18), 0.55, 0.42, 0.32),
        ("RM_ZebraWhiteDE", (0.90, 0.90, 0.88), 0.72, 0.0, 0.20),
    ]:
        mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def _poly_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def _poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _ensure_ccw(pts):
    if _poly_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def _clean_poly(pts, eps=0.25, max_pts=10):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    if len(cl) > max_pts:
        step = len(cl) / float(max_pts)
        cl = [cl[int(i * step)] for i in range(max_pts)]
    return cl


def _shrink_toward(pts, factor):
    cx, cz = _poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def _clip_pts_axis(pts, axis, bound, keep_ge):
    out = []
    n = len(pts)
    for i in range(n):
        p0 = pts[i]
        p1 = pts[(i + 1) % n]
        v0 = p0[axis] - bound
        v1 = p1[axis] - bound
        if not keep_ge:
            v0, v1 = -v0, -v1
        in0, in1 = v0 >= 0.0, v1 >= 0.0
        if in0:
            out.append(p0)
        if in0 != in1:
            t = v0 / (v0 - v1)
            out.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
    return out


def _clip_poly_sector(pts, xmin, xmax, zmin, zmax):
    cur = [(float(p[0]), float(p[1])) for p in pts]
    for axis, bound, keep_ge in ((0, xmin, True), (0, xmax, False), (1, zmin, True), (1, zmax, False)):
        if len(cur) < 3:
            return []
        cur = _clip_pts_axis(cur, axis, bound, keep_ge)
    return cur


def _has_asph_pad(sc, wx, wz, pad=0.5):
    fsb = sc.fsb
    try:
        return bool(fsb.has_asphalt_pad(wx, wz, pad=pad))
    except Exception:
        if sc.is_asphalt(wx, wz):
            return True
        if pad <= 0.0:
            return False
        for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad)):
            if sc.is_asphalt(wx + ox, wz + oz):
                return True
        return False


def _safe_footprint(sc, pts, min_area=20.0):
    """Clip to sector bbox, ensure footprint edges (+1.25m overhang pad) never touch GM_ASPHALT."""
    if len(pts) < 3:
        return None
    pts = _clip_poly_sector(pts, 5101.0, 5799.0, -5999.0, -5451.0)
    pts = _ensure_ccw(_clean_poly(pts))
    if len(pts) < 3 or abs(_poly_area(pts)) < min_area:
        return None
    if len(pts) > 10:
        pts = pts[:10]
    pad = 1.25
    for fac in (1.0, 0.98, 0.95, 0.92, 0.89, 0.86, 0.83, 0.80, 0.77, 0.74, 0.70, 0.66, 0.62, 0.58, 0.54):
        test = _shrink_toward(pts, fac)
        if abs(_poly_area(test)) < min_area:
            return None
        cx, cz = _poly_centroid(test)
        if _has_asph_pad(sc, cx, cz, pad=pad):
            continue
        ok = True
        for i in range(len(test)):
            a = test[i]
            b = test[(i + 1) % len(test)]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 0.9)))
            for k in range(ns + 1):
                t = k / float(ns)
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t
                if _has_asph_pad(sc, x, z, pad=pad):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            # Also verify the building's minimum-area OBB 3x3 collision-grid samples stay off asphalt
            best = None
            n = len(test)
            for i in range(n):
                dx = test[(i + 1) % n][0] - test[i][0]
                dz = test[(i + 1) % n][1] - test[i][1]
                L = math.hypot(dx, dz)
                if L < 1e-4:
                    continue
                ux_, uz_ = dx / L, dz / L
                vx_, vz_ = -uz_, ux_
                pu = [q[0] * ux_ + q[1] * uz_ for q in test]
                pv = [q[0] * vx_ + q[1] * vz_ for q in test]
                lu_ = max(pu) - min(pu)
                lv_ = max(pv) - min(pv)
                ar_ = lu_ * lv_
                if best is None or ar_ < best[0]:
                    uc_, vc_ = 0.5 * (min(pu) + max(pu)), 0.5 * (min(pv) + max(pv))
                    bxc_ = uc_ * ux_ + vc_ * vx_
                    bzc_ = uc_ * uz_ + vc_ * vz_
                    if lu_ >= lv_:
                        yaw_ = math.atan2(uz_, ux_)
                        best = (ar_, bxc_, bzc_, lu_, lv_, yaw_)
                    else:
                        yaw_ = math.atan2(vz_, vx_)
                        best = (ar_, bxc_, bzc_, lv_, lu_, yaw_)
            if best is not None:
                _, bx_, bz_, bL_, bW_, ya_ = best
                ca_, sa_ = math.cos(ya_), math.sin(ya_)
                obb_ok = True
                for su_ in (-0.42, 0.0, 0.42):
                    for sv_ in (-0.42, 0.0, 0.42):
                        qx_ = bx_ + su_ * bL_ * ca_ - sv_ * bW_ * sa_
                        qz_ = bz_ + su_ * bL_ * sa_ + sv_ * bW_ * ca_
                        if sc.is_asphalt(qx_, qz_):
                            obb_ok = False
                            break
                    if not obb_ok:
                        break
                if not obb_ok:
                    continue
            return test
    return None


def _add_oriented_bar(sc, wx, wy, wz, yaw, dx, dz, dy, mat):
    """Axis-aligned or yaw-rotated bar centered at world (wx,wy,wz)."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners = [
        (wx + lx * ca - lz * sa, wz + lx * sa + lz * ca)
        for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))
    ]
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    lb = [sc.to_local(cx_, ybot, cz_) for cx_, cz_ in corners]
    lt = [sc.to_local(cx_, ytop, cz_) for cx_, cz_ in corners]
    sc.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        sc.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)


def _add_world_box(sc, x0, x1, y0, y1, z0, z1, mat):
    lx0, ly0, lz0 = sc.to_local(x0, y0, z0)
    lx1, ly1, lz1 = sc.to_local(x1, y1, z1)
    pmin = (min(lx0, lx1), min(ly0, ly1), min(lz0, lz1))
    pmax = (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1))
    sc.mesh.add_box_world(pmin, pmax, mat)


def _add_box_local_rot(sc, cx, cy, cz, sx, sy, sz, yaw_rad, mat, uv_scale=None):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2l(lx, ly, lz):
        wx = cx + lx * c + lz * s
        wz = cz - lx * s + lz * c
        return sc.to_local(wx, cy + ly, wz)

    b0, b1, b2, b3 = w2l(-hx, -hy, -hz), w2l(hx, -hy, -hz), w2l(hx, -hy, hz), w2l(-hx, -hy, hz)
    t0, t1, t2, t3 = w2l(-hx, hy, -hz), w2l(hx, hy, -hz), w2l(hx, hy, hz), w2l(-hx, hy, hz)
    sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=uv_scale)


def _add_sloped_roof_pyramid(sc, cx, cy_base, cz, half_w, half_d, height, yaw_rad, mat):
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def pt(lx, ly, lz):
        wx = cx + lx * c + lz * s
        wz = cz - lx * s + lz * c
        return sc.to_local(wx, cy_base + ly, wz)

    b0, b1, b2, b3 = pt(-half_w, 0.0, -half_d), pt(half_w, 0.0, -half_d), pt(half_w, 0.0, half_d), pt(-half_w, 0.0, half_d)
    apex = pt(0.0, height, 0.0)
    sc.mesh.add_tri_world(b0, b1, apex, mat)
    sc.mesh.add_tri_world(b1, b2, apex, mat)
    sc.mesh.add_tri_world(b2, b3, apex, mat)
    sc.mesh.add_tri_world(b3, b0, apex, mat)


def _add_cylinder_world(sc, cx, cy, cz, y_bot, y_top, radius, mat, segs=8):
    lx, ly, lz = sc.to_local(cx, cy, cz)
    sc.mesh.add_cylinder_world(lx, ly, lz + (y_bot - cy), lz + (y_top - cy), radius, mat, segs=segs, cap_top=True)


# ---------------------------------------------------------------------------
# Lean 3D proud-framed German window emitter (~8-20 tris)
# ---------------------------------------------------------------------------

def _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style="simple", wall_mat="plaster_cream_de", y_ground_base=None):
    """3D proud-framed German window with glass pane, frame strips, sill, optional mullion/raffstore."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la, lb, lc, ld = sc.to_local(*pt(ua, ya, d)), sc.to_local(*pt(ub, ya, d)), sc.to_local(*pt(ub, yb, d)), sc.to_local(*pt(ua, yb, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        sc.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    if y_ground_base is not None:
        a_gl = sc.to_local(*pt(u0, y0, 0.025))
        b_in = sc.to_local(*pt(u0, y0, -0.06))
        c_in = sc.to_local(*pt(u0, y_ground_base, -0.06))
        d_in = sc.to_local(*pt(u0 + 0.05, y_ground_base, -0.06))
        sc.mesh.add_quad_auto_uv(a_gl, b_in, c_in, d_in, wall_mat)
    # Glass pane with cross-hatched window atlas UV region (meant to map onto THA7WindowAtlasDE)
    quad(u0, u1, y0, y1, 0.025, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.46, 0.94))
    if style == "simple":
        # Minimal 3D frame: top/bottom/sill bars only
        quad(u0 - 0.06, u1 + 0.06, y0 - 0.08, y0, 0.10, frame_mat)
        quad(u0, u1, y1, y1 + 0.07, 0.07, frame_mat)
        return
    fw, fd = 0.085, 0.07
    quad(u0, u0 + fw, y0, y1, fd, frame_mat)
    quad(u1 - fw, u1, y0, y1, fd, frame_mat)
    quad(u0, u1, y1 - fw, y1, fd, frame_mat)
    quad(u0, u1, y0, y0 + fw, fd, frame_mat)
    if style != "casement":
        um = uc
        quad(um - 0.032, um + 0.032, y0 + fw, y1 - fw, 0.06, frame_mat)
    if style == "raffstore":
        quad(u0 + fw, u1 - fw, y1 - wh * 0.26, y1 - fw, 0.045, "RedSteelDE")
        quad(u0 - 0.05, u1 + 0.05, y1 + 0.02, y1 + 0.16, fd + 0.02, "RedSteelDE")
    # Sill
    quad(u0 - 0.06, u1 + 0.06, y0 - 0.11, y0 - 0.08, 0.13, frame_mat)


def _build_fast_building(sc, bld, idx, block_id, corridor=False, hero_style=None):
    """Detailed 4-sided building matched to LoD2 height + OSM metadata under tight tri budget."""
    poly = bld.get("polygon_world") or []
    fp = _safe_footprint(sc, poly, min_area=20.0)
    if fp is None:
        return None
    if len(fp) > 10:
        fp = fp[:10]
    n_edges = len(fp)
    cx, cz = _poly_centroid(fp)
    h_total = max(4.2, float(bld.get("height_m") or 10.0))
    area = abs(_poly_area(fp))
    idx_rng = random.Random(idx * 137 + 11)
    btype = (bld.get("building_type") or "").lower()
    name = (bld.get("name") or "").strip()
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    shop_name = (bld.get("shop_name") or "").strip()

    # Materials & roof selection faithful to Südstadt Kassel
    if name == "Markuskirche" or "church" in btype:
        wall_mat, roof, roof_mat = "stone_wall_de", "gable", "roof_slate_de"
    elif hero_style == "school_hall":
        wall_mat, roof, roof_mat = "brick_sand_de", "gable", "roof_slate_de"
    elif hero_style == "institutional":
        wall_mat, roof, roof_mat = "plaster_cream_de", "flat", "concrete_conc"
    elif name == "Aral":
        wall_mat, roof, roof_mat = "plaster_cream_de", "flat", "roof_metal_de"
    elif "flat" in rshape or (h_total >= 15.0 and area > 180.0) or btype in ("commercial", "retail", "supermarket", "school"):
        wall_mat = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de", "ConcreteLightDE"][idx % 4]
        roof, roof_mat = "flat", ("roof_metal_de" if idx_rng.random() < 0.3 else "concrete_conc")
    elif "hip" in rshape and h_total < 18.0:
        wall_mat = WALL_MATS[(idx * 7 + 3) % len(WALL_MATS)]
        roof = "hip"
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol) else "roof_clay_de"
    else:
        wall_mat = WALL_MATS[(idx * 7 + 3) % len(WALL_MATS)]
        if btype in ("apartments", "residential", "yes") and idx % 4 == 0:
            wall_mat = ["plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "PlasterRoseDE"][idx % 4]
        if "flat" in rshape:
            roof, roof_mat = "flat", "concrete_conc"
        else:
            roof = "gable" if idx % 5 != 0 else "hip"
            roof_mat = "roof_clay_de" if idx % 4 != 0 else "roof_slate_de"
            if corridor and area < 520.0 and h_total < 15.0 and idx % 6 == 0:
                roof, roof_mat = "mansard", "roof_slate_de"

    if roof == "flat":
        roof_add = 0.55
        floor_h = 3.25 if h_total > 15 else 3.0
        floors = max(1, min(11, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.7, (h_total - 0.65 - roof_add) / floors)
    else:
        roof_add = min(3.2, max(1.6, min(18.0, area / max(1.0, n_edges * 4.0)) * 0.30))
        floor_h = 3.0 if h_total > 8 else 2.85
        floors = max(1, min(8, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.6, (h_total - 0.65 - roof_add) / floors)

    bld_h = sc.add_building(
        footprint_xz=fp,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=True,
        name=f"{block_id}_b{idx:03d}",
    )

    edge_lens = [(i, bld_h.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge

    is_commercial = btype in ("commercial", "retail", "mixed", "apartments", "yes", "service", "social_facility")
    has_shop = bool(shop_name) or (corridor and floors >= 2 and edge_lens[0][1] >= 8.5 and h_total >= 8.0 and is_commercial and "church" not in btype)
    if has_shop:
        sn = shop_name[:22] if shop_name else SHOP_NAMES[(idx * 5 + 2) % len(SHOP_NAMES)]
        try:
            bld_h.add_shopfront(
                str(main_edge), ground_h=min(3.45, floor_h * 1.05), sign_text=sn,
                awning_color=(112 + (idx * 23) % 70, 34 + (idx * 11) % 40, 34) if idx % 3 == 0 else None,
                frame_mat="DarkMetalFrameDE", margin_ratio=0.08,
            )
        except Exception:
            has_shop = False

    # 3D proud-framed windows on ALL 4 facades (zero blank walls)
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    for ei in range(n_edges):
        fr = bld_h.faces[str(ei)]
        L = fr["L"]
        if L < 4.6:
            continue
        is_main = ei == main_edge
        u_off = 0.95
        usable = max(1.0, L - 2.0 * u_off)
        bay_w = 4.8 if is_main else 5.8
        nb = max(1, min(6, int(round(usable / bay_w))))
        start_fl = 1 if (has_shop and is_main) else 0
        if floors <= start_fl:
            continue
        ww = min(1.48 if is_main else 1.30, bay_w * 0.45)
        wh = min(1.50, floor_h - 1.08)
        if wh < 0.7:
            continue
        wstyle = "raffstore" if (is_main and idx % 4 == 0) else ("casement" if is_main else "simple")
        for fl in range(start_fl, floors):
            fl_y0 = bld_h.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + 0.86
            if wy0 + wh > bld_h.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.35, bld_h.eave_y - 0.22 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style=wstyle, wall_mat=wall_mat, y_ground_base=bld_h.y_base + 0.15)

    # Entry portal on secondary facade for non-shop buildings
    if (not has_shop) and floors >= 2 and edge_lens[1][1] >= 7.0:
        try:
            bld_h.add_entry_door(
                str(second_edge), center_u=bld_h.faces[str(second_edge)]["L"] * 0.5,
                width=1.1, height=2.15, frame_mat="DarkMetalFrameDE",
                door_mat="plinth_dark_de", with_canopy=True,
            )
        except Exception:
            pass

    # Lightweight 3D balconies on ~1/4 residential buildings
    if floors >= 3 and floors <= 7 and area >= 150 and idx % 4 == 1 and "church" not in btype:
        fr_m = bld_h.faces[str(main_edge)]
        yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
        L_m = fr_m["L"]
        for fl in range(1, min(floors, 5)):
            wy_b = bld_h.plinth_top_y + fl * floor_h
            for uc in (L_m * 0.33, L_m * 0.67):
                wx_b = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 0.55
                wz_b = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 0.55
                _add_oriented_bar(sc, wx_b, wy_b - 0.08, wz_b, yaw_f, 2.1, 1.05, 0.14, "concrete_conc")
                wx_r = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 1.02
                wz_r = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 1.02
                _add_oriented_bar(sc, wx_r, wy_b + 0.88, wz_r, yaw_f, 2.1, 0.06, 0.85, "GalvSteelDE")

    # Roof clutter: HVAC on flat roofs, chimney on gable/hip
    roof_top = bld_h.eave_y + (0.16 if roof == "flat" else max(0.8, roof_add))
    if roof == "flat" and area > 120 and idx % 3 == 0 and not sc.is_asphalt(cx, cz):
        _add_world_box(sc, cx - 1.4, cx + 1.4, roof_top, roof_top + 1.4, cz - 1.1, cz + 1.1, "plaster_grey_de")
    elif roof in ("gable", "hip") and idx % 3 == 0 and not sc.is_asphalt(cx, cz):
        _add_world_box(sc, cx - 0.35, cx + 0.35, bld_h.eave_y + roof_add * 0.2, bld_h.eave_y + roof_add + 0.7, cz - 0.35, cz + 0.35, "brick_red_de")
    return bld_h


# ---------------------------------------------------------------------------
# Safe street / prop / tree helpers
# ---------------------------------------------------------------------------

def _in_sector(wx, wz, margin=1.0):
    return (5100.0 + margin < wx < 5800.0 - margin and -6000.0 + margin < wz < -5450.0 - margin)


def _mg_y(sc, wx, wz):
    fsb = sc.fsb
    try:
        y = float(fsb.surface_y(wx, wz, mode="max_ground"))
        if math.isfinite(y):
            return y
    except Exception:
        pass
    return float(fsb.hgt_at(wx, wz))


def _min_mg(sc, wx, wz, r=0.5):
    ys = [_mg_y(sc, wx, wz)]
    for k in range(8):
        a = math.tau * k / 8.0
        ys.append(_mg_y(sc, wx + math.cos(a) * r, wz + math.sin(a) * r))
    return min(ys)


def _prop_base_y(sc, wx, wz, half_l, half_w, yaw_deg=0.0):
    r = math.radians(yaw_deg)
    ca, sa = math.cos(r), math.sin(r)
    xs = [0.0] if half_l <= 0.01 else [-half_l, 0.0, half_l]
    zs = [0.0] if half_w <= 0.01 else [-half_w, 0.0, half_w]
    ys = []
    for lx in xs:
        for lz in zs:
            ys.append(_mg_y(sc, wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    return min(ys) - 0.22


def _is_ok_xy(sc, wx, wz, pad=0.4):
    if not _in_sector(wx, wz, 1.0):
        return False
    return not _has_asph_pad(sc, wx, wz, pad=pad)


def _clear_xy(sc, wx, wz, pad=0.4, foot=0.0, margin=1.0):
    if not _in_sector(wx, wz, margin):
        return False
    if _has_asph_pad(sc, wx, wz, pad=pad):
        return False
    if foot > 0.0:
        for k in range(8):
            a = math.tau * k / 8.0
            if _has_asph_pad(sc, wx + math.cos(a) * foot, wz + math.sin(a) * foot, pad=pad):
                return False
    return True


def _safe_spot(sc, wx, wz, pad=0.5, foot=0.0, max_r=10.0, margin=1.5):
    if _clear_xy(sc, wx, wz, pad=pad, foot=foot, margin=margin):
        return (wx, wz)
    for r in (1.2, 2.0, 3.0, 4.2, 5.5, 7.0, 8.5, max_r):
        for k in range(12):
            a = math.tau * k / 12.0
            tx, tz = wx + r * math.cos(a), wz + r * math.sin(a)
            if _clear_xy(sc, tx, tz, pad=pad, foot=foot, margin=margin):
                return (tx, tz)
    return None


def _safe_add_tree(sc, pts):
    for tx, tz, sp, tsc, tyaw in pts:
        sp_pt = _safe_spot(sc, tx, tz, pad=0.8, foot=0.0, max_r=6.0, margin=2.0)
        if sp_pt is not None and not sc.is_asphalt(sp_pt[0], sp_pt[1]):
            sc.add_tree(sp_pt, species=sp, scale=tsc, yaw_deg=tyaw)


def _add_hedge_custom(sc, pts_xz, height=1.10, width=0.80, seed=42):
    """Grounded organic alpha-MASK hedge: buried core boxes + leaf cards with buried bottom corners."""
    runs = []
    cur = []
    pad = 0.30
    foot = width * 0.5 + 0.50
    for i in range(len(pts_xz) - 1):
        ax, az = pts_xz[i]
        bx, bz = pts_xz[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(2, int(math.ceil(L / 0.55)))
        for k in range(n + 1):
            t = k / float(n)
            x = ax + (bx - ax) * t
            z = az + (bz - az) * t
            if _clear_xy(sc, x, z, pad=pad, foot=foot, margin=2.0):
                cur.append((x, z))
            else:
                if len(cur) >= 2:
                    runs.append(cur)
                cur = []
    if len(cur) >= 2:
        runs.append(cur)
    rng = random.Random(int(seed))
    for run in runs[:3]:
        samples = [run[0]]
        for pt_ in run[1:]:
            if math.hypot(pt_[0] - samples[-1][0], pt_[1] - samples[-1][1]) >= 0.5:
                samples.append(pt_)
        if len(samples) < 2:
            continue
        for wx, wz in samples:
            gy = _mg_y(sc, wx, wz)
            hw = width * 0.30
            _add_world_box(sc, wx - hw, wx + hw, gy - 0.60, gy + height * 0.56, wz - hw, wz + hw, "BotanicalLeafDarkDE")
            for k in range(3):
                ang = rng.uniform(0.0, math.pi)
                dx_, dz_ = math.cos(ang), math.sin(ang)
                hw2 = width * rng.uniform(0.52, 0.72)
                yb = gy - 0.40
                yt = gy + height * rng.uniform(0.88, 1.10)
                cx_ = wx + rng.uniform(-0.08, 0.08)
                cz_ = wz + rng.uniform(-0.08, 0.08)
                p0 = (cx_ - dx_ * hw2, yb, cz_ - dz_ * hw2)
                p1 = (cx_ + dx_ * hw2, yb, cz_ + dz_ * hw2)
                p2 = (cx_ + dx_ * hw2 * 0.82, yt, cz_ + dz_ * hw2 * 0.82)
                p3 = (cx_ - dx_ * hw2 * 0.82, yt, cz_ - dz_ * hw2 * 0.82)
                lp = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
                mat = "BotanicalLeafMaskDE" if k != 1 else "BotanicalLeafDarkDE"
                idxs = [sc.mesh.add_vert(*q) for q in lp]
                sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
                idxs2 = [sc.mesh.add_vert(*q) for q in (lp[1], lp[0], lp[3], lp[2])]
                sc.mesh.add_face(idxs2, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def _safe_hedge(sc, hpts, seed, height=1.15, width=0.80):
    _add_hedge_custom(sc, hpts, height=height, width=width, seed=seed)


def _safe_planter(sc, pts):
    for i, (px, pz) in enumerate(pts):
        p = _safe_spot(sc, px, pz, pad=0.35, foot=1.05, max_r=10.0, margin=2.0)
        if p is not None:
            by = _prop_base_y(sc, p[0], p[1], 0.85, 0.85)
            furniture_de.add_hex_concrete_planter(sc, p, yaw=0.0, base_y=by, with_shrub=True, seed=int(abs(px)) % 97 + i)


def _safe_bench(sc, pts):
    for bx, bz, byaw in pts:
        p = _safe_spot(sc, bx, bz, pad=0.30, foot=1.10, max_r=10.0, margin=2.0)
        if p is not None:
            by = _prop_base_y(sc, p[0], p[1], 0.95, 0.35, byaw)
            furniture_de.add_german_park_bench(sc, p, yaw=math.radians(byaw), base_y=by, length=1.8)


def _safe_bollard(sc, pts):
    for bx, bz in pts:
        p = _safe_spot(sc, bx, bz, pad=0.22, foot=0.25, max_r=6.0, margin=1.5)
        if p is not None:
            by = _prop_base_y(sc, p[0], p[1], 0.14, 0.14, 0.0)
            furniture_de.add_stvo_bollard(sc, p, yaw=0.0, base_y=by, style="drop_post")


def _safe_pylon(sc, pts):
    for px, pz, pyaw in pts:
        p = _safe_spot(sc, px, pz, pad=0.28, foot=0.48, max_r=8.0, margin=1.8)
        if p is not None:
            by = _prop_base_y(sc, p[0], p[1], 0.30, 0.22, pyaw)
            furniture_de.add_nvv_stop_pylon(sc, p, yaw=math.radians(pyaw), base_y=by)


def _safe_postbox(sc, px, pz, yaw_deg=0.0):
    p = _safe_spot(sc, px, pz, pad=0.30, foot=0.42, max_r=8.0, margin=1.8)
    if p is not None:
        by = _prop_base_y(sc, p[0], p[1], 0.34, 0.28, yaw_deg)
        furniture_de.add_deutsche_post_box(sc, p, yaw=math.radians(yaw_deg), base_y=by)


def _safe_recycling(sc, px, pz, yaw_deg=0.0):
    p = _safe_spot(sc, px, pz, pad=0.35, foot=2.05, max_r=10.0, margin=2.0)
    if p is not None:
        r = math.radians(yaw_deg)
        ca, sa = math.cos(r), math.sin(r)
        ys = []
        for lx in (-1.95, 0.0, 1.95):
            for lz in (-0.85, 0.0, 0.85):
                ys.append(_mg_y(sc, p[0] + lx * ca - lz * sa, p[1] + lx * sa + lz * ca))
        by = min(ys) - 0.24
        furniture_de.add_glass_recycling_bank(sc, p, yaw=r, base_y=by)


def _add_lamp_custom(sc, wx, wz, gy, height=8.2, arm_yaw=0.0):
    lx, ly = sc.to_local(wx, gy, wz)[0], sc.to_local(wx, gy, wz)[1]
    z_bot = gy - 0.50 - sc.anchor_y
    sc.mesh.add_cylinder_world(lx, ly, z_bot, gy + 0.30 - sc.anchor_y, 0.125, "plinth_dark_de", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, z_bot, gy + height - sc.anchor_y, 0.062, "GalvSteelDE", segs=8, cap_top=True)
    ca, sa = math.cos(arm_yaw), math.sin(arm_yaw)
    _add_box_local_rot(sc, wx + ca * 0.80, gy + height - 0.04, wz + sa * 0.80, 1.72, 0.075, 0.075, -arm_yaw, "GalvSteelDE")
    _add_box_local_rot(sc, wx + ca * 1.55, gy + height - 0.04, wz + sa * 1.55, 0.64, 0.20, 0.28, -arm_yaw, "plinth_dark_de")
    _add_box_local_rot(sc, wx + ca * 1.55, gy + height - 0.155, wz + sa * 1.55, 0.46, 0.05, 0.20, -arm_yaw, "SpandrelPanelDE")


def _safe_lamps(sc, pts, spacing=42.0, height=8.0):
    for i, (px, pz) in enumerate(pts):
        p = _safe_spot(sc, px, pz, pad=0.55, foot=0.35, max_r=8.0, margin=2.0)
        if p is None:
            continue
        wx, wz = p
        try:
            if not sc.register_lamp(wx, wz, min_dedup_m=16.0):
                continue
        except Exception:
            pass
        gy = _min_mg(sc, wx, wz, r=0.45)
        arm_yaw = math.radians((i * 73 + 17) % 360)
        _add_lamp_custom(sc, wx, wz, gy, height=height, arm_yaw=arm_yaw)


def _add_shelter_custom(sc, sx, sz, yaw_deg=0.0, bays=2):
    r = math.radians(yaw_deg)
    ca, sa = math.cos(r), math.sin(r)
    L = bays * 2.60
    D = 1.62

    def pt(u, v):
        return (sx + u * ca + v * sa, sz - u * sa + v * ca)

    def foot_ok(cx0, cz0):
        for u in (-L * 0.5 - 0.20, -L * 0.25, 0.0, L * 0.25, L * 0.5 + 0.20):
            for v in (-D * 0.5 - 0.16, 0.0, D * 0.5 + 0.16):
                x = cx0 + u * ca + v * sa
                z = cz0 - u * sa + v * ca
                if not _clear_xy(sc, x, z, pad=0.30, foot=0.15, margin=0.8):
                    return False
        return True

    if not foot_ok(sx, sz):
        found = None
        for rad in (1.5, 2.5, 3.6, 4.8, 6.2, 8.0, 10.0, 12.0):
            for k in range(12):
                a = math.tau * k / 12.0
                tx, tz = sx + rad * math.cos(a), sz + rad * math.sin(a)
                if foot_ok(tx, tz):
                    found = (tx, tz)
                    break
            if found is not None:
                break
        if found is None:
            return False
        sx, sz = found

    # min/max ground over footprint corners and grid
    ys = []
    for u in (-L * 0.5, -L * 0.25, 0.0, L * 0.25, L * 0.5):
        for v in (-D * 0.5, 0.0, D * 0.5):
            x = sx + u * ca + v * sa
            z = sz - u * sa + v * ca
            ys.append(_mg_y(sc, x, z))
    gmin = min(ys) - 0.50
    gtop = _mg_y(sc, sx, sz)

    post_u = [-L * 0.5 + 0.12, L * 0.5 - 0.12]
    if bays >= 2:
        post_u.insert(1, 0.0)
    for pu in post_u:
        for pv in (-D * 0.5 + 0.08, D * 0.5 - 0.08):
            pxw, pzw = pt(pu, pv)
            lx, ly = sc.to_local(pxw, gmin, pzw)[0], sc.to_local(pxw, gmin, pzw)[1]
            sc.mesh.add_cylinder_world(lx, ly, gmin - sc.anchor_y, gtop + 2.52 - sc.anchor_y, 0.05, "DarkMetalFrameDE", segs=8, cap_top=True)
        pxw, pzw = pt(pu, 0.0)
        _add_box_local_rot(sc, pxw, gtop + 2.50, pzw, 0.08, 0.08, D - 0.12, r, "DarkMetalFrameDE")
    # Roof slab (two-tone: dark frame + galvanized top cap)
    _add_box_local_rot(sc, sx, gtop + 2.61, sz, L + 0.40, 0.10, D + 0.40, r, "DarkMetalFrameDE")
    _add_box_local_rot(sc, sx, gtop + 2.67, sz, L + 0.20, 0.04, D + 0.22, r, "GalvSteelDE")
    # Back glass panels
    pane_w = (L - 0.30) / float(bays)
    for bi in range(bays):
        uc = -L * 0.5 + 0.15 + pane_w * (bi + 0.5)
        pxw, pzw = pt(uc, D * 0.5 - 0.12)
        _add_box_local_rot(sc, pxw, gtop + 1.40, pzw, pane_w - 0.06, 2.05, 0.035, r, "BusShelterGlassDE")
    # End glass screen on upwind (-X) side
    pxw, pzw = pt(-L * 0.5 + 0.10, 0.0)
    _add_box_local_rot(sc, pxw, gtop + 1.40, pzw, 0.035, 2.05, D - 0.30, r, "BusShelterGlassDE")
    # Bench inside + legs + side info panel
    bx, bz = pt(0.0, D * 0.5 - 0.55)
    _add_box_local_rot(sc, bx, gtop + 0.47, bz, L - 1.3, 0.06, 0.36, r, "GalvSteelDE")
    for lu in (-L * 0.5 + 0.75, L * 0.5 - 0.75):
        lxw, lzw = pt(lu, D * 0.5 - 0.55)
        _add_box_local_rot(sc, lxw, gtop + 0.22, lzw, 0.07, 0.46, 0.32, r, "DarkMetalFrameDE")
    ix, iz = pt(L * 0.5 - 0.62, D * 0.5 - 0.11)
    _add_box_local_rot(sc, ix, gtop + 1.55, iz, 0.48, 0.92, 0.10, r, "DarkMetalFrameDE")
    _add_box_local_rot(sc, ix, gtop + 1.55, iz, 0.38, 0.80, 0.12, r, "GalvSteelDE")
    try:
        sc.register_collision_box(
            f"{sc.name}_shelter_{len(sc.collision_boxes)}", "bus_shelter",
            sx, sz, L + 0.3, D + 0.3, yaw_deg, gmin, 2.75,
        )
    except Exception:
        pass
    return True


def _safe_shelter(sc, sx, sz, yaw_deg, bays=2):
    _add_shelter_custom(sc, sx, sz, yaw_deg=yaw_deg, bays=bays)


def _add_zebra(sc, p0, p1, width=3.2):
    """Flush RM_ZebraWhiteDE zebra stripes (+0.018 m) only where the full stripe rectangle lies on asphalt."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.0:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    bar_w, gap = 0.50, 0.50
    margin = max(0.25, (L - 5.0) * 0.12)
    usable = L - 2.0 * margin
    n_bars = max(3, int(usable / (bar_w + gap)))
    pitch = usable / n_bars
    nv = max(2, int(math.ceil(width / 1.2)))
    for b in range(n_bars):
        u_c = margin + (b + 0.5) * pitch
        u0 = u_c - bar_w * 0.5
        u1 = u_c + bar_w * 0.5
        for vi in range(nv):
            va = -width * 0.5 + width * vi / nv
            vb = -width * 0.5 + width * (vi + 1) / nv
            corners = [
                (x0 + ux * u0 + vx * va, z0 + uz * u0 + vz * va),
                (x0 + ux * u0 + vx * vb, z0 + uz * u0 + vz * vb),
                (x0 + ux * u1 + vx * vb, z0 + uz * u1 + vz * vb),
                (x0 + ux * u1 + vx * va, z0 + uz * u1 + vz * va),
            ]
            mid = (0.5 * (corners[0][0] + corners[2][0]), 0.5 * (corners[0][1] + corners[2][1]))
            if not all(sc.is_asphalt(qx, qz) for qx, qz in corners + [mid]):
                continue
            loc = [sc.to_local(qx, sc.road_y(qx, qz) + 0.018, qz) for qx, qz in corners]
            e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1])
            e2 = (loc[3][0] - loc[0][0], loc[3][1] - loc[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                loc = [loc[0], loc[3], loc[2], loc[1]]
            idxs = [sc.mesh.add_vert(*q) for q in loc]
            sc.mesh.add_face(idxs, "RM_ZebraWhiteDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def _safe_crosswalk(sc, p0, p1, width=3.0):
    _add_zebra(sc, p0, p1, width=width)


def _add_catenary_corridor(sc, corridor_pts, side_offset_x=4.5, wire_h=6.1):
    """Catenary masts clear of asphalt along tram corridor + overhead contact wires."""
    nodes = []
    for ci, (cx, cz) in enumerate(corridor_pts):
        placed = False
        for k, (dx, dz) in enumerate((
            (-side_offset_x, 0.0), (side_offset_x, 0.0),
            (-side_offset_x, 2.2), (side_offset_x, -2.2),
            (-side_offset_x - 1.8, 1.8), (side_offset_x + 1.8, -1.8),
            (0.0, -side_offset_x), (0.0, side_offset_x),
            (-side_offset_x - 2.6, 3.8), (side_offset_x + 2.6, -3.8),
            (-side_offset_x - 4.0, 0.5), (side_offset_x + 4.0, -0.5),
        )):
            mx, mz = cx + dx, cz + dz
            if _clear_xy(sc, mx, mz, pad=0.55, foot=0.40, margin=2.0):
                my = _mg_y(sc, mx, mz)
                lx, ly = sc.to_local(mx, my, mz)[0], sc.to_local(mx, my, mz)[1]
                sc.mesh.add_cylinder_world(lx, ly, my - 0.90 - sc.anchor_y, my + 0.35 - sc.anchor_y, 0.22, "concrete_conc", segs=8, cap_top=True)
                sc.mesh.add_cylinder_world(lx, ly, my - 0.40 - sc.anchor_y, my + 8.5 - sc.anchor_y, 0.10, "CatenaryMastGreenDE", segs=10, cap_top=True)
                arm_yaw = math.atan2(cz - mz, cx - mx)
                _add_box_local_rot(sc, (mx + cx) * 0.5, my + 8.0, (mz + cz) * 0.5, 4.0, 0.07, 0.07, -arm_yaw, "CatenaryWireSteelDE")
                _add_box_local_rot(sc, (mx + cx) * 0.5, my + 7.1, (mz + cz) * 0.5, 3.6, 0.05, 0.05, -arm_yaw, "CatenaryWireSteelDE")
                nodes.append((cx, sc.ground_y(cx, cz) + wire_h, cz))
                placed = True
                break
        if not placed:
            nodes.append((cx, sc.ground_y(cx, cz) + wire_h, cz))
    for i in range(len(nodes) - 1):
        ax, ay, az = nodes[i]
        bx, by, bz = nodes[i + 1]
        w0 = sc.to_local(ax, ay, az)
        w1 = sc.to_local(bx, by, bz)
        sc.mesh.add_quad_auto_uv(
            (w0[0], w0[1] - 0.025, w0[2]), (w1[0], w1[1] - 0.025, w1[2]),
            (w1[0], w1[1] + 0.025, w1[2]), (w0[0], w0[1] + 0.025, w0[2]),
            "CatenaryWireSteelDE",
        )


def _add_markuskirche_hero(sc):
    """Bespoke Markuskirche bell tower, sandstone quoins, clock faces & verdigris spire at (5253, -5662)."""
    tx, tz = 5244.5, -5668.5
    if sc.is_asphalt(tx, tz):
        return
    ty = _mg_y(sc, tx, tz)
    tyaw = math.radians(24.0)
    # Stone tower shaft (4.6m x 4.6m, 18.5m tall, buried 0.9 m)
    _add_box_local_rot(sc, tx, ty + 8.45, tz, 4.6, 19.3, 4.6, tyaw, "stone_wall_de", uv_scale=0.35)
    _add_box_local_rot(sc, tx, ty + 17.8, tz, 5.1, 0.55, 5.1, tyaw, "SandstoneTrimDE", uv_scale=0.4)
    _add_box_local_rot(sc, tx, ty + 12.2, tz, 4.85, 0.35, 4.85, tyaw, "SandstoneTrimDE", uv_scale=0.4)
    # Clock faces on 4 sides
    for yaw_off, ox, oz in ((0.0, 0.0, 2.36), (math.pi / 2, 2.36, 0.0), (math.pi, 0.0, -2.36), (-math.pi / 2, -2.36, 0.0)):
        c, s = math.cos(tyaw + yaw_off), math.sin(tyaw + yaw_off)
        fx = tx + ox * c + oz * s
        fz = tz - ox * s + oz * c
        _add_box_local_rot(sc, fx, ty + 15.2, fz, 1.35, 1.35, 0.14, tyaw + yaw_off, "ClockFaceDE", uv_scale=0.5)
    # Belfry louvered section, cornice & verdigris spire
    _add_box_local_rot(sc, tx, ty + 19.6, tz, 4.0, 2.2, 4.0, tyaw, "stone_wall_de", uv_scale=0.4)
    _add_box_local_rot(sc, tx, ty + 20.85, tz, 4.4, 0.35, 4.4, tyaw, "SandstoneTrimDE", uv_scale=0.4)
    _add_sloped_roof_pyramid(sc, tx, ty + 21.05, tz, 2.05, 2.05, 8.8, tyaw, "VerdigrisCopperDE")
    # Gold cross finial
    _add_cylinder_world(sc, tx, ty, tz, 29.5, 32.2, 0.07, "GoldFinialDE", segs=6)
    _add_box_local_rot(sc, tx, ty + 31.6, tz, 1.15, 0.12, 0.12, tyaw, "GoldFinialDE")
    sc.register_collision_box("ks033_markuskirche_tower", "structure", tx, tz, 4.6, 4.6, 24.0, ty, 32.0)
    # Kirchplatz trees & benches
    _safe_add_tree(sc, [
        (5232.0, -5655.0, "linden", 1.05, 20.0),
        (5236.0, -5673.0, "linden", 0.95, 95.0),
        (5248.0, -5677.0, "linden", 1.10, 170.0),
        (5268.0, -5663.0, "linden", 1.00, 250.0),
    ])
    _safe_bench(sc, [(5238.0, -5661.5, 30.0), (5250.0, -5675.0, 145.0)])


# ---------------------------------------------------------------------------
# Sub-block street design
# ---------------------------------------------------------------------------

def _details_nw(sc):
    _add_markuskirche_hero(sc)
    _safe_add_tree(sc, [
        (5185.0, -5635.0, "linden", 1.05, 15.0),
        (5215.0, -5618.0, "linden", 0.95, 85.0),
        (5240.0, -5600.0, "linden", 1.10, 155.0),
        (5285.0, -5595.0, "linden", 1.00, 225.0),
        (5312.0, -5635.0, "oak", 1.15, 45.0),
        (5330.0, -5675.0, "linden", 0.98, 120.0),
        (5302.0, -5712.0, "birch", 1.05, 195.0),
        (5255.0, -5730.0, "linden", 1.02, 270.0),
        (5205.0, -5765.0, "linden", 1.08, 330.0),
        (5165.0, -5730.0, "oak", 1.12, 60.0),
    ])
    _safe_hedge(sc, [(5325.0, -5605.0), (5342.0, -5609.0), (5358.0, -5614.0)], seed=41)
    _safe_hedge(sc, [(5200.0, -5688.0), (5216.0, -5682.0), (5230.0, -5678.0)], seed=42)
    _safe_planter(sc, [(5295.0, -5658.0), (5310.0, -5670.0), (5280.0, -5685.0)])
    _safe_bench(sc, [(5268.0, -5670.0, 120.0), (5292.0, -5662.0, -30.0)])
    _safe_bollard(sc, [(5240.0, -5676.0), (5262.0, -5669.0)])
    _safe_lamps(sc, [(5265.0, -5615.0), (5310.0, -5655.0), (5290.0, -5705.0), (5235.0, -5745.0), (5175.0, -5695.0)], spacing=45.0)
    _safe_crosswalk(sc, (5252.1, -5626.5), (5247.9, -5617.5), width=3.2)
    _safe_crosswalk(sc, (5164.3, -5700.7), (5167.7, -5691.3), width=3.2)


def _details_ne(sc):
    _safe_add_tree(sc, [
        (5492.0, -5475.0, "linden", 1.08, 20.0),
        (5545.0, -5498.0, "linden", 1.00, 75.0),
        (5582.0, -5545.0, "linden", 1.12, 140.0),
        (5600.0, -5610.0, "linden", 0.98, 210.0),
        (5648.0, -5598.0, "linden", 1.04, 280.0),
        (5678.0, -5635.0, "linden", 1.02, 35.0),
        (5695.0, -5565.0, "oak", 1.15, 105.0),
        (5715.0, -5520.0, "linden", 1.00, 175.0),
        (5625.0, -5520.0, "linden", 0.95, 245.0),
        (5558.0, -5575.0, "birch", 1.05, 315.0),
        (5505.0, -5640.0, "linden", 1.00, 55.0),
        (5572.0, -5655.0, "linden", 1.06, 125.0),
    ])
    _safe_hedge(sc, [(5500.0, -5625.0), (5518.0, -5620.0), (5535.0, -5614.0)], seed=51)
    _safe_hedge(sc, [(5562.0, -5692.0), (5578.0, -5688.0)], seed=52)
    _safe_planter(sc, [(5585.0, -5612.0), (5628.0, -5625.0), (5660.0, -5602.0), (5698.0, -5618.0)])
    _safe_bench(sc, [(5562.0, -5648.0, 30.0), (5682.0, -5618.0, -60.0)])
    _safe_bollard(sc, [(5635.0, -5765.0), (5652.0, -5775.0), (5668.0, -5782.0), (5700.0, -5672.0), (5712.0, -5678.0)])
    _safe_pylon(sc, [(5692.0, -5684.0, -65.0), (5705.0, -5660.0, 115.0)])
    _safe_lamps(sc, [(5515.0, -5520.0), (5560.0, -5585.0), (5638.0, -5605.0), (5688.0, -5595.0), (5702.0, -5645.0)], spacing=42.0, height=8.2)
    _add_catenary_corridor(sc, [
        (5628.0, -5462.0), (5652.0, -5524.0), (5678.0, -5595.0), (5698.0, -5645.0), (5714.0, -5672.0),
    ], side_offset_x=4.8, wire_h=6.2)
    _safe_shelter(sc, 5682.0, -5712.0, -55.0, bays=2)
    _safe_crosswalk(sc, (5656.3, -5534.8), (5653.7, -5525.2), width=3.2)
    _safe_crosswalk(sc, (5689.2, -5645.0), (5694.8, -5643.0), width=3.0)
    _safe_postbox(sc, 5602.0, -5608.0, 20.0)


def _details_sw(sc):
    _safe_add_tree(sc, [
        (5135.0, -5760.0, "linden", 1.05, 15.0),
        (5162.0, -5798.0, "oak", 1.15, 85.0),
        (5198.0, -5772.0, "linden", 1.00, 155.0),
        (5235.0, -5815.0, "birch", 1.05, 225.0),
        (5278.0, -5785.0, "linden", 1.08, 295.0),
        (5315.0, -5825.0, "linden", 0.98, 45.0),
        (5352.0, -5865.0, "oak", 1.12, 115.0),
        (5385.0, -5895.0, "linden", 1.05, 185.0),
        (5425.0, -5855.0, "linden", 1.02, 255.0),
        (5185.0, -5850.0, "linden", 1.06, 325.0),
        (5148.0, -5892.0, "birch", 1.00, 65.0),
        (5222.0, -5892.0, "linden", 1.08, 135.0),
        (5288.0, -5862.0, "linden", 1.02, 205.0),
        (5342.0, -5912.0, "oak", 1.10, 275.0),
        (5405.0, -5925.0, "linden", 1.00, 345.0),
        (5168.0, -5940.0, "linden", 1.04, 80.0),
    ])
    _safe_hedge(sc, [(5150.0, -5785.0), (5168.0, -5780.0), (5185.0, -5774.0)], seed=61)
    _safe_hedge(sc, [(5245.0, -5830.0), (5262.0, -5824.0), (5278.0, -5818.0)], seed=62)
    _safe_hedge(sc, [(5320.0, -5880.0), (5336.0, -5874.0)], seed=63)
    _safe_hedge(sc, [(5192.0, -5905.0), (5210.0, -5898.0)], seed=64)
    _safe_planter(sc, [(5215.0, -5800.0), (5285.0, -5845.0), (5360.0, -5890.0), (5175.0, -5918.0)])
    _safe_bench(sc, [(5218.0, -5792.0, 20.0), (5290.0, -5838.0, -45.0), (5368.0, -5880.0, 110.0), (5182.0, -5910.0, 195.0)])
    _safe_bollard(sc, [(5308.0, -5778.0), (5322.0, -5784.0), (5338.0, -5790.0)])
    _safe_lamps(sc, [(5210.0, -5775.0), (5260.0, -5820.0), (5325.0, -5862.0), (5378.0, -5918.0), (5170.0, -5885.0), (5435.0, -5945.0)], spacing=42.0)
    _safe_crosswalk(sc, (5280.2, -5881.3), (5289.8, -5878.7), width=3.2)
    _safe_postbox(sc, 5308.0, -5772.0, -30.0)
    _safe_recycling(sc, 5332.0, -5842.0, 15.0)


def _details_se(sc):
    # 1. Raised granite platform aprons for Heinrich-Heine-Straße/Universität stop (clear of asphalt)
    for plat_id, (px, pz, pyaw) in enumerate([
        (5722.0, -5694.0, math.radians(56.0)),
        (5754.5, -5735.5, math.radians(56.0)),
    ]):
        ok_spot = all(_is_ok_xy(sc, px + ox * math.cos(pyaw) + oz * math.sin(pyaw), pz - ox * math.sin(pyaw) + oz * math.cos(pyaw), 0.35)
                      for ox in (-1.3, 0.0, 1.3) for oz in (-6.5, 0.0, 6.5))
        if ok_spot:
            py = _mg_y(sc, px, pz) - 0.18
            _add_box_local_rot(sc, px, py + 0.34, pz, 2.6, 0.24, 13.0, pyaw, "granite_de", uv_scale=0.35)
            _add_box_local_rot(sc, px, py + 0.475, pz, 0.45, 0.02, 12.5, pyaw, "PlatformTactileDE", uv_scale=0.5)
            sc.register_collision_box(f"ks033_platform_{plat_id}", "platform", px, pz, 2.6, 13.0, math.degrees(pyaw), py, 0.3)
    # 2. KVG dark-glass shelters & NVV stop pylons
    for sx, sz, syaw in [
        (5718.5, -5691.5, 56.0), (5758.0, -5739.0, 56.0),
    ]:
        _safe_shelter(sc, sx, sz, syaw, bays=2)
    _safe_pylon(sc, [
        (5712.0, -5688.0, 56.0), (5765.0, -5742.0, -124.0),
        (5726.0, -5676.0, -34.0), (5780.0, -5728.0, 146.0),
        (5752.0, -5708.0, -34.0),
    ])
    # 3. Catenary masts & overhead tram contact wires along SE Frankfurter Straße
    _add_catenary_corridor(sc, [
        (5718.0, -5678.0), (5738.0, -5712.0), (5758.0, -5748.0),
        (5778.0, -5792.0), (5794.0, -5828.0), (5790.0, -5872.0), (5792.0, -5915.0),
    ], side_offset_x=5.0, wire_h=6.2)
    # 4. Commercial corridor trees, hedges, planters, benches, bollards, lamps & crosswalks
    _safe_add_tree(sc, [
        (5712.0, -5652.0, "linden", 1.08, 20.0),
        (5700.0, -5718.0, "linden", 1.00, 85.0),
        (5690.0, -5770.0, "linden", 1.10, 150.0),
        (5742.0, -5795.0, "linden", 0.98, 215.0),
        (5786.0, -5820.0, "linden", 1.05, 280.0),
        (5764.0, -5875.0, "oak", 1.14, 35.0),
        (5780.0, -5935.0, "linden", 1.02, 105.0),
        (5702.0, -5845.0, "linden", 1.06, 175.0),
        (5678.0, -5890.0, "birch", 1.00, 245.0),
        (5635.0, -5820.0, "linden", 1.05, 315.0),
        (5612.0, -5762.0, "linden", 0.98, 55.0),
        (5772.0, -5762.0, "linden", 1.04, 125.0),
    ])
    _safe_hedge(sc, [(5650.0, -5745.0), (5668.0, -5740.0), (5685.0, -5734.0)], seed=71)
    _safe_hedge(sc, [(5728.0, -5930.0), (5745.0, -5924.0), (5762.0, -5918.0)], seed=72)
    _safe_planter(sc, [(5725.0, -5682.0), (5768.0, -5732.0), (5702.0, -5750.0), (5775.0, -5790.0), (5715.0, -5832.0), (5748.0, -5888.0)])
    _safe_bench(sc, [(5726.0, -5684.0, 56.0), (5764.0, -5736.0, -124.0), (5706.0, -5752.0, -34.0), (5770.0, -5788.0, 146.0), (5742.0, -5880.0, 20.0)])
    _safe_bollard(sc, [
        (5764.0, -5720.0), (5778.0, -5714.0), (5792.0, -5708.0), (5805.0, -5702.0),
        (5756.0, -5722.0), (5770.0, -5716.0), (5744.0, -5730.0),
        (5696.0, -5740.0), (5710.0, -5734.0), (5724.0, -5728.0),
    ])
    _safe_lamps(sc, [
        (5708.0, -5660.0), (5718.0, -5704.0), (5742.0, -5748.0),
        (5768.0, -5792.0), (5772.0, -5842.0), (5770.0, -5892.0), (5745.0, -5948.0),
    ], spacing=42.0, height=8.4)
    _safe_crosswalk(sc, (5727.4, -5723.7), (5734.6, -5720.3), width=3.2)
    _safe_crosswalk(sc, (5751.2, -5768.2), (5758.8, -5761.8), width=3.2)
    _safe_crosswalk(sc, (5713.5, -5807.5), (5720.5, -5800.5), width=3.2)
    _safe_postbox(sc, 5696.0, -5736.0, 56.0)
    _safe_recycling(sc, 5702.0, -5765.0, -34.0)


def _is_corridor_building(b):
    x, z = b["cx"], b["cz"]
    dx, dz = 290.0, -600.0
    t = max(0.0, min(1.0, ((x - 5620.0) * dx + (z + 5420.0) * dz) / (dx * dx + dz * dz)))
    px, pz = 5620.0 + t * dx, -5420.0 + t * dz
    return math.hypot(x - px, z - pz) < 52.0


def build_all() -> None:
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = [float(v) for v in gt["bbox"]]
    tiles = [[410, 388], [410, 389], [411, 388], [411, 389]]
    blds = gt["buildings"]

    def quadrant(b):
        x, z = b["cx"], b["cz"]
        if x < 5450.0 and z > -5725.0:
            return "nw_quarter"
        if x >= 5450.0 and z > -5725.0:
            return "ne_institutional"
        if x < 5450.0 and z <= -5725.0:
            return "sw_residential"
        return "se_commercial_corridor"

    # Filter out tiny sheds/garages and prioritize named/large/tall buildings within tri budget
    by_key = {k: [] for k in ("nw_quarter", "ne_institutional", "sw_residential", "se_commercial_corridor")}
    for b in blds:
        area = float(b.get("area_m2") or 0.0)
        btype = str(b.get("building_type") or "").lower()
        if area < 40.0:
            continue
        if "garage" in btype and area < 110.0:
            continue
        by_key[quadrant(b)].append(b)

    # Cap per sub-block to fit comfortably <= 2.20 MiB while keeping landmarks & major blocks
    caps = {
        "nw_quarter": 22,
        "ne_institutional": 22,
        "sw_residential": 18,
        "se_commercial_corridor": 13,
    }
    for k in by_key:
        by_key[k].sort(key=lambda b: (0 if b.get("name") or b.get("shop_name") else 1, -(float(b.get("height_m") or 0.0) * float(b.get("area_m2") or 0.0))))
        # Keep Markuskirche primary footprint (handled as bespoke tower) lower priority but still in list
        by_key[k] = by_key[k][:caps[k]]

    specs_cfg = [
        ("nw_quarter", "ks033_nw_quarter", "KS-033 NW Residential Quarter & Markuskirche", (5255.0, -5595.0), 340.0, _details_nw),
        ("ne_institutional", "ks033_ne_institutional", "KS-033 NE Institutional & Commercial Corridor", (5620.0, -5600.0), 340.0, _details_ne),
        ("sw_residential", "ks033_sw_residential", "KS-033 SW Südstadt Residential Quarter", (5235.0, -5860.0), 340.0, _details_sw),
        ("se_commercial_corridor", "ks033_se_commercial_corridor", "KS-033 SE Frankfurter Strasse Tram & Commercial Corridor", (5685.0, -5825.0), 350.0, _details_se),
    ]

    built_specs = []
    for key, eid, ename, anchor_xz, radius, detail_fn in specs_cfg:
        sub_blds = by_key[key]
        print(f"[KS-033] Building {key} ({len(sub_blds)} buildings)...")
        sc = MapScene(name=eid, tiles=tiles, anchor_xz=anchor_xz, radius=radius)
        sc._ks_bbox = bbox
        _register_custom_mats(sc)

        added = 0
        for i, b in enumerate(sub_blds):
            corridor = _is_corridor_building(b)
            hero_style = None
            nm = (b.get("name") or "").strip()
            if "Turnhalle" in nm:
                hero_style = "school_hall"
            elif nm in ("AWO-Altenzentrum Kaethe-Richter-Haus", "Kaethe-Richter-Haus"):
                hero_style = "institutional"
            bh = _build_fast_building(sc, b, i, key, corridor=corridor, hero_style=hero_style)
            if bh is not None:
                added += 1

        detail_fn(sc)

        glb = _glb_path(eid)
        print(f"[KS-033] Exporting {glb} ...")
        ok, rep = sc.build_and_verify(glb, max_mib=2.20, raise_on_fail=False)
        print(
            f"[KS-033] {eid}: ok={ok} blds={added}/{len(sub_blds)} size={rep.get('size_mib')} MiB "
            f"tris={rep.get('triangles')} road_hits={rep.get('road_hits')} "
            f"masks={len(rep.get('masks', []))} trees={len(rep.get('tree_instances', []))}"
        )
        if not ok:
            print(f"[KS-033] detail for {eid}: {rep.get('issues') or rep.get('errors') or rep.get('failures') or rep}")
        built_specs.append({
            "scene": sc,
            "id": eid,
            "name": ename,
            "glb": glb,
            "report": rep,
        })

    print("[KS-033] Registering all 4 sub-block scenes + native trees atomically...")
    for _tk in list(kbk.NATIVE_TREE_GLBS.keys()):
        kbk.NATIVE_TREE_GLBS[_tk] = os.path.basename(kbk.NATIVE_TREE_GLBS[_tk])
    res = kbk.register_sector_scenes(
        SECTOR_ID,
        built_specs,
        supersedes=gt["sector"]["existing_landmark_ids"],
    )
    print(
        "[KS-033] Registration result:",
        {k: v for k, v in res.items() if k in ("registered", "count", "total_entries", "superseded")}
        if isinstance(res, dict)
        else res,
    )


if __name__ == "__main__":
    build_all()
