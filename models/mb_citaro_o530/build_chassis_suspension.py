# -*- coding: utf-8 -*-
"""
Низкопольное автобусное шасси Mercedes-Benz Citaro O 530 (1998):
- 12-метровая стальная пространственная ферменная рама днища (2 продольных лонжерона + 15 поперечин + укосины);
- Передняя низкопольная балка/независимая ось ZF RL 85 E с 2 массивными пневмобаллонами,
  2 амортизаторами, рулевой тягой, гидроусилителем и стабилизатором;
- Задний ПОРТАЛЬНЫЙ ведущий мост ZF AV 132 (пониженная центральная балка для ровного низкого пола Z=0.34 м,
  смещённый влево X=-0.36 м корпус дифференциала и 2 вертикальных портальных редуктора на концах!)
  + 4 пневмобаллона + 4 амортизатора + реактивные тяги и тяга Панара;
- 4 синих стальных ресивера сжатого воздуха (пневмотормоза и пневмоподвеска ECAS!) + осушитель;
- Алюминиевый топливный бак 300 л, отсек 2 аккумуляторов 24V и выхлопная система с задним глушителем!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, create_mesh_object,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
)


def _make_air_spring_bellows(name, x, y, z_bot, z_top, col, parent):
    """Строит реалистичный гофрированный пневмобаллон автобусной подвески (2-секционная резиновая подушка)."""
    h = z_top - z_bot
    zm = 0.5 * (z_bot + z_top)
    # Нижняя и верхняя стальные опорные чашки (пристыкованы к мосту и раме!)
    make_cylinder(f"{name}_BotPlate", radius=0.145, depth=0.032, segments=24, axis="Z",
                  location=(x, y, z_bot + 0.012), mat_name="chassis_frame_grey", col=col, parent=parent)
    make_cylinder(f"{name}_TopPlate", radius=0.155, depth=0.032, segments=24, axis="Z",
                  location=(x, y, z_top - 0.012), mat_name="chassis_frame_grey", col=col, parent=parent)
    # Профилированный резиновый пневмобаллон с талией-пояском посередине
    bm = bmesh.new()
    n_ang = 28
    n_z = 12
    rings = []
    for j in range(n_z):
        tz = j / (n_z - 1)
        z = (z_bot + 0.022) + (h - 0.044) * tz
        bulge = 0.140 + 0.032 * abs(math.sin(tz * 2.0 * math.pi)) - 0.012 * math.exp(-((tz - 0.5) / 0.12) ** 2)
        ring = []
        for k in range(n_ang):
            a = 2.0 * math.pi * k / n_ang
            ring.append(bm.verts.new((x + bulge * math.cos(a), y + bulge * math.sin(a), z)))
        rings.append(ring)
    for j in range(n_z - 1):
        for k in range(n_ang):
            k2 = (k + 1) % n_ang
            bm.faces.new((rings[j][k], rings[j][k2], rings[j + 1][k2], rings[j + 1][k]))
    create_mesh_object(f"{name}_Bellows", bm, mat_name="air_bellows_rubber", col=col, parent=parent,
                       smooth=True, edge_split_deg=45.0)
    # Стальное стяжное кольцо по центру пневмоподушки
    make_hollow_cylinder(f"{name}_MidRing", r_outer=0.142, r_inner=0.125, depth=0.018,
                         segments=28, axis="Z", location=(x, y, zm),
                         mat_name="machined_steel", col=col, parent=parent)


def _build_spaceframe_underbody(col, parent):
    """12-метровая ферменная пространственная рама днища Citaro O 530 (видна снизу на 17_underbody.jpg!)."""
    # 2 главных продольных лонжерона от переднего бампера до заднего моторного подрамника
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Chassis_MainRail_{tag}", size=(0.11, 11.45, 0.095),
                 location=(sx * 0.56, 0.02, 0.265), bevel=0.008,
                 mat_name="chassis_frame_grey", col=col, parent=parent)
        # Наружные боковые силовые швеллеры под порогами (между арками)
        make_box(f"Chassis_SideSillBeam_{tag}_Mid", size=(0.085, 4.65, 0.075),
                 location=(sx * 1.12, 0.35, 0.275), mat_name="chassis_black", col=col, parent=parent)
        make_box(f"Chassis_SideSillBeam_{tag}_Front", size=(0.085, 1.85, 0.075),
                 location=(sx * 1.10, 4.82, 0.275), mat_name="chassis_black", col=col, parent=parent)
        make_box(f"Chassis_SideSillBeam_{tag}_Rear", size=(0.085, 2.55, 0.075),
                 location=(sx * 1.10, -4.55, 0.275), mat_name="chassis_black", col=col, parent=parent)

    # 15 тяжёлых поперечных балок (crossmembers) вдоль всех 11.95 м
    cross_ys = [5.68, 4.85, 4.02, 3.27, 2.52, 1.72, 0.90, 0.12, -0.68, -1.48, -2.02, -3.14, -3.95, -4.75, -5.68]
    for idx, yc in enumerate(cross_ys):
        w_c = 1.24 if abs(yc - S.Y_FRONT_AXLE) < 0.55 or abs(yc - S.Y_REAR_AXLE) < 0.55 else 2.26
        make_box(f"Chassis_Crossmember_{idx:02d}", size=(w_c, 0.085, 0.082),
                 location=(0.0, yc, 0.268), bevel=0.006,
                 mat_name="chassis_frame_grey", col=col, parent=parent)

    # Диагональные ферменные раскосы в базе (между передней и задней осью!)
    diag_pairs = [(2.52, 1.72), (1.72, 0.90), (0.90, 0.12), (0.12, -0.68), (-0.68, -1.48)]
    for idx, (y0, y1) in enumerate(diag_pairs):
        make_tube_along_points(f"Chassis_DiagBraceA_{idx}", [(-0.56, y0, 0.262), (0.56, y1, 0.262)],
                               radius=0.022, segments=8, samples=4, mat_name="chassis_black", col=col, parent=parent)
        make_tube_along_points(f"Chassis_DiagBraceB_{idx}", [(0.56, y0, 0.262), (-0.56, y1, 0.262)],
                               radius=0.022, segments=8, samples=4, mat_name="chassis_black", col=col, parent=parent)


def _build_front_axle_zf_rl85(col, parent):
    """Передняя низкопольная ось ZF RL 85 E с 2 пневмобаллонами, рулевой трапецией и амортизаторами."""
    yf = S.Y_FRONT_AXLE  # +3.270 м
    # Пониженная центральная балка передней оси (изгибается вниз под низким полом до Z=0.22 м!)
    make_tube_along_points(
        "FrontAxle_ZF_RL85_Beam",
        [(-0.88, yf, 0.45), (-0.72, yf, 0.30), (-0.42, yf, 0.23),
         ( 0.00, yf, 0.23), ( 0.42, yf, 0.23), ( 0.72, yf, 0.30), ( 0.88, yf, 0.45)],
        radius=0.062, segments=14, samples=20, mat_name="forged_steel", col=col, parent=parent
    )
    # Рулевая поперечная тяга + гидроусилитель руля ZF Servocom
    make_cylinder("FrontAxle_TieRod", radius=0.020, depth=1.68, axis="X",
                  location=(0.0, yf - 0.14, 0.28), mat_name="machined_steel", col=col, parent=parent)
    make_cylinder("FrontAxle_PowerSteering_Gear", radius=0.055, depth=0.38, axis="Y",
                  location=(-0.54, yf + 0.38, 0.32), mat_name="cast_iron_block", col=col, parent=parent)
    make_tube_along_points("FrontAxle_DragLink", [(-0.54, yf + 0.28, 0.30), (-0.82, yf - 0.05, 0.34)],
                           radius=0.018, segments=8, samples=6, mat_name="machined_steel", col=col, parent=parent)

    # 2 пневмобаллона, 2 амортизатора и 4 продольные реактивные тяги передней оси
    for sx, tag in [(-1, "L"), (1, "R")]:
        # Опорная траверса пневмобаллона на оси
        make_box(f"FrontAxle_BellowsBeam_{tag}", size=(0.24, 0.32, 0.055),
                 location=(sx * 0.64, yf, 0.285), mat_name="chassis_frame_grey", col=col, parent=parent)
        _make_air_spring_bellows(f"Front_AirSpring_{tag}", sx * 0.64, yf, 0.30, 0.62, col, parent)
        # Верхний кронштейн подушки в арку/лонжерон (0 floating!)
        make_box(f"Front_AirSpring_TopTower_{tag}", size=(0.34, 0.34, 0.14),
                 location=(sx * 0.64, yf, 0.68), mat_name="chassis_frame_grey", col=col, parent=parent)
        # Телескопический амортизатор
        make_cylinder(f"Front_Shock_{tag}", radius=0.028, depth=0.42, axis="Z",
                      location=(sx * 0.72, yf + 0.22, 0.48), rotation=(0.14, 0.0, 0.0),
                      mat_name="livery_drivesim_blue", col=col, parent=parent)
        # Продольные рычаги (верхний и нижний) от оси к лонжеронам рамы
        make_tube_along_points(f"Front_RadiusArm_Low_{tag}",
                               [(sx * 0.60, yf, 0.26), (sx * 0.56, yf - 0.74, 0.265)],
                               radius=0.024, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent)
        make_tube_along_points(f"Front_RadiusArm_Up_{tag}",
                               [(sx * 0.58, yf, 0.34), (sx * 0.56, yf + 0.72, 0.28)],
                               radius=0.022, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent)

    # Стабилизатор поперечной устойчивости передней оси
    make_tube_along_points(
        "Front_AntiRollBar",
        [(-0.62, yf, 0.28), (-0.58, yf - 0.42, 0.24), (0.58, yf - 0.42, 0.24), (0.62, yf, 0.28)],
        radius=0.020, segments=10, samples=16, mat_name="chassis_black", col=col, parent=parent
    )


def _build_rear_portal_axle_zf_av132(col, parent):
    """
    Культовый ЗАДНИЙ ПОРТАЛЬНЫЙ ВЕДУЩИЙ МОСТ ZF AV 132:
    - Глубоко опущенная П-образная балка (Z=0.22 м) для 100% низкого пола по проходу!
    - Смещённый ВЛЕВО (X = -0.36 м) корпус гипоидного дифференциала (выровнен с АКПП и OM 906 hLA!);
    - 2 вертикальных литых портальных редуктора на концах балки, поднимающих ось к ступицам (Z=0.48 м!);
    - 4 мощных пневмобаллона (2 впереди + 2 позади моста на продольных Н-образных балках!),
      4 амортизатора и А-образная реактивная тяга!
    """
    yr = S.Y_REAR_AXLE  # -2.575 м

    # 1. Опущенная горизонтальная балка портального моста (X = -0.64..+0.64, Z = 0.235 м!)
    make_box("RearPortal_DroppedBeam", size=(1.32, 0.21, 0.16),
             location=(0.0, yr, 0.235), bevel=0.024,
             mat_name="cast_iron_block", col=col, parent=parent)

    # 2. Смещённый влево (X = -0.36 м!) редуктор дифференциала ZF AV 132 + входной фланец хвостовика
    make_cylinder("RearPortal_DiffHousing", radius=0.165, depth=0.26, segments=28, axis="X",
                  location=(S.X_ENG, yr, 0.285), bevel=0.025,
                  mat_name="cast_iron_block", col=col, parent=parent)
    make_cylinder("RearPortal_PinionNose", radius=0.088, depth=0.26, segments=22, axis="Y",
                  location=(S.X_ENG, yr - 0.16, S.Z_PORTAL_DIFF), bevel=0.010,
                  mat_name="cast_iron_block", col=col, parent=parent)
    make_cylinder("RearPortal_InputFlange", radius=0.092, depth=0.028, segments=24, axis="Y",
                  location=(S.X_ENG, yr - 0.29, S.Z_PORTAL_DIFF),
                  mat_name="machined_steel", col=col, parent=parent)

    # 3. Вертикальные портальные шестерёнчатые редукторы по обоим бортам (поднимают привод с Z=0.235 на Z=0.480!)
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"RearPortal_DropBox_{tag}", size=(0.155, 0.24, 0.36),
                 location=(sx * 0.62, yr, 0.365), bevel=0.028,
                 mat_name="cast_iron_block", col=col, parent=parent)
        # Цапфа полуоси к спаренным задним колёсам и тормозному суппорту
        make_cylinder(f"RearPortal_SpindleTube_{tag}", radius=0.082, depth=0.28, segments=24, axis="X",
                      location=(sx * 0.76, yr, S.TIRE_RADIUS),
                      mat_name="forged_steel", col=col, parent=parent)

        # Продольная Н-образная несущая балка для 2 пневмобаллонов (передний + задний на каждой стороне!)
        make_box(f"RearPortal_AirSpringBeam_{tag}", size=(0.20, 1.18, 0.085),
                 location=(sx * 0.56, yr, 0.245), bevel=0.012,
                 mat_name="chassis_frame_grey", col=col, parent=parent)

        # 2 пневмобаллона на сторону (итого 4 задних пневмобаллона!) + опоры в раму
        for dy_b, btag in [(0.48, "F"), (-0.48, "R")]:
            _make_air_spring_bellows(f"Rear_AirSpring_{tag}_{btag}", sx * 0.56, yr + dy_b, 0.28, 0.66, col, parent)
            make_box(f"Rear_AirSpring_TopMount_{tag}_{btag}", size=(0.30, 0.30, 0.14),
                     location=(sx * 0.56, yr + dy_b, 0.72), mat_name="chassis_frame_grey", col=col, parent=parent)
            # Амортизатор рядом с каждой пневмоподушкой
            make_cylinder(f"Rear_Shock_{tag}_{btag}", radius=0.028, depth=0.44, axis="Z",
                          location=(sx * 0.44, yr + dy_b * 1.15, 0.46),
                          mat_name="livery_drivesim_blue", col=col, parent=parent)

        # Нижние продольные реактивные тяги к раме
        make_tube_along_points(f"Rear_LowerTorqueRod_{tag}",
                               [(sx * 0.56, yr + 0.08, 0.23), (sx * 0.56, yr + 0.96, 0.265)],
                               radius=0.026, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent)

    # Верхняя V-образная (А-образная) реактивная тяга фиксации портального моста
    make_tube_along_points("Rear_V_TorqueRod_L", [(-0.08, yr, 0.30), (-0.54, yr + 0.78, 0.275)],
                           radius=0.024, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent)
    make_tube_along_points("Rear_V_TorqueRod_R", [( 0.08, yr, 0.30), ( 0.54, yr + 0.78, 0.275)],
                           radius=0.024, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent)


def _build_air_tanks_fuel_batteries_exhaust(col, parent):
    """
    4 стальных ресивера пневмотормозов (синие!), 300-литровый алюминиевый бак ДТ,
    отсек 2 аккумуляторов 24V и задний глушитель выхлопа OM 906 hLA!
    """
    # 1. 4 стальных ресивера сжатого воздуха (10 bar, синие с кронштейнами к раме!)
    air_tanks = [
        ("AirTank_Circuit1", -0.22,  1.25, 0.205, 0.105, 0.92),
        ("AirTank_Circuit2",  0.18,  1.25, 0.205, 0.105, 0.92),
        ("AirTank_ParkBrake",-0.22, -0.95, 0.205, 0.105, 0.88),
        ("AirTank_AirSusp",   0.18, -0.95, 0.205, 0.105, 0.88),
    ]
    for tname, tx, ty, tz, rad, ln in air_tanks:
        make_cylinder(tname, radius=rad, depth=ln, segments=24, axis="Y",
                      location=(tx, ty, tz), bevel=0.028,
                      mat_name="air_tank_blue", col=col, parent=parent)
        # 2 стальных хомута крепления к поперечинам рамы (0 floating!)
        for dy in (-ln * 0.30, ln * 0.30):
            make_box(f"{tname}_Strap_{'F' if dy > 0 else 'R'}", size=(rad * 2.15, 0.032, 0.14),
                     location=(tx, ty + dy, tz + 0.055), mat_name="chassis_black", col=col, parent=parent)

    # Блок осушителя воздуха WABCO и пневмомагистрали вдоль лонжеронов
    make_cylinder("Wabco_AirDryer", radius=0.068, depth=0.22, segments=20, axis="Z",
                  location=(-0.56, -1.55, 0.20), mat_name="machined_aluminum", col=col, parent=parent)
    make_tube_along_points("AirLine_MainSupply",
                           [(-0.56, -4.90, 0.26), (-0.42, -1.55, 0.24), (-0.22, -0.95, 0.23), (-0.22, 1.25, 0.23), (-0.50, 3.27, 0.26)],
                           radius=0.012, segments=8, samples=16, mat_name="wire_red", col=col, parent=parent)

    # 2. Алюминиевый топливный бак ДТ (300 л, справа впереди средней двери!)
    make_box("Diesel_FuelTank_300L", size=(0.68, 1.18, 0.34),
             location=(0.82, 1.65, 0.42), bevel=0.035,
             mat_name="fuel_tank_alu", col=col, parent=parent)
    for dy in (-0.36, 0.36):
        make_box(f"Diesel_FuelTank_Strap_{'F' if dy > 0 else 'R'}", size=(0.71, 0.042, 0.37),
                 location=(0.82, 1.65 + dy, 0.41), mat_name="chassis_black", col=col, parent=parent)

    # 3. Отсек 2 тяжёлых автобусных АКБ (2x12V = 24V!) за левым сервисным люком (open_door_RR!)
    make_box("Battery_Tray_Frame", size=(0.48, 0.78, 0.045),
             location=(-0.98, 1.65, 0.36), mat_name="chassis_frame_grey", col=col, parent=parent)
    for idx, yb in enumerate([1.46, 1.84]):
        make_box(f"Battery_12V_{idx}", size=(0.40, 0.30, 0.24),
                 location=(-0.98, yb, 0.50), bevel=0.012,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_cylinder(f"Battery_TermPos_{idx}", radius=0.014, depth=0.035, axis="Z",
                      location=(-1.10, yb - 0.08, 0.63), mat_name="wire_red", col=col, parent=parent)
        make_cylinder(f"Battery_TermNeg_{idx}", radius=0.014, depth=0.035, axis="Z",
                      location=(-1.10, yb + 0.08, 0.63), mat_name="chassis_black", col=col, parent=parent)

    # 4. Массивная выхлопная система OM 906 hLA (глушитель-банка сзади справа + выхлопная труба!)
    make_cylinder("Exhaust_Muffler_Main", radius=0.145, depth=0.88, segments=28, axis="Y",
                  location=(0.72, -5.28, 0.42), bevel=0.025,
                  mat_name="exhaust_steel", col=col, parent=parent)
    for dy in (-0.28, 0.28):
        make_box(f"Exhaust_Muffler_Bracket_{'F' if dy > 0 else 'R'}", size=(0.34, 0.035, 0.22),
                 location=(0.72, -5.28 + dy, 0.52), mat_name="chassis_black", col=col, parent=parent)
    # Приёмная труба от турбины OM 906 к глушителю
    make_tube_along_points(
        "Exhaust_Downpipe_TurboToMuffler",
        [(S.X_ENG + 0.28, -5.32, 0.88), (0.35, -5.38, 0.72), (0.68, -5.38, 0.52), (0.72, -5.12, 0.42)],
        radius=0.044, segments=14, samples=18, mat_name="exhaust_cast_iron", col=col, parent=parent
    )
    # Выхлопной патрубок наружу вниз-назад под левым/правым краем кормы
    make_tube_along_points(
        "Exhaust_Tailpipe_Exit",
        [(0.72, -5.68, 0.42), (0.88, -5.82, 0.30), (1.02, -5.88, 0.25)],
        radius=0.046, segments=14, samples=12, mat_name="exhaust_steel", col=col, parent=parent
    )


def build_chassis_and_suspension(root):
    """Главная функция сборки всего 12-метрового низкопольного шасси и пневмоподвески."""
    col = get_or_create_collection("05_Chassis_AirSusp_PortalAxle")
    _build_spaceframe_underbody(col, root)
    _build_front_axle_zf_rl85(col, root)
    _build_rear_portal_axle_zf_av132(col, root)
    _build_air_tanks_fuel_batteries_exhaust(col, root)
