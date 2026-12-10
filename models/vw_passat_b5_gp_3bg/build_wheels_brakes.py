# -*- coding: utf-8 -*-
"""
Колёса и тормозная система VW Passat B5 GP (3BG, 10/2000) Highline:
- Оригинальные 16" диски VW Road America (7J x 16 ET37, 5x112, ЦО 57.1 мм):
  7 широких сдвоенных спиц с продольной канавкой, ступичный колпачок VW, 5 колёсных болтов M14, вентиль;
- Шины 205/55 R16 с реалистичным скруглённым профилем боковины, продольными канавками и блоками протектора;
- Вентилируемые передние тормозные диски 288x25 мм (с внутренними каналами охлаждения!) и задние 245x10 мм;
- Тормозные суппорты ATE (передние) и Lucas (задние с приводом ручника), тормозные колодки, защитные кожухи (пыльники) и ступицы;
- Полноразмерная запаска 16" в нише багажника!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_cylinder, make_hollow_cylinder, make_box, build_grid_bmesh,
    make_tube_along_points, add_subsurf, assign_planar_uv,
)


def _build_tire_mesh(name, col, parent):
    """Строит реалистичную шину 205/55 R16 с продольными дренажными канавками и шашками протектора."""
    r_rim = S.RIM_RADIUS - 0.004   # 0.210 м
    r_out = S.TIRE_RADIUS          # 0.316 м
    hw = S.TIRE_WIDTH / 2.0        # 0.1025 м

    # Профиль сечения шины (x — ширина, r — радиус) от внутреннего борта через протектор к наружному
    prof = [
        (-hw * 0.86, r_rim - 0.004),
        (-hw * 0.96, r_rim + 0.018),
        (-hw * 1.03, r_rim + 0.052),
        (-hw * 0.99, r_out - 0.016),
        (-hw * 0.86, r_out),
        (-hw * 0.52, r_out + 0.002),
        (-hw * 0.44, r_out - 0.006),  # Продольная дренажная канавка 1
        (-hw * 0.36, r_out + 0.002),
        (-hw * 0.06, r_out + 0.0025),
        ( 0.00,      r_out - 0.006),  # Центральная дренажная канавка 2
        ( hw * 0.06, r_out + 0.0025),
        ( hw * 0.36, r_out + 0.002),
        ( hw * 0.44, r_out - 0.006),  # Продольная дренажная канавка 3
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
        # Небольшая модуляция высоты протектора для ламелей
        tread_mod = 0.0018 if (k % 2 == 0) else 0.0
        row = []
        for idx, (px, pr) in enumerate(prof):
            rr = pr + (tread_mod if 4 <= idx <= 14 and idx not in (6, 9, 12) else 0.0)
            row.append(Vector((px, rr * ca, rr * sa)))
        grid.append(row)

    bm = build_grid_bmesh(grid, closed_u=True, closed_v=True)
    return create_mesh_object(name, bm, mat_name="tire_rubber", col=col, parent=parent,
                              smooth=True, edge_split_deg=48.0)


def _build_road_america_rim(name_prefix, side, col, parent):
    """
    Строит музейный 16-дюймовый литой диск VW Road America (3B0 601 025 L, 7J x 16 ET37):
    - Внешний и внутренний обод с полированной фаской-закраиной;
    - Конусная утопленная центральная чаша с 5 глубокими колодцами под болты 5x112 и 3D-эмблемой VW;
    - 7 объёмных скульптурных сдвоенных спиц (вплавляются строго ВНУТРЬ полки обода без торчащих концов!)
      с характерным расширением к ободу, центральной прорезью и плавным Subsurf-скруглением;
    - Ниппель подкачки шины с колпачком.
    side: -1 (левое колесо, наружная сторона -X), +1 (правое колесо, наружная сторона +X).
    """
    objs = []
    r_out = S.RIM_RADIUS          # 0.214 м
    r_in = S.RIM_INNER_RADIUS     # 0.194 м
    hw = 0.092                    # полуширина диска ~7J
    s = float(side)

    # 1. Профиль обода (бочка диска с чёткой ступенькой-полкой для посадки спиц!)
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

    # 2. Скульптурная конусная центральная ступица (утопленная чаша 5x112!)
    hub_prof = [
        (s * (hw - 0.016), 0.032),
        (s * (hw - 0.024), 0.036),
        (s * (hw - 0.028), 0.068),  # площадка вокруг 5 болтов
        (s * (hw - 0.017), 0.082),  # приподнятый бортик, откуда выходят 7 сдвоенных спиц!
        (s * (hw - 0.044), 0.084),
        (s * (hw - 0.056), 0.066),
        (s * (hw - 0.056), 0.030),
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

    # 5 глубоких тёмных колодцев + 5 хромированных колёсных болтов M14 (5x112, R=56 мм)
    for b in range(5):
        ang = 2.0 * math.pi * b / 5.0
        by, bz = 0.054 * math.cos(ang), 0.054 * math.sin(ang)
        # Тёмный колодец вокруг болта (визуальная глубина!)
        objs.append(make_hollow_cylinder(f"{name_prefix}_LugWell_{b+1}", r_outer=0.0145, r_inner=0.0095,
                                         depth=0.014, segments=18, axis="X",
                                         location=(s * (hw - 0.024), by, bz),
                                         mat_name="cast_iron_block", col=col, parent=parent))
        objs.append(make_cylinder(f"{name_prefix}_LugBolt_{b+1}", radius=0.0088, depth=0.016,
                                  segments=6, axis="X", location=(s * (hw - 0.023), by, bz),
                                  mat_name="chrome", col=col, parent=parent))

    # Центральный выпуклый колпачок VW с настоящим рельефным 3D-логотипом VW!
    x_cap = s * (hw - 0.018)
    objs.append(make_cylinder(f"{name_prefix}_VW_CenterCap", radius=0.032, depth=0.008, segments=32,
                              axis="X", location=(x_cap, 0.0, 0.0), bevel=0.002,
                              mat_name="gloss_black", col=col, parent=parent))
    objs.append(make_hollow_cylinder(f"{name_prefix}_VW_CapRing", r_outer=0.030, r_inner=0.0245,
                                     depth=0.005, segments=32, axis="X",
                                     location=(x_cap + s * 0.003, 0.0, 0.0),
                                     mat_name="chrome", col=col, parent=parent))
    for (p1, p2) in [
        ((-0.015,  0.018), (-0.006, -0.018)), ((-0.006, -0.018), ( 0.000, -0.002)),
        (( 0.000, -0.002), ( 0.006, -0.018)), (( 0.006, -0.018), ( 0.015,  0.018)),
        ((-0.009,  0.020), ( 0.000,  0.004)), (( 0.000,  0.004), ( 0.009,  0.020)),
    ]:
        pts_vw = [
            Vector((x_cap + s * 0.0045, p1[0], p1[1])),
            Vector((x_cap + s * 0.0045, p2[0], p2[1])),
        ]
        objs.append(make_tube_along_points(f"{name_prefix}_VW_CapStroke", pts_vw, radius=0.0022,
                                           segments=6, samples=3, mat_name="chrome", col=col, parent=parent))

    # 3. Семь широких плоских литых сдвоенных спиц Road America (монолитно вплавляются в ступицу и обод!)
    for sp in range(7):
        a_base = 2.0 * math.pi * sp / 7.0
        ca0, sa0 = math.cos(a_base), math.sin(a_base)
        ty0, tz0 = -sa0, ca0

        for idx_sub, side_sp in enumerate([-1.0, 1.0]):
            g_sp = []
            # От глубокой посадки внутри ступицы (0.062) до глубокого вплавления ВНУТРЬ полки обода (0.203)!
            r_steps = [0.062, 0.078, 0.115, 0.155, 0.188, 0.203]
            for ir, r in enumerate(r_steps):
                t = ir / (len(r_steps) - 1)
                off_c = side_sp * (0.0155 + 0.0055 * t)
                # Широкий плоский литой профиль спицы Road America (с плавным расширением в «лапу» у обода!)
                hw_s = 0.0098 + 0.0046 * (t ** 1.15) + (0.004 if ir == 5 else 0.0)
                # Спица плавно заглубляется внутрь обода на внешнем конце — 100% монолит без «трубочек»!
                x_front = s * (hw - 0.017 + 0.003 * math.sin(t * math.pi) - 0.010 * (t ** 2.6))
                x_back = s * (hw - 0.032 - 0.010 * (t ** 2.0))
                # 8-точечное плоское литое сечение с чёткими фасками (сохраняет плоскую грань при Subsurf!)
                sec = [
                    (x_front,               off_c - hw_s * 0.85),
                    (x_front + s * 0.0012,  off_c - hw_s * 0.45),
                    (x_front + s * 0.0012,  off_c + hw_s * 0.45),
                    (x_front,               off_c + hw_s * 0.85),
                    (x_front - s * 0.004,   off_c + hw_s),
                    (x_back,                off_c + hw_s * 0.86),
                    (x_back,                off_c - hw_s * 0.86),
                    (x_front - s * 0.004,   off_c - hw_s),
                ]
                row = [
                    Vector((px, r * ca0 + pt * ty0, r * sa0 + pt * tz0))
                    for (px, pt) in sec
                ]
                g_sp.append(row)
            sp_obj = create_mesh_object(f"{name_prefix}_Spoke_{sp+1}_{idx_sub+1}",
                                        build_grid_bmesh(g_sp, closed_v=True),
                                        mat_name="alloy_silver", col=col, parent=parent,
                                        smooth=True, edge_split_deg=34.0)
            objs.append(sp_obj)

    # Ниппель подкачки шины с хромированным колпачком
    objs.append(make_cylinder(f"{name_prefix}_ValveStem", radius=0.0038, depth=0.022, segments=10,
                              axis="Z", location=(s * (hw - 0.026), 0.0, -(r_in - 0.010)),
                              mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_cylinder(f"{name_prefix}_ValveCap", radius=0.0046, depth=0.008, segments=10,
                              axis="Z", location=(s * (hw - 0.026), 0.0, -(r_in - 0.022)),
                              mat_name="chrome", col=col, parent=parent))
    return objs


def _build_brake_assembly(tag, side, is_front, wheel_pos, col_brakes, steer_parent, wheel_spin_parent):
    """
    Строит детальный тормозной узел:
    - Тормозной диск (вращается вместе с колесом!): передний 288 мм вентилируемый с рёбрами, задний 245 мм;
    - Ступица и подшипник;
    - Неподвижный защитный пыльник диска;
    - Тормозной суппорт ATE/Lucas (крепится к кулаку/балке!) + 2 тормозные колодки + тормозной шланг!
    """
    s = float(side)
    r_disc = 0.144 if is_front else 0.1225   # 288 мм спереди, 245 мм сзади!
    th_disc = 0.025 if is_front else 0.010   # 25 мм вентилируемый спереди, 10 мм сзади!
    x_disc_off = -s * 0.028                  # смещение плоскости диска внутрь от центра колеса

    # 1. Тормозной диск (родитель — wheel_spin_parent, чтобы крутился с колесом!)
    if is_front:
        # Две фрикционные щёки + 24 внутренних вентиляционных ребра охлаждения!
        for d_off, d_lbl in [(-0.009, "In"), (0.009, "Out")]:
            d_obj = make_hollow_cylinder(f"Brake_Rotor_{tag}_{d_lbl}", r_outer=r_disc, r_inner=0.072,
                                         depth=0.007, segments=40, axis="X",
                                         location=(x_disc_off + d_off, 0.0, 0.0),
                                         mat_name="brake_rotor", col=col_brakes, parent=wheel_spin_parent)
            assign_planar_uv(d_obj.data, axis="X")
        # Вентиляционные лопатки между щёками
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

    # Центральная шляпка тормозного диска + ступичный фланец
    make_cylinder(f"Brake_Rotor_Hat_{tag}", radius=0.074, depth=0.036, segments=28, axis="X",
                  location=(x_disc_off + s * 0.012, 0.0, 0.0), bevel=0.003,
                  mat_name="forged_steel", col=col_brakes, parent=wheel_spin_parent)

    # 2. Неподвижный защитный пыльник тормозного диска (крепится к steer_parent!)
    make_cylinder(f"Brake_DustShield_{tag}", radius=r_disc + 0.012, depth=0.003, segments=32, axis="X",
                  location=(x_disc_off - s * 0.022, 0.0, 0.0),
                  mat_name="chassis_black", col=col_brakes, parent=steer_parent)

    # 3. Скульптурный тормозной суппорт ATE (спереди) / Lucas (сзади) — вместо плоского куба!
    # Изогнутая по дуге тормозного диска скоба + два «пальца» захвата + прижимная пружина ATE + цилиндр!
    y_cal = (0.108 if is_front else -0.096)
    z_cal = 0.024 if is_front else 0.032
    sgn_y = 1.0 if is_front else -1.0
    h_cal = 0.118 if is_front else 0.092
    # Наружный мост суппорта (с вырезом посередине под пружину ATE и обзором колодки!)
    for dz_arm in [-h_cal * 0.28, h_cal * 0.28]:
        arm_o = make_box(f"Brake_Caliper_Bridge_{tag}_{int(dz_arm*1000)}",
                         size=(0.064 if is_front else 0.052, 0.058, 0.028 if is_front else 0.022),
                         location=(x_disc_off + s * 0.002, y_cal + sgn_y * 0.010, z_cal + dz_arm),
                         bevel=0.008, bevel_segs=3, mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)
        add_subsurf(arm_o, 1, 1)
    # Наружная перемычка и направляющая скоба суппорта
    make_box(f"Brake_Caliper_OuterFace_{tag}",
             size=(0.018, 0.052, h_cal * 0.88),
             location=(x_disc_off + s * (th_disc * 0.5 + 0.020), y_cal - sgn_y * 0.004, z_cal),
             bevel=0.007, bevel_segs=3, mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)
    # Фирменная стальная проволочная пружина ATE на наружной стороне переднего суппорта!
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
    # Тормозной цилиндр суппорта (с внутренней стороны) + штуцер прокачки с чёрным колпачком
    make_cylinder(f"Brake_Caliper_PistonHousing_{tag}", radius=0.029 if is_front else 0.022,
                  depth=0.048, segments=22, axis="X",
                  location=(x_disc_off - s * 0.036, y_cal, z_cal), bevel=0.005,
                  mat_name="cast_aluminum", col=col_brakes, parent=steer_parent)
    make_cylinder(f"Brake_Bleeder_Nipple_{tag}", radius=0.0045, depth=0.018, segments=10,
                  axis="Z", location=(x_disc_off - s * 0.038, y_cal, z_cal + 0.036),
                  mat_name="rubber_black", col=col_brakes, parent=steer_parent)
    # Внешняя и внутренняя тормозные колодки (тёмный фрикционный слой + стальная пластина!)
    for p_side, p_tag in [(-1, "In"), (1, "Out")]:
        make_box(f"Brake_Pad_{tag}_{p_tag}", size=(0.011, 0.054, 0.072),
                 location=(x_disc_off + p_side * (th_disc * 0.5 + 0.007), y_cal - sgn_y * 0.005, z_cal),
                 bevel=0.002, mat_name="friction_pad", col=col_brakes, parent=steer_parent)


def build_wheels_and_brakes(root_parent):
    """Создаёт 4 колеса (на пивотах поворота и вращения), все 4 тормозных узла и запаску в багажнике."""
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
        # Пивот поворота руля (для передних) / крепления кулака (для задних)
        steer_emp = make_empty(f"Wheel_SteerPivot_{tag}", location=pos, col=col_wheels,
                               parent=root_parent, size=0.14)
        # Пивот вращения колеса (вокруг локальной оси X!)
        spin_emp = make_empty(f"Wheel_SpinPivot_{tag}", location=(0, 0, 0), col=col_wheels,
                              parent=steer_emp, size=0.12)
        _build_tire_mesh(f"Tire_{tag}", col_wheels, spin_emp)
        _build_road_america_rim(f"Wheel_{tag}", side, col_wheels, spin_emp)
        _build_brake_assembly(tag, side, is_front, pos, col_brakes, steer_emp, spin_emp)
        wheel_pivots[tag] = (steer_emp, spin_emp)

    # Полноразмерное запасное колесо строго ВНУТРИ штампованной конусной ниши (лицевой стороной диска ВВЕРХ!)
    spare_emp = make_empty("Spare_Wheel_Trunk", location=(0.0, -1.78, 0.372),
                           rotation=(0.0, -math.pi / 2.0, 0.0), col=col_wheels,
                           parent=root_parent, size=0.10)
    _build_tire_mesh("Spare_Tire", col_wheels, spare_emp)
    _build_road_america_rim("Spare_Wheel", 1, col_wheels, spare_emp)

    return wheel_pivots
