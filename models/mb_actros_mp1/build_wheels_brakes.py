# -*- coding: utf-8 -*-
"""
Грузовые колёса 22.5" (шины 315/80 R22.5, Ø 1.070 м!) и гигантские дисковые тормоза Ø430 мм
с пневматическими тормозными камерами Telligent для Mercedes-Benz Actros MP1 (1996, 1843 LS 4x2):
- Передняя ось: ОДНОСКАТНАЯ, стальной 10-шпилечный диск 22.5" с защитным кольцом гаек и чёрной ступицей Mercedes!
- Задняя ведущая ось: ДВУСКАТНАЯ СПАРКА (4 колеса!), глубокие вогнутые 10-шпилечные диски с овальными окнами
  и выступающая планетарная ступица заднего моста Mercedes HL6!
- Тормоза: вентилируемые диски Ø430 мм, массивные 2-поршневые грузовые суппорты и энергоаккумуляторы Telligent!
"""

import math
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object, assign_planar_uv,
    make_box, make_cylinder, make_hollow_cylinder,
)


def _make_truck_tire_mesh(name, col, parent, x_offset=0.0):
    """Строит детализированную грузовую шину 315/80 R22.5 (R=0.535, W=0.315) с протектором и боковинами."""
    bm = bmesh.new()
    r_out = S.TIRE_RADIUS        # 0.535
    r_rim = S.RIM_RADIUS - 0.008 # 0.278 (плотная посадка на обод 22.5"!)
    hw = S.TIRE_WIDTH * 0.5      # 0.1575

    # Профиль сечения грузовой шины (в плоскости X-R, затем вращаем вокруг X)
    prof = [
        (-hw * 0.84, r_rim),
        (-hw * 0.96, r_rim + 0.065),
        (-hw * 1.02, r_rim + 0.145),
        (-hw * 0.98, r_out - 0.032),
        (-hw * 0.88, r_out - 0.006),
        (-hw * 0.58, r_out),
        (-hw * 0.50, r_out - 0.011),  # продольная водоотводная канавка 1
        (-hw * 0.42, r_out),
        (-hw * 0.10, r_out),
        ( 0.00,      r_out - 0.012),  # центральная канавка
        ( hw * 0.10, r_out),
        ( hw * 0.42, r_out),
        ( hw * 0.50, r_out - 0.011),  # продольная водоотводная канавка 2
        ( hw * 0.58, r_out),
        ( hw * 0.88, r_out - 0.006),
        ( hw * 0.98, r_out - 0.032),
        ( hw * 1.02, r_rim + 0.145),
        ( hw * 0.96, r_rim + 0.065),
        ( hw * 0.84, r_rim),
    ]

    n_rad = 48
    n_p = len(prof)
    rings = []
    for k in range(n_rad):
        a = 2.0 * math.pi * k / n_rad
        ca, sa = math.cos(a), math.sin(a)
        # Лёгкая рельефность плечевых грунтозацепов грузового протектора
        lug = 0.0045 if (k % 2 == 0) else -0.0015
        ring = []
        for j, (px, pr) in enumerate(prof):
            rr = pr + (lug if j in (4, 5, 13, 14) else 0.0)
            ring.append(bm.verts.new((x_offset + px, rr * ca, rr * sa)))
        rings.append(ring)

    for k in range(n_rad):
        k2 = (k + 1) % n_rad
        for j in range(n_p):
            j2 = (j + 1) % n_p
            bm.faces.new((rings[k][j], rings[k][j2], rings[k2][j2], rings[k2][j]))

    return create_mesh_object(name, bm, mat_name="tire_rubber", col=col, parent=parent,
                              smooth=True, edge_split_deg=42.0)


def _make_front_steel_rim_225(side, col, parent):
    """Передний односкатный стальной диск 22.5" с 10 шпильками, защитным кольцом гаек и чёрной ступицей Mercedes."""
    tag = "L" if side < 0 else "R"
    r_rim = S.RIM_RADIUS  # 0.28575

    # 1. Наружный цилиндр обода 22.5"
    make_hollow_cylinder(f"Rim_Front_Barrel_{tag}", r_outer=r_rim, r_inner=r_rim - 0.022, depth=0.255,
                         segments=36, axis="X", location=(0.0, 0.0, 0.0),
                         mat_name="steel_wheel_silver", col=col, parent=parent)

    # 2. Выпуклая центральная тарелка стального диска (вылет наружу, характерный для передней оси грузовика!)
    bm = bmesh.new()
    n_rad = 40
    # Сечение от обода наружу и внутрь к ступице
    prof = [
        (-side * 0.02, r_rim - 0.015),
        ( side * 0.06, r_rim - 0.022),
        ( side * 0.115, 0.210),
        ( side * 0.125, 0.145),
        ( side * 0.125, 0.095),
        ( side * 0.095, 0.095),
        ( side * 0.095, 0.205),
        ( side * 0.04,  r_rim - 0.032),
        (-side * 0.02, r_rim - 0.030),
    ]
    rings = []
    for k in range(n_rad):
        a = 2.0 * math.pi * k / n_rad
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((px, pr * ca, pr * sa)) for (px, pr) in prof])
    np_p = len(prof)
    for k in range(n_rad):
        k2 = (k + 1) % n_rad
        for j in range(np_p):
            j2 = (j + 1) % np_p
            bm.faces.new((rings[k][j], rings[k][j2], rings[k2][j2], rings[k2][j]))
    create_mesh_object(f"Rim_Front_Dish_{tag}", bm, mat_name="steel_wheel_silver",
                       col=col, parent=parent, smooth=True, edge_split_deg=35.0)

    # 3. 10 тёмных имитаций овальных вентиляционных окон + 10 стальных колёсных гаек на круге Ø335 мм (R=0.168)
    for i in range(10):
        ang = 2.0 * math.pi * i / 10.0
        # Вентиляционное отверстие (тёмный углублённый овал на конусе диска)
        make_cylinder(f"Rim_Front_Vent_{tag}_{i+1}", radius=0.023, depth=0.024, segments=12, axis="X",
                      location=(side * 0.096, 0.230 * math.cos(ang), 0.230 * math.sin(ang)),
                      mat_name="hub_dark_steel", col=col, parent=parent)
        # Шпилька + гайка (R = 0.168)
        make_cylinder(f"Rim_Front_Lug_{tag}_{i+1}", radius=0.015, depth=0.042, segments=6, axis="X",
                      location=(side * 0.132, 0.168 * math.cos(ang), 0.168 * math.sin(ang)),
                      mat_name="chrome", col=col, parent=parent)

    # 4. Фирменное защитное кольцо гаек (Nut Protection Ring — культовая деталь Actros MP1 на c02 и s_05!)
    make_hollow_cylinder(f"Rim_Front_NutRing_{tag}", r_outer=0.194, r_inner=0.144, depth=0.036,
                         segments=32, axis="X", location=(side * 0.134, 0.0, 0.0),
                         mat_name="steel_wheel_silver", col=col, parent=parent)

    # 5. Массивная чёрная ступица переднего колеса Mercedes с хромированным кольцом и болтами
    make_cylinder(f"Hub_Front_Main_{tag}", radius=0.118, depth=0.16, segments=28, axis="X",
                  location=(side * 0.075, 0.0, 0.0), bevel=0.012,
                  mat_name="hub_dark_steel", col=col, parent=parent)
    make_cylinder(f"Hub_Front_Cap_{tag}", radius=0.092, depth=0.055, segments=24, axis="X",
                  location=(side * 0.145, 0.0, 0.0), bevel=0.010,
                  mat_name="hub_dark_steel", col=col, parent=parent)


def _make_rear_dual_rims_225(side, col, parent):
    """Задняя двускатная спарка (2 диска 22.5" с глубоким вылетом внутрь + массивная ступица HL6)."""
    tag = "L" if side < 0 else "R"
    r_rim = S.RIM_RADIUS
    dx_in = -side * (S.HALF_TRACK_R_OUT - S.HALF_TRACK_R_IN)  # смещение внутреннего колеса (-0.36 для правого)

    # Внешний и внутренний обода 22.5"
    make_hollow_cylinder(f"Rim_RearOut_Barrel_{tag}", r_outer=r_rim, r_inner=r_rim - 0.022, depth=0.255,
                         segments=36, axis="X", location=(0.0, 0.0, 0.0),
                         mat_name="steel_wheel_silver", col=col, parent=parent)
    make_hollow_cylinder(f"Rim_RearIn_Barrel_{tag}", r_outer=r_rim, r_inner=r_rim - 0.022, depth=0.255,
                         segments=36, axis="X", location=(dx_in, 0.0, 0.0),
                         mat_name="steel_wheel_silver", col=col, parent=parent)

    # Глубокая вогнутая тарелка внешнего диска спарки (идёт ГЛУБОКО внутрь к фланцу моста!)
    bm = bmesh.new()
    n_rad = 40
    prof = [
        ( side * 0.08,  r_rim - 0.015),
        (-side * 0.04,  r_rim - 0.024),
        (-side * 0.14,  0.205),
        (-side * 0.165, 0.120),
        (-side * 0.195, 0.120),
        (-side * 0.195, 0.215),
        (-side * 0.06,  r_rim - 0.032),
        ( side * 0.08,  r_rim - 0.032),
    ]
    rings = []
    for k in range(n_rad):
        a = 2.0 * math.pi * k / n_rad
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((px, pr * ca, pr * sa)) for (px, pr) in prof])
    np_p = len(prof)
    for k in range(n_rad):
        k2 = (k + 1) % n_rad
        for j in range(np_p):
            j2 = (j + 1) % np_p
            bm.faces.new((rings[k][j], rings[k][j2], rings[k2][j2], rings[k2][j]))
    create_mesh_object(f"Rim_Rear_DeepDish_{tag}", bm, mat_name="steel_wheel_silver",
                       col=col, parent=parent, smooth=True, edge_split_deg=35.0)

    # Соединительная ступичная труба между внешним и внутренним дисками (исключает висение внутреннего колеса!)
    make_cylinder(f"Rim_Rear_DualSpacer_{tag}", radius=0.195, depth=0.40, segments=28, axis="X",
                  location=(dx_in * 0.5, 0.0, 0.0), mat_name="hub_dark_steel", col=col, parent=parent)

    # 10 овальных вентиляционных окон + 10 длинных колёсных шпилек на глубоком фланце
    for i in range(10):
        ang = 2.0 * math.pi * i / 10.0
        make_cylinder(f"Rim_Rear_Vent_{tag}_{i+1}", radius=0.024, depth=0.032, segments=12, axis="X",
                      location=(-side * 0.115, 0.228 * math.cos(ang), 0.228 * math.sin(ang)),
                      mat_name="hub_dark_steel", col=col, parent=parent)
        make_cylinder(f"Rim_Rear_Lug_{tag}_{i+1}", radius=0.015, depth=0.055, segments=6, axis="X",
                      location=(-side * 0.135, 0.168 * math.cos(ang), 0.168 * math.sin(ang)),
                      mat_name="chrome", col=col, parent=parent)

    # Массивная выступающая планетарная/бортовая ступица заднего моста Mercedes HL6!
    make_cylinder(f"Hub_Rear_HL6_Body_{tag}", radius=0.118, depth=0.28, segments=28, axis="X",
                  location=(-side * 0.06, 0.0, 0.0), bevel=0.015,
                  mat_name="hub_dark_steel", col=col, parent=parent)
    make_cylinder(f"Hub_Rear_HL6_Flange_{tag}", radius=0.105, depth=0.045, segments=24, axis="X",
                  location=(side * 0.075, 0.0, 0.0), bevel=0.008,
                  mat_name="hub_dark_steel", col=col, parent=parent)
    for b in range(8):
        ba = 2.0 * math.pi * b / 8.0
        make_cylinder(f"Hub_Rear_CapBolt_{tag}_{b+1}", radius=0.009, depth=0.025, segments=6, axis="X",
                      location=(side * 0.095, 0.075 * math.cos(ba), 0.075 * math.sin(ba)),
                      mat_name="machined_steel", col=col, parent=parent)


def _make_brake_assembly(wtag, side, is_front, col, parent_static, parent_spin):
    """Гигантский вентилируемый тормозной диск Ø430 мм + грузовой 2-поршневой суппорт + пневмокамера Telligent!"""
    # Положение тормозного диска по X (в локальных координатах колеса)
    x_rotor = -side * (0.145 if is_front else 0.455)
    r_rot = S.BRAKE_ROTOR_R  # 0.215 м (Ø430 мм!)

    # 1. Вращающийся вентилируемый тормозной диск Ø430 мм + ступичная шляпка (дочерний к spin!)
    rot_obj = make_cylinder(f"BrakeRotor_430mm_{wtag}", radius=r_rot, depth=0.046, segments=40, axis="X",
                            location=(x_rotor, 0.0, 0.0), bevel=0.004,
                            mat_name="brake_rotor", col=col, parent=parent_spin)
    assign_planar_uv(rot_obj.data, axis="X")
    # Соединительная шляпка-стакан к ступице колеса
    make_cylinder(f"BrakeRotor_Hat_{wtag}", radius=0.135, depth=0.16, segments=28, axis="X",
                  location=(x_rotor + side * 0.065, 0.0, 0.0),
                  mat_name="hub_dark_steel", col=col, parent=parent_spin)

    # 2. Неподвижный поворотный кулак / тормозной щит + массивный 2-поршневой суппорт Knorr-Bremse + пневмокамера Telligent!
    x_knuckle = x_rotor - side * 0.055
    make_cylinder(f"Brake_BackingShield_{wtag}", radius=r_rot - 0.012, depth=0.018, segments=32, axis="X",
                  location=(x_knuckle, 0.0, 0.0), mat_name="chassis_black", col=col, parent=parent_static)
    # Массивная ступица-цапфа (соединяет тормозной щит с балкой передней/задней оси!)
    make_cylinder(f"Brake_AxleJoiner_{wtag}", radius=0.072, depth=0.18, segments=18, axis="X",
                  location=(x_knuckle - side * 0.04, 0.0, 0.0), mat_name="forged_steel", col=col, parent=parent_static)

    # Огромный грузовой тормозной суппорт (сзади для передних колёс, спереди для задних)
    y_cal = -0.145 if is_front else 0.145
    make_box(f"BrakeCaliper_Body_{wtag}", size=(0.155, 0.18, 0.21),
             location=(x_rotor - side * 0.015, y_cal, 0.05), bevel=0.016,
             mat_name="brake_caliper", col=col, parent=parent_static)
    make_box(f"BrakePad_Friction_{wtag}", size=(0.075, 0.13, 0.11),
             location=(x_rotor, y_cal, 0.05), bevel=0.004,
             mat_name="friction_pad", col=col, parent=parent_static)

    # Пневматическая тормозная камера / энергоаккумулятор Telligent прямо на суппорте!
    make_cylinder(f"BrakeAirChamber_Telligent_{wtag}", radius=0.088, depth=0.17 if is_front else 0.24,
                  segments=24, axis="X",
                  location=(x_rotor - side * 0.14, y_cal, 0.06), bevel=0.018,
                  mat_name="chassis_black", col=col, parent=parent_static)
    make_cylinder(f"BrakeAirChamber_Clamp_{wtag}", radius=0.094, depth=0.022, segments=24, axis="X",
                  location=(x_rotor - side * 0.14, y_cal, 0.06),
                  mat_name="machined_steel", col=col, parent=parent_static)


def build_wheels_and_brakes(root):
    """Создаёт передние односкатные и задние двускатные колёса 315/80 R22.5 + тормоза Ø430 мм."""
    col = get_or_create_collection("03_Wheels_Brakes_225")
    pivots = {}

    wheel_specs = [
        ("Wheel_FL", -1, True,  (-S.HALF_TRACK_F,     S.Y_FRONT_AXLE, S.TIRE_RADIUS)),
        ("Wheel_FR",  1, True,  ( S.HALF_TRACK_F,     S.Y_FRONT_AXLE, S.TIRE_RADIUS)),
        ("Wheel_RL", -1, False, (-S.HALF_TRACK_R_OUT, S.Y_REAR_AXLE,  S.TIRE_RADIUS)),
        ("Wheel_RR",  1, False, ( S.HALF_TRACK_R_OUT, S.Y_REAR_AXLE,  S.TIRE_RADIUS)),
    ]

    for wtag, side, is_front, loc in wheel_specs:
        if is_front:
            steer_piv = make_empty(f"{wtag}_Steer_Pivot", location=loc, col=col, parent=root, size=0.12)
            spin_piv = make_empty(f"{wtag}_Spin_Pivot", location=(0, 0, 0), col=col, parent=steer_piv, size=0.10)
            pivots[f"{wtag}_Steer"] = steer_piv
            pivots[f"{wtag}_Spin"] = spin_piv
            static_parent = steer_piv
        else:
            static_piv = make_empty(f"{wtag}_Static_Pivot", location=loc, col=col, parent=root, size=0.12)
            spin_piv = make_empty(f"{wtag}_Spin_Pivot", location=(0, 0, 0), col=col, parent=static_piv, size=0.10)
            pivots[f"{wtag}_Spin"] = spin_piv
            static_parent = static_piv

        if is_front:
            _make_truck_tire_mesh(f"Tire_315_80R225_{wtag}", col, spin_piv, x_offset=0.0)
            _make_front_steel_rim_225(side, col, spin_piv)
        else:
            dx_in = -side * (S.HALF_TRACK_R_OUT - S.HALF_TRACK_R_IN)
            _make_truck_tire_mesh(f"Tire_315_80R225_{wtag}_Outer", col, spin_piv, x_offset=0.0)
            _make_truck_tire_mesh(f"Tire_315_80R225_{wtag}_Inner", col, spin_piv, x_offset=dx_in)
            _make_rear_dual_rims_225(side, col, spin_piv)

        _make_brake_assembly(wtag, side, is_front, col, static_parent, spin_piv)

    return pivots
