#!/usr/bin/env python3
"""Cycle 6 asset planner for KS-014:
- Decompose ~12 more high-visibility complex non-wing footprints in blocks with GLB budget headroom
  (C_north, F_east, B_frieden, E_elfE) -> c6_wings.json
- Select steep stepped-plinth buildings in E/F with open downhill sidewalk for entrance stair flights -> c6_stairs.json
- Select ~12 more visible non-named ground floors in C_north / F_east for recessed shopfront bays -> c6_nonhero_shops.json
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
c5_wings = json.load(open(os.path.join(BUILD_DIR, "c5_wings.json")))
c5_dedup = json.load(open(os.path.join(BUILD_DIR, "c5_dedup.json")))
c5_stairs = json.load(open(os.path.join(BUILD_DIR, "c5_stairs.json")))
c5_bays = json.load(open(os.path.join(BUILD_DIR, "c5_nonhero_shops.json")))
skip_dups = set(c5_dedup.get("skip_dups", {}).keys())
hero_all = set(bid for lst in c2["hero"].values() for bid in lst)
shop_ids = set(c2["shops"].keys())
sc = MapScene(name="tmp_c6", tiles=[[408, 385], [408, 386], [409, 385], [409, 386]],
              anchor_xz=(4385.0, -7055.0), radius=290.0)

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
    n = len(poly); j = n - 1
    for i in range(n):
        xi, zi = poly[i]; xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside

def decompose_poly_to_wings(poly, max_wings=4, step=1.5):
    n = len(poly)
    best_L = 0.0; best_ang = 0.0
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L > best_L:
            best_L = L; best_ang = math.atan2(b[1] - a[1], b[0] - a[0])
    ca, sa = math.cos(-best_ang), math.sin(-best_ang)
    ox = sum(p[0] for p in poly) / n; oz = sum(p[1] for p in poly) / n
    def rot(x, z):
        dx, dz = x - ox, z - oz
        return (dx * ca - dz * sa, dx * sa + dz * ca)
    def unrot(u, v):
        return (ox + u * ca + v * sa, oz - u * sa + v * ca)
    rp = [rot(p[0], p[1]) for p in poly]
    umin = min(p[0] for p in rp); umax = max(p[0] for p in rp)
    vmin = min(p[1] for p in rp); vmax = max(p[1] for p in rp)
    nu = max(2, int(round((umax - umin) / step))); nv = max(2, int(round((vmax - vmin) / step)))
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
    for area, u0, u1, v0, v1 in rects_uv[:max_wings]:
        c = [unrot(u0, v0), unrot(u1, v0), unrot(u1, v1), unrot(u0, v1)]
        out.append([[float(p[0]), float(p[1])] for p in c])
    return out

eff_blds = [b for b in blds if b["id"] not in skip_dups]
exist_wings = set(c4_wings.keys()) | set(c5_wings.keys())
ARCH_EXCL = {"way/42302824", "way/50301693", "way/38047669", "way/37827088", "way/304365269", "way/36257888"}
PRIO_BLOCKS = ("C_north", "F_east", "B_frieden", "E_elfE")

cands = []
for b in eff_blds:
    bid = b["id"]
    if bid in exist_wings or bid in ARCH_EXCL:
        continue
    if b.get("building_type") == "church" or "friedenskirche" in (b.get("name") or "").lower():
        continue
    blk = block_of(b["cx"], b["cz"])
    if blk not in PRIO_BLOCKS:
        continue
    poly = b["polygon_world"]
    if len(poly) < 5:
        continue
    pa = kbk._poly_area_xz(poly)
    if pa < 100.0:
        continue
    try:
        c, _m = kbk.oriented_rect_from_poly(poly)
    except Exception:
        continue
    e0 = (c[1][0] - c[0][0], c[1][1] - c[0][1]); e1 = (c[2][0] - c[1][0], c[2][1] - c[1][1])
    rect_area = math.hypot(*e0) * math.hypot(*e1)
    fill = pa / rect_area if rect_area > 0 else 1.0
    if fill < 0.84:
        cands.append((PRIO_BLOCKS.index(blk), fill, -pa, bid, blk))
cands.sort()

c6_wings = {}
print("=== Cycle 6 decomposing additional complex structures ===")
limit_per_block = {"C_north": 5, "F_east": 3, "B_frieden": 2, "E_elfE": 2}
used_blk = defaultdict(int)
for _pi, fill, neg_pa, bid, blk in cands:
    if len(c6_wings) >= 12:
        break
    if used_blk[blk] >= limit_per_block[blk]:
        continue
    b = next(x for x in eff_blds if x["id"] == bid)
    poly = b["polygon_world"]
    pa = kbk._poly_area_xz(poly)
    if pa < 90.0:
        continue
    wings = decompose_poly_to_wings(poly, max_wings=4)
    good = []; tot_area = 0.0
    for w in wings:
        try:
            c_w, _m = kbk.oriented_rect_from_poly(w)
        except Exception:
            continue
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
        c6_wings[bid] = good
        used_blk[blk] += 1
        print(f"  OK {blk:9s} {bid:32s} area={b.get('area_m2',0):5.0f} poly={pa:5.0f} -> {len(good)} wings sum={tot_area:5.0f} ({ratio:.2f})")
    else:
        print(f"  skip {blk:9s} {bid:30s} wings={len(good)} ratio={ratio:.2f}")
with open(os.path.join(BUILD_DIR, "c6_wings.json"), "w", encoding="utf-8") as f:
    json.dump(c6_wings, f)
print(f"Wrote {len(c6_wings)} c6_wings entries")

# ---------------------------------------------------------------
# 2) Steep hillside entrance stair flights (E_elfE and F_east only; budget-safe)
# ---------------------------------------------------------------
c6_stairs = {}
for bid, info in c5_stairs.items():
    if bid in c4_wings or bid in c5_wings or bid in c6_wings:
        continue
    blk = block_of(info["cx"], info["cz"])
    if blk not in ("F_east", "E_elfE"):
        continue
    if info.get("fall", 0.0) < 3.2 or info.get("area", 0.0) < 85.0:
        continue
    b = next((x for x in eff_blds if x["id"] == bid), None)
    if b is None:
        continue
    try:
        c, _m = kbk.oriented_rect_from_poly(b["polygon_world"])
    except Exception:
        continue
    # downhill face midpoint from c5_stairs dn vector
    cx, cz = info["cx"], info["cz"]
    dnx, dnz = info["dn"]
    L0 = math.hypot(c[1][0] - c[0][0], c[1][1] - c[0][1])
    L1 = math.hypot(c[2][0] - c[1][0], c[2][1] - c[1][1])
    sx, sz = (c[1][0] - c[0][0]) / L0, (c[1][1] - c[0][1]) / L0
    fx, fz = (c[2][0] - c[1][0]) / L1, (c[2][1] - c[1][1]) / L1
    # find perimeter point farthest in downhill direction
    verts = c
    best_v = None; best_dot = -1e9
    for vx, vz in verts:
        d = (vx - cx) * dnx + (vz - cz) * dnz
        if d > best_dot:
            best_dot = d; best_v = (vx, vz)
    # choose face containing best_v: pick edge whose midpoint is nearest downhill side
    # simpler: project c5 face center: face with outward dot with dn > 0.5
    face = None
    for ei in range(4):
        a = c[ei]; bb = c[(ei + 1) % 4]
        ex, ez = bb[0] - a[0], bb[1] - a[1]
        L = math.hypot(ex, ez)
        if L < 4.0:
            continue
        ux, uz = ex / L, ez / L
        nx, nz = -uz, ux
        mx, mz = (a[0] + bb[0]) / 2.0, (a[1] + bb[1]) / 2.0
        if (mx - cx) * nx + (mz - cz) * nz < 0:
            nx, nz = -nx, -nz
        dot = nx * dnx + nz * dnz
        if dot > 0.55 and (face is None or dot > face[0]):
            face = (dot, a, bb, ux, uz, nx, nz, L, mx, mz)
    if face is None:
        continue
    _dot, a, bb, ux, uz, nx, nz, L, mx, mz = face
    uc = 0.5 * L
    # stairs project from face midpoint toward downhill ~2.2m; check clear of asphalt & open
    ok = True
    for u_off in (-1.1, 0.0, 1.1):
        for d_off in (0.3, 1.0, 1.8, 2.4):
            px = mx + ux * u_off + nx * d_off
            pz = mz + uz * u_off + nz * d_off
            if sc.is_asphalt(px, pz):
                ok = False; break
        if not ok:
            break
    if not ok:
        continue
    gy_face = float(sc.ground_y(mx, mz))
    gy_down = float(sc.ground_y(mx + nx * 2.2, mz + nz * 2.2))
    drop = gy_face - gy_down
    if drop < 0.35:
        continue
    c6_stairs[bid] = {
        "cx": round(mx, 2), "cz": round(mz, 2),
        "ux": round(ux, 3), "uz": round(uz, 3),
        "nx": round(nx, 3), "nz": round(nz, 3),
        "L": round(L, 2), "gy_face": round(gy_face, 2), "gy_down": round(gy_down, 2),
        "drop": round(drop, 2), "blk": blk,
    }
with open(os.path.join(BUILD_DIR, "c6_stairs.json"), "w", encoding="utf-8") as f:
    json.dump(c6_stairs, f, indent=1)
print(f"Wrote {len(c6_stairs)} c6 stair-flight entries")

# ---------------------------------------------------------------
# 3) Additional recessed non-hero shopfront bays (C_north + F_east + E_elfE)
# ---------------------------------------------------------------
c6_bays = {}
for b in eff_blds:
    bid = b["id"]
    if bid in exist_wings or bid in c6_wings:
        continue
    if bid in c5_bays or bid in ARCH_EXCL:
        continue
    if b.get("building_type") == "church" or "friedenskirche" in (b.get("name") or "").lower():
        continue
    if b.get("shop_name") or bid in shop_ids:
        continue
    if (b.get("building_type") or "").lower() not in ("apartments", "yes"):
        continue
    area = float(b.get("area_m2") or 0.0)
    h = float(b.get("height_m") or 0.0)
    if area < 110.0 or h < 9.0:
        continue
    blk = block_of(b["cx"], b["cz"])
    if blk not in ("C_north", "F_east", "E_elfE"):
        continue
    try:
        c_raw, _m = kbk.oriented_rect_from_poly(b["polygon_world"])
    except Exception:
        continue
    cx = sum(p[0] for p in c_raw) / 4.0; cz = sum(p[1] for p in c_raw) / 4.0
    bestL = 0.0; best_mid = None; best_n = None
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
            bestL = L; best_mid = [round(mx, 1), round(mz, 1)]; best_n = [round(nx, 2), round(nz, 2)]
    if bestL >= 8.5:
        vis = area * (1.4 if blk == "C_north" else 1.0)
        c6_bays[bid] = {"blk": blk, "area": round(area, 1), "L": round(bestL, 1),
                        "mid": best_mid, "n": best_n, "vis": round(vis, 1)}
# cap per block
c6_bays = dict(sorted(c6_bays.items(), key=lambda kv: -kv[1]["vis"])[:12])
with open(os.path.join(BUILD_DIR, "c6_nonhero_shops.json"), "w", encoding="utf-8") as f:
    json.dump(c6_bays, f, indent=1)
print(f"Wrote {len(c6_bays)} c6_nonhero_shops entries")
