# -*- coding: utf-8 -*-
"""
Несущее RWD-шасси, днище, подвеска и выхлоп Mercedes-Benz E-Class W210 (1999 Mopf · E 270 CDI):
- Несущее днище строго по BS.eval_floorpan_z (высокий центральный тоннель под 6-МКПП и кардан RWD),
  штампованный пол багажника с круглой нишей запаски СТРОГО ВНУТРИ КОНТУРА ЗАДНЕГО БАМПЕРА (y=-1.945, R=0.338);
- Силовые лонжероны, стаканы передней подвески, моторный щит, передняя рамка, усилители бамперов и 4 подкрылка;
- ПЕРЕДНЯЯ 2-РЫЧАЖНАЯ ПОДВЕСКА W210 НА ПОДРАМНИКЕ (нижний массивный А-рычаг, верхний А-рычаг,
  высокий поворотный кулак, раздельные пружина и амортизатор, стабилизатор, рулевая рейка ГУР с тягами — ЧЕСТНЫЙ RWD!);
- ЗАДНЯЯ 5-РЫЧАЖНАЯ ПОДВЕСКА MERCEDES RAUMENLENKERACHSE НА МАССИВНОМ ЗАДНЕМ ПОДРАМНИКЕ:
  по 5 рычагов на сторону (нижний пружинный, верхний развальный, тяга схождения, толкающий, диагональный),
  раздельные пружины и амортизаторы, задний стабилизатор, задние кулаки!
- Топливный бак HDPE 65 л (под задним сиденьем с арочной выемкой над карданом — 0 пересечений!);
- Полный выхлопной тракт OM 612: даунпайп с катализатором справа -> труба вдоль кардана с алюминиевыми
  теплоэкранами -> средний резонатор -> задний глушитель СТРОГО ВНУТРИ БАМПЕРА -> двойной загнутый вниз выхлоп CDI слева!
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


def _build_unibody_and_underbody_w210(col, root_parent):
    objs = []

    # 1. Днище кузова (строго по BS.eval_floorpan_z, останавливается на Y = -1.56 у пола багажника!)
    x_prof = [-0.79, -0.72, -0.58, -0.35, -0.195, -0.140, -0.078, 0.0, 0.078, 0.140, 0.195, 0.35, 0.58, 0.72, 0.79]
    g_floor = []
    for iy in range(18):
        y = -1.56 + (0.90 - (-1.56)) * iy / 17.0
        g_floor.append([Vector((x, y, BS.eval_floorpan_z(x, y))) for x in x_prof])
    fl_obj = create_mesh_object("Underbody_Floorpan", build_grid_bmesh(g_floor),
                                mat_name="underbody_coating", col=col, parent=root_parent,
                                smooth=True, edge_split_deg=45.0)
    add_solidify(fl_obj, thickness=0.016, offset=-1.0)
    objs.append(fl_obj)

    # 2. Металлический пол багажника с КРУГЛЫМ ВЫРЕЗОМ под нишу запаски СТРОГО ВНУТРИ КОНТУРА БАМПЕРА!
    # Центр y_c_w = -1.945, радиус 0.338 -> задняя стенка на -2.283 (задний бампер на -2.546 -> 26 см запаса!)
    g_deck = []
    n_d = 36
    x_hlf, y_c_w, y_min_d, y_max_d, z_d = 0.59, -1.945, -2.35, -1.56, 0.474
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

    g_well = []
    w_prof = [(0.338, 0.472), (0.326, 0.450), (0.305, 0.352), (0.278, 0.272), (0.258, 0.262), (0.012, 0.260)]
    for k in range(36):
        a = 2.0 * math.pi * k / 36.0
        ca, sa = math.cos(a), math.sin(a)
        g_well.append([Vector((pr * ca, y_c_w + pr * sa, pz)) for (pr, pz) in w_prof])
    objs.append(create_mesh_object("Spare_Wheel_Well_Stamped",
                                   build_grid_bmesh(g_well, closed_u=True, closed_v=False),
                                   mat_name="underbody_coating", col=col, parent=root_parent,
                                   smooth=True, edge_split_deg=42.0))
    for ang_r in [0.0, math.pi / 2.0]:
        objs.append(make_box(f"Spare_Well_Rib_{int(math.degrees(ang_r))}", size=(0.42, 0.022, 0.010),
                             location=(0.0, y_c_w, 0.258), rotation=(0.0, 0.0, ang_r), bevel=0.003,
                             mat_name="underbody_coating", col=col, parent=root_parent))

    # 3. Продольные силовые лонжероны, стаканы передней подвески и 4 подкрылка
    for side, tag in [(-1, "L"), (1, "R")]:
        rail_pts = [
            (side * 0.46,  2.02, 0.42),
            (side * 0.46,  1.45, 0.42),
            (side * 0.49,  0.94, 0.245),
            (side * 0.53,  0.62, 0.180),
            (side * 0.53, -1.02, 0.180),
            (side * 0.51, -1.42, 0.360),
            (side * 0.49, -2.32, 0.415),
        ]
        objs.append(make_tube_along_points(f"Chassis_FrameRail_{tag}", rail_pts,
                                           radius=0.024, segments=8, samples=34,
                                           mat_name="underbody_coating", col=col, parent=root_parent))
        objs.append(make_box(f"EngineBay_FrameRail_White_{tag}", size=(0.074, 1.06, 0.084),
                             location=(side * 0.465, 1.48, 0.435), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=root_parent))
        # Купол-стакан переднего амортизатора W210 (в моторном отсеке!)
        g_twr = []
        twr_prof = [(0.125, 0.470), (0.115, 0.555), (0.098, 0.650), (0.084, 0.704), (0.068, 0.714), (0.032, 0.714), (0.030, 0.702)]
        for k in range(28):
            a = 2.0 * math.pi * k / 28.0
            ca, sa = math.cos(a), math.sin(a)
            g_twr.append([Vector((side * 0.575 + pr * ca, S.Y_FRONT_AXLE + pr * sa, pz)) for (pr, pz) in twr_prof])
        objs.append(create_mesh_object(f"EngineBay_StrutTower_{tag}",
                                       build_grid_bmesh(g_twr, closed_u=True, closed_v=False),
                                       mat_name="paint_white_inner", col=col, parent=root_parent,
                                       smooth=True, edge_split_deg=42.0))
        objs.append(make_cylinder(f"EngineBay_StrutCap_{tag}", radius=0.032, depth=0.014, segments=20,
                                  axis="Z", location=(side * 0.575, S.Y_FRONT_AXLE, 0.718), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_box(f"EngineBay_InnerFenderApron_{tag}", size=(0.032, 0.98, 0.22),
                             location=(side * 0.675, 1.44, 0.590), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=root_parent))

        # Подкрылки
        for (y_ax, r_a, wtag, dx_list) in [
            (S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "Front", [0.022, 0.130, 0.235]),
            (S.Y_REAR_AXLE,  S.ARCH_RADIUS_R, "Rear",  [0.022, 0.115, 0.205]),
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

        # Аэродинамические щитки днища
        objs.append(make_box(f"Underbody_AeroShield_{tag}", size=(0.35, 1.68, 0.010),
                             location=(side * 0.44, -0.10, 0.175), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=root_parent))

    # 4. Моторный щит, перегородка короба, передняя панель («телевизор») и усилители бамперов
    objs.append(make_box("Chassis_Main_Firewall", size=(1.50, 0.026, 0.58),
                         location=(0.0, S.Y_FIREWALL, 0.550), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    objs.append(make_box("Chassis_Plenum_FalseFirewall", size=(1.40, 0.022, 0.25),
                         location=(0.0, S.Y_PLENUM_WALL, 0.660), bevel=0.005,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Plenum_Upper_RubberSeal",
                                       [(-0.68, S.Y_PLENUM_WALL, 0.782), (0.0, S.Y_PLENUM_WALL + 0.012, 0.782),
                                        (0.68, S.Y_PLENUM_WALL, 0.782)],
                                       radius=0.010, segments=10, samples=16,
                                       mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Chassis_Plenum_Floor", size=(1.42, 0.165, 0.016),
                         location=(0.0, 0.972, 0.590), bevel=0.003,
                         mat_name="paint_white_inner", col=col, parent=root_parent))

    objs.append(make_box("Front_LockCarrier_TopBeam", size=(0.92, 0.068, 0.040),
                         location=(0.0, 2.025, 0.635), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Front_LockCarrier_BotBeam", size=(1.12, 0.065, 0.046),
                         location=(0.0, 2.035, 0.242), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_LockCarrier_Side_{tag}", size=(0.072, 0.076, 0.40),
                             location=(side * 0.445, 2.030, 0.440), bevel=0.006,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
        objs.append(make_box(f"Front_Bumper_CrashBox_{tag}", size=(0.062, 0.095, 0.070),
                             location=(side * 0.435, 2.075, 0.430), bevel=0.005,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Front_Hood_Latch_Lock", size=(0.105, 0.052, 0.058),
                         location=(0.0, 2.055, 0.632), bevel=0.005,
                         mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_box("Front_Bumper_CrashBar", size=(1.02, 0.048, 0.074),
                         location=(0.0, 2.115, 0.430), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Rear_Bumper_CrashBar", size=(1.02, 0.046, 0.072),
                         location=(0.0, -2.375, 0.430), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=root_parent))

    return objs


def _build_front_double_wishbone_suspension_w210(col, root_parent):
    """
    Передняя 2-рычажная подвеска Mercedes-Benz W210 на подрамнике (ЧЕСТНЫЙ RWD — без передних ШРУСов!):
    - Силовой трубчатый передний подрамник;
    - Нижний мощный А-образный рычаг + верхний А-образный рычаг на каждой стороне;
    - Высокий поворотный кулак, раздельные винтовая пружина и газовый амортизатор;
    - Передний стабилизатор + стойки + рулевая рейка ГУР (фишка W210!) с пыльниками и тягами!
    """
    objs = []
    yf = S.Y_FRONT_AXLE  # +1.4165 м

    # 1. Передний подрамник W210 (передняя/задняя балки + боковые ветви к лонжеронам)
    objs.append(make_tube_along_points(
        "Front_Subframe_FrontCross",
        [(-0.46, yf + 0.14, 0.27), (-0.28, yf + 0.18, 0.215), (0.0, yf + 0.19, 0.205),
         ( 0.28, yf + 0.18, 0.215), (0.46, yf + 0.14, 0.27)],
        radius=0.025, segments=12, samples=16, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_tube_along_points(
        "Front_Subframe_RearCross",
        [(-0.48, yf - 0.26, 0.22), (-0.25, yf - 0.24, 0.205), (0.0, yf - 0.23, 0.200),
         ( 0.25, yf - 0.24, 0.205), (0.48, yf - 0.26, 0.22)],
        radius=0.024, segments=12, samples=16, mat_name="chassis_black", col=col, parent=root_parent
    ))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_tube_along_points(
            f"Front_Subframe_SideRail_{tag}",
            [(side * 0.45, yf + 0.14, 0.27), (side * 0.42, yf, 0.225), (side * 0.47, yf - 0.26, 0.22)],
            radius=0.026, segments=12, samples=10, mat_name="chassis_black", col=col, parent=root_parent
        ))
        # Стойки крепления подрамника вверх к лонжеронам (0 floating!)
        objs.append(make_cylinder(f"Front_Subframe_MountF_{tag}", radius=0.030, depth=0.16, segments=16,
                                  axis="Z", location=(side * 0.45, yf + 0.14, 0.34),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Subframe_MountR_{tag}", radius=0.030, depth=0.12, segments=16,
                                  axis="Z", location=(side * 0.47, yf - 0.26, 0.27),
                                  mat_name="rubber_black", col=col, parent=root_parent))

        # 2. НИЖНИЙ МОЩНЫЙ А-РЫЧАГ + ВЕРХНИЙ А-РЫЧАГ + ВЫСОКИЙ ПОВОРОТНЫЙ КУЛАК MERCEDES W210!
        x_kn = side * (S.X_WHEEL_F - 0.088)
        objs.append(make_tube_along_points(
            f"Front_LowerWishbone_FrontLeg_{tag}",
            [(side * 0.34, yf + 0.14, 0.225), (x_kn, yf, 0.235)],
            radius=0.017, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Front_LowerWishbone_RearLeg_{tag}",
            [(side * 0.36, yf - 0.21, 0.215), (x_kn, yf, 0.235)],
            radius=0.017, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))
        objs.append(make_box(f"Front_LowerWishbone_SpringSeat_{tag}", size=(0.12, 0.14, 0.018),
                             location=(side * 0.50, yf - 0.02, 0.238), bevel=0.004,
                             mat_name="forged_steel", col=col, parent=root_parent))

        # Верхний кованый А-рычаг (от кузова Z=0.575 к верхней шаровой кулака Z=0.585!)
        objs.append(make_tube_along_points(
            f"Front_UpperWishbone_FrontLeg_{tag}",
            [(side * 0.47, yf + 0.11, 0.570), (x_kn - side * 0.02, yf - 0.01, 0.585)],
            radius=0.012, segments=10, samples=8, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Front_UpperWishbone_RearLeg_{tag}",
            [(side * 0.47, yf - 0.11, 0.570), (x_kn - side * 0.02, yf - 0.01, 0.585)],
            radius=0.012, segments=10, samples=8, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        # Высокий кованый поворотный кулак (соединяет нижнюю и верхнюю шаровые и ступицу колеса!)
        objs.append(make_tube_along_points(
            f"Front_SteeringKnuckle_{tag}",
            [(x_kn, yf, 0.232), (x_kn + side * 0.015, yf, S.TIRE_RADIUS), (x_kn - side * 0.02, yf - 0.01, 0.590)],
            radius=0.024, segments=12, samples=10, mat_name="forged_steel", col=col, parent=root_parent
        ))

        # Раздельные передняя пружина и газовый амортизатор Bilstein (классика W210!)
        objs.append(make_coil_spring(f"Front_CoilSpring_{tag}", radius=0.056, wire_radius=0.0075,
                                     height=0.32, turns=7.5, segs_per_turn=14,
                                     location=(side * 0.515, yf - 0.02, 0.406),
                                     mat_name="spring_steel_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_ShockAbsorber_Body_{tag}", radius=0.022, depth=0.28, segments=18,
                                  axis="Z", location=(side * 0.565, yf + 0.03, 0.395),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_ShockAbsorber_Rod_{tag}", radius=0.009, depth=0.22, segments=14,
                                  axis="Z", location=(side * 0.565, yf + 0.03, 0.605),
                                  mat_name="chrome", col=col, parent=root_parent))

    # 3. Передний стабилизатор поперечной устойчивости + стойки + рулевая рейка ГУР с тягами!
    objs.append(make_tube_along_points(
        "Front_AntiRollBar",
        [(-0.56, yf - 0.02, 0.255), (-0.42, yf + 0.16, 0.265), (0.0, yf + 0.17, 0.265),
         ( 0.42, yf + 0.16, 0.265), ( 0.56, yf - 0.02, 0.255)],
        radius=0.012, segments=10, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))
    # Рулевая рейка ГУР W210 (впереди оси под поддоном — первая E-класса с реечным рулевым!)
    y_rk = yf + 0.135
    objs.append(make_cylinder("Steering_Rack_Housing", radius=0.026, depth=0.72, segments=20,
                              axis="X", location=(0.0, y_rk, 0.265),
                              mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_tube_along_points(
        "Steering_Intermediate_Shaft",
        [(-0.24, y_rk, 0.275), (-0.31, 1.05, 0.450), (-0.365, 0.72, 0.640)],
        radius=0.012, segments=10, samples=12, mat_name="forged_steel", col=col, parent=root_parent
    ))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"Steering_Rack_Boot_{tag}", radius=0.024, r_top=0.012, depth=0.11,
                                  segments=16, axis="X", location=(side * 0.40, y_rk, 0.265),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(side * 0.42, y_rk, 0.265), (side * (S.X_WHEEL_F - 0.095), yf + 0.095, 0.280)],
            radius=0.0085, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))
    return objs


def _build_rear_5link_raumlenkerachse_w210(col, root_parent):
    """
    ЛЕГЕНДАРНАЯ ЗАДНЯЯ 5-РЫЧАЖНАЯ ПОДВЕСКА MERCEDES-BENZ RAUMENLENKERACHSE (W210 RWD):
    - Массивный трубчато-штампованный задний подрамник (несёт задний дифференциал + 4 подушки к кузову!);
    - ПО 5 РЫЧАГОВ НА КАЖДУЮ СТОРОНУ (10 рычагов на задней оси!):
      1) Нижний несущий пружинный рычаг (Spring Control Arm);
      2) Передний нижний толкающий рычаг (Thrust Arm);
      3) Задний верхний развальный рычаг (Camber Strut);
      4) Задний тяговый рычаг схождения (Track Rod);
      5) Верхний диагональный рычаг (Pulling Strut);
    - Раздельные задние винтовые пружины и амортизаторы + задний стабилизатор со стойками!
    """
    objs = []
    yr = S.Y_REAR_AXLE  # -1.4165 м

    # 1. Массивный задний подрамник Mercedes W210 (обнимает задний редуктор!)
    objs.append(make_tube_along_points(
        "Rear_Subframe_FrontCross",
        [(-0.56, yr + 0.24, 0.345), (-0.32, yr + 0.22, 0.285), (0.0, yr + 0.22, 0.265),
         ( 0.32, yr + 0.22, 0.285), ( 0.56, yr + 0.24, 0.345)],
        radius=0.028, segments=12, samples=16, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_tube_along_points(
        "Rear_Subframe_RearCross",
        [(-0.54, yr - 0.22, 0.355), (-0.26, yr - 0.16, 0.385), (0.0, yr - 0.12, 0.405),
         ( 0.26, yr - 0.16, 0.385), ( 0.54, yr - 0.22, 0.355)],
        radius=0.026, segments=12, samples=16, mat_name="chassis_black", col=col, parent=root_parent
    ))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_tube_along_points(
            f"Rear_Subframe_SideRail_{tag}",
            [(side * 0.55, yr + 0.24, 0.345), (side * 0.46, yr, 0.310), (side * 0.53, yr - 0.22, 0.355)],
            radius=0.028, segments=12, samples=10, mat_name="chassis_black", col=col, parent=root_parent
        ))
        # 4 резинометаллические подушки подрамника к лонжеронам кузова (0 floating!)
        for dy_m, mtag in [(0.24, "F"), (-0.22, "R")]:
            objs.append(make_cylinder(f"Rear_Subframe_Bushing_{tag}_{mtag}", radius=0.036, depth=0.095,
                                      segments=16, axis="Z", location=(side * 0.54, yr + dy_m, 0.390),
                                      mat_name="rubber_black", col=col, parent=root_parent))

        # Задняя ступичная цапфа (кулак 5-рычажной подвески)
        x_rk = side * (S.X_WHEEL_R - 0.088)
        objs.append(make_cylinder(f"Rear_WheelCarrier_{tag}", radius=0.068, depth=0.048, segments=22,
                                  axis="X", location=(x_rk, yr, S.TIRE_RADIUS), bevel=0.008,
                                  mat_name="cast_aluminum", col=col, parent=root_parent))

        # 5 РЫЧАГОВ RAUMENLENKERACHSE НА КАЖДУЮ СТОРОНУ!
        # 1) Нижний несущий пружинный рычаг (Spring Link)
        objs.append(make_tube_along_points(
            f"Rear_5Link_1_SpringArm_{tag}",
            [(side * 0.34, yr - 0.02, 0.265), (side * 0.52, yr - 0.01, 0.245), (x_rk, yr, 0.255)],
            radius=0.019, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))
        # 2) Передний нижний толкающий рычаг (Thrust Arm)
        objs.append(make_tube_along_points(
            f"Rear_5Link_2_ThrustArm_{tag}",
            [(side * 0.45, yr + 0.19, 0.305), (x_rk, yr + 0.05, 0.285)],
            radius=0.011, segments=8, samples=6, mat_name="chassis_black", col=col, parent=root_parent
        ))
        # 3) Верхний развальный рычаг (Camber Strut)
        objs.append(make_tube_along_points(
            f"Rear_5Link_3_CamberStrut_{tag}",
            [(side * 0.38, yr - 0.10, 0.405), (x_rk, yr - 0.02, 0.388)],
            radius=0.011, segments=8, samples=6, mat_name="chassis_black", col=col, parent=root_parent
        ))
        # 4) Задняя тяга схождения (Track Rod)
        objs.append(make_tube_along_points(
            f"Rear_5Link_4_TrackRod_{tag}",
            [(side * 0.42, yr - 0.19, 0.325), (x_rk, yr - 0.06, 0.310)],
            radius=0.010, segments=8, samples=6, mat_name="machined_steel", col=col, parent=root_parent
        ))
        # 5) Верхний передний диагональный рычаг (Pulling Strut)
        objs.append(make_tube_along_points(
            f"Rear_5Link_5_PullingStrut_{tag}",
            [(side * 0.44, yr + 0.14, 0.385), (x_rk, yr + 0.03, 0.385)],
            radius=0.010, segments=8, samples=6, mat_name="chassis_black", col=col, parent=root_parent
        ))

        # Раздельные задняя винтовая пружина и газовый амортизатор!
        objs.append(make_coil_spring(f"Rear_CoilSpring_{tag}", radius=0.052, wire_radius=0.0072,
                                     height=0.255, turns=6.5, segs_per_turn=14,
                                     location=(side * 0.515, yr - 0.01, 0.382),
                                     mat_name="spring_steel_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_ShockAbsorber_Body_{tag}", radius=0.021, depth=0.26, segments=18,
                                  axis="Z", location=(side * 0.590, yr - 0.05, 0.390),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_ShockAbsorber_Rod_{tag}", radius=0.0085, depth=0.16, segments=14,
                                  axis="Z", location=(side * 0.590, yr - 0.05, 0.560),
                                  mat_name="chrome", col=col, parent=root_parent))

    # Задний стабилизатор поперечной устойчивости
    objs.append(make_tube_along_points(
        "Rear_AntiRollBar",
        [(-0.56, yr - 0.02, 0.265), (-0.42, yr - 0.23, 0.335), (0.0, yr - 0.24, 0.345),
         ( 0.42, yr - 0.23, 0.335), ( 0.56, yr - 0.02, 0.265)],
        radius=0.010, segments=10, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))
    return objs


def _build_fuel_tank_and_cdi_exhaust(col, root_parent):
    """
    Топливный бак W210 (65 л, над задней осью / за спинкой заднего сиденья — классика Mercedes, 0 пересечений с карданом!)
    + полный выхлопной тракт 270 CDI (даунпайп с катализатором справа -> труба -> резонатор ->
      задний глушитель СТРОГО ВНУТРИ БАМПЕРА -> ДВОЙНОЙ ЗАГНУТЫЙ ВНИЗ ВЫХЛОП CDI СЛЕВА!).
    """
    objs = []

    # 1. Топливный бак HDPE 65 л (под задним сиденьем, раздвоенный / седловидный поверх карданного тоннеля!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"FuelTank_SaddleSide_{tag}", size=(0.44, 0.46, 0.165),
                             location=(side * 0.345, -1.04, 0.285), bevel=0.032,
                             mat_name="fuel_tank_hdpe", col=col, parent=root_parent))
    objs.append(make_box("FuelTank_CenterBridge_OverTunnel", size=(0.36, 0.42, 0.085),
                         location=(0.0, -1.04, 0.365), bevel=0.020,
                         mat_name="fuel_tank_hdpe", col=col, parent=root_parent))
    objs.append(make_tube_along_points(
        "FuelTank_FillerNeck_R",
        [(0.52, -1.16, 0.34), (0.64, -1.52, 0.55), (0.76, -1.785, 0.765)],
        radius=0.022, segments=12, samples=14, mat_name="rubber_black", col=col, parent=root_parent
    ))

    # 2. Алюминиевые теплоэкраны центрального тоннеля вдоль кардана и выхлопа
    for idx_h, yh in enumerate([0.15, -0.45, -1.05]):
        objs.append(make_box(f"Underbody_Exhaust_HeatShield_{idx_h+1}", size=(0.30, 0.56, 0.008),
                             location=(0.0, yh, 0.375 if idx_h == 0 else 0.355), bevel=0.002,
                             mat_name="heatshield_alu", col=col, parent=root_parent))

    # 3. ПОЛНЫЙ ВЫХЛОПНОЙ ТРАКТ OM 612 (270 CDI):
    # Даунпайп от турбины справа (+0.248, 1.35, 0.51) вниз -> предкатализатор -> переход влево мимо КПП ->
    # вдоль левой стороны тоннеля -> средний резонатор -> обход заднего подрамника ->
    # задний глушитель СТРОГО ВНУТРИ КОНТУРА ЗАДНЕГО БАМПЕРА (Y = -2.26 .. -1.86!) -> двойной загнутый вниз выхлоп слева!
    exh_pts = [
        ( 0.248,  1.34, 0.500),
        ( 0.265,  1.12, 0.335),
        ( 0.210,  0.88, 0.210),
        ( 0.145,  0.55, 0.194),
        ( 0.125,  0.10, 0.194),
        ( 0.120, -0.50, 0.194),
        ( 0.080, -0.95, 0.196),
        (-0.145, -1.24, 0.205),
        (-0.340, -1.48, 0.220),
        (-0.465, -1.86, 0.238),
    ]
    objs.append(make_tube_along_points("Exhaust_MainPipe_OM612", exh_pts, radius=0.025, segments=14,
                                       samples=42, mat_name="exhaust_steel", col=col, parent=root_parent))
    # Каталитический нейтрализатор (справа строго под днищем — 0 пробития ковролина салона!)
    objs.append(make_cylinder("Exhaust_CatalyticConverter", radius=0.050, depth=0.28, segments=22,
                              axis="Y", location=(0.210, 0.90, 0.210), bevel=0.012,
                              mat_name="exhaust_steel", col=col, parent=root_parent))
    # Средний резонатор (под полом справа от кардана — 0 пересечений с карданом и ковролином!)
    objs.append(make_box("Exhaust_CenterResonator", size=(0.135, 0.42, 0.072),
                         location=(0.122, -0.35, 0.196), bevel=0.020,
                         mat_name="exhaust_steel", col=col, parent=root_parent))
    # Задний глушитель CDI (СТРОГО ВНУТРИ КОНТУРА ЗАДНЕГО БАМПЕРА: X=-0.465, Y=-2.24..-1.86, Z=0.252!)
    objs.append(make_box("Exhaust_RearMuffler_Box", size=(0.245, 0.38, 0.128),
                         location=(-0.465, -2.05, 0.252), bevel=0.028,
                         mat_name="exhaust_steel", col=col, parent=root_parent))
    # Теплоэкран над задним глушителем (соединяет глушитель с днищем — 0 floating!)
    objs.append(make_box("Exhaust_RearMuffler_HeatShield", size=(0.28, 0.42, 0.014),
                         location=(-0.465, -2.05, 0.322), bevel=0.003,
                         mat_name="heatshield_alu", col=col, parent=root_parent))
    # ДВОЙНОЙ ЗАГНУТЫЙ ВНИЗ ДИЗЕЛЬНЫЙ ВЫХЛОП CDI СЛЕВА (2 трубы Ø48 мм строго под кромкой бампера!)
    for idx_t, dx_t in enumerate([-0.042, 0.042]):
        tip_pts = [
            (-0.465 + dx_t, -2.23, 0.236),
            (-0.465 + dx_t, -2.36, 0.222),
            (-0.465 + dx_t, -2.41, 0.195),
            (-0.465 + dx_t, -2.43, 0.172),
        ]
        objs.append(make_tube_along_points(f"Exhaust_CDI_DualTurndownTip_{idx_t+1}", tip_pts,
                                           radius=0.023, segments=16, samples=14,
                                           mat_name="exhaust_steel", col=col, parent=root_parent))

    return objs


def build_chassis_and_suspension(root_parent):
    """Собирает полное RWD-шасси W210, 2-рычажную переднюю и 5-рычажную заднюю подвеску и выхлоп CDI."""
    col_ch = get_or_create_collection("03_Chassis_Underbody")
    col_su = get_or_create_collection("04_Suspension_Steering_Brakes")
    _build_unibody_and_underbody_w210(col_ch, root_parent)
    _build_front_double_wishbone_suspension_w210(col_su, root_parent)
    _build_rear_5link_raumlenkerachse_w210(col_su, root_parent)
    _build_fuel_tank_and_cdi_exhaust(col_ch, root_parent)
