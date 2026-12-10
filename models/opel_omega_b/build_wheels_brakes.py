# -*- coding: utf-8 -*-
"""
Колёса и тормозная система Opel Omega B (1999 Facelift / B2) · 2.5 V6 ECOTEC:
- Классические 16" 5-лучевые литые диски Opel Omega B2 (7J x 16 ET39, 5x110 — строго по фото 04 и 05!):
  5 широких скульптурных клиновидных серебристых спиц, 5 открытых болтов крепления 5x110 вокруг
  центральной ступицы с объёмной 3D-эмблемой Opel Blitz, вентиль подкачки;
- Шины 225/55 R16 (Ø654 мм) с реалистичным профилем боковины и продольными канавками протектора;
- Вентилируемые дисковые тормоза спереди (Ø296x28 мм) и сзади (Ø286x20 мм со встроенным барабаном
  ручника) с внутренними вентиляционными каналами и плавающими суппортами ATE;
- Полноразмерная 16" 5-лучевая запаска строго внутри штампованной ниши пола багажника!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_cylinder, make_hollow_cylinder, make_box, build_grid_bmesh,
    add_subsurf, assign_planar_uv,
)
from build_body import build_opel_blitz_3d


def _build_tire_mesh(name, col, parent):
    """Шина 225/55 R16 (R=0.327 м, W=0.225 м) с продольными канавками и блоками протектора."""
    r_rim = S.RIM_RADIUS - 0.004   # 0.210 м
    r_out = S.TIRE_RADIUS          # 0.327 м
    hw = S.TIRE_WIDTH / 2.0        # 0.1125 м

    prof = [
        (-hw * 0.85, r_rim - 0.004),
        (-hw * 0.96, r_rim + 0.020),
        (-hw * 1.03, r_rim + 0.060),
        (-hw * 0.99, r_out - 0.018),
        (-hw * 0.86, r_out),
        (-hw * 0.56, r_out + 0.002),
        (-hw * 0.48, r_out - 0.0062),
        (-hw * 0.40, r_out + 0.002),
        (-hw * 0.14, r_out + 0.0024),
        (-hw * 0.07, r_out - 0.0062),
        ( 0.00,      r_out + 0.0024),
        ( hw * 0.07, r_out - 0.0062),
        ( hw * 0.14, r_out + 0.0024),
        ( hw * 0.40, r_out + 0.002),
        ( hw * 0.48, r_out - 0.0062),
        ( hw * 0.56, r_out + 0.002),
        ( hw * 0.86, r_out),
        ( hw * 0.99, r_out - 0.018),
        ( hw * 1.03, r_rim + 0.060),
        ( hw * 0.96, r_rim + 0.020),
        ( hw * 0.85, r_rim - 0.004),
    ]
    n_ang = 56
    grid = []
    for k in range(n_ang):
        a = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(a), math.sin(a)
        tread_mod = 0.0018 if (k % 2 == 0) else 0.0
        row = []
        for idx, (px, pr) in enumerate(prof):
            rr = pr + (tread_mod if 4 <= idx <= 16 and idx not in (6, 9, 11, 14) else 0.0)
            row.append(Vector((px, rr * ca, rr * sa)))
        grid.append(row)

    bm = build_grid_bmesh(grid, closed_u=True, closed_v=True)
    return create_mesh_object(name, bm, mat_name="tire_rubber", col=col, parent=parent,
                              smooth=True, edge_split_deg=48.0)


def _build_omega_5spoke_rim(name_prefix, side, col, parent):
    """
    Классический 16" 5-лучевой литой диск Opel Omega B2 (7J x 16 ET39, 5x110 — 1-в-1 с фото 04 и 05!):
    - Гладкая серебристая полка обода;
    - 5 широких скульптурных плоских лучей с мягким расширением к центру и ободу;
    - 5 открытых колодцев болтов (5x110 -> R = 55 мм) между лучами + центральный колпачок с 3D Opel Blitz!
    """
    objs = []
    r_out = S.RIM_RADIUS          # 0.214 м
    r_in = S.RIM_INNER_RADIUS     # 0.194 м
    hw = 0.095                    # полуширина диска 7J
    s = float(side)

    # 1. Обод диска
    rim_prof = [
        (s * hw,             r_out),
        (s * (hw - 0.011),   r_out),
        (s * (hw - 0.022),   r_out - 0.011),
        (s * (hw - 0.034),   r_in + 0.004),
        (s * (hw - 0.052),   r_in),
        (s * (-hw + 0.042),  r_in),
        (s * (-hw + 0.014),  r_out - 0.011),
        (s * (-hw),          r_out),
        (s * (-hw),          r_out - 0.011),
        (s * (-hw + 0.024),  r_in - 0.008),
        (s * (hw - 0.030),   r_in - 0.008),
        (s * (hw - 0.011),   r_out - 0.016),
        (s * hw,             r_out - 0.006),
    ]
    n_ang = 56
    g_rim = [[Vector((px, pr * math.cos(2.0 * math.pi * k / n_ang), pr * math.sin(2.0 * math.pi * k / n_ang)))
              for (px, pr) in rim_prof] for k in range(n_ang)]
    objs.append(create_mesh_object(f"{name_prefix}_Rim_Barrel",
                                   build_grid_bmesh(g_rim, closed_u=True, closed_v=True),
                                   mat_name="alloy_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=36.0))

    # 2. Центральная ступица с утопленной площадкой под 5x110 (R_pcd = 55 мм!)
    hub_prof = [
        (s * (hw - 0.024), 0.028),
        (s * (hw - 0.028), 0.034),
        (s * (hw - 0.032), 0.068),
        (s * (hw - 0.022), 0.082),
        (s * (hw - 0.048), 0.084),
        (s * (hw - 0.060), 0.064),
        (s * (hw - 0.060), 0.026),
    ]
    g_hub = [[Vector((px, pr * math.cos(2.0 * math.pi * k / 40.0), pr * math.sin(2.0 * math.pi * k / 40.0)))
              for (px, pr) in hub_prof] for k in range(40)]
    objs.append(create_mesh_object(f"{name_prefix}_Center_Hub",
                                   build_grid_bmesh(g_hub, closed_u=True, closed_v=True),
                                   mat_name="alloy_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=40.0))

    # 5 колодцев + 5 хромированных болтов M12 (5x110, R = 0.055 м — строго между 5 спицами, фото 04/05!)
    for b in range(5):
        ang = 2.0 * math.pi * (b + 0.5) / 5.0
        by, bz = 0.055 * math.cos(ang), 0.055 * math.sin(ang)
        objs.append(make_hollow_cylinder(f"{name_prefix}_LugWell_{b+1}", r_outer=0.0135, r_inner=0.0085,
                                         depth=0.015, segments=18, axis="X",
                                         location=(s * (hw - 0.030), by, bz),
                                         mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"{name_prefix}_LugBolt_{b+1}", radius=0.0082, depth=0.018,
                                  segments=6, axis="X", location=(s * (hw - 0.028), by, bz),
                                  mat_name="chrome", col=col, parent=parent))

    # Центральный колпачок ступицы с настоящей 3D-эмблемой OPEL BLITZ!
    x_cap = s * (hw - 0.024)
    objs.append(make_cylinder(f"{name_prefix}_CenterCap_Disc", radius=0.033, depth=0.008, segments=28,
                              axis="X", location=(x_cap, 0.0, 0.0), bevel=0.002,
                              mat_name="alloy_silver", col=col, parent=parent))
    _, b_objs = build_opel_blitz_3d(
        f"{name_prefix}_Opel_Cap", radius=0.025, depth=0.007, axis="X", face_sign=side,
        col=col, parent=parent, backing=True, location=(x_cap + s * 0.004, 0.0, 0.0)
    )
    objs.extend(b_objs)

    # 3. ПЯТЬ КЛАССИЧЕСКИХ ШИРОКИХ СКУЛЬПТУРНЫХ ЛУЧЕЙ OPEL OMEGA B2 (1-в-1 с фото 04 и 05!)
    n_spokes = 5
    for sp in range(n_spokes):
        a_base = 2.0 * math.pi * sp / n_spokes
        ca0, sa0 = math.cos(a_base), math.sin(a_base)
        ty0, tz0 = -sa0, ca0
        g_sp = []
        r_steps = [0.062, 0.088, 0.122, 0.158, 0.186, 0.203]
        for ir, r in enumerate(r_steps):
            t = ir / (len(r_steps) - 1)
            # Широкий характерный клиновидно-скруглённый луч Opel Omega B2 (чуть шире у ступицы и плавно сходит к ободу!)
            hw_s = 0.032 * (1.0 - 0.24 * t) + (0.006 if ir == 5 else 0.0)
            x_front = s * (hw - 0.024 + 0.011 * math.sin(t * math.pi * 0.85) - 0.006 * (t ** 2.6))
            x_back = s * (hw - 0.044 - 0.008 * (t ** 1.6))
            sec = [
                (x_front - s * 0.002,  -hw_s * 0.88),
                (x_front + s * 0.0022, -hw_s * 0.42),
                (x_front + s * 0.0032,  0.0),
                (x_front + s * 0.0022,  hw_s * 0.42),
                (x_front - s * 0.002,   hw_s * 0.88),
                (x_front - s * 0.007,   hw_s),
                (x_back,                hw_s * 0.82),
                (x_back,               -hw_s * 0.82),
                (x_front - s * 0.007,  -hw_s),
            ]
            g_sp.append([Vector((px, r * ca0 + pt * ty0, r * sa0 + pt * tz0)) for (px, pt) in sec])
        sp_o = create_mesh_object(f"{name_prefix}_5Spoke_Arm_{sp+1}",
                                  build_grid_bmesh(g_sp, closed_v=True),
                                  mat_name="alloy_silver", col=col, parent=parent,
                                  smooth=True, edge_split_deg=38.0)
        objs.append(sp_o)

    # Ниппель подкачки
    objs.append(make_cylinder(f"{name_prefix}_ValveStem", radius=0.0038, depth=0.022, segments=10,
                              axis="Z", location=(s * (hw - 0.026), 0.0, -(r_in - 0.010)),
                              mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_cylinder(f"{name_prefix}_ValveCap", radius=0.0046, depth=0.008, segments=10,
                              axis="Z", location=(s * (hw - 0.026), 0.0, -(r_in - 0.022)),
                              mat_name="chrome", col=col, parent=parent))
    return objs


def _build_brake_assembly(tag, side, is_front, col_brakes, steer_parent, wheel_spin_parent):
    """
    Вентилируемые дисковые тормоза Opel Omega B 2.5 V6 спереди (Ø296x28 мм) и сзади (Ø286x20 мм):
    - Вентилируемые 2-щёчные тормозные диски с внутренними вентиляционными каналами на ВСЕХ 4 колёсах!
    - Задняя шляпка увеличена под встроенный барабан стояночного тормоза;
    - Тормозные суппорты ATE со скобой, поршнем, колодками и защитным пыльником!
    """
    s = float(side)
    r_disc = 0.148 if is_front else 0.143    # Ø296 мм спереди, Ø286 мм сзади!
    th_disc = 0.028 if is_front else 0.020   # Вентилируемые спереди и сзади!
    x_disc_off = -s * 0.032

    # 1. Вентилируемые тормозные диски (две щёки + 26/22 радиальных канала охлаждения!)
    half_gap = 0.009 if is_front else 0.006
    cheek_th = 0.008 if is_front else 0.006
    for d_off, d_lbl in [(-half_gap, "In"), (half_gap, "Out")]:
        d_obj = make_hollow_cylinder(f"Brake_Rotor_{tag}_{d_lbl}", r_outer=r_disc, r_inner=0.074,
                                     depth=cheek_th, segments=42, axis="X",
                                     location=(x_disc_off + d_off, 0.0, 0.0),
                                     mat_name="brake_rotor", col=col_brakes, parent=wheel_spin_parent)
        assign_planar_uv(d_obj.data, axis="X")

    bm_v = bmesh.new()
    n_vanes = 26 if is_front else 22
    for k in range(n_vanes):
        a = 2.0 * math.pi * k / n_vanes
        ca, sa = math.cos(a), math.sin(a)
        ty, tz = -sa * 0.003, ca * 0.003
        r0, r1 = 0.080, r_disc - 0.004
        x0, x1 = x_disc_off - half_gap + 0.002, x_disc_off + half_gap - 0.002
        vs = [
            bm_v.verts.new((x0, r0 * ca - ty, r0 * sa - tz)),
            bm_v.verts.new((x0, r0 * ca + ty, r0 * sa + tz)),
            bm_v.verts.new((x0, r1 * ca + ty, r1 * sa + tz)),
            bm_v.verts.new((x0, r1 * ca - ty, r1 * sa - tz)),
            bm_v.verts.new((x1, r0 * ca - ty, r0 * sa - tz)),
            bm_v.verts.new((x1, r0 * ca + ty, r0 * sa + tz)),
            bm_v.verts.new((x1, r1 * ca + ty, r1 * sa + tz)),
            bm_v.verts.new((x1, r1 * ca - ty, r1 * sa - tz)),
        ]
        for f in [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]:
            bm_v.faces.new([vs[i] for i in f])
    create_mesh_object(f"Brake_Rotor_Vents_{tag}", bm_v, mat_name="cast_iron_block",
                       col=col_brakes, parent=wheel_spin_parent, smooth=False)

    # Центральная шляпка диска (сзади увеличенная под встроенный барабан стояночного тормоза Omega B!)
    make_cylinder(f"Brake_Rotor_Hat_{tag}", radius=0.076 if is_front else 0.086, depth=0.042,
                  segments=28, axis="X", location=(x_disc_off + s * 0.012, 0.0, 0.0), bevel=0.003,
                  mat_name="forged_steel", col=col_brakes, parent=wheel_spin_parent)

    # 2. Неподвижный защитный пыльник тормозного диска
    make_cylinder(f"Brake_DustShield_{tag}", radius=r_disc + 0.012, depth=0.003, segments=36, axis="X",
                  location=(x_disc_off - s * 0.024, 0.0, 0.0),
                  mat_name="chassis_black", col=col_brakes, parent=steer_parent)

    # 3. Тормозной суппорт ATE (передний увеличенный 57 мм, задний 40 мм) + скоба + колодки!
    y_cal = (0.112 if is_front else -0.106)
    z_cal = 0.020 if is_front else 0.026
    sgn_y = 1.0 if is_front else -1.0
    cal_h = 0.132 if is_front else 0.102

    for dz_arm in [-cal_h * 0.30, cal_h * 0.30]:
        arm_o = make_box(f"Brake_Caliper_Bridge_{tag}_{int(dz_arm*1000)}",
                         size=(0.068 if is_front else 0.060, 0.064, 0.028 if is_front else 0.024),
                         location=(x_disc_off + s * 0.002, y_cal + sgn_y * 0.010, z_cal + dz_arm),
                         bevel=0.008, bevel_segs=3, mat_name="brake_caliper", col=col_brakes, parent=steer_parent)
        add_subsurf(arm_o, 1, 1)
    make_box(f"Brake_Caliper_OuterFace_{tag}", size=(0.020, 0.058, cal_h),
             location=(x_disc_off + s * (th_disc * 0.5 + 0.020), y_cal - sgn_y * 0.004, z_cal),
             bevel=0.008, bevel_segs=3, mat_name="brake_caliper", col=col_brakes, parent=steer_parent)
    make_cylinder(f"Brake_Caliper_PistonHousing_{tag}", radius=0.028 if is_front else 0.023,
                  depth=0.052, segments=22, axis="X",
                  location=(x_disc_off - s * 0.036, y_cal, z_cal), bevel=0.005,
                  mat_name="brake_caliper", col=col_brakes, parent=steer_parent)
    make_cylinder(f"Brake_Bleeder_Nipple_{tag}", radius=0.0042, depth=0.016, segments=10,
                  axis="Z", location=(x_disc_off - s * 0.036, y_cal, z_cal + (0.042 if is_front else 0.034)),
                  mat_name="rubber_black", col=col_brakes, parent=steer_parent)

    for p_side, p_tag in [(-1, "In"), (1, "Out")]:
        make_box(f"Brake_Pad_{tag}_{p_tag}", size=(0.012, 0.058, 0.088 if is_front else 0.072),
                 location=(x_disc_off + p_side * (th_disc * 0.5 + 0.007), y_cal - sgn_y * 0.004, z_cal),
                 bevel=0.002, mat_name="friction_pad", col=col_brakes, parent=steer_parent)


def build_wheels_and_brakes(root_parent):
    """4 колеса Opel Omega B2 5-лучевые 16" (225/55 R16), вентилируемые тормоза спереди и сзади + запаска."""
    col_wheels = get_or_create_collection("05_Wheels_Tires")
    col_brakes = get_or_create_collection("04_Suspension_Steering_Brakes")

    wheel_pivots = {}
    configs = [
        ("FL", -1, True,  (-S.X_WHEEL_F, S.Y_FRONT_AXLE, S.TIRE_RADIUS)),
        ("FR",  1, True,  ( S.X_WHEEL_F, S.Y_FRONT_AXLE, S.TIRE_RADIUS)),
        ("RL", -1, False, (-S.X_WHEEL_R, S.Y_REAR_AXLE,  S.TIRE_RADIUS)),
        ("RR",  1, False, ( S.X_WHEEL_R, S.Y_REAR_AXLE,  S.TIRE_RADIUS)),
    ]

    for tag, side, is_front, pos in configs:
        steer_emp = make_empty(f"Wheel_SteerPivot_{tag}", location=pos, col=col_wheels,
                               parent=root_parent, size=0.14)
        spin_emp = make_empty(f"Wheel_SpinPivot_{tag}", location=(0, 0, 0), col=col_wheels,
                              parent=steer_emp, size=0.12)
        _build_tire_mesh(f"Tire_{tag}", col_wheels, spin_emp)
        _build_omega_5spoke_rim(f"Wheel_{tag}", side, col_wheels, spin_emp)
        _build_brake_assembly(tag, side, is_front, col_brakes, steer_emp, spin_emp)
        wheel_pivots[tag] = (steer_emp, spin_emp)

    # Полноразмерная 16" запаска строго внутри штампованной ниши багажника (Y = -1.98, Z = 0.372)!
    spare_emp = make_empty("Spare_Wheel_Trunk", location=(0.0, -1.98, 0.372),
                           rotation=(0.0, -math.pi / 2.0, 0.0), col=col_wheels,
                           parent=root_parent, size=0.10)
    _build_tire_mesh("Spare_Tire", col_wheels, spare_emp)
    _build_omega_5spoke_rim("Spare_Wheel", 1, col_wheels, spare_emp)

    return wheel_pivots
