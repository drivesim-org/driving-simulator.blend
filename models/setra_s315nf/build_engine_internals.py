# -*- coding: utf-8 -*-
"""
Горизонтальный (лежачий) 6-цилиндровый рядный турбодизель Mercedes-Benz OM 457 hLA (R6 12.0L, 299 л.с.)
в заднем моторном отсеке Setra S 315 NF (1996) с полным учебным разрезом внутренних механизмов:
- Продольный 7-опорный коленвал (ось Y, X = -0.34 м, Z = 0.545 м, 6 шатунных шеек 1-5-3-6-2-4 под 120°,
  массивные противовесы, передний маховик на КПП ZF и задний демпферный шкив, драйвер engine_crank_deg!);
- Аутентичный горизонтальный наклон блока цилиндров (+76° к правому борту под задний диван S 315 NF!);
- 6 крупных дизельных поршней (Ø128 мм, ход 155 мм = 11 967 см³!) с кольцами и 6 кованых шатунов;
- 6 чугунных цилиндровых гильз, массивный блок R6, боковой маслоподдон, медная прокладка ГБЦ;
- 24-клапанная ГБЦ (по 4 клапана на цилиндр: 2 впускных + 2 выпускных = 24 клапана и 24 пружины!),
  распредвал, шестерни ГРМ, 12 толкателей и коромысел;
- 6 индивидуальных насос-секций ТНВД PLD (Pumpe-Leitung-Düse) с 6 стальными трубками высокого давления
  к 6 центральным дизельным форсункам и фирменная клапанная крышка MERCEDES-BENZ OM 457 hLA!
"""

import math
import bpy

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty,
    make_box, make_cylinder, make_hollow_cylinder,
    make_coil_spring, make_helical_gear, make_tube_along_points,
    assign_planar_uv,
)


def build_engine_internals(root):
    """Строит горизонтальный 12-литровый 6-цилиндровый дизель Mercedes-Benz OM 457 hLA (24V, 299 л.с.)."""
    col = get_or_create_collection("06_Engine_OM457_hLA_12L")
    # Аутентичная горизонтальная ("лежачая", hLA) установка: блок наклонён на +76° в сторону правого борта (+X)
    # под задним подиумом дивана Setra S 315 NF! Ось коленвала Y остаётся строго продольной!
    eng_root = make_empty(
        "Engine_OM457_Root",
        location=(S.X_ENG, S.Y_ENG_CENTER, S.Z_CRANK_AXIS),
        rotation=(0.0, math.radians(76.0), 0.0),
        col=col, parent=root, size=0.08,
    )
    crank_piv = make_empty("Engine_OM457_CrankPivot", location=(0.0, 0.0, 0.0),
                           col=col, parent=eng_root, size=0.06)

    # 6 цилиндров вдоль оси Y (межцилиндровый шаг 162 мм -> длина блока ~1.08 м!)
    cyl_ys = [(-2.5 + i) * S.CYL_PITCH for i in range(6)]
    crank_phases_deg = [0.0, 240.0, 120.0, 120.0, 240.0, 0.0]
    r_crank = S.CYL_STROKE * 0.5  # 0.0775 м
    l_rod = 0.255                 # длина шатуна OM 457 (12.0L!)

    # 1. КОЛЕНВАЛ OM 457 (вращается вокруг продольной оси Y!)
    make_cylinder("OM457_Crankshaft_Core", radius=0.050, depth=1.16, segments=28, axis="Y",
                  location=(0.0, 0.0, 0.0), mat_name="machined_steel", col=col, parent=crank_piv)
    for idx in range(7):
        ym = (-3.0 + idx) * S.CYL_PITCH
        make_cylinder(f"OM457_MainJournal_{idx}", radius=0.055, depth=0.042, segments=24, axis="Y",
                      location=(0.0, ym, 0.0), mat_name="machined_steel", col=col, parent=crank_piv)

    # Передний маховик (Y = +0.555 -> жёстко стыкуется с колоколом КПП ZF!) + задний демпферный шкив (Y = -0.565)
    make_cylinder("OM457_Flywheel", radius=0.228, depth=0.048, segments=40, axis="Y",
                  location=(0.0, 0.555, 0.0), bevel=0.006, mat_name="forged_steel", col=col, parent=crank_piv)
    make_helical_gear("OM457_Flywheel_RingGear", teeth=60, pitch_radius=0.234, width=0.020, bore_radius=0.212,
                      helix_deg=0.0, axis="Y", location=(0.0, 0.555, 0.0),
                      mat_name="machined_steel", col=col, parent=crank_piv, slices=1)
    make_cylinder("OM457_RearDamperPulley", radius=0.125, depth=0.056, segments=32, axis="Y",
                  location=(0.0, -0.565, 0.0), bevel=0.008, mat_name="forged_steel", col=col, parent=crank_piv)
    make_helical_gear("OM457_CrankTimingGear", teeth=26, pitch_radius=0.060, width=0.026, bore_radius=0.036,
                      helix_deg=18.0, axis="Y", location=(0.0, -0.500, 0.0),
                      mat_name="machined_steel", col=col, parent=crank_piv, slices=2)

    # 2. 6 ШАТУННЫХ ШЕЕК, ПРОТИВОВЕСЫ, 6 ШАТУНОВ, 6 ПОРШНЕЙ Ø128 мм И 6 ЧУГУННЫХ ГИЛЬЗ!
    for i, (yc, deg) in enumerate(zip(cyl_ys, crank_phases_deg)):
        ang = math.radians(deg + 24.0)
        px = r_crank * math.sin(ang)
        pz = r_crank * math.cos(ang)
        z_pin = pz + math.sqrt(max(0.001, l_rod * l_rod - px * px))

        make_cylinder(f"OM457_CrankPin_{i+1}", radius=0.042, depth=0.052, segments=20, axis="Y",
                      location=(px, yc, pz), mat_name="machined_steel", col=col, parent=crank_piv)
        for dy_w, wtag in [(-0.042, "R"), (0.042, "F")]:
            make_box(f"OM457_CrankWeb_{i+1}_{wtag}", size=(0.092, 0.026, 0.172),
                     location=(px * 0.25, yc + dy_w, pz * 0.25), rotation=(0.0, -ang, 0.0),
                     bevel=0.009, mat_name="forged_steel", col=col, parent=crank_piv)

        rod_tilt = math.atan2(-px, z_pin - pz)
        make_hollow_cylinder(f"OM457_ConRod_BigEnd_{i+1}", r_outer=0.055, r_inner=0.042, depth=0.046,
                             segments=20, axis="Y", location=(px, yc, pz),
                             mat_name="forged_steel", col=col, parent=eng_root)
        make_box(f"OM457_ConRod_Beam_{i+1}", size=(0.028, 0.024, l_rod - 0.045),
                 location=(0.5 * px, yc, 0.5 * (pz + z_pin)), rotation=(0.0, -rod_tilt, 0.0),
                 bevel=0.005, mat_name="forged_steel", col=col, parent=eng_root)

        # Крупный дизельный поршень Ø128 мм + палец + 3 поршневых кольца!
        make_cylinder(f"OM457_Piston_{i+1}", radius=S.CYL_BORE * 0.495, depth=0.112, segments=28, axis="Z",
                      location=(0.0, yc, z_pin + 0.016), bevel=0.005,
                      mat_name="machined_aluminum", col=col, parent=eng_root)
        make_cylinder(f"OM457_WristPin_{i+1}", radius=0.022, depth=0.110, segments=16, axis="Y",
                      location=(0.0, yc, z_pin), mat_name="machined_steel", col=col, parent=eng_root)
        for rk, dz_r in enumerate([0.052, 0.036, 0.020]):
            make_hollow_cylinder(f"OM457_PistonRing_{i+1}_{rk}", r_outer=S.CYL_BORE * 0.502,
                                 r_inner=S.CYL_BORE * 0.46, depth=0.005, segments=28, axis="Z",
                                 location=(0.0, yc, z_pin + dz_r), mat_name="forged_steel", col=col, parent=eng_root)

        # Чугунная гильза цилиндра (скрывается при учебном разрезе 15_engine_cutaway!)
        make_hollow_cylinder(f"Cyl{i+1}_Liner", r_outer=S.CYL_BORE * 0.56, r_inner=S.CYL_BORE * 0.505,
                             depth=0.310, segments=28, axis="Z", location=(0.0, yc, 0.285),
                             mat_name="cast_iron_block", col=col, parent=eng_root)

    # 3. 24-КЛАПАННЫЙ ГРМ OM 457 hLA (по 4 клапана на цилиндр = 24 клапана и 24 пружины!), РАСПРЕДВАЛ И 6 ТНВД PLD!
    z_deck = 0.460
    make_box("OM457_HeadGasket_Copper", size=(0.28, 1.04, 0.007),
             location=(0.0, 0.0, z_deck), mat_name="copper", col=col, parent=eng_root)

    # Распредвал + шестерни ГРМ + ось коромысел
    make_cylinder("OM457_Camshaft", radius=0.025, depth=1.06, segments=22, axis="Y",
                  location=(-0.135, -0.02, 0.320), mat_name="machined_steel", col=col, parent=eng_root)
    make_helical_gear("OM457_CamTimingGear", teeth=52, pitch_radius=0.112, width=0.026, bore_radius=0.025,
                      helix_deg=-18.0, axis="Y", location=(-0.135, -0.500, 0.320),
                      mat_name="machined_steel", col=col, parent=eng_root, slices=2)
    make_helical_gear("OM457_IdlerTimingGear", teeth=34, pitch_radius=0.074, width=0.026, bore_radius=0.020,
                      helix_deg=18.0, axis="Y", location=(-0.068, -0.500, 0.160),
                      mat_name="synchro_bronze", col=col, parent=eng_root, slices=2)
    make_cylinder("OM457_RockerShaft", radius=0.018, depth=1.02, segments=18, axis="Y",
                  location=(0.0, 0.0, z_deck + 0.158), mat_name="machined_steel", col=col, parent=eng_root)

    for i, yc in enumerate(cyl_ys):
        # 4 клапана на цилиндр (2 впускных + 2 выпускных = 24 клапана OM 457 hLA!)
        valves_xy = [
            (-0.032, yc - 0.030, 0.021), (-0.032, yc + 0.030, 0.021),
            ( 0.032, yc - 0.030, 0.019), ( 0.032, yc + 0.030, 0.019),
        ]
        for vk, (vx, vy, vr) in enumerate(valves_xy):
            make_cylinder(f"OM457_ValveDisc_{i+1}_{vk}", radius=vr, depth=0.008, segments=16, axis="Z",
                          location=(vx, vy, z_deck + 0.006), mat_name="machined_steel", col=col, parent=eng_root)
            make_cylinder(f"OM457_ValveStem_{i+1}_{vk}", radius=0.0048, depth=0.135, segments=10, axis="Z",
                          location=(vx, vy, z_deck + 0.072), mat_name="machined_steel", col=col, parent=eng_root)
            make_coil_spring(f"OM457_ValveSpring_{i+1}_{vk}", radius=0.014, wire_radius=0.0024, height=0.068,
                             turns=4.5, segs_per_turn=14, wire_segs=6,
                             location=(vx, vy, z_deck + 0.094), mat_name="forged_steel", col=col, parent=eng_root)
            # Верхняя тарелка клапанной пружины (фиксирует пружину на стержне клапана!)
            make_cylinder(f"OM457_ValveRetainer_{i+1}_{vk}", radius=0.017, depth=0.010, segments=14, axis="Z",
                          location=(vx, vy, z_deck + 0.128), mat_name="machined_steel", col=col, parent=eng_root)
        # 2 штанги толкателей + коромысла с мостиками на 4 клапана
        for pk, dy_p in enumerate([-0.028, 0.028]):
            make_cylinder(f"OM457_Pushrod_{i+1}_{pk}", radius=0.006, depth=0.30, segments=8, axis="Z",
                          location=(-0.122, yc + dy_p, z_deck + 0.020), rotation=(0.0, 0.14, 0.0),
                          mat_name="machined_steel", col=col, parent=eng_root)
            make_box(f"OM457_RockerArm_{i+1}_{pk}", size=(0.148, 0.020, 0.022),
                     location=(-0.036, yc + dy_p, z_deck + 0.158), bevel=0.003,
                     mat_name="forged_steel", col=col, parent=eng_root)

        # 6 индивидуальных насос-секций ТНВД PLD + трубки высокого давления + центральная форсунка!
        make_cylinder(f"OM457_PLD_UnitPump_{i+1}", radius=0.027, depth=0.130, segments=16, axis="Z",
                      location=(-0.195, yc, 0.395), bevel=0.005,
                      mat_name="machined_steel", col=col, parent=eng_root)
        make_box(f"OM457_PLD_Solenoid_{i+1}", size=(0.048, 0.046, 0.052),
                 location=(-0.220, yc, 0.428), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=eng_root)
        make_tube_along_points(
            f"OM457_PLD_HighPressLine_{i+1}",
            [(-0.195, yc, 0.460), (-0.180, yc, 0.545), (-0.075, yc, 0.570), (0.000, yc, 0.555)],
            radius=0.006, segments=8, samples=12, mat_name="machined_steel", col=col, parent=eng_root
        )
        make_cylinder(f"OM457_Injector_{i+1}", radius=0.012, depth=0.130, segments=12, axis="Z",
                      location=(0.000, yc, z_deck + 0.072), mat_name="synchro_bronze", col=col, parent=eng_root)

    make_cylinder("OM457_PLD_FuelRail", radius=0.014, depth=0.96, segments=14, axis="Y",
                  location=(-0.228, 0.0, 0.365), mat_name="copper", col=col, parent=eng_root)

    # 4. НАРУЖНЫЕ КОРПУСНЫЕ ДЕТАЛИ OM 457 hLA (скрываются при учебном разрезе 15_engine_cutaway!)
    make_box("Engine_OM457_Block", size=(0.335, 1.08, 0.42),
             location=(0.0, 0.0, 0.245), bevel=0.024,
             mat_name="mb_engine_silver", col=col, parent=eng_root)
    make_box("Engine_OM457_Crankcase", size=(0.365, 1.06, 0.165),
             location=(0.0, 0.0, -0.025), bevel=0.020,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    make_box("Engine_OM457_OilPan", size=(0.34, 1.02, 0.145),
             location=(0.0, -0.02, -0.165), bevel=0.024,
             mat_name="chassis_black", col=col, parent=eng_root)
    make_box("Engine_OM457_CylHead_24V", size=(0.325, 1.06, 0.160),
             location=(0.0, 0.0, z_deck + 0.082), bevel=0.018,
             mat_name="mb_engine_silver", col=col, parent=eng_root)
    make_box("Engine_OM457_ValveCover_Base", size=(0.295, 1.02, 0.105),
             location=(0.0, 0.0, z_deck + 0.208), bevel=0.022,
             mat_name="trim_black_matte", col=col, parent=eng_root)
    vc_plate = make_box("Engine_OM457_ValveCover_Plate", size=(0.265, 0.96, 0.014),
                        location=(0.0, 0.0, z_deck + 0.262), bevel=0.003,
                        mat_name="om457_valve_cover", col=col, parent=eng_root)
    assign_planar_uv(vc_plate.data, axis="Z")
    make_cylinder("Engine_OM457_OilFillerNeck", radius=0.032, depth=0.058, axis="Z",
                  location=(0.05, -0.42, z_deck + 0.275), mat_name="trim_black_matte", col=col, parent=eng_root)
    make_cylinder("Engine_OM457_OilFillerCap", radius=0.036, depth=0.026, axis="Z",
                  location=(0.05, -0.42, z_deck + 0.312), mat_name="cap_yellow", col=col, parent=eng_root)

    return eng_root, crank_piv
