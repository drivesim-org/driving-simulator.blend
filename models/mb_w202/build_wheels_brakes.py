# -*- coding: utf-8 -*-
"""
Колёса и тормозная система Mercedes-Benz C-Class W202 (1997 Mopf) · C 220 CDI:
- Классические 15" 8-дырочные литые диски Mercedes-Benz 8-Loch («Gullideckel», 6.5J x 15 ET37, 5x112,
  1-в-1 с фото 01 и 04!): ступенчатый полированный обод, 8 широких трапециевидных спиц вокруг 8 овальных
  вентиляционных окон, 5 хромированных болтов 5x112 в глубоких колодцах, центральный колпачок с
  объёмной 3D трёхлучевой звездой Mercedes и ниппель;
- Шины 195/65 R15 (Ø634 мм) с реалистичными дренажными канавками и блоками протектора;
- Дисковые тормоза спереди (вентилируемые диски Ø288x25 мм + суппорты ATE/Mercedes)
  и сзади (диски Ø278x10 мм со встроенным барабаном стояночного тормоза + суппорты);
- Полноразмерная запаска 15" 8-Loch строго внутри штампованной ниши багажника!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_cylinder, make_hollow_cylinder, make_box, build_grid_bmesh,
    assign_planar_uv,
)
from build_body import build_mb_star_3d


def _build_tire_mesh(name, col, parent):
    """Шина 195/65 R15 (R=0.317 м, W=0.195 м) с продольными дренажными канавками и протектором."""
    r_rim = S.RIM_RADIUS - 0.004   # 0.200 м
    r_out = S.TIRE_RADIUS          # 0.317 м
    hw = S.TIRE_WIDTH / 2.0        # 0.0975 м

    prof = [
        (-hw * 0.85, r_rim - 0.004),
        (-hw * 0.96, r_rim + 0.022),
        (-hw * 1.03, r_rim + 0.062),
        (-hw * 0.98, r_out - 0.018),
        (-hw * 0.85, r_out),
        (-hw * 0.56, r_out + 0.002),
        (-hw * 0.48, r_out - 0.006),
        (-hw * 0.40, r_out + 0.002),
        (-hw * 0.14, r_out + 0.0025),
        (-hw * 0.07, r_out - 0.006),
        ( 0.00,      r_out + 0.0025),
        ( hw * 0.07, r_out - 0.006),
        ( hw * 0.14, r_out + 0.0025),
        ( hw * 0.40, r_out + 0.002),
        ( hw * 0.48, r_out - 0.006),
        ( hw * 0.56, r_out + 0.002),
        ( hw * 0.85, r_out),
        ( hw * 0.98, r_out - 0.018),
        ( hw * 1.03, r_rim + 0.062),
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


def _build_mb_8loch_rim(name_prefix, side, col, parent):
    """
    Классический 15" 8-дырочный литой диск Mercedes-Benz 8-Loch («Gullideckel», 6.5J x 15 ET37, 5x112):
    - Полированный ступенчатый обод + широкое лицевое кольцо-ободок;
    - 8 характерных широких сужающихся к ступице перемычек (между ними 8 овально-трапециевидных окон,
      сквозь которые видны тормозной диск и суппорт — 1-в-1 с фото 01 и 04!);
    - 5 болтов 5x112 в глубоких колодцах + центральный колпачок с 3D трёхлучевой звездой Mercedes!
    """
    objs = []
    r_out = S.RIM_RADIUS          # 0.204 м
    r_in = S.RIM_INNER_RADIUS     # 0.184 м
    hw = 0.086                    # полуширина диска 6.5J
    s = float(side)

    # 1. Ступенчатый обод 8-Loch с характерной полированной фаской
    rim_prof = [
        (s * hw,             r_out),
        (s * (hw - 0.011),   r_out),
        (s * (hw - 0.020),   r_out - 0.012),
        (s * (hw - 0.032),   r_in + 0.004),
        (s * (hw - 0.048),   r_in),
        (s * (-hw + 0.040),  r_in),
        (s * (-hw + 0.014),  r_out - 0.012),
        (s * (-hw),          r_out),
        (s * (-hw),          r_out - 0.012),
        (s * (-hw + 0.024),  r_in - 0.008),
        (s * (hw - 0.028),   r_in - 0.008),
        (s * (hw - 0.011),   r_out - 0.017),
        (s * hw,             r_out - 0.007),
    ]
    n_ang = 56
    g_rim = [[Vector((px, pr * math.cos(2.0 * math.pi * k / n_ang), pr * math.sin(2.0 * math.pi * k / n_ang)))
              for (px, pr) in rim_prof] for k in range(n_ang)]
    objs.append(create_mesh_object(f"{name_prefix}_Rim_Barrel",
                                   build_grid_bmesh(g_rim, closed_u=True, closed_v=True),
                                   mat_name="alloy_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=36.0))

    # Наружное лицевое кольцо 8-Loch (соединяет 8 перемычек у самого обода — характерная черта Gullideckel!)
    objs.append(make_hollow_cylinder(f"{name_prefix}_8Loch_OuterFaceRing",
                                     r_outer=r_in + 0.008, r_inner=0.160, depth=0.018,
                                     segments=48, axis="X", location=(s * (hw - 0.018), 0.0, 0.0),
                                     mat_name="alloy_silver", col=col, parent=parent))

    # 2. Классическая центральная ступичная тарелка 8-Loch под 5x112 (R = 0.098 м)
    hub_prof = [
        (s * (hw - 0.014), 0.032),
        (s * (hw - 0.016), 0.044),
        (s * (hw - 0.018), 0.088),
        (s * (hw - 0.020), 0.104),
        (s * (hw - 0.042), 0.104),
        (s * (hw - 0.056), 0.072),
        (s * (hw - 0.056), 0.028),
    ]
    g_hub = [[Vector((px, pr * math.cos(2.0 * math.pi * k / 40.0), pr * math.sin(2.0 * math.pi * k / 40.0)))
              for (px, pr) in hub_prof] for k in range(40)]
    objs.append(create_mesh_object(f"{name_prefix}_Center_Hub",
                                   build_grid_bmesh(g_hub, closed_u=True, closed_v=True),
                                   mat_name="alloy_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=40.0))

    # 5 колодцев + 5 хромированных болтов M12 (5x112 -> R = 0.056 м!)
    for b in range(5):
        ang = 2.0 * math.pi * b / 5.0
        by, bz = 0.056 * math.cos(ang), 0.056 * math.sin(ang)
        objs.append(make_hollow_cylinder(f"{name_prefix}_LugWell_{b+1}", r_outer=0.013, r_inner=0.0085,
                                         depth=0.018, segments=18, axis="X",
                                         location=(s * (hw - 0.020), by, bz),
                                         mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"{name_prefix}_LugBolt_{b+1}", radius=0.0082, depth=0.018,
                                  segments=6, axis="X", location=(s * (hw - 0.018), by, bz),
                                  mat_name="chrome", col=col, parent=parent))

    # Центральный колпачок Mercedes с объёмной хромированной 3D трёхлучевой звездой!
    objs.append(make_cylinder(f"{name_prefix}_CenterCap_Plate", radius=0.036, depth=0.014,
                              segments=28, axis="X", location=(s * (hw - 0.016), 0.0, 0.0),
                              bevel=0.002, mat_name="alloy_silver", col=col, parent=parent))
    _, st_objs = build_mb_star_3d(
        f"{name_prefix}_MB_Star", radius=0.031, thickness=0.006, axis="X",
        location=(s * (hw - 0.0085), 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
        with_ring=True, ring_ratio=0.115, col=col, parent=parent, mat_name="chrome"
    )
    objs.extend(st_objs)

    # 3. ВОСЕМЬ КЛАССИЧЕСКИХ ПЕРЕМЫЧЕК-СПИЦ 8-LOCH («GULLIDECKEL») — оставляют 8 аккуратных окон!
    n_spokes = 8
    for sp in range(n_spokes):
        a_base = 2.0 * math.pi * sp / n_spokes
        ca0, sa0 = math.cos(a_base), math.sin(a_base)
        ty0, tz0 = -sa0, ca0
        g_sp = []
        r_steps = [0.094, 0.110, 0.132, 0.154, 0.172]
        for ir, r in enumerate(r_steps):
            t = ir / (len(r_steps) - 1)
            # Перемычки широкие у ступицы и у обода, с лёгкой талией посередине (формируют овальные отверстия 8-Loch!)
            hw_s = 0.018 + 0.012 * t + (0.008 if ir in (0, 4) else 0.0)
            x_front = s * (hw - 0.017 - 0.002 * math.sin(t * math.pi))
            x_back = s * (hw - 0.036)
            sec = [
                (x_front,              -hw_s * 0.86),
                (x_front + s * 0.0022, -hw_s * 0.45),
                (x_front + s * 0.0022,  hw_s * 0.45),
                (x_front,               hw_s * 0.86),
                (x_front - s * 0.005,   hw_s),
                (x_back,                hw_s * 0.88),
                (x_back,               -hw_s * 0.88),
                (x_front - s * 0.005,  -hw_s),
            ]
            g_sp.append([Vector((px, r * ca0 + pt * ty0, r * sa0 + pt * tz0)) for (px, pt) in sec])
        objs.append(create_mesh_object(f"{name_prefix}_8Loch_Spoke_{sp+1}",
                                       build_grid_bmesh(g_sp, closed_v=True),
                                       mat_name="alloy_silver", col=col, parent=parent,
                                       smooth=True, edge_split_deg=34.0))

    # Ниппель подкачки
    objs.append(make_cylinder(f"{name_prefix}_ValveStem", radius=0.0036, depth=0.020, segments=10,
                              axis="Z", location=(s * (hw - 0.022), 0.0, -(r_in - 0.010)),
                              mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_cylinder(f"{name_prefix}_ValveCap", radius=0.0044, depth=0.008, segments=10,
                              axis="Z", location=(s * (hw - 0.022), 0.0, -(r_in - 0.020)),
                              mat_name="chrome", col=col, parent=parent))
    return objs


def _build_brake_assembly(tag, side, is_front, col_brakes, steer_parent, wheel_spin_parent):
    """
    Дисковые тормоза Mercedes-Benz W202 C 220 CDI:
    - Спереди: вентилируемые диски Ø288x25 мм (с 24 внутренними каналами охлаждения!) + суппорты ATE/Mercedes;
    - Сзади: сплошные диски Ø278x10 мм со встроенным барабаном стояночного тормоза + задние суппорты!
    """
    s = float(side)
    r_disc = 0.144 if is_front else 0.139    # Ø288 мм спереди, Ø278 мм сзади
    th_disc = 0.025 if is_front else 0.011
    x_disc_off = -s * 0.032

    objs = []
    if is_front:
        for dx_f, dtag in [(0.0085, "Out"), (-0.0085, "In")]:
            d_o = make_hollow_cylinder(f"BrakeDisc_{tag}_{dtag}", r_outer=r_disc, r_inner=0.072,
                                       depth=0.008, segments=36, axis="X",
                                       location=(x_disc_off + s * dx_f, 0.0, 0.0),
                                       mat_name="brake_rotor", col=col_brakes, parent=wheel_spin_parent)
            assign_planar_uv(d_o.data, axis="X")
            objs.append(d_o)
        for kv in range(24):
            av = 2.0 * math.pi * kv / 24.0
            objs.append(make_box(f"BrakeDisc_{tag}_Vane_{kv+1}", size=(0.010, 0.062, 0.004),
                                 location=(x_disc_off, 0.108 * math.cos(av), 0.108 * math.sin(av)),
                                 rotation=(av, 0.0, 0.0), mat_name="cast_iron_block",
                                 col=col_brakes, parent=wheel_spin_parent))
    else:
        d_o = make_hollow_cylinder(f"BrakeDisc_{tag}_Solid", r_outer=r_disc, r_inner=0.074,
                                   depth=th_disc, segments=36, axis="X",
                                   location=(x_disc_off, 0.0, 0.0),
                                   mat_name="brake_rotor", col=col_brakes, parent=wheel_spin_parent)
        assign_planar_uv(d_o.data, axis="X")
        objs.append(d_o)

    # Ступичный колпак-барабан (сзади — встроенный барабан стояночного тормоза Mercedes!)
    hat_r = 0.076 if is_front else 0.086
    hat_d = 0.044 if is_front else 0.056
    objs.append(make_cylinder(f"BrakeDisc_{tag}_HubHat", radius=hat_r, depth=hat_d, segments=28,
                              axis="X", location=(x_disc_off + s * 0.012, 0.0, 0.0), bevel=0.004,
                              mat_name="forged_steel", col=col_brakes, parent=wheel_spin_parent))
    objs.append(make_cylinder(f"BrakeDisc_{tag}_CenterSpigot", radius=0.032, depth=0.020, segments=22,
                              axis="X", location=(x_disc_off + s * 0.036, 0.0, 0.0),
                              mat_name="machined_steel", col=col_brakes, parent=wheel_spin_parent))

    # Неподвижные тормозные суппорты + грязевой щиток (привязаны к Steer / кулаку!)
    y_cal = -0.118 if is_front else 0.112
    z_cal = 0.022 if is_front else 0.028
    cal_h = 0.128 if is_front else 0.098
    objs.append(make_box(f"BrakeCaliper_{tag}_Body", size=(0.068 if is_front else 0.054, 0.074, cal_h),
                         location=(x_disc_off - s * 0.008, y_cal, z_cal),
                         rotation=(0.18 if is_front else -0.22, 0.0, 0.0), bevel=0.011, bevel_segs=2,
                         mat_name="caliper_zinc", col=col_brakes, parent=steer_parent))
    objs.append(make_box(f"BrakeCaliper_{tag}_Carrier", size=(0.048, 0.064, cal_h + 0.016),
                         location=(x_disc_off - s * 0.030, y_cal, z_cal),
                         rotation=(0.18 if is_front else -0.22, 0.0, 0.0), bevel=0.006,
                         mat_name="forged_steel", col=col_brakes, parent=steer_parent))
    for dx_p, ptag in [(0.016, "Out"), (-0.016, "In")]:
        objs.append(make_box(f"BrakePad_{tag}_{ptag}", size=(0.012, 0.050, 0.092 if is_front else 0.070),
                             location=(x_disc_off + s * dx_p, y_cal * 0.94, z_cal),
                             rotation=(0.18 if is_front else -0.22, 0.0, 0.0), bevel=0.003,
                             mat_name="friction_pad", col=col_brakes, parent=steer_parent))
    objs.append(make_cylinder(f"BrakeCaliper_{tag}_BleedNipple", radius=0.0042, depth=0.016, segments=10,
                              axis="Z", location=(x_disc_off - s * 0.028, y_cal, z_cal + cal_h * 0.54),
                              mat_name="machined_steel", col=col_brakes, parent=steer_parent))
    objs.append(make_hollow_cylinder(f"BrakeDustShield_{tag}", r_outer=r_disc + 0.012, r_inner=0.056,
                                     depth=0.004, segments=32, axis="X",
                                     location=(x_disc_off - s * 0.028, 0.0, 0.0),
                                     mat_name="chassis_black", col=col_brakes, parent=steer_parent))
    return objs


def build_wheels_and_brakes(root_parent):
    """Собирает все 4 колеса 15" 8-Loch с тормозами + полноразмерную запаску в нише багажника."""
    col_w = get_or_create_collection("05_Wheels_Tires")
    col_b = get_or_create_collection("04_Suspension_Steering_Brakes")

    pivots = {}
    wheel_specs = [
        ("Wheel_FL", -1, True,  (-S.X_WHEEL_F, S.Y_FRONT_AXLE, S.TIRE_RADIUS)),
        ("Wheel_FR",  1, True,  ( S.X_WHEEL_F, S.Y_FRONT_AXLE, S.TIRE_RADIUS)),
        ("Wheel_RL", -1, False, (-S.X_WHEEL_R, S.Y_REAR_AXLE,  S.TIRE_RADIUS)),
        ("Wheel_RR",  1, False, ( S.X_WHEEL_R, S.Y_REAR_AXLE,  S.TIRE_RADIUS)),
    ]
    for wtag, side, is_front, loc in wheel_specs:
        steer_emp = make_empty(f"{wtag}_Steer_Pivot", location=loc, col=col_w, parent=root_parent, size=0.08)
        spin_emp = make_empty(f"{wtag}_Spin_Pivot", location=(0.0, 0.0, 0.0), col=col_w, parent=steer_emp, size=0.06)
        pivots[f"{wtag}_Steer"] = steer_emp
        pivots[f"{wtag}_Spin"] = spin_emp

        _build_tire_mesh(f"{wtag}_Tire_195_65_R15", col_w, spin_emp)
        _build_mb_8loch_rim(f"{wtag}_8Loch", side, col_w, spin_emp)
        _build_brake_assembly(wtag, side, is_front, col_b, steer_emp, spin_emp)

    # Полноразмерная запаска 15" 8-Loch строго внутри штампованной ниши багажника (Y = -1.87, Z = 0.354 -> дно 0.256!)
    sp_piv = make_empty("Spare_Wheel_Pivot", location=(0.0, -1.87, 0.356),
                        rotation=(0.0, -math.pi * 0.5, 0.0), col=col_w, parent=root_parent, size=0.06)
    _build_tire_mesh("Spare_Tire_195_65_R15", col_w, sp_piv)
    _build_mb_8loch_rim("Spare_8Loch", 1, col_w, sp_piv)
    make_cylinder("Spare_Wheel_HoldDown_Bolt", radius=0.022, depth=0.145, segments=16,
                  axis="Z", location=(0.0, -1.87, 0.325), bevel=0.004,
                  mat_name="trim_black_matte", col=col_w, parent=root_parent)

    return pivots
