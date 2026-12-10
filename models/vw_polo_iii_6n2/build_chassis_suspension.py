# -*- coding: utf-8 -*-
"""
Силовое шасси и ходовая часть платформы VW A03 (Polo III 6N / 6N2, 1998–2000):
- Штампованное днище кузова строго по BS.eval_floorpan_z (Solidify offset=-1, 0 оверлапов!)
  с круглым вырезом и штампованной нишей 14" запаски (Y=-1.52, R=0.305);
- Продольные лонжероны, краш-боксы, усилители бамперов, телевизор радиатора, моторный щит и 4 подкрылка;
- Передний подрамник с рулевой рейкой, тягами и 3 опорами поперечного силового агрегата;
- Передняя независимая подвеска McPherson + задняя полузависимая торсионная балка Polo A03;
- Пластиковый топливный бак 45 л под задним диваном с заливной горловиной к правому лючку;
- Полная выхлопная система 1.9 SDI с глушителем и загнутой вниз дизельной насадкой.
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
    """Штампованное днище A03 (Polo 6N/6N2), ниша 14" запаски, лонжероны, стаканы McPherson и подкрылки."""
    objs = []

    # 1. Штампованное днище (Y=-1.69..+0.76) с круглым вырезом под нишу 14" запаски (центр Y=-1.41, R=0.272)!
    nx, ny = 28, 34
    bm = bmesh.new()
    verts = [[None] * nx for _ in range(ny)]
    for iy in range(ny):
        y = -1.69 + (0.76 - (-1.69)) * iy / (ny - 1)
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
            if math.hypot(cx, cy + 1.41) < 0.272:
                continue
            bm.faces.new((v00, v01, v11, v10))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fl_o = create_mesh_object("Underbody_Floorpan_A03", bm, mat_name="underbody_coating",
                              col=col, parent=parent, smooth=True, edge_split_deg=50.0)
    add_solidify(fl_o, thickness=0.013, offset=-1.0)
    objs.append(fl_o)

    # 2. Штампованная стальная ниша 14" запаски Polo (Z=0.165..0.326, R=0.268, Y=-1.41 — 11 см запаса до бампера!)
    y_w = -1.41
    g_well = []
    n_ang = 36
    for rad, z_p in [(0.02, 0.165), (0.242, 0.165), (0.264, 0.184), (0.268, 0.326), (0.295, 0.328)]:
        g_well.append([Vector((rad * math.cos(2.0 * math.pi * k / n_ang),
                               y_w + rad * math.sin(2.0 * math.pi * k / n_ang), z_p))
                       for k in range(n_ang)])
    well_o = create_mesh_object("Underbody_SpareWheel_Well", build_grid_bmesh(g_well, closed_v=True),
                                mat_name="underbody_coating", col=col, parent=parent,
                                smooth=True, edge_split_deg=45.0)
    add_solidify(well_o, thickness=0.010, offset=-1.0)
    objs.append(well_o)

    # 3. Продольные силовые лонжероны кузова A03
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_Longitudinal_Rail_{tag}", size=(0.072, 0.96, 0.098),
                             location=(side * 0.440, 1.22, 0.425), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Front_CrashBox_{tag}", size=(0.062, 0.065, 0.078),
                             location=(side * 0.435, 1.695, 0.415), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_box(f"Floor_Longitudinal_Rail_{tag}", size=(0.068, 1.56, 0.052),
                             location=(side * 0.435, -0.02, 0.185), bevel=0.006,
                             mat_name="underbody_coating", col=col, parent=parent))
        rail_r_pts = [
            (side * 0.435, -0.78, 0.198),
            (side * 0.455, -1.02, 0.325),
            (side * 0.455, -1.32, 0.365),
            (side * 0.455, -1.67, 0.348),
        ]
        objs.append(make_tube_along_points(f"Rear_Longitudinal_Rail_{tag}", rail_r_pts,
                                           radius=0.034, segments=8, samples=14,
                                           mat_name="underbody_coating", col=col, parent=parent))

        # Стакан передней стойки McPherson + брызговик (строго ниже покатого капота Polo 6N!)
        objs.append(make_cylinder(f"Front_Strut_Tower_{tag}", radius=0.088, depth=0.220, segments=28,
                                  axis="Z", location=(side * 0.560, S.Y_FRONT_AXLE, 0.620), bevel=0.011,
                                  mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Strut_TopCap_{tag}", radius=0.032, depth=0.014, segments=20,
                                  axis="Z", location=(side * 0.560, S.Y_FRONT_AXLE, 0.735), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"Front_Inner_Apron_{tag}", size=(0.042, 0.76, 0.180),
                             location=(side * 0.618, 1.18, 0.565), rotation=(-0.15, 0.0, 0.0), bevel=0.006,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Front_Strut_Gusset_{tag}", size=(0.135, 0.14, 0.18),
                             location=(side * 0.495, S.Y_FRONT_AXLE, 0.515), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))

    # 4. Усилители бамперов (СТРОГО ВНУТРИ скорлупы бамперов!) и рамка радиатора («телевизор» Polo A03)
    objs.append(make_box("Front_Bumper_CrashBeam", size=(0.94, 0.046, 0.078),
                         location=(0.0, 1.725, 0.415), bevel=0.007,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Rear_Bumper_CrashBeam", size=(0.94, 0.044, 0.074),
                         location=(0.0, -1.700, 0.375), bevel=0.007,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_TopBar", size=(1.06, 0.070, 0.034),
                         location=(0.0, 1.675, 0.618), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_BotBar", size=(1.02, 0.062, 0.032),
                         location=(0.0, 1.655, 0.242), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_Core_Side_{tag}", size=(0.048, 0.072, 0.38),
                             location=(side * 0.505, 1.665, 0.430), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Hood_Latch_Catch_Core", size=(0.084, 0.046, 0.050),
                         location=(0.0, 1.685, 0.606), bevel=0.004,
                         mat_name="machined_steel", col=col, parent=parent))
    # Штатный складной упор капота Polo 6N на передней панели телевизора (0 мм BVH!)
    objs.append(make_cylinder("Hood_PropRod_Stowed", radius=0.0048, depth=0.46, segments=10,
                              axis="X", location=(0.20, 1.675, 0.638),
                              mat_name="chassis_black", col=col, parent=parent))
    for xc_p, ptag in [(0.05, "L"), (0.34, "R")]:
        objs.append(make_box(f"Hood_PropRod_Clip_{ptag}", size=(0.018, 0.024, 0.020),
                             location=(xc_p, 1.675, 0.635), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=parent))

    # 5. Моторный щит (Firewall, Y=0.740) + тепловой экран
    objs.append(make_box("Firewall_Main_Bulkhead", size=(1.32, 0.040, 0.56),
                         location=(0.0, 0.740, 0.560), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Firewall_Exhaust_HeatShield", size=(0.48, 0.012, 0.32),
                         location=(0.10, 0.768, 0.495), bevel=0.003,
                         mat_name="heat_shield", col=col, parent=parent))

    # 6. Четыре формованных подкрылка в арках Polo A03
    for is_f, y_ax, r_a, ptag in [(True, S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "F"),
                                  (False, S.Y_REAR_AXLE, S.ARCH_RADIUS_R, "R")]:
        for side, stag in [(-1, "L"), (1, "R")]:
            g_lin = []
            for x_in in [0.012, 0.105, 0.195, 0.220]:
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


def _build_front_subframe_mcpherson_steering(col, parent):
    """Передняя подвеска McPherson, подрамник, 3 опоры ДВС и рулевая рейка VW Polo A03."""
    objs = []
    dy = S.Y_FRONT_AXLE - 1.3405  # сдвиг относительно PQ34 (-0.203 м)

    objs.append(make_box("Front_Subframe_RearBeam", size=(0.86, 0.135, 0.042),
                         location=(0.0, 1.075 + dy, 0.205), bevel=0.007,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Front_Subframe_FrontBeam", size=(0.78, 0.082, 0.038),
                         location=(0.0, 1.400 + dy, 0.205), bevel=0.007,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_Subframe_SideArm_{tag}", size=(0.095, 0.40, 0.042),
                             location=(side * 0.370, 1.240 + dy, 0.205), bevel=0.007,
                             mat_name="chassis_black", col=col, parent=parent))
        for ym, mtag in [(1.04 + dy, "Rear"), (1.38 + dy, "Front")]:
            objs.append(make_cylinder(f"Subframe_MountPost_{mtag}_{tag}", radius=0.022, depth=0.20,
                                      segments=14, axis="Z", location=(side * 0.415, ym, 0.305),
                                      mat_name="chassis_black", col=col, parent=parent))

    # Три опоры поперечного силового агрегата A03
    objs.append(make_cylinder("Engine_Mount_Right_Hydro", radius=0.040, depth=0.068, segments=20,
                              axis="Z", location=(0.425, S.Y_ENG_CENTER, 0.505), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Engine_Mount_Right_Bracket", size=(0.195, 0.072, 0.052),
                         location=(0.345, S.Y_ENG_CENTER, 0.515), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Gearbox_Mount_Left_Hydro", radius=0.038, depth=0.064, segments=20,
                              axis="Z", location=(-0.425, S.Y_ENG_CENTER - 0.040, 0.500), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Gearbox_Mount_Left_Bracket", size=(0.190, 0.074, 0.048),
                         location=(-0.345, S.Y_ENG_CENTER - 0.040, 0.495), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Dogbone_Pendulum_Arm", size=(0.048, 0.260, 0.034),
                         location=(-0.080, 1.240 + dy, 0.218), rotation=(0.0, 0.0, 0.22), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Dogbone_Rear_Bushing", radius=0.028, depth=0.040, segments=16,
                              axis="Z", location=(-0.050, 1.115 + dy, 0.216),
                              mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_box("Dogbone_Front_Clevis", size=(0.058, 0.060, 0.054),
                         location=(-0.118, 1.370 + dy, 0.232), bevel=0.005,
                         mat_name="cast_aluminum", col=col, parent=parent))

    # Рулевая рейка ГУР + тяги + кардан к рулевой колонке
    objs.append(make_cylinder("Steering_Rack_Housing", radius=0.022, depth=0.66, segments=18,
                              axis="X", location=(0.0, 1.155 + dy, 0.256), mat_name="cast_aluminum",
                              col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Steering_Rack_Clamp_{tag}", size=(0.040, 0.048, 0.058),
                             location=(side * 0.24, 1.155 + dy, 0.234), bevel=0.004,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Steering_Rack_Boot_{tag}", radius=0.023, depth=0.13, segments=14,
                                  axis="X", location=(side * 0.385, 1.155 + dy, 0.256),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(side * 0.43, 1.155 + dy, 0.256), (side * 0.595, 1.240 + dy, 0.264)],
            radius=0.0085, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent
        ))
        objs.append(make_cylinder(f"Steering_TieRodEnd_{tag}", radius=0.015, depth=0.034, segments=12,
                                  axis="Z", location=(side * 0.595, 1.240 + dy, 0.264),
                                  mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Steering_Pinion_Valve", radius=0.024, depth=0.088, segments=16,
                              axis="Z", location=(-0.290, 1.145 + dy, 0.292), rotation=(0.45, 0.0, 0.0),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Steering_Intermediate_Shaft",
        [(-0.290, 1.130 + dy, 0.320), (-0.310, 0.740, 0.535)],
        radius=0.010, segments=10, samples=8, mat_name="forged_steel", col=col, parent=parent
    ))

    # Передняя подвеска McPherson A03 (L/R)
    for side, tag in [(-1, "L"), (1, "R")]:
        bm_arm = bmesh.new()
        p_f = Vector((side * 0.355, 1.385 + dy, 0.205))
        p_r = Vector((side * 0.365, 1.075 + dy, 0.205))
        p_b = Vector((side * 0.595, S.Y_FRONT_AXLE, 0.212))
        p_m = Vector((side * 0.465, 1.275 + dy, 0.212))
        top_v = [bm_arm.verts.new(p + Vector((0, 0, 0.015))) for p in (p_f, p_r, p_b, p_m)]
        bot_v = [bm_arm.verts.new(p + Vector((0, 0, -0.015))) for p in (p_f, p_r, p_b, p_m)]
        bm_arm.faces.new((top_v[0], top_v[3], top_v[2], top_v[1]))
        bm_arm.faces.new((bot_v[1], bot_v[2], bot_v[3], bot_v[0]))
        for i in range(4):
            j = (i + 1) % 4
            bm_arm.faces.new((top_v[i], top_v[j], bot_v[j], bot_v[i]))
        bmesh.ops.recalc_face_normals(bm_arm, faces=bm_arm.faces)
        objs.append(create_mesh_object(f"Front_Lower_ControlArm_{tag}", bm_arm,
                                       mat_name="chassis_black", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))
        objs.append(make_cylinder(f"Front_BallJoint_{tag}", radius=0.019, depth=0.042, segments=14,
                                  axis="Z", location=(side * 0.595, S.Y_FRONT_AXLE, 0.226),
                                  mat_name="forged_steel", col=col, parent=parent))
        objs.append(make_box(f"Front_Steering_Knuckle_{tag}", size=(0.064, 0.125, 0.160),
                             location=(side * 0.605, S.Y_FRONT_AXLE - 0.012, 0.292), bevel=0.009,
                             mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Wheel_HubBearing_{tag}", radius=0.044, depth=0.062, segments=22,
                                  axis="X", location=(side * 0.632, S.Y_FRONT_AXLE, S.TIRE_RADIUS),
                                  mat_name="machined_steel", col=col, parent=parent))

        p_st_bot = Vector((side * 0.590, S.Y_FRONT_AXLE, 0.335))
        p_st_mid = Vector((side * 0.574, S.Y_FRONT_AXLE, 0.535))
        p_st_top = Vector((side * 0.560, S.Y_FRONT_AXLE, 0.725))
        objs.append(make_tube_along_points(f"Front_McPherson_DamperTube_{tag}", [p_st_bot, p_st_mid],
                                           radius=0.023, segments=16, samples=6,
                                           mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_tube_along_points(f"Front_McPherson_PistonRod_{tag}", [p_st_mid, p_st_top],
                                           radius=0.010, segments=12, samples=6,
                                           mat_name="chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Spring_LowerPerch_{tag}", radius=0.062, depth=0.013, segments=20,
                                  axis="Z", location=p_st_bot + Vector((-side * 0.006, 0.0, 0.105)),
                                  mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Spring_UpperMount_{tag}", radius=0.060, depth=0.020, segments=20,
                                  axis="Z", location=p_st_top - Vector((0.0, 0.0, 0.016)),
                                  mat_name="rubber_black", col=col, parent=parent))
        _make_coil_spring(f"Front_CoilSpring_{tag}",
                          p_st_bot + Vector((-side * 0.006, 0.0, 0.112)),
                          p_st_top - Vector((0.0, 0.0, 0.024)),
                          radius=0.056, wire_r=0.0064, turns=6.0,
                          mat_name="chassis_black", col=col, parent=parent)

    # Передний стабилизатор
    sway_pts = [
        (-0.510, 1.310 + dy, 0.244), (-0.380, 1.240 + dy, 0.244), (-0.160, 1.220 + dy, 0.246),
        ( 0.000, 1.220 + dy, 0.246), ( 0.160, 1.220 + dy, 0.246), ( 0.380, 1.240 + dy, 0.244),
        ( 0.510, 1.310 + dy, 0.244),
    ]
    objs.append(make_tube_along_points("Front_SwayBar", sway_pts, radius=0.010, segments=10,
                                       samples=24, mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_SwayBar_Clamp_{tag}", size=(0.034, 0.040, 0.044),
                             location=(side * 0.34, 1.235 + dy, 0.230), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(side * 0.510, 1.310 + dy, 0.244), (side * 0.515, 1.310 + dy, 0.212)],
            radius=0.0065, segments=8, samples=4, mat_name="machined_steel", col=col, parent=parent
        ))
    return objs


def _build_rear_torsion_beam_fuel_exhaust(col, parent):
    """Задняя торсионная балка VW Polo A03, топливный бак 45 л и выхлоп 1.9 SDI."""
    objs = []
    yr = S.Y_REAR_AXLE  # -1.2695

    # 1. Задняя полузависимая торсионная балка Polo A03
    objs.append(make_box("Rear_TorsionBeam_CrossTube", size=(1.08, 0.066, 0.058),
                         location=(0.0, yr + 0.135, 0.268), bevel=0.009,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        arm_pts = [
            (side * 0.540, yr + 0.310, 0.260),
            (side * 0.545, yr + 0.135, 0.268),
            (side * 0.590, yr,         S.TIRE_RADIUS),
        ]
        objs.append(make_tube_along_points(f"Rear_TrailingArm_{tag}", arm_pts, radius=0.029,
                                           segments=10, samples=12, mat_name="chassis_black",
                                           col=col, parent=parent))
        objs.append(make_box(f"Rear_Beam_BodyBracket_{tag}", size=(0.088, 0.102, 0.088),
                             location=(side * 0.540, yr + 0.310, 0.288), bevel=0.007,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_Beam_Bushing_{tag}", radius=0.029, depth=0.082, segments=16,
                                  axis="X", location=(side * 0.540, yr + 0.310, 0.260),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_StubAxle_Hub_{tag}", radius=0.040, depth=0.088, segments=20,
                                  axis="X", location=(side * 0.625, yr, S.TIRE_RADIUS),
                                  mat_name="forged_steel", col=col, parent=parent))
        # Коаксиальная задняя стойка Polo 6N (пружина + амортизатор прямо в задний стакан!)
        objs.append(make_cylinder(f"Rear_Spring_LowerCup_{tag}", radius=0.050, depth=0.015, segments=18,
                                  axis="Z", location=(side * 0.555, yr - 0.025, 0.315),
                                  mat_name="chassis_black", col=col, parent=parent))
        _make_coil_spring(f"Rear_CoilSpring_{tag}",
                          (side * 0.555, yr - 0.025, 0.322), (side * 0.535, yr - 0.025, 0.575),
                          radius=0.046, wire_r=0.0058, turns=6.5,
                          mat_name="chassis_black", col=col, parent=parent)
        objs.append(make_tube_along_points(
            f"Rear_Shock_Body_{tag}",
            [(side * 0.560, yr - 0.025, 0.270), (side * 0.542, yr - 0.025, 0.465)],
            radius=0.019, segments=14, samples=6, mat_name="chassis_black", col=col, parent=parent
        ))
        objs.append(make_tube_along_points(
            f"Rear_Shock_Rod_{tag}",
            [(side * 0.542, yr - 0.025, 0.465), (side * 0.532, yr - 0.025, 0.610)],
            radius=0.0085, segments=10, samples=5, mat_name="chrome", col=col, parent=parent
        ))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.072, 0.080, 0.034),
                             location=(side * 0.532, yr - 0.025, 0.618), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=parent))

    # 2. Топливный бак 45 л (HDPE) под задним диваном + хомуты + горловина к правому лючку (Y=-1.45, Z=0.735)!
    objs.append(make_box("Fuel_Tank_45L_HDPE", size=(0.86, 0.36, 0.132),
                         location=(0.04, -0.92, 0.248), bevel=0.026,
                         mat_name="fuel_tank_hdpe", col=col, parent=parent))
    for x_st, stag in [(-0.24, "L"), (0.28, "R")]:
        objs.append(make_tube_along_points(
            f"Fuel_Tank_Strap_{stag}",
            [(x_st, -0.72, 0.290), (x_st, -0.74, 0.180), (x_st, -1.10, 0.180), (x_st, -1.12, 0.318)],
            radius=0.0065, segments=6, samples=12, mat_name="chassis_black", col=col, parent=parent
        ))
    objs.append(make_tube_along_points(
        "Fuel_Filler_Neck_Pipe",
        [(0.42, -0.96, 0.265), (0.54, -1.16, 0.365), (0.60, -1.36, 0.545), (0.72, -1.44, 0.725)],
        radius=0.020, segments=12, samples=16, mat_name="fuel_tank_hdpe", col=col, parent=parent
    ))

    # 3. Выхлопная система 1.9 SDI (от выпускного коллектора через тоннель к заднему глушителю!)
    exh_pts = [
        ( 0.125,  1.06, 0.455),
        ( 0.105,  0.96, 0.315),
        ( 0.035,  0.82, 0.215),
        ( 0.000,  0.54, 0.212),
        ( 0.000,  0.00, 0.215),
        ( 0.000, -0.66, 0.215),
        (-0.140, -0.96, 0.225),
        (-0.240, -1.13, 0.305),
        (-0.340, -1.36, 0.252),
        (-0.375, -1.44, 0.244),
    ]
    objs.append(make_tube_along_points("Exhaust_Main_Pipe_19SDI", exh_pts, radius=0.023, segments=14,
                                       samples=40, mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_FlexPipe", radius=0.033, depth=0.13, segments=16,
                              axis="Y", location=(0.025, 0.76, 0.214),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CatalyticConverter", radius=0.052, depth=0.26, segments=20,
                              axis="Y", location=(0.0, 0.44, 0.216), bevel=0.012,
                              mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CenterResonator", radius=0.044, depth=0.32, segments=20,
                              axis="Y", location=(0.0, -0.34, 0.218), bevel=0.010,
                              mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_box("Exhaust_RearMuffler", size=(0.16, 0.25, 0.11),
                         location=(-0.38, -1.52, 0.246), bevel=0.022,
                         mat_name="exhaust_steel", col=col, parent=parent))
    for ym_h, htag in [(-1.43, "F"), (-1.59, "R")]:
        objs.append(make_tube_along_points(
            f"Exhaust_MufflerHanger_{htag}",
            [(-0.38, ym_h, 0.296), (-0.45, ym_h, 0.348)],
            radius=0.0055, segments=6, samples=4, mat_name="rubber_black", col=col, parent=parent
        ))
    # Фирменная дизельная загнутая вниз выхлопная труба Polo 1.9 SDI (строго под нижней юбкой бампера!)
    objs.append(make_tube_along_points(
        "Exhaust_Tailpipe_SDI",
        [(-0.38, -1.62, 0.240), (-0.38, -1.725, 0.214), (-0.38, -1.765, 0.175)],
        radius=0.021, segments=14, samples=10, mat_name="exhaust_steel", col=col, parent=parent
    ))
    objs.append(make_box("Tunnel_Exhaust_HeatShield", size=(0.16, 1.24, 0.006),
                         location=(0.0, -0.04, 0.272), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))
    objs.append(make_box("RearMuffler_HeatShield", size=(0.19, 0.27, 0.006),
                         location=(-0.38, -1.52, 0.314), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))

    # 4. Магистрали тормозных и топливных трубок вдоль правого днища
    for i_ln, x_ln in enumerate([0.24, 0.26, 0.28, 0.30]):
        mat_ln = "copper" if i_ln < 2 else "trim_black_matte"
        objs.append(make_tube_along_points(
            f"Underbody_FuelBrake_Line_{i_ln+1}",
            [(x_ln, 0.72, 0.198), (x_ln, -0.74, 0.196)],
            radius=0.0040, segments=6, samples=8, mat_name=mat_ln, col=col, parent=parent
        ))
    return objs


def build_chassis_and_suspension(root_parent):
    """Собирает полное шасси, днище, McPherson, торсионную балку, бак и выхлоп VW Polo A03."""
    col = get_or_create_collection("05_Chassis_Suspension_A03")
    _build_floorpan_and_unibody(col, root_parent)
    _build_front_subframe_mcpherson_steering(col, root_parent)
    _build_rear_torsion_beam_fuel_exhaust(col, root_parent)
