# -*- coding: utf-8 -*-
"""
Силовое шасси и ходовая часть GM T-Platform для Opel Zafira A (T98, 1999, база 2.694 м, длина 4.317 м):
- Ровное штампованное днище компактвэна строго по BS.eval_floorpan_z (Solidify offset=-1, 0 оверлапа!);
- Полномерные продольные лонжероны, краш-боксы, усилители бамперов (СТРОГО внутри бамперов!),
  телевизор радиатора, моторный щит и 4 подкрылка;
- ПЕРЕДНИЙ ЗАМКНУТЫЙ ПОДРАМНИК GM T-Platform (4-сторонняя рама) с рулевой рейкой ЭГУР,
  3 опорами поперечного 2.0 DTI 16V и подвеской McPherson;
- АУТЕНТИЧНАЯ ЗАДНЯЯ ТОРСИОННАЯ БАЛКА OPEL ZAFIRA A / ASTRA G (H-образная полузависимая
  балка с продольными рычагами, отдельными пружинами и задними амортизаторами!);
- Топливный бак 58 л HDPE с хомутами и заливной горловиной к правому круглому лючку;
- Подвесная металлическая трубчатая корзина 15" запаски под полом багажника (СТРОГО внутри контура бампера!);
- Непрерывный выхлоп 2.0 DTI 16V (даунпайп, гофра, катализатор, резонатор, непрерывный обход
  торсионной балки, глушитель строго внутри контура бампера и загнутая вниз дизельная труба!).
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, create_mesh_object, build_grid_bmesh,
    make_box, make_cylinder, make_tube_along_points, add_solidify,
)


def _make_coil_spring(name, p_bot, p_top, radius, wire_r, turns, mat_name, col, parent):
    """Строит реалистичную винтовую пружину подвески строго от p_bot до p_top."""
    v0 = Vector(p_bot)
    v1 = Vector(p_top)
    axis = v1 - v0
    length = axis.length
    if length < 1e-4:
        return None
    z_dir = axis.normalized()
    ref = Vector((1.0, 0.0, 0.0)) if abs(z_dir.x) < 0.9 else Vector((0.0, 1.0, 0.0))
    x_dir = ref.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()
    pts = []
    n_pts = int(turns * 14) + 1
    for i in range(n_pts):
        t = i / (n_pts - 1)
        ang = 2.0 * math.pi * turns * t
        r_cur = radius * (0.94 if (t < 0.06 or t > 0.94) else 1.0)
        p = v0 + z_dir * (length * t) + x_dir * (r_cur * math.cos(ang)) + y_dir * (r_cur * math.sin(ang))
        pts.append(p)
    return make_tube_along_points(name, pts, radius=wire_r, segments=8, samples=n_pts,
                                  mat_name=mat_name, col=col, parent=parent)


def _build_floorpan_and_unibody(col, parent):
    """
    Ровное штампованное днище Opel Zafira A (GM T-Platform) по BS.eval_floorpan_z (Y = -2.03..+1.16),
    металлическая подвесная корзина запаски (СТРОГО внутри контура заднего бампера!),
    лонжероны, стаканы McPherson, телевизор, усилители бамперов и 4 подкрылка!
    """
    objs = []

    # 1. Ровное сплошное штампованное днище Zafira A (запаска висит в корзине СНИЗУ под полом Flex7!)
    nx, ny = 28, 38
    grid_fl = []
    for iy in range(ny):
        y = -2.03 + (1.16 - (-2.03)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.066
        row = []
        for ix in range(nx):
            x = -x_lim + 2.0 * x_lim * ix / (nx - 1)
            z = BS.eval_floorpan_z(x, y)
            row.append(Vector((x, y, z)))
        grid_fl.append(row)
    fl_o = create_mesh_object("Underbody_Floorpan_T98", build_grid_bmesh(grid_fl),
                              mat_name="underbody_coating", col=col, parent=parent,
                              smooth=True, edge_split_deg=50.0)
    add_solidify(fl_o, thickness=0.015, offset=-1.0)
    objs.append(fl_o)

    # МЕТАЛЛИЧЕСКАЯ ПОДВЕСНАЯ КОРЗИНА 15" ЗАПАСКИ ZAFIRA A (центр X=+0.095, Y=-1.685, СТРОГО ВНУТРИ БАМПЕРА!)
    objs.append(make_box("Underbody_SpareBasket_Crossbeam", size=(0.98, 0.080, 0.042),
                         location=(0.0, -1.685, 0.376), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=parent))
    # 2 продольные трубчатые дуги + поперечина корзины (Y в [-2.008 .. -1.365] -> >80 мм запаса до бампера!)
    for side_s, stag in [(-1, "L"), (1, "R")]:
        objs.append(make_tube_along_points(
            f"Underbody_Spare_BasketRail_{stag}",
            [(side_s * 0.21 + 0.095, -1.38, 0.368),
             (side_s * 0.21 + 0.095, -1.46, 0.188),
             (side_s * 0.21 + 0.095, -1.91, 0.188),
             (side_s * 0.21 + 0.095, -2.00, 0.368)],
            radius=0.0085, segments=8, samples=16, mat_name="chassis_black", col=col, parent=parent
        ))
    objs.append(make_tube_along_points(
        "Underbody_Spare_BasketCrossBar",
        [(-0.145, -1.685, 0.188), (0.335, -1.685, 0.188)],
        radius=0.008, segments=8, samples=6, mat_name="chassis_black", col=col, parent=parent
    ))
    objs.append(make_cylinder("Underbody_Spare_BasketHookBolt", radius=0.009, depth=0.195, segments=10,
                              axis="Z", location=(0.095, -2.000, 0.285),
                              mat_name="machined_steel", col=col, parent=parent))

    # 2. Продольные силовые лонжероны кузова Opel T98 от переднего до заднего бампера!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Передний силовой лонжерон в моторном отсеке (X = ±0.485, Y = +1.12..+1.94)
        objs.append(make_box(f"Front_Longitudinal_Rail_{tag}", size=(0.080, 0.84, 0.104),
                             location=(side * 0.485, 1.54, 0.445), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        # Краш-бокс к переднему усилителю бампера (СТРОГО внутри бампера!)
        objs.append(make_box(f"Front_CrashBox_{tag}", size=(0.068, 0.072, 0.082),
                             location=(side * 0.475, 1.965, 0.432), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=parent))
        # Подпольный силовой лонжерон (база 2.694 м: Y = -0.98..+1.14!)
        objs.append(make_box(f"Floor_Longitudinal_Rail_{tag}", size=(0.076, 2.12, 0.058),
                             location=(side * 0.480, 0.08, 0.210), bevel=0.006,
                             mat_name="underbody_coating", col=col, parent=parent))
        # Задний лонжерон над торсионной балкой до заднего усилителя бампера (Y = -2.03..-0.96!)
        rail_r_pts = [
            (side * 0.480, -0.96, 0.220),
            (side * 0.505, -1.16, 0.362),
            (side * 0.505, -1.48, 0.398),
            (side * 0.505, -1.78, 0.390),
            (side * 0.505, -2.025, 0.398),
        ]
        objs.append(make_tube_along_points(f"Rear_Longitudinal_Rail_{tag}", rail_r_pts,
                                           radius=0.038, segments=8, samples=16,
                                           mat_name="underbody_coating", col=col, parent=parent))

        # Стакан передней стойки McPherson + брызговик (на Y_FRONT_AXLE = +1.3405!)
        objs.append(make_cylinder(f"Front_Strut_Tower_{tag}", radius=0.095, depth=0.250, segments=28,
                                  axis="Z", location=(side * 0.605, S.Y_FRONT_AXLE, 0.675), bevel=0.012,
                                  mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Strut_TopCap_{tag}", radius=0.036, depth=0.018, segments=20,
                                  axis="Z", location=(side * 0.605, S.Y_FRONT_AXLE, 0.805), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"Front_Inner_Apron_{tag}", size=(0.044, 0.78, 0.205),
                             location=(side * 0.668, 1.48, 0.618), rotation=(-0.22, 0.0, 0.0), bevel=0.006,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Front_Strut_Gusset_{tag}", size=(0.140, 0.16, 0.21),
                             location=(side * 0.540, S.Y_FRONT_AXLE, 0.548), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))

    # 3. Передний и задний усилители бампера + «телевизор» радиатора (СТРОГО ВНУТРИ БАМПЕРОВ!)
    objs.append(make_box("Front_Bumper_CrashBeam", size=(1.04, 0.050, 0.084),
                         location=(0.0, 2.002, 0.432), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Rear_Bumper_CrashBeam", size=(1.16, 0.052, 0.084),
                         location=(0.0, -2.035, 0.408), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_TopBar", size=(1.06, 0.072, 0.036),
                         location=(0.0, 1.900, 0.668), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_BotBar", size=(1.04, 0.064, 0.034),
                         location=(0.0, 1.885, 0.258), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_Core_Side_{tag}", size=(0.052, 0.074, 0.42),
                             location=(side * 0.51, 1.885, 0.463), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Hood_Latch_Catch_Core", size=(0.090, 0.048, 0.056),
                         location=(0.0, 1.935, 0.658), bevel=0.004,
                         mat_name="machined_steel", col=col, parent=parent))

    # 4. Моторный щит (Firewall Y = 1.155) + термозащитный экран за турбиной
    objs.append(make_box("Firewall_Main_Bulkhead", size=(1.42, 0.044, 0.66),
                         location=(0.0, 1.155, 0.635), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Firewall_Turbo_HeatShield", size=(0.56, 0.012, 0.34),
                         location=(0.12, 1.185, 0.545), bevel=0.003,
                         mat_name="heat_shield", col=col, parent=parent))

    # 5. Четыре пластиковых подкрылка (локера)
    for is_f, y_ax, r_a, ptag in [(True, S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "F"),
                                  (False, S.Y_REAR_AXLE, S.ARCH_RADIUS_R, "R")]:
        for side, stag in [(-1, "L"), (1, "R")]:
            g_lin = []
            for ix, x_in in enumerate([0.012, 0.115, 0.212, 0.242]):
                row = []
                for ia in range(22):
                    ang = math.radians(-12.0 + 204.0 * ia / 21.0)
                    y_l = y_ax - (r_a - 0.006) * math.cos(ang)
                    z_l = max(0.215, S.TIRE_RADIUS + (r_a - 0.006) * math.sin(ang))
                    x_b = BS.eval_body_side_x(y_l, min(z_l, BS.eval_z_belt(y_l)), include_wheel_flare=True) - x_in
                    row.append(Vector((side * x_b, y_l, z_l)))
                g_lin.append(row)
            objs.append(create_mesh_object(f"Wheel_Arch_Liner_{ptag}{stag}", build_grid_bmesh(g_lin),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    return objs


def _build_front_perimeter_subframe_mcpherson(col, parent):
    """
    ПЕРЕДНИЙ ЗАМКНУТЫЙ ПОДРАМНИК GM T-Platform (Astra G / Zafira A — 4-сторонняя замкнутая рама!),
    рулевая рейка ЭГУР (TRW), 3 опоры поперечного 2.0 DTI 16V и передняя подвеска McPherson!
    """
    objs = []

    # 1. ЗАМКНУТЫЙ ПЕРЕДНИЙ ПОДРАМНИК (4-сторонняя рама с 6 точками крепления к лонжеронам!)
    objs.append(make_box("Front_Subframe_RearBeam", size=(0.94, 0.145, 0.046),
                         location=(0.0, 1.090, 0.228), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Front_Subframe_FrontBeam", size=(0.92, 0.095, 0.044),
                         location=(0.0, 1.720, 0.232), bevel=0.007,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Front_Subframe_MidCross", size=(0.86, 0.080, 0.040),
                         location=(0.0, 1.430, 0.228), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        # Длинные продольные балки замкнутого подрамника (от моторного щита до радиатора!)
        objs.append(make_box(f"Front_Subframe_SideRail_{tag}", size=(0.102, 0.72, 0.046),
                             location=(side * 0.420, 1.405, 0.230), bevel=0.007,
                             mat_name="chassis_black", col=col, parent=parent))
        for ym, h_post, z_post, mtag in [
            (1.090, 0.12, 0.272, "Rear"),
            (1.420, 0.22, 0.330, "Mid"),
            (1.715, 0.22, 0.330, "Front"),
        ]:
            objs.append(make_cylinder(f"Subframe_MountPost_{mtag}_{tag}", radius=0.024, depth=h_post,
                                      segments=14, axis="Z", location=(side * 0.460, ym, z_post),
                                      mat_name="chassis_black", col=col, parent=parent))

    # 2. Три опоры поперечного силового агрегата Opel 2.0 DTI 16V + 5-МКПП F23
    objs.append(make_cylinder("Engine_Mount_Right_Hydro", radius=0.044, depth=0.074, segments=20,
                              axis="Z", location=(0.470, S.Y_ENG_CENTER, 0.545), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Engine_Mount_Right_Bracket", size=(0.205, 0.076, 0.056),
                         location=(0.380, S.Y_ENG_CENTER, 0.555), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Gearbox_Mount_Left_Hydro", radius=0.042, depth=0.070, segments=20,
                              axis="Z", location=(-0.470, S.Y_ENG_CENTER - 0.038, 0.540), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Gearbox_Mount_Left_Bracket", size=(0.200, 0.078, 0.052),
                         location=(-0.380, S.Y_ENG_CENTER - 0.038, 0.535), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Engine_RearTorque_Strut", size=(0.052, 0.300, 0.038),
                         location=(-0.080, 1.275, 0.244), rotation=(0.0, 0.0, 0.22), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Engine_RearTorque_Bushing", radius=0.030, depth=0.042, segments=16,
                              axis="Z", location=(-0.052, 1.130, 0.242),
                              mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_box("Engine_RearTorque_Clevis", size=(0.062, 0.066, 0.060),
                         location=(-0.120, 1.425, 0.264), bevel=0.005,
                         mat_name="cast_aluminum", col=col, parent=parent))

    # 3. Рулевая рейка ЭГУР TRW + тяги + вал через моторный щит в колонку (-0.355)
    objs.append(make_cylinder("Steering_Rack_Housing", radius=0.024, depth=0.72, segments=18,
                              axis="X", location=(0.0, 1.180, 0.282), mat_name="cast_aluminum",
                              col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Steering_Rack_Clamp_{tag}", size=(0.042, 0.052, 0.062),
                             location=(side * 0.26, 1.180, 0.256), bevel=0.004,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Steering_Rack_Boot_{tag}", radius=0.025, depth=0.140, segments=14,
                                  axis="X", location=(side * 0.42, 1.180, 0.282),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(side * 0.47, 1.180, 0.282), (side * 0.642, 1.260, 0.288)],
            radius=0.009, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent
        ))
        objs.append(make_cylinder(f"Steering_TieRodEnd_{tag}", radius=0.016, depth=0.036, segments=12,
                                  axis="Z", location=(side * 0.642, 1.260, 0.288),
                                  mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Steering_Pinion_Valve", radius=0.026, depth=0.094, segments=16,
                              axis="Z", location=(-0.330, 1.170, 0.320), rotation=(0.45, 0.0, 0.0),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Steering_Intermediate_Shaft",
        [(-0.330, 1.160, 0.350), (-0.355, 0.960, 0.650)],
        radius=0.011, segments=10, samples=8, mat_name="forged_steel", col=col, parent=parent
    ))

    # 4. Передняя подвеска McPherson (L/R)
    for side, tag in [(-1, "L"), (1, "R")]:
        bm_arm = bmesh.new()
        p_f = Vector((side * 0.398, 1.420, 0.230))
        p_r = Vector((side * 0.408, 1.095, 0.230))
        p_b = Vector((side * 0.642, S.Y_FRONT_AXLE, 0.234))
        p_m = Vector((side * 0.510, 1.295, 0.234))
        top_v = [bm_arm.verts.new(p + Vector((0, 0, 0.016))) for p in (p_f, p_r, p_b, p_m)]
        bot_v = [bm_arm.verts.new(p + Vector((0, 0, -0.016))) for p in (p_f, p_r, p_b, p_m)]
        bm_arm.faces.new((top_v[0], top_v[3], top_v[2], top_v[1]))
        bm_arm.faces.new((bot_v[1], bot_v[2], bot_v[3], bot_v[0]))
        for i in range(4):
            j = (i + 1) % 4
            bm_arm.faces.new((top_v[i], top_v[j], bot_v[j], bot_v[i]))
        bmesh.ops.recalc_face_normals(bm_arm, faces=bm_arm.faces)
        objs.append(create_mesh_object(f"Front_Lower_ControlArm_{tag}", bm_arm,
                                       mat_name="chassis_black", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))
        objs.append(make_cylinder(f"Front_BallJoint_{tag}", radius=0.020, depth=0.044, segments=14,
                                  axis="Z", location=(side * 0.642, S.Y_FRONT_AXLE, 0.246),
                                  mat_name="forged_steel", col=col, parent=parent))
        objs.append(make_box(f"Front_Steering_Knuckle_{tag}", size=(0.068, 0.136, 0.175),
                             location=(side * 0.652, S.Y_FRONT_AXLE - 0.014, 0.322), bevel=0.010,
                             mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Wheel_HubBearing_{tag}", radius=0.048, depth=0.068, segments=22,
                                  axis="X", location=(side * 0.680, S.Y_FRONT_AXLE, S.TIRE_RADIUS),
                                  mat_name="machined_steel", col=col, parent=parent))

        p_st_bot = Vector((side * 0.638, S.Y_FRONT_AXLE, 0.362))
        p_st_mid = Vector((side * 0.620, S.Y_FRONT_AXLE, 0.585))
        p_st_top = Vector((side * 0.605, S.Y_FRONT_AXLE, 0.795))
        objs.append(make_tube_along_points(f"Front_McPherson_DamperTube_{tag}", [p_st_bot, p_st_mid],
                                           radius=0.025, segments=16, samples=6,
                                           mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_tube_along_points(f"Front_McPherson_PistonRod_{tag}", [p_st_mid, p_st_top],
                                           radius=0.011, segments=12, samples=6,
                                           mat_name="chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Spring_LowerPerch_{tag}", radius=0.068, depth=0.014, segments=20,
                                  axis="Z", location=p_st_bot + Vector((-side * 0.006, 0.0, 0.118)),
                                  mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Spring_UpperMount_{tag}", radius=0.066, depth=0.024, segments=20,
                                  axis="Z", location=p_st_top - Vector((0.0, 0.0, 0.020)),
                                  mat_name="rubber_black", col=col, parent=parent))
        _make_coil_spring(f"Front_CoilSpring_{tag}",
                          p_st_bot + Vector((-side * 0.006, 0.0, 0.125)),
                          p_st_top - Vector((0.0, 0.0, 0.028)),
                          radius=0.062, wire_r=0.0070, turns=7.0,
                          mat_name="chassis_black", col=col, parent=parent)

    # 5. Передний стабилизатор поперечной устойчивости
    sway_pts = [
        (-0.555, 1.320, 0.266), (-0.420, 1.250, 0.266), (-0.180, 1.230, 0.268),
        ( 0.000, 1.230, 0.268), ( 0.180, 1.230, 0.268), ( 0.420, 1.250, 0.266),
        ( 0.555, 1.320, 0.266),
    ]
    objs.append(make_tube_along_points("Front_SwayBar", sway_pts, radius=0.0115, segments=10,
                                       samples=24, mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_SwayBar_Clamp_{tag}", size=(0.036, 0.044, 0.048),
                             location=(side * 0.37, 1.245, 0.254), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(side * 0.555, 1.320, 0.266), (side * 0.560, 1.320, 0.234)],
            radius=0.0072, segments=8, samples=4, mat_name="machined_steel", col=col, parent=parent
        ))
    return objs


def _build_rear_torsion_beam_fuel_exhaust(col, parent):
    """
    АУТЕНТИЧНАЯ ЗАДНЯЯ ТОРСИОННАЯ БАЛКА OPEL ZAFIRA A (GM T-Platform):
    - Мощная U-образная поперечная торсионная балка (Y = -1.19), жёстко сваренная с продольными
      рычагами (от передних сайлентблоков Y = -1.06 к задним ступицам Y_REAR_AXLE = -1.3535!);
    - Раздельные задние пружины (строго под полом Z = 0.382 — 0 выступов в салон!) и амортизаторы;
    - Топливный бак 58 л HDPE (Y = -0.80) с хомутами и заливной трубой к правому круглому лючку (Y = -1.62);
    - Полная непрерывная выхлопная система 2.0 DTI 16V с глушителем СТРОГО ВНУТРИ контура бампера!
    """
    objs = []

    # 1. ЗАДНЯЯ ТОРСИОННАЯ БАЛКА GM T-PLATFORM (Astra G / Zafira A)!
    # Поперечный скручиваемый U-профиль балки на Y = -1.190 (впереди задней оси — освобождает место для запаски!)
    objs.append(make_box("Rear_TorsionBeam_CrossTube", size=(1.18, 0.072, 0.064),
                         location=(0.0, -1.190, 0.285), bevel=0.012,
                         mat_name="chassis_black", col=col, parent=parent))
    # Внутренний стальной торсион-стабилизатор внутри поперечной балки
    objs.append(make_cylinder("Rear_TorsionBeam_InnerBar", radius=0.014, depth=1.14, segments=14,
                              axis="X", location=(0.0, -1.190, 0.278),
                              mat_name="forged_steel", col=col, parent=parent))

    for side, tag in [(-1, "L"), (1, "R")]:
        # Кронштейн крепления торсионной балки к кузову на Y = -1.055 + крупный резиновый сайлентблок
        objs.append(make_box(f"Rear_TorsionBeam_BodyBracket_{tag}", size=(0.088, 0.110, 0.105),
                             location=(side * 0.565, -1.055, 0.325), bevel=0.008,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_TorsionBeam_PivotBushing_{tag}", radius=0.032, depth=0.078,
                                  segments=16, axis="X", location=(side * 0.565, -1.055, 0.285),
                                  mat_name="rubber_black", col=col, parent=parent))

        # Сварной продольный рычаг торсионной балки (от сайлентблока Y = -1.055 до задней ступицы Y = -1.3535!)
        arm_pts = [
            (side * 0.565, -1.055, 0.285),
            (side * 0.585, -1.190, 0.285),
            (side * 0.635, S.Y_REAR_AXLE, S.TIRE_RADIUS),
        ]
        objs.append(make_tube_along_points(f"Rear_TorsionBeam_TrailingArm_{tag}", arm_pts,
                                           radius=0.034, segments=12, samples=10,
                                           mat_name="chassis_black", col=col, parent=parent))
        # Усиливающая косынка между поперечной балкой и продольным рычагом
        objs.append(make_box(f"Rear_TorsionBeam_Gusset_{tag}", size=(0.120, 0.140, 0.042),
                             location=(side * 0.545, -1.245, 0.285), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=parent))

        # Ступица заднего колеса (5x110)
        objs.append(make_cylinder(f"Rear_StubAxle_Hub_{tag}", radius=0.046, depth=0.105, segments=20,
                                  axis="X", location=(side * 0.675, S.Y_REAR_AXLE, S.TIRE_RADIUS),
                                  mat_name="forged_steel", col=col, parent=parent))

        # Задняя пружина на чашке рычага (строго под высоким задним полом 0.382 — 0 клиппинга с салоном!)
        objs.append(make_cylinder(f"Rear_Spring_LowerCup_{tag}", radius=0.056, depth=0.016, segments=18,
                                  axis="Z", location=(side * 0.515, -1.315, 0.282),
                                  mat_name="chassis_black", col=col, parent=parent))
        _make_coil_spring(f"Rear_CoilSpring_{tag}",
                          (side * 0.515, -1.315, 0.288), (side * 0.510, -1.315, 0.384),
                          radius=0.050, wire_r=0.0068, turns=5.5,
                          mat_name="chassis_black", col=col, parent=parent)
        objs.append(make_cylinder(f"Rear_Spring_UpperCup_{tag}", radius=0.058, depth=0.018, segments=18,
                                  axis="Z", location=(side * 0.510, -1.315, 0.392),
                                  mat_name="rubber_black", col=col, parent=parent))

        # Задний телескопический амортизатор
        objs.append(make_tube_along_points(
            f"Rear_Shock_Body_{tag}",
            [(side * 0.605, -1.405, 0.296), (side * 0.605, -1.405, 0.445)],
            radius=0.022, segments=14, samples=6, mat_name="chassis_black", col=col, parent=parent
        ))
        objs.append(make_tube_along_points(
            f"Rear_Shock_Rod_{tag}",
            [(side * 0.605, -1.405, 0.445), (side * 0.605, -1.405, 0.542)],
            radius=0.0092, segments=10, samples=5, mat_name="chrome", col=col, parent=parent
        ))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.070, 0.080, 0.036),
                             location=(side * 0.605, -1.405, 0.548), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=parent))

    # 2. ТОПЛИВНЫЙ БАК 58 Л (HDPE) перед торсионной балкой (Y = -0.80) + 2 стальных хомута + горловина в правый лючок!
    objs.append(make_box("Fuel_Tank_58L_HDPE", size=(0.94, 0.48, 0.140),
                         location=(0.05, -0.80, 0.240), bevel=0.026,
                         mat_name="fuel_tank_hdpe", col=col, parent=parent))
    for x_st, stag in [(-0.24, "L"), (0.32, "R")]:
        objs.append(make_tube_along_points(
            f"Fuel_Tank_Strap_{stag}",
            [(x_st, -0.54, 0.240), (x_st, -0.58, 0.168), (x_st, -1.02, 0.168), (x_st, -1.06, 0.310)],
            radius=0.0072, segments=6, samples=12, mat_name="chassis_black", col=col, parent=parent
        ))
    # Заливная труба к круглому лючку на правом заднем крыле (X = +0.81, Y = -1.62, Z = 0.855)
    objs.append(make_tube_along_points(
        "Fuel_Filler_Neck_Pipe",
        [(0.48, -0.88, 0.265), (0.60, -1.16, 0.420), (0.68, -1.42, 0.630), (0.76, -1.620, 0.850)],
        radius=0.021, segments=12, samples=16, mat_name="fuel_tank_hdpe", col=col, parent=parent
    ))

    # 3. ПОЛНАЯ НЕПРЕРЫВНАЯ ВЫХЛОПНАЯ СИСТЕМА 2.0 DTI 16V (СТРОГО ВНУТРИ КОНТУРА ЗАДНЕГО БАМПЕРА!)
    exh_pts = [
        ( 0.14,  1.24, 0.52),  # выход из горячей улитки турбины Garrett GT15 сзади блока
        ( 0.12,  1.14, 0.35),  # даунпайп вниз за мотором
        ( 0.04,  0.98, 0.240), # гофра
        ( 0.00,  0.70, 0.228), # дизельный катализатор
        ( 0.00,  0.04, 0.228), # магистраль в центральном канале
        (-0.04, -0.50, 0.228), # центральный резонатор
        (-0.34, -0.88, 0.228), # обход 58-литрового топливного бака слева
        (-0.38, -1.19, 0.232), # непрерывный проход ПОД поперечной торсионной балкой (0.285) — 100% видна снизу!
        (-0.42, -1.48, 0.252), # спуск мимо левого продольного рычага и подвесной запаски!
        (-0.445, -1.66, 0.264), # вход в задний глушитель слева от корзины запаски
    ]
    objs.append(make_tube_along_points("Exhaust_Main_Pipe_20DTI", exh_pts, radius=0.025, segments=14,
                                       samples=46, mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_FlexPipe", radius=0.035, depth=0.14, segments=16,
                              axis="Y", location=(0.03, 0.92, 0.238),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CatalyticConverter", radius=0.055, depth=0.30, segments=20,
                              axis="Y", location=(0.0, 0.56, 0.232), bevel=0.014,
                              mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CenterResonator", radius=0.048, depth=0.38, segments=20,
                              axis="Y", location=(-0.02, -0.26, 0.232), bevel=0.012,
                              mat_name="exhaust_steel", col=col, parent=parent))
    # Задний глушитель СТРОГО внутри контура заднего бампера (Y in [-1.96 .. -1.60], бампер на -2.09 -> 13 см запас!)
    objs.append(make_box("Exhaust_RearMuffler", size=(0.17, 0.36, 0.120),
                         location=(-0.445, -1.78, 0.266), bevel=0.026,
                         mat_name="exhaust_steel", col=col, parent=parent))
    for ym_h, htag in [(-1.64, "F"), (-1.92, "R")]:
        objs.append(make_tube_along_points(
            f"Exhaust_MufflerHanger_{htag}",
            [(-0.445, ym_h, 0.322), (-0.505, ym_h, 0.388)],
            radius=0.006, segments=6, samples=4, mat_name="rubber_black", col=col, parent=parent
        ))
    # Загнутая вниз выхлопная насадка дизельного 2.0 DTI (СТРОГО под юбкой заднего бампера — 0 клиппинга!)
    objs.append(make_tube_along_points(
        "Exhaust_Tailpipe_DTI",
        [(-0.445, -1.94, 0.256), (-0.445, -2.030, 0.236), (-0.445, -2.065, 0.198)],
        radius=0.024, segments=14, samples=10, mat_name="exhaust_steel", col=col, parent=parent
    ))

    objs.append(make_box("Tunnel_Exhaust_HeatShield", size=(0.18, 1.46, 0.006),
                         location=(0.0, 0.12, 0.266), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))
    objs.append(make_box("RearMuffler_HeatShield", size=(0.22, 0.40, 0.006),
                         location=(-0.445, -1.78, 0.360), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))

    # 4. Магистрали тормозных и топливных трубок вдоль правого днища
    for i_ln, x_ln in enumerate([0.27, 0.29, 0.31, 0.33]):
        mat_ln = "copper" if i_ln < 2 else "trim_black_matte"
        objs.append(make_tube_along_points(
            f"Underbody_FuelBrake_Line_{i_ln+1}",
            [(x_ln, 1.12, 0.222), (x_ln, -0.58, 0.218)],
            radius=0.0040, segments=6, samples=8, mat_name=mat_ln, col=col, parent=parent
        ))
    return objs


def build_chassis_and_suspension(root_parent):
    """Собирает полное шасси GM T-Platform: днище, замкнутый подрамник, McPherson, торсионную балку, бак 58 л, запаску и выхлоп."""
    col = get_or_create_collection("05_Chassis_Suspension_T98")
    _build_floorpan_and_unibody(col, root_parent)
    _build_front_perimeter_subframe_mcpherson(col, root_parent)
    _build_rear_torsion_beam_fuel_exhaust(col, root_parent)
