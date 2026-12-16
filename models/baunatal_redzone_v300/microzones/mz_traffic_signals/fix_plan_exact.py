#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Nudge any planned mast/ped pole whose low geometry is < 0.50m from GM_ASPHALT or outside RedZoneMask."""
import json, math, os, sys
import numpy as np
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300")
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_crosswalks")
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_traffic_signals")
import redzone_common as rc, fsb_exact as fx
import plan_traffic_signals as pts_mod

PLAN_PATH = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_traffic_signals/traffic_signals_plan.json"
idx = fx.ExactFSBIndex()
mask = rc.RedZoneMask()
asph = pts_mod.FastAsphQuery(idx)
pl = pts_mod.Planner()
plan = json.load(open(PLAN_PATH))

HEAD_W, HEAD_D, HEAD_H = 0.34, 0.24, 1.06
BACKPLATE_W, BACKPLATE_H, BACKPLATE_T = 0.56, 1.22, 0.022
LOW_HEAD_DY = 3.08
VISOR_LEN = 0.24
PED_POLE_R, PED_BOX_W, PED_BOX_H, PED_BOX_D = 0.054, 0.34, 0.68, 0.20
PED_BACK_W, PED_BACK_H = 0.48, 0.84
PED_SIGN_SZ = 0.60

def check_low_pts(pts, pad=0.50):
    arr = np.array(pts, dtype=np.float64)
    in_m = all(mask.contains(float(x), float(z)) for x, z in arr)
    road = bool(asph.any_hit(arr, pad=0.0).any())
    pad_hit = bool(asph.any_hit(arr, pad=pad).any())
    # min dist rough
    return in_m, road, pad_hit

def mast_low_pts(mx, mz, boom_yaw, fx_d, fz_d):
    rad = math.radians(boom_yaw)
    ux, uz = math.cos(rad), math.sin(rad)
    bx = (fz_d, -fx_d)  # perpendicular to face
    pts = []
    # footing r=0.22 & flange r=0.16
    for k in range(12):
        a = 2*math.pi*k/12
        pts.append((mx + 0.22*math.cos(a), mz + 0.22*math.sin(a)))
    # low head backplate and housing and visor (centered at fx_d*0.27)
    cx = mx + fx_d * 0.27
    cz = mz + fz_d * 0.27
    # backplate extends along normal from -0.134 to -0.112 relative center
    for s_n in (-0.14, 0.14, 0.13 + VISOR_LEN):
        for sr in (-BACKPLATE_W*0.5, 0.0, BACKPLATE_W*0.5):
            for su in (-BACKPLATE_H*0.5, 0.0, BACKPLATE_H*0.5):
                px = cx + fx_d*s_n + bx[0]*sr
                pz = cz + fz_d*s_n + bx[1]*sr
                pts.append((px, pz))
    # taster both sides (0.18m)
    for tx, tz in ((fz_d, -fx_d), (-fz_d, fx_d)):
        for dn in (0.03, 0.17):
            for lat in (-0.09, 0.0, 0.09):
                pts.append((mx + tx*dn + (-tz)*lat, mz + tz*dn + tx*lat))
    return pts

def ped_low_pts(px, pz, yaw_deg):
    rad = math.radians(yaw_deg)
    fx_d, fz_d = math.cos(rad), math.sin(rad)
    rx, rz = fz_d, -fx_d
    pts = []
    for k in range(10):
        a = 2*math.pi*k/10
        pts.append((px + 0.15*math.cos(a), pz + 0.15*math.sin(a)))
    # ped head center at pole + face*(0.054+0.015+0.10)=0.169; box half D=0.10, visor 0.095 more -> total 0.38, backplate half-width 0.24
    for dn in (0.05, 0.24, 0.37):
        for lat in (-0.25, 0.0, 0.25):
            pts.append((px + fx_d*dn + rx*lat, pz + fz_d*dn + rz*lat))
    # Z350 sign at dn 0.03..0.08 half 0.30
    for dn in (0.025, 0.075):
        for lat in (-0.30, 0.0, 0.30):
            pts.append((px + fx_d*dn + rx*lat, pz + fz_d*dn + rz*lat))
    # taster both sides
    for tx, tz in ((rx, rz), (-rx, -rz)):
        for dn in (0.03, 0.17):
            for lat in (-0.09, 0.0, 0.09):
                pts.append((px + tx*dn + (-tz)*lat, pz + tz*dn + tx*lat))
    return pts

def valid_ped(px, pz, yaw_deg):
    in_m, road, pad_hit = check_low_pts(ped_low_pts(px, pz, yaw_deg), pad=0.50)
    if not in_m or road or pad_hit:
        return False, (in_m, road, pad_hit)
    # ensure faces asphalt in front within 4m
    rad = math.radians(yaw_deg)
    fx_d, fz_d = math.cos(rad), math.sin(rad)
    ts = np.array([0.9, 1.5, 2.2, 3.2])
    q = np.column_stack([px + fx_d*ts, pz + fz_d*ts])
    if not asph.any_hit(q).any():
        return False, "no_asph_ahead"
    return True, "ok"

def nearest_asph_dir(x, z, maxr=4.0):
    best = (999.0, 0.0, 0.0)
    for r in np.arange(0.2, maxr, 0.2):
        for k in range(24):
            a = 2*math.pi*k/24
            if idx.has_asphalt(x + r*math.cos(a), z + r*math.sin(a)):
                if r < best[0]:
                    best = (r, math.cos(a), math.sin(a))
        if best[0] < 900:
            break
    return best

def obstacles_ok_pole(x, z, obs_pad=1.15):
    d2 = (pl.obs_arr[:, 0] - x)**2 + (pl.obs_arr[:, 1] - z)**2
    return float(d2.min()) >= obs_pad * obs_pad

# Fix masts
for j in plan["junctions"]:
    m = j["mast"]
    mx, mz, byaw = float(m["x"]), float(m["z"]), float(m["boom_yaw_deg"])
    brad = math.radians(byaw)
    ux, uz = math.cos(brad), math.sin(brad)
    # pick best of two face dirs
    best_fd = None
    for delta in (-90.0, 90.0):
        fr = math.radians(byaw + delta)
        fxd, fzd = math.cos(fr), math.sin(fr)
        pts = mast_low_pts(mx, mz, byaw, fxd, fzd)
        in_m, road, pad_hit = check_low_pts(pts, pad=0.50)
        score = (100 if in_m else 0) + (50 if not road else 0) + (30 if not pad_hit else 0)
        # also verify boom over asphalt
        bq = pl.check_boom(mx, mz, byaw)
        if bq is None: score -= 100
        if best_fd is None or score > best_fd[0]:
            best_fd = (score, fxd, fzd, in_m, road, pad_hit)
    if best_fd[3] and not best_fd[4] and not best_fd[5]:
        m["face_dir"] = [round(best_fd[1], 5), round(best_fd[2], 5)]
        continue
    # Otherwise nudge mast away from nearest asphalt while preserving mask/obs/boom
    r_a, ax, az = nearest_asph_dir(mx, mz)
    moved = False
    for step in np.arange(0.15, 1.65, 0.10):
        nx0 = mx - ax * step
        nz0 = mz - az * step
        if not mask.contains(nx0, nz0) or not mask.contains(nx0 + 0.22, nz0) or not mask.contains(nx0 - 0.22, nz0) or not mask.contains(nx0, nz0 + 0.22) or not mask.contains(nx0, nz0 - 0.22):
            continue
        if idx.has_asphalt_pad(nx0, nz0, pad=0.65):
            continue
        if not obstacles_ok_pole(nx0, nz0, 1.10):
            continue
        bq = pl.check_boom(nx0, nz0, byaw)
        if bq is None:
            continue
        # try both face dirs
        for delta in (-90.0, 90.0):
            fr = math.radians(byaw + delta)
            fxd, fzd = math.cos(fr), math.sin(fr)
            pts = mast_low_pts(nx0, nz0, byaw, fxd, fzd)
            in_m, road, pad_hit = check_low_pts(pts, pad=0.50)
            if in_m and not road and not pad_hit:
                ky, gy, _ = idx.kerb_verge_y(nx0, nz0)
                gvals = [idx.max_ground_y(nx0, nz0), ky, idx.hgt_at(nx0, nz0)]
                m["x"] = round(nx0, 3); m["z"] = round(nz0, 3)
                m["ky"] = round(ky, 4); m["gy"] = round(gy, 4)
                m["gmin"] = round(min(gvals), 4); m["gmax"] = round(max(gvals), 4)
                m["face_dir"] = [round(fxd, 5), round(fzd, 5)]
                m["max_road_y"] = round(bq["max_road_y"], 4)
                m["over_asph_pts"] = bq["over"]
                m["moved_dx"] = round(-ax*step, 2); m["moved_dz"] = round(-az*step, 2)
                print(f"NUDGED MAST {j['id']:28s} by {step:.2f}m to ({nx0:.2f},{nz0:.2f}) face=({fxd:+.2f},{fzd:+.2f})")
                moved = True
                break
        if moved: break
    if not moved:
        print(f"COULD NOT FIX MAST {j['id']} (r_asph={r_a:.2f}, best={best_fd[3:]})")

# Fix ped poles
for j in plan["junctions"]:
    new_peds = []
    for pi, p in enumerate(j["peds"]):
        px, pz, yaw = float(p["x"]), float(p["z"]), float(p["yaw_deg"])
        ok, why = valid_ped(px, pz, yaw)
        if ok:
            new_peds.append(p)
            continue
        # First try pure yaw rotation (preserve position) for orientations with asphalt ahead
        fixed = False
        for ytry in range(0, 360, 15):
            # must still face road reasonably (similar to original yaw +-75 deg)
            dd = abs(((ytry - yaw + 180.0) % 360.0) - 180.0)
            if dd > 75.0: continue
            if valid_ped(px, pz, ytry)[0]:
                p["yaw_deg"] = float(ytry)
                p["yaw_fixed"] = True
                print(f"ROTATED PED {j['id']}_{pi} ({px:.2f},{pz:.2f}) yaw {yaw:.0f} -> {ytry:.0f}")
                new_peds.append(p)
                fixed = True
                break
        if fixed: continue
        # Else nudge away from asphalt & try yaws
        r_a, ax, az = nearest_asph_dir(px, pz)
        for step in np.arange(0.15, 1.65, 0.10):
            nx0 = px - ax * step
            nz0 = pz - az * step
            if not mask.contains(nx0, nz0) or not mask.contains(nx0 + 0.16, nz0) or not mask.contains(nx0 - 0.16, nz0) or not mask.contains(nx0, nz0 + 0.16) or not mask.contains(nx0, nz0 - 0.16):
                continue
            if idx.has_asphalt_pad(nx0, nz0, pad=0.55):
                continue
            if not obstacles_ok_pole(nx0, nz0, 1.05):
                continue
            for ytry in range(0, 360, 15):
                dd = abs(((ytry - yaw + 180.0) % 360.0) - 180.0)
                if dd > 75.0: continue
                if valid_ped(nx0, nz0, ytry)[0]:
                    p["x"] = round(nx0, 3); p["z"] = round(nz0, 3); p["yaw_deg"] = float(ytry)
                    ky, gy, _ = idx.kerb_verge_y(nx0, nz0)
                    p["ky"] = round(ky, 4); p["gy"] = round(gy, 4)
                    p["nudged"] = True
                    print(f"NUDGED PED {j['id']}_{pi} by {step:.2f}m to ({nx0:.2f},{nz0:.2f}) yaw={ytry:.0f}")
                    new_peds.append(p)
                    fixed = True
                    break
            if fixed: break
        if not fixed:
            print(f"DROPPED PED {j['id']}_{pi} ({px:.2f},{pz:.2f}) yaw={yaw:.0f} why={why}")
    j["peds"] = new_peds

plan["ped_pole_count"] = sum(len(j["peds"]) for j in plan["junctions"])
with open(PLAN_PATH, "w", encoding="utf-8") as f:
    json.dump(plan, f, indent=1, ensure_ascii=True)
print(f"Saved fixed plan: junctions={plan['junction_count']} peds={plan['ped_pole_count']}")
