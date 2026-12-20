# -*- coding: utf-8 -*-
"""Apply Cycle 9 upgrades to build_ks_068.py:
1) Fire-station north vehicle bays: base door panels on actual north-face ground
   (plinth_top_y=264.0 sits ~1.4 m below north forecourt at ~265.3 m) and raise the
   steel canopy above the bay headers with a bright white soffit so the white/glazed
   sectional doors are fully visible and unshadowed.
2) Rewrite bay-2 fire-engine training silhouette with clear orientation (nose toward road),
   realistic crew cab + windscreen + side windows + apparatus lockers + roof ladder + wheels.
3) B12 Doenche east headroom: add timber wetland boardwalk, herb spirals, extra beds/hives/
   insect hotels/hay rack, meadow info lecterns (PIL textures), orchard ladders, harvest crates,
   wattle hurdles + more trees (240 -> 264).
"""
import os, shutil

P = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-068/build/build_ks_068.py"
if not os.path.exists(P + ".c9_backup"):
    shutil.copy2(P, P + ".c9_backup")
src = open(P, "r", encoding="utf-8").read()

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"expected {count} got {n} for: {old[:120]!r}"
    src = src.replace(old, new)

# ---------------------------------------------------------------------------
# 1. Fire-station bays grounded on north-face terrain + raised white canopy
# ---------------------------------------------------------------------------
rep('''            # Cycle 4: vehicle bay doors moved to the north face (+z, facing the road & forecourt)
            fr = face_by_normal(b, 0.0, 1.0)
            for k in range(4):
                uc = 9.0 + 10.5 * k
                # Cycle 8: red portal surround + white/glazed sectional bay door (matches commons_03/04 look)
                emit_face_box(scene, fr, uc - 2.42, uc + 2.42, b.plinth_top_y, b.plinth_top_y + 3.32, 0.0, 0.078, "RedSteelDE")
                emit_panel(scene, fr, uc - 2.24, uc + 2.24, b.plinth_top_y + 0.06, b.plinth_top_y + 3.16, 0.102, "FireBayWhiteDE")
                # 4 glazed vision panes across the upper third of each white bay door
                for gw in range(4):
                    gx0 = uc - 2.04 + gw * 1.03
                    gx1 = gx0 + 0.92
                    emit_panel(scene, fr, gx0 - 0.05, gx1 + 0.05, b.plinth_top_y + 1.56, b.plinth_top_y + 2.72, 0.118, "DarkMetalFrameDE")
                    emit_panel(scene, fr, gx0, gx1, b.plinth_top_y + 1.63, b.plinth_top_y + 2.65, 0.132, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
                # white jambs + yellow flashing strip + yellow kick bar
                emit_panel(scene, fr, uc - 2.36, uc - 2.24, b.plinth_top_y + 0.06, b.plinth_top_y + 3.16, 0.115, "FireBayWhiteDE")
                emit_panel(scene, fr, uc + 2.24, uc + 2.36, b.plinth_top_y + 0.06, b.plinth_top_y + 3.16, 0.115, "FireBayWhiteDE")
                emit_panel(scene, fr, uc - 2.20, uc + 2.20, b.plinth_top_y + 3.16, b.plinth_top_y + 3.32, 0.13, "TrainingYellowFrameDE")
                emit_panel(scene, fr, uc - 2.24, uc + 2.24, b.plinth_top_y + 0.06, b.plinth_top_y + 0.22, 0.120, "TrainingYellowFrameDE")
                for ry in (0.52, 1.02, 1.50, 2.86):
                    emit_panel(scene, fr, uc - 2.18, uc + 2.18, b.plinth_top_y + ry - 0.035, b.plinth_top_y + ry + 0.035, 0.128, "DarkMetalFrameDE")
                # upper red/white unit number band above each bay door
                emit_panel(scene, fr, uc - 1.35, uc + 1.35, b.plinth_top_y + 3.58, b.plinth_top_y + 4.42, 0.115, "ShopFasciaDarkDE")
                emit_panel(scene, fr, uc - 1.20, uc + 1.20, b.plinth_top_y + 3.68, b.plinth_top_y + 4.32, 0.145, "RedSteelDE")
                emit_panel(scene, fr, uc - 0.45, uc + 0.45, b.plinth_top_y + 3.82, b.plinth_top_y + 4.18, 0.165, "FireBayWhiteDE")
            add_entrance_canopy(scene, b, 0, 27.0, width=45.0, depth=1.45, y_drop=0.55, mat="DarkMetalFrameDE",
                                fascia_mat="RedSteelDE", with_posts=True)
            # Cycle 5: large red/white school identification sign above bays (road-legible)
            try:
                skey = scene.mat_bank.make_shop_sign_tex("LANDESFEUERWEHRSCHULE", bg_rgb=(132, 22, 18), fg_rgb=(248, 244, 236))
                emit_face_box(scene, fr, 21.6, 32.4, b.plinth_top_y + 5.65, b.plinth_top_y + 7.92, 0.0, 0.14, "ConcreteLightDE")
                emit_face_box(scene, fr, 21.8, 32.2, b.plinth_top_y + 5.85, b.plinth_top_y + 7.72, 0.0, 0.16, "ShopFasciaDarkDE")
                emit_panel(scene, fr, 22.0, 32.0, b.plinth_top_y + 6.05, b.plinth_top_y + 7.52, 0.185, skey)''',
'''            # Cycle 4: vehicle bay doors moved to the north face (+z, facing the road & forecourt)
            fr = face_by_normal(b, 0.0, 1.0)
            # Cycle 9: base bay doors on actual north-face ground (plinth_top_y=264.0 lies ~1.4 m
            # below the north forecourt at ~265.3 m) and raise the canopy above the bay headers
            # (white soffit) so the white/glazed sectional doors are fully visible & unshadowed.
            for k in range(4):
                uc = 9.0 + 10.5 * k
                bx_ = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.5
                bz_ = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.5
                gy_b = float(sample_ground_y(scene.fsb, bx_, bz_)) + 0.08
                # red portal surround + bright white/glazed sectional bay door
                emit_face_box(scene, fr, uc - 2.46, uc + 2.46, gy_b - 0.12, gy_b + 3.34, 0.0, 0.078, "RedSteelDE")
                emit_panel(scene, fr, uc - 2.28, uc + 2.28, gy_b, gy_b + 3.18, 0.102, "FireBayWhiteDE")
                # 4 glazed vision panes across the upper third of each white bay door
                for gw in range(4):
                    gx0 = uc - 2.06 + gw * 1.04
                    gx1 = gx0 + 0.92
                    emit_panel(scene, fr, gx0 - 0.05, gx1 + 0.05, gy_b + 1.56, gy_b + 2.76, 0.118, "DarkMetalFrameDE")
                    emit_panel(scene, fr, gx0, gx1, gy_b + 1.63, gy_b + 2.69, 0.132, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
                # bright white jambs + yellow flashing header + yellow kick bar
                emit_panel(scene, fr, uc - 2.42, uc - 2.28, gy_b, gy_b + 3.18, 0.118, "FireBayWhiteDE")
                emit_panel(scene, fr, uc + 2.28, uc + 2.42, gy_b, gy_b + 3.18, 0.118, "FireBayWhiteDE")
                emit_panel(scene, fr, uc - 2.24, uc + 2.24, gy_b + 3.18, gy_b + 3.38, 0.132, "TrainingYellowFrameDE")
                emit_panel(scene, fr, uc - 2.28, uc + 2.28, gy_b, gy_b + 0.22, 0.122, "TrainingYellowFrameDE")
                for ry in (0.54, 1.04, 1.52, 2.94):
                    emit_panel(scene, fr, uc - 2.20, uc + 2.20, gy_b + ry - 0.035, gy_b + ry + 0.035, 0.128, "DarkMetalFrameDE")
            # Canopy sits just above the highest bay header (forecourt slopes ~2.2 m across 54 m)
            gy_bays = []
            for k in range(4):
                uc = 9.0 + 10.5 * k
                bx_ = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.5
                bz_ = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.5
                gy_bays.append(float(sample_ground_y(scene.fsb, bx_, bz_)) + 0.08)
            gy_mid = float(sample_ground_y(scene.fsb, fr["p0"][0] + fr["ux"] * 27.0, fr["p0"][1] + fr["uz"] * 27.0))
            y_can = max(gy_bays) + 3.62
            y_drop_c = y_can - (b.plinth_top_y + 2.75)
            add_entrance_canopy(scene, b, 0, 27.0, width=45.0, depth=1.18, y_drop=y_drop_c, mat="FireBayWhiteDE",
                                fascia_mat="RedSteelDE", with_posts=True)
            # white header soffit strip on outer canopy edge
            emit_panel(scene, fr, 4.4, 49.6, y_can - 0.22, y_can - 0.04, 1.21, "FireBayWhiteDE")
            # unit-number bands on the wall above the canopy (bright white plaques on dark backing)
            for k in range(4):
                uc = 9.0 + 10.5 * k
                emit_panel(scene, fr, uc - 1.35, uc + 1.35, y_can + 0.24, y_can + 0.86, 0.115, "ShopFasciaDarkDE")
                emit_panel(scene, fr, uc - 0.45, uc + 0.45, y_can + 0.38, y_can + 0.72, 0.145, "FireBayWhiteDE")
            # Cycle 5/9: large red/white school identification sign above bays (raised above canopy)
            try:
                skey = scene.mat_bank.make_shop_sign_tex("LANDESFEUERWEHRSCHULE", bg_rgb=(132, 22, 18), fg_rgb=(248, 244, 236))
                emit_face_box(scene, fr, 21.6, 32.4, b.plinth_top_y + 6.55, b.plinth_top_y + 8.82, 0.0, 0.14, "ConcreteLightDE")
                emit_face_box(scene, fr, 21.8, 32.2, b.plinth_top_y + 6.75, b.plinth_top_y + 8.62, 0.0, 0.16, "ShopFasciaDarkDE")
                emit_panel(scene, fr, 22.0, 32.0, b.plinth_top_y + 6.95, b.plinth_top_y + 8.42, 0.185, skey)''')

# ---------------------------------------------------------------------------
# 2. Rewrite bay-2 fire-engine training silhouette (clear axes, detailed cab/body/wheels)
# ---------------------------------------------------------------------------
rep('if tri_ok(360) and fire is not None:', 'if tri_ok(720) and fire is not None:')
rep('''        if v_ok:
            gyv = float(sample_ground_y(fs, vx, vz)) + 0.05
            av = math.pi * 0.5  # length along +z (nose toward road)
            # chassis / body box + crew cab + red apparatus body, white roof & bumper stripe
            add_lbox(scene, vx, vz, av, 0.0, 0.0, gyv + 0.34, gyv + 0.92, 5.50, 2.26, "FireBayWhiteDE")
            add_lbox(scene, vx, vz, av, 0.0, -1.35, gyv + 0.90, gyv + 2.56, 3.95, 2.34, "FireBayRedDE")
            add_lbox(scene, vx, vz, av, 0.0, 1.55, gyv + 0.86, gyv + 2.30, 2.15, 2.28, "FireBayRedDE")
            add_lbox(scene, vx, vz, av, 0.0, -1.35, gyv + 2.56, gyv + 2.72, 4.0, 2.36, "FireBayWhiteDE")
            add_lbox(scene, vx, vz, av, 0.0, 1.55, gyv + 2.30, gyv + 2.48, 2.10, 2.26, "FireBayWhiteDE")
            add_lbox(scene, vx, vz, av, 0.0, 2.52, gyv + 0.42, gyv + 0.78, 2.26, 0.18, "RedSteelDE")  # front bumper
            # cab windscreen + side windows (dark reflective glass)
            add_lbox(scene, vx + 1.16, vz, av, 0.0, 1.55, gyv + 1.56, gyv + 2.14, 1.55, 0.05, "ShopFasciaDarkDE")
            for sgn in (-1.0, 1.0):
                add_lbox(scene, vx + sgn * 1.15, vz - 1.35, av, 0.0, 0.0, gyv + 1.65, gyv + 2.25, 1.25, 0.05, "THA7WindowAtlasDE")
            # 4 wheels (dark boxes) + wheel arches
            for sgn in (-1.0, 1.0):
                for wl in (-1.72, 1.72):
                    add_lbox(scene, vx + sgn * 1.0, vz, av, 0.0, wl, gyv + 0.02, gyv + 0.86, 0.32, 0.86, "CarTireDE")
            # roof ladder rails + blue light bar + hose reel box at rear
            for sgn in (-1.0, 1.0):
                add_lbox(scene, vx + sgn * 0.34, vz - 1.35, av, 0.0, 0.0, gyv + 2.86, gyv + 2.98, 0.10, 3.6, "GalvSteelDE")
            for k in range(5):
                add_lbox(scene, vx, vz - 1.35 + (k - 2) * 0.72, av, 0.0, 0.0, gyv + 2.90, gyv + 2.98, 0.72, 0.08, "GalvSteelDE")
            add_lbox(scene, vx, vz + 0.30, av, 0.0, 0.0, gyv + 2.44, gyv + 2.60, 1.10, 0.28, "KurhessBlueDE")
            add_lbox(scene, vx, vz - 2.70, av, 0.0, 0.0, gyv + 1.05, gyv + 1.75, 1.3, 0.18, "HydrantRedDE")
            # ground shadow pad (dark concrete) under truck
            occupied.append((vx - 2.0, vx + 2.0, vz - 3.0, vz + 3.0))
            stats["lfs_training_vehicle"] = True
            print(f"  [lfs c6] training engine silhouette at ({vx:.1f},{vz:.1f})", flush=True)''',
'''        if v_ok:
            gyv = float(sample_ground_y(fs, vx, vz)) + 0.05
            # Cycle 9: explicit local frame yaw=0 -> lx=world x (width, +/-1.2), ly=world z (length, +nose toward road)
            av = 0.0
            def elb(lx_, ly_, y0_, y1_, sx_, sy_, mat_, sb_=False):
                add_lbox(scene, vx, vz, av, lx_, ly_, y0_, y1_, sx_, sy_, mat_, skip_bottom=sb_)
            # underframe / chassis skirts
            elb(0.0, 0.0, gyv + 0.30, gyv + 0.64, 2.08, 5.40, "DarkMetalFrameDE")
            # rear apparatus body (red) + white roof
            elb(0.0, -1.25, gyv + 0.64, gyv + 2.62, 2.34, 3.28, "FireBayRedDE")
            elb(0.0, -1.25, gyv + 2.62, gyv + 2.78, 2.38, 3.34, "FireBayWhiteDE")
            # continuous white reflective belt stripe along both sides
            elb(0.0, -0.35, gyv + 1.32, gyv + 1.50, 2.37, 4.86, "FireBayWhiteDE")
            # brushed-steel roll-up equipment lockers on both sides of apparatus body
            for sgn in (-1.0, 1.0):
                for lz_ in (-2.34, -1.25, -0.16):
                    elb(sgn * 1.185, lz_, gyv + 0.94, gyv + 2.34, 0.04, 0.94, "GalvSteelDE")
                elb(sgn * 1.205, -1.25, gyv + 2.38, gyv + 2.46, 0.03, 3.06, "DarkMetalFrameDE")
            # crew cab (red) + white roof cap + white brow over windscreen
            elb(0.0, 1.55, gyv + 0.64, gyv + 2.36, 2.26, 2.18, "FireBayRedDE")
            elb(0.0, 1.44, gyv + 2.36, gyv + 2.54, 2.14, 1.82, "FireBayWhiteDE")
            elb(0.0, 2.52, gyv + 2.06, gyv + 2.34, 2.12, 0.34, "FireBayWhiteDE")
            # windscreen facing +z (road) with dark surround + centre divider
            elb(0.0, 2.655, gyv + 1.26, gyv + 2.12, 2.06, 0.04, "DarkMetalFrameDE")
            elb(0.0, 2.675, gyv + 1.33, gyv + 2.05, 1.94, 0.03, "THA7WindowAtlasDE")
            elb(0.0, 2.690, gyv + 1.33, gyv + 2.05, 0.06, 0.02, "DarkMetalFrameDE")
            # cab side windows + door mirrors
            for sgn in (-1.0, 1.0):
                elb(sgn * 1.135, 1.66, gyv + 1.32, gyv + 2.12, 0.03, 1.24, "THA7WindowAtlasDE")
                elb(sgn * 1.135, 1.02, gyv + 1.32, gyv + 2.12, 0.03, 0.42, "THA7WindowAtlasDE")
                elb(sgn * 1.24, 2.28, gyv + 1.44, gyv + 1.96, 0.16, 0.10, "DarkMetalFrameDE")
                elb(sgn * 1.14, 1.48, gyv + 0.98, gyv + 2.30, 0.035, 0.06, "DarkMetalFrameDE")  # door split
            # front grille + silver/white bumper + headlights + yellow bumper chevron
            elb(0.0, 2.70, gyv + 0.88, gyv + 1.22, 1.74, 0.07, "DarkMetalFrameDE")
            elb(0.0, 2.76, gyv + 0.50, gyv + 0.86, 2.30, 0.16, "FireBayWhiteDE")
            for sgn in (-1.0, 1.0):
                elb(sgn * 0.86, 2.73, gyv + 0.94, gyv + 1.16, 0.34, 0.05, "GalvSteelDE")
            elb(0.0, 2.845, gyv + 0.62, gyv + 0.78, 2.26, 0.02, "TrainingYellowFrameDE")
            # roof ladder on rear body (rails + rungs) + blue/white light bar on cab roof
            for sgn in (-1.0, 1.0):
                elb(sgn * 0.36, -1.25, gyv + 2.80, gyv + 2.90, 0.07, 3.04, "GalvSteelDE")
            for k_ in range(6):
                elb(0.0, -1.25 + (k_ - 2.5) * 0.48, gyv + 2.82, gyv + 2.88, 0.78, 0.05, "GalvSteelDE")
            elb(0.0, 1.80, gyv + 2.54, gyv + 2.68, 1.18, 0.26, "KurhessBlueDE")
            for sgn in (-1.0, 1.0):
                elb(sgn * 0.63, 1.80, gyv + 2.56, gyv + 2.66, 0.12, 0.26, "FireBayWhiteDE")
            # rear hose reel tailboard + white bumper + tail lights
            elb(0.0, -2.78, gyv + 0.86, gyv + 1.72, 1.86, 0.22, "HydrantRedDE")
            elb(0.0, -2.90, gyv + 0.52, gyv + 0.82, 2.22, 0.10, "FireBayWhiteDE")
            for sgn in (-1.0, 1.0):
                elb(sgn * 0.92, -2.90, gyv + 1.10, gyv + 1.32, 0.28, 0.05, "HydrantRedDE")
            # 4 wheels (tire + silver rim + dark hub) + red wheel-arch flares
            for sgn in (-1.0, 1.0):
                for wz_ in (-1.72, 1.72):
                    elb(sgn * 1.06, wz_, gyv + 0.02, gyv + 0.88, 0.28, 0.88, "CarTireDE")
                    elb(sgn * 1.21, wz_, gyv + 0.18, gyv + 0.72, 0.03, 0.46, "CarRimDE")
                    elb(sgn * 1.23, wz_, gyv + 0.34, gyv + 0.56, 0.02, 0.20, "DarkMetalFrameDE")
                    elb(sgn * 1.15, wz_, gyv + 0.86, gyv + 0.96, 0.14, 1.02, "FireBayRedDE")
            occupied.append((vx - 2.0, vx + 2.0, vz - 3.0, vz + 3.0))
            stats["lfs_training_vehicle"] = True
            print(f"  [lfs c6] training engine silhouette at ({vx:.1f},{vz:.1f})", flush=True)''')

# ---------------------------------------------------------------------------
# 3. B12 Doenche headroom: boardwalk, herb spirals, lecterns, ladders, crates, hurdles + trees
# ---------------------------------------------------------------------------
rep('''        "trees_target": 240,
    },
}''', '''        "trees_target": 264,
    },
}''')

# 9 -> 12 beds, 4 -> 6 hives
rep('''    # 1) Cycle 8: 9 raised teaching-garden beds + 4 beehives + tool lean-to around Freilandlabor
    for _ in range(9):''',
'''    # 1) Cycle 9: 12 raised teaching-garden beds + 6 beehives + tool lean-to around Freilandlabor
    for _ in range(12):''')
rep('''    for _ in range(4):
        sp = _pick_clear_spot(scene, grid_a, 0.62, 0.62, rects, occupied, pad=0.55, max_dy=0.40)''',
'''    for _ in range(6):
        sp = _pick_clear_spot(scene, grid_a, 0.62, 0.62, rects, occupied, pad=0.55, max_dy=0.40)''')

# add new helper functions after add_boundary_stone
rep('''    def add_boundary_stone(x, z, yw, gy):
        a = math.radians(yw)
        add_lbox(scene, x, z, a, 0.0, 0.0, gy - 0.30, gy + 0.82, 0.44, 0.36, "ConcreteLightDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.82, gy + 1.00, 0.30, 0.26, "TrainingYellowFrameDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 1.00, gy + 1.06, 0.20, 0.18, "TimberDarkDE")
        occupied.append((x - 0.45, x + 0.45, z - 0.45, z + 0.45))

    nb = 0''',
'''    def add_boundary_stone(x, z, yw, gy):
        a = math.radians(yw)
        add_lbox(scene, x, z, a, 0.0, 0.0, gy - 0.30, gy + 0.82, 0.44, 0.36, "ConcreteLightDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.82, gy + 1.00, 0.30, 0.26, "TrainingYellowFrameDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 1.00, gy + 1.06, 0.20, 0.18, "TimberDarkDE")
        occupied.append((x - 0.45, x + 0.45, z - 0.45, z + 0.45))

    def add_meadow_lectern(x, z, yw, gy, title, subtitle, stats_ref=None):
        import hashlib
        from PIL import Image, ImageDraw
        from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
        a = math.radians(yw)
        # steel-edged timber legs + sloped reading desk + sloped PIL info panel
        for sx_ in (-0.56, 0.56):
            add_lbox(scene, x, z, a, sx_, 0.0, gy - 0.35, gy + 0.96, 0.12, 0.12, "TimberOakDE")
            add_lbox(scene, x, z, a, sx_, 0.0, gy - 0.35, gy + 0.08, 0.18, 0.18, "ConcreteLightDE")
        add_lbox(scene, x, z, a, 0.0, 0.14, gy + 0.90, gy + 0.985, 1.46, 0.64, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, 0.0, 0.45, gy + 0.95, gy + 1.09, 1.46, 0.08, "TimberOakDE")
        key = "ShopSign_Lectern_" + hashlib.md5((title + "|" + subtitle).encode("utf-8")).hexdigest()[:10]
        path = os.path.join(scene.mat_bank.cache_dir, f"mk_{key}.jpg")
        scene.mat_bank._proc_files[key] = path
        if not os.path.exists(path):
            W_, H_ = 512, 200
            im = Image.new("RGB", (W_, H_), (238, 235, 222))
            dr = ImageDraw.Draw(im)
            dr.rectangle([0, 0, W_, 52], fill=(22, 72, 42))
            _draw_centered(dr, (8, 2, W_ - 8, 52), title[:28], _load_font(28), (246, 245, 236))
            for li, (txt, fnt, fsz) in enumerate((
                (subtitle[:44], _load_font(19, False), 19),
                ("NSG DOENCHE  |  1611004  |  KASSEL-NORDHESSEN", _load_font(16, False), 16),
                ("WEIDEPROJEKT: SCHAFE & ZIEGEN BITTE NICHT FUETTERN", _load_font(15, False), 15),
            )):
                dr.text((18, 64 + li * 40), txt, fill=(34, 44, 34), font=fnt)
            dr.rectangle([14, 60, W_ - 14, H_ - 14], outline=(60, 78, 54), width=2)
            _save_baseline_jpeg(im, path, quality=86)
        ca_, sa_ = math.cos(a), math.sin(a)
        def Wpt(lx_, ly_, yy_):
            return (x + lx_ * ca_ - ly_ * sa_, yy_, z + lx_ * sa_ + ly_ * ca_)
        p00 = Wpt(-0.69, 0.41, gy + 0.99)
        p10 = Wpt(0.69, 0.41, gy + 0.99)
        p11 = Wpt(0.69, -0.13, gy + 1.225)
        p01 = Wpt(-0.69, -0.13, gy + 1.225)
        lp = [scene.to_local(*q) for q in (p00, p10, p11, p01)]
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
        fn_ = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        if fn_[2] < 0.0:
            lp = [lp[1], lp[0], lp[3], lp[2]]
            uvs = [(1, 0), (0, 0), (0, 1), (1, 1)]
        else:
            uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
        scene.mesh.add_face([scene.mesh.add_vert(*q) for q in lp], key, uvs=uvs, smooth=False)
        occupied.append((x - 0.95, x + 0.95, z - 0.85, z + 0.85))

    def add_orchard_ladder(x, z, yw, gy):
        a = math.radians(yw)
        for sgn in (-0.22, 0.22):
            add_lbox(scene, x, z, a, sgn, 0.10, gy - 0.22, gy + 2.55, 0.06, 0.09, "TimberOakDE")
            add_lbox(scene, x, z, a, sgn, -0.42, gy - 0.22, gy + 2.75, 0.06, 0.09, "TimberOakDE")
        for k_ in range(7):
            yy_ = gy + 0.26 + k_ * 0.34
            ly_ = 0.10 - (yy_ - gy) * 0.23
            add_lbox(scene, x, z, a, 0.0, ly_, yy_ - 0.025, yy_ + 0.025, 0.44, 0.06, "ScaffoldPlankDE")
        occupied.append((x - 0.55, x + 0.55, z - 0.75, z + 0.75))

    def add_crate_stack(x, z, yw, gy):
        a = math.radians(yw)
        for (lx_, ly_, yb_, mat_) in ((0.0, 0.0, 0.0, "ScaffoldPlankDE"),
                                      (0.02, 0.04, 0.42, "TimberWeatheredDE"),
                                      (0.06, -0.03, 0.84, "ScaffoldPlankDE")):
            add_lbox(scene, x, z, a, lx_, ly_, gy + yb_ + 0.04, gy + yb_ + 0.38, 0.78, 0.58, mat_)
            add_lbox(scene, x, z, a, lx_, ly_, gy + yb_ + 0.16, gy + yb_ + 0.26, 0.80, 0.60, "TimberDarkDE")
        add_lbox(scene, x, z, a, 0.06, -0.03, gy + 1.22, gy + 1.33, 0.64, 0.44, "CropGreenDE")
        occupied.append((x - 0.60, x + 0.60, z - 0.48, z + 0.48))

    def add_wattle_hurdle(x, z, yw, gy):
        a = math.radians(yw)
        L_ = 2.4
        for k_ in range(5):
            ux_ = -L_ * 0.5 + L_ * k_ / 4.0
            add_lbox(scene, x, z, a, ux_, 0.0, gy - 0.34, gy + 1.14, 0.09, 0.09, "TimberOakDE")
        for k_ in range(4):
            yy_ = gy + 0.24 + k_ * 0.24
            add_lbox(scene, x, z, a, 0.0, 0.06 * (1 if k_ % 2 == 0 else -1), yy_ - 0.035, yy_ + 0.035,
                     L_ + 0.08, 0.055, "TimberWeatheredDE")
        occupied.append((x - 1.35, x + 1.35, z - 0.35, z + 0.35))

    def add_herb_spiral(x, z, yw, gy):
        a = math.radians(yw)
        # 3-tier stepped dry-stone herb spiral with soil & planted herbs
        add_lbox(scene, x, z, a, 0.0, 0.0, gy - 0.35, gy + 0.36, 2.10, 2.10, "ConcreteLightDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.36, gy + 0.42, 1.90, 1.90, "GardenSoilDE")
        for sgn in (-1.0, 1.0):
            add_lbox(scene, x, z, a, sgn * 0.88, 0.0, gy + 0.36, gy + 0.72, 0.14, 1.86, "SandstoneDE")
            add_lbox(scene, x, z, a, 0.0, sgn * 0.88, gy + 0.36, gy + 0.72, 1.86, 0.14, "SandstoneDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.72, gy + 0.78, 1.42, 1.42, "GardenSoilDE")
        for sgn in (-1.0, 1.0):
            add_lbox(scene, x, z, a, sgn * 0.64, 0.0, gy + 0.72, gy + 1.04, 0.13, 1.38, "SandstoneDE")
            add_lbox(scene, x, z, a, 0.0, sgn * 0.64, gy + 0.72, gy + 1.04, 1.38, 0.13, "SandstoneDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 1.04, gy + 1.10, 0.90, 0.90, "GardenSoilDE")
        for (hx_, hy_, hm_) in ((-0.45, 0.45, "CropGreenDE"), (0.45, -0.45, "CropGreenDE"), (0.0, 0.62, "StrawGoldDE"),
                                (0.62, 0.0, "CropGreenDE"), (-0.30, -0.30, "CropGreenDE")):
            add_lbox(scene, x, z, a, hx_, hy_, gy + 0.78, gy + 0.96, 0.36, 0.36, hm_)
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 1.10, gy + 1.32, 0.46, 0.46, "CropGreenDE")
        occupied.append((x - 1.30, x + 1.30, z - 1.30, z + 1.30))

    def add_boardwalk(x0_, z0_, x1_, z1_, w_=1.35, gy0_=0.52):
        L_ = math.hypot(x1_ - x0_, z1_ - z0_)
        if L_ < 2.0:
            return False
        yaw_ = math.atan2(z1_ - z0_, x1_ - x0_)
        n_seg = max(3, int(round(L_ / 1.15)))
        xs_, zs_ = [], []
        for i in range(n_seg + 1):
            t = i / float(n_seg)
            qx = x0_ + (x1_ - x0_) * t
            qz = z0_ + (z1_ - z0_) * t
            nx_ = -(z1_ - z0_) / L_
            nz_ = (x1_ - x0_) / L_
            for sgn in (-0.80, 0.0, 0.80):
                px_ = qx + nx_ * sgn
                pz_ = qz + nz_ * sgn
                if _covers_asphalt(scene, px_, pz_, pad=0.80):
                    return False
                if any(bx0 - 0.35 <= px_ <= bx1 + 0.35 and bz0 - 0.35 <= pz_ <= bz1 + 0.35 for bx0, bx1, bz0, bz1 in occupied):
                    return False
                if not inr_rect(px_, pz_, rects[0], 2.0):
                    return False
            xs_.append(qx); zs_.append(qz)
        g_top = max(float(sample_ground_y(fs, qx, qz)) for qx, qz in zip(xs_, zs_)) + gy0_
        # stringers
        cx_, cz_ = 0.5 * (x0_ + x1_), 0.5 * (z0_ + z1_)
        for sgn in (-0.52, 0.52):
            add_lbox(scene, cx_, cz_, yaw_, 0.0, sgn, g_top - 0.24, g_top - 0.06, L_ + 0.15, 0.12, "TimberOakDE")
        # posts down to terrain
        for i in range(n_seg + 1):
            qx, qz = xs_[i], zs_[i]
            gy_i = float(sample_ground_y(fs, qx, qz))
            for sgn in (-0.56, 0.56):
                px_ = qx - math.sin(yaw_) * sgn
                pz_ = qz + math.cos(yaw_) * sgn
                add_world_box(scene, px_ - 0.07, gy_i - 0.40, pz_ - 0.07, px_ + 0.07, g_top - 0.12, pz_ + 0.07, "TimberOakDE")
        # deck planks
        for i in range(n_seg):
            t = (i + 0.5) / float(n_seg)
            qx = x0_ + (x1_ - x0_) * t
            qz = z0_ + (z1_ - z0_) * t
            add_lbox(scene, qx, qz, yaw_, 0.0, 0.0, g_top - 0.06, g_top + 0.02,
                     (L_ / n_seg) - 0.04, w_ - 0.16, "ScaffoldPlankDE")
        # low rope-rail handrail on one side (posts + top rail)
        for i in range(0, n_seg + 1, 2):
            qx, qz = xs_[i], zs_[i]
            px_ = qx - math.sin(yaw_) * 0.60
            pz_ = qz + math.cos(yaw_) * (-0.60)
            add_world_box(scene, px_ - 0.05, g_top, pz_ - 0.05, px_ + 0.05, g_top + 0.98, pz_ + 0.05, "TimberWeatheredDE")
        add_lbox(scene, cx_, cz_, yaw_, 0.0, -0.60, g_top + 0.90, g_top + 0.98, L_ + 0.10, 0.08, "TimberWeatheredDE")
        occupied.append((min(x0_, x1_) - 1.2, max(x0_, x1_) + 1.2, min(z0_, z1_) - 1.2, max(z0_, z1_) + 1.2))
        return True

    nb = 0''')

# add placements + extra signs after boundary stones loop (before extra trailside sign)
rep('''    # extra trailside sign near teaching garden
    for (sx, sz, syw, txt) in [(1996.0, -4822.0, 170.0, "DOENCHE LEHRPFAD"),
                               (2014.0, -5004.0, 140.0, "DOENCHE LEHRPFAD"),
                               (2032.0, -4890.0, 165.0, "DOENCHE WIESENRUNDGANG"),
                               (1952.0, -5054.0, 110.0, "FREILANDLABOR INFOPFAD")]:''',
'''    # 6) Cycle 9: meadow info lecterns, herb spirals, wetland boardwalk, orchard ladders, harvest crates, wattle hurdles
    nlec = 0
    for (lx0, lz0, lyw) in [(1974.0, -4808.0, 165.0), (2028.0, -5204.0, 190.0),
                            (2036.0, -4892.0, 150.0), (1964.0, -5040.0, 130.0),
                            (1992.0, -5120.0, 175.0), (2050.0, -4970.0, 110.0)]:
        if nlec >= 4:
            break
        sp = _pick_clear_spot(scene, [(lx0, lz0, lyw)], 0.78, 0.55, rects, occupied, pad=0.88, max_dy=0.45)
        if not sp:
            sp = _pick_clear_spot(scene, grid_a[:120] + grid_b[:120], 0.78, 0.55, rects, occupied, pad=0.88, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            ttl = ("NSG DOENCHE WEIDEPROJEKT", "FREILANDLABOR DOENCHE",
                   "DOENCHE RUNDWEG", "WIESENTAL LEHRPFAD")[nlec]
            add_meadow_lectern(x2, z2, yw2, gy2, ttl, "BEWEIDUNG MIT SCHAFEN & ZIEGEN  |  BITTE AUF WEGEN BLEIBEN", stats)
            nlec += 1
            added += 1
    nhs = 0
    for (bx, bz, byw) in grid_a[:100] + grid_b[:100]:
        if nhs >= 2:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 1.15, 1.15, rects, occupied, pad=0.85, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_herb_spiral(x2, z2, yw2, gy2)
            nhs += 1
            added += 1
    # wetland boardwalk across low hollow east of Freilandlabor (verified off-asphalt / no buildings)
    bw_ok = False
    for (ax_, az_, bx_, bz_) in [(1968.0, -4932.0, 1992.0, -4948.0), (2008.0, -4862.0, 2032.0, -4878.0),
                                 (1994.0, -5094.0, 2016.0, -5108.0)]:
        if add_boardwalk(ax_, az_, bx_, bz_):
            added += 1
            bw_ok = True
            break
    nlad = 0
    for (bx, bz, byw) in grid_a[15:120] + grid_b[15:120]:
        if nlad >= 2:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 0.52, 0.68, rects, occupied, pad=0.70, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_orchard_ladder(x2, z2, yw2, gy2)
            nlad += 1
            added += 1
    ncr = 0
    for (bx, bz, byw) in grid_a[25:150] + grid_b[25:150]:
        if ncr >= 3:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 0.52, 0.42, rects, occupied, pad=0.65, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_crate_stack(x2, z2, yw2, gy2)
            ncr += 1
            added += 1
    nwh = 0
    for (bx, bz, byw) in grid_b[40:160] + grid_a[40:160]:
        if nwh >= 2:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 1.25, 0.25, rects, occupied, pad=0.70, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_wattle_hurdle(x2, z2, yw2, gy2)
            nwh += 1
            added += 1
    # extra trailside sign near teaching garden
    for (sx, sz, syw, txt) in [(1996.0, -4822.0, 170.0, "DOENCHE LEHRPFAD"),
                               (2014.0, -5004.0, 140.0, "DOENCHE LEHRPFAD"),
                               (2032.0, -4890.0, 165.0, "DOENCHE WIESENRUNDGANG"),
                               (1952.0, -5054.0, 110.0, "FREILANDLABOR INFOPFAD"),
                               (1988.0, -4930.0, 145.0, "BOHLENWEG MOORWIESE")]:''')

open(P, "w", encoding="utf-8").write(src)
print(f"[patch_c9] wrote {P}: {len(src)} chars")
