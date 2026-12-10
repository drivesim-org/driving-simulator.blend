# -*- coding: utf-8 -*-
"""
Полное навесное оборудование продольного 90° V8 Mercedes-Benz M119.980 (5.0L, 320 л.с., DOHC 32V)
и подкапотное пространство S 500 W140:
- Две массивные литые клапанные крышки M119 (L + R под ±45°!) с рёбрами и маслозаливной горловиной;
- Характерный центральный впускной тракт V8 M119 с ДВОЙНЫМ КОРПУСОМ ВОЗДУШНОГО ФИЛЬТРА,
  двумя передними воздухозаборными трубами к передней панели, ОБЪЁМНОЙ 3D ТРЁХЛУЧЕВОЙ ЗВЕЗДОЙ MERCEDES
  и шильдиком 'MERCEDES-BENZ · V8 5.0 32V'!
- 8-канальный впускной коллектор, 2 топливные рампы, 8 форсунок и центральный дроссель под фильтром;
- ДВА выпускных коллектора по бокам V8 (левый + правый, по 4 патрубка -> к даунпайпам V8!);
- Передние алюминиевые крышки ГРМ, привод навесного (генератор Bosch, насос ГУР, компрессор A/C,
  помпа, вязкомуфта и 9-лопастной вентилятор);
- Широкий радиатор V8 + конденсор + ДВА передних дополнительных электровентилятора W140,
  бачок ОЖ Mercedes, бачок омывателя, гидроблок ABS/ASR, ВУТ+ГТЦ, отсек ЭБУ Motronic ME и жгуты!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_box, make_cylinder,
    make_hollow_cylinder, make_tube_along_points, assign_planar_uv,
)
from build_engine_internals import _bank_vec
from build_body import build_mb_star_3d


def _build_m119_covers_dual_airbox_exhaust(col, parent):
    """Клапанные крышки M119, 8-канальный впуск, двойной фильтр со звездой и табличкой 'MERCEDES-BENZ · V8 5.0 32V'."""
    objs = []
    zc = S.Z_CRANK
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)  # +1.5475 м
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR        # 0.535 м
    yf = S.Y_BLOCK_FRONT                              # +1.815 м
    s_deck = S.ENG_BLOCK_HEIGHT                       # 0.222 м

    # 1. ДВЕ МАССИВНЫЕ ЛИТЫЕ КЛАПАННЫЕ КРЫШКИ V8 M119 (L + R под ±45°!)
    for side, btag, y_list in [(-1, "L", S.Y_CYLS_L), (1, "R", S.Y_CYLS_R)]:
        rot_bank = (0.0, side * S.ENG_BANK_ANGLE, 0.0)
        xvc, zvc = _bank_vec(side, s_deck + 0.136)
        objs.append(make_box(f"Engine_V8_ValveCover_{btag}", size=(0.205, blk_len + 0.016, 0.048),
                             location=(xvc, y_mid, zvc), rotation=rot_bank, bevel=0.013,
                             mat_name="magnesium_cover", col=col, parent=parent))
        # Декоративные продольные рёбра и крышка свечных колодцев M119
        xcc, zcc = _bank_vec(side, s_deck + 0.162)
        objs.append(make_box(f"Engine_V8_CoilRailCover_{btag}", size=(0.082, blk_len - 0.02, 0.014),
                             location=(xcc, y_mid, zcc), rotation=rot_bank, bevel=0.004,
                             mat_name="trim_black_matte", col=col, parent=parent))
        for dp_rib, rtag in [(-0.072, "In"), (0.072, "Out")]:
            xrb, zrb = _bank_vec(side, s_deck + 0.161, dist_perp=dp_rib)
            objs.append(make_box(f"Engine_V8_ValveCoverRib_{btag}_{rtag}", size=(0.012, blk_len - 0.03, 0.010),
                                 location=(xrb, y_mid, zrb), rotation=rot_bank, bevel=0.002,
                                 mat_name="machined_aluminum", col=col, parent=parent))
        # Маслозаливная горловина Mercedes на передней части левой клапанной крышки!
        if side < 0:
            xo, zo = _bank_vec(side, s_deck + 0.176)
            objs.append(make_cylinder("Engine_V8_OilFillerCap", radius=0.028, depth=0.026, segments=22,
                                      axis="Z", location=(xo, y_list[0] + 0.01, zo), rotation=rot_bank,
                                      bevel=0.004, mat_name="trim_black_matte", col=col, parent=parent))

        # 2. ДВА ВЫПУСКНЫХ КОЛЛЕКТОРА V8 M119 (по 4 патрубка с каждого ряда -> к даунпайпам V8!)
        xm_col, zm_col = _bank_vec(side, s_deck + 0.048, dist_perp=side * 0.162)
        objs.append(make_cylinder(f"Exhaust_V8_ManifoldCollector_{btag}", radius=0.031, depth=0.40, segments=18,
                                  axis="Y", location=(xm_col, y_mid - 0.02, zm_col), bevel=0.008,
                                  mat_name="exhaust_cast_iron", col=col, parent=parent))
        for idx, yc in enumerate(y_list):
            xr0, zr0 = _bank_vec(side, s_deck + 0.048, dist_perp=side * 0.098)
            objs.append(make_tube_along_points(
                f"Exhaust_V8_ManifoldRunner_{btag}_{idx+1}",
                [(xr0, yc, zr0), (xm_col, yc - 0.01, zm_col)],
                radius=0.020, segments=12, samples=6, mat_name="exhaust_cast_iron",
                col=col, parent=parent
            ))
        # Стыковка с левым и правым даунпайпами V8 на (side*0.32, 1.38, 0.44)!
        objs.append(make_tube_along_points(
            f"Exhaust_V8_ManifoldOutlet_{btag}",
            [(xm_col, y_list[-1] - 0.02, zm_col), (side * 0.32, 1.38, 0.44)],
            radius=0.027, segments=14, samples=8, mat_name="exhaust_cast_iron",
            col=col, parent=parent
        ))

    # 3. ЦЕНТРАЛЬНЫЙ 8-КАНАЛЬНЫЙ ВПУСКНОЙ КОЛЛЕКТОР M119 + ДВОЙНОЙ КОРПУС ВОЗДУШНОГО ФИЛЬТРА СО ЗВЕЗДОЙ!
    objs.append(make_box("Engine_V8_IntakePlenum_Core", size=(0.255, 0.475, 0.115),
                         location=(0.0, y_mid, 0.642), bevel=0.022, bevel_segs=3,
                         mat_name="cast_aluminum", col=col, parent=parent))
    for side, btag, y_list in [(-1, "L", S.Y_CYLS_L), (1, "R", S.Y_CYLS_R)]:
        objs.append(make_cylinder(f"Engine_V8_FuelRail_{btag}", radius=0.011, depth=0.40, segments=14,
                                  axis="Y", location=(side * 0.140, y_mid, 0.668),
                                  mat_name="machined_aluminum", col=col, parent=parent))
        for idx, yc in enumerate(y_list):
            xi_p, zi_p = _bank_vec(side, s_deck + 0.070, dist_perp=-side * 0.088)
            objs.append(make_tube_along_points(
                f"Engine_V8_IntakeRunner_{btag}_{idx+1}",
                [(0.0, yc, 0.660), (side * 0.100, yc, 0.664), (xi_p, yc, zi_p)],
                radius=0.021, segments=12, samples=8, mat_name="cast_aluminum",
                col=col, parent=parent
            ))
            objs.append(make_cylinder(f"Engine_V8_FuelInjector_{btag}_{idx+1}", radius=0.008, depth=0.048,
                                      segments=12, axis="Z", location=(side * 0.138, yc, 0.642),
                                      rotation=(0.0, side * 0.45, 0.0), mat_name="wire_blue",
                                      col=col, parent=parent))

    # Дроссельный узел M119 (в задней/верхней части развала под двойным фильтром!)
    objs.append(make_cylinder("Engine_V8_ThrottleBody", radius=0.046, depth=0.075, segments=22,
                              axis="Z", location=(0.0, y_mid - 0.16, 0.705), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))

    # КУЛЬТОВЫЙ ДВОЙНОЙ ЦЕНТРАЛЬНЫЙ КОРПУС ВОЗДУШНОГО ФИЛЬТРА MERCEDES V8 M119 (сидит строго под капотом Z<=0.775!)
    # Два крыла фильтра (левое и правое) + центральная крышка с 3D-ЗВЕЗДОЙ и надписью 'MERCEDES-BENZ · V8 5.0 32V'!
    objs.append(make_box("Engine_M119_DualAirbox_Center", size=(0.350, 0.500, 0.046),
                         location=(0.0, y_mid + 0.01, 0.722), bevel=0.016, bevel_segs=3,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for side_a, atag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Engine_M119_DualAirbox_Wing_{atag}", size=(0.155, 0.435, 0.056),
                             location=(side_a * 0.225, y_mid + 0.02, 0.714),
                             rotation=(0.0, side_a * 0.22, 0.0), bevel=0.014, bevel_segs=3,
                             mat_name="trim_black_matte", col=col, parent=parent))
        # Два симметричных передних воздухозаборных «хобота» M119 к передней панели над радиатором!
        objs.append(make_tube_along_points(
            f"Engine_M119_AirIntake_Snorkel_{atag}",
            [(side_a * 0.225, y_mid + 0.22, 0.712),
             (side_a * 0.265, 1.98, 0.705),
             (side_a * 0.295, 2.15, 0.695)],
            radius=0.032, segments=14, samples=12, mat_name="trim_black_matte",
            col=col, parent=parent
        ))

    # Центральная табличка 'MERCEDES-BENZ · V8 5.0 32V' + ОБЪЁМНАЯ 3D-ЗВЕЗДА MERCEDES поверх двойного фильтра!
    badge = make_box("Engine_Cover_V8_BadgePlate", size=(0.310, 0.450, 0.008),
                     location=(0.0, y_mid + 0.01, 0.747), bevel=0.002,
                     mat_name="engine_cover_v8", col=col, parent=parent)
    assign_planar_uv(badge.data, axis="Z", flip_x=True, flip_y=True)
    objs.append(badge)
    # Объёмная хромированная 3D-звезда Mercedes ровно в верхнем круглом медальоне таблички M119 (0 перекрытия текста!)
    objs.append(build_mb_star_3d(
        "Engine_Cover_V8_MBStar3D", radius=0.042, thickness=0.006, axis="Z",
        location=(0.0, y_mid - 0.098, 0.753), rotation=(0.0, 0.0, math.pi),
        col=col, parent=parent, include_ring=True, ring_ratio=0.11
    ))
    for sx_r in [-0.142, -0.120, 0.120, 0.142]:
        objs.append(make_box(f"Engine_Cover_V8_Rib_{int(sx_r*1000)}", size=(0.009, 0.42, 0.010),
                             location=(sx_r, y_mid + 0.01, 0.749), bevel=0.002,
                             mat_name="alloy_silver", col=col, parent=parent))

    # 4. СЪЁМНЫЕ ПЕРЕДНИЕ АЛЮМИНИЕВЫЕ КРЫШКИ ЦЕПИ ГРМ V8 (скрываются на разрезе 15_engine_cutaway!)
    y_cov = yf + 0.036
    objs.append(make_box("Timing_V8_LowerCover", size=(0.295, 0.038, 0.200),
                         location=(0.0, y_cov, zc + 0.072), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=parent))
    for side, btag in [(-1, "L"), (1, "R")]:
        xc, zc_u = _bank_vec(side, s_deck + 0.075)
        objs.append(make_box(f"Timing_V8_UpperCover_{btag}", size=(0.195, 0.038, 0.128),
                             location=(xc, y_cov, zc_u), rotation=(0.0, side * S.ENG_BANK_ANGLE, 0.0),
                             bevel=0.010, mat_name="cast_aluminum", col=col, parent=parent))

    # 5. НАВЕСНОЕ ОБОРУДОВАНИЕ V8 M119 (генератор Bosch, насос ГУР, компрессор A/C, помпа + вязкомуфта вентилятора!)
    y_acc = yf + 0.088  # +1.903 м
    objs.append(make_box("Engine_Left_AccessoryBracket", size=(0.170, 0.138, 0.190),
                         location=(-0.200, yf - 0.035, 0.372), bevel=0.010,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("AC_Compressor_MountBracket", size=(0.150, 0.138, 0.108),
                         location=(0.190, yf - 0.045, 0.332), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))

    objs.append(make_cylinder("Accessory_Crank_DamperPulley", radius=0.078, depth=0.036, segments=28,
                              axis="Y", location=(0.0, y_acc, zc), bevel=0.004,
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Accessory_Crank_HubShaft", radius=0.025, depth=0.072, segments=18,
                              axis="Y", location=(0.0, yf + 0.048, zc),
                              mat_name="forged_steel", col=col, parent=parent))

    # Генератор Bosch 150A (справа-внизу у M119 или слева — разместим слева как мощный Bosch с медной обмоткой)
    objs.append(make_cylinder("Alternator_Housing_Alu", radius=0.070, depth=0.148, segments=24,
                              axis="Y", location=(-0.250, yf - 0.025, 0.372), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Alternator_Copper_Windings", r_outer=0.064, r_inner=0.044,
                                     depth=0.056, segments=24, axis="Y",
                                     location=(-0.250, yf - 0.025, 0.372),
                                     mat_name="copper", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_RotorShaft", radius=0.011, depth=0.088, segments=14,
                              axis="Y", location=(-0.250, yf + 0.052, 0.372),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_Pulley", radius=0.031, depth=0.026, segments=20,
                              axis="Y", location=(-0.250, y_acc, 0.372), bevel=0.003,
                              mat_name="machined_steel", col=col, parent=parent))

    # Насос ГУР + тандемный насос ADS (слева-выше)
    objs.append(make_cylinder("PowerSteering_Pump_Body", radius=0.048, depth=0.108, segments=20,
                              axis="Y", location=(-0.220, yf - 0.035, 0.495), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Shaft", radius=0.010, depth=0.088, segments=14,
                              axis="Y", location=(-0.220, yf + 0.045, 0.495),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Pulley", radius=0.056, depth=0.018, segments=24,
                              axis="Y", location=(-0.220, y_acc, 0.495), bevel=0.003,
                              mat_name="chassis_black", col=col, parent=parent))

    # Компрессор кондиционера Denso (справа внизу)
    objs.append(make_cylinder("AC_Compressor_Body", radius=0.064, depth=0.172, segments=22,
                              axis="Y", location=(0.230, yf - 0.055, 0.322), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_DriveShaft", radius=0.014, depth=0.085, segments=16,
                              axis="Y", location=(0.230, yf + 0.048, 0.322),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_ClutchPulley", radius=0.058, depth=0.028, segments=24,
                              axis="Y", location=(0.230, y_acc + 0.018, 0.322), bevel=0.003,
                              mat_name="forged_steel", col=col, parent=parent))

    # Водяной насос + вязкомуфта + 9-лопастной вентилятор охлаждения V8 M119!
    z_fan = 0.488
    objs.append(make_cylinder("WaterPump_V8_Housing", radius=0.064, depth=0.068, segments=24,
                              axis="Y", location=(0.0, yf + 0.045, z_fan), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Pulley", radius=0.060, depth=0.022, segments=24,
                              axis="Y", location=(0.0, y_acc, z_fan),
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Shaft", radius=0.016, depth=0.072, segments=16,
                              axis="Y", location=(0.0, y_acc + 0.032, z_fan),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Clutch", radius=0.066, depth=0.038, segments=24,
                              axis="Y", location=(0.0, y_acc + 0.068, z_fan), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    for k in range(9):
        a = 2.0 * math.pi * k / 9.0
        objs.append(make_box(f"Viscous_Fan_Blade_{k+1}", size=(0.140, 0.015, 0.038),
                             location=(0.128 * math.cos(a), y_acc + 0.074, z_fan + 0.128 * math.sin(a)),
                             rotation=(0.38, -a, 0.0), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=parent))

    # Поликлиновой ремень навесного V8 M119 (единый многоручейковый ремень Mercedes!)
    serp_pts = [
        (0.0, y_acc, zc - 0.078), (-0.250, y_acc, 0.372 - 0.031), (-0.280, y_acc, 0.375),
        (-0.275, y_acc, 0.495), (-0.220, y_acc, 0.551), (0.0, y_acc, z_fan + 0.060),
        (0.230, y_acc, 0.380), (0.288, y_acc, 0.322), (0.230, y_acc, 0.264),
    ]
    objs.append(make_tube_along_points("Serpentine_Belt_Main", serp_pts, radius=0.009, segments=8,
                                       samples=42, closed=True, mat_name="rubber_black", col=col, parent=parent))

    # Стартер Bosch справа на колоколе 722.6 + выносной масляный стакан M119 + красный щуп масла!
    objs.append(make_box("Starter_Bellhousing_MountFlange", size=(0.098, 0.048, 0.098),
                         location=(0.180, S.Y_FLYWHEEL_FACE - 0.010, 0.325), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Starter_Motor_Body", radius=0.042, depth=0.20, segments=20,
                              axis="Y", location=(0.200, S.Y_FLYWHEEL_FACE + 0.075, 0.315), bevel=0.006,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Starter_Solenoid", radius=0.024, depth=0.11, segments=16,
                              axis="Y", location=(0.220, S.Y_FLYWHEEL_FACE + 0.055, 0.358), bevel=0.004,
                              mat_name="machined_steel", col=col, parent=parent))

    objs.append(make_cylinder("OilFilter_Housing_M119", radius=0.052, depth=0.160, segments=24,
                              axis="Z", location=(-0.395, 1.38, 0.525), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("OilFilter_Cap_Black", radius=0.054, depth=0.032, segments=16,
                              axis="Z", location=(-0.395, 1.38, 0.612), bevel=0.004,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points("OilFilter_Hoses_ToBlock",
                                       [(-0.395, 1.38, 0.455), (-0.28, 1.40, 0.415), (-0.15, 1.42, 0.395)],
                                       radius=0.012, segments=10, samples=10, mat_name="rubber_black",
                                       col=col, parent=parent))
    objs.append(make_tube_along_points("Oil_Dipstick_Tube",
                                       [(-0.14, 1.62, 0.33), (-0.25, 1.64, 0.56), (-0.28, 1.65, 0.68)],
                                       radius=0.0055, segments=8, samples=10, mat_name="chassis_black",
                                       col=col, parent=parent))
    objs.append(make_hollow_cylinder("Oil_Dipstick_RedPullRing", r_outer=0.016, r_inner=0.009,
                                     depth=0.007, segments=18, axis="Y", location=(-0.28, 1.65, 0.696),
                                     mat_name="dipstick_red", col=col, parent=parent))

    return objs


def _build_cooling_and_w140_bay_peripherals(col, parent):
    """Широкий радиатор V8, ДВА передних вентилятора W140, бачки ОЖ/омывателя/ГУР, ABS/ASR, ВУТ и ЭБУ Motronic."""
    objs = []
    yr = S.Y_RADIATOR  # +2.185 м

    # 1. Широкий алюминиевый радиатор V8 + диффузор + конденсор A/C + ДВА фирменных передних вентилятора W140!
    objs.append(make_box("Radiator_Core_Aluminum", size=(0.76, 0.044, 0.42),
                         location=(0.0, yr - 0.035, 0.465), bevel=0.004,
                         mat_name="machined_aluminum", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_EndTank_{tag}", size=(0.058, 0.068, 0.44),
                             location=(side * 0.405, yr - 0.035, 0.465), bevel=0.010,
                             mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Radiator_FanShroud_Top", size=(0.74, 0.115, 0.032),
                         location=(0.0, yr - 0.095, 0.655), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Radiator_FanShroud_Ring", r_outer=0.232, r_inner=0.204,
                                     depth=0.088, segments=32, axis="Y",
                                     location=(0.0, yr - 0.095, 0.488),
                                     mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("AC_Condenser_Core", size=(0.72, 0.022, 0.39),
                         location=(0.0, yr + 0.015, 0.465), bevel=0.003,
                         mat_name="machined_aluminum", col=col, parent=parent))
    # ДВА фирменных спаренных передних электровентилятора кондиционера Mercedes-Benz W140!
    for side_f, ftag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"Aux_DualElectricFan_Hub_{ftag}", radius=0.042, depth=0.030, segments=18,
                                  axis="Y", location=(side_f * 0.165, yr + 0.038, 0.465),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_hollow_cylinder(f"Aux_DualElectricFan_Ring_{ftag}", r_outer=0.145, r_inner=0.132,
                                         depth=0.026, segments=26, axis="Y",
                                         location=(side_f * 0.165, yr + 0.038, 0.465),
                                         mat_name="trim_black_matte", col=col, parent=parent))

    objs.append(make_tube_along_points("Coolant_Upper_Hose",
                                       [(0.04, 1.84, 0.58), (0.25, 2.00, 0.63), (0.38, yr - 0.04, 0.63)],
                                       radius=0.020, segments=12, samples=14, mat_name="rubber_black",
                                       col=col, parent=parent))
    objs.append(make_tube_along_points("Coolant_Lower_Hose",
                                       [(-0.04, 1.84, 0.45), (-0.25, 2.00, 0.35), (-0.38, yr - 0.04, 0.32)],
                                       radius=0.020, segments=12, samples=14, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Бачок ОЖ Mercedes (справа на брызговике), большой бачок омывателя (справа спереди), бачок ГУР, ABS/ASR!
    objs.append(make_box("Coolant_ExpansionTank_R", size=(0.175, 0.225, 0.145),
                         location=(0.515, 1.82, 0.615), bevel=0.024,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_box("Coolant_ExpansionTank_MountR", size=(0.140, 0.160, 0.088),
                         location=(0.515, 1.82, 0.515), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Coolant_ExpansionTank_Fluid", size=(0.155, 0.200, 0.072),
                         location=(0.515, 1.82, 0.588), bevel=0.012,
                         mat_name="coolant_blue", col=col, parent=parent))
    objs.append(make_cylinder("Coolant_Tank_Cap", radius=0.030, depth=0.026, segments=20,
                              axis="Z", location=(0.515, 1.85, 0.700), bevel=0.004,
                              mat_name="chrome", col=col, parent=parent))
    objs.append(make_tube_along_points("Coolant_Tank_Hose",
                                       [(0.515, 1.92, 0.615), (0.44, 2.04, 0.625), (0.39, yr - 0.04, 0.625)],
                                       radius=0.010, segments=8, samples=10, mat_name="rubber_black",
                                       col=col, parent=parent))

    # Большой омыватель с подогревом Mercedes W140 (слева спереди за фарой!)
    objs.append(make_box("Washer_Fluid_Tank_L", size=(0.165, 0.245, 0.175),
                         location=(-0.535, 1.92, 0.585), bevel=0.024,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_box("Washer_Tank_MountL", size=(0.125, 0.165, 0.085),
                         location=(-0.535, 1.92, 0.485), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Washer_Fluid_Blue", size=(0.145, 0.220, 0.088),
                         location=(-0.535, 1.92, 0.555), bevel=0.014,
                         mat_name="washer_blue", col=col, parent=parent))
    objs.append(make_cylinder("Washer_Cap_Black", radius=0.026, depth=0.016, segments=18,
                              axis="Z", location=(-0.535, 1.96, 0.680), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=parent))

    # Гидроблок ABS / ASR / ESP Mercedes-Benz (слева за стаканом, с 6 медными трубками!)
    objs.append(make_box("ABS_ESP_Module_Alu", size=(0.132, 0.142, 0.118),
                         location=(-0.515, 1.62, 0.565), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("ABS_ESP_Bracket", size=(0.092, 0.112, 0.085),
                         location=(-0.515, 1.62, 0.480), bevel=0.005,
                         mat_name="chassis_black", col=col, parent=parent))
    for k in range(4):
        objs.append(make_tube_along_points(f"ABS_BrakePipe_{k+1}",
                                           [(-0.515, 1.57 + k * 0.022, 0.620),
                                            (-0.46, 1.38 + k * 0.018, 0.640),
                                            (-0.44, 1.18, 0.675)],
                                           radius=0.0035, segments=6, samples=8, mat_name="copper",
                                           col=col, parent=parent))

    # 3. Водоотводный отсек (Plenum): ВУТ + ГТЦ слева, герметичный бокс ЭБУ Motronic ME справа + блок предохранителей!
    objs.append(make_cylinder("Brake_Booster_VacuumDrum", radius=0.125, depth=0.095, segments=28,
                              axis="Y", location=(-0.385, 1.145, 0.695), bevel=0.012,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Brake_MasterCylinder", radius=0.028, depth=0.145, segments=20,
                              axis="Y", location=(-0.385, 1.245, 0.695), bevel=0.004,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Brake_Fluid_Reservoir", size=(0.068, 0.115, 0.068),
                         location=(-0.385, 1.245, 0.752), bevel=0.010,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("Brake_Fluid_Cap", radius=0.022, depth=0.016, segments=16,
                              axis="Z", location=(-0.385, 1.255, 0.794),
                              mat_name="trim_black_matte", col=col, parent=parent))

    # Фирменный большой чёрный герметичный бокс ЭБУ Motronic ME / реле Mercedes W140 (справа у щита!)
    objs.append(make_box("ECU_Motronic_RelayBox_R", size=(0.245, 0.255, 0.135),
                         location=(0.485, 1.26, 0.675), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Fuse_DiagnosticBox_L", size=(0.205, 0.195, 0.105),
                         location=(-0.545, 1.28, 0.675), bevel=0.010,
                         mat_name="trim_black_matte", col=col, parent=parent))
    # Плюсовая клемма «прикуривания» Mercedes на правом брызговике (АКБ 100 А·ч в багажнике!)
    objs.append(make_box("EngineBay_JumpStart_TerminalR", size=(0.058, 0.072, 0.048),
                         location=(0.595, 1.56, 0.695), bevel=0.008,
                         mat_name="wire_red", col=col, parent=parent))

    # Силовые и сигнальные жгуты моторного отсека V8 M119
    objs.append(make_tube_along_points("Engine_Harness_Main",
                                       [(0.485, 1.38, 0.695), (0.34, 1.48, 0.700), (0.14, 1.52, 0.700),
                                        (-0.14, 1.52, 0.700), (-0.42, 1.38, 0.695)],
                                       radius=0.011, segments=8, samples=18, mat_name="rubber_black",
                                       col=col, parent=parent))
    objs.append(make_tube_along_points("Engine_PositiveCable_Red",
                                       [(0.595, 1.56, 0.695), (0.48, 1.44, 0.600), (0.22, 1.35, 0.365)],
                                       radius=0.009, segments=8, samples=12, mat_name="wire_red",
                                       col=col, parent=parent))

    return objs


def build_engine_bay(root_parent):
    """Собирает полное навесное V8 M119.980 и подкапотное пространство Mercedes-Benz S 500 W140."""
    col_bay = get_or_create_collection("06_Engine_V8_M119_Externals")
    _build_m119_covers_dual_airbox_exhaust(col_bay, root_parent)
    _build_cooling_and_w140_bay_peripherals(col_bay, root_parent)
