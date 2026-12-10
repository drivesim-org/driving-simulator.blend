# -*- coding: utf-8 -*-
"""
Полное навесное оборудование продольного 54° V6 ECOTEC (X25XE, 2.5L 24V, 170 л.с.) и подкапотное
пространство Opel Omega B2 (1999 Facelift):
- Две ребристые клапанные крышки V6 (L + R под ±27°) + маслозаливная горловина + модуль зажигания DIS;
- Знаменитый верхний МНОГОТРУБНЫЙ впускной коллектор OPEL DUAL-RAM V6 (две продольные алюминиевые
  ресиверные камеры + заслонка Dual-Ram + 6 дуговых трубчатых ранеров поверх развала V6!) +
  фирменная табличка 'OPEL ECOTEC · V6 2.5 24V' и реальная 3D-эмблема OPEL BLITZ!
- 2 топливные рампы + 6 форсунок + дроссельный узел + ДВА выпускных коллектора по бокам V6 (по 3 патрубка!);
- Передние крышки зубчатого ремня ГРМ V6, привод навесного (генератор, насос ГУР, компрессор A/C,
  водяная помпа, поликлиновой ремень);
- Алюминиевый радиатор ОЖ V6 с 2 электровентиляторами, конденсор A/C, патрубки ОЖ,
  полупрозрачный расширительный бачок с розовым антифризом GM/Opel Dex-Cool,
  АКБ 12V в переднем левом углу отсека, корпус воздушного фильтра справа + ДМРВ Bosch,
  бачок ГУР, бачок омывателя, гидроблок ABS/TC Bosch 5.3, ВУТ+ГТЦ и короб ЭБУ Bosch Motronic!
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
from build_body import build_opel_blitz_3d


def _build_v6_dual_ram_covers_exhaust_timing(col, parent):
    """Клапанные крышки V6, многотрубный впуск Opel Dual-Ram V6 с шильдиком и 3D-молнией, 2 выпускных коллектора и навесное."""
    objs = []
    zc = S.Z_CRANK                                    # 0.340 м
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)  # +1.3795 м
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR        # 0.389 м
    yf = S.Y_BLOCK_FRONT                              # +1.574 м
    s_deck = S.ENG_BLOCK_HEIGHT                       # 0.206 м

    # 1. ДВЕ КЛАПАННЫЕ КРЫШКИ V6 (L и R под ±27°!) + ДВА ВЫПУСКНЫХ КОЛЛЕКТОРА ПО БОКАМ V6!
    for side, btag, y_list in [(-1, "L", S.Y_CYLS_L), (1, "R", S.Y_CYLS_R)]:
        rot_bank = (0.0, side * S.ENG_BANK_ANGLE, 0.0)
        xvc, zvc = _bank_vec(side, s_deck + 0.124)
        objs.append(make_box(f"Engine_V6_ValveCover_{btag}", size=(0.162, blk_len + 0.012, 0.042),
                             location=(xvc, y_mid, zvc), rotation=rot_bank, bevel=0.011,
                             mat_name="valve_cover_black", col=col, parent=parent))
        # Декоративные серебристые продольные рёбра поверх клапанной крышки
        for dp_r in [-0.042, 0.042]:
            xr_v, zr_v = _bank_vec(side, s_deck + 0.146, dist_perp=dp_r)
            objs.append(make_box(f"Engine_V6_ValveCoverRib_{btag}_{int(dp_r*1000)}",
                                 size=(0.012, blk_len - 0.03, 0.008),
                                 location=(xr_v, y_mid, zr_v), rotation=rot_bank, bevel=0.002,
                                 mat_name="cast_aluminum", col=col, parent=parent))
        # Маслозаливная горловина на передней части левой клапанной крышки (как у реального X25XE!)
        if side < 0:
            xo, zo = _bank_vec(side, s_deck + 0.160)
            objs.append(make_cylinder("Engine_V6_OilFillerCap", radius=0.025, depth=0.026, segments=22,
                                      axis="Z", location=(xo, y_list[0] + 0.01, zo), rotation=rot_bank,
                                      bevel=0.004, mat_name="cap_yellow", col=col, parent=parent))

        # ДВА ВЫПУСКНЫХ КОЛЛЕКТОРА V6 (по 3 патрубка с наружной стороны каждой ГБЦ + коллектор + выход к даунпайпу!)
        xm_col, zm_col = _bank_vec(side, s_deck + 0.042, dist_perp=side * 0.135)
        objs.append(make_cylinder(f"Exhaust_V6_ManifoldCollector_{btag}", radius=0.028, depth=0.29, segments=18,
                                  axis="Y", location=(xm_col, y_mid - 0.015, zm_col), bevel=0.008,
                                  mat_name="exhaust_cast_iron", col=col, parent=parent))
        for idx, yc in enumerate(y_list):
            xr0, zr0 = _bank_vec(side, s_deck + 0.042, dist_perp=side * 0.078)
            objs.append(make_tube_along_points(
                f"Exhaust_V6_ManifoldRunner_{btag}_{idx+1}",
                [(xr0, yc, zr0), (xm_col, yc - 0.01, zm_col)],
                radius=0.019, segments=12, samples=6, mat_name="exhaust_cast_iron",
                col=col, parent=parent
            ))
        # Выходной патрубок коллектора -> стыкуется ровно с Exhaust_V6_Downpipe_L/R на (side*0.285, 1.24, 0.41)!
        objs.append(make_tube_along_points(
            f"Exhaust_V6_ManifoldOutlet_{btag}",
            [(xm_col, y_list[-1] - 0.02, zm_col), (side * 0.285, 1.24, 0.41)],
            radius=0.025, segments=14, samples=8, mat_name="exhaust_cast_iron",
            col=col, parent=parent
        ))

    # 2. ЗНАМЕНИТЫЙ ВЕРХНИЙ МНОГОТРУБНЫЙ ВПУСКНОЙ КОЛЛЕКТОР OPEL DUAL-RAM V6 (X25XE)!
    # Нижний алюминиевый делитель в развале 54° V6 + 2 топливные рампы с 6 форсунками!
    objs.append(make_box("Engine_V6_LowerIntakeDivider", size=(0.175, blk_len - 0.02, 0.056),
                         location=(0.0, y_mid, 0.638), bevel=0.014,
                         mat_name="cast_aluminum", col=col, parent=parent))
    for side, btag, y_list in [(-1, "L", S.Y_CYLS_L), (1, "R", S.Y_CYLS_R)]:
        objs.append(make_cylinder(f"Engine_V6_FuelRail_{btag}", radius=0.010, depth=0.30, segments=14,
                                  axis="Y", location=(side * 0.095, y_mid, 0.668),
                                  mat_name="machined_aluminum", col=col, parent=parent))
        for idx, yc in enumerate(y_list):
            objs.append(make_cylinder(f"Engine_V6_FuelInjector_{btag}_{idx+1}", radius=0.0075, depth=0.044,
                                      segments=12, axis="Z", location=(side * 0.088, yc, 0.642),
                                      rotation=(0.0, side * 0.35, 0.0), mat_name="wire_blue",
                                      col=col, parent=parent))

    # Две фирменные продольные алюминиевые ресиверные трубы Dual-Ram V6 (L и R на Z = 0.720!)
    for side, btag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"DualRam_V6_PlenumTube_{btag}", radius=0.036, depth=0.415, segments=22,
                                  axis="Y", location=(side * 0.102, y_mid + 0.015, 0.718), bevel=0.010,
                                  mat_name="dual_ram_aluminum", col=col, parent=parent))
    # Передний соединительный мостик с резонансной заслонкой Opel Dual-Ram + вакуумный актуатор!
    objs.append(make_box("DualRam_V6_ResonanceValveBody", size=(0.245, 0.078, 0.068),
                         location=(0.0, yf + 0.018, 0.718), bevel=0.014,
                         mat_name="dual_ram_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("DualRam_V6_VacuumActuator", radius=0.024, depth=0.048, segments=18,
                              axis="X", location=(-0.155, yf + 0.018, 0.722), bevel=0.005,
                              mat_name="trim_black_matte", col=col, parent=parent))
    # Задний перепускной мостик Dual-Ram + блок зажигания DIS на заднем торце V6!
    objs.append(make_box("DualRam_V6_RearBridge", size=(0.225, 0.056, 0.062),
                         location=(0.0, S.Y_BLOCK_REAR + 0.015, 0.716), bevel=0.012,
                         mat_name="dual_ram_aluminum", col=col, parent=parent))
    objs.append(make_box("Engine_V6_DIS_CoilPack", size=(0.145, 0.056, 0.072),
                         location=(0.0, S.Y_BLOCK_REAR - 0.018, 0.652), bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=parent))

    # ШЕСТЬ ВЫРАЗИТЕЛЬНЫХ ЛИТЫХ АЛЮМИНИЕВЫХ ВПУСКНЫХ РАНЕРОВ DUAL-RAM V6 (перекидываются дугами через верх и по бокам!)
    for idx in range(3):
        yc_r = S.Y_CYLS_R[idx]
        yc_l = S.Y_CYLS_L[idx]
        # Ранер от левого ресивера к правому цилиндру (выступающие алюминиевые трубы по бокам таблички!)
        objs.append(make_tube_along_points(
            f"DualRam_IntakeRunner_R{idx+1}",
            [(-0.130, yc_r, 0.720), (-0.045, yc_r, 0.750), (0.125, yc_r, 0.732), (0.088, yc_r, 0.648)],
            radius=0.022, segments=14, samples=12, mat_name="dual_ram_aluminum", col=col, parent=parent
        ))
        # Ранер от правого ресивера к левому цилиндру
        objs.append(make_tube_along_points(
            f"DualRam_IntakeRunner_L{idx+1}",
            [( 0.130, yc_l, 0.720), ( 0.045, yc_l, 0.750), (-0.125, yc_l, 0.732), (-0.088, yc_l, 0.648)],
            radius=0.022, segments=14, samples=12, mat_name="dual_ram_aluminum", col=col, parent=parent
        ))

    # ФИРМЕННАЯ ПЛИТА-ШИЛЬДИК 'OPEL ECOTEC · V6 2.5 24V' + РЕАЛЬНАЯ 3D-ЭМБЛЕМА OPEL BLITZ В ВЕРХНЕМ МЕДАЛЬОНЕ!
    objs.append(make_box("DualRam_V6_PlaqueBase", size=(0.245, 0.315, 0.016),
                         location=(0.0, y_mid + 0.005, 0.758), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    badge = make_box("DualRam_V6_BadgePlate", size=(0.228, 0.295, 0.006),
                     location=(0.0, y_mid + 0.005, 0.768), bevel=0.002,
                     mat_name="ecotec_v6_badge", col=col, parent=parent)
    assign_planar_uv(badge.data, axis="Z", flip_x=True, flip_y=True)
    objs.append(badge)
    # Реальная хромированная 3D-эмблема Opel Blitz строго в верхнем круглом медальоне таблички (flip_y=True -> -Y)!
    _, eng_bl = build_opel_blitz_3d(
        "Engine_DualRam_OpelBlitz", radius=0.024, depth=0.007, axis="Z", face_sign=1,
        col=col, parent=parent, backing=True, location=(0.0, y_mid - 0.080, 0.773)
    )
    objs.extend(eng_bl)

    # Передний дроссельный узел V6 (справа-спереди от Dual-Ram — к корпусу фильтра справа!)
    objs.append(make_cylinder("Engine_V6_ThrottleBody", radius=0.042, depth=0.078, segments=22,
                              axis="Y", location=(0.075, yf + 0.078, 0.714), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))

    # 3. СЪЁМНЫЕ ПЕРЕДНИЕ КРЫШКИ ЗУБЧАТОГО РЕМНЯ ГРМ V6 (скрываются на разрезе 15_engine_cutaway!)
    y_cov = yf + 0.038
    objs.append(make_box("Timing_V6_LowerCover", size=(0.225, 0.036, 0.190),
                         location=(0.0, y_cov, zc + 0.072), bevel=0.010,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for side, btag in [(-1, "L"), (1, "R")]:
        xc, zc_u = _bank_vec(side, s_deck + 0.080)
        objs.append(make_box(f"Timing_V6_UpperCover_{btag}", size=(0.158, 0.036, 0.125),
                             location=(xc, y_cov, zc_u), rotation=(0.0, side * S.ENG_BANK_ANGLE, 0.0),
                             bevel=0.009, mat_name="trim_black_matte", col=col, parent=parent))

    # 4. НАВЕСНОЕ ОБОРУДОВАНИЕ V6 (генератор, насос ГУР, компрессор A/C, водяная помпа, поликлиновой ремень!)
    y_acc = yf + 0.086  # +1.660 м
    objs.append(make_box("Engine_Left_AccessoryBracket", size=(0.145, 0.125, 0.175),
                         location=(-0.165, yf - 0.030, 0.375), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Engine_Right_AccessoryBracket", size=(0.145, 0.125, 0.175),
                         location=(0.165, yf - 0.030, 0.365), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))

    objs.append(make_cylinder("Accessory_Crank_DamperPulley", radius=0.072, depth=0.034, segments=28,
                              axis="Y", location=(0.0, y_acc, zc), bevel=0.004,
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Accessory_Crank_HubShaft", radius=0.022, depth=0.070, segments=18,
                              axis="Y", location=(0.0, yf + 0.048, zc),
                              mat_name="forged_steel", col=col, parent=parent))

    # Генератор Bosch 120A (справа-сверху)
    objs.append(make_cylinder("Alternator_Housing_Alu", radius=0.064, depth=0.140, segments=24,
                              axis="Y", location=(0.220, yf - 0.025, 0.455), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Alternator_Copper_Windings", r_outer=0.058, r_inner=0.040,
                                     depth=0.052, segments=24, axis="Y",
                                     location=(0.220, yf - 0.025, 0.455),
                                     mat_name="copper", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_RotorShaft", radius=0.010, depth=0.088, segments=14,
                              axis="Y", location=(0.220, yf + 0.050, 0.455),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_Pulley", radius=0.028, depth=0.024, segments=20,
                              axis="Y", location=(0.220, y_acc, 0.455), bevel=0.003,
                              mat_name="machined_steel", col=col, parent=parent))

    # Насос ГУР (слева-сверху)
    objs.append(make_cylinder("PowerSteering_Pump_Body", radius=0.044, depth=0.105, segments=20,
                              axis="Y", location=(-0.195, yf - 0.030, 0.465), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Shaft", radius=0.010, depth=0.088, segments=14,
                              axis="Y", location=(-0.195, yf + 0.045, 0.465),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Pulley", radius=0.052, depth=0.018, segments=24,
                              axis="Y", location=(-0.195, y_acc, 0.465), bevel=0.003,
                              mat_name="chassis_black", col=col, parent=parent))

    # Компрессор кондиционера Harrison/Delphi (справа внизу)
    objs.append(make_cylinder("AC_Compressor_Body", radius=0.058, depth=0.165, segments=22,
                              axis="Y", location=(0.205, yf - 0.050, 0.310), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_DriveShaft", radius=0.013, depth=0.082, segments=16,
                              axis="Y", location=(0.205, yf + 0.045, 0.310),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_ClutchPulley", radius=0.054, depth=0.026, segments=24,
                              axis="Y", location=(0.205, y_acc, 0.310), bevel=0.003,
                              mat_name="forged_steel", col=col, parent=parent))

    # Водяной насос V6 по центру над КВ (у Omega B электровентиляторы стоят на радиаторе!)
    objs.append(make_cylinder("WaterPump_V6_Housing", radius=0.054, depth=0.062, segments=24,
                              axis="Y", location=(0.0, yf + 0.045, 0.468), bevel=0.007,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("WaterPump_V6_Pulley", radius=0.048, depth=0.020, segments=24,
                              axis="Y", location=(0.0, y_acc, 0.468),
                              mat_name="chassis_black", col=col, parent=parent))

    # Поликлиновой ремень навесного V6
    serp_pts = [
        (0.0, y_acc, zc - 0.072), (-0.195, y_acc, 0.415), (-0.248, y_acc, 0.465),
        (-0.195, y_acc, 0.518), (0.0, y_acc, 0.516), (0.220, y_acc, 0.484),
        (0.258, y_acc, 0.310), (0.205, y_acc, 0.256),
    ]
    objs.append(make_tube_along_points("Serpentine_Belt_V6", serp_pts, radius=0.0085, segments=8,
                                       samples=40, closed=True, mat_name="rubber_black", col=col, parent=parent))

    # Стартер Bosch справа на колоколе сцепления + масляный фильтр + жёлтый щуп масла Opel!
    objs.append(make_box("Starter_Bellhousing_MountFlange", size=(0.092, 0.048, 0.090),
                         location=(0.165, S.Y_FLYWHEEL_FACE - 0.010, 0.315), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Starter_Motor_Body", radius=0.040, depth=0.19, segments=20,
                              axis="Y", location=(0.185, S.Y_FLYWHEEL_FACE + 0.070, 0.305), bevel=0.006,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Starter_Solenoid", radius=0.022, depth=0.10, segments=16,
                              axis="Y", location=(0.205, S.Y_FLYWHEEL_FACE + 0.050, 0.348), bevel=0.004,
                              mat_name="machined_steel", col=col, parent=parent))

    objs.append(make_cylinder("OilFilter_Cartridge_V6", radius=0.042, depth=0.115, segments=22,
                              axis="Z", location=(-0.155, 1.44, 0.315), rotation=(0.0, -0.35, 0.0),
                              bevel=0.006, mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_tube_along_points("Oil_Dipstick_Tube",
                                       [(-0.11, 1.42, 0.32), (-0.19, 1.48, 0.56), (-0.21, 1.50, 0.68)],
                                       radius=0.0052, segments=8, samples=10, mat_name="chassis_black",
                                       col=col, parent=parent))
    objs.append(make_hollow_cylinder("Oil_Dipstick_YellowRing", r_outer=0.015, r_inner=0.0085,
                                     depth=0.007, segments=18, axis="Y", location=(-0.21, 1.50, 0.694),
                                     mat_name="dipstick_yellow", col=col, parent=parent))

    return objs


def _build_cooling_intake_and_bay_peripherals(col, parent):
    """Радиатор V6 с 2 электровентиляторами, воздушный фильтр справа, АКБ слева, бачок ОЖ Dex-Cool, ABS, ВУТ, ЭБУ."""
    objs = []
    yr = S.Y_RADIATOR  # +2.045 м

    # 1. Алюминиевый радиатор V6 + боковые бачки + ДВА ЭЛЕКТРОВЕНТИЛЯТОРА (фирменная схема Omega B V6!) + конденсор A/C
    objs.append(make_box("Radiator_Core_Aluminum", size=(0.72, 0.044, 0.39),
                         location=(0.0, yr - 0.032, 0.445), bevel=0.004,
                         mat_name="machined_aluminum", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_EndTank_{tag}", size=(0.056, 0.066, 0.41),
                             location=(side * 0.385, yr - 0.032, 0.445), bevel=0.010,
                             mat_name="trim_black_matte", col=col, parent=parent))
        # Два электровентилятора охлаждения радиатора (L/R)
        xfan = side * 0.175
        objs.append(make_hollow_cylinder(f"Radiator_ElecFan_Shroud_{tag}", r_outer=0.158, r_inner=0.144,
                                         depth=0.048, segments=28, axis="Y",
                                         location=(xfan, yr - 0.076, 0.445),
                                         mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_cylinder(f"Radiator_ElecFan_Hub_{tag}", radius=0.044, depth=0.042, segments=20,
                                  axis="Y", location=(xfan, yr - 0.074, 0.445),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        for kb in range(7):
            a = 2.0 * math.pi * kb / 7.0
            objs.append(make_box(f"Radiator_ElecFan_Blade_{tag}_{kb+1}", size=(0.105, 0.012, 0.028),
                                 location=(xfan + 0.092 * math.cos(a), yr - 0.074, 0.445 + 0.092 * math.sin(a)),
                                 rotation=(0.35, -a, 0.0), bevel=0.002,
                                 mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_box(f"Radiator_ElecFan_Strut_{tag}", size=(0.30, 0.018, 0.020),
                             location=(xfan, yr - 0.068, 0.445),
                             mat_name="trim_black_matte", col=col, parent=parent))

    objs.append(make_box("AC_Condenser_Core", size=(0.68, 0.022, 0.37),
                         location=(0.0, yr + 0.016, 0.445), bevel=0.003,
                         mat_name="machined_aluminum", col=col, parent=parent))

    # Патрубки охлаждения от V6 к радиатору
    objs.append(make_tube_along_points("Coolant_Upper_Hose",
                                       [(0.04, 1.62, 0.56), (0.24, 1.84, 0.60), (0.36, yr - 0.04, 0.60)],
                                       radius=0.019, segments=12, samples=14, mat_name="rubber_black",
                                       col=col, parent=parent))
    objs.append(make_tube_along_points("Coolant_Lower_Hose",
                                       [(-0.04, 1.62, 0.44), (-0.24, 1.84, 0.33), (-0.36, yr - 0.04, 0.30)],
                                       radius=0.019, segments=12, samples=14, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Впускной тракт V6 справа: корпус воздушного фильтра + ДМРВ (Bosch MAF) + впускная труба к дросселю Dual-Ram!
    objs.append(make_box("AirFilter_Box_Housing_R", size=(0.22, 0.30, 0.165),
                         location=(0.455, 1.78, 0.550), bevel=0.016,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("AirFilter_MountFoot_R", size=(0.12, 0.18, 0.065),
                         location=(0.465, 1.78, 0.458), bevel=0.006,
                         mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_tube_along_points("AirIntake_FrontSnorkel_R",
                                       [(0.455, 1.92, 0.595), (0.40, 2.02, 0.630), (0.26, 2.06, 0.630)],
                                       radius=0.032, segments=14, samples=10, mat_name="trim_black_matte",
                                       col=col, parent=parent))
    objs.append(make_cylinder("MAF_Sensor_Housing", radius=0.040, depth=0.100, segments=20,
                              axis="X", location=(0.315, 1.78, 0.620),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points("V6_Throttle_IntakeBoot",
                                       [(0.268, 1.78, 0.620), (0.165, 1.74, 0.690), (0.075, 1.66, 0.714)],
                                       radius=0.038, segments=16, samples=14, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 3. АКБ 12V 74Ah в переднем левом углу подкапотного пространства (аутентичная компоновка Opel Omega B!)
    objs.append(make_box("Battery_Tray_L", size=(0.24, 0.28, 0.022),
                         location=(-0.475, 1.76, 0.452), bevel=0.005,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Battery_Main_12V_Case", size=(0.185, 0.265, 0.185),
                         location=(-0.475, 1.76, 0.552), bevel=0.010,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Battery_TopCover_Opel", size=(0.188, 0.268, 0.022),
                         location=(-0.475, 1.76, 0.646), bevel=0.005,
                         mat_name="gloss_black", col=col, parent=parent))
    objs.append(make_cylinder("Battery_Post_Pos", radius=0.010, depth=0.024, segments=14,
                              axis="Z", location=(-0.415, 1.67, 0.664),
                              mat_name="badge_red", col=col, parent=parent))
    objs.append(make_cylinder("Battery_Post_Neg", radius=0.010, depth=0.024, segments=14,
                              axis="Z", location=(-0.415, 1.85, 0.664),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_tube_along_points("Battery_PosCable",
                                       [(-0.415, 1.67, 0.664), (-0.36, 1.56, 0.62), (-0.32, 1.24, 0.58)],
                                       radius=0.008, segments=8, samples=10, mat_name="wire_red",
                                       col=col, parent=parent))

    # Расширительный бачок ОЖ слева у левого стакана с розовым антифризом GM/Opel Dex-Cool!
    objs.append(make_box("Coolant_ExpansionTank_L", size=(0.155, 0.195, 0.140),
                         location=(-0.445, 1.48, 0.585), bevel=0.022,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_box("Coolant_Liquid_GMPink", size=(0.135, 0.175, 0.072),
                         location=(-0.445, 1.48, 0.555), bevel=0.014,
                         mat_name="coolant_gm_pink", col=col, parent=parent))
    objs.append(make_cylinder("Coolant_ExpansionTank_Cap", radius=0.030, depth=0.026, segments=20,
                              axis="Z", location=(-0.445, 1.50, 0.666), bevel=0.004,
                              mat_name="cap_yellow", col=col, parent=parent))
    objs.append(make_box("Coolant_Tank_MountBracket", size=(0.08, 0.14, 0.085),
                         location=(-0.475, 1.48, 0.485), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_tube_along_points("Coolant_Overflow_Hose",
                                       [(-0.445, 1.57, 0.618), (-0.38, 1.86, 0.618), (-0.36, yr - 0.04, 0.610)],
                                       radius=0.008, segments=8, samples=12, mat_name="rubber_black",
                                       col=col, parent=parent))

    # Бачок ГУР справа за фильтром + бачок омывателя + гидроблок ABS/TC Bosch 5.3!
    objs.append(make_cylinder("PowerSteering_Reservoir_R", radius=0.044, depth=0.125, segments=22,
                              axis="Z", location=(0.435, 1.52, 0.545), bevel=0.008,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Cap", radius=0.028, depth=0.018, segments=18,
                              axis="Z", location=(0.435, 1.52, 0.615),
                              mat_name="cap_green", col=col, parent=parent))
    objs.append(make_box("Washer_FluidTank_R", size=(0.135, 0.165, 0.155),
                         location=(0.535, 1.62, 0.535), bevel=0.018,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("Washer_Tank_CapBlue", radius=0.024, depth=0.018, segments=16,
                              axis="Z", location=(0.535, 1.62, 0.622),
                              mat_name="cap_blue", col=col, parent=parent))

    objs.append(make_box("ABS_TC_HydroBlock_R", size=(0.112, 0.105, 0.092),
                         location=(0.435, 1.26, 0.540), bevel=0.008,
                         mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_box("ABS_TC_ElectronicModule", size=(0.108, 0.046, 0.088),
                         location=(0.435, 1.19, 0.540), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("ABS_TC_MountBracket", size=(0.08, 0.09, 0.085),
                         location=(0.465, 1.26, 0.465), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=parent))
    for kb in range(4):
        objs.append(make_tube_along_points(f"ABS_BrakeLine_{kb+1}",
                                           [(0.415 + kb * 0.014, 1.26, 0.588),
                                            (0.415 + kb * 0.014, 1.18, 0.615),
                                            (0.465, 1.09, 0.580)],
                                           radius=0.0032, segments=6, samples=8,
                                           mat_name="copper", col=col, parent=parent))

    # 4. ВОДООТВОДНЫЙ КОРОБ (PLENUM, Y = 0.975 .. 1.095): ВУТ+ГТЦ слева, короб ЭБУ Bosch Motronic справа!
    objs.append(make_cylinder("Brake_VacuumBooster_L", radius=0.115, depth=0.072, segments=26,
                              axis="Y", location=(-0.36, 1.03, 0.680), bevel=0.014,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Brake_MasterCylinder", radius=0.022, depth=0.115, segments=16,
                              axis="Y", location=(-0.36, 1.115, 0.680),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Brake_FluidReservoir", size=(0.074, 0.112, 0.068),
                         location=(-0.36, 1.115, 0.730), bevel=0.010,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("Brake_FluidCap_Yellow", radius=0.022, depth=0.016, segments=16,
                              axis="Z", location=(-0.36, 1.135, 0.770),
                              mat_name="cap_yellow", col=col, parent=parent))

    objs.append(make_box("ECU_Motronic_Box_R", size=(0.23, 0.132, 0.112),
                         location=(0.40, 1.035, 0.675), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Cabin_PollenFilter_Housing", size=(0.34, 0.120, 0.072),
                         location=(0.32, 1.030, 0.778), bevel=0.010,
                         mat_name="trim_black_matte", col=col, parent=parent))

    objs.append(make_tube_along_points("Engine_Harness_Main",
                                       [(0.40, 1.09, 0.66), (0.20, 1.18, 0.66), (0.0, 1.19, 0.66),
                                        (-0.20, 1.18, 0.66), (-0.40, 1.09, 0.66)],
                                       radius=0.012, segments=10, samples=16, mat_name="rubber_black",
                                       col=col, parent=parent))
    return objs


def build_engine_bay(root_parent):
    col = get_or_create_collection("06_Engine_V6_X25XE_Externals")
    _build_v6_dual_ram_covers_exhaust_timing(col, root_parent)
    _build_cooling_intake_and_bay_peripherals(col, root_parent)
