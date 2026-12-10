# -*- coding: utf-8 -*-
"""
Колёса и бортовые редукторы трактора 4WD и двухосного прицепа (`generic_tractor_trailer`):
- Задние тракторные колёса 480/70 R34 (Ø1.620 м, ширина 0.480 м) с НАСТОЯЩИМ объёмным
  3D-протектором «ёлочка» (20 пар = 40 изогнутых 3D-грунтозацепов высотой 45 мм!),
  сборным серебристым стальным диском с 6 ушками регулировки колеи, 8 шпильками и
  чугунным бортовым планетарным редуктором;
- Передние поворотные колёса 4WD 380/70 R24 (Ø1.160 м, ширина 0.380 м) с 3D-протектором
  «ёлочка» (18 пар = 36 3D-грунтозацепов высотой 36 мм!), передним планетарным редуктором
  и поворотными чёрными передними крыльями (поворачиваются вместе со steer_angle_deg!);
- 4 колеса двухосного сельхозприцепа 12.5/80-18 (Ø0.940 м, ширина 0.320 м) с рельефным
  протектором Implement/Flotation, 6-болтовыми серебристыми дисками и тормозными барабанами.
"""

import math
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object, build_grid_bmesh,
    add_solidify, make_box, make_beam, make_cylinder, make_hollow_cylinder, make_rod,
)


def _build_tire_carcass_bm(r_rim, r_base, width, n_circ=48):
    """Строит гладкий замкнутый тороидальный каркас шины (ось вращения X, центр в (0,0,0))."""
    hw = width * 0.5
    # Поперечный профиль шины: (x, r) от внутреннего борта к внешнему через беговую дорожку и назад
    r_sw_mid = 0.5 * (r_rim + r_base)
    r_sh = r_base - 0.025
    prof = [
        (-hw * 0.84, r_rim - 0.006),
        (-hw * 0.96, r_rim + 0.045),
        (-hw * 1.02, r_sw_mid),
        (-hw * 0.99, r_sh),
        (-hw * 0.84, r_base),
        (-hw * 0.42, r_base + 0.005),
        ( 0.00,      r_base + 0.007),
        ( hw * 0.42, r_base + 0.005),
        ( hw * 0.84, r_base),
        ( hw * 0.99, r_sh),
        ( hw * 1.02, r_sw_mid),
        ( hw * 0.96, r_rim + 0.045),
        ( hw * 0.84, r_rim - 0.006),
    ]
    grid = []
    for k in range(n_circ):
        ang = 2.0 * math.pi * k / n_circ
        sa, ca = math.sin(ang), math.cos(ang)
        row = []
        for px, pr in prof:
            row.append(Vector((px, pr * sa, pr * ca)))
        grid.append(row)
    return build_grid_bmesh(grid, closed_u=True, closed_v=True)


def _add_chevron_lugs_to_bm(bm, r_base, r_outer, width, n_pairs=20, lug_w_base=0.068, lug_w_tip=0.042, sweep_rad=0.255):
    """
    Добавляет объёмный 3D-протектор «ёлочка» (staggered agricultural chevron lugs) прямо в BMesh.
    В верхней точке колеса (+Z) вершина «V» указывает вперёд (+Y) для аутентичной тяги!
    Основание каждого грунтозацепа утоплено внутрь каркаса на 12 мм (гарантирует 0 floating!).
    """
    hw = width * 0.5
    r_in = r_base - 0.012
    n_s = 6  # станций вдоль каждого изогнутого ребра «ёлочки»

    for side_sgn in (-1.0, 1.0):
        # Смещение левого и правого рядов на полшага (настоящая шахматная тракторная ёлочка!)
        phase_off = (math.pi / n_pairs) if side_sgn > 0 else 0.0
        for p in range(n_pairs):
            a_center = 2.0 * math.pi * p / n_pairs + phase_off
            # Строим изогнутый грунтозацеп от плеча (s=0) к центру шины (s=1)
            rings = []
            for si in range(n_s):
                s = si / (n_s - 1)
                # x идёт от плеча (side_sgn * 0.99 * hw) чуть за центр (-side_sgn * 0.05 * hw)
                x_c = side_sgn * ((1.0 - s) * 0.99 * hw - s * 0.05 * hw)
                # Угол вдоль окружности: у центра (+Y вперёд) на +sweep_rad впереди плеча, с S-кривизной!
                ang_c = a_center + sweep_rad * (s ** 0.78)
                # На самом плече и на кончике в центре чуть занижаем край для красивой скульптурной формы
                edge_taper = 0.86 if si == 0 else (0.94 if si == n_s - 1 else 1.0)
                r_t = r_in + (r_outer - r_in) * edge_taper

                # Направление по окружности в точке ang_c
                t_dir = Vector((0.0, math.cos(ang_c), -math.sin(ang_c)))
                r_dir = Vector((0.0, math.sin(ang_c),  math.cos(ang_c)))

                wb = lug_w_base * (0.92 if si in (0, n_s - 1) else 1.0) * 0.5
                wt = lug_w_tip  * (0.85 if si in (0, n_s - 1) else 1.0) * 0.5

                # 4 вершины трапециевидного сечения грунтозацепа (низ-зад, низ-перед, верх-перед, верх-зад)
                p_c_in  = Vector((x_c, 0.0, 0.0)) + r_dir * r_in
                p_c_out = Vector((x_c, 0.0, 0.0)) + r_dir * r_t
                v0 = bm.verts.new(p_c_in  - t_dir * wb)
                v1 = bm.verts.new(p_c_in  + t_dir * wb)
                v2 = bm.verts.new(p_c_out + t_dir * wt)
                v3 = bm.verts.new(p_c_out - t_dir * wt)
                rings.append((v0, v1, v2, v3))

            # Соединяем станции в замкнутый 3D-блок
            for si in range(n_s - 1):
                r1, r2 = rings[si], rings[si + 1]
                for k in range(4):
                    k2 = (k + 1) % 4
                    bm.faces.new((r1[k], r1[k2], r2[k2], r2[k]))
            # Торцы блока на плече и в центре
            bm.faces.new(list(reversed(rings[0])))
            bm.faces.new(rings[-1])


def _build_trailer_tread_to_bm(bm, r_base, r_outer, width, n_circ=48):
    """Добавляет рельефные продольные рёбра и 28 плечевых грунтозацепов на шину прицепа 12.5/80-18."""
    hw = width * 0.5
    r_in = r_base - 0.008
    # 5 продольных кольцевых рёбер беговой дорожки
    for rx in (-0.68, -0.34, 0.0, 0.34, 0.68):
        xc = rx * hw
        wb = width * 0.052
        wt = width * 0.036
        rings = []
        for k in range(n_circ):
            ang = 2.0 * math.pi * k / n_circ
            wave = math.sin(ang * 14.0) * 0.006
            r_dir = Vector((0.0, math.sin(ang), math.cos(ang)))
            v0 = bm.verts.new(Vector((xc + wave - wb, 0.0, 0.0)) + r_dir * r_in)
            v1 = bm.verts.new(Vector((xc + wave + wb, 0.0, 0.0)) + r_dir * r_in)
            v2 = bm.verts.new(Vector((xc + wave + wt, 0.0, 0.0)) + r_dir * r_outer)
            v3 = bm.verts.new(Vector((xc + wave - wt, 0.0, 0.0)) + r_dir * r_outer)
            rings.append((v0, v1, v2, v3))
        for k in range(n_circ):
            k2 = (k + 1) % n_circ
            r1, r2 = rings[k], rings[k2]
            for m in range(4):
                m2 = (m + 1) % 4
                bm.faces.new((r1[m], r1[m2], r2[m2], r2[m]))

    # 28 боковых плечевых грунтозацепов с каждой стороны шины прицепа
    n_sh = 28
    for side_sgn in (-1.0, 1.0):
        for p in range(n_sh):
            ang = 2.0 * math.pi * p / n_sh + (0.0 if side_sgn < 0 else math.pi / n_sh)
            r_dir = Vector((0.0, math.sin(ang), math.cos(ang)))
            t_dir = Vector((0.0, math.cos(ang), -math.sin(ang)))
            x_in  = side_sgn * hw * 0.72
            x_out = side_sgn * hw * 0.98
            wb, wt = 0.022, 0.015
            r_a = [
                bm.verts.new(Vector((x_in, 0, 0)) + r_dir * r_in - t_dir * wb),
                bm.verts.new(Vector((x_in, 0, 0)) + r_dir * r_in + t_dir * wb),
                bm.verts.new(Vector((x_in, 0, 0)) + r_dir * r_outer + t_dir * wt),
                bm.verts.new(Vector((x_in, 0, 0)) + r_dir * r_outer - t_dir * wt),
            ]
            r_b = [
                bm.verts.new(Vector((x_out, 0, 0)) + r_dir * (r_in - 0.008) - t_dir * wb),
                bm.verts.new(Vector((x_out, 0, 0)) + r_dir * (r_in - 0.008) + t_dir * wb),
                bm.verts.new(Vector((x_out, 0, 0)) + r_dir * (r_outer - 0.014) + t_dir * wt),
                bm.verts.new(Vector((x_out, 0, 0)) + r_dir * (r_outer - 0.014) - t_dir * wt),
            ]
            for m in range(4):
                m2 = (m + 1) % 4
                bm.faces.new((r_a[m], r_a[m2], r_b[m2], r_b[m]))
            bm.faces.new(list(reversed(r_a)))
            bm.faces.new(r_b)


def _build_tractor_wheel(tag, sgn, r_tire, r_rim, width, lug_h, n_pairs, n_lugs_bolts,
                         is_front, spin_piv, col):
    """Строит целое тракторное колесо с 3D-протектором «ёлочка», разборным серебристым диском и планетаркой."""
    r_base = r_tire - lug_h

    # 1. Шина + объёмные 3D-грунтозацепы «ёлочка»
    bm_t = _build_tire_carcass_bm(r_rim, r_base, width, n_circ=48)
    _add_chevron_lugs_to_bm(
        bm_t, r_base=r_base, r_outer=r_tire, width=width, n_pairs=n_pairs,
        lug_w_base=0.068 if not is_front else 0.052,
        lug_w_tip=0.044 if not is_front else 0.034,
        sweep_rad=0.255 if not is_front else 0.240,
    )
    create_mesh_object(f"Wheel_{tag}_ChevronTire", bm_t, mat_name="tire_rubber",
                       col=col, parent=spin_piv, smooth=True, edge_split_deg=38.0)

    # 2. Сборный серебристый стальной тракторный диск (обод + штампованная тарелка + 6 ушек регулировки колеи!)
    make_hollow_cylinder(f"Wheel_{tag}_RimBarrel", r_outer=r_rim + 0.014, r_inner=r_rim - 0.022,
                         depth=width * 0.84, segments=36, axis="X",
                         location=(0.0, 0.0, 0.0), mat_name="rim_silver", col=col, parent=spin_piv)
    # Наружный и внутренний бортики-закраины обода
    for bx in (-width * 0.41, width * 0.41):
        make_hollow_cylinder(f"Wheel_{tag}_RimLip_{'L' if bx < 0 else 'R'}",
                             r_outer=r_rim + 0.024, r_inner=r_rim - 0.014, depth=0.032, segments=36,
                             axis="X", location=(bx, 0.0, 0.0), mat_name="rim_silver", col=col, parent=spin_piv)

    # Глубокая штампованная тарелка диска (смещена к центру с выпуклым конусом)
    x_dish = sgn * (width * 0.14)
    make_cylinder(f"Wheel_{tag}_RimDishOuter", radius=r_rim - 0.018, r_top=r_rim * 0.62,
                  depth=0.075, segments=32, axis="X",
                  location=(x_dish, 0.0, 0.0), mat_name="rim_silver", col=col, parent=spin_piv)
    make_cylinder(f"Wheel_{tag}_RimDishCenter", radius=r_rim * 0.64, depth=0.048, segments=32, axis="X",
                  location=(sgn * (width * 0.06), 0.0, 0.0), bevel=0.008,
                  mat_name="rim_silver", col=col, parent=spin_piv)

    # 6 массивных квадратных прижимных ушек крепления обода к тарелке (видимы снаружи на разборном диске!)
    r_lug_cl = r_rim - 0.036
    x_outer_face = sgn * (width * 0.178)
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0
        cy, cz = r_lug_cl * math.sin(ang), r_lug_cl * math.cos(ang)
        make_box(f"Wheel_{tag}_TrackClamp_{k+1}", size=(0.068, 0.076, 0.058),
                 location=(x_outer_face, cy, cz), rotation=(ang, 0.0, 0.0),
                 bevel=0.006, mat_name="rim_silver", col=col, parent=spin_piv)
        make_cylinder(f"Wheel_{tag}_TrackClampBolt_{k+1}", radius=0.014, depth=0.086, segments=6, axis="X",
                      location=(x_outer_face + sgn * 0.012, cy, cz),
                      mat_name="machined_steel", col=col, parent=spin_piv)

    # 8 мощных колёсных шпилек с гайками + центральная чугунная крышка БОРТОВОГО ПЛАНЕТАРНОГО РЕДУКТОРА!
    r_hub = 0.165 if not is_front else 0.135
    r_pcd = r_hub + 0.058
    for k in range(n_lugs_bolts):
        ang = 2.0 * math.pi * k / n_lugs_bolts
        make_cylinder(f"Wheel_{tag}_LugNut_{k+1}", radius=0.020 if not is_front else 0.015,
                      depth=0.075, segments=6, axis="X",
                      location=(sgn * (width * 0.185), r_pcd * math.sin(ang), r_pcd * math.cos(ang)),
                      mat_name="machined_steel", col=col, parent=spin_piv)

    # Массивная ступица и крышка планетарного редуктора (тёмно-серый чугун + 10 болтов по кругу + пробка масла!)
    make_cylinder(f"Wheel_{tag}_PlanetaryCap", radius=r_hub, r_top=r_hub * 0.88,
                  depth=0.16 if not is_front else 0.13, segments=28, axis="X",
                  location=(sgn * (width * 0.15), 0.0, 0.0), bevel=0.014,
                  mat_name="chassis_cast_iron", col=col, parent=spin_piv)
    for k in range(10):
        ang = 2.0 * math.pi * k / 10.0
        rb = r_hub * 0.78
        make_cylinder(f"Wheel_{tag}_PlanetaryBolt_{k+1}", radius=0.010, depth=0.036, segments=6, axis="X",
                      location=(sgn * (width * 0.30 if not is_front else width * 0.31),
                                rb * math.sin(ang), rb * math.cos(ang)),
                      mat_name="machined_steel", col=col, parent=spin_piv)
    # Масляная пробка планетарки (латунная/бронзовая!)
    make_cylinder(f"Wheel_{tag}_OilPlug", radius=0.018, depth=0.038, segments=6, axis="X",
                  location=(sgn * (width * 0.31 if not is_front else width * 0.32), 0.0, -r_hub * 0.35),
                  mat_name="synchro_bronze", col=col, parent=spin_piv)

    # Внутренний стальной фланец ступицы (связь колеса с бортовым редуктором моста!)
    make_cylinder(f"Wheel_{tag}_InnerHubFlange", radius=r_hub * 1.15, depth=0.22, segments=24, axis="X",
                  location=(-sgn * (width * 0.16), 0.0, 0.0),
                  mat_name="chassis_cast_iron", col=col, parent=spin_piv)


def _build_front_steering_fender(tag, sgn, steer_piv, col):
    """Переднее поворотное чёрное крыло над колесом 380/70 R24 (поворачивается вместе с колесом!)."""
    r_f = S.TR_F_TIRE_R + 0.058  # 0.638 м
    hw = S.TR_F_TIRE_W * 0.54    # 0.205 м (чуть шире шины)
    n_seg = 16
    a0, a1 = math.radians(-52.0), math.radians(+52.0)
    grid = []
    for i in range(n_seg):
        ang = a0 + (a1 - a0) * i / (n_seg - 1)
        yy = -r_f * math.sin(ang)
        zz =  r_f * math.cos(ang)
        grid.append([
            Vector((-hw, yy, zz - 0.035)),
            Vector((-hw * 0.85, yy, zz)),
            Vector(( 0.0, yy, zz + 0.010)),
            Vector(( hw * 0.85, yy, zz)),
            Vector(( hw, yy, zz - 0.035)),
        ])
    bm = build_grid_bmesh(grid)
    fend = create_mesh_object(f"FrontFender_{tag}", bm, mat_name="trim_black_matte",
                              col=col, parent=steer_piv, smooth=True, edge_split_deg=35.0)
    add_solidify(fend, thickness=0.012, offset=-1.0)
    # Изогнутый стальной кронштейн от поворотного кулака (внутри колеса) вверх к крылу!
    make_beam(f"FrontFender_Bracket1_{tag}",
              (-sgn * 0.21, 0.0, 0.02), (-sgn * 0.22, 0.0, r_f - 0.02),
              width=0.036, height=0.042, mat_name="chassis_dark_steel", col=col, parent=steer_piv)
    make_beam(f"FrontFender_Bracket2_{tag}",
              (-sgn * 0.22, 0.0, r_f - 0.02), (0.0, 0.0, r_f - 0.01),
              width=0.036, height=0.036, mat_name="chassis_dark_steel", col=col, parent=steer_piv)


def _build_trailer_wheel(tag, sgn, spin_piv, col):
    """Строит колесо двухосного сельхозприцепа 12.5/80-18 (Ø0.94 м) с 3D-протектором, диском и барабаном."""
    r_tire = S.TRL_TIRE_R      # 0.470
    r_rim  = S.TRL_RIM_R       # 0.2285
    w      = S.TRL_TIRE_W      # 0.320
    r_base = r_tire - 0.022

    bm_t = _build_tire_carcass_bm(r_rim, r_base, w, n_circ=44)
    _build_trailer_tread_to_bm(bm_t, r_base=r_base, r_outer=r_tire, width=w, n_circ=44)
    create_mesh_object(f"Wheel_{tag}_Tire", bm_t, mat_name="tire_rubber",
                       col=col, parent=spin_piv, smooth=True, edge_split_deg=38.0)

    # Серебристый стальной 18" диск прицепа
    make_hollow_cylinder(f"Wheel_{tag}_Rim", r_outer=r_rim + 0.012, r_inner=r_rim - 0.018,
                         depth=w * 0.80, segments=32, axis="X", mat_name="rim_silver", col=col, parent=spin_piv)
    make_cylinder(f"Wheel_{tag}_Dish", radius=r_rim - 0.012, depth=0.046, segments=28, axis="X",
                  location=(sgn * 0.04, 0.0, 0.0), bevel=0.008, mat_name="rim_silver", col=col, parent=spin_piv)
    # 6 колёсных болтов и выступающая красная/чугунная крышка ступицы
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0
        make_cylinder(f"Wheel_{tag}_Bolt_{k+1}", radius=0.013, depth=0.036, segments=6, axis="X",
                      location=(sgn * 0.072, 0.115 * math.sin(ang), 0.115 * math.cos(ang)),
                      mat_name="machined_steel", col=col, parent=spin_piv)
    make_cylinder(f"Wheel_{tag}_HubCap", radius=0.072, depth=0.090, segments=20, axis="X",
                  location=(sgn * 0.075, 0.0, 0.0), bevel=0.010,
                  mat_name="paint_trailer_red", col=col, parent=spin_piv)
    # Чугунный тормозной барабан и ступица с внутренней стороны диска (жёсткая связь колеса с осью прицепа!)
    make_cylinder(f"Wheel_{tag}_HubSpindle", radius=0.078, depth=0.24, segments=20, axis="X",
                  location=(-sgn * 0.04, 0.0, 0.0), mat_name="chassis_cast_iron", col=col, parent=spin_piv)
    make_cylinder(f"Wheel_{tag}_BrakeDrum", radius=0.175, depth=0.170, segments=24, axis="X",
                  location=(-sgn * 0.11, 0.0, 0.0), bevel=0.008,
                  mat_name="chassis_cast_iron", col=col, parent=spin_piv)


def build_wheels_and_brakes(root):
    """Строит все 8 колёс автопоезда (4 трактора с 3D-ёлочкой + 4 прицепа) и возвращает словарь пивотов."""
    col = get_or_create_collection("03_Wheels_Chevron_Planetary")
    pivots = {}

    # 1. Передние поворотные колёса трактора 4WD 380/70 R24 (Ø1.16 м)
    for sgn, side in ((-1, "L"), (1, "R")):
        tag = f"TR_F{side}"
        loc = (sgn * S.TR_F_HALF_TRACK, S.Y_TR_AXLE_F, S.TR_F_TIRE_R)
        st_piv = make_empty(f"Wheel_{tag}_Steer", location=loc, col=col, parent=root, size=0.14)
        sp_piv = make_empty(f"Wheel_{tag}_Spin", location=(0.0, 0.0, 0.0), col=col, parent=st_piv, size=0.12)
        pivots[f"Wheel_{tag}_Steer"] = st_piv
        pivots[f"Wheel_{tag}_Spin"]  = sp_piv
        _build_tractor_wheel(tag, sgn, S.TR_F_TIRE_R, S.TR_F_RIM_R, S.TR_F_TIRE_W,
                             lug_h=0.036, n_pairs=18, n_lugs_bolts=8, is_front=True, spin_piv=sp_piv, col=col)
        _build_front_steering_fender(tag, sgn, st_piv, col)
        # Неподвижный в плане вращения поворотный кулак + планетарный корпус внутри переднего колеса!
        make_cylinder(f"FrontKnuckle_Housing_{side}", radius=0.165, depth=0.18, segments=22, axis="X",
                      location=(-sgn * 0.16, 0.0, 0.0), bevel=0.010,
                      mat_name="chassis_cast_iron", col=col, parent=st_piv)

    # 2. Огромные задние колёса трактора 480/70 R34 (Ø1.62 м) + чугунные бортовые планетарные редукторы!
    for sgn, side in ((-1, "L"), (1, "R")):
        tag = f"TR_R{side}"
        loc = (sgn * S.TR_R_HALF_TRACK, S.Y_TR_AXLE_R, S.TR_R_TIRE_R)
        sp_piv = make_empty(f"Wheel_{tag}_Spin", location=loc, col=col, parent=root, size=0.16)
        pivots[f"Wheel_{tag}_Spin"] = sp_piv
        _build_tractor_wheel(tag, sgn, S.TR_R_TIRE_R, S.TR_R_RIM_R, S.TR_R_TIRE_W,
                             lug_h=0.045, n_pairs=20, n_lugs_bolts=8, is_front=False, spin_piv=sp_piv, col=col)

        # Массивный неподвижный чугунный корпус БОРТОВОГО ПЛАНЕТАРНОГО РЕДУКТОРА И МОКРЫХ ТОРМОЗОВ!
        # Идеально виден на 09_wheel_brake.jpg и 17_underbody.jpg, соединяет рукав моста и ступицу колеса!
        make_cylinder(f"RearPlanetary_Housing_{side}", radius=0.225, depth=0.28, segments=28, axis="X",
                      location=(sgn * (S.TR_R_HALF_TRACK - 0.28), S.Y_TR_AXLE_R, S.TR_R_TIRE_R),
                      bevel=0.015, mat_name="chassis_cast_iron", col=col, parent=root)
        # Оребрение охлаждения мокрых многодисковых тормозов на корпусе бортового редуктора
        for fi in range(5):
            fx = sgn * (S.TR_R_HALF_TRACK - 0.36 + fi * 0.036)
            make_cylinder(f"RearWetBrake_Fin_{side}_{fi+1}", radius=0.242, depth=0.012, segments=28, axis="X",
                          location=(fx, S.Y_TR_AXLE_R, S.TR_R_TIRE_R),
                          mat_name="chassis_cast_iron", col=col, parent=root)

    # 3. 4 колеса двухосного сельхозприцепа 12.5/80-18 (Ø0.94 м)
    for ax_tag, ay in (("F", S.Y_TRL_AXLE_F), ("R", S.Y_TRL_AXLE_R)):
        for sgn, side in ((-1, "L"), (1, "R")):
            tag = f"TRL_{ax_tag}{side}"
            loc = (sgn * S.TRL_HALF_TRACK, ay, S.TRL_TIRE_R)
            sp_piv = make_empty(f"Wheel_{tag}_Spin", location=loc, col=col, parent=root, size=0.12)
            pivots[f"Wheel_{tag}_Spin"] = sp_piv
            _build_trailer_wheel(tag, sgn, sp_piv, col)

    return pivots
