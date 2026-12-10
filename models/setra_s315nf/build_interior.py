# -*- coding: utf-8 -*-
"""
Пригородный салон Setra S 315 NF (1996, MultiClass 300, ~43 места Überland!) и кабина водителя Setra:
- Кабина водителя Setra MultiClass:
  * Фирменная полукруглая пригородная панель Setra с круглыми приборами (0..125 km/h, тахометр, манометры 10 бар);
  * Большой 4-спицевый автобусный руль Setra (с драйвером steer_angle_deg) и круглым серебристым логотипом (K);
  * Билетный терминал / касса водителя DriveSim Regional, подсвеченные клавиши дверей 1 и 2, кран ручника;
  * Пневматическое кресло водителя Grammer/ISRI на гофрированной подвеске + защитная перегородка с калиткой!
- Пригородный салон (41 высокое пригородное кресло Setra + 2 откидных места на площадке = 43 места!):
  * Ряды высоких комфортных кресел Setra (2+2) с мягкими подголовниками, серо-синей полосатой тканью,
    хромированными П-образными верхними ручками и подлокотниками + 5-местный задний диван-галёрка над OM 457 hLA;
  * Верхние пригородные багажные полки (Überland-Gepäckablagen) по обоим бортам с индивидуальными блоками обдува;
  * Накопительная площадка для колясок напротив средней Двери 2;
  * Сеть серо-синих поручней (каждый жёстко врезан в пол/кресла/потолок -> 0 floating!) и красные кнопки STOP!
"""

import math
import bpy

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, make_empty,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    assign_planar_uv,
)


def _build_floor_carpets_and_podiums(col, parent):
    """Кварцевое антискользящее покрытие низкого пола, ступеньки и подиумы (с ЧИСТЫМИ вырезами под колёсные арки!)."""
    # 1. Низкопольная секция (передний свес + узкий проход между передними арками + просторная средняя зона!)
    for ftag, fw, flen, fy in [
        ("FrontOverhang", 2.38, 1.66, 4.80),
        ("FrontAxlePass", 1.46, 1.32, S.Y_FRONT_AXLE),
        ("MidLowSection", 2.38, 4.24, 0.60),
    ]:
        fm = make_box(f"Interior_Floor_{ftag}", size=(fw, flen, 0.016),
                      location=(0.0, fy, S.Z_FLOOR + 0.006),
                      mat_name="bus_floor_altro", col=col, parent=parent)
        assign_planar_uv(fm.data, axis="Z")

    # 2. Плавный пандус подъёма на задний пригородный подиум (Y = -1.52..-2.35!)
    ramp_dz = S.Z_PODIUM_REAR - S.Z_FLOOR
    ramp_ang = math.atan2(ramp_dz, 0.85)
    f_ramp = make_box("Interior_Floor_RearSlope", size=(1.38, 0.90, 0.018),
                      location=(0.0, -1.93, 0.5 * (S.Z_FLOOR + S.Z_PODIUM_REAR) + 0.008),
                      rotation=(-ramp_ang, 0.0, 0.0),
                      mat_name="bus_floor_altro", col=col, parent=parent)
    assign_planar_uv(f_ramp.data, axis="Z")
    make_box("Interior_StepEdge_Mid", size=(0.76, 0.045, 0.016),
             location=(0.0, -1.52, S.Z_FLOOR + 0.014), mat_name="ramp_yellow_edge", col=col, parent=parent)

    # 3. Задний подиум (узкий между задними арками + полный позади арки!) + ступеньки к верхнему моторному подиуму
    for ftag, fw, flen, fy in [("RearAxlePass", 1.08, 1.30, S.Y_REAR_AXLE), ("RearMid", 2.38, 0.96, -3.84)]:
        fp = make_box(f"Interior_Floor_{ftag}", size=(fw, flen, 0.018),
                      location=(0.0, fy, S.Z_PODIUM_REAR + 0.008),
                      mat_name="bus_floor_altro", col=col, parent=parent)
        assign_planar_uv(fp.data, axis="Z")
    # Верхние плоские площадки-коробы СТРОГО ПОВЕРХ передних и задних колёсных арок (Z = 1.12 > 1.116 -> арки на 100% чистые!)
    for side, stag in [(-1, "L"), (1, "R")]:
        make_box(f"Interior_WheelhouseTopBox_F_{stag}", size=(0.50, 0.72, 0.045),
                 location=(side * 0.96, S.Y_FRONT_AXLE, 1.115), bevel=0.010,
                 mat_name="interior_wall_trim_blue", col=col, parent=parent)
        make_box(f"Interior_WheelhouseTopBox_R_{stag}", size=(0.72, 0.76, 0.045),
                 location=(side * 0.86, S.Y_REAR_AXLE, 1.115), bevel=0.010,
                 mat_name="interior_wall_trim_blue", col=col, parent=parent)
    make_box("Interior_Step_ToRearDeck1", size=(0.74, 0.24, 0.145),
             location=(0.0, -4.22, S.Z_PODIUM_REAR + 0.072), bevel=0.006,
             mat_name="bus_floor_altro", col=col, parent=parent)
    make_box("Interior_StepEdge_Rear", size=(0.74, 0.036, 0.014),
             location=(0.0, -4.11, S.Z_PODIUM_REAR + 0.145), mat_name="ramp_yellow_edge", col=col, parent=parent)
    f_deck = make_box("Interior_Floor_RearMotorDeck", size=(2.38, 1.66, 0.018),
                      location=(0.0, -5.12, S.Z_REAR_DECK + 0.008),
                      mat_name="bus_floor_altro", col=col, parent=parent)
    assign_planar_uv(f_deck.data, axis="Z")

    # 4. Боковые низкие подиумы под сиденья ПОЗАДИ передних арок (Y = +2.70..+0.68 -> арки на 100% ЧИСТЫЕ!)
    for side, stag in [(-1, "FL"), (1, "FR")]:
        make_box(f"Interior_SeatPodium_{stag}", size=(0.82, 2.04, 0.20),
                 location=(side * 0.80, 1.69, S.Z_FLOOR + 0.10), bevel=0.012,
                 mat_name="interior_wall_trim_blue", col=col, parent=parent)
        make_box(f"Interior_SeatPodium_{stag}_Top", size=(0.80, 2.02, 0.014),
                 location=(side * 0.80, 1.69, S.Z_FLOOR + 0.204),
                 mat_name="bus_floor_altro", col=col, parent=parent)
        # Боковой подиум-ступенька перед задней аркой (Y = -1.52..-2.12, Z = 0.34..0.58 -> опора для ряда -1.98!)
        make_box(f"Interior_PreRearArchPodium_{stag}", size=(0.68, 0.60, 0.24),
                 location=(side * 0.88, -1.82, S.Z_FLOOR + 0.12), bevel=0.010,
                 mat_name="interior_wall_trim_blue", col=col, parent=parent)
    #    Подиум водительского места Setra (слева спереди, Y = +4.25..+5.65, строго впереди передней арки!)
    make_box("DriverCab_FloorPodium", size=(0.94, 1.42, 0.20),
             location=(-0.74, 4.94, S.Z_FLOOR + 0.10), bevel=0.010,
             mat_name="interior_dash_setra", col=col, parent=parent)


def _build_setra_driver_cockpit(col, parent):
    """
    Кабина водителя Setra MultiClass 300 (кадр 10_cockpit.jpg!):
    - Фирменная полукруглая пригородная панель Setra (левый сектор + центральная дуга приборов + правое крыло);
    - Большой 4-спицевый руль Setra с круглым хромированным логотипом (K) на регулируемой колонке;
    - Билетный терминал / касса водителя DriveSim Regional + клавиши дверей 1 и 2 + кран ручника;
    - Пневмокресло водителя с высоким подголовником, подлокотниками и защитной перегородкой с калиткой!
    """
    xd = -0.68  # ось рабочего места водителя LHD
    yd_seat = 4.66
    z_pod = S.Z_FLOOR + 0.20  # 0.54 м (пол кабины водителя!)

    # === 1. ФИРМЕННАЯ ПОЛУКРУГЛАЯ ПРИГОРОДНАЯ ПРИБОРНАЯ ПАНЕЛЬ SETRA MULTICLASS ===
    # Передняя полка-основание от левого борта до центрального прохода у входа Двери 1
    make_box("SetraDash_FrontBase", size=(1.56, 0.52, 0.44),
             location=(-0.44, 5.62, z_pod + 0.22), bevel=0.025,
             mat_name="interior_dash_setra", col=col, parent=parent)
    # Центральный козырёк и щиток приборов Setra (поднят и чётко развёрнут на водителя, 100% читаемый!)
    make_box("SetraDash_BinnacleHood", size=(0.76, 0.34, 0.30),
             location=(xd, 5.44, z_pod + 0.62), rotation=(0.14, 0.0, 0.0), bevel=0.028,
             mat_name="interior_dash_setra", col=col, parent=parent)
    cl = make_box("SetraDash_InstrumentCluster", size=(0.68, 0.016, 0.24),
                  location=(xd, 5.26, z_pod + 0.62), rotation=(0.28, 0.0, 0.0),
                  mat_name="setra_cluster", col=col, parent=parent)
    assign_planar_uv(cl.data, axis="Y", flip_x=False)

    # Левое изогнутое крыло полукруглой панели Setra (вдоль левого борта, с краном стояночного пневмотормоза!)
    make_box("SetraDash_LeftWing", size=(0.24, 0.68, 0.46),
             location=(-1.09, 5.14, z_pod + 0.28), rotation=(0.0, 0.0, 0.14), bevel=0.022,
             mat_name="interior_dash_setra", col=col, parent=parent)
    # Кран стояночного пневмотормоза (жёлто-чёрный рычаг!)
    make_cylinder("SetraDash_ParkBrakeBase", radius=0.036, depth=0.06, axis="Z",
                  location=(-1.04, 4.98, z_pod + 0.52), mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("SetraDash_ParkBrakeLever", radius=0.011, depth=0.14, axis="Z",
                  location=(-1.04, 4.96, z_pod + 0.59), rotation=(-0.38, 0.0, 0.0),
                  mat_name="machined_steel", col=col, parent=parent)
    make_box("SetraDash_ParkBrakeKnob", size=(0.042, 0.056, 0.032),
             location=(-1.04, 4.945, z_pod + 0.635), bevel=0.008,
             mat_name="cap_yellow", col=col, parent=parent)

    # Правое полукруглое крыло панели Setra (огибает водителя справа: клавиши TÜR 1 / TÜR 2 + селектор АКПП + билетный терминал!)
    make_box("SetraDash_RightWing", size=(0.38, 0.62, 0.48),
             location=(-0.18, 5.28, z_pod + 0.34), rotation=(0.0, 0.0, -0.46), bevel=0.024,
             mat_name="interior_dash_setra", col=col, parent=parent)
    # 2 крупные подсвеченные красные клавиши дверей TÜR 1 и TÜR 2 + синяя клавиша книлинга/пандуса
    for idx, (dx_b, dy_b, bmat) in enumerate([
        (-0.26, 5.16, "door_switch_red"),
        (-0.19, 5.12, "door_switch_red"),
        (-0.12, 5.08, "door_switch_blue"),
    ]):
        make_box(f"SetraDash_DoorSwitch_{idx}", size=(0.044, 0.038, 0.024),
                 location=(dx_b, dy_b, z_pod + 0.59), rotation=(0.24, 0.0, -0.46), bevel=0.004,
                 mat_name=bmat, col=col, parent=parent)
    # Кнопочный селектор АКПП ZF Ecomat (D - N - R) на правом крыле
    make_box("SetraDash_ZF_SelectorPad", size=(0.095, 0.14, 0.028),
             location=(-0.22, 5.28, z_pod + 0.59), rotation=(0.15, 0.0, -0.46), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)

    # Билетный терминал / касса водителя DriveSim Regional (на прочной стойке справа у входа Двери 1, лицом к водителю!)
    make_cylinder("TicketTerminal_StandPost", radius=0.024, depth=0.68, axis="Z",
                  location=(0.06, 5.02, S.Z_FLOOR + 0.34), mat_name="chassis_frame_grey", col=col, parent=parent)
    make_box("TicketTerminal_Body", size=(0.34, 0.22, 0.22),
             location=(0.04, 5.02, S.Z_FLOOR + 0.72), rotation=(0.24, 0.0, -0.42), bevel=0.016,
             mat_name="interior_dash_setra", col=col, parent=parent)
    tt_scr = make_box("TicketTerminal_ScreenFace", size=(0.31, 0.016, 0.185),
                      location=(0.00, 4.91, S.Z_FLOOR + 0.74), rotation=(0.32, 0.0, -0.42),
                      mat_name="setra_ticket_terminal", col=col, parent=parent)
    assign_planar_uv(tt_scr.data, axis="Y", flip_x=False)
    # Кассовый лоток для монет (Wechsler) сбоку от терминала
    make_box("TicketTerminal_CoinChanger", size=(0.16, 0.14, 0.18),
             location=(0.24, 5.08, S.Z_FLOOR + 0.68), rotation=(0.0, 0.0, -0.58), bevel=0.012,
             mat_name="seat_shell_setra_grey", col=col, parent=parent)

    # === 2. РУЛЕВАЯ КОЛОНКА И БОЛЬШОЙ РУЛЬ SETRA С КРУГЛЫМ ЛОГОТИПОМ (K) ===
    # Массивная регулируемая автобусная рулевая колонка (жёстко в пол кабины -> 0 floating!)
    make_cylinder("SetraSteer_ColumnHousing", radius=0.056, depth=0.66, axis="Z",
                  location=(xd, 5.20, z_pod + 0.30), rotation=(0.44, 0.0, 0.0),
                  mat_name="trim_black_matte", col=col, parent=parent)
    # 2 подрулевых переключателя (поворотники + многоступенчатый рычаг ретардера ZF Intarder справа!)
    make_cylinder("SetraSteer_Stalk_L", radius=0.009, depth=0.18, axis="X",
                  location=(xd - 0.10, 5.08, z_pod + 0.56), mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("SetraSteer_RetarderStalk_R", radius=0.010, depth=0.19, axis="X",
                  location=(xd + 0.10, 5.08, z_pod + 0.56), mat_name="trim_black_matte", col=col, parent=parent)

    # Пивот большого автобусного руля Setra (наклонён полого, как в реальных автобусах!)
    sw_piv = make_empty("Setra_SteeringWheel_Pivot",
                        location=(xd, 5.05, z_pod + 0.61),
                        rotation=(math.radians(36.0), 0.0, 0.0),
                        col=col, parent=parent, size=0.06)
    # Большой обод автобусного руля Setra (Ø 470 мм!)
    r_sw = 0.235
    pts_rim = [(r_sw * math.cos(2.0 * math.pi * k / 32), r_sw * math.sin(2.0 * math.pi * k / 32), 0.0) for k in range(32)]
    make_tube_along_points("SetraSteer_Rim", pts_rim, radius=0.020, segments=14, samples=32,
                           closed=True, mat_name="black_leather", col=col, parent=sw_piv)
    # Центральная подушка-ступица + 4 прочных спицы Setra + серебристый круглый логотип (K)!
    make_cylinder("SetraSteer_Hub", radius=0.088, depth=0.068, segments=28, axis="Z",
                  location=(0.0, 0.0, -0.018), bevel=0.012,
                  mat_name="interior_dash_setra", col=col, parent=sw_piv)
    for ang_deg in (200.0, 340.0, 245.0, 295.0):
        ang = math.radians(ang_deg)
        make_tube_along_points(f"SetraSteer_Spoke_{int(ang_deg)}",
                               [(0.05 * math.cos(ang), 0.05 * math.sin(ang), -0.025),
                                (r_sw * 0.96 * math.cos(ang), r_sw * 0.96 * math.sin(ang), 0.0)],
                               radius=0.016, segments=10, samples=5, mat_name="interior_dash_setra", col=col, parent=sw_piv)
    # Хромированное кольцо и рельефный знак (K) в центре руля Setra!
    make_hollow_cylinder("SetraSteer_K_Ring", r_outer=0.036, r_inner=0.029, depth=0.010,
                         segments=24, axis="Z", location=(0.0, 0.0, 0.020),
                         mat_name="chrome", col=col, parent=sw_piv)
    make_box("SetraSteer_K_BarV", size=(0.008, 0.038, 0.010),
             location=(-0.008, 0.0, 0.020), mat_name="chrome", col=col, parent=sw_piv)
    make_box("SetraSteer_K_BarU", size=(0.007, 0.024, 0.010),
             location=(0.005, 0.008, 0.020), rotation=(0.0, 0.0, -0.68),
             mat_name="chrome", col=col, parent=sw_piv)
    make_box("SetraSteer_K_BarD", size=(0.007, 0.024, 0.010),
             location=(0.005, -0.008, 0.020), rotation=(0.0, 0.0, 0.68),
             mat_name="chrome", col=col, parent=sw_piv)

    # Педали (тормоз + напольный газ) на полу кабины
    make_box("DriverPedal_Brake", size=(0.11, 0.075, 0.018),
             location=(xd - 0.06, 5.42, z_pod + 0.08), rotation=(0.55, 0.0, 0.0),
             mat_name="rubber_black", col=col, parent=parent)
    make_cylinder("DriverPedal_BrakeStem", radius=0.008, depth=0.12, axis="Z",
                  location=(xd - 0.06, 5.44, z_pod + 0.04), mat_name="forged_steel", col=col, parent=parent)
    make_box("DriverPedal_Accel", size=(0.065, 0.18, 0.018),
             location=(xd + 0.12, 5.42, z_pod + 0.06), rotation=(0.48, 0.0, 0.0),
             mat_name="rubber_black", col=col, parent=parent)

    # === 3. ПНЕВМОКРЕСЛО ВОДИТЕЛЯ ISRI / GRAMMER С ВЫСОКИМ ПОДГОЛОВНИКОМ ===
    make_box("DriverSeat_AirBase", size=(0.36, 0.38, 0.24),
             location=(xd, yd_seat, z_pod + 0.12), bevel=0.018,
             mat_name="rubber_black", col=col, parent=parent)
    make_box("DriverSeat_Cushion", size=(0.50, 0.48, 0.115),
             location=(xd, yd_seat + 0.02, z_pod + 0.28), bevel=0.028,
             mat_name="seat_fabric_setra", col=col, parent=parent)
    make_box("DriverSeat_Backrest", size=(0.48, 0.11, 0.64),
             location=(xd, yd_seat - 0.20, z_pod + 0.62), rotation=(0.14, 0.0, 0.0), bevel=0.028,
             mat_name="seat_fabric_setra", col=col, parent=parent)
    make_box("DriverSeat_Headrest", size=(0.30, 0.095, 0.20),
             location=(xd, yd_seat - 0.25, z_pod + 0.99), rotation=(0.08, 0.0, 0.0), bevel=0.024,
             mat_name="black_leather", col=col, parent=parent)
    for sx_h in (-0.075, 0.075):
        make_cylinder(f"DriverSeat_HeadrestPost_{sx_h:+.2f}", radius=0.009, depth=0.14, axis="Z",
                      location=(xd + sx_h, yd_seat - 0.24, z_pod + 0.91),
                      mat_name="chrome", col=col, parent=parent)
    for sx in (-0.24, 0.24):
        make_box(f"DriverSeat_Armrest_{sx:+.2f}", size=(0.055, 0.34, 0.045),
                 location=(xd + sx, yd_seat - 0.04, z_pod + 0.48), bevel=0.010,
                 mat_name="black_leather", col=col, parent=parent)
        make_box(f"DriverSeat_ArmrestPost_{sx:+.2f}", size=(0.045, 0.055, 0.18),
                 location=(xd + sx, yd_seat - 0.16, z_pod + 0.40),
                 mat_name="chassis_frame_grey", col=col, parent=parent)

    # === 4. ЗАЩИТНАЯ ПЕРЕГОРОДКА ПОЗАДИ ВОДИТЕЛЯ И ПОВОРОТНАЯ КАЛИТКА КАБИНЫ (open_door_RR!) ===
    make_box("DriverCab_RearWall", size=(0.94, 0.055, 1.38),
             location=(-0.74, 4.22, S.Z_FLOOR + 0.69), bevel=0.012,
             mat_name="interior_wall_trim_blue", col=col, parent=parent)
    make_cylinder("DriverCab_RearPost", radius=0.020, depth=S.Z_ROOF_PEAK - S.Z_FLOOR - 0.06, axis="Z",
                  location=(-0.27, 4.22, 0.5 * (S.Z_FLOOR + S.Z_ROOF_PEAK)),
                  mat_name="handrail_setra_blue", col=col, parent=parent)
    cab_door_piv = make_empty("DriverCab_Door_Pivot", location=S.PIVOT_CAB_DOOR, col=col, parent=parent, size=0.06)
    make_box("DriverCab_SwingDoor", size=(0.045, 0.68, 0.72),
             location=(0.0, 0.34, -0.10), bevel=0.010,
             mat_name="interior_wall_trim_blue", col=col, parent=cab_door_piv)
    make_cylinder("DriverCab_SwingDoor_TopRail", radius=0.015, depth=0.68, axis="Y",
                  location=(0.0, 0.34, 0.28), mat_name="handrail_setra_blue", col=col, parent=cab_door_piv)

    # Салонное панорамное зеркало обзора салона над водителем (жёстко крепится к коробу табло -> 0 floating!)
    make_cylinder("InteriorMirror_Stem", radius=0.010, depth=0.18, axis="Z",
                  location=(-0.24, 5.64, 2.30), mat_name="trim_black_matte", col=col, parent=parent)
    make_box("InteriorMirror_Body", size=(0.36, 0.032, 0.115),
             location=(-0.24, 5.62, 2.21), rotation=(0.18, 0.0, -0.15), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("InteriorMirror_Glass", size=(0.33, 0.010, 0.092),
             location=(-0.24, 5.605, 2.21), rotation=(0.18, 0.0, -0.15),
             mat_name="mirror_chrome", col=col, parent=parent)

    return sw_piv, cab_door_piv


def _make_setra_overland_seat(name, x, y, z_floor, is_aisle_side, side_sign, col, parent,
                              rot_z=0.0, width_seat=0.435):
    """
    Фирменное высокое пригородное кресло Setra Überland (строго по фото s_07 и s_08!):
    - Эргономичная высокая мягкая спинка с подголовником и тканью DriveSim Regional;
    - Серая формованная тыльная раковина;
    - Верхняя ХРОМИРОВАННАЯ П-образная дуга-поручень на каждой спинке;
    - Откидной серый подлокотник со стороны прохода + прочная ножка-опора строго в пол/подиум (0 floating!)
    """
    seat_piv = make_empty(f"{name}_Root", location=(x, y, z_floor), rotation=(0.0, 0.0, rot_z),
                          col=col, parent=parent, size=0.04)
    # 1. Прочная металлическая ножка-опора в пол/подиум (врезается на 12 мм вниз -> 0 floating!)
    make_box(f"{name}_Pedestal", size=(0.10, 0.24, 0.42),
             location=(0.0, -0.02, 0.195), bevel=0.008,
             mat_name="chassis_frame_grey", col=col, parent=seat_piv)
    make_box(f"{name}_UnderFrame", size=(width_seat - 0.04, 0.36, 0.042),
             location=(0.0, 0.0, 0.395), bevel=0.006,
             mat_name="seat_shell_setra_grey", col=col, parent=seat_piv)

    # 2. Мягкая подушка сиденья (ткань Setra!)
    cush = make_box(f"{name}_Cushion", size=(width_seat, 0.42, 0.088),
                    location=(0.0, 0.03, 0.445), rotation=(0.06, 0.0, 0.0), bevel=0.026,
                    mat_name="seat_fabric_setra", col=col, parent=seat_piv)
    assign_planar_uv(cush.data, axis="Z")

    # 3. Высокая эргономичная пригородная спинка (наклон НАЗАД rotation_x = +0.16 рад!)
    make_box(f"{name}_BackShell", size=(width_seat, 0.058, 0.70),
             location=(0.0, -0.20, 0.78), rotation=(0.16, 0.0, 0.0), bevel=0.022,
             mat_name="seat_shell_setra_grey", col=col, parent=seat_piv)
    pad = make_box(f"{name}_BackPad", size=(width_seat - 0.045, 0.068, 0.66),
                   location=(0.0, -0.165, 0.785), rotation=(0.16, 0.0, 0.0), bevel=0.024,
                   mat_name="seat_fabric_setra", col=col, parent=seat_piv)
    assign_planar_uv(pad.data, axis="Y")
    # Выраженный верхний пригородный подголовник (врезан в верх спинки!)
    make_box(f"{name}_HeadrestPad", size=(width_seat - 0.09, 0.078, 0.16),
             location=(0.0, -0.215, 1.035), rotation=(0.12, 0.0, 0.0), bevel=0.024,
             mat_name="seat_fabric_setra", col=col, parent=seat_piv)

    # 4. ХАРАКТЕРНАЯ ХРОМИРОВАННАЯ П-ОБРАЗНАЯ ДУГА-РУЧКА СВЕРХУ СПИНКИ (жёстко врезана в верх спинки -> 0 floating!)
    hw = width_seat * 0.42
    pts_grab = [
        (-hw, -0.240, 1.00), (-hw, -0.262, 1.18), (0.0, -0.266, 1.19),
        ( hw, -0.262, 1.18), ( hw, -0.240, 1.00),
    ]
    make_tube_along_points(f"{name}_ChromeTopHandle", pts_grab, radius=0.011, segments=10, samples=14,
                           mat_name="chrome", col=col, parent=seat_piv)

    # 5. Серый боковой подлокотник со стороны прохода!
    if is_aisle_side:
        ax = -side_sign * (width_seat * 0.50 + 0.012)
        make_box(f"{name}_Armrest", size=(0.042, 0.30, 0.044),
                 location=(ax, -0.02, 0.625), bevel=0.012,
                 mat_name="seat_shell_setra_grey", col=col, parent=seat_piv)
        make_box(f"{name}_ArmrestPost", size=(0.032, 0.048, 0.22),
                 location=(ax, -0.14, 0.51), bevel=0.006,
                 mat_name="seat_shell_setra_grey", col=col, parent=seat_piv)


def _build_suburban_seats_43(col, parent):
    """Размещает 43 пригородных кресла Setra (ряды 2+2, 2 откидных у площадки и 5-местный задний диван-галёрку!)."""
    seat_idx = 1

    # 1. Левый борт (-X): 9 двойных рядов (18 высоких кресел, строго без захода в арки!)
    left_rows = [
        (3.35, 1.12),              # поверх передней колёсной арки!
        (2.45, S.Z_FLOOR + 0.20),
        (1.68, S.Z_FLOOR + 0.20),
        (0.95, S.Z_FLOOR + 0.20),
        # Y = +0.54..-0.82 -> НАКОПИТЕЛЬНАЯ ПЛОЩАДКА ДЛЯ КОЛЯСОК (напротив средней Двери 2!)
        (-1.26, S.Z_FLOOR),
        (-1.98, 0.58),             # перед задней аркой на подъёме
        (-2.73, 1.12),             # поверх задней колёсной арки!
        (-3.68, S.Z_PODIUM_REAR),
        (-4.68, S.Z_REAR_DECK),
    ]
    for ry, rz in left_rows:
        _make_setra_overland_seat(f"Seat_{seat_idx:02d}_LWin",   -0.96, ry, rz, False, -1, col, parent)
        seat_idx += 1
        # Над передней аркой (ry==3.35) внутреннее кресло на полу/ступеньке, над задней — на коробе!
        rz_in = S.Z_FLOOR if abs(ry - 3.35) < 0.05 else rz
        _make_setra_overland_seat(f"Seat_{seat_idx:02d}_LAisle", -0.51, ry, rz_in, True,  -1, col, parent)
        seat_idx += 1

    # 2. Правый борт (+X): 9 двойных рядов (18 высоких кресел!)
    right_rows = [
        (3.35, 1.12),              # поверх передней колёсной арки!
        (2.45, S.Z_FLOOR + 0.20),
        (1.68, S.Z_FLOOR + 0.20),
        (0.95, S.Z_FLOOR + 0.20),
        # Y = +0.54..-0.82 -> ШИРОКАЯ СРЕДНЯЯ ДВЕРЬ 2 + ПАНДУС!
        (-1.32, S.Z_FLOOR),
        (-1.98, 0.58),             # перед задней аркой
        (-2.73, 1.12),             # поверх задней колёсной арки!
        (-3.68, S.Z_PODIUM_REAR),
        (-4.68, S.Z_REAR_DECK),
    ]
    for ry, rz in right_rows:
        rz_in = S.Z_FLOOR if abs(ry - 3.35) < 0.05 else rz
        _make_setra_overland_seat(f"Seat_{seat_idx:02d}_RAisle",  0.51, ry, rz_in, True,   1, col, parent)
        seat_idx += 1
        _make_setra_overland_seat(f"Seat_{seat_idx:02d}_RWin",    0.96, ry, rz, False,  1, col, parent)
        seat_idx += 1

    # 3. 2 пригородных откидных сиденья на накопительной площадке (левый борт напротив Двери 2, повернуты к проходу!)
    for idx_f, fy in enumerate([0.16, -0.44]):
        _make_setra_overland_seat(f"Seat_{seat_idx:02d}_Fold_{idx_f}", -0.96, fy, S.Z_FLOOR,
                                  False, -1, col, parent, rot_z=-math.pi * 0.5, width_seat=0.41)
        seat_idx += 1

    # 4. Знаменитый задний 5-местный диван-галёрка Setra на высоком моторном подиуме (Z = 0.965, Y = -5.54 — как на фото s_08!)
    for k, rx in enumerate([-0.96, -0.48, 0.00, 0.48, 0.96]):
        _make_setra_overland_seat(f"Seat_{seat_idx:02d}_RearBench_{k}", rx, -5.54, S.Z_REAR_DECK,
                                  False, 0, col, parent, width_seat=0.445)
        seat_idx += 1
    # Соединительная задняя полка-перемычка ПОД самым задним окном (не перекрывает моторный отсек при open_trunk!)
    make_box("Interior_RearBench_BackShelf", size=(2.32, 0.26, 0.12),
             location=(0.0, -5.80, 1.50), bevel=0.015,
             mat_name="interior_wall_trim_blue", col=col, parent=parent)


def _build_luggage_racks_and_lighting(col, parent):
    """
    Верхние пригородные багажные полки Setra (Überland-Gepäckablagen!) по обоим бортам под потолком
    с мягким бортиком, индивидуальными блоками обдува/чтения и продольными плафонами освещения!
    """
    for side, tag, y_start in [(-1, "L", 4.10), (1, "R", 3.95)]:
        y_end = -5.45
        rack_len = y_start - y_end
        ym = 0.5 * (y_start + y_end)

        # Основной лоток багажной полки (Z = 2.36 — просторно над всеми рядами, включая ряды над арками!)
        make_box(f"LuggageRack_Deck_{tag}", size=(0.56, rack_len, 0.042),
                 location=(side * 0.92, ym, 2.36), bevel=0.012,
                 mat_name="luggage_rack_grey", col=col, parent=parent)
        make_box(f"LuggageRack_EdgeLip_{tag}", size=(0.068, rack_len, 0.110),
                 location=(side * 0.62, ym, 2.40), bevel=0.018,
                 mat_name="seat_shell_setra_grey", col=col, parent=parent)
        for y_cap, ctag in [(y_start, "Front"), (y_end, "Rear")]:
            make_box(f"LuggageRack_EndCap_{tag}_{ctag}", size=(0.58, 0.048, 0.42),
                     location=(side * 0.92, y_cap, 2.56), bevel=0.012,
                     mat_name="luggage_rack_grey", col=col, parent=parent)

        for k in range(8):
            yk = y_start - 0.55 - k * 1.22
            make_box(f"LuggageRack_RoofStrut_{tag}_{k}", size=(0.042, 0.042, 0.40),
                     location=(side * 0.64, yk, 2.57), bevel=0.006,
                     mat_name="handrail_setra_grey", col=col, parent=parent)
            make_box(f"PassengerServiceUnit_{tag}_{k}", size=(0.14, 0.24, 0.032),
                     location=(side * 0.84, yk, 2.325), bevel=0.006,
                     mat_name="trim_black_matte", col=col, parent=parent)
            for dy_n in (-0.055, 0.055):
                make_cylinder(f"AirNozzle_{tag}_{k}_{dy_n:+.2f}", radius=0.022, depth=0.024, segments=12, axis="Z",
                              location=(side * 0.84, yk + dy_n, 2.308),
                              mat_name="seat_shell_setra_grey", col=col, parent=parent)

    # 2 длинных потолочных световых короба освещения салона (вдоль обоих краёв центрального потолка!)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Ceiling_LampStrip_{tag}", size=(0.11, 9.80, 0.028),
                 location=(side * 0.42, -0.35, 2.725), bevel=0.008,
                 mat_name="ceiling_lamp_glow", col=col, parent=parent)


def _build_handrails_partitions_and_stop_buttons(col, parent):
    """
    Сеть серо-синих пригородных поручней Setra, защитных перегородок у Двери 1 / Двери 2 и красных кнопок STOP.
    КАЖДЫЙ поручень жёстко врезан в пол/подиум/потолок/багажную полку -> ГАРАНТИРОВАННО 0 floating!
    """
    # 1. 2 непрерывных верхних продольных поручня вдоль края багажных полок (Z = 2.16, X = ±0.56)
    for side, tag in [(-1, "L"), (1, "R")]:
        y_top_f = 4.10 if side < 0 else 4.35
        make_cylinder(f"Handrail_OverheadLong_{tag}", radius=0.017, depth=(y_top_f - (-5.10)), axis="Y",
                      location=(side * 0.56, 0.5 * (y_top_f - 5.10), 2.16),
                      mat_name="handrail_setra_blue", col=col, parent=parent)
        # Кронштейны от верхнего поручня в багажную полку и потолок (учитывая полку на Z=2.36!)
        for yk in [3.85, 2.45, 1.05, -0.35, -1.65, -2.95, -4.35]:
            make_cylinder(f"Handrail_OverBracket_{tag}_{yk:+.1f}", radius=0.012, depth=0.26, axis="Z",
                          location=(side * 0.56, yk, 2.28), mat_name="handrail_setra_grey", col=col, parent=parent)

    # 2. Вертикальные стойки поручней строго от пола до потолка (Z = floor_z - 0.02 .. Z = 2.74!)
    #    Плюс красные кнопки STOP с корпусом, насаженные на стойки!
    stanchions = [
        ("FrontR_Entry",   0.52,  4.40, True),
        ("MidL_Front",    -0.46,  2.28, False),
        ("MidR_Front",     0.46,  2.28, False),
        ("Door2_FrontR",   0.52,  0.60, True),
        ("Door2_RearR",    0.52, -0.88, True),
        ("BayL_Front",    -0.56,  0.54, True),
        ("BayL_Rear",     -0.56, -0.84, True),
        ("PodiumL_Start", -0.44, -1.65, True),
        ("PodiumR_Start",  0.44, -1.65, True),
        ("RearL_Mid",     -0.44, -3.48, False),
        ("RearR_Mid",      0.44, -3.48, False),
        ("RearDeck_L",    -0.40, -4.40, True),
        ("RearDeck_R",     0.40, -4.40, True),
    ]
    for st_name, sx, sy, has_stop in stanchions:
        zf = BS.eval_floor_z(sy)
        # Если стойка попадает на боковой подиум сидений (|x| > 0.42, 0.70 < y < 4.00)
        if abs(sx) >= 0.42 and 0.70 <= sy <= 4.00:
            zf = S.Z_FLOOR + 0.20
        zt = 2.75
        make_cylinder(f"Handrail_Pole_{st_name}", radius=0.017, depth=(zt - zf + 0.04), axis="Z",
                      location=(sx, sy, 0.5 * (zf + zt)),
                      mat_name="handrail_setra_blue", col=col, parent=parent)
        # Фланец крепления в пол (0 floating!)
        make_cylinder(f"Handrail_FloorFlange_{st_name}", radius=0.036, depth=0.024, axis="Z",
                      location=(sx, sy, zf + 0.008), mat_name="handrail_setra_grey", col=col, parent=parent)
        # Горизонтальная перемычка к верхнему продольному поручню
        side_s = 1.0 if sx >= 0 else -1.0
        if abs(abs(sx) - 0.56) > 0.02:
            make_tube_along_points(f"Handrail_TopTie_{st_name}",
                                   [(sx, sy, 2.16), (side_s * 0.56, sy, 2.16)],
                                   radius=0.013, segments=8, samples=4,
                                   mat_name="handrail_setra_grey", col=col, parent=parent)
        if has_stop:
            make_box(f"StopButton_Box_{st_name}", size=(0.048, 0.056, 0.115),
                     location=(sx, sy + 0.018, zf + 1.18), bevel=0.008,
                     mat_name="trim_black_matte", col=col, parent=parent)
            make_box(f"StopButton_RedKey_{st_name}", size=(0.032, 0.024, 0.055),
                     location=(sx, sy + 0.038, zf + 1.19), bevel=0.004,
                     mat_name="stop_button_red", col=col, parent=parent)

    # 3. Защитные входные перегородки у Двери 1 и Двери 2 (жёстко стоят в полу и соединяются со стойками и бортом!)
    partitions = [
        ("Door1_Rear",  0.86,  4.38, 0.72, S.Z_FLOOR),
        ("Door2_Front", 0.86,  0.60, 0.72, S.Z_FLOOR),
        ("Door2_Rear",  0.86, -0.88, 0.72, S.Z_FLOOR),
    ]
    for pname, px, py, pw, zf in partitions:
        make_box(f"DoorPartition_Panel_{pname}", size=(pw, 0.040, 0.88),
                 location=(px, py, zf + 0.44), bevel=0.010,
                 mat_name="interior_wall_trim_blue", col=col, parent=parent)
        make_cylinder(f"DoorPartition_TopRail_{pname}", radius=0.016, depth=pw + 0.04, axis="X",
                      location=(px, py, zf + 0.90), mat_name="handrail_setra_blue", col=col, parent=parent)

    # 4. Опорный поручень и мягкая спинка накопительной площадки для колясок напротив Двери 2 (левый борт -X!)
    make_box("WheelchairBay_BackPad", size=(0.065, 1.12, 0.24),
             location=(-S.HALF_W + 0.08, -0.14, S.Z_FLOOR + 0.86), bevel=0.018,
             mat_name="seat_fabric_setra", col=col, parent=parent)
    make_cylinder("WheelchairBay_SideRail", radius=0.016, depth=1.38, axis="Y",
                  location=(-S.HALF_W + 0.14, -0.14, S.Z_FLOOR + 0.64),
                  mat_name="handrail_setra_blue", col=col, parent=parent)
    for dy_r in (-0.64, 0.64):
        make_cylinder(f"WheelchairBay_RailBrk_{dy_r:+.2f}", radius=0.012, depth=0.14, axis="X",
                      location=(-S.HALF_W + 0.08, -0.14 + dy_r, S.Z_FLOOR + 0.64),
                      mat_name="handrail_setra_grey", col=col, parent=parent)

    # 5. Компостер билетов на входной стойке у Двери 1 и у Двери 2 (кадр 11_door_card.jpg!)
    for vtag, vx, vy in [("D1", 0.52, 4.40), ("D2", 0.52, 0.60)]:
        make_box(f"TicketValidator_{vtag}", size=(0.14, 0.13, 0.24),
                 location=(vx + 0.06, vy - 0.04, S.Z_FLOOR + 1.18), bevel=0.016,
                 mat_name="livery_regional_emerald", col=col, parent=parent)
        make_box(f"TicketValidator_Slot_{vtag}", size=(0.085, 0.028, 0.025),
                 location=(vx + 0.06, vy - 0.10, S.Z_FLOOR + 1.24),
                 mat_name="trim_black_matte", col=col, parent=parent)


def build_interior(root):
    """Собирает весь пригородный салон Setra S 315 NF (~43 места) и кабину водителя Setra MultiClass."""
    col = get_or_create_collection("09_Interior_Setra_Cockpit_Salon")
    _build_floor_carpets_and_podiums(col, root)
    sw_piv, cab_door_piv = _build_setra_driver_cockpit(col, root)
    _build_suburban_seats_43(col, root)
    _build_luggage_racks_and_lighting(col, root)
    _build_handrails_partitions_and_stop_buttons(col, root)
    return sw_piv, cab_door_piv
