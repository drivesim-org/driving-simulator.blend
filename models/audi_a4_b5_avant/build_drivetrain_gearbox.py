# -*- coding: utf-8 -*-
"""
Сцепление (двухмассовый маховик DMF + диск + лепестковая корзина + выжимной)
и 5-ступенчатая продольная МКПП 012/01W (FWD) Audi A4 B5 1.9 TDI (AFN/AJM)
СО ВСЕМИ ВНУТРЕННОСТЯМИ для учебного разреза:
- Двухмассовый маховик LuK/Sachs с дуговыми демпферными пружинами;
- Ведомый диск, нажимная корзина с 18 лепестками, выжимной подшипник, вилка, РЦС;
- Первичный и вторичный валы на роликовых подшипниках;
- 5 ПАР косозубых шестерён переднего хода (1..5) + паразитная шестерня заднего хода;
- 3 синхронизатора (1-2, 3-4, 5-R) с бронзовыми кольцами и скользящими муфтами + 3 штока и вилки;
- Полный передний дифференциал ровно на передней оси Y=+1.3085 м, Z=0.312 м!
- Разборный литой алюминиевый корпус 5-МКПП 012/01W с рёбрами жёсткости.
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_tube_along_points, make_helical_gear, make_bevel_gear,
)


def _build_dmf_and_clutch(col, root_parent):
    """Двухмассовый маховик Ø228/240 мм, ведомый диск, корзина с 18 лепестками, выжимной и РЦС."""
    objs = []
    zc = S.Z_CRANK
    yf = S.Y_FLYWHEEL_FACE  # +1.485 м

    cl_piv = make_empty("Clutch_DMF_Pivot", location=(0.0, yf - 0.035, zc),
                        col=col, parent=root_parent, size=0.06)
    pv = Vector(cl_piv.location)

    # 1. Первичная масса DMF + зубчатый венец стартера
    objs.append(make_cylinder("DMF_Primary_Mass", radius=0.128, depth=0.020, segments=40,
                              axis="Y", location=Vector((0.0, yf - 0.014, zc)) - pv, bevel=0.003,
                              mat_name="forged_steel", col=col, parent=cl_piv))
    objs.append(make_helical_gear("DMF_Starter_RingGear", teeth=72, pitch_radius=0.134, width=0.013,
                                  bore_radius=0.124, helix_deg=0.0, axis="Y",
                                  location=Vector((0.0, yf - 0.012, zc)) - pv,
                                  mat_name="machined_steel", col=col, parent=cl_piv, slices=1))
    for k in range(6):
        a = 2.0 * math.pi * k / 6.0
        objs.append(make_cylinder(f"DMF_CrankBolt_{k+1}", radius=0.006, depth=0.016, segments=6,
                                  axis="Y", location=Vector((0.032 * math.cos(a), yf - 0.024, zc + 0.032 * math.sin(a))) - pv,
                                  mat_name="machined_steel", col=col, parent=cl_piv))

    # 2. Внутренние дуговые демпферные пружины
    for s_idx, (a0, a1) in enumerate([(0.25, 2.85), (3.40, 6.00)]):
        arc_pts = []
        n_arc = 28
        for i in range(n_arc):
            t = i / (n_arc - 1)
            ang = a0 + (a1 - a0) * t
            coil_a = t * 14.0 * 2.0 * math.pi
            r_c = 0.096 + 0.008 * math.cos(coil_a)
            y_c = (yf - 0.028) + 0.007 * math.sin(coil_a)
            arc_pts.append(Vector((r_c * math.cos(ang), y_c, zc + r_c * math.sin(ang))) - pv)
        objs.append(make_tube_along_points(f"DMF_Internal_ArcSpring_{s_idx+1}", arc_pts,
                                           radius=0.0042, segments=8, samples=n_arc * 2,
                                           mat_name="machined_steel", col=col, parent=cl_piv))

    # 3. Вторичная масса DMF + ведомый диск
    objs.append(make_hollow_cylinder("DMF_Secondary_FrictionMass", r_outer=0.122, r_inner=0.048,
                                     depth=0.014, segments=36, axis="Y",
                                     location=Vector((0.0, yf - 0.040, zc)) - pv,
                                     mat_name="machined_steel", col=col, parent=cl_piv))
    y_disc = yf - 0.052
    objs.append(make_hollow_cylinder("Clutch_FrictionDisc_Lining", r_outer=0.118, r_inner=0.072,
                                     depth=0.009, segments=36, axis="Y",
                                     location=Vector((0.0, y_disc, zc)) - pv,
                                     mat_name="friction_pad", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_FrictionDisc_Web", r_outer=0.080, r_inner=0.022,
                                     depth=0.004, segments=28, axis="Y",
                                     location=Vector((0.0, y_disc, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_Disc_SplinedHub", r_outer=0.024, r_inner=0.013,
                                     depth=0.030, segments=24, axis="Y",
                                     location=Vector((0.0, y_disc - 0.004, zc)) - pv,
                                     mat_name="machined_steel", col=col, parent=cl_piv))

    # 4. Корзина сцепления (18 лепестков)
    y_pp = yf - 0.068
    objs.append(make_hollow_cylinder("Clutch_PressurePlate_Ring", r_outer=0.119, r_inner=0.070,
                                     depth=0.016, segments=36, axis="Y",
                                     location=Vector((0.0, y_pp + 0.005, zc)) - pv,
                                     mat_name="cast_iron_block", col=col, parent=cl_piv))
    objs.append(make_hollow_cylinder("Clutch_Cover_Housing", r_outer=0.126, r_inner=0.080,
                                     depth=0.034, segments=36, axis="Y",
                                     location=Vector((0.0, y_pp - 0.008, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=cl_piv))
    for k in range(18):
        a = 2.0 * math.pi * k / 18.0
        ca, sa = math.cos(a), math.sin(a)
        objs.append(make_box(f"Clutch_Diaphragm_Finger_{k+1}", size=(0.054, 0.004, 0.012),
                             location=Vector((0.055 * ca, y_pp - 0.024, zc + 0.055 * sa)) - pv,
                             rotation=(0.0, -a, 0.22), bevel=0.001,
                             mat_name="machined_steel", col=col, parent=cl_piv))

    # 5. Выжимной подшипник, вилка и гидравлический рабочий цилиндр
    y_rel = yf - 0.110
    objs.append(make_hollow_cylinder("Clutch_Release_Bearing", r_outer=0.036, r_inner=0.021,
                                     depth=0.024, segments=24, axis="Y",
                                     location=(0.0, y_rel, zc), mat_name="machined_steel",
                                     col=col, parent=root_parent))
    objs.append(make_tube_along_points(
        "Clutch_Release_Fork",
        [(0.045, y_rel - 0.014, zc), (-0.025, y_rel - 0.012, zc),
         (-0.095, y_rel - 0.015, zc), (-0.146, y_rel - 0.018, zc)],
        radius=0.013, segments=10, samples=14, mat_name="forged_steel", col=col, parent=root_parent
    ))
    objs.append(make_cylinder("Clutch_Slave_Cylinder", radius=0.017, depth=0.095, segments=20,
                              axis="Y", location=(-0.146, y_rel + 0.054, zc), bevel=0.004,
                              mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_cylinder("Clutch_Slave_DustBoot", radius=0.014, r_top=0.007, depth=0.024, segments=16,
                              axis="Y", location=(-0.146, y_rel + 0.002, zc),
                              mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_cylinder("Clutch_Slave_PushRod", radius=0.0048, depth=0.032, segments=12,
                              axis="Y", location=(-0.146, y_rel - 0.004, zc),
                              mat_name="machined_steel", col=col, parent=root_parent))

    return objs, cl_piv


def _build_012_5spd_gearbox_internals(col, root_parent):
    """
    Внутренности 5-ступенчатой продольной МКПП 012/01W Audi A4 B5 1.9 TDI:
    - 5 пар косозубых шестерён переднего хода (1..5) + задний ход;
    - 3 синхронизатора (1-2, 3-4, 5-R) с бронзовыми кольцами;
    - 3 штока и вилки переключения передач + кулиса;
    - Передний дифференциал ровно на передней оси Y=+1.3085 м, Z=0.312 м!
    """
    objs = []
    z_in = S.Z_CRANK
    cd = 0.074
    z_out = z_in - cd
    y_diff = S.Y_DIFF_CENTER  # +1.3085 м

    # Валы КПП 012 (от ступицы сцепления до задней крышки 5-й передачи Y=0.835)
    objs.append(make_cylinder("Gearbox_InputShaft", radius=0.014, depth=0.61, segments=22,
                              axis="Y", location=(0.0, 1.140, z_in),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_PinionOutputShaft", radius=0.015, depth=0.43, segments=22,
                              axis="Y", location=(0.0, 1.050, z_out),
                              mat_name="machined_steel", col=col, parent=root_parent))
    for y_brg, btag in [(1.215, "Front"), (1.020, "Mid"), (0.870, "Rear")]:
        for z_sh, stag in [(z_in, "In"), (z_out, "Out")]:
            objs.append(make_hollow_cylinder(f"Gearbox_Bearing_{stag}_{btag}", r_outer=0.028,
                                             r_inner=0.015, depth=0.018, segments=24, axis="Y",
                                             location=(0.0, y_brg, z_sh),
                                             mat_name="forged_steel", col=col, parent=root_parent))

    # 5 пар косозубых шестерён 5-МКПП 012/01W (сумма радиусов = cd = 0.074 м!)
    gears_spec = [
        ("1st", 1.180, 0.019, 0.055, 14, 41, 0.020),
        ("2nd", 1.115, 0.026, 0.048, 19, 36, 0.019),
        ("3rd", 1.050, 0.033, 0.041, 25, 31, 0.018),
        ("4th", 0.965, 0.040, 0.034, 30, 26, 0.018),
        ("5th", 0.895, 0.046, 0.028, 35, 21, 0.018),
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

    # 3 синхронизатора (1-2, 3-4, 5-R) с золотисто-бронзовыми блокирующими кольцами
    synchros = [
        ("1_2", 1.148, z_out, 0.037),
        ("3_4", 1.008, z_in,  0.034),
        ("5_R", 0.925, z_in,  0.033),
    ]
    for stag, ys, zs, rs in synchros:
        objs.append(make_hollow_cylinder(f"Synchro_{stag}_Sleeve", r_outer=rs, r_inner=rs - 0.008,
                                         depth=0.022, segments=28, axis="Y", location=(0.0, ys, zs),
                                         mat_name="forged_steel", col=col, parent=root_parent))
        for dy_b, bside in [(-0.013, "R"), (0.013, "F")]:
            objs.append(make_hollow_cylinder(f"Synchro_{stag}_BronzeRing_{bside}",
                                             r_outer=rs - 0.002, r_inner=rs - 0.009,
                                             depth=0.006, segments=28, axis="Y",
                                             location=(0.0, ys + dy_b, zs),
                                             mat_name="synchro_bronze", col=col, parent=root_parent))

    # Задний ход на боковой оси
    objs.append(make_cylinder("Gear_Reverse_IdlerShaft", radius=0.009, depth=0.072, segments=16,
                              axis="Y", location=(0.055, 1.148, 0.5 * (z_in + z_out)),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_helical_gear("Gear_Reverse_Idler", teeth=18, pitch_radius=0.024, width=0.018,
                                  bore_radius=0.009, helix_deg=0.0, axis="Y",
                                  location=(0.055, 1.148, 0.5 * (z_in + z_out)), mat_name="machined_steel",
                                  col=col, parent=root_parent, slices=1))

    # 3 штока и вилки + тяга кулисы к рычагу в салоне
    for x_rod, z_rod, ys, zs, ftag in [
        (-0.056, z_out + 0.016, 1.148, z_out, "1_2"),
        (-0.056, z_in  - 0.005, 1.008, z_in,  "3_4"),
        (-0.040, z_in  + 0.034, 0.925, z_in,  "5_R"),
    ]:
        objs.append(make_cylinder(f"Shift_Rail_{ftag}", radius=0.0065, depth=0.35, segments=14,
                                  axis="Y", location=(x_rod, 1.025, z_rod),
                                  mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_box(f"Shift_Fork_{ftag}", size=(0.066, 0.012, 0.032),
                             location=(x_rod * 0.55, ys, 0.5 * (z_rod + zs)), bevel=0.003,
                             mat_name="synchro_bronze", col=col, parent=root_parent))
    objs.append(make_tube_along_points(
        "Shift_Linkage_Rod",
        [(-0.044, 0.82, 0.355), (-0.032, 0.56, 0.378), (0.0, 0.28, 0.390)],
        radius=0.0085, segments=10, samples=12, mat_name="forged_steel", col=col, parent=root_parent
    ))

    # 4. Главная пара и передний дифференциал ровно на передней оси Y=+1.3085 м!
    z_diff = S.Z_DIFF_CENTER
    objs.append(make_bevel_gear("FinalDrive_PinionGear", teeth=11, r_outer=0.026, r_inner=0.016,
                                height=0.028, bore=0.012, axis="Y",
                                location=(0.0, y_diff - 0.060, z_out),
                                mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_bevel_gear("FinalDrive_CrownWheel", teeth=37, r_outer=0.086, r_inner=0.054,
                                height=0.024, bore=0.045, axis="X",
                                location=(-0.055, y_diff, z_diff),
                                mat_name="machined_steel", col=col, parent=root_parent))
    for kb in range(10):
        ab = 2.0 * math.pi * kb / 10.0
        objs.append(make_cylinder(f"FinalDrive_CrownBolt_{kb+1}", radius=0.0045, depth=0.012,
                                  segments=6, axis="X",
                                  location=(-0.059, y_diff + 0.064 * math.cos(ab), z_diff + 0.064 * math.sin(ab)),
                                  mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_hollow_cylinder("Diff_Carrier_Ring", r_outer=0.057, r_inner=0.045,
                                     depth=0.094, segments=24, axis="X",
                                     location=(0.005, y_diff, z_diff),
                                     mat_name="cast_iron_block", col=col, parent=root_parent))
    objs.append(make_cylinder("Diff_Spider_CrossPin", radius=0.008, depth=0.104, segments=14,
                              axis="Z", location=(0.005, y_diff, z_diff),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_bevel_gear("Diff_SpiderGear_Top", teeth=10, r_outer=0.022, r_inner=0.012,
                                height=0.014, bore=0.008, axis="Z",
                                location=(0.005, y_diff, z_diff + 0.035),
                                rotation=(math.pi, 0.0, 0.0),
                                mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_bevel_gear("Diff_SpiderGear_Bot", teeth=10, r_outer=0.022, r_inner=0.012,
                                height=0.014, bore=0.008, axis="Z",
                                location=(0.005, y_diff, z_diff - 0.035),
                                mat_name="machined_steel", col=col, parent=root_parent))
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
        objs.append(make_cylinder(f"Diff_OutputStubShaft_{tag}", radius=0.015, depth=0.112, segments=18,
                                  axis="X", location=(side * 0.086, y_diff, z_diff),
                                  mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Diff_OutputFlange_108mm_{tag}", radius=0.054, depth=0.020, segments=24,
                                  axis="X", location=(side * 0.132, y_diff, z_diff), bevel=0.003,
                                  mat_name="forged_steel", col=col, parent=root_parent))

    return objs


def _build_012_housing_shells(col, root_parent):
    """Разборный литой алюминиевый корпус 5-МКПП 012/01W Audi A4 B5."""
    objs = []
    zc = S.Z_CRANK
    yf = S.Y_FLYWHEEL_FACE

    objs.append(make_hollow_cylinder("Gearbox_012_Bellhousing", r_outer=0.165, r_inner=0.149,
                                     depth=0.148, segments=28, axis="Y",
                                     location=(0.0, yf - 0.075, zc + 0.01),
                                     mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_012_MainCase_Upper", size=(0.240, 0.40, 0.122),
                         location=(0.0, 1.145, zc + 0.034), bevel=0.025, bevel_segs=3,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_012_MainCase_Lower", size=(0.240, 0.40, 0.110),
                         location=(0.0, 1.145, zc - 0.104), bevel=0.025, bevel_segs=3,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    for kr_g in range(5):
        objs.append(make_box(f"Gearbox_012_CastRib_Long_{kr_g+1}", size=(0.008, 0.34, 0.012),
                             location=(-0.070 + kr_g * 0.035, 1.145, zc - 0.160), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    for ky_g in range(4):
        objs.append(make_box(f"Gearbox_012_CastRib_Cross_{ky_g+1}", size=(0.175, 0.008, 0.012),
                             location=(0.0, 1.00 + ky_g * 0.090, zc - 0.160), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_hollow_cylinder(f"Gearbox_012_DiffSideCover_{tag}", r_outer=0.070,
                                         r_inner=0.055, depth=0.056, segments=24, axis="X",
                                         location=(side * 0.103, S.Y_DIFF_CENTER, S.Z_DIFF_CENTER),
                                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_012_RearExtension", size=(0.180, 0.155, 0.170),
                         location=(0.0, 0.880, zc - 0.034), bevel=0.024,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_012_DrainPlug", radius=0.012, depth=0.012, segments=6,
                              axis="Z", location=(0.0, 1.09, zc - 0.165),
                              mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_012_FillPlug", radius=0.012, depth=0.012, segments=6,
                              axis="X", location=(-0.126, 1.12, zc - 0.082),
                              mat_name="forged_steel", col=col, parent=root_parent))
    return objs


def build_drivetrain_and_gearbox(root_parent):
    """Собирает сцепление DMF и 5-МКПП 012/01W Audi A4 B5 в коллекции 08_Clutch_Gearbox_012."""
    col_gb = get_or_create_collection("08_Clutch_Gearbox_012")
    _, cl_piv = _build_dmf_and_clutch(col_gb, root_parent)
    _build_012_5spd_gearbox_internals(col_gb, root_parent)
    _build_012_housing_shells(col_gb, root_parent)
    return cl_piv
