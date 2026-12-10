# -*- coding: utf-8 -*-
"""
Силовое шасси и ходовая часть платформы GM2900 (Opel Vectra B, 1999 Facelift, Caravan, FWD):
- Штампованное днище кузова строго по BS.eval_floorpan_z с компактной нишей 15" запаски
  (Y=-1.730, R=0.328 — строго внутри контура заднего бампера -2.245, запас 187 мм, 0 клиппинга!);
- Продольные лонжероны, краш-боксы, усилители бамперов, телевизор радиатора, моторный щит и 4 подкрылка;
- Передний замкнутый подрамник GM2900 на 4 опорах, рулевая рейка с ГУР, подвеска McPherson и стабилизатор;
- ФИШКА VECTRA B: НЕЗАВИСИМАЯ МНОГОРЫЧАЖНАЯ ЗАДНЯЯ ПОДВЕСКА GM2900 (задний подрамник +
  2 продольных рычага + ДВОЙНЫЕ ПОПЕРЕЧНЫЕ РЫЧАГИ с каждой стороны + задний стабилизатор +
  раздельные винтовые пружины и амортизаторы!);
- Топливный бак 60 л под задним диваном с заливной горловиной к круглому правому лючку;
- Непрерывный выхлоп 2.0 DTI 16V (даунпайп, гофра, катализатор, резонатор, обход многорычажки,
  задний глушитель слева строго внутри контура заднего бампера!).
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
    """Штампованное днище GM2900 с компактной нишей запаски, лонжеронами, стаканами и подкрылками."""
    objs = []

    # 1. Штампованное днище (Y=-2.10..+0.96) с круглым вырезом под нишу запаски (Y=-1.730, R=0.318)
    nx, ny = 28, 38
    bm = bmesh.new()
    verts = [[None] * nx for _ in range(ny)]
    for iy in range(ny):
        y = -2.10 + (0.96 - (-2.10)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.062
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
            if math.hypot(cx, cy - S.Y_SPARE_WELL) < (S.R_SPARE_WELL - 0.012):
                continue
            bm.faces.new((v00, v01, v11, v10))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fl_o = create_mesh_object("Underbody_Floorpan_GM2900", bm, mat_name="underbody_coating",
                              col=col, parent=parent, smooth=True, edge_split_deg=50.0)
    add_solidify(fl_o, thickness=0.014, offset=-1.0)
    objs.append(fl_o)

    # 2. Компактная штампованная стальная ниша 15" запаски (Y=-1.730, R=0.328 -> край -2.058 >> -2.245!)
    r_w, y_w = S.R_SPARE_WELL, S.Y_SPARE_WELL
    g_well = []
    n_ang = 36
    for rad, z_p in [(0.02, 0.168), (r_w - 0.024, 0.168), (r_w - 0.002, 0.188), (r_w, 0.340), (r_w + 0.032, 0.343)]:
        g_well.append([Vector((rad * math.cos(2.0 * math.pi * k / n_ang),
                               y_w + rad * math.sin(2.0 * math.pi * k / n_ang), z_p))
                       for k in range(n_ang)])
    well_o = create_mesh_object("Underbody_SpareWheel_Well", build_grid_bmesh(g_well, closed_v=True),
                                mat_name="underbody_coating", col=col, parent=parent,
                                smooth=True, edge_split_deg=45.0)
    add_solidify(well_o, thickness=0.010, offset=-1.0)
    objs.append(well_o)

    # 3. Продольные силовые лонжероны кузова GM2900 от переднего до заднего бампера!
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_Longitudinal_Rail_{tag}", size=(0.076, 1.08, 0.102),
                             location=(side * 0.472, 1.46, 0.436), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Front_CrashBox_{tag}", size=(0.066, 0.074, 0.082),
                             location=(side * 0.465, 2.015, 0.425), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_box(f"Floor_Longitudinal_Rail_{tag}", size=(0.072, 1.72, 0.054),
                             location=(side * 0.465, 0.08, 0.190), bevel=0.006,
                             mat_name="underbody_coating", col=col, parent=parent))
        rail_r_pts = [
            (side * 0.465, -0.74, 0.208),
            (side * 0.485, -0.99, 0.340),
            (side * 0.485, -1.32, 0.388),
            (side * 0.485, -1.68, 0.354),
            (side * 0.485, -2.09, 0.362),
        ]
        objs.append(make_tube_along_points(f"Rear_Longitudinal_Rail_{tag}", rail_r_pts,
                                           radius=0.036, segments=8, samples=16,
                                           mat_name="underbody_coating", col=col, parent=parent))

        # Стакан передней стойки McPherson + брызговик (строго ниже покатого капота Vectra B!)
        objs.append(make_cylinder(f"Front_Strut_Tower_{tag}", radius=0.092, depth=0.220, segments=28,
                                  axis="Z", location=(side * 0.602, S.Y_FRONT_AXLE, 0.642), bevel=0.012,
                                  mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Strut_TopCap_{tag}", radius=0.036, depth=0.016, segments=20,
                                  axis="Z", location=(side * 0.602, S.Y_FRONT_AXLE, 0.758), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"Front_Inner_Apron_{tag}", size=(0.044, 0.88, 0.185),
                             location=(side * 0.662, 1.38, 0.584), rotation=(-0.15, 0.0, 0.0), bevel=0.006,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Front_Strut_Gusset_{tag}", size=(0.142, 0.155, 0.195),
                             location=(side * 0.535, S.Y_FRONT_AXLE, 0.534), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))

    # 4. Усилители бамперов и «телевизор» радиатора (строго внутри бамперов!)
    objs.append(make_box("Front_Bumper_CrashBeam", size=(1.02, 0.050, 0.084),
                         location=(0.0, 2.048, 0.425), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Rear_Bumper_CrashBeam", size=(1.18, 0.052, 0.084),
                         location=(0.0, -2.115, 0.392), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_TopBar", size=(1.14, 0.076, 0.036),
                         location=(0.0, 1.955, 0.638), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_BotBar", size=(1.08, 0.066, 0.034),
                         location=(0.0, 1.925, 0.242), bevel=0.005,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_Core_Side_{tag}", size=(0.052, 0.078, 0.405),
                             location=(side * 0.545, 1.940, 0.440), bevel=0.005,
                             mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Hood_Latch_Catch_Core", size=(0.090, 0.050, 0.056),
                         location=(0.0, 1.968, 0.625), bevel=0.004,
                         mat_name="machined_steel", col=col, parent=parent))

    # 5. Моторный щит (Firewall) + термозащита турбины
    objs.append(make_box("Firewall_Main_Bulkhead", size=(1.38, 0.042, 0.565),
                         location=(0.0, 0.930, 0.574), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Firewall_Turbo_HeatShield", size=(0.55, 0.012, 0.33),
                         location=(0.12, 0.958, 0.512), bevel=0.003,
                         mat_name="heat_shield", col=col, parent=parent))

    # 6. Четыре формованных подкрылка
    for is_f, y_ax, r_a, ptag in [(True, S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "F"),
                                  (False, S.Y_REAR_AXLE, S.ARCH_RADIUS_R, "R")]:
        for side, stag in [(-1, "L"), (1, "R")]:
            g_lin = []
            for x_in in [0.012, 0.112, 0.210, 0.236]:
                row = []
                for ia in range(22):
                    ang = math.radians(-12.0 + 204.0 * ia / 21.0)
                    y_l = y_ax - (r_a - 0.006) * math.cos(ang)
                    z_l = max(0.200, S.TIRE_RADIUS + (r_a - 0.006) * math.sin(ang))
                    x_b = BS.eval_body_side_x(y_l, min(z_l, BS.eval_z_belt(y_l)), include_wheel_flare=True) - x_in
                    row.append(Vector((side * x_b, y_l, z_l)))
                g_lin.append(row)
            objs.append(create_mesh_object(f"Wheel_Arch_Liner_{ptag}{stag}", build_grid_bmesh(g_lin),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    return objs


def _build_front_subframe_mcpherson_steering(col, parent):
    """
    Передний замкнутый подрамник GM2900 (Opel Vectra B), рулевая рейка с ГУР,
    опоры силового агрегата и подвеска McPherson со стабилизатором!
    """
    objs = []

    # 1. ЗАМКНУТЫЙ ПЕРЕДНИЙ ПОДРАМНИК GM2900 (Y=1.05..1.66)
    objs.append(make_box("Front_Subframe_RearBeam", size=(0.92, 0.135, 0.044),
                         location=(0.0, 1.075, 0.210), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Front_Subframe_FrontBeam", size=(0.88, 0.088, 0.042),
                         location=(0.0, 1.645, 0.214), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_Subframe_SideRail_{tag}", size=(0.088, 0.63, 0.046),
                             location=(side * 0.405, 1.360, 0.212), bevel=0.008,
                             mat_name="chassis_black", col=col, parent=parent))
        for ym, mtag in [(1.05, "Rear"), (1.63, "Front")]:
            objs.append(make_cylinder(f"Subframe_MountPost_{mtag}_{tag}", radius=0.024, depth=0.205,
                                      segments=14, axis="Z", location=(side * 0.455, ym, 0.314),
                                      mat_name="chassis_black", col=col, parent=parent))

    # 2. Опоры поперечного силового агрегата X20DTH + F23
    objs.append(make_cylinder("Engine_Mount_Right_Hydro", radius=0.044, depth=0.072, segments=20,
                              axis="Z", location=(0.458, S.Y_ENG_CENTER, 0.525), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Engine_Mount_Right_Bracket", size=(0.200, 0.074, 0.054),
                         location=(0.372, S.Y_ENG_CENTER, 0.535), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Gearbox_Mount_Left_Hydro", radius=0.042, depth=0.068, segments=20,
                              axis="Z", location=(-0.458, 1.400, 0.520), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Gearbox_Mount_Left_Bracket", size=(0.195, 0.076, 0.050),
                         location=(-0.372, 1.400, 0.515), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Subframe_Engine_FrontMount", size=(0.074, 0.145, 0.065),
                         location=(0.060, 1.575, 0.252), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Subframe_Gearbox_RearMount", size=(0.064, 0.265, 0.042),
                         location=(-0.095, 1.230, 0.232), rotation=(0.0, 0.0, 0.18), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))

    # 3. Рулевая рейка ZF с гидроусилителем
    objs.append(make_cylinder("Steering_Rack_Housing", radius=0.024, depth=0.70, segments=18,
                              axis="X", location=(0.0, 1.150, 0.262), mat_name="cast_aluminum",
                              col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Steering_Rack_Clamp_{tag}", size=(0.042, 0.052, 0.062),
                             location=(side * 0.255, 1.150, 0.238), bevel=0.004,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Steering_Rack_Boot_{tag}", radius=0.025, depth=0.135, segments=14,
                                  axis="X", location=(side * 0.41, 1.150, 0.262),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(side * 0.46, 1.150, 0.262), (side * 0.642, 1.245, 0.272)],
            radius=0.009, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent
        ))
        objs.append(make_cylinder(f"Steering_TieRodEnd_{tag}", radius=0.016, depth=0.036, segments=12,
                                  axis="Z", location=(side * 0.642, 1.245, 0.272),
                                  mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Steering_Pinion_Valve", radius=0.026, depth=0.095, segments=16,
                              axis="Z", location=(-0.310, 1.140, 0.300), rotation=(0.45, 0.0, 0.0),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Steering_Intermediate_Shaft",
        [(-0.310, 1.125, 0.330), (-0.330, 0.920, 0.555)],
        radius=0.011, segments=10, samples=8, mat_name="forged_steel", col=col, parent=parent
    ))

    # 4. Передняя подвеска McPherson (L/R)
    for side, tag in [(-1, "L"), (1, "R")]:
        bm_arm = bmesh.new()
        p_f = Vector((side * 0.380, 1.425, 0.212))
        p_r = Vector((side * 0.388, 1.075, 0.212))
        p_b = Vector((side * 0.642, S.Y_FRONT_AXLE, 0.220))
        p_m = Vector((side * 0.502, 1.285, 0.220))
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
                                  axis="Z", location=(side * 0.642, S.Y_FRONT_AXLE, 0.234),
                                  mat_name="forged_steel", col=col, parent=parent))
        objs.append(make_box(f"Front_Steering_Knuckle_{tag}", size=(0.068, 0.132, 0.172),
                             location=(side * 0.650, S.Y_FRONT_AXLE - 0.015, 0.314), bevel=0.010,
                             mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Wheel_HubBearing_{tag}", radius=0.048, depth=0.068, segments=22,
                                  axis="X", location=(side * 0.680, S.Y_FRONT_AXLE, S.TIRE_RADIUS),
                                  mat_name="machined_steel", col=col, parent=parent))

        p_st_bot = Vector((side * 0.638, S.Y_FRONT_AXLE, 0.352))
        p_st_mid = Vector((side * 0.618, S.Y_FRONT_AXLE, 0.556))
        p_st_top = Vector((side * 0.602, S.Y_FRONT_AXLE, 0.752))
        objs.append(make_tube_along_points(f"Front_McPherson_DamperTube_{tag}", [p_st_bot, p_st_mid],
                                           radius=0.025, segments=16, samples=6,
                                           mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_tube_along_points(f"Front_McPherson_PistonRod_{tag}", [p_st_mid, p_st_top],
                                           radius=0.011, segments=12, samples=6,
                                           mat_name="chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Spring_LowerPerch_{tag}", radius=0.066, depth=0.014, segments=20,
                                  axis="Z", location=p_st_bot + Vector((-side * 0.006, 0.0, 0.112)),
                                  mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Spring_UpperMount_{tag}", radius=0.064, depth=0.022, segments=20,
                                  axis="Z", location=p_st_top - Vector((0.0, 0.0, 0.018)),
                                  mat_name="rubber_black", col=col, parent=parent))
        _make_coil_spring(f"Front_CoilSpring_{tag}",
                          p_st_bot + Vector((-side * 0.006, 0.0, 0.118)),
                          p_st_top - Vector((0.0, 0.0, 0.026)),
                          radius=0.060, wire_r=0.0068, turns=6.5,
                          mat_name="chassis_black", col=col, parent=parent)

    # 5. Передний стабилизатор + стойки
    sway_pts = [
        (-0.550, 1.310, 0.252), (-0.410, 1.240, 0.252), (-0.175, 1.220, 0.255),
        ( 0.000, 1.220, 0.255), ( 0.175, 1.220, 0.255), ( 0.410, 1.240, 0.252),
        ( 0.550, 1.310, 0.252),
    ]
    objs.append(make_tube_along_points("Front_SwayBar", sway_pts, radius=0.011, segments=10,
                                       samples=24, mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_SwayBar_Clamp_{tag}", size=(0.036, 0.044, 0.048),
                             location=(side * 0.365, 1.235, 0.238), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(side * 0.550, 1.310, 0.252), (side * 0.555, 1.310, 0.220)],
            radius=0.007, segments=8, samples=4, mat_name="machined_steel", col=col, parent=parent
        ))
    return objs


def _build_rear_multilink_gm2900_fuel_exhaust(col, parent):
    """
    ФИРМЕННАЯ НЕЗАВИСИМАЯ МНОГОРЫЧАЖНАЯ ЗАДНЯЯ ПОДВЕСКА OPEL VECTRA B (GM2900)!
    В отличие от торсионной балки Astra G/Golf IV, у Vectra B сзади настоящая многорычажка:
    - Центральный силовой задний подрамник (crossmember) на 4 сайлентблоках к лонжеронам;
    - 2 мощных продольных рычага (trailing arms) к кронштейнам перед задней осью;
    - ДВОЙНЫЕ ПОПЕРЕЧНЫЕ РЫЧАГИ на каждую сторону (верхний + нижний поперечный рычаг
      от подрамника к задним цапфам-кулакам с шарнирами!);
    - Задний стабилизатор поперечной устойчивости со стойками;
    - Раздельные винтовые пружины и телескопические амортизаторы;
    - Топливный бак 60 л + непрерывный выхлоп 2.0 DTI 16V с глушителем строго внутри бампера!
    """
    objs = []
    y_ra = S.Y_REAR_AXLE  # -1.295

    # 1. СИЛОВОЙ ЗАДНИЙ ПОДРАМНИК МНОГОРЫЧАЖНОЙ ПОДВЕСКИ VECTRA B (GM2900)!
    objs.append(make_box("Rear_MultiLink_Subframe_FrontBeam", size=(0.76, 0.072, 0.056),
                         location=(0.0, y_ra + 0.135, 0.295), bevel=0.010,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Rear_MultiLink_Subframe_RearBeam", size=(0.72, 0.068, 0.054),
                         location=(0.0, y_ra - 0.095, 0.298), bevel=0.010,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Rear_MultiLink_Subframe_SideRail_{tag}", size=(0.068, 0.285, 0.060),
                             location=(side * 0.345, y_ra + 0.020, 0.296), bevel=0.008,
                             mat_name="chassis_black", col=col, parent=parent))
        # Силовые опоры-сайлентблоки крепления заднего подрамника к задним лонжеронам кузова!
        for ym_s, smtag in [(y_ra + 0.135, "Front"), (y_ra - 0.095, "Rear")]:
            objs.append(make_tube_along_points(
                f"Rear_Subframe_MountArm_{smtag}_{tag}",
                [(side * 0.345, ym_s, 0.300), (side * 0.480, ym_s, 0.376)],
                radius=0.022, segments=10, samples=4, mat_name="chassis_black", col=col, parent=parent
            ))
            objs.append(make_cylinder(f"Rear_Subframe_Bushing_{smtag}_{tag}", radius=0.030, depth=0.042,
                                      segments=16, axis="Z", location=(side * 0.480, ym_s, 0.368),
                                      mat_name="rubber_black", col=col, parent=parent))

        # 2. ПРОДОЛЬНЫЙ РЫЧАГ (TRAILING ARM) ОТ КРОНШТЕЙНА КУЗОВА (Y=-0.955) К ЗАДНЕЙ ЦАПФЕ!
        objs.append(make_box(f"Rear_TrailingArm_BodyBracket_{tag}", size=(0.095, 0.105, 0.095),
                             location=(side * 0.565, -0.955, 0.305), bevel=0.008,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_TrailingArm_FrontBushing_{tag}", radius=0.030, depth=0.082,
                                  segments=16, axis="X", location=(side * 0.565, -0.955, 0.278),
                                  mat_name="rubber_black", col=col, parent=parent))
        tr_pts = [
            (side * 0.565, -0.955, 0.278),
            (side * 0.595, -1.140, 0.296),
            (side * 0.625,  y_ra,  S.TIRE_RADIUS),
        ]
        objs.append(make_tube_along_points(f"Rear_MultiLink_TrailingArm_{tag}", tr_pts,
                                           radius=0.026, segments=10, samples=12,
                                           mat_name="chassis_black", col=col, parent=parent))

        # Задняя цапфа / поворотный кулак многорычажной подвески + ступица
        objs.append(make_box(f"Rear_MultiLink_UprightKnuckle_{tag}", size=(0.068, 0.130, 0.185),
                             location=(side * 0.628, y_ra, S.TIRE_RADIUS), bevel=0.010,
                             mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_StubAxle_Hub_{tag}", radius=0.044, depth=0.094, segments=20,
                                  axis="X", location=(side * 0.662, y_ra, S.TIRE_RADIUS),
                                  mat_name="forged_steel", col=col, parent=parent))

        # 3. ДВОЙНЫЕ ПОПЕРЕЧНЫЕ РЫЧАГИ VECTRA B (НИЖНИЙ + ВЕРХНИЙ НА КАЖДУЮ СТОРОНУ!)
        # 3а) Нижний массивный поперечный рычаг (с чашкой под винтовую пружину!)
        objs.append(make_tube_along_points(
            f"Rear_MultiLink_LowerTransverseLink_{tag}",
            [(side * 0.345, y_ra - 0.020, 0.268), (side * 0.618, y_ra - 0.015, 0.242)],
            radius=0.022, segments=12, samples=6, mat_name="chassis_black", col=col, parent=parent
        ))
        objs.append(make_cylinder(f"Rear_LowerLink_InnerBushing_{tag}", radius=0.024, depth=0.056,
                                  segments=14, axis="Y", location=(side * 0.345, y_ra - 0.020, 0.268),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_LowerLink_OuterJoint_{tag}", radius=0.022, depth=0.052,
                                  segments=14, axis="Y", location=(side * 0.618, y_ra - 0.015, 0.242),
                                  mat_name="forged_steel", col=col, parent=parent))

        # 3б) Верхний поперечный рычаг (поддерживает развал и схождение заднего колеса GM2900!)
        objs.append(make_tube_along_points(
            f"Rear_MultiLink_UpperTransverseLink_{tag}",
            [(side * 0.345, y_ra + 0.065, 0.342), (side * 0.615, y_ra + 0.020, 0.388)],
            radius=0.017, segments=12, samples=6, mat_name="forged_steel", col=col, parent=parent
        ))
        objs.append(make_cylinder(f"Rear_UpperLink_InnerBushing_{tag}", radius=0.020, depth=0.048,
                                  segments=14, axis="Y", location=(side * 0.345, y_ra + 0.065, 0.342),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_UpperLink_OuterJoint_{tag}", radius=0.020, depth=0.048,
                                  segments=14, axis="Y", location=(side * 0.615, y_ra + 0.020, 0.388),
                                  mat_name="forged_steel", col=col, parent=parent))

        # 4. Раздельная задняя винтовая пружина (опирается на нижний поперечный рычаг!) + амортизатор
        objs.append(make_cylinder(f"Rear_Spring_LowerCup_{tag}", radius=0.054, depth=0.016, segments=18,
                                  axis="Z", location=(side * 0.505, y_ra - 0.018, 0.266),
                                  mat_name="chassis_black", col=col, parent=parent))
        _make_coil_spring(f"Rear_CoilSpring_{tag}",
                          (side * 0.505, y_ra - 0.018, 0.272), (side * 0.500, y_ra - 0.018, 0.488),
                          radius=0.050, wire_r=0.0064, turns=6.2,
                          mat_name="chassis_black", col=col, parent=parent)
        objs.append(make_cylinder(f"Rear_Spring_UpperCup_{tag}", radius=0.055, depth=0.022, segments=18,
                                  axis="Z", location=(side * 0.500, y_ra - 0.018, 0.496),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Rear_Shock_Body_{tag}",
            [(side * 0.608, y_ra - 0.058, 0.258), (side * 0.585, y_ra - 0.058, 0.478)],
            radius=0.021, segments=14, samples=6, mat_name="chassis_black", col=col, parent=parent
        ))
        objs.append(make_tube_along_points(
            f"Rear_Shock_Rod_{tag}",
            [(side * 0.585, y_ra - 0.058, 0.478), (side * 0.568, y_ra - 0.058, 0.628)],
            radius=0.009, segments=10, samples=5, mat_name="chrome", col=col, parent=parent
        ))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.074, 0.084, 0.036),
                             location=(side * 0.568, y_ra - 0.058, 0.636), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=parent))

    # 5. ЗАДНИЙ СТАБИЛИЗАТОР ПОПЕРЕЧНОЙ УСТОЙЧИВОСТИ МНОГОРЫЧАЖКИ VECTRA B + СТОЙКИ!
    r_sway_pts = [
        (-0.540, y_ra - 0.068, 0.250), (-0.340, y_ra - 0.120, 0.264),
        ( 0.000, y_ra - 0.125, 0.264), ( 0.340, y_ra - 0.120, 0.264),
        ( 0.540, y_ra - 0.068, 0.250),
    ]
    objs.append(make_tube_along_points("Rear_MultiLink_SwayBar", r_sway_pts, radius=0.0095,
                                       segments=10, samples=20, mat_name="chassis_black",
                                       col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Rear_SwayBar_Clamp_{tag}", size=(0.034, 0.042, 0.046),
                             location=(side * 0.285, y_ra - 0.118, 0.282), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Rear_SwayBar_EndLink_{tag}",
            [(side * 0.540, y_ra - 0.068, 0.250), (side * 0.545, y_ra - 0.018, 0.252)],
            radius=0.006, segments=8, samples=4, mat_name="machined_steel", col=col, parent=parent
        ))

    # 6. ТОПЛИВНЫЙ БАК 60 Л (HDPE) под задним диваном + 2 хомута + заливная труба в правый круглый лючок (Y=-1.585)!
    objs.append(make_box("Fuel_Tank_60L_HDPE", size=(0.94, 0.42, 0.142),
                         location=(0.04, -0.88, 0.258), bevel=0.028,
                         mat_name="fuel_tank_hdpe", col=col, parent=parent))
    for x_st, stag in [(-0.26, "L"), (0.30, "R")]:
        objs.append(make_tube_along_points(
            f"Fuel_Tank_Strap_{stag}",
            [(x_st, -0.66, 0.305), (x_st, -0.68, 0.186), (x_st, -1.08, 0.186), (x_st, -1.10, 0.335)],
            radius=0.007, segments=6, samples=12, mat_name="chassis_black", col=col, parent=parent
        ))
    objs.append(make_tube_along_points(
        "Fuel_Filler_Neck_Pipe",
        [(0.46, -0.94, 0.275), (0.58, -1.14, 0.375), (0.64, -1.40, 0.550), (0.75, -1.585, 0.765)],
        radius=0.022, segments=12, samples=16, mat_name="fuel_tank_hdpe", col=col, parent=parent
    ))

    # 7. НЕПРЕРЫВНЫЙ ВЫХЛОП OPEL 2.0 DTI 16V (X20DTH) — чистый обход бака 60 л и многорычажки GM2900!
    exh_pts = [
        ( 0.14,  1.15, 0.498),  # выход из горячей улитки турбины Garrett
        ( 0.12,  1.07, 0.338),  # даунпайп
        ( 0.04,  0.94, 0.220),  # гофра
        ( 0.00,  0.70, 0.218),  # катализатор
        ( 0.00,  0.08, 0.220),  # центральный тоннель
        ( 0.00, -0.62, 0.220),  # резонатор
        (-0.14, -0.94, 0.224),  # обход бака 60 л слева
        (-0.20, -1.16, 0.228),  # чистый проход под передней балкой заднего подрамника (0.295)
        (-0.24, -1.40, 0.232),  # чистый проход под задней балкой подрамника
        (-0.42, -1.72, 0.248),  # вход в задний глушитель слева от ниши запаски (Y=-1.730, R=0.328)
    ]
    objs.append(make_tube_along_points("Exhaust_Main_Pipe_20DTI", exh_pts, radius=0.026, segments=14,
                                       samples=44, mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_FlexPipe", radius=0.036, depth=0.14, segments=16,
                              axis="Y", location=(0.03, 0.88, 0.220),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CatalyticConverter", radius=0.056, depth=0.30, segments=20,
                              axis="Y", location=(0.0, 0.54, 0.222), bevel=0.014,
                              mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CenterResonator", radius=0.048, depth=0.38, segments=20,
                              axis="Y", location=(0.0, -0.28, 0.222), bevel=0.012,
                              mat_name="exhaust_steel", col=col, parent=parent))
    # Задний глушитель слева (X=-0.44, Y=-1.88 -> от -1.70 до -2.06, 100% внутри бампера -2.245!)
    objs.append(make_box("Exhaust_RearMuffler", size=(0.18, 0.36, 0.125),
                         location=(-0.44, -1.88, 0.250), bevel=0.026,
                         mat_name="exhaust_steel", col=col, parent=parent))
    for ym_h, htag in [(-1.74, "F"), (-2.02, "R")]:
        objs.append(make_tube_along_points(
            f"Exhaust_MufflerHanger_{htag}",
            [(-0.44, ym_h, 0.306), (-0.485, ym_h, 0.354)],
            radius=0.006, segments=6, samples=4, mat_name="rubber_black", col=col, parent=parent
        ))
    # Аккуратная одинарная выхлопная труба Opel Vectra B 2.0 DTI слева под бампером (фото 04!)
    objs.append(make_tube_along_points(
        "Exhaust_Tailpipe_VectraDTI",
        [(-0.44, -2.04, 0.244), (-0.44, -2.14, 0.218), (-0.44, -2.18, 0.195)],
        radius=0.024, segments=14, samples=10, mat_name="exhaust_steel", col=col, parent=parent
    ))
    # Алюминиевые теплоэкраны
    objs.append(make_box("Tunnel_Exhaust_HeatShield", size=(0.18, 1.40, 0.006),
                         location=(0.0, 0.02, 0.280), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))
    objs.append(make_box("RearMuffler_HeatShield", size=(0.22, 0.38, 0.006),
                         location=(-0.44, -1.88, 0.330), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))

    # 8. Магистрали тормозных и топливных трубок вдоль правого днища
    for i_ln, x_ln in enumerate([0.26, 0.28, 0.30, 0.32]):
        mat_ln = "copper" if i_ln < 2 else "trim_black_matte"
        objs.append(make_tube_along_points(
            f"Underbody_FuelBrake_Line_{i_ln+1}",
            [(x_ln, 0.90, 0.205), (x_ln, -0.68, 0.201)],
            radius=0.0042, segments=6, samples=8, mat_name=mat_ln, col=col, parent=parent
        ))
    return objs


def build_chassis_and_suspension(root_parent):
    """Собирает полное шасси GM2900 (подрамник, McPherson, независимая многорычажная задняя подвеска, бак 60 л, выхлоп)."""
    col = get_or_create_collection("05_Chassis_Suspension_GM2900")
    _build_floorpan_and_unibody(col, root_parent)
    _build_front_subframe_mcpherson_steering(col, root_parent)
    _build_rear_multilink_gm2900_fuel_exhaust(col, root_parent)
