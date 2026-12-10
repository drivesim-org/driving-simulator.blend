# -*- coding: utf-8 -*-
"""
Силовое шасси и аутентичная ходовая часть VW T4 (70X, 1995):
- Мощная штампованная несущая платформа с двумя коробами продольных лонжеронов по всей длине
  и 6 поперечными балками, ровное днище строго по BS.eval_floorpan_z (Solidify offset=-1);
- КУЛЬТОВАЯ ПЕРЕДНЯЯ ПОДВЕСКА VW T4: ДВОЙНЫЕ ПОПЕРЕЧНЫЕ РЫЧАГИ + ДЛИННЫЕ ПРОДОЛЬНЫЕ ТОРСИОНЫ
  (никаких стоек McPherson — продольные торсионы тянутся от верхних рычагов к регулировочной траверсе под днищем!);
- КУЛЬТОВАЯ ЗАДНЯЯ НЕЗАВИСИМАЯ ПОДВЕСКА VW T4: ТРЕУГОЛЬНЫЕ КОСЫЕ ПРОДОЛЬНЫЕ РЫЧАГИ (SEMI-TRAILING ARMS)
  с мощными винтовыми пружинами и телескопическими амортизаторами;
- Топливный бак 80 л (HDPE) внутри колёсной базы с заливной горловиной к ЛЕВОМУ лючку за водительской дверью!
- Полная выхлопная система 2.5 TDI (ACV) с проходом над задней балкой и двойной дизельной насадкой строго НИЖЕ чёрного бампера!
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


def _build_floorpan_frame_unibody(col, parent):
    """Несущая рамно-лонжеронная платформа VW T4 (днище, лонжероны, 6 поперечин, телевизор, щит, 4 подкрылка)."""
    objs = []

    # 1. Штампованное днище кузова VW T4 (от Y = -2.28 до Y = +1.22, строго по BS.eval_floorpan_z!)
    nx, ny = 26, 38
    g_fl = []
    for iy in range(ny):
        y = -2.26 + (1.20 - (-2.26)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.070
        row = [Vector((-x_lim + 2.0 * x_lim * ix / (nx - 1), y,
                       BS.eval_floorpan_z(-x_lim + 2.0 * x_lim * ix / (nx - 1), y)))
               for ix in range(nx)]
        g_fl.append(row)
    fl_o = create_mesh_object("Underbody_Floorpan_T4", build_grid_bmesh(g_fl),
                              mat_name="underbody_coating", col=col, parent=parent,
                              smooth=True, edge_split_deg=50.0)
    add_solidify(fl_o, thickness=0.016, offset=-1.0)
    objs.append(fl_o)

    # 2. Два мощных коробчатых силовых лонжерона во всю длину микроавтобуса + 6 поперечных траверс!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Передний силовой лонжерон в моторном отсеке (X = ±0.52, Z = 0.45, Y = +1.18..+2.18)
        objs.append(make_box(f"Front_Longitudinal_Rail_{tag}", size=(0.088, 1.02, 0.115),
                             location=(side * 0.525, 1.68, 0.455), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Front_CrashBox_{tag}", size=(0.076, 0.080, 0.092),
                             location=(side * 0.515, 2.21, 0.440), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=parent))
        # Подпольный магистральный лонжерон (от передней балки до задней балки, Y = -1.25..+1.20!)
        objs.append(make_box(f"Floor_MainFrameRail_{tag}", size=(0.082, 2.46, 0.072),
                             location=(side * 0.495, -0.02, 0.285), bevel=0.007,
                             mat_name="underbody_coating", col=col, parent=parent))
        # Задний лонжерон над полуосями до заднего бампера (Y = -2.26..-1.24!)
        r_pts = [
            (side * 0.495, -1.22, 0.295),
            (side * 0.515, -1.48, 0.415),
            (side * 0.515, -1.85, 0.410),
            (side * 0.515, -2.25, 0.410),
        ]
        objs.append(make_tube_along_points(f"Rear_FrameRail_{tag}", r_pts, radius=0.044,
                                           segments=8, samples=14, mat_name="underbody_coating",
                                           col=col, parent=parent))
        # Внутренние брызговики моторного отсека
        objs.append(make_box(f"Front_Inner_Apron_{tag}", size=(0.048, 0.92, 0.34),
                             location=(side * 0.725, 1.62, 0.745), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))

    # 6 поперечных силовых балок днища VW T4 (жёстко связывают левый и правый лонжероны!)
    for ix_c, (yc, zc) in enumerate([
        ( 0.85, 0.285), ( 0.28, 0.285), (-0.30, 0.285),
        (-0.88, 0.285), (-1.58, 0.410), (-2.22, 0.412),
    ]):
        objs.append(make_box(f"Underbody_Crossmember_{ix_c+1}", size=(1.54 if ix_c < 4 else 1.24, 0.075, 0.056),
                             location=(0.0, yc, zc), bevel=0.006,
                             mat_name="underbody_coating", col=col, parent=parent))

    # 3. Усилители бамперов + «телевизор» радиатора + моторный щит!
    objs.append(make_box("Front_Bumper_CrashBeam", size=(1.18, 0.058, 0.095),
                         location=(0.0, 2.250, 0.438), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Rear_Bumper_CrashBeam", size=(1.32, 0.062, 0.095),
                         location=(0.0, -2.265, 0.420), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    # Рамка радиатора (телевизор VW T4 Langer Vorderwagen)
    objs.append(make_box("Radiator_Core_TopBar", size=(1.28, 0.088, 0.044),
                         location=(0.0, 2.135, 0.825), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Radiator_Core_BotBar", size=(1.20, 0.075, 0.040),
                         location=(0.0, 2.125, 0.340), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_Core_Side_{tag}", size=(0.060, 0.085, 0.50),
                             location=(side * 0.61, 2.130, 0.582), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Hood_Latch_Catch_Core", size=(0.096, 0.054, 0.062),
                         location=(0.0, 2.155, 0.812), bevel=0.004,
                         mat_name="machined_steel", col=col, parent=parent))

    # Моторный щит (Firewall) на Y = 1.215
    objs.append(make_box("Firewall_Main_Bulkhead", size=(1.56, 0.046, 0.72),
                         location=(0.0, 1.215, 0.760), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Firewall_Turbo_HeatShield", size=(0.64, 0.014, 0.38),
                         location=(0.14, 1.246, 0.680), bevel=0.003,
                         mat_name="heat_shield", col=col, parent=parent))

    # 4. Четыре пластиковых подкрылка в колёсных арках
    for y_ax, r_a, ptag in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "F"), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R, "R")]:
        for side, stag in [(-1, "L"), (1, "R")]:
            g_lin = []
            for x_in in [0.012, 0.115, 0.215, 0.245]:
                row = []
                for ia in range(22):
                    ang = math.radians(-10.0 + 200.0 * ia / 21.0)
                    y_l = y_ax - (r_a - 0.006) * math.cos(ang)
                    z_l = max(0.245, S.TIRE_RADIUS + (r_a - 0.006) * math.sin(ang))
                    x_b = BS.eval_body_side_x(y_l, min(z_l, BS.eval_z_belt(y_l)), include_wheel_flare=True) - x_in
                    row.append(Vector((side * x_b, y_l, z_l)))
                g_lin.append(row)
            objs.append(create_mesh_object(f"Wheel_Arch_Liner_{ptag}{stag}", build_grid_bmesh(g_lin),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
    return objs


def _build_front_double_wishbone_torsion_bar(col, parent):
    """
    ФИРМЕННАЯ ПЕРЕДНЯЯ ПОДВЕСКА VW T4:
    - мощный передний подрамник с 3 опорами 5-цил. силового агрегата 2.5 TDI + 02G;
    - ДВОЙНЫЕ ПОПЕРЕЧНЫЕ РЫЧАГИ (нижний + верхний кованый рычаг!);
    - ДВА ДЛИННЫХ ПРОДОЛЬНЫХ ТОРСИОНА (от верхнего рычага на Y = +1.40 назад до анкерной траверсы на Y = +0.28!);
    - раздельные передние телескопические амортизаторы (без пружин!), стабилизатор и рулевая рейка ГУР!
    """
    objs = []

    # 1. Передний стальной подрамник VW T4 (Y = 1.24..1.66, Z = 0.280)
    objs.append(make_box("Front_Subframe_RearBeam", size=(1.04, 0.140, 0.048),
                         location=(0.0, 1.285, 0.280), bevel=0.008,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Front_Subframe_FrontBeam", size=(0.98, 0.095, 0.044),
                         location=(0.0, 1.620, 0.280), bevel=0.007,
                         mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_Subframe_SideArm_{tag}", size=(0.110, 0.42, 0.048),
                             location=(side * 0.445, 1.452, 0.280), bevel=0.007,
                             mat_name="chassis_black", col=col, parent=parent))
        for ym, mtag in [(1.27, "Rear"), (1.60, "Front")]:
            objs.append(make_cylinder(f"Subframe_MountPost_{mtag}_{tag}", radius=0.025, depth=0.18,
                                      segments=14, axis="Z", location=(side * 0.505, ym, 0.365),
                                      mat_name="chassis_black", col=col, parent=parent))

    # 2. Опоры поперечного 5-цил. ДВС 2.5 TDI (ACV) и 5-МКПП 02G
    objs.append(make_cylinder("Engine_Mount_Right_Hydro", radius=0.046, depth=0.075, segments=20,
                              axis="Z", location=(0.505, S.Y_ENG_CENTER, 0.545), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Engine_Mount_Right_Bracket", size=(0.185, 0.078, 0.056),
                         location=(0.435, S.Y_ENG_CENTER, 0.555), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Gearbox_Mount_Left_Hydro", radius=0.044, depth=0.072, segments=20,
                              axis="Z", location=(-0.505, 1.565, 0.545), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Gearbox_Mount_Left_Bracket", size=(0.185, 0.080, 0.054),
                         location=(-0.435, 1.565, 0.540), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Dogbone_Pendulum_Arm", size=(0.056, 0.280, 0.038),
                         location=(-0.105, 1.415, 0.295), rotation=(0.0, 0.0, 0.20), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Dogbone_Rear_Bushing", radius=0.032, depth=0.046, segments=16,
                              axis="Z", location=(-0.075, 1.295, 0.292),
                              mat_name="rubber_black", col=col, parent=parent))

    # 3. Рулевая рейка ГУР + тяги + рулевой кардан в кабину!
    objs.append(make_cylinder("Steering_Rack_Housing", radius=0.025, depth=0.78, segments=18,
                              axis="X", location=(0.0, 1.290, 0.335), mat_name="cast_aluminum",
                              col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Steering_Rack_Clamp_{tag}", size=(0.044, 0.054, 0.068),
                             location=(side * 0.28, 1.290, 0.308), bevel=0.004,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Steering_Rack_Boot_{tag}", radius=0.026, depth=0.145, segments=14,
                                  axis="X", location=(side * 0.45, 1.290, 0.335),
                                  mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(side * 0.50, 1.290, 0.335), (side * 0.695, 1.335, 0.320)],
            radius=0.0095, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent
        ))
        objs.append(make_cylinder(f"Steering_TieRodEnd_{tag}", radius=0.017, depth=0.038, segments=12,
                                  axis="Z", location=(side * 0.695, 1.335, 0.320),
                                  mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Steering_Intermediate_Shaft",
        [(-0.34, 1.285, 0.365), (-0.42, 1.185, 0.625)],
        radius=0.012, segments=10, samples=8, mat_name="forged_steel", col=col, parent=parent
    ))

    # 4. ДВОЙНЫЕ ПОПЕРЕЧНЫЕ РЫЧАГИ + ПРОДОЛЬНЫЕ ТОРСИОНЫ + ТЕЛЕСКОПИЧЕСКИЕ АМОРТИЗАТОРЫ (L / R)!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Нижний треугольный рычаг
        bm_lo = bmesh.new()
        p_f = Vector((side * 0.435, 1.590, 0.278))
        p_r = Vector((side * 0.435, 1.275, 0.278))
        p_b = Vector((side * 0.695, S.Y_FRONT_AXLE, 0.258))
        p_m = Vector((side * 0.560, 1.430, 0.268))
        tv = [bm_lo.verts.new(p + Vector((0, 0, 0.016))) for p in (p_f, p_r, p_b, p_m)]
        bv = [bm_lo.verts.new(p + Vector((0, 0, -0.016))) for p in (p_f, p_r, p_b, p_m)]
        bm_lo.faces.new((tv[0], tv[3], tv[2], tv[1]))
        bm_lo.faces.new((bv[1], bv[2], bv[3], bv[0]))
        for i in range(4):
            j = (i + 1) % 4
            bm_lo.faces.new((tv[i], tv[j], bv[j], bv[i]))
        bmesh.ops.recalc_face_normals(bm_lo, faces=bm_lo.faces)
        objs.append(create_mesh_object(f"Front_LowerWishbone_{tag}", bm_lo,
                                       mat_name="chassis_black", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        # Верхний кованый поперечный рычаг (привод от продольного торсиона!)
        objs.append(make_tube_along_points(
            f"Front_UpperWishbone_{tag}",
            [(side * 0.505, S.Y_FRONT_AXLE + 0.075, 0.495),
             (side * 0.680, S.Y_FRONT_AXLE, 0.475),
             (side * 0.505, S.Y_FRONT_AXLE - 0.085, 0.495)],
            radius=0.018, segments=10, samples=10, mat_name="forged_steel", col=col, parent=parent
        ))
        # ПРОДОЛЬНЫЙ СТАЛЬНОЙ ТОРСИОН VW T4 (идёт от верхнего рычага назад под полом к траверсе регулировки!)
        objs.append(make_tube_along_points(
            f"Front_TorsionBar_{tag}",
            [(side * 0.505, S.Y_FRONT_AXLE - 0.06, 0.495),
             (side * 0.460, 0.98, 0.310),
             (side * 0.415, 0.28, 0.285)],
            radius=0.016, segments=12, samples=14, mat_name="forged_steel", col=col, parent=parent
        ))
        # Регулировочный анкер-болт натяжения торсиона на поперечине днища (визитная карточка днища T4!)
        objs.append(make_box(f"Front_TorsionBar_AnchorLever_{tag}", size=(0.068, 0.055, 0.072),
                             location=(side * 0.415, 0.280, 0.275), bevel=0.005,
                             mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_TorsionBar_AdjustBolt_{tag}", radius=0.009, depth=0.085,
                                  segments=10, axis="Z", location=(side * 0.390, 0.280, 0.260),
                                  mat_name="machined_steel", col=col, parent=parent))

        # Шаровые (верхняя и нижняя) + чугунный поворотный кулак + ступица
        objs.append(make_cylinder(f"Front_LowerBallJoint_{tag}", radius=0.022, depth=0.048, segments=14,
                                  axis="Z", location=(side * 0.695, S.Y_FRONT_AXLE, 0.274),
                                  mat_name="forged_steel", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_UpperBallJoint_{tag}", radius=0.020, depth=0.046, segments=14,
                                  axis="Z", location=(side * 0.680, S.Y_FRONT_AXLE, 0.462),
                                  mat_name="forged_steel", col=col, parent=parent))
        objs.append(make_box(f"Front_Steering_Knuckle_{tag}", size=(0.072, 0.138, 0.220),
                             location=(side * 0.700, S.Y_FRONT_AXLE - 0.010, 0.360), bevel=0.010,
                             mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_Wheel_HubBearing_{tag}", radius=0.052, depth=0.074, segments=22,
                                  axis="X", location=(side * 0.732, S.Y_FRONT_AXLE, S.TIRE_RADIUS),
                                  mat_name="machined_steel", col=col, parent=parent))

        # Передний телескопический амортизатор (без пружины — упругий элемент = торсион!)
        objs.append(make_tube_along_points(
            f"Front_ShockAbsorber_Body_{tag}",
            [(side * 0.625, S.Y_FRONT_AXLE + 0.045, 0.285), (side * 0.595, S.Y_FRONT_AXLE + 0.045, 0.530)],
            radius=0.025, segments=16, samples=6, mat_name="chassis_black", col=col, parent=parent
        ))
        objs.append(make_tube_along_points(
            f"Front_ShockAbsorber_Rod_{tag}",
            [(side * 0.595, S.Y_FRONT_AXLE + 0.045, 0.530), (side * 0.575, S.Y_FRONT_AXLE + 0.045, 0.660)],
            radius=0.011, segments=12, samples=6, mat_name="chrome", col=col, parent=parent
        ))
        objs.append(make_box(f"Front_ShockUpperMount_{tag}", size=(0.088, 0.092, 0.045),
                             location=(side * 0.575, S.Y_FRONT_AXLE + 0.045, 0.668), bevel=0.006,
                             mat_name="chassis_black", col=col, parent=parent))

    # 5. Передний стабилизатор поперечной устойчивости (Ø23 мм)
    sway_pts = [
        (-0.590, 1.495, 0.305), (-0.440, 1.615, 0.305), (0.0, 1.630, 0.305),
        ( 0.440, 1.615, 0.305), ( 0.590, 1.495, 0.305),
    ]
    objs.append(make_tube_along_points("Front_SwayBar_T4", sway_pts, radius=0.012, segments=10,
                                       samples=22, mat_name="chassis_black", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(side * 0.590, 1.495, 0.305), (side * 0.590, 1.495, 0.272)],
            radius=0.0075, segments=8, samples=4, mat_name="machined_steel", col=col, parent=parent
        ))
    return objs


def _build_rear_semi_trailing_arms_fuel_exhaust(col, parent):
    """
    ФИРМЕННАЯ ЗАДНЯЯ НЕЗАВИСИМАЯ ПОДВЕСКА VW T4 (КОСЫЕ ПРОДОЛЬНЫЕ РЫЧАГИ SEMI-TRAILING ARMS),
    80-литровый дизельный бак с ЛЕВОЙ заливной горловиной (за водительской дверью!)
    и полная выхлопная система 2.5 TDI (ACV) без единого пересечения с задним бампером!
    """
    objs = []

    # 1. ЗАДНЯЯ НЕЗАВИСИМАЯ ПОДВЕСКА НА КОСЫХ ПРОДОЛЬНЫХ РЫЧАГАХ (SEMI-TRAILING ARMS!)
    # Мощная поперечная трубчатая балка крепления рычагов на Y = -1.16
    objs.append(make_cylinder("Rear_Suspension_CrossTube", radius=0.036, depth=1.22, segments=20,
                              axis="X", location=(0.0, -1.165, 0.315), mat_name="chassis_black",
                              col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        # Кронштейны крепления к лонжеронам
        objs.append(make_box(f"Rear_CrossTube_Mount_{tag}", size=(0.095, 0.120, 0.088),
                             location=(side * 0.505, -1.165, 0.320), bevel=0.008,
                             mat_name="chassis_black", col=col, parent=parent))
        # Внутренний и наружный шарниры косого рычага (ось качания развёрнута на ~20°!)
        p_in  = Vector((side * 0.220, -1.165, 0.315))
        p_out = Vector((side * 0.595, -1.255, 0.315))
        p_hub = Vector((side * 0.695, S.Y_REAR_AXLE, S.TIRE_RADIUS))
        # Мощный треугольный сварной косой рычаг VW T4 (A-frame semi-trailing arm!)
        objs.append(make_tube_along_points(f"Rear_SemiTrailingArm_InnerLeg_{tag}", [p_in, p_hub],
                                           radius=0.032, segments=10, samples=8,
                                           mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_tube_along_points(f"Rear_SemiTrailingArm_OuterLeg_{tag}", [p_out, p_hub],
                                           radius=0.030, segments=10, samples=8,
                                           mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_box(f"Rear_SemiTrailingArm_SpringPlate_{tag}", size=(0.165, 0.175, 0.036),
                             location=(side * 0.525, -1.440, 0.320), bevel=0.008,
                             mat_name="chassis_black", col=col, parent=parent))
        # Задняя ступица
        objs.append(make_cylinder(f"Rear_WheelHub_Carrier_{tag}", radius=0.048, depth=0.098, segments=20,
                                  axis="X", location=(side * 0.715, S.Y_REAR_AXLE, S.TIRE_RADIUS),
                                  mat_name="forged_steel", col=col, parent=parent))
        # Мощная задняя винтовая пружина T4 с переменным шагом (прямо в чашку заднего лонжерона!)
        _make_coil_spring(f"Rear_CoilSpring_T4_{tag}",
                          (side * 0.520, -1.445, 0.335), (side * 0.515, -1.445, 0.545),
                          radius=0.068, wire_r=0.0085, turns=6.0,
                          mat_name="chassis_black", col=col, parent=parent)
        objs.append(make_cylinder(f"Rear_Spring_UpperCup_{tag}", radius=0.072, depth=0.024, segments=18,
                                  axis="Z", location=(side * 0.515, -1.445, 0.555),
                                  mat_name="rubber_black", col=col, parent=parent))
        # Задний телескопический амортизатор (наклонён внутрь к лонжерону!)
        objs.append(make_tube_along_points(
            f"Rear_Shock_Body_{tag}",
            [(side * 0.645, -1.565, 0.310), (side * 0.605, -1.565, 0.515)],
            radius=0.024, segments=14, samples=6, mat_name="chassis_black", col=col, parent=parent
        ))
        objs.append(make_tube_along_points(
            f"Rear_Shock_Rod_{tag}",
            [(side * 0.605, -1.565, 0.515), (side * 0.575, -1.565, 0.650)],
            radius=0.010, segments=10, samples=5, mat_name="chrome", col=col, parent=parent
        ))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.082, 0.088, 0.038),
                             location=(side * 0.575, -1.565, 0.658), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=parent))

    # 2. ТОПЛИВНЫЙ БАК 80 Л (HDPE) ВНУТРИ БАЗЫ + ЗАЛИВНАЯ ТРУБА К ЛЕВОМУ ЛЮЧКУ ЗА ВОДИТЕЛЬСКОЙ ДВЕРЬЮ (-X)!
    objs.append(make_box("Fuel_Tank_80L_HDPE", size=(0.66, 0.92, 0.165),
                         location=(-0.18, -0.52, 0.255), bevel=0.030,
                         mat_name="fuel_tank_hdpe", col=col, parent=parent))
    for y_st, stag in [(-0.22, "F"), (-0.82, "R")]:
        objs.append(make_tube_along_points(
            f"Fuel_Tank_Strap_{stag}",
            [(-0.50, y_st, 0.305), (-0.50, y_st, 0.172), (0.14, y_st, 0.172), (0.15, y_st, 0.305)],
            radius=0.008, segments=6, samples=12, mat_name="chassis_black", col=col, parent=parent
        ))
    # Заливная труба прямо в левый лючок бака за водительской дверью (-X, Y=-0.095, Z=0.615!)
    objs.append(make_tube_along_points(
        "Fuel_Filler_Neck_Pipe_L",
        [(-0.46, -0.22, 0.285), (-0.66, -0.15, 0.385), (-0.82, -0.10, 0.545), (-0.88, -0.095, 0.612)],
        radius=0.024, segments=12, samples=14, mat_name="fuel_tank_hdpe", col=col, parent=parent
    ))

    # 3. ПОЛНАЯ ВЫХЛОПНАЯ СИСТЕМА 5-ЦИЛ. 2.5 TDI (ACV) — НОЛЬ ПЕРЕСЕЧЕНИЙ С ЗАДНИМ БАМПЕРОМ И ЗАПАСКОЙ!
    # Идёт по ПРАВОЙ стороне мимо бака (+0.26), уходит влево мимо подвесной запаски к левому заднему глушителю (-0.54)
    # и выходит строго НИЖЕ чёрного заднего бампера (Z = 0.225, при низе бампера Z = 0.265)!
    exh_pts = [
        ( 0.18,  1.42, 0.58),   # выход горячей улитки турбины сзади 5-цил. блока!
        ( 0.24,  1.28, 0.34),   # даунпайп вниз за подрамником
        ( 0.25,  0.92, 0.245),  # гофра
        ( 0.26,  0.42, 0.245),  # катализатор справа от топливного бака
        ( 0.26, -0.45, 0.245),  # магистральная труба справа от бака
        ( 0.12, -1.02, 0.245),  # переход перед задней поперечиной
        (-0.32, -1.26, 0.242),  # обход под левой стороной задней балки
        (-0.48, -1.58, 0.242),  # проход слева от подвесной запаски (запаска |x| <= 0.325!)
        (-0.52, -1.94, 0.242),  # вход в задний глушитель (слева от запаски!)
    ]
    objs.append(make_tube_along_points("Exhaust_Main_Pipe_25TDI", exh_pts, radius=0.028, segments=14,
                                       samples=42, mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_FlexPipe", radius=0.038, depth=0.16, segments=16,
                              axis="Y", location=(0.25, 0.92, 0.245),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CatalyticConverter", radius=0.060, depth=0.34, segments=20,
                              axis="Y", location=(0.26, 0.42, 0.246), bevel=0.015,
                              mat_name="exhaust_steel", col=col, parent=parent))
    objs.append(make_cylinder("Exhaust_CenterSilencer", radius=0.056, depth=0.44, segments=20,
                              axis="Y", location=(0.26, -0.45, 0.246), bevel=0.014,
                              mat_name="exhaust_steel", col=col, parent=parent))
    # Задний глушитель строго СЛЕВА от подвесной запаски (X = -0.52, Y = -2.02, Z = 0.246 — 0 касаний с запаской и бампером!)
    objs.append(make_box("Exhaust_RearMuffler", size=(0.20, 0.42, 0.135),
                         location=(-0.52, -2.02, 0.246), bevel=0.028,
                         mat_name="exhaust_steel", col=col, parent=parent))
    for ym_h, htag in [(-1.84, "F"), (-2.18, "R")]:
        objs.append(make_tube_along_points(
            f"Exhaust_MufflerHanger_{htag}",
            [(-0.52, ym_h, 0.310), (-0.515, ym_h, 0.405)],
            radius=0.007, segments=6, samples=4, mat_name="rubber_black", col=col, parent=parent
        ))
    # Фирменная двойная загнутая вниз выхлопная насадка 2.5 TDI строго ПОД задним чёрным бампером (Z = 0.228 -> 0.192)!
    for dx_t, ttag in [(-0.034, "L"), (0.034, "R")]:
        objs.append(make_tube_along_points(
            f"Exhaust_Tailpipe_25TDI_{ttag}",
            [(-0.52 + dx_t, -2.21, 0.236), (-0.52 + dx_t, -2.33, 0.224), (-0.52 + dx_t, -2.36, 0.192)],
            radius=0.023, segments=14, samples=10, mat_name="exhaust_steel", col=col, parent=parent
        ))

    # Теплозащитные экраны над катализатором и задним глушителем
    objs.append(make_box("Exhaust_HeatShield_Mid", size=(0.22, 1.35, 0.006),
                         location=(0.26, -0.05, 0.298), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))
    objs.append(make_box("Exhaust_HeatShield_Rear", size=(0.24, 0.46, 0.006),
                         location=(-0.52, -2.02, 0.355), bevel=0.001,
                         mat_name="heat_shield", col=col, parent=parent))

    # Магистрали тормозных и топливных трубок вдоль днища
    for i_ln, x_ln in enumerate([0.38, 0.40, 0.42, 0.44]):
        mat_ln = "copper" if i_ln < 2 else "trim_black_matte"
        objs.append(make_tube_along_points(
            f"Underbody_FuelBrake_Line_{i_ln+1}",
            [(x_ln, 1.15, 0.292), (x_ln, -1.10, 0.292)],
            radius=0.0045, segments=6, samples=8, mat_name=mat_ln, col=col, parent=parent
        ))
    return objs


def build_chassis_and_suspension(root_parent):
    """Собирает полное шасси VW T4, передние торсионы, задние косые рычаги, бак 80 л и выхлоп 2.5 TDI."""
    col = get_or_create_collection("05_Chassis_Suspension_T4")
    _build_floorpan_frame_unibody(col, root_parent)
    _build_front_double_wishbone_torsion_bar(col, root_parent)
    _build_rear_semi_trailing_arms_fuel_exhaust(col, root_parent)
