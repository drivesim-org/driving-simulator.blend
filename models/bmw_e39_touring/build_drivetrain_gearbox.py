# -*- coding: utf-8 -*-
"""
ПОЛНАЯ КЛАССИЧЕСКАЯ ЗАДНЕПРИВОДНАЯ (RWD) ТРАНСМИССИЯ BMW E39 530d:
1. Двухмассовый маховик LuK DMF Ø240 мм + ведомый диск + корзина с 18 лепестками + выжимной и рабочий цилиндр;
2. Продольная 5-ступенчатая МКПП ZF S5D-390Z (RWD) со всеми внутренностями для учебного разреза:
   - первичный вал + соосный главный выходной вал (Z=0.340) + нижний промежуточный вал (Z=0.264);
   - 5 пар косозубых шестерён переднего хода + паразитная шестерня заднего хода;
   - 3 синхронизатора с золотисто-бронзовыми блокирующими кольцами + 3 штока и вилки переключения + кулиса;
   - разборный литой алюминиевый корпус с рёбрами охлаждения (колокол, верх/низ, хвостовик);
3. Эластичная резино-металлическая муфта (Guibo / Hardy-Scheibe) на 6 болтах;
4. Двухсекционный КАРДАННЫЙ ВАЛ RWD в центральном тоннеле с подвесным подшипником (CSB) и шарниром Гука;
5. ЗАДНИЙ РЕДУКТОР (дифференциал BMW 210K) на задней оси (Y=-1.2825) с внутренними коническими шестернями;
6. 2 ЗАДНИЕ ПОЛУОСИ СО ШРУСАМИ к задним ступицам!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_tube_along_points, make_helical_gear,
    make_bevel_gear,
)


def _build_dmf_and_clutch_530d(col, root_parent):
    """Двухмассовый маховик Ø240 мм (LuK/Sachs), ведомый диск, корзина с 18 лепестками, выжимной."""
    objs = []
    zc = S.Z_CRANK
    yf = S.Y_FLYWHEEL_FACE  # +1.230 м

    cl_piv = make_empty("Clutch_DMF_Pivot", location=(0.0, yf - 0.036, zc),
                        col=col, parent=root_parent, size=0.07)
    pv = Vector(cl_piv.location)

    # Первичная масса DMF + зубчатый венец стартера
    objs.append(make_cylinder("DMF_Primary_Mass", radius=0.132, depth=0.020, segments=40,
                              axis="Y", location=Vector((0.0, yf - 0.014, zc)) - pv, bevel=0.003,
                              mat_name="forged_steel", col=col, parent=cl_piv))
    objs.append(make_helical_gear("DMF_Starter_RingGear", teeth=72, pitch_radius=0.138, width=0.013,
                                  bore_radius=0.128, helix_deg=0.0, axis="Y",
                                  location=Vector((0.0, yf - 0.012, zc)) - pv,
                                  mat_name="machined_steel", col=col, parent=cl_piv, slices=1))
    for k in range(6):
        a = 2.0 * math.pi * k / 6.0
        objs.append(make_cylinder(f"DMF_CrankBolt_{k+1}", radius=0.006, depth=0.016, segments=6,
                                  axis="Y", location=Vector((0.034 * math.cos(a), yf - 0.024, zc + 0.034 * math.sin(a))) - pv,
                                  mat_name="machined_steel", col=col, parent=cl_piv))

    # Две внутренние дуговые демпферные пружины DMF
    for s_idx, (a0, a1) in enumerate([(0.25, 2.85), (3.40, 6.00)]):
        arc_pts = []
        n_arc = 26
        for i in range(n_arc):
            t = i / (n_arc - 1)
            ang = a0 + (a1 - a0) * t
            coil_a = t * 14.0 * 2.0 * math.pi
            r_c = 0.098 + 0.008 * math.cos(coil_a)
            y_c = (yf - 0.028) + 0.007 * math.sin(coil_a)
            arc_pts.append(Vector((r_c * math.cos(ang), y_c, zc + r_c * math.sin(ang))) - pv)
        objs.append(make_tube_along_points(f"DMF_Internal_ArcSpring_{s_idx+1}", arc_pts,
                                           radius=0.0042, segments=8, samples=n_arc * 2,
                                           mat_name="machined_steel", col=col, parent=cl_piv))

    # Вторичная масса + ведомый диск сцепления Ø240 мм
    objs.append(make_hollow_cylinder("DMF_Secondary_FrictionMass", r_outer=0.126, r_inner=0.048,
                                     depth=0.014, segments=36, axis="Y",
                                     location=Vector((0.0, yf - 0.040, zc)) - pv,
                                     mat_name="machined_steel", col=col, parent=cl_piv))
    y_disc = yf - 0.052
    objs.append(make_hollow_cylinder("Clutch_FrictionDisc_Lining", r_outer=0.122, r_inner=0.074,
                                     depth=0.009, segments=36, axis="Y",
                                     location=Vector((0.0, y_disc, zc)) - pv,
                                     mat_name="friction_pad", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_FrictionDisc_Web", r_outer=0.082, r_inner=0.022,
                                     depth=0.004, segments=28, axis="Y",
                                     location=Vector((0.0, y_disc, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_Disc_SplinedHub", r_outer=0.024, r_inner=0.014,
                                     depth=0.032, segments=24, axis="Y",
                                     location=Vector((0.0, y_disc - 0.004, zc)) - pv,
                                     mat_name="machined_steel", col=col, parent=cl_piv))

    # Корзина сцепления с 18 лепестками диафрагменной пружины + выжимной и рабочий цилиндр
    y_pp = yf - 0.068
    objs.append(make_hollow_cylinder("Clutch_PressurePlate_Ring", r_outer=0.123, r_inner=0.072,
                                     depth=0.016, segments=36, axis="Y",
                                     location=Vector((0.0, y_pp + 0.005, zc)) - pv,
                                     mat_name="cast_iron_block", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_Cover_Housing", r_outer=0.130, r_inner=0.082,
                                     depth=0.034, segments=36, axis="Y",
                                     location=Vector((0.0, y_pp - 0.008, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=cl_piv))
    for k in range(18):
        a = 2.0 * math.pi * k / 18.0
        objs.append(make_box(f"Clutch_Diaphragm_Finger_{k+1}", size=(0.056, 0.004, 0.012),
                             location=Vector((0.056 * math.cos(a), y_pp - 0.024, zc + 0.056 * math.sin(a))) - pv,
                             rotation=(0.0, -a, 0.22), bevel=0.001,
                             mat_name="machined_steel", col=col, parent=cl_piv))

    y_rel = yf - 0.112
    objs.append(make_hollow_cylinder("Clutch_Release_Bearing", r_outer=0.036, r_inner=0.021,
                                     depth=0.024, segments=24, axis="Y",
                                     location=(0.0, y_rel, zc), mat_name="machined_steel",
                                     col=col, parent=root_parent))
    objs.append(make_tube_along_points(
        "Clutch_Release_Fork",
        [(0.045, y_rel - 0.014, zc), (-0.035, y_rel - 0.012, zc), (-0.145, y_rel - 0.018, zc)],
        radius=0.013, segments=10, samples=12, mat_name="forged_steel", col=col, parent=root_parent
    ))
    objs.append(make_cylinder("Clutch_Slave_Cylinder", radius=0.017, depth=0.098, segments=20,
                              axis="Y", location=(-0.145, y_rel + 0.056, zc), bevel=0.004,
                              mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_cylinder("Clutch_Slave_PushRod", radius=0.005, depth=0.036, segments=12,
                              axis="Y", location=(-0.145, y_rel - 0.002, zc),
                              mat_name="machined_steel", col=col, parent=root_parent))
    return objs, cl_piv


def _build_zf_s5d390z_5speed_rwd_gearbox(col, root_parent):
    """
    ПРОДОЛЬНАЯ 5-СТУПЕНЧАТАЯ МКПП ZF S5D-390Z (RWD) BMW E39 530d:
    - Первичный вал (Y=1.20..1.02) + соосный главный выходной вал (Y=1.02..0.60, ось Z=0.340!)
      + нижний промежуточный вал (countershaft, Y=1.04..0.68, ось Z=0.264, межосевое 76 мм!);
    - Постоянная входная пара (4th/Direct Drive) + 4 пары косозубых шестерён (1, 2, 3, 5) + задний ход!
    - 3 синхронизатора (1-2, 3-4, 5-R) с золотисто-бронзовыми кольцами + 3 вилки + кулиса к рычагу в салоне;
    - Разборный литой алюминиевый корпус (колокол + верхний/нижний картер с рёбрами + хвостовик)!
    """
    objs = []
    z_main = S.Z_CRANK       # 0.340 м
    cd = 0.076               # 76 мм межосевое расстояние валов ZF S5D-390Z
    z_cnt = z_main - cd      # 0.264 м — промежуточный вал!
    yf = S.Y_FLYWHEEL_FACE   # +1.230 м

    # 1. Валы 5-МКПП ZF (первичный, главный выходной и промежуточный) + подшипники
    objs.append(make_cylinder("Gearbox_ZF_InputShaft", radius=0.015, depth=0.21, segments=22,
                              axis="Y", location=(0.0, 1.115, z_main),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_ZF_MainOutputShaft", radius=0.016, depth=0.43, segments=22,
                              axis="Y", location=(0.0, 0.810, z_main),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_ZF_CounterShaft", radius=0.016, depth=0.38, segments=22,
                              axis="Y", location=(0.0, 0.865, z_cnt),
                              mat_name="machined_steel", col=col, parent=root_parent))

    for y_brg, btag in [(1.045, "Front"), (0.860, "Mid"), (0.675, "Rear")]:
        for z_sh, stag in [(z_main, "Main"), (z_cnt, "Counter")]:
            objs.append(make_hollow_cylinder(f"Gearbox_ZF_Bearing_{stag}_{btag}", r_outer=0.030,
                                             r_inner=0.016, depth=0.018, segments=24, axis="Y",
                                             location=(0.0, y_brg, z_sh),
                                             mat_name="forged_steel", col=col, parent=root_parent))

    # 2. ПЯТЬ ПАР КОСОЗУБЫХ ШЕСТЕРЁН (InputDrive, 3rd, 2nd, 1st, 5th) + 3 СИНХРОНИЗАТОРА С БРОНЗОЙ!
    gears_zf = [
        ("InputDrive", 1.015, 0.032, 0.044, 24, 33, 0.020),
        ("3rd",        0.955, 0.036, 0.040, 27, 30, 0.018),
        ("2nd",        0.895, 0.044, 0.032, 33, 24, 0.019),
        ("1st",        0.825, 0.054, 0.022, 41, 17, 0.020),
        ("5th",        0.725, 0.028, 0.048, 21, 36, 0.018),
    ]
    for gtag, yg, r_m, r_c, t_m, t_c, gw in gears_zf:
        objs.append(make_helical_gear(f"Gear_ZF_{gtag}_Main", teeth=t_m, pitch_radius=r_m,
                                      width=gw, bore_radius=0.015, helix_deg=22.0, axis="Y",
                                      location=(0.0, yg, z_main), mat_name="machined_steel",
                                      col=col, parent=root_parent))
        objs.append(make_helical_gear(f"Gear_ZF_{gtag}_Counter", teeth=t_c, pitch_radius=r_c,
                                      width=gw, bore_radius=0.016, helix_deg=-22.0, axis="Y",
                                      location=(0.0, yg, z_cnt), mat_name="machined_steel",
                                      col=col, parent=root_parent))

    # Три синхронизатора (3-4, 1-2, 5-R) с золотистыми бронзовыми блокирующими кольцами!
    for stag, ys, zs, rs in [
        ("3_4", 0.985, z_main, 0.036),
        ("1_2", 0.860, z_main, 0.038),
        ("5_R", 0.765, z_main, 0.035),
    ]:
        objs.append(make_hollow_cylinder(f"Synchro_ZF_{stag}_Sleeve", r_outer=rs, r_inner=rs - 0.008,
                                         depth=0.022, segments=28, axis="Y", location=(0.0, ys, zs),
                                         mat_name="forged_steel", col=col, parent=root_parent))
        for dy_b, bside in [(-0.013, "R"), (0.013, "F")]:
            objs.append(make_hollow_cylinder(f"Synchro_ZF_{stag}_BronzeRing_{bside}",
                                             r_outer=rs - 0.002, r_inner=rs - 0.009,
                                             depth=0.006, segments=28, axis="Y",
                                             location=(0.0, ys + dy_b, zs),
                                             mat_name="synchro_bronze", col=col, parent=root_parent))

    # Паразитная шестерня заднего хода
    objs.append(make_cylinder("Gear_ZF_Reverse_IdlerShaft", radius=0.009, depth=0.075, segments=16,
                              axis="Y", location=(0.058, 0.785, 0.5 * (z_main + z_cnt)),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_helical_gear("Gear_ZF_Reverse_Idler", teeth=18, pitch_radius=0.024, width=0.018,
                                  bore_radius=0.009, helix_deg=0.0, axis="Y",
                                  location=(0.058, 0.785, 0.5 * (z_main + z_cnt)), mat_name="machined_steel",
                                  col=col, parent=root_parent, slices=1))

    # 3 штока, 3 бронзовые вилки и тяга кулисы к рычагу в салоне (Y=+0.26)
    for x_rod, z_rod, ys, ftag in [(-0.056, z_main + 0.034, 0.985, "3_4"),
                                   (-0.056, z_main - 0.012, 0.860, "1_2"),
                                   (-0.044, z_main + 0.048, 0.765, "5_R")]:
        objs.append(make_cylinder(f"Shift_Rail_{ftag}", radius=0.0065, depth=0.35, segments=14,
                                  axis="Y", location=(x_rod, 0.865, z_rod),
                                  mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_box(f"Shift_Fork_{ftag}", size=(0.066, 0.012, 0.032),
                             location=(x_rod * 0.55, ys, 0.5 * (z_rod + z_main)), bevel=0.003,
                             mat_name="synchro_bronze", col=col, parent=root_parent))
    objs.append(make_tube_along_points(
        "Shift_Linkage_CarrierArm",
        [(0.0, 0.65, z_main + 0.015), (0.0, 0.45, z_main + 0.015), (0.0, 0.255, z_main + 0.018)],
        radius=0.010, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
    ))

    # 3. РАЗБОРНЫЙ АЛЮМИНИЕВЫЙ КОРПУС 5-МКПП ZF S5D-390Z (скрывается в учебном разрезе!)
    objs.append(make_hollow_cylinder("Gearbox_ZF_Bellhousing", r_outer=0.170, r_inner=0.152,
                                     depth=0.165, segments=28, axis="Y",
                                     location=(0.0, yf - 0.082, z_main + 0.008),
                                     mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_ZF_MainCase_Upper", size=(0.225, 0.395, 0.118),
                         location=(0.0, 0.865, z_main + 0.025), bevel=0.026, bevel_segs=3,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_ZF_MainCase_Lower", size=(0.225, 0.395, 0.108),
                         location=(0.0, 0.865, z_main - 0.098), bevel=0.026, bevel_segs=3,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    for kr_g in range(5):
        objs.append(make_box(f"Gearbox_ZF_CastRib_{kr_g+1}", size=(0.008, 0.33, 0.012),
                             location=(-0.064 + kr_g * 0.032, 0.865, z_main - 0.152), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_ZF_RearTailHousing", radius=0.078, r_top=0.056, depth=0.125,
                              segments=24, axis="Y", location=(0.0, 0.655, z_main - 0.012),
                              mat_name="cast_aluminum", col=col, parent=root_parent))
    # Задняя траверса-опора КПП ZF (крепится к днищу тоннеля — 0 висящих!)
    objs.append(make_box("Gearbox_ZF_RearCrossmember", size=(0.440, 0.068, 0.034),
                         location=(0.0, 0.665, z_main - 0.132), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    for sx in [-0.045, 0.045]:
        objs.append(make_cylinder(f"Gearbox_ZF_RubberMount_{'L' if sx<0 else 'R'}", radius=0.024, depth=0.048,
                                  segments=14, axis="Z", location=(sx, 0.665, z_main - 0.095),
                                  mat_name="rubber_black", col=col, parent=root_parent))
    return objs


def _build_rwd_propshaft_reardiff_halfshafts(col, root_parent):
    """
    НАСТОЯЩИЙ ЗАДНИЙ ПРИВОД BMW E39 530d (RWD):
    1) Эластичная муфта Guibo (Hardy-Scheibe) на выходе из 5-МКПП ZF (Y = 0.585);
    2) Двухсекционный стальной КАРДАННЫЙ ВАЛ в центральном тоннеле с подвесным подшипником (Y = -0.220)
       и шарниром Гука (U-Joint) до заднего редуктора (Y = -1.07);
    3) ЗАДНИЙ РЕДУКТОР (дифференциал BMW 210K) на задней оси (Y = -1.2825, Z = 0.318) с ребристым корпусом,
       внутренней главной парой, сателлитами и выходными фланцами;
    4) 2 ЗАДНИЕ ПОЛУОСИ СО ШРУСАМИ (внутренние у редуктора, внешние у задних ступиц)!
    """
    objs = []
    z_ps = S.Z_CRANK       # 0.340 м (выход КПП)
    z_rd = S.Z_REAR_DIFF   # 0.318 м (ось заднего редуктора)
    y_rd = S.Y_REAR_DIFF   # -1.2825 м

    # 1. Фланец хвостовика КПП + ЭЛАСТИЧНАЯ МУФТА (GUIBO / HARDY-SCHEIBE) на 6 болтах!
    objs.append(make_cylinder("Gearbox_Output_3BoltFlange", radius=0.056, depth=0.022, segments=18,
                              axis="Y", location=(0.0, 0.605, z_ps),
                              mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_hollow_cylinder("Propshaft_Guibo_FlexDisc", r_outer=0.062, r_inner=0.024,
                                     depth=0.032, segments=12, axis="Y",
                                     location=(0.0, S.Y_GUIBO, z_ps),
                                     mat_name="rubber_black", col=col, parent=root_parent))
    for kb in range(6):
        ab = 2.0 * math.pi * kb / 6.0
        objs.append(make_cylinder(f"Propshaft_Guibo_Bolt_{kb+1}", radius=0.006, depth=0.056, segments=6,
                                  axis="Y", location=(0.044 * math.cos(ab), S.Y_GUIBO, z_ps + 0.044 * math.sin(ab)),
                                  mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Propshaft_Front_Flange", radius=0.054, depth=0.022, segments=18,
                              axis="Y", location=(0.0, S.Y_GUIBO - 0.024, z_ps),
                              mat_name="forged_steel", col=col, parent=root_parent))

    # 2. ДВУХСЕКЦИОННЫЙ КАРДАННЫЙ ВАЛ RWD + ПОДВЕСНОЙ ПОДШИПНИК (CSB) В ЦЕНТРАЛЬНОМ ТОННЕЛЕ!
    objs.append(make_tube_along_points(
        "Propshaft_Front_Tube_RWD",
        [(0.0, S.Y_GUIBO - 0.030, z_ps), (0.0, S.Y_CSB + 0.030, 0.332)],
        radius=0.032, segments=20, samples=10, mat_name="chassis_black", col=col, parent=root_parent
    ))
    # Подвесной подшипник кардана (Center Support Bearing + резиновая обойма + арка крепления к тоннелю!)
    objs.append(make_hollow_cylinder("Propshaft_CSB_RubberCarrier", r_outer=0.062, r_inner=0.030,
                                     depth=0.042, segments=22, axis="Y",
                                     location=(0.0, S.Y_CSB, 0.332),
                                     mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Propshaft_CSB_BodyBracket", size=(0.245, 0.048, 0.024),
                         location=(0.0, S.Y_CSB, 0.388), bevel=0.005,
                         mat_name="forged_steel", col=col, parent=root_parent))
    for sx in [-0.075, 0.075]:
        objs.append(make_box(f"Propshaft_CSB_Leg_{'L' if sx<0 else 'R'}", size=(0.022, 0.040, 0.062),
                             location=(sx, S.Y_CSB, 0.362), bevel=0.003,
                             mat_name="forged_steel", col=col, parent=root_parent))
    # Шарнир Гука (U-Joint) сразу за подвесным подшипником
    objs.append(make_box("Propshaft_Center_UJoint_Yoke", size=(0.064, 0.072, 0.064),
                         location=(0.0, S.Y_CSB - 0.048, 0.330), bevel=0.010,
                         mat_name="forged_steel", col=col, parent=root_parent))
    # Задняя секция карданного вала до ШРУСа входного фланца заднего редуктора!
    objs.append(make_tube_along_points(
        "Propshaft_Rear_Tube_RWD",
        [(0.0, S.Y_CSB - 0.075, 0.330), (0.0, y_rd + 0.175, z_rd)],
        radius=0.032, segments=20, samples=12, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_cylinder("Propshaft_Rear_CVJoint", radius=0.052, depth=0.054, segments=22,
                              axis="Y", location=(0.0, y_rd + 0.165, z_rd), bevel=0.006,
                              mat_name="forged_steel", col=col, parent=root_parent))

    # 3. ЗАДНИЙ РЕДУКТОР (ДИФФЕРЕНЦИАЛ BMW 210K) НА ЗАДНЕЙ ОСИ Y = -1.2825!
    objs.append(make_cylinder("RearDiff_Pinion_Nose", radius=0.048, r_top=0.066, depth=0.115,
                              segments=22, axis="Y", location=(0.0, y_rd + 0.105, z_rd),
                              mat_name="cast_iron_block", col=col, parent=root_parent))
    objs.append(make_box("RearDiff_CastIron_Housing", size=(0.225, 0.215, 0.205),
                         location=(0.0, y_rd, z_rd), bevel=0.032, bevel_segs=3,
                         mat_name="cast_iron_block", col=col, parent=root_parent))
    # Ребристая алюминиевая задняя крышка редуктора BMW с ушами крепления к заднему подрамнику!
    objs.append(make_box("RearDiff_Alu_RearCover", size=(0.210, 0.044, 0.195),
                         location=(0.0, y_rd - 0.112, z_rd), bevel=0.016,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    for ir in range(5):
        objs.append(make_box(f"RearDiff_CoolingFin_{ir+1}", size=(0.008, 0.022, 0.165),
                             location=(-0.064 + ir * 0.032, y_rd - 0.138, z_rd), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    # Внутренние конические шестерни главной пары и сателлиты (для технического осмотра/разреза)
    objs.append(make_bevel_gear("RearDiff_CrownWheel", teeth=35, r_outer=0.084, r_inner=0.052,
                                height=0.024, bore=0.042, axis="X",
                                location=(-0.048, y_rd, z_rd),
                                mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_bevel_gear("RearDiff_PinionGear", teeth=13, r_outer=0.028, r_inner=0.016,
                                height=0.028, bore=0.012, axis="Y",
                                location=(0.0, y_rd + 0.058, z_rd),
                                mat_name="machined_steel", col=col, parent=root_parent))

    # 4. ДВЕ ЗАДНИЕ ПОЛУОСИ СО ШРУСАМИ (внутренний ШРУС у редуктора -> вал -> внешний ШРУС к задней ступице!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"RearDiff_OutputFlange_{tag}", radius=0.050, depth=0.028, segments=22,
                                  axis="X", location=(side * 0.125, y_rd, z_rd), bevel=0.003,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        # Внутренний ШРУС + гофрированный резиновый пыльник
        objs.append(make_cylinder(f"Rear_InnerCV_Joint_{tag}", radius=0.046, depth=0.058, segments=20,
                                  axis="X", location=(side * 0.162, y_rd, z_rd), bevel=0.006,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_InnerCV_Boot_{tag}", radius=0.044, r_top=0.022, depth=0.088,
                                  segments=18, axis="X", location=(side * 0.222, y_rd, z_rd),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        # Стальной вал задней полуоси (от внутреннего ШРУСа до внешнего ШРУСа в задней ступице!)
        objs.append(make_tube_along_points(
            f"Rear_HalfShaft_Axle_{tag}",
            [(side * 0.210, y_rd, z_rd), (side * 0.625, y_rd, S.TIRE_RADIUS)],
            radius=0.0165, segments=16, samples=8, mat_name="chassis_black", col=col, parent=root_parent
        ))
        # Внешний ШРУС + гофрированный резиновый пыльник у заднего поворотного кулака!
        objs.append(make_cylinder(f"Rear_OuterCV_Boot_{tag}", radius=0.022, r_top=0.046, depth=0.086,
                                  segments=18, axis="X", location=(side * 0.595, y_rd, S.TIRE_RADIUS),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_OuterCV_Joint_{tag}", radius=0.046, depth=0.062, segments=20,
                                  axis="X", location=(side * 0.655, y_rd, S.TIRE_RADIUS), bevel=0.006,
                                  mat_name="forged_steel", col=col, parent=root_parent))

    return objs


def build_drivetrain_and_gearbox(root_parent):
    """Собирает сцепление DMF, 5-МКПП ZF S5D-390Z, кардан с подвесным, задний редуктор и задние полуоси RWD."""
    col = get_or_create_collection("08_Drivetrain_RWD_ZF5_Propshaft_Diff")
    _, cl_piv = _build_dmf_and_clutch_530d(col, root_parent)
    _build_zf_s5d390z_5speed_rwd_gearbox(col, root_parent)
    _build_rwd_propshaft_reardiff_halfshafts(col, root_parent)
    return cl_piv
