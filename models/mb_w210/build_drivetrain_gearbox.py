# -*- coding: utf-8 -*-
"""
НАСТОЯЩАЯ ЗАДНЕПРИВОДНАЯ ТРАНСМИССИЯ (RWD) MERCEDES-BENZ E 270 CDI (W210 Mopf):
1. Двухмассовый маховик LuK/Sachs Ø240 мм (с внутренними дуговыми пружинами) + ведомый диск
   + корзина с 18 лепестками + выжимной подшипник и гидравлический рабочий цилиндр;
2. Продольная 6-ступенчатая МКПП Mercedes-Benz 716.6 (NSG 370) сразу за 5-цил. OM 612 (Y = 1.190 .. 0.455):
   - разборный алюминиевый оребрённый корпус (колокол + основной картер + задняя крышка — для разреза!);
   - первичный вал, промежуточный (контр-) вал и соосный выходной вал на подшипниках;
   - 6 пар косозубых шестерён + задний ход, 3 синхронизатора с бронзовыми кольцами, 3 штока/вилки и кулиса;
   - задний трёхлучевой фланец КПП;
3. ДВУХСЕКЦИОННЫЙ КАРДАННЫЙ ВАЛ В ЦЕНТРАЛЬНОМ ТОННЕЛЕ (Y = 0.440 .. -1.215):
   - передняя резино-металлическая эластичная муфта Hardyscheibe;
   - передняя труба кардана -> ЦЕНТРАЛЬНЫЙ ПОДВЕСНОЙ ПОДШИПНИК на кронштейне к тоннелю (Y = -0.355) ->
     шлицевой шарнир и крестовина -> задняя труба кардана -> задняя эластичная муфта Hardyscheibe;
4. ЗАДНИЙ ДИФФЕРЕНЦИАЛ / РЕДУКТОР MERCEDES W210 (ровно на задней оси Y = -1.4165, Z = 0.314!):
   - чугунный оребрённый корпус + алюминиевая задняя крышка с рёбрами охлаждения;
   - входной фланец хвостовика + левый и правый выходные фланцы;
   - ДВЕ ЗАДНИЕ ПРИВОДНЫЕ ПОЛУОСИ со внутренними и наружными ШРУСами и пыльниками к задним ступицам!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_tube_along_points, make_helical_gear,
)


def _build_dmf_and_clutch_w210(col, root_parent):
    """Двухмассовый маховик DMF Ø240 мм, ведомый диск, корзина с 18 лепестками, выжимной."""
    objs = []
    zc = S.Z_CRANK           # 0.348 м
    yf = S.Y_FLYWHEEL_FACE   # +1.190 м

    cl_piv = make_empty("Clutch_DMF_Pivot", location=(0.0, yf - 0.035, zc),
                        col=col, parent=root_parent, size=0.07)
    pv = Vector(cl_piv.location)

    # 1. Первичная масса DMF + зубчатый венец стартера + 6 болтов КВ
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
                                  axis="Y", location=Vector((0.032 * math.cos(a), yf - 0.024, zc + 0.032 * math.sin(a))) - pv,
                                  mat_name="machined_steel", col=col, parent=cl_piv))

    # 2. Внутренние дуговые демпферные пружины DMF
    for s_idx, (a0, a1) in enumerate([(0.25, 2.85), (3.40, 6.00)]):
        arc_pts = []
        n_arc = 28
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

    # 3. Вторичная масса + ведомый диск сцепления + корзина с 18 лепестками!
    objs.append(make_hollow_cylinder("DMF_Secondary_FrictionMass", r_outer=0.125, r_inner=0.048,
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
    objs.append(make_hollow_cylinder("Clutch_Disc_SplinedHub", r_outer=0.024, r_inner=0.013,
                                     depth=0.030, segments=24, axis="Y",
                                     location=Vector((0.0, y_disc - 0.004, zc)) - pv,
                                     mat_name="machined_steel", col=col, parent=cl_piv))

    y_pp = yf - 0.068
    objs.append(make_hollow_cylinder("Clutch_PressurePlate_Ring", r_outer=0.122, r_inner=0.072,
                                     depth=0.016, segments=36, axis="Y",
                                     location=Vector((0.0, y_pp + 0.005, zc)) - pv,
                                     mat_name="cast_iron_block", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_Cover_Housing", r_outer=0.129, r_inner=0.082,
                                     depth=0.034, segments=36, axis="Y",
                                     location=Vector((0.0, y_pp - 0.008, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=cl_piv))
    for k in range(18):
        a = 2.0 * math.pi * k / 18.0
        ca, sa = math.cos(a), math.sin(a)
        objs.append(make_box(f"Clutch_Diaphragm_Finger_{k+1}", size=(0.056, 0.004, 0.012),
                             location=Vector((0.056 * ca, y_pp - 0.024, zc + 0.056 * sa)) - pv,
                             rotation=(0.0, -a, 0.22), bevel=0.001,
                             mat_name="machined_steel", col=col, parent=cl_piv))

    # 4. Концентрический гидравлический выжимной подшипник (CSC Mercedes 716.6!)
    y_rel = yf - 0.112
    objs.append(make_hollow_cylinder("Clutch_CSC_ReleaseBearing", r_outer=0.038, r_inner=0.020,
                                     depth=0.028, segments=24, axis="Y",
                                     location=(0.0, y_rel, zc), mat_name="machined_steel",
                                     col=col, parent=root_parent))
    objs.append(make_hollow_cylinder("Clutch_CSC_SlaveBody", r_outer=0.044, r_inner=0.022,
                                     depth=0.042, segments=24, axis="Y",
                                     location=(0.0, y_rel - 0.032, zc), mat_name="cast_aluminum",
                                     col=col, parent=root_parent))
    return objs, cl_piv


def _build_gearbox_716_6_rwd(col, root_parent):
    """
    ПРОДОЛЬНАЯ 6-СТУПЕНЧАТАЯ МКПП MERCEDES-BENZ 716.6 (NSG 370, RWD, Y = 1.190 .. 0.455):
    - Первичный вал + соосный выходной вал (Z = 0.348) и нижний промежуточный вал (Z = 0.270);
    - 6 пар косозубых шестерён + задний ход, 3 синхронизатора с бронзовыми кольцами, 3 вилки на штоках;
    - Разборный литой алюминиевый оребрённый корпус (колокол + картер + хвостовик — скрывается для разреза!);
    - Поперечина-траверса опоры КПП с резиновой подушкой к лонжеронам кузова!
    """
    objs = []
    z_main = S.Z_CRANK       # 0.348 м — ось первичного и выходного валов (соосна коленвалу!)
    cd = 0.078               # 78 мм — межосевое расстояние валов 716.6
    z_cnt = z_main - cd      # 0.270 м — ось нижнего промежуточного вала!

    # 1. Валы и подшипники (классическая 3-вальная схема RWD КПП: Input + Output соосны сверху, Counter снизу!)
    objs.append(make_cylinder("Gearbox716_InputShaft", radius=0.015, depth=0.22, segments=22,
                              axis="Y", location=(0.0, 1.050, z_main),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox716_OutputMainShaft", radius=0.016, depth=0.49, segments=22,
                              axis="Y", location=(0.0, 0.700, z_main),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox716_CounterShaft", radius=0.015, depth=0.48, segments=22,
                              axis="Y", location=(0.0, 0.775, z_cnt),
                              mat_name="machined_steel", col=col, parent=root_parent))
    for y_brg, btag in [(0.995, "Front"), (0.765, "Mid"), (0.540, "Rear")]:
        for z_sh, stag in [(z_main, "Main"), (z_cnt, "Counter")]:
            objs.append(make_hollow_cylinder(f"Gearbox716_Bearing_{stag}_{btag}", r_outer=0.030,
                                             r_inner=0.016, depth=0.018, segments=24, axis="Y",
                                             location=(0.0, y_brg, z_sh),
                                             mat_name="forged_steel", col=col, parent=root_parent))

    # 2. ШЕСТЬ ПАР КОСОЗУБЫХ ШЕСТЕРЁН (постоянный привод + 1..6 передачи) + 3 СИНХРОНИЗАТОРА!
    gears_spec = [
        ("ConstDrive", 0.960, 0.030, 0.048, 22, 36, 0.020),
        ("3rd",        0.895, 0.038, 0.040, 29, 30, 0.018),
        ("2nd",        0.830, 0.045, 0.033, 34, 25, 0.018),
        ("1st",        0.745, 0.053, 0.025, 40, 19, 0.020),
        ("5th",        0.665, 0.032, 0.046, 24, 35, 0.017),
        ("6th",        0.595, 0.027, 0.051, 20, 39, 0.017),
    ]
    for gtag, yg, r_m, r_c, t_m, t_c, gw in gears_spec:
        objs.append(make_helical_gear(f"Gear716_{gtag}_Main", teeth=t_m, pitch_radius=r_m,
                                      width=gw, bore_radius=0.015, helix_deg=22.0, axis="Y",
                                      location=(0.0, yg, z_main), mat_name="machined_steel",
                                      col=col, parent=root_parent))
        objs.append(make_helical_gear(f"Gear716_{gtag}_Counter", teeth=t_c, pitch_radius=r_c,
                                      width=gw, bore_radius=0.015, helix_deg=-22.0, axis="Y",
                                      location=(0.0, yg, z_cnt), mat_name="machined_steel",
                                      col=col, parent=root_parent))

    for stag, ys, zs, rs in [("3_4", 0.928, z_main, 0.036), ("1_2", 0.788, z_main, 0.038), ("5_6", 0.630, z_main, 0.035)]:
        objs.append(make_hollow_cylinder(f"Synchro716_{stag}_Sleeve", r_outer=rs, r_inner=rs - 0.008,
                                         depth=0.022, segments=28, axis="Y", location=(0.0, ys, zs),
                                         mat_name="forged_steel", col=col, parent=root_parent))
        for dy_b, bside in [(-0.013, "R"), (0.013, "F")]:
            objs.append(make_hollow_cylinder(f"Synchro716_{stag}_BronzeRing_{bside}",
                                             r_outer=rs - 0.002, r_inner=rs - 0.009,
                                             depth=0.006, segments=28, axis="Y",
                                             location=(0.0, ys + dy_b, zs),
                                             mat_name="synchro_bronze", col=col, parent=root_parent))

    # Паразитная шестерня заднего хода
    objs.append(make_cylinder("Gear716_Reverse_Shaft", radius=0.009, depth=0.075, segments=16,
                              axis="Y", location=(0.056, 0.705, 0.5 * (z_main + z_cnt)),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_helical_gear("Gear716_Reverse_Idler", teeth=18, pitch_radius=0.024, width=0.018,
                                  bore_radius=0.009, helix_deg=0.0, axis="Y",
                                  location=(0.056, 0.705, 0.5 * (z_main + z_cnt)), mat_name="machined_steel",
                                  col=col, parent=root_parent, slices=1))

    # 3 штока и вилки переключения + тяга к кулисе 6-МКПП в салоне!
    for (x_rod, z_rod, ys, ftag) in [(-0.058, z_main + 0.025, 0.928, "3_4"),
                                     (-0.058, z_main - 0.018, 0.788, "1_2"),
                                     (-0.042, z_main + 0.042, 0.630, "5_6")]:
        objs.append(make_cylinder(f"ShiftRail716_{ftag}", radius=0.0065, depth=0.40, segments=14,
                                  axis="Y", location=(x_rod, 0.765, z_rod),
                                  mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_box(f"ShiftFork716_{ftag}", size=(0.068, 0.012, 0.032),
                             location=(x_rod * 0.55, ys, 0.5 * (z_rod + z_main)), bevel=0.003,
                             mat_name="synchro_bronze", col=col, parent=root_parent))
    objs.append(make_tube_along_points(
        "ShiftLinkage716_Rod",
        [(-0.042, 0.54, 0.388), (-0.025, 0.38, 0.405), (0.0, 0.225, 0.430)],
        radius=0.0085, segments=10, samples=12, mat_name="forged_steel", col=col, parent=root_parent
    ))

    # 3. РАЗБОРНЫЙ АЛЮМИНИЕВЫЙ ОРЕБРЁННЫЙ КОРПУС 6-МКПП 716.6 (имена начинаются с Gearbox_716_ — скрываются в разрезе!)
    objs.append(make_cylinder("Gearbox_716_Bellhousing", radius=0.174, r_top=0.118, depth=0.225,
                              segments=28, axis="Y", location=(0.0, 1.078, z_main),
                              mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_716_MainCase", radius=0.118, r_top=0.088, depth=0.385,
                              segments=26, axis="Y", location=(0.0, 0.775, z_main - 0.025),
                              mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_716_TailHousing", radius=0.088, r_top=0.056, depth=0.145,
                              segments=22, axis="Y", location=(0.0, 0.525, z_main - 0.005),
                              mat_name="cast_aluminum", col=col, parent=root_parent))
    # Продольные рёбра жёсткости и охлаждения корпуса КПП Mercedes
    for k in range(6):
        a = math.radians(30 + k * 60)
        objs.append(make_box(f"Gearbox_716_Rib_{k+1}", size=(0.010, 0.34, 0.018),
                             location=(0.112 * math.cos(a), 0.775, (z_main - 0.025) + 0.112 * math.sin(a)),
                             rotation=(0.0, -a, 0.0), mat_name="cast_aluminum", col=col, parent=root_parent))

    # Траверса опоры КПП к лонжеронам кузова (строго под днищем Z=0.180 — 0 пробития ковролина салона!)
    objs.append(make_box("Gearbox_Mount_RubberPad", size=(0.095, 0.075, 0.088),
                         location=(0.0, 0.555, 0.234), bevel=0.008,
                         mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_Mount_Crossmember", size=(0.48, 0.068, 0.024),
                         location=(0.0, 0.555, 0.180), bevel=0.005,
                         mat_name="chassis_black", col=col, parent=root_parent))

    # 4. ЗАДНИЙ ТРЁХЛУЧЕВОЙ ФЛАНЕЦ 6-МКПП (Y = 0.455)
    objs.append(make_cylinder("Gearbox716_OutputFlange", radius=0.054, depth=0.018, segments=18,
                              axis="Y", location=(0.0, S.Y_GEARBOX_REAR, z_main),
                              mat_name="forged_steel", col=col, parent=root_parent))
    return objs


def _build_rwd_driveshaft_diff_and_halfshafts(col, root_parent):
    """
    НАСТОЯЩИЙ ЗАДНИЙ ПРИВОД (RWD) MERCEDES-BENZ W210:
    - Передняя эластичная муфта Hardyscheibe (Y=0.440) -> передняя секция кардана ->
      ПОДВЕСНОЙ ПОДШИПНИК на резиновой опоре к тоннелю (Y=-0.355) ->
      задняя секция кардана -> задняя эластичная муфта Hardyscheibe (Y=-1.215) ->
      ЗАДНИЙ РЕДУКТОР / ДИФФЕРЕНЦИАЛ на задней оси (Y=-1.4165, Z=0.314) ->
      2 ЗАДНИЕ ПОЛУОСИ со внутренними и наружными ШРУСами к задним колёсам!
    """
    objs = []
    z_f = S.Z_CRANK          # 0.348 м (выход 6-МКПП)
    z_m = 0.328              # подвесной подшипник
    z_r = S.Z_REAR_DIFF      # 0.314 м (ось заднего редуктора)

    # 1. Передняя эластичная муфта Hardyscheibe (6 болтов, фирменная деталь RWD Mercedes!)
    objs.append(make_cylinder("Driveshaft_Front_Hardyscheibe", radius=0.058, depth=0.026, segments=18,
                              axis="Y", location=(0.0, 0.438, z_f), bevel=0.004,
                              mat_name="rubber_black", col=col, parent=root_parent))
    for k in range(6):
        a = 2.0 * math.pi * k / 6.0
        objs.append(make_cylinder(f"Hardy_Front_Bolt_{k+1}", radius=0.006, depth=0.036, segments=6,
                                  axis="Y", location=(0.042 * math.cos(a), 0.438, z_f + 0.042 * math.sin(a)),
                                  mat_name="machined_steel", col=col, parent=root_parent))

    # 2. Передняя секция карданного вала (Y = +0.430 .. -0.355)
    objs.append(make_tube_along_points(
        "Driveshaft_Front_Tube",
        [(0.0, 0.432, z_f), (0.0, 0.040, 0.5 * (z_f + z_m)), (0.0, S.Y_CARRIER_BEARING, z_m)],
        radius=0.032, segments=22, samples=12, mat_name="chassis_black", col=col, parent=root_parent
    ))

    # 3. ЦЕНТРАЛЬНЫЙ ПОДВЕСНОЙ ПОДШИПНИК КАРДАНА С РЕЗИНОВОЙ ОБОЙМОЙ И КРОНШТЕЙНОМ К ТОННЕЛЮ!
    yc = S.Y_CARRIER_BEARING  # -0.355 м
    objs.append(make_hollow_cylinder("Driveshaft_CarrierBearing_Steel", r_outer=0.052, r_inner=0.030,
                                     depth=0.034, segments=24, axis="Y", location=(0.0, yc, z_m),
                                     mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_hollow_cylinder("Driveshaft_CarrierBearing_Rubber", r_outer=0.068, r_inner=0.048,
                                     depth=0.038, segments=24, axis="Y", location=(0.0, yc, z_m),
                                     mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Driveshaft_CarrierBracket_ToTunnel", size=(0.245, 0.046, 0.038),
                         location=(0.0, yc, z_m + 0.048), bevel=0.005,
                         mat_name="chassis_black", col=col, parent=root_parent))
    # Шлицевое соединение + крестовина кардана за подвесным
    objs.append(make_cylinder("Driveshaft_Center_UJ_Yoke", radius=0.040, depth=0.088, segments=18,
                              axis="Y", location=(0.0, yc - 0.055, z_m), bevel=0.005,
                              mat_name="forged_steel", col=col, parent=root_parent))

    # 4. Задняя секция карданного вала (Y = -0.390 .. -1.215) + задняя эластичная муфта Hardyscheibe!
    objs.append(make_tube_along_points(
        "Driveshaft_Rear_Tube",
        [(0.0, yc - 0.075, z_m), (0.0, -0.820, 0.5 * (z_m + z_r)), (0.0, -1.215, z_r)],
        radius=0.032, segments=22, samples=12, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_cylinder("Driveshaft_Rear_Hardyscheibe", radius=0.058, depth=0.026, segments=18,
                              axis="Y", location=(0.0, -1.222, z_r), bevel=0.004,
                              mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_cylinder("RearDiff_InputPinion_Flange", radius=0.052, depth=0.045, segments=18,
                              axis="Y", location=(0.0, -1.258, z_r),
                              mat_name="forged_steel", col=col, parent=root_parent))

    # 5. ЗАДНИЙ ДИФФЕРЕНЦИАЛ / РЕДУКТОР MERCEDES-BENZ W210 (ровно на задней оси Y = -1.4165, Z = 0.314!)
    yd = S.Y_REAR_DIFF
    objs.append(make_cylinder("RearDiff_PinionSnout", radius=0.056, r_top=0.082, depth=0.145,
                              segments=22, axis="Y", location=(0.0, yd + 0.115, z_r),
                              mat_name="cast_iron_block", col=col, parent=root_parent))
    objs.append(make_box("RearDiff_MainHousing_CastIron", size=(0.245, 0.215, 0.195),
                         location=(0.0, yd, z_r), bevel=0.032, bevel_segs=3,
                         mat_name="cast_iron_block", col=col, parent=root_parent))
    # Оребрённая алюминиевая задняя крышка редуктора Mercedes (хорошо видна на виде снизу!)
    objs.append(make_box("RearDiff_AluCoolingCover", size=(0.215, 0.032, 0.175),
                         location=(0.0, yd - 0.112, z_r), bevel=0.010,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    for kr in range(5):
        objs.append(make_box(f"RearDiff_CoolingFin_{kr+1}", size=(0.008, 0.018, 0.155),
                             location=(-0.072 + kr * 0.036, yd - 0.130, z_r), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    # Верхнее ухо крепления редуктора к заднему подрамнику (0 floating!)
    objs.append(make_box("RearDiff_SubframeMountEar", size=(0.185, 0.065, 0.055),
                         location=(0.0, yd - 0.085, z_r + 0.095), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=root_parent))

    # 6. ДВЕ ЗАДНИЕ ПРИВОДНЫЕ ПОЛУОСИ СО ВНУТРЕННИМИ И НАРУЖНЫМИ ШРУСАМИ И ПЫЛЬНИКАМИ!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Выходной фланец редуктора + внутренний ШРУС (Ø100 мм) + пыльник
        objs.append(make_cylinder(f"RearDiff_OutputFlange_{tag}", radius=0.050, depth=0.042, segments=20,
                                  axis="X", location=(side * 0.135, yd, z_r),
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"RearAxle_InnerCV_Joint_{tag}", radius=0.048, depth=0.052, segments=20,
                                  axis="X", location=(side * 0.175, yd, z_r), bevel=0.005,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"RearAxle_InnerCV_Boot_{tag}", radius=0.046, r_top=0.022, depth=0.068,
                                  segments=18, axis="X", location=(side * 0.228, yd, z_r),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        # Стальной приводной вал полуоси к задней ступице!
        objs.append(make_tube_along_points(
            f"RearAxle_HalfShaft_{tag}",
            [(side * 0.215, yd, z_r), (side * 0.460, yd, 0.5 * (z_r + S.TIRE_RADIUS)),
             (side * (S.X_WHEEL_R - 0.105), yd, S.TIRE_RADIUS)],
            radius=0.016, segments=16, samples=10, mat_name="chassis_black", col=col, parent=root_parent
        ))
        # Наружный ШРУС + гофрированный пыльник + хвостовик в заднюю ступицу!
        objs.append(make_cylinder(f"RearAxle_OuterCV_Boot_{tag}", radius=0.022, r_top=0.045, depth=0.068,
                                  segments=18, axis="X", location=(side * (S.X_WHEEL_R - 0.145), yd, S.TIRE_RADIUS),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"RearAxle_OuterCV_Joint_{tag}", radius=0.046, depth=0.058, segments=20,
                                  axis="X", location=(side * (S.X_WHEEL_R - 0.088), yd, S.TIRE_RADIUS), bevel=0.006,
                                  mat_name="forged_steel", col=col, parent=root_parent))

    return objs


def build_drivetrain_and_gearbox(root_parent):
    """Собирает сцепление DMF, 6-МКПП 716.6, карданный вал RWD, задний редуктор и задние полуоси."""
    col = get_or_create_collection("08_Drivetrain_RWD_716_6")
    _, cl_piv = _build_dmf_and_clutch_w210(col, root_parent)
    _build_gearbox_716_6_rwd(col, root_parent)
    _build_rwd_driveshaft_diff_and_halfshafts(col, root_parent)
    return cl_piv
