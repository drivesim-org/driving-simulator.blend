# -*- coding: utf-8 -*-
"""
Колёса 22.5" (шины 295/80 R22.5, Ø 1.04 м!) и пневматические дисковые тормоза Ø430 мм
для Setra S 315 NF (1996, MultiClass 300):
- Передняя ось (независимая ZF RL 75 E): односкатные 10-болтовые диски с фирменным хром-кольцом
  и 10 вентиляционными окнами (строго по фото 01_S315NF-SBG-Freiburg.JPG!);
- Задняя ось (портальный мост ZF AV 132): ДВУСКАТНАЯ (спаренная, 4 задних колеса!) с глубокими
  вогнутыми дисками, хром-ободками и массивными колпаками планетарных портальных редукторов!
- Вентилируемые тормозные диски Ø430 мм + массивные пневмосуппорты Knorr-Bremse с энергоаккумуляторами!
"""

import math
import bpy
import bmesh

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_box, make_cylinder, make_hollow_cylinder, assign_planar_uv,
)


def _make_bus_tire_295_80(name, loc_x, col, parent):
    """Строит реалистичную автобусную шину 295/80 R22.5 (Ø 1.040 м, ширина 0.295 м) с 4 канавками протектора."""
    r_out = S.TIRE_RADIUS         # 0.520 м
    r_rim = S.RIM_RADIUS - 0.006  # 0.280 м (плотная посадка на обод 22.5"!)
    hw = S.TIRE_WIDTH * 0.5       # 0.1475 м

    profile = [
        (-hw * 0.84, r_rim),
        (-hw * 0.96, r_rim + 0.068),
        (-hw * 1.00, r_rim + 0.142),
        (-hw * 0.97, r_out - 0.032),
        (-hw * 0.86, r_out - 0.005),
        (-hw * 0.62, r_out),
        (-hw * 0.56, r_out - 0.012),  # канавка 1
        (-hw * 0.50, r_out),
        (-hw * 0.22, r_out),
        (-hw * 0.16, r_out - 0.013),  # канавка 2
        (-hw * 0.10, r_out),
        ( hw * 0.10, r_out),
        ( hw * 0.16, r_out - 0.013),  # канавка 3
        ( hw * 0.22, r_out),
        ( hw * 0.50, r_out),
        ( hw * 0.56, r_out - 0.012),  # канавка 4
        ( hw * 0.62, r_out),
        ( hw * 0.86, r_out - 0.005),
        ( hw * 0.97, r_out - 0.032),
        ( hw * 1.00, r_rim + 0.142),
        ( hw * 0.96, r_rim + 0.068),
        ( hw * 0.84, r_rim),
    ]

    bm = bmesh.new()
    n_ang = 56
    rings = []
    for k in range(n_ang):
        a = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for px, pr in profile:
            r_use = pr
            if abs(px) > hw * 0.64 and pr > r_out - 0.016 and (k % 2 == 0):
                r_use += 0.0032
            ring.append(bm.verts.new((loc_x + px, r_use * ca, r_use * sa)))
        rings.append(ring)

    n_p = len(profile)
    for k in range(n_ang):
        k2 = (k + 1) % n_ang
        for j in range(n_p - 1):
            bm.faces.new((rings[k][j], rings[k2][j], rings[k2][j + 1], rings[k][j + 1]))
        bm.faces.new((rings[k][-1], rings[k2][-1], rings[k2][0], rings[k][0]))

    return create_mesh_object(name, bm, mat_name="tire_rubber", col=col, parent=parent,
                              smooth=True, edge_split_deg=40.0)


def _make_setra_rim_22_5(name, side, loc_x, is_dual_outer, col, parent):
    """
    Строит 10-болтовый автобусный диск 22.5" Setra S 315 NF с хром-кольцами (фото 01!):
    - Передний: выпуклая тарелка, 10 вентиляционных отверстий, хромированное защитное кольцо гаек и ступица!
    - Задний (двускатная спарка): глубокий вогнутый диск, хром-ободок и мощная ступица портального редуктора!
    """
    r_rim = S.RIM_RADIUS  # 0.28575 м
    hw = 0.122

    # Обод диска
    make_hollow_cylinder(f"{name}_Barrel", r_outer=r_rim, r_inner=r_rim - 0.022, depth=hw * 2.0,
                         segments=44, axis="X", location=(loc_x, 0.0, 0.0),
                         mat_name="steel_wheel_silver", col=col, parent=parent)
    # Хромированное наружное декоративное кольцо обода Setra!
    make_hollow_cylinder(f"{name}_ChromeRimRing", r_outer=r_rim + 0.004, r_inner=r_rim - 0.028, depth=0.018,
                         segments=44, axis="X", location=(loc_x + side * (hw - 0.004), 0.0, 0.0),
                         mat_name="chrome", col=col, parent=parent)

    bm = bmesh.new()
    n_ang = 40
    if not is_dual_outer:
        prof = [
            (r_rim - 0.020, -side * 0.028),
            (r_rim - 0.045,  side * 0.048),
            (0.175,          side * 0.078),
            (0.110,          side * 0.080),
            (0.085,          side * 0.072),
        ]
    else:
        prof = [
            (r_rim - 0.020,  side * 0.082),
            (r_rim - 0.048, -side * 0.058),
            (0.180,         -side * 0.098),
            (0.115,         -side * 0.098),
            (0.092,         -side * 0.088),
        ]
    rings = []
    for k in range(n_ang):
        a = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((loc_x + dx, pr * ca, pr * sa)) for pr, dx in prof])
    for k in range(n_ang):
        k2 = (k + 1) % n_ang
        for j in range(len(prof) - 1):
            bm.faces.new((rings[k][j], rings[k2][j], rings[k2][j + 1], rings[k][j + 1]))
    dish_obj = create_mesh_object(f"{name}_Dish", bm, mat_name="steel_wheel_silver", col=col, parent=parent,
                                  smooth=True, edge_split_deg=35.0)
    mod = dish_obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = 0.014
    mod.offset = 0.0

    # 10 вентиляционных окон + 10 колёсных гаек с хром-колпачками (PCD 335 мм!)
    x_vent = loc_x + (side * 0.058 if not is_dual_outer else -side * 0.070)
    x_nut = loc_x + (side * 0.090 if not is_dual_outer else -side * 0.086)
    for k in range(10):
        a = 2.0 * math.pi * k / 10.0
        make_cylinder(f"{name}_Vent_{k}", radius=0.024, depth=0.028, segments=12, axis="X",
                      location=(x_vent, 0.222 * math.cos(a), 0.222 * math.sin(a)),
                      mat_name="wheel_hub_dark", col=col, parent=parent)
        make_cylinder(f"{name}_LugNut_{k}", radius=0.0145, depth=0.036, segments=6, axis="X",
                      location=(x_nut, 0.148 * math.cos(a), 0.148 * math.sin(a)),
                      mat_name="chrome", col=col, parent=parent)

    if not is_dual_outer:
        # Хромированное защитное кольцо гаек Setra + ступичный колпак
        make_hollow_cylinder(f"{name}_ChromeNutRing", r_outer=0.174, r_inner=0.124, depth=0.028,
                             segments=36, axis="X", location=(loc_x + side * 0.092, 0.0, 0.0),
                             mat_name="chrome", col=col, parent=parent)
        make_cylinder(f"{name}_HubCap", radius=0.096, depth=0.100, segments=28, axis="X",
                      location=(loc_x + side * 0.066, 0.0, 0.0), bevel=0.014,
                      mat_name="steel_wheel_silver", col=col, parent=parent)
    else:
        # Задняя ступица портального редуктора ZF AV 132 + соединительная проставка между спаренными дисками
        make_cylinder(f"{name}_PortalHub", radius=0.114, depth=0.175, segments=28, axis="X",
                      location=(loc_x - side * 0.045, 0.0, 0.0), bevel=0.015,
                      mat_name="wheel_hub_dark", col=col, parent=parent)
        make_cylinder(f"{name}_DualSpacer", radius=0.168, depth=S.REAR_DUAL_GAP, segments=24, axis="X",
                      location=(0.0, 0.0, 0.0), mat_name="chassis_frame_grey", col=col, parent=parent)


def _build_air_disc_brake(name, side, x_rotor, col, spin_parent, knuckle_parent):
    """Пневматический дисковый тормоз Knorr-Bremse Ø430 мм (вентилируемый диск + суппорт + энергоаккумулятор!)."""
    r_disc = 0.215  # Ø430 мм
    rot = make_cylinder(f"{name}_RotorDisc", radius=r_disc, depth=0.046, segments=40, axis="X",
                        location=(x_rotor, 0.0, 0.0), bevel=0.004,
                        mat_name="brake_rotor", col=col, parent=spin_parent)
    assign_planar_uv(rot.data, axis="X")
    make_cylinder(f"{name}_RotorHat", radius=0.134, depth=0.132, segments=28, axis="X",
                  location=(x_rotor + side * 0.048, 0.0, 0.0),
                  mat_name="cast_iron_block", col=col, parent=spin_parent)

    # Массивный пневмосуппорт Knorr-Bremse + колодки + пневмокамера
    make_box(f"{name}_CaliperBody", size=(0.138, 0.218, 0.168),
             location=(x_rotor - side * 0.025, -0.155, 0.025), bevel=0.018,
             mat_name="brake_caliper", col=col, parent=knuckle_parent)
    make_box(f"{name}_BrakePads", size=(0.090, 0.176, 0.108),
             location=(x_rotor, -0.155, 0.025), bevel=0.006,
             mat_name="friction_pad", col=col, parent=knuckle_parent)
    make_cylinder(f"{name}_AirBrakeChamber", radius=0.074, depth=0.180, segments=22, axis="X",
                  location=(x_rotor - side * 0.148, -0.155, 0.055), bevel=0.012,
                  mat_name="chassis_black", col=col, parent=knuckle_parent)
    make_cylinder(f"{name}_AirChamberClamp", radius=0.078, depth=0.018, segments=22, axis="X",
                  location=(x_rotor - side * 0.154, -0.155, 0.055),
                  mat_name="machined_steel", col=col, parent=knuckle_parent)


def build_wheels_and_brakes(root):
    """Собирает все 6 шин 295/80 R22.5 (Ø 1.04 м: 2 передних + 4 спаренных задних!) и 4 пневмотормоза Ø430 мм."""
    col = get_or_create_collection("04_Wheels_22_5_And_Brakes")
    pivots = {}

    # 1. Передние управляемые колёса (FL, FR) на независимой оси ZF RL 75 E
    for side, tag in [(-1, "FL"), (1, "FR")]:
        steer_piv = make_empty(f"Wheel_{tag}_Steer", location=(side * S.HALF_TRACK_F, S.Y_FRONT_AXLE, S.TIRE_RADIUS),
                               col=col, parent=root, size=0.08)
        spin_piv = make_empty(f"Wheel_{tag}_Spin", location=(0.0, 0.0, 0.0),
                              col=col, parent=steer_piv, size=0.06)
        pivots[f"Wheel_{tag}_Steer"] = steer_piv
        pivots[f"Wheel_{tag}_Spin"] = spin_piv

        _make_bus_tire_295_80(f"Tire_{tag}", 0.0, col, spin_piv)
        _make_setra_rim_22_5(f"Rim_{tag}", side, 0.0, False, col, spin_piv)
        _build_air_disc_brake(f"Brake_{tag}", side, -side * 0.115, col, spin_piv, steer_piv)

        # Поворотный кулак независимой передней подвески ZF RL 75 E (жёстко стыкуется с шаровыми рычагов!)
        make_box(f"FrontKnuckle_{tag}", size=(0.135, 0.185, 0.34),
                 location=(-side * 0.165, 0.0, 0.0), bevel=0.018,
                 mat_name="forged_steel", col=col, parent=steer_piv)
        make_cylinder(f"FrontSpindle_{tag}", radius=0.068, depth=0.22, segments=20, axis="X",
                      location=(-side * 0.075, 0.0, 0.0),
                      mat_name="machined_steel", col=col, parent=steer_piv)

    # 2. Задние ДВУСКАТНЫЕ (СПАРЕННЫЕ!) ведущие колёса (RL, RR -> 4 задних шины!) на портальном мосту ZF AV 132
    for side, tag in [(-1, "RL"), (1, "RR")]:
        hub_piv = make_empty(f"Wheel_{tag}_Hub", location=(side * S.HALF_TRACK_R_MID, S.Y_REAR_AXLE, S.TIRE_RADIUS),
                             col=col, parent=root, size=0.08)
        spin_piv = make_empty(f"Wheel_{tag}_Spin", location=(0.0, 0.0, 0.0),
                              col=col, parent=hub_piv, size=0.06)
        pivots[f"Wheel_{tag}_Spin"] = spin_piv

        dx_out = side * (S.HALF_TRACK_R_OUT - S.HALF_TRACK_R_MID)
        dx_in  = side * (S.HALF_TRACK_R_IN  - S.HALF_TRACK_R_MID)

        # Наружная и внутренняя шины спарки!
        _make_bus_tire_295_80(f"Tire_{tag}_Outer", dx_out, col, spin_piv)
        _make_bus_tire_295_80(f"Tire_{tag}_Inner", dx_in,  col, spin_piv)
        _make_setra_rim_22_5(f"Rim_{tag}_Outer", side, dx_out, True, col, spin_piv)
        make_hollow_cylinder(f"Rim_{tag}_InnerBarrel", r_outer=S.RIM_RADIUS, r_inner=S.RIM_RADIUS - 0.022,
                             depth=0.24, segments=36, axis="X", location=(dx_in, 0.0, 0.0),
                             mat_name="steel_wheel_silver", col=col, parent=spin_piv)
        # Тормозной диск и пневмосуппорт внутри внутреннего колеса спарки
        _build_air_disc_brake(f"Brake_{tag}", side, dx_in - side * 0.095, col, spin_piv, hub_piv)

    return pivots
