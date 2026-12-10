# -*- coding: utf-8 -*-
"""
Полное навесное оборудование 1.9 TDI PD (AVF, 130 л.с.) и подкапотное пространство
VW Passat B5 GP (3BG, 10/2000) — точная продольная компоновка платформы PL45
(сверено по реальным фото B5):
- Съёмная декоративная крышка двигателя 1.9 TDI (с лого VW и красными DI) + клапанная крышка;
- Полный привод ГРМ (шестерни КВ и РВ, помпа ОЖ, натяжитель, обводной ролик, зубчатый ремень + кожух);
- Привод навесного оборудования (генератор с медной обмоткой, вискомуфта с 9-лопастным вентилятором,
  насос ГУР, компрессор кондиционера, поликлиновые ремни);
- Правый борт (пассажирский): корпус воздушного фильтра + ДМРВ (MAF) + воздухозаборник,
  чугунный выпускной коллектор, турбокомпрессор Garrett GT1749VA (VNT с вакуумным актуатором
  и маслоподачей), алюминиевый впускной коллектор, клапан EGR с глушилкой, стартер;
- Задняя часть ГБЦ: тандемный насос (топливо + вакуум);
- Левый борт (водительский): масляный стакан и теплообменник, оранжевый щуп, дизельный топливный фильтр,
  круглый полупрозрачный бачок ОЖ с розовым антифризом G12 и синей крышкой, гидроблок ABS/ESP Bosch
  с 6 тормозными трубками, бачок ГУР с зелёной крышкой, бачок омывателя с синей крышкой,
  боковой интеркулер SMIC в левом углу бампера с магистралями наддува;
- Водоотводный короб (plenum): АКБ 80Ач по центру, вакуумный усилитель тормозов + ГТЦ с жёлтой крышкой
  и герметичный короб ЭБУ (EDC15P+) слева, корпус салонного фильтра справа;
- Передний пакет охлаждения: основной радиатор ОЖ, конденсор кондиционера, электровентилятор, патрубки.
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, create_mesh_object, make_box, make_cylinder,
    make_hollow_cylinder, make_tube_along_points, make_helical_gear,
    assign_planar_uv,
)


def _build_covers_and_timing(col, parent):
    """Клапанная крышка, декоративный кожух 1.9 TDI и полный ременной привод ГРМ + навесного."""
    objs = []
    zc = S.Z_CRANK           # 0.370
    z_head_top = zc + S.ENG_BLOCK_HEIGHT + 0.135  # 0.725
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)  # 1.7545
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR        # 0.419
    yf = S.Y_BLOCK_FRONT                              # 1.964

    # 1. Съёмная чёрная пластиковая клапанная крышка (компактная посадка строго под капотом!)
    objs.append(make_box("Engine_ValveCover", size=(0.205, blk_len + 0.008, 0.044),
                         location=(0.0, y_mid, z_head_top + 0.016), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Engine_OilFiller_Cap", radius=0.028, depth=0.020, segments=22,
                              axis="Z", location=(-0.032, S.Y_CYLS[0] + 0.01, z_head_top + 0.048),
                              bevel=0.004, mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Engine_PCV_Breather", radius=0.024, depth=0.018, segments=20,
                              axis="Z", location=(0.035, S.Y_CYLS[3] - 0.01, z_head_top + 0.042),
                              mat_name="trim_black_matte", col=col, parent=parent))

    # 2. Рельефная скульптурная акустическая крышка 1.9 TDI AVF (опущена на -14 мм — чистый зазор до шумоизоляции капота!)
    cov = make_box("Engine_Acoustic_Cover_19TDI", size=(0.335, 0.470, 0.028),
                   location=(-0.015, y_mid + 0.01, z_head_top + 0.030), bevel=0.012, bevel_segs=3,
                   mat_name="trim_black_matte", col=col, parent=parent)
    objs.append(cov)
    for sx_rib in [-0.145, 0.115]:
        objs.append(make_box(f"Engine_Cover_SideRib_{'L' if sx_rib<0 else 'R'}", size=(0.032, 0.415, 0.014),
                             location=(sx_rib, y_mid + 0.01, z_head_top + 0.041), bevel=0.005,
                             mat_name="interior_dash_top", col=col, parent=parent))
    badge = make_box("Engine_Cover_TDI_EmblemPlate", size=(0.22, 0.33, 0.005),
                     location=(-0.015, y_mid - 0.01, z_head_top + 0.046), bevel=0.002,
                     mat_name="engine_cover_tdi", col=col, parent=parent)
    assign_planar_uv(badge.data, axis="Z", flip_x=True, flip_y=True)
    objs.append(badge)
    objs.append(make_hollow_cylinder("Engine_Cover_OilNeckCollar", r_outer=0.038, r_inner=0.030,
                                     depth=0.012, segments=24, axis="Z",
                                     location=(-0.095, y_mid + 0.175, z_head_top + 0.046),
                                     mat_name="interior_dash_top", col=col, parent=parent))
    objs.append(make_cylinder("Engine_Cover_OilCapTop", radius=0.029, depth=0.016, segments=22,
                              axis="Z", location=(-0.095, y_mid + 0.175, z_head_top + 0.052), bevel=0.004,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Engine_Cover_OilCapGrip", size=(0.046, 0.014, 0.009),
                         location=(-0.095, y_mid + 0.175, z_head_top + 0.061), bevel=0.002,
                         mat_name="interior_dash_top", col=col, parent=parent))
    for idx_n, (xn, yn) in enumerate([(-0.125, y_mid - 0.175), (0.095, y_mid - 0.175), (0.095, y_mid + 0.175)]):
        objs.append(make_cylinder(f"Engine_Cover_MountCap_{idx_n+1}", radius=0.012, depth=0.008, segments=14,
                                  axis="Z", location=(xn, yn, z_head_top + 0.046), bevel=0.002,
                                  mat_name="interior_dash_top", col=col, parent=parent))

    # 3. ПРИВОД ГРМ (на переднем торце блока Y = +1.985, закрыт съёмным передним кожухом!)
    y_belt = yf + 0.024  # +1.988
    # Шестерня коленвала (зубчатая, 22 зуба)
    objs.append(make_helical_gear("Timing_Crank_Sprocket", teeth=22, pitch_radius=0.033, width=0.030,
                                  bore_radius=0.018, helix_deg=0.0, axis="Y",
                                  location=(0.0, y_belt, zc), mat_name="forged_steel",
                                  col=col, parent=parent, slices=1))
    # Шестерня распредвала (44 зуба, в 2 раза больше КВ — 4-тактный цикл! + 3 регулировочных болта PD!)
    z_cam = zc + S.ENG_BLOCK_HEIGHT + 0.121  # 0.711
    objs.append(make_helical_gear("Timing_Cam_Sprocket", teeth=44, pitch_radius=0.064, width=0.030,
                                  bore_radius=0.022, helix_deg=0.0, axis="Y",
                                  location=(0.018, y_belt, z_cam), mat_name="forged_steel",
                                  col=col, parent=parent, slices=1))
    for k in range(3):
        a = 2.0 * math.pi * k / 3.0
        objs.append(make_cylinder(f"Timing_Cam_AdjustBolt_{k+1}", radius=0.006, depth=0.012, segments=6,
                                  axis="Y", location=(0.018 + 0.035 * math.cos(a), y_belt + 0.018, z_cam + 0.035 * math.sin(a)),
                                  mat_name="machined_steel", col=col, parent=parent))
    # Шестерня водяного насоса (помпы ОЖ, приводится ремнём ГРМ на PD!)
    objs.append(make_helical_gear("Timing_WaterPump_Sprocket", teeth=20, pitch_radius=0.030, width=0.030,
                                  bore_radius=0.010, helix_deg=0.0, axis="Y",
                                  location=(-0.056, y_belt, zc + 0.125), mat_name="machined_steel",
                                  col=col, parent=parent, slices=1))
    # Натяжной ролик (справа) и обводной ролик (слева)
    objs.append(make_cylinder("Timing_Tensioner_Roller", radius=0.034, depth=0.032, segments=24,
                              axis="Y", location=(0.068, y_belt, zc + 0.195), bevel=0.003,
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Timing_Idler_Roller", radius=0.022, depth=0.032, segments=20,
                              axis="Y", location=(-0.052, y_belt, zc + 0.255), bevel=0.002,
                              mat_name="machined_steel", col=col, parent=parent))

    # Зубчатый ремень ГРМ (огибает все 5 шкивов и роликов!)
    tb_pts = [
        ( 0.018, y_belt, z_cam + 0.068),
        ( 0.082, y_belt, z_cam + 0.012),
        ( 0.088, y_belt, zc + 0.195),
        ( 0.036, y_belt, zc),
        ( 0.000, y_belt, zc - 0.036),
        (-0.038, y_belt, zc + 0.008),
        (-0.082, y_belt, zc + 0.125),
        (-0.072, y_belt, zc + 0.255),
        (-0.048, y_belt, z_cam + 0.025),
    ]
    objs.append(make_tube_along_points("Timing_Belt_Toothed", tb_pts, radius=0.014, segments=8,
                                       samples=48, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # Съёмный верхний и нижний пластиковый кожух ГРМ (можно скрыть для изучения меток ГРМ!)
    objs.append(make_box("Timing_Belt_UpperCover", size=(0.195, 0.045, 0.215),
                         location=(0.010, y_belt + 0.012, zc + 0.295), bevel=0.014,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Timing_Belt_LowerCover", size=(0.185, 0.042, 0.220),
                         location=(0.005, y_belt + 0.010, zc + 0.085), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=parent))

    # 4. НАВЕСНОЕ ОБОРУДОВАНИЕ С ЛИТЫМИ КРОНШТЕЙНАМИ К БЛОКУ (НОЛЬ висящих генераторов, насосов, компрессора и муфты!)
    y_acc = yf + 0.072  # +2.036
    # Главный литой алюминиевый кронштейн навесного оборудования слева на блоке (держит генератор, насос ГУР и вискомуфту!)
    objs.append(make_box("Engine_Left_AccessoryBracket", size=(0.145, 0.145, 0.245),
                         location=(-0.135, yf - 0.045, 0.430), bevel=0.010,
                         mat_name="cast_aluminum", col=col, parent=parent))
    # Литой алюминиевый кронштейн компрессора кондиционера справа на блоке!
    objs.append(make_box("AC_Compressor_MountBracket", size=(0.120, 0.140, 0.095),
                         location=(0.135, yf - 0.065, 0.345), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))

    # Демпферный шкив коленвала (соединён валом с носком коленвала!)
    objs.append(make_cylinder("Accessory_Crank_DamperPulley", radius=0.074, depth=0.034, segments=28,
                              axis="Y", location=(0.0, y_acc, zc), bevel=0.004,
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Accessory_Crank_HubShaft", radius=0.022, depth=0.065, segments=18,
                              axis="Y", location=(0.0, yf + 0.042, zc),
                              mat_name="forged_steel", col=col, parent=parent))
    # ГЕНЕРАТОР Bosch 120A (на левом кронштейне, вал соединяет корпус со шкивом!)
    objs.append(make_cylinder("Alternator_Housing_Alu", radius=0.068, depth=0.145, segments=24,
                              axis="Y", location=(-0.195, yf - 0.035, 0.515), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Alternator_Copper_Windings", r_outer=0.062, r_inner=0.042,
                                     depth=0.055, segments=24, axis="Y",
                                     location=(-0.195, yf - 0.035, 0.515),
                                     mat_name="copper", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_RotorShaft", radius=0.011, depth=0.070, segments=14,
                              axis="Y", location=(-0.195, yf + 0.042, 0.515),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_Pulley", radius=0.028, depth=0.026, segments=20,
                              axis="Y", location=(-0.195, y_acc, 0.515), bevel=0.003,
                              mat_name="machined_steel", col=col, parent=parent))

    # НАСОС ГУР (на левом кронштейне, вал соединяет насос со шкивом!)
    objs.append(make_cylinder("PowerSteering_Pump_Body", radius=0.048, depth=0.105, segments=20,
                              axis="Y", location=(-0.185, yf - 0.045, 0.335), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Shaft", radius=0.010, depth=0.080, segments=14,
                              axis="Y", location=(-0.185, yf + 0.038, 0.335),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Pulley", radius=0.056, depth=0.018, segments=24,
                              axis="Y", location=(-0.185, y_acc, 0.335), bevel=0.003,
                              mat_name="chassis_black", col=col, parent=parent))

    # КОМПРЕССОР КОНДИЦИОНЕРА Denso (на правом кронштейне, вал соединяет компрессор с электромуфтой!)
    objs.append(make_cylinder("AC_Compressor_Body", radius=0.062, depth=0.175, segments=22,
                              axis="Y", location=(0.195, yf - 0.065, 0.315), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_DriveShaft", radius=0.014, depth=0.070, segments=16,
                              axis="Y", location=(0.195, yf + 0.040, 0.315),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_ClutchPulley", radius=0.055, depth=0.028, segments=24,
                              axis="Y", location=(0.195, y_acc + 0.018, 0.315), bevel=0.003,
                              mat_name="forged_steel", col=col, parent=parent))

    # ВИСКОМУФТА И 9-ЛОПАСТНОЙ ВЕНТИЛЯТОР (на приводном валу от кронштейна навесного — НЕ висит!)
    z_fan = 0.505
    objs.append(make_cylinder("Viscous_Fan_DriveShaft", radius=0.018, depth=0.145, segments=18,
                              axis="Y", location=(-0.065, yf + 0.035, z_fan),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Pulley", radius=0.044, depth=0.022, segments=22,
                              axis="Y", location=(-0.065, y_acc, z_fan),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Clutch", radius=0.058, depth=0.036, segments=24,
                              axis="Y", location=(-0.065, y_acc + 0.032, z_fan), bevel=0.005,
                              mat_name="cast_aluminum", col=col, parent=parent))
    for k in range(9):
        a = 2.0 * math.pi * k / 9.0
        bx = -0.065 + 0.115 * math.cos(a)
        bz = z_fan + 0.115 * math.sin(a)
        objs.append(make_box(f"Viscous_Fan_Blade_{k+1}", size=(0.115, 0.014, 0.034),
                             location=(bx, y_acc + 0.038, bz), rotation=(0.38, -a, 0.0),
                             bevel=0.003, mat_name="trim_black_matte", col=col, parent=parent))

    # Поликлиновые ремни (основной + ремень компрессора кондиционера)
    serp_pts = [
        (0.0, y_acc, zc - 0.072), (-0.185, y_acc, 0.335 - 0.055),
        (-0.240, y_acc, 0.340), (-0.222, y_acc, 0.515),
        (-0.195, y_acc, 0.545), (-0.065, y_acc, z_fan + 0.042),
        (0.065, y_acc, zc + 0.035),
    ]
    objs.append(make_tube_along_points("Serpentine_Belt_Main", serp_pts, radius=0.009, segments=8,
                                       samples=36, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))
    ac_pts = [
        (0.0, y_acc + 0.018, zc + 0.065), (0.205, y_acc + 0.018, 0.370),
        (0.245, y_acc + 0.018, 0.315), (0.195, y_acc + 0.018, 0.258),
        (0.0, y_acc + 0.018, zc - 0.065),
    ]
    objs.append(make_tube_along_points("Serpentine_Belt_AC", ac_pts, radius=0.007, segments=8,
                                       samples=24, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    return objs


def _build_turbo_manifolds_intake_tandem(col, parent):
    """
    Впускной и выпускной коллекторы (правая сторона ГБЦ — противоточная схема 8V!),
    турбокомпрессор Garrett GT1749VA VNT, клапан EGR, тандемный насос, воздушный фильтр и стартер.
    """
    objs = []
    z_deck = S.Z_CRANK + S.ENG_BLOCK_HEIGHT  # 0.590
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)

    # 1. Чугунный 4-канальный выпускной коллектор (правая сторона, Z = 0.625)
    objs.append(make_cylinder("Exhaust_Manifold_Collector", radius=0.032, depth=0.34, segments=18,
                              axis="Y", location=(0.175, y_mid, z_deck + 0.035), bevel=0.008,
                              mat_name="exhaust_cast_iron", col=col, parent=parent))
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_cylinder(f"Exhaust_Manifold_Runner_{idx+1}", radius=0.022, depth=0.085,
                                  segments=16, axis="X", location=(0.135, yc + 0.018, z_deck + 0.035),
                                  mat_name="exhaust_cast_iron", col=col, parent=parent))

    # 2. ТУРБОКОМПРЕССОР GARRETT GT1749VA (VNT — под выпускным коллектором, справа сзади!)
    xt, yt, zt = 0.235, 1.665, 0.525
    # Горячая чугунная улитка (турбинная часть)
    objs.append(make_cylinder("Turbo_Turbine_HotHousing", radius=0.068, depth=0.056, segments=26,
                              axis="Y", location=(xt, yt - 0.035, zt), bevel=0.014,
                              mat_name="exhaust_cast_iron", col=col, parent=parent))
    # Центральный картридж CHRA (подшипниковый узел + маслоподача сверху!)
    objs.append(make_cylinder("Turbo_CHRA_Core", radius=0.034, depth=0.052, segments=20,
                              axis="Y", location=(xt, yt + 0.010, zt),
                              mat_name="forged_steel", col=col, parent=parent))
    # Холодная алюминиевая улитка (компрессорная часть)
    objs.append(make_cylinder("Turbo_Compressor_ColdHousing", radius=0.072, depth=0.052, segments=26,
                              axis="Y", location=(xt, yt + 0.055, zt), bevel=0.014,
                              mat_name="cast_aluminum", col=col, parent=parent))
    # Вакуумный актуатор изменяемой геометрии VNT (грибок + шток к лопаткам!)
    objs.append(make_cylinder("Turbo_VNT_Actuator_Canister", radius=0.030, depth=0.048, segments=20,
                              axis="Z", location=(xt + 0.052, yt - 0.015, zt + 0.078), bevel=0.006,
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_VNT_Actuator_Rod", radius=0.004, depth=0.072, segments=10,
                              axis="Z", location=(xt + 0.042, yt - 0.025, zt + 0.035),
                              mat_name="machined_steel", col=col, parent=parent))
    # Трубка слива масла с картриджа турбины вниз в блок/поддон + фланец коллектор->турбина!
    objs.append(make_box("Turbo_Manifold_Flange", size=(0.082, 0.068, 0.072),
                         location=(0.205, yt - 0.020, zt + 0.052), bevel=0.006,
                         mat_name="exhaust_cast_iron", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Turbo_OilDrain_ReturnPipe",
        [(xt, yt + 0.010, zt - 0.030), (0.195, yt + 0.010, 0.415), (0.105, yt + 0.010, 0.320)],
        radius=0.009, segments=10, samples=12, mat_name="forged_steel", col=col, parent=parent
    ))
    objs.append(make_tube_along_points(
        "Turbo_OilFeed_Line",
        [(-0.155, 1.72, 0.48), (-0.06, 1.52, 0.56), (0.14, 1.54, 0.59), (xt, yt + 0.010, zt + 0.036)],
        radius=0.0055, segments=8, samples=16, mat_name="machined_steel", col=col, parent=parent
    ))

    # 3. Алюминиевый впускной коллектор (сверху над выпускным на правой стороне!) + КЛАПАН EGR!
    objs.append(make_cylinder("Intake_Manifold_Plenum", radius=0.034, depth=0.35, segments=20,
                              axis="Y", location=(0.175, y_mid, z_deck + 0.098), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_cylinder(f"Intake_Manifold_Runner_{idx+1}", radius=0.022, depth=0.088,
                                  segments=16, axis="X", location=(0.135, yc - 0.018, z_deck + 0.092),
                                  mat_name="cast_aluminum", col=col, parent=parent))
    # Клапан EGR + пневматическая заслонка мягкого глушения (плотно состыкованы без зазора!)
    objs.append(make_cylinder("EGR_Valve_Body", radius=0.034, depth=0.088, segments=20,
                              axis="Y", location=(0.185, S.Y_BLOCK_FRONT - 0.015, z_deck + 0.105), bevel=0.005,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("EGR_Vacuum_Diaphragm", radius=0.036, depth=0.034, segments=22,
                              axis="Z", location=(0.185, S.Y_BLOCK_FRONT - 0.015, z_deck + 0.144), bevel=0.006,
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "EGR_Exhaust_Pipe",
        [(0.185, S.Y_CYLS[0], z_deck + 0.035), (0.210, S.Y_BLOCK_FRONT - 0.010, z_deck + 0.068),
         (0.185, S.Y_BLOCK_FRONT - 0.015, z_deck + 0.098)],
        radius=0.012, segments=10, samples=12, mat_name="exhaust_steel", col=col, parent=parent
    ))

    # 4. Корпус воздушного фильтра на резиновых опорах правого лонжерона + ДМРВ (MAF) без зазоров!
    objs.append(make_box("AirFilter_Box_Housing", size=(0.24, 0.34, 0.19),
                         location=(0.455, 1.66, 0.565), bevel=0.016,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("AirFilter_MountFoot_R", size=(0.10, 0.18, 0.065),
                         location=(0.475, 1.66, 0.470), bevel=0.006,
                         mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "AirIntake_FrontSnorkel",
        [(0.455, 1.80, 0.615), (0.435, 1.98, 0.655), (0.365, 2.11, 0.655)],
        radius=0.036, segments=14, samples=12, mat_name="trim_black_matte", col=col, parent=parent
    ))
    objs.append(make_cylinder("MAF_Sensor_Housing", radius=0.038, depth=0.110, segments=20,
                              axis="Y", location=(0.405, 1.495, 0.600),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Turbo_Intake_Hose",
        [(0.405, 1.45, 0.600), (0.355, 1.50, 0.565), (xt + 0.02, yt + 0.065, zt)],
        radius=0.030, segments=14, samples=14, mat_name="rubber_black", col=col, parent=parent
    ))

    # 5. Тандемный насос (топливо + вакуум) на заднем торце ГБЦ
    objs.append(make_cylinder("Tandem_Pump_Housing", radius=0.056, depth=0.068, segments=22,
                              axis="Y", location=(0.018, S.Y_BLOCK_REAR - 0.032, z_deck + 0.105),
                              bevel=0.008, mat_name="cast_aluminum", col=col, parent=parent))

    # 6. Стартер Bosch 2.0 кВт с фланцем крепления к колоколу КПП (соленоид плотно на корпусе!)
    objs.append(make_box("Starter_Bellhousing_MountFlange", size=(0.095, 0.048, 0.095),
                         location=(0.155, 1.535, 0.325), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Starter_Motor_Body", radius=0.044, depth=0.22, segments=22,
                              axis="Y", location=(0.175, 1.62, 0.315), bevel=0.006,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Starter_Solenoid", radius=0.026, depth=0.12, segments=18,
                              axis="Y", location=(0.195, 1.60, 0.362), bevel=0.004,
                              mat_name="machined_steel", col=col, parent=parent))

    return objs


def _build_cooling_intercooler_left_bay_plenum(col, parent):
    """
    Передний пакет радиаторов, левый интеркулер SMIC с магистралями наддува,
    левый борт моторного отсека (маслостакан, щуп, топливный фильтр, бачок ОЖ G12, ABS Bosch,
    бачки ГУР и омывателя) и полный водоотводный короб (АКБ, ВУТ+ГТЦ, ЭБУ, салонный фильтр)!
    """
    objs = []

    # 1. Основной радиатор охлаждения + конденсор кондиционера + электровентилятор справа (Y = +2.10..+2.17)
    objs.append(make_box("Radiator_Main_Core", size=(0.68, 0.036, 0.41),
                         location=(0.0, S.Y_RADIATOR, 0.475), bevel=0.005,
                         mat_name="machined_aluminum", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_EndTank_{tag}", size=(0.055, 0.048, 0.42),
                             location=(side * 0.365, S.Y_RADIATOR, 0.475), bevel=0.008,
                             mat_name="trim_black_matte", col=col, parent=parent))
    # Конденсор кондиционера прямо перед радиатором
    objs.append(make_box("AC_Condenser_Core", size=(0.62, 0.022, 0.38),
                         location=(0.0, S.Y_RADIATOR + 0.038, 0.470), bevel=0.003,
                         mat_name="machined_aluminum", col=col, parent=parent))
    # Вспомогательный электровентилятор кондиционера (справа на радиаторе)
    objs.append(make_hollow_cylinder("Aux_ElectricFan_Shroud", r_outer=0.145, r_inner=0.132,
                                     depth=0.038, segments=28, axis="Y",
                                     location=(0.185, S.Y_RADIATOR - 0.034, 0.485),
                                     mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Aux_ElectricFan_Motor", radius=0.042, depth=0.042, segments=20,
                              axis="Y", location=(0.185, S.Y_RADIATOR - 0.034, 0.485),
                              mat_name="chassis_black", col=col, parent=parent))

    # Верхний и нижний толстые резиновые патрубки радиатора ОЖ
    objs.append(make_tube_along_points(
        "Coolant_Hose_Upper",
        [(-0.08, 1.88, 0.65), (-0.24, 1.98, 0.64), (-0.34, S.Y_RADIATOR - 0.02, 0.62)],
        radius=0.021, segments=12, samples=14, mat_name="rubber_black", col=col, parent=parent
    ))
    objs.append(make_tube_along_points(
        "Coolant_Hose_Lower",
        [(-0.09, 1.86, 0.36), (-0.28, 1.98, 0.31), (-0.34, S.Y_RADIATOR - 0.02, 0.30)],
        radius=0.021, segments=12, samples=14, mat_name="rubber_black", col=col, parent=parent
    ))

    # 2. ИНТЕРКУЛЕР (SMIC) в левом переднем углу бампера + силовой кронштейн к левому лонжерону!
    objs.append(make_box("Intercooler_SMIC_Core", size=(0.19, 0.085, 0.21),
                         location=(-0.565, 2.02, 0.355), rotation=(0.0, 0.0, 0.24), bevel=0.008,
                         mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_box("Intercooler_SMIC_MountBracket", size=(0.12, 0.055, 0.036),
                         location=(-0.495, 2.02, 0.435), bevel=0.004,
                         mat_name="chassis_black", col=col, parent=parent))
    for dz_ic, itag in [(-0.115, "Bot"), (0.115, "Top")]:
        objs.append(make_box(f"Intercooler_EndTank_{itag}", size=(0.185, 0.082, 0.045),
                             location=(-0.565, 2.02, 0.355 + dz_ic), rotation=(0.0, 0.0, 0.24),
                             bevel=0.010, mat_name="trim_black_matte", col=col, parent=parent))
    # Нижний напорный патрубок от турбины через переднюю металлическую трубу к низу интеркулера SMIC!
    objs.append(make_tube_along_points(
        "Boost_Pipe_Turbo_To_SMIC",
        [(0.235, 1.72, 0.48), (0.31, 1.95, 0.28), (0.0, 2.09, 0.235), (-0.42, 2.08, 0.245), (-0.55, 2.01, 0.255)],
        radius=0.026, segments=12, samples=22, mat_name="chassis_black", col=col, parent=parent
    ))
    objs.append(make_tube_along_points(
        "Boost_Pipe_SMIC_To_EGR",
        [(-0.54, 1.98, 0.47), (-0.42, 1.82, 0.54), (-0.30, 1.42, 0.635), (0.04, 1.38, 0.650),
         (0.26, 1.58, 0.660), (0.20, 1.92, 0.665)],
        radius=0.025, segments=12, samples=26, mat_name="trim_black_matte", col=col, parent=parent
    ))

    # 3. ЛЕВЫЙ БОРТ МОТОРНОГО ОТСЕКА — КАЖДЫЙ УЗЕЛ НА СВОЁМ РЕАЛЬНОМ КРОНШТЕЙНЕ (НОЛЬ висящих деталей!)
    # Корпус масляного фильтра и теплообменник масла + литой фланец к левой стенке блока + оранжевый щуп в картер!
    objs.append(make_box("OilFilter_Block_MountFlange", size=(0.075, 0.095, 0.085),
                         location=(-0.125, 1.72, 0.465), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("OilFilter_Housing_And_Cooler", radius=0.046, depth=0.145, segments=22,
                              axis="Z", location=(-0.165, 1.72, 0.475), rotation=(0.0, -0.22, 0.0),
                              bevel=0.008, mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("OilFilter_Cap_Black", radius=0.044, depth=0.036, segments=20,
                              axis="Z", location=(-0.180, 1.72, 0.552), rotation=(0.0, -0.22, 0.0),
                              bevel=0.005, mat_name="trim_black_matte", col=col, parent=parent))
    # Оранжевый щуп уровня масла — нижний конец входит намертво в левую стенку блока/картера (x=-0.095)!
    objs.append(make_tube_along_points(
        "Oil_Dipstick_Tube",
        [(-0.088, 1.79, 0.365), (-0.118, 1.79, 0.42), (-0.155, 1.79, 0.58), (-0.175, 1.79, 0.71)],
        radius=0.0055, segments=8, samples=12, mat_name="dipstick_orange", col=col, parent=parent
    ))
    objs.append(make_hollow_cylinder("Oil_Dipstick_HandleRing", r_outer=0.020, r_inner=0.012,
                                     depth=0.008, segments=18, axis="Y",
                                     location=(-0.178, 1.79, 0.728),
                                     mat_name="dipstick_orange", col=col, parent=parent))

    # Дизельный топливный фильтр + стальной хомут-кронштейн к левой стенке моторного щита/поддона!
    objs.append(make_cylinder("Diesel_FuelFilter_Canister", radius=0.044, depth=0.155, segments=24,
                              axis="Z", location=(-0.275, 1.54, 0.585), bevel=0.006,
                              mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_box("Diesel_FuelFilter_Bracket", size=(0.055, 0.39, 0.038),
                         location=(-0.275, 1.345, 0.585), bevel=0.005,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "FuelFilter_To_Tandem_Hose",
        [(-0.275, 1.54, 0.660), (-0.16, 1.49, 0.705), (0.01, 1.51, 0.695)],
        radius=0.006, segments=8, samples=12, mat_name="rubber_black", col=col, parent=parent
    ))

    # Фирменный КРУГЛЫЙ расширительный бачок ОЖ с кронштейном к перегородке и нижним шлангом подачи ОЖ!
    bm_sp = bmesh.new()
    bmesh.ops.create_uvsphere(bm_sp, u_segments=26, v_segments=16, radius=0.086)
    objs.append(create_mesh_object("Coolant_ExpansionTank_Ball", bm_sp, mat_name="tank_translucent",
                                   col=col, parent=parent, smooth=True, location=(-0.395, 1.38, 0.675)))
    objs.append(make_box("Coolant_Tank_WallBracket", size=(0.065, 0.24, 0.032),
                         location=(-0.395, 1.265, 0.675), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Coolant_Tank_BottomSupplyHose",
        [(-0.395, 1.38, 0.592), (-0.36, 1.48, 0.485), (-0.18, 1.66, 0.445), (-0.095, 1.82, 0.395)],
        radius=0.011, segments=10, samples=14, mat_name="rubber_black", col=col, parent=parent
    ))
    objs.append(make_hollow_cylinder("Coolant_Tank_WeldSeam", r_outer=0.092, r_inner=0.082, depth=0.008,
                                     segments=28, axis="Z", location=(-0.395, 1.38, 0.675),
                                     mat_name="tank_translucent", col=col, parent=parent))
    bm_g12 = bmesh.new()
    bmesh.ops.create_uvsphere(bm_g12, u_segments=20, v_segments=12, radius=0.076)
    bmesh.ops.scale(bm_g12, vec=(1.0, 1.0, 0.65), verts=bm_g12.verts)
    objs.append(create_mesh_object("Coolant_G12_PinkLiquid", bm_g12, mat_name="coolant_g12",
                                   col=col, parent=parent, smooth=True, location=(-0.395, 1.38, 0.654)))
    objs.append(make_cylinder("Coolant_Tank_BlueCap", radius=0.032, depth=0.024, segments=22,
                              axis="Z", location=(-0.395, 1.38, 0.764), bevel=0.005,
                              mat_name="cap_blue", col=col, parent=parent))
    objs.append(make_box("Coolant_Tank_SensorG32", size=(0.024, 0.032, 0.022),
                         location=(-0.335, 1.44, 0.715), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Coolant_Return_SmallHose",
        [(-0.365, 1.455, 0.705), (-0.435, 1.62, 0.655), (-0.425, 1.88, 0.640), (-0.345, S.Y_RADIATOR - 0.02, 0.635)],
        radius=0.0062, segments=8, samples=16, mat_name="rubber_black", col=col, parent=parent
    ))

    # Гидроблок ABS / ESP Bosch 5.3/5.7 + Г-образный стальной кронштейн на левый лонжерон!
    objs.append(make_box("ABS_ESP_MountBracket", size=(0.085, 0.110, 0.088),
                         location=(-0.485, 1.58, 0.478), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("ABS_ESP_HydraulicBlock", size=(0.095, 0.115, 0.098),
                         location=(-0.505, 1.58, 0.545), bevel=0.008,
                         mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_box("ABS_ESP_ECU_Module", size=(0.038, 0.110, 0.095),
                         location=(-0.442, 1.58, 0.545), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for k in range(2):
        objs.append(make_tube_along_points(
            f"ABS_BrakePipe_MC_{k+1}",
            [(-0.500 - k * 0.014, 1.55, 0.592),
             (-0.500 - k * 0.014, 1.51, 0.598),
             (-0.485 - k * 0.010, 1.32, 0.578),
             (-0.390, 1.21, 0.640 + k * 0.016),
             (-0.345, 1.16, 0.695 + k * 0.010)],
            radius=0.0032, segments=6, samples=18, mat_name="copper", col=col, parent=parent
        ))
    for k in range(4):
        objs.append(make_tube_along_points(
            f"ABS_BrakePipe_Wheel_{k+1}",
            [(-0.505, 1.565 + k * 0.012, 0.592),
             (-0.525, 1.565 + k * 0.012, 0.602),
             (-0.535, 1.480 + k * 0.008, 0.535),
             (-0.505 + k * 0.010, 1.240, 0.455),
             (-0.420 + k * 0.015, 1.040, 0.320)],
            radius=0.0030, segments=6, samples=16, mat_name="copper", col=col, parent=parent
        ))

    # Бачок ГУР с кронштейном к лонжерону и 2 шлангами к насосу ГУР + полноценный бачок омывателя с горловиной!
    objs.append(make_box("PowerSteering_Reservoir_Bracket", size=(0.085, 0.075, 0.065),
                         location=(-0.510, 1.82, 0.472), bevel=0.005,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("PowerSteering_Reservoir", size=(0.095, 0.115, 0.135),
                         location=(-0.535, 1.82, 0.555), bevel=0.016,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_GreenCap", radius=0.026, depth=0.022, segments=20,
                              axis="Z", location=(-0.535, 1.82, 0.630), bevel=0.004,
                              mat_name="cap_green", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "PowerSteering_SupplyHose",
        [(-0.535, 1.84, 0.490), (-0.42, 1.88, 0.395), (-0.21, 1.91, 0.340)],
        radius=0.009, segments=8, samples=12, mat_name="rubber_black", col=col, parent=parent
    ))
    # Нижний бачок омывателя 4.5 л (закреплён на левом брызговике под горловиной!)
    objs.append(make_box("Washer_Fluid_LowerTank", size=(0.110, 0.165, 0.155),
                         location=(-0.600, 1.66, 0.510), bevel=0.020,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("Washer_Fluid_FillerNeck", radius=0.026, depth=0.145, segments=18,
                              axis="Z", location=(-0.595, 1.66, 0.615),
                              mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("Washer_Fluid_BlueCap", radius=0.029, depth=0.015, segments=20,
                              axis="Z", location=(-0.595, 1.66, 0.692), bevel=0.003,
                              mat_name="cap_blue", col=col, parent=parent))

    # Хромированные хомуты на верхних патрубках ОЖ и красный плюсовой кабель АКБ!
    for ch_loc in [(-0.10, 1.89, 0.648), (-0.33, S.Y_RADIATOR - 0.03, 0.622)]:
        objs.append(make_hollow_cylinder("Coolant_Hose_Clamp", r_outer=0.024, r_inner=0.020, depth=0.012,
                                         segments=18, axis="X", location=ch_loc,
                                         mat_name="chrome", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Battery_Positive_RedCable",
        [(-0.115, 1.12, 0.820), (-0.115, 1.135, 0.720), (-0.10, 1.24, 0.615), (0.14, 1.54, 0.365)],
        radius=0.0065, segments=8, samples=16, mat_name="wire_red", col=col, parent=parent
    ))

    # 4. ВОДООТВОДНЫЙ КОРОБ (PLENUM CHAMBER, Y = +1.00..+1.155 — фирменная визитка B5!)
    # Аккумулятор 12V 80Ah по центру!
    objs.append(make_box("Battery_12V_80Ah", size=(0.315, 0.175, 0.190),
                         location=(0.01, 1.08, 0.725), bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Battery_Terminal_Pos", radius=0.012, depth=0.024, segments=14,
                              axis="Z", location=(-0.115, 1.12, 0.830),
                              mat_name="wire_red", col=col, parent=parent))
    objs.append(make_cylinder("Battery_Terminal_Neg", radius=0.012, depth=0.024, segments=14,
                              axis="Z", location=(0.135, 1.12, 0.830),
                              mat_name="machined_steel", col=col, parent=parent))

    # Вакуумный усилитель тормозов + бачок ТЖ строго ВНУТРИ короба plenum (Y < 1.145, не режут перегородку!)
    objs.append(make_cylinder("Brake_Vacuum_Booster", radius=0.105, depth=0.082, segments=28,
                              axis="Y", location=(-0.345, 1.055, 0.700), bevel=0.014,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Brake_Master_Cylinder", radius=0.022, depth=0.135, segments=18,
                              axis="Y", location=(-0.345, 1.160, 0.700),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Brake_Fluid_Reservoir", size=(0.082, 0.085, 0.062),
                         location=(-0.345, 1.095, 0.752), bevel=0.010,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("Brake_Fluid_YellowCap", radius=0.022, depth=0.016, segments=18,
                              axis="Z", location=(-0.345, 1.095, 0.790), bevel=0.003,
                              mat_name="cap_yellow", col=col, parent=parent))

    # Герметичный чёрный короб ЭБУ двигателя (Bosch EDC15P+) у левой стойки
    objs.append(make_box("ECU_Waterproof_Box_EDC15", size=(0.21, 0.145, 0.115),
                         location=(-0.565, 1.075, 0.755), bevel=0.010,
                         mat_name="trim_black_matte", col=col, parent=parent))

    # Корпус салонного фильтра (справа в коробе plenum, X=+0.45)
    objs.append(make_box("Cabin_PollenFilter_Box", size=(0.28, 0.145, 0.095),
                         location=(0.455, 1.075, 0.735), bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=parent))

    return objs


def build_engine_bay(root_parent):
    """Собирает всё навесное оборудование 1.9 TDI AVF и компоненты подкапотного пространства."""
    col_ext = get_or_create_collection("06_Engine_19TDI_Externals")
    _build_covers_and_timing(col_ext, root_parent)
    _build_turbo_manifolds_intake_tandem(col_ext, root_parent)
    _build_cooling_intercooler_left_bay_plenum(col_ext, root_parent)
