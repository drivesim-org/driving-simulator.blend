# -*- coding: utf-8 -*-
"""
Шасси, силовая структура кузова, ходовая RWD и дизельный выпуск Mercedes-Benz W202 (C 220 CDI, OM 611):
- Несущее днище RWD с глубоким тоннелем под 5-МКПП 717.4 и карданный вал, продольные лонжероны,
  моторный щит, «телевизор», штампованная ниша запаски (Y=-1.87, строго внутри контура заднего бампера!) и подкрылки;
- Передняя 2-рычажная подвеска Mercedes W202 на подрамнике (верхний + нижний кованые А-образные рычаги,
  высокий поворотный кулак, раздельные винтовая пружина и амортизатор, стабилизатор, рулевой редуктор и трапеция —
  чистый RWD БЕЗ передних полуосей!);
- Фирменная 5-рычажная задняя подвеска Mercedes Raumlenkerachse: H-подрамник на 4 сайлентблоках,
  РОВНО 5 рычагов на каждую сторону + раздельные пружины и амортизаторы + задний стабилизатор +
  2 задние приводные полуоси со ШРУСами от заднего редуктора к задним ступицам!
- Дизельная выхлопная система C 220 CDI (OM 611): даунпайп от турбины -> катализатор -> резонатор ->
  задний овальный глушитель СЛЕВА с двойными загнутыми вниз дизельными патрубками СТРОГО внутри контура бампера!
- Седлообразный топливный бак 62 л (над карданом) + магистрали и теплоэкраны!
"""

import math
import bpy
from mathutils import Vector

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, create_mesh_object, build_grid_bmesh,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    make_coil_spring, add_solidify,
)


def _build_unibody_and_underbody(col, root_parent):
    """Несущее днище RWD W202, лонжероны, моторный щит, стаканы, «телевизор», ниша запаски и подкрылки."""
    objs = []

    # 1. Днище кузова (Y = -1.52 .. +0.940, строго по BS.eval_floorpan_z!)
    x_prof = [-0.79, -0.72, -0.58, -0.34, -0.185, -0.140, -0.078, 0.0, 0.078, 0.140, 0.185, 0.34, 0.58, 0.72, 0.79]
    g_floor = []
    for iy in range(20):
        y = -1.52 + (S.Y_FIREWALL - (-1.52)) * iy / 19.0
        g_floor.append([Vector((x, y, BS.eval_floorpan_z(x, y))) for x in x_prof])
    fl_obj = create_mesh_object("Underbody_Floorpan", build_grid_bmesh(g_floor),
                                mat_name="underbody_coating", col=col, parent=root_parent,
                                smooth=True, edge_split_deg=45.0)
    add_solidify(fl_obj, thickness=0.016, offset=-1.0)
    objs.append(fl_obj)

    # 2. Металлический пол багажника с круглым вырезом под запаску (Y_well = -1.87, R = 0.338 -> задний край -2.208 << -2.361!)
    g_deck = []
    n_d = 36
    x_hlf, y_c_w, y_min_d, y_max_d, z_d = 0.58, -1.87, -2.230, -1.52, 0.478
    for k in range(n_d):
        a = 2.0 * math.pi * k / n_d
        ca, sa = math.cos(a), math.sin(a)
        p_in = Vector((0.338 * ca, y_c_w + 0.338 * sa, z_d))
        s_t = 10.0
        if ca > 1e-4: s_t = min(s_t, x_hlf / ca)
        elif ca < -1e-4: s_t = min(s_t, -x_hlf / ca)
        if sa > 1e-4: s_t = min(s_t, (y_max_d - y_c_w) / sa)
        elif sa < -1e-4: s_t = min(s_t, (y_min_d - y_c_w) / sa)
        p_out = Vector((s_t * ca, y_c_w + s_t * sa, z_d))
        g_deck.append([p_in, p_out])
    deck_o = create_mesh_object("Trunk_Floor_RearDeck", build_grid_bmesh(g_deck, closed_u=True, closed_v=False),
                                mat_name="underbody_coating", col=col, parent=root_parent, smooth=False)
    add_solidify(deck_o, thickness=0.012, offset=-1.0)
    objs.append(deck_o)

    # Штампованная ниша запаски (дно Z = 0.252, строго внутри контура заднего бампера — 0 выступов!)
    g_well = []
    w_prof = [(0.338, 0.476), (0.328, 0.452), (0.312, 0.345), (0.292, 0.266), (0.272, 0.252), (0.012, 0.250)]
    for k in range(36):
        a = 2.0 * math.pi * k / 36.0
        ca, sa = math.cos(a), math.sin(a)
        g_well.append([Vector((pr * ca, y_c_w + pr * sa, pz)) for (pr, pz) in w_prof])
    objs.append(create_mesh_object("Spare_Wheel_Well_Stamped",
                                   build_grid_bmesh(g_well, closed_u=True, closed_v=False),
                                   mat_name="underbody_coating", col=col, parent=root_parent,
                                   smooth=True, edge_split_deg=42.0))
    for ang_r in [0.0, math.pi / 2.0]:
        objs.append(make_box(f"Spare_Well_Rib_{int(math.degrees(ang_r))}", size=(0.44, 0.022, 0.010),
                             location=(0.0, y_c_w, 0.248), rotation=(0.0, 0.0, ang_r), bevel=0.003,
                             mat_name="underbody_coating", col=col, parent=root_parent))
    objs.append(make_cylinder("Spare_Well_DrainPlug", radius=0.020, depth=0.008, segments=16,
                              axis="Z", location=(0.0, y_c_w, 0.246),
                              mat_name="rubber_black", col=col, parent=root_parent))

    # 3. Силовые продольные лонжероны + белые купола-опоры амортизаторов/пружин W202 + подкрылки
    for side, tag in [(-1, "L"), (1, "R")]:
        rail_pts = [
            (side * 0.45,  1.96, 0.43),
            (side * 0.45,  1.45, 0.43),
            (side * 0.49,  0.96, 0.25),
            (side * 0.51,  0.65, 0.188),
            (side * 0.51, -0.96, 0.188),
            (side * 0.49, -1.35, 0.355),
            (side * 0.46, -2.21, 0.405),
        ]
        objs.append(make_tube_along_points(f"Chassis_FrameRail_{tag}", rail_pts,
                                           radius=0.023, segments=8, samples=36,
                                           mat_name="underbody_coating", col=col, parent=root_parent))
        objs.append(make_box(f"EngineBay_FrameRail_White_{tag}", size=(0.072, 0.98, 0.084),
                             location=(side * 0.455, 1.46, 0.438), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=root_parent))

        # Верхние чашки-купола передней двухрычажной подвески Mercedes W202
        g_twr = []
        twr_prof = [(0.118, 0.475), (0.108, 0.560), (0.095, 0.650), (0.082, 0.705),
                    (0.068, 0.716), (0.032, 0.716), (0.030, 0.704)]
        for k in range(28):
            a = 2.0 * math.pi * k / 28.0
            ca, sa = math.cos(a), math.sin(a)
            g_twr.append([Vector((side * 0.555 + pr * ca, S.Y_FRONT_AXLE + pr * sa, pz)) for (pr, pz) in twr_prof])
        objs.append(create_mesh_object(f"EngineBay_ShockTower_{tag}",
                                       build_grid_bmesh(g_twr, closed_u=True, closed_v=False),
                                       mat_name="paint_white_inner", col=col, parent=root_parent,
                                       smooth=True, edge_split_deg=42.0))
        objs.append(make_cylinder(f"EngineBay_ShockTopMount_{tag}", radius=0.030, depth=0.018, segments=20,
                                  axis="Z", location=(side * 0.555, S.Y_FRONT_AXLE, 0.720), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"EngineBay_ShockTopNut_{tag}", radius=0.010, depth=0.012, segments=6,
                                  axis="Z", location=(side * 0.555, S.Y_FRONT_AXLE, 0.732),
                                  mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_box(f"EngineBay_InnerFenderApron_{tag}", size=(0.028, 0.92, 0.22),
                             location=(side * 0.658, 1.44, 0.595), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=root_parent))

        # Подкрылки (передние и задние)
        for (y_ax, r_a, wtag, dx_list) in [
            (S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "Front", [0.022, 0.130, 0.235]),
            (S.Y_REAR_AXLE,  S.ARCH_RADIUS_R, "Rear",  [0.022, 0.115, 0.210]),
        ]:
            g_wh = []
            for dx in dx_list:
                row = []
                for k in range(40):
                    ang = math.radians(-10 + 200 * k / 39.0)
                    y_p = y_ax - (r_a - 0.005) * math.cos(ang)
                    z_p = max(0.180, S.TIRE_RADIUS + (r_a - 0.005) * math.sin(ang))
                    x_edge = BS.eval_body_side_x(y_p, z_p, include_wheel_flare=False) - dx
                    row.append(Vector((side * x_edge, y_p, z_p)))
                g_wh.append(row)
            objs.append(create_mesh_object(f"Wheelhouse_Liner_{wtag}_{tag}", build_grid_bmesh(g_wh),
                                           mat_name="trim_black_matte", col=col, parent=root_parent, smooth=True))

    # 4. Моторный щит + перегородка водоотводного короба (plenum)
    objs.append(make_box("Chassis_Main_Firewall", size=(1.48, 0.026, 0.58),
                         location=(0.0, S.Y_FIREWALL, 0.555), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    objs.append(make_box("Chassis_Plenum_FalseFirewall", size=(1.38, 0.022, 0.24),
                         location=(0.0, S.Y_PLENUM_WALL, 0.665), bevel=0.005,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Plenum_Upper_RubberSeal",
                                       [(-0.66, S.Y_PLENUM_WALL, 0.782), (0.0, S.Y_PLENUM_WALL + 0.012, 0.782),
                                        (0.66, S.Y_PLENUM_WALL, 0.782)],
                                       radius=0.009, segments=10, samples=16,
                                       mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Chassis_Plenum_Floor", size=(1.40, 0.130, 0.016),
                         location=(0.0, 1.000, 0.590), bevel=0.003,
                         mat_name="paint_white_inner", col=col, parent=root_parent))

    # 5. Передний «телевизор» (lock carrier) + усилители бамперов (строго внутри бамперов!)
    objs.append(make_box("Front_LockCarrier_TopBeam", size=(0.94, 0.068, 0.040),
                         location=(0.0, 1.945, 0.662), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    objs.append(make_box("Front_LockCarrier_BotBeam", size=(1.08, 0.064, 0.044),
                         location=(0.0, 1.960, 0.242), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=root_parent))
    objs.append(make_box("Front_Hood_Latch_Lock", size=(0.072, 0.052, 0.056),
                         location=(0.0, 1.975, 0.662), bevel=0.005,
                         mat_name="forged_steel", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_LockCarrier_Side_{tag}", size=(0.062, 0.068, 0.36),
                             location=(side * 0.445, 1.905, 0.435), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_box(f"Front_Bumper_CrashBox_{tag}", size=(0.060, 0.090, 0.068),
                             location=(side * 0.420, 1.995, 0.435), bevel=0.005,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Front_Bumper_CrashBar", size=(0.98, 0.046, 0.072),
                         location=(0.0, 2.035, 0.435), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Rear_Bumper_CrashBar", size=(0.98, 0.044, 0.068),
                         location=(0.0, -2.235, 0.438), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=root_parent))

    # 6. Защитные щитки днища вдоль порогов
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Underbody_AeroShield_{tag}", size=(0.36, 1.66, 0.010),
                             location=(side * 0.44, -0.10, 0.182), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=root_parent))

    return objs


def _build_front_mb_double_wishbone_suspension(col, root_parent):
    """
    КЛАССИЧЕСКАЯ ПЕРЕДНЯЯ 2-РЫЧАЖНАЯ ПОДВЕСКА MERCEDES-BENZ W202 (Double Wishbone RWD!):
    - Передний стальной/алюминиевый подрамник с гидроопорами двигателя OM 611;
    - На каждую сторону: кованый НИЖНИЙ А-образный рычаг + кованый ВЕРХНИЙ А-образный рычаг +
      высокий поворотный кулак + РАЗДЕЛЬНАЯ винтовая пружина на чашке нижнего рычага +
      РАЗДЕЛЬНЫЙ амортизатор (уходит в верхний купол!) + передний стабилизатор + рулевая трапеция!
    (Чистый задний привод RWD — никаких передних ШРУСов/полуосей!)
    """
    objs = []
    yf = S.Y_FRONT_AXLE  # +1.345 м

    # 1. Передний подрамник Mercedes W202
    objs.append(make_tube_along_points(
        "Front_Subframe_FrontCross",
        [(-0.44, yf + 0.16, 0.220), (-0.24, yf + 0.19, 0.208), (0.0, yf + 0.20, 0.206),
         ( 0.24, yf + 0.19, 0.208), ( 0.44, yf + 0.16, 0.220)],
        radius=0.028, segments=12, samples=20, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_tube_along_points(
        "Front_Subframe_RearCross",
        [(-0.46, yf - 0.30, 0.212), (-0.22, yf - 0.32, 0.208), (0.0, yf - 0.32, 0.208),
         ( 0.22, yf - 0.32, 0.208), ( 0.46, yf - 0.30, 0.212)],
        radius=0.026, segments=12, samples=20, mat_name="chassis_black", col=col, parent=root_parent
    ))

    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_tube_along_points(
            f"Front_Subframe_SideRail_{tag}",
            [(s * 0.44, yf + 0.16, 0.222), (s * 0.39, yf - 0.06, 0.216), (s * 0.46, yf - 0.30, 0.214)],
            radius=0.030, segments=12, samples=14, mat_name="chassis_black", col=col, parent=root_parent
        ))
        for ym_sf, sftag in [(yf + 0.16, "Front"), (yf - 0.30, "Rear")]:
            xm_sf = s * (0.44 if sftag == "Front" else 0.46)
            objs.append(make_cylinder(f"Front_Subframe_Bushing_{sftag}_{tag}", radius=0.032, depth=0.052,
                                      segments=20, axis="Z", location=(xm_sf, ym_sf, 0.224), bevel=0.005,
                                      mat_name="rubber_black", col=col, parent=root_parent))
            objs.append(make_tube_along_points(
                f"Front_Subframe_RailStrut_{sftag}_{tag}",
                [(xm_sf, ym_sf, 0.248), (s * 0.45, ym_sf, 0.425 if sftag == "Front" else 0.260)],
                radius=0.017, segments=8, samples=6, mat_name="chassis_black", col=col, parent=root_parent
            ))

        # Гидроопоры двигателя OM 611 + литые алюминиевые лапы к блоку (0 mm BVH!)
        objs.append(make_cylinder(f"Engine_HydroMount_{tag}", radius=0.042, depth=0.078, segments=20,
                                  axis="Z", location=(s * 0.28, yf - 0.01, 0.258), bevel=0.008,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Engine_MountArm_Alu_{tag}",
            [(s * 0.28, yf - 0.01, 0.295), (s * 0.20, yf - 0.01, 0.355), (s * 0.105, yf - 0.01, 0.395)],
            radius=0.018, segments=10, samples=8, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_box(f"Engine_MountBaseBracket_{tag}", size=(0.14, 0.075, 0.024),
                             location=(s * 0.34, yf - 0.01, 0.222), bevel=0.004,
                             mat_name="chassis_black", col=col, parent=root_parent))

        # 2. Высокий поворотный кулак двухрычажной подвески Mercedes W202 (от нижней шаровой до верхней!)
        x_kn = s * (S.X_WHEEL_F - 0.076)
        objs.append(make_cylinder(f"Front_Knuckle_Spindle_{tag}", radius=0.056, depth=0.076, segments=22,
                                  axis="X", location=(x_kn, yf, S.TIRE_RADIUS), bevel=0.006,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Front_Knuckle_UpperSwanNeck_{tag}",
            [(x_kn - s * 0.010, yf, S.TIRE_RADIUS - 0.055),
             (x_kn - s * 0.025, yf - 0.008, S.TIRE_RADIUS + 0.080),
             (x_kn - s * 0.048, yf - 0.015, 0.565)],
            radius=0.018, segments=10, samples=10, mat_name="forged_steel", col=col, parent=root_parent
        ))

        # 3. НИЖНИЙ А-ОБРАЗНЫЙ РЫЧАГ (2 ветви + чашка пружины!)
        objs.append(make_tube_along_points(
            f"Front_LowerWishbone_FrontLeg_{tag}",
            [(s * 0.39, yf + 0.11, 0.230), (s * 0.54, yf + 0.04, 0.242), (x_kn, yf, 0.258)],
            radius=0.018, segments=10, samples=10, mat_name="chassis_black", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Front_LowerWishbone_RearLeg_{tag}",
            [(s * 0.39, yf - 0.16, 0.230), (s * 0.54, yf - 0.07, 0.242), (x_kn, yf, 0.258)],
            radius=0.018, segments=10, samples=10, mat_name="chassis_black", col=col, parent=root_parent
        ))
        objs.append(make_box(f"Front_LowerWishbone_SpringPerch_{tag}", size=(0.145, 0.135, 0.022),
                             location=(s * 0.525, yf - 0.015, 0.246), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=root_parent))

        # 4. ВЕРХНИЙ А-ОБРАЗНЫЙ РЫЧАГ MERCEDES W202 (крепится к брызговику и верхней шаровой кулака!)
        objs.append(make_tube_along_points(
            f"Front_UpperWishbone_FrontLeg_{tag}",
            [(s * 0.48, yf + 0.09, 0.545), (x_kn - s * 0.048, yf - 0.015, 0.565)],
            radius=0.013, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Front_UpperWishbone_RearLeg_{tag}",
            [(s * 0.48, yf - 0.11, 0.545), (x_kn - s * 0.048, yf - 0.015, 0.565)],
            radius=0.013, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))
        objs.append(make_cylinder(f"Front_UpperBallJoint_{tag}", radius=0.020, depth=0.028, segments=16,
                                  axis="Z", location=(x_kn - s * 0.048, yf - 0.015, 0.565),
                                  mat_name="rubber_black", col=col, parent=root_parent))

        # 5. РАЗДЕЛЬНЫЕ ВИНТОВАЯ ПРУЖИНА И АМОРТИЗАТОР MERCEDES W202!
        objs.append(make_coil_spring(f"Front_CoilSpring_{tag}", radius=0.052, wire_radius=0.0078,
                                     height=0.285, turns=6.5, location=(s * 0.515, yf + 0.015, 0.395),
                                     rotation=(0.0, s * 0.05, 0.0), mat_name="chassis_black",
                                     col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Shock_Body_{tag}", radius=0.023, depth=0.28, segments=18,
                                  axis="Z", location=(s * 0.565, yf - 0.040, 0.405),
                                  rotation=(0.06, -s * 0.08, 0.0), mat_name="chassis_black",
                                  col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Shock_Rod_{tag}", radius=0.009, depth=0.22, segments=14,
                                  axis="Z", location=(s * 0.558, yf - 0.015, 0.615),
                                  rotation=(0.06, -s * 0.08, 0.0), mat_name="chrome",
                                  col=col, parent=root_parent))

        # Стойка стабилизатора
        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(s * 0.54, yf + 0.06, 0.250), (s * 0.54, yf + 0.14, 0.215)],
            radius=0.007, segments=8, samples=6, mat_name="forged_steel", col=col, parent=root_parent
        ))

    # Передний стабилизатор + рулевой редуктор Mercedes с трапецией и рулевыми тягами!
    f_sway = [
        (-0.54, yf + 0.14, 0.215), (-0.36, yf + 0.21, 0.220), (0.0, yf + 0.225, 0.222),
        ( 0.36, yf + 0.21, 0.220), ( 0.54, yf + 0.14, 0.215),
    ]
    objs.append(make_tube_along_points("Front_AntiRoll_Bar", f_sway, radius=0.012, segments=10,
                                       samples=20, mat_name="chassis_black", col=col, parent=root_parent))

    y_st, z_st = yf - 0.16, 0.252
    objs.append(make_box("Steering_Box_Mercedes", size=(0.115, 0.145, 0.115),
                         location=(-0.38, y_st + 0.02, z_st + 0.03), bevel=0.014,
                         mat_name="cast_iron_block", col=col, parent=root_parent))
    objs.append(make_cylinder("Steering_IdlerArm_R", radius=0.022, depth=0.095, segments=16,
                              axis="Z", location=(0.38, y_st + 0.02, z_st + 0.03),
                              mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Steering_CenterDragLink", radius=0.012, depth=0.76, segments=14,
                              axis="X", location=(0.0, y_st, z_st),
                              mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_tube_along_points(
        "Steering_IntermediateShaft",
        [(-0.38, y_st + 0.02, z_st + 0.07), (-0.36, S.Y_FIREWALL + 0.02, 0.44), (-0.36, S.Y_FIREWALL - 0.10, 0.54)],
        radius=0.011, segments=10, samples=10, mat_name="forged_steel", col=col, parent=root_parent
    ))
    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(s * 0.34, y_st, z_st), (s * (S.X_WHEEL_F - 0.082), yf - 0.055, 0.258)],
            radius=0.010, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))

    return objs


def _build_rear_mb_5link_raumlenkerachse(col, root_parent):
    """
    ЛЕГЕНДАРНАЯ 5-РЫЧАЖНАЯ ЗАДНЯЯ ПОДВЕСКА MERCEDES-BENZ 'RAUMLENKERACHSE' (RWD!):
    - Задний H-подрамник на 4 резинометаллических опорах, несущий задний дифференциал!
    - Две задние приводные полуоси со внутренними и наружными ШРУСами от редуктора к ступицам!
    - РОВНО 5 РЫЧАГОВ НА КАЖДУЮ СТОРОНУ:
      1) Нижний пружинный рычаг (Federlenker);
      2) Нижняя тяга схождения (Spurstange);
      3) Передняя тяга продольной тяги (Zugstrebe);
      4) Верхний поперечный рычаг развала (Sturzstrebe);
      5) Верхняя диагональная направляющая тяга (Schubstrebe);
    - Раздельные задние винтовые пружины, раздельные амортизаторы и задний стабилизатор!
    """
    objs = []
    yr = S.Y_REAR_AXLE       # -1.345 м
    zd = S.Z_DIFF_CENTER     # 0.317 м

    # 1. Задний H-подрамник Raumlenkerachse
    objs.append(make_tube_along_points(
        "Rear_Subframe_FrontCross",
        [(-0.50, yr + 0.22, 0.255), (-0.25, yr + 0.25, 0.264), (0.0, yr + 0.255, 0.266),
         ( 0.25, yr + 0.25, 0.264), ( 0.50, yr + 0.22, 0.255)],
        radius=0.030, segments=12, samples=20, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_tube_along_points(
        "Rear_Subframe_RearCross",
        [(-0.48, yr - 0.19, 0.310), (-0.22, yr - 0.21, 0.320), (0.0, yr - 0.215, 0.324),
         ( 0.22, yr - 0.21, 0.320), ( 0.48, yr - 0.19, 0.310)],
        radius=0.028, segments=12, samples=20, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_box("Rear_Subframe_DiffMount_Rear", size=(0.140, 0.080, 0.072),
                         location=(0.0, yr - 0.175, zd), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=root_parent))
    objs.append(make_box("Rear_Subframe_DiffMount_Front", size=(0.120, 0.135, 0.065),
                         location=(0.0, yr + 0.160, 0.278), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=root_parent))

    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_tube_along_points(
            f"Rear_Subframe_SideRail_{tag}",
            [(s * 0.50, yr + 0.22, 0.255), (s * 0.43, yr, 0.275), (s * 0.48, yr - 0.19, 0.310)],
            radius=0.030, segments=12, samples=14, mat_name="chassis_black", col=col, parent=root_parent
        ))
        for (xm_b, ym_b, zm_b, btag) in [
            (s * 0.50, yr + 0.22, 0.275, "Front"),
            (s * 0.48, yr - 0.19, 0.352, "Rear"),
        ]:
            objs.append(make_cylinder(f"Rear_Subframe_MountBushing_{btag}_{tag}", radius=0.036,
                                      depth=0.062 if btag == "Front" else 0.088,
                                      segments=20, axis="Z", location=(xm_b, ym_b, zm_b), bevel=0.006,
                                      mat_name="rubber_black", col=col, parent=root_parent))

        # 2. Задний кулак-носитель ступицы (Rear Hub Carrier)
        x_hub = s * (S.X_WHEEL_R - 0.074)
        objs.append(make_cylinder(f"Rear_HubCarrier_{tag}", radius=0.060, depth=0.084, segments=22,
                                  axis="X", location=(x_hub, yr, zd), bevel=0.006,
                                  mat_name="forged_steel", col=col, parent=root_parent))

        # 3. РОВНО 5 РЫЧАГОВ MERCEDES RAUMLENKERACHSE НА КАЖДУЮ СТОРОНУ!
        # Рычаг 1: Массивный нижний пружинный рычаг (Federlenker)
        objs.append(make_tube_along_points(
            f"Rear_5Link_1_LowerSpringArm_{tag}",
            [(s * 0.43, yr - 0.03, 0.256), (s * 0.54, yr - 0.02, 0.258), (x_hub, yr - 0.01, 0.264)],
            radius=0.022, segments=10, samples=10, mat_name="chassis_black", col=col, parent=root_parent
        ))
        # Рычаг 2: Нижняя поперечная тяга схождения (Spurstange)
        objs.append(make_tube_along_points(
            f"Rear_5Link_2_ToeLink_{tag}",
            [(s * 0.46, yr + 0.11, 0.262), (s * 0.56, yr + 0.08, 0.268), (x_hub, yr + 0.055, 0.274)],
            radius=0.013, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))
        # Рычаг 3: Передняя продольно-диагональная тяга тяги (Zugstrebe)
        objs.append(make_tube_along_points(
            f"Rear_5Link_3_ThrustArm_{tag}",
            [(s * 0.48, yr + 0.20, 0.268), (s * 0.58, yr + 0.12, 0.305), (x_hub, yr + 0.040, 0.340)],
            radius=0.014, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))
        # Рычаг 4: Верхний поперечный рычаг развала (Sturzstrebe)
        objs.append(make_tube_along_points(
            f"Rear_5Link_4_UpperCamberArm_{tag}",
            [(s * 0.43, yr - 0.04, 0.398), (s * 0.54, yr - 0.03, 0.402), (x_hub, yr - 0.01, 0.392)],
            radius=0.014, segments=10, samples=8, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        # Рычаг 5: Верхняя диагональная направляющая тяга (Schubstrebe)
        objs.append(make_tube_along_points(
            f"Rear_5Link_5_UpperTorqueArm_{tag}",
            [(s * 0.46, yr - 0.17, 0.378), (s * 0.56, yr - 0.10, 0.388), (x_hub, yr - 0.045, 0.388)],
            radius=0.013, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))

        # 4. ЗАДНИЕ ПРИВОДНЫЕ ПОЛУОСИ СО ШРУСАМИ (от редуктора ±0.135 к задним ступицам ±0.658!)
        objs.append(make_cylinder(f"Rear_CV_AxleShaft_{tag}", radius=0.015, depth=0.41, segments=16,
                                  axis="X", location=(s * 0.395, yr, zd),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_InnerJoint_{tag}", radius=0.048, depth=0.044, segments=20,
                                  axis="X", location=(s * 0.152, yr, zd), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_InnerBoot_{tag}", radius=0.042, r_top=0.020, depth=0.080,
                                  segments=18, axis="X", location=(s * 0.210, yr, zd),
                                  rotation=(0.0, 0.0, math.pi if side < 0 else 0.0),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_OuterJoint_{tag}", radius=0.045, depth=0.052, segments=20,
                                  axis="X", location=(s * 0.612, yr, zd), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_OuterBoot_{tag}", radius=0.040, r_top=0.020, depth=0.080,
                                  segments=18, axis="X", location=(s * 0.554, yr, zd),
                                  rotation=(0.0, 0.0, 0.0 if side < 0 else math.pi),
                                  mat_name="rubber_black", col=col, parent=root_parent))

        # 5. Раздельные задняя винтовая пружина (на пружинном рычаге!) и амортизатор
        objs.append(make_coil_spring(f"Rear_CoilSpring_{tag}", radius=0.048, wire_radius=0.0068,
                                     height=0.215, turns=6.0, location=(s * 0.535, yr - 0.025, 0.375),
                                     mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_Shock_Body_{tag}", radius=0.022, depth=0.26, segments=18,
                                  axis="Z", location=(s * 0.585, yr - 0.095, 0.415),
                                  rotation=(0.12, 0.0, 0.0), mat_name="chassis_black",
                                  col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_Shock_Rod_{tag}", radius=0.0085, depth=0.14, segments=14,
                                  axis="Z", location=(s * 0.585, yr - 0.075, 0.595),
                                  rotation=(0.12, 0.0, 0.0), mat_name="chrome",
                                  col=col, parent=root_parent))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.068, 0.090, 0.040),
                             location=(s * 0.585, yr - 0.066, 0.655), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Rear_SwayBar_EndLink_{tag}",
            [(s * 0.505, yr - 0.03, 0.258), (s * 0.515, yr - 0.16, 0.245)],
            radius=0.007, segments=8, samples=6, mat_name="forged_steel", col=col, parent=root_parent
        ))

    # Задний стабилизатор
    r_sway = [
        (-0.515, yr - 0.16, 0.245), (-0.34, yr - 0.22, 0.252), (0.0, yr - 0.235, 0.258),
        ( 0.34, yr - 0.22, 0.252), ( 0.515, yr - 0.16, 0.245),
    ]
    objs.append(make_tube_along_points("Rear_AntiRoll_Bar", r_sway, radius=0.010, segments=10,
                                       samples=20, mat_name="chassis_black", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Rear_SwayBar_Clamp_{tag}", size=(0.034, 0.042, 0.068),
                             location=(side * 0.32, yr - 0.215, 0.285), bevel=0.005,
                             mat_name="rubber_black", col=col, parent=root_parent))

    return objs


def _build_cdi_exhaust_and_fuel_system(col, root_parent):
    """
    Выхлопная система C 220 CDI (OM 611) + седлообразный топливный бак 62 л:
    - Даунпайп от турбины Garrett (справа) -> катализатор -> резонатор в тоннеле рядом с карданом ->
      обход заднего редуктора влево -> овальный задний глушитель СЛЕВА с 2 загнутыми вниз дизельными
      патрубками CDI СТРОГО ВНУТРИ КОНТУРА ЗАДНЕГО БАМПЕРА (Y_end = -2.230 << -2.361)!
    """
    objs = []

    # 1. Дизельный даунпайп от турбины справа (X=+0.22, Y=1.22, Z=0.49) -> в тоннель!
    dp_pts = [
        (0.22, 1.24, 0.49),
        (0.22, 1.06, 0.31),
        (0.16, 0.80, 0.228),
        (0.09, 0.45, 0.222),
        (0.08, 0.05, 0.220),
    ]
    objs.append(make_tube_along_points("Exhaust_CDI_Downpipe", dp_pts, radius=0.025,
                                       segments=14, samples=22, mat_name="exhaust_steel",
                                       col=col, parent=root_parent))
    # Окислительный катализатор CDI
    objs.append(make_cylinder("Exhaust_CDI_CatalyticConverter", radius=0.056, depth=0.30, segments=22,
                              axis="Y", location=(0.15, 0.74, 0.228), rotation=(0.08, 0.0, -0.18),
                              bevel=0.014, mat_name="exhaust_steel", col=col, parent=root_parent))

    # Центральный резонатор в тоннеле (сбоку-ниже кардана!) + труба к заднему глушителю СЛЕВА!
    objs.append(make_box("Exhaust_CDI_CenterResonator", size=(0.135, 0.44, 0.076),
                         location=(0.075, -0.22, 0.222), bevel=0.024,
                         mat_name="exhaust_steel", col=col, parent=root_parent))

    mid_rear = [
        ( 0.075,  0.05, 0.220),
        ( 0.075, -0.52, 0.220),
        (-0.085, -0.88, 0.224),
        (-0.260, -1.18, 0.238),
        (-0.370, -1.48, 0.258),
        (-0.445, -1.78, 0.272),
    ]
    objs.append(make_tube_along_points("Exhaust_CDI_RearPipe", mid_rear, radius=0.025,
                                       segments=14, samples=28, mat_name="exhaust_steel",
                                       col=col, parent=root_parent))

    # Задний овальный глушитель СЛЕВА (X = -0.455, Y = -1.96, задний срез -2.145 — СТРОГО ВНУТРИ БАМПЕРА -2.361!)
    muf_o = make_cylinder("Exhaust_CDI_RearMuffler_L", radius=0.100, depth=0.37, segments=24,
                          axis="Y", location=(-0.455, -1.96, 0.272), bevel=0.018,
                          mat_name="exhaust_steel", col=col, parent=root_parent)
    muf_o.scale = (1.02, 1.0, 0.64)
    objs.append(muf_o)
    objs.append(make_box("Exhaust_CDI_MufflerHanger_L", size=(0.028, 0.042, 0.115),
                         location=(-0.455, -1.96, 0.355), bevel=0.004,
                         mat_name="rubber_black", col=col, parent=root_parent))

    # Двойные загнутые вниз дизельные патрубки CDI (Y_end = -2.235 — СТРОГО ПОД БАМПЕРОМ, 0 выступов!)
    for dx_t, ttag in [(-0.032, "Out"), (0.032, "In")]:
        tip_pts = [
            (-0.455 + dx_t, -2.135, 0.264),
            (-0.455 + dx_t, -2.205, 0.252),
            (-0.455 + dx_t, -2.232, 0.214),
        ]
        objs.append(make_tube_along_points(f"Exhaust_CDI_DieselTip_{ttag}", tip_pts, radius=0.020,
                                           segments=16, samples=10, cap_ends=False,
                                           mat_name="exhaust_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Exhaust_CDI_TipBore_{ttag}", radius=0.016, depth=0.012, segments=14,
                                  axis="Z", location=(-0.455 + dx_t, -2.230, 0.218),
                                  rotation=(0.55, 0.0, 0.0), mat_name="rubber_black",
                                  col=col, parent=root_parent))

    # Теплоэкраны над глушителем и в центральном тоннеле
    objs.append(make_box("Exhaust_Rear_HeatShield_L", size=(0.24, 0.44, 0.010),
                         location=(-0.455, -1.96, 0.348), bevel=0.004,
                         mat_name="heat_shield", col=col, parent=root_parent))
    objs.append(make_box("Exhaust_Tunnel_HeatShield", size=(0.25, 1.56, 0.012),
                         location=(0.0, -0.16, 0.365), bevel=0.004,
                         mat_name="heat_shield", col=col, parent=root_parent))

    # 2. Седлообразный топливный бак 62 л Mercedes W202 (строго под днищем салона, Z_top <= 0.308!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Fuel_Tank_Saddle_{tag}", size=(0.35, 0.40, 0.118),
                             location=(side * 0.34, -0.96, 0.248), bevel=0.030, bevel_segs=3,
                             mat_name="hdpe_tank", col=col, parent=root_parent))
        objs.append(make_box(f"Fuel_Tank_Strap_{tag}", size=(0.034, 0.42, 0.008),
                             location=(side * 0.34, -0.96, 0.188), bevel=0.002,
                             mat_name="chassis_black", col=col, parent=root_parent))
    objs.append(make_box("Fuel_Tank_SaddleBridge", size=(0.44, 0.34, 0.048),
                         location=(0.0, -0.96, 0.328), bevel=0.012,
                         mat_name="hdpe_tank", col=col, parent=root_parent))
    filler_pts = [
        (0.50, -1.04, 0.32), (0.64, -1.35, 0.48), (0.74, -1.62, 0.72), (0.80, -1.705, 0.775),
    ]
    objs.append(make_tube_along_points("Fuel_Filler_Pipe", filler_pts, radius=0.022, segments=12,
                                       samples=16, mat_name="hdpe_tank", col=col, parent=root_parent))

    # 3. Топливные и медные тормозные магистрали вдоль днища
    for dx_l, col_m, lname, mid_rear_p, end_pt in [
        ( 0.34, "rubber_black", "Fuel_Line_Supply",  ( 0.34, -0.78, 0.195), ( 0.34, -0.96, 0.27)),
        ( 0.37, "rubber_black", "Fuel_Line_Return",  ( 0.37, -0.78, 0.195), ( 0.37, -0.96, 0.27)),
        (-0.34, "copper",       "Brake_Line_RearL",  (-0.38, -1.16, 0.285), (-0.56, -1.32, 0.32)),
        (-0.31, "copper",       "Brake_Line_RearR",  (-0.30, -1.16, 0.288), ( 0.56, -1.32, 0.32)),
    ]:
        pts_l = [(dx_l, 1.02, 0.29), (dx_l, 0.72, 0.194), (dx_l, -0.76, 0.194), mid_rear_p, end_pt]
        objs.append(make_tube_along_points(lname, pts_l, radius=0.0040, segments=6, samples=22,
                                           mat_name=col_m, col=col, parent=root_parent))

    return objs


def build_chassis_and_suspension(root_parent):
    col_ch = get_or_create_collection("03_Chassis_Underbody")
    col_su = get_or_create_collection("04_Suspension_Steering_Brakes")
    _build_unibody_and_underbody(col_ch, root_parent)
    _build_front_mb_double_wishbone_suspension(col_su, root_parent)
    _build_rear_mb_5link_raumlenkerachse(col_su, root_parent)
    _build_cdi_exhaust_and_fuel_system(col_ch, root_parent)
