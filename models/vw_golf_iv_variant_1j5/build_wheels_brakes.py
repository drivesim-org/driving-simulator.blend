# -*- coding: utf-8 -*-
"""
Колёса VW OEM Montreal 16" (BBS 5x100, 6.5J x 16 ET42), шины 205/55 R16 с протектором,
тормозные диски PQ34 (передние вентилируемые Ø280 мм / задние Ø232 мм),
суппорты FS-III (передние) и Lucas C38 (задние), плюс полноразмерная 16" запаска Montreal
в штампованной нише багажника универсала Golf IV Variant (1J5)!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, add_subsurf, assign_planar_uv, set_smooth,
)


def _build_tire_mesh(name, col, parent):
    """Реалистичная шина 205/55 R16 с плавным профилем боковины и 4 кольцевыми водоотводными канавками."""
    r_rim = S.RIM_RADIUS - 0.002
    r_out = S.TIRE_RADIUS
    hw = S.TIRE_WIDTH * 0.5
    n_ang = 56
    # Профиль сечения шины в плоскости (X, R): от внутреннего борта к наружному
    prof = [
        (-hw * 0.86, r_rim),
        (-hw * 0.94, r_rim + 0.024),
        (-hw * 1.00, r_rim + 0.056),
        (-hw * 0.96, r_out - 0.022),
        (-hw * 0.84, r_out - 0.004),
        (-hw * 0.62, r_out),
        (-hw * 0.54, r_out - 0.005),  # канавка 1
        (-hw * 0.48, r_out),
        (-hw * 0.20, r_out),
        (-hw * 0.14, r_out - 0.0055), # канавка 2
        (-hw * 0.08, r_out),
        ( hw * 0.08, r_out),
        ( hw * 0.14, r_out - 0.0055), # канавка 3
        ( hw * 0.20, r_out),
        ( hw * 0.48, r_out),
        ( hw * 0.54, r_out - 0.005),  # канавка 4
        ( hw * 0.62, r_out),
        ( hw * 0.84, r_out - 0.004),
        ( hw * 0.96, r_out - 0.022),
        ( hw * 1.00, r_rim + 0.056),
        ( hw * 0.94, r_rim + 0.024),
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


def _build_montreal_16_rim(prefix, side, col, parent, is_spare=False):
    """
    Литой 16" диск VW OEM Montreal (BBS, Golf IV 1999 Highline/GTI, разболтовка 5x100):
    - гладкий литой обод с полированной внешней полкой;
    - 5 пар V-образных плоских литых спиц (10 спиц с лёгким расширением к ободу — узнаваемый рисунок Montreal!);
    - центральная ступица с 5 глубокими колодцами под болты 5x100 (Ø100 мм);
    - рельефный колпачок с 3D-эмблемой VW;
    - резиновый вентиль с колпачком.
    """
    s = side  # +1: лицевая сторона смотрит в +X; -1: лицевая сторона смотрит в -X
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

    # 2. 5 пар V-образных спиц VW Montreal (10 объёмных спиц, сужающихся в V-пару к ступице!)
    for i_pair in range(5):
        base_ang = 2.0 * math.pi * i_pair / 5.0
        for sgn_v, vtag in [(-1, "A"), (1, "B")]:
            a_hub = base_ang + sgn_v * 0.165
            a_rim = base_ang + sgn_v * 0.255
            g_sp = []
            for ir, (r_p, w_p, x_face, thick) in enumerate([
                (0.056, 0.0125, s * (hw - 0.020), 0.018),
                (0.100, 0.0135, s * (hw - 0.014), 0.017),
                (0.148, 0.0145, s * (hw - 0.010), 0.015),
                (0.194, 0.0165, s * (hw - 0.012), 0.014),
            ]):
                t_r = ir / 3.0
                ang = a_hub * (1.0 - t_r) + a_rim * t_r
                ca, sa = math.cos(ang), math.sin(ang)
                tx, ty = -sa, ca
                row = [
                    Vector((x_face,                 r_p * ca - tx * w_p, r_p * sa - ty * w_p)),
                    Vector((x_face,                 r_p * ca + tx * w_p, r_p * sa + ty * w_p)),
                    Vector((x_face - s * thick,     r_p * ca + tx * (w_p * 0.8), r_p * sa + ty * (w_p * 0.8))),
                    Vector((x_face - s * thick,     r_p * ca - tx * (w_p * 0.8), r_p * sa - ty * (w_p * 0.8))),
                ]
                g_sp.append(row)
            objs.append(create_mesh_object(f"{prefix}_Spoke_{i_pair+1}_{vtag}",
                                           build_grid_bmesh(g_sp, closed_v=True),
                                           mat_name="alloy_silver", col=col, parent=parent,
                                           smooth=True, edge_split_deg=42.0))

    # 3. Центральная ступица + 5 колёсных болтов 5x100 (R = 50 мм!) + центральный колпачок VW
    objs.append(make_cylinder(f"{prefix}_HubCenter", radius=0.068, depth=0.036, segments=30,
                              axis="X", location=(s * (hw - 0.030), 0.0, 0.0), bevel=0.004,
                              mat_name="alloy_silver", col=col, parent=parent))
    for ib in range(5):
        ba = 2.0 * math.pi * ib / 5.0
        by, bz = 0.050 * math.cos(ba), 0.050 * math.sin(ba)
        objs.append(make_cylinder(f"{prefix}_LugWell_{ib+1}", radius=0.012, depth=0.016, segments=12,
                                  axis="X", location=(s * (hw - 0.018), by, bz),
                                  mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"{prefix}_LugBolt_{ib+1}", radius=0.0085, depth=0.014, segments=6,
                                  axis="X", location=(s * (hw - 0.014), by, bz),
                                  mat_name="machined_steel", col=col, parent=parent))

    # Центральный колпачок VW с хромированным кольцом и объёмными штрихами
    objs.append(make_cylinder(f"{prefix}_CenterCap", radius=0.030, depth=0.010, segments=28,
                              axis="X", location=(s * (hw - 0.010), 0.0, 0.0), bevel=0.002,
                              mat_name="gloss_black", col=col, parent=parent))
    objs.append(make_hollow_cylinder(f"{prefix}_CapRing", r_outer=0.028, r_inner=0.023, depth=0.005,
                                     segments=28, axis="X", location=(s * (hw - 0.005), 0.0, 0.0),
                                     mat_name="chrome", col=col, parent=parent))
    for (p1, p2) in [
        ((-0.014, 0.018), (-0.005, -0.018)), ((-0.005, -0.018), (0.000, -0.001)),
        ((0.000, -0.001), (0.005, -0.018)),  ((0.005, -0.018), (0.014, 0.018)),
        ((-0.009, 0.020), (0.000, 0.003)),   ((0.000, 0.003), (0.009, 0.020)),
    ]:
        objs.append(make_tube_along_points(f"{prefix}_CapVW",
                                           [Vector((s * (hw - 0.003), p1[0], p1[1])),
                                            Vector((s * (hw - 0.003), p2[0], p2[1]))],
                                           radius=0.0020, segments=6, samples=3,
                                           mat_name="chrome", col=col, parent=parent))

    # Вентиль подкачки шины
    objs.append(make_cylinder(f"{prefix}_ValveStem", radius=0.004, depth=0.024, segments=10,
                              axis="Z", location=(s * (hw - 0.020), 0.0, r_rim - 0.024),
                              mat_name="rubber_black", col=col, parent=parent))
    return objs


def _build_brake_assembly(prefix, side, is_front, col, spin_parent, steer_parent):
    """
    Тормозная система VW Golf IV 1.9 TDI (PQ34):
    - Передние: вентилируемый диск Ø280 мм (R=0.140) + однопоршневой чугунный суппорт FS-III;
    - Задние: цельный диск Ø232 мм (R=0.116) + суппорт Lucas C38 с механизмом ручника!
    """
    s = side
    r_disc = 0.140 if is_front else 0.116
    x_disc = -s * 0.056

    # Вращающийся тормозной диск (привязан к spin_parent!)
    rot = make_cylinder(f"{prefix}_BrakeRotor", radius=r_disc, depth=0.022 if is_front else 0.010,
                        segments=40, axis="X", location=(x_disc, 0.0, 0.0), bevel=0.0015,
                        mat_name="brake_rotor", col=col, parent=spin_parent)
    assign_planar_uv(rot.data, axis="X")
    # Центральная «шляпа» диска
    make_cylinder(f"{prefix}_RotorHat", radius=0.068, depth=0.042, segments=28,
                  axis="X", location=(x_disc + s * 0.016, 0.0, 0.0), bevel=0.003,
                  mat_name="cast_iron_block", col=col, parent=spin_parent)

    # Неподвижный защитный пыльник диска + суппорт (привязан к steer_parent!)
    make_cylinder(f"{prefix}_DustShield", radius=r_disc + 0.008, depth=0.003, segments=32,
                  axis="X", location=(x_disc - s * 0.016, 0.0, 0.0),
                  mat_name="chassis_black", col=col, parent=steer_parent)

    # Расположение суппорта: на Golf IV передний — впереди оси (+Y), задний — сзади (-Y)
    y_cal = (r_disc - 0.026) if is_front else -(r_disc - 0.024)
    z_cal = 0.026 if is_front else 0.030
    make_box(f"{prefix}_CaliperBody", size=(0.072, 0.068, 0.122 if is_front else 0.098),
             location=(x_disc, y_cal, z_cal), bevel=0.010,
             mat_name="brake_caliper", col=col, parent=steer_parent)
    make_box(f"{prefix}_CaliperBracket", size=(0.054, 0.046, 0.145 if is_front else 0.115),
             location=(x_disc - s * 0.014, y_cal * 0.96, z_cal), bevel=0.006,
             mat_name="cast_iron_block", col=col, parent=steer_parent)
    # Тормозные колодки (внутренняя и внешняя)
    for px_off, ptag in [(-0.018, "In"), (0.018, "Out")]:
        make_box(f"{prefix}_BrakePad_{ptag}", size=(0.011, 0.040, 0.088 if is_front else 0.068),
                 location=(x_disc + s * px_off, y_cal, z_cal), bevel=0.002,
                 mat_name="friction_pad", col=col, parent=steer_parent)
    # Прижимная пружина суппорта
    make_tube_along_points(
        f"{prefix}_CaliperSpring",
        [(x_disc + s * 0.036, y_cal, z_cal + 0.045),
         (x_disc + s * 0.042, y_cal, z_cal),
         (x_disc + s * 0.036, y_cal, z_cal - 0.045)],
        radius=0.0028, segments=6, samples=8, mat_name="machined_steel", col=col, parent=steer_parent
    )


def build_wheels_and_brakes(root_parent):
    """
    Собирает все 4 колеса VW Montreal 16" (с пивотами поворота и вращения) + тормоза,
    плюс 5-е полноразмерное запасное колесо Montreal 16" в нише багажника универсала!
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
        _build_montreal_16_rim(wname, side, col, spin_emp)
        _build_brake_assembly(wname, side, is_front, col, spin_emp, steer_emp)
        pivots[f"{wname}_Steer"] = steer_emp
        pivots[f"{wname}_Spin"] = spin_emp

    # Полноразмерная 16" запаска VW Montreal в нише багажника универсала (лежит лицевой стороной ВВЕРХ!)
    spare_emp = make_empty("Spare_Wheel_Montreal16", location=(0.0, -1.66, 0.270),
                           rotation=(0.0, -math.pi * 0.5, 0.0), col=col, parent=root_parent, size=0.03)
    _build_tire_mesh("Spare_Tire_205_55R16", col, spare_emp)
    _build_montreal_16_rim("Spare_Montreal16", 1, col, spare_emp, is_spare=True)
    # Центральный пластиковый прижимной винт запаски к днищу ниши
    make_cylinder("Spare_Wheel_TieDownBolt", radius=0.028, depth=0.14, segments=16,
                  axis="X", location=(-0.03, 0.0, 0.0), mat_name="trim_black_matte",
                  col=col, parent=spare_emp)

    return pivots
