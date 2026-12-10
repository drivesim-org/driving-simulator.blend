# -*- coding: utf-8 -*-
"""
Колёса и тормозная система Mercedes-Benz E-Class W210 (1999 Mopf · E 270 CDI Avantgarde):
- Классические 16" 5-ЛУЧЕВЫЕ ЛИТЫЕ ДИСКИ MERCEDES AVANTGARDE (7.5J x 16 ET41, 5x112 — 1-в-1 с фото 04!):
  5 широких скульптурных лучей с характерными трапециевидными окнами, 5 болтов в глубоких колодцах,
  центральный ступичный колпачок с ОБЪЁМНОЙ 3D ТРЁХЛУЧЕВОЙ ЗВЕЗДОЙ MERCEDES-BENZ и вентилем;
- Шины 215/55 R16 (наружный радиус 321 мм) с реалистичной боковиной и 3 продольными дренажными канавками;
- Передние вентилируемые тормозные диски Ø300x28 мм (суппорты ATE) + задние дисковые тормоза Ø290x10 мм
  с увеличенной шляпкой под встроенные колодки ножного стояночного тормоза Mercedes-Benz;
- Полноразмерное запасное колесо 16" в штампованной нише пола багажника!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from build_body import make_mercedes_star_3d
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_cylinder, make_hollow_cylinder, make_box, build_grid_bmesh,
    make_tube_along_points, add_subsurf, assign_planar_uv,
)


def _build_tire_mesh_215_55_r16(name, col, parent):
    """Строит реалистичную шину 215/55 R16 (R=0.321 м, ширина 215 мм) с 3 продольными канавками."""
    r_rim = S.RIM_RADIUS - 0.004   # 0.211 м
    r_out = S.TIRE_RADIUS          # 0.321 м
    hw = S.TIRE_WIDTH / 2.0        # 0.1075 м

    prof = [
        (-hw * 0.86, r_rim - 0.004),
        (-hw * 0.96, r_rim + 0.019),
        (-hw * 1.03, r_rim + 0.055),
        (-hw * 0.99, r_out - 0.017),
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
        ( hw * 0.99, r_out - 0.017),
        ( hw * 1.03, r_rim + 0.055),
        ( hw * 0.96, r_rim + 0.019),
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

    return create_mesh_object(name, build_grid_bmesh(grid, closed_u=True, closed_v=True),
                              mat_name="tire_rubber", col=col, parent=parent,
                              smooth=True, edge_split_deg=48.0)


def _build_mb_avantgarde_5spoke_rim(name_prefix, side, col, parent):
    """
    Классический 16" 5-лучевой литой диск Mercedes-Benz W210 Mopf Avantgarde (7.5J x 16 ET41, 5x112 — фото 04!):
    - полированная закраина обода + глубокая полка;
    - 5 ШИРОКИХ плоских скульптурных лучей (расширяющихся у ступицы и обода с плавной вогнутой центральной гранью);
    - 5 болтов M12x1.5 в глубоких колодцах между спицами;
    - центральный серебристо-хромированный колпачок с ОБЪЁМНОЙ 3D ТРЁХЛУЧЕВОЙ ЗВЕЗДОЙ MERCEDES!
    """
    objs = []
    r_out = S.RIM_RADIUS          # 0.215 м
    r_in = S.RIM_INNER_RADIUS     # 0.194 м
    hw = 0.096                    # 7.5J
    s = float(side)

    # 1. Профиль обода (бочка диска)
    rim_prof = [
        (s * hw,             r_out),
        (s * (hw - 0.010),   r_out),
        (s * (hw - 0.016),   r_out - 0.012),
        (s * (hw - 0.026),   r_in + 0.004),
        (s * (hw - 0.050),   r_in),
        (s * (-hw + 0.046),  r_in),
        (s * (-hw + 0.016),  r_out - 0.012),
        (s * (-hw),          r_out),
        (s * (-hw),          r_out - 0.011),
        (s * (-hw + 0.026),  r_in - 0.008),
        (s * (hw - 0.026),   r_in - 0.008),
        (s * (hw - 0.009),   r_out - 0.016),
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

    # 2. Центральная ступица (утопленная чаша 5x112)
    hub_prof = [
        (s * (hw - 0.016), 0.036),
        (s * (hw - 0.024), 0.040),
        (s * (hw - 0.027), 0.072),
        (s * (hw - 0.016), 0.088),
        (s * (hw - 0.045), 0.090),
        (s * (hw - 0.058), 0.070),
        (s * (hw - 0.058), 0.032),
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

    # 5 болтов 5x112 в глубоких колодцах (смещены на 36° относительно 5 широких спиц — 1-в-1 с фото 04!)
    for b in range(5):
        ang = 2.0 * math.pi * b / 5.0 + math.radians(36.0)
        by, bz = 0.056 * math.cos(ang), 0.056 * math.sin(ang)
        objs.append(make_hollow_cylinder(f"{name_prefix}_LugWell_{b+1}", r_outer=0.015, r_inner=0.0095,
                                         depth=0.014, segments=18, axis="X",
                                         location=(s * (hw - 0.024), by, bz),
                                         mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"{name_prefix}_LugBolt_{b+1}", radius=0.0088, depth=0.016,
                                  segments=6, axis="X", location=(s * (hw - 0.023), by, bz),
                                  mat_name="chrome", col=col, parent=parent))

    # Центральный колпачок с ОБЪЁМНОЙ 3D ТРЁХЛУЧЕВОЙ ЗВЕЗДОЙ MERCEDES-BENZ!
    x_cap = s * (hw - 0.018)
    objs.append(make_cylinder(f"{name_prefix}_MB_CenterCap", radius=0.037, depth=0.009, segments=32,
                              axis="X", location=(x_cap, 0.0, 0.0), bevel=0.002,
                              mat_name="alloy_silver", col=col, parent=parent))
    _, st_objs = make_mercedes_star_3d(
        f"{name_prefix}_MB_CapStar", r_outer=0.031, thickness=0.006, axis="X",
        location=(x_cap + s * 0.0045, 0.0, 0.0), mat_name="chrome", col=col, parent=parent,
        with_ring=True, ring_width_frac=0.14
    )
    objs.extend(st_objs)

    # 3. ПЯТЬ ШИРОКИХ СКУЛЬПТУРНЫХ ЛУЧЕЙ MERCEDES AVANTGARDE (1-в-1 с фото 04 — мощные, монолитные, с фаской!)
    for sp in range(5):
        a_base = 2.0 * math.pi * sp / 5.0
        ca0, sa0 = math.cos(a_base), math.sin(a_base)
        ty0, tz0 = -sa0, ca0

        g_sp = []
        r_steps = [0.068, 0.088, 0.122, 0.158, 0.186, 0.204]
        for ir, r in enumerate(r_steps):
            t = ir / (len(r_steps) - 1)
            # Характерный профиль луча Avantgarde W210: широкий у ступицы, чуть стройнее в середине, расходится в мощную лапу у обода!
            hw_s = 0.033 - 0.005 * math.sin(t * math.pi) + 0.014 * (t ** 2.2)
            x_front = s * (hw - 0.015 + 0.004 * math.sin(t * math.pi) - 0.012 * (t ** 2.4))
            x_back = s * (hw - 0.034 - 0.012 * (t ** 2.0))
            sec = [
                (x_front,               -hw_s * 0.86),
                (x_front + s * 0.0018,  -hw_s * 0.48),
                (x_front + s * 0.0018,   hw_s * 0.48),
                (x_front,                hw_s * 0.86),
                (x_front - s * 0.005,    hw_s),
                (x_back,                 hw_s * 0.84),
                (x_back,                -hw_s * 0.84),
                (x_front - s * 0.005,   -hw_s),
            ]
            g_sp.append([Vector((px, r * ca0 + pt * ty0, r * sa0 + pt * tz0)) for (px, pt) in sec])
        objs.append(create_mesh_object(f"{name_prefix}_AvantgardeSpoke_{sp+1}",
                                       build_grid_bmesh(g_sp, closed_v=True),
                                       mat_name="alloy_silver", col=col, parent=parent,
                                       smooth=True, edge_split_deg=34.0))

    # Ниппель подкачки шины с хромовым колпачком
    objs.append(make_cylinder(f"{name_prefix}_ValveStem", radius=0.0038, depth=0.022, segments=10,
                              axis="Z", location=(s * (hw - 0.026), 0.0, -(r_in - 0.010)),
                              mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_cylinder(f"{name_prefix}_ValveCap", radius=0.0046, depth=0.008, segments=10,
                              axis="Z", location=(s * (hw - 0.026), 0.0, -(r_in - 0.022)),
                              mat_name="chrome", col=col, parent=parent))
    return objs


def _build_brake_assembly(tag, side, is_front, col_brakes, steer_parent, wheel_spin_parent):
    """Тормозные диски (передний Ø300x28 мм вентилируемый, задний Ø290x10 мм со шляпкой под ручник Mercedes) + суппорты."""
    s = float(side)
    r_disc = 0.150 if is_front else 0.145
    th_disc = 0.028 if is_front else 0.010
    x_disc_off = -s * 0.028

    if is_front:
        for d_off, d_lbl in [(-0.010, "In"), (0.010, "Out")]:
            d_obj = make_hollow_cylinder(f"Brake_Rotor_{tag}_{d_lbl}", r_outer=r_disc, r_inner=0.074,
                                         depth=0.008, segments=40, axis="X",
                                         location=(x_disc_off + d_off, 0.0, 0.0),
                                         mat_name="brake_rotor", col=col_brakes, parent=wheel_spin_parent)
            assign_planar_uv(d_obj.data, axis="X")
        bm_v = bmesh.new()
        for k in range(24):
            a = 2.0 * math.pi * k / 24.0
            ca, sa = math.cos(a), math.sin(a)
            ty, tz = -sa * 0.003, ca * 0.003
            r0, r1 = 0.082, r_disc - 0.004
            x0, x1 = x_disc_off - 0.007, x_disc_off + 0.007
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
        d_obj = make_hollow_cylinder(f"Brake_Rotor_{tag}", r_outer=r_disc, r_inner=0.084,
                                     depth=th_disc, segments=38, axis="X",
                                     location=(x_disc_off, 0.0, 0.0),
                                     mat_name="brake_rotor", col=col_brakes, parent=wheel_spin_parent)
        assign_planar_uv(d_obj.data, axis="X")

    # Центральная шляпка диска (сзади увеличенная Ø168 мм под внутренние колодки ножного ручника Mercedes!)
    make_cylinder(f"Brake_Rotor_Hat_{tag}", radius=0.076 if is_front else 0.085, depth=0.042, segments=28, axis="X",
                  location=(x_disc_off + s * 0.010, 0.0, 0.0), bevel=0.003,
                  mat_name="forged_steel", col=col_brakes, parent=wheel_spin_parent)

    # Неподвижный защитный пыльник тормозного диска
    make_cylinder(f"Brake_DustShield_{tag}", radius=r_disc + 0.012, depth=0.003, segments=32, axis="X",
                  location=(x_disc_off - s * 0.024, 0.0, 0.0),
                  mat_name="chassis_black", col=col_brakes, parent=steer_parent)

    # Скульптурный тормозной суппорт ATE (передний/задний) + колодки + цилиндр + тормозной шланг
    y_cal = (-0.114 if is_front else 0.106)
    z_cal = 0.022 if is_front else 0.028
    sgn_y = -1.0 if is_front else 1.0
    h_cal = 0.124 if is_front else 0.098
    for dz_arm in [-h_cal * 0.28, h_cal * 0.28]:
        arm_o = make_box(f"Brake_Caliper_Bridge_{tag}_{int(dz_arm*1000)}",
                         size=(0.068 if is_front else 0.054, 0.060, 0.028 if is_front else 0.022),
                         location=(x_disc_off + s * 0.002, y_cal + sgn_y * 0.010, z_cal + dz_arm),
                         bevel=0.008, bevel_segs=3, mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)
        add_subsurf(arm_o, 1, 1)
    make_box(f"Brake_Caliper_OuterFace_{tag}", size=(0.018, 0.054, h_cal * 0.88),
             location=(x_disc_off + s * (th_disc * 0.5 + 0.021), y_cal - sgn_y * 0.004, z_cal),
             bevel=0.007, bevel_segs=3, mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)
    make_cylinder(f"Brake_Caliper_PistonHousing_{tag}", radius=0.032 if is_front else 0.024,
                  depth=0.046, segments=22, axis="X",
                  location=(x_disc_off - s * 0.040, y_cal, z_cal), bevel=0.006,
                  mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)
    for d_pad, ptag in [(-1, "In"), (1, "Out")]:
        make_box(f"Brake_Pad_{tag}_{ptag}", size=(0.012, 0.048, h_cal * 0.72),
                 location=(x_disc_off + s * d_pad * (th_disc * 0.5 + 0.007), y_cal - sgn_y * 0.004, z_cal),
                 bevel=0.002, mat_name="friction_pad", col=col_brakes, parent=steer_parent)
    make_tube_along_points(
        f"Brake_FlexHose_{tag}",
        [(x_disc_off - s * 0.055, y_cal, z_cal + 0.02),
         (x_disc_off - s * 0.115, y_cal * 0.7, z_cal + 0.09),
         (x_disc_off - s * 0.175, y_cal * 0.4, z_cal + 0.19)],
        radius=0.006, segments=8, samples=12, mat_name="rubber_black", col=col_brakes, parent=steer_parent
    )


def build_wheels_and_brakes(root_parent):
    """Собирает все 4 колеса (Avantgarde 16" 5-spoke + 215/55 R16), тормоза и 5-ю запаску в нише багажника."""
    col_wh = get_or_create_collection("05_Wheels_Tires")
    col_br = get_or_create_collection("04_Suspension_Steering_Brakes")

    wheel_pivots = {}
    specs = [
        ("FL", -1, True,  (-S.X_WHEEL_F, S.Y_FRONT_AXLE, S.TIRE_RADIUS)),
        ("FR",  1, True,  ( S.X_WHEEL_F, S.Y_FRONT_AXLE, S.TIRE_RADIUS)),
        ("RL", -1, False, (-S.X_WHEEL_R, S.Y_REAR_AXLE,  S.TIRE_RADIUS)),
        ("RR",  1, False, ( S.X_WHEEL_R, S.Y_REAR_AXLE,  S.TIRE_RADIUS)),
    ]
    for tag, side, is_front, pos in specs:
        steer_piv = make_empty(f"Wheel_SteerPivot_{tag}", location=pos, col=col_wh, parent=root_parent, size=0.05)
        spin_piv = make_empty(f"Wheel_SpinPivot_{tag}", location=(0, 0, 0), col=col_wh, parent=steer_piv, size=0.04)
        _build_tire_mesh_215_55_r16(f"Tire_215_55_R16_{tag}", col_wh, spin_piv)
        _build_mb_avantgarde_5spoke_rim(f"Rim_Avantgarde16_{tag}", side, col_wh, spin_piv)
        _build_brake_assembly(tag, side, is_front, col_br, steer_piv, spin_piv)
        wheel_pivots[tag] = (steer_piv, spin_piv)

    # Полноразмерное запасное колесо 16" в штампованной нише пола багажника (строго внутри контура заднего бампера!)
    spare_piv = make_empty("Spare_Wheel_Trunk_Pivot", location=(0.0, -1.945, 0.362),
                           rotation=(0.0, math.pi / 2.0, 0.0), col=col_wh, parent=root_parent, size=0.03)
    _build_tire_mesh_215_55_r16("Spare_Tire_215_55_R16", col_wh, spare_piv)
    _build_mb_avantgarde_5spoke_rim("Spare_Rim_Avantgarde16", -1, col_wh, spare_piv)

    return wheel_pivots
