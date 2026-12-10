# -*- coding: utf-8 -*-
"""
Модуль кузовных панелей, сиденья и классической оптики дорожного мотоцикла 650cc
(`generic_motorcycle`, DriveSim Moto DS-650) в нейтральном учебном окрасе DriveSim Moto:
1. Скульптурный каплевидный топливный бак Polarweiß + синяя полоса DriveSim + деколи `DriveSim.org`
   + авиационная алюминиевая пробка горловины на заднем шарнире (`Tank_Pivot`, `open_hood` +42°).
2. Двухуровневое чёрное кожаное сиденье со строчкой и ремнём пассажира на заднем шарнире
   (`Seat_Pivot`, `open_trunk` +48° с полным доступом к АКБ 12V, предохранителям и инструментам!).
3. Обтекаемый пластиковый хвост Polarweiß с синими полосами, деколями `DS-650`, боковыми накладками,
   хромированными поручнями пассажира и компактным багажником с учебной табличкой `Driving School`.
4. Переднее крыло Polarweiß с синей полоской (на `Steer_Turn_Pivot`), задний брызговик
   с немецким квадратным мото-номером `DS M 650`, подсветкой и катафотом.
5. Классическая оптика: большая круглая хромированная фара Ø186 мм с параболическим рефлектором,
   лампой H4 и рифлёным стеклом, 4 оранжевых поворотника на резиновых ножках, задний рубиновый фонарь.
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_beam, make_rod,
    make_cylinder, make_hollow_cylinder, make_sphere, make_tube_along_points,
    make_extruded_polygon_2d, make_sculpted_loft, make_uv_plate,
    create_mesh_object, assign_planar_uv, assign_box_uv,
)


def _tank_profile_params(t):
    """
    Возвращает (y_world, half_w, z_bot, z_top, knee_indent) для сечения топливного бака
    при t in [0.0 (зад у сиденья, Y=-0.165) .. 1.0 (перед у рулевой колонки, Y=+0.345)].
    """
    y = -0.165 + t * 0.510
    # Классический каплевидный силуэт: узко у седла, широкая «грудь» при t~0.68, округлое сужение к вилке
    if t < 0.12:
        u = t / 0.12
        hw = 0.088 + 0.036 * math.sin(u * math.pi * 0.5)
    elif t < 0.72:
        u = (t - 0.12) / 0.60
        hw = 0.124 + 0.068 * math.sin(u * math.pi * 0.68)
    else:
        u = (t - 0.72) / 0.28
        hw = 0.190 * (1.0 - 0.62 * (u ** 1.65))

    # Высота верха бака: плавно поднимается от уровня седла (0.815) до высокой округлой вершины (0.992)
    z_top = 0.812 + 0.180 * (math.sin(min(1.0, t * 1.18) * math.pi * 0.5) ** 0.85)
    if t > 0.82:
        u = (t - 0.82) / 0.18
        z_top -= 0.072 * (u ** 1.9)

    # Нижняя линия бака: мускулисто обнимает верхние трубы дуплексной рамы над двигателем!
    z_bot = 0.720 + 0.044 * t - 0.032 * (t ** 2)
    if t > 0.85:
        z_bot += 0.028 * ((t - 0.85) / 0.15) ** 1.5

    # Выемки под колени мотоциклиста (knee indents) в задне-средней зоне бака (t = 0.15..0.58)
    if 0.12 < t < 0.60:
        ki = math.sin(((t - 0.12) / 0.48) * math.pi) * 0.022
    else:
        ki = 0.0

    return y, hw, z_bot, z_top, ki


def _build_curved_tank_decal(name, side_sgn, tank_pivot, col):
    """Создаёт изогнутую строго по боковой поверхности бака деколь `DriveSim.org · DS-650` (0 зазора!)."""
    bm = bmesh.new()
    nu = 14
    nv = 6
    t_min, t_max = 0.36, 0.84
    a_min, a_max = 0.18, 0.62  # верхне-боковой сектор бака (в радианах от горизонтали вверх)

    grid = []
    for iu in range(nu):
        u = iu / (nu - 1)
        t = t_min + u * (t_max - t_min)
        y_w, hw, z_bot, z_top, ki = _tank_profile_params(t)
        zc = 0.5 * (z_bot + z_top)
        hz = 0.5 * (z_top - z_bot)
        row = []
        for iv in range(nv):
            v = iv / (nv - 1)
            ang = a_min + v * (a_max - a_min)
            ca, sa = math.cos(ang), math.sin(ang)
            # Точка на том же профиле бака + 1.5 мм наружу (и без пересечения/зазора!)
            r_x = hw - ki * math.exp(-((ang - 0.12) / 0.35) ** 2)
            x_w = side_sgn * (r_x * (ca ** 0.85) + 0.0018)
            z_w = zc + hz * math.sin(ang) + 0.0012
            row.append(bm.verts.new((x_w, y_w - S.Y_TANK_PIVOT, z_w - S.Z_TANK_PIVOT)))
        grid.append(row)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for iu in range(nu - 1):
        for iv in range(nv - 1):
            v00 = grid[iu][iv]
            v10 = grid[iu + 1][iv]
            v11 = grid[iu + 1][iv + 1]
            v01 = grid[iu][iv + 1]
            # Для левого борта (-X): наблюдатель смотрит с -X -> слева +Y (u=1->0), справа -Y (u=0->1)!
            # Для правого борта (+X): наблюдатель смотрит с +X -> слева -Y (u=0), справа +Y (u=1)!
            u0 = iu / (nu - 1)
            u1 = (iu + 1) / (nu - 1)
            v0 = iv / (nv - 1)
            v1 = (iv + 1) / (nv - 1)
            if side_sgn < 0:
                f = bm.faces.new((v00, v10, v11, v01))
                uvs = [(1.0 - u0, v0), (1.0 - u1, v0), (1.0 - u1, v1), (1.0 - u0, v1)]
            else:
                f = bm.faces.new((v10, v00, v01, v11))
                uvs = [(u1, v0), (u0, v0), (u0, v1), (u1, v1)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    return create_mesh_object(name, bm, mat_name="decal_tank_drivesim", col=col, parent=tank_pivot, smooth=True)


def build_body_and_optics(root, frame_pivots):
    col_body   = get_or_create_collection("05_Body_Tank_Seat_Tail")
    col_optics = get_or_create_collection("06_Optics_Plate_SchoolSign")

    steer_turn = frame_pivots["Steer_Turn"]
    pivots = {}

    # =========================================================================
    # 1. ШАРНИРНЫЙ СКУЛЬПТУРНЫЙ ТОПЛИВНЫЙ БАК (`Tank_Pivot`, `open_hood` +42°)
    # =========================================================================
    # Кронштейн шарнира на поперечине рамы (неподвижная часть!)
    make_box("Tank_FrameHingeMount", size=(0.088, 0.036, 0.068),
             location=(0.0, S.Y_TANK_PIVOT, S.Z_TANK_PIVOT - 0.025), bevel=0.004,
             mat_name="frame_graphite", col=col_body, parent=root)

    tank_piv = make_empty(
        "Tank_Pivot", location=(0.0, S.Y_TANK_PIVOT, S.Z_TANK_PIVOT),
        col=col_body, parent=root, size=0.05
    )
    pivots["Tank"] = tank_piv

    # Скульптурный каплевидный 3D-лофт бака Polarweiß (18 сечений × 28 точек в кольце!)
    n_slices = 18
    n_ring = 28
    rings_tank = []
    for i in range(n_slices):
        t = i / (n_slices - 1)
        y_w, hw, z_bot, z_top, ki = _tank_profile_params(t)
        zc = 0.5 * (z_bot + z_top)
        hz = 0.5 * (z_top - z_bot)
        ring = []
        for k in range(n_ring):
            ang = 2.0 * math.pi * k / n_ring  # 0=+X, pi/2=+Z (верх), pi=-X, 3pi/2=-Z (низ)
            ca, sa = math.cos(ang), math.sin(ang)
            if sa >= 0.0:
                # Верхняя купольная полудуга с выемками под колени в нижней части боков
                eff_hw = hw - ki * math.exp(-((abs(sa) - 0.14) / 0.34) ** 2)
                x = eff_hw * (1.0 if ca >= 0 else -1.0) * (abs(ca) ** 0.85)
                z = zc + hz * sa
            else:
                # Нижняя приплюснутая грань бака с лёгким центральным туннелем над хребтом рамы
                x = hw * 0.94 * ca
                tunnel = 0.024 * math.exp(-((ca / 0.38) ** 2))
                z = zc + hz * (0.62 * sa) + tunnel
            ring.append((x, y_w - S.Y_TANK_PIVOT, z - S.Z_TANK_PIVOT))
        rings_tank.append(ring)

    make_sculpted_loft(
        "FuelTank_MainShell", rings_tank, cap_start=True, cap_end=True,
        mat_name="paint_polarweiss", col=col_body, parent=tank_piv
    )

    # Центральная продольная фирменная СИНЯЯ ПОЛОСА DriveSim по хребту топливного бака!
    bm_st = bmesh.new()
    stripe_w = 0.036
    rows_st = []
    for i in range(n_slices):
        t = i / (n_slices - 1)
        y_w, hw, z_bot, z_top, _ki = _tank_profile_params(t)
        zc = 0.5 * (z_bot + z_top)
        hz = 0.5 * (z_top - z_bot)
        w_cur = stripe_w * (0.72 + 0.38 * math.sin(t * math.pi))
        row = []
        for sx in (-1.0, -0.5, 0.0, +0.5, +1.0):
            x = sx * w_cur
            frac = min(0.95, abs(x) / max(hw, 0.04))
            z = zc + hz * math.sqrt(max(0.05, 1.0 - frac ** 2)) + 0.0022
            row.append(bm_st.verts.new((x, y_w - S.Y_TANK_PIVOT, z - S.Z_TANK_PIVOT)))
        rows_st.append(row)
    for i in range(len(rows_st) - 1):
        for j in range(4):
            bm_st.faces.new((rows_st[i][j], rows_st[i][j + 1], rows_st[i + 1][j + 1], rows_st[i + 1][j]))
    create_mesh_object("FuelTank_BlueCenterStripe", bm_st, mat_name="paint_drivesim_blue",
                       col=col_body, parent=tank_piv, smooth=True)

    # Боковые изогнутые деколи бака "DriveSim.org · DS-650" (слева и справа!)
    _build_curved_tank_decal("FuelTank_Decal_L", -1.0, tank_piv, col_body)
    _build_curved_tank_decal("FuelTank_Decal_R", +1.0, tank_piv, col_body)

    # Чёрная резиновая защитная накладка бака у сиденья (Tank Pad) — строго по профилю бака!
    tp_y, _, _, tp_z, _ = _tank_profile_params(0.18)
    make_box("FuelTank_KneeTankPad", size=(0.064, 0.095, 0.010),
             location=(0.0, tp_y - S.Y_TANK_PIVOT, tp_z - S.Z_TANK_PIVOT - 0.003),
             rotation=(math.radians(34.0), 0.0, 0.0),
             bevel=0.003, mat_name="rubber_black", col=col_body, parent=tank_piv)

    # Авиационная алюминиево-хромированная крышка заливной горловины бака (Aero Flush Fuel Cap!)
    cap_y_w = +0.165
    _, _, _, cap_z_w, _ = _tank_profile_params((cap_y_w + 0.165) / 0.510)
    cap_loc = (0.0, cap_y_w - S.Y_TANK_PIVOT, cap_z_w - S.Z_TANK_PIVOT - 0.004)
    cap_rot = (math.radians(-6.0), 0.0, 0.0)
    make_cylinder("FuelTank_AeroCap_Ring", radius=0.052, depth=0.016, segments=32, axis="Z",
                  location=cap_loc, rotation=cap_rot, bevel=0.003,
                  mat_name="aluminum_machined", col=col_body, parent=tank_piv)
    make_cylinder("FuelTank_AeroCap_Lid", radius=0.036, depth=0.020, segments=28, axis="Z",
                  location=(cap_loc[0], cap_loc[1], cap_loc[2] + 0.002), rotation=cap_rot, bevel=0.003,
                  mat_name="chrome", col=col_body, parent=tank_piv)
    make_box("FuelTank_AeroCap_KeyFlap", size=(0.016, 0.030, 0.006),
             location=(cap_loc[0], cap_loc[1] - 0.004, cap_loc[2] + 0.013), rotation=cap_rot,
             bevel=0.001, mat_name="aluminum_satin", col=col_body, parent=tank_piv)
    for bi in range(6):
        ba = math.radians(bi * 60.0 + 30.0)
        make_cylinder(f"FuelTank_CapBolt_{bi+1}", radius=0.0032, depth=0.006, segments=6, axis="Z",
                      location=(0.044 * math.cos(ba), cap_loc[1] + 0.044 * math.sin(ba), cap_loc[2] + 0.008),
                      mat_name="chrome", col=col_body, parent=tank_piv)

    # Шарнирная петля бака и топливный краник снизу (связывают бак с рамой!)
    make_box("FuelTank_HingeTongue", size=(0.072, 0.052, 0.024),
             location=(0.0, 0.008, -0.004), bevel=0.003,
             mat_name="frame_graphite", col=col_body, parent=tank_piv)
    make_cylinder("FuelTank_HingePin", radius=0.007, depth=0.095, segments=14, axis="X",
                  location=(0.0, 0.0, 0.0), mat_name="chrome", col=col_body, parent=tank_piv)
    make_cylinder("FuelTank_Petcock", radius=0.012, depth=0.042, segments=14, axis="Z",
                  location=(-0.095, 0.165, -0.042), mat_name="aluminum_cast", col=col_body, parent=tank_piv)

    # =========================================================================
    # 2. ДВУХУРОВНЕВОЕ ЧЁРНОЕ СИДЕНЬЕ СО СТРОЧКОЙ (`Seat_Pivot`, `open_trunk` +48°)
    # =========================================================================
    make_box("Seat_FrameHingeMount", size=(0.105, 0.032, 0.036),
             location=(0.0, S.Y_SEAT_PIVOT, S.Z_SEAT_PIVOT - 0.018), bevel=0.003,
             mat_name="frame_graphite", col=col_body, parent=root)

    seat_piv = make_empty(
        "Seat_Pivot", location=(0.0, S.Y_SEAT_PIVOT, S.Z_SEAT_PIVOT),
        col=col_body, parent=root, size=0.05
    )
    pivots["Seat"] = seat_piv

    # Скульптурный 3D-лофт 2-уровневого сиденья:
    # От Y=-0.160 (у бака, седло Z=0.795!) через поясничную ступеньку (Y=-0.46) до пассажира (Y=-0.785, Z=0.875)
    seat_sections = [
        # (y_w,    half_w, z_bot, z_top)
        (-0.155,   0.092,  0.755, 0.818),   # язык у задней кромки бака
        (-0.220,   0.132,  0.728, 0.798),   # перед водительского седла
        (-0.310,   0.156,  0.722, 0.795),   # самая низкая точка седла водителя (ровно 0.795 м!)
        (-0.405,   0.160,  0.732, 0.808),   # зад водительского седла
        (-0.475,   0.148,  0.748, 0.858),   # эргономичная ступенька-упор
        (-0.560,   0.138,  0.768, 0.875),   # подушка пассажира
        (-0.675,   0.128,  0.792, 0.876),   # середина пассажира
        (-0.755,   0.110,  0.808, 0.868),   # задняя кромка сиденья
        (-0.795,   0.072,  0.816, 0.848),   # плавный торец
    ]
    n_sr = 22
    rings_seat = []
    for (yw, hw, zb, zt) in seat_sections:
        zc = 0.5 * (zb + zt)
        hz = 0.5 * (zt - zb)
        ring = []
        for k in range(n_sr):
            ang = 2.0 * math.pi * k / n_sr
            ca, sa = math.cos(ang), math.sin(ang)
            if sa >= 0.0:
                # Чуть плоская эргономичная верхняя подушка с округлыми боковинами
                x = hw * (1.0 if ca >= 0 else -1.0) * (abs(ca) ** 0.72)
                z = zc + hz * (sa ** 0.65)
            else:
                x = hw * 0.92 * ca
                z = zb
            ring.append((x, yw - S.Y_SEAT_PIVOT, z - S.Z_SEAT_PIVOT))
        rings_seat.append(ring)

    seat_obj = make_sculpted_loft(
        "Seat_DualLevel_Cushion", rings_seat, cap_start=True, cap_end=True,
        mat_name="seat_leather", col=col_body, parent=seat_piv, uv_mode="Z"
    )
    # Ремешок пассажира (Grab Strap) поперёк границы между водителем и пассажиром
    make_tube_along_points(
        "Seat_PassengerStrap",
        [
            (-0.142, -0.495 - S.Y_SEAT_PIVOT, 0.765 - S.Z_SEAT_PIVOT),
            (-0.145, -0.495 - S.Y_SEAT_PIVOT, 0.855 - S.Z_SEAT_PIVOT),
            ( 0.000, -0.495 - S.Y_SEAT_PIVOT, 0.880 - S.Z_SEAT_PIVOT),
            (+0.145, -0.495 - S.Y_SEAT_PIVOT, 0.855 - S.Z_SEAT_PIVOT),
            (+0.142, -0.495 - S.Y_SEAT_PIVOT, 0.765 - S.Z_SEAT_PIVOT),
        ],
        radius=0.0095, segments=12, samples=18, mat_name="rubber_black", col=col_body, parent=seat_piv
    )
    # Шарнирная петля сиденья и передний крюк-защёлка
    make_box("Seat_HingeBracket", size=(0.092, 0.036, 0.022),
             location=(0.0, 0.004, -0.005), bevel=0.002,
             mat_name="frame_graphite", col=col_body, parent=seat_piv)
    make_cylinder("Seat_HingePin", radius=0.006, depth=0.112, segments=12, axis="X",
                  location=(0.0, 0.0, 0.0), mat_name="chrome", col=col_body, parent=seat_piv)

    # =========================================================================
    # 3. ПЛАСТИКОВЫЙ ХВОСТ POLARWEISS, БОКОВЫЕ КРЫШКИ, ПОРУЧНИ И ТАБЛИЧКА DRIVING SCHOOL
    # =========================================================================
    # Обтекаемый хвост Polarweiß:
    # 1) под пассажирским сиденьем (Y = -0.46..-0.77) — открытый сверху! Только левая и правая
    #    обтекаемые белые боковины, чтобы при поднятии сиденья в `13_trunk_open.jpg` был 100% открыт
    #    весь подседельный отсек (АКБ 12V, предохранители, реле, ECU и жёлтый набор ключей!)
    tail_side_secs = [
        (-0.465, 0.146, 0.678, 0.764),
        (-0.560, 0.144, 0.696, 0.788),
        (-0.680, 0.136, 0.722, 0.818),
        (-0.785, 0.122, 0.748, 0.844),
    ]
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        rings_ts = []
        for (yw, hw, zb, zt) in tail_side_secs:
            zc = 0.5 * (zb + zt)
            hz = 0.5 * (zt - zb)
            ring = [
                (sgn * (hw - 0.026), yw, zb + 0.008),
                (sgn * (hw - 0.005), yw, zb),
                (sgn * hw,           yw, zc),
                (sgn * (hw - 0.008), yw, zt),
                (sgn * (hw - 0.028), yw, zt - 0.006),
            ]
            rings_ts.append(ring)
        make_sculpted_loft(f"Tail_SideFairing_{side}", rings_ts, cap_start=True, cap_end=True,
                           mat_name="paint_polarweiss", col=col_body, parent=root)

    # 2) Задний цельный обтекаемый козырёк хвоста позади сиденья (Y = -0.77..-0.948)
    tail_rear_secs = [
        (-0.772, 0.122, 0.746, 0.844),
        (-0.835, 0.112, 0.760, 0.854),
        (-0.895, 0.096, 0.772, 0.854),
        (-0.946, 0.072, 0.782, 0.838),
    ]
    rings_tail = []
    for (yw, hw, zb, zt) in tail_rear_secs:
        zc = 0.5 * (zb + zt)
        hz = 0.5 * (zt - zb)
        ring = []
        for k in range(20):
            ang = 2.0 * math.pi * k / 20
            ca, sa = math.cos(ang), math.sin(ang)
            x = hw * (1.0 if ca >= 0 else -1.0) * (abs(ca) ** 0.78)
            z = zc + hz * sa
            ring.append((x, yw, z))
        rings_tail.append(ring)
    make_sculpted_loft("Tail_Cowl_Polarweiss", rings_tail, cap_start=True, cap_end=True,
                       mat_name="paint_polarweiss", col=col_body, parent=root)

    # Синяя полоска сверху за сиденьем на хвостовом обтекателе
    make_box("Tail_BlueAccentStripe", size=(0.068, 0.155, 0.010),
             location=(0.0, -0.855, 0.852), rotation=(math.radians(-6.0), 0.0, 0.0),
             bevel=0.003, mat_name="paint_drivesim_blue", col=col_body, parent=root)

    # Треугольные боковые крышки под сиденьем (Side Covers) + деколь DS-650 на хвосте
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        sc_pts = [
            (-0.155, 0.715),
            (-0.465, 0.740),
            (-0.475, 0.645),
            (-0.265, 0.545),
            (-0.160, 0.575),
        ]
        make_extruded_polygon_2d(
            f"Body_SideCover_{side}", sc_pts, depth=0.022, axis="X", bevel=0.005,
            location=(sgn * 0.132, 0.0, 0.0),
            mat_name="trim_black_matte", col=col_body, parent=root
        )
        # Белая вставка с синим кантом и шильдой DS-650 на боковине хвоста
        make_uv_plate(
            f"Tail_Decal_DS650_{side}", width=0.220, height=0.058, thickness=0.004,
            facing="-X" if sgn < 0 else "+X",
            location=(sgn * 0.136, -0.680, 0.775),
            rotation=(math.radians(-12.0), math.radians(sgn * -8.0), math.radians(sgn * -9.0)),
            mat_name="decal_tail_ds650", col=col_body, parent=root
        )

        # Хромированные/алюминиевые поручни пассажира (Grab Rails) вдоль хвоста
        make_tube_along_points(
            f"Tail_GrabRail_{side}",
            [
                (sgn * 0.125, -0.585, 0.785),
                (sgn * 0.165, -0.640, 0.835),
                (sgn * 0.155, -0.780, 0.865),
                (sgn * 0.120, -0.890, 0.872),
                (sgn * 0.068, -0.925, 0.865),
                (sgn * 0.068, -0.880, 0.828),
            ],
            radius=0.011, segments=16, samples=26, mat_name="chrome", col=col_body, parent=root
        )

    # Соединительная перемычка багажника-ручки сзади + компактная учебная табличка "Driving School"
    make_rod("Tail_GrabBridgeRear", (-0.072, -0.925, 0.865), (+0.072, -0.925, 0.865),
             radius=0.011, segments=14, mat_name="chrome", col=col_body, parent=root)
    # Две тонкие хромированные стойки мини-рамки под табличку Driving School
    for sx in (-0.052, +0.052):
        make_rod(f"SchoolSign_Post_{int(sx*100)}", (sx, -0.920, 0.862), (sx, -0.928, 0.905),
                 radius=0.005, segments=10, mat_name="chrome", col=col_optics, parent=root)
    # Аккуратная двухсторонняя табличка автошколы "Driving School" на хвосте/багажнике!
    make_box("SchoolSign_Housing", size=(0.246, 0.016, 0.058),
             location=(0.0, -0.928, 0.926), bevel=0.003,
             mat_name="paint_drivesim_blue", col=col_optics, parent=root)
    make_uv_plate("SchoolSign_FaceRear", width=0.236, height=0.050, thickness=0.003,
                  facing="-Y", location=(0.0, -0.937, 0.926),
                  mat_name="sign_driving_school", col=col_optics, parent=root)
    make_uv_plate("SchoolSign_FaceFront", width=0.236, height=0.050, thickness=0.003,
                  facing="+Y", location=(0.0, -0.919, 0.926),
                  mat_name="sign_driving_school", col=col_optics, parent=root)

    # =========================================================================
    # 4. ПЕРЕДНЕЕ КРЫЛО POLARWEISS (НА Steer_Turn_Pivot!) И ЗАДНИЙ БРЫЗГОВИК + НОМЕР DS M 650
    # =========================================================================
    # Переднее крыло строится строго концентрично вокруг передней оси в Steer_Turn_Pivot!
    bm_ff = bmesh.new()
    n_arc = 22
    n_prof = 11
    f_r_in = S.F_TIRE_R + 0.016   # 0.316 м (чистый зазор 16 мм над шиной R=0.300!)
    f_r_out = f_r_in + 0.007
    # Угол вокруг оси X в локальных координатах Steer_Turn_Pivot:
    # В мировых координатах верх шины — это +Z; в Steer_Turn_Pivot (+25° вокруг X) мировой +Z лежит под углом +25° к local +Z!
    a_start = math.radians(-18.0)   # вперёд-вверх
    a_end   = math.radians(+92.0)   # назад-вверх к радиатору
    half_fw = 0.068
    top_rings, bot_rings = [], []
    for i in range(n_arc):
        u = i / (n_arc - 1)
        ang = a_start + u * (a_end - a_start)
        # Плавное сужение концов переднего крыла
        w_fac = 0.72 + 0.30 * math.sin(u * math.pi)
        dir_y = math.cos(ang)   # при ang=0: вперёд (+Y_loc), при ang=90: вверх (+Z_loc)?
        # Нет: хотим верх колеса (local +Z, чуть вперёд +Y_loc) -> зададим от оси (0, YLOC_AXLE_F, ZLOC_AXLE_F):
        # Вектор по дуге: (y_off, z_off) = (-sin(a), +cos(a)) при a=0 -> вверх (+Z_loc)!
        # При a = -48° -> вперёд-вверх (+Y_loc, +Z_loc), при a = +58° -> назад-вверх (-Y_loc, +Z_loc)!
        a_arc = math.radians(-52.0 + u * 112.0)
        dy_a = -math.sin(a_arc)
        dz_a = +math.cos(a_arc)
        rt, rb = [], []
        for j in range(n_prof):
            v = (j / (n_prof - 1)) * 2.0 - 1.0  # -1..+1
            px = v * half_fw * w_fac
            drop = 0.022 * (v ** 2)
            r_o = f_r_out - drop
            r_i = f_r_in - drop
            rt.append(bm_ff.verts.new((px, S.YLOC_AXLE_F + r_o * dy_a, S.ZLOC_AXLE_F + r_o * dz_a)))
            rb.append(bm_ff.verts.new((px, S.YLOC_AXLE_F + r_i * dy_a, S.ZLOC_AXLE_F + r_i * dz_a)))
        top_rings.append(rt)
        bot_rings.append(rb)
    for i in range(n_arc - 1):
        for j in range(n_prof - 1):
            bm_ff.faces.new((top_rings[i][j], top_rings[i][j + 1], top_rings[i + 1][j + 1], top_rings[i + 1][j]))
            bm_ff.faces.new((bot_rings[i][j + 1], bot_rings[i][j], bot_rings[i + 1][j], bot_rings[i + 1][j + 1]))
        # Боковые кромки крыла
        bm_ff.faces.new((bot_rings[i][0], top_rings[i][0], top_rings[i + 1][0], bot_rings[i + 1][0]))
        bm_ff.faces.new((top_rings[i][-1], bot_rings[i][-1], bot_rings[i + 1][-1], top_rings[i + 1][-1]))
    for j in range(n_prof - 1):
        bm_ff.faces.new((bot_rings[0][j], bot_rings[0][j + 1], top_rings[0][j + 1], top_rings[0][j]))
        bm_ff.faces.new((top_rings[-1][j], top_rings[-1][j + 1], bot_rings[-1][j + 1], bot_rings[-1][j]))
    create_mesh_object("FrontFender_Polarweiss", bm_ff, mat_name="paint_polarweiss",
                       col=col_body, parent=steer_turn, smooth=True, edge_split_deg=42.0)

    # Синяя полоска по центру переднего крыла
    pts_fs = []
    for i in range(12):
        a_arc = math.radians(-48.0 + (i / 11.0) * 104.0)
        r_s = f_r_out + 0.0012
        pts_fs.append((0.0, S.YLOC_AXLE_F - r_s * math.sin(a_arc), S.ZLOC_AXLE_F + r_s * math.cos(a_arc)))
    make_tube_along_points("FrontFender_BlueStripe", pts_fs, radius=0.0085, segments=10, samples=16,
                           mat_name="paint_drivesim_blue", col=col_body, parent=steer_turn)

    # Боковые крепежные ушки переднего крыла к стаканам вилки (100% контакт с Fork_FenderBoss!)
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        make_beam(
            f"FrontFender_MountStay_{side}",
            (sgn * 0.064, S.FORK_OFFSET, S.ZLOC_SLIDER_TOP + 0.015),
            (sgn * (S.FORK_HALF_SP - 0.018), S.FORK_OFFSET, S.ZLOC_SLIDER_TOP - 0.018),
            width=0.010, height=0.044, bevel=0.002,
            mat_name="paint_polarweiss", col=col_body, parent=steer_turn
        )

    # Задний брызговик (Rear Fender / Mudguard) — правильный наклон назад-вниз (-26° вокруг +X!)
    # Начинается внутри Tail_Cowl_Polarweiss (Y=-0.89, Z=0.79) и уходит назад-вниз до Y=-1.095, Z=0.49!
    fend_ang = math.radians(-26.0)
    make_box("RearFender_UpperArm", size=(0.124, 0.028, 0.340),
             location=(0.0, -0.975, 0.655), rotation=(fend_ang, 0.0, 0.0),
             bevel=0.004, mat_name="trim_black_matte", col=col_body, parent=root)
    # Подсветка номерного знака сверху над номером (вплотную к брызговику!)
    make_box("RearFender_PlateLight", size=(0.060, 0.036, 0.024),
             location=(0.0, -0.958, 0.742), rotation=(fend_ang, 0.0, 0.0),
             bevel=0.004, mat_name="trim_black_matte", col=col_optics, parent=root)
    # Чёрная рамка-держатель номера (188 × 208 мм), закреплена на RearFender_UpperArm!
    plate_loc = (0.0, -1.012, 0.618)
    plate_rot = (fend_ang, 0.0, 0.0)
    make_box("RearPlate_HolderFrame", size=(0.190, 0.014, 0.210),
             location=plate_loc, rotation=plate_rot, bevel=0.002,
             mat_name="trim_black_matte", col=col_optics, parent=root)
    # Сам немецкий квадратный номер 180 × 200 мм ("DS" / "M 650") — лицом назад-вверх!
    n_y = -math.cos(fend_ang)   # -0.899 (назад)
    n_z = -math.sin(fend_ang)   # +0.438 (чуть вверх!)
    make_uv_plate(
        "RearPlate_DE_DSM650", width=0.180, height=0.200, thickness=0.005,
        facing="-Y",
        location=(0.0, plate_loc[1] + 0.007 * n_y, plate_loc[2] + 0.007 * n_z),
        rotation=plate_rot, mat_name="plate_moto_de", col=col_optics, parent=root
    )
    # Нижний хвост брызговика с красным светоотражателем-катафотом под номером (полная длина ~2.115 м!)
    make_box("RearFender_LowerTip", size=(0.114, 0.018, 0.088),
             location=(0.0, -1.058, 0.512), rotation=(fend_ang, 0.0, 0.0),
             bevel=0.003, mat_name="trim_black_matte", col=col_body, parent=root)
    make_box("RearFender_RedReflector", size=(0.088, 0.010, 0.024),
             location=(0.0, -1.068, 0.506), rotation=(fend_ang, 0.0, 0.0),
             bevel=0.002, mat_name="reflector_red", col=col_optics, parent=root)

    # =========================================================================
    # 5. БОЛЬШАЯ КРУГЛАЯ КЛАССИЧЕСКАЯ ХРОМИРОВАННАЯ ФАРА Ø186 мм (НА Steer_Turn_Pivot!)
    # =========================================================================
    # В локальных координатах Steer_Turn_Pivot: фара расположена между перьями спереди
    # (y_loc = +0.135, z_loc = -0.015), и развёрнута вперёд строго ГОРИЗОНТАЛЬНО в мировых координатах
    # -> локальный поворот вокруг X равен -RAKE_RAD!
    hl_loc = (0.0, S.FORK_OFFSET + 0.112, -0.008)
    hl_rot = (-S.RAKE_RAD, 0.0, 0.0)
    hl_piv = make_empty("Headlight_Pivot", location=hl_loc, rotation=hl_rot,
                        col=col_optics, parent=steer_turn, size=0.04)

    # Два алюминиево-хромированных кронштейна фары от перьев вилки к корпусу фары!
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        # Хомут на хромированном пере вилки
        make_cylinder(
            f"Headlight_ForkEarClamp_{side}", radius=S.FORK_TUBE_R + 0.0055, depth=0.056,
            segments=20, axis="Z", location=(sgn * S.FORK_HALF_SP, S.FORK_OFFSET, -0.008),
            bevel=0.002, mat_name="chrome", col=col_optics, parent=steer_turn
        )
        # Боковая вилочка-кронштейн фары
        make_beam(
            f"Headlight_EarArm_{side}",
            (sgn * S.FORK_HALF_SP, S.FORK_OFFSET + 0.010, -0.008),
            (sgn * 0.094, S.FORK_OFFSET + 0.105, -0.008),
            width=0.010, height=0.036, bevel=0.002,
            mat_name="chrome", col=col_optics, parent=steer_turn
        )
        make_cylinder(
            f"Headlight_MountBolt_{side}", radius=0.008, depth=0.018, segments=14, axis="X",
            location=(sgn * 0.098, S.FORK_OFFSET + 0.105, -0.008),
            mat_name="chrome", col=col_optics, parent=steer_turn
        )

    # Глубокий открытый вперёд полусферический хромированный корпус фары (НЕ перекрывает отражатель!)
    bm_bkt = bmesh.new()
    n_sb = 36
    n_rb = 12
    bkt_rings = []
    for ir in range(n_rb):
        # От заднего полюса (-0.115) до переднего ободка (+0.022), открыто вперёд!
        phi = (ir / (n_rb - 1)) * (math.pi * 0.54)
        rr = max(0.005, 0.094 * math.sin(phi))
        yy = +0.022 - 0.135 * math.cos(phi)
        ring = []
        for k in range(n_sb):
            a = 2.0 * math.pi * k / n_sb
            ring.append(bm_bkt.verts.new((rr * math.cos(a), yy, rr * math.sin(a))))
        bkt_rings.append(ring)
    for ir in range(n_rb - 1):
        for k in range(n_sb):
            k2 = (k + 1) % n_sb
            bm_bkt.faces.new((bkt_rings[ir][k], bkt_rings[ir][k2], bkt_rings[ir + 1][k2], bkt_rings[ir + 1][k]))
    # Закрываем только задний полюс
    v_back = bm_bkt.verts.new((0.0, -0.114, 0.0))
    for k in range(n_sb):
        k2 = (k + 1) % n_sb
        bm_bkt.faces.new((bkt_rings[0][k2], bkt_rings[0][k], v_back))
    create_mesh_object("Headlight_ChromeBucket", bm_bkt, mat_name="chrome",
                       col=col_optics, parent=hl_piv, smooth=True)
    # Широкий блестящий хромированный ободок (Bezel Ring)
    make_hollow_cylinder("Headlight_ChromeBezel", r_outer=0.096, r_inner=0.082, depth=0.036,
                         segments=40, axis="Y", location=(0.0, +0.028, 0.0),
                         mat_name="chrome", col=col_optics, parent=hl_piv)
    # Параболический зеркальный отражатель внутри фары
    bm_ref = bmesh.new()
    n_seg_r = 36
    n_ring_r = 10
    ref_rings = []
    for ir in range(n_ring_r):
        f = ir / (n_ring_r - 1)  # 0 (центр) .. 1 (край)
        rr = 0.014 + f * 0.070
        yy = -0.032 + (f ** 1.65) * 0.068
        ring = []
        for k in range(n_seg_r):
            a = 2.0 * math.pi * k / n_seg_r
            ring.append(bm_ref.verts.new((rr * math.cos(a), yy, rr * math.sin(a))))
        ref_rings.append(ring)
    for ir in range(n_ring_r - 1):
        for k in range(n_seg_r):
            k2 = (k + 1) % n_seg_r
            bm_ref.faces.new((ref_rings[ir][k], ref_rings[ir][k2], ref_rings[ir + 1][k2], ref_rings[ir + 1][k]))
    create_mesh_object("Headlight_ParabolicReflector", bm_ref, mat_name="headlight_reflector",
                       col=col_optics, parent=hl_piv, smooth=True)
    # Галогенная лампа H4 с хромированным рассеивателем-колпачком и габаритной лампочкой!
    make_cylinder("Headlight_H4_Bulb", radius=0.014, depth=0.036, segments=20, axis="Y",
                  location=(0.0, -0.010, 0.0), mat_name="headlight_bulb", col=col_optics, parent=hl_piv)
    make_sphere("Headlight_H4_ShieldCap", radius=0.017, segments=18, ring_count=10,
                scale=(1.0, 0.65, 1.0), location=(0.0, +0.012, 0.0),
                mat_name="chrome", col=col_optics, parent=hl_piv)
    make_sphere("Headlight_PilotBulb", radius=0.008, segments=14, ring_count=8,
                location=(0.0, +0.006, -0.044), mat_name="headlight_bulb", col=col_optics, parent=hl_piv)
    # Прозрачное слегка выпуклое стекло фары (с рифлением)
    bm_gl = bmesh.new()
    gl_rings = []
    for ir in range(7):
        f = ir / 6.0
        rr = max(0.003, f * 0.086)
        yy = +0.048 - (f ** 2) * 0.016
        ring = []
        for k in range(36):
            a = 2.0 * math.pi * k / 36
            ring.append(bm_gl.verts.new((rr * math.cos(a), yy, rr * math.sin(a))))
        gl_rings.append(ring)
    for ir in range(6):
        for k in range(36):
            k2 = (k + 1) % 36
            bm_gl.faces.new((gl_rings[ir][k], gl_rings[ir][k2], gl_rings[ir + 1][k2], gl_rings[ir + 1][k]))
    gl_obj = create_mesh_object("Headlight_GlassLens", bm_gl, mat_name="headlight_lens",
                                col=col_optics, parent=hl_piv, smooth=True)
    assign_planar_uv(gl_obj.data, axis="Y")

    # =========================================================================
    # 6. 4 ЯНТАРНЫХ ПОВОРОТНИКА НА РЕЗИНОВЫХ НОЖКАХ + ЗАДНИЙ РУБИНОВЫЙ ФОНАРЬ
    # =========================================================================
    def build_turn_signal(name_prefix, base_pt, side_sgn, parent_obj, facing_y=+1.0):
        bx, by, bz = base_pt
        # Чёрная гибкая резиновая ножка (stalk) наружу по ±X
        end_x = bx + side_sgn * 0.064
        make_rod(f"{name_prefix}_Stalk", (bx, by, bz), (end_x, by, bz),
                 radius=0.008, segments=12, mat_name="rubber_black", col=col_optics, parent=parent_obj)
        # Хромированный классический «пулевидный» корпус поворотника
        make_sphere(f"{name_prefix}_Body", radius=0.022, segments=20, ring_count=12,
                    scale=(1.0, 1.35, 1.0), location=(end_x + side_sgn * 0.012, by - facing_y * 0.010, bz),
                    mat_name="chrome", col=col_optics, parent=parent_obj)
        # Янтарная рифлёная линза поворотника
        lens = make_sphere(f"{name_prefix}_AmberLens", radius=0.021, segments=20, ring_count=12,
                           scale=(1.0, 0.72, 1.0), location=(end_x + side_sgn * 0.012, by + facing_y * 0.014, bz),
                           mat_name="turn_amber", col=col_optics, parent=parent_obj)
        assign_planar_uv(lens.data, axis="Y")

    # 2 передних поворотника на кронштейнах фары (крутятся вместе с рулём!)
    for side, sgn in (("FL", -1.0), ("FR", +1.0)):
        build_turn_signal(f"TurnSignal_{side}", (sgn * 0.095, -0.015, -0.022), sgn, hl_piv, facing_y=+1.0)

    # 2 задних поворотника на боках заднего брызговика (входят плотно в RearFender_UpperArm!)
    for side, sgn in (("RL", -1.0), ("RR", +1.0)):
        build_turn_signal(f"TurnSignal_{side}", (sgn * 0.056, -0.942, 0.728), sgn, root, facing_y=-1.0)

    # Задний рубиновый фонарь (в торце хвоста Polarweiß!)
    tl_loc = (0.0, -0.946, 0.808)
    make_box("Taillight_Housing", size=(0.132, 0.044, 0.058), location=(0.0, -0.935, 0.808),
             bevel=0.008, mat_name="trim_black_matte", col=col_optics, parent=root)
    tl_lens = make_box("Taillight_RubyLens", size=(0.124, 0.032, 0.052), location=(0.0, -0.954, 0.808),
                       rotation=(math.radians(8.0), 0.0, 0.0), bevel=0.010,
                       mat_name="taillight_ruby", col=col_optics, parent=root)
    assign_planar_uv(tl_lens.data, axis="Y")
    # Хромированная окантовка-подложка внутри заднего фонаря
    make_box("Taillight_ChromeTrim", size=(0.128, 0.008, 0.056), location=(0.0, -0.940, 0.808),
             bevel=0.003, mat_name="chrome", col=col_optics, parent=root)

    return pivots
