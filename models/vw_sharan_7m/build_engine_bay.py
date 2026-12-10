# -*- coding: utf-8 -*-
"""
Подкапотное пространство VW Sharan I (7M, 1997) 1.9 TDI (AFN, 110 л.с., ТНВД Bosch VP37):
- Формованная крышка поперечного 1.9 TDI (AFN) с текстурой sharan7m_tdi_cover.png и красной 'I';
- Оранжевый масляный щуп, навесное оборудование (генератор, компрессор A/C, насос ГУР, ремень);
- Чугунный выпускной коллектор + турбина Garrett VNT-15 сзади блока + актуатор VNT;
- Алюминиевый впускной коллектор + EGR + боковой интеркулер SMIC справа спереди с полным трактом наддува;
- Радиатор ОЖ + конденсер A/C + 2 электровентилятора в диффузоре + патрубки ОЖ;
- Компоновка 7M MPV (от моторного щита Y=1.235 до телевизора Y=2.055):
  слева воздушный фильтр с ДМРВ и АКБ 12V с блоком предохранителей;
  справа сферический бачок G12 с розовой ОЖ, бачок омывателя, бачок ГУР и топливный фильтр дизеля;
  у моторного щита слева — ВУТ, ГТЦ с бачком DOT-4 и гидроблок ABS Mark 20 с медными трубками.
Все узлы строго под круто покатым капотом Sharan 7M и жёстко закреплены (0 висящих деталей!).
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, assign_planar_uv,
)


def build_engine_bay(root_parent, eng_root):
    """Собирает всю обвязку поперечного 1.9 TDI (AFN) и подкапотные агрегаты VW Sharan I (7M)."""
    col = get_or_create_collection("07_Engine_Bay_Components")

    # 1. ФОРМОВАННАЯ КРЫШКА ДВИГАТЕЛЯ 1.9 TDI (AFN, 110 л.с.) на 3 стойках-шпильках!
    cov = make_box("Engine_Cover_19TDI_AFN", size=(0.43, 0.28, 0.032),
                   location=(0.015, 0.035, 0.445), bevel=0.014,
                   mat_name="engine_cover_tdi", col=col, parent=eng_root)
    assign_planar_uv(cov.data, axis="Z", flip_x=True, flip_y=True)
    for (cx_m, cy_m, mtag) in [(-0.14, 0.08, "L"), (0.16, 0.08, "R"), (0.02, -0.05, "Rear")]:
        make_cylinder(f"Engine_Cover_MountPost_{mtag}", radius=0.010, depth=0.055, segments=10,
                      axis="Z", location=(cx_m, cy_m, 0.415), mat_name="rubber_black",
                      col=col, parent=eng_root)

    # Оранжевый масляный щуп
    make_tube_along_points("Engine_Dipstick_Tube",
                           [(0.015, 0.082, 0.015), (0.015, 0.145, 0.345)],
                           radius=0.006, segments=10, samples=8, mat_name="dipstick_orange",
                           col=col, parent=eng_root)
    make_hollow_cylinder("Engine_Dipstick_HandleRing", r_outer=0.018, r_inner=0.010, depth=0.010,
                         segments=16, axis="Y", location=(0.015, 0.150, 0.368),
                         mat_name="dipstick_orange", col=col, parent=eng_root)

    # 2. НАВЕСНОЕ ОБОРУДОВАНИЕ СПЕРЕДИ/СПРАВА БЛОКА
    make_box("Accessory_Main_Bracket", size=(0.145, 0.140, 0.220),
             location=(0.145, 0.125, 0.090), bevel=0.008,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Alternator_120A_Body", radius=0.064, depth=0.125, segments=22,
                  axis="X", location=(0.165, 0.175, 0.138), bevel=0.008,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Alternator_Pulley", radius=0.028, depth=0.024, segments=18,
                  axis="X", location=(0.258, 0.175, 0.138), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Alternator_Shaft", radius=0.012, depth=0.045, segments=12,
                  axis="X", location=(0.236, 0.175, 0.138), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("AC_Compressor_Body", radius=0.056, depth=0.145, segments=20,
                  axis="X", location=(0.155, 0.168, -0.012), bevel=0.008,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("AC_Compressor_ClutchPulley", radius=0.046, depth=0.026, segments=22,
                  axis="X", location=(0.258, 0.168, -0.012), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("AC_Compressor_Shaft", radius=0.014, depth=0.040, segments=12,
                  axis="X", location=(0.236, 0.168, -0.012), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("PowerSteering_Pump_Body", radius=0.040, depth=0.088, segments=18,
                  axis="X", location=(0.185, 0.085, 0.055), bevel=0.006,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("PowerSteering_Pump_Pulley", radius=0.036, depth=0.018, segments=20,
                  axis="X", location=(0.258, 0.085, 0.055), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("Crank_Serpentine_DamperPulley", radius=0.062, depth=0.026, segments=28,
                  axis="X", location=(0.258, 0.0, 0.0), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("Crank_Serpentine_Hub", radius=0.022, depth=0.042, segments=16,
                  axis="X", location=(0.236, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=eng_root)
    sb_pts = [
        (0.258,  0.000, -0.062), (0.258,  0.168, -0.058),
        (0.258,  0.214, -0.012), (0.258,  0.203,  0.138),
        (0.258,  0.165,  0.166), (0.258,  0.065,  0.085),
        (0.258, -0.058,  0.022), (0.258, -0.044, -0.044),
    ]
    make_tube_along_points("Serpentine_Drive_Belt", sb_pts, radius=0.007, segments=8,
                           samples=28, closed=True, mat_name="timing_belt",
                           col=col, parent=eng_root)

    # 3. ВЫПУСКНОЙ КОЛЛЕКТОР + ТУРБИНА GARRETT VNT-15 СЗАДИ БЛОКА + ВПУСК + EGR
    make_cylinder("Exhaust_Manifold_Collector", radius=0.028, depth=0.34, segments=16,
                  axis="X", location=(0.0, -0.125, 0.285), mat_name="exhaust_cast_iron",
                  col=col, parent=eng_root)
    for ix, xc in enumerate([0.132, 0.044, -0.044, -0.132]):
        make_tube_along_points(f"Exhaust_Runner_{ix+1}",
                               [(xc, -0.085, 0.295), (xc, -0.125, 0.285)],
                               radius=0.018, segments=10, samples=4,
                               mat_name="exhaust_cast_iron", col=col, parent=eng_root)
    p_turbo = Vector((0.015, -0.175, 0.215))
    make_cylinder("Turbo_VNT15_HotSide_Turbine", radius=0.058, depth=0.064, segments=22,
                  axis="X", location=p_turbo + Vector((0.025, 0.0, 0.0)), bevel=0.010,
                  mat_name="exhaust_cast_iron", col=col, parent=eng_root)
    make_cylinder("Turbo_VNT15_CHRA_Core", radius=0.032, depth=0.052, segments=16,
                  axis="X", location=p_turbo + Vector((-0.020, 0.0, 0.0)),
                  mat_name="cast_iron_block", col=col, parent=eng_root)
    make_cylinder("Turbo_VNT15_ColdSide_Compressor", radius=0.062, depth=0.058, segments=22,
                  axis="X", location=p_turbo + Vector((-0.065, 0.0, 0.0)), bevel=0.012,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_tube_along_points("Turbo_Exhaust_FlangePipe",
                           [(0.015, -0.125, 0.285), p_turbo + Vector((0.025, 0.0, 0.038))],
                           radius=0.026, segments=12, samples=4, mat_name="exhaust_cast_iron",
                           col=col, parent=eng_root)
    make_cylinder("Turbo_VNT_ActuatorCan", radius=0.028, depth=0.044, segments=16,
                  axis="Z", location=p_turbo + Vector((0.030, -0.048, 0.088)), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_tube_along_points("Turbo_VNT_ActuatorRod",
                           [p_turbo + Vector((0.030, -0.048, 0.066)), p_turbo + Vector((0.025, -0.015, 0.020))],
                           radius=0.0035, segments=6, samples=4, mat_name="machined_steel",
                           col=col, parent=eng_root)

    make_cylinder("Intake_Manifold_Plenum", radius=0.034, depth=0.34, segments=18,
                  axis="X", location=(0.010, -0.132, 0.365), mat_name="cast_aluminum",
                  col=col, parent=eng_root)
    for ix, xc in enumerate([0.132, 0.044, -0.044, -0.132]):
        make_tube_along_points(f"Intake_Runner_{ix+1}",
                               [(xc, -0.085, 0.338), (xc, -0.132, 0.365)],
                               radius=0.019, segments=10, samples=4,
                               mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("EGR_Valve_Assembly", radius=0.032, depth=0.082, segments=16,
                  axis="X", location=(0.195, -0.132, 0.368), bevel=0.005,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("EGR_Vacuum_Diaphragm", radius=0.030, depth=0.036, segments=16,
                  axis="Z", location=(0.195, -0.132, 0.422), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)

    # 4. РАДИАТОР ОЖ, КОНДЕНСЕР A/C, 2 ВЕНТИЛЯТОРА И БОКОВОЙ ИНТЕРКУЛЕР SMIC (Y_core = 2.00..2.04!)
    make_box("Radiator_Coolant_Core", size=(0.68, 0.038, 0.39),
             location=(0.0, 1.995, 0.475), bevel=0.004,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Radiator_EndTank_{tag}", size=(0.048, 0.056, 0.40),
                 location=(side * 0.36, 1.995, 0.475), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("AC_Condenser_Core", size=(0.64, 0.022, 0.36),
             location=(0.0, 2.032, 0.475), bevel=0.003,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Radiator_Fan_Shroud", size=(0.66, 0.032, 0.38),
             location=(0.0, 1.955, 0.475), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    for fx, fr, ftag in [(-0.160, 0.148, "Main"), (0.170, 0.128, "AuxAC")]:
        make_hollow_cylinder(f"Cooling_Fan_Ring_{ftag}", r_outer=fr, r_inner=fr - 0.010,
                             depth=0.034, segments=26, axis="Y", location=(fx, 1.935, 0.475),
                             mat_name="trim_black_matte", col=col, parent=root_parent)
        make_cylinder(f"Cooling_Fan_Motor_{ftag}", radius=0.042, depth=0.048, segments=18,
                      axis="Y", location=(fx, 1.930, 0.475), mat_name="chassis_black",
                      col=col, parent=root_parent)
        for ib in range(7):
            ba = 2.0 * math.pi * ib / 7.0
            make_box(f"Cooling_Fan_Blade_{ftag}_{ib+1}", size=(0.028, 0.005, fr * 0.72),
                     location=(fx + math.sin(ba) * fr * 0.54, 1.934, 0.475 + math.cos(ba) * fr * 0.54),
                     rotation=(0.0, -ba, 0.28), mat_name="trim_black_matte", col=col, parent=root_parent)

    # Патрубки охлаждения к блоку (Y_ENG_CENTER = 1.560)
    make_tube_along_points("Coolant_Upper_Hose",
                           [(-0.35, 1.97, 0.63), (-0.18, 1.88, 0.65), (-0.02, 1.68, 0.63)],
                           radius=0.020, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)
    make_tube_along_points("Coolant_Lower_Hose",
                           [(0.35, 1.97, 0.32), (0.37, 1.78, 0.35), (0.28, 1.64, 0.42)],
                           radius=0.020, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # БОКОВОЙ ИНТЕРКУЛЕР (SMIC) В ПРАВОМ ПЕРЕДНЕМ УГЛУ SHARAN 7M!
    make_box("Intercooler_SMIC_Core", size=(0.18, 0.085, 0.21),
             location=(0.580, 1.935, 0.375), bevel=0.008,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Intercooler_SMIC_Bracket", size=(0.12, 0.06, 0.14),
             location=(0.520, 1.935, 0.455), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("Boost_Pipe_Turbo_To_SMIC",
                           [(0.08, 1.36, 0.54), (0.38, 1.30, 0.45), (0.50, 1.66, 0.32), (0.56, 1.89, 0.30)],
                           radius=0.025, segments=12, samples=18, mat_name="trim_black_matte",
                           col=col, parent=root_parent)
    make_tube_along_points("Boost_Pipe_SMIC_To_EGR",
                           [(0.56, 1.89, 0.47), (0.53, 1.72, 0.65), (0.43, 1.50, 0.70), (0.33, 1.36, 0.71)],
                           radius=0.026, segments=12, samples=18, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 5. ЛЕВАЯ СТОРОНА ПОДКАПОТКИ (-X): ВОЗДУШНЫЙ ФИЛЬТР + ДМРВ + АКБ 12V!
    make_box("Airbox_Housing_Sharan", size=(0.24, 0.26, 0.18),
             location=(-0.560, 1.79, 0.600), bevel=0.016,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Airbox_ColdAir_Snorkel", size=(0.14, 0.16, 0.065),
             location=(-0.51, 1.97, 0.665), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("MAF_Sensor_Bosch", radius=0.036, depth=0.085, segments=18,
                  axis="Y", location=(-0.48, 1.64, 0.640), mat_name="trim_black_matte",
                  col=col, parent=root_parent)
    make_tube_along_points("Intake_Hose_MAF_To_Turbo",
                           [(-0.48, 1.60, 0.640), (-0.37, 1.34, 0.630), (-0.12, 1.32, 0.595), (0.04, 1.35, 0.555)],
                           radius=0.030, segments=12, samples=18, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # Аккумуляторная батарея 12V 80Ah в кожухе с блоком предохранителей (на левом лонжероне!)
    make_box("Battery_Tray_Support", size=(0.28, 0.21, 0.035),
             location=(-0.47, 1.52, 0.510), bevel=0.005,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_box("Battery_12V_Case_Sharan", size=(0.275, 0.185, 0.195),
             location=(-0.47, 1.52, 0.622), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Battery_Top_FuseBox_Sharan", size=(0.165, 0.095, 0.026),
             location=(-0.45, 1.51, 0.732), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Pos", radius=0.010, depth=0.022, segments=12,
                  axis="Z", location=(-0.37, 1.57, 0.726), mat_name="wire_red", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Neg", radius=0.010, depth=0.022, segments=12,
                  axis="Z", location=(-0.57, 1.57, 0.726), mat_name="machined_steel", col=col, parent=root_parent)
    make_tube_along_points("Battery_Pos_Cable",
                           [(-0.37, 1.57, 0.725), (-0.28, 1.68, 0.67), (-0.14, 1.70, 0.50)],
                           radius=0.007, segments=8, samples=10, mat_name="wire_red", col=col, parent=root_parent)
    make_tube_along_points("Battery_Ground_Strap",
                           [(-0.57, 1.57, 0.725), (-0.62, 1.56, 0.64), (-0.52, 1.56, 0.51)],
                           radius=0.007, segments=8, samples=10, mat_name="rubber_black", col=col, parent=root_parent)

    # 6. ПРАВАЯ СТОРОНА ПОДКАПОТКИ (+X): ШАР-БАЧОК G12, ОМЫВАТЕЛЬ, ГУР И ДИЗЕЛЬНЫЙ ФИЛЬТР!
    make_cylinder("Coolant_ExpansionBall_Base", radius=0.072, depth=0.115, segments=24,
                  axis="Z", location=(0.560, 1.48, 0.725), bevel=0.036,
                  mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Coolant_ExpansionBall_LiquidG12", radius=0.064, depth=0.056, segments=22,
                  axis="Z", location=(0.560, 1.48, 0.702), bevel=0.018,
                  mat_name="coolant_g12", col=col, parent=root_parent)
    make_cylinder("Coolant_ExpansionBall_BlueCap", radius=0.034, depth=0.024, segments=18,
                  axis="Z", location=(0.560, 1.48, 0.792), bevel=0.005,
                  mat_name="cap_blue", col=col, parent=root_parent)
    make_box("Coolant_Tank_MountBracket", size=(0.12, 0.08, 0.08),
             location=(0.630, 1.48, 0.715), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("Coolant_Tank_ReturnHose",
                           [(0.49, 1.48, 0.70), (0.34, 1.56, 0.66), (0.18, 1.62, 0.60)],
                           radius=0.009, segments=8, samples=10, mat_name="rubber_black",
                           col=col, parent=root_parent)

    make_box("Washer_Fluid_Reservoir", size=(0.13, 0.20, 0.22),
             location=(0.600, 1.76, 0.585), bevel=0.018,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Washer_Filler_Neck", radius=0.024, depth=0.070, segments=14,
                  axis="Z", location=(0.580, 1.80, 0.720), mat_name="tank_translucent",
                  col=col, parent=root_parent)
    make_cylinder("Washer_Blue_Cap", radius=0.026, depth=0.012, segments=16,
                  axis="Z", location=(0.580, 1.80, 0.758), bevel=0.003,
                  mat_name="cap_blue", col=col, parent=root_parent)

    make_cylinder("PowerSteering_Reservoir", radius=0.042, depth=0.115, segments=18,
                  axis="Z", location=(0.465, 1.84, 0.605), bevel=0.008,
                  mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("PowerSteering_GreenCap", radius=0.026, depth=0.016, segments=16,
                  axis="Z", location=(0.465, 1.84, 0.668), bevel=0.003,
                  mat_name="cap_green", col=col, parent=root_parent)

    make_cylinder("Diesel_FuelFilter_Can", radius=0.044, depth=0.155, segments=22,
                  axis="Z", location=(0.560, 1.64, 0.625), bevel=0.005,
                  mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Diesel_FuelFilter_Clamp", size=(0.11, 0.08, 0.045),
             location=(0.625, 1.64, 0.635), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("FuelFilter_To_VP37_Hose",
                           [(0.53, 1.66, 0.705), (0.38, 1.72, 0.675), (0.24, 1.70, 0.615)],
                           radius=0.006, segments=8, samples=10, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 7. ВУТ, ГТЦ, БАЧОК DOT-4 И ГИДРОБЛОК ABS MARK 20 (слева у моторного щита Y=1.235!)
    make_cylinder("Brake_Booster_VacuumDrum", radius=0.118, depth=0.085, segments=26,
                  axis="Y", location=(-0.355, 1.295, 0.705), bevel=0.012,
                  mat_name="chassis_black", col=col, parent=root_parent)
    make_cylinder("Brake_MasterCylinder", radius=0.024, depth=0.135, segments=16,
                  axis="Y", location=(-0.355, 1.395, 0.705), mat_name="cast_aluminum",
                  col=col, parent=root_parent)
    make_box("Brake_Fluid_Reservoir", size=(0.072, 0.115, 0.076),
             location=(-0.355, 1.400, 0.775), bevel=0.010,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Brake_Fluid_YellowCap", radius=0.022, depth=0.016, segments=16,
                  axis="Z", location=(-0.355, 1.425, 0.818), bevel=0.003,
                  mat_name="cap_yellow", col=col, parent=root_parent)
    make_box("ABS_Pump_Mark20_Block", size=(0.095, 0.105, 0.095),
             location=(-0.495, 1.345, 0.595), bevel=0.006,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_cylinder("ABS_Pump_Motor", radius=0.036, depth=0.068, segments=18,
                  axis="Y", location=(-0.495, 1.425, 0.590), bevel=0.006,
                  mat_name="chassis_black", col=col, parent=root_parent)
    make_box("ABS_Mount_Bracket", size=(0.06, 0.09, 0.09),
             location=(-0.500, 1.345, 0.520), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    for it, dz_t in enumerate([-0.018, -0.006, 0.006, 0.018]):
        make_tube_along_points(f"ABS_BrakeLine_{it+1}",
                               [(-0.36, 1.41, 0.70 + dz_t), (-0.44, 1.39, 0.67 + dz_t), (-0.49, 1.35, 0.64)],
                               radius=0.003, segments=6, samples=8, mat_name="copper",
                               col=col, parent=root_parent)
