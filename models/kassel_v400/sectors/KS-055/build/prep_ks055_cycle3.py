#!/usr/bin/env python3
"""Precompute Cycle 3 live-FSB-validated data for KS-055 (6-GLB balanced partition):
- Extended & refined continuous sidewalks (Mombachstrasse north, Wolfhager Strasse, residential fronts)
- Validated curbside parked-car spots & bike racks (exclude Nordstadtpark, strict off-asphalt & flatness)
- Park connector paths, gentle-slope benches, flower beds, thicker path-edge hedges
- Erzberger tram hub platform centerlines (real FSB platform polygons), shelter/furniture spots, mast pairs
Saves build/ks055_cycle3_data.json
"""
import json
import math
import os
import sys
import unicodedata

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

BOXES = {
    "west": (6000.0, 6268.0, -7860.0, -7480.0),
    "center_w": (6268.0, 6360.0, -7860.0, -7480.0),
    "center_e": (6360.0, 6480.0, -7860.0, -7480.0),
    "east": (6480.0, 6700.0, -7860.0, -7480.0),
    "mid": (6000.0, 6700.0, -8082.0, -7860.0),
    "south": (6000.0, 6700.0, -8400.0, -8082.0),
}


def _load_tiles():
    sec = json.load(open(os.path.join(BT, "kassel_v400", "kassel_100_sectors.json")))
    items = sec.get("sectors", sec)
    ks = [x for x in items if x.get("id") == "KS-055"][0] if isinstance(items, list) else items["KS-055"]
    return ks.get("tiles") or [[412, 383], [412, 384], [412, 385], [413, 383], [413, 384], [413, 385]]


def _box_key(wx, wz):
    if wz >= -7860.0:
        if wx < 6268.0:
            return "west"
        if wx < 6360.0:
            return "center_w"
        if wx < 6480.0:
            return "center_e"
        return "east"
    if wz >= -8082.0:
        return "mid"
    return "south"


def _ascii_low(s):
    try:
        s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")
    except Exception:
        pass
    return s.lower()


def _resample_polyline(pts, step=1.5):
    out = []
    for i in range(len(pts) - 1):
        ax, az = float(pts[i][0]), float(pts[i][1])
        bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(L / step)))
        for k in range(n):
            t = k / float(n)
            out.append((ax + (bx - ax) * t, az + (bz - az) * t))
    out.append((float(pts[-1][0]), float(pts[-1][1])))
    return out


def _arclen_resample(pts, step=1.25):
    if not pts:
        return []
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < 1e-4:
        return list(pts)
    n = max(1, int(round(total / step)))
    out = []
    j = 0
    for k in range(n + 1):
        s = total * k / float(n)
        while j < len(cum) - 2 and cum[j + 1] < s:
            j += 1
        seg = max(1e-9, cum[j + 1] - cum[j])
        t = (s - cum[j]) / seg
        out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * t,
                    pts[j][1] + (pts[j + 1][1] - pts[j][1]) * t))
    return out


def _pt_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = float(poly[i][0]), float(poly[i][1])
        xj, zj = float(poly[j][0]), float(poly[j][1])
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _dist_pt_seg(px, pz, ax, az, bx, bz):
    vx, vz = bx - ax, bz - az
    L2 = vx * vx + vz * vz
    if L2 < 1e-12:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * vx + (pz - az) * vz) / L2))
    return math.hypot(px - (ax + vx * t), pz - (az + vz * t))


def _dist_to_poly_edge(x, z, poly):
    n = len(poly)
    best = 1e18
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        d = _dist_pt_seg(x, z, float(a[0]), float(a[1]), float(b[0]), float(b[1]))
        if d < best:
            best = d
    return best


_BLD_GRID = {}


def _populate_bld_grid(blds):
    _BLD_GRID.clear()
    cell = 40.0
    for idx, (poly, x0, x1, z0, z1) in enumerate(blds):
        ix0 = int(math.floor((x0 - 6000.0) / cell))
        ix1 = int(math.floor((x1 - 6000.0) / cell))
        iz0 = int(math.floor((z0 + 8400.0) / cell))
        iz1 = int(math.floor((z1 + 8400.0) / cell))
        for ix in range(ix0, ix1 + 1):
            for iz in range(iz0, iz1 + 1):
                _BLD_GRID.setdefault((ix, iz), []).append(blds[idx])


def _near_building(x, z, blds, margin=0.6):
    cell = 40.0
    ix = int(math.floor((x - 6000.0) / cell))
    iz = int(math.floor((z + 8400.0) / cell))
    cand = _BLD_GRID.get((ix, iz))
    if cand is None:
        return False
    for poly, x0, x1, z0, z1 in cand:
        if x < x0 - margin or x > x1 + margin or z < z0 - margin or z > z1 + margin:
            continue
        if _pt_in_poly(x, z, poly):
            return True
        if _dist_to_poly_edge(x, z, poly) < margin:
            return True
    return False


def _bldg_near_dist(x, z, blds, max_r=18.0):
    cell = 40.0
    ix = int(math.floor((x - 6000.0) / cell))
    iz = int(math.floor((z + 8400.0) / cell))
    best = 1e9
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            cand = _BLD_GRID.get((ix + dx, iz + dz), ())
            for poly, x0, x1, z0, z1 in cand:
                if x < x0 - max_r or x > x1 + max_r or z < z0 - max_r or z > z1 + max_r:
                    continue
                if _pt_in_poly(x, z, poly):
                    return 0.0
                d = _dist_to_poly_edge(x, z, poly)
                if d < best:
                    best = d
    return best


def _clear_asphalt(fsb, x, z, pad=0.12):
    for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad)):
        if is_asphalt(fsb, x + ox, z + oz):
            return False
    return True


def _norm_angle_diff_deg(a, b):
    d = (a - b + 180.0) % 360.0 - 180.0
    return abs(d)


def _build_sidewalk_run(fsb, road_pts, blds, w_max=2.05, step=1.6):
    """Generate validated sidewalk runs along both sides of a road polyline."""
    center = _resample_polyline(road_pts, step=step)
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
            if not _clear_asphalt(fsb, ex, ez, pad=0.05):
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
                # stop width only at building if we have at least 1.25m; allow going up to wall - 0.25m
                if _near_building(px, pz, blds, margin=0.22):
                    break
                w += 0.15
            if w_avail < 1.08:
                stations.append(None)
                continue
            gy = sample_ground_y(fsb, ex, ez)
            stations.append({
                "e": (ex, ez), "out": (nx, nz), "w_avail": w_avail,
                "ang": ang, "c": (cx, cz), "gy": gy,
            })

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
                if _norm_angle_diff_deg(cur["ang"], prev["ang"]) > 38.0:
                    break
                if math.hypot(cur["e"][0] - prev["e"][0], cur["e"][1] - prev["e"][1]) > 4.2:
                    break
                run.append(cur)
                i += 1
            run_len = sum(math.hypot(run[k + 1]["e"][0] - run[k]["e"][0], run[k + 1]["e"][1] - run[k]["e"][1])
                          for k in range(len(run) - 1))
            if run_len < 16.0 or len(run) < 6:
                continue
            ws = sorted(r["w_avail"] for r in run)
            w_q = ws[int(len(ws) * 0.15)]
            width = min(2.0, max(1.15, math.floor(w_q * 4.0) / 4.0))
            good = [r for r in run if r["w_avail"] >= width - 0.01]
            if len(good) < 6:
                continue
            edge_pts = [r["e"] for r in good]
            dens = _arclen_resample(edge_pts, step=1.20)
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
                if is_asphalt(fsb, sm[k][0], sm[k][1]) or not _clear_asphalt(fsb, sm[k][0], sm[k][1], pad=0.04):
                    ok = False
                    break
                # check lateral band up to width - 0.04 (since edge point is already +0.14 off asphalt and add_sidewalk adds 0.06 more)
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
                    if not _clear_asphalt(fsb, sm[k][0], sm[k][1], pad=0.04):
                        ok2 = False
                        break
                    bx_, bz_ = sm[k][0] + ox * width2, sm[k][1] + oz * width2
                    if is_asphalt(fsb, bx_, bz_):
                        ok2 = False
                        break
                if not ok2:
                    continue
                width = width2
            gys = [sample_ground_y(fsb, p[0], p[1]) for p in sm]
            dslopes = []
            for k in range(len(sm) - 1):
                ds = max(0.5, math.hypot(sm[k + 1][0] - sm[k][0], sm[k + 1][1] - sm[k][1]))
                dslopes.append(abs(gys[k + 1] - gys[k]) / ds)
            max_slope = max(dslopes) if dslopes else 0.0
            if max_slope > 0.036 or (max(gys) - min(gys)) > 2.8:
                continue
            runs.append({
                "pts": [[round(p[0], 2), round(p[1], 2)] for p in sm],
                "side": int(sgn),
                "width": round(width, 2),
                "gutter": 0.24 if width >= 1.6 else 0.0,
                "max_slope": round(max_slope, 4),
                "L": round(sum(math.hypot(sm[k + 1][0] - sm[k][0], sm[k + 1][1] - sm[k][1]) for k in range(len(sm) - 1)), 1),
                "avg_gy": round(sum(gys) / len(gys), 2),
            })
    return runs


def _clip_run_to_boxes(run):
    pts = [tuple(p) for p in run["pts"]]
    side, width, gutter = run["side"], run["width"], run["gutter"]
    out = []
    seg = []
    cur_key = None
    for p in pts:
        k = _box_key(p[0], p[1])
        if cur_key is None:
            cur_key = k
            seg = [p]
        elif k == cur_key:
            seg.append(p)
        else:
            if len(seg) >= 7:
                out.append((cur_key, seg))
            seg = [p]
            cur_key = k
    if cur_key is not None and len(seg) >= 7:
        out.append((cur_key, seg))
    res = []
    for k, s_pts in out:
        L = sum(math.hypot(s_pts[i + 1][0] - s_pts[i][0], s_pts[i + 1][1] - s_pts[i][1]) for i in range(len(s_pts) - 1))
        if L < 10.0:
            continue
        res.append((k, {
            "pts": [[round(p[0], 2), round(p[1], 2)] for p in s_pts],
            "side": side, "width": width, "gutter": gutter, "L": round(L, 1),
        }))
    return res


def _smooth_sidewalk_pts(fsb, pts, step=1.0, smooth_iters=2):
    sm = _arclen_resample(pts, step=step)
    if len(sm) < 4:
        return None
    for _ in range(smooth_iters):
        nxt = list(sm)
        for k in range(1, len(sm) - 1):
            nxt[k] = (0.25 * sm[k - 1][0] + 0.5 * sm[k][0] + 0.25 * sm[k + 1][0],
                      0.25 * sm[k - 1][1] + 0.5 * sm[k][1] + 0.25 * sm[k + 1][1])
        sm = nxt
    if all(not is_asphalt(fsb, p[0], p[1]) and _clear_asphalt(fsb, p[0], p[1], 0.05) for p in sm):
        return [[round(p[0], 2), round(p[1], 2)] for p in sm]
    return [[round(p[0], 2), round(p[1], 2)] for p in _arclen_resample(pts, step=step)]


def _compute_hub_platforms(fsb):
    """Extract real FSB Erzberger tram platforms as terrain-following centerlines with local clear widths."""
    fj = json.load(open(os.path.join(SDIR, "build", "fsb_sector.json")))
    out = {}
    # platform 0: long straight-ish polygon
    pts0 = fj["stops"]["platforms"][0]["pts"]
    if pts0[0] == pts0[-1]:
        pts0 = pts0[:-1]
    sideA0 = pts0[0:4]
    sideB0 = list(reversed(pts0[4:8]))
    # platform 1: slightly bowed polygon; trace two long opposing chains
    pts1 = fj["stops"]["platforms"][1]["pts"]
    if pts1[0] == pts1[-1]:
        pts1 = pts1[:-1]
    sideA1 = pts1[2:7]
    sideB1 = [pts1[10], pts1[9], pts1[8], pts1[7]]

    def interp(side, t):
        cum = [0.0]
        for i in range(len(side) - 1):
            cum.append(cum[-1] + math.hypot(side[i + 1][0] - side[i][0], side[i + 1][1] - side[i][1]))
        s = t * cum[-1]
        for i in range(len(side) - 1):
            if cum[i] <= s <= cum[i + 1] or i == len(side) - 2:
                u = (s - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
                return (side[i][0] + (side[i + 1][0] - side[i][0]) * u,
                        side[i][1] + (side[i + 1][1] - side[i][1]) * u)
        return side[-1]

    for name, sA, sB, n_st, max_w in (("plat0", sideA0, sideB0, 28, 2.50), ("plat1", sideA1, sideB1, 26, 2.30)):
        # First compute smooth centerline points from matched sides
        cl = []
        for k in range(n_st + 1):
            t = k / float(n_st)
            pa = interp(sA, t)
            pb = interp(sB, t)
            cl.append((0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1])))
        stations = []
        for k in range(n_st + 1):
            cx, cz = cl[k]
            k0 = max(0, k - 1)
            k1 = min(n_st, k + 1)
            tx, tz = cl[k1][0] - cl[k0][0], cl[k1][1] - cl[k0][1]
            tl = math.hypot(tx, tz) or 1.0
            # use normal perpendicular to centerline tangent: (-tz, tx)
            nx, nz = -tz / tl, tx / tl
            if is_asphalt(fsb, cx, cz):
                stations.append(None)
                continue
            d_pos = 0.0
            while d_pos < max_w * 0.5 + 0.6:
                if is_asphalt(fsb, cx + nx * (d_pos + 0.07), cz + nz * (d_pos + 0.07)):
                    break
                d_pos += 0.07
            d_neg = 0.0
            while d_neg < max_w * 0.5 + 0.6:
                if is_asphalt(fsb, cx - nx * (d_neg + 0.07), cz - nz * (d_neg + 0.07)):
                    break
                d_neg += 0.07
            hw = min(max_w * 0.5, d_pos, d_neg)
            if hw < 0.82:
                stations.append(None)
                continue
            gy = sample_ground_y(fsb, cx, cz)
            stations.append({
                "c": [round(cx, 3), round(cz, 3)],
                "n": [round(nx, 4), round(nz, 4)],
                "t": [round(tx / tl, 4), round(tz / tl, 4)],
                "hw": round(hw, 2),
                "gy": round(gy, 2),
            })
        valid_idx = [i for i, s in enumerate(stations) if s is not None and s["hw"] >= 0.88]
        if valid_idx:
            i0, i1 = min(valid_idx), max(valid_idx)
            main = [stations[i] for i in range(i0, i1 + 1) if stations[i] is not None and stations[i]["hw"] >= 0.88]
            out[name] = main
        else:
            out[name] = []
    return out


def _compute_mast_pairs(fsb, blds, box, x_min=6270.0, x_max=6450.0):
    """Find grounded clear mast pairs spanning tram tracks along Erzberger corridor inside box."""
    fj = json.load(open(os.path.join(SDIR, "build", "fsb_sector.json")))
    r613 = [p for p in fj["tram_rails"] if p["rail_idx"] == 613][0]["pts"]
    r692 = [p for p in fj["tram_rails"] if p["rail_idx"] == 692][0]["pts"]

    def interp_near(pts, x, z):
        best = None
        bd = 1e18
        for i in range(len(pts) - 1):
            ax, az = pts[i][0], pts[i][2]
            bx, bz = pts[i + 1][0], pts[i + 1][2]
            vx, vz = bx - ax, bz - az
            L2 = vx * vx + vz * vz
            t = max(0.0, min(1.0, ((x - ax) * vx + (z - az) * vz) / max(1e-9, L2)))
            cx, cz = ax + vx * t, az + vz * t
            d = math.hypot(x - cx, z - cz)
            if d < bd:
                bd = d
                best = (cx, cz)
        return best, bd

    bx0, bx1, bz0, bz1 = box
    pairs = []
    seen = []
    for k in range(1, len(r613) - 1):
        px, _, pz = r613[k]
        if not (x_min <= px <= x_max):
            continue
        p692, d692 = interp_near(r692, px, pz)
        if d692 < 2.0 or d692 > 12.0:
            continue
        vx, vz = p692[0] - px, p692[1] - pz
        vl = math.hypot(vx, vz) or 1.0
        nx, nz = vx / vl, vz / vl

        def find_side(sx, sz, sgn):
            for d in [3.2 + 0.4 * i for i in range(28)]:
                qx = sx + nx * sgn * d
                qz = sz + nz * sgn * d
                if not (bx0 + 2.0 <= qx <= bx1 - 2.0 and bz0 + 2.0 <= qz <= bz1 - 2.0):
                    continue
                if _clear_asphalt(fsb, qx, qz, 0.95) and not _near_building(qx, qz, blds, margin=0.85):
                    return (round(qx, 2), round(qz, 2), round(d, 2))
            return None

        m_a = find_side(px, pz, +1.0)
        m_b = find_side(p692[0], p692[1], -1.0)
        if m_a is None or m_b is None:
            continue
        span = math.hypot(m_a[0] - m_b[0], m_a[1] - m_b[1])
        if span < 5.0 or span > 24.0:
            continue
        if any(math.hypot(m_a[0] - s[0], m_a[1] - s[1]) < 22.0 for s in seen):
            continue
        seen.append((m_a[0], m_a[1]))
        pairs.append({
            "m_a": [m_a[0], m_a[1]],
            "m_b": [m_b[0], m_b[1]],
            "tracks": [[round(px, 2), round(pz, 2)], [round(p692[0], 2), round(p692[1], 2)]],
        })
    return pairs


def main():
    fsb = FSBSurfaceSampler(_load_tiles(), 6350.0, -7940.0, roi=(5980.0, 6720.0, -8420.0, -7460.0), cell_size=4.0)
    fj = json.load(open(os.path.join(SDIR, "build", "fsb_sector.json")))
    c2 = json.load(open(os.path.join(SDIR, "build", "ks055_cycle2_data.json")))
    import kassel_builder_kit as kbk
    gt = kbk.load_sector_gt("KS-055")
    blds_raw = []
    for b in gt["buildings"]:
        poly = b.get("polygon_world") or []
        if len(poly) < 3:
            continue
        blds_raw.append((poly, b.get("cx", 0.0), b.get("cz", 0.0)))
    blds = [(poly, min(p[0] for p in poly), max(p[0] for p in poly), min(p[1] for p in poly), max(p[1] for p in poly)) for poly, _, _ in blds_raw]
    _populate_bld_grid(blds)

    prop_boxes = []
    tree_pts = []
    for gname in ("ks055_schiller_west", "ks055_nord_holland_center", "ks055_schillertor_east",
                  "ks055_nordstadtpark_mid", "ks055_south_mombach"):
        mp = os.path.join(SDIR, "build", gname + "_manifest.json")
        if not os.path.exists(mp):
            continue
        m = json.load(open(mp))
        for cb in m.get("collision_boxes", []):
            if cb.get("kind") != "building":
                prop_boxes.append((cb["aabb"][0], cb["aabb"][1], cb["aabb"][2], cb["aabb"][3], cb.get("kind", "")))
        for t in m.get("tree_instances", []):
            tree_pts.append((float(t["x"]), float(t["z"])))
    print(f"Loaded {len(blds)} buildings, {len(prop_boxes)} prop boxes, {len(tree_pts)} existing trees")

    # ------------------------------------------------------------------
    # 1. Sidewalks: carry over Cycle 2 + smooth east[1] + extend along Mombach/Wolfhager/main
    # ------------------------------------------------------------------
    sidewalk_out = {k: [] for k in BOXES}
    for k, runs in c2["sidewalk_built"].items():
        for i, r in enumerate(runs):
            pts = [tuple(p) for p in r["pts"]]
            if k == "east" and i == 1:
                pts_sm = _smooth_sidewalk_pts(fsb, pts, step=0.85, smooth_iters=3)
                pts_final = [tuple(p) for p in pts_sm]
            else:
                dens = _arclen_resample(pts, step=1.25)
                pts_final = dens
            piece_dict = {
                "pts": [[round(p[0], 2), round(p[1], 2)] for p in pts_final],
                "side": r["side"], "width": r["width"], "gutter": r["gutter"],
                "L": round(sum(math.hypot(pts_final[j + 1][0] - pts_final[j][0], pts_final[j + 1][1] - pts_final[j][1])
                               for j in range(len(pts_final) - 1)), 1),
                "src": f"c2[{i}]",
            }
            for k_piece, piece in _clip_run_to_boxes(piece_dict):
                sidewalk_out[k_piece].append(piece)

    road_cands = []
    for rd in fj.get("road_edges", []):
        pts = rd.get("pts") or []
        if len(pts) < 2 or rd.get("length_m", 0) < 18:
            continue
        x2 = [(p[0], p[2]) for p in pts]
        xs = [p[0] for p in x2]
        zs = [p[1] for p in x2]
        cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
        if cx < 5995 or cx > 6705 or cz < -8405 or cz > -7475:
            continue
        road_cands.append((rd, x2, min(xs), max(xs), min(zs), max(zs)))

    def target_tag(rd, x0, x1, z0, z1):
        cls = str(rd.get("road_class") or "")
        L = float(rd.get("length_m", 0))
        # Mombachstrasse north corridor (z -8100..-7960, x 6040..6470)
        if z1 > -8100 and z0 < -7960 and x1 > 6040 and x0 < 6480 and L >= 22:
            return "mombach_n"
        # Wolfhager Strasse corridor (z -7905..-7755, x 6035..6700)
        if z1 > -7905 and z0 < -7755 and x1 > 6035 and x0 < 6700 and L >= 22:
            return "wolfhager"
        # main residential/tertiary frontages
        if cls in ("primary", "secondary", "tertiary", "residential") and L >= 30 and float(rd.get("width_m", 0)) >= 5.5:
            return "main"
        return None

    def overlaps_existing(run):
        mid = run["pts"][len(run["pts"]) // 2]
        for k_ex, old_runs in sidewalk_out.items():
            for o in old_runs:
                if any(math.hypot(mid[0] - p[0], mid[1] - p[1]) < 5.0 for p in o["pts"][::3]):
                    return True
        return False

    for rd, x2, x0, x1, z0, z1 in road_cands:
        tag = target_tag(rd, x0, x1, z0, z1)
        if tag is None:
            continue
        runs = _build_sidewalk_run(fsb, x2, blds, w_max=2.05, step=1.6)
        for r in runs:
            if overlaps_existing(r):
                continue
            for k_piece, piece in _clip_run_to_boxes(r):
                piece["tag"] = tag
                piece["edge_id"] = rd.get("edge_id")
                sidewalk_out[k_piece].append(piece)
                print(f"  + NEW sidewalk {k_piece}: tag={tag} edge={rd.get('edge_id')} cls={rd.get('road_class')} L={piece['L']} w={piece['width']} side={piece['side']} start={piece['pts'][0]} end={piece['pts'][-1]} sl={r['max_slope']}")
        # Also try reversed polyline (doesn't matter for both sides, already both)

    print("\nSidewalk runs per block:")
    sw_pts_all = []
    for k, runs in sidewalk_out.items():
        print(f"  {k}: {len(runs)} runs, total L={sum(r['L'] for r in runs):.0f}m")
        for r in runs:
            print(f"    L={r['L']:.0f} w={r['width']} side={r['side']} src={r.get('src', r.get('tag', '?'))} start={r['pts'][0]} end={r['pts'][-1]}")
            for p in r["pts"][::2]:
                sw_pts_all.append((p[0], p[1], r["width"], r["side"]))

    # ------------------------------------------------------------------
    # 2. Park connector paths, benches, flower beds, path hedges
    # ------------------------------------------------------------------
    park_paths = [
        [(6066, -7926), (6086, -7918), (6108, -7914), (6132, -7918), (6126, -7928), (6122, -7936), (6130, -7942)],
        [(6132, -7918), (6156, -7928), (6180, -7930), (6204, -7922), (6220, -7912)],
        [(6132, -7956), (6142, -7962), (6152, -7966), (6160, -7972), (6168, -7978), (6164, -7986),
         (6148, -7986), (6136, -7982), (6124, -7974), (6108, -7966), (6098, -7958), (6112, -7960),
         (6124, -7964), (6136, -7964)],
    ]
    connector_cands = [
        [(6136, -7964), (6148, -7966), (6160, -7966)],
        [(6108, -7914), (6106, -7906), (6102, -7900)],
    ]
    valid_paths = []
    for pi, pth in enumerate(park_paths + connector_cands):
        dens = _resample_polyline(pth, step=1.8)
        ok = True
        for k in range(len(dens)):
            p = dens[k]
            if is_asphalt(fsb, p[0], p[1]) or _near_building(p[0], p[1], blds, margin=1.0):
                ok = False
                break
            if k < len(dens) - 1:
                q = dens[k + 1]
                tx, tz = q[0] - p[0], q[1] - p[1]
                tl = math.hypot(tx, tz) or 1.0
                nx, nz = -tz / tl, tx / tl
                for off in (-1.0, 1.0):
                    if is_asphalt(fsb, p[0] + nx * off, p[1] + nz * off):
                        ok = False
                        break
            if not ok:
                break
        if ok:
            valid_paths.append([[round(p[0], 2), round(p[1], 2)] for p in dens])
        else:
            print(f"  path{pi} skipped")
    print(f"Valid park paths: {len(valid_paths)}")

    def bench_flat(x, z, yaw_bl):
        # local bench length 1.8m, depth 0.65m
        rad = math.radians(yaw_bl)
        c, s = math.cos(rad), math.sin(rad)
        ys = []
        for lx in (-0.85, 0.0, 0.85):
            for ly in (-0.30, 0.0, 0.30):
                px = x + lx * c - ly * s
                pz = z - (lx * s + ly * c)
                if not _clear_asphalt(fsb, px, pz, 0.20):
                    return None
                ys.append(sample_ground_y(fsb, px, pz))
        if max(ys) - min(ys) > 0.055:
            return None
        return round(max(ys), 3)

    bench_spots = []
    flower_spots = []
    for pi, pth in enumerate(valid_paths):
        dens = _arclen_resample([tuple(p) for p in pth], step=6.5)
        for si in range(1, len(dens) - 1):
            p = dens[si]
            p0, p1 = dens[si - 1], dens[si + 1]
            tx, tz = p1[0] - p0[0], p1[1] - p0[1]
            tl = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / tl, tx / tl
            for sgn in (+1.0, -1.0):
                bx, bz = p[0] + nx * sgn * 1.85, p[1] + nz * sgn * 1.85
                if _near_building(bx, bz, blds, margin=1.4):
                    continue
                if any(math.hypot(bx - b[0], bz - b[1]) < 11.0 for b in bench_spots):
                    continue
                yaw_bl = round(math.degrees(math.atan2(-tz, tx)) + (180.0 if sgn > 0 else 0.0), 1)
                gy = bench_flat(bx, bz, yaw_bl)
                if gy is not None:
                    bench_spots.append([round(bx, 2), round(bz, 2), yaw_bl, gy])
                fx, fz = p[0] + nx * sgn * 3.6, p[1] + nz * sgn * 3.6
                if (_clear_asphalt(fsb, fx, fz, 1.1) and not _near_building(fx, fz, blds, margin=1.5)
                        and not any(math.hypot(fx - f[0], fz - f[1]) < 8.5 for f in flower_spots)):
                    gys = [sample_ground_y(fsb, fx + ox, fz + oz) for ox, oz in ((0, 0), (0.85, 0), (-0.85, 0), (0, 0.85), (0, -0.85))]
                    if max(gys) - min(gys) <= 0.14:
                        flower_spots.append([round(fx, 2), round(fz, 2), round(0.85, 2)])
    print(f"Park bench spots (gentle slope): {len(bench_spots)}")
    for b in bench_spots:
        print("  bench:", b)
    print(f"Flower bed spots: {len(flower_spots)}")
    for f in flower_spots[:14]:
        print("  flower:", f)

    # Curated park path hedges along gravel walkways (thick width 1.30, height 1.22)
    park_hedges = []
    for pth in valid_paths[:3]:
        dens = _arclen_resample([tuple(p) for p in pth], step=2.0)
        # pick up to 5 segments per path
        step_idx = max(4, len(dens) // 6)
        for i in range(1, len(dens) - 4, step_idx):
            p0, p1 = dens[i], dens[min(len(dens) - 1, i + 3)]
            tx, tz = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(tx, tz)
            if L < 4.0:
                continue
            nx, nz = -tz / L, tx / L
            for sgn in (-1.0, 1.0):
                off = 3.05
                ax, az, bx, bz = p0[0] + nx * sgn * off, p0[1] + nz * sgn * off, p1[0] + nx * sgn * off, p1[1] + nz * sgn * off
                cx, cz = 0.5 * (ax + bx), 0.5 * (az + bz)
                if any(math.hypot(cx - h["cx"], cz - h["cz"]) < 9.0 for h in park_hedges + c2["hedges"].get("mid", [])):
                    continue
                ok = True
                for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                    qx, qz = ax + (bx - ax) * t, az + (bz - az) * t
                    if not (_clear_asphalt(fsb, qx, qz, 1.0) and not _near_building(qx, qz, blds, margin=1.8)):
                        ok = False
                        break
                    # avoid sitting on any gravel path
                    if any(_dist_pt_seg(qx, qz, path[k][0], path[k][1], path[k + 1][0], path[k + 1][1]) < 1.75
                           for path in valid_paths for k in range(len(path) - 1)):
                        ok = False
                        break
                    if not ok:
                        break
                if ok:
                    park_hedges.append({
                        "x0": round(ax, 2), "z0": round(az, 2), "x1": round(bx, 2), "z1": round(bz, 2),
                        "cx": round(cx, 2), "cz": round(cz, 2), "L": round(L, 2),
                        "height": 1.22, "width": 1.32, "src": "park_path",
                    })
                if len(park_hedges) >= 16:
                    break
            if len(park_hedges) >= 16:
                break
        if len(park_hedges) >= 16:
            break
    print(f"Park path hedges (thick): {len(park_hedges)}")

    # ------------------------------------------------------------------
    # 3. Curbside hedges (1-2 per block along sidewalks, width=1.30)
    # ------------------------------------------------------------------
    curbside_hedges = {k: [] for k in BOXES}
    for k, runs in sidewalk_out.items():
        if k == "mid":
            continue  # mid already rich with park hedges + old 5
        cands = []
        for r in runs:
            if r["L"] < 22.0:
                continue
            pts = r["pts"]
            for frac in (0.32, 0.68):
                idx = max(2, min(len(pts) - 4, int(len(pts) * frac)))
                p0, p1 = pts[idx], pts[idx + 2]
                tx, tz = p1[0] - p0[0], p1[1] - p0[1]
                L = math.hypot(tx, tz)
                if L < 2.8:
                    continue
                nx, nz = -tz / L * r["side"], tx / L * r["side"]
                off = r["width"] + 0.72
                ax, az, bx, bz = p0[0] + nx * off, p0[1] + nz * off, p1[0] + nx * off, p1[1] + nz * off
                cx, cz = 0.5 * (ax + bx), 0.5 * (az + bz)
                if any(math.hypot(cx - h["cx"], cz - h["cz"]) < 7.5 for h in c2["hedges"].get(k, []) + curbside_hedges[k]):
                    continue
                if all(_clear_asphalt(fsb, ax + (bx - ax) * t, az + (bz - az) * t, 0.85)
                       and not _near_building(ax + (bx - ax) * t, az + (bz - az) * t, blds, margin=1.5)
                       for t in (0.0, 0.5, 1.0)):
                    curbside_hedges[k].append({
                        "x0": round(ax, 2), "z0": round(az, 2), "x1": round(bx, 2), "z1": round(bz, 2),
                        "cx": round(cx, 2), "cz": round(cz, 2), "L": round(L, 2),
                        "height": 1.16, "width": 1.30, "src": "curbside",
                    })
                    if len(curbside_hedges[k]) >= 2:
                        break
            if len(curbside_hedges[k]) >= 2:
                break
    print("Curbside new hedges:", {k: len(v) for k, v in curbside_hedges.items()})

    # ------------------------------------------------------------------
    # 4. Curbside parked cars & bike racks
    # ------------------------------------------------------------------
    def near_sidewalk(x, z, margin=2.7):
        for p in sw_pts_all:
            if math.hypot(x - p[0], z - p[1]) < p[2] + margin:
                return True
        return False

    def in_nordstadtpark(x, z):
        return 6032.0 <= x <= 6236.0 and -8016.0 <= z <= -7892.0

    def car_fit(cx, cz, yaw_deg, style="sedan"):
        L, W = (4.95, 1.95) if style == "van" else ((4.62, 1.82) if style == "wagon" else (4.46, 1.80))
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        ys = []
        for iu in (-0.48, -0.24, 0.0, 0.24, 0.48):
            for iv in (-0.48, 0.0, 0.48):
                lx, ly = iu * L, iv * W
                dx = lx * c - ly * s
                dz = -(lx * s + ly * c)
                px, pz = cx + dx, cz + dz
                if not _clear_asphalt(fsb, px, pz, pad=0.22):
                    return None
                if _near_building(px, pz, blds, margin=0.55):
                    return None
                if near_sidewalk(px, pz, margin=0.35):
                    return None
                if in_nordstadtpark(px, pz):
                    return None
                for (tx, tz) in tree_pts:
                    if math.hypot(tx - px, tz - pz) < 2.8:
                        return None
                for (bx0, bx1, bz0, bz1, _) in prop_boxes:
                    if bx0 - 0.5 <= px <= bx1 + 0.5 and bz0 - 0.5 <= pz <= bz1 + 0.5:
                        return None
                ys.append(sample_ground_y(fsb, px, pz))
        if max(ys) - min(ys) > 0.028:
            return None
        return round(max(ys), 3)

    # Precompute road edge tangent candidates for yaw selection
    road_tan_pts = []
    for rd, x2, x0, x1, z0, z1 in road_cands:
        if rd.get("width_m", 0) >= 4.5:
            for k in range(len(x2) - 1):
                road_tan_pts.append((x2[k][0], x2[k][1], x2[k + 1][0] - x2[k][0], x2[k + 1][1] - x2[k][1]))

    def nearest_road_yaws(x, z):
        best = None
        bd = 1e18
        for ax, az, dx, dz in road_tan_pts:
            d = math.hypot(x - ax, z - az)
            if d < bd:
                bd = d
                best = (dx, dz)
        if best is None or bd > 16.0:
            return [0.0, 90.0]
        tx, tz = best
        # road direction angle in Blender yaw (world dx,dz -> Blender yaw where +X local maps to (cos, -sin))
        yaw_road = math.degrees(math.atan2(-tz, tx)) % 180.0
        # snap near cardinal or use exact tangent rounded to 1 deg
        return [round(yaw_road, 1), round((yaw_road + 90.0) % 180.0, 1)]

    car_spots = {k: [] for k in BOXES}
    target_cars = {"west": 2, "center_w": 2, "center_e": 2, "east": 2, "mid": 2, "south": 2}
    # Score grid spots near buildings & sidewalks
    grid_cands = []
    for x in range(6014, 6688, 4):
        for z in range(-8388, -7492, 4):
            if in_nordstadtpark(x, z):
                continue
            k = _box_key(x, z)
            if len(car_spots[k]) >= target_cars[k]:
                continue
            if is_asphalt(fsb, x, z):
                continue
            # curbside: near asphalt (within 3-6m) and near building (8-28m)
            if not any(is_asphalt(fsb, x + ox, z + oz) for ox, oz in ((3, 0), (-3, 0), (0, 3), (0, -3), (5, 0), (-5, 0), (0, 5), (0, -5))):
                continue
            bd = _bldg_near_dist(x, z, blds, max_r=30.0)
            if bd < 2.0 or bd > 26.0:
                continue
            if not near_sidewalk(x, z, margin=16.0):
                continue
            if any(math.hypot(x - s[0], z - s[1]) < 14.0 for s in car_spots[k]):
                continue
            grid_cands.append((k, x, z, bd))

    # Add extra pocket candidates for center_w / blocks with few grid hits
    for k_need, xr, zr in (("center_w", (6272, 6358), (-7856, -7488)),
                           ("west", (6004, 6264), (-7856, -7488)),
                           ("south", (6004, 6696), (-8396, -8088)),
                           ("mid", (6004, 6240), (-8080, -7864))):
        for x in range(xr[0], xr[1], 3):
            for z in range(zr[0], zr[1], 3):
                if in_nordstadtpark(x, z) or is_asphalt(fsb, x, z):
                    continue
                if _box_key(x, z) != k_need:
                    continue
                if not any(is_asphalt(fsb, x + ox, z + oz) for ox, oz in ((3, 0), (-3, 0), (0, 3), (0, -3), (4.5, 0), (-4.5, 0), (0, 4.5), (0, -4.5))):
                    continue
                bd = _bldg_near_dist(x, z, blds, max_r=28.0)
                if bd < 1.6 or bd > 20.0:
                    continue
                grid_cands.append((k_need, x, z, bd))

    # Sort candidates: prefer near building frontage & asphalt (curbside feel) and diverse z
    for k in ("west", "center_w", "center_e", "east", "mid", "south"):
        kc = [g for g in grid_cands if g[0] == k]
        kc.sort(key=lambda g: (abs(g[3] - 8.0), g[1], g[2]))
        for _, x, z, bd in kc:
            if len(car_spots[k]) >= target_cars[k]:
                break
            if any(math.hypot(x - s[0], z - s[1]) < 12.0 for s in car_spots[k]):
                continue
            if _near_building(x, z, blds, margin=0.7):
                continue
            if near_sidewalk(x, z, margin=0.25) and near_sidewalk(x, z, margin=1.8):
                # allow near sidewalk only if still clear laterally
                pass
            yaws = nearest_road_yaws(x, z)
            found = None
            for yaw in (yaws[0], yaws[1], (yaws[0] + 180.0) % 360.0, (yaws[1] + 180.0) % 360.0, 0.0, 90.0):
                for st_ in ("sedan", "wagon", "van"):
                    gy = car_fit(x, z, yaw, style=st_)
                    if gy is not None:
                        found = [x, z, round(yaw, 1), gy, st_]
                        break
                if found:
                    break
            if found:
                car_spots[k].append(found)

    print("\nCar spots per block:")
    for k, lst in car_spots.items():
        print(f"  {k} ({len(lst)}/{target_cars[k]}): {lst}")

    # Bike rack spots (3 hoops = 2.0m x 0.75m footprint)
    def bike_fit(x, z, yaw_deg):
        if _near_building(x, z, blds, margin=0.95):
            return None
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        ys = []
        for lx in (-0.95, 0.0, 0.95):
            for ly in (-0.34, 0.0, 0.34):
                px = x + lx * c - ly * s
                pz = z - (lx * s + ly * c)
                if not _clear_asphalt(fsb, px, pz, 0.16) or _near_building(px, pz, blds, margin=0.45):
                    return None
                ys.append(sample_ground_y(fsb, px, pz))
        if max(ys) - min(ys) > 0.10:
            return None
        return round(max(ys), 3)

    bike_spots = {k: [] for k in BOXES}
    target_bikes = {"west": 2, "center_w": 2, "center_e": 3, "east": 3, "mid": 2, "south": 2}
    for k in ("west", "center_w", "center_e", "east", "mid", "south"):
        cands_b = []
        for x in range(6010, 6690, 5):
            for z in range(-8390, -7490, 5):
                if in_nordstadtpark(x, z):
                    continue
                if _box_key(x, z) != k or is_asphalt(fsb, x, z):
                    continue
                if not near_sidewalk(x, z, margin=2.8):
                    continue
                if _bldg_near_dist(x, z, blds, max_r=12.0) > 10.0:
                    continue
                if any(math.hypot(x - s[0], z - s[1]) < 4.8 for s in car_spots[k]):
                    continue
                if any(bx0 - 0.8 <= x <= bx1 + 0.8 and bz0 - 0.8 <= z <= bz1 + 0.8 for bx0, bx1, bz0, bz1, _ in prop_boxes):
                    continue
                if any(math.hypot(x - s[0], z - s[1]) < 20.0 for s in bike_spots[k]):
                    continue
                # avoid park hedge/bench
                if any(math.hypot(x - b[0], z - b[1]) < 3.0 for b in bench_spots):
                    continue
                # align with nearest sidewalk tangent? use nearest road tangent
                yaws = nearest_road_yaws(x, z)
                for yaw in (yaws[0], yaws[1]):
                    gy = bike_fit(x, z, yaw)
                    if gy is not None:
                        bike_spots[k].append([x, z, round(yaw, 1), gy])
                        break
                if len(bike_spots[k]) >= target_bikes[k]:
                    break
            if len(bike_spots[k]) >= target_bikes[k]:
                break
    print("\nBike rack spots per block:")
    for k, lst in bike_spots.items():
        print(f"  {k} ({len(lst)}/{target_bikes[k]}): {lst}")

    # ------------------------------------------------------------------
    # 5. Erzberger tram hub: real platform centerlines, mast pairs
    # ------------------------------------------------------------------
    hub_plats = _compute_hub_platforms(fsb)
    for nm, st in hub_plats.items():
        print(f"\nHub {nm}: {len(st)} valid stations, hw range=[{min(s['hw'] for s in st) if st else 0:.2f},{max(s['hw'] for s in st) if st else 0:.2f}]")
        # find contiguous spot on platform for bays=1 shelter (L=2.65, D=1.65) with clear hw >= 0.95
        for i in range(0, len(st) - 6, 1):
            cs = st[i:i + 7]
            if min(s["hw"] for s in cs) >= 0.98:
                ctr = cs[3]["c"]
                tx, tz = cs[3]["t"]
                yaw_bl = math.degrees(math.atan2(-tz, tx)) % 360.0
                # shelter depth 1.65 + pad -> requires hw >= 0.90; bays=1 length 2.65m < 7 stations*1.5m
                print(f"  shelter candidate idx={i + 3} ctr={ctr} hw={cs[3]['hw']} yaw={yaw_bl:.1f}")
                break

    masts_cw = _compute_mast_pairs(fsb, blds, BOXES["center_w"], 6272.0, 6356.0)
    masts_ce = _compute_mast_pairs(fsb, blds, BOXES["center_e"], 6364.0, 6474.0)
    print(f"\nMast pairs: center_w={len(masts_cw)}, center_e={len(masts_ce)}")
    for mp in masts_cw:
        print("  cw:", mp["m_a"], mp["m_b"])
    for mp in masts_ce:
        print("  ce:", mp["m_a"], mp["m_b"])

    # Also west tram corridor masts along rail 614 (x 6098..6202, z~-7550) & rail 617/691/761
    masts_w = _compute_mast_pairs(fsb, blds, BOXES["west"], 6075.0, 6265.0)
    # rail 614/617/691 aren't rail613/692; find generic mast pairs along rail 614 & 761
    r614 = [p for p in fj["tram_rails"] if p["rail_idx"] == 614][0]["pts"]
    r761 = [p for p in fj["tram_rails"] if p["rail_idx"] == 761][0]["pts"]
    # west cross-span along rail614/617/691 corridor (z~-7550..-7480)
    masts_w2 = []
    for k in range(len(r614) - 1):
        px, _, pz = r614[k]
        if px < 6085 or px > 6240:
            continue
        tx = r614[k + 1][0] - r614[k][0]
        tz = r614[k + 1][2] - r614[k][2]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl, tx / tl
        if any(math.hypot(px - s["m_a"][0], pz - s["m_a"][1]) < 24.0 for s in masts_w2):
            continue
        ma = None
        mb = None
        for d in [3.5 + 0.5 * i for i in range(24)]:
            qx, qz = px + nx * d, pz + nz * d
            if (BOXES["west"][0] + 3 <= qx <= BOXES["west"][1] - 3 and BOXES["west"][2] + 3 <= qz <= BOXES["west"][3] - 3
                    and _clear_asphalt(fsb, qx, qz, 0.95) and not _near_building(qx, qz, blds, margin=0.85)):
                ma = [round(qx, 2), round(qz, 2)]
                break
        for d in [3.5 + 0.5 * i for i in range(24)]:
            qx, qz = px - nx * d, pz - nz * d
            if (BOXES["west"][0] + 3 <= qx <= BOXES["west"][1] - 3 and BOXES["west"][2] + 3 <= qz <= BOXES["west"][3] - 3
                    and _clear_asphalt(fsb, qx, qz, 0.95) and not _near_building(qx, qz, blds, margin=0.85)):
                mb = [round(qx, 2), round(qz, 2)]
                break
        if ma and mb:
            masts_w2.append({"m_a": ma, "m_b": mb, "tracks": [[round(px, 2), round(pz, 2)]]})
    print(f"West mast pairs: {len(masts_w2)}")
    for mp in masts_w2:
        print("  w:", mp["m_a"], mp["m_b"])

    out = {
        "sidewalks": sidewalk_out,
        "curbside_hedges": curbside_hedges,
        "park_paths": valid_paths,
        "park_hedges": park_hedges,
        "bench_spots": bench_spots,
        "flower_spots": flower_spots,
        "car_spots": car_spots,
        "bike_spots": bike_spots,
        "hub_plats": hub_plats,
        "masts_cw": masts_cw,
        "masts_ce": masts_ce,
        "masts_w": masts_w2,
    }
    out_p = os.path.join(SDIR, "build", "ks055_cycle3_data.json")
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"\nWrote {out_p}")


if __name__ == "__main__":
    main()
