# -*- coding: utf-8 -*-
"""
Полное навесное оборудование продольного турбодизеля OM 611 (C 220 CDI, 125 л.с.)
и подкапотное пространство Mercedes-Benz C-Class W202 (1997 Mopf):
- Характерная чёрная декоративная крышка двигателя 'MERCEDES-BENZ · CDI 16V' с объёмной
  хромированной 3D трёхлучевой звездой Mercedes + клапанная крышка + маслозаливная горловина;
- Цепной привод ГРМ OM 611 (звёздочка КВ -> двухрядная цепь -> 2 звёздочки распредвалов DOHC +
  успокоители + передняя алюминиевая крышка ГРМ);
- Поликлиновый привод навесного: генератор Bosch с медной обмоткой, насос ГУР, компрессор кондиционера,
  вискомуфта с 9-лопастным вентилятором;
- Правая сторона (+X): чугунный выпускной коллектор -> турбокомпрессор Garrett GT18V (VNT с актуатором
  и маслоподачей) + корпус воздушного фильтра + ДМРВ (MAF) -> патрубок к турбине ->
  передний алюминиевый интеркулер (FMIC) перед радиатором ОЖ -> труба наддува вверх налево;
- Левая сторона (-X): алюминиевый впускной коллектор с клапаном EGR, масляный стакан Mercedes сверху,
  дизельный топливный фильтр, полупрозрачный бачок ОЖ с сине-зелёным антифризом, бачок омывателя,
  гидроблок ABS/ASR Bosch с 6 трубками, ВУТ + ГТЦ с жёлтой крышкой, короб ЭБУ Bosch EDC15C0;
- Пакет охлаждения спереди: радиатор ОЖ + конденсор кондиционера + интеркулер FMIC + патрубки!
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
from build_body import build_mb_star_3d


def _build_covers_chain_and_accessories(col, parent):
    """Клапанная крышка, чёрная крышка 'MERCEDES-BENZ · CDI 16V' с 3D-звездой, цепной ГРМ DOHC и навесное."""
    objs = []
    zc = S.Z_CRANK                             # 0.342
    z_head_top = zc + S.ENG_BLOCK_HEIGHT + 0.133  # 0.689
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)  # 1.3675
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR        # 0.445
    yf = S.Y_BLOCK_FRONT                              # 1.590

    # 1. Алюминиево-чёрная клапанная крышка DOHC + заливная горловина масла
    objs.append(make_box("Engine_ValveCover_DOHC", size=(0.222, blk_len + 0.008, 0.044),
                         location=(0.0, y_mid, z_head_top + 0.020), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Engine_OilFiller_Cap", radius=0.028, depth=0.024, segments=22,
                              axis="Z", location=(-0.068, S.Y_CYLS[0] + 0.01, z_head_top + 0.062),
                              bevel=0.004, mat_name="trim_black_matte", col=col, parent=parent))

    # 2. ХАРАКТЕРНАЯ ЧЁРНАЯ КРЫШКА ДВИГАТЕЛЯ 'MERCEDES-BENZ · CDI 16V' С ОБЪЁМНОЙ 3D-ЗВЕЗДОЙ!
    #    (Z_top = 0.760 -> идеальный зазор под капотом W202 ~0.825!)
    objs.append(make_box("Engine_Acoustic_Cover_CDI", size=(0.310, 0.485, 0.028),
                         location=(0.0, y_mid + 0.005, z_head_top + 0.052), bevel=0.012, bevel_segs=3,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for sx_r, rtag in [(-0.132, "L"), (0.132, "R")]:
        objs.append(make_box(f"Engine_Cover_SideRib_{rtag}", size=(0.032, 0.440, 0.012),
                             location=(sx_r, y_mid + 0.005, z_head_top + 0.064), bevel=0.005,
                             mat_name="interior_dash_top", col=col, parent=parent))
    # Верхняя графическая панель крышки с текстурой MERCEDES-BENZ · CDI 16V (читается прямо при взгляде спереди!)
    badge = make_box("Engine_Cover_CDI_GraphicPlate", size=(0.230, 0.410, 0.006),
                     location=(0.0, y_mid + 0.005, z_head_top + 0.068), bevel=0.002,
                     mat_name="engine_cover_cdi", col=col, parent=parent)
    assign_planar_uv(badge.data, axis="Z", flip_x=True, flip_y=True)
    objs.append(badge)
    # Объёмная хромированная 3D трёхлучевая звезда Mercedes строго поверх круга звезды на крышке (0 mm BVH!)
    _, st_eng = build_mb_star_3d(
        "Engine_Cover_MB_Star_3D", radius=0.036, thickness=0.006, axis="Z",
        location=(0.0, y_mid - 0.092, z_head_top + 0.072), rotation=(0.0, 0.0, 0.0),
        with_ring=True, ring_ratio=0.12, col=col, parent=parent, mat_name="chrome"
    )
    objs.extend(st_eng)

    # 3. ЦЕПНОЙ ПРИВОД ГРМ OM 611 (двухрядная цепь на переднем торце Y = +1.612: КВ -> 2 звёздочки DOHC!)
    y_ch = yf + 0.022
    z_cam = zc + S.ENG_BLOCK_HEIGHT + 0.117  # 0.673
    objs.append(make_helical_gear("Timing_Crank_Sprocket", teeth=20, pitch_radius=0.032, width=0.026,
                                  bore_radius=0.018, helix_deg=0.0, axis="Y",
                                  location=(0.0, y_ch, zc), mat_name="forged_steel",
                                  col=col, parent=parent, slices=1))
    for side_c, ctag in [(-1, "Intake"), (1, "Exhaust")]:
        objs.append(make_helical_gear(f"Timing_Cam_Sprocket_{ctag}", teeth=38, pitch_radius=0.044, width=0.024,
                                      bore_radius=0.014, helix_deg=0.0, axis="Y",
                                      location=(side_c * 0.044, y_ch, z_cam), mat_name="forged_steel",
                                      col=col, parent=parent, slices=1))
    # Двухрядная роликовая цепь ГРМ OM 611 (огибает звёздочку КВ и ОБА распредвала DOHC!)
    ch_pts = [
        (-0.044, y_ch, z_cam + 0.046),
        ( 0.000, y_ch, z_cam + 0.048),
        ( 0.044, y_ch, z_cam + 0.046),
        ( 0.088, y_ch, z_cam),
        ( 0.068, y_ch, zc + 0.175),
        ( 0.034, y_ch, zc),
        ( 0.000, y_ch, zc - 0.034),
        (-0.034, y_ch, zc),
        (-0.068, y_ch, zc + 0.175),
        (-0.088, y_ch, z_cam),
    ]
    objs.append(make_tube_along_points("Timing_Duplex_Chain", ch_pts, radius=0.011, segments=8,
                                       samples=44, closed=True, mat_name="machined_steel",
                                       col=col, parent=parent))
    # Направляющие башмаки натяжителя цепи + передняя съёмная алюминиевая крышка ГРМ
    for sx_g, gtag in [(-0.072, "GuideL"), (0.072, "TensionerR")]:
        objs.append(make_box(f"Timing_Chain_{gtag}", size=(0.016, 0.026, 0.220),
                             location=(sx_g, y_ch, zc + 0.175), bevel=0.004,
                             mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Timing_FrontCover_Alu", size=(0.215, 0.038, 0.365),
                         location=(0.0, y_ch + 0.010, zc + 0.165), bevel=0.014,
                         mat_name="cast_aluminum", col=col, parent=parent))

    # 4. НАВЕСНОЕ ОБОРУДОВАНИЕ С ЛИТЫМИ КРОНШТЕЙНАМИ (0 mm BVH!)
    y_acc = yf + 0.074  # +1.664
    objs.append(make_box("Engine_Left_AccessoryBracket", size=(0.135, 0.145, 0.235),
                         location=(-0.135, yf - 0.045, 0.425), bevel=0.010,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Engine_Right_AccessoryBracket", size=(0.130, 0.145, 0.195),
                         location=(0.135, yf - 0.055, 0.405), bevel=0.010,
                         mat_name="cast_aluminum", col=col, parent=parent))

    objs.append(make_cylinder("Accessory_Crank_DamperPulley", radius=0.072, depth=0.032, segments=28,
                              axis="Y", location=(0.0, y_acc, zc), bevel=0.004,
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Accessory_Crank_HubShaft", radius=0.022, depth=0.068, segments=18,
                              axis="Y", location=(0.0, yf + 0.044, zc),
                              mat_name="forged_steel", col=col, parent=parent))

    # Генератор Bosch 115A (справа-снизу, с медной обмоткой)
    objs.append(make_cylinder("Alternator_Housing_Alu", radius=0.066, depth=0.140, segments=24,
                              axis="Y", location=(0.195, yf - 0.040, 0.455), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Alternator_Copper_Windings", r_outer=0.060, r_inner=0.040,
                                     depth=0.052, segments=24, axis="Y",
                                     location=(0.195, yf - 0.040, 0.455),
                                     mat_name="copper", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_RotorShaft", radius=0.011, depth=0.074, segments=14,
                              axis="Y", location=(0.195, yf + 0.038, 0.455),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_Pulley", radius=0.028, depth=0.024, segments=20,
                              axis="Y", location=(0.195, y_acc, 0.455), bevel=0.003,
                              mat_name="machined_steel", col=col, parent=parent))

    # Насос ГУР (слева-сверху) + компрессор кондиционера (слева-снизу)
    objs.append(make_cylinder("PowerSteering_Pump_Body", radius=0.048, depth=0.105, segments=20,
                              axis="Y", location=(-0.185, yf - 0.040, 0.495), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Shaft", radius=0.010, depth=0.080, segments=14,
                              axis="Y", location=(-0.185, yf + 0.038, 0.495),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Pulley", radius=0.056, depth=0.018, segments=24,
                              axis="Y", location=(-0.185, y_acc, 0.495), bevel=0.003,
                              mat_name="chassis_black", col=col, parent=parent))

    objs.append(make_cylinder("AC_Compressor_Body", radius=0.060, depth=0.168, segments=22,
                              axis="Y", location=(-0.190, yf - 0.058, 0.320), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_DriveShaft", radius=0.014, depth=0.074, segments=16,
                              axis="Y", location=(-0.190, yf + 0.040, 0.320),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_ClutchPulley", radius=0.054, depth=0.026, segments=24,
                              axis="Y", location=(-0.190, y_acc, 0.320), bevel=0.003,
                              mat_name="forged_steel", col=col, parent=parent))

    # Помпа ОЖ + вискомуфта с 9-лопастным вентилятором по центру!
    z_fan = 0.485
    objs.append(make_cylinder("WaterPump_Fan_Shaft", radius=0.022, depth=0.135, segments=18,
                              axis="Y", location=(0.0, yf + 0.038, z_fan),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Pulley", radius=0.046, depth=0.022, segments=22,
                              axis="Y", location=(0.0, y_acc, z_fan),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Clutch", radius=0.056, depth=0.034, segments=24,
                              axis="Y", location=(0.0, y_acc + 0.032, z_fan), bevel=0.005,
                              mat_name="cast_aluminum", col=col, parent=parent))
    for k in range(9):
        a = 2.0 * math.pi * k / 9.0
        objs.append(make_box(f"Viscous_Fan_Blade_{k+1}", size=(0.110, 0.013, 0.032),
                             location=(0.110 * math.cos(a), y_acc + 0.038, z_fan + 0.110 * math.sin(a)),
                             rotation=(0.38, -a, 0.0), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=parent))

    # Единый поликлиновый ремень OM 611 (огибает все 5 шкивов!)
    serp_pts = [
        (0.0, y_acc, zc - 0.070), (-0.190, y_acc, 0.268), (-0.242, y_acc, 0.320),
        (-0.238, y_acc, 0.495), (-0.185, y_acc, 0.550), (0.0, y_acc, z_fan + 0.048),
        (0.195, y_acc, 0.485), (0.222, y_acc, 0.455), (0.068, y_acc, zc - 0.015),
    ]
    objs.append(make_tube_along_points("Serpentine_Belt_Main", serp_pts, radius=0.009, segments=8,
                                       samples=42, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))
    return objs


def _build_turbo_intercooler_and_bay_aux(col, parent):
    """
    Турбокомпрессор Garrett GT18V (справа), интеркулер FMIC спереди, впускной коллектор и EGR (слева),
    масляный стакан Mercedes, топливный фильтр, бачки ОЖ/омывателя/ГУР, ABS/ASR, ВУТ+ГТЦ, ЭБУ и радиатор!
    """
    objs = []
    z_deck = S.Z_CRANK + S.ENG_BLOCK_HEIGHT  # 0.556
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)

    # 1. ПРАВЫЙ БОРТ (+X): Выпускной коллектор + ТУРБОКОМПРЕССОР GARRETT GT18V + Воздушный фильтр + MAF!
    objs.append(make_cylinder("Exhaust_Manifold_Collector", radius=0.030, depth=0.35, segments=18,
                              axis="Y", location=(0.175, y_mid, z_deck + 0.042), bevel=0.008,
                              mat_name="exhaust_cast_iron", col=col, parent=parent))
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_cylinder(f"Exhaust_Manifold_Runner_{idx+1}", radius=0.020, depth=0.088,
                                  segments=14, axis="X", location=(0.135, yc, z_deck + 0.042),
                                  mat_name="exhaust_cast_iron", col=col, parent=parent))

    # Турбокомпрессор Garrett GT18V (VNT): горячая улитка + картридж CHRA + холодная алюминиевая улитка + актуатор!
    yt, zt = 1.32, 0.495
    objs.append(make_cylinder("Turbo_Garrett_HotHousing", radius=0.062, depth=0.056, segments=24,
                              axis="Y", location=(0.225, yt - 0.038, zt), bevel=0.012,
                              mat_name="exhaust_cast_iron", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_Garrett_CHRA", radius=0.034, depth=0.048, segments=18,
                              axis="Y", location=(0.225, yt, zt),
                              mat_name="cast_iron_block", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_Garrett_CompressorHousing", radius=0.066, depth=0.058, segments=24,
                              axis="Y", location=(0.225, yt + 0.042, zt), bevel=0.014,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_VNT_Actuator", radius=0.024, depth=0.044, segments=18,
                              axis="Z", location=(0.240, yt + 0.010, zt + 0.085), bevel=0.005,
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_VNT_ActuatorRod", radius=0.004, depth=0.062, segments=10,
                              axis="Z", location=(0.240, yt - 0.008, zt + 0.048),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_tube_along_points("Turbo_OilFeed_Line",
                                       [(0.11, yt + 0.02, 0.45), (0.18, yt, 0.52), (0.225, yt, zt + 0.032)],
                                       radius=0.005, segments=8, samples=10, mat_name="machined_steel",
                                       col=col, parent=parent))

    # Корпус воздушного фильтра справа (на брызговике +X) + ДМРВ (MAF) + гофра к компрессору турбины!
    objs.append(make_box("AirFilter_Box_Mercedes", size=(0.185, 0.285, 0.145),
                         location=(0.455, 1.56, 0.585), bevel=0.016,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("AirFilter_MountFoot", size=(0.145, 0.220, 0.095),
                         location=(0.455, 1.56, 0.495), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points("AirIntake_Snorkel_Front",
                                       [(0.455, 1.69, 0.625), (0.425, 1.84, 0.645), (0.36, 1.945, 0.655)],
                                       radius=0.032, segments=12, samples=12, mat_name="trim_black_matte",
                                       col=col, parent=parent))
    objs.append(make_cylinder("MAF_Sensor_Bosch", radius=0.036, depth=0.072, segments=18,
                              axis="Y", location=(0.385, 1.40, 0.565),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points("AirIntake_To_Turbo_Hose",
                                       [(0.42, 1.45, 0.58), (0.36, 1.38, 0.55), (0.225, yt + 0.068, zt)],
                                       radius=0.030, segments=12, samples=14, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. ПЕРЕДНИЙ АЛЮМИНИЕВЫЙ ИНТЕРКУЛЕР (FMIC) + ТРАССА НАДДУВА (Турбина -> Интеркулер -> Впускной коллектор слева!)
    y_ic = S.Y_RADIATOR + 0.038  # +1.983 (строго внизу за нижней прорезью бампера!)
    objs.append(make_box("Intercooler_FMIC_Core", size=(0.64, 0.048, 0.135),
                         location=(0.0, y_ic, 0.285), bevel=0.006,
                         mat_name="radiator_fins", col=col, parent=parent))
    for side_ic, itag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Intercooler_FMIC_EndTank_{itag}", size=(0.068, 0.058, 0.145),
                             location=(side_ic * 0.345, y_ic, 0.285), bevel=0.012,
                             mat_name="trim_black_matte", col=col, parent=parent))
    # Горячая труба наддува (выход турбины справа -> правый бачок интеркулера)
    objs.append(make_tube_along_points("Boost_Pipe_Hot_R",
                                       [(0.225, yt + 0.042, zt - 0.055), (0.31, 1.62, 0.33),
                                        (0.36, 1.85, 0.295), (0.345, y_ic, 0.285)],
                                       radius=0.025, segments=12, samples=16, mat_name="rubber_black",
                                       col=col, parent=parent))
    # Холодная труба наддува (левый бачок интеркулера -> вверх к клапану EGR и впускному коллектору слева!)
    objs.append(make_tube_along_points("Boost_Pipe_Cold_L",
                                       [(-0.345, y_ic, 0.285), (-0.36, 1.78, 0.34), (-0.31, 1.64, 0.56),
                                        (-0.22, 1.56, 0.615)],
                                       radius=0.025, segments=12, samples=16, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 3. ЛЕВЫЙ БОРТ (-X): Впускной коллектор OM 611 + Клапан EGR + Масляный стакан + Топливный фильтр + Стартер!
    objs.append(make_box("Intake_Manifold_Plenum_L", size=(0.105, 0.380, 0.088),
                         location=(-0.185, y_mid, z_deck + 0.052), bevel=0.022,
                         mat_name="cast_aluminum", col=col, parent=parent))
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_cylinder(f"Intake_Manifold_Runner_{idx+1}", radius=0.020, depth=0.092,
                                  segments=14, axis="X", location=(-0.128, yc, z_deck + 0.046),
                                  mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("EGR_Valve_OM611", radius=0.032, depth=0.082, segments=18,
                              axis="Y", location=(-0.210, 1.54, 0.612), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))

    # Фирменный верхний масляный стакан Mercedes с чёрной ребристой крышкой + щуп масла!
    objs.append(make_cylinder("OilFilter_Housing_MB", radius=0.044, depth=0.140, segments=22,
                              axis="Z", location=(-0.220, 1.24, 0.565), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("OilFilter_Cap_Black", radius=0.046, depth=0.032, segments=18,
                              axis="Z", location=(-0.220, 1.24, 0.648), bevel=0.005,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Oil_Dipstick_Tube", radius=0.0055, depth=0.28, segments=10,
                              axis="Z", location=(-0.165, 1.18, 0.545),
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Oil_Dipstick_RedLoop", radius=0.016, depth=0.010, segments=16,
                              axis="Y", location=(-0.165, 1.18, 0.695),
                              mat_name="badge_red", col=col, parent=parent))

    # Дизельный топливный фильтр CDI (слева рядом с впуском) + стартер на колоколе слева!
    objs.append(make_cylinder("Diesel_FuelFilter_Can", radius=0.042, depth=0.125, segments=20,
                              axis="Z", location=(-0.315, 1.46, 0.595), bevel=0.006,
                              mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_box("Diesel_FuelFilter_Bracket", size=(0.115, 0.036, 0.024),
                         location=(-0.265, 1.46, 0.575), bevel=0.004,
                         mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Starter_Motor_Bosch", radius=0.044, depth=0.195, segments=20,
                              axis="Y", location=(-0.165, 1.22, 0.365), bevel=0.006,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Starter_Solenoid", radius=0.024, depth=0.105, segments=16,
                              axis="Y", location=(-0.185, 1.20, 0.415), bevel=0.004,
                              mat_name="forged_steel", col=col, parent=parent))

    # 4. РАДИАТОР ОЖ + КОНДЕНСОР + БАЧКИ (ОЖ, ОМЫВАТЕЛЬ, ГУР) + ГИДРОБЛОК ABS/ASR + ВУТ/ГТЦ + ЭБУ CDI!
    y_rad = S.Y_RADIATOR  # +1.945
    objs.append(make_box("Radiator_Core_Alu", size=(0.68, 0.038, 0.385),
                         location=(0.0, y_rad, 0.460), bevel=0.004,
                         mat_name="radiator_fins", col=col, parent=parent))
    for side_r, rtag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_EndTank_{rtag}", size=(0.062, 0.054, 0.398),
                             location=(side_r * 0.365, y_rad, 0.460), bevel=0.010,
                             mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("AC_Condenser_Core", size=(0.66, 0.020, 0.365),
                         location=(0.0, y_rad + 0.032, 0.472), bevel=0.003,
                         mat_name="radiator_fins", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Radiator_FanShroud", r_outer=0.220, r_inner=0.195, depth=0.056,
                                     segments=32, axis="Y", location=(0.0, y_rad - 0.044, 0.485),
                                     mat_name="trim_black_matte", col=col, parent=parent))

    # Верхний и нижний патрубки ОЖ (радиатор <-> OM 611)
    objs.append(make_tube_along_points("Coolant_Hose_Upper",
                                       [(-0.34, y_rad - 0.02, 0.61), (-0.22, 1.78, 0.63), (-0.06, 1.59, 0.63)],
                                       radius=0.020, segments=10, samples=12, mat_name="rubber_black",
                                       col=col, parent=parent))
    objs.append(make_tube_along_points("Coolant_Hose_Lower",
                                       [(0.34, y_rad - 0.02, 0.33), (0.24, 1.78, 0.34), (0.08, 1.59, 0.38)],
                                       radius=0.020, segments=10, samples=12, mat_name="rubber_black",
                                       col=col, parent=parent))

    # Полупрозрачный расширительный бачок ОЖ Mercedes (справа спереди у стакана, с сине-зелёным антифризом!)
    objs.append(make_box("Coolant_ExpansionTank_MB", size=(0.155, 0.210, 0.125),
                         location=(0.455, 1.24, 0.635), bevel=0.026, bevel_segs=3,
                         mat_name="coolant_tank_white", col=col, parent=parent))
    objs.append(make_box("Coolant_Liquid_MBBlue", size=(0.140, 0.195, 0.068),
                         location=(0.455, 1.24, 0.610), bevel=0.014,
                         mat_name="coolant_blue_mb", col=col, parent=parent))
    objs.append(make_cylinder("Coolant_Tank_Cap", radius=0.028, depth=0.022, segments=20,
                              axis="Z", location=(0.455, 1.28, 0.708), bevel=0.004,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Coolant_Tank_Mount", size=(0.120, 0.160, 0.120),
                         location=(0.455, 1.24, 0.515), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=parent))

    # Бачок омывателя (слева спереди за фарой, с синей крышкой)
    objs.append(make_box("Washer_Fluid_Tank", size=(0.155, 0.220, 0.180),
                         location=(-0.475, 1.66, 0.560), bevel=0.024,
                         mat_name="coolant_tank_white", col=col, parent=parent))
    objs.append(make_cylinder("Washer_Tank_BlueCap", radius=0.026, depth=0.022, segments=18,
                              axis="Z", location=(-0.475, 1.70, 0.662), bevel=0.004,
                              mat_name="cap_blue", col=col, parent=parent))

    # Гидроблок ABS / ASR Bosch (слева на лонжероне перед ВУТ) с 6 медными трубками!
    objs.append(make_box("ABS_ESP_HydroBlock_Alu", size=(0.105, 0.125, 0.095),
                         location=(-0.465, 1.38, 0.535), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("ABS_ESP_PumpMotor", radius=0.036, depth=0.075, segments=18,
                              axis="Y", location=(-0.465, 1.46, 0.535), bevel=0.005,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("ABS_ESP_Bracket", size=(0.088, 0.095, 0.088),
                         location=(-0.465, 1.38, 0.455), bevel=0.004,
                         mat_name="chassis_black", col=col, parent=parent))
    for kt in range(6):
        xt_p = -0.495 + kt * 0.012
        objs.append(make_tube_along_points(f"ABS_BrakeLine_{kt+1}",
                                           [(xt_p, 1.38, 0.585), (xt_p, 1.24, 0.620), (-0.42, 1.10, 0.580)],
                                           radius=0.0032, segments=6, samples=8, mat_name="copper",
                                           col=col, parent=parent))

    # Вакуумный усилитель тормозов (ВУТ) + ГТЦ с бачком и жёлтой крышкой (на моторном щите слева!)
    objs.append(make_cylinder("Brake_VacuumBooster", radius=0.118, depth=0.088, segments=28,
                              axis="Y", location=(-0.385, 1.075, 0.625), bevel=0.012,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Brake_MasterCylinder", radius=0.022, depth=0.140, segments=18,
                              axis="Y", location=(-0.385, 1.180, 0.625), bevel=0.004,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Brake_FluidReservoir", size=(0.068, 0.115, 0.062),
                         location=(-0.385, 1.185, 0.678), bevel=0.010,
                         mat_name="coolant_tank_white", col=col, parent=parent))
    objs.append(make_cylinder("Brake_Reservoir_YellowCap", radius=0.022, depth=0.018, segments=16,
                              axis="Z", location=(-0.385, 1.205, 0.716), bevel=0.003,
                              mat_name="cap_yellow", col=col, parent=parent))

    # Герметичный короб блока предохранителей (слева в plenum) и короб ЭБУ Bosch EDC15C0 (справа в plenum)!
    objs.append(make_box("EngineBay_FuseBox_W202_L", size=(0.240, 0.155, 0.105),
                         location=(-0.505, 1.015, 0.665), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("ECU_Box_Bosch_EDC15_R", size=(0.240, 0.155, 0.105),
                         location=(0.455, 1.015, 0.665), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points("Engine_Harness_MainLoom",
                                       [(0.38, 1.04, 0.66), (0.20, 1.09, 0.67), (0.04, 1.16, 0.68)],
                                       radius=0.013, segments=10, samples=12, mat_name="rubber_black",
                                       col=col, parent=parent))

    return objs


def build_engine_bay(root_parent, eng_root):
    col_ext = get_or_create_collection("06_Engine_OM611_Externals")
    _build_covers_chain_and_accessories(col_ext, eng_root)
    _build_turbo_intercooler_and_bay_aux(col_ext, root_parent)
