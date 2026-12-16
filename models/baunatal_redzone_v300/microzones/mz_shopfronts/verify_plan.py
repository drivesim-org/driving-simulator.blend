#!/usr/bin/env python3
"""Comprehensive verification of final mz_shopfronts placement plan."""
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
furn_arr = np.array(furn, dtype=np.float64)

def load_glb_in_bbox(x0, x1, z0, z1):
    chunks = []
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
                sel = (arr[:, 1] > -0.5) & (arr[:, 1] < 26.0)
                if not np.any(sel): continue
                lx = arr[sel, 0] * sc; lz = arr[sel, 2] * sc
                wx = ex + lx * ca + lz * sa
                wz = ez - lx * sa + lz * ca
                inb = (wx >= x0-6) & (wx <= x1+6) & (wz >= z0-6) & (wz <= z1+6)
                if np.any(inb):
                    chunks.append(np.column_stack([wx[inb], wz[inb]]))
    return np.vstack(chunks) if chunks else np.zeros((0, 2))

# Define final plan items: (id, kind, x, z, yaw_deg, L, W, label/extra)
# Note: for yaw_deg=0, L is along X (panel width), W is along Z (panel depth).
# For yaw_deg=90, L is along Z, W is along X.
ITEMS = [
    # --- Herkules E-Center / Marktplatz Civic ---
    ("sw_ecenter_lane_1", "cart_shelter", 876.0, -207.0, 90, 2.5, 1.35, "blue"),
    ("sw_ecenter_lane_2", "cart_shelter", 876.0, -190.0, 90, 2.5, 1.35, "blue"),
    ("sw_ecenter_south_1", "cart_shelter", 945.0, -47.0, 0, 2.5, 1.35, "red"),
    ("sw_ecenter_south_2", "cart_shelter", 953.0, -47.3, 0, 2.5, 1.35, "blue"),
    ("py_ecenter_lane", "pylon", 875.5, -220.0, 90, 1.0, 0.45, "ECENTER"),
    ("py_ecenter_south", "pylon", 961.0, -48.8, 0, 1.0, 0.45, "ECENTER"),
    ("py_marktplatz_west", "pylon", 614.0, -174.0, 0, 1.0, 0.45, "MARKTPLATZ"),
    ("py_marktplatz_zob_n", "pylon", 728.0, 32.0, 0, 1.0, 0.45, "STADTMITTE"),
    ("py_marktplatz_zob_e", "pylon", 667.0, 77.0, 0, 1.0, 0.45, "ZOB"),
    ("fl_markt_lane_1", "flagpole", 865.5, -168.0, 0, 0.6, 0.6, "BAUNATAL"),
    ("ev_ecenter_south", "ev_station", 964.5, -49.0, 0, 1.5, 1.5, "EV"),
    ("lc_ecenter_lane_1", "light_column", 875.5, -198.0, 0, 0.45, 0.45, "LC"),
    ("lc_ecenter_lane_2", "light_column", 875.5, -183.0, 0, 0.45, 0.45, "LC"),
    ("lc_markt_west_1", "light_column", 639.0, -174.0, 0, 0.45, 0.45, "LC"),
    ("ps_ecenter_lane_1", "parasol", 865.5, -160.0, 0, 0.85, 0.85, "PARASOL"),
    ("ps_ecenter_lane_2", "parasol", 865.5, -157.2, 0, 0.85, 0.85, "PARASOL"),
    ("pl_markt_lane", "planter", 875.5, -176.0, 90, 1.4, 0.6, "PLANTER"),
    ("ps_markt_west_1", "parasol", 626.5, -174.0, 0, 0.85, 0.85, "PARASOL"),
    ("ps_markt_west_2", "parasol", 630.0, -174.0, 0, 0.85, 0.85, "PARASOL"),
    ("pl_markt_west_1", "planter", 621.0, -174.0, 0, 1.4, 0.6, "PLANTER"),
    ("pl_markt_west_2", "planter", 634.0, -174.0, 0, 1.4, 0.6, "PLANTER"),
    # --- Europaplatz / Cineplex / Rathaus ---
    ("fl_europa_w1", "flagpole", 922.0, -355.0, 0, 0.6, 0.6, "EUROPA"),
    ("fl_europa_w2", "flagpole", 924.5, -355.0, 0, 0.6, 0.6, "BAUNATAL"),
    ("fl_europa_w3", "flagpole", 927.0, -355.0, 0, 0.6, 0.6, "HESSEN"),
    ("fl_europa_w4", "flagpole", 929.5, -355.0, 0, 0.6, 0.6, "EUROPA"),
    ("fl_europa_e1", "flagpole", 989.5, -352.5, 0, 0.6, 0.6, "EUROPA"),
    ("fl_europa_e2", "flagpole", 992.0, -352.5, 0, 0.6, 0.6, "BAUNATAL"),
    ("fl_europa_e3", "flagpole", 994.5, -352.5, 0, 0.6, 0.6, "HESSEN"),
    ("py_europaplatz_w", "pylon", 933.5, -354.2, 0, 1.0, 0.45, "EUROPA"),
    ("py_cineplex_e", "pylon", 998.0, -352.5, 0, 1.0, 0.45, "CINEPLEX"),
    ("py_rathaus_e", "pylon", 991.0, -349.0, 0, 1.0, 0.45, "RATHAUS"),
    ("lc_europa_w", "light_column", 918.0, -355.0, 0, 0.45, 0.45, "LC"),
    ("lc_europa_e", "light_column", 986.5, -354.5, 0, 0.45, 0.45, "LC"),
    ("ev_europa_east", "ev_station", 983.0, -340.0, 90, 1.6, 1.3, "EV"),
    # --- AquaPark forecourt ---
    ("py_aquapark_1", "pylon", 629.0, -701.8, 0, 1.0, 0.45, "AQUAPARK"),
    ("py_aquapark_2", "pylon", 635.5, -700.6, 0, 1.0, 0.45, "KSV"),
    ("ev_aquapark", "ev_station", 620.2, -694.5, 90, 1.1, 1.2, "EV"),
    ("lc_aquapark_1", "light_column", 612.0, -691.0, 0, 0.45, 0.45, "LC"),
    ("lc_aquapark_2", "light_column", 614.0, -685.0, 0, 0.45, 0.45, "LC"),
    # --- Kirchbaunaer Str commercial strip ---
    ("sw_kirch_1", "cart_shelter", 972.0, -276.0, 0, 2.5, 1.35, "blue"),
    ("sw_kirch_2", "cart_shelter", 981.0, -276.0, 0, 2.5, 1.35, "blue"),
    ("py_kirch_1", "pylon", 992.5, -285.0, 90, 1.0, 0.45, "KIRCHBAUNAER"),
    ("py_kirch_2", "pylon", 1002.5, -274.0, 0, 1.0, 0.45, "STADTMITTE"),
    ("ev_kirch", "ev_station", 1004.0, -275.5, 0, 1.2, 1.3, "EV"),
    ("lc_kirch_1", "light_column", 966.0, -276.0, 0, 0.45, 0.45, "LC"),
]

glb_cache = {}
def get_glb(x0, x1, z0, z1):
    k = (int(x0)//100, int(z0)//100)
    # load per item directly with bbox +- 8m (cache by 40m tile)
    tx, tz = int(math.floor(x0/40))*40, int(math.floor(z0/40))*40
    if (tx, tz) not in glb_cache:
        glb_cache[(tx, tz)] = load_glb_in_bbox(tx-10, tx+50, tz-10, tz+50)
    return glb_cache[(tx, tz)]

errors = []
for it in ITEMS:
    iid, kind, cx, cz, yaw, L, W, lbl = it
    rad = math.radians(yaw); ux, uz = math.cos(rad), math.sin(rad); vx, vz = -uz, ux
    nu = max(2, int(math.ceil(L/0.4))); nv = max(2, int(math.ceil(W/0.4)))
    pts = []
    for i in range(nu+1):
        for j in range(nv+1):
            su = -0.5 + i/nu; sv = -0.5 + j/nv
            pts.append((cx + ux*su*L + vx*sv*W, cz + uz*su*L + vz*sv*W))
    # mask / excl
    for qx, qz in pts:
        if not mask.contains(qx, qz): errors.append(f"{iid}: mask fail at ({qx:.2f},{qz:.2f})"); break
        if 545.0 <= qx <= 705.0 and -75.0 <= qz <= 75.0: errors.append(f"{iid}: ZOB excl"); break
        if 720.0 <= qx <= 880.0 and 130.0 <= qz <= 240.0: errors.append(f"{iid}: THA57 excl"); break
    # asphalt
    if any(idx.has_asphalt_pad(qx, qz, pad=0.50) for qx, qz in pts):
        errors.append(f"{iid}: asphalt within 0.50m")
    # bldg FSB
    for qx, qz in pts:
        ix = int(math.floor((qx - OX0)/ORES)); iz = int(math.floor((qz - OZ0)/ORES))
        if 0<=ix<onx and 0<=iz<onz and occ[iz, ix]:
            errors.append(f"{iid}: FSB bldg overlap"); break
    # GLB
    gpts = get_glb(cx, cx, cz, cz)
    dglb = 99.0
    if len(gpts):
        du = np.abs((gpts[:,0]-cx)*ux + (gpts[:,1]-cz)*uz) - 0.5*L
        dv = np.abs((gpts[:,0]-cx)*vx + (gpts[:,1]-cz)*vz) - 0.5*W
        dist = np.where((du<=0)&(dv<=0), 0.0, np.hypot(np.maximum(du,0), np.maximum(dv,0)))
        dist = np.where((du<=0)&(dv>0), dv, dist)
        dist = np.where((dv<=0)&(du>0), du, dist)
        dglb = float(dist.min())
    if dglb < 0.50:
        errors.append(f"{iid}: GLB clearance {dglb:.2f}m < 0.50")
    # furniture
    sel = (np.abs(furn_arr[:,0]-cx)<=8) & (np.abs(furn_arr[:,1]-cz)<=8)
    df = float(np.min(np.hypot(furn_arr[sel,0]-cx, furn_arr[sel,1]-cz))) if np.any(sel) else 99.0
    if df < 1.0:
        errors.append(f"{iid}: furniture clearance {df:.2f}m < 1.0")
    hits = idx.hits_at(cx, cz)
    if not hits:
        errors.append(f"{iid}: NO FSB ground triangle at center!")
    print(f"OK? {iid:22s} {kind:12s} ({cx:6.1f},{cz:7.1f}) yaw={yaw:3d} dGLB={dglb:5.2f} dFurn={df:5.2f} hits={len(hits)}")

# Cross-item clearance check
for i in range(len(ITEMS)):
    for j in range(i+1, len(ITEMS)):
        a = ITEMS[i]; b = ITEMS[j]
        dist_c = math.hypot(a[2]-b[2], a[3]-b[3])
        rad_sum = 0.5*math.hypot(a[5], a[6]) + 0.5*math.hypot(b[5], b[6])
        if dist_c - rad_sum < 0.35:
            print(f"WARN close items: {a[0]} <-> {b[0]} dist={dist_c:.2f} rsum={rad_sum:.2f} gap={dist_c-rad_sum:.2f}")
            errors.append(f"Close items {a[0]} <-> {b[0]} gap={dist_c-rad_sum:.2f}")

print(f"\nTotal items={len(ITEMS)}, errors={len(errors)}")
for e in errors: print("  ERR:", e)
