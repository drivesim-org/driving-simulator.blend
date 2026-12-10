# -*- coding: utf-8 -*-
"""
Продольный 4-цилиндровый промышленный дизель 2.2D (`Ø86 × 94 мм`) и всё подкапотное
навесное оборудование под откидным капотом-сиденьем (`14_engine_bay.jpg` + `15_engine_cutaway.jpg`)
для вилочного погрузчика 2.5 т (`generic_forklift`, DS-FL25):
- полный учебный разрез дизеля: чугунный блок (разделён на левую/правую стенки!),
  4 мокрые гильзы, 4 алюминиевых поршня с 3 кольцами, 4 шатуна, 5-опорный коленвал (engine_crank_deg),
  маховик с венцом спереди (к гидронасосу), шестерни ГРМ сзади, распредвал, толкатели, 8 клапанов
  с пружинами, коромысла, рядный 4-плунжерный ТНВД с 4 трубками ВД к форсункам и крышка ГБЦ 2.2D!
- подкапотное навесное: задний радиатор охлаждения с диффузором и вентилятором, АКБ 12V с клеммами
  и проводами, воздушный фильтр-циклон, генератор с ремнём, стартер, фильтры, бачок ОЖ и выхлоп к глушителю!
"""

import math
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty,
    make_box, make_beam, make_rod, make_cylinder, make_hollow_cylinder,
    make_coil_spring, make_helical_gear, make_tube_along_points, make_uv_plate,
)


def build_engine_22d(root):
    """Строит 4-цил. промышленный дизель 2.2D и всё навесное под откидным капотом-сиденьем."""
    col_eng = get_or_create_collection("06_Engine_22D_Diesel")
    col_bay = get_or_create_collection("05_Engine_Bay_Aux")

    # Корень двигателя в центре блока под капотом-сиденьем
    eng_root = make_empty("Engine_22D_Root", location=(0.0, S.Y_ENG_CENTER, S.Z_CRANK_AXIS),
                          col=col_eng, parent=root, size=0.11)
    crank_piv = make_empty("Engine_Crankshaft_Pivot", location=(0.0, 0.0, 0.0),
                           col=col_eng, parent=eng_root, size=0.09)

    y_cyls = [yc - S.Y_ENG_CENTER for yc in S.Y_CYL_LIST]  # [+0.165, +0.055, -0.055, -0.165]
    r_crank = S.CYL_STROKE * 0.5                           # 0.047 м
    rod_len = 0.145                                        # компактный шатун 2.2D
    r_piston = S.CYL_BORE * 0.5                            # 0.043 м (Ø86 мм)

    # =========================================================================
    # 1. КОЛЕНВАЛ 2.2D (5 коренных + 4 шатунных, маховик СПЕРЕДИ к гидронасосу!)
    # =========================================================================
    make_cylinder("Crank_MainShaft", radius=0.030, depth=0.52, segments=22, axis="Y",
                  location=(0.0, 0.0, 0.0), mat_name="machined_steel", col=col_eng, parent=crank_piv)
    for i, ym in enumerate((+0.22, +0.11, 0.0, -0.11, -0.22)):
        make_cylinder(f"Crank_MainJournal_{i+1}", radius=0.038, depth=0.026, segments=20, axis="Y",
                      location=(0.0, ym, 0.0), mat_name="machined_steel", col=col_eng, parent=crank_piv)
        make_box(f"Engine_MainCap_{i+1}", size=(0.115, 0.028, 0.082),
                 location=(0.0, ym, -0.038), bevel=0.004,
                 mat_name="cast_iron_block", col=col_eng, parent=eng_root)

    phases_deg = [30.0, 210.0, 210.0, 30.0]
    for ci, (yc, ph_deg) in enumerate(zip(y_cyls, phases_deg)):
        ang = math.radians(ph_deg)
        px = r_crank * math.sin(ang)
        pz = r_crank * math.cos(ang)
        make_cylinder(f"Crank_Pin_{ci+1}", radius=0.026, depth=0.044, segments=18, axis="Y",
                      location=(px, yc, pz), mat_name="machined_steel", col=col_eng, parent=crank_piv)
        for dy_w, wtag in ((-0.032, "R"), (+0.032, "F")):
            make_box(f"Crank_Web_{ci+1}_{wtag}", size=(0.084, 0.016, 0.140),
                     location=(-px * 0.22, yc + dy_w, -pz * 0.22),
                     rotation=(0.0, ang, 0.0), bevel=0.007,
                     mat_name="forged_steel", col=col_eng, parent=crank_piv)

    # Маховик СПЕРЕДИ (Y_local = +0.265 -> мир -0.315, стыкуется с колоколом гидронасоса!)
    make_cylinder("Engine_Flywheel_260mm", radius=0.132, depth=0.034, segments=32, axis="Y",
                  location=(0.0, +0.265, 0.0), bevel=0.005, mat_name="forged_steel", col=col_eng, parent=crank_piv)
    make_helical_gear("Engine_Flywheel_RingGear", teeth=48, pitch_radius=0.135, width=0.014, bore_radius=0.122,
                      helix_deg=0.0, axis="Y", location=(0.0, +0.260, 0.0),
                      mat_name="machined_steel", col=col_eng, parent=crank_piv)

    # Шестерня ГРМ и шкив вентилятора СЗАДИ (Y_local = -0.25 .. -0.30, смотрит к радиатору!)
    make_helical_gear("Crank_TimingGear", teeth=22, pitch_radius=0.042, width=0.020, bore_radius=0.024,
                      helix_deg=16.0, axis="Y", location=(0.0, -0.250, 0.0),
                      mat_name="machined_steel", col=col_eng, parent=crank_piv)
    make_cylinder("Crank_RearPulley", radius=0.068, depth=0.036, segments=24, axis="Y",
                  location=(0.0, -0.295, 0.0), bevel=0.004, mat_name="forged_steel", col=col_eng, parent=crank_piv)

    # =========================================================================
    # 2. РАСПРЕДВАЛ, ШЕСТЕРНИ ГРМ, 4 ПОРШНЯ, ШАТУНЫ, ГИЛЬЗЫ И КЛАПАНЫ
    # =========================================================================
    make_cylinder("Engine_Camshaft", radius=0.016, depth=0.50, segments=16, axis="Y",
                  location=(+0.078, -0.01, +0.088), mat_name="machined_steel", col=col_eng, parent=eng_root)
    make_helical_gear("TimingGear_Idler", teeth=28, pitch_radius=0.054, width=0.018, bore_radius=0.016,
                      helix_deg=-16.0, axis="Y", location=(+0.036, -0.250, +0.088),
                      mat_name="hydraulic_bronze", col=col_eng, parent=eng_root)
    make_helical_gear("TimingGear_Camshaft", teeth=38, pitch_radius=0.068, width=0.018, bore_radius=0.016,
                      helix_deg=16.0, axis="Y", location=(+0.078, -0.250, +0.088),
                      mat_name="machined_steel", col=col_eng, parent=eng_root)
    make_helical_gear("TimingGear_InjectionPump", teeth=34, pitch_radius=0.062, width=0.018, bore_radius=0.014,
                      helix_deg=16.0, axis="Y", location=(-0.088, -0.250, +0.102),
                      mat_name="machined_steel", col=col_eng, parent=eng_root)

    for ci, (yc, ph_deg) in enumerate(zip(y_cyls, phases_deg)):
        ang = math.radians(ph_deg)
        pin_pos = Vector((r_crank * math.sin(ang), yc, r_crank * math.cos(ang)))
        pz_piston = pin_pos.z + math.sqrt(max(0.005, rod_len * rod_len - pin_pos.x * pin_pos.x))
        piston_pos = Vector((0.0, yc, pz_piston))
        rod_vec = piston_pos - pin_pos
        rod_mid = 0.5 * (piston_pos + pin_pos)
        rod_rot_y = math.atan2(rod_vec.x, rod_vec.z)

        # Мокрая чугунная гильза (скрывается на 15_engine_cutaway.jpg!)
        make_hollow_cylinder(f"Cyl{ci+1}_Liner", r_outer=r_piston + 0.008, r_inner=r_piston + 0.0015,
                             depth=0.175, segments=24, axis="Z",
                             location=(0.0, yc, +0.175), mat_name="cast_iron_block", col=col_eng, parent=eng_root)

        # Поршень Ø86 мм с 3 кольцами и пальцем
        make_cylinder(f"Cyl{ci+1}_Piston", radius=r_piston - 0.001, depth=0.076, segments=24, axis="Z",
                      location=piston_pos, bevel=0.003, mat_name="machined_aluminum", col=col_eng, parent=eng_root)
        for rk, dz_r in enumerate((0.027, 0.018, 0.009)):
            make_hollow_cylinder(f"Cyl{ci+1}_Ring{rk+1}", r_outer=r_piston + 0.0004, r_inner=r_piston - 0.003,
                                 depth=0.003, segments=22, axis="Z",
                                 location=piston_pos + Vector((0.0, 0.0, dz_r)),
                                 mat_name="forged_steel", col=col_eng, parent=eng_root)
        make_cylinder(f"Cyl{ci+1}_WristPin", radius=0.013, depth=0.072, segments=14, axis="Y",
                      location=piston_pos + Vector((0.0, 0.0, -0.008)),
                      mat_name="machined_steel", col=col_eng, parent=eng_root)

        # Шатун + нижняя головка
        make_box(f"Cyl{ci+1}_ConRod", size=(0.022, 0.018, rod_vec.length),
                 location=rod_mid, rotation=(0.0, rod_rot_y, 0.0), bevel=0.003,
                 mat_name="forged_steel", col=col_eng, parent=eng_root)
        make_cylinder(f"Cyl{ci+1}_BigEnd", radius=0.036, depth=0.028, segments=16, axis="Y",
                      location=pin_pos, mat_name="forged_steel", col=col_eng, parent=eng_root)

        # Кулачки, штанги, 2 клапана с пружинами, коромысла и форсунка
        for vi, dy_v in enumerate((-0.022, +0.022)):
            yv = yc + dy_v
            make_cylinder(f"Cyl{ci+1}_CamLobe_{vi+1}", radius=0.024, depth=0.012, segments=14, axis="Y",
                          location=(+0.078, yv, +0.094), mat_name="forged_steel", col=col_eng, parent=eng_root)
            make_rod(f"Cyl{ci+1}_Pushrod_{vi+1}", (+0.078, yv, +0.105), (+0.068, yv, +0.348),
                     radius=0.0045, segments=8, mat_name="machined_steel", col=col_eng, parent=eng_root)
            make_cylinder(f"Cyl{ci+1}_ValveStem_{vi+1}", radius=0.0045, depth=0.085, segments=10, axis="Z",
                          location=(0.0, yv, +0.308), mat_name="machined_steel", col=col_eng, parent=eng_root)
            make_cylinder(f"Cyl{ci+1}_ValveHead_{vi+1}", radius=0.017, depth=0.006, segments=14, axis="Z",
                          location=(0.0, yv, +0.268), mat_name="forged_steel", col=col_eng, parent=eng_root)
            make_coil_spring(f"Cyl{ci+1}_ValveSpring_{vi+1}", radius=0.012, wire_radius=0.0024, height=0.044,
                             turns=5.0, segs_per_turn=12, wire_segs=8,
                             location=(0.0, yv, +0.328), mat_name="forged_steel", col=col_eng, parent=eng_root)
            make_box(f"Cyl{ci+1}_RockerArm_{vi+1}", size=(0.084, 0.012, 0.015),
                     location=(+0.032, yv, +0.354), bevel=0.002,
                     mat_name="cast_aluminum", col=col_eng, parent=eng_root)

        make_rod(f"Cyl{ci+1}_Injector", (-0.012, yc, +0.270), (-0.088, yc, +0.332),
                 radius=0.009, segments=10, mat_name="machined_steel", col=col_eng, parent=eng_root)

    make_cylinder("Engine_RockerShaft", radius=0.009, depth=0.45, segments=14, axis="Y",
                  location=(+0.032, 0.0, +0.354), mat_name="machined_steel", col=col_eng, parent=eng_root)

    # =========================================================================
    # 3. РЯДНЫЙ 4-ПЛУНЖЕРНЫЙ ТНВД (СЛЕВА НА БЛОКЕ) + 4 СТАЛЬНЫЕ ТРУБКИ ВД!
    # =========================================================================
    make_box("Diesel_InjectionPump_Body", size=(0.088, 0.22, 0.115),
             location=(-0.145, -0.05, +0.105), bevel=0.009,
             mat_name="cast_aluminum", col=col_eng, parent=eng_root)
    make_box("Diesel_InjectionPump_Governor", size=(0.095, 0.095, 0.128),
             location=(-0.148, +0.095, +0.110), bevel=0.009,
             mat_name="cast_aluminum", col=col_eng, parent=eng_root)
    make_cylinder("Diesel_PumpDriveShaft", radius=0.020, depth=0.10, segments=14, axis="Y",
                  location=(-0.115, -0.20, +0.102), mat_name="machined_steel", col=col_eng, parent=eng_root)
    for ci, yc in enumerate(y_cyls):
        y_port = +0.045 - ci * 0.048
        make_cylinder(f"Diesel_DeliveryValve_{ci+1}", radius=0.009, depth=0.034, segments=10, axis="Z",
                      location=(-0.145, y_port, +0.175), mat_name="hydraulic_bronze", col=col_eng, parent=eng_root)
        pts_hp = [
            (-0.145, y_port, +0.190),
            (-0.162, y_port, +0.280),
            (-0.140, yc, +0.325),
            (-0.088, yc, +0.332),
        ]
        make_tube_along_points(f"Diesel_HighPressPipe_{ci+1}", pts_hp, radius=0.0038, segments=8, samples=16,
                               mat_name="machined_steel", col=col_eng, parent=eng_root)

    # =========================================================================
    # 4. ЧУГУННЫЙ БЛОК ЦИЛИНДРОВ, ПОДДОН, ГБЦ И КРЫШКА (разделены для cutaway!)
    # =========================================================================
    make_box("Engine_Block_LeftWall", size=(0.048, 0.50, 0.265),
             location=(-0.092, 0.0, +0.135), bevel=0.008,
             mat_name="cast_iron_block", col=col_eng, parent=eng_root)
    make_box("Engine_Block_RightWall", size=(0.056, 0.50, 0.265),
             location=(+0.098, 0.0, +0.135), bevel=0.008,
             mat_name="cast_iron_block", col=col_eng, parent=eng_root)
    make_box("Engine_Block_FrontPlate", size=(0.265, 0.042, 0.275),
             location=(0.0, +0.240, +0.105), bevel=0.008,
             mat_name="cast_iron_block", col=col_eng, parent=eng_root)
    make_box("Engine_Block_RearTimingCover", size=(0.265, 0.045, 0.275),
             location=(0.0, -0.260, +0.105), bevel=0.009,
             mat_name="cast_aluminum", col=col_eng, parent=eng_root)
    make_box("Engine_OilSump", size=(0.255, 0.50, 0.135),
             location=(0.0, 0.0, -0.105), bevel=0.014,
             mat_name="chassis_cast_iron", col=col_eng, parent=eng_root)

    # 2 силовых кронштейна-подушки крепления двигателя к лонжеронам рамы (X = ±0.34 -> 0 floating!)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_beam(f"Engine_ChassisMount_{side}",
                  (sgn * 0.11, -0.04, -0.05), (sgn * 0.34, -0.04, -0.13),
                  width=0.085, height=0.065, bevel=0.006,
                  mat_name="chassis_cast_iron", col=col_eng, parent=eng_root)

    make_box("Engine_CylinderHead_Main", size=(0.205, 0.49, 0.078),
             location=(+0.005, 0.0, +0.302), bevel=0.008,
             mat_name="cast_iron_block", col=col_eng, parent=eng_root)
    make_box("Engine_ValveCover", size=(0.188, 0.46, 0.072),
             location=(+0.005, 0.0, +0.376), bevel=0.014,
             mat_name="cast_aluminum", col=col_eng, parent=eng_root)
    make_uv_plate("Engine_ValveCover_Plaque", width=0.35, height=0.140, thickness=0.006,
                  facing="+Z", location=(+0.005, -0.025, +0.413), rotation=(0.0, 0.0, math.radians(-90.0)),
                  mat_name="diesel_valve_cover", col=col_eng, parent=eng_root)
    make_cylinder("Engine_OilFillerCap", radius=0.020, depth=0.026, segments=16, axis="Z",
                  location=(+0.005, +0.190, +0.425), bevel=0.004,
                  mat_name="safety_yellow", col=col_eng, parent=eng_root)

    # =========================================================================
    # 5. ПОДКАПОТНОЕ НАВЕСНОЕ ОБОРУДОВАНИЕ (`05_Engine_Bay_Aux` для 14_engine_bay.jpg!)
    # =========================================================================
    # Впускной коллектор слева и выпускной чугунный коллектор справа (+ выхлоп к глушителю!)
    make_cylinder("Bay_IntakeManifold", radius=0.032, depth=0.42, segments=16, axis="Y",
                  location=(-0.135, S.Y_ENG_CENTER, S.Z_CRANK_AXIS + 0.315), bevel=0.005,
                  mat_name="cast_aluminum", col=col_bay, parent=root)
    make_cylinder("Bay_ExhaustManifold", radius=0.032, depth=0.42, segments=16, axis="Y",
                  location=(+0.145, S.Y_ENG_CENTER, S.Z_CRANK_AXIS + 0.305), bevel=0.005,
                  mat_name="exhaust_cast_iron", col=col_bay, parent=root)
    for yc in S.Y_CYL_LIST:
        make_cylinder(f"Bay_IntRunner_{yc:.2f}", radius=0.018, depth=0.07, segments=10, axis="X",
                      location=(-0.105, yc, S.Z_CRANK_AXIS + 0.312), mat_name="cast_aluminum", col=col_bay, parent=root)
        make_cylinder(f"Bay_ExhRunner_{yc:.2f}", radius=0.018, depth=0.07, segments=10, axis="X",
                      location=(+0.115, yc, S.Z_CRANK_AXIS + 0.305), mat_name="exhaust_cast_iron", col=col_bay, parent=root)

    # Приёмная выхлопная труба от выпускного коллектора назад прямо в банку глушителя (+0.12, -1.24, 0.46)!
    pts_downpipe = [
        (+0.145, S.Y_ENG_CENTER - 0.19, S.Z_CRANK_AXIS + 0.305),
        (+0.165, -0.92, 0.62),
        (+0.155, -1.10, 0.50),
        (+0.120, -1.24, 0.46),
    ]
    make_tube_along_points("Bay_Exhaust_To_Muffler", pts_downpipe, radius=0.023, segments=14, samples=18,
                           mat_name="exhaust_matte_black", col=col_bay, parent=root)

    # ВОЗДУШНЫЙ ФИЛЬТР-ЦИКЛОН (слева в моторном отсеке, прекрасно виден под открытым капотом!)
    make_cylinder("Bay_AirFilter_Housing", radius=0.082, depth=0.28, segments=22, axis="Y",
                  location=(-0.255, -0.70, 0.72), bevel=0.010,
                  mat_name="trim_black_matte", col=col_bay, parent=root)
    make_cylinder("Bay_AirFilter_EndCap", radius=0.086, depth=0.045, segments=22, axis="Y",
                  location=(-0.255, -0.84, 0.72), bevel=0.008,
                  mat_name="safety_yellow", col=col_bay, parent=root)
    make_beam("Bay_AirFilter_Bracket", (-0.255, -0.70, 0.64), (-0.34, -0.70, 0.56),
              width=0.045, height=0.025, mat_name="chassis_dark_steel", col=col_bay, parent=root)
    pts_air_duct = [
        (-0.255, -0.56, 0.72),
        (-0.235, -0.44, 0.76),
        (-0.135, -0.42, 0.745),
    ]
    make_tube_along_points("Bay_AirFilter_IntakeHose", pts_air_duct, radius=0.028, segments=14, samples=16,
                           mat_name="rubber_black", col=col_bay, parent=root)

    # ЗАДНИЙ РАДИАТОР ОХЛАЖДЕНИЯ С ВЕНТИЛЯТОРОМ И ДИФФУЗОРОМ (Y = -1.04, прямо в корме отсека!)
    make_box("Bay_Radiator_Core", size=(0.50, 0.068, 0.44),
             location=(0.0, S.Y_RADIATOR, 0.58), bevel=0.006,
             mat_name="radiator_fins", col=col_bay, parent=root, box_uv_scale=2.0)
    make_box("Bay_Radiator_TopTank", size=(0.53, 0.092, 0.062),
             location=(0.0, S.Y_RADIATOR, 0.815), bevel=0.010,
             mat_name="trim_black_matte", col=col_bay, parent=root)
    make_box("Bay_Radiator_BotTank", size=(0.53, 0.092, 0.056),
             location=(0.0, S.Y_RADIATOR, 0.345), bevel=0.010,
             mat_name="trim_black_matte", col=col_bay, parent=root)
    make_cylinder("Bay_Radiator_Cap", radius=0.026, depth=0.024, segments=16, axis="Z",
                  location=(+0.14, S.Y_RADIATOR, 0.855), bevel=0.004,
                  mat_name="chrome", col=col_bay, parent=root)
    # Опоры радиатора к раме (0 floating!)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Bay_Radiator_Mount_{side}", size=(0.055, 0.085, 0.14),
                 location=(sgn * 0.26, S.Y_RADIATOR, 0.28), bevel=0.004,
                 mat_name="chassis_dark_steel", col=col_bay, parent=root)
    # Кожух вентилятора и 6-лопастный вентилятор на задней оси двигателя!
    make_hollow_cylinder("Bay_FanShroud", r_outer=0.205, r_inner=0.188, depth=0.095, segments=26,
                         axis="Y", location=(0.0, -0.96, 0.54),
                         mat_name="trim_black_matte", col=col_bay, parent=root)
    make_cylinder("Bay_FanHub", radius=0.044, depth=0.052, segments=18, axis="Y",
                  location=(0.0, -0.92, 0.54), mat_name="forged_steel", col=col_bay, parent=root)
    make_rod("Bay_FanDriveShaft", (0.0, -0.875, 0.54), (0.0, -0.93, 0.54),
             radius=0.016, segments=12, mat_name="machined_steel", col=col_bay, parent=root)
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0
        bx = 0.105 * math.cos(ang)
        bz = 0.105 * math.sin(ang)
        make_box(f"Bay_FanBlade_{k+1}", size=(0.145, 0.012, 0.052),
                 location=(bx, -0.92, 0.54 + bz),
                 rotation=(math.radians(24.0), -ang, 0.0), bevel=0.002,
                 mat_name="safety_yellow", col=col_bay, parent=root)
    # Резиновые патрубки радиатора (верхний и нижний к двигателю)
    make_tube_along_points(
        "Bay_CoolantHose_Top",
        [(-0.08, S.Y_RADIATOR + 0.03, 0.78), (-0.06, -0.92, 0.79), (0.0, -0.80, 0.74)],
        radius=0.022, segments=12, samples=14, mat_name="rubber_black", col=col_bay, parent=root
    )
    make_tube_along_points(
        "Bay_CoolantHose_Bot",
        [(+0.12, S.Y_RADIATOR + 0.03, 0.37), (+0.11, -0.90, 0.39), (+0.08, -0.80, 0.44)],
        radius=0.022, segments=12, samples=14, mat_name="rubber_black", col=col_bay, parent=root
    )

    # ПРОМЫШЛЕННЫЙ АККУМУЛЯТОР 12V 80Ah (справа в моторном отсеке, отлично виден на 14_engine_bay.jpg!)
    bx_bat, by_bat, bz_bat = +0.265, -0.60, 0.49
    make_box("Bay_Battery_Tray", size=(0.20, 0.30, 0.024),
             location=(bx_bat, by_bat, bz_bat - 0.105), bevel=0.004,
             mat_name="chassis_dark_steel", col=col_bay, parent=root)
    make_beam("Bay_Battery_TraySupport", (bx_bat, by_bat, bz_bat - 0.11), (+0.34, by_bat, 0.32),
              width=0.06, height=0.05, mat_name="chassis_dark_steel", col=col_bay, parent=root)
    make_box("Bay_Battery_12V_Body", size=(0.175, 0.265, 0.185),
             location=(bx_bat, by_bat, bz_bat), bevel=0.008,
             mat_name="battery_case", col=col_bay, parent=root)
    make_box("Bay_Battery_HoldDown", size=(0.185, 0.032, 0.016),
             location=(bx_bat, by_bat, bz_bat + 0.096), bevel=0.002,
             mat_name="safety_yellow", col=col_bay, parent=root)
    # Красная (+) и чёрная (-) клеммы + кабель питания к стартеру!
    make_cylinder("Bay_Battery_PostPos", radius=0.013, depth=0.028, segments=12, axis="Z",
                  location=(bx_bat - 0.045, by_bat + 0.09, bz_bat + 0.102),
                  mat_name="lever_red", col=col_bay, parent=root)
    make_cylinder("Bay_Battery_PostNeg", radius=0.013, depth=0.028, segments=12, axis="Z",
                  location=(bx_bat - 0.045, by_bat - 0.09, bz_bat + 0.102),
                  mat_name="trim_black_matte", col=col_bay, parent=root)
    make_tube_along_points(
        "Bay_Battery_PosCable",
        [(bx_bat - 0.045, by_bat + 0.09, bz_bat + 0.108),
         (+0.18, -0.44, 0.56), (+0.15, -0.40, 0.44)],
        radius=0.0075, segments=8, samples=14, mat_name="lever_red", col=col_bay, parent=root
    )

    # ГЕНЕРАТОР + РЕМЕНЬ, СТАРТЕР, МАСЛЯНЫЙ И ТОПЛИВНЫЙ ФИЛЬТРЫ, РАСШИРИТЕЛЬНЫЙ БАЧОК!
    make_cylinder("Bay_Alternator", radius=0.056, depth=0.115, segments=20, axis="Y",
                  location=(+0.175, -0.78, 0.54), bevel=0.006,
                  mat_name="cast_aluminum", col=col_bay, parent=root)
    make_cylinder("Bay_Alternator_Pulley", radius=0.032, depth=0.024, segments=16, axis="Y",
                  location=(+0.175, -0.875, 0.54), mat_name="forged_steel", col=col_bay, parent=root)
    # Приводной ремень (КВ -> Вентилятор -> Генератор)
    pts_belt = [
        (0.0, -0.875, 0.365),
        (-0.065, -0.875, 0.43),
        (0.0, -0.875, 0.595),
        (+0.185, -0.875, 0.57),
        (+0.185, -0.875, 0.51),
        (+0.065, -0.875, 0.39),
    ]
    make_tube_along_points("Bay_DriveBelt", pts_belt, radius=0.009, segments=8, samples=26,
                           closed=True, mat_name="rubber_black", col=col_bay, parent=root)

    # Стартер справа-спереди у маховика
    make_cylinder("Bay_StarterMotor", radius=0.042, depth=0.18, segments=18, axis="Y",
                  location=(+0.145, -0.41, 0.44), bevel=0.005,
                  mat_name="chassis_dark_steel", col=col_bay, parent=root)
    # Синий масляный фильтр + белый топливный фильтр-сепаратор + бачок ОЖ + жёлтый щуп!
    make_cylinder("Bay_OilFilter_Blue", radius=0.038, depth=0.115, segments=18, axis="Z",
                  location=(+0.155, -0.58, 0.52), bevel=0.006,
                  mat_name="oil_filter_blue", col=col_bay, parent=root)
    make_cylinder("Bay_FuelFilter_White", radius=0.036, depth=0.130, segments=18, axis="Z",
                  location=(-0.215, -0.44, 0.60), bevel=0.006,
                  mat_name="fuel_filter_white", col=col_bay, parent=root)
    make_box("Bay_CoolantTank", size=(0.11, 0.14, 0.14),
             location=(+0.25, -0.86, 0.72), bevel=0.016,
             mat_name="coolant_tank", col=col_bay, parent=root)
    make_cylinder("Bay_CoolantTank_Cap", radius=0.022, depth=0.022, segments=14, axis="Z",
                  location=(+0.25, -0.86, 0.795), mat_name="trim_black_matte", col=col_bay, parent=root)
    # Кронштейн крепления расширительного бачка ОЖ к правой боковине + переливной шланг к радиатору!
    make_beam("Bay_CoolantTank_Bracket", (+0.25, -0.86, 0.70), (+0.36, -0.86, 0.70),
              width=0.024, height=0.055, mat_name="chassis_dark_steel", col=col_bay, parent=root)
    make_tube_along_points(
        "Bay_CoolantTank_OverflowHose",
        [(+0.25, -0.86, 0.795), (+0.20, -0.96, 0.84), (+0.14, S.Y_RADIATOR, 0.845)],
        radius=0.007, segments=8, samples=12, mat_name="rubber_black", col=col_bay, parent=root
    )
    make_rod("Bay_Dipstick_Tube", (-0.11, -0.52, 0.44), (-0.18, -0.48, 0.74),
             radius=0.006, segments=10, mat_name="chassis_dark_steel", col=col_bay, parent=root)
    make_hollow_cylinder("Bay_Dipstick_Handle", r_outer=0.018, r_inner=0.010, depth=0.008, segments=14,
                         axis="Y", location=(-0.185, -0.48, 0.755),
                         mat_name="safety_yellow", col=col_bay, parent=root)

    return eng_root, crank_piv
