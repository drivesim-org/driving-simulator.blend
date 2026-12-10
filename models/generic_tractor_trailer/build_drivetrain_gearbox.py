# -*- coding: utf-8 -*-
"""
Тракторная 16-ступенчатая трансмиссия (4 передачи x 2 диапазона x делитель + реверс F/R)
с конической главной передачей, дифференциалом заднего моста, раздаткой 4WD и
сквозным 2-скоростным валом отбора мощности ВОМ (PTO 540 / 1000 об/мин)!
Обеспечивает музейного уровня учебный разрез на `16_gearbox_cutaway.jpg`!
"""

import math
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_helical_gear, make_bevel_gear, make_rod,
)


def build_drivetrain_and_gearbox(root, eng_root, crank_piv):
    """Строит чугунный несущий остов КПП (скрывается на cutaway!), двухдисковое сцепление, шестерни, ГП и ВОМ."""
    col = get_or_create_collection("08_Tractor_Gearbox_PTO")

    z_main = S.Z_CRANK_AXIS          # 0.870 — ось первичного и вторичного валов
    z_lay  = z_main - 0.142          # 0.728 — ось промежуточного вала (делитель + реверс + 4 передачи)
    z_pto  = S.Z_PTO_AXIS            # 0.660 — ось сквозного вала отбора мощности ВОМ (PTO)!
    y_f    = S.Y_GBX_FRONT           # +3.220
    y_r    = S.Y_GBX_REAR            # +1.840

    # =========================================================================
    # 1. НАРУЖНЫЙ ЧУГУННЫЙ НЕСУЩИЙ КОРПУС КПП (скрывается на 16_gearbox_cutaway.jpg!)
    # =========================================================================
    make_cylinder("Gbx_ClutchBellhousing", radius=0.225, r_top=0.245, depth=0.38, segments=28, axis="Y",
                  location=(0.0, 3.06, z_main - 0.02), bevel=0.014,
                  mat_name="chassis_cast_iron", col=col, parent=root)
    make_box("Gbx_MainHousing_Case", size=(0.44, 1.06, 0.48),
             location=(0.0, 2.38, z_main - 0.05), bevel=0.028,
             mat_name="chassis_cast_iron", col=col, parent=root)
    make_box("Gbx_RearDiffConnector", size=(0.48, 0.34, 0.48),
             location=(0.0, 1.82, z_main - 0.06), bevel=0.022,
             mat_name="chassis_cast_iron", col=col, parent=root)

    # =========================================================================
    # 2. ДВУХДИСКОВОЕ ТРАКТОРНОЕ СЦЕПЛЕНИЕ (ХОД + НЕЗАВИСИМЫЙ ПРИВОД ВОМ!)
    # =========================================================================
    # Нажимной кожух корзины сцепления + 2 фрикционных диска
    make_cylinder("Clutch_PressureCover", radius=0.168, depth=0.095, segments=32, axis="Y",
                  location=(0.0, 3.16, z_main), bevel=0.008,
                  mat_name="forged_steel", col=col, parent=root)
    make_cylinder("Clutch_DriveDisc_Main", radius=0.156, depth=0.016, segments=32, axis="Y",
                  location=(0.0, 3.19, z_main), mat_name="friction_pad", col=col, parent=root)
    make_cylinder("Clutch_DriveDisc_PTO", radius=0.148, depth=0.016, segments=32, axis="Y",
                  location=(0.0, 3.14, z_main), mat_name="friction_pad", col=col, parent=root)
    make_cylinder("Clutch_ReleaseBearing", radius=0.058, depth=0.048, segments=22, axis="Y",
                  location=(0.0, 3.04, z_main), mat_name="machined_steel", col=col, parent=root)
    make_box("Clutch_ReleaseFork", size=(0.16, 0.045, 0.22),
             location=(0.0, 3.03, z_main - 0.04), bevel=0.006,
             mat_name="forged_steel", col=col, parent=root)

    # =========================================================================
    # 3. ВАЛЫ И КОСОЗУБЫЕ ШЕСТЕРНИ 16-СТУПЕНЧАТОЙ ТРАКТОРНОЙ КПП (РЕВЕРС + ДЕЛИТЕЛЬ + 4 ПЕРЕДАЧИ!)
    # =========================================================================
    # Первичный и вторичный (главный) вал по оси Z = 0.870 (от сцепления Y=3.18 до конической ГП Y=1.74!)
    make_cylinder("Gbx_MainInputOutputShaft", radius=0.026, depth=1.44, segments=20, axis="Y",
                  location=(0.0, 2.46, z_main), mat_name="machined_steel", col=col, parent=root)
    # Промежуточный вал снизу (Z = 0.728, от Y=2.92 до Y=1.94)
    make_cylinder("Gbx_CounterShaft", radius=0.025, depth=1.02, segments=20, axis="Y",
                  location=(0.0, 2.43, z_lay), mat_name="machined_steel", col=col, parent=root)

    # Пара шестерён узла РЕВЕРСА (F/R Shuttle) + пара ДЕЛИТЕЛЯ (Hi/Lo Splitter) + 4 ОСНОВНЫЕ ПЕРЕДАЧИ + ДИАПАЗОН!
    # Сумма радиусов каждой пары = 0.142 м (точное межосевое зацепление!)
    gear_pairs = [
        # (имя, Y, r_top, z_top, r_bot, z_bot, width, helix, has_synchro)
        ("Shuttle_Fwd",   2.88, 0.068, 28, 0.074, 30, 0.032,  18.0, True),
        ("Shuttle_Rev",   2.78, 0.058, 24, 0.084, 34, 0.030,   0.0, False),
        ("Splitter_Hi",   2.64, 0.076, 32, 0.066, 28, 0.032, -18.0, True),
        ("Splitter_Lo",   2.54, 0.062, 26, 0.080, 34, 0.032, -18.0, False),
        ("Gear_4th",      2.38, 0.084, 36, 0.058, 24, 0.030,  20.0, True),
        ("Gear_3rd",      2.28, 0.074, 32, 0.068, 28, 0.030,  20.0, False),
        ("Gear_2nd",      2.16, 0.062, 26, 0.080, 34, 0.030,  20.0, True),
        ("Gear_1st",      2.06, 0.050, 22, 0.092, 38, 0.034,  20.0, False),
        ("Range_Creep",   1.96, 0.088, 36, 0.054, 22, 0.032, -16.0, True),
    ]
    for gname, gy, r1, t1, r2, t2, gw, hx, syn in gear_pairs:
        make_helical_gear(f"Gbx_{gname}_MainGear", teeth=t1, pitch_radius=r1, width=gw, bore_radius=0.024,
                          helix_deg=hx, axis="Y", location=(0.0, gy, z_main),
                          mat_name="machined_steel", col=col, parent=root)
        make_helical_gear(f"Gbx_{gname}_LayGear", teeth=t2, pitch_radius=r2, width=gw, bore_radius=0.023,
                          helix_deg=-hx, axis="Y", location=(0.0, gy, z_lay),
                          mat_name="forged_steel", col=col, parent=root)
        if syn:
            # Бронзовое кольцо синхронизатора + зубчатая муфта переключения!
            make_hollow_cylinder(f"Gbx_{gname}_SynchroRing", r_outer=0.052, r_inner=0.034, depth=0.018,
                                 segments=24, axis="Y", location=(0.0, gy - 0.042, z_main),
                                 mat_name="synchro_bronze", col=col, parent=root)
            make_cylinder(f"Gbx_{gname}_ShiftSleeve", radius=0.058, depth=0.028, segments=22, axis="Y",
                          location=(0.0, gy - 0.050, z_main), bevel=0.004,
                          mat_name="machined_steel", col=col, parent=root)

    # Верхние штоки и 3 вилки переключения передач/делителя/реверса (выходят вверх к рычагам кабины!)
    for fi, fx in enumerate((-0.075, 0.0, 0.075)):
        make_cylinder(f"Gbx_ShiftRail_{fi+1}", radius=0.010, depth=0.98, segments=12, axis="Y",
                      location=(fx, 2.42, z_main + 0.115), mat_name="machined_steel", col=col, parent=root)
    for fyi, fy in enumerate((2.83, 2.59, 2.33, 2.11)):
        make_box(f"Gbx_ShiftFork_{fyi+1}", size=(0.14, 0.022, 0.12),
                 location=(0.0, fy, z_main + 0.06), bevel=0.004,
                 mat_name="synchro_bronze", col=col, parent=root)

    # =========================================================================
    # 4. КОНИЧЕСКАЯ ГЛАВНАЯ ПЕРЕДАЧА И ДИФФЕРЕНЦИАЛ ЗАДНЕГО МОСТА (Y = +1.540, Z = 0.810!)
    # =========================================================================
    # Ведущая коническая шестерня (хвостовик) на конце вторичного вала
    make_bevel_gear("FinalDrive_Pinion", teeth=13, r_outer=0.068, r_inner=0.042, height=0.075, bore=0.022,
                    axis="Y", location=(0.0, 1.72, z_main - 0.03),
                    rotation=(math.pi, 0.0, 0.0), mat_name="machined_steel", col=col, parent=root)
    # Большое ведомое коническое колесо главной передачи (тарелка дифференциала Ø340 мм, зубьями к хвостовику и камере!)
    make_bevel_gear("FinalDrive_CrownWheel", teeth=44, r_outer=0.172, r_inner=0.112, height=0.058, bore=0.065,
                    axis="X", location=(0.095, S.Y_TR_AXLE_R, S.TR_R_TIRE_R),
                    rotation=(0.0, 0.0, math.pi), mat_name="machined_steel", col=col, parent=root)
    # Корпус сателлитов дифференциала + 2 полуоси к бортовым планетаркам
    make_cylinder("FinalDrive_DiffCage", radius=0.105, depth=0.18, segments=24, axis="X",
                  location=(-0.02, S.Y_TR_AXLE_R, S.TR_R_TIRE_R), bevel=0.012,
                  mat_name="forged_steel", col=col, parent=root)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_cylinder(f"FinalDrive_HalfShaft_{side}", radius=0.030, depth=0.46, segments=16, axis="X",
                      location=(sgn * 0.34, S.Y_TR_AXLE_R, S.TR_R_TIRE_R),
                      mat_name="machined_steel", col=col, parent=root)
        # Планетарная солнечная шестерня на конце полуоси
        make_helical_gear(f"FinalDrive_SunGear_{side}", teeth=18, pitch_radius=0.052, width=0.038, bore_radius=0.026,
                          helix_deg=0.0, axis="X", location=(sgn * 0.56, S.Y_TR_AXLE_R, S.TR_R_TIRE_R),
                          mat_name="machined_steel", col=col, parent=root)

    # =========================================================================
    # 5. РАЗДАТКА 4WD И СКВОЗНОЙ 2-СКОРОСТНОЙ ВАЛ ОТБОРА МОЩНОСТИ ВОМ (PTO 540 / 1000!)
    # =========================================================================
    # Шестерня привода переднего моста 4WD (в нижней раздаточной коробке, Z=0.58)
    make_helical_gear("Transfer4WD_DriveGear", teeth=26, pitch_radius=0.068, width=0.032, bore_radius=0.022,
                      helix_deg=16.0, axis="Y", location=(0.04, 2.24, 0.59),
                      mat_name="machined_steel", col=col, parent=root)
    make_cylinder("Transfer4WD_OutputShaft", radius=0.024, depth=0.34, segments=16, axis="Y",
                  location=(0.04, 2.34, 0.59), mat_name="machined_steel", col=col, parent=root)

    # Сквозной независимый вал ВОМ (PTO) от сцепления назад через всю трансмиссию к хвостовику (Y=+1.16, Z=0.66)!
    make_cylinder("PTO_InternalShaft", radius=0.020, depth=1.96, segments=16, axis="Y",
                  location=(-0.05, 2.15, z_pto), mat_name="machined_steel", col=col, parent=root)
    # 2-скоростной редуктор ВОМ (540 / 1000 об/мин!) в задней части КПП
    make_helical_gear("PTO_Gear_540", teeth=34, pitch_radius=0.072, width=0.026, bore_radius=0.018,
                      helix_deg=0.0, axis="Y", location=(0.0, 1.38, z_pto),
                      mat_name="synchro_bronze", col=col, parent=root)
    make_helical_gear("PTO_Gear_1000", teeth=22, pitch_radius=0.052, width=0.026, bore_radius=0.018,
                      helix_deg=0.0, axis="Y", location=(0.0, 1.32, z_pto),
                      mat_name="machined_steel", col=col, parent=root)
    make_cylinder("PTO_RearOutputShaft", radius=0.022, depth=0.32, segments=16, axis="Y",
                  location=(0.0, 1.28, z_pto), mat_name="machined_steel", col=col, parent=root)
