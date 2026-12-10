# -*- coding: utf-8 -*-
"""
Колёса Opel Zafira A (1999 Original Shape):
- Классические 15" 5-лучевые литые диски Opel OEM (6J x 15, разболтовка 5x110, R = 55 мм)
  с 3D-эмблемой Opel Blitz на центральном колпачке!
- Шины 195/65 R15 (Ø635 мм) с 4 кольцевыми канавками протектора;
- Дисковые тормоза спереди (вентилируемые Ø280 мм) и сзади (цельные Ø264 мм) с суппортами Lucas/ATE;
- Подвесная полноразмерная 15" запаска в металлической корзине под задним свесом (как в реальной
  Zafira A из-за складывающегося в пол 3-го ряда Flex7!), строго внутри контура заднего бампера!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, assign_planar_uv, make_opel_blitz_emblem,
)


def _build_tire_mesh(name, col, parent):
    """Реалистичная шина 195/65 R15 (высокий профиль 65%) с 4 кольцевыми канавками протектора."""
    r_rim = S.RIM_RADIUS - 0.002
    r_out = S.TIRE_RADIUS
    hw = S.TIRE_WIDTH * 0.5
    n_ang = 56
    prof = [
        (-hw * 0.86, r_rim),
        (-hw * 0.94, r_rim + 0.028),
        (-hw * 1.00, r_rim + 0.066),
        (-hw * 0.96, r_out - 0.024),
        (-hw * 0.84, r_out - 0.004),
        (-hw * 0.62, r_out),
        (-hw * 0.54, r_out - 0.005),
        (-hw * 0.48, r_out),
        (-hw * 0.20, r_out),
        (-hw * 0.14, r_out - 0.0055),
        (-hw * 0.08, r_out),
        ( hw * 0.08, r_out),
        ( hw * 0.14, r_out - 0.0055),
        ( hw * 0.20, r_out),
        ( hw * 0.48, r_out),
        ( hw * 0.54, r_out - 0.005),
        ( hw * 0.62, r_out),
        ( hw * 0.84, r_out - 0.004),
        ( hw * 0.96, r_out - 0.024),
        ( hw * 1.00, r_rim + 0.066),
        ( hw * 0.94, r_rim + 0.028),
        ( hw * 0.86, r_rim),
    ]
    grid = []
    for k in range(n_ang):
        a = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(a), math.sin(a)
        row = [Vector((px, pr * ca, pr * sa)) for (px, pr) in prof]
        grid.append(row)
    return create_mesh_object(name, build_grid_bmesh(grid, closed_u=True, closed_v=True),
                              mat_name="tire_rubber", col=col, parent=parent,
                              smooth=True, edge_split_deg=45.0)


def _build_opel_5spoke_15_rim(prefix, side, col, parent):
    """
    Классический 15" 5-лучевой литой диск Opel Zafira A / Astra G OEM (разболтовка 5x110, R = 55 мм):
    - гладкий литой обод с полированной кромкой;
    - 5 широких скульптурных лучей Opel с мягким расширением к ободу и центральной гранью;
    - центральная ступица с 5 болтовыми колодцами 5x110 (R = 55 мм) и стальными болтами;
    - центральный колпачок с 3D-эмблемой Opel Blitz (кольцо + молния!);
    - резиновый вентиль подкачки.
    """
    s = side
    objs = []
    r_rim = S.RIM_RADIUS
    hw = S.TIRE_WIDTH * 0.44

    # 1. Внешняя и внутренняя бочка обода 15"
    n_ang = 48
    barrel_prof = [
        (-s * hw,        r_rim),
        (-s * hw,        r_rim - 0.012),
        (-s * hw * 0.55, r_rim - 0.020),
        ( s * hw * 0.55, r_rim - 0.020),
        ( s * hw * 0.88, r_rim - 0.011),
        ( s * hw,        r_rim - 0.009),
        ( s * hw,        r_rim + 0.002),
        ( s * hw * 0.90, r_rim + 0.004),
        (-s * hw * 0.90, r_rim + 0.004),
    ]
    g_bar = []
    for k in range(n_ang):
        a = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(a), math.sin(a)
        g_bar.append([Vector((px, pr * ca, pr * sa)) for (px, pr) in barrel_prof])
    objs.append(create_mesh_object(f"{prefix}_RimBarrel", build_grid_bmesh(g_bar, closed_u=True, closed_v=True),
                                   mat_name="alloy_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    # 2. ПЯТЬ широких классических 5-лучевых спиц Opel Zafira A (5x110!)
    for i_sp in range(5):
        ang = 2.0 * math.pi * i_sp / 5.0
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca
        g_sp = []
        # Широкие выразительные лучи с мягким рёбрышком посередине и фасками
        for (r_p, w_p, x_face, thick) in [
            (0.062, 0.025, s * (hw - 0.014), 0.022),
            (0.105, 0.028, s * (hw - 0.010), 0.020),
            (0.150, 0.029, s * (hw - 0.009), 0.018),
            (0.184, 0.032, s * (hw - 0.012), 0.015),
        ]:
            row = [
                Vector((x_face - s * 0.002, r_p * ca - tx * w_p,          r_p * sa - ty * w_p)),
                Vector((x_face + s * 0.002, r_p * ca,                     r_p * sa)),
                Vector((x_face - s * 0.002, r_p * ca + tx * w_p,          r_p * sa + ty * w_p)),
                Vector((x_face - s * thick, r_p * ca + tx * (w_p * 0.78), r_p * sa + ty * (w_p * 0.78))),
                Vector((x_face - s * thick, r_p * ca - tx * (w_p * 0.78), r_p * sa - ty * (w_p * 0.78))),
            ]
            g_sp.append(row)
        objs.append(create_mesh_object(f"{prefix}_Spoke_{i_sp+1}",
                                       build_grid_bmesh(g_sp, closed_v=True),
                                       mat_name="alloy_silver", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

    # 3. Центральная ступица + 5 болтов разболтовки 5x110 (R = 55 мм!) + 3D-эмблема Opel Blitz
    objs.append(make_cylinder(f"{prefix}_HubCenter", radius=0.075, depth=0.036, segments=32,
                              axis="X", location=(s * (hw - 0.028), 0.0, 0.0), bevel=0.004,
                              mat_name="alloy_silver", col=col, parent=parent))
    for ib in range(5):
        # Болты стоят ровно между лучами (смещение +36°) — как на оригинальных 5-лучевых дисках Opel!
        ba = 2.0 * math.pi * (ib + 0.5) / 5.0
        by, bz = 0.055 * math.cos(ba), 0.055 * math.sin(ba)
        objs.append(make_cylinder(f"{prefix}_LugWell_{ib+1}", radius=0.012, depth=0.016, segments=12,
                                  axis="X", location=(s * (hw - 0.016), by, bz),
                                  mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"{prefix}_LugBolt_{ib+1}", radius=0.0085, depth=0.014, segments=6,
                                  axis="X", location=(s * (hw - 0.011), by, bz),
                                  mat_name="machined_steel", col=col, parent=parent))

    # Центральный колпачок с 3D-эмблемой Opel Blitz
    objs.append(make_cylinder(f"{prefix}_CenterCap", radius=0.033, depth=0.010, segments=28,
                              axis="X", location=(s * (hw - 0.009), 0.0, 0.0), bevel=0.002,
                              mat_name="alloy_silver", col=col, parent=parent))
    _, cap_objs = make_opel_blitz_emblem(
        f"{prefix}_CapBlitz", radius=0.026, depth=0.005, axis="X", face_sign=float(s),
        location=(s * (hw - 0.004), 0.0, 0.0), col=col, parent=parent,
        with_backing=True, backing_mat="gloss_black"
    )
    objs.extend(cap_objs)

    objs.append(make_cylinder(f"{prefix}_ValveStem", radius=0.004, depth=0.024, segments=10,
                              axis="Z", location=(s * (hw - 0.020), 0.0, r_rim - 0.022),
                              mat_name="rubber_black", col=col, parent=parent))
    return objs


def _build_brake_assembly(prefix, side, is_front, col, spin_parent, steer_parent):
    """
    Дисковая тормозная система Opel Zafira A 2.0 DTI 16V (5x110):
    - Передние: вентилируемый диск Ø280 мм (R = 0.140) + чугунный суппорт ATE 57;
    - Задние: цельный диск Ø264 мм (R = 0.132) + суппорт Lucas/Bosch с механизмом ручника!
    """
    s = side
    r_disc = 0.140 if is_front else 0.132
    x_disc = -s * 0.056

    rot = make_cylinder(f"{prefix}_BrakeRotor", radius=r_disc, depth=0.024 if is_front else 0.012,
                        segments=40, axis="X", location=(x_disc, 0.0, 0.0), bevel=0.0015,
                        mat_name="brake_rotor", col=col, parent=spin_parent)
    assign_planar_uv(rot.data, axis="X")
    make_cylinder(f"{prefix}_RotorHat", radius=0.070, depth=0.044, segments=28,
                  axis="X", location=(x_disc + s * 0.016, 0.0, 0.0), bevel=0.003,
                  mat_name="cast_iron_block", col=col, parent=spin_parent)

    make_cylinder(f"{prefix}_DustShield", radius=r_disc + 0.008, depth=0.003, segments=32,
                  axis="X", location=(x_disc - s * 0.016, 0.0, 0.0),
                  mat_name="chassis_black", col=col, parent=steer_parent)

    y_cal = (r_disc - 0.026) if is_front else -(r_disc - 0.026)
    z_cal = 0.026 if is_front else 0.028
    make_box(f"{prefix}_CaliperBody", size=(0.072, 0.068, 0.122 if is_front else 0.102),
             location=(x_disc, y_cal, z_cal), bevel=0.010,
             mat_name="brake_caliper", col=col, parent=steer_parent)
    make_box(f"{prefix}_CaliperBracket", size=(0.052, 0.046, 0.142 if is_front else 0.116),
             location=(x_disc - s * 0.014, y_cal * 0.96, z_cal), bevel=0.006,
             mat_name="cast_iron_block", col=col, parent=steer_parent)
    for px_off, ptag in [(-0.018, "In"), (0.018, "Out")]:
        make_box(f"{prefix}_BrakePad_{ptag}", size=(0.011, 0.040, 0.088 if is_front else 0.070),
                 location=(x_disc + s * px_off, y_cal, z_cal), bevel=0.002,
                 mat_name="friction_pad", col=col, parent=steer_parent)
    make_tube_along_points(
        f"{prefix}_CaliperSpring",
        [(x_disc + s * 0.036, y_cal, z_cal + 0.044),
         (x_disc + s * 0.042, y_cal, z_cal),
         (x_disc + s * 0.036, y_cal, z_cal - 0.044)],
        radius=0.0028, segments=6, samples=8, mat_name="machined_steel", col=col, parent=steer_parent
    )


def build_wheels_and_brakes(root_parent):
    """
    Собирает 4 основных 15" 5-лучевых колеса Opel (5x110) + дисковые тормоза спереди и сзади,
    а также 5-ю подвесную 15" запаску под задним свесом (строго внутри контура заднего бампера!).
    """
    col = get_or_create_collection("04_Wheels_Brakes")
    pivots = {}

    wheel_specs = [
        ("Wheel_FL", -1, True,  -S.HALF_TRACK_F, S.Y_FRONT_AXLE),
        ("Wheel_FR",  1, True,   S.HALF_TRACK_F, S.Y_FRONT_AXLE),
        ("Wheel_RL", -1, False, -S.HALF_TRACK_R, S.Y_REAR_AXLE),
        ("Wheel_RR",  1, False,  S.HALF_TRACK_R, S.Y_REAR_AXLE),
    ]
    for wname, side, is_front, wx, wy in wheel_specs:
        steer_emp = make_empty(f"{wname}_Steer_Pivot", location=(wx, wy, S.TIRE_RADIUS),
                               col=col, parent=root_parent, size=0.03)
        spin_emp = make_empty(f"{wname}_Spin_Pivot", location=(0.0, 0.0, 0.0),
                              col=col, parent=steer_emp, size=0.025)
        _build_tire_mesh(f"{wname}_Tire", col, spin_emp)
        _build_opel_5spoke_15_rim(wname, side, col, spin_emp)
        _build_brake_assembly(wname, side, is_front, col, spin_emp, steer_emp)
        pivots[f"{wname}_Steer"] = steer_emp
        pivots[f"{wname}_Spin"] = spin_emp

    # ПОДВЕСНАЯ 15" ЗАПАСКА ПОД ЗАДНИМ СШЕСОМ ZAFIRA A (в металлической корзине из-за 3-го ряда Flex7!)
    # Центр (0.095, -1.685, 0.282) -> Y в [-2.0025 .. -1.3675] — СТРОГО внутри контура заднего бампера (-2.09)!
    spare_emp = make_empty("Spare_Wheel_Underfloor_15", location=(0.095, -1.685, 0.282),
                           rotation=(0.0, math.pi * 0.5, 0.0), col=col, parent=root_parent, size=0.03)
    _build_tire_mesh("Spare_Tire_195_65R15", col, spare_emp)
    _build_opel_5spoke_15_rim("Spare_Opel15", 1, col, spare_emp)
    # Центральный шток крепления корзины к днищу багажника
    make_cylinder("Spare_Basket_CenterSpindle", radius=0.024, depth=0.19, segments=16,
                  axis="X", location=(-0.03, 0.0, 0.0), mat_name="chassis_black",
                  col=col, parent=spare_emp)
    make_box("Spare_Basket_RetainerBar", size=(0.020, 0.24, 0.042),
             location=(0.065, 0.0, 0.0), bevel=0.004,
             mat_name="chassis_black", col=col, parent=spare_emp)

    return pivots
