# -*- coding: utf-8 -*-
"""
Подкапотное пространство VW T4 2.5 TDI (ACV, 102 л.с., 5-цилиндровый):
- КУЛЬТОВЫЙ ВЕРХНИЙ ИНТЕРКУЛЕР (TMIC — Top-Mounted Intercooler) над поперечным 5-цил. двигателем,
  с алюминиевым оребрённым сердечником, чёрным направляющим диффузором прямо под щелевой решёткой капота,
  патрубками наддува от турбины KKK K14 и табличкой 2.5 TDI ACV!
- 5-цилиндровый выпускной коллектор + турбокомпрессор KKK K14 с вестгейтом сзади блока (-Y);
- 5-цилиндровый алюминиевый впускной коллектор + клапан EGR;
- Навесное (генератор 120A, компрессор A/C, насос ГУР, поликлиновый ремень) на правом торце (+X);
- Радиатор ОЖ + конденсер + 2 крупных электровентилятора в диффузоре;
- Штатная компоновка T4: воздушный фильтр справа (+X), АКБ 12V 85Ah слева (-X),
  сферический расширительный бачок G12 с розовой ОЖ, бачок омывателя, бачок ГУР,
  топливный фильтр дизеля, ВУТ/ГТЦ с бачком DOT-4 и гидроблок ABS!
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
    """Собирает навесное 5-цил. 2.5 TDI (ACV), верхний интеркулер TMIC и все узлы подкапотки T4."""
    col = get_or_create_collection("07_Engine_Bay_Components")

    # 1. КУЛЬТОВЫЙ ВЕРХНИЙ ИНТЕРКУЛЕР (TMIC) VW T4 2.5 TDI (ACV) НАД 5-ЦИЛ. ДВИГАТЕЛЕМ!
    # Расположен строго под чёрной воздухозаборной решёткой капота (мировые Y ≈ 1.56..1.84, Z ≈ 0.87..0.96)!
    tmic_y, tmic_z = 1.66, 0.915
    tmic_x = 0.08
    # Алюминиевый оребрённый сердечник TMIC
    ic_core = make_box("Intercooler_TMIC_Core", size=(0.38, 0.23, 0.056),
                       location=(tmic_x, tmic_y, tmic_z), rotation=(-0.22, 0.0, 0.0), bevel=0.008,
                       mat_name="intercooler_fins", col=col, parent=root_parent)
    assign_planar_uv(ic_core.data, axis="Z")
    # Левый и правый чёрные пластиковые бачки интеркулера TMIC
    for dx_t, ttag in [(-0.215, "L"), (0.215, "R")]:
        make_box(f"Intercooler_TMIC_EndTank_{ttag}", size=(0.056, 0.245, 0.068),
                 location=(tmic_x + dx_t, tmic_y, tmic_z), rotation=(-0.22, 0.0, 0.0), bevel=0.012,
                 mat_name="trim_black_matte", col=col, parent=root_parent)
    # Резиновый направляющий диффузор-раструб по периметру TMIC (стыкуется с решёткой капота при закрытии!)
    for (sx, sy, ox, oy, tag) in [
        (0.42, 0.022,  0.00,  0.115, "Front"),
        (0.42, 0.022,  0.00, -0.115, "Rear"),
        (0.022, 0.23, -0.20,  0.000, "Left"),
        (0.022, 0.23,  0.20,  0.000, "Right"),
    ]:
        make_box(f"Intercooler_TMIC_AirSeal_{tag}", size=(sx, sy, 0.036),
                 location=(tmic_x + ox, tmic_y + oy, tmic_z + 0.038 - oy * 0.22),
                 rotation=(-0.22, 0.0, 0.0), bevel=0.005,
                 mat_name="rubber_black", col=col, parent=root_parent)
    # 3 жёстких стальных кронштейна крепления TMIC к 5-цил. ГБЦ и клапанной крышке (0 висящих!)
    for cx_m, cy_m, mtag in [(-0.10, 1.62, "L"), (0.26, 1.62, "R"), (0.08, 1.76, "Front")]:
        make_box(f"Intercooler_TMIC_MountBracket_{mtag}", size=(0.036, 0.044, 0.135),
                 location=(cx_m, cy_m, 0.840), bevel=0.005,
                 mat_name="chassis_black", col=col, parent=root_parent)
    # Информационная табличка-крышка 2.5 TDI ACV перед интеркулером на кронштейне (чисто выше щупа!)
    cov = make_box("Engine_BadgeCover_25TDI", size=(0.25, 0.145, 0.018),
                   location=(0.14, 1.88, 0.882), rotation=(-0.26, 0.0, 0.0), bevel=0.006,
                   mat_name="engine_cover_tdi", col=col, parent=root_parent)
    assign_planar_uv(cov.data, axis="Z", flip_x=True, flip_y=True)
    make_box("Engine_BadgeCover_Mount", size=(0.06, 0.08, 0.115),
             location=(0.14, 1.84, 0.832), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)

    # Оранжевый масляный щуп (спереди 5-цил. блока!)
    make_tube_along_points("Engine_Dipstick_Tube",
                           [(0.04, 0.086, 0.020), (0.04, 0.165, 0.375)],
                           radius=0.006, segments=10, samples=8, mat_name="dipstick_orange",
                           col=col, parent=eng_root)
    make_hollow_cylinder("Engine_Dipstick_HandleRing", r_outer=0.018, r_inner=0.010, depth=0.010,
                         segments=16, axis="Y", location=(0.04, 0.170, 0.398),
                         mat_name="dipstick_orange", col=col, parent=eng_root)

    # 2. НАВЕСНОЕ ОБОРУДОВАНИЕ НА ПРАВОМ ТОРЦЕ (+X) 5-ЦИЛ. БЛОКА (генератор, компрессор A/C, ГУР, ремень!)
    make_box("Accessory_Main_Bracket", size=(0.150, 0.145, 0.225),
             location=(0.185, 0.130, 0.095), bevel=0.008,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    x_sp = 0.304
    make_cylinder("Alternator_120A_Body", radius=0.066, depth=0.128, segments=22,
                  axis="X", location=(0.205, 0.180, 0.145), bevel=0.008,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Alternator_Pulley", radius=0.028, depth=0.024, segments=18,
                  axis="X", location=(x_sp, 0.180, 0.145), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Alternator_Shaft", radius=0.012, depth=0.052, segments=12,
                  axis="X", location=(0.280, 0.180, 0.145), mat_name="machined_steel",
                  col=col, parent=eng_root)

    make_cylinder("AC_Compressor_Body", radius=0.058, depth=0.145, segments=20,
                  axis="X", location=(0.195, 0.172, -0.010), bevel=0.008,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("AC_Compressor_ClutchPulley", radius=0.046, depth=0.026, segments=22,
                  axis="X", location=(x_sp, 0.172, -0.010), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("AC_Compressor_Shaft", radius=0.014, depth=0.045, segments=12,
                  axis="X", location=(0.280, 0.172, -0.010), mat_name="machined_steel",
                  col=col, parent=eng_root)

    make_cylinder("PowerSteering_Pump_Body", radius=0.042, depth=0.092, segments=18,
                  axis="X", location=(0.225, 0.088, 0.058), bevel=0.006,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("PowerSteering_Pump_Pulley", radius=0.036, depth=0.018, segments=20,
                  axis="X", location=(x_sp, 0.088, 0.058), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("Crank_Serpentine_DamperPulley", radius=0.064, depth=0.026, segments=28,
                  axis="X", location=(x_sp, 0.0, 0.0), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("Crank_Serpentine_Hub", radius=0.022, depth=0.048, segments=16,
                  axis="X", location=(0.280, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=eng_root)

    sb_pts = [
        (x_sp,  0.000, -0.064), (x_sp,  0.172, -0.056),
        (x_sp,  0.218, -0.010), (x_sp,  0.208,  0.145),
        (x_sp,  0.172,  0.173), (x_sp,  0.068,  0.088),
        (x_sp, -0.060,  0.022), (x_sp, -0.046, -0.046),
    ]
    make_tube_along_points("Serpentine_Drive_Belt", sb_pts, radius=0.0075, segments=8,
                           samples=28, closed=True, mat_name="timing_belt",
                           col=col, parent=eng_root)

    # 3. 5-ЦИЛИНДРОВЫЙ ВЫПУСКНОЙ И ВПУСКНОЙ КОЛЛЕКТОРЫ + ТУРБИНА KKK K14 СЗАДИ БЛОКА (-Y) + EGR!
    cyl_xs = [(2.0 - i) * S.CYL_PITCH for i in range(5)]  # 5 ранеров!
    make_cylinder("Exhaust_Manifold_5Cyl_Collector", radius=0.029, depth=0.43, segments=16,
                  axis="X", location=(0.0, -0.128, 0.288), mat_name="exhaust_cast_iron",
                  col=col, parent=eng_root)
    for ix, xc in enumerate(cyl_xs):
        make_tube_along_points(f"Exhaust_Runner_Cyl{ix+1}",
                               [(xc, -0.088, 0.298), (xc, -0.128, 0.288)],
                               radius=0.018, segments=10, samples=4,
                               mat_name="exhaust_cast_iron", col=col, parent=eng_root)

    # Турбокомпрессор KKK K14 (штатный для ACV 102 PS!) сзади 5-цил. блока + вестгейт!
    p_turbo = Vector((0.020, -0.180, 0.220))
    make_cylinder("Turbo_K14_HotSide_Turbine", radius=0.060, depth=0.066, segments=22,
                  axis="X", location=p_turbo + Vector((0.026, 0.0, 0.0)), bevel=0.010,
                  mat_name="exhaust_cast_iron", col=col, parent=eng_root)
    make_cylinder("Turbo_K14_CHRA_Core", radius=0.034, depth=0.054, segments=16,
                  axis="X", location=p_turbo + Vector((-0.020, 0.0, 0.0)),
                  mat_name="cast_iron_block", col=col, parent=eng_root)
    make_cylinder("Turbo_K14_ColdSide_Compressor", radius=0.064, depth=0.060, segments=22,
                  axis="X", location=p_turbo + Vector((-0.066, 0.0, 0.0)), bevel=0.012,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_tube_along_points("Turbo_Exhaust_FlangePipe",
                           [(0.020, -0.128, 0.288), p_turbo + Vector((0.026, 0.0, 0.038))],
                           radius=0.026, segments=12, samples=4, mat_name="exhaust_cast_iron",
                           col=col, parent=eng_root)
    make_cylinder("Turbo_Wastegate_Actuator", radius=0.028, depth=0.046, segments=16,
                  axis="Z", location=p_turbo + Vector((0.030, -0.048, 0.090)), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_tube_along_points("Turbo_Wastegate_Rod",
                           [p_turbo + Vector((0.030, -0.048, 0.066)), p_turbo + Vector((0.026, -0.015, 0.020))],
                           radius=0.0038, segments=6, samples=4, mat_name="machined_steel",
                           col=col, parent=eng_root)

    # 5-цилиндровый алюминиевый впускной коллектор + клапан EGR
    make_cylinder("Intake_Manifold_5Cyl_Plenum", radius=0.035, depth=0.43, segments=18,
                  axis="X", location=(0.005, -0.136, 0.368), mat_name="cast_aluminum",
                  col=col, parent=eng_root)
    for ix, xc in enumerate(cyl_xs):
        make_tube_along_points(f"Intake_Runner_Cyl{ix+1}",
                               [(xc, -0.088, 0.342), (xc, -0.136, 0.368)],
                               radius=0.019, segments=10, samples=4,
                               mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("EGR_Valve_Assembly", radius=0.033, depth=0.086, segments=16,
                  axis="X", location=(0.240, -0.136, 0.372), bevel=0.005,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("EGR_Vacuum_Diaphragm", radius=0.030, depth=0.038, segments=16,
                  axis="Z", location=(0.240, -0.136, 0.426), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)

    # Напорные патрубки интеркулера TMIC:
    # 1) Холодная улитка турбины KKK K14 -> правый бачок TMIC
    make_tube_along_points("Boost_Pipe_Turbo_To_TMIC",
                           [(0.12, 1.44, 0.68), (0.34, 1.48, 0.80), (0.31, 1.66, 0.90)],
                           radius=0.026, segments=12, samples=14, mat_name="rubber_black",
                           col=col, parent=root_parent)
    # 2) Левый бачок TMIC -> клапан EGR / впускной коллектор
    make_tube_along_points("Boost_Pipe_TMIC_To_Intake",
                           [(-0.14, 1.66, 0.90), (-0.12, 1.50, 0.86), (0.04, 1.45, 0.82), (0.38, 1.44, 0.80)],
                           radius=0.026, segments=12, samples=16, mat_name="trim_black_matte",
                           col=col, parent=root_parent)

    # 4. РАДИАТОР ОЖ, КОНДЕНСЕР A/C И 2 ЭЛЕКТРОВЕНТИЛЯТОРА VW T4 (Langer Vorderwagen!)
    make_box("Radiator_Coolant_Core", size=(0.74, 0.042, 0.44),
             location=(0.0, 2.080, 0.580), bevel=0.004,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Radiator_EndTank_{tag}", size=(0.052, 0.060, 0.45),
                 location=(side * 0.39, 2.080, 0.580), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("AC_Condenser_Core", size=(0.70, 0.024, 0.41),
             location=(0.0, 2.122, 0.580), bevel=0.003,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Radiator_Fan_Shroud", size=(0.72, 0.036, 0.43),
             location=(0.0, 2.035, 0.580), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    for fx, fr, ftag in [(-0.18, 0.165, "Left"), (0.18, 0.165, "Right")]:
        make_hollow_cylinder(f"Cooling_Fan_Ring_{ftag}", r_outer=fr, r_inner=fr - 0.011,
                             depth=0.036, segments=26, axis="Y", location=(fx, 2.012, 0.580),
                             mat_name="trim_black_matte", col=col, parent=root_parent)
        make_cylinder(f"Cooling_Fan_Motor_{ftag}", radius=0.044, depth=0.050, segments=18,
                      axis="Y", location=(fx, 2.008, 0.580), mat_name="chassis_black",
                      col=col, parent=root_parent)
        for ib in range(7):
            ba = 2.0 * math.pi * ib / 7.0
            make_box(f"Cooling_Fan_Blade_{ftag}_{ib+1}", size=(0.030, 0.005, fr * 0.72),
                     location=(fx + math.sin(ba) * fr * 0.54, 2.012, 0.580 + math.cos(ba) * fr * 0.54),
                     rotation=(0.0, -ba, 0.28), mat_name="trim_black_matte", col=col, parent=root_parent)

    # Патрубки охлаждения от радиатора к 5-цил. блоку ACV
    make_tube_along_points("Coolant_Upper_Hose",
                           [(-0.38, 2.05, 0.75), (-0.18, 1.96, 0.76), (0.04, 1.76, 0.72)],
                           radius=0.022, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)
    make_tube_along_points("Coolant_Lower_Hose",
                           [(0.38, 2.05, 0.42), (0.42, 1.86, 0.44), (0.34, 1.72, 0.48)],
                           radius=0.022, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 5. ПРАВАЯ СТОРОНА ПОДКАПОТКИ T4 (+X): ВОЗДУШНЫЙ ФИЛЬТР С ДМРВ + ОМЫВАТЕЛЬ + ГУР!
    make_box("Airbox_Housing_T4", size=(0.24, 0.30, 0.21),
             location=(0.575, 1.84, 0.695), bevel=0.016,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("MAF_Sensor_Bosch", radius=0.038, depth=0.090, segments=18,
                  axis="Y", location=(0.54, 1.66, 0.745), mat_name="trim_black_matte",
                  col=col, parent=root_parent)
    make_tube_along_points("Intake_Hose_MAF_To_Turbo",
                           [(0.54, 1.62, 0.745), (0.46, 1.44, 0.720), (0.24, 1.41, 0.680), (0.10, 1.44, 0.650)],
                           radius=0.032, segments=12, samples=16, mat_name="rubber_black",
                           col=col, parent=root_parent)
    # Бачок омывателя с синей крышкой + бачок ГУР с зелёной крышкой
    make_box("Washer_Fluid_Reservoir", size=(0.14, 0.20, 0.24),
             location=(0.615, 1.48, 0.715), bevel=0.018,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Washer_Blue_Cap", radius=0.028, depth=0.016, segments=16,
                  axis="Z", location=(0.600, 1.50, 0.842), bevel=0.003,
                  mat_name="cap_blue", col=col, parent=root_parent)
    make_cylinder("PowerSteering_Reservoir", radius=0.044, depth=0.125, segments=18,
                  axis="Z", location=(0.515, 2.00, 0.735), bevel=0.008,
                  mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("PowerSteering_GreenCap", radius=0.028, depth=0.016, segments=16,
                  axis="Z", location=(0.515, 2.00, 0.804), bevel=0.003,
                  mat_name="cap_green", col=col, parent=root_parent)

    # 6. ЛЕВАЯ СТОРОНА ПОДКАПОТКИ T4 (-X): АКБ 12V 85Ah, ШАР-БАЧОК G12, ДИЗЕЛЬНЫЙ ФИЛЬТР, ВУТ/ГТЦ И ABS!
    make_box("Battery_Tray_Support", size=(0.30, 0.24, 0.036),
             location=(-0.54, 1.62, 0.560), bevel=0.005,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_box("Battery_12V_85Ah_T4", size=(0.295, 0.205, 0.215),
             location=(-0.54, 1.62, 0.684), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Pos", radius=0.011, depth=0.024, segments=12,
                  axis="Z", location=(-0.44, 1.68, 0.798), mat_name="wire_red", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Neg", radius=0.011, depth=0.024, segments=12,
                  axis="Z", location=(-0.64, 1.68, 0.798), mat_name="machined_steel", col=col, parent=root_parent)
    make_tube_along_points("Battery_Pos_Cable",
                           [(-0.44, 1.68, 0.795), (-0.42, 1.80, 0.72), (-0.34, 1.82, 0.56), (-0.18, 1.78, 0.50)],
                           radius=0.0075, segments=8, samples=12, mat_name="wire_red", col=col, parent=root_parent)
    make_tube_along_points("Battery_Ground_Strap",
                           [(-0.64, 1.68, 0.795), (-0.69, 1.66, 0.70), (-0.57, 1.66, 0.54)],
                           radius=0.0075, segments=8, samples=10, mat_name="rubber_black", col=col, parent=root_parent)

    # Расширительный шар-бачок G12 VW T4 (на левом брызговике с розовым антифризом и синей крышкой!)
    make_cylinder("Coolant_ExpansionBall_Base", radius=0.076, depth=0.122, segments=24,
                  axis="Z", location=(-0.56, 1.38, 0.865), bevel=0.038,
                  mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Coolant_ExpansionBall_LiquidG12", radius=0.068, depth=0.058, segments=22,
                  axis="Z", location=(-0.56, 1.38, 0.842), bevel=0.018,
                  mat_name="coolant_g12", col=col, parent=root_parent)
    make_cylinder("Coolant_ExpansionBall_BlueCap", radius=0.036, depth=0.025, segments=18,
                  axis="Z", location=(-0.56, 1.38, 0.934), bevel=0.005,
                  mat_name="cap_blue", col=col, parent=root_parent)
    make_box("Coolant_Tank_MountBracket", size=(0.14, 0.08, 0.09),
             location=(-0.64, 1.38, 0.855), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("Coolant_Tank_ReturnHose",
                           [(-0.49, 1.38, 0.84), (-0.30, 1.54, 0.82), (-0.08, 1.64, 0.74)],
                           radius=0.010, segments=8, samples=10, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # Топливный фильтр дизеля 2.5 TDI слева спереди за левой фарой + трубка к ТНВД VP37!
    make_cylinder("Diesel_FuelFilter_Can", radius=0.046, depth=0.165, segments=22,
                  axis="Z", location=(-0.575, 1.94, 0.675), bevel=0.005,
                  mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Diesel_FuelFilter_Clamp", size=(0.12, 0.08, 0.050),
             location=(-0.650, 1.94, 0.685), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("FuelFilter_To_VP37_Hose",
                           [(-0.54, 1.92, 0.758), (-0.34, 1.88, 0.745), (0.02, 1.78, 0.665)],
                           radius=0.0065, segments=8, samples=10, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # Вакуумный усилитель тормозов (ВУТ), ГТЦ, бачок DOT-4 и блок ABS у моторного щита слева (-X)!
    make_cylinder("Brake_Booster_VacuumDrum", radius=0.122, depth=0.092, segments=26,
                  axis="Y", location=(-0.385, 1.285, 0.835), bevel=0.012,
                  mat_name="chassis_black", col=col, parent=root_parent)
    make_cylinder("Brake_MasterCylinder", radius=0.025, depth=0.145, segments=16,
                  axis="Y", location=(-0.385, 1.390, 0.835), mat_name="cast_aluminum",
                  col=col, parent=root_parent)
    make_box("Brake_Fluid_Reservoir", size=(0.076, 0.120, 0.080),
             location=(-0.385, 1.395, 0.908), bevel=0.010,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Brake_Fluid_YellowCap", radius=0.023, depth=0.016, segments=16,
                  axis="Z", location=(-0.385, 1.420, 0.952), bevel=0.003,
                  mat_name="cap_yellow", col=col, parent=root_parent)
    make_box("ABS_Hydraulic_Unit_T4", size=(0.105, 0.115, 0.105),
             location=(-0.505, 1.86, 0.560), bevel=0.006,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("ABS_Mount_Bracket", size=(0.07, 0.10, 0.085),
             location=(-0.515, 1.86, 0.490), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
