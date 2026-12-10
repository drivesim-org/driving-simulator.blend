# -*- coding: utf-8 -*-
"""
Колёса 22.5" (шины 275/70 R22.5, Ø 0.96 м!) и пневматические дисковые тормоза Ø430 мм
для Mercedes-Benz Citaro O 530 (1998):
- Передняя ось: односкатные 10-болтовые стальные диски с фирменным защитным кольцом гаек Mercedes-Benz!
- Задняя ось: ДВУСКАТНАЯ (спаренная, 4 задних колеса!) с глубокими вогнутыми стальными дисками
  и массивными крышками планетарных портальных редукторов ZF AV 132!
- Вентилируемые тормозные диски Ø430 мм + массивные пневмосуппорты Knorr-Bremse с энергоаккумуляторами!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_box, make_cylinder, make_hollow_cylinder, assign_planar_uv,
)


def _make_bus_tire(name, loc_x, col, parent):
    """Строит реалистичную автобусную шину 275/70 R22.5 (Ø 0.960 м, ширина 0.275 м) с канавками протектора."""
    r_out = S.TIRE_RADIUS        # 0.480 м
    r_rim = S.RIM_RADIUS - 0.006 # 0.280 м (плотная посадка на обод!)
    hw = S.TIRE_WIDTH * 0.5      # 0.1375 м

    # Профиль сечения шины в плоскости (x, r) с 4 глубокими продольными водоотводящими канавками
    profile = [
        (-hw * 0.84, r_rim),
        (-hw * 0.96, r_rim + 0.055),
        (-hw * 1.00, r_rim + 0.120),
        (-hw * 0.97, r_out - 0.028),
        (-hw * 0.86, r_out - 0.004),
        (-hw * 0.62, r_out),
        (-hw * 0.56, r_out - 0.011),  # канавка 1
        (-hw * 0.50, r_out),
        (-hw * 0.22, r_out),
        (-hw * 0.16, r_out - 0.012),  # канавка 2
        (-hw * 0.10, r_out),
        ( hw * 0.10, r_out),
        ( hw * 0.16, r_out - 0.012),  # канавка 3
        ( hw * 0.22, r_out),
        ( hw * 0.50, r_out),
        ( hw * 0.56, r_out - 0.011),  # канавка 4
        ( hw * 0.62, r_out),
        ( hw * 0.86, r_out - 0.004),
        ( hw * 0.97, r_out - 0.028),
        ( hw * 1.00, r_rim + 0.120),
        ( hw * 0.96, r_rim + 0.055),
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
            # Лёгкие поперечные плечевые грунтозацепы
            r_use = pr
            if abs(px) > hw * 0.64 and pr > r_out - 0.015 and (k % 2 == 0):
                r_use += 0.003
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


def _make_bus_steel_rim(name, side, loc_x, is_dual_outer, col, parent):
    """
    Строит тяжёлый 10-болтовый стальной автобусный диск 22.5":
    - Спереди: выпуклый диск с 10 вентиляционными отверстиями + фирменное серебристое защитное кольцо гаек!
    - Сзади (наружный двускатный): глубокий вогнутый (перевёрнутый) диск с 10 шпильками и колпаком портального редуктора!
    """
    r_rim = S.RIM_RADIUS  # 0.28575 м
    hw = 0.115

    # Наружный обод (бочка диска)
    make_hollow_cylinder(f"{name}_Barrel", r_outer=r_rim, r_inner=r_rim - 0.022, depth=hw * 2.0,
                         segments=44, axis="X", location=(loc_x, 0.0, 0.0),
                         mat_name="steel_wheel_silver", col=col, parent=parent)

    # Центральный штампованный диск-тарелка (выпуклый спереди, глубоко утопленный сзади!)
    bm = bmesh.new()
    n_ang = 40
    if not is_dual_outer:
        # Передний выпуклый профиль
        prof = [
            (r_rim - 0.020, -side * 0.030),
            (r_rim - 0.045,  side * 0.045),
            (0.175,          side * 0.072),
            (0.110,          side * 0.075),
            (0.085,          side * 0.068),
        ]
    else:
        # Задний глубокий вогнутый (реверсивный) двускатный диск (фото 01/03!)
        prof = [
            (r_rim - 0.020,  side * 0.075),
            (r_rim - 0.048, -side * 0.055),
            (0.180,         -side * 0.095),
            (0.115,         -side * 0.095),
            (0.092,         -side * 0.085),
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

    # 10 тёмных вентиляционных окон по окружности диска + 10 колёсных гаек (PCD 335 мм -> R=0.1675 м!)
    x_vent = loc_x + (side * 0.056 if not is_dual_outer else -side * 0.068)
    x_nut = loc_x + (side * 0.086 if not is_dual_outer else -side * 0.082)
    for k in range(10):
        a = 2.0 * math.pi * k / 10.0
        # Вентиляционный вырез (тёмный рельефный ободок)
        make_cylinder(f"{name}_Vent_{k}", radius=0.022, depth=0.026, segments=12, axis="X",
                      location=(x_vent, 0.222 * math.cos(a), 0.222 * math.sin(a)),
                      mat_name="wheel_hub_dark", col=col, parent=parent)
        # Болт/гайка крепления 22.5"
        make_cylinder(f"{name}_LugNut_{k}", radius=0.014, depth=0.032, segments=6, axis="X",
                      location=(x_nut, 0.148 * math.cos(a), 0.148 * math.sin(a)),
                      mat_name="machined_steel", col=col, parent=parent)

    if not is_dual_outer:
        # Фирменное переднее ЗАЩИТНОЕ КОЛЬЦО ГАЕК Mercedes-Benz Citaro (фото 03!)
        make_hollow_cylinder(f"{name}_NutSafetyRing", r_outer=0.172, r_inner=0.125, depth=0.026,
                             segments=36, axis="X", location=(loc_x + side * 0.088, 0.0, 0.0),
                             mat_name="steel_wheel_silver", col=col, parent=parent)
        # Центральный ступичный колпак передней оси
        make_cylinder(f"{name}_HubCap", radius=0.095, depth=0.095, segments=28, axis="X",
                      location=(loc_x + side * 0.062, 0.0, 0.0), bevel=0.012,
                      mat_name="wheel_hub_dark", col=col, parent=parent)
    else:
        # Задняя ступица портального редуктора ZF AV 132 (массивный цилиндр с крышкой внутри глубокого диска!)
        make_cylinder(f"{name}_PortalHub", radius=0.112, depth=0.165, segments=28, axis="X",
                      location=(loc_x - side * 0.045, 0.0, 0.0), bevel=0.014,
                      mat_name="wheel_hub_dark", col=col, parent=parent)
        # Связующая ступичная проставка между внутренним и наружным спаренным диском
        make_cylinder(f"{name}_DualSpacer", radius=0.165, depth=S.REAR_DUAL_GAP, segments=24, axis="X",
                      location=(0.0, 0.0, 0.0), mat_name="chassis_frame_grey", col=col, parent=parent)


def _build_air_disc_brake(name, side, x_rotor, col, spin_parent, knuckle_parent):
    """Пневматический дисковый тормоз Knorr-Bremse Ø430 мм (вентилируемый диск + суппорт + пневмокамера!)."""
    r_disc = 0.215  # Ø430 мм!
    # 1. Вентилируемый тормозной диск (вращается вместе с колесом!)
    rot = make_cylinder(f"{name}_RotorDisc", radius=r_disc, depth=0.045, segments=40, axis="X",
                        location=(x_rotor, 0.0, 0.0), bevel=0.004,
                        mat_name="brake_rotor", col=col, parent=spin_parent)
    assign_planar_uv(rot.data, axis="X")
    # Ступичный барабан диска (связывает диск со ступицей)
    make_cylinder(f"{name}_RotorHat", radius=0.132, depth=0.125, segments=28, axis="X",
                  location=(x_rotor + side * 0.045, 0.0, 0.0),
                  mat_name="cast_iron_block", col=col, parent=spin_parent)

    # 2. Массивный пневматический суппорт Knorr-Bremse (закреплён на поворотном кулаке/мосту!)
    make_box(f"{name}_CaliperBody", size=(0.135, 0.215, 0.165),
             location=(x_rotor - side * 0.025, -0.155, 0.025), bevel=0.018,
             mat_name="brake_caliper", col=col, parent=knuckle_parent)
    make_box(f"{name}_BrakePads", size=(0.088, 0.175, 0.105),
             location=(x_rotor, -0.155, 0.025), bevel=0.006,
             mat_name="friction_pad", col=col, parent=knuckle_parent)
    # Пневматический тормозной цилиндр-энергоаккумулятор на суппорте
    make_cylinder(f"{name}_AirBrakeChamber", radius=0.072, depth=0.175, segments=22, axis="X",
                  location=(x_rotor - side * 0.145, -0.155, 0.055), bevel=0.012,
                  mat_name="chassis_black", col=col, parent=knuckle_parent)
    make_cylinder(f"{name}_AirChamberClamp", radius=0.076, depth=0.018, segments=22, axis="X",
                  location=(x_rotor - side * 0.150, -0.155, 0.055),
                  mat_name="machined_steel", col=col, parent=knuckle_parent)


def build_wheels_and_brakes(root):
    """Собирает все 6 шин (2 передних + 4 спаренных задних 275/70 R22.5) и 4 пневмотормоза Ø430 мм."""
    col = get_or_create_collection("04_Wheels_22_5_And_Brakes")
    pivots = {}

    # 1. Передние управляемые колёса (FL, FR)
    for side, tag in [(-1, "FL"), (1, "FR")]:
        steer_piv = make_empty(f"Wheel_{tag}_Steer", location=(side * S.HALF_TRACK_F, S.Y_FRONT_AXLE, S.TIRE_RADIUS),
                               col=col, parent=root, size=0.10)
        spin_piv = make_empty(f"Wheel_{tag}_Spin", location=(0.0, 0.0, 0.0),
                              col=col, parent=steer_piv, size=0.08)
        pivots[f"Wheel_{tag}_Steer"] = steer_piv
        pivots[f"Wheel_{tag}_Spin"] = spin_piv

        _make_bus_tire(f"Tire_{tag}", 0.0, col, spin_piv)
        _make_bus_steel_rim(f"Rim_{tag}", side, 0.0, is_dual_outer=False, col=col, parent=spin_piv)
        _build_air_disc_brake(f"Brake_{tag}", side, -side * 0.115, col, spin_piv, steer_piv)
        # Поворотный кулак (связывает тормоз и колесо с передней осью!)
        make_box(f"Front_Knuckle_{tag}", size=(0.14, 0.16, 0.24),
                 location=(-side * 0.175, 0.0, 0.0), bevel=0.016,
                 mat_name="forged_steel", col=col, parent=steer_piv)

    # 2. Задние ведущие ДВУСКАТНЫЕ (спаренные!) колёса (RL, RR: по 2 шины на каждую сторону!)
    dx_half = S.REAR_DUAL_GAP * 0.5  # 0.158 м
    for side, tag in [(-1, "RL"), (1, "RR")]:
        hub_piv = make_empty(f"Wheel_{tag}_Carrier", location=(side * S.HALF_TRACK_R_MID, S.Y_REAR_AXLE, S.TIRE_RADIUS),
                             col=col, parent=root, size=0.10)
        spin_piv = make_empty(f"Wheel_{tag}_Spin", location=(0.0, 0.0, 0.0),
                              col=col, parent=hub_piv, size=0.08)
        pivots[f"Wheel_{tag}_Spin"] = spin_piv

        # Наружная и внутренняя шины спарки!
        _make_bus_tire(f"Tire_{tag}_Outer",  side * dx_half, col, spin_piv)
        _make_bus_tire(f"Tire_{tag}_Inner", -side * dx_half, col, spin_piv)
        # Наружный глубокий вогнутый диск + внутренний обод спарки
        _make_bus_steel_rim(f"Rim_{tag}_Outer", side, side * dx_half, is_dual_outer=True, col=col, parent=spin_piv)
        make_hollow_cylinder(f"Rim_{tag}_InnerBarrel", r_outer=S.RIM_RADIUS, r_inner=S.RIM_RADIUS - 0.022,
                             depth=0.22, segments=36, axis="X", location=(-side * dx_half, 0.0, 0.0),
                             mat_name="steel_wheel_silver", col=col, parent=spin_piv)
        # Задний пневмотормоз Ø430 мм внутри портального моста
        _build_air_disc_brake(f"Brake_{tag}", side, -side * 0.215, col, spin_piv, hub_piv)

    return pivots
