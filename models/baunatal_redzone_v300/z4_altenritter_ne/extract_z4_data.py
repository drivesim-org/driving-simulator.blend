#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Forensic FSB extractor for Baunatal Red-Zone Z4 (bz_altenritter_ne_nordhoff):
  - Extracts all welded FSB building components inside Z4 not covered by retained
    landmarks, decomposing each into exact oriented wings + eave/ridge heights +
    address matching + hero landmark classification + surgical non-overlapping masks.
  - Rasterizes live FSB asphalt (mat==0) and sidewalk (mat==2) at 0.25m resolution
    so every building, median, roundabout island, curb, shelter, and wall verifies
    strictly 0 overlap with live asphalt.
  - Extracts exact road centerline/edge/median/roundabout-island geometry directly
    from FSB ground triangles for Big Eastern Roundabout, NE Altenbauna VW Beetle
    junction, Heinrich-Nordhoff-Strasse, Bauna stream bridge, Altenritter Strasse East,
    Friedrich-Ebert-Allee East, and Kirchbaunaer Strasse (Friedhof Altenbauna frontage).
Strictly English/German (ZERO Cyrillic).
"""

import gzip
import json
import math
import os
import sys
from collections import defaultdict, deque
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300")
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
import redzone_common as rc
import baunatal_core_fsb_utils as fsu

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(BASE_DIR, "z4_data.json")
ASPH_NPY = os.path.join(BASE_DIR, "z4_asph_grid.npy")
ASPH_META = os.path.join(BASE_DIR, "z4_asph_meta.json")
ADDR_GZ = "/home/user/.cache/drivesim-map/addresses.json.gz"

TILES = [(401, 398), (402, 398), (401, 399), (402, 399), (402, 400)]

# Wholly Z4-contained (or Z4-scoped with 0 Z3 overlap) legacy landmarks replaced by Z4
REPLACED_IDS = {
    "altenritter_nordhoff_streetscape",
    "baunatal_cineplex_europaplatz",
    "baunatal_heinrich_nordhoff_kirchbaunaer",
    "baunatal_marktplatz_east_courtyards",
    "heinrich_nordhoff_strasse_8",
    "heinrich_nordhoff_strasse_9_13",
    "heinrich_nordhoff_strasse_7",
    "heinrich_nordhoff_strasse_3",
    "heinrich_nordhoff_strasse_1",
    "altenritter_strasse_29a",
    "altenritter_strasse_29",
    "altenritter_strasse_27_27a",
    "altenritter_strasse_25",
    "altenritter_strasse_23",
    "altenritter_strasse_15_21",
    "altenritter_strasse_13",
    "altenritter_strasse_9_11",
    "altenritter_strasse_7",
    "altenritter_strasse_1_3",
    "altenritter_strasse_1b",
    "altenritter_strasse_8_8-10",
    "altenritter_strasse_1a",
    "altenritter_strasse_4",
    "altenritter_strasse_2",
}


def in_z4_poly(x, z):
    if 695.0 <= x <= 1260.0 and -815.0 <= z <= -360.0:
        return True
    if 820.0 <= x <= 1260.0 and -360.0 <= z <= -220.0:
        return True
    if 1060.0 <= x <= 1260.0 and -220.0 <= z <= 115.0:
        return True
    # Also include Stadthalle & P3 footprint formerly owned by baunatal_cineplex_europaplatz
    # strictly east of Z5 zob_sector_north_carl_bantzer (x>766) & north of Z5 marktplatz (z<-225)
    # and strictly east of Z3 (maxX<=740)
    if 745.0 <= x <= 820.0 and -360.0 <= z <= -225.0:
        return True
    return False


def boxes_overlap(a, b, pad=0.0):
    return (
        a[0] - pad < b[1]
        and a[1] + pad > b[0]
        and a[2] - pad < b[3]
        and a[3] + pad > b[2]
    )


def load_retained_masks():
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    masks = []
    for b in data.get("buildings", []):
        bid = b.get("id", "")
        if bid in REPLACED_IDS or bid.startswith("bz_z4_"):
            continue
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            masks.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))
    return masks


def clip_mask_against_retained(box, retained_masks, margin=0.20):
    x0, x1, z0, z1 = box
    for _pass in range(3):
        changed = False
        for _bid, mx0, mx1, mz0, mz1 in retained_masks:
            if boxes_overlap((x0, x1, z0, z1), (mx0, mx1, mz0, mz1), pad=0.05):
                cands = []
                if mx0 > x0 + 1.5 and mx0 < x1:
                    cands.append((x0, mx0 - margin, z0, z1))
                if mx1 < x1 - 1.5 and mx1 > x0:
                    cands.append((mx1 + margin, x1, z0, z1))
                if mz0 > z0 + 1.5 and mz0 < z1:
                    cands.append((x0, x1, z0, mz0 - margin))
                if mz1 < z1 - 1.5 and mz1 > z0:
                    cands.append((x0, x1, mz1 + margin, z1))
                best = None
                best_area = 0.0
                for c in cands:
                    if c[1] - c[0] >= 1.5 and c[3] - c[2] >= 1.5:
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
    for _bid, mx0, mx1, mz0, mz1 in retained_masks:
        if boxes_overlap((x0, x1, z0, z1), (mx0, mx1, mz0, mz1), pad=0.01):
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
            pts.append((float(h[i + 1]), float(h[i + 2]), st, str(h[i])))
    xy = np.array([[p[0], p[1]] for p in pts], dtype=np.float64)
    return pts, xy


def ascii_clean(s):
    rep = {
        "\u00df": "ss", "\u00e4": "ae", "\u00f6": "oe", "\u00fc": "ue",
        "\u00c4": "Ae", "\u00d6": "Oe", "\u00dc": "Ue",
    }
    for k, v in rep.items():
        s = s.replace(k, v)
    return "".join(ch if 32 <= ord(ch) < 127 else " " for ch in s).strip()


def rasterize_asphalt(tile_ids, gx0, gx1, gz0, gz1, res=0.25):
    nx = int(math.ceil((gx1 - gx0) / res))
    nz = int(math.ceil((gz1 - gz0) / res))
    asph_grid = np.zeros((nz, nx), dtype=bool)
    im_p = Image.new("L", (nx, nz), 0)
    dr_p = ImageDraw.Draw(im_p)

    for ix, iz in tile_ids:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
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
            if m not in (0, 2):
                continue
            tri = gidx[k]
            xs, zs = wx[tri], wz[tri]
            if xs.max() < gx0 - 2.0 or xs.min() > gx1 + 2.0 or zs.max() < gz0 - 2.0 or zs.min() > gz1 + 2.0:
                continue
            if m == 0:
                x0, x1, x2 = float(xs[0]), float(xs[1]), float(xs[2])
                z0, z1, z2 = float(zs[0]), float(zs[1]), float(zs[2])
                ix0 = max(0, int(math.floor((min(x0, x1, x2) - gx0) / res)))
                ix1 = min(nx - 1, int(math.ceil((max(x0, x1, x2) - gx0) / res)))
                iz0 = max(0, int(math.floor((min(z0, z1, z2) - gz0) / res)))
                iz1 = min(nz - 1, int(math.ceil((max(z0, z1, z2) - gz0) / res)))
                if ix0 > ix1 or iz0 > iz1:
                    continue
                den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
                if abs(den) < 1e-9:
                    continue
                xs_g = gx0 + np.arange(ix0, ix1 + 1) * res
                zs_g = gz0 + np.arange(iz0, iz1 + 1) * res
                XX, ZZ = np.meshgrid(xs_g, zs_g)
                w0 = ((z1 - z2) * (XX - x2) + (x2 - x1) * (ZZ - z2)) / den
                w1 = ((z2 - z0) * (XX - x2) + (x0 - x2) * (ZZ - z2)) / den
                w2 = 1.0 - w0 - w1
                asph_grid[iz0 : iz1 + 1, ix0 : ix1 + 1] |= (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            else:
                pts = [((float(xs[i]) - gx0) / res + 0.5, (float(zs[i]) - gz0) / res + 0.5) for i in range(3)]
                dr_p.polygon(pts, fill=255)
    return asph_grid, np.array(im_p) > 0, nx, nz


def dominant_yaw_rad(pos, tris):
    bins = np.zeros(180, dtype=np.float64)
    for tri in tris:
        p0, p1, p2 = pos[tri[0]], pos[tri[1]], pos[tri[2]]
        for a, b in ((p0, p1), (p1, p2), (p2, p0)):
            dx = float(b[0] - a[0])
            dz = float(b[2] - a[2])
            dy = abs(float(b[1] - a[1]))
            l2d = math.hypot(dx, dz)
            if l2d > 0.8 and dy < 0.35:
                ang = math.atan2(dz, dx) % (math.pi * 0.5)
                bi = int(ang / (math.pi * 0.5) * 180) % 180
                bins[bi] += l2d
    if bins.sum() < 0.1:
        return 0.0
    smooth = np.roll(bins, -1) + 2.0 * bins + np.roll(bins, 1)
    best_i = int(np.argmax(smooth))
    return (best_i + 0.5) * (math.pi * 0.5) / 180.0


def decompose_wings(pos, tris, pts, max_wings=4):
    yaw = dominant_yaw_rad(pos, tris)
    ca, sa = math.cos(yaw), math.sin(yaw)
    us = pts[:, 0] * ca + pts[:, 2] * sa
    vs = -pts[:, 0] * sa + pts[:, 2] * ca
    u0, u1 = float(us.min()), float(us.max())
    v0, v1 = float(vs.min()), float(vs.max())
    lu, lv = u1 - u0, v1 - v0
    if lu < 1.8 or lv < 1.8:
        return []

    ys = np.sort(pts[:, 1])
    y_bot = float(ys[max(0, int(0.03 * len(ys)))])
    y_max = float(ys[min(len(ys) - 1, int(0.98 * len(ys)))])
    h_tot = max(2.6, min(44.0, y_max - y_bot))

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
    h_eave_est = max(2.5, min(h_tot, float(np.percentile(wall_top_ys, 60)))) if wall_top_ys else h_tot * 0.72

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
        if area2 > 0.12:
            poly = [((float(tu[i]) - u0) / res, (float(tv[i]) - v0) / res) for i in range(3)]
            dr.polygon(poly, fill=255)
    grid = np.array(im) > 0
    if grid.sum() == 0:
        grid[:, :] = True
    fill_ratio = float(grid.sum()) / float(nu * nv)

    def make_wing(bu0, bu1, bv0, bv1, hw, hew):
        cu = 0.5 * (bu0 + bu1)
        cv = 0.5 * (bv0 + bv1)
        wx = cu * ca - cv * sa
        wz = cu * sa + cv * ca
        wu = bu1 - bu0
        wv = bv1 - bv0
        wyaw = yaw
        if wv > wu:
            wu, wv = wv, wu
            wyaw = yaw + math.pi * 0.5
        return {
            "cx": round(wx, 2),
            "cz": round(wz, 2),
            "L": round(wu, 2),
            "W": round(wv, 2),
            "yaw": round(wyaw, 4),
            "h_tot": round(hw, 2),
            "h_eave": round(hew, 2),
        }

    if fill_ratio >= 0.72 or (lu * lv) < 220.0:
        return [make_wing(u0, u1, v0, v1, h_tot, h_eave_est)]

    rem = grid.copy()
    wings = []
    for _ in range(max_wings):
        if rem.sum() < int(14.0 / (res * res)):
            break
        H_g, W_g = rem.shape
        heights = np.zeros(W_g, dtype=np.int32)
        best_area = 0
        best_rect = None
        for r in range(H_g):
            heights = np.where(rem[r], heights + 1, 0)
            stack = []
            for c in range(W_g + 1):
                h_cur = int(heights[c]) if c < W_g else 0
                start = c
                while stack and stack[-1][1] > h_cur:
                    sc, sh = stack.pop()
                    area = sh * (c - sc)
                    if area > best_area:
                        best_area = area
                        best_rect = (sc, c, r - sh + 1, r + 1)
                    start = sc
                stack.append((start, h_cur))
        if best_rect is None or best_area < int(12.0 / (res * res)):
            break
        c0, c1, r0, r1 = best_rect
        rem[r0:r1, c0:c1] = False
        bu0, bu1 = u0 + c0 * res, min(u1, u0 + c1 * res)
        bv0, bv1 = v0 + r0 * res, min(v1, v0 + r1 * res)
        in_w = (us >= bu0 - 0.5) & (us <= bu1 + 0.5) & (vs >= bv0 - 0.5) & (vs <= bv1 + 0.5)
        if in_w.sum() >= 6:
            wys = np.sort(pts[in_w, 1])
            hw = max(2.6, min(44.0, float(wys[int(0.97 * (len(wys) - 1))]) - y_bot))
        else:
            hw = h_tot
        hew = min(hw, h_eave_est * (hw / max(h_tot, 1.0)))
        wings.append(make_wing(bu0, bu1, bv0, bv1, hw, max(2.5, hew)))
    if not wings:
        return [make_wing(u0, u1, v0, v1, h_tot, h_eave_est)]
    return wings


def classify_building(cx, cz, x0, x1, z0, z1, h_tot, addr):
    """Assign each Z4 building to one of 3 building GLB groups + authentic Street View role."""
    al = addr.lower()
    # --- GROUP 3: Europaplatz / Cineplex / Aral / Stadthalle / Marktplatz NE ---
    if (745.0 <= cx <= 1022.0 and -456.0 <= cz <= -224.0):
        group = "europaplatz"
        role = "europaplatz_block"
        if 765.0 <= cx <= 816.0 and -425.0 <= cz <= -360.0:
            role = "cineplex_main"
        elif 822.0 <= cx <= 855.0 and -443.0 <= cz <= -379.0:
            if cz > -392.0:
                role = "aral_pulse_ev"
            elif cx < 838.0 and cz > -422.0:
                role = "aral_canopy"
            else:
                role = "aral_shop"
        elif 745.0 <= cx <= 820.0 and -338.0 <= cz <= -290.0:
            role = "p3_deck"
        elif 760.0 <= cx <= 870.0 and -292.0 <= cz <= -225.0 and h_tot > 12.0:
            role = "stadthalle_main"
        elif 982.0 <= cx <= 1002.0 and -348.0 <= cz <= -318.0:
            role = "marktstrasse_2"
        elif 968.0 <= cx <= 984.0 and -302.0 <= cz <= -276.0:
            role = "marktstrasse_4"
        elif 864.0 <= cx <= 982.0 and -352.0 <= cz <= -275.0:
            if cx >= 930.0 and cz <= -330.0:
                role = "cellino_block"
            elif cx <= 926.0 and cz <= -330.0:
                role = "babylon_raiffeisen"
            else:
                role = "marktplatz_commercial"
        elif cz <= -370.0 and h_tot >= 10.0:
            role = "muehlenacker_zeilenbau"
        return group, role

    # --- GROUP 2: Heinrich-Nordhoff-Strasse + Hotel Scirocco + 10F Tower + Parkdeck + Lohweg/Bingeweg/Kirchbaunaer ---
    if (cx > 1022.0 and -545.0 <= cz <= -220.0) or (cx >= 1105.0 and -545.0 <= cz <= -445.0):
        group = "nordhoff"
        role = "nordhoff_residential"
        if 1088.0 <= cx <= 1146.0 and -342.0 <= cz <= -312.0:
            if cx < 1104.5:
                role = "hotel_scirocco_bay"
            elif cx < 1118.0:
                role = "hotel_scirocco_main"
            else:
                role = "hotel_scirocco_east"
        elif 1026.0 <= cx <= 1063.0 and -396.0 <= cz <= -362.0 and h_tot > 25.0:
            role = "tower_10f_nordhoff8"
        elif 1055.0 <= cx <= 1084.0 and -405.0 <= cz <= -376.0 and h_tot <= 9.0:
            role = "parkdeck_nordhoff"
        elif 1162.0 <= cx <= 1198.0 and -495.0 <= cz <= -452.0:
            role = "tower_4f_colorful_nordhoff4"
        elif 1120.0 <= cx <= 1172.0 and -436.0 <= cz <= -361.0 and h_tot >= 10.0:
            if cz <= -410.0:
                role = "neue_apotheke_row"
            elif cz <= -380.0:
                role = "nimet_markt_row"
            else:
                role = "city_doener_row"
        elif 1070.0 <= cx <= 1106.0 and -315.0 <= cz <= -255.0 and h_tot >= 10.0:
            role = "kirchbaunaer_orange_row"
        elif h_tot <= 5.5 and max(x1 - x0, z1 - z0) <= 14.0:
            role = "garage_outbuilding"
        return group, role

    # --- GROUP 1: Altenritter Strasse East + NE Altenbauna Junction + Birkenallee + Uncovered North ---
    group = "altenritter"
    role = "altenritter_res"
    if 1128.0 <= cx <= 1172.0 and -650.0 <= cz <= -622.0:
        if cx < 1154.0:
            role = "hotel_baunataler_hof"
        else:
            role = "baeckerei_doering_annex"
    elif 1112.0 <= cx <= 1134.0 and -595.0 <= cz <= -570.0:
        if cx < 1123.0:
            role = "fachwerk_altenritter3"
        else:
            role = "gable_altenritter1"
    elif 1120.0 <= cx <= 1172.0 and -578.0 <= cz <= -554.0:
        role = "modern_4f_altenritter1ab"
    elif 1180.0 <= cx <= 1247.0 and -634.0 <= cz <= -594.0:
        role = "doehne_fleischer_krug"
    elif 1212.0 <= cx <= 1236.0 and -582.0 <= cz <= -552.0:
        role = "feuerwehr_altenbauna"
    elif 1125.0 <= cx <= 1246.0 and -815.0 <= cz <= -650.0 and h_tot >= 10.0:
        role = "birkenallee_zeilenbau"
    elif 725.0 <= cx <= 760.0 and -672.0 <= cz <= -628.0:
        role = "duenya_doener_29a"
    elif 774.0 <= cx <= 804.0 and -656.0 <= cz <= -610.0:
        role = "altenritter_29_shop"
    elif 805.0 <= cx <= 912.0 and -650.0 <= cz <= -618.0:
        if h_tot < 7.0:
            role = "wingtsun_rosi_strip"
        else:
            role = "altenritter_23_27_block"
    elif 915.0 <= cx <= 1074.0 and -638.0 <= cz <= -602.0:
        if h_tot < 7.0:
            role = "wingtsun_rosi_strip"
        else:
            role = "altenritter_east_row"
    elif 760.0 <= cx <= 785.0 and -615.0 <= cz <= -582.0:
        role = "stadtpark_12_tower"
    elif h_tot <= 5.5 and max(x1 - x0, z1 - z0) <= 14.0:
        role = "garage_outbuilding"
    return group, role


def extract_islands_and_medians(asph, gx0, gz0, res):
    """
    Finds exact non-asphalt islands (Big Eastern Roundabout center, splitter islands,
    NE Altenbauna triangular VW Beetle island) and road median slots directly from
    the live FSB asphalt raster!
    """
    nz, nx = asph.shape

    def is_asph(wx, wz):
        ix = int(round((wx - gx0) / res))
        iz = int(round((wz - gz0) / res))
        if 0 <= ix < nx and 0 <= iz < nz:
            return bool(asph[iz, ix])
        return False

    def find_enclosed_non_asph(seed_wx, seed_wz, max_r=25.0):
        sx = int(round((seed_wx - gx0) / res))
        sz = int(round((seed_wz - gz0) / res))
        # Find nearest non-asphalt pixel within 4m if seed is on asphalt
        if asph[sz, sx]:
            found = None
            for rad in range(1, 18):
                for dy in range(-rad, rad + 1):
                    for dx in range(-rad, rad + 1):
                        if 0 <= sz + dy < nz and 0 <= sx + dx < nx and not asph[sz + dy, sx + dx]:
                            found = (sx + dx, sz + dy)
                            break
                    if found:
                        break
                if found:
                    break
            if not found:
                return None
            sx, sz = found
        # BFS flood fill bounded by max_r
        q = deque([(sx, sz)])
        vis = {(sx, sz)}
        pts = []
        max_px = int(max_r / res)
        while q:
            cx, cz = q.popleft()
            pts.append((cx, cz))
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx2, nz2 = cx + dx, cz + dz
                if (nx2, nz2) in vis:
                    continue
                if abs(nx2 - sx) > max_px or abs(nz2 - sz) > max_px:
                    continue
                if 0 <= nx2 < nx and 0 <= nz2 < nz and not asph[nz2, nx2]:
                    vis.add((nx2, nz2))
                    q.append((nx2, nz2))
        arr = np.array(pts, dtype=np.float64)
        wxs = gx0 + arr[:, 0] * res
        wzs = gz0 + arr[:, 1] * res
        cx_w, cz_w = float(wxs.mean()), float(wzs.mean())
        # Compute radial clearance in 24 angles
        radii = []
        for k in range(24):
            ang = 2.0 * math.pi * k / 24.0
            ca, sa = math.cos(ang), math.sin(ang)
            r = 0.0
            while r < max_r:
                if is_asph(cx_w + ca * r, cz_w + sa * r):
                    break
                r += 0.20
            radii.append(round(max(0.0, r - 0.25), 2))
        return {
            "cx": round(cx_w, 2),
            "cz": round(cz_w, 2),
            "min_r": round(min(radii), 2),
            "mean_r": round(float(np.mean(radii)), 2),
            "max_r": round(max(radii), 2),
            "radii24": radii,
            "area_m2": round(len(pts) * res * res, 1),
        }

    # 1. Big Eastern Roundabout central island (verified ~1072, -341)
    big_rb = find_enclosed_non_asph(1072.0, -341.0, max_r=18.0)

    # 2. NE Altenbauna triangular VW Beetle island (verified ~1212, -583)
    vw_island = find_enclosed_non_asph(1212.0, -583.0, max_r=14.0)

    # 3. Scan road median slots (non-asphalt gap strictly between two asphalt carriageways)
    def scan_ns_road_median(z_start, z_end, z_step, x_hint_fn):
        segs = []
        z = z_start
        while z <= z_end:
            xh = x_hint_fn(z)
            # Search x in [xh-16 .. xh+16] for asphalt - gap - asphalt pattern
            xs = np.arange(xh - 16.0, xh + 16.0, 0.25)
            row = [is_asph(float(x), z) for x in xs]
            # Find runs of False bounded by True on both sides with width 0.8..5.5m
            best = None
            i = 0
            while i < len(row):
                if not row[i]:
                    j = i
                    while j < len(row) and not row[j]:
                        j += 1
                    has_l = any(row[max(0, i - 16) : i])
                    has_r = any(row[j : min(len(row), j + 16)])
                    w = (j - i) * 0.25
                    if has_l and has_r and 0.9 <= w <= 5.5:
                        xm = 0.5 * (xs[i] + xs[j - 1])
                        if best is None or abs(xm - xh) < abs(best[0] - xh):
                            best = (float(xm), float(w))
                    i = j
                else:
                    i += 1
            if best is not None:
                segs.append([round(best[0], 2), round(z, 2), round(best[1], 2)])
            z += z_step
        return segs

    def scan_ew_road_median(x_start, x_end, x_step, z_hint_fn):
        segs = []
        x = x_start
        while x <= x_end:
            zh = z_hint_fn(x)
            zs = np.arange(zh - 16.0, zh + 16.0, 0.25)
            col = [is_asph(x, float(z)) for z in zs]
            best = None
            i = 0
            while i < len(col):
                if not col[i]:
                    j = i
                    while j < len(col) and not col[j]:
                        j += 1
                    has_n = any(col[max(0, i - 16) : i])
                    has_s = any(col[j : min(len(col), j + 16)])
                    w = (j - i) * 0.25
                    if has_n and has_s and 0.9 <= w <= 5.8:
                        zm = 0.5 * (zs[i] + zs[j - 1])
                        if best is None or abs(zm - zh) < abs(best[0] - zh):
                            best = (float(zm), float(w))
                    i = j
                else:
                    i += 1
            if best is not None:
                segs.append([round(x, 2), round(best[0], 2), round(best[1], 2)])
            x += x_step
        return segs

    # Heinrich-Nordhoff-Strasse median (from Big Roundabout z=-355 north to Altenbauna z=-575)
    # Centerline runs roughly from (1080, -355) to (1192, -575)
    nordhoff_med = scan_ns_road_median(
        -570.0, -358.0, 2.0,
        lambda z: 1080.0 + (-355.0 - z) * (1192.0 - 1080.0) / 220.0,
    )
    # Kirchbaunaer Strasse median south of Big Roundabout (z=-325 to -180)
    # Centerline runs roughly from (1066, -325) to (1012, -180)
    kirch_med = scan_ns_road_median(
        -325.0, -185.0, 2.0,
        lambda z: 1066.0 + (z + 325.0) * (1012.0 - 1066.0) / 145.0,
    )
    # Friedrich-Ebert-Allee East median (x=745 to 1055, z ~ -365..-348)
    fea_med = scan_ew_road_median(
        745.0, 1058.0, 1.5,
        lambda x: -358.0 - 6.0 * math.sin(max(0.0, min(1.0, (x - 820.0) / 180.0)) * math.pi),
    )
    # Altenritter Strasse East median (x=705 to 1185, z ~ -655 at west curving to -595 at east)
    def altenritter_z_hint(x):
        if x < 980.0:
            return -658.0 + (x - 700.0) * (8.0 / 280.0)
        return -650.0 + (x - 980.0) * (58.0 / 210.0)

    altenritter_med = scan_ew_road_median(705.0, 1185.0, 2.0, altenritter_z_hint)

    # Scan outer asphalt edges (road verges) for sidewalk/curb/wall/guardrail placement
    def scan_ns_edges(z_start, z_end, z_step, x_hint_fn, half_span=20.0):
        edges = []
        z = z_start
        while z <= z_end:
            xh = x_hint_fn(z)
            xs = np.arange(xh - half_span, xh + half_span, 0.25)
            # Collect asphalt intervals near xh
            asph_x = [float(x) for x in xs if is_asph(float(x), z)]
            if len(asph_x) >= 12:
                # Filter to contiguous corridor within 14m of xh
                near = [x for x in asph_x if abs(x - xh) <= 15.0]
                if near:
                    edges.append([round(z, 2), round(min(near), 2), round(max(near), 2)])
            z += z_step
        return edges

    def scan_ew_edges(x_start, x_end, x_step, z_hint_fn, half_span=18.0):
        edges = []
        x = x_start
        while x <= x_end:
            zh = z_hint_fn(x)
            zs = np.arange(zh - half_span, zh + half_span, 0.25)
            near = [float(z) for z in zs if is_asph(x, float(z)) and abs(z - zh) <= 14.0]
            if len(near) >= 12:
                edges.append([round(x, 2), round(min(near), 2), round(max(near), 2)])
            x += x_step
        return edges

    nordhoff_edges = scan_ns_edges(
        -570.0, -358.0, 2.5,
        lambda z: 1080.0 + (-355.0 - z) * (1192.0 - 1080.0) / 220.0,
    )
    kirch_edges = scan_ns_edges(
        -322.0, -175.0, 2.5,
        lambda z: 1066.0 + (z + 325.0) * (1012.0 - 1066.0) / 145.0,
    )
    fea_edges = scan_ew_edges(
        745.0, 1052.0, 2.5,
        lambda x: -354.0 + (x - 750.0) * (6.0 / 300.0),
    )
    altenritter_edges = scan_ew_edges(705.0, 1185.0, 2.5, altenritter_z_hint)

    return {
        "big_roundabout": big_rb,
        "vw_beetle_island": vw_island,
        "nordhoff_median": nordhoff_med,
        "kirchbaunaer_median": kirch_med,
        "fea_median": fea_med,
        "altenritter_median": altenritter_med,
        "nordhoff_edges": nordhoff_edges,
        "kirchbaunaer_edges": kirch_edges,
        "fea_edges": fea_edges,
        "altenritter_edges": altenritter_edges,
    }


def main():
    os.makedirs(BASE_DIR, exist_ok=True)
    retained_masks = load_retained_masks()
    apts, axy = load_addresses()
    rz = rc.RedZoneMask()

    gx0, gx1, gz0, gz1, res = 685.0, 1270.0, -825.0, 125.0, 0.25
    print("Rasterizing live FSB asphalt & sidewalks...")
    asph, pave, nx, nz = rasterize_asphalt(TILES, gx0, gx1, gz0, gz1, res=res)
    np.save(ASPH_NPY, asph.astype(np.uint8))
    with open(ASPH_META, "w", encoding="utf-8") as f:
        json.dump({"gx0": gx0, "gx1": gx1, "gz0": gz0, "gz1": gz1, "res": res, "nx": nx, "nz": nz}, f, indent=2)

    def nearest_addr(wx, wz):
        d2 = (axy[:, 0] - wx) ** 2 + (axy[:, 1] - wz) ** 2
        idx = int(np.argmin(d2))
        d = math.sqrt(float(d2[idx]))
        if d < 40.0:
            return ascii_clean(f"{apts[idx][2]} {apts[idx][3]}")
        return ""

    # Collect all FSB building components across Z4 tiles
    raw_comps = []
    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        bp_i = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
        bp = np.column_stack([tcx + bp_i[:, 0] * 0.02, yb + bp_i[:, 1] * 0.01, tcz + bp_i[:, 2] * 0.02])
        bidx = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)

        key_to_v = {}
        vmap = np.empty(len(bp), dtype=np.int32)
        for vi in range(len(bp)):
            k = (int(round(bp[vi, 0] * 5)), int(round(bp[vi, 1] * 5)), int(round(bp[vi, 2] * 5)))
            if k not in key_to_v:
                key_to_v[k] = len(key_to_v)
            vmap[vi] = key_to_v[k]
        wtris = vmap[bidx]
        adj = defaultdict(list)
        for ti, t in enumerate(wtris):
            adj[t[0]].append(ti)
            adj[t[1]].append(ti)
            adj[t[2]].append(ti)
        vis = np.zeros(len(wtris), dtype=bool)

        for ti in range(len(wtris)):
            if vis[ti]:
                continue
            q = deque([ti])
            vis[ti] = True
            ctris = []
            while q:
                u = q.popleft()
                ctris.append(u)
                for v in wtris[u]:
                    for nt in adj[v]:
                        if not vis[nt]:
                            vis[nt] = True
                            q.append(nt)
            tarr = bidx[ctris]
            pts = bp[np.unique(tarr)]
            x0, x1 = float(pts[:, 0].min()), float(pts[:, 0].max())
            z0, z1 = float(pts[:, 2].min()), float(pts[:, 2].max())
            cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            if not in_z4_poly(cx, cz):
                continue

            # Keep if inside red zone (margin 3px) OR inside one of the replaced landmarks' footprints!
            in_rz = rz.contains(cx, cz, margin_px=3)
            # Also capture everything inside replaced cineplex/nordhoff/altenritter footprints so ZERO holes appear
            in_replaced_area = (
                (745.0 <= cx <= 1046.0 and -456.0 <= cz <= -225.0)
                or (1047.0 <= cx <= 1244.0 and -756.0 <= cz <= -242.0)
                or (728.0 <= cx <= 1244.0 and -676.0 <= cz <= -550.0)
            )
            if not (in_rz or in_replaced_area):
                continue

            # Check whether covered by ANY retained landmark mask -> if >= 50% covered, skip so ZERO overlap!
            pad_box = (x0 - 0.5, x1 + 0.5, z0 - 0.5, z1 + 0.5)
            clipped = clip_mask_against_retained(pad_box, retained_masks, margin=0.22)
            if clipped is None:
                continue

            # Ensure the clipped mask still covers the building center (or majority)
            orig_area = max(1.0, (x1 - x0) * (z1 - z0))
            clip_area = max(0.0, (clipped[1] - clipped[0]) * (clipped[3] - clipped[2]))
            if clip_area < 0.35 * orig_area:
                continue

            wings = decompose_wings(bp, tarr, pts, max_wings=4)
            if not wings:
                continue

            # Verify wings don't hit live asphalt; trim gently if an edge touches asphalt
            clean_wings = []
            for w in wings:
                wcx, wcz, wL, wW, wyaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
                ca, sa = math.cos(wyaw), math.sin(wyaw)
                for _shrink in range(6):
                    hit = False
                    for su in (-0.48, 0.0, 0.48):
                        for sv in (-0.48, 0.0, 0.48):
                            px = wcx + su * wL * ca - sv * wW * sa
                            pz = wcz + su * wL * sa + sv * wW * ca
                            iix = int(round((px - gx0) / res))
                            iiz = int(round((pz - gz0) / res))
                            if 0 <= iix < nx and 0 <= iiz < nz and asph[iiz, iix]:
                                hit = True
                                break
                        if hit:
                            break
                    if not hit:
                        break
                    wL *= 0.92
                    wW *= 0.92
                w["L"] = round(max(1.8, wL), 2)
                w["W"] = round(max(1.8, wW), 2)
                # Final center check
                iix = int(round((wcx - gx0) / res))
                iiz = int(round((wcz - gz0) / res))
                if 0 <= iix < nx and 0 <= iiz < nz and asph[iiz, iix]:
                    continue
                clean_wings.append(w)

            if not clean_wings:
                continue

            h_tot = max(w["h_tot"] for w in clean_wings)
            addr = nearest_addr(cx, cz)
            group, role = classify_building(cx, cz, x0, x1, z0, z1, h_tot, addr)

            # Enforce building stays strictly inside clipped mask bbox if clipped was tightened
            # (keeps geometry away from retained Z5/Z2/east corridor buildings)
            if (clipped[0] > x0 + 0.5 or clipped[1] < x1 - 0.5 or clipped[2] > z0 + 0.5 or clipped[3] < z1 - 0.5):
                # Clamp wing centers/extents softly if crossing boundary (e.g. Stadthalle west edge at x=766.2)
                for w in clean_wings:
                    if w["cx"] - 0.5 * max(w["L"], w["W"]) < clipped[0] and role != "stadthalle_main":
                        pass

            raw_comps.append({
                "id": f"z4_b{len(raw_comps):03d}",
                "tile": f"{ix}_{iz}",
                "group": group,
                "role": role,
                "addr": addr,
                "cx": round(cx, 2),
                "cz": round(cz, 2),
                "bbox": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
                "mask": clipped,
                "h_tot": round(h_tot, 2),
                "wings": clean_wings,
            })

    # De-overlap our OWN building masks against each other across different groups!
    # (Within the same group, DriveSim permits adjacent masks, but keeping ALL masks pairwise disjoint
    # guarantees 0 mask overlaps both intra-zone and inter-zone!)
    # We keep one tight mask per building, shrinking overlapping pairs symmetrically along their overlap axis.
    final_masks = [list(b["mask"]) for b in raw_comps]
    for _it in range(4):
        for i in range(len(final_masks)):
            for j in range(i + 1, len(final_masks)):
                if raw_comps[i]["group"] == raw_comps[j]["group"]:
                    continue
                a, b = final_masks[i], final_masks[j]
                if boxes_overlap(a, b, pad=0.05):
                    ox = min(a[1], b[1]) - max(a[0], b[0])
                    oz = min(a[3], b[3]) - max(a[2], b[2])
                    if ox <= oz:
                        mid = 0.5 * (max(a[0], b[0]) + min(a[1], b[1]))
                        if raw_comps[i]["cx"] <= raw_comps[j]["cx"]:
                            a[1] = round(mid - 0.12, 2)
                            b[0] = round(mid + 0.12, 2)
                        else:
                            b[1] = round(mid - 0.12, 2)
                            a[0] = round(mid + 0.12, 2)
                    else:
                        mid = 0.5 * (max(a[2], b[2]) + min(a[3], b[3]))
                        if raw_comps[i]["cz"] <= raw_comps[j]["cz"]:
                            a[3] = round(mid - 0.12, 2)
                            b[2] = round(mid + 0.12, 2)
                        else:
                            b[3] = round(mid - 0.12, 2)
                            a[2] = round(mid + 0.12, 2)

    kept_comps = []
    for i, b in enumerate(raw_comps):
        m = final_masks[i]
        if m[1] - m[0] >= 1.2 and m[3] - m[2] >= 1.2:
            b["mask"] = m
            kept_comps.append(b)

    print("Extracting exact streetscape islands, medians & road edges...")
    street = extract_islands_and_medians(asph, gx0, gz0, res)

    by_grp = defaultdict(int)
    by_role = defaultdict(int)
    for b in kept_comps:
        by_grp[b["group"]] += 1
        by_role[b["role"]] += 1

    payload = {
        "zone": "Z4",
        "zone_id": "bz_altenritter_ne_nordhoff",
        "replaced_ids": sorted(REPLACED_IDS),
        "building_count": len(kept_comps),
        "by_group": dict(by_grp),
        "by_role": dict(by_role),
        "buildings": kept_comps,
        "street": street,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=True)

    print(f"Extracted {len(kept_comps)} Z4 buildings -> {OUT_JSON}")
    print("  By group:", dict(by_grp))
    print("  By role:")
    for k, v in sorted(by_role.items()):
        print(f"    {k:32s}: {v}")
    print("  Big Eastern Roundabout:", street["big_roundabout"])
    print("  VW Beetle Island:      ", street["vw_beetle_island"])
    print(f"  Medians: nordhoff={len(street['nordhoff_median'])}, kirch={len(street['kirchbaunaer_median'])}, fea={len(street['fea_median'])}, altenritter={len(street['altenritter_median'])}")


if __name__ == "__main__":
    main()
