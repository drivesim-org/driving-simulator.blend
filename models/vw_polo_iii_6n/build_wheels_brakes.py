# -*- coding: utf-8 -*-
"""
Колёса VW Polo III (6N, 1998) — культовые 14" 7-оконные диски VW Polo 6N (4x100, 6J x 14 ET43),
шины 185/55 R14 с протектором, тормозные диски A03 (передние вентилируемые Ø239 мм с суппортами VW II,
задние Ø226 мм с суппортами Lucas), плюс полноразмерная 14" запаска в штампованной нише багажника Polo 6N!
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
    """Шина 185/55 R14 с плавным профилем боковины и 3 кольцевыми канавками."""
    r_rim = S.RIM_RADIUS - 0.002
    r_out = S.TIRE_RADIUS
    hw = S.TIRE_WIDTH * 0.5
    n_ang = 52
    prof = [
        (-hw * 0.86, r_rim),
        (-hw * 0.94, r_rim + 0.020),
        (-hw * 1.00, r_rim + 0.048),
        (-hw * 0.96, r_out - 0.018),
        (-hw * 0.84, r_out - 0.004),
        (-hw * 0.58, r_out),
        (-hw * 0.50, r_out - 0.005),
        (-hw * 0.42, r_out),
        (-hw * 0.07, r_out),
        ( 0.00,      r_out - 0.005),
        ( hw * 0.07, r_out),
        ( hw * 0.42, r_out),
        ( hw * 0.50, r_out - 0.005),
        ( hw * 0.58, r_out),
        ( hw * 0.84, r_out - 0.004),
        ( hw * 0.96, r_out - 0.018),
        ( hw * 1.00, r_rim + 0.048),
        ( hw * 0.94, r_rim + 0.020),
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


def _build_polo6n_14_rim(prefix, side, col, parent, is_spare=False):
    """
    Культовый 14" 7-оконный диск VW Polo III (6N, 1998) — 1-в-1 с фото 01/02/15/16 с Википедии!
    - 7 широких скруглённых перемычек (7 вентиляционных окон вокруг центральной ступицы);
    - разболтовка 4x100 (4 стальных болта на Ø100 мм!);
    - серебристый центральный колпачок с рельефной 3D-эмблемой VW.
    """
    s = side
    objs = []
    r_rim = S.RIM_RADIUS
    hw = S.TIRE_WIDTH * 0.43

    # 1. Обод-бочка диска 14"
    n_ang = 48
    barrel_prof = [
        (-s * hw,        r_rim),
        (-s * hw,        r_rim - 0.011),
        (-s * hw * 0.55, r_rim - 0.018),
        ( s * hw * 0.55, r_rim - 0.018),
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

    # Внешняя широкая окантовка обода (как на 7-оконном диске Polo 6N!)
    objs.append(make_hollow_cylinder(f"{prefix}_OuterFaceRing", r_outer=r_rim - 0.006, r_inner=r_rim - 0.032,
                                     depth=0.014, segments=40, axis="X", location=(s * (hw - 0.014), 0.0, 0.0),
                                     mat_name="alloy_silver", col=col, parent=parent))

    # 2. 7 широких скруглённых спиц-перемычек (формируют 7 фирменных овальных окон Polo 6N!)
    for i_sp in range(7):
        ang = 2.0 * math.pi * i_sp / 7.0
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca
        g_sp = []
        for r_p, w_p, x_face, thick in [
            (0.068, 0.019, s * (hw - 0.011), 0.016),
            (0.102, 0.021, s * (hw - 0.010), 0.015),
            (0.136, 0.024, s * (hw - 0.011), 0.014),
            (0.162, 0.028, s * (hw - 0.013), 0.014),
        ]:
            g_sp.append([
                Vector((x_face,             r_p * ca - tx * w_p, r_p * sa - ty * w_p)),
                Vector((x_face,             r_p * ca + tx * w_p, r_p * sa + ty * w_p)),
                Vector((x_face - s * thick, r_p * ca + tx * (w_p * 0.85), r_p * sa + ty * (w_p * 0.85))),
                Vector((x_face - s * thick, r_p * ca - tx * (w_p * 0.85), r_p * sa - ty * (w_p * 0.85))),
            ])
        objs.append(create_mesh_object(f"{prefix}_Spoke6N_{i_sp+1}",
                                       build_grid_bmesh(g_sp, closed_v=True),
                                       mat_name="alloy_silver", col=col, parent=parent,
                                       smooth=True, edge_split_deg=38.0))

    # 3. Центральный диск-ступица с 4 болтами 4x100 (Ø100 мм — аутентично для Polo 6N!) + колпачок VW
    objs.append(make_cylinder(f"{prefix}_CenterHub", radius=0.074, depth=0.032, segments=32,
                              axis="X", location=(s * (hw - 0.022), 0.0, 0.0), bevel=0.005,
                              mat_name="alloy_silver", col=col, parent=parent))
    for kb in range(4):
        ab = 2.0 * math.pi * kb / 4.0 + math.pi * 0.25
        objs.append(make_cylinder(f"{prefix}_LugBolt4x100_{kb+1}", radius=0.0085, depth=0.018, segments=6,
                                  axis="X", location=(s * (hw - 0.012), 0.050 * math.cos(ab), 0.050 * math.sin(ab)),
                                  mat_name="machined_steel", col=col, parent=parent))

    # Центральный колпачок с рельефным логотипом VW
    x_cap = s * (hw - 0.005)
    objs.append(make_cylinder(f"{prefix}_CenterCap_Base", radius=0.030, depth=0.006, segments=26,
                              axis="X", location=(x_cap, 0.0, 0.0), bevel=0.002,
                              mat_name="gloss_black", col=col, parent=parent))
    objs.append(make_hollow_cylinder(f"{prefix}_CenterCap_Ring", r_outer=0.031, r_inner=0.0265, depth=0.007,
                                     segments=26, axis="X", location=(x_cap + s * 0.001, 0.0, 0.0),
                                     mat_name="chrome", col=col, parent=parent))
    x_vw = x_cap + s * 0.0040
    for (p1, p2) in [
        ((-0.015, 0.019), (-0.005, -0.019)), ((-0.005, -0.019), (0.000, -0.001)),
        ((0.000, -0.001), (0.005, -0.019)),  ((0.005, -0.019),  (0.015, 0.019)),
        ((-0.009, 0.020), (0.000,  0.003)),  ((0.000,  0.003),  (0.009, 0.020)),
    ]:
        objs.append(make_tube_along_points(f"{prefix}_CenterCap_VW",
                                           [Vector((x_vw, -s * p1[0], p1[1])), Vector((x_vw, -s * p2[0], p2[1]))],
                                           radius=0.0022, segments=6, samples=3,
                                           mat_name="chrome", col=col, parent=parent))

    if not is_spare:
        objs.append(make_cylinder(f"{prefix}_ValveStem", radius=0.0036, depth=0.020, segments=10,
                                  axis="Z", location=(s * (hw - 0.016), 0.0, r_rim - 0.024),
                                  mat_name="rubber_black", col=col, parent=parent))
    return objs


def _build_brake_assembly(prefix, side, is_front, col, steer_parent, spin_parent):
    """Тормозной узел VW Polo 6N (перед Ø239 мм вентилируемый + суппорт VW II; зад Ø226 мм + суппорт Lucas)."""
    s = side
    r_disc = 0.120 if is_front else 0.108
    thick = 0.020 if is_front else 0.010
    x_disc = -s * 0.020

    # Тормозной диск (вращается вместе с колесом!)
    disc = make_cylinder(f"{prefix}_BrakeRotor", radius=r_disc, depth=thick, segments=36,
                         axis="X", location=(x_disc, 0.0, 0.0), bevel=0.0015,
                         mat_name="brake_rotor", col=col, parent=spin_parent)
    assign_planar_uv(disc.data, axis="X")
    make_cylinder(f"{prefix}_RotorHat", radius=0.062, depth=0.036, segments=26,
                  axis="X", location=(x_disc + s * 0.015, 0.0, 0.0), bevel=0.004,
                  mat_name="cast_iron_block", col=col, parent=spin_parent)

    # Защитный кожух диска и суппорт (не вращаются!)
    make_cylinder(f"{prefix}_DustShield", radius=r_disc + 0.008, depth=0.003, segments=30,
                  axis="X", location=(x_disc - s * 0.017, 0.0, 0.0),
                  mat_name="chassis_black", col=col, parent=steer_parent)

    cal_y = -0.092 if is_front else 0.084
    cal_z = 0.028
    make_box(f"{prefix}_BrakeCaliper_Body", size=(0.056, 0.058, 0.092),
             location=(x_disc + s * 0.004, cal_y, cal_z), bevel=0.009,
             mat_name="caliper_zinc", col=col, parent=steer_parent)
    make_box(f"{prefix}_BrakeCaliper_Bracket", size=(0.034, 0.032, 0.105),
             location=(x_disc - s * 0.016, cal_y * 0.90, cal_z), bevel=0.005,
             mat_name="cast_iron_block", col=col, parent=steer_parent)
    make_box(f"{prefix}_BrakePad_Outer", size=(0.012, 0.044, 0.068),
             location=(x_disc + s * 0.014, cal_y, cal_z), bevel=0.002,
             mat_name="friction_pad", col=col, parent=steer_parent)
    make_box(f"{prefix}_BrakePad_Inner", size=(0.012, 0.044, 0.068),
             location=(x_disc - s * 0.014, cal_y, cal_z), bevel=0.002,
             mat_name="friction_pad", col=col, parent=steer_parent)
    make_tube_along_points(
        f"{prefix}_BrakeFlexHose",
        [(x_disc - s * 0.028, cal_y, cal_z + 0.038),
         (x_disc - s * 0.082, cal_y * 0.72, cal_z + 0.112),
         (x_disc - s * 0.118, cal_y * 0.45, cal_z + 0.165)],
        radius=0.0055, segments=8, samples=10, mat_name="rubber_black", col=col, parent=steer_parent
    )


def build_wheels_and_brakes(root_parent):
    """Собирает 4 рабочих колеса 14" Polo 6N (4x100) с тормозами + 14" запаску в багажнике."""
    col = get_or_create_collection("09_Wheels_Brakes_Polo6N")
    wheel_pivots = {}

    configs = [
        ("FL", -1, True,  (-S.HALF_TRACK_F, S.Y_FRONT_AXLE, S.TIRE_RADIUS)),
        ("FR",  1, True,  ( S.HALF_TRACK_F, S.Y_FRONT_AXLE, S.TIRE_RADIUS)),
        ("RL", -1, False, (-S.HALF_TRACK_R, S.Y_REAR_AXLE,  S.TIRE_RADIUS)),
        ("RR",  1, False, ( S.HALF_TRACK_R, S.Y_REAR_AXLE,  S.TIRE_RADIUS)),
    ]
    for tag, side, is_front, loc in configs:
        steer_emp = make_empty(f"Wheel_{tag}_SteerPivot", location=loc, col=col, parent=root_parent, size=0.03)
        spin_emp = make_empty(f"Wheel_{tag}_SpinPivot", location=(0.0, 0.0, 0.0), col=col, parent=steer_emp, size=0.025)
        wheel_pivots[f"Wheel_{tag}_Steer"] = steer_emp
        wheel_pivots[f"Wheel_{tag}_Spin"] = spin_emp

        _build_tire_mesh(f"Wheel_{tag}_Tire_185_55_R14", col, spin_emp)
        _build_polo6n_14_rim(f"Wheel_{tag}_Polo6N14", side, col, spin_emp, is_spare=False)
        _build_brake_assembly(f"Brake_{tag}", side, is_front, col, steer_emp, spin_emp)

    # Компактная 14" запаска Polo 6N, уложенная горизонтально строго внутри ниши багажника (Y=-1.41, Z=0.255)!
    spare_emp = make_empty("Spare_Wheel_Polo6N14_Pivot", location=(0.0, -1.410, 0.255),
                           rotation=(0.0, math.pi * 0.5, 0.0), col=col, parent=root_parent, size=0.025)
    spare_emp.scale = (0.86, 0.86, 0.86)
    _build_tire_mesh("Spare_Tire_185_55_R14", col, spare_emp)
    _build_polo6n_14_rim("Spare_Rim_Polo6N14", -1, col, spare_emp, is_spare=True)
    make_cylinder("Spare_Wheel_HoldDown_Bolt", radius=0.024, depth=0.145, segments=16,
                  axis="Z", location=(0.0, -1.410, 0.235), mat_name="trim_black_matte",
                  col=col, parent=root_parent)

    return wheel_pivots
