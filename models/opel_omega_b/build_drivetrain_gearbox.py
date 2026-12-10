# -*- coding: utf-8 -*-
"""
КЛАССИЧЕСКАЯ ЗАДНЕПРИВОДНАЯ (RWD) ТРАНСМИССИЯ OPEL OMEGA B (GM V-PLATFORM):
1. Двухмассовый маховик LuK Ø240 мм + сцепление 2.5 V6 (ведомый диск, корзина с 18 лепестками,
   концентрический выжимной подшипник CSC);
2. Продольная 5-ступенчатая МКПП Getrag R25/R28 (RWD, Y = 1.185 .. 0.540) со всеми потрохами:
   - первичный вал, промежуточный вал (layshaft), главный выходной вал на подшипниках;
   - пара постоянного зацепления + 5 пар косозубых шестерён (1-5) + паразитная шестерня ЗХ;
   - 3 полных синхронизатора с бронзовыми кольцами + 3 штока и бронзовые вилки переключения + кулиса;
   - эластичная резиновая муфта кардана (Hardyscheibe / Guibo) на заднем фланце!
   - разборный ребристый алюминиевый корпус (Gearbox_R25_R28_*, скрывается на разрезе 16_gearbox_cutaway!);
3. Двухсекционный КАРДАННЫЙ ВАЛ (Y = +0.50 -> -1.16) в центральном тоннеле с ПОДВЕСНЫМ ПОДШИПНИКОМ и крестовиной;
4. ЗАДНИЙ ДИФФЕРЕНЦИАЛ (редуктор Opel Omega B) строго на задней оси (Y = -1.365, Z = 0.327) с
   чугунным корпусом, оребрённой задней крышкой, главной парой и фланцами к задним полуосям со ШРУСами!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_tube_along_points, make_helical_gear, make_bevel_gear,
)


def _build_v6_dmf_and_clutch(col, root_parent):
    """Двухмассовый маховик Ø240 мм и сцепление V6 X25XE + выжимной механизм."""
    objs = []
    zc = S.Z_CRANK           # 0.340 м
    yf = S.Y_FLYWHEEL_FACE   # +1.185 м

    cl_piv = make_empty("Clutch_DMF_Pivot", location=(0.0, yf - 0.036, zc),
                        col=col, parent=root_parent, size=0.08)
    pv = Vector(cl_piv.location)

    # 1. Первичная масса DMF + зубчатый венец стартера
    objs.append(make_cylinder("DMF_Primary_Mass", radius=0.132, depth=0.020, segments=40,
                              axis="Y", location=Vector((0.0, yf - 0.014, zc)) - pv, bevel=0.003,
                              mat_name="forged_steel", col=col, parent=cl_piv))
    objs.append(make_helical_gear("DMF_Starter_RingGear", teeth=74, pitch_radius=0.138, width=0.013,
                                  bore_radius=0.128, helix_deg=0.0, axis="Y",
                                  location=Vector((0.0, yf - 0.012, zc)) - pv,
                                  mat_name="machined_steel", col=col, parent=cl_piv, slices=1))
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0
        objs.append(make_cylinder(f"DMF_CrankBolt_{k+1}", radius=0.0055, depth=0.016, segments=6,
                                  axis="Y", location=Vector((0.034 * math.cos(a), yf - 0.024, zc + 0.034 * math.sin(a))) - pv,
                                  mat_name="machined_steel", col=col, parent=cl_piv))

    # 2. Внутренние дуговые демпферные пружины DMF
    for s_idx, (a0, a1) in enumerate([(0.25, 2.85), (3.40, 6.00)]):
        arc_pts = []
        n_arc = 28
        for i in range(n_arc):
            t = i / (n_arc - 1)
            ang = a0 + (a1 - a0) * t
            coil_a = t * 14.0 * 2.0 * math.pi
            r_c = 0.098 + 0.0075 * math.cos(coil_a)
            y_c = (yf - 0.028) + 0.0065 * math.sin(coil_a)
            arc_pts.append(Vector((r_c * math.cos(ang), y_c, zc + r_c * math.sin(ang))) - pv)
        objs.append(make_tube_along_points(f"DMF_Internal_ArcSpring_{s_idx+1}", arc_pts,
                                           radius=0.0042, segments=8, samples=n_arc * 2,
                                           mat_name="machined_steel", col=col, parent=cl_piv))

    # 3. Вторичная масса + ведомый диск Ø240 мм + корзина с 18 лепестками!
    objs.append(make_hollow_cylinder("DMF_Secondary_FrictionMass", r_outer=0.125, r_inner=0.048,
                                     depth=0.014, segments=36, axis="Y",
                                     location=Vector((0.0, yf - 0.040, zc)) - pv,
                                     mat_name="machined_steel", col=col, parent=cl_piv))
    y_disc = yf - 0.052
    objs.append(make_hollow_cylinder("Clutch_FrictionDisc_Lining", r_outer=0.122, r_inner=0.075,
                                     depth=0.009, segments=36, axis="Y",
                                     location=Vector((0.0, y_disc, zc)) - pv,
                                     mat_name="friction_pad", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_FrictionDisc_Web", r_outer=0.082, r_inner=0.020,
                                     depth=0.004, segments=28, axis="Y",
                                     location=Vector((0.0, y_disc, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_Disc_SplinedHub", r_outer=0.022, r_inner=0.013,
                                     depth=0.032, segments=24, axis="Y",
                                     location=Vector((0.0, y_disc - 0.004, zc)) - pv,
                                     mat_name="machined_steel", col=col, parent=cl_piv))

    y_pp = yf - 0.068
    objs.append(make_hollow_cylinder("Clutch_PressurePlate_Ring", r_outer=0.123, r_inner=0.074,
                                     depth=0.016, segments=36, axis="Y",
                                     location=Vector((0.0, y_pp + 0.005, zc)) - pv,
                                     mat_name="cast_iron_block", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_Cover_Housing", r_outer=0.130, r_inner=0.082,
                                     depth=0.034, segments=36, axis="Y",
                                     location=Vector((0.0, y_pp - 0.008, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=cl_piv))
    for k in range(18):
        a = 2.0 * math.pi * k / 18.0
        objs.append(make_box(f"Clutch_Diaphragm_Finger_{k+1}", size=(0.056, 0.004, 0.011),
                             location=Vector((0.056 * math.cos(a), y_pp - 0.024, zc + 0.056 * math.sin(a))) - pv,
                             rotation=(0.0, -a, 0.22), bevel=0.001,
                             mat_name="machined_steel", col=col, parent=cl_piv))

    # Концентрический гидравлический выжимной цилиндр Opel R25/R28 (CSC) + подвод трубки!
    y_rel = yf - 0.114
    objs.append(make_hollow_cylinder("Clutch_CSC_ReleaseBearing", r_outer=0.038, r_inner=0.020,
                                     depth=0.030, segments=24, axis="Y",
                                     location=(0.0, y_rel, zc), mat_name="machined_steel",
                                     col=col, parent=root_parent))
    objs.append(make_hollow_cylinder("Clutch_CSC_CylinderBody", r_outer=0.044, r_inner=0.022,
                                     depth=0.038, segments=24, axis="Y",
                                     location=(0.0, y_rel - 0.028, zc), mat_name="cast_aluminum",
                                     col=col, parent=root_parent))
    objs.append(make_tube_along_points("Clutch_CSC_HydLine",
                                       [(-0.036, y_rel - 0.030, zc), (-0.115, y_rel - 0.025, zc + 0.025),
                                        (-0.165, y_rel - 0.015, zc + 0.055)],
                                       radius=0.006, segments=8, samples=10, mat_name="copper",
                                       col=col, parent=root_parent))

    return objs, cl_piv


def _build_getrag_r25_r28_5spd_rwd_gearbox(col, root_parent):
    """
    ПРОДОЛЬНАЯ 5-СТУПЕНЧАТАЯ МКПП GETRAG R25/R28 (OPEL OMEGA B 2.5 V6, RWD, Y = 1.185 .. 0.540):
    - Соосные первичный и главный выходной валы (Z = 0.340) + промежуточный вал (layshaft, Z = 0.260);
    - Пара постоянного зацепления + 5 пар косозубых шестерён (1-5 передачи) + паразитная ЗХ + 3 бронзовых синхронизатора;
    - 3 штока и бронзовые вилки переключения + внешняя тяга кулисы к рычагу в салоне;
    - Эластичная муфта кардана (Hardyscheibe / Guibo) на заднем фланце;
    - Ребристый алюминиевый корпус (Gearbox_R25_R28_*, скрывается на разрезе 16_gearbox_cutaway!).
    """
    objs = []
    z_main = S.Z_CRANK   # 0.340 м
    cd = 0.080           # 80 мм межосевое расстояние Getrag R25/R28!
    z_lay = z_main - cd  # 0.260 м
    yf = S.Y_FLYWHEEL_FACE  # +1.185 м

    # 1. Валы (первичный Y=1.15..0.99, главный выходной Y=0.98..0.52, промежуточный Y=1.02..0.58)
    objs.append(make_cylinder("Gearbox_InputShaft", radius=0.0145, depth=0.170, segments=22,
                              axis="Y", location=(0.0, 1.070, z_main),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_MainOutputShaft", radius=0.0155, depth=0.480, segments=22,
                              axis="Y", location=(0.0, 0.755, z_main),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_CounterLayshaft", radius=0.0155, depth=0.440, segments=22,
                              axis="Y", location=(0.0, 0.805, z_lay),
                              mat_name="machined_steel", col=col, parent=root_parent))
    for y_brg, btag in [(1.020, "Front"), (0.805, "Mid"), (0.590, "Rear")]:
        for z_sh, stag in [(z_main, "Main"), (z_lay, "Lay")]:
            objs.append(make_hollow_cylinder(f"Gearbox_Bearing_{stag}_{btag}", r_outer=0.031,
                                             r_inner=0.0155, depth=0.018, segments=24, axis="Y",
                                             location=(0.0, y_brg, z_sh),
                                             mat_name="forged_steel", col=col, parent=root_parent))

    # 2. Пара постоянного зацепления (Drive) + 5 пар косозубых шестерён R25/R28 (сумма радиусов = 0.080!)
    gears_spec = [
        ("InputDrive", 0.990, 0.032, 0.048, 24, 36, 0.020),
        ("1st",        0.935, 0.057, 0.023, 41, 17, 0.021),
        ("2nd",        0.870, 0.050, 0.030, 36, 22, 0.020),
        ("3rd",        0.790, 0.043, 0.037, 31, 27, 0.020),
        ("4th",        0.715, 0.037, 0.043, 27, 31, 0.019),
        ("5th",        0.640, 0.029, 0.051, 22, 38, 0.019),
    ]
    for gtag, yg, r_m, r_l, t_m, t_l, gw in gears_spec:
        objs.append(make_helical_gear(f"Gear_{gtag}_Main", teeth=t_m, pitch_radius=r_m,
                                      width=gw, bore_radius=0.0155, helix_deg=22.0, axis="Y",
                                      location=(0.0, yg, z_main), mat_name="machined_steel",
                                      col=col, parent=root_parent))
        objs.append(make_helical_gear(f"Gear_{gtag}_Lay", teeth=t_l, pitch_radius=r_l,
                                      width=gw, bore_radius=0.0155, helix_deg=-22.0, axis="Y",
                                      location=(0.0, yg, z_lay), mat_name="machined_steel",
                                      col=col, parent=root_parent))

    # 3 полных синхронизатора с золотисто-бронзовыми блокирующими кольцами (1-2, 3-4, 5-R)!
    for stag, ys, zs, rs in [("1_2", 0.902, z_main, 0.038), ("3_4", 0.752, z_main, 0.036), ("5_R", 0.674, z_main, 0.034)]:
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
    objs.append(make_cylinder("Gear_Reverse_IdlerShaft", radius=0.0085, depth=0.072, segments=16,
                              axis="Y", location=(0.058, 0.902, 0.5 * (z_main + z_lay)),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_helical_gear("Gear_Reverse_Idler", teeth=18, pitch_radius=0.024, width=0.018,
                                  bore_radius=0.0085, helix_deg=0.0, axis="Y",
                                  location=(0.058, 0.902, 0.5 * (z_main + z_lay)), mat_name="machined_steel",
                                  col=col, parent=root_parent, slices=1))

    # 3 штока и бронзовые вилки переключения + внешняя кулиса к рычагу в салоне!
    for x_rod, z_rod, ys, ftag in [(-0.058, z_main + 0.018, 0.902, "1_2"),
                                   (-0.058, z_main - 0.012, 0.752, "3_4"),
                                   (-0.044, z_main + 0.040, 0.674, "5_R")]:
        objs.append(make_cylinder(f"Shift_Rail_{ftag}", radius=0.0062, depth=0.36, segments=14,
                                  axis="Y", location=(x_rod, 0.790, z_rod),
                                  mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_box(f"Shift_Fork_{ftag}", size=(0.068, 0.012, 0.032),
                             location=(x_rod * 0.55, ys, 0.5 * (z_rod + z_main)), bevel=0.003,
                             mat_name="synchro_bronze", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Shift_Linkage_Rod",
                                       [(0.0, 0.60, 0.405), (0.0, 0.42, 0.418), (0.0, 0.25, 0.435)],
                                       radius=0.009, segments=10, samples=10, mat_name="forged_steel",
                                       col=col, parent=root_parent))

    # Выходной 3-лапый фланец КПП + резиновая эластичная муфта Guibo (Hardyscheibe!)
    objs.append(make_cylinder("Gearbox_OutputFlange", radius=0.054, depth=0.022, segments=24,
                              axis="Y", location=(0.0, 0.530, z_main), bevel=0.003,
                              mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_hollow_cylinder("Driveshaft_Guibo_FlexDisc", r_outer=0.060, r_inner=0.022,
                                     depth=0.028, segments=18, axis="Y", location=(0.0, 0.504, z_main),
                                     mat_name="rubber_black", col=col, parent=root_parent))
    for kb in range(6):
        ab = 2.0 * math.pi * kb / 6.0
        objs.append(make_cylinder(f"Driveshaft_Guibo_Bolt_{kb+1}", radius=0.0052, depth=0.044, segments=6,
                                  axis="Y", location=(0.044 * math.cos(ab), 0.504, z_main + 0.044 * math.sin(ab)),
                                  mat_name="machined_steel", col=col, parent=root_parent))

    # 3. Разборный ребристый алюминиевый корпус Getrag R25/R28 (скрывается по префиксу Gearbox_R25_R28_!)
    objs.append(make_hollow_cylinder("Gearbox_R25_R28_Bellhousing", r_outer=0.168, r_inner=0.150,
                                     depth=0.172, segments=30, axis="Y",
                                     location=(0.0, yf - 0.086, z_main + 0.010),
                                     mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_R25_R28_MainCase_Upper", size=(0.228, 0.41, 0.120),
                         location=(0.0, 0.815, z_main + 0.030), bevel=0.024, bevel_segs=3,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_R25_R28_MainCase_Lower", size=(0.228, 0.41, 0.114),
                         location=(0.0, 0.815, z_main - 0.100), bevel=0.024, bevel_segs=3,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    for kr in range(5):
        objs.append(make_box(f"Gearbox_R25_R28_CastRib_{kr+1}", size=(0.008, 0.35, 0.012),
                             location=(-0.068 + kr * 0.034, 0.815, z_main - 0.158), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_R25_R28_RearTailHousing", size=(0.168, 0.110, 0.158),
                         location=(0.0, 0.580, z_main - 0.015), bevel=0.020,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    # Траверса крепления 5-МКПП к днищу/лонжеронам (0 mm BVH!)
    objs.append(make_box("Gearbox_R25_R28_Crossmember", size=(0.54, 0.066, 0.030),
                         location=(0.0, 0.615, 0.214), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=root_parent))
    for sx in [-0.070, 0.070]:
        objs.append(make_cylinder(f"Gearbox_R25_R28_RubberMount_{'L' if sx<0 else 'R'}", radius=0.026, depth=0.056,
                                  segments=16, axis="Z", location=(sx, 0.615, 0.244),
                                  mat_name="rubber_black", col=col, parent=root_parent))
    for sx in [-0.25, 0.25]:
        objs.append(make_box(f"Gearbox_R25_R28_CrossBracket_{'L' if sx<0 else 'R'}", size=(0.044, 0.070, 0.036),
                             location=(sx, 0.615, 0.212), bevel=0.005,
                             mat_name="chassis_black", col=col, parent=root_parent))

    return objs


def _build_rwd_driveshaft_and_rear_differential(col, root_parent):
    """
    2-СЕКЦИОННЫЙ КАРДАННЫЙ ВАЛ RWD С ПОДВЕСНЫМ ПОДШИПНИКОМ + ЗАДНИЙ РЕДУКТОР OPEL OMEGA B (Y = -1.365)!
    """
    objs = []
    z_sh = S.Z_CRANK           # 0.340 м
    ym_c = S.Y_DRIVESHAFT_MID  # -0.320 м
    yd = S.Y_DIFF_CENTER       # -1.365 м
    zd = S.Z_DIFF_CENTER       # 0.327 м

    # 1. ДВУХСЕКЦИОННЫЙ СТАЛЬНОЙ КАРДАННЫЙ ВАЛ В ЦЕНТРАЛЬНОМ ТОННЕЛЕ (Y = +0.495 -> -1.160!)
    objs.append(make_cylinder("Driveshaft_FrontTube", radius=0.031, depth=0.81, segments=22,
                              axis="Y", location=(0.0, 0.095, z_sh),
                              mat_name="chassis_black", col=col, parent=root_parent))
    objs.append(make_cylinder("Driveshaft_RearTube", radius=0.031, depth=0.84, segments=22,
                              axis="Y", location=(0.0, -0.760, 0.5 * (z_sh + zd)),
                              mat_name="chassis_black", col=col, parent=root_parent))

    # Подвесной подшипник карданного вала с кронштейном к тоннелю кузова + центральная крестовина!
    objs.append(make_hollow_cylinder("Driveshaft_CenterSupport_Bearing", r_outer=0.054, r_inner=0.031,
                                     depth=0.040, segments=24, axis="Y", location=(0.0, ym_c, z_sh),
                                     mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Driveshaft_CenterSupport_Carrier", size=(0.240, 0.046, 0.022),
                         location=(0.0, ym_c, z_sh + 0.044), bevel=0.005,
                         mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Driveshaft_Center_UJoint", radius=0.036, depth=0.050, segments=16,
                              axis="Y", location=(0.0, ym_c - 0.040, z_sh),
                              mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Driveshaft_Rear_CVJoint", radius=0.046, depth=0.054, segments=22,
                              axis="Y", location=(0.0, yd + 0.195, zd), bevel=0.004,
                              mat_name="forged_steel", col=col, parent=root_parent))

    # 2. ЗАДНИЙ ДИФФЕРЕНЦИАЛ / РЕДУКТОР OPEL OMEGA B (на задней оси Y = -1.365, Z = 0.327!)
    objs.append(make_cylinder("RearDiff_PinionSnout", radius=0.052, depth=0.140, segments=22,
                              axis="Y", location=(0.0, yd + 0.130, zd), bevel=0.006,
                              mat_name="cast_iron_block", col=col, parent=root_parent))
    objs.append(make_box("RearDiff_MainHousing", size=(0.228, 0.215, 0.198),
                         location=(0.0, yd, zd), bevel=0.034, bevel_segs=3,
                         mat_name="cast_iron_block", col=col, parent=root_parent))
    objs.append(make_box("RearDiff_FinnedAluCover", size=(0.208, 0.046, 0.188),
                         location=(0.0, yd - 0.120, zd), bevel=0.014,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    for kf in range(7):
        objs.append(make_box(f"RearDiff_CoolingFin_{kf+1}", size=(0.008, 0.020, 0.158),
                             location=(-0.072 + kf * 0.024, yd - 0.146, zd), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_bevel_gear("RearDiff_CrownWheel", teeth=37, r_outer=0.084, r_inner=0.054,
                                height=0.024, bore=0.044, axis="X", location=(-0.042, yd, zd),
                                mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_bevel_gear("RearDiff_PinionGear", teeth=13, r_outer=0.027, r_inner=0.017,
                                height=0.026, bore=0.012, axis="Y", location=(0.0, yd + 0.066, zd),
                                mat_name="machined_steel", col=col, parent=root_parent))
    # Выходные фланцы Ø104 мм слева и справа (стыкуются с внутренними ШРУСами задних полуосей на ±0.156!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"RearDiff_OutputStubShaft_{tag}", radius=0.017, depth=0.092, segments=18,
                                  axis="X", location=(side * 0.108, yd, zd),
                                  mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"RearDiff_OutputFlange_{tag}", radius=0.052, depth=0.022, segments=24,
                                  axis="X", location=(side * 0.140, yd, zd), bevel=0.003,
                                  mat_name="forged_steel", col=col, parent=root_parent))

    return objs


def build_drivetrain_and_gearbox(root_parent):
    """Собирает сцепление V6, 5-МКПП Getrag R25/R28, 2-секционный карданный вал RWD и задний редуктор."""
    col_gb = get_or_create_collection("08_Drivetrain_GetragR25R28_RWD")
    _, cl_piv = _build_v6_dmf_and_clutch(col_gb, root_parent)
    _build_getrag_r25_r28_5spd_rwd_gearbox(col_gb, root_parent)
    _build_rwd_driveshaft_and_rear_differential(col_gb, root_parent)
    return cl_piv
