#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
replan_wayfinding_poles.py -- Local pole-deduplication replanner for
bz_redzone_wayfinding_de.

Keeps every wayfinding item that is already >= MIN_POLE_DIST from all external
poles untouched, and re-searches only conflicting items around their junction
using the same hard gates as plan_wayfinding.py plus an external-pole distance
gate (all posts of twin-post towers checked).

Strictly ASCII / English identifiers and JSON output (zero Cyrillic).
"""

import json
import math
import os
import sys
import time

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSSWALK_DIR = os.path.join(MICROZONES_DIR, "mz_crosswalks")
for _p in (BASE_DIR, CROSSWALK_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx
import plan_wayfinding as pw

PLAN_JSON = os.path.join(BASE_DIR, "wayfinding_plan.json")
EXT_POLES_JSON = os.path.join(BASE_DIR, "external_poles_snapshot.json")
FURN_JSON = os.path.join(MICROZONES_DIR, "mz_street_furniture", "street_furniture_manifest.json")
THA57_SAFE_PAD = pw.THA57_SAFE_PAD
MIN_POLE_DIST = 8.45   # hard gate: > 8.0 m from every external pole (all posts)
TOWER_POST_SEP = 0.96


def load_external_poles():
    data = json.load(open(EXT_POLES_JSON, "r", encoding="utf-8"))
    seen = set()
    poles = []
    for _node, lst in data.items():
        for p in lst:
            mats = " ".join(p.get("mats", [])).lower()
            # Skip hedges, foliage, building facades, pavilion glass
            if any(k in mats for k in ("hedge", "foliage", "pavilion", "glass",
                                       "spandrel", "plinth", "stucco", "brick", "wall", "facade")):
                continue
            if float(p.get("h", 0.0)) < 2.4 or float(p.get("bw", 0.0)) > 0.55:
                continue
            key = (round(float(p["x"]), 1), round(float(p["z"]), 1))
            if key in seen:
                continue
            seen.add(key)
            poles.append((float(p["x"]), float(p["z"]), p.get("glb", ""), float(p.get("h", 0.0))))
    return poles


def load_extra_points():
    """Our own street furniture points as additional avoidance anchors."""
    pts = []
    if os.path.exists(FURN_JSON):
        man = json.load(open(FURN_JSON, "r", encoding="utf-8"))
        for it in man.get("items", []):
            if "x" in it and "z" in it:
                pts.append((float(it["x"]), float(it["z"])))
    return pts


def post_points(kind, x, z, fx_dir, fz_dir):
    if kind == "tower":
        rx, rz = fz_dir, -fx_dir
        return [(x, z),
                (x + rx * TOWER_POST_SEP * 0.5, z + rz * TOWER_POST_SEP * 0.5),
                (x - rx * TOWER_POST_SEP * 0.5, z - rz * TOWER_POST_SEP * 0.5)]
    return [(x, z)]


def min_pole_dist(kind, x, z, fx_dir, fz_dir, poles):
    pts = post_points(kind, x, z, fx_dir, fz_dir)
    best = 1e9
    for px, pz, _glb, _h in poles:
        for qx, qz in pts:
            d = math.hypot(px - qx, pz - qz)
            if d < best:
                best = d
    return best


def find_spot_no_pole(cx, cz, idx, mask, occ, win, furn_arr, half_w, depth_front, depth_back,
                      chosen_arr, poles, kind, min_furn_dist, min_chosen_dist,
                      r_min, r_max, tight_asph=False, min_pole_dist_req=MIN_POLE_DIST):
    r = r_min
    while r <= r_max + 1e-6:
        n_ang = 96
        for k in range(n_ang):
            ang = 2.0 * math.pi * k / n_ang
            px = cx + r * math.cos(ang)
            pz = cz + r * math.sin(ang)

            if pw.in_tha57_safe(px, pz, THA57_SAFE_PAD):
                continue
            if not mask.contains(px, pz, margin_px=0):
                continue
            if win.get_asph_pad(px, pz, tight=tight_asph):
                continue

            fx_dir = cx - px
            fz_dir = cz - pz
            fl = math.hypot(fx_dir, fz_dir)
            if fl < 1e-3:
                continue
            fx_dir /= fl
            fz_dir /= fl
            tx, tz = -fz_dir, fx_dir

            if occ.rect_hits(px, pz, fx_dir, fz_dir, half_w, depth_front, depth_back, pad=0.45):
                continue

            c_ok = True
            for su in (-1.0, -0.5, 0.0, 0.5, 1.0):
                for sv in (-depth_back, 0.0, depth_front):
                    qx = px + fx_dir * sv + tx * (su * half_w)
                    qz = pz + fz_dir * sv + tz * (su * half_w)
                    if pw.in_tha57_safe(qx, qz, 10.0) or not mask.contains(qx, qz, margin_px=0):
                        c_ok = False
                        break
                    if win.get_asph_pad(qx, qz, tight=True):
                        c_ok = False
                        break
                if not c_ok:
                    break
            if not c_ok:
                continue

            if len(furn_arr) > 0:
                d0 = float(np.min(np.hypot(furn_arr[:, 0] - px, furn_arr[:, 1] - pz)))
                if d0 < min_furn_dist:
                    continue
                for su in (-0.75 * half_w, 0.75 * half_w):
                    ex = px + tx * su
                    ez = pz + tz * su
                    if float(np.min(np.hypot(furn_arr[:, 0] - ex, furn_arr[:, 1] - ez))) < 1.6:
                        c_ok = False
                        break
                if not c_ok:
                    continue
            else:
                d0 = 99.0

            if len(chosen_arr) > 0:
                if float(np.min(np.hypot(chosen_arr[:, 0] - px, chosen_arr[:, 1] - pz))) < min_chosen_dist:
                    continue

            d_pole = min_pole_dist(kind, px, pz, fx_dir, fz_dir, poles)
            if d_pole < min_pole_dist_req:
                continue

            y_est = win.get_y(px, pz)
            if y_est is None:
                continue

            hits = idx.hits_at(px, pz)
            if not hits:
                continue
            ky, gy, mats = idx.kerb_verge_y(px, pz)
            if 0 in mats:
                continue
            return {
                "x": round(px, 3),
                "z": round(pz, 3),
                "r_from_junc": round(r, 2),
                "fx": round(fx_dir, 5),
                "fz": round(fz_dir, 5),
                "tx": round(tx, 5),
                "tz": round(tz, 5),
                "yaw_from_north_deg": round(math.degrees(math.atan2(fx_dir, -fz_dir)), 2),
                "ky": round(float(ky), 4),
                "gy": round(float(gy), 4),
                "mats": sorted(mats),
                "d_furn": round(d0, 2),
            }
        r += 0.5
    return None


def main():
    t0 = time.time()
    plan = json.load(open(PLAN_JSON, "r", encoding="utf-8"))
    poles = load_external_poles()
    print(f"[replan] external real poles: {len(poles)}", flush=True)

    idx, furn_pts = pw.load_existing_furniture()
    extra = load_extra_points()
    furn_all = [(p[0], p[1]) for p in furn_pts] + extra
    furn_arr = np.array(furn_all, dtype=np.float64)
    mask = rc.RedZoneMask()
    occ = pw.OccupancyIndex(pw.BLDG_NPZ, pw.BLDG_JSON)
    windows = {}

    def get_win(cx, cz):
        key = (int(round(cx / 25.0)), int(round(cz / 25.0)))
        if key not in windows:
            windows[key] = pw.LocalWindow(idx, mask, cx, cz, half=30.0, res=0.25)
        return windows[key]

    items = []
    for it in plan["streets"]:
        items.append(("street", it))
    for it in plan["towers"]:
        items.append(("tower", it))
    for it in plan["parkleit"]:
        items.append(("parkleit", it))

    # Current positions of all items
    pos_by_id = {it["id"]: (float(it["x"]), float(it["z"])) for _k, it in items}

    # Identify conflicts
    conflicts = []
    for kind, it in items:
        d = min_pole_dist(kind, float(it["x"]), float(it["z"]),
                          float(it["fx"]), float(it["fz"]), poles)
        if d < MIN_POLE_DIST:
            conflicts.append((d, kind, it))
    conflicts.sort(key=lambda c: c[0])
    print(f"[replan] conflicting items: {len(conflicts)}", flush=True)
    for d, kind, it in conflicts:
        print(f"  conflict {kind:8s} {it['id']:16s} @({it['x']:.2f},{it['z']:.2f}) d={d:.2f}m", flush=True)

    # Relocate towers first, then parkleit, then streets
    order_prio = {"tower": 0, "parkleit": 1, "street": 2}
    conflicts.sort(key=lambda c: (order_prio[c[1]], c[0]))

    moved = []
    failed = []
    for d_old, kind, it in conflicts:
        if kind == "tower":
            half_w_list = [(1.30, 2.2, 10.0, 4.0, 26.0, False),
                           (1.22, 1.6, 6.0, 4.0, 38.0, True)]
        elif kind == "parkleit":
            half_w_list = [(0.68, 2.0, 8.0, 4.0, 26.0, False),
                           (0.62, 1.6, 5.0, 4.0, 36.0, True)]
        else:
            half_w_list = [(0.92, 2.0, 8.0, 3.5, 26.0, False),
                           (0.88, 1.6, 5.0, 3.5, 38.0, True)]

        jx, jz = [float(v) for v in it["junction_xy"]]
        win = get_win(jx, jz)
        # All other items as obstacles
        other = [pos_by_id[iid] for iid in pos_by_id if iid != it["id"]]
        spot = None
        for attempt, (hw, mf, mc, rmin, rmax, ta) in enumerate(half_w_list):
            other_arr = np.array(other, dtype=np.float64) if other else np.zeros((0, 2))
            spot = find_spot_no_pole(
                jx, jz, idx, mask, occ, win, furn_arr, hw, 0.24, 0.24,
                other_arr, poles, kind, mf, min(mc, 5.0 if attempt else 8.0),
                rmin, rmax, tight_asph=ta,
            )
            if spot is not None:
                break
        if spot is None:
            # Extended fallback radius with relaxed spacing, still preserving hard gates
            other_arr = np.array(other, dtype=np.float64) if other else np.zeros((0, 2))
            spot = find_spot_no_pole(
                jx, jz, idx, mask, occ, win, furn_arr, half_w_list[-1][0], 0.24, 0.24,
                other_arr, poles, kind, 1.6, 4.0, 4.0, 46.0, tight_asph=True,
            )
        if spot is None:
            failed.append((kind, it["id"], round(d_old, 2)))
            print(f"  [FAIL] {kind} {it['id']}", flush=True)
            continue
        old_xy = (it["x"], it["z"])
        it.update(spot)
        pos_by_id[it["id"]] = (float(it["x"]), float(it["z"]))
        d_new = min_pole_dist(kind, float(it["x"]), float(it["z"]),
                              float(it["fx"]), float(it["fz"]), poles)
        moved.append((it["id"], kind, old_xy, (it["x"], it["z"]), round(d_old, 2), round(d_new, 2)))
        print(f"  [MOVE] {kind:8s} {it['id']:16s} ({old_xy[0]:.2f},{old_xy[1]:.2f}) -> "
              f"({it['x']:.2f},{it['z']:.2f}) r={it['r_from_junc']} d_pole {d_old:.2f}->{d_new:.2f}m "
              f"d_furn={it['d_furn']}", flush=True)

    # Final global verification of all items
    still_bad = []
    min_all = 1e9
    for kind, it in items:
        d = min_pole_dist(kind, float(it["x"]), float(it["z"]),
                          float(it["fx"]), float(it["fz"]), poles)
        min_all = min(min_all, d)
        if d < 8.0:
            still_bad.append((it["id"], round(d, 2)))
    print(f"[replan] moved={len(moved)} failed={len(failed)} still_bad(<8.0m)={still_bad} "
          f"min_dist={min_all:.2f}m ({time.time()-t0:.1f}s)", flush=True)
    if failed or still_bad:
        raise RuntimeError(f"Replan failed: failed={failed} still_bad={still_bad}")

    with open(PLAN_JSON, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=1, ensure_ascii=True)
    print(f"[replan] saved {PLAN_JSON}", flush=True)


if __name__ == "__main__":
    main()
