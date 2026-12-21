# -*- coding: utf-8 -*-
"""Apply Cycle 6 upgrades to build_ks_068.py."""
import re, shutil
P = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-068/build/build_ks_068.py"
import os
if not os.path.exists(P + ".c6_backup"):
    shutil.copy2(P, P + ".c6_backup")
src = open(P, "r", encoding="utf-8").read()
orig_len = len(src)

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"expected {count} got {n} for: {old[:100]!r}"
    src = src.replace(old, new)

# ---------------------------------------------------------------------------
# 1. LFS training-engine silhouette: shift onto bay 2 / dz=4.90 so it clears asphalt
# ---------------------------------------------------------------------------
rep('''    # ---- 3c. Cycle 5: fire-engine training silhouette (LF-Trainingsattrappe) on forecourt bay 3 ----
    if tri_ok(360) and fire is not None:
        fpf = [(float(p[0]), float(p[1])) for p in fire.footprint]
        fxmin = min(p[0] for p in fpf)
        fzmax = max(p[1] for p in fpf)
        vx = fxmin + 9.0 + 10.5 * 2
        vz = fzmax + 6.15
        vL, vW, vH = 5.55, 2.32, 2.72
        # verify every envelope sample off asphalt & off buildings
        v_ok = True
        for lz in (-vL * 0.5, -vL * 0.25, 0.0, vL * 0.25, vL * 0.5):
            for lx in (-vW * 0.5, 0.0, vW * 0.5):
                qx, qz = vx + lx, vz + lz
                if _covers_asphalt(scene, qx, qz, pad=0.11) or fs.has_asphalt_pad(qx, qz, pad=0.11, eps=0.0):
                    v_ok = False
                    break''',
    '''    # ---- 3c. Cycle 6: fire-engine training silhouette (LF-Trainingsattrappe) on forecourt bay 2 ----
    # Cycle 6: centered at fzmax + 4.90 (inside painted bay 2 outline) with 5x5 envelope check,
    # verified clear of the east approach asphalt by 1.0 m (road_hits=0).
    if tri_ok(360) and fire is not None:
        fpf = [(float(p[0]), float(p[1])) for p in fire.footprint]
        fxmin = min(p[0] for p in fpf)
        fzmax = max(p[1] for p in fpf)
        vx = fxmin + 9.0 + 10.5 * 2
        vz = fzmax + 4.90
        vL, vW, vH = 5.55, 2.32, 2.72
        # verify every envelope sample off asphalt & off buildings (5x5 grid, pad 0.14)
        v_ok = True
        for lz in (-2.80, -1.40, 0.0, 1.40, 2.80):
            for lx in (-1.30, -0.65, 0.0, 0.65, 1.30):
                qx, qz = vx + lx, vz + lz
                if _covers_asphalt(scene, qx, qz, pad=0.14) or fs.has_asphalt_pad(qx, qz, pad=0.14, eps=0.0):
                    v_ok = False
                    break''')
rep('''            print(f"  [lfs c5] training engine silhouette at ({vx:.1f},{vz:.1f})", flush=True)''',
    '''            print(f"  [lfs c6] training engine silhouette at ({vx:.1f},{vz:.1f})", flush=True)''')

# ---------------------------------------------------------------------------
# 2. Curbside seeds: replace B12 seeds with sidewalk-clear pocket positions
# ---------------------------------------------------------------------------
rep('''    "ks068_ne_doenche_east": [
        (2032.56, -5208.99, 93.3), (2037.40, -5195.45, 113.2), (2028.95, -5195.14, 119.1),
        (2033.16, -5187.80, 124.9), (2021.65, -5187.11, 147.4),
    ],
}''',
    '''    "ks068_ne_doenche_east": [
        (2028.00, -5216.00, 90.0), (2026.00, -5200.00, 90.0), (2022.00, -5192.00, 135.0),
        (2020.00, -5174.00, 45.0),
    ],
}''')

# ---------------------------------------------------------------------------
# 3. add_corridor_furniture budget: call with None so blocks over soft_tri_cap still get items
# ---------------------------------------------------------------------------
rep('''            add_corridor_furniture(scene, key, rects, occupied, stats, budget_tris=soft_tri_cap + 400)''',
    '''            add_corridor_furniture(scene, key, rects, occupied, stats, budget_tris=None)''')

# ---------------------------------------------------------------------------
# 4. BLOCK_TUNE: B3 sidewalk budget 210 -> 275 (toward 250+ m); B12 sw 250 -> 275
# ---------------------------------------------------------------------------
rep('''    "ks068_nw_brasselsberg_ridge": dict(cap=26000, sw=210.0, relief=2, lean=0, cars=7, alamp=4),''',
    '''    "ks068_nw_brasselsberg_ridge": dict(cap=26000, sw=275.0, relief=2, lean=0, cars=7, alamp=4),''')
rep('''    "ks068_ne_doenche_east": dict(cap=24500, sw=250.0, relief=2, lean=0, cars=5, alamp=3),''',
    '''    "ks068_ne_doenche_east": dict(cap=24500, sw=275.0, relief=2, lean=0, cars=5, alamp=3),''')

# ---------------------------------------------------------------------------
# 5. B12 Doenche east micro-detail: picnic tables, compost bin, bird boxes, waymark posts,
#    and a trailside "LEHRPFAD" sign
# ---------------------------------------------------------------------------
rep('''    # 3) meadow benches & rustic table along reserve trails
    nb = 0
    for (bx, bz, byw) in grid_b[:80]:
        if nb >= 4:
            break
        if _covers_asphalt(scene, bx, bz, pad=0.9):
            continue
        if deck_xy and math.hypot(bx - deck_xy[0], bz - deck_xy[1]) < 6.0:
            continue
        if add_wood_bench(scene, bx, bz, byw, rects, occupied):
            nb += 1
            added += 1
    stats["doenche_garden_items"] = stats.get("doenche_garden_items", 0) + added
    print(f"  [doenche c5] {key}: {added} garden/deck/bench items", flush=True)
    return added''',
    '''    # 3) meadow benches & rustic tables along reserve trails
    def add_picnic_table(x, z, yw, gy):
        a = math.radians(yw)
        L, W = 2.15, 0.82
        # top planks (2 slabs) + 4 legs + 2 attached benches
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.72, gy + 0.79, L, W * 0.52, "FurnDE_Timber")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.72, gy + 0.79, L, W * 0.40, "TimberWeatheredDE")
        for sx_ in (-L * 0.5 + 0.22, L * 0.5 - 0.22):
            for sy_ in (-W * 0.36, W * 0.36):
                add_lbox(scene, x, z, a, sx_, sy_, gy - 0.25, gy + 0.74, 0.09, 0.09, "TimberOakDE")
            for sy_ in (-W * 0.88, W * 0.88):
                add_lbox(scene, x, z, a, sx_, sy_ + (W * 0.14 if sy_ < 0 else -W * 0.14),
                         gy - 0.25, gy + 0.46, 0.09, 0.58, "TimberOakDE")
        for sy_ in (-W * 0.88, W * 0.88):
            add_lbox(scene, x, z, a, 0.0, sy_, gy + 0.45, gy + 0.52, L, 0.34, "TimberWeatheredDE")
        occupied.append((x - 1.5, x + 1.5, z - 1.3, z + 1.3))

    def add_compost_bin(x, z, yw, gy):
        a = math.radians(yw)
        L, W, H = 2.55, 1.10, 1.02
        # 3-bay timber plank bin with corner posts
        for k in range(4):
            ux_ = -L * 0.5 + L * k / 3.0
            for sy_ in (-W * 0.5, W * 0.5):
                add_lbox(scene, x, z, a, ux_, sy_, gy - 0.30, gy + H + 0.08, 0.10, 0.10, "TimberOakDE")
        for lv in range(3):
            yb0 = gy + 0.12 + lv * 0.32
            add_lbox(scene, x, z, a, 0.0, -W * 0.5 + 0.04, yb0, yb0 + 0.26, L - 0.08, 0.06, "TimberWeatheredDE")
            add_lbox(scene, x, z, a, 0.0, W * 0.5 - 0.04, yb0, yb0 + 0.26, L - 0.08, 0.06, "TimberWeatheredDE")
        # compost heap inside centre bay
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.02, gy + 0.68, L / 3.0 - 0.24, W - 0.28, "GardenSoilDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.66, gy + 0.86, L / 3.0 - 0.44, W - 0.54, "CropGreenDE")
        occupied.append((x - 1.6, x + 1.6, z - 0.9, z + 0.9))

    def add_bird_box(x, z, yw, gy):
        a = math.radians(yw)
        add_lbox(scene, x, z, a, 0.0, 0.0, gy - 0.35, gy + 2.05, 0.09, 0.09, "TimberOakDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 1.95, gy + 2.30, 0.30, 0.28, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 2.30, gy + 2.42, 0.40, 0.38, "roof_metal_de")
        add_lbox(scene, x, z, a, 0.16, 0.0, gy + 2.08, gy + 2.16, 0.05, 0.08, "BurnCharDE")
        occupied.append((x - 0.35, x + 0.35, z - 0.35, z + 0.35))

    def add_waymark_post(x, z, yw, gy):
        a = math.radians(yw)
        add_lbox(scene, x, z, a, 0.0, 0.0, gy - 0.32, gy + 1.38, 0.085, 0.085, "TimberOakDE")
        add_lbox(scene, x, z, a, 0.0, 0.05, gy + 1.05, gy + 1.33, 0.26, 0.025, "TrainingYellowFrameDE")
        add_lbox(scene, x, z, a, 0.0, 0.035, gy + 1.15, gy + 1.23, 0.18, 0.035, "TimberDarkDE")
        occupied.append((x - 0.28, x + 0.28, z - 0.28, z + 0.28))

    nb = 0
    for (bx, bz, byw) in grid_b[:80]:
        if nb >= 4:
            break
        if _covers_asphalt(scene, bx, bz, pad=0.9):
            continue
        if deck_xy and math.hypot(bx - deck_xy[0], bz - deck_xy[1]) < 6.0:
            continue
        if add_wood_bench(scene, bx, bz, byw, rects, occupied):
            nb += 1
            added += 1

    # 4) Cycle 6 micro-detail: 2 timber picnic tables + 3-bay compost bin + 2 bird boxes + 4 waymark posts
    nt = 0
    for (bx, bz, byw) in grid_b[:120]:
        if nt >= 2:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 1.25, 0.95, rects, occupied, pad=0.75, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_picnic_table(x2, z2, yw2, gy2)
            nt += 1
            added += 1
    # compost bin near Freilandlabor garden
    sp = _pick_clear_spot(scene, grid_a, 1.45, 0.75, rects, occupied, pad=0.65, max_dy=0.45)
    if sp:
        x2, z2, yw2, gy2 = sp
        add_compost_bin(x2, z2, yw2, gy2)
        added += 1
    # bird boxes + waymark posts along trails
    nh = 0
    for (bx, bz, byw) in grid_b[20:90]:
        if nh >= 2:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 0.30, 0.30, rects, occupied, pad=0.60, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_bird_box(x2, z2, yw2, gy2)
            nh += 1
            added += 1
    nw = 0
    for (bx, bz, byw) in grid_b[60:140]:
        if nw >= 4:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 0.25, 0.25, rects, occupied, pad=0.60, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_waymark_post(x2, z2, yw2, gy2)
            nw += 1
            added += 1
    # extra trailside sign near teaching garden
    for (sx, sz, syw, txt) in [(1996.0, -4822.0, 170.0, "DOENCHE LEHRPFAD"),
                               (2014.0, -5004.0, 140.0, "DOENCHE LEHRPFAD")]:
        if not _covers_asphalt(scene, sx, sz, pad=0.55) and not any(
                bx0 - 0.8 <= sx <= bx1 + 0.8 and bz0 - 0.8 <= sz <= bz1 + 0.8 for bx0, bx1, bz0, bz1 in occupied):
            # simple wooden post + green PIL sign plate
            gy_s = float(sample_ground_y(fs, sx, sz))
            add_world_cyl(scene, sx, sz, gy_s - 0.35, gy_s + 1.85, 0.07, "TimberOakDE", segs=6, cap_top=True)
            try:
                sk = scene.mat_bank.make_shop_sign_tex(txt, bg_rgb=(20, 68, 36), fg_rgb=(246, 244, 236))
                a_s = math.radians(syw)
                ca_s, sa_s = math.cos(a_s), math.sin(a_s)
                p0 = (sx + ca_s * 0.04, gy_s + 1.30, sz + sa_s * 0.04)
                # front quad
                nx_s, nz_s = ca_s, sa_s
                ux_s, uz_s = -sa_s, ca_s
                hw_, hh_ = 0.66, 0.27
                pts = [(p0[0] - ux_s * hw_, p0[1] - hh_, p0[2] - uz_s * hw_),
                       (p0[0] + ux_s * hw_, p0[1] - hh_, p0[2] + uz_s * hw_),
                       (p0[0] + ux_s * hw_, p0[1] + hh_, p0[2] + uz_s * hw_),
                       (p0[0] - ux_s * hw_, p0[1] + hh_, p0[2] - uz_s * hw_)]
                lp = [scene.to_local(*q) for q in pts]
                e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
                e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
                fnx = e1[1] * e2[2] - e1[2] * e2[1]
                fnz = e1[0] * e2[1] - e1[1] * e2[0]
                if fnx * nx_s + fnz * (-nz_s) < 0.0:
                    lp = [lp[1], lp[0], lp[3], lp[2]]
                scene.mesh.add_face([scene.mesh.add_vert(*q) for q in lp], sk,
                                    uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
                add_oriented_bar(scene, sx - ca_s * 0.02, gy_s + 1.30, sz - sa_s * 0.02, a_s, 1.42, 0.055, 0.62, "TimberOakDE")
                occupied.append((sx - 0.8, sx + 0.8, sz - 0.8, sz + 0.8))
                stats["trail_signs"] = stats.get("trail_signs", 0) + 1
                added += 1
            except Exception as e:
                print("  [doenche sign err]", e, flush=True)
    stats["doenche_garden_items"] = stats.get("doenche_garden_items", 0) + added
    print(f"  [doenche c6] {key}: {added} garden/deck/bench/micro items", flush=True)
    return added''')

# ---------------------------------------------------------------------------
# 6. export_scene: soft cap 2.15 MiB (continue to next compaction rung if > 2.151)
# ---------------------------------------------------------------------------
rep('''    for jq, max_op in ((80, 448), (78, 448), (72, 384), (66, 384), (60, 320), (54, 320), (48, 256), (44, 224), (40, 192), (36, 192)):
        try:
            o, f = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            print(f"  [build] compacted {os.path.basename(out_glb)}: {f/1048576.0:.3f} MiB (jq={jq}, side={max_op})", flush=True)
            break
        except AssertionError as e:
            last_err = e
            continue''',
    '''    ladder = ((80, 448), (78, 448), (72, 384), (66, 384), (60, 320), (54, 320), (48, 256), (44, 224), (40, 192), (36, 192))
    for li, (jq, max_op) in enumerate(ladder):
        try:
            o, f = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            size_m = f / 1048576.0
            # Cycle 6 soft target: keep every sub-block <= 2.15 MiB when detail is added
            if size_m > 2.151 and li < len(ladder) - 1:
                print(f"  [build] {os.path.basename(out_glb)} at {size_m:.3f} MiB > 2.15 soft cap -> next rung", flush=True)
                continue
            print(f"  [build] compacted {os.path.basename(out_glb)}: {size_m:.3f} MiB (jq={jq}, side={max_op})", flush=True)
            break
        except AssertionError as e:
            last_err = e
            continue''')

open(P, "w", encoding="utf-8").write(src)
print(f"Patched C6 OK: {orig_len} -> {len(src)} (+{len(src)-orig_len})")
