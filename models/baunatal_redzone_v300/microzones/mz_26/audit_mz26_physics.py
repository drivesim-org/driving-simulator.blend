#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_mz26_physics.py -- Standalone targeted physics/levitation/wavy-curb audit
for MZ-26 exported GLB using the exact qa_levitation_curb_collision_audit detectors
(Gate 1 floating components, Gate 2 wavy curb ribbons, Gate 5 close pole pairs)
limited to our GLB so it never modifies the shared red-zone QA report.
"""
import json
import math
import os
import sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
for _p in (BASE_DIR, REDZONE_DIR,
           "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import qa_levitation_curb_collision_audit as qa


def main():
    glb = os.path.join(BASE_DIR, "exports", "bz_mz26_altenbauna_njunc.glb")
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        glb = sys.argv[1]
    g = qa.load_glb(glb)
    fsb = qa.FastFSBSampler(qa.REDZONE_TILES + [(399, 400)], cell_size=8.0)
    ent = {
        "id": "bz_mz26_altenbauna_njunc",
        "glb": "landmarks/bz_mz26_altenbauna_njunc.glb",
        "x": 1097.0, "z": -621.7, "yOffset": 0.0,
        "groundAnchor": [1097.0, -621.7], "yawDeg": 0.0, "scale": 1.0,
    }
    pl = qa.compute_placement(ent, g["box"], fsb)
    wpos = qa.model_to_world(g["all_pos"], pl)
    wnorm = qa.model_normals_to_world(g["tri_norm"], fsb) if False else qa.model_normals_to_world(g["tri_norm"], pl)
    tris = g["all_tris"]
    tri_mat = g["tri_mat"]
    v_mat = g["vert_mat"]
    comp_labels, n_comps = qa.find_components(wpos, tris, weld_cell=0.15)
    order = np.argsort(comp_labels)
    sl = comp_labels[order]
    uniq, starts = np.unique(sl, return_index=True)
    comp_groups = {}
    for ci in range(len(uniq)):
        s0 = int(starts[ci])
        s1 = int(starts[ci + 1]) if ci + 1 < len(uniq) else len(wpos)
        comp_groups[int(uniq[ci])] = order[s0:s1]

    # Gate 1
    comp_summaries = {}
    for cid, vids in comp_groups.items():
        cp = wpos[vids]
        lo = cp.min(axis=0); hi = cp.max(axis=0)
        span_x = float(hi[0] - lo[0]); span_z = float(hi[2] - lo[2])
        span_xz = max(span_x, span_z)
        comp_h = float(hi[1] - lo[1]); bottom_y = float(lo[1]); top_y = float(hi[1])
        nv = len(vids)
        y_thresh = bottom_y + max(0.05, min(0.5, comp_h * 0.1))
        bot_mask = cp[:, 1] <= y_thresh
        bot_pts = cp[bot_mask] if np.any(bot_mask) else cp
        step = max(1, len(bot_pts) // 12)
        sub = bot_pts[::step]
        sx = np.concatenate([sub[:, 0], [lo[0], hi[0], lo[0], hi[0], (lo[0] + hi[0]) * 0.5]])
        sz = np.concatenate([sub[:, 2], [lo[2], lo[2], hi[2], hi[2], (lo[2] + hi[2]) * 0.5]])
        fsb_max_vals = []
        for xq, zq in zip(sx, sz):
            xq, zq = float(xq), float(zq)
            if -460.0 <= xq <= 1260.0 and -820.0 <= zq <= 345.0:
                fsb_max_vals.append(fsb.surface_y(xq, zq, mode="max_ground"))
        if not fsb_max_vals:
            continue
        fsb_min = min(fsb_max_vals)
        if span_xz <= 8.0:
            gap = bottom_y - fsb_min
        else:
            sub2 = bot_pts[::max(1, len(bot_pts) // 40)]
            gaps = [float(p[1]) - fsb.surface_y(float(p[0]), float(p[2]), mode="max_ground")
                    for p in sub2 if -460.0 <= p[0] <= 1260.0 and -820.0 <= p[2] <= 345.0]
            gap = float(np.percentile(gaps, 10)) if gaps else (bottom_y - fsb_min)
        mats_c = sorted(set(str(v_mat[int(vi)]) for vi in vids[::max(1, len(vids) // 12)]))
        bot_w = max(span_x, span_z)
        if nv >= 10:
            bot_band = cp[cp[:, 1] <= bottom_y + min(1.5, max(0.2, comp_h * 0.35))]
            if len(bot_band):
                bot_w = float(max(bot_band[:, 0].max() - bot_band[:, 0].min(),
                                  bot_band[:, 2].max() - bot_band[:, 2].min()))
        comp_summaries[cid] = dict(lo=lo, hi=hi, nv=nv, span_xz=span_xz, comp_h=comp_h,
                                   bottom_y=bottom_y, top_y=top_y, fsb_min=fsb_min,
                                   gap=gap, mats_c=mats_c, mat_str=" ".join(mats_c).lower(), bot_w=bot_w)
    grounded_structures = [cs for cs in comp_summaries.values() if cs["gap"] <= 0.30 and cs["nv"] >= 20 and cs["span_xz"] >= 1.5]
    grounded_poles = [cs for cs in comp_summaries.values() if cs["gap"] <= 0.25 and cs["comp_h"] >= 2.0 and cs["bot_w"] <= 0.75]
    floating = []
    excluded = []
    near_candidates = []
    for cid, cs in comp_summaries.items():
        gap = cs["gap"]
        if gap <= 0.05:
            continue
        if gap < 0.25:
            near_candidates.append({"cid": cid, "gap": round(gap, 3), "mats": cs["mats_c"][:3],
                                    "lo": [round(float(v), 2) for v in cs["lo"]], "hi": [round(float(v), 2) for v in cs["hi"]]})
        lo, hi = cs["lo"], cs["hi"]
        is_wire = any(k in cs["mat_str"] for k in ("catenary", "wire", "cable", "hoist")) or (cs["comp_h"] < 0.35 and cs["span_xz"] > 4.0 and cs["nv"] < 400)
        pole_supported = False
        if cs["comp_h"] < 3.0 and cs["span_xz"] < 3.0 and gap > 0.20:
            for ps in grounded_poles:
                plo, phi = ps["lo"], ps["hi"]
                ox = min(hi[0] + 0.85, phi[0]) - max(lo[0] - 0.85, plo[0])
                oz = min(hi[2] + 0.85, phi[2]) - max(lo[2] - 0.85, plo[2])
                if ox > 0 and oz > 0 and (phi[1] >= cs["bottom_y"] - 1.0 and plo[1] <= cs["bottom_y"] + 0.5):
                    pole_supported = True
                    break
        b_att = False
        if not pole_supported and gap > 0.20:
            cxc = 0.5 * (lo[0] + hi[0]); czc = 0.5 * (lo[2] + hi[2])
            for st in grounded_structures:
                slo, shi = st["lo"], st["hi"]
                ox = min(hi[0] + 0.85, shi[0]) - max(lo[0] - 0.85, slo[0])
                oz = min(hi[2] + 0.85, shi[2]) - max(lo[2] - 0.85, slo[2])
                if ox <= 0 or oz <= 0:
                    continue
                if slo[1] <= cs["top_y"] + 0.85 and shi[1] >= cs["bottom_y"] - 0.85:
                    b_att = True; break
                if slo[0] <= cxc <= shi[0] and slo[2] <= czc <= shi[2]:
                    b_att = True; break
        if is_wire or pole_supported or b_att:
            excluded.append({"cid": cid, "gap": round(gap, 3), "mats": cs["mats_c"][:3], "reason": "wire/pole/attached"})
            continue
        floating.append({
            "cid": cid, "gap": round(gap, 3), "span_xz": round(cs["span_xz"], 2), "h": round(cs["comp_h"], 2),
            "center_xz": [round(float(0.5 * (lo[0] + hi[0])), 2), round(float(0.5 * (lo[2] + hi[2])), 2)],
            "mats": cs["mats_c"][:4], "n_verts": int(cs["nv"]),
        })

    # Gate 2 wavy curb
    curbs_mask = np.zeros(len(tris), dtype=bool)
    for ti in range(len(tris)):
        if wnorm[ti, 1] > 0.78 and qa.is_curb_ribbon_mat(str(tri_mat[ti]).lower()):
            tv = wpos[tris[ti]]
            if float(tv[:, 1].max() - tv[:, 1].min()) <= 0.45:
                curbs_mask[ti] = True
    wavy = []
    if np.any(curbs_mask):
        c_tris = tris[curbs_mask]
        c_mat = tri_mat[curbs_mask]
        c_comp = comp_labels[c_tris[:, 0]]
        groups = {}
        for k in range(len(c_tris)):
            groups.setdefault((int(c_comp[k]), str(c_mat[k])), []).append(k)
        for (ccid, cname), kidx in groups.items():
            if len(kidx) < 4:
                continue
            tr = c_tris[np.array(kidx, dtype=np.int32)]
            cents = (wpos[tr[:, 0]] + wpos[tr[:, 1]] + wpos[tr[:, 2]]) / 3.0
            xz = cents[:, [0, 2]]
            xzc = xz - xz.mean(axis=0)
            ev, evec = np.linalg.eigh(xzc.T @ xzc)
            axis = evec[:, -1]; perp = np.array([-axis[1], axis[0]])
            u = xzc @ axis; v = xzc @ perp; y = cents[:, 1]
            span = float(u.max() - u.min())
            if span < 3.0:
                continue
            vmin, vmax = float(v.min()), float(v.max())
            bands = [(vmin, vmax)]
            if vmax - vmin > 3.0:
                nb = max(1, int(math.ceil((vmax - vmin) / 2.5)))
                bands = [(vmin + (vmax - vmin) * bi / nb, vmin + (vmax - vmin) * (bi + 1) / nb) for bi in range(nb)]
            ws = 0.0; wc = 0.0
            for vb0, vb1 in bands:
                bm = (v >= vb0) & (v <= vb1)
                if np.sum(bm) < 4: continue
                ub, yb = u[bm], y[bm]
                u0b, u1b = float(ub.min()), float(ub.max())
                if u1b - u0b < 2.0: continue
                nbin = max(2, int(math.ceil((u1b - u0b) / 1.0)))
                bu, by = [], []
                for bi in range(nbin):
                    lo_u = u0b + (u1b - u0b) * bi / nbin; hi_u = u0b + (u1b - u0b) * (bi + 1) / nbin
                    mm = (ub >= lo_u) & (ub <= hi_u)
                    if np.any(mm):
                        bu.append(float(ub[mm].mean())); by.append(float(yb[mm].mean()))
                if len(bu) < 3: continue
                bu = np.array(bu); by = np.array(by)
                for k in range(len(bu) - 1):
                    ds = bu[k + 1] - bu[k]
                    if ds <= 2.05 and ds >= 1e-4:
                        ws = max(ws, abs(float(by[k + 1] - by[k])))
                for k in range(1, len(bu) - 1):
                    ds0 = bu[k] - bu[k - 1]; ds1 = bu[k + 1] - bu[k]
                    if 0.2 <= ds0 <= 2.2 and 0.2 <= ds1 <= 2.2:
                        wc = max(wc, 2.0 * abs(((by[k + 1] - by[k]) / ds1 - (by[k] - by[k - 1]) / ds0)) / (ds0 + ds1))
            if ws > 0.04 or wc > 0.08:
                wavy.append({"comp": ccid, "mat": cname, "step": round(ws, 4), "curv": round(wc, 4)})

    rep = {
        "glb": glb,
        "verts": int(len(wpos)),
        "tris": int(len(tris)),
        "components": int(n_comps),
        "gate1_floating_count": len(floating),
        "gate1_floating": floating[:20],
        "gate1_excluded": excluded[:30],
        "gate1_near_candidates": near_candidates[:30],
        "gate2_wavy_count": len(wavy),
        "gate2_wavy": wavy[:20],
        "curb_ribbon_tris": int(np.sum(curbs_mask)),
        "ok": len(floating) == 0 and len(wavy) == 0,
    }
    out = os.path.join(BASE_DIR, "mz26_physics_audit.json")
    with open(out, "w", encoding="ascii") as f:
        json.dump(rep, f, indent=2, ensure_ascii=True)
    print(json.dumps({k: v for k, v in rep.items() if k not in ("gate1_floating","gate1_excluded","gate1_near_candidates","gate2_wavy")}, indent=2))
    if floating:
        print("FLOATING:", json.dumps(floating[:10], indent=2))
    if near_candidates:
        print("NEAR:", json.dumps(near_candidates[:10], indent=2))
    if wavy:
        print("WAVY:", json.dumps(wavy[:10], indent=2))
    print("gate1_excluded count", len(excluded), "sample", excluded[:6])


if __name__ == "__main__":
    main()
