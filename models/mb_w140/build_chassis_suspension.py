# -*- coding: utf-8 -*-
"""
Шасси, несущее днище RWD, фирменная ходовая и выхлоп V8 Mercedes-Benz S-Class W140 (S 500):
- Несущее днище с глубоким тоннелем под 5-АКПП 722.6 и карданный вал, силовые лонжероны,
  моторный щит, перегородка plenum, передний телевизор, усилители бамперов, ниша запаски
  (строго внутри контура заднего бампера, Y_well = -2.10 -> край -2.472 < -2.693!) и подкрылки;
- ПЕРЕДНЯЯ 2-РЫЧАЖНАЯ ПОДВЕСКА W140 (Double Wishbone!): массивный подрамник с гидроопорами V8,
  верхние А-образные рычаги, мощные нижние треугольные рычаги, раздельные винтовые пружины и
  амортизаторы, высокие поворотные кулаки, передний стабилизатор и рулевой редуктор со средней тягой!
- ЗАДНЯЯ 5-РЫЧАЖНАЯ ПОДВЕСКА 'RAUMLENKERACHSE' MERCEDES-BENZ (RWD!):
  мощный задний подрамник на 4 подушках (несёт редуктор HAG 210!), 5 независимых рычагов на
  каждую сторону (нижний пружинный рычаг + тяга схождения + 3 верхних/поперечных рычага!),
  раздельные пружины и амортизаторы, задний стабилизатор + 2 ЗАДНИЕ ПОЛУОСИ СО ШРУСАМИ!
- ДВОЙНАЯ (левая + правая) выхлопная система V8 M119: 2 даунпайпа -> 2 катализатора ->
  2 средних глушителя/резонатора -> сведена в аккуратную большую ЗАДНЮЮ БАНКУ СЛЕВА
  (строго внутри днища и контура заднего бампера, 0 клиппинга!);
- Безопасный 100-литровый топливный бак Mercedes W140 (перед багажником над задней осью!) + магистрали!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, create_mesh_object, build_grid_bmesh,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    make_coil_spring, add_solidify,
)


def _build_unibody_and_underbody(col, root_parent):
    """Несущее днище RWD W140, лонжероны, моторный щит, стаканы, телевизор, ниша запаски и подкрылки."""
    objs = []

    # 1. Днище кузова (Y = -1.66 .. +1.055, строго по BS.eval_floorpan_z!)
    x_prof = [-0.84, -0.76, -0.60, -0.36, -0.20, -0.150, -0.082, 0.0, 0.082, 0.150, 0.20, 0.36, 0.60, 0.76, 0.84]
    g_floor = []
    for iy in range(20):
        y = -1.66 + (S.Y_FIREWALL - (-1.66)) * iy / 19.0
        g_floor.append([Vector((x, y, BS.eval_floorpan_z(x, y))) for x in x_prof])
    fl_obj = create_mesh_object("Underbody_Floorpan", build_grid_bmesh(g_floor),
                                mat_name="underbody_coating", col=col, parent=root_parent,
                                smooth=True, edge_split_deg=45.0)
    add_solidify(fl_obj, thickness=0.016, offset=-1.0)
    objs.append(fl_obj)

    # 2. Металлический пол багажника с круглым вырезом R=0.372 строго ВНУТРИ контура бампера (Y_well = -2.10 -> край -2.472!)
    g_deck = []
    n_d = 36
    x_hlf, y_c_w, y_min_d, y_max_d, z_d = 0.62, -2.10, -2.515, -1.66, 0.494
    for k in range(n_d):
        a = 2.0 * math.pi * k / n_d
        ca, sa = math.cos(a), math.sin(a)
        p_in = Vector((0.372 * ca, y_c_w + 0.372 * sa, z_d))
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

    # Штампованная ниша запаски (дно на Z=0.260, строго внутри заднего бампера Y > -2.472!)
    g_well = []
    w_prof = [(0.372, 0.492), (0.358, 0.465), (0.334, 0.355), (0.308, 0.275), (0.288, 0.262), (0.012, 0.260)]
    for k in range(36):
        a = 2.0 * math.pi * k / 36.0
        ca, sa = math.cos(a), math.sin(a)
        g_well.append([Vector((pr * ca, y_c_w + pr * sa, pz)) for (pr, pz) in w_prof])
    objs.append(create_mesh_object("Spare_Wheel_Well_Stamped",
                                   build_grid_bmesh(g_well, closed_u=True, closed_v=False),
                                   mat_name="underbody_coating", col=col, parent=root_parent,
                                   smooth=True, edge_split_deg=42.0))
    for ang_r in [0.0, math.pi / 2.0]:
        objs.append(make_box(f"Spare_Well_Rib_{int(math.degrees(ang_r))}", size=(0.46, 0.022, 0.010),
                             location=(0.0, y_c_w, 0.258), rotation=(0.0, 0.0, ang_r), bevel=0.003,
                             mat_name="underbody_coating", col=col, parent=root_parent))
    objs.append(make_cylinder("Spare_Well_DrainPlug", radius=0.022, depth=0.008, segments=16,
                              axis="Z", location=(0.0, y_c_w, 0.256),
                              mat_name="rubber_black", col=col, parent=root_parent))

    # 3. Силовые продольные лонжероны + белые купола верхних опор амортизаторов W140 + брызговики + подкрылки
    for side, tag in [(-1, "L"), (1, "R")]:
        rail_pts = [
            (side * 0.51,  2.22, 0.45),
            (side * 0.51,  1.62, 0.45),
            (side * 0.54,  1.08, 0.26),
            (side * 0.56,  0.74, 0.192),
            (side * 0.56, -1.06, 0.192),
            (side * 0.53, -1.52, 0.368),
            (side * 0.51, -2.47, 0.420),
        ]
        objs.append(make_tube_along_points(f"Chassis_FrameRail_{tag}", rail_pts,
                                           radius=0.025, segments=8, samples=36,
                                           mat_name="underbody_coating", col=col, parent=root_parent))
        objs.append(make_box(f"EngineBay_FrameRail_White_{tag}", size=(0.080, 1.08, 0.090),
                             location=(side * 0.515, 1.64, 0.455), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=root_parent))

        # Белые купола передних амортизаторов и пружин двухрычажки W140 (широко разнесены под 90° V8!)
        g_twr = []
        twr_prof = [(0.135, 0.495), (0.124, 0.580), (0.108, 0.675), (0.094, 0.742),
                    (0.078, 0.754), (0.036, 0.754), (0.034, 0.742)]
        for k in range(28):
            a = 2.0 * math.pi * k / 28.0
            ca, sa = math.cos(a), math.sin(a)
            g_twr.append([Vector((side * 0.615 + pr * ca, S.Y_FRONT_AXLE + pr * sa, pz)) for (pr, pz) in twr_prof])
        objs.append(create_mesh_object(f"EngineBay_ShockTower_{tag}",
                                       build_grid_bmesh(g_twr, closed_u=True, closed_v=False),
                                       mat_name="paint_white_inner", col=col, parent=root_parent,
                                       smooth=True, edge_split_deg=42.0))
        objs.append(make_hollow_cylinder(f"EngineBay_ShockMountRing_{tag}", r_outer=0.068, r_inner=0.032,
                                         depth=0.006, segments=24, axis="Z",
                                         location=(side * 0.615, S.Y_FRONT_AXLE, 0.756),
                                         mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"EngineBay_ShockCap_{tag}", radius=0.033, depth=0.014, segments=20,
                                  axis="Z", location=(side * 0.615, S.Y_FRONT_AXLE, 0.758), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_box(f"EngineBay_InnerFenderApron_{tag}", size=(0.032, 1.02, 0.24),
                             location=(side * 0.725, 1.60, 0.625), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=root_parent))

        # Подкрылки (передние и задние)
        for (y_ax, r_a, wtag, dx_list) in [
            (S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "Front", [0.022, 0.138, 0.255]),
            (S.Y_REAR_AXLE,  S.ARCH_RADIUS_R, "Rear",  [0.022, 0.125, 0.220]),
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
    objs.append(make_box("Chassis_Main_Firewall", size=(1.60, 0.026, 0.61),
                         location=(0.0, S.Y_FIREWALL, 0.575), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    objs.append(make_box("Chassis_Plenum_FalseFirewall", size=(1.48, 0.022, 0.26),
                         location=(0.0, S.Y_PLENUM_WALL, 0.695), bevel=0.005,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Plenum_Upper_RubberSeal",
                                       [(-0.72, S.Y_PLENUM_WALL, 0.828), (0.0, S.Y_PLENUM_WALL + 0.015, 0.828),
                                        (0.72, S.Y_PLENUM_WALL, 0.828)],
                                       radius=0.010, segments=10, samples=16,
                                       mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Chassis_Plenum_Floor", size=(1.50, 0.140, 0.016),
                         location=(0.0, 1.115, 0.615), bevel=0.003,
                         mat_name="paint_white_inner", col=col, parent=root_parent))

    # 5. Передний «телевизор» (lock carrier) + усилители бамперов (строго внутри бамперов!)
    objs.append(make_box("Front_LockCarrier_TopBeam", size=(1.04, 0.074, 0.044),
                         location=(0.0, 2.185, 0.695), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Front_LockCarrier_BotBeam", size=(1.18, 0.068, 0.048),
                         location=(0.0, 2.205, 0.255), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_LockCarrier_Side_{tag}", size=(0.076, 0.082, 0.45),
                             location=(side * 0.495, 2.195, 0.475), bevel=0.006,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
        objs.append(make_box(f"Front_Bumper_CrashBox_{tag}", size=(0.064, 0.095, 0.074),
                             location=(side * 0.465, 2.240, 0.458), bevel=0.005,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
        objs.append(make_box(f"Front_Hood_Latch_Lock_{tag}", size=(0.068, 0.052, 0.056),
                             location=(side * 0.30, 2.215, 0.692), bevel=0.005,
                             mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_box("Front_Bumper_CrashBar", size=(1.08, 0.048, 0.078),
                         location=(0.0, 2.285, 0.458), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Rear_Bumper_CrashBar", size=(1.08, 0.046, 0.074),
                         location=(0.0, -2.525, 0.462), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=root_parent))

    # 6. Аэродинамические щитки днища вдоль порогов
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Underbody_AeroShield_{tag}", size=(0.40, 1.84, 0.010),
                             location=(side * 0.47, -0.10, 0.186), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=root_parent))

    return objs


def _build_front_w140_double_wishbone_suspension(col, root_parent):
    """
    ПЕРЕДНЯЯ 2-РЫЧАЖНАЯ ПОДВЕСКА MERCEDES-BENZ W140 (Double Wishbone Front Axle, RWD!):
    - Мощный передний подрамник на 4 подушках с гидроопорами V8 M119;
    - Нижний мощный треугольный А-рычаг + ВЕРХНИЙ А-образный рычаг (классика двухрычажки W140!);
    - Раздельные винтовая пружина и газовый амортизатор, высокий кованый поворотный кулак;
    - Передний стабилизатор + шарико-винтовой рулевой редуктор Mercedes с трапецией (0 передних полуосей!).
    """
    objs = []
    yf = S.Y_FRONT_AXLE  # +1.520 м

    # 1. Передний подрамник W140
    objs.append(make_tube_along_points(
        "Front_Subframe_FrontCross",
        [(-0.49, yf + 0.14, 0.228), (-0.28, yf + 0.18, 0.214), (0.0, yf + 0.19, 0.212),
         ( 0.28, yf + 0.18, 0.214), ( 0.49, yf + 0.14, 0.228)],
        radius=0.032, segments=12, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_tube_along_points(
        "Front_Subframe_RearCross",
        [(-0.52, yf - 0.34, 0.218), (-0.26, yf - 0.36, 0.214), (0.0, yf - 0.36, 0.214),
         ( 0.26, yf - 0.36, 0.214), ( 0.52, yf - 0.34, 0.218)],
        radius=0.030, segments=12, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))

    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_tube_along_points(
            f"Front_Subframe_SideRail_{tag}",
            [(s * 0.48, yf + 0.15, 0.230), (s * 0.43, yf - 0.08, 0.220), (s * 0.50, yf - 0.34, 0.220)],
            radius=0.033, segments=12, samples=16, mat_name="chassis_black", col=col, parent=root_parent
        ))
        for ym_sf, sftag in [(yf + 0.15, "Front"), (yf - 0.34, "Rear")]:
            xm_sf = s * (0.48 if sftag == "Front" else 0.51)
            objs.append(make_cylinder(f"Front_Subframe_Bushing_{sftag}_{tag}", radius=0.035, depth=0.056,
                                      segments=20, axis="Z", location=(xm_sf, ym_sf, 0.230), bevel=0.005,
                                      mat_name="rubber_black", col=col, parent=root_parent))
            objs.append(make_tube_along_points(
                f"Front_Subframe_RailStrut_{sftag}_{tag}",
                [(xm_sf, ym_sf, 0.256), (s * 0.51, ym_sf, 0.440 if sftag == "Front" else 0.268)],
                radius=0.018, segments=8, samples=6, mat_name="chassis_black", col=col, parent=root_parent
            ))

        # Гидроопоры двигателя V8 M119 + алюминиевые лапы к полублокам V8!
        objs.append(make_cylinder(f"Engine_HydroMount_{tag}", radius=0.048, depth=0.084, segments=20,
                                  axis="Z", location=(s * 0.35, yf + 0.04, 0.290), bevel=0.006,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Engine_Mount_AluArm_{tag}",
            [(s * 0.150, yf + 0.04, 0.372), (s * 0.26, yf + 0.04, 0.348), (s * 0.35, yf + 0.04, 0.330)],
            radius=0.024, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Engine_Mount_SubframeFoot_{tag}",
            [(s * 0.35, yf + 0.04, 0.248), (s * 0.43, yf + 0.02, 0.224)],
            radius=0.022, segments=10, samples=6, mat_name="chassis_black", col=col, parent=root_parent
        ))

        # 2. Кованый поворотный кулак (Spindle/Knuckle) + ДВА ПОПЕРЕЧНЫХ ТРЕУГОЛЬНЫХ РЫЧАГА (Нижний + Верхний!)
        x_kn = s * (S.X_WHEEL_F - 0.086)
        objs.append(make_cylinder(f"Front_SteeringKnuckle_Hub_{tag}", radius=0.056, depth=0.072, segments=22,
                                  axis="X", location=(x_kn, yf, S.TIRE_RADIUS), bevel=0.005,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Front_SteeringKnuckle_Upright_{tag}",
            [(x_kn, yf, 0.252), (x_kn, yf, 0.344), (x_kn - s * 0.036, yf, 0.548)],
            radius=0.022, segments=10, samples=10, mat_name="forged_steel", col=col, parent=root_parent
        ))
        # Нижний треугольный А-рычаг W140 (2 мощные ветви + пружинная чашка!)
        objs.append(make_tube_along_points(
            f"Front_LowerWishbone_FrontLeg_{tag}",
            [(s * 0.45, yf + 0.14, 0.235), (s * 0.59, yf + 0.07, 0.244), (x_kn, yf + 0.015, 0.255)],
            radius=0.022, segments=10, samples=10, mat_name="forged_steel", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Front_LowerWishbone_RearLeg_{tag}",
            [(s * 0.47, yf - 0.22, 0.232), (s * 0.60, yf - 0.11, 0.244), (x_kn, yf - 0.015, 0.255)],
            radius=0.022, segments=10, samples=10, mat_name="forged_steel", col=col, parent=root_parent
        ))
        objs.append(make_box(f"Front_LowerWishbone_SpringSeat_{tag}", size=(0.135, 0.135, 0.022),
                             location=(s * 0.595, yf, 0.256), bevel=0.006,
                             mat_name="forged_steel", col=col, parent=root_parent))
        # ВЕРХНИЙ А-образный рычаг двухрычажной подвески Mercedes W140!
        objs.append(make_tube_along_points(
            f"Front_UpperWishbone_FrontLeg_{tag}",
            [(s * 0.525, yf + 0.12, 0.535), (x_kn - s * 0.036, yf, 0.548)],
            radius=0.014, segments=10, samples=8, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Front_UpperWishbone_RearLeg_{tag}",
            [(s * 0.525, yf - 0.12, 0.535), (x_kn - s * 0.036, yf, 0.548)],
            radius=0.014, segments=10, samples=8, mat_name="cast_aluminum", col=col, parent=root_parent
        ))

        # 3. Раздельная винтовая пружина и газовый амортизатор передней двухрычажки W140!
        objs.append(make_coil_spring(f"Front_CoilSpring_{tag}", radius=0.056, wire_radius=0.0080,
                                     height=0.255, turns=6.5, location=(s * 0.595, yf + 0.020, 0.405),
                                     rotation=(0.0, s * 0.06, 0.0), mat_name="chassis_black",
                                     col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Shock_Body_{tag}", radius=0.026, depth=0.31, segments=18,
                                  axis="Z", location=(s * 0.605, yf - 0.015, 0.455),
                                  rotation=(0.0, s * 0.08, 0.0), mat_name="chassis_black",
                                  col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Shock_Rod_{tag}", radius=0.010, depth=0.16, segments=14,
                                  axis="Z", location=(s * 0.612, yf - 0.015, 0.675),
                                  rotation=(0.0, s * 0.08, 0.0), mat_name="chrome",
                                  col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(s * 0.555, yf + 0.12, 0.255), (s * 0.555, yf + 0.17, 0.305)],
            radius=0.008, segments=8, samples=6, mat_name="forged_steel", col=col, parent=root_parent
        ))

    # 4. Передний стабилизатор + рулевой редуктор Mercedes W140 со средней тягой и рулевыми тягами!
    f_sway = [
        (-0.555, yf + 0.17, 0.305), (-0.42, yf + 0.22, 0.265), (0.0, yf + 0.23, 0.262),
        ( 0.42, yf + 0.22, 0.265), ( 0.555, yf + 0.17, 0.305),
    ]
    objs.append(make_tube_along_points("Front_AntiRoll_Bar", f_sway, radius=0.014, segments=10,
                                       samples=22, mat_name="chassis_black", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_SwayBar_Clamp_{tag}", size=(0.042, 0.048, 0.068),
                             location=(side * 0.38, yf + 0.21, 0.242), bevel=0.005,
                             mat_name="rubber_black", col=col, parent=root_parent))

    y_st, z_st = yf - 0.22, 0.265
    objs.append(make_box("Steering_RecircBallBox_L", size=(0.135, 0.155, 0.125),
                         location=(-0.44, y_st + 0.04, z_st + 0.065), bevel=0.014,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Steering_Column_IntermediateShaft",
                                       [(-0.44, y_st + 0.04, z_st + 0.12), (-0.40, 1.05, 0.54)],
                                       radius=0.012, segments=10, samples=8, mat_name="forged_steel",
                                       col=col, parent=root_parent))
    objs.append(make_cylinder("Steering_CenterDragLink", radius=0.013, depth=0.72, segments=14,
                              axis="X", location=(0.0, y_st, z_st),
                              mat_name="forged_steel", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_tube_along_points(
            f"Steering_PitmanIdlerArm_{tag}",
            [(s * 0.44, y_st + 0.04, z_st + 0.065 if side < 0 else z_st + 0.03),
             (s * 0.36, y_st, z_st)],
            radius=0.015, segments=10, samples=6, mat_name="forged_steel", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(s * 0.36, y_st, z_st), (s * (S.X_WHEEL_F - 0.088), yf - 0.055, 0.268)],
            radius=0.010, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))

    return objs


def _build_rear_raumlenkerachse_5link(col, root_parent):
    """
    ЛЕГЕНДАРНАЯ 5-РЫЧАЖНАЯ ЗАДНЯЯ ПОДВЕСКА MERCEDES-BENZ 'RAUMLENKERACHSE' (RWD!):
    - Широкий задний подрамник на 4 подушках, несущий массивный редуктор HAG 210!
    - ДВЕ ЗАДНИЕ ПРИВОДНЫЕ ПОЛУОСИ СО ШРУСАМИ от фланцев редуктора к задним ступицам!
    - РОВНО ПЯТЬ независимых рычагов на каждую сторону:
      1. Нижний пружинный рычаг (Federlenker);
      2. Передняя нижняя продольная тяга (Schubstrebe);
      3. Задняя тяга схождения (Spurstange);
      4. Верхний передний рычаг развала (Sturzstrebe);
      5. Верхний задний направляющий рычаг (Zugstrebe)!
    - Раздельные задняя винтовая пружина и газовый амортизатор + задний стабилизатор!
    """
    objs = []
    yr = S.Y_REAR_AXLE       # -1.520 м
    zd = S.Z_DIFF_CENTER     # 0.344 м

    # 1. Широкий стальной задний подрамник Raumlenkerachse
    objs.append(make_tube_along_points(
        "Rear_Subframe_FrontCross",
        [(-0.55, yr + 0.25, 0.268), (-0.28, yr + 0.28, 0.278), (0.0, yr + 0.285, 0.280),
         ( 0.28, yr + 0.28, 0.278), ( 0.55, yr + 0.25, 0.268)],
        radius=0.032, segments=12, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_tube_along_points(
        "Rear_Subframe_RearCross",
        [(-0.53, yr - 0.22, 0.328), (-0.24, yr - 0.24, 0.340), (0.0, yr - 0.245, 0.344),
         ( 0.24, yr - 0.24, 0.340), ( 0.53, yr - 0.22, 0.328)],
        radius=0.030, segments=12, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_box("Rear_Subframe_DiffMount_Rear", size=(0.150, 0.088, 0.078),
                         location=(0.0, yr - 0.200, zd), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=root_parent))
    objs.append(make_box("Rear_Subframe_DiffMount_Front", size=(0.128, 0.148, 0.070),
                         location=(0.0, yr + 0.180, 0.296), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=root_parent))

    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_tube_along_points(
            f"Rear_Subframe_SideRail_{tag}",
            [(s * 0.55, yr + 0.25, 0.268), (s * 0.47, yr, 0.288), (s * 0.53, yr - 0.22, 0.328)],
            radius=0.033, segments=12, samples=14, mat_name="chassis_black", col=col, parent=root_parent
        ))
        for (xm_b, ym_b, zm_b, btag) in [
            (s * 0.55, yr + 0.25, 0.312, "Front"),
            (s * 0.53, yr - 0.22, 0.368, "Rear"),
        ]:
            objs.append(make_cylinder(f"Rear_Subframe_MountBushing_{btag}_{tag}", radius=0.042, depth=0.096,
                                      segments=20, axis="Z", location=(xm_b, ym_b, zm_b), bevel=0.006,
                                      mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_box(f"Rear_Subframe_LinkTower_{tag}", size=(0.072, 0.26, 0.168),
                             location=(s * 0.485, yr + 0.02, 0.358), bevel=0.008,
                             mat_name="chassis_black", col=col, parent=root_parent))

        # 2. Задняя ступица / кулак Raumlenkerachse
        x_hub = s * (S.X_WHEEL_R - 0.080)
        objs.append(make_cylinder(f"Rear_HubCarrier_{tag}", radius=0.066, depth=0.090, segments=22,
                                  axis="X", location=(x_hub, yr, zd), bevel=0.006,
                                  mat_name="cast_aluminum", col=col, parent=root_parent))
        objs.append(make_box(f"Rear_HubCarrier_ArmEar_{tag}", size=(0.055, 0.115, 0.165),
                             location=(x_hub, yr, zd), bevel=0.010,
                             mat_name="cast_aluminum", col=col, parent=root_parent))

        # 3. ПЯТЬ НЕЗАВИСИМЫХ РЫЧАГОВ 'RAUMLENKERACHSE' НА КАЖДУЮ СТОРОНУ!
        # Рычаг 1: Нижний пружинный рычаг (Federlenker)
        objs.append(make_box(f"Rear_5Link_1_SpringArm_{tag}", size=(0.245, 0.082, 0.030),
                             location=(s * 0.59, yr - 0.01, 0.268), bevel=0.008,
                             mat_name="forged_steel", col=col, parent=root_parent))
        # Рычаг 2: Передняя нижняя продольная тяга (Schubstrebe)
        objs.append(make_tube_along_points(
            f"Rear_5Link_2_ThrustArm_{tag}",
            [(s * 0.48, yr + 0.19, 0.278), (x_hub, yr + 0.048, 0.280)],
            radius=0.015, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))
        # Рычаг 3: Задняя тяга схождения (Spurstange)
        objs.append(make_tube_along_points(
            f"Rear_5Link_3_TieRod_{tag}",
            [(s * 0.48, yr - 0.17, 0.312), (x_hub, yr - 0.055, 0.305)],
            radius=0.014, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))
        # Рычаг 4: Верхний передний рычаг развала (Sturzstrebe)
        objs.append(make_tube_along_points(
            f"Rear_5Link_4_UpperCamberLink_{tag}",
            [(s * 0.48, yr + 0.12, 0.415), (x_hub, yr + 0.032, 0.412)],
            radius=0.014, segments=10, samples=8, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        # Рычаг 5: Верхний задний направляющий рычаг (Zugstrebe)
        objs.append(make_tube_along_points(
            f"Rear_5Link_5_UpperPullLink_{tag}",
            [(s * 0.48, yr - 0.10, 0.418), (x_hub, yr - 0.032, 0.412)],
            radius=0.014, segments=10, samples=8, mat_name="cast_aluminum", col=col, parent=root_parent
        ))

        # 4. ЗАДНИЕ ПРИВОДНЫЕ ПОЛУОСИ СО ШРУСАМИ (RWD: от фланцев редуктора ±0.148 к задним ступицам!)
        objs.append(make_cylinder(f"Rear_CV_AxleShaft_{tag}", radius=0.016, depth=0.45, segments=16,
                                  axis="X", location=(s * 0.428, yr, zd),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_InnerJoint_{tag}", radius=0.052, depth=0.048, segments=20,
                                  axis="X", location=(s * 0.165, yr, zd), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_InnerBoot_{tag}", radius=0.046, r_top=0.022, depth=0.086,
                                  segments=18, axis="X", location=(s * 0.228, yr, zd),
                                  rotation=(0.0, 0.0, math.pi if side < 0 else 0.0),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_OuterJoint_{tag}", radius=0.048, depth=0.056, segments=20,
                                  axis="X", location=(s * 0.662, yr, zd), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_OuterBoot_{tag}", radius=0.044, r_top=0.022, depth=0.086,
                                  segments=18, axis="X", location=(s * 0.600, yr, zd),
                                  rotation=(0.0, 0.0, 0.0 if side < 0 else math.pi),
                                  mat_name="rubber_black", col=col, parent=root_parent))

        # 5. Раздельные задние пружина и амортизатор Raumlenkerachse!
        objs.append(make_coil_spring(f"Rear_CoilSpring_{tag}", radius=0.054, wire_radius=0.0075,
                                     height=0.220, turns=6.0, location=(s * 0.565, yr - 0.01, 0.390),
                                     mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_Shock_Body_{tag}", radius=0.024, depth=0.29, segments=18,
                                  axis="Z", location=(s * 0.635, yr - 0.065, 0.435),
                                  rotation=(0.12, 0.0, 0.0), mat_name="chassis_black",
                                  col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_Shock_Rod_{tag}", radius=0.009, depth=0.14, segments=14,
                                  axis="Z", location=(s * 0.635, yr - 0.045, 0.615),
                                  rotation=(0.12, 0.0, 0.0), mat_name="chrome",
                                  col=col, parent=root_parent))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.072, 0.098, 0.042),
                             location=(s * 0.635, yr - 0.036, 0.685), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=root_parent))

        objs.append(make_tube_along_points(
            f"Rear_SwayBar_EndLink_{tag}",
            [(s * 0.545, yr - 0.16, 0.305), (s * 0.555, yr - 0.19, 0.255)],
            radius=0.007, segments=8, samples=6, mat_name="forged_steel", col=col, parent=root_parent
        ))

    r_sway = [
        (-0.555, yr - 0.19, 0.255), (-0.36, yr - 0.25, 0.262), (0.0, yr - 0.265, 0.266),
        ( 0.36, yr - 0.25, 0.262), ( 0.555, yr - 0.19, 0.255),
    ]
    objs.append(make_tube_along_points("Rear_AntiRoll_Bar", r_sway, radius=0.011, segments=10,
                                       samples=20, mat_name="chassis_black", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Rear_SwayBar_Clamp_{tag}", size=(0.036, 0.044, 0.072),
                             location=(side * 0.34, yr - 0.245, 0.298), bevel=0.005,
                             mat_name="rubber_black", col=col, parent=root_parent))

    return objs


def _build_v8_dual_exhaust_to_left_muffler_and_fuel_tank(col, root_parent):
    """
    АУТЕНТИЧНАЯ ДВОЙНАЯ ВЫХЛОПНАЯ СИСТЕМА V8 M119 MERCEDES-BENZ S 500 W140:
    - 2 даунпайпа (левый + правый от обоих рядов V8!) -> 2 катализатора -> 2 средних глушителя/резонатора ->
      сведение обеих труб в АККУРАТНУЮ БОЛЬШУЮ ЗАДНЮЮ БАНКУ СЛЕВА (как у настоящего W140 S 500!),
      с двойным аккуратным скрытым выхлопом СТРОГО ВНУТРИ контура заднего бампера (0 клиппинга!);
    - Безопасный 100-литровый топливный бак Mercedes W140 + магистрали и теплоэкраны!
    """
    objs = []

    # 1. Двойная выхлопная система V8: 2 даунпайпа -> 2 катализатора -> 2 средних резонатора!
    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        dp_pts = [
            (s * 0.32, 1.38, 0.44),
            (s * 0.28, 1.18, 0.29),
            (s * 0.17, 0.92, 0.214),
            (s * 0.13, 0.62, 0.216),
            (s * 0.088, 0.28, 0.222),
        ]
        objs.append(make_tube_along_points(f"Exhaust_V8_Downpipe_{tag}", dp_pts, radius=0.025,
                                           segments=14, samples=22, mat_name="exhaust_steel",
                                           col=col, parent=root_parent))
        # Каталитический нейтрализатор (по одному на каждый ряд V8 — строго ниже и внутри тоннеля, 0 клиппинга с полом!)
        objs.append(make_cylinder(f"Exhaust_V8_Cat_{tag}", radius=0.044, depth=0.26, segments=22,
                                  axis="Y", location=(s * 0.165, 0.85, 0.214), rotation=(0.06, 0.0, -s * 0.16),
                                  bevel=0.012, mat_name="exhaust_steel", col=col, parent=root_parent))
        # Два параллельных средних глушителя/резонатора V8 в центральном тоннеле (ниже кардана!)
        objs.append(make_tube_along_points(f"Exhaust_V8_MidPipe_{tag}",
                                           [(s * 0.088, 0.28, 0.226), (s * 0.088, -0.78, 0.226)],
                                           radius=0.025, segments=14, samples=14, mat_name="exhaust_steel",
                                           col=col, parent=root_parent))
        m_mid = make_cylinder(f"Exhaust_V8_MidMuffler_{tag}", radius=0.068, depth=0.44, segments=22,
                              axis="Y", location=(s * 0.092, -0.24, 0.226), bevel=0.014,
                              mat_name="exhaust_steel", col=col, parent=root_parent)
        m_mid.scale = (0.85, 1.0, 0.62)
        objs.append(m_mid)

    # Сведение левой и правой трасс V8 влево вокруг заднего редуктора к большой задней банке СЛЕВА (W140 S 500!)
    objs.append(make_tube_along_points("Exhaust_V8_LeftToRearPipe",
                                       [(-0.088, -0.78, 0.226), (-0.240, -1.14, 0.240),
                                        (-0.390, -1.46, 0.260), (-0.470, -1.78, 0.278),
                                        (-0.505, -2.02, 0.284)],
                                       radius=0.025, segments=14, samples=22, mat_name="exhaust_steel",
                                       col=col, parent=root_parent))
    objs.append(make_tube_along_points("Exhaust_V8_RightCrossToLeftPipe",
                                       [( 0.088, -0.78, 0.226), (-0.060, -1.06, 0.232),
                                        (-0.280, -1.40, 0.252), (-0.420, -1.78, 0.272),
                                        (-0.460, -2.02, 0.284)],
                                       radius=0.025, segments=14, samples=22, mat_name="exhaust_steel",
                                       col=col, parent=root_parent))

    # Аккуратная большая задняя банка глушителя СЛЕВА (X = -0.495, Y = -2.20, срез -2.405 < -2.693 — 0 клиппинга!)
    muf_l = make_cylinder("Exhaust_V8_RearMuffler_L", radius=0.112, depth=0.41, segments=24,
                          axis="Y", location=(-0.495, -2.20, 0.285), bevel=0.020,
                          mat_name="exhaust_steel", col=col, parent=root_parent)
    muf_l.scale = (1.12, 1.0, 0.64)
    objs.append(muf_l)
    objs.append(make_box("Exhaust_V8_RearMuffler_HangerL", size=(0.032, 0.044, 0.125),
                         location=(-0.495, -2.20, 0.372), bevel=0.004,
                         mat_name="rubber_black", col=col, parent=root_parent))
    # Двойные аккуратные скрытые патрубки слева (загнуты вниз строго ПОД задним бампером W140, Y_end = -2.495 < -2.693!)
    for idx_t, dx_t in enumerate([-0.042, 0.042]):
        tip_pts = [
            (-0.495 + dx_t, -2.40, 0.278),
            (-0.495 + dx_t, -2.475, 0.264),
            (-0.495 + dx_t, -2.500, 0.228),
        ]
        objs.append(make_tube_along_points(f"Exhaust_V8_HiddenDualTip_L{idx_t+1}", tip_pts, radius=0.023,
                                           segments=18, samples=10, cap_ends=False,
                                           mat_name="exhaust_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Exhaust_V8_TipBore_L{idx_t+1}", radius=0.021, depth=0.028, segments=16,
                                  axis="Z", location=(-0.495 + dx_t, -2.494, 0.240),
                                  rotation=(0.35, 0.0, 0.0), mat_name="rubber_black",
                                  col=col, parent=root_parent))

    # Алюминиевые теплоэкраны тоннеля и задней банки (строго ниже свода тоннеля!)
    objs.append(make_box("Exhaust_Tunnel_HeatShield", size=(0.25, 1.70, 0.010),
                         location=(0.0, -0.18, 0.362), bevel=0.004,
                         mat_name="heat_shield", col=col, parent=root_parent))
    objs.append(make_box("Exhaust_Rear_HeatShield_L", size=(0.28, 0.46, 0.010),
                         location=(-0.495, -2.20, 0.365), bevel=0.004,
                         mat_name="heat_shield", col=col, parent=root_parent))

    # 2. Топливный бак Mercedes-Benz W140 (100 л, строго под задней ступенькой пола Y=-1.16, Z<=0.305 — 0 просветов в салон!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Fuel_Tank_LowerCell_{tag}", size=(0.38, 0.36, 0.110),
                             location=(side * 0.37, -1.16, 0.250), bevel=0.032, bevel_segs=3,
                             mat_name="hdpe_tank", col=col, parent=root_parent))
        objs.append(make_box(f"Fuel_Tank_Strap_{tag}", size=(0.036, 0.38, 0.008),
                             location=(side * 0.37, -1.16, 0.194), bevel=0.002,
                             mat_name="chassis_black", col=col, parent=root_parent))
    objs.append(make_box("Fuel_Tank_UpperBridge", size=(0.48, 0.32, 0.048),
                         location=(0.0, -1.16, 0.312), bevel=0.014,
                         mat_name="hdpe_tank", col=col, parent=root_parent))
    filler_pts = [
        (0.52, -1.16, 0.27), (0.69, -1.48, 0.49), (0.82, -1.80, 0.74), (0.87, -1.86, 0.84),
    ]
    objs.append(make_tube_along_points("Fuel_Filler_Pipe", filler_pts, radius=0.024, segments=12,
                                       samples=16, mat_name="hdpe_tank", col=col, parent=root_parent))

    for dx_l, col_m, lname, mid_rear, end_pt in [
        ( 0.37, "rubber_black", "Fuel_Line_Supply",  ( 0.37, -0.84, 0.200), ( 0.37, -1.06, 0.28)),
        ( 0.40, "rubber_black", "Fuel_Line_Return",  ( 0.40, -0.84, 0.200), ( 0.40, -1.06, 0.28)),
        (-0.37, "copper",       "Brake_Line_RearL",  (-0.41, -1.28, 0.295), (-0.61, -1.48, 0.34)),
        (-0.34, "copper",       "Brake_Line_RearR",  (-0.33, -1.28, 0.298), ( 0.61, -1.48, 0.34)),
    ]:
        pts_l = [(dx_l, 1.14, 0.30), (dx_l, 0.80, 0.200), (dx_l, -0.82, 0.200), mid_rear, end_pt]
        objs.append(make_tube_along_points(lname, pts_l, radius=0.0040, segments=6, samples=22,
                                           mat_name=col_m, col=col, parent=root_parent))

    return objs


def build_chassis_and_suspension(root_parent):
    col_ch = get_or_create_collection("03_Chassis_Underbody")
    col_su = get_or_create_collection("04_Suspension_Steering_Brakes")
    _build_unibody_and_underbody(col_ch, root_parent)
    _build_front_w140_double_wishbone_suspension(col_su, root_parent)
    _build_rear_raumlenkerachse_5link(col_su, root_parent)
    _build_v8_dual_exhaust_to_left_muffler_and_fuel_tank(col_ch, root_parent)
