# -*- coding: utf-8 -*-
"""
КЛАССИЧЕСКАЯ ЗАДНЕПРИВОДНАЯ (RWD) ТРАНСМИССИЯ BMW 740i E38:
1. Двухмассовый маховик LuK Ø265 мм + сцепление V8 (ведомый диск, корзина с 18 лепестками, выжимной, вилка, РЦС);
2. Продольная 6-ступенчатая МКПП Getrag 420G (RWD) со всеми потрохами:
   - первичный вал, промежуточный вал (layshaft), вторичный выходной вал на подшипниках;
   - 6 пар косозубых шестерён + шестерня заднего хода + 3 полных синхронизатора с бронзовыми кольцами;
   - 3 штока и вилки переключения + внешняя кулиса к рычагу в салоне + ребристый алюминиевый корпус (скрывается на разрезе!);
   - эластичная резиновая муфта кардана Guibo (Hardyscheibe) на выходном фланце!
3. Двухсекционный КАРДАННЫЙ ВАЛ (Y = +0.52 -> -1.245) в центральном тоннеле с ПОДВЕСНЫМ ПОДШИПНИКОМ и крестовиной;
4. ЗАДНИЙ ДИФФЕРЕНЦИАЛ / РЕДУКТОР BMW 210K на задней оси (Y = -1.465, Z = 0.344) с ребристой алюминиевой
   крышкой, главной парой, сателлитами и левым/правым фланцами ШРУС к задним полуосям!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_tube_along_points, make_helical_gear, make_bevel_gear,
)


def _build_v8_dmf_and_clutch(col, root_parent):
    """Усиленный двухмассовый маховик Ø265 мм и сцепление V8 M62B44 + выжимной механизм."""
    objs = []
    zc = S.Z_CRANK           # 0.345 м
    yf = S.Y_FLYWHEEL_FACE   # +1.245 м

    cl_piv = make_empty("Clutch_DMF_Pivot", location=(0.0, yf - 0.036, zc),
                        col=col, parent=root_parent, size=0.08)
    pv = Vector(cl_piv.location)

    # 1. Первичная масса DMF + зубчатый венец стартера (Ø295 мм!)
    objs.append(make_cylinder("DMF_Primary_Mass", radius=0.140, depth=0.020, segments=40,
                              axis="Y", location=Vector((0.0, yf - 0.014, zc)) - pv, bevel=0.003,
                              mat_name="forged_steel", col=col, parent=cl_piv))
    objs.append(make_helical_gear("DMF_Starter_RingGear", teeth=78, pitch_radius=0.146, width=0.013,
                                  bore_radius=0.136, helix_deg=0.0, axis="Y",
                                  location=Vector((0.0, yf - 0.012, zc)) - pv,
                                  mat_name="machined_steel", col=col, parent=cl_piv, slices=1))
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0
        objs.append(make_cylinder(f"DMF_CrankBolt_{k+1}", radius=0.006, depth=0.016, segments=6,
                                  axis="Y", location=Vector((0.036 * math.cos(a), yf - 0.024, zc + 0.036 * math.sin(a))) - pv,
                                  mat_name="machined_steel", col=col, parent=cl_piv))

    # 2. Внутренние дуговые демпферные пружины DMF
    for s_idx, (a0, a1) in enumerate([(0.25, 2.85), (3.40, 6.00)]):
        arc_pts = []
        n_arc = 28
        for i in range(n_arc):
            t = i / (n_arc - 1)
            ang = a0 + (a1 - a0) * t
            coil_a = t * 14.0 * 2.0 * math.pi
            r_c = 0.106 + 0.008 * math.cos(coil_a)
            y_c = (yf - 0.028) + 0.007 * math.sin(coil_a)
            arc_pts.append(Vector((r_c * math.cos(ang), y_c, zc + r_c * math.sin(ang))) - pv)
        objs.append(make_tube_along_points(f"DMF_Internal_ArcSpring_{s_idx+1}", arc_pts,
                                           radius=0.0044, segments=8, samples=n_arc * 2,
                                           mat_name="machined_steel", col=col, parent=cl_piv))

    # 3. Вторичная масса + ведомый диск Ø265 мм + корзина с 18 лепестками!
    objs.append(make_hollow_cylinder("DMF_Secondary_FrictionMass", r_outer=0.134, r_inner=0.050,
                                     depth=0.014, segments=36, axis="Y",
                                     location=Vector((0.0, yf - 0.040, zc)) - pv,
                                     mat_name="machined_steel", col=col, parent=cl_piv))
    y_disc = yf - 0.052
    objs.append(make_hollow_cylinder("Clutch_FrictionDisc_Lining", r_outer=0.130, r_inner=0.080,
                                     depth=0.009, segments=36, axis="Y",
                                     location=Vector((0.0, y_disc, zc)) - pv,
                                     mat_name="friction_pad", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_FrictionDisc_Web", r_outer=0.088, r_inner=0.022,
                                     depth=0.004, segments=28, axis="Y",
                                     location=Vector((0.0, y_disc, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_Disc_SplinedHub", r_outer=0.024, r_inner=0.014,
                                     depth=0.032, segments=24, axis="Y",
                                     location=Vector((0.0, y_disc - 0.004, zc)) - pv,
                                     mat_name="machined_steel", col=col, parent=cl_piv))

    y_pp = yf - 0.068
    objs.append(make_hollow_cylinder("Clutch_PressurePlate_Ring", r_outer=0.131, r_inner=0.078,
                                     depth=0.016, segments=36, axis="Y",
                                     location=Vector((0.0, y_pp + 0.005, zc)) - pv,
                                     mat_name="cast_iron_block", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_Cover_Housing", r_outer=0.138, r_inner=0.088,
                                     depth=0.034, segments=36, axis="Y",
                                     location=Vector((0.0, y_pp - 0.008, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=cl_piv))
    for k in range(18):
        a = 2.0 * math.pi * k / 18.0
        objs.append(make_box(f"Clutch_Diaphragm_Finger_{k+1}", size=(0.060, 0.004, 0.012),
                             location=Vector((0.060 * math.cos(a), y_pp - 0.024, zc + 0.060 * math.sin(a))) - pv,
                             rotation=(0.0, -a, 0.22), bevel=0.001,
                             mat_name="machined_steel", col=col, parent=cl_piv))

    # Выжимной подшипник + вилка + рабочий цилиндр сцепления
    y_rel = yf - 0.114
    objs.append(make_hollow_cylinder("Clutch_Release_Bearing", r_outer=0.038, r_inner=0.022,
                                     depth=0.024, segments=24, axis="Y",
                                     location=(0.0, y_rel, zc), mat_name="machined_steel",
                                     col=col, parent=root_parent))
    objs.append(make_tube_along_points("Clutch_Release_Fork",
                                       [(0.048, y_rel - 0.014, zc), (-0.025, y_rel - 0.012, zc),
                                        (-0.098, y_rel - 0.015, zc), (-0.155, y_rel - 0.018, zc)],
                                       radius=0.013, segments=10, samples=14, mat_name="forged_steel",
                                       col=col, parent=root_parent))
    objs.append(make_cylinder("Clutch_Slave_Cylinder", radius=0.017, depth=0.098, segments=20,
                              axis="Y", location=(-0.155, y_rel + 0.056, zc), bevel=0.004,
                              mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_cylinder("Clutch_Slave_DustBoot", radius=0.014, r_top=0.007, depth=0.024, segments=16,
                              axis="Y", location=(-0.155, y_rel + 0.002, zc),
                              mat_name="rubber_black", col=col, parent=root_parent))

    return objs, cl_piv


def _build_getrag_420g_rwd_gearbox(col, root_parent):
    """
    ПРОДОЛЬНАЯ 6-СТУПЕНЧАТАЯ МКПП GETRAG 420G (RWD, Y = 1.245 .. 0.560):
    - Соосные первичный и главный выходной вал (Z = 0.345) + промежуточный вал (layshaft, Z = 0.258);
    - 6 пар косозубых шестерён + постоянное зацепление привода промвала + паразитная ЗХ + 3 бронзовых синхронизатора;
    - 3 штока и вилки переключения + внешняя тяга кулисы к рычагу в салоне;
    - Эластичная резиновая муфта кардана Guibo (Hardyscheibe) на заднем фланце!
    - Разборный ребристый алюминиевый корпус (Gearbox_420G_*, скрывается на 16_gearbox_cutaway!).
    """
    objs = []
    z_main = S.Z_CRANK   # 0.345 м (первичный и выходной вал соосны КВ!)
    cd = 0.084           # 84 мм межосевое расстояние мощной V8 КПП Getrag 420G!
    z_lay = z_main - cd  # 0.261 м (промежуточный вал layshaft!)
    yf = S.Y_FLYWHEEL_FACE  # +1.245 м

    # 1. Валы (первичный Y=1.21..1.05, главный выходной Y=1.04..0.54, промежуточный Y=1.08..0.60)
    objs.append(make_cylinder("Gearbox_InputShaft", radius=0.015, depth=0.175, segments=22,
                              axis="Y", location=(0.0, 1.125, z_main),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_MainOutputShaft", radius=0.016, depth=0.515, segments=22,
                              axis="Y", location=(0.0, 0.785, z_main),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_CounterLayshaft", radius=0.016, depth=0.475, segments=22,
                              axis="Y", location=(0.0, 0.840, z_lay),
                              mat_name="machined_steel", col=col, parent=root_parent))
    for y_brg, btag in [(1.075, "Front"), (0.835, "Mid"), (0.610, "Rear")]:
        for z_sh, stag in [(z_main, "Main"), (z_lay, "Lay")]:
            objs.append(make_hollow_cylinder(f"Gearbox_Bearing_{stag}_{btag}", r_outer=0.032,
                                             r_inner=0.016, depth=0.018, segments=24, axis="Y",
                                             location=(0.0, y_brg, z_sh),
                                             mat_name="forged_steel", col=col, parent=root_parent))

    # 2. Пара постоянного зацепления (Drive) + 6 пар косозубых шестерён Getrag 420G (сумма радиусов = 0.084!)
    gears_spec = [
        ("InputDrive", 1.045, 0.034, 0.050, 24, 35, 0.020),
        ("1st",        0.990, 0.060, 0.024, 42, 17, 0.021),
        ("2nd",        0.930, 0.053, 0.031, 37, 22, 0.020),
        ("3rd",        0.870, 0.046, 0.038, 32, 27, 0.019),
        ("4th",        0.790, 0.040, 0.044, 28, 31, 0.019),
        ("5th",        0.720, 0.034, 0.050, 24, 35, 0.018),
        ("6th",        0.655, 0.029, 0.055, 21, 39, 0.018),
    ]
    for gtag, yg, r_m, r_l, t_m, t_l, gw in gears_spec:
        objs.append(make_helical_gear(f"Gear_{gtag}_Main", teeth=t_m, pitch_radius=r_m,
                                      width=gw, bore_radius=0.016, helix_deg=22.0, axis="Y",
                                      location=(0.0, yg, z_main), mat_name="machined_steel",
                                      col=col, parent=root_parent))
        objs.append(make_helical_gear(f"Gear_{gtag}_Lay", teeth=t_l, pitch_radius=r_l,
                                      width=gw, bore_radius=0.016, helix_deg=-22.0, axis="Y",
                                      location=(0.0, yg, z_lay), mat_name="machined_steel",
                                      col=col, parent=root_parent))

    # 3 полных синхронизатора с золотисто-бронзовыми блокирующими кольцами!
    for stag, ys, zs, rs in [("1_2", 0.960, z_main, 0.040), ("3_4", 0.830, z_main, 0.038), ("5_6", 0.688, z_main, 0.036)]:
        objs.append(make_hollow_cylinder(f"Synchro_{stag}_Sleeve", r_outer=rs, r_inner=rs - 0.008,
                                         depth=0.022, segments=28, axis="Y", location=(0.0, ys, zs),
                                         mat_name="forged_steel", col=col, parent=root_parent))
        for dy_b, bside in [(-0.013, "R"), (0.013, "F")]:
            objs.append(make_hollow_cylinder(f"Synchro_{stag}_BronzeRing_{bside}",
                                             r_outer=rs - 0.002, r_inner=rs - 0.009,
                                             depth=0.006, segments=28, axis="Y",
                                             location=(0.0, ys + dy_b, zs),
                                             mat_name="synchro_bronze", col=col, parent=root_parent))

    # Паразитная шестерня заднего хода
    objs.append(make_cylinder("Gear_Reverse_IdlerShaft", radius=0.009, depth=0.075, segments=16,
                              axis="Y", location=(0.062, 0.960, 0.5 * (z_main + z_lay)),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_helical_gear("Gear_Reverse_Idler", teeth=18, pitch_radius=0.025, width=0.018,
                                  bore_radius=0.009, helix_deg=0.0, axis="Y",
                                  location=(0.062, 0.960, 0.5 * (z_main + z_lay)), mat_name="machined_steel",
                                  col=col, parent=root_parent, slices=1))

    # 3 штока и бронзовые вилки переключения + внешняя кулиса к рычагу в салоне!
    for x_rod, z_rod, ys, ftag in [(-0.062, z_main + 0.018, 0.960, "1_2"),
                                   (-0.062, z_main - 0.012, 0.830, "3_4"),
                                   (-0.046, z_main + 0.042, 0.688, "5_6")]:
        objs.append(make_cylinder(f"Shift_Rail_{ftag}", radius=0.0065, depth=0.40, segments=14,
                                  axis="Y", location=(x_rod, 0.825, z_rod),
                                  mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_box(f"Shift_Fork_{ftag}", size=(0.072, 0.012, 0.034),
                             location=(x_rod * 0.55, ys, 0.5 * (z_rod + z_main)), bevel=0.003,
                             mat_name="synchro_bronze", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Shift_Linkage_Rod",
                                       [(0.0, 0.62, 0.415), (0.0, 0.46, 0.425), (0.0, 0.28, 0.440)],
                                       radius=0.009, segments=10, samples=10, mat_name="forged_steel",
                                       col=col, parent=root_parent))

    # Выходной 3-лапый фланец КПП + резиновая эластичная муфта Guibo (Hardyscheibe BMW!)
    objs.append(make_cylinder("Gearbox_OutputFlange", radius=0.056, depth=0.022, segments=24,
                              axis="Y", location=(0.0, 0.550, z_main), bevel=0.003,
                              mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_hollow_cylinder("Driveshaft_Guibo_FlexDisc", r_outer=0.062, r_inner=0.024,
                                     depth=0.028, segments=18, axis="Y", location=(0.0, 0.524, z_main),
                                     mat_name="rubber_black", col=col, parent=root_parent))
    for kb in range(6):
        ab = 2.0 * math.pi * kb / 6.0
        objs.append(make_cylinder(f"Driveshaft_Guibo_Bolt_{kb+1}", radius=0.0055, depth=0.044, segments=6,
                                  axis="Y", location=(0.046 * math.cos(ab), 0.524, z_main + 0.046 * math.sin(ab)),
                                  mat_name="machined_steel", col=col, parent=root_parent))

    # 3. Разборный ребристый алюминиевый корпус Getrag 420G (скрывается по префиксу Gearbox_420G_!)
    objs.append(make_hollow_cylinder("Gearbox_420G_Bellhousing", r_outer=0.180, r_inner=0.162,
                                     depth=0.175, segments=30, axis="Y",
                                     location=(0.0, yf - 0.088, z_main + 0.010),
                                     mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_420G_MainCase_Upper", size=(0.240, 0.44, 0.125),
                         location=(0.0, 0.855, z_main + 0.032), bevel=0.026, bevel_segs=3,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_420G_MainCase_Lower", size=(0.240, 0.44, 0.118),
                         location=(0.0, 0.855, z_main - 0.105), bevel=0.026, bevel_segs=3,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    for kr in range(5):
        objs.append(make_box(f"Gearbox_420G_CastRib_{kr+1}", size=(0.008, 0.38, 0.012),
                             location=(-0.072 + kr * 0.036, 0.855, z_main - 0.166), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_420G_RearTailHousing", size=(0.175, 0.115, 0.165),
                         location=(0.0, 0.600, z_main - 0.015), bevel=0.022,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    # Траверса крепления КПП Getrag 420G к днищу/лонжеронам кузова (0 mm BVH!)
    objs.append(make_box("Gearbox_420G_Crossmember", size=(0.56, 0.068, 0.032),
                         location=(0.0, 0.635, 0.215), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    for sx in [-0.075, 0.075]:
        objs.append(make_cylinder(f"Gearbox_420G_RubberMount_{'L' if sx<0 else 'R'}", radius=0.028, depth=0.056,
                                  segments=16, axis="Z", location=(sx, 0.635, 0.245),
                                  mat_name="rubber_black", col=col, parent=root_parent))
    for sx in [-0.26, 0.26]:
        objs.append(make_box(f"Gearbox_420G_CrossBracket_{'L' if sx<0 else 'R'}", size=(0.045, 0.072, 0.036),
                             location=(sx, 0.635, 0.214), bevel=0.005,
                             mat_name="chassis_black", col=col, parent=root_parent))

    return objs


def _build_rwd_driveshaft_and_rear_differential(col, root_parent):
    """
    КАРДАННЫЙ ВАЛ RWD С ПОДВЕСНЫМ ПОДШИПНИКОМ + ЗАДНИЙ РЕДУКТОР BMW 210K НА ЗАДНЕЙ ОСИ (Y = -1.465)!
    """
    objs = []
    z_sh = S.Z_CRANK        # 0.345 м
    ym_c = S.Y_DRIVESHAFT_MID  # -0.350 м
    yd = S.Y_DIFF_CENTER    # -1.465 м
    zd = S.Z_DIFF_CENTER    # 0.344 м

    # 1. ДВУХСЕКЦИОННЫЙ СТАЛЬНОЙ КАРДАННЫЙ ВАЛ В ЦЕНТРАЛЬНОМ ТОННЕЛЕ (Y = +0.515 -> -1.245!)
    objs.append(make_cylinder("Driveshaft_FrontTube", radius=0.032, depth=0.84, segments=22,
                              axis="Y", location=(0.0, 0.095, z_sh),
                              mat_name="chassis_black", col=col, parent=root_parent))
    objs.append(make_cylinder("Driveshaft_RearTube", radius=0.032, depth=0.88, segments=22,
                              axis="Y", location=(0.0, -0.815, 0.5 * (z_sh + zd)),
                              mat_name="chassis_black", col=col, parent=root_parent))

    # ПОДВЕСНОЙ ПОДШИПНИК КАРДАННОГО ВАЛА + КРЕСТОВИНА + КРОНШТЕЙН К ТОННЕЛЮ (0 mm BVH!)
    objs.append(make_hollow_cylinder("Driveshaft_CenterSupport_Bearing", r_outer=0.056, r_inner=0.032,
                                     depth=0.042, segments=24, axis="Y", location=(0.0, ym_c, z_sh),
                                     mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Driveshaft_CenterSupport_Carrier", size=(0.245, 0.048, 0.022),
                         location=(0.0, ym_c, z_sh + 0.046), bevel=0.005,
                         mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Driveshaft_Center_UJoint", radius=0.038, depth=0.052, segments=16,
                              axis="Y", location=(0.0, ym_c - 0.042, z_sh),
                              mat_name="forged_steel", col=col, parent=root_parent))
    # Задний фланец ШРУСа кардана на входе редуктора
    objs.append(make_cylinder("Driveshaft_Rear_CVJoint", radius=0.048, depth=0.056, segments=22,
                              axis="Y", location=(0.0, yd + 0.205, zd), bevel=0.004,
                              mat_name="forged_steel", col=col, parent=root_parent))

    # 2. ЗАДНИЙ ДИФФЕРЕНЦИАЛ / РЕДУКТОР BMW 210K (на задней оси Y = -1.465, Z = 0.344!)
    # Входная горловина ведущей шестерни + литой чугунный корпус + оребрённая алюминиевая задняя крышка BMW!
    objs.append(make_cylinder("RearDiff_PinionSnout", radius=0.054, depth=0.145, segments=22,
                              axis="Y", location=(0.0, yd + 0.135, zd), bevel=0.006,
                              mat_name="cast_iron_block", col=col, parent=root_parent))
    objs.append(make_box("RearDiff_MainHousing", size=(0.235, 0.225, 0.205),
                         location=(0.0, yd, zd), bevel=0.036, bevel_segs=3,
                         mat_name="cast_iron_block", col=col, parent=root_parent))
    objs.append(make_box("RearDiff_FinnedAluCover", size=(0.215, 0.048, 0.195),
                         location=(0.0, yd - 0.125, zd), bevel=0.014,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    # 7 литых охлаждающих рёбер на задней крышке редуктора BMW V8!
    for kf in range(7):
        objs.append(make_box(f"RearDiff_CoolingFin_{kf+1}", size=(0.008, 0.022, 0.165),
                             location=(-0.072 + kf * 0.024, yd - 0.152, zd), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    # Внутренние шестерни главной пары и сателлиты дифференциала (для полноты сборки!)
    objs.append(make_bevel_gear("RearDiff_CrownWheel", teeth=37, r_outer=0.088, r_inner=0.056,
                                height=0.024, bore=0.046, axis="X", location=(-0.045, yd, zd),
                                mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_bevel_gear("RearDiff_PinionGear", teeth=13, r_outer=0.028, r_inner=0.018,
                                height=0.028, bore=0.012, axis="Y", location=(0.0, yd + 0.068, zd),
                                mat_name="machined_steel", col=col, parent=root_parent))
    # Выходные фланцы Ø108 мм слева и справа (стыкуются вплотную с внутренними ШРУСами задних полуосей ±0.162!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"RearDiff_OutputStubShaft_{tag}", radius=0.018, depth=0.095, segments=18,
                                  axis="X", location=(side * 0.112, yd, zd),
                                  mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"RearDiff_OutputFlange_{tag}", radius=0.054, depth=0.022, segments=24,
                                  axis="X", location=(side * 0.145, yd, zd), bevel=0.003,
                                  mat_name="forged_steel", col=col, parent=root_parent))

    return objs


def build_drivetrain_and_gearbox(root_parent):
    """Собирает сцепление V8, 6-МКПП Getrag 420G, карданный вал RWD и задний дифференциал 210K."""
    col_gb = get_or_create_collection("08_Drivetrain_Getrag420G_RWD")
    _, cl_piv = _build_v8_dmf_and_clutch(col_gb, root_parent)
    _build_getrag_420g_rwd_gearbox(col_gb, root_parent)
    _build_rwd_driveshaft_and_rear_differential(col_gb, root_parent)
    return cl_piv
