#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cycle 5 asset planner for KS-014:
- Deduplicate identical-polygon buildings (33 groups, 51 redundant entries) -> c5_dedup.json
- Decompose ~14 additional high-visibility complex non-wing footprints into 2-4 validated wings -> c5_wings.json
- Identify steep hillside buildings (>3m fall) for stepped retaining plinths -> c5_stairs.json
- Select high-visibility non-named single-rect buildings for recessed glazed ground-floor bays -> c5_nonhero_shops.json
- Select new Bebelplatz framing avenue trees -> c5_new_trees.json
- Pick sunlit facades for 5 Gruenderzeit Torbogen arches (incl. sunlit east-facing) -> c5_arch_pick.json
"""
import json, math, os, sys
from collections import defaultdict

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
for _p in (
    TOOLS_DIR,
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_builder_kit as kbk
from mapkit import MapScene

SECTOR = "KS-014"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-014"
BUILD_DIR = os.path.join(SDIR, "build")

gt = kbk.load_sector_gt(SECTOR)
bbox = [float(v) for v in gt["bbox"]]
blds = gt["buildings"]
c2 = json.load(open(os.path.join(BUILD_DIR, "c2_assets.json")))
c4_wings = json.load(open(os.path.join(BUILD_DIR, "c4_wings.json")))
hero_all = set(bid for lst in c2["hero"].values() for bid in lst)
shop_ids = set(c2["shops"].keys())
sc = MapScene(name="tmp_c5", tiles=[[408, 385], [408, 386], [409, 385], [409, 386]],
              anchor_xz=(4385.0, -7055.0), radius=290.0)

# ---------------------------------------------------------------------------
# 0) Deduplicate identical-polygon entries (keep best: c4_wings / hero / shop / largest area)
# ---------------------------------------------------------------------------
by_key = defaultdict(list)
for b in blds:
    poly = b["polygon_world"]
    if len(poly) < 3:
        continue
    key = tuple(sorted((round(float(p[0]), 1), round(float(p[1]), 1)) for p in poly))
    by_key[key].append(b)

keep_ids = set()
skip_dups = {}
for key, grp in by_key.items():
    def rank(x):
        xid = x["id"]
        return (
            1 if xid in c4_wings else 0,
            1 if xid in shop_ids else 0,
            1 if xid in hero_all else 0,
            float(x.get("area_m2") or 0.0),
            float(x.get("height_m") or 0.0),
        )
    grp_sorted = sorted(grp, key=rank, reverse=True)
    best = grp_sorted[0]
    keep_ids.add(best["id"])
    for other in grp_sorted[1:]:
        skip_dups[other["id"]] = best["id"]

with open(os.path.join(BUILD_DIR, "c5_dedup.json"), "w", encoding="utf-8") as f:
    json.dump({"skip_dups": skip_dups, "keep_count": len(keep_ids), "orig_count": len(blds)}, f, indent=1)
print(f"Dedup: {len(blds)} -> {len(keep_ids)} unique footprints (skipped {len(skip_dups)} duplicate entries)")

eff_blds = [b for b in blds if b["id"] in keep_ids]


def clear_of_asphalt(pts, pad=0.45):
    for px, pz in pts:
        if px < bbox[0] + 0.45 or px > bbox[1] - 0.45 or pz < bbox[2] + 0.45 or pz > bbox[3] - 0.45:
            return False
        if sc.is_asphalt(px, pz):
            return False
        for ang in (0.0, 1.5708, 3.1416, 4.7124):
            if sc.is_asphalt(px + pad * math.cos(ang), pz + pad * math.sin(ang)):
                return False
            if sc.is_asphalt(px + pad * 0.7071 * math.cos(ang + 0.7854),
                             pz + pad * 0.7071 * math.sin(ang + 0.7854)):
                return False
    return True


def point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def decompose_poly_to_wings(poly, max_wings=4):
    n = len(poly)
    best_L = 0.0; best_ang = 0.0
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L > best_L:
            best_L = L
            best_ang = math.atan2(b[1] - a[1], b[0] - a[0])
    ca, sa = math.cos(-best_ang), math.sin(-best_ang)
    ox = sum(p[0] for p in poly) / n
    oz = sum(p[1] for p in poly) / n

    def rot(x, z):
        dx, dz = x - ox, z - oz
        return (dx * ca - dz * sa, dx * sa + dz * ca)

    def unrot(u, v):
        return (ox + u * ca + v * sa, oz - u * sa + v * ca)

    rp = [rot(p[0], p[1]) for p in poly]
    umin = min(p[0] for p in rp); umax = max(p[0] for p in rp)
    vmin = min(p[1] for p in rp); vmax = max(p[1] for p in rp)
    # Grid resolution 1.5m for finer coverage
    step = 1.5
    nu = max(2, int(round((umax - umin) / step)))
    nv = max(2, int(round((vmax - vmin) / step)))
    occ = [[False] * nu for _ in range(nv)]
    for j in range(nv):
        vc = vmin + (j + 0.5) * (vmax - vmin) / nv
        for i in range(nu):
            uc = umin + (i + 0.5) * (umax - umin) / nu
            w = unrot(uc, vc)
            if point_in_poly(w[0], w[1], poly):
                occ[j][i] = True
    used = [[False] * nu for _ in range(nv)]
    rects_uv = []
    for j in range(nv):
        for i in range(nu):
            if occ[j][i] and not used[j][i]:
                i2 = i
                while i2 + 1 < nu and occ[j][i2 + 1] and not used[j][i2 + 1]:
                    i2 += 1
                j2 = j
                while j2 + 1 < nv:
                    ok = True
                    for ii in range(i, i2 + 1):
                        if not occ[j2 + 1][ii] or used[j2 + 1][ii]:
                            ok = False; break
                    if not ok:
                        break
                    j2 += 1
                for jj in range(j, j2 + 1):
                    for ii in range(i, i2 + 1):
                        used[jj][ii] = True
                u0 = umin + (umax - umin) * i / nu
                u1 = umin + (umax - umin) * (i2 + 1) / nu
                v0 = vmin + (vmax - vmin) * j / nv
                v1 = vmin + (vmax - vmin) * (j2 + 1) / nv
                area = abs((u1 - u0) * (v1 - v0))
                if area >= 12.0:
                    rects_uv.append((area, u0, u1, v0, v1))
    if not rects_uv:
        return []
    rects_uv.sort(reverse=True)
    out = []
    # Merge very small rects (< max*0.15) if we already have max_wings
    main = rects_uv[:max_wings]
    tail = rects_uv[max_wings:]
    # drop tail (keeps clean decomposition); coverage ratio checked by caller
    for area, u0, u1, v0, v1 in main:
        c = [unrot(u0, v0), unrot(u1, v0), unrot(u1, v1), unrot(u0, v1)]
        out.append([[float(p[0]), float(p[1])] for p in c])
    return out


# 1) Select 14 additional high-visibility complex non-wing single buildings (excluding archway buildings so arches stay full-length)
ARCH_EXCL = {"way/42302824", "way/50301693", "way/38047669", "way/37827088", "way/304365269", "way/36257888"}
cand_ids = []
for b in eff_blds:
    bid = b["id"]
    if bid in c4_wings or bid in ARCH_EXCL:
        continue
    if b.get("building_type") == "church" or "friedenskirche" in (b.get("name") or "").lower():
        continue
    poly = b["polygon_world"]
    if len(poly) < 5:
        continue
    area = float(b.get("area_m2") or 0.0)
    if area < 120.0:
        continue
    c, _m = kbk.oriented_rect_from_poly(poly)
    e0 = (c[1][0] - c[0][0], c[1][1] - c[0][1]); e1 = (c[2][0] - c[1][0], c[2][1] - c[1][1])
    rect_area = math.hypot(*e0) * math.hypot(*e1)
    fill = area / rect_area if rect_area > 0 else 1.0
    if fill < 0.85:
        cand_ids.append((fill, -area, bid))
cand_ids.sort(key=lambda t: (t[0], t[1]))

c5_wings = {}
print("=== Decomposing additional complex structures ===")
for fill, neg_area, bid in cand_ids:
    if len(c5_wings) >= 14:
        break
    if bid in ARCH_EXCL:
        continue
    b = next(x for x in eff_blds if x["id"] == bid)
    poly = b["polygon_world"]
    pa = kbk._poly_area_xz(poly)
    if pa < 90.0:
        continue
    wings = decompose_poly_to_wings(poly, max_wings=4)
    good = []
    tot_area = 0.0
    for w in wings:
        c_w, _m = kbk.oriented_rect_from_poly(w)
        cc = [(max(bbox[0] + 0.5, min(bbox[1] - 0.5, float(p[0]))),
               max(bbox[2] + 0.5, min(bbox[3] - 0.5, float(p[1])))) for p in c_w]
        if not clear_of_asphalt(cc, pad=0.42):
            cxw = sum(p[0] for p in cc) / 4.0; czw = sum(p[1] for p in cc) / 4.0
            cc2 = [(cxw + (p[0] - cxw) * 0.88, czw + (p[1] - czw) * 0.88) for p in cc]
            if clear_of_asphalt(cc2, pad=0.40) and kbk._poly_area_xz(cc2) >= 16.0:
                cc = cc2
            else:
                continue
        wa = kbk._poly_area_xz(cc)
        if wa >= 16.0:
            good.append([[round(float(p[0]), 2), round(float(p[1]), 2)] for p in cc])
            tot_area += wa
    ratio = tot_area / pa if pa > 0 else 0.0
    if len(good) >= 2 and 0.78 <= ratio <= 1.12:
        c5_wings[bid] = good
        print(f"  OK {bid:32s} area={b.get('area_m2',0):5.0f} poly={pa:5.0f} -> {len(good)} wings sum={tot_area:5.0f} ({ratio:.2f})")
    else:
        print(f"  skip {bid:30s} wings={len(good)} ratio={ratio:.2f}")

with open(os.path.join(BUILD_DIR, "c5_wings.json"), "w", encoding="utf-8") as f:
    json.dump(c5_wings, f)
print(f"Wrote {len(c5_wings)} c5_wings entries")

# 2) Steep hillside buildings (>3m fall) for stepped retaining plinths
c5_stairs = {}
for b in eff_blds:
    if b["id"] in c4_wings or b["id"] in c5_wings:
        continue
    if b.get("building_type") == "church" or "friedenskirche" in (b.get("name") or "").lower():
        continue
    c, _m = kbk.oriented_rect_from_poly(b["polygon_world"])
    ys = [float(sc.ground_y(p[0], p[1])) for p in c]
    fall = max(ys) - min(ys)
    if fall >= 3.0 and float(b.get("area_m2") or 0.0) >= 60.0:
        cx = sum(p[0] for p in c) / 4.0; cz = sum(p[1] for p in c) / 4.0
        # Find lowest edge (edge whose midpoint ground is minimum) -> downhill face
        best_ei = 0; min_gy = 1e9
        for ei in range(4):
            a = c[ei]; bb = c[(ei + 1) % 4]
            mx, mz = (a[0] + bb[0]) / 2.0, (a[1] + bb[1]) / 2.0
            gy = float(sc.ground_y(mx, mz))
            if gy < min_gy:
                min_gy = gy; best_ei = ei
        a = c[best_ei]; bb = c[(best_ei + 1) % 4]
        dx, dz = bb[0] - a[0], bb[1] - a[1]
        L_e = math.hypot(dx, dz) or 1.0
        ux, uz = dx / L_e, dz / L_e; nx, nz = -uz, ux
        mx, mz = (a[0] + bb[0]) / 2.0, (a[1] + bb[1]) / 2.0
        if (mx - cx) * nx + (mz - cz) * nz < 0:
            nx, nz = -nx, -nz
        c5_stairs[b["id"]] = {
            "cx": round(float(b["cx"]), 2), "cz": round(float(b["cz"]), 2),
            "gmin": round(min(ys), 2), "gmax": round(max(ys), 2), "fall": round(fall, 2),
            "dn": [round(nx, 3), round(nz, 3)], "dn_gy": round(min_gy, 2),
            "h": round(float(b.get("height_m") or 10.0), 2),
            "area": round(float(b.get("area_m2") or 0.0), 1),
        }
with open(os.path.join(BUILD_DIR, "c5_stairs.json"), "w", encoding="utf-8") as f:
    json.dump(c5_stairs, f)
print(f"Wrote {len(c5_stairs)} steep building stair/plinth entries")

# 3) Select ~28 high-visibility non-named single-rect buildings for recessed glazed ground-floor bays
def block_of(x, z):
    if x >= 4710.0:
        return "C_north" if z >= -7100.0 else "F_east"
    if z >= -7155.0:
        if x < 4490.0:
            return "A_bebel"
        if z >= -7135.0:
            return "B_frieden"
        return "E_elfE"
    return "D_elfW" if x < 4550.0 else "E_elfE"

c5_shops = {}
for b in eff_blds:
    bid = b["id"]
    if bid in c4_wings or bid in c5_wings:
        continue
    if b.get("building_type") == "church" or "friedenskirche" in (b.get("name") or "").lower():
        continue
    if b.get("shop_name") or bid in shop_ids:
        continue
    area = float(b.get("area_m2") or 0.0)
    h = float(b.get("height_m") or 0.0)
    if area < 110.0 or h < 9.0:
        continue
    blk = block_of(b["cx"], b["cz"])
    c_raw, _m = kbk.oriented_rect_from_poly(b["polygon_world"])
    cx = sum(p[0] for p in c_raw) / 4.0; cz = sum(p[1] for p in c_raw) / 4.0
    bestL = 0.0; best_ei = -1; best_mid = None; best_n = None
    for ei in range(4):
        a = c_raw[ei]; bb = c_raw[(ei + 1) % 4]
        dx, dz = bb[0] - a[0], bb[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 8.0:
            continue
        ux, uz = dx / L, dz / L; nx, nz = -uz, ux
        mx, mz = (a[0] + bb[0]) / 2.0, (a[1] + bb[1]) / 2.0
        if (mx - cx) * nx + (mz - cz) * nz < 0:
            nx, nz = -nx, -nz
        ok = True
        for frac in (0.2, 0.5, 0.8):
            if sc.is_asphalt(a[0] + ux * L * frac + nx * 1.25, a[1] + uz * L * frac + nz * 1.25):
                ok = False; break
        if ok and L > bestL:
            bestL = L; best_ei = ei; best_mid = [round(mx, 1), round(mz, 1)]; best_n = [round(nx, 2), round(nz, 2)]
    if best_ei >= 0 and bestL >= 8.5:
        vis = area * (1.5 if b["cz"] > -7145 else 0.8) * (1.3 if bestL > 14 else 1.0)
        c5_shops[bid] = {"blk": blk, "area": round(area, 1), "L": round(bestL, 1), "mid": best_mid, "n": best_n, "vis": round(vis, 1)}

picked = {}
by_blk = defaultdict(list)
for bid, v in c5_shops.items():
    by_blk[v["blk"]].append((v["vis"], bid, v))
for blk, lst in by_blk.items():
    lst.sort(reverse=True)
    n_pick = 5
    for vis, bid, v in lst[:n_pick]:
        picked[bid] = v
with open(os.path.join(BUILD_DIR, "c5_nonhero_shops.json"), "w", encoding="utf-8") as f:
    json.dump(picked, f, indent=1)
print(f"Wrote {len(picked)} c5_nonhero_shops entries:", {k: sum(1 for v in picked.values() if v['blk'] == k) for k in ('A_bebel', 'B_frieden', 'C_north', 'D_elfW', 'E_elfE', 'F_east')})

# 4) New Bebelplatz framing avenue trees (validated clear of asphalt & >= 8m from existing trees)
existing_trees = [(t[0], t[1]) for t in c2["c1_trees_by"].get("A_bebel", [])] + [(t["x"], t["z"]) for t in c2["new_trees_by"].get("A_bebel", [])]
cand_trees = [
    (4435.5, -7087.0, "linden", 1.12),
    (4427.0, -7091.0, "linden", 1.06),
    (4368.0, -7061.5, "linden", 1.08),
    (4422.5, -7066.5, "oak", 1.02),
]
new_trees = []
for tx, tz, kind, sc_t in cand_trees:
    if _clear := (not sc.is_asphalt(tx, tz)):
        for ang in (0.0, 1.5708, 3.1416, 4.7124):
            if sc.is_asphalt(tx + 1.2 * math.cos(ang), tz + 1.2 * math.sin(ang)):
                _clear = False; break
    dmin = min(math.hypot(tx - ex, tz - ez) for ex, ez in existing_trees)
    if _clear and dmin >= 8.0:
        new_trees.append({"x": tx, "z": tz, "kind": kind, "scale": sc_t, "block": "A_bebel"})
        existing_trees.append((tx, tz))
with open(os.path.join(BUILD_DIR, "c5_new_trees.json"), "w", encoding="utf-8") as f:
    json.dump(new_trees, f, indent=1)
print(f"Wrote {len(new_trees)} new Bebelplatz trees:", [(t['x'], t['z'], t['kind']) for t in new_trees])

# 5) Explicit sunlit Torbogen facades (prefer sunlit normal & wide open depth)
# Existing 4 + 2 new east-facing sunlit ones (way/304365269 & way/36257888)
arch_bids = {
    "way/42302824": (0.0, 1.0),     # face toward Bebelplatz (+Z, sunlit)
    "way/50301693": (0.0, 1.0),     # face toward Bebelplatz (+Z, sunlit)
    "way/38047669": (0.0, 1.0),     # face toward Bebelplatz (+Z, sunlit)
    "way/37827088": (0.0, 1.0),     # face +Z
    "way/304365269": (0.99, 0.14),  # east-facing sunlit into Samuel-Beckett-Anlage!
    "way/36257888": (0.99, 0.14),   # east-facing sunlit
}
arch_pick = {}
for bid, pref_n in arch_bids.items():
    b = next((x for x in eff_blds if x["id"] == bid), None)
    if b is None:
        continue
    c, _m = kbk.oriented_rect_from_poly(b["polygon_world"])
    cx = sum(p[0] for p in c) / 4.0; cz = sum(p[1] for p in c) / 4.0
    best = None
    for ei in range(4):
        a = c[ei]; bb = c[(ei + 1) % 4]
        dx, dz = bb[0] - a[0], bb[1] - a[1]
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L; nx, nz = -uz, ux
        mx, mz = (a[0] + bb[0]) / 2.0, (a[1] + bb[1]) / 2.0
        if (mx - cx) * nx + (mz - cz) * nz < 0:
            nx, nz = -nx, -nz
        dot = nx * pref_n[0] + nz * pref_n[1]
        # check open depth 1..8m
        open_d = 0.0
        for d in (8.0, 6.0, 5.0, 4.0, 3.0, 2.0):
            ok = True
            for frac in (0.25, 0.5, 0.75):
                if sc.is_asphalt(a[0] + ux * L * frac + nx * d, a[1] + uz * L * frac + nz * d):
                    ok = False; break
            if ok:
                open_d = d; break
        score = dot * 10.0 + open_d
        if best is None or score > best[0]:
            best = (score, ei, L, mx, mz, nx, nz, open_d, a, ux, uz)
    if best is not None:
        sc_, ei, L, mx, mz, nx, nz, open_d, a, ux, uz = best
        arch_pick[bid] = {
            "ei": ei, "L": round(L, 2), "p0": [round(float(a[0]), 2), round(float(a[1]), 2)],
            "mid": [round(float(mx), 2), round(float(mz), 2)], "n": [round(float(nx), 3), round(float(nz), 3)],
            "u": [round(float(ux), 3), round(float(uz), 3)], "open_d": round(open_d, 1),
        }
        print(f"ARCH {bid}: ei={ei} L={L:.1f} mid=({mx:.1f},{mz:.1f}) n=({nx:.2f},{nz:.2f}) open={open_d}")
with open(os.path.join(BUILD_DIR, "c5_arch_pick.json"), "w", encoding="utf-8") as f:
    json.dump(arch_pick, f, indent=1)
print("Wrote c5_arch_pick.json with", len(arch_pick), "arches")
