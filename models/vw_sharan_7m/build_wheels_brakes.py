# -*- coding: utf-8 -*-
"""
Колёса VW Sharan I (7M, 1995–1999) OEM 15" 9-спицевые литые диски (5x112, 6J x 15 ET55,
1-в-1 по фото 09_VW_Sharan_1.9_TDi_Carat_1999.jpg!), шины 195/65 R15 (Ø635 мм) с протектором,
тормозные диски 7M (передние вентилируемые Ø288 мм / задние Ø268 мм),
усиленные суппорты MPV, плюс полноразмерная 15" запаска в подвесной корзине под задним полом!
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
    """Реалистичная шина 195/65 R15 (высокий комфортный профиль MPV!) с 4 кольцевыми канавками."""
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


def _build_sharan_9spoke_15_rim(prefix, side, col, parent):
    """
    Литой 15" 9-спицевый диск VW Sharan I (7M, Carat/GL 1995–1999, разболтовка 5x112 — ФОТО 09!):
    - гладкий литой обод с полированной внешней кромкой;
    - 9 широких прямых слегка скруглённых плоских спиц (1-в-1 как на фото 09!);
    - центральная ступица с 5 болтовыми колодцами 5x112 (R = 56 мм);
    - рельефный колпачок с 3D-эмблемой VW;
    - резиновый вентиль подкачки.
    """
    s = side
    objs = []
    r_rim = S.RIM_RADIUS
    hw = S.TIRE_WIDTH * 0.44

    # 1. Внешняя и внутренняя полка-бочка диска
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

    # 2. ДЕВЯТЬ широких радиальных спиц VW Sharan I (1-в-1 по фото 09!)
    for i_sp in range(9):
        ang = 2.0 * math.pi * i_sp / 9.0
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca
        g_sp = []
        for (r_p, w_p, x_face, thick) in [
            (0.064, 0.0175, s * (hw - 0.014), 0.020),
            (0.105, 0.0185, s * (hw - 0.011), 0.018),
            (0.148, 0.0175, s * (hw - 0.010), 0.016),
            (0.184, 0.0155, s * (hw - 0.012), 0.014),
        ]:
            row = [
                Vector((x_face,             r_p * ca - tx * w_p,         r_p * sa - ty * w_p)),
                Vector((x_face,             r_p * ca + tx * w_p,         r_p * sa + ty * w_p)),
                Vector((x_face - s * thick, r_p * ca + tx * (w_p * 0.8), r_p * sa + ty * (w_p * 0.8))),
                Vector((x_face - s * thick, r_p * ca - tx * (w_p * 0.8), r_p * sa - ty * (w_p * 0.8))),
            ]
            g_sp.append(row)
        objs.append(create_mesh_object(f"{prefix}_Spoke_{i_sp+1}",
                                       build_grid_bmesh(g_sp, closed_v=True),
                                       mat_name="alloy_silver", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

    # 3. Центральная ступица + 5 болтов разболтовки 5x112 (R = 56 мм!) + центральный колпачок VW
    objs.append(make_cylinder(f"{prefix}_HubCenter", radius=0.074, depth=0.036, segments=32,
                              axis="X", location=(s * (hw - 0.028), 0.0, 0.0), bevel=0.004,
                              mat_name="alloy_silver", col=col, parent=parent))
    for ib in range(5):
        ba = 2.0 * math.pi * ib / 5.0
        by, bz = 0.056 * math.cos(ba), 0.056 * math.sin(ba)
        objs.append(make_cylinder(f"{prefix}_LugWell_{ib+1}", radius=0.012, depth=0.016, segments=12,
                                  axis="X", location=(s * (hw - 0.016), by, bz),
                                  mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"{prefix}_LugBolt_{ib+1}", radius=0.0085, depth=0.014, segments=6,
                                  axis="X", location=(s * (hw - 0.012), by, bz),
                                  mat_name="machined_steel", col=col, parent=parent))

    objs.append(make_cylinder(f"{prefix}_CenterCap", radius=0.032, depth=0.010, segments=28,
                              axis="X", location=(s * (hw - 0.009), 0.0, 0.0), bevel=0.002,
                              mat_name="gloss_black", col=col, parent=parent))
    objs.append(make_hollow_cylinder(f"{prefix}_CapRing", r_outer=0.030, r_inner=0.024, depth=0.005,
                                     segments=28, axis="X", location=(s * (hw - 0.004), 0.0, 0.0),
                                     mat_name="chrome", col=col, parent=parent))
    for (p1, p2) in [
        ((-0.015, 0.019), (-0.005, -0.019)), ((-0.005, -0.019), (0.000, -0.001)),
        ((0.000, -0.001), (0.005, -0.019)),  ((0.005, -0.019), (0.015, 0.019)),
        ((-0.010, 0.021), (0.000, 0.003)),   ((0.000, 0.003), (0.010, 0.021)),
    ]:
        objs.append(make_tube_along_points(f"{prefix}_CapVW",
                                           [Vector((s * (hw - 0.002), p1[0], p1[1])),
                                            Vector((s * (hw - 0.002), p2[0], p2[1]))],
                                           radius=0.0020, segments=6, samples=3,
                                           mat_name="chrome", col=col, parent=parent))

    objs.append(make_cylinder(f"{prefix}_ValveStem", radius=0.004, depth=0.024, segments=10,
                              axis="Z", location=(s * (hw - 0.020), 0.0, r_rim - 0.022),
                              mat_name="rubber_black", col=col, parent=parent))
    return objs


def _build_brake_assembly(prefix, side, is_front, col, spin_parent, steer_parent):
    """
    Усиленная тормозная система VW Sharan I (7M, MPV):
    - Передние: вентилируемый диск Ø288 мм (R=0.144) + чугунный суппорт Lucas/ATE 57;
    - Задние: цельный диск Ø268 мм (R=0.134) + суппорт Lucas C38 с механизмом ручника!
    """
    s = side
    r_disc = 0.144 if is_front else 0.134
    x_disc = -s * 0.056

    rot = make_cylinder(f"{prefix}_BrakeRotor", radius=r_disc, depth=0.024 if is_front else 0.012,
                        segments=40, axis="X", location=(x_disc, 0.0, 0.0), bevel=0.0015,
                        mat_name="brake_rotor", col=col, parent=spin_parent)
    assign_planar_uv(rot.data, axis="X")
    make_cylinder(f"{prefix}_RotorHat", radius=0.072, depth=0.044, segments=28,
                  axis="X", location=(x_disc + s * 0.016, 0.0, 0.0), bevel=0.003,
                  mat_name="cast_iron_block", col=col, parent=spin_parent)

    make_cylinder(f"{prefix}_DustShield", radius=r_disc + 0.008, depth=0.003, segments=32,
                  axis="X", location=(x_disc - s * 0.016, 0.0, 0.0),
                  mat_name="chassis_black", col=col, parent=steer_parent)

    y_cal = (r_disc - 0.026) if is_front else -(r_disc - 0.026)
    z_cal = 0.026 if is_front else 0.030
    make_box(f"{prefix}_CaliperBody", size=(0.074, 0.070, 0.126 if is_front else 0.104),
             location=(x_disc, y_cal, z_cal), bevel=0.010,
             mat_name="brake_caliper", col=col, parent=steer_parent)
    make_box(f"{prefix}_CaliperBracket", size=(0.054, 0.048, 0.148 if is_front else 0.120),
             location=(x_disc - s * 0.014, y_cal * 0.96, z_cal), bevel=0.006,
             mat_name="cast_iron_block", col=col, parent=steer_parent)
    for px_off, ptag in [(-0.018, "In"), (0.018, "Out")]:
        make_box(f"{prefix}_BrakePad_{ptag}", size=(0.011, 0.042, 0.090 if is_front else 0.072),
                 location=(x_disc + s * px_off, y_cal, z_cal), bevel=0.002,
                 mat_name="friction_pad", col=col, parent=steer_parent)
    make_tube_along_points(
        f"{prefix}_CaliperSpring",
        [(x_disc + s * 0.037, y_cal, z_cal + 0.046),
         (x_disc + s * 0.043, y_cal, z_cal),
         (x_disc + s * 0.037, y_cal, z_cal - 0.046)],
        radius=0.0028, segments=6, samples=8, mat_name="machined_steel", col=col, parent=steer_parent
    )


def build_wheels_and_brakes(root_parent):
    """
    Собирает все 4 колеса VW Sharan 15" 9-spoke (5x112) + тормоза,
    плюс 5-е полноразмерное запасное колесо 195/65 R15 под задним полом минивэна (подвесное)!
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
        _build_sharan_9spoke_15_rim(wname, side, col, spin_emp)
        _build_brake_assembly(wname, side, is_front, col, spin_emp, steer_emp)
        pivots[f"{wname}_Steer"] = steer_emp
        pivots[f"{wname}_Spin"] = spin_emp

    # ПОЛНОРАЗМЕРНАЯ 15" ЗАПАСКА ПОД ЗАДНИМ ПОЛОМ SHARAN 7M (между 3-м рядом и задним бампером!)
    # Подвешена горизонтально на Z=0.282 (верх шины 0.379 упирается в пол 0.385, клиренс снизу 184 мм!)
    spare_emp = make_empty("Spare_Wheel_Underfloor_15", location=(0.04, -1.835, 0.282),
                           rotation=(0.0, math.pi * 0.5, 0.0), col=col, parent=root_parent, size=0.03)
    _build_tire_mesh("Spare_Tire_195_65R15", col, spare_emp)
    _build_sharan_9spoke_15_rim("Spare_Sharan15", 1, col, spare_emp)
    # Стальная подвесная лебёдка-трос крепления запаски к днищу 7M (жёстко соединяет запаску с кузовом!)
    make_cylinder("Spare_Winch_CenterSpindle", radius=0.026, depth=0.18, segments=16,
                  axis="X", location=(-0.03, 0.0, 0.0), mat_name="chassis_black",
                  col=col, parent=spare_emp)
    make_box("Spare_Winch_RetainerBar", size=(0.022, 0.24, 0.045),
             location=(0.065, 0.0, 0.0), bevel=0.004,
             mat_name="chassis_black", col=col, parent=spare_emp)

    return pivots
