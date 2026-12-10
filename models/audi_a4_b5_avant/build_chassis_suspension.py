# -*- coding: utf-8 -*-
"""
Шасси, днище, силовая структура кузова, 4-рычажная передняя подвеска, торсионная балка,
выхлопная система 1.9 TDI и топливная система Audi A4 B5 (8D, 1999) Avant (PL45, WHEELBASE=2.617, LENGTH=4.488):
- Все координаты точно адаптированы под укороченную базу (2617 мм) и свесы Audi A4 B5 Avant;
- Ниша запаски строго на Y=-1.735 (0 клиппинга с задним бампером -2.2875!);
- 4-рычажная алюминиевая передняя подвеска PL45 с подрамником, рулевой рейкой, стабилизатором и ШРУСами;
- Задняя торсионная балка с раздельными пружинами и амортизаторами;
- Выхлопная система 1.9 TDI с двумя загнутыми вниз дизельными патрубками слева (точно как на фото 09!).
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
    """Несущее днище PL45, лонжероны, тоннель, моторный щит, «телевизор», ниша запаски, подкрылки."""
    objs = []
    yw = S.Y_SPARE_WELL  # -1.735

    # 1. Днище кузова (строго по BS.eval_floorpan_z, до Y=-1.39 — стык с полом багажника Avant!)
    x_prof = [-0.76, -0.70, -0.57, -0.34, -0.175, -0.132, -0.072, 0.0, 0.072, 0.132, 0.175, 0.34, 0.57, 0.70, 0.76]
    g_floor = []
    for iy in range(18):
        y = -1.39 + (S.Y_FIREWALL - (-1.39)) * iy / 17.0
        row = [Vector((x, y, BS.eval_floorpan_z(x, y))) for x in x_prof]
        g_floor.append(row)
    fl_obj = create_mesh_object("Underbody_Floorpan", build_grid_bmesh(g_floor),
                                mat_name="underbody_coating", col=col, parent=root_parent,
                                smooth=True, edge_split_deg=45.0)
    add_solidify(fl_obj, thickness=0.016, offset=-1.0)
    objs.append(fl_obj)

    # 2. Металлический пол багажника Avant с круглым вырезом R=0.342 под полноразмерную запаску (Y=-1.735)
    g_deck = []
    n_d = 36
    x_hlf, y_min_d, y_max_d, z_d = 0.57, -2.14, -1.39, 0.456
    for k in range(n_d):
        a = 2.0 * math.pi * k / n_d
        ca, sa = math.cos(a), math.sin(a)
        p_in = Vector((0.342 * ca, yw + 0.342 * sa, z_d))
        s_t = 10.0
        if ca > 1e-4: s_t = min(s_t, x_hlf / ca)
        elif ca < -1e-4: s_t = min(s_t, -x_hlf / ca)
        if sa > 1e-4: s_t = min(s_t, (y_max_d - yw) / sa)
        elif sa < -1e-4: s_t = min(s_t, (y_min_d - yw) / sa)
        p_out = Vector((s_t * ca, yw + s_t * sa, z_d))
        g_deck.append([p_in, p_out])
    deck_o = create_mesh_object("Trunk_Floor_RearDeck", build_grid_bmesh(g_deck, closed_u=True, closed_v=False),
                                mat_name="underbody_coating", col=col, parent=root_parent, smooth=False)
    add_solidify(deck_o, thickness=0.012, offset=-1.0)
    objs.append(deck_o)

    # Конусная штампованная ниша запаски (Y=-1.735, задняя стенка на -2.077 -> 210 мм запаса до бампера!)
    g_well = []
    w_prof = [
        (0.342, 0.454),
        (0.330, 0.435),
        (0.308, 0.340),
        (0.282, 0.268),
        (0.262, 0.258),
        (0.012, 0.256),
    ]
    for k in range(36):
        a = 2.0 * math.pi * k / 36.0
        ca, sa = math.cos(a), math.sin(a)
        g_well.append([Vector((pr * ca, yw + pr * sa, pz)) for (pr, pz) in w_prof])
    objs.append(create_mesh_object("Spare_Wheel_Well_Stamped",
                                   build_grid_bmesh(g_well, closed_u=True, closed_v=False),
                                   mat_name="underbody_coating", col=col, parent=root_parent,
                                   smooth=True, edge_split_deg=42.0))
    for ang_r in [0.0, math.pi / 2.0]:
        objs.append(make_box(f"Spare_Well_Rib_{int(math.degrees(ang_r))}", size=(0.42, 0.022, 0.010),
                             location=(0.0, yw, 0.254), rotation=(0.0, 0.0, ang_r), bevel=0.003,
                             mat_name="underbody_coating", col=col, parent=root_parent))
    objs.append(make_cylinder("Spare_Well_DrainPlug", radius=0.022, depth=0.008, segments=16,
                              axis="Z", location=(0.0, yw, 0.252),
                              mat_name="rubber_black", col=col, parent=root_parent))

    # 3. Продольные силовые лонжероны кузова + стаканы стоек + подкрылки
    for side, tag in [(-1, "L"), (1, "R")]:
        rail_pts = [
            (side * 0.46,  2.01, 0.42),
            (side * 0.46,  1.48, 0.42),
            (side * 0.48,  1.00, 0.250),
            (side * 0.51,  0.68, 0.184),
            (side * 0.51, -0.92, 0.184),
            (side * 0.49, -1.31, 0.350),
            (side * 0.47, -2.08, 0.400),
        ]
        objs.append(make_tube_along_points(f"Chassis_FrameRail_{tag}", rail_pts,
                                           radius=0.022, segments=8, samples=34,
                                           mat_name="underbody_coating", col=col, parent=root_parent))
        objs.append(make_box(f"EngineBay_FrameRail_White_{tag}", size=(0.070, 0.90, 0.080),
                             location=(side * 0.465, 1.54, 0.430), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=root_parent))
        g_twr = []
        twr_prof = [
            (0.130, 0.470),
            (0.120, 0.550),
            (0.104, 0.640),
            (0.090, 0.692),
            (0.074, 0.702),
            (0.036, 0.702),
            (0.034, 0.690),
        ]
        for k in range(28):
            a = 2.0 * math.pi * k / 28.0
            ca, sa = math.cos(a), math.sin(a)
            g_twr.append([Vector((side * 0.555 + pr * ca, S.Y_FRONT_AXLE + pr * sa, pz)) for (pr, pz) in twr_prof])
        objs.append(create_mesh_object(f"EngineBay_StrutTower_{tag}",
                                       build_grid_bmesh(g_twr, closed_u=True, closed_v=False),
                                       mat_name="paint_white_inner", col=col, parent=root_parent,
                                       smooth=True, edge_split_deg=42.0))
        objs.append(make_hollow_cylinder(f"EngineBay_StrutMountRing_{tag}", r_outer=0.066, r_inner=0.032,
                                         depth=0.006, segments=24, axis="Z",
                                         location=(side * 0.555, S.Y_FRONT_AXLE, 0.704),
                                         mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"EngineBay_StrutCap_{tag}", radius=0.032, depth=0.014, segments=20,
                                  axis="Z", location=(side * 0.555, S.Y_FRONT_AXLE, 0.706), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        for kb in range(3):
            ab = 2.0 * math.pi * kb / 3.0 + 0.5
            objs.append(make_cylinder(f"EngineBay_StrutBolt_{tag}_{kb+1}", radius=0.0065, depth=0.010,
                                      segments=6, axis="Z",
                                      location=(side * 0.555 + 0.050 * math.cos(ab),
                                                S.Y_FRONT_AXLE + 0.050 * math.sin(ab), 0.708),
                                      mat_name="machined_steel", col=col, parent=root_parent))
        for dy_p, ptag in [(-0.070, "R"), (0.070, "F")]:
            objs.append(make_cylinder(f"EngineBay_StrutAccessPlug_{tag}_{ptag}", radius=0.013, depth=0.006,
                                      segments=14, axis="Z",
                                      location=(side * 0.555, S.Y_FRONT_AXLE + dy_p, 0.699),
                                      mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_box(f"EngineBay_InnerFenderApron_{tag}", size=(0.030, 0.84, 0.21),
                             location=(side * 0.650, 1.44, 0.580), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=root_parent))

        # 4. Подкрылки (40 сегментов)
        for (y_ax, r_a, wtag, dx_list) in [
            (S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "Front", [0.022, 0.128, 0.230]),
            (S.Y_REAR_AXLE,  S.ARCH_RADIUS_R, "Rear",  [0.022, 0.108, 0.192]),
        ]:
            g_wh = []
            for dx in dx_list:
                row = []
                for k in range(40):
                    ang = math.radians(-10 + 200 * k / 39.0)
                    y_p = y_ax - (r_a - 0.005) * math.cos(ang)
                    z_p = max(0.178, S.TIRE_RADIUS + (r_a - 0.005) * math.sin(ang))
                    x_edge = BS.eval_body_side_x(y_p, z_p, include_wheel_flare=False) - dx
                    row.append(Vector((side * x_edge, y_p, z_p)))
                g_wh.append(row)
            objs.append(create_mesh_object(f"Wheelhouse_Liner_{wtag}_{tag}", build_grid_bmesh(g_wh),
                                           mat_name="trim_black_matte", col=col, parent=root_parent,
                                           smooth=True))

    # 5. Основной моторный щит (Y_FIREWALL=0.960) + перегородка водоотводного короба (Y_PLENUM_WALL=1.115)
    objs.append(make_box("Chassis_Main_Firewall", size=(1.44, 0.026, 0.56),
                         location=(0.0, S.Y_FIREWALL, 0.545), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    objs.append(make_box("Chassis_Plenum_FalseFirewall", size=(1.34, 0.022, 0.24),
                         location=(0.0, S.Y_PLENUM_WALL, 0.650), bevel=0.005,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Plenum_Upper_RubberSeal",
                                       [(-0.65, S.Y_PLENUM_WALL, 0.776), (0.0, S.Y_PLENUM_WALL + 0.015, 0.776),
                                        (0.65, S.Y_PLENUM_WALL, 0.776)],
                                       radius=0.010, segments=10, samples=16,
                                       mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Chassis_Plenum_Floor", size=(1.36, 0.175, 0.016),
                         location=(0.0, 0.5 * (S.Y_FIREWALL + S.Y_PLENUM_WALL), 0.585), bevel=0.003,
                         mat_name="paint_white_inner", col=col, parent=root_parent))

    # 6. Передняя панель («телевизор» / lock carrier) + усилители бамперов (строго за решёткой, 0 пересечений с фарами!)
    objs.append(make_box("Front_LockCarrier_TopBeam", size=(0.76, 0.060, 0.036),
                         location=(0.0, 2.005, 0.638), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Front_LockCarrier_BotBeam", size=(1.04, 0.066, 0.046),
                         location=(0.0, 2.030, 0.240), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_LockCarrier_Side_{tag}", size=(0.056, 0.062, 0.39),
                             location=(side * 0.375, 2.000, 0.438), bevel=0.006,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
        objs.append(make_box(f"Front_Bumper_CrashBox_{tag}", size=(0.062, 0.088, 0.070),
                             location=(side * 0.395, 2.042, 0.430), bevel=0.005,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Front_Hood_Latch_Lock", size=(0.100, 0.052, 0.060),
                         location=(0.0, 2.052, 0.635), bevel=0.005,
                         mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_box("Front_Bumper_CrashBar", size=(0.94, 0.044, 0.072),
                         location=(0.0, 2.088, 0.430), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Rear_Bumper_CrashBar", size=(0.94, 0.044, 0.070),
                         location=(0.0, -2.145, 0.435), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=root_parent))

    # 7. Аэродинамические щитки днища
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Underbody_AeroShield_{tag}", size=(0.35, 1.54, 0.010),
                             location=(side * 0.41, -0.06, 0.180), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=root_parent))

    return objs


def _build_front_4link_suspension(col, root_parent):
    """Легендарная 4-рычажная алюминиевая передняя подвеска Audi A4 B5 (PL45)!"""
    objs = []
    yf = S.Y_FRONT_AXLE  # +1.3085 м

    # 1. H-подрамник PL45
    objs.append(make_tube_along_points(
        "Front_Subframe_FrontCross",
        [(-0.43, yf + 0.12, 0.218), (-0.27, yf + 0.16, 0.212), (0.0, yf + 0.17, 0.210),
         ( 0.27, yf + 0.16, 0.212), ( 0.43, yf + 0.12, 0.218)],
        radius=0.027, segments=12, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_tube_along_points(
        "Front_Subframe_RearCross",
        [(-0.47, yf - 0.34, 0.210), (-0.25, yf - 0.36, 0.206), (0.0, yf - 0.36, 0.206),
         ( 0.25, yf - 0.36, 0.206), ( 0.47, yf - 0.34, 0.210)],
        radius=0.026, segments=12, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))
    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_tube_along_points(
            f"Front_Subframe_SideRail_{tag}",
            [(s * 0.42, yf + 0.14, 0.220), (s * 0.38, yf - 0.06, 0.214), (s * 0.45, yf - 0.34, 0.212)],
            radius=0.030, segments=12, samples=16, mat_name="chassis_black", col=col, parent=root_parent
        ))
        for ym_sf, sftag in [(yf + 0.14, "Front"), (yf - 0.34, "Rear")]:
            xm_sf = s * (0.42 if sftag == "Front" else 0.46)
            objs.append(make_cylinder(f"Front_Subframe_Bushing_{sftag}_{tag}", radius=0.034, depth=0.056,
                                      segments=20, axis="Z", location=(xm_sf, ym_sf, 0.220), bevel=0.005,
                                      mat_name="rubber_black", col=col, parent=root_parent))
            objs.append(make_cylinder(f"Front_Subframe_Bolt_{sftag}_{tag}", radius=0.011, depth=0.016,
                                      segments=6, axis="Z", location=(xm_sf, ym_sf, 0.190),
                                      mat_name="machined_steel", col=col, parent=root_parent))

        # Гидроопора двигателя (соединяет блок цилиндров на Y≈1.65 с подрамником и лонжероном!)
        ym_eng = yf + 0.34
        objs.append(make_cylinder(f"Engine_HydroMount_{tag}", radius=0.044, depth=0.084, segments=20,
                                  axis="Z", location=(s * 0.29, ym_eng, 0.292), bevel=0.006,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Engine_Mount_AluArm_{tag}",
            [(s * 0.090, ym_eng, 0.352), (s * 0.19, ym_eng, 0.342), (s * 0.29, ym_eng, 0.334)],
            radius=0.022, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Engine_Mount_LowerBracket_{tag}",
            [(s * 0.29, ym_eng, 0.250), (s * 0.39, yf + 0.25, 0.230), (s * 0.42, yf + 0.14, 0.220)],
            radius=0.020, segments=10, samples=10, mat_name="chassis_black", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Engine_Mount_RailBrace_{tag}",
            [(s * 0.29, ym_eng, 0.255), (s * 0.45, ym_eng, 0.405)],
            radius=0.016, segments=8, samples=8, mat_name="chassis_black", col=col, parent=root_parent
        ))
        # Опора 5-МКПП к задней поперечине подрамника
        objs.append(make_tube_along_points(
            f"Gearbox_Mount_AluArm_{tag}",
            [(s * 0.112, yf - 0.30, 0.262), (s * 0.23, yf - 0.32, 0.256), (s * 0.29, yf - 0.34, 0.242)],
            radius=0.018, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_box(f"Gearbox_Mount_Bracket_{tag}", size=(0.068, 0.088, 0.056),
                             location=(s * 0.29, yf - 0.345, 0.226), bevel=0.008,
                             mat_name="rubber_black", col=col, parent=root_parent))

        # 2. Высокий поворотный кулак 4-link
        x_kn = s * (S.X_WHEEL_F - 0.078)
        kn_pts = [
            (x_kn, yf, 0.215),
            (x_kn, yf, 0.316),
            (x_kn - s * 0.044, yf - 0.015, 0.510),
            (x_kn - s * 0.076, yf - 0.018, 0.608),
        ]
        objs.append(make_tube_along_points(f"Front_Steering_Knuckle_{tag}", kn_pts,
                                           radius=0.025, segments=12, samples=14,
                                           mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_WheelHub_Housing_{tag}", radius=0.056, depth=0.065, segments=24,
                                  axis="X", location=(x_kn + s * 0.015, yf, S.TIRE_RADIUS), bevel=0.005,
                                  mat_name="forged_steel", col=col, parent=root_parent))

        # 3. 4 кованых алюминиевых рычага 4-link
        objs.append(make_tube_along_points(
            f"Front_Lower_FrontArm_{tag}",
            [(s * 0.37, yf + 0.04, 0.218), (s * 0.52, yf + 0.03, 0.223), (x_kn, yf + 0.015, 0.223)],
            radius=0.020, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_cylinder(f"Front_Lower_FrontBushing_{tag}", radius=0.026, depth=0.056, segments=18,
                                  axis="Y", location=(s * 0.37, yf + 0.04, 0.218), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Front_Lower_RearCurvedArm_{tag}",
            [(s * 0.42, yf - 0.31, 0.213), (s * 0.55, yf - 0.19, 0.220), (x_kn, yf - 0.022, 0.218)],
            radius=0.022, segments=10, samples=14, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_cylinder(f"Front_Lower_RearHydroBushing_{tag}", radius=0.034, depth=0.058, segments=20,
                                  axis="Z", location=(s * 0.42, yf - 0.31, 0.213), bevel=0.005,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Front_Upper_FrontArm_{tag}",
            [(s * 0.525, yf + 0.085, 0.614), (s * 0.565, yf + 0.055, 0.611), (x_kn - s * 0.074, yf + 0.012, 0.608)],
            radius=0.013, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Front_Upper_RearArm_{tag}",
            [(s * 0.525, yf - 0.095, 0.614), (s * 0.565, yf - 0.060, 0.611), (x_kn - s * 0.076, yf - 0.024, 0.608)],
            radius=0.013, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        for (bx, by, bz, bnm) in [
            (x_kn, yf + 0.015, 0.226, "LF"), (x_kn, yf - 0.022, 0.223, "LR"),
            (x_kn - s * 0.074, yf + 0.012, 0.600, "UF"), (x_kn - s * 0.076, yf - 0.024, 0.600, "UR"),
        ]:
            objs.append(make_cylinder(f"Front_BallJoint_{bnm}_{tag}", radius=0.015, depth=0.024,
                                      segments=14, axis="Z", location=(bx, by, bz),
                                      mat_name="rubber_black", col=col, parent=root_parent))

        # 4. Амортизационная стойка + вилка + пружина
        for dy_f in [-0.038, 0.038]:
            objs.append(make_tube_along_points(
                f"Front_Strut_Fork_{tag}_{'F' if dy_f > 0 else 'R'}",
                [(s * 0.515, yf + 0.03 + dy_f * 0.3, 0.223),
                 (s * 0.530, yf + dy_f, 0.315),
                 (s * 0.545, yf + 0.005, 0.390)],
                radius=0.012, segments=8, samples=8, mat_name="cast_aluminum", col=col, parent=root_parent
            ))
        objs.append(make_cylinder(f"Front_Shock_Body_{tag}", radius=0.024, depth=0.27, segments=20,
                                  axis="Z", location=(s * 0.548, yf, 0.508), rotation=(0.0, s * 0.08, 0.0),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Shock_Rod_{tag}", radius=0.009, depth=0.105, segments=16,
                                  axis="Z", location=(s * 0.556, yf, 0.640), rotation=(0.0, s * 0.06, 0.0),
                                  mat_name="chrome", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Spring_LowerPerch_{tag}", radius=0.060, depth=0.012, segments=24,
                                  axis="Z", location=(s * 0.545, yf, 0.422), rotation=(0.0, s * 0.08, 0.0),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Strut_TopMount_{tag}", radius=0.074, depth=0.028, segments=24,
                                  axis="Z", location=(s * 0.558, yf, 0.680),
                                  mat_name="cast_aluminum", col=col, parent=root_parent))
        objs.append(make_coil_spring(f"Front_CoilSpring_{tag}", radius=0.052, wire_radius=0.0068,
                                     height=0.240, turns=6.0, location=(s * 0.552, yf, 0.548),
                                     rotation=(0.0, s * 0.06, 0.0), mat_name="chassis_black",
                                     col=col, parent=root_parent))

        # 5. С-образная стойка стабилизатора + приводной вал с ШРУСами
        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(s * 0.515, yf + 0.14, 0.252), (s * 0.535, yf + 0.11, 0.238), (s * 0.525, yf + 0.045, 0.226)],
            radius=0.009, segments=8, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_cylinder(f"Front_CV_AxleShaft_{tag}", radius=0.015, depth=0.39, segments=16,
                                  axis="X", location=(s * 0.405, yf, 0.314),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_CV_InnerJoint_{tag}", radius=0.052, depth=0.048, segments=20,
                                  axis="X", location=(s * 0.162, yf, S.Z_DIFF_CENTER), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_CV_InnerBoot_{tag}", radius=0.046, r_top=0.022, depth=0.084,
                                  segments=18, axis="X", location=(s * 0.222, yf, S.Z_DIFF_CENTER),
                                  rotation=(0.0, 0.0, math.pi if side < 0 else 0.0),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_CV_OuterJoint_{tag}", radius=0.046, depth=0.058, segments=20,
                                  axis="X", location=(s * 0.632, yf, 0.316), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_CV_OuterBoot_{tag}", radius=0.044, r_top=0.021, depth=0.084,
                                  segments=18, axis="X", location=(s * 0.572, yf, 0.316),
                                  rotation=(0.0, 0.0, 0.0 if side < 0 else math.pi),
                                  mat_name="rubber_black", col=col, parent=root_parent))

    # 6. Передний стабилизатор поперечной устойчивости
    sway_pts = [
        (-0.515, yf + 0.145, 0.255), (-0.425, yf + 0.230, 0.252), (-0.215, yf + 0.250, 0.248),
        ( 0.215, yf + 0.250, 0.248), ( 0.425, yf + 0.230, 0.252), ( 0.515, yf + 0.145, 0.255),
    ]
    objs.append(make_tube_along_points("Front_AntiRoll_Bar", sway_pts, radius=0.0145, segments=12,
                                       samples=24, mat_name="chassis_black", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_SwayBar_Clamp_{tag}", size=(0.042, 0.052, 0.048),
                             location=(side * 0.425, yf + 0.220, 0.255), bevel=0.006,
                             mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Front_SwayBar_Bracket_{tag}",
            [(side * 0.425, yf + 0.220, 0.272), (side * 0.455, yf + 0.220, 0.415)],
            radius=0.014, segments=8, samples=6, mat_name="chassis_black", col=col, parent=root_parent
        ))

    # 7. Высокая рулевая рейка ГУР в водоотводном коробе PL45
    z_rack = 0.598
    y_rack = S.Y_PLENUM_WALL + 0.030
    objs.append(make_cylinder("Steering_Rack_Housing", radius=0.028, depth=0.66, segments=20,
                              axis="X", location=(0.0, y_rack, z_rack), bevel=0.004,
                              mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_cylinder("Steering_Rack_PinionValve", radius=0.026, depth=0.115, segments=18,
                              axis="Z", location=(-0.29, y_rack - 0.015, z_rack + 0.035),
                              rotation=(0.45, 0.0, 0.0), mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Steering_Intermediate_Shaft",
                                       [(-0.29, y_rack - 0.035, z_rack + 0.075), (-0.35, 0.86, 0.708)],
                                       radius=0.011, segments=10, samples=8,
                                       mat_name="forged_steel", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_cylinder(f"Steering_Rack_Boot_{tag}", radius=0.024, depth=0.125, segments=16,
                                  axis="X", location=(s * 0.38, y_rack, z_rack),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(s * 0.43, y_rack, z_rack), (s * 0.60, yf - 0.065, 0.555)],
            radius=0.009, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))

    return objs


def _build_rear_torsion_beam_suspension(col, root_parent):
    """Задняя полузависимая торсионная балка Audi A4 B5 FWD."""
    objs = []
    yr = S.Y_REAR_AXLE  # -1.3085 м

    objs.append(make_box("Rear_TorsionBeam_CrossMember", size=(1.16, 0.075, 0.072),
                         location=(0.0, yr + 0.145, 0.285), bevel=0.010,
                         mat_name="chassis_black", col=col, parent=root_parent))

    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        arm_pts = [
            (s * 0.575, yr + 0.410, 0.252),
            (s * 0.585, yr + 0.145, 0.285),
            (s * 0.635, yr,         0.316),
        ]
        objs.append(make_tube_along_points(f"Rear_TrailingArm_{tag}", arm_pts, radius=0.032,
                                           segments=10, samples=12, mat_name="chassis_black",
                                           col=col, parent=root_parent))
        objs.append(make_box(f"Rear_Axle_BodyBracket_{tag}", size=(0.092, 0.122, 0.102),
                             location=(s * 0.575, yr + 0.420, 0.272), bevel=0.008,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_StubAxle_{tag}", radius=0.044, depth=0.085, segments=20,
                                  axis="X", location=(s * 0.665, yr, 0.316), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_Spring_Perch_{tag}", radius=0.056, depth=0.014, segments=20,
                                  axis="Z", location=(s * 0.575, yr + 0.035, 0.305),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_coil_spring(f"Rear_CoilSpring_{tag}", radius=0.050, wire_radius=0.0068,
                                     height=0.195, turns=5.5, location=(s * 0.575, yr + 0.035, 0.405),
                                     mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_Shock_Body_{tag}", radius=0.023, depth=0.29, segments=18,
                                  axis="Z", location=(s * 0.605, yr - 0.055, 0.440),
                                  rotation=(0.14, 0.0, 0.0), mat_name="chassis_black",
                                  col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_Shock_Rod_{tag}", radius=0.008, depth=0.135, segments=14,
                                  axis="Z", location=(s * 0.605, yr - 0.032, 0.610),
                                  rotation=(0.14, 0.0, 0.0), mat_name="chrome",
                                  col=col, parent=root_parent))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.064, 0.092, 0.040),
                             location=(s * 0.605, yr - 0.020, 0.674), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=root_parent))

    return objs


def _build_exhaust_and_fuel_system(col, root_parent):
    """
    Полный выхлопной тракт 1.9 TDI Audi A4 B5 Avant (с двумя загнутыми вниз дизельными патрубками слева,
    точно как на фото 09!), топливный бак 62 л, радиатор обратки дизтоплива и магистрали!
    """
    objs = []

    # 1. Даунпайп от турбины справа -> катализатор -> гофра -> центральный тоннель
    yt_out = S.Y_BLOCK_REAR + 0.04
    downpipe_pts = [
        (0.23, yt_out,        0.470),
        (0.25, yt_out - 0.12, 0.355),
        (0.19, yt_out - 0.24, 0.245),
        (0.08, 1.08,          0.220),
        (0.02, 0.72,          0.230),
    ]
    objs.append(make_tube_along_points("Exhaust_Downpipe_TDI", downpipe_pts, radius=0.028,
                                       segments=14, samples=22, mat_name="exhaust_steel",
                                       col=col, parent=root_parent))
    objs.append(make_cylinder("Exhaust_Catalytic_Converter", radius=0.060, depth=0.22, segments=22,
                              axis="Y", location=(0.240, yt_out - 0.12, 0.360), rotation=(-0.65, 0.0, 0.22),
                              bevel=0.015, mat_name="exhaust_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Exhaust_FlexPipe", radius=0.036, depth=0.14, segments=18,
                              axis="Y", location=(0.130, 1.17, 0.228), rotation=(0.12, 0.0, 0.48),
                              mat_name="machined_steel", col=col, parent=root_parent))

    # Центральная труба в тоннеле -> перегиб над балкой -> задний глушитель слева!
    mid_pipe_pts = [
        ( 0.02,  0.72, 0.230),
        ( 0.00,  0.08, 0.230),
        (-0.02, -0.52, 0.230),
        (-0.18, -0.94, 0.242),
        (-0.34, -1.20, 0.370),
        (-0.42, -1.48, 0.272),
        (-0.46, -1.72, 0.258),
    ]
    objs.append(make_tube_along_points("Exhaust_MidPipe", mid_pipe_pts, radius=0.027,
                                       segments=14, samples=28, mat_name="exhaust_steel",
                                       col=col, parent=root_parent))
    objs.append(make_box("Exhaust_Center_Resonator", size=(0.152, 0.46, 0.090),
                         location=(0.0, -0.24, 0.238), bevel=0.030,
                         mat_name="exhaust_steel", col=col, parent=root_parent))

    # Задний глушитель слева + КУЛЬТОВЫЕ ДВА ЗАГНУТЫХ ВНИЗ ДИЗЕЛЬНЫХ ПАТРУБКА TDI (фото 09!)
    muf_o = make_cylinder("Exhaust_Rear_Muffler", radius=0.112, depth=0.42, segments=24,
                          axis="Y", location=(-0.46, -1.87, 0.268), bevel=0.020,
                          mat_name="exhaust_steel", col=col, parent=root_parent)
    muf_o.scale = (1.04, 1.0, 0.66)
    objs.append(muf_o)
    for dx_t, ttag in [(-0.036, "L"), (0.036, "R")]:
        tip_pts = [
            (-0.46 + dx_t, -2.06, 0.252),
            (-0.46 + dx_t, -2.16, 0.246),
            (-0.46 + dx_t, -2.21, 0.204),
        ]
        objs.append(make_tube_along_points(f"Exhaust_TDI_DownturnedTip_{ttag}", tip_pts,
                                           radius=0.023, segments=18, samples=12,
                                           cap_ends=False, mat_name="exhaust_steel",
                                           col=col, parent=root_parent))
        objs.append(make_cylinder(f"Exhaust_TDI_TipBore_{ttag}", radius=0.0225, depth=0.022, segments=16,
                                  axis="Z", location=(-0.46 + dx_t, -2.206, 0.208),
                                  rotation=(0.72, 0.0, 0.0), mat_name="rubber_black",
                                  col=col, parent=root_parent))

    # Теплоэкраны
    objs.append(make_box("Exhaust_Tunnel_HeatShield", size=(0.22, 1.42, 0.012),
                         location=(0.0, -0.08, 0.300), bevel=0.004,
                         mat_name="heat_shield", col=col, parent=root_parent))
    objs.append(make_box("Exhaust_Rear_HeatShield", size=(0.28, 0.50, 0.010),
                         location=(-0.46, -1.88, 0.350), bevel=0.004,
                         mat_name="heat_shield", col=col, parent=root_parent))

    # 2. Топливный бак 62 л + заливная горловина к правому прямоугольному лючку (Y=-1.675, Z=0.768)
    objs.append(make_box("Fuel_Tank_HDPE_62L", size=(0.92, 0.48, 0.158),
                         location=(0.08, -1.00, 0.268), bevel=0.040, bevel_segs=3,
                         mat_name="hdpe_tank", col=col, parent=root_parent))
    for x_str, stag in [(-0.18, "L"), (0.34, "R")]:
        objs.append(make_box(f"Fuel_Tank_Strap_{stag}", size=(0.036, 0.50, 0.008),
                             location=(x_str, -1.00, 0.186), bevel=0.002,
                             mat_name="chassis_black", col=col, parent=root_parent))
    filler_pts = [
        (0.51, -1.06, 0.34),
        (0.65, -1.32, 0.48),
        (0.74, -1.58, 0.72),
        (0.79, -1.675, 0.768),
    ]
    objs.append(make_tube_along_points("Fuel_Filler_Pipe", filler_pts, radius=0.024, segments=12,
                                       samples=16, mat_name="hdpe_tank", col=col, parent=root_parent))

    # 3. Радиатор охлаждения обратки дизтоплива + магистрали
    objs.append(make_box("TDI_Underbody_FuelCooler", size=(0.142, 0.40, 0.022),
                         location=(0.43, -0.14, 0.180), bevel=0.004,
                         mat_name="machined_aluminum", col=col, parent=root_parent))
    for k_f in range(6):
        objs.append(make_box(f"TDI_FuelCooler_Fin_{k_f+1}", size=(0.006, 0.38, 0.012),
                             location=(0.375 + k_f * 0.022, -0.14, 0.167),
                             mat_name="machined_aluminum", col=col, parent=root_parent))

    for dx_l, col_m, lname, mid_rear, end_pt in [
        ( 0.33, "rubber_black", "Fuel_Line_Supply",  ( 0.33, -0.78, 0.196), ( 0.28, -0.98, 0.295)),
        ( 0.35, "rubber_black", "Fuel_Line_Return",  ( 0.35, -0.78, 0.196), ( 0.32, -0.98, 0.295)),
        (-0.35, "copper",       "Brake_Line_RearL",  (-0.37, -1.14, 0.292), (-0.55, -1.20, 0.308)),
        (-0.32, "copper",       "Brake_Line_RearR",  (-0.31, -1.16, 0.295), ( 0.53, -1.18, 0.302)),
    ]:
        pts_l = [(dx_l, 1.06, 0.295), (dx_l, 0.74, 0.194), (dx_l, -0.76, 0.194), mid_rear, end_pt]
        objs.append(make_tube_along_points(lname, pts_l, radius=0.0040, segments=6, samples=22,
                                           mat_name=col_m, col=col, parent=root_parent))

    return objs


def build_chassis_and_suspension(root_parent):
    col_ch = get_or_create_collection("03_Chassis_Underbody")
    col_su = get_or_create_collection("04_Suspension_Steering_Brakes")
    _build_unibody_and_underbody(col_ch, root_parent)
    _build_front_4link_suspension(col_su, root_parent)
    _build_rear_torsion_beam_suspension(col_su, root_parent)
    _build_exhaust_and_fuel_system(col_ch, root_parent)
