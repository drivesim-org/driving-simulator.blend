#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pure-Python precheck of build_traffic_signals.py geometry against plan, no Blender required."""
import json, math, os, sys, time
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSSWALK_DIR = os.path.join(MICROZONES_DIR, "mz_crosswalks")
for _p in (CROSSWALK_DIR, REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx
import build_traffic_signals as bt

t0 = time.time()
with open(bt.PLAN_JSON, "r", encoding="utf-8") as f:
    plan = json.load(f)
idx = fx.ExactFSBIndex()
mask = rc.RedZoneMask()
ay = float(idx.hgt_at(bt.ANCHOR_X, bt.ANCHOR_Z))
print(f"[precheck] FSB idx ready ({time.time()-t0:.1f}s) anchor=({bt.ANCHOR_X},{bt.ANCHOR_Z}) ay={ay:.4f}", flush=True)

mb = bt.MeshAcc(bt.ANCHOR_X, ay, bt.ANCHOR_Z)
z350_uv = (0.004, 0.004, 0.496, 0.996)
placed_juncs = []
emit_item = []  # parallel to faces -> owner label


def add_item(label):
    emit_item.append(label)


# Wrap emit functions to record owner label per face? They add faces via mb.add_*; track face counts before/after.
def run_emit(label, fn, *args, **kwargs):
    n0 = len(mb.faces)
    res = fn(*args, **kwargs)
    n1 = len(mb.faces)
    emit_item.extend([label] * (n1 - n0))
    return res


for jk, jit in enumerate(plan["junctions"]):
    jid = jit["id"]
    m = jit["mast"]
    mx, mz = float(m["x"]), float(m["z"])
    boom_yaw = float(m["boom_yaw_deg"])
    boom_len = float(m["boom_len"])
    head_offsets = [float(v) for v in m["head_offsets"]]
    add_stvo = str(m.get("add_stvo") or "none")

    ky, gy, _ = idx.kerb_verge_y(mx, mz)
    gvals = [idx.max_ground_y(mx, mz), ky, idx.hgt_at(mx, mz)]
    for ox, oz in ((0.22, 0), (-0.22, 0), (0, 0.22), (0, -0.22)):
        gvals.append(idx.max_ground_y(mx + ox, mz + oz))
    gmin = min(gvals)
    y_ref = bt.visible_ground_y(idx, mx, mz)
    y_bot = min(gmin, ky) - bt.FOOTING_BURY

    brad = math.radians(boom_yaw)
    ux, uz = math.cos(brad), math.sin(brad)
    bx_boom = (ux, 0.0, uz)
    by_rh = (-uz, 0.0, ux)
    bz_up = (0.0, 1.0, 0.0)

    if m.get('face_dir'):
        fx_d, fz_d = float(m['face_dir'][0]), float(m['face_dir'][1])
    else:
        fx_d, fz_d = bt.choose_face_dir(idx, mx, mz, boom_yaw, boom_len, head_offsets)
    main_state = "red" if (jk % 2 == 0) else "green"
    if jid in ("kirchbaunaer_markt",):
        main_state = "green"

    run_emit(f"mast_footing:{jid}", bt.emit_cylinder, mb, mx, mz, y_bot, y_ref + 0.035, 0.21, 0.20, "TS_ConcreteFootingDE", segs=10, uv_scale=1.0, cap_bot=True, cap_top=True)
    run_emit(f"mast_flange:{jid}", bt.emit_cylinder, mb, mx, mz, y_ref + 0.035, y_ref + 0.060, 0.155, 0.150, "TS_GalvSteelDE", segs=10, uv_scale=0.8, cap_top=True)
    for k_b in range(4):
        ba = math.pi * 0.25 + k_b * math.pi * 0.5
        bx_b = mx + 0.115 * math.cos(ba)
        bz_b = mz + 0.115 * math.sin(ba)
        run_emit(f"mast_bolt:{jid}", bt.emit_cylinder, mb, bx_b, bz_b, y_ref + 0.06, y_ref + 0.095, 0.016, 0.016, "TS_GalvSteelDE", segs=6, uv_scale=0.5, cap_top=True)

    pts = []
    rads = []
    pts.append((mx, y_ref + 0.06, mz)); rads.append(bt.MAST_BASE_R)
    pts.append((mx, y_ref + 3.20, mz)); rads.append(0.095)
    pts.append((mx, y_ref + bt.MAST_SHAFT_TOP, mz)); rads.append(bt.MAST_TOP_R)
    n_el = 7
    for ie in range(1, n_el + 1):
        th = (math.pi * 0.5) * (ie / float(n_el))
        off = bt.ELBOW_R * (1.0 - math.cos(th))
        yv = bt.MAST_SHAFT_TOP + bt.ELBOW_R * math.sin(th)
        rv = bt.MAST_TOP_R - 0.010 * (ie / float(n_el))
        pts.append((mx + ux * off, y_ref + yv, mz + uz * off))
        rads.append(rv)
    pts.append((mx + ux * 2.4, y_ref + bt.BOOM_Y, mz + uz * 2.4)); rads.append(bt.BOOM_R)
    pts.append((mx + ux * (boom_len + 0.08), y_ref + bt.BOOM_Y, mz + uz * (boom_len + 0.08))); rads.append(0.048)
    run_emit(f"mast_tube:{jid}", bt.emit_tube, mb, pts, rads, "TS_GalvSteelDE", segs=10, uv_scale=1.6, cap_start=False, cap_end=True)

    bs_off = bt.ELBOW_R + 0.10
    run_emit(f"mast_boom_sleeve:{jid}", bt.emit_cylinder, mb, mx + ux * bs_off, mz + uz * bs_off, y_ref + bt.BOOM_Y - 0.066, y_ref + bt.BOOM_Y + 0.066, bt.BOOM_R + 0.006, bt.BOOM_R + 0.006, "TS_GalvSteelDE", segs=10, uv_scale=0.6)

    run_emit(f"mast_strut:{jid}", bt.emit_tube, mb, [(mx, y_ref + bt.TENSION_START_Y, mz), (mx + ux * bt.TENSION_BOOM_OFF, y_ref + bt.BOOM_Y - 0.02, mz + uz * bt.TENSION_BOOM_OFF)], [0.026, 0.024], "TS_GalvSteelDE", segs=8, uv_scale=1.0, cap_start=True, cap_end=True)
    run_emit(f"mast_strut_collar1:{jid}", bt.emit_cylinder, mb, mx, mz, y_ref + bt.TENSION_START_Y - 0.06, y_ref + bt.TENSION_START_Y + 0.06, 0.088, 0.088, "TS_GalvSteelDE", segs=10, uv_scale=0.5)
    run_emit(f"mast_strut_collar2:{jid}", bt.emit_cylinder, mb, mx + ux * bt.TENSION_BOOM_OFF, mz + uz * bt.TENSION_BOOM_OFF, y_ref + bt.BOOM_Y - 0.068, y_ref + bt.BOOM_Y + 0.068, bt.BOOM_R + 0.004, bt.BOOM_R + 0.004, "TS_GalvSteelDE", segs=10, uv_scale=0.5)

    for hi, hoff in enumerate(head_offsets):
        hx = mx + ux * hoff
        hz = mz + uz * hoff
        hy = y_ref + bt.OVERHEAD_HEAD_DY
        bracket_top = y_ref + bt.BOOM_Y + 0.07
        bracket_bot = hy + bt.HEAD_H * 0.5 - 0.02
        bh_c = 0.5 * (bracket_top + bracket_bot)
        bh_h = 0.5 * (bracket_top - bracket_bot)
        run_emit(f"boom_head_bracket:{jid}:{hi}", bt.emit_box, mb, (hx, bh_c, hz), bx_boom, by_rh, bz_up, 0.055, 0.062, bh_h, "TS_SignalBlackDE", uv_scale=0.5)
        run_emit(f"boom_head_collar:{jid}:{hi}", bt.emit_cylinder, mb, hx, hz, y_ref + bt.BOOM_Y - 0.070, y_ref + bt.BOOM_Y + 0.070, bt.BOOM_R + 0.005, bt.BOOM_R + 0.005, "TS_GalvSteelDE", segs=8, uv_scale=0.5)
        run_emit(f"boom_head:{jid}:{hi}", bt.emit_signal_head, mb, hx - fx_d * 0.02, hy, hz - fz_d * 0.02, (fx_d, fz_d), main_state)

    low_cx = mx + fx_d * 0.27
    low_cz = mz + fz_d * 0.27
    low_cy = y_ref + bt.LOW_HEAD_DY
    arm_cx = mx + fx_d * 0.14
    arm_cz = mz + fz_d * 0.14
    arm_bx = (-fz_d, 0.0, fx_d)
    arm_by = (fx_d, 0.0, fz_d)
    run_emit(f"low_head_arm_t:{jid}", bt.emit_box, mb, (arm_cx, low_cy + 0.25, arm_cz), arm_bx, arm_by, bz_up, 0.055, 0.135, 0.055, "TS_GalvSteelDE", uv_scale=0.5)
    run_emit(f"low_head_arm_b:{jid}", bt.emit_box, mb, (arm_cx, low_cy - 0.25, arm_cz), arm_bx, arm_by, bz_up, 0.055, 0.135, 0.055, "TS_GalvSteelDE", uv_scale=0.5)
    run_emit(f"low_head:{jid}", bt.emit_signal_head, mb, low_cx, low_cy, low_cz, (fx_d, fz_d), main_state)

    if add_stvo == "z350":
        run_emit(f"mast_sign:{jid}", bt.emit_stvo_plate, mb, mx, y_ref + 4.35, mz, (fx_d, fz_d), 0.60, 0.60, z350_uv, mat_front="TS_SignsAtlasDE", back_standoff=0.122)
        run_emit(f"mast_sign_bracket:{jid}", bt.emit_box, mb, (mx + fx_d * 0.10, y_ref + 4.35, mz + fz_d * 0.10), (fz_d, 0.0, -fx_d), (fx_d, 0.0, fz_d), bz_up, 0.065, 0.032, 0.065, "TS_GalvSteelDE", uv_scale=0.4)
    elif add_stvo == "z205":
        sp_x = mx + fx_d * 0.135
        sp_z = mz + fz_d * 0.135
        sp_y = y_ref + 4.35
        rb_x = (fz_d, 0.0, -fx_d)
        rb_y = (fx_d, 0.0, fz_d)
        run_emit(f"mast_sign205:{jid}", bt.emit_box, mb, (sp_x, sp_y, sp_z), rb_x, rb_y, bz_up, 0.30, 0.014, 0.30, "TS_SignWhiteDE", uv_scale=0.5)
        d_s = 0.245
        up_o = bz_up
        right_o = rb_x
        f_off = (sp_x + fx_d * 0.018, sp_y, sp_z + fz_d * 0.018)
        def dp(sr, su):
            return (f_off[0] + right_o[0] * sr + up_o[0] * su, f_off[1] + sr * 0.0 + su, f_off[2] + right_o[2] * sr)
        v_t, v_r, v_b, v_l = dp(0, d_s), dp(d_s, 0), dp(0, -d_s), dp(-d_s, 0)
        v_wt, v_wr, v_wb, v_wl = dp(0, 0.205), dp(0.205, 0), dp(0, -0.205), dp(-0.205, 0)
        n0 = len(mb.faces)
        mb.add_tri_dir(v_t, v_r, v_wr, rb_y, "TS_SignalYellowDE", [(0.5, 1.0), (1.0, 0.5), (0.75, 0.5)])
        mb.add_tri_dir(v_t, v_wr, v_wt, rb_y, "TS_SignalYellowDE", [(0.5, 1.0), (0.75, 0.5), (0.5, 0.75)])
        mb.add_tri_dir(v_r, v_b, v_wb, rb_y, "TS_SignalYellowDE", [(1.0, 0.5), (0.5, 0.0), (0.5, 0.25)])
        mb.add_tri_dir(v_r, v_wb, v_wr, rb_y, "TS_SignalYellowDE", [(1.0, 0.5), (0.5, 0.25), (0.75, 0.5)])
        mb.add_tri_dir(v_b, v_l, v_wl, rb_y, "TS_SignalYellowDE", [(0.5, 0.0), (0.0, 0.5), (0.25, 0.5)])
        mb.add_tri_dir(v_b, v_wl, v_wb, rb_y, "TS_SignalYellowDE", [(0.5, 0.0), (0.25, 0.5), (0.5, 0.25)])
        mb.add_tri_dir(v_l, v_t, v_wt, rb_y, "TS_SignalYellowDE", [(0.0, 0.5), (0.5, 1.0), (0.5, 0.75)])
        mb.add_tri_dir(v_l, v_wt, v_wl, rb_y, "TS_SignalYellowDE", [(0.0, 0.5), (0.5, 0.75), (0.25, 0.5)])
        f_off2 = (f_off[0] + fx_d * 0.004, f_off[1], f_off[2] + fz_d * 0.004)
        def dp2(sr, su):
            return (f_off2[0] + right_o[0] * sr, f_off2[1] + su, f_off2[2] + right_o[2] * sr)
        mb.add_quad_dir(dp2(0, 0.19), dp2(0.19, 0), dp2(0, -0.19), dp2(-0.19, 0), rb_y, "TS_SignWhiteDE", [(0.5, 1), (1, 0.5), (0.5, 0), (0, 0.5)])
        emit_item.extend([f"mast_sign205:{jid}"] * (len(mb.faces) - n0))
        run_emit(f"mast_sign205_bracket:{jid}", bt.emit_box, mb, (mx + fx_d * 0.115, y_ref + 4.35, mz + fz_d * 0.115), (fz_d, 0.0, -fx_d), (fx_d, 0.0, fz_d), bz_up, 0.065, 0.035, 0.065, "TS_GalvSteelDE", uv_scale=0.4)

    best_t = None
    for tx, tz in ((fz_d, -fx_d), (-fz_d, fx_d)):
        n_asph = 0
        for dd in (1.0, 2.0, 3.5, 5.0):
            if idx.has_asphalt(mx + tx * dd, mz + tz * dd):
                n_asph += 1
        if best_t is None or n_asph < best_t[0]:
            best_t = (n_asph, tx, tz)
    run_emit(f"mast_taster:{jid}", bt.emit_taster_box, mb, mx, mz, y_ref, (best_t[1], best_t[2]), pole_radius=bt.mast_shaft_radius(bt.TASTER_DY))

    for pi, p in enumerate(jit["peds"]):
        px, pz = float(p["x"]), float(p["z"])
        pyaw = float(p["yaw_deg"])
        prad = math.radians(pyaw)
        pfx, pfz = math.cos(prad), math.sin(prad)
        pky, pgy, _ = idx.kerb_verge_y(px, pz)
        pgvals = [idx.max_ground_y(px, pz), pky, idx.hgt_at(px, pz)]
        for ox, oz in ((0.16, 0), (-0.16, 0), (0, 0.16), (0, -0.16)):
            pgvals.append(idx.max_ground_y(px + ox, pz + oz))
        pgmin = min(pgvals)
        py_ref = bt.visible_ground_y(idx, px, pz)
        py_bot = min(pgmin, pky) - bt.FOOTING_BURY
        lbl = f"ped{pi}:{jid}"

        run_emit(lbl + ":footing", bt.emit_cylinder, mb, px, pz, py_bot, py_ref + 0.03, 0.145, 0.14, "TS_ConcreteFootingDE", segs=10, uv_scale=1.0, cap_bot=True, cap_top=True)
        run_emit(lbl + ":pole", bt.emit_cylinder, mb, px, pz, py_ref + 0.03, py_ref + bt.PED_POLE_H, bt.PED_POLE_R, 0.044, "TS_GalvSteelDE", segs=10, uv_scale=1.6, cap_top=True)
        run_emit(lbl + ":finial", bt.emit_cylinder, mb, px, pz, py_ref + bt.PED_POLE_H, py_ref + bt.PED_POLE_H + 0.045, 0.052, 0.018, "TS_GalvSteelDE", segs=8, uv_scale=0.5, cap_top=True)
        if main_state == "green":
            p_state = "red"
        else:
            p_state = "green" if (pi % 2 == 0) else "red"
        ph_cx = px + pfx * (bt.PED_POLE_R + 0.015 + bt.PED_BOX_D * 0.5)
        ph_cz = pz + pfz * (bt.PED_POLE_R + 0.015 + bt.PED_BOX_D * 0.5)
        ph_cy = py_ref + bt.PED_HEAD_DY
        run_emit(lbl + ":strap_t", bt.emit_box, mb, (px + pfx * 0.05, ph_cy + 0.22, pz + pfz * 0.05), (pfz, 0.0, -pfx), (pfx, 0.0, pfz), bz_up, 0.045, 0.05, 0.045, "TS_GalvSteelDE", uv_scale=0.4)
        run_emit(lbl + ":strap_b", bt.emit_box, mb, (px + pfx * 0.05, ph_cy - 0.22, pz + pfz * 0.05), (pfz, 0.0, -pfx), (pfx, 0.0, pfz), bz_up, 0.045, 0.05, 0.045, "TS_GalvSteelDE", uv_scale=0.4)
        run_emit(lbl + ":head", bt.emit_ped_head, mb, ph_cx, ph_cy, ph_cz, (pfx, pfz), p_state)
        run_emit(lbl + ":sign", bt.emit_stvo_plate, mb, px, py_ref + bt.PED_SIGN_DY, pz, (pfx, pfz), bt.PED_SIGN_SZ, bt.PED_SIGN_SZ, z350_uv, mat_front="TS_SignsAtlasDE", back_standoff=0.068)
        run_emit(lbl + ":sign_bracket", bt.emit_box, mb, (px + pfx * 0.035, py_ref + bt.PED_SIGN_DY, pz + pfz * 0.035), (pfz, 0.0, -pfx), (pfx, 0.0, pfz), bz_up, 0.045, 0.033, 0.045, "TS_GalvSteelDE", uv_scale=0.4)
        best_td = None
        for tx, tz in ((pfz, -pfx), (-pfz, pfx)):
            n_asph = 0
            for dd in (1.0, 2.2, 4.0):
                if idx.has_asphalt(px + tx * dd, pz + tz * dd):
                    n_asph += 1
            if best_td is None or n_asph < best_td[0]:
                best_td = (n_asph, tx, tz)
        run_emit(lbl + ":taster", bt.emit_taster_box, mb, px, pz, py_ref, (best_td[1], best_td[2]), pole_radius=bt.ped_pole_radius(bt.TASTER_DY))

print(f"[precheck] mesh verts={len(mb.verts)} faces={len(mb.faces)} items={len(emit_item)} ({time.time()-t0:.1f}s)", flush=True)

# Exact audit parallel to run_pre_audit
verts = np.array(mb.verts, dtype=np.float64)
wx = verts[:, 0] + bt.ANCHOR_X
wy = verts[:, 2] + ay
wz = -verts[:, 1] + bt.ANCHOR_Z

# map vertex index -> item label
vert_item = [""] * len(mb.verts)
for fi, f in enumerate(mb.faces):
    lbl = emit_item[fi] if fi < len(emit_item) else "?"
    for vi in f:
        vert_item[vi] = lbl

out_mask = [k for k in range(len(wx)) if not mask.contains(float(wx[k]), float(wz[k]), margin_px=0)]
in_tha = [k for k in range(len(wx)) if 720.0 <= wx[k] <= 880.0 and 130.0 <= wz[k] <= 240.0]
in_zob = [k for k in range(len(wx)) if 545.0 <= wx[k] <= 705.0 and -75.0 <= wz[k] <= 75.0]
print(f"[precheck] out_mask={len(out_mask)} tha57={len(in_tha)} zob={len(in_zob)}", flush=True)
if out_mask:
    from collections import Counter
    print("  out_mask items:", Counter(vert_item[k] for k in out_mask).most_common(10))
    for k in out_mask[:5]:
        print(f"   ({wx[k]:.2f},{wy[k]:.2f},{wz[k]:.2f}) {vert_item[k]}")
if in_tha:
    from collections import Counter
    print("  tha57 items:", Counter(vert_item[k] for k in in_tha).most_common(5))
if in_zob:
    from collections import Counter
    print("  zob items:", Counter(vert_item[k] for k in in_zob).most_common(5))

xz = np.round(np.column_stack([wx, wz]), 3)
uniq, inv = np.unique(xz, axis=0, return_inverse=True)
u_gmax = np.zeros(len(uniq), dtype=np.float64)
u_asph = np.zeros(len(uniq), dtype=bool)
u_pad50 = np.zeros(len(uniq), dtype=bool)
u_road_y = np.zeros(len(uniq), dtype=np.float64)
u_has_road = np.zeros(len(uniq), dtype=bool)
for i, (qx, qz) in enumerate(uniq):
    qx, qz = float(qx), float(qz)
    hits = idx.hits_at(qx, qz)
    if hits:
        u_gmax[i] = max(hy for _, hy, _ in hits)
        rys = [hy for m, hy, _ in hits if m == 0]
        if rys:
            u_asph[i] = True
            u_has_road[i] = True
            u_road_y[i] = max(rys)
    else:
        u_gmax[i] = idx.hgt_at(qx, qz)
    if idx.has_asphalt_pad(qx, qz, pad=0.50):
        u_pad50[i] = True

v_gmax = u_gmax[inv]
v_asph = u_asph[inv]
v_pad50 = u_pad50[inv]
v_has_road = u_has_road[inv]
v_road_y = u_road_y[inv]
low_mask = (wy - v_gmax) < 5.20
road_hits_low = np.where(v_asph & low_mask)[0]
pad50_low = np.where(v_pad50 & low_mask)[0]
print(f"[precheck] low_mask={int(low_mask.sum())} road_hits_low={len(road_hits_low)} pad50_low={len(pad50_low)}", flush=True)
if len(road_hits_low):
    from collections import Counter
    print("  road items:", Counter(vert_item[k] for k in road_hits_low).most_common(15))
    for k in road_hits_low[:10]:
        print(f"   ({wx[k]:.2f},{wy[k]:.2f},{wz[k]:.2f}) {vert_item[k]}")
if len(pad50_low):
    from collections import Counter
    print("  pad50 items:", Counter(vert_item[k] for k in pad50_low).most_common(25))
    # show unique closest groups
    seen = set()
    for k in pad50_low:
        key = vert_item[k].split(":")[0] + ":" + vert_item[k].split(":")[-1]
        if key in seen:
            continue
        seen.add(key)
        print(f"   ({wx[k]:.2f},{wy[k]:.2f},{wz[k]:.2f}) {vert_item[k]}")
        if len(seen) >= 28:
            break

hi_mask = ~low_mask
min_clear = 999.0
worst = None
for k in np.where(hi_mask & (v_asph | v_pad50))[0]:
    # check exact road y at this point or within pad
    if v_has_road[k]:
        ry = v_road_y[k]
    else:
        # find road y among 8 pad dirs
        ry = None
        for ox, oz in ((0.5,0),(-0.5,0),(0,0.5),(0,-0.5),(0.35,0.35),(-0.35,0.35),(0.35,-0.35),(-0.35,-0.35)):
            hits = idx.hits_at(float(wx[k])+ox, float(wz[k])+oz)
            rys = [hy for m, hy, _ in hits if m == 0]
            if rys:
                ry = max(rys) if ry is None else max(ry, max(rys))
        if ry is None:
            continue
    clr = float(wy[k] - ry)
    if clr < min_clear:
        min_clear = clr
        worst = (round(float(wx[k]), 2), round(float(wy[k]), 2), round(float(wz[k]), 2), round(float(ry), 2), vert_item[k])
print(f"[precheck] min_overhead_clear={min_clear:.3f}m worst={worst}", flush=True)
