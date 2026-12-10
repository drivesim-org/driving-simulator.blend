# -*- coding: utf-8 -*-
"""
Силовое шасси, алюминиевая подвеска и днище BMW 5 Series E39 Touring (2000 Facelift, 530d RWD):
- Штампованное днище кузова с высоким карданным тоннелем RWD (строго по BS.eval_floorpan_z,
  Solidify offset=-1 -> 0 оверлапов с ковром салона!) и глубокой нишей 16" запаски (Y=-1.86 — строго внутри кузова!);
- Продольные лонжероны, краш-боксы, алюминиевые усилители бамперов, телевизор радиатора, моторный щит и 4 подкрылка;
- ПЕРЕДНИЙ АЛЮМИНИЕВЫЙ ПОДРАМНИК BMW E39 + 2-рычажная стойка McPherson (Double-Pivot: передний диагональный
  thrust arm + задний поперечный track arm), алюминиевые кулаки, рулевая рейка с ГУР и стабилизатор;
- ЗАДНИЙ АЛЮМИНИЕВЫЙ H-ОБРАЗНЫЙ ПОДРАМНИК + многорычажная подвеска Integral-Hinterachse (нижние Н-рычаги,
  верхние направляющие рычаги, тяги схождения, пружины, амортизаторы, стабилизатор и опоры заднего редуктора!);
- Седловидный 70-литровый топливный бак (огибает карданный вал с двух сторон!) + заливная горловина к правому лючку;
- Полная выхлопная система 530d (даунпайп от турбины -> прекат -> 2 катализатора -> резонатор -> задний глушитель
  СТРОГО ВНУТРИ контура кузова слева с загнутой вниз дизельной насадкой, НИЧЕГО не пробивает бампер!).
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


def _build_floorpan_and_unibody_e39(col, parent):
    """Штампованное днище E39 с высоким тоннелем RWD, нишей запаски (Y=-1.86), лонжеронами и подкрылками."""
    objs = []

    # 1. Штампованное днище (от Y=-2.24 до Y=+1.00) с круглым вырезом под нишу запаски (центр Y=-1.86, R=0.340)!
    # Задний край ниши Y=-1.86-0.345=-2.205, а задний бампер на Y=-2.4025 -> ~20 см чистого запаса!
    nx, ny = 28, 38
    bm = bmesh.new()
    verts = [[None] * nx for _ in range(ny)]
    for iy in range(ny):
        y = -2.23 + (1.00 - (-2.23)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.068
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
            if math.hypot(cx, cy + 1.86) < 0.340:
                continue
            bm.faces.new((v00, v01, v11, v10))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fl_o = create_mesh_object("Underbody_Floorpan_E39_RWD", bm, mat_name="underbody_coating",
                              col=col, parent=parent, smooth=True, edge_split_deg=50.0)
    add_solidify(fl_o, thickness=0.014, offset=-1.0)
    objs.append(fl_o)

    # 2. Штампованная ниша 16" запаски Touring (центр Y=-1.86, R=0.345, Z=0.185..0.365 — строго внутри кузова!)
    r_w, y_w = 0.348, -1.86
    g_well = []
    n_ang = 36
    for rad, z_p in [(0.02, 0.185), (0.318, 0.185), (0.345, 0.205), (0.348, 0.362), (0.382, 0.365)]:
        g_well.append([Vector((rad * math.cos(2.0 * math.pi * k / n_ang),
                               y_w + rad * math.sin(2.0 * math.pi * k / n_ang), z_p))
                       for k in range(n_ang)])
    well_o = create_mesh_object("Underbody_SpareWheel_Well", build_grid_bmesh(g_well, closed_v=True),
                                mat_name="underbody_coating", col=col, parent=parent,
                                smooth=True, edge_split_deg=45.0)
    add_solidify(well_o, thickness=0.010, offset=-1.0)
    objs.append(well_o)

    # 3. Продольные силовые лонжероны BMW E39 + стаканы передних стоек + брызговики
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_Longitudinal_Rail_{tag}", size=(0.082, 1.24, 0.110),
                             location=(side * 0.495, 1.58, 0.435), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Front_CrashBox_{tag}", size=(0.072, 0.080, 0.086),
                             location=(side * 0.485, 2.205, 0.430), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_box(f"Floor_Longitudinal_Rail_{tag}", size=(0.078, 1.84, 0.056),
                             location=(side * 0.485, 0.08, 0.195), bevel=0.006,
                             mat_name="underbody_coating", col=col, parent=parent))
        rail_r_pts = [
            (side * 0.485, -0.82, 0.215), (side * 0.515, -1.04, 0.355),
            (side * 0.515, -1.38, 0.405), (side * 0.515, -1.78, 0.375),
            (side * 0.515, -2.22, 0.385),
        ]
        objs.append(make_tube_along_points(f"Rear_Longitudinal_Rail_{tag}", rail_r_pts,
                                           radius=0.038, segments=8, samples=16,
                                           mat_name="underbody_coating", col=col, parent=parent))

        # Стакан передней стойки McPherson + наклонная брызговиковая панель (строго ниже капота E39!)
        objs.append(make_cylinder(f"Front_Strut_Tower_{tag}", radius=0.098, depth=0.245, segments=28,
                                  axis="Z", location=(side * 0.625, S.Y_FRONT_AXLE, 0.665), bevel=0.012,
                                  mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Strut_TopCap_{tag}", radius=0.038, depth=0.016, segments=20,
                                  axis="Z", location=(side * 0.625, S.Y_FRONT_AXLE, 0.790), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"Front_Inner_Apron_{tag}", size=(0.044, 0.98, 0.205),
                             location=(side * 0.695, 1.56, 0.605), rotation=(-0.14, 0.0, 0.0), bevel=0.006,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Front_Strut_Gusset_{tag}", size=(0.150, 0.165, 0.205),
                             location=(side * 0.555, S.Y_FRONT_AXLE, 0.545), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))

    # 4. Усилители бамперов + «телевизор» радиатора + моторный щит (с вырезом под карданный тоннель!)
    objs.append(make_box("Front_Bumper_CrashBeam", size=(1.10, 0.054, 0.088),
                         location=(0.0, 2.245, 0.430), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Rear_Bumper_CrashBeam", size=(1.26, 0.056, 0.088),
                         location=(0.0, -2.265, 0.405), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_TopBar", size=(1.22, 0.080, 0.038),
                         location=(0.0, 2.135, 0.680), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_BotBar", size=(1.16, 0.068, 0.036),
                         location=(0.0, 2.120, 0.242), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_Core_Side_{tag}", size=(0.056, 0.082, 0.44),
                             location=(side * 0.585, 2.130, 0.460), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Firewall_Main_Bulkhead", size=(1.48, 0.044, 0.58),
                         location=(0.0, 0.990, 0.605), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Firewall_Tunnel_HeatShield", size=(0.56, 0.012, 0.34),
                         location=(0.0, 1.020, 0.535), bevel=0.003,
                         mat_name="heat_shield", col=col, parent=parent))

    # 5. Четыре формованных подкрылка в колёсных арках
    for y_ax, r_a, ptag in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "F"), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R, "R")]:
        for side, stag in [(-1, "L"), (1, "R")]:
            g_lin = []
            for x_in in [0.012, 0.118, 0.220, 0.248]:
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


def _build_front_alu_subframe_double_pivot_suspension(col, parent):
    """
    ПЕРЕДНИЙ АЛЮМИНИЕВЫЙ ПОДРАМНИК BMW E39 + 2-РЫЧАЖНАЯ ПОДВЕСКА MCPHERSON (Double-Pivot Strut):
    - Алюминиевый подрамник (гордость E39 — первый массовый алюминиевый подрамник!) + 2 гидроопоры M57;
    - Рулевая рейка с ГУР (530d R6!) + тяги + рулевой кардан к колонке;
    - По 2 отдельных нижних кованых алюминиевых рычага с каждой стороны (thrust arm + track control arm),
      алюминиевые кулаки, стойки McPherson с пружинами и передний стабилизатор!
    """
    objs = []

    # 1. Алюминиевый передний подрамник E39 (под блоком M57, вокруг передней оси Y=+1.5475!)
    objs.append(make_box("Front_AluSubframe_MainBeam", size=(0.98, 0.145, 0.048),
                         location=(0.0, 1.565, 0.205), bevel=0.010,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Front_AluSubframe_RearCross", size=(0.88, 0.072, 0.036),
                         location=(0.0, 1.245, 0.205), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_AluSubframe_SideLeg_{tag}", size=(0.095, 0.44, 0.044),
                             location=(side * 0.435, 1.405, 0.205), bevel=0.008,
                             mat_name="cast_aluminum", col=col, parent=parent))
        for ym, mtag in [(1.24, "Rear"), (1.60, "Front")]:
            objs.append(make_cylinder(f"Front_Subframe_MountPost_{mtag}_{tag}", radius=0.025, depth=0.205,
                                      segments=14, axis="Z", location=(side * 0.475, ym, 0.310),
                                      mat_name="cast_aluminum", col=col, parent=parent))
        # Гидроопора двигателя M57D30 (от алюминиевого подрамника к лапе на блоке цилиндров!)
        objs.append(make_cylinder(f"Engine_HydroMount_{tag}", radius=0.042, depth=0.078, segments=18,
                                  axis="Z", location=(side * 0.245, 1.555, 0.265), bevel=0.006,
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Engine_AluMountArm_{tag}",
            [(side * 0.245, 1.555, 0.295), (side * 0.105, 1.555, 0.365)],
            radius=0.022, segments=10, samples=6, mat_name="cast_aluminum", col=col, parent=parent
        ))

    # 2. Рулевая рейка с ГУР (530d R6!) + тяги + рулевой кардан в моторный щит
    objs.append(make_cylinder("Steering_Rack_Housing_E39", radius=0.024, depth=0.74, segments=18,
                              axis="X", location=(0.0, 1.650, 0.258), mat_name="cast_aluminum",
                              col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Steering_Rack_Clamp_{tag}", size=(0.042, 0.052, 0.062),
                             location=(side * 0.26, 1.650, 0.232), bevel=0.004,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Steering_Rack_Boot_{tag}", radius=0.025, depth=0.135, segments=14,
                                  axis="X", location=(side * 0.425, 1.650, 0.258),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(side * 0.475, 1.650, 0.258), (side * 0.655, 1.630, 0.282)],
            radius=0.009, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent
        ))
        objs.append(make_cylinder(f"Steering_TieRodEnd_{tag}", radius=0.016, depth=0.036, segments=12,
                                  axis="Z", location=(side * 0.655, 1.630, 0.282),
                                  mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Steering_Pinion_Valve", radius=0.026, depth=0.095, segments=16,
                              axis="Z", location=(-0.315, 1.635, 0.295), rotation=(0.45, 0.0, 0.0),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Steering_Intermediate_Shaft",
        [(-0.315, 1.620, 0.325), (-0.345, 1.280, 0.465), (-0.355, 0.990, 0.590)],
        radius=0.011, segments=10, samples=10, mat_name="forged_steel", col=col, parent=parent
    ))

    # 3. 2-рычажная передняя подвеска BMW E39 (Double-Pivot Strut: 2 раздельных алюминиевых рычага L/R!)
    for side, tag in [(-1, "L"), (1, "R")]:
        # Передний диагональный алюминиевый рычаг (Thrust Arm / Tension Strut!)
        objs.append(make_tube_along_points(
            f"Front_AluThrustArm_{tag}",
            [(side * 0.410, 1.725, 0.215), (side * 0.535, 1.655, 0.220), (side * 0.655, S.Y_FRONT_AXLE + 0.028, 0.228)],
            radius=0.018, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=parent
        ))
        # Задний поперечный алюминиевый рычаг (Track Control Arm!)
        objs.append(make_tube_along_points(
            f"Front_AluTrackArm_{tag}",
            [(side * 0.395, 1.495, 0.215), (side * 0.530, 1.510, 0.220), (side * 0.655, S.Y_FRONT_AXLE - 0.026, 0.228)],
            radius=0.017, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=parent
        ))
        # Алюминиевый поворотный кулак BMW E39 + ступица
        objs.append(make_box(f"Front_AluSteering_Knuckle_{tag}", size=(0.068, 0.148, 0.185),
                             location=(side * 0.665, S.Y_FRONT_AXLE, 0.325), bevel=0.012,
                             mat_name="cast_aluminum", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Wheel_HubBearing_{tag}", radius=0.050, depth=0.072, segments=22,
                                  axis="X", location=(side * 0.695, S.Y_FRONT_AXLE, S.TIRE_RADIUS),
                                  mat_name="machined_steel", col=col, parent=parent))

        # Стойка McPherson + пружина в стакан
        p_st_bot = Vector((side * 0.655, S.Y_FRONT_AXLE, 0.365))
        p_st_mid = Vector((side * 0.638, S.Y_FRONT_AXLE, 0.575))
        p_st_top = Vector((side * 0.625, S.Y_FRONT_AXLE, 0.780))
        objs.append(make_tube_along_points(f"Front_McPherson_DamperTube_{tag}", [p_st_bot, p_st_mid],
                                           radius=0.026, segments=16, samples=6,
                                           mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_tube_along_points(f"Front_McPherson_PistonRod_{tag}", [p_st_mid, p_st_top],
                                           radius=0.011, segments=12, samples=6,
                                           mat_name="chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Spring_LowerPerch_{tag}", radius=0.070, depth=0.014, segments=20,
                                  axis="Z", location=p_st_bot + Vector((-side * 0.006, 0.0, 0.115)),
                                  mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Spring_UpperMount_{tag}", radius=0.068, depth=0.022, segments=20,
                                  axis="Z", location=p_st_top - Vector((0.0, 0.0, 0.018)),
                                  mat_name="rubber_black", col=col, parent=parent))
        _make_coil_spring(f"Front_CoilSpring_{tag}",
                          p_st_bot + Vector((-side * 0.006, 0.0, 0.122)),
                          p_st_top - Vector((0.0, 0.0, 0.026)),
                          radius=0.064, wire_r=0.0070, turns=6.5,
                          mat_name="chassis_black", col=col, parent=parent)

    # Передний стабилизатор + стойки к стойкам McPherson
    sway_pts = [
        (-0.585, 1.565, 0.258), (-0.435, 1.715, 0.245), (-0.180, 1.735, 0.245),
        ( 0.000, 1.735, 0.245), ( 0.180, 1.735, 0.245), ( 0.435, 1.715, 0.245),
        ( 0.585, 1.565, 0.258),
    ]
    objs.append(make_tube_along_points("Front_SwayBar", sway_pts, radius=0.012, segments=10,
                                       samples=24, mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_SwayBar_Clamp_{tag}", size=(0.036, 0.044, 0.048),
                             location=(side * 0.435, 1.715, 0.242), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(side * 0.585, 1.565, 0.258), (side * 0.640, S.Y_FRONT_AXLE, 0.440)],
            radius=0.007, segments=8, samples=4, mat_name="machined_steel", col=col, parent=parent
        ))
    return objs


def _build_rear_integral_multilink_tank_exhaust(col, parent):
    """
    ЗАДНЯЯ МНОГОРЫЧАЖНАЯ ПОДВЕСКА BMW E39 (INTEGRAL-HINTERACHSE) НА АЛЮМИНИЕВОМ ПОДРАМНИКЕ,
    СЕДЛОВИДНЫЙ ТОПЛИВНЫЙ БАК 70 Л (ОГИБАЕТ КАРДАН!) И ВЫХЛОПНАЯ СИСТЕМА 530d (СТРОГО ВНУТРИ КУЗОВА!):
    """
    objs = []
    y_ra = S.Y_REAR_AXLE  # -1.2825 м

    # 1. ЗАДНИЙ АЛЮМИНИЕВЫЙ H-ОБРАЗНЫЙ ПОДРАМНИК BMW E39 (держит задний редуктор и 4 рычага на колесо!)
    objs.append(make_box("Rear_AluSubframe_FrontBeam", size=(1.04, 0.088, 0.056),
                         location=(0.0, y_ra + 0.165, 0.275), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Rear_AluSubframe_RearBeam", size=(0.98, 0.084, 0.056),
                         location=(0.0, y_ra - 0.165, 0.295), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=parent))
    # Кронштейны крепления заднего редуктора к подрамнику (передний + 2 задних — 0 висящих!)
    objs.append(make_box("RearDiff_SubframeMount_Front", size=(0.145, 0.075, 0.068),
                         location=(0.0, y_ra + 0.145, 0.295), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    for sx in [-0.075, 0.075]:
        objs.append(make_box(f"RearDiff_SubframeMount_Rear_{'L' if sx<0 else 'R'}", size=(0.048, 0.075, 0.068),
                             location=(sx, y_ra - 0.145, 0.305), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=parent))

    for side, tag in [(-1, "L"), (1, "R")]:
        # Боковая балка алюминиевого подрамника + 2 массивные гидроопоры к кузову (4 на машину!)
        objs.append(make_box(f"Rear_AluSubframe_SideBeam_{tag}", size=(0.095, 0.42, 0.060),
                             location=(side * 0.485, y_ra, 0.285), bevel=0.010,
                             mat_name="cast_aluminum", col=col, parent=parent))
        for ym, mtag in [(y_ra + 0.165, "Front"), (y_ra - 0.165, "Rear")]:
            objs.append(make_cylinder(f"Rear_Subframe_Bush_{mtag}_{tag}", radius=0.042, depth=0.095,
                                      segments=18, axis="Z", location=(side * 0.505, ym, 0.335),
                                      mat_name="rubber_black", col=col, parent=parent))

        # НИЖНИЙ Н-ОБРАЗНЫЙ КОВАНЫЙ АЛЮМИНИЕВЫЙ РЫЧАГ (фирменный Integral Link H-Arm E39!)
        objs.append(make_tube_along_points(
            f"Rear_Integral_LowerHArm_FrontLeg_{tag}",
            [(side * 0.455, y_ra + 0.145, 0.268), (side * 0.655, y_ra + 0.045, 0.258)],
            radius=0.020, segments=10, samples=6, mat_name="cast_aluminum", col=col, parent=parent
        ))
        objs.append(make_tube_along_points(
            f"Rear_Integral_LowerHArm_RearLeg_{tag}",
            [(side * 0.455, y_ra - 0.145, 0.278), (side * 0.655, y_ra - 0.045, 0.258)],
            radius=0.020, segments=10, samples=6, mat_name="cast_aluminum", col=col, parent=parent
        ))
        objs.append(make_box(f"Rear_Integral_LowerHArm_Bridge_{tag}", size=(0.055, 0.145, 0.032),
                             location=(side * 0.565, y_ra, 0.264), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=parent))
        # ВЕРХНИЙ НАПРАВЛЯЮЩИЙ РЫЧАГ (Upper Guide Link) + РЫЧАГ СХОЖДЕНИЯ (Upper Wishbone / Control Arm)!
        objs.append(make_tube_along_points(
            f"Rear_UpperGuideLink_{tag}",
            [(side * 0.465, y_ra + 0.115, 0.345), (side * 0.655, y_ra + 0.030, 0.395)],
            radius=0.014, segments=10, samples=6, mat_name="cast_aluminum", col=col, parent=parent
        ))
        objs.append(make_tube_along_points(
            f"Rear_UpperControlArm_{tag}",
            [(side * 0.465, y_ra - 0.125, 0.355), (side * 0.655, y_ra - 0.045, 0.395)],
            radius=0.015, segments=10, samples=6, mat_name="cast_aluminum", col=col, parent=parent
        ))
        # Задний алюминиевый поворотный кулак + ступица (связывает полуось ШРУС, рычаги и амортизатор!)
        objs.append(make_box(f"Rear_AluWheelCarrier_{tag}", size=(0.068, 0.142, 0.185),
                             location=(side * 0.665, y_ra, S.TIRE_RADIUS), bevel=0.012,
                             mat_name="cast_aluminum", col=col, parent=parent))
        objs.append(make_cylinder(f"Rear_Wheel_HubBearing_{tag}", radius=0.050, depth=0.072, segments=22,
                                  axis="X", location=(side * 0.695, y_ra, S.TIRE_RADIUS),
                                  mat_name="machined_steel", col=col, parent=parent))

        # Задняя пружина + телескопический амортизатор (от H-рычага вверх в кузов!)
        objs.append(make_cylinder(f"Rear_Spring_LowerCup_{tag}", radius=0.056, depth=0.016, segments=18,
                                  axis="Z", location=(side * 0.575, y_ra - 0.015, 0.285),
                                  mat_name="chassis_black", col=col, parent=parent))
        _make_coil_spring(f"Rear_CoilSpring_{tag}",
                          (side * 0.575, y_ra - 0.015, 0.292), (side * 0.565, y_ra - 0.015, 0.495),
                          radius=0.054, wire_r=0.0065, turns=6.0,
                          mat_name="chassis_black", col=col, parent=parent)
        objs.append(make_cylinder(f"Rear_Spring_UpperCup_{tag}", radius=0.058, depth=0.022, segments=18,
                                  axis="Z", location=(side * 0.565, y_ra - 0.015, 0.502),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Rear_Shock_Body_{tag}",
            [(side * 0.640, y_ra - 0.065, 0.275), (side * 0.610, y_ra - 0.065, 0.495)],
            radius=0.022, segments=14, samples=6, mat_name="chassis_black", col=col, parent=parent
        ))
        objs.append(make_tube_along_points(
            f"Rear_Shock_Rod_{tag}",
            [(side * 0.610, y_ra - 0.065, 0.495), (side * 0.590, y_ra - 0.065, 0.645)],
            radius=0.009, segments=10, samples=5, mat_name="chrome", col=col, parent=parent
        ))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.075, 0.085, 0.036),
                             location=(side * 0.590, y_ra - 0.065, 0.652), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=parent))

    # Задний стабилизатор поперечной устойчивости
    r_sway = [
        (-0.570, y_ra - 0.145, 0.268), (-0.420, y_ra - 0.195, 0.265),
        ( 0.000, y_ra - 0.205, 0.265), ( 0.420, y_ra - 0.195, 0.265),
        ( 0.570, y_ra - 0.145, 0.268),
    ]
    objs.append(make_tube_along_points("Rear_SwayBar", r_sway, radius=0.0095, segments=10,
                                       samples=20, mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_tube_along_points(
            f"Rear_SwayBar_Link_{tag}",
            [(side * 0.570, y_ra - 0.145, 0.268), (side * 0.575, y_ra - 0.065, 0.265)],
            radius=0.006, segments=8, samples=4, mat_name="machined_steel", col=col, parent=parent
        ))

    # 2. СЕДЛОВИДНЫЙ ТОПЛИВНЫЙ БАК 70 Л (BMW E39 RWD — две половины по бокам карданного тоннеля!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Fuel_Tank_70L_Half_{tag}", size=(0.34, 0.42, 0.155),
                             location=(side * 0.345, -0.88, 0.265), bevel=0.028,
                             mat_name="fuel_tank_hdpe", col=col, parent=parent))
    objs.append(make_box("Fuel_Tank_70L_SaddleBridge", size=(0.56, 0.22, 0.055),
                         location=(0.0, -0.92, 0.375), bevel=0.012,
                         mat_name="fuel_tank_hdpe", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Fuel_Filler_Neck_Pipe",
        [(0.48, -0.94, 0.29), (0.62, -1.16, 0.39), (0.69, -1.48, 0.58), (0.79, -1.66, 0.77)],
        radius=0.022, segments=12, samples=16, mat_name="fuel_tank_hdpe", col=col, parent=parent
    ))

    # 3. ПОЛНАЯ ВЫХЛОПНАЯ СИСТЕМА BMW 530d (от турбины GT2556V справа -> прекат -> 2 ката -> резонатор -> глушитель слева!)
    # СТРОГО ВНУТРИ КОНТУРА КУЗОВА: задняя банка заканчивается на Y=-2.21 (до бампера -2.40 целых 19 см!),
    # а загнутая вниз дизельная насадка выходит аккуратно под нижней юбкой бампера (Y=-2.35, Z=0.200)!
    exh_pts = [
        ( 0.255,  1.41, 0.485),  # выход из горячей улитки Garrett GT2556V справа!
        ( 0.235,  1.28, 0.355),  # даунпайп вниз за турбиной
        ( 0.195,  1.04, 0.235),  # предварительный катализатор справа от 5-МКПП ZF
        ( 0.125,  0.58, 0.218),  # 2 основных катализатора вдоль тоннеля рядом с карданом!
        ( 0.095, -0.05, 0.220),  # магистраль в тоннеле рядом с карданным валом
        ( 0.065, -0.62, 0.222),  # центральный резонатор
        (-0.145, -1.00, 0.228),  # переход влево под карданом перед задним подрамником
        (-0.265, -1.28, 0.235),  # чистый проход под задним подрамником слева от редуктора
        (-0.415, -1.66, 0.242),  # подход к задней банке слева от ниши запаски
        (-0.465, -1.86, 0.242),  # вход в задний глушитель 530d!
    ]
    objs.append(make_tube_along_points("Exhaust_Main_Pipe_530d", exh_pts, radius=0.027, segments=14,
                                       samples=46, mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_PreCat_M57", radius=0.054, depth=0.22, segments=18,
                              axis="Y", location=(0.205, 1.08, 0.245), bevel=0.012,
                              mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_MainCat_1", radius=0.052, depth=0.26, segments=18,
                              axis="Y", location=(0.125, 0.50, 0.218), bevel=0.012,
                              mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CenterResonator", radius=0.056, depth=0.34, segments=18,
                              axis="Y", location=(0.065, -0.58, 0.222), bevel=0.014,
                              mat_name="exhaust_steel", col=col, parent=parent))
    # Алюминиевый теплоэкран строго под потолком карданного тоннеля (над карданом и на 28 мм ниже ковра!)
    objs.append(make_box("Tunnel_Alu_HeatShield", size=(0.14, 1.25, 0.008),
                         location=(0.0, 0.02, 0.362), bevel=0.003,
                         mat_name="heat_shield", col=col, parent=parent))
    # Задний глушитель 530d (Y = -2.01, длина 0.38 -> от -1.82 до -2.20 — 20 см внутри заднего бампера!)
    objs.append(make_box("Exhaust_Rear_Muffler_530d", size=(0.215, 0.380, 0.132),
                         location=(-0.475, -2.01, 0.248), bevel=0.026,
                         mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_box("Exhaust_Muffler_HeatShield", size=(0.245, 0.400, 0.010),
                         location=(-0.475, -2.01, 0.326), bevel=0.003,
                         mat_name="heat_shield", col=col, parent=parent))
    # Аутентичная дизельная насадка BMW 530d, аккуратно загнутая вниз под юбкой бампера (фото c03!)
    objs.append(make_tube_along_points(
        "Exhaust_Tailpipe_530d_Turndown",
        [(-0.475, -2.18, 0.236), (-0.475, -2.29, 0.220), (-0.475, -2.345, 0.188)],
        radius=0.029, segments=16, samples=12, mat_name="exhaust_steel", col=col, parent=parent
    ))
    return objs


def build_chassis_and_suspension(root_parent):
    """Собирает силовое днище RWD, алюминиевые подрамники, подвески E39, 70л бак и выхлоп 530d."""
    col = get_or_create_collection("05_Chassis_Suspension_Underbody")
    _build_floorpan_and_unibody_e39(col, root_parent)
    _build_front_alu_subframe_double_pivot_suspension(col, root_parent)
    _build_rear_integral_multilink_tank_exhaust(col, root_parent)
