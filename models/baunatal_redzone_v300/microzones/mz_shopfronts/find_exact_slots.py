#!/usr/bin/env python3
"""Find exact clear rectangular footprints for each mz_shopfronts asset type."""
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

idx = fx.ExactFSBIndex()
mask = rc.RedZoneMask()

# World-space GLB vertices for RedZone non-tree buildings (excluding own ID)
glb_chunks = []
lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
for b in lm["buildings"]:
    bid = b.get("id", "")
    if bid == "bz_redzone_shopfronts_plazas": continue
    if "_tree_" in bid or "tree_" in bid.lower(): continue
    if not bid.startswith(("bz_", "zob_", "uf", "baunatal_", "theodor_heuss_allee_")): continue
    rel = b.get("glb") or f"landmarks/{bid}.glb"
    p = os.path.join(rc.LANDMARKS_DIR, os.path.basename(rel))
    if not os.path.exists(p): p = os.path.join(rc.LANDMARKS_DIR, f"{bid}.glb")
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
        for m in g.get("meshes", []):
            for pr in m.get("primitives", []):
                acc = g["accessors"][pr["attributes"]["POSITION"]]
                bv = g["bufferViews"][acc["bufferView"]]
                off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                cnt = int(acc["count"])
                arr = np.frombuffer(raw, dtype=np.float32, count=cnt*3, offset=off).reshape(-1, 3)
                lx = arr[:, 0] * sc; lz = arr[:, 2] * sc
                wx = ex + lx * ca + lz * sa
                wz = ez - lx * sa + lz * ca
                glb_chunks.append(np.column_stack([wx, wz]))
    except Exception as e:
        print("GLB skip", bid, e)
glb_xy = np.vstack(glb_chunks) if glb_chunks else np.zeros((0, 2))
print(f"Loaded {len(glb_xy)} GLB ground-level footprint vertices", flush=True)

# FSB building occupancy grid (0.5m)
occ = np.load(os.path.join(MZ_WF, "fsb_bldg_occ.npz"))["occ"]
ometa = json.load(open(os.path.join(MZ_WF, "fsb_bldg_occ.json")))
OX0, OZ0, ORES = float(ometa["x0"]), float(ometa["z0"]), float(ometa["res"])
onz, onx = occ.shape

# Furniture points
furn = []
for ix, iz in fx.REDZONE_TILES:
    p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
    hdr, _ = fsu._read_fsb(p)
    tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
    for o in hdr.get("objects", []):
        furn.append((tcx + float(o["x"]), tcz + float(o["z"])))
    for s in hdr.get("signs", []):
        sx, sz = float(s["x"]), float(s["z"])
        furn.append((tcx + sx if abs(sx)<=250 else sx, tcz + sz if abs(sz)<=250 else sz))
for fn in ["mz_crosswalks/mz_crosswalks_manifest.json", "mz_wayfinding/wayfinding_manifest.json"]:
    p = os.path.join(os.path.dirname(BASE_DIR), fn)
    if os.path.exists(p):
        d = json.load(open(p))
        for it in d.get("items", []):
            furn.append((float(it.get("x",0)), float(it.get("z",0))))
furn_arr = np.array(furn, dtype=np.float64) if furn else np.zeros((0,2))
print(f"Loaded {len(furn_arr)} furniture points", flush=True)

# Pre-index glb_xy spatially in 4m grid for fast clearance queries
GCELL = 4.0
gmap = {}
for i in range(len(glb_xy)):
    k = (int(math.floor(glb_xy[i,0]/GCELL)), int(math.floor(glb_xy[i,1]/GCELL)))
    gmap.setdefault(k, []).append(i)
gmap = {k: np.array(v, dtype=np.int32) for k, v in gmap.items()}
fmap = {}
for i in range(len(furn_arr)):
    k = (int(math.floor(furn_arr[i,0]/GCELL)), int(math.floor(furn_arr[i,1]/GCELL)))
    fmap.setdefault(k, []).append(i)
fmap = {k: np.array(v, dtype=np.int32) for k, v in fmap.items()}

def query_glb_dist(cx, cz, ux, uz, vx, vz, L, W, clear):
    r = 0.5*math.hypot(L, W) + clear + 0.5
    ix0 = int(math.floor((cx - r)/GCELL)); ix1 = int(math.floor((cx + r)/GCELL))
    iz0 = int(math.floor((cz - r)/GCELL)); iz1 = int(math.floor((cz + r)/GCELL))
    cands = []
    for ix in range(ix0, ix1+1):
        for iz in range(iz0, iz1+1):
            v = gmap.get((ix, iz))
            if v is not None: cands.append(v)
    if not cands: return True, 99.0
    sub = glb_xy[np.concatenate(cands)]
    du = np.abs((sub[:,0]-cx)*ux + (sub[:,1]-cz)*uz) - 0.5*L
    dv = np.abs((sub[:,0]-cx)*vx + (sub[:,1]-cz)*vz) - 0.5*W
    dx_c = np.maximum(du, 0.0); dy_c = np.maximum(dv, 0.0)
    dist = np.hypot(dx_c, dy_c)
    dist = np.where((du<=0)&(dv>0), dv, dist)
    dist = np.where((dv<=0)&(du>0), du, dist)
    m = float(dist.min())
    return (m >= clear), m

def query_furn_dist(cx, cz, clear):
    r = clear + 4.0
    ix0 = int(math.floor((cx - r)/GCELL)); ix1 = int(math.floor((cx + r)/GCELL))
    iz0 = int(math.floor((cz - r)/GCELL)); iz1 = int(math.floor((cz + r)/GCELL))
    cands = []
    for ix in range(ix0, ix1+1):
        for iz in range(iz0, iz1+1):
            v = fmap.get((ix, iz))
            if v is not None: cands.append(v)
    if not cands: return True, 99.0
    sub = furn_arr[np.concatenate(cands)]
    d = float(np.min(np.hypot(sub[:,0]-cx, sub[:,1]-cz)))
    return (d >= clear), d

def check_rect(cx, cz, L, W, yaw_deg, asph_pad=0.55, glb_clear=0.60, furn_clear=1.25):
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    # Sample footprint corners + edge + interior (step 0.35m)
    nu = max(2, int(math.ceil(L/0.35)))
    nv = max(2, int(math.ceil(W/0.35)))
    pts = []
    for iu in range(nu+1):
        su = -0.5 + iu/nu
        for iv in range(nv+1):
            sv = -0.5 + iv/nv
            if iu in (0, nu) or iv in (0, nv):
                pts.append((cx + ux*su*L + vx*sv*W, cz + uz*su*L + vz*sv*W))
    pts.append((cx, cz))
    # mask + ZOB + THA57
    for qx, qz in pts:
        if not mask.contains(qx, qz): return False, "mask"
        if 545.0 <= qx <= 705.0 and -75.0 <= qz <= 75.0: return False, "zob"
        if 720.0 <= qx <= 880.0 and 130.0 <= qz <= 240.0: return False, "tha57"
    # FSB bldg occ
    for qx, qz in pts:
        ix = int(math.floor((qx - OX0)/ORES)); iz = int(math.floor((qz - OZ0)/ORES))
        if 0 <= ix < onx and 0 <= iz < onz and occ[iz, ix]:
            return False, "bldg"
    # Exact asphalt pad (all perimeter + center)
    for qx, qz in pts:
        if idx.has_asphalt_pad(qx, qz, pad=asph_pad): return False, "asph"
    # GLB clearance
    ok_g, dg = query_glb_dist(cx, cz, ux, uz, vx, vz, L, W, glb_clear)
    if not ok_g: return False, f"glb({dg:.2f})"
    # furniture clearance
    ok_f, df = query_furn_dist(cx, cz, furn_clear)
    if not ok_f: return False, f"furn({df:.2f})"
    return True, f"ok g={dg:.2f} f={df:.2f}"

def search_slots(name, x0, x1, z0, z1, L, W, yaws=(0, 90), step=0.8, max_out=16, glb_clear=0.60, asph_pad=0.55, furn_clear=1.25):
    res = []
    for yaw in yaws:
        for z in np.arange(z0, z1+0.001, step):
            for x in np.arange(x0, x1+0.001, step):
                ok, info = check_rect(float(x), float(z), L, W, yaw, asph_pad=asph_pad, glb_clear=glb_clear, furn_clear=furn_clear)
                if ok:
                    hits = idx.hits_at(float(x), float(z))
                    non0 = sorted({m for m,_,_ in hits if m != 0})
                    if not non0: continue
                    gy = float(idx.max_ground_y(float(x), float(z)))
                    res.append((round(float(x),2), round(float(z),2), yaw, non0, round(gy,2), info))
    # dedup by distance
    picked = []
    for item in res:
        x, z, yaw, non0, gy, info = item
        if all(math.hypot(x-px, z-pz) > max(L, W)*1.35 for px,pz,*_ in picked):
            picked.append(item)
            if len(picked) >= max_out: break
    print(f"\n=== {name} {L}x{W}m -> {len(res)} raw, top {len(picked)} ===")
    for x, z, yaw, non0, gy, info in picked:
        print(f"  ({x:7.2f}, {z:7.2f}) yaw={yaw:3d} mats={non0} gy={gy:.2f} {info}")
    return picked

# 1. EINKAUFSWAGENBOX (shopping cart shelter): 2.5m x 1.35m footprint
search_slots("Cart shelter @ Marktplatz/E-Center sett plaza", 848, 885, -228, -100, 2.5, 1.35, yaws=(0, 90))
search_slots("Cart shelter @ E-Center south apron", 760, 975, -52, -29, 2.5, 1.35, yaws=(0, 90))
search_slots("Cart shelter @ Kirchbaunaer apron", 965, 1035, -295, -255, 2.5, 1.35, yaws=(0, 90))
search_slots("Cart shelter @ Kirchbaunaer south paving", 970, 1000, -338, -305, 2.5, 1.35, yaws=(0, 90))
search_slots("Cart shelter @ Marktplatz outer 605-632", 600, 650, -205, -160, 2.5, 1.35, yaws=(0, 90))

# 2. PYLON / TOTEM: base plinth 1.0m x 0.45m
search_slots("Pylon @ Europaplatz/Rathaus plaza", 915, 1000, -350, -260, 1.0, 0.45, yaws=(0, 90), max_out=18)
search_slots("Pylon @ Europaplatz/Cineplex apron", 925, 1020, -415, -345, 1.0, 0.45, yaws=(0, 90), max_out=12)
search_slots("Pylon @ AquaPark strip", 600, 645, -710, -600, 1.0, 0.45, yaws=(0, 90), max_out=12)
search_slots("Pylon @ Marktplatz outer 605-632", 600, 650, -205, -160, 1.0, 0.45, yaws=(0, 90), max_out=10)
search_slots("Pylon @ Marktplatz outer 706-730/648-666", 705, 735, 30, 75, 1.0, 0.45, yaws=(0, 90), max_out=10)
search_slots("Pylon @ Marktplatz outer 648-666 z77-113", 645, 670, 75, 115, 1.0, 0.45, yaws=(0, 90), max_out=8)
search_slots("Pylon @ Kirchbaunaer 971-1028", 970, 1030, -292, -255, 1.0, 0.45, yaws=(0, 90), max_out=12)
search_slots("Pylon @ E-Center south apron", 760, 975, -52, -29, 1.0, 0.45, yaws=(0, 90), max_out=12)

# 3. FLAGPOLES: 0.6x0.6 single pole base (need row spacing ~1.5m)
search_slots("Flagpole slot @ Europaplatz/Rathaus plaza", 918, 940, -350, -288, 0.6, 0.6, yaws=(0,), max_out=18, furn_clear=1.0)
search_slots("Flagpole slot @ Marktplatz/E-Center sett plaza", 848, 885, -228, -100, 0.6, 0.6, yaws=(0,), max_out=16, furn_clear=1.0)

# 4. CAFE PARASOL 0.8x0.8 base, PLANTER 1.5x0.55, LIGHT COLUMN 0.45x0.45, EV 1.0x0.45
search_slots("Parasol slot @ Marktplatz/E-Center", 848, 885, -228, -100, 0.9, 0.9, yaws=(0,), max_out=14, furn_clear=1.0)
search_slots("Parasol slot @ Marktplatz outer 605-632", 600, 650, -205, -160, 0.9, 0.9, yaws=(0,), max_out=12, furn_clear=1.0)
search_slots("Planter slot @ Marktplatz/E-Center", 848, 885, -228, -100, 1.5, 0.55, yaws=(0, 90), max_out=14, furn_clear=1.0)
search_slots("EV charger slot @ E-Center south/Kirchbaunaer", 760, 1035, -338, -28, 1.1, 0.5, yaws=(0, 90), max_out=20, furn_clear=1.1)
search_slots("EV charger slot @ AquaPark strip", 605, 645, -705, -605, 1.1, 0.5, yaws=(0, 90), max_out=12, furn_clear=1.1)
