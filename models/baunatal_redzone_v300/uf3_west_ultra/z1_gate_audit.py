#!/usr/bin/env python3
"""Targeted Gate 1/2/3 audit for bz_z1_* landmarks (does not overwrite shared QA report)."""
import os, sys, json, math
import numpy as np
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RC_DIR = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, RC_DIR)
sys.path.insert(0, HERE)

import qa_levitation_curb_collision_audit as qa
import register_and_audit_uf3 as rc  # noqa


def run(gate2_verbose=False):
    landmarks = json.load(open(qa.rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    entries = [b for b in landmarks.get("buildings", [])
               if b.get("id", "").startswith("bz_z1_") and "_tree_" not in b.get("id", "")]
    fsb = qa.FastFSBSampler(qa.REDZONE_TILES, cell_size=8.0)
    g1, g2, g3 = [], [], []
    for ent in sorted(entries, key=lambda e: e["id"]):
        bid = ent["id"]
        glb_path = os.path.join(qa.rc.LANDMARKS_DIR, os.path.basename(ent.get("glb") or f"landmarks/{bid}.glb"))
        is_streetscape = any(k in bid.lower() for k in ("streetscape", "plaza", "ground", "island", "rail", "overpass", "wheelset", "canopy"))
        g = qa.load_glb(glb_path)
        pl = qa.compute_placement(ent, g["box"], fsb)
        wpos = qa.model_to_world(g["all_pos"], pl)
        wnorm = qa.model_normals_to_world(g["tri_norm"], pl) if len(g["tri_norm"]) else np.zeros((0, 3))
        tris = g["all_tris"]
        tri_mat = g["tri_mat"]
        comp_labels, n_comps = qa.find_components(wpos, tris, weld_cell=0.15)
        order = np.argsort(comp_labels)
        sl = comp_labels[order]
        uniq, starts = np.unique(sl, return_index=True)
        comp_groups = {}
        for ci in range(len(uniq)):
            s0 = int(starts[ci]); s1 = int(starts[ci + 1]) if ci + 1 < len(uniq) else len(wpos)
            comp_groups[int(uniq[ci])] = order[s0:s1]
        v_mat = g["vert_mat"]
        comp_summaries = {}
        for cid in range(n_comps):
            vids = comp_groups.get(cid)
            if vids is None or len(vids) < 3:
                continue
            cp = wpos[vids]
            lo = cp.min(axis=0); hi = cp.max(axis=0)
            span_x = float(hi[0] - lo[0]); span_z = float(hi[2] - lo[2])
            span_xz = max(span_x, span_z); comp_h = float(hi[1] - lo[1])
            bottom_y = float(lo[1]); top_y = float(hi[1]); nv = len(vids)
            y_thresh = bottom_y + max(0.05, min(0.5, comp_h * 0.1))
            bot_mask = cp[:, 1] <= y_thresh
            bot_pts = cp[bot_mask] if np.any(bot_mask) else cp
            step = max(1, len(bot_pts) // 12)
            sub = bot_pts[::step]
            sx = np.concatenate([sub[:, 0], [lo[0], hi[0], lo[0], hi[0], (lo[0] + hi[0]) * 0.5]])
            sz = np.concatenate([sub[:, 2], [lo[2], lo[2], hi[2], hi[2], (lo[2] + hi[2]) * 0.5]])
            fsb_max_vals, fsb_road_vals = [], []
            for xq, zq in zip(sx, sz):
                xq, zq = float(xq), float(zq)
                if not (-460.0 <= xq <= 1260.0 and -820.0 <= zq <= 345.0):
                    continue
                fsb_max_vals.append(fsb.surface_y(xq, zq, mode="max_ground"))
                fsb_road_vals.append(fsb.surface_y(xq, zq, mode="road"))
            if not fsb_max_vals:
                continue
            fsb_min = min(fsb_max_vals); fsb_med = float(np.median(fsb_max_vals)); road_med = float(np.median(fsb_road_vals))
            if span_xz <= 8.0:
                gap = bottom_y - fsb_min
            else:
                sub2 = bot_pts[::max(1, len(bot_pts) // 40)]
                gaps = [float(p[1]) - fsb.surface_y(float(p[0]), float(p[2]), mode="max_ground")
                        for p in sub2 if -460.0 <= p[0] <= 1260.0 and -820.0 <= p[2] <= 345.0]
                gap = float(np.percentile(gaps, 10)) if gaps else (bottom_y - fsb_min)
            mats_c = sorted(set(str(v_mat[int(vi)]) for vi in vids[::max(1, len(vids) // 12)]))
            mat_str = " ".join(mats_c).lower()
            bot_w = max(span_x, span_z)
            if nv >= 10:
                bot_band = cp[cp[:, 1] <= bottom_y + min(1.5, max(0.2, comp_h * 0.35))]
                if len(bot_band):
                    bot_w = float(max(bot_band[:, 0].max() - bot_band[:, 0].min(), bot_band[:, 2].max() - bot_band[:, 2].min()))
            comp_summaries[cid] = dict(lo=lo, hi=hi, nv=nv, span_xz=span_xz, span_x=span_x, span_z=span_z,
                                       comp_h=comp_h, bottom_y=bottom_y, top_y=top_y, fsb_min=fsb_min,
                                       fsb_med=fsb_med, road_med=road_med, gap=gap, mats_c=mats_c,
                                       mat_str=mat_str, bot_w=bot_w)
        grounded_structures, grounded_poles = [], []
        for cs in comp_summaries.values():
            if cs["gap"] <= 0.30 and cs["nv"] >= 20 and cs["span_xz"] >= 1.5:
                grounded_structures.append(cs)
            if cs["gap"] <= 0.25 and cs["comp_h"] >= 2.0 and cs["bot_w"] <= 0.75:
                grounded_poles.append(cs)
        for cid, cs in comp_summaries.items():
            lo, hi = cs["lo"], cs["hi"]; nv = cs["nv"]; span_xz = cs["span_xz"]; comp_h = cs["comp_h"]
            bottom_y = cs["bottom_y"]; top_y = cs["top_y"]; fsb_min = cs["fsb_min"]; fsb_med = cs["fsb_med"]
            road_med = cs["road_med"]; gap = cs["gap"]; mats_c = cs["mats_c"]; mat_str = cs["mat_str"]
            if gap <= 0.05:
                continue
            is_wire = any(k in mat_str for k in ("catenary", "wire", "cable", "hoist")) or (comp_h < 0.35 and span_xz > 4.0 and nv < 400)
            is_bridge = (bottom_y - max(fsb_med, road_med) >= 4.8 or gap >= 4.8) and ((span_xz >= 6.0 and comp_h < 3.0) or "bridge" in mat_str or "overpass" in bid.lower()) and (fsb_med > 0)
            pole_supported = False
            if comp_h < 3.0 and span_xz < 3.0 and gap > 0.20:
                for ps in grounded_poles:
                    plo, phi = ps["lo"], ps["hi"]
                    ox = min(hi[0] + 0.85, phi[0]) - max(lo[0] - 0.85, plo[0])
                    oz = min(hi[2] + 0.85, phi[2]) - max(lo[2] - 0.85, plo[2])
                    if ox > 0 and oz > 0 and (phi[1] >= bottom_y - 1.0 and plo[1] <= bottom_y + 0.5):
                        pole_supported = True; break
            building_attached = False
            if not is_streetscape and not pole_supported and gap > 0.20:
                cx_c = 0.5 * (lo[0] + hi[0]); cz_c = 0.5 * (lo[2] + hi[2])
                for st in grounded_structures:
                    slo, shi = st["lo"], st["hi"]
                    ox = min(hi[0] + 0.85, shi[0]) - max(lo[0] - 0.85, slo[0])
                    oz = min(hi[2] + 0.85, shi[2]) - max(lo[2] - 0.85, slo[2])
                    if ox <= 0 or oz <= 0:
                        continue
                    if slo[1] <= top_y + 0.85 and shi[1] >= bottom_y - 0.85:
                        building_attached = True; break
                    if slo[0] <= cx_c <= shi[0] and slo[2] <= cz_c <= shi[2]:
                        building_attached = True; break
            if is_wire or is_bridge or pole_supported or building_attached:
                continue
            g1.append(dict(glb=bid, comp_id=int(cid), center_xz=[round(float(0.5 * (lo[0] + hi[0])), 2), round(float(0.5 * (lo[2] + hi[2])), 2)],
                           bottom_y=round(bottom_y, 3), top_y=round(top_y, 3), comp_h=round(comp_h, 3), span_xz=round(span_xz, 2),
                           fsb_min=round(fsb_min, 3), gap_m=round(gap, 3), materials=mats_c[:4], n_verts=int(nv)))
        # Gate 2
        curbs_mask = np.zeros(len(tris), dtype=bool)
        for ti in range(len(tris)):
            if wnorm[ti, 1] > 0.78 and qa.is_curb_ribbon_mat(str(tri_mat[ti]).lower()):
                tv = wpos[tris[ti]]
                if float(tv[:, 1].max() - tv[:, 1].min()) <= 0.45:
                    curbs_mask[ti] = True
        if np.any(curbs_mask):
            c_tris = tris[curbs_mask]; c_mat = tri_mat[curbs_mask]
            c_comp = comp_labels[c_tris[:, 0]]
            cm_groups = defaultdict(list)
            for k in range(len(c_tris)):
                cm_groups[(int(c_comp[k]), str(c_mat[k]))].append(k)
            for (ccid, cname), kidx in cm_groups.items():
                if len(kidx) < 4:
                    continue
                kids = np.array(kidx, dtype=np.int32)
                tr = c_tris[kids]
                cents = (wpos[tr[:, 0]] + wpos[tr[:, 1]] + wpos[tr[:, 2]]) / 3.0
                if len(cents) < 4:
                    continue
                xz = cents[:, [0, 2]]; mean_xz = xz.mean(axis=0); xzc = xz - mean_xz
                cov = xzc.T @ xzc
                eigvals, eigvecs = np.linalg.eigh(cov)
                axis = eigvecs[:, -1]; perp = np.array([-axis[1], axis[0]], dtype=np.float64)
                u = xzc @ axis; v = xzc @ perp; y = cents[:, 1]
                span = float(u.max() - u.min())
                if span < 3.0:
                    continue
                v_min, v_max = float(v.min()), float(v.max())
                v_bands = [(v_min, v_max)]
                if v_max - v_min > 3.0:
                    nband = max(1, int(math.ceil((v_max - v_min) / 2.5)))
                    v_bands = [(v_min + (v_max - v_min) * bi / nband, v_min + (v_max - v_min) * (bi + 1) / nband) for bi in range(nband)]
                worst_step = 0.0; worst_step_xy = None; worst_curv = 0.0; worst_curv_xy = None
                for vb0, vb1 in v_bands:
                    bm = (v >= vb0) & (v <= vb1)
                    if np.sum(bm) < 4:
                        continue
                    ub = u[bm]; yb = y[bm]; xb = xz[bm, 0]; zb = xz[bm, 1]
                    u0b, u1b = float(ub.min()), float(ub.max())
                    if u1b - u0b < 2.0:
                        continue
                    nbin = max(2, int(math.ceil((u1b - u0b) / 1.0)))
                    bin_u, bin_y, bin_x, bin_z = [], [], [], []
                    for bi in range(nbin):
                        lo_u = u0b + (u1b - u0b) * bi / nbin; hi_u = u0b + (u1b - u0b) * (bi + 1) / nbin
                        mm = (ub >= lo_u) & (ub <= hi_u)
                        if not np.any(mm):
                            continue
                        bin_u.append(float(ub[mm].mean())); bin_y.append(float(yb[mm].mean()))
                        bin_x.append(float(xb[mm].mean())); bin_z.append(float(zb[mm].mean()))
                    if len(bin_u) < 3:
                        continue
                    bu = np.array(bin_u); by = np.array(bin_y); bx = np.array(bin_x); bz = np.array(bin_z)
                    for k in range(len(bu) - 1):
                        ds = bu[k + 1] - bu[k]
                        if ds > 2.05 or ds < 1e-4:
                            continue
                        dy = abs(by[k + 1] - by[k])
                        if dy > worst_step:
                            worst_step = dy
                            worst_step_xy = [round(0.5 * (bx[k] + bx[k + 1]), 2), round(0.5 * (bz[k] + bz[k + 1]), 2)]
                    for k in range(1, len(bu) - 1):
                        ds0 = bu[k] - bu[k - 1]; ds1 = bu[k + 1] - bu[k]
                        if ds0 < 0.2 or ds1 < 0.2 or ds0 > 2.2 or ds1 > 2.2:
                            continue
                        d2y = 2.0 * abs(((by[k + 1] - by[k]) / ds1) - ((by[k] - by[k - 1]) / ds0)) / (ds0 + ds1)
                        if d2y > worst_curv:
                            worst_curv = d2y; worst_curv_xy = [round(bx[k], 2), round(bz[k], 2)]
                if worst_step > 0.04 or worst_curv > 0.08:
                    g2.append(dict(glb=bid, material=cname, comp_id=int(ccid), max_step_m=round(worst_step, 4),
                                   step_at_xz=worst_step_xy, max_curv_1pm=round(worst_curv, 4), curv_at_xz=worst_curv_xy))
        # Gate 3
        drv_mask = np.zeros(len(tris), dtype=bool)
        for ti in range(len(tris)):
            if wnorm[ti, 1] > 0.70 and qa.is_drivable_mat(str(tri_mat[ti]).lower()):
                tv = wpos[tris[ti]]
                if float(tv[:, 1].max() - tv[:, 1].min()) <= 1.2:
                    drv_mask[ti] = True
        if np.any(drv_mask):
            d_tris = tris[drv_mask]; d_mat = tri_mat[drv_mask]
            mat_groups = defaultdict(set)
            for k in range(len(d_tris)):
                mat_groups[str(d_mat[k])].update((int(d_tris[k, 0]), int(d_tris[k, 1]), int(d_tris[k, 2])))
            for mname, vset in mat_groups.items():
                vids = np.array(sorted(vset), dtype=np.int32)
                if len(vids) == 0:
                    continue
                vp = wpos[vids]
                near_rz = (vp[:, 0] >= -460.0) & (vp[:, 0] <= 1260.0) & (vp[:, 2] >= -820.0) & (vp[:, 2] <= 345.0)
                vp = vp[near_rz]
                if len(vp) == 0:
                    continue
                step = max(1, len(vp) // 400)
                sample = vp[::step]
                hover_vals = []; worst_hover = -1e9; worst_pos = None; worst_fsb = None
                for p in sample:
                    wx, wy, wz = float(p[0]), float(p[1]), float(p[2])
                    if not fsb.has_asphalt(wx, wz):
                        continue
                    fsb_y = fsb.surface_y(wx, wz, mode="road")
                    dy = wy - fsb_y
                    hover_vals.append(dy)
                    if dy > worst_hover:
                        worst_hover = dy; worst_pos = [round(wx, 2), round(wy, 2), round(wz, 2)]; worst_fsb = round(fsb_y, 3)
                if hover_vals:
                    arr = np.array(hover_vals)
                    n_hover = int(np.sum(arr > 0.04)); med_h = float(np.median(arr))
                    if n_hover > 0 and (med_h > 0.04 or worst_hover > 0.12):
                        g3.append(dict(glb=bid, material=mname, samples_on_asphalt=len(arr), samples_hover_gt_004=n_hover,
                                       median_hover_m=round(med_h, 3), max_hover_m=round(float(worst_hover), 3),
                                       worst_world_pos=worst_pos, fsb_road_y_at_worst=worst_fsb))
    print(f"=== Z1 TARGETED AUDIT: Gate1={len(g1)} Gate2={len(g2)} Gate3={len(g3)} ===")
    by = defaultdict(lambda: [0, 0, 0])
    for x in g1: by[x["glb"]][0] += 1
    for x in g2: by[x["glb"]][1] += 1
    for x in g3: by[x["glb"]][2] += 1
    for k in sorted(by):
        print(f"  {k:34s} G1={by[k][0]:3d} G2={by[k][1]:2d} G3={by[k][2]:2d}")
    if g1:
        print("\n--- Gate1 top 25 by gap ---")
        for x in sorted(g1, key=lambda r: -r["gap_m"])[:25]:
            print(f"  +{x['gap_m']:.3f} {x['glb']:30s} c{x['comp_id']:<5d} h={x['comp_h']:.2f} span={x['span_xz']:.2f} xz={x['center_xz']} bot={x['bottom_y']} fsb={x['fsb_min']} {x['materials']}")
    if g2:
        print("\n--- Gate2 ---")
        for x in g2:
            print(f"  step={x['max_step_m']:.4f} curv={x['max_curv_1pm']:.4f} {x['glb']:30s} c{x['comp_id']} {x['material']} at={x['step_at_xz']} curv_at={x['curv_at_xz']}")
    if g3:
        print("\n--- Gate3 ---")
        for x in g3:
            print(f"  {x}")
    if "--json" in sys.argv:
        json.dump(dict(gate1=g1, gate2=g2, gate3=g3), open(os.path.join(HERE, "z1_gate_audit_last.json"), "w"), indent=1)
    return g1, g2, g3


if __name__ == "__main__":
    run()
