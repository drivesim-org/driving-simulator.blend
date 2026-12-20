#!/usr/bin/env python3
"""Cycle 3 final precompute for KS-055: fixes all data defects and writes ks055_cycle3_run.json.

Fixes vs previous ks055_cycle3_final.json:
- 6 disjoint boxes, sidewalks clipped/trimmed in-box, deduped, Mombach/Wolfhager extensions added
- center_w car relocated (collision-box 3x3 off asphalt), all cars/bikes revalidated vs sidewalks/hedges/platform
- north-east park connector + lawns metadata (lawn conform mesh built in builder), benches/flowers grounded
- platform stations with asphalt-clipped slab half-widths + raised terrain-following top_y
- platform shelters/benches/bins/NVV totems candidate spots on both hub platforms
- mast pairs clear of asphalt/platforms/buildings (center_w reworked)
- zebras split into center_w/center_e
"""
import json
import math
import os
import sys

SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-055"
BT = "/home/user/Projects/drivesim/driving-simulator.blend/models"
for p in (os.path.join(BT, "kassel_v400", "tools"), os.path.join(BT, "baunatal_redzone_v300"), os.path.join(BT, "baunatal_v300")):
    if p not in sys.path:
        sys.path.insert(0, p)
BUILD = os.path.join(SDIR, "build")
if BUILD not in sys.path:
    sys.path.insert(0, BUILD)

from baunatal_core_fsb_utils import FSBSurfaceSampler
from mapkit.terrain_math import is_asphalt, sample_ground_y, footprint_min_ground_y
import kassel_builder_kit as kbk
import prep_ks055_cycle3 as PC
import prep_ks055_final as PF

BOXES = {
    "west": (6000.0, 6256.0, -7860.0, -7480.0),
    "center_w": (6256.0, 6344.0, -7860.0, -7480.0),
    "center_e": (6344.0, 6472.0, -7860.0, -7480.0),
    "east": (6472.0, 6700.0, -7860.0, -7480.0),
    "mid": (6000.0, 6700.0, -8062.0, -7860.0),
    "south": (6000.0, 6700.0, -8400.0, -8062.0),
}


def box_key(x, z):
    if z >= -7860.0:
        if x < 6256.0:
            return "west"
        if x < 6344.0:
            return "center_w"
        if x < 6472.0:
            return "center_e"
        return "east"
    return "mid" if z >= -8062.0 else "south"


def dist_pt_seg(px, pz, ax, az, bx, bz):
    vx, vz = bx - ax, bz - az
    L2 = vx * vx + vz * vz
    if L2 < 1e-12:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * vx + (pz - az) * vz) / L2))
    return math.hypot(px - (ax + vx * t), pz - (az + vz * t))


def main():
    tiles = PF.load_tiles()
    fsb = FSBSurfaceSampler(tiles, 6350.0, -7940.0, roi=(5980.0, 6720.0, -8420.0, -7460.0), cell_size=4.0)
    PF.FSB = fsb
    D3 = json.load(open(os.path.join(BUILD, "ks055_cycle3_data.json")))
    c2 = json.load(open(os.path.join(BUILD, "ks055_cycle2_data.json")))
    tl = json.load(open(os.path.join(BUILD, "ks055_cycle2_trees_lamps.json")))
    fj = json.load(open(os.path.join(BUILD, "fsb_sector.json")))
    prev = json.load(open(os.path.join(BUILD, "ks055_cycle3_final.json")))
    gt = kbk.load_sector_gt("KS-055")
    blds = [(b["polygon_world"], min(p[0] for p in b["polygon_world"]), max(p[0] for p in b["polygon_world"]),
             min(p[1] for p in b["polygon_world"]), max(p[1] for p in b["polygon_world"]))
            for b in gt["buildings"] if len(b.get("polygon_world") or []) >= 3]
    PC._populate_bld_grid(blds)

    def clear_asph(x, z, pad=0.15):
        return all(not is_asphalt(fsb, x + ox, z + oz) for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad)))

    # ================================================================
    # 1. Sidewalks
    # ================================================================
    print("=== 1. Sidewalks ===")
    all_runs = []

    def add_run(pts, side, width, gutter, src):
        pts = [tuple(p) for p in pts]
        side, width, gutter = int(side), float(width), float(gutter)
        # split by box_key at box boundary
        segs = []
        curk = None
        cur = []
        for p in pts:
            k = box_key(p[0], p[1])
            if k != curk:
                if len(cur) >= 6:
                    segs.append((curk, cur))
                curk = k
                cur = [p]
            else:
                cur.append(p)
        if len(cur) >= 6:
            segs.append((curk, cur))
        for k, seg in segs:
            bx = BOXES[k]
            # trim until ribbon fits in box with margin 0.14
            def okpt(p):
                e = 0.16 + width + max(gutter, 0.0) + 0.10
                return bx[0] + e <= p[0] <= bx[1] - e and bx[2] + e <= p[1] <= bx[3] - e
            while len(seg) >= 6 and not all(okpt(p) for p in seg):
                if not okpt(seg[0]):
                    seg = seg[1:]
                elif not okpt(seg[-1]):
                    seg = seg[:-1]
                else:
                    seg = seg[1:-1]
            if len(seg) < 6:
                continue
            # resample & validate box + asphalt along ribbon band
            for step in (2.4, 2.0, 1.6):
                rs = PF.resample(seg, step)
                if len(rs) < 6:
                    continue
                if not all(okpt(p) for p in rs):
                    continue
                if not PF.ribbon_in_box(rs, side, width, gutter, bx, 0.06):
                    continue
                nr = PF.polyline_normals(rs)
                sgn = 1.0 if side >= 0 else -1.0
                max_off = 0.16 + width + max(gutter, 0.0) + 0.02
                ok = True
                for i in range(len(rs) - 1):
                    ax, az = rs[i]
                    bx2, bz2 = rs[i + 1]
                    L = math.hypot(bx2 - ax, bz2 - az)
                    ns = max(1, int(math.ceil(L / 0.6)))
                    for q in range(ns + 1):
                        t = q / float(ns)
                        px = ax + (bx2 - ax) * t
                        pz = az + (bz2 - az) * t
                        nx = (nr[i][0] * (1 - t) + nr[i + 1][0] * t) * sgn
                        nz = (nr[i][1] * (1 - t) + nr[i + 1][1] * t) * sgn
                        for dd in (-0.02, 0.08, 0.16, 0.16 + width * 0.5, 0.16 + width, max_off):
                            if is_asphalt(fsb, px + nx * dd, pz + nz * dd):
                                ok = False
                                break
                        if not ok:
                            break
                    if not ok:
                        break
                if not ok:
                    continue
                L = sum(math.hypot(rs[j + 1][0] - rs[j][0], rs[j + 1][1] - rs[j][1]) for j in range(len(rs) - 1))
                if L < 8.0:
                    continue
                all_runs.append({
                    "pts": [[round(p[0], 2), round(p[1], 2)] for p in rs],
                    "side": side, "width": round(width, 2), "gutter": round(gutter, 2),
                    "L": round(L, 1), "box": k, "src": src,
                })
                break

    # existing runs from previous data (skip duplicate mid[6] & OOB mid[13] handled by splitting)
    for k, runs in prev["sidewalks"].items():
        for ri, r in enumerate(runs):
            src = r.get("src", f"{k}[{ri}]")
            if src in ("mid[6]"):
                continue
            if src == "edge116550":
                # split into east + mid; handled by rebuild below from edge116550
                continue
            pts = r["pts"]
            if src == "mid[6]":
                continue
            if r["box"] != k:
                key = box_key(*pts[len(pts) // 2])
                add_run(pts, r["side"], r["width"], r["gutter"], src)
            elif src.startswith("east[1]"):
                # densify smooth east[1] (already smoothed; re-add dense)
                add_run(pts, r["side"], r["width"], r["gutter"], src + "_sm")
            else:
                add_run(pts, r["side"], r["width"], r["gutter"], src)

    # new validated runs from road edges (Mombach north / Wolfhager / Mombach east)
    ed = {rd["edge_id"]: rd for rd in fj["road_edges"]}
    new_edges = {
        62887: (-1.0, 1.0),
        62886: (-1.0, 1.0),
        62885: (-1.0, 1.0),
        69283: (-1.0, 1.0),
        15167: (-1.0, 1.0),
        114569: (-1.0, 1.0),
        116550: (-1.0, 1.0),
        72703: (-1.0, 1.0),
        72704: (-1.0, 1.0),
        36070: (-1.0, 1.0),
        62931: (-1.0, 1.0),
        111533: (-1.0, 1.0),
        111534: (-1.0, 1.0),
        20750: (-1.0, 1.0),
        105144: (-1.0, 1.0),
        15166: (-1.0, 1.0),
    }
    for eid, sides in new_edges.items():
        rd = ed.get(eid)
        if not rd:
            continue
        road_pts = [(p[0], p[2]) for p in rd["pts"]]
        rruns = PF.build_run_relaxed(fsb, road_pts, lambda x, z, m: PC._near_building(x, z, blds, margin=m))
        for r in rruns:
            if r["side"] not in sides:
                continue
            # densify if curved (east[1]-like road 116550/72703 are curvy)
            pts = [tuple(p) for p in r["pts"]]
            if eid in (116550,):
                pts = [tuple(p) for p in PC._arclen_resample(pts, 1.5)]
            add_run(pts, r["side"], r["width"], r["gutter"], f"edge{eid}s{int(r['side'])}")

    # final dedupe/cleanup: same box runs close/overlapping
    kept = []
    for r in all_runs:
        pts = r["pts"]
        dup = False
        for q in kept:
            if q["box"] != r["box"]:
                continue
            if q["side"] != r["side"]:
                continue
            # sample min distance between polylines
            md = 1e9
            for a in pts[::max(1, len(pts) // 12)]:
                for b in q["pts"][::max(1, len(q["pts"]) // 12)]:
                    md = min(md, math.hypot(a[0] - b[0], a[1] - b[1]))
            if md < 1.3:
                # keep longer
                if r["L"] > q["L"] + 2.0:
                    kept.remove(q)
                    break
                dup = True
                break
        if not dup:
            kept.append(r)
    sw_by_box = {k: [] for k in BOXES}
    for r in kept:
        sw_by_box[r["box"]].append(r)
    for k in BOXES:
        print(f"  {k}: {len(sw_by_box[k])} runs, L={sum(r['L'] for r in sw_by_box[k]):.0f}m, pts={sum(len(r['pts']) for r in sw_by_box[k])}")
        for r in sw_by_box[k]:
            print(f"    {r['src']:18s} L={r['L']:5.1f} side={r['side']:2d} w={r['width']:.2f} n={len(r['pts']):2d}")

    # clean tree xz list for avoidance
    all_trees_raw = [t for k in prev["trees"] for t in prev["trees"][k]]
    tree_xz = [(float(t["x"]), float(t["z"])) for t in all_trees_raw]

    # ---- fast sidewalk ribbon spatial index (coverage grid 1m + edge sample grid 4m) ----
    _sw_cov = set()
    _sw_edge_grid = {}
    for _r in kept:
        _pts = [(p[0], p[1]) for p in _r["pts"]]
        _nr = PF.polyline_normals(_pts)
        _sgn = 1.0 if _r["side"] >= 0 else -1.0
        _off = 0.16 + _r["width"] + max(_r["gutter"], 0.0)
        _outer = [(_pts[i][0] + _nr[i][0] * _sgn * _off, _pts[i][1] + _nr[i][1] * _sgn * _off) for i in range(len(_pts))]
        # sample edges
        for _a, _b in zip(_pts, _pts[1:]):
            _L = math.hypot(_b[0] - _a[0], _b[1] - _a[1])
            _n = max(1, int(math.ceil(_L / 0.6)))
            for _k in range(_n + 1):
                _t = _k / float(_n)
                _qx, _qz = _a[0] + (_b[0] - _a[0]) * _t, _a[1] + (_b[1] - _a[1]) * _t
                _gx, _gz = int(math.floor(_qx / 4.0)), int(math.floor(_qz / 4.0))
                _sw_edge_grid.setdefault((_gx, _gz), []).append((_qx, _qz))
        for _a, _b in zip(_outer, _outer[1:]):
            _L = math.hypot(_b[0] - _a[0], _b[1] - _a[1])
            _n = max(1, int(math.ceil(_L / 0.6)))
            for _k in range(_n + 1):
                _t = _k / float(_n)
                _qx, _qz = _a[0] + (_b[0] - _a[0]) * _t, _a[1] + (_b[1] - _a[1]) * _t
                _gx, _gz = int(math.floor(_qx / 4.0)), int(math.floor(_qz / 4.0))
                _sw_edge_grid.setdefault((_gx, _gz), []).append((_qx, _qz))
        # coverage rasterization (1m cells) between inner (slightly inset) and outer
        for _i in range(len(_pts) - 1):
            _a, _b = _pts[_i], _pts[_i + 1]
            _oa, _ob = _outer[_i], _outer[_i + 1]
            _n = max(1, int(math.ceil(max(_off, math.hypot(_b[0] - _a[0], _b[1] - _a[1])) / 0.45)))
            for _iu in range(_n + 1):
                _u = _iu / float(_n)
                _ax = _a[0] + (_b[0] - _a[0]) * _u
                _az = _a[1] + (_b[1] - _a[1]) * _u
                _ox = _oa[0] + (_ob[0] - _oa[0]) * _u
                _oz = _oa[1] + (_ob[1] - _oa[1]) * _u
                _nv = max(1, int(math.ceil(_off / 0.4)))
                for _iv in range(_nv + 1):
                    _v = _iv / float(_nv)
                    _qx = _ax + (_ox - _ax) * _v
                    _qz = _az + (_oz - _az) * _v
                    _sw_cov.add((int(math.floor(_qx)), int(math.floor(_qz))))

    def near_sidewalk_ribbon(x, z, margin=0.0, interior=True):
        """Returns (inside_ribbon, min_distance_to_ribbon_band) using fast spatial index."""
        inside = (int(math.floor(x)), int(math.floor(z))) in _sw_cov
        if inside:
            return True, 0.0
        gx, gz = int(math.floor(x / 4.0)), int(math.floor(z / 4.0))
        best = 1e9
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                lst = _sw_edge_grid.get((gx + dx, gz + dz))
                if not lst:
                    continue
                for px, pz in lst:
                    d = math.hypot(x - px, z - pz)
                    if d < best:
                        best = d
        return False, best

    # ================================================================
    # 2. Trees & Lamps
    # ================================================================
    print("=== 2. Trees & Lamps ===")
    glb2sp = {"tree_linden_lod1.glb": "linden", "tree_oak_lod1.glb": "oak", "tree_birch_lod1.glb": "birch", "tree_conifer_lod1.glb": "conifer"}
    trees_by_box = {k: [] for k in BOXES}
    for t in all_trees_raw:
        k = box_key(float(t["x"]), float(t["z"]))
        glb = str(t.get("glb") or "tree_linden_lod1.glb")
        sp = glb2sp.get(os.path.basename(glb), "linden")
        trees_by_box[k].append({
            "x": round(float(t["x"]), 2), "z": round(float(t["z"]), 2), "species": sp,
            "scale": round(float(t.get("scale", 1.0) or 1.0), 2),
            "yawDeg": round(float(t.get("yawDeg", t.get("yaw_deg", 0.0)) or 0.0), 1),
        })
    # ensure off asphalt already; check against new sidewalk ribbons (drop conflict trees)
    for k in BOXES:
        out = []
        for t in trees_by_box[k]:
            inside, d = near_sidewalk_ribbon(t["x"], t["z"])
            if inside or d < 0.85:
                print(f"  drop tree on sidewalk {k} {t['x']},{t['z']} inside={inside} d={d:.2f}")
                continue
            out.append(t)
        trees_by_box[k] = out
    print("Trees per box:", {k: len(v) for k, v in trees_by_box.items()})
    # species counts
    from collections import Counter
    print("Species:", Counter(t["species"] for v in trees_by_box.values() for t in v))

    lamps_by_box = {k: [] for k in BOXES}
    for l in tl["lamps"]:
        k = box_key(l[0], l[1])
        lamps_by_box[k].append([round(l[0], 2), round(l[1], 2)])
    print("Lamps per box:", {k: len(v) for k, v in lamps_by_box.items()})

    # ================================================================
    # 3. Hedges
    # ================================================================
    print("=== 3. Hedges ===")

    def h_corners_ok(h, k, margin=0.12):
        bx = BOXES[k]
        x0, z0, x1, z1 = h["x0"], h["z0"], h["x1"], h["z1"]
        w = float(h.get("width", 1.30)) * 0.5
        L = math.hypot(x1 - x0, z1 - z0) or 1.0
        nx, nz = -(z1 - z0) / L, (x1 - x0) / L
        for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            for s in (-w, 0.0, w):
                qx, qz = px + nx * s, pz + nz * s
                if not (bx[0] + margin <= qx <= bx[1] - margin and bx[2] + margin <= qz <= bx[3] - margin):
                    return False
                if any(is_asphalt(fsb, qx + ox, qz + oz) for ox, oz in ((0, 0), (0.12, 0), (-0.12, 0), (0, 0.12), (0, -0.12))):
                    return False
        return True

    hedges_by_box = {k: [] for k in BOXES}
    for k, lst in prev["hedges"].items():
        for h in lst:
            hh = dict(h)
            hh["src"] = h.get("src", "")
            if hh["src"].startswith("park_path") or k == "mid":
                hh["height"] = 1.26
                hh["width"] = 1.42
            else:
                hh["height"] = max(1.18, float(h.get("height", 1.18)))
                hh["width"] = max(1.32, float(h.get("width", 1.32)))
            if h_corners_ok(hh, k, 0.12):
                hedges_by_box[k].append(hh)
            else:
                # try thinner
                hh["width"] = 1.10
                if h_corners_ok(hh, k, 0.12):
                    hedges_by_box[k].append(hh)
                else:
                    print(f"  drop hedge {k} {h.get('cx')},{h.get('cz')} {h.get('src')}")
    print("Hedges per box:", {k: len(v) for k, v in hedges_by_box.items()})

    def near_hedge(x, z, margin=0.9):
        for k, lst in hedges_by_box.items():
            for h in lst:
                x0, z0, x1, z1 = h["x0"], h["z0"], h["x1"], h["z1"]
                d = dist_pt_seg(x, z, x0, z0, x1, z1)
                if d < h.get("width", 1.3) * 0.5 + margin:
                    return True
        return False

    # ================================================================
    # 4. Cars & Bikes
    # ================================================================
    print("=== 4. Cars & Bikes ===")

    def in_park(x, z, pad=0.0):
        return (6036.0 - pad) <= x <= (6234.0 + pad) and (-8014.0 - pad) <= z <= (-7898.0 + pad)

    def car_valid(x, z, yaw_deg, style="sedan"):
        k = box_key(x, z)
        bx = BOXES[k]
        L, W = (4.46, 1.80) if style != "van" else (4.95, 1.95)
        ys = []
        for iu in (-0.5, -0.25, 0.0, 0.25, 0.5):
            for iv in (-0.5, 0.0, 0.5):
                lx, ly = iu * L, iv * W
                rad = math.radians(yaw_deg)
                c, s = math.cos(rad), math.sin(rad)
                px = x + lx * c - ly * s
                pz = z - (lx * s + ly * c)
                if not (bx[0] + 0.38 <= px <= bx[1] - 0.38 and bx[2] + 0.38 <= pz <= bx[3] - 0.38):
                    return None
                if not clear_asph(px, pz, 0.18):
                    return None
                if PC._near_building(px, pz, blds, margin=0.75):
                    return None
                if in_park(px, pz, 0.5):
                    return None
                inside, dsw = near_sidewalk_ribbon(px, pz)
                if inside or dsw < 0.35:
                    return None
                if near_hedge(px, pz, 0.35):
                    return None
                for nm, v in hub_plats.items():
                    for q in v["stations"]:
                        # lateral / along-frame distance
                        dx, dz = px - q["c"][0], pz - q["c"][1]
                        du = dx * q["t"][0] + dz * q["t"][1]
                        dv = dx * q["n"][0] + dz * q["n"][1]
                        if abs(du) < 3.2 and abs(dv) < q["hw"] + 2.2:
                            return None
                if any(math.hypot(px - m[0], pz - m[1]) < 1.6 for m in masts_xy):
                    return None
                ys.append(sample_ground_y(fsb, px, pz))
        # collision box samples (yaw+90 registration)
        a = math.radians(yaw_deg + 90.0)
        ca, sa = math.cos(a), math.sin(a)
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                px = x + su * L * ca - sv * W * sa
                pz = z + su * L * sa + sv * W * ca
                if not clear_asph(px, pz, 0.05):
                    return None
                if PC._near_building(px, pz, blds, margin=0.35):
                    return None
                inside, dsw = near_sidewalk_ribbon(px, pz)
                if inside or dsw < 0.20:
                    return None
                for nm, v in hub_plats.items():
                    for q in v["stations"]:
                        dx, dz = px - q["c"][0], pz - q["c"][1]
                        du = dx * q["t"][0] + dz * q["t"][1]
                        dv = dx * q["n"][0] + dz * q["n"][1]
                        if abs(du) < 2.8 and abs(dv) < q["hw"] + 1.8:
                            return None
        if max(ys) - min(ys) > 0.036:
            return None
        for tx, tz in tree_xz:
            if math.hypot(x - tx, z - tz) < 3.2:
                return None
        for kk, lps in lamps_by_box.items():
            for l in lps:
                if math.hypot(x - l[0], z - l[1]) < 2.4:
                    return None
        return round(max(ys), 3)

    # rebuild hub platforms & masts FIRST (needed by car validator)
    # ================================================================
    # 6. Hub platforms & masts (computed now; emitted later)
    # ================================================================
    print("=== 6. Hub platforms ===")
    hub_plats = {}
    for nm in ("plat0", "plat1"):
        st_src = D3["hub_plats"][nm]
        bx = BOXES["center_w"]
        st0 = [s for s in st_src if bx[0] + 0.5 <= s["c"][0] <= bx[1] - 0.5 and bx[2] + 0.5 <= s["c"][1] <= bx[3] - 0.5]
        # track side from rails (rail 613 -> -1 for plat0, 692 -> +1 for plat1)
        ts = -1 if nm == "plat0" else 1
        stations = []
        for s in st0:
            c, t, n = s["c"], s["t"], s["n"]

            def clr(sgn, lim=3.0):
                dd = 0.0
                while dd < lim:
                    if is_asphalt(fsb, c[0] + n[0] * sgn * (dd + 0.05), c[1] + n[1] * sgn * (dd + 0.05)):
                        return dd
                    dd += 0.05
                return lim
            cp, cm = clr(1), clr(-1)
            ct = cp if ts > 0 else cm
            cn = cm if ts > 0 else cp
            hw_track = min(1.05, max(0.50, ct - 0.16))
            hw_non = min(1.95, max(hw_track, cn - 0.20))

            def sides_from(tv, nv):
                return (tv, nv) if ts > 0 else (nv, tv)

            # shrink until full asymmetric slab sample band is strictly off asphalt
            for _it in range(14):
                hw_pos, hw_neg = sides_from(hw_track, hw_non)
                ok = True
                for du in (-0.9, 0.0, 0.9):
                    for kk in range(7):
                        dv = -hw_neg + (hw_pos + hw_neg) * kk / 6.0
                        qx = c[0] + t[0] * du + n[0] * dv
                        qz = c[1] + t[1] * du + n[1] * dv
                        if is_asphalt(fsb, qx, qz):
                            ok = False
                            break
                    if not ok:
                        break
                if ok:
                    break
                if hw_track >= hw_non:
                    hw_track -= 0.04
                else:
                    hw_non -= 0.04
                hw_track = max(0.45, hw_track)
                hw_non = max(hw_track, hw_non)
            hw_pos, hw_neg = sides_from(hw_track, hw_non)
            if hw_track < 0.45 or (hw_pos + hw_neg) < 1.0:
                print(f"  drop station {nm} {c} hw_pos={hw_pos:.2f} hw_neg={hw_neg:.2f}")
                continue
            # top height from max ground across slab + margin above nearby road
            gys = []
            rys = []
            for du in (-0.9, 0.0, 0.9):
                for kk in range(5):
                    dv = -hw_neg + (hw_pos + hw_neg) * kk / 4.0
                    qx = c[0] + t[0] * du + n[0] * dv
                    qz = c[1] + t[1] * du + n[1] * dv
                    try:
                        gys.append(float(fsb.surface_y(qx, qz, mode="max_ground")))
                    except Exception:
                        gys.append(float(sample_ground_y(fsb, qx, qz)))
                    if is_asphalt(fsb, qx, qz):
                        rys.append(float(fsb.surface_y(qx, qz, mode="road")))
            base_top = max(gys + rys + [sample_ground_y(fsb, c[0], c[1])]) + 0.16
            stations.append({
                "c": [round(c[0], 3), round(c[1], 3)],
                "t": [round(t[0], 4), round(t[1], 4)],
                "n": [round(n[0], 4), round(n[1], 4)],
                "hw": round(max(hw_pos, hw_neg), 2),
                "hw_pos": round(hw_pos, 2),
                "hw_neg": round(hw_neg, 2),
                "gy": round(sample_ground_y(fsb, c[0], c[1]), 2),
                "top_y": round(base_top, 3),
                "clear_pos": round(cp, 2),
                "clear_neg": round(cm, 2),
            })
        # smooth top_y
        tops = [q["top_y"] for q in stations]
        for _ in range(2):
            nt = list(tops)
            for i in range(1, len(tops) - 1):
                nt[i] = round(0.25 * tops[i - 1] + 0.5 * tops[i] + 0.25 * tops[i + 1], 3)
            tops = nt
        for i, q in enumerate(stations):
            q["top_y"] = max(tops[i], q["gy"] + 0.14)
        # enforce monotonic gentle top alignment along track (<0.03 per station)
        for _ in range(2):
            for i in range(1, len(stations)):
                d = stations[i]["top_y"] - stations[i - 1]["top_y"]
                if abs(d) > 0.035:
                    stations[i]["top_y"] = round(stations[i - 1]["top_y"] + math.copysign(0.035, d), 3)
        # verify top stays >= local max_ground+0.04
        sm_tops = [q["top_y"] for q in stations]
        for _ in range(2):
            for i in range(1, len(sm_tops)):
                dlt = sm_tops[i] - sm_tops[i - 1]
                if abs(dlt) > 0.035:
                    sm_tops[i] = round(sm_tops[i - 1] + math.copysign(0.035, dlt), 3)
        for i, q in enumerate(stations):
            c, n, hp, hn = q["c"], q["n"], q["hw_pos"], q["hw_neg"]
            mg = max(float(fsb.surface_y(c[0] + n[0] * dv, c[1] + n[1] * dv, mode="max_ground"))
                     for dv in (-hn, 0.0, hp))
            q["top_y"] = round(max(sm_tops[i], mg + 0.06), 3)
        hub_plats[nm] = {"track_side": ts, "stations": stations}
        print(f"  {nm}: {len(stations)} stations ts={ts} hw {min(q['hw'] for q in stations):.2f}..{max(q['hw'] for q in stations):.2f} top {min(q['top_y'] for q in stations):.2f}..{max(q['top_y'] for q in stations):.2f}")

    # masts: validate existing west/center_e + build new center_w candidates
    r613 = [r for r in fj["tram_rails"] if r["rail_idx"] == 613][0]["pts"]
    r692 = [r for r in fj["tram_rails"] if r["rail_idx"] == 692][0]["pts"]
    masts_xy = []

    def mast_pt_ok(x, z, k):
        bx = BOXES[k]
        if not (bx[0] + 2.0 <= x <= bx[1] - 2.0 and bx[2] + 2.0 <= z <= bx[3] - 2.0):
            return False
        # foot pad 0.62 square + 0.12 margin => 0.44
        for ox in (0, 0.44, -0.44, 0.31, 0.31, -0.31, -0.31):
            for oz in (0, 0.44, -0.44, 0.31, -0.31, 0.31, -0.31):
                if is_asphalt(fsb, x + ox, z + oz):
                    return False
        if PC._near_building(x, z, blds, margin=0.85):
            return False
        if near_hedge(x, z, 0.5):
            return False
        # not on raised sidewalk ribbon
        inside, dsw = near_sidewalk_ribbon(x, z)
        if inside or dsw < 0.45:
            return False
        # not on platforms (lateral + along within 2.2m stations)
        for nm, v in hub_plats.items():
            for q in v["stations"]:
                dx, dz = x - q["c"][0], z - q["c"][1]
                du = dx * q["t"][0] + dz * q["t"][1]
                dv = dx * q["n"][0] + dz * q["n"][1]
                if abs(du) < 2.4 and abs(dv) < q["hw"] + 0.55:
                    return False
        return True

    def mast_pair_ok(ma, mb, k, existing_pairs):
        if not (mast_pt_ok(ma[0], ma[1], k) and mast_pt_ok(mb[0], mb[1], k)):
            return False
        if math.hypot(ma[0] - mb[0], ma[1] - mb[1]) < 5.0:
            return False
        for pa, pb in existing_pairs:
            for q in (ma, mb):
                if math.hypot(q[0] - pa[0], q[1] - pa[1]) < 8.0 or math.hypot(q[0] - pb[0], q[1] - pb[1]) < 8.0:
                    return False
        return True

    # existing west valid
    masts_out = {"west": [], "center_e": [], "center_w": []}
    for k in ("west", "center_e"):
        for mp in prev["masts"].get(k, []):
            ma, mb = mp["m_a"], mp["m_b"]
            if mast_pt_ok(ma[0], ma[1], k) and mast_pt_ok(mb[0], mb[1], k):
                masts_out[k].append({"m_a": [round(ma[0], 2), round(ma[1], 2)], "m_b": [round(mb[0], 2), round(mb[1], 2)]})
                masts_xy.extend([ma, mb])
            else:
                print(f"  drop invalid mast {k} {ma} {mb}")
    # search new mast pairs along r613 for center_w and center_e
    def find_pair_at(px, pz, tx, tz, k):
        L = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / L, tx / L

        def side(sgn):
            for i in range(8, 60):
                dd = i * 0.4
                qx, qz = px + nx * sgn * dd, pz + nz * sgn * dd
                if mast_pt_ok(qx, qz, k):
                    return [round(qx, 2), round(qz, 2)]
            return None
        a = side(1)
        b = side(-1)
        if a and b:
            return a, b
        return None

    def rebuild_masts(k, px_lo, px_hi):
        pairs = []
        # keep existing valid first (spaced)
        for mp in prev["masts"].get(k, []):
            ma, mb = mp["m_a"], mp["m_b"]
            if mast_pair_ok(ma, mb, k, pairs):
                pairs.append(([round(ma[0], 2), round(ma[1], 2)], [round(mb[0], 2), round(mb[1], 2)]))
                print(f"  keep {k} mast", ma, mb)
        # candidate scan along rail 613
        for kk in range(1, len(r613) - 1):
            px, _, pz = r613[kk]
            if not (px_lo <= px <= px_hi):
                continue
            tx = r613[kk + 1][0] - r613[kk - 1][0]
            tz = r613[kk + 1][2] - r613[kk - 1][2]
            pr = find_pair_at(px, pz, tx, tz, k)
            if not pr:
                continue
            if not mast_pair_ok(pr[0], pr[1], k, pairs):
                continue
            mid = (0.5 * (pr[0][0] + pr[1][0]), 0.5 * (pr[0][1] + pr[1][1]))
            if all(math.hypot(mid[0] - 0.5 * (p[0][0] + p[1][0]), mid[1] - 0.5 * (p[0][1] + p[1][1])) > 12.0 for p in pairs):
                pairs.append((pr[0], pr[1]))
                print(f"  new {k} mast", pr)
        pairs.sort(key=lambda p: 0.5 * (p[0][0] + p[1][0]))
        if len(pairs) > 4:
            n = len(pairs)
            pairs = [pairs[int(round(i * (n - 1) / 3.0))] for i in range(4)]
        for pa, pb in pairs:
            masts_out[k].append({"m_a": pa, "m_b": pb})
            masts_xy.extend([pa, pb])

    masts_out["center_e"] = []
    rebuild_masts("center_w", 6260.0, 6340.0)
    rebuild_masts("center_e", 6346.0, 6468.0)
    print("Masts per box:", {k: len(v) for k, v in masts_out.items()})

    # now compute cars
    cars_by_box = {k: [] for k in BOXES}
    for k in BOXES:
        for c in prev["cars"].get(k, []):
            gy = car_valid(c[0], c[1], c[2], c[4])
            if gy is not None and len(cars_by_box[k]) < 2:
                cars_by_box[k].append([c[0], c[1], round(c[2], 1), gy, c[4]])
            else:
                print(f"  car drop {k} {c[:2]} -> {gy}")

    # candidate scan for missing cars
    road_tan_pts = []
    for rd in fj["road_edges"]:
        if rd.get("width_m", 0) >= 4.5:
            p2 = [(p[0], p[2]) for p in rd["pts"]]
            for i in range(len(p2) - 1):
                road_tan_pts.append((p2[i][0], p2[i][1], p2[i + 1][0] - p2[i][0], p2[i + 1][1] - p2[i][1]))

    def nearest_road_yaws(x, z):
        best = []
        for ax, az, dx, dz in road_tan_pts:
            dd = math.hypot(ax - x, az - z)
            if dd > 18:
                continue
            ln = math.hypot(dx, dz) or 1.0
            best.append((math.degrees(math.atan2(-dz / ln, dx / ln)), dd))
        best.sort(key=lambda t: t[1])
        out = []
        for yaw, _ in best:
            if all(abs((yaw - o + 180) % 360 - 180) > 12 for o in out):
                out.append(yaw)
            if len(out) >= 2:
                break
        return out or [0.0, 90.0]

    for k in BOXES:
        if len(cars_by_box[k]) >= 2:
            continue
        bx = BOXES[k]
        cands = []
        for x in range(int(bx[0]) + 10, int(bx[1]) - 10, 5):
            for z in range(int(bx[2]) + 10, int(bx[3]) - 10, 5):
                if is_asphalt(fsb, x, z) or in_park(x, z, 2.0):
                    continue
                if not any(is_asphalt(fsb, x + ox, z + oz) for ox, oz in ((4, 0), (-4, 0), (0, 4), (0, -4), (5.5, 0), (-5.5, 0), (0, 5.5), (0, -5.5))):
                    continue
                if any(math.hypot(x - s[0], z - s[1]) < 14 for s in cars_by_box[k]):
                    continue
                cands.append((x, z))
        for x, z in cands:
            if len(cars_by_box[k]) >= 2:
                break
            for yaw in nearest_road_yaws(x, z):
                for st in ("sedan", "wagon", "van"):
                    gy = car_valid(x, z, yaw, st)
                    if gy is not None:
                        cars_by_box[k].append([x, z, round(yaw, 1), gy, st])
                        print(f"  NEW car {k}: {[x, z, round(yaw, 1), gy, st]}")
                        break
                if len(cars_by_box[k]) >= 2:
                    break
    print("Cars per box:", {k: [(c[0], c[1], c[4]) for c in v] for k, v in cars_by_box.items()})

    # bikes
    def bike_valid(x, z, yaw_deg):
        k = box_key(x, z)
        bx = BOXES[k]
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        # bike rack footprint approx 2.1m long x 0.7m wide
        for lx in (-1.05, -0.5, 0.0, 0.5, 1.05):
            for ly in (-0.35, 0.0, 0.35):
                px = x + lx * c - ly * s
                pz = z - (lx * s + ly * c)
                if not (bx[0] + 0.3 <= px <= bx[1] - 0.3 and bx[2] + 0.3 <= pz <= bx[3] - 0.3):
                    return None
                if not clear_asph(px, pz, 0.12):
                    return None
                if PC._near_building(px, pz, blds, margin=0.5):
                    return None
                if in_park(px, pz, 0.3):
                    return None
                if near_hedge(px, pz, 0.25):
                    return None
                inside, dsw = near_sidewalk_ribbon(px, pz)
                if inside:
                    return None
                if any(math.hypot(px - tx, pz - tz) < 1.25 for tx, tz in tree_xz):
                    return None
                if any(math.hypot(px - l[0], pz - l[1]) < 1.5 for lps in lamps_by_box.values() for l in lps):
                    return None
                if any(math.hypot(px - cc[0], pz - cc[1]) < 2.6 for lst in cars_by_box.values() for cc in lst):
                    return None
                if any(math.hypot(px - m[0], pz - m[1]) < 1.4 for m in masts_xy):
                    return None
        # also require near (but outside) a sidewalk ribbon (0.3..3.0m from edge) for street furniture context
        best = 1e9
        for iu in (0, 0.8, -0.8):
            px = x + iu * c
            pz = z - iu * s
            inside, dsw = near_sidewalk_ribbon(px, pz)
            best = min(best, dsw)
        if best > 3.2:
            return None
        ys = [sample_ground_y(fsb, x + lx * c - ly * s, z - (lx * s + ly * c)) for lx in (-0.9, 0, 0.9) for ly in (-0.3, 0, 0.3)]
        if max(ys) - min(ys) > 0.10:
            return None
        return round(max(ys), 3)

    bike_by_box = {k: [] for k in BOXES}
    for k in BOXES:
        for b in prev["bikes"].get(k, []):
            gy = bike_valid(b[0], b[1], b[2])
            if gy is None:
                for yy in nearest_road_yaws(b[0], b[1]):
                    gy = bike_valid(b[0], b[1], yy)
                    if gy is not None:
                        b[2] = round(yy, 1)
                        break
            if gy is not None and len(bike_by_box[k]) < 2 and not any(math.hypot(b[0] - q[0], b[1] - q[1]) < 5.0 for q in bike_by_box[k]):
                bike_by_box[k].append([b[0], b[1], round(b[2], 1), gy])
            else:
                print(f"  bike drop {k} {b[:2]} gy={gy}")
    for k in BOXES:
        if len(bike_by_box[k]) >= 2:
            continue
        bx = BOXES[k]
        cands = []
        for x in range(int(bx[0]) + 8, int(bx[1]) - 8, 4):
            for z in range(int(bx[2]) + 8, int(bx[3]) - 8, 4):
                if is_asphalt(fsb, x, z) or in_park(x, z, 2.0):
                    continue
                if any(math.hypot(x - b[0], z - b[1]) < 10.0 for b in bike_by_box[k]):
                    continue
                for yy in nearest_road_yaws(x, z):
                    gy = bike_valid(x, z, yy)
                    if gy is not None:
                        bike_by_box[k].append([x, z, round(yy, 1), gy])
                        print(f"  NEW bike {k}: {[x, z, round(yy, 1), gy]}")
                        break
                if len(bike_by_box[k]) >= 2:
                    break
            if len(bike_by_box[k]) >= 2:
                break
    print("Bikes per box:", {k: v for k, v in bike_by_box.items()})

    # ================================================================
    # 5. Park paths / benches / flowers
    # ================================================================
    print("=== 5. Park ===")
    park_paths = list(prev["park_paths"])
    extra_conns = [
        [[6066, -7926], [6061, -7932], [6055, -7938], [6048, -7943], [6042, -7946]],
        [[6220, -7912], [6226, -7908], [6232, -7904], [6238, -7900]],
        [[6108, -7914], [6100, -7910], [6092, -7908], [6085, -7905]],
        [[6102, -7900], [6095, -7902], [6088, -7904], [6082, -7906]],
    ]
    for ec in extra_conns:
        dens = PF.resample([tuple(q) for q in ec], 1.5)
        if all((not is_asphalt(fsb, q[0], q[1])) and (not PC._near_building(q[0], q[1], blds, margin=0.8))
               and all(not is_asphalt(fsb, q[0] + ox, q[1] + oz) for ox, oz in ((1.0, 0), (-1.0, 0), (0, 1.0), (0, -1.0)))
               for q in dens):
            # dedupe near existing path endpoints
            if not any(math.hypot(dens[0][0] - p[0][0], dens[0][1] - p[0][1]) < 2.0 for p in park_paths):
                park_paths.append([[round(q[0], 2), round(q[1], 2)] for q in dens])
                print(f"  added connector {ec[0]}->{ec[-1]} n={len(dens)}")
            else:
                print("  connector duplicate start", ec[0])
        else:
            print("  connector invalid", ec[0])
    for i, pa in enumerate(park_paths):
        bad = sum(1 for p in pa if is_asphalt(fsb, p[0], p[1]) or PC._near_building(p[0], p[1], blds, margin=0.5))
        if bad:
            print(f"  path {i} has {bad} bad pts")
    # benches: add base_y = min ground over footprint (corners+edges) - 0.025
    def footprint_base(x, z, yaw, hL, hW, embed=0.025):
        rad = math.radians(yaw)
        c, s = math.cos(rad), math.sin(rad)
        pts = []
        for iu in (-1, -0.5, 0, 0.5, 1):
            for iv in (-1, 0, 1):
                lx, ly = iu * hL, iv * hW
                px = x + lx * c - ly * s
                pz = z - (lx * s + ly * c)
                pts.append((px, pz))
        gy = min(float(fsb.surface_y(px, pz, mode="max_ground")) for px, pz in pts)
        return round(gy - embed, 3)

    benches = []
    for b in prev["benches"]:
        x, z, yaw, _gy = b[0], b[1], b[2], b[3]
        # ensure clear asphalt w/ footprint
        ok = clear_asph(x, z, 0.6)
        if not ok:
            print("  drop bench asphalt", x, z)
            continue
        base_y = footprint_base(x, z, yaw, 0.92, 0.38)
        benches.append([round(x, 2), round(z, 2), round(yaw, 1), base_y])
    print("Benches:", len(benches), benches)

    flowers = []
    for f in prev["flowers"]:
        x, z, rad_f = f[0], f[1], f[2]
        if not all(clear_asph(x + ox, z + oz, 0.15) for ox, oz in ((0, 0), (0.7, 0), (-0.7, 0), (0, 0.7), (0, -0.7))):
            print("  drop flower asphalt", x, z)
            continue
        # avoid trees (trunk radius ~0.35 + bed 0.85 => keep 1.55 center dist)
        if any(math.hypot(x - tx, z - tz) < 1.55 for tx, tz in tree_xz):
            print("  drop flower near tree", x, z)
            continue
        base_y = footprint_base(x, z, 0.0, rad_f, rad_f, embed=0.02)
        flowers.append([round(x, 2), round(z, 2), round(rad_f, 2), base_y])
    print("Flowers:", len(flowers), flowers[:5])

    # ================================================================
    # 6b. Hub shelters / benches / bins / totems spots
    # ================================================================
    print("=== 6b. Hub platform furniture ===")

    def station_frame(nm, i):
        st = hub_plats[nm]["stations"]
        i = max(0, min(len(st) - 1, i))
        s = st[i]
        return s

    def lat_point(s, lat, du=0.0):
        return (s["c"][0] + s["n"][0] * lat + s["t"][0] * du,
                s["c"][1] + s["n"][1] * lat + s["t"][1] * du)

    def shelter_yaw(nm, s):
        ts = hub_plats[nm]["track_side"]
        base = math.degrees(math.atan2(-s["t"][1], s["t"][0]))
        # local +Y (open front per authentic shelter) == -n at base yaw; want +Y = ts*n
        return (base + 180.0) % 360.0 if ts > 0 else base % 360.0

    def rect_clear(cx, cz, yaw, hL, hD, n=6, pad=0.02):
        rad = math.radians(yaw)
        c, s = math.cos(rad), math.sin(rad)
        for iu in range(-n, n + 1):
            for iv in range(-n, n + 1):
                lx, ly = iu / n * hL, iv / n * hD
                px = cx + lx * c - ly * s
                pz = cz - (lx * s + ly * c)
                if is_asphalt(fsb, px + pad * 0.0, pz):
                    return False
                if PC._near_building(px, pz, blds, margin=0.45):
                    return False
                # keep inside center_w box
                if not (6258.0 <= px <= 6342.0 and -7858.0 <= pz <= -7482.0):
                    return False
        return True

    def audit_cb_ok(cx, cz, L, W, yaw):
        rad = math.radians(yaw)
        c, s = math.cos(rad), math.sin(rad)
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                for px, pz in (
                    (cx + su * L * c - sv * W * s, cz + su * L * s + sv * W * c),
                    (cx + su * L * c - sv * W * s, cz - (su * L * s + sv * W * c)),
                ):
                    if is_asphalt(fsb, px, pz):
                        return False
        return True

    def slab_contains(px, pz, tol=0.12):
        for nm in ("plat0", "plat1"):
            st = hub_plats[nm]["stations"]
            for i in range(len(st) - 1):
                a, b = st[i], st[i + 1]
                ax, az = a["c"]
                bx2, bz2 = b["c"]
                vx, vz = bx2 - ax, bz2 - az
                L2 = vx * vx + vz * vz
                if L2 < 1e-6:
                    continue
                u = ((px - ax) * vx + (pz - az) * vz) / L2
                if -0.02 <= u <= 1.02:
                    uu = max(0.0, min(1.0, u))
                    cx_ = ax + vx * uu
                    cz_ = az + vz * uu
                    nx_ = a["n"][0] * (1 - uu) + b["n"][0] * uu
                    nz_ = a["n"][1] * (1 - uu) + b["n"][1] * uu
                    nl = math.hypot(nx_, nz_) or 1.0
                    dv = ((px - cx_) * nx_ + (pz - cz_) * nz_) / nl
                    hp = a["hw_pos"] * (1 - uu) + b["hw_pos"] * uu
                    hn = a["hw_neg"] * (1 - uu) + b["hw_neg"] * uu
                    if (-hn - tol) <= dv <= (hp + tol):
                        return True
        return False

    def shelter_on_slab(cx, cz, yaw):
        rad = math.radians(yaw)
        c, s = math.cos(rad), math.sin(rad)
        # authentic 1-bay footprint local x [-1.30,1.30], y [-1.00,1.10]
        for lx in (-1.32, -0.66, 0.0, 0.66, 1.32):
            for ly in (-1.02, -0.3, 0.3, 1.12):
                px = cx + lx * c - ly * s
                pz = cz - (lx * s + ly * c)
                if not slab_contains(px, pz, 0.16):
                    return False
        return True

    def shelter_site_ok(cx, cz, yaw):
        if not rect_clear(cx, cz, yaw, 1.58, 1.15, n=8):
            return False
        if not audit_cb_ok(cx, cz, 3.0, 2.05, yaw):
            return False
        if not shelter_on_slab(cx, cz, yaw):
            return False
        return True

    hub_shelters = []
    # choose plat0 shelter near middle; plat1 shelter near same longitudinal area
    chosen = {}
    for nm in ("plat0", "plat1"):
        st = hub_plats[nm]["stations"]
        ts = hub_plats[nm]["track_side"]
        non = -ts
        target_i = len(st) // 2
        cands = []
        for i in range(1, len(st) - 1):
            s = st[i]
            yaw = shelter_yaw(nm, s)
            hw_ns = s["hw_pos"] if non > 0 else s["hw_neg"]
            hw_tr = s["hw_pos"] if ts > 0 else s["hw_neg"]
            # feasible signed offset toward track s_off in [-hw_non+1.02, hw_track-1.13]
            s_lo = -hw_ns + 1.02
            s_hi = hw_tr - 1.13
            lat_cands = []
            if s_lo <= s_hi:
                for fr in (0.5, 0.3, 0.7, 0.1, 0.9):
                    lat_cands.append(ts * (s_lo + (s_hi - s_lo) * fr))
            # fallback: allow slight overhang but still off asphalt
            lat_cands += [non * 0.4, non * 0.6, non * 0.2, non * 0.8, non * 1.0]
            seen_lat = []
            for lat in lat_cands:
                if any(abs(lat - q) < 0.08 for q in seen_lat):
                    continue
                seen_lat.append(lat)
                cx, cz = lat_point(s, lat)
                if shelter_site_ok(cx, cz, yaw):
                    cands.append((abs(i - target_i), i, cx, cz, yaw, lat, s["top_y"]))
                    break
        # prefer candidate near center and not colliding with existing trees/lamps/cars/bikes
        cands.sort()
        sel = None
        for cand in cands:
            _, i, cx, cz, yaw, lat, top = cand
            # check spokes/tree/lamp/car/bike distance
            conflict = False
            for tx, tz in tree_xz:
                if math.hypot(cx - tx, cz - tz) < 3.0:
                    conflict = True
                    break
            if not conflict:
                for lps in lamps_by_box.values():
                    for l in lps:
                        if math.hypot(cx - l[0], cz - l[1]) < 2.4:
                            conflict = True
                            break
                for lst in cars_by_box.values():
                    for cc in lst:
                        if math.hypot(cx - cc[0], cz - cc[1]) < 4.2:
                            conflict = True
                            break
            if not conflict:
                sel = cand
                break
        if sel is None and cands:
            sel = cands[0]
        if sel is not None:
            chosen[nm] = sel
            _, i, cx, cz, yaw, lat, top = sel
            hub_shelters.append({"plat": nm, "i": i, "cx": round(cx, 2), "cz": round(cz, 2), "yaw": round(yaw, 1), "lat": lat, "top_y": top, "bays": 1})
            print(f"  shelter {nm} i={i} c=({cx:.2f},{cz:.2f}) yaw={yaw:.1f} lat={lat:+.2f}")

    # hub benches/bins/totems
    hub_benches, hub_bins, hub_totems = [], [], []
    for nm in ("plat0", "plat1"):
        st = hub_plats[nm]["stations"]
        ts = hub_plats[nm]["track_side"]
        non = -ts
        sh = next((h for h in hub_shelters if h["plat"] == nm), None)
        i_sh = sh["i"] if sh else len(st) // 2
        # bench spots: along platform at +- 7..12 stations from shelter, on slab center-ish toward non-track
        used_st = [i_sh]
        for off in (7, -7, 12, -12, 4, -4):
            if len([b for b in hub_benches if b["plat"] == nm]) >= 2:
                break
            i = i_sh + off
            if not (1 <= i <= len(st) - 2):
                continue
            s = st[i]
            if any(abs(i - u) < 4 for u in used_st):
                continue
            hw_ns = s["hw_pos"] if non > 0 else s["hw_neg"]
            lat = non * max(0.0, hw_ns - 0.52)
            cx, cz = lat_point(s, lat)
            yaw_bench = math.degrees(math.atan2(-s["t"][1], s["t"][0]))
            # face track: seat faces local +Y? we'll orient by yaw_bench and mark facing
            if not rect_clear(cx, cz, yaw_bench, 0.88, 0.36, n=4):
                continue
            rad = math.radians(yaw_bench)
            c, sn = math.cos(rad), math.sin(rad)
            ok = True
            for su in (-0.42, 0, 0.42):
                for sv in (-0.42, 0, 0.42):
                    px = cx + su * 1.78 * c - sv * 0.62 * sn
                    pz = cz - (su * 1.78 * sn + sv * 0.62 * c)
                    if is_asphalt(fsb, px, pz):
                        ok = False
            if not ok:
                continue
            if not audit_cb_ok(cx, cz, 1.85, 0.62, yaw_bench):
                continue
            if near_hedge(cx, cz, 1.0):
                continue
            hub_benches.append({"plat": nm, "i": i, "cx": round(cx, 2), "cz": round(cz, 2), "yaw": round(yaw_bench, 1), "base_y": round(s["top_y"] - 0.02, 3), "facing": (1 if ts > 0 else -1)})
            used_st.append(i)
        # bins: 2 per platform, near shelter +/- 3, on slab edge toward non-track
        for off in (3.2, -3.2, 9.0, -9.0):
            if len([b for b in hub_bins if b["plat"] == nm]) >= 2:
                break
            i = int(round(i_sh + off))
            if not (0 <= i < len(st)):
                continue
            s = st[i]
            hw_ns = s["hw_pos"] if non > 0 else s["hw_neg"]
            lat = non * max(0.0, hw_ns - 0.34)
            cx, cz = lat_point(s, lat)
            if any(math.hypot(cx - b["cx"], cz - b["cz"]) < 1.5 for b in hub_bins):
                continue
            if any(math.hypot(cx - b["cx"], cz - b["cz"]) < 1.6 for b in hub_benches):
                continue
            if not clear_asph(cx, cz, 0.10):
                continue
            hub_bins.append({"plat": nm, "cx": round(cx, 2), "cz": round(cz, 2), "base_y": round(s["top_y"] - 0.02, 3)})
        # NVV totem: 1 per platform, far end from shelter +/- 13..17
        for off in (14, -14, 10, -10, 17, -17, 6, -6, 19, -19, 3, -3):
            if any(t["plat"] == nm for t in hub_totems):
                break
            i = i_sh + off
            if not (1 <= i <= len(st) - 2):
                continue
            s = st[i]
            hw_ns = s["hw_pos"] if non > 0 else s["hw_neg"]
            lat = non * max(0.0, hw_ns - 0.44)
            cx, cz = lat_point(s, lat)
            if any(math.hypot(cx - b["cx"], cz - b["cz"]) < 2.2 for b in hub_benches + hub_bins):
                continue
            # pylon collision box 0.56 x 0.38 yaw facing track
            yaw = math.degrees(math.atan2(-s["t"][1], s["t"][0]))
            # sign faces local +Y; want it toward track = ts*n
            # local +Y world = (sin? for yaw base: local +Y = -n) => if ts>0 need +n => flip 180
            yaw_sign = (yaw + 180.0) % 360.0 if ts > 0 else yaw % 360.0
            rad = math.radians(yaw_sign)
            c, sn = math.cos(rad), math.sin(rad)
            if not rect_clear(cx, cz, yaw_sign, 0.34, 0.26, n=3):
                continue
            if not audit_cb_ok(cx, cz, 0.56, 0.38, yaw_sign):
                continue
            ok = True
            for su in (-0.42, 0, 0.42):
                for sv in (-0.42, 0, 0.42):
                    px = cx + su * 0.64 * c - sv * 0.46 * sn
                    pz = cz - (su * 0.64 * sn + sv * 0.46 * c)
                    if is_asphalt(fsb, px, pz):
                        ok = False
            if not ok:
                continue
            hub_totems.append({"plat": nm, "i": i, "cx": round(cx, 2), "cz": round(cz, 2), "yaw": round(yaw_sign, 1), "base_y": round(s["top_y"] - 0.02, 3)})
    print("  hub benches:", hub_benches)
    print("  hub bins:", hub_bins)
    print("  hub totems:", hub_totems)

    # zebras split
    zebras = {k: [] for k in BOXES}
    for k, lst in prev["zebras"].items():
        for z in lst:
            if k == "center":
                kk = box_key(z["center"][0], z["center"][1])
                if not kk.startswith("center"):
                    kk = "center_w" if z["center"][0] < 6344.0 else "center_e"
                zebras[kk].append(z)
            else:
                zebras[k].append(z)
    print("Zebras per box:", {k: len(v) for k, v in zebras.items()})
    # note zebra 6344.33 x borderline: ensure center_e
    for z in list(zebras["center_w"]):
        if z["center"][0] >= 6344.0:
            zebras["center_w"].remove(z)
            zebras["center_e"].append(z)

    # clean old objects; strip extra keys
    trees_out = {}
    for k in BOXES:
        trees_out[k] = [{"x": t["x"], "z": t["z"], "species": t["species"], "scale": t["scale"], "yawDeg": t["yawDeg"]} for t in trees_by_box[k]]

    out = {
        "boxes": {k: list(v) for k, v in BOXES.items()},
        "sidewalks": sw_by_box,
        "trees": trees_out,
        "lamps": lamps_by_box,
        "hedges": hedges_by_box,
        "cars": cars_by_box,
        "bikes": bike_by_box,
        "park_paths": park_paths,
        "benches": benches,
        "flowers": flowers,
        "lawn_cells": prev["lawn_cells"],
        "hub_plats": hub_plats,
        "hub_shelters": hub_shelters,
        "hub_benches": hub_benches,
        "hub_bins": hub_bins,
        "hub_totems": hub_totems,
        "masts": masts_out,
        "zebras": zebras,
    }
    outp = os.path.join(BUILD, "ks055_cycle3_run.json")
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=True)
    print("WROTE", outp)


if __name__ == "__main__":
    main()
