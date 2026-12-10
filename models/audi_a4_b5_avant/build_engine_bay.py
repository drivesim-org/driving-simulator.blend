# -*- coding: utf-8 -*-
"""
Полное навесное оборудование продольного 1.9 TDI (AFN/AJM) и подкапотное пространство
Audi A4 B5 (8D, 1999 Facelift) Avant (PL45, WHEELBASE=2.617, Y_BLOCK_FRONT=1.885, Y_RADIATOR=2.045):
- Съёмная акустическая крышка двигателя Audi с 4 КОЛЬЦАМИ AUDI + 1.9 TDI (красная I!);
- Привод ГРМ (шестерни КВ/РВ/помпы, ролики, зубчатый ремень, съёмный кожух);
- Привод навесного (генератор, вискомуфта с 9 лопастями, насос ГУР, компрессор кондиционера, ремни);
- Правый борт: воздушный фильтр, ДМРВ, выпускной коллектор, турбокомпрессор Garrett VNT, впуск + EGR, стартер;
- Левый борт: маслостакан, оранжевый щуп, топливный фильтр, круглый бачок ОЖ G12, ABS Bosch, ГУР, омыватель, SMIC;
- Водоотводный короб (plenum): АКБ 80Ач, ВУТ + ГТЦ, короб ЭБУ, салонный фильтр;
- Передний пакет: радиатор, конденсор, электровентилятор, патрубки (чистая посадка строго за решёткой Audi!).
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
    objs = []
    zc = S.Z_CRANK
    z_head_top = zc + S.ENG_BLOCK_HEIGHT + 0.125
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR
    yf = S.Y_BLOCK_FRONT  # +1.885

    # 1. Клапанная крышка + пробка масла + сапун
    objs.append(make_box("Engine_ValveCover", size=(0.200, blk_len + 0.008, 0.040),
                         location=(0.0, y_mid, z_head_top + 0.015), bevel=0.011,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Engine_OilFiller_Cap", radius=0.027, depth=0.018, segments=22,
                              axis="Z", location=(-0.032, S.Y_CYLS[0] + 0.01, z_head_top + 0.044),
                              bevel=0.004, mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Engine_PCV_Breather", radius=0.023, depth=0.016, segments=20,
                              axis="Z", location=(0.035, S.Y_CYLS[3] - 0.01, z_head_top + 0.038),
                              mat_name="trim_black_matte", col=col, parent=parent))

    # 2. Декоративная акустическая крышка Audi 1.9 TDI (с 4 кольцами Audi + 1.9 TDI!)
    cov = make_box("Engine_Acoustic_Cover_19TDI", size=(0.330, 0.445, 0.026),
                   location=(-0.015, y_mid + 0.005, z_head_top + 0.036), bevel=0.011, bevel_segs=3,
                   mat_name="trim_black_matte", col=col, parent=parent)
    objs.append(cov)
    for sx_rib in [-0.142, 0.112]:
        objs.append(make_box(f"Engine_Cover_SideRib_{'L' if sx_rib<0 else 'R'}", size=(0.030, 0.395, 0.013),
                             location=(sx_rib, y_mid + 0.005, z_head_top + 0.046), bevel=0.005,
                             mat_name="interior_dash_top", col=col, parent=parent))
    badge = make_box("Engine_Cover_TDI_EmblemPlate", size=(0.215, 0.315, 0.005),
                     location=(-0.015, y_mid - 0.010, z_head_top + 0.051), bevel=0.002,
                     mat_name="engine_cover_tdi", col=col, parent=parent)
    assign_planar_uv(badge.data, axis="Z", flip_x=True, flip_y=True)
    objs.append(badge)
    objs.append(make_hollow_cylinder("Engine_Cover_OilNeckCollar", r_outer=0.036, r_inner=0.028,
                                     depth=0.012, segments=24, axis="Z",
                                     location=(-0.092, y_mid + 0.165, z_head_top + 0.051),
                                     mat_name="interior_dash_top", col=col, parent=parent))
    objs.append(make_cylinder("Engine_Cover_OilCapTop", radius=0.027, depth=0.015, segments=22,
                              axis="Z", location=(-0.092, y_mid + 0.165, z_head_top + 0.057), bevel=0.004,
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Engine_Cover_OilCapGrip", size=(0.044, 0.013, 0.008),
                         location=(-0.092, y_mid + 0.165, z_head_top + 0.066), bevel=0.002,
                         mat_name="interior_dash_top", col=col, parent=parent))
    for idx_n, (xn, yn) in enumerate([(-0.122, y_mid - 0.165), (0.092, y_mid - 0.165), (0.092, y_mid + 0.165)]):
        objs.append(make_cylinder(f"Engine_Cover_MountCap_{idx_n+1}", radius=0.012, depth=0.008, segments=14,
                                  axis="Z", location=(xn, yn, z_head_top + 0.051), bevel=0.002,
                                  mat_name="interior_dash_top", col=col, parent=parent))

    # 3. Привод ГРМ на переднем торце блока
    y_belt = yf + 0.024
    objs.append(make_helical_gear("Timing_Crank_Sprocket", teeth=22, pitch_radius=0.033, width=0.028,
                                  bore_radius=0.018, helix_deg=0.0, axis="Y",
                                  location=(0.0, y_belt, zc), mat_name="forged_steel",
                                  col=col, parent=parent, slices=1))
    z_cam = zc + S.ENG_BLOCK_HEIGHT + 0.113
    objs.append(make_helical_gear("Timing_Cam_Sprocket", teeth=44, pitch_radius=0.055, width=0.028,
                                  bore_radius=0.022, helix_deg=0.0, axis="Y",
                                  location=(0.018, y_belt, z_cam), mat_name="forged_steel",
                                  col=col, parent=parent, slices=1))
    for k in range(3):
        a = 2.0 * math.pi * k / 3.0
        objs.append(make_cylinder(f"Timing_Cam_AdjustBolt_{k+1}", radius=0.006, depth=0.012, segments=6,
                                  axis="Y", location=(0.018 + 0.034 * math.cos(a), y_belt + 0.017, z_cam + 0.034 * math.sin(a)),
                                  mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_helical_gear("Timing_WaterPump_Sprocket", teeth=20, pitch_radius=0.030, width=0.028,
                                  bore_radius=0.010, helix_deg=0.0, axis="Y",
                                  location=(-0.056, y_belt, zc + 0.120), mat_name="machined_steel",
                                  col=col, parent=parent, slices=1))
    objs.append(make_cylinder("Timing_Tensioner_Roller", radius=0.033, depth=0.030, segments=24,
                              axis="Y", location=(0.066, y_belt, zc + 0.188), bevel=0.003,
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Timing_Idler_Roller", radius=0.022, depth=0.030, segments=20,
                              axis="Y", location=(-0.052, y_belt, zc + 0.245), bevel=0.002,
                              mat_name="machined_steel", col=col, parent=parent))

    tb_pts = [
        ( 0.018, y_belt, z_cam + 0.057), ( 0.075, y_belt, z_cam + 0.008),
        ( 0.086, y_belt, zc + 0.188),    ( 0.036, y_belt, zc),
        ( 0.000, y_belt, zc - 0.035),    (-0.038, y_belt, zc + 0.008),
        (-0.082, y_belt, zc + 0.120),    (-0.070, y_belt, zc + 0.245),
        (-0.044, y_belt, z_cam + 0.018),
    ]
    objs.append(make_tube_along_points("Timing_Belt_Toothed", tb_pts, radius=0.013, segments=8,
                                       samples=48, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))
    objs.append(make_box("Timing_Belt_UpperCover", size=(0.194, 0.048, 0.215),
                         location=(0.010, y_belt + 0.012, zc + 0.285), bevel=0.014,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Timing_Belt_LowerCover", size=(0.182, 0.040, 0.210),
                         location=(0.005, y_belt + 0.010, zc + 0.082), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=parent))

    # 4. Навесное оборудование (генератор, ГУР, кондиционер, вискомуфта с 9 лопастями)
    y_acc = yf + 0.068  # +1.953
    objs.append(make_box("Engine_Left_AccessoryBracket", size=(0.142, 0.140, 0.235),
                         location=(-0.132, yf - 0.045, 0.420), bevel=0.010,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("AC_Compressor_MountBracket", size=(0.118, 0.135, 0.092),
                         location=(0.132, yf - 0.062, 0.335), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Accessory_Crank_DamperPulley", radius=0.072, depth=0.032, segments=28,
                              axis="Y", location=(0.0, y_acc, zc), bevel=0.004,
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Accessory_Crank_HubShaft", radius=0.022, depth=0.062, segments=18,
                              axis="Y", location=(0.0, yf + 0.040, zc),
                              mat_name="forged_steel", col=col, parent=parent))

    objs.append(make_cylinder("Alternator_Housing_Alu", radius=0.066, depth=0.140, segments=24,
                              axis="Y", location=(-0.192, yf - 0.035, 0.502), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Alternator_Copper_Windings", r_outer=0.060, r_inner=0.040,
                                     depth=0.052, segments=24, axis="Y",
                                     location=(-0.192, yf - 0.035, 0.502),
                                     mat_name="copper", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_RotorShaft", radius=0.011, depth=0.068, segments=14,
                              axis="Y", location=(-0.192, yf + 0.040, 0.502),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Alternator_Pulley", radius=0.027, depth=0.025, segments=20,
                              axis="Y", location=(-0.192, y_acc, 0.502), bevel=0.003,
                              mat_name="machined_steel", col=col, parent=parent))

    objs.append(make_cylinder("PowerSteering_Pump_Body", radius=0.046, depth=0.102, segments=20,
                              axis="Y", location=(-0.182, yf - 0.045, 0.328), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Shaft", radius=0.010, depth=0.076, segments=14,
                              axis="Y", location=(-0.182, yf + 0.036, 0.328),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_Pump_Pulley", radius=0.054, depth=0.018, segments=24,
                              axis="Y", location=(-0.182, y_acc, 0.328), bevel=0.003,
                              mat_name="chassis_black", col=col, parent=parent))

    objs.append(make_cylinder("AC_Compressor_Body", radius=0.060, depth=0.170, segments=22,
                              axis="Y", location=(0.192, yf - 0.062, 0.308), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_DriveShaft", radius=0.014, depth=0.068, segments=16,
                              axis="Y", location=(0.192, yf + 0.038, 0.308),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("AC_Compressor_ClutchPulley", radius=0.054, depth=0.026, segments=24,
                              axis="Y", location=(0.192, y_acc + 0.016, 0.308), bevel=0.003,
                              mat_name="forged_steel", col=col, parent=parent))

    z_fan = 0.492
    objs.append(make_cylinder("Viscous_Fan_DriveShaft", radius=0.018, depth=0.140, segments=18,
                              axis="Y", location=(-0.064, yf + 0.034, z_fan),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Pulley", radius=0.043, depth=0.022, segments=22,
                              axis="Y", location=(-0.064, y_acc, z_fan),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Viscous_Fan_Clutch", radius=0.056, depth=0.034, segments=24,
                              axis="Y", location=(-0.064, y_acc + 0.030, z_fan), bevel=0.005,
                              mat_name="cast_aluminum", col=col, parent=parent))
    for k in range(9):
        a = 2.0 * math.pi * k / 9.0
        bx = -0.064 + 0.112 * math.cos(a)
        bz = z_fan + 0.112 * math.sin(a)
        objs.append(make_box(f"Viscous_Fan_Blade_{k+1}", size=(0.110, 0.014, 0.032),
                             location=(bx, y_acc + 0.036, bz), rotation=(0.38, -a, 0.0),
                             bevel=0.003, mat_name="trim_black_matte", col=col, parent=parent))

    serp_pts = [
        (0.0, y_acc, zc - 0.070), (-0.182, y_acc, 0.328 - 0.053),
        (-0.236, y_acc, 0.332), (-0.218, y_acc, 0.502),
        (-0.192, y_acc, 0.532), (-0.064, y_acc, z_fan + 0.041),
        (0.062, y_acc, zc + 0.034),
    ]
    objs.append(make_tube_along_points("Serpentine_Belt_Main", serp_pts, radius=0.009, segments=8,
                                       samples=36, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))
    ac_pts = [
        (0.0, y_acc + 0.016, zc + 0.063), (0.200, y_acc + 0.016, 0.362),
        (0.242, y_acc + 0.016, 0.308), (0.192, y_acc + 0.016, 0.252),
        (0.0, y_acc + 0.016, zc - 0.063),
    ]
    objs.append(make_tube_along_points("Serpentine_Belt_AC", ac_pts, radius=0.007, segments=8,
                                       samples=24, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    return objs


def _build_turbo_manifolds_intake_tandem(col, parent):
    objs = []
    z_deck = S.Z_CRANK + S.ENG_BLOCK_HEIGHT
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)

    # 1. Выпускной коллектор
    objs.append(make_cylinder("Exhaust_Manifold_Collector", radius=0.031, depth=0.33, segments=18,
                              axis="Y", location=(0.172, y_mid, z_deck + 0.032), bevel=0.008,
                              mat_name="exhaust_cast_iron", col=col, parent=parent))
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_cylinder(f"Exhaust_Manifold_Runner_{idx+1}", radius=0.021, depth=0.082,
                                  segments=16, axis="X", location=(0.132, yc + 0.016, z_deck + 0.032),
                                  mat_name="exhaust_cast_iron", col=col, parent=parent))

    # 2. Турбокомпрессор Garrett VNT
    xt, yt, zt = 0.230, S.Y_BLOCK_REAR + 0.110, 0.510
    objs.append(make_cylinder("Turbo_Turbine_HotHousing", radius=0.066, depth=0.054, segments=26,
                              axis="Y", location=(xt, yt - 0.034, zt), bevel=0.014,
                              mat_name="exhaust_cast_iron", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_CHRA_Core", radius=0.033, depth=0.050, segments=20,
                              axis="Y", location=(xt, yt + 0.010, zt),
                              mat_name="forged_steel", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_Compressor_ColdHousing", radius=0.070, depth=0.050, segments=26,
                              axis="Y", location=(xt, yt + 0.052, zt), bevel=0.014,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_VNT_Actuator_Canister", radius=0.029, depth=0.046, segments=20,
                              axis="Z", location=(xt + 0.050, yt - 0.015, zt + 0.074), bevel=0.006,
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_cylinder("Turbo_VNT_Actuator_Rod", radius=0.004, depth=0.070, segments=10,
                              axis="Z", location=(xt + 0.040, yt - 0.025, zt + 0.032),
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_box("Turbo_Manifold_Flange", size=(0.080, 0.066, 0.070),
                         location=(0.200, yt - 0.020, zt + 0.050), bevel=0.006,
                         mat_name="exhaust_cast_iron", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Turbo_OilDrain_ReturnPipe",
        [(xt, yt + 0.010, zt - 0.030), (0.190, yt + 0.010, 0.405), (0.102, yt + 0.010, 0.312)],
        radius=0.009, segments=10, samples=12, mat_name="forged_steel", col=col, parent=parent
    ))
    objs.append(make_tube_along_points(
        "Turbo_OilFeed_Line",
        [(-0.152, y_mid - 0.02, 0.468), (-0.06, S.Y_BLOCK_REAR - 0.02, 0.545),
         (0.14, S.Y_BLOCK_REAR, 0.575), (xt, yt + 0.010, zt + 0.034)],
        radius=0.0055, segments=8, samples=16, mat_name="machined_steel", col=col, parent=parent
    ))

    # 3. Впускной коллектор + клапан EGR
    objs.append(make_cylinder("Intake_Manifold_Plenum", radius=0.033, depth=0.34, segments=20,
                              axis="Y", location=(0.172, y_mid, z_deck + 0.092), bevel=0.008,
                              mat_name="cast_aluminum", col=col, parent=parent))
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_cylinder(f"Intake_Manifold_Runner_{idx+1}", radius=0.021, depth=0.085,
                                  segments=16, axis="X", location=(0.132, yc - 0.016, z_deck + 0.088),
                                  mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("EGR_Valve_Body", radius=0.033, depth=0.085, segments=20,
                              axis="Y", location=(0.182, S.Y_BLOCK_FRONT - 0.015, z_deck + 0.100), bevel=0.005,
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("EGR_Vacuum_Diaphragm", radius=0.034, depth=0.032, segments=22,
                              axis="Z", location=(0.182, S.Y_BLOCK_FRONT - 0.015, z_deck + 0.136), bevel=0.006,
                              mat_name="machined_steel", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "EGR_Exhaust_Pipe",
        [(0.182, S.Y_CYLS[0], z_deck + 0.032), (0.206, S.Y_BLOCK_FRONT - 0.010, z_deck + 0.064),
         (0.182, S.Y_BLOCK_FRONT - 0.015, z_deck + 0.094)],
        radius=0.012, segments=10, samples=12, mat_name="exhaust_steel", col=col, parent=parent
    ))

    # 4. Корпус воздушного фильтра + ДМРВ + воздухозаборник
    objs.append(make_box("AirFilter_Box_Housing", size=(0.23, 0.32, 0.18),
                         location=(0.445, 1.59, 0.552), bevel=0.015,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("AirFilter_MountFoot_R", size=(0.10, 0.17, 0.065),
                         location=(0.465, 1.59, 0.460), bevel=0.006,
                         mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "AirIntake_FrontSnorkel",
        [(0.445, 1.72, 0.600), (0.425, 1.89, 0.640), (0.355, 2.02, 0.640)],
        radius=0.034, segments=14, samples=12, mat_name="trim_black_matte", col=col, parent=parent
    ))
    objs.append(make_cylinder("MAF_Sensor_Housing", radius=0.036, depth=0.105, segments=20,
                              axis="Y", location=(0.395, 1.430, 0.585),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Turbo_Intake_Hose",
        [(0.395, 1.39, 0.585), (0.345, 1.44, 0.550), (xt + 0.02, yt + 0.060, zt)],
        radius=0.028, segments=14, samples=14, mat_name="rubber_black", col=col, parent=parent
    ))

    # 5. Тандемный/вакуумный насос + стартер
    objs.append(make_cylinder("Tandem_Pump_Housing", radius=0.054, depth=0.064, segments=22,
                              axis="Y", location=(0.018, S.Y_BLOCK_REAR - 0.030, z_deck + 0.098),
                              bevel=0.008, mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Starter_Bellhousing_MountFlange", size=(0.092, 0.046, 0.092),
                         location=(0.150, S.Y_BLOCK_REAR - 0.008, 0.318), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("Starter_Motor_Body", radius=0.042, depth=0.21, segments=22,
                              axis="Y", location=(0.170, S.Y_BLOCK_REAR + 0.075, 0.308), bevel=0.006,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Starter_Solenoid", radius=0.025, depth=0.115, segments=18,
                              axis="Y", location=(0.190, S.Y_BLOCK_REAR + 0.055, 0.354), bevel=0.004,
                              mat_name="machined_steel", col=col, parent=parent))

    return objs


def _build_cooling_intercooler_left_bay_plenum(col, parent):
    objs = []
    yr = S.Y_RADIATOR  # +2.045
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)

    # 1. Передний пакет охлаждения (радиатор + конденсор + электровентилятор)
    objs.append(make_box("Radiator_Main_Core", size=(0.66, 0.034, 0.39),
                         location=(0.0, yr, 0.455), bevel=0.005,
                         mat_name="machined_aluminum", col=col, parent=parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Radiator_EndTank_{tag}", size=(0.052, 0.046, 0.40),
                             location=(side * 0.355, yr, 0.455), bevel=0.008,
                             mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("AC_Condenser_Core", size=(0.60, 0.020, 0.36),
                         location=(0.0, yr + 0.034, 0.450), bevel=0.003,
                         mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Aux_ElectricFan_Shroud", r_outer=0.140, r_inner=0.128,
                                     depth=0.036, segments=28, axis="Y",
                                     location=(0.180, yr - 0.032, 0.465),
                                     mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Aux_ElectricFan_Motor", radius=0.040, depth=0.040, segments=20,
                              axis="Y", location=(0.180, yr - 0.032, 0.465),
                              mat_name="chassis_black", col=col, parent=parent))

    objs.append(make_tube_along_points(
        "Coolant_Hose_Upper",
        [(-0.08, 1.80, 0.630), (-0.24, 1.90, 0.620), (-0.33, yr - 0.02, 0.600)],
        radius=0.020, segments=12, samples=14, mat_name="rubber_black", col=col, parent=parent
    ))
    objs.append(make_tube_along_points(
        "Coolant_Hose_Lower",
        [(-0.09, 1.78, 0.350), (-0.28, 1.90, 0.300), (-0.33, yr - 0.02, 0.290)],
        radius=0.020, segments=12, samples=14, mat_name="rubber_black", col=col, parent=parent
    ))

    # 2. Боковой интеркулер SMIC в левом углу бампера + магистрали наддува
    objs.append(make_box("Intercooler_SMIC_Core", size=(0.18, 0.080, 0.20),
                         location=(-0.545, 1.92, 0.345), rotation=(0.0, 0.0, 0.24), bevel=0.008,
                         mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_box("Intercooler_SMIC_MountBracket", size=(0.12, 0.052, 0.034),
                         location=(-0.475, 1.92, 0.420), bevel=0.004,
                         mat_name="chassis_black", col=col, parent=parent))
    for dz_ic, itag in [(-0.110, "Bot"), (0.110, "Top")]:
        objs.append(make_box(f"Intercooler_EndTank_{itag}", size=(0.175, 0.078, 0.042),
                             location=(-0.545, 1.92, 0.345 + dz_ic), rotation=(0.0, 0.0, 0.24),
                             bevel=0.010, mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Boost_Pipe_Turbo_To_SMIC",
        [(0.230, 1.64, 0.470), (0.30, 1.87, 0.275), (0.0, 2.00, 0.228), (-0.41, 1.98, 0.238), (-0.53, 1.91, 0.248)],
        radius=0.025, segments=12, samples=22, mat_name="chassis_black", col=col, parent=parent
    ))
    objs.append(make_tube_along_points(
        "Boost_Pipe_SMIC_To_EGR",
        [(-0.52, 1.88, 0.455), (-0.40, 1.73, 0.525), (-0.29, 1.37, 0.618), (0.04, 1.33, 0.635),
         (0.25, 1.52, 0.642), (0.19, 1.84, 0.648)],
        radius=0.024, segments=12, samples=26, mat_name="trim_black_matte", col=col, parent=parent
    ))

    # 3. Левый борт моторного отсека (маслостакан, щуп, топливный фильтр, бачок ОЖ G12, ABS, ГУР, омыватель)
    objs.append(make_box("OilFilter_Block_MountFlange", size=(0.072, 0.092, 0.082),
                         location=(-0.122, y_mid - 0.02, 0.455), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("OilFilter_Housing_And_Cooler", radius=0.044, depth=0.140, segments=22,
                              axis="Z", location=(-0.162, y_mid - 0.02, 0.465), rotation=(0.0, -0.22, 0.0),
                              bevel=0.008, mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_cylinder("OilFilter_Cap_Black", radius=0.042, depth=0.034, segments=20,
                              axis="Z", location=(-0.176, y_mid - 0.02, 0.540), rotation=(0.0, -0.22, 0.0),
                              bevel=0.005, mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Oil_Dipstick_Tube",
        [(-0.086, y_mid + 0.04, 0.355), (-0.116, y_mid + 0.04, 0.410),
         (-0.152, y_mid + 0.04, 0.565), (-0.172, y_mid + 0.04, 0.692)],
        radius=0.0055, segments=8, samples=12, mat_name="dipstick_orange", col=col, parent=parent
    ))
    objs.append(make_hollow_cylinder("Oil_Dipstick_HandleRing", r_outer=0.019, r_inner=0.011,
                                     depth=0.008, segments=18, axis="Y",
                                     location=(-0.175, y_mid + 0.04, 0.710),
                                     mat_name="dipstick_orange", col=col, parent=parent))

    objs.append(make_cylinder("Diesel_FuelFilter_Canister", radius=0.042, depth=0.150, segments=24,
                              axis="Z", location=(-0.270, 1.48, 0.570), bevel=0.006,
                              mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_box("Diesel_FuelFilter_Bracket", size=(0.052, 0.37, 0.036),
                         location=(-0.270, 1.295, 0.570), bevel=0.005,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "FuelFilter_To_Tandem_Hose",
        [(-0.270, 1.48, 0.642), (-0.16, 1.43, 0.682), (0.01, S.Y_BLOCK_REAR - 0.03, 0.675)],
        radius=0.006, segments=8, samples=12, mat_name="rubber_black", col=col, parent=parent
    ))

    # Круглый бачок ОЖ с розовым антифризом G12 и синей крышкой
    bm_sp = bmesh.new()
    bmesh.ops.create_uvsphere(bm_sp, u_segments=26, v_segments=16, radius=0.084)
    objs.append(create_mesh_object("Coolant_ExpansionTank_Ball", bm_sp, mat_name="tank_translucent",
                                   col=col, parent=parent, smooth=True, location=(-0.388, 1.33, 0.658)))
    objs.append(make_box("Coolant_Tank_WallBracket", size=(0.062, 0.23, 0.030),
                         location=(-0.388, 1.218, 0.658), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Coolant_Tank_BottomSupplyHose",
        [(-0.388, 1.33, 0.576), (-0.35, 1.43, 0.472), (-0.18, 1.60, 0.432), (-0.095, 1.76, 0.385)],
        radius=0.011, segments=10, samples=14, mat_name="rubber_black", col=col, parent=parent
    ))
    objs.append(make_hollow_cylinder("Coolant_Tank_WeldSeam", r_outer=0.090, r_inner=0.080, depth=0.008,
                                     segments=28, axis="Z", location=(-0.388, 1.33, 0.658),
                                     mat_name="tank_translucent", col=col, parent=parent))
    bm_g12 = bmesh.new()
    bmesh.ops.create_uvsphere(bm_g12, u_segments=20, v_segments=12, radius=0.074)
    bmesh.ops.scale(bm_g12, vec=(1.0, 1.0, 0.65), verts=bm_g12.verts)
    objs.append(create_mesh_object("Coolant_G12_PinkLiquid", bm_g12, mat_name="coolant_g12",
                                   col=col, parent=parent, smooth=True, location=(-0.388, 1.33, 0.638)))
    objs.append(make_cylinder("Coolant_Tank_BlueCap", radius=0.031, depth=0.022, segments=22,
                              axis="Z", location=(-0.388, 1.33, 0.744), bevel=0.005,
                              mat_name="cap_blue", col=col, parent=parent))
    objs.append(make_box("Coolant_Tank_SensorG32", size=(0.024, 0.032, 0.022),
                         location=(-0.328, 1.39, 0.696), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Coolant_Return_SmallHose",
        [(-0.358, 1.40, 0.688), (-0.425, 1.56, 0.638), (-0.415, 1.80, 0.622), (-0.335, yr - 0.02, 0.618)],
        radius=0.0062, segments=8, samples=16, mat_name="rubber_black", col=col, parent=parent
    ))

    # Гидроблок ABS Bosch 5.3 + трубки
    objs.append(make_box("ABS_ESP_MountBracket", size=(0.082, 0.108, 0.086),
                         location=(-0.475, 1.52, 0.465), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("ABS_ESP_HydraulicBlock", size=(0.092, 0.112, 0.094),
                         location=(-0.495, 1.52, 0.532), bevel=0.008,
                         mat_name="machined_aluminum", col=col, parent=parent))
    objs.append(make_box("ABS_ESP_ECU_Module", size=(0.036, 0.106, 0.092),
                         location=(-0.432, 1.52, 0.532), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    for k in range(2):
        objs.append(make_tube_along_points(
            f"ABS_BrakePipe_MC_{k+1}",
            [(-0.490 - k * 0.014, 1.49, 0.578), (-0.490 - k * 0.014, 1.45, 0.584),
             (-0.475 - k * 0.010, 1.28, 0.564), (-0.382, 1.17, 0.626 + k * 0.016),
             (-0.338, 1.12, 0.680 + k * 0.010)],
            radius=0.0032, segments=6, samples=18, mat_name="copper", col=col, parent=parent
        ))
    for k in range(4):
        objs.append(make_tube_along_points(
            f"ABS_BrakePipe_Wheel_{k+1}",
            [(-0.495, 1.505 + k * 0.012, 0.578), (-0.515, 1.505 + k * 0.012, 0.588),
             (-0.525, 1.420 + k * 0.008, 0.522), (-0.495 + k * 0.010, 1.200, 0.445),
             (-0.410 + k * 0.015, 1.000, 0.312)],
            radius=0.0030, segments=6, samples=16, mat_name="copper", col=col, parent=parent
        ))

    # Бачок ГУР + бачок омывателя
    objs.append(make_box("PowerSteering_Reservoir_Bracket", size=(0.082, 0.072, 0.062),
                         location=(-0.500, 1.74, 0.460), bevel=0.005,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("PowerSteering_Reservoir", size=(0.092, 0.112, 0.130),
                         location=(-0.522, 1.74, 0.542), bevel=0.015,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("PowerSteering_GreenCap", radius=0.025, depth=0.020, segments=20,
                              axis="Z", location=(-0.522, 1.74, 0.614), bevel=0.004,
                              mat_name="cap_green", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "PowerSteering_SupplyHose",
        [(-0.522, 1.76, 0.478), (-0.41, 1.80, 0.388), (-0.20, 1.83, 0.332)],
        radius=0.009, segments=8, samples=12, mat_name="rubber_black", col=col, parent=parent
    ))
    objs.append(make_box("Washer_Fluid_LowerTank", size=(0.105, 0.160, 0.150),
                         location=(-0.585, 1.59, 0.498), bevel=0.018,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("Washer_Fluid_FillerNeck", radius=0.025, depth=0.140, segments=18,
                              axis="Z", location=(-0.580, 1.59, 0.600),
                              mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("Washer_Fluid_BlueCap", radius=0.028, depth=0.015, segments=20,
                              axis="Z", location=(-0.580, 1.59, 0.675), bevel=0.003,
                              mat_name="cap_blue", col=col, parent=parent))

    for ch_loc in [(-0.10, 1.81, 0.628), (-0.32, yr - 0.03, 0.602)]:
        objs.append(make_hollow_cylinder("Coolant_Hose_Clamp", r_outer=0.023, r_inner=0.019, depth=0.012,
                                         segments=18, axis="X", location=ch_loc,
                                         mat_name="chrome", col=col, parent=parent))
    y_pl_mid = 0.5 * (S.Y_FIREWALL + S.Y_PLENUM_WALL)
    objs.append(make_tube_along_points(
        "Battery_Positive_RedCable",
        [(-0.115, y_pl_mid + 0.04, 0.798), (-0.115, y_pl_mid + 0.055, 0.700),
         (-0.10, 1.19, 0.600), (0.14, S.Y_BLOCK_REAR, 0.358)],
        radius=0.0065, segments=8, samples=16, mat_name="wire_red", col=col, parent=parent
    ))

    # 4. Водоотводный короб (PLENUM CHAMBER): АКБ 80Ач, ВУТ+ГТЦ, короб ЭБУ, салонный фильтр
    objs.append(make_box("Battery_12V_80Ah", size=(0.310, 0.172, 0.180),
                         location=(0.01, y_pl_mid, 0.708), bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Battery_Terminal_Pos", radius=0.012, depth=0.022, segments=14,
                              axis="Z", location=(-0.115, y_pl_mid + 0.04, 0.808),
                              mat_name="wire_red", col=col, parent=parent))
    objs.append(make_cylinder("Battery_Terminal_Neg", radius=0.012, depth=0.022, segments=14,
                              axis="Z", location=(0.135, y_pl_mid + 0.04, 0.808),
                              mat_name="machined_steel", col=col, parent=parent))

    objs.append(make_cylinder("Brake_Vacuum_Booster", radius=0.102, depth=0.080, segments=28,
                              axis="Y", location=(-0.338, y_pl_mid - 0.022, 0.684), bevel=0.014,
                              mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_cylinder("Brake_Master_Cylinder", radius=0.021, depth=0.130, segments=18,
                              axis="Y", location=(-0.338, S.Y_PLENUM_WALL + 0.005, 0.684),
                              mat_name="cast_aluminum", col=col, parent=parent))
    objs.append(make_box("Brake_Fluid_Reservoir", size=(0.080, 0.082, 0.060),
                         location=(-0.338, y_pl_mid + 0.018, 0.735), bevel=0.010,
                         mat_name="tank_translucent", col=col, parent=parent))
    objs.append(make_cylinder("Brake_Fluid_YellowCap", radius=0.021, depth=0.015, segments=18,
                              axis="Z", location=(-0.338, y_pl_mid + 0.018, 0.772), bevel=0.003,
                              mat_name="cap_yellow", col=col, parent=parent))

    objs.append(make_box("ECU_Waterproof_Box_EDC15", size=(0.205, 0.142, 0.110),
                         location=(-0.555, y_pl_mid, 0.736), bevel=0.010,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Cabin_PollenFilter_Box", size=(0.270, 0.142, 0.090),
                         location=(0.445, y_pl_mid, 0.718), bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=parent))

    return objs


def build_engine_bay(root_parent):
    """Собирает всё навесное 1.9 TDI (AFN/AJM) и компоненты подкапотного пространства Audi A4 B5."""
    col_ext = get_or_create_collection("06_Engine_19TDI_Externals")
    _build_covers_and_timing(col_ext, root_parent)
    _build_turbo_manifolds_intake_tandem(col_ext, root_parent)
    _build_cooling_intercooler_left_bay_plenum(col_ext, root_parent)
