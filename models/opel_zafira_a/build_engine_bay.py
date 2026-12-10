# -*- coding: utf-8 -*-
"""
Подкапотное пространство Opel Zafira A (1999) · 2.0 DTI 16V (X20DTL / Y20DTH, ECOTEC):
- Фирменная крышка двигателя 'OPEL ECOTEC · DTI 16V' с объёмной 3D-эмблемой Opel Blitz сверху!
- Жёлтый масляный щуп, навесное (генератор 100A, компрессор A/C, помпа ОЖ, поликлиновой ремень);
- Выпускной коллектор + турбина Garrett GT15 сзади блока + актуатор вестгейта;
- Алюминиевый 16V впускной коллектор с клапаном EGR + интеркулер + полный тракт наддува;
- Радиатор ОЖ + конденсер A/C + 2 вентилятора + патрубки ОЖ;
- Компоновка Zafira A (Y = 1.155..1.922):
  слева — АКБ 12V с блоком предохранителей, бачок ОЖ Opel (Dex-Cool) с жёлтой крышкой, ВУТ/ГТЦ и ABS Bosch 5.3;
  справа — корпус воздушного фильтра с Bosch MAF, бачок омывателя и корпус дизельного фильтра!
Все агрегаты строго под коротким крутым капотом Zafira A и жёстко закреплены (0 висящих деталей!).
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, assign_planar_uv, make_opel_blitz_emblem,
)


def build_engine_bay(root_parent, eng_root):
    """Собирает всю обвязку поперечного 2.0 DTI 16V (ECOTEC) и подкапотные агрегаты Opel Zafira A."""
    col = get_or_create_collection("07_Engine_Bay_Components")

    # 1. ФИРМЕННАЯ КРЫШКА ДВИГАТЕЛЯ 'OPEL ECOTEC · DTI 16V' + 3D-МОЛНИЯ OPEL BLITZ СВЕРХУ!
    cov = make_box("Engine_Cover_ECOTEC_DTI16V", size=(0.44, 0.28, 0.032),
                   location=(0.015, 0.032, 0.442), bevel=0.014,
                   mat_name="engine_cover_ecotec", col=col, parent=eng_root)
    assign_planar_uv(cov.data, axis="Z", flip_x=True, flip_y=True)
    for (cx_m, cy_m, mtag) in [(-0.15, 0.08, "L"), (0.17, 0.08, "R"), (0.02, -0.05, "Rear")]:
        make_cylinder(f"Engine_Cover_MountPost_{mtag}", radius=0.010, depth=0.055, segments=10,
                      axis="Z", location=(cx_m, cy_m, 0.412), mat_name="rubber_black",
                      col=col, parent=eng_root)
    # Объёмная хромированная 3D-эмблема Opel Blitz точно на медальоне крышки ECOTEC!
    make_opel_blitz_emblem(
        "EngineCover_Opel_Blitz", radius=0.038, depth=0.009, axis="Z", face_sign=1.0,
        location=(0.132, 0.032, 0.461), rotation=(0.0, 0.0, math.pi),
        col=col, parent=eng_root, with_backing=True, backing_mat="gloss_black"
    )

    # Жёлтый масляный щуп Opel
    make_tube_along_points("Engine_Dipstick_Tube",
                           [(0.018, 0.082, 0.015), (0.018, 0.145, 0.340)],
                           radius=0.006, segments=10, samples=8, mat_name="dipstick_yellow",
                           col=col, parent=eng_root)
    make_hollow_cylinder("Engine_Dipstick_HandleRing", r_outer=0.018, r_inner=0.010, depth=0.010,
                         segments=16, axis="Y", location=(0.018, 0.150, 0.364),
                         mat_name="dipstick_yellow", col=col, parent=eng_root)

    # 2. НАВЕСНОЕ ОБОРУДОВАНИЕ СПЕРЕДИ/СПРАВА БЛОКА
    make_box("Accessory_Main_Bracket", size=(0.145, 0.140, 0.220),
             location=(0.150, 0.125, 0.090), bevel=0.008,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Alternator_100A_Body", radius=0.062, depth=0.122, segments=22,
                  axis="X", location=(0.172, 0.175, 0.138), bevel=0.008,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Alternator_Pulley", radius=0.028, depth=0.024, segments=18,
                  axis="X", location=(0.264, 0.175, 0.138), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Alternator_Shaft", radius=0.012, depth=0.045, segments=12,
                  axis="X", location=(0.242, 0.175, 0.138), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("AC_Compressor_Body", radius=0.054, depth=0.140, segments=20,
                  axis="X", location=(0.162, 0.168, -0.012), bevel=0.008,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("AC_Compressor_ClutchPulley", radius=0.044, depth=0.026, segments=22,
                  axis="X", location=(0.264, 0.168, -0.012), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("AC_Compressor_Shaft", radius=0.014, depth=0.040, segments=12,
                  axis="X", location=(0.242, 0.168, -0.012), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("WaterPump_Body", radius=0.038, depth=0.086, segments=18,
                  axis="X", location=(0.192, 0.085, 0.055), bevel=0.006,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("WaterPump_Pulley", radius=0.035, depth=0.018, segments=20,
                  axis="X", location=(0.264, 0.085, 0.055), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("Crank_Serpentine_DamperPulley", radius=0.062, depth=0.026, segments=28,
                  axis="X", location=(0.264, 0.0, 0.0), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("Crank_Serpentine_Hub", radius=0.022, depth=0.042, segments=16,
                  axis="X", location=(0.242, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=eng_root)
    sb_pts = [
        (0.264,  0.000, -0.062), (0.264,  0.168, -0.056),
        (0.264,  0.212, -0.012), (0.264,  0.203,  0.138),
        (0.264,  0.165,  0.166), (0.264,  0.065,  0.085),
        (0.264, -0.058,  0.022), (0.264, -0.044, -0.044),
    ]
    make_tube_along_points("Serpentine_Drive_Belt", sb_pts, radius=0.007, segments=8,
                           samples=28, closed=True, mat_name="serpentine_belt",
                           col=col, parent=eng_root)

    # 3. ВЫПУСКНОЙ КОЛЛЕКТОР + ТУРБИНА GARRETT GT15 СЗАДИ БЛОКА + 16V ВПУСК + EGR
    make_cylinder("Exhaust_Manifold_Collector", radius=0.028, depth=0.36, segments=16,
                  axis="X", location=(0.0, -0.128, 0.282), mat_name="exhaust_cast_iron",
                  col=col, parent=eng_root)
    for ix, xc in enumerate([0.1395, 0.0465, -0.0465, -0.1395]):
        make_tube_along_points(f"Exhaust_Runner_{ix+1}",
                               [(xc, -0.088, 0.292), (xc, -0.128, 0.282)],
                               radius=0.018, segments=10, samples=4,
                               mat_name="exhaust_cast_iron", col=col, parent=eng_root)
    p_turbo = Vector((0.015, -0.175, 0.212))
    make_cylinder("Turbo_Garrett_HotSide_Turbine", radius=0.058, depth=0.064, segments=22,
                  axis="X", location=p_turbo + Vector((0.025, 0.0, 0.0)), bevel=0.010,
                  mat_name="exhaust_cast_iron", col=col, parent=eng_root)
    make_cylinder("Turbo_Garrett_CHRA_Core", radius=0.032, depth=0.052, segments=16,
                  axis="X", location=p_turbo + Vector((-0.020, 0.0, 0.0)),
                  mat_name="cast_iron_block", col=col, parent=eng_root)
    make_cylinder("Turbo_Garrett_ColdSide_Compressor", radius=0.062, depth=0.058, segments=22,
                  axis="X", location=p_turbo + Vector((-0.065, 0.0, 0.0)), bevel=0.012,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_tube_along_points("Turbo_Exhaust_FlangePipe",
                           [(0.015, -0.128, 0.282), p_turbo + Vector((0.025, 0.0, 0.038))],
                           radius=0.026, segments=12, samples=4, mat_name="exhaust_cast_iron",
                           col=col, parent=eng_root)
    make_cylinder("Turbo_Wastegate_ActuatorCan", radius=0.027, depth=0.042, segments=16,
                  axis="Z", location=p_turbo + Vector((0.030, -0.048, 0.086)), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_tube_along_points("Turbo_Wastegate_ActuatorRod",
                           [p_turbo + Vector((0.030, -0.048, 0.064)), p_turbo + Vector((0.025, -0.015, 0.020))],
                           radius=0.0035, segments=6, samples=4, mat_name="machined_steel",
                           col=col, parent=eng_root)

    make_cylinder("Intake_Manifold_16V_Plenum", radius=0.034, depth=0.36, segments=18,
                  axis="X", location=(0.010, -0.132, 0.362), mat_name="cast_aluminum",
                  col=col, parent=eng_root)
    for ix, xc in enumerate([0.1395, 0.0465, -0.0465, -0.1395]):
        make_tube_along_points(f"Intake_Runner_{ix+1}",
                               [(xc, -0.088, 0.336), (xc, -0.132, 0.362)],
                               radius=0.019, segments=10, samples=4,
                               mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("EGR_Valve_Assembly", radius=0.032, depth=0.080, segments=16,
                  axis="X", location=(0.200, -0.132, 0.365), bevel=0.005,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("EGR_Vacuum_Diaphragm", radius=0.029, depth=0.036, segments=16,
                  axis="Z", location=(0.200, -0.132, 0.418), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)

    # 4. РАДИАТОР ОЖ, КОНДЕНСЕР A/C, 2 ВЕНТИЛЯТОРА И ИНТЕРКУЛЕР (Y = 1.84..1.90!)
    make_box("Radiator_Coolant_Core", size=(0.66, 0.036, 0.38),
             location=(0.0, 1.868, 0.463), bevel=0.004,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Radiator_EndTank_{tag}", size=(0.046, 0.054, 0.39),
                 location=(side * 0.35, 1.868, 0.463), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("AC_Condenser_Core", size=(0.62, 0.022, 0.35),
             location=(0.0, 1.902, 0.463), bevel=0.003,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Radiator_Fan_Shroud", size=(0.64, 0.030, 0.37),
             location=(0.0, 1.828, 0.463), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    for fx, fr, ftag in [(-0.155, 0.144, "Main"), (0.165, 0.124, "AuxAC")]:
        make_hollow_cylinder(f"Cooling_Fan_Ring_{ftag}", r_outer=fr, r_inner=fr - 0.010,
                             depth=0.032, segments=26, axis="Y", location=(fx, 1.808, 0.463),
                             mat_name="trim_black_matte", col=col, parent=root_parent)
        make_cylinder(f"Cooling_Fan_Motor_{ftag}", radius=0.040, depth=0.046, segments=18,
                      axis="Y", location=(fx, 1.802, 0.463), mat_name="chassis_black",
                      col=col, parent=root_parent)
        for ib in range(7):
            ba = 2.0 * math.pi * ib / 7.0
            make_box(f"Cooling_Fan_Blade_{ftag}_{ib+1}", size=(0.026, 0.005, fr * 0.72),
                     location=(fx + math.sin(ba) * fr * 0.54, 1.806, 0.463 + math.cos(ba) * fr * 0.54),
                     rotation=(0.0, -ba, 0.28), mat_name="trim_black_matte", col=col, parent=root_parent)

    # Патрубки охлаждения к блоку (Y_ENG_CENTER = 1.485)
    make_tube_along_points("Coolant_Upper_Hose",
                           [(-0.34, 1.84, 0.62), (-0.18, 1.76, 0.64), (-0.02, 1.60, 0.62)],
                           radius=0.019, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)
    make_tube_along_points("Coolant_Lower_Hose",
                           [(0.34, 1.84, 0.31), (0.36, 1.68, 0.34), (0.28, 1.56, 0.41)],
                           radius=0.019, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # ИНТЕРКУЛЕР 2.0 DTI 16V СПРАВА СПЕРЕДИ + ПОЛНЫЙ ТРАКТ НАДДУВА ОТ ТУРБИНЫ GARRETT!
    make_box("Intercooler_DTI_Core", size=(0.17, 0.080, 0.20),
             location=(0.555, 1.810, 0.368), bevel=0.008,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Intercooler_DTI_Bracket", size=(0.12, 0.06, 0.14),
             location=(0.495, 1.810, 0.445), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("Boost_Pipe_Turbo_To_IC",
                           [(0.08, 1.28, 0.53), (0.37, 1.22, 0.44), (0.48, 1.56, 0.31), (0.54, 1.77, 0.29)],
                           radius=0.024, segments=12, samples=18, mat_name="trim_black_matte",
                           col=col, parent=root_parent)
    make_tube_along_points("Boost_Pipe_IC_To_EGR",
                           [(0.54, 1.77, 0.46), (0.51, 1.62, 0.63), (0.42, 1.42, 0.68), (0.33, 1.29, 0.69)],
                           radius=0.025, segments=12, samples=18, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 5. ЛЕВАЯ СТОРОНА ПОДКАПОТКИ (-X): АКБ 12V + РЕЛЕЙНЫЙ БЛОК + ВУТ/ГТЦ + ABS BOSCH 5.3!
    make_box("Battery_Tray_Support", size=(0.27, 0.20, 0.034),
             location=(-0.455, 1.66, 0.495), bevel=0.005,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_box("Battery_12V_Case_Opel", size=(0.265, 0.180, 0.190),
             location=(-0.455, 1.66, 0.605), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Battery_RelayBox_Opel", size=(0.145, 0.115, 0.075),
             location=(-0.465, 1.46, 0.545), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Pos", radius=0.010, depth=0.022, segments=12,
                  axis="Z", location=(-0.36, 1.71, 0.708), mat_name="wire_red", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Neg", radius=0.010, depth=0.022, segments=12,
                  axis="Z", location=(-0.55, 1.71, 0.708), mat_name="machined_steel", col=col, parent=root_parent)
    make_tube_along_points("Battery_Pos_Cable",
                           [(-0.36, 1.71, 0.708), (-0.27, 1.72, 0.64), (-0.14, 1.62, 0.48)],
                           radius=0.007, segments=8, samples=10, mat_name="wire_red", col=col, parent=root_parent)
    make_tube_along_points("Battery_Ground_Strap",
                           [(-0.55, 1.71, 0.708), (-0.60, 1.68, 0.61), (-0.50, 1.66, 0.495)],
                           radius=0.007, segments=8, samples=10, mat_name="rubber_black", col=col, parent=root_parent)

    # Расширительный бачок ОЖ Opel (чисто впереди левого стакана McPherson — 0 пересечений со стаканом!)
    make_box("Coolant_ExpansionTank_Opel", size=(0.145, 0.138, 0.102),
             location=(-0.565, 1.53, 0.718), bevel=0.026,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_box("Coolant_ExpansionTank_DexCool", size=(0.125, 0.118, 0.050),
             location=(-0.565, 1.53, 0.695), bevel=0.014,
             mat_name="coolant_dexcool", col=col, parent=root_parent)
    make_cylinder("Coolant_ExpansionTank_YellowCap", radius=0.029, depth=0.022, segments=18,
                  axis="Z", location=(-0.565, 1.53, 0.776), bevel=0.004,
                  mat_name="cap_yellow", col=col, parent=root_parent)
    make_box("Coolant_Tank_MountBracket", size=(0.11, 0.08, 0.08),
             location=(-0.625, 1.53, 0.700), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("Coolant_Tank_ReturnHose",
                           [(-0.49, 1.53, 0.69), (-0.28, 1.54, 0.64), (-0.08, 1.54, 0.59)],
                           radius=0.009, segments=8, samples=10, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 6. ПРАВАЯ СТОРОНА ПОДКАПОТКИ (+X): ВОЗДУШНЫЙ ФИЛЬТР + BOSCH MAF + ОМЫВАТЕЛЬ + ДИЗЕЛЬНЫЙ ФИЛЬТР!
    make_box("Airbox_Housing_Zafira", size=(0.22, 0.25, 0.17),
             location=(0.545, 1.66, 0.590), bevel=0.016,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Airbox_ColdAir_Snorkel", size=(0.13, 0.15, 0.062),
             location=(0.50, 1.84, 0.650), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("MAF_Sensor_Bosch", radius=0.034, depth=0.082, segments=18,
                  axis="Y", location=(0.48, 1.51, 0.625), mat_name="trim_black_matte",
                  col=col, parent=root_parent)
    make_tube_along_points("Intake_Hose_MAF_To_Turbo",
                           [(0.48, 1.47, 0.625), (0.36, 1.26, 0.615), (0.14, 1.24, 0.575), (0.04, 1.28, 0.545)],
                           radius=0.029, segments=12, samples=18, mat_name="rubber_black",
                           col=col, parent=root_parent)

    make_box("Washer_Fluid_Reservoir", size=(0.115, 0.16, 0.19),
             location=(0.565, 1.50, 0.565), bevel=0.016,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Washer_Filler_Neck", radius=0.022, depth=0.064, segments=14,
                  axis="Z", location=(0.555, 1.50, 0.685), mat_name="tank_translucent",
                  col=col, parent=root_parent)
    make_cylinder("Washer_Blue_Cap", radius=0.024, depth=0.012, segments=16,
                  axis="Z", location=(0.555, 1.50, 0.720), bevel=0.003,
                  mat_name="cap_blue", col=col, parent=root_parent)

    # Корпус топливного фильтра дизеля 2.0 DTI + трубка к ТНВД Bosch VP44
    make_cylinder("Diesel_FuelFilter_Housing", radius=0.044, depth=0.148, segments=22,
                  axis="Z", location=(0.515, 1.27, 0.615), bevel=0.005,
                  mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Diesel_FuelFilter_Clamp", size=(0.11, 0.08, 0.045),
             location=(0.580, 1.27, 0.625), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("FuelFilter_To_VP44_Hose",
                           [(0.48, 1.30, 0.690), (0.34, 1.48, 0.655), (0.24, 1.62, 0.605)],
                           radius=0.006, segments=8, samples=10, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 7. ВУТ, ГТЦ, БАЧОК DOT-4 И ГИДРОБЛОК BOSCH ABS 5.3 (слева у моторного щита Y = 1.155!)
    make_cylinder("Brake_Booster_VacuumDrum", radius=0.114, depth=0.082, segments=26,
                  axis="Y", location=(-0.345, 1.215, 0.688), bevel=0.012,
                  mat_name="chassis_black", col=col, parent=root_parent)
    make_cylinder("Brake_MasterCylinder", radius=0.023, depth=0.130, segments=16,
                  axis="Y", location=(-0.345, 1.312, 0.688), mat_name="cast_aluminum",
                  col=col, parent=root_parent)
    make_box("Brake_Fluid_Reservoir", size=(0.070, 0.112, 0.072),
             location=(-0.345, 1.318, 0.755), bevel=0.010,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Brake_Fluid_YellowCap", radius=0.021, depth=0.015, segments=16,
                  axis="Z", location=(-0.345, 1.340, 0.796), bevel=0.003,
                  mat_name="cap_yellow", col=col, parent=root_parent)
    make_box("ABS_Bosch53_Block", size=(0.092, 0.100, 0.092),
             location=(-0.480, 1.265, 0.580), bevel=0.006,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_cylinder("ABS_Bosch53_Motor", radius=0.035, depth=0.066, segments=18,
                  axis="Y", location=(-0.480, 1.342, 0.576), bevel=0.006,
                  mat_name="chassis_black", col=col, parent=root_parent)
    make_box("ABS_Mount_Bracket", size=(0.06, 0.09, 0.09),
             location=(-0.485, 1.265, 0.505), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    for it, dz_t in enumerate([-0.018, -0.006, 0.006, 0.018]):
        make_tube_along_points(f"ABS_BrakeLine_{it+1}",
                               [(-0.35, 1.33, 0.68 + dz_t), (-0.43, 1.31, 0.65 + dz_t), (-0.48, 1.27, 0.62)],
                               radius=0.003, segments=6, samples=8, mat_name="copper",
                               col=col, parent=root_parent)
