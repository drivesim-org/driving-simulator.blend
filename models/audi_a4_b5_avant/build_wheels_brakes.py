# -*- coding: utf-8 -*-
"""
Колёса и тормозная система Audi A4 B5 (1999 Facelift) Avant 1.9 TDI:
- Оригинальные 16" спортивные 9-спицевые литые диски Audi A4 B5 (7J x 16 ET45, 5x112):
  9 скульптурных сужающихся спиц, ступичная чаша с 5 колодцами под болты M14,
  центральный колпачок с 3D-эмблемой 4 переплетённых кольца Audi, ниппель подкачки;
- Шины 205/55 R16 с продольными дренажными канавками и блоками протектора;
- Вентилируемые передние тормозные диски 288x25 мм (с 24 внутренними каналами охлаждения) и задние 245x10 мм;
- Тормозные суппорты ATE (спереди с прижимной пружиной) и Lucas (сзади), колодки и пыльники;
- Полноразмерная запаска 16" в штампованной нише пола багажника Avant (Y=-1.735 — 0 клиппинга с бампером!).
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_cylinder, make_hollow_cylinder, make_box, build_grid_bmesh,
    make_tube_along_points, add_subsurf, assign_planar_uv,
)
from build_body import make_audi_rings_mesh


def _build_tire_mesh(name, col, parent):
    """Строит реалистичную шину 205/55 R16 с продольными дренажными канавками и шашками протектора."""
    r_rim = S.RIM_RADIUS - 0.004
    r_out = S.TIRE_RADIUS
    hw = S.TIRE_WIDTH / 2.0

    prof = [
        (-hw * 0.86, r_rim - 0.004),
        (-hw * 0.96, r_rim + 0.018),
        (-hw * 1.03, r_rim + 0.052),
        (-hw * 0.99, r_out - 0.016),
        (-hw * 0.86, r_out),
        (-hw * 0.52, r_out + 0.002),
        (-hw * 0.44, r_out - 0.006),
        (-hw * 0.36, r_out + 0.002),
        (-hw * 0.06, r_out + 0.0025),
        ( 0.00,      r_out - 0.006),
        ( hw * 0.06, r_out + 0.0025),
        ( hw * 0.36, r_out + 0.002),
        ( hw * 0.44, r_out - 0.006),
        ( hw * 0.52, r_out + 0.002),
        ( hw * 0.86, r_out),
        ( hw * 0.99, r_out - 0.016),
        ( hw * 1.03, r_rim + 0.052),
        ( hw * 0.96, r_rim + 0.018),
        ( hw * 0.86, r_rim - 0.004),
    ]
    n_ang = 56
    grid = []
    for k in range(n_ang):
        a = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(a), math.sin(a)
        tread_mod = 0.0018 if (k % 2 == 0) else 0.0
        row = []
        for idx, (px, pr) in enumerate(prof):
            rr = pr + (tread_mod if 4 <= idx <= 14 and idx not in (6, 9, 12) else 0.0)
            row.append(Vector((px, rr * ca, rr * sa)))
        grid.append(row)

    bm = build_grid_bmesh(grid, closed_u=True, closed_v=True)
    return create_mesh_object(name, bm, mat_name="tire_rubber", col=col, parent=parent,
                              smooth=True, edge_split_deg=48.0)


def _build_audi_9spoke_rim(name_prefix, side, col, parent):
    """
    Строит фирменный 16" спортивный 9-спицевый литой диск Audi A4 B5 (7J x 16, 5x112):
    - Внешний и внутренний обод с полированной фаской;
    - Конусная центральная ступица с 5 колодцами и болтами M14 (5x112);
    - Центральный колпачок с рельефными 3D ЧЕТЫРЬМЯ КОЛЬЦАМИ AUDI;
    - 9 широких скульптурных спиц Audi Sport, монолитно вплавляющихся в ступицу и обод;
    - Ниппель с хромовым колпачком.
    """
    objs = []
    r_out = S.RIM_RADIUS
    r_in = S.RIM_INNER_RADIUS
    hw = 0.090
    s = float(side)

    # 1. Профиль обода диска
    rim_prof = [
        (s * hw,             r_out),
        (s * (hw - 0.009),   r_out),
        (s * (hw - 0.015),   r_out - 0.011),
        (s * (hw - 0.024),   r_in + 0.004),
        (s * (hw - 0.048),   r_in),
        (s * (-hw + 0.045),  r_in),
        (s * (-hw + 0.015),  r_out - 0.011),
        (s * (-hw),          r_out),
        (s * (-hw),          r_out - 0.011),
        (s * (-hw + 0.026),  r_in - 0.008),
        (s * (hw - 0.026),   r_in - 0.008),
        (s * (hw - 0.008),   r_out - 0.016),
        (s * hw,             r_out - 0.006),
    ]
    n_ang = 56
    g_rim = []
    for k in range(n_ang):
        a = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(a), math.sin(a)
        g_rim.append([Vector((px, pr * ca, pr * sa)) for (px, pr) in rim_prof])
    objs.append(create_mesh_object(f"{name_prefix}_Rim_Barrel",
                                   build_grid_bmesh(g_rim, closed_u=True, closed_v=True),
                                   mat_name="alloy_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=36.0))

    # 2. Скульптурная конусная ступица 5x112
    hub_prof = [
        (s * (hw - 0.016), 0.030),
        (s * (hw - 0.023), 0.036),
        (s * (hw - 0.027), 0.068),
        (s * (hw - 0.016), 0.082),
        (s * (hw - 0.044), 0.084),
        (s * (hw - 0.056), 0.066),
        (s * (hw - 0.056), 0.028),
    ]
    g_hub = []
    for k in range(40):
        a = 2.0 * math.pi * k / 40.0
        ca, sa = math.cos(a), math.sin(a)
        g_hub.append([Vector((px, pr * ca, pr * sa)) for (px, pr) in hub_prof])
    objs.append(create_mesh_object(f"{name_prefix}_Center_Hub",
                                   build_grid_bmesh(g_hub, closed_u=True, closed_v=True),
                                   mat_name="alloy_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=40.0))

    # 5 колодцев + 5 хромированных болтов M14 (5x112)
    for b in range(5):
        ang = 2.0 * math.pi * b / 5.0
        by, bz = 0.054 * math.cos(ang), 0.054 * math.sin(ang)
        objs.append(make_hollow_cylinder(f"{name_prefix}_LugWell_{b+1}", r_outer=0.014, r_inner=0.0095,
                                         depth=0.014, segments=18, axis="X",
                                         location=(s * (hw - 0.023), by, bz),
                                         mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"{name_prefix}_LugBolt_{b+1}", radius=0.0086, depth=0.016,
                                  segments=6, axis="X", location=(s * (hw - 0.022), by, bz),
                                  mat_name="chrome", col=col, parent=parent))

    # Центральный ступичный колпачок Audi с рельефными 3D 4 кольцами!
    x_cap = s * (hw - 0.017)
    objs.append(make_cylinder(f"{name_prefix}_Audi_CenterCap", radius=0.032, depth=0.008, segments=32,
                              axis="X", location=(x_cap, 0.0, 0.0), bevel=0.002,
                              mat_name="gloss_black", col=col, parent=parent))
    objs.append(make_hollow_cylinder(f"{name_prefix}_Audi_CapRing", r_outer=0.031, r_inner=0.0265,
                                     depth=0.005, segments=32, axis="X",
                                     location=(x_cap + s * 0.003, 0.0, 0.0),
                                     mat_name="chrome", col=col, parent=parent))
    objs.append(make_audi_rings_mesh(
        f"{name_prefix}_Audi_CapRings", ring_radius=0.0068, tube_radius=0.0014,
        spacing=0.0096, axis="X", location=(x_cap + s * 0.0042, 0.0, 0.0),
        mat_name="chrome", col=col, parent=parent
    ))

    # 3. ДЕВЯТЬ скульптурных спортивных спиц Audi A4 B5 (9-spoke Bolero / S-Line стиль!)
    for sp in range(9):
        a_base = 2.0 * math.pi * sp / 9.0
        ca0, sa0 = math.cos(a_base), math.sin(a_base)
        ty0, tz0 = -sa0, ca0

        g_sp = []
        r_steps = [0.064, 0.082, 0.116, 0.154, 0.186, 0.203]
        for ir, r in enumerate(r_steps):
            t = ir / (len(r_steps) - 1)
            # Элегантное расширение у ступицы и у обода с тонкой «талией» в средней части!
            hw_s = 0.0155 * (1.0 - 0.22 * math.sin(t * math.pi)) + (0.0035 if ir == 5 else 0.0)
            x_front = s * (hw - 0.015 + 0.004 * math.sin(t * math.pi) - 0.010 * (t ** 2.4))
            x_back = s * (hw - 0.032 - 0.009 * (t ** 2.0))
            sec = [
                (x_front,               -hw_s * 0.85),
                (x_front + s * 0.0018,  -hw_s * 0.42),
                (x_front + s * 0.0018,   hw_s * 0.42),
                (x_front,                hw_s * 0.85),
                (x_front - s * 0.0045,   hw_s),
                (x_back,                 hw_s * 0.82),
                (x_back,                -hw_s * 0.82),
                (x_front - s * 0.0045,  -hw_s),
            ]
            row = [Vector((px, r * ca0 + pt * ty0, r * sa0 + pt * tz0)) for (px, pt) in sec]
            g_sp.append(row)
        objs.append(create_mesh_object(f"{name_prefix}_Spoke_{sp+1}",
                                       build_grid_bmesh(g_sp, closed_v=True),
                                       mat_name="alloy_silver", col=col, parent=parent,
                                       smooth=True, edge_split_deg=34.0))

    # Ниппель подкачки шины с колпачком
    objs.append(make_cylinder(f"{name_prefix}_ValveStem", radius=0.0038, depth=0.022, segments=10,
                              axis="Z", location=(s * (hw - 0.026), 0.0, -(r_in - 0.010)),
                              mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_cylinder(f"{name_prefix}_ValveCap", radius=0.0046, depth=0.008, segments=10,
                              axis="Z", location=(s * (hw - 0.026), 0.0, -(r_in - 0.022)),
                              mat_name="chrome", col=col, parent=parent))
    return objs


def _build_brake_assembly(tag, side, is_front, wheel_pos, col_brakes, steer_parent, wheel_spin_parent):
    """Тормозной узел Audi A4 B5: 288 мм вентилируемый диск + ATE спереди, 245 мм + Lucas сзади."""
    s = float(side)
    r_disc = 0.144 if is_front else 0.1225
    th_disc = 0.025 if is_front else 0.010
    x_disc_off = -s * 0.028

    if is_front:
        for d_off, d_lbl in [(-0.009, "In"), (0.009, "Out")]:
            d_obj = make_hollow_cylinder(f"Brake_Rotor_{tag}_{d_lbl}", r_outer=r_disc, r_inner=0.072,
                                         depth=0.007, segments=40, axis="X",
                                         location=(x_disc_off + d_off, 0.0, 0.0),
                                         mat_name="brake_rotor", col=col_brakes, parent=wheel_spin_parent)
            assign_planar_uv(d_obj.data, axis="X")
        bm_v = bmesh.new()
        for k in range(24):
            a = 2.0 * math.pi * k / 24.0
            ca, sa = math.cos(a), math.sin(a)
            ty, tz = -sa * 0.003, ca * 0.003
            r0, r1 = 0.080, r_disc - 0.004
            x0, x1 = x_disc_off - 0.006, x_disc_off + 0.006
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
    else:
        d_obj = make_hollow_cylinder(f"Brake_Rotor_{tag}", r_outer=r_disc, r_inner=0.068,
                                     depth=th_disc, segments=36, axis="X",
                                     location=(x_disc_off, 0.0, 0.0),
                                     mat_name="brake_rotor", col=col_brakes, parent=wheel_spin_parent)
        assign_planar_uv(d_obj.data, axis="X")

    make_cylinder(f"Brake_Rotor_Hat_{tag}", radius=0.074, depth=0.036, segments=28, axis="X",
                  location=(x_disc_off + s * 0.012, 0.0, 0.0), bevel=0.003,
                  mat_name="forged_steel", col=col_brakes, parent=wheel_spin_parent)

    make_cylinder(f"Brake_DustShield_{tag}", radius=r_disc + 0.012, depth=0.003, segments=32, axis="X",
                  location=(x_disc_off - s * 0.022, 0.0, 0.0),
                  mat_name="chassis_black", col=col_brakes, parent=steer_parent)

    y_cal = (0.108 if is_front else -0.096)
    z_cal = 0.024 if is_front else 0.032
    sgn_y = 1.0 if is_front else -1.0
    h_cal = 0.118 if is_front else 0.092
    for dz_arm in [-h_cal * 0.28, h_cal * 0.28]:
        arm_o = make_box(f"Brake_Caliper_Bridge_{tag}_{int(dz_arm*1000)}",
                         size=(0.064 if is_front else 0.052, 0.058, 0.028 if is_front else 0.022),
                         location=(x_disc_off + s * 0.002, y_cal + sgn_y * 0.010, z_cal + dz_arm),
                         bevel=0.008, bevel_segs=3, mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)
        add_subsurf(arm_o, 1, 1)
    make_box(f"Brake_Caliper_OuterFace_{tag}",
             size=(0.018, 0.052, h_cal * 0.88),
             location=(x_disc_off + s * (th_disc * 0.5 + 0.020), y_cal - sgn_y * 0.004, z_cal),
             bevel=0.007, bevel_segs=3, mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)
    if is_front:
        spr_pts = [
            (x_disc_off + s * (th_disc * 0.5 + 0.030), y_cal - 0.010, z_cal - 0.044),
            (x_disc_off + s * (th_disc * 0.5 + 0.034), y_cal + 0.006, z_cal - 0.020),
            (x_disc_off + s * (th_disc * 0.5 + 0.034), y_cal + 0.006, z_cal + 0.020),
            (x_disc_off + s * (th_disc * 0.5 + 0.030), y_cal - 0.010, z_cal + 0.044),
        ]
        make_tube_along_points(f"Brake_Caliper_ATESpring_{tag}", spr_pts, radius=0.0026,
                               segments=8, samples=16, mat_name="forged_steel",
                               col=col_brakes, parent=steer_parent)
    make_cylinder(f"Brake_Caliper_PistonHousing_{tag}", radius=0.029 if is_front else 0.022,
                  depth=0.048, segments=22, axis="X",
                  location=(x_disc_off - s * 0.036, y_cal, z_cal), bevel=0.005,
                  mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)
    make_cylinder(f"Brake_Bleeder_Nipple_{tag}", radius=0.0045, depth=0.018, segments=10,
                  axis="Z", location=(x_disc_off - s * 0.038, y_cal, z_cal + 0.036),
                  mat_name="rubber_black", col=col_brakes, parent=steer_parent)
    for p_side, p_tag in [(-1, "In"), (1, "Out")]:
        make_box(f"Brake_Pad_{tag}_{p_tag}", size=(0.011, 0.054, 0.072),
                 location=(x_disc_off + p_side * (th_disc * 0.5 + 0.007), y_cal - sgn_y * 0.005, z_cal),
                 bevel=0.002, mat_name="friction_pad", col=col_brakes, parent=steer_parent)


def build_wheels_and_brakes(root_parent):
    """Создаёт 4 колеса Audi 9-spoke 16", тормозные узлы и полноразмерную запаску в нише Avant."""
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
        _build_audi_9spoke_rim(f"Wheel_{tag}", side, col_wheels, spin_emp)
        _build_brake_assembly(tag, side, is_front, pos, col_brakes, steer_emp, spin_emp)
        wheel_pivots[tag] = (steer_emp, spin_emp)

    # Полноразмерное запасное колесо 16" строго ВНУТРИ штампованной ниши пола Avant (Y=-1.735 — 0 клиппинга с бампером!)
    spare_emp = make_empty("Spare_Wheel_Trunk", location=(0.0, S.Y_SPARE_WELL, 0.372),
                           rotation=(0.0, -math.pi / 2.0, 0.0), col=col_wheels,
                           parent=root_parent, size=0.10)
    _build_tire_mesh("Spare_Tire", col_wheels, spare_emp)
    _build_audi_9spoke_rim("Spare_Wheel", 1, col_wheels, spare_emp)

    return wheel_pivots
