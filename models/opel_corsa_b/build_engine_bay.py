# -*- coding: utf-8 -*-
"""
Подкапотное пространство Opel Corsa B (1997 Facelift) · 1.5 TD (Isuzu X15DT, 67 л.с.):
- Компактная турбина IHI RHF3 прямо СПЕРЕДИ двигателя (знаменитая компоновка Isuzu X15DT!)
  с чугунным выпускным коллектором, горячей и холодной улитками, вестгейтом и даунпайпом;
- Алюминиевый впускной коллектор с наддувочным патрубком над ГБЦ (от холодной улитки IHI RHF3);
- Навесное оборудование (генератор с вакуумным насосом, помпа, поликлиновый ремень, оранжевый щуп);
- Компактный радиатор ОЖ с электровентилятором в диффузоре и патрубками;
- Воздушный фильтр с воздухозаборником и патрубком к турбине, АКБ 12V 60Ah, сферический/полупрозрачный
  расширительный бачок ОЖ Opel, дизельный топливный фильтр, бачок омывателя, ВУТ + ГТЦ + блок ABS!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points,
)


def build_engine_bay(root_parent, eng_root):
    """Собирает обвязку поперечного 1.5 TD (Isuzu X15DT) с турбиной IHI RHF3 и подкапотные узлы Corsa B."""
    col = get_or_create_collection("07_Engine_Bay_Components")

    # 1. Оранжевый масляный щуп (спереди блока)
    make_tube_along_points("Engine_Dipstick_Tube",
                           [(-0.145, 0.080, 0.020), (-0.145, 0.135, 0.340)],
                           radius=0.0058, segments=10, samples=8, mat_name="dipstick_orange",
                           col=col, parent=eng_root)
    make_hollow_cylinder("Engine_Dipstick_HandleRing", r_outer=0.016, r_inner=0.009, depth=0.010,
                         segments=16, axis="Y", location=(-0.145, 0.138, 0.360),
                         mat_name="dipstick_orange", col=col, parent=eng_root)

    # 2. ВЫПУСКНОЙ КОЛЛЕКТОР СПЕРЕДИ ГБЦ + КОМПАКТНАЯ ТУРБИНА IHI RHF3 (визитная карточка Isuzu X15DT!)
    cyl_xs = [1.5 * S.CYL_PITCH, 0.5 * S.CYL_PITCH, -0.5 * S.CYL_PITCH, -1.5 * S.CYL_PITCH]
    make_cylinder("Exhaust_Manifold_Collector_4Cyl", radius=0.025, depth=0.295, segments=16,
                  axis="X", location=(0.0, 0.118, 0.278), mat_name="exhaust_cast_iron",
                  col=col, parent=eng_root)
    for ix, xc in enumerate(cyl_xs):
        make_tube_along_points(f"Exhaust_Runner_{ix+1}",
                               [(xc, 0.080, 0.285), (xc, 0.118, 0.278)],
                               radius=0.015, segments=10, samples=4,
                               mat_name="exhaust_cast_iron", col=col, parent=eng_root)

    # КОМПАКТНАЯ ТУРБИНА IHI RHF3 (горячая улитка + картридж CHRA + алюминиевая холодная улитка + актуатор вестгейта!)
    make_cylinder("Turbo_IHI_RHF3_HotTurbine", radius=0.044, depth=0.048, segments=22,
                  axis="X", location=(0.012, 0.156, 0.228), bevel=0.009,
                  mat_name="exhaust_cast_iron", col=col, parent=eng_root)
    make_cylinder("Turbo_IHI_RHF3_CenterCHRA", radius=0.025, depth=0.044, segments=18,
                  axis="X", location=(-0.030, 0.156, 0.228),
                  mat_name="cast_iron_block", col=col, parent=eng_root)
    make_cylinder("Turbo_IHI_RHF3_ColdCompressor", radius=0.046, depth=0.044, segments=22,
                  axis="X", location=(-0.068, 0.156, 0.228), bevel=0.009,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Turbo_IHI_RHF3_WastegateActuator", radius=0.021, depth=0.034, segments=16,
                  axis="Z", location=(-0.026, 0.158, 0.292), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_tube_along_points("Turbo_IHI_RHF3_WastegateRod",
                           [(-0.026, 0.158, 0.276), (0.010, 0.156, 0.244)],
                           radius=0.0038, segments=8, samples=4, mat_name="machined_steel",
                           col=col, parent=eng_root)
    # Тепловой экран над выпускным коллектором и даунпайп вниз к выхлопной магистрали
    make_tube_along_points("Turbo_IHI_Downpipe",
                           [(0.032, 0.156, 0.228), (0.015, 0.172, 0.130), (0.000, 0.145, 0.065)],
                           radius=0.022, segments=12, samples=8, mat_name="exhaust_steel",
                           col=col, parent=eng_root)

    # 3. АЛЮМИНИЕВЫЙ ВПУСКНОЙ КОЛЛЕКТОР 1.5 TD (СЗАДИ ГБЦ) + ПЕРЕПУСКНАЯ ТРУБА НАДДУВА ОТ IHI RHF3!
    make_cylinder("Intake_Manifold_Plenum_X15DT", radius=0.031, depth=0.300, segments=18,
                  axis="X", location=(0.0, -0.118, 0.342), mat_name="cast_aluminum",
                  col=col, parent=eng_root)
    for ix, xc in enumerate(cyl_xs):
        make_tube_along_points(f"Intake_Runner_{ix+1}",
                               [(xc, -0.080, 0.318), (xc, -0.118, 0.342)],
                               radius=0.016, segments=10, samples=4,
                               mat_name="cast_aluminum", col=col, parent=eng_root)
    # Характерный алюминиевый патрубок наддува от холодной улитки IHI RHF3 через левый край ГБЦ во впуск!
    make_tube_along_points("BoostPipe_IHI_To_Intake",
                           [(-0.068, 0.172, 0.268), (-0.175, 0.135, 0.355),
                            (-0.185, -0.020, 0.370), (-0.145, -0.118, 0.345)],
                           radius=0.022, segments=12, samples=16, mat_name="machined_aluminum",
                           col=col, parent=eng_root)

    # 4. НАВЕСНОЕ ОБОРУДОВАНИЕ НА ПРАВОЙ СТОРОНЕ БЛОКА + ПОЛИКЛИНОВЫЙ РЕМЕНЬ
    make_box("Accessory_Main_Bracket", size=(0.125, 0.120, 0.190),
             location=(0.155, 0.105, 0.082), bevel=0.008,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Alternator_70A_Body", radius=0.056, depth=0.108, segments=22,
                  axis="X", location=(0.175, 0.145, 0.108), bevel=0.008,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Alternator_VacuumPump_Rear", radius=0.038, depth=0.042, segments=18,
                  axis="X", location=(0.105, 0.145, 0.108), bevel=0.005,
                  mat_name="chassis_black", col=col, parent=eng_root)
    make_cylinder("Alternator_Pulley", radius=0.025, depth=0.020, segments=18,
                  axis="X", location=(0.266, 0.145, 0.108), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Alternator_Shaft", radius=0.011, depth=0.040, segments=12,
                  axis="X", location=(0.246, 0.145, 0.108), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("PowerSteering_Pump_Body", radius=0.036, depth=0.076, segments=18,
                  axis="X", location=(0.188, 0.110, -0.012), bevel=0.006,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("PowerSteering_Pump_Pulley", radius=0.034, depth=0.018, segments=20,
                  axis="X", location=(0.266, 0.110, -0.012), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("Crank_Serpentine_DamperPulley", radius=0.056, depth=0.022, segments=28,
                  axis="X", location=(0.266, 0.0, 0.0), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("Crank_Serpentine_Hub", radius=0.020, depth=0.040, segments=16,
                  axis="X", location=(0.246, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=eng_root)
    sb_pts = [
        (0.266,  0.000, -0.056), (0.266,  0.110, -0.046),
        (0.266,  0.145, -0.012), (0.266,  0.170,  0.108),
        (0.266,  0.140,  0.132), (0.266, -0.052,  0.020),
        (0.266, -0.040, -0.040),
    ]
    make_tube_along_points("Serpentine_Drive_Belt", sb_pts, radius=0.0065, segments=8,
                           samples=24, closed=True, mat_name="timing_belt",
                           col=col, parent=eng_root)

    # 5. КОМПАКТНЫЙ РАДИАТОР ОЖ И ЭЛЕКТРОВЕНТИЛЯТОР OPEL CORSA B (Y=1.622!)
    make_box("Radiator_Coolant_Core", size=(0.54, 0.036, 0.33),
             location=(0.0, 1.622, 0.425), bevel=0.004,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Radiator_EndTank_{tag}", size=(0.044, 0.050, 0.34),
                 location=(side * 0.29, 1.622, 0.425), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Radiator_Fan_Shroud", size=(0.52, 0.028, 0.32),
             location=(0.0, 1.588, 0.425), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_hollow_cylinder("Cooling_Fan_Ring_Main", r_outer=0.145, r_inner=0.136,
                         depth=0.030, segments=28, axis="Y", location=(-0.02, 1.572, 0.425),
                         mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("Cooling_Fan_Motor_Main", radius=0.038, depth=0.042, segments=18,
                  axis="Y", location=(-0.02, 1.568, 0.425), mat_name="chassis_black",
                  col=col, parent=root_parent)
    for ib in range(7):
        ba = 2.0 * math.pi * ib / 7.0
        make_box(f"Cooling_Fan_Blade_{ib+1}", size=(0.024, 0.005, 0.105),
                 location=(-0.02 + math.sin(ba) * 0.078, 1.572, 0.425 + math.cos(ba) * 0.078),
                 rotation=(0.0, -ba, 0.28), mat_name="trim_black_matte", col=col, parent=root_parent)

    make_tube_along_points("Coolant_Upper_Hose",
                           [(-0.28, 1.60, 0.54), (-0.14, 1.53, 0.56), (-0.01, 1.32, 0.55)],
                           radius=0.017, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)
    make_tube_along_points("Coolant_Lower_Hose",
                           [(0.28, 1.60, 0.28), (0.31, 1.44, 0.30), (0.28, 1.30, 0.34)],
                           radius=0.017, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 6. ЛЕВАЯ СТОРОНА ПОДКАПОТКИ (-X): КОРПУС ВОЗДУШНОГО ФИЛЬТРА + ПАТРУБОК К IHI RHF3 + АКБ!
    make_box("Airbox_Housing_CorsaB", size=(0.20, 0.23, 0.155),
             location=(-0.465, 1.43, 0.528), bevel=0.014,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Airbox_ColdAir_Snorkel", size=(0.11, 0.13, 0.052),
             location=(-0.430, 1.58, 0.585), bevel=0.007,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_tube_along_points("Intake_Hose_Airbox_To_Turbo",
                           [(-0.37, 1.44, 0.555), (-0.18, 1.46, 0.560), (0.04, 1.40, 0.545)],
                           radius=0.025, segments=12, samples=14, mat_name="rubber_black",
                           col=col, parent=root_parent)

    make_box("Battery_Tray_Support", size=(0.23, 0.175, 0.030),
             location=(-0.420, 1.14, 0.450), bevel=0.005,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_box("Battery_12V_Case_CorsaB", size=(0.225, 0.165, 0.176),
             location=(-0.420, 1.14, 0.552), bevel=0.009,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Pos", radius=0.009, depth=0.020, segments=12,
                  axis="Z", location=(-0.340, 1.19, 0.648), mat_name="wire_red", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Neg", radius=0.009, depth=0.020, segments=12,
                  axis="Z", location=(-0.500, 1.19, 0.648), mat_name="machined_steel", col=col, parent=root_parent)
    make_tube_along_points("Battery_Pos_Cable",
                           [(-0.340, 1.19, 0.642), (-0.300, 1.24, 0.54), (-0.21, 1.30, 0.43), (-0.14, 1.35, 0.39)],
                           radius=0.0065, segments=8, samples=12, mat_name="wire_red", col=col, parent=root_parent)
    make_tube_along_points("Battery_Ground_Strap",
                           [(-0.500, 1.19, 0.646), (-0.54, 1.18, 0.56), (-0.46, 1.18, 0.45)],
                           radius=0.0065, segments=8, samples=10, mat_name="rubber_black", col=col, parent=root_parent)

    # 7. ПРАВАЯ СТОРОНА ПОДКАПОТКИ (+X): РАСШИРИТЕЛЬНЫЙ БАЧОК OPEL, ДИЗЕЛЬНЫЙ ФИЛЬТР И ОМЫВАТЕЛЬ!
    make_cylinder("Coolant_ExpansionTank_Opel", radius=0.064, depth=0.105, segments=24,
                  axis="Z", location=(0.465, 1.00, 0.618), bevel=0.028,
                  mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Coolant_ExpansionTank_Liquid", radius=0.056, depth=0.048, segments=22,
                  axis="Z", location=(0.465, 1.00, 0.598), bevel=0.015,
                  mat_name="coolant_orange", col=col, parent=root_parent)
    make_cylinder("Coolant_ExpansionTank_Cap", radius=0.029, depth=0.022, segments=18,
                  axis="Z", location=(0.465, 1.00, 0.680), bevel=0.004,
                  mat_name="cap_yellow", col=col, parent=root_parent)
    make_box("Coolant_Tank_MountBracket", size=(0.10, 0.072, 0.072),
             location=(0.525, 1.00, 0.608), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("Coolant_Tank_ReturnHose",
                           [(0.41, 1.00, 0.59), (0.30, 1.12, 0.57), (0.18, 1.24, 0.52)],
                           radius=0.008, segments=8, samples=10, mat_name="rubber_black",
                           col=col, parent=root_parent)

    make_box("Washer_Fluid_Reservoir", size=(0.110, 0.165, 0.19),
             location=(0.505, 1.38, 0.520), bevel=0.015,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Washer_Filler_Neck", radius=0.021, depth=0.058, segments=14,
                  axis="Z", location=(0.490, 1.41, 0.638), mat_name="tank_translucent",
                  col=col, parent=root_parent)
    make_cylinder("Washer_Blue_Cap", radius=0.023, depth=0.012, segments=16,
                  axis="Z", location=(0.490, 1.41, 0.672), bevel=0.003,
                  mat_name="cap_blue", col=col, parent=root_parent)

    make_cylinder("Diesel_FuelFilter_Can", radius=0.039, depth=0.138, segments=22,
                  axis="Z", location=(0.475, 1.21, 0.538), bevel=0.005,
                  mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Diesel_FuelFilter_Clamp", size=(0.095, 0.070, 0.042),
             location=(0.530, 1.21, 0.548), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("FuelFilter_To_BoschVE_Hose",
                           [(0.45, 1.21, 0.610), (0.34, 1.14, 0.585), (0.26, 1.11, 0.535)],
                           radius=0.006, segments=8, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 8. ВУТ, ГТЦ, БАЧОК DOT-4 И ГИДРОБЛОК ABS (слева у моторного щита Y=0.77!)
    make_cylinder("Brake_Booster_VacuumDrum", radius=0.102, depth=0.078, segments=26,
                  axis="Y", location=(-0.300, 0.775, 0.608), bevel=0.012,
                  mat_name="chassis_black", col=col, parent=root_parent)
    make_cylinder("Brake_MasterCylinder", radius=0.022, depth=0.122, segments=16,
                  axis="Y", location=(-0.300, 0.866, 0.608), mat_name="cast_aluminum",
                  col=col, parent=root_parent)
    make_box("Brake_Fluid_Reservoir", size=(0.066, 0.102, 0.068),
             location=(-0.300, 0.870, 0.674), bevel=0.009,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Brake_Fluid_YellowCap", radius=0.020, depth=0.014, segments=16,
                  axis="Z", location=(-0.300, 0.890, 0.714), bevel=0.003,
                  mat_name="cap_yellow", col=col, parent=root_parent)
    make_box("ABS_Pump_Block", size=(0.086, 0.092, 0.086),
             location=(-0.425, 0.885, 0.535), bevel=0.006,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_cylinder("ABS_Pump_Motor", radius=0.035, depth=0.066, segments=16,
                  axis="Y", location=(-0.425, 0.818, 0.535), mat_name="chassis_black",
                  col=col, parent=root_parent)
    make_box("ABS_Mount_Bracket", size=(0.122, 0.080, 0.082),
             location=(-0.430, 0.875, 0.480), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    for il in range(4):
        make_tube_along_points(
            f"ABS_BrakeLine_{il+1}",
            [(-0.300, 0.845 + 0.018 * il, 0.598), (-0.405, 0.870 + 0.012 * il, 0.560)],
            radius=0.003, segments=6, samples=6, mat_name="copper", col=col, parent=root_parent
        )
