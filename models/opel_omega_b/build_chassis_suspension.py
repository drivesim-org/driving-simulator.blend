# -*- coding: utf-8 -*-
"""
Шасси, силовая структура кузова (GM V-Platform RWD), ходовая и выхлопная система V6
Opel Omega B (1999 Facelift / B2) · 2.5 V6 ECOTEC (X25XE, RWD):
- Несущее днище с глубоким центральным тоннелем под 5-МКПП Getrag R25/R28 и 2-секционный карданный вал,
  силовые лонжероны, моторный щит, «телевизор», штампованная ниша запаски (строго внутри контура
  заднего бампера: Y_well = -1.98, R = 0.352 -> край -2.332 при бампере -2.558!) и подкрылки;
- Передняя подвеска McPherson на стальном подрамнике (подрамник с гидроопорами V6, треугольные
  нижние рычаги, поворотный кулак, стойки McPherson с пружинами, передний стабилизатор, рулевой редуктор
  с центральной тягой и маятником — БЕЗ передних полуосей, чистокровный RWD!);
- ЗНАМЕНИТАЯ НЕЗАВИСИМАЯ ЗАДНЯЯ ПОДВЕСКА OPEL OMEGA B НА КОСЫХ РЫЧАГАХ (Semi-Trailing Arm):
  V-образная несущая балка-подрамник на массивных резинометаллических гуммилагерах,
  диагональные косые рычаги (левый и правый) с чашками раздельных пружин, наклонные телескопические
  амортизаторы, задний стабилизатор и 2 ЗАДНИЕ ПРИВОДНЫЕ ПОЛУОСИ СО ШРУСАМИ от заднего редуктора!;
- Выхлопная система V6: 2 даунпайпа -> 2 катализатора (по одному на каждый ряд V6!) -> Y-соединение ->
  центральный резонатор в тоннеле -> задний овальный глушитель СЛЕВА (строго внутри контура бампера,
  0 клиппинга!) -> ДВОЙНОЙ ХРОМИРОВАННЫЙ ВЫХЛОП СЛЕВА (фото 05!);
- Седлообразный топливный бак 75 л + магистрали и теплоэкраны!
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
    """Несущее днище RWD, лонжероны, моторный щит, стаканы стоек, «телевизор», ниша запаски и подкрылки."""
    objs = []

    # 1. Днище кузова (Y = -1.52 .. +0.975, строго по BS.eval_floorpan_z!)
    x_prof = [-0.78, -0.71, -0.56, -0.34, -0.185, -0.140, -0.078, 0.0, 0.078, 0.140, 0.185, 0.34, 0.56, 0.71, 0.78]
    g_floor = []
    for iy in range(20):
        y = -1.52 + (S.Y_FIREWALL - (-1.52)) * iy / 19.0
        g_floor.append([Vector((x, y, BS.eval_floorpan_z(x, y))) for x in x_prof])
    fl_obj = create_mesh_object("Underbody_Floorpan", build_grid_bmesh(g_floor),
                                mat_name="underbody_coating", col=col, parent=root_parent,
                                smooth=True, edge_split_deg=45.0)
    add_solidify(fl_obj, thickness=0.016, offset=-1.0)
    objs.append(fl_obj)

    # 2. Металлический пол багажника с круглым вырезом R=0.352 строго ВНУТРИ контура заднего бампера!
    #    Центр Y = -1.98 -> задний край -2.332 (запас 226 мм до заднего бампера -2.558 -> 0 клиппинга!)
    g_deck = []
    n_d = 36
    x_hlf, y_c_w, y_min_d, y_max_d, z_d = 0.57, -1.98, -2.365, -1.52, 0.488
    for k in range(n_d):
        a = 2.0 * math.pi * k / n_d
        ca, sa = math.cos(a), math.sin(a)
        p_in = Vector((0.352 * ca, y_c_w + 0.352 * sa, z_d))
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

    # Конусная штампованная ниша запаски (дно на Z=0.258, строго внутри заднего бампера!)
    g_well = []
    w_prof = [(0.352, 0.486), (0.340, 0.460), (0.318, 0.350), (0.292, 0.272), (0.272, 0.258), (0.012, 0.256)]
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
                             location=(0.0, y_c_w, 0.254), rotation=(0.0, 0.0, ang_r), bevel=0.003,
                             mat_name="underbody_coating", col=col, parent=root_parent))
    objs.append(make_cylinder("Spare_Well_DrainPlug", radius=0.020, depth=0.008, segments=16,
                              axis="Z", location=(0.0, y_c_w, 0.252),
                              mat_name="rubber_black", col=col, parent=root_parent))

    # 3. Силовые продольные лонжероны + белые купола-стаканы стоек + брызговики + подкрылки
    for side, tag in [(-1, "L"), (1, "R")]:
        rail_pts = [
            (side * 0.46,  2.08, 0.43),
            (side * 0.46,  1.50, 0.43),
            (side * 0.49,  1.00, 0.26),
            (side * 0.51,  0.66, 0.192),
            (side * 0.51, -0.96, 0.192),
            (side * 0.50, -1.36, 0.355),
            (side * 0.48, -2.32, 0.405),
        ]
        objs.append(make_tube_along_points(f"Chassis_FrameRail_{tag}", rail_pts,
                                           radius=0.024, segments=8, samples=36,
                                           mat_name="underbody_coating", col=col, parent=root_parent))
        objs.append(make_box(f"EngineBay_FrameRail_White_{tag}", size=(0.072, 1.04, 0.082),
                             location=(side * 0.465, 1.52, 0.435), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=root_parent))

        # Штампованные купола-стаканы передних стоек McPherson Omega B
        g_twr = []
        twr_prof = [(0.128, 0.475), (0.118, 0.560), (0.102, 0.655), (0.088, 0.714),
                    (0.074, 0.726), (0.036, 0.726), (0.034, 0.714)]
        for k in range(28):
            a = 2.0 * math.pi * k / 28.0
            ca, sa = math.cos(a), math.sin(a)
            g_twr.append([Vector((side * 0.570 + pr * ca, S.Y_FRONT_AXLE + pr * sa, pz)) for (pr, pz) in twr_prof])
        objs.append(create_mesh_object(f"EngineBay_StrutTower_{tag}",
                                       build_grid_bmesh(g_twr, closed_u=True, closed_v=False),
                                       mat_name="paint_white_inner", col=col, parent=root_parent,
                                       smooth=True, edge_split_deg=42.0))
        objs.append(make_hollow_cylinder(f"EngineBay_StrutMountRing_{tag}", r_outer=0.066, r_inner=0.032,
                                         depth=0.006, segments=24, axis="Z",
                                         location=(side * 0.570, S.Y_FRONT_AXLE, 0.728),
                                         mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"EngineBay_StrutCap_{tag}", radius=0.032, depth=0.014, segments=20,
                                  axis="Z", location=(side * 0.570, S.Y_FRONT_AXLE, 0.730), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        for kb in range(3):
            ab = 2.0 * math.pi * kb / 3.0 + 0.5
            objs.append(make_cylinder(f"EngineBay_StrutBolt_{tag}_{kb+1}", radius=0.0062, depth=0.010,
                                      segments=6, axis="Z",
                                      location=(side * 0.570 + 0.050 * math.cos(ab),
                                                S.Y_FRONT_AXLE + 0.050 * math.sin(ab), 0.732),
                                      mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_box(f"EngineBay_InnerFenderApron_{tag}", size=(0.086, 0.90, 0.024),
                             location=(side * 0.708, 1.48, 0.712), bevel=0.006,
                             mat_name="paint_white_inner", col=col, parent=root_parent))

        # Передние и задние подкрылки (передний строго снаружи стакана стойки X=0.57 -> 0 клиппинга в подкапотке!)
        for (y_ax, r_a, wtag, dx_list) in [
            (S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "Front", [0.016, 0.115, 0.215]),
            (S.Y_REAR_AXLE,  S.ARCH_RADIUS_R, "Rear",  [0.016, 0.115, 0.225, 0.340]),
        ]:
            g_wh = []
            for dx in dx_list:
                row = []
                for k in range(40):
                    ang = math.radians(-10 + 200 * k / 39.0)
                    y_p = y_ax - (r_a - 0.005) * math.cos(ang)
                    z_p = max(0.185, S.TIRE_RADIUS + (r_a - 0.005) * math.sin(ang))
                    x_edge = BS.eval_body_side_x(y_p, z_p, include_wheel_flare=False) - dx
                    row.append(Vector((side * x_edge, y_p, z_p)))
                g_wh.append(row)
            objs.append(create_mesh_object(f"Wheelhouse_Liner_{wtag}_{tag}", build_grid_bmesh(g_wh),
                                           mat_name="trim_black_matte", col=col, parent=root_parent, smooth=True))

    # 4. Моторный щит + перегородка водоотводного короба (plenum)
    objs.append(make_box("Chassis_Main_Firewall", size=(1.50, 0.026, 0.59),
                         location=(0.0, S.Y_FIREWALL, 0.555), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    objs.append(make_box("Chassis_Plenum_FalseFirewall", size=(1.38, 0.022, 0.25),
                         location=(0.0, S.Y_PLENUM_WALL, 0.670), bevel=0.005,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Plenum_Upper_RubberSeal",
                                       [(-0.67, S.Y_PLENUM_WALL, 0.802), (0.0, S.Y_PLENUM_WALL + 0.015, 0.802),
                                        (0.67, S.Y_PLENUM_WALL, 0.802)],
                                       radius=0.010, segments=10, samples=16,
                                       mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Chassis_Plenum_Floor", size=(1.40, 0.140, 0.016),
                         location=(0.0, 1.035, 0.596), bevel=0.003,
                         mat_name="paint_white_inner", col=col, parent=root_parent))

    # 5. Передний «телевизор» (lock carrier) + усилители бамперов (строго внутри бамперов!)
    objs.append(make_box("Front_LockCarrier_TopBeam", size=(0.94, 0.072, 0.042),
                         location=(0.0, 2.045, 0.662), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Front_LockCarrier_BotBeam", size=(1.08, 0.068, 0.046),
                         location=(0.0, 2.065, 0.246), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_LockCarrier_Side_{tag}", size=(0.072, 0.078, 0.42),
                             location=(side * 0.455, 2.055, 0.452), bevel=0.006,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
        objs.append(make_box(f"Front_Bumper_CrashBox_{tag}", size=(0.062, 0.095, 0.070),
                             location=(side * 0.425, 2.100, 0.442), bevel=0.005,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Front_Hood_Latch_Lock", size=(0.076, 0.056, 0.058),
                         location=(0.0, 2.075, 0.658), bevel=0.005,
                         mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_box("Front_Bumper_CrashBar", size=(1.00, 0.048, 0.074),
                         location=(0.0, 2.155, 0.442), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Rear_Bumper_CrashBar", size=(1.00, 0.046, 0.072),
                         location=(0.0, -2.375, 0.452), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=root_parent))

    # 6. Защитные щитки днища вдоль порогов
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Underbody_AeroShield_{tag}", size=(0.35, 1.66, 0.010),
                             location=(side * 0.43, -0.10, 0.186), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=root_parent))

    return objs


def _build_front_mcpherson_rwd_suspension(col, root_parent):
    """
    Передняя подвеска McPherson Opel Omega B (GM V-Platform RWD):
    - Стальной подрамник с гидроопорами 54° V6 X25XE;
    - Нижние треугольные рычаги (wishbones) с шаровыми опорами и поворотными кулаками (БЕЗ передних полуосей!);
    - Стойки McPherson с винтовыми пружинами + передний стабилизатор + рулевой редуктор с трапецией!
    """
    objs = []
    yf = S.Y_FRONT_AXLE  # +1.365 м

    # 1. Передний стальной подрамник Omega B (передняя и задняя поперечины + боковины)
    objs.append(make_tube_along_points(
        "Front_Subframe_FrontCross",
        [(-0.45, yf + 0.14, 0.222), (-0.26, yf + 0.17, 0.210), (0.0, yf + 0.18, 0.208),
         ( 0.26, yf + 0.17, 0.210), ( 0.45, yf + 0.14, 0.222)],
        radius=0.029, segments=12, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_tube_along_points(
        "Front_Subframe_RearCross",
        [(-0.48, yf - 0.32, 0.214), (-0.24, yf - 0.34, 0.210), (0.0, yf - 0.34, 0.210),
         ( 0.24, yf - 0.34, 0.210), ( 0.48, yf - 0.32, 0.214)],
        radius=0.027, segments=12, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))

    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_tube_along_points(
            f"Front_Subframe_SideRail_{tag}",
            [(s * 0.44, yf + 0.15, 0.224), (s * 0.39, yf - 0.08, 0.218), (s * 0.46, yf - 0.32, 0.216)],
            radius=0.030, segments=12, samples=16, mat_name="chassis_black", col=col, parent=root_parent
        ))
        for ym_sf, sftag in [(yf + 0.15, "Front"), (yf - 0.32, "Rear")]:
            xm_sf = s * (0.44 if sftag == "Front" else 0.47)
            objs.append(make_cylinder(f"Front_Subframe_Bushing_{sftag}_{tag}", radius=0.032, depth=0.054,
                                      segments=20, axis="Z", location=(xm_sf, ym_sf, 0.224), bevel=0.005,
                                      mat_name="rubber_black", col=col, parent=root_parent))
            objs.append(make_cylinder(f"Front_Subframe_Bolt_{sftag}_{tag}", radius=0.011, depth=0.016,
                                      segments=6, axis="Z", location=(xm_sf, ym_sf, 0.194),
                                      mat_name="machined_steel", col=col, parent=root_parent))
            objs.append(make_tube_along_points(
                f"Front_Subframe_RailStrut_{sftag}_{tag}",
                [(xm_sf, ym_sf, 0.250), (s * 0.465, ym_sf, 0.422 if sftag == "Front" else 0.265)],
                radius=0.018, segments=8, samples=6, mat_name="chassis_black", col=col, parent=root_parent
            ))

        # Гидроопоры двигателя 54° V6 X25XE + алюминиевые лапы к чугунному блоку V6!
        objs.append(make_cylinder(f"Engine_HydroMount_{tag}", radius=0.044, depth=0.080, segments=20,
                                  axis="Z", location=(s * 0.30, yf + 0.03, 0.282), bevel=0.006,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Engine_Mount_AluArm_{tag}",
            [(s * 0.115, yf + 0.03, 0.360), (s * 0.21, yf + 0.03, 0.338), (s * 0.30, yf + 0.03, 0.322)],
            radius=0.022, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Engine_Mount_SubframeFoot_{tag}",
            [(s * 0.30, yf + 0.03, 0.242), (s * 0.39, yf + 0.01, 0.220)],
            radius=0.020, segments=10, samples=8, mat_name="chassis_black", col=col, parent=root_parent
        ))

        # 2. Поворотный кулак (upright) и передняя ступица RWD (без переднего ШРУСа!)
        x_kn = s * (S.X_WHEEL_F - 0.078)
        kn_pts = [
            (x_kn, yf, 0.222),
            (x_kn, yf, S.TIRE_RADIUS),
            (x_kn - s * 0.030, yf - 0.008, 0.470),
        ]
        objs.append(make_tube_along_points(f"Front_Steering_Knuckle_{tag}", kn_pts,
                                           radius=0.026, segments=12, samples=12,
                                           mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_WheelHub_Housing_{tag}", radius=0.056, depth=0.070, segments=24,
                                  axis="X", location=(x_kn + s * 0.018, yf, S.TIRE_RADIUS), bevel=0.005,
                                  mat_name="forged_steel", col=col, parent=root_parent))

        # 3. Классический треугольный нижний рычаг McPherson Opel Omega B (Wishbone + шаровая!)
        objs.append(make_tube_along_points(
            f"Front_LowerWishbone_FrontLeg_{tag}",
            [(s * 0.41, yf + 0.12, 0.224), (s * 0.54, yf + 0.07, 0.224), (x_kn, yf, 0.225)],
            radius=0.021, segments=10, samples=10, mat_name="chassis_black", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Front_LowerWishbone_RearLeg_{tag}",
            [(s * 0.40, yf - 0.16, 0.220), (s * 0.54, yf - 0.08, 0.222), (x_kn, yf, 0.225)],
            radius=0.021, segments=10, samples=10, mat_name="chassis_black", col=col, parent=root_parent
        ))
        objs.append(make_box(f"Front_LowerWishbone_Web_{tag}", size=(0.145, 0.155, 0.020),
                             location=(s * 0.52, yf - 0.02, 0.223), bevel=0.005,
                             mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_BallJoint_{tag}", radius=0.017, depth=0.028,
                                  segments=14, axis="Z", location=(x_kn, yf, 0.232),
                                  mat_name="rubber_black", col=col, parent=root_parent))

        # 4. Передняя амортизационная стойка McPherson с винтовой пружиной в куполе стакана!
        objs.append(make_cylinder(f"Front_Shock_Body_{tag}", radius=0.025, depth=0.27, segments=20,
                                  axis="Z", location=(s * 0.606, yf - 0.006, 0.502), rotation=(0.0, s * 0.15, 0.0),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Shock_Rod_{tag}", radius=0.010, depth=0.14, segments=16,
                                  axis="Z", location=(s * 0.584, yf - 0.002, 0.650), rotation=(0.0, s * 0.15, 0.0),
                                  mat_name="chrome", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Spring_LowerPerch_{tag}", radius=0.064, depth=0.012, segments=24,
                                  axis="Z", location=(s * 0.608, yf - 0.006, 0.445), rotation=(0.0, s * 0.15, 0.0),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Strut_TopMount_{tag}", radius=0.075, depth=0.028, segments=24,
                                  axis="Z", location=(s * 0.572, yf, 0.702),
                                  mat_name="cast_aluminum", col=col, parent=root_parent))
        objs.append(make_coil_spring(f"Front_CoilSpring_{tag}", radius=0.054, wire_radius=0.0072,
                                     height=0.232, turns=6.0, location=(s * 0.592, yf - 0.003, 0.570),
                                     rotation=(0.0, s * 0.15, 0.0), mat_name="chassis_black",
                                     col=col, parent=root_parent))

        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(s * 0.525, yf + 0.20, 0.254), (s * 0.565, yf + 0.09, 0.355), (s * 0.612, yf, 0.440)],
            radius=0.008, segments=8, samples=10, mat_name="forged_steel", col=col, parent=root_parent
        ))

    # 5. Передний стабилизатор поперечной устойчивости
    sway_pts = [
        (-0.525, yf + 0.20, 0.254), (-0.435, yf + 0.265, 0.250), (-0.210, yf + 0.280, 0.246),
        ( 0.210, yf + 0.280, 0.246), ( 0.435, yf + 0.265, 0.250), ( 0.525, yf + 0.20, 0.254),
    ]
    objs.append(make_tube_along_points("Front_AntiRoll_Bar", sway_pts, radius=0.0135, segments=12,
                                       samples=24, mat_name="chassis_black", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_SwayBar_Clamp_{tag}", size=(0.040, 0.050, 0.046),
                             location=(side * 0.435, yf + 0.258, 0.254), bevel=0.006,
                             mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Front_SwayBar_Bracket_{tag}",
            [(side * 0.435, yf + 0.258, 0.272), (side * 0.460, yf + 0.258, 0.425)],
            radius=0.014, segments=8, samples=6, mat_name="chassis_black", col=col, parent=root_parent
        ))

    # 6. Рулевое управление Opel Omega B (рулевой редуктор с шариковой гайкой + центральная тяга + маятник!)
    y_st = yf - 0.175
    z_st = 0.242
    objs.append(make_box("Steering_GearBox_L", size=(0.120, 0.148, 0.130),
                         location=(-0.36, y_st + 0.02, z_st + 0.045), bevel=0.014,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_cylinder("Steering_IdlerArm_Pivot_R", radius=0.026, depth=0.092, segments=16,
                              axis="Z", location=(0.36, y_st + 0.02, z_st + 0.035),
                              mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Steering_CenterLink",
                                       [(-0.36, y_st, z_st), (0.0, y_st - 0.02, z_st - 0.005), (0.36, y_st, z_st)],
                                       radius=0.0135, segments=10, samples=12,
                                       mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Steering_Intermediate_Shaft",
                                       [(-0.36, y_st + 0.02, z_st + 0.102), (-0.36, 0.98, 0.580), (-0.36, 0.84, 0.715)],
                                       radius=0.012, segments=10, samples=10,
                                       mat_name="forged_steel", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(s * 0.32, y_st, z_st), (s * (S.X_WHEEL_F - 0.084), yf - 0.052, 0.262)],
            radius=0.010, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))

    return objs


def _build_rear_omega_semi_trailing_arm_suspension(col, root_parent):
    """
    ФИРМЕННАЯ НЕЗАВИСИМАЯ ЗАДНЯЯ ПОДВЕСКА OPEL OMEGA B НА КОСЫХ РЫЧАГАХ (SEMI-TRAILING ARM, RWD!):
    - Широкая V-образная стальная балка-подрамник задней оси на массивных сайлентблоках (Tonnenlager),
      несущая задний дифференциал (редуктор) строго на оси Y = -1.365!
    - ДВА ДИАГОНАЛЬНЫХ КОСЫХ РЫЧАГА (Semi-Trailing Arms, L и R): каждый качается на двух
      расположенных под углом сайлентблоках балки и охватывает заднюю ступицу!
    - ДВЕ ЗАДНИЕ ПРИВОДНЫЕ ПОЛУОСИ СО ШРУСАМИ от фланцев редуктора (±0.140) к задним ступицам (±0.688)!
    - Раздельные задние миниблок-пружины (Mini-Block Coil Springs) на чашках косых рычагов +
      отдельные наклонные телескопические амортизаторы + задний стабилизатор поперечной устойчивости!
    """
    objs = []
    yr = S.Y_REAR_AXLE       # -1.365 м
    zd = S.Z_DIFF_CENTER     # 0.327 м

    # 1. V-образная балка-подрамник задней оси Opel Omega B (спереди шире к гуммилагерам ±0.50, сзади несёт редуктор!)
    objs.append(make_tube_along_points(
        "Rear_Subframe_MainVBeam",
        [(-0.52, yr + 0.22, 0.258), (-0.28, yr + 0.28, 0.270), (0.0, yr + 0.295, 0.275),
         ( 0.28, yr + 0.28, 0.270), ( 0.52, yr + 0.22, 0.258)],
        radius=0.034, segments=12, samples=26, mat_name="chassis_black", col=col, parent=root_parent
    ))
    # Задний подрамник-траверса крепления задней крышки дифференциала к лонжеронам кузова!
    objs.append(make_tube_along_points(
        "Rear_Subframe_DiffRearCross",
        [(-0.50, yr - 0.20, 0.315), (-0.24, yr - 0.22, 0.326), (0.0, yr - 0.225, 0.328),
         ( 0.24, yr - 0.22, 0.326), ( 0.50, yr - 0.20, 0.315)],
        radius=0.028, segments=12, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_box("Rear_Subframe_DiffMount_Rear", size=(0.145, 0.085, 0.072),
                         location=(0.0, yr - 0.185, zd), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=root_parent))
    objs.append(make_box("Rear_Subframe_DiffMount_Front", size=(0.125, 0.155, 0.068),
                         location=(0.0, yr + 0.185, 0.288), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=root_parent))

    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_tube_along_points(
            f"Rear_Subframe_SideBrace_{tag}",
            [(s * 0.52, yr + 0.22, 0.258), (s * 0.48, yr - 0.20, 0.315)],
            radius=0.024, segments=10, samples=12, mat_name="chassis_black", col=col, parent=root_parent
        ))
        # Массивные резинометаллические сайлентблоки подрамника Omega B (передний Tonnenlager + задняя опора)
        for (xm_b, ym_b, zm_b, btag) in [
            (s * 0.52, yr + 0.22, 0.305, "Front"),
            (s * 0.50, yr - 0.20, 0.358, "Rear"),
        ]:
            objs.append(make_cylinder(f"Rear_Subframe_Bushing_{btag}_{tag}", radius=0.042, depth=0.095,
                                      segments=20, axis="Z", location=(xm_b, ym_b, zm_b), bevel=0.006,
                                      mat_name="rubber_black", col=col, parent=root_parent))

        # 2. Задний корпус ступицы (Rear Hub Carrier)
        x_hub = s * (S.X_WHEEL_R - 0.076)  # ±0.689 м
        objs.append(make_cylinder(f"Rear_HubCarrier_{tag}", radius=0.062, depth=0.088, segments=22,
                                  axis="X", location=(x_hub, yr, zd), bevel=0.006,
                                  mat_name="forged_steel", col=col, parent=root_parent))

        # 3. ФИРМЕННЫЙ КОСОЙ РЫЧАГ OPEL OMEGA B (SEMI-TRAILING ARM — 2 наклонные ветви + штампованное тело + 2 шарнира!)
        # Внутренний шарнир на V-балке (X = ±0.20, Y = yr+0.27) и наружный шарнир (X = ±0.50, Y = yr+0.19) -> косая ось качания!
        p_in_piv  = (s * 0.20, yr + 0.265, 0.272)
        p_out_piv = (s * 0.50, yr + 0.195, 0.260)
        objs.append(make_cylinder(f"Rear_SemiTrailingArm_PivotIn_{tag}", radius=0.026, depth=0.068,
                                  segments=18, axis="X", location=p_in_piv, rotation=(0.0, 0.0, -s * 0.24),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_SemiTrailingArm_PivotOut_{tag}", radius=0.028, depth=0.068,
                                  segments=18, axis="X", location=p_out_piv, rotation=(0.0, 0.0, -s * 0.24),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        # Внутренняя длинная диагональная труба косого рычага (от ±0.20, yr+0.265 диагонально назад к ступице!)
        objs.append(make_tube_along_points(
            f"Rear_SemiTrailingArm_InnerBranch_{tag}",
            [p_in_piv, (s * 0.44, yr + 0.06, 0.272), (x_hub, yr - 0.025, 0.285)],
            radius=0.027, segments=12, samples=14, mat_name="chassis_black", col=col, parent=root_parent
        ))
        # Наружная продольно-косая ветвь косого рычага (от ±0.50, yr+0.195 к ступице!)
        objs.append(make_tube_along_points(
            f"Rear_SemiTrailingArm_OuterBranch_{tag}",
            [p_out_piv, (s * 0.60, yr + 0.08, 0.274), (x_hub, yr + 0.015, 0.285)],
            radius=0.026, segments=12, samples=12, mat_name="chassis_black", col=col, parent=root_parent
        ))
        # Штампованная усиливающая перемычка-чашка косого рычага под пружину!
        objs.append(make_box(f"Rear_SemiTrailingArm_BodyWeb_{tag}", size=(0.24, 0.19, 0.032),
                             location=(s * 0.51, yr + 0.055, 0.272), rotation=(0.0, 0.0, -s * 0.26),
                             bevel=0.008, mat_name="chassis_black", col=col, parent=root_parent))
        # Кронштейн крепления ступицы к косому рычагу (0 mm BVH!)
        objs.append(make_box(f"Rear_SemiTrailingArm_HubFlange_{tag}", size=(0.065, 0.125, 0.105),
                             location=(x_hub - s * 0.015, yr, zd - 0.015), bevel=0.008,
                             mat_name="chassis_black", col=col, parent=root_parent))
        # Доп. тяга схождения (Omega B имеет короткую подруливающую тягу задней оси!)
        objs.append(make_tube_along_points(
            f"Rear_ToeControl_Link_{tag}",
            [(s * 0.48, yr - 0.18, 0.312), (x_hub, yr - 0.06, 0.302)],
            radius=0.013, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))

        # 4. ЗАДНИЕ ПРИВОДНЫЕ ПОЛУОСИ СО ШРУСАМИ (RWD: от редуктора ±0.140 к задним ступицам ±0.689!)
        objs.append(make_cylinder(f"Rear_CV_AxleShaft_{tag}", radius=0.016, depth=0.44, segments=16,
                                  axis="X", location=(s * 0.415, yr, zd),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_InnerJoint_{tag}", radius=0.050, depth=0.046, segments=20,
                                  axis="X", location=(s * 0.156, yr, zd), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_InnerBoot_{tag}", radius=0.044, r_top=0.022, depth=0.084,
                                  segments=18, axis="X", location=(s * 0.216, yr, zd),
                                  rotation=(0.0, 0.0, math.pi if side < 0 else 0.0),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_OuterJoint_{tag}", radius=0.046, depth=0.054, segments=20,
                                  axis="X", location=(s * 0.642, yr, zd), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_OuterBoot_{tag}", radius=0.042, r_top=0.022, depth=0.084,
                                  segments=18, axis="X", location=(s * 0.582, yr, zd),
                                  rotation=(0.0, 0.0, 0.0 if side < 0 else math.pi),
                                  mat_name="rubber_black", col=col, parent=root_parent))

        # 5. РАЗДЕЛЬНЫЕ задние миниблок-пружины на чашках косых рычагов + телескопические амортизаторы!
        objs.append(make_cylinder(f"Rear_Spring_LowerPerch_{tag}", radius=0.058, depth=0.014, segments=22,
                                  axis="Z", location=(s * 0.51, yr + 0.055, 0.292),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_coil_spring(f"Rear_MiniBlock_Spring_{tag}", radius=0.052, wire_radius=0.0078,
                                     height=0.200, turns=5.5, location=(s * 0.51, yr + 0.055, 0.392),
                                     mat_name="chassis_black", col=col, parent=root_parent, r_end_taper=0.78))
        objs.append(make_cylinder(f"Rear_Spring_UpperCup_{tag}", radius=0.056, depth=0.024, segments=22,
                                  axis="Z", location=(s * 0.51, yr + 0.055, 0.495),
                                  mat_name="rubber_black", col=col, parent=root_parent))

        objs.append(make_cylinder(f"Rear_Shock_Body_{tag}", radius=0.024, depth=0.27, segments=18,
                                  axis="Z", location=(s * 0.612, yr - 0.072, 0.425),
                                  rotation=(0.14, 0.0, 0.0), mat_name="chassis_black",
                                  col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_Shock_Rod_{tag}", radius=0.009, depth=0.14, segments=14,
                                  axis="Z", location=(s * 0.612, yr - 0.050, 0.598),
                                  rotation=(0.14, 0.0, 0.0), mat_name="chrome",
                                  col=col, parent=root_parent))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.070, 0.095, 0.042),
                             location=(s * 0.612, yr - 0.040, 0.662), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=root_parent))

        objs.append(make_tube_along_points(
            f"Rear_SwayBar_EndLink_{tag}",
            [(s * 0.535, yr - 0.14, 0.285), (s * 0.545, yr - 0.17, 0.242)],
            radius=0.007, segments=8, samples=6, mat_name="forged_steel", col=col, parent=root_parent
        ))

    # Задний стабилизатор поперечной устойчивости (огибает редуктор сзади!)
    r_sway = [
        (-0.545, yr - 0.17, 0.242), (-0.34, yr - 0.225, 0.252), (0.0, yr - 0.240, 0.258),
        ( 0.34, yr - 0.225, 0.252), ( 0.545, yr - 0.17, 0.242),
    ]
    objs.append(make_tube_along_points("Rear_AntiRoll_Bar", r_sway, radius=0.011, segments=10,
                                       samples=20, mat_name="chassis_black", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Rear_SwayBar_Clamp_{tag}", size=(0.036, 0.044, 0.072),
                             location=(side * 0.34, yr - 0.222, 0.288), bevel=0.005,
                             mat_name="rubber_black", col=col, parent=root_parent))

    return objs


def _build_v6_exhaust_and_fuel_system(col, root_parent):
    """
    ВЫХЛОПНАЯ СИСТЕМА OPEL OMEGA B 2.5 V6 (X25XE):
    - ДВА даунпайпа (от левого и правого выпускных коллекторов 54° V6) -> ДВА катализатора ->
      центральный двойной резонатор в тоннеле (ниже кардана с теплоэкраном!) ->
      обход заднего редуктора и ниши запаски слева ->
      задний овальный глушитель СЛЕВА (Y = -2.06, строго ВНУТРИ контура заднего бампера -2.558!) ->
      ДВОЙНОЙ ХРОМИРОВАННЫЙ ВЫХЛОП СЛЕВА (аккуратно в вырезе нижней юбки бампера, 0 клиппинга!)
    - Седлообразный топливный бак 75 л + заливная горловина + топливные и тормозные магистрали!
    """
    objs = []

    # 1. Два даунпайпа и два катализатора (по одному на каждый полублок 54° V6!)
    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        dp_pts = [
            (s * 0.285, 1.24, 0.41),
            (s * 0.255, 1.08, 0.270),
            (s * 0.185, 0.84, 0.214),
            (s * 0.125, 0.56, 0.212),
            (s * 0.085, 0.28, 0.218),
            (s * 0.068, 0.04, 0.224),
        ]
        objs.append(make_tube_along_points(f"Exhaust_V6_Downpipe_{tag}", dp_pts, radius=0.023,
                                           segments=14, samples=22, mat_name="exhaust_steel",
                                           col=col, parent=root_parent))
        objs.append(make_cylinder(f"Exhaust_V6_Cat_{tag}", radius=0.042, depth=0.24, segments=22,
                                  axis="Y", location=(s * 0.180, 0.84, 0.214), rotation=(0.06, 0.0, -s * 0.18),
                                  bevel=0.011, mat_name="exhaust_steel", col=col, parent=root_parent))

    # Центральный резонатор V6 под карданным валом + алюминиевый теплоэкран тоннеля
    objs.append(make_box("Exhaust_V6_Center_Resonator", size=(0.225, 0.46, 0.078),
                         location=(0.0, -0.15, 0.226), bevel=0.026,
                         mat_name="exhaust_steel", col=col, parent=root_parent))
    objs.append(make_box("Exhaust_Tunnel_HeatShield", size=(0.25, 1.56, 0.012),
                         location=(0.0, -0.14, 0.374), bevel=0.004,
                         mat_name="heat_shield", col=col, parent=root_parent))

    # Задняя выхлопная труба (уходит налево мимо заднего редуктора и ниши запаски к левому глушителю!)
    rear_pipe_l = [
        (-0.075, -0.35, 0.226),
        (-0.105, -0.68, 0.226),
        (-0.245, -1.02, 0.236),
        (-0.375, -1.32, 0.252),
        (-0.445, -1.66, 0.268),
        (-0.515, -1.90, 0.274),
    ]
    objs.append(make_tube_along_points("Exhaust_V6_RearPipe_L", rear_pipe_l, radius=0.026,
                                       segments=14, samples=26, mat_name="exhaust_steel",
                                       col=col, parent=root_parent))

    # Задний овальный глушитель СЛЕВА (X = -0.515, Y = -2.06, длина 0.36 -> задний торец -2.24, СТРОГО ВНУТРИ БАМПЕРА!)
    muf_o = make_cylinder("Exhaust_V6_RearMuffler_L", radius=0.100, depth=0.36, segments=24,
                          axis="Y", location=(-0.515, -2.06, 0.274), bevel=0.018,
                          mat_name="exhaust_steel", col=col, parent=root_parent)
    muf_o.scale = (1.02, 1.0, 0.62)
    objs.append(muf_o)
    objs.append(make_box("Exhaust_V6_MufflerHanger_L", size=(0.028, 0.042, 0.115),
                         location=(-0.515, -2.06, 0.356), bevel=0.004,
                         mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Exhaust_Rear_HeatShield_L", size=(0.24, 0.42, 0.010),
                         location=(-0.515, -2.06, 0.348), bevel=0.004,
                         mat_name="heat_shield", col=col, parent=root_parent))

    # ДВОЙНОЙ ХРОМИРОВАННЫЙ ВЫХЛОП СЛЕВА (фирменная деталь 2.5 V6 Omega B2, строго в вырезе бампера, 0 клиппинга!)
    for x_tip, ttag in [(-0.478, "Inner"), (-0.552, "Outer")]:
        tip_pts = [
            (x_tip, -2.22, 0.260),
            (x_tip, -2.33, 0.242),
            (x_tip, -2.442, 0.236),
        ]
        objs.append(make_tube_along_points(f"Exhaust_V6_ChromeTip_{ttag}", tip_pts, radius=0.022,
                                           segments=20, samples=10, cap_ends=False,
                                           mat_name="chrome", col=col, parent=root_parent))
        objs.append(make_hollow_cylinder(f"Exhaust_V6_ChromeTipRim_{ttag}", r_outer=0.024, r_inner=0.020,
                                         depth=0.055, segments=24, axis="Y",
                                         location=(x_tip, -2.425, 0.236),
                                         mat_name="chrome", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Exhaust_V6_TipBore_{ttag}", radius=0.0195, depth=0.016, segments=18,
                                  axis="Y", location=(x_tip, -2.435, 0.236),
                                  mat_name="rubber_black", col=col, parent=root_parent))

    # 2. Седлообразный топливный бак 75 л Opel Omega B (под полом и задним сиденьем над карданом!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Fuel_Tank_Saddle_{tag}", size=(0.38, 0.29, 0.100),
                             location=(side * 0.35, -1.08, 0.246), bevel=0.026, bevel_segs=3,
                             mat_name="hdpe_tank", col=col, parent=root_parent))
        objs.append(make_box(f"Fuel_Tank_Strap_{tag}", size=(0.036, 0.31, 0.008),
                             location=(side * 0.35, -1.08, 0.194), bevel=0.002,
                             mat_name="chassis_black", col=col, parent=root_parent))
    objs.append(make_box("Fuel_Tank_SaddleBridge", size=(0.42, 0.25, 0.042),
                         location=(0.0, -1.08, 0.332), bevel=0.012,
                         mat_name="hdpe_tank", col=col, parent=root_parent))
    filler_pts = [
        (0.52, -1.10, 0.28), (0.66, -1.42, 0.46), (0.76, -1.76, 0.72), (0.81, -1.860, 0.790),
    ]
    objs.append(make_tube_along_points("Fuel_Filler_Pipe", filler_pts, radius=0.023, segments=12,
                                       samples=16, mat_name="hdpe_tank", col=col, parent=root_parent))

    # 3. Топливные и тормозные магистрали вдоль днища
    for dx_l, col_m, lname, mid_rear, end_pt in [
        ( 0.34, "rubber_black", "Fuel_Line_Supply",  ( 0.34, -0.86, 0.200), ( 0.34, -1.06, 0.248)),
        ( 0.37, "rubber_black", "Fuel_Line_Return",  ( 0.37, -0.86, 0.200), ( 0.37, -1.06, 0.248)),
        (-0.34, "copper",       "Brake_Line_RearL",  (-0.38, -1.16, 0.285), (-0.58, -1.34, 0.325)),
        (-0.31, "copper",       "Brake_Line_RearR",  (-0.30, -1.16, 0.288), ( 0.58, -1.34, 0.325)),
    ]:
        pts_l = [(dx_l, 1.06, 0.30), (dx_l, 0.74, 0.198), (dx_l, -0.76, 0.198), mid_rear, end_pt]
        objs.append(make_tube_along_points(lname, pts_l, radius=0.0040, segments=6, samples=22,
                                           mat_name=col_m, col=col, parent=root_parent))

    return objs


def build_chassis_and_suspension(root_parent):
    col_ch = get_or_create_collection("03_Chassis_Underbody")
    col_su = get_or_create_collection("04_Suspension_Steering_Brakes")
    _build_unibody_and_underbody(col_ch, root_parent)
    _build_front_mcpherson_rwd_suspension(col_su, root_parent)
    _build_rear_omega_semi_trailing_arm_suspension(col_su, root_parent)
    _build_v6_exhaust_and_fuel_system(col_ch, root_parent)
