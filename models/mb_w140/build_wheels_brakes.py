# -*- coding: utf-8 -*-
"""
Колёса и тормозная система Mercedes-Benz S-Class W140 (1996–1998 Facelift) · S 500:
- Легендарные 16" 8-дырочные литые диски Mercedes Gullideckel (8-Loch, 7.5J x 16 ET51, 5x112, фото 04/05!):
  ровный массивный полированный серебристый диск с 8 сквозными каплевидно-овальными вентиляционными
  отверстиями с глубокой фаской, 5 утопленными болтами 5x112 и центральной крышкой с 3D-звездой Mercedes!
- Шины 235/60 R16 (Ø688 мм) с солидным высоким профилем и протектором;
- Мощные вентилируемые дисковые тормоза спереди (Ø320x30 мм + 4-поршневые суппорты ATE/Brembo)
  и вентилируемые сзади (Ø300x22 мм со встроенным барабаном стояночного тормоза Mercedes);
- Полноразмерная запаска 16" Gullideckel 8-Loch строго внутри штампованной ниши багажника!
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
from build_body import build_mb_star_3d


def _build_tire_mesh(name, col, parent):
    """Шина 235/60 R16 (R=0.344 м, W=0.235 м) с дренажными канавками и блоками протектора."""
    r_rim = S.RIM_RADIUS - 0.004   # 0.214 м
    r_out = S.TIRE_RADIUS          # 0.344 м
    hw = S.TIRE_WIDTH / 2.0        # 0.1175 м

    prof = [
        (-hw * 0.85, r_rim - 0.004),
        (-hw * 0.96, r_rim + 0.022),
        (-hw * 1.03, r_rim + 0.068),
        (-hw * 0.99, r_out - 0.020),
        (-hw * 0.86, r_out),
        (-hw * 0.56, r_out + 0.002),
        (-hw * 0.48, r_out - 0.0065),
        (-hw * 0.40, r_out + 0.002),
        (-hw * 0.14, r_out + 0.0025),
        (-hw * 0.07, r_out - 0.0065),
        ( 0.00,      r_out + 0.0025),
        ( hw * 0.07, r_out - 0.0065),
        ( hw * 0.14, r_out + 0.0025),
        ( hw * 0.40, r_out + 0.002),
        ( hw * 0.48, r_out - 0.0065),
        ( hw * 0.56, r_out + 0.002),
        ( hw * 0.86, r_out),
        ( hw * 0.99, r_out - 0.020),
        ( hw * 1.03, r_rim + 0.068),
        ( hw * 0.96, r_rim + 0.022),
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


def _build_mb_8loch_gullideckel_rim(name_prefix, side, col, parent):
    """
    ЛЕГЕНДАРНЫЙ 16" 8-ДЫРОЧНЫЙ ЛИТОЙ ДИСК MERCEDES-BENZ 'GULLIDECKEL' (8-Loch, 7.5J x 16, 5x112 — фото 04 и 05!):
    - Внешний обод с аккуратной закраиной + наружное сплошное лицевое кольцо (R = 0.172 .. 0.214);
    - Центральный монолитный плоский диск ступицы (R = 0.000 .. 0.114) с 5 колодцами болтов 5x112;
    - 8 ШИРОКИХ плоских спиц-перемычек с округлыми скошенными фасками между ними, формирующих ровно
      ВОСЕМЬ культовых сквозных каплевидно-трапециевидных отверстий Gullideckel!
    - Центральная крышка с рельефной 3D трёхлучевой звездой Mercedes-Benz!
    """
    objs = []
    r_out = S.RIM_RADIUS          # 0.218 м
    r_in = S.RIM_INNER_RADIUS     # 0.196 м
    hw = 0.100                    # полуширина обода 7.5J
    s = float(side)

    # 1. Обод диска с характерным плоским наружным пояском Gullideckel (R = 0.174 .. 0.218)
    rim_prof = [
        (s * hw,             r_out),
        (s * (hw - 0.010),   r_out),
        (s * (hw - 0.014),   r_out - 0.012),
        (s * (hw - 0.012),   0.176),          # Плоская наружная фаска вокруг 8 отверстий!
        (s * (hw - 0.036),   0.170),          # Глубокий скос наружной кромки отверстий!
        (s * (hw - 0.044),   r_in),
        (s * (-hw + 0.044),  r_in),
        (s * (-hw + 0.015),  r_out - 0.012),
        (s * (-hw),          r_out),
        (s * (-hw),          r_out - 0.012),
        (s * (-hw + 0.026),  r_in - 0.009),
        (s * (hw - 0.034),   r_in - 0.009),
        (s * (hw - 0.014),   r_out - 0.016),
        (s * hw,             r_out - 0.007),
    ]
    n_ang = 64
    g_rim = [[Vector((px, pr * math.cos(2.0 * math.pi * k / n_ang), pr * math.sin(2.0 * math.pi * k / n_ang)))
              for (px, pr) in rim_prof] for k in range(n_ang)]
    objs.append(create_mesh_object(f"{name_prefix}_Rim_Barrel",
                                   build_grid_bmesh(g_rim, closed_u=True, closed_v=True),
                                   mat_name="alloy_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=34.0))

    # 2. Центральная монолитная плоская ступица Gullideckel (R = 0.032 .. 0.114 — гладкая лицевая плоскость!)
    hub_prof = [
        (s * (hw - 0.012), 0.032),
        (s * (hw - 0.010), 0.036),
        (s * (hw - 0.009), 0.104),
        (s * (hw - 0.012), 0.114),
        (s * (hw - 0.036), 0.118),
        (s * (hw - 0.056), 0.100),
        (s * (hw - 0.056), 0.030),
    ]
    g_hub = [[Vector((px, pr * math.cos(2.0 * math.pi * k / 48.0), pr * math.sin(2.0 * math.pi * k / 48.0)))
              for (px, pr) in hub_prof] for k in range(48)]
    objs.append(create_mesh_object(f"{name_prefix}_Center_DiscHub",
                                   build_grid_bmesh(g_hub, closed_u=True, closed_v=True),
                                   mat_name="alloy_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=36.0))

    # 3. ВОСЕМЬ ШИРОКИХ ПЛОСКИХ ПЕРЕМЫЧЕК-СПИЦ '8-LOCH GULLIDECKEL' (оставляют ровно 8 овальных отверстий!)
    # Каждая перемычка плавно расширяется по дуге у корня (R=0.102) и у обода (R=0.184), создавая овальные «дырки»!
    n_holes = 8
    for ih in range(n_holes):
        a_mid = 2.0 * math.pi * ih / n_holes
        ca0, sa0 = math.cos(a_mid), math.sin(a_mid)
        ty0, tz0 = -sa0, ca0

        r_steps = [0.098, 0.112, 0.128, 0.146, 0.164, 0.178, 0.194]
        # Широкая плоская лицевая перемычка Gullideckel 8-Loch (оставляет 8 аутентичных компактных овальных отверстий, фото 04/05!)
        hw_vals = [0.044, 0.032, 0.026, 0.027, 0.030, 0.038, 0.050]
        g_web = []
        for r_v, hw_v in zip(r_steps, hw_vals):
            # Лицевая плоскость строго вровень с центром (hw - 0.010) и ободом (hw - 0.012)!
            t_r = (r_v - 0.100) / (0.192 - 0.100)
            xf = s * (hw - 0.009 - 0.003 * t_r)
            xb = s * (hw - 0.038 - 0.004 * t_r)
            sec = [
                (xf,              -hw_v * 0.72),
                (xf + s * 0.0008, -hw_v * 0.35),
                (xf + s * 0.0008,  hw_v * 0.35),
                (xf,               hw_v * 0.72),
                (xf - s * 0.008,   hw_v * 1.00),
                (xb,               hw_v * 0.88),
                (xb,              -hw_v * 0.88),
                (xf - s * 0.008,  -hw_v * 1.00),
            ]
            g_web.append([Vector((px, r_v * ca0 + pt * ty0, r_v * sa0 + pt * tz0)) for (px, pt) in sec])
        objs.append(create_mesh_object(f"{name_prefix}_Gullideckel_Web_{ih+1}",
                                       build_grid_bmesh(g_web, closed_v=True),
                                       mat_name="alloy_silver", col=col, parent=parent,
                                       smooth=True, edge_split_deg=32.0))

    # 4. Пять болтовых колодцев 5x112 (R_pcd = 56 мм!) + 5 хромированных болтов M14 Mercedes
    for b in range(5):
        ang = 2.0 * math.pi * b / 5.0
        by, bz = 0.056 * math.cos(ang), 0.056 * math.sin(ang)
        objs.append(make_hollow_cylinder(f"{name_prefix}_LugWell_{b+1}", r_outer=0.0135, r_inner=0.0085,
                                         depth=0.016, segments=18, axis="X",
                                         location=(s * (hw - 0.014), by, bz),
                                         mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"{name_prefix}_LugBolt_{b+1}", radius=0.0080, depth=0.018,
                                  segments=6, axis="X", location=(s * (hw - 0.013), by, bz),
                                  mat_name="chrome", col=col, parent=parent))

    # 5. Центральный колпачок ступицы + ОБЪЁМНАЯ 3D ТРЁХЛУЧЕВАЯ ЗВЕЗДА MERCEDES (фото 04 и 05!)
    objs.append(make_cylinder(f"{name_prefix}_CenterCap_Plate", radius=0.036, depth=0.010, segments=28,
                              axis="X", location=(s * (hw - 0.012), 0.0, 0.0), bevel=0.002,
                              mat_name="alloy_silver", col=col, parent=parent))
    objs.append(build_mb_star_3d(
        f"{name_prefix}_CenterCap_MBStar", radius=0.028, thickness=0.0055, axis="X",
        location=(s * (hw - 0.006), 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
        col=col, parent=parent, include_ring=True, ring_ratio=0.12
    ))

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
    Тормозная система Mercedes-Benz S 500 (W140):
    - Спереди: мощные 4-поршневые фиксированные суппорты ATE/Brembo Mercedes +
      вентилируемые диски Ø320x30 мм с 28 внутренними каналами охлаждения!
    - Сзади: вентилируемые диски Ø300x22 мм со встроенным барабаном ножного стояночного тормоза Mercedes!
    """
    s = float(side)
    r_disc = 0.160 if is_front else 0.150    # Ø320 мм спереди, Ø300 мм сзади!
    th_disc = 0.030 if is_front else 0.022
    x_disc_off = -s * 0.034

    half_gap = 0.010 if is_front else 0.0065
    cheek_th = 0.008 if is_front else 0.0065
    for d_off, d_lbl in [(-half_gap, "In"), (half_gap, "Out")]:
        d_obj = make_hollow_cylinder(f"Brake_Rotor_{tag}_{d_lbl}", r_outer=r_disc, r_inner=0.080,
                                     depth=cheek_th, segments=42, axis="X",
                                     location=(x_disc_off + d_off, 0.0, 0.0),
                                     mat_name="brake_rotor", col=col_brakes, parent=wheel_spin_parent)
        assign_planar_uv(d_obj.data, axis="X")

    bm_v = bmesh.new()
    n_vanes = 28 if is_front else 22
    for k in range(n_vanes):
        a = 2.0 * math.pi * k / n_vanes
        ca, sa = math.cos(a), math.sin(a)
        ty, tz = -sa * 0.003, ca * 0.003
        r0, r1 = 0.086, r_disc - 0.004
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

    make_cylinder(f"Brake_Rotor_Hat_{tag}", radius=0.082 if is_front else 0.092, depth=0.044,
                  segments=28, axis="X", location=(x_disc_off + s * 0.012, 0.0, 0.0), bevel=0.003,
                  mat_name="forged_steel", col=col_brakes, parent=wheel_spin_parent)

    make_cylinder(f"Brake_DustShield_{tag}", radius=r_disc + 0.012, depth=0.003, segments=36, axis="X",
                  location=(x_disc_off - s * 0.025, 0.0, 0.0),
                  mat_name="chassis_black", col=col_brakes, parent=steer_parent)

    y_cal = (0.120 if is_front else -0.112)
    z_cal = 0.022 if is_front else 0.028
    sgn_y = 1.0 if is_front else -1.0

    if is_front:
        body_o = make_box(f"Brake_ATE4Pot_Body_{tag}", size=(0.086, 0.072, 0.156),
                          location=(x_disc_off, y_cal + sgn_y * 0.006, z_cal),
                          bevel=0.016, bevel_segs=3, mat_name="brake_caliper", col=col_brakes, parent=steer_parent)
        add_subsurf(body_o, 1, 1)
        for x_p_side, xs_tag in [(-1, "In"), (1, "Out")]:
            for dz_p, zp_tag in [(-0.036, "Bot"), (0.036, "Top")]:
                make_cylinder(f"Brake_ATE_Piston_{tag}_{xs_tag}_{zp_tag}", radius=0.021, depth=0.026,
                              segments=20, axis="X",
                              location=(x_disc_off + x_p_side * 0.038, y_cal, z_cal + dz_p), bevel=0.004,
                              mat_name="brake_caliper", col=col_brakes, parent=steer_parent)
        for dz_b, btag in [(-0.056, "Bot"), (0.056, "Top")]:
            make_cylinder(f"Brake_ATE_TieBolt_{tag}_{btag}", radius=0.0055, depth=0.092, segments=8,
                          axis="X", location=(x_disc_off, y_cal + 0.022, z_cal + dz_b),
                          mat_name="chrome", col=col_brakes, parent=steer_parent)
        make_cylinder(f"Brake_Bleeder_Nipple_{tag}", radius=0.0045, depth=0.018, segments=10,
                      axis="Z", location=(x_disc_off - s * 0.032, y_cal, z_cal + 0.084),
                      mat_name="rubber_black", col=col_brakes, parent=steer_parent)
    else:
        for dz_arm in [-0.032, 0.032]:
            arm_o = make_box(f"Brake_Caliper_Bridge_{tag}_{int(dz_arm*1000)}",
                             size=(0.064, 0.060, 0.026),
                             location=(x_disc_off + s * 0.002, y_cal + sgn_y * 0.010, z_cal + dz_arm),
                             bevel=0.008, bevel_segs=3, mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)
            add_subsurf(arm_o, 1, 1)
        make_box(f"Brake_Caliper_OuterFace_{tag}", size=(0.018, 0.054, 0.096),
                 location=(x_disc_off + s * (th_disc * 0.5 + 0.020), y_cal - sgn_y * 0.004, z_cal),
                 bevel=0.007, bevel_segs=3, mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)
        make_cylinder(f"Brake_Caliper_PistonHousing_{tag}", radius=0.024, depth=0.048, segments=20, axis="X",
                      location=(x_disc_off - s * 0.034, y_cal, z_cal), bevel=0.005,
                      mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)

    for p_side, p_tag in [(-1, "In"), (1, "Out")]:
        make_box(f"Brake_Pad_{tag}_{p_tag}", size=(0.012, 0.060, 0.092 if is_front else 0.074),
                 location=(x_disc_off + p_side * (th_disc * 0.5 + 0.007), y_cal - sgn_y * 0.004, z_cal),
                 bevel=0.002, mat_name="friction_pad", col=col_brakes, parent=steer_parent)


def build_wheels_and_brakes(root_parent):
    """4 колеса Mercedes Gullideckel 8-Loch (235/60 R16), вентилируемые тормоза S 500 + запаска."""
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
        _build_mb_8loch_gullideckel_rim(f"Wheel_{tag}", side, col_wheels, spin_emp)
        _build_brake_assembly(tag, side, is_front, col_brakes, steer_emp, spin_emp)
        wheel_pivots[tag] = (steer_emp, spin_emp)

    # Полноразмерная запаска 16" Gullideckel 8-Loch строго внутри штампованной ниши багажника (Y = -2.10, Z = 0.382)!
    spare_emp = make_empty("Spare_Wheel_Trunk", location=(0.0, -2.10, 0.382),
                           rotation=(0.0, -math.pi / 2.0, 0.0), col=col_wheels,
                           parent=root_parent, size=0.10)
    _build_tire_mesh("Spare_Tire", col_wheels, spare_emp)
    _build_mb_8loch_gullideckel_rim("Spare_Wheel", 1, col_wheels, spare_emp)

    return wheel_pivots
