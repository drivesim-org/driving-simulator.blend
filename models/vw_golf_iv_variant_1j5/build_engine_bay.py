# -*- coding: utf-8 -*-
"""
Подкапотное пространство VW Golf IV (1J5) 1.9 TDI (AHF, 1999, платформа PQ34):
- Формованная крышка поперечного 1.9 TDI с текстурой golf4_tdi_cover.png и красной 'I';
- Оранжевый масляный щуп, кронштейн навесного + генератор + компрессор A/C + насос ГУР + поликлиновый ремень;
- Чугунный выпускной коллектор + турбокомпрессор Garrett VNT-15 СЗАДИ блока у моторного щита + актуатор VNT;
- Алюминиевый впускной коллектор + клапан EGR + боковой интеркулер SMIC справа спереди с полным трактом наддува;
- Радиатор ОЖ + конденсер + 2 электровентилятора в диффузоре + патрубки ОЖ;
- Аутентичная компоновка Golf IV: слева воздушный фильтр с ДМРВ и АКБ в чёрном кожухе с блоком предохранителей;
  справа круглый бачок G12 с розовой ОЖ, бачок омывателя, бачок ГУР и топливный фильтр дизеля;
  у моторного щита слева — ВУТ, ГТЦ с бачком DOT-4 и блок ABS Mark 20 с медными трубками.
Все узлы жёстко закреплены кронштейнами/патрубками (0 висящих деталей!).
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
    """Собирает всю обвязку поперечного 1.9 TDI (AHF) и подкапотные агрегаты Golf IV."""
    col = get_or_create_collection("07_Engine_Bay_Components")

    # 1. ФОРМОВАННАЯ КРЫШКА ДВИГАТЕЛЯ 1.9 TDI (на 3 стойках-шпильках над клапанной крышкой!)
    cov = make_box("Engine_Cover_19TDI_AHF", size=(0.43, 0.28, 0.032),
                   location=(0.015, 0.035, 0.445), bevel=0.014,
                   mat_name="engine_cover_tdi", col=col, parent=eng_root)
    # Верхняя грань (ось Z): глядя спереди (+Y) назад (-Y), слева +X (u=0), справа -X (u=1), ближе к зрителю +Y (v=0)!
    assign_planar_uv(cov.data, axis="Z", flip_x=True, flip_y=True)
    for (cx_m, cy_m, mtag) in [(-0.14, 0.08, "L"), (0.16, 0.08, "R"), (0.02, -0.05, "Rear")]:
        make_cylinder(f"Engine_Cover_MountPost_{mtag}", radius=0.010, depth=0.055, segments=10,
                      axis="Z", location=(cx_m, cy_m, 0.415), mat_name="rubber_black",
                      col=col, parent=eng_root)

    # Оранжевый масляный щуп (вставлен в направляющую трубку спереди блока!)
    make_tube_along_points("Engine_Dipstick_Tube",
                           [(0.015, 0.082, 0.015), (0.015, 0.145, 0.345)],
                           radius=0.006, segments=10, samples=8, mat_name="dipstick_orange",
                           col=col, parent=eng_root)
    make_hollow_cylinder("Engine_Dipstick_HandleRing", r_outer=0.018, r_inner=0.010, depth=0.010,
                         segments=16, axis="Y", location=(0.015, 0.150, 0.368),
                         mat_name="dipstick_orange", col=col, parent=eng_root)

    # 2. НАВЕСНОЕ ОБОРУДОВАНИЕ СПЕРЕДИ/СПРАВА БЛОКА (жёсткий общий алюминиевый кронштейн + поликлиновый ремень!)
    make_box("Accessory_Main_Bracket", size=(0.145, 0.140, 0.220),
             location=(0.145, 0.125, 0.090), bevel=0.008,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    # Генератор 120A (верхний спереди блока + шкив на X=+0.258!)
    make_cylinder("Alternator_120A_Body", radius=0.064, depth=0.125, segments=22,
                  axis="X", location=(0.165, 0.175, 0.138), bevel=0.008,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Alternator_Pulley", radius=0.028, depth=0.024, segments=18,
                  axis="X", location=(0.258, 0.175, 0.138), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Alternator_Shaft", radius=0.012, depth=0.045, segments=12,
                  axis="X", location=(0.236, 0.175, 0.138), mat_name="machined_steel",
                  col=col, parent=eng_root)
    # Компрессор кондиционера Sanden SD7V16 (внизу спереди блока + электромагнитная муфта-шкив!)
    make_cylinder("AC_Compressor_Body", radius=0.056, depth=0.145, segments=20,
                  axis="X", location=(0.155, 0.168, -0.012), bevel=0.008,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("AC_Compressor_ClutchPulley", radius=0.046, depth=0.026, segments=22,
                  axis="X", location=(0.258, 0.168, -0.012), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("AC_Compressor_Shaft", radius=0.014, depth=0.040, segments=12,
                  axis="X", location=(0.236, 0.168, -0.012), mat_name="machined_steel",
                  col=col, parent=eng_root)
    # Насос ГУР (ниже компрессора чуть глубже + шкив!)
    make_cylinder("PowerSteering_Pump_Body", radius=0.040, depth=0.088, segments=18,
                  axis="X", location=(0.185, 0.085, 0.055), bevel=0.006,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("PowerSteering_Pump_Pulley", radius=0.036, depth=0.018, segments=20,
                  axis="X", location=(0.258, 0.085, 0.055), mat_name="chassis_black",
                  col=col, parent=eng_root)
    # Шкив демпфера коленвала на поликлиновый ремень (X=+0.258)
    make_cylinder("Crank_Serpentine_DamperPulley", radius=0.062, depth=0.026, segments=28,
                  axis="X", location=(0.258, 0.0, 0.0), mat_name="chassis_black",
                  col=col, parent=eng_root)
    make_cylinder("Crank_Serpentine_Hub", radius=0.022, depth=0.042, segments=16,
                  axis="X", location=(0.236, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=eng_root)
    # Замкнутый поликлиновый ремень навесного (правый торец блока X=+0.258)
    sb_pts = [
        (0.258,  0.000, -0.062), (0.258,  0.168, -0.058),
        (0.258,  0.214, -0.012), (0.258,  0.203,  0.138),
        (0.258,  0.165,  0.166), (0.258,  0.065,  0.085),
        (0.258, -0.058,  0.022), (0.258, -0.044, -0.044),
    ]
    make_tube_along_points("Serpentine_Drive_Belt", sb_pts, radius=0.007, segments=8,
                           samples=28, closed=True, mat_name="timing_belt",
                           col=col, parent=eng_root)

    # 3. ВЫПУСКНОЙ КОЛЛЕКТОР + ТУРБИНА GARRETT VNT-15 СЗАДИ БЛОКА (у моторного щита!) + ВПУСК + EGR!
    # Выпускной чугунный коллектор (4 ранера сзади ГБЦ -Y)
    make_cylinder("Exhaust_Manifold_Collector", radius=0.028, depth=0.34, segments=16,
                  axis="X", location=(0.0, -0.125, 0.285), mat_name="exhaust_cast_iron",
                  col=col, parent=eng_root)
    for ix, xc in enumerate([0.132, 0.044, -0.044, -0.132]):
        make_tube_along_points(f"Exhaust_Runner_{ix+1}",
                               [(xc, -0.085, 0.295), (xc, -0.125, 0.285)],
                               radius=0.018, segments=10, samples=4,
                               mat_name="exhaust_cast_iron", col=col, parent=eng_root)
    # Турбокомпрессор Garrett GT1749V (VNT-15) сзади блока под выпускным коллектором!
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
    # Вакуумный актуатор изменяемой геометрии VNT-15 + тяга
    make_cylinder("Turbo_VNT_ActuatorCan", radius=0.028, depth=0.044, segments=16,
                  axis="Z", location=p_turbo + Vector((0.030, -0.048, 0.088)), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_tube_along_points("Turbo_VNT_ActuatorRod",
                           [p_turbo + Vector((0.030, -0.048, 0.066)), p_turbo + Vector((0.025, -0.015, 0.020))],
                           radius=0.0035, segments=6, samples=4, mat_name="machined_steel",
                           col=col, parent=eng_root)

    # Алюминиевый впускной коллектор 1.9 TDI (сзади ГБЦ над выпускным) + клапан EGR!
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

    # 4. РАДИАТОР ОЖ, КОНДЕНСЕР A/C, 2 ВЕНТИЛЯТОРА И БОКОВОЙ ИНТЕРКУЛЕР SMIC СПРАВА!
    make_box("Radiator_Coolant_Core", size=(0.66, 0.038, 0.38),
             location=(0.0, 1.885, 0.455), bevel=0.004,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Radiator_EndTank_{tag}", size=(0.048, 0.056, 0.39),
                 location=(side * 0.35, 1.885, 0.455), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("AC_Condenser_Core", size=(0.62, 0.022, 0.35),
             location=(0.0, 1.922, 0.455), bevel=0.003,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    # Диффузор + 2 фирменных электровентилятора Golf IV (основной Ø345 мм + доп. кондиционера Ø290 мм!)
    make_box("Radiator_Fan_Shroud", size=(0.64, 0.032, 0.37),
             location=(0.0, 1.845, 0.455), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    for fx, fr, ftag in [(-0.155, 0.145, "Main"), (0.165, 0.125, "AuxAC")]:
        make_hollow_cylinder(f"Cooling_Fan_Ring_{ftag}", r_outer=fr, r_inner=fr - 0.010,
                             depth=0.034, segments=26, axis="Y", location=(fx, 1.825, 0.455),
                             mat_name="trim_black_matte", col=col, parent=root_parent)
        make_cylinder(f"Cooling_Fan_Motor_{ftag}", radius=0.042, depth=0.048, segments=18,
                      axis="Y", location=(fx, 1.820, 0.455), mat_name="chassis_black",
                      col=col, parent=root_parent)
        for ib in range(7):
            ba = 2.0 * math.pi * ib / 7.0
            make_box(f"Cooling_Fan_Blade_{ftag}_{ib+1}", size=(0.028, 0.005, fr * 0.72),
                     location=(fx + math.sin(ba) * fr * 0.54, 1.824, 0.455 + math.cos(ba) * fr * 0.54),
                     rotation=(0.0, -ba, 0.28), mat_name="trim_black_matte", col=col, parent=root_parent)

    # Патрубки охлаждения между радиатором и поперечным блоком 1.9 TDI
    make_tube_along_points("Coolant_Upper_Hose",
                           [(-0.34, 1.86, 0.61), (-0.18, 1.78, 0.62), (-0.02, 1.56, 0.59)],
                           radius=0.020, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)
    make_tube_along_points("Coolant_Lower_Hose",
                           [(0.34, 1.86, 0.30), (0.36, 1.66, 0.32), (0.28, 1.52, 0.38)],
                           radius=0.020, segments=12, samples=12, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # БОКОВОЙ ИНТЕРКУЛЕР (SMIC) В ПРАВОМ ПЕРЕДНЕМ УГЛУ БАМПЕРА GOLF IV TDI!
    make_box("Intercooler_SMIC_Core", size=(0.18, 0.085, 0.21),
             location=(0.565, 1.825, 0.355), bevel=0.008,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Intercooler_SMIC_Bracket", size=(0.12, 0.06, 0.14),
             location=(0.505, 1.825, 0.435), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    # Напорный патрубок: холодная улитка турбины -> правая сторона -> вход в SMIC -> выход из SMIC -> клапан EGR!
    make_tube_along_points("Boost_Pipe_Turbo_To_SMIC",
                           [(0.08, 1.24, 0.50), (0.36, 1.16, 0.42), (0.48, 1.54, 0.30), (0.55, 1.78, 0.28)],
                           radius=0.025, segments=12, samples=18, mat_name="trim_black_matte",
                           col=col, parent=root_parent)
    make_tube_along_points("Boost_Pipe_SMIC_To_EGR",
                           [(0.55, 1.78, 0.45), (0.52, 1.62, 0.62), (0.42, 1.38, 0.66), (0.33, 1.24, 0.67)],
                           radius=0.026, segments=12, samples=18, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 5. ЛЕВАЯ СТОРОНА ПОДКАПОТКИ GOLF IV (-X): ВОЗДУШНЫЙ ФИЛЬТР С ДМРВ + АКБ В КОЖУХЕ С ПРЕДОХРАНИТЕЛЯМИ!
    # Корпус воздушного фильтра (левый передний угол за фарой)
    make_box("Airbox_Housing_Golf4", size=(0.24, 0.28, 0.18),
             location=(-0.545, 1.68, 0.575), bevel=0.016,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    # Воздухозаборник-шноркель от решётки к Airbox
    make_box("Airbox_ColdAir_Snorkel", size=(0.14, 0.16, 0.065),
             location=(-0.50, 1.86, 0.640), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    # Расходомер воздуха ДМРВ (MAF Bosch) + гофра к входу турбины сзади блока!
    make_cylinder("MAF_Sensor_Bosch", radius=0.036, depth=0.085, segments=18,
                  axis="Y", location=(-0.47, 1.52, 0.615), mat_name="trim_black_matte",
                  col=col, parent=root_parent)
    make_tube_along_points("Intake_Hose_MAF_To_Turbo",
                           [(-0.47, 1.48, 0.615), (-0.36, 1.20, 0.600), (-0.12, 1.18, 0.560), (0.04, 1.23, 0.515)],
                           radius=0.030, segments=12, samples=18, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # Аккумуляторная батарея 12V 74Ah в фирменном чёрном пластиковом коробе Golf IV + крышка предохранителей!
    make_box("Battery_Tray_Support", size=(0.28, 0.21, 0.035),
             location=(-0.46, 1.38, 0.490), bevel=0.005,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_box("Battery_12V_Case_Golf4", size=(0.275, 0.185, 0.195),
             location=(-0.46, 1.38, 0.602), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Battery_Top_FuseBox_Golf4", size=(0.165, 0.095, 0.026),
             location=(-0.44, 1.37, 0.712), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Pos", radius=0.010, depth=0.022, segments=12,
                  axis="Z", location=(-0.36, 1.43, 0.706), mat_name="wire_red", col=col, parent=root_parent)
    make_cylinder("Battery_Post_Neg", radius=0.010, depth=0.022, segments=12,
                  axis="Z", location=(-0.56, 1.43, 0.706), mat_name="machined_steel", col=col, parent=root_parent)
    make_tube_along_points("Battery_Pos_Cable",
                           [(-0.36, 1.43, 0.705), (-0.28, 1.56, 0.64), (-0.14, 1.58, 0.46)],
                           radius=0.007, segments=8, samples=10, mat_name="wire_red", col=col, parent=root_parent)
    make_tube_along_points("Battery_Ground_Strap",
                           [(-0.56, 1.43, 0.705), (-0.61, 1.42, 0.62), (-0.51, 1.42, 0.49)],
                           radius=0.007, segments=8, samples=10, mat_name="rubber_black", col=col, parent=root_parent)

    # 6. ПРАВАЯ СТОРОНА ПОДКАПОТКИ GOLF IV (+X): ШАР-БАЧОК G12, БАЧОК ОМЫВАТЕЛЯ, ГУР И ДИЗЕЛЬНЫЙ ФИЛЬТР!
    # Легендарный круглый сферический расширительный бачок G12 Golf IV (полупрозрачный + розовая ОЖ + синяя крышка!)
    make_cylinder("Coolant_ExpansionBall_Base", radius=0.072, depth=0.115, segments=24,
                  axis="Z", location=(0.545, 1.24, 0.675), bevel=0.036,
                  mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Coolant_ExpansionBall_LiquidG12", radius=0.064, depth=0.056, segments=22,
                  axis="Z", location=(0.545, 1.24, 0.652), bevel=0.018,
                  mat_name="coolant_g12", col=col, parent=root_parent)
    make_cylinder("Coolant_ExpansionBall_BlueCap", radius=0.034, depth=0.024, segments=18,
                  axis="Z", location=(0.545, 1.24, 0.742), bevel=0.005,
                  mat_name="cap_blue", col=col, parent=root_parent)
    make_box("Coolant_Tank_MountBracket", size=(0.12, 0.08, 0.08),
             location=(0.615, 1.24, 0.665), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("Coolant_Tank_ReturnHose",
                           [(0.48, 1.24, 0.65), (0.34, 1.38, 0.62), (0.18, 1.48, 0.56)],
                           radius=0.009, segments=8, samples=10, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # Бачок омывателя стекла с синей крышкой (правый передний угол за фарой)
    make_box("Washer_Fluid_Reservoir", size=(0.13, 0.20, 0.22),
             location=(0.585, 1.62, 0.560), bevel=0.018,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Washer_Filler_Neck", radius=0.024, depth=0.070, segments=14,
                  axis="Z", location=(0.565, 1.66, 0.695), mat_name="tank_translucent",
                  col=col, parent=root_parent)
    make_cylinder("Washer_Blue_Cap", radius=0.026, depth=0.012, segments=16,
                  axis="Z", location=(0.565, 1.66, 0.734), bevel=0.003,
                  mat_name="cap_blue", col=col, parent=root_parent)

    # Бачок жидкости ГУР с зелёной крышкой (справа между бачком омывателя и фарой)
    make_cylinder("PowerSteering_Reservoir", radius=0.042, depth=0.115, segments=18,
                  axis="Z", location=(0.455, 1.72, 0.585), bevel=0.008,
                  mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("PowerSteering_GreenCap", radius=0.026, depth=0.016, segments=16,
                  axis="Z", location=(0.455, 1.72, 0.648), bevel=0.003,
                  mat_name="cap_green", col=col, parent=root_parent)

    # Топливный фильтр дизеля 1.9 TDI (алюминиевый стакан справа у стакана + шланги к ТНВД VP37!)
    make_cylinder("Diesel_FuelFilter_Can", radius=0.044, depth=0.155, segments=22,
                  axis="Z", location=(0.545, 1.44, 0.585), bevel=0.005,
                  mat_name="machined_aluminum", col=col, parent=root_parent)
    make_box("Diesel_FuelFilter_Clamp", size=(0.11, 0.08, 0.045),
             location=(0.610, 1.44, 0.595), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_tube_along_points("FuelFilter_To_VP37_Hose",
                           [(0.52, 1.46, 0.665), (0.38, 1.56, 0.640), (0.24, 1.58, 0.575)],
                           radius=0.006, segments=8, samples=10, mat_name="rubber_black",
                           col=col, parent=root_parent)

    # 7. ТОРМОЗНОЙ УСИЛИТЕЛЬ (ВУТ), ГТЦ, БАЧОК DOT-4 И ГИДРОБЛОК ABS MARK 20 (слева у моторного щита!)
    make_cylinder("Brake_Booster_VacuumDrum", radius=0.115, depth=0.085, segments=26,
                  axis="Y", location=(-0.335, 0.975, 0.645), bevel=0.012,
                  mat_name="chassis_black", col=col, parent=root_parent)
    make_cylinder("Brake_MasterCylinder", radius=0.024, depth=0.135, segments=16,
                  axis="Y", location=(-0.335, 1.075, 0.645), mat_name="cast_aluminum",
                  col=col, parent=root_parent)
    make_box("Brake_Fluid_Reservoir", size=(0.072, 0.115, 0.076),
             location=(-0.335, 1.080, 0.715), bevel=0.010,
             mat_name="tank_translucent", col=col, parent=root_parent)
    make_cylinder("Brake_Fluid_YellowCap", radius=0.022, depth=0.016, segments=16,
                  axis="Z", location=(-0.335, 1.105, 0.758), bevel=0.003,
                  mat_name="cap_yellow", col=col, parent=root_parent)
    # Блок ABS ATE Mark 20 на левом лонжероне за АКБ + 4 медные тормозные трубки к ГТЦ!
    make_box("ABS_Pump_Mark20_Block", size=(0.095, 0.105, 0.095),
             location=(-0.475, 1.095, 0.565), bevel=0.006,
             mat_name="machined_aluminum", col=col, parent=root_parent)
    make_cylinder("ABS_Pump_Motor", radius=0.036, depth=0.068, segments=18,
                  axis="Y", location=(-0.475, 1.175, 0.560), bevel=0.006,
                  mat_name="chassis_black", col=col, parent=root_parent)
    make_box("ABS_Mount_Bracket", size=(0.06, 0.09, 0.08),
             location=(-0.485, 1.095, 0.495), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    for it, dz_t in enumerate([-0.018, -0.006, 0.006, 0.018]):
        make_tube_along_points(f"ABS_BrakeLine_{it+1}",
                               [(-0.34, 1.09, 0.64 + dz_t), (-0.42, 1.09, 0.62 + dz_t), (-0.47, 1.09, 0.61)],
                               radius=0.003, segments=6, samples=8, mat_name="copper",
                               col=col, parent=root_parent)
