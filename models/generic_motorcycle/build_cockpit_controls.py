# -*- coding: utf-8 -*-
"""
Модуль руля, органов управления, 2 глубоких хромированных стаканов приборки, замка зажигания
с ключом и круглых хромированных зеркал дорожного мотоцикла 650cc (`generic_motorcycle`, DS-650).
Все узлы привязаны к `Steer_Turn_Pivot` и синхронно поворачиваются вокруг оси рулевой колонки 25°!

Точные реальные габариты:
- полная ширина по рулю с грузиками: ровно 0.780 м (X = -0.390 .. +0.390);
- полная высота по верхнему краю круглых зеркал: ровно 1.160 м (Z = 1.160).
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_beam, make_rod,
    make_cylinder, make_hollow_cylinder, make_sphere, make_tube_along_points,
    make_uv_plate, make_uv_disc,
)


def build_cockpit_and_controls(root, frame_pivots):
    col_cock = get_or_create_collection("11_Cockpit_Bars_Gauges_Mirrors")
    steer_turn = frame_pivots["Steer_Turn"]

    # =========================================================================
    # 1. СТОЙКИ РУЛЯ (RISERS) И ХРОМИРОВАННЫЙ ТРУБЧАТЫЙ РУЛЬ (ШИРИНА РОВНО 0.780 м!)
    # =========================================================================
    z_bar_c = S.ZLOC_UPPER_TRIPLE + 0.056  # +0.161
    y_bar_c = +0.008
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        rx = sgn * 0.052
        make_cylinder(f"Handlebar_RiserBase_{side}", radius=0.015, depth=0.054, segments=20, axis="Z",
                      location=(rx, y_bar_c, S.ZLOC_UPPER_TRIPLE + 0.030), bevel=0.002,
                      mat_name="aluminum_satin", col=col_cock, parent=steer_turn)
        make_box(f"Handlebar_RiserCap_{side}", size=(0.026, 0.044, 0.016),
                 location=(rx, y_bar_c, z_bar_c + 0.012), bevel=0.003,
                 mat_name="aluminum_machined", col=col_cock, parent=steer_turn)
        for dyb in (-0.014, +0.014):
            make_cylinder(f"Handlebar_RiserBolt_{side}_{int(dyb*1000)}", radius=0.0038, depth=0.008,
                          segments=6, axis="Z", location=(rx, y_bar_c + dyb, z_bar_c + 0.021),
                          mat_name="chrome", col=col_cock, parent=steer_turn)

    # Классический изогнутый хромированный руль Ø22.2 мм (от левого торца до правого торца!)
    bar_pts = [
        (-0.362, -0.068, z_bar_c + 0.044),
        (-0.235, -0.026, z_bar_c + 0.038),
        (-0.115,  y_bar_c + 0.004, z_bar_c + 0.002),
        ( 0.000,  y_bar_c,         z_bar_c),
        (+0.115,  y_bar_c + 0.004, z_bar_c + 0.002),
        (+0.235, -0.026, z_bar_c + 0.038),
        (+0.362, -0.068, z_bar_c + 0.044),
    ]
    make_tube_along_points("Handlebar_ChromeTube", bar_pts, radius=0.0112, segments=20, samples=44,
                           mat_name="chrome", col=col_cock, parent=steer_turn)

    # Грипсы (ребристые резиновые рукоятки) и хромированные грузики на торцах (ровно до X = ±0.390 -> W = 0.780 м!)
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        p_in  = Vector((sgn * 0.242, -0.028, z_bar_c + 0.038))
        p_out = Vector((sgn * 0.364, -0.068, z_bar_c + 0.044))
        dir_g = (p_out - p_in).normalized()
        rot_g = dir_g.to_track_quat("Z", "Y").to_euler()
        mid_g = 0.5 * (p_in + p_out)

        make_cylinder(f"Grip_Rubber_{side}", radius=0.0165, depth=(p_out - p_in).length,
                      segments=22, axis="Z", location=mid_g, rotation=rot_g, bevel=0.003,
                      mat_name="rubber_black", col=col_cock, parent=steer_turn)
        # Фланец грипсы и 4 рельефных кольца хвата
        make_cylinder(f"Grip_InnerFlange_{side}", radius=0.024, depth=0.008, segments=22, axis="Z",
                      location=p_in + dir_g * 0.004, rotation=rot_g,
                      mat_name="rubber_black", col=col_cock, parent=steer_turn)
        for ri in range(4):
            make_cylinder(f"Grip_Ring_{side}_{ri+1}", radius=0.0175, depth=0.005, segments=20, axis="Z",
                          location=p_in + dir_g * (0.026 + ri * 0.024), rotation=rot_g,
                          mat_name="trim_black_matte", col=col_cock, parent=steer_turn)
        # Антивибрационный хромированный грузик руля (торец ровно на |X| = 0.390 м -> полная ширина 0.780 м!)
        p_end = p_out + dir_g * 0.014
        make_cylinder(f"Handlebar_BarEndWeight_{side}", radius=0.0155, r_top=0.0125, depth=0.028,
                      segments=22, axis="Z", location=p_end, rotation=rot_g, bevel=0.003,
                      mat_name="chrome", col=col_cock, parent=steer_turn)

        # Пульт переключателей (Switchgear)
        p_sw = p_in - dir_g * 0.024
        make_box(f"Switchgear_Housing_{side}", size=(0.044, 0.056, 0.054),
                 location=p_sw, rotation=(0.0, 0.0, sgn * math.radians(-18.0)), bevel=0.008,
                 mat_name="trim_black_matte", col=col_cock, parent=steer_turn)

        # Крошечные цветные кнопки и переключатели на пультах (отлично видны в 10_cockpit.jpg!)
        if sgn < 0:
            # Левый пульт: поворотник, клаксон, дальний свет, флажок подсоса (Choke)
            make_box("Switch_L_TurnSlider", size=(0.016, 0.014, 0.014),
                     location=(p_sw.x - 0.004, p_sw.y - 0.028, p_sw.z - 0.004), bevel=0.002,
                     mat_name="aluminum_satin", col=col_cock, parent=steer_turn)
            make_cylinder("Switch_L_HornBtn", radius=0.006, depth=0.010, segments=12, axis="Y",
                          location=(p_sw.x + 0.006, p_sw.y - 0.028, p_sw.z - 0.016),
                          mat_name="switch_red", col=col_cock, parent=steer_turn)
            make_box("Switch_L_HiLoBeam", size=(0.016, 0.014, 0.014),
                     location=(p_sw.x + 0.002, p_sw.y - 0.026, p_sw.z + 0.014), bevel=0.002,
                     mat_name="paint_drivesim_blue_light", col=col_cock, parent=steer_turn)
        else:
            # Правый пульт: КРАСНЫЙ переключатель Engine Kill Switch + кнопка стартера!
            make_box("Switch_R_EngineKillRed", size=(0.020, 0.016, 0.018),
                     location=(p_sw.x - 0.002, p_sw.y - 0.028, p_sw.z + 0.014), bevel=0.003,
                     mat_name="switch_red", col=col_cock, parent=steer_turn)
            make_cylinder("Switch_R_StarterBtn", radius=0.0065, depth=0.010, segments=12, axis="Y",
                          location=(p_sw.x - 0.004, p_sw.y - 0.028, p_sw.z - 0.014),
                          mat_name="aluminum_machined", col=col_cock, parent=steer_turn)

        # Рычаг сцепления (слева) и регулируемый рычаг переднего тормоза (справа) на шарнире!
        p_perch = p_in - dir_g * 0.056
        make_box(f"Lever_Perch_{side}", size=(0.028, 0.040, 0.032),
                 location=p_perch, rotation=(0.0, 0.0, sgn * math.radians(-18.0)), bevel=0.004,
                 mat_name="frame_graphite", col=col_cock, parent=steer_turn)
        # Изогнутый алюминиевый рычаг вперёд от грипсы с шариком безопасности на конце!
        lev_pts = [
            (p_perch.x, p_perch.y + 0.024, p_perch.z - 0.002),
            (p_perch.x + sgn * 0.055, p_perch.y + 0.038, p_perch.z - 0.004),
            (p_perch.x + sgn * 0.125, p_perch.y + 0.012, p_perch.z - 0.002),
            (p_perch.x + sgn * 0.155, p_perch.y - 0.016, p_perch.z),
        ]
        make_tube_along_points(f"Lever_Blade_{side}", lev_pts, radius=0.0065, segments=12, samples=16,
                               mat_name="aluminum_machined", col=col_cock, parent=steer_turn)
        make_sphere(f"Lever_TipBall_{side}", radius=0.010, segments=14, ring_count=10,
                    location=lev_pts[-1], mat_name="aluminum_machined", col=col_cock, parent=steer_turn)

    # Прямоугольный бачок тормозной жидкости переднего тормоза на правом руле (отлично виден в 10_cockpit!)
    mc_loc = (+0.205, -0.006, z_bar_c + 0.058)
    make_box("FrontBrake_MasterReservoir", size=(0.056, 0.038, 0.034),
             location=mc_loc, rotation=(0.0, 0.0, math.radians(-18.0)), bevel=0.004,
             mat_name="frame_black_gloss", col=col_cock, parent=steer_turn)
    make_box("FrontBrake_ReservoirLid", size=(0.058, 0.040, 0.007),
             location=(mc_loc[0], mc_loc[1], mc_loc[2] + 0.019),
             rotation=(0.0, 0.0, math.radians(-18.0)), bevel=0.002,
             mat_name="trim_black_matte", col=col_cock, parent=steer_turn)
    # Смотровое окошко уровня тормозной жидкости (со стороны водителя -Y!)
    make_cylinder("FrontBrake_SightGlass", radius=0.0075, depth=0.006, segments=16, axis="Y",
                  location=(mc_loc[0] - 0.005, mc_loc[1] - 0.018, mc_loc[2] + 0.002),
                  mat_name="brake_fluid_amber", col=col_cock, parent=steer_turn)
    make_cylinder("FrontBrake_SightRing", radius=0.009, depth=0.004, segments=16, axis="Y",
                  location=(mc_loc[0] - 0.005, mc_loc[1] - 0.019, mc_loc[2] + 0.002),
                  mat_name="chrome", col=col_cock, parent=steer_turn)
    # Короткая трубка-штуцер, соединяющая бачок с армированным тормозным шлангом (`BrakeHose_F_MainToMaster`)
    make_rod("FrontBrake_BanjoFitting", (mc_loc[0] + 0.016, mc_loc[1] - 0.006, mc_loc[2] - 0.015),
             (+0.228, -0.022, S.ZLOC_UPPER_TRIPLE + 0.072),
             radius=0.006, segments=10, mat_name="chrome", col=col_cock, parent=steer_turn)

    # Трос сцепления слева и жгуты проводов от руля к рулевой колонке (гарантируют реализм и BVH!)
    make_tube_along_points(
        "Cable_Clutch_ToHeadstock",
        [(-0.185, +0.010, z_bar_c + 0.036), (-0.125, +0.045, z_bar_c + 0.010),
         (-0.045, +0.028, S.ZLOC_UPPER_TRIPLE - 0.030), (-0.028, -0.015, S.ZLOC_LOWER_TRIPLE)],
        radius=0.0045, segments=8, samples=16, mat_name="rubber_black", col=col_cock, parent=steer_turn
    )
    make_tube_along_points(
        "Cable_Throttle_ToHeadstock",
        [(+0.215, -0.018, z_bar_c + 0.024), (+0.145, +0.025, z_bar_c - 0.010),
         (+0.055, +0.018, S.ZLOC_UPPER_TRIPLE - 0.040), (+0.032, -0.018, S.ZLOC_LOWER_TRIPLE)],
        radius=0.0048, segments=8, samples=16, mat_name="rubber_black", col=col_cock, parent=steer_turn
    )

    # =========================================================================
    # 2. ДВА ГЛУБОКИХ ХРОМИРОВАННЫХ СТАКАНА ПРИБОРКИ + КОНТРОЛЬНЫЕ ЛАМПЫ (ЗЕЛЁНАЯ N!) + КЛЮЧ
    # =========================================================================
    # Монтажная пластина приборки от верхней траверсы вперёд над фарой
    make_box("Gauges_MountBridge", size=(0.155, 0.075, 0.012),
             location=(0.0, +0.068, S.ZLOC_UPPER_TRIPLE + 0.008),
             rotation=(math.radians(18.0), 0.0, 0.0), bevel=0.003,
             mat_name="frame_graphite", col=col_cock, parent=steer_turn)
    make_beam("Gauges_MountNeck", (0.0, +0.022, S.ZLOC_UPPER_TRIPLE + 0.004),
              (0.0, +0.070, S.ZLOC_UPPER_TRIPLE + 0.014),
              width=0.062, height=0.014, mat_name="frame_graphite", col=col_cock, parent=steer_turn)

    # Общий пивот приборной панели: наклонён лицом к глазам мотоциклиста (+26° от оси колонки = 51° от вертикали!)
    gauge_piv = make_empty(
        "Gauges_Cluster_Pivot",
        location=(0.0, +0.098, S.ZLOC_UPPER_TRIPLE + 0.036),
        rotation=(math.radians(26.0), 0.0, 0.0),
        col=col_cock, parent=steer_turn, size=0.04
    )

    # Левый стакан: СПИДОМЕТР 0..220 km/h; Правый стакан: ТАХОМЕТР 0..11000 rpm!
    for gname, gx, mat_face in [("Speedo_L", -0.056, "gauge_speedo"), ("Tacho_R", +0.056, "gauge_tacho")]:
        # Глубокий конический хромированный «пулевидный» стакан (классика европейского родстера!)
        make_cylinder(f"Gauge_{gname}_ChromeCup", radius=0.032, r_top=0.046, depth=0.078,
                      segments=36, axis="Z", location=(gx, 0.0, -0.026), bevel=0.005,
                      mat_name="chrome", col=col_cock, parent=gauge_piv)
        # Чёрная резиновая виброизоляционная прокладка и верхний хромированный ободок
        make_hollow_cylinder(f"Gauge_{gname}_Bezel", r_outer=0.048, r_inner=0.041, depth=0.016,
                             segments=36, axis="Z", location=(gx, 0.0, +0.015),
                             mat_name="chrome", col=col_cock, parent=gauge_piv)
        # Циферблат с идеально сориентированной текстурой высокого разрешения!
        make_uv_disc(f"Gauge_{gname}_DialFace", radius=0.042, thickness=0.003, segments=36, facing="+Z",
                     location=(gx, 0.0, +0.014), mat_name=mat_face, col=col_cock, parent=gauge_piv)
        # Прозрачное приборное стекло чуть выше циферблата
        make_cylinder(f"Gauge_{gname}_Glass", radius=0.042, depth=0.002, segments=32, axis="Z",
                      location=(gx, 0.0, +0.021), mat_name="gauge_glass", col=col_cock, parent=gauge_piv)
        # Стойка-основание стакана вниз к монтажной пластине
        make_cylinder(f"Gauge_{gname}_Stud", radius=0.009, depth=0.028, segments=12, axis="Z",
                      location=(gx, -0.012, -0.056), mat_name="frame_graphite", col=col_cock, parent=gauge_piv)

    # Центральный блок контрольных ламп между стаканами (ЗЕЛЁНАЯ ЛАМПА `N` NEUTRAL — поднята выше ключа!)
    make_box("Gauges_IndicatorHousing", size=(0.074, 0.030, 0.028),
             location=(0.0, -0.016, +0.010), bevel=0.004,
             mat_name="trim_black_matte", col=col_cock, parent=gauge_piv)
    make_uv_plate("Gauges_IndicatorBar", width=0.068, height=0.024, thickness=0.003, facing="+Z",
                  location=(0.0, -0.016, +0.025), mat_name="gauge_indicators", col=col_cock, parent=gauge_piv)

    # Замок зажигания по центру передней кромки верхней траверсы + ВСТАВЛЕННЫЙ КЛЮЧ С БРЕЛОКОМ!
    ign_loc = (0.0, +0.030, S.ZLOC_UPPER_TRIPLE + 0.018)
    make_cylinder("Ignition_LockBarrel", radius=0.017, depth=0.036, segments=22, axis="Z",
                  location=ign_loc, bevel=0.003, mat_name="trim_black_matte", col=col_cock, parent=steer_turn)
    make_cylinder("Ignition_LockChromeFace", radius=0.014, depth=0.005, segments=22, axis="Z",
                  location=(0.0, ign_loc[1], ign_loc[2] + 0.019), mat_name="chrome", col=col_cock, parent=steer_turn)
    # Ключ в замке зажигания (вставлен в положении ON!) + синий фирменный брелок DriveSim!
    make_box("Ignition_KeyBlade", size=(0.008, 0.003, 0.016),
             location=(0.0, ign_loc[1], ign_loc[2] + 0.026), rotation=(0.0, 0.0, math.radians(22.0)),
             mat_name="machined_steel", col=col_cock, parent=steer_turn)
    make_box("Ignition_KeyBow", size=(0.026, 0.007, 0.024),
             location=(0.0, ign_loc[1], ign_loc[2] + 0.044), rotation=(0.0, 0.0, math.radians(22.0)),
             bevel=0.003, mat_name="frame_black_gloss", col=col_cock, parent=steer_turn)
    make_box("Ignition_KeyFob_Blue", size=(0.018, 0.036, 0.005),
             location=(+0.016, ign_loc[1] - 0.016, ign_loc[2] + 0.036),
             rotation=(math.radians(32.0), math.radians(-15.0), math.radians(-28.0)),
             bevel=0.002, mat_name="paint_drivesim_blue", col=col_cock, parent=steer_turn)

    # =========================================================================
    # 3. ДВА КРУГЛЫХ ХРОМИРОВАННЫХ ЗЕРКАЛА (ВЕРХНЯЯ КРОМКА РОВНО НА Z = 1.160 м!)
    # =========================================================================
    mirror_r = 0.052  # диаметр Ø104 мм (классические круглые хром-зеркала!)
    z_mir_center_world = S.MIRROR_HEIGHT - mirror_r  # 1.160 - 0.052 = 1.108 м!

    for side, sgn in (("L", -1.0), ("R", +1.0)):
        p_base = (sgn * 0.195, -0.012, z_bar_c + 0.046)
        p_head_loc = S.world_to_steer_local(sgn * 0.335, 0.365, z_mir_center_world)
        p_elbow = (sgn * 0.236, p_base[1] + 0.015, p_head_loc[2] - 0.032)

        # Резьбовая гайка-босс зеркала на кронштейне рычага + резиновый колпачок
        make_cylinder(f"Mirror_BaseBoss_{side}", radius=0.010, depth=0.022, segments=14, axis="Z",
                      location=p_base, mat_name="rubber_black", col=col_cock, parent=steer_turn)
        # Изогнутая тонкая хромированная ножка зеркала
        make_tube_along_points(
            f"Mirror_ChromeStalk_{side}",
            [p_base, (sgn * 0.212, p_base[1] + 0.008, p_base[2] + 0.048),
             p_elbow, (p_head_loc[0] - sgn * 0.012, p_head_loc[1] + 0.014, p_head_loc[2])],
            radius=0.0048, segments=12, samples=22, mat_name="chrome", col=col_cock, parent=steer_turn
        )
        # Круглый хромированный корпус зеркала (выровнен вертикально в мире -> rot_x = -RAKE_RAD, чуть повёрнут к водителю!)
        mir_piv = make_empty(
            f"Mirror_Head_{side}_Pivot", location=p_head_loc,
            rotation=(-S.RAKE_RAD, 0.0, sgn * math.radians(14.0)),
            col=col_cock, parent=steer_turn, size=0.02
        )
        # Полусферическая хромированная тыльная чаша + ободок + зеркальное стекло лицом к водителю (-Y)!
        make_sphere(f"Mirror_ChromeShell_{side}", radius=mirror_r, segments=28, ring_count=14,
                    scale=(1.0, 0.42, 1.0), location=(0.0, +0.008, 0.0),
                    mat_name="chrome", col=col_cock, parent=mir_piv)
        make_hollow_cylinder(f"Mirror_Rim_{side}", r_outer=mirror_r + 0.001, r_inner=mirror_r - 0.004,
                             depth=0.012, segments=32, axis="Y", location=(0.0, 0.0, 0.0),
                             mat_name="chrome", col=col_cock, parent=mir_piv)
        make_cylinder(f"Mirror_Glass_{side}", radius=mirror_r - 0.003, depth=0.004,
                      segments=32, axis="Y", location=(0.0, -0.004, 0.0),
                      mat_name="mirror_glass", col=col_cock, parent=mir_piv)

    return True
