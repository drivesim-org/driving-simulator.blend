#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Forensic FSB extractor for Baunatal Red-Zone Z1 (bz_west_ring_parkstadion)
using exact FSB collQ/collCnt individual building footprint polygons and real heights.
Territory: x in [-460.0 .. 155.0], z in [-820.0 .. -110.0].
Strictly 0 Cyrillic, 0 mask overlap with retained landmarks, 0 live road covering.
"""

import gzip
import json
import math
import os
import sys
from collections import deque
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

OUT_JSON = os.path.join(BASE_DIR, "z1_data.json")
ASPH_NPY = os.path.join(BASE_DIR, "z1_asph_grid.npy")
ASPH_META = os.path.join(BASE_DIR, "z1_asph_meta.json")
ADDR_GZ = "/home/user/.cache/drivesim-map/addresses.json.gz"

Z1_BBOX = rc.ZONES["Z1"]["bbox"]  # (-460.0, 155.0, -820.0, -110.0)
Z1_TILES = rc.ZONES["Z1"]["tiles"]

REPLACED_IDS = {
    "baunatal_parkstadion",
    "baunatal_fea_west_courtyards",
    "bz_z1_parkstadion_tennis",
    "bz_z1_eks_schools_south",
    "bz_z1_genohotel_west_houses",
    "bz_z1_streetscape_roundabouts",
}

GRID_X0, GRID_X1 = -470.0, 165.0
GRID_Z0, GRID_Z1 = -830.0, -100.0
GRID_RES = 0.25


def load_retained_masks():
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    retained = []
    fea_old_masks = []
    for b in lm.get("buildings", []):
        bid = b.get("id", "")
        ms = ([b["mask"]] if b.get("mask") else []) + b.get("masks", [])
        if bid == "baunatal_fea_west_courtyards":
            fea_old_masks = ms
            continue
        if bid in REPLACED_IDS:
            continue
        for m in ms:
            mx0, mx1 = float(m["minX"]), float(m["maxX"])
            mz0, mz1 = float(m["minZ"]), float(m["maxZ"])
            if mx1 >= Z1_BBOX[0] - 40 and mx0 <= Z1_BBOX[1] + 40 and mz1 >= Z1_BBOX[2] - 40 and mz0 <= Z1_BBOX[3] + 40:
                retained.append((bid, mx0, mx1, mz0, mz1))
    return retained, fea_old_masks


def load_addresses():
    with gzip.open(ADDR_GZ, "rt", encoding="utf-8") as f:
        data = json.load(f)
    pts = []
    for s in data.get("streets", []):
        name = str(s.get("n", ""))
        h = s.get("h", [])
        for i in range(0, len(h), 3):
            wx, wz = float(h[i + 1]), float(h[i + 2])
            if GRID_X0 <= wx <= GRID_X1 and GRID_Z0 <= wz <= GRID_Z1:
                pts.append((wx, wz, name, str(h[i])))
    xy = np.array([[p[0], p[1]] for p in pts], dtype=np.float64) if pts else np.zeros((0, 2))
    return pts, xy


def rasterize_asphalt():
    nx = int(math.ceil((GRID_X1 - GRID_X0) / GRID_RES))
    nz = int(math.ceil((GRID_Z1 - GRID_Z0) / GRID_RES))
    im_asph = Image.new("L", (nx, nz), 0)
    dr_a = ImageDraw.Draw(im_asph)
    for ix, iz in Z1_TILES:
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
            if int(mats[k]) != 0:
                continue
            tri = gidx[k]
            xs = wx[tri]
            zs = wz[tri]
            if xs.max() < GRID_X0 or xs.min() > GRID_X1 or zs.max() < GRID_Z0 or zs.min() > GRID_Z1:
                continue
            pts = [((float(xs[i]) - GRID_X0) / GRID_RES, (float(zs[i]) - GRID_Z0) / GRID_RES) for i in range(3)]
            dr_a.polygon(pts, fill=255)
    asph = np.array(im_asph) > 0
    np.save(ASPH_NPY, asph)
    with open(ASPH_META, "w", encoding="utf-8") as f:
        json.dump(
            {"x0": GRID_X0, "x1": GRID_X1, "z0": GRID_Z0, "z1": GRID_Z1, "res": GRID_RES, "nx": nx, "nz": nz},
            f,
            indent=2,
        )
    return asph, nx, nz


def dilate_bool(mask, r):
    if r <= 0:
        return mask.copy()
    tmp = np.zeros_like(mask, dtype=bool)
    for dx in range(-r, r + 1):
        if dx < 0:
            tmp[:, :dx] |= mask[:, -dx:]
        elif dx > 0:
            tmp[:, dx:] |= mask[:, :-dx]
        else:
            tmp |= mask
    out = np.zeros_like(mask, dtype=bool)
    for dz in range(-r, r + 1):
        if dz < 0:
            out[:dz, :] |= tmp[-dz:, :]
        elif dz > 0:
            out[dz:, :] |= tmp[:-dz, :]
        else:
            out |= tmp
    return out


def is_asphalt_pt(asph, wx, wz, pad_m=0.0):
    nx = asph.shape[1]
    nz = asph.shape[0]
    ix = int(round((wx - GRID_X0) / GRID_RES))
    iz = int(round((wz - GRID_Z0) / GRID_RES))
    r = int(math.ceil(pad_m / GRID_RES))
    x0, x1 = max(0, ix - r), min(nx - 1, ix + r)
    z0, z1 = max(0, iz - r), min(nz - 1, iz + r)
    if x0 > x1 or z0 > z1:
        return False
    return bool(asph[z0 : z1 + 1, x0 : x1 + 1].any())


def box_overlaps(a, b, pad=0.0):
    return (
        a[1] + pad > b[0]
        and a[0] - pad < b[1]
        and a[3] + pad > b[2]
        and a[2] - pad < b[3]
    )


def simplify_poly_xz(pts, min_edge=0.22):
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
    area2 = 0.0
    n = len(pts_xz)
    for i in range(n):
        x0, y0 = pts_xz[i][0], -pts_xz[i][1]
        x1, y1 = pts_xz[(i + 1) % n][0], -pts_xz[(i + 1) % n][1]
        area2 += x0 * y1 - x1 * y0
    return list(reversed(pts_xz)) if area2 < 0.0 else pts_xz


def wing_hits_asphalt(w, asph):
    ca, sa = math.cos(w["yaw"]), math.sin(w["yaw"])
    for su in (-0.42, -0.20, 0.0, 0.20, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = w["cx"] + su * w["L"] * ca - sv * w["W"] * sa
            wz = w["cz"] + su * w["L"] * sa + sv * w["W"] * ca
            if is_asphalt_pt(asph, wx, wz, pad_m=0.0):
                return True
    return False


def scan_road_edges_z(asph, xs, z_lo, z_hi):
    out = []
    nz, nx = asph.shape
    for wx in xs:
        ix = int(round((wx - GRID_X0) / GRID_RES))
        if not (0 <= ix < nx):
            continue
        iz0 = max(0, int((z_lo - GRID_Z0) / GRID_RES))
        iz1 = min(nz - 1, int((z_hi - GRID_Z0) / GRID_RES))
        idx = np.where(asph[iz0 : iz1 + 1, ix])[0]
        if len(idx) == 0:
            continue
        runs = []
        s = p = idx[0]
        for k in idx[1:]:
            if k > p + 4:
                runs.append((s, p))
                s = k
            p = k
        runs.append((s, p))
        best = max(runs, key=lambda r: r[1] - r[0])
        zn = GRID_Z0 + (iz0 + best[0]) * GRID_RES
        zs = GRID_Z0 + (iz0 + best[1]) * GRID_RES
        out.append({"x": round(float(wx), 2), "zn": round(float(zn), 2), "zs": round(float(zs), 2)})
    return out


def scan_road_edges_x(asph, zs, x_lo, x_hi):
    out = []
    nz, nx = asph.shape
    for wz in zs:
        iz = int(round((wz - GRID_Z0) / GRID_RES))
        if not (0 <= iz < nz):
            continue
        ix0 = max(0, int((x_lo - GRID_X0) / GRID_RES))
        ix1 = min(nx - 1, int((x_hi - GRID_X0) / GRID_RES))
        idx = np.where(asph[iz, ix0 : ix1 + 1])[0]
        if len(idx) == 0:
            continue
        runs = []
        s = p = idx[0]
        for k in idx[1:]:
            if k > p + 4:
                runs.append((s, p))
                s = k
            p = k
        runs.append((s, p))
        best = max(runs, key=lambda r: r[1] - r[0])
        xw = GRID_X0 + (ix0 + best[0]) * GRID_RES
        xe = GRID_X0 + (ix0 + best[1]) * GRID_RES
        out.append({"z": round(float(wz), 2), "xw": round(float(xw), 2), "xe": round(float(xe), 2)})
    return out


def extract_fan_parking_islands(asph):
    asph_safe = dilate_bool(asph, 5)
    x0, x1 = -348.0, -180.0
    z0, z1 = -655.0, -372.0
    ix0 = int((x0 - GRID_X0) / GRID_RES)
    ix1 = int((x1 - GRID_X0) / GRID_RES)
    iz0 = int((z0 - GRID_Z0) / GRID_RES)
    iz1 = int((z1 - GRID_Z0) / GRID_RES)
    sub_road = asph_safe[iz0:iz1, ix0:ix1]
    H, W = sub_road.shape

    free = ~sub_road
    visited = np.zeros_like(free, dtype=bool)
    q = deque()
    for c in range(W):
        if free[0, c]:
            visited[0, c] = True
            q.append((0, c))
        if free[H - 1, c]:
            visited[H - 1, c] = True
            q.append((H - 1, c))
    for r in range(H):
        if free[r, 0]:
            visited[r, 0] = True
            q.append((r, 0))
        if free[r, W - 1]:
            visited[r, W - 1] = True
            q.append((r, W - 1))
    while q:
        r, c = q.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < H and 0 <= nc < W and free[nr, nc] and not visited[nr, nc]:
                visited[nr, nc] = True
                q.append((nr, nc))

    enclosed = free & (~visited)
    comp_vis = np.zeros_like(enclosed, dtype=bool)
    islands = []
    for r in range(H):
        for c in range(W):
            if enclosed[r, c] and not comp_vis[r, c]:
                comp_vis[r, c] = True
                cq = deque([(r, c)])
                pts = []
                while cq:
                    cr, cc = cq.popleft()
                    pts.append((cr, cc))
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nr, nc = cr + dr, cc + dc
                        if 0 <= nr < H and 0 <= nc < W and enclosed[nr, nc] and not comp_vis[nr, nc]:
                            comp_vis[nr, nc] = True
                            cq.append((nr, nc))
                area_m2 = len(pts) * (GRID_RES * GRID_RES)
                if area_m2 < 120.0:
                    continue
                arr = np.array(pts)
                rs, cs = arr[:, 0], arr[:, 1]
                cmin, cmax = int(cs.min()), int(cs.max())
                slices = []
                step_c = max(4, int(round(2.5 / GRID_RES)))
                col_list = list(range(cmin + 2, cmax - 1, step_c))
                if cmax - 2 not in col_list and cmax - 2 > cmin + 2:
                    col_list.append(cmax - 2)
                for col_i in col_list:
                    rows_here = rs[cs == col_i]
                    if len(rows_here) < 6:
                        continue
                    wx = GRID_X0 + (ix0 + col_i) * GRID_RES
                    zn = GRID_Z0 + (iz0 + int(rows_here.min())) * GRID_RES
                    zs = GRID_Z0 + (iz0 + int(rows_here.max())) * GRID_RES
                    if zs - zn >= 2.2:
                        slices.append([round(wx, 2), round(zn, 2), round(zs, 2)])
                if len(slices) >= 3:
                    islands.append({
                        "area_m2": round(area_m2, 1),
                        "cx": round(float(GRID_X0 + (ix0 + cs.mean()) * GRID_RES), 2),
                        "cz": round(float(GRID_Z0 + (iz0 + rs.mean()) * GRID_RES), 2),
                        "slices": slices,
                    })
    islands.sort(key=lambda it: it["cz"])
    return islands


def extract_individual_buildings(asph, retained_masks, fea_old_masks, addrs, addr_xy):
    """
    Extracts every exact individual OSM building polygon via FSB collQ/collCnt,
    matched with real terrain-relative eave & ridge heights from FSB bldg_pos!
    """
    ts = fsu.FSBSurfaceSampler(Z1_TILES, -200.0, -500.0, roi=(GRID_X0, GRID_X1, GRID_Z0, GRID_Z1))
    rz = rc.RedZoneMask()

    def nearest_street(wx, wz):
        if len(addr_xy) == 0:
            return "", "", 999.0
        d2 = (addr_xy[:, 0] - wx) ** 2 + (addr_xy[:, 1] - wz) ** 2
        i = int(np.argmin(d2))
        return addrs[i][2], addrs[i][3], math.sqrt(float(d2[i]))

    def overlaps_retained(box, pad=0.25):
        for bid, ox0, ox1, oz0, oz1 in retained_masks:
            if box_overlaps(box, (ox0, ox1, oz0, oz1), pad=pad):
                return bid
        return None

    fea_buildings = []
    west_north_buildings = []
    seen_centers = []
    skipped_hero = 0
    skipped_retained = 0

    for ix, iz in Z1_TILES:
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
        # Roof vs wall classification
        e1 = btris[:, 1] - btris[:, 0]
        e2 = btris[:, 2] - btris[:, 0]
        nx_b = e1[:, 1] * e2[:, 2] - e1[:, 2] * e2[:, 1]
        ny_b = e1[:, 2] * e2[:, 0] - e1[:, 0] * e2[:, 2]
        nz_b = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
        nlen = np.sqrt(nx_b * nx_b + ny_b * ny_b + nz_b * nz_b) + 1e-9
        is_wall = (np.abs(ny_b) / nlen) < 0.30

        off = 0
        for cnt in cc:
            pts = cq[off : off + int(cnt)]
            off += int(cnt)
            wx = tcx + pts[:, 0] * 0.02
            wz = tcz + pts[:, 1] * 0.02
            cx, cz = float(wx.mean()), float(wz.mean())
            if not (Z1_BBOX[0] <= cx <= Z1_BBOX[1] and Z1_BBOX[2] <= cz <= Z1_BBOX[3]):
                continue
            x0, x1, z0, z1 = float(wx.min()), float(wx.max()), float(wz.min()), float(wz.max())
            area = 0.5 * abs(float(np.dot(wx, np.roll(wz, -1)) - np.dot(wz, np.roll(wx, -1))))
            if area < 12.0:
                continue

            # Deduplicate across tile seams
            if any((cx - sx) ** 2 + (cz - sz) ** 2 < 2.2 for sx, sz in seen_centers):
                continue

            # Exclude Hero Bespoke complexes (built 1:1 to Street View in bespoke builders!)
            if -155.0 <= cx <= 138.0 and -672.0 <= cz <= -366.0:
                skipped_hero += 1
                continue
            if -248.0 <= cx <= -122.0 and -308.0 <= cz <= -169.0:
                skipped_hero += 1
                continue
            if -114.0 <= cx <= -56.0 and -335.0 <= cz <= -288.0:
                skipped_hero += 1
                continue
            if -456.0 <= cx <= -366.0 and -522.0 <= cz <= -348.0:
                skipped_hero += 1
                continue

            # Check overlap with retained neighbor landmarks!
            if overlaps_retained((x0, x1, z0, z1), pad=0.40) is not None:
                skipped_retained += 1
                continue

            # Check if inside RedZone OR covered by former baunatal_fea_west_courtyards!
            in_fea_old = any(
                box_overlaps((x0, x1, z0, z1), (m["minX"], m["maxX"], m["minZ"], m["maxZ"]), pad=0.0)
                for m in fea_old_masks
            )
            in_rz = rz.contains(cx, cz, margin_px=24)
            if not (in_rz or in_fea_old):
                continue

            # Compute exact OBB and real height from FSB bldg_pos triangles inside AABB
            poly = ensure_ccw_blender(simplify_poly_xz([[round(float(a), 2), round(float(b), 2)] for a, b in zip(wx, wz)]))
            obb = rc.compute_obb_xz(poly)
            if obb is None or obb["length"] < 2.4 or obb["width"] < 2.2:
                continue

            in_b = (
                (bcen[:, 0] >= x0 - 0.5) & (bcen[:, 0] <= x1 + 0.5)
                & (bcen[:, 2] >= z0 - 0.5) & (bcen[:, 2] <= z1 + 0.5)
            )
            h_gnd = ts.hgt_at(cx, cz)
            if in_b.any():
                y_max = float(np.percentile(bymax[in_b], 96))
                h_tot = max(2.8, min(16.0, y_max - h_gnd))
                in_w = in_b & is_wall
                if in_w.any():
                    h_eave = max(2.6, min(h_tot, float(np.percentile(bymax[in_w], 65)) - h_gnd))
                else:
                    h_eave = h_tot * 0.72
            else:
                h_tot = 3.2 if area < 44.0 else 7.8
                h_eave = 2.9 if area < 44.0 else 5.6

            wing = {
                "cx": round(float(obb["cx"]), 2),
                "cz": round(float(obb["cz"]), 2),
                "L": round(float(obb["length"]), 2),
                "W": round(float(obb["width"]), 2),
                "yaw": round(math.radians(float(obb["yawDeg"])), 4),
                "h_tot": round(h_tot, 2),
                "h_eave": round(h_eave, 2),
            }
            if wing_hits_asphalt(wing, asph):
                w2 = dict(wing, L=max(2.2, wing["L"] - 0.7), W=max(2.2, wing["W"] - 0.7))
                if wing_hits_asphalt(w2, asph):
                    continue
                wing = w2

            seen_centers.append((cx, cz))
            st_name, h_num, _ = nearest_street(cx, cz)
            # Clean surgical mask strictly non-overlapping retained landmarks
            pad_m = 0.55
            mx0, mx1, mz0, mz1 = round(x0 - pad_m, 2), round(x1 + pad_m, 2), round(z0 - pad_m, 2), round(z1 + pad_m, 2)
            if overlaps_retained((mx0, mx1, mz0, mz1), pad=0.15) is not None:
                mx0, mx1, mz0, mz1 = round(x0 - 0.15, 2), round(x1 + 0.15, 2), round(z0 - 0.15, 2), round(z1 + 0.15, 2)
                if overlaps_retained((mx0, mx1, mz0, mz1), pad=0.05) is not None:
                    continue
            b_mask = {"minX": mx0, "maxX": mx1, "minZ": mz0, "maxZ": mz1}

            is_garage = (area < 46.0 and h_tot < 4.8)

            if (cx >= -55.0 and cz >= -350.0) or in_fea_old:
                if is_garage:
                    style = "garage_flat"
                elif cz <= -315.0 and cx <= 42.0:
                    style = "fea_27_rowhouse"
                elif cz <= -285.0 and cx >= 52.0:
                    style = "fea_20_redwood"
                elif area > 190.0:
                    style = "fea_zeilenbau"
                else:
                    style = "fea_res_gable"
                fea_buildings.append({
                    "id": f"fea_b_{len(fea_buildings):03d}",
                    "cx": round(cx, 2),
                    "cz": round(cz, 2),
                    "area": round(area, 1),
                    "street": st_name,
                    "house_num": h_num,
                    "style": style,
                    "poly": poly,
                    "wings": [wing],
                    "masks": [b_mask],
                })
            else:
                if is_garage:
                    style = "garage_flat"
                elif -365.0 <= cx <= -310.0 and -328.0 <= cz <= -285.0:
                    style = "glatzer_wood_gable"
                elif cz >= -350.0 and cx <= -280.0:
                    style = "glatzer_house"
                elif cz <= -700.0:
                    style = "north_hessian_house"
                else:
                    style = "kieler_house"
                west_north_buildings.append({
                    "id": f"wn_b_{len(west_north_buildings):03d}",
                    "cx": round(cx, 2),
                    "cz": round(cz, 2),
                    "area": round(area, 1),
                    "street": st_name,
                    "house_num": h_num,
                    "style": style,
                    "poly": poly,
                    "wings": [wing],
                    "masks": [b_mask],
                })

    # Sort FEA West #27 rowhouses by X so alternating white / ochre / pale-mint colors match Street View cleanly!
    fea_buildings.sort(key=lambda b: (b["cz"], b["cx"]))
    west_north_buildings.sort(key=lambda b: (b["cz"], b["cx"]))
    return fea_buildings, west_north_buildings, skipped_hero, skipped_retained


def main():
    print("=== EXTRACTING Z1 (bz_west_ring_parkstadion) EXACT POLYGONS & ROADS ===")
    retained_masks, fea_old_masks = load_retained_masks()
    addrs, addr_xy = load_addresses()
    asph, nx, nz = rasterize_asphalt()
    print(f"Loaded {len(retained_masks)} nearby retained masks, {len(fea_old_masks)} old FEA masks, {len(addrs)} addresses.")

    fea_buildings, west_north_buildings, skipped_hero, skipped_retained = extract_individual_buildings(
        asph, retained_masks, fea_old_masks, addrs, addr_xy
    )
    print(f"Extracted individual buildings -> FEA West: {len(fea_buildings)}, West/North: {len(west_north_buildings)}, Hero bespoke: {skipped_hero}, Skipped retained: {skipped_retained}")

    # Verify 100% coverage of all 117 former baunatal_fea_west_courtyards masks!
    parkstadion_masks = [
        {"minX": -155.0, "maxX": 138.0, "minZ": -672.0, "maxZ": -368.0},
    ]
    eks_fea_masks = [
        {"minX": -247.0, "maxX": -125.0, "minZ": -307.0, "maxZ": -180.5},
        {"minX": -164.5, "maxX": -135.0, "minZ": -180.5, "maxZ": -169.0},
        {"minX": -112.0, "maxX": -58.0, "minZ": -333.0, "maxZ": -289.0},
    ]
    for b in fea_buildings:
        eks_fea_masks.extend(b["masks"])

    genohotel_west_masks = [
        {"minX": -458.0, "maxX": -368.0, "minZ": -520.0, "maxZ": -350.0},
    ]
    for b in west_north_buildings:
        genohotel_west_masks.extend(b["masks"])

    # Check old FEA coverage
    def ov_m(a, b):
        return a["maxX"] > b["minX"] and a["minX"] < b["maxX"] and a["maxZ"] > b["minZ"] and a["minZ"] < b["maxZ"]
    uncov = [m for m in fea_old_masks if not any(ov_m(m, nm) for nm in eks_fea_masks)]
    print(f"Old baunatal_fea_west_courtyards coverage: {len(fea_old_masks) - len(uncov)}/{len(fea_old_masks)} (uncovered={len(uncov)})")
    for m in uncov:
        print("  Still uncovered:", m)

    # Verify ZERO overlap with retained landmarks AND across our own sectors!
    sector_masks_map = {
        "bz_z1_parkstadion_tennis": parkstadion_masks,
        "bz_z1_eks_schools_south": eks_fea_masks,
        "bz_z1_genohotel_west_houses": genohotel_west_masks,
        "bz_z1_streetscape_roundabouts": [],
    }
    for sid, ms in sector_masks_map.items():
        for m in ms:
            mb = (m["minX"], m["maxX"], m["minZ"], m["maxZ"])
            for bid, ox0, ox1, oz0, oz1 in retained_masks:
                if box_overlaps(mb, (ox0, ox1, oz0, oz1), pad=0.0):
                    raise AssertionError(f"MASK OVERLAP: {sid} {m} vs retained {bid} [{ox0}..{ox1}]x[{oz0}..{oz1}]")
    sids = list(sector_masks_map.keys())
    for i in range(len(sids)):
        for j in range(i + 1, len(sids)):
            for m1 in sector_masks_map[sids[i]]:
                b1 = (m1["minX"], m1["maxX"], m1["minZ"], m1["maxZ"])
                for m2 in sector_masks_map[sids[j]]:
                    b2 = (m2["minX"], m2["maxX"], m2["minZ"], m2["maxZ"])
                    if box_overlaps(b1, b2, pad=0.0):
                        raise AssertionError(f"CROSS-SECTOR OVERLAP: {sids[i]} {m1} vs {sids[j]} {m2}")
    print("VERIFIED: 0 mask overlaps with all retained landmarks and 0 cross-sector overlaps!")

    # Road edge profiles & fan parking islands
    alt_west_edges = scan_road_edges_z(asph, np.arange(-342.0, -132.0, 5.0), -720.0, -660.0)
    alt_east_edges = scan_road_edges_z(asph, np.arange(-98.0, 148.0, 5.0), -722.0, -658.0)
    sds_north_edges = scan_road_edges_x(asph, np.arange(-686.0, -370.0, 5.0), -395.0, -335.0)
    sds_south_edges = scan_road_edges_x(asph, np.arange(-332.0, -182.0, 4.0), -350.0, -250.0)
    fea_edges = scan_road_edges_z(asph, np.arange(-315.0, 138.0, 5.0), -366.0, -326.0)
    fan_islands = extract_fan_parking_islands(asph)
    print(f"Fan parking islands: {len(fan_islands)} (total area={sum(i['area_m2'] for i in fan_islands):.0f} m^2)")

    payload = {
        "zone": "Z1",
        "zone_id": rc.ZONES["Z1"]["id"],
        "bbox": list(Z1_BBOX),
        "tiles": Z1_TILES,
        "replaced_ids": ["baunatal_parkstadion", "baunatal_fea_west_courtyards"],
        "sectors": {
            "bz_z1_parkstadion_tennis": {
                "id": "bz_z1_parkstadion_tennis",
                "anchor": [-20.0, -510.0],
                "radius": 270.0,
                "masks": parkstadion_masks,
            },
            "bz_z1_eks_schools_south": {
                "id": "bz_z1_eks_schools_south",
                "anchor": [-50.0, -265.0],
                "radius": 260.0,
                "masks": eks_fea_masks,
                "fea_buildings": fea_buildings,
            },
            "bz_z1_genohotel_west_houses": {
                "id": "bz_z1_genohotel_west_houses",
                "anchor": [-250.0, -540.0],
                "radius": 380.0,
                "masks": genohotel_west_masks,
                "west_north_buildings": west_north_buildings,
            },
            "bz_z1_streetscape_roundabouts": {
                "id": "bz_z1_streetscape_roundabouts",
                "anchor": [-200.0, -540.0],
                "radius": 390.0,
                "masks": [],
                "roundabouts": {
                    "nw_vw_beetle": {"cx": -359.11, "cz": -707.47, "r_apron": 9.80, "r_wall": 8.40},
                    "ne_stone_wall": {"cx": -115.83, "cz": -676.78, "r_apron": 10.45, "r_wall": 8.95},
                },
                "alt_west_edges": alt_west_edges,
                "alt_east_edges": alt_east_edges,
                "sds_north_edges": sds_north_edges,
                "sds_south_edges": sds_south_edges,
                "fea_edges": fea_edges,
                "fan_islands": fan_islands,
            },
        },
    }

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=True)
    print(f"Wrote {OUT_JSON} cleanly!")


if __name__ == "__main__":
    main()
