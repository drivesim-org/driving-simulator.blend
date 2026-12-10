# -*- coding: utf-8 -*-
"""
Силовое шасси и ходовая часть платформы GM T-Platform (Opel Astra G Caravan, 1998, FWD):
- Штампованное днище кузова строго по BS.eval_floorpan_z с компактной нишей 15" запаски
  (Y=-1.620, R=0.325 — строго внутри контура заднего бампера -2.144, 0 клиппинга!);
- Продольные лонжероны, краш-боксы, усилители бамперов, телевизор радиатора, моторный щит и 4 подкрылка;
- Передний ЗАМКНУТЫЙ гидроформованный подрамник GM T-Platform на 4 опорах к кузову,
  рулевая рейка с ЭГУР (TRW), треугольные рычаги McPherson, стойки с пружинами и стабилизатор;
- Задняя полузависимая торсионная балка с раздельными пружинами и амортизаторами;
- Топливный бак 52 л под задним диваном с заливной горловиной к правому лючку;
- Непрерывный выхлоп 2.0 DTI 16V (даунпайп, гофра, катализатор, резонатор, теплоэкраны,
  задний глушитель слева с одинарной трубой строго внутри контура заднего бампера!).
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
    """Штампованное днище GM T-Platform с компактной нишей запаски, лонжеронами, стаканами и подкрылками."""
    objs = []

    # 1. Штампованное днище (Y=-2.00..+0.94) с круглым вырезом под нишу запаски (Y=-1.620, R=0.315)
    nx, ny = 28, 36
    bm = bmesh.new()
    verts = [[None] * nx for _ in range(ny)]
    for iy in range(ny):
        y = -2.00 + (0.94 - (-2.00)) * iy / (ny - 1)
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
    fl_o = create_mesh_object("Underbody_Floorpan_TPlatform", bm, mat_name="underbody_coating",
                              col=col, parent=parent, smooth=True, edge_split_deg=50.0)
    add_solidify(fl_o, thickness=0.014, offset=-1.0)
    objs.append(fl_o)

    # 2. Компактная штампованная стальная ниша 15" запаски (Y=-1.620, R=0.325 -> задний край -1.945 >> -2.144!)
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

    # 3. Продольные силовые лонжероны кузова от переднего до заднего бампера!
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_Longitudinal_Rail_{tag}", size=(0.076, 1.04, 0.102),
                             location=(side * 0.472, 1.42, 0.440), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Front_CrashBox_{tag}", size=(0.066, 0.072, 0.082),
                             location=(side * 0.465, 1.940, 0.432), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_box(f"Floor_Longitudinal_Rail_{tag}", size=(0.072, 1.68, 0.054),
                             location=(side * 0.465, 0.08, 0.192), bevel=0.006,
                             mat_name="underbody_coating", col=col, parent=parent))
        rail_r_pts = [
            (side * 0.465, -0.74, 0.208),
            (side * 0.485, -0.98, 0.338),
            (side * 0.485, -1.32, 0.388),
            (side * 0.485, -1.64, 0.352),
            (side * 0.485, -1.99, 0.362),
        ]
        objs.append(make_tube_along_points(f"Rear_Longitudinal_Rail_{tag}", rail_r_pts,
                                           radius=0.036, segments=8, samples=16,
                                           mat_name="underbody_coating", col=col, parent=parent))

        # Стакан передней стойки McPherson + брызговик (строго ниже покатого капота Astra G!)
        objs.append(make_cylinder(f"Front_Strut_Tower_{tag}", radius=0.092, depth=0.230, segments=28,
                                  axis="Z", location=(side * 0.602, S.Y_FRONT_AXLE, 0.652), bevel=0.012,
                                  mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Strut_TopCap_{tag}", radius=0.036, depth=0.016, segments=20,
                                  axis="Z", location=(side * 0.602, S.Y_FRONT_AXLE, 0.772), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"Front_Inner_Apron_{tag}", size=(0.044, 0.84, 0.190),
                             location=(side * 0.662, 1.36, 0.594), rotation=(-0.15, 0.0, 0.0), bevel=0.006,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Front_Strut_Gusset_{tag}", size=(0.142, 0.155, 0.195),
                             location=(side * 0.535, S.Y_FRONT_AXLE, 0.540), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))

    # 4. Усилители бамперов и «телевизор» радиатора (строго внутри бамперов с запасом >40 мм!)
    objs.append(make_box("Front_Bumper_CrashBeam", size=(1.02, 0.050, 0.084),
                         location=(0.0, 1.972, 0.432), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Rear_Bumper_CrashBeam", size=(1.18, 0.052, 0.084),
                         location=(0.0, -2.015, 0.392), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_TopBar", size=(1.14, 0.076, 0.036),
                         location=(0.0, 1.895, 0.652), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_BotBar", size=(1.08, 0.066, 0.034),
                         location=(0.0, 1.868, 0.246), bevel=0.005,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_Core_Side_{tag}", size=(0.052, 0.078, 0.415),
                             location=(side * 0.545, 1.882, 0.448), bevel=0.005,
                             mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Hood_Latch_Catch_Core", size=(0.090, 0.050, 0.056),
                         location=(0.0, 1.908, 0.640), bevel=0.004,
                         mat_name="machined_steel", col=col, parent=parent))

    # 5. Моторный щит (Firewall) + термозащита
    objs.append(make_box("Firewall_Main_Bulkhead", size=(1.38, 0.042, 0.575),
                         location=(0.0, 0.915, 0.580), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Firewall_Turbo_HeatShield", size=(0.55, 0.012, 0.33),
                         location=(0.12, 0.942, 0.515), bevel=0.003,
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
    Передний ЗАМКНУТЫЙ гидроформованный подрамник GM T-Platform (Opel Astra G),
    рулевая рейка с ЭГУР TRW, 3 опоры силового агрегата и подвеска McPherson!
    """
    objs = []

    # 1. ЗАМКНУТЫЙ ПЕРЕДНИЙ ПОДРАМНИК GM T-PLATFORM (замкнутая рамная конструкция Y=1.04..1.66!)
    objs.append(make_box("Front_Subframe_RearBeam", size=(0.92, 0.135, 0.044),
                         location=(0.0, 1.070, 0.212), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Front_Subframe_FrontBeam", size=(0.88, 0.088, 0.042),
                         location=(0.0, 1.630, 0.215), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_Subframe_SideRail_{tag}", size=(0.088, 0.62, 0.046),
                             location=(side * 0.405, 1.350, 0.214), bevel=0.008,
                             mat_name="chassis_black", col=col, parent=parent))
        # 4 силовые стойки крепления замкнутого подрамника к передним лонжеронам кузова!
        for ym, mtag in [(1.04, "Rear"), (1.62, "Front")]:
            objs.append(make_cylinder(f"Subframe_MountPost_{mtag}_{tag}", radius=0.024, depth=0.205,
                                      segments=14, axis="Z", location=(side * 0.455, ym, 0.316),
                                      mat_name="chassis_black", col=col, parent=parent))

    # 2. Опоры поперечного силового агрегата Opel 2.0 DTI + F23 (связывают ДВС и КПП с лонжеронами и подрамником!)
    objs.append(make_cylinder("Engine_Mount_Right_Hydro", radius=0.044, depth=0.072, segments=20,
                              axis="Z", location=(0.458, S.Y_ENG_CENTER, 0.525), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Engine_Mount_Right_Bracket", size=(0.200, 0.074, 0.054),
                         location=(0.372, S.Y_ENG_CENTER, 0.535), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Gearbox_Mount_Left_Hydro", radius=0.042, depth=0.068, segments=20,
                              axis="Z", location=(-0.458, 1.390, 0.520), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Gearbox_Mount_Left_Bracket", size=(0.195, 0.076, 0.050),
                         location=(-0.372, 1.390, 0.515), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    # Передняя и задняя реактивные подушки к замкнутому подрамнику Astra G!
    objs.append(make_box("Subframe_Engine_FrontMount", size=(0.074, 0.145, 0.065),
                         location=(0.060, 1.565, 0.252), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Subframe_Gearbox_RearMount", size=(0.064, 0.265, 0.042),
                         location=(-0.095, 1.225, 0.232), rotation=(0.0, 0.0, 0.18), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))

    # 3. Рулевая рейка с электрогидроусилителем TRW (ЭГУР — визитная карточка Astra G!)
    objs.append(make_cylinder("Steering_Rack_Housing", radius=0.024, depth=0.70, segments=18,
                              axis="X", location=(0.0, 1.145, 0.264), mat_name="cast_aluminum",
                              col=col, parent=parent))
    objs.append(make_cylinder("EHPS_TRW_PumpUnit", radius=0.044, depth=0.145, segments=18,
                              axis="Z", location=(0.245, 1.105, 0.345), bevel=0.006,
                              mat_name="trim_black_matte", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Steering_Rack_Clamp_{tag}", size=(0.042, 0.052, 0.062),
                             location=(side * 0.255, 1.145, 0.240), bevel=0.004,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Steering_Rack_Boot_{tag}", radius=0.025, depth=0.135, segments=14,
                                  axis="X", location=(side * 0.41, 1.145, 0.264),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(side * 0.46, 1.145, 0.264), (side * 0.642, 1.235, 0.272)],
            radius=0.009, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent
        ))
        objs.append(make_cylinder(f"Steering_TieRodEnd_{tag}", radius=0.016, depth=0.036, segments=12,
                                  axis="Z", location=(side * 0.642, 1.235, 0.272),
                                  mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Steering_Pinion_Valve", radius=0.026, depth=0.095, segments=16,
                              axis="Z", location=(-0.310, 1.135, 0.300), rotation=(0.45, 0.0, 0.0),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Steering_Intermediate_Shaft",
        [(-0.310, 1.120, 0.330), (-0.330, 0.905, 0.555)],
        radius=0.011, segments=10, samples=8, mat_name="forged_steel", col=col, parent=parent
    ))

    # 4. Передняя подвеска McPherson (L/R): L-рычаги, кулаки, стойки с пружинами!
    for side, tag in [(-1, "L"), (1, "R")]:
        bm_arm = bmesh.new()
        p_f = Vector((side * 0.380, 1.415, 0.214))
        p_r = Vector((side * 0.388, 1.070, 0.214))
        p_b = Vector((side * 0.642, S.Y_FRONT_AXLE, 0.220))
        p_m = Vector((side * 0.502, 1.275, 0.220))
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
                             location=(side * 0.652, S.Y_FRONT_AXLE - 0.015, 0.312), bevel=0.010,
                             mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Wheel_HubBearing_{tag}", radius=0.048, depth=0.068, segments=22,
                                  axis="X", location=(side * 0.684, S.Y_FRONT_AXLE, S.TIRE_RADIUS),
                                  mat_name="machined_steel", col=col, parent=parent))

        p_st_bot = Vector((side * 0.638, S.Y_FRONT_AXLE, 0.350))
        p_st_mid = Vector((side * 0.618, S.Y_FRONT_AXLE, 0.560))
        p_st_top = Vector((side * 0.602, S.Y_FRONT_AXLE, 0.764))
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

    # 5. Передний стабилизатор поперечной устойчивости + стойки («косточки»)
    sway_pts = [
        (-0.550, 1.300, 0.252), (-0.410, 1.235, 0.252), (-0.175, 1.215, 0.255),
        ( 0.000, 1.215, 0.255), ( 0.175, 1.215, 0.255), ( 0.410, 1.235, 0.252),
        ( 0.550, 1.300, 0.252),
    ]
    objs.append(make_tube_along_points("Front_SwayBar", sway_pts, radius=0.011, segments=10,
                                       samples=24, mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_SwayBar_Clamp_{tag}", size=(0.036, 0.044, 0.048),
                             location=(side * 0.365, 1.230, 0.238), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(side * 0.550, 1.300, 0.252), (side * 0.555, 1.300, 0.220)],
            radius=0.007, segments=8, samples=4, mat_name="machined_steel", col=col, parent=parent
        ))
    return objs


def _build_rear_torsion_beam_fuel_exhaust(col, parent):
    """
    Задняя полузависимая торсионная балка Opel Astra G, топливный бак 52 л и
    непрерывный выхлоп 2.0 DTI с задним глушителем слева строго внутри контура бампера!
    """
    objs = []

    # 1. ПОЛУЗАВИСИМАЯ ЗАДНЯЯ ТОРСИОННАЯ БАЛКА OPEL ASTRA G (Y_REAR_AXLE = -1.284)
    objs.append(make_box("Rear_TorsionBeam_CrossTube", size=(1.14, 0.070, 0.062),
                         location=(0.0, -1.145, 0.282), bevel=0.010,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        arm_pts = [
            (side * 0.575, -0.960, 0.272),
            (side * 0.580, -1.145, 0.282),
            (side * 0.628, S.Y_REAR_AXLE, S.TIRE_RADIUS),
        ]
        objs.append(make_tube_along_points(f"Rear_TrailingArm_{tag}", arm_pts, radius=0.032,
                                           segments=10, samples=12, mat_name="chassis_black",
                                           col=col, parent=parent))
        objs.append(make_box(f"Rear_Beam_BodyBracket_{tag}", size=(0.095, 0.108, 0.092),
                             location=(side * 0.575, -0.960, 0.302), bevel=0.008,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_Beam_Bushing_{tag}", radius=0.032, depth=0.086, segments=16,
                                  axis="X", location=(side * 0.575, -0.960, 0.272),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_StubAxle_Hub_{tag}", radius=0.044, depth=0.094, segments=20,
                                  axis="X", location=(side * 0.664, S.Y_REAR_AXLE, S.TIRE_RADIUS),
                                  mat_name="forged_steel", col=col, parent=parent))
        # Раздельная задняя пружина + телескопический амортизатор
        objs.append(make_cylinder(f"Rear_Spring_LowerCup_{tag}", radius=0.055, depth=0.016, segments=18,
                                  axis="Z", location=(side * 0.525, -1.255, 0.286),
                                  mat_name="chassis_black", col=col, parent=parent))
        _make_coil_spring(f"Rear_CoilSpring_{tag}",
                          (side * 0.525, -1.255, 0.292), (side * 0.520, -1.255, 0.490),
                          radius=0.051, wire_r=0.0062, turns=6.0,
                          mat_name="chassis_black", col=col, parent=parent)
        objs.append(make_cylinder(f"Rear_Spring_UpperCup_{tag}", radius=0.056, depth=0.022, segments=18,
                                  axis="Z", location=(side * 0.520, -1.255, 0.498),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Rear_Shock_Body_{tag}",
            [(side * 0.614, -1.318, 0.280), (side * 0.590, -1.318, 0.485)],
            radius=0.021, segments=14, samples=6, mat_name="chassis_black", col=col, parent=parent
        ))
        objs.append(make_tube_along_points(
            f"Rear_Shock_Rod_{tag}",
            [(side * 0.590, -1.318, 0.485), (side * 0.570, -1.318, 0.630)],
            radius=0.009, segments=10, samples=5, mat_name="chrome", col=col, parent=parent
        ))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.074, 0.084, 0.036),
                             location=(side * 0.570, -1.318, 0.638), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=parent))

    # 2. ТОПЛИВНЫЙ БАК 52 Л (HDPE) под задним диваном + 2 хомута + заливная труба в правый лючок (Y=-1.62)!
    objs.append(make_box("Fuel_Tank_52L_HDPE", size=(0.90, 0.38, 0.138),
                         location=(0.04, -0.89, 0.258), bevel=0.026,
                         mat_name="fuel_tank_hdpe", col=col, parent=parent))
    for x_st, stag in [(-0.25, "L"), (0.29, "R")]:
        objs.append(make_tube_along_points(
            f"Fuel_Tank_Strap_{stag}",
            [(x_st, -0.68, 0.305), (x_st, -0.70, 0.188), (x_st, -1.08, 0.188), (x_st, -1.10, 0.332)],
            radius=0.007, segments=6, samples=12, mat_name="chassis_black", col=col, parent=parent
        ))
    objs.append(make_tube_along_points(
        "Fuel_Filler_Neck_Pipe",
        [(0.44, -0.94, 0.275), (0.56, -1.14, 0.375), (0.63, -1.42, 0.555), (0.75, -1.62, 0.770)],
        radius=0.022, segments=12, samples=16, mat_name="fuel_tank_hdpe", col=col, parent=parent
    ))

    # 3. НЕПРЕРЫВНЫЙ ВЫХЛОП OPEL 2.0 DTI 16V (катализатор + резонатор + задний глушитель слева СТРОГО ВНУТРИ бампера!)
    exh_pts = [
        ( 0.14,  1.15, 0.495),  # выход из горячей улитки турбокомпрессора Garrett
        ( 0.12,  1.07, 0.335),  # даунпайп
        ( 0.04,  0.94, 0.222),  # гофра
        ( 0.00,  0.70, 0.218),  # катализатор
        ( 0.00,  0.08, 0.222),  # центральный тоннель
        ( 0.00, -0.62, 0.222),  # резонатор
        (-0.14, -0.92, 0.232),  # обход бака 52 л слева
        (-0.24, -1.14, 0.316),  # чистый проход над торсионной балкой (0.282) и под полом (0.340)
        (-0.36, -1.44, 0.262),  # спуск к заднему глушителю
        (-0.42, -1.70, 0.248),  # вход в задний глушитель слева от ниши запаски (R=0.325)
    ]
    objs.append(make_tube_along_points("Exhaust_Main_Pipe_20DTI", exh_pts, radius=0.026, segments=14,
                                       samples=42, mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_FlexPipe", radius=0.036, depth=0.14, segments=16,
                              axis="Y", location=(0.03, 0.88, 0.221),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CatalyticConverter", radius=0.056, depth=0.30, segments=20,
                              axis="Y", location=(0.0, 0.54, 0.224), bevel=0.014,
                              mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CenterResonator", radius=0.048, depth=0.36, segments=20,
                              axis="Y", location=(0.0, -0.28, 0.225), bevel=0.012,
                              mat_name="exhaust_steel", col=col, parent=parent))
    # Задний глушитель слева (X=-0.43, Y=-1.80 -> от -1.62 до -1.98, 100% внутри бампера -2.144!)
    objs.append(make_box("Exhaust_RearMuffler", size=(0.18, 0.36, 0.125),
                         location=(-0.43, -1.80, 0.252), bevel=0.026,
                         mat_name="exhaust_steel", col=col, parent=parent))
    for ym_h, htag in [(-1.66, "F"), (-1.94, "R")]:
        objs.append(make_tube_along_points(
            f"Exhaust_MufflerHanger_{htag}",
            [(-0.43, ym_h, 0.308), (-0.485, ym_h, 0.356)],
            radius=0.006, segments=6, samples=4, mat_name="rubber_black", col=col, parent=parent
        ))
    # Аккуратная одинарная выхлопная труба Opel 2.0 DTI слева (строго внутри/под контуром бампера, фото 03!)
    objs.append(make_tube_along_points(
        "Exhaust_Tailpipe_OpelDTI",
        [(-0.43, -1.96, 0.246), (-0.43, -2.035, 0.228), (-0.43, -2.065, 0.195)],
        radius=0.024, segments=14, samples=10, mat_name="exhaust_steel", col=col, parent=parent
    ))
    # Алюминиевые теплоэкраны
    objs.append(make_box("Tunnel_Exhaust_HeatShield", size=(0.18, 1.38, 0.006),
                         location=(0.0, 0.02, 0.282), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))
    objs.append(make_box("RearMuffler_HeatShield", size=(0.22, 0.38, 0.006),
                         location=(-0.43, -1.80, 0.332), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))

    # 4. Магистрали тормозных и топливных трубок вдоль правого днища
    for i_ln, x_ln in enumerate([0.26, 0.28, 0.30, 0.32]):
        mat_ln = "copper" if i_ln < 2 else "trim_black_matte"
        objs.append(make_tube_along_points(
            f"Underbody_FuelBrake_Line_{i_ln+1}",
            [(x_ln, 0.88, 0.207), (x_ln, -0.68, 0.203)],
            radius=0.0042, segments=6, samples=8, mat_name=mat_ln, col=col, parent=parent
        ))
    return objs


def build_chassis_and_suspension(root_parent):
    """Собирает полное шасси GM T-Platform (замкнутый подрамник, McPherson, торсионная балка, бак 52 л, выхлоп)."""
    col = get_or_create_collection("05_Chassis_Suspension_TPlatform")
    _build_floorpan_and_unibody(col, root_parent)
    _build_front_subframe_mcpherson_steering(col, root_parent)
    _build_rear_torsion_beam_fuel_exhaust(col, root_parent)
