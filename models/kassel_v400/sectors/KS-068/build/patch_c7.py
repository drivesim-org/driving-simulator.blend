# -*- coding: utf-8 -*-
"""Apply Cycle 7 upgrades to build_ks_068.py."""
import re, shutil, os
P = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-068/build/build_ks_068.py"
if not os.path.exists(P + ".c7_backup"):
    shutil.copy2(P, P + ".c7_backup")
src = open(P, "r", encoding="utf-8").read()
orig_len = len(src)

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"expected {count} got {n} for: {old[:110]!r}"
    src = src.replace(old, new)

# ---------------------------------------------------------------------------
# 1. Half-timbering depth fix: push proud of gable face (0.14 m, 0.09-0.13 m thick)
#    so it clears the reference roof-plane after perspective; also wider beams.
# ---------------------------------------------------------------------------
rep('''            emit_face_box(scene, fr, 0.08, L - 0.08, ye + 0.16, ye + 0.34, 0.0, 0.060, tim)
            # king post + two intermediate studs up to the gable slope
            for uf, wdt in ((0.50, 0.15), (0.26, 0.11), (0.74, 0.11)):
                uc = L * uf
                h_max = rh * (1.0 - abs(2.0 * uf - 1.0)) - 0.20
                if h_max > 0.55:
                    emit_face_box(scene, fr, uc - wdt * 0.5, uc + wdt * 0.5, ye + 0.34, ye + 0.20 + h_max,
                                  0.0, 0.055, tim)
            # collar beam midway up the gable triangle
            yc = ye + 0.34 + max(0.40, rh * 0.36)
            half_w = L * 0.5 * (1.0 - (yc - ye) / max(0.1, rh)) - 0.22
            if half_w > 0.7:
                uc = L * 0.5
                emit_face_box(scene, fr, uc - half_w, uc + half_w, yc - 0.09, yc + 0.09, 0.0, 0.055, tim)''',
    '''            # Cycle 7: proud beam depth 0.13-0.20 m (was 0.055 m, hidden by roof plane in perspective)
            emit_face_box(scene, fr, 0.08, L - 0.08, ye + 0.14, ye + 0.38, 0.0, 0.16, tim)
            # king post + two intermediate studs up to the gable slope
            for uf, wdt in ((0.50, 0.17), (0.26, 0.13), (0.74, 0.13)):
                uc = L * uf
                h_max = rh * (1.0 - abs(2.0 * uf - 1.0)) - 0.10
                if h_max > 0.45:
                    emit_face_box(scene, fr, uc - wdt * 0.5, uc + wdt * 0.5, ye + 0.38, ye + 0.14 + h_max,
                                  0.0, 0.145, tim)
            # collar beam midway up the gable triangle
            yc = ye + 0.38 + max(0.34, rh * 0.34)
            half_w = L * 0.5 * (1.0 - (yc - ye) / max(0.1, rh)) - 0.16
            if half_w > 0.7:
                uc = L * 0.5
                emit_face_box(scene, fr, uc - half_w, uc + half_w, yc - 0.10, yc + 0.10, 0.0, 0.14, tim)''')
rep('''            if rh >= 1.9 and not (idx % 4 == 3):
                emit_window(scene, fr, L * 0.5, ye + 0.48, 0.52, 0.54, fmat, shutters=False, sill=True, d0=0.050)
                added += 1''',
    '''            if rh >= 1.7 and not (idx % 4 == 3):
                emit_window(scene, fr, L * 0.5, ye + 0.52, 0.58, 0.58, fmat, shutters=False, sill=True, d0=0.125)
                added += 1''')

# ---------------------------------------------------------------------------
# 2. Podium rooftop signs: raise frame slightly, larger panel (0.96 m tall), brighter border
# ---------------------------------------------------------------------------
rep('''                ys = b.eave_y + 1.30
                emit_face_box(scene, fr, s0 - 0.10, s1 + 0.10, ys - 0.56, ys + 0.56, 0.02, 0.10, "ShopFasciaDarkDE")
                sw3 = min((s1 - s0) - 0.20, 7.0)
                um3 = 0.5 * (s0 + s1)
                emit_panel(scene, fr, um3 - sw3 * 0.5, um3 + sw3 * 0.5, ys - 0.40, ys + 0.40, 0.128, sign_key)
                for us in (s0 + 0.25, s1 - 0.25):
                    emit_face_box(scene, fr, us - 0.07, us + 0.07, b.eave_y - 0.35, ys + 0.50, 0.03, 0.11, "DarkMetalFrameDE")
                # small floodlight bar under sign
                emit_face_box(scene, fr, um3 - min(1.6, sw3 * 0.3), um3 + min(1.6, sw3 * 0.3), ys - 0.74, ys - 0.68, 0.05, 0.22, "DarkMetalFrameDE")''',
    '''                ys = b.eave_y + 1.52
                emit_face_box(scene, fr, s0 - 0.10, s1 + 0.10, ys - 0.66, ys + 0.66, 0.02, 0.13, "ShopFasciaDarkDE")
                sw3 = min((s1 - s0) - 0.16, 8.4)
                um3 = 0.5 * (s0 + s1)
                # Cycle 7: larger, brighter rooftop panel + white frame lip so it reads at panorama distance
                emit_panel(scene, fr, um3 - sw3 * 0.5 - 0.08, um3 + sw3 * 0.5 + 0.08, ys - 0.56, ys + 0.56, 0.125, "FireBayWhiteDE")
                emit_panel(scene, fr, um3 - sw3 * 0.5, um3 + sw3 * 0.5, ys - 0.48, ys + 0.48, 0.165, sign_key)
                for us in (s0 + 0.25, s1 - 0.25):
                    emit_face_box(scene, fr, us - 0.08, us + 0.08, b.eave_y - 0.35, ys + 0.60, 0.03, 0.13, "DarkMetalFrameDE")
                # small floodlight bar under sign
                emit_face_box(scene, fr, um3 - min(1.8, sw3 * 0.3), um3 + min(1.8, sw3 * 0.3), ys - 0.86, ys - 0.78, 0.05, 0.24, "DarkMetalFrameDE")''')

# ---------------------------------------------------------------------------
# 3. Podium mezzanine fascia sign: brighter contrasting backing strip
# ---------------------------------------------------------------------------
rep('''            if sign_key:
                sw2 = min((u1 - u0) - 0.24, 8.6)
                if sw2 > 1.6:
                    um2 = 0.5 * (u0 + u1)
                    ym2 = yp1 + 0.13
                    emit_panel(scene, fr, um2 - sw2 * 0.5, um2 + sw2 * 0.5, ym2 - 0.17, ym2 + 0.17, 0.158, sign_key)''',
    '''            if sign_key:
                sw2 = min((u1 - u0) - 0.20, 9.2)
                if sw2 > 1.6:
                    um2 = 0.5 * (u0 + u1)
                    ym2 = yp1 + 0.14
                    emit_panel(scene, fr, um2 - sw2 * 0.5 - 0.06, um2 + sw2 * 0.5 + 0.06, ym2 - 0.24, ym2 + 0.24, 0.158, "ShopFasciaDarkDE")
                    emit_panel(scene, fr, um2 - sw2 * 0.5, um2 + sw2 * 0.5, ym2 - 0.18, ym2 + 0.18, 0.185, sign_key)''')

# ---------------------------------------------------------------------------
# 4. B3/B4/B5/B7S/B12 sidewalk/tree/curbside upgrades
# ---------------------------------------------------------------------------
rep('''    "ks068_nw_village_east": dict(cap=27500, sw=300.0, relief=2, lean=0, cars=7, alamp=5),''',
    '''    "ks068_nw_village_east": dict(cap=32000, sw=360.0, relief=2, lean=0, cars=7, alamp=7),''')
rep('''    "ks068_nw_village_west": dict(cap=23500, sw=160.0, relief=1, lean=0, cars=7, alamp=2),''',
    '''    "ks068_nw_village_west": dict(cap=23500, sw=265.0, relief=1, lean=0, cars=7, alamp=3),''')
rep('''    "ks068_e_valley_s": dict(cap=24500, sw=265.0, relief=2, lean=0, cars=6, alamp=5),''',
    '''    "ks068_e_valley_s": dict(cap=29000, sw=305.0, relief=2, lean=0, cars=6, alamp=7),''')
rep('''    "ks068_ne_doenche_east": dict(cap=24500, sw=275.0, relief=2, lean=0, cars=5, alamp=3),''',
    '''    "ks068_ne_doenche_east": dict(cap=26000, sw=305.0, relief=2, lean=0, cars=12, alamp=5),''')
rep('''    "ks068_sw_hub_augustinum": dict(cap=25200, sw=205.0, relief=1, lean=0, cars=9, alamp=4),''',
    '''    "ks068_sw_hub_augustinum": dict(cap=25200, sw=260.0, relief=1, lean=0, cars=9, alamp=4),''')
# tree targets
rep('''        "trees_target": 105,
    },
    "ks068_ce_stiftsheim_w": {''', '''        "trees_target": 128,
    },
    "ks068_ce_stiftsheim_w": {''')
rep('''        "trees_target": 90,
    },
    "ks068_ne_lfs_west": {''', '''        "trees_target": 118,
    },
    "ks068_ne_lfs_west": {''')
rep('''        "trees_target": 160,
    },
}''', '''        "trees_target": 195,
    },
}''')

# ---------------------------------------------------------------------------
# 5. Curbside seeds: add B4 extra clear seeds, B7S extra clear seeds, B1 extra, B12 extra
# ---------------------------------------------------------------------------
rep('''    "ks068_nw_village_west": [
        (582.51, -4607.92, 69.9), (587.06, -4595.48, 69.9), (582.44, -4579.68, 69.9),
        (591.61, -4583.03, 69.9), (586.16, -4566.93, 69.9), (619.88, -4795.94, 140.9),
        (608.47, -4788.32, 140.7), (594.72, -4788.07, 134.1), (601.42, -4781.56, 134.1),
        (592.00, -4771.85, 134.1), (576.81, -4767.72, 122.4), (584.70, -4762.72, 122.4),
        (570.42, -4757.64, 122.4), (578.31, -4752.64, 122.4), (563.91, -4747.04, 115.9),
        (572.39, -4742.93, 115.9),
    ],''',
    '''    "ks068_nw_village_west": [
        (582.51, -4607.92, 69.9), (587.06, -4595.48, 69.9), (582.44, -4579.68, 69.9),
        (591.61, -4583.03, 69.9), (586.16, -4566.93, 69.9), (619.88, -4795.94, 140.9),
        (608.47, -4788.32, 140.7), (594.72, -4788.07, 134.1), (601.42, -4781.56, 134.1),
        (592.00, -4771.85, 134.1), (576.81, -4767.72, 122.4), (584.70, -4762.72, 122.4),
        (570.42, -4757.64, 122.4), (578.31, -4752.64, 122.4), (563.91, -4747.04, 115.9),
        (572.39, -4742.93, 115.9),
        (577.28, -4768.61, 122.4), (579.81, -4755.23, 122.4), (566.63, -4751.80, 122.4),
        (570.61, -4738.96, 109.9), (558.56, -4733.01, 109.9), (564.63, -4720.54, 102.6),
        (553.18, -4711.97, 102.6), (551.96, -4691.39, 89.7), (553.03, -4671.97, 78.0),
        (556.64, -4654.99, 78.0), (562.13, -4636.83, 71.7),
    ],''')
rep('''    "ks068_e_valley_s": [
        (1659.89, -5327.40, -86.4), (1645.82, -5341.81, -86.4), (1657.46, -5347.86, -86.4),
        (1646.66, -5355.30, -86.4), (1658.29, -5361.34, -86.4), (1647.49, -5368.78, -86.4),
        (1659.13, -5374.83, -86.4), (1648.33, -5382.27, -86.4), (1660.39, -5395.06, -86.4),
        (1649.17, -5395.75, -86.4), (1650.01, -5409.24, -86.4), (1661.65, -5415.28, -86.4),
    ],''',
    '''    "ks068_e_valley_s": [
        (1659.89, -5327.40, -86.4), (1645.82, -5341.81, -86.4), (1657.46, -5347.86, -86.4),
        (1646.66, -5355.30, -86.4), (1658.29, -5361.34, -86.4), (1647.49, -5368.78, -86.4),
        (1659.13, -5374.83, -86.4), (1648.33, -5382.27, -86.4), (1660.39, -5395.06, -86.4),
        (1649.17, -5395.75, -86.4), (1650.01, -5409.24, -86.4), (1661.65, -5415.28, -86.4),
        (1645.74, -5341.82, -86.4), (1657.68, -5350.10, -86.4), (1646.86, -5359.80, -86.4),
        (1658.79, -5368.08, -86.4), (1647.97, -5377.78, -86.4), (1660.47, -5395.05, -86.4),
        (1649.65, -5404.75, -86.4), (1650.77, -5422.73, -86.4), (1663.26, -5440.00, -86.4),
        (1652.44, -5449.70, -86.4),
    ],''')
rep('''    "ks068_sw_hub_augustinum": [
        (901.22, -5147.24, 153.6), (899.61, -5135.79, 153.6), (889.51, -5141.43, 153.6),
        (888.34, -5129.96, 149.2), (877.62, -5134.33, 144.8), (866.81, -5126.70, 144.8),
    ],''',
    '''    "ks068_sw_hub_augustinum": [
        (901.22, -5147.24, 153.6), (899.61, -5135.79, 153.6), (889.51, -5141.43, 153.6),
        (888.34, -5129.96, 149.2), (877.62, -5134.33, 144.8), (866.81, -5126.70, 144.8),
        (806.90, -5407.99, 2.0),
    ],''')
rep('''    "ks068_ne_doenche_east": [
        (2028.00, -5216.00, 90.0), (2026.00, -5200.00, 90.0), (2022.00, -5192.00, 135.0),
        (2020.00, -5174.00, 45.0),
    ],''',
    '''    "ks068_ne_doenche_east": [
        (2028.00, -5216.00, 90.0), (2026.00, -5200.00, 90.0), (2022.00, -5192.00, 135.0),
        (2020.00, -5174.00, 45.0), (2018.00, -5204.00, 90.0), (2024.00, -5182.00, 120.0),
        (2034.00, -5210.00, 90.0),
    ],''')
rep('''CURBSIDE_LIMITS = {
    "ks068_sw_hub_augustinum": 4, "ks068_sw_luisenhaus_n": 5, "ks068_sw_luisenhaus_s": 6,
    "ks068_nw_brasselsberg_ridge": 5, "ks068_nw_village_west": 4, "ks068_nw_village_east": 6,
    "ks068_ce_stiftsheim_w": 5, "ks068_ce_stiftsheim_e": 6, "ks068_e_valley_n": 4,
    "ks068_e_valley_s": 6, "ks068_ne_lfs_west": 3, "ks068_ne_doenche_east": 4,
}''',
    '''CURBSIDE_LIMITS = {
    "ks068_sw_hub_augustinum": 5, "ks068_sw_luisenhaus_n": 5, "ks068_sw_luisenhaus_s": 6,
    "ks068_nw_brasselsberg_ridge": 5, "ks068_nw_village_west": 7, "ks068_nw_village_east": 6,
    "ks068_ce_stiftsheim_w": 5, "ks068_ce_stiftsheim_e": 6, "ks068_e_valley_n": 4,
    "ks068_e_valley_s": 10, "ks068_ne_lfs_west": 3, "ks068_ne_doenche_east": 6,
}''')

# ---------------------------------------------------------------------------
# 6. Corridor furniture targets up for B5/B7S/B1/B12 and B4
# ---------------------------------------------------------------------------
rep('''CORRIDOR_FURN = {
    "ks068_sw_hub_augustinum": (("Im Druseltal", "Druseltalstra", "Elgersh"), 4),
    "ks068_sw_luisenhaus_n": (("Druseltalstra", "Im Druseltal", "Hugo-Preuss"), 5),
    "ks068_sw_luisenhaus_s": (("Konrad-Adenauer", "Elgersh", "Dachsberg"), 8),
    "ks068_nw_brasselsberg_ridge": (("Konrad-Adenauer", "Im Rosental", "Zeche-Marie"), 4),
    "ks068_nw_village_west": (("Brasselsbergstr", "Nordshaeuser", "Bluetenweg"), 4),
    "ks068_nw_village_east": (("Nordshaeuser", "An den Vogelwiesen", "Am Eichelgarten"), 4),
    "ks068_ce_stiftsheim_w": (("Druseltalstra", "Firnsbach", "Schauenburg"), 4),
    "ks068_ce_stiftsheim_e": (("Kaulenberg", "Kuhberg", "Ahrensberg"), 4),
    "ks068_e_valley_n": (("Heinrich-Schuetz-Allee", "Doencheweg", "Johann-Hermann"), 4),
    "ks068_e_valley_s": (("Heinrich-Schuetz-Allee", "Dachsberg", "Doencheweg"), 4),
    "ks068_ne_lfs_west": (("Heinrich-Schuetz-Allee", "Im Rosental"), 3),
    "ks068_ne_doenche_east": (("Heinrich-Schuetz-Allee",), 2),
}''',
    '''CORRIDOR_FURN = {
    "ks068_sw_hub_augustinum": (("Im Druseltal", "Druseltalstra", "Elgersh"), 6),
    "ks068_sw_luisenhaus_n": (("Druseltalstra", "Im Druseltal", "Hugo-Preuss"), 5),
    "ks068_sw_luisenhaus_s": (("Konrad-Adenauer", "Elgersh", "Dachsberg"), 8),
    "ks068_nw_brasselsberg_ridge": (("Konrad-Adenauer", "Im Rosental", "Zeche-Marie"), 5),
    "ks068_nw_village_west": (("Brasselsbergstr", "Nordshaeuser", "Bluetenweg"), 6),
    "ks068_nw_village_east": (("Nordshaeuser", "An den Vogelwiesen", "Am Eichelgarten"), 7),
    "ks068_ce_stiftsheim_w": (("Druseltalstra", "Firnsbach", "Schauenburg"), 4),
    "ks068_ce_stiftsheim_e": (("Kaulenberg", "Kuhberg", "Ahrensberg"), 4),
    "ks068_e_valley_n": (("Heinrich-Schuetz-Allee", "Doencheweg", "Johann-Hermann"), 4),
    "ks068_e_valley_s": (("Heinrich-Schuez-Allee", "Dachsberg", "Doencheweg", "Heinrich-Sch"), 7),
    "ks068_ne_lfs_west": (("Heinrich-Schuetz-Allee", "Im Rosental"), 3),
    "ks068_ne_doenche_east": (("Heinrich-Schuetz-Allee", "Doencheweg"), 4),
}''')

# ---------------------------------------------------------------------------
# 7. B5 / B7S / B12 / B4 extra streetscape detail (benches, planters, hedges, signs, lamps)
# ---------------------------------------------------------------------------
rep('''        for i, (x, z) in enumerate(((950.0, -4650.0), (1060.0, -4580.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_prop(scene, furniture_de.add_hex_concrete_planter, x, z, rects, occupied,
                         margin=1.4, pad=1.0, foot_r=0.90, yaw=20.0 * i, with_shrub=True, seed=54 + i)''',
    '''        for i, (x, z) in enumerate(((950.0, -4650.0), (1060.0, -4580.0), (1010.0, -4460.0), (1140.0, -4660.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_prop(scene, furniture_de.add_hex_concrete_planter, x, z, rects, occupied,
                         margin=1.4, pad=1.0, foot_r=0.90, yaw=20.0 * i, with_shrub=True, seed=54 + i)
        for i, (x, z) in enumerate(((975.0, -4490.0), (1105.0, -4480.0), (1025.0, -4715.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 250:
                try_prop(scene, furniture_de.add_stvo_bollard, x, z, rects, occupied,
                         margin=1.2, pad=0.7, foot_r=0.30, yaw=float(i * 42), style="drop_post")
        try_prop(scene, furniture_de.add_deutsche_post_box, 985.0, -4535.0, rects, occupied,
                 margin=1.6, pad=0.8, foot_r=0.50, yaw=60.0)
        try_prop(scene, furniture_de.add_glass_recycling_bank, 1005.0, -4630.0, rects, occupied,
                 margin=2.2, pad=1.3, foot_r=0.90, yaw=20.0)''')
rep('''        hedges = [
            ([(950.0, -4660.0), (964.0, -4654.0)], 1.15, 56, "privet_trimmed"),
            ([(1010.0, -4680.0), (1024.0, -4674.0)], 1.15, 57, "privet_trimmed"),
            ([(1080.0, -4540.0), (1094.0, -4534.0)], 1.10, 58, "privet_trimmed"),
            ([(1180.0, -4500.0), (1194.0, -4494.0)], 1.15, 59, "privet_trimmed"),
        ]''',
    '''        hedges = [
            ([(950.0, -4660.0), (964.0, -4654.0)], 1.15, 56, "privet_trimmed"),
            ([(1010.0, -4680.0), (1024.0, -4674.0)], 1.15, 57, "privet_trimmed"),
            ([(1080.0, -4540.0), (1094.0, -4534.0)], 1.10, 58, "privet_trimmed"),
            ([(1180.0, -4500.0), (1194.0, -4494.0)], 1.15, 59, "privet_trimmed"),
            ([(900.0, -4410.0), (916.0, -4404.0)], 1.15, 92, "privet_trimmed"),
            ([(1040.0, -4450.0), (1056.0, -4444.0)], 1.10, 93, "privet_trimmed"),
            ([(1120.0, -4630.0), (1138.0, -4624.0)], 1.35, 94, "wild_shrub_slope"),
            ([(940.0, -4600.0), (956.0, -4594.0)], 1.15, 95, "privet_trimmed"),
            ([(1145.0, -4705.0), (1162.0, -4699.0)], 1.35, 96, "wild_shrub_slope"),
        ]''')
rep('''        safe_lamp_row(scene, [(1190.0, -4750.0), (1120.0, -4680.0), (1010.0, -4620.0)],
                      rects, occupied, spacing=28.0, height=7.4, max_new=6)''',
    '''        safe_lamp_row(scene, [(1190.0, -4750.0), (1120.0, -4680.0), (1010.0, -4620.0)],
                      rects, occupied, spacing=24.0, height=7.4, max_new=9)''')

# B7S extra signs / hedges / benches
rep('''        for (x, z, yw, code) in ((1752.0, -5620.0, 90.0, "Z215"), (1965.5, -5383.5, 180.0, "Z215"),
                                 (2051.0, -5308.0, 130.0, "Z350"), (1878.0, -5420.0, 200.0, "Z286"),
                                 (1830.0, -5500.0, 130.0, "Z274-30")):
            add_stvo_sign_safe(scene, x, z, yw, rects=rects, code=code)
        hedges = [
            ([(1732.0, -5640.0), (1744.0, -5634.0)], 1.10, 73, "privet_trimmed"),
            ([(1968.0, -5326.0), (1980.0, -5320.0)], 1.15, 74, "privet_trimmed"),
            ([(1900.0, -5560.0), (1920.0, -5552.0)], 1.35, 75, "wild_shrub_slope"),
            ([(1730.0, -5480.0), (1748.0, -5474.0)], 1.40, 76, "wild_shrub_slope"),
        ]''',
    '''        for (x, z, yw, code) in ((1752.0, -5620.0, 90.0, "Z215"), (1965.5, -5383.5, 180.0, "Z215"),
                                 (2051.0, -5308.0, 130.0, "Z350"), (1878.0, -5420.0, 200.0, "Z286"),
                                 (1830.0, -5500.0, 130.0, "Z274-30"), (1902.0, -5392.0, 170.0, "Z274-30"),
                                 (1926.0, -5432.0, 190.0, "Z205"), (1688.0, -5466.0, 150.0, "Z350"),
                                 (1796.0, -5412.0, 110.0, "Z215"), (2012.0, -5338.0, 160.0, "Z350")):
            add_stvo_sign_safe(scene, x, z, yw, rects=rects, code=code)
        hedges = [
            ([(1732.0, -5640.0), (1744.0, -5634.0)], 1.10, 73, "privet_trimmed"),
            ([(1968.0, -5326.0), (1980.0, -5320.0)], 1.15, 74, "privet_trimmed"),
            ([(1900.0, -5560.0), (1920.0, -5552.0)], 1.35, 75, "wild_shrub_slope"),
            ([(1730.0, -5480.0), (1748.0, -5474.0)], 1.40, 76, "wild_shrub_slope"),
            ([(1845.0, -5455.0), (1864.0, -5449.0)], 1.35, 97, "wild_shrub_slope"),
            ([(1922.0, -5352.0), (1940.0, -5346.0)], 1.15, 98, "privet_trimmed"),
            ([(1696.0, -5518.0), (1714.0, -5512.0)], 1.35, 99, "wild_shrub_slope"),
            ([(1978.0, -5410.0), (1994.0, -5404.0)], 1.40, 100, "wild_shrub_slope"),
            ([(1788.0, -5608.0), (1806.0, -5602.0)], 1.10, 101, "privet_trimmed"),
        ]
        for (px_, pz_, pyw_) in ((1892.0, -5445.0, 180.0), (1780.0, -5625.0, 20.0), (1936.0, -5400.0, 140.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 300:
                add_wood_bench(scene, px_, pz_, pyw_, rects, occupied)
        try_prop(scene, furniture_de.add_deutsche_post_box, 1958.0, -5408.0, rects, occupied,
                 margin=1.8, pad=0.8, foot_r=0.50, yaw=160.0)
        try_prop(scene, furniture_de.add_parking_meter_de, 1972.0, -5390.0, rects, occupied,
                 margin=1.8, pad=0.8, foot_r=0.45, yaw=160.0)''')
rep('''        safe_lamp_row(scene, [(1758.0, -5610.0), (1790.0, -5550.0), (1830.0, -5480.0), (1880.0, -5400.0),
                              (1940.0, -5360.0)], rects, occupied, spacing=30.0, height=7.4, max_new=8)''',
    '''        safe_lamp_row(scene, [(1758.0, -5610.0), (1790.0, -5550.0), (1830.0, -5480.0), (1880.0, -5400.0),
                              (1940.0, -5360.0)], rects, occupied, spacing=24.0, height=7.4, max_new=11)''')

# B4 extra planters + bench + post box
rep('''        for i, (x, z) in enumerate(((598.0, -4608.0), (676.0, -4438.0), (810.0, -4558.0),
                                    (570.0, -4815.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_prop(scene, furniture_de.add_hex_concrete_planter, x, z, rects, occupied,
                         margin=1.4, pad=1.0, foot_r=0.90, yaw=25.0 * i, with_shrub=True, seed=40 + i)''',
    '''        for i, (x, z) in enumerate(((598.0, -4608.0), (676.0, -4438.0), (810.0, -4558.0),
                                    (570.0, -4815.0), (640.0, -4580.0), (700.0, -4660.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_prop(scene, furniture_de.add_hex_concrete_planter, x, z, rects, occupied,
                         margin=1.4, pad=1.0, foot_r=0.90, yaw=25.0 * i, with_shrub=True, seed=40 + i)
        try_prop(scene, furniture_de.add_deutsche_post_box, 626.0, -4600.0, rects, occupied,
                 margin=1.6, pad=0.8, foot_r=0.50, yaw=60.0)
        for (px_, pz_, pyw_) in ((655.0, -4500.0, 190.0), (610.0, -4660.0, 100.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 300:
                add_wood_bench(scene, px_, pz_, pyw_, rects, occupied)''')

# ---------------------------------------------------------------------------
# 8. B12 Dönche east: more garden/bed/deck richness + extra hedge clusters + more benches
# ---------------------------------------------------------------------------
rep('''    # 1) 4 raised teaching-garden beds + 2 beehive stands + tool lean-to around Freilandlabor
    for _ in range(4):''',
    '''    # 1) Cycle 7: 6 raised teaching-garden beds + 3 beehives + tool lean-to around Freilandlabor
    for _ in range(6):''')
rep('''    for _ in range(2):
        sp = _pick_clear_spot(scene, grid_a, 0.62, 0.62, rects, occupied, pad=0.55, max_dy=0.40)''',
    '''    for _ in range(3):
        sp = _pick_clear_spot(scene, grid_a, 0.62, 0.62, rects, occupied, pad=0.55, max_dy=0.40)''')
rep('''    nb = 0
    for (bx, bz, byw) in grid_b[:80]:
        if nb >= 4:
            break''',
    '''    nb = 0
    for (bx, bz, byw) in grid_b[:120]:
        if nb >= 6:
            break''')
rep('''    nt = 0
    for (bx, bz, byw) in grid_b[:120]:
        if nt >= 2:
            break''',
    '''    nt = 0
    for (bx, bz, byw) in grid_b[:160]:
        if nt >= 3:
            break''')
rep('''    for (bx, bz, byw) in grid_b[20:90]:
        if nh >= 2:
            break''',
    '''    for (bx, bz, byw) in grid_b[20:110]:
        if nh >= 3:
            break''')
rep('''    for (bx, bz, byw) in grid_b[60:140]:
        if nw >= 4:
            break''',
    '''    for (bx, bz, byw) in grid_b[60:180]:
        if nw >= 6:
            break''')

# ---------------------------------------------------------------------------
# 9. Exporter safety margin: soft cap 2.08 MiB (instead of 2.151) so max GLB trims comfortably
# ---------------------------------------------------------------------------
rep('''            if size_m > 2.151 and li < len(ladder) - 1:''',
    '''            if size_m > 2.085 and li < len(ladder) - 1:''')
rep('''                print(f"  [build] {os.path.basename(out_glb)} at {size_m:.3f} MiB > 2.15 soft cap -> next rung", flush=True)''',
    '''                print(f"  [build] {os.path.basename(out_glb)} at {size_m:.3f} MiB > 2.085 soft cap -> next rung", flush=True)''')

open(P, "w", encoding="utf-8").write(src)
print(f"Patched C7 OK: {orig_len} -> {len(src)} (+{len(src)-orig_len})")
