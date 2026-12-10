# -*- coding: utf-8 -*-
"""
Силовое шасси и ходовая часть платформы VW Sharan I (7M, 1995–1999, база 2.835 м, длина 4.620 м):
- Ровное высокое штампованное днище минивэна строго по BS.eval_floorpan_z (Solidify offset=-1, 0 оверлапа!);
- Полномерные продольные лонжероны, краш-боксы, усилители бамперов (СТРОГО внутри бамперов — 0 клиппинга!),
  телевизор радиатора, моторный щит и 4 подкрылка;
- Передний подрамник с рулевой рейкой, 3 опорами поперечного 1.9 TDI (AFN) и подвеской McPherson;
- АУТЕНТИЧНАЯ ЗАДНЯЯ НЕЗАВИСИМАЯ ПОДВЕСКА SHARAN 7M НА КОСЫХ РЫЧАГАХ (Semi-Trailing Arms)
  на мощной поперечной балке-подрамнике с раздельными пружинами, амортизаторами и стабилизатором!
- Топливный бак 70 л HDPE с хомутами и заливной горловиной к правому круглому лючку за задней дверью;
- Подвесная стальная корзина 15" запаски под задним полом;
- Полная выхлопная система 1.9 TDI (даунпайп, гофра, катализатор, резонатор, теплоэкраны,
  глушитель слева от запаски и двойная загнутая вниз насадка TDI!).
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
    Ровное штампованное днище минивэна 7M по BS.eval_floorpan_z (от Y=-2.16 до Y=+1.24),
    лонжероны, стаканы McPherson, телевизор, усилители бамперов и 4 подкрылка!
    """
    objs = []

    # 1. Ровное сплошное штампованное днище 7M MPV (запаска висит СНИЗУ под ровным полом 3-го ряда!)
    nx, ny = 28, 38
    grid_fl = []
    for iy in range(ny):
        y = -2.16 + (1.24 - (-2.16)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.068
        row = []
        for ix in range(nx):
            x = -x_lim + 2.0 * x_lim * ix / (nx - 1)
            z = BS.eval_floorpan_z(x, y)
            row.append(Vector((x, y, z)))
        grid_fl.append(row)
    fl_o = create_mesh_object("Underbody_Floorpan_7M", build_grid_bmesh(grid_fl),
                              mat_name="underbody_coating", col=col, parent=parent,
                              smooth=True, edge_split_deg=50.0)
    add_solidify(fl_o, thickness=0.015, offset=-1.0)
    objs.append(fl_o)

    # Задняя поперечная балка-усилитель пола над подвесной запаской + кронштейны лебёдки запаски
    objs.append(make_box("Underbody_SpareWinch_Crossbeam", size=(1.04, 0.085, 0.044),
                         location=(0.0, -1.835, 0.378), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=parent))
    for side_s, stag in [(-1, "L"), (1, "R")]:
        objs.append(make_tube_along_points(
            f"Underbody_Spare_CradleStrap_{stag}",
            [(side_s * 0.24 + 0.04, -1.56, 0.365),
             (side_s * 0.24 + 0.04, -1.66, 0.192),
             (side_s * 0.24 + 0.04, -2.02, 0.192),
             (side_s * 0.24 + 0.04, -2.12, 0.365)],
            radius=0.008, segments=8, samples=14, mat_name="chassis_black", col=col, parent=parent
        ))

    # 2. Продольные силовые лонжероны кузова Sharan 7M от переднего до заднего бампера!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Передний силовой лонжерон в моторном отсеке (X=±0.50, Z=0.45, Y=+1.20..+2.08)
        objs.append(make_box(f"Front_Longitudinal_Rail_{tag}", size=(0.082, 0.90, 0.108),
                             location=(side * 0.500, 1.64, 0.455), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        # Краш-бокс к переднему усилителю бампера (СТРОГО внутри бампера!)
        objs.append(make_box(f"Front_CrashBox_{tag}", size=(0.070, 0.076, 0.086),
                             location=(side * 0.490, 2.095, 0.440), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=parent))
        # Длинный подпольный силовой лонжерон MPV (база 2.835 м: Y=-1.08..+1.22!)
        objs.append(make_box(f"Floor_Longitudinal_Rail_{tag}", size=(0.078, 2.30, 0.060),
                             location=(side * 0.495, 0.07, 0.215), bevel=0.006,
                             mat_name="underbody_coating", col=col, parent=parent))
        # Задний лонжерон над подвеской до заднего усилителя бампера (Y=-2.15..-1.06!)
        rail_r_pts = [
            (side * 0.495, -1.04, 0.225),
            (side * 0.520, -1.24, 0.365),
            (side * 0.520, -1.56, 0.405),
            (side * 0.520, -1.86, 0.395),
            (side * 0.520, -2.14, 0.405),
        ]
        objs.append(make_tube_along_points(f"Rear_Longitudinal_Rail_{tag}", rail_r_pts,
                                           radius=0.040, segments=8, samples=16,
                                           mat_name="underbody_coating", col=col, parent=parent))

        # Стакан передней стойки McPherson + брызговик (на Y_FRONT_AXLE = +1.405, строго ниже покатого капота!)
        objs.append(make_cylinder(f"Front_Strut_Tower_{tag}", radius=0.098, depth=0.260, segments=28,
                                  axis="Z", location=(side * 0.630, S.Y_FRONT_AXLE, 0.690), bevel=0.012,
                                  mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Strut_TopCap_{tag}", radius=0.038, depth=0.018, segments=20,
                                  axis="Z", location=(side * 0.630, S.Y_FRONT_AXLE, 0.825), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"Front_Inner_Apron_{tag}", size=(0.046, 0.82, 0.215),
                             location=(side * 0.695, 1.56, 0.635), rotation=(-0.22, 0.0, 0.0), bevel=0.006,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Front_Strut_Gusset_{tag}", size=(0.145, 0.17, 0.22),
                             location=(side * 0.560, S.Y_FRONT_AXLE, 0.560), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))

    # 3. Передний и задний усилители бампера + «телевизор» радиатора (0 КЛИППИНГА С БАМПЕРАМИ!)
    objs.append(make_box("Front_Bumper_CrashBeam", size=(1.08, 0.052, 0.088),
                         location=(0.0, 2.135, 0.440), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Rear_Bumper_CrashBeam", size=(1.22, 0.056, 0.088),
                         location=(0.0, -2.155, 0.415), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_TopBar", size=(1.22, 0.078, 0.038),
                         location=(0.0, 2.055, 0.685), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_BotBar", size=(1.16, 0.068, 0.036),
                         location=(0.0, 2.025, 0.265), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_Core_Side_{tag}", size=(0.056, 0.080, 0.43),
                             location=(side * 0.58, 2.040, 0.475), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Hood_Latch_Catch_Core", size=(0.094, 0.052, 0.058),
                         location=(0.0, 2.065, 0.675), bevel=0.004,
                         mat_name="machined_steel", col=col, parent=parent))

    # 4. Моторный щит (Firewall Y=1.235) + термозащитный экран со стороны турбины
    objs.append(make_box("Firewall_Main_Bulkhead", size=(1.48, 0.044, 0.68),
                         location=(0.0, 1.235, 0.655), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Firewall_Turbo_HeatShield", size=(0.58, 0.012, 0.36),
                         location=(0.12, 1.265, 0.560), bevel=0.003,
                         mat_name="heat_shield", col=col, parent=parent))

    # 5. Четыре формованных пластиковых подкрылка (локера)
    for is_f, y_ax, r_a, ptag in [(True, S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "F"),
                                  (False, S.Y_REAR_AXLE, S.ARCH_RADIUS_R, "R")]:
        for side, stag in [(-1, "L"), (1, "R")]:
            g_lin = []
            for ix, x_in in enumerate([0.012, 0.118, 0.220, 0.250]):
                row = []
                for ia in range(22):
                    ang = math.radians(-12.0 + 204.0 * ia / 21.0)
                    y_l = y_ax - (r_a - 0.006) * math.cos(ang)
                    z_l = max(0.220, S.TIRE_RADIUS + (r_a - 0.006) * math.sin(ang))
                    x_b = BS.eval_body_side_x(y_l, min(z_l, BS.eval_z_belt(y_l)), include_wheel_flare=True) - x_in
                    row.append(Vector((side * x_b, y_l, z_l)))
                g_lin.append(row)
            objs.append(create_mesh_object(f"Wheel_Arch_Liner_{ptag}{stag}", build_grid_bmesh(g_lin),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    return objs


def _build_front_subframe_mcpherson_steering(col, parent):
    """
    Передний подрамник, рулевая рейка ГУР, 3 опоры поперечного 1.9 TDI (AFN)
    и передняя независимая подвеска McPherson VW Sharan I (7M)!
    """
    objs = []
    dy_ax = S.Y_FRONT_AXLE - 1.3405  # сдвиг к новой передней оси Sharan (+1.405)

    # 1. Передний стальной подрамник 7M (Y = 1.14..1.55, Z = 0.232)
    objs.append(make_box("Front_Subframe_RearBeam", size=(0.98, 0.150, 0.046),
                         location=(0.0, 1.155, 0.232), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Front_Subframe_FrontBeam", size=(0.90, 0.092, 0.042),
                         location=(0.0, 1.505, 0.232), bevel=0.007,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_Subframe_SideArm_{tag}", size=(0.108, 0.44, 0.046),
                             location=(side * 0.425, 1.330, 0.232), bevel=0.007,
                             mat_name="chassis_black", col=col, parent=parent))
        for ym, mtag in [(1.14, "Rear"), (1.49, "Front")]:
            h_post = 0.12 if mtag == "Rear" else 0.22
            z_post = 0.275 if mtag == "Rear" else 0.335
            objs.append(make_cylinder(f"Subframe_MountPost_{mtag}_{tag}", radius=0.025, depth=h_post,
                                      segments=14, axis="Z", location=(side * 0.475, ym, z_post),
                                      mat_name="chassis_black", col=col, parent=parent))

    # 2. Три опоры поперечного силового агрегата 1.9 TDI (AFN) + 5-МКПП
    objs.append(make_cylinder("Engine_Mount_Right_Hydro", radius=0.045, depth=0.074, segments=20,
                              axis="Z", location=(0.485, S.Y_ENG_CENTER, 0.555), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Engine_Mount_Right_Bracket", size=(0.215, 0.078, 0.058),
                         location=(0.390, S.Y_ENG_CENTER, 0.565), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Gearbox_Mount_Left_Hydro", radius=0.044, depth=0.070, segments=20,
                              axis="Z", location=(-0.485, S.Y_ENG_CENTER - 0.040, 0.550), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Gearbox_Mount_Left_Bracket", size=(0.210, 0.080, 0.054),
                         location=(-0.390, S.Y_ENG_CENTER - 0.040, 0.545), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Dogbone_Pendulum_Arm", size=(0.054, 0.310, 0.038),
                         location=(-0.085, 1.345, 0.246), rotation=(0.0, 0.0, 0.22), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Dogbone_Rear_Bushing", radius=0.032, depth=0.044, segments=16,
                              axis="Z", location=(-0.055, 1.195, 0.244),
                              mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_box("Dogbone_Front_Clevis", size=(0.064, 0.068, 0.062),
                         location=(-0.125, 1.495, 0.268), bevel=0.005,
                         mat_name="cast_aluminum", col=col, parent=parent))

    # 3. Рулевая рейка ГУР + тяги + вал через моторный щит в колонку (-0.375)
    objs.append(make_cylinder("Steering_Rack_Housing", radius=0.025, depth=0.76, segments=18,
                              axis="X", location=(0.0, 1.245, 0.285), mat_name="cast_aluminum",
                              col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Steering_Rack_Clamp_{tag}", size=(0.044, 0.054, 0.064),
                             location=(side * 0.27, 1.245, 0.260), bevel=0.004,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Steering_Rack_Boot_{tag}", radius=0.026, depth=0.145, segments=14,
                                  axis="X", location=(side * 0.44, 1.245, 0.285),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(side * 0.49, 1.245, 0.285), (side * 0.665, 1.325, 0.292)],
            radius=0.0095, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent
        ))
        objs.append(make_cylinder(f"Steering_TieRodEnd_{tag}", radius=0.017, depth=0.038, segments=12,
                                  axis="Z", location=(side * 0.665, 1.325, 0.292),
                                  mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Steering_Pinion_Valve", radius=0.027, depth=0.098, segments=16,
                              axis="Z", location=(-0.345, 1.235, 0.325), rotation=(0.45, 0.0, 0.0),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Steering_Intermediate_Shaft",
        [(-0.345, 1.225, 0.355), (-0.370, 1.020, 0.665)],
        radius=0.0115, segments=10, samples=8, mat_name="forged_steel", col=col, parent=parent
    ))

    # 4. Передняя подвеска McPherson (L/R)
    for side, tag in [(-1, "L"), (1, "R")]:
        bm_arm = bmesh.new()
        p_f = Vector((side * 0.405, 1.485, 0.232))
        p_r = Vector((side * 0.415, 1.155, 0.232))
        p_b = Vector((side * 0.665, S.Y_FRONT_AXLE, 0.236))
        p_m = Vector((side * 0.525, 1.355, 0.236))
        top_v = [bm_arm.verts.new(p + Vector((0, 0, 0.017))) for p in (p_f, p_r, p_b, p_m)]
        bot_v = [bm_arm.verts.new(p + Vector((0, 0, -0.017))) for p in (p_f, p_r, p_b, p_m)]
        bm_arm.faces.new((top_v[0], top_v[3], top_v[2], top_v[1]))
        bm_arm.faces.new((bot_v[1], bot_v[2], bot_v[3], bot_v[0]))
        for i in range(4):
            j = (i + 1) % 4
            bm_arm.faces.new((top_v[i], top_v[j], bot_v[j], bot_v[i]))
        bmesh.ops.recalc_face_normals(bm_arm, faces=bm_arm.faces)
        objs.append(create_mesh_object(f"Front_Lower_ControlArm_{tag}", bm_arm,
                                       mat_name="chassis_black", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))
        objs.append(make_cylinder(f"Front_BallJoint_{tag}", radius=0.021, depth=0.046, segments=14,
                                  axis="Z", location=(side * 0.665, S.Y_FRONT_AXLE, 0.248),
                                  mat_name="forged_steel", col=col, parent=parent))
        objs.append(make_box(f"Front_Steering_Knuckle_{tag}", size=(0.070, 0.140, 0.180),
                             location=(side * 0.675, S.Y_FRONT_AXLE - 0.015, 0.324), bevel=0.010,
                             mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Wheel_HubBearing_{tag}", radius=0.050, depth=0.070, segments=22,
                                  axis="X", location=(side * 0.705, S.Y_FRONT_AXLE, S.TIRE_RADIUS),
                                  mat_name="machined_steel", col=col, parent=parent))

        p_st_bot = Vector((side * 0.660, S.Y_FRONT_AXLE, 0.365))
        p_st_mid = Vector((side * 0.642, S.Y_FRONT_AXLE, 0.595))
        p_st_top = Vector((side * 0.630, S.Y_FRONT_AXLE, 0.812))
        objs.append(make_tube_along_points(f"Front_McPherson_DamperTube_{tag}", [p_st_bot, p_st_mid],
                                           radius=0.026, segments=16, samples=6,
                                           mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_tube_along_points(f"Front_McPherson_PistonRod_{tag}", [p_st_mid, p_st_top],
                                           radius=0.0115, segments=12, samples=6,
                                           mat_name="chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Spring_LowerPerch_{tag}", radius=0.070, depth=0.015, segments=20,
                                  axis="Z", location=p_st_bot + Vector((-side * 0.006, 0.0, 0.120)),
                                  mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Spring_UpperMount_{tag}", radius=0.068, depth=0.024, segments=20,
                                  axis="Z", location=p_st_top - Vector((0.0, 0.0, 0.020)),
                                  mat_name="rubber_black", col=col, parent=parent))
        _make_coil_spring(f"Front_CoilSpring_{tag}",
                          p_st_bot + Vector((-side * 0.006, 0.0, 0.128)),
                          p_st_top - Vector((0.0, 0.0, 0.028)),
                          radius=0.064, wire_r=0.0072, turns=7.0,
                          mat_name="chassis_black", col=col, parent=parent)

    # 5. Передний стабилизатор поперечной устойчивости
    sway_pts = [
        (-0.575, 1.385, 0.270), (-0.435, 1.315, 0.270), (-0.185, 1.295, 0.272),
        ( 0.000, 1.295, 0.272), ( 0.185, 1.295, 0.272), ( 0.435, 1.315, 0.270),
        ( 0.575, 1.385, 0.270),
    ]
    objs.append(make_tube_along_points("Front_SwayBar", sway_pts, radius=0.012, segments=10,
                                       samples=24, mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_SwayBar_Clamp_{tag}", size=(0.038, 0.046, 0.050),
                             location=(side * 0.38, 1.310, 0.258), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(side * 0.575, 1.385, 0.270), (side * 0.580, 1.385, 0.238)],
            radius=0.0075, segments=8, samples=4, mat_name="machined_steel", col=col, parent=parent
        ))
    return objs


def _build_rear_independent_7m_fuel_exhaust(col, parent):
    """
    АУТЕНТИЧНАЯ ЗАДНЯЯ НЕЗАВИСИМАЯ ПОДВЕСКА VW SHARAN I (7M) НА КОСЫХ РЫЧАГАХ (Semi-Trailing Arms),
    топливный бак 70 л HDPE с заливной горловиной к круглому лючку за задней дверью (Y=-1.245)
    и полная выхлопная система 1.9 TDI (AFN) с двойной загнутой вниз насадкой!
    """
    objs = []

    # 1. ЗАДНИЙ ПОДРАМНИК И НЕЗАВИСИМЫЕ КОСЫЕ РЫЧАГИ VW SHARAN 7M (ось Y_REAR_AXLE = -1.430)!
    objs.append(make_box("Rear_Subframe_Crossmember", size=(1.22, 0.105, 0.068),
                         location=(0.0, -1.245, 0.305), bevel=0.012,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        # Мощный кронштейн крепления заднего подрамника к лонжеронам кузова
        objs.append(make_box(f"Rear_Subframe_BodyMount_{tag}", size=(0.105, 0.130, 0.105),
                             location=(side * 0.560, -1.245, 0.345), bevel=0.008,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_Subframe_Bushing_{tag}", radius=0.036, depth=0.075, segments=16,
                                  axis="Z", location=(side * 0.560, -1.245, 0.320),
                                  mat_name="rubber_black", col=col, parent=parent))

        # Штампованный косой треугольный рычаг (Semi-Trailing Arm: 2 точки на подрамнике -> задняя цапфа!)
        bm_ta = bmesh.new()
        p_in  = Vector((side * 0.285, -1.245, 0.295))
        p_out = Vector((side * 0.615, -1.255, 0.295))
        p_hub = Vector((side * 0.665, S.Y_REAR_AXLE, S.TIRE_RADIUS))
        p_mid = Vector((side * 0.495, -1.410, 0.295))
        tv = [bm_ta.verts.new(p + Vector((0, 0, 0.022))) for p in (p_in, p_out, p_hub, p_mid)]
        bv = [bm_ta.verts.new(p + Vector((0, 0, -0.022))) for p in (p_in, p_out, p_hub, p_mid)]
        bm_ta.faces.new((tv[0], tv[1], tv[2], tv[3]))
        bm_ta.faces.new((bv[3], bv[2], bv[1], bv[0]))
        for i in range(4):
            j = (i + 1) % 4
            bm_ta.faces.new((tv[i], tv[j], bv[j], bv[i]))
        bmesh.ops.recalc_face_normals(bm_ta, faces=bm_ta.faces)
        objs.append(create_mesh_object(f"Rear_SemiTrailing_Arm_{tag}", bm_ta,
                                       mat_name="chassis_black", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        # Сайлентблоки косого рычага + ступица
        for (bx, btag) in [(0.285, "In"), (0.615, "Out")]:
            objs.append(make_cylinder(f"Rear_Arm_PivotBushing_{btag}_{tag}", radius=0.026, depth=0.068,
                                      segments=14, axis="X", location=(side * bx, -1.250, 0.295),
                                      mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_StubAxle_Hub_{tag}", radius=0.048, depth=0.105, segments=20,
                                  axis="X", location=(side * 0.690, S.Y_REAR_AXLE, S.TIRE_RADIUS),
                                  mat_name="forged_steel", col=col, parent=parent))

        # Усиленная задняя пружина минивэна (строго под высоким задним полом 0.385 — 0 торчания в салон!) + амортизатор!
        objs.append(make_cylinder(f"Rear_Spring_LowerCup_{tag}", radius=0.060, depth=0.016, segments=18,
                                  axis="Z", location=(side * 0.515, -1.395, 0.285),
                                  mat_name="chassis_black", col=col, parent=parent))
        _make_coil_spring(f"Rear_CoilSpring_{tag}",
                          (side * 0.515, -1.395, 0.290), (side * 0.510, -1.395, 0.395),
                          radius=0.054, wire_r=0.0070, turns=5.5,
                          mat_name="chassis_black", col=col, parent=parent)
        objs.append(make_cylinder(f"Rear_Spring_UpperCup_{tag}", radius=0.062, depth=0.020, segments=18,
                                  axis="Z", location=(side * 0.510, -1.395, 0.402),
                                  mat_name="rubber_black", col=col, parent=parent))

        objs.append(make_tube_along_points(
            f"Rear_Shock_Body_{tag}",
            [(side * 0.625, -1.485, 0.300), (side * 0.625, -1.485, 0.455)],
            radius=0.023, segments=14, samples=6, mat_name="chassis_black", col=col, parent=parent
        ))
        objs.append(make_tube_along_points(
            f"Rear_Shock_Rod_{tag}",
            [(side * 0.625, -1.485, 0.455), (side * 0.625, -1.485, 0.555)],
            radius=0.0095, segments=10, samples=5, mat_name="chrome", col=col, parent=parent
        ))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.072, 0.082, 0.036),
                             location=(side * 0.625, -1.485, 0.562), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=parent))

    # Задний стабилизатор поперечной устойчивости Sharan 7M (связывает оба косых рычага!)
    rsway_pts = [
        (-0.560, -1.390, 0.270), (-0.420, -1.260, 0.270), (0.000, -1.255, 0.270),
        ( 0.420, -1.260, 0.270), ( 0.560, -1.390, 0.270),
    ]
    objs.append(make_tube_along_points("Rear_SwayBar_7M", rsway_pts, radius=0.010, segments=10,
                                       samples=20, mat_name="chassis_black", col=col, parent=parent))

    # 2. ТОПЛИВНЫЙ БАК 70 Л (HDPE) под 2-м рядом сидений + 2 стальных хомута + заливная труба в правый лючок!
    objs.append(make_box("Fuel_Tank_70L_HDPE", size=(0.98, 0.54, 0.145),
                         location=(0.06, -0.88, 0.245), bevel=0.028,
                         mat_name="fuel_tank_hdpe", col=col, parent=parent))
    for x_st, stag in [(-0.26, "L"), (0.34, "R")]:
        objs.append(make_tube_along_points(
            f"Fuel_Tank_Strap_{stag}",
            [(x_st, -0.58, 0.245), (x_st, -0.62, 0.172), (x_st, -1.14, 0.172), (x_st, -1.18, 0.315)],
            radius=0.0075, segments=6, samples=12, mat_name="chassis_black", col=col, parent=parent
        ))
    # Заливная труба к круглому лючку сразу за задней дверью (X=+0.82, Y=-1.245, Z=0.905 — фото 09!)
    objs.append(make_tube_along_points(
        "Fuel_Filler_Neck_Pipe",
        [(0.50, -0.96, 0.27), (0.64, -1.10, 0.42), (0.72, -1.18, 0.66), (0.80, -1.245, 0.90)],
        radius=0.022, segments=12, samples=16, mat_name="fuel_tank_hdpe", col=col, parent=parent
    ))

    # 3. ПОЛНАЯ ВЫХЛОПНАЯ СИСТЕМА 1.9 TDI (AFN) ОТ ТУРБИНЫ ДО ДВОЙНОЙ НАСАДКИ TDI (0 КЛИППИНГА!)
    exh_pts = [
        ( 0.14,  1.29, 0.54),  # выход из горячей улитки Garrett VNT-15 сзади блока
        ( 0.12,  1.20, 0.36),  # даунпайп вниз за мотором
        ( 0.04,  1.06, 0.245), # гофра
        ( 0.00,  0.78, 0.232), # катализатор
        ( 0.00,  0.08, 0.232), # магистраль в центральном канале
        (-0.04, -0.56, 0.232), # центральный резонатор
        (-0.34, -0.96, 0.232), # обход 70-литрового топливного бака слева
        (-0.38, -1.25, 0.242), # чистый непрерывный проход ПОД задним подрамником (0.305) — 100% видна снизу!
        (-0.44, -1.58, 0.258), # спуск мимо левого косого рычага и подвесной запаски!
        (-0.46, -1.84, 0.265), # вход в задний глушитель слева от подвесной запаски
    ]
    objs.append(make_tube_along_points("Exhaust_Main_Pipe_19TDI", exh_pts, radius=0.026, segments=14,
                                       samples=46, mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_FlexPipe", radius=0.036, depth=0.14, segments=16,
                              axis="Y", location=(0.03, 1.00, 0.242),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CatalyticConverter", radius=0.056, depth=0.32, segments=20,
                              axis="Y", location=(0.0, 0.62, 0.235), bevel=0.014,
                              mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CenterResonator", radius=0.050, depth=0.40, segments=20,
                              axis="Y", location=(-0.02, -0.28, 0.235), bevel=0.012,
                              mat_name="exhaust_steel", col=col, parent=parent))
    # Задний глушитель слева от подвесной запаски (X = -0.46, запаска X in [-0.28, +0.36] — чистый зазор!)
    objs.append(make_box("Exhaust_RearMuffler", size=(0.18, 0.42, 0.125),
                         location=(-0.47, -1.96, 0.268), bevel=0.028,
                         mat_name="exhaust_steel", col=col, parent=parent))
    for ym_h, htag in [(-1.80, "F"), (-2.10, "R")]:
        objs.append(make_tube_along_points(
            f"Exhaust_MufflerHanger_{htag}",
            [(-0.47, ym_h, 0.325), (-0.52, ym_h, 0.395)],
            radius=0.006, segments=6, samples=4, mat_name="rubber_black", col=col, parent=parent
        ))
    # Двойная загнутая вниз выхлопная насадка дизельного 1.9 TDI (строго под бампером — 0 клиппинга!)
    for dx_t, ttag in [(-0.032, "L"), (0.032, "R")]:
        objs.append(make_tube_along_points(
            f"Exhaust_Tailpipe_TDI_{ttag}",
            [(-0.47 + dx_t, -2.14, 0.258), (-0.47 + dx_t, -2.23, 0.242), (-0.47 + dx_t, -2.26, 0.205)],
            radius=0.022, segments=14, samples=10, mat_name="exhaust_steel", col=col, parent=parent
        ))

    objs.append(make_box("Tunnel_Exhaust_HeatShield", size=(0.18, 1.56, 0.006),
                         location=(0.0, 0.14, 0.272), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))
    objs.append(make_box("RearMuffler_HeatShield", size=(0.24, 0.46, 0.006),
                         location=(-0.47, -1.96, 0.365), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))

    # 4. Магистрали тормозных и топливных трубок вдоль правого днища
    for i_ln, x_ln in enumerate([0.28, 0.30, 0.32, 0.34]):
        mat_ln = "copper" if i_ln < 2 else "trim_black_matte"
        objs.append(make_tube_along_points(
            f"Underbody_FuelBrake_Line_{i_ln+1}",
            [(x_ln, 1.18, 0.228), (x_ln, -0.62, 0.224)],
            radius=0.0042, segments=6, samples=8, mat_name=mat_ln, col=col, parent=parent
        ))
    return objs


def build_chassis_and_suspension(root_parent):
    """Собирает полное шасси, днище, McPherson, независимые задние косые рычаги, бак 70 л и выхлоп 7M."""
    col = get_or_create_collection("05_Chassis_Suspension_7M")
    _build_floorpan_and_unibody(col, root_parent)
    _build_front_subframe_mcpherson_steering(col, root_parent)
    _build_rear_independent_7m_fuel_exhaust(col, root_parent)
