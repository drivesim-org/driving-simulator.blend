# -*- coding: utf-8 -*-
"""
Открытый кокпит оператора ROPS вилочного погрузчика 2.5 т (`generic_forklift`, DS-FL25)
для видов `10_cockpit.jpg`, `11_door_card.jpg` и `12_seats_salon.jpg`:
- компактный 3-спицевый руль (Ø0.32 м) с шаром-крутилкой (spinner knob) для управления одной рукой;
- наклонная рулевая колонка с подрулевым рычагом F-N-R, замком зажигания с ключом и приборной панелью
  (ЖК-моточасы 02847.4 h, индикаторы, датчики ОЖ/дизеля) + табличка Load Chart 2500 kg;
- 3-рычажный блок управления гидравликой справа (Подъём / Наклон / Боковое смещение) с пыльниками;
- 2 педали гидростата (Вперёд/Назад) + педаль инчинга/тормоза + рычаг стояночного тормоза слева;
- эргономичное подвесное кресло с резиновой гармошкой подвески, подлокотниками и оранжевым
  инерционным ремнём безопасности (ЗАКРЕПЛЕНО НА `Hood_Seat_Pivot` — откидывается вместе с капотом!);
- поручень входа на левой стойке A ROPS + задний поручень с кнопкой клаксона на правой стойке C!
"""

import math
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty,
    make_box, make_beam, make_rod, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, make_uv_plate,
)


def _build_steering_and_dash(col, root):
    """Строит приборную панель, рулевую колонку, руль с шаром-крутилкой, рычаги гидравлики и педали."""
    # 1. КОЗЫРЁК И ПРИБОРНАЯ ПАНЕЛЬ НА ПЕРЕДНЕМ ЩИТКЕ (Y = +0.02 .. +0.20, Z = 1.15)
    make_box("Cockpit_DashPod_Housing", size=(0.56, 0.14, 0.165),
             location=(0.0, +0.125, 1.215), rotation=(math.radians(-30.0), 0.0, 0.0), bevel=0.014,
             mat_name="interior_dash_dark", col=col, parent=root)
    # Яркий экран приборной панели (моточасы 02847.4 h, датчики ОЖ и дизеля, контрольные лампы!)
    # Вынесен строго на лицевую плоскость козырька (rot_x=-30° -> dy=-0.064, dz=+0.037 от центра корпуса)!
    make_uv_plate("Cockpit_GaugeCluster_Screen", width=0.40, height=0.142, thickness=0.008,
                  facing="-Y", location=(-0.02, +0.060, 1.252), rotation=(math.radians(-30.0), 0.0, 0.0),
                  mat_name="gauge_cluster_forklift", col=col, parent=root)
    # Табличка диаграммы грузоподъёмности (Load Chart 2500 kg) справа на щитке!
    make_uv_plate("Cockpit_LoadChart_Plate", width=0.145, height=0.095, thickness=0.006,
                  facing="-Y", location=(+0.26, +0.022, 1.07), rotation=(math.radians(-18.0), 0.0, 0.0),
                  mat_name="load_chart_plate", col=col, parent=root)

    # 2. НАКЛОННАЯ РУЛЕВАЯ КОЛОНКА И КОМПАКТНЫЙ РУЛЬ С ШАРОМ-КРУТИЛКОЙ!
    p_col_bot = Vector((-0.03, +0.12, 0.62))
    p_col_top = Vector((-0.03, -0.11, 1.25))
    col_dir = (p_col_top - p_col_bot).normalized()
    # Поворот рулевой колонки вокруг X (наклон назад к оператору на ~20°)
    col_tilt_x = math.atan2(p_col_bot.y - p_col_top.y, p_col_top.z - p_col_bot.z)  # ~+0.35 рад (+20°)

    make_beam("Steering_Column_Shroud", p_col_bot, p_col_top - col_dir * 0.03,
              width=0.095, height=0.105, bevel=0.014,
              mat_name="interior_dash_dark", col=col, parent=root)
    # Стальной рулевой вал, физически соединяющий колонку со ступицей руля!
    make_rod("Steering_Column_Shaft", p_col_bot, p_col_top + col_dir * 0.025,
             radius=0.016, segments=14, mat_name="machined_steel", col=col, parent=root)
    # Рычажок регулировки наклона рулевой колонки + замок зажигания с ключом!
    make_rod("Steering_TiltLever", (-0.08, +0.02, 0.96), (-0.15, -0.02, 0.99),
             radius=0.007, segments=10, mat_name="chrome", col=col, parent=root)
    make_cylinder("Cockpit_IgnitionSwitch", radius=0.016, depth=0.028, segments=14, axis="X",
                  location=(+0.032, -0.03, 1.12), mat_name="chrome", col=col, parent=root)
    make_box("Cockpit_IgnitionKey", size=(0.042, 0.006, 0.024),
             location=(+0.062, -0.03, 1.12), bevel=0.002,
             mat_name="trim_black_matte", col=col, parent=root)

    # Подрулевой рычаг реверса хода F-N-R (слева на колонке) и переключатель света/поворотов (справа)
    make_rod("Cockpit_FNR_Stalk", (-0.07, -0.08, 1.19), (-0.21, -0.09, 1.22),
             radius=0.0065, segments=10, mat_name="trim_black_matte", col=col, parent=root)
    make_box("Cockpit_FNR_Paddle", size=(0.045, 0.022, 0.030),
             location=(-0.22, -0.09, 1.225), bevel=0.004,
             mat_name="safety_yellow", col=col, parent=root)
    make_rod("Cockpit_TurnStalk", (+0.02, -0.08, 1.19), (+0.14, -0.09, 1.21),
             radius=0.006, segments=10, mat_name="trim_black_matte", col=col, parent=root)

    # Пивот руля (вращается вокруг своей локальной оси Z = ось рулевого вала от steer_angle_deg!)
    sw_mount = make_empty("SteeringWheel_MountTilt", location=p_col_top,
                          rotation=(col_tilt_x, 0.0, 0.0), col=col, parent=root, size=0.06)
    sw_piv = make_empty("SteeringWheel_Pivot", location=(0.0, 0.0, 0.0),
                        col=col, parent=sw_mount, size=0.07)

    # Ступица руля с центральной кнопкой звукового сигнала
    make_cylinder("SteeringWheel_Hub", radius=0.056, depth=0.058, segments=22, axis="Z",
                  location=(0.0, 0.0, +0.015), bevel=0.008,
                  mat_name="trim_black_matte", col=col, parent=sw_piv)
    make_cylinder("SteeringWheel_HornRing", radius=0.036, depth=0.012, segments=20, axis="Z",
                  location=(0.0, 0.0, +0.046), bevel=0.003,
                  mat_name="paint_logistics_amber", col=col, parent=sw_piv)
    # 3 спицы руля
    r_sw = 0.160  # компактный руль погрузчика Ø0.32 м!
    for ang_deg in (210.0, 330.0, 90.0):
        ang = math.radians(ang_deg)
        make_beam(f"SteeringWheel_Spoke_{int(ang_deg)}",
                  (0.0, 0.0, +0.020), (r_sw * math.cos(ang), r_sw * math.sin(ang), +0.044),
                  width=0.024, height=0.018, bevel=0.004,
                  mat_name="interior_grey_plastic", col=col, parent=sw_piv)
    # Обод руля (толстый прорезиненный тор из 32 сегментов)
    pts_rim = [(r_sw * math.cos(2.0 * math.pi * k / 32), r_sw * math.sin(2.0 * math.pi * k / 32), +0.046)
               for k in range(32)]
    make_tube_along_points("SteeringWheel_Rim", pts_rim, radius=0.016, segments=12, samples=36,
                           closed=True, mat_name="rubber_black", col=col, parent=sw_piv)

    # КУЛЬТОВЫЙ ШАР-КРУТИЛКА (SPINNER KNOB) НА ОБОДЕ РУЛЯ ДЛЯ УПРАВЛЕНИЯ ОДНОЙ РУКОЙ!
    ak = math.radians(135.0)
    kx, ky = r_sw * math.cos(ak), r_sw * math.sin(ak)
    make_cylinder("SteeringWheel_SpinnerClamp", radius=0.020, depth=0.032, segments=14, axis="Z",
                  location=(kx, ky, +0.056), mat_name="chassis_dark_steel", col=col, parent=sw_piv)
    make_cylinder("SteeringWheel_SpinnerKnob", radius=0.026, r_top=0.022, depth=0.046, segments=18, axis="Z",
                  location=(kx, ky, +0.090), bevel=0.010,
                  mat_name="trim_black_matte", col=col, parent=sw_piv)
    make_cylinder("SteeringWheel_SpinnerCap", radius=0.015, depth=0.006, segments=16, axis="Z",
                  location=(kx, ky, +0.114), mat_name="paint_logistics_amber", col=col, parent=sw_piv)

    # 3. 3-РЫЧАЖНЫЙ БЛОК ГИДРАВЛИКИ СПРАВА (ПОДЪЁМ / НАКЛОН / БОКОВОЕ СМЕЩЕНИЕ)!
    make_box("HydLevers_ConsoleBox", size=(0.20, 0.16, 0.24),
             location=(+0.275, -0.02, 0.99), bevel=0.012,
             mat_name="interior_dash_dark", col=col, parent=root)
    # 3 рычага с резиновыми пыльниками, хромированными штоками и цветными набалдашниками!
    lever_specs = [
        (+0.215, "Lift",      "lever_red",    -10.0),
        (+0.275, "Tilt",      "lever_yellow", -6.0),
        (+0.335, "Sideshift", "lever_blue",   -2.0),
    ]
    for lx, ltag, lmat, pitch_deg in lever_specs:
        # Гофрированный резиновый пыльник основания рычага
        make_cylinder(f"HydLever_Boot_{ltag}", radius=0.022, r_top=0.012, depth=0.048, segments=14, axis="Z",
                      location=(lx, -0.02, 1.125), bevel=0.003,
                      mat_name="rubber_black", col=col, parent=root)
        dy_top = -0.18 * math.sin(math.radians(-pitch_deg))
        p0 = (lx, -0.02, 1.135)
        p1 = (lx, -0.02 + dy_top, 1.295)
        make_rod(f"HydLever_Shaft_{ltag}", p0, p1, radius=0.0065, segments=10,
                 mat_name="chrome", col=col, parent=root)
        # Эргономичная рукоятка рычага + верхняя цветовая вставка
        make_cylinder(f"HydLever_Knob_{ltag}", radius=0.017, r_top=0.020, depth=0.062, segments=16, axis="Z",
                      location=(p1[0], p1[1], p1[2] + 0.025), rotation=(math.radians(pitch_deg), 0.0, 0.0),
                      bevel=0.006, mat_name="trim_black_matte", col=col, parent=root)
        make_cylinder(f"HydLever_Cap_{ltag}", radius=0.015, depth=0.010, segments=16, axis="Z",
                      location=(p1[0], p1[1] - 0.003, p1[2] + 0.056), rotation=(math.radians(pitch_deg), 0.0, 0.0),
                      bevel=0.002, mat_name=lmat, col=col, parent=root)

    # 4. ПОЛИК КАБИНЫ, 2 ПЕДАЛИ ГИДРОСТАТА (ВПЕРЁД / НАЗАД), ПЕДАЛЬ ТОРМОЗА И СТОЯНОЧНЫЙ ТОРМОЗ!
    make_box("Cockpit_FloorRubberMat", size=(0.68, 0.36, 0.012),
             location=(0.0, -0.04, S.Z_FLOOR + 0.005), bevel=0.003,
             mat_name="floor_rubber_mat", col=col, parent=root, box_uv_scale=3.0)

    # 2 педали гидростатического привода справа (Вперёд + Назад) + широкая педаль тормоза/инчинга слева!
    pedal_specs = [
        (-0.15, "BrakeInching", 0.095, 0.085, "rubber_black"),
        (+0.07, "HydroFwd",     0.068, 0.135, "rubber_black"),
        (+0.18, "HydroRev",     0.068, 0.135, "rubber_black"),
    ]
    for px, ptag, pw, pl, pmat in pedal_specs:
        make_beam(f"Pedal_Arm_{ptag}", (px, +0.16, 0.64), (px, +0.03, 0.56),
                  width=0.018, height=0.014, mat_name="chassis_dark_steel", col=col, parent=root)
        make_box(f"Pedal_Pad_{ptag}", size=(pw, pl, 0.018),
                 location=(px, +0.02, 0.565), rotation=(math.radians(38.0), 0.0, 0.0), bevel=0.004,
                 mat_name=pmat, col=col, parent=root)

    # РЫЧАГ СТОЯНОЧНОГО ТОРМОЗА (РУЧНИК С ТРЕЩОТКОЙ И КРАСНОЙ КНОПКОЙ СЛЕВА НА ЩИТКЕ!)
    make_box("ParkingBrake_BaseBracket", size=(0.055, 0.095, 0.14),
             location=(-0.34, +0.04, 0.96), bevel=0.006,
             mat_name="chassis_dark_steel", col=col, parent=root)
    make_rod("ParkingBrake_LeverArm", (-0.34, +0.04, 0.99), (-0.34, -0.08, 1.15),
             radius=0.010, segments=12, mat_name="forged_steel", col=col, parent=root)
    make_cylinder("ParkingBrake_Grip", radius=0.017, depth=0.105, segments=16, axis="Z",
                  location=(-0.34, -0.10, 1.175), rotation=(math.radians(36.0), 0.0, 0.0), bevel=0.005,
                  mat_name="trim_black_matte", col=col, parent=root)
    make_cylinder("ParkingBrake_ReleaseBtn", radius=0.009, depth=0.022, segments=12, axis="Z",
                  location=(-0.34, -0.135, 1.22), rotation=(math.radians(36.0), 0.0, 0.0),
                  mat_name="lever_red", col=col, parent=root)

    return sw_piv


def _build_suspended_seat_on_hood(col, hood_piv):
    """
    Строит эргономичное подвесное кресло оператора с амортизационной гармошкой,
    подлокотниками и оранжевым инерционным ремнём безопасности.
    ПРИВЯЗАНО к `Hood_Seat_Pivot` -> откидывается назад вместе с капотом на 65°!
    """
    # Локальные координаты относительно Hood_Seat_Pivot (мир: Y=-0.940, Z=0.940)
    # Центр кресла на Y_local = +0.36 (мир Y = -0.58, ровно по центру кабины ROPS!)
    yc = +0.36
    # 1. Стальные салазки + резиновая защитная гармошка подвески кресла (Z_local = +0.015 .. +0.125)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Seat_SlideRail_{side}", size=(0.032, 0.36, 0.024),
                 location=(sgn * 0.16, yc, +0.024), bevel=0.003,
                 mat_name="chassis_dark_steel", col=col, parent=hood_piv)
    for k in range(3):
        make_box(f"Seat_SuspensionAccordion_{k+1}", size=(0.31 - (k % 2) * 0.022, 0.30 - (k % 2) * 0.022, 0.034),
                 location=(0.0, yc, +0.052 + k * 0.028), bevel=0.006,
                 mat_name="rubber_black", col=col, parent=hood_piv)
    # Ручка настройки жёсткости подвески под вес оператора спереди
    make_cylinder("Seat_WeightAdjustKnob", radius=0.022, depth=0.045, segments=14, axis="Y",
                  location=(0.0, yc + 0.17, +0.075), bevel=0.004,
                  mat_name="safety_yellow", col=col, parent=hood_piv)

    # 2. Эргономичная подушка сиденья + боковые валики поддержки
    make_box("Seat_PanShell", size=(0.46, 0.44, 0.032),
             location=(0.0, yc + 0.02, +0.135), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=hood_piv)
    make_box("Seat_Cushion_Center", size=(0.34, 0.42, 0.082),
             location=(0.0, yc + 0.03, +0.180), bevel=0.020,
             mat_name="seat_fabric", col=col, parent=hood_piv, box_uv_scale=2.2)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Seat_Cushion_Bolster_{side}", size=(0.095, 0.42, 0.105),
                 location=(sgn * 0.195, yc + 0.02, +0.195), rotation=(0.0, sgn * math.radians(-12.0), 0.0),
                 bevel=0.022, mat_name="seat_bolster_dark", col=col, parent=hood_piv)

    # 3. Высокая профилированная спинка кресла + карман для документов сзади!
    make_box("Seat_Backrest_Shell", size=(0.45, 0.055, 0.44),
             location=(0.0, yc - 0.185, +0.405), rotation=(math.radians(-12.0), 0.0, 0.0), bevel=0.016,
             mat_name="trim_black_matte", col=col, parent=hood_piv)
    make_box("Seat_Backrest_Center", size=(0.32, 0.068, 0.40),
             location=(0.0, yc - 0.155, +0.405), rotation=(math.radians(-12.0), 0.0, 0.0), bevel=0.018,
             mat_name="seat_fabric", col=col, parent=hood_piv, box_uv_scale=2.2)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Seat_Backrest_Bolster_{side}", size=(0.088, 0.088, 0.39),
                 location=(sgn * 0.188, yc - 0.145, +0.400),
                 rotation=(math.radians(-12.0), 0.0, sgn * math.radians(16.0)), bevel=0.020,
                 mat_name="seat_bolster_dark", col=col, parent=hood_piv)
    # Держатель для складских документов на тыльной стороне спинки
    make_box("Seat_DocumentPocket", size=(0.24, 0.036, 0.22),
             location=(0.0, yc - 0.225, +0.41), rotation=(math.radians(-12.0), 0.0, 0.0), bevel=0.006,
             mat_name="interior_grey_plastic", col=col, parent=hood_piv)

    # Эргономичный правый подлокотник-опора для кисти у рычагов гидравлики + левый защитный поручень-боковина
    for sgn, side in ((-1, "L"), (1, "R")):
        make_beam(f"Seat_Armrest_Bracket_{side}",
                  (sgn * 0.23, yc - 0.13, +0.26), (sgn * 0.265, yc - 0.05, +0.34),
                  width=0.024, height=0.028, mat_name="chassis_dark_steel", col=col, parent=hood_piv)
        make_box(f"Seat_Armrest_Pad_{side}", size=(0.068, 0.26, 0.045),
                 location=(sgn * 0.265, yc + 0.04, +0.355), bevel=0.012,
                 mat_name="seat_bolster_dark", col=col, parent=hood_piv)

    # 4. ОРАНЖЕВЫЙ ИНЕРЦИОННЫЙ РЕМЕНЬ БЕЗОПАСНОСТИ (КАТУШКА + ЛЕНТА + ЗАМОК-ПРЯЖКА)!
    # Катушка слева на каркасе сиденья
    make_cylinder("Seatbelt_Retractor_L", radius=0.032, depth=0.045, segments=16, axis="X",
                  location=(-0.245, yc - 0.08, +0.165), bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=hood_piv)
    # Замок ремня с красной кнопкой справа
    make_beam("Seatbelt_BuckleStalk_R", (+0.235, yc - 0.06, +0.145), (+0.245, yc + 0.01, +0.225),
              width=0.016, height=0.024, mat_name="chassis_dark_steel", col=col, parent=hood_piv)
    make_box("Seatbelt_BuckleHead_R", size=(0.028, 0.052, 0.048),
             location=(+0.245, yc + 0.02, +0.242), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=hood_piv)
    make_box("Seatbelt_BuckleButton_R", size=(0.024, 0.020, 0.018),
             location=(+0.245, yc + 0.042, +0.258), bevel=0.002,
             mat_name="lever_red", col=col, parent=hood_piv)
    # Ярко-оранжевая поясная лента ремня безопасности, перекинутая по подушке от катушки к замку!
    pts_belt = [
        (-0.240, yc - 0.08, +0.175),
        (-0.235, yc - 0.01, +0.235),
        (-0.110, yc + 0.02, +0.235),
        (+0.110, yc + 0.02, +0.235),
        (+0.238, yc + 0.02, +0.240),
    ]
    make_tube_along_points("Seatbelt_Webbing_Orange", pts_belt, radius=0.011, segments=10, samples=22,
                           mat_name="seatbelt_orange", col=col, parent=hood_piv)


def _build_rops_grab_handles(col, root):
    """Строит поручень входа на левой стойке A и задний поручень с кнопкой клаксона на правой стойке C."""
    # 1. ПОРУЧЕНЬ ВХОДА НА ЛЕВОЙ ПЕРЕДНЕЙ СТОЙКЕ A (отлично виден на 11_door_card.jpg!)
    pts_grab_l = [
        (-0.515, +0.225, 1.00),
        (-0.445, +0.220, 1.04),
        (-0.442, +0.195, 1.24),
        (-0.435, +0.125, 1.44),
        (-0.500, +0.130, 1.48),
    ]
    make_tube_along_points("ROPS_EntryGrabHandle_L", pts_grab_l, radius=0.015, segments=14, samples=20,
                           mat_name="trim_black_matte", col=col, parent=root)

    # 2. ЗАДНИЙ ПОРУЧЕНЬ С КНОПКОЙ КЛАКСОНА НА ПРАВОЙ ЗАДНЕЙ СТОЙКЕ C (для движения задним ходом!)
    pts_grab_r = [
        (+0.490, -1.255, 1.38),
        (+0.435, -1.215, 1.41),
        (+0.435, -1.215, 1.62),
        (+0.490, -1.250, 1.65),
    ]
    make_tube_along_points("ROPS_RearGrabHandle_R", pts_grab_r, radius=0.015, segments=14, samples=16,
                           mat_name="trim_black_matte", col=col, parent=root)
    make_cylinder("ROPS_RearHornButton_R", radius=0.014, depth=0.020, segments=14, axis="Z",
                  location=(+0.435, -1.215, 1.645), bevel=0.003,
                  mat_name="safety_yellow", col=col, parent=root)


def build_interior(root, body_pivots):
    """Собирает открытый кокпит ROPS: приборку, руль, рычаги гидравлики, педали, кресло и поручни."""
    col = get_or_create_collection("08_Operator_Cockpit")
    sw_piv = _build_steering_and_dash(col, root)
    _build_suspended_seat_on_hood(col, body_pivots["Hood"])
    _build_rops_grab_handles(col, root)
    return sw_piv
