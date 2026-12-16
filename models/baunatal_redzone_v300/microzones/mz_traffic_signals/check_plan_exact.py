#!/usr/bin/env python3
import json, math, os, sys
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300")
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_crosswalks")
import redzone_common as rc, fsb_exact as fx

idx = fx.ExactFSBIndex()
mask = rc.RedZoneMask()
plan = json.load(open("/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_traffic_signals/traffic_signals_plan.json"))

# Simulate low footprint sample points for mast and ped pole
def mast_pts(m):
    mx, mz = m["x"], m["z"]
    rad = math.radians(m["boom_yaw_deg"])
    ux, uz = math.cos(rad), math.sin(rad)
    # face dir unknown in plan (builder chooses it), check both perpendicular directions
    pts = []
    # footing radius 0.21
    for k in range(16):
        a = 2*math.pi*k/16
        pts.append((mx + 0.21*math.cos(a), mz + 0.21*math.sin(a)))
    # shaft radius 0.105
    for k in range(12):
        a = 2*math.pi*k/12
        pts.append((mx + 0.105*math.cos(a), mz + 0.105*math.sin(a)))
    # low head both lateral sides
    for sign in (-1.0, 1.0):
        fx_d, fz_d = -uz*sign, ux*sign
        for dn in (0.03, 0.27, 0.45, 0.63):
            for lat in (-0.28, 0.0, 0.28):
                pts.append((mx + fx_d*dn + (-fz_d)*lat, mz + fz_d*dn + (fx_d)*lat))
    # taster both sides
    for tx, tz in ((uz, -ux), (-uz, ux)):
        for dn in (0.04, 0.15):
            for lat in (-0.09, 0.0, 0.09):
                pts.append((mx + tx*dn + (-tz)*lat, mz + tz*dn + tx*lat))
    return pts

def ped_pts(p):
    px, pz = p["x"], p["z"]
    rad = math.radians(p["yaw_deg"])
    fx_d, fz_d = math.cos(rad), math.sin(rad)
    pts = []
    for k in range(12):
        a = 2*math.pi*k/12
        pts.append((px + 0.145*math.cos(a), pz + 0.145*math.sin(a)))
    # hood/head front up to 0.56 along face, lateral +-0.26
    for dn in (0.05, 0.17, 0.35, 0.56):
        for lat in (-0.26, 0.0, 0.26):
            pts.append((px + fx_d*dn + (-fz_d)*lat, pz + fz_d*dn + fx_d*lat))
    # sign back/bracket & Z350 halfwidth 0.30 at dn 0.03..0.07
    for dn in (0.02, 0.07):
        for lat in (-0.30, 0.0, 0.30):
            pts.append((px + fx_d*dn + (-fz_d)*lat, pz + fz_d*dn + fx_d*lat))
    # taster both sides
    for tx, tz in ((fz_d, -fx_d), (-fz_d, fx_d)):
        for dn in (0.04, 0.15):
            for lat in (-0.09, 0.0, 0.09):
                pts.append((px + tx*dn + (-tz)*lat, pz + tz*dn + tx*lat))
    return pts

def eval_pts(label, pts):
    pad_bad = 0
    mask_bad = 0
    road_bad = 0
    worst_pad = 999.0
    for x, z in pts:
        if not mask.contains(x, z): mask_bad += 1
        # actual distance to asphalt via radial probes
        dmin = 0.0
        if idx.has_asphalt(x, z):
            road_bad += 1; dmin = 0.0
        else:
            hit = 0.50
            for r in [0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]:
                for k in range(8):
                    a = 2*math.pi*k/8
                    if idx.has_asphalt(x+r*math.cos(a), z+r*math.sin(a)):
                        hit = r; break
                if hit < 0.5 or (hit <= r): break
            dmin = hit if hit < 0.5 else 0.5
        if dmin < 0.5: pad_bad += 1
        worst_pad = min(worst_pad, dmin)
    return mask_bad, road_bad, pad_bad, worst_pad

for j in plan["junctions"]:
    m = j["mast"]
    mb, rb, pb, wp = eval_pts(j["id"], mast_pts(m))
    print(f"MAST {j['id']:30s} ({m['x']:8.2f},{m['z']:8.2f}) yaw={m['boom_yaw_deg']:5.1f}  mask_bad={mb:2d} road={rb:2d} pad50={pb:2d} worst_dist={wp:.2f}")
    for pi, p in enumerate(j["peds"]):
        pmb, prb, ppb, pwp = eval_pts("p", ped_pts(p))
        if pmb or prb or ppb:
            print(f"   PED{pi} {j['id']:28s} ({p['x']:8.2f},{p['z']:8.2f}) yaw={p['yaw_deg']:5.1f} mask_bad={pmb:2d} road={prb:2d} pad50={ppb:2d} worst_dist={pwp:.2f}")
