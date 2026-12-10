# -*- coding: utf-8 -*-
"""
6 вездеходных колёс 16.00 R25 (Ø1.36 м, ширина 0.44 м) автокрана 6×6 (`generic_mobile_crane`):
- объёмный 3D-протектор All-Terrain (28 рядов глубоких внедорожных грунтозацепов и плечевых блоков);
- 10-шпилечные многокомпонентные стальные диски 25" с замочным ободным кольцом;
- массивные планетарные бортовые ступицы (кобальтово-синий корпус + 12 болтов крышки + сливная пробка);
- мощные барабанные/дисковые тормозные узлы с пневмокамерами на всех 6 колёсах;
- подруливание 1-й и 3-й осей (`Steer` пивоты) и синхронное вращение всех 6 колёс (`Spin` пивоты).
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, create_mesh_object,
)


def _build_all_terrain_tire_mesh(name, r_outer, r_rim, width, col, parent):
    """Строит вездеходную шину 16.00 R25 (Ø1.36 м, W=0.44 м) с глубоким 3D-протектором."""
    bm = bmesh.new()
    segs = 56
    r_base = r_outer - 0.024
    r_sh = r_base - 0.020
    hw = width * 0.5

    # Профиль поперечного сечения шины (боковины + плечо + беговая дорожка)
    profile = [
        (-hw * 0.78, r_rim - 0.005),
        (-hw * 0.90, r_rim + 0.065),
        (-hw * 1.00, r_rim + (r_sh - r_rim) * 0.48),
        (-hw * 0.98, r_sh - 0.035),
        (-hw * 0.86, r_base),
        (-hw * 0.36, r_base + 0.006),
        ( 0.00,      r_base + 0.008),
        (+hw * 0.36, r_base + 0.006),
        (+hw * 0.86, r_base),
        (+hw * 0.98, r_sh - 0.035),
        (+hw * 1.00, r_rim + (r_sh - r_rim) * 0.48),
        (+hw * 0.90, r_rim + 0.065),
        (+hw * 0.78, r_rim - 0.005),
    ]
    n_p = len(profile)
    rings = []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        ring = [bm.verts.new((px, rad * ca, rad * sa)) for (px, rad) in profile]
        rings.append(ring)
    for k in range(segs):
        k2 = (k + 1) % segs
        for p in range(n_p - 1):
            bm.faces.new((rings[k][p], rings[k2][p], rings[k2][p + 1], rings[k][p + 1]))
        bm.faces.new((rings[k][-1], rings[k2][-1], rings[k2][0], rings[k][0]))

    # Объёмные 3D-шашки протектора All-Terrain (28 пар наружных плечевых + 28 центральных шевронных блоков!)
    n_lugs = 28
    lug_h = 0.026
    for i in range(n_lugs):
        a0 = 2.0 * math.pi * i / n_lugs
        step = 2.0 * math.pi / n_lugs
        for side_s in (-1.0, +1.0):
            phase = 0.0 if side_s < 0 else step * 0.5
            # Плечевой мощный грунтозацеп (с лёгким диагональным скосом!)
            a_a = a0 + phase
            a_b = a_a + step * 0.48
            a_c = a_a + step * 0.14
            a_d = a_b + step * 0.14
            x_out = side_s * hw * 0.90
            x_in  = side_s * hw * 0.24
            r0 = r_base - 0.008
            r1 = r_base + lug_h
            pts_b = [
                (x_out, r0 * math.cos(a_a), r0 * math.sin(a_a)),
                (x_out, r0 * math.cos(a_b), r0 * math.sin(a_b)),
                (x_in,  r0 * math.cos(a_d), r0 * math.sin(a_d)),
                (x_in,  r0 * math.cos(a_c), r0 * math.sin(a_c)),
            ]
            pts_t = [
                (x_out * 0.96, r1 * math.cos(a_a + 0.012), r1 * math.sin(a_a + 0.012)),
                (x_out * 0.96, r1 * math.cos(a_b - 0.012), r1 * math.sin(a_b - 0.012)),
                (x_in * 1.04,  (r1 + 0.004) * math.cos(a_d - 0.012), (r1 + 0.004) * math.sin(a_d - 0.012)),
                (x_in * 1.04,  (r1 + 0.004) * math.cos(a_c + 0.012), (r1 + 0.004) * math.sin(a_c + 0.012)),
            ]
            vb = [bm.verts.new(p) for p in pts_b]
            vt = [bm.verts.new(p) for p in pts_t]
            bm.faces.new((vt[0], vt[1], vt[2], vt[3]))
            for m in range(4):
                m2 = (m + 1) % 4
                bm.faces.new((vb[m], vb[m2], vt[m2], vt[m]))

        # Центральный усиленный блок протектора (для устойчивости на шоссе 80 км/ч)
        ac1 = a0 + step * 0.12
        ac2 = a0 + step * 0.62
        r0 = r_base - 0.006
        r1 = r_base + lug_h + 0.003
        xc = hw * 0.16
        vb = [
            bm.verts.new((-xc, r0 * math.cos(ac1), r0 * math.sin(ac1))),
            bm.verts.new((-xc, r0 * math.cos(ac2), r0 * math.sin(ac2))),
            bm.verts.new((+xc, r0 * math.cos(ac2), r0 * math.sin(ac2))),
            bm.verts.new((+xc, r0 * math.cos(ac1), r0 * math.sin(ac1))),
        ]
        vt = [
            bm.verts.new((-xc * 0.88, r1 * math.cos(ac1 + 0.01), r1 * math.sin(ac1 + 0.01))),
            bm.verts.new((-xc * 0.88, r1 * math.cos(ac2 - 0.01), r1 * math.sin(ac2 - 0.01))),
            bm.verts.new((+xc * 0.88, r1 * math.cos(ac2 - 0.01), r1 * math.sin(ac2 - 0.01))),
            bm.verts.new((+xc * 0.88, r1 * math.cos(ac1 + 0.01), r1 * math.sin(ac1 + 0.01))),
        ]
        bm.faces.new((vt[0], vt[1], vt[2], vt[3]))
        for m in range(4):
            m2 = (m + 1) % 4
            bm.faces.new((vb[m], vb[m2], vt[m2], vt[m]))

    return create_mesh_object(name, bm, mat_name="tire_rubber", col=col, parent=parent,
                              smooth=True, edge_split_deg=38.0)


def _build_rim_and_planetary_hub(tag, side, col, spin_piv):
    """Строит 25-дюймовый 10-шпилечный стальной диск + планетарную бортовую ступицу."""
    r_rim = S.RIM_R
    # Основной цилиндрический обод диска
    make_hollow_cylinder(f"{tag}_RimBarrel", r_outer=r_rim + 0.008, r_inner=r_rim - 0.022,
                         depth=0.36, segments=40, axis="X", location=(0.0, 0.0, 0.0),
                         mat_name="rim_steel_silver", col=col, parent=spin_piv)
    # Наружный бортовой замочный фланец многокомпонентного 25" диска (характерная черта автокранов!)
    make_hollow_cylinder(f"{tag}_RimLockRing", r_outer=r_rim + 0.028, r_inner=r_rim - 0.036,
                         depth=0.038, segments=40, axis="X", location=(side * 0.165, 0.0, 0.0),
                         mat_name="rim_steel_silver", col=col, parent=spin_piv)
    make_hollow_cylinder(f"{tag}_RimInnerLip", r_outer=r_rim + 0.022, r_inner=r_rim - 0.028,
                         depth=0.034, segments=40, axis="X", location=(-side * 0.168, 0.0, 0.0),
                         mat_name="rim_steel_silver", col=col, parent=spin_piv)

    # Центральный конический диск колеса (с 10-шпилечной ступичной посадкой)
    make_cylinder(f"{tag}_RimDishOuter", radius=r_rim - 0.014, r_top=0.200, depth=0.055, segments=40, axis="X",
                  location=(side * 0.048, 0.0, 0.0),
                  rotation=(0.0, math.pi if side < 0 else 0.0, 0.0),
                  bevel=0.006, mat_name="rim_steel_silver", col=col, parent=spin_piv)
    # 10 овальных вентиляционных окон-прорезей (имитация тёмными заглублёнными вставками)
    for k in range(10):
        a = 2.0 * math.pi * k / 10.0 + math.pi / 10.0
        ry = 0.252 * math.cos(a)
        rz = 0.252 * math.sin(a)
        make_cylinder(f"{tag}_RimVent_{k}", radius=0.026, depth=0.024, segments=12, axis="X",
                      location=(side * 0.068, ry, rz), mat_name="chassis_graphite", col=col, parent=spin_piv)

    # ПЛАНЕТАРНАЯ БОРТОВАЯ СТУПИЦА (Planetary Hub Reduction — визитная карточка All-Terrain 6×6!)
    make_cylinder(f"{tag}_PlanetaryHub_Base", radius=0.195, depth=0.14, segments=32, axis="X",
                  location=(side * 0.105, 0.0, 0.0), bevel=0.008, mat_name="hub_cobalt", col=col, parent=spin_piv)
    make_cylinder(f"{tag}_PlanetaryHub_Cap", radius=0.145, depth=0.09, segments=28, axis="X",
                  location=(side * 0.175, 0.0, 0.0), bevel=0.010, mat_name="chassis_graphite", col=col, parent=spin_piv)
    # Пробка уровня трансмиссионного масла планетарки (блестящий шестигранник по центру)
    make_cylinder(f"{tag}_PlanetaryHub_Plug", radius=0.022, depth=0.024, segments=6, axis="X",
                  location=(side * 0.222, 0.0, 0.0), mat_name="machined_steel", col=col, parent=spin_piv)

    # 10 мощных колёсных шпилек с хромированными гайками (M22x1.5) на окружности R = 0.168 м (чётко выступают наружу!)
    for k in range(10):
        a = 2.0 * math.pi * k / 10.0
        ly = 0.168 * math.cos(a)
        lz = 0.168 * math.sin(a)
        make_cylinder(f"{tag}_LugNut_{k}", radius=0.016, depth=0.056, segments=6, axis="X",
                      location=(side * 0.172, ly, lz), bevel=0.002, mat_name="chrome", col=col, parent=spin_piv)

    # 12 болтов крышки планетарного редуктора на окружности R = 0.118 м
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        by = 0.118 * math.cos(a)
        bz = 0.118 * math.sin(a)
        make_cylinder(f"{tag}_HubBolt_{k}", radius=0.009, depth=0.022, segments=6, axis="X",
                      location=(side * 0.218, by, bz), mat_name="machined_steel", col=col, parent=spin_piv)


def _build_brake_and_knuckle(tag, side, col, steer_piv):
    """Внутренний силовой поворотный кулак, тормозной барабан/диск и пневмокамера (не вращается с колесом!)."""
    # Мощная цапфа / ступичный мост, прочно смыкающийся с балкой моста (X = ±0.80 м -> локально -side*0.248 м!)
    make_cylinder(f"{tag}_SpindleBridge", radius=0.115, depth=0.26, segments=24, axis="X",
                  location=(-side * 0.155, 0.0, 0.0), mat_name="cast_iron_block", col=col, parent=steer_piv)
    # Массивный тормозной барабан (Ø0.51 м) с охлаждающими рёбрами внутри 25" обода
    make_cylinder(f"{tag}_BrakeDrum", radius=0.248, depth=0.20, segments=32, axis="X",
                  location=(-side * 0.075, 0.0, 0.0), bevel=0.010, mat_name="cast_iron_block", col=col, parent=steer_piv)
    make_cylinder(f"{tag}_BrakeBackingPlate", radius=0.258, depth=0.028, segments=32, axis="X",
                  location=(-side * 0.175, 0.0, 0.0), bevel=0.004, mat_name="chassis_graphite", col=col, parent=steer_piv)
    # Тормозной суппорт/разжимной кулак и пневматический энергоаккумулятор тормозов!
    make_cylinder(f"{tag}_BrakeAirChamber", radius=0.076, depth=0.17, segments=20, axis="Z",
                  location=(-side * 0.225, -0.09, 0.20), bevel=0.008, mat_name="graphite_panel", col=col, parent=steer_piv)
    make_box(f"{tag}_BrakeChamberBracket", (0.10, 0.09, 0.14),
             location=(-side * 0.205, -0.07, 0.12), bevel=0.006, mat_name="forged_steel", col=col, parent=steer_piv)


def build_wheels_and_brakes(root):
    """Создаёт все 6 вездеходных колёс 16.00 R25 с 3D-протектором, планетарными ступицами и тормозами."""
    col_w = get_or_create_collection("03_Wheels_1600R25_Brakes")
    wheel_pivots = {}

    for ax_i, ya in enumerate(S.AXLE_Y_LIST, start=1):
        for side, sname in ((-1, "L"), (+1, "R")):
            tag = f"Wheel_Ax{ax_i}_{sname}"
            # Пивот подруливания (на шкворне ±0.84 м или по центру колеса ±1.048 м — ставим на ±1.048, чтобы не задевать арки)
            steer_piv = make_empty(f"{tag}_Steer", location=(side * S.HALF_TRACK, ya, S.Z_AXLE),
                                   col=col_w, parent=root, size=0.14)
            spin_piv = make_empty(f"{tag}_Spin", location=(0.0, 0.0, 0.0),
                                  col=col_w, parent=steer_piv, size=0.12)
            wheel_pivots[f"{tag}_Steer"] = steer_piv
            wheel_pivots[f"{tag}_Spin"] = spin_piv

            _build_brake_and_knuckle(tag, side, col_w, steer_piv)
            _build_all_terrain_tire_mesh(f"{tag}_Tire_1600R25", S.TIRE_R, S.RIM_R, S.TIRE_W, col_w, spin_piv)
            _build_rim_and_planetary_hub(tag, side, col_w, spin_piv)

    return wheel_pivots
