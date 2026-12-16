#!/usr/bin/env python3
"""Build 1m survey maps of free non-asphalt plaza/strip spots across target commercial zones."""
import json, math, os, struct, sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ_WF = os.path.join(os.path.dirname(BASE_DIR), "mz_wayfinding")
for _p in (os.path.join(os.path.dirname(BASE_DIR), "mz_street_furniture"), MZ_WF, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import redzone_common as rc
import fsb_exact as fx
import baunatal_core_fsb_utils as fsu

# 1. Build/load FSB building occupancy grid (0.5m) from mz_wayfinding
occ_npz = os.path.join(MZ_WF, "fsb_bldg_occ.npz")
occ_json = os.path.join(MZ_WF, "fsb_bldg_occ.json")
if not os.path.exists(occ_npz):
    import extract_bldg_occ
    extract_bldg_occ.build_occ(occ_npz, occ_json)
occ = np.load(occ_npz)["occ"]
ometa = json.load(open(occ_json))
ox0, oz0, ores = float(ometa["x0"]), float(ometa["z0"]), float(ometa["res"])
onz, onx = occ.shape

def build_glb_occ(x0, x1, z0, z1, res=1.0):
    W = int(round((x1 - x0) / res))
    H = int(round((z1 - z0) / res))
    grid = np.zeros((H, W), dtype=np.uint8)
    lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    ldir = rc.LANDMARKS_DIR
    n_glb = 0
    for b in lm["buildings"]:
        bid = b.get("id", "")
        if bid == "bz_redzone_shopfronts_plazas": continue
        if "_tree_" in bid or "tree_" in bid.lower(): continue
        if not bid.startswith(("bz_","zob_","uf","baunatal_","theodor_heuss_allee_")): continue
        rel = b.get("glb") or f"landmarks/{bid}.glb"
        p = os.path.join(ldir, os.path.basename(rel))
        if not os.path.exists(p): continue
        try:
            raw = open(p, "rb").read()
            jlen = struct.unpack_from("<I", raw, 12)[0]
            g = json.loads(raw[20:20+jlen].decode("utf-8", "replace"))
            bin_off = 20 + jlen + 8
            ex, ez = float(b.get("x", 0.0)), float(b.get("z", 0.0))
            sc = float(b.get("scale", 1.0))
            yaw = math.radians(float(b.get("yawDeg", 0.0)))
            ca, sa = math.cos(yaw), math.sin(yaw)
            n_glb += 1
            for m in g.get("meshes", []):
                for pr in m.get("primitives", []):
                    acc = g["accessors"][pr["attributes"]["POSITION"]]
                    bv = g["bufferViews"][acc["bufferView"]]
                    off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                    cnt = acc["count"]
                    arr = np.frombuffer(raw, dtype=np.float32, count=cnt*3, offset=off).reshape(-1, 3)
                    # only footprint/low objects (y > -0.5 and y < 30)
                    sel = (arr[:, 1] > -1.0) & (arr[:, 1] < 30.0)
                    if not np.any(sel): continue
                    lx = arr[sel, 0] * sc
                    lz = arr[sel, 2] * sc
                    wx = ex + lx * ca + lz * sa
                    wz = ez - lx * sa + lz * ca
                    inb = (wx >= x0) & (wx < x1) & (wz >= z0) & (wz < z1)
                    if not np.any(inb): continue
                    ix = ((wx[inb] - x0) / res).astype(np.int32)
                    iz = ((wz[inb] - z0) / res).astype(np.int32)
                    grid[iz, ix] = 1
        except Exception:
            pass
    # dilate by 1 cell
    out = grid.copy()
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            if dy < 0: out[:dy] |= grid[-dy:]
            elif dy > 0: out[dy:] |= grid[:-dy]
            else: out |= grid
    return out, n_glb

# Build global 1m GLB occ over redzone and save
X0, X1, Z0, Z1, RES = -460.0, 1260.0, -820.0, 345.0, 1.0
glb_occ, n_glb = build_glb_occ(X0, X1, Z0, Z1, RES)
np.savez_compressed(os.path.join(BASE_DIR, "existing_glb_occ_1m.npz"), occ=glb_occ, x0=X0, z0=Z0, res=RES)
print(f"Built existing_glb_occ_1m: shape={glb_occ.shape} from {n_glb} GLBs, occupied={glb_occ.mean()*100:.1f}%")

# Now inspect key zones
idx = fx.ExactFSBIndex()
mask = rc.RedZoneMask()

def bldg_fn(wx, wz):
    ix = int(math.floor((wx - ox0) / ores))
    iz = int(math.floor((wz - oz0) / ores))
    return bool(occ[iz, ix]) if (0 <= ix < onx and 0 <= iz < onz) else False

def glb_fn(wx, wz):
    ix = int(math.floor((wx - X0) / RES))
    iz = int(math.floor((wz - Z0) / RES))
    return bool(glb_occ[iz, ix]) if (0 <= ix < glb_occ.shape[1] and 0 <= iz < glb_occ.shape[0]) else False

# Check each target sub-area for free paving/parking spots
# Note: requirement says "strictly on verified FREE plaza/parking aprons (road_hits == 0, zero overlap with existing building meshes, THA 5-7 == 0, ZOB inner platform wx in [545..705], wz in [-75..75] excluded)"
def scan_area(name, x0, x1, z0, z1):
    print(f"\n=== SCAN {name} x=[{x0},{x1}] z=[{z0},{z1}] ===")
    xs = np.arange(x0, x1, 1.0)
    zs = np.arange(z0, z1, 1.0)
    free_spots = []
    for z in zs:
        for x in xs:
            if not mask.contains(x, z): continue
            if bldg_fn(x, z): continue
            if glb_fn(x, z): continue
            if idx.has_asphalt_pad(x, z, pad=0.55): continue
            # also check asphalt anywhere in 0.5m square
            ms = idx.mats_at(x, z)
            free_spots.append((x, z, ms))
    print(f"  free 1m cells (no asph+0.55, no bldg, no glb): {len(free_spots)}")
    # Cluster free cells into connected components (8-conn)
    cellset = {(round(x,1), round(z,1)): ms for x, z, ms in free_spots}
    visited = set()
    clusters = []
    for pt in cellset:
        if pt in visited: continue
        q = [pt]
        visited.add(pt)
        comp = []
        while q:
            cx, cz = q.pop()
            comp.append((cx, cz))
            for dx in (-1,0,1):
                for dz in (-1,0,1):
                    nb = (round(cx+dx,1), round(cz+dz,1))
                    if nb in cellset and nb not in visited:
                        visited.add(nb)
                        q.append(nb)
        xs_c = [c[0] for c in comp]; zs_c = [c[1] for c in comp]
        # majority mat
        mc = {}
        for c in comp:
            for m in cellset[c]: mc[m] = mc.get(m,0)+1
        clusters.append((len(comp), min(xs_c), max(xs_c), min(zs_c), max(zs_c), mc))
    clusters.sort(reverse=True)
    for cnt, cx0, cx1, cz0, cz1, mc in clusters[:15]:
        print(f"  cluster n={cnt:4d} x=[{cx0:.0f},{cx1:.0f}] z=[{cz0:.0f},{cz1:.0f}] mats={mc}")

scan_area("Herkules E-Center / Marktplatz Civic", 760, 975, -225, -35)
scan_area("Europaplatz / Cineplex / Rathaus", 780, 1015, -455, -270)
scan_area("Marktplatz outer / ZOB east+civic", 545, 760, -140, 120)
scan_area("AquaPark entrance forecourt", 450, 620, -740, -600)
scan_area("Kirchbaunaer commercial strip", 900, 1120, -360, -140)
