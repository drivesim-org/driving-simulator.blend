# -*- coding: utf-8 -*-
"""Apply Cycle 5 upgrades to build_ks_068.py."""
import re, shutil, sys
P = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-068/build/build_ks_068.py"
import os as _os
if not _os.path.exists(P + ".c5_backup"):
    shutil.copy2(P, P + ".c5_backup")
src = open(P, "r", encoding="utf-8").read()
orig_len = len(src)

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"expected {count} got {n} for: {old[:90]!r}"
    src = src.replace(old, new)

# ---------------------------------------------------------------------------
# 0. Docstring + tree targets
# ---------------------------------------------------------------------------
rep('"""KS-068 Brasselsberg / Druseltal / LFS / Dönche - Cycle 4 builder (12 sub-block GLBs).',
    '"""KS-068 Brasselsberg / Druseltal / LFS / Dönche - Cycle 5 builder (12 sub-block GLBs, <=2.16 MiB).')
rep('''        "trees_target": 48,
    },
    "ks068_nw_brasselsberg_ridge": {''',
    '''        "trees_target": 65,
    },
    "ks068_nw_brasselsberg_ridge": {''')
rep('''        "trees_target": 82,
    },
    "ks068_ce_stiftsheim_w": {''',
    '''        "trees_target": 105,
    },
    "ks068_ce_stiftsheim_w": {''')
rep('''        "trees_target": 70,
    },
    "ks068_ne_lfs_west": {''',
    '''        "trees_target": 90,
    },
    "ks068_ne_lfs_west": {''')
rep('''        "trees_target": 110,
    },
}''',
    '''        "trees_target": 160,
    },
}''')

# ---------------------------------------------------------------------------
# 1. add_oriented_bar: skip hidden bottom face on thin bars (saves tris globally)
# ---------------------------------------------------------------------------
rep('''    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    scene.mesh.add_quad_auto_uv(lb[0], lb[1], lb[2], lb[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)''',
    '''    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    if dz > 0.30:
        scene.mesh.add_quad_auto_uv(lb[0], lb[1], lb[2], lb[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)''')

# ---------------------------------------------------------------------------
# 2. emit_windows_on_b: optional skip_l1_eis (mezzanine ribbon replaces 1st floor)
# ---------------------------------------------------------------------------
rep('''def emit_windows_on_b(scene, b, fp, max_w, frame_mat, is_apt=False, is_garage=False, min_wh=0.8,
                      reserved=None, shutters=False, shutter_mat="ShutterGreenDE", sill=False,
                      extra_bays=False, skip_ground_eis=None):''',
    '''def emit_windows_on_b(scene, b, fp, max_w, frame_mat, is_apt=False, is_garage=False, min_wh=0.8,
                      reserved=None, shutters=False, shutter_mat="ShutterGreenDE", sill=False,
                      extra_bays=False, skip_ground_eis=None, skip_l1_eis=None):''')
rep('''            if fl == 0 and skip_ground_eis and ei in skip_ground_eis:
                continue''',
    '''            if fl == 0 and skip_ground_eis and ei in skip_ground_eis:
                continue
            if fl == 1 and skip_l1_eis and ei in skip_l1_eis:
                continue''')

# ---------------------------------------------------------------------------
# 3. emit_shopfront: podium 2-storey retail mode + rooftop sign
# ---------------------------------------------------------------------------
rep('def emit_shopfront(scene, b, ei, sign_text, awning_style=None, ground_h=3.35, margin=None, bold=False):',
    'def emit_shopfront(scene, b, ei, sign_text, awning_style=None, ground_h=3.35, margin=None, bold=False, podium=False):')
rep('''    if margin is None:
        margin = min(0.60 if bold else 0.85, max(0.34 if bold else 0.42, L * (0.055 if bold else 0.08)))
    if L < 3.4 or gh < 1.95:
        return False''',
    '''    if margin is None:
        margin = 0.42 if podium else min(0.60 if bold else 0.85, max(0.34 if bold else 0.42, L * (0.055 if bold else 0.08)))
    if L < 3.4 or gh < 1.95:
        return False''')
rep('''    # vertical aluminium mullions
    n_m = max(2, int(round((u1 - u0) / (1.45 if bold else 1.85))))''',
    '''    # vertical aluminium mullions
    n_m = max(2, int(round((u1 - u0) / (1.35 if podium else (1.45 if bold else 1.85)))))''')
rep('''    fy0 = ub + gh - (0.82 if bold else 0.64)
    fy1 = ub + gh - 0.05
    emit_face_box(scene, fr, u0 - 0.12, u1 + 0.12, fy0 - 0.04, fy1 + 0.04, 0.0, 0.105, "ShopFasciaDarkDE")
    if sign_text:
        try:
            key = scene.mat_bank.make_shop_sign_tex(str(sign_text)[:24], bg_rgb=(24, 30, 38), fg_rgb=(244, 242, 234))
            sw_tot = min((u1 - u0) - 0.24, 7.4 if bold else 5.8)
            sh_tot = min(fy1 - fy0 - 0.06, 0.76 if bold else 0.60)
            if sw_tot > 1.2:
                um = 0.5 * (u0 + u1)
                ym = 0.5 * (fy0 + fy1)
                emit_panel(scene, fr, um - sw_tot * 0.5, um + sw_tot * 0.5, ym - sh_tot * 0.5, ym + sh_tot * 0.5,
                           0.126, key)
            stats_holder = None
        except Exception as e:
            print("  [shop sign err]", e, flush=True)''',
    '''    fy0 = ub + gh - (0.96 if podium else (0.82 if bold else 0.64))
    fy1 = ub + gh - 0.05
    emit_face_box(scene, fr, u0 - 0.12, u1 + 0.12, fy0 - 0.04, fy1 + 0.04, 0.0, 0.105, "ShopFasciaDarkDE")
    sign_key = None
    if sign_text:
        try:
            key = scene.mat_bank.make_shop_sign_tex(str(sign_text)[:24], bg_rgb=(24, 30, 38), fg_rgb=(244, 242, 234))
            sign_key = key
            sw_tot = min((u1 - u0) - 0.24, 9.0 if podium else (7.4 if bold else 5.8))
            sh_tot = min(fy1 - fy0 - 0.06, 0.84 if podium else (0.76 if bold else 0.60))
            if sw_tot > 1.2:
                um = 0.5 * (u0 + u1)
                ym = 0.5 * (fy0 + fy1)
                emit_panel(scene, fr, um - sw_tot * 0.5, um + sw_tot * 0.5, ym - sh_tot * 0.5, ym + sh_tot * 0.5,
                           0.126, key)
        except Exception as e:
            print("  [shop sign err]", e, flush=True)''')
rep('''            add_oriented_bar(scene, bx, ub + gh - 0.10, bz, ang_b, 0.86, 0.055, 0.62, "ShopFasciaDarkDE")
            add_oriented_bar(scene, bx, ub + gh - 0.10, bz, ang_b, 0.72, 0.075, 0.46, "KurhessBlueDE")
            add_oriented_bar(scene, bx, ub + gh - 0.10, bz, ang_b, 0.52, 0.09, 0.24, "FireBayWhiteDE")''',
    '''            bs = 1.22 if podium else 1.0
            add_oriented_bar(scene, bx, ub + gh - 0.10, bz, ang_b, 0.86 * bs, 0.060, 0.62 * bs, "ShopFasciaDarkDE")
            add_oriented_bar(scene, bx, ub + gh - 0.10, bz, ang_b, 0.72 * bs, 0.080, 0.46 * bs, "KurhessBlueDE")
            add_oriented_bar(scene, bx, ub + gh - 0.10, bz, ang_b, 0.52 * bs, 0.095, 0.24 * bs, "FireBayWhiteDE")''')
rep('''        aw_h = 0.42 if bold else 0.34
        depth = 1.22 if bold else 0.92''',
    '''        aw_h = 0.46 if podium else (0.42 if bold else 0.34)
        depth = 1.34 if podium else (1.22 if bold else 0.92)''')
rep('''    return True


def add_bay_window(scene, b, ei, uc, floors=(1, 2), width=1.62, depth=0.62,''',
    '''    # ---- Cycle 5: true two-storey retail podium articulation ----
    if podium:
        # projecting concrete cornice over shopfront line + podium-end pilasters
        emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, ub + gh - 0.02, ub + gh + 0.15, 0.0, 0.25, "ConcreteLightDE")
        yp0 = ub + gh + 0.15
        yp1 = min(yp0 + 2.50, b.eave_y - 0.25)
        if yp1 - yp0 >= 1.20:
            # mezzanine glazing ribbon with dark surround, mullions, sill & transom
            emit_face_box(scene, fr, u0 - 0.09, u1 + 0.09, yp0 + 0.24, yp1 - 0.08, 0.0, 0.045, "ShopFasciaDarkDE")
            emit_panel(scene, fr, u0, u1, yp0 + 0.44, yp1 - 0.24, 0.070, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
            nm2 = max(2, int(round((u1 - u0) / 1.42)))
            for k in range(1, nm2):
                um2 = u0 + (u1 - u0) * k / nm2
                emit_face_box(scene, fr, um2 - 0.042, um2 + 0.042, yp0 + 0.40, yp1 - 0.18, 0.0, 0.102, "DarkMetalFrameDE")
            emit_panel(scene, fr, u0 - 0.05, u1 + 0.05, yp0 + 0.24, yp0 + 0.44, 0.118, "ConcreteLightDE")
            emit_face_box(scene, fr, u0, u1, yp1 - 0.28, yp1 - 0.20, 0.0, 0.096, "DarkMetalFrameDE")
            # second-storey podium fascia band + brand sign
            emit_face_box(scene, fr, u0 - 0.14, u1 + 0.14, yp1 - 0.08, yp1 + 0.34, 0.0, 0.135, "ShopFasciaDarkDE")
            if sign_key:
                sw2 = min((u1 - u0) - 0.24, 8.6)
                if sw2 > 1.6:
                    um2 = 0.5 * (u0 + u1)
                    ym2 = yp1 + 0.13
                    emit_panel(scene, fr, um2 - sw2 * 0.5, um2 + sw2 * 0.5, ym2 - 0.17, ym2 + 0.17, 0.158, sign_key)
        # podium-end masonry pilasters
        for (up0, up1) in ((0.02, 0.36), (L - 0.36, L - 0.02)):
            emit_face_box(scene, fr, up0, up1, ub - 0.06, max(yp1 + 0.26, ub + gh + 0.22), 0.0, 0.155, "ConcreteLightDE")
        # rooftop retail sign frame on flat-roof podiums (visible in panorama views)
        if sign_key and b.roof == "flat" and L >= 8.0 and (b.eave_y - yp1) >= 0.9:
            s0 = max(u0 + 0.6, 0.9)
            s1 = min(u1 - 0.6, L - 0.9)
            if s1 - s0 >= 3.2:
                ys = b.eave_y + 1.30
                emit_face_box(scene, fr, s0 - 0.10, s1 + 0.10, ys - 0.56, ys + 0.56, 0.02, 0.10, "ShopFasciaDarkDE")
                sw3 = min((s1 - s0) - 0.20, 7.0)
                um3 = 0.5 * (s0 + s1)
                emit_panel(scene, fr, um3 - sw3 * 0.5, um3 + sw3 * 0.5, ys - 0.40, ys + 0.40, 0.128, sign_key)
                for us in (s0 + 0.25, s1 - 0.25):
                    emit_face_box(scene, fr, us - 0.07, us + 0.07, b.eave_y - 0.35, ys + 0.50, 0.03, 0.11, "DarkMetalFrameDE")
                # small floodlight bar under sign
                emit_face_box(scene, fr, um3 - min(1.6, sw3 * 0.3), um3 + min(1.6, sw3 * 0.3), ys - 0.74, ys - 0.68, 0.05, 0.22, "DarkMetalFrameDE")
    return True


def add_bay_window(scene, b, ei, uc, floors=(1, 2), width=1.62, depth=0.62,''')

# ---------------------------------------------------------------------------
# 4. build_special_building: podium handling + villa_trim
# ---------------------------------------------------------------------------
rep('''    btype = str(bld.get("building_type") or "house").lower()
    area = float(bld.get("area_m2") or 0.0)
    th = float(target_h) if target_h else estimate_target_h(bld, btype, area)
    nm = str(bld.get("name") or "")
    pref = name_prefix or f"{key}_{idx:03d}"
    details = details or {}''',
    '''    btype = str(bld.get("building_type") or "house").lower()
    area = float(bld.get("area_m2") or 0.0)
    th = float(target_h) if target_h else estimate_target_h(bld, btype, area)
    nm = str(bld.get("name") or "")
    pref = name_prefix or f"{key}_{idx:03d}"
    details = details or {}
    podium_b = bool(details.get("podium")) or (str(bld.get("id", "")) in PODIUM_SHOP_IDS)''')
rep('''        rm = roof_mode or ("hip" if len(rects) > 1 else "gable")
        wm = wall_mat or choose_wall(idx + ri, bld)
        rmat = roof_mat_choice or roof_material(idx + ri, bld, rm == "flat")
        lens = [math.hypot(fp[(i + 1) % 4][0] - fp[i][0], fp[(i + 1) % 4][1] - fp[i][1]) for i in range(4)]
        short_span = min(lens[0], lens[1])
        fh0 = floor_h or (3.05 if rm == "flat" else 2.95)''',
    '''        rm = roof_mode or ("hip" if len(rects) > 1 else "gable")
        wm = wall_mat or choose_wall(idx + ri, bld)
        if podium_b and not hero:
            rm = "flat"
            th = max(th, 8.8)
        rmat = roof_mat_choice or roof_material(idx + ri, bld, rm == "flat")
        lens = [math.hypot(fp[(i + 1) % 4][0] - fp[i][0], fp[(i + 1) % 4][1] - fp[i][1]) for i in range(4)]
        short_span = min(lens[0], lens[1])
        fh0 = floor_h or (3.30 if (rm == "flat" and podium_b) else (3.05 if rm == "flat" else 2.95))''')
rep('''        wc = emit_windows_on_b(
            scene, b, fp, max_w_per_rect, fmat, is_apt=is_apt, reserved=reserved,
            shutters=bool(details.get("shutters")),
            shutter_mat=details.get("shutter_mat", "ShutterGreenDE"),
            sill=bool(details.get("sills", True)),
            extra_bays=bool(details.get("extra_bays", is_apt)),
            skip_ground_eis={shop_ei} if shop_ei is not None else None,
        )
        # Doors
        if details.get("doors", True) and (shop_ei is None or ent_ei != shop_ei):
            emit_door_on_face(scene, b, ent_ei, ent_uc, w=details.get("door_w", 1.15), h=details.get("door_h", 2.25))
        if shop_spec and shop_ei is not None:
            emit_shopfront(scene, b, shop_ei, shop_spec[0], awning_style=shop_spec[1],
                           ground_h=shop_spec[2] if len(shop_spec) > 2 else 3.35, bold=True)''',
    '''        wc = emit_windows_on_b(
            scene, b, fp, max_w_per_rect, fmat, is_apt=is_apt, reserved=reserved,
            shutters=bool(details.get("shutters")),
            shutter_mat=details.get("shutter_mat", "ShutterGreenDE"),
            sill=bool(details.get("sills", True)),
            extra_bays=bool(details.get("extra_bays", is_apt)),
            skip_ground_eis={shop_ei} if shop_ei is not None else None,
            skip_l1_eis={shop_ei} if (shop_ei is not None and podium_b) else None,
        )
        # Doors
        if details.get("doors", True) and (shop_ei is None or ent_ei != shop_ei):
            emit_door_on_face(scene, b, ent_ei, ent_uc, w=details.get("door_w", 1.15), h=details.get("door_h", 2.25))
        if shop_spec and shop_ei is not None:
            emit_shopfront(scene, b, shop_ei, shop_spec[0], awning_style=shop_spec[1],
                           ground_h=shop_spec[2] if len(shop_spec) > 2 else 3.35, bold=True, podium=podium_b)''')
rep('''        if rm == "flat" and abs(poly_signed_area(fp)) >= 150.0:
            add_hvac(scene, b, fp, idx + ri)

        stats["built"] += 1''',
    '''        if rm == "flat" and abs(poly_signed_area(fp)) >= 150.0:
            add_hvac(scene, b, fp, idx + ri)
        if (details.get("villa_trim") or podium_b) and rm in ("gable", "hip") and ri == 0:
            add_villa_facade_variation(scene, b, fp, idx, rm, rmat, wm, abs(poly_signed_area(fp)), 2, fmat)

        stats["built"] += 1''')

# ---------------------------------------------------------------------------
# 5. build_generic_building: podium forcing, skip_l1, villa variation, podium flag in det
# ---------------------------------------------------------------------------
rep('''    if btype == "hotel" or btype == "commercial" or btype == "retail":
        pass
    # Large/complex footprints: multi-wing BSP decomposition''',
    '''    podium_bld = str(bld.get("id", "")) in PODIUM_SHOP_IDS
    # Large/complex footprints: multi-wing BSP decomposition''')
rep('''            "entrance_canopy": (btype == "hotel" or (rm_mode == "flat" and area >= 450)),
            "balconies": (is_apt_l and area >= 300 and not lean_ and scene.mesh.triangle_count() < rlim_),
            "extra_bays": (not lean_),
        }''',
    '''            "entrance_canopy": (btype == "hotel" or (rm_mode == "flat" and area >= 450)),
            "balconies": (is_apt_l and area >= 300 and not lean_ and scene.mesh.triangle_count() < rlim_),
            "extra_bays": (not lean_),
            "podium": podium_bld,
        }''')
rep('''    roof_mat = roof_material(idx, bld, roof == "flat")
    try:
        b = scene.add_building(''',
    '''    if podium_bld and not is_garage:
        roof = "flat"
        floor_h = 3.30
        th = max(th, 8.8)
        floors = max(2, min(4, int(round((th - 0.70 - 0.45) / floor_h))))
    roof_mat = roof_material(idx, bld, roof == "flat")
    try:
        b = scene.add_building(''')
rep('''        wcount = emit_windows_on_b(
            scene, b, fp, max_w, fmat, is_apt=is_apt, reserved=reserved,
            shutters=want_shutters, shutter_mat=shutter_mat, sill=want_sill,
            extra_bays=(is_apt and not rlean), skip_ground_eis={shop_ei} if shop_ei is not None else None,
        )''',
    '''        wcount = emit_windows_on_b(
            scene, b, fp, max_w, fmat, is_apt=is_apt, reserved=reserved,
            shutters=want_shutters, shutter_mat=shutter_mat, sill=want_sill,
            extra_bays=(is_apt and not rlean), skip_ground_eis={shop_ei} if shop_ei is not None else None,
            skip_l1_eis={shop_ei} if (shop_ei is not None and podium_bld) else None,
        )''')
rep('''        if shop_spec and shop_ei is not None:
            emit_shopfront(scene, b, shop_ei, shop_spec[0], awning_style=shop_spec[1],
                           ground_h=shop_spec[2] if len(shop_spec) > 2 else 3.35, bold=True)''',
    '''        if shop_spec and shop_ei is not None:
            emit_shopfront(scene, b, shop_ei, shop_spec[0], awning_style=shop_spec[1],
                           ground_h=shop_spec[2] if len(shop_spec) > 2 else 3.35, bold=True, podium=podium_bld)''')
rep('''        if (not is_garage) and (not rlean) and roof in ("gable", "hip") and area_r >= 140.0 and (idx % (3 if rlev >= 1 else 5) == 0) and scene.mesh.triangle_count() < rlim:
            add_quoins(scene, b, fp, mat="ConcreteLightDE")
    elif roof == "flat" and not is_garage:''',
    '''        if (not is_garage) and (not rlean) and roof in ("gable", "hip") and area_r >= 140.0 and (idx % (3 if rlev >= 1 else 5) == 0) and scene.mesh.triangle_count() < rlim:
            add_quoins(scene, b, fp, mat="ConcreteLightDE")
        # Cycle 5: hillside villa gable half-timbering / attic window / hip ridge vent
        if (not is_garage) and (not rlean) and area_r >= 68.0 and rlev >= 1 and scene.mesh.triangle_count() < rlim:
            if idx % 4 == 0 or (rlev >= 2 and idx % 7 == 3):
                add_villa_facade_variation(scene, b, fp, idx, roof, roof_mat, wall_mat, area_r, rlev, fmat)
        # Cycle 5: timber villa balcony on larger hillside houses (reserved bay)
        if (not is_garage) and (not rlean) and roof in ("gable", "hip") and (not is_apt) and floors >= 2 and area >= 115.0 and idx % 5 == 1 and can_extra and villa_balc_uc is not None and scene.mesh.triangle_count() < rlim:
            add_balcony_stack_safe(scene, b, main_ei, [villa_balc_uc], [1], width=2.05, depth=0.88,
                                   rail_mat="TimberDarkDE" if idx % 2 else "TimberOakDE")
    elif roof == "flat" and not is_garage:''')

# ---------------------------------------------------------------------------
rep('''        is_house_villa = (roof in ("gable", "hip") and area >= 72.0 and not is_apt and floors <= 3)
        if rlean:''',
    '''        is_house_villa = (roof in ("gable", "hip") and area >= 72.0 and not is_apt and floors <= 3)
        villa_balc_uc = None
        if (not rlean) and roof in ("gable", "hip") and (not is_apt) and floors >= 2 and area >= 115.0 and idx % 5 == 1 and can_extra:
            Lbal = b.faces[str(main_ei)]["L"]
            if Lbal >= 6.2:
                uc_vb = max(1.55, min(Lbal - 1.55, Lbal * (0.34 if idx % 2 else 0.66)))
                villa_balc_uc = uc_vb
                reserved[main_ei].append((uc_vb - 1.08, uc_vb + 1.08))
        if rlean:''')

# 6. hero villa trim flags
# ---------------------------------------------------------------------------
rep('''                     entrance_canopy=True, canopy_w=2.6, canopy_d=1.2,
                     bay=(0.36, (1, 2), 0.64)),''',
    '''                     entrance_canopy=True, canopy_w=2.6, canopy_d=1.2, villa_trim=True,
                     bay=(0.36, (1, 2), 0.64)),''')
rep('''                         entrance_canopy=True, canopy_w=2.8, canopy_d=1.3,
                         bay=(0.30, (1, 2), 0.66)),''',
    '''                         entrance_canopy=True, canopy_w=2.8, canopy_d=1.3, villa_trim=True,
                         bay=(0.30, (1, 2), 0.66)),''')
rep('''                         entrance_canopy=True, canopy_w=3.0, canopy_d=1.35,
                         bay=(0.68, (2,), 0.66),''',
    '''                         entrance_canopy=True, canopy_w=3.0, canopy_d=1.35, villa_trim=True,
                         bay=(0.68, (2,), 0.66),''')

# ---------------------------------------------------------------------------
# 7. PODIUM_SHOP_IDS + CURBSIDE_SEEDS / limits
# ---------------------------------------------------------------------------
rep('''# Populated by main() from the GT OSM dataset (streets / parking polygons)''',
    '''PODIUM_SHOP_IDS = {
    # Druseltal / Im Druseltal arterial 2-storey retail podiums
    "way/166622239", "way/193927933", "way/193927941", "way/193855846", "way/193856273",
    "way/369279087", "way/193927931", "way/193927938", "way/193927939", "way/193927947",
    "way/305742841", "way/319295417", "way/363529837", "way/193601372", "way/1217177844",
    "way/193601379", "way/193601382", "way/369248642", "way/369248650", "way/369248649",
    "way/369249199", "way/369249198", "way/369252082", "way/369252083", "way/349148913",
    "way/369252076", "way/192461301", "way/369247843",
    # Brasselsberg village retail podiums
    "way/184499804", "way/160462964", "way/184499807", "way/184499770",
    "way/234584123", "way/234584129", "way/230271854",
}

CURBSIDE_LIMITS = {
    "ks068_sw_hub_augustinum": 4, "ks068_sw_luisenhaus_n": 5, "ks068_sw_luisenhaus_s": 6,
    "ks068_nw_brasselsberg_ridge": 5, "ks068_nw_village_west": 4, "ks068_nw_village_east": 6,
    "ks068_ce_stiftsheim_w": 5, "ks068_ce_stiftsheim_e": 6, "ks068_e_valley_n": 4,
    "ks068_e_valley_s": 6, "ks068_ne_lfs_west": 3, "ks068_ne_doenche_east": 4,
}

# Populated by main() from the GT OSM dataset (streets / parking polygons)''')

# replace CURBSIDE_SEEDS dict entirely
m = re.search(r"^CURBSIDE_SEEDS = \{.*?\n\}\n", src, re.S | re.M)
assert m, "CURBSIDE_SEEDS not found"
new_seeds = '''CURBSIDE_SEEDS = {
    "ks068_sw_hub_augustinum": [
        (901.22, -5147.24, 153.6), (899.61, -5135.79, 153.6), (889.51, -5141.43, 153.6),
        (888.34, -5129.96, 149.2), (877.62, -5134.33, 144.8), (866.81, -5126.70, 144.8),
    ],
    "ks068_sw_luisenhaus_n": [
        (1072.52, -5583.31, -66.9), (1065.42, -5596.15, -86.8), (1064.49, -5511.04, 24.2),
        (1071.46, -5502.44, 75.7), (1235.62, -5572.40, -121.3), (923.79, -5405.92, 33.7),
        (1092.42, -5484.27, -10.6), (1090.60, -5494.06, -10.6),
    ],
    "ks068_sw_luisenhaus_s": [
        (1058.87, -5298.96, -5.0), (1045.11, -5289.84, 100.8), (1055.57, -5287.84, 100.8),
        (1043.58, -5278.33, 103.9), (1053.06, -5275.98, 103.9), (1039.94, -5265.31, 108.1),
        (1049.00, -5262.33, 108.1), (1036.27, -5255.35, 110.2), (1045.23, -5252.05, 110.2),
        (1031.47, -5244.95, 118.4), (1039.85, -5240.40, 118.4), (1023.12, -5231.18, 123.2),
        (1031.10, -5225.96, 123.2), (1016.98, -5223.00, 129.9), (1024.30, -5216.88, 129.9),
        (1009.36, -5213.88, 129.9),
    ],
    "ks068_nw_brasselsberg_ridge": [
        (1031.16, -5105.55, 155.2), (1019.04, -5100.21, 155.2), (1022.64, -5092.40, 155.2),
        (1007.02, -5094.67, 155.2), (1010.62, -5086.86, 155.2), (976.96, -5080.80, 155.2),
        (968.53, -5067.45, 155.2), (958.71, -5072.12, 150.5), (948.22, -5065.15, 145.3),
        (938.16, -5058.19, 145.3), (920.47, -5038.25, 127.0), (914.36, -5025.53, 103.9),
        (992.94, -4973.07, -5.2),
    ],
    "ks068_nw_village_west": [
        (582.51, -4607.92, 69.9), (587.06, -4595.48, 69.9), (582.44, -4579.68, 69.9),
        (591.61, -4583.03, 69.9), (586.16, -4566.93, 69.9), (619.88, -4795.94, 140.9),
        (608.47, -4788.32, 140.7), (594.72, -4788.07, 134.1), (601.42, -4781.56, 134.1),
        (592.00, -4771.85, 134.1), (576.81, -4767.72, 122.4), (584.70, -4762.72, 122.4),
        (570.42, -4757.64, 122.4), (578.31, -4752.64, 122.4), (563.91, -4747.04, 115.9),
        (572.39, -4742.93, 115.9),
    ],
    "ks068_nw_village_east": [
        (943.50, -4422.90, 75.7), (934.96, -4362.20, 91.2), (1098.25, -4417.60, -167.5),
        (1090.05, -4411.80, -167.5), (1085.07, -4420.52, -167.5), (1076.86, -4414.72, -167.5),
        (1071.88, -4423.45, -167.5), (1063.67, -4417.65, -167.5), (1058.69, -4426.37, -167.5),
        (1110.74, -4355.24, -79.3), (1104.70, -4363.33, -79.3),
    ],
    "ks068_ce_stiftsheim_w": [
        (1276.72, -5641.63, -109.7), (1321.51, -5449.42, -107.9), (1291.18, -5497.42, -126.5),
        (1256.71, -5554.13, -118.9), (1313.35, -5392.91, -81.8), (1322.54, -5327.65, -92.1),
        (1314.28, -5333.82, -92.1), (1322.35, -5340.60, -92.1), (1313.80, -5346.76, -92.1),
        (1321.87, -5353.54, -92.1), (1313.31, -5359.69, -92.1),
    ],
    "ks068_ce_stiftsheim_e": [
        (1573.57, -5542.66, 15.6), (1514.03, -5363.29, 87.7), (1514.56, -5349.92, 87.7),
        (1522.57, -5350.24, 87.7), (1515.09, -5336.55, 87.7), (1523.10, -5336.87, 87.7),
        (1498.05, -5583.31, 87.6), (1498.56, -5571.23, 87.6),
    ],
    "ks068_e_valley_n": [
        (1747.61, -5644.68, 65.5), (1654.94, -5524.59, -88.6), (1655.09, -5610.53, -91.1),
        (1665.49, -5638.17, -92.2), (1653.99, -5644.70, -92.2), (1739.85, -5561.18, 89.3),
        (1748.24, -5554.39, 89.3), (1740.00, -5547.40, 89.3), (1740.24, -5526.68, 89.4),
        (1740.40, -5512.79, 89.4), (1748.72, -5512.89, 89.4), (1748.57, -5499.00, 89.4),
        (1863.28, -5479.09, 51.0), (1882.78, -5469.68, 50.6), (1785.36, -5595.94, 58.7),
    ],
    "ks068_e_valley_s": [
        (1659.89, -5327.40, -86.4), (1645.82, -5341.81, -86.4), (1657.46, -5347.86, -86.4),
        (1646.66, -5355.30, -86.4), (1658.29, -5361.34, -86.4), (1647.49, -5368.78, -86.4),
        (1659.13, -5374.83, -86.4), (1648.33, -5382.27, -86.4), (1660.39, -5395.06, -86.4),
        (1649.17, -5395.75, -86.4), (1650.01, -5409.24, -86.4), (1661.65, -5415.28, -86.4),
    ],
    "ks068_ne_lfs_west": [
        (1320.55, -4888.84, 77.1), (1315.52, -4823.97, 88.0), (1324.42, -4824.28, 88.0),
        (1324.38, -4816.71, 90.3), (1315.78, -4816.75, 90.3),
    ],
    "ks068_ne_doenche_east": [
        (2032.56, -5208.99, 93.3), (2037.40, -5195.45, 113.2), (2028.95, -5195.14, 119.1),
        (2033.16, -5187.80, 124.9), (2021.65, -5187.11, 147.4),
    ],
}
'''
src = src[:m.start()] + new_seeds + src[m.end():]

# ---------------------------------------------------------------------------
# 8. add_curbside_parking_bays: reject bay overlapping emitted sidewalk
# ---------------------------------------------------------------------------
rep('''    n_placed = 0
    for (sx, sz, syaw) in seeds:
        if n_placed >= limit:
            break
        if not inr_rect(sx, sz, rects[0], 3.0):
            continue''',
    '''    n_placed = 0
    sw_pts = stats.get("sw_pts") or []
    for (sx, sz, syaw) in seeds:
        if n_placed >= limit:
            break
        if not inr_rect(sx, sz, rects[0], 3.0):
            continue
        # Cycle 5: never overlap an emitted sidewalk chunk (car bay sits in natural gaps only)
        if sw_pts and any(abs(sx - q[0]) < 4.2 and abs(sz - q[1]) < 4.2 and
                          ((sx - q[0]) ** 2 + (sz - q[1]) ** 2) < 3.55 * 3.55 for q in sw_pts):
            continue''')

# ---------------------------------------------------------------------------
# 9. add_valley_sidewalks: steeper-loop acceptance + record emitted points
# ---------------------------------------------------------------------------

rep('''        if not ok:
            if depth < 3 and m >= 12:
                mid = m // 2
                a = try_emit(chunk[:mid], depth + 1)
                b = try_emit(chunk[mid:], depth + 1)
                return a or b
            return False''',
    '''        if not ok:
            if depth < 4 and m >= 10:
                mid = m // 2
                a = try_emit(chunk[:mid], depth + 1)
                b = try_emit(chunk[mid:], depth + 1)
                return a or b
            return False''')
rep('''        total_m += (m - 1)
        n_chunks += 1
        used_zones.append((mx, mz, (m - 1) * 0.5, nx, nz))
        return True''',
    '''        total_m += (m - 1)
        n_chunks += 1
        used_zones.append((mx, mz, (m - 1) * 0.5, nx, nz))
        sw_pts_acc = stats.setdefault("sw_pts", [])
        for q in chunk:
            sw_pts_acc.append((q[0], q[1]))
        return True''')

# ---------------------------------------------------------------------------
# 10. add_auto_street_lamps: per-block cap
# ---------------------------------------------------------------------------
rep('''def add_auto_street_lamps(scene, key, rects, occupied, fsb_data, budget_left):
    """Add verified flat-ground street lamps along real FSB residential/secondary roads in block."""
    placed = 0
    max_lamps = max(0, min(10, int(budget_left // 120)))''',
    '''def add_auto_street_lamps(scene, key, rects, occupied, fsb_data, budget_left, max_lamps_cap=6):
    """Add verified flat-ground street lamps along real FSB residential/secondary roads in block."""
    placed = 0
    max_lamps = max(0, min(int(max_lamps_cap), int(budget_left // 120)))''')

# ---------------------------------------------------------------------------
# 11. LFS cycle-4 yard: move burn house to road frontage, add burnt wreck,
#     fire-engine training silhouette, ladder bay rack
# ---------------------------------------------------------------------------
rep('''    # ---- 3. Charred burn-house training structure at (1903, -5213) ----
    if tri_ok(1200):
        cx, cz = 1903.0, -5213.0''',
    '''    # ---- 3. Charred burn-house training structure (Cycle 5: road-front at 1915, -5198) ----
    if tri_ok(1200):
        cx, cz = 1915.0, -5198.0''')
rep('''    # ---- 4. Hose / hydrant manifold stations (3x) ----
    stations = [(1850.0, -5172.0, 18.0), (1850.0, -5174.0, -14.0), (1860.0, -5176.0, 6.0)]''',
    '''    # ---- 3b. Cycle 5: charred training car wreck beside the burn house ----
    if tri_ok(320):
        wx_, wz_, wyaw_ = 1908.6, -5198.6, 24.0
        if not _covers_asphalt(scene, wx_, wz_, pad=0.8):
            gyw = float(footprint_min_ground_y(fs, wx_, wz_, footprint_r=1.8))
            aw = math.radians(wyaw_)
            caw, saw = math.cos(aw), math.sin(aw)
            # concrete cribbing blocks + charred chassis/cabin/hood shell
            for sgn in (-1.0, 1.0):
                px = wx_ + caw * sgn * 1.15
                pz = wz_ + saw * sgn * 1.15
                add_lbox(scene, px, pz, aw, 0.0, 0.0, gyw - 0.25, gyw + 0.22, 0.9, 1.35, "ConcreteLightDE")
            add_lbox(scene, wx_, wz_, aw, 0.0, 0.0, gyw + 0.20, gyw + 0.78, 3.75, 1.55, "BurnCharDE")
            add_lbox(scene, wx_, wz_, aw, -0.25, 0.0, gyw + 0.76, gyw + 1.32, 1.95, 1.36, "BurnCharDE")
            add_lbox(scene, wx_, wz_, aw, 1.35, 0.0, gyw + 0.72, gyw + 1.02, 1.05, 1.42, "BurnCharDE")
            # charred steel roof frame + exposed axle beams
            add_lbox(scene, wx_, wz_, aw, -0.25, 0.0, gyw + 1.30, gyw + 1.37, 1.55, 1.10, "BurnSteelDE")
            for sgn in (-1.0, 1.0):
                add_lbox(scene, wx_, wz_, aw, 0.0, sgn * 0.72, gyw + 0.22, gyw + 0.34, 3.2, 0.12, "BurnSteelDE")
            occupied.append((wx_ - 2.2, wx_ + 2.2, wz_ - 2.2, wz_ + 2.2))
            stats["lfs_burnt_wreck"] = True

    # ---- 3c. Cycle 5: fire-engine training silhouette (LF-Trainingsattrappe) on forecourt bay 3 ----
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
                    break
                for bx0, bx1, bz0, bz1 in occupied:
                    if bx0 - 0.15 <= qx <= bx1 + 0.15 and bz0 - 0.15 <= qz <= bz1 + 0.15:
                        v_ok = False
                        break
            if not v_ok:
                break
        if v_ok:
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
            print(f"  [lfs c5] training engine silhouette at ({vx:.1f},{vz:.1f})", flush=True)

    # ---- 3d. Cycle 5: steel ladder-training rack near forecourt east corner ----
    if tri_ok(220):
        lrx, lrz = 1898.0, -5195.5
        if not _covers_asphalt(scene, lrx, lrz, pad=0.8) and not any(
                bx0 - 0.8 <= lrx <= bx1 + 0.8 and bz0 - 0.8 <= lrz <= bz1 + 0.8 for bx0, bx1, bz0, bz1 in occupied):
            gyl = float(footprint_min_ground_y(fs, lrx, lrz, footprint_r=1.6))
            al = math.radians(8.0)
            # A-frame posts & cross beams
            for sgn in (-1.0, 1.0):
                add_lbox(scene, lrx, lrz, al, 0.0, sgn * 1.15, gyl - 0.25, gyl + 2.05, 0.12, 0.12, "GalvSteelDE")
            add_lbox(scene, lrx, lrz, al, 0.0, -1.15, gyl + 1.98, gyl + 2.10, 2.9, 0.10, "GalvSteelDE")
            add_lbox(scene, lrx, lrz, al, 0.0, 1.15, gyl + 1.98, gyl + 2.10, 2.9, 0.10, "GalvSteelDE")
            add_lbox(scene, lrx, lrz, al, 0.0, 0.0, gyl + 0.55, gyl + 0.67, 2.7, 0.10, "GalvSteelDE")
            # 3 leaning silver training ladders
            for k, lz_ in enumerate((-0.62, 0.0, 0.62)):
                add_lbox(scene, lrx, lrz, al, 0.0, lz_, gyl + 0.15, gyl + 2.85, 0.075, 0.075, "SignWhiteDE")
                add_lbox(scene, lrx, lrz, al, 0.34, lz_, gyl + 0.15, gyl + 2.85, 0.075, 0.075, "SignWhiteDE")
                for r_ in range(5):
                    add_lbox(scene, lrx, lrz, al, 0.17, lz_, gyl + 0.55 + r_ * 0.44, gyl + 0.62 + r_ * 0.44, 0.34, 0.055, "GalvSteelDE")
            occupied.append((lrx - 1.6, lrx + 1.6, lrz - 1.5, lrz + 1.5))
            stats["lfs_ladder_rack"] = True

    # ---- 4. Hose / hydrant manifold stations (3x) ----
    stations = [(1850.0, -5172.0, 18.0), (1850.0, -5174.0, -14.0), (1860.0, -5176.0, 6.0)]''')

# ---------------------------------------------------------------------------
# 12. fire station school sign on road-facing north face
# ---------------------------------------------------------------------------
rep('''            add_entrance_canopy(scene, b, 0, 27.0, width=45.0, depth=1.45, y_drop=0.55, mat="DarkMetalFrameDE",
                                fascia_mat="RedSteelDE", with_posts=True)''',
    '''            add_entrance_canopy(scene, b, 0, 27.0, width=45.0, depth=1.45, y_drop=0.55, mat="DarkMetalFrameDE",
                                fascia_mat="RedSteelDE", with_posts=True)
            # Cycle 5: large red/white school identification sign above bays (road-legible)
            try:
                skey = scene.mat_bank.make_shop_sign_tex("LANDESFEUERWEHRSCHULE", bg_rgb=(132, 22, 18), fg_rgb=(248, 244, 236))
                emit_face_box(scene, fr, 21.6, 32.4, b.plinth_top_y + 5.65, b.plinth_top_y + 7.92, 0.0, 0.14, "ConcreteLightDE")
                emit_face_box(scene, fr, 21.8, 32.2, b.plinth_top_y + 5.85, b.plinth_top_y + 7.72, 0.0, 0.16, "ShopFasciaDarkDE")
                emit_panel(scene, fr, 22.0, 32.0, b.plinth_top_y + 6.05, b.plinth_top_y + 7.52, 0.185, skey)
                for uu_ in (26.95, 27.05):
                    pass
            except Exception as e:
                print("  [lfs sign err]", e, flush=True)''')

# ---------------------------------------------------------------------------
# 13. Doenche features: B11 lighter, B12 richer
# ---------------------------------------------------------------------------
rep('''    if key == "ks068_ne_lfs_west":
        # Doenche north-west: long pasture fences along LFS boundary path 41262443 & diagonal grass path 123392954
        fence_path("41262443", side_list=(-1.0, 1.0), off=2.2, max_lines=2, line_pts=14)
        fence_path("123392954", side_list=(1.0, -1.0), off=2.25, max_lines=2, line_pts=15)''',
    '''    if key == "ks068_ne_lfs_west":
        # Doenche north-west: pasture fence lines (trimmed to free tri budget for LFS road-frontage props)
        fence_path("41262443", side_list=(-1.0, 1.0), off=2.2, max_lines=1, line_pts=15)
        fence_path("123392954", side_list=(1.0, -1.0), off=2.25, max_lines=1, line_pts=12)''')
rep('''    elif key == "ks068_ne_doenche_east":
        # Doenche east: Freilandlabor track 123392971, diagonal path 123392954, reserve edge path 41262443
        fence_path("123392971", side_list=(1.0, -1.0), off=2.2, max_lines=2, line_pts=15)
        fence_path("123392954", side_list=(-1.0, 1.0), off=2.25, max_lines=1, line_pts=15)
        fence_path("41262443", side_list=(1.0, -1.0), off=2.2, max_lines=1, line_pts=15)
        for (sx, sz, yw, txt) in [
            (1980.0, -4812.0, 180.0, "FREILANDLABOR DOENCHE"),
            (1957.0, -5230.0, 180.0, "NSG DOENCHE"),
            (2040.0, -5212.0, 150.0, "WANDERPARKPLATZ DOENCHE"),
            (2064.0, -4988.0, 130.0, "NSG DOENCHE RUNDWEG"),
        ]:
            add_trail_sign(sx, sz, yw, txt)
        # Wanderparkplatz Doenche large framed trailhead board (verified clear flat site)
        add_trailhead_board(scene, 2028.0, -5210.0, 80.0, "WANDERPARKPLATZ DOENCHE", "NSG RUNDWEG  |  WEIDEPROJEKT",
                            occupied=occupied, stats=stats)''',
    '''    elif key == "ks068_ne_doenche_east":
        # Doenche east: rich reserve fencing along Freilandlabor track, diagonal path & reserve edge
        fence_path("123392971", side_list=(1.0, -1.0), off=2.2, max_lines=2, line_pts=15)
        fence_path("123392954", side_list=(-1.0, 1.0), off=2.25, max_lines=2, line_pts=15)
        fence_path("41262443", side_list=(1.0, -1.0), off=2.2, max_lines=2, line_pts=15)
        for (sx, sz, yw, txt) in [
            (1980.0, -4812.0, 180.0, "FREILANDLABOR DOENCHE"),
            (1957.0, -5230.0, 180.0, "NSG DOENCHE"),
            (2040.0, -5212.0, 150.0, "WANDERPARKPLATZ DOENCHE"),
            (2064.0, -4988.0, 130.0, "NSG DOENCHE RUNDWEG"),
            (2012.0, -4940.0, 170.0, "WEIDETIERE BITTE AUF WEGEN BLEIBEN"),
            (1990.0, -5066.0, 140.0, "NSG DOENCHE KERNZONE"),
        ]:
            add_trail_sign(sx, sz, yw, txt)
        # Wanderparkplatz Doenche large framed trailhead board (verified clear flat site)
        add_trailhead_board(scene, 2028.0, -5210.0, 80.0, "WANDERPARKPLATZ DOENCHE", "NSG RUNDWEG  |  WEIDEPROJEKT",
                            occupied=occupied, stats=stats)''')

# ---------------------------------------------------------------------------
# 14. New helpers: Dönche east richness + corridor furniture; inserted before add_block_details
# ---------------------------------------------------------------------------
NEW_HELPERS = '''
def _pick_clear_spot(scene, cands, rx, rz, rects, occupied, pad=0.75, max_dy=0.5, margin=3.0):
    fs = scene.fsb
    rect0 = rects[0]
    for (x, z, yw) in cands:
        if not inr_rect(x, z, rect0, margin):
            continue
        a = math.radians(yw)
        ca, sa = math.cos(a), math.sin(a)
        ok = True
        gs = []
        for lx in (-rx, 0.0, rx):
            for lz in (-rz, 0.0, rz):
                qx = x + lx * ca - lz * sa
                qz = z + lx * sa + lz * ca
                if not inr_rect(qx, qz, rect0, 1.8):
                    ok = False
                    break
                if _covers_asphalt(scene, qx, qz, pad=pad) or fs.has_asphalt(qx, qz):
                    ok = False
                    break
                for bx0, bx1, bz0, bz1 in occupied:
                    if bx0 - 0.45 <= qx <= bx1 + 0.45 and bz0 - 0.45 <= qz <= bz1 + 0.45:
                        ok = False
                        break
                if not ok:
                    break
                gs.append(float(sample_ground_y(fs, qx, qz)))
            if not ok:
                break
        if ok and (max(gs) - min(gs) <= max_dy):
            return (x, z, yw, min(gs))
    return None


def add_doenche_east_richness(scene, key, rects, occupied, stats):
    """Cycle 5: exploit Doenche east headroom: Freilandlabor teaching garden (raised beds, beehives,
    tool lean-to), timber observation deck + 3rd trailhead map board, meadow benches & fence rails."""
    if key != "ks068_ne_doenche_east":
        return 0
    fs = scene.fsb
    rng = random.Random(5068)
    # candidate grids around Freilandlabor (1948,-4798) and meadow edge / paths
    grid_a = []
    for gx in range(1936, 2004, 5):
        for gz in range(-4852, -4770, 5):
            grid_a.append((float(gx), float(gz), float((gx + gz) % 4 * 45)))
    grid_a.append((1966.0, -4816.0, 0.0))
    grid_a.append((1978.0, -4806.0, 15.0))
    grid_a.append((1994.0, -4840.0, 20.0))
    grid_a.append((1986.0, -4766.0, 30.0))
    rng.shuffle(grid_a)
    grid_b = []
    for gx in range(1948, 2040, 5):
        for gz in range(-5040, -4870, 5):
            grid_b.append((float(gx), float(gz), float((gx * 3 + gz) % 3 * 60)))
    rng.shuffle(grid_b)
    added = 0

    def add_bed(x, z, yw, gy):
        a = math.radians(yw)
        L, W = 3.6, 1.35
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.06, gy + 0.46, L - 0.14, W - 0.14, "GardenSoilDE")
        for sgn in (-1.0, 1.0):
            add_lbox(scene, x, z, a, 0.0, sgn * (W * 0.5), gy - 0.25, gy + 0.52, L, 0.085, "TimberWeatheredDE")
            add_lbox(scene, x, z, a, sgn * (L * 0.5), 0.0, gy - 0.25, gy + 0.52, 0.085, W + 0.08, "TimberWeatheredDE")
        for k in (-1.0, 0.0, 1.0):
            add_lbox(scene, x, z, a, 0.0, k * 0.36, gy + 0.46, gy + 0.63, L - 0.62, 0.22, "CropGreenDE")
        occupied.append((x - 1.9, x + 1.9, z - 1.1, z + 1.1))

    def add_hive(x, z, yw, gy):
        a = math.radians(yw)
        add_lbox(scene, x, z, a, 0.0, 0.0, gy - 0.25, gy + 0.34, 0.56, 0.56, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.34, gy + 0.82, 0.48, 0.48, "PlasterOchreDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.82, gy + 1.02, 0.44, 0.44, "AwningCreamDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 1.02, gy + 1.10, 0.58, 0.58, "roof_metal_de")
        occupied.append((x - 0.55, x + 0.55, z - 0.55, z + 0.55))

    def add_lean_to(x, z, yw, gy):
        a = math.radians(yw)
        L, W = 2.9, 2.2
        # timber corner posts + boarded back/sides + mono steel roof + workbench
        for sx_ in (-1.0, 1.0):
            for sz_ in (-1.0, 1.0):
                add_lbox(scene, x, z, a, sx_ * (L * 0.5 - 0.1), sz_ * (W * 0.5 - 0.1), gy - 0.35, gy + (2.30 if sz_ < 0 else 2.05), 0.11, 0.11, "TimberOakDE")
        add_lbox(scene, x, z, a, 0.0, -W * 0.5 + 0.06, gy + 0.02, gy + 2.20, L - 0.1, 0.08, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, -L * 0.5 + 0.06, 0.0, gy + 0.02, gy + 2.05, 0.08, W - 0.2, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 2.08, gy + 2.18, L + 0.25, W + 0.30, "roof_metal_de")
        add_lbox(scene, x, z, a, 0.0, -W * 0.5 + 0.35, gy + 0.72, gy + 0.82, L - 0.35, 0.62, "ScaffoldPlankDE")
        add_lbox(scene, x, z, a, 0.0, -W * 0.5 + 0.35, gy + 0.02, gy + 0.72, 0.10, 0.55, "TimberOakDE")
        occupied.append((x - 2.0, x + 2.0, z - 1.7, z + 1.7))

    def add_view_deck(x, z, yw, gy):
        a = math.radians(yw)
        L, W = 4.6, 3.8
        deck_y = gy + 0.52
        for sx_, sz_ in ((-1.8, -1.4), (0.0, -1.4), (1.8, -1.4), (-1.8, 1.4), (0.0, 1.4), (1.8, 1.4)):
            add_lbox(scene, x, z, a, sx_, sz_, gy - 0.55, deck_y, 0.16, 0.16, "TimberOakDE")
        for k in range(5):
            add_lbox(scene, x, z, a, (k - 2) * 0.92, 0.0, deck_y, deck_y + 0.09, 0.84, W, "TimberWeatheredDE")
        # railings on 3 sides (back + two ends)
        for sz_ in (-1.0, 1.0):
            for sx_ in (-L * 0.5 + 0.1, 0.0, L * 0.5 - 0.1):
                add_lbox(scene, x, z, a, sx_, sz_ * (W * 0.5 - 0.08), deck_y, deck_y + 1.02, 0.09, 0.09, "TimberOakDE")
        add_lbox(scene, x, z, a, 0.0, W * 0.5 - 0.08, deck_y + 0.90, deck_y + 1.02, L, 0.09, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, 0.0, W * 0.5 - 0.08, deck_y + 0.50, deck_y + 0.58, L, 0.07, "TimberWeatheredDE")
        for sx_ in (-1.0, 1.0):
            add_lbox(scene, x, z, a, sx_ * (L * 0.5 - 0.08), 0.0, deck_y + 0.90, deck_y + 1.02, 0.09, W, "TimberWeatheredDE")
            add_lbox(scene, x, z, a, sx_ * (L * 0.5 - 0.08), 0.0, deck_y + 0.50, deck_y + 0.58, 0.07, W, "TimberWeatheredDE")
        # built-in timber bench facing meadow
        add_lbox(scene, x, z, a, 0.0, -1.30, deck_y + 0.40, deck_y + 0.47, 2.2, 0.44, "FurnDE_Timber")
        occupied.append((x - 2.6, x + 2.6, z - 2.3, z + 2.3))
        scene.register_collision_box(f"{scene.name}_view_deck", "platform", x, z, L, W, yw, gy, 1.6)

    # 1) 4 raised teaching-garden beds + 2 beehive stands + tool lean-to around Freilandlabor
    for _ in range(4):
        sp = _pick_clear_spot(scene, grid_a, 1.85, 0.75, rects, occupied, pad=0.65, max_dy=0.45)
        if sp:
            x, z, yw, gy = sp
            add_bed(x, z, yw, gy)
            grid_a = [c for c in grid_a if math.hypot(c[0] - x, c[1] - z) > 3.6]
            added += 1
    for _ in range(2):
        sp = _pick_clear_spot(scene, grid_a, 0.62, 0.62, rects, occupied, pad=0.55, max_dy=0.40)
        if sp:
            x, z, yw, gy = sp
            add_hive(x, z, yw, gy)
            grid_a = [c for c in grid_a if math.hypot(c[0] - x, c[1] - z) > 2.4]
            added += 1
    sp = _pick_clear_spot(scene, grid_a, 1.65, 1.30, rects, occupied, pad=0.70, max_dy=0.45)
    if sp:
        x, z, yw, gy = sp
        add_lean_to(x, z, yw, gy)
        added += 1
    # 2) timber observation deck on meadow edge (grid_b) + 3rd framed trailhead board
    sp = _pick_clear_spot(scene, grid_b, 2.45, 2.05, rects, occupied, pad=0.85, max_dy=0.60)
    deck_xy = None
    if sp:
        x, z, yw, gy = sp
        add_view_deck(x, z, yw, gy)
        deck_xy = (x, z)
        added += 1
        for (bx, bz, byw) in ((x + 2.9, z + 2.3, (yw + 180.0) % 360.0), (x - 2.9, z + 2.3, (yw + 180.0) % 360.0)):
            if add_trailhead_board(scene, bx, bz, byw, "AUSSICHTSPUNKT DOENCHE", "NSG RUNDWEG  |  WEIDEPROJEKT",
                                   occupied=occupied, stats=stats):
                added += 1
                break
    # 3) meadow benches & rustic table along reserve trails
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
    return added


CORRIDOR_FURN = {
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
}


def add_corridor_furniture(scene, key, rects, occupied, stats, budget_tris=None):
    """Cycle 5: verified street furniture & lamps along real named arterials (Druseltalstrasse,
    Konrad-Adenauer, Brasselsbergstrasse, Heinrich-Schuetz-Allee, ...)."""
    cfg = CORRIDOR_FURN.get(key)
    if not cfg:
        return 0
    prefixes, target = cfg
    fs = scene.fsb
    rect0 = rects[0]
    rng = random.Random(sum((i + 1) * ord(c) for i, c in enumerate(key)) & 0xFFFF)
    cands = []
    for st in OSM_STREETS:
        nm = _norm_street_name(st.get("name") or "")
        hw = st.get("highway") or ""
        if not nm or hw in ("footway", "path", "track", "steps", "cycleway", "service", "pedestrian"):
            continue
        if not any(nm.startswith(p) for p in prefixes):
            continue
        g = []
        for p in (st.get("geometry_world") or []):
            try:
                g.append((float(p[0]), float(p[1])))
            except Exception:
                continue
        if len(g) < 2:
            continue
        for seg_i in range(len(g) - 1):
            ax, az = g[seg_i]
            bx, bz = g[seg_i + 1]
            L = math.hypot(bx - ax, bz - az)
            if L < 0.5:
                continue
            ns = max(1, int(round(L / 20.0)))
            tx, tz = (bx - ax) / L, (bz - az) / L
            for k in range(ns):
                t = (k + 0.5) / ns
                x = ax + (bx - ax) * t
                z = az + (bz - az) * t
                if not inr_rect(x, z, rect0, 6.0):
                    continue
                for side in (1.0, -1.0):
                    nx, nz = -tz * side, tx * side
                    last = None
                    s = 0.0
                    if fs.has_asphalt(x, z):
                        last = 0.0
                    while s < 12.0:
                        s += 0.4
                        if fs.has_asphalt(x + nx * s, z + nz * s):
                            last = s
                    if last is None or last > 5.5:
                        continue
                    for extra in (2.70, 3.25, 3.85, 4.5):
                        px, pz = x + nx * (last + extra), z + nz * (last + extra)
                        if inr_rect(px, pz, rect0, 2.6) and not _covers_asphalt(scene, px, pz, pad=0.85):
                            cands.append((px, pz, math.degrees(math.atan2(-nz, -nx))))
                            break
    rng.shuffle(cands)
    placed = []
    n = 0
    had_post = False
    had_bank = False
    for (px, pz, yw) in cands:
        if n >= target:
            break
        if budget_tris is not None and scene.mesh.triangle_count() > budget_tris - 220:
            break
        if any(math.hypot(px - qx, pz - qz) < 13.0 for qx, qz in placed):
            continue
        if any(bx0 - 0.8 <= px <= bx1 + 0.8 and bz0 - 0.8 <= pz <= bz1 + 0.8 for bx0, bx1, bz0, bz1 in occupied):
            continue
        kind = n % 7
        ok = False
        if kind == 2:
            gs = [gnd(scene, px + ox, pz + oz) for ox, oz in ((0, 0), (1.1, 0), (-1.1, 0), (0, 1.1), (0, -1.1))]
            if max(gs) - min(gs) <= 0.24:
                try:
                    ok = bool(scene.add_lamp_row([(px, pz)], style="de_galv_led", height=7.2, min_dedup_m=11.0))
                except Exception:
                    ok = False
        elif kind == 0:
            ok = add_wood_bench(scene, px, pz, yw, rects, occupied)
        elif kind == 1:
            ok = try_prop(scene, furniture_de.add_hex_concrete_planter, px, pz, rects, occupied,
                          margin=2.4, pad=1.0, foot_r=0.85, yaw=yw, with_shrub=True, seed=300 + n)
        elif kind == 3:
            ok = try_prop(scene, furniture_de.add_german_park_bench, px, pz, rects, occupied,
                          margin=2.4, pad=0.9, foot_r=1.1, yaw=yw, length=1.8)
        elif kind == 4:
            code = ("Z274-30", "Z205", "Z215", "Z350", "Z286")[n % 5]
            ok = add_stvo_sign_safe(scene, px, pz, yw, rects=rects, code=code)
        elif kind == 5:
            ok = try_prop(scene, furniture_de.add_parking_meter_de, px, pz, rects, occupied,
                          margin=2.4, pad=0.8, foot_r=0.45, yaw=yw)
        else:
            if not had_post:
                ok = try_prop(scene, furniture_de.add_deutsche_post_box, px, pz, rects, occupied,
                              margin=2.4, pad=0.9, foot_r=0.5, yaw=yw)
                if ok:
                    had_post = True
            elif not had_bank:
                ok = try_prop(scene, furniture_de.add_glass_recycling_bank, px, pz, rects, occupied,
                              margin=3.0, pad=1.3, foot_r=0.9, yaw=yw)
                if ok:
                    had_bank = True
            else:
                ok = try_prop(scene, furniture_de.add_stvo_bollard, px, pz, rects, occupied,
                              margin=2.2, pad=0.8, foot_r=0.32, yaw=yw, style="drop_post")
        if ok:
            placed.append((px, pz))
            n += 1
            stats["corridor_furn"] = stats.get("corridor_furn", 0) + 1
    return n


'''
rep('''def add_block_details(scene, key, rects, occupied, stats, fsb_data, soft_tri_cap=24500, sw_budget=None, car_specs=None, car_limit=8, role_="details"):''',
    NEW_HELPERS + '''def add_block_details(scene, key, rects, occupied, stats, fsb_data, soft_tri_cap=24500, sw_budget=None, car_specs=None, car_limit=8, role_="details"):''')

# ---------------------------------------------------------------------------
# 15. add_block_details: auto lamp cap, curbside limits, corridor furniture,
#     Doenche east richness; hub trims
# ---------------------------------------------------------------------------

# replace the remaining add_auto_street_lamps calls in each block branch via regex
src = src.replace('add_auto_street_lamps(scene, key, rects, occupied, fsb_data, tri_left())',
                  'add_auto_street_lamps(scene, key, rects, occupied, fsb_data, tri_left(), max_lamps_cap=int(BLOCK_TUNE.get(key, {}).get("alamp", 5)))')
rep('''            try:
                cur_lim = 5 if key in ("ks068_nw_brasselsberg_ridge", "ks068_nw_village_east") else (4 if key == "ks068_nw_village_west" else 0)
                if cur_lim > 0:
                    add_curbside_parking_bays(scene, key, rects, occupied, stats, car_specs, limit=cur_lim)
            except Exception as e:
                print(f"  [curbside err] {key}: {e}", flush=True)''',
    '''            try:
                cur_lim = int(CURBSIDE_LIMITS.get(key, 0))
                if cur_lim > 0:
                    add_curbside_parking_bays(scene, key, rects, occupied, stats, car_specs, limit=cur_lim)
            except Exception as e:
                print(f"  [curbside err] {key}: {e}", flush=True)''')
rep('''        if key in ("ks068_ne_lfs_west", "ks068_ne_doenche_east", "ks068_e_valley_s", "ks068_e_valley_n"):
            try:
                add_doenche_features(scene, key, rects, occupied, stats)
            except Exception as e:
                print(f"  [doenche err] {key}: {e}", flush=True)''',
    '''        if key in ("ks068_ne_lfs_west", "ks068_ne_doenche_east", "ks068_e_valley_s", "ks068_e_valley_n"):
            try:
                add_doenche_features(scene, key, rects, occupied, stats)
            except Exception as e:
                print(f"  [doenche err] {key}: {e}", flush=True)
        if key == "ks068_ne_doenche_east":
            try:
                add_doenche_east_richness(scene, key, rects, occupied, stats)
            except Exception as e:
                print(f"  [doenche rich err] {key}: {e}", flush=True)
        try:
            add_corridor_furniture(scene, key, rects, occupied, stats, budget_tris=soft_tri_cap + 400)
        except Exception as e:
            print(f"  [corridor furn err] {key}: {e}", flush=True)''')
# hub trims: drop 2 peripheral pylons, reduce hub lamp rows
rep('''            (884.5, -5391.5, 235.0), (539.2, -5605.8, 200.0), (569.5, -5594.0, 20.0),
            (804.2, -5427.4, 250.0), (845.0, -5416.0, 90.0),
        ]''',
    '''            (884.5, -5391.5, 235.0), (539.2, -5605.8, 200.0), (569.5, -5594.0, 20.0),
        ]''')
rep('''        safe_lamp_row(scene, [(968.0, -5590.0), (960.0, -5520.0), (943.0, -5480.0), (935.0, -5440.0)],
                      rects, occupied, spacing=26.0, height=7.6, max_new=7)
        safe_lamp_row(scene, [(822.0, -5427.0), (790.0, -5405.0), (845.0, -5354.0)],
                      rects, occupied, spacing=28.0, height=7.4, max_new=6)''',
    '''        safe_lamp_row(scene, [(968.0, -5590.0), (960.0, -5520.0), (943.0, -5480.0), (935.0, -5440.0)],
                      rects, occupied, spacing=26.0, height=7.6, max_new=4)
        safe_lamp_row(scene, [(822.0, -5427.0), (790.0, -5405.0), (845.0, -5354.0)],
                      rects, occupied, spacing=28.0, height=7.4, max_new=3)''')

# ---------------------------------------------------------------------------
# 16. BLOCK_TUNE + export max 2.16 MiB
# ---------------------------------------------------------------------------
m = re.search(r"^BLOCK_TUNE = \{.*?\n\}\n", src, re.S | re.M)
assert m
new_tune = '''BLOCK_TUNE = {
    "ks068_sw_hub_augustinum": dict(cap=25200, sw=205.0, relief=1, lean=0, cars=9, alamp=4),
    "ks068_sw_luisenhaus_n": dict(cap=22000, sw=205.0, relief=2, lean=0, cars=6, alamp=4),
    "ks068_sw_luisenhaus_s": dict(cap=20000, sw=270.0, relief=2, lean=0, cars=6, alamp=6),
    "ks068_nw_brasselsberg_ridge": dict(cap=26000, sw=210.0, relief=2, lean=0, cars=7, alamp=4),
    "ks068_nw_village_west": dict(cap=23500, sw=160.0, relief=1, lean=0, cars=7, alamp=2),
    "ks068_nw_village_east": dict(cap=27500, sw=300.0, relief=2, lean=0, cars=7, alamp=5),
    "ks068_ce_stiftsheim_w": dict(cap=24000, sw=220.0, relief=2, lean=0, cars=6, alamp=4),
    "ks068_ce_stiftsheim_e": dict(cap=25000, sw=260.0, relief=2, lean=0, cars=6, alamp=5),
    "ks068_e_valley_n": dict(cap=20500, sw=190.0, relief=2, lean=0, cars=7, alamp=3),
    "ks068_e_valley_s": dict(cap=24500, sw=265.0, relief=2, lean=0, cars=6, alamp=5),
    "ks068_ne_lfs_west": dict(cap=21000, sw=175.0, relief=2, lean=0, cars=8, alamp=4),
    "ks068_ne_doenche_east": dict(cap=24500, sw=250.0, relief=2, lean=0, cars=5, alamp=3),
}
'''
src = src[:m.start()] + new_tune + src[m.end():]
rep('def export_scene(scene, out_glb, max_mib=2.20):', 'def export_scene(scene, out_glb, max_mib=2.16):')
rep('ok, rep = export_scene(scene, glb_path, max_mib=2.20)', 'ok, rep = export_scene(scene, glb_path, max_mib=2.16)')
# keep existing 2.16 MiB compaction rungs; also ensure fallback tries smaller rung if needed
rep('''    for jq, max_op in ((78, 448), (72, 384), (66, 384), (60, 320), (54, 320), (48, 256), (44, 224), (40, 192), (36, 192)):''',
    '''    for jq, max_op in ((80, 448), (78, 448), (72, 384), (66, 384), (60, 320), (54, 320), (48, 256), (44, 224), (40, 192), (36, 192)):''')

open(P, "w", encoding="utf-8").write(src)
print(f"Patched OK: {orig_len} -> {len(src)} bytes (+{len(src)-orig_len})")
