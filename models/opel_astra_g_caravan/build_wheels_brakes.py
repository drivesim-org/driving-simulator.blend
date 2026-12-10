# -*- coding: utf-8 -*-
"""
Классические 15" 5-лучевые литые диски Opel (широкие плоские лепестки, разболтовка 5x110 — фото 01!),
шины 195/60 R15 с протектором, дисковые тормоза спереди (вентилируемые Ø280 мм) и сзади (Ø264 мм),
суппорты ATE/Bosch + полноразмерная 15" запаска Opel в штампованной нише пола багажника Caravan!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from build_body import build_opel_blitz_3d
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, assign_planar_uv,
)


def _build_tire_mesh(name, col, parent):
    """Шина 195/60 R15 (R=0.3075, W=0.195) с реалистичной боковиной и 4 кольцевыми канавками протектора."""
    r_rim = S.RIM_RADIUS - 0.002
    r_out = S.TIRE_RADIUS
    hw = S.TIRE_WIDTH * 0.5
    n_ang = 56
    prof = [
        (-hw * 0.86, r_rim),
        (-hw * 0.94, r_rim + 0.025),
        (-hw * 1.00, r_rim + 0.058),
        (-hw * 0.96, r_out - 0.022),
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
        ( hw * 0.96, r_out - 0.022),
        ( hw * 1.00, r_rim + 0.058),
        ( hw * 0.94, r_rim + 0.025),
        ( hw * 0.86, r_rim),
    ]
    grid = []
    for k in range(n_ang):
        a = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(a), math.sin(a)
        grid.append([Vector((px, pr * ca, pr * sa)) for (px, pr) in prof])
    return create_mesh_object(name, build_grid_bmesh(grid, closed_u=True, closed_v=True),
                              mat_name="tire_rubber", col=col, parent=parent,
                              smooth=True, edge_split_deg=45.0)


def _build_opel_5spoke_15_rim(prefix, side, col, parent):
    """
    Классический 15" 5-лучевой литой диск Opel Astra G Elegance/CDX (5x110 — 1-в-1 с фото 01!):
    - 5 широких плоских трапециевидных лучей-лепестков, плавно расширяющихся к ободу;
    - слегка утопленная ступица с 5 колодцами под колёсные болты 5x110 (R = 55 мм);
    - рельефный центральный колпачок с 3D-эмблемой Opel Blitz;
    - резиновый вентиль подкачки шины.
    """
    s = side
    objs = []
    r_rim = S.RIM_RADIUS
    hw = S.TIRE_WIDTH * 0.44

    # 1. Бочка и лицевая закраина 15" обода
    n_ang = 48
    barrel_prof = [
        (-s * hw,        r_rim),
        (-s * hw,        r_rim - 0.012),
        (-s * hw * 0.55, r_rim - 0.019),
        ( s * hw * 0.55, r_rim - 0.019),
        ( s * hw * 0.88, r_rim - 0.010),
        ( s * hw,        r_rim - 0.008),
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

    # 2. 5 ШИРОКИХ ПЛОСКИХ ЛЕПЕСТКОВ-ЛУЧЕЙ OPEL ASTRA G (фото 01!)
    for i_sp in range(5):
        ang = 2.0 * math.pi * i_sp / 5.0
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca
        g_sp = []
        # Широкие выразительные лепестки: от 22 мм полуширины у ступицы до 31 мм у обода!
        for r_p, w_p, x_face, thick in [
            (0.056, 0.022, s * (hw - 0.020), 0.018),
            (0.095, 0.025, s * (hw - 0.012), 0.017),
            (0.142, 0.029, s * (hw - 0.008), 0.016),
            (0.183, 0.032, s * (hw - 0.010), 0.015),
        ]:
            row = [
                Vector((x_face,                 r_p * ca - tx * w_p, r_p * sa - ty * w_p)),
                Vector((x_face + s * 0.002,     r_p * ca,            r_p * sa)),
                Vector((x_face,                 r_p * ca + tx * w_p, r_p * sa + ty * w_p)),
                Vector((x_face - s * thick,     r_p * ca + tx * (w_p * 0.86), r_p * sa + ty * (w_p * 0.86))),
                Vector((x_face - s * thick,     r_p * ca - tx * (w_p * 0.86), r_p * sa - ty * (w_p * 0.86))),
            ]
            g_sp.append(row)
        objs.append(create_mesh_object(f"{prefix}_WideSpoke_{i_sp+1}",
                                       build_grid_bmesh(g_sp, closed_v=True),
                                       mat_name="alloy_silver", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

    # 3. Ступичная часть + 5 болтов Opel 5x110 (R = 55 мм!) между лучами + центральный колпачок Opel Blitz!
    objs.append(make_cylinder(f"{prefix}_HubCenter", radius=0.072, depth=0.036, segments=32,
                              axis="X", location=(s * (hw - 0.030), 0.0, 0.0), bevel=0.004,
                              mat_name="alloy_silver", col=col, parent=parent))
    for ib in range(5):
        ba = 2.0 * math.pi * (ib + 0.5) / 5.0
        by, bz = 0.055 * math.cos(ba), 0.055 * math.sin(ba)
        objs.append(make_cylinder(f"{prefix}_LugWell_{ib+1}", radius=0.0115, depth=0.016, segments=12,
                                  axis="X", location=(s * (hw - 0.018), by, bz),
                                  mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"{prefix}_LugBolt_{ib+1}", radius=0.0085, depth=0.014, segments=6,
                                  axis="X", location=(s * (hw - 0.014), by, bz),
                                  mat_name="machined_steel", col=col, parent=parent))

    # Центральный колпачок с 3D-эмблемой Opel Blitz
    objs.append(make_cylinder(f"{prefix}_CenterCap", radius=0.031, depth=0.010, segments=28,
                              axis="X", location=(s * (hw - 0.011), 0.0, 0.0), bevel=0.002,
                              mat_name="alloy_silver", col=col, parent=parent))
    objs.extend(build_opel_blitz_3d(f"{prefix}_CapOpelBlitz", radius=0.022, depth=0.0045,
                                    axis="X", face_sign=s, col=col, parent=parent,
                                    backing=False, loc=(s * (hw - 0.0055), 0.0, 0.0)))

    # Вентиль шины
    objs.append(make_cylinder(f"{prefix}_ValveStem", radius=0.004, depth=0.024, segments=10,
                              axis="Z", location=(s * (hw - 0.020), 0.0, r_rim - 0.022),
                              mat_name="rubber_black", col=col, parent=parent))
    return objs


def _build_brake_assembly(prefix, side, is_front, col, spin_parent, steer_parent):
    """
    Тормозная система Opel Astra G 2.0 DTI 16V (5x110):
    - Передние: вентилируемый диск Ø280 мм (R=0.140) + суппорт ATE;
    - Задние: цельный диск Ø264 мм (R=0.132) + суппорт Bosch/Lucas!
    """
    s = side
    r_disc = 0.140 if is_front else 0.126
    x_disc = -s * 0.054

    rot = make_cylinder(f"{prefix}_BrakeRotor", radius=r_disc, depth=0.022 if is_front else 0.010,
                        segments=40, axis="X", location=(x_disc, 0.0, 0.0), bevel=0.0015,
                        mat_name="brake_rotor", col=col, parent=spin_parent)
    assign_planar_uv(rot.data, axis="X")
    make_cylinder(f"{prefix}_RotorHat", radius=0.068, depth=0.040, segments=28,
                  axis="X", location=(x_disc + s * 0.016, 0.0, 0.0), bevel=0.003,
                  mat_name="cast_iron_block", col=col, parent=spin_parent)

    make_cylinder(f"{prefix}_DustShield", radius=r_disc + 0.008, depth=0.003, segments=32,
                  axis="X", location=(x_disc - s * 0.016, 0.0, 0.0),
                  mat_name="chassis_black", col=col, parent=steer_parent)

    y_cal = (r_disc - 0.026) if is_front else -(r_disc - 0.024)
    z_cal = 0.026 if is_front else 0.030
    make_box(f"{prefix}_CaliperBody", size=(0.070, 0.066, 0.118 if is_front else 0.098),
             location=(x_disc, y_cal, z_cal), bevel=0.010,
             mat_name="brake_caliper", col=col, parent=steer_parent)
    make_box(f"{prefix}_CaliperBracket", size=(0.052, 0.044, 0.140 if is_front else 0.114),
             location=(x_disc - s * 0.014, y_cal * 0.96, z_cal), bevel=0.006,
             mat_name="cast_iron_block", col=col, parent=steer_parent)
    for px_off, ptag in [(-0.017, "In"), (0.017, "Out")]:
        make_box(f"{prefix}_BrakePad_{ptag}", size=(0.011, 0.040, 0.086 if is_front else 0.068),
                 location=(x_disc + s * px_off, y_cal, z_cal), bevel=0.002,
                 mat_name="friction_pad", col=col, parent=steer_parent)
    make_tube_along_points(
        f"{prefix}_CaliperSpring",
        [(x_disc + s * 0.035, y_cal, z_cal + 0.044),
         (x_disc + s * 0.041, y_cal, z_cal),
         (x_disc + s * 0.035, y_cal, z_cal - 0.044)],
        radius=0.0028, segments=6, samples=8, mat_name="machined_steel", col=col, parent=steer_parent
    )


def build_wheels_and_brakes(root_parent):
    """Собирает 4 колеса Opel 15" 5-лучевых (195/60 R15) с тормозами + полноразмерную 15" запаску в нише!"""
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

    # Полноразмерная 15" запаска Opel в штампованной нише пола багажника Caravan (Y=-1.620, 0 клиппинга!)
    spare_emp = make_empty("Spare_Wheel_Opel15", location=(0.0, S.Y_SPARE_WELL, 0.268),
                           rotation=(0.0, -math.pi * 0.5, 0.0), col=col, parent=root_parent, size=0.03)
    _build_tire_mesh("Spare_Tire_195_60R15", col, spare_emp)
    _build_opel_5spoke_15_rim("Spare_Opel15", 1, col, spare_emp)
    make_cylinder("Spare_Wheel_TieDownBolt", radius=0.028, depth=0.14, segments=16,
                  axis="X", location=(-0.03, 0.0, 0.0), mat_name="trim_black_matte",
                  col=col, parent=spare_emp)

    return pivots
