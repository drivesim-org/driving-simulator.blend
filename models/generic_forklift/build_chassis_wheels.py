# -*- coding: utf-8 -*-
"""
Несущая монокок-рама (днище), передний ведущий мост с барабанно-дисковыми тормозами,
задний управляемый качающийся поворотный мост-балка с центральным гидроцилиндром рулевого управления
и 4 промышленных колеса суперэластик (передние 7.00-12 Ø0.66 м + задние 6.00-9 Ø0.53 м с поворотом до ±65°)
для вилочного погрузчика 2.5 т (`generic_forklift`, DS-FL25).
"""

import math
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_box, make_beam, make_rod, make_cylinder, make_hollow_cylinder,
    make_extruded_polygon_2d, make_tube_along_points,
)


def _build_superelastic_tire_mesh(name, outer_r, rim_r, width, n_segs=48, n_lugs=22,
                                  col=None, parent=None):
    """
    Генерирует промышленную литую шину суперэластик (7.00-12 / 6.00-9) как единый высокодетальный
    BMesh с профилированной боковиной, защитным буртиком и объёмным 3D-протектором (шашки-блоки)!
    Ось вращения шины — локальная ось X.
    """
    bm = bmesh.new()
    hw = width * 0.5
    # 1. Профиль тороидального каркаса шины (сечение в плоскости X-R)
    prof = [
        (-hw * 0.84, rim_r - 0.005),
        (-hw * 0.96, rim_r + (outer_r - rim_r) * 0.25),
        (-hw * 1.00, rim_r + (outer_r - rim_r) * 0.58),
        (-hw * 0.94, outer_r - 0.022),
        (-hw * 0.80, outer_r - 0.014),
        ( 0.0,       outer_r - 0.012),
        (+hw * 0.80, outer_r - 0.014),
        (+hw * 0.94, outer_r - 0.022),
        (+hw * 1.00, rim_r + (outer_r - rim_r) * 0.58),
        (+hw * 0.96, rim_r + (outer_r - rim_r) * 0.25),
        (+hw * 0.84, rim_r - 0.005),
    ]
    n_p = len(prof)
    rings = []
    for s in range(n_segs):
        ang = 2.0 * math.pi * s / n_segs
        ca, sa = math.cos(ang), math.sin(ang)
        ring = []
        for (px, pr) in prof:
            ring.append(bm.verts.new((px, pr * ca, pr * sa)))
        rings.append(ring)
    for s in range(n_segs):
        s2 = (s + 1) % n_segs
        for p in range(n_p):
            p2 = (p + 1) % n_p
            bm.faces.new((rings[s][p], rings[s2][p], rings[s2][p2], rings[s][p2]))

    # 2. Объёмные 3D-шашки промышленного протектора (2 ряда смещённых блоков + центральная дорожка!)
    lug_h = 0.014
    lug_w = width * 0.40
    step_a = 2.0 * math.pi / n_lugs
    lug_len = outer_r * step_a * 0.58
    for i in range(n_lugs):
        for side_i, (sx, phase) in enumerate(((-1.0, 0.0), (+1.0, 0.5))):
            ang = (i + phase) * step_a
            ca, sa = math.cos(ang), math.sin(ang)
            # Локальный базис на поверхности шины: радиальный (0, ca, sa), касательный (0, -sa, ca)
            r_mid = outer_r - lug_h * 0.45
            cx = sx * (width * 0.23)
            cy = r_mid * ca
            cz = r_mid * sa
            ret = bmesh.ops.create_cube(bm, size=1.0)
            verts = ret["verts"]
            # Наклон шашки в стиле «промышленная ёлочка/блок» на ±16°
            skew = sx * 0.28
            for v in verts:
                # Конусное сужение вершины шашки наружу
                taper = 0.84 if v.co.z > 0 else 1.04
                lx = v.co.x * lug_w * taper
                lt = (v.co.y * lug_len + v.co.x * lug_w * skew) * taper
                lr = v.co.z * (lug_h * 1.15)
                v.co.x = cx + lx
                v.co.y = cy + lr * ca - lt * sa
                v.co.z = cz + lr * sa + lt * ca

    return create_mesh_object(name, bm, mat_name="tire_rubber", col=col, parent=parent,
                              smooth=True, edge_split_deg=38.0)


def _build_industrial_wheel(prefix, outer_r, rim_r, width, is_front, sgn_x,
                            col, parent_spin):
    """Строит колесо целиком: шина суперэластик 3D + разборный стальной диск + 6/8 болтов + ступица."""
    _build_superelastic_tire_mesh(
        f"{prefix}_Tire", outer_r=outer_r, rim_r=rim_r, width=width,
        n_segs=48, n_lugs=24 if is_front else 20, col=col, parent=parent_spin
    )
    # Обод разборного промышленного диска
    make_hollow_cylinder(f"{prefix}_RimBarrel", r_outer=rim_r + 0.004, r_inner=rim_r - 0.022,
                         depth=width * 0.78, segments=32, axis="X",
                         location=(0.0, 0.0, 0.0), mat_name="rim_industrial_silver", col=col, parent=parent_spin)
    # Наружный запорный буртик обода (стопорное кольцо суперэластика!)
    make_hollow_cylinder(f"{prefix}_RimLockRing", r_outer=rim_r + 0.012, r_inner=rim_r - 0.010,
                         depth=0.018, segments=32, axis="X",
                         location=(sgn_x * (width * 0.36), 0.0, 0.0),
                         mat_name="chassis_dark_steel", col=col, parent=parent_spin)
    # Массивная центральная тарелка диска
    make_cylinder(f"{prefix}_RimDisc", radius=rim_r - 0.014, depth=0.024, segments=32, axis="X",
                  location=(sgn_x * 0.018, 0.0, 0.0), bevel=0.004,
                  mat_name="rim_industrial_silver", col=col, parent=parent_spin)

    # Вентиляционные отверстия/рельефные накладки + колёсные шпильки с гайками
    n_bolts = 8 if is_front else 6
    r_pcd = rim_r * 0.62
    for b in range(n_bolts):
        ang = 2.0 * math.pi * b / n_bolts
        by = r_pcd * math.cos(ang)
        bz = r_pcd * math.sin(ang)
        make_cylinder(f"{prefix}_LugNut_{b+1}", radius=0.011 if is_front else 0.009,
                      depth=0.028, segments=6, axis="X",
                      location=(sgn_x * 0.036, by, bz),
                      mat_name="machined_steel", col=col, parent=parent_spin)

    # Центральная крышка планетарного редуктора (спереди) или подшипника (сзади)
    hub_r = 0.068 if is_front else 0.046
    hub_d = 0.064 if is_front else 0.044
    make_cylinder(f"{prefix}_PlanetaryHubCap", radius=hub_r, depth=hub_d, segments=22, axis="X",
                  location=(sgn_x * 0.042, 0.0, 0.0), bevel=0.006,
                  mat_name="chassis_cast_iron" if is_front else "mast_graphite_steel",
                  col=col, parent=parent_spin)
    if is_front:
        # 6 мелких болтов крышки бортового планетарного редуктора + жёлтая контрольная пробка масла
        for k in range(6):
            ang = 2.0 * math.pi * k / 6.0
            make_cylinder(f"{prefix}_HubBolt_{k+1}", radius=0.006, depth=0.016, segments=6, axis="X",
                          location=(sgn_x * 0.072, 0.052 * math.cos(ang), 0.052 * math.sin(ang)),
                          mat_name="machined_steel", col=col, parent=parent_spin)
        make_cylinder(f"{prefix}_OilDrainPlug", radius=0.009, depth=0.014, segments=6, axis="X",
                      location=(sgn_x * 0.075, 0.0, 0.0), mat_name="safety_yellow", col=col, parent=parent_spin)


def _build_monocoque_chassis_frame(col, root):
    """Строит массивную стальную монокок-раму и днище погрузчика (`17_underbody.jpg`)."""
    # 2 силовых боковых лонжерона рамы (связывают передний мост, баки и противовес!)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Chassis_SideRail_{side}", size=(0.085, 1.82, 0.165),
                 location=(sgn * 0.34, -0.58, 0.245), bevel=0.008,
                 mat_name="chassis_dark_steel", col=col, parent=root)
        # Нижние силовые косынки связи с передним мостом
        make_box(f"Chassis_FrontAxleMount_{side}", size=(0.11, 0.26, 0.18),
                 location=(sgn * 0.34, S.Y_AXLE_F, 0.31), bevel=0.008,
                 mat_name="chassis_cast_iron", col=col, parent=root)
        # Силовой кронштейн стыковки рамы с противовесом сзади
        make_box(f"Chassis_RearCWBracket_{side}", size=(0.12, 0.34, 0.20),
                 location=(sgn * 0.28, -1.16, 0.36), bevel=0.008,
                 mat_name="chassis_cast_iron", col=col, parent=root)
        # Боковые поперечины-связки от лонжеронов к боковым бакам кузова (гарантия 0 floating!)
        make_box(f"Chassis_TankOutrigger_{side}", size=(0.16, 0.56, 0.12),
                 location=(sgn * 0.38, -0.68, 0.245), bevel=0.006,
                 mat_name="chassis_dark_steel", col=col, parent=root)

    # 4 массивные поперечины рамы + защитная нижняя плита (брюхо погрузчика на Z_BELLY = 0.145!)
    for ci, (yc, wy, hc) in enumerate([
        (+0.18, 0.14, 0.11),
        (-0.22, 0.12, 0.09),
        (-0.88, 0.16, 0.11),
        (-1.14, 0.18, 0.12),
    ]):
        make_box(f"Chassis_Crossmember_{ci+1}", size=(0.74, wy, hc),
                 location=(0.0, yc, 0.205), bevel=0.006,
                 mat_name="chassis_dark_steel", col=col, parent=root)

    # Передняя защитная плита с центральным окном обзора аксиально-поршневого гидронасоса снизу (17_underbody!)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Chassis_BellySkidRail_{side}", size=(0.18, 0.56, 0.022),
                 location=(sgn * 0.24, -0.04, S.Z_BELLY + 0.011), bevel=0.004,
                 mat_name="chassis_dark_steel", col=col, parent=root)
    # Задняя поперечная защита за масляным поддоном
    make_box("Chassis_BellySkidPlate_R", size=(0.62, 0.28, 0.020),
             location=(0.0, -0.96, S.Z_BELLY + 0.015), bevel=0.004,
             mat_name="chassis_dark_steel", col=col, parent=root)

    # ПРОМЫШЛЕННЫЙ ГЛУШИТЕЛЬ В КОРМЕ РАМЫ/ПРОТИВОВЕСА + ТРУБА К ВЕРТИКАЛЬНОМУ ВЫХЛОПУ!
    make_cylinder("Exhaust_Muffler_Can", radius=0.088, depth=0.38, segments=22, axis="X",
                  location=(+0.12, -1.24, 0.46), bevel=0.012,
                  mat_name="exhaust_matte_black", col=col, parent=root)
    # Соединительный патрубок от глушителя вверх к основанию вертикальной выхлопной трубы (0.28, -1.48, 0.88)!
    pts_muf_up = [
        (+0.26, -1.24, 0.48),
        (+0.28, -1.36, 0.62),
        (+0.28, -1.48, 0.90),
    ]
    make_tube_along_points("Exhaust_Muffler_To_VerticalPipe", pts_muf_up, radius=0.024, segments=14, samples=16,
                           mat_name="exhaust_matte_black", col=col, parent=root)


def _build_front_drive_axle_and_brakes(col, root):
    """
    Строит чугунную балку переднего ведущего моста (Y = +0.275, Z = 0.330)
    и детализированные передние барабанно-дисковые тормоза (`09_wheel_brake.jpg`).
    """
    yf, zf = S.Y_AXLE_F, S.Z_AXLE_F
    # Центральный чугунный корпус ведущего моста (внутри в коллекции 07 стоят 2 гидромотора!)
    make_cylinder("FrontAxle_MainTube", radius=0.098, depth=0.72, segments=26, axis="X",
                  location=(0.0, yf, zf), bevel=0.008,
                  mat_name="chassis_cast_iron", col=col, parent=root)
    # 2 силовых фланца-цапфы с проушинами для шарнирного крепления мачты (физически стыкуются с Mast_AxleMountEar!)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_cylinder(f"FrontAxle_MastBoss_{side}", radius=0.072, depth=0.105, segments=20, axis="X",
                      location=(sgn * S.MAST_OUTER_HW, yf + 0.065, zf),
                      mat_name="chassis_cast_iron", col=col, parent=root)
        # Тормозной щит + чугунный оребрённый тормозной барабан-диск Ø0.312 м + суппорт (хорошо виден на 09_wheel_brake!)
        xb_drum = sgn * (S.F_HALF_TRACK - 0.102)  # ±0.393 (чётко виден из-за внутренней стороны шины и сквозь спицы!)
        make_cylinder(f"FrontBrake_BackingPlate_{side}", radius=0.156, depth=0.016, segments=28, axis="X",
                      location=(xb_drum - sgn * 0.028, yf, zf), bevel=0.003,
                      mat_name="chassis_dark_steel", col=col, parent=root)
        make_cylinder(f"FrontBrake_DrumDisc_{side}", radius=0.155, depth=0.052, segments=32, axis="X",
                      location=(xb_drum, yf, zf), bevel=0.005,
                      mat_name="machined_steel", col=col, parent=root)
        # Вентиляционные рёбра тормозного барабана + массивный гидравлический суппорт спереди-сверху!
        make_hollow_cylinder(f"FrontBrake_CoolingRing_{side}", r_outer=0.162, r_inner=0.148,
                             depth=0.026, segments=32, axis="X",
                             location=(xb_drum, yf, zf), mat_name="chassis_cast_iron", col=col, parent=root)
        make_box(f"FrontBrake_Caliper_{side}", size=(0.068, 0.098, 0.132),
                 location=(xb_drum - sgn * 0.006, yf + 0.115, zf + 0.072),
                 rotation=(math.radians(-30.0), 0.0, 0.0), bevel=0.009,
                 mat_name="cast_aluminum", col=col, parent=root)
        # Жёсткая медная тормозная трубка к цилиндру тормоза
        make_tube_along_points(
            f"FrontBrake_HydLine_{side}",
            [(xb_drum - sgn * 0.02, yf + 0.11, zf + 0.11),
             (sgn * 0.25, yf + 0.05, zf + 0.13),
             (sgn * 0.14, yf - 0.14, zf + 0.12)],
            radius=0.006, segments=8, samples=12, mat_name="copper", col=col, parent=root
        )
        # Ступичная полуось соединения тормозного барабана с колесом
        make_cylinder(f"FrontAxle_StubShaft_{side}", radius=0.056, depth=0.12, segments=20, axis="X",
                      location=(sgn * (S.F_HALF_TRACK - 0.03), yf, zf),
                      mat_name="forged_steel", col=col, parent=root)


def _build_rear_steering_axle(col, root):
    """
    Строит ЗАДНИЙ УПРАВЛЯЕМЫЙ КАЧАЮЩИЙСЯ ПОВОРОТНЫЙ МОСТ-БАЛКУ (`Y = -1.375`, `Z = 0.265`)
    с ЦЕНТРАЛЬНЫМ ГИДРОЦИЛИНДРОМ РУЛЕВОГО УПРАВЛЕНИЯ, хромированными штоками,
    поворотными шкворнями и цапфами (поворот на ±65°!) — ключевой узел `17_underbody.jpg`!
    """
    yr, zr = S.Y_AXLE_R, S.Z_AXLE_R  # -1.375, 0.265

    # 1. Центральный продольный палец качания моста + 2 опоры-сайлентблока на раме/противовесе!
    for dy_p, ptag in ((+0.135, "F"), (-0.135, "R")):
        make_box(f"RearAxle_PivotMount_{ptag}", size=(0.14, 0.075, 0.18),
                 location=(0.0, yr + dy_p, zr + 0.11), bevel=0.008,
                 mat_name="chassis_cast_iron", col=col, parent=root)
    make_cylinder("RearAxle_CenterTrunnionPin", radius=0.034, depth=0.34, segments=20, axis="Y",
                  location=(0.0, yr, zr + 0.075), mat_name="machined_steel", col=col, parent=root)

    # 2. Массивная литая чугунная поворотная балка-мост (от X=-0.355 до X=+0.355!)
    make_box("RearAxle_CastBeam_Center", size=(0.56, 0.165, 0.125),
             location=(0.0, yr, zr + 0.045), bevel=0.016,
             mat_name="chassis_cast_iron", col=col, parent=root)
    for sgn, side in ((-1, "L"), (1, "R")):
        # Наклонные плечи балки к шкворневым вилкам на X = ±0.355
        make_beam(f"RearAxle_BeamArm_{side}",
                  (sgn * 0.24, yr, zr + 0.045), (sgn * 0.355, yr, zr + 0.010),
                  width=0.095, height=0.115, bevel=0.010,
                  mat_name="chassis_cast_iron", col=col, parent=root)
        # Верхняя и нижняя проушины поворотного шкворня (Kingpin Yoke!)
        for dz_y, ytag in ((+0.078, "Top"), (-0.078, "Bot")):
            make_box(f"RearAxle_KingpinYoke_{side}_{ytag}", size=(0.088, 0.092, 0.034),
                     location=(sgn * 0.375, yr, zr + dz_y), bevel=0.006,
                     mat_name="chassis_cast_iron", col=col, parent=root)
        # Вертикальный стальной шкворень (Kingpin) поворотного кулака!
        make_cylinder(f"RearAxle_Kingpin_{side}", radius=0.022, depth=0.195, segments=18, axis="Z",
                      location=(sgn * 0.385, yr, zr), bevel=0.003,
                      mat_name="machined_steel", col=col, parent=root)

    # 3. ЦЕНТРАЛЬНЫЙ ДВУХСТОРОННИЙ ГИДРОЦИЛИНДР РУЛЕВОГО УПРАВЛЕНИЯ (вдоль балки моста!)
    make_cylinder("RearSteer_Cyl_Barrel", radius=0.044, depth=0.40, segments=24, axis="X",
                  location=(0.0, yr - 0.025, zr - 0.018), bevel=0.006,
                  mat_name="mast_graphite_steel", col=col, parent=root)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_cylinder(f"RearSteer_Cyl_EndCap_{side}", radius=0.050, depth=0.038, segments=20, axis="X",
                      location=(sgn * 0.205, yr - 0.025, zr - 0.018), bevel=0.004,
                      mat_name="machined_steel", col=col, parent=root)
        # Гидравлические шланги рулевого управления (от орбитрола вперёд к раме!)
        make_cylinder(f"RearSteer_Fitting_{side}", radius=0.010, depth=0.034, segments=12, axis="Y",
                      location=(sgn * 0.16, yr + 0.025, zr - 0.018),
                      mat_name="hydraulic_bronze", col=col, parent=root)
        make_tube_along_points(
            f"RearSteer_HydHose_{side}",
            [(sgn * 0.16, yr + 0.038, zr - 0.018),
             (sgn * 0.18, yr + 0.28, zr + 0.03),
             (sgn * 0.24, -0.82, 0.24)],
            radius=0.009, segments=8, samples=14, mat_name="hydraulic_hose", col=col, parent=root
        )

    # Подвижный двухсторонний хромированный шток центрального рулевого цилиндра!
    steer_rod_piv = make_empty("RearSteer_CylRod_Pivot", location=(0.0, yr - 0.025, zr - 0.018),
                               col=col, parent=root, size=0.06)
    make_cylinder("RearSteer_ChromeRod_Main", radius=0.022, depth=0.68, segments=18, axis="X",
                  location=(0.0, 0.0, 0.0), mat_name="hydraulic_chrome", col=col, parent=steer_rod_piv)
    # 2 короткие шарнирные серьги связи штока с поворотными кулаками
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"RearSteer_TieLink_{side}", size=(0.085, 0.032, 0.036),
                 location=(sgn * 0.345, +0.012, +0.008), bevel=0.004,
                 mat_name="forged_steel", col=col, parent=steer_rod_piv)

    return steer_rod_piv


def build_chassis_and_wheels(root):
    """
    Собирает монокок-раму, передний ведущий мост с тормозами, задний рулевой мост
    с центральным рулевым гидроцилиндром и 4 промышленных колеса суперэластик.
    Возвращает словарь пивотов для драйверов steer_angle_deg и wheel_spin_deg.
    """
    col_ch = get_or_create_collection("03_Chassis_Axles_Brakes")
    col_wh = get_or_create_collection("04_Wheels_Superelastic")

    _build_monocoque_chassis_frame(col_ch, root)
    _build_front_drive_axle_and_brakes(col_ch, root)
    steer_rod_piv = _build_rear_steering_axle(col_ch, root)

    pivots = {
        "RearSteer_Rod": steer_rod_piv,
    }

    # =========================================================================
    # 1. ПЕРЕДНИЕ ВЕДУЩИЕ КОЛЁСА 7.00-12 (Ø0.66 м, НЕ ПОВОРАЧИВАЮТСЯ, КРУПНЕЕ ЗАДНИХ!)
    # =========================================================================
    for sgn, side in ((-1, "FL"), (1, "FR")):
        spin = make_empty(f"Wheel_{side}_Spin", location=(sgn * S.F_HALF_TRACK, S.Y_AXLE_F, S.Z_AXLE_F),
                          col=col_wh, parent=root, size=0.09)
        _build_industrial_wheel(
            f"Wheel_{side}", outer_r=S.F_TIRE_R, rim_r=S.F_RIM_R, width=S.F_TIRE_W,
            is_front=True, sgn_x=sgn, col=col_wh, parent_spin=spin
        )
        pivots[f"Wheel_{side}_Spin"] = spin

    # =========================================================================
    # 2. ЗАДНИЕ РУЛЕВЫЕ КОЛЁСА 6.00-9 (Ø0.53 м, ПОВОРОТ ОТ steer_angle_deg ДО ±65°!)
    # =========================================================================
    for sgn, side in ((-1, "RL"), (1, "RR")):
        # Пивот поворота прямо на оси шкворня (X = ±0.385, Y = -1.375, Z = 0.265)!
        steer = make_empty(f"Wheel_{side}_Steer", location=(sgn * 0.385, S.Y_AXLE_R, S.Z_AXLE_R),
                           col=col_wh, parent=root, size=0.08)
        # Поворотный кулак (Knuckle) с рычагом рулевой тяги и ступичной цапфой!
        make_box(f"RearKnuckle_Body_{side}", size=(0.068, 0.084, 0.132),
                 location=(0.0, 0.0, 0.0), bevel=0.008,
                 mat_name="forged_steel", col=col_ch, parent=steer)
        make_box(f"RearKnuckle_SteerArm_{side}", size=(0.042, 0.065, 0.036),
                 location=(-sgn * 0.025, -0.022, -0.015), bevel=0.004,
                 mat_name="forged_steel", col=col_ch, parent=steer)
        make_cylinder(f"RearKnuckle_Spindle_{side}", radius=0.034, depth=0.085, segments=18, axis="X",
                      location=(sgn * 0.042, 0.0, 0.0), mat_name="machined_steel", col=col_ch, parent=steer)

        # Пивот вращения колеса (смещён от шкворня к колее ±0.445 -> dx = ±0.060!)
        spin = make_empty(f"Wheel_{side}_Spin", location=(sgn * (S.R_HALF_TRACK - 0.385), 0.0, 0.0),
                          col=col_wh, parent=steer, size=0.08)
        _build_industrial_wheel(
            f"Wheel_{side}", outer_r=S.R_TIRE_R, rim_r=S.R_RIM_R, width=S.R_TIRE_W,
            is_front=False, sgn_x=sgn, col=col_wh, parent_spin=spin
        )
        pivots[f"Wheel_{side}_Steer"] = steer
        pivots[f"Wheel_{side}_Spin"] = spin

    return pivots
