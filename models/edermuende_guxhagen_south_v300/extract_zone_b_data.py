#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exact FSB building-footprint, road/sidewalk/rail/water exclusion, existing-mask clearance,
and inner-courtyard (Innenhof / Gewerbehof) extractor for Zone B:
Edermuende (Besse, Grifte, Haldorf) & Guxhagen (DriveSim 3.0.0).

Target Sectors (100% disjoint, strict x in [-2800, +5600], z in [+3000, +6800]):
  1. edermuende_besse_village_core   (Grossenritter Str., Fritzlarer Str., Friedrich-Ebert-Str., Fachwerk core)
  2. edermuende_grifte_station_hoefe (Bahnhof Grifte, Bahnhofstr., Goethestr., Parkstr., Guxhagener Str.)
  3. edermuende_haldorf_courtyards   (Haldorf village core, Grifter Str., Chattenweg, Steinbuschweg, courtyards)
  4. guxhagen_fuldatal_center        (Guxhagen Fuldatal center, Brueckenstr., Zum Ehrenhain, Breitenau corridor)
  5. guxhagen_a7_commercial_yards    (Guxhagen B83 / A7 Robert-Bosch-Str. & Grifter Str. commercial/logistics yards)

Zero overlap with landmarks.json, zero live FSB road/sidewalk/water covering, 0 Cyrillic.
Run wrapped in:
  flock -s /tmp/drivesim_landmarks.lock python3 .../extract_zone_b_data.py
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
OUT_JSON = os.path.join(BASE_DIR, "zone_b_sectors_data.json")

# Hard Zone B world coordinate bounds (with 4 m safety inset so masks/skirts stay strictly inside!)
ZONE_X_MIN, ZONE_X_MAX = -2796.0, 5596.0
ZONE_Z_MIN, ZONE_Z_MAX = 3004.0, 6796.0

SECTORS = [
    {
        "id": "edermuende_besse_village_core",
        "title": "Edermuende-Besse Village Core (Grossenritter Strasse, Fritzlarer Strasse, Friedrich-Ebert-Strasse, Berliner Strasse Fachwerk & Courtyards)",
        "district": "besse",
        "tiles": [(397, 406), (398, 406), (397, 407), (398, 407)],
        "anchor": [-780.0, 3510.0],
        "radius": 620.0,
        "boxes": [
            # North core (Grossenritter Str. / Friedrich-Ebert-Str. / Republikstr. / Querstr.)
            [-1160.0, -610.0, 3060.0, 3412.0],
            # East core flanking Wehrkirche (Enger Weg / Berliner Str.)
            [-784.0, -560.0, 3412.0, 3716.0],
            # South core (Fritzlarer Str. / Berliner Str. South)
            [-1140.0, -610.0, 3716.0, 3960.0],
        ],
        "max_buildings": 98,
        "max_courtyards": 18,
        "fachwerk_prob": 0.44,
        "commercial_zone": False,
        "main_streets": ["fritzlarer", "grossenritter", "friedrich-ebert", "berliner", "republik", "querstr", "klappgasse", "linde", "friedhof"],
    },
    {
        "id": "edermuende_grifte_station_hoefe",
        "title": "Edermuende-Grifte Station & Innenhoefe (Bahnhof Grifte, Bahnhofstrasse, Goethestrasse, Schulstrasse, Parkstrasse, Guxhagener Strasse)",
        "district": "grifte",
        "tiles": [(405, 408), (406, 408), (405, 409), (406, 409), (405, 410), (406, 410)],
        "anchor": [3155.0, 4600.0],
        "radius": 660.0,
        "boxes": [
            # Bahnhof Grifte / Bahnhofstrasse / Goethestrasse / Schulstrasse (east of Grifte Kirche)
            [3146.0, 3380.0, 4480.0, 4880.0],
            # Guxhagener Strasse / Parkstrasse / Huehnefelder Strasse / Hertingshaeuser Strasse (north of Grifte Kirche)
            [2680.0, 3260.0, 4180.0, 4474.0],
            # Am Turnerplatz / Paul-Heidelbach-Strasse (south of Grifte Kirche)
            [2840.0, 3260.0, 4772.0, 5020.0],
        ],
        "max_buildings": 98,
        "max_courtyards": 18,
        "fachwerk_prob": 0.28,
        "commercial_zone": False,
        "main_streets": ["bahnhof", "guxhagener", "hertingsh", "huehnefeld", "parkstr", "goethe", "schulstr", "kirchring", "turnerplatz"],
    },
    {
        "id": "edermuende_haldorf_courtyards",
        "title": "Edermuende-Haldorf Courtyards (Grifter Strasse, Holzhaeuser Strasse, Chattenweg, Steinbuschweg, Kammerbergweg, Wolfershaeuser Strasse)",
        "district": "haldorf",
        "tiles": [(403, 410), (404, 410), (405, 410), (403, 411), (404, 411), (405, 411)],
        "anchor": [2280.0, 5520.0],
        "radius": 580.0,
        "boxes": [
            [1850.0, 2690.0, 5210.0, 5840.0],
        ],
        "max_buildings": 98,
        "max_courtyards": 18,
        "fachwerk_prob": 0.30,
        "commercial_zone": False,
        "main_streets": ["grifter", "holzhaeuser", "besser", "wolfersh", "steinbusch", "kammerberg", "chatten", "rosenstr", "dissener"],
    },
    {
        "id": "guxhagen_fuldatal_center",
        "title": "Guxhagen Fuldatal Center & Breitenau Corridor (Brueckenstrasse, Aueweg, Ehrhardtstrasse, Sandweg, Zum Ehrenhain, Schillerstrasse, Fuldablick)",
        "district": "guxhagen_center",
        "tiles": [(410, 409), (411, 409), (410, 410), (411, 410), (410, 411), (411, 411)],
        "anchor": [5340.0, 5260.0],
        "radius": 690.0,
        "boxes": [
            # North Fulda hillside / Zum Ehrenhain / Schillerstrasse / Paul-Gerhardt-Strasse / Schoene Aussicht (strictly x<=5586)
            [5150.0, 5586.0, 4640.0, 5310.0],
            # West Fulda bridge core / Aueweg / Gartenstrasse / Ehrhardtstrasse / Brueckenstrasse West
            [5020.0, 5218.0, 5270.0, 5510.0],
            # South Breitenau / Untergasse / Fuldablick / Klosterblick / Kirchweg
            [5120.0, 5586.0, 5680.0, 5940.0],
        ],
        "max_buildings": 98,
        "max_courtyards": 18,
        "fachwerk_prob": 0.36,
        "commercial_zone": False,
        "main_streets": ["bruecken", "bahnhof", "untergasse", "ehrenhain", "aueweg", "sandweg", "schiller", "goethe", "schoene aussicht", "fuldablick", "kirchweg", "ehrhardt"],
    },
    {
        "id": "guxhagen_a7_commercial_yards",
        "title": "Guxhagen A7/B83 Commercial & Logistics Yards (Robert-Bosch-Strasse, Grifter Strasse, Ellenberger Strasse, Am Brunkel Gewerbegebiet)",
        "district": "guxhagen_a7_commercial",
        "tiles": [(408, 410), (409, 410), (410, 410), (408, 411), (409, 411), (410, 411)],
        "anchor": [4820.0, 5560.0],
        "radius": 740.0,
        "boxes": [
            # West Gewerbegebiet / Robert-Bosch-Str. / Grifter Str. / Am Brunkel / Ellenberger Str.
            [4230.0, 5010.0, 5140.0, 5940.0],
            # East logistics halls south of Aueweg (strictly disjoint from guxhagen_fuldatal_center & Breitenau)
            [5010.0, 5112.0, 5518.0, 5940.0],
        ],
        "max_buildings": 94,
        "max_courtyards": 18,
        "fachwerk_prob": 0.05,
        "commercial_zone": True,
        "main_streets": ["robert-bosch", "grifter", "ellenberger", "brunkel", "sandweg", "aueweg"],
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
            if ZONE_X_MIN - 100.0 <= x <= ZONE_X_MAX + 100.0 and ZONE_Z_MIN - 100.0 <= z <= ZONE_Z_MAX + 100.0:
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
    return ex


def overlaps_any(x0, x1, z0, z1, boxes, pad=2.5):
    for bx0, bx1, bz0, bz1 in boxes:
        if x1 >= bx0 - pad and x0 <= bx1 + pad and z1 >= bz0 - pad and z0 <= bz1 + pad:
            return True
    return False


def point_in_any_box(x, z, boxes):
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
    nu = max(3, int(math.ceil((2.0 * hl) / 0.65)))
    nv = max(3, int(math.ceil((2.0 * hw) / 0.65)))
    for iu in range(nu + 1):
        fu = -hl + (2.0 * hl) * (iu / nu)
        for iv in range(nv + 1):
            fv = -hw + (2.0 * hw) * (iv / nv)
            px = cx + ux * fu + vx * fv
            pz = cz + uz * fu + vz * fv
            if px < ZONE_X_MIN or px > ZONE_X_MAX or pz < ZONE_Z_MIN or pz > ZONE_Z_MAX:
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
    gx0 = min(b[0] for b in boxes) - 28.0
    gx1 = max(b[1] for b in boxes) + 28.0
    gz0 = min(b[2] for b in boxes) - 28.0
    gz1 = max(b[3] for b in boxes) + 28.0

    sampler = fsu.FSBSurfaceSampler(sec["tiles"], ax, az, roi=(gx0, gx1, gz0, gz1), cell_size=4.0)

    # 0.5m raster of live roads (mat==0), sidewalks/curbs (mat in 1,3,7,8), and rail/water (mat in 2,4)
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
            elif mi in (1, 3, 7, 8):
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
            # Enforce strict Zone B bounds on full footprint + mask pad!
            if x0 < ZONE_X_MIN + 1.0 or x1 > ZONE_X_MAX - 1.0 or z0 < ZONE_Z_MIN + 1.0 or z1 > ZONE_Z_MAX - 1.0:
                continue
            if overlaps_any(x0, x1, z0, z1, ex_boxes, pad=2.5):
                continue
            area = 0.5 * abs(float(np.dot(wx, np.roll(wz, -1)) - np.dot(wz, np.roll(wx, -1))))
            max_area = 5200.0 if sec.get("commercial_zone") else 3800.0
            if area < 14.0 or area > max_area:
                continue
            poly = ensure_ccw_blender(simplify_poly_xz([(float(x), float(z)) for x, z in zip(wx, wz)]))
            if len(poly) < 3:
                continue

            obb = compute_obb_xz(poly)
            if obb is None or obb["wid"] < 2.2 or obb["len"] < 2.8:
                continue

            # Ensure OBB corners also stay inside Zone B & don't overlap exclusion boxes
            ocorners = rect_corners_xz(
                obb["cx"], obb["cz"], obb["ux"], obb["uz"], obb["vx"], obb["vz"],
                obb["len"] * 0.5, obb["wid"] * 0.5,
            )
            ox0 = min(p[0] for p in ocorners)
            ox1 = max(p[0] for p in ocorners)
            oz0 = min(p[1] for p in ocorners)
            oz1 = max(p[1] for p in ocorners)
            if ox0 < ZONE_X_MIN + 1.0 or ox1 > ZONE_X_MAX - 1.0 or oz0 < ZONE_Z_MIN + 1.0 or oz1 > ZONE_Z_MAX - 1.0:
                continue
            if overlaps_any(ox0, ox1, oz0, oz1, ex_boxes, pad=2.2):
                continue

            # Exact FSB terrain elevation at corners & centroid
            ys = [sampler.hgt_at(px, pz) for px, pz in ocorners]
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
                    if (h_ridge - h_eave) < 0.85:
                        if area <= 195.0 and 5.2 <= h_ridge <= 13.5:
                            roof_type = "gable"
                            h_eave = max(3.4, h_ridge - min(3.4, obb["wid"] * 0.30))
                        else:
                            roof_type = "flat"
                            h_eave = max(2.7, h_ridge)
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
    live_transport_mask = road_mask | walk_mask | rail_mask
    road_arr = np.array(road_pts, dtype=np.float64) if road_pts else np.zeros((0, 2))

    # Deduplicate across tile borders & reject buildings encroaching on live roads, sidewalks, rail, or rivers!
    dedup = []
    for b in sorted(raw_buildings, key=lambda r: -r["area"]):
        obb = b["obb"]
        # Strict check: OBB interior must NOT overlap live roads (mat==0) or rail/water (mat in 2,4)
        # and centroid must not overlap sidewalks either!
        cix = int(math.floor((b["cx"] - gx0) / res))
        ciz = int(math.floor((b["cz"] - gz0) / res))
        if 0 <= cix < nx and 0 <= ciz < nz and live_transport_mask[ciz, cix]:
            continue
        if not rect_clear_of_mask(
            obb["cx"], obb["cz"], obb["ux"], obb["uz"], obb["vx"], obb["vz"],
            max(0.5, obb["len"] * 0.5 - 0.25), max(0.5, obb["wid"] * 0.5 - 0.25),
            road_mask | rail_mask, gx0, gz0, res, nx, nz,
        ):
            continue
        # Also verify OBB corners don't swallow sidewalks (allow at most 1 edge graze, reject sidewalk covering!)
        oc = rect_corners_xz(obb["cx"], obb["cz"], obb["ux"], obb["uz"], obb["vx"], obb["vz"], obb["len"] * 0.5, obb["wid"] * 0.5)
        walk_hits = 0
        for px, pz in oc:
            ix = int(math.floor((px - gx0) / res))
            iz = int(math.floor((pz - gz0) / res))
            if 0 <= ix < nx and 0 <= iz < nz and (road_mask[iz, ix] or walk_mask[iz, ix]):
                walk_hits += 1
        if walk_hits >= 2:
            continue

        dup = False
        for prev in dedup:
            if math.hypot(b["cx"] - prev["cx"], b["cz"] - prev["cz"]) < 2.8:
                dup = True
                break
        if not dup:
            dedup.append(b)

    # Tag street name, nearest road direction, and Nordhessen architectural role
    is_comm_zone = bool(sec.get("commercial_zone", False))
    for b in dedup:
        cx, cz = b["cx"], b["cz"]
        street_name = ""
        house_nr = ""
        if len(addr_xy) > 0:
            d2 = (addr_xy[:, 0] - cx) ** 2 + (addr_xy[:, 1] - cz) ** 2
            j = int(np.argmin(d2))
            if d2[j] <= 55.0 * 55.0:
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
        if (hr <= 4.7 and area <= 72.0) or (he <= 3.7 and W <= 7.2 and area <= 145.0):
            role = "garage_row" if L >= 8.5 else "garage"
            b["roof_type"] = "flat"
            b["h_eave"] = round(min(3.15, max(2.55, he)), 2)
            b["h_ridge"] = b["h_eave"]
        elif is_comm_zone and (area >= 240.0 or (L >= 18.0 and W >= 10.0)):
            role = "commercial_hall"
            b["roof_type"] = "flat"
            b["h_eave"] = round(max(5.8, min(11.5, he if he >= 5.2 else 7.2)), 2)
            b["h_ridge"] = b["h_eave"]
        elif (area >= 230.0 and he >= 6.4) or (he >= 9.8 and area >= 140.0) or (L >= 19.5 and W >= 8.2 and he >= 6.8):
            role = "apartment_block"
        else:
            st_low = street_name.lower()
            is_main_st = any(tok in st_low for tok in sec["main_streets"])
            if is_main_st and dist_road <= 18.0 and area >= 90.0 and (int(abs(cx * 17 + cz * 31)) % 4 == 0):
                role = "village_mixed"
            else:
                role = "hessian_house"
        b["role"] = role

        seed = int(abs(round(cx * 13.7) * 73856093 ^ round(cz * 19.3) * 19349663)) & 0x7FFFFFFF
        b["seed"] = seed

        score = 0.0
        if role == "commercial_hall":
            score += 78.0
        elif role == "apartment_block":
            score += 65.0
        elif role == "village_mixed":
            score += 56.0
        elif role == "hessian_house":
            score += 38.0
        else:
            score += 18.0
        score += max(0.0, 32.0 - dist_road * 1.1)
        score += min(24.0, area * 0.05)
        b["_score"] = score

    # Select top buildings cleanly while keeping companion garages & Reihengaragen near selected main buildings!
    max_b = sec["max_buildings"]
    if len(dedup) > max_b:
        mains = [b for b in dedup if b["role"] not in ("garage", "garage_row")]
        gars = [b for b in dedup if b["role"] in ("garage", "garage_row")]
        mains.sort(key=lambda r: -r["_score"])
        target_mains = min(len(mains), int(max_b * 0.68))
        chosen_mains = mains[:target_mains]
        cm_xy = np.array([[m["cx"], m["cz"]] for m in chosen_mains], dtype=np.float64) if chosen_mains else np.zeros((0, 2))
        kept_gars = []
        for g in gars:
            if len(cm_xy) > 0:
                d2 = (cm_xy[:, 0] - g["cx"]) ** 2 + (cm_xy[:, 1] - g["cz"]) ** 2
                dmin = math.sqrt(float(d2.min()))
                g["_gscore"] = (38.0 if g["role"] == "garage_row" else 20.0) + max(0.0, 32.0 - dmin)
            else:
                g["_gscore"] = g["_score"]
            kept_gars.append(g)
        kept_gars.sort(key=lambda r: -r["_gscore"])
        chosen = chosen_mains + kept_gars[: max(0, max_b - len(chosen_mains))]
    else:
        chosen = dedup

    for b in chosen:
        b.pop("_score", None)
        b.pop("_gscore", None)

    # Rasterize ALL buildings (even unselected FSB buildings!) into blocked_mask so courtyards never collide with ANY building
    bldg_im = Image.new("L", (nx, nz), 0)
    dr_b = ImageDraw.Draw(bldg_im)
    for b in dedup:
        pts = [((p[0] - gx0) / res, (p[1] - gz0) / res) for p in b["poly"]]
        dr_b.polygon(pts, fill=255)
    bldg_mask = np.array(bldg_im) > 0

    # Exclusion boxes rasterized into blocked_mask
    ex_im = Image.new("L", (nx, nz), 0)
    dr_ex = ImageDraw.Draw(ex_im)
    for bx0, bx1, bz0, bz1 in ex_boxes:
        if bx1 < gx0 or bx0 > gx1 or bz1 < gz0 or bz0 > gz1:
            continue
        p0 = ((bx0 - 2.5 - gx0) / res, (bz0 - 2.5 - gz0) / res)
        p1 = ((bx1 + 2.5 - gx0) / res, (bz1 + 2.5 - gz0) / res)
        dr_ex.rectangle([p0, p1], fill=255)
    ex_mask = np.array(ex_im) > 0

    # Strict courtyard keepout mask: live roads (+2.0m), sidewalks (+1.5m), rail/water (+3.0m), all buildings (+1.2m), existing masks
    blocked = (
        dilate_mask(road_mask, 4)
        | dilate_mask(walk_mask, 3)
        | dilate_mask(rail_mask, 6)
        | dilate_mask(bldg_mask, 2)
        | ex_mask
    )

    # Determine clean inward-facing garage door / commercial loading-bay facing side
    for b in chosen:
        if b["role"] not in ("garage", "garage_row", "commercial_hall"):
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
        for tag, nx_d, nz_d, hdist in cands:
            open_pts = 0.0
            for dstep in (1.8, 3.4, 5.2, 7.0):
                px = cx + nx_d * (hdist + dstep)
                pz = cz + nz_d * (hdist + dstep)
                ix = int(math.floor((px - gx0) / res))
                iz = int(math.floor((pz - gz0) / res))
                if 0 <= ix < nx and 0 <= iz < nz and not bldg_mask[iz, ix] and not rail_mask[iz, ix]:
                    open_pts += 1.0
                    if road_mask[iz, ix]:
                        open_pts += 0.5
            align = nx_d * rx + nz_d * rz
            val = open_pts * 2.5 + align * 1.4
            if val > best_open:
                best_open = val
                best_side = tag
        b["door_side"] = best_side

    # =========================================================================
    # AUTHENTIC INNER COURTYARDS & COMMERCIAL PARKING YARDS (0 ROAD/SIDEWALK OVERLAP!)
    # =========================================================================
    courtyards = []
    court_occ = blocked.copy()

    def try_place_courtyard(cx, cz, ux, uz, vx, vz, pref_len, pref_wid, kind, anchor_bldg):
        for sc in (1.0, 0.85, 0.72):
            hl = pref_len * 0.5 * sc
            hw = pref_wid * 0.5 * sc
            if hl < 3.6 or hw < 3.0:
                continue
            if not point_in_any_box(cx, cz, boxes):
                continue
            if not rect_clear_of_mask(cx, cz, ux, uz, vx, vz, hl, hw, court_occ, gx0, gz0, res, nx, nz):
                continue
            corners = rect_corners_xz(cx, cz, ux, uz, vx, vz, hl, hw)
            ys = [sampler.surface_y(px, pz, mode="max_ground") for px, pz in corners]
            ys.append(sampler.surface_y(cx, cz, mode="max_ground"))
            slope = max(ys) - min(ys)
            if slope > 2.4:
                continue
            # Double check ZERO overlap with roads, sidewalks, curbs, rail, or rivers!
            if not rect_clear_of_mask(
                cx, cz, ux, uz, vx, vz, hl + 0.6, hw + 0.6,
                live_transport_mask, gx0, gz0, res, nx, nz,
            ):
                continue

            rasterize_rect_into_mask(cx, cz, ux, uz, vx, vz, hl, hw, court_occ, gx0, gz0, res, nx, nz, pad=1.2)
            L_act, W_act = 2.0 * hl, 2.0 * hw
            n_stalls = max(2, min(8, int((L_act - 2.2) // 2.6))) if W_act >= 6.8 else 0
            if kind == "commercial_yard":
                paving = "asphalt"
            elif kind == "garage_court":
                paving = "asphalt" if (len(courtyards) % 3 != 0) else "pavers"
            else:
                # Village & farmstead Innenhoefe mix cobblestone & Verbundpflaster!
                paving = "cobble" if (len(courtyards) % 3 == 0) else ("pavers" if len(courtyards) % 3 == 1 else "asphalt")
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
                "has_bike_shelter": (L_act >= 10.8 and W_act >= 7.6 and (len(courtyards) % 2 == 0)),
                "has_trash_enclosure": (L_act >= 8.8 and W_act >= 6.6),
                "has_stone_wall": (kind != "commercial_yard" and (len(courtyards) % 2 == 0)),
                "paving": paving,
                "street": anchor_bldg.get("street", ""),
                "seed": (anchor_bldg["seed"] ^ (len(courtyards) * 2654435761)) & 0x7FFFFFFF,
            })
            return True
        return False

    # Pass 0 (Commercial zone): Loading & logistics parking yards in front of commercial halls!
    if is_comm_zone:
        hall_cands = [b for b in chosen if b["role"] == "commercial_hall"]
        hall_cands.sort(key=lambda r: -r["area"])
        for h in hall_cands:
            if len(courtyards) >= sec["max_courtyards"] // 2 + 4:
                break
            obb = h["obb"]
            ds = h.get("door_side", "v+")
            ux, uz, vx, vz = obb["ux"], obb["uz"], obb["vx"], obb["vz"]
            nx_d, nz_d = (vx, vz) if ds == "v+" else (-vx, -vz)
            c_len = max(14.0, min(28.0, obb["len"] * 0.88))
            c_wid = 11.5
            for off_e in (2.2, 4.0, 1.2):
                ccx = obb["cx"] + nx_d * (obb["wid"] * 0.5 + c_wid * 0.5 + off_e)
                ccz = obb["cz"] + nz_d * (obb["wid"] * 0.5 + c_wid * 0.5 + off_e)
                if try_place_courtyard(ccx, ccz, ux, uz, nx_d, nz_d, c_len, c_wid, "commercial_yard", h):
                    break

    # Pass 1: Garage-anchored courtyards directly facing Reihengaragen / garage doors
    garage_cands = [b for b in chosen if b["role"] in ("garage_row", "garage")]
    garage_cands.sort(key=lambda r: -r["obb"]["len"])
    for g in garage_cands:
        if len(courtyards) >= sec["max_courtyards"] // 2 + 3:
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

        c_len = max(9.5, min(20.0, span + 3.2))
        c_wid = 8.6
        ccx = obb["cx"] + nx_d * (hdist + c_wid * 0.5 + 1.4)
        ccz = obb["cz"] + nz_d * (hdist + c_wid * 0.5 + 1.4)
        try_place_courtyard(ccx, ccz, tx, tz, nx_d, nz_d, c_len, c_wid, "garage_court", g)

    # Pass 2: Inner residential & farmstead courtyards (Innenhoefe) behind village blocks & houses
    main_cands = [b for b in chosen if b["role"] in ("apartment_block", "village_mixed", "hessian_house")]
    main_cands.sort(key=lambda r: -(r["area"] + (120.0 if r["role"] == "apartment_block" else 0.0)))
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
            c_wid = 10.2 if m["role"] == "apartment_block" else 8.6
            for offset_extra in (2.2, 4.4, 1.4):
                ccx = obb["cx"] + nx_d * (obb["wid"] * 0.5 + c_wid * 0.5 + offset_extra)
                ccz = obb["cz"] + nz_d * (obb["wid"] * 0.5 + c_wid * 0.5 + offset_extra)
                if try_place_courtyard(ccx, ccz, ux, uz, nx_d, nz_d, c_len, c_wid, "residential_innenhof", m):
                    placed = True
                    break
            if placed:
                break

    # Compute surgical per-building masks & clearTrees rects (strictly inside Zone B & non-overlapping!)
    bldg_masks = []
    clear_trees = []
    for b in chosen:
        pad = 0.8
        r = {
            "minX": round(max(ZONE_X_MIN, b["x0"] - pad), 1),
            "maxX": round(min(ZONE_X_MAX, b["x1"] + pad), 1),
            "minZ": round(max(ZONE_Z_MIN, b["z0"] - pad), 1),
            "maxZ": round(min(ZONE_Z_MAX, b["z1"] + pad), 1),
        }
        bldg_masks.append(r)
        clear_trees.append(r)
    for c in courtyards:
        corners = rect_corners_xz(c["cx"], c["cz"], c["ux"], c["uz"], c["vx"], c["vz"], c["len"] * 0.5, c["wid"] * 0.5)
        xs = [p[0] for p in corners]
        zs = [p[1] for p in corners]
        clear_trees.append({
            "minX": round(max(ZONE_X_MIN, min(xs) - 0.5), 1),
            "maxX": round(min(ZONE_X_MAX, max(xs) + 0.5), 1),
            "minZ": round(max(ZONE_Z_MIN, min(zs) - 0.5), 1),
            "maxZ": round(min(ZONE_Z_MAX, max(zs) + 0.5), 1),
        })

    # Compact 2.5m terrain grid for fast exact Blender height sampling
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
        f"courts={len(courtyards):2d} roles={roles_summary}"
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
        "commercial_zone": is_comm_zone,
        "buildings": chosen,
        "courtyards": courtyards,
        "masks": bldg_masks,
        "clearTrees": clear_trees,
        "terrain_grid": {"x0": tx0, "z0": tz0, "step": step, "nx": tnx, "nz": tnz, "heights": hgrid},
    }


def main():
    print("=== Extracting Zone B: Edermuende & Guxhagen Sectors (DriveSim 3.0.0) ===")
    addr_pts, addr_xy = load_addresses()
    ex_boxes = load_exclusion_boxes()
    print(f"Loaded {len(addr_pts)} Zone B addresses and {len(ex_boxes)} existing landmark exclusion masks.")
    tile_cache = {}
    out = {"sectors": []}
    tot_b, tot_c = 0, 0
    for sec in SECTORS:
        rec = extract_sector(sec, ex_boxes, addr_pts, addr_xy, tile_cache)
        out["sectors"].append(rec)
        tot_b += len(rec["buildings"])
        tot_c += len(rec["courtyards"])
        # Append this sector's masks to ex_boxes to guarantee 0 inter-sector overlap!
        for m in rec["masks"]:
            ex_boxes.append((m["minX"], m["maxX"], m["minZ"], m["maxZ"]))

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
    print(f"Saved {OUT_JSON} ({os.path.getsize(OUT_JSON) / 1024.0:.1f} KB) | Total: {tot_b} buildings, {tot_c} inner courtyards")


if __name__ == "__main__":
    main()
