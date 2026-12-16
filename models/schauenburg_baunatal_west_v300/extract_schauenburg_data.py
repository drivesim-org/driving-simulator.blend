#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Forensic FSB footprint, road/sidewalk-clearance, terrain-slope, and German inner-courtyard
(Innenhof) extractor for Zone A: Schauenburg v3.0.0 (5 exclusive sectors).

Hard bounds enforced on every building, wing, mask, and courtyard:
  x in [-7200.0, -3200.0], z in [-3200.0, -600.0]

Guarantees:
  - 0% overlap with any existing landmarks.json mask (read under flock /tmp/drivesim_landmarks.lock)
  - 0% live FSB road or sidewalk covering (ground_a8 in (0, 2))
  - Authentic Nordhessen / Schauenburg building archetypes, Fachwerk cores & Innenhoefe
  - 0 Cyrillic anywhere in JSON output
"""

import fcntl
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
OUT_JSON = os.path.join(BASE_DIR, "schauenburg_data.json")
LANDMARKS_JSON = fsu.LANDMARKS_JSON
LOCK_PATH = "/tmp/drivesim_landmarks.lock"
ADDR_GZ = "/home/user/.cache/drivesim-map/addresses.json.gz"

# Strict Zone A hard bounds
HARD_X0, HARD_X1 = -7200.0, -3200.0
HARD_Z0, HARD_Z1 = -3200.0, -600.0

# 5 compact, dense, 100% disjoint Schauenburg sectors strictly inside [-7200,-3200] x [-3200,-600].
# Every sector avoids existing masks schauenburg_hoof_elgershausen and schauenburg_breitenbach_kirche.
SECTOR_DEFS = [
    {
        "id": "schauenburg_hoof_east_corridor",
        "title": "Schauenburg-Hoof East Corridor (Korbacher Str., Philipp-Hoffmeister-Str. & Yards)",
        "district": "hoof_east",
        "tiles": [(392, 393), (393, 393), (393, 394)],
        "anchor": [-3450.0, -3105.0],
        "radius": 530.0,
        "boxes": [
            (-3975.0, -3204.0, -3196.0, -2980.0),
        ],
        "main_streets": [
            "Korbacher Strasse",
            "Philipp-Hoffmeister-Strasse",
            "Gartenstrasse",
            "An der Breite",
            "Wolwerskopf",
            "Marie-Hassenpflug-Weg",
        ],
        "fachwerk_bias": 0.34,
        "max_buildings": 86,
        "max_courtyards": 12,
    },
    {
        "id": "schauenburg_breitenbach_core",
        "title": "Schauenburg-Breitenbach Village Core (Langenbergstr., Lange Str., Bachstr. & Fachwerk Hoefe)",
        "district": "breitenbach_core",
        "tiles": [(386, 393), (387, 393), (388, 393), (387, 394), (388, 394)],
        "anchor": [-6170.0, -3010.0],
        "radius": 520.0,
        "boxes": [
            (-6580.0, -5820.0, -3196.0, -2872.0),
        ],
        "main_streets": [
            "Langenbergstrasse",
            "Lange Strasse",
            "Bachstrasse",
            "Hainbuchenstrasse",
            "Hauptstrasse",
            "Emserhofer Strasse",
            "Heinrichstrasse",
            "Niedensteiner Strasse",
        ],
        "fachwerk_bias": 0.48,
        "max_buildings": 86,
        "max_courtyards": 12,
    },
    {
        "id": "schauenburg_breitenbach_yards",
        "title": "Schauenburg-Breitenbach North Yards (Niedensteiner Str., Friedrich-Ebert-Str. & Garagenhoefe)",
        "district": "breitenbach_yards",
        "tiles": [(386, 394), (387, 394), (388, 394)],
        "anchor": [-6280.0, -2725.0],
        "radius": 560.0,
        "boxes": [
            (-6730.0, -5860.0, -2868.0, -2490.0),
        ],
        "main_streets": [
            "Niedensteiner Strasse",
            "Friedrich-Ebert-Strasse",
            "Fritz-Erler-Strasse",
            "Goetheweg",
            "Mozartstrasse",
            "An der Emsmuehle",
            "Am Festplatz",
        ],
        "fachwerk_bias": 0.24,
        "max_buildings": 86,
        "max_courtyards": 13,
    },
    {
        "id": "schauenburg_elmshagen_core",
        "title": "Schauenburg-Elmshagen Historic Core (Falkensteinstr., Steingasse, Jakobstr. & Farmstead Hoefe)",
        "district": "elmshagen_core",
        "tiles": [(387, 397), (387, 398), (388, 397), (388, 398)],
        "anchor": [-5975.0, -945.0],
        "radius": 470.0,
        "boxes": [
            (-6320.0, -5762.0, -1160.0, -745.0),
        ],
        "main_streets": [
            "Falkensteinstrasse",
            "Steingasse",
            "Jakobstrasse",
            "Biergasse",
            "Wilhelmstrasse",
            "Karlstrasse",
        ],
        "fachwerk_bias": 0.52,
        "max_buildings": 86,
        "max_courtyards": 12,
    },
    {
        "id": "schauenburg_elmshagen_hoefe",
        "title": "Schauenburg-Elmshagen East Courtyards (Schoene Aussicht, Am Sonnenhang & Hillside Hoefe)",
        "district": "elmshagen_hoefe",
        "tiles": [(388, 397), (388, 398), (389, 398)],
        "anchor": [-5565.0, -895.0],
        "radius": 380.0,
        "boxes": [
            (-5758.0, -5375.0, -1060.0, -760.0),
        ],
        "main_streets": [
            "Schoene Aussicht",
            "Am Sonnenhang",
            "Steingasse",
            "Brunnenstrasse",
            "Zur Freiheit",
        ],
        "fachwerk_bias": 0.34,
        "max_buildings": 86,
        "max_courtyards": 12,
    },
]

OWN_IDS = {s["id"] for s in SECTOR_DEFS}


def _ascii_de(text):
    """Transliterates German umlauts & sharp-s to pure ASCII (zero non-ASCII / zero Cyrillic)."""
    rep = {
        "\u00e4": "ae", "\u00f6": "oe", "\u00fc": "ue", "\u00df": "ss",
        "\u00c4": "Ae", "\u00d6": "Oe", "\u00dc": "Ue",
    }
    out = str(text)
    for k, v in rep.items():
        out = out.replace(k, v)
    return out.encode("ascii", "ignore").decode("ascii")


def load_existing_masks():
    """Reads landmarks.json safely under flock /tmp/drivesim_landmarks.lock."""
    os.makedirs(os.path.dirname(LOCK_PATH), exist_ok=True)
    with open(LOCK_PATH, "a+") as lk:
        fcntl.flock(lk.fileno(), fcntl.LOCK_SH)
        try:
            with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
        finally:
            fcntl.flock(lk.fileno(), fcntl.LOCK_UN)
    masks = []
    for b in data.get("buildings", []):
        bid = b.get("id", "")
        if bid in OWN_IDS:
            continue
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            masks.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))
    return masks


def load_addresses():
    with gzip.open(ADDR_GZ, "rt", encoding="utf-8") as f:
        data = json.load(f)
    pts = []
    for s in data.get("streets", []):
        c = _ascii_de(s.get("c") or "")
        name = _ascii_de(s.get("n") or "")
        h = s.get("h", [])
        for i in range(0, len(h), 3):
            wx, wz = float(h[i + 1]), float(h[i + 2])
            if HARD_X0 - 80.0 <= wx <= HARD_X1 + 80.0 and HARD_Z0 - 80.0 <= wz <= HARD_Z1 + 80.0:
                pts.append((wx, wz, name, _ascii_de(str(h[i])), c))
    xy = np.array([[p[0], p[1]] for p in pts], dtype=np.float64) if pts else np.zeros((0, 2))
    return pts, xy


def rasterize_roads(tile_ids, gx0, gx1, gz0, gz1, res=0.5):
    """
    Rasterizes ALL live FSB road & sidewalk triangles (ground_a8 in (0, 2))
    onto a 0.5 m grid. Returns (road_and_sidewalk_bool, asphalt_bool, nx, nz, road_pts_xy).
    """
    nx = int(math.ceil((gx1 - gx0) / res))
    nz = int(math.ceil((gz1 - gz0) / res))
    im_road = Image.new("L", (nx, nz), 0)
    dr_r = ImageDraw.Draw(im_road)
    im_asph = Image.new("L", (nx, nz), 0)
    dr_a = ImageDraw.Draw(im_asph)

    road_centers = []
    for ix, iz in tile_ids:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        if "ground_pos" not in secs or "ground_idx" not in secs or "ground_a8" not in secs:
            continue
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp[:, 0] * 0.02
        wz = tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            m = int(mats[k])
            if m not in (0, 2):
                continue
            tri = gidx[k]
            xs = wx[tri]
            zs = wz[tri]
            if xs.max() < gx0 - 2.0 or xs.min() > gx1 + 2.0 or zs.max() < gz0 - 2.0 or zs.min() > gz1 + 2.0:
                continue
            pts = [((float(xs[i]) - gx0) / res, (float(zs[i]) - gz0) / res) for i in range(3)]
            dr_r.polygon(pts, fill=255)
            if m == 0:
                dr_a.polygon(pts, fill=255)
                road_centers.append((float(xs.mean()), float(zs.mean())))

    road_arr = np.array(im_road) > 0
    asph_arr = np.array(im_asph) > 0
    rpts = np.array(road_centers, dtype=np.float64) if road_centers else np.zeros((0, 2))
    return road_arr, asph_arr, nx, nz, rpts


def dilate_mask(mask, radius_cells):
    r = int(radius_cells)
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


def in_any_box(x, z, boxes):
    return any(x0 <= x <= x1 and z0 <= z <= z1 for x0, x1, z0, z1 in boxes)


def box_in_hard_bounds(bx0, bx1, bz0, bz1, pad=1.0):
    return (
        bx0 - pad >= HARD_X0
        and bx1 + pad <= HARD_X1
        and bz0 - pad >= HARD_Z0
        and bz1 + pad <= HARD_Z1
    )


def box_overlaps_masks(bx0, bx1, bz0, bz1, masks, pad=1.6):
    for _, mx0, mx1, mz0, mz1 in masks:
        if bx1 + pad >= mx0 and bx0 - pad <= mx1 and bz1 + pad >= mz0 and bz0 - pad <= mz1:
            return True
    return False


def extract_components(tile_ids, boxes, masks):
    comps = []
    seen = []
    for ix, iz in tile_ids:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        if "bldg_pos" not in secs or "bldg_idx" not in secs:
            continue
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        bp = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
        pos = np.column_stack([tcx + bp[:, 0] * 0.02, yb + bp[:, 1] * 0.01, tcz + bp[:, 2] * 0.02])
        bi = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)

        n_v = len(pos)
        parent = list(range(n_v))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        for t in bi:
            union(int(t[0]), int(t[1]))
            union(int(t[1]), int(t[2]))
        vkey = {}
        for vi in range(n_v):
            k = (int(round(pos[vi, 0] * 4.0)), int(round(pos[vi, 2] * 4.0)))
            if k in vkey:
                union(vi, vkey[k])
            else:
                vkey[k] = vi

        ct = {}
        for t in bi:
            ct.setdefault(find(int(t[0])), []).append(t)

        for r, tl in ct.items():
            tarr = np.array(tl, dtype=np.int32)
            vids = np.unique(tarr)
            pts = pos[vids]
            bx0, bx1 = float(pts[:, 0].min()), float(pts[:, 0].max())
            bz0, bz1 = float(pts[:, 2].min()), float(pts[:, 2].max())
            by0, by1 = float(pts[:, 1].min()), float(pts[:, 1].max())
            cx, cz = 0.5 * (bx0 + bx1), 0.5 * (bz0 + bz1)
            if not in_any_box(cx, cz, boxes):
                continue
            if not box_in_hard_bounds(bx0, bx1, bz0, bz1, pad=1.2):
                continue
            if (bx1 - bx0) < 2.6 and (bz1 - bz0) < 2.6:
                continue
            if box_overlaps_masks(bx0, bx1, bz0, bz1, masks, pad=1.8):
                continue
            if any((cx - sx) ** 2 + (cz - sz) ** 2 < 3.5 for sx, sz in seen):
                continue
            seen.append((cx, cz))
            comps.append({
                "pos": pos,
                "tris": tarr,
                "pts": pts,
                "bbox": (bx0, bx1, bz0, bz1),
                "cx": cx,
                "cz": cz,
                "y0": by0,
                "y1": by1,
                "h": max(2.8, by1 - by0),
            })
    return comps


def dominant_yaw_rad(pos, tris):
    bins = np.zeros(180, dtype=np.float64)
    for tri in tris:
        p0, p1, p2 = pos[tri[0]], pos[tri[1]], pos[tri[2]]
        for a, b in ((p0, p1), (p1, p2), (p2, p0)):
            dx = float(b[0] - a[0])
            dz = float(b[2] - a[2])
            dy = abs(float(b[1] - a[1]))
            l2d = math.hypot(dx, dz)
            if l2d > 1.2 and dy < 0.35:
                ang = math.atan2(dz, dx) % (math.pi * 0.5)
                bi = int(ang / (math.pi * 0.5) * 180) % 180
                bins[bi] += l2d
    if bins.sum() < 0.1:
        return 0.0
    smooth = np.roll(bins, -1) + 2.0 * bins + np.roll(bins, 1)
    best_i = int(np.argmax(smooth))
    return (best_i + 0.5) * (math.pi * 0.5) / 180.0


def decompose_wings(comp):
    """Decomposes an FSB building component into 1..3 clean rectangular wings matching real footprint & heights."""
    pos = comp["pos"]
    tris = comp["tris"]
    pts = comp["pts"]
    yaw = dominant_yaw_rad(pos, tris)
    ca, sa = math.cos(yaw), math.sin(yaw)

    us = pts[:, 0] * ca + pts[:, 2] * sa
    vs = -pts[:, 0] * sa + pts[:, 2] * ca
    u0, u1 = float(us.min()), float(us.max())
    v0, v1 = float(vs.min()), float(vs.max())
    lu, lv = u1 - u0, v1 - v0
    if lu < 2.5 or lv < 2.5:
        return []

    ys = np.sort(pts[:, 1])
    y_bot = float(ys[max(0, int(0.04 * len(ys)))])
    y_max = float(ys[min(len(ys) - 1, int(0.98 * len(ys)))])
    h_tot = max(2.8, min(19.5, y_max - y_bot))

    wall_top_ys = []
    for tri in tris:
        tp = pos[tri]
        e1 = tp[1] - tp[0]
        e2 = tp[2] - tp[0]
        ny = abs(float(e1[2] * e2[0] - e1[0] * e2[2]))
        nx_c = float(e1[1] * e2[2] - e1[2] * e2[1])
        nz_c = float(e1[0] * e2[1] - e1[1] * e2[0])
        nlen = math.sqrt(nx_c * nx_c + ny * ny + nz_c * nz_c)
        if nlen > 1e-6 and (ny / nlen) < 0.25:
            wall_top_ys.append(float(tp[:, 1].max()) - y_bot)
    if wall_top_ys:
        w_med = float(np.percentile(wall_top_ys, 60))
        h_eave_est = max(2.6, min(h_tot, w_med))
    else:
        h_eave_est = h_tot * 0.72

    res = 0.5
    nu = max(4, int(math.ceil(lu / res)))
    nv = max(4, int(math.ceil(lv / res)))
    im = Image.new("L", (nu, nv), 0)
    dr = ImageDraw.Draw(im)
    for tri in tris:
        tp = pos[tri]
        tu = tp[:, 0] * ca + tp[:, 2] * sa
        tv = -tp[:, 0] * sa + tp[:, 2] * ca
        area2 = abs((tu[1] - tu[0]) * (tv[2] - tv[0]) - (tu[2] - tu[0]) * (tv[1] - tv[0]))
        if area2 > 0.18:
            poly = [((float(tu[i]) - u0) / res, (float(tv[i]) - v0) / res) for i in range(3)]
            dr.polygon(poly, fill=255)
    grid = np.array(im) > 0
    if grid.sum() == 0:
        grid[:, :] = True
    fill_ratio = float(grid.sum()) / float(nu * nv)

    def make_wing(bu0, bu1, bv0, bv1, h_w, he_w):
        cu = 0.5 * (bu0 + bu1)
        cv = 0.5 * (bv0 + bv1)
        wx = cu * ca - cv * sa
        wz = cu * sa + cv * ca
        w_u = bu1 - bu0
        w_v = bv1 - bv0
        wyaw = yaw
        if w_v > w_u:
            w_u, w_v = w_v, w_u
            wyaw = yaw + math.pi * 0.5
        return {
            "cx": round(wx, 2),
            "cz": round(wz, 2),
            "L": round(w_u, 2),
            "W": round(w_v, 2),
            "yaw": round(wyaw, 4),
            "h_tot": round(h_w, 2),
            "h_eave": round(he_w, 2),
        }

    if fill_ratio >= 0.72 or (lu * lv) < 210.0:
        return [make_wing(u0, u1, v0, v1, h_tot, h_eave_est)]

    rem = grid.copy()
    wings = []
    for _ in range(3):
        if rem.sum() < int(16.0 / (res * res)):
            break
        H_g, W_g = rem.shape
        heights = np.zeros(W_g, dtype=np.int32)
        best = (0, 0, 0, 0, 0)
        for r in range(H_g):
            heights = np.where(rem[r], heights + 1, 0)
            stack = []
            for c in range(W_g + 1):
                cur_h = int(heights[c]) if c < W_g else 0
                start_c = c
                while stack and stack[-1][1] > cur_h:
                    sc, sh = stack.pop()
                    area = sh * (c - sc)
                    if area > best[0]:
                        best = (area, r - sh + 1, r + 1, sc, c)
                    start_c = sc
                stack.append((start_c, cur_h))
        area, r0, r1, c0, c1 = best
        if area * res * res < 18.0:
            break
        wu = (c1 - c0) * res
        wv = (r1 - r0) * res
        if wu < 2.8 or wv < 2.8:
            rem[r0:r1, c0:c1] = False
            continue
        in_w = (
            (us >= u0 + c0 * res - 0.5) & (us <= u0 + c1 * res + 0.5)
            & (vs >= v0 + r0 * res - 0.5) & (vs <= v0 + r1 * res + 0.5)
        )
        if np.any(in_w):
            wy = np.sort(pts[in_w, 1])
            hw = max(2.8, min(19.5, float(wy[min(len(wy) - 1, int(0.97 * len(wy)))]) - y_bot))
            hew = min(hw, h_eave_est)
        else:
            hw, hew = h_tot, h_eave_est
        wings.append(make_wing(u0 + c0 * res, u0 + c1 * res, v0 + r0 * res, v0 + r1 * res, hw, hew))
        rem[r0:r1, c0:c1] = False

    if not wings:
        wings.append(make_wing(u0, u1, v0, v1, h_tot, h_eave_est))
    return wings


def rect_corners(cx, cz, L, W, yaw, pad=0.0):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hl = max(0.1, L * 0.5 + pad)
    hw = max(0.1, W * 0.5 + pad)
    return [
        (cx + sx * hl * ca - sz * hw * sa, cz + sx * hl * sa + sz * hw * ca)
        for sx, sz in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ]


def rect_in_hard_bounds(cx, cz, L, W, yaw, pad=1.0):
    for wx, wz in rect_corners(cx, cz, L, W, yaw, pad=pad):
        if wx < HARD_X0 or wx > HARD_X1 or wz < HARD_Z0 or wz > HARD_Z1:
            return False
    return True


def rect_hits_grid(cx, cz, L, W, yaw, grid_bool, gx0, gz0, res=0.5, pad=0.0, max_frac=0.0):
    """Exact dense grid check of an oriented rectangle against a boolean hazard mask."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hl = max(0.1, L * 0.5 + pad)
    hw = max(0.1, W * 0.5 + pad)
    nu = max(4, int(math.ceil((2 * hl) / (res * 0.65))))
    nv = max(4, int(math.ceil((2 * hw) / (res * 0.65))))
    nz, nx = grid_bool.shape
    hits = 0
    tot = 0
    for u in np.linspace(-hl, hl, nu):
        for v in np.linspace(-hw, hw, nv):
            wx = cx + u * ca - v * sa
            wz = cz + u * sa + v * ca
            ix = int(round((wx - gx0) / res))
            iz = int(round((wz - gz0) / res))
            if 0 <= ix < nx and 0 <= iz < nz:
                tot += 1
                if grid_bool[iz, ix]:
                    hits += 1
    if tot == 0:
        return True
    if max_frac <= 0.0:
        return hits > 0
    return (hits / tot) > max_frac


def nearest_road_info(cx, cz, rpts):
    if len(rpts) == 0:
        return 999.0, 0.0, 1.0
    d2 = (rpts[:, 0] - cx) ** 2 + (rpts[:, 1] - cz) ** 2
    idx = int(np.argmin(d2))
    d = math.sqrt(float(d2[idx]))
    rx, rz = float(rpts[idx, 0]) - cx, float(rpts[idx, 1]) - cz
    ln = max(1e-6, math.hypot(rx, rz))
    return d, rx / ln, rz / ln


def rect_terrain_dz(ts, cx, cz, L, W, yaw):
    zs = [ts.surface_y(wx, wz, mode="max_ground") for wx, wz in rect_corners(cx, cz, L, W, yaw, pad=0.0)]
    zs.append(ts.surface_y(cx, cz, mode="max_ground"))
    return max(zs) - min(zs)


def extract_inner_courtyards(sec, ts, buildings, road_arr, all_bldg_arr, existing_masks, gx0, gz0, res, rpts):
    """
    Finds real open German inner-courtyard (Innenhof) pockets flanked by our modeled buildings
    with STRICT 0% live-road/sidewalk overlap (>= 2.5 m buffer from road_arr), >= 1.4 m buffer
    from all real buildings, strict Zone A hard bounds, 0 overlap with existing masks, and
    hillside terrain-slope checks so garages and parking courts sit naturally on Schauenburg slopes.
    """
    nz, nx = road_arr.shape
    road_buf = dilate_mask(road_arr, int(round(2.5 / res)))   # 2.5 m strict buffer from roads & sidewalks!
    bldg_buf = dilate_mask(all_bldg_arr, int(round(1.4 / res)))

    in_sec = np.zeros((nz, nx), dtype=bool)
    for bx0, bx1, bz0, bz1 in sec["boxes"]:
        ix0 = max(0, int(math.floor((bx0 - gx0) / res)))
        ix1 = min(nx, int(math.ceil((bx1 - gx0) / res)))
        iz0 = max(0, int(math.floor((bz0 - gz0) / res)))
        iz1 = min(nz, int(math.ceil((bz1 - gz0) / res)))
        in_sec[iz0:iz1, ix0:ix1] = True

    free = in_sec & (~road_buf) & (~bldg_buf)
    near_bldg = dilate_mask(all_bldg_arr, int(round(16.0 / res)))
    free = free & near_bldg

    cands = []
    # Prioritize courtyard aprons right in front of real FSB garages first
    for b in buildings:
        if b["kind"] != "garage":
            continue
        w0 = b["wings"][0]
        ca, sa = math.cos(w0["yaw"]), math.sin(w0["yaw"])
        rx, rz = b["road_dir"]
        n1x, n1z = -sa, ca
        if n1x * rx + n1z * rz < 0:
            n1x, n1z = -n1x, -n1z
        cx = w0["cx"] + n1x * (w0["W"] * 0.5 + 6.0)
        cz = w0["cz"] + n1z * (w0["W"] * 0.5 + 6.0)
        cands.append((cx, cz, w0["yaw"], b["street"], b["id"]))

    # Behind and beside residential buildings (genuine rear Innenhoefe!)
    for b in buildings:
        if b["kind"] == "garage":
            continue
        w0 = b["wings"][0]
        rx, rz = b["road_dir"]
        ca, sa = math.cos(w0["yaw"]), math.sin(w0["yaw"])
        n1x, n1z = -sa, ca
        if n1x * rx + n1z * rz > 0:
            n1x, n1z = -n1x, -n1z
        for dist_m in (w0["W"] * 0.5 + 8.5, w0["W"] * 0.5 + 13.5):
            cx = w0["cx"] + n1x * dist_m
            cz = w0["cz"] + n1z * dist_m
            cands.append((cx, cz, w0["yaw"], b["street"], b["id"]))
        for sign in (-1.0, 1.0):
            cx = w0["cx"] + sign * ca * (w0["L"] * 0.5 + 8.0)
            cz = w0["cz"] + sign * sa * (w0["L"] * 0.5 + 8.0)
            cands.append((cx, cz, w0["yaw"], b["street"], b["id"]))

    hazard = (~free)
    used_mask = np.zeros((nz, nx), dtype=bool)
    courtyards = []
    max_cy = int(sec.get("max_courtyards", 12))

    size_tiers = [
        (19.0, 13.5, "full_parking_garage_court"),
        (16.5, 11.5, "parking_garage_court"),
        (14.5, 10.2, "parking_garden_court"),
        (12.0,  8.5, "compact_courtyard"),
        (10.0,  7.5, "pocket_court"),
    ]

    for cx, cz, yaw, street, src_bid in cands:
        if len(courtyards) >= max_cy:
            break
        if any(math.hypot(cx - c["cx"], cz - c["cz"]) < 24.0 for c in courtyards):
            continue
        nb = sum(1 for b in buildings if math.hypot(b["cx"] - cx, b["cz"] - cz) <= 36.0)
        if nb < 2:
            continue
        rd, rdx, rdz = nearest_road_info(cx, cz, rpts)
        if rd > 60.0 or rd < 5.5:
            continue

        chosen = None
        for L, W, ctype in size_tiers:
            for try_yaw in (yaw, yaw + math.pi * 0.5):
                if not rect_in_hard_bounds(cx, cz, L, W, try_yaw, pad=2.0):
                    continue
                # Check against existing landmarks masks
                cs_pts = rect_corners(cx, cz, L, W, try_yaw, pad=1.5)
                cx0 = min(p[0] for p in cs_pts)
                cx1 = max(p[0] for p in cs_pts)
                cz0 = min(p[1] for p in cs_pts)
                cz1 = max(p[1] for p in cs_pts)
                if box_overlaps_masks(cx0, cx1, cz0, cz1, existing_masks, pad=1.0):
                    continue
                if rect_hits_grid(cx, cz, L, W, try_yaw, hazard | used_mask, gx0, gz0, res=res, pad=0.6, max_frac=0.0):
                    continue
                # Double-check 0.0% hits on raw live road_arr (roads + sidewalks!) with generous 2.2 m safety pad!
                if rect_hits_grid(cx, cz, L, W, try_yaw, road_arr, gx0, gz0, res=res, pad=2.2, max_frac=0.0):
                    continue
                # Check terrain slope across courtyard pad
                dz_cy = rect_terrain_dz(ts, cx, cz, L, W, try_yaw)
                if dz_cy > 3.2:
                    continue
                chosen = (L, W, try_yaw, ctype, dz_cy)
                break
            if chosen:
                break

        if not chosen:
            continue
        L, W, cyaw, ctype, dz_cy = chosen

        ca, sa = math.cos(cyaw), math.sin(cyaw)
        nx_v, nz_v = -sa, ca
        front_sign = 1 if (nx_v * rdx + nz_v * rdz) >= 0 else -1

        # Garage row placed where terrain slope allows clean stepped seating
        has_garage_row = (L >= 14.0 and W >= 10.0 and dz_cy <= 2.95)
        n_garages = 0
        if has_garage_row:
            n_garages = min(5, max(3, int((L - 3.4) // 2.90)))
        n_stalls = max(2, min(6, int((L - 2.2) // 2.65)))

        courtyards.append({
            "id": f"{sec['id']}_cy_{len(courtyards) + 1:02d}",
            "cx": round(cx, 2),
            "cz": round(cz, 2),
            "L": round(L, 2),
            "W": round(W, 2),
            "yaw": round(cyaw, 4),
            "front_sign": front_sign,
            "ctype": ctype,
            "has_garage_row": has_garage_row,
            "n_garages": n_garages,
            "n_stalls": n_stalls,
            "has_shed": (W >= 8.5 and L >= 11.5),
            "has_bike_rack": (L >= 11.0),
            "has_stone_wall": (len(courtyards) % 2 == 0),
            "street": street,
            "road_dist": round(rd, 1),
            "terrain_dz": round(dz_cy, 2),
        })

        hl, hw = L * 0.5 + 1.8, W * 0.5 + 1.8
        im_u = Image.new("L", (nx, nz), 0)
        dr_u = ImageDraw.Draw(im_u)
        corners = [
            ((cx + sx * hl * ca - sz * hw * sa - gx0) / res,
             (cz + sx * hl * sa + sz * hw * ca - gz0) / res)
            for sx, sz in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ]
        dr_u.polygon(corners, fill=255)
        used_mask |= (np.array(im_u) > 0)

    return courtyards


def main():
    existing_masks = load_existing_masks()
    apts, axy = load_addresses()
    print(f"Loaded {len(existing_masks)} existing landmarks masks and {len(apts)} Schauenburg-bounds address points.")

    # Track our own sector masks too so no two of our 5 sectors ever touch!
    running_masks = list(existing_masks)

    out = {"sectors": []}
    tot_bldgs = 0
    tot_wings = 0
    tot_garages = 0
    tot_cys = 0

    for sec in SECTOR_DEFS:
        boxes = sec["boxes"]
        gx0 = min(b[0] for b in boxes) - 30.0
        gx1 = max(b[1] for b in boxes) + 30.0
        gz0 = min(b[2] for b in boxes) - 30.0
        gz1 = max(b[3] for b in boxes) + 30.0
        res = 0.5

        road_arr, asph_arr, nx, nz, rpts = rasterize_roads(sec["tiles"], gx0, gx1, gz0, gz1, res=res)
        ts = fsu.FSBSurfaceSampler(sec["tiles"], sec["anchor"][0], sec["anchor"][1], roi=(gx0, gx1, gz0, gz1), cell_size=4.0)
        comps = extract_components(sec["tiles"], boxes, running_masks)

        ranked = []
        for comp in comps:
            cx, cz = comp["cx"], comp["cz"]
            rd, rdx, rdz = nearest_road_info(cx, cz, rpts)
            st_name = ""
            hnum = ""
            if len(axy) > 0:
                d2 = (axy[:, 0] - cx) ** 2 + (axy[:, 1] - cz) ** 2
                ai = int(np.argmin(d2))
                if d2[ai] <= 75.0 ** 2:
                    st_name = apts[ai][2]
                    hnum = apts[ai][3]
            on_main = st_name in sec["main_streets"]
            bx0, bx1, bz0, bz1 = comp["bbox"]
            area = (bx1 - bx0) * (bz1 - bz0)
            is_low_gar = (comp["h"] <= 4.4 and min(bx1 - bx0, bz1 - bz0) <= 7.8 and area <= 210.0)
            anc_d = math.hypot(cx - sec["anchor"][0], cz - sec["anchor"][1])
            score = (140.0 if on_main else 0.0) + (55.0 if is_low_gar else 0.0) + max(0.0, 240.0 - anc_d) - rd * 0.75 + min(65.0, area * 0.14)
            ranked.append((score, rd, (rdx, rdz), st_name, hnum, on_main, is_low_gar, comp))

        ranked.sort(key=lambda r: -r[0])

        # Rasterize ALL real components so courtyards never collide with ANY real building!
        im_all_bldg = Image.new("L", (nx, nz), 0)
        dr_ab = ImageDraw.Draw(im_all_bldg)
        for _, _, _, _, _, _, _, comp in ranked:
            bx0, bx1, bz0, bz1 = comp["bbox"]
            dr_ab.rectangle([(bx0 - gx0) / res, (bz0 - gz0) / res, (bx1 - gx0) / res, (bz1 - gz0) / res], fill=255)
        all_bldg_arr = np.array(im_all_bldg) > 0

        buildings = []
        bldg_masks = []
        n_ret_cur = 0
        n_apt_cur = 0
        max_ret = 5
        max_apt = 10 if sec["district"] in ("hoof_east", "breitenbach_yards") else 6
        retail_streets = {
            "Korbacher Strasse", "Philipp-Hoffmeister-Strasse",
            "Hauptstrasse", "Langenbergstrasse", "Niedensteiner Strasse",
            "Falkensteinstrasse", "Schoene Aussicht",
        }
        for score, rd, rdir, st_name, hnum, on_main, is_low_gar, comp in ranked:
            if len(buildings) >= sec["max_buildings"]:
                break
            wings = decompose_wings(comp)
            valid_wings = []
            for w in wings:
                # Strict hard bounds including roof overhang + plinth pad
                if not rect_in_hard_bounds(w["cx"], w["cz"], w["L"], w["W"], w["yaw"], pad=1.0):
                    continue
                # Strict 0% road/sidewalk overlap check (with +0.55 m pad for roof eaves/plinth/steps!)
                if rect_hits_grid(w["cx"], w["cz"], w["L"], w["W"], w["yaw"], road_arr, gx0, gz0, res=res, pad=0.55, max_frac=0.0):
                    # Try gently inset footprint (0.45 m smaller) if building is flush against a tight village lane
                    if w["L"] >= 4.5 and w["W"] >= 4.2 and not rect_hits_grid(w["cx"], w["cz"], w["L"] - 0.8, w["W"] - 0.8, w["yaw"], road_arr, gx0, gz0, res=res, pad=0.55, max_frac=0.0):
                        w = dict(w)
                        w["L"] = round(w["L"] - 0.8, 2)
                        w["W"] = round(w["W"] - 0.8, 2)
                    else:
                        continue
                valid_wings.append(w)
            if not valid_wings:
                continue

            w0 = valid_wings[0]
            h_tot = max(w["h_tot"] for w in valid_wings)
            tot_area = sum(w["L"] * w["W"] for w in valid_wings)
            seed = int(abs(round(comp["cx"] * 17.3 + comp["cz"] * 31.7))) & 0x7FFFFFFF
            r01 = ((seed * 1103515245 + 12345) & 0x7FFFFFFF) / float(0x80000000)

            if is_low_gar or (h_tot <= 4.35 and min(w0["L"], w0["W"]) <= 7.2 and tot_area <= 185.0):
                kind = "garage"
            elif n_ret_cur < max_ret and st_name in retail_streets and rd <= 18.0 and w0["L"] >= 11.0 and h_tot >= 7.2 and r01 < 0.24:
                kind = "retail_plinth"
                n_ret_cur += 1
            elif n_apt_cur < max_apt and h_tot >= 10.6 and (w0["L"] >= 18.0 or tot_area >= 290.0) and r01 >= sec["fachwerk_bias"] * 0.85:
                kind = "apartment_block"
                n_apt_cur += 1
            elif r01 < sec["fachwerk_bias"] and h_tot <= 14.5 and w0["L"] <= 25.0:
                kind = "fachwerk_village"
            else:
                kind = "hessian_house"

            xs_c, zs_c = [], []
            for w in valid_wings:
                for wx, wz in rect_corners(w["cx"], w["cz"], w["L"], w["W"], w["yaw"], pad=0.55):
                    xs_c.append(wx)
                    zs_c.append(wz)
            m_box = {
                "minX": round(min(xs_c), 1),
                "maxX": round(max(xs_c), 1),
                "minZ": round(min(zs_c), 1),
                "maxZ": round(max(zs_c), 1),
            }
            if not box_in_hard_bounds(m_box["minX"], m_box["maxX"], m_box["minZ"], m_box["maxZ"], pad=0.0):
                continue
            if box_overlaps_masks(m_box["minX"], m_box["maxX"], m_box["minZ"], m_box["maxZ"], running_masks, pad=0.4):
                continue

            bid = f"{sec['id']}_b{len(buildings) + 1:03d}"
            buildings.append({
                "id": bid,
                "cx": round(comp["cx"], 2),
                "cz": round(comp["cz"], 2),
                "kind": kind,
                "street": st_name,
                "housenumber": hnum,
                "on_main": on_main,
                "road_dist": round(rd, 1),
                "road_dir": [round(rdir[0], 4), round(rdir[1], 4)],
                "seed": seed,
                "wings": valid_wings,
                "mask": m_box,
            })
            bldg_masks.append(m_box)

        # Ensure every sector has at least 2 apartment_blocks (with SpandrelPanelDE stairwells!)
        # and at least 1 retail_plinth on the main street for village authenticity & night-QA proof!
        if sum(1 for b in buildings if b["kind"] == "apartment_block") < 2:
            cands_apt = sorted(
                [b for b in buildings if b["kind"] == "hessian_house" and b["wings"][0]["L"] >= 13.0 and b["wings"][0]["h_tot"] >= 8.0],
                key=lambda b: -(b["wings"][0]["L"] * b["wings"][0]["h_tot"]),
            )
            for b in cands_apt[:2]:
                b["kind"] = "apartment_block"
        if sum(1 for b in buildings if b["kind"] == "retail_plinth") < 1:
            cands_ret = sorted(
                [b for b in buildings if b["kind"] in ("hessian_house", "fachwerk_village") and b["wings"][0]["L"] >= 10.5 and b["road_dist"] <= 22.0],
                key=lambda b: b["road_dist"],
            )
            if cands_ret:
                cands_ret[0]["kind"] = "retail_plinth"

        # Register our chosen building masks into running_masks so later sectors never overlap!
        for bm in bldg_masks:
            running_masks.append((sec["id"], bm["minX"], bm["maxX"], bm["minZ"], bm["maxZ"]))

        courtyards = extract_inner_courtyards(sec, ts, buildings, road_arr, all_bldg_arr, existing_masks, gx0, gz0, res, rpts)

        kcounts = {}
        for b in buildings:
            kcounts[b["kind"]] = kcounts.get(b["kind"], 0) + 1
        n_wings = sum(len(b["wings"]) for b in buildings)
        cy_gar_rows = sum(1 for c in courtyards if c["has_garage_row"])
        cy_gar_bays = sum(int(c["n_garages"]) for c in courtyards if c["has_garage_row"])
        print(
            f"Sector {sec['id']:34s}: {len(buildings):2d} bldgs ({n_wings:3d} wings), "
            f"types={kcounts}, courtyards={len(courtyards):2d} (gar_rows={cy_gar_rows}, gar_bays={cy_gar_bays})"
        )
        tot_bldgs += len(buildings)
        tot_wings += n_wings
        tot_garages += kcounts.get("garage", 0) + cy_gar_rows
        tot_cys += len(courtyards)

        out["sectors"].append({
            "id": sec["id"],
            "title": sec["title"],
            "district": sec["district"],
            "tiles": sec["tiles"],
            "anchor": sec["anchor"],
            "radius": sec["radius"],
            "boxes": sec["boxes"],
            "buildings": buildings,
            "courtyards": courtyards,
            "masks": bldg_masks,
        })

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=True)
    print(f"\nSaved {OUT_JSON}: {tot_bldgs} buildings ({tot_wings} wings), {tot_cys} courtyards, {tot_garages} garage units/rows.")


if __name__ == "__main__":
    main()
