# -*- coding: utf-8 -*-
"""
Шасси, силовая структура кузова, ходовая RWD и двойной выпуск V8 BMW 7 Series E38 (1998 Facelift) 740i:
- Несущее днище с глубоким тоннелем под 6-МКПП Getrag 420G и карданный вал,
  силовые лонжероны, моторный щит, «телевизор», ниша запаски (строго внутри контура заднего бампера!) и подкрылки;
- Передняя 2-рычажная алюминиевая подвеска BMW E38 (алюминиевый подрамник, передние растяжки и поперечные рычаги,
  алюминиевый поворотный кулак, амортизационные стойки McPherson, передний стабилизатор, рулевой редуктор Servotronic с трапецией);
- Задняя многорычажная независимая подвеска BMW Integral-Hinterachse (широкий H-подрамник на 4 гуммилагерах,
  кованые алюминиевые H-рычаги, верхние поперечные и направляющие рычаги, интегральные шарниры,
  раздельные стойки-пружины, задний стабилизатор + 2 задние приводные полуоси со ШРУСами от редуктора!);
- ДВОЙНАЯ (левая + правая!) выхлопная система V8: 2 даунпайпа -> 2 катализатора -> центральный X-pipe/резонатор ->
  2 овальных задних глушителя с аккуратными скрытыми патрубками (СТРОГО внутри контура заднего бампера!);
- Седлообразный топливный бак 85 л (огибает карданный вал над тоннелем) + магистрали и теплоэкраны!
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
    """Несущее днище RWD, лонжероны, моторный щит, стаканы стоек, «телевизор», ниша запаски и подкрылки."""
    objs = []

    # 1. Днище кузова (Y = -1.62 .. +1.035, строго по BS.eval_floorpan_z!)
    x_prof = [-0.82, -0.75, -0.60, -0.36, -0.19, -0.145, -0.080, 0.0, 0.080, 0.145, 0.19, 0.36, 0.60, 0.75, 0.82]
    g_floor = []
    for iy in range(20):
        y = -1.62 + (S.Y_FIREWALL - (-1.62)) * iy / 19.0
        g_floor.append([Vector((x, y, BS.eval_floorpan_z(x, y))) for x in x_prof])
    fl_obj = create_mesh_object("Underbody_Floorpan", build_grid_bmesh(g_floor),
                                mat_name="underbody_coating", col=col, parent=root_parent,
                                smooth=True, edge_split_deg=45.0)
    add_solidify(fl_obj, thickness=0.016, offset=-1.0)
    objs.append(fl_obj)

    # 2. Металлический пол багажника с круглым вырезом R=0.368 строго ВНУТРИ контура бампера (Y_well = -2.06 -> край -2.428!)
    g_deck = []
    n_d = 36
    x_hlf, y_c_w, y_min_d, y_max_d, z_d = 0.60, -2.06, -2.465, -1.62, 0.492
    for k in range(n_d):
        a = 2.0 * math.pi * k / n_d
        ca, sa = math.cos(a), math.sin(a)
        p_in = Vector((0.368 * ca, y_c_w + 0.368 * sa, z_d))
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

    # Конусная штампованная ниша запаски (дно на Z=0.262, строго внутри заднего бампера Y > -2.428!)
    g_well = []
    w_prof = [(0.368, 0.490), (0.356, 0.465), (0.332, 0.355), (0.305, 0.275), (0.285, 0.262), (0.012, 0.260)]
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

    # 3. Силовые продольные лонжероны + белые купола-стаканы стоек E38 + брызговики + подкрылки
    for side, tag in [(-1, "L"), (1, "R")]:
        rail_pts = [
            (side * 0.49,  2.12, 0.44),
            (side * 0.49,  1.58, 0.44),
            (side * 0.52,  1.06, 0.26),
            (side * 0.54,  0.72, 0.190),
            (side * 0.54, -1.02, 0.190),
            (side * 0.52, -1.46, 0.365),
            (side * 0.50, -2.42, 0.415),
        ]
        objs.append(make_tube_along_points(f"Chassis_FrameRail_{tag}", rail_pts,
                                           radius=0.024, segments=8, samples=36,
                                           mat_name="underbody_coating", col=col, parent=root_parent))
        objs.append(make_box(f"EngineBay_FrameRail_White_{tag}", size=(0.076, 1.04, 0.086),
                             location=(side * 0.495, 1.58, 0.445), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=root_parent))

        # Штампованные купола-стаканы передних стоек BMW E38 (широко разнесены под 90° V8!)
        g_twr = []
        twr_prof = [(0.132, 0.485), (0.122, 0.570), (0.106, 0.665), (0.092, 0.722),
                    (0.076, 0.734), (0.036, 0.734), (0.034, 0.722)]
        for k in range(28):
            a = 2.0 * math.pi * k / 28.0
            ca, sa = math.cos(a), math.sin(a)
            g_twr.append([Vector((side * 0.595 + pr * ca, S.Y_FRONT_AXLE + pr * sa, pz)) for (pr, pz) in twr_prof])
        objs.append(create_mesh_object(f"EngineBay_StrutTower_{tag}",
                                       build_grid_bmesh(g_twr, closed_u=True, closed_v=False),
                                       mat_name="paint_white_inner", col=col, parent=root_parent,
                                       smooth=True, edge_split_deg=42.0))
        objs.append(make_hollow_cylinder(f"EngineBay_StrutMountRing_{tag}", r_outer=0.068, r_inner=0.032,
                                         depth=0.006, segments=24, axis="Z",
                                         location=(side * 0.595, S.Y_FRONT_AXLE, 0.736),
                                         mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"EngineBay_StrutCap_{tag}", radius=0.033, depth=0.014, segments=20,
                                  axis="Z", location=(side * 0.595, S.Y_FRONT_AXLE, 0.738), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        for kb in range(3):
            ab = 2.0 * math.pi * kb / 3.0 + 0.5
            objs.append(make_cylinder(f"EngineBay_StrutBolt_{tag}_{kb+1}", radius=0.0065, depth=0.010,
                                      segments=6, axis="Z",
                                      location=(side * 0.595 + 0.052 * math.cos(ab),
                                                S.Y_FRONT_AXLE + 0.052 * math.sin(ab), 0.740),
                                      mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_box(f"EngineBay_InnerFenderApron_{tag}", size=(0.088, 0.90, 0.024),
                             location=(side * 0.742, 1.54, 0.720), bevel=0.006,
                             mat_name="paint_white_inner", col=col, parent=root_parent))

        # Подкрылки (передние и задние — строго заподлицо со стаканами, без пересечений в моторном отсеке!)
        for (y_ax, r_a, wtag, dx_list) in [
            (S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "Front", [0.022, 0.120, 0.215]),
            (S.Y_REAR_AXLE,  S.ARCH_RADIUS_R, "Rear",  [0.022, 0.120, 0.215]),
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
    objs.append(make_box("Chassis_Main_Firewall", size=(1.56, 0.026, 0.59),
                         location=(0.0, S.Y_FIREWALL, 0.560), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    objs.append(make_box("Chassis_Plenum_FalseFirewall", size=(1.44, 0.022, 0.25),
                         location=(0.0, S.Y_PLENUM_WALL, 0.675), bevel=0.005,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Plenum_Upper_RubberSeal",
                                       [(-0.70, S.Y_PLENUM_WALL, 0.806), (0.0, S.Y_PLENUM_WALL + 0.015, 0.806),
                                        (0.70, S.Y_PLENUM_WALL, 0.806)],
                                       radius=0.010, segments=10, samples=16,
                                       mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Chassis_Plenum_Floor", size=(1.46, 0.140, 0.016),
                         location=(0.0, 1.095, 0.600), bevel=0.003,
                         mat_name="paint_white_inner", col=col, parent=root_parent))

    # 5. Передний «телевизор» (lock carrier) + усилители бамперов (строго внутри бамперов!)
    objs.append(make_box("Front_LockCarrier_TopBeam", size=(0.98, 0.072, 0.042),
                         location=(0.0, 2.085, 0.672), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Front_LockCarrier_BotBeam", size=(1.14, 0.068, 0.048),
                         location=(0.0, 2.105, 0.250), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_LockCarrier_Side_{tag}", size=(0.075, 0.080, 0.43),
                             location=(side * 0.475, 2.095, 0.460), bevel=0.006,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
        objs.append(make_box(f"Front_Bumper_CrashBox_{tag}", size=(0.064, 0.095, 0.072),
                             location=(side * 0.445, 2.135, 0.448), bevel=0.005,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
        objs.append(make_box(f"Front_Hood_Latch_Lock_{tag}", size=(0.068, 0.052, 0.056),
                             location=(side * 0.28, 2.115, 0.668), bevel=0.005,
                             mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_box("Front_Bumper_CrashBar", size=(1.04, 0.048, 0.076),
                         location=(0.0, 2.175, 0.448), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Rear_Bumper_CrashBar", size=(1.04, 0.046, 0.072),
                         location=(0.0, -2.475, 0.452), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=root_parent))

    # 6. Аэродинамические щитки днища вдоль порогов
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Underbody_AeroShield_{tag}", size=(0.38, 1.78, 0.010),
                             location=(side * 0.46, -0.10, 0.184), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=root_parent))

    return objs


def _build_front_bmw_2link_suspension(col, root_parent):
    """
    Передняя 2-рычажная алюминиевая подвеска BMW 7 Series E38 (Double-Pivot Strut Front Axle, RWD!):
    - Литой алюминиевый подрамник с гидроопорами V8 M62B44 (алюминиевые лапы к полублокам V8!);
    - По 2 кованых алюминиевых нижних рычага на каждую сторону (передняя растяжка-кривой рычаг +
      поперечный нижний рычаг) + высокий алюминиевый поворотный кулак;
    - Амортизационная стойка McPherson с винтовой пружиной в куполе стакана;
    - Рулевой редуктор Servotronic (ZF) + рулевая трапеция + маятниковый рычаг + передний стабилизатор!
    (БЕЗ передних полуосей — чистокровный задний привод RWD!)
    """
    objs = []
    yf = S.Y_FRONT_AXLE  # +1.465 м

    # 1. Литой алюминиевый подрамник BMW E38 (с выгнутой поперечиной под поддоном V8!)
    objs.append(make_tube_along_points(
        "Front_Subframe_FrontCross",
        [(-0.47, yf + 0.14, 0.224), (-0.28, yf + 0.18, 0.212), (0.0, yf + 0.19, 0.210),
         ( 0.28, yf + 0.18, 0.212), ( 0.47, yf + 0.14, 0.224)],
        radius=0.030, segments=12, samples=22, mat_name="cast_aluminum", col=col, parent=root_parent
    ))
    objs.append(make_tube_along_points(
        "Front_Subframe_RearCross",
        [(-0.50, yf - 0.34, 0.214), (-0.26, yf - 0.36, 0.210), (0.0, yf - 0.36, 0.210),
         ( 0.26, yf - 0.36, 0.210), ( 0.50, yf - 0.34, 0.214)],
        radius=0.028, segments=12, samples=22, mat_name="cast_aluminum", col=col, parent=root_parent
    ))

    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_tube_along_points(
            f"Front_Subframe_SideRail_{tag}",
            [(s * 0.46, yf + 0.15, 0.226), (s * 0.41, yf - 0.08, 0.218), (s * 0.48, yf - 0.34, 0.216)],
            radius=0.032, segments=12, samples=16, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        for ym_sf, sftag in [(yf + 0.15, "Front"), (yf - 0.34, "Rear")]:
            xm_sf = s * (0.46 if sftag == "Front" else 0.49)
            objs.append(make_cylinder(f"Front_Subframe_Bushing_{sftag}_{tag}", radius=0.034, depth=0.056,
                                      segments=20, axis="Z", location=(xm_sf, ym_sf, 0.226), bevel=0.005,
                                      mat_name="rubber_black", col=col, parent=root_parent))
            objs.append(make_cylinder(f"Front_Subframe_Bolt_{sftag}_{tag}", radius=0.011, depth=0.016,
                                      segments=6, axis="Z", location=(xm_sf, ym_sf, 0.195),
                                      mat_name="machined_steel", col=col, parent=root_parent))
            # Стойка крепления подрамника вверх к силовому лонжерону (0 mm BVH!)
            objs.append(make_tube_along_points(
                f"Front_Subframe_RailStrut_{sftag}_{tag}",
                [(xm_sf, ym_sf, 0.252), (s * 0.49, ym_sf, 0.430 if sftag == "Front" else 0.265)],
                radius=0.018, segments=8, samples=6, mat_name="chassis_black", col=col, parent=root_parent
            ))

        # Гидроопоры двигателя V8 M62B44 + литые алюминиевые лапы к полублокам V8!
        objs.append(make_cylinder(f"Engine_HydroMount_{tag}", radius=0.046, depth=0.082, segments=20,
                                  axis="Z", location=(s * 0.34, yf + 0.04, 0.285), bevel=0.006,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Engine_Mount_AluArm_{tag}",
            [(s * 0.145, yf + 0.04, 0.365), (s * 0.25, yf + 0.04, 0.342), (s * 0.34, yf + 0.04, 0.326)],
            radius=0.024, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Engine_Mount_SubframeFoot_{tag}",
            [(s * 0.34, yf + 0.04, 0.244), (s * 0.41, yf + 0.02, 0.222)],
            radius=0.022, segments=10, samples=8, mat_name="cast_aluminum", col=col, parent=root_parent
        ))

        # 2. Алюминиевый поворотный кулак (upright) и ступица (без ШРУСа — чистый RWD!)
        x_kn = s * (S.X_WHEEL_F - 0.082)
        kn_pts = [
            (x_kn, yf, 0.225),
            (x_kn, yf, S.TIRE_RADIUS),
            (x_kn - s * 0.032, yf - 0.010, 0.485),
        ]
        objs.append(make_tube_along_points(f"Front_Steering_Knuckle_{tag}", kn_pts,
                                           radius=0.028, segments=12, samples=12,
                                           mat_name="cast_aluminum", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_WheelHub_Housing_{tag}", radius=0.058, depth=0.072, segments=24,
                                  axis="X", location=(x_kn + s * 0.018, yf, S.TIRE_RADIUS), bevel=0.005,
                                  mat_name="forged_steel", col=col, parent=root_parent))

        # 3. ДВА кованых алюминиевых нижних рычага BMW (Double-Pivot: передняя растяжка + поперечный рычаг!)
        # 3a. Передняя диагональная растяжка (Thrust Arm / Zugstrebe) с крупным гидросайлентблоком
        objs.append(make_tube_along_points(
            f"Front_ThrustArm_Alu_{tag}",
            [(s * 0.44, yf + 0.14, 0.224), (s * 0.56, yf + 0.10, 0.226), (x_kn, yf + 0.025, 0.228)],
            radius=0.022, segments=10, samples=12, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_cylinder(f"Front_ThrustArm_HydroBushing_{tag}", radius=0.032, depth=0.056, segments=18,
                                  axis="Z", location=(s * 0.44, yf + 0.14, 0.224), bevel=0.005,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        # 3b. Поперечный нижний несущий рычаг (Lower Control Arm / Querlenker)
        objs.append(make_tube_along_points(
            f"Front_LowerControlArm_Alu_{tag}",
            [(s * 0.41, yf - 0.08, 0.220), (s * 0.56, yf - 0.04, 0.224), (x_kn, yf - 0.022, 0.226)],
            radius=0.021, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        for (bx, by, bz, bnm) in [(x_kn, yf + 0.025, 0.232, "Thrust"), (x_kn, yf - 0.022, 0.230, "Control")]:
            objs.append(make_cylinder(f"Front_BallJoint_{bnm}_{tag}", radius=0.016, depth=0.026,
                                      segments=14, axis="Z", location=(bx, by, bz),
                                      mat_name="rubber_black", col=col, parent=root_parent))

        # 4. Передняя стойка McPherson (амортизатор + пружина + верхняя опора прямо в купол стакана E38!)
        objs.append(make_cylinder(f"Front_Shock_Body_{tag}", radius=0.026, depth=0.28, segments=20,
                                  axis="Z", location=(s * 0.628, yf - 0.008, 0.515), rotation=(0.0, s * 0.16, 0.0),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Shock_Rod_{tag}", radius=0.010, depth=0.14, segments=16,
                                  axis="Z", location=(s * 0.604, yf - 0.004, 0.662), rotation=(0.0, s * 0.16, 0.0),
                                  mat_name="chrome", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Spring_LowerPerch_{tag}", radius=0.066, depth=0.012, segments=24,
                                  axis="Z", location=(s * 0.630, yf - 0.008, 0.455), rotation=(0.0, s * 0.16, 0.0),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Strut_TopMount_{tag}", radius=0.078, depth=0.028, segments=24,
                                  axis="Z", location=(s * 0.596, yf, 0.712),
                                  mat_name="cast_aluminum", col=col, parent=root_parent))
        objs.append(make_coil_spring(f"Front_CoilSpring_{tag}", radius=0.056, wire_radius=0.0074,
                                     height=0.235, turns=6.0, location=(s * 0.612, yf - 0.004, 0.580),
                                     rotation=(0.0, s * 0.16, 0.0), mat_name="chassis_black",
                                     col=col, parent=root_parent))

        # Стойка стабилизатора к корпусу стойки McPherson
        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(s * 0.545, yf + 0.21, 0.258), (s * 0.585, yf + 0.10, 0.365), (s * 0.635, yf, 0.450)],
            radius=0.008, segments=8, samples=10, mat_name="forged_steel", col=col, parent=root_parent
        ))

    # 5. Передний стабилизатор поперечной устойчивости (Ø26 мм)
    sway_pts = [
        (-0.545, yf + 0.21, 0.258), (-0.455, yf + 0.275, 0.255), (-0.220, yf + 0.290, 0.250),
        ( 0.220, yf + 0.290, 0.250), ( 0.455, yf + 0.275, 0.255), ( 0.545, yf + 0.21, 0.258),
    ]
    objs.append(make_tube_along_points("Front_AntiRoll_Bar", sway_pts, radius=0.014, segments=12,
                                       samples=24, mat_name="chassis_black", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_SwayBar_Clamp_{tag}", size=(0.042, 0.052, 0.048),
                             location=(side * 0.455, yf + 0.265, 0.258), bevel=0.006,
                             mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Front_SwayBar_Bracket_{tag}",
            [(side * 0.455, yf + 0.265, 0.275), (side * 0.485, yf + 0.265, 0.435)],
            radius=0.014, segments=8, samples=6, mat_name="chassis_black", col=col, parent=root_parent
        ))

    # 6. Рулевое управление BMW E38 V8 (рулевой редуктор ZF Servotronic слева + центральная тяга + маятник справа!)
    y_st = yf - 0.175
    z_st = 0.245
    objs.append(make_box("Steering_ZF_Servotronic_Box_L", size=(0.125, 0.155, 0.135),
                         location=(-0.38, y_st + 0.02, z_st + 0.045), bevel=0.014,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_cylinder("Steering_IdlerArm_Pivot_R", radius=0.028, depth=0.095, segments=16,
                              axis="Z", location=(0.38, y_st + 0.02, z_st + 0.035),
                              mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Steering_CenterLink",
                                       [(-0.38, y_st, z_st), (0.0, y_st - 0.02, z_st - 0.005), (0.38, y_st, z_st)],
                                       radius=0.014, segments=10, samples=12,
                                       mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Steering_Intermediate_Shaft",
                                       [(-0.38, y_st + 0.02, z_st + 0.105), (-0.38, 1.04, 0.585), (-0.38, 0.88, 0.720)],
                                       radius=0.012, segments=10, samples=10,
                                       mat_name="forged_steel", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(s * 0.34, y_st, z_st), (s * (S.X_WHEEL_F - 0.088), yf - 0.055, 0.265)],
            radius=0.010, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))

    return objs


def _build_rear_integral_hinterachse(col, root_parent):
    """
    ЛЕГЕНДАРНАЯ ЗАДНЯЯ МНОГОРЫЧАЖНАЯ ПОДВЕСКА BMW E38 'INTEGRAL-HINTERACHSE' (RWD!):
    - Широкий H-подрамник задней оси на 4 массивных сайлентблоках (Tonnenlager), несущий задний дифференциал!
    - Две задние приводные полуоси со внутренними и наружными ШРУСами от заднего редуктора к задним ступицам!
    - На каждую сторону: кованый алюминиевый нижний H-рычаг (Integral-Trapezlenker), верхний рычаг развала,
      верхняя направляющая тяга (Führungslenker), интегральный рычаг у алюминиевого поворотного кулака,
      задняя стойка с пружиной и амортизатором, и задний стабилизатор поперечной устойчивости!
    """
    objs = []
    yr = S.Y_REAR_AXLE       # -1.465 м
    zd = S.Z_DIFF_CENTER     # 0.344 м

    # 1. Широкий H-подрамник Integral-Hinterachse (передняя балка Y=-1.20, задняя балка Y=-1.68, боковины ±0.52)
    objs.append(make_tube_along_points(
        "Rear_Subframe_FrontCross",
        [(-0.54, yr + 0.24, 0.265), (-0.28, yr + 0.27, 0.275), (0.0, yr + 0.275, 0.278),
         ( 0.28, yr + 0.27, 0.275), ( 0.54, yr + 0.24, 0.265)],
        radius=0.032, segments=12, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_tube_along_points(
        "Rear_Subframe_RearCross",
        [(-0.52, yr - 0.21, 0.325), (-0.24, yr - 0.23, 0.338), (0.0, yr - 0.235, 0.342),
         ( 0.24, yr - 0.23, 0.338), ( 0.52, yr - 0.21, 0.325)],
        radius=0.030, segments=12, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))
    # Центральные кронштейны крепления заднего дифференциала к задней и передней поперечинам подрамника!
    objs.append(make_box("Rear_Subframe_DiffMount_Rear", size=(0.145, 0.085, 0.075),
                         location=(0.0, yr - 0.195, zd), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=root_parent))
    objs.append(make_box("Rear_Subframe_DiffMount_Front", size=(0.125, 0.145, 0.068),
                         location=(0.0, yr + 0.175, 0.295), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=root_parent))

    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_tube_along_points(
            f"Rear_Subframe_SideRail_{tag}",
            [(s * 0.54, yr + 0.24, 0.265), (s * 0.46, yr, 0.285), (s * 0.52, yr - 0.21, 0.325)],
            radius=0.032, segments=12, samples=14, mat_name="chassis_black", col=col, parent=root_parent
        ))
        # 4 массивных резинометаллических гуммилагера (Tonnenlager) крепления к лонжеронам кузова!
        for (xm_b, ym_b, zm_b, btag) in [
            (s * 0.54, yr + 0.24, 0.310, "Front"),
            (s * 0.52, yr - 0.21, 0.365, "Rear"),
        ]:
            objs.append(make_cylinder(f"Rear_Subframe_Tonnenlager_{btag}_{tag}", radius=0.042, depth=0.095,
                                      segments=20, axis="Z", location=(xm_b, ym_b, zm_b), bevel=0.006,
                                      mat_name="rubber_black", col=col, parent=root_parent))

        # 2. Алюминиевый задний кулак-носитель ступицы (Rear Hub Carrier)
        x_hub = s * (S.X_WHEEL_R - 0.078)
        objs.append(make_cylinder(f"Rear_HubCarrier_{tag}", radius=0.064, depth=0.088, segments=22,
                                  axis="X", location=(x_hub, yr, zd), bevel=0.006,
                                  mat_name="cast_aluminum", col=col, parent=root_parent))

        # 3. Кованый алюминиевый нижний H-рычаг (Integral-Trapezlenker — 2 ветви + поперечная перемычка!)
        objs.append(make_tube_along_points(
            f"Rear_Lower_HArm_FrontBranch_{tag}",
            [(s * 0.48, yr + 0.16, 0.265), (s * 0.60, yr + 0.08, 0.268), (x_hub, yr + 0.035, 0.275)],
            radius=0.022, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Rear_Lower_HArm_RearBranch_{tag}",
            [(s * 0.48, yr - 0.16, 0.305), (s * 0.60, yr - 0.10, 0.292), (x_hub, yr - 0.045, 0.280)],
            radius=0.022, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_box(f"Rear_Lower_HArm_Web_{tag}", size=(0.145, 0.165, 0.024),
                             location=(s * 0.59, yr, 0.278), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=root_parent))

        # Кронштейн-башня заднего подрамника под верхние рычаги Integral-Hinterachse (0 mm BVH!)
        objs.append(make_box(f"Rear_Subframe_UpperBracket_{tag}", size=(0.068, 0.24, 0.165),
                             location=(s * 0.475, yr + 0.04, 0.355), bevel=0.008,
                             mat_name="chassis_black", col=col, parent=root_parent))
        # Верхний поперечный рычаг развала + верхняя направляющая тяга + интегральный шарнир!
        objs.append(make_tube_along_points(
            f"Rear_Upper_CamberArm_{tag}",
            [(s * 0.47, yr - 0.04, 0.412), (s * 0.58, yr - 0.02, 0.408), (x_hub, yr - 0.01, 0.398)],
            radius=0.015, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Rear_Upper_GuideLink_{tag}",
            [(s * 0.48, yr + 0.12, 0.402), (s * 0.60, yr + 0.06, 0.400), (x_hub, yr + 0.02, 0.396)],
            radius=0.014, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Rear_Integral_Link_{tag}",
            [(x_hub, yr - 0.04, 0.280), (x_hub, yr - 0.04, 0.398)],
            radius=0.014, segments=10, samples=6, mat_name="forged_steel", col=col, parent=root_parent
        ))

        # 4. ЗАДНИЕ ПРИВОДНЫЕ ПОЛУОСИ СО ШРУСАМИ (RWD: от фланцев редуктора ±0.145 до задних ступиц ±0.706!)
        objs.append(make_cylinder(f"Rear_CV_AxleShaft_{tag}", radius=0.016, depth=0.45, segments=16,
                                  axis="X", location=(s * 0.425, yr, zd),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_InnerJoint_{tag}", radius=0.052, depth=0.048, segments=20,
                                  axis="X", location=(s * 0.162, yr, zd), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_InnerBoot_{tag}", radius=0.046, r_top=0.022, depth=0.086,
                                  segments=18, axis="X", location=(s * 0.224, yr, zd),
                                  rotation=(0.0, 0.0, math.pi if side < 0 else 0.0),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_OuterJoint_{tag}", radius=0.048, depth=0.056, segments=20,
                                  axis="X", location=(s * 0.658, yr, zd), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_CV_OuterBoot_{tag}", radius=0.044, r_top=0.022, depth=0.086,
                                  segments=18, axis="X", location=(s * 0.596, yr, zd),
                                  rotation=(0.0, 0.0, 0.0 if side < 0 else math.pi),
                                  mat_name="rubber_black", col=col, parent=root_parent))

        # 5. Задняя амортизационная стойка (амортизатор + коаксиальная пружина в нише задней арки!)
        objs.append(make_cylinder(f"Rear_Shock_Body_{tag}", radius=0.024, depth=0.28, segments=18,
                                  axis="Z", location=(s * 0.615, yr - 0.065, 0.430),
                                  rotation=(0.12, 0.0, 0.0), mat_name="chassis_black",
                                  col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_Shock_Rod_{tag}", radius=0.009, depth=0.14, segments=14,
                                  axis="Z", location=(s * 0.615, yr - 0.045, 0.610),
                                  rotation=(0.12, 0.0, 0.0), mat_name="chrome",
                                  col=col, parent=root_parent))
        objs.append(make_coil_spring(f"Rear_CoilSpring_{tag}", radius=0.052, wire_radius=0.0070,
                                     height=0.220, turns=6.0, location=(s * 0.615, yr - 0.058, 0.485),
                                     rotation=(0.12, 0.0, 0.0), mat_name="chassis_black",
                                     col=col, parent=root_parent))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.072, 0.098, 0.042),
                             location=(s * 0.615, yr - 0.036, 0.680), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=root_parent))

        # Стойка заднего стабилизатора
        objs.append(make_tube_along_points(
            f"Rear_SwayBar_EndLink_{tag}",
            [(s * 0.535, yr - 0.16, 0.305), (s * 0.545, yr - 0.18, 0.255)],
            radius=0.007, segments=8, samples=6, mat_name="forged_steel", col=col, parent=root_parent
        ))

    # Задний стабилизатор поперечной устойчивости (огибает задний редуктор снизу-сзади!)
    r_sway = [
        (-0.545, yr - 0.18, 0.255), (-0.36, yr - 0.24, 0.260), (0.0, yr - 0.255, 0.265),
        ( 0.36, yr - 0.24, 0.260), ( 0.545, yr - 0.18, 0.255),
    ]
    objs.append(make_tube_along_points("Rear_AntiRoll_Bar", r_sway, radius=0.011, segments=10,
                                       samples=20, mat_name="chassis_black", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Rear_SwayBar_Clamp_{tag}", size=(0.036, 0.044, 0.072),
                             location=(side * 0.34, yr - 0.235, 0.295), bevel=0.005,
                             mat_name="rubber_black", col=col, parent=root_parent))

    return objs


def _build_dual_v8_exhaust_and_fuel_system(col, root_parent):
    """
    НАСТОЯЩАЯ ДВОЙНАЯ (ЛЕВАЯ + ПРАВАЯ) ВЫХЛОПНАЯ СИСТЕМА V8 M62B44 BMW 740i:
    - 2 даунпайпа (от левого и правого выпускных коллекторов V8) -> 2 катализатора ->
      центральный двойной X-pipe / резонатор в тоннеле (ниже кардана с теплоэкраном!) ->
      разводка влево и вправо вокруг заднего редуктора и ниши запаски ->
      2 симметричных овальных задних глушителя (L + R) со скрытыми патрубками СТРОГО ВНУТРИ заднего бампера!
    - Седлообразный топливный бак 85 л BMW E38 (над карданным валом) + заливная горловина + магистрали!
    """
    objs = []

    # 1. ДВОЙНАЯ ВЫХЛОПНАЯ СИСТЕМА V8 (Левый и правый тракты полностью симметричны!)
    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        # Даунпайп от выпускного коллектора каждого полублока V8 к катализатору -> в тоннель (строго ПОД днищем!)
        dp_pts = [
            (s * 0.31, 1.36, 0.43),
            (s * 0.28, 1.18, 0.275),
            (s * 0.20, 0.90, 0.212),
            (s * 0.135, 0.62, 0.210),
            (s * 0.088, 0.28, 0.218),
        ]
        objs.append(make_tube_along_points(f"Exhaust_V8_Downpipe_{tag}", dp_pts, radius=0.025,
                                           segments=14, samples=22, mat_name="exhaust_steel",
                                           col=col, parent=root_parent))
        # Каталитический нейтрализатор (по одному на каждый ряд V8 — строго ПОД наклонным моторным щитом!)
        objs.append(make_cylinder(f"Exhaust_V8_Cat_{tag}", radius=0.044, depth=0.25, segments=22,
                                  axis="Y", location=(s * 0.195, 0.91, 0.212), rotation=(0.06, 0.0, -s * 0.18),
                                  bevel=0.012, mat_name="exhaust_steel", col=col, parent=root_parent))

        # Средняя и задняя труба (идёт параллельно кардану в тоннеле -> огибает задний редуктор -> к своему глушителю!)
        rear_pipe = [
            (s * 0.088,  0.28, 0.226),
            (s * 0.088, -0.58, 0.226),
            (s * 0.220, -1.04, 0.236),
            (s * 0.360, -1.36, 0.255),
            (s * 0.440, -1.72, 0.275),
            (s * 0.515, -2.02, 0.285),
        ]
        objs.append(make_tube_along_points(f"Exhaust_V8_MainPipe_{tag}", rear_pipe, radius=0.025,
                                           segments=14, samples=26, mat_name="exhaust_steel",
                                           col=col, parent=root_parent))

        # Два симметричных овальных задних глушителя V8 (X = ±0.515, Y = -2.20, задний срез Y = -2.385 — СТРОГО ВНУТРИ БАМПЕРА -2.661!)
        muf_o = make_cylinder(f"Exhaust_V8_RearMuffler_{tag}", radius=0.102, depth=0.37, segments=24,
                              axis="Y", location=(s * 0.515, -2.20, 0.285), bevel=0.018,
                              mat_name="exhaust_steel", col=col, parent=root_parent)
        muf_o.scale = (1.02, 1.0, 0.64)
        objs.append(muf_o)
        # Кронштейн подвеса глушителя к заднему лонжерону (0 mm BVH!)
        objs.append(make_box(f"Exhaust_V8_MufflerHanger_{tag}", size=(0.028, 0.042, 0.115),
                             location=(s * 0.515, -2.20, 0.368), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=root_parent))
        # Аккуратный скрытый выхлопной патрубок V8 (загнут вниз строго ПОД задним бампером, Y_end = -2.475 < -2.661!)
        tip_pts = [
            (s * 0.515, -2.38, 0.276),
            (s * 0.515, -2.455, 0.264),
            (s * 0.515, -2.480, 0.228),
        ]
        objs.append(make_tube_along_points(f"Exhaust_V8_HiddenTip_{tag}", tip_pts, radius=0.024,
                                           segments=18, samples=10, cap_ends=False,
                                           mat_name="exhaust_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Exhaust_V8_TipBore_{tag}", radius=0.020, depth=0.012, segments=16,
                                  axis="Z", location=(s * 0.515, -2.478, 0.232),
                                  rotation=(0.55, 0.0, 0.0), mat_name="rubber_black",
                                  col=col, parent=root_parent))
        # Теплоэкран над каждым задним глушителем
        objs.append(make_box(f"Exhaust_Rear_HeatShield_{tag}", size=(0.24, 0.44, 0.010),
                             location=(s * 0.515, -2.20, 0.360), bevel=0.004,
                             mat_name="heat_shield", col=col, parent=root_parent))

    # Центральный V8 X-pipe / резонатор (объединяет левую и правую трубы под карданным валом!)
    objs.append(make_box("Exhaust_V8_Center_XPipe_Resonator", size=(0.245, 0.48, 0.082),
                         location=(0.0, -0.18, 0.228), bevel=0.028,
                         mat_name="exhaust_steel", col=col, parent=root_parent))
    # Алюминиевый теплоэкран тоннеля (над карданным валом и выхлопом V8!)
    objs.append(make_box("Exhaust_Tunnel_HeatShield", size=(0.26, 1.64, 0.012),
                         location=(0.0, -0.16, 0.378), bevel=0.004,
                         mat_name="heat_shield", col=col, parent=root_parent))

    # 2. Седлообразный топливный бак 85 л BMW E38 (огибает карданный вал строго ПОД полом и задним сиденьем!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Fuel_Tank_Saddle_{tag}", size=(0.40, 0.30, 0.104),
                             location=(side * 0.36, -1.16, 0.248), bevel=0.028, bevel_segs=3,
                             mat_name="hdpe_tank", col=col, parent=root_parent))
        objs.append(make_box(f"Fuel_Tank_Strap_{tag}", size=(0.036, 0.32, 0.008),
                             location=(side * 0.36, -1.16, 0.194), bevel=0.002,
                             mat_name="chassis_black", col=col, parent=root_parent))
    # Верхняя перемычка седлового бака над карданом
    objs.append(make_box("Fuel_Tank_SaddleBridge", size=(0.44, 0.26, 0.044),
                         location=(0.0, -1.16, 0.336), bevel=0.012,
                         mat_name="hdpe_tank", col=col, parent=root_parent))
    filler_pts = [
        (0.54, -1.18, 0.28), (0.68, -1.48, 0.46), (0.80, -1.85, 0.72), (0.85, -1.945, 0.775),
    ]
    objs.append(make_tube_along_points("Fuel_Filler_Pipe", filler_pts, radius=0.024, segments=12,
                                       samples=16, mat_name="hdpe_tank", col=col, parent=root_parent))

    # 3. Топливные и тормозные магистрали вдоль днища
    for dx_l, col_m, lname, mid_rear, end_pt in [
        ( 0.36, "rubber_black", "Fuel_Line_Supply",  ( 0.36, -0.92, 0.200), ( 0.36, -1.14, 0.25)),
        ( 0.39, "rubber_black", "Fuel_Line_Return",  ( 0.39, -0.92, 0.200), ( 0.39, -1.14, 0.25)),
        (-0.36, "copper",       "Brake_Line_RearL",  (-0.40, -1.24, 0.295), (-0.60, -1.42, 0.34)),
        (-0.33, "copper",       "Brake_Line_RearR",  (-0.32, -1.24, 0.298), ( 0.60, -1.42, 0.34)),
    ]:
        pts_l = [(dx_l, 1.12, 0.30), (dx_l, 0.78, 0.198), (dx_l, -0.80, 0.198), mid_rear, end_pt]
        objs.append(make_tube_along_points(lname, pts_l, radius=0.0040, segments=6, samples=22,
                                           mat_name=col_m, col=col, parent=root_parent))

    return objs


def build_chassis_and_suspension(root_parent):
    col_ch = get_or_create_collection("03_Chassis_Underbody")
    col_su = get_or_create_collection("04_Suspension_Steering_Brakes")
    _build_unibody_and_underbody(col_ch, root_parent)
    _build_front_bmw_2link_suspension(col_su, root_parent)
    _build_rear_integral_hinterachse(col_su, root_parent)
    _build_dual_v8_exhaust_and_fuel_system(col_ch, root_parent)
