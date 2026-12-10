# -*- coding: utf-8 -*-
"""
НАСТОЯЩАЯ ЗАДНЕПРИВОДНАЯ (RWD) ТРАНСМИССИЯ MERCEDES-BENZ C-CLASS W202 (C 220 CDI):
1. Двухмассовый маховик LuK/Sachs Ø240 мм + сцепление OM 611 (ведомый диск, корзина с 16 лепестками,
   выжимной подшипник, вилка и рабочий цилиндр сцепления);
2. Продольная 5-ступенчатая МКПП Mercedes-Benz 717.4 (GL 68/20, RWD) сразу за OM 611 (Y = 1.145 .. 0.505):
   - соосные первичный и главный выходной вал + нижний промежуточный вал (layshaft) на подшипниках;
   - пара постоянного зацепления + 5 пар косозубых шестерён + задний ход + 3 синхронизатора с бронзовыми кольцами;
   - 3 штока и бронзовые вилки переключения + внешняя тяга кулисы к рычагу КПП в салоне;
   - разборный ребристый алюминиевый корпус (Gearbox_717_4_*, скрывается на разрезе 16_gearbox_cutaway.jpg!)
     + траверса крепления к днищу + эластичная резиновая муфта Харди (Hardyscheibe) на выходном 3-лапом фланце;
3. Двухсекционный КАРДАННЫЙ ВАЛ (Y = +0.475 .. -1.165) в центральном тоннеле с ПОДВЕСНЫМ ПОДШИПНИКОМ и крестовиной;
4. ЗАДНИЙ РЕДУКТОР (ДИФФЕРЕНЦИАЛ) MERCEDES строго на задней оси (Y = -1.345, Z = 0.317) с оребрённой
   алюминиевой задней крышкой, входным фланцем кардана и левым/правым фланцами ШРУС к 2 задним полуосям!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_tube_along_points, make_helical_gear,
)


def _build_om611_dmf_and_clutch(col, root_parent):
    """Двухмассовый маховик Ø240 мм + сцепление CDI OM 611 + выжимной механизм."""
    objs = []
    zc = S.Z_CRANK           # 0.342 м
    yf = S.Y_FLYWHEEL_FACE   # +1.145 м

    cl_piv = make_empty("Clutch_DMF_Pivot", location=(0.0, yf - 0.034, zc),
                        col=col, parent=root_parent, size=0.08)
    pv = Vector(cl_piv.location)

    # 1. Первичная масса DMF + зубчатый венец стартера
    objs.append(make_cylinder("DMF_Primary_Mass", radius=0.132, depth=0.018, segments=40,
                              axis="Y", location=Vector((0.0, yf - 0.013, zc)) - pv, bevel=0.003,
                              mat_name="forged_steel", col=col, parent=cl_piv))
    objs.append(make_helical_gear("DMF_Starter_RingGear", teeth=74, pitch_radius=0.138, width=0.012,
                                  bore_radius=0.128, helix_deg=0.0, axis="Y",
                                  location=Vector((0.0, yf - 0.011, zc)) - pv,
                                  mat_name="machined_steel", col=col, parent=cl_piv, slices=1))
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0
        objs.append(make_cylinder(f"DMF_CrankBolt_{k+1}", radius=0.0055, depth=0.015, segments=6,
                                  axis="Y", location=Vector((0.034 * math.cos(a), yf - 0.022, zc + 0.034 * math.sin(a))) - pv,
                                  mat_name="machined_steel", col=col, parent=cl_piv))

    # 2. Две внутренние дуговые демпферные пружины DMF
    for s_idx, (a0, a1) in enumerate([(0.25, 2.85), (3.40, 6.00)]):
        arc_pts = []
        n_arc = 28
        for i in range(n_arc):
            t = i / (n_arc - 1)
            ang = a0 + (a1 - a0) * t
            coil_a = t * 14.0 * 2.0 * math.pi
            r_c = 0.098 + 0.007 * math.cos(coil_a)
            y_c = (yf - 0.026) + 0.006 * math.sin(coil_a)
            arc_pts.append(Vector((r_c * math.cos(ang), y_c, zc + r_c * math.sin(ang))) - pv)
        objs.append(make_tube_along_points(f"DMF_Internal_ArcSpring_{s_idx+1}", arc_pts,
                                           radius=0.0040, segments=8, samples=n_arc * 2,
                                           mat_name="machined_steel", col=col, parent=cl_piv))

    # 3. Вторичная масса + ведомый диск Ø240 мм + корзина с 16 лепестками!
    objs.append(make_hollow_cylinder("DMF_Secondary_FrictionMass", r_outer=0.125, r_inner=0.048,
                                     depth=0.013, segments=36, axis="Y",
                                     location=Vector((0.0, yf - 0.038, zc)) - pv,
                                     mat_name="machined_steel", col=col, parent=cl_piv))
    y_disc = yf - 0.050
    objs.append(make_hollow_cylinder("Clutch_FrictionDisc_Lining", r_outer=0.121, r_inner=0.075,
                                     depth=0.009, segments=36, axis="Y",
                                     location=Vector((0.0, y_disc, zc)) - pv,
                                     mat_name="friction_pad", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_FrictionDisc_Web", r_outer=0.082, r_inner=0.020,
                                     depth=0.004, segments=28, axis="Y",
                                     location=Vector((0.0, y_disc, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_Disc_SplinedHub", r_outer=0.022, r_inner=0.013,
                                     depth=0.030, segments=24, axis="Y",
                                     location=Vector((0.0, y_disc - 0.004, zc)) - pv,
                                     mat_name="machined_steel", col=col, parent=cl_piv))

    y_pp = yf - 0.064
    objs.append(make_hollow_cylinder("Clutch_PressurePlate_Ring", r_outer=0.122, r_inner=0.074,
                                     depth=0.015, segments=36, axis="Y",
                                     location=Vector((0.0, y_pp + 0.005, zc)) - pv,
                                     mat_name="cast_iron_block", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_Cover_Housing", r_outer=0.129, r_inner=0.082,
                                     depth=0.032, segments=36, axis="Y",
                                     location=Vector((0.0, y_pp - 0.007, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=cl_piv))
    for k in range(16):
        a = 2.0 * math.pi * k / 16.0
        objs.append(make_box(f"Clutch_Diaphragm_Finger_{k+1}", size=(0.056, 0.004, 0.012),
                             location=Vector((0.056 * math.cos(a), y_pp - 0.022, zc + 0.056 * math.sin(a))) - pv,
                             rotation=(0.0, -a, 0.22), bevel=0.001,
                             mat_name="machined_steel", col=col, parent=cl_piv))

    # Выжимной подшипник + вилка + РЦС
    y_rel = yf - 0.108
    objs.append(make_hollow_cylinder("Clutch_Release_Bearing", r_outer=0.036, r_inner=0.020,
                                     depth=0.022, segments=24, axis="Y",
                                     location=(0.0, y_rel, zc), mat_name="machined_steel",
                                     col=col, parent=root_parent))
    objs.append(make_tube_along_points("Clutch_Release_Fork",
                                       [(0.044, y_rel - 0.012, zc), (-0.022, y_rel - 0.010, zc),
                                        (-0.092, y_rel - 0.014, zc), (-0.145, y_rel - 0.016, zc)],
                                       radius=0.012, segments=10, samples=14, mat_name="forged_steel",
                                       col=col, parent=root_parent))
    objs.append(make_cylinder("Clutch_Slave_Cylinder", radius=0.016, depth=0.092, segments=20,
                              axis="Y", location=(-0.145, y_rel + 0.052, zc), bevel=0.004,
                              mat_name="cast_aluminum", col=col, parent=root_parent))

    return objs, cl_piv


def _build_mb_717_4_5spd_rwd_gearbox(col, root_parent):
    """
    ПРОДОЛЬНАЯ 5-СТУПЕНЧАТАЯ МКПП MERCEDES-BENZ 717.4 (GL 68/20, RWD, Y = 1.145 .. 0.505):
    - Первичный вал, главный выходной вал и промежуточный вал (layshaft) на подшипниках;
    - Пара постоянного зацепления + 5 пар косозубых шестерён + задний ход + 3 бронзовых синхронизатора;
    - 3 штока и вилки переключения + внешняя тяга кулисы к рычагу в салоне;
    - Выходной 3-лапый фланец + эластичная резиновая муфта Харди (Hardyscheibe);
    - Разборный алюминиевый корпус (префикс Gearbox_717_4_* скрывается на 16_gearbox_cutaway.jpg!).
    """
    objs = []
    z_main = S.Z_CRANK   # 0.342 м
    cd = 0.078           # 78 мм межосевое расстояние МКПП 717.4
    z_lay = z_main - cd  # 0.264 м
    yf = S.Y_FLYWHEEL_FACE  # +1.145 м

    # 1. Валы и подшипники
    objs.append(make_cylinder("Gearbox_InputShaft", radius=0.014, depth=0.165, segments=22,
                              axis="Y", location=(0.0, 1.032, z_main),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_MainOutputShaft", radius=0.015, depth=0.455, segments=22,
                              axis="Y", location=(0.0, 0.720, z_main),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_CounterLayshaft", radius=0.015, depth=0.415, segments=22,
                              axis="Y", location=(0.0, 0.768, z_lay),
                              mat_name="machined_steel", col=col, parent=root_parent))
    for y_brg, btag in [(0.985, "Front"), (0.765, "Mid"), (0.568, "Rear")]:
        for z_sh, stag in [(z_main, "Main"), (z_lay, "Lay")]:
            objs.append(make_hollow_cylinder(f"Gearbox_Bearing_{stag}_{btag}", r_outer=0.030,
                                             r_inner=0.015, depth=0.017, segments=24, axis="Y",
                                             location=(0.0, y_brg, z_sh),
                                             mat_name="forged_steel", col=col, parent=root_parent))

    # 2. Пара постоянного зацепления + 5 пар косозубых шестерён 5-МКПП 717.4 (сумма радиусов = 0.078!)
    gears_spec = [
        ("InputDrive", 0.955, 0.032, 0.046, 23, 33, 0.019),
        ("1st",        0.895, 0.055, 0.023, 40, 17, 0.020),
        ("2nd",        0.830, 0.048, 0.030, 35, 22, 0.019),
        ("3rd",        0.740, 0.042, 0.036, 30, 26, 0.018),
        ("4th",        0.675, 0.037, 0.041, 27, 30, 0.018),
        ("5th",        0.605, 0.028, 0.050, 20, 36, 0.017),
    ]
    for gtag, yg, r_m, r_l, t_m, t_l, gw in gears_spec:
        objs.append(make_helical_gear(f"Gear_{gtag}_Main", teeth=t_m, pitch_radius=r_m,
                                      width=gw, bore_radius=0.015, helix_deg=22.0, axis="Y",
                                      location=(0.0, yg, z_main), mat_name="machined_steel",
                                      col=col, parent=root_parent))
        objs.append(make_helical_gear(f"Gear_{gtag}_Lay", teeth=t_l, pitch_radius=r_l,
                                      width=gw, bore_radius=0.015, helix_deg=-22.0, axis="Y",
                                      location=(0.0, yg, z_lay), mat_name="machined_steel",
                                      col=col, parent=root_parent))

    # 3 синхронизатора (1-2, 3-4, 5-R) с золотисто-бронзовыми блокирующими кольцами!
    for stag, ys, rs in [("1_2", 0.862, 0.038), ("3_4", 0.708, 0.036), ("5_R", 0.635, 0.034)]:
        objs.append(make_hollow_cylinder(f"Synchro_{stag}_Sleeve", r_outer=rs, r_inner=rs - 0.008,
                                         depth=0.022, segments=28, axis="Y", location=(0.0, ys, z_main),
                                         mat_name="forged_steel", col=col, parent=root_parent))
        for dy_b, bside in [(-0.013, "R"), (0.013, "F")]:
            objs.append(make_hollow_cylinder(f"Synchro_{stag}_BronzeRing_{bside}",
                                             r_outer=rs - 0.002, r_inner=rs - 0.009,
                                             depth=0.006, segments=28, axis="Y",
                                             location=(0.0, ys + dy_b, z_main),
                                             mat_name="synchro_bronze", col=col, parent=root_parent))

    # Паразитная шестерня заднего хода
    objs.append(make_cylinder("Gear_Reverse_IdlerShaft", radius=0.0085, depth=0.072, segments=16,
                              axis="Y", location=(0.058, 0.862, 0.5 * (z_main + z_lay)),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_helical_gear("Gear_Reverse_Idler", teeth=18, pitch_radius=0.024, width=0.017,
                                  bore_radius=0.0085, helix_deg=0.0, axis="Y",
                                  location=(0.058, 0.862, 0.5 * (z_main + z_lay)), mat_name="machined_steel",
                                  col=col, parent=root_parent, slices=1))

    # 3 штока и бронзовые вилки переключения + внешняя тяга кулисы к рычагу КПП!
    for x_rod, z_rod, ys, ftag in [(-0.058, z_main + 0.018, 0.862, "1_2"),
                                   (-0.058, z_main - 0.012, 0.708, "3_4"),
                                   (-0.044, z_main + 0.040, 0.635, "5_R")]:
        objs.append(make_cylinder(f"Shift_Rail_{ftag}", radius=0.006, depth=0.36, segments=14,
                                  axis="Y", location=(x_rod, 0.755, z_rod),
                                  mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_box(f"Shift_Fork_{ftag}", size=(0.068, 0.012, 0.032),
                             location=(x_rod * 0.55, ys, 0.5 * (z_rod + z_main)), bevel=0.003,
                             mat_name="synchro_bronze", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Shift_Linkage_Rod",
                                       [(0.0, 0.56, 0.405), (0.0, 0.40, 0.420), (0.0, 0.24, 0.435)],
                                       radius=0.0085, segments=10, samples=10, mat_name="forged_steel",
                                       col=col, parent=root_parent))

    # Выходной 3-лапый фланец 717.4 + резиновая муфта Харди (Hardyscheibe Mercedes!)
    objs.append(make_cylinder("Gearbox_OutputFlange", radius=0.052, depth=0.020, segments=24,
                              axis="Y", location=(0.0, 0.502, z_main), bevel=0.003,
                              mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_hollow_cylinder("Driveshaft_Hardy_FlexDisc", r_outer=0.058, r_inner=0.022,
                                     depth=0.026, segments=18, axis="Y", location=(0.0, 0.478, z_main),
                                     mat_name="rubber_black", col=col, parent=root_parent))
    for kb in range(6):
        ab = 2.0 * math.pi * kb / 6.0
        objs.append(make_cylinder(f"Driveshaft_Hardy_Bolt_{kb+1}", radius=0.0052, depth=0.042, segments=6,
                                  axis="Y", location=(0.042 * math.cos(ab), 0.478, z_main + 0.042 * math.sin(ab)),
                                  mat_name="machined_steel", col=col, parent=root_parent))

    # 3. Разборный ребристый алюминиевый корпус Mercedes 717.4 (скрывается по префиксу Gearbox_717_4_!)
    objs.append(make_hollow_cylinder("Gearbox_717_4_Bellhousing", r_outer=0.170, r_inner=0.154,
                                     depth=0.165, segments=30, axis="Y",
                                     location=(0.0, yf - 0.082, z_main + 0.008),
                                     mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_717_4_MainCase_Upper", size=(0.222, 0.40, 0.118),
                         location=(0.0, 0.785, z_main + 0.030), bevel=0.024, bevel_segs=3,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_717_4_MainCase_Lower", size=(0.222, 0.40, 0.112),
                         location=(0.0, 0.785, z_main - 0.100), bevel=0.024, bevel_segs=3,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    for kr in range(5):
        objs.append(make_box(f"Gearbox_717_4_CastRib_{kr+1}", size=(0.007, 0.34, 0.011),
                             location=(-0.068 + kr * 0.034, 0.785, z_main - 0.158), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_717_4_RearTailHousing", size=(0.162, 0.108, 0.152),
                         location=(0.0, 0.552, z_main - 0.014), bevel=0.020,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    # Траверса крепления КПП 717.4 к лонжеронам днища (0 mm BVH!)
    objs.append(make_box("Gearbox_717_4_Crossmember", size=(0.52, 0.064, 0.030),
                         location=(0.0, 0.585, 0.212), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    for sx in [-0.070, 0.070]:
        objs.append(make_cylinder(f"Gearbox_717_4_RubberMount_{'L' if sx<0 else 'R'}", radius=0.026, depth=0.054,
                                  segments=16, axis="Z", location=(sx, 0.585, 0.242),
                                  mat_name="rubber_black", col=col, parent=root_parent))
    for sx in [-0.24, 0.24]:
        objs.append(make_box(f"Gearbox_717_4_CrossBracket_{'L' if sx<0 else 'R'}", size=(0.044, 0.068, 0.032),
                             location=(sx, 0.585, 0.204), bevel=0.004,
                             mat_name="chassis_black", col=col, parent=root_parent))

    return objs


def _build_rwd_driveshaft_and_rear_differential(col, root_parent):
    """
    ДВУХСЕКЦИОННЫЙ КАРДАННЫЙ ВАЛ RWD С ПОДВЕСНЫМ ПОДШИПНИКОМ + ЗАДНИЙ РЕДУКТОР MERCEDES (Y = -1.345)!
    """
    objs = []
    z_sh = S.Z_CRANK           # 0.342 м
    ym_c = S.Y_DRIVESHAFT_MID  # -0.350 м
    yd = S.Y_DIFF_CENTER       # -1.345 м
    zd = S.Z_DIFF_CENTER       # 0.317 м

    # 1. Двухсекционный карданный вал в центральном тоннеле (Y = +0.475 -> -1.160!)
    objs.append(make_cylinder("Driveshaft_FrontTube", radius=0.030, depth=0.84, segments=22,
                              axis="Y", location=(0.0, 0.060, z_sh),
                              mat_name="chassis_black", col=col, parent=root_parent))
    objs.append(make_cylinder("Driveshaft_RearTube", radius=0.030, depth=0.80, segments=22,
                              axis="Y", location=(0.0, -0.765, 0.5 * (z_sh + zd)),
                              rotation=(-0.030, 0.0, 0.0),
                              mat_name="chassis_black", col=col, parent=root_parent))

    # Подвесной подшипник + крестовина + кронштейн к центральному тоннелю (0 mm BVH!)
    objs.append(make_hollow_cylinder("Driveshaft_CenterSupport_Bearing", r_outer=0.054, r_inner=0.030,
                                     depth=0.040, segments=24, axis="Y", location=(0.0, ym_c, z_sh),
                                     mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Driveshaft_CenterSupport_Carrier", size=(0.240, 0.046, 0.022),
                         location=(0.0, ym_c, z_sh + 0.044), bevel=0.005,
                         mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Driveshaft_Center_UJoint", radius=0.036, depth=0.050, segments=16,
                              axis="Y", location=(0.0, ym_c - 0.040, z_sh),
                              mat_name="forged_steel", col=col, parent=root_parent))
    # Задняя эластичная муфта Харди перед редуктором Mercedes!
    objs.append(make_hollow_cylinder("Driveshaft_Rear_HardyDisc", r_outer=0.054, r_inner=0.022,
                                     depth=0.026, segments=18, axis="Y", location=(0.0, yd + 0.195, zd),
                                     mat_name="rubber_black", col=col, parent=root_parent))

    # 2. ЗАДНИЙ РЕДУКТОР (ДИФФЕРЕНЦИАЛ) MERCEDES НА ЗАДНЕЙ ОСИ (Y = -1.345, Z = 0.317!)
    objs.append(make_cylinder("RearDiff_PinionSnout", radius=0.050, depth=0.140, segments=22,
                              axis="Y", location=(0.0, yd + 0.125, zd), bevel=0.006,
                              mat_name="cast_iron_block", col=col, parent=root_parent))
    objs.append(make_box("RearDiff_MainHousing", size=(0.220, 0.210, 0.190),
                         location=(0.0, yd, zd), bevel=0.034, bevel_segs=3,
                         mat_name="cast_iron_block", col=col, parent=root_parent))
    objs.append(make_box("RearDiff_FinnedAluCover", size=(0.200, 0.044, 0.180),
                         location=(0.0, yd - 0.118, zd), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    for kr in range(6):
        objs.append(make_box(f"RearDiff_CoolingFin_{kr+1}", size=(0.165, 0.012, 0.006),
                             location=(0.0, yd - 0.144, zd - 0.062 + kr * 0.025), bevel=0.001,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    # Боковые фланцы выхода на 2 задние полуоси (соединяются с Rear_CV_InnerJoint на |X|=0.152 -> 0 mm BVH!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"RearDiff_OutputFlange_{tag}", radius=0.046, depth=0.064, segments=20,
                                  axis="X", location=(side * 0.128, yd, zd), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))

    return objs


def build_drivetrain_and_gearbox(root_parent, eng_root, crank_piv):
    col_tr = get_or_create_collection("08_Drivetrain_MB717_4_RWD")
    _, cl_piv = _build_om611_dmf_and_clutch(col_tr, root_parent)
    _build_mb_717_4_5spd_rwd_gearbox(col_tr, root_parent)
    _build_rwd_driveshaft_and_rear_differential(col_tr, root_parent)
    return cl_piv
