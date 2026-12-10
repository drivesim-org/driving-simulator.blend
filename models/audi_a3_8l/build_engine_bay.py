# -*- coding: utf-8 -*-
"""
Подкапотное пространство Audi A3 (8L, 1999) · 1.9 TDI (AHF, 110 л.с., платформа PQ34):
- Формованная акустическая крышка двигателя Audi 4-кольца + 1.9 TDI (audi_tdi_cover.png, красная 'I'!);
- Навесное спереди блока (генератор 120A, компрессор A/C, насос ГУР, поликлиновый ремень), щуп;
- Турбокомпрессор Garrett VNT-15 сзади блока, выпускной/впускной коллекторы, EGR и боковой интеркулер SMIC;
- Радиатор, конденсер, 2 электровентилятора, воздушный фильтр с ДМРВ, АКБ в кожухе с предохранителями,
  круглый бачок G12 с розовой ОЖ, бачок омывателя, ГУР, топливный фильтр дизеля, ВУТ, ГТЦ и ABS Mark 20!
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
    """Собирает всю обвязку поперечного 1.9 TDI (AHF) и подкапотные агрегаты Audi A3 8L."""
    col = get_or_create_collection("07_Engine_Bay_Components")
    dy = -0.122  # точный продольный сдвиг PQ34 относительно Golf IV Variant

    # 1. Формованная акустическая крышка Audi 1.9 TDI (4 кольца + 1.9 TDI с красной I!)
    cov = make_box("Engine_Cover_Audi_19TDI_AHF", size=(0.44, 0.28, 0.032),
                   location=(0.015, 0.035, 0.445), bevel=0.014,
                   mat_name="engine_cover_tdi", col=col, parent=eng_root)
    assign_planar_uv(cov.data, axis="Z", flip_x=True, flip_y=True)
    for (cx_m, cy_m, mtag) in [(-0.14, 0.08, "L"), (0.16, 0.08, "R"), (0.02, -0.05, "Rear")]:
        make_cylinder(f"Engine_Cover_MountPost_{mtag}", radius=0.010, depth=0.055, segments=10,
                      axis="Z", location=(cx_m, cy_m, 0.415), mat_name="rubber_black",
                      col=col, parent=eng_root)

    make_tube_along_points("Engine_Dipstick_Tube",
                           [(0.015, 0.082, 0.015), (0.015, 0.145, 0.345)],
                           radius=0.006, segments=10, samples=8, mat_name="dipstick_orange",
                           col=col, parent=eng_root)
    make_hollow_cylinder("Engine_Dipstick_HandleRing", r_outer=0.018, r_inner=0.010, depth=0.010,
                         segments=16, axis="Y", location=(0.015, 0.150, 0.368),
                         mat_name="dipstick_orange", col=col, parent=eng_root)

    # 2. Навесное спереди/справа блока + поликлиновый ремень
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

    # 3. Выпускной коллектор + турбина Garrett VNT-15 сзади блока + впуск + EGR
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

    # 4. Радиатор ОЖ, конденсер, 2 электровентилятора и боковой интеркулер SMIC справа!
    make_box("Radiator_Coolant_Core", size=(0.66, 0.038, 0.37),
             location=(0.0, 1.885 + dy, 0.450), bevel=0.004,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Radiator_EndTank_{tag}", size=(0.048, 0.056, 0.38),
                 location=(side * 0.35, 1.885 + dy, 0.450), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("AC_Condenser_Core", size=(0.62, 0.022, 0.34),
             location=(0.0, 1.922 + dy, 0.450), bevel=0.003,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Radiator_Fan_Shroud", size=(0.64, 0.032, 0.36),
             location=(0.0, 1.845 + dy, 0.450), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    for fx, fr, ftag in [(-0.155, 0.145, "Main"), (0.165, 0.125, "AuxAC")]:
        make_hollow_cylinder(f"Cooling_Fan_Ring_{ftag}", r_outer=fr, r_inner=fr - 0.010,
                             depth=0.034, segments=26, axis="Y", location=(fx, 1.825 + dy, 0.450),
                             mat_name="trim_black_matte", col=col, parent=root_parent)
        make_cylinder(f"Cooling_Fan_Motor_{ftag}", radius=0.042, depth=0.048, segments=18,
                      axis="Y", location=(fx, 1.820 + dy, 0.450), mat_name="chassis_black",
                      col=col, parent=root_parent)
        for ib in range(7):
            ba = 2.0 * math.pi * ib / 7.0
            make_box(f"Cooling_Fan_Blade_{ftag}_{ib+1}", size=(0.028, 0.005, fr * 0.72),
                     location=(fx + math.sin(ba) * fr * 0.54, 1.824 + dy, 0.450 + math.cos(ba) * fr * 0.54),
                     rotation=(0.0, -ba, 0.28), mat_name="trim_black_matte", col=col, parent=root_parent)

    make_tube_along_points("Coolant_Upper_Hose",
                           [(-0.34, 1.86 + dy, 0.60), (-0.18, 1.78 + dy, 0.61), (-0.02, 1.56 + dy, 0.59)],
                           radius=0.020, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)
    make_tube_along_points("Coolant_Lower_Hose",
                           [(0.34, 1.86 + dy, 0.30), (0.36, 1.66 + dy, 0.32), (0.28, 1.52 + dy, 0.38)],
                           radius=0.020, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)

    make_box("Intercooler_SMIC_Core", size=(0.18, 0.085, 0.21),
             location=(0.565, 1.825 + dy, 0.355), bevel=0.008,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Intercooler_SMIC_Bracket", size=(0.12, 0.06, 0.14),
             location=(0.505, 1.825 + dy, 0.435), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("Boost_Pipe_Turbo_To_SMIC",
                           [(0.08, 1.24 + dy, 0.50), (0.36, 1.16 + dy, 0.42),
                            (0.48, 1.54 + dy, 0.30), (0.55, 1.78 + dy, 0.28)],
                           radius=0.025, segments=12, samples=18, mat_name="trim_black_matte",
                           col=col, parent=root_parent)
    make_tube_along_points("Boost_Pipe_SMIC_To_EGR",
                           [(0.55, 1.78 + dy, 0.45), (0.52, 1.62 + dy, 0.62),
                            (0.42, 1.38 + dy, 0.66), (0.33, 1.24 + dy, 0.67)],
                           radius=0.026, segments=12, samples=18, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 5. Левая сторона (-X): воздушный фильтр + ДМРВ Bosch + АКБ в кожухе с предохранителями
    make_box("Airbox_Housing_AudiA3", size=(0.24, 0.28, 0.175),
             location=(-0.545, 1.68 + dy, 0.565), bevel=0.016,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Airbox_ColdAir_Snorkel", size=(0.14, 0.16, 0.062),
             location=(-0.50, 1.86 + dy, 0.630), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("MAF_Sensor_Bosch", radius=0.036, depth=0.085, segments=18,
                  axis="Y", location=(-0.47, 1.52 + dy, 0.605), mat_name="trim_black_matte",
                  col=col, parent=root_parent)
    make_tube_along_points("Intake_Hose_MAF_To_Turbo",
                           [(-0.47, 1.48 + dy, 0.605), (-0.36, 1.20 + dy, 0.595),
                            (-0.12, 1.18 + dy, 0.560), (0.04, 1.23 + dy, 0.515)],
                           radius=0.030, segments=12, samples=18, mat_name="rubber_black",
                           col=col, parent=root_parent)

    make_box("Battery_Tray_Support", size=(0.28, 0.21, 0.035),
             location=(-0.46, 1.38 + dy, 0.490), bevel=0.005,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_box("Battery_12V_Case_AudiA3", size=(0.275, 0.185, 0.192),
             location=(-0.46, 1.38 + dy, 0.600), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Battery_Top_FuseBox", size=(0.165, 0.095, 0.024),
             location=(-0.44, 1.37 + dy, 0.708), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Pos", radius=0.010, depth=0.022, segments=12,
                  axis="Z", location=(-0.36, 1.43 + dy, 0.702), mat_name="wire_red", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Neg", radius=0.010, depth=0.022, segments=12,
                  axis="Z", location=(-0.56, 1.43 + dy, 0.702), mat_name="machined_steel", col=col, parent=root_parent)
    make_tube_along_points("Battery_Pos_Cable",
                           [(-0.36, 1.43 + dy, 0.700), (-0.28, 1.56 + dy, 0.635), (-0.14, 1.58 + dy, 0.46)],
                           radius=0.007, segments=8, samples=10, mat_name="wire_red", col=col, parent=root_parent)
    make_tube_along_points("Battery_Ground_Strap",
                           [(-0.56, 1.43 + dy, 0.700), (-0.61, 1.42 + dy, 0.615), (-0.51, 1.42 + dy, 0.49)],
                           radius=0.007, segments=8, samples=10, mat_name="rubber_black", col=col, parent=root_parent)

    # 6. Правая сторона (+X): круглый бачок G12, бачок омывателя, бачок ГУР и топливный фильтр дизеля
    make_cylinder("Coolant_ExpansionBall_Base", radius=0.072, depth=0.115, segments=24,
                  axis="Z", location=(0.545, 1.24 + dy, 0.665), bevel=0.036,
                  mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Coolant_ExpansionBall_LiquidG12", radius=0.064, depth=0.056, segments=22,
                  axis="Z", location=(0.545, 1.24 + dy, 0.642), bevel=0.018,
                  mat_name="coolant_g12", col=col, parent=root_parent)
    make_cylinder("Coolant_ExpansionBall_BlueCap", radius=0.034, depth=0.024, segments=18,
                  axis="Z", location=(0.545, 1.24 + dy, 0.732), bevel=0.005,
                  mat_name="cap_blue", col=col, parent=root_parent)
    make_box("Coolant_Tank_MountBracket", size=(0.12, 0.08, 0.08),
             location=(0.615, 1.24 + dy, 0.655), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("Coolant_Tank_ReturnHose",
                           [(0.48, 1.24 + dy, 0.642), (0.34, 1.38 + dy, 0.615), (0.18, 1.48 + dy, 0.56)],
                           radius=0.009, segments=8, samples=10, mat_name="rubber_black",
                           col=col, parent=root_parent)

    make_box("Washer_Fluid_Reservoir", size=(0.13, 0.20, 0.21),
             location=(0.585, 1.62 + dy, 0.552), bevel=0.018,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Washer_Filler_Neck", radius=0.024, depth=0.068, segments=14,
                  axis="Z", location=(0.565, 1.66 + dy, 0.684), mat_name="tank_translucent",
                  col=col, parent=root_parent)
    make_cylinder("Washer_Blue_Cap", radius=0.026, depth=0.012, segments=16,
                  axis="Z", location=(0.565, 1.66 + dy, 0.722), bevel=0.003,
                  mat_name="cap_blue", col=col, parent=root_parent)

    make_cylinder("PowerSteering_Reservoir", radius=0.042, depth=0.112, segments=18,
                  axis="Z", location=(0.455, 1.72 + dy, 0.578), bevel=0.008,
                  mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("PowerSteering_GreenCap", radius=0.026, depth=0.016, segments=16,
                  axis="Z", location=(0.455, 1.72 + dy, 0.640), bevel=0.003,
                  mat_name="cap_green", col=col, parent=root_parent)

    make_cylinder("Diesel_FuelFilter_Can", radius=0.044, depth=0.152, segments=22,
                  axis="Z", location=(0.545, 1.44 + dy, 0.578), bevel=0.005,
                  mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Diesel_FuelFilter_Clamp", size=(0.11, 0.08, 0.045),
             location=(0.610, 1.44 + dy, 0.588), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("FuelFilter_To_VP37_Hose",
                           [(0.52, 1.46 + dy, 0.656), (0.38, 1.56 + dy, 0.632), (0.24, 1.58 + dy, 0.575)],
                           radius=0.006, segments=8, samples=10, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 7. ВУТ, ГТЦ, бачок DOT-4 и гидроблок ABS Mark 20
    make_cylinder("Brake_Booster_VacuumDrum", radius=0.115, depth=0.085, segments=26,
                  axis="Y", location=(-0.335, 0.975 + dy, 0.638), bevel=0.012,
                  mat_name="chassis_black", col=col, parent=root_parent)
    make_cylinder("Brake_MasterCylinder", radius=0.024, depth=0.135, segments=16,
                  axis="Y", location=(-0.335, 1.075 + dy, 0.638), mat_name="cast_aluminum",
                  col=col, parent=root_parent)
    make_box("Brake_Fluid_Reservoir", size=(0.072, 0.115, 0.076),
             location=(-0.335, 1.080 + dy, 0.708), bevel=0.010,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Brake_Fluid_YellowCap", radius=0.022, depth=0.016, segments=16,
                  axis="Z", location=(-0.335, 1.105 + dy, 0.750), bevel=0.003,
                  mat_name="cap_yellow", col=col, parent=root_parent)
    make_box("ABS_Pump_Mark20_Block", size=(0.095, 0.105, 0.095),
             location=(-0.475, 1.095 + dy, 0.560), bevel=0.006,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_cylinder("ABS_Pump_Motor", radius=0.036, depth=0.068, segments=18,
                  axis="Y", location=(-0.475, 1.175 + dy, 0.555), bevel=0.006,
                  mat_name="chassis_black", col=col, parent=root_parent)
    make_box("ABS_Mount_Bracket", size=(0.06, 0.09, 0.08),
             location=(-0.485, 1.095 + dy, 0.492), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    for it, dz_t in enumerate([-0.018, -0.006, 0.006, 0.018]):
        make_tube_along_points(f"ABS_BrakeLine_{it+1}",
                               [(-0.34, 1.09 + dy, 0.635 + dz_t),
                                (-0.42, 1.09 + dy, 0.615 + dz_t),
                                (-0.47, 1.09 + dy, 0.605)],
                               radius=0.003, segments=6, samples=8, mat_name="copper",
                               col=col, parent=root_parent)
