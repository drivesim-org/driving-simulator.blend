# -*- coding: utf-8 -*-
"""
Колёса и тормозная система BMW 7 Series E38 (1998 Facelift) · 740i:
- Классические 16" многоспицевые литые диски BMW Style 32 (7.5J x 16 ET20, 5x120):
  18 изящных вогнутых радиальных спиц, ступенчатая полка обода, 5 колодцев болтов 5x120,
  круглая 3D-эмблема BMW по центру ступицы, вентиль подкачки;
- Шины 235/60 R16 (Ø688 мм) с реалистичным профилем боковины и дренажными канавками;
- Мощные 4-поршневые фиксированные тормозные суппорты Brembo / BMW спереди
  на вентилируемых дисках Ø324x30 мм (с 28 внутренними каналами охлаждения!)
  и вентилируемые задние тормозные диски Ø312x20 мм со встроенным барабаном ручника;
- Полноразмерная запаска 16" Style 32 строго внутри штампованной ниши багажника!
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
from build_body import build_bmw_roundel_3d


def _build_tire_mesh(name, col, parent):
    """Шина 235/60 R16 (R=0.344 м, W=0.235 м) с продольными канавками и блоками протектора."""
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


def _build_bmw_style32_rim(name_prefix, side, col, parent):
    """
    Классический 16" многоспицевый литой диск BMW Style 32 (Radial-Spoke, 7.5J x 16 ET20, 5x120):
    - Ступенчатая полированная полка обода (deep dish BMW E38 ET20!);
    - 18 тонких вогнутых скульптурных радиальных спиц (монолитно вплавлены в ступицу и обод!);
    - 5 болтов 5x120 в глубоких колодцах + фирменная круглая 3D-эмблема BMW по центру!
    """
    objs = []
    r_out = S.RIM_RADIUS          # 0.218 м
    r_in = S.RIM_INNER_RADIUS     # 0.198 м
    hw = 0.100                    # полуширина диска 7.5J
    s = float(side)

    # 1. Ступенчатый обод с характерной полочкой BMW Style 32
    rim_prof = [
        (s * hw,             r_out),
        (s * (hw - 0.012),   r_out),
        (s * (hw - 0.024),   r_out - 0.012),
        (s * (hw - 0.036),   r_in + 0.004),
        (s * (hw - 0.056),   r_in),
        (s * (-hw + 0.045),  r_in),
        (s * (-hw + 0.015),  r_out - 0.012),
        (s * (-hw),          r_out),
        (s * (-hw),          r_out - 0.012),
        (s * (-hw + 0.026),  r_in - 0.008),
        (s * (hw - 0.032),   r_in - 0.008),
        (s * (hw - 0.012),   r_out - 0.017),
        (s * hw,             r_out - 0.007),
    ]
    n_ang = 56
    g_rim = [[Vector((px, pr * math.cos(2.0 * math.pi * k / n_ang), pr * math.sin(2.0 * math.pi * k / n_ang)))
              for (px, pr) in rim_prof] for k in range(n_ang)]
    objs.append(create_mesh_object(f"{name_prefix}_Rim_Barrel",
                                   build_grid_bmesh(g_rim, closed_u=True, closed_v=True),
                                   mat_name="alloy_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=36.0))

    # 2. Утопленная конусная ступица под 5x120 (R_pcd = 60 мм!)
    hub_prof = [
        (s * (hw - 0.032), 0.030),
        (s * (hw - 0.038), 0.036),
        (s * (hw - 0.042), 0.070),
        (s * (hw - 0.028), 0.084),
        (s * (hw - 0.052), 0.086),
        (s * (hw - 0.064), 0.066),
        (s * (hw - 0.064), 0.028),
    ]
    g_hub = [[Vector((px, pr * math.cos(2.0 * math.pi * k / 40.0), pr * math.sin(2.0 * math.pi * k / 40.0)))
              for (px, pr) in hub_prof] for k in range(40)]
    objs.append(create_mesh_object(f"{name_prefix}_Center_Hub",
                                   build_grid_bmesh(g_hub, closed_u=True, closed_v=True),
                                   mat_name="alloy_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=40.0))

    # 5 колодцев + 5 хромированных болтов M12 (5x120 -> R = 0.060 м!)
    for b in range(5):
        ang = 2.0 * math.pi * b / 5.0
        by, bz = 0.058 * math.cos(ang), 0.058 * math.sin(ang)
        objs.append(make_hollow_cylinder(f"{name_prefix}_LugWell_{b+1}", r_outer=0.014, r_inner=0.009,
                                         depth=0.016, segments=18, axis="X",
                                         location=(s * (hw - 0.038), by, bz),
                                         mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"{name_prefix}_LugBolt_{b+1}", radius=0.0085, depth=0.018,
                                  segments=6, axis="X", location=(s * (hw - 0.036), by, bz),
                                  mat_name="chrome", col=col, parent=parent))

    # Фирменный ступичный колпачок с круглой 3D-эмблемой BMW!
    x_cap = s * (hw - 0.032)
    _, r_objs = build_bmw_roundel_3d(
        f"{name_prefix}_BMW_Cap", radius=0.033, thickness=0.009, axis="X",
        location=(x_cap, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
        col=col, parent=parent, flip_uv_x=(side < 0), flip_uv_y=False
    )
    objs.extend(r_objs)

    # 3. ВОСЕМНАДЦАТЬ скульптурных вогнутых радиальных спиц BMW Style 32!
    n_spokes = 18
    for sp in range(n_spokes):
        a_base = 2.0 * math.pi * sp / n_spokes
        ca0, sa0 = math.cos(a_base), math.sin(a_base)
        ty0, tz0 = -sa0, ca0
        g_sp = []
        r_steps = [0.066, 0.084, 0.120, 0.160, 0.192, 0.206]
        for ir, r in enumerate(r_steps):
            t = ir / (len(r_steps) - 1)
            # Элегантный тонкий профиль спицы Style 32 (чуть шире у ступицы и у обода, вогнутый изгиб наружу!)
            hw_s = 0.0068 + 0.0022 * ((t - 0.45) ** 2) * 4.0 + (0.0025 if ir == 5 else 0.0)
            # Вогнутый профиль: от глубокой ступицы (hw-0.032) плавно выгибается наружу (hw-0.019) к полке обода!
            x_front = s * (hw - 0.032 + 0.013 * (t ** 0.78) - 0.011 * (t ** 3.2))
            x_back = s * (hw - 0.048 - 0.008 * (t ** 1.8))
            sec = [
                (x_front,              -hw_s * 0.78),
                (x_front + s * 0.0014, -hw_s * 0.35),
                (x_front + s * 0.0014,  hw_s * 0.35),
                (x_front,               hw_s * 0.78),
                (x_front - s * 0.004,   hw_s),
                (x_back,                hw_s * 0.85),
                (x_back,               -hw_s * 0.85),
                (x_front - s * 0.004,  -hw_s),
            ]
            g_sp.append([Vector((px, r * ca0 + pt * ty0, r * sa0 + pt * tz0)) for (px, pt) in sec])
        objs.append(create_mesh_object(f"{name_prefix}_Style32_Spoke_{sp+1}",
                                       build_grid_bmesh(g_sp, closed_v=True),
                                       mat_name="alloy_silver", col=col, parent=parent,
                                       smooth=True, edge_split_deg=34.0))

    # Ниппель подкачки
    objs.append(make_cylinder(f"{name_prefix}_ValveStem", radius=0.0038, depth=0.022, segments=10,
                              axis="Z", location=(s * (hw - 0.028), 0.0, -(r_in - 0.010)),
                              mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_cylinder(f"{name_prefix}_ValveCap", radius=0.0046, depth=0.008, segments=10,
                              axis="Z", location=(s * (hw - 0.028), 0.0, -(r_in - 0.022)),
                              mat_name="chrome", col=col, parent=parent))
    return objs


def _build_brake_assembly(tag, side, is_front, col_brakes, steer_parent, wheel_spin_parent):
    """
    Тормозная система BMW E38 740i:
    - Спереди: мощные 4-поршневые фиксированные алюминиевые суппорты Brembo/BMW +
      вентилируемые диски Ø324x30 мм с 28 внутренними каналами охлаждения!
    - Сзади: вентилируемые диски Ø312x20 мм с барабаном стояночного тормоза внутри ступицы + суппорты!
    """
    s = float(side)
    r_disc = 0.162 if is_front else 0.154    # Ø324 мм спереди, Ø308 мм сзади!
    th_disc = 0.030 if is_front else 0.020   # Вентилируемые и спереди, и сзади!
    x_disc_off = -s * 0.034

    # 1. Вентилируемые тормозные диски (две щёки + 28 радиальных вентиляционных рёбер!)
    half_gap = 0.010 if is_front else 0.006
    cheek_th = 0.008 if is_front else 0.006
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

    # Центральная шляпка диска (сзади увеличенная под встроенный барабан ручника BMW!)
    make_cylinder(f"Brake_Rotor_Hat_{tag}", radius=0.082 if is_front else 0.092, depth=0.044,
                  segments=28, axis="X", location=(x_disc_off + s * 0.012, 0.0, 0.0), bevel=0.003,
                  mat_name="forged_steel", col=col_brakes, parent=wheel_spin_parent)

    # 2. Неподвижный защитный пыльник диска
    make_cylinder(f"Brake_DustShield_{tag}", radius=r_disc + 0.012, depth=0.003, segments=36, axis="X",
                  location=(x_disc_off - s * 0.025, 0.0, 0.0),
                  mat_name="chassis_black", col=col_brakes, parent=steer_parent)

    # 3. Тормозной суппорт: СПЕРЕДИ мощный 4-поршневой фиксированный Brembo / BMW (два оппозитных поршня с каждой стороны!),
    #    СЗАДИ компактный плавающий суппорт ATE/BMW!
    y_cal = (0.122 if is_front else -0.114)
    z_cal = 0.022 if is_front else 0.028
    sgn_y = 1.0 if is_front else -1.0

    if is_front:
        # 4-поршневой моноблочный суппорт Brembo / BMW E38 (массивный тёмно-антрацитовый алюминий с 4 цилиндрами!)
        body_o = make_box(f"Brake_Brembo4Pot_Body_{tag}", size=(0.086, 0.072, 0.156),
                          location=(x_disc_off, y_cal + sgn_y * 0.006, z_cal),
                          bevel=0.016, bevel_segs=3, mat_name="brake_caliper", col=col_brakes, parent=steer_parent)
        add_subsurf(body_o, 1, 1)
        # 4 выступающих цилиндра поршней (2 снаружи + 2 внутри — безошибочный облик 4-поршневого Brembo!)
        for x_p_side, xs_tag in [(-1, "In"), (1, "Out")]:
            for dz_p, zp_tag in [(-0.036, "Bot"), (0.036, "Top")]:
                make_cylinder(f"Brake_Brembo_Piston_{tag}_{xs_tag}_{zp_tag}", radius=0.021, depth=0.026,
                              segments=20, axis="X",
                              location=(x_disc_off + x_p_side * 0.038, y_cal, z_cal + dz_p), bevel=0.004,
                              mat_name="brake_caliper", col=col_brakes, parent=steer_parent)
        # 2 хромированных стяжных мостовых болта + штуцер прокачки + перепускная трубка Brembo
        for dz_b, btag in [(-0.056, "Bot"), (0.056, "Top")]:
            make_cylinder(f"Brake_Brembo_TieBolt_{tag}_{btag}", radius=0.0055, depth=0.092, segments=8,
                          axis="X", location=(x_disc_off, y_cal + 0.022, z_cal + dz_b),
                          mat_name="chrome", col=col_brakes, parent=steer_parent)
        make_cylinder(f"Brake_Bleeder_Nipple_{tag}", radius=0.0045, depth=0.018, segments=10,
                      axis="Z", location=(x_disc_off - s * 0.032, y_cal, z_cal + 0.084),
                      mat_name="rubber_black", col=col_brakes, parent=steer_parent)
    else:
        for dz_arm in [-0.032, 0.032]:
            arm_o = make_box(f"Brake_Caliper_Bridge_{tag}_{int(dz_arm*1000)}",
                             size=(0.062, 0.060, 0.026),
                             location=(x_disc_off + s * 0.002, y_cal + sgn_y * 0.010, z_cal + dz_arm),
                             bevel=0.008, bevel_segs=3, mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)
            add_subsurf(arm_o, 1, 1)
        make_box(f"Brake_Caliper_OuterFace_{tag}", size=(0.018, 0.054, 0.096),
                 location=(x_disc_off + s * (th_disc * 0.5 + 0.020), y_cal - sgn_y * 0.004, z_cal),
                 bevel=0.007, bevel_segs=3, mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)
        make_cylinder(f"Brake_Caliper_PistonHousing_{tag}", radius=0.024, depth=0.048, segments=20, axis="X",
                      location=(x_disc_off - s * 0.034, y_cal, z_cal), bevel=0.005,
                      mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)

    # Внутренняя и наружная тормозные колодки
    for p_side, p_tag in [(-1, "In"), (1, "Out")]:
        make_box(f"Brake_Pad_{tag}_{p_tag}", size=(0.012, 0.060, 0.092 if is_front else 0.074),
                 location=(x_disc_off + p_side * (th_disc * 0.5 + 0.007), y_cal - sgn_y * 0.004, z_cal),
                 bevel=0.002, mat_name="friction_pad", col=col_brakes, parent=steer_parent)


def build_wheels_and_brakes(root_parent):
    """4 колеса BMW Style 32 (235/60 R16), 4-поршневые передние и вентилируемые задние тормоза + запаска."""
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
        _build_bmw_style32_rim(f"Wheel_{tag}", side, col_wheels, spin_emp)
        _build_brake_assembly(tag, side, is_front, col_brakes, steer_emp, spin_emp)
        wheel_pivots[tag] = (steer_emp, spin_emp)

    # Полноразмерная запаска 16" Style 32 строго внутри штампованной ниши багажника (Y = -2.06, Z = 0.382)!
    spare_emp = make_empty("Spare_Wheel_Trunk", location=(0.0, -2.06, 0.382),
                           rotation=(0.0, -math.pi / 2.0, 0.0), col=col_wheels,
                           parent=root_parent, size=0.10)
    _build_tire_mesh("Spare_Tire", col_wheels, spare_emp)
    _build_bmw_style32_rim("Spare_Wheel", 1, col_wheels, spare_emp)

    return wheel_pivots
