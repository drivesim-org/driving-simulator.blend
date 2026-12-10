# -*- coding: utf-8 -*-
"""
Подкапотное пространство и навесное оборудование BMW 530d E39 (R6 M57D30 Common Rail, 193 л.с.):
- Ребристая пластиковая крышка двигателя 'BMW 530d · Common Rail' с продольными рёбрами и 3D-эмблемой BMW;
- Цепной привод ГРМ спереди блока + ТНВД высокого давления Bosch CP1 с магистралью в рампу Common Rail;
- Навесное: демпфер КВ, вискомуфта с 9-лопастным вентилятором, генератор Bosch 150A, насос ГУР, компрессор A/C;
- Правый борт (+X): 6-канальный чугунный выпускной коллектор + турбокомпрессор Garrett GT2556V (VNT)
  с актуатором и маслоподачей + корпус воздушного фильтра и ДМРВ (MAF);
- Левый борт (-X): 6-канальный пластиковый впускной коллектор M57 + клапан EGR, маслостакан, красный щуп,
  топливный фильтр, расширительный бачок ОЖ с синим антифризом BMW, бачок ГУР, гидроблок ABS/DSC Bosch;
- Спереди: основной радиатор ОЖ, конденсор A/C, электровентилятор + ПЕРЕДНИЙ ИНТЕРКУЛЕР FMIC с трубами наддува;
- У моторного щита: 2 фирменных короба салонных микрофильтров BMW E39 (L/R) и ВУТ+ГТЦ!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, make_helical_gear, make_bmw_roundel, assign_planar_uv,
)


def _build_m57_covers_chain_and_accessories(col, parent):
    """Клапанная крышка, ребристая крышка 'BMW 530d · Common Rail', цепь ГРМ, ТНВД CP1 и навесное."""
    objs = []
    zc = S.Z_CRANK
    z_head_top = zc + S.ENG_BLOCK_HEIGHT + 0.133  # 0.691 м
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)  # 1.5225
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR        # 0.585
    yf = S.Y_BLOCK_FRONT                              # 1.815

    # 1. Чёрная пластиковая клапанная крышка M57D30 (интегрирована с воздушным трактом)
    objs.append(make_box("Engine_ValveCover_M57", size=(0.228, blk_len + 0.012, 0.044),
                         location=(0.0, y_mid, z_head_top + 0.022), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=parent))

    # 2. ФИРМЕННАЯ ДЛИННАЯ РЕБРИСТАЯ КРЫШКА ДВИГАТЕЛЯ 'BMW 530d · Common Rail' (чётко под капотом E39!)
    # Низкая и аккуратная (верх на Z=0.775, капот в зоне Y=1.52..1.85 на Z=0.88..0.84 -> 65+ мм чистого запаса!)
    objs.append(make_box("Engine_Acoustic_Cover_BMW530d", size=(0.355, 0.615, 0.030),
                         location=(-0.018, y_mid + 0.01, z_head_top + 0.056), bevel=0.012, bevel_segs=3,
                         mat_name="trim_black_matte", col=col, parent=parent))
    # 6 продольных рельефных рёбер по стороне -X (строго совпадают с текстурой при flip_x=True, НЕ перекрывают надпись!)
    for ir in range(6):
        rx = -0.046 - ir * 0.018
        objs.append(make_box(f"Engine_Cover_LongRib_{ir+1}", size=(0.006, 0.475, 0.009),
                             location=(rx, y_mid + 0.01, z_head_top + 0.075), bevel=0.002,
                             mat_name="alloy_silver", col=col, parent=parent))
    # Декоративная табличка с текстурой 'BMW 530d · Common Rail' (читается прямо спереди при flip_x=True, flip_y=True!)
    badge = make_box("Engine_Cover_M57_Plate", size=(0.320, 0.560, 0.005),
                     location=(-0.018, y_mid + 0.01, z_head_top + 0.073), bevel=0.002,
                     mat_name="engine_cover_m57", col=col, parent=parent)
    assign_planar_uv(badge.data, axis="Z", flip_x=True, flip_y=True)
    objs.append(badge)
    # Объёмная 3D-эмблема BMW ровно на месте логотипа на крышке + заливная крышка масла BMW!
    objs.append(make_bmw_roundel("Engine_Cover_BMW_Roundel", radius=0.040, thickness=0.005,
                                 location=(0.050, y_mid - 0.144, z_head_top + 0.077),
                                 col=col, parent=parent))
    objs.append(make_cylinder("Engine_OilFiller_Neck", radius=0.032, depth=0.024, segments=22,
                              axis="Z", location=(-0.085, yf - 0.045, z_head_top + 0.076), bevel=0.004,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Engine_OilFiller_CapGrip", size=(0.054, 0.018, 0.012),
                         location=(-0.085, yf - 0.045, z_head_top + 0.090), bevel=0.003,
                         mat_name="gloss_black", col=col, parent=parent))

    # 3. ЦЕПНОЙ ПРИВОД ГРМ BMW M57 + ТНВД ВЫСОКОГО ДАВЛЕНИЯ BOSCH CP1 (спереди блока Y = +1.835!)
    y_ch = yf + 0.022
    z_cam = zc + S.ENG_BLOCK_HEIGHT + 0.117
    objs.append(make_helical_gear("Timing_Crank_Sprocket", teeth=20, pitch_radius=0.030, width=0.022,
                                  bore_radius=0.018, helix_deg=0.0, axis="Y",
                                  location=(0.0, y_ch, zc), mat_name="forged_steel",
                                  col=col, parent=parent, slices=1))
    for xc, ctag in [(-0.044, "In"), (0.044, "Ex")]:
        objs.append(make_helical_gear(f"Timing_Cam_Sprocket_{ctag}", teeth=34, pitch_radius=0.040, width=0.020,
                                      bore_radius=0.012, helix_deg=0.0, axis="Y",
                                      location=(xc, y_ch, z_cam), mat_name="forged_steel",
                                      col=col, parent=parent, slices=1))
    # ТНВД Bosch CP1 Common Rail (стоит спереди слева на блоке и приводится цепью ГРМ!)
    objs.append(make_cylinder("Bosch_CP1_HPFP_Body", radius=0.044, depth=0.115, segments=22,
                              axis="Y", location=(-0.115, yf - 0.065, zc + 0.175), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_helical_gear("Bosch_CP1_Sprocket", teeth=26, pitch_radius=0.036, width=0.020,
                                  bore_radius=0.012, helix_deg=0.0, axis="Y",
                                  location=(-0.115, y_ch, zc + 0.175), mat_name="machined_steel",
                                  col=col, parent=parent, slices=1))
    # Стальная трубка ВД от ТНВД CP1 вверх в топливную рампу Common Rail!
    objs.append(make_tube_along_points(
        "Bosch_CP1_To_CommonRail_Pipe",
        [(-0.115, yf - 0.065, zc + 0.218), (-0.125, yf - 0.055, zc + 0.295), (-0.108, yf - 0.025, zc + 0.360)],
        radius=0.0048, segments=8, samples=10, mat_name="machined_steel", col=col, parent=parent
    ))
    # Двойная цепь ГРМ + алюминиевая передняя крышка цепи
    ch_pts = [
        (-0.044, y_ch, z_cam + 0.040), (0.044, y_ch, z_cam + 0.040), (0.072, y_ch, z_cam - 0.015),
        (0.032, y_ch, zc), (0.0, y_ch, zc - 0.032), (-0.034, y_ch, zc + 0.012),
        (-0.145, y_ch, zc + 0.175), (-0.080, y_ch, z_cam + 0.010),
    ]
    objs.append(make_tube_along_points("Timing_Chain_Double", ch_pts, radius=0.010, segments=8,
                                       samples=42, closed=True, mat_name="forged_steel",
                                       col=col, parent=parent))
    objs.append(make_box("Timing_Chain_AluFrontCover", size=(0.228, 0.042, 0.385),
                         location=(-0.012, y_ch + 0.016, zc + 0.165), bevel=0.014,
                         mat_name="cast_aluminum", col=col, parent=parent))

    # 4. НАВЕСНОЕ ОБОРУДОВАНИЕ С КРОНШТЕЙНАМИ (генератор, вискомуфта с вентилятором, ГУР, A/C!)
    y_acc = yf + 0.082  # +1.897
    objs.append(make_box("Engine_Left_AccessoryBracket", size=(0.155, 0.160, 0.245),
                         location=(-0.145, yf - 0.055, 0.420), bevel=0.010,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("AC_Compressor_MountBracket", size=(0.125, 0.150, 0.095),
                         location=(0.140, yf - 0.070, 0.330), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))

    objs.append(make_cylinder("Accessory_Crank_DamperPulley", radius=0.078, depth=0.036, segments=28,
                              axis="Y", location=(0.0, y_acc, zc), bevel=0.004,
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Accessory_Crank_HubShaft", radius=0.022, depth=0.072, segments=18,
                              axis="Y", location=(0.0, yf + 0.048, zc),
                              mat_name="forged_steel", col=col, parent=parent))

    # Генератор Bosch 150A (слева сверху)
    objs.append(make_cylinder("Alternator_Housing_Alu", radius=0.070, depth=0.150, segments=24,
                              axis="Y", location=(-0.205, yf - 0.040, 0.505), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Alternator_Copper_Windings", r_outer=0.064, r_inner=0.044,
                                     depth=0.058, segments=24, axis="Y",
                                     location=(-0.205, yf - 0.040, 0.505),
                                     mat_name="copper", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_RotorShaft", radius=0.011, depth=0.078, segments=14,
                              axis="Y", location=(-0.205, yf + 0.048, 0.505),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_Pulley", radius=0.028, depth=0.026, segments=20,
                              axis="Y", location=(-0.205, y_acc, 0.505), bevel=0.003,
                              mat_name="machined_steel", col=col, parent=parent))

    # Насос ГУР (слева снизу)
    objs.append(make_cylinder("PowerSteering_Pump_Body", radius=0.048, depth=0.105, segments=20,
                              axis="Y", location=(-0.195, yf - 0.048, 0.325), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Shaft", radius=0.010, depth=0.085, segments=14,
                              axis="Y", location=(-0.195, yf + 0.044, 0.325),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Pulley", radius=0.056, depth=0.018, segments=24,
                              axis="Y", location=(-0.195, y_acc, 0.325), bevel=0.003,
                              mat_name="chassis_black", col=col, parent=parent))

    # Компрессор кондиционера (справа снизу)
    objs.append(make_cylinder("AC_Compressor_Body", radius=0.062, depth=0.175, segments=22,
                              axis="Y", location=(0.205, yf - 0.070, 0.305), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_DriveShaft", radius=0.014, depth=0.076, segments=16,
                              axis="Y", location=(0.205, yf + 0.046, 0.305),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_ClutchPulley", radius=0.056, depth=0.028, segments=24,
                              axis="Y", location=(0.205, y_acc + 0.018, 0.305), bevel=0.003,
                              mat_name="forged_steel", col=col, parent=parent))

    # Помпа ОЖ + ВИСКОМУФТА И 9-ЛОПАСТНОЙ ВЕНТИЛЯТОР BMW (фирменная черта E39!)
    z_fan = 0.495
    objs.append(make_cylinder("WaterPump_Viscous_Shaft", radius=0.020, depth=0.145, segments=18,
                              axis="Y", location=(0.0, yf + 0.055, z_fan),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("WaterPump_Pulley", radius=0.046, depth=0.022, segments=22,
                              axis="Y", location=(0.0, y_acc, z_fan),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Clutch", radius=0.060, depth=0.038, segments=24,
                              axis="Y", location=(0.0, y_acc + 0.045, z_fan), bevel=0.005,
                              mat_name="cast_aluminum", col=col, parent=parent))
    for k in range(9):
        a = 2.0 * math.pi * k / 9.0
        objs.append(make_box(f"Viscous_Fan_Blade_{k+1}", size=(0.132, 0.014, 0.036),
                             location=(0.125 * math.cos(a), y_acc + 0.052, z_fan + 0.125 * math.sin(a)),
                             rotation=(0.38, -a, 0.0), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=parent))

    # Поликлиновые ремни
    serp_pts = [
        (0.0, y_acc, zc - 0.076), (-0.195, y_acc, 0.325 - 0.055),
        (-0.248, y_acc, 0.330),   (-0.232, y_acc, 0.505),
        (-0.205, y_acc, 0.535),   (0.0,    y_acc, z_fan + 0.046),
        (0.072,  y_acc, zc + 0.035),
    ]
    objs.append(make_tube_along_points("Serpentine_Belt_Main", serp_pts, radius=0.009, segments=8,
                                       samples=36, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))
    ac_pts = [
        (0.0, y_acc + 0.018, zc + 0.068), (0.215, y_acc + 0.018, 0.362),
        (0.258, y_acc + 0.018, 0.305),    (0.205, y_acc + 0.018, 0.248),
        (0.0, y_acc + 0.018, zc - 0.068),
    ]
    objs.append(make_tube_along_points("Serpentine_Belt_AC", ac_pts, radius=0.007, segments=8,
                                       samples=24, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))
    return objs


def _build_m57_turbo_manifolds_and_fmic(col, parent):
    """
    Справа (+X): 6-канальный выпускной коллектор + турбина Garrett GT2556V (VNT) + воздушный фильтр;
    Слева (-X): 6-канальный пластиковый впускной коллектор M57 + клапан EGR + маслостакан + топливный фильтр;
    Спереди: основной радиатор ОЖ, конденсор A/C + ПЕРЕДНИЙ ИНТЕРКУЛЕР FMIC с трубами наддува!
    """
    objs = []
    z_deck = S.Z_CRANK + S.ENG_BLOCK_HEIGHT  # 0.558
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)  # 1.5225
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR
    yf = S.Y_BLOCK_FRONT

    # 1. 6-КАНАЛЬНЫЙ ЧУГУННЫЙ ВЫПУСКНОЙ КОЛЛЕКТОР + ТУРБИНА GARRETT GT2556V СПРАВА (+X)!
    objs.append(make_cylinder("Exhaust_Manifold_R6_Collector", radius=0.034, depth=blk_len - 0.05, segments=18,
                              axis="Y", location=(0.185, y_mid, z_deck + 0.042), bevel=0.008,
                              mat_name="exhaust_cast_iron", col=col, parent=parent))
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_cylinder(f"Exhaust_Manifold_Runner_{idx+1}", radius=0.020, depth=0.095,
                                  segments=16, axis="X", location=(0.140, yc, z_deck + 0.042),
                                  mat_name="exhaust_cast_iron", col=col, parent=parent))

    # Турбокомпрессор Garrett GT2556V (VNT) справа под выпускным коллектором!
    xt, yt, zt = 0.255, 1.460, 0.495
    objs.append(make_cylinder("Turbo_GT2556V_HotHousing", radius=0.072, depth=0.058, segments=26,
                              axis="Y", location=(xt, yt - 0.036, zt), bevel=0.014,
                              mat_name="exhaust_cast_iron", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_GT2556V_CHRA", radius=0.036, depth=0.052, segments=20,
                              axis="Y", location=(xt, yt + 0.010, zt),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_GT2556V_ColdHousing", radius=0.076, depth=0.054, segments=26,
                              axis="Y", location=(xt, yt + 0.056, zt), bevel=0.014,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Turbo_Manifold_Flange", size=(0.088, 0.070, 0.076),
                         location=(0.220, yt - 0.020, zt + 0.060), bevel=0.006,
                         mat_name="exhaust_cast_iron", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_VNT_Actuator_Canister", radius=0.030, depth=0.048, segments=20,
                              axis="Z", location=(xt + 0.055, yt - 0.012, zt + 0.082), bevel=0.006,
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_VNT_Actuator_Rod", radius=0.004, depth=0.074, segments=10,
                              axis="Z", location=(xt + 0.044, yt - 0.022, zt + 0.038),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Turbo_OilDrain_Pipe",
        [(xt, yt + 0.010, zt - 0.030), (0.205, yt + 0.010, 0.395), (0.105, yt + 0.010, 0.305)],
        radius=0.009, segments=10, samples=12, mat_name="forged_steel", col=col, parent=parent
    ))

    # Корпус воздушного фильтра справа (вдоль клапанной крышки, с воздухозаборником к ноздрям и ДМРВ!)
    objs.append(make_box("AirFilter_Box_M57_R", size=(0.155, 0.440, 0.145),
                         location=(0.395, 1.56, 0.610), bevel=0.014,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("AirFilter_SupportFoot_R", size=(0.105, 0.180, 0.095),
                         location=(0.455, 1.56, 0.505), bevel=0.006,
                         mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "AirIntake_FrontSnorkel_R",
        [(0.395, 1.76, 0.635), (0.375, 2.02, 0.665), (0.260, 2.16, 0.665)],
        radius=0.034, segments=12, samples=12, mat_name="trim_black_matte", col=col, parent=parent
    ))
    objs.append(make_cylinder("MAF_Sensor_Housing", radius=0.036, depth=0.105, segments=20,
                              axis="Y", location=(0.365, 1.32, 0.585),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Turbo_Intake_Hose",
        [(0.365, 1.28, 0.585), (0.335, 1.38, 0.540), (xt + 0.02, yt + 0.068, zt)],
        radius=0.028, segments=12, samples=12, mat_name="rubber_black", col=col, parent=parent
    ))

    # 2. 6-КАНАЛЬНЫЙ ПЛАСТИКОВЫЙ ВПУСКНОЙ КОЛЛЕКТОР M57 СЛЕВА (-X) + КЛАПАН EGR + СТАРТЕР!
    objs.append(make_cylinder("Intake_Manifold_R6_Plenum", radius=0.044, depth=blk_len - 0.04, segments=20,
                              axis="Y", location=(-0.188, y_mid, z_deck + 0.095), bevel=0.010,
                              mat_name="trim_black_matte", col=col, parent=parent))
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_cylinder(f"Intake_Manifold_Runner_{idx+1}", radius=0.021, depth=0.096,
                                  segments=16, axis="X", location=(-0.140, yc, z_deck + 0.088),
                                  mat_name="trim_black_matte", col=col, parent=parent))
    # Алюминиевый клапан EGR на переднем конце впускного коллектора (виден при открытии капота!)
    objs.append(make_cylinder("EGR_Valve_M57_Alu", radius=0.036, depth=0.095, segments=20,
                              axis="Y", location=(-0.185, S.Y_BLOCK_FRONT + 0.015, z_deck + 0.098), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("EGR_Vacuum_Actuator", radius=0.032, depth=0.032, segments=20,
                              axis="Z", location=(-0.185, S.Y_BLOCK_FRONT + 0.015, z_deck + 0.140), bevel=0.005,
                              mat_name="machined_steel", col=col, parent=parent))
    # Стартер слева внизу на колоколе КПП
    objs.append(make_box("Starter_MountFlange_L", size=(0.088, 0.048, 0.088),
                         location=(-0.155, S.Y_BLOCK_REAR + 0.02, 0.335), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Starter_Motor_Body", radius=0.042, depth=0.22, segments=22,
                              axis="Y", location=(-0.178, S.Y_BLOCK_REAR + 0.11, 0.330), bevel=0.006,
                              mat_name="chassis_black", col=col, parent=parent))

    # 3. ОСНОВНОЙ РАДИАТОР ОЖ, КОНДЕНСОР A/C И ПЕРЕДНИЙ ИНТЕРКУЛЕР FMIC (Y = 2.13..2.22)!
    objs.append(make_box("Radiator_Main_Core", size=(0.72, 0.038, 0.42),
                         location=(0.0, S.Y_RADIATOR, 0.475), bevel=0.005,
                         mat_name="machined_aluminum", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_EndTank_{tag}", size=(0.056, 0.052, 0.43),
                             location=(side * 0.388, S.Y_RADIATOR, 0.475), bevel=0.008,
                             mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("AC_Condenser_Core", size=(0.66, 0.022, 0.38),
                         location=(0.0, S.Y_RADIATOR + 0.036, 0.470), bevel=0.003,
                         mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Radiator_FanShroud_Ring", r_outer=0.205, r_inner=0.192,
                                     depth=0.048, segments=32, axis="Y",
                                     location=(0.0, S.Y_RADIATOR - 0.042, 0.495),
                                     mat_name="trim_black_matte", col=col, parent=parent))

    # ПЕРЕДНИЙ ИНТЕРКУЛЕР FMIC (Front-Mount Intercooler BMW 530d — в нижней части переднего бампера!)
    objs.append(make_box("Intercooler_FMIC_Core", size=(0.64, 0.068, 0.118),
                         location=(0.0, S.Y_INTERCOOLER, 0.275), bevel=0.006,
                         mat_name="machined_aluminum", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Intercooler_FMIC_EndTank_{tag}", size=(0.068, 0.076, 0.124),
                             location=(side * 0.352, S.Y_INTERCOOLER, 0.275), bevel=0.010,
                             mat_name="trim_black_matte", col=col, parent=parent))
    # Горячий напорный патрубок наддува: от холодной улитки турбины (+X) -> в правый торец FMIC!
    objs.append(make_tube_along_points(
        "BoostPipe_Turbo_To_FMIC",
        [(xt, yt + 0.080, zt - 0.045), (0.355, 1.85, 0.340), (0.365, 2.08, 0.285), (0.355, S.Y_INTERCOOLER, 0.275)],
        radius=0.025, segments=12, samples=16, mat_name="cast_aluminum", col=col, parent=parent
    ))
    # Холодный напорный патрубок наддува: из левого торца FMIC -> вверх в клапан EGR (-X)!
    objs.append(make_tube_along_points(
        "BoostPipe_FMIC_To_EGR",
        [(-0.355, S.Y_INTERCOOLER, 0.275), (-0.365, 2.05, 0.345), (-0.335, 1.94, 0.565),
         (-0.235, 1.87, z_deck + 0.098), (-0.185, S.Y_BLOCK_FRONT + 0.048, z_deck + 0.098)],
        radius=0.025, segments=12, samples=18, mat_name="rubber_black", col=col, parent=parent
    ))

    # Патрубки охлаждения радиатора
    objs.append(make_tube_along_points(
        "Coolant_Hose_Upper",
        [(-0.06, yf + 0.02, 0.62), (-0.26, 2.00, 0.63), (-0.37, S.Y_RADIATOR - 0.02, 0.62)],
        radius=0.020, segments=12, samples=12, mat_name="rubber_black", col=col, parent=parent
    ))
    objs.append(make_tube_along_points(
        "Coolant_Hose_Lower",
        [(0.06, yf + 0.02, 0.38), (0.28, 2.00, 0.32), (0.37, S.Y_RADIATOR - 0.02, 0.31)],
        radius=0.020, segments=12, samples=12, mat_name="rubber_black", col=col, parent=parent
    ))
    return objs


def _build_e39_engine_bay_auxiliaries(col, parent):
    """
    Левый/правый борта моторного отсека BMW E39 530d:
    - Корпус масляного фильтра (маслостакан) + красный щуп масла + топливный фильтр;
    - Чёрный/полупрозрачный расширительный бачок ОЖ BMW (слева) с синим антифризом;
    - Бачок ГУР ATF, гидроблок ABS/DSC Bosch с 6 тормозными трубками, бачок омывателя (справа);
    - Два фирменных короба салонных микрофильтров BMW E39 (L/R у моторного щита) и ВУТ+ГТЦ!
    """
    objs = []

    # 1. Корпус масляного фильтра + красный масляный щуп (слева на блоке M57)
    objs.append(make_cylinder("OilFilter_Housing_Canister", radius=0.045, depth=0.145, segments=22,
                              axis="Z", location=(-0.275, 1.58, 0.560), bevel=0.008,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("OilFilter_BlockBracket", size=(0.140, 0.088, 0.065),
                         location=(-0.185, 1.58, 0.515), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Oil_Dipstick_Tube",
        [(-0.105, 1.48, 0.275), (-0.235, 1.47, 0.520), (-0.265, 1.46, 0.675)],
        radius=0.0055, segments=8, samples=10, mat_name="chassis_black", col=col, parent=parent
    ))
    objs.append(make_cylinder("Oil_Dipstick_Handle_Red", radius=0.014, depth=0.026, segments=14,
                              axis="Z", location=(-0.265, 1.46, 0.692), bevel=0.004,
                              mat_name="dipstick_red", col=col, parent=parent))

    # 2. Дизельный топливный фильтр (слева у стакана) + расширительный бачок ОЖ BMW + бачок ГУР!
    objs.append(make_cylinder("Diesel_FuelFilter_Canister", radius=0.044, depth=0.165, segments=22,
                              axis="Z", location=(-0.445, 1.38, 0.560), bevel=0.006,
                              mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_box("Diesel_FuelFilter_Clamp", size=(0.110, 0.055, 0.045),
                         location=(-0.495, 1.38, 0.550), bevel=0.004,
                         mat_name="chassis_black", col=col, parent=parent))

    # Расширительный бачок ОЖ BMW (левый передний угол моторного отсека, над лонжероном!)
    objs.append(make_box("Coolant_ExpansionTank_BMW", size=(0.145, 0.220, 0.145),
                         location=(-0.485, 1.78, 0.595), bevel=0.016,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_box("Coolant_BMW_BlueLiquid", size=(0.128, 0.198, 0.080),
                         location=(-0.485, 1.78, 0.568), bevel=0.008,
                         mat_name="coolant_bmw_blue", col=col, parent=parent))
    objs.append(make_cylinder("Coolant_Tank_Cap", radius=0.032, depth=0.022, segments=20,
                              axis="Z", location=(-0.485, 1.82, 0.674), bevel=0.004,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Coolant_Tank_SupportBracket", size=(0.095, 0.135, 0.075),
                         location=(-0.505, 1.78, 0.495), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=parent))

    # Бачок жидкости ГУР (чёрный цилиндрический ATF)
    objs.append(make_cylinder("PowerSteering_Reservoir", radius=0.040, depth=0.115, segments=20,
                              axis="Z", location=(-0.345, 1.75, 0.555), bevel=0.006,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("PowerSteering_ResBracket", size=(0.115, 0.045, 0.040),
                         location=(-0.410, 1.75, 0.535), bevel=0.004,
                         mat_name="chassis_black", col=col, parent=parent))

    # 3. Гидроблок ABS / DSC 5.7 Bosch (справа спереди у стакана — фирменная позиция E39!) + тормозные трубки
    objs.append(make_box("ABS_DSC_ValveBlock_Alu", size=(0.095, 0.105, 0.088),
                         location=(0.505, 1.76, 0.585), bevel=0.006,
                         mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_box("ABS_DSC_ECU_Module", size=(0.095, 0.035, 0.085),
                         location=(0.505, 1.825, 0.585), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("ABS_DSC_Bracket", size=(0.072, 0.092, 0.095),
                         location=(0.505, 1.76, 0.505), bevel=0.005,
                         mat_name="chassis_black", col=col, parent=parent))
    for kb in range(4):
        objs.append(make_tube_along_points(
            f"ABS_BrakeLine_{kb+1}",
            [(0.480 + kb * 0.014, 1.73, 0.625), (0.505 + kb * 0.012, 1.48, 0.545), (0.505 + kb * 0.012, 1.05, 0.585)],
            radius=0.0032, segments=6, samples=10, mat_name="copper", col=col, parent=parent
        ))

    # Бачок омывателя (справа за фарой с синей крышкой)
    objs.append(make_box("WasherFluid_Tank_R", size=(0.125, 0.165, 0.145),
                         location=(0.535, 1.98, 0.555), bevel=0.014,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("WasherFluid_Cap_Blue", radius=0.024, depth=0.018, segments=16,
                              axis="Z", location=(0.535, 1.99, 0.635), bevel=0.003,
                              mat_name="cap_blue", col=col, parent=parent))

    # 4. ДВА ФИРМЕННЫХ КОРОБА САЛОННЫХ МИКРОФИЛЬТРОВ BMW E39 (L/R у моторного щита!) + ВУТ/ГТЦ + клемма '+'!
    # На BMW E39 аккумулятор 95 А·ч стоит в багажнике справа (развесовка 50:50!), а под капотом — плюсовая клемма!
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"CabinMicrofilter_Box_{tag}", size=(0.295, 0.210, 0.115),
                             location=(side * 0.445, 1.115, 0.725), bevel=0.016,
                             mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_box(f"CabinMicrofilter_Support_{tag}", size=(0.240, 0.155, 0.105),
                             location=(side * 0.445, 1.095, 0.625), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
    # Вакуумный усилитель тормозов + ГТЦ с жёлтой крышкой под левым коробом фильтра
    objs.append(make_cylinder("Brake_Booster_Drum", radius=0.115, depth=0.088, segments=26,
                              axis="Y", location=(-0.375, 1.085, 0.590), bevel=0.012,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Brake_MasterCylinder", radius=0.022, depth=0.125, segments=18,
                              axis="Y", location=(-0.375, 1.175, 0.595),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Brake_Fluid_Reservoir", size=(0.072, 0.105, 0.068),
                         location=(-0.375, 1.175, 0.648), bevel=0.008,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("Brake_Fluid_Cap_Yellow", radius=0.022, depth=0.014, segments=16,
                              axis="Z", location=(-0.375, 1.195, 0.686),
                              mat_name="cap_yellow", col=col, parent=parent))
    # Красная крышка плюсовой клеммы прикуривания BMW прямо на впускном коллекторе M57
    objs.append(make_box("BMW_JumpStart_PosTerminal", size=(0.056, 0.062, 0.044),
                         location=(-0.210, 1.29, 0.678), bevel=0.005,
                         mat_name="wire_red", col=col, parent=parent))

    return objs


def build_engine_bay(root_parent, eng_root):
    """Собирает полное подкапотное пространство BMW E39 530d (R6 M57D30 Common Rail + FMIC)."""
    col = get_or_create_collection("07_Engine_Bay_M57D30")
    _build_m57_covers_chain_and_accessories(col, eng_root)
    _build_m57_turbo_manifolds_and_fmic(col, root_parent)
    _build_e39_engine_bay_auxiliaries(col, root_parent)
