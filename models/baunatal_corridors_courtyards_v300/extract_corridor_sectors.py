#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Forensic FSB extractor for the 6 Baunatal Main Corridors & Inner Courtyards sectors.
Extracts real OSM/FSB building footprints, exact eave/ridge heights, road-facing
garage orientations, 0-road-covering courtyard paving/parking zones, and surgical
per-building masks for landmarks.json. Strictly 0 Cyrillic.
"""

import json
import math
import os
import sys
import numpy as np

sys.path.append("/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
from baunatal_core_fsb_utils import _read_fsb, _decode_section, FSB_CACHE, LANDMARKS_JSON

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(BASE_DIR, "sectors_data.json")

# Strict forbidden territory boxes (Marktplatz, Rathausplatz, Europaplatz, Stadthalle,
# ZOB, Theodor-Heuss-Allee, Stettiner Strasse, Bornhagen, VW Werk)
FORBIDDEN_BOXES = [
    ("stadtmitte_zob_marktplatz",  565.0, 1010.0, -365.0,  150.0),
    ("theodor_heuss_allee",        495.0,  960.0,  145.0,  310.0),
    ("stettiner_strasse",        -1280.0, -655.0, -305.0,  -25.0),
    ("bornhagen",                 1235.0, 1370.0,-1270.0,-1190.0),
    ("vw_werk",                   1475.0, 3200.0,-1200.0, -180.0),
]

# 6 cohesive corridor & courtyard sectors covering all 5 exclusive Baunatal corridors
SECTOR_DEFS = [
    {
        "id": "baunatal_fea_west_courtyards",
        "title": "Friedrich-Ebert-Allee West/Mid & Albert-Einstein-Strasse Courtyards",
        "anchor": [25.0, -265.0],
        "radius": 360.0,
        "tiles": [(399, 399), (400, 399)],
        "boxes": [(-128.0, 134.0, -352.0, -172.0)],
        "palette_bias": "modern_suburb",
        "commercial_zones": [(-125.0, -52.0, -345.0, -280.0)],
    },
    {
        "id": "baunatal_altenritter_erlenbach_courtyards",
        "title": "Altenritter Strasse South, Theodor-Heuss-Schule & Am Erlenbach Courtyards",
        "anchor": [935.0, -540.0],
        "radius": 440.0,
        "tiles": [(401, 398), (401, 399), (402, 398), (402, 399)],
        "boxes": [
            (606.0,  742.0, -622.0, -458.0),
            (778.0, 1122.0, -620.0, -452.0),
        ],
        "palette_bias": "zeilenbau_erlenbach",
        "commercial_zones": [(606.0, 700.0, -565.0, -468.0)],
    },
    {
        "id": "baunatal_altenritter_north_courtyards",
        "title": "Altenritter Strasse North Frontage & Am Goldacker / Baunsberg Courtyards",
        "anchor": [855.0, -720.0],
        "radius": 440.0,
        "tiles": [(401, 398), (402, 398)],
        "boxes": [(575.0, 1110.0, -792.0, -648.0)],
        "palette_bias": "altenritter_north",
        "commercial_zones": [(590.0, 1095.0, -715.0, -648.0)],
    },
    {
        "id": "baunatal_rudolf_diesel_west_courtyards",
        "title": "Rudolf-Diesel-Strasse West & Nikolaus-Otto-Ring / Lindenhof Courtyards",
        "anchor": [455.0, 0.0],
        "radius": 380.0,
        "tiles": [(400, 399), (400, 400), (401, 399), (401, 400)],
        "boxes": [(366.0, 536.0, -188.0, 190.0)],
        "palette_bias": "rudolf_diesel_west",
        "commercial_zones": [(465.0, 536.0, -185.0, 185.0)],
    },
    {
        "id": "baunatal_heinrich_nordhoff_kirchbaunaer",
        "title": "Heinrich-Nordhoff-Strasse Side Blocks, Kirchbaunaer Strasse N & Courtyards",
        "anchor": [1160.0, -475.0],
        "radius": 420.0,
        "tiles": [(402, 398), (402, 399)],
        "boxes": [(1055.0, 1241.0, -762.0, -246.0)],
        "palette_bias": "nordhoff_mixed",
        "commercial_zones": [
            (1062.0, 1132.0, -460.0, -252.0),
            (1135.0, 1235.0, -560.0, -340.0),
            (1130.0, 1235.0, -660.0, -590.0),
        ],
    },
    {
        "id": "baunatal_kasseler_str_courtyards",
        "title": "Kasseler Strasse Main Corridor & Grossenritte Inner Courtyards",
        "anchor": [-580.0, 560.0],
        "radius": 360.0,
        "tiles": [(398, 400), (398, 401), (399, 400), (399, 401)],
        "boxes": [(-722.0, -414.0, 458.0, 642.0)],
        "palette_bias": "kasseler_corridor",
        "commercial_zones": [(-718.0, -445.0, 520.0, 610.0)],
    },
]

OWN_IDS = {s["id"] for s in SECTOR_DEFS}


def load_existing_masks():
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    masks = []
    for b in data.get("buildings", []):
        bid = b.get("id", "")
        if bid in OWN_IDS:
            continue
        if "masks" in b and b["masks"]:
            for m in b["masks"]:
                masks.append((bid, m["minX"], m["maxX"], m["minZ"], m["maxZ"]))
        elif "mask" in b and b["mask"]:
            m = b["mask"]
            masks.append((bid, m["minX"], m["maxX"], m["minZ"], m["maxZ"]))
    return masks


def overlaps_any_box(x0, x1, z0, z1, boxes, pad=1.2):
    for _, bx0, bx1, bz0, bz1 in boxes:
        if x1 >= bx0 - pad and x0 <= bx1 + pad and z1 >= bz0 - pad and z0 <= bz1 + pad:
            return True
    return False


def point_in_any_rect(x, z, rects):
    for x0, x1, z0, z1 in rects:
        if x0 <= x <= x1 and z0 <= z <= z1:
            return True
    return False


def simplify_poly_xz(pts, min_edge=0.22, colinear_cos=0.996):
    """Clean tiny edge jogs and collinear vertices while preserving exact footprint shape."""
    if len(pts) < 3:
        return pts
    # Remove consecutive duplicates / tiny edges
    clean = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) >= min_edge:
            clean.append(p)
    if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < min_edge:
        clean.pop()
    if len(clean) < 3:
        return pts

    # Remove near-collinear middle vertices
    out = []
    n = len(clean)
    for i in range(n):
        p_prev = clean[(i - 1) % n]
        p_cur = clean[i]
        p_next = clean[(i + 1) % n]
        v1x, v1z = p_cur[0] - p_prev[0], p_cur[1] - p_prev[1]
        v2x, v2z = p_next[0] - p_cur[0], p_next[1] - p_cur[1]
        l1 = math.hypot(v1x, v1z)
        l2 = math.hypot(v2x, v2z)
        if l1 < 1e-4 or l2 < 1e-4:
            continue
        dot = (v1x * v2x + v1z * v2z) / (l1 * l2)
        if dot > colinear_cos:
            continue
        out.append(p_cur)
    return out if len(out) >= 3 else clean


def ensure_ccw_blender(pts_xz):
    """
    In Blender local space: bx = wx - ax, by = -(wz - az).
    Ensure positive signed area in (bx, by) so edge u_dir x Z_up always points OUTWARD!
    """
    n = len(pts_xz)
    area2 = 0.0
    for i in range(n):
        x0, y0 = pts_xz[i][0], -pts_xz[i][1]
        x1, y1 = pts_xz[(i + 1) % n][0], -pts_xz[(i + 1) % n][1]
        area2 += x0 * y1 - x1 * y0
    if area2 < 0.0:
        return list(reversed(pts_xz))
    return pts_xz


def compute_obb_xz(pts_xz):
    """Minimum-area oriented bounding box in world (x, z) plane."""
    arr = np.asarray(pts_xz, dtype=np.float64)
    n = len(arr)
    best = None
    for i in range(n):
        dx = arr[(i + 1) % n, 0] - arr[i, 0]
        dz = arr[(i + 1) % n, 1] - arr[i, 1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = arr[:, 0] * ux + arr[:, 1] * uz
        pv = arr[:, 0] * vx + arr[:, 1] * vz
        u0, u1 = float(pu.min()), float(pu.max())
        v0, v1 = float(pv.min()), float(pv.max())
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best["area"]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            # Ensure length >= width (u is always long axis)
            if lu >= lv:
                best = {"area": area, "cx": cx, "cz": cz, "len": lu, "wid": lv, "ux": ux, "uz": uz, "vx": vx, "vz": vz}
            else:
                best = {"area": area, "cx": cx, "cz": cz, "len": lv, "wid": lu, "ux": vx, "uz": vz, "vx": -ux, "vz": -uz}
    return best


def rasterize_tri_grid(grid, x0, z0, step, nx, nz, tri_xz, val=1):
    xs = tri_xz[:, 0]
    zs = tri_xz[:, 1]
    ix0 = max(0, int(math.floor((xs.min() - x0) / step)))
    ix1 = min(nx - 1, int(math.ceil((xs.max() - x0) / step)))
    iz0 = max(0, int(math.floor((zs.min() - z0) / step)))
    iz1 = min(nz - 1, int(math.ceil((zs.max() - z0) / step)))
    if ix0 > ix1 or iz0 > iz1:
        return
    ax, az = float(xs[0]), float(zs[0])
    bx, bz = float(xs[1]), float(zs[1])
    cx, cz = float(xs[2]), float(zs[2])
    den = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
    if abs(den) < 1e-8:
        return
    inv_d = 1.0 / den
    for iz in range(iz0, iz1 + 1):
        pz = z0 + (iz + 0.5) * step
        for ix in range(ix0, ix1 + 1):
            px = x0 + (ix + 0.5) * step
            w0 = ((bz - cz) * (px - cx) + (cx - bx) * (pz - cz)) * inv_d
            w1 = ((cz - az) * (px - cx) + (ax - cx) * (pz - cz)) * inv_d
            w2 = 1.0 - w0 - w1
            if w0 >= -0.02 and w1 >= -0.02 and w2 >= -0.02:
                grid[iz, ix] = val


def dilate_mask(mask, radius_cells=1):
    out = mask.copy()
    nz, nx = mask.shape
    for dz in range(-radius_cells, radius_cells + 1):
        for dx in range(-radius_cells, radius_cells + 1):
            if dx == 0 and dz == 0:
                continue
            ys0 = max(0, -dz)
            ys1 = min(nz, nz - dz)
            xs0 = max(0, -dx)
            xs1 = min(nx, nx - dx)
            out[ys0 + dz : ys1 + dz, xs0 + dx : xs1 + dx] |= mask[ys0:ys1, xs0:xs1]
    return out


def point_in_poly_2d(px, pz, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / ((zj - zi) + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def hgt_from_tiles(tiles_hgt, wx, wz):
    for t in tiles_hgt:
        if t["x0"] <= wx <= t["x0"] + t["size"] and t["z0"] <= wz <= t["z0"] + t["size"]:
            n = t["n"]
            step = t["size"] / (n - 1)
            fx = max(0.0, min(n - 1.0001, (wx - t["x0"]) / step))
            fz = max(0.0, min(n - 1.0001, (wz - t["z0"]) / step))
            i, j = int(fx), int(fz)
            tx, tz = fx - i, fz - j
            h = t["hgt"]
            h00, h10 = float(h[j, i]), float(h[j, i + 1])
            h01, h11 = float(h[j + 1, i]), float(h[j + 1, i + 1])
            if tx + tz <= 1.0:
                return h00 + (h10 - h00) * tx + (h01 - h00) * tz
            return h11 + (h01 - h11) * (1.0 - tx) + (h10 - h11) * (1.0 - tz)
    return 205.0


def extract_sector(sec_def, existing_masks, tile_data_cache):
    boxes = sec_def["boxes"]
    gx0 = min(b[0] for b in boxes) - 24.0
    gx1 = max(b[1] for b in boxes) + 24.0
    gz0 = min(b[2] for b in boxes) - 24.0
    gz1 = max(b[3] for b in boxes) + 24.0

    # Load required tiles
    tiles_hgt = []
    road_pts = []
    driveway_pts = []
    road_tris = []
    raw_buildings = []

    for ix, iz in sec_def["tiles"]:
        if (ix, iz) not in tile_data_cache:
            p = os.path.join(FSB_CACHE, f"{ix}_{iz}.fsb")
            if not os.path.exists(p):
                continue
            hdr, payload = _read_fsb(p)
            secs = hdr["sections"]
            tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
            size = float(hdr.get("size", 500.0))
            n_grid = int(hdr.get("terrainN", 101))
            t_min = float(hdr.get("terrainMin", hdr["yBase"]))
            t_scale = float(hdr.get("terrainScale", 0.04))
            hgt = (t_min + _decode_section(payload, secs["hgt"]).astype(np.float64) * t_scale).reshape(n_grid, n_grid)
            gp = _decode_section(payload, secs["ground_pos"]).astype(np.float64).reshape(-1, 3)
            gi = _decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga = _decode_section(payload, secs["ground_a8"])
            gpos = np.column_stack([tcx + gp[:, 0] * 0.02, float(hdr["yBase"]) + gp[:, 1] * 0.01, tcz + gp[:, 2] * 0.02])
            gtris = gpos[gi]
            gmats = ga[gi[:, 0]]

            cq = _decode_section(payload, secs["collQ"]).astype(np.float64).reshape(-1, 2)
            cc = _decode_section(payload, secs["collCnt"])
            bp = _decode_section(payload, secs["bldg_pos"]).astype(np.float64).reshape(-1, 3)
            bi = _decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
            bpos = np.column_stack([tcx + bp[:, 0] * 0.02, float(hdr["yBase"]) + bp[:, 1] * 0.01, tcz + bp[:, 2] * 0.02])
            btris = bpos[bi]
            # Compute roof vs wall normal Y for btris
            e1 = btris[:, 1] - btris[:, 0]
            e2 = btris[:, 2] - btris[:, 0]
            nx_b = e1[:, 1] * e2[:, 2] - e1[:, 2] * e2[:, 1]
            ny_b = e1[:, 2] * e2[:, 0] - e1[:, 0] * e2[:, 2]
            nz_b = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
            nlen = np.sqrt(nx_b * nx_b + ny_b * ny_b + nz_b * nz_b) + 1e-9
            is_roof = (np.abs(ny_b) / nlen) > 0.45
            bcen = btris.mean(axis=1)
            bymax = btris[:, :, 1].max(axis=1)

            tile_data_cache[(ix, iz)] = {
                "hgt_info": {"x0": tcx - size * 0.5, "z0": tcz - size * 0.5, "size": size, "n": n_grid, "hgt": hgt},
                "tcx": tcx, "tcz": tcz, "gtris": gtris, "gmats": gmats,
                "cq": cq, "cc": cc, "bcen": bcen, "bymax": bymax, "is_roof": is_roof,
            }

        td = tile_data_cache[(ix, iz)]
        tiles_hgt.append(td["hgt_info"])

        # Filter road/driveway ground triangles inside sector ROI
        gt = td["gtris"]
        gm = td["gmats"]
        inb = (
            (gt[:, :, 0].max(axis=1) >= gx0) & (gt[:, :, 0].min(axis=1) <= gx1) &
            (gt[:, :, 2].max(axis=1) >= gz0) & (gt[:, :, 2].min(axis=1) <= gz1)
        )
        gt_roi = gt[inb]
        gm_roi = gm[inb]
        for tri, m in zip(gt_roi, gm_roi):
            mi = int(m)
            if mi == 0:
                road_tris.append(tri[:, [0, 2]])
                road_pts.append((float(tri[:, 0].mean()), float(tri[:, 2].mean())))
                driveway_pts.append((float(tri[:, 0].mean()), float(tri[:, 2].mean())))
            elif mi in (2, 3, 9):
                driveway_pts.append((float(tri[:, 0].mean()), float(tri[:, 2].mean())))

        # Extract candidate building polygons
        cq, cc = td["cq"], td["cc"]
        tcx, tcz = td["tcx"], td["tcz"]
        bcen, bymax, is_roof = td["bcen"], td["bymax"], td["is_roof"]
        off = 0
        for cnt in cc:
            pts = cq[off : off + int(cnt)]
            off += int(cnt)
            wx = tcx + pts[:, 0] * 0.02
            wz = tcz + pts[:, 1] * 0.02
            cx, cz = float(wx.mean()), float(wz.mean())
            if not point_in_any_rect(cx, cz, boxes):
                continue
            x0, x1, z0, z1 = float(wx.min()), float(wx.max()), float(wz.min()), float(wz.max())
            # Must stay strictly clear of existing masks AND forbidden zones!
            if overlaps_any_box(x0, x1, z0, z1, existing_masks, pad=1.6):
                continue
            if overlaps_any_box(x0, x1, z0, z1, FORBIDDEN_BOXES, pad=2.0):
                continue
            area = 0.5 * abs(float(np.dot(wx, np.roll(wz, -1)) - np.dot(wz, np.roll(wx, -1))))
            if area < 14.0:
                continue

            poly_raw = [(float(x), float(z)) for x, z in zip(wx, wz)]
            poly = ensure_ccw_blender(simplify_poly_xz(poly_raw))
            if len(poly) < 3:
                continue
            # RZ12 root fix: if a polygon vertex clips live FSB GM_ASPHALT (mat 0),
            # pull the offending corner(s) inward toward centroid until >=0.5 m clear
            # of the carriageway (prevents building footprints protruding into roads).
            _rd_tris = gt_roi[gm_roi == 0] if len(gt_roi) else []
            if len(_rd_tris):
                def _on_asph(_px, _pz):
                    for _tri in _rd_tris:
                        _x0, _z0 = float(_tri[0, 0]), float(_tri[0, 2])
                        _x1, _z1 = float(_tri[1, 0]), float(_tri[1, 2])
                        _x2, _z2 = float(_tri[2, 0]), float(_tri[2, 2])
                        if (min(_x0, _x1, _x2) - 0.6 <= _px <= max(_x0, _x1, _x2) + 0.6 and
                                min(_z0, _z1, _z2) - 0.6 <= _pz <= max(_z0, _z1, _z2) + 0.6):
                            _d1 = (_px - _x1) * (_z0 - _z1) - (_x0 - _x1) * (_pz - _z1)
                            _d2 = (_px - _x2) * (_z1 - _z2) - (_x1 - _x2) * (_pz - _z2)
                            _d3 = (_px - _x0) * (_z2 - _z0) - (_x2 - _x0) * (_pz - _z0)
                            if not (((_d1 < 0) or (_d2 < 0) or (_d3 < 0)) and ((_d1 > 0) or (_d2 > 0) or (_d3 > 0))):
                                return True
                    return False
                _pcx = sum(pt[0] for pt in poly) / len(poly)
                _pcz = sum(pt[1] for pt in poly) / len(poly)
                _poly_fix = []
                for _px, _pz in poly:
                    for _k in range(16):
                        if not _on_asph(_px, _pz):
                            break
                        _px = _px + 0.10 * (_pcx - _px)
                        _pz = _pz + 0.10 * (_pcz - _pz)
                    _poly_fix.append([round(_px, 2), round(_pz, 2)])
                poly = ensure_ccw_blender(_poly_fix)

            # Exact terrain elevation across footprint
            ys = [hgt_from_tiles(tiles_hgt, px, pz) for px, pz in poly]
            ys.append(hgt_from_tiles(tiles_hgt, cx, cz))
            y_min, y_max, y_cen = min(ys), max(ys), ys[-1]

            # Exact eave & ridge heights from live FSB bldg_pos triangles!
            in_b = (
                (bcen[:, 0] >= x0 - 0.6) & (bcen[:, 0] <= x1 + 0.6) &
                (bcen[:, 2] >= z0 - 0.6) & (bcen[:, 2] <= z1 + 0.6)
            )
            if in_b.any():
                sub_ymax = bymax[in_b]
                sub_roof = is_roof[in_b]
                ridge_y = float(np.percentile(sub_ymax, 98))
                wall_ymax = sub_ymax[~sub_roof]
                eave_y = float(np.percentile(wall_ymax, 92)) if len(wall_ymax) > 0 else (ridge_y - 1.5)
                ridge_h = max(2.6, min(28.0, ridge_y - y_cen))
                eave_h = max(2.4, min(ridge_h, eave_y - y_cen))
            else:
                eave_h = 3.0 if area < 75.0 else 6.5
                ridge_h = eave_h + (0.2 if area < 75.0 else 2.6)

            raw_buildings.append({
                "cx": cx, "cz": cz, "x0": x0, "x1": x1, "z0": z0, "z1": z1,
                "area": area, "poly": poly, "y_min": y_min, "y_max": y_max, "y_cen": y_cen,
                "eave_h": eave_h, "ridge_h": ridge_h,
            })

    # Deduplicate buildings across FSB tile boundaries
    raw_buildings.sort(key=lambda b: -b["area"])
    buildings = []
    for b in raw_buildings:
        dup = False
        for k in buildings:
            if math.hypot(b["cx"] - k["cx"], b["cz"] - k["cz"]) < 2.2:
                dup = True
                break
        if not dup:
            buildings.append(b)

    # Build 0.5 m road clearance grid (strictly 0 live road covering!)
    step = 0.5
    nx = int(math.ceil((gx1 - gx0) / step))
    nz = int(math.ceil((gz1 - gz0) / step))
    road_grid = np.zeros((nz, nx), dtype=np.uint8)
    for tri in road_tris:
        rasterize_tri_grid(road_grid, gx0, gz0, step, nx, nz, tri, val=1)
    road_grid_buf = dilate_mask(road_grid, radius_cells=1)  # 0.5m safety clearance from live asphalt

    bldg_grid = np.zeros((nz, nx), dtype=np.uint8)
    for b in buildings:
        bx0, bx1, bz0, bz1 = b["x0"], b["x1"], b["z0"], b["z1"]
        ix0 = max(0, int((bx0 - gx0) / step))
        ix1 = min(nx - 1, int((bx1 - gx0) / step))
        iz0 = max(0, int((bz0 - gz0) / step))
        iz1 = min(nz - 1, int((bz1 - gz0) / step))
        poly = b["poly"]
        for iz in range(iz0, iz1 + 1):
            pz = gz0 + (iz + 0.5) * step
            for ix in range(ix0, ix1 + 1):
                px = gx0 + (ix + 0.5) * step
                if point_in_poly_2d(px, pz, poly):
                    bldg_grid[iz, ix] = 1
    bldg_grid_buf = dilate_mask(bldg_grid, radius_cells=1)

    road_arr = np.asarray(road_pts, dtype=np.float64) if road_pts else np.zeros((0, 2))
    drv_arr = np.asarray(driveway_pts, dtype=np.float64) if driveway_pts else np.zeros((0, 2))

    def dist_to_arr(arr, x, z):
        if len(arr) == 0:
            return 999.0, 0.0, 0.0
        d2 = (arr[:, 0] - x) ** 2 + (arr[:, 1] - z) ** 2
        idx = int(np.argmin(d2))
        return math.sqrt(float(d2[idx])), float(arr[idx, 0]), float(arr[idx, 1])

    def cell_is_clear(wx, wz, use_bldg_buf=False):
        ix = int((wx - gx0) / step)
        iz = int((wz - gz0) / step)
        if ix < 0 or ix >= nx or iz < 0 or iz >= nz:
            return False
        bg = bldg_grid_buf if use_bldg_buf else bldg_grid
        return (road_grid_buf[iz, ix] == 0) and (bg[iz, ix] == 0)

    def cell_is_building(wx, wz):
        ix = int((wx - gx0) / step)
        iz = int((wz - gz0) / step)
        if ix < 0 or ix >= nx or iz < 0 or iz >= nz:
            return False
        return bldg_grid[iz, ix] != 0

    def rect_is_clear(cx, cz, ux, uz, vx, vz, half_u, half_v, samples_u=5, samples_v=3, use_bldg_buf=False):
        for iu in range(samples_u):
            su = -half_u + (2.0 * half_u) * (iu / max(1, samples_u - 1))
            for iv in range(samples_v):
                sv = -half_v + (2.0 * half_v) * (iv / max(1, samples_v - 1))
                px = cx + ux * su + vx * sv
                pz = cz + uz * su + vz * sv
                if not cell_is_clear(px, pz, use_bldg_buf=use_bldg_buf):
                    return False
        return True

    used_court_grid = np.zeros((nz, nx), dtype=np.uint8)

    def mark_court_used(cx, cz, ux, uz, vx, vz, half_u, half_v):
        nu = max(3, int(half_u * 4) + 1)
        nv = max(3, int(half_v * 4) + 1)
        for iu in range(nu):
            su = -half_u + (2.0 * half_u) * (iu / max(1, nu - 1))
            for iv in range(nv):
                sv = -half_v + (2.0 * half_v) * (iv / max(1, nv - 1))
                px = cx + ux * su + vx * sv
                pz = cz + uz * su + vz * sv
                ixc, izc = int((px - gx0) / step), int((pz - gz0) / step)
                if 0 <= ixc < nx and 0 <= izc < nz:
                    used_court_grid[izc, ixc] = 1

    def rect_is_court_free(cx, cz, ux, uz, vx, vz, half_u, half_v, samples_u=5, samples_v=3):
        for iu in range(samples_u):
            su = -half_u + (2.0 * half_u) * (iu / max(1, samples_u - 1))
            for iv in range(samples_v):
                sv = -half_v + (2.0 * half_v) * (iv / max(1, samples_v - 1))
                px = cx + ux * su + vx * sv
                pz = cz + uz * su + vz * sv
                ixc, izc = int((px - gx0) / step), int((pz - gz0) / step)
                if ixc < 0 or ixc >= nx or izc < 0 or izc >= nz:
                    return False
                if road_grid_buf[izc, ixc] != 0 or bldg_grid[izc, ixc] != 0 or used_court_grid[izc, ixc] != 0:
                    return False
        return True

    # Classify buildings, orient garages toward nearest road/driveway, and synthesize 0-road-covering courtyards!
    anc_x, anc_z = sec_def["anchor"]
    anc_y = hgt_from_tiles(tiles_hgt, anc_x, anc_z)
    comm_zones = sec_def.get("commercial_zones", [])

    enriched = []
    courtyard_pads = []
    parking_strips = []
    footpaths = []
    courtyard_props = []

    for idx_b, b in enumerate(buildings):
        obb = compute_obb_xz(b["poly"])
        rect_ratio = b["area"] / max(1.0, obb["area"])
        L, W = obb["len"], obb["wid"]
        eh, rh = b["eave_h"], b["ridge_h"]
        d_road, rx, rz = dist_to_arr(road_arr, b["cx"], b["cz"])
        d_drv, dx_n, dz_n = dist_to_arr(drv_arr, b["cx"], b["cz"])

        # Determine which side (+v or -v of OBB) faces the nearest driveway/road!
        p_pos_x = obb["cx"] + obb["vx"] * (W * 0.5 + 1.8)
        p_pos_z = obb["cz"] + obb["vz"] * (W * 0.5 + 1.8)
        p_neg_x = obb["cx"] - obb["vx"] * (W * 0.5 + 1.8)
        p_neg_z = obb["cz"] - obb["vz"] * (W * 0.5 + 1.8)
        dp_pos, _, _ = dist_to_arr(drv_arr, p_pos_x, p_pos_z)
        dp_neg, _, _ = dist_to_arr(drv_arr, p_neg_x, p_neg_z)
        front_sign = 1.0 if dp_pos <= dp_neg else -1.0
        # Flip v so +v ALWAYS points toward the front/road/driveway (and keep right-handed!)
        vx = obb["vx"] * front_sign
        vz = obb["vz"] * front_sign
        ux, uz = obb["ux"], obb["uz"]

        # Building archetype classification
        is_low_garage = (
            (rh <= 4.35 and W <= 8.5 and b["area"] <= 260.0)
            or (eh <= 3.45 and W <= 7.8 and L >= 5.2 and rect_ratio >= 0.78)
            or (b["area"] <= 68.0 and rh <= 5.0 and W <= 7.2)
        )
        in_comm = point_in_any_rect(b["cx"], b["cz"], comm_zones)

        if is_low_garage:
            kind = "garage_row"
            eh = min(2.85, max(2.55, eh))
            rh = eh + 0.18
            roof_type = "mono_garage"
        elif b["area"] >= 460.0 or (in_comm and b["area"] >= 260.0):
            kind = "commercial_hall"
            eh = max(6.2, min(14.5, eh))
            rh = max(eh + 0.25, min(16.0, rh))
            roof_type = "flat" if (rh - eh) < 1.2 or b["area"] >= 600.0 else "gable"
        elif rh >= 12.2 and L <= 28.0 and rect_ratio < 0.85:
            kind = "punkthaus"
            eh = max(11.5, eh)
            rh = eh + 0.35
            roof_type = "flat"
        elif L >= 23.0 and W <= 16.5 and rh >= 7.8:
            kind = "zeilenbau_apt"
            eh = max(8.2, min(14.0, eh))
            roof_type = "gable" if (rh - eh) >= 0.85 else "flat"
            if roof_type == "gable":
                rh = max(eh + 2.4, min(eh + 4.4, rh))
            else:
                rh = eh + 0.35
        elif in_comm and d_road <= 26.0 and b["area"] >= 95.0:
            kind = "corner_shop"
            eh = max(6.0, min(11.5, eh))
            roof_type = "gable" if (rect_ratio >= 0.80 and (rh - eh) >= 0.7) else ("hip" if (rh - eh) >= 0.7 else "flat")
            if roof_type != "flat":
                rh = max(eh + 2.2, min(eh + 4.5, rh))
        else:
            kind = "residential_house"
            eh = max(5.2, min(11.5, eh))
            if (rh - eh) < 0.65 and b["area"] > 220.0:
                roof_type = "flat"
                rh = eh + 0.30
            elif rect_ratio >= 0.84 and len(b["poly"]) <= 6:
                roof_type = "gable"
                rh = max(eh + 2.2, min(eh + 4.3, rh))
            else:
                roof_type = "hip" if (rh - eh) >= 0.75 else "flat"
                rh = max(eh + 2.0, min(eh + 4.0, rh)) if roof_type == "hip" else (eh + 0.30)

        # Pick authentic Baunatal facade & roof materials deterministically
        hseed = (int(abs(b["cx"] * 7.3)) * 313 + int(abs(b["cz"] * 11.7)) * 977 + idx_b * 17) & 0xFFFF
        bias = sec_def["palette_bias"]
        if kind == "garage_row":
            wall_mat = "klinker_red" if (hseed % 3 == 0) else ("stucco_cream" if (hseed % 3 == 1) else "stucco_white")
            roof_mat = "concrete_plinth"
        elif kind == "punkthaus":
            wall_mat = "stucco_white" if (hseed % 2 == 0) else "stucco_cream"
            roof_mat = "concrete_plinth"
        elif kind == "zeilenbau_apt":
            if bias == "zeilenbau_erlenbach":
                wall_mat = "stucco_cream" if (hseed % 3 != 0) else "stucco_white"
                roof_mat = "roof_slate"
            else:
                wall_mat = ["stucco_cream", "stucco_white", "klinker_red", "stucco_ochre"][hseed % 4]
                roof_mat = "roof_slate" if (hseed % 2 == 0) else "roof_clay"
        elif kind == "commercial_hall":
            wall_mat = "stucco_white" if (hseed % 3 == 0) else ("stucco_grey" if (hseed % 3 == 1) else "klinker_buff")
            roof_mat = "concrete_plinth" if roof_type == "flat" else "roof_slate"
        elif kind == "corner_shop":
            wall_mat = ["stucco_cream", "stucco_ochre", "stucco_white", "klinker_buff"][hseed % 4]
            roof_mat = "roof_clay" if (hseed % 3 != 0) else "roof_slate"
        else:
            if bias in ("kasseler_corridor", "altenritter_north"):
                wall_mat = ["stucco_cream", "stucco_white", "stucco_ochre", "klinker_red", "klinker_buff"][hseed % 5]
                roof_mat = "roof_clay" if (hseed % 3 != 0) else "roof_slate"
            else:
                wall_mat = ["stucco_white", "stucco_cream", "stucco_grey", "klinker_red", "stucco_ochre"][hseed % 5]
                roof_mat = "roof_slate" if (hseed % 2 == 0) else "roof_clay"

        # Surgical tight per-building mask (padded +0.6 m so stock LOD2 shell is 100% cleared!)
        mask = {
            "minX": round(b["x0"] - 0.6, 2),
            "maxX": round(b["x1"] + 0.6, 2),
            "minZ": round(b["z0"] - 0.6, 2),
            "maxZ": round(b["z1"] + 0.6, 2),
        }

        # Exact garage door orientation: single-stall garages open on SHORT end (+u/-u);
        # multi-bay garage rows open on LONG side (+v/-v); square garages pick nearest open driveway side!
        door_ux, door_uz = ux, uz
        door_vx, door_vz = vx, vz
        door_len, door_dep = L, W
        if kind == "garage_row":
            def _eval_face(f_ux, f_uz, f_vx, f_vz, f_len, f_dep):
                # Check midpoint 1.3m outside face: reject if blocked by an adjacent building/garage!
                tx = obb["cx"] + f_vx * (f_dep * 0.5 + 1.3)
                tz = obb["cz"] + f_vz * (f_dep * 0.5 + 1.3)
                blocked = cell_is_building(tx, tz) or cell_is_building(
                    obb["cx"] + f_vx * (f_dep * 0.5 + 0.7),
                    obb["cz"] + f_vz * (f_dep * 0.5 + 0.7),
                )
                d_to_drv, _, _ = dist_to_arr(drv_arr, tx, tz)
                score = d_to_drv + (500.0 if blocked else 0.0)
                return score, (f_ux, f_uz, f_vx, f_vz, f_len, f_dep)

            if W <= 4.35 and L >= 4.4:
                # Single-stall garage: doors MUST face out a short end (car parks lengthwise!)
                cands = [
                    _eval_face(-obb["vx"], -obb["vz"],  obb["ux"],  obb["uz"], W, L),
                    _eval_face( obb["vx"],  obb["vz"], -obb["ux"], -obb["uz"], W, L),
                ]
            elif L >= 7.5 and W >= 4.35:
                # Multi-bay garage row: doors face out a long side
                cands = [
                    _eval_face( obb["ux"],  obb["uz"],  obb["vx"],  obb["vz"], L, W),
                    _eval_face(-obb["ux"], -obb["uz"], -obb["vx"], -obb["vz"], L, W),
                ]
            else:
                # Square / double garage: evaluate all 4 faces, pick open side closest to driveway
                cands = [
                    _eval_face( obb["ux"],  obb["uz"],  obb["vx"],  obb["vz"], L, W),
                    _eval_face(-obb["ux"], -obb["uz"], -obb["vx"], -obb["vz"], L, W),
                    _eval_face(-obb["vx"], -obb["vz"],  obb["ux"],  obb["uz"], W, L),
                    _eval_face( obb["vx"],  obb["vz"], -obb["ux"], -obb["uz"], W, L),
                ]
            cands.sort(key=lambda t: t[0])
            door_ux, door_uz, door_vx, door_vz, door_len, door_dep = cands[0][1]

        b_out = {
            "idx": idx_b,
            "kind": kind,
            "roof_type": roof_type,
            "wall_mat": wall_mat,
            "roof_mat": roof_mat,
            "seed": hseed,
            "cx": round(b["cx"], 2),
            "cz": round(b["cz"], 2),
            "y_min": round(b["y_min"], 3),
            "y_max": round(b["y_max"], 3),
            "y_cen": round(b["y_cen"], 3),
            "eave_h": round(eh, 2),
            "ridge_h": round(rh, 2),
            "area": round(b["area"], 1),
            "rect_ratio": round(rect_ratio, 3),
            "obb": {
                "cx": round(obb["cx"], 2), "cz": round(obb["cz"], 2),
                "len": round(L, 2), "wid": round(W, 2),
                "ux": round(ux, 5), "uz": round(uz, 5),
                "vx": round(vx, 5), "vz": round(vz, 5),
                "door_ux": round(door_ux, 5), "door_uz": round(door_uz, 5),
                "door_vx": round(door_vx, 5), "door_vz": round(door_vz, 5),
                "door_len": round(door_len, 2), "door_dep": round(door_dep, 2),
            },
            "poly": [[round(p[0], 2), round(p[1], 2)] for p in b["poly"]],
            "mask": mask,
            "d_road": round(d_road, 1),
            "near_drv": [round(dx_n, 2), round(dz_n, 2)],
        }
        enriched.append(b_out)

        # === SYNTHESIZE AUTHENTIC ZERO-ROAD-COVERING INNER COURTYARD (INNENHOF) ELEMENTS ===
        # 1. Paved garage apron + flanking parking bays strictly outside live FSB roads!
        if kind == "garage_row":
            # Place paved apron cleanly in front of the actual garage doors (+door_v)
            for try_d in (4.8, 3.8, 2.8, 2.0, 1.4):
                tx = obb["cx"] + door_vx * (door_dep * 0.5 + try_d * 0.5 + 0.35)
                tz = obb["cz"] + door_vz * (door_dep * 0.5 + try_d * 0.5 + 0.35)
                if rect_is_clear(tx, tz, door_ux, door_uz, door_vx, door_vz, max(0.8, door_len * 0.45), try_d * 0.44):
                    courtyard_pads.append({
                        "cx": round(tx, 2), "cz": round(tz, 2),
                        "ux": round(door_ux, 5), "uz": round(door_uz, 5),
                        "vx": round(door_vx, 5), "vz": round(door_vz, 5),
                        "len": round(door_len + 0.25, 2), "wid": round(try_d, 2),
                        "mat": "courtyard_asphalt" if try_d >= 3.2 else "courtyard_pavers",
                        "y": round(hgt_from_tiles(tiles_hgt, tx, tz), 3),
                    })
                    break
            # Try adding visitor parking bay strip beside multi-bay garages
            if door_len >= 5.5:
                for side_sign in (1.0, -1.0):
                    stalls = 3
                    p_len = stalls * 2.55
                    p_wid = 4.85
                    pcx = obb["cx"] + door_ux * (door_len * 0.5 + p_len * 0.5 + 1.0) * side_sign
                    pcz = obb["cz"] + door_uz * (door_len * 0.5 + p_len * 0.5 + 1.0) * side_sign
                    if rect_is_court_free(pcx, pcz, door_ux, door_uz, door_vx, door_vz, p_len * 0.50, p_wid * 0.50, 5, 4):
                        parking_strips.append({
                            "cx": round(pcx, 2), "cz": round(pcz, 2),
                            "ux": round(door_ux, 5), "uz": round(door_uz, 5),
                            "vx": round(door_vx, 5), "vz": round(door_vz, 5),
                            "stalls": stalls, "stall_w": 2.55, "bay_d": p_wid,
                            "y": round(hgt_from_tiles(tiles_hgt, pcx, pcz), 3),
                        })
                        mark_court_used(pcx, pcz, door_ux, door_uz, door_vx, door_vz, p_len * 0.54, p_wid * 0.54)
                        break

        # 2. Residential apartment / Zeilenbau / Punkthaus / Commercial rear & front courtyard parking + footpaths + furniture!
        if kind in ("zeilenbau_apt", "punkthaus", "residential_house", "corner_shop", "commercial_hall") and L >= 8.5:
            # Entrance footpath on front side (+v) AND rear courtyard side (-v) for apartment slabs!
            sides_for_path = (1.0, -1.0) if kind in ("zeilenbau_apt", "punkthaus") else (1.0,)
            for p_side in sides_for_path:
                for f_len in (5.0, 3.6, 2.4, 1.6):
                    fcx = obb["cx"] + vx * (p_side * (W * 0.5 + f_len * 0.5 + 0.35))
                    fcz = obb["cz"] + vz * (p_side * (W * 0.5 + f_len * 0.5 + 0.35))
                    if rect_is_clear(fcx, fcz, ux, uz, vx * p_side, vz * p_side, 0.85, f_len * 0.45, 3, 4):
                        footpaths.append({
                            "cx": round(fcx, 2), "cz": round(fcz, 2),
                            "ux": round(ux, 5), "uz": round(uz, 5),
                            "vx": round(vx * p_side, 5), "vz": round(vz * p_side, 5),
                            "len": 1.80, "wid": round(f_len, 2),
                            "y": round(hgt_from_tiles(tiles_hgt, fcx, fcz), 3),
                        })
                        break

            # Courtyard parking bays on front or courtyard side for multi-family & commercial buildings
            if kind in ("zeilenbau_apt", "punkthaus", "commercial_hall") or (kind in ("residential_house", "corner_shop") and L >= 11.0):
                stalls = min(7 if kind == "commercial_hall" else 6, max(2, int(L // 3.8)))
                p_len = stalls * 2.55
                p_wid = 4.80
                for side_v in (-1.0, 1.0):
                    for offset_d in (W * 0.5 + 5.2, W * 0.5 + 3.4, W * 0.5 + 7.2):
                        pcx = obb["cx"] + vx * (side_v * offset_d)
                        pcz = obb["cz"] + vz * (side_v * offset_d)
                        if rect_is_court_free(pcx, pcz, ux, uz, vx * side_v, vz * side_v, p_len * 0.49, p_wid * 0.49, 6, 4):
                            parking_strips.append({
                                "cx": round(pcx, 2), "cz": round(pcz, 2),
                                "ux": round(ux, 5), "uz": round(uz, 5),
                                "vx": round(vx * side_v, 5), "vz": round(vz * side_v, 5),
                                "stalls": stalls, "stall_w": 2.55, "bay_d": p_wid,
                                "y": round(hgt_from_tiles(tiles_hgt, pcx, pcz), 3),
                            })
                            mark_court_used(pcx, pcz, ux, uz, vx * side_v, vz * side_v, p_len * 0.54, p_wid * 0.54)
                            break
                    else:
                        continue
                    break

            # Rear/courtyard low hedge, fence, waste-bin enclosure (Muellbox), bench & bike rack!
            if kind in ("zeilenbau_apt", "punkthaus", "residential_house"):
                h_len = min(L * 0.55, 11.0)
                hcx = obb["cx"] - vx * (W * 0.5 + 1.55)
                hcz = obb["cz"] - vz * (W * 0.5 + 1.55)
                if rect_is_court_free(hcx, hcz, ux, uz, vx, vz, h_len * 0.48, 0.50, 5, 2):
                    courtyard_props.append({
                        "type": "hedge" if (hseed % 3 != 0) else "fence",
                        "cx": round(hcx, 2), "cz": round(hcz, 2),
                        "ux": round(ux, 5), "uz": round(uz, 5),
                        "vx": round(vx, 5), "vz": round(vz, 5),
                        "len": round(h_len, 2),
                        "y": round(hgt_from_tiles(tiles_hgt, hcx, hcz), 3),
                    })
                    mark_court_used(hcx, hcz, ux, uz, vx, vz, h_len * 0.50, 0.55)
                # Waste-bin enclosure + bench/bike-rack near entrance corner of multi-family blocks
                if kind in ("zeilenbau_apt", "punkthaus") or (hseed % 2 == 0 and L >= 12.0):
                    bcx = obb["cx"] + ux * (L * 0.32) + vx * (W * 0.5 + 1.55)
                    bcz = obb["cz"] + uz * (L * 0.32) + vz * (W * 0.5 + 1.55)
                    if rect_is_court_free(bcx, bcz, ux, uz, vx, vz, 1.35, 0.85, 3, 3):
                        courtyard_props.append({
                            "type": "waste_bins",
                            "cx": round(bcx, 2), "cz": round(bcz, 2),
                            "ux": round(ux, 5), "uz": round(uz, 5),
                            "vx": round(vx, 5), "vz": round(vz, 5),
                            "y": round(hgt_from_tiles(tiles_hgt, bcx, bcz), 3),
                        })
                        mark_court_used(bcx, bcz, ux, uz, vx, vz, 1.4, 0.9)
                    scx = obb["cx"] - ux * (L * 0.28) + vx * (W * 0.5 + 1.65)
                    scz = obb["cz"] - uz * (L * 0.28) + vz * (W * 0.5 + 1.65)
                    if rect_is_court_free(scx, scz, ux, uz, vx, vz, 1.15, 0.80, 3, 3):
                        courtyard_props.append({
                            "type": "bench_bikes" if kind in ("zeilenbau_apt", "punkthaus") else "bench",
                            "cx": round(scx, 2), "cz": round(scz, 2),
                            "ux": round(ux, 5), "uz": round(uz, 5),
                            "vx": round(vx, 5), "vz": round(vz, 5),
                            "y": round(hgt_from_tiles(tiles_hgt, scx, scz), 3),
                        })
                        mark_court_used(scx, scz, ux, uz, vx, vz, 1.2, 0.85)

    counts = {}
    for b in enriched:
        counts[b["kind"]] = counts.get(b["kind"], 0) + 1

    print(
        f"  [SECTOR] {sec_def['id']:44s}: bldgs={len(enriched):3d} {counts} | "
        f"aprons={len(courtyard_pads):2d} park_strips={len(parking_strips):2d} "
        f"paths={len(footpaths):2d} props={len(courtyard_props):3d}"
    )

    return {
        "id": sec_def["id"],
        "title": sec_def["title"],
        "anchor": [anc_x, anc_z],
        "anchor_y": round(anc_y, 3),
        "radius": sec_def["radius"],
        "tiles": sec_def["tiles"],
        "buildings": enriched,
        "courtyard_pads": courtyard_pads,
        "parking_strips": parking_strips,
        "footpaths": footpaths,
        "courtyard_props": courtyard_props,
    }


def main():
    existing_masks = load_existing_masks()
    print(f"Loaded {len(existing_masks)} existing landmark masks from landmarks.json")
    tile_cache = {}
    sectors = []
    tot_b = 0
    tot_g = 0
    tot_p = 0
    for sd in SECTOR_DEFS:
        sec = extract_sector(sd, existing_masks, tile_cache)
        sectors.append(sec)
        tot_b += len(sec["buildings"])
        tot_g += sum(1 for b in sec["buildings"] if b["kind"] == "garage_row")
        tot_p += sum(ps["stalls"] for ps in sec["parking_strips"])

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({"sectors": sectors}, f, indent=1, ensure_ascii=True)
    print(
        f"\nSaved {OUT_JSON}: {len(sectors)} sectors | {tot_b} real unmodeled buildings "
        f"(incl. {tot_g} garage rows) | {tot_p} courtyard parking stalls!"
    )


if __name__ == "__main__":
    main()
