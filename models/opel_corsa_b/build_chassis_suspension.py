# -*- coding: utf-8 -*-
"""
Силовое шасси и ходовая часть платформы GM4200 (Opel Corsa B, 1997 Facelift · 1.5 TD):
- Штампованное днище кузова строго по BS.eval_floorpan_z (Solidify offset=-1, 0 оверлапов!)
  с компактной нишей 14" запаски строго внутри контура заднего бампера (Y=-1.430, R=0.255 — 0 клиппинга!);
- Продольные лонжероны, краш-боксы, усилители бамперов, телевизор радиатора, моторный щит и 4 подкрылка;
- Фирменная передняя подвеска Opel Corsa B (GM4200): стойки McPherson + поперечные рычаги +
  ПРОДОЛЬНЫЕ РЕАКТИВНЫЕ ТЯГИ-РАСТЯЖКИ (Tension Struts) к передней балке + стабилизатор + рулевая рейка;
- Задняя полузависимая торсионная балка с раздельными пружинами и наклонными амортизаторами;
- Топливный бак 46 л под задним диваном с заливной горловиной к правому лючку;
- Непрерывная выхлопная система 1.5 TD с катализатором, резонатором и компактным задним глушителем
  строго внутри контура заднего бампера (0 клиппинга!).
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
    """Винтовая пружина подвески строго от p_bot до p_top."""
    v0, v1 = Vector(p_bot), Vector(p_top)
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
        pts.append(v0 + z_dir * (length * t) + x_dir * (r_cur * math.cos(ang)) + y_dir * (r_cur * math.sin(ang)))
    return make_tube_along_points(name, pts, radius=wire_r, segments=8, samples=n_pts,
                                  mat_name=mat_name, col=col, parent=parent)


def _build_floorpan_and_unibody(col, parent):
    """Штампованное днище GM4200, компактная ниша 14" запаски, лонжероны, стаканы McPherson и подкрылки."""
    objs = []

    # 1. Штампованное днище (Y=-1.70..+0.74) с круглым вырезом под нишу 14" запаски (центр Y=-1.430, R=0.258!)
    nx, ny = 28, 34
    bm = bmesh.new()
    verts = [[None] * nx for _ in range(ny)]
    for iy in range(ny):
        y = -1.70 + (0.74 - (-1.70)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.060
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
            if math.hypot(cx, cy + 1.430) < 0.258:
                continue
            bm.faces.new((v00, v01, v11, v10))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fl_o = create_mesh_object("Underbody_Floorpan_GM4200", bm, mat_name="underbody_coating",
                              col=col, parent=parent, smooth=True, edge_split_deg=50.0)
    add_solidify(fl_o, thickness=0.013, offset=-1.0)
    objs.append(fl_o)

    # 2. Компактная штампованная стальная ниша 14" запаски Corsa B (Y=-1.430, R=0.255 -> задний край -1.685,
    #    более 15 см запаса до скорлупы заднего бампера — 0 клиппинга гарантировано!)
    y_w = -1.430
    g_well = []
    n_ang = 36
    for rad, z_p in [(0.02, 0.168), (0.232, 0.168), (0.252, 0.186), (0.255, 0.328), (0.282, 0.330)]:
        g_well.append([Vector((rad * math.cos(2.0 * math.pi * k / n_ang),
                               y_w + rad * math.sin(2.0 * math.pi * k / n_ang), z_p))
                       for k in range(n_ang)])
    well_o = create_mesh_object("Underbody_SpareWheel_Well", build_grid_bmesh(g_well, closed_v=True),
                                mat_name="underbody_coating", col=col, parent=parent,
                                smooth=True, edge_split_deg=45.0)
    add_solidify(well_o, thickness=0.010, offset=-1.0)
    objs.append(well_o)

    # 3. Продольные силовые лонжероны кузова GM4200
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_Longitudinal_Rail_{tag}", size=(0.070, 0.94, 0.094),
                             location=(side * 0.425, 1.20, 0.425), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Front_CrashBox_{tag}", size=(0.060, 0.064, 0.074),
                             location=(side * 0.420, 1.668, 0.415), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_box(f"Floor_Longitudinal_Rail_{tag}", size=(0.066, 1.56, 0.050),
                             location=(side * 0.420, -0.02, 0.188), bevel=0.006,
                             mat_name="underbody_coating", col=col, parent=parent))
        rail_r_pts = [
            (side * 0.420, -0.78, 0.200),
            (side * 0.440, -1.04, 0.328),
            (side * 0.440, -1.34, 0.365),
            (side * 0.440, -1.68, 0.348),
        ]
        objs.append(make_tube_along_points(f"Rear_Longitudinal_Rail_{tag}", rail_r_pts,
                                           radius=0.032, segments=8, samples=14,
                                           mat_name="underbody_coating", col=col, parent=parent))

        # Стакан передней стойки McPherson + брызговик (строго ниже покатого капота Corsa B!)
        objs.append(make_cylinder(f"Front_Strut_Tower_{tag}", radius=0.084, depth=0.215, segments=28,
                                  axis="Z", location=(side * 0.545, S.Y_FRONT_AXLE, 0.612), bevel=0.011,
                                  mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Strut_TopCap_{tag}", radius=0.030, depth=0.014, segments=20,
                                  axis="Z", location=(side * 0.545, S.Y_FRONT_AXLE, 0.724), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"Front_Inner_Apron_{tag}", size=(0.040, 0.74, 0.175),
                             location=(side * 0.598, 1.16, 0.558), rotation=(-0.15, 0.0, 0.0), bevel=0.006,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Front_Strut_Gusset_{tag}", size=(0.130, 0.14, 0.175),
                             location=(side * 0.480, S.Y_FRONT_AXLE, 0.510), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))

    # 4. Усилители бамперов (СТРОГО ВНУТРИ скорлупы бамперов!) и рамка радиатора GM4200
    objs.append(make_box("Front_Bumper_CrashBeam", size=(0.90, 0.044, 0.074),
                         location=(0.0, 1.698, 0.415), bevel=0.007,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Rear_Bumper_CrashBeam", size=(0.90, 0.042, 0.072),
                         location=(0.0, -1.718, 0.375), bevel=0.007,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_TopBar", size=(1.00, 0.068, 0.032),
                         location=(0.0, 1.648, 0.606), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_BotBar", size=(0.96, 0.062, 0.032),
                         location=(0.0, 1.630, 0.242), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_Core_Side_{tag}", size=(0.046, 0.070, 0.37),
                             location=(side * 0.480, 1.640, 0.425), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Hood_Latch_Catch_Core", size=(0.080, 0.044, 0.048),
                         location=(0.0, 1.660, 0.594), bevel=0.004,
                         mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Hood_PropRod_Stowed", radius=0.0048, depth=0.44, segments=10,
                              axis="X", location=(0.19, 1.648, 0.625),
                              mat_name="chassis_black", col=col, parent=parent))
    for xc_p, ptag in [(0.05, "L"), (0.32, "R")]:
        objs.append(make_box(f"Hood_PropRod_Clip_{ptag}", size=(0.018, 0.024, 0.020),
                             location=(xc_p, 1.648, 0.622), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=parent))

    # 5. Моторный щит (Firewall, Y=0.720) + тепловой экран
    objs.append(make_box("Firewall_Main_Bulkhead", size=(1.28, 0.040, 0.55),
                         location=(0.0, 0.720, 0.555), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Firewall_Exhaust_HeatShield", size=(0.46, 0.012, 0.30),
                         location=(0.10, 0.748, 0.490), bevel=0.003,
                         mat_name="heat_shield", col=col, parent=parent))

    # 6. Четыре формованных подкрылка в арках GM4200
    for is_f, y_ax, r_a, ptag in [(True, S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "F"),
                                  (False, S.Y_REAR_AXLE, S.ARCH_RADIUS_R, "R")]:
        for side, stag in [(-1, "L"), (1, "R")]:
            g_lin = []
            for x_in in [0.012, 0.100, 0.188, 0.215]:
                row = []
                for ia in range(22):
                    ang = math.radians(-12.0 + 204.0 * ia / 21.0)
                    y_l = y_ax - (r_a - 0.006) * math.cos(ang)
                    z_l = max(0.195, S.TIRE_RADIUS + (r_a - 0.006) * math.sin(ang))
                    x_b = BS.eval_body_side_x(y_l, min(z_l, BS.eval_z_belt(y_l)), include_wheel_flare=True) - x_in
                    row.append(Vector((side * x_b, y_l, z_l)))
                g_lin.append(row)
            objs.append(create_mesh_object(f"Wheel_Arch_Liner_{ptag}{stag}", build_grid_bmesh(g_lin),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
    return objs


def _build_front_gm4200_mcpherson_tension_struts(col, parent):
    """
    Аутентичная передняя подвеска платформы GM4200 (Opel Corsa B):
    - поперечные нижние рычаги + ФИРМЕННЫЕ ПРОДОЛЬНЫЕ ТЯГИ-РАСТЯЖКИ (Tension Struts)
      от шаровых опор вперёд к передней поперечине в резиновых сайлентблоках!;
    - стойки McPherson с пружинами, стабилизатор поперечной устойчивости;
    - рулевая рейка (на моторном щите/подрамнике) и 3 опоры силового агрегата 1.5 TD + F15!
    """
    objs = []
    yf = S.Y_FRONT_AXLE  # +1.1375

    # Передняя поперечина GM4200 (к ней крепятся фирменные продольные тяги-растяжки и стабилизатор!)
    objs.append(make_box("GM4200_Front_TieBar_Crossmember", size=(0.86, 0.068, 0.044),
                         location=(0.0, 1.535, 0.216), bevel=0.007,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("GM4200_Rear_Subframe_CrossBeam", size=(0.86, 0.115, 0.042),
                         location=(0.0, 0.960, 0.208), bevel=0.007,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"GM4200_Subframe_SideStrut_{tag}", size=(0.072, 0.62, 0.040),
                             location=(side * 0.385, 1.245, 0.212), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=parent))
        for ym, mtag in [(0.96, "Rear"), (1.53, "Front")]:
            objs.append(make_cylinder(f"Subframe_MountPost_{mtag}_{tag}", radius=0.022, depth=0.205,
                                      segments=14, axis="Z", location=(side * 0.410, ym, 0.312),
                                      mat_name="chassis_black", col=col, parent=parent))

    # Три опоры поперечного силового агрегата Isuzu X15DT + Opel F15
    objs.append(make_cylinder("Engine_Mount_Right_Hydro", radius=0.040, depth=0.068, segments=20,
                              axis="Z", location=(0.415, S.Y_ENG_CENTER, 0.500), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Engine_Mount_Right_Bracket", size=(0.185, 0.072, 0.050),
                         location=(0.340, S.Y_ENG_CENTER, 0.510), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Gearbox_Mount_Left_Hydro", radius=0.038, depth=0.064, segments=20,
                              axis="Z", location=(-0.415, S.Y_ENG_CENTER - 0.035, 0.495), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Gearbox_Mount_Left_Bracket", size=(0.185, 0.074, 0.048),
                         location=(-0.340, S.Y_ENG_CENTER - 0.035, 0.490), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Rear_Torque_Mount_Arm", size=(0.052, 0.240, 0.036),
                         location=(-0.075, 1.075, 0.222), rotation=(0.0, 0.0, 0.16), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Rear_Torque_Mount_Bushing", radius=0.028, depth=0.042, segments=16,
                              axis="Z", location=(-0.055, 0.960, 0.218),
                              mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_box("Rear_Torque_Mount_Clevis", size=(0.058, 0.062, 0.058),
                         location=(-0.105, 1.195, 0.238), bevel=0.005,
                         mat_name="cast_aluminum", col=col, parent=parent))

    # Рулевая рейка Opel Corsa B + рулевые тяги + карданчик
    objs.append(make_cylinder("Steering_Rack_Housing", radius=0.022, depth=0.64, segments=18,
                              axis="X", location=(0.0, 0.965, 0.268), mat_name="cast_aluminum",
                              col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Steering_Rack_Clamp_{tag}", size=(0.040, 0.046, 0.062),
                             location=(side * 0.23, 0.965, 0.240), bevel=0.004,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Steering_Rack_Boot_{tag}", radius=0.022, depth=0.125, segments=14,
                                  axis="X", location=(side * 0.375, 0.965, 0.268),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(side * 0.42, 0.965, 0.268), (side * 0.595, yf - 0.095, 0.272)],
            radius=0.0085, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent
        ))
        objs.append(make_cylinder(f"Steering_TieRodEnd_{tag}", radius=0.015, depth=0.034, segments=12,
                                  axis="Z", location=(side * 0.595, yf - 0.095, 0.272),
                                  mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Steering_Pinion_Valve", radius=0.024, depth=0.088, segments=16,
                              axis="Z", location=(-0.285, 0.955, 0.304), rotation=(0.45, 0.0, 0.0),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Steering_Intermediate_Shaft",
        [(-0.285, 0.940, 0.332), (-0.305, 0.720, 0.530)],
        radius=0.010, segments=10, samples=8, mat_name="forged_steel", col=col, parent=parent
    ))

    # Передняя подвеска McPherson GM4200: ПОПЕРЕЧНЫЙ РЫЧАГ + ФИРМЕННАЯ ПРОДОЛЬНАЯ ТЯГА-РАСТЯЖКА (L/R)!
    for side, tag in [(-1, "L"), (1, "R")]:
        # 1. Поперечный нижний рычаг (Track Control Arm) от балки к шаровой опоре
        objs.append(make_tube_along_points(
            f"Front_Transverse_ControlArm_{tag}",
            [(side * 0.365, yf - 0.020, 0.214), (side * 0.598, yf, 0.216)],
            radius=0.017, segments=12, samples=6, mat_name="chassis_black", col=col, parent=parent
        ))
        objs.append(make_cylinder(f"Front_ControlArm_InnerBushing_{tag}", radius=0.024, depth=0.054,
                                  segments=16, axis="Y", location=(side * 0.365, yf - 0.020, 0.214),
                                  mat_name="rubber_black", col=col, parent=parent))
        # 2. ФИРМЕННАЯ ПРОДОЛЬНАЯ РЕАКТИВНАЯ ТЯГА-РАСТЯЖКА CORSA B (Tension Strut: от поперечного рычага вперёд к балке Y=1.535!)
        objs.append(make_tube_along_points(
            f"Front_GM4200_TensionStrut_{tag}",
            [(side * 0.575, yf + 0.008, 0.216), (side * 0.495, 1.350, 0.216), (side * 0.405, 1.545, 0.218)],
            radius=0.0125, segments=12, samples=10, mat_name="forged_steel", col=col, parent=parent
        ))
        objs.append(make_cylinder(f"Front_TensionStrut_FrontMount_{tag}", radius=0.026, depth=0.048,
                                  segments=16, axis="Y", location=(side * 0.405, 1.545, 0.218),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"Front_TensionStrut_Bracket_{tag}", size=(0.068, 0.070, 0.056),
                             location=(side * 0.405, 1.540, 0.222), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=parent))

        # Шаровая опора + поворотный кулак + ступица
        objs.append(make_cylinder(f"Front_BallJoint_{tag}", radius=0.019, depth=0.042, segments=14,
                                  axis="Z", location=(side * 0.598, yf, 0.230),
                                  mat_name="forged_steel", col=col, parent=parent))
        objs.append(make_box(f"Front_Steering_Knuckle_{tag}", size=(0.064, 0.125, 0.160),
                             location=(side * 0.608, yf - 0.012, 0.296), bevel=0.009,
                             mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Wheel_HubBearing_{tag}", radius=0.044, depth=0.064, segments=22,
                                  axis="X", location=(side * 0.638, yf, S.TIRE_RADIUS),
                                  mat_name="machined_steel", col=col, parent=parent))

        # Стойка McPherson с пружиной
        p_st_bot = Vector((side * 0.590, yf, 0.340))
        p_st_mid = Vector((side * 0.568, yf, 0.535))
        p_st_top = Vector((side * 0.545, yf, 0.715))
        objs.append(make_tube_along_points(f"Front_McPherson_DamperTube_{tag}", [p_st_bot, p_st_mid],
                                           radius=0.023, segments=16, samples=6,
                                           mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_tube_along_points(f"Front_McPherson_PistonRod_{tag}", [p_st_mid, p_st_top],
                                           radius=0.010, segments=12, samples=6,
                                           mat_name="chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Spring_LowerPerch_{tag}", radius=0.060, depth=0.013, segments=20,
                                  axis="Z", location=p_st_bot + Vector((-side * 0.006, 0.0, 0.102)),
                                  mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Spring_UpperMount_{tag}", radius=0.058, depth=0.020, segments=20,
                                  axis="Z", location=p_st_top - Vector((0.0, 0.0, 0.016)),
                                  mat_name="rubber_black", col=col, parent=parent))
        _make_coil_spring(f"Front_CoilSpring_{tag}",
                          p_st_bot + Vector((-side * 0.006, 0.0, 0.108)),
                          p_st_top - Vector((0.0, 0.0, 0.022)),
                          radius=0.054, wire_r=0.0064, turns=6.0,
                          mat_name="chassis_black", col=col, parent=parent)

    # Передний стабилизатор поперечной устойчивости (крепится к поперечине и продольным тягам!)
    sway_pts = [
        (-0.505, 1.320, 0.242), (-0.365, 1.495, 0.244), (-0.160, 1.515, 0.244),
        ( 0.000, 1.515, 0.244), ( 0.160, 1.515, 0.244), ( 0.365, 1.495, 0.244),
        ( 0.505, 1.320, 0.242),
    ]
    objs.append(make_tube_along_points("Front_SwayBar_GM4200", sway_pts, radius=0.0105, segments=10,
                                       samples=24, mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_SwayBar_Clamp_{tag}", size=(0.034, 0.042, 0.044),
                             location=(side * 0.31, 1.515, 0.232), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(side * 0.505, 1.320, 0.242), (side * 0.500, 1.325, 0.216)],
            radius=0.007, segments=8, samples=4, mat_name="machined_steel", col=col, parent=parent
        ))
    return objs


def _build_rear_torsion_beam_fuel_exhaust(col, parent):
    """Задняя торсионная балка GM4200, топливный бак 46 л и непрерывный выхлоп 1.5 TD (0 клиппинга с бампером!)."""
    objs = []
    yr = S.Y_REAR_AXLE  # -1.3055

    # 1. Задняя полузависимая торсионная балка Opel Corsa B (раздельные бочкообразные пружины + наклонные амортизаторы!)
    objs.append(make_box("Rear_TorsionBeam_CrossTube", size=(1.08, 0.068, 0.056),
                         location=(0.0, yr + 0.125, 0.270), bevel=0.009,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        arm_pts = [
            (side * 0.530, yr + 0.305, 0.262),
            (side * 0.535, yr + 0.125, 0.270),
            (side * 0.595, yr,         S.TIRE_RADIUS),
        ]
        objs.append(make_tube_along_points(f"Rear_TrailingArm_{tag}", arm_pts, radius=0.029,
                                           segments=10, samples=12, mat_name="chassis_black",
                                           col=col, parent=parent))
        objs.append(make_box(f"Rear_Beam_BodyBracket_{tag}", size=(0.088, 0.102, 0.088),
                             location=(side * 0.530, yr + 0.305, 0.290), bevel=0.007,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_Beam_Bushing_{tag}", radius=0.029, depth=0.082, segments=16,
                                  axis="X", location=(side * 0.530, yr + 0.305, 0.262),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_StubAxle_Hub_{tag}", radius=0.040, depth=0.092, segments=20,
                                  axis="X", location=(side * 0.630, yr, S.TIRE_RADIUS),
                                  mat_name="forged_steel", col=col, parent=parent))

        # Раздельные задняя пружина (чуть впереди оси) и амортизатор (у ступицы — фирменная схема GM4200!)
        objs.append(make_cylinder(f"Rear_Spring_LowerPerch_{tag}", radius=0.050, depth=0.015, segments=18,
                                  axis="Z", location=(side * 0.510, yr + 0.065, 0.296),
                                  mat_name="chassis_black", col=col, parent=parent))
        _make_coil_spring(f"Rear_CoilSpring_{tag}",
                          (side * 0.510, yr + 0.065, 0.302), (side * 0.495, yr + 0.065, 0.485),
                          radius=0.048, wire_r=0.0062, turns=5.5,
                          mat_name="chassis_black", col=col, parent=parent)
        objs.append(make_cylinder(f"Rear_Spring_UpperCup_{tag}", radius=0.050, depth=0.016, segments=18,
                                  axis="Z", location=(side * 0.495, yr + 0.065, 0.492),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Rear_Shock_Body_{tag}",
            [(side * 0.575, yr - 0.030, 0.275), (side * 0.555, yr - 0.030, 0.468)],
            radius=0.019, segments=14, samples=6, mat_name="chassis_black", col=col, parent=parent
        ))
        objs.append(make_tube_along_points(
            f"Rear_Shock_Rod_{tag}",
            [(side * 0.555, yr - 0.030, 0.468), (side * 0.535, yr - 0.030, 0.610)],
            radius=0.0085, segments=10, samples=5, mat_name="chrome", col=col, parent=parent
        ))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.070, 0.078, 0.034),
                             location=(side * 0.535, yr - 0.030, 0.618), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=parent))

    # 2. Топливный бак 46 л (HDPE) под задним диваном + хомуты + заливная горловина к правому лючку
    objs.append(make_box("Fuel_Tank_46L_HDPE", size=(0.84, 0.37, 0.134),
                         location=(0.04, -0.94, 0.250), bevel=0.026,
                         mat_name="fuel_tank_hdpe", col=col, parent=parent))
    for x_st, stag in [(-0.23, "L"), (0.27, "R")]:
        objs.append(make_tube_along_points(
            f"Fuel_Tank_Strap_{stag}",
            [(x_st, -0.74, 0.292), (x_st, -0.76, 0.182), (x_st, -1.12, 0.182), (x_st, -1.14, 0.320)],
            radius=0.0065, segments=6, samples=12, mat_name="chassis_black", col=col, parent=parent
        ))
    objs.append(make_tube_along_points(
        "Fuel_Filler_Neck_Pipe",
        [(0.41, -0.98, 0.268), (0.53, -1.18, 0.368), (0.59, -1.39, 0.545), (0.70, -1.47, 0.725)],
        radius=0.020, segments=12, samples=16, mat_name="fuel_tank_hdpe", col=col, parent=parent
    ))

    # 3. Непрерывная выхлопная система 1.5 TD (от даунпайпа турбины IHI RHF3 через тоннель к заднему глушителю!)
    exh_pts = [
        ( 0.135,  1.38, 0.425),  # стык с даунпайпом спереди турбины IHI RHF3 (Isuzu X15DT!)
        ( 0.125,  1.32, 0.200),  # чисто огибает поддон 1.5 TD снизу без клиппинга!
        ( 0.045,  0.86, 0.206),
        ( 0.000,  0.54, 0.214),
        ( 0.000,  0.00, 0.216),
        ( 0.000, -0.68, 0.216),
        (-0.140, -0.98, 0.228),
        (-0.245, -1.16, 0.308),
        (-0.345, -1.38, 0.252),
        (-0.375, -1.46, 0.244),
    ]
    objs.append(make_tube_along_points("Exhaust_Main_Pipe_15TD", exh_pts, radius=0.022, segments=14,
                                       samples=44, mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_FlexPipe", radius=0.032, depth=0.13, segments=16,
                              axis="Y", location=(0.030, 0.76, 0.215),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CatalyticConverter", radius=0.050, depth=0.26, segments=20,
                              axis="Y", location=(0.0, 0.44, 0.218), bevel=0.012,
                              mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CenterResonator", radius=0.043, depth=0.31, segments=20,
                              axis="Y", location=(0.0, -0.34, 0.220), bevel=0.010,
                              mat_name="exhaust_steel", col=col, parent=parent))
    # Компактный задний глушитель СТРОГО ВНУТРИ контура заднего бампера (Y=-1.52, длина 0.23 -> зад -1.635!)
    objs.append(make_box("Exhaust_RearMuffler", size=(0.155, 0.23, 0.108),
                         location=(-0.375, -1.525, 0.246), bevel=0.022,
                         mat_name="exhaust_steel", col=col, parent=parent))
    for ym_h, htag in [(-1.44, "F"), (-1.60, "R")]:
        objs.append(make_tube_along_points(
            f"Exhaust_MufflerHanger_{htag}",
            [(-0.375, ym_h, 0.295), (-0.438, ym_h, 0.348)],
            radius=0.0055, segments=6, samples=4, mat_name="rubber_black", col=col, parent=parent
        ))
    # Аккуратная выхлопная труба Corsa B строго под нижней юбкой заднего бампера (фото 02 и 06!)
    objs.append(make_tube_along_points(
        "Exhaust_Tailpipe_15TD",
        [(-0.375, -1.62, 0.238), (-0.375, -1.735, 0.200), (-0.375, -1.785, 0.172)],
        radius=0.020, segments=14, samples=10, mat_name="exhaust_steel", col=col, parent=parent
    ))
    objs.append(make_box("Tunnel_Exhaust_HeatShield", size=(0.155, 1.24, 0.006),
                         location=(0.0, -0.04, 0.274), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))
    objs.append(make_box("RearMuffler_HeatShield", size=(0.185, 0.25, 0.006),
                         location=(-0.375, -1.525, 0.312), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))

    # 4. Магистрали тормозных и топливных трубок вдоль правого днища
    for i_ln, x_ln in enumerate([0.23, 0.25, 0.27, 0.29]):
        mat_ln = "copper" if i_ln < 2 else "trim_black_matte"
        objs.append(make_tube_along_points(
            f"Underbody_FuelBrake_Line_{i_ln+1}",
            [(x_ln, 0.70, 0.202), (x_ln, -0.76, 0.200)],
            radius=0.0040, segments=6, samples=8, mat_name=mat_ln, col=col, parent=parent
        ))
    return objs


def build_chassis_and_suspension(root_parent):
    """Собирает полное шасси GM4200, днище, McPherson с продольными тягами, торсионную балку, бак 46 л и выхлоп."""
    col = get_or_create_collection("05_Chassis_Suspension_GM4200")
    _build_floorpan_and_unibody(col, root_parent)
    _build_front_gm4200_mcpherson_tension_struts(col, root_parent)
    _build_rear_torsion_beam_fuel_exhaust(col, root_parent)
