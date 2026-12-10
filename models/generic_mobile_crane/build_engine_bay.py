# -*- coding: utf-8 -*-
"""
Открываемый 2-створчатый моторный отсек в центральной части 3-осного шасси,
система охлаждения/интеркулер, выхлопная система и блок 3 аксиально-поршневых
гидронасосов автокрана (`generic_mobile_crane`, для 14_engine_bay.jpg и 04_all_6_open.jpg).
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_beam, make_rod, make_tube_along_points,
)


def build_engine_bay(root, eng_root):
    """Создаёт 2-створчатый капот моторного отсека, радиатор, выхлоп и блок гидронасосов крана."""
    col_bay = get_or_create_collection("07_EngineBay_HydPumps_Hood")

    # =========================================================================
    # 1. РАДИАТОР + ИНТЕРКУЛЕР + ВЕНТИЛЯТОР (над передним коробом аутригеров, Y = +0.64)
    # =========================================================================
    yr = S.Y_RADIATOR
    zr = 1.54
    make_box("EngBay_RadiatorCore", (0.86, 0.11, 0.56),
             location=(0.0, yr, zr), bevel=0.010, mat_name="radiator_fins", col=col_bay, parent=root, uv_box_scale=2.0)
    make_box("EngBay_RadiatorFrameTop", (0.90, 0.14, 0.06),
             location=(0.0, yr, zr + 0.29), bevel=0.008, mat_name="chassis_graphite", col=col_bay, parent=root)
    make_box("EngBay_RadiatorFrameBot", (0.90, 0.16, 0.08),
             location=(0.0, yr, zr - 0.29), bevel=0.008, mat_name="chassis_graphite", col=col_bay, parent=root)
    for sx in (-0.44, +0.44):
        make_box(f"EngBay_RadiatorSide_{sx:+.2f}", (0.06, 0.14, 0.62),
                 location=(sx, yr, zr), bevel=0.006, mat_name="chassis_graphite", col=col_bay, parent=root)
        # Опоры радиатора к раме шасси
        make_beam(f"EngBay_RadiatorMount_{sx:+.2f}", (sx, yr, zr - 0.30), (sx * 1.25, yr, S.Z_FRAME_TOP - 0.02),
                  width=0.08, height=0.08, mat_name="chassis_graphite", col=col_bay, parent=root)

    # Диффузор и 8-лопастной вентилятор охлаждения (между радиатором и передним шкивом дизеля!)
    make_hollow_cylinder("EngBay_FanShroud", r_outer=0.265, r_inner=0.235, depth=0.14, segments=32, axis="Y",
                         location=(0.0, yr - 0.12, zr - 0.04), mat_name="trim_black_matte", col=col_bay, parent=root)
    make_cylinder("EngBay_FanHub", radius=0.092, depth=0.08, segments=20, axis="Y",
                  location=(0.0, yr - 0.14, zr - 0.04), mat_name="cast_aluminum", col=col_bay, parent=root)
    make_rod("EngBay_FanDriveShaft", (0.0, yr - 0.16, zr - 0.04), (0.0, S.Y_ENG_FRONT + 0.07, S.Z_CRANK_AXIS + 0.16),
             radius=0.022, segments=12, mat_name="machined_steel", col=col_bay, parent=root)
    for bi in range(8):
        ang = 2.0 * math.pi * bi / 8.0
        bx = 0.140 * math.cos(ang)
        bz = 0.140 * math.sin(ang)
        make_box(f"EngBay_FanBlade_{bi}", (0.165, 0.016, 0.062),
                 location=(bx, yr - 0.14, zr - 0.04 + bz), rotation=(0.45, -ang, 0.0),
                 bevel=0.003, mat_name="trim_black_matte", col=col_bay, parent=root)

    # Патрубки охлаждения и наддува интеркулера (прочно соединяют дизель и радиатор!)
    make_tube_along_points(
        "EngBay_UpperCoolantHose",
        [(-0.08, S.Y_ENG_FRONT - 0.05, S.Z_CRANK_AXIS + 0.46), (-0.24, yr - 0.25, zr + 0.22), (-0.28, yr - 0.03, zr + 0.22)],
        radius=0.032, segments=12, samples=16, mat_name="rubber_black", col=col_bay, parent=root
    )
    make_tube_along_points(
        "EngBay_TurboChargePipe",
        [(+0.34, S.Y_ENG_CENTER + 0.05, S.Z_CRANK_AXIS + 0.58), (+0.42, yr - 0.22, zr + 0.14), (+0.36, yr - 0.02, zr + 0.12)],
        radius=0.036, segments=14, samples=18, mat_name="machined_aluminum", col=col_bay, parent=root
    )
    make_tube_along_points(
        "EngBay_IntercoolerToIntakePipe",
        [(-0.36, yr - 0.02, zr + 0.08), (-0.42, yr - 0.26, zr + 0.04), (-0.24, S.Y_ENG_FRONT - 0.10, S.Z_CRANK_AXIS + 0.50)],
        radius=0.036, segments=14, samples=18, mat_name="machined_aluminum", col=col_bay, parent=root
    )

    # Расширительный бачок ОЖ + цилиндрический воздушный фильтр-циклон + фильтры масла/топлива
    make_box("EngBay_CoolantTank", (0.20, 0.22, 0.16),
             location=(-0.36, yr - 0.18, zr + 0.24), bevel=0.018, mat_name="coolant_tank", col=col_bay, parent=root)
    make_cylinder("EngBay_CoolantCap", radius=0.030, depth=0.025, segments=14,
                  location=(-0.36, yr - 0.18, zr + 0.33), mat_name="paint_cobalt_blue", col=col_bay, parent=root)
    make_cylinder("EngBay_AirFilterDrum", radius=0.125, depth=0.44, segments=24, axis="Y",
                  location=(-0.48, -0.32, 1.62), bevel=0.014, mat_name="trim_black_matte", col=col_bay, parent=root)
    make_tube_along_points(
        "EngBay_AirFilterToTurbo",
        [(-0.48, -0.10, 1.62), (-0.42, +0.18, 1.72), (+0.34, S.Y_ENG_CENTER + 0.12, S.Z_CRANK_AXIS + 0.58)],
        radius=0.042, segments=12, samples=18, mat_name="rubber_black", col=col_bay, parent=root
    )
    # Масляный (синий) и топливный (белый) фильтры на левом борту блока дизеля
    make_cylinder("EngBay_OilFilter", radius=0.048, depth=0.18, segments=18,
                  location=(-0.28, -0.45, 1.38), bevel=0.008, mat_name="oil_filter_blue", col=col_bay, parent=root)
    make_cylinder("EngBay_FuelFilter", radius=0.042, depth=0.16, segments=18,
                  location=(-0.28, -0.62, 1.38), bevel=0.008, mat_name="fuel_filter_white", col=col_bay, parent=root)
    make_box("EngBay_FilterBracket", (0.14, 0.32, 0.08),
             location=(-0.22, -0.53, 1.48), bevel=0.006, mat_name="cast_aluminum", col=col_bay, parent=root)

    # =========================================================================
    # 2. ВЫХЛОПНАЯ СИСТЕМА С ГЛУШИТЕЛЕМ-БАНКОЙ И ЗАЩИТНЫМ КОЖУХОМ (справа!)
    # =========================================================================
    make_cylinder("EngBay_ExhaustMuffler", radius=0.145, depth=0.68, segments=26, axis="Y",
                  location=(+0.52, -0.48, 1.54), bevel=0.018, mat_name="exhaust_steel", col=col_bay, parent=root)
    make_tube_along_points(
        "EngBay_TurboDownpipe",
        [(+0.34, S.Y_ENG_CENTER - 0.11, S.Z_CRANK_AXIS + 0.58), (+0.48, -0.42, 1.74), (+0.52, -0.22, 1.54)],
        radius=0.046, segments=14, samples=16, mat_name="exhaust_steel", col=col_bay, parent=root
    )
    make_tube_along_points(
        "EngBay_ExhaustTailpipe",
        [(+0.52, -0.80, 1.54), (+0.74, -0.84, 1.52), (+0.82, -0.84, 1.84), (+0.88, -0.84, 1.92)],
        radius=0.044, segments=14, samples=16, mat_name="chrome", col=col_bay, parent=root
    )

    # =========================================================================
    # 3. БЛОК 3 АКСИАЛЬНО-ПОРШНЕВЫХ ГИДРОНАСОСОВ КРАНА (PTO HYDRAULIC PUMPS!)
    #    (установлены на фланце PTO справа-сзади дизеля, прекрасно видны в 14_engine_bay.jpg!)
    # =========================================================================
    px_base, py_base, pz_base = +0.34, -0.98, 1.38
    make_box("HydPump_ManifoldBlock", (0.26, 0.24, 0.24),
             location=(px_base, py_base, pz_base), bevel=0.012, mat_name="cast_aluminum", col=col_bay, parent=root)
    # 3 аксиально-поршневых насоса в кобальтово-синем корпусе (хорошо видны в моторном отсеке сбоку от дизеля!)
    pump_specs = [
        ("MainBoomWinch", (px_base + 0.06, py_base + 0.24, pz_base + 0.14), 0.108, 0.28),
        ("SlewOutrigger", (px_base + 0.06, py_base + 0.48, pz_base + 0.14), 0.092, 0.22),
        ("SteerPilot",    (px_base - 0.10, py_base + 0.22, pz_base + 0.24), 0.072, 0.18),
    ]
    for pname, ploc, prad, plen in pump_specs:
        make_cylinder(f"HydPump_{pname}", radius=prad, depth=plen, segments=22, axis="Y",
                      location=ploc, bevel=0.010, mat_name="pump_blue_housing", col=col_bay, parent=root)
        make_cylinder(f"HydPump_{pname}_EndCap", radius=prad * 0.85, depth=0.04, segments=18, axis="Y",
                      location=(ploc[0], ploc[1] + plen * 0.5, ploc[2]), bevel=0.005,
                      mat_name="machined_steel", col=col_bay, parent=root)
    # Пучок 4 толстых рукавов высокого давления РВД от гидронасосов к гидробаку и ОПУ!
    for hi, dz_h in enumerate((-0.05, 0.00, +0.05, +0.10)):
        make_tube_along_points(
            f"HydPump_HighPressHose_{hi+1}",
            [(px_base + 0.08, py_base + 0.26, pz_base + 0.08 + dz_h),
             (+0.62, py_base + 0.20 + hi * 0.08, pz_base + 0.12 + dz_h),
             (+0.86, -0.35 + hi * 0.06, 1.32)],
            radius=0.018, segments=10, samples=16, mat_name="hydraulic_hose", col=col_bay, parent=root
        )

    # =========================================================================
    # 4. ДВУХСТВОРЧАТЫЙ ОТКРЫВАЕМЫЙ МОТОРНЫЙ КАПОТ НА ПАЛУБЕ ШАССИ (open_hood!)
    #    (закрывает дизель 10.5L и гидронасосы; при open_hood=1 раскрывается на 72°!)
    # =========================================================================
    # Передняя и задняя неподвижные перегородки моторного кожуха на палубе
    hood_len = S.Y_HOOD_FRONT - S.Y_HOOD_REAR   # 1.96 м
    y_hm = 0.5 * (S.Y_HOOD_FRONT + S.Y_HOOD_REAR)  # -0.06 м
    make_box("EngineBay_FrontBulkhead", (1.46, 0.08, 0.48),
             location=(0.0, S.Y_HOOD_FRONT, 1.66), bevel=0.012, mat_name="paint_white", col=col_bay, parent=root)
    make_box("EngineBay_FrontGrille", (1.10, 0.095, 0.34),
             location=(0.0, S.Y_HOOD_FRONT, 1.67), bevel=0.006, mat_name="grille_black_mesh", col=col_bay, parent=root)
    make_box("EngineBay_RearBulkhead", (1.46, 0.08, 0.48),
             location=(0.0, S.Y_HOOD_REAR, 1.66), bevel=0.012, mat_name="paint_white", col=col_bay, parent=root)

    # Левая и правая откидные створки капота (пивоты на боковых кромках палубы ±0.72 м!)
    hood_pivots = {}
    for side, sname, p_loc in ((-1, "L", S.PIVOT_HOOD_L), (+1, "R", S.PIVOT_HOOD_R)):
        hpiv = make_empty(f"EngineHood_{sname}_Pivot", location=p_loc, col=col_bay, parent=root, size=0.12)
        hood_pivots[f"Hood_{sname}"] = hpiv
        # Боковая стенка створки (от z_loc = -0.10 до +0.34, x_loc = 0)
        make_box(f"EngineHood_{sname}_SidePanel", (0.045, hood_len - 0.08, 0.42),
                 location=(0.0, 0.0, 0.14), bevel=0.010, mat_name="paint_white", col=col_bay, parent=hpiv)
        # Верхняя крышка половинки капота (от x_loc = 0 до центра -side*0.72!)
        make_box(f"EngineHood_{sname}_TopLid", (0.72, hood_len - 0.08, 0.045),
                 location=(-side * 0.36, 0.0, 0.35), bevel=0.010, mat_name="paint_white", col=col_bay, parent=hpiv)
        # Кобальтово-синяя продольная окантовка и вентиляционные решётки сверху створки!
        make_box(f"EngineHood_{sname}_BlueTrim", (0.055, hood_len - 0.14, 0.11),
                 location=(side * 0.005, 0.0, 0.02), bevel=0.005, mat_name="paint_cobalt_blue", col=col_bay, parent=hpiv)
        make_box(f"EngineHood_{sname}_TopVent", (0.44, 1.34, 0.054),
                 location=(-side * 0.34, 0.0, 0.355), bevel=0.006, mat_name="grille_black_mesh", col=col_bay, parent=hpiv)
        # 2 наружные стальные петли (гарантируют физический контакт с палубой в BVH!)
        for hy in (-0.65, +0.65):
            make_cylinder(f"EngineHood_{sname}_Hinge_{hy:+.2f}", radius=0.018, depth=0.10, segments=12, axis="Y",
                          location=(0.0, hy, -0.06), mat_name="chassis_graphite", col=col_bay, parent=hpiv)
        # Ручка-защёлка капота
        make_box(f"EngineHood_{sname}_Latch", (0.04, 0.16, 0.04),
                 location=(side * 0.03, 0.0, 0.24), bevel=0.005, mat_name="trim_black_matte", col=col_bay, parent=hpiv)

    return hood_pivots
