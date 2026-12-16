#!/usr/bin/env python3
"""Probe additional exact slots and verify mats non-empty + expanded EV/cart footprints."""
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
                inb = (wx >= x0-5) & (wx <= x1+5) & (wz >= z0-5) & (wz <= z1+5)
                if np.any(inb):
                    chunks.append(np.column_stack([wx[inb], wz[inb]]))
    return np.vstack(chunks) if chunks else np.zeros((0, 2))

def check_spot(name, cx, cz, L, W, yaw=0.0, glb_pts=None):
    rad = math.radians(yaw); ux, uz = math.cos(rad), math.sin(rad); vx, vz = -uz, ux
    corners = []
    nu = max(2, int(math.ceil(L/0.4))); nv = max(2, int(math.ceil(W/0.4)))
    for i in range(nu+1):
        for j in range(nv+1):
            su = -0.5 + i/nu; sv = -0.5 + j/nv
            corners.append((cx + ux*su*L + vx*sv*W, cz + uz*su*L + vz*sv*W))
    in_mask = all(mask.contains(qx, qz) for qx, qz in corners)
    road_hits = sum(1 for qx, qz in corners if idx.has_asphalt(qx, qz))
    asph_pad55 = sum(1 for qx, qz in corners if idx.has_asphalt_pad(qx, qz, pad=0.52))
    bldg = False
    for qx, qz in corners:
        ix = int(math.floor((qx - OX0)/ORES)); iz = int(math.floor((qz - OZ0)/ORES))
        if 0 <= ix < onx and 0 <= iz < onz and occ[iz, ix]: bldg = True
    dglb = 99.0
    if glb_pts is not None and len(glb_pts):
        du = np.abs((glb_pts[:,0]-cx)*ux + (glb_pts[:,1]-cz)*uz) - 0.5*L
        dv = np.abs((glb_pts[:,0]-cx)*vx + (glb_pts[:,1]-cz)*vz) - 0.5*W
        dist = np.where((du<=0)&(dv<=0), 0.0, np.hypot(np.maximum(du,0), np.maximum(dv,0)))
        dist = np.where((du<=0)&(dv>0), dv, dist)
        dist = np.where((dv<=0)&(du>0), du, dist)
        dglb = float(dist.min())
    hits = idx.hits_at(cx, cz)
    mats = sorted({m for m,_,_ in hits if m != 0})
    gy = idx.max_ground_y(cx, cz) if hits else idx.hgt_at(cx, cz)
    ok = in_mask and road_hits==0 and asph_pad55==0 and (not bldg) and dglb >= 0.50 and len(hits) > 0
    print(f"[{'OK' if ok else 'FAIL'}] {name:28s} ({cx:6.1f},{cz:7.1f}) {L:.1f}x{W:.1f} yaw={yaw:3.0f} hits={len(hits)} mats={mats} gy={gy:.2f} dGLB={dglb:.2f}")
    return ok

glb_south = load_glb_in_bbox(920, 975, -60, -30)
glb_markt = load_glb_in_bbox(840, 890, -235, -140)
glb_west = load_glb_in_bbox(598, 650, -212, -165)
glb_europ = load_glb_in_bbox(905, 1010, -360, -325)
glb_aqua = load_glb_in_bbox(600, 648, -712, -680)
glb_kirch = load_glb_in_bbox(960, 1035, -300, -255)
glb_zobout = load_glb_in_bbox(700, 740, 25, 80)

print("--- E-Center south apron exact ---")
for nm, x, z, L, W in [
    ("cart_south_1", 937.0, -46.8, 2.5, 1.35),
    ("cart_south_2", 945.0, -47.0, 2.5, 1.35),
    ("cart_south_3", 953.0, -47.3, 2.5, 1.35),
    ("pylon_south", 961.0, -48.8, 1.0, 0.45),
    ("ev_south_bay", 964.5, -49.0, 1.5, 1.5),
]:
    check_spot(nm, x, z, L, W, 0, glb_south)
print("--- E-Center lane exact ---")
for nm, x, z, L, W, yaw in [
    ("cart_lane_1", 876.0, -207.0, 2.5, 1.35, 90),
    ("cart_lane_2", 876.0, -190.0, 2.5, 1.35, 90),
    ("pylon_lane", 875.5, -220.0, 1.0, 0.45, 90),
    ("flag_lane_1", 865.5, -168.0, 0.6, 0.6, 0),
    ("flag_lane_2", 865.5, -170.8, 0.6, 0.6, 0),
    ("parasol_lane_1", 865.5, -160.0, 0.85, 0.85, 0),
    ("parasol_lane_2", 865.5, -157.2, 0.85, 0.85, 0),
    ("planter_lane_1", 875.5, -176.0, 1.4, 0.6, 90),
    ("planter_lane_2", 875.5, -168.0, 1.4, 0.6, 90),
    ("light_lane_1", 875.5, -198.0, 0.45, 0.45, 0),
    ("light_lane_2", 875.5, -183.0, 0.45, 0.45, 0),
    ("light_lane_3", 875.5, -156.0, 0.45, 0.45, 0),
]:
    check_spot(nm, x, z, L, W, yaw, glb_markt)
print("--- Marktplatz outer west ---")
for nm, x, z, L, W, yaw in [
    ("cart_west", 608.5, -174.0, 2.5, 1.35, 0),
    ("pylon_west", 614.0, -174.0, 1.0, 0.45, 0),
    ("planter_west_1", 621.0, -174.0, 1.4, 0.6, 0),
    ("parasol_west_1", 626.5, -174.0, 0.85, 0.85, 0),
    ("parasol_west_2", 630.0, -174.0, 0.85, 0.85, 0),
    ("planter_west_2", 634.0, -174.0, 1.4, 0.6, 0),
    ("light_west_1", 639.0, -174.0, 0.45, 0.45, 0),
]:
    check_spot(nm, x, z, L, W, yaw, glb_west)
print("--- Europaplatz/Rathaus west ---")
for nm, x, z, L, W, yaw in [
    ("light_w", 918.0, -355.0, 0.45, 0.45, 0),
    ("flag_w1", 922.0, -355.0, 0.6, 0.6, 0),
    ("flag_w2", 924.5, -355.0, 0.6, 0.6, 0),
    ("flag_w3", 927.0, -355.0, 0.6, 0.6, 0),
    ("flag_w4", 929.5, -355.0, 0.6, 0.6, 0),
    ("pylon_w", 933.5, -354.2, 1.0, 0.5, 0),
]:
    check_spot(nm, x, z, L, W, yaw, glb_europ)
print("--- Europaplatz/Rathaus east / Cineplex ---")
for nm, x, z, L, W, yaw in [
    ("light_e", 986.5, -354.5, 0.45, 0.45, 0),
    ("flag_e1", 989.5, -352.5, 0.6, 0.6, 0),
    ("flag_e2", 992.0, -352.5, 0.6, 0.6, 0),
    ("flag_e3", 994.5, -352.5, 0.6, 0.6, 0),
    ("pylon_e", 998.0, -352.5, 1.0, 0.45, 0),
    ("pylon_e2", 991.0, -349.0, 1.0, 0.45, 0),
    ("ev_europ_e", 983.0, -340.0, 1.3, 1.6, 90),
    ("ev_europ_e2", 983.0, -342.0, 1.2, 1.2, 90),
]:
    check_spot(nm, x, z, L, W, yaw, glb_europ)
print("--- AquaPark ---")
for nm, x, z, L, W, yaw in [
    ("pylon_aqua", 629.0, -701.8, 1.0, 0.45, 0),
    ("pylon_aqua_2", 635.5, -700.6, 1.0, 0.45, 0),
    ("ev_aqua", 620.0, -692.0, 1.2, 1.4, 90),
    ("light_aqua_1", 612.0, -691.0, 0.45, 0.45, 0),
    ("light_aqua_2", 614.0, -685.0, 0.45, 0.45, 0),
    ("ev_aqua2", 620.2, -694.5, 1.1, 1.2, 90),
]:
    check_spot(nm, x, z, L, W, yaw, glb_aqua)
print("--- Kirchbaunaer ---")
for nm, x, z, L, W, yaw in [
    ("light_kirch_1", 966.0, -276.0, 0.45, 0.45, 0),
    ("cart_kirch_1", 972.0, -276.0, 2.5, 1.35, 0),
    ("cart_kirch_2", 981.0, -276.0, 2.5, 1.35, 0),
    ("pylon_kirch", 992.5, -285.0, 1.0, 0.45, 90),
    ("ev_kirch", 1004.0, -275.5, 1.2, 1.3, 0),
    ("pylon_kirch_2", 1002.5, -274.0, 1.0, 0.45, 0),
]:
    check_spot(nm, x, z, L, W, yaw, glb_kirch)
print("--- Marktplatz outer near ZOB ---")
for nm, x, z, L, W, yaw in [
    ("pylon_zob_1", 728.0, 32.0, 1.0, 0.45, 0),
    ("pylon_zob_2", 667.0, 77.0, 1.0, 0.45, 0),
    ("light_zob_1", 712.0, 32.0, 0.45, 0.45, 0),
]:
    check_spot(nm, x, z, L, W, yaw, glb_zobout)
