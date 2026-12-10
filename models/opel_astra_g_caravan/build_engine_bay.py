# -*- coding: utf-8 -*-
"""
Подкапотное пространство Opel Astra G Caravan (1998) · 2.0 DTI 16V (X20DTL, в духе фото 02!):
- Характерная чёрно-серебристая крышка двигателя 'OPEL ECOTEC · DTI 16V' с логотипом Opel Blitz;
- Жёлтый масляный щуп, навесное (генератор, компрессор A/C, поликлиновый ремень);
- Выпускной коллектор + турбокомпрессор Garrett GT1549S с актуатором + впускной коллектор 16V + EGR;
- Интеркулер с полным трактом наддува, радиатор ОЖ, конденсер A/C, 2 электровентилятора и патрубки;
- Аутентичная компоновка Astra G (фото 02!):
  * справа по ходу (+X): прямоугольный корпус воздушного фильтра Opel с ДМРВ, бачок омывателя и дизельный фильтр;
  * слева по ходу (-X): АКБ в чёрном защитном чехле, блок реле/предохранителей Opel, расширительный бачок ОЖ,
    ВУТ, ГТЦ с бачком DOT-4 и гидроблок ABS!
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
    """Собирает всю обвязку поперечного Opel ECOTEC 2.0 DTI 16V и подкапотные агрегаты Astra G."""
    col = get_or_create_collection("07_Engine_Bay_Components")

    # 1. ХАРАКТЕРНАЯ ЧЁРНО-СЕРЕБРИСТАЯ КРЫШКА ДВИГАТЕЛЯ 'OPEL ECOTEC · DTI 16V' (фото 02!)
    cov = make_box("Engine_Cover_ECOTEC_20DTI", size=(0.45, 0.30, 0.034),
                   location=(0.010, 0.032, 0.448), bevel=0.015,
                   mat_name="engine_cover_ecotec", col=col, parent=eng_root)
    assign_planar_uv(cov.data, axis="Z", flip_x=True, flip_y=True)
    for (cx_m, cy_m, mtag) in [(-0.15, 0.08, "L"), (0.16, 0.08, "R"), (0.01, -0.06, "Rear")]:
        make_cylinder(f"Engine_Cover_MountPost_{mtag}", radius=0.010, depth=0.056, segments=10,
                      axis="Z", location=(cx_m, cy_m, 0.416), mat_name="rubber_black",
                      col=col, parent=eng_root)

    # Жёлтый масляный щуп Opel (чётко виден спереди двигателя на фото 02!)
    make_tube_along_points("Engine_Dipstick_Tube",
                           [(0.015, 0.084, 0.015), (0.015, 0.148, 0.345)],
                           radius=0.006, segments=10, samples=8, mat_name="dipstick_yellow",
                           col=col, parent=eng_root)
    make_hollow_cylinder("Engine_Dipstick_YellowRing", r_outer=0.018, r_inner=0.010, depth=0.010,
                         segments=16, axis="Y", location=(0.015, 0.152, 0.368),
                         mat_name="dipstick_yellow", col=col, parent=eng_root)

    # 2. НАВЕСНОЕ ОБОРУДОВАНИЕ НА ПРАВОМ ТОРЦЕ БЛОКА (+X) + ПОЛИКЛИНОВЫЙ РЕМЕНЬ!
    make_box("Accessory_Main_Bracket", size=(0.145, 0.140, 0.218),
             location=(0.152, 0.125, 0.088), bevel=0.008,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Alternator_100A_Body", radius=0.062, depth=0.125, segments=22,
                  axis="X", location=(0.172, 0.175, 0.136), bevel=0.008,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Alternator_Pulley", radius=0.028, depth=0.024, segments=18,
                  axis="X", location=(0.264, 0.175, 0.136), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Alternator_Shaft", radius=0.012, depth=0.044, segments=12,
                  axis="X", location=(0.242, 0.175, 0.136), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("AC_Compressor_Body", radius=0.054, depth=0.142, segments=20,
                  axis="X", location=(0.162, 0.168, -0.012), bevel=0.008,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("AC_Compressor_ClutchPulley", radius=0.045, depth=0.026, segments=22,
                  axis="X", location=(0.264, 0.168, -0.012), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("AC_Compressor_Shaft", radius=0.014, depth=0.040, segments=12,
                  axis="X", location=(0.242, 0.168, -0.012), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("WaterPump_Pulley_Serp", radius=0.036, depth=0.018, segments=20,
                  axis="X", location=(0.264, 0.085, 0.055), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("WaterPump_Body_Serp", radius=0.040, depth=0.086, segments=18,
                  axis="X", location=(0.192, 0.085, 0.055), bevel=0.006,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Crank_Serpentine_DamperPulley", radius=0.060, depth=0.026, segments=28,
                  axis="X", location=(0.264, 0.0, 0.0), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("Crank_Serpentine_Hub", radius=0.022, depth=0.042, segments=16,
                  axis="X", location=(0.242, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=eng_root)
    sb_pts = [
        (0.264,  0.000, -0.060), (0.264,  0.168, -0.057),
        (0.264,  0.213, -0.012), (0.264,  0.203,  0.136),
        (0.264,  0.172,  0.164), (0.264,  0.065,  0.084),
        (0.264, -0.056,  0.022), (0.264, -0.042, -0.042),
    ]
    make_tube_along_points("Serpentine_Drive_Belt", sb_pts, radius=0.007, segments=8,
                           samples=28, closed=True, mat_name="timing_belt",
                           col=col, parent=eng_root)

    # 3. ВЫПУСКНОЙ КОЛЛЕКТОР + ТУРБОКОМПРЕССОР GARRETT GT1549S + ВПУСК 16V + EGR!
    make_cylinder("Exhaust_Manifold_Collector", radius=0.028, depth=0.35, segments=16,
                  axis="X", location=(0.0, -0.128, 0.282), mat_name="exhaust_cast_iron",
                  col=col, parent=eng_root)
    for ix, xc in enumerate([0.1395, 0.0465, -0.0465, -0.1395]):
        make_tube_along_points(f"Exhaust_Runner_{ix+1}",
                               [(xc, -0.088, 0.292), (xc, -0.128, 0.282)],
                               radius=0.018, segments=10, samples=4,
                               mat_name="exhaust_cast_iron", col=col, parent=eng_root)
    p_turbo = Vector((0.015, -0.176, 0.212))
    make_cylinder("Turbo_Garrett_HotSide", radius=0.056, depth=0.064, segments=22,
                  axis="X", location=p_turbo + Vector((0.025, 0.0, 0.0)), bevel=0.010,
                  mat_name="exhaust_cast_iron", col=col, parent=eng_root)
    make_cylinder("Turbo_Garrett_CHRA", radius=0.032, depth=0.052, segments=16,
                  axis="X", location=p_turbo + Vector((-0.020, 0.0, 0.0)),
                  mat_name="cast_iron_block", col=col, parent=eng_root)
    make_cylinder("Turbo_Garrett_ColdSide", radius=0.060, depth=0.058, segments=22,
                  axis="X", location=p_turbo + Vector((-0.065, 0.0, 0.0)), bevel=0.012,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_tube_along_points("Turbo_Exhaust_FlangePipe",
                           [(0.015, -0.128, 0.282), p_turbo + Vector((0.025, 0.0, 0.038))],
                           radius=0.026, segments=12, samples=4, mat_name="exhaust_cast_iron",
                           col=col, parent=eng_root)
    make_cylinder("Turbo_Wastegate_Actuator", radius=0.028, depth=0.044, segments=16,
                  axis="Z", location=p_turbo + Vector((0.030, -0.048, 0.086)), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_tube_along_points("Turbo_Wastegate_Rod",
                           [p_turbo + Vector((0.030, -0.048, 0.064)), p_turbo + Vector((0.025, -0.015, 0.020))],
                           radius=0.0035, segments=6, samples=4, mat_name="machined_steel",
                           col=col, parent=eng_root)

    # Алюминиевый впускной коллектор 16V + клапан EGR
    make_cylinder("Intake_Manifold_16V_Plenum", radius=0.035, depth=0.36, segments=18,
                  axis="X", location=(0.010, -0.135, 0.365), mat_name="cast_aluminum",
                  col=col, parent=eng_root)
    for ix, xc in enumerate([0.1395, 0.0465, -0.0465, -0.1395]):
        make_tube_along_points(f"Intake_Runner_16V_{ix+1}",
                               [(xc, -0.088, 0.338), (xc, -0.135, 0.365)],
                               radius=0.019, segments=10, samples=4,
                               mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("EGR_Valve_OpelDTI", radius=0.032, depth=0.082, segments=16,
                  axis="X", location=(0.205, -0.135, 0.368), bevel=0.005,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("EGR_Vacuum_Diaphragm", radius=0.030, depth=0.036, segments=16,
                  axis="Z", location=(0.205, -0.135, 0.422), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)

    # 4. РАДИАТОР ОЖ, КОНДЕНСЕР A/C, 2 ВЕНТИЛЯТОРА И ИНТЕРКУЛЕР DTI!
    make_box("Radiator_Coolant_Core", size=(0.64, 0.038, 0.37),
             location=(0.0, 1.835, 0.448), bevel=0.004,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Radiator_EndTank_{tag}", size=(0.048, 0.056, 0.38),
                 location=(side * 0.34, 1.835, 0.448), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("AC_Condenser_Core", size=(0.60, 0.022, 0.34),
             location=(0.0, 1.872, 0.448), bevel=0.003,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Radiator_Fan_Shroud", size=(0.62, 0.032, 0.36),
             location=(0.0, 1.795, 0.448), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    for fx, fr, ftag in [(-0.150, 0.140, "Main"), (0.160, 0.120, "AuxAC")]:
        make_hollow_cylinder(f"Cooling_Fan_Ring_{ftag}", r_outer=fr, r_inner=fr - 0.010,
                             depth=0.034, segments=26, axis="Y", location=(fx, 1.775, 0.448),
                             mat_name="trim_black_matte", col=col, parent=root_parent)
        make_cylinder(f"Cooling_Fan_Motor_{ftag}", radius=0.040, depth=0.046, segments=18,
                      axis="Y", location=(fx, 1.770, 0.448), mat_name="chassis_black",
                      col=col, parent=root_parent)
        for ib in range(7):
            ba = 2.0 * math.pi * ib / 7.0
            make_box(f"Cooling_Fan_Blade_{ftag}_{ib+1}", size=(0.026, 0.005, fr * 0.72),
                     location=(fx + math.sin(ba) * fr * 0.54, 1.774, 0.448 + math.cos(ba) * fr * 0.54),
                     rotation=(0.0, -ba, 0.28), mat_name="trim_black_matte", col=col, parent=root_parent)

    make_tube_along_points("Coolant_Upper_Hose",
                           [(-0.33, 1.81, 0.60), (-0.17, 1.73, 0.61), (-0.02, 1.54, 0.58)],
                           radius=0.020, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)
    make_tube_along_points("Coolant_Lower_Hose",
                           [(0.33, 1.81, 0.29), (0.35, 1.62, 0.31), (0.28, 1.50, 0.37)],
                           radius=0.020, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # ИНТЕРКУЛЕР OPEL 2.0 DTI 16V (спереди справа за бампером + полный наддувный тракт!)
    make_box("Intercooler_DTI_Core", size=(0.18, 0.082, 0.21),
             location=(0.548, 1.775, 0.352), bevel=0.008,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Intercooler_DTI_Bracket", size=(0.12, 0.058, 0.14),
             location=(0.490, 1.775, 0.432), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("Boost_Pipe_Turbo_To_IC",
                           [(0.08, 1.22, 0.49), (0.35, 1.15, 0.41), (0.46, 1.52, 0.30), (0.53, 1.73, 0.28)],
                           radius=0.025, segments=12, samples=18, mat_name="trim_black_matte",
                           col=col, parent=root_parent)
    make_tube_along_points("Boost_Pipe_IC_To_EGR",
                           [(0.53, 1.73, 0.44), (0.50, 1.58, 0.60), (0.40, 1.36, 0.64), (0.33, 1.22, 0.65)],
                           radius=0.026, segments=12, samples=18, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 5. ПРАВАЯ СТОРОНА ПОДКАПОТКИ OPEL ASTRA G (+X, как на фото 02!): КОРПУС ВОЗДУШНОГО ФИЛЬТРА + ДМРВ + ОМЫВАТЕЛЬ!
    make_box("Airbox_Housing_Opel", size=(0.21, 0.27, 0.175),
             location=(0.545, 1.62, 0.565), bevel=0.015,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Airbox_ColdAir_Snorkel", size=(0.12, 0.15, 0.062),
             location=(0.495, 1.81, 0.625), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("MAF_Sensor_Bosch", radius=0.036, depth=0.082, segments=18,
                  axis="Y", location=(0.475, 1.46, 0.605), mat_name="trim_black_matte",
                  col=col, parent=root_parent)
    make_tube_along_points("Intake_Hose_MAF_To_Turbo",
                           [(0.475, 1.42, 0.605), (0.38, 1.18, 0.585), (0.14, 1.18, 0.545), (0.04, 1.22, 0.508)],
                           radius=0.030, segments=12, samples=18, mat_name="rubber_black",
                           col=col, parent=root_parent)
    # Дизельный топливный фильтр Opel 2.0 DTI справа за стаканом
    make_cylinder("Diesel_FuelFilter_Housing", radius=0.044, depth=0.145, segments=22,
                  axis="Z", location=(0.525, 1.14, 0.585), bevel=0.006,
                  mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Diesel_FuelFilter_Bracket", size=(0.12, 0.08, 0.045),
             location=(0.595, 1.14, 0.595), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("FuelFilter_To_VP44_Hose",
                           [(0.50, 1.16, 0.655), (0.36, 1.38, 0.630), (0.24, 1.56, 0.565)],
                           radius=0.006, segments=8, samples=10, mat_name="rubber_black",
                           col=col, parent=root_parent)
    # Бачок омывателя (справа внизу перед стаканом)
    make_box("Washer_Fluid_Reservoir", size=(0.12, 0.16, 0.18),
             location=(0.575, 1.44, 0.515), bevel=0.015,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Washer_Blue_Cap", radius=0.024, depth=0.014, segments=16,
                  axis="Z", location=(0.560, 1.46, 0.618), bevel=0.003,
                  mat_name="cap_blue", col=col, parent=root_parent)

    # 6. ЛЕВАЯ СТОРОНА ПОДКАПОТКИ OPEL ASTRA G (-X, как на фото 02!): АКБ В ЧЕХЛЕ + БЛОК ПРЕДОХРАНИТЕЛЕЙ + ОЖ + ВУТ + ABS!
    # АКБ 12V 74Ah в характерном чёрном термочехле Astra G (слева спереди — справа на фото 02!)
    make_box("Battery_Tray_Support", size=(0.27, 0.20, 0.034),
             location=(-0.475, 1.54, 0.488), bevel=0.005,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_box("Battery_12V_ThermoCover", size=(0.268, 0.185, 0.190),
             location=(-0.475, 1.54, 0.596), bevel=0.012,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Pos", radius=0.010, depth=0.022, segments=12,
                  axis="Z", location=(-0.38, 1.59, 0.700), mat_name="wire_red", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Neg", radius=0.010, depth=0.022, segments=12,
                  axis="Z", location=(-0.56, 1.59, 0.700), mat_name="machined_steel", col=col, parent=root_parent)
    make_tube_along_points("Battery_Pos_Cable",
                           [(-0.38, 1.59, 0.700), (-0.28, 1.62, 0.63), (-0.14, 1.56, 0.46)],
                           radius=0.007, segments=8, samples=10, mat_name="wire_red", col=col, parent=root_parent)
    make_tube_along_points("Battery_Ground_Strap",
                           [(-0.56, 1.59, 0.700), (-0.61, 1.54, 0.61), (-0.50, 1.50, 0.48)],
                           radius=0.007, segments=8, samples=10, mat_name="rubber_black", col=col, parent=root_parent)

    # Фирменный прямоугольный блок реле/предохранителей Opel у левого крыла (фото 02!)
    make_box("Opel_Relay_FuseBox", size=(0.135, 0.190, 0.088),
             location=(-0.545, 1.24, 0.625), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Opel_Relay_FuseBox_Bracket", size=(0.10, 0.14, 0.12),
             location=(-0.545, 1.24, 0.530), bevel=0.005,
             mat_name="chassis_black", col=col, parent=root_parent)

    # Расширительный бачок ОЖ Opel (полупрозрачный с оранжево-красным антифризом GM Dex-Cool!)
    make_box("Coolant_ExpansionTank_Opel", size=(0.155, 0.155, 0.115),
             location=(-0.355, 1.24, 0.655), bevel=0.028,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_box("Coolant_Liquid_DexCool", size=(0.135, 0.135, 0.056),
             location=(-0.355, 1.24, 0.635), bevel=0.018,
             mat_name="coolant_orange", col=col, parent=root_parent)
    make_cylinder("Coolant_Tank_BlackCap", radius=0.032, depth=0.024, segments=18,
                  axis="Z", location=(-0.355, 1.24, 0.722), bevel=0.005,
                  mat_name="trim_black_matte", col=col, parent=root_parent)
    make_tube_along_points("Coolant_Tank_Hose",
                           [(-0.28, 1.26, 0.635), (-0.16, 1.38, 0.605), (-0.02, 1.48, 0.555)],
                           radius=0.009, segments=8, samples=10, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 7. ВУТ, ГТЦ С БАЧКОМ DOT-4 И ГИДРОБЛОК ABS (слева у моторного щита — фото 02!)
    make_cylinder("Brake_Booster_VacuumDrum", radius=0.112, depth=0.082, segments=26,
                  axis="Y", location=(-0.330, 0.972, 0.640), bevel=0.012,
                  mat_name="chassis_black", col=col, parent=root_parent)
    make_cylinder("Brake_MasterCylinder", radius=0.024, depth=0.132, segments=16,
                  axis="Y", location=(-0.330, 1.070, 0.640), mat_name="cast_aluminum",
                  col=col, parent=root_parent)
    make_box("Brake_Fluid_Reservoir", size=(0.070, 0.112, 0.074),
             location=(-0.330, 1.075, 0.710), bevel=0.010,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Brake_Fluid_YellowCap", radius=0.022, depth=0.016, segments=16,
                  axis="Z", location=(-0.330, 1.098, 0.752), bevel=0.003,
                  mat_name="cap_yellow", col=col, parent=root_parent)
    make_box("ABS_Pump_Bosch53_Block", size=(0.092, 0.102, 0.092),
             location=(-0.470, 1.075, 0.555), bevel=0.006,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_cylinder("ABS_Pump_Motor", radius=0.035, depth=0.066, segments=18,
                  axis="Y", location=(-0.470, 1.150, 0.550), bevel=0.006,
                  mat_name="chassis_black", col=col, parent=root_parent)
    make_box("ABS_Mount_Bracket", size=(0.06, 0.088, 0.08),
             location=(-0.475, 1.075, 0.488), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    for it, dz_t in enumerate([-0.018, -0.006, 0.006, 0.018]):
        make_tube_along_points(f"ABS_BrakeLine_{it+1}",
                               [(-0.335, 1.08, 0.635 + dz_t), (-0.415, 1.08, 0.615 + dz_t), (-0.465, 1.08, 0.605)],
                               radius=0.003, segments=6, samples=8, mat_name="copper",
                               col=col, parent=root_parent)
