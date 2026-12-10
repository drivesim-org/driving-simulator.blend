# -*- coding: utf-8 -*-
"""
Классические 15" 5-лучевые («лепестковые») литые диски Opel Vectra B (5x110 — 1-в-1 с фото 05 и 06!),
шины 195/65 R15 с протектором, дисковые тормоза спереди (вентилируемые Ø288 мм) и сзади (Ø286 мм),
суппорты ATE + полноразмерная 15" запаска Opel Vectra B в штампованной нише пола багажника Caravan!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from build_body import build_opel_blitz_3d
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, assign_planar_uv,
)


def _build_tire_mesh(name, col, parent):
    """Шина 195/65 R15 (R=0.317, W=0.195) с реалистичной пухлой боковиной и 4 канавками протектора."""
    r_rim = S.RIM_RADIUS - 0.002
    r_out = S.TIRE_RADIUS
    hw = S.TIRE_WIDTH * 0.5
    n_ang = 56
    prof = [
        (-hw * 0.85, r_rim),
        (-hw * 0.94, r_rim + 0.028),
        (-hw * 1.00, r_rim + 0.064),
        (-hw * 0.96, r_out - 0.024),
        (-hw * 0.84, r_out - 0.004),
        (-hw * 0.62, r_out),
        (-hw * 0.54, r_out - 0.0055),
        (-hw * 0.48, r_out),
        (-hw * 0.20, r_out),
        (-hw * 0.14, r_out - 0.0060),
        (-hw * 0.08, r_out),
        ( hw * 0.08, r_out),
        ( hw * 0.14, r_out - 0.0060),
        ( hw * 0.20, r_out),
        ( hw * 0.48, r_out),
        ( hw * 0.54, r_out - 0.0055),
        ( hw * 0.62, r_out),
        ( hw * 0.84, r_out - 0.004),
        ( hw * 0.96, r_out - 0.024),
        ( hw * 1.00, r_rim + 0.064),
        ( hw * 0.94, r_rim + 0.028),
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


def _build_vectra_b_5petal_15_rim(prefix, side, col, parent):
    """
    Классический 15" 5-лучевой («лепестковый») литой диск Opel Vectra B (5x110 — 1-в-1 с фото 05 и 06!):
    - 5 широких мягко-выпуклых скруглённых «лепестков»-спиц с округлыми арочными прорезями между ними;
    - ступица с 5 колёсными болтами 5x110 (R = 55 мм) и фирменная круглая центральная крышка
      с рельефной 3D-эмблемой Opel Blitz;
    - резиновый вентиль подкачки шины!
    """
    s = side
    objs = []
    r_rim = S.RIM_RADIUS
    hw = S.TIRE_WIDTH * 0.44

    # 1. Бочка и толстая скруглённая лицевая закраина 15" обода
    n_ang = 48
    barrel_prof = [
        (-s * hw,        r_rim),
        (-s * hw,        r_rim - 0.012),
        (-s * hw * 0.55, r_rim - 0.019),
        ( s * hw * 0.55, r_rim - 0.019),
        ( s * hw * 0.88, r_rim - 0.012),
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

    # 2. Пять широких округлых «лепестков» Opel Vectra B (как на фото 05 и 06!)
    # Спицы мягко выпуклые, расширяются у обода со скруглённым «лепестковым» переходом!
    for i_sp in range(5):
        ang = 2.0 * math.pi * i_sp / 5.0
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca
        g_sp = []
        # Профиль лепестка от ступицы до обода (плавное расширение + выпуклый мягкий гребень!)
        for r_p, w_p, x_face, crown, thick in [
            (0.058, 0.025, s * (hw - 0.016), 0.005, 0.018),
            (0.088, 0.028, s * (hw - 0.010), 0.006, 0.017),
            (0.122, 0.030, s * (hw - 0.007), 0.006, 0.016),
            (0.154, 0.034, s * (hw - 0.008), 0.005, 0.015),
            (0.184, 0.044, s * (hw - 0.011), 0.003, 0.015),
        ]:
            row = [
                Vector((x_face - s * 0.004,     r_p * ca - tx * w_p,            r_p * sa - ty * w_p)),
                Vector((x_face + s * crown * 0.7, r_p * ca - tx * (w_p * 0.55), r_p * sa - ty * (w_p * 0.55))),
                Vector((x_face + s * crown,     r_p * ca,                       r_p * sa)),
                Vector((x_face + s * crown * 0.7, r_p * ca + tx * (w_p * 0.55), r_p * sa + ty * (w_p * 0.55))),
                Vector((x_face - s * 0.004,     r_p * ca + tx * w_p,            r_p * sa + ty * w_p)),
                Vector((x_face - s * thick,     r_p * ca + tx * (w_p * 0.82),   r_p * sa + ty * (w_p * 0.82))),
                Vector((x_face - s * thick,     r_p * ca - tx * (w_p * 0.82),   r_p * sa - ty * (w_p * 0.82))),
            ]
            g_sp.append(row)
        objs.append(create_mesh_object(f"{prefix}_PetalSpoke_{i_sp+1}",
                                       build_grid_bmesh(g_sp, closed_v=True),
                                       mat_name="alloy_silver", col=col, parent=parent,
                                       smooth=True, edge_split_deg=48.0))

    # 3. Выразительная ступица с 5 болтами 5x110 (R = 55 мм) + центральный колпачок с 3D Opel Blitz!
    objs.append(make_cylinder(f"{prefix}_HubCenter", radius=0.074, depth=0.038, segments=32,
                              axis="X", location=(s * (hw - 0.028), 0.0, 0.0), bevel=0.005,
                              mat_name="alloy_silver", col=col, parent=parent))
    for ib in range(5):
        ba = 2.0 * math.pi * (ib + 0.5) / 5.0
        by, bz = 0.055 * math.cos(ba), 0.055 * math.sin(ba)
        objs.append(make_cylinder(f"{prefix}_LugWell_{ib+1}", radius=0.0115, depth=0.016, segments=12,
                                  axis="X", location=(s * (hw - 0.016), by, bz),
                                  mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"{prefix}_LugBolt_{ib+1}", radius=0.0085, depth=0.014, segments=6,
                                  axis="X", location=(s * (hw - 0.012), by, bz),
                                  mat_name="machined_steel", col=col, parent=parent))

    # Фирменный центральный колпачок Vectra B с контрастной 3D-эмблемой Opel Blitz (фото 05!)
    objs.append(make_cylinder(f"{prefix}_CenterCap", radius=0.032, depth=0.011, segments=28,
                              axis="X", location=(s * (hw - 0.009), 0.0, 0.0), bevel=0.003,
                              mat_name="alloy_silver", col=col, parent=parent))
    objs.extend(build_opel_blitz_3d(f"{prefix}_CapOpelBlitz", radius=0.023, depth=0.0050,
                                    axis="X", face_sign=s, col=col, parent=parent,
                                    backing=True, loc=(s * (hw - 0.0030), 0.0, 0.0)))

    # Вентиль шины
    objs.append(make_cylinder(f"{prefix}_ValveStem", radius=0.004, depth=0.024, segments=10,
                              axis="Z", location=(s * (hw - 0.020), 0.0, r_rim - 0.022),
                              mat_name="rubber_black", col=col, parent=parent))
    return objs


def _build_brake_assembly(prefix, side, is_front, col, spin_parent, steer_parent):
    """
    Дисковые тормоза Opel Vectra B 2.0 DTI 16V (5x110) спереди и сзади:
    - Передние: вентилируемый диск Ø288 мм (R=0.144) + суппорт ATE;
    - Задние: цельный диск Ø286 мм (R=0.138) с барабанной ступицей ручника + суппорт ATE!
    """
    s = side
    r_disc = 0.144 if is_front else 0.136
    x_disc = -s * 0.054

    rot = make_cylinder(f"{prefix}_BrakeRotor", radius=r_disc, depth=0.024 if is_front else 0.011,
                        segments=40, axis="X", location=(x_disc, 0.0, 0.0), bevel=0.0015,
                        mat_name="brake_rotor", col=col, parent=spin_parent)
    assign_planar_uv(rot.data, axis="X")
    # На задней оси у Vectra B — увеличенная ступица-барабан стояночного тормоза внутри диска!
    hat_r = 0.070 if is_front else 0.082
    make_cylinder(f"{prefix}_RotorHat", radius=hat_r, depth=0.042, segments=28,
                  axis="X", location=(x_disc + s * 0.016, 0.0, 0.0), bevel=0.003,
                  mat_name="cast_iron_block", col=col, parent=spin_parent)

    make_cylinder(f"{prefix}_DustShield", radius=r_disc + 0.008, depth=0.003, segments=32,
                  axis="X", location=(x_disc - s * 0.016, 0.0, 0.0),
                  mat_name="chassis_black", col=col, parent=steer_parent)

    y_cal = (r_disc - 0.026) if is_front else -(r_disc - 0.024)
    z_cal = 0.026 if is_front else 0.030
    make_box(f"{prefix}_CaliperBody", size=(0.070, 0.066, 0.120 if is_front else 0.100),
             location=(x_disc, y_cal, z_cal), bevel=0.010,
             mat_name="brake_caliper", col=col, parent=steer_parent)
    make_box(f"{prefix}_CaliperBracket", size=(0.052, 0.044, 0.142 if is_front else 0.118),
             location=(x_disc - s * 0.014, y_cal * 0.96, z_cal), bevel=0.006,
             mat_name="cast_iron_block", col=col, parent=steer_parent)
    for px_off, ptag in [(-0.017, "In"), (0.017, "Out")]:
        make_box(f"{prefix}_BrakePad_{ptag}", size=(0.011, 0.040, 0.088 if is_front else 0.070),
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
    """Собирает 4 колеса Opel Vectra B 15" 5-лучевых (195/65 R15) с тормозами + запаску в нише!"""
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
        _build_vectra_b_5petal_15_rim(wname, side, col, spin_emp)
        _build_brake_assembly(wname, side, is_front, col, spin_emp, steer_emp)
        pivots[f"{wname}_Steer"] = steer_emp
        pivots[f"{wname}_Spin"] = spin_emp

    # Полноразмерная 15" запаска Opel Vectra B в штампованной нише пола багажника Caravan (Y=-1.730!)
    spare_emp = make_empty("Spare_Wheel_Vectra15", location=(0.0, S.Y_SPARE_WELL, 0.268),
                           rotation=(0.0, -math.pi * 0.5, 0.0), col=col, parent=root_parent, size=0.03)
    _build_tire_mesh("Spare_Tire_195_65R15", col, spare_emp)
    _build_vectra_b_5petal_15_rim("Spare_Vectra15", 1, col, spare_emp)
    make_cylinder("Spare_Wheel_TieDownBolt", radius=0.028, depth=0.14, segments=16,
                  axis="X", location=(-0.03, 0.0, 0.0), mat_name="trim_black_matte",
                  col=col, parent=spare_emp)

    return pivots
