# -*- coding: utf-8 -*-
"""
Подкапотное пространство и навесное оборудование продольного 5-цил. OM 612 (E 270 CDI, 170 л.с.):
- Алюминиевая клапанная крышка + ХАРАКТЕРНАЯ СЕРЕБРИСТО-ЧЁРНАЯ ПЛИТА 'MERCEDES-BENZ · 270 CDI' со звездой!;
- Двухрядный цепной привод ГРМ спереди блока + ТНВД Common Rail Bosch CP1 спереди ГБЦ;
- Полный привод навесного (генератор Bosch 150A, насос ГУР, компрессор кондиционера,
  вискомуфта с 9-лопастным вентилятором, поликлиновой ремень) на литых алюминиевых кронштейнах (0 floating!);
- ПРАВЫЙ БОРТ (+X): 5-канальный чугунный выпускной коллектор, турбокомпрессор Garrett GT2256V (VNT)
  с вакуумным актуатором, корпус воздушного фильтра с ДМРВ (MAF), бачок омывателя и короб ЭБУ EDC15C6;
- ЛЕВЫЙ БОРТ (-X): 5-канальный впускной коллектор с клапаном EGR, масляный стакан, топливный фильтр CDI,
  расширительный бачок ОЖ Mercedes с голубым антифризом, блок ABS/ESP Bosch, ВУТ + ГТЦ;
- СПЕРЕДИ: основной радиатор ОЖ, конденсор кондиционера и ФРОНТАЛЬНЫЙ ИНТЕРКУЛЕР FMIC с магистралями наддува!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_box, make_cylinder,
    make_hollow_cylinder, make_tube_along_points, make_helical_gear,
    assign_planar_uv,
)


def _build_covers_chain_and_accessories(col, parent):
    objs = []
    zc = S.Z_CRANK
    z_deck = zc + S.ENG_BLOCK_HEIGHT
    z_head_top = z_deck + 0.132  # 0.698 м
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR
    yf = S.Y_BLOCK_FRONT         # +1.722 м

    # 1. Клапанная крышка OM 612 + СЕРЕБРИСТО-ЧЁРНАЯ ПЛИТА 'MERCEDES-BENZ · 270 CDI'!
    objs.append(make_box("OM612_ValveCover", size=(0.218, blk_len + 0.012, 0.042),
                         location=(0.0, y_mid, z_head_top + 0.014), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("OM612_AcousticCover_Base", size=(0.315, blk_len + 0.068, 0.026),
                         location=(0.0, y_mid + 0.005, z_head_top + 0.036), bevel=0.012, bevel_segs=3,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for sx_s, stag in [(-0.145, "L"), (0.145, "R")]:
        objs.append(make_box(f"OM612_Cover_SilverRail_{stag}", size=(0.032, blk_len + 0.025, 0.016),
                             location=(sx_s, y_mid + 0.005, z_head_top + 0.044), bevel=0.005,
                             mat_name="engine_cover_silver", col=col, parent=parent))
    badge = make_box("OM612_Cover_MB_270CDI_Plate", size=(0.245, blk_len + 0.028, 0.005),
                     location=(0.0, y_mid + 0.005, z_head_top + 0.050), bevel=0.002,
                     mat_name="engine_cover_cdi", col=col, parent=parent)
    assign_planar_uv(badge.data, axis="Z", flip_x=True, flip_y=True)
    objs.append(badge)
    # Маслозаливная горловина Mercedes спереди крышки
    objs.append(make_cylinder("OM612_OilFiller_Cap", radius=0.030, depth=0.022, segments=22,
                              axis="Z", location=(-0.035, yf - 0.055, z_head_top + 0.058), bevel=0.004,
                              mat_name="trim_black_matte", col=col, parent=parent))

    # 2. ПЕРЕДНЯЯ КРЫШКА ДВУХРЯДНОЙ ЦЕПИ ГРМ + ТНВД COMMON RAIL BOSCH CP1!
    y_ch = yf + 0.022
    objs.append(make_helical_gear("Timing_Crank_ChainSprocket", teeth=20, pitch_radius=0.032, width=0.022,
                                  bore_radius=0.018, helix_deg=0.0, axis="Y",
                                  location=(0.0, y_ch, zc), mat_name="forged_steel", col=col, parent=parent, slices=1))
    # Двухрядная цепь ГРМ (от КВ до обеих звёздочек DOHC!)
    z_cam = z_deck + 0.106
    ch_pts = [
        (-0.044, y_ch, z_cam + 0.038), (0.044, y_ch, z_cam + 0.038),
        ( 0.078, y_ch, z_cam), (0.036, y_ch, zc), (0.0, y_ch, zc - 0.034),
        (-0.036, y_ch, zc), (-0.078, y_ch, z_cam),
    ]
    objs.append(make_tube_along_points("OM612_TimingChain_Duplex", ch_pts, radius=0.011, segments=8,
                                       samples=40, closed=True, mat_name="forged_steel", col=col, parent=parent))
    # Алюминиевая передняя крышка цепи ГРМ (скрывается в учебном разрезе!)
    objs.append(make_box("OM612_TimingChain_FrontCover", size=(0.195, 0.038, 0.365),
                         location=(0.0, y_ch + 0.014, zc + 0.175), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=parent))

    # ТНВД Common Rail Bosch CP1 (3-плунжерный насос высокого давления спереди ГБЦ + трубка к рампе!)
    objs.append(make_cylinder("CommonRail_HP_Pump_CP1", radius=0.046, depth=0.078, segments=22,
                              axis="Y", location=(-0.010, yf + 0.068, z_deck + 0.068), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "CommonRail_PumpToRail_Pipe",
        [(-0.045, yf + 0.068, z_deck + 0.088), (-0.115, yf + 0.042, z_deck + 0.095), (-0.125, yf - 0.03, z_deck + 0.088)],
        radius=0.0045, segments=8, samples=12, mat_name="machined_steel", col=col, parent=parent
    ))

    # 3. НАВЕСНОЕ ОБОРУДОВАНИЕ НА ЛИТЫХ КРОНШТЕЙНАХ (генератор, ГУР, компрессор А/С, вискомуфта + 9 лопастей!)
    y_acc = yf + 0.088  # +1.810 м
    objs.append(make_box("OM612_Left_AccessoryBracket", size=(0.148, 0.155, 0.245),
                         location=(-0.145, yf - 0.045, 0.435), bevel=0.010,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("OM612_Right_ACBracket", size=(0.125, 0.145, 0.105),
                         location=(0.142, yf - 0.055, 0.348), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))

    objs.append(make_cylinder("Accessory_Crank_DamperPulley", radius=0.078, depth=0.036, segments=28,
                              axis="Y", location=(0.0, y_acc, zc), bevel=0.004,
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Accessory_Crank_HubShaft", radius=0.022, depth=0.085, segments=18,
                              axis="Y", location=(0.0, yf + 0.052, zc),
                              mat_name="forged_steel", col=col, parent=parent))

    # Генератор Bosch 150A (слева)
    objs.append(make_cylinder("Alternator_Housing_Alu", radius=0.068, depth=0.148, segments=24,
                              axis="Y", location=(-0.205, yf - 0.030, 0.518), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Alternator_Copper_Windings", r_outer=0.062, r_inner=0.042,
                                     depth=0.056, segments=24, axis="Y",
                                     location=(-0.205, yf - 0.030, 0.518),
                                     mat_name="copper", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_RotorShaft", radius=0.011, depth=0.095, segments=14,
                              axis="Y", location=(-0.205, yf + 0.050, 0.518),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_Pulley", radius=0.028, depth=0.026, segments=20,
                              axis="Y", location=(-0.205, y_acc, 0.518), bevel=0.003,
                              mat_name="machined_steel", col=col, parent=parent))

    # Насос ГУР (слева снизу)
    objs.append(make_cylinder("PowerSteering_Pump_Body", radius=0.048, depth=0.108, segments=20,
                              axis="Y", location=(-0.195, yf - 0.045, 0.340), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Shaft", radius=0.010, depth=0.098, segments=14,
                              axis="Y", location=(-0.195, yf + 0.048, 0.340),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Pulley", radius=0.056, depth=0.018, segments=24,
                              axis="Y", location=(-0.195, y_acc, 0.340), bevel=0.003,
                              mat_name="chassis_black", col=col, parent=parent))

    # Компрессор кондиционера Denso (справа снизу)
    objs.append(make_cylinder("AC_Compressor_Body", radius=0.062, depth=0.175, segments=22,
                              axis="Y", location=(0.205, yf - 0.055, 0.320), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_DriveShaft", radius=0.014, depth=0.088, segments=16,
                              axis="Y", location=(0.205, yf + 0.050, 0.320),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_ClutchPulley", radius=0.055, depth=0.028, segments=24,
                              axis="Y", location=(0.205, y_acc, 0.320), bevel=0.003,
                              mat_name="forged_steel", col=col, parent=parent))

    # Вискомуфта с 9-лопастным вентилятором охлаждения (по центру перед помпой!)
    z_fan = 0.502
    objs.append(make_cylinder("Viscous_Fan_DriveShaft", radius=0.018, depth=0.145, segments=18,
                              axis="Y", location=(0.0, yf + 0.065, z_fan),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Pulley", radius=0.044, depth=0.022, segments=22,
                              axis="Y", location=(0.0, y_acc, z_fan),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Clutch", radius=0.058, depth=0.036, segments=24,
                              axis="Y", location=(0.0, y_acc + 0.032, z_fan), bevel=0.005,
                              mat_name="cast_aluminum", col=col, parent=parent))
    for k in range(9):
        a = 2.0 * math.pi * k / 9.0
        objs.append(make_box(f"Viscous_Fan_Blade_{k+1}", size=(0.125, 0.014, 0.036),
                             location=(0.118 * math.cos(a), y_acc + 0.038, z_fan + 0.118 * math.sin(a)),
                             rotation=(0.38, -a, 0.0), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=parent))

    # Поликлиновой ремень навесного оборудования (единый змеевидный ремень Mercedes OM 612!)
    serp_pts = [
        ( 0.000, y_acc, zc - 0.076), (-0.195, y_acc, 0.285), (-0.252, y_acc, 0.340),
        (-0.232, y_acc, 0.518), (-0.205, y_acc, 0.548), (0.000, y_acc, z_fan + 0.046),
        ( 0.205, y_acc, 0.376), (0.256, y_acc, 0.320), (0.205, y_acc, 0.264),
    ]
    objs.append(make_tube_along_points("Serpentine_Belt_OM612", serp_pts, radius=0.009, segments=8,
                                       samples=44, closed=True, mat_name="rubber_black", col=col, parent=parent))
    return objs


def _build_turbo_manifolds_intercooler_and_bay(col, parent):
    """5-канальные коллекторы, турбина Garrett VNT, FMIC, радиатор, бачки, ABS/ESP и короб ЭБУ W210."""
    objs = []
    zc = S.Z_CRANK
    z_deck = zc + S.ENG_BLOCK_HEIGHT
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)

    # 1. ПРАВЫЙ БОРТ (+X): 5-канальный выпускной коллектор + ТУРБОКОМПРЕССОР GARRETT GT2256V (VNT)!
    objs.append(make_cylinder("Exhaust_Manifold_Collector", radius=0.032, depth=0.44, segments=18,
                              axis="Y", location=(0.180, y_mid, z_deck + 0.036), bevel=0.008,
                              mat_name="exhaust_cast_iron", col=col, parent=parent))
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_cylinder(f"Exhaust_Manifold_Runner_{idx+1}", radius=0.022, depth=0.088,
                                  segments=16, axis="X", location=(0.138, yc, z_deck + 0.036),
                                  mat_name="exhaust_cast_iron", col=col, parent=parent))

    xt, yt, zt = 0.248, 1.385, 0.512
    objs.append(make_box("Turbo_Manifold_Flange", size=(0.084, 0.068, 0.072),
                         location=(0.212, yt - 0.015, zt + 0.052), bevel=0.006,
                         mat_name="exhaust_cast_iron", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_Turbine_HotHousing", radius=0.072, depth=0.058, segments=26,
                              axis="Y", location=(xt, yt - 0.035, zt), bevel=0.014,
                              mat_name="exhaust_cast_iron", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_CHRA_Core", radius=0.036, depth=0.052, segments=20,
                              axis="Y", location=(xt, yt + 0.012, zt),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_Compressor_ColdHousing", radius=0.076, depth=0.054, segments=26,
                              axis="Y", location=(xt, yt + 0.058, zt), bevel=0.014,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_VNT_Actuator_Canister", radius=0.032, depth=0.050, segments=20,
                              axis="Z", location=(xt + 0.054, yt - 0.015, zt + 0.080), bevel=0.006,
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_VNT_Actuator_Rod", radius=0.004, depth=0.072, segments=10,
                              axis="Z", location=(xt + 0.044, yt - 0.024, zt + 0.036),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Turbo_OilDrain_ReturnPipe",
        [(xt, yt + 0.012, zt - 0.032), (0.205, yt + 0.012, 0.405), (0.105, yt + 0.012, 0.318)],
        radius=0.009, segments=10, samples=12, mat_name="forged_steel", col=col, parent=parent
    ))

    # Корпус воздушного фильтра справа (+X) + ДМРВ (MAF) + гофра к турбине + впускной шноркель к передней панели!
    objs.append(make_box("AirFilter_Box_W210", size=(0.24, 0.34, 0.165),
                         location=(0.435, 1.68, 0.575), bevel=0.016,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("AirFilter_MountFoot", size=(0.14, 0.18, 0.085),
                         location=(0.455, 1.66, 0.468), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "AirFilter_Snorkel_Front",
        [(0.435, 1.84, 0.610), (0.365, 1.98, 0.612), (0.245, 2.025, 0.612)],
        radius=0.032, segments=14, samples=12, mat_name="trim_black_matte", col=col, parent=parent
    ))
    objs.append(make_tube_along_points(
        "AirFilter_MAF_To_Turbo_Pipe",
        [(0.405, 1.54, 0.560), (0.325, 1.49, 0.535), (xt, yt + 0.075, zt)],
        radius=0.034, segments=14, samples=12, mat_name="rubber_black", col=col, parent=parent
    ))

    # 2. ЛЕВЫЙ БОРТ (-X): 5-канальный впускной коллектор с EGR, масляный стакан, топливный фильтр CDI!
    objs.append(make_cylinder("Intake_Manifold_Plenum", radius=0.038, depth=0.45, segments=20,
                              axis="Y", location=(-0.188, y_mid, z_deck + 0.068), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_cylinder(f"Intake_Manifold_Runner_{idx+1}", radius=0.023, depth=0.088,
                                  segments=16, axis="X", location=(-0.142, yc, z_deck + 0.062),
                                  mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("EGR_Valve_Body", radius=0.036, depth=0.086, segments=20,
                              axis="Y", location=(-0.195, S.Y_BLOCK_FRONT - 0.005, z_deck + 0.072), bevel=0.005,
                              mat_name="cast_aluminum", col=col, parent=parent))
    # Масляный фильтр-стакан Mercedes + оранжевый щуп + топливный фильтр CDI
    objs.append(make_cylinder("OilFilter_Housing_W210", radius=0.044, depth=0.145, segments=22,
                              axis="Z", location=(-0.225, 1.29, 0.515), bevel=0.006,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("OilFilter_MountBridge", size=(0.12, 0.06, 0.05),
                         location=(-0.155, 1.29, 0.475), mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Diesel_FuelFilter_CDI", radius=0.042, depth=0.125, segments=20,
                              axis="Z", location=(-0.275, 1.54, 0.565), bevel=0.005,
                              mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_box("Diesel_FuelFilter_Bracket", size=(0.10, 0.04, 0.04),
                         location=(-0.215, 1.54, 0.565), mat_name="forged_steel", col=col, parent=parent))

    # 3. ПЕРЕДНИЙ ПАКЕТ ОХЛАЖДЕНИЯ + ФРОНТАЛЬНЫЙ ИНТЕРКУЛЕР FMIC (Y = 2.035) + ПАТРУБКИ НАДДУВА!
    yr = S.Y_RADIATOR
    objs.append(make_box("Radiator_Core_Alu", size=(0.74, 0.038, 0.36),
                         location=(0.0, yr - 0.038, 0.445), bevel=0.004,
                         mat_name="machined_aluminum", col=col, parent=parent))
    for sx_t, ttag in [(-0.39, "L"), (0.39, "R")]:
        objs.append(make_box(f"Radiator_EndTank_{ttag}", size=(0.048, 0.056, 0.37),
                             location=(sx_t, yr - 0.038, 0.445), bevel=0.008,
                             mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("AC_Condenser_Core", size=(0.70, 0.022, 0.33),
                         location=(0.0, yr + 0.004, 0.445), bevel=0.003,
                         mat_name="machined_aluminum", col=col, parent=parent))
    # ФРОНТАЛЬНЫЙ ИНТЕРКУЛЕР FMIC (внизу перед радиатором — фирменная компоновка Mercedes CDI!)
    objs.append(make_box("Intercooler_FMIC_Core", size=(0.66, 0.052, 0.118),
                         location=(0.0, yr + 0.038, 0.252), bevel=0.006,
                         mat_name="machined_aluminum", col=col, parent=parent))
    for sx_ic, ictag in [(-0.355, "L"), (0.355, "R")]:
        objs.append(make_box(f"Intercooler_FMIC_EndTank_{ictag}", size=(0.062, 0.066, 0.126),
                             location=(sx_ic, yr + 0.038, 0.252), bevel=0.012,
                             mat_name="trim_black_matte", col=col, parent=parent))
    # Горячий патрубок наддува (турбина справа -> правый вход FMIC)
    objs.append(make_tube_along_points(
        "Boost_Pipe_Turbo_To_FMIC",
        [(xt, yt + 0.068, zt - 0.058), (0.315, 1.72, 0.315), (0.365, 1.96, 0.268), (0.365, yr + 0.038, 0.252)],
        radius=0.026, segments=14, samples=16, mat_name="rubber_black", col=col, parent=parent
    ))
    # Холодный патрубок наддува (левый выход FMIC -> клапан EGR / впуск слева!)
    objs.append(make_tube_along_points(
        "Boost_Pipe_FMIC_To_Intake",
        [(-0.365, yr + 0.038, 0.252), (-0.365, 1.94, 0.365), (-0.315, 1.82, 0.560), (-0.195, S.Y_BLOCK_FRONT + 0.025, z_deck + 0.072)],
        radius=0.027, segments=14, samples=16, mat_name="rubber_black", col=col, parent=parent
    ))
    # Верхний и нижний патрубки ОЖ к радиатору
    objs.append(make_tube_along_points(
        "Coolant_Upper_Hose",
        [(-0.075, S.Y_BLOCK_FRONT + 0.02, z_deck + 0.05), (-0.22, 1.86, 0.61), (-0.365, yr - 0.038, 0.58)],
        radius=0.019, segments=12, samples=14, mat_name="rubber_black", col=col, parent=parent
    ))
    objs.append(make_tube_along_points(
        "Coolant_Lower_Hose",
        [(0.085, S.Y_BLOCK_FRONT + 0.01, zc + 0.06), (0.28, 1.86, 0.34), (0.365, yr - 0.038, 0.32)],
        radius=0.019, segments=12, samples=14, mat_name="rubber_black", col=col, parent=parent
    ))

    # 4. РАСШИРИТЕЛЬНЫЙ БАЧОК ОЖ, БАЧОК ОМЫВАТЕЛЯ, ГИДРОБЛОК ABS/ESP, ВУТ+ГТЦ И КОРОБ ЭБУ EDC15C6!
    # Слева (-X): расширительный бачок ОЖ Mercedes + гидроблок ABS/ESP + вакуумный усилитель тормозов + ГТЦ!
    objs.append(make_box("Coolant_ExpansionTank_W210", size=(0.185, 0.205, 0.115),
                         location=(-0.505, 1.62, 0.660), bevel=0.026,
                         mat_name="coolant_tank_plastic", col=col, parent=parent))
    objs.append(make_box("Coolant_ExpansionTank_Fluid", size=(0.160, 0.178, 0.062),
                         location=(-0.505, 1.62, 0.638), bevel=0.015,
                         mat_name="coolant_mb_blue", col=col, parent=parent))
    objs.append(make_cylinder("Coolant_Tank_Cap", radius=0.026, depth=0.018, segments=18,
                              axis="Z", location=(-0.505, 1.66, 0.722), bevel=0.004,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Coolant_Tank_Bracket", size=(0.16, 0.12, 0.12),
                         location=(-0.545, 1.62, 0.565), mat_name="paint_white_inner", col=col, parent=parent))

    objs.append(make_box("ABS_ESP_HydraulicUnit", size=(0.115, 0.135, 0.115),
                         location=(-0.515, 1.32, 0.565), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("ABS_ESP_Bracket", size=(0.10, 0.09, 0.09),
                         location=(-0.545, 1.32, 0.485), mat_name="chassis_black", col=col, parent=parent))
    for kt in range(4):
        objs.append(make_tube_along_points(
            f"ABS_BrakeLine_{kt+1}",
            [(-0.485, 1.30 + kt * 0.016, 0.620), (-0.475, 1.18, 0.640), (-0.420, 1.05, 0.610)],
            radius=0.0032, segments=6, samples=10, mat_name="forged_steel", col=col, parent=parent
        ))

    # Вакуумный усилитель тормозов + ГТЦ с бачком (на перегородке моторного отсека слева!)
    objs.append(make_cylinder("Brake_VacuumBooster", radius=0.112, depth=0.088, segments=28,
                              axis="Y", location=(-0.385, 1.065, 0.645), bevel=0.014,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Brake_MasterCylinder", radius=0.024, depth=0.135, segments=18,
                              axis="Y", location=(-0.385, 1.165, 0.645), bevel=0.004,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Brake_FluidReservoir", size=(0.068, 0.115, 0.062),
                         location=(-0.385, 1.165, 0.702), bevel=0.008,
                         mat_name="coolant_tank_plastic", col=col, parent=parent))
    objs.append(make_cylinder("Brake_FluidCap_Yellow", radius=0.020, depth=0.014, segments=16,
                              axis="Z", location=(-0.385, 1.185, 0.736), bevel=0.003,
                              mat_name="cap_yellow", col=col, parent=parent))

    # Справа (+X): герметичный короб ЭБУ Bosch EDC15C6 + блок реле + бачок омывателя стекла 6 л!
    objs.append(make_box("ECU_Box_EDC15C6_W210", size=(0.245, 0.285, 0.145),
                         location=(0.455, 1.14, 0.668), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("ECU_Box_Support", size=(0.18, 0.22, 0.12),
                         location=(0.465, 1.14, 0.555), mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Washer_FluidTank_W210", size=(0.175, 0.215, 0.165),
                         location=(0.515, 1.88, 0.525), bevel=0.022,
                         mat_name="coolant_tank_plastic", col=col, parent=parent))
    objs.append(make_cylinder("Washer_Tank_Cap_Blue", radius=0.024, depth=0.016, segments=16,
                              axis="Z", location=(0.515, 1.92, 0.614), bevel=0.003,
                              mat_name="cap_blue", col=col, parent=parent))

    # Подушки двигателя (левая и правая опоры OM 612 на переднем подрамнике!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_tube_along_points(
            f"Engine_MountArm_{tag}",
            [(side * 0.11, 1.44, 0.365), (side * 0.24, 1.43, 0.335), (side * 0.29, 1.42, 0.275)],
            radius=0.020, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=parent
        ))
        objs.append(make_cylinder(f"Engine_HydroMount_{tag}", radius=0.040, depth=0.068, segments=18,
                                  axis="Z", location=(side * 0.29, 1.42, 0.248), bevel=0.006,
                                  mat_name="rubber_black", col=col, parent=parent))

    # Стартер слева на колоколе КПП
    objs.append(make_cylinder("Starter_Motor_Body", radius=0.044, depth=0.195, segments=20,
                              axis="Y", location=(-0.155, S.Y_BLOCK_REAR + 0.085, zc - 0.028), bevel=0.006,
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Starter_Solenoid", radius=0.026, depth=0.118, segments=16,
                              axis="Y", location=(-0.192, S.Y_BLOCK_REAR + 0.085, zc + 0.016), bevel=0.004,
                              mat_name="machined_steel", col=col, parent=parent))

    return objs


def build_engine_bay(root_parent):
    """Собирает полное подкапотное пространство E 270 CDI (OM 612)."""
    col = get_or_create_collection("06_Engine_OM612_Externals")
    _build_covers_chain_and_accessories(col, root_parent)
    _build_turbo_manifolds_intercooler_and_bay(col, root_parent)
