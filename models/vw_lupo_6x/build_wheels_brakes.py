# -*- coding: utf-8 -*-
"""
Колёса VW Lupo (6X, 1998) — культовые 14" диски VW Lupo с 8 КРУГЛЫМИ ОТВЕРСТИЯМИ (4x100, 1-в-1 с фото 09!),
шины 185/55 R14 с протектором, тормозные диски A00 (передние вентилируемые Ø256 мм + суппорты FS-III,
задние Ø232 мм + суппорты Lucas), плюс компактная 14" запаска строго внутри ниши багажника (0 выступов!).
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


def _build_lupo_8hole_face_mesh(name, side, col, parent):
    """
    Цельный серебристый диск лицевой части VW Lupo 14" с 8 НАСТОЯЩИМИ КРУГЛЫМИ/ОВАЛЬНЫМИ ВЫРЕЗАМИ (фото 09!):
    8 симметричных 45° секторов сварены без швов, в каждом прорезано чёткое круглое отверстие с фаской!
    """
    s = side
    hw = S.TIRE_WIDTH * 0.43
    r_in = 0.076
    r_out = S.RIM_RADIUS - 0.006  # 0.1718
    r_c = 0.125
    r_hr = 0.0255  # радиальный полуразмер круглого отверстия
    r_ht = 0.0230  # тангенциальный полуразмер круглого отверстия

    def face_x(r):
        u = max(0.0, min(1.0, (r - r_in) / (r_out - r_in)))
        return s * (hw - 0.004 - 0.013 * (u ** 1.35))

    bm = bmesh.new()
    n_sec = 8
    dth = math.pi / n_sec  # 22.5 deg

    for i in range(n_sec):
        ang0 = 2.0 * math.pi * i / n_sec
        ca0, sa0 = math.cos(ang0), math.sin(ang0)
        # Единичные векторы в плоскости колеса (Y, Z): e_r наружу, e_t по касательной
        # 16 точек внешнего контура 45° сектора (против часовой стрелки, начиная с нижне-левого угла)
        outer_2d = []
        # 0..3: нижняя дуга r=r_in от -dth до +dth
        for k in range(4):
            t = k / 4.0
            a = ang0 - dth + 2.0 * dth * t
            outer_2d.append((r_in * math.cos(a), r_in * math.sin(a)))
        # 4..7: правая радиальная кромка +dth от r_in до r_out
        for k in range(4):
            t = k / 4.0
            r = r_in + (r_out - r_in) * t
            a = ang0 + dth
            outer_2d.append((r * math.cos(a), r * math.sin(a)))
        # 8..11: верхняя дуга r=r_out от +dth до -dth
        for k in range(4):
            t = k / 4.0
            a = ang0 + dth - 2.0 * dth * t
            outer_2d.append((r_out * math.cos(a), r_out * math.sin(a)))
        # 12..15: левая радиальная кромка -dth от r_out до r_in
        for k in range(4):
            t = k / 4.0
            r = r_out - (r_out - r_in) * t
            a = ang0 - dth
            outer_2d.append((r * math.cos(a), r * math.sin(a)))

        # 16 точек круглого отверстия в центре сектора (в том же порядке обхода!)
        hole_2d = []
        for k in range(16):
            phi = -0.75 * math.pi + 2.0 * math.pi * k / 16.0
            u_rad = r_hr * math.sin(phi)
            v_tan = r_ht * math.cos(phi)
            py = (r_c + u_rad) * ca0 - v_tan * sa0
            pz = (r_c + u_rad) * sa0 + v_tan * ca0
            hole_2d.append((py, pz))

        vo_f, vo_b = [], []
        vh_f, vh_b = [], []
        for (py, pz) in outer_2d:
            r = math.hypot(py, pz)
            xf = face_x(r)
            vo_f.append(bm.verts.new(Vector((xf, py, pz))))
            vo_b.append(bm.verts.new(Vector((xf - s * 0.015, py, pz))))
        for (py, pz) in hole_2d:
            r = math.hypot(py, pz)
            xf = face_x(r) - s * 0.003
            vh_f.append(bm.verts.new(Vector((xf, py, pz))))
            vh_b.append(bm.verts.new(Vector((xf - s * 0.014, py, pz))))

        for k in range(16):
            k2 = (k + 1) % 16
            # Лицевая и тыльная грани
            bm.faces.new((vo_f[k], vo_f[k2], vh_f[k2], vh_f[k]))
            bm.faces.new((vh_b[k], vh_b[k2], vo_b[k2], vo_b[k]))
            # Стенка круглого отверстия (придаёт реальную глубину 8 отверстиям!)
            bm.faces.new((vh_f[k], vh_f[k2], vh_b[k2], vh_b[k]))

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0006)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_object(name, bm, mat_name="alloy_silver", col=col, parent=parent,
                              smooth=True, edge_split_deg=36.0)


def _build_lupo_14_rim(prefix, side, col, parent, is_spare=False):
    """
    Культовый 14" диск VW Lupo (6X) с 8 круглыми отверстиями и центральной эмблемой VW — 1-в-1 с фото 09!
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

    # 2. Перфорированный серебристый диск с 8 круглыми отверстиями VW Lupo (фото 09!)
    objs.append(_build_lupo_8hole_face_mesh(f"{prefix}_Lupo8HoleFace", side, col, parent))

    # Тонкое наружное кольцо стыка диска с ободом
    objs.append(make_hollow_cylinder(f"{prefix}_OuterLipRing", r_outer=r_rim - 0.002, r_inner=r_rim - 0.014,
                                     depth=0.016, segments=48, axis="X", location=(s * (hw - 0.014), 0.0, 0.0),
                                     mat_name="alloy_silver", col=col, parent=parent))

    # 3. Центральная выпуклая ступичная тарелка + рельефная эмблема VW в центре!
    objs.append(make_cylinder(f"{prefix}_CenterDishLupo", radius=0.082, depth=0.026, segments=36,
                              axis="X", location=(s * (hw - 0.016), 0.0, 0.0), bevel=0.006,
                              mat_name="alloy_silver", col=col, parent=parent))
    objs.append(make_hollow_cylinder(f"{prefix}_CenterGrooveRing", r_outer=0.044, r_inner=0.036, depth=0.005,
                                     segments=32, axis="X", location=(s * (hw - 0.003), 0.0, 0.0),
                                     mat_name="trim_black_matte", col=col, parent=parent))

    x_cap = s * (hw - 0.002)
    objs.append(make_cylinder(f"{prefix}_CenterCap_Base", radius=0.034, depth=0.006, segments=28,
                              axis="X", location=(x_cap, 0.0, 0.0), bevel=0.002,
                              mat_name="gloss_black", col=col, parent=parent))
    objs.append(make_hollow_cylinder(f"{prefix}_CenterCap_Ring", r_outer=0.036, r_inner=0.031, depth=0.008,
                                     segments=28, axis="X", location=(x_cap + s * 0.001, 0.0, 0.0),
                                     mat_name="chrome", col=col, parent=parent))
    x_vw = x_cap + s * 0.0045
    for (p1, p2) in [
        ((-0.017, 0.022), (-0.006, -0.022)), ((-0.006, -0.022), (0.000, -0.001)),
        ((0.000, -0.001), (0.006, -0.022)),  ((0.006, -0.022),  (0.017, 0.022)),
        ((-0.010, 0.023), (0.000,  0.003)),  ((0.000,  0.003),  (0.010, 0.023)),
    ]:
        objs.append(make_tube_along_points(f"{prefix}_CenterCap_VW",
                                           [Vector((x_vw, -s * p1[0], p1[1])), Vector((x_vw, -s * p2[0], p2[1]))],
                                           radius=0.0025, segments=6, samples=3,
                                           mat_name="chrome", col=col, parent=parent))

    if not is_spare:
        objs.append(make_cylinder(f"{prefix}_ValveStem", radius=0.0036, depth=0.020, segments=10,
                                  axis="Z", location=(s * (hw - 0.016), 0.0, r_rim - 0.024),
                                  mat_name="rubber_black", col=col, parent=parent))
    return objs


def _build_brake_assembly(prefix, side, is_front, col, steer_parent, spin_parent):
    """Тормозной узел VW Lupo 1.4 TDI (перед Ø256 мм вентилируемый + суппорт FS-III; зад Ø232 мм Lucas)."""
    s = side
    r_disc = 0.128 if is_front else 0.112
    thick = 0.022 if is_front else 0.010
    x_disc = -s * 0.020

    disc = make_cylinder(f"{prefix}_BrakeRotor", radius=r_disc, depth=thick, segments=36,
                         axis="X", location=(x_disc, 0.0, 0.0), bevel=0.0015,
                         mat_name="brake_rotor", col=col, parent=spin_parent)
    assign_planar_uv(disc.data, axis="X")
    make_cylinder(f"{prefix}_RotorHat", radius=0.062, depth=0.036, segments=26,
                  axis="X", location=(x_disc + s * 0.015, 0.0, 0.0), bevel=0.004,
                  mat_name="cast_iron_block", col=col, parent=spin_parent)

    make_cylinder(f"{prefix}_DustShield", radius=r_disc + 0.008, depth=0.003, segments=30,
                  axis="X", location=(x_disc - s * 0.017, 0.0, 0.0),
                  mat_name="chassis_black", col=col, parent=steer_parent)

    cal_y = -0.096 if is_front else 0.088
    cal_z = 0.028
    make_box(f"{prefix}_BrakeCaliper_Body", size=(0.056, 0.058, 0.094),
             location=(x_disc + s * 0.004, cal_y, cal_z), bevel=0.009,
             mat_name="caliper_zinc", col=col, parent=steer_parent)
    make_box(f"{prefix}_BrakeCaliper_Bracket", size=(0.034, 0.032, 0.108),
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
    """Собирает 4 колеса 14" VW Lupo (8 круглых отверстий, 4x100) с тормозами + компактную запаску в нише."""
    col = get_or_create_collection("09_Wheels_Brakes_Lupo6X")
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
        _build_lupo_14_rim(f"Wheel_{tag}_Lupo14", side, col, spin_emp, is_spare=False)
        _build_brake_assembly(f"Brake_{tag}", side, is_front, col, steer_emp, spin_emp)

    # Компактная 14" докатка-запаска строго внутри ниши багажника Lupo (Y=-1.375, R_eff=0.218 м — 0 выступов!)
    spare_emp = make_empty("Spare_Wheel_Lupo14_Pivot", location=(0.0, -1.375, 0.252),
                           rotation=(0.0, math.pi * 0.5, 0.0), col=col, parent=root_parent, size=0.025)
    spare_emp.scale = (0.78, 0.78, 0.78)
    _build_tire_mesh("Spare_Tire_14_Lupo", col, spare_emp)
    _build_lupo_14_rim("Spare_Rim_Lupo14", -1, col, spare_emp, is_spare=True)
    make_cylinder("Spare_Wheel_HoldDown_Bolt", radius=0.022, depth=0.145, segments=16,
                  axis="Z", location=(0.0, -1.375, 0.235), mat_name="trim_black_matte",
                  col=col, parent=root_parent)

    return wheel_pivots
