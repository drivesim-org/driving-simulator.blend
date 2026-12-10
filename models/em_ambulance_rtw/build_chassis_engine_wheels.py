# -*- coding: utf-8 -*-
"""
Построение шасси, рамы, подвески, трансмиссии, моторного отсека (5-цилиндровый
турбодизель 2.9 TD класса OM602 под открываемым капотом) и 4 коммерческих колёс
(Wheel_FL, Wheel_FR, Wheel_RL, Wheel_RR с пивотами поворота и вращения и дисковыми тормозами)
для немецкого Koffer-RTW.
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, make_coil_spring, assign_planar_uv,
)


def _build_tire_mesh(name, col, parent):
    """Коммерческая грузовая шина 225/70 R15C (Ø716 мм, 4 продольные канавки протектора)."""
    r_rim = S.RIM_RADIUS - 0.002
    r_out = S.TIRE_RADIUS
    hw = S.TIRE_WIDTH * 0.5
    n_ang = 52
    prof = [
        (-hw * 0.84, r_rim),
        (-hw * 0.96, r_rim + 0.040),
        (-hw * 1.00, r_rim + 0.088),
        (-hw * 0.94, r_out - 0.028),
        (-hw * 0.82, r_out - 0.005),
        (-hw * 0.62, r_out),
        (-hw * 0.54, r_out - 0.006),
        (-hw * 0.46, r_out),
        (-hw * 0.18, r_out),
        (-hw * 0.12, r_out - 0.0065),
        (-hw * 0.06, r_out),
        ( hw * 0.06, r_out),
        ( hw * 0.12, r_out - 0.0065),
        ( hw * 0.18, r_out),
        ( hw * 0.46, r_out),
        ( hw * 0.54, r_out - 0.006),
        ( hw * 0.62, r_out),
        ( hw * 0.82, r_out - 0.005),
        ( hw * 0.94, r_out - 0.028),
        ( hw * 1.00, r_rim + 0.088),
        ( hw * 0.96, r_rim + 0.040),
        ( hw * 0.84, r_rim),
    ]
    grid = []
    for k in range(n_ang):
        a = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(a), math.sin(a)
        grid.append([Vector((px, pr * ca, pr * sa)) for (px, pr) in prof])
    return create_mesh_object(name, build_grid_bmesh(grid, closed_u=True, closed_v=True),
                              mat_name="tire_rubber", col=col, parent=parent,
                              smooth=True, edge_split_deg=45.0)


def _build_commercial_steel_rim(prefix, side, col, parent):
    """Усиленный 15" штампованный стальной диск фургона (12 вентиляционных отверстий + колпак + 5 болтов)."""
    s = side
    r_rim = S.RIM_RADIUS
    hw = S.TIRE_WIDTH * 0.44
    n_ang = 48

    # Обод диска
    barrel_prof = [
        (-s * hw,        r_rim),
        (-s * hw,        r_rim - 0.015),
        (-s * hw * 0.50, r_rim - 0.024),
        ( s * hw * 0.50, r_rim - 0.024),
        ( s * hw * 0.88, r_rim - 0.010),
        ( s * hw,        r_rim - 0.004),
        ( s * hw,        r_rim + 0.004),
        (-s * hw,        r_rim + 0.004),
    ]
    g_bar = [[Vector((px, pr * math.cos(2.0 * math.pi * k / n_ang), pr * math.sin(2.0 * math.pi * k / n_ang)))
              for (px, pr) in barrel_prof] for k in range(n_ang)]
    create_mesh_object(f"{prefix}_SteelBarrel", build_grid_bmesh(g_bar, closed_u=True, closed_v=True),
                       mat_name="steel_wheel_silver", col=col, parent=parent, smooth=True, edge_split_deg=38.0)

    # Центральная штампованная тарелка + наружное кольцо + 12 перемычек (реальные окна вентиляции!)
    x_dish = s * (hw - 0.028)
    make_cylinder(f"{prefix}_CenterDish", radius=0.122, depth=0.022, segments=32, axis="X",
                  location=(x_dish, 0.0, 0.0), bevel=0.005,
                  mat_name="steel_wheel_silver", col=col, parent=parent)
    make_hollow_cylinder(f"{prefix}_OuterDishRing", r_outer=r_rim - 0.012, r_inner=0.154, depth=0.018,
                         segments=36, axis="X", location=(x_dish, 0.0, 0.0),
                         mat_name="steel_wheel_silver", col=col, parent=parent)
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        rm = 0.138
        make_box(f"{prefix}_SpokeWeb_{k}", size=(0.016, 0.022, 0.044),
                 location=(x_dish, rm * math.cos(ang), rm * math.sin(ang)),
                 rotation=(ang + math.pi * 0.5, 0.0, 0.0), bevel=0.002,
                 mat_name="steel_wheel_silver", col=col, parent=parent)

    # Центральный чёрный защитный колпак ступицы + 5 колёсных болтов + вентиль
    make_cylinder(f"{prefix}_HubCap", radius=0.046, r_top=0.036, depth=0.036, segments=22, axis="X",
                  location=(x_dish + s * 0.016, 0.0, 0.0),
                  mat_name="trim_black_matte", col=col, parent=parent)
    for k in range(5):
        ang = 2.0 * math.pi * k / 5.0
        make_cylinder(f"{prefix}_LugNut_{k}", radius=0.011, depth=0.024, segments=6, axis="X",
                      location=(x_dish + s * 0.010, 0.068 * math.cos(ang), 0.068 * math.sin(ang)),
                      mat_name="chrome", col=col, parent=parent)
    make_cylinder(f"{prefix}_ValveStem", radius=0.0045, depth=0.026, segments=8, axis="Z",
                  location=(s * (hw - 0.016), 0.0, r_rim - 0.026),
                  mat_name="rubber_black", col=col, parent=parent)


def _build_brake_and_wheel(wname, side, is_front, wx, wy, col, root_parent):
    """Собирает одно колесо с иерархией Wheel_XX -> (Wheel_XX_Steer) -> Wheel_XX_Spin + тормоза."""
    s = side
    w_root = make_empty(wname, location=(wx, wy, S.TIRE_RADIUS), col=col, parent=root_parent, size=0.035)
    if is_front:
        steer_piv = make_empty(f"{wname}_Steer", location=(0.0, 0.0, 0.0), col=col, parent=w_root, size=0.03)
        spin_piv  = make_empty(f"{wname}_Spin",  location=(0.0, 0.0, 0.0), col=col, parent=steer_piv, size=0.025)
        knuckle_parent = steer_piv
    else:
        steer_piv = None
        spin_piv  = make_empty(f"{wname}_Spin",  location=(0.0, 0.0, 0.0), col=col, parent=w_root, size=0.025)
        knuckle_parent = w_root

    _build_tire_mesh(f"{wname}_Tire", col, spin_piv)
    _build_commercial_steel_rim(wname, side, col, spin_piv)

    # Вентилируемый тормозной диск, ступица, грязевой щиток и тормозной суппорт
    x_disc = -s * 0.062
    r_disc = 0.148 if is_front else 0.140
    rot = make_cylinder(f"{wname}_BrakeRotor", radius=r_disc, depth=0.026 if is_front else 0.018,
                        segments=36, axis="X", location=(x_disc, 0.0, 0.0), bevel=0.002,
                        mat_name="brake_rotor", col=col, parent=spin_piv)
    assign_planar_uv(rot.data, axis="X")
    make_cylinder(f"{wname}_RotorHat", radius=0.078, depth=0.065, segments=24, axis="X",
                  location=(x_disc + s * 0.024, 0.0, 0.0), bevel=0.004,
                  mat_name="cast_iron_block", col=col, parent=spin_piv)
    make_cylinder(f"{wname}_DustShield", radius=r_disc + 0.010, depth=0.005, segments=28, axis="X",
                  location=(x_disc - s * 0.020, 0.0, 0.0),
                  mat_name="chassis_black", col=col, parent=knuckle_parent)
    make_cylinder(f"{wname}_HubCarrier", radius=0.064, depth=0.065, segments=20, axis="X",
                  location=(x_disc - s * 0.038, 0.0, 0.0),
                  mat_name="cast_iron_block", col=col, parent=knuckle_parent)
    y_cal = (r_disc - 0.024) if is_front else -(r_disc - 0.024)
    make_box(f"{wname}_BrakeCaliper", size=(0.078, 0.076, 0.132),
             location=(x_disc, y_cal, 0.024), bevel=0.010,
             mat_name="brake_caliper", col=col, parent=knuckle_parent)
    return w_root, steer_piv, spin_piv


def _build_ladder_chassis_and_suspension(col, root_parent):
    """Строит лонжеронную раму, переднюю и заднюю подвеску, кардан, мост, выхлоп и топливный бак."""
    rail_len = S.Y_FRAME_FRONT - S.Y_FRAME_REAR  # 5.665 м!
    y_mid = 0.5 * (S.Y_FRAME_FRONT + S.Y_FRAME_REAR)
    z_rail = 0.5 * (S.Z_FRAME_BOT + S.Z_FRAME_TOP)  # 0.435

    # 1. Два мощных продольных стальных лонжерона рамы + 8 поперечин
    for sx, stag in [(-1, "L"), (1, "R")]:
        make_box(f"Chassis_Rail_{stag}", size=(S.FRAME_W, rail_len, S.Z_FRAME_TOP - S.Z_FRAME_BOT),
                 location=(sx * S.FRAME_HALF_X, y_mid, z_rail), bevel=0.008,
                 mat_name="chassis_black", col=col, parent=root_parent)
    for ci, cy in enumerate([2.78, 2.34, S.Y_FRONT_AXLE, 1.18, 0.46, -0.58, S.Y_REAR_AXLE, -2.42, -2.80]):
        make_box(f"Chassis_Crossmember_{ci}", size=(S.FRAME_HALF_X * 2.0 + S.FRAME_W, 0.088, 0.112),
                 location=(0.0, cy, z_rail), bevel=0.006,
                 mat_name="chassis_black", col=col, parent=root_parent)

    # 2. Передняя независимая подвеска (подрамник, рычаги, стойки МакФерсон, рулевая рейка, тяги)
    make_box("FrontSusp_Subframe", size=(0.94, 0.52, 0.095),
             location=(0.0, S.Y_FRONT_AXLE, 0.345), bevel=0.010,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_cylinder("Steering_Rack_Body", radius=0.026, depth=0.82, segments=16, axis="X",
                  location=(0.0, S.Y_FRONT_AXLE - 0.12, 0.365),
                  mat_name="cast_aluminum", col=col, parent=root_parent)
    # Рулевой вал от рейки вверх к моторному щиту и колонке
    make_tube_along_points(
        "Steering_IntermediateShaft",
        [Vector((-0.34, S.Y_FRONT_AXLE - 0.12, 0.38)),
         Vector((-0.43, 2.08, 0.88))],
        radius=0.014, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
    )
    for s, tag in [(-1, "L"), (1, "R")]:
        x_knuck = s * (S.HALF_TRACK_F - 0.095)
        # Нижний треугольный рычаг (от подрамника к поворотной цапфе)
        make_tube_along_points(
            f"FrontSusp_LowerArm_F_{tag}",
            [Vector((s * 0.36, S.Y_FRONT_AXLE + 0.14, 0.32)), Vector((x_knuck, S.Y_FRONT_AXLE, 0.29))],
            radius=0.022, segments=10, samples=6, mat_name="forged_steel", col=col, parent=root_parent
        )
        make_tube_along_points(
            f"FrontSusp_LowerArm_R_{tag}",
            [Vector((s * 0.36, S.Y_FRONT_AXLE - 0.16, 0.32)), Vector((x_knuck, S.Y_FRONT_AXLE, 0.29))],
            radius=0.022, segments=10, samples=6, mat_name="forged_steel", col=col, parent=root_parent
        )
        # Поворотный кулак и амортизаторная стойка с пружиной вверх к брызговику
        make_box(f"FrontSusp_Knuckle_{tag}", size=(0.075, 0.095, 0.24),
                 location=(x_knuck, S.Y_FRONT_AXLE, 0.375), bevel=0.008,
                 mat_name="cast_iron_block", col=col, parent=root_parent)
        make_cylinder(f"FrontSusp_StrutTube_{tag}", radius=0.028, depth=0.52, segments=14, axis="Z",
                      location=(s * (S.HALF_TRACK_F - 0.135), S.Y_FRONT_AXLE, 0.68),
                      rotation=(0.0, s * math.radians(10.0), 0.0),
                      mat_name="chassis_black", col=col, parent=root_parent)
        make_coil_spring(f"FrontSusp_CoilSpring_{tag}", radius=0.068, wire_radius=0.009, height=0.30,
                         turns=6.0, segs_per_turn=18, wire_segs=8,
                         location=(s * (S.HALF_TRACK_F - 0.142), S.Y_FRONT_AXLE, 0.72),
                         rotation=(0.0, s * math.radians(10.0), 0.0),
                         mat_name="chassis_black", col=col, parent=root_parent)
        # Рулевая тяга (рейка -> кулак)
        make_tube_along_points(
            f"FrontSusp_TieRod_{tag}",
            [Vector((s * 0.38, S.Y_FRONT_AXLE - 0.12, 0.365)), Vector((x_knuck, S.Y_FRONT_AXLE - 0.05, 0.355))],
            radius=0.012, segments=8, samples=4, mat_name="forged_steel", col=col, parent=root_parent
        )
        # Опора стойки к кузову / подкрылку
        make_cylinder(f"FrontSusp_StrutTowerCap_{tag}", radius=0.095, depth=0.06, segments=18, axis="Z",
                      location=(s * (S.HALF_TRACK_F - 0.18), S.Y_FRONT_AXLE, 0.92),
                      mat_name="chassis_black", col=col, parent=root_parent)
        make_box(f"FrontSusp_StrutTowerBridge_{tag}", size=(0.24, 0.18, 0.42),
                 location=(s * (S.FRAME_HALF_X + 0.12), S.Y_FRONT_AXLE, 0.72), bevel=0.010,
                 mat_name="chassis_black", col=col, parent=root_parent)

    # 3. Задний неразрезной ведущий мост, редуктор, параболические рессоры, амортизаторы и кардан!
    make_cylinder("RearAxle_HousingTube", radius=0.052, depth=(S.HALF_TRACK_R - 0.065) * 2.0,
                  segments=20, axis="X", location=(0.0, S.Y_REAR_AXLE, S.TIRE_RADIUS),
                  mat_name="cast_iron_block", col=col, parent=root_parent)
    make_cylinder("RearAxle_DiffPumpkin", radius=0.145, depth=0.22, segments=22, axis="Y",
                  location=(0.0, S.Y_REAR_AXLE, S.TIRE_RADIUS), bevel=0.032,
                  mat_name="cast_iron_block", col=col, parent=root_parent)
    make_cylinder("RearAxle_DiffPinionNose", radius=0.062, depth=0.18, segments=16, axis="Y",
                  location=(0.0, S.Y_REAR_AXLE + 0.16, S.TIRE_RADIUS + 0.015),
                  mat_name="cast_iron_block", col=col, parent=root_parent)
    # Карданный вал с подвесным подшипником (КПП Y=1.18 -> задний редуктор Y=-1.42)
    make_tube_along_points(
        "Drivetrain_Driveshaft",
        [Vector((0.0, S.Y_GBX_REAR + 0.04, 0.495)),
         Vector((0.0, -0.10, 0.435)),
         Vector((0.0, S.Y_REAR_AXLE + 0.22, S.TIRE_RADIUS + 0.015))],
        radius=0.036, segments=16, samples=16, mat_name="forged_steel", col=col, parent=root_parent
    )
    make_box("Drivetrain_CenterBearingBracket", size=(0.86, 0.09, 0.11),
             location=(0.0, -0.10, 0.445), bevel=0.008,
             mat_name="chassis_black", col=col, parent=root_parent)

    # Параболические продольные рессоры и амортизаторы задней оси (слева и справа)
    for s, tag in [(-1, "L"), (1, "R")]:
        sx = s * 0.485
        leaf_pts = [
            Vector((sx, S.Y_REAR_AXLE + 0.64, 0.435)),
            Vector((sx, S.Y_REAR_AXLE + 0.32, 0.355)),
            Vector((sx, S.Y_REAR_AXLE,        0.335)),
            Vector((sx, S.Y_REAR_AXLE - 0.32, 0.355)),
            Vector((sx, S.Y_REAR_AXLE - 0.64, 0.435)),
        ]
        make_tube_along_points(f"RearSusp_LeafSpring_{tag}", leaf_pts, radius=0.026, segments=8, samples=18,
                               mat_name="forged_steel", col=col, parent=root_parent)
        # Передняя и задняя серьги рессоры к раме + стремянки на мосту
        for py, htag in [(S.Y_REAR_AXLE + 0.64, "F"), (S.Y_REAR_AXLE - 0.64, "R")]:
            make_box(f"RearSusp_SpringHanger_{tag}_{htag}", size=(0.14, 0.085, 0.12),
                     location=(s * 0.45, py, 0.435), bevel=0.006,
                     mat_name="chassis_black", col=col, parent=root_parent)
        make_box(f"RearSusp_AxlePad_{tag}", size=(0.10, 0.14, 0.11),
                 location=(sx, S.Y_REAR_AXLE, 0.355), bevel=0.006,
                 mat_name="forged_steel", col=col, parent=root_parent)
        # Задний гидравлический амортизатор
        make_tube_along_points(
            f"RearSusp_ShockAbsorber_{tag}",
            [Vector((sx + s * 0.08, S.Y_REAR_AXLE - 0.08, 0.355)),
             Vector((s * S.FRAME_HALF_X, S.Y_REAR_AXLE - 0.24, 0.505))],
            radius=0.024, segments=12, samples=6, mat_name="chassis_black", col=col, parent=root_parent
        )

    # 4. Топливный бак (75 л дизель, на левом лонжероне) и выхлопная система с глушителем!
    make_box("Chassis_FuelTank_75L", size=(0.36, 0.96, 0.24),
             location=(-0.56, -0.15, 0.395), bevel=0.028,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    for sy, stag in [(-0.42, "R"), (0.12, "F")]:
        make_box(f"Chassis_FuelTankStrap_{stag}", size=(0.44, 0.045, 0.27),
                 location=(-0.54, sy, 0.415), bevel=0.005,
                 mat_name="forged_steel", col=col, parent=root_parent)

    # Выхлопная труба от турбины (справа от мотора) -> катализатор -> глушитель -> хвост сзади слева!
    exh_pts = [
        Vector((0.20, 2.04, 0.56)),
        Vector((0.22, 1.62, 0.34)),
        Vector((0.20, 0.65, 0.31)),
        Vector((0.20, -0.45, 0.31)),
        Vector((0.20, -1.25, 0.34)),
        Vector((0.22, -1.60, 0.46)),  # перегиб над задним мостом!
        Vector((0.24, -2.05, 0.34)),
        Vector((-0.34, -2.42, 0.32)),
        Vector((-0.58, -2.80, 0.31)),
    ]
    make_tube_along_points("Exhaust_MainPipe", exh_pts, radius=0.028, segments=12, samples=34,
                           mat_name="exhaust_steel", col=col, parent=root_parent)
    make_cylinder("Exhaust_Catalyst", radius=0.068, depth=0.38, segments=18, axis="Y",
                  location=(0.20, 0.85, 0.31), bevel=0.015,
                  mat_name="exhaust_steel", col=col, parent=root_parent)
    make_box("Exhaust_MufflerBox", size=(0.22, 0.58, 0.145),
             location=(0.20, -0.42, 0.31), bevel=0.032,
             mat_name="exhaust_steel", col=col, parent=root_parent)
    # Кронштейны подвеса глушителя к раме (0 висящих!)
    for hy, htag in [(0.85, "Cat"), (-0.42, "Muf"), (-2.42, "Tail")]:
        hx = 0.24 if hy > -1.0 else -0.36
        make_box(f"Exhaust_Hanger_{htag}", size=(0.22, 0.04, 0.15),
                 location=(hx + (0.08 if hx > 0 else -0.04), hy, 0.385),
                 mat_name="chassis_black", col=col, parent=root_parent)

    # Полноразмерная запаска под задним свесом в стальной корзине
    make_cylinder("Chassis_SpareWheel_Tire", radius=0.345, depth=0.205, segments=32, axis="Z",
                  location=(0.0, -2.30, 0.365), bevel=0.032,
                  mat_name="tire_rubber", col=col, parent=root_parent)
    make_cylinder("Chassis_SpareWheel_Rim", radius=0.185, depth=0.195, segments=24, axis="Z",
                  location=(0.0, -2.30, 0.365), mat_name="steel_wheel_silver", col=col, parent=root_parent)
    make_box("Chassis_SpareWheel_CradleBar", size=(0.86, 0.055, 0.16),
             location=(0.0, -2.30, 0.365), bevel=0.006,
             mat_name="chassis_black", col=col, parent=root_parent)


def _build_engine_bay_and_drivetrain(col, root_parent):
    """Строит продольный 5-цил. турбодизель 2.9 TD, 5-МКПП, радиатор, интеркулер, АКБ и навесное под капотом."""
    yc_eng = 0.5 * (S.Y_ENG_FRONT + S.Y_ENG_REAR)  # 2.180
    zc = S.Z_CRANK_AXIS                             # 0.555

    # 1. Чугунный блок цилиндров, поддон картера, ГБЦ и клапанная крышка 5-цил. турбодизеля
    make_box("Engine_OilPan", size=(0.30, 0.64, 0.155),
             location=(0.0, yc_eng, zc - 0.135), bevel=0.018,
             mat_name="cast_aluminum", col=col, parent=root_parent)
    make_box("Engine_CylinderBlock", size=(0.28, 0.66, 0.275),
             location=(0.0, yc_eng, zc + 0.065), bevel=0.012,
             mat_name="cast_iron_block", col=col, parent=root_parent)
    make_box("Engine_CylinderHead", size=(0.31, 0.66, 0.135),
             location=(0.0, yc_eng, zc + 0.265), bevel=0.012,
             mat_name="cast_aluminum", col=col, parent=root_parent)
    make_box("Engine_ValveCover", size=(0.24, 0.64, 0.088),
             location=(0.0, yc_eng, zc + 0.372), bevel=0.022,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("Engine_OilFillerCap", radius=0.032, depth=0.026, segments=16, axis="Z",
                  location=(0.0, yc_eng + 0.22, zc + 0.425),
                  mat_name="gloss_black", col=col, parent=root_parent)

    # 5 форсунок / трубок высокого давления и впускной алюминиевый коллектор (слева)
    make_cylinder("Engine_IntakePlenum", radius=0.052, depth=0.58, segments=16, axis="Y",
                  location=(-0.185, yc_eng, zc + 0.315), bevel=0.012,
                  mat_name="cast_aluminum", col=col, parent=root_parent)
    for ci in range(5):
        cy = S.Y_ENG_REAR + 0.09 + ci * 0.125
        make_tube_along_points(
            f"Engine_IntakeRunner_{ci}",
            [Vector((-0.185, cy, zc + 0.315)), Vector((-0.12, cy, zc + 0.28))],
            radius=0.022, segments=10, samples=5, mat_name="cast_aluminum", col=col, parent=root_parent
        )
    # Выпускной коллектор и турбокомпрессор (справа от блока -> соединяется с приёмной трубой выхлопа!)
    make_cylinder("Engine_ExhaustManifold", radius=0.038, depth=0.56, segments=14, axis="Y",
                  location=(0.175, yc_eng, zc + 0.235), mat_name="exhaust_steel", col=col, parent=root_parent)
    make_cylinder("Engine_Turbo_Turbine", radius=0.068, depth=0.082, segments=18, axis="Y",
                  location=(0.215, 2.08, zc + 0.125), bevel=0.012,
                  mat_name="exhaust_steel", col=col, parent=root_parent)
    make_cylinder("Engine_Turbo_Compressor", radius=0.064, depth=0.078, segments=18, axis="Y",
                  location=(0.215, 2.18, zc + 0.125), bevel=0.012,
                  mat_name="cast_aluminum", col=col, parent=root_parent)

    # Передние шкивы ГРМ / генератора + вентилятор охлаждения + опоры двигателя на раму!
    make_cylinder("Engine_CrankPulley", radius=0.072, depth=0.048, segments=20, axis="Y",
                  location=(0.0, S.Y_ENG_FRONT - 0.004, zc), mat_name="forged_steel", col=col, parent=root_parent)
    make_cylinder("Engine_Alternator", radius=0.065, depth=0.12, segments=18, axis="Y",
                  location=(-0.21, S.Y_ENG_FRONT - 0.06, zc + 0.12), mat_name="cast_aluminum", col=col, parent=root_parent)
    for s, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Engine_MountArm_{tag}", size=(0.26, 0.10, 0.085),
                 location=(s * 0.26, yc_eng + 0.05, 0.515), bevel=0.008,
                 mat_name="cast_aluminum", col=col, parent=root_parent)

    # 5-ступенчатая МКПП за двигателем (Y = 1.18..1.84) + поперечина опоры КПП
    make_cylinder("Gearbox_Bellhousing", radius=0.175, r_top=0.125, depth=0.26, segments=20, axis="Y",
                  location=(0.0, S.Y_ENG_REAR - 0.12, zc - 0.02),
                  mat_name="cast_aluminum", col=col, parent=root_parent)
    make_box("Gearbox_MainCase", size=(0.24, 0.44, 0.23),
             location=(0.0, 1.44, zc - 0.035), bevel=0.022,
             mat_name="cast_aluminum", col=col, parent=root_parent)

    # 2. Пакет радиатора, интеркулера и диффузора вентилятора (Y = 2.66..2.75) + патрубки ОЖ
    make_box("EngineBay_RadiatorCore", size=(0.82, 0.065, 0.46),
             location=(0.0, 2.71, 0.72), bevel=0.008,
             mat_name="cast_aluminum", col=col, parent=root_parent)
    make_box("EngineBay_FanShroud", size=(0.76, 0.055, 0.44),
             location=(0.0, 2.65, 0.72), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("EngineBay_Intercooler", size=(0.74, 0.055, 0.18),
             location=(0.0, 2.74, 0.43), bevel=0.008,
             mat_name="cast_aluminum", col=col, parent=root_parent)
    # Верхний и нижний патрубки охлаждения (радиатор <-> ГБЦ)
    make_tube_along_points(
        "EngineBay_UpperCoolantHose",
        [Vector((-0.26, 2.68, 0.90)), Vector((-0.18, 2.58, 0.88)), Vector((-0.06, 2.48, 0.84))],
        radius=0.024, segments=10, samples=10, mat_name="rubber_black", col=col, parent=root_parent
    )
    make_tube_along_points(
        "EngineBay_IntercoolerPipe",
        [Vector((0.22, 2.22, 0.70)), Vector((0.36, 2.55, 0.62)), Vector((0.34, 2.72, 0.46))],
        radius=0.028, segments=10, samples=12, mat_name="rubber_black", col=col, parent=root_parent
    )

    # 3. АКБ 12V 100Ah (усиленная для RTW!), корпус воздушного фильтра, вакуумный усилитель и расширительный бачок!
    # Слева у моторного щита: аккумулятор на лотке + тормозной вакуумник
    make_box("EngineBay_BatteryTray", size=(0.34, 0.24, 0.032),
             location=(-0.56, 2.34, 0.78), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_box("EngineBay_BatterySupportLeg", size=(0.14, 0.14, 0.30),
             location=(-0.48, 2.34, 0.63), mat_name="chassis_black", col=col, parent=root_parent)
    make_box("EngineBay_Battery_100Ah", size=(0.31, 0.19, 0.21),
             location=(-0.56, 2.34, 0.90), bevel=0.010,
             mat_name="gloss_black", col=col, parent=root_parent)
    make_cylinder("EngineBay_BrakeBooster", radius=0.115, depth=0.085, segments=22, axis="Y",
                  location=(-0.42, 2.15, 0.96), bevel=0.014,
                  mat_name="chassis_black", col=col, parent=root_parent)
    make_cylinder("EngineBay_MasterCylinder", radius=0.024, depth=0.14, segments=14, axis="Y",
                  location=(-0.42, 2.25, 0.96), mat_name="cast_aluminum", col=col, parent=root_parent)
    # Справа: корпус воздушного фильтра + расширительный бачок ОЖ
    make_box("EngineBay_AirFilterBox", size=(0.28, 0.34, 0.22),
             location=(0.54, 2.40, 0.88), bevel=0.016,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("EngineBay_AirFilterSupport", size=(0.14, 0.14, 0.30),
             location=(0.48, 2.40, 0.64), mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points(
        "EngineBay_TurboIntakeDuct",
        [Vector((0.44, 2.34, 0.88)), Vector((0.32, 2.26, 0.76)), Vector((0.22, 2.18, 0.69))],
        radius=0.032, segments=10, samples=10, mat_name="rubber_black", col=col, parent=root_parent
    )
    make_cylinder("EngineBay_CoolantExpansionTank", radius=0.088, depth=0.16, segments=18, axis="Z",
                  location=(0.46, 2.16, 1.00), bevel=0.024,
                  mat_name="coolant_tank_white", col=col, parent=root_parent)


def build_chassis_engine_wheels(root_parent):
    """
    Собирает шасси, подвеску, двигатель 2.9 TD и 4 колеса.
    Возвращает словарь пивотов колёс для настройки драйверов.
    """
    col_ch = get_or_create_collection("05_Chassis_Engine")
    col_wh = get_or_create_collection("06_Wheels_Brakes")

    _build_ladder_chassis_and_suspension(col_ch, root_parent)
    _build_engine_bay_and_drivetrain(col_ch, root_parent)

    wheel_pivots = {}
    wheel_specs = [
        ("Wheel_FL", -1, True,  -S.HALF_TRACK_F, S.Y_FRONT_AXLE),
        ("Wheel_FR",  1, True,   S.HALF_TRACK_F, S.Y_FRONT_AXLE),
        ("Wheel_RL", -1, False, -S.HALF_TRACK_R, S.Y_REAR_AXLE),
        ("Wheel_RR",  1, False,  S.HALF_TRACK_R, S.Y_REAR_AXLE),
    ]
    for wname, side, is_front, wx, wy in wheel_specs:
        w_root, steer_piv, spin_piv = _build_brake_and_wheel(wname, side, is_front, wx, wy, col_wh, root_parent)
        wheel_pivots[wname] = w_root
        if steer_piv is not None:
            wheel_pivots[f"{wname}_Steer"] = steer_piv
        wheel_pivots[f"{wname}_Spin"] = spin_piv

    return wheel_pivots
