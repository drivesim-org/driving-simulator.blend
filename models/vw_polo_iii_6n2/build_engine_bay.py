# -*- coding: utf-8 -*-
"""
Подкапотное пространство VW Polo III GP (6N2, 2000) · 1.4 TDI PD (AMF 75 л.с., 3-цил. турбодизель!):
- Формованная крышка 1.4 TDI (красная I, PUMPE DÜSE!);
- Оранжевый масляный щуп, навесное (генератор 90A, компрессор A/C, насос ГУР, поликлиновый ремень);
- 3-цилиндровый чугунный выпускной коллектор + ТУРБОКОМПРЕССОР Garrett GT15 с актуатором вестгейта!;
- БОКОВОЙ ИНТЕРКУЛЕР (SMIC) в правом переднем углу + алюминиевый патрубок наддува к впускному коллектору + клапан EGR!;
- Компактный радиатор ОЖ + конденсер + 2 вентилятора в диффузоре;
- Слева (-X): корпус воздушного фильтра + расходомер MAF + АКБ 12V 64Ah + ВУТ, ГТЦ с бачком DOT-4 и блок ABS;
- Справа (+X): сферический бачок G12 с розовой ОЖ, бачок омывателя, бачок ГУР и топливный фильтр дизеля.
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
    """Собирает обвязку поперечного 3-цил. турбодизеля 1.4 TDI PD (AMF) и подкапотные агрегаты VW Polo 6N2."""
    col = get_or_create_collection("07_Engine_Bay_Components")

    # 1. ФОРМОВАННАЯ КРЫШКА ДВИГАТЕЛЯ 1.4 TDI (КРАСНАЯ I, PUMPE DÜSE!)
    cov = make_box("Engine_Cover_14TDI_AMF", size=(0.35, 0.25, 0.032),
                   location=(0.005, 0.030, 0.440), bevel=0.012,
                   mat_name="engine_cover_tdi", col=col, parent=eng_root)
    assign_planar_uv(cov.data, axis="Z", flip_x=True, flip_y=True)
    for (cx_m, cy_m, mtag) in [(-0.11, 0.07, "L"), (0.12, 0.07, "R"), (0.00, -0.05, "Rear")]:
        make_cylinder(f"Engine_Cover_MountPost_{mtag}", radius=0.010, depth=0.052, segments=10,
                      axis="Z", location=(cx_m, cy_m, 0.410), mat_name="rubber_black",
                      col=col, parent=eng_root)

    # Оранжевый масляный щуп
    make_tube_along_points("Engine_Dipstick_Tube",
                           [(0.015, 0.080, 0.015), (0.015, 0.140, 0.335)],
                           radius=0.006, segments=10, samples=8, mat_name="dipstick_orange",
                           col=col, parent=eng_root)
    make_hollow_cylinder("Engine_Dipstick_HandleRing", r_outer=0.017, r_inner=0.009, depth=0.010,
                         segments=16, axis="Y", location=(0.015, 0.145, 0.356),
                         mat_name="dipstick_orange", col=col, parent=eng_root)

    # 2. НАВЕСНОЕ ОБОРУДОВАНИЕ СПЕРЕДИ/СПРАВА БЛОКА + ПОЛИКЛИНОВЫЙ РЕМЕНЬ
    make_box("Accessory_Main_Bracket", size=(0.135, 0.132, 0.210),
             location=(0.132, 0.118, 0.086), bevel=0.008,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Alternator_90A_Body", radius=0.060, depth=0.115, segments=22,
                  axis="X", location=(0.152, 0.168, 0.132), bevel=0.008,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Alternator_Pulley", radius=0.026, depth=0.022, segments=18,
                  axis="X", location=(0.240, 0.168, 0.132), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Alternator_Shaft", radius=0.011, depth=0.042, segments=12,
                  axis="X", location=(0.220, 0.168, 0.132), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("AC_Compressor_Body", radius=0.052, depth=0.132, segments=20,
                  axis="X", location=(0.144, 0.160, -0.012), bevel=0.008,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("AC_Compressor_ClutchPulley", radius=0.044, depth=0.024, segments=22,
                  axis="X", location=(0.240, 0.160, -0.012), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("AC_Compressor_Shaft", radius=0.013, depth=0.038, segments=12,
                  axis="X", location=(0.220, 0.160, -0.012), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("PowerSteering_Pump_Body", radius=0.038, depth=0.082, segments=18,
                  axis="X", location=(0.168, 0.080, 0.052), bevel=0.006,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("PowerSteering_Pump_Pulley", radius=0.034, depth=0.016, segments=20,
                  axis="X", location=(0.240, 0.080, 0.052), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("Crank_Serpentine_DamperPulley", radius=0.058, depth=0.024, segments=28,
                  axis="X", location=(0.240, 0.0, 0.0), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("Crank_Serpentine_Hub", radius=0.021, depth=0.040, segments=16,
                  axis="X", location=(0.220, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=eng_root)
    sb_pts = [
        (0.240,  0.000, -0.058), (0.240,  0.160, -0.056),
        (0.240,  0.204, -0.012), (0.240,  0.194,  0.132),
        (0.240,  0.158,  0.158), (0.240,  0.062,  0.082),
        (0.240, -0.055,  0.020), (0.240, -0.042, -0.042),
    ]
    make_tube_along_points("Serpentine_Drive_Belt", sb_pts, radius=0.0068, segments=8,
                           samples=28, closed=True, mat_name="timing_belt",
                           col=col, parent=eng_root)

    # 3. 3-ЦИЛИНДРОВЫЙ ВЫПУСКНОЙ КОЛЛЕКТОР + ТУРБОКОМПРЕССОР GARRETT GT15 + ВПУСК + EGR!
    make_cylinder("Exhaust_Manifold_Collector_3Cyl", radius=0.027, depth=0.22, segments=16,
                  axis="X", location=(0.0, -0.118, 0.275), mat_name="exhaust_cast_iron",
                  col=col, parent=eng_root)
    for ix, xc in enumerate([0.088, 0.0, -0.088]):
        make_tube_along_points(f"Exhaust_Runner_{ix+1}",
                               [(xc, -0.080, 0.285), (xc, -0.118, 0.275)],
                               radius=0.017, segments=10, samples=4,
                               mat_name="exhaust_cast_iron", col=col, parent=eng_root)

    # ТУРБОКОМПРЕССОР GARRETT GT1544S (горячая чугунная улитка + картридж + алюминиевая холодная улитка + актуатор!)
    make_cylinder("Turbo_GT15_HotTurbineHousing", radius=0.050, depth=0.052, segments=22,
                  axis="X", location=(-0.020, -0.152, 0.225), bevel=0.010,
                  mat_name="exhaust_cast_iron", col=col, parent=eng_root)
    make_cylinder("Turbo_GT15_CenterCHRA", radius=0.028, depth=0.048, segments=18,
                  axis="X", location=(0.026, -0.152, 0.225),
                  mat_name="cast_iron_block", col=col, parent=eng_root)
    make_cylinder("Turbo_GT15_ColdCompressorHousing", radius=0.052, depth=0.048, segments=22,
                  axis="X", location=(0.068, -0.152, 0.225), bevel=0.010,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Turbo_GT15_WastegateActuator", radius=0.024, depth=0.036, segments=16,
                  axis="Z", location=(0.028, -0.152, 0.295), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_tube_along_points("Turbo_GT15_WastegateRod",
                           [(0.028, -0.152, 0.280), (-0.018, -0.152, 0.240)],
                           radius=0.004, segments=8, samples=4, mat_name="machined_steel",
                           col=col, parent=eng_root)
    make_tube_along_points("Turbo_Downpipe_To_Exhaust",
                           [(-0.045, -0.152, 0.225), (-0.015, -0.175, 0.145)],
                           radius=0.024, segments=12, samples=6, mat_name="exhaust_steel",
                           col=col, parent=eng_root)

    # Алюминиевый впускной коллектор 3-цил. 1.4 TDI + клапан EGR!
    make_cylinder("Intake_Manifold_Plenum_3Cyl", radius=0.034, depth=0.23, segments=18,
                  axis="X", location=(0.0, -0.126, 0.352), mat_name="cast_aluminum",
                  col=col, parent=eng_root)
    for ix, xc in enumerate([0.088, 0.0, -0.088]):
        make_tube_along_points(f"Intake_Runner_{ix+1}",
                               [(xc, -0.080, 0.328), (xc, -0.126, 0.352)],
                               radius=0.018, segments=10, samples=4,
                               mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("EGR_Valve_Assembly", radius=0.030, depth=0.078, segments=16,
                  axis="X", location=(0.140, -0.126, 0.355), bevel=0.005,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("EGR_Vacuum_Diaphragm", radius=0.028, depth=0.034, segments=16,
                  axis="Z", location=(0.140, -0.126, 0.405), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)

    # БОКОВОЙ ИНТЕРКУЛЕР (SMIC) В ПРАВОМ ПЕРЕДНЕМ УГЛУ + АЛЮМИНИЕВЫЙ ПАТРУБОК НАДДУВА 1.4 TDI!
    make_box("Intercooler_SMIC_Core_6N2", size=(0.145, 0.068, 0.185),
             location=(0.455, 1.615, 0.345), bevel=0.006,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    for zt, ttag in [(0.448, "Top"), (0.242, "Bot")]:
        make_box(f"Intercooler_SMIC_Tank_{ttag}", size=(0.150, 0.072, 0.036),
                 location=(0.455, 1.615, zt), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=root_parent)
    # Патрубок наддува от интеркулера SMIC к клапану EGR (фирменная блестящая труба 1.4 TDI под капотом!)
    make_tube_along_points("BoostPipe_SMIC_To_EGR",
                           [(0.455, 1.59, 0.458), (0.420, 1.48, 0.560),
                            (0.350, 1.24, 0.625), (0.275, 1.07, 0.638)],
                           radius=0.024, segments=12, samples=16, mat_name="machined_aluminum",
                           col=col, parent=root_parent)
    # Нижний патрубок наддува от холодной улитки турбины к интеркулеру
    make_tube_along_points("BoostPipe_Turbo_To_SMIC",
                           [(0.20, 1.06, 0.46), (0.36, 1.18, 0.31), (0.44, 1.56, 0.25)],
                           radius=0.023, segments=12, samples=14, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 4. КОМПАКТНЫЙ РАДИАТОР ОЖ, КОНДЕНСЕР A/C И ЭЛЕКТРОВЕНТИЛЯТОРЫ POLO A03 (Y=1.645!)
    make_box("Radiator_Coolant_Core", size=(0.56, 0.036, 0.34),
             location=(0.0, 1.645, 0.430), bevel=0.004,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Radiator_EndTank_{tag}", size=(0.044, 0.052, 0.35),
                 location=(side * 0.30, 1.645, 0.430), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("AC_Condenser_Core", size=(0.52, 0.020, 0.31),
             location=(0.0, 1.678, 0.430), bevel=0.003,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Radiator_Fan_Shroud", size=(0.54, 0.030, 0.33),
             location=(0.0, 1.608, 0.430), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    for fx, fr, ftag in [(-0.120, 0.135, "Main"), (0.135, 0.105, "AuxAC")]:
        make_hollow_cylinder(f"Cooling_Fan_Ring_{ftag}", r_outer=fr, r_inner=fr - 0.009,
                             depth=0.032, segments=26, axis="Y", location=(fx, 1.590, 0.430),
                             mat_name="trim_black_matte", col=col, parent=root_parent)
        make_cylinder(f"Cooling_Fan_Motor_{ftag}", radius=0.038, depth=0.044, segments=18,
                      axis="Y", location=(fx, 1.586, 0.430), mat_name="chassis_black",
                      col=col, parent=root_parent)
        for ib in range(7):
            ba = 2.0 * math.pi * ib / 7.0
            make_box(f"Cooling_Fan_Blade_{ftag}_{ib+1}", size=(0.024, 0.005, fr * 0.72),
                     location=(fx + math.sin(ba) * fr * 0.54, 1.590, 0.430 + math.cos(ba) * fr * 0.54),
                     rotation=(0.0, -ba, 0.28), mat_name="trim_black_matte", col=col, parent=root_parent)

    make_tube_along_points("Coolant_Upper_Hose",
                           [(-0.29, 1.62, 0.56), (-0.16, 1.55, 0.57), (-0.02, 1.34, 0.55)],
                           radius=0.018, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)
    make_tube_along_points("Coolant_Lower_Hose",
                           [(0.29, 1.62, 0.28), (0.31, 1.44, 0.30), (0.25, 1.31, 0.35)],
                           radius=0.018, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 5. ЛЕВАЯ СТОРОНА ПОДКАПОТКИ POLO 6N2 (-X): ФИЛЬТР + MAF + ПАТРУБОК К ТУРБИНЕ + АКБ!
    make_box("Airbox_Housing_Polo6N2", size=(0.21, 0.24, 0.16),
             location=(-0.485, 1.45, 0.535), bevel=0.014,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Airbox_ColdAir_Snorkel", size=(0.12, 0.14, 0.056),
             location=(-0.445, 1.61, 0.595), bevel=0.007,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("MAF_Sensor_Housing", radius=0.036, depth=0.075, segments=18,
                  axis="Y", location=(-0.445, 1.31, 0.575), mat_name="trim_black_matte",
                  col=col, parent=root_parent)
    make_tube_along_points("Intake_Hose_MAF_To_Turbo",
                           [(-0.445, 1.28, 0.575), (-0.30, 1.04, 0.595), (0.04, 1.02, 0.565), (0.18, 1.05, 0.500)],
                           radius=0.027, segments=12, samples=18, mat_name="rubber_black",
                           col=col, parent=root_parent)

    make_box("Battery_Tray_Support", size=(0.24, 0.18, 0.032),
             location=(-0.435, 1.16, 0.455), bevel=0.005,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_box("Battery_12V_Case_Polo6N2", size=(0.235, 0.168, 0.182),
             location=(-0.435, 1.16, 0.560), bevel=0.009,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Pos", radius=0.009, depth=0.020, segments=12,
                  axis="Z", location=(-0.350, 1.21, 0.658), mat_name="wire_red", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Neg", radius=0.009, depth=0.020, segments=12,
                  axis="Z", location=(-0.520, 1.21, 0.658), mat_name="machined_steel", col=col, parent=root_parent)
    make_tube_along_points("Battery_Pos_Cable",
                           [(-0.350, 1.21, 0.652), (-0.315, 1.25, 0.56), (-0.23, 1.32, 0.44), (-0.15, 1.36, 0.40)],
                           radius=0.0065, segments=8, samples=12, mat_name="wire_red", col=col, parent=root_parent)
    make_tube_along_points("Battery_Ground_Strap",
                           [(-0.520, 1.21, 0.656), (-0.56, 1.20, 0.57), (-0.48, 1.20, 0.46)],
                           radius=0.0065, segments=8, samples=10, mat_name="rubber_black", col=col, parent=root_parent)

    # 6. ПРАВАЯ СТОРОНА ПОДКАПОТКИ POLO 6N2 (+X): ШАР-БАЧОК G12, ОМЫВАТЕЛЬ, ГУР И ТОПЛИВНЫЙ ФИЛЬТР!
    make_cylinder("Coolant_ExpansionBall_Base", radius=0.066, depth=0.108, segments=24,
                  axis="Z", location=(0.485, 1.04, 0.625), bevel=0.032,
                  mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Coolant_ExpansionBall_LiquidG12", radius=0.058, depth=0.050, segments=22,
                  axis="Z", location=(0.485, 1.04, 0.604), bevel=0.016,
                  mat_name="coolant_g12", col=col, parent=root_parent)
    make_cylinder("Coolant_ExpansionBall_BlueCap", radius=0.030, depth=0.022, segments=18,
                  axis="Z", location=(0.485, 1.04, 0.688), bevel=0.004,
                  mat_name="cap_blue", col=col, parent=root_parent)
    make_box("Coolant_Tank_MountBracket", size=(0.10, 0.075, 0.075),
             location=(0.545, 1.04, 0.615), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("Coolant_Tank_ReturnHose",
                           [(0.43, 1.04, 0.60), (0.30, 1.16, 0.58), (0.16, 1.27, 0.53)],
                           radius=0.008, segments=8, samples=10, mat_name="rubber_black",
                           col=col, parent=root_parent)

    make_box("Washer_Fluid_Reservoir", size=(0.115, 0.175, 0.20),
             location=(0.525, 1.40, 0.525), bevel=0.016,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Washer_Filler_Neck", radius=0.022, depth=0.062, segments=14,
                  axis="Z", location=(0.510, 1.43, 0.648), mat_name="tank_translucent",
                  col=col, parent=root_parent)
    make_cylinder("Washer_Blue_Cap", radius=0.024, depth=0.012, segments=16,
                  axis="Z", location=(0.510, 1.43, 0.684), bevel=0.003,
                  mat_name="cap_blue", col=col, parent=root_parent)

    make_cylinder("PowerSteering_Reservoir", radius=0.038, depth=0.105, segments=18,
                  axis="Z", location=(0.415, 1.50, 0.545), bevel=0.007,
                  mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("PowerSteering_GreenCap", radius=0.024, depth=0.014, segments=16,
                  axis="Z", location=(0.415, 1.50, 0.602), bevel=0.003,
                  mat_name="cap_green", col=col, parent=root_parent)

    make_cylinder("Diesel_FuelFilter_Can", radius=0.040, depth=0.142, segments=22,
                  axis="Z", location=(0.495, 1.23, 0.545), bevel=0.005,
                  mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Diesel_FuelFilter_Clamp", size=(0.095, 0.072, 0.042),
             location=(0.548, 1.23, 0.555), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("FuelFilter_To_TandemPump_Hose",
                           [(0.47, 1.23, 0.620), (0.18, 1.15, 0.665), (-0.06, 1.18, 0.645)],
                           radius=0.006, segments=8, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 7. ВУТ, ГТЦ, БАЧОК DOT-4 И ГИДРОБЛОК ABS (слева у моторного щита Y=0.80!)
    make_cylinder("Brake_Booster_VacuumDrum", radius=0.105, depth=0.080, segments=26,
                  axis="Y", location=(-0.310, 0.795, 0.615), bevel=0.012,
                  mat_name="chassis_black", col=col, parent=root_parent)
    make_cylinder("Brake_MasterCylinder", radius=0.022, depth=0.125, segments=16,
                  axis="Y", location=(-0.310, 0.888, 0.615), mat_name="cast_aluminum",
                  col=col, parent=root_parent)
    make_box("Brake_Fluid_Reservoir", size=(0.068, 0.105, 0.070),
             location=(-0.310, 0.892, 0.682), bevel=0.009,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Brake_Fluid_YellowCap", radius=0.020, depth=0.014, segments=16,
                  axis="Z", location=(-0.310, 0.912, 0.722), bevel=0.003,
                  mat_name="cap_yellow", col=col, parent=root_parent)
    make_box("ABS_Pump_Block", size=(0.088, 0.095, 0.088),
             location=(-0.440, 0.905, 0.540), bevel=0.006,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_cylinder("ABS_Pump_Motor", radius=0.036, depth=0.068, segments=16,
                  axis="Y", location=(-0.440, 0.835, 0.540), mat_name="chassis_black",
                  col=col, parent=root_parent)
    make_box("ABS_Mount_Bracket", size=(0.125, 0.082, 0.085),
             location=(-0.445, 0.895, 0.485), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    for il in range(4):
        make_tube_along_points(
            f"ABS_BrakeLine_{il+1}",
            [(-0.310, 0.865 + 0.018 * il, 0.605), (-0.420, 0.890 + 0.012 * il, 0.565)],
            radius=0.003, segments=6, samples=6, mat_name="copper", col=col, parent=root_parent
        )
