# -*- coding: utf-8 -*-
"""
Колёса VW T4 OEM 15" штампованные 18-дырочные стальные диски (6J x 15, 5x112, ET55)
с фирменным чёрным центральным колпаком VW (фото 04 & 06!), шины 205/65 R15 (Ø650 мм),
дисковые тормоза на всех 4 колёсах (передние вентилируемые Ø280 мм / задние Ø280 мм)
и полноразмерная 15" запаска в подвесной стальной корзине под задней частью днища!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, assign_planar_uv,
)


def _build_tire_mesh(name, col, parent):
    """Реалистичная микроавтобусная шина 205/65 R15 (высокий профиль, Ø650 мм, 4 продольные канавки)."""
    r_rim = S.RIM_RADIUS - 0.002
    r_out = S.TIRE_RADIUS
    hw = S.TIRE_WIDTH * 0.5
    n_ang = 56
    prof = [
        (-hw * 0.85, r_rim),
        (-hw * 0.96, r_rim + 0.032),
        (-hw * 1.00, r_rim + 0.070),
        (-hw * 0.95, r_out - 0.026),
        (-hw * 0.83, r_out - 0.005),
        (-hw * 0.62, r_out),
        (-hw * 0.54, r_out - 0.0055),
        (-hw * 0.48, r_out),
        (-hw * 0.20, r_out),
        (-hw * 0.14, r_out - 0.006),
        (-hw * 0.08, r_out),
        ( hw * 0.08, r_out),
        ( hw * 0.14, r_out - 0.006),
        ( hw * 0.20, r_out),
        ( hw * 0.48, r_out),
        ( hw * 0.54, r_out - 0.0055),
        ( hw * 0.62, r_out),
        ( hw * 0.83, r_out - 0.005),
        ( hw * 0.95, r_out - 0.026),
        ( hw * 1.00, r_rim + 0.070),
        ( hw * 0.96, r_rim + 0.032),
        ( hw * 0.85, r_rim),
    ]
    grid = []
    for k in range(n_ang):
        a = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(a), math.sin(a)
        grid.append([Vector((px, pr * ca, pr * sa)) for (px, pr) in prof])
    return create_mesh_object(name, build_grid_bmesh(grid, closed_u=True, closed_v=True),
                              mat_name="tire_rubber", col=col, parent=parent,
                              smooth=True, edge_split_deg=45.0)


def _build_t4_18hole_steel_rim(prefix, side, col, parent):
    """
    Культовый 15" штампованный стальной диск VW T4 (фото 04 & 06!):
    - серебристый стальной обод с выразительным наружным бортом;
    - штампованная тарелка с 18 НАСТОЯЩИМИ КРУГЛЫМИ ВЕНТИЛЯЦИОННЫМИ ОТВЕРСТИЯМИ по кругу
      (через отверстия реально просвечивают тормозной диск и суппорт!);
    - 5 болтов 5x112 (R = 56 мм) и ФИРМЕННЫЙ ЧЁРНЫЙ ЦЕНТРАЛЬНЫЙ КОЛПАК VW с объёмной эмблемой VW!
    """
    s = side
    objs = []
    r_rim = S.RIM_RADIUS  # 0.1905
    hw = S.TIRE_WIDTH * 0.43

    # 1. Стальной обод диска (бочка + выраженный наружный штампованный кант)
    n_ang = 54  # кратно 18!
    barrel_prof = [
        (-s * hw,        r_rim),
        (-s * hw,        r_rim - 0.014),
        (-s * hw * 0.55, r_rim - 0.022),
        ( s * hw * 0.45, r_rim - 0.022),
        ( s * hw * 0.78, r_rim - 0.013),
        ( s * hw * 0.94, r_rim - 0.008),
        ( s * hw,        r_rim - 0.004),
        ( s * hw,        r_rim + 0.003),
        ( s * hw * 0.88, r_rim + 0.005),
        (-s * hw * 0.88, r_rim + 0.005),
    ]
    g_bar = [[Vector((px, pr * math.cos(2.0 * math.pi * k / n_ang), pr * math.sin(2.0 * math.pi * k / n_ang)))
              for (px, pr) in barrel_prof] for k in range(n_ang)]
    objs.append(create_mesh_object(f"{prefix}_SteelBarrel", build_grid_bmesh(g_bar, closed_u=True, closed_v=True),
                                   mat_name="steel_wheel_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=40.0))

    # 2. Внешнее и внутреннее штампованные кольца тарелки + 18 реальных перемычек (18 круглых отверстий!)
    # Кольцо вокруг отверстий: r_in_ring = 0.116..0.130, отверстия на r = 0.145 (радиус отверстия ~0.0115 м!),
    # наружная ступенька тарелки: r = 0.160..0.178 (плотно стыкуется с ободом!).
    x_dish = s * (hw - 0.026)
    x_hub  = s * (hw - 0.020)

    # Центральный сплошной диск ступицы (r = 0.0..0.131) с фирменным ступенчатым рельефом VW T4
    dish_prof = [
        (0.004, x_hub),
        (0.088, x_hub),
        (0.106, x_hub + s * 0.006),
        (0.120, x_dish + s * 0.004),
        (0.132, x_dish),
        (0.132, x_dish - s * 0.009),
        (0.100, x_hub - s * 0.014),
        (0.004, x_hub - s * 0.014),
    ]
    g_center = [[Vector((px, pr * math.cos(2.0 * math.pi * k / n_ang), pr * math.sin(2.0 * math.pi * k / n_ang)))
                 for (pr, px) in dish_prof] for k in range(n_ang)]
    objs.append(create_mesh_object(f"{prefix}_SteelCenterDish", build_grid_bmesh(g_center, closed_u=True, closed_v=True),
                                   mat_name="steel_wheel_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=38.0))

    # Наружное кольцо тарелки между отверстиями и ободом (r = 0.158..0.176)
    outer_prof = [
        (0.158, x_dish),
        (0.172, x_dish - s * 0.004),
        (0.178, x_dish - s * 0.010),
        (0.178, x_dish - s * 0.018),
        (0.158, x_dish - s * 0.009),
    ]
    g_oring = [[Vector((px, pr * math.cos(2.0 * math.pi * k / n_ang), pr * math.sin(2.0 * math.pi * k / n_ang)))
                for (pr, px) in outer_prof] for k in range(n_ang)]
    objs.append(create_mesh_object(f"{prefix}_SteelOuterRing", build_grid_bmesh(g_oring, closed_u=True, closed_v=True),
                                   mat_name="steel_wheel_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=38.0))

    # 18 штампованных перемычек между 18 круглыми вентиляционными отверстиями!
    # Каждая перемычка имеет форму «песочных часов» (сужается в середине на r = 0.145, расширяется к r=0.130 и r=0.160),
    # образуя 18 чистых КРУГЛЫХ сквозных отверстий диаметром ~23 мм (1-в-1 как на фото 04 и 06!!)!
    bm_web = bmesh.new()
    n_holes = 18
    step_a = 2.0 * math.pi / n_holes
    for ih in range(n_holes):
        a_mid = (ih + 0.5) * step_a
        # 5 радиальных сечений перемычки от r = 0.129 до r = 0.161
        r_steps = [
            (0.129, 0.44 * step_a),
            (0.135, 0.25 * step_a),
            (0.145, 0.18 * step_a),
            (0.155, 0.25 * step_a),
            (0.161, 0.44 * step_a),
        ]
        rings = []
        for r_cur, ha in r_steps:
            a1, a2 = a_mid - ha, a_mid + ha
            pts = [
                Vector((x_dish,           r_cur * math.cos(a1), r_cur * math.sin(a1))),
                Vector((x_dish,           r_cur * math.cos(a2), r_cur * math.sin(a2))),
                Vector((x_dish - s * 0.009, r_cur * math.cos(a2), r_cur * math.sin(a2))),
                Vector((x_dish - s * 0.009, r_cur * math.cos(a1), r_cur * math.sin(a1))),
            ]
            rings.append([bm_web.verts.new(p) for p in pts])
        for ir in range(len(rings) - 1):
            for j in range(4):
                j2 = (j + 1) % 4
                bm_web.faces.new((rings[ir][j], rings[ir][j2], rings[ir + 1][j2], rings[ir + 1][j]))
        bm_web.faces.new(tuple(rings[0]))
        bm_web.faces.new(tuple(reversed(rings[-1])))
    objs.append(create_mesh_object(f"{prefix}_18Hole_Web", bm_web,
                                   mat_name="steel_wheel_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=38.0))

    # 3. ФИРМЕННЫЙ ЧЁРНЫЙ ЦЕНТРАЛЬНЫЙ КОЛПАК VW T4 (закрывает ступицу + 5 гаек 5x112, фото 04!)
    # Объёмный чёрный матовый куполообразный колпак Ø174 мм (r = 0.087) + 5 декоративных ниш + логотип VW!
    cap_prof = [
        (0.088, x_hub - s * 0.001),
        (0.086, x_hub + s * 0.011),
        (0.072, x_hub + s * 0.022),
        (0.044, x_hub + s * 0.025),
        (0.003, x_hub + s * 0.026),
    ]
    g_cap = [[Vector((px, pr * math.cos(2.0 * math.pi * k / 36), pr * math.sin(2.0 * math.pi * k / 36)))
              for (pr, px) in cap_prof] for k in range(36)]
    objs.append(create_mesh_object(f"{prefix}_BlackVWCenterCap", build_grid_bmesh(g_cap, closed_u=True),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))
    # 5 углублённых головок болтов 5x112 (R = 0.056) по окружности колпака
    for ib in range(5):
        ba = 2.0 * math.pi * ib / 5.0
        by, bz = 0.056 * math.cos(ba), 0.056 * math.sin(ba)
        objs.append(make_cylinder(f"{prefix}_LugBoss_{ib+1}", radius=0.010, depth=0.012, segments=6,
                                  axis="X", location=(x_hub + s * 0.020, by, bz),
                                  mat_name="chassis_black", col=col, parent=parent))

    # Рельефная эмблема VW по центру чёрного колпака (кольцо + объёмные штрихи VW)
    objs.append(make_hollow_cylinder(f"{prefix}_CapVWRing", r_outer=0.032, r_inner=0.026, depth=0.005,
                                     segments=28, axis="X", location=(x_hub + s * 0.027, 0.0, 0.0),
                                     mat_name="alloy_silver", col=col, parent=parent))
    for (p1, p2) in [
        ((-0.016, 0.020), (-0.006, -0.020)), ((-0.006, -0.020), (0.000, -0.001)),
        ((0.000, -0.001), (0.006, -0.020)),  ((0.006, -0.020), (0.016, 0.020)),
        ((-0.010, 0.022), (0.000, 0.003)),   ((0.000, 0.003), (0.010, 0.022)),
    ]:
        objs.append(make_tube_along_points(f"{prefix}_CapVW",
                                           [Vector((x_hub + s * 0.0285, p1[0], p1[1])),
                                            Vector((x_hub + s * 0.0285, p2[0], p2[1]))],
                                           radius=0.0022, segments=6, samples=3,
                                           mat_name="alloy_silver", col=col, parent=parent))

    # Вентиль подкачки
    objs.append(make_cylinder(f"{prefix}_ValveStem", radius=0.0042, depth=0.026, segments=10,
                              axis="Z", location=(s * (hw - 0.016), 0.0, r_rim - 0.024),
                              mat_name="rubber_black", col=col, parent=parent))
    return objs


def _build_brake_assembly(prefix, side, is_front, col, spin_parent, steer_parent):
    """Тормозная система VW T4 2.5 TDI (ACV, 1996+): 4-колёсные дисковые тормоза Ø280 мм + мощные суппорты."""
    s = side
    r_disc = 0.142 if is_front else 0.136
    x_disc = -s * 0.058

    rot = make_cylinder(f"{prefix}_BrakeRotor", radius=r_disc, depth=0.024 if is_front else 0.014,
                        segments=40, axis="X", location=(x_disc, 0.0, 0.0), bevel=0.0015,
                        mat_name="brake_rotor", col=col, parent=spin_parent)
    assign_planar_uv(rot.data, axis="X")
    make_cylinder(f"{prefix}_RotorHat", radius=0.072, depth=0.044, segments=28,
                  axis="X", location=(x_disc + s * 0.018, 0.0, 0.0), bevel=0.003,
                  mat_name="cast_iron_block", col=col, parent=spin_parent)

    make_cylinder(f"{prefix}_DustShield", radius=r_disc + 0.008, depth=0.003, segments=32,
                  axis="X", location=(x_disc - s * 0.017, 0.0, 0.0),
                  mat_name="chassis_black", col=col, parent=steer_parent)

    y_cal = (r_disc - 0.026) if is_front else -(r_disc - 0.026)
    z_cal = 0.028
    make_box(f"{prefix}_CaliperBody", size=(0.076, 0.072, 0.128 if is_front else 0.106),
             location=(x_disc, y_cal, z_cal), bevel=0.010,
             mat_name="brake_caliper", col=col, parent=steer_parent)
    make_box(f"{prefix}_CaliperBracket", size=(0.056, 0.048, 0.150 if is_front else 0.122),
             location=(x_disc - s * 0.015, y_cal * 0.96, z_cal), bevel=0.006,
             mat_name="cast_iron_block", col=col, parent=steer_parent)
    for px_off, ptag in [(-0.019, "In"), (0.019, "Out")]:
        make_box(f"{prefix}_BrakePad_{ptag}", size=(0.012, 0.042, 0.092 if is_front else 0.074),
                 location=(x_disc + s * px_off, y_cal, z_cal), bevel=0.002,
                 mat_name="friction_pad", col=col, parent=steer_parent)


def build_wheels_and_brakes(root_parent):
    """
    Собирает 4 штампованных 18-дырочных колеса VW T4 15" с тормозами,
    плюс полноразмерную 15" запаску в подвесной стальной корзине строго под задним полом!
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
        _build_t4_18hole_steel_rim(wname, side, col, spin_emp)
        _build_brake_assembly(wname, side, is_front, col, spin_emp, steer_emp)
        pivots[f"{wname}_Steer"] = steer_emp
        pivots[f"{wname}_Spin"] = spin_emp

    # ПОЛНОРАЗМЕРНАЯ ПОДВЕСНАЯ 15" ЗАПАСКА VW T4 ПОД ЗАДНИМ ПОЛОМ В СТАЛЬНОЙ КОРЗИНЕ!
    # Центр (0.0, -1.94, 0.305): шина занимает Z = 0.202..0.408 (клиренс 20 см, плотно прижата к днищу Z = 0.415,
    # Y = -1.615..-2.265 — 0 пересечений с задним бампером -2.35, полуосями и выхлопом!)
    spare_emp = make_empty("Spare_Wheel_Underslung_15", location=(0.0, -1.94, 0.302),
                           rotation=(0.0, math.pi * 0.5, 0.0), col=col, parent=root_parent, size=0.03)
    _build_tire_mesh("Spare_Tire_205_65R15", col, spare_emp)
    _build_t4_18hole_steel_rim("Spare_Steel15", 1, col, spare_emp)

    # Стальная откидная трубчатая корзина-держатель запаски, прикрученная к задним лонжеронам кузова (0 висящих!)
    cradle_pts = [
        (-0.24, -1.58, 0.412), (-0.24, -1.64, 0.196), (-0.20, -2.24, 0.196),
        ( 0.00, -2.29, 0.215), ( 0.20, -2.24, 0.196), ( 0.24, -1.64, 0.196),
        ( 0.24, -1.58, 0.412),
    ]
    make_tube_along_points("SpareWheel_Carrier_Cradle", cradle_pts, radius=0.011, segments=10,
                           samples=28, mat_name="chassis_black", col=col, parent=root_parent)
    for x_b, btag in [(-0.20, "L"), (0.20, "R")]:
        make_cylinder(f"SpareWheel_RearHangerBolt_{btag}", radius=0.008, depth=0.22, segments=10,
                      axis="Z", location=(x_b, -2.24, 0.308), mat_name="forged_steel",
                      col=col, parent=root_parent)

    return pivots
