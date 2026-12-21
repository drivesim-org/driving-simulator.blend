#!/usr/bin/env python3
"""Final Cycle 3 precompute for KS-055 (6 balanced, strictly disjoint sub-block boxes).

Reads ks055_cycle3_data.json (curated park/hub/spots) + ks055_cycle2_data.json +
ks055_cycle2_trees_lamps.json, then writes ks055_cycle3_final.json with:
- final BOXES (west/center_w/center_e/east/mid/south)
- all sidewalks clipped + ribbon-trimmed to boxes + resampled (lean point counts)
- additional validated Mombachstrasse north / Wolfhager Strasse sidewalk runs
- old trees & lamps assigned to final boxes
- final hedges (thick), parked-car/bike spots revalidated + reassigned
- park paths (+ connector), benches, flowers, lawn cells
- hub platform processed stations (top_y, track_side) and grounded mast pairs
- zebra sites (bars split by block at build time)
"""
import json
import math
import os
import sys

SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-055"
BT = "/home/user/Projects/drivesim/driving-simulator.blend/models"
for p in (
    os.path.join(BT, "kassel_v400", "tools"),
    os.path.join(BT, "baunatal_redzone_v300"),
    os.path.join(BT, "baunatal_v300"),
):
    if p not in sys.path:
        sys.path.insert(0, p)

from baunatal_core_fsb_utils import FSBSurfaceSampler
from mapkit.terrain_math import is_asphalt, sample_ground_y
import kassel_builder_kit as kbk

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
    if z >= -8062.0:
        return "mid"
    return "south"


def load_tiles():
    d = json.load(open(os.path.join(BT, "kassel_v400", "kassel_100_sectors.json")))
    items = d.get("sectors", d)
    ks = [x for x in items if x.get("id") == "KS-055"][0] if isinstance(items, list) else items["KS-055"]
    return ks.get("tiles") or [[412, 383], [412, 384], [412, 385], [413, 383], [413, 384], [413, 385]]


def clear_asph(fsb, x, z, pad=0.12):
    for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad)):
        if is_asphalt(fsb, x + ox, z + oz):
            return False
    return True


def resample(pts, step):
    """Arc-length resample of XZ polyline at ~step spacing (always keeps endpoints)."""
    if not pts or len(pts) < 2:
        return list(pts or [])
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < 1e-4:
        return [pts[0]]
    n = max(1, int(round(total / float(step))))
    out = []
    j = 0
    for k in range(n + 1):
        s = total * k / float(n)
        while j < len(cum) - 2 and cum[j + 1] < s:
            j += 1
        seg = max(1e-9, cum[j + 1] - cum[j])
        t = max(0.0, min(1.0, (s - cum[j]) / seg))
        out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * t,
                    pts[j][1] + (pts[j + 1][1] - pts[j][1]) * t))
    out[0] = (pts[0][0], pts[0][1])
    out[-1] = (pts[-1][0], pts[-1][1])
    return out


def polyline_normals(pts):
    n = len(pts)
    out = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        dx = pts[i1][0] - pts[i0][0]
        dz = pts[i1][1] - pts[i0][1]
        L = math.hypot(dx, dz) or 1.0
        out.append((-dz / L, dx / L))
    return out


def ribbon_extent(pts, side, width, gutter, extra_curb=0.16, inset=0.12):
    """Return (minx,maxx,minz,maxz) over all ribbon corner offsets."""
    nr = polyline_normals(pts)
    sgn = 1.0 if side >= 0 else -1.0
    offs = (0.0, extra_curb, extra_curb + 0.08, extra_curb + width + gutter)
    xs = []
    zs = []
    for i, p in enumerate(pts):
        nx, nz = nr[i][0] * sgn, nr[i][1] * sgn
        for d in offs:
            xs.append(p[0] + nx * d)
            zs.append(p[1] + nz * d)
    return min(xs), max(xs), min(zs), max(zs)


def ribbon_in_box(pts, side, width, gutter, box, margin=0.18):
    x0, x1, z0, z1 = box
    mnx, mxx, mnz, mxz = ribbon_extent(pts, side, width, gutter)
    return (mnx >= x0 + margin and mxx <= x1 - margin and mnz >= z0 + margin and mxz <= z1 - margin)


FSB = None


def clip_to_sector(pts, margin=0.30):
    """Clip polyline to sector bbox inset by margin; return longest clipped piece."""
    x0, x1 = 6000.0 + margin, 6700.0 - margin
    z0, z1 = -8400.0 + margin, -7480.0 - margin
    best = []
    cur = []
    for i in range(len(pts)):
        p = pts[i]
        inside = (x0 <= p[0] <= x1 and z0 <= p[1] <= z1)
        if i > 0:
            a = pts[i - 1]
            b = p
            # liang-barsky clip of whole segment
            dx, dz = b[0] - a[0], b[1] - a[1]
            t0, t1 = 0.0, 1.0
            ok = True
            for pp, qq in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dz, a[1] - z0), (dz, z1 - a[1])):
                if abs(pp) < 1e-12:
                    if qq < 0:
                        ok = False
                        break
                else:
                    r = qq / pp
                    if pp < 0:
                        if r > t1:
                            ok = False
                            break
                        if r > t0:
                            t0 = r
                    else:
                        if r < t0:
                            ok = False
                            break
                        if r < t1:
                            t1 = r
            if ok and t1 > t0 + 1e-6:
                sa = (a[0] + dx * t0, a[1] + dz * t0)
                sb = (a[0] + dx * t1, a[1] + dz * t1)
                if not cur:
                    cur = [sa, sb]
                else:
                    cur.append(sb)
            else:
                if len(cur) >= 2:
                    best = cur if len(cur) > len(best) else best
                cur = []
        elif inside and not cur:
            pass
    if len(cur) >= 2 and len(cur) > len(best):
        best = cur
    return best


def trim_resample_run(pts, side, width, gutter, box=None, step=2.6):
    """Clip source polyline to sector bbox, resample at `step`, and validate ribbon off asphalt."""
    fsb = FSB
    p = clip_to_sector(pts, 0.30)
    if len(p) < 2:
        return []
    rs = resample(p, step)
    # validate full ribbon band sampled along chords
    def check(pts_chk):
        nr = polyline_normals(pts_chk)
        sgn = 1.0 if side >= 0 else -1.0
        max_off = 0.16 + width + max(gutter, 0.0) + 0.04
        for i in range(len(pts_chk) - 1):
            nr0 = nr[i]
            nr1 = nr[i + 1]
            ax, az = pts_chk[i]
            bx, bz = pts_chk[i + 1]
            L = math.hypot(bx - ax, bz - az)
            ns = max(1, int(math.ceil(L / 0.6)))
            for q in range(ns + 1):
                t = q / float(ns)
                px = ax + (bx - ax) * t
                pz = az + (bz - az) * t
                nx = (nr0[0] * (1 - t) + nr1[0] * t) * sgn
                nz = (nr0[1] * (1 - t) + nr1[1] * t) * sgn
                nl = math.hypot(nx, nz) or 1.0
                nx, nz = nx / nl, nz / nl
                for d in (-0.02, 0.0, 0.08, 0.16, 0.16 + width * 0.5, 0.16 + width, max_off):
                    if is_asphalt(fsb, px + nx * d, pz + nz * d):
                        return False
        return True
    if not check(rs):
        # densify to follow curves more closely; if still failing, try tighter step
        for st2 in (step * 0.65, 1.5):
            rs2 = resample(p, st2)
            if check(rs2):
                rs = rs2
                break
        else:
            return []
    # ensure within sector bbox all corners
    nr = polyline_normals(rs)
    sgn = 1.0 if side >= 0 else -1.0
    max_off = 0.16 + width + max(gutter, 0.0)
    for i in range(len(rs)):
        nx, nz = nr[i][0] * sgn, nr[i][1] * sgn
        for d in (0.0, max_off):
            px, pz = rs[i][0] + nx * d, rs[i][1] + nz * d
            if not (6000.2 <= px <= 6699.8 and -8399.8 <= pz <= -7479.8):
                return []
    L = sum(math.hypot(rs[j + 1][0] - rs[j][0], rs[j + 1][1] - rs[j][1]) for j in range(len(rs) - 1))
    if L < 10.0:
        return []
    return [{
        "pts": [[round(q[0], 2), round(q[1], 2)] for q in rs],
        "side": int(side),
        "width": round(width, 2),
        "gutter": round(gutter, 2),
        "L": round(L, 1),
    }]


def build_run_relaxed(fsb, road_pts, bld_near, w_max=2.05, step=1.6):
    """Same as prep _build_sidewalk_run but without the overly strict slope/drop rejection."""
    import prep_ks055_cycle3 as P
    center = P._resample_polyline(road_pts, step=step)
    if len(center) < 6:
        return []
    c2 = [center[0]]
    for p in center[1:]:
        if math.hypot(p[0] - c2[-1][0], p[1] - c2[-1][1]) > 0.3:
            c2.append(p)
    center = c2
    n = len(center)
    tans = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx, tz = center[i1][0] - center[i0][0], center[i1][1] - center[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        tans.append((tx / tl, tz / tl, math.degrees(math.atan2(tz, tx))))
    runs = []
    for sgn in (+1.0, -1.0):
        stations = []
        for i, (cx, cz) in enumerate(center):
            if not is_asphalt(fsb, cx, cz):
                stations.append(None)
                continue
            tx, tz, ang = tans[i]
            nx, nz = -tz * sgn, tx * sgn
            d_edge = None
            d = 0.0
            while d < 18.0:
                d += 0.25
                if not is_asphalt(fsb, cx + nx * d, cz + nz * d):
                    d_edge = d
                    break
            if d_edge is None or d_edge < 1.2 or d_edge > 14.0:
                stations.append(None)
                continue
            e_d = d_edge + 0.14
            ex, ez = cx + nx * e_d, cz + nz * e_d
            if not clear_asph(fsb, ex, ez, 0.05):
                stations.append(None)
                continue
            w_avail = 0.0
            w = 0.25
            while w <= w_max + 0.01:
                px = ex + nx * w
                pz = ez + nz * w
                if is_asphalt(fsb, px, pz):
                    break
                mxp, mzp = ex + nx * (w * 0.5), ez + nz * (w * 0.5)
                if is_asphalt(fsb, mxp, mzp):
                    break
                w_avail = w
                if bld_near(px, pz, 0.22):
                    break
                w += 0.15
            if w_avail < 1.08:
                stations.append(None)
                continue
            stations.append({"e": (ex, ez), "out": (nx, nz), "w_avail": w_avail, "ang": ang, "gy": sample_ground_y(fsb, ex, ez)})
        i = 0
        while i < n:
            if stations[i] is None:
                i += 1
                continue
            run = [stations[i]]
            i += 1
            while i < n and stations[i] is not None:
                prev = run[-1]
                cur = stations[i]
                if P._norm_angle_diff_deg(cur["ang"], prev["ang"]) > 38.0:
                    break
                if math.hypot(cur["e"][0] - prev["e"][0], cur["e"][1] - prev["e"][1]) > 4.2:
                    break
                run.append(cur)
                i += 1
            run_len = sum(math.hypot(run[k + 1]["e"][0] - run[k]["e"][0], run[k + 1]["e"][1] - run[k]["e"][1]) for k in range(len(run) - 1))
            if run_len < 16.0 or len(run) < 6:
                continue
            ws = sorted(r["w_avail"] for r in run)
            w_q = ws[int(len(ws) * 0.15)]
            width = min(2.0, max(1.15, math.floor(w_q * 4.0) / 4.0))
            good = [r for r in run if r["w_avail"] >= width - 0.01]
            if len(good) < 6:
                continue
            edge_pts = [r["e"] for r in good]
            dens = P._arclen_resample(edge_pts, step=1.20)
            sm = list(dens)
            for _ in range(2):
                nxt = list(sm)
                for k in range(1, len(sm) - 1):
                    nxt[k] = (0.25 * sm[k - 1][0] + 0.5 * sm[k][0] + 0.25 * sm[k + 1][0],
                              0.25 * sm[k - 1][1] + 0.5 * sm[k][1] + 0.25 * sm[k + 1][1])
                sm = nxt
            pts_out = []
            for k in range(len(sm)):
                k0 = max(0, k - 1)
                k1 = min(len(sm) - 1, k + 1)
                tx, tz = sm[k1][0] - sm[k0][0], sm[k1][1] - sm[k0][1]
                tl = math.hypot(tx, tz) or 1.0
                pts_out.append((-tz / tl * sgn, tx / tl * sgn))
            ok = True
            for k in range(len(sm)):
                ox, oz = pts_out[k]
                if is_asphalt(fsb, sm[k][0], sm[k][1]) or not clear_asph(fsb, sm[k][0], sm[k][1], 0.04):
                    ok = False
                    break
                for frac in (0.25, 0.5, 0.75, 1.0):
                    bx_ = sm[k][0] + ox * (width - 0.05) * frac
                    bz_ = sm[k][1] + oz * (width - 0.05) * frac
                    if is_asphalt(fsb, bx_, bz_):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                width2 = 1.05
                ok2 = True
                for k in range(len(sm)):
                    ox, oz = pts_out[k]
                    if not clear_asph(fsb, sm[k][0], sm[k][1], 0.04):
                        ok2 = False
                        break
                    bx_, bz_ = sm[k][0] + ox * width2, sm[k][1] + oz * width2
                    if is_asphalt(fsb, bx_, bz_):
                        ok2 = False
                        break
                if not ok2:
                    continue
                width = width2
            runs.append({
                "pts": [[round(p[0], 2), round(p[1], 2)] for p in sm],
                "side": int(sgn),
                "width": round(width, 2),
                "gutter": 0.24 if width >= 1.6 else 0.0,
                "L": 0.0,
            })
    return runs


def main():
    global FSB
    fsb = FSBSurfaceSampler(load_tiles(), 6350.0, -7940.0, roi=(5980.0, 6720.0, -8420.0, -7460.0), cell_size=4.0)
    FSB = fsb
    D = json.load(open(os.path.join(SDIR, "build", "ks055_cycle3_data.json")))
    c2 = json.load(open(os.path.join(SDIR, "build", "ks055_cycle2_data.json")))
    tl = json.load(open(os.path.join(SDIR, "build", "ks055_cycle2_trees_lamps.json")))
    fj = json.load(open(os.path.join(SDIR, "build", "fsb_sector.json")))

    # ---------------- 1. Sidewalks ----------------
    print("=== Sidewalks ===")
    steps = {}
    for k, runs in D["sidewalks"].items():
        for ri, r in enumerate(runs):
            steps[(k, ri)] = r.get("L", 0)
    all_runs = []
    for k, runs in D["sidewalks"].items():
        for ri, r in enumerate(runs):
            pts = [tuple(p) for p in r["pts"]]
            side, width, gutter = int(r["side"]), float(r["width"]), float(r.get("gutter", 0.0))
            if k == "east" and ri == 1:
                step = 1.4
            elif width < 1.3:
                step = 2.2
            else:
                step = 2.4
            res = trim_resample_run(pts, side, width, gutter, None, step)
            for q in res:
                mid = q["pts"][len(q["pts"]) // 2]
                q["box"] = box_key(mid[0], mid[1])
                q["src"] = f"{k}[{ri}]"
                all_runs.append(q)

    # add new validated runs along Mombachstrasse north & Wolfhager Str
    gt = kbk.load_sector_gt("KS-055")
    import prep_ks055_cycle3 as P
    blds_raw = [(b["polygon_world"], b.get("cx", 0.0), b.get("cz", 0.0)) for b in gt["buildings"] if len(b.get("polygon_world") or []) >= 3]
    blds = [(poly, min(p[0] for p in poly), max(p[0] for p in poly), min(p[1] for p in poly), max(p[1] for p in poly)) for poly, _, _ in blds_raw]
    P._populate_bld_grid(blds)
    ed = {rd["edge_id"]: rd for rd in fj["road_edges"]}
    for eid, want_sides in ((62887, (-1.0,)), (62886, (-1.0,)), (62885, (-1.0,)),
                            (69283, (1.0,)), (15167, (1.0,)), (114569, (1.0,)), (116550, (1.0,))):
        rd = ed.get(eid)
        if not rd:
            continue
        pts = [(p[0], p[2]) for p in rd["pts"]]
        rruns = build_run_relaxed(fsb, pts, lambda x, z, m: P._near_building(x, z, blds, margin=m))
        for r in rruns:
            if r["side"] not in want_sides:
                continue
            res = trim_resample_run([tuple(p) for p in r["pts"]], r["side"], r["width"], r["gutter"], None, 2.6)
            for q in res:
                mid = q["pts"][len(q["pts"]) // 2]
                q["box"] = box_key(mid[0], mid[1])
                # avoid duplicating an existing nearby run (same side)
                dup = False
                for exr in all_runs:
                    if exr["box"] == q["box"] and abs(exr["side"]) == abs(q["side"]) and exr["side"] == q["side"]:
                        em = exr["pts"][len(exr["pts"]) // 2]
                        if math.hypot(em[0] - mid[0], em[1] - mid[1]) < 3.5:
                            dup = True
                            break
                        # overlapping endpoints check
                        if min(math.hypot(p1[0] - p2[0], p1[1] - p2[1]) for p1 in exr["pts"][::max(1, len(exr["pts"]) // 5)] for p2 in q["pts"][::max(1, len(q["pts"]) // 5)]) < 2.0:
                            dup = True
                            break
                if dup:
                    continue
                q["src"] = f"edge{eid}"
                q["edge_id"] = eid
                all_runs.append(q)
    sw_by_box = {k: [] for k in BOXES}
    for r in all_runs:
        sw_by_box[r["box"]].append(r)
    for k in BOXES:
        tot = sum(r["L"] for r in sw_by_box[k])
        pts = sum(len(r["pts"]) for r in sw_by_box[k])
        print(f"  {k}: {len(sw_by_box[k])} runs, L={tot:.0f}m, pts={pts}")
        for r in sw_by_box[k]:
            print(f"    L={r['L']:5.1f} side={r['side']:2d} w={r['width']:.2f} gut={r['gutter']:.2f} n={len(r['pts']):2d} src={r.get('src')} {r['pts'][0]}->{r['pts'][-1]}")

    # ---------------- 2. Trees & Lamps ----------------
    trees_by_box = {k: [] for k in BOXES}
    lamps_by_box = {k: [] for k in BOXES}
    for t in tl["trees"]:
        k = box_key(t["x"], t["z"])
        trees_by_box[k].append(t)
    for l in tl["lamps"]:
        k = box_key(l[0], l[1])
        lamps_by_box[k].append(l)
    print("\nTrees per box:", {k: len(v) for k, v in trees_by_box.items()})
    print("Lamps per box:", {k: len(v) for k, v in lamps_by_box.items()})
    # min lamp separation per box
    for k, lps in lamps_by_box.items():
        mn = 999
        for i in range(len(lps)):
            for j in range(i + 1, len(lps)):
                mn = min(mn, math.hypot(lps[i][0] - lps[j][0], lps[i][1] - lps[j][1]))
        print(f"  {k} min lamp sep {mn:.1f}")

    # ---------------- 3. Hedges ----------------
    def h_corners_ok(h, k, margin=0.10):
        bx = BOXES[k]
        x0, z0, x1, z1 = h["x0"], h["z0"], h["x1"], h["z1"]
        w = float(h.get("width", 1.30)) * 0.5
        L = math.hypot(x1 - x0, z1 - z0) or 1.0
        nx, nz = -(z1 - z0) / L, (x1 - x0) / L
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            for s in (-w, 0.0, w):
                qx, qz = px + nx * s, pz + nz * s
                if not (bx[0] + margin <= qx <= bx[1] - margin and bx[2] + margin <= qz <= bx[3] - margin):
                    return False
                if is_asphalt(fsb, qx, qz):
                    return False
        return True

    hedges_by_box = {k: [] for k in BOXES}
    for ok_, lst in c2["hedges"].items():
        for h in lst:
            k = box_key(h["cx"], h["cz"])
            hh = dict(h)
            hh["height"] = 1.16
            hh["width"] = 1.30
            hh["src"] = f"c2_{ok_}"
            if h_corners_ok(hh, k, 0.12):
                hedges_by_box[k].append(hh)
            else:
                print(f"  drop old hedge {ok_}->{k} {h['cx']},{h['cz']}")
    for k, lst in D["curbside_hedges"].items():
        for h in lst:
            kk = box_key(h["cx"], h["cz"])
            hh = dict(h)
            hh["height"] = 1.20
            hh["width"] = 1.32
            if h_corners_ok(hh, kk, 0.12):
                hedges_by_box[kk].append(hh)
            else:
                print(f"  drop curbside hedge {k}->{kk} {h['cx']},{h['cz']}")
    for h in D["park_hedges"]:
        kk = box_key(h["cx"], h["cz"])
        hh = dict(h)
        hh["height"] = 1.22
        hh["width"] = 1.32
        if kk == "mid" and h_corners_ok(hh, kk, 0.12):
            hedges_by_box[kk].append(hh)
        else:
            print(f"  drop park hedge -> {kk} {h['cx']},{h['cz']}")
    print("Hedges per box:", {k: len(v) for k, v in hedges_by_box.items()})

    # ---------------- 4. Cars / Bikes ----------------
    def dist_pt_seg(px, pz, ax, az, bx, bz):
        vx, vz = bx - ax, bz - az
        L2 = vx * vx + vz * vz
        if L2 < 1e-12:
            return math.hypot(px - ax, pz - az)
        t = max(0.0, min(1.0, ((px - ax) * vx + (pz - az) * vz) / L2))
        return math.hypot(px - (ax + vx * t), pz - (az + vz * t))

    all_sw_ribbons = []
    for r in all_runs:
        nr = polyline_normals([tuple(p) for p in r["pts"]])
        sgn = 1.0 if r["side"] >= 0 else -1.0
        p0s = []
        p1s = []
        for i, p in enumerate(r["pts"]):
            nx, nz = nr[i][0] * sgn, nr[i][1] * sgn
            p0s.append((p[0], p[1]))
            p1s.append((p[0] + nx * (0.16 + r["width"] + r["gutter"]), p[1] + nz * (0.16 + r["width"] + r["gutter"])))
        all_sw_ribbons.append((p0s, p1s, r["box"]))

    def near_final_sidewalk(x, z, margin=0.35):
        for p0s, p1s, bk in all_sw_ribbons:
            for i in range(len(p0s) - 1):
                d = dist_pt_seg(x, z, p0s[i][0], p0s[i][1], p0s[i + 1][0], p0s[i + 1][1])
                if d < margin:
                    return True
                d2 = dist_pt_seg(x, z, p1s[i][0], p1s[i][1], p1s[i + 1][0], p1s[i + 1][1])
                if d2 < margin:
                    return True
                # check lateral mid band
                mx0, mz0 = 0.5 * (p0s[i][0] + p1s[i][0]), 0.5 * (p0s[i][1] + p1s[i][1])
                mx1, mz1 = 0.5 * (p0s[i + 1][0] + p1s[i + 1][0]), 0.5 * (p0s[i + 1][1] + p1s[i + 1][1])
                d3 = dist_pt_seg(x, z, mx0, mz0, mx1, mz1)
                if d3 < (margin + 0.6):
                    return True
        return False

    def car_valid(x, z, yaw_deg, style="sedan"):
        k = box_key(x, z)
        bx = BOXES[k]
        L, W = (4.46, 1.80) if style != "van" else (4.95, 1.95)
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        ys = []
        for iu in (-0.5, -0.25, 0.0, 0.25, 0.5):
            for iv in (-0.5, 0.0, 0.5):
                lx, ly = iu * L, iv * W
                dx = lx * c - ly * s
                dz = -(lx * s + ly * c)
                px, pz = x + dx, z + dz
                if not (bx[0] + 0.35 <= px <= bx[1] - 0.35 and bx[2] + 0.35 <= pz <= bx[3] - 0.35):
                    return None
                if not clear_asph(fsb, px, pz, 0.18):
                    return None
                if P._near_building(px, pz, blds, margin=0.7):
                    return None
                if near_final_sidewalk(px, pz, 0.35):
                    return None
                # hub platforms / masts
                for nm, st in D["hub_plats"].items():
                    for q in st:
                        if math.hypot(px - q["c"][0], pz - q["c"][1]) < q["hw"] + 0.8:
                            return None
                for nm in ("masts_cw", "masts_ce", "masts_w"):
                    for mp in D[nm]:
                        for side in ("m_a", "m_b"):
                            if math.hypot(px - mp[side][0], pz - mp[side][1]) < 1.4:
                                return None
                ys.append(sample_ground_y(fsb, px, pz))
        if max(ys) - min(ys) > 0.028:
            return None
        # avoid trees
        for t in tl["trees"]:
            if math.hypot(x - t["x"], z - t["z"]) < 3.0:
                return None
        for l in tl["lamps"]:
            if math.hypot(x - l[0], z - l[1]) < 2.2:
                return None
        return round(max(ys), 3)

    cars_by_box = {k: [] for k in BOXES}
    # reassign curated car spots
    for ok_, lst in D["car_spots"].items():
        for sp in lst:
            x, z, yaw, gy, st = sp
            k = box_key(x, z)
            gy2 = car_valid(x, z, yaw, st)
            if gy2 is not None and len(cars_by_box[k]) < 2:
                cars_by_box[k].append([x, z, yaw, gy2, st])
            else:
                print(f"  car spot invalid/overflow {ok_}->{k} {sp[:2]} gy2={gy2}")
    # fill missing car spots by local candidate scan
    road_tan_pts = []
    for rd in fj["road_edges"]:
        if rd.get("width_m", 0) >= 4.5:
            p2 = [(p[0], p[2]) for p in rd["pts"]]
            for i in range(len(p2) - 1):
                road_tan_pts.append((p2[i][0], p2[i][1], p2[i + 1][0] - p2[i][0], p2[i + 1][1] - p2[i][1]))

    def nearest_road_yaws(x, z):
        best = []
        for ax, az, dx, dz in road_tan_pts:
            if math.hypot(ax - x, az - z) > 18:
                continue
            ln = math.hypot(dx, dz) or 1.0
            best.append((math.degrees(math.atan2(-dz / ln, dx / ln)), math.hypot(ax - x, az - z)))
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
        for x in range(int(bx[0]) + 12, int(bx[1]) - 12, 6):
            for z in range(int(bx[2]) + 12, int(bx[3]) - 12, 6):
                if is_asphalt(fsb, x, z):
                    continue
                # curbside-ish: near asphalt within 5m
                if not any(is_asphalt(fsb, x + ox, z + oz) for ox, oz in ((4, 0), (-4, 0), (0, 4), (0, -4), (5.5, 0), (-5.5, 0), (0, 5.5), (0, -5.5))):
                    continue
                if near_final_sidewalk(x, z, 1.5):
                    continue
                if any(math.hypot(x - s[0], z - s[1]) < 14 for s in cars_by_box[k]):
                    continue
                bd = P._bldg_near_dist(x, z, blds, max_r=26.0)
                if bd < 2.0 or bd > 20.0:
                    continue
                cands.append((abs(bd - 8.0), x, z))
        cands.sort()
        for _, x, z in cands:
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
                if cars_by_box[k] and cars_by_box[k][-1][0] == x and cars_by_box[k][-1][1] == z:
                    break
    print("Cars per box:", {k: [(c[0], c[1], c[4]) for c in v] for k, v in cars_by_box.items()})

    def bike_valid(x, z, yaw_deg):
        k = box_key(x, z)
        bx = BOXES[k]
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        ys = []
        for lx in (-1.05, 0.0, 1.05):
            for ly in (-0.38, 0.0, 0.38):
                px = x + lx * c - ly * s
                pz = z - (lx * s + ly * c)
                if not (bx[0] + 0.22 <= px <= bx[1] - 0.22 and bx[2] + 0.22 <= pz <= bx[3] - 0.22):
                    return None
                if not clear_asph(fsb, px, pz, 0.12):
                    return None
                if P._near_building(px, pz, blds, margin=0.45):
                    return None
                for t in tl["trees"]:
                    if math.hypot(px - t["x"], pz - t["z"]) < 1.25:
                        return None
                ys.append(sample_ground_y(fsb, px, pz))
        if max(ys) - min(ys) > 0.12:
            return None
        return round(max(ys), 3)

    bike_by_box = {k: [] for k in BOXES}
    for ok_, lst in D["bike_spots"].items():
        for sp in lst:
            x, z, yaw, gy = sp
            k = box_key(x, z)
            gy2 = bike_valid(x, z, yaw)
            if gy2 is None:
                yaws = nearest_road_yaws(x, z)
                for yy in yaws:
                    gy2 = bike_valid(x, z, yy)
                    if gy2 is not None:
                        yaw = round(yy, 1)
                        break
            if gy2 is not None and len(bike_by_box[k]) < 3:
                if not any(math.hypot(x - b[0], z - b[1]) < 7.0 for b in bike_by_box[k]):
                    bike_by_box[k].append([x, z, yaw, gy2])
                else:
                    print(f"  bike overlap {ok_}->{k} {x},{z}")
            else:
                print(f"  bike drop {ok_}->{k} {x},{z} gy2={gy2}")
    # fill boxes with <2 bikes by scanning near buildings/sidewalks
    for k in BOXES:
        if len(bike_by_box[k]) >= 2:
            continue
        bx = BOXES[k]
        cands = []
        for x in range(int(bx[0]) + 8, int(bx[1]) - 8, 5):
            for z in range(int(bx[2]) + 8, int(bx[3]) - 8, 5):
                if is_asphalt(fsb, x, z):
                    continue
                if not near_final_sidewalk(x, z, 2.4):
                    continue
                bd = P._bldg_near_dist(x, z, blds, max_r=14.0)
                if bd < 1.0 or bd > 12.0:
                    continue
                if any(math.hypot(x - b[0], z - b[1]) < 7.0 for b in bike_by_box[k]):
                    continue
                if any(math.hypot(x - c[0], z - c[1]) < 6.0 for c in cars_by_box[k]):
                    continue
                cands.append((abs(bd - 4.0), x, z))
        cands.sort()
        for _, x, z in cands:
            if len(bike_by_box[k]) >= 2:
                break
            for yy in nearest_road_yaws(x, z):
                gy2 = bike_valid(x, z, yy)
                if gy2 is not None:
                    bike_by_box[k].append([x, z, round(yy, 1), gy2])
                    print(f"  NEW bike {k}: {[x, z, round(yy, 1), gy2]}")
                    break
    print("Bikes per box:", {k: len(v) for k, v in bike_by_box.items()})
    print("Bike spots:", bike_by_box)

    # ---------------- 5. Park paths / benches / flowers ----------------
    park_paths = D["park_paths"]
    # add connector to Mombach north side near new sidewalk (validate)
    conn_cands = [
        [(6158.0, -7986.0), (6161.0, -7990.0), (6164.0, -7994.0), (6167.0, -7997.5)],
        [(6164.0, -7986.0), (6166.0, -7990.0), (6168.0, -7994.0), (6170.0, -7997.0)],
    ]
    extra_paths = []
    for cand in conn_cands:
        dens = resample(cand, 1.2)
        ok = True
        for p in dens:
            if is_asphalt(fsb, p[0], p[1]) or P._near_building(p[0], p[1], blds, margin=0.8):
                ok = False
                break
            for ox, oz in ((0.9, 0), (-0.9, 0), (0, 0.9), (0, -0.9)):
                if is_asphalt(fsb, p[0] + ox, p[1] + oz):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            extra_paths.append([[round(p[0], 2), round(p[1], 2)] for p in dens])
            print(f"  added park connector {cand[0]}->{cand[-1]}")
            break
    park_paths = list(park_paths) + extra_paths

    old_benches = [(6103.0, -7935.0), (6143.0, -7932.0), (6183.0, -7928.0), (6123.0, -7980.0)]
    benches = []
    for b in D["bench_spots"]:
        x, z, yaw, gy = b
        k = box_key(x, z)
        if k != "mid":
            continue
        if BOXES["mid"][0] + 1.0 > x or x > BOXES["mid"][1] - 1.0:
            continue
        if any(math.hypot(x - t["x"], z - t["z"]) < 2.6 for t in tl["trees"]):
            print(f"  drop bench near tree {b[:2]}")
            continue
        if any(math.hypot(x - l[0], z - l[1]) < 2.6 for l in tl["lamps"]):
            print(f"  drop bench near lamp {b[:2]}")
            continue
        if any(math.hypot(x - ob[0], z - ob[1]) < 7.0 for ob in old_benches):
            print(f"  drop bench near old bench {b[:2]}")
            continue
        if any(math.hypot(x - bb[0], z - bb[1]) < 7.0 for bb in benches):
            continue
        # validate footprint clear asphalt and flat
        rad = math.radians(yaw)
        c, s = math.cos(rad), math.sin(rad)
        ys = []
        ok = True
        for lx in (-0.85, 0.0, 0.85):
            for ly in (-0.30, 0.0, 0.30):
                px = x + lx * c - ly * s
                pz = z - (lx * s + ly * c)
                if not clear_asph(fsb, px, pz, 0.10) or P._near_building(px, pz, blds, margin=0.8):
                    ok = False
                    break
                ys.append(sample_ground_y(fsb, px, pz))
            if not ok:
                break
        if not ok or max(ys) - min(ys) > 0.08:
            print(f"  drop bench bad ground/asph {b[:2]}")
            continue
        benches.append([round(x, 2), round(z, 2), yaw, round(max(ys), 3)])
    print("New park benches:", len(benches), benches)

    flowers = []
    for f in D["flower_spots"]:
        x, z, rad_f = f
        k = box_key(x, z)
        if k != "mid":
            continue
        if any(math.hypot(x - bb[0], z - bb[1]) < 1.55 for bb in benches):
            continue
        if any(math.hypot(x - ob[0], z - ob[1]) < 1.55 for ob in old_benches):
            continue
        if any(math.hypot(x - h["cx"], z - h["cz"]) < 1.6 for h in hedges_by_box["mid"]):
            continue
        if any(math.hypot(x - t["x"], z - t["z"]) < 0.9 for t in tl["trees"]):
            pass
        ok = True
        for ox, oz in ((0, 0), (rad_f * 0.8, 0), (-rad_f * 0.8, 0), (0, rad_f * 0.8), (0, -rad_f * 0.8)):
            if not clear_asph(fsb, x + ox, z + oz, 0.10):
                ok = False
                break
        if ok:
            flowers.append([round(x, 2), round(z, 2), rad_f])
    print("Park flower beds:", len(flowers))

    # ---------------- 6. Hub platforms & masts ----------------
    hub_out = {}
    for nm, st in D["hub_plats"].items():
        # determine track side
        hits = {1: 0, -1: 0}
        for s in st:
            c, n, hw = s["c"], s["n"], s["hw"]
            for sgn in (1, -1):
                for dd in (0.5, 1.2, 2.0):
                    if is_asphalt(fsb, c[0] + n[0] * sgn * (hw + dd), c[1] + n[1] * sgn * (hw + dd)):
                        hits[sgn] += 1
        ts = 1 if hits[1] >= hits[-1] else -1
        stations = []
        for s in st:
            c, t, n, hw = s["c"], s["t"], s["n"], s["hw"]
            gys = [s["gy"]]
            rys = []
            for sgn in (1, -1):
                for dd in (0.4, 1.0):
                    x = c[0] + n[0] * sgn * (hw + dd)
                    z = c[1] + n[1] * sgn * (hw + dd)
                    if is_asphalt(fsb, x, z):
                        try:
                            rys.append(float(fsb.surface_y(x, z, mode="road")))
                        except Exception:
                            rys.append(float(sample_ground_y(fsb, x, z)))
            top_raw = max([s["gy"]] + rys) + 0.17
            stations.append({
                "c": c, "t": t, "n": n, "hw": hw, "gy": s["gy"],
                "top_y": round(top_raw, 3),
            })
        # smooth top_y along platform
        tops = [q["top_y"] for q in stations]
        for _ in range(2):
            nt = list(tops)
            for i in range(1, len(tops) - 1):
                nt[i] = round(0.25 * tops[i - 1] + 0.5 * tops[i] + 0.25 * tops[i + 1], 3)
            tops = nt
        for i, q in enumerate(stations):
            q["top_y"] = tops[i]
        # remove stations not in center_w box (with margin)
        bx = BOXES["center_w"]
        stations = [q for q in stations if bx[0] + 0.5 <= q["c"][0] <= bx[1] - 0.5 and bx[2] + 0.5 <= q["c"][1] <= bx[3] - 0.5]
        hub_out[nm] = {"track_side": ts, "stations": stations}
        print(f"Hub {nm}: {len(stations)} stations ts={ts} top_y {min(q['top_y'] for q in stations)}..{max(q['top_y'] for q in stations)}")
        # shelter placement candidates on platform: contiguous 4 stations with full clear + roof width
        for i in range(1, len(stations) - 2):
            s = stations[i]
            c, t, n, hw = s["c"], s["t"], s["n"], s["hw"]
            # local frame as add_bus_shelter: +X along t, +Y = -ts*n? choose shelter on non-track side? We'll store candidates
            ok = True
            for su in (-1.35, 0.0, 1.35):
                for sv in (-0.8, 0.0, 0.8):
                    px = c[0] + t[0] * su + n[0] * sv
                    pz = c[1] + t[1] * su + n[1] * sv
                    if is_asphalt(fsb, px, pz):
                        ok = False
            s["shelter_ok"] = ok
        print("  shelter indices:", [i for i, q in enumerate(stations) if q.get("shelter_ok")])

    # masts: validate box assignment
    masts_out = {"masts_w": [], "masts_cw": [], "masts_ce": []}
    for nm in ("masts_w", "masts_cw", "masts_ce"):
        for mp in D[nm]:
            k = box_key(mp["m_a"][0], mp["m_a"][1])
            if box_key(mp["m_b"][0], mp["m_b"][1]) != k:
                print(f"  DROP mast pair crosses boxes {nm} {mp['m_a']} {mp['m_b']}")
                continue
            masts_out.setdefault(k, []).append(mp)
    print("Masts per box:", {k: len(v) for k, v in masts_out.items()})

    out = {
        "boxes": {k: list(v) for k, v in BOXES.items()},
        "sidewalks": sw_by_box,
        "trees": trees_by_box,
        "lamps": lamps_by_box,
        "hedges": hedges_by_box,
        "cars": cars_by_box,
        "bikes": bike_by_box,
        "park_paths": park_paths,
        "benches": benches,
        "flowers": flowers,
        "lawn_cells": c2.get("lawn_quads", []),
        "hub_plats": hub_out,
        "masts": masts_out,
        "zebras": c2.get("zebras", {}),
    }
    outp = os.path.join(SDIR, "build", "ks055_cycle3_final.json")
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print("WROTE", outp)


if __name__ == "__main__":
    main()
