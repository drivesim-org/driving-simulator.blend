#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Zone F: Kassel West Hillside (Brasselsberg, Bad Wilhelmshoehe-Sued, Druseltal,
Marbachshoehe & Suesterfeld-Helleboehn) Real-Data Extractor — DriveSim 3.0.0.

Extracts 100% real HVBG LoD2 individual building footprints, exact sloped hillside
terrain heights, live FSB asphalt/sidewalk/tram exclusion grids, and verified
0-road-covering terraced drives, retaining walls, Reihengaragen & Innenhoefe across
5 exclusive, disjoint Kassel West sectors (strictly x in [-600, 3900], z in [-6450, -3450]):
  1. kassel_west_brasselsberg_villas    (Konrad-Adenauer-Str. / Brasselsbergstr. hillside villas)
  2. kassel_west_bad_wilhelmshoehe_sued (Kurhausstr. / Baunsbergstr. / Tram 3 Kurviertel)
  3. kassel_west_druseltal_corridor     (Druseltalstrasse clinics, residential blocks & courtyards)
  4. kassel_west_marbachshoehe_hoefe    (Marbachshoehe modern urban-village blocks & Innenhoefe)
  5. kassel_west_suesterfeld_helleboehn (Suesterfeld-Helleboehn postwar blocks & Reihengaragen, x <= 3900)

100% English/German ASCII, zero Cyrillic. Uses baunatal_core_fsb_utils.py directly.
"""

import fcntl
import gzip
import json
import math
import os
import struct
import sys
from collections import defaultdict, deque

import numpy as np
from PIL import Image, ImageDraw

WORK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_brasselsberg_west_v300"
FSB_UTILS_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
NZ_UTILS_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
for _d in (FSB_UTILS_DIR, NZ_UTILS_DIR):
    if _d not in sys.path:
        sys.path.insert(0, _d)

import baunatal_core_fsb_utils as fsu
import extract_niederzwehren_data as nz_ext

MAP_CACHE = "/home/user/.cache/drivesim-map"
LANDMARKS_JSON = fsu.LANDMARKS_JSON
LOCK_PATH = "/tmp/drivesim_landmarks.lock"
GLB_ROOT = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
OUT_JSON = os.path.join(WORK_DIR, "kassel_west_data.json")
DIAG_DIR = os.path.join(WORK_DIR, "diag_maps")
os.makedirs(DIAG_DIR, exist_ok=True)

# Hard Zone F world coordinate envelope
ZONE_F_XMIN, ZONE_F_XMAX = -600.0, 3900.0
ZONE_F_ZMIN, ZONE_F_ZMAX = -6450.0, -3450.0

SECTORS = [
    {
        "id": "kassel_west_brasselsberg_villas",
        "name": "Kassel West Brasselsberg Hillside Villas and Terraced Drives",
        "bbox": [520.0, 935.0, -4740.0, -4180.0],
        "anchor": [730.0, -4460.0],
        "radius": 1250.0,
        "style_profile": "brasselsberg_villas",
        "priority_streets": ["Konrad-Adenauer-Str", "Brasselsbergstr", "Nordshaeuser", "Nordsh"],
        "max_buildings": 94,
    },
    {
        "id": "kassel_west_bad_wilhelmshoehe_sued",
        "name": "Kassel West Bad Wilhelmshoehe-Sued Kurviertel and Tram 3 Hillside",
        "bbox": [975.0, 1655.0, -6405.0, -5965.0],
        "anchor": [1330.0, -6195.0],
        "radius": 1300.0,
        "style_profile": "wilhelmshoehe_kurviertel",
        "priority_streets": ["Kurhausstr", "Baunsbergstr", "Brabanter", "Hugo-Preu", "Max-Planck"],
        "max_buildings": 92,
    },
    {
        "id": "kassel_west_druseltal_corridor",
        "name": "Kassel West Druseltalstrasse Corridor, Clinics and Hillside Courtyards",
        "bbox": [1660.0, 2480.0, -5955.0, -5575.0],
        "anchor": [2080.0, -5765.0],
        "radius": 1350.0,
        "style_profile": "druseltal_clinic_corridor",
        "priority_streets": ["Druseltalstr", "Baunsbergstr", "Moselweg", "Heideweg", "Doenche"],
        "max_buildings": 90,
    },
    {
        "id": "kassel_west_marbachshoehe_hoefe",
        "name": "Kassel West Marbachshoehe Modern Urban-Village Blocks and Innenhoefe",
        "bbox": [2530.0, 3055.0, -5985.0, -5540.0],
        "anchor": [2810.0, -5760.0],
        "radius": 1250.0,
        "style_profile": "marbachshoehe_modern",
        "priority_streets": ["Marie-Calm", "Ludwig-Erhard", "Auguste-F", "Druseltalstr", "Heinrich-Sch"],
        "max_buildings": 96,
    },
    {
        "id": "kassel_west_suesterfeld_helleboehn",
        "name": "Kassel West Suesterfeld-Helleboehn Postwar Blocks, Reihengaragen and Courtyards",
        "bbox": [3080.0, 3760.0, -5420.0, -4820.0],
        "anchor": [3380.0, -5110.0],
        "radius": 1300.0,
        "style_profile": "suesterfeld_postwar",
        "priority_streets": ["Eugen-Richter", "Suesterfeld", "Helleboehn", "Schwarzwald", "Eifelweg", "Spessart"],
        "max_buildings": 106,
    },
]

OWN_IDS = {s["id"] for s in SECTORS}


def load_existing_exclusion_boxes():
    """Flock-guarded read of ALL existing landmarks (masks + GLB bounds + 12 m buffer)."""
    with open(LOCK_PATH, "w") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_SH)
        try:
            with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
                lm = json.load(f)
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)

    boxes = []
    for b in lm["buildings"]:
        bid = b.get("id", "")
        if bid in OWN_IDS:
            continue
        pad = 12.0
        ms = list(b.get("masks", []))
        if "mask" in b and b["mask"] not in ms:
            ms.append(b["mask"])
        for m in ms:
            boxes.append((
                bid,
                float(m["minX"]) - pad,
                float(m["maxX"]) + pad,
                float(m["minZ"]) - pad,
                float(m["maxZ"]) + pad,
            ))
        bx, bz = float(b.get("x", 0.0)), float(b.get("z", 0.0))
        if -1200.0 <= bx <= 4600.0 and -7300.0 <= bz <= -2800.0:
            p = os.path.join(GLB_ROOT, b.get("glb", ""))
            if os.path.exists(p):
                try:
                    with open(p, "rb") as gf:
                        data = gf.read()
                    jlen = struct.unpack_from("<I", data, 12)[0]
                    gltf = json.loads(data[20 : 20 + jlen].decode("utf-8"))
                    xs0, xs1, zs0, zs1 = [], [], [], []
                    for mesh in gltf.get("meshes", []):
                        for pr in mesh.get("primitives", []):
                            ai = pr.get("attributes", {}).get("POSITION")
                            if ai is not None:
                                acc = gltf["accessors"][ai]
                                if "min" in acc and "max" in acc:
                                    xs0.append(acc["min"][0])
                                    xs1.append(acc["max"][0])
                                    zs0.append(acc["min"][2])
                                    zs1.append(acc["max"][2])
                    if xs0:
                        boxes.append((
                            bid + "_glb",
                            bx + min(xs0) - 10.0,
                            bx + max(xs1) + 10.0,
                            bz + min(zs0) - 10.0,
                            bz + max(zs1) + 10.0,
                        ))
                except Exception:
                    pass
    return boxes


def box_hits_excl(x0, x1, z0, z1, excl_boxes):
    for bid, ex0, ex1, ez0, ez1 in excl_boxes:
        if x0 <= ex1 and x1 >= ex0 and z0 <= ez1 and z1 >= ez0:
            return bid
    return None


def tiles_for_bbox(x0, x1, z0, z1, margin=45.0):
    ix0 = int(math.floor((x0 - margin) / 500.0)) + 400
    ix1 = int(math.floor((x1 + margin) / 500.0)) + 400
    iz0 = int(math.floor((z0 - margin) / 500.0)) + 400
    iz1 = int(math.floor((z1 + margin) / 500.0)) + 400
    return [(ix, iz) for ix in range(ix0, ix1 + 1) for iz in range(iz0, iz1 + 1)]


def normalize_ascii_street(s):
    rep = {
        "\u00e4": "ae", "\u00f6": "oe", "\u00fc": "ue", "\u00df": "ss",
        "\u00c4": "Ae", "\u00d6": "Oe", "\u00dc": "Ue",
    }
    out = []
    for ch in str(s):
        if ch in rep:
            out.append(rep[ch])
        elif ord(ch) < 128:
            out.append(ch)
    return "".join(out)


def load_kassel_addresses():
    with gzip.open(os.path.join(MAP_CACHE, "addresses.json.gz"), "rt", encoding="utf-8") as f:
        ad = json.load(f)
    out = []
    for st in ad["streets"]:
        sn = normalize_ascii_street(st["n"])
        h = st.get("h", [])
        for i in range(0, len(h) - 2, 3):
            px, pz = float(h[i + 1]), float(h[i + 2])
            if ZONE_F_XMIN - 100 <= px <= ZONE_F_XMAX + 100 and ZONE_F_ZMIN - 100 <= pz <= ZONE_F_ZMAX + 100:
                out.append((sn, normalize_ascii_street(h[i]), px, pz))
    return out


def load_rails_in_bbox(x0, x1, z0, z1):
    with gzip.open(os.path.join(MAP_CACHE, "rails.json.gz"), "rt", encoding="utf-8") as f:
        raw = json.load(f)["rails"]
    segs = []
    for r in raw:
        p = r.get("p", [])
        if len(p) < 6:
            continue
        pts = [(float(p[j]), float(p[j + 2])) for j in range(0, len(p), 3)]
        for k in range(len(pts) - 1):
            ax, az = pts[k]
            bx, bz = pts[k + 1]
            if max(ax, bx) >= x0 - 25 and min(ax, bx) <= x1 + 25 and max(az, bz) >= z0 - 25 and min(az, bz) <= z1 + 25:
                segs.append((ax, az, bx, bz))
    return segs


def poly_area_xz(poly):
    n = len(poly)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * abs(s)


def point_in_poly_xz(px, pz, poly):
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


def ensure_ccw_blender(poly_xz):
    """Ensure positive signed area in Blender (bx=wx, by=-wz) so outward normal is u x Z."""
    n = len(poly_xz)
    a2 = 0.0
    for i in range(n):
        x0, y0 = poly_xz[i][0], -poly_xz[i][1]
        x1, y1 = poly_xz[(i + 1) % n][0], -poly_xz[(i + 1) % n][1]
        a2 += x0 * y1 - x1 * y0
    if a2 < 0.0:
        return list(reversed(poly_xz))
    return list(poly_xz)


def simplify_poly_xz(poly, min_edge=0.45, colinear_cos=0.992):
    pts = list(poly)
    if len(pts) < 3:
        return pts
    cleaned = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - cleaned[-1][0], p[1] - cleaned[-1][1]) >= min_edge:
            cleaned.append(p)
    if len(cleaned) >= 3 and math.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1]) < min_edge:
        cleaned.pop()
    if len(cleaned) < 3:
        return pts
    out = []
    n = len(cleaned)
    for i in range(n):
        p0 = cleaned[(i - 1) % n]
        p1 = cleaned[i]
        p2 = cleaned[(i + 1) % n]
        v1x, v1z = p1[0] - p0[0], p1[1] - p0[1]
        v2x, v2z = p2[0] - p1[0], p2[1] - p1[1]
        l1 = math.hypot(v1x, v1z)
        l2 = math.hypot(v2x, v2z)
        if l1 < 1e-4 or l2 < 1e-4:
            continue
        if (v1x * v2x + v1z * v2z) / (l1 * l2) > colinear_cos:
            continue
        out.append(p1)
    return out if len(out) >= 3 else cleaned


def convex_hull_2d(pts):
    pts = sorted(set((float(p[0]), float(p[1])) for p in pts))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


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


def _segs_intersect(a, b, c, d):
    def ccw(p1, p2, p3):
        return (p3[1] - p1[1]) * (p2[0] - p1[0]) > (p2[1] - p1[1]) * (p3[0] - p1[0])
    return ccw(a, c, d) != ccw(b, c, d) and ccw(a, b, c) != ccw(a, b, d)


def is_simple_polygon(poly):
    n = len(poly)
    if n < 3:
        return False
    for i in range(n):
        for j in range(i + 1, n):
            if math.hypot(poly[i][0] - poly[j][0], poly[i][1] - poly[j][1]) < 0.25:
                return False
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            c, d = poly[j], poly[(j + 1) % n]
            if _segs_intersect(a, b, c, d):
                return False
    return True


def trace_roof_outer_polygon(tri_pts_2d):
    def qk(p):
        return (int(round(p[0] * 12.5)), int(round(p[1] * 12.5)))

    undir_cnt = defaultdict(int)
    dir_edges = []
    key_to_xy = {}
    tri_area_sum = 0.0

    for t in tri_pts_2d:
        a, b, c = t[0], t[1], t[2]
        cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(cross) < 1e-4:
            continue
        tri_area_sum += 0.5 * abs(cross)
        if cross < 0:
            b, c = c, b
        pts = [a, b, c]
        ks = [qk(p) for p in pts]
        for k, p in zip(ks, pts):
            if k not in key_to_xy:
                key_to_xy[k] = p
        for i in range(3):
            u, v = ks[i], ks[(i + 1) % 3]
            if u == v:
                continue
            ek = (u, v) if u < v else (v, u)
            undir_cnt[ek] += 1
            dir_edges.append((u, v))

    adj = defaultdict(list)
    for u, v in dir_edges:
        ek = (u, v) if u < v else (v, u)
        if undir_cnt[ek] == 1:
            adj[u].append(v)

    if not adj:
        all_p = [p for t in tri_pts_2d for p in t]
        return ensure_ccw_blender(simplify_poly_xz(convex_hull_2d(all_p)))

    visited_edges = set()
    loops = []
    for start in list(adj.keys()):
        for nxt in adj[start]:
            if (start, nxt) in visited_edges:
                continue
            loop = [start]
            cur_u, cur_v = start, nxt
            steps = 0
            while steps < 500:
                visited_edges.add((cur_u, cur_v))
                if cur_v == start:
                    break
                loop.append(cur_v)
                cands = [w for w in adj.get(cur_v, []) if (cur_v, w) not in visited_edges]
                if not cands:
                    break
                if len(cands) == 1:
                    best_w = cands[0]
                else:
                    pu = key_to_xy[cur_u]
                    pv = key_to_xy[cur_v]
                    ang_in = math.atan2(pv[1] - pu[1], pv[0] - pu[0])
                    best_w = min(
                        cands,
                        key=lambda w: (math.atan2(key_to_xy[w][1] - pv[1], key_to_xy[w][0] - pv[0]) - ang_in) % (2 * math.pi),
                    )
                cur_u, cur_v = cur_v, best_w
                steps += 1
            if len(loop) >= 3:
                poly = [key_to_xy[k] for k in loop]
                loops.append((poly_area_xz(poly), poly))

    if not loops:
        all_p = [p for t in tri_pts_2d for p in t]
        return ensure_ccw_blender(simplify_poly_xz(convex_hull_2d(all_p)))

    loops.sort(key=lambda x: -x[0])
    best_poly = simplify_poly_xz(loops[0][1], min_edge=0.55, colinear_cos=0.988)
    if (
        len(best_poly) < 3
        or len(best_poly) > 12
        or poly_area_xz(best_poly) < max(10.0, tri_area_sum * 0.72)
        or not is_simple_polygon(best_poly)
    ):
        all_p = [p for t in tri_pts_2d for p in t]
        best_poly = simplify_poly_xz(convex_hull_2d(all_p), min_edge=0.55, colinear_cos=0.988)
    return ensure_ccw_blender(best_poly)


def extract_individual_fsb_buildings(tile_ids, x0, x1, z0, z1, fsb_sampler):
    """
    Extracts individual HVBG LoD2 buildings from FSB tiles with exact absolute
    world elevations (eave_y, ridge_y, per-vertex terrain heights) for steep
    hillside Sockel construction + 2D overlap/tile-seam deduplication!
    """
    raw_bldgs = []

    for ix, iz in tile_ids:
        path = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(path):
            continue
        hdr, payload = fsu._read_fsb(path)
        secs = hdr["sections"]
        if "bldg_pos" not in secs or "bldg_idx" not in secs:
            continue
        tcx, tcz, yBase = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        ts = float(hdr.get("size", 500.0))
        if tcx + ts * 0.5 < x0 - 20 or tcx - ts * 0.5 > x1 + 20 or tcz + ts * 0.5 < z0 - 20 or tcz - ts * 0.5 > z1 + 20:
            continue

        bpos_i = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
        bpos = np.column_stack([
            tcx + bpos_i[:, 0] * 0.02,
            yBase + bpos_i[:, 1] * 0.01,
            tcz + bpos_i[:, 2] * 0.02,
        ])
        tris = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
        ba8 = fsu._decode_section(payload, secs["bldg_a8"]).reshape(-1, 4) if "bldg_a8" in secs else None

        p0 = bpos[tris[:, 0]]
        p1 = bpos[tris[:, 1]]
        p2 = bpos[tris[:, 2]]
        nrm = np.cross(p1 - p0, p2 - p0)
        ln = np.linalg.norm(nrm, axis=1)
        valid = ln > 1e-5
        ny = np.zeros(len(tris), dtype=np.float64)
        ny[valid] = nrm[valid, 1] / ln[valid]
        tcx_tri = (p0[:, 0] + p1[:, 0] + p2[:, 0]) / 3.0
        tcz_tri = (p0[:, 2] + p1[:, 2] + p2[:, 2]) / 3.0

        in_win = valid & (tcx_tri >= x0 - 25) & (tcx_tri <= x1 + 25) & (tcz_tri >= z0 - 25) & (tcz_tri <= z1 + 25)
        roof_mask = in_win & (np.abs(ny) >= 0.25)
        r_idxs = np.where(roof_mask)[0]
        if len(r_idxs) == 0:
            continue

        def qpt(x, z):
            return (int(round(x * 12.5)), int(round(z * 12.5)))

        edge_to_tris = defaultdict(list)
        for k, ti in enumerate(r_idxs):
            a, b, c = tris[ti]
            qs = [qpt(bpos[a, 0], bpos[a, 2]), qpt(bpos[b, 0], bpos[b, 2]), qpt(bpos[c, 0], bpos[c, 2])]
            for i in range(3):
                u, v = qs[i], qs[(i + 1) % 3]
                if u == v:
                    continue
                ek = (u, v) if u < v else (v, u)
                edge_to_tris[ek].append(k)

        adj = defaultdict(list)
        for tl in edge_to_tris.values():
            if len(tl) < 2:
                continue
            for i in range(len(tl)):
                for j in range(i + 1, len(tl)):
                    ti1, ti2 = r_idxs[tl[i]], r_idxs[tl[j]]
                    y1 = float(bpos[tris[ti1], 1].min())
                    y2 = float(bpos[tris[ti2], 1].min())
                    if abs(y1 - y2) > 2.4:
                        continue
                    if ba8 is not None:
                        a1, a2 = ba8[tris[ti1, 0]], ba8[tris[ti2, 0]]
                        if int(a1[0]) != int(a2[0]):
                            continue
                        if int(np.abs(a1[1:4].astype(int) - a2[1:4].astype(int)).max()) > 24:
                            continue
                    adj[tl[i]].append(tl[j])
                    adj[tl[j]].append(tl[i])

        vis = [False] * len(r_idxs)
        for k in range(len(r_idxs)):
            if vis[k]:
                continue
            q = deque([k])
            vis[k] = True
            comp = []
            while q:
                u = q.popleft()
                comp.append(u)
                for nb in adj[u]:
                    if not vis[nb]:
                        vis[nb] = True
                        q.append(nb)

            tids = r_idxs[comp]
            tri_2d = [
                [(float(bpos[a, 0]), float(bpos[a, 2])),
                 (float(bpos[b, 0]), float(bpos[b, 2])),
                 (float(bpos[c, 0]), float(bpos[c, 2]))]
                for a, b, c in tris[tids]
            ]
            poly = trace_roof_outer_polygon(tri_2d)
            area = poly_area_xz(poly)
            if area < 16.0:
                continue
            xs = [p[0] for p in poly]
            zs = [p[1] for p in poly]
            # Strict bbox + Zone F world boundary containment for every vertex!
            if min(xs) < max(x0 - 4.0, ZONE_F_XMIN + 5.0) or max(xs) > min(x1 + 4.0, ZONE_F_XMAX - 5.0):
                continue
            if min(zs) < max(z0 - 4.0, ZONE_F_ZMIN + 5.0) or max(zs) > min(z1 + 4.0, ZONE_F_ZMAX - 5.0):
                continue
            cx = sum(xs) / len(xs)
            cz = sum(zs) / len(zs)
            if not (x0 <= cx <= x1 and z0 <= cz <= z1):
                continue

            vids = np.unique(tris[tids].ravel())
            ys = bpos[vids, 1]
            eave_y = float(np.percentile(ys, 15))
            ridge_y = float(ys.max())
            poly_gnd_y = [float(fsb_sampler.hgt_at(p[0], p[1])) for p in poly]
            gnd_min = min(poly_gnd_y)
            gnd_max = max(poly_gnd_y)
            gnd_ctr = float(fsb_sampler.hgt_at(cx, cz))
            eave_h = eave_y - gnd_ctr
            ridge_h = ridge_y - gnd_ctr
            if ridge_y - gnd_min < 2.2:
                continue

            r_style = int(ba8[tris[tids[0], 0], 0]) if ba8 is not None else 8
            obb = compute_obb_xz(poly)
            if obb is None or obb["wid"] < 2.2 or obb["len"] < 3.0:
                continue

            raw_bldgs.append({
                "poly": [[round(p[0], 2), round(p[1], 2)] for p in poly],
                "poly_gnd_y": [round(y, 3) for y in poly_gnd_y],
                "cx": round(cx, 2),
                "cz": round(cz, 2),
                "area": round(area, 1),
                "bbox": [round(min(xs), 2), round(max(xs), 2), round(min(zs), 2), round(max(zs), 2)],
                "gnd_min": round(gnd_min, 3),
                "gnd_max": round(gnd_max, 3),
                "gnd_ctr": round(gnd_ctr, 3),
                "slope": round(gnd_max - gnd_min, 2),
                "eave_y": round(eave_y, 3),
                "ridge_y": round(ridge_y, 3),
                "eave_h": round(max(2.3, eave_h), 2),
                "ridge_h": round(max(2.5, ridge_h), 2),
                "r_style": r_style,
                "obb": {k: round(float(v), 4) for k, v in obb.items()},
            })

    # Strong 2D overlap + tile-seam deduplication (keeps largest/cleanest footprint, prevents z-fighting!)
    raw_bldgs.sort(key=lambda b: -b["area"])
    kept = []
    for b in raw_bldgs:
        subsumed = False
        bx0, bx1, bz0, bz1 = b["bbox"]
        for k in kept:
            kx0, kx1, kz0, kz1 = k["bbox"]
            if bx1 < kx0 - 0.5 or bx0 > kx1 + 0.5 or bz1 < kz0 - 0.5 or bz0 > kz1 + 0.5:
                continue
            inside_cnt = sum(1 for p in b["poly"] if point_in_poly_xz(p[0], p[1], k["poly"]))
            ctr_in = point_in_poly_xz(b["cx"], b["cz"], k["poly"])
            if ctr_in or inside_cnt >= max(2, int(len(b["poly"]) * 0.45)):
                k["ridge_y"] = max(k["ridge_y"], b["ridge_y"])
                k["ridge_h"] = round(k["ridge_y"] - k["gnd_ctr"], 2)
                subsumed = True
                break
            if math.hypot(b["cx"] - k["cx"], b["cz"] - k["cz"]) < 2.2:
                subsumed = True
                break
        if not subsumed:
            kept.append(b)
    return kept


def rasterize_tri_on_grid(grid, x0, z0, step, nx, nz, tri_xz, val=True):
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


def rasterize_poly_on_grid(grid, x0, z0, step, nx, nz, poly, val=True):
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    ix0 = max(0, int(math.floor((min(xs) - x0) / step)))
    ix1 = min(nx - 1, int(math.ceil((max(xs) - x0) / step)))
    iz0 = max(0, int(math.floor((min(zs) - z0) / step)))
    iz1 = min(nz - 1, int(math.ceil((max(zs) - z0) / step)))
    for iz in range(iz0, iz1 + 1):
        pz = z0 + (iz + 0.5) * step
        for ix in range(ix0, ix1 + 1):
            px = x0 + (ix + 0.5) * step
            if point_in_poly_xz(px, pz, poly):
                grid[iz, ix] = val


def rasterize_segment_buf(grid, x0, z0, step, nx, nz, ax, az, bx, bz, rad, val=True):
    ix0 = max(0, int(math.floor((min(ax, bx) - rad - x0) / step)))
    ix1 = min(nx - 1, int(math.ceil((max(ax, bx) + rad - x0) / step)))
    iz0 = max(0, int(math.floor((min(az, bz) - rad - z0) / step)))
    iz1 = min(nz - 1, int(math.ceil((max(az, bz) + rad - z0) / step)))
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    r2 = rad * rad
    for iz in range(iz0, iz1 + 1):
        pz = z0 + (iz + 0.5) * step
        for ix in range(ix0, ix1 + 1):
            px = x0 + (ix + 0.5) * step
            if l2 < 1e-6:
                d2 = (px - ax) ** 2 + (pz - az) ** 2
            else:
                t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
                qx, qz = ax + t * dx, az + t * dz
                d2 = (px - qx) ** 2 + (pz - qz) ** 2
            if d2 <= r2:
                grid[iz, ix] = val


def dilate_bool(mask, r=1):
    out = mask.copy()
    nz, nx = mask.shape
    for dz in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx == 0 and dz == 0:
                continue
            if dx * dx + dz * dz > r * r + 1:
                continue
            ys0 = max(0, -dz)
            ys1 = min(nz, nz - dz)
            xs0 = max(0, -dx)
            xs1 = min(nx, nx - dx)
            out[ys0 + dz : ys1 + dz, xs0 + dx : xs1 + dx] |= mask[ys0:ys1, xs0:xs1]
    return out


def rect_is_clear(cx, cz, ux, uz, vx, vz, half_u, half_v, blocked_grid, x0, z0, step, nx, nz, sample_step=0.75):
    nu = max(3, int(math.ceil(2.0 * half_u / sample_step)) + 1)
    nv = max(3, int(math.ceil(2.0 * half_v / sample_step)) + 1)
    for iu in range(nu):
        su = -half_u + (2.0 * half_u) * iu / (nu - 1)
        for iv in range(nv):
            sv = -half_v + (2.0 * half_v) * iv / (nv - 1)
            px = cx + ux * su + vx * sv
            pz = cz + uz * su + vz * sv
            if not (ZONE_F_XMIN + 2.0 <= px <= ZONE_F_XMAX - 2.0 and ZONE_F_ZMIN + 2.0 <= pz <= ZONE_F_ZMAX - 2.0):
                return False
            ix = int(math.floor((px - x0) / step))
            iz = int(math.floor((pz - z0) / step))
            if ix < 0 or ix >= nx or iz < 0 or iz >= nz:
                return False
            if blocked_grid[iz, ix]:
                return False
    return True


def seg_is_clear(ax, az, bx, bz, blocked_grid, x0, z0, step, nx, nz, sample_step=0.6):
    L = math.hypot(bx - ax, bz - az)
    n = max(3, int(math.ceil(L / sample_step)) + 1)
    for i in range(n):
        t = i / (n - 1)
        px = ax + (bx - ax) * t
        pz = az + (bz - az) * t
        if not (ZONE_F_XMIN + 2.0 <= px <= ZONE_F_XMAX - 2.0 and ZONE_F_ZMIN + 2.0 <= pz <= ZONE_F_ZMAX - 2.0):
            return False
        ix = int(math.floor((px - x0) / step))
        iz = int(math.floor((pz - z0) / step))
        if ix < 0 or ix >= nx or iz < 0 or iz >= nz:
            return False
        if blocked_grid[iz, ix]:
            return False
    return True


def poly_hits_grid(poly, grid, x0, z0, step, nx, nz):
    """Dense interior + perimeter raster check for 100% programmatic road_hits verification."""
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    ix0 = max(0, int(math.floor((min(xs) - x0) / step)))
    ix1 = min(nx - 1, int(math.ceil((max(xs) - x0) / step)))
    iz0 = max(0, int(math.floor((min(zs) - z0) / step)))
    iz1 = min(nz - 1, int(math.ceil((max(zs) - z0) / step)))
    hits = 0
    for iz in range(iz0, iz1 + 1):
        pz = z0 + (iz + 0.5) * step
        for ix in range(ix0, ix1 + 1):
            px = x0 + (ix + 0.5) * step
            if grid[iz, ix] and point_in_poly_xz(px, pz, poly):
                hits += 1
    for px, pz in poly:
        ix = int(math.floor((px - x0) / step))
        iz = int(math.floor((pz - z0) / step))
        if 0 <= ix < nx and 0 <= iz < nz and grid[iz, ix]:
            hits += 1
    return hits


def rect_corners_xz(cx, cz, ux, uz, vx, vz, half_u, half_v):
    pts = [
        (cx - ux * half_u - vx * half_v, cz - uz * half_u - vz * half_v),
        (cx + ux * half_u - vx * half_v, cz + uz * half_u - vz * half_v),
        (cx + ux * half_u + vx * half_v, cz + uz * half_u + vz * half_v),
        (cx - ux * half_u + vx * half_v, cz - uz * half_u + vz * half_v),
    ]
    return [[round(p[0], 2), round(p[1], 2)] for p in ensure_ccw_blender(pts)]


def mark_rect_on_grid(grid, cx, cz, ux, uz, vx, vz, half_u, half_v, x0, z0, step, nx, nz, val=True):
    poly = rect_corners_xz(cx, cz, ux, uz, vx, vz, half_u, half_v)
    rasterize_poly_on_grid(grid, x0, z0, step, nx, nz, poly, val=val)


def build_surgical_masks(buildings, excl_boxes, pad=1.2, max_span=62.0):
    """Build tight surgical building-only AABB masks (strictly inside Zone F, 0 overlap!)."""
    raw = []
    for b in buildings:
        bx0, bx1, bz0, bz1 = b["bbox"]
        raw.append([
            max(ZONE_F_XMIN + 1.0, bx0 - pad),
            min(ZONE_F_XMAX - 1.0, bx1 + pad),
            max(ZONE_F_ZMIN + 1.0, bz0 - pad),
            min(ZONE_F_ZMAX - 1.0, bz1 + pad),
        ])

    merged = []
    for r in raw:
        placed = False
        for m in merged:
            nx0, nx1 = min(m[0], r[0]), max(m[1], r[1])
            nz0, nz1 = min(m[2], r[2]), max(m[3], r[3])
            if (nx1 - nx0) <= max_span and (nz1 - nz0) <= max_span:
                if r[0] <= m[1] + 5.0 and r[1] >= m[0] - 5.0 and r[2] <= m[3] + 5.0 and r[3] >= m[2] - 5.0:
                    if box_hits_excl(nx0, nx1, nz0, nz1, excl_boxes) is None:
                        m[0], m[1], m[2], m[3] = nx0, nx1, nz0, nz1
                        placed = True
                        break
        if not placed:
            merged.append(list(r))

    return [
        {"minX": round(m[0], 1), "maxX": round(m[1], 1), "minZ": round(m[2], 1), "maxZ": round(m[3], 1)}
        for m in merged
    ]


def process_sector(sec, excl_boxes, all_addrs):
    sid = sec["id"]
    x0, x1, z0, z1 = sec["bbox"]
    ax, az = sec["anchor"]
    profile = sec["style_profile"]
    print(f"\n=== Extracting {sid} [{x0:.0f}..{x1:.0f}, {z0:.0f}..{z1:.0f}] ({profile}) ===", flush=True)

    assert ZONE_F_XMIN <= x0 < x1 <= ZONE_F_XMAX, f"{sid} X out of Zone F bounds!"
    assert ZONE_F_ZMIN <= z0 < z1 <= ZONE_F_ZMAX, f"{sid} Z out of Zone F bounds!"

    tids = tiles_for_bbox(x0, x1, z0, z1, margin=50.0)
    roi = (x0 - 35.0, x1 + 35.0, z0 - 35.0, z1 + 35.0)
    fsb = fsu.FSBSurfaceSampler(tids, ax, az, roi=roi, cell_size=4.0)
    anc_y = fsb.anc_y

    all_bldgs = extract_individual_fsb_buildings(tids, x0, x1, z0, z1, fsb)
    free_bldgs = [b for b in all_bldgs if box_hits_excl(b["bbox"][0], b["bbox"][1], b["bbox"][2], b["bbox"][3], excl_boxes) is None]

    roads, _ = nz_ext.extract_roads_in_bbox(x0 - 35, x1 + 35, z0 - 35, z1 + 35)
    rail_segs = load_rails_in_bbox(x0 - 25, x1 + 25, z0 - 25, z1 + 25)

    # Build 1.0 m strict exclusion grids!
    step = 1.0
    gx0, gz0 = math.floor(x0 - 12.0), math.floor(z0 - 12.0)
    nx = int(math.ceil((x1 + 12.0 - gx0) / step))
    nz = int(math.ceil((z1 + 12.0 - gz0) / step))

    road_raw = np.zeros((nz, nx), dtype=bool)
    sidewalk_raw = np.zeros((nz, nx), dtype=bool)
    rail_raw = np.zeros((nz, nx), dtype=bool)
    all_bldg_raw = np.zeros((nz, nx), dtype=bool)

    road_pts = []
    for k, tri in enumerate(fsb.tris):
        mat = fsb.tri_mats[k]
        tri_xz = tri[:, [0, 2]]
        if mat == 0:
            rasterize_tri_on_grid(road_raw, gx0, gz0, step, nx, nz, tri_xz, True)
            if k % 3 == 0:
                road_pts.append((float(tri[:, 0].mean()), float(tri[:, 2].mean())))
        else:
            rasterize_tri_on_grid(sidewalk_raw, gx0, gz0, step, nx, nz, tri_xz, True)

    for r in roads:
        pts = r["pts"]
        hw = max(3.5, float(r.get("w", 7.0)) * 0.5) + 1.5
        for k in range(len(pts) - 1):
            rasterize_segment_buf(road_raw, gx0, gz0, step, nx, nz, pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1], hw, True)
            if k % 2 == 0:
                road_pts.append((float(pts[k][0]), float(pts[k][1])))

    for rx0, rz0, rx1, rz1 in rail_segs:
        rasterize_segment_buf(rail_raw, gx0, gz0, step, nx, nz, rx0, rz0, rx1, rz1, 3.5, True)

    for b in all_bldgs:
        rasterize_poly_on_grid(all_bldg_raw, gx0, gz0, step, nx, nz, b["poly"], True)

    excl_grid = np.zeros((nz, nx), dtype=bool)
    for _, ex0, ex1, ez0, ez1 in excl_boxes:
        if ex1 < gx0 or ex0 > gx0 + nx * step or ez1 < gz0 or ez0 > gz0 + nz * step:
            continue
        ix0 = max(0, int(math.floor((ex0 - gx0) / step)))
        ix1 = min(nx - 1, int(math.ceil((ex1 - gx0) / step)))
        iz0 = max(0, int(math.floor((ez0 - gz0) / step)))
        iz1 = min(nz - 1, int(math.ceil((ez1 - gz0) / step)))
        excl_grid[iz0 : iz1 + 1, ix0 : ix1 + 1] = True

    road_pts_arr = np.asarray(road_pts, dtype=np.float64) if road_pts else np.zeros((1, 2))
    rail_pts = []
    for rx0, rz0, rx1, rz1 in rail_segs:
        rail_pts.append((0.5 * (rx0 + rx1), 0.5 * (rz0 + rz1)))
    rail_pts_arr = np.asarray(rail_pts, dtype=np.float64) if rail_pts else None

    def dist_to_road(px, pz):
        d2 = (road_pts_arr[:, 0] - px) ** 2 + (road_pts_arr[:, 1] - pz) ** 2
        i = int(np.argmin(d2))
        return math.sqrt(float(d2[i])), float(road_pts_arr[i, 0]), float(road_pts_arr[i, 1])

    def dist_to_rail(px, pz):
        if rail_pts_arr is None:
            return 999.0
        d2 = (rail_pts_arr[:, 0] - px) ** 2 + (rail_pts_arr[:, 1] - pz) ** 2
        return math.sqrt(float(d2.min()))

    sec_addrs = [a for a in all_addrs if x0 - 30 <= a[2] <= x1 + 30 and z0 - 30 <= a[3] <= z1 + 30]

    # Filter out any anomalous FSB building whose centroid sits directly on a live road or tram rail!
    clean_free = []
    for b in free_bldgs:
        ix = int(math.floor((b["cx"] - gx0) / step))
        iz = int(math.floor((b["cz"] - gz0) / step))
        if 0 <= ix < nx and 0 <= iz < nz and (road_raw[iz, ix] or rail_raw[iz, ix]):
            continue
        dr, rnx, rnz = dist_to_road(b["cx"], b["cz"])
        b["d_road"] = round(dr, 2)
        b["d_rail"] = round(dist_to_rail(b["cx"], b["cz"]), 2)
        b["near_road_pt"] = [round(rnx, 2), round(rnz, 2)]
        best_a, best_d = None, 25.0
        for sn, hn, adx, adz in sec_addrs:
            d = math.hypot(adx - b["cx"], adz - b["cz"])
            if d < best_d:
                best_d = d
                best_a = (sn, hn)
        b["street"] = best_a[0] if best_a else ""
        b["house_no"] = best_a[1] if best_a else ""
        b["on_priority"] = any(ps.lower() in b["street"].lower() for ps in sec["priority_streets"])
        clean_free.append(b)

    # District-aware building selection for maximum street continuity & architectural authenticity!
    max_b = sec["max_buildings"]
    if len(clean_free) > max_b:
        def b_score(b):
            sc = 0.0
            if b["on_priority"]:
                sc += 260.0
            if b["d_road"] <= 22.0:
                sc += 115.0
            elif b["d_road"] <= 48.0:
                sc += 65.0
            if profile == "wilhelmshoehe_kurviertel" and b["d_rail"] <= 45.0:
                sc += 180.0  # hug Tram Line 3 corridor!
            if profile == "druseltal_clinic_corridor" and b["area"] >= 320.0:
                sc += 280.0  # guarantee Druseltal clinic & tall blocks!
            if profile == "marbachshoehe_modern" and b["area"] >= 150.0 and b["eave_h"] >= 7.0:
                sc += 150.0
            if profile == "suesterfeld_postwar":
                if b["ridge_h"] <= 4.35 and b["obb"]["len"] >= 10.0 and b["obb"]["wid"] <= 8.5:
                    sc += 240.0  # preserve ALL real long Reihengaragen!
                elif b["eave_h"] >= 7.0 and b["area"] >= 140.0:
                    sc += 190.0  # preserve postwar Zeilenbau residential blocks!
            if profile == "brasselsberg_villas":
                if b["slope"] >= 1.5:
                    sc += 55.0   # showcase dramatic hillside villas!
                if b["ridge_h"] <= 4.35 and b["area"] <= 140.0 and b["d_road"] <= 28.0:
                    sc += 45.0   # roadside hillside garages!
            dist_a = math.hypot(b["cx"] - ax, b["cz"] - az)
            sc -= dist_a * 0.44
            if b["area"] >= 95.0:
                sc += 35.0
            return sc

        clean_free.sort(key=b_score, reverse=True)
        selected = clean_free[:max_b]
    else:
        selected = clean_free

    # Strict 0-road / 0-sidewalk / 0-tram exclusion masks!
    road_buf = dilate_bool(road_raw, r=2)
    sw_buf = dilate_bool(sidewalk_raw, r=1)
    bldg_buf = dilate_bool(all_bldg_raw, r=1)
    court_blocked = road_buf | sw_buf | rail_raw | bldg_buf | excl_grid
    walk_blocked = road_buf | sw_buf | rail_raw | all_bldg_raw | excl_grid
    # Strict verification grid (raw live road + raw sidewalk + raw rail!)
    strict_live_grid = road_raw | rail_raw

    # Classify buildings & every facade edge!
    for idx_b, b in enumerate(selected):
        poly = b["poly"]
        eh = b["eave_h"]
        rh = b["ridge_h"]
        area = b["area"]
        obb = b["obb"]
        L, W = obb["len"], obb["wid"]
        rect_ratio = area / max(1.0, obb["area"])
        hseed = (int(abs(b["cx"] * 11.3)) * 313 + int(abs(b["cz"] * 17.7)) * 977 + idx_b * 37) & 0xFFFF

        is_garage = (
            (rh <= 4.35 and W <= 8.6 and area <= 360.0)
            or (eh <= 3.55 and W <= 7.8 and area <= 260.0)
        )

        # Ensure safe uphill clearance on steep slopes using absolute world elevation!
        gnd_min = b["gnd_min"]
        gnd_max = b["gnd_max"]
        gnd_ctr = b["gnd_ctr"]
        min_uphill_eave = (gnd_max + 2.55) if is_garage else (gnd_max + 3.25)
        eave_y = max(b["eave_y"], min_uphill_eave)
        ridge_y = max(b["ridge_y"], eave_y + 0.20)
        eff_eh = eave_y - gnd_ctr
        eff_rh = ridge_y - gnd_ctr

        if is_garage:
            kind = "courtyard_garage"
            eave_y = min(gnd_max + 3.10, max(gnd_max + 2.55, eave_y))
            ridge_y = eave_y + 0.20
            roof_type = "flat_garage"
        elif profile == "brasselsberg_villas":
            if eff_eh >= 8.2 and area >= 150.0:
                kind = "kurviertel_villa"
                eave_y = min(gnd_ctr + 13.5, max(eave_y, gnd_max + 5.8))
                roof_type = "hip" if (hseed % 3 != 0) else "mansard"
                ridge_y = max(eave_y + 2.8, min(eave_y + 4.8, ridge_y))
            else:
                kind = "hillside_villa"
                eave_y = min(gnd_ctr + 9.2, max(eave_y, gnd_max + 3.8))
                if rect_ratio >= 0.78 and len(poly) <= 5 and (hseed % 2 == 0):
                    roof_type = "gable"
                else:
                    roof_type = "hip"
                ridge_y = max(eave_y + 2.2, min(eave_y + 4.0, ridge_y))
        elif profile == "wilhelmshoehe_kurviertel":
            if eff_eh >= 8.8 and area >= 110.0:
                kind = "kurviertel_villa"
                eave_y = min(gnd_ctr + 16.5, max(eave_y, gnd_max + 6.5))
                roof_type = "mansard" if (hseed % 2 == 0) else "hip"
                ridge_y = max(eave_y + 3.0, min(eave_y + 5.0, ridge_y))
            else:
                kind = "hillside_villa"
                eave_y = min(gnd_ctr + 10.5, max(eave_y, gnd_max + 4.0))
                roof_type = "hip" if (hseed % 3 != 0) else "gable"
                ridge_y = max(eave_y + 2.3, min(eave_y + 4.1, ridge_y))
        elif profile == "druseltal_clinic_corridor":
            if area >= 320.0 or eff_eh >= 12.0:
                kind = "clinic_block"
                eave_y = min(gnd_ctr + 24.0, max(eave_y, gnd_max + 6.5))
                if (ridge_y - eave_y) >= 1.5 and area < 1500.0 and eff_eh < 18.0:
                    roof_type = "hip"
                    ridge_y = max(eave_y + 2.4, min(eave_y + 4.5, ridge_y))
                else:
                    roof_type = "flat"
                    ridge_y = eave_y + 0.50
            elif eff_eh >= 7.2:
                kind = "postwar_block"
                eave_y = min(gnd_ctr + 14.5, max(eave_y, gnd_max + 5.5))
                roof_type = "hip" if (hseed % 2 == 0) else "gable"
                ridge_y = max(eave_y + 2.2, min(eave_y + 3.8, ridge_y))
            else:
                kind = "hillside_villa"
                eave_y = min(gnd_ctr + 9.5, max(eave_y, gnd_max + 3.8))
                roof_type = "hip" if (hseed % 2 == 0) else "gable"
                ridge_y = max(eave_y + 2.0, min(eave_y + 3.6, ridge_y))
        elif profile == "marbachshoehe_modern":
            if eff_eh >= 6.8 or area >= 140.0:
                kind = "marbach_modern"
                eave_y = min(gnd_ctr + 15.0, max(eave_y, gnd_max + 5.8))
                if (ridge_y - eave_y) >= 1.8 and (hseed % 4 == 0):
                    roof_type = "hip"
                    ridge_y = max(eave_y + 1.8, min(eave_y + 3.2, ridge_y))
                else:
                    roof_type = "flat"
                    ridge_y = eave_y + 0.45
            else:
                kind = "marbach_townhouse"
                eave_y = min(gnd_ctr + 9.5, max(eave_y, gnd_max + 4.2))
                roof_type = "flat" if (hseed % 3 != 0) else "gable"
                ridge_y = (eave_y + 0.40) if roof_type == "flat" else max(eave_y + 1.8, min(eave_y + 3.0, ridge_y))
        else:  # suesterfeld_postwar
            if eff_eh >= 6.8 and area >= 100.0:
                kind = "postwar_block"
                eave_y = min(gnd_ctr + 15.5, max(eave_y, gnd_max + 5.8))
                if (ridge_y - eave_y) >= 1.0 or b["r_style"] == 8:
                    roof_type = "gable" if (rect_ratio >= 0.78 and len(poly) <= 5) else "hip"
                    ridge_y = max(eave_y + 2.1, min(eave_y + 3.8, ridge_y))
                else:
                    roof_type = "flat"
                    ridge_y = eave_y + 0.40
            else:
                kind = "hillside_villa"
                eave_y = min(gnd_ctr + 9.0, max(eave_y, gnd_max + 3.8))
                roof_type = "gable" if (hseed % 2 == 0) else "hip"
                ridge_y = max(eave_y + 1.9, min(eave_y + 3.5, ridge_y))

        # Subtle authentic ground-floor clinic / cafe / neighborhood retail frontage
        has_retail = (
            (kind == "clinic_block" and b["d_road"] <= 34.0)
            or (kind == "kurviertel_villa" and b["on_priority"] and b["d_road"] <= 20.0 and (hseed % 5) < 2)
            or (kind == "marbach_modern" and b["on_priority"] and b["d_road"] <= 18.0 and (hseed % 6) == 0)
        )

        # Authentic Kassel West Hillside material palette
        if kind == "courtyard_garage":
            wall_mat = ["stucco_warm_grey", "stucco_cream", "brick_red", "concrete_plinth"][hseed % 4]
            plinth_mat = "concrete_plinth"
            roof_mat = "concrete_plinth"
        elif kind == "hillside_villa":
            wall_mat = ["stucco_cream", "stucco_white", "stucco_ochre", "stucco_sand", "stucco_sage"][hseed % 5]
            plinth_mat = "hillside_stone" if (b["slope"] >= 1.2 or hseed % 2 == 0) else "sandstone_rustic"
            roof_mat = "clay_roof" if (hseed % 3 != 0) else "slate_roof"
        elif kind == "kurviertel_villa":
            wall_mat = ["sandstone_warm", "stucco_cream", "stucco_ochre", "stucco_sand", "stucco_sage", "stucco_white"][hseed % 6]
            plinth_mat = "sandstone_rustic" if (hseed % 2 == 0) else "hillside_stone"
            roof_mat = "slate_roof" if (roof_type == "mansard" or hseed % 2 == 0) else "clay_roof"
        elif kind == "clinic_block":
            wall_mat = ["stucco_white", "stucco_cream", "stucco_sand", "stucco_warm_grey"][hseed % 4]
            plinth_mat = "sandstone_rustic" if (b["slope"] >= 1.5) else "granite_plinth"
            roof_mat = "concrete_plinth" if roof_type == "flat" else "slate_roof"
        elif kind in ("marbach_modern", "marbach_townhouse"):
            wall_mat = ["stucco_white", "stucco_sand", "stucco_warm_grey", "stucco_terracotta", "stucco_cream"][hseed % 5]
            plinth_mat = "concrete_plinth" if (hseed % 3 != 0) else "granite_plinth"
            roof_mat = "anthracite_metal" if roof_type == "flat" else "slate_roof"
        else:  # postwar_block
            wall_mat = ["stucco_cream", "stucco_warm_grey", "stucco_ochre", "stucco_sage", "stucco_white"][hseed % 5]
            plinth_mat = "granite_plinth" if (hseed % 2 == 0) else "concrete_plinth"
            roof_mat = "clay_roof" if roof_type != "flat" else "concrete_plinth"

        # Classify every polygon edge (party_wall / street_front / courtyard) + per-edge terrain heights!
        edge_roles = []
        edge_gnd_minmax = []
        n_v = len(poly)
        for ei in range(n_v):
            p0 = poly[ei]
            p1 = poly[(ei + 1) % n_v]
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            elen = math.hypot(dx, dz)
            mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
            y_e0 = b["poly_gnd_y"][ei]
            y_e1 = b["poly_gnd_y"][(ei + 1) % n_v]
            y_em = float(fsb.hgt_at(mx, mz))
            edge_gnd_minmax.append([round(min(y_e0, y_e1, y_em), 3), round(max(y_e0, y_e1, y_em), 3)])
            if elen < 0.45:
                edge_roles.append("short")
                continue
            n_wx, n_wz = -dz / elen, dx / elen
            px1, pz1 = mx + n_wx * 1.3, mz + n_wz * 1.3
            ix1 = int(math.floor((px1 - gx0) / step))
            iz1 = int(math.floor((pz1 - gz0) / step))
            is_party = False
            if 0 <= ix1 < nx and 0 <= iz1 < nz and all_bldg_raw[iz1, ix1]:
                px0, pz0 = mx + n_wx * 0.65, mz + n_wz * 0.65
                if not point_in_poly_xz(px0, pz0, poly):
                    is_party = True
            if is_party:
                edge_roles.append("party_wall")
                continue

            hits_road = False
            for dist_s in (3.0, 6.0, 9.5, 13.5, 17.5, 22.0):
                qx, qz = mx + n_wx * dist_s, mz + n_wz * dist_s
                qix = int(math.floor((qx - gx0) / step))
                qiz = int(math.floor((qz - gz0) / step))
                if not (0 <= qix < nx and 0 <= qiz < nz):
                    break
                if all_bldg_raw[qiz, qix] and not point_in_poly_xz(qx, qz, poly):
                    break
                if road_raw[qiz, qix]:
                    hits_road = True
                    break
            edge_roles.append("street_front" if hits_road else "courtyard")

        # Orient garage door edge strictly toward clearest INWARD courtyard/apron side!
        garage_door_edge = -1
        if kind == "courtyard_garage":
            best_e, best_s = -1, -1.0
            for ei in range(n_v):
                if edge_roles[ei] in ("party_wall", "short"):
                    continue
                p0, p1 = poly[ei], poly[(ei + 1) % n_v]
                dx, dz = p1[0] - p0[0], p1[1] - p0[1]
                el = math.hypot(dx, dz)
                if el < 2.6:
                    continue
                n_wx, n_wz = -dz / el, dx / el
                mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
                # Measure clear apron depth in front of this edge (must NOT be blocked by a building!)
                clear_d = 0.0
                for d_probe in (2.0, 3.5, 5.0, 6.5):
                    qx, qz = mx + n_wx * d_probe, mz + n_wz * d_probe
                    qix = int(math.floor((qx - gx0) / step))
                    qiz = int(math.floor((qz - gz0) / step))
                    if 0 <= qix < nx and 0 <= qiz < nz and not all_bldg_raw[qiz, qix] and not rail_raw[qiz, qix]:
                        clear_d = d_probe
                    else:
                        break
                # Strongly prefer inward courtyard facing (Reihengaragen!) + generous apron depth + long bay side!
                inward_bonus = 6.5 if edge_roles[ei] == "courtyard" else 1.0
                sc = el + clear_d * 2.2 + inward_bonus
                if sc > best_s:
                    best_s = sc
                    best_e = ei
            garage_door_edge = best_e

        b["kind"] = kind
        b["eave_y"] = round(eave_y, 3)
        b["ridge_y"] = round(ridge_y, 3)
        b["eave_h"] = round(eave_y - gnd_ctr, 2)
        b["ridge_h"] = round(ridge_y - gnd_ctr, 2)
        b["roof_type"] = roof_type
        b["wall_mat"] = wall_mat
        b["plinth_mat"] = plinth_mat
        b["roof_mat"] = roof_mat
        b["has_retail"] = bool(has_retail)
        b["edge_roles"] = edge_roles
        b["edge_gnd_minmax"] = edge_gnd_minmax
        b["garage_door_edge"] = garage_door_edge
        b["seed"] = hseed

    # =========================================================================
    # SYNTHESIZE 0-ROAD-COVERING COURTYARDS, TERRACED DRIVES, RETAINING WALLS & GARAGES
    # =========================================================================
    court_used = court_blocked.copy()
    courtyard_pads = []
    parking_courts = []
    walkways = []
    retaining_walls = []
    planters = []
    court_props = []
    synth_garages = []

    def sample_poly_heights(poly_xz, dz=0.042):
        return [round(fsb.hgt_at(p[0], p[1]) + dz, 3) for p in poly_xz]

    # Pass A: Courtyard paving / carriageway aprons in front of EVERY extracted real garage / Reihengarage!
    for b in selected:
        if b["kind"] != "courtyard_garage" or b["garage_door_edge"] < 0:
            continue
        ei = b["garage_door_edge"]
        p0, p1 = b["poly"][ei], b["poly"][(ei + 1) % len(b["poly"])]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        elen = math.hypot(dx, dz)
        if elen < 2.6:
            continue
        ux, uz = dx / elen, dz / elen
        nx_w, nz_w = -dz / elen, dx / elen
        mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        for depth in (5.4, 4.2, 3.0):
            ap_cx = mx + nx_w * (0.35 + depth * 0.5)
            ap_cz = mz + nz_w * (0.35 + depth * 0.5)
            hu = min(elen * 0.50 + 0.5, 28.0)
            hv = depth * 0.5
            if rect_is_clear(ap_cx, ap_cz, ux, uz, nx_w, nz_w, hu, hv, court_blocked, gx0, gz0, step, nx, nz):
                c_poly = rect_corners_xz(ap_cx, ap_cz, ux, uz, nx_w, nz_w, hu, hv)
                if poly_hits_grid(c_poly, strict_live_grid, gx0, gz0, step, nx, nz) == 0:
                    ys = sample_poly_heights(c_poly, 0.040)
                    courtyard_pads.append({
                        "poly": c_poly,
                        "ys": ys,
                        "mat": "courtyard_asphalt" if (profile == "suesterfeld_postwar" or depth >= 4.2) else "courtyard_pavers",
                        "kind": "garage_apron",
                        "skirt_d": round(max(0.85, (max(ys) - min(ys)) + 0.75), 2),
                    })
                    mark_rect_on_grid(court_used, ap_cx, ap_cz, ux, uz, nx_w, nz_w, hu, hv, gx0, gz0, step, nx, nz, True)
                    break

    # Pass B: Real Innenhoefe, terraced villa drives, parking courts, stepped retaining walls & props!
    for idx_b, b in enumerate(selected):
        if b["kind"] == "courtyard_garage":
            continue
        poly = b["poly"]
        n_v = len(poly)
        seed = b["seed"]

        c_edges = []
        for ei in range(n_v):
            if b["edge_roles"][ei] == "courtyard":
                p0, p1 = poly[ei], poly[(ei + 1) % n_v]
                el = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                if el >= 5.0:
                    c_edges.append((el, ei, p0, p1))
        c_edges.sort(key=lambda x: -x[0])

        # Also add stepped sandstone hillside garden retaining wall along street-facing front of Brasselsberg / Kurviertel villas!
        if profile in ("brasselsberg_villas", "wilhelmshoehe_kurviertel"):
            for ei in range(n_v):
                if b["edge_roles"][ei] != "street_front":
                    continue
                p0, p1 = poly[ei], poly[(ei + 1) % n_v]
                dx, dz = p1[0] - p0[0], p1[1] - p0[1]
                el = math.hypot(dx, dz)
                if el < 6.5:
                    continue
                ux, uz = dx / el, dz / el
                nx_w, nz_w = -dz / el, dx / el
                mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
                w_len = min(el * 0.78, 12.0)
                for off_f in (3.2, 2.2):
                    wcx, wcz = mx + nx_w * off_f, mz + nz_w * off_f
                    pa = (wcx - ux * w_len * 0.5, wcz - uz * w_len * 0.5)
                    pb = (wcx + ux * w_len * 0.5, wcz + uz * w_len * 0.5)
                    if seg_is_clear(pa[0], pa[1], pb[0], pb[1], court_used, gx0, gz0, step, nx, nz):
                        retaining_walls.append({
                            "a": [round(pa[0], 2), round(pa[1], 2), round(fsb.hgt_at(pa[0], pa[1]), 3)],
                            "b": [round(pb[0], 2), round(pb[1], 2), round(fsb.hgt_at(pb[0], pb[1]), 3)],
                            "h": 1.05 if b["slope"] >= 1.2 else 0.85,
                            "mat": "hillside_stone" if (seed % 3 != 0) else "sandstone_rustic",
                            "stepped": True,
                        })
                        break
                break

        did_court = False
        for el, ei, p0, p1 in c_edges[:2]:
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            ux, uz = dx / el, dz / el
            nx_w, nz_w = -dz / el, dx / el
            mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])

            # 1. Rear pedestrian walkway right beside building wall
            wk_cx = mx + nx_w * 1.15
            wk_cz = mz + nz_w * 1.15
            wk_hu = min(el * 0.42, 9.0)
            wk_hv = 0.75
            if rect_is_clear(wk_cx, wk_cz, ux, uz, nx_w, nz_w, wk_hu, wk_hv, walk_blocked, gx0, gz0, step, nx, nz):
                w_poly = rect_corners_xz(wk_cx, wk_cz, ux, uz, nx_w, nz_w, wk_hu, wk_hv)
                if poly_hits_grid(w_poly, strict_live_grid, gx0, gz0, step, nx, nz) == 0:
                    ys = sample_poly_heights(w_poly, 0.048)
                    walkways.append({
                        "poly": w_poly,
                        "ys": ys,
                        "mat": "modern_pavers" if profile == "marbachshoehe_modern" else "courtyard_pavers",
                        "skirt_d": round(max(0.65, (max(ys) - min(ys)) + 0.55), 2),
                    })
                    mark_rect_on_grid(walk_blocked, wk_cx, wk_cz, ux, uz, nx_w, nz_w, wk_hu, wk_hv, gx0, gz0, step, nx, nz, True)

            # 2. Substantial paved Innenhof / terraced court / parking yard
            if not did_court:
                placed_pad = None
                pad_sizes = [
                    (min(el * 0.90, 22.0), 12.5),
                    (min(el * 0.85, 18.0), 9.5),
                    (min(el * 0.80, 13.5), 6.8),
                    (min(el * 0.74, 9.5), 4.8),
                ]
                for pad_w, pad_d in pad_sizes:
                    if pad_w < 4.8:
                        continue
                    for off_d in (2.1, 3.2):
                        pcx = mx + nx_w * (off_d + pad_d * 0.5)
                        pcz = mz + nz_w * (off_d + pad_d * 0.5)
                        if rect_is_clear(pcx, pcz, ux, uz, nx_w, nz_w, pad_w * 0.5, pad_d * 0.5, court_used, gx0, gz0, step, nx, nz):
                            c_poly = rect_corners_xz(pcx, pcz, ux, uz, nx_w, nz_w, pad_w * 0.5, pad_d * 0.5)
                            if poly_hits_grid(c_poly, strict_live_grid, gx0, gz0, step, nx, nz) != 0:
                                continue
                            ys = sample_poly_heights(c_poly, 0.036)
                            if profile == "marbachshoehe_modern":
                                pmat = "modern_pavers" if (seed % 3 != 0) else "courtyard_pavers"
                            elif profile in ("brasselsberg_villas", "wilhelmshoehe_kurviertel"):
                                pmat = "courtyard_cobble" if (seed % 2 == 0) else "courtyard_pavers"
                            elif profile == "suesterfeld_postwar":
                                pmat = "courtyard_pavers" if (seed % 2 == 0) else "courtyard_asphalt"
                            else:
                                pmat = "modern_pavers" if (seed % 2 == 0) else "courtyard_cobble"
                            courtyard_pads.append({
                                "poly": c_poly,
                                "ys": ys,
                                "mat": pmat,
                                "kind": "innenhof_court",
                                "skirt_d": round(max(0.95, (max(ys) - min(ys)) + 0.85), 2),
                            })
                            mark_rect_on_grid(court_used, pcx, pcz, ux, uz, nx_w, nz_w, pad_w * 0.5, pad_d * 0.5, gx0, gz0, step, nx, nz, True)
                            placed_pad = (pcx, pcz, ux, uz, nx_w, nz_w, pad_w, pad_d)
                            did_court = True
                            break
                    if did_court:
                        break

                if placed_pad is not None:
                    pcx, pcz, ux, uz, nx_w, nz_w, pad_w, pad_d = placed_pad

                    # 2a. Marked German courtyard parking bays (especially rich in Marbachshoehe, Druseltal & Suesterfeld!)
                    if pad_w >= 7.5 and pad_d >= 6.6:
                        n_stalls = min(6, max(2, int((pad_w - 1.2) // 2.55)))
                        bay_w = n_stalls * 2.50
                        bay_d = 4.85
                        bcx = pcx + nx_w * (pad_d * 0.5 - bay_d * 0.5 - 0.35)
                        bcz = pcz + nz_w * (pad_d * 0.5 - bay_d * 0.5 - 0.35)
                        b_poly = rect_corners_xz(bcx, bcz, ux, uz, nx_w, nz_w, bay_w * 0.5, bay_d * 0.5)
                        if poly_hits_grid(b_poly, strict_live_grid, gx0, gz0, step, nx, nz) == 0:
                            parking_courts.append({
                                "cx": round(bcx, 2), "cz": round(bcz, 2),
                                "ux": round(ux, 4), "uz": round(uz, 4),
                                "vx": round(nx_w, 4), "vz": round(nz_w, 4),
                                "n_stalls": n_stalls,
                                "stall_w": 2.50, "stall_d": bay_d,
                                "gnd_y": round(fsb.hgt_at(bcx, bcz), 3),
                                "poly": b_poly,
                            })

                    # 2b. Optional inward-facing courtyard Reihengarage row at far edge of large Innenhof!
                    gar_mod = 2 if profile in ("marbachshoehe_modern", "suesterfeld_postwar") else 3
                    if pad_w >= 10.5 and pad_d >= 8.5 and (seed % gar_mod == 0):
                        n_gbays = 4 if pad_w >= 16.0 else (3 if pad_w >= 12.5 else 2)
                        gw = n_gbays * 3.00 + 0.4
                        gd = 5.4
                        gcx = pcx + nx_w * (pad_d * 0.5 + gd * 0.5 + 0.45)
                        gcz = pcz + nz_w * (pad_d * 0.5 + gd * 0.5 + 0.45)
                        if rect_is_clear(gcx, gcz, ux, uz, nx_w, nz_w, gw * 0.5 + 0.5, gd * 0.5 + 0.5, court_used, gx0, gz0, step, nx, nz):
                            g_poly = rect_corners_xz(gcx, gcz, ux, uz, nx_w, nz_w, gw * 0.5, gd * 0.5)
                            if poly_hits_grid(g_poly, strict_live_grid, gx0, gz0, step, nx, nz) == 0:
                                g_ys = [fsb.hgt_at(p[0], p[1]) for p in g_poly]
                                synth_garages.append({
                                    "cx": round(gcx, 2), "cz": round(gcz, 2),
                                    "ux": round(ux, 4), "uz": round(uz, 4),
                                    "vx": round(-nx_w, 4), "vz": round(-nz_w, 4),  # strictly inward toward courtyard!
                                    "len": round(gw, 2), "wid": round(gd, 2),
                                    "n_bays": n_gbays,
                                    "gnd_min": round(min(g_ys), 3),
                                    "gnd_max": round(max(g_ys), 3),
                                    "gnd_ctr": round(fsb.hgt_at(gcx, gcz), 3),
                                    "mat": "stucco_white" if profile == "marbachshoehe_modern" else ("brick_red" if seed % 2 == 0 else "stucco_cream"),
                                })
                                mark_rect_on_grid(court_used, gcx, gcz, ux, uz, nx_w, nz_w, gw * 0.5 + 0.5, gd * 0.5 + 0.5, gx0, gz0, step, nx, nz, True)

                    # 2c. Stepped sandstone / brick hillside retaining wall along lateral edge of courtyard!
                    w_side = 1.0 if (seed % 2 == 0) else -1.0
                    w_len = min(pad_d * 0.84, 11.0)
                    wcx = pcx + ux * (w_side * (pad_w * 0.5 - 0.22))
                    wcz = pcz + uz * (w_side * (pad_w * 0.5 - 0.22))
                    p_a = (wcx - nx_w * w_len * 0.5, wcz - nz_w * w_len * 0.5)
                    p_b = (wcx + nx_w * w_len * 0.5, wcz + nz_w * w_len * 0.5)
                    if seg_is_clear(p_a[0], p_a[1], p_b[0], p_b[1], strict_live_grid, gx0, gz0, step, nx, nz):
                        wmat = (
                            "hillside_stone" if profile in ("brasselsberg_villas", "wilhelmshoehe_kurviertel")
                            else ("concrete_plinth" if profile == "marbachshoehe_modern" else "brick_red")
                        )
                        retaining_walls.append({
                            "a": [round(p_a[0], 2), round(p_a[1], 2), round(fsb.hgt_at(p_a[0], p_a[1]), 3)],
                            "b": [round(p_b[0], 2), round(p_b[1], 2), round(fsb.hgt_at(p_b[0], p_b[1]), 3)],
                            "h": 1.15,
                            "mat": wmat,
                            "stepped": profile in ("brasselsberg_villas", "wilhelmshoehe_kurviertel", "druseltal_clinic_corridor"),
                        })

                    # 2d. Raised architectural stone/concrete courtyard planter (soil & granite coping, 0 baked trees!)
                    pl_x = pcx - ux * (w_side * (pad_w * 0.33)) - nx_w * (pad_d * 0.30)
                    pl_z = pcz - uz * (w_side * (pad_w * 0.33)) - nz_w * (pad_d * 0.30)
                    planters.append({
                        "cx": round(pl_x, 2), "cz": round(pl_z, 2),
                        "ux": round(ux, 4), "uz": round(uz, 4),
                        "vx": round(nx_w, 4), "vz": round(nz_w, 4),
                        "len": round(min(3.5, pad_w * 0.25), 2),
                        "wid": 1.35,
                        "gnd_y": round(fsb.hgt_at(pl_x, pl_z), 3),
                        "mat": "hillside_stone" if profile in ("brasselsberg_villas", "wilhelmshoehe_kurviertel") else "concrete_plinth",
                    })

                    # 2e. Courtyard props: bench, galvanized bike rack & Muellbox enclosure!
                    bx_p = pcx + ux * (w_side * (pad_w * 0.20)) - nx_w * (pad_d * 0.34)
                    bz_p = pcz + uz * (w_side * (pad_w * 0.20)) - nz_w * (pad_d * 0.34)
                    court_props.append({
                        "kind": "bench",
                        "cx": round(bx_p, 2), "cz": round(bz_p, 2),
                        "ux": round(ux, 4), "uz": round(uz, 4),
                        "gnd_y": round(fsb.hgt_at(bx_p, bz_p), 3),
                    })
                    rk_x = pcx - nx_w * (pad_d * 0.36)
                    rk_z = pcz - nz_w * (pad_d * 0.36)
                    court_props.append({
                        "kind": "bike_rack",
                        "cx": round(rk_x, 2), "cz": round(rk_z, 2),
                        "ux": round(ux, 4), "uz": round(uz, 4),
                        "gnd_y": round(fsb.hgt_at(rk_x, rk_z), 3),
                    })
                    mb_x = pcx - ux * (w_side * (pad_w * 0.14)) - nx_w * (pad_d * 0.36)
                    mb_z = pcz - uz * (w_side * (pad_w * 0.14)) - nz_w * (pad_d * 0.36)
                    court_props.append({
                        "kind": "muellbox",
                        "cx": round(mb_x, 2), "cz": round(mb_z, 2),
                        "ux": round(ux, 4), "uz": round(uz, 4),
                        "gnd_y": round(fsb.hgt_at(mb_x, mb_z), 3),
                    })

    # Surgical building-only masks (ZERO groundMask!)
    masks = build_surgical_masks(selected, excl_boxes, pad=1.2, max_span=62.0)

    # STRICT PROGRAMMATIC ROAD / SIDEWALK / TRAM HIT AUDIT (dense interior + perimeter!)
    road_hits = 0
    sidewalk_hits = 0
    rail_hits = 0
    for pad in courtyard_pads + walkways:
        road_hits += poly_hits_grid(pad["poly"], road_raw, gx0, gz0, step, nx, nz)
        sidewalk_hits += poly_hits_grid(pad["poly"], sidewalk_raw, gx0, gz0, step, nx, nz)
        rail_hits += poly_hits_grid(pad["poly"], rail_raw, gx0, gz0, step, nx, nz)
    for pk in parking_courts:
        road_hits += poly_hits_grid(pk["poly"], road_raw, gx0, gz0, step, nx, nz)
        rail_hits += poly_hits_grid(pk["poly"], rail_raw, gx0, gz0, step, nx, nz)
    for sg in synth_garages:
        gp = rect_corners_xz(sg["cx"], sg["cz"], sg["ux"], sg["uz"], sg["vx"], sg["vz"], sg["len"] * 0.5, sg["wid"] * 0.5)
        road_hits += poly_hits_grid(gp, road_raw, gx0, gz0, step, nx, nz)
        rail_hits += poly_hits_grid(gp, rail_raw, gx0, gz0, step, nx, nz)
    for rw in retaining_walls:
        if not seg_is_clear(rw["a"][0], rw["a"][1], rw["b"][0], rw["b"][1], road_raw, gx0, gz0, step, nx, nz):
            road_hits += 1
        if not seg_is_clear(rw["a"][0], rw["a"][1], rw["b"][0], rw["b"][1], rail_raw, gx0, gz0, step, nx, nz):
            rail_hits += 1

    assert road_hits == 0, f"{sid}: road_hits={road_hits} detected!"
    assert sidewalk_hits == 0, f"{sid}: sidewalk_hits={sidewalk_hits} detected!"
    assert rail_hits == 0, f"{sid}: rail_hits={rail_hits} detected!"

    # Save diagnostic top-down map PNG
    img = Image.new("RGB", (nx, nz), (28, 34, 28))
    pxs = img.load()
    for iz in range(nz):
        for ix in range(nx):
            if road_raw[iz, ix]:
                pxs[ix, iz] = (70, 74, 80)
            elif sidewalk_raw[iz, ix]:
                pxs[ix, iz] = (118, 118, 122)
            if rail_raw[iz, ix]:
                pxs[ix, iz] = (195, 155, 45)
            if excl_grid[iz, ix]:
                pxs[ix, iz] = (110, 32, 32)
    dr = ImageDraw.Draw(img)
    for pad in courtyard_pads:
        pts = [((p[0] - gx0) / step, (p[1] - gz0) / step) for p in pad["poly"]]
        dr.polygon(pts, fill=(175, 165, 130), outline=(215, 200, 155))
    for wk in walkways:
        pts = [((p[0] - gx0) / step, (p[1] - gz0) / step) for p in wk["poly"]]
        dr.polygon(pts, fill=(145, 155, 165))
    for pk in parking_courts:
        pts = [((p[0] - gx0) / step, (p[1] - gz0) / step) for p in pk["poly"]]
        dr.polygon(pts, outline=(245, 245, 245))
    for b in selected:
        pts = [((p[0] - gx0) / step, (p[1] - gz0) / step) for p in b["poly"]]
        col = (210, 130, 80) if b["kind"] in ("hillside_villa", "kurviertel_villa") else (
            (115, 165, 210) if b["kind"] == "clinic_block" else (
                (215, 195, 135) if b["kind"] in ("marbach_modern", "marbach_townhouse") else (
                    (175, 145, 100) if b["kind"] == "postwar_block" else (155, 100, 165)
                )
            )
        )
        dr.polygon(pts, fill=col, outline=(240, 236, 228))
    img.save(os.path.join(DIAG_DIR, f"{sid}.png"))

    n_real_gar = sum(1 for b in selected if b["kind"] == "courtyard_garage")
    n_garages = n_real_gar + len(synth_garages)
    n_stalls = sum(pk["n_stalls"] for pk in parking_courts)
    max_slope = max((b["slope"] for b in selected), default=0.0)
    print(
        f"  -> {len(selected):3d} buildings ({n_real_gar} real gar + {len(synth_garages)} synth gar = {n_garages} garages, max_slope={max_slope:.2f}m) | "
        f"{len(courtyard_pads)} pads, {len(parking_courts)} parking ({n_stalls} stalls), {len(walkways)} walkways, "
        f"{len(retaining_walls)} walls, {len(planters)} planters, {len(court_props)} props | masks={len(masks)} | "
        f"road_hits=0 sw_hits=0 rail_hits=0",
        flush=True,
    )

    return {
        "id": sid,
        "name": sec["name"],
        "bbox": sec["bbox"],
        "anchor": [ax, az],
        "anchor_y": round(anc_y, 3),
        "radius": sec["radius"],
        "style_profile": profile,
        "buildings": selected,
        "courtyard_pads": courtyard_pads,
        "parking_courts": parking_courts,
        "walkways": walkways,
        "retaining_walls": retaining_walls,
        "planters": planters,
        "court_props": court_props,
        "synth_garages": synth_garages,
        "masks": masks,
        "stats": {
            "n_buildings": len(selected),
            "n_real_garages": n_real_gar,
            "n_synth_garages": len(synth_garages),
            "n_courtyard_pads": len(courtyard_pads),
            "n_parking_courts": len(parking_courts),
            "n_parking_stalls": n_stalls,
            "n_walkways": len(walkways),
            "n_retaining_walls": len(retaining_walls),
            "n_planters": len(planters),
            "n_props": len(court_props),
            "max_bldg_slope": round(max_slope, 2),
            "road_hits": road_hits,
            "sidewalk_hits": sidewalk_hits,
            "rail_hits": rail_hits,
        },
    }


def main():
    excl_boxes = load_existing_exclusion_boxes()
    all_addrs = load_kassel_addresses()
    print(f"Loaded {len(excl_boxes)} existing landmark exclusion guards and {len(all_addrs)} Zone F addresses.", flush=True)

    out = {"sectors": []}
    for sec in SECTORS:
        out["sectors"].append(process_sector(sec, excl_boxes, all_addrs))

    # Cross-check pairwise non-overlap across our own 5 sectors' surgical masks!
    for i in range(len(out["sectors"])):
        for j in range(i + 1, len(out["sectors"])):
            sa, sb = out["sectors"][i], out["sectors"][j]
            for ma in sa["masks"]:
                for mb in sb["masks"]:
                    ov = ma["minX"] < mb["maxX"] and ma["maxX"] > mb["minX"] and ma["minZ"] < mb["maxZ"] and ma["maxZ"] > mb["minZ"]
                    assert not ov, f"Internal overlap between {sa['id']} and {sb['id']}!"

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=True)

    tot_b = sum(s["stats"]["n_buildings"] + s["stats"]["n_synth_garages"] for s in out["sectors"])
    tot_c = sum(s["stats"]["n_courtyard_pads"] for s in out["sectors"])
    tot_p = sum(s["stats"]["n_parking_stalls"] for s in out["sectors"])
    tot_w = sum(s["stats"]["n_retaining_walls"] for s in out["sectors"])
    print(
        f"\nDONE! Saved {OUT_JSON} ({os.path.getsize(OUT_JSON)//1024} KiB): "
        f"{len(out['sectors'])} sectors, {tot_b} total buildings/garages, "
        f"{tot_c} courtyard pads, {tot_p} parking stalls, {tot_w} retaining walls!",
        flush=True,
    )


if __name__ == "__main__":
    main()
