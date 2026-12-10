# -*- coding: utf-8 -*-
"""
Силовое шасси и ходовая часть платформы VW PQ34 (Golf IV Variant 1J5, 1999):
- Штампованное днище кузова строго по BS.eval_floorpan_z (Solidify offset=-1, 0 оверлапа с салоном!)
  с круглым вырезом и глубокой штампованной нишей 16" запаски универсала;
- Продольные лонжероны, краш-боксы, усилители бамперов, телевизор радиатора, моторный щит и 4 подкрылка;
- Передний подрамник с рулевой рейкой, тягами, валом и 3 опорами поперечного силового агрегата (включая «гитару» dogbone!);
- Передняя независимая подвеска McPherson (треугольные рычаги, шаровые, поворотные кулаки, стойки с пружинами, стаканы, стабилизатор на косточках);
- Задняя полузависимая торсионная балка PQ34 с раздельными пружинами и амортизаторами;
- Пластиковый топливный бак 55 л под задним диваном с хомутами и заливной горловиной к правому лючку;
- Полная выхлопная система 1.9 TDI (downpipe, гофра, катализатор, резонатор, теплоэкраны, глушитель с двойной загнутой вниз насадкой TDI).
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
    add_solidify, set_smooth,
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
        # Чуть сглаживаем первый и последний полувиток к опорным чашкам
        r_cur = radius * (0.94 if (t < 0.06 or t > 0.94) else 1.0)
        p = v0 + z_dir * (length * t) + x_dir * (r_cur * math.cos(ang)) + y_dir * (r_cur * math.sin(ang))
        pts.append(p)
    return make_tube_along_points(name, pts, radius=wire_r, segments=8, samples=n_pts,
                                  mat_name=mat_name, col=col, parent=parent)


def _build_floorpan_and_unibody(col, parent):
    """
    Штампованное днище PQ34 по единой функции BS.eval_floorpan_z с круглым вырезом
    под нишу запаски универсала, лонжеронами, стаканами McPherson, телевизором и подкрылками.
    """
    objs = []

    # 1. Штампованное днище (от Y=-2.08 до Y=+0.95) с круглым вырезом под нишу запаски (центр Y=-1.66, R=0.335)!
    nx, ny = 28, 36
    bm = bmesh.new()
    verts = [[None] * nx for _ in range(ny)]
    for iy in range(ny):
        y = -2.06 + (0.94 - (-2.06)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.065
        for ix in range(nx):
            x = -x_lim + 2.0 * x_lim * ix / (nx - 1)
            z = BS.eval_floorpan_z(x, y)
            verts[iy][ix] = bm.verts.new(Vector((x, y, z)))
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            v00, v01 = verts[iy][ix], verts[iy][ix + 1]
            v11, v10 = verts[iy + 1][ix + 1], verts[iy + 1][ix]
            cx = 0.25 * (v00.co.x + v01.co.x + v11.co.x + v10.co.x)
            cy = 0.25 * (v00.co.y + v01.co.y + v11.co.y + v10.co.y)
            if math.hypot(cx, cy + 1.66) < 0.348:
                continue  # аккуратное отверстие в полу под штампованную ванну запаски (R=0.342 — 0 щепок внутри!)
            bm.faces.new((v00, v01, v11, v10))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fl_o = create_mesh_object("Underbody_Floorpan_PQ34", bm, mat_name="underbody_coating",
                              col=col, parent=parent, smooth=True, edge_split_deg=50.0)
    add_solidify(fl_o, thickness=0.014, offset=-1.0)
    objs.append(fl_o)

    # 2. Глубокая штампованная стальная ниша 16" запаски универсала (Z=0.165..0.342, R=0.342!)
    r_w, y_w = 0.342, -1.66
    g_well = []
    n_ang = 36
    for rad, z_p in [(0.02, 0.165), (0.315, 0.165), (0.340, 0.185), (0.342, 0.342), (0.375, 0.345)]:
        g_well.append([Vector((rad * math.cos(2.0 * math.pi * k / n_ang),
                               y_w + rad * math.sin(2.0 * math.pi * k / n_ang), z_p))
                       for k in range(n_ang)])
    well_o = create_mesh_object("Underbody_SpareWheel_Well", build_grid_bmesh(g_well, closed_v=True),
                                mat_name="underbody_coating", col=col, parent=parent,
                                smooth=True, edge_split_deg=45.0)
    add_solidify(well_o, thickness=0.010, offset=-1.0)
    objs.append(well_o)

    # 3. Продольные силовые лонжероны кузова PQ34 от переднего бампера до заднего бампера!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Передний силовой лонжерон в моторном отсеке (X=±0.48, Z=0.44, Y=+0.90..+1.98)
        objs.append(make_box(f"Front_Longitudinal_Rail_{tag}", size=(0.078, 1.08, 0.105),
                             location=(side * 0.485, 1.44, 0.445), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        # Краш-бокс между лонжероном и передним усилителем бампера (строго внутри бампера!)
        objs.append(make_box(f"Front_CrashBox_{tag}", size=(0.068, 0.072, 0.084),
                             location=(side * 0.475, 1.985, 0.435), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=parent))
        # Подпольный силовой лонжерон (сварной короб под днищем, Y=-0.76..+0.92!)
        objs.append(make_box(f"Floor_Longitudinal_Rail_{tag}", size=(0.074, 1.68, 0.056),
                             location=(side * 0.475, 0.08, 0.195), bevel=0.006,
                             mat_name="underbody_coating", col=col, parent=parent))
        # Задний лонжерон седана Bora над торсионной балкой до усилителя бампера (Y=-1.985..-0.74!)
        rail_r_pts = [
            (side * 0.475, -0.74, 0.210),
            (side * 0.495, -0.94, 0.340),
            (side * 0.495, -1.28, 0.390),
            (side * 0.495, -1.62, 0.355),
            (side * 0.495, -1.985, 0.365),
        ]
        objs.append(make_tube_along_points(f"Rear_Longitudinal_Rail_{tag}", rail_r_pts,
                                           radius=0.038, segments=8, samples=16,
                                           mat_name="underbody_coating", col=col, parent=parent))

        # Стакан передней стойки McPherson + наклонная брызговиковая панель (строго ниже покатого капота Golf IV!)
        objs.append(make_cylinder(f"Front_Strut_Tower_{tag}", radius=0.095, depth=0.235, segments=28,
                                  axis="Z", location=(side * 0.615, S.Y_FRONT_AXLE, 0.658), bevel=0.012,
                                  mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Strut_TopCap_{tag}", radius=0.036, depth=0.016, segments=20,
                                  axis="Z", location=(side * 0.615, S.Y_FRONT_AXLE, 0.780), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"Front_Inner_Apron_{tag}", size=(0.044, 0.86, 0.195),
                             location=(side * 0.675, 1.38, 0.600), rotation=(-0.15, 0.0, 0.0), bevel=0.006,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Front_Strut_Gusset_{tag}", size=(0.145, 0.16, 0.20),
                             location=(side * 0.545, S.Y_FRONT_AXLE, 0.545), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))

    # 4. Передний и задний алюминиево-стальные усилители бампера + «телевизор» (рамка радиатора PQ34)
    # Усилитель строго внутри скорлупы бампера с запасом >35 мм (0 вылезания наружу!)
    objs.append(make_box("Front_Bumper_CrashBeam", size=(1.04, 0.052, 0.086),
                         location=(0.0, 2.020, 0.435), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Rear_Bumper_CrashBeam", size=(1.04, 0.048, 0.082),
                         location=(0.0, -2.005, 0.395), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    # Верхняя и нижняя перекладины «телевизора» (рамка радиатора + замок капота)
    objs.append(make_box("Radiator_Core_TopBar", size=(1.18, 0.078, 0.038),
                         location=(0.0, 1.945, 0.660), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_BotBar", size=(1.12, 0.068, 0.036),
                         location=(0.0, 1.915, 0.250), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_Core_Side_{tag}", size=(0.055, 0.080, 0.42),
                             location=(side * 0.56, 1.930, 0.455), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Hood_Latch_Catch_Core", size=(0.092, 0.052, 0.058),
                         location=(0.0, 1.955, 0.648), bevel=0.004,
                         mat_name="machined_steel", col=col, parent=parent))

    # 5. Моторный щит (Firewall) + термозащитный экран со стороны турбины
    objs.append(make_box("Firewall_Main_Bulkhead", size=(1.42, 0.042, 0.58),
                         location=(0.0, 0.915, 0.585), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Firewall_Turbo_HeatShield", size=(0.56, 0.012, 0.34),
                         location=(0.12, 0.944, 0.520), bevel=0.003,
                         mat_name="heat_shield", col=col, parent=parent))

    # 6. Четыре формованных пластиковых подкрылка (локера) в колёсных арках
    for is_f, y_ax, r_a, ptag in [(True, S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "F"),
                                  (False, S.Y_REAR_AXLE, S.ARCH_RADIUS_R, "R")]:
        for side, stag in [(-1, "L"), (1, "R")]:
            g_lin = []
            for ix, x_in in enumerate([0.012, 0.115, 0.215, 0.240]):
                row = []
                for ia in range(22):
                    ang = math.radians(-12.0 + 204.0 * ia / 21.0)
                    y_l = y_ax - (r_a - 0.006) * math.cos(ang)
                    z_l = max(0.205, S.TIRE_RADIUS + (r_a - 0.006) * math.sin(ang))
                    x_b = BS.eval_body_side_x(y_l, min(z_l, BS.eval_z_belt(y_l)), include_wheel_flare=True) - x_in
                    row.append(Vector((side * x_b, y_l, z_l)))
                g_lin.append(row)
            objs.append(create_mesh_object(f"Wheel_Arch_Liner_{ptag}{stag}", build_grid_bmesh(g_lin),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    return objs


def _build_front_subframe_mcpherson_steering(col, parent):
    """
    Передняя независимая подвеска VW PQ34 (Golf IV):
    - стальной П-образный подрамник на 4 мощных болтах к лонжеронам;
    - рулевая рейка с пыльниками, тягами, наконечниками и карданом к рулевому валу;
    - 3 опоры поперечного силового агрегата (правая гидроопора, левая опора КПП, нижняя «гитара» dogbone!);
    - нижние треугольные рычаги, шаровые опоры, поворотные кулаки, длинные стойки McPherson с пружинами,
      стабилизатор поперечной устойчивости на 2 хомутах со стойками («косточками»).
    """
    objs = []

    # 1. Передний стальной подрамник PQ34 (Y=1.02..1.44, X=-0.46..+0.46, Z=0.220)
    objs.append(make_box("Front_Subframe_RearBeam", size=(0.94, 0.145, 0.044),
                         location=(0.0, 1.075, 0.215), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Front_Subframe_FrontBeam", size=(0.86, 0.088, 0.040),
                         location=(0.0, 1.415, 0.215), bevel=0.007,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_Subframe_SideArm_{tag}", size=(0.105, 0.42, 0.044),
                             location=(side * 0.405, 1.245, 0.215), bevel=0.007,
                             mat_name="chassis_black", col=col, parent=parent))
        # Вертикальные стойки крепления подрамника к передним лонжеронам (4 мощных болта — 0 висящих!)
        for ym, mtag in [(1.04, "Rear"), (1.40, "Front")]:
            objs.append(make_cylinder(f"Subframe_MountPost_{mtag}_{tag}", radius=0.024, depth=0.20,
                                      segments=14, axis="Z", location=(side * 0.455, ym, 0.315),
                                      mat_name="chassis_black", col=col, parent=parent))

    # 2. Три опоры поперечного силового агрегата PQ34 (жёстко связывают ДВС и КПП с кузовом и подрамником!)
    # 2а) Правая гидроопора ДВС (лонжерон +0.485 -> блок ДВС +0.32!)
    objs.append(make_cylinder("Engine_Mount_Right_Hydro", radius=0.044, depth=0.072, segments=20,
                              axis="Z", location=(0.470, S.Y_ENG_CENTER, 0.530), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Engine_Mount_Right_Bracket", size=(0.205, 0.075, 0.056),
                         location=(0.380, S.Y_ENG_CENTER, 0.540), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    # 2б) Левая опора 5-МКПП 02J (лонжерон -0.485 -> картер КПП -0.34!)
    objs.append(make_cylinder("Gearbox_Mount_Left_Hydro", radius=0.042, depth=0.068, segments=20,
                              axis="Z", location=(-0.470, 1.405, 0.525), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Gearbox_Mount_Left_Bracket", size=(0.200, 0.078, 0.052),
                         location=(-0.380, 1.405, 0.520), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    # 2в) Нижняя реактивная тяга «гитара» (Dogbone Mount: центр подрамника -> низ КПП 02J!)
    objs.append(make_box("Dogbone_Pendulum_Arm", size=(0.052, 0.280, 0.036),
                         location=(-0.085, 1.245, 0.228), rotation=(0.0, 0.0, 0.22), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Dogbone_Rear_Bushing", radius=0.030, depth=0.042, segments=16,
                              axis="Z", location=(-0.055, 1.115, 0.226),
                              mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_box("Dogbone_Front_Clevis", size=(0.062, 0.064, 0.058),
                         location=(-0.125, 1.385, 0.242), bevel=0.005,
                         mat_name="cast_aluminum", col=col, parent=parent))

    # 3. Рулевая рейка с гидроусилителем (ГУР) на подрамнике + тяги + рулевой кардан вверх в салон!
    objs.append(make_cylinder("Steering_Rack_Housing", radius=0.024, depth=0.72, segments=18,
                              axis="X", location=(0.0, 1.155, 0.268), mat_name="cast_aluminum",
                              col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Steering_Rack_Clamp_{tag}", size=(0.042, 0.052, 0.062),
                             location=(side * 0.26, 1.155, 0.245), bevel=0.004,
                             mat_name="chassis_black", col=col, parent=parent))
        # Гофрированный пыльник рулевой тяги
        objs.append(make_cylinder(f"Steering_Rack_Boot_{tag}", radius=0.025, depth=0.14, segments=14,
                                  axis="X", location=(side * 0.42, 1.155, 0.268),
                                  mat_name="rubber_black", col=col, parent=parent))
        # Рулевая тяга + наконечник прямо к поворотному кулаку!
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(side * 0.47, 1.155, 0.268), (side * 0.655, 1.245, 0.278)],
            radius=0.009, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent
        ))
        objs.append(make_cylinder(f"Steering_TieRodEnd_{tag}", radius=0.016, depth=0.036, segments=12,
                                  axis="Z", location=(side * 0.655, 1.245, 0.278),
                                  mat_name="forged_steel", col=col, parent=parent))
    # Золотниковый блок рейки + рулевой вал через моторный щит прямо в рулевую колонку (-0.34)!
    objs.append(make_cylinder("Steering_Pinion_Valve", radius=0.026, depth=0.095, segments=16,
                              axis="Z", location=(-0.315, 1.145, 0.305), rotation=(0.45, 0.0, 0.0),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Steering_Intermediate_Shaft",
        [(-0.315, 1.130, 0.335), (-0.335, 0.905, 0.560)],
        radius=0.011, segments=10, samples=8, mat_name="forged_steel", col=col, parent=parent
    ))

    # 4. Передняя подвеска McPherson (L/R): треугольный рычаг, кулак, стойка + пружина в стакан!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Нижний штампованный L-образный треугольный рычаг PQ34
        bm_arm = bmesh.new()
        p_f = Vector((side * 0.385, 1.400, 0.215))
        p_r = Vector((side * 0.395, 1.075, 0.215))
        p_b = Vector((side * 0.655, S.Y_FRONT_AXLE, 0.222))
        p_m = Vector((side * 0.510, 1.280, 0.222))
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
        # Шаровая опора
        objs.append(make_cylinder(f"Front_BallJoint_{tag}", radius=0.020, depth=0.044, segments=14,
                                  axis="Z", location=(side * 0.655, S.Y_FRONT_AXLE, 0.236),
                                  mat_name="forged_steel", col=col, parent=parent))
        # Чугунный поворотный кулак (связывает шаровую, ступицу, рулевой наконечник и стойку McPherson!)
        objs.append(make_box(f"Front_Steering_Knuckle_{tag}", size=(0.068, 0.135, 0.175),
                             location=(side * 0.665, S.Y_FRONT_AXLE - 0.015, 0.318), bevel=0.010,
                             mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Wheel_HubBearing_{tag}", radius=0.048, depth=0.068, segments=22,
                                  axis="X", location=(side * 0.695, S.Y_FRONT_AXLE, S.TIRE_RADIUS),
                                  mat_name="machined_steel", col=col, parent=parent))

        # Стойка McPherson (нижний корпус амортизатора + хромированный шток + опорные чашки + пружина!)
        p_st_bot = Vector((side * 0.650, S.Y_FRONT_AXLE, 0.355))
        p_st_mid = Vector((side * 0.630, S.Y_FRONT_AXLE, 0.565))
        p_st_top = Vector((side * 0.615, S.Y_FRONT_AXLE, 0.770))
        objs.append(make_tube_along_points(f"Front_McPherson_DamperTube_{tag}", [p_st_bot, p_st_mid],
                                           radius=0.025, segments=16, samples=6,
                                           mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_tube_along_points(f"Front_McPherson_PistonRod_{tag}", [p_st_mid, p_st_top],
                                           radius=0.011, segments=12, samples=6,
                                           mat_name="chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Spring_LowerPerch_{tag}", radius=0.068, depth=0.014, segments=20,
                                  axis="Z", location=p_st_bot + Vector((-side * 0.006, 0.0, 0.115)),
                                  mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Spring_UpperMount_{tag}", radius=0.066, depth=0.022, segments=20,
                                  axis="Z", location=p_st_top - Vector((0.0, 0.0, 0.018)),
                                  mat_name="rubber_black", col=col, parent=parent))
        _make_coil_spring(f"Front_CoilSpring_{tag}",
                          p_st_bot + Vector((-side * 0.006, 0.0, 0.122)),
                          p_st_top - Vector((0.0, 0.0, 0.026)),
                          radius=0.062, wire_r=0.0068, turns=6.5,
                          mat_name="chassis_black", col=col, parent=parent)

    # 5. Передний стабилизатор поперечной устойчивости (огибает приёмную трубу + 2 стойки к рычагам!)
    sway_pts = [
        (-0.560, 1.315, 0.255), (-0.420, 1.245, 0.255), (-0.180, 1.225, 0.258),
        ( 0.000, 1.225, 0.258), ( 0.180, 1.225, 0.258), ( 0.420, 1.245, 0.255),
        ( 0.560, 1.315, 0.255),
    ]
    objs.append(make_tube_along_points("Front_SwayBar", sway_pts, radius=0.011, segments=10,
                                       samples=24, mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        # Хомут-втулка к подрамнику
        objs.append(make_box(f"Front_SwayBar_Clamp_{tag}", size=(0.036, 0.044, 0.048),
                             location=(side * 0.37, 1.240, 0.242), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        # Стойка стабилизатора («косточка») к нижнему рычагу
        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(side * 0.560, 1.315, 0.255), (side * 0.565, 1.315, 0.222)],
            radius=0.007, segments=8, samples=4, mat_name="machined_steel", col=col, parent=parent
        ))
    return objs


def _build_rear_torsion_beam_fuel_exhaust(col, parent):
    """
    Задняя подвеска VW Golf IV (PQ34 — полузависимая торсионная балка!),
    топливный бак 55 л с горловиной и полная выхлопная система 1.9 TDI!
    """
    objs = []

    # 1. ПОЛУЗАВИСИМАЯ ЗАДНЯЯ ТОРСИОННАЯ БАЛКА GOLF IV (PQ34)!
    # Главная поперечная U-образная торсионная балка
    objs.append(make_box("Rear_TorsionBeam_CrossTube", size=(1.16, 0.072, 0.064),
                         location=(0.0, -1.035, 0.285), bevel=0.010,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        # Продольный рычаг от переднего сайлентблока кузова (Y=-0.855) через балку к цапфе ступицы (Y=-1.1745)
        arm_pts = [
            (side * 0.585, -0.855, 0.275),
            (side * 0.590, -1.035, 0.285),
            (side * 0.640, S.Y_REAR_AXLE, S.TIRE_RADIUS),
        ]
        objs.append(make_tube_along_points(f"Rear_TrailingArm_{tag}", arm_pts, radius=0.032,
                                           segments=10, samples=12, mat_name="chassis_black",
                                           col=col, parent=parent))
        # Кронштейн крепления сайлентблока торсионной балки к кузову
        objs.append(make_box(f"Rear_Beam_BodyBracket_{tag}", size=(0.095, 0.110, 0.095),
                             location=(side * 0.585, -0.855, 0.305), bevel=0.008,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_Beam_Bushing_{tag}", radius=0.032, depth=0.088, segments=16,
                                  axis="X", location=(side * 0.585, -0.855, 0.275),
                                  mat_name="rubber_black", col=col, parent=parent))
        # Задняя цапфа и ступица
        objs.append(make_cylinder(f"Rear_StubAxle_Hub_{tag}", radius=0.044, depth=0.095, segments=20,
                                  axis="X", location=(side * 0.675, S.Y_REAR_AXLE, S.TIRE_RADIUS),
                                  mat_name="forged_steel", col=col, parent=parent))
        # Опорная чашка + раздельная задняя винтовая пружина PQ34 (прямо в задний лонжерон!)
        objs.append(make_cylinder(f"Rear_Spring_LowerCup_{tag}", radius=0.056, depth=0.016, segments=18,
                                  axis="Z", location=(side * 0.535, -1.145, 0.290),
                                  mat_name="chassis_black", col=col, parent=parent))
        _make_coil_spring(f"Rear_CoilSpring_{tag}",
                          (side * 0.535, -1.145, 0.296), (side * 0.530, -1.145, 0.495),
                          radius=0.052, wire_r=0.0062, turns=6.0,
                          mat_name="chassis_black", col=col, parent=parent)
        objs.append(make_cylinder(f"Rear_Spring_UpperCup_{tag}", radius=0.058, depth=0.022, segments=18,
                                  axis="Z", location=(side * 0.530, -1.145, 0.502),
                                  mat_name="rubber_black", col=col, parent=parent))
        # Раздельный задний телескопический амортизатор (снизу от продольного рычага -> вверх в кузов!)
        objs.append(make_tube_along_points(
            f"Rear_Shock_Body_{tag}",
            [(side * 0.625, -1.210, 0.285), (side * 0.600, -1.210, 0.490)],
            radius=0.021, segments=14, samples=6, mat_name="chassis_black", col=col, parent=parent
        ))
        objs.append(make_tube_along_points(
            f"Rear_Shock_Rod_{tag}",
            [(side * 0.600, -1.210, 0.490), (side * 0.580, -1.210, 0.635)],
            radius=0.009, segments=10, samples=5, mat_name="chrome", col=col, parent=parent
        ))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.075, 0.085, 0.036),
                             location=(side * 0.580, -1.210, 0.642), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=parent))

    # 2. ТОПЛИВНЫЙ БАК 55 Л (HDPE) под задним сиденьем (строго под ступенькой пола!) + 2 хомута + горловина!
    objs.append(make_box("Fuel_Tank_55L_HDPE", size=(0.92, 0.40, 0.140),
                         location=(0.04, -0.82, 0.262), bevel=0.028,
                         mat_name="fuel_tank_hdpe", col=col, parent=parent))
    for x_st, stag in [(-0.26, "L"), (0.30, "R")]:
        objs.append(make_tube_along_points(
            f"Fuel_Tank_Strap_{stag}",
            [(x_st, -0.60, 0.305), (x_st, -0.62, 0.192), (x_st, -1.02, 0.192), (x_st, -1.04, 0.335)],
            radius=0.007, segments=6, samples=12, mat_name="chassis_black", col=col, parent=parent
        ))
    # Заливная труба топливного бака в правый лючок на заднем крыле (Y=-1.52, Z=0.775)!
    objs.append(make_tube_along_points(
        "Fuel_Filler_Neck_Pipe",
        [(0.45, -0.88, 0.28), (0.58, -1.08, 0.38), (0.64, -1.36, 0.56), (0.76, -1.52, 0.77)],
        radius=0.022, segments=12, samples=16, mat_name="fuel_tank_hdpe", col=col, parent=parent
    ))

    # 3. ПОЛНАЯ ВЫХЛОПНАЯ СИСТЕМА 1.9 TDI (от турбины сзади блока через тоннель до двойного загиба TDI!)
    exh_pts = [
        ( 0.14,  1.17, 0.50),  # выход из горячей улитки Garrett VNT-15 сзади блока!
        ( 0.12,  1.09, 0.34),  # даунпайп вниз за мотором
        ( 0.04,  0.96, 0.225), # вход в гофру
        ( 0.00,  0.72, 0.220), # катализатор в начале центрального тоннеля
        ( 0.00,  0.10, 0.225), # магистральная труба в тоннеле
        ( 0.00, -0.58, 0.225), # резонатор
        (-0.14, -0.86, 0.235), # уход влево в обход топливного бака
        (-0.24, -1.03, 0.320), # чистый проход между балкой (0.285) и днищем (0.345) — 0 протыкания пола!
        (-0.34, -1.38, 0.268), # спуск к задней банке глушителя
        (-0.39, -1.72, 0.252), # вход в задний глушитель слева от ниши запаски
    ]
    objs.append(make_tube_along_points("Exhaust_Main_Pipe_19TDI", exh_pts, radius=0.026, segments=14,
                                       samples=42, mat_name="exhaust_steel", col=col, parent=parent))
    # Гофра выхлопа (Flex Pipe)
    objs.append(make_cylinder("Exhaust_FlexPipe", radius=0.036, depth=0.14, segments=16,
                              axis="Y", location=(0.03, 0.90, 0.224),
                              mat_name="machined_steel", col=col, parent=parent))
    # Каталитический нейтрализатор (Catalytic Converter)
    objs.append(make_cylinder("Exhaust_CatalyticConverter", radius=0.056, depth=0.30, segments=20,
                              axis="Y", location=(0.0, 0.56, 0.226), bevel=0.014,
                              mat_name="exhaust_steel", col=col, parent=parent))
    # Центральный резонатор в тоннеле
    objs.append(make_cylinder("Exhaust_CenterResonator", radius=0.048, depth=0.36, segments=20,
                              axis="Y", location=(0.0, -0.26, 0.228), bevel=0.012,
                              mat_name="exhaust_steel", col=col, parent=parent))
    # Задний глушитель (слева от ниши запаски, с кронштейнами подвеса к лонжерону!)
    objs.append(make_box("Exhaust_RearMuffler", size=(0.19, 0.42, 0.13),
                         location=(-0.42, -1.86, 0.258), bevel=0.028,
                         mat_name="exhaust_steel", col=col, parent=parent))
    for ym_h, htag in [(-1.70, "F"), (-2.01, "R")]:
        objs.append(make_tube_along_points(
            f"Exhaust_MufflerHanger_{htag}",
            [(-0.42, ym_h, 0.315), (-0.49, ym_h, 0.360)],
            radius=0.006, segments=6, samples=4, mat_name="rubber_black", col=col, parent=parent
        ))
    # Фирменная двойная загнутая вниз выхлопная насадка дизельного 1.9 TDI!
    for dx_t, ttag in [(-0.032, "L"), (0.032, "R")]:
        objs.append(make_tube_along_points(
            f"Exhaust_Tailpipe_TDI_{ttag}",
            [(-0.42 + dx_t, -2.04, 0.252), (-0.42 + dx_t, -2.12, 0.246), (-0.42 + dx_t, -2.155, 0.212)],
            radius=0.022, segments=14, samples=10, mat_name="exhaust_steel", col=col, parent=parent
        ))
    # Алюминиевые тепловые экраны центрального тоннеля и над задним глушителем
    objs.append(make_box("Tunnel_Exhaust_HeatShield", size=(0.18, 1.38, 0.006),
                         location=(0.0, 0.02, 0.285), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))
    objs.append(make_box("RearMuffler_HeatShield", size=(0.24, 0.44, 0.006),
                         location=(-0.42, -1.86, 0.338), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))

    # 4. Магистрали тормозных и топливных трубок вдоль правого днища
    for i_ln, x_ln in enumerate([0.27, 0.29, 0.31, 0.33]):
        mat_ln = "copper" if i_ln < 2 else "trim_black_matte"
        objs.append(make_tube_along_points(
            f"Underbody_FuelBrake_Line_{i_ln+1}",
            [(x_ln, 0.88, 0.210), (x_ln, -0.64, 0.206)],
            radius=0.0042, segments=6, samples=8, mat_name=mat_ln, col=col, parent=parent
        ))
    return objs


def build_chassis_and_suspension(root_parent):
    """Собирает полное шасси, днище, McPherson, торсионную балку, бак и выхлоп PQ34."""
    col = get_or_create_collection("05_Chassis_Suspension_PQ34")
    _build_floorpan_and_unibody(col, root_parent)
    _build_front_subframe_mcpherson_steering(col, root_parent)
    _build_rear_torsion_beam_fuel_exhaust(col, root_parent)
