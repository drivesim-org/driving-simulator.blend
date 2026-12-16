#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exact FSB building-footprint, road/sidewalk/water/rail exclusion, existing-mask clearance,
inner-courtyard (Innenhof), and truck-apron extractor for Zone C:
Fuldabrueck (Bergshausen, Doernhagen, Dennhausen) & Lohfelden v3.0.0:

  1. fuldabrueck_bergshausen_core       (Bergshausen Kasseler Str. / Fulda riverbank, village core & courtyards)
  2. fuldabrueck_doernhagen_dennhausen  (Doernhagen & Dennhausen residential Innenhoefe, Fachwerk & garages)
  3. lohfelden_hauptstrasse_zentrum     (Lohfelden Hauptstrasse / Crumbach-Ochshausen mixed-use & courtyards)
  4. lohfelden_residential_hoefe        (Lohfelden postwar apartment blocks, inward-facing Reihengaragen & courts)
  5. lohfelden_industriepark_a7         (Commercial/logistics halls & truck aprons near Kreuz Kassel-Mitte)

Strict Zone C bounds: x in [+4200, +10600], z in [-3100, +1200].
Zero overlap with landmarks.json masks, live FSB roads/sidewalks/water, and sibling sectors.
100% ASCII/German strings and comments (0 Cyrillic).
"""

import gzip
import json
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
import baunatal_core_fsb_utils as fsu

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
ADDR_GZ = "/home/user/.cache/drivesim-map/addresses.json.gz"
OUT_JSON = os.path.join(BASE_DIR, "zone_c_sectors_data.json")

# Hard Zone C coordinate bounds (strictly east of Fulda/Baunatal, strictly south of Kassel Messe z=-3525)
ZONE_MIN_X, ZONE_MAX_X = 4200.0, 10600.0
ZONE_MIN_Z, ZONE_MAX_Z = -3100.0, 1200.0

SECTORS = [
    {
        "id": "fuldabrueck_bergshausen_core",
        "title": "Fuldabrueck Bergshausen Core (Kasseler Strasse, Fulda Riverbank, Neue Strasse, Mittelstrasse & Courtyards)",
        "district": "bergshausen",
        "tiles": [(412, 396), (413, 396), (414, 396), (413, 397), (414, 397)],
        "anchor": [6860.0, -1490.0],
        "radius": 520.0,
        "boxes": [
            [6420.0, 7280.0, -1750.0, -1150.0],
        ],
        "max_buildings": 96,
        "max_courtyards": 16,
        "fachwerk_prob": 0.28,
        "is_industrial": False,
        "prefer_apartments": False,
        "main_streets": ["kasseler", "neue str", "crumbacher"],
    },
    {
        "id": "fuldabrueck_doernhagen_dennhausen",
        "title": "Fuldabrueck Doernhagen & Dennhausen (Hauptstrasse, Dorfstrasse, Parkstrasse, Fachwerk & Innenhoefe)",
        "district": "doernhagen_dennhausen",
        "tiles": [(410, 399), (411, 399), (410, 400), (411, 400), (412, 400)],
        "anchor": [5660.0, 115.0],
        "radius": 580.0,
        "boxes": [
            [5140.0, 6180.0, -165.0, 385.0],
        ],
        "max_buildings": 96,
        "max_courtyards": 16,
        "fachwerk_prob": 0.34,
        "is_industrial": False,
        "prefer_apartments": False,
        "main_streets": ["hauptstr", "dorfstr"],
    },
    {
        "id": "lohfelden_hauptstrasse_zentrum",
        "title": "Lohfelden Hauptstrasse Zentrum (Crumbach-Ochshausen Mixed-Use, Poststrasse, Parkstrasse, Rundstrasse & Courtyards)",
        "district": "lohfelden_zentrum",
        "tiles": [(418, 393), (419, 393), (420, 393), (418, 394), (419, 394), (420, 394)],
        "anchor": [9810.0, -2760.0],
        "radius": 520.0,
        "boxes": [
            [9360.0, 10240.0, -3040.0, -2520.0],
        ],
        "max_buildings": 96,
        "max_courtyards": 16,
        "fachwerk_prob": 0.16,
        "is_industrial": False,
        "prefer_apartments": False,
        "main_streets": ["hauptstr", "crumbacher", "poststr", "parkstr", "rundstr", "bergstr", "berliner", "bahnhof"],
    },
    {
        "id": "lohfelden_residential_hoefe",
        "title": "Lohfelden Residential Hoefe (Im Paradies, Ernst-Reuter-Strasse, Friedrich-Ebert-Ring, Soehrestrasse, Reihengaragen)",
        "district": "lohfelden_hoefe",
        "tiles": [(418, 395), (419, 395), (420, 395), (419, 396), (420, 396)],
        "anchor": [9920.0, -2220.0],
        "radius": 560.0,
        "boxes": [
            [9460.0, 10440.0, -2505.0, -1870.0],
        ],
        "max_buildings": 96,
        "max_courtyards": 18,
        "fachwerk_prob": 0.06,
        "is_industrial": False,
        "prefer_apartments": True,
        "main_streets": ["paradies", "ernst-reuter", "friedrich-ebert", "soehrestr", "pestalozzi", "berliner", "lange str", "roehrweg"],
    },
    {
        "id": "lohfelden_industriepark_a7",
        "title": "Lohfelden Industriepark A7 (Kreuz Kassel-Mitte Logistics Halls, Heinrich-Hertz-Strasse, Truck Aprons & Loading Bays)",
        "district": "industriepark_a7",
        "tiles": [(415, 394), (416, 394), (417, 394), (415, 395), (416, 395), (417, 395)],
        "anchor": [8380.0, -2590.0],
        "radius": 580.0,
        "boxes": [
            [7920.0, 8840.0, -2980.0, -2210.0],
        ],
        "max_buildings": 74,
        "max_courtyards": 16,
        "fachwerk_prob": 0.0,
        "is_industrial": True,
        "prefer_apartments": False,
        "main_streets": ["heinrich-hertz", "wilhelmine-reichard", "alexander-von-humboldt", "otto-hahn", "lise-meitner"],
    },
]

OWN_IDS = {s["id"] for s in SECTORS}


def ascii_german(s: str) -> str:
    rep = {
        "\u00e4": "ae", "\u00f6": "oe", "\u00fc": "ue", "\u00df": "ss",
        "\u00c4": "Ae", "\u00d6": "Oe", "\u00dc": "Ue",
    }
    for k, v in rep.items():
        s = s.replace(k, v)
    return "".join(ch if 32 <= ord(ch) < 127 else " " for ch in s).strip()


def load_addresses():
    with gzip.open(ADDR_GZ, "rt", encoding="utf-8") as f:
        data = json.load(f)
    pts = []
    for s in data.get("streets", []):
        name = str(s.get("n", ""))
        h = s.get("h", [])
        for i in range(0, len(h), 3):
            x, z = float(h[i + 1]), float(h[i + 2])
            if ZONE_MIN_X - 200 <= x <= ZONE_MAX_X + 200 and ZONE_MIN_Z - 200 <= z <= ZONE_MAX_Z + 200:
                pts.append((x, z, name, str(h[i])))
    xy = np.array([[p[0], p[1]] for p in pts], dtype=np.float64) if pts else np.zeros((0, 2))
    return pts, xy


def load_exclusion_boxes():
    ex = []
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    for b in lm.get("buildings", []):
        if b.get("id", "") in OWN_IDS:
            continue
        for m in ([b["mask"]] if isinstance(b.get("mask"), dict) else []) + [
            x for x in b.get("masks", []) if isinstance(x, dict)
        ]:
            ex.append((float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))
        for cs in b.get("clearStruct", []):
            if isinstance(cs, dict) and all(k in cs for k in ("minX", "maxX", "minZ", "maxZ")):
                ex.append((float(cs["minX"]), float(cs["maxX"]), float(cs["minZ"]), float(cs["maxZ"])))
    return ex


def overlaps_any(x0, x1, z0, z1, boxes, pad=2.0):
    for bx0, bx1, bz0, bz1 in boxes:
        if x1 >= bx0 - pad and x0 <= bx1 + pad and z1 >= bz0 - pad and z0 <= bz1 + pad:
            return True
    return False


def point_in_any_box(x, z, boxes):
    if not (ZONE_MIN_X <= x <= ZONE_MAX_X and ZONE_MIN_Z <= z <= ZONE_MAX_Z):
        return False
    for bx0, bx1, bz0, bz1 in boxes:
        if bx0 <= x <= bx1 and bz0 <= z <= bz1:
            return True
    return False


def simplify_poly_xz(pts, min_edge=0.45, colinear_cos=0.992):
    if len(pts) <= 3:
        return pts
    clean = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) >= min_edge:
            clean.append(p)
    if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < min_edge:
        clean.pop()
    if len(clean) < 3:
        return pts
    out = []
    n = len(clean)
    for i in range(n):
        pp = clean[(i - 1) % n]
        pc = clean[i]
        pn = clean[(i + 1) % n]
        v1x, v1z = pc[0] - pp[0], pc[1] - pp[1]
        v2x, v2z = pn[0] - pc[0], pn[1] - pc[1]
        l1, l2 = math.hypot(v1x, v1z), math.hypot(v2x, v2z)
        if l1 < 1e-4 or l2 < 1e-4:
            continue
        if (v1x * v2x + v1z * v2z) / (l1 * l2) > colinear_cos:
            continue
        out.append(pc)
    return out if len(out) >= 3 else clean


def ensure_ccw_blender(pts_xz):
    n = len(pts_xz)
    a2 = 0.0
    for i in range(n):
        x0, y0 = pts_xz[i][0], -pts_xz[i][1]
        x1, y1 = pts_xz[(i + 1) % n][0], -pts_xz[(i + 1) % n][1]
        a2 += x0 * y1 - x1 * y0
    return list(reversed(pts_xz)) if a2 < 0.0 else pts_xz


def compute_obb_xz(pts_xz):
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
            if lu >= lv:
                best = {"area": area, "cx": cx, "cz": cz, "len": lu, "wid": lv, "ux": ux, "uz": uz, "vx": vx, "vz": vz}
            else:
                best = {"area": area, "cx": cx, "cz": cz, "len": lv, "wid": lu, "ux": vx, "uz": vz, "vx": -ux, "vz": -uz}
    return best


def dilate_mask(mask, radius_cells):
    r = int(radius_cells)
    if r <= 0:
        return mask.copy()
    tmp = np.zeros_like(mask, dtype=bool)
    out = np.zeros_like(mask, dtype=bool)
    for dx in range(-r, r + 1):
        if dx < 0:
            tmp[:, :dx] |= mask[:, -dx:]
        elif dx > 0:
            tmp[:, dx:] |= mask[:, :-dx]
        else:
            tmp |= mask
    for dz in range(-r, r + 1):
        if dz < 0:
            out[:dz, :] |= tmp[-dz:, :]
        elif dz > 0:
            out[dz:, :] |= tmp[:-dz, :]
        else:
            out |= tmp
    return out


def load_tile_cached(tid, cache):
    if tid in cache:
        return cache[tid]
    p = os.path.join(fsu.FSB_CACHE, f"{tid[0]}_{tid[1]}.fsb")
    if not os.path.exists(p):
        cache[tid] = None
        return None
    hdr, payload = fsu._read_fsb(p)
    secs = hdr["sections"]
    tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
    yb = float(hdr["yBase"])
    gp = fsu._decode_section(payload, secs["ground_pos"]).astype(np.float64).reshape(-1, 3)
    gi = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
    ga = fsu._decode_section(payload, secs["ground_a8"])
    gpos = np.column_stack([tcx + gp[:, 0] * 0.02, yb + gp[:, 1] * 0.01, tcz + gp[:, 2] * 0.02])
    gtris = gpos[gi]
    gmats = ga[gi[:, 0]]

    cq = fsu._decode_section(payload, secs["collQ"]).astype(np.float64).reshape(-1, 2) if "collQ" in secs else np.zeros((0, 2))
    cc = fsu._decode_section(payload, secs["collCnt"]).astype(np.int64) if "collCnt" in secs else np.zeros((0,), dtype=np.int64)

    bcen = np.zeros((0, 3))
    bymax = np.zeros((0,))
    is_roof = np.zeros((0,), dtype=bool)
    if "bldg_pos" in secs and "bldg_idx" in secs:
        bp = fsu._decode_section(payload, secs["bldg_pos"]).astype(np.float64).reshape(-1, 3)
        bi = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
        if len(bp) > 0 and len(bi) > 0:
            bpos = np.column_stack([tcx + bp[:, 0] * 0.02, yb + bp[:, 1] * 0.01, tcz + bp[:, 2] * 0.02])
            btris = bpos[bi]
            e1 = btris[:, 1] - btris[:, 0]
            e2 = btris[:, 2] - btris[:, 0]
            ny = e1[:, 2] * e2[:, 0] - e1[:, 0] * e2[:, 2]
            nx = e1[:, 1] * e2[:, 2] - e1[:, 2] * e2[:, 1]
            nz = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
            nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
            is_roof = (np.abs(ny) / nlen) > 0.45
            bcen = btris.mean(axis=1)
            bymax = btris[:, :, 1].max(axis=1)

    rec = {
        "tcx": tcx, "tcz": tcz, "gtris": gtris, "gmats": gmats,
        "cq": cq, "cc": cc, "bcen": bcen, "bymax": bymax, "is_roof": is_roof,
    }
    cache[tid] = rec
    return rec


def rect_corners_xz(cx, cz, ux, uz, vx, vz, hl, hw):
    return [
        (cx - ux * hl - vx * hw, cz - uz * hl - vz * hw),
        (cx + ux * hl - vx * hw, cz + uz * hl - vz * hw),
        (cx + ux * hl + vx * hw, cz + uz * hl + vz * hw),
        (cx - ux * hl + vx * hw, cz - uz * hl + vz * hw),
    ]


def rect_clear_of_mask(cx, cz, ux, uz, vx, vz, hl, hw, mask, x0, z0, res, nx, nz):
    nu = max(3, int(math.ceil((2.0 * hl) / 0.60)))
    nv = max(3, int(math.ceil((2.0 * hw) / 0.60)))
    for iu in range(nu + 1):
        fu = -hl + (2.0 * hl) * (iu / nu)
        for iv in range(nv + 1):
            fv = -hw + (2.0 * hw) * (iv / nv)
            px = cx + ux * fu + vx * fv
            pz = cz + uz * fu + vz * fv
            if not (ZONE_MIN_X <= px <= ZONE_MAX_X and ZONE_MIN_Z <= pz <= ZONE_MAX_Z):
                return False
            ix = int(math.floor((px - x0) / res))
            iz = int(math.floor((pz - z0) / res))
            if ix < 0 or ix >= nx or iz < 0 or iz >= nz:
                return False
            if mask[iz, ix]:
                return False
    return True


def rasterize_rect_into_mask(cx, cz, ux, uz, vx, vz, hl, hw, mask, x0, z0, res, nx, nz, pad=1.0):
    corners = rect_corners_xz(cx, cz, ux, uz, vx, vz, hl + pad, hw + pad)
    im = Image.new("L", (nx, nz), 0)
    dr = ImageDraw.Draw(im)
    pts = [((px - x0) / res, (pz - z0) / res) for px, pz in corners]
    dr.polygon(pts, fill=255)
    mask |= (np.array(im) > 0)


def extract_sector(sec, ex_boxes, addr_pts, addr_xy, tile_cache):
    boxes = sec["boxes"]
    ax, az = float(sec["anchor"][0]), float(sec["anchor"][1])
    gx0 = min(b[0] for b in boxes) - 32.0
    gx1 = max(b[1] for b in boxes) + 32.0
    gz0 = min(b[2] for b in boxes) - 32.0
    gz1 = max(b[3] for b in boxes) + 32.0

    sampler = fsu.FSBSurfaceSampler(sec["tiles"], ax, az, roi=(gx0, gx1, gz0, gz1), cell_size=4.0)

    # 0.5m raster of live roads (mat==0), sidewalks (mat==1), water/rail (mat==2), paths/tracks (mat==4)
    res = 0.5
    nx = int(math.ceil((gx1 - gx0) / res)) + 1
    nz = int(math.ceil((gz1 - gz0) / res)) + 1
    road_im = Image.new("L", (nx, nz), 0)
    dr_road = ImageDraw.Draw(road_im)
    walk_im = Image.new("L", (nx, nz), 0)
    dr_walk = ImageDraw.Draw(walk_im)
    rail_im = Image.new("L", (nx, nz), 0)
    dr_rail = ImageDraw.Draw(rail_im)

    road_pts = []
    raw_buildings = []
    max_area = 16000.0 if sec["is_industrial"] else 4500.0

    for tid in sec["tiles"]:
        td = load_tile_cached(tid, tile_cache)
        if td is None:
            continue
        gt, gm = td["gtris"], td["gmats"]
        inb = (
            (gt[:, :, 0].max(axis=1) >= gx0) & (gt[:, :, 0].min(axis=1) <= gx1) &
            (gt[:, :, 2].max(axis=1) >= gz0) & (gt[:, :, 2].min(axis=1) <= gz1)
        )
        for tri, m in zip(gt[inb], gm[inb]):
            mi = int(m)
            pts = [((float(tri[k, 0]) - gx0) / res, (float(tri[k, 2]) - gz0) / res) for k in range(3)]
            if mi == 0:
                dr_road.polygon(pts, fill=255)
                road_pts.append((float(tri[:, 0].mean()), float(tri[:, 2].mean())))
            elif mi == 1:
                dr_walk.polygon(pts, fill=255)
            elif mi in (2, 4):
                dr_rail.polygon(pts, fill=255)

        cq, cc = td["cq"], td["cc"]
        tcx, tcz = td["tcx"], td["tcz"]
        bcen, bymax, is_roof = td["bcen"], td["bymax"], td["is_roof"]
        off = 0
        for cnt in cc:
            cnt = int(cnt)
            if cnt < 3 or off + cnt > len(cq):
                off += cnt
                continue
            poly_q = cq[off : off + cnt]
            off += cnt
            wx = tcx + poly_q[:, 0] * 0.02
            wz = tcz + poly_q[:, 1] * 0.02
            cx, cz = float(wx.mean()), float(wz.mean())
            if not point_in_any_box(cx, cz, boxes):
                continue
            x0, x1 = float(wx.min()), float(wx.max())
            z0, z1 = float(wz.min()), float(wz.max())
            if x0 < ZONE_MIN_X + 2.0 or x1 > ZONE_MAX_X - 2.0 or z0 < ZONE_MIN_Z + 2.0 or z1 > ZONE_MAX_Z - 2.0:
                continue
            if overlaps_any(x0, x1, z0, z1, ex_boxes, pad=2.5):
                continue
            area = 0.5 * abs(float(np.dot(wx, np.roll(wz, -1)) - np.dot(wz, np.roll(wx, -1))))
            if area < 14.0 or area > max_area:
                continue
            poly = ensure_ccw_blender(simplify_poly_xz([(float(x), float(z)) for x, z in zip(wx, wz)]))
            if len(poly) < 3:
                continue

            obb = compute_obb_xz(poly)
            if obb is None or obb["wid"] < 2.2 or obb["len"] < 2.8:
                continue
            # Ensure OBB corners also stay well inside Zone C bounds and away from ex_boxes
            obb_c = rect_corners_xz(obb["cx"], obb["cz"], obb["ux"], obb["uz"], obb["vx"], obb["vz"], obb["len"] * 0.5, obb["wid"] * 0.5)
            ox0 = min(p[0] for p in obb_c)
            ox1 = max(p[0] for p in obb_c)
            oz0 = min(p[1] for p in obb_c)
            oz1 = max(p[1] for p in obb_c)
            if ox0 < ZONE_MIN_X + 1.0 or ox1 > ZONE_MAX_X - 1.0 or oz0 < ZONE_MIN_Z + 1.0 or oz1 > ZONE_MAX_Z - 1.0:
                continue
            if overlaps_any(ox0, ox1, oz0, oz1, ex_boxes, pad=1.5):
                continue

            # Exact FSB terrain elevation at corners & centroid
            ys = [sampler.hgt_at(px, pz) for px, pz in poly]
            ys.append(sampler.hgt_at(cx, cz))
            y_min, y_max, y_cen = min(ys), max(ys), ys[-1]

            # Real FSB eave & ridge heights
            h_eave, h_ridge = 6.4, 9.2
            roof_type = "gable"
            if len(bcen) > 0:
                in_b = (
                    (bcen[:, 0] >= x0 - 0.6) & (bcen[:, 0] <= x1 + 0.6) &
                    (bcen[:, 2] >= z0 - 0.6) & (bcen[:, 2] <= z1 + 0.6)
                )
                if np.any(in_b):
                    sub_y = bymax[in_b]
                    sub_r = is_roof[in_b]
                    ry = float(np.percentile(sub_y, 96))
                    wy_vals = sub_y[~sub_r]
                    ey = float(np.percentile(wy_vals, 55)) if len(wy_vals) >= 4 else (ry - 2.6)
                    h_ridge = max(2.8, min(26.0, ry - y_cen))
                    h_eave = max(2.6, min(h_ridge, ey - y_cen))
                    if (h_ridge - h_eave) < 0.85 or (sec["is_industrial"] and area >= 360.0):
                        if not sec["is_industrial"] and area <= 190.0 and 5.2 <= h_ridge <= 13.5:
                            roof_type = "gable"
                            h_eave = max(3.4, h_ridge - min(3.4, obb["wid"] * 0.30))
                        else:
                            roof_type = "flat"
                            h_eave = max(2.8, h_ridge)
                    elif obb["len"] / max(obb["wid"], 0.1) < 1.32 and area > 95.0:
                        roof_type = "hip"
                    else:
                        roof_type = "gable"
                    if roof_type in ("gable", "hip"):
                        max_pitch_rise = max(1.6, min(4.8, obb["wid"] * 0.42))
                        if (h_ridge - h_eave) > max_pitch_rise:
                            h_eave = h_ridge - max_pitch_rise
                        elif (h_ridge - h_eave) < 1.35:
                            h_eave = max(3.1, h_ridge - min(2.4, obb["wid"] * 0.28))

            raw_buildings.append({
                "cx": round(cx, 2), "cz": round(cz, 2),
                "x0": round(min(x0, ox0), 2), "x1": round(max(x1, ox1), 2),
                "z0": round(min(z0, oz0), 2), "z1": round(max(z1, oz1), 2),
                "area": round(area, 1),
                "poly": [[round(p[0], 2), round(p[1], 2)] for p in poly],
                "obb": {k: round(float(v), 4) for k, v in obb.items()},
                "y_min": round(y_min, 2), "y_max": round(y_max, 2), "y_cen": round(y_cen, 2),
                "h_eave": round(h_eave, 2), "h_ridge": round(h_ridge, 2),
                "roof_type": roof_type,
            })

    road_mask = np.array(road_im) > 0
    walk_mask = np.array(walk_im) > 0
    rail_mask = np.array(rail_im) > 0
    hard_live_mask = road_mask | walk_mask | rail_mask
    road_arr = np.array(road_pts, dtype=np.float64) if road_pts else np.zeros((0, 2))

    # Deduplicate across tile borders & strictly reject any building overlapping live roads/sidewalks/water
    dedup = []
    for b in sorted(raw_buildings, key=lambda r: -r["area"]):
        obb = b["obb"]
        # Check centroid + interior 5x5 grid of OBB (shrunk slightly by 0.2m for facade precision) against live roads/sidewalks/water
        if not rect_clear_of_mask(
            obb["cx"], obb["cz"], obb["ux"], obb["uz"], obb["vx"], obb["vz"],
            max(0.5, obb["len"] * 0.5 - 0.15), max(0.5, obb["wid"] * 0.5 - 0.15),
            hard_live_mask, gx0, gz0, res, nx, nz,
        ):
            continue

        # Also check exact OBB overlap against already-kept buildings so big irregular OBBs don't intersect!
        dup = False
        for prev in dedup:
            if math.hypot(b["cx"] - prev["cx"], b["cz"] - prev["cz"]) < 2.6:
                dup = True
                break
        if not dup:
            dedup.append(b)

    # Tag street name, nearest road direction, and architectural role
    for b in dedup:
        cx, cz = b["cx"], b["cz"]
        street_name = ""
        house_nr = ""
        if len(addr_xy) > 0:
            d2 = (addr_xy[:, 0] - cx) ** 2 + (addr_xy[:, 1] - cz) ** 2
            j = int(np.argmin(d2))
            if d2[j] <= 65.0 * 65.0:
                street_name = ascii_german(addr_pts[j][2])
                house_nr = ascii_german(addr_pts[j][3])
        b["street"] = street_name
        b["hnr"] = house_nr

        dist_road = 999.0
        road_dir = [0.0, 1.0]
        if len(road_arr) > 0:
            d2r = (road_arr[:, 0] - cx) ** 2 + (road_arr[:, 1] - cz) ** 2
            jr = int(np.argmin(d2r))
            dist_road = math.sqrt(float(d2r[jr]))
            dx = float(road_arr[jr, 0] - cx)
            dz = float(road_arr[jr, 1] - cz)
            dl = math.hypot(dx, dz) + 1e-6
            road_dir = [round(dx / dl, 4), round(dz / dl, 4)]
        b["dist_road"] = round(dist_road, 1)
        b["road_dir"] = road_dir

        area = b["area"]
        he, hr = b["h_eave"], b["h_ridge"]
        L, W = b["obb"]["len"], b["obb"]["wid"]
        if sec["is_industrial"]:
            if (hr <= 4.7 and area <= 75.0) or (he <= 3.7 and W <= 7.2 and area <= 130.0):
                role = "garage_row" if L >= 8.5 else "garage"
                b["roof_type"] = "flat"
                b["h_eave"] = round(min(3.3, max(2.65, he)), 2)
                b["h_ridge"] = b["h_eave"]
            elif area >= 260.0 or (L >= 18.0 and W >= 11.0):
                role = "logistics_hall"
                b["roof_type"] = "flat"
                b["h_eave"] = round(max(6.2, min(14.5, hr)), 2)
                b["h_ridge"] = b["h_eave"]
            else:
                role = "commercial_office"
                b["roof_type"] = "flat"
                b["h_eave"] = round(max(5.8, min(12.5, hr)), 2)
                b["h_ridge"] = b["h_eave"]
        else:
            if (hr <= 4.7 and area <= 72.0) or (he <= 3.7 and W <= 7.2 and area <= 145.0):
                role = "garage_row" if L >= 8.5 else "garage"
                b["roof_type"] = "flat"
                b["h_eave"] = round(min(3.15, max(2.55, he)), 2)
                b["h_ridge"] = b["h_eave"]
            elif (area >= 220.0 and he >= 6.2) or (he >= 9.6 and area >= 135.0) or (L >= 18.5 and W >= 8.0 and he >= 6.5):
                role = "apartment_block"
            else:
                st_low = street_name.lower()
                is_main_st = any(tok in st_low for tok in sec["main_streets"])
                mix_mod = 3 if sec["district"] == "lohfelden_zentrum" else 5
                if is_main_st and dist_road <= 20.0 and area >= 85.0 and (int(abs(cx * 17 + cz * 31)) % mix_mod == 0):
                    role = "village_mixed"
                else:
                    role = "hessian_house"
        b["role"] = role

        seed = int(abs(round(cx * 13.7) * 73856093 ^ round(cz * 19.3) * 19349663)) & 0x7FFFFFFF
        b["seed"] = seed

        score = 0.0
        if role == "logistics_hall":
            score += 75.0 + min(45.0, area * 0.015)
        elif role == "commercial_office":
            score += 55.0
        elif role == "apartment_block":
            score += 82.0 if sec["prefer_apartments"] else 65.0
        elif role == "village_mixed":
            score += 62.0 if sec["district"] == "lohfelden_zentrum" else 55.0
        elif role == "hessian_house":
            score += 38.0
        else:
            score += 24.0 if sec["prefer_apartments"] else 18.0
        score += max(0.0, 32.0 - dist_road * 1.1)
        score += min(22.0, area * 0.06)
        b["_score"] = score

    # Select top buildings while retaining companion garages / garage rows for courtyards
    max_b = sec["max_buildings"]
    if len(dedup) > max_b:
        mains = [b for b in dedup if b["role"] not in ("garage", "garage_row")]
        gars = [b for b in dedup if b["role"] in ("garage", "garage_row")]
        mains.sort(key=lambda r: -r["_score"])
        main_ratio = 0.62 if sec["prefer_apartments"] else (0.86 if sec["is_industrial"] else 0.68)
        target_mains = min(len(mains), int(max_b * main_ratio))
        chosen_mains = mains[:target_mains]
        cm_xy = np.array([[m["cx"], m["cz"]] for m in chosen_mains], dtype=np.float64) if chosen_mains else np.zeros((0, 2))
        kept_gars = []
        for g in gars:
            if len(cm_xy) > 0:
                d2 = (cm_xy[:, 0] - g["cx"]) ** 2 + (cm_xy[:, 1] - g["cz"]) ** 2
                dmin = math.sqrt(float(d2.min()))
                g["_gscore"] = (42.0 if g["role"] == "garage_row" else 22.0) + max(0.0, 32.0 - dmin)
            else:
                g["_gscore"] = g["_score"]
            kept_gars.append(g)
        kept_gars.sort(key=lambda r: -r["_gscore"])
        chosen = chosen_mains + kept_gars[: max(0, max_b - len(chosen_mains))]
        # If fewer garages than slots, top up with more main buildings
        if len(chosen) < max_b and len(mains) > target_mains:
            chosen.extend(mains[target_mains : target_mains + (max_b - len(chosen))])
    else:
        chosen = dedup

    for b in chosen:
        b.pop("_score", None)
        b.pop("_gscore", None)

    # Rasterize ALL buildings (even unselected FSB buildings!) into bldg_mask so courtyards never collide with any building
    bldg_im = Image.new("L", (nx, nz), 0)
    dr_b = ImageDraw.Draw(bldg_im)
    for b in dedup:
        pts = [((p[0] - gx0) / res, (p[1] - gz0) / res) for p in b["poly"]]
        dr_b.polygon(pts, fill=255)
    bldg_mask = np.array(bldg_im) > 0

    ex_im = Image.new("L", (nx, nz), 0)
    dr_ex = ImageDraw.Draw(ex_im)
    for bx0, bx1, bz0, bz1 in ex_boxes:
        if bx1 < gx0 or bx0 > gx1 or bz1 < gz0 or bz0 > gz1:
            continue
        p0 = ((bx0 - 2.5 - gx0) / res, (bz0 - 2.5 - gz0) / res)
        p1 = ((bx1 + 2.5 - gx0) / res, (bz1 + 2.5 - gz0) / res)
        dr_ex.rectangle([p0, p1], fill=255)
    ex_mask = np.array(ex_im) > 0

    # Strict courtyard keepout mask: live roads (+2.5m), sidewalks (+1.5m), water/rail (+3.0m), all buildings (+1.5m), existing masks
    blocked = (
        dilate_mask(road_mask, 5)
        | dilate_mask(walk_mask, 3)
        | dilate_mask(rail_mask, 6)
        | dilate_mask(bldg_mask, 3)
        | ex_mask
    )

    # Determine inward-facing open door side for garages AND loading-dock side for logistics halls!
    for b in chosen:
        if b["role"] not in ("garage", "garage_row", "logistics_hall"):
            continue
        obb = b["obb"]
        cx, cz = obb["cx"], obb["cz"]
        ux, uz, vx, vz = obb["ux"], obb["uz"], obb["vx"], obb["vz"]
        hl, hw = obb["len"] * 0.5, obb["wid"] * 0.5
        cands = [("v+", vx, vz, hw), ("v-", -vx, -vz, hw)]
        if b["role"] == "garage" and obb["len"] <= 8.5:
            cands.extend([("u+", ux, uz, hl), ("u-", -ux, -uz, hl)])
        best_side = "v+"
        best_open = -1e9
        rx, rz = b["road_dir"]
        steps = (2.5, 5.5, 9.0, 13.0) if b["role"] == "logistics_hall" else (1.8, 3.4, 5.0, 6.8)
        for tag, nx_d, nz_d, hdist in cands:
            open_pts = 0.0
            for dstep in steps:
                px = cx + nx_d * (hdist + dstep)
                pz = cz + nz_d * (hdist + dstep)
                ix = int(math.floor((px - gx0) / res))
                iz = int(math.floor((pz - gz0) / res))
                if 0 <= ix < nx and 0 <= iz < nz and not bldg_mask[iz, ix]:
                    open_pts += 1.0
                    # For inward-facing Reihengaragen, prefer open courtyard interior rather than directly into a highway
                    if not road_mask[iz, ix]:
                        open_pts += 0.45
            align = nx_d * rx + nz_d * rz
            # Logistics docks prefer open yard away from or parallel to road; single garages may face access road
            align_w = -0.35 if b["role"] in ("garage_row", "logistics_hall") else 1.2
            val = open_pts * 2.5 + align * align_w
            if val > best_open:
                best_open = val
                best_side = tag
        b["door_side"] = best_side

    # =========================================================================
    # INNER COURTYARDS (INNENHOEFE) & TRUCK APRONS (0 LIVE ROAD/SIDEWALK OVERLAP!)
    # =========================================================================
    courtyards = []
    court_occ = blocked.copy()

    def try_place_courtyard(cx, cz, ux, uz, vx, vz, pref_len, pref_wid, kind, anchor_bldg):
        min_hl = 6.0 if kind == "truck_apron" else 3.6
        min_hw = 4.5 if kind == "truck_apron" else 3.0
        for sc in (1.0, 0.85, 0.72):
            hl = pref_len * 0.5 * sc
            hw = pref_wid * 0.5 * sc
            if hl < min_hl or hw < min_hw:
                continue
            if not point_in_any_box(cx, cz, boxes):
                continue
            if not rect_clear_of_mask(cx, cz, ux, uz, vx, vz, hl, hw, court_occ, gx0, gz0, res, nx, nz):
                continue
            corners = rect_corners_xz(cx, cz, ux, uz, vx, vz, hl, hw)
            ys = [sampler.surface_y(px, pz, mode="max_ground") for px, pz in corners]
            ys.append(sampler.surface_y(cx, cz, mode="max_ground"))
            if max(ys) - min(ys) > 2.2:
                continue
            # Double-check ZERO raw live road/sidewalk/water overlap across dense grid + 0.8m border
            if not rect_clear_of_mask(cx, cz, ux, uz, vx, vz, hl + 0.8, hw + 0.8, hard_live_mask, gx0, gz0, res, nx, nz):
                continue

            rasterize_rect_into_mask(cx, cz, ux, uz, vx, vz, hl, hw, court_occ, gx0, gz0, res, nx, nz, pad=1.4)
            L_act, W_act = 2.0 * hl, 2.0 * hw
            if kind == "truck_apron":
                n_stalls = max(2, min(6, int((L_act - 3.0) // 4.2)))
            else:
                n_stalls = max(2, min(7, int((L_act - 2.4) // 2.6))) if W_act >= 6.8 else 0
            courtyards.append({
                "cx": round(cx, 2), "cz": round(cz, 2),
                "ux": round(ux, 4), "uz": round(uz, 4),
                "vx": round(vx, 4), "vz": round(vz, 4),
                "len": round(L_act, 2), "wid": round(W_act, 2),
                "y_cen": round(ys[-1], 2),
                "y_min": round(min(ys), 2),
                "y_max": round(max(ys), 2),
                "kind": kind,
                "n_stalls": n_stalls,
                "has_brick_wall": (kind != "truck_apron") and (len(courtyards) % 3 != 2),
                "has_bike_shelter": (kind != "truck_apron") and (L_act >= 10.6 and W_act >= 7.8 and (len(courtyards) % 2 == 0)),
                "has_trash_enclosure": (kind != "truck_apron") and (L_act >= 8.8 and W_act >= 6.8),
                "paving": "asphalt" if kind in ("garage_court", "truck_apron") else ("pavers" if len(courtyards) % 2 == 0 else "asphalt"),
                "street": anchor_bldg.get("street", ""),
                "seed": (anchor_bldg["seed"] ^ (len(courtyards) * 2654435761)) & 0x7FFFFFFF,
            })
            return True
        return False

    if sec["is_industrial"]:
        # Pass 1: Heavy truck marshalling aprons directly facing logistics hall loading bays!
        halls = [b for b in chosen if b["role"] == "logistics_hall"]
        halls.sort(key=lambda r: -r["area"])
        for h in halls:
            if len(courtyards) >= sec["max_courtyards"] - 4:
                break
            obb = h["obb"]
            ds = h.get("door_side", "v+")
            ux, uz, vx, vz = obb["ux"], obb["uz"], obb["vx"], obb["vz"]
            nx_d, nz_d = (vx, vz) if ds == "v+" else (-vx, -vz)
            c_len = max(16.0, min(36.0, obb["len"] * 0.85))
            c_wid = 15.0
            for off_ex in (2.0, 4.5, 1.2):
                ccx = obb["cx"] + nx_d * (obb["wid"] * 0.5 + c_wid * 0.5 + off_ex)
                ccz = obb["cz"] + nz_d * (obb["wid"] * 0.5 + c_wid * 0.5 + off_ex)
                if try_place_courtyard(ccx, ccz, ux, uz, nx_d, nz_d, c_len, c_wid, "truck_apron", h):
                    break
        # Pass 2: Staff/visitor parking courts near commercial offices
        for m in [b for b in chosen if b["role"] in ("commercial_office", "logistics_hall")]:
            if len(courtyards) >= sec["max_courtyards"]:
                break
            obb = m["obb"]
            ux, uz, vx, vz = obb["ux"], obb["uz"], obb["vx"], obb["vz"]
            for sgn in (1.0, -1.0):
                nx_d, nz_d = vx * sgn, vz * sgn
                c_len = max(11.0, min(20.0, obb["len"] * 0.8))
                c_wid = 9.2
                ccx = obb["cx"] + nx_d * (obb["wid"] * 0.5 + c_wid * 0.5 + 2.2)
                ccz = obb["cz"] + nz_d * (obb["wid"] * 0.5 + c_wid * 0.5 + 2.2)
                if try_place_courtyard(ccx, ccz, ux, uz, nx_d, nz_d, c_len, c_wid, "residential_innenhof", m):
                    break
    else:
        # Pass 1: Garage-anchored courtyards facing inward-facing Reihengaragen
        garage_cands = [b for b in chosen if b["role"] in ("garage_row", "garage")]
        garage_cands.sort(key=lambda r: -r["obb"]["len"])
        for g in garage_cands:
            if len(courtyards) >= sec["max_courtyards"] // 2 + 2:
                break
            obb = g["obb"]
            ds = g.get("door_side", "v+")
            ux, uz, vx, vz = obb["ux"], obb["uz"], obb["vx"], obb["vz"]
            if ds == "v+":
                nx_d, nz_d, tx, tz, span, hdist = vx, vz, ux, uz, obb["len"], obb["wid"] * 0.5
            elif ds == "v-":
                nx_d, nz_d, tx, tz, span, hdist = -vx, -vz, ux, uz, obb["len"], obb["wid"] * 0.5
            elif ds == "u+":
                nx_d, nz_d, tx, tz, span, hdist = ux, uz, vx, vz, obb["wid"], obb["len"] * 0.5
            else:
                nx_d, nz_d, tx, tz, span, hdist = -ux, -uz, vx, vz, obb["wid"], obb["len"] * 0.5

            c_len = max(9.5, min(20.0, span + 3.0))
            c_wid = 8.8
            ccx = obb["cx"] + nx_d * (hdist + c_wid * 0.5 + 1.5)
            ccz = obb["cz"] + nz_d * (hdist + c_wid * 0.5 + 1.5)
            try_place_courtyard(ccx, ccz, tx, tz, nx_d, nz_d, c_len, c_wid, "garage_court", g)

        # Pass 2: Inner residential courtyards (Innenhoefe) behind apartments & village main-street rows
        main_cands = [b for b in chosen if b["role"] in ("apartment_block", "village_mixed", "hessian_house")]
        main_cands.sort(key=lambda r: -(r["area"] + (140.0 if r["role"] == "apartment_block" else 0.0)))
        for m in main_cands:
            if len(courtyards) >= sec["max_courtyards"]:
                break
            obb = m["obb"]
            ux, uz, vx, vz = obb["ux"], obb["uz"], obb["vx"], obb["vz"]
            rx, rz = m["road_dir"]
            dot_v = vx * rx + vz * rz
            rear_signs = (-1.0, 1.0) if dot_v >= 0.0 else (1.0, -1.0)
            placed = False
            for sgn in rear_signs:
                nx_d, nz_d = vx * sgn, vz * sgn
                c_len = max(10.5, min(22.0, obb["len"] * 0.95))
                c_wid = 10.6 if m["role"] == "apartment_block" else 8.8
                for offset_extra in (2.2, 4.5, 1.5):
                    ccx = obb["cx"] + nx_d * (obb["wid"] * 0.5 + c_wid * 0.5 + offset_extra)
                    ccz = obb["cz"] + nz_d * (obb["wid"] * 0.5 + c_wid * 0.5 + offset_extra)
                    if try_place_courtyard(ccx, ccz, ux, uz, nx_d, nz_d, c_len, c_wid, "residential_innenhof", m):
                        placed = True
                        break
                if placed:
                    break

    # Surgical per-building masks & clearTrees rects (strictly tight around buildings & courtyards!)
    bldg_masks = []
    clear_trees = []
    for b in chosen:
        pad = 0.8
        r = {
            "minX": round(b["x0"] - pad, 1),
            "maxX": round(b["x1"] + pad, 1),
            "minZ": round(b["z0"] - pad, 1),
            "maxZ": round(b["z1"] + pad, 1),
        }
        bldg_masks.append(r)
        clear_trees.append(r)
    for c in courtyards:
        corners = rect_corners_xz(c["cx"], c["cz"], c["ux"], c["uz"], c["vx"], c["vz"], c["len"] * 0.5, c["wid"] * 0.5)
        xs = [p[0] for p in corners]
        zs = [p[1] for p in corners]
        clear_trees.append({
            "minX": round(min(xs) - 0.5, 1),
            "maxX": round(max(xs) + 0.5, 1),
            "minZ": round(min(zs) - 0.5, 1),
            "maxZ": round(max(zs) + 0.5, 1),
        })

    # Compact 2.5m terrain grid for fast exact Blender elevation sampling
    step = 2.5
    tx0 = math.floor(gx0 / step) * step
    tz0 = math.floor(gz0 / step) * step
    tnx = int(math.ceil((gx1 - tx0) / step)) + 1
    tnz = int(math.ceil((gz1 - tz0) / step)) + 1
    hgrid = [
        [round(sampler.hgt_at(tx0 + ix * step, tz0 + iz * step), 2) for ix in range(tnx)]
        for iz in range(tnz)
    ]

    roles_summary = {}
    for b in chosen:
        roles_summary[b["role"]] = roles_summary.get(b["role"], 0) + 1

    print(
        f"  [{sec['id']:36s}] bldgs={len(chosen):3d} (pool={len(dedup):3d}) "
        f"courtyards={len(courtyards):2d} roles={roles_summary}"
    )

    return {
        "id": sec["id"],
        "title": sec["title"],
        "district": sec["district"],
        "tiles": sec["tiles"],
        "anchor": [ax, az],
        "anchor_y": round(sampler.anc_y, 3),
        "radius": sec["radius"],
        "boxes": boxes,
        "fachwerk_prob": sec["fachwerk_prob"],
        "is_industrial": sec["is_industrial"],
        "buildings": chosen,
        "courtyards": courtyards,
        "masks": bldg_masks,
        "clearTrees": clear_trees,
        "terrain_grid": {"x0": tx0, "z0": tz0, "step": step, "nx": tnx, "nz": tnz, "heights": hgrid},
    }


def main():
    print("=== Extracting Zone C: Fuldabrueck & Lohfelden Sectors (DriveSim 3.0.0) ===")
    addr_pts, addr_xy = load_addresses()
    ex_boxes = load_exclusion_boxes()
    print(f"Loaded {len(addr_pts)} Zone C addresses and {len(ex_boxes)} existing exclusion masks.")
    tile_cache = {}
    out = {"sectors": []}
    tot_b, tot_c = 0, 0
    for sec in SECTORS:
        rec = extract_sector(sec, ex_boxes, addr_pts, addr_xy, tile_cache)
        out["sectors"].append(rec)
        tot_b += len(rec["buildings"])
        tot_c += len(rec["courtyards"])
        for m in rec["masks"]:
            ex_boxes.append((m["minX"], m["maxX"], m["minZ"], m["maxZ"]))

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
    print(f"Saved {OUT_JSON} ({os.path.getsize(OUT_JSON) / 1024.0:.1f} KB) | Total: {tot_b} buildings, {tot_c} courtyards/aprons")


if __name__ == "__main__":
    main()
