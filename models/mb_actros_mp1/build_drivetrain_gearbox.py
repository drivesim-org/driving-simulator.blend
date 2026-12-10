# -*- coding: utf-8 -*-
"""
16-ступенчатая механическая КПП Mercedes-Benz G210 / G240 Telligent (RWD) с учебным разрезом,
усиленное сцепление Ø430 мм, пневмоблок переключения Telligent и массивный карданный вал
с двумя крестовинами к заднему ведущему мосту Mercedes HL6!
"""

import math
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection,
    make_box, make_cylinder, make_hollow_cylinder, make_helical_gear,
    make_tube_along_points,
)


def build_drivetrain_and_gearbox(root, eng_root, crank_piv):
    """Строит 16-МКПП Mercedes G210/G240 Telligent (внутри все валы, шестерни, синхронизаторы, планетарка!) + кардан."""
    col = get_or_create_collection("08_Drivetrain_Gearbox_Telligent")

    zc = S.Z_CRANK_AXIS  # 0.880
    # =========================================================================
    # 1. ВНЕШНИЙ ЛИТОЙ АЛЮМИНИЕВЫЙ КАРТЕР 16-МКПП G210/G240 (скрывается в 16_gearbox_cutaway.jpg!)
    # =========================================================================
    # Колокол сцепления (Y = +1.35..+1.06)
    make_cylinder("Gbx_Telligent_Bellhousing", radius=0.255, r_top=0.215, depth=0.30,
                  segments=32, axis="Y", location=(0.0, 1.21, zc), bevel=0.015,
                  mat_name="cast_aluminum", col=col, parent=root)
    # Основной оребрённый алюминиевый картер (4 передачи + делитель, Y = +1.07..+0.47)
    make_box("Gbx_Telligent_MainCase", size=(0.44, 0.62, 0.44),
             location=(0.0, 0.77, zc - 0.04), bevel=0.032,
             mat_name="cast_aluminum", col=col, parent=root)
    # Задний корпус планетарного демультипликатора Range Group (Y = +0.48..+0.20)
    make_cylinder("Gbx_Telligent_RangeCase", radius=0.205, r_top=0.145, depth=0.30,
                  segments=28, axis="Y", location=(0.0, 0.34, zc), bevel=0.018,
                  mat_name="cast_aluminum", col=col, parent=root)
    # Опоры КПП к поперечине #3 рамы
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Gbx_MountBracket_{tag}", size=(0.24, 0.14, 0.12),
                 location=(sgn * 0.28, 0.74, zc - 0.02), mat_name="chassis_black", col=col, parent=root)

    # Пневматический модуль переключения TELLIGENT сверху КПП (остаётся видимым и в cutaway!)
    make_box("Gbx_Telligent_ShiftTower", size=(0.26, 0.38, 0.12),
             location=(0.0, 0.78, zc + 0.22), bevel=0.014, mat_name="mb_engine_grey", col=col, parent=root)
    for idx, sx in enumerate((-0.09, 0.09)):
        make_cylinder(f"Gbx_Telligent_PneumaticActuator_{idx+1}", radius=0.044, depth=0.22,
                      segments=18, axis="Y", location=(sx, 0.78, zc + 0.29), bevel=0.008,
                      mat_name="machined_aluminum", col=col, parent=root)
    make_box("Gbx_Telligent_SolenoidBlock", size=(0.14, 0.16, 0.08),
             location=(0.14, 0.64, zc + 0.23), bevel=0.006, mat_name="trim_black_matte", col=col, parent=root)

    # =========================================================================
    # 2. УСИЛЕННОЕ ГРУЗОВОЕ СЦЕПЛЕНИЕ Ø430 ММ (внутри колокола!)
    # =========================================================================
    make_cylinder("Clutch_FrictionDisc_430mm", radius=0.212, depth=0.022, segments=36, axis="Y",
                  location=(0.0, 1.31, zc), mat_name="friction_pad", col=col, parent=root)
    make_cylinder("Clutch_PressurePlate", radius=0.218, depth=0.044, segments=36, axis="Y",
                  location=(0.0, 1.27, zc), bevel=0.008, mat_name="forged_steel", col=col, parent=root)
    make_hollow_cylinder("Clutch_DiaphragmSpring", r_outer=0.175, r_inner=0.068, depth=0.058,
                         segments=28, axis="Y", location=(0.0, 1.23, zc),
                         mat_name="machined_steel", col=col, parent=root)
    make_hollow_cylinder("Clutch_ReleaseBearing", r_outer=0.072, r_inner=0.042, depth=0.054,
                         segments=24, axis="Y", location=(0.0, 1.19, zc),
                         mat_name="machined_steel", col=col, parent=root)

    # =========================================================================
    # 3. ВНУТРЕННОСТИ 16-МКПП TELLIGENT (ВАЛЫ, 6 ПАР КОСОЗУБЫХ ШЕСТЕРЁН, 4 СИНХРОНИЗАТОРА, ПЛАНЕТАРКА!)
    # =========================================================================
    # Главный вал (первичный + вторичный соосно по Y на высоте zc)
    make_cylinder("Gbx_MainShaft", radius=0.036, depth=1.18, segments=24, axis="Y",
                  location=(0.0, 0.74, zc), mat_name="machined_steel", col=col, parent=root)
    # Нижний массивный промежуточный вал (Countershaft, смещён вниз на -0.145 м!)
    z_cnt = zc - 0.148
    make_cylinder("Gbx_CounterShaft", radius=0.034, depth=0.58, segments=24, axis="Y",
                  location=(0.0, 0.78, z_cnt), mat_name="machined_steel", col=col, parent=root)

    # 6 пар крупных косозубых шестерён (делитель + 4 основные ступени + задний ход!)
    gear_pairs = [
        ("Splitter_Hi", 1.01, 0.088, 0.060, 26, 18),
        ("Splitter_Lo", 0.93, 0.068, 0.080, 20, 24),
        ("Gear_4th",    0.84, 0.062, 0.086, 19, 25),
        ("Gear_3rd",    0.75, 0.076, 0.072, 23, 21),
        ("Gear_2nd",    0.66, 0.092, 0.056, 28, 17),
        ("Gear_1st",    0.56, 0.106, 0.044, 32, 14),
    ]
    for gname, yg, r_main, r_cnt, t_m, t_c in gear_pairs:
        make_helical_gear(f"Gbx_MainGear_{gname}", teeth=t_m, pitch_radius=r_main, width=0.038,
                          bore_radius=0.034, helix_deg=20.0, axis="Y",
                          location=(0.0, yg, zc), mat_name="machined_steel", col=col, parent=root)
        make_helical_gear(f"Gbx_CntGear_{gname}", teeth=t_c, pitch_radius=r_cnt, width=0.038,
                          bore_radius=0.032, helix_deg=-20.0, axis="Y",
                          location=(0.0, yg, z_cnt), mat_name="forged_steel", col=col, parent=root)

    # 4 золотисто-бронзовых кольца синхронизаторов + шлицевые муфты переключения на главном валу!
    for s_idx, ys in enumerate((0.97, 0.80, 0.70, 0.61)):
        make_hollow_cylinder(f"Gbx_SynchroRing_{s_idx+1}", r_outer=0.076, r_inner=0.046, depth=0.024,
                             segments=28, axis="Y", location=(0.0, ys, zc),
                             mat_name="synchro_bronze", col=col, parent=root)
        make_hollow_cylinder(f"Gbx_ShiftCollar_{s_idx+1}", r_outer=0.084, r_inner=0.056, depth=0.022,
                             segments=24, axis="Y", location=(0.0, ys, zc),
                             mat_name="forged_steel", col=col, parent=root)
    # Вилки переключения от пневмоблока Telligent вниз к муфтам!
    for f_idx, yf in enumerate((0.97, 0.75, 0.61)):
        make_box(f"Gbx_ShiftFork_{f_idx+1}", size=(0.024, 0.026, 0.22),
                 location=(0.0, yf, zc + 0.11), mat_name="forged_steel", col=col, parent=root)

    # ЗАДНЯЯ ПЛАНЕТАРНАЯ ГРУППА (Range Group демультипликатора, Y = +0.34 — удваивает 8 передач в 16!)
    make_helical_gear("Gbx_Planet_SunGear", teeth=20, pitch_radius=0.056, width=0.052,
                      bore_radius=0.034, helix_deg=14.0, axis="Y",
                      location=(0.0, 0.36, zc), mat_name="machined_steel", col=col, parent=root)
    for p_k in range(4):
        pa = math.radians(p_k * 90.0 + 45.0)
        make_helical_gear(f"Gbx_Planet_Sat_{p_k+1}", teeth=14, pitch_radius=0.040, width=0.048,
                          bore_radius=0.014, helix_deg=-14.0, axis="Y",
                          location=(0.098 * math.cos(pa), 0.36, zc + 0.098 * math.sin(pa)),
                          mat_name="synchro_bronze", col=col, parent=root)
        make_cylinder(f"Gbx_Planet_Pin_{p_k+1}", radius=0.015, depth=0.09, segments=12, axis="Y",
                      location=(0.098 * math.cos(pa), 0.34, zc + 0.098 * math.sin(pa)),
                      mat_name="machined_steel", col=col, parent=root)
    make_hollow_cylinder("Gbx_Planet_RingGear", r_outer=0.162, r_inner=0.140, depth=0.054,
                         segments=36, axis="Y", location=(0.0, 0.36, zc),
                         mat_name="forged_steel", col=col, parent=root)
    # Выходной фланец КПП на Y = +0.18
    make_cylinder("Gbx_OutputFlange", radius=0.092, depth=0.036, segments=24, axis="Y",
                  location=(0.0, S.Y_GBX_REAR, zc), mat_name="forged_steel", col=col, parent=root)

    # =========================================================================
    # 4. ТОЛСТЫЙ КАРДАННЫЙ ВАЛ С ДВУМЯ КРЕСТОВИНАМИ -> ЗАДНИЙ ВЕДУЩИЙ МОСТ HL6!
    # =========================================================================
    p_front = Vector((0.0, S.Y_GBX_REAR - 0.02, zc))
    p_rear = Vector((0.0, S.Y_REAR_AXLE + 0.35, S.TIRE_RADIUS + 0.04))  # стык с фланцем хвостовика HL6!
    # Передняя и задняя крестовины кардана (U-joints)
    for utag, upos in (("Front", p_front), ("Rear", p_rear)):
        make_box(f"Driveshaft_Yoke_{utag}", size=(0.13, 0.11, 0.13),
                 location=upos, bevel=0.016, mat_name="forged_steel", col=col, parent=root)
        make_cylinder(f"Driveshaft_CrossX_{utag}", radius=0.024, depth=0.135, axis="X",
                      location=upos, mat_name="machined_steel", col=col, parent=root)
        make_cylinder(f"Driveshaft_CrossZ_{utag}", radius=0.024, depth=0.135, axis="Z",
                      location=upos, mat_name="machined_steel", col=col, parent=root)
    # Массивная стальная труба карданного вала Ø116 мм
    make_tube_along_points("Driveshaft_MainTube", [p_front, p_rear],
                           radius=0.058, segments=20, samples=12,
                           mat_name="chassis_black", col=col, parent=root)
    # Шлицевая муфта скользящего сочленения кардана ближе к КПП
    p_slip = p_front.lerp(p_rear, 0.22)
    make_tube_along_points("Driveshaft_SlipYoke", [p_front.lerp(p_rear, 0.12), p_slip],
                           radius=0.072, segments=20, samples=6,
                           mat_name="forged_steel", col=col, parent=root)

    return col
