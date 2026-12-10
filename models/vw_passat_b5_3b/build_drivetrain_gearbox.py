# -*- coding: utf-8 -*-
"""
Сцепление (двухмассовый маховик DMF + диск + лепестковая корзина + выжимной)
и 6-ступенчатая продольная МКПП 01E (FWD) VW Passat B5.5 1.9 TDI AVF
СО ВСЕМИ ВНУТРЕННОСТЯМИ для обучения механиков:
- Двухмассовый маховик LuK/Sachs Ø240 мм (первичная масса с зубчатым венцом стартера,
  внутренние дуговые демпферные пружины, вторичная фрикционная масса);
- Ведомый диск сцепления с фрикционными накладками и шлицевой ступицей;
- Нажимной диск (корзина) с 18 лепестками диафрагменной пружины и 6 болтами крепления;
- Выжимной подшипник, вилка выключения сцепления и гидравлический рабочий цилиндр;
- Разборный литой алюминиевый корпус КПП 01E (верхний/нижний колокол, основной картер,
  задняя крышка с кулисой — можно скрывать половинки для учебного разреза!);
- Первичный и вторичный (ведущий) валы на роликовых подшипниках;
- 6 пар косозубых шестерён переднего хода + паразитная шестерня заднего хода;
- 3 синхронизатора (1-2, 3-4, 5-6) с бронзовыми кольцами, ступицами и скользящими муфтами;
- 3 штока и вилки переключения передач + тяга к рычагу в салоне;
- Полный передний дифференциал ровно на передней оси Y=+1.3515 м:
  ведомая коническая шестерня главной пары, корпус дифференциала, ось и 2 сателлита,
  2 полуосевые шестерни, левый и правый фланцы ШРУС Ø108 мм!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    make_helical_gear, make_bevel_gear,
)


def _build_dmf_and_clutch(col, root_parent):
    """Двухмассовый маховик Ø240 мм (с внутренними пружинами), диск, корзина с 18 лепестками, выжимной."""
    objs = []
    zc = S.Z_CRANK           # 0.370 м
    yf = S.Y_FLYWHEEL_FACE   # +1.545 м

    # Пивот маховика и сцепления (вращается вместе с коленвалом!)
    cl_piv = make_empty("Clutch_DMF_Pivot", location=(0.0, yf - 0.035, zc),
                        col=col, parent=root_parent, size=0.08)
    pv = Vector(cl_piv.location)

    # 1. ПЕРВИЧНАЯ МАССА DMF + ЗУБЧАТЫЙ ВЕНЕЦ СТАРТЕРА (96 зубьев, Ø272 мм!)
    objs.append(make_cylinder("DMF_Primary_Mass", radius=0.130, depth=0.020, segments=40,
                              axis="Y", location=Vector((0.0, yf - 0.014, zc)) - pv, bevel=0.003,
                              mat_name="forged_steel", col=col, parent=cl_piv))
    objs.append(make_helical_gear("DMF_Starter_RingGear", teeth=72, pitch_radius=0.136, width=0.013,
                                  bore_radius=0.126, helix_deg=0.0, axis="Y",
                                  location=Vector((0.0, yf - 0.012, zc)) - pv,
                                  mat_name="machined_steel", col=col, parent=cl_piv, slices=1))
    # 6 болтов крепления маховика к фланцу коленвала
    for k in range(6):
        a = 2.0 * math.pi * k / 6.0
        objs.append(make_cylinder(f"DMF_CrankBolt_{k+1}", radius=0.006, depth=0.016, segments=6,
                                  axis="Y", location=Vector((0.032 * math.cos(a), yf - 0.024, zc + 0.032 * math.sin(a))) - pv,
                                  mat_name="machined_steel", col=col, parent=cl_piv))

    # 2. ВНУТРЕННИЕ ДУГОВЫЕ ДЕМПФЕРНЫЕ ПРУЖИНЫ ДВУХМАССОВОГО МАХОВИКА (2 полукольца — как на ref_dmf_clutch.jpg!)
    for s_idx, (a0, a1) in enumerate([(0.25, 2.85), (3.40, 6.00)]):
        arc_pts = []
        n_arc = 28
        for i in range(n_arc):
            t = i / (n_arc - 1)
            ang = a0 + (a1 - a0) * t
            # Имитация витков дуговой пружины (синусоида по радиусу и Y)
            coil_a = t * 14.0 * 2.0 * math.pi
            r_c = 0.098 + 0.008 * math.cos(coil_a)
            y_c = (yf - 0.028) + 0.007 * math.sin(coil_a)
            arc_pts.append(Vector((r_c * math.cos(ang), y_c, zc + r_c * math.sin(ang))) - pv)
        objs.append(make_tube_along_points(f"DMF_Internal_ArcSpring_{s_idx+1}", arc_pts,
                                           radius=0.0042, segments=8, samples=n_arc * 2,
                                           mat_name="machined_steel", col=col, parent=cl_piv))

    # 3. ВТОРИЧНАЯ ФРИКЦИОННАЯ МАССА DMF (рабочая плоскость под диск сцепления!)
    objs.append(make_hollow_cylinder("DMF_Secondary_FrictionMass", r_outer=0.124, r_inner=0.048,
                                     depth=0.014, segments=36, axis="Y",
                                     location=Vector((0.0, yf - 0.040, zc)) - pv,
                                     mat_name="machined_steel", col=col, parent=cl_piv))

    # 4. ВЕДОМЫЙ ДИСК СЦЕПЛЕНИЯ Ø240 мм (фрикционные накладки + стальная тарелка + шлицевая ступица!)
    y_disc = yf - 0.052
    objs.append(make_hollow_cylinder("Clutch_FrictionDisc_Lining", r_outer=0.120, r_inner=0.074,
                                     depth=0.009, segments=36, axis="Y",
                                     location=Vector((0.0, y_disc, zc)) - pv,
                                     mat_name="friction_pad", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_FrictionDisc_Web", r_outer=0.082, r_inner=0.022,
                                     depth=0.004, segments=28, axis="Y",
                                     location=Vector((0.0, y_disc, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_Disc_SplinedHub", r_outer=0.024, r_inner=0.013,
                                     depth=0.030, segments=24, axis="Y",
                                     location=Vector((0.0, y_disc - 0.004, zc)) - pv,
                                     mat_name="machined_steel", col=col, parent=cl_piv))

    # 5. НАЖИМНОЙ ДИСК И КОРЗИНА СЦЕПЛЕНИЯ (18 лепестков диафрагменной пружины + кожух!)
    y_pp = yf - 0.068
    objs.append(make_hollow_cylinder("Clutch_PressurePlate_Ring", r_outer=0.121, r_inner=0.072,
                                     depth=0.016, segments=36, axis="Y",
                                     location=Vector((0.0, y_pp + 0.005, zc)) - pv,
                                     mat_name="cast_iron_block", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_Cover_Housing", r_outer=0.128, r_inner=0.082,
                                     depth=0.034, segments=36, axis="Y",
                                     location=Vector((0.0, y_pp - 0.008, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=cl_piv))
    # 18 лепестков диафрагменной пружины корзины сцепления (точно как на ref_dmf_clutch.jpg!)
    for k in range(18):
        a = 2.0 * math.pi * k / 18.0
        ca, sa = math.cos(a), math.sin(a)
        objs.append(make_box(f"Clutch_Diaphragm_Finger_{k+1}", size=(0.056, 0.004, 0.012),
                             location=Vector((0.056 * ca, y_pp - 0.024, zc + 0.056 * sa)) - pv,
                             rotation=(0.0, -a, 0.22), bevel=0.001,
                             mat_name="machined_steel", col=col, parent=cl_piv))

    # 6. ВЫЖИМНОЙ ПОДШИПНИК, ПРОФИЛИРОВАННАЯ ВИЛКА И ГИДРАВЛИЧЕСКИЙ РАБОЧИЙ ЦИЛИНДР С ПЫЛЬНИКОМ!
    y_rel = yf - 0.112
    objs.append(make_hollow_cylinder("Clutch_Release_Bearing", r_outer=0.036, r_inner=0.021,
                                     depth=0.024, segments=24, axis="Y",
                                     location=(0.0, y_rel, zc), mat_name="machined_steel",
                                     col=col, parent=root_parent))
    # Профилированная кованая вилка выключения сцепления (плавная форма + опорный шар справа!)
    objs.append(make_tube_along_points(
        "Clutch_Release_Fork",
        [(0.045, y_rel - 0.014, zc), (-0.025, y_rel - 0.012, zc),
         (-0.095, y_rel - 0.015, zc), (-0.148, y_rel - 0.018, zc)],
        radius=0.013, segments=10, samples=14, mat_name="forged_steel", col=col, parent=root_parent
    ))
    # Рабочий цилиндр сцепления + резиновый пыльник штока (строго соосно с концом вилки!)
    objs.append(make_cylinder("Clutch_Slave_Cylinder", radius=0.017, depth=0.098, segments=20,
                              axis="Y", location=(-0.148, y_rel + 0.056, zc), bevel=0.004,
                              mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_cylinder("Clutch_Slave_DustBoot", radius=0.014, r_top=0.007, depth=0.024, segments=16,
                              axis="Y", location=(-0.148, y_rel + 0.002, zc),
                              mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_cylinder("Clutch_Slave_PushRod", radius=0.0048, depth=0.032, segments=12,
                              axis="Y", location=(-0.148, y_rel - 0.004, zc),
                              mat_name="machined_steel", col=col, parent=root_parent))

    return objs, cl_piv


def _build_01e_gearbox_internals(col, root_parent):
    """
    ВНУТРЕННОСТИ 6-СТУПЕНЧАТОЙ ПРОДОЛЬНОЙ КПП 01E:
    - Первичный вал (Z = 0.370) и вторичный/ведомый вал с главной шестернёй (Z = 0.296);
    - 6 пар косозубых шестерён + задний ход с паразитной шестернёй;
    - 3 полных синхронизатора с бронзовыми блокирующими кольцами и скользящими муфтами;
    - 3 штока и 3 вилки переключения передач + кулиса выбора передач;
    - ПЕРЕДНИЙ ДИФФЕРЕНЦИАЛ (ровно на передней оси Y = +1.3515, Z = 0.318!):
      ведомая шестерня главной пары (crown wheel), корпус дифференциала, ось сателлитов,
      2 конических сателлита, 2 конические полуосевые шестерни, левый и правый фланцы ШРУС Ø108 мм!
    """
    objs = []
    z_in = S.Z_CRANK         # 0.342 м — ось первичного вала (соосна коленвалу!)
    cd = 0.076               # 76 мм — точное межосевое расстояние валов КПП 01E!
    z_out = z_in - cd        # 0.266 м — ось вторичного (ведомого) вала!
    y_diff = S.Y_DIFF_CENTER # +1.3515 м

    # 1. Первичный вал (от ступицы диска сцепления Y=+1.51 назад к заднему подшипнику Y=+0.84)
    objs.append(make_cylinder("Gearbox_InputShaft", radius=0.014, depth=0.67, segments=22,
                              axis="Y", location=(0.0, 1.175, z_in),
                              mat_name="machined_steel", col=col, parent=root_parent))
    # Вторичный (выходной/ведущий) вал (от ведущей шестерни главной пары Y=+1.315 назад до Y=+0.84!)
    objs.append(make_cylinder("Gearbox_PinionOutputShaft", radius=0.015, depth=0.47, segments=22,
                              axis="Y", location=(0.0, 1.080, z_out),
                              mat_name="machined_steel", col=col, parent=root_parent))
    # Подшипники валов (роликовые конические, по 3 опоры на вал)
    for y_brg, btag in [(1.255, "Front"), (1.035, "Mid"), (0.880, "Rear")]:
        for z_sh, stag in [(z_in, "In"), (z_out, "Out")]:
            objs.append(make_hollow_cylinder(f"Gearbox_Bearing_{stag}_{btag}", r_outer=0.029,
                                             r_inner=0.015, depth=0.018, segments=24, axis="Y",
                                             location=(0.0, y_brg, z_sh),
                                             mat_name="forged_steel", col=col, parent=root_parent))

    # 2. ШЕСТЬ ПАР КОСОЗУБЫХ ШЕСТЕРЁН ПЕРЕДНЕГО ХОДА (1..6) + СИНХРОНИЗАТОРЫ (бронза + муфты!)
    # Сумма делительных радиусов каждой пары = cd = 0.076 м -> идеально зацепляются друг с другом!
    # Порядок расположения в 01E вдоль оси Y (от переднего подшипника Y=1.22 назад к Y=0.88):
    # 1-я -> [Синхр 1-2] -> 2-я -> 3-я -> [Синхр 3-4] -> 4-я -> 5-я -> [Синхр 5-6] -> 6-я!
    gears_spec = [
        ("1st", 1.215, 0.020, 0.056, 15, 42, 0.020),
        ("2nd", 1.155, 0.027, 0.049, 20, 37, 0.019),
        ("3rd", 1.095, 0.034, 0.042, 26, 32, 0.018),
        ("4th", 1.010, 0.041, 0.035, 31, 27, 0.018),
        ("5th", 0.945, 0.046, 0.030, 35, 23, 0.017),
        ("6th", 0.885, 0.050, 0.026, 38, 20, 0.017),
    ]
    for gtag, yg, r_in, r_out, t_in, t_out, gw in gears_spec:
        objs.append(make_helical_gear(f"Gear_{gtag}_Input", teeth=t_in, pitch_radius=r_in,
                                      width=gw, bore_radius=0.014, helix_deg=22.0, axis="Y",
                                      location=(0.0, yg, z_in), mat_name="machined_steel",
                                      col=col, parent=root_parent))
        objs.append(make_helical_gear(f"Gear_{gtag}_Output", teeth=t_out, pitch_radius=r_out,
                                      width=gw, bore_radius=0.015, helix_deg=-22.0, axis="Y",
                                      location=(0.0, yg, z_out), mat_name="machined_steel",
                                      col=col, parent=root_parent))

    # Три узла синхронизаторов (1-2 на вторичном, 3-4 и 5-6 на первичном!) с бронзовыми кольцами!
    synchros = [
        ("1_2", 1.185, z_out, 0.038),
        ("3_4", 1.055, z_in,  0.035),
        ("5_6", 0.915, z_in,  0.034),
    ]
    for stag, ys, zs, rs in synchros:
        # Скользящая зубчатая муфта синхронизатора (с канавкой под вилку переключения!)
        objs.append(make_hollow_cylinder(f"Synchro_{stag}_Sleeve", r_outer=rs, r_inner=rs - 0.008,
                                         depth=0.022, segments=28, axis="Y", location=(0.0, ys, zs),
                                         mat_name="forged_steel", col=col, parent=root_parent))
        # Два золотисто-бронзовых блокирующих кольца синхронизатора по бокам муфты!
        for dy_b, bside in [(-0.013, "R"), (0.013, "F")]:
            objs.append(make_hollow_cylinder(f"Synchro_{stag}_BronzeRing_{bside}",
                                             r_outer=rs - 0.002, r_inner=rs - 0.009,
                                             depth=0.006, segments=28, axis="Y",
                                             location=(0.0, ys + dy_b, zs),
                                             mat_name="synchro_bronze", col=col, parent=root_parent))

    # Паразитная шестерня заднего хода на отдельной боковой оси!
    objs.append(make_cylinder("Gear_Reverse_IdlerShaft", radius=0.009, depth=0.075, segments=16,
                              axis="Y", location=(0.056, 1.185, 0.5 * (z_in + z_out)),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_helical_gear("Gear_Reverse_Idler", teeth=18, pitch_radius=0.024, width=0.018,
                                  bore_radius=0.009, helix_deg=0.0, axis="Y",
                                  location=(0.056, 1.185, 0.5 * (z_in + z_out)), mat_name="machined_steel",
                                  col=col, parent=root_parent, slices=1))

    # 3. ШТОКИ И ВИЛКИ ПЕРЕКЛЮЧЕНИЯ ПЕРЕДАЧ (3 штока + 3 вилки в канавках синхронизаторов!)
    for idx, (x_rod, z_rod, ys, zs, ftag) in enumerate([
        (-0.058, z_out + 0.016, 1.185, z_out, "1_2"),
        (-0.058, z_in  - 0.005, 1.055, z_in,  "3_4"),
        (-0.042, z_in  + 0.035, 0.915, z_in,  "5_6"),
    ]):
        objs.append(make_cylinder(f"Shift_Rail_{ftag}", radius=0.0065, depth=0.38, segments=14,
                                  axis="Y", location=(x_rod, 1.045, z_rod),
                                  mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_box(f"Shift_Fork_{ftag}", size=(0.068, 0.012, 0.032),
                             location=(x_rod * 0.55, ys, 0.5 * (z_rod + zs)), bevel=0.003,
                             mat_name="synchro_bronze", col=col, parent=root_parent))
    # Внешняя тяга кулисы КПП от задней крышки коробки к рычагу в салоне!
    objs.append(make_tube_along_points(
        "Shift_Linkage_Rod",
        [(-0.045, 0.81, 0.365), (-0.035, 0.58, 0.385), (0.0, 0.34, 0.395)],
        radius=0.0085, segments=10, samples=12, mat_name="forged_steel", col=col, parent=root_parent
    ))

    # 4. ГЛАВНАЯ ПАРА И ПОЛНЫЙ ПЕРЕДНИЙ ДИФФЕРЕНЦИАЛ (ровно на передней оси Y=+1.3515, Z=0.318!)
    z_diff = S.Z_DIFF_CENTER  # 0.318 м
    # Ведущая коническая шестерня главной пары на переднем конце вторичного вала!
    objs.append(make_bevel_gear("FinalDrive_PinionGear", teeth=11, r_outer=0.026, r_inner=0.016,
                                height=0.028, bore=0.012, axis="Y",
                                location=(0.0, y_diff - 0.062, z_out),
                                mat_name="machined_steel", col=col, parent=root_parent))
    # Большая ведомая коническая шестерня главной пары (Crown Wheel / Ring Gear, Ø176 мм!)
    # Расположена слева от оси вала (X = -0.048), зубья смотрят к ведущей шестерне (+X)!
    objs.append(make_bevel_gear("FinalDrive_CrownWheel", teeth=37, r_outer=0.088, r_inner=0.056,
                                height=0.024, bore=0.046, axis="X",
                                location=(-0.056, y_diff, z_diff),
                                mat_name="machined_steel", col=col, parent=root_parent))
    # 10 болтов крепления ведомой шестерни главной пары к фланцу дифференциала!
    for kb in range(10):
        ab = 2.0 * math.pi * kb / 10.0
        objs.append(make_cylinder(f"FinalDrive_CrownBolt_{kb+1}", radius=0.0045, depth=0.012,
                                  segments=6, axis="X",
                                  location=(-0.060, y_diff + 0.066 * math.cos(ab), z_diff + 0.066 * math.sin(ab)),
                                  mat_name="forged_steel", col=col, parent=root_parent))
    # Открытый литой корпус дифференциала (Carrier Cage — внутри видны 4 конические шестерни!)
    objs.append(make_hollow_cylinder("Diff_Carrier_Ring", r_outer=0.058, r_inner=0.046,
                                     depth=0.095, segments=24, axis="X",
                                     location=(0.005, y_diff, z_diff),
                                     mat_name="cast_iron_block", col=col, parent=root_parent))
    # Ось сателлитов (Cross Pin)
    objs.append(make_cylinder("Diff_Spider_CrossPin", radius=0.008, depth=0.105, segments=14,
                              axis="Z", location=(0.005, y_diff, z_diff),
                              mat_name="machined_steel", col=col, parent=root_parent))
    # 2 сателлита (верхний и нижний, зубья смотрят к центру!)
    objs.append(make_bevel_gear("Diff_SpiderGear_Top", teeth=10, r_outer=0.022, r_inner=0.012,
                                height=0.014, bore=0.008, axis="Z",
                                location=(0.005, y_diff, z_diff + 0.036),
                                rotation=(math.pi, 0.0, 0.0),
                                mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_bevel_gear("Diff_SpiderGear_Bot", teeth=10, r_outer=0.022, r_inner=0.012,
                                height=0.014, bore=0.008, axis="Z",
                                location=(0.005, y_diff, z_diff - 0.036),
                                mat_name="machined_steel", col=col, parent=root_parent))
    # 2 полуосевые шестерни (левая и правая) + 2 выходных фланца ШРУС Ø108 мм!
    objs.append(make_bevel_gear("Diff_SideGear_L", teeth=14, r_outer=0.028, r_inner=0.016,
                                height=0.016, bore=0.013, axis="X",
                                location=(-0.030, y_diff, z_diff),
                                mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_bevel_gear("Diff_SideGear_R", teeth=14, r_outer=0.028, r_inner=0.016,
                                height=0.016, bore=0.013, axis="X",
                                location=(0.040, y_diff, z_diff),
                                rotation=(0.0, math.pi, 0.0),
                                mat_name="machined_steel", col=col, parent=root_parent))

    for side, tag in [(-1, "L"), (1, "R")]:
        # Полуосевой вал и фланец Ø108 мм стыкуется вплотную с внутренним ШРУСом из build_chassis_suspension!
        objs.append(make_cylinder(f"Diff_OutputStubShaft_{tag}", radius=0.015, depth=0.115, segments=18,
                                  axis="X", location=(side * 0.088, y_diff, z_diff),
                                  mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Diff_OutputFlange_108mm_{tag}", radius=0.054, depth=0.020, segments=24,
                                  axis="X", location=(side * 0.135, y_diff, z_diff), bevel=0.003,
                                  mat_name="forged_steel", col=col, parent=root_parent))

    return objs


def _build_01e_housing_shells(col, root_parent):
    """
    Литой алюминиевый разборный корпус 6-МКПП 01E (разделён на верхнюю и нижнюю части,
    чтобы механик мог скрыть корпус в один клик и увидеть все 6 пар шестерён, синхронизаторы,
    дифференциал и сцепление внутри!).
    """
    objs = []
    zc = S.Z_CRANK           # 0.370 м
    yf = S.Y_FLYWHEEL_FACE   # +1.545 м

    # 1. Колокол сцепления (Bellhousing: конический переход от фланца блока Y=1.545 к картеру Y=1.395)
    # Делаем полым, чтобы внутри был виден маховик, диск и корзина при скрытии или заглядывании!
    objs.append(make_hollow_cylinder("Gearbox_01E_Bellhousing", r_outer=0.168, r_inner=0.152,
                                     depth=0.155, segments=28, axis="Y",
                                     location=(0.0, yf - 0.078, zc + 0.01),
                                     mat_name="cast_aluminum", col=col, parent=root_parent))

    # 2. Основной ребристый картер КПП и дифференциала (верхняя и нижняя половины с литыми рёбрами жёсткости!)
    objs.append(make_box("Gearbox_01E_MainCase_Upper", size=(0.245, 0.44, 0.125),
                         location=(0.0, 1.185, zc + 0.035), bevel=0.026, bevel_segs=3,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_01E_MainCase_Lower", size=(0.245, 0.44, 0.112),
                         location=(0.0, 1.185, zc - 0.106), bevel=0.026, bevel_segs=3,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    # Литые решётчатые рёбра жёсткости на нижней части корпуса 01E (как на настоящей алюминиевой коробке VAG!)
    for kr_g in range(5):
        objs.append(make_box(f"Gearbox_01E_CastRib_Long_{kr_g+1}", size=(0.008, 0.36, 0.012),
                             location=(-0.072 + kr_g * 0.036, 1.185, zc - 0.163), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    for ky_g in range(4):
        objs.append(make_box(f"Gearbox_01E_CastRib_Cross_{ky_g+1}", size=(0.18, 0.008, 0.012),
                             location=(0.0, 1.04 + ky_g * 0.095, zc - 0.163), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    # Боковые полукруглые горловины выхода фланцев дифференциала (L/R)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_hollow_cylinder(f"Gearbox_01E_DiffSideCover_{tag}", r_outer=0.072,
                                         r_inner=0.056, depth=0.058, segments=24, axis="X",
                                         location=(side * 0.105, S.Y_DIFF_CENTER, S.Z_DIFF_CENTER),
                                         mat_name="cast_aluminum", col=col, parent=root_parent))

    # 3. Задний хвостовик 6-й передачи + сливная и заливная пробки масла (M16 hex)
    objs.append(make_box("Gearbox_01E_RearExtension", size=(0.185, 0.175, 0.175),
                         location=(0.0, 0.892, zc - 0.035), bevel=0.026,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_01E_DrainPlug", radius=0.012, depth=0.012, segments=6,
                              axis="Z", location=(0.0, 1.12, zc - 0.168),
                              mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_01E_FillPlug", radius=0.012, depth=0.012, segments=6,
                              axis="X", location=(-0.130, 1.15, zc - 0.085),
                              mat_name="forged_steel", col=col, parent=root_parent))
    return objs


def build_drivetrain_and_gearbox(root_parent):
    """Собирает всё сцепление и 6-МКПП 01E с полными внутренностями в 08_Clutch_Gearbox_01E."""
    col_gb = get_or_create_collection("08_Clutch_Gearbox_01E")
    _, cl_piv = _build_dmf_and_clutch(col_gb, root_parent)
    _build_01e_gearbox_internals(col_gb, root_parent)
    _build_01e_housing_shells(col_gb, root_parent)
    return cl_piv
