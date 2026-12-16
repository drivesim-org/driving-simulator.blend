#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Forensic FSB extractor for Baunatal Red-Zone Z6 (bz_rudolf_diesel_corridor).
Territory: x in [390.0 .. 565.0], z in [-115.0 .. 310.0], plus full Gethsemane Kirche
footprint (x=549..583, z=197..230, replacing legacy rudolf_diesel_strasse_23) and the
Rudolf-Diesel-Strasse / Theodor-Heuss-Allee junction island cutout (zero overlaps).

Extracts:
  - Exact individual OSM building polygons from FSB collQ/collCnt + real heights.
  - Strictly disjoint, non-overlapping masks verified against all retained landmarks
    and Z3 south boundary (z3_b_41_residential).
  - Exact 0.25m FSB asphalt raster (ground_a8 == 0) + Rudolf-Diesel-Strasse west/east
    asphalt edges, tram crossing rail coordinates, and Theodor-Heuss-Allee junction
    teardrop island cutout.
Strictly English/German (ZERO Cyrillic).
"""

import fcntl
import gzip
import json
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

OUT_JSON = os.path.join(BASE_DIR, "z6_data.json")
ASPH_NPY = os.path.join(BASE_DIR, "z6_asph_grid.npy")
ASPH_META = os.path.join(BASE_DIR, "z6_asph_meta.json")
ADDR_GZ = "/home/user/.cache/drivesim-map/addresses.json.gz"

TILES = [(400, 399), (400, 400), (401, 399), (401, 400)]

# Strictly inside Z6 territory bounds (wz >= -145.0, masks clamped to wx <= 571.5)
Z6_BBOX = (390.0, 565.0, -145.0, 310.0)
GRID_X0, GRID_X1 = 380.0, 635.0
GRID_Z0, GRID_Z1 = -155.0, 325.0
GRID_RES = 0.08

# Only remove legacy individual landmarks wholly owned/upgraded by Z6.
# Do NOT remove rudolf_diesel_strasse_3_9 (Z3), rudolf_diesel_strasse_6 (Z5),
# baunatal_rudolf_diesel_west_courtyards, or baunatal_stadtmitte_lindenhof_courtyards!
REPLACED_IDS = {
    "rudolf_diesel_strasse_11_15",
    "rudolf_diesel_strasse_17_21",
    "rudolf_diesel_strasse_23",
    "theodor_heuss_allee_51_59",
}

OWN_IDS = {
    "bz_z6_gethsemane_south_blocks",
    "bz_z6_lindenhof_north_blocks",
    "bz_z6_rudolf_diesel_streetscape",
    "bz_z6_tram_north_streetscape",
    "bz_z6_south_plaza_streetscape",
}


def box_overlaps(a, b, pad=0.0):
    return (
        a[1] + pad > b[0]
        and a[0] - pad < b[1]
        and a[3] + pad > b[2]
        and a[2] - pad < b[3]
    )


def load_retained_masks():
    with open(rc.LANDMARKS_LOCK, "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_SH)
        try:
            with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
        finally:
            fcntl.flock(lf, fcntl.LOCK_UN)

    masks = []
    for b in data.get("buildings", []):
        bid = b.get("id", "")
        if bid in REPLACED_IDS or bid in OWN_IDS:
            continue
        ms = ([b["mask"]] if b.get("mask") else []) + b.get("masks", [])
        for m in ms:
            mx0, mx1 = float(m["minX"]), float(m["maxX"])
            mz0, mz1 = float(m["minZ"]), float(m["maxZ"])
            if mx1 >= GRID_X0 - 20 and mx0 <= GRID_X1 + 20 and mz1 >= GRID_Z0 - 20 and mz0 <= GRID_Z1 + 20:
                masks.append((bid, mx0, mx1, mz0, mz1))

    # Z3/UF2 stops strictly at wz <= -175.0 per global spatial mask boundary.
    return masks


def clip_mask_against_retained(box, retained_masks, margin=0.15):
    x0, x1, z0, z1 = [float(v) for v in box]
    for _pass in range(3):
        changed = False
        for bid, mx0, mx1, mz0, mz1 in retained_masks:
            if box_overlaps((x0, x1, z0, z1), (mx0, mx1, mz0, mz1), pad=0.02):
                cands = []
                if mx0 > x0 + 1.2 and mx0 < x1:
                    cands.append((x0, mx0 - margin, z0, z1))
                if mx1 < x1 - 1.2 and mx1 > x0:
                    cands.append((mx1 + margin, x1, z0, z1))
                if mz0 > z0 + 1.2 and mz0 < z1:
                    cands.append((x0, x1, z0, mz0 - margin))
                if mz1 < z1 - 1.2 and mz1 > z0:
                    cands.append((x0, x1, mz1 + margin, z1))
                best = None
                best_area = 0.0
                for c in cands:
                    if c[1] - c[0] >= 1.2 and c[3] - c[2] >= 1.2:
                        a = (c[1] - c[0]) * (c[3] - c[2])
                        if a > best_area:
                            best_area = a
                            best = c
                if best is None:
                    return None
                x0, x1, z0, z1 = best
                changed = True
        if not changed:
            break
    for bid, mx0, mx1, mz0, mz1 in retained_masks:
        if box_overlaps((x0, x1, z0, z1), (mx0, mx1, mz0, mz1), pad=0.01):
            return None
    return [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)]


def load_addresses():
    with gzip.open(ADDR_GZ, "rt", encoding="utf-8") as f:
        data = json.load(f)
    pts = []
    for s in data.get("streets", []):
        if "baunatal" not in (s.get("c") or "").lower():
            continue
        st = str(s.get("n", ""))
        h = s.get("h", [])
        for i in range(0, len(h), 3):
            wx, wz = float(h[i + 1]), float(h[i + 2])
            if GRID_X0 - 30 <= wx <= GRID_X1 + 30 and GRID_Z0 - 30 <= wz <= GRID_Z1 + 30:
                pts.append((wx, wz, st, str(h[i])))
    xy = np.array([[p[0], p[1]] for p in pts], dtype=np.float64) if pts else np.zeros((0, 2))
    return pts, xy


def rasterize_ground():
    """
    Exact barycentric 2D point-in-triangle rasterization of live .fsb GM_ASPHALT (ground_a8 in (0, 13))
    at 0.08m resolution (ZERO PIL polygon 1-pixel border bloat -> <= 4cm sub-cell accuracy!).
    """
    nx = int(math.ceil((GRID_X1 - GRID_X0) / GRID_RES))
    nz = int(math.ceil((GRID_Z1 - GRID_Z0) / GRID_RES))
    asph = np.zeros((nz, nx), dtype=bool)
    sidewalk = np.zeros((nz, nx), dtype=bool)

    for ix, iz in TILES:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp[:, 0] * 0.02
        wz = tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            m = int(mats[k])
            if m not in (0, 2, 13):
                continue
            tri = gidx[k]
            ax, bx, cx_t = float(wx[tri[0]]), float(wx[tri[1]]), float(wx[tri[2]])
            az, bz, cz_t = float(wz[tri[0]]), float(wz[tri[1]]), float(wz[tri[2]])
            xmin, xmax = min(ax, bx, cx_t), max(ax, bx, cx_t)
            zmin, zmax = min(az, bz, cz_t), max(az, bz, cz_t)
            if xmax < GRID_X0 or xmin > GRID_X1 or zmax < GRID_Z0 or zmin > GRID_Z1:
                continue
            ix0 = max(0, int(math.floor((xmin - GRID_X0) / GRID_RES)))
            ix1 = min(nx - 1, int(math.ceil((xmax - GRID_X0) / GRID_RES)))
            iz0 = max(0, int(math.floor((zmin - GRID_Z0) / GRID_RES)))
            iz1 = min(nz - 1, int(math.ceil((zmax - GRID_Z0) / GRID_RES)))
            if ix0 > ix1 or iz0 > iz1:
                continue
            xs_g = GRID_X0 + np.arange(ix0, ix1 + 1, dtype=np.float64) * GRID_RES
            zs_g = GRID_Z0 + np.arange(iz0, iz1 + 1, dtype=np.float64) * GRID_RES
            XX, ZZ = np.meshgrid(xs_g, zs_g)
            c0 = (bx - ax) * (ZZ - az) - (bz - az) * (XX - ax)
            c1 = (cx_t - bx) * (ZZ - bz) - (cz_t - bz) * (XX - bx)
            c2 = (ax - cx_t) * (ZZ - cz_t) - (az - cz_t) * (XX - cx_t)
            inside = ((c0 >= -1e-6) & (c1 >= -1e-6) & (c2 >= -1e-6)) | ((c0 <= 1e-6) & (c1 <= 1e-6) & (c2 <= 1e-6))
            if m in (0, 13):
                asph[iz0 : iz1 + 1, ix0 : ix1 + 1] |= inside
            else:
                sidewalk[iz0 : iz1 + 1, ix0 : ix1 + 1] |= inside

    np.save(ASPH_NPY, asph)
    with open(ASPH_META, "w", encoding="utf-8") as f:
        json.dump(
            {"x0": GRID_X0, "x1": GRID_X1, "z0": GRID_Z0, "z1": GRID_Z1, "res": GRID_RES, "nx": nx, "nz": nz},
            f,
            indent=2,
        )
    return asph, sidewalk


def is_asphalt_pt(asph, wx, wz, pad_m=0.0):
    nz, nx = asph.shape
    ix = int(round((wx - GRID_X0) / GRID_RES))
    iz = int(round((wz - GRID_Z0) / GRID_RES))
    r = int(math.ceil(pad_m / GRID_RES))
    x0, x1 = max(0, ix - r), min(nx - 1, ix + r)
    z0, z1 = max(0, iz - r), min(nz - 1, iz + r)
    if x0 > x1 or z0 > z1:
        return False
    return bool(asph[z0 : z1 + 1, x0 : x1 + 1].any())


def count_poly_asphalt_hits(poly_xz, asph):
    xs = [p[0] for p in poly_xz]
    zs = [p[1] for p in poly_xz]
    x0, x1 = min(xs), max(xs)
    z0, z1 = min(zs), max(zs)
    # Point-in-polygon over 0.5m grid
    n = len(poly_xz)
    hits = 0
    sx = x0 + 0.25
    while sx <= x1 - 0.20:
        sz = z0 + 0.25
        while sz <= z1 - 0.20:
            inside = False
            j = n - 1
            for i in range(n):
                xi, zi = poly_xz[i]
                xj, zj = poly_xz[j]
                if ((zi > sz) != (zj > sz)) and (sx < (xj - xi) * (sz - zi) / (zj - zi + 1e-12) + xi):
                    inside = not inside
                j = i
            if inside and is_asphalt_pt(asph, sx, sz, pad_m=0.0):
                hits += 1
            sz += 0.5
        sx += 0.5
    return hits


def simplify_poly_xz(pts, min_edge=0.20):
    if len(pts) < 3:
        return pts
    clean = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) >= min_edge:
            clean.append(p)
    if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < min_edge:
        clean.pop()
    return clean if len(clean) >= 3 else pts


def ensure_ccw_blender(pts_xz):
    # Blender local (+x, -z) CCW check
    area2 = 0.0
    n = len(pts_xz)
    for i in range(n):
        x0, y0 = pts_xz[i][0], -pts_xz[i][1]
        x1, y1 = pts_xz[(i + 1) % n][0], -pts_xz[(i + 1) % n][1]
        area2 += x0 * y1 - x1 * y0
    return list(reversed(pts_xz)) if area2 < 0.0 else pts_xz


def trace_rudolf_diesel_profile(asph):
    """
    Traces exact Rudolf-Diesel-Strasse west & east asphalt edges from z=-115 to z=215
    in 1.0m increments, plus the exact south junction teardrop island gap.
    """
    nz, nx = asph.shape
    # Approximate centerline x_est(z)
    anchors = [
        (-145.0, 571.0), (-115.0, 568.5), (-80.0, 565.8), (-40.0, 562.8), (0.0, 559.0),
        (50.0, 556.5), (70.0, 559.4), (100.0, 563.7), (130.0, 569.8),
        (150.0, 577.1), (170.0, 583.0), (190.0, 591.5), (210.0, 600.0), (225.0, 606.5),
    ]
    def x_est(z):
        for i in range(len(anchors) - 1):
            z0, x0 = anchors[i]
            z1, x1 = anchors[i + 1]
            if z0 <= z <= z1:
                t = (z - z0) / (z1 - z0)
                return x0 + t * (x1 - x0)
        return anchors[-1][1]

    profile = []
    for wz_i in range(-145, 226, 1):
        wz = float(wz_i)
        xc = x_est(wz)
        iz = int(round((wz - GRID_Z0) / GRID_RES))
        ix0 = max(0, int(round((xc - 14.0 - GRID_X0) / GRID_RES)))
        ix1 = min(nx - 1, int(round((xc + 14.0 - GRID_X0) / GRID_RES)))
        row = asph[iz, ix0 : ix1 + 1]
        runs = []
        in_r = False
        r0 = 0
        for k, v in enumerate(row):
            if v and not in_r:
                r0 = k
                in_r = True
            elif not v and in_r:
                xa = GRID_X0 + (ix0 + r0) * GRID_RES
                xb = GRID_X0 + (ix0 + k) * GRID_RES
                if xb - xa >= 1.5:
                    runs.append((round(xa, 2), round(xb, 2)))
                in_r = False
        if in_r:
            xa = GRID_X0 + (ix0 + r0) * GRID_RES
            xb = GRID_X0 + (ix0 + len(row)) * GRID_RES
            if xb - xa >= 1.5:
                runs.append((round(xa, 2), round(xb, 2)))

        near = [r for r in runs if r[1] >= xc - 8.5 and r[0] <= xc + 8.5]
        if not near:
            continue
        if len(near) == 1:
            xw, xe = near[0]
            profile.append({
                "z": wz, "xw": xw, "xe": xe,
                "w": round(xe - xw, 2), "split": False,
            })
        else:
            # Split road (e.g. teardrop island at south junction!)
            xw, xe = near[0][0], near[-1][1]
            profile.append({
                "z": wz, "xw": xw, "xe": xe,
                "w": round(xe - xw, 2), "split": True,
                "gap": [near[0][1], near[1][0]],
            })
    return profile


def extract_tram_line():
    """Extracts exact tram rail line across Rudolf-Diesel-Strasse from FSB struct_pos."""
    p = os.path.join(fsu.FSB_CACHE, "401_399.fsb")
    hdr, payload = fsu._read_fsb(p)
    secs = hdr["sections"]
    tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
    sp = fsu._decode_section(payload, secs["struct_pos"]).reshape(-1, 3)
    sx = tcx + sp[:, 0] * 0.02
    sy = yb + sp[:, 1] * 0.01
    sz = tcz + sp[:, 2] * 0.02
    pts = []
    for x_probe in range(490, 586, 4):
        m = (np.abs(sx - x_probe) < 1.5) & (sz >= -15.0) & (sz <= 5.0)
        if m.any():
            pts.append({
                "x": float(x_probe),
                "z_min": round(float(sz[m].min()), 2),
                "z_max": round(float(sz[m].max()), 2),
                "z_mid": round(float(0.5 * (sz[m].min() + sz[m].max())), 2),
                "y": round(float(sy[m].mean()), 2),
            })
    return pts


def classify_building(cx, cz, area, h_tot, addr):
    """Classifies each extracted building into its Z6 hero/courtyard role and GLB bucket."""
    # Hero 1: Gethsemane Kirche (Rudolf-Diesel-Strasse 23 full footprint)
    if 548.5 <= cx <= 583.5 and 196.8 <= cz <= 230.8:
        return "gethsemane_kirche", "south"
    # Hero 2: Gethsemane Parish Hall / Gemeindehaus (Hermine-Koerner-Strasse 2 east pavilion)
    if 520.0 <= cx <= 532.5 and 232.5 <= cz <= 245.5:
        return "gethsemane_parish_hall", "south"
    # Hero 3: Theodor-Heuss-Allee #51-59 + flanking garages
    if 496.5 <= cx <= 559.5 and 276.5 <= cz <= 311.0:
        if area <= 26.0 or (cx < 508.5 and h_tot <= 4.6) or (cx > 540.5 and h_tot <= 4.6):
            return "tha_51_59_garage", "south"
        return "tha_51_59_apt", "south"
    # Hero 4: Lindenhof 3 + Rudolf-Diesel-Strasse 17-21 (3.5-story stairwell gable block)
    if 522.0 <= cx <= 561.0 and 144.0 <= cz <= 194.0:
        if 520.5 <= cx <= 529.0 and 169.0 <= cz <= 177.5:
            return "lindenhof_courtyard_shed", "south"
        return "lindenhof_rd17_21_block", "north"
    # Hero 5: Rudolf-Diesel-Strasse 11-15 bungalows + garages
    if 518.5 <= cx <= 541.5 and 7.0 <= cz <= 50.5:
        if cz <= 15.5 and area <= 22.0:
            return "rd11_garage", "north"
        return "rd11_15_bungalow", "north"
    # Tram relay cabin (U02)
    if 541.5 <= cx <= 545.0 and -2.5 <= cz <= 1.0:
        return "tram_relay_cabin", "north"
    # Uncovered Lindenhof 11-15 courtyard townhomes & garages
    if 477.0 <= cx <= 500.0 and 181.0 <= cz <= 209.0:
        if area <= 26.0 or h_tot <= 5.8:
            return "lindenhof_garage_annex", "south"
        return "lindenhof_townhome", "south"
    # Uncovered Lindenhof 34 west edge rowhouse (strictly inside x >= 390)
    if 394.0 <= cx <= 404.0 and 185.0 <= cz <= 196.0:
        return "lindenhof_townhome", "south"
    # Hero 6: North Rudolf-Diesel-Strasse #7-9 Klinker brick blocks & flat-roof brick annex (step_26_shot_1.png!)
    if 528.0 <= cx <= 552.0 and -145.0 <= cz <= -108.0:
        if cz >= -117.5 or area <= 72.0:
            return "rd7_9_brick_annex", "north"
        return "rd7_9_klinker_block", "north"
    # Any other small uncovered residential/outbuilding inside Z6
    if cz >= 165.0:
        return ("generic_garage" if area <= 26.0 else "generic_residential"), "south"
    return ("generic_garage" if area <= 26.0 else "generic_residential"), "north"


def main():
    retained_masks = load_retained_masks()
    print(f"Loaded {len(retained_masks)} retained neighbor masks near Z6")
    addrs, addr_xy = load_addresses()
    asph, sidewalk = rasterize_ground()
    ts = fsu.FSBSurfaceSampler(TILES, 540.0, 140.0, roi=(GRID_X0, GRID_X1, GRID_Z0, GRID_Z1))

    def nearest_addr(wx, wz):
        if len(addr_xy) == 0:
            return ""
        d2 = (addr_xy[:, 0] - wx) ** 2 + (addr_xy[:, 1] - wz) ** 2
        i = int(np.argmin(d2))
        return f"{addrs[i][2]} {addrs[i][3]}" if d2[i] < 900.0 else ""

    buildings = []
    seen = []
    skipped_retained = 0
    skipped_outside = 0

    for ix, iz in TILES:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        cq = fsu._decode_section(payload, secs["collQ"]).astype(np.float64).reshape(-1, 2)
        cc = fsu._decode_section(payload, secs["collCnt"])
        bp = fsu._decode_section(payload, secs["bldg_pos"]).astype(np.float64).reshape(-1, 3)
        bi = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
        bpos = np.column_stack([tcx + bp[:, 0] * 0.02, yb + bp[:, 1] * 0.01, tcz + bp[:, 2] * 0.02])
        btris = bpos[bi]
        bcen = btris.mean(axis=1)
        bymax = btris[:, :, 1].max(axis=1)

        off = 0
        for cnt in cc:
            pts = cq[off : off + int(cnt)]
            off += int(cnt)
            wx = tcx + pts[:, 0] * 0.02
            wz = tcz + pts[:, 1] * 0.02
            cx, cz = float(wx.mean()), float(wz.mean())

            # Allow Z6 territory PLUS full Gethsemane Kirche east sanctuary wing (565..583.5, 197..230.5)
            in_z6 = (Z6_BBOX[0] <= cx <= Z6_BBOX[1] and Z6_BBOX[2] <= cz <= Z6_BBOX[3])
            in_gethsemane = (548.5 <= cx <= 583.5 and 196.8 <= cz <= 230.8)
            if not (in_z6 or in_gethsemane):
                continue

            if any((cx - sx) ** 2 + (cz - sz) ** 2 < 1.2 for sx, sz in seen):
                continue

            x0, x1, z0, z1 = float(wx.min()), float(wx.max()), float(wz.min()), float(wz.max())
            area = 0.5 * abs(float(np.dot(wx, np.roll(wz, -1)) - np.dot(wz, np.roll(wx, -1))))
            if area < 2.2:
                continue

            # Exclude tiny fragment U31 (2m2 tip of THA 29 at x=562.6, z=262.1) and U01 (inside Nikolaus-Otto-Ring 16)
            if area < 9.0 and not (541.5 <= cx <= 545.0 and -2.5 <= cz <= 1.0) and not (520.0 <= cx <= 561.0 and 144.0 <= cz <= 194.0) and not (525.0 <= cx <= 541.0 and 45.0 <= cz <= 51.0):
                continue
            if 560.0 <= cx <= 565.0 and 255.0 <= cz <= 268.0:
                continue

            # Check if centroid is already inside a retained landmark mask (unless wholly ours)
            cen_blocked = any(
                mx0 <= cx <= mx1 and mz0 <= cz <= mz1
                for _, mx0, mx1, mz0, mz1 in retained_masks
            )
            if cen_blocked:
                skipped_retained += 1
                continue

            # Keep strictly inside Z6 west/north/south bounds (except Gethsemane east wing)
            if not in_gethsemane and (x0 < 389.5 or z0 < -144.8 or z1 > 311.0):
                skipped_outside += 1
                continue

            # Compute surgical non-overlapping mask strictly clamped to wx <= 571.5 and wz >= -145.0!
            raw_mask = [x0 - 0.35, min(571.50, x1 + 0.35), max(-145.00, z0 - 0.35), z1 + 0.35]
            if raw_mask[1] - raw_mask[0] < 0.45 or raw_mask[3] - raw_mask[2] < 0.45:
                # Polygon lies entirely east of 571.5 mask boundary (e.g. Gethsemane east sanctuary tip):
                # keep building geometry in Z6 (enveloping FSB mesh cleanly) with empty/clamped mask!
                if in_gethsemane:
                    clean_mask = None
                else:
                    skipped_outside += 1
                    continue
            else:
                clean_mask = clip_mask_against_retained(raw_mask, retained_masks, margin=0.18)
                if clean_mask is None and not in_gethsemane:
                    skipped_retained += 1
                    continue

            poly = ensure_ccw_blender(simplify_poly_xz([[round(float(a), 2), round(float(b), 2)] for a, b in zip(wx, wz)]))
            obb = rc.compute_obb_xz(poly)
            if obb is None or obb["length"] < 1.5 or obb["width"] < 0.8:
                continue

            in_b = (
                (bcen[:, 0] >= x0 - 0.5) & (bcen[:, 0] <= x1 + 0.5)
                & (bcen[:, 2] >= z0 - 0.5) & (bcen[:, 2] <= z1 + 0.5)
            )
            hg = ts.hgt_at(cx, cz)
            if in_b.any():
                y_max = float(np.percentile(bymax[in_b], 96))
                h_tot = max(2.8, min(18.0, y_max - hg))
            else:
                h_tot = 3.0 if area < 28.0 else 8.5

            ad = nearest_addr(cx, cz)
            role, bucket = classify_building(cx, cz, area, h_tot, ad)
            asph_hits = count_poly_asphalt_hits(poly, asph)

            seen.append((cx, cz))
            buildings.append({
                "id": f"z6_b_{len(buildings):02d}_{role}",
                "role": role,
                "bucket": bucket,
                "addr": ad,
                "cx": round(cx, 2),
                "cz": round(cz, 2),
                "area": round(area, 1),
                "h_fsb": round(h_tot, 2),
                "ground_y": round(hg, 2),
                "min_ground_y": round(min(ts.hgt_at(p[0], p[1]) for p in poly), 2),
                "poly": poly,
                "obb": {
                    "cx": round(obb["cx"], 2),
                    "cz": round(obb["cz"], 2),
                    "length": round(obb["length"], 2),
                    "width": round(obb["width"], 2),
                    "yawDeg": round(obb["yawDeg"], 2),
                },
                "bbox": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
                "mask": clean_mask,
                "asphalt_hits": asph_hits,
            })

    # Verify ZERO internal overlap between our own masks? Note: adjacent wings in same GLB may have
    # touching masks inside same GLB, which is valid in DriveSim; what must be strictly 0 is overlap
    # between ANY two DIFFERENT landmark entries in landmarks.json! Let's still verify south vs north
    # GLB masks have ZERO mutual overlap!
    south_b = [b for b in buildings if b["bucket"] == "south"]
    north_b = [b for b in buildings if b["bucket"] == "north"]
    cross_ov = 0
    for sb in south_b:
        if not sb["mask"]:
            continue
        for nb in north_b:
            if not nb["mask"]:
                continue
            if box_overlaps(sb["mask"], nb["mask"], pad=0.0):
                sm = sb["mask"]
                nm = nb["mask"]
                if sm[2] > nb["cz"]:
                    sm[2] = round(nm[3] + 0.15, 2)
                elif nm[2] > sb["cz"]:
                    nm[2] = round(sm[3] + 0.15, 2)
                if box_overlaps(sb["mask"], nb["mask"], pad=0.0):
                    cross_ov += 1

    road_profile = trace_rudolf_diesel_profile(asph)
    tram_line = extract_tram_line()

    # Summarize by role
    role_counts = {}
    for b in buildings:
        role_counts[b["role"]] = role_counts.get(b["role"], 0) + 1

    out = {
        "zone": "Z6",
        "zone_id": "bz_rudolf_diesel_corridor",
        "replaced_ids": sorted(REPLACED_IDS),
        "buildings": buildings,
        "road_profile": road_profile,
        "tram_line": tram_line,
        "summary": {
            "total_buildings": len(buildings),
            "south_count": len(south_b),
            "north_count": len(north_b),
            "skipped_retained": skipped_retained,
            "skipped_outside": skipped_outside,
            "cross_glb_overlaps": cross_ov,
            "asphalt_hits_total": sum(b["asphalt_hits"] for b in buildings),
            "roles": role_counts,
        },
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=True)

    print("Summary:", json.dumps(out["summary"], indent=2))
    print(f"Road profile samples: {len(road_profile)} | Tram rail samples: {len(tram_line)}")
    for b in sorted(buildings, key=lambda r: (r["bucket"], r["cz"], r["cx"])):
        print(f"  [{b['bucket']:5s}] {b['id']:34s} @ ({b['cx']:6.1f},{b['cz']:6.1f}) A={b['area']:5.1f} h={b['h_fsb']:4.1f} hit={b['asphalt_hits']} | {b['addr']}")


if __name__ == "__main__":
    main()
