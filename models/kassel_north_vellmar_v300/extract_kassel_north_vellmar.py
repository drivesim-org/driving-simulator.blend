#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Zone E: Kassel North & NW (Universitaet Kassel Hollaendischer Platz, Nordstadt,
Rothenditmold, Harleshausen & Vellmar) Real FSB Extractor — DriveSim 3.0.0.

Extracts 100% real HVBG LoD2 individual building footprint polygons, heights, addresses,
exact FSB terrain heights, live road/sidewalk/tram exclusion grids, and verified
0-road-covering Innenhof courtyards & Reihengaragen across 5 exclusive, zero-overlap sectors
strictly within X in [+1600, +7400], Z in [-11400, -7250]:
  1. kassel_north_uni_hollaendischer_platz
  2. kassel_north_nordstadt_hoefe
  3. kassel_north_rothenditmold_wolfhager
  4. kassel_north_harleshausen_hoefe
  5. vellmar_obervellmar_zentrum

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

WORK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_north_vellmar_v300"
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
OUT_JSON = os.path.join(WORK_DIR, "kassel_north_vellmar_data.json")
DIAG_DIR = os.path.join(WORK_DIR, "diag_maps")
os.makedirs(DIAG_DIR, exist_ok=True)

# Hard Zone E boundary guard (100% north of kassel_inner_courtyards_v300 z=-7115!)
ZONE_X_MIN, ZONE_X_MAX = 1600.0, 7400.0
ZONE_Z_MIN, ZONE_Z_MAX = -11400.0, -7250.0

SECTORS = [
    {
        "id": "kassel_north_uni_hollaendischer_platz",
        "name": "Kassel North Universitaet Kassel Campus Nord & Hollaendische Strasse",
        "bbox": [6620.0, 7250.0, -8535.0, -8050.0],
        "anchor": [6940.0, -8290.0],
        "radius": 1200.0,
        "style_profile": "uni_campus_hollaendische",
        "boulevard_streets": [
            "Holländische Straße", "Gottschalkstraße", "Westring",
            "Mombachstraße", "Universitätsplatz", "Henkelstraße",
        ],
        "max_buildings": 94,
    },
    {
        "id": "kassel_north_nordstadt_hoefe",
        "name": "Kassel Nordstadt Gruenderzeit Blocks & Innenhoefe",
        "bbox": [6570.0, 7110.0, -9440.0, -8670.0],
        "anchor": [6835.0, -9055.0],
        "radius": 1200.0,
        "style_profile": "nordstadt_gruenderzeit",
        "boulevard_streets": [
            "Holländische Straße", "Fiedlerstraße", "Quellhofstraße",
            "Fraunhoferstraße", "Grebensteiner Straße", "Eisenschmiede", "Bunsenstraße",
        ],
        "max_buildings": 98,
    },
    {
        "id": "kassel_north_rothenditmold_wolfhager",
        "name": "Kassel Rothenditmold Wolfhager Strasse Blocks & Workshops",
        "bbox": [4550.0, 5055.0, -8530.0, -7890.0],
        "anchor": [4805.0, -8210.0],
        "radius": 1200.0,
        "style_profile": "rothenditmold_wolfhager",
        "boulevard_streets": [
            "Wolfhager Straße", "Naumburger Straße", "Maybachstraße",
            "Mittelfeldstraße", "Angersbachstraße", "Zierenberger Straße", "Gelnhäuser Straße",
        ],
        "max_buildings": 94,
    },
    {
        "id": "kassel_north_harleshausen_hoefe",
        "name": "Kassel Harleshausen & Jungfernkopf Residential Courtyards",
        "bbox": [3020.0, 3610.0, -9550.0, -9010.0],
        "anchor": [3315.0, -9280.0],
        "radius": 1200.0,
        "style_profile": "harleshausen_residential",
        "boulevard_streets": [
            "Wolfhager Straße", "Steinstückerweg", "Niederfeldstraße",
            "Am Kreuzstein", "Immenhäuser Straße", "Hohlesteinstraße",
        ],
        "max_buildings": 102,
    },
    {
        "id": "vellmar_obervellmar_zentrum",
        "name": "Vellmar Obervellmar & Niedervellmar Town Center & Innenhoefe",
        "bbox": [4785.0, 5535.0, -11305.0, -10725.0],
        "anchor": [5160.0, -11015.0],
        "radius": 1250.0,
        "style_profile": "vellmar_town_center",
        "boulevard_streets": [
            "Kasseler Straße", "Triftstraße", "Friedrich-Ebert-Straße",
            "Dörnbergstraße", "Gartenstraße", "Grüner Weg",
            "Berliner Straße", "Von-Bodelschwingh-Straße",
        ],
        "max_buildings": 102,
    },
]

OWN_IDS = {s["id"] for s in SECTORS}


def load_existing_exclusion_boxes():
    """Loads ALL existing landmark masks AND GLB bounds under flock /tmp/drivesim_landmarks.lock."""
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
        pad = 10.0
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
        x, z = float(b.get("x", 0.0)), float(b.get("z", 0.0))
        if 1200.0 <= x <= 8200.0 and -12200.0 <= z <= -6800.0:
            p = os.path.join(GLB_ROOT, b.get("glb", ""))
            if os.path.exists(p):
                with open(p, "rb") as gf:
                    data = gf.read()
                jlen = struct.unpack_from("<I", data, 12)[0]
                gltf = json.loads(data[20 : 20 + jlen].decode("utf-8"))
                xs_min, xs_max, zs_min, zs_max = [], [], [], []
                for mesh in gltf.get("meshes", []):
                    for pr in mesh.get("primitives", []):
                        ai = pr.get("attributes", {}).get("POSITION")
                        if ai is not None:
                            acc = gltf["accessors"][ai]
                            if "min" in acc and "max" in acc:
                                xs_min.append(acc["min"][0])
                                xs_max.append(acc["max"][0])
                                zs_min.append(acc["min"][2])
                                zs_max.append(acc["max"][2])
                if xs_min:
                    gpad = 10.0
                    boxes.append((
                        bid + "_glb",
                        x + min(xs_min) - gpad,
                        x + max(xs_max) + gpad,
                        z + min(zs_min) - gpad,
                        z + max(zs_max) + gpad,
                    ))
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


def load_zone_e_addresses():
    """Loads ALL addresses within Zone E bounds (Kassel, Nordstadt, Harleshausen, Vellmar, etc.)."""
    with gzip.open(os.path.join(MAP_CACHE, "addresses.json.gz"), "rt", encoding="utf-8") as f:
        ad = json.load(f)
    out = []
    for st in ad["streets"]:
        sn = str(st.get("n", ""))
        h = st.get("h", [])
        for i in range(0, len(h) - 2, 3):
            ax = float(h[i + 1])
            az = float(h[i + 2])
            if 1500.0 <= ax <= 7500.0 and -11500.0 <= az <= -7200.0:
                out.append((sn, str(h[i]), ax, az))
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
            if max(ax, bx) >= x0 - 20 and min(ax, bx) <= x1 + 20 and max(az, bz) >= z0 - 20 and min(az, bz) <= z1 + 20:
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
    n = len(poly_xz)
    a2 = 0.0
    for i in range(n):
        x0, y0 = poly_xz[i][0], -poly_xz[i][1]
        x1, y1 = poly_xz[(i + 1) % n][0], -poly_xz[(i + 1) % n][1]
        a2 += x0 * y1 - x1 * y0
    if a2 < 0.0:
        return list(reversed(poly_xz))
    return list(poly_xz)


def simplify_poly_xz(poly, min_edge=0.45, colinear_cos=0.994):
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
        dot = (v1x * v2x + v1z * v2z) / (l1 * l2)
        if dot > colinear_cos:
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
    best_poly = simplify_poly_xz(loops[0][1], min_edge=0.55, colinear_cos=0.990)
    if (
        len(best_poly) < 3
        or len(best_poly) > 12
        or poly_area_xz(best_poly) < max(10.0, tri_area_sum * 0.72)
        or not is_simple_polygon(best_poly)
    ):
        all_p = [p for t in tri_pts_2d for p in t]
        best_poly = simplify_poly_xz(convex_hull_2d(all_p), min_edge=0.55, colinear_cos=0.990)
    return ensure_ccw_blender(best_poly)


def extract_individual_fsb_buildings(tile_ids, x0, x1, z0, z1, fsb_sampler):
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
        wall_mask = in_win & (np.abs(ny) < 0.25)
        roof_mask = in_win & (np.abs(ny) >= 0.25)
        r_idxs = np.where(roof_mask)[0]
        if len(r_idxs) == 0:
            continue

        wall_grid = defaultdict(list)
        w_idxs = np.where(wall_mask)[0]
        if ba8 is not None:
            for wi in w_idxs:
                wx = int(math.floor(tcx_tri[wi] / 4.0))
                wz = int(math.floor(tcz_tri[wi] / 4.0))
                wall_grid[(wx, wz)].append((int(ba8[tris[wi, 0], 0]), ba8[tris[wi, 0], 1:4].tolist()))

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
                        if int(np.abs(a1[1:4].astype(int) - a2[1:4].astype(int)).max()) > 22:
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
            if area < 18.0:
                continue
            xs = [p[0] for p in poly]
            zs = [p[1] for p in poly]
            cx = sum(xs) / len(xs)
            cz = sum(zs) / len(zs)
            if not (x0 <= cx <= x1 and z0 <= cz <= z1):
                continue
            # Enforce strict Zone E outer bounds on every polygon vertex
            if min(xs) < ZONE_X_MIN + 2 or max(xs) > ZONE_X_MAX - 2 or min(zs) < ZONE_Z_MIN + 2 or max(zs) > ZONE_Z_MAX - 2:
                continue

            vids = np.unique(tris[tids].ravel())
            ys = bpos[vids, 1]
            eave_y = float(np.percentile(ys, 12))
            ridge_y = float(ys.max())
            gnd_y = float(min(fsb_sampler.hgt_at(p[0], p[1]) for p in poly))
            gnd_ctr = float(fsb_sampler.hgt_at(cx, cz))
            eave_h = eave_y - gnd_ctr
            ridge_h = ridge_y - gnd_ctr
            if ridge_h < 2.2:
                continue

            r_style = int(ba8[tris[tids[0], 0], 0]) if ba8 is not None else 8
            r_col = ba8[tris[tids[0], 0], 1:4].tolist() if ba8 is not None else [140, 76, 56]

            w_styles, w_cols = [], []
            gx, gz = int(math.floor(cx / 4.0)), int(math.floor(cz / 4.0))
            for dx in range(-2, 3):
                for dz in range(-2, 3):
                    for ws, wc in wall_grid.get((gx + dx, gz + dz), ()):
                        w_styles.append(ws)
                        w_cols.append(wc)
            w_style = max(set(w_styles), key=w_styles.count) if w_styles else 0
            w_col = [int(round(v)) for v in np.median(w_cols, axis=0)] if w_cols else [220, 212, 198]

            obb = compute_obb_xz(poly)
            if obb is None or obb["wid"] < 2.2 or obb["len"] < 3.0:
                continue
            raw_bldgs.append({
                "poly": [[round(p[0], 2), round(p[1], 2)] for p in poly],
                "cx": round(cx, 2),
                "cz": round(cz, 2),
                "area": round(area, 1),
                "bbox": [round(min(xs), 2), round(max(xs), 2), round(min(zs), 2), round(max(zs), 2)],
                "gnd_y": round(gnd_y, 3),
                "gnd_ctr": round(gnd_ctr, 3),
                "eave_h": round(max(2.3, eave_h), 2),
                "ridge_h": round(max(2.5, ridge_h), 2),
                "w_style": w_style,
                "r_style": r_style,
                "w_col": w_col,
                "r_col": r_col,
                "obb": {k: round(float(v), 4) for k, v in obb.items()},
            })

    raw_bldgs.sort(key=lambda b: -b["area"])
    kept = []
    for b in raw_bldgs:
        subsumed = False
        for k in kept:
            kx0, kx1, kz0, kz1 = k["bbox"]
            if kx0 - 0.5 <= b["cx"] <= kx1 + 0.5 and kz0 - 0.5 <= b["cz"] <= kz1 + 0.5:
                if point_in_poly_xz(b["cx"], b["cz"], k["poly"]):
                    if b["area"] < k["area"] * 0.55:
                        k["ridge_h"] = max(k["ridge_h"], b["ridge_h"])
                        subsumed = True
                        break
                    elif math.hypot(b["cx"] - k["cx"], b["cz"] - k["cz"]) < 2.0:
                        subsumed = True
                        break
        if not subsumed:
            kept.append(b)
    return kept


def rasterize_tri_on_grid(grid, x0, z0, step, nx, nz, tri_xz, val=1):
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


def rasterize_poly_on_grid(grid, x0, z0, step, nx, nz, poly, val=1):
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


def rasterize_segment_buf(grid, x0, z0, step, nx, nz, ax, az, bx, bz, rad, val=1):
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


def rect_is_clear(cx, cz, ux, uz, vx, vz, half_u, half_v, blocked_grid, x0, z0, step, nx, nz, sample_step=0.6):
    nu = max(3, int(math.ceil(2.0 * half_u / sample_step)) + 1)
    nv = max(3, int(math.ceil(2.0 * half_v / sample_step)) + 1)
    for iu in range(nu):
        su = -half_u + (2.0 * half_u) * iu / (nu - 1)
        for iv in range(nv):
            sv = -half_v + (2.0 * half_v) * iv / (nv - 1)
            px = cx + ux * su + vx * sv
            pz = cz + uz * su + vz * sv
            if not (ZONE_X_MIN + 2 <= px <= ZONE_X_MAX - 2 and ZONE_Z_MIN + 2 <= pz <= ZONE_Z_MAX - 2):
                return False
            ix = int(math.floor((px - x0) / step))
            iz = int(math.floor((pz - z0) / step))
            if ix < 0 or ix >= nx or iz < 0 or iz >= nz:
                return False
            if blocked_grid[iz, ix]:
                return False
    return True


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


def build_surgical_masks(buildings, excl_boxes, pad=1.2, max_span=65.0):
    """Tight surgical building-only AABB masks that NEVER overlap existing landmarks."""
    raw = []
    for b in buildings:
        bx0, bx1, bz0, bz1 = b["bbox"]
        raw.append([bx0 - pad, bx1 + pad, bz0 - pad, bz1 + pad])

    merged = []
    for r in raw:
        placed = False
        for m in merged:
            nx0, nx1 = min(m[0], r[0]), max(m[1], r[1])
            nz0, nz1 = min(m[2], r[2]), max(m[3], r[3])
            if (nx1 - nx0) <= max_span and (nz1 - nz0) <= max_span:
                if r[0] <= m[1] + 6.0 and r[1] >= m[0] - 6.0 and r[2] <= m[3] + 6.0 and r[3] >= m[2] - 6.0:
                    if box_hits_excl(nx0, nx1, nz0, nz1, excl_boxes) is None:
                        m[0], m[1], m[2], m[3] = nx0, nx1, nz0, nz1
                        placed = True
                        break
        if not placed:
            merged.append(list(r))

    out = []
    for m in merged:
        assert m[0] >= ZONE_X_MIN and m[1] <= ZONE_X_MAX and m[2] >= ZONE_Z_MIN and m[3] <= ZONE_Z_MAX, (
            f"Mask outside Zone E bounds: {m}"
        )
        out.append({"minX": round(m[0], 1), "maxX": round(m[1], 1), "minZ": round(m[2], 1), "maxZ": round(m[3], 1)})
    return out


def verify_poly_zero_hits(poly, bad_grid, gx0, gz0, step, nx, nz):
    """Strict interior + boundary 0.5m check against road_raw | sidewalk_raw | rail_raw."""
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    hits = 0
    for px, pz in poly:
        ix = int(math.floor((px - gx0) / step))
        iz = int(math.floor((pz - gz0) / step))
        if 0 <= ix < nx and 0 <= iz < nz and bad_grid[iz, ix]:
            hits += 1
    ix0 = max(0, int(math.floor((min(xs) - gx0) / step)))
    ix1 = min(nx - 1, int(math.ceil((max(xs) - gx0) / step)))
    iz0 = max(0, int(math.floor((min(zs) - gz0) / step)))
    iz1 = min(nz - 1, int(math.ceil((max(zs) - gz0) / step)))
    for iz in range(iz0, iz1 + 1):
        pz = gz0 + (iz + 0.5) * step
        for ix in range(ix0, ix1 + 1):
            px = gx0 + (ix + 0.5) * step
            if bad_grid[iz, ix] and point_in_poly_xz(px, pz, poly):
                hits += 1
    return hits


def process_sector(sec, excl_boxes, all_addrs):
    sid = sec["id"]
    x0, x1, z0, z1 = sec["bbox"]
    ax, az = sec["anchor"]
    assert ZONE_X_MIN <= x0 < x1 <= ZONE_X_MAX and ZONE_Z_MIN <= z0 < z1 <= ZONE_Z_MAX, f"Sector {sid} outside Zone E!"
    print(f"\n=== Extracting {sid} [{x0:.0f}..{x1:.0f}, {z0:.0f}..{z1:.0f}] ===", flush=True)

    tids = tiles_for_bbox(x0, x1, z0, z1, margin=50.0)
    roi = (x0 - 30.0, x1 + 30.0, z0 - 30.0, z1 + 30.0)
    fsb = fsu.FSBSurfaceSampler(tids, ax, az, roi=roi, cell_size=4.0)
    anc_y = fsb.anc_y

    all_bldgs = extract_individual_fsb_buildings(tids, x0, x1, z0, z1, fsb)
    free_bldgs = [b for b in all_bldgs if box_hits_excl(*b["bbox"], excl_boxes) is None]

    roads, _ = nz_ext.extract_roads_in_bbox(x0 - 35, x1 + 35, z0 - 35, z1 + 35)
    rail_segs = load_rails_in_bbox(x0 - 20, x1 + 20, z0 - 20, z1 + 20)

    step = 1.0
    gx0, gz0 = math.floor(x0 - 10.0), math.floor(z0 - 10.0)
    nx = int(math.ceil((x1 + 10.0 - gx0) / step))
    nz = int(math.ceil((z1 + 10.0 - gz0) / step))

    road_raw = np.zeros((nz, nx), dtype=bool)
    sidewalk_raw = np.zeros((nz, nx), dtype=bool)
    rail_raw = np.zeros((nz, nx), dtype=bool)
    bldg_raw = np.zeros((nz, nx), dtype=bool)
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
        hw = max(3.5, float(r.get("w", 7.0)) * 0.5) + 1.4
        for k in range(len(pts) - 1):
            rasterize_segment_buf(road_raw, gx0, gz0, step, nx, nz, pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1], hw, True)
            if k % 2 == 0:
                road_pts.append((float(pts[k][0]), float(pts[k][1])))

    for rx0, rz0, rx1, rz1 in rail_segs:
        rasterize_segment_buf(rail_raw, gx0, gz0, step, nx, nz, rx0, rz0, rx1, rz1, 3.2, True)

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

    def dist_to_road(px, pz):
        d2 = (road_pts_arr[:, 0] - px) ** 2 + (road_pts_arr[:, 1] - pz) ** 2
        i = int(np.argmin(d2))
        return math.sqrt(float(d2[i])), float(road_pts_arr[i, 0]), float(road_pts_arr[i, 1])

    sec_addrs = [a for a in all_addrs if x0 - 30 <= a[2] <= x1 + 30 and z0 - 30 <= a[3] <= z1 + 30]

    for b in free_bldgs:
        dr, rnx, rnz = dist_to_road(b["cx"], b["cz"])
        b["d_road"] = round(dr, 2)
        b["near_road_pt"] = [round(rnx, 2), round(rnz, 2)]
        best_a, best_d = None, 22.0
        for sn, hn, adx, adz in sec_addrs:
            d = math.hypot(adx - b["cx"], adz - b["cz"])
            if d < best_d:
                best_d = d
                best_a = (sn, hn)
        b["street"] = best_a[0] if best_a else ""
        b["house_no"] = best_a[1] if best_a else ""
        b["on_boulevard"] = any(bs.lower() in b["street"].lower() for bs in sec["boulevard_streets"])

    profile = sec["style_profile"]
    max_b = sec["max_buildings"]
    if len(free_bldgs) > max_b:
        def b_score(b):
            sc = 0.0
            if b["on_boulevard"]:
                sc += 245.0
            if b["d_road"] <= 22.0:
                sc += 110.0
            elif b["d_road"] <= 50.0:
                sc += 72.0
            dist_a = math.hypot(b["cx"] - ax, b["cz"] - az)
            sc -= dist_a * 0.44
            if b["area"] >= 110.0:
                sc += 42.0
            if profile == "uni_campus_hollaendische" and (
                "holländische" in b["street"].lower()
                or "gottschalk" in b["street"].lower()
                or "universit" in b["street"].lower()
                or (b["cx"] >= 6800.0 and b["area"] >= 230.0)
            ):
                sc += 160.0
            if profile == "uni_campus_hollaendische" and 6680.0 <= b["cx"] <= 6860.0 and b["d_road"] <= 24.0:
                sc += 135.0  # ensure strong west-side Hollaendische Strasse tram corridor frontage!
            if b["ridge_h"] <= 4.4 and b["area"] <= 185.0:
                sc += 34.0  # preserve real courtyard garages & Reihengaragen!
            return sc
        free_bldgs.sort(key=b_score, reverse=True)
        selected = free_bldgs[:max_b]
    else:
        selected = free_bldgs

    for b in selected:
        rasterize_poly_on_grid(bldg_raw, gx0, gz0, step, nx, nz, b["poly"], True)

    # STRICT 0-road/0-sidewalk/0-tram exclusion masks!
    road_buf = dilate_bool(road_raw, r=2)
    sw_buf = dilate_bool(sidewalk_raw, r=1)
    bldg_buf = dilate_bool(all_bldg_raw, r=1)
    live_transport_raw = road_raw | sidewalk_raw | rail_raw
    court_blocked = road_buf | sw_buf | rail_raw | bldg_buf | excl_grid
    walk_blocked = road_buf | sw_buf | rail_raw | all_bldg_raw | excl_grid

    # Classify each building with authentic Kassel North / Uni Kassel / Vellmar archetypes!
    for idx_b, b in enumerate(selected):
        poly = b["poly"]
        eh = b["eave_h"]
        rh = b["ridge_h"]
        area = b["area"]
        obb = b["obb"]
        W = obb["wid"]
        rect_ratio = area / max(1.0, obb["area"])
        st_low = b["street"].lower()

        is_garage = (
            (rh <= 4.35 and W <= 8.5 and area <= 220.0)
            or (eh <= 3.55 and W <= 7.6 and area <= 170.0)
        )
        hseed = (int(abs(b["cx"] * 9.7)) * 313 + int(abs(b["cz"] * 13.3)) * 977 + idx_b * 29) & 0xFFFF

        is_uni_zone = (
            profile == "uni_campus_hollaendische"
            and (
                "universit" in st_low
                or ("gottschalk" in st_low and (area >= 145.0 or eh >= 9.5))
                or (b["cx"] >= 6850.0 and area >= 225.0)
                or (area >= 340.0 and eh >= 6.8)
            )
        )

        if is_garage:
            kind = "courtyard_garage"
            eh = min(2.90, max(2.55, eh))
            rh = eh + 0.18
            roof_type = "flat_garage"
        elif is_uni_zone:
            kind = "uni_campus_brick_glass"
            eh = max(8.5, min(18.5, eh))
            rh = eh + 0.65
            roof_type = "uni_flat_skylight"
        elif profile == "rothenditmold_wolfhager" and (area >= 245.0 or (W >= 12.5 and rh <= 11.2)):
            kind = "workshop_hall"
            eh = max(4.8, min(12.2, eh))
            rh = max(eh + 0.40, min(13.8, rh))
            roof_type = "flat" if (rh - eh) < 1.3 or area >= 400.0 else "gable"
        elif profile == "vellmar_town_center" and (
            ("kasseler" in st_low or "trift" in st_low or "friedrich-ebert" in st_low)
            and (area >= 145.0 or eh >= 6.5)
        ):
            kind = "vellmar_mixed_strip"
            eh = max(6.2, min(13.5, eh))
            if (rh - eh) >= 1.1 and area < 420.0:
                roof_type = "gable" if (rect_ratio >= 0.78 and len(poly) <= 5) else "hip"
                rh = max(eh + 2.2, min(eh + 4.0, rh))
            else:
                roof_type = "flat"
                rh = eh + 0.45
        elif (
            profile in ("nordstadt_gruenderzeit", "uni_campus_hollaendische", "rothenditmold_wolfhager")
            and eh >= 9.2
            and area >= 72.0
            and (
                (profile == "nordstadt_gruenderzeit" and (hseed % 10) < 8)
                or (profile == "uni_campus_hollaendische" and (hseed % 10) < 7)
                or (profile == "rothenditmold_wolfhager" and (hseed % 10) < 6)
            )
        ):
            kind = "gruenderzeit_block"
            eh = max(10.8, min(18.0, eh))
            if (rh - eh) >= 1.1 or b["r_style"] == 8:
                roof_type = "mansard" if (hseed % 3 != 0) else "hip"
                rh = max(eh + 2.8, min(eh + 5.0, rh))
            else:
                roof_type = "mansard"
                rh = eh + 3.3
        elif profile in ("harleshausen_residential", "vellmar_town_center"):
            kind = "hessian_pitched_house"
            eh = max(4.0, min(9.8, eh))
            if area >= 280.0 and (rh - eh) < 0.9:
                roof_type = "flat"
                rh = eh + 0.40
            else:
                roof_type = "gable" if (rect_ratio >= 0.76 and len(poly) <= 5 and hseed % 3 != 0) else "hip"
                rh = max(eh + 2.2, min(eh + 4.4, max(rh, eh + 2.4)))
        elif eh >= 7.5 and area >= 80.0:
            kind = "postwar_1950s"
            eh = max(8.2, min(16.5, eh))
            if (rh - eh) >= 1.1 and b["r_style"] == 8:
                roof_type = "hip" if len(poly) > 4 else "gable"
                rh = max(eh + 2.2, min(eh + 3.9, rh))
            else:
                roof_type = "flat"
                rh = eh + 0.40
        else:
            kind = "courtyard_wing" if b["d_road"] > 22.0 else "townhouse_mid"
            eh = max(4.2, min(11.0, eh))
            if (rh - eh) >= 0.9:
                roof_type = "gable" if (rect_ratio >= 0.80 and len(poly) <= 5) else "hip"
                rh = max(eh + 1.9, min(eh + 3.8, rh))
            else:
                roof_type = "flat"
                rh = eh + 0.35

        has_retail = (
            (kind in ("gruenderzeit_block", "postwar_1950s") and (b["on_boulevard"] or b["d_road"] <= 20.0) and (hseed % 10) < 7)
            or (kind == "vellmar_mixed_strip" and (b["on_boulevard"] or b["d_road"] <= 22.0) and (hseed % 10) < 7)
            or (kind == "uni_campus_brick_glass" and b["d_road"] <= 24.0 and (hseed % 3 == 0))
        )

        # Authentic regional material palette
        if kind == "courtyard_garage":
            wall_mat = "brick_nord" if (hseed % 2 == 0) else "stucco_cream"
            plinth_mat = "concrete_plinth"
            roof_mat = "concrete_plinth"
        elif kind == "uni_campus_brick_glass":
            # Iconic Universitaet Kassel Campus red Klinker brick + architectural concrete plinth & anthracite metal!
            wall_mat = "uni_klinker" if (hseed % 4 != 0) else "concrete_plinth"
            plinth_mat = "concrete_plinth" if wall_mat == "uni_klinker" else "uni_klinker"
            roof_mat = "anthracite_metal"
        elif kind == "workshop_hall":
            wall_mat = ["brick_nord", "concrete_plinth", "stucco_grey", "uni_klinker"][hseed % 4]
            plinth_mat = "concrete_plinth"
            roof_mat = "anthracite_metal" if roof_type == "flat" else "slate_roof"
        elif kind == "gruenderzeit_block":
            wall_mat = [
                "brick_nord", "sandstone_warm", "stucco_ochre", "stucco_cream",
                "stucco_rose", "uni_klinker", "stucco_sage", "sandstone_warm",
            ][hseed % 8]
            plinth_mat = "sandstone_rustic" if (hseed % 3 != 0) else "sandstone_warm"
            roof_mat = "slate_roof" if (roof_type == "mansard" or hseed % 3 != 0) else "clay_roof"
        elif kind == "vellmar_mixed_strip":
            wall_mat = ["stucco_cream", "stucco_white", "stucco_ochre", "brick_nord", "stucco_sage"][hseed % 5]
            plinth_mat = "granite_plinth" if (hseed % 2 == 0) else "sandstone_rustic"
            roof_mat = "clay_roof" if roof_type != "flat" else "concrete_plinth"
        elif kind == "hessian_pitched_house":
            wall_mat = ["stucco_white", "stucco_cream", "stucco_ochre", "stucco_sage", "stucco_rose", "stucco_grey"][hseed % 6]
            plinth_mat = "sandstone_rustic" if (hseed % 2 == 0) else "concrete_plinth"
            roof_mat = "clay_roof" if (hseed % 4 != 0) else "slate_roof"
        elif kind == "postwar_1950s":
            wall_mat = ["stucco_cream", "stucco_grey", "stucco_ochre", "stucco_white", "stucco_sage"][hseed % 5]
            plinth_mat = "granite_plinth" if (hseed % 2 == 0) else "concrete_plinth"
            roof_mat = "clay_roof" if roof_type != "flat" else "concrete_plinth"
        else:
            wall_mat = ["stucco_cream", "stucco_ochre", "brick_nord", "stucco_white"][hseed % 4]
            plinth_mat = "sandstone_rustic" if kind == "townhouse_mid" else "concrete_plinth"
            roof_mat = "clay_roof" if roof_type != "flat" else "concrete_plinth"

        # Classify every polygon edge (party_wall / street_front / courtyard)
        edge_roles = []
        n_v = len(poly)
        for ei in range(n_v):
            p0 = poly[ei]
            p1 = poly[(ei + 1) % n_v]
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            elen = math.hypot(dx, dz)
            if elen < 0.4:
                edge_roles.append("short")
                continue
            n_wx, n_wz = -dz / elen, dx / elen
            mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
            px1, pz1 = mx + n_wx * 1.3, mz + n_wz * 1.3
            ix1 = int(math.floor((px1 - gx0) / step))
            iz1 = int(math.floor((pz1 - gz0) / step))
            is_party = False
            if 0 <= ix1 < nx and 0 <= iz1 < nz and all_bldg_raw[iz1, ix1]:
                px0, pz0 = mx + n_wx * 0.7, mz + n_wz * 0.7
                if not point_in_poly_xz(px0, pz0, poly):
                    is_party = True
            if is_party:
                edge_roles.append("party_wall")
                continue

            hits_road = False
            for dist_s in (3.0, 6.0, 9.5, 13.0, 17.0, 21.0):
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

        garage_door_edge = -1
        if kind == "courtyard_garage":
            best_e, best_s = -1, -1.0
            for ei in range(n_v):
                if edge_roles[ei] in ("party_wall", "short"):
                    continue
                p0, p1 = poly[ei], poly[(ei + 1) % n_v]
                el = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                if el < 2.6:
                    continue
                sc = el + (4.5 if edge_roles[ei] == "courtyard" else 1.0)
                if sc > best_s:
                    best_s = sc
                    best_e = ei
            garage_door_edge = best_e

        b["kind"] = kind
        b["eave_h"] = round(eh, 2)
        b["ridge_h"] = round(rh, 2)
        b["roof_type"] = roof_type
        b["wall_mat"] = wall_mat
        b["plinth_mat"] = plinth_mat
        b["roof_mat"] = roof_mat
        b["has_retail"] = bool(has_retail)
        b["edge_roles"] = edge_roles
        b["garage_door_edge"] = garage_door_edge
        b["seed"] = hseed
        b["poly_gnd_y"] = [round(fsb.hgt_at(p[0], p[1]), 3) for p in poly]

    # =========================================================================
    # SYNTHESIZE 100% 0-ROAD-COVERING INNENHOEFE, REIHENGARAGEN & COURTYARDS!
    # =========================================================================
    court_used = court_blocked.copy()
    courtyard_pads = []
    parking_courts = []
    walkways = []
    brick_walls = []
    planters = []
    court_props = []
    synth_garages = []

    def sample_poly_heights(poly_xz, dz=0.035):
        return [round(fsb.hgt_at(p[0], p[1]) + dz, 3) for p in poly_xz]

    # Pass A: Aprons in front of EVERY extracted real courtyard_garage!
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
        for depth in (5.2, 4.0, 3.0):
            ap_cx = mx + nx_w * (0.35 + depth * 0.5)
            ap_cz = mz + nz_w * (0.35 + depth * 0.5)
            hu = min(elen * 0.52, elen * 0.5 + 0.6)
            hv = depth * 0.5
            if rect_is_clear(ap_cx, ap_cz, ux, uz, nx_w, nz_w, hu, hv, court_blocked, gx0, gz0, step, nx, nz):
                c_poly = rect_corners_xz(ap_cx, ap_cz, ux, uz, nx_w, nz_w, hu, hv)
                if verify_poly_zero_hits(c_poly, live_transport_raw, gx0, gz0, step, nx, nz) == 0:
                    courtyard_pads.append({
                        "poly": c_poly,
                        "ys": sample_poly_heights(c_poly, 0.035),
                        "mat": "courtyard_asphalt" if depth >= 4.0 else "courtyard_pavers",
                        "kind": "garage_apron",
                    })
                    mark_rect_on_grid(court_used, ap_cx, ap_cz, ux, uz, nx_w, nz_w, hu, hv, gx0, gz0, step, nx, nz, True)
                    break

    # Pass B: Real Innenhof courtyards, inward-facing Reihengaragen, parking bays, bike racks & Muellboxen!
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
                if el >= 5.2:
                    c_edges.append((el, ei, p0, p1))
        c_edges.sort(key=lambda x: -x[0])

        did_court = False
        for el, ei, p0, p1 in c_edges[:2]:
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            ux, uz = dx / el, dz / el
            nx_w, nz_w = -dz / el, dx / el
            mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])

            # 1. Rear courtyard pedestrian walkway beside building wall
            wk_cx = mx + nx_w * 1.15
            wk_cz = mz + nz_w * 1.15
            wk_hu = min(el * 0.44, 9.5)
            wk_hv = 0.78
            if rect_is_clear(wk_cx, wk_cz, ux, uz, nx_w, nz_w, wk_hu, wk_hv, walk_blocked, gx0, gz0, step, nx, nz):
                w_poly = rect_corners_xz(wk_cx, wk_cz, ux, uz, nx_w, nz_w, wk_hu, wk_hv)
                if verify_poly_zero_hits(w_poly, live_transport_raw, gx0, gz0, step, nx, nz) == 0:
                    walkways.append({
                        "poly": w_poly,
                        "ys": sample_poly_heights(w_poly, 0.045),
                        "mat": "courtyard_pavers",
                    })
                    mark_rect_on_grid(walk_blocked, wk_cx, wk_cz, ux, uz, nx_w, nz_w, wk_hu, wk_hv, gx0, gz0, step, nx, nz, True)

            # 2. Paved Innenhof court (cobble, pavers, or campus/workshop asphalt)
            if not did_court:
                placed_pad = None
                for pad_w, pad_d in [
                    (min(el * 0.90, 22.0), 12.5),
                    (min(el * 0.86, 18.0), 9.5),
                    (min(el * 0.82, 14.0), 7.0),
                    (min(el * 0.78, 10.5), 5.2),
                ]:
                    if pad_w < 5.0:
                        continue
                    for off_d in (2.1, 3.2):
                        pcx = mx + nx_w * (off_d + pad_d * 0.5)
                        pcz = mz + nz_w * (off_d + pad_d * 0.5)
                        if rect_is_clear(pcx, pcz, ux, uz, nx_w, nz_w, pad_w * 0.5, pad_d * 0.5, court_used, gx0, gz0, step, nx, nz):
                            c_poly = rect_corners_xz(pcx, pcz, ux, uz, nx_w, nz_w, pad_w * 0.5, pad_d * 0.5)
                            if verify_poly_zero_hits(c_poly, live_transport_raw, gx0, gz0, step, nx, nz) != 0:
                                continue
                            if b["kind"] == "uni_campus_brick_glass":
                                pmat = "courtyard_pavers"
                            elif b["kind"] == "workshop_hall":
                                pmat = "courtyard_asphalt"
                            elif b["kind"] == "gruenderzeit_block" and seed % 3 != 0:
                                pmat = "courtyard_cobble"
                            else:
                                pmat = "courtyard_pavers"
                            courtyard_pads.append({
                                "poly": c_poly,
                                "ys": sample_poly_heights(c_poly, 0.032),
                                "mat": pmat,
                                "kind": "innenhof_court",
                            })
                            mark_rect_on_grid(court_used, pcx, pcz, ux, uz, nx_w, nz_w, pad_w * 0.5, pad_d * 0.5, gx0, gz0, step, nx, nz, True)
                            placed_pad = (pcx, pcz, ux, uz, nx_w, nz_w, pad_w, pad_d)
                            did_court = True
                            break
                    if did_court:
                        break

                if placed_pad is not None:
                    pcx, pcz, ux, uz, nx_w, nz_w, pad_w, pad_d = placed_pad

                    # 2a. Courtyard parking bays
                    if pad_w >= 7.5 and pad_d >= 6.8:
                        n_stalls = min(6, max(2, int((pad_w - 1.2) // 2.55)))
                        bay_w = n_stalls * 2.50
                        bay_d = 4.85
                        bcx = pcx + nx_w * (pad_d * 0.5 - bay_d * 0.5 - 0.35)
                        bcz = pcz + nz_w * (pad_d * 0.5 - bay_d * 0.5 - 0.35)
                        b_poly = rect_corners_xz(bcx, bcz, ux, uz, nx_w, nz_w, bay_w * 0.5, bay_d * 0.5)
                        if verify_poly_zero_hits(b_poly, live_transport_raw, gx0, gz0, step, nx, nz) == 0:
                            parking_courts.append({
                                "cx": round(bcx, 2), "cz": round(bcz, 2),
                                "ux": round(ux, 4), "uz": round(uz, 4),
                                "vx": round(nx_w, 4), "vz": round(nz_w, 4),
                                "n_stalls": n_stalls,
                                "stall_w": 2.50, "stall_d": bay_d,
                                "gnd_y": round(fsb.hgt_at(bcx, bcz), 3),
                                "poly": b_poly,
                            })

                    # 2b. Inward-facing Reihengaragen row at far edge or side of Innenhof (doors strictly facing INWARD!)
                    gar_freq = (seed % 2 == 0) if profile in ("harleshausen_residential", "vellmar_town_center", "nordstadt_gruenderzeit") else (seed % 3 == 0)
                    if pad_w >= 8.5 and pad_d >= 7.0 and gar_freq:
                        n_gbays = 4 if pad_w >= 15.0 else (3 if pad_w >= 11.5 else 2)
                        gw = n_gbays * 2.95 + 0.4
                        gd = 5.0
                        # Candidate 1: far edge behind pad facing back into courtyard (-nx_w)
                        # Candidate 2: lateral edge beside pad facing across courtyard (-ux or +ux)
                        gar_cands = [
                            (pcx + nx_w * (pad_d * 0.5 + gd * 0.5 + 0.35), pcz + nz_w * (pad_d * 0.5 + gd * 0.5 + 0.35),
                             ux, uz, -nx_w, -nz_w, gw, gd, n_gbays),
                            (pcx + ux * (pad_w * 0.5 + gd * 0.5 + 0.35), pcz + uz * (pad_w * 0.5 + gd * 0.5 + 0.35),
                             nx_w, nz_w, -ux, -uz, min(pad_d - 0.5, 2 * 2.95 + 0.4), gd, 2),
                        ]
                        for gcx, gcz, gux, guz, gvx, gvz, gl, gw_d, nb in gar_cands:
                            if gl < 6.0:
                                continue
                            if rect_is_clear(gcx, gcz, gux, guz, gvx, gvz, gl * 0.5 + 0.35, gw_d * 0.5 + 0.35, court_used, gx0, gz0, step, nx, nz):
                                g_poly = rect_corners_xz(gcx, gcz, gux, guz, gvx, gvz, gl * 0.5, gw_d * 0.5)
                                if verify_poly_zero_hits(g_poly, live_transport_raw, gx0, gz0, step, nx, nz) == 0:
                                    synth_garages.append({
                                        "cx": round(gcx, 2), "cz": round(gcz, 2),
                                        "ux": round(gux, 4), "uz": round(guz, 4),
                                        "vx": round(gvx, 4), "vz": round(gvz, 4),  # door strictly faces INWARD into courtyard!
                                        "len": round(gl, 2), "wid": round(gw_d, 2),
                                        "n_bays": nb,
                                        "gnd_y": round(min(fsb.hgt_at(p[0], p[1]) for p in g_poly), 3),
                                        "mat": "brick_nord" if (seed % 2 == 0) else "stucco_cream",
                                        "poly": g_poly,
                                    })
                                    mark_rect_on_grid(court_used, gcx, gcz, gux, guz, gvx, gvz, gl * 0.5 + 0.35, gw_d * 0.5 + 0.35, gx0, gz0, step, nx, nz, True)
                                    break

                    # 2c. Low Hessian brick/sandstone courtyard wall along lateral edge
                    w_side = 1.0 if (seed % 2 == 0) else -1.0
                    w_len = min(pad_d * 0.80, 10.0)
                    wcx = pcx + ux * (w_side * (pad_w * 0.5 - 0.25))
                    wcz = pcz + uz * (w_side * (pad_w * 0.5 - 0.25))
                    p_a = (wcx - nx_w * w_len * 0.5, wcz - nz_w * w_len * 0.5)
                    p_b = (wcx + nx_w * w_len * 0.5, wcz + nz_w * w_len * 0.5)
                    brick_walls.append({
                        "a": [round(p_a[0], 2), round(p_a[1], 2), round(fsb.hgt_at(p_a[0], p_a[1]), 3)],
                        "b": [round(p_b[0], 2), round(p_b[1], 2), round(fsb.hgt_at(p_b[0], p_b[1]), 3)],
                        "h": 1.18,
                        "mat": "uni_klinker" if b["kind"] == "uni_campus_brick_glass" else ("brick_nord" if seed % 3 != 0 else "sandstone_rustic"),
                    })

                    # 2d. Raised architectural courtyard planters (soil & granite coping, 0 baked trees!)
                    pl_x = pcx - ux * (w_side * (pad_w * 0.34)) - nx_w * (pad_d * 0.32)
                    pl_z = pcz - uz * (w_side * (pad_w * 0.34)) - nz_w * (pad_d * 0.32)
                    planters.append({
                        "cx": round(pl_x, 2), "cz": round(pl_z, 2),
                        "ux": round(ux, 4), "uz": round(uz, 4),
                        "vx": round(nx_w, 4), "vz": round(nz_w, 4),
                        "len": round(min(3.4, pad_w * 0.25), 2),
                        "wid": 1.35,
                        "gnd_y": round(fsb.hgt_at(pl_x, pl_z), 3),
                        "mat": "uni_klinker" if b["kind"] in ("uni_campus_brick_glass", "gruenderzeit_block") else "concrete_plinth",
                    })

                    # 2e. Courtyard props: bench + bike rack + Muellboxen waste-bin enclosures!
                    bx_p = pcx + ux * (w_side * (pad_w * 0.22)) - nx_w * (pad_d * 0.34)
                    bz_p = pcz + uz * (w_side * (pad_w * 0.22)) - nz_w * (pad_d * 0.34)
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
                    if pad_w >= 8.5:
                        mb_x = pcx - ux * (w_side * (pad_w * 0.14)) - nx_w * (pad_d * 0.36)
                        mb_z = pcz - uz * (w_side * (pad_w * 0.14)) - nz_w * (pad_d * 0.36)
                        court_props.append({
                            "kind": "muellbox",
                            "cx": round(mb_x, 2), "cz": round(mb_z, 2),
                            "ux": round(ux, 4), "uz": round(uz, 4),
                            "gnd_y": round(fsb.hgt_at(mb_x, mb_z), 3),
                        })

    masks = build_surgical_masks(selected, excl_boxes, pad=1.2, max_span=65.0)

    # STRICT programmatic verification: road_hits == 0 across EVERY pad, walkway, parking court & synthetic garage!
    road_hits = 0
    for item in courtyard_pads + walkways + parking_courts + synth_garages:
        if "poly" in item:
            road_hits += verify_poly_zero_hits(item["poly"], live_transport_raw, gx0, gz0, step, nx, nz)
    assert road_hits == 0, f"{sid}: live road/sidewalk/tram hits detected ({road_hits})!"

    # Save diagnostic top-down map PNG!
    img = Image.new("RGB", (nx, nz), (28, 32, 30))
    pxs = img.load()
    for iz in range(nz):
        for ix in range(nx):
            if road_raw[iz, ix]:
                pxs[ix, iz] = (72, 74, 80)
            elif sidewalk_raw[iz, ix]:
                pxs[ix, iz] = (118, 118, 122)
            if rail_raw[iz, ix]:
                pxs[ix, iz] = (180, 145, 45)
            if excl_grid[iz, ix]:
                pxs[ix, iz] = (95, 32, 32)
    dr = ImageDraw.Draw(img)
    for pad in courtyard_pads:
        pts = [((p[0] - gx0) / step, (p[1] - gz0) / step) for p in pad["poly"]]
        dr.polygon(pts, fill=(175, 165, 130), outline=(215, 200, 155))
    for wk in walkways:
        pts = [((p[0] - gx0) / step, (p[1] - gz0) / step) for p in wk["poly"]]
        dr.polygon(pts, fill=(145, 155, 165))
    for sg in synth_garages:
        pts = [((p[0] - gx0) / step, (p[1] - gz0) / step) for p in sg["poly"]]
        dr.polygon(pts, fill=(170, 90, 90), outline=(245, 220, 220))
    for pk in parking_courts:
        pts = [((p[0] - gx0) / step, (p[1] - gz0) / step) for p in pk["poly"]]
        dr.polygon(pts, outline=(245, 245, 245))
    for b in selected:
        pts = [((p[0] - gx0) / step, (p[1] - gz0) / step) for p in b["poly"]]
        col_map = {
            "uni_campus_brick_glass": (195, 65, 55),
            "gruenderzeit_block": (215, 130, 75),
            "postwar_1950s": (195, 175, 110),
            "workshop_hall": (105, 145, 195),
            "hessian_pitched_house": (135, 185, 120),
            "vellmar_mixed_strip": (175, 145, 205),
            "courtyard_garage": (145, 110, 145),
        }
        dr.polygon(pts, fill=col_map.get(b["kind"], (165, 145, 125)), outline=(240, 235, 225))
    img.save(os.path.join(DIAG_DIR, f"{sid}.png"))

    n_garages = sum(1 for b in selected if b["kind"] == "courtyard_garage") + len(synth_garages)
    n_stalls = sum(pk["n_stalls"] for pk in parking_courts)
    n_uni = sum(1 for b in selected if b["kind"] == "uni_campus_brick_glass")
    n_gz = sum(1 for b in selected if b["kind"] == "gruenderzeit_block")
    n_hess = sum(1 for b in selected if b["kind"] == "hessian_pitched_house")
    n_ws = sum(1 for b in selected if b["kind"] == "workshop_hall")
    n_vm = sum(1 for b in selected if b["kind"] == "vellmar_mixed_strip")
    print(
        f"  -> {len(selected):3d} bldgs (uni={n_uni}, gz={n_gz}, ws={n_ws}, hess={n_hess}, vm={n_vm}, gar={n_garages}) | "
        f"{len(courtyard_pads)} pads, {len(parking_courts)} pk({n_stalls} stalls), {len(synth_garages)} synth_gar, "
        f"{len(walkways)} walks, {len(brick_walls)} walls, {len(planters)} planters, {len(court_props)} props | "
        f"masks={len(masks)} | road_hits={road_hits}",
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
        "brick_walls": brick_walls,
        "planters": planters,
        "court_props": court_props,
        "synth_garages": synth_garages,
        "masks": masks,
        "stats": {
            "n_buildings": len(selected),
            "n_uni_campus": n_uni,
            "n_gruenderzeit": n_gz,
            "n_workshops": n_ws,
            "n_hessian_houses": n_hess,
            "n_vellmar_strips": n_vm,
            "n_real_garages": sum(1 for b in selected if b["kind"] == "courtyard_garage"),
            "n_synth_garages": len(synth_garages),
            "n_courtyard_pads": len(courtyard_pads),
            "n_parking_courts": len(parking_courts),
            "n_parking_stalls": n_stalls,
            "n_walkways": len(walkways),
            "n_brick_walls": len(brick_walls),
            "n_planters": len(planters),
            "n_props": len(court_props),
            "road_hits": road_hits,
        },
    }


def main():
    excl_boxes = load_existing_exclusion_boxes()
    all_addrs = load_zone_e_addresses()
    print(f"Loaded {len(excl_boxes)} existing landmark exclusion guards and {len(all_addrs)} Zone E addresses.", flush=True)

    # Verify the 5 sectors are mutually disjoint
    for i in range(len(SECTORS)):
        ax0, ax1, az0, az1 = SECTORS[i]["bbox"]
        for j in range(i + 1, len(SECTORS)):
            bx0, bx1, bz0, bz1 = SECTORS[j]["bbox"]
            assert not (ax0 <= bx1 and ax1 >= bx0 and az0 <= bz1 and az1 >= bz0), (
                f"Overlapping sector bboxes: {SECTORS[i]['id']} vs {SECTORS[j]['id']}"
            )

    out = {"sectors": []}
    for sec in SECTORS:
        out["sectors"].append(process_sector(sec, excl_boxes, all_addrs))

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f)

    tot_b = sum(s["stats"]["n_buildings"] + s["stats"]["n_synth_garages"] for s in out["sectors"])
    tot_c = sum(s["stats"]["n_courtyard_pads"] for s in out["sectors"])
    tot_p = sum(s["stats"]["n_parking_stalls"] for s in out["sectors"])
    print(
        f"\nDONE! Saved {OUT_JSON} ({os.path.getsize(OUT_JSON)//1024} KiB): "
        f"{len(out['sectors'])} sectors, {tot_b} total buildings/garages, "
        f"{tot_c} paved Innenhof courts, {tot_p} parking stalls, 0 road hits!",
        flush=True,
    )


if __name__ == "__main__":
    main()
