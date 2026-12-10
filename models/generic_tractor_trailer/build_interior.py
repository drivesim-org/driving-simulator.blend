# -*- coding: utf-8 -*-
"""
Открытый интерьер кабины трактора ROPS (ПОЛНОСТЬЮ БЕЗ СТЁКОЛ!) для `generic_tractor_trailer`
(кадры 10_cockpit.jpg, 11_door_card.jpg, 12_seats_salon.jpg):
- передняя приборная панель трактора с крупным тахометром, зонами ВОМ 540/1000 и счётчиком моточасов;
- 3-спицевый тракторный руль с вращающимся ШАРОМ-КРУТИЛКОЙ (spinner knob, драйвер steer_angle_deg!)
  и подрулевым рычагом реверса F/R;
- напольные педали: сцепление слева, РАЗДЕЛЬНЫЕ спаренные педали левого и правого тормозов L/R
  с откидной соединительной защёлкой, педаль газа и напольная педаль блокировки дифференциала;
- ПОДВЕСНОЕ КРЕСЛО ТРАКТОРИСТА на ножницеобразной подвеске с резиновой гофрой, подлокотниками и ремнём;
- ОТКИДНОЕ ПАССАЖИРСКОЕ СИДЕНЬЕ инструктора на левом внутреннем крыле (с ремнём!);
- ПРАВАЯ КОНСОЛЬ УПРАВЛЕНИЯ: рычаг КПП (1–4), рычаг делителя/диапазонов (L-M-H), жёлтый рычаг ВОМ,
  рычаги глубины 3-точечной навески, 3 цветных рычага гидрораспределителя (SCV), ручной газ и ручник!
"""

import math
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_beam,
    make_cylinder, make_hollow_cylinder, make_rod, make_tube_along_points, make_uv_plate,
)


def _build_dashboard_steering_pedals(root, col):
    """Передняя консоль, приборный щиток с тахометром/моточасами, руль с шаром-крутилкой и раздельные тормоза L/R."""
    z_fl = S.Z_CAB_FLOOR  # 1.320

    # 1. ПЕРЕДНЯЯ ПРИБОРНАЯ КОНСОЛЬ И ТУННЕЛЬ РУЛЕВОЙ КОЛОНКИ (у моторного щита Y = 2.66 .. 2.90)
    make_box("Cab_Dash_LowerPedestal", size=(0.48, 0.30, 0.56),
             location=(0.0, 2.74, z_fl + 0.28), bevel=0.022,
             mat_name="interior_dash_dark", col=col, parent=root)
    # Верхний козырёк приборного щитка трактора (слегка наклонён вверх к трактористу!)
    make_box("Cab_Dash_ClusterPod", size=(0.58, 0.24, 0.26),
             location=(0.0, 2.71, z_fl + 0.68), rotation=(math.radians(-24.0), 0.0, 0.0), bevel=0.022,
             mat_name="interior_dash_dark", col=col, parent=root)
    # ПРИБОРНАЯ ПАНЕЛЬ AG-110 (тахометр с ВОМ 540/1000, моточасы 01428.6 h, спидометр 0..45 — строго на лицевой грани!)
    make_uv_plate("Cab_Dash_GaugeFace", width=0.50, height=0.195, thickness=0.014,
                  facing="-Y", location=(0.0, 2.596, z_fl + 0.728),
                  rotation=(math.radians(-24.0), 0.0, 0.0),
                  mat_name="gauge_cluster_tractor", col=col, parent=root)
    # Боковые полочки-крылья торпедо + замок зажигания + выключатели маячка/4WD/рабочих фар!
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Cab_Dash_SideWing_{tag}", size=(0.42, 0.22, 0.16),
                 location=(sgn * 0.44, 2.78, z_fl + 0.48), bevel=0.018,
                 mat_name="interior_dash_dark", col=col, parent=root)
    # Замок зажигания с ключом и красная кнопка аварийки справа на рулевой колонке
    make_cylinder("Cab_Ignition_Cylinder", radius=0.016, depth=0.036, segments=14, axis="Y",
                  location=(0.15, 2.58, z_fl + 0.52), mat_name="machined_steel", col=col, parent=root)
    make_box("Cab_Ignition_Key", size=(0.008, 0.045, 0.026),
             location=(0.15, 2.55, z_fl + 0.52), bevel=0.002, mat_name="cab_frame_dark", col=col, parent=root)
    for si, (sx, smat) in enumerate([(-0.34, "scv_red"), (-0.30, "scv_yellow"), (-0.26, "scv_blue"), (0.30, "scv_green")]):
        make_box(f"Cab_Dash_Switch_{si+1}", size=(0.024, 0.032, 0.036),
                 location=(sx, 2.67, z_fl + 0.52), bevel=0.003, mat_name=smat, col=col, parent=root)

    # 2. РУЛЕВАЯ КОЛОНКА, ПОДРУЛЕВОЙ РЕВЕРС F/R И 3-СПИЦЕВЫЙ РУЛЬ С ШАРОМ-КРУТИЛКОЙ!
    col_tilt = math.radians(-38.0)  # наклон колонки назад-вверх к трактористу!
    make_cylinder("Cab_SteeringColumn", radius=0.044, depth=0.44, segments=18, axis="Y",
                  location=(0.0, 2.50, z_fl + 0.66), rotation=(col_tilt, 0.0, 0.0),
                  mat_name="cab_frame_dark", col=col, parent=root)
    # Подрулевой рычаг механического/гидравлического РЕВЕРСА (F/N/R Shuttle) слева!
    make_rod("Cab_ShuttleLever_Shaft", (-0.03, 2.46, z_fl + 0.68), (-0.21, 2.44, z_fl + 0.72),
             radius=0.008, segments=10, mat_name="machined_steel", col=col, parent=root)
    make_box("Cab_ShuttleLever_Grip", size=(0.068, 0.028, 0.036),
             location=(-0.22, 2.44, z_fl + 0.72), bevel=0.006,
             mat_name="scv_yellow", col=col, parent=root)
    # Правый подрулевой рычаг поворотников/света
    make_rod("Cab_TurnStalk_Shaft", (0.03, 2.46, z_fl + 0.68), (0.19, 2.45, z_fl + 0.71),
             radius=0.007, segments=10, mat_name="cab_frame_dark", col=col, parent=root)

    # Пивот руля (вращается вокруг локальной оси Y от драйвера steer_angle_deg!)
    sw_piv = make_empty("Cab_SteeringWheel_Pivot", location=(0.0, 2.34, z_fl + 0.79),
                        rotation=(col_tilt, 0.0, 0.0), col=col, parent=root, size=0.10)
    # Центральная ступица руля + эмблема
    make_cylinder("SW_CenterHub", radius=0.068, depth=0.056, segments=22, axis="Y",
                  location=(0.0, 0.0, 0.0), bevel=0.010, mat_name="interior_dash_dark", col=col, parent=sw_piv)
    make_cylinder("SW_CenterCap", radius=0.034, depth=0.014, segments=20, axis="Y",
                  location=(0.0, -0.028, 0.0), mat_name="paint_tractor_red", col=col, parent=sw_piv)
    # Обод тракторного руля Ø390 мм (R = 0.195 м)
    r_sw = 0.195
    rim_pts = [(r_sw * math.cos(2.0 * math.pi * k / 28), -0.035, r_sw * math.sin(2.0 * math.pi * k / 28)) for k in range(28)]
    make_tube_along_points("SW_Rim_Torus", rim_pts, radius=0.019, segments=14, samples=40,
                           closed=True, mat_name="rubber_black", col=col, parent=sw_piv)
    # 3 прочные спицы тракторного руля
    for s_ang in (-25.0, 205.0, -90.0):
        ar = math.radians(s_ang)
        make_rod(f"SW_Spoke_{int(s_ang)}", (0.0, -0.005, 0.0), (r_sw * math.cos(ar), -0.035, r_sw * math.sin(ar)),
                 radius=0.013, segments=12, mat_name="interior_dash_dark", col=col, parent=sw_piv)
    # ЛЕГЕНДАРНЫЙ ТРАКТОРНЫЙ ШАР-КРУТИЛКА (SPINNER KNOB) НА ОБОДЕ РУЛЯ (на 10 часах)!
    k_ang = math.radians(135.0)
    kx, kz = r_sw * math.cos(k_ang), r_sw * math.sin(k_ang)
    make_cylinder("SW_Spinner_Clamp", radius=0.022, depth=0.032, segments=16, axis="Y",
                  location=(kx, -0.042, kz), mat_name="chassis_dark_steel", col=col, parent=sw_piv)
    make_cylinder("SW_Spinner_Stem", radius=0.010, depth=0.042, segments=12, axis="Y",
                  location=(kx, -0.068, kz), mat_name="machined_steel", col=col, parent=sw_piv)
    make_cylinder("SW_Spinner_BallKnob", radius=0.028, r_top=0.024, depth=0.056, segments=20, axis="Y",
                  location=(kx, -0.102, kz), bevel=0.016, mat_name="cab_frame_dark", col=col, parent=sw_piv)

    # 3. НАПОЛЬНЫЕ ПЕДАЛИ: СЦЕПЛЕНИЕ + РАЗДЕЛЬНЫЕ СПАРЕННЫЕ ТОРМОЗА L/R С ЗАЩЁЛКОЙ + ГАЗ + БЛОКИРОВКА ДИФФЕРЕНЦИАЛА!
    # Левая педаль сцепления (X = -0.25)
    make_beam("Pedal_Clutch_Arm", (-0.25, 2.74, z_fl + 0.34), (-0.25, 2.52, z_fl + 0.14),
              width=0.020, height=0.026, mat_name="chassis_dark_steel", col=col, parent=root)
    make_box("Pedal_Clutch_Pad", size=(0.088, 0.022, 0.078),
             location=(-0.25, 2.50, z_fl + 0.14), rotation=(math.radians(-32.0), 0.0, 0.0), bevel=0.005,
             mat_name="rubber_black", col=col, parent=root)

    # РАЗДЕЛЬНЫЕ ПЕДАЛИ ЛЕВОГО И ПРАВОГО ТОРМОЗОВ L/R (X = +0.16 и +0.255 — фирменная фишка трактора!)
    for px, ptag in ((0.160, "Brake_L"), (0.255, "Brake_R")):
        make_beam(f"Pedal_{ptag}_Arm", (px, 2.74, z_fl + 0.34), (px, 2.52, z_fl + 0.14),
                  width=0.020, height=0.026, mat_name="chassis_dark_steel", col=col, parent=root)
        make_box(f"Pedal_{ptag}_Pad", size=(0.076, 0.022, 0.078),
                 location=(px, 2.50, z_fl + 0.14), rotation=(math.radians(-32.0), 0.0, 0.0), bevel=0.005,
                 mat_name="rubber_black", col=col, parent=root)
    # Красная откидная соединительная защёлка между левой и правой педалями тормоза (для езды по дорогам!)
    make_box("Pedal_Brake_LockLatch", size=(0.115, 0.018, 0.022),
             location=(0.208, 2.54, z_fl + 0.18), bevel=0.003,
             mat_name="scv_red", col=col, parent=root)

    # Педаль акселератора справа (X = +0.36) + напольная кнопка блокировки дифференциала (X = +0.11)
    make_beam("Pedal_Throttle_Arm", (0.36, 2.68, z_fl + 0.04), (0.36, 2.52, z_fl + 0.11),
              width=0.016, height=0.018, mat_name="machined_steel", col=col, parent=root)
    make_box("Pedal_Throttle_Pad", size=(0.056, 0.135, 0.018),
             location=(0.36, 2.53, z_fl + 0.10), rotation=(math.radians(-38.0), 0.0, 0.0), bevel=0.004,
             mat_name="rubber_black", col=col, parent=root)
    make_cylinder("Pedal_DiffLock_Button", radius=0.028, depth=0.065, segments=16, axis="Z",
                  location=(0.10, 2.40, z_fl + 0.05), bevel=0.005,
                  mat_name="scv_yellow", col=col, parent=root)

    return sw_piv


def _build_seats_and_control_console(root, col):
    """Подвесное кресло тракториста, откидное пассажирское сиденье и правая консоль КПП/делителя/гидравлики."""
    z_fl = S.Z_CAB_FLOOR  # 1.320

    # =========================================================================
    # 1. ПОДВЕСНОЕ КРЕСЛО ТРАКТОРИСТА (по центру X = 0.0, Y = 1.72!)
    # =========================================================================
    ys = 1.72
    # Основание и ножницеобразный механизм подвески в резиновой гофре!
    make_box("Seat_Driver_BasePlate", size=(0.36, 0.38, 0.045),
             location=(0.0, ys, z_fl + 0.035), bevel=0.006,
             mat_name="chassis_dark_steel", col=col, parent=root)
    # 4 яруса резиновой гофры пневмоподвески сиденья
    for bi in range(4):
        make_box(f"Seat_Driver_Bellows_{bi+1}", size=(0.31 - (bi % 2) * 0.025, 0.34 - (bi % 2) * 0.025, 0.065),
                 location=(0.0, ys, z_fl + 0.085 + bi * 0.055), bevel=0.014,
                 mat_name="rubber_black", col=col, parent=root)
    # Регулятор жёсткости/веса подвески кресла спереди
    make_cylinder("Seat_Driver_WeightKnob", radius=0.032, depth=0.055, segments=16, axis="Y",
                  location=(0.0, ys + 0.20, z_fl + 0.16), bevel=0.006,
                  mat_name="scv_yellow", col=col, parent=root)
    # Анатомическая подушка сиденья тракториста (Z = 1.62 .. 1.74)
    make_box("Seat_Driver_CushionBase", size=(0.48, 0.46, 0.115),
             location=(0.0, ys + 0.02, z_fl + 0.345), bevel=0.036,
             mat_name="seat_bolster_dark", col=col, parent=root)
    make_box("Seat_Driver_CushionCenter", size=(0.34, 0.42, 0.045),
             location=(0.0, ys + 0.02, z_fl + 0.392), bevel=0.016,
             mat_name="seat_fabric", col=col, parent=root)
    # Высокая спинка с боковой поддержкой и подголовником
    make_box("Seat_Driver_Backrest", size=(0.46, 0.115, 0.56),
             location=(0.0, ys - 0.19, z_fl + 0.65), rotation=(math.radians(-10.0), 0.0, 0.0), bevel=0.036,
             mat_name="seat_bolster_dark", col=col, parent=root)
    make_box("Seat_Driver_BackCenter", size=(0.32, 0.045, 0.48),
             location=(0.0, ys - 0.145, z_fl + 0.65), rotation=(math.radians(-10.0), 0.0, 0.0), bevel=0.014,
             mat_name="seat_fabric", col=col, parent=root)
    make_box("Seat_Driver_Headrest", size=(0.25, 0.085, 0.18),
             location=(0.0, ys - 0.24, z_fl + 1.00), rotation=(math.radians(-6.0), 0.0, 0.0), bevel=0.024,
             mat_name="seat_bolster_dark", col=col, parent=root)
    for hx in (-0.06, 0.06):
        make_rod(f"Seat_Driver_HeadrestPost_{'L' if hx < 0 else 'R'}",
                 (hx, ys - 0.21, z_fl + 0.78), (hx, ys - 0.24, z_fl + 0.98),
                 radius=0.010, segments=10, mat_name="machined_steel", col=col, parent=root)
    # 2 откидных подлокотника кресла тракториста + ремень безопасности!
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Seat_Driver_Armrest_{tag}", size=(0.075, 0.34, 0.062),
                 location=(sgn * 0.275, ys + 0.02, z_fl + 0.56), bevel=0.018,
                 mat_name="seat_bolster_dark", col=col, parent=root)
        make_box(f"Seat_Driver_ArmPivot_{tag}", size=(0.065, 0.075, 0.075),
                 location=(sgn * 0.24, ys - 0.14, z_fl + 0.56), bevel=0.008,
                 mat_name="chassis_dark_steel", col=col, parent=root)
    # Оранжевый/чёрный поясной ремень безопасности тракториста
    make_box("Seat_Driver_BeltStrap", size=(0.48, 0.055, 0.018),
             location=(0.0, ys - 0.06, z_fl + 0.42), bevel=0.004,
             mat_name="scv_red", col=col, parent=root)

    # =========================================================================
    # 2. ОТКИДНОЕ ПАССАЖИРСКОЕ СИДЕНЬЕ ИНСТРУКТОРА (на левом внутреннем крыле X = -0.50!)
    # =========================================================================
    make_box("Seat_Buddy_Bracket", size=(0.14, 0.32, 0.08),
             location=(-0.54, 1.88, z_fl + 0.42), bevel=0.008,
             mat_name="chassis_dark_steel", col=col, parent=root)
    make_box("Seat_Buddy_Cushion", size=(0.30, 0.34, 0.075),
             location=(-0.47, 1.88, z_fl + 0.47), bevel=0.022,
             mat_name="seat_bolster_dark", col=col, parent=root)
    make_box("Seat_Buddy_Backrest", size=(0.075, 0.34, 0.34),
             location=(-0.60, 1.88, z_fl + 0.66), rotation=(0.0, math.radians(8.0), 0.0), bevel=0.020,
             mat_name="seat_bolster_dark", col=col, parent=root)
    make_box("Seat_Buddy_Belt", size=(0.025, 0.048, 0.32),
             location=(-0.56, 1.76, z_fl + 0.64), mat_name="cab_frame_dark", col=col, parent=root)

    # =========================================================================
    # 3. ПРАВАЯ КОНСОЛЬ УПРАВЛЕНИЯ: РЫЧАГИ КПП, ДЕЛИТЕЛЯ, ВОМ, НАВЕСКИ И ГИДРОРАСПРЕДЕЛИТЕЛЯ!
    # =========================================================================
    # Корпус правой консоли управления поверх правого внутреннего крыла (X = +0.44 .. +0.66, Y = 1.50 .. 2.38!)
    make_box("Cab_RightConsole_Body", size=(0.24, 0.86, 0.32),
             location=(0.51, 1.94, z_fl + 0.38), bevel=0.024,
             mat_name="interior_dash_dark", col=col, parent=root)
    make_box("Cab_RightConsole_TopDeck", size=(0.26, 0.84, 0.045),
             location=(0.51, 1.94, z_fl + 0.54), bevel=0.012,
             mat_name="interior_grey_plastic", col=col, parent=root)

    # А. ДЛИННЫЙ РЫЧАГ ОСНОВНОЙ КПП (1–4) + РЫЧАГ ДЕЛИТЕЛЯ/ДИАПАЗОНОВ (L-M-H) (на полу справа от руля!)
    for (lx, ly, tx, ty, tz, knob_mat, ltag) in [
        # Основной рычаг КПП 1-4 (большой чёрный набалдашник с кнопкой делителя!)
        (0.32, 2.28, 0.36, 2.18, z_fl + 0.66, "cab_frame_dark", "MainGear_1to4"),
        # Рычаг диапазонов / делителя (L-M-H — красный/серый набалдашник!)
        (0.39, 2.26, 0.44, 2.16, z_fl + 0.60, "scv_red", "RangeSplitter_LMH"),
    ]:
        make_cylinder(f"Lever_{ltag}_Boot", radius=0.045, r_top=0.022, depth=0.11, segments=16, axis="Z",
                      location=(lx, ly, z_fl + 0.06), mat_name="rubber_black", col=col, parent=root)
        make_rod(f"Lever_{ltag}_Shaft", (lx, ly, z_fl + 0.06), (tx, ty, tz),
                 radius=0.010, segments=12, mat_name="machined_steel", col=col, parent=root)
        make_cylinder(f"Lever_{ltag}_Knob", radius=0.028, r_top=0.022, depth=0.068, segments=18, axis="Z",
                      location=(tx, ty, tz + 0.025), bevel=0.014, mat_name=knob_mat, col=col, parent=root)

    # Б. РЫЧАГ ВКЛЮЧЕНИЯ ВАЛА ОТБОРА МОЩНОСТИ ВОМ (PTO — ярко-жёлтый грибок по стандарту ЕС!)
    make_rod("Lever_PTO_Shaft", (0.52, 2.18, z_fl + 0.54), (0.52, 2.18, z_fl + 0.68),
             radius=0.008, segments=10, mat_name="machined_steel", col=col, parent=root)
    make_cylinder("Lever_PTO_YellowKnob", radius=0.026, depth=0.032, segments=18, axis="Z",
                  location=(0.52, 2.18, z_fl + 0.69), bevel=0.008,
                  mat_name="pto_shield_yellow", col=col, parent=root)

    # В. 3 ЦВЕТНЫХ РЫЧАГА ГИДРОРАСПРЕДЕЛИТЕЛЯ (SCV 1/2/3 — красный, синий, зелёный — на правой консоли!)
    for idx, (sy, smat, sname) in enumerate([
        (2.04, "scv_red", "SCV1_Red"),
        (1.96, "scv_blue", "SCV2_Blue"),
        (1.88, "scv_green", "SCV3_Green"),
    ]):
        make_rod(f"Lever_{sname}_Shaft", (0.50, sy, z_fl + 0.54), (0.47, sy + 0.02, z_fl + 0.72),
                 radius=0.007, segments=10, mat_name="machined_steel", col=col, parent=root)
        make_cylinder(f"Lever_{sname}_Knob", radius=0.019, depth=0.048, segments=16, axis="Z",
                      location=(0.47, sy + 0.02, z_fl + 0.74), bevel=0.008,
                      mat_name=smat, col=col, parent=root)

    # Г. 2 РЫЧАГА УПРАВЛЕНИЯ ГЛУБИНОЙ И ПОЗИЦИЕЙ 3-ТОЧЕЧНОЙ НАВЕСКИ (в секторной кулисе!)
    make_box("HitchControl_Quadrant", size=(0.065, 0.26, 0.14),
             location=(0.45, 1.72, z_fl + 0.58), bevel=0.010,
             mat_name="cab_frame_dark", col=col, parent=root)
    for hx, hy, hmat, htag in [
        (0.43, 1.74, "paint_tractor_red", "Position"),
        (0.47, 1.70, "scv_yellow", "Draft"),
    ]:
        make_rod(f"Lever_3PtHitch_{htag}", (hx, hy, z_fl + 0.58), (hx, hy + 0.06, z_fl + 0.76),
                 radius=0.007, segments=10, mat_name="machined_steel", col=col, parent=root)
        make_box(f"Lever_3PtHitch_{htag}_Knob", size=(0.026, 0.048, 0.032),
                 location=(hx, hy + 0.06, z_fl + 0.77), bevel=0.006,
                 mat_name=hmat, col=col, parent=root)

    # Д. РЫЧАГ РУЧНОГО ГАЗА (справа у консоли) + РУЧНОЙ СТОЯНОЧНЫЙ ТОРМОЗ (слева у кресла!)
    make_rod("Lever_HandThrottle_Shaft", (0.58, 2.26, z_fl + 0.54), (0.58, 2.34, z_fl + 0.70),
             radius=0.007, segments=10, mat_name="machined_steel", col=col, parent=root)
    make_box("Lever_HandThrottle_Knob", size=(0.036, 0.058, 0.024),
             location=(0.58, 2.34, z_fl + 0.71), bevel=0.006,
             mat_name="scv_yellow", col=col, parent=root)
    # Рычаг ручного тормоза (слева рядом с креслом, с защитным основанием на полу!)
    make_box("Lever_ParkingBrake_Base", size=(0.06, 0.14, 0.08),
             location=(-0.28, 1.92, z_fl + 0.04), bevel=0.006,
             mat_name="cab_frame_dark", col=col, parent=root)
    make_rod("Lever_ParkingBrake_Shaft", (-0.28, 1.92, z_fl + 0.01), (-0.28, 1.98, z_fl + 0.44),
             radius=0.011, segments=12, mat_name="chassis_dark_steel", col=col, parent=root)
    make_cylinder("Lever_ParkingBrake_Grip", radius=0.018, depth=0.11, segments=14, axis="Z",
                  location=(-0.28, 1.98, z_fl + 0.46), bevel=0.006,
                  mat_name="rubber_black", col=col, parent=root)

    # 4. ПОТОЛОЧНАЯ КОНСОЛЬ (МАГНИТОЛА, ДЕФЛЕКТОРЫ, СОЛНЦЕЗАЩИТНЫЙ КОЗЫРЁК И ЗЕРКАЛО ОБЗОРА СЦЕПКИ!)
    make_box("Cab_Overhead_Console", size=(0.98, 0.24, 0.095),
             location=(0.0, 2.58, S.Z_CAB_ROOF_BOT - 0.035), bevel=0.014,
             mat_name="interior_dash_dark", col=col, parent=root)
    # Внутреннее зеркало заднего вида (даёт обзор на 3-точечную навеску, фаркоп и прицеп!)
    make_rod("Cab_RearviewMirror_Stem", (0.26, 2.66, S.Z_CAB_ROOF_BOT - 0.04), (0.26, 2.64, S.Z_CAB_ROOF_BOT - 0.14),
             radius=0.008, segments=10, mat_name="cab_frame_dark", col=col, parent=root)
    make_box("Cab_RearviewMirror_Body", size=(0.22, 0.028, 0.078),
             location=(0.26, 2.64, S.Z_CAB_ROOF_BOT - 0.15), rotation=(math.radians(12.0), 0.0, math.radians(-14.0)),
             bevel=0.006, mat_name="cab_frame_dark", col=col, parent=root)
    make_box("Cab_RearviewMirror_Glass", size=(0.20, 0.006, 0.064),
             location=(0.26, 2.625, S.Z_CAB_ROOF_BOT - 0.15), rotation=(math.radians(12.0), 0.0, math.radians(-14.0)),
             mat_name="mirror_chrome", col=col, parent=root)
    # Огнетушитель в кабине за сиденьем (красный, на задней стойке!)
    make_cylinder("Cab_FireExtinguisher", radius=0.045, depth=0.30, segments=18, axis="Z",
                  location=(-0.54, 1.38, z_fl + 0.36), bevel=0.012,
                  mat_name="scv_red", col=col, parent=root)
    make_box("Cab_FireExtinguisher_Strap", size=(0.11, 0.14, 0.04),
             location=(-0.56, 1.34, z_fl + 0.36), mat_name="cab_frame_dark", col=col, parent=root)


def build_interior(root):
    """Собирает весь открытый интерьер кабины трактора ROPS и возвращает пивот рулевого колеса."""
    col = get_or_create_collection("09_Tractor_Cab_Interior")
    sw_piv = _build_dashboard_steering_pedals(root, col)
    _build_seats_and_control_console(root, col)
    return sw_piv
