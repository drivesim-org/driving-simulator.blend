#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
finalize_plan.py -- Deterministic final placement solver for Baunatal NVV Bus Stops.

Uses baked 3D obstacle vertices (obstacles_cache.json) + existing collision boxes +
exact FSB GM_ASPHALT triangles to place at every real Baunatal OSM stop inside
RedZoneMask (excluding ZOB and THA 5-7):
  - Baunatal NVV red glass bus shelters (furniture_de.add_baunatal_bus_shelter)
  - NVV H-stop pylons (furniture_de.add_nvv_stop_pylon)
  - German timber/steel waiting benches (furniture_de.add_german_park_bench)
>= 0.35 m clear of GM_ASPHALT, non-overlapping with ALL buildings/existing props/
own items, and front (+Y) facing the nearest carriageway.

Writes bus_stops_plan.json.
Strictly ASCII / English (zero Cyrillic).
"""

import json
import math
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MX_CW_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for _p in (BASE_DIR, MX_CW_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import plan_bus_stops as pbs
import fsb_exact as fx
import redzone_common as rc

STOPS = pbs.STOPS

# Local footprints (local X along length, local Y depth, +Y = road-facing front)
SHELTER_FP = {
    2: (-2.43, 2.43, -1.03, 1.13),   # bays=2, L=4.5, collider 4.85 x 2.05
    1: (-1.31, 1.31, -1.03, 1.13),   # bays=1, L=2.25
}
PYLON_FP = (-0.30, 0.30, -0.16, 0.30)
BENCH_FP = (-0.92, 0.92, -0.38, 0.38)


def rot_to_world(cx, cz, yaw_deg, lx, ly):
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    return (cx + lx * c - ly * s, cz - lx * s - ly * c)


def world_to_local(cx, cz, yaw_deg, wx, wz):
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    dx, dz = wx - cx, wz - cz
    return (dx * c - dz * s, -dx * s - dz * c)


def rect_overlap(c1, z1, yaw1, fp1, c2, z2, yaw2, fp2, pad=0.45):
    """SAT overlap test between two local rects expanded by pad."""
    x0, x1, y0, y1 = fp1
    a = (0.5 * (x1 - x0) + pad, 0.5 * (y1 - y0) + pad)
    u0, u1, v0, v1 = fp2
    b = (0.5 * (u1 - u0) + pad, 0.5 * (v1 - v0) + pad)
    ca = math.radians(yaw1)
    cb = math.radians(yaw2)
    axes = []
    for ang in (ca, cb):
        axes.append((math.cos(ang), -math.sin(ang)))
        axes.append((-math.sin(ang), -math.cos(ang)))
    dx, dz = c2 - c1, z2 - z1
    for ax, az in axes:
        ra = a[0] * abs(ax * math.cos(ca) + az * (-math.sin(ca))) + \
             a[1] * abs(ax * (-math.sin(ca)) + az * (-math.cos(ca)))
        rb = b[0] * abs(ax * math.cos(cb) + az * (-math.sin(cb))) + \
             b[1] * abs(ax * (-math.sin(cb)) + az * (-math.cos(cb)))
        if abs(dx * ax + dz * az) > ra + rb:
            return False
    return True


def fp_points(cx, cz, yaw, fp, step=1.0):
    x0, x1, y0, y1 = fp
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    nu = max(1, int(math.ceil((x1 - x0) / step)))
    nv = max(1, int(math.ceil((y1 - y0) / step)))
    out = []
    for iu in range(nu + 1):
        lx = x0 + (x1 - x0) * iu / nu
        for iv in range(nv + 1):
            ly = y0 + (y1 - y0) * iv / nv
            out.append((cx + lx * c - ly * s, cz - lx * s - ly * c))
    return out


def fp_perimeter(cx, cz, yaw, fp, step=0.55):
    x0, x1, y0, y1 = fp
    out = []
    n = max(2, int(math.ceil((x1 - x0) / step)))
    for k in range(n + 1):
        lx = x0 + (x1 - x0) * k / n
        out.append(rot_to_world(cx, cz, yaw, lx, y0))
        out.append(rot_to_world(cx, cz, yaw, lx, y1))
    m = max(2, int(math.ceil((y1 - y0) / step)))
    for k in range(1, m):
        ly = y0 + (y1 - y0) * k / m
        out.append(rot_to_world(cx, cz, yaw, x0, ly))
        out.append(rot_to_world(cx, cz, yaw, x1, ly))
    return out


def face_yaw_toward_road(grad_nx, grad_nz):
    return math.degrees(math.atan2(-grad_nx, -grad_nz)) % 360.0


class FinalPlanner:
    def __init__(self):
        self.pl = pbs.Planner()
        self.idx = self.pl.idx
        self.cache = json.load(open(os.path.join(BASE_DIR, "obstacles_cache.json"), "r", encoding="utf-8"))
        self.placed = []
        self.item_seq = 0
        self.plan = {"module": "mz_bus_stops", "id": "bz_redzone_nvv_bus_stops", "stops": [], "items": []}
        self.g_cache = {}

    def obs_for(self, stop_id, pole_idx, px, pz):
        key = f"{stop_id}|{pole_idx}|{px:.1f}|{pz:.1f}"
        e = self.cache.get(key)
        if not e or not e.get("obstacles"):
            return np.zeros((0, 2))
        return np.array(e["obstacles"], dtype=np.float64)

    def get_grid(self, stop_id, pole_idx, px, pz, half, res, max_h):
        key = (stop_id, pole_idx, half, res, max_h)
        if key in self.g_cache:
            return self.g_cache[key]
        obs = self.obs_for(stop_id, pole_idx, px, pz)
        g = self.pl.build_grid(px, pz, half=half, res=res, obs_pts=obs)
        g["obs_pts"] = obs
        # Rebuild tight cbox grid mask (only 0.10 m dilation instead of 0.45 m)
        # and exact OBB clearance is enforced in exact_check().
        nx, nz = g["nx"], g["nz"]
        x0g, z0g = g["x0"], g["z0"]
        cbox_t = np.zeros((nz, nx), dtype=bool)
        r_cb = int(math.ceil(0.10 / res))
        for cid, kind, bx0, bx1, bz0, bz1, *_ in self.pl.cboxes:
            if bx1 + 1.0 < px - half or bx0 - 1.0 > px + half or bz1 + 1.0 < pz - half or bz0 - 1.0 > pz + half:
                continue
            ix0 = max(0, int(math.floor((bx0 - x0g) / res)) - r_cb)
            ix1 = min(nx - 1, int(math.ceil((bx1 - x0g) / res)) + r_cb)
            iz0 = max(0, int(math.floor((bz0 - z0g) / res)) - r_cb)
            iz1 = min(nz - 1, int(math.ceil((bz1 - z0g) / res)) + r_cb)
            if ix0 <= ix1 and iz0 <= iz1:
                cbox_t[iz0:iz1 + 1, ix0:ix1 + 1] = True
        g["cbox_tight"] = cbox_t
        g["clean_any"] = g["in_rz"] & (~g["asph_dil"]) & (~cbox_t)
        g["clean"] = g["clean_any"] & g["good_mat"]
        self.g_cache[key] = g
        return g

    def cbox_clear(self, cx, cz, yaw, fp, pad=0.16):
        """Exact SAT clearance test against existing OBB/AABB collision boxes."""
        x0, x1, y0, y1 = fp
        a = (0.5 * (x1 - x0) + pad, 0.5 * (y1 - y0) + pad)
        ca = math.radians(yaw)
        ex_x, ex_z = math.cos(ca), -math.sin(ca)
        ey_x, ey_z = -math.sin(ca), -math.cos(ca)
        for cid, kind, bx0, bx1, bz0, bz1, bcx, bcz, L, W, byaw in self.pl.cboxes:
            # quick aabb reject
            if bx1 + 1.5 < cx - 4 or bx0 - 1.5 > cx + 4 or bz1 + 1.5 < cz - 4 or bz0 - 1.5 > cz + 4:
                continue
            b = (0.5 * L, 0.5 * W)
            cbx, cbz = math.cos(byaw), -math.sin(byaw)   # box local +X in world XZ (yaw convention)
            cbyx, cbyz = -math.sin(byaw), -math.cos(byaw)
            dx, dz = bcx - cx, bcz - cz
            sep = False
            for ax, az in ((ex_x, ex_z), (ey_x, ey_z), (cbx, cbz), (cbyx, cbyz)):
                ra = a[0] * abs(ax * ex_x + az * ex_z) + a[1] * abs(ax * ey_x + az * ey_z)
                rb = b[0] * abs(ax * cbx + az * cbz) + b[1] * abs(ax * cbyx + az * cbyz)
                if abs(dx * ax + dz * az) > ra + rb:
                    sep = True
                    break
            if not sep:
                return False
        return True

    def overlaps_placed(self, cx, cz, yaw, fp, pad=0.45):
        for q in self.placed:
            if rect_overlap(cx, cz, yaw, fp, q["cx"], q["cz"], q["yaw"], q["fp"], pad=pad):
                return True
        return False

    def grid_ok(self, g, pts):
        """Hard-mask check only (redzone, GM_ASPHALT+0.35m). Exact OBB cbox clearance
        and per-vertex obstacle clearance are verified precisely in exact_check()."""
        hard = g.get("hard_ok")
        if hard is None:
            hard = g["in_rz"] & (~g["asph_dil"])
            g["hard_ok"] = hard
        for wx, wz in pts:
            ci = self.pl.grid_cell(g, wx, wz)
            if ci is None or not hard[ci[1], ci[0]]:
                return False
        return True

    def exact_check(self, cx, cz, yaw, fp, g, asph_clear=0.35, obs_clear=0.38):
        pts = fp_points(cx, cz, yaw, fp, step=0.75) + fp_perimeter(cx, cz, yaw, fp, step=0.60)
        for wx, wz in pts:
            if not self.pl.rz.contains(wx, wz):
                return False, "rz"
            if pbs.in_zob(wx, wz, 1.5) or pbs.in_tha57(wx, wz, 1.5):
                return False, "excl"
        hits = self.pl.asph.any_hit(np.array(pts), pad=asph_clear)
        if np.any(hits):
            return False, "asph"
        # exact obstacle clearance check: no obstacle vertex inside expanded footprint,
        # and min distance from perimeter samples to obstacle vertices >= obs_clear
        obs = g.get("obs_pts")
        if obs is None or len(obs) == 0:
            return True, "ok"
        # local transform of obs vertices into item frame
        x0, x1, y0, y1 = fp
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        dx = obs[:, 0] - cx
        dz = obs[:, 1] - cz
        lu = dx * c - dz * s
        lv = -dx * s - dz * c
        inside = (lu >= x0 - 0.24) & (lu <= x1 + 0.24) & (lv >= y0 - 0.24) & (lv <= y1 + 0.24)
        if np.any(inside):
            return False, "obs_inside"
        # distance from perimeter points to nearest obstacle vertex (only if obs near bbox)
        near = (np.abs(dx) <= max(abs(x0), abs(x1)) + 1.5) & (np.abs(dz) <= max(abs(y0), abs(y1)) + 1.5)
        if np.any(near):
            sub = obs[near]
            for wx, wz in pts:
                d2 = (sub[:, 0] - wx) ** 2 + (sub[:, 1] - wz) ** 2
                if float(d2.min()) < obs_clear * obs_clear:
                    return False, "obs_near"
        if not self.cbox_clear(cx, cz, yaw, fp, pad=0.16):
            return False, "cbox"
        return True, "ok"

    def place_shelter(self, st, pole_idx, bays):
        px, pz, _ = st["poles"][pole_idx]
        fp = SHELTER_FP[bays]
        halfL = 0.5 * (fp[1] - fp[0])
        g = self.get_grid(st["id"], pole_idx, px, pz, half=24.0, res=0.55, max_h=2.95)
        xs, zs = g["xs"], g["zs"]
        js, is_ = np.where(g["clean_any"] & (g["dist"] >= 1.3) & (g["dist"] <= 6.8))
        grid_cands = []
        for j, i in zip(js, is_):
            cx, cz = float(xs[i]), float(zs[j])
            d_pole = math.hypot(cx - px, cz - pz)
            if d_pole > (16.0 if bays == 2 else 13.0):
                continue
            yaw = face_yaw_toward_road(float(g["nx_a"][j, i]), float(g["nz_a"][j, i]))
            if self.overlaps_placed(cx, cz, yaw, fp, pad=0.45):
                continue
            pts = fp_points(cx, cz, yaw, fp, step=1.2)
            if not self.grid_ok(g, pts):
                continue
            ad = float(g["dist"][j, i])
            m_here = int(g["mat"][j, i])
            mat_bonus = 0.0 if m_here in (7, 8, 9) else 1.5
            n_good = sum(1 for wx, wz in pts if (lambda ci: ci is not None and g["good_mat"][ci[1], ci[0]])(self.pl.grid_cell(g, wx, wz)))
            frac_good = n_good / float(len(pts))
            score = d_pole + abs(ad - 2.5) * 0.7 + mat_bonus - frac_good * 1.2
            grid_cands.append((score, cx, cz, yaw, d_pole, ad, m_here, frac_good))
        grid_cands.sort(key=lambda t: t[0])
        good = []
        for cand in grid_cands[:900]:
            score, cx, cz, yaw, d_pole, ad, m_here, fg = cand
            ok, why = self.exact_check(cx, cz, yaw, fp, g, asph_clear=0.35)
            if not ok:
                continue
            # front must face actual asphalt within 1.5..6.5 m
            fy = (-math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)))
            front_ok = False
            for dd in (1.2, 1.6, 2.0, 2.4, 2.8, 3.2, 3.6, 4.0, 4.4, 4.8, 5.2, 5.6, 6.0, 6.5, 7.0):
                if self.pl.asph.hit(cx + fy[0] * dd, cz + fy[1] * dd):
                    front_ok = True
                    break
            if not front_ok:
                continue
            good.append((score, cx, cz, yaw, d_pole, ad, m_here, fg))
            if len(good) >= 4:
                break
        return good

    def place_small(self, st, pole_idx, kind, max_r=9.0):
        px, pz, _ = st["poles"][pole_idx]
        fp = PYLON_FP if kind == "pylon" else BENCH_FP
        max_h = 3.45 if kind == "pylon" else 2.95
        res = 0.50
        g = self.get_grid(st["id"], pole_idx, px, pz, half=max_r + 4.0, res=res, max_h=max_h)
        xs, zs = g["xs"], g["zs"]
        pref_ad = 1.3 if kind == "pylon" else 1.7
        js, is_ = np.where(g["clean_any"] & (g["dist"] >= 0.42) & (g["dist"] <= 8.5))
        grid_cands = []
        dyaws = (0.0,) if kind == "pylon" else (0.0, 15.0, -15.0)
        for j, i in zip(js, is_):
            cx, cz = float(xs[i]), float(zs[j])
            d_pole = math.hypot(cx - px, cz - pz)
            if d_pole > max_r:
                continue
            base_yaw = face_yaw_toward_road(float(g["nx_a"][j, i]), float(g["nz_a"][j, i]))
            ad = float(g["dist"][j, i])
            m_here = int(g["mat"][j, i])
            mat_bonus = 0.0 if m_here in (7, 8, 9, 12, 2) else 0.8
            for dyaw in dyaws:
                yaw = (base_yaw + dyaw) % 360.0
                if self.overlaps_placed(cx, cz, yaw, fp, pad=0.40):
                    continue
                pts = fp_points(cx, cz, yaw, fp, step=0.6)
                if not self.grid_ok(g, pts):
                    continue
                score = d_pole + abs(ad - pref_ad) * 0.45 + mat_bonus + abs(dyaw) * 0.015
                grid_cands.append((score, cx, cz, yaw, d_pole, ad, m_here))
                break
        grid_cands.sort(key=lambda t: t[0])
        good = []
        for cand in grid_cands[:400]:
            score, cx, cz, yaw, d_pole, ad, m_here = cand
            ok, why = self.exact_check(cx, cz, yaw, fp, g, asph_clear=0.35)
            if not ok:
                continue
            good.append(cand)
            if len(good) >= 3:
                break
        return good

    def run(self):
        plan = self.plan
        for st in STOPS:
            print(f"\n=== {st['id']} ({st['name']}) lines={st['lines']} ===", flush=True)
            stop_entry = {
                "id": st["id"], "name": st["name"], "display": st["display"],
                "lines": st["lines"], "poles": st["poles"], "shelter": None, "pylons": [], "benches": [],
            }
            # 1) Shelter
            if st.get("needs_shelter"):
                ch = None
                sp_order = [st["shelter_pole"]] + [k for k in range(len(st["poles"])) if k != st["shelter_pole"]]
                for bays in (2, 1):
                    for sp_i in sp_order:
                        cands = self.place_shelter(st, sp_i, bays)
                        if cands:
                            ch = (bays, sp_i, cands[0])
                            break
                    if ch is not None:
                        break
                if ch is None:
                    print("  SHELTER: NO VALID SPOT", flush=True)
                else:
                    bays, sp_i, (score, cx, cz, yaw, d_pole, ad, m_here, fg) = ch
                    ky = float(self.idx.kerb_verge_y(cx, cz)[0])
                    fp = SHELTER_FP[bays]
                    card = {
                        "idx": self.item_seq, "kind": "bus_shelter", "stop": st["id"], "stop_name": st["name"],
                        "lines": st["lines"], "bays": bays, "wx": round(cx, 2), "wz": round(cz, 2),
                        "yaw": round(yaw, 2), "ky": round(ky, 3), "pole_idx": sp_i,
                        "pole_wx": st["poles"][sp_i][0], "pole_wz": st["poles"][sp_i][1],
                        "dist_pole": round(d_pole, 2), "ad": round(ad, 2), "mat": m_here,
                    }
                    plan["items"].append(card)
                    stop_entry["shelter"] = card
                    self.placed.append({"kind": "bus_shelter", "cx": cx, "cz": cz, "yaw": yaw, "fp": fp})
                    self.item_seq += 1
                    print(f"  SHELTER bays={bays} near pole[{sp_i}] -> ({cx:.2f},{cz:.2f}) yaw={yaw:.2f} d={d_pole:.2f} ad={ad:.2f} m={m_here} fg={fg:.2f} ky={ky:.2f}", flush=True)
            # 2) Pylons
            for pi, (px, pz, fl) in enumerate(st["poles"]):
                cands = self.place_small(st, pi, "pylon", max_r=10.5)
                if not cands:
                    print(f"  PYLON pole[{pi}] ({px},{pz}) NO SPOT", flush=True)
                    continue
                score, cx, cz, yaw, d_pole, ad, m_here = cands[0]
                ky = float(self.idx.kerb_verge_y(cx, cz)[0])
                card = {
                    "idx": self.item_seq, "kind": "nvv_stop_pylon", "stop": st["id"], "stop_name": st["name"],
                    "display": st["display"], "lines": st["lines"], "pole_idx": pi,
                    "pole_wx": px, "pole_wz": pz, "flags": fl,
                    "wx": round(cx, 2), "wz": round(cz, 2), "yaw": round(yaw, 2),
                    "ky": round(ky, 3), "dist_pole": round(d_pole, 2), "ad": round(ad, 2), "mat": m_here,
                }
                plan["items"].append(card)
                stop_entry["pylons"].append(card)
                self.placed.append({"kind": "nvv_stop_pylon", "cx": cx, "cz": cz, "yaw": yaw, "fp": PYLON_FP})
                self.item_seq += 1
                print(f"  PYLON pole[{pi}] ({px},{pz}) -> ({cx:.2f},{cz:.2f}) yaw={yaw:.2f} d={d_pole:.2f} ad={ad:.2f} m={m_here} ky={ky:.2f}", flush=True)
            # 3) Benches
            for bp in st.get("benches", []):
                bpx, bpz, _ = st["poles"][bp]
                cands = self.place_small(st, bp, "bench", max_r=10.0)
                if not cands:
                    print(f"  BENCH pole[{bp}] ({bpx},{bpz}) NO SPOT", flush=True)
                    continue
                score, cx, cz, yaw, d_pole, ad, m_here = cands[0]
                ky = float(self.idx.kerb_verge_y(cx, cz)[0])
                card = {
                    "idx": self.item_seq, "kind": "german_park_bench", "stop": st["id"], "stop_name": st["name"],
                    "pole_idx": bp, "pole_wx": bpx, "pole_wz": bpz,
                    "wx": round(cx, 2), "wz": round(cz, 2), "yaw": round(yaw, 2),
                    "ky": round(ky, 3), "dist_pole": round(d_pole, 2), "ad": round(ad, 2), "mat": m_here,
                }
                plan["items"].append(card)
                stop_entry["benches"].append(card)
                self.placed.append({"kind": "german_park_bench", "cx": cx, "cz": cz, "yaw": yaw, "fp": BENCH_FP})
                self.item_seq += 1
                print(f"  BENCH pole[{bp}] ({bpx},{bpz}) -> ({cx:.2f},{cz:.2f}) yaw={yaw:.2f} d={d_pole:.2f} ad={ad:.2f} m={m_here} ky={ky:.2f}", flush=True)
            plan["stops"].append(stop_entry)
        out = os.path.join(BASE_DIR, "bus_stops_plan.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=1)
        print(f"\nSaved plan: {out} items={len(plan['items'])}")


if __name__ == "__main__":
    FinalPlanner().run()
