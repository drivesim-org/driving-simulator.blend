# -*- coding: utf-8 -*-
"""
Полное навесное оборудование 90° V8 M62B44 (4.4L, 286 л.с.) и подкапотное пространство BMW 7 Series E38:
- Две магниевые клапанные крышки (L + R под ±45°!) с маслозаливной горловиной и кожухами катушек;
- Культовый верхний композитный 8-канальный впускной коллектор M62 с рёбрами, 2 топливными рампами,
  8 форсунками, дроссельной заслонкой и верхней крышкой 'BMW V8 · 4.4' (M62B44 · 32V);
- ДВА выпускных коллектора по бокам V8 (левый и правый, по 4 патрубка, состыкованных с даунпайпами!);
- Передние алюминиевые крышки ГРМ V8, привод навесного (генератор, насос ГУР, компрессор A/C,
  вязкомуфта и 9-лопастной вентилятор охлаждения V8);
- Широкий алюминиевый радиатор ОЖ V8, диффузор вентилятора, конденсор A/C, электровентилятор,
  патрубки ОЖ, полупрозрачный расширительный бачок с синим антифризом BMW;
- Левый корпус воздушного фильтра + ДМРВ (MAF) + гофра впуска к дросселю V8, бачок ГУР,
  бачок омывателя, гидроблок ABS/DSC, ВУТ+ГТЦ, блок DME, парные корпуса салонных фильтров E38!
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


def _build_v8_covers_intake_exhaust_timing(col, parent):
    """Клапанные крышки V8, композитный впуск + крышка 'BMW V8 · 4.4', 2 выпускных коллектора и привод навесного."""
    objs = []
    zc = S.Z_CRANK
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)  # +1.4975 м
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR        # 0.505 м
    yf = S.Y_BLOCK_FRONT                              # +1.750 м
    s_deck = S.ENG_BLOCK_HEIGHT                       # 0.214 м

    # 1. ДВЕ МАГНИЕВЫЕ КЛАПАННЫЕ КРЫШКИ V8 (левый и правый ряды под ±45°!)
    for side, btag, y_list in [(-1, "L", S.Y_CYLS_L), (1, "R", S.Y_CYLS_R)]:
        rot_bank = (0.0, side * S.ENG_BANK_ANGLE, 0.0)
        xvc, zvc = _bank_vec(side, s_deck + 0.132)
        objs.append(make_box(f"Engine_V8_ValveCover_{btag}", size=(0.195, blk_len + 0.012, 0.044),
                             location=(xvc, y_mid, zvc), rotation=rot_bank, bevel=0.012,
                             mat_name="magnesium_cover", col=col, parent=parent))
        # Декоративная планка крышки катушек зажигания сверху каждой ГБЦ
        xcc, zcc = _bank_vec(side, s_deck + 0.156)
        objs.append(make_box(f"Engine_V8_CoilRailCover_{btag}", size=(0.072, blk_len - 0.02, 0.012),
                             location=(xcc, y_mid, zcc), rotation=rot_bank, bevel=0.004,
                             mat_name="trim_black_matte", col=col, parent=parent))
        # Маслозаливная горловина на передней части правой клапанной крышки (фирменная позиция M62!)
        if side > 0:
            xo, zo = _bank_vec(side, s_deck + 0.168)
            objs.append(make_cylinder("Engine_V8_OilFillerCap", radius=0.026, depth=0.024, segments=22,
                                      axis="Z", location=(xo, y_list[0] + 0.01, zo), rotation=rot_bank,
                                      bevel=0.004, mat_name="trim_black_matte", col=col, parent=parent))

        # 2. ДВА ВЫПУСКНЫХ КОЛЛЕКТОРА V8 (по одному с наружной стороны каждой ГБЦ — 4 патрубка + коллектор!)
        xm_col, zm_col = _bank_vec(side, s_deck + 0.045, dist_perp=side * 0.155)
        objs.append(make_cylinder(f"Exhaust_V8_ManifoldCollector_{btag}", radius=0.030, depth=0.38, segments=18,
                                  axis="Y", location=(xm_col, y_mid - 0.02, zm_col), bevel=0.008,
                                  mat_name="exhaust_cast_iron", col=col, parent=parent))
        for idx, yc in enumerate(y_list):
            xr0, zr0 = _bank_vec(side, s_deck + 0.045, dist_perp=side * 0.095)
            objs.append(make_tube_along_points(
                f"Exhaust_V8_ManifoldRunner_{btag}_{idx+1}",
                [(xr0, yc, zr0), (xm_col, yc - 0.01, zm_col)],
                radius=0.020, segments=12, samples=6, mat_name="exhaust_cast_iron",
                col=col, parent=parent
            ))
        # Переходной фланец к даунпайпу (стыкуется ровно с Exhaust_V8_Downpipe_L/R на X=±0.31, Y=1.36, Z=0.43!)
        objs.append(make_tube_along_points(
            f"Exhaust_V8_ManifoldOutlet_{btag}",
            [(xm_col, y_list[-1] - 0.02, zm_col), (side * 0.31, 1.36, 0.43)],
            radius=0.027, segments=14, samples=8, mat_name="exhaust_cast_iron",
            col=col, parent=parent
        ))

    # 3. КУЛЬТОВЫЙ ВЕРХНИЙ КОМПОЗИТНЫЙ ВПУСКНОЙ КОЛЛЕКТОР M62B44 + КРЫШКА 'BMW V8 · 4.4'!
    # Сидит в самом центре развала 90° V8 (Z = 0.56 .. 0.72), с 8 дуговыми ранерами и 2 топливными рампами!
    objs.append(make_box("Engine_V8_IntakePlenum_Core", size=(0.245, 0.455, 0.115),
                         location=(0.0, y_mid, 0.625), bevel=0.022, bevel_segs=3,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for side, btag, y_list in [(-1, "L", S.Y_CYLS_L), (1, "R", S.Y_CYLS_R)]:
        # Топливная рампа с 4 форсунками на каждый ряд V8 (8 форсунок всего!)
        objs.append(make_cylinder(f"Engine_V8_FuelRail_{btag}", radius=0.011, depth=0.38, segments=14,
                                  axis="Y", location=(side * 0.135, y_mid, 0.655),
                                  mat_name="machined_aluminum", col=col, parent=parent))
        for idx, yc in enumerate(y_list):
            xi_p, zi_p = _bank_vec(side, s_deck + 0.068, dist_perp=-side * 0.085)
            objs.append(make_tube_along_points(
                f"Engine_V8_IntakeRunner_{btag}_{idx+1}",
                [(0.0, yc, 0.648), (side * 0.095, yc, 0.652), (xi_p, yc, zi_p)],
                radius=0.021, segments=12, samples=8, mat_name="trim_black_matte",
                col=col, parent=parent
            ))
            objs.append(make_cylinder(f"Engine_V8_FuelInjector_{btag}_{idx+1}", radius=0.008, depth=0.048,
                                      segments=12, axis="Z", location=(side * 0.132, yc, 0.630),
                                      rotation=(0.0, side * 0.45, 0.0), mat_name="wire_blue",
                                      col=col, parent=parent))

    # Верхняя декоративная композитная крышка с рёбрами и табличкой 'BMW V8 · 4.4' (Z = 0.715, свободно под капотом!)
    objs.append(make_box("Engine_Acoustic_Cover_V8", size=(0.315, 0.475, 0.026),
                         location=(0.0, y_mid + 0.01, 0.698), bevel=0.012, bevel_segs=3,
                         mat_name="trim_black_matte", col=col, parent=parent))
    badge = make_box("Engine_Cover_V8_BadgePlate", size=(0.285, 0.425, 0.006),
                     location=(0.0, y_mid + 0.01, 0.713), bevel=0.002,
                     mat_name="engine_cover_v8", col=col, parent=parent)
    assign_planar_uv(badge.data, axis="Z", flip_x=True, flip_y=True)
    objs.append(badge)
    # 6 продольных рельефных серебристых декоративных рёбер поверх крышки V8
    for sx_r in [-0.132, -0.112, -0.092, 0.092, 0.112, 0.132]:
        objs.append(make_box(f"Engine_Cover_V8_Rib_{int(sx_r*1000)}", size=(0.008, 0.40, 0.009),
                             location=(sx_r, y_mid + 0.01, 0.715), bevel=0.002,
                             mat_name="alloy_silver", col=col, parent=parent))

    # Передняя дроссельная заслонка V8 (Drive-by-Wire M62TU 1998 Facelift!)
    objs.append(make_cylinder("Engine_V8_ThrottleBody", radius=0.044, depth=0.075, segments=22,
                              axis="Y", location=(0.0, yf + 0.028, 0.632), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))

    # 4. СЪЁМНЫЕ ПЕРЕДНИЕ АЛЮМИНИЕВЫЕ КРЫШКИ ЦЕПИ ГРМ V8 (скрываются на разрезе 15_engine_cutaway!)
    y_cov = yf + 0.036
    objs.append(make_box("Timing_V8_LowerCover", size=(0.285, 0.038, 0.195),
                         location=(0.0, y_cov, zc + 0.072), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=parent))
    for side, btag in [(-1, "L"), (1, "R")]:
        xc, zc_u = _bank_vec(side, s_deck + 0.075)
        objs.append(make_box(f"Timing_V8_UpperCover_{btag}", size=(0.185, 0.038, 0.125),
                             location=(xc, y_cov, zc_u), rotation=(0.0, side * S.ENG_BANK_ANGLE, 0.0),
                             bevel=0.010, mat_name="cast_aluminum", col=col, parent=parent))

    # 5. НАВЕСНОЕ ОБОРУДОВАНИЕ V8 (генератор, насос ГУР, компрессор A/C, помпа, вязкомуфта вентилятора!)
    y_acc = yf + 0.088  # +1.838 м
    # Кронштейны навесного к передней стенке блока V8
    objs.append(make_box("Engine_Left_AccessoryBracket", size=(0.165, 0.135, 0.185),
                         location=(-0.195, yf - 0.035, 0.365), bevel=0.010,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("AC_Compressor_MountBracket", size=(0.145, 0.135, 0.105),
                         location=(0.185, yf - 0.045, 0.325), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))

    # Демпферный шкив коленвала V8
    objs.append(make_cylinder("Accessory_Crank_DamperPulley", radius=0.076, depth=0.036, segments=28,
                              axis="Y", location=(0.0, y_acc, zc), bevel=0.004,
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Accessory_Crank_HubShaft", radius=0.024, depth=0.072, segments=18,
                              axis="Y", location=(0.0, yf + 0.048, zc),
                              mat_name="forged_steel", col=col, parent=parent))

    # Генератор Bosch 150A (с жидкостным охлаждением M62TU — слева внизу!)
    objs.append(make_cylinder("Alternator_Housing_Alu", radius=0.068, depth=0.145, segments=24,
                              axis="Y", location=(-0.245, yf - 0.025, 0.365), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Alternator_Copper_Windings", r_outer=0.062, r_inner=0.042,
                                     depth=0.055, segments=24, axis="Y",
                                     location=(-0.245, yf - 0.025, 0.365),
                                     mat_name="copper", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_RotorShaft", radius=0.011, depth=0.088, segments=14,
                              axis="Y", location=(-0.245, yf + 0.052, 0.365),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_Pulley", radius=0.030, depth=0.026, segments=20,
                              axis="Y", location=(-0.245, y_acc, 0.365), bevel=0.003,
                              mat_name="machined_steel", col=col, parent=parent))

    # Насос ГУР Servotronic (слева-выше)
    objs.append(make_cylinder("PowerSteering_Pump_Body", radius=0.046, depth=0.105, segments=20,
                              axis="Y", location=(-0.215, yf - 0.035, 0.485), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Shaft", radius=0.010, depth=0.088, segments=14,
                              axis="Y", location=(-0.215, yf + 0.045, 0.485),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Pulley", radius=0.054, depth=0.018, segments=24,
                              axis="Y", location=(-0.215, y_acc, 0.485), bevel=0.003,
                              mat_name="chassis_black", col=col, parent=parent))

    # Компрессор кондиционера Denso (справа внизу)
    objs.append(make_cylinder("AC_Compressor_Body", radius=0.062, depth=0.170, segments=22,
                              axis="Y", location=(0.225, yf - 0.055, 0.315), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_DriveShaft", radius=0.014, depth=0.085, segments=16,
                              axis="Y", location=(0.225, yf + 0.048, 0.315),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_ClutchPulley", radius=0.056, depth=0.028, segments=24,
                              axis="Y", location=(0.225, y_acc + 0.018, 0.315), bevel=0.003,
                              mat_name="forged_steel", col=col, parent=parent))

    # ВОДЯНОЙ НАСОС V8 (ПО ЦЕНТРУ НАД КВ!) + ВЯЗКОМУФТА + 9-ЛОПАСТНОЙ ВЕНТИЛЯТОР ОХЛАЖДЕНИЯ BMW!
    z_fan = 0.478
    objs.append(make_cylinder("WaterPump_V8_Housing", radius=0.062, depth=0.068, segments=24,
                              axis="Y", location=(0.0, yf + 0.045, z_fan), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Pulley", radius=0.058, depth=0.022, segments=24,
                              axis="Y", location=(0.0, y_acc, z_fan),
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Shaft", radius=0.016, depth=0.072, segments=16,
                              axis="Y", location=(0.0, y_acc + 0.032, z_fan),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Clutch", radius=0.064, depth=0.038, segments=24,
                              axis="Y", location=(0.0, y_acc + 0.068, z_fan), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    for k in range(9):
        a = 2.0 * math.pi * k / 9.0
        objs.append(make_box(f"Viscous_Fan_Blade_{k+1}", size=(0.135, 0.015, 0.038),
                             location=(0.125 * math.cos(a), y_acc + 0.074, z_fan + 0.125 * math.sin(a)),
                             rotation=(0.38, -a, 0.0), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=parent))

    # Поликлиновые ремни V8 (основной + ремень кондиционера)
    serp_pts = [
        (0.0, y_acc, zc - 0.076), (-0.245, y_acc, 0.365 - 0.030), (-0.275, y_acc, 0.368),
        (-0.268, y_acc, 0.485), (-0.215, y_acc, 0.540), (0.0, y_acc, z_fan + 0.058),
        (0.074, y_acc, zc + 0.020),
    ]
    objs.append(make_tube_along_points("Serpentine_Belt_Main", serp_pts, radius=0.009, segments=8,
                                       samples=36, closed=True, mat_name="rubber_black", col=col, parent=parent))
    ac_pts = [
        (0.0, y_acc + 0.018, zc + 0.068), (0.225, y_acc + 0.018, 0.372), (0.280, y_acc + 0.018, 0.315),
        (0.225, y_acc + 0.018, 0.258), (0.0, y_acc + 0.018, zc - 0.068),
    ]
    objs.append(make_tube_along_points("Serpentine_Belt_AC", ac_pts, radius=0.007, segments=8,
                                       samples=24, closed=True, mat_name="rubber_black", col=col, parent=parent))

    # Стартер Bosch 1.8 кВт справа на колоколе сцепления + масляный стакан M62 слева!
    objs.append(make_box("Starter_Bellhousing_MountFlange", size=(0.095, 0.048, 0.095),
                         location=(0.175, S.Y_FLYWHEEL_FACE - 0.010, 0.320), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Starter_Motor_Body", radius=0.042, depth=0.20, segments=20,
                              axis="Y", location=(0.195, S.Y_FLYWHEEL_FACE + 0.075, 0.310), bevel=0.006,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Starter_Solenoid", radius=0.024, depth=0.11, segments=16,
                              axis="Y", location=(0.215, S.Y_FLYWHEEL_FACE + 0.055, 0.354), bevel=0.004,
                              mat_name="machined_steel", col=col, parent=parent))

    # Выносной масляный стакан M62 с чёрной гранёной крышкой + красный щуп масла BMW!
    objs.append(make_cylinder("OilFilter_Housing_M62", radius=0.052, depth=0.155, segments=24,
                              axis="Z", location=(-0.385, 1.72, 0.515), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("OilFilter_Cap_Black", radius=0.054, depth=0.032, segments=16,
                              axis="Z", location=(-0.385, 1.72, 0.602), bevel=0.004,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points("OilFilter_Hoses_ToBlock",
                                       [(-0.385, 1.72, 0.445), (-0.28, 1.68, 0.405), (-0.15, 1.65, 0.385)],
                                       radius=0.012, segments=10, samples=10, mat_name="rubber_black",
                                       col=col, parent=parent))
    objs.append(make_tube_along_points("Oil_Dipstick_Tube",
                                       [(-0.14, 1.56, 0.32), (-0.24, 1.58, 0.54), (-0.26, 1.59, 0.66)],
                                       radius=0.0055, segments=8, samples=10, mat_name="chassis_black",
                                       col=col, parent=parent))
    objs.append(make_hollow_cylinder("Oil_Dipstick_RedPullRing", r_outer=0.016, r_inner=0.009,
                                     depth=0.007, segments=18, axis="Y", location=(-0.26, 1.59, 0.676),
                                     mat_name="dipstick_red", col=col, parent=parent))

    return objs


def _build_cooling_intake_and_bay_peripherals(col, parent):
    """Радиатор V8, диффузор, воздушный фильтр + MAF, бачки ОЖ/ГУР/омывателя, ABS/DSC, ВУТ, DME и салонные фильтры E38."""
    objs = []
    yr = S.Y_RADIATOR  # +2.085 м

    # 1. Широкий алюминиевый радиатор V8 + боковые бачки + пластиковый диффузор вентилятора + конденсор A/C!
    objs.append(make_box("Radiator_Core_Aluminum", size=(0.74, 0.044, 0.40),
                         location=(0.0, yr - 0.035, 0.455), bevel=0.004,
                         mat_name="machined_aluminum", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_EndTank_{tag}", size=(0.056, 0.068, 0.42),
                             location=(side * 0.395, yr - 0.035, 0.455), bevel=0.010,
                             mat_name="trim_black_matte", col=col, parent=parent))
    # Пластиковый кожух-диффузор вокруг вязкомуфты вентилятора (классика BMW E38!)
    objs.append(make_box("Radiator_FanShroud_Top", size=(0.72, 0.115, 0.032),
                         location=(0.0, yr - 0.095, 0.635), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Radiator_FanShroud_Ring", r_outer=0.225, r_inner=0.198,
                                     depth=0.085, segments=32, axis="Y",
                                     location=(0.0, yr - 0.095, 0.478),
                                     mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("AC_Condenser_Core", size=(0.70, 0.022, 0.38),
                         location=(0.0, yr + 0.015, 0.455), bevel=0.003,
                         mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Aux_ElectricFan_Hub", radius=0.052, depth=0.032, segments=20,
                              axis="Y", location=(0.0, yr + 0.038, 0.455),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Aux_ElectricFan_Ring", r_outer=0.165, r_inner=0.152,
                                     depth=0.026, segments=28, axis="Y",
                                     location=(0.0, yr + 0.038, 0.455),
                                     mat_name="trim_black_matte", col=col, parent=parent))

    # Верхний и нижний патрубки охлаждения от V8 к радиатору
    objs.append(make_tube_along_points("Coolant_Upper_Hose",
                                       [(0.04, 1.78, 0.56), (0.24, 1.92, 0.61), (0.37, yr - 0.04, 0.61)],
                                       radius=0.020, segments=12, samples=14, mat_name="rubber_black",
                                       col=col, parent=parent))
    objs.append(make_tube_along_points("Coolant_Lower_Hose",
                                       [(-0.04, 1.78, 0.44), (-0.24, 1.92, 0.34), (-0.37, yr - 0.04, 0.31)],
                                       radius=0.020, segments=12, samples=14, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Впускной тракт V8 слева: корпус воздушного фильтра + ДМРВ (Bosch MAF) + гофра к дросселю V8!
    objs.append(make_box("AirFilter_Box_Housing_L", size=(0.24, 0.32, 0.17),
                         location=(-0.485, 1.84, 0.555), bevel=0.016,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("AirFilter_MountFoot_L", size=(0.12, 0.18, 0.065),
                         location=(-0.495, 1.84, 0.465), bevel=0.006,
                         mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_tube_along_points("AirIntake_FrontSnorkel_L",
                                       [(-0.485, 1.98, 0.605), (-0.42, 2.08, 0.645), (-0.28, 2.12, 0.645)],
                                       radius=0.034, segments=14, samples=10, mat_name="trim_black_matte",
                                       col=col, parent=parent))
    objs.append(make_cylinder("MAF_Sensor_Housing", radius=0.042, depth=0.105, segments=20,
                              axis="X", location=(-0.335, 1.84, 0.615),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points("V8_Throttle_IntakeBoot",
                                       [(-0.285, 1.84, 0.615), (-0.14, 1.86, 0.635), (0.0, 1.79, 0.632)],
                                       radius=0.040, segments=16, samples=14, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 3. Расширительный бачок ОЖ справа (фирменный BMW E38 полупрозрачный бачок с синим антифризом!),
    #    бачок ГУР слева, бачок омывателя справа и блок ABS/DSC!
    objs.append(make_box("Coolant_ExpansionTank_R", size=(0.165, 0.215, 0.155),
                         location=(0.455, 1.78, 0.575), bevel=0.022,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_box("Coolant_Liquid_BMWBlue", size=(0.145, 0.195, 0.078),
                         location=(0.455, 1.78, 0.542), bevel=0.014,
                         mat_name="coolant_bmw_blue", col=col, parent=parent))
    objs.append(make_cylinder("Coolant_ExpansionTank_Cap", radius=0.032, depth=0.026, segments=20,
                              axis="Z", location=(0.455, 1.82, 0.664), bevel=0.004,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Coolant_Tank_MountBracket", size=(0.08, 0.16, 0.075),
                         location=(0.485, 1.78, 0.480), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_tube_along_points("Coolant_Overflow_Hose",
                                       [(0.455, 1.88, 0.620), (0.415, 1.98, 0.625), (0.39, yr - 0.04, 0.625)],
                                       radius=0.008, segments=8, samples=10, mat_name="rubber_black",
                                       col=col, parent=parent))

    # Бачок ГУР (чёрный цилиндрический ATF-бачок BMW слева за воздушным фильтром)
    objs.append(make_cylinder("PowerSteering_Reservoir_L", radius=0.048, depth=0.135, segments=22,
                              axis="Z", location=(-0.475, 1.56, 0.545), bevel=0.008,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Cap", radius=0.030, depth=0.018, segments=18,
                              axis="Z", location=(-0.475, 1.56, 0.620),
                              mat_name="cap_green", col=col, parent=parent))

    # Бачок омывателя (справа за бачком ОЖ) + гидроблок ABS/DSC Bosch 5.7 справа у стакана!
    objs.append(make_box("Washer_FluidTank_R", size=(0.145, 0.175, 0.165),
                         location=(0.565, 1.66, 0.545), bevel=0.018,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("Washer_Tank_CapBlue", radius=0.024, depth=0.018, segments=16,
                              axis="Z", location=(0.565, 1.66, 0.638),
                              mat_name="cap_blue", col=col, parent=parent))

    objs.append(make_box("ABS_DSC_HydroBlock_R", size=(0.115, 0.110, 0.095),
                         location=(0.455, 1.32, 0.545), bevel=0.008,
                         mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_box("ABS_DSC_ElectronicModule", size=(0.110, 0.048, 0.092),
                         location=(0.455, 1.25, 0.545), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("ABS_DSC_MountBracket", size=(0.08, 0.09, 0.08),
                         location=(0.485, 1.32, 0.472), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=parent))
    for kb in range(4):
        objs.append(make_tube_along_points(f"ABS_BrakeLine_{kb+1}",
                                           [(0.435 + kb * 0.014, 1.32, 0.595),
                                            (0.435 + kb * 0.014, 1.24, 0.620),
                                            (0.485, 1.15, 0.585)],
                                           radius=0.0032, segments=6, samples=8,
                                           mat_name="copper", col=col, parent=parent))

    # Клемма прикуривания '+' под капотом BMW (АКБ стоит в багажнике для развесовки 50:50!)
    objs.append(make_box("EngineBay_JumpStart_PosCap", size=(0.052, 0.064, 0.036),
                         location=(0.415, 1.54, 0.645), bevel=0.006,
                         mat_name="badge_red", col=col, parent=parent))
    objs.append(make_box("EngineBay_JumpStart_Mount", size=(0.044, 0.056, 0.14),
                         location=(0.445, 1.54, 0.555), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=parent))

    # 4. ВОДООТВОДНЫЙ КОРОБ (PLENUM, Y = 1.04 .. 1.155): ВУТ + ГТЦ слева, короб DME справа + 2 салонных фильтра E38!
    objs.append(make_cylinder("Brake_VacuumBooster_L", radius=0.118, depth=0.072, segments=26,
                              axis="Y", location=(-0.38, 1.09, 0.680), bevel=0.014,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Brake_MasterCylinder", radius=0.022, depth=0.115, segments=16,
                              axis="Y", location=(-0.38, 1.175, 0.680),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Brake_FluidReservoir", size=(0.075, 0.115, 0.068),
                         location=(-0.38, 1.175, 0.732), bevel=0.010,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("Brake_FluidCap_Yellow", radius=0.022, depth=0.016, segments=16,
                              axis="Z", location=(-0.38, 1.195, 0.772),
                              mat_name="cap_yellow", col=col, parent=parent))

    # Герметичный короб ЭБУ Bosch DME M5.2 / ME7.2 справа в plenum + 2 фирменных корпуса микрофильтров салона E38!
    objs.append(make_box("ECU_DME_Box_R", size=(0.24, 0.135, 0.115),
                         location=(0.42, 1.095, 0.675), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Cabin_Microfilter_Housing_{tag}", size=(0.30, 0.125, 0.072),
                             location=(side * 0.45, 1.085, 0.780), bevel=0.010,
                             mat_name="trim_black_matte", col=col, parent=parent))

    # Распорка жёсткости между стаканами стоек / задняя полка щита + жгут проводки V8
    objs.append(make_tube_along_points("Engine_Harness_Main",
                                       [(0.42, 1.15, 0.66), (0.20, 1.24, 0.66), (0.0, 1.25, 0.66),
                                        (-0.20, 1.24, 0.66), (-0.42, 1.15, 0.66)],
                                       radius=0.012, segments=10, samples=16, mat_name="rubber_black",
                                       col=col, parent=parent))
    return objs


def build_engine_bay(root_parent):
    col = get_or_create_collection("06_Engine_V8_M62B44_Externals")
    _build_v8_covers_intake_exhaust_timing(col, root_parent)
    _build_cooling_intake_and_bay_peripherals(col, root_parent)
