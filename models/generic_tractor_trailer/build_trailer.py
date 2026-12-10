# -*- coding: utf-8 -*-
"""
Двухосный сельскохозяйственный самосвальный прицеп с поворотным кругом (Drehschemelanhänger)
для автопоезда `generic_tractor_trailer`:
- треугольное дышло 1.20 м с DIN-проушиной, физически надетой на шкворень фаркопа трактора (Y=+0.86, Z=0.78 -> 0 floating!),
  пружинным балансиром высоты и подключёнными пневмо/гидро/электрошлангами от трактора;
- передняя поворотная тележка с массивным шариковым поворотным кругом Ø0.94 м и 2 пакетами многолистовых рессор;
- главная стальная лонжеронная рама, задняя ось на рессорах, крылья, противооткатные башмаки,
  противоподкатный бампер с европейской светотехникой (с треугольными катафотами!) и зелёным номером DS • AG 400;
- 4-ступенчатый хромированный телескопический гидроцилиндр опрокидывания кузова (живая кинематика с open_trunk!);
- красный самосвальный кузов 4.40 x 2.25 x 1.15 м (верх Z=2.25 м, опрокидывается на 38°!),
  передняя обзорная решётка и лестница, маятниковые боковые борта (open_door_RL / RR) с надписями
  DriveSim.org · DriveSim Agri, откидной задний борт (open_trunk) с зерновым шибером, знаком SMV и 40/25 km/h!
"""

import math
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_beam,
    make_cylinder, make_hollow_cylinder, make_rod, make_coil_spring,
    make_tube_along_points, make_uv_plate,
)
from build_exterior_details import _build_smv_triangle


def _build_leaf_spring_pack(prefix, x_pos, y_axle, z_axle, z_frame_bot, col, parent):
    """Строит пакет из 5 параболических рессорных листов со стремянками и передним/задним кронштейнами."""
    z_top = z_axle + 0.14
    # 5 слоёв рессоры
    for k in range(5):
        l_len = 0.92 - k * 0.13
        make_box(f"{prefix}_Leaf_{k+1}", size=(0.078, l_len, 0.015),
                 location=(x_pos, y_axle, z_top - k * 0.016), bevel=0.002,
                 mat_name="forged_steel", col=col, parent=parent)
    # 2 стремянки крепления к балке оси
    for dy in (-0.055, 0.055):
        make_box(f"{prefix}_UBolt_{'F' if dy > 0 else 'R'}", size=(0.105, 0.024, 0.17),
                 location=(x_pos, y_axle + dy, z_axle + 0.065), bevel=0.004,
                 mat_name="machined_steel", col=col, parent=parent)
    # Передний и задний кронштейны рессоры к раме/тележке (связь оси с рамой!)
    for dy, tag in ((0.46, "F"), (-0.46, "R")):
        make_box(f"{prefix}_Hanger_{tag}", size=(0.10, 0.11, max(0.08, z_frame_bot - z_top + 0.10)),
                 location=(x_pos, y_axle + dy, 0.5 * (z_top + z_frame_bot) + 0.02), bevel=0.006,
                 mat_name="chassis_cast_iron", col=col, parent=parent)
        make_cylinder(f"{prefix}_ShacklePin_{tag}", radius=0.016, depth=0.13, segments=12, axis="X",
                      location=(x_pos, y_axle + dy, z_top + 0.005),
                      mat_name="machined_steel", col=col, parent=parent)


def _build_drawbar_and_hoses(root, col):
    """Треугольное дышло 1.20 м (соединяет фаркоп трактора и поворотную тележку) + пневмо/гидро/электрошланги."""
    # 1. Стальная сцепная петля DIN Ø40 мм — ФИЗИЧЕСКИ надета на шкворень фаркопа трактора (Y=+0.860, Z=0.780)!
    make_hollow_cylinder("Trailer_Drawbar_HitchEye", r_outer=0.056, r_inner=0.021, depth=0.048, segments=24, axis="Z",
                         location=(0.0, S.Y_HITCH_PIN, S.Z_HITCH_PIN),
                         mat_name="forged_steel", col=col, parent=root)
    # Кованая шейка сцепной петли
    make_box("Trailer_Drawbar_EyeNeck", size=(0.088, 0.16, 0.068),
             location=(0.0, S.Y_HITCH_PIN - 0.11, S.Z_HITCH_PIN), bevel=0.008,
             mat_name="chassis_cast_iron", col=col, parent=root)

    # 2. 2 расходящихся плеча А-образного дышла (от шейки петли к шарнирам передней тележки Y=-0.340!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        p1 = (sgn * 0.032, S.Y_HITCH_PIN - 0.16, S.Z_HITCH_PIN)
        p2 = (sgn * 0.43, S.Y_DRAWBAR_REAR, 0.68)
        make_beam(f"Trailer_Drawbar_Arm_{tag}", p1, p2, width=0.064, height=0.095, bevel=0.006,
                  mat_name="chassis_cast_iron", col=col, parent=root)
        # Шарнирная проушина и палец на поворотной тележке
        make_box(f"Trailer_Drawbar_Clevis_{tag}", size=(0.11, 0.12, 0.12),
                 location=(sgn * 0.43, S.Y_DRAWBAR_REAR - 0.02, 0.68), bevel=0.008,
                 mat_name="chassis_cast_iron", col=col, parent=root)
        make_cylinder(f"Trailer_Drawbar_HingePin_{tag}", radius=0.020, depth=0.14, segments=14, axis="X",
                      location=(sgn * 0.43, S.Y_DRAWBAR_REAR, 0.68),
                      mat_name="machined_steel", col=col, parent=root)

    # Поперечина усиления дышла + вертикальная стойка держателя шлангов + пружина балансировки высоты!
    make_beam("Trailer_Drawbar_CrossBrace", (-0.28, 0.06, 0.72), (0.28, 0.06, 0.72),
              width=0.055, height=0.065, bevel=0.005, mat_name="chassis_cast_iron", col=col, parent=root)
    make_beam("Trailer_Drawbar_HoseStand", (0.0, 0.06, 0.72), (0.0, 0.06, 1.04),
              width=0.032, height=0.032, mat_name="chassis_dark_steel", col=col, parent=root)
    make_hollow_cylinder("Trailer_Drawbar_HoseRing", r_outer=0.062, r_inner=0.048, depth=0.025, segments=18, axis="Y",
                         location=(0.0, 0.06, 1.07), mat_name="chassis_dark_steel", col=col, parent=root)
    # Пружина балансира дышла (от поперечины дышла к передней балке поворотной тележки)
    make_coil_spring("Trailer_Drawbar_BalanceSpring", radius=0.036, wire_radius=0.0065, height=0.38, turns=10.0,
                     location=(0.0, -0.14, 0.78), rotation=(math.radians(82.0), 0.0, 0.0),
                     mat_name="forged_steel", col=col, parent=root)
    make_rod("Trailer_Drawbar_SpringRod", (0.0, 0.06, 0.74), (0.0, -0.44, 0.80),
             radius=0.010, segments=10, mat_name="machined_steel", col=col, parent=root)

    # 3. РЕАЛЬНЫЕ ГИБКИЕ МАГИСТРАЛИ (ЖЁЛТЫЙ/КРАСНЫЙ ПНЕВМО, ЧЁРНЫЙ ГИДРОШЛАНГ ОПРОКИДЫВАНИЯ, 7-PIN КАБЕЛЬ)!
    # Жёлтая пневмомагистраль (управление тормозами)
    pts_air_y = [(-0.26, 1.11, 1.07), (-0.18, 0.64, 0.94), (-0.02, 0.06, 1.06), (-0.14, -0.45, 0.90), (-0.24, -0.82, 0.86)]
    make_tube_along_points("Trailer_AirHose_Yellow", pts_air_y, radius=0.011, segments=12, samples=28,
                           mat_name="scv_yellow", col=col, parent=root)
    # Красная пневмомагистраль (питание ресивера прицепа)
    pts_air_r = [(-0.18, 1.11, 1.07), (-0.10, 0.64, 0.92), (0.02, 0.06, 1.06), (-0.08, -0.45, 0.88), (-0.18, -0.82, 0.86)]
    make_tube_along_points("Trailer_AirHose_Red", pts_air_r, radius=0.011, segments=12, samples=28,
                           mat_name="scv_red", col=col, parent=root)
    # Чёрный 7-pin электрокабель светотехники
    pts_elec = [(-0.22, 1.11, 0.99), (-0.14, 0.62, 0.86), (-0.03, 0.06, 1.03), (-0.18, -0.50, 0.86), (-0.38, -0.72, 0.90)]
    make_tube_along_points("Trailer_ElecCable_7Pin", pts_elec, radius=0.0085, segments=10, samples=26,
                           mat_name="rubber_black", col=col, parent=root)
    # Высоконапорный гидрошланг опрокидывания самосвала (от красной муфты SCV трактора к раме/гидроцилиндру!)
    pts_hyd = [(0.165, 1.11, 1.07), (0.14, 0.64, 0.96), (0.03, 0.06, 1.08), (0.12, -0.58, 0.92),
               (0.18, -1.60, 0.88), (0.06, S.Y_TIP_CYL + 0.08, 0.78)]
    make_tube_along_points("Trailer_Tipper_HydHose", pts_hyd, radius=0.012, segments=12, samples=34,
                           mat_name="rubber_black", col=col, parent=root)


def _build_chassis_turntable_and_axles(root, col):
    """Передняя поворотная тележка на поворотном круге Ø0.94 м, главная рама, 2 оси, рессоры, крылья и бампер."""
    # 1. ПЕРЕДНЯЯ ПОВОРОТНАЯ ТЕЛЕЖКА (DREHSCHEMEL) ПОД ПОВОРОТНЫМ КРУГОМ (Y = -0.34 .. -1.78)!
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Trailer_DollyRail_{tag}", size=(0.085, 1.46, 0.115),
                 location=(sgn * 0.43, -1.06, 0.70), bevel=0.008,
                 mat_name="chassis_cast_iron", col=col, parent=root)
    for dy, btag in ((-0.38, "Front"), (-1.30, "Center"), (-1.74, "Rear")):
        make_box(f"Trailer_DollyCross_{btag}", size=(0.94, 0.11, 0.105),
                 location=(0.0, dy, 0.70), bevel=0.006,
                 mat_name="chassis_cast_iron", col=col, parent=root)

    # МАССИВНЫЙ ШАРИКОВЫЙ ПОВОРОТНЫЙ КРУГ Ø0.94 М (между тележкой Z=0.76 и главной рамой Z=0.84)!
    make_hollow_cylinder("Trailer_Turntable_LowerRing", r_outer=S.TURNTABLE_R, r_inner=S.TURNTABLE_R - 0.095,
                         depth=0.048, segments=40, axis="Z",
                         location=(0.0, S.Y_TRL_AXLE_F, S.Z_TURNTABLE - 0.022),
                         mat_name="chassis_cast_iron", col=col, parent=root)
    make_hollow_cylinder("Trailer_Turntable_UpperRing", r_outer=S.TURNTABLE_R + 0.008, r_inner=S.TURNTABLE_R - 0.095,
                         depth=0.048, segments=40, axis="Z",
                         location=(0.0, S.Y_TRL_AXLE_F, S.Z_TURNTABLE + 0.022),
                         mat_name="forged_steel", col=col, parent=root)
    # 16 болтов крепления поворотного круга по окружности
    for k in range(16):
        ang = 2.0 * math.pi * k / 16.0
        rb = S.TURNTABLE_R - 0.045
        make_cylinder(f"Trailer_Turntable_Bolt_{k+1}", radius=0.010, depth=0.11, segments=6, axis="Z",
                      location=(rb * math.cos(ang), S.Y_TRL_AXLE_F + rb * math.sin(ang), S.Z_TURNTABLE),
                      mat_name="machined_steel", col=col, parent=root)

    # 2. ГЛАВНАЯ ЛОНЖЕРОННАЯ РАМА ПРИЦЕПА (от Y=-0.60 до Y=-4.88, Z=0.84..1.04!)
    y_fr_c = 0.5 * (-0.60 + (-4.88))   # -2.74
    l_fr   = 4.28
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Trailer_MainRail_{tag}", size=(0.105, l_fr, 0.200),
                 location=(sgn * S.TRL_FRAME_HW, y_fr_c, 0.940), bevel=0.008,
                 mat_name="chassis_cast_iron", col=col, parent=root)
    # 7 силовых поперечин главной рамы (включая опору поворотного круга, кардан гидроцилиндра и шарниры опрокидывания!)
    cross_ys = [-0.64, -1.02, -1.58, S.Y_TIP_CYL, -3.45, -4.00, -4.55, -4.84]
    for ci, cy in enumerate(cross_ys):
        make_box(f"Trailer_FrameCross_{ci+1}", size=(S.TRL_FRAME_HW * 2.04, 0.12, 0.165),
                 location=(0.0, cy, 0.935), bevel=0.006,
                 mat_name="chassis_cast_iron", col=col, parent=root)

    # Прочная плита-переходник рамы над поворотным кругом (соединяет поворотный круг с главными лонжеронами!)
    make_box("Trailer_Turntable_TopSubplate", size=(1.04, 0.96, 0.055),
             location=(0.0, S.Y_TRL_AXLE_F, 0.855), bevel=0.008,
             mat_name="chassis_cast_iron", col=col, parent=root)

    # 3. 2 ОСИ ПРИЦЕПА НА МНОГОЛИСТОВЫХ РЕССОРАХ + ТОРМОЗНЫЕ ПНЕВМОКАМЕРЫ И РЕСИВЕР!
    for ax_tag, ay, z_frame_b in (("Front", S.Y_TRL_AXLE_F, 0.72), ("Rear", S.Y_TRL_AXLE_R, 0.85)):
        # Квадратная кованая балка оси прицепа (соединяет левый и правый тормозные барабаны!)
        make_box(f"Trailer_AxleBeam_{ax_tag}", size=(S.TRL_HALF_TRACK * 2.0 - 0.12, 0.095, 0.095),
                 location=(0.0, ay, S.TRL_TIRE_R), bevel=0.010,
                 mat_name="chassis_cast_iron", col=col, parent=root)
        # 2 тормозные пневмокамеры на оси
        for sgn, side in ((-1, "L"), (1, "R")):
            _build_leaf_spring_pack(f"Trailer_Spring_{ax_tag}_{side}", sgn * 0.46, ay, S.TRL_TIRE_R, z_frame_b, col, root)
            make_cylinder(f"Trailer_BrakeChamber_{ax_tag}_{side}", radius=0.072, depth=0.14, segments=16, axis="Y",
                          location=(sgn * 0.58, ay - 0.12, S.TRL_TIRE_R + 0.05), bevel=0.008,
                          mat_name="chassis_dark_steel", col=col, parent=root)
            make_rod(f"Trailer_BrakeSlack_{ax_tag}_{side}",
                     (sgn * 0.58, ay - 0.06, S.TRL_TIRE_R + 0.05), (sgn * 0.68, ay, S.TRL_TIRE_R),
                     radius=0.016, segments=10, mat_name="forged_steel", col=col, parent=root)

    # Пневморесивер тормозной системы прицепа и тормозной кран под поперечиной рамы (Y=-3.45!)
    make_cylinder("Trailer_AirReservoir", radius=0.125, depth=0.68, segments=22, axis="X",
                  location=(0.0, -3.45, 0.74), bevel=0.025,
                  mat_name="chassis_dark_steel", col=col, parent=root)
    for sx in (-0.22, 0.22):
        make_box(f"Trailer_AirResBracket_{'L' if sx < 0 else 'R'}", size=(0.045, 0.14, 0.24),
                 location=(sx, -3.45, 0.85), mat_name="chassis_cast_iron", col=col, parent=root)

    # 2 жёлтых противооткатных башмака (Unterlegkeile) в держателях на боковине рамы!
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Trailer_WheelChockHolder_{side}", size=(0.24, 0.24, 0.16),
                 location=(sgn * 0.62, -2.55, 0.86), bevel=0.006,
                 mat_name="chassis_dark_steel", col=col, parent=root)
        make_box(f"Trailer_WheelChock_{side}", size=(0.16, 0.20, 0.13),
                 location=(sgn * 0.66, -2.55, 0.85), bevel=0.008,
                 mat_name="pto_shield_yellow", col=col, parent=root)

    # 4. ЗАДНИЕ БРЫЗГОВИКИ КОЛЁС ПРИЦЕПА + ПРОТИВОПОДКАТНЫЙ БАМПЕР + ЕВРОПЕЙСКАЯ СВЕТОТЕХНИКА + НОМЕР DS • AG 400!
    for sgn, side in ((-1, "L"), (1, "R")):
        # Задние брызговики за задними колёсами прицепа (на стальных кронштейнах к раме!)
        make_beam(f"Trailer_MudguardBar_{side}",
                  (sgn * S.TRL_FRAME_HW, -4.55, 0.90), (sgn * 1.04, -4.55, 0.90),
                  width=0.036, height=0.036, mat_name="chassis_dark_steel", col=col, parent=root)
        make_box(f"Trailer_Mudflap_{side}", size=(0.36, 0.018, 0.44),
                 location=(sgn * 0.88, -4.56, 0.68), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=root)

    # Задний стальной противоподкатный бампер прицепа (Y=-4.88, Z=0.64) + 2 косынки к раме!
    make_box("Trailer_RearBumper_Beam", size=(2.14, 0.11, 0.145),
             location=(0.0, -4.86, 0.64), bevel=0.008,
             mat_name="chassis_dark_steel", col=col, parent=root)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_beam(f"Trailer_RearBumper_Stay_{side}",
                  (sgn * S.TRL_FRAME_HW, -4.82, 0.92), (sgn * S.TRL_FRAME_HW, -4.85, 0.65),
                  width=0.08, height=0.08, mat_name="chassis_cast_iron", col=col, parent=root)

        # МНОГОСЕКЦИОННЫЙ ЕВРОПЕЙСКИЙ ЗАДНИЙ ФОНАРЬ ПРИЦЕПА С КРАСНЫМ ТРЕУГОЛЬНЫМ КАТАФОТОМ!
        make_box(f"Trailer_TailLight_Body_{side}", size=(0.38, 0.085, 0.132),
                 location=(sgn * 0.84, -4.89, 0.64), bevel=0.008,
                 mat_name="cab_frame_dark", col=col, parent=root)
        # Красный стоп/габарит (внутри), белый задний ход, оранжевый поворотник (снаружи)
        make_box(f"Trailer_TailLight_Red_{side}", size=(0.115, 0.016, 0.105),
                 location=(sgn * 0.72, -4.932, 0.64), mat_name="taillight_red", col=col, parent=root)
        make_box(f"Trailer_TailLight_Clear_{side}", size=(0.068, 0.016, 0.105),
                 location=(sgn * 0.82, -4.932, 0.64), mat_name="taillight_clear", col=col, parent=root)
        make_box(f"Trailer_TailLight_Amber_{side}", size=(0.115, 0.016, 0.105),
                 location=(sgn * 0.92, -4.932, 0.64), mat_name="taillight_amber", col=col, parent=root)
        # Обязательный европейский КРАСНЫЙ ТРЕУГОЛЬНЫЙ КАТАФОТ ПРИЦЕПА (ECE R3 Class IIIA!)
        _build_smv_triangle(f"Trailer_RearTriangleReflector_{side}",
                            location=(sgn * 0.56, -4.922, 0.645), facing="-Y", scale=0.38, col=col, parent=root)

    # Зелёный немецкий сельхозномер DS • AG 400 по центру заднего бампера прицепа!
    make_box("Trailer_RearPlate_Holder", size=(0.48, 0.022, 0.130),
             location=(0.0, -4.918, 0.640), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=root)
    make_uv_plate("Trailer_RearPlate_DS_AG_400", width=0.46, height=0.104, thickness=0.008,
                  facing="-Y", location=(0.0, -4.930, 0.645),
                  mat_name="license_plate_agri", col=col, parent=root)
    make_uv_plate("Trailer_RearPlate_FrameText", width=0.44, height=0.022, thickness=0.006,
                  facing="-Y", location=(0.0, -4.929, 0.584),
                  mat_name="plate_holder_drivesim", col=col, parent=root)


def _build_telescopic_tipping_cylinder(root, col):
    """
    4-ступенчатый хромированный телескопический гидроцилиндр опрокидывания кузова!
    Настроен с пивотом кардана и 4 телескопическими ступенями, которыми управляет драйвер open_trunk!
    """
    # Карданная траверса в раме прицепа
    make_box("Trailer_TipCyl_Cradle", size=(S.TRL_FRAME_HW * 2.02, 0.24, 0.12),
             location=(0.0, S.Y_TIP_CYL, S.Z_TIP_CYL_BASE), bevel=0.008,
             mat_name="chassis_cast_iron", col=col, parent=root)
    cyl_piv = make_empty("Trailer_TipCyl_Pivot", location=(0.0, S.Y_TIP_CYL, S.Z_TIP_CYL_BASE),
                         col=col, parent=root, size=0.12)

    # Наружная стальная гильза цилиндра (длина 0.36 м, от Z_local=0 до 0.36)
    make_cylinder("Trailer_TipCyl_OuterBarrel", radius=0.082, depth=0.38, segments=24, axis="Z",
                  location=(0.0, 0.0, 0.19), bevel=0.008,
                  mat_name="chassis_dark_steel", col=col, parent=cyl_piv)
    make_cylinder("Trailer_TipCyl_TopCollar", radius=0.092, depth=0.036, segments=24, axis="Z",
                  location=(0.0, 0.0, 0.37), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=cyl_piv)

    # 4 хромированные телескопические ступени (Stage 1..4), каждая длиной 0.37 м — в сложенном виде все сидят
    # телескопически одна внутри другой, а при open_trunk=1.0 выдвигаются вверх до 1.62 м с перекрытием!
    stage_pivots = []
    radii = [0.068, 0.056, 0.045, 0.035]
    for si, rad in enumerate(radii):
        spiv = make_empty(f"Trailer_TipCyl_Stage{si+1}_Pivot", location=(0.0, 0.0, 0.0),
                          col=col, parent=cyl_piv, size=0.06)
        make_cylinder(f"Trailer_TipCyl_Stage{si+1}", radius=rad, depth=0.38, segments=22, axis="Z",
                      location=(0.0, 0.0, 0.19), bevel=0.004,
                      mat_name="hydraulic_chrome", col=col, parent=spiv)
        if si == 3:
            # Верхняя шаровая пята штока (в закрытом состоянии на Z=0.38 -> мир Z=1.10, входит в гнездо подрамника!)
            make_cylinder("Trailer_TipCyl_TopBall", radius=0.052, depth=0.065, segments=20, axis="Z",
                          location=(0.0, 0.0, 0.39), bevel=0.012,
                          mat_name="forged_steel", col=col, parent=spiv)
        stage_pivots.append(spiv)

    return cyl_piv, stage_pivots


def _build_tipper_bed_and_boards(root, col):
    """
    Красный самосвальный кузов 4.40 x 2.25 x 1.15 м (верх Z=2.25 м, опрокидывание на 38°!),
    откидной задний борт (open_trunk) и 2 маятниковых боковых борта (open_door_RL / RR)!
    """
    piv_w = Vector(S.PIVOT_TRL_TIP)  # (0.0, -4.550, 1.060)
    bed_piv = make_empty("Trailer_Bed_Pivot", location=piv_w, col=col, parent=root, size=0.16)

    # 2 мощных задних шарнира опрокидывания (уши на раме + пальцы на кузове в Y=-4.55, Z=1.06!)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Trailer_TipHinge_FrameLug_{side}", size=(0.12, 0.16, 0.14),
                 location=(sgn * S.TRL_FRAME_HW, S.PIVOT_TRL_TIP[1], S.PIVOT_TRL_TIP[2] - 0.02),
                 bevel=0.008, mat_name="chassis_cast_iron", col=col, parent=root)
        make_cylinder(f"Trailer_TipHinge_Pin_{side}", radius=0.024, depth=0.16, segments=16, axis="X",
                      location=(sgn * S.TRL_FRAME_HW, 0.0, 0.0),
                      mat_name="machined_steel", col=col, parent=bed_piv)

    y_mid_l = 0.5 * (S.Y_TRL_BED_FRONT + S.Y_TRL_BED_REAR) - piv_w.y   # -2.72 - (-4.55) = +1.83
    z_flr_l = S.Z_TRL_FLOOR - piv_w.z                                  # 1.10 - 1.06 = +0.04
    hw = S.TRL_BED_HALF_W                                              # 1.125

    # 1. ПОДКРЕПЛЯЮЩИЙ ПОДУРАМНИК КУЗОВА И РИФЛЁНОЕ СТАЛЬНОЕ ДНО ПЛАТФОРМЫ (4.40 x 2.25 м)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Trailer_BedSubframe_{side}", size=(0.095, S.TRL_BED_LEN - 0.14, 0.075),
                 location=(sgn * S.TRL_FRAME_HW, y_mid_l, z_flr_l - 0.045), bevel=0.005,
                 mat_name="chassis_dark_steel", col=col, parent=bed_piv)
    # Шаровое гнездо под верхний шток гидроцилиндра опрокидывания (в Y_TIP_CYL = -2.55!)
    make_box("Trailer_Bed_CylSocket", size=(0.98, 0.24, 0.09),
             location=(0.0, S.Y_TIP_CYL - piv_w.y, z_flr_l - 0.04), bevel=0.008,
             mat_name="chassis_cast_iron", col=col, parent=bed_piv)

    # Главная стальная платформа-дно кузова
    make_box("Trailer_Bed_SteelFloor", size=(S.TRL_BED_W, S.TRL_BED_LEN, 0.068),
             location=(0.0, y_mid_l, z_flr_l), bevel=0.006,
             mat_name="trailer_floor_steel", col=col, parent=bed_piv)
    # 7 поперечных рёбер снизу платформы
    for bi in range(7):
        by = (S.Y_TRL_BED_FRONT - 0.25 - bi * 0.65) - piv_w.y
        make_box(f"Trailer_Bed_UnderRib_{bi+1}", size=(S.TRL_BED_W - 0.08, 0.055, 0.055),
                 location=(0.0, by, z_flr_l - 0.045), mat_name="chassis_dark_steel", col=col, parent=bed_piv)

    # 4 массивные угловые стойки-колонны кузова (держат передний, боковые и задний борта!)
    z_post_c = z_flr_l + S.TRL_WALL_H * 0.5
    for y_p, ytag in ((S.Y_TRL_BED_FRONT - 0.03, "F"), (S.Y_TRL_BED_REAR + 0.03, "R")):
        for sgn, stag in ((-1, "L"), (1, "R")):
            make_box(f"Trailer_Bed_CornerPost_{ytag}{stag}", size=(0.072, 0.072, S.TRL_WALL_H + 0.04),
                     location=(sgn * (hw - 0.030), y_p - piv_w.y, z_post_c), bevel=0.006,
                     mat_name="chassis_dark_steel", col=col, parent=bed_piv)

    # 2. ПЕРЕДНИЙ БОРТ КУЗОВА (Y=-0.520) + ОБЗОРНАЯ СЕТКА + ЛЕСТНИЦА ПОДЪЁМА!
    y_fr_l = (S.Y_TRL_BED_FRONT - 0.028) - piv_w.y
    # Нижний и средний красные ярусы переднего борта
    make_box("Trailer_FrontBoard_Low", size=(S.TRL_BED_W - 0.04, 0.058, 0.72),
             location=(0.0, y_fr_l, z_flr_l + 0.36), bevel=0.006,
             mat_name="paint_trailer_red", col=col, parent=bed_piv)
    # Боковые верхние сегменты переднего борта слева и справа от обзорного сетчатого окна
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Trailer_FrontBoard_UpSide_{side}", size=(0.64, 0.058, 0.43),
                 location=(sgn * 0.78, y_fr_l, z_flr_l + 0.935), bevel=0.006,
                 mat_name="paint_trailer_red", col=col, parent=bed_piv)
    # Верхняя балка над обзорным окном + решётка-прутья обзорного окна (тракторист видит загрузку!)
    make_box("Trailer_FrontBoard_TopRail", size=(S.TRL_BED_W, 0.068, 0.072),
             location=(0.0, y_fr_l, z_flr_l + S.TRL_WALL_H - 0.032), bevel=0.006,
             mat_name="chassis_dark_steel", col=col, parent=bed_piv)
    for vi in range(7):
        vx = -0.42 + vi * 0.14
        make_box(f"Trailer_FrontMesh_Vert_{vi+1}", size=(0.012, 0.016, 0.38),
                 location=(vx, y_fr_l, z_flr_l + 0.91), mat_name="chassis_dark_steel", col=col, parent=bed_piv)
    for hi in range(3):
        hz = z_flr_l + 0.79 + hi * 0.11
        make_box(f"Trailer_FrontMesh_Horz_{hi+1}", size=(0.94, 0.016, 0.012),
                 location=(0.0, y_fr_l, hz), mat_name="chassis_dark_steel", col=col, parent=bed_piv)
    # Лестница доступа на переднем борту справа (чтобы заглянуть в кузов!)
    for sx in (0.46, 0.76):
        make_box(f"Trailer_FrontLadder_Rail_{'L' if sx < 0.6 else 'R'}", size=(0.026, 0.040, 1.06),
                 location=(sx, y_fr_l + 0.055, z_flr_l + 0.56), bevel=0.003,
                 mat_name="chassis_dark_steel", col=col, parent=bed_piv)
    for ri in range(4):
        make_box(f"Trailer_FrontLadder_Rung_{ri+1}", size=(0.30, 0.026, 0.024),
                 location=(0.61, y_fr_l + 0.058, z_flr_l + 0.18 + ri * 0.26), bevel=0.003,
                 mat_name="step_checker_steel", col=col, parent=bed_piv)

    # 3. 2 МАЯТНИКОВЫХ БОКОВЫХ БОРТА КУЗОВА (open_door_RL / open_door_RR!) + ДЕКОЛИ DriveSim.org · DriveSim Agri!
    side_pivots = {}
    for sgn, tag in ((-1, "RL"), (1, "RR")):
        spiv_w = Vector(S.PIVOT_SIDE_RL if sgn < 0 else S.PIVOT_SIDE_RR)
        spiv = make_empty(f"Trailer_SideBoard_{tag}_Pivot", location=spiv_w - piv_w,
                          col=col, parent=bed_piv, size=0.12)
        side_pivots[f"Door_{tag}"] = spiv

        # Верхняя труба-ось петли (связывает борт с угловыми колоннами кузова!)
        make_cylinder(f"Trailer_SideHingeBar_{tag}", radius=0.022, depth=S.TRL_BED_LEN - 0.06, segments=14, axis="Y",
                      location=(0.0, 0.0, 0.0), mat_name="chassis_dark_steel", col=col, parent=spiv)

        # Двухъярусный профилированный красный стальной борт (высота 1.13 м вниз от петли!)
        # Верхний ярус (высота 0.54 м) + нижний ярус (высота 0.56 м) с разделяющей полосой-замком!
        make_box(f"Trailer_SideBoard_Upper_{tag}", size=(0.054, S.TRL_BED_LEN - 0.11, 0.535),
                 location=(0.0, 0.0, -0.285), bevel=0.006,
                 mat_name="paint_trailer_red", col=col, parent=spiv)
        make_box(f"Trailer_SideBoard_Lower_{tag}", size=(0.058, S.TRL_BED_LEN - 0.11, 0.555),
                 location=(0.0, 0.0, -0.845), bevel=0.006,
                 mat_name="paint_trailer_red", col=col, parent=spiv)
        # Горизонтальные профильные рёбра жёсткости и стык 2 ярусов (тёмно-серый металл)
        for rz, rtag in ((-0.02, "Top"), (-0.56, "Mid"), (-1.11, "Bot")):
            make_box(f"Trailer_SideRail_{tag}_{rtag}", size=(0.072, S.TRL_BED_LEN - 0.10, 0.044),
                     location=(sgn * 0.006, 0.0, rz), bevel=0.004,
                     mat_name="chassis_dark_steel", col=col, parent=spiv)
        # 5 вертикальных силовых стоек-профилей на каждом боковом борту!
        for pi in range(5):
            py = -1.68 + pi * 0.84
            make_box(f"Trailer_SideRib_{tag}_{pi+1}", size=(0.078, 0.052, 1.12),
                     location=(sgn * 0.008, py, -0.565), bevel=0.004,
                     mat_name="chassis_dark_steel", col=col, parent=spiv)
            # Нижний замок-защёлка борта
            make_box(f"Trailer_SideLatch_{tag}_{pi+1}", size=(0.048, 0.036, 0.088),
                     location=(sgn * 0.036, py, -1.11), bevel=0.004,
                     mat_name="machined_steel", col=col, parent=spiv)

        # Боковые оранжевые габаритные фонарики-катафоты вдоль нижней кромки борта
        for mi, my in enumerate((-1.55, 0.0, 1.55)):
            make_box(f"Trailer_SideMarker_{tag}_{mi+1}", size=(0.018, 0.095, 0.036),
                     location=(sgn * 0.040, my, -1.11), bevel=0.003,
                     mat_name="taillight_amber", col=col, parent=spiv)

        # КРУПНАЯ КОНТРАСТНАЯ ФИРМЕННАЯ НАДПИСЬ "DriveSim.org · DriveSim Agri" ПО ВСЕМУ БОРТУ ПРИЦЕПА!
        make_uv_plate(f"Trailer_SideDecal_Banner_{tag}", width=2.95, height=0.46, thickness=0.010,
                      facing="+X" if sgn > 0 else "-X",
                      location=(sgn * 0.047, 0.0, -0.29),
                      mat_name="decal_agri_banner", col=col, parent=spiv)

    # 4. ЗАДНИЙ ОТКИДНОЙ БОРТ ПРИЦЕПА (Trailer_Tailgate_Pivot — открывается вместе с опрокидыванием open_trunk!)
    gpiv_w = Vector(S.PIVOT_TRL_GATE)  # (0.0, -4.895, 2.220)
    gate_piv = make_empty("Trailer_Tailgate_Pivot", location=gpiv_w - piv_w,
                          col=col, parent=bed_piv, size=0.14)

    # Верхняя труба-ось петель заднего борта (соединяет задние угловые стойки!)
    make_cylinder("Trailer_Tailgate_HingeBar", radius=0.024, depth=S.TRL_BED_W - 0.04, segments=16, axis="X",
                  location=(0.0, 0.0, 0.0), mat_name="chassis_dark_steel", col=col, parent=gate_piv)
    # 2-ярусный красный задний борт
    make_box("Trailer_Tailgate_Upper", size=(S.TRL_BED_W - 0.11, 0.056, 0.535),
             location=(0.0, 0.0, -0.285), bevel=0.006,
             mat_name="paint_trailer_red", col=col, parent=gate_piv)
    make_box("Trailer_Tailgate_Lower", size=(S.TRL_BED_W - 0.11, 0.058, 0.555),
             location=(0.0, 0.0, -0.845), bevel=0.006,
             mat_name="paint_trailer_red", col=col, parent=gate_piv)
    # Профильные горизонтальные и вертикальные рёбра заднего борта
    for rz, rtag in ((-0.02, "Top"), (-0.56, "Mid"), (-1.11, "Bot")):
        make_box(f"Trailer_Tailgate_Rail_{rtag}", size=(S.TRL_BED_W - 0.10, 0.072, 0.046),
                 location=(0.0, -0.006, rz), bevel=0.004,
                 mat_name="chassis_dark_steel", col=col, parent=gate_piv)
    for rx in (-0.72, -0.26, 0.26, 0.72):
        make_box(f"Trailer_Tailgate_Rib_{int(rx*100)}", size=(0.048, 0.076, 1.12),
                 location=(rx, -0.008, -0.565), bevel=0.004,
                 mat_name="chassis_dark_steel", col=col, parent=gate_piv)

    # Аутентичный зерновой шибер-заслонка (Kornschieber) с рычагом по центру внизу заднего борта!
    make_box("Trailer_GrainChute_Frame", size=(0.38, 0.045, 0.32),
             location=(0.0, -0.042, -0.90), bevel=0.004,
             mat_name="chassis_dark_steel", col=col, parent=gate_piv)
    make_box("Trailer_GrainChute_Gate", size=(0.30, 0.018, 0.24),
             location=(0.0, -0.062, -0.90), bevel=0.003,
             mat_name="machined_steel", col=col, parent=gate_piv)
    make_rod("Trailer_GrainChute_Lever", (0.0, -0.065, -0.78), (0.24, -0.085, -0.64),
             radius=0.010, segments=10, mat_name="scv_red", col=col, parent=gate_piv)

    # КРУПНАЯ КОНТРАСТНАЯ ФИРМЕННАЯ НАДПИСЬ "DriveSim.org · DriveSim Agri" ПО ЦЕНТРУ ВЕРХНЕГО ЯРУСА СЗАДИ!
    make_uv_plate("Trailer_Rear_Banner", width=1.68, height=0.30, thickness=0.010,
                  facing="-Y", location=(0.0, -0.044, -0.29),
                  mat_name="decal_agri_banner", col=col, parent=gate_piv)

    # ОРАНЖЕВО-КРАСНЫЙ ТРЕУГОЛЬНИК ТИХОХОДНОГО ТС (SMV) СЛЕВА + КРУГЛЫЙ ЗНАК "40" СПРАВА В НИЖНЕМ ЯРУСЕ!
    _build_smv_triangle("Trailer_Tailgate_SMV", location=(-0.56, -0.046, -0.84),
                        facing="-Y", scale=0.92, col=col, parent=gate_piv)
    make_cylinder("Trailer_Sign40_Back", radius=0.125, depth=0.012, segments=28, axis="Y",
                  location=(0.56, -0.042, -0.84), mat_name="chassis_dark_steel", col=col, parent=gate_piv)
    make_uv_plate("Trailer_Sign40_Face", width=0.24, height=0.24, thickness=0.008,
                  facing="-Y", location=(0.56, -0.049, -0.84),
                  mat_name="speed_sign_40", col=col, parent=gate_piv)
    # Красно-оранжевые габаритные полосы по углам заднего борта
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Trailer_WarnStripe_{side}", size=(0.12, 0.016, 0.24),
                 location=(sgn * 0.96, -0.044, -0.84), bevel=0.002,
                 mat_name="smv_orange", col=col, parent=gate_piv)

    return bed_piv, gate_piv, side_pivots


def build_trailer(root):
    """Собирает полный двухосный самосвальный сельхозприцеп и возвращает пивоты для драйверов."""
    col = get_or_create_collection("05_Trailer_2Axle_Tipper")
    _build_drawbar_and_hoses(root, col)
    _build_chassis_turntable_and_axles(root, col)
    cyl_piv, stage_pivots = _build_telescopic_tipping_cylinder(root, col)
    bed_piv, gate_piv, side_pivots = _build_tipper_bed_and_boards(root, col)

    pivots = {
        "Trailer_Bed": bed_piv,
        "Trailer_Tailgate": gate_piv,
        "Trailer_TipCyl": cyl_piv,
        "Trailer_TipStages": stage_pivots,
    }
    pivots.update(side_pivots)
    return pivots
