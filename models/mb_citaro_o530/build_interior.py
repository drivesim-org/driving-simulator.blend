# -*- coding: utf-8 -*-
"""
Детализированный низкопольный пассажирский салон и кабина водителя стандарта VDV
для городского автобуса Mercedes-Benz Citaro O 530 (1998, 3-дверный Solo):
- Кабина водителя VDV: полузакрытая перегородка с откидной дверцей (open_door_RR),
  пневмокресло водителя ISRI, большой почти горизонтальный руль Mercedes с 3D-звездой,
  эргономичная приборная панель VDV (тахометр 0..30, спидометр 0..125, манометры 10 bar),
  блок клавиш 3 дверей (1-2-3), кассовый терминал/IBIS (Linie 10), кран стояночного тормоза;
- Пассажирский салон: 30 износостойких сидений с синей транспортной тканью DriveSim Transit
  на подиумах колёсных арок, моторном подиуме и низком полу + площадка для колясок напротив 2-й двери;
- Сеть ярко-жёлтых поручней (все жёстко закреплены в пол/подиумы и в потолок -> 0 floating!),
  оранжевые кнопки STOP, 3 жёлтых компостера билетов у всех 3 дверей и подвесные петли!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    assign_planar_uv,
)


def _make_bus_passenger_seat(name, x, y, z_floor_base, facing_y, col, parent, has_aisle_handle=True):
    """
    Строит аутентичное городское автобусное кресло Mercedes-Benz Citaro (1998):
    - Стальная консоль-ножка, жёстко вмурованная в пол/подиум (z_floor_base - 0.01 м -> 0 floating!);
    - Анатомическая пластиковая скорлупа (seat_shell_grey) + тканевые вставки сиденья и спинки (seat_fabric_bus);
    - Фирменная жёлтая верхняя ручка-поручень на углу спинки со стороны прохода!
    """
    rot_z = 0.0 if facing_y >= 0 else math.pi
    piv = make_empty(f"{name}_Piv", location=(x, y, z_floor_base), rotation=(0.0, 0.0, rot_z),
                     col=col, parent=parent, size=0.03)
    # Стальная опора-пьедестал в пол/подиум
    make_cylinder(f"{name}_Pedestal", radius=0.026, depth=0.42, segments=12, axis="Z",
                  location=(0.0, -0.02, 0.20), mat_name="chassis_frame_grey", col=col, parent=piv)
    make_box(f"{name}_FloorFlange", size=(0.14, 0.14, 0.022),
             location=(0.0, -0.02, 0.005), mat_name="chassis_black", col=col, parent=piv)
    make_box(f"{name}_UnderFrame", size=(0.38, 0.36, 0.032),
             location=(0.0, 0.02, 0.405), mat_name="chassis_black", col=col, parent=piv)

    # Пластиковый корпус сиденья и спинки (серый износостойкий полипропилен)
    make_box(f"{name}_ShellBase", size=(0.43, 0.42, 0.048),
             location=(0.0, 0.03, 0.435), bevel=0.015,
             mat_name="seat_shell_grey", col=col, parent=piv)
    make_box(f"{name}_ShellBack", size=(0.43, 0.055, 0.54),
             location=(0.0, -0.175, 0.715), rotation=(-0.16, 0.0, 0.0), bevel=0.018,
             mat_name="seat_shell_grey", col=col, parent=piv)

    # Тканевые подушки (синяя транспортная обивка DriveSim Transit)
    c1 = make_box(f"{name}_CushionSeat", size=(0.39, 0.38, 0.032),
                  location=(0.0, 0.035, 0.464), bevel=0.012,
                  mat_name="seat_fabric_bus", col=col, parent=piv)
    assign_planar_uv(c1.data, axis="Z")
    c2 = make_box(f"{name}_CushionBack", size=(0.38, 0.036, 0.45),
                  location=(0.0, -0.148, 0.715), rotation=(-0.16, 0.0, 0.0), bevel=0.012,
                  mat_name="seat_fabric_bus", col=col, parent=piv)
    assign_planar_uv(c2.data, axis="Y")

    # Жёлтая угловая ручка-поручень наверху спинки (классика городского Citaro!)
    if has_aisle_handle:
        sx_h = 1.0 if (x < 0 and facing_y >= 0) or (x > 0 and facing_y < 0) else -1.0
        make_tube_along_points(
            f"{name}_TopGrabHandle",
            [(sx_h * 0.14, -0.20, 0.96),
             (sx_h * 0.18, -0.22, 1.015),
             (sx_h * 0.225, -0.20, 0.95),
             (sx_h * 0.20, -0.18, 0.85)],
            radius=0.013, segments=8, samples=12, mat_name="handrail_yellow", col=col, parent=piv
        )


def _build_vdv_driver_cockpit(col, parent):
    """
    Кабина водителя стандарта VDV (Mercedes-Benz Citaro O 530, кадр 10_cockpit.jpg!):
    - Полуперегородка за водителем + откидная дверца кабины (open_door_RR!) с лотком кассы;
    - Пневмокресло водителя ISRI на гармошке;
    - Эргономичная гнутая приборная панель VDV (тахометр 0..30, спидометр 0..125, манометры 10 bar);
    - Правая консоль с 3 красными клавишами дверей (1, 2, 3), кнопками АКПП D-N-R и терминалом IBIS;
    - Огромный почти горизонтальный автобусный руль Mercedes-Benz с 3D-звездой (sw_piv!);
    - Педали газа и пневмотормоза + левый рычаг ручника (Feststellbremse)!
    """
    z_cab = S.Z_FLOOR + 0.16  # 0.500 м — уровень пола кабины водителя!

    # 1. Полуперегородка за спиной водителя (Y = +4.18, X = -1.21..-0.28)
    make_box("VDV_BackPartition_Lower", size=(0.94, 0.055, 1.02),
             location=(-0.74, 4.18, S.Z_FLOOR + 0.51), bevel=0.010,
             mat_name="interior_dash_vdv", col=col, parent=parent)
    # Верхняя трубчатая рама перегородки до потолочного короба (строго внутри ската крыши, БЕЗ пробоя наружу!)
    make_tube_along_points(
        "VDV_BackPartition_UpperFrame",
        [(-1.10, 4.18, 1.32), (-1.10, 4.18, 2.60), (-0.28, 4.18, 2.68), (-0.28, 4.18, 1.32)],
        radius=0.018, segments=10, samples=16, mat_name="handrail_yellow", col=col, parent=parent
    )

    # 2. Откидная полудверца кабины водителя с кассовым лотком (open_door_RR!)
    cab_door_piv = make_empty("VDV_CabDoor_Pivot", location=S.PIVOT_CAB_DOOR, col=col, parent=parent, size=0.05)
    px, py, pz = S.PIVOT_CAB_DOOR
    make_box("VDV_CabDoor_Panel", size=(0.045, 0.88, 0.92),
             location=(0.0, 0.44, (S.Z_FLOOR + 0.52) - pz), bevel=0.012,
             mat_name="interior_dash_vdv", col=col, parent=cab_door_piv)
    make_box("VDV_CabDoor_CashTray", size=(0.24, 0.34, 0.042),
             location=(0.06, 0.56, (S.Z_FLOOR + 0.98) - pz), bevel=0.008,
             mat_name="interior_wall_light", col=col, parent=cab_door_piv)
    make_box("VDV_CabDoor_CashDispenser", size=(0.14, 0.18, 0.16),
             location=(-0.02, 0.62, (S.Z_FLOOR + 1.07) - pz), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=cab_door_piv)

    # 3. Пневмокресло водителя ISRI (высокая спинка, гофра пневмоподвески, подголовник, подлокотник!)
    xd, yd = -0.74, 4.64
    make_cylinder("VDV_DriverSeat_AirAccordion", radius=0.145, depth=0.32, segments=20, axis="Z",
                  location=(xd, yd, z_cab + 0.155), mat_name="rubber_black", col=col, parent=parent)
    make_box("VDV_DriverSeat_BasePlate", size=(0.36, 0.36, 0.028),
             location=(xd, yd, z_cab + 0.01), mat_name="chassis_black", col=col, parent=parent)
    sc = make_box("VDV_DriverSeat_Cushion", size=(0.50, 0.48, 0.11),
                  location=(xd, yd + 0.04, z_cab + 0.36), bevel=0.028,
                  mat_name="seat_fabric_bus", col=col, parent=parent)
    assign_planar_uv(sc.data, axis="Z")
    sb = make_box("VDV_DriverSeat_Backrest", size=(0.48, 0.11, 0.72),
                  location=(xd, yd - 0.18, z_cab + 0.74), rotation=(-0.14, 0.0, 0.0), bevel=0.032,
                  mat_name="seat_fabric_bus", col=col, parent=parent)
    assign_planar_uv(sb.data, axis="Y")
    for sx_p, ptag in [(-0.075, "L"), (0.075, "R")]:
        make_cylinder(f"VDV_DriverSeat_HeadrestPost_{ptag}", radius=0.009, depth=0.18, segments=10, axis="Z",
                      location=(xd + sx_p, yd - 0.22, z_cab + 1.09), rotation=(-0.14, 0.0, 0.0),
                      mat_name="chrome", col=col, parent=parent)
    make_box("VDV_DriverSeat_Headrest", size=(0.28, 0.09, 0.22),
             location=(xd, yd - 0.23, z_cab + 1.18), bevel=0.026,
             mat_name="black_leather", col=col, parent=parent)
    make_cylinder("VDV_DriverSeat_ArmrestPin", radius=0.018, depth=0.10, segments=12, axis="X",
                  location=(xd + 0.23, yd - 0.13, z_cab + 0.62), mat_name="chassis_black", col=col, parent=parent)
    make_box("VDV_DriverSeat_ArmrestR", size=(0.075, 0.34, 0.055),
             location=(xd + 0.27, yd + 0.02, z_cab + 0.62), bevel=0.012,
             mat_name="black_leather", col=col, parent=parent)

    # 4. Эргономичная панель приборов стандарта VDV (глубокий обволакивающий корпус от -X до центра!)
    # Передняя полка под лобовым стеклом (от -1.20 до +1.18)
    make_box("VDV_FrontDash_Shelf", size=(2.36, 0.44, 0.18),
             location=(0.0, 5.56, 1.12), bevel=0.025,
             mat_name="interior_dash_vdv", col=col, parent=parent)
    # Нижний защитный щиток перед ногами водителя и входом 1-й двери
    make_box("VDV_FrontDash_LowerSkirt", size=(2.32, 0.24, 0.66),
             location=(0.0, 5.54, 0.72), bevel=0.020,
             mat_name="interior_dash_vdv", col=col, parent=parent)

    # Центральный козырёк и наклонная панель VDV прямо перед водителем (наклон -0.38 -> циферблаты смотрят вверх на водителя!)
    make_box("VDV_Cluster_Pod", size=(0.66, 0.24, 0.28),
             location=(xd, 5.36, 1.24), rotation=(-0.38, 0.0, 0.0), bevel=0.022,
             mat_name="interior_dash_vdv", col=col, parent=parent)
    cl_scr = make_box("VDV_Cluster_Screen", size=(0.58, 0.016, 0.220),
                      location=(xd, 5.235, 1.275), rotation=(-0.38, 0.0, 0.0),
                      mat_name="vdv_cluster", col=col, parent=parent)
    assign_planar_uv(cl_scr.data, axis="Y", flip_x=False)

    # Правое крыло панели VDV (развёрнуто к водителю, чётко справа от руля без перекрытия!): клавиши 1-2-3 + АКПП D-N-R!
    make_box("VDV_RightWing_Console", size=(0.38, 0.34, 0.26),
             location=(-0.27, 5.15, 1.02), rotation=(-0.26, 0.0, -0.38), bevel=0.020,
             mat_name="interior_dash_vdv", col=col, parent=parent)
    # 3 физические объёмные кнопки открытия дверей 1, 2, 3 (красные с подсветкой!)
    for idx in range(3):
        bx = -0.36 + idx * 0.075
        by = 5.06 + idx * 0.032
        make_box(f"VDV_DoorButton_{idx+1}", size=(0.050, 0.044, 0.048),
                 location=(bx, by, 1.152), rotation=(-0.26, 0.0, -0.38), bevel=0.004,
                 mat_name="door_switch_red", col=col, parent=parent)
    # Кнопки селектора АКПП Voith/ZF (D, N, R) рядом с клавишами дверей
    for idx, mcol in enumerate(["door_switch_blue", "interior_wall_light", "door_switch_red"]):
        make_box(f"VDV_GearBtn_{idx}", size=(0.036, 0.032, 0.042),
                 location=(-0.39 + idx * 0.044, 5.14 + idx * 0.018, 1.168),
                 rotation=(-0.26, 0.0, -0.38), bevel=0.003, mat_name=mcol, col=col, parent=parent)

    # Терминал IBIS-Plus ("LINIE 10 · HAUPTBAHNHOF") на стойке справа от щитка VDV!
    make_box("VDV_IBIS_MountPost", size=(0.06, 0.06, 0.24),
             location=(-0.20, 5.26, 1.24), mat_name="chassis_black", col=col, parent=parent)
    make_box("VDV_IBIS_Housing", size=(0.32, 0.10, 0.165),
             location=(-0.20, 5.24, 1.39), rotation=(-0.12, 0.0, -0.45), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    ib_scr = make_box("VDV_IBIS_Screen", size=(0.29, 0.014, 0.140),
                      location=(-0.222, 5.192, 1.395), rotation=(-0.12, 0.0, -0.45),
                      mat_name="ibis_panel", col=col, parent=parent)
    assign_planar_uv(ib_scr.data, axis="Y", flip_x=False)

    # Левая боковая консоль водителя: кран стояночного пневмотормоза (Feststellbremse!) и дефлекторы
    make_box("VDV_LeftConsole", size=(0.20, 0.72, 0.34),
             location=(-1.12, 5.12, 0.78), bevel=0.018,
             mat_name="interior_dash_vdv", col=col, parent=parent)
    make_cylinder("VDV_ParkBrake_LeverShaft", radius=0.012, depth=0.18, axis="Z",
                  location=(-1.06, 5.04, 1.02), rotation=(-0.30, 0.0, 0.0),
                  mat_name="machined_steel", col=col, parent=parent)
    make_box("VDV_ParkBrake_Handle", size=(0.042, 0.088, 0.036),
             location=(-1.06, 5.015, 1.095), bevel=0.008,
             mat_name="stop_button_orange", col=col, parent=parent)

    # 5. БОЛЬШОЙ ПОЧТИ ГОРИЗОНТАЛЬНЫЙ АВТОБУСНЫЙ РУЛЬ MERCEDES-BENZ (Ø 0.46 м, наклон ~28°!) + 3D-звезда!
    make_cylinder("VDV_SteeringColumn", radius=0.050, depth=0.58, segments=22, axis="Z",
                  location=(xd, 5.16, 0.76), rotation=(0.45, 0.0, 0.0),
                  mat_name="trim_black_matte", col=col, parent=parent)
    for sx_s, stag in [(-1, "L"), (1, "R")]:
        make_cylinder(f"VDV_ColumnStalk_{stag}", radius=0.009, depth=0.17, axis="X",
                      location=(xd + sx_s * 0.10, 5.10, 0.99),
                      mat_name="trim_black_matte", col=col, parent=parent)

    # Пивот руля (почти горизонтальный автобусный угол -0.48 рад -> 3D-звезда и обод открыты, приборка полностью видна!)
    sw_piv = make_empty("VDV_SteeringWheel_Pivot", location=(xd, 5.04, 1.03),
                        rotation=(-0.48, 0.0, 0.0), col=col, parent=parent, size=0.06)
    # Обод большого автобусного руля (Ø 0.48 м -> R = 0.24 м, тор в плоскости XY локально!)
    bm_rw = bmesh.new()
    n_maj, n_min = 40, 14
    r_maj, r_min = 0.238, 0.019
    rings = []
    for i in range(n_maj):
        a = 2.0 * math.pi * i / n_maj
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for j in range(n_min):
            b = 2.0 * math.pi * j / n_min
            rr = r_maj + r_min * math.cos(b)
            ring.append(bm_rw.verts.new((rr * ca, rr * sa, r_min * math.sin(b))))
        rings.append(ring)
    for i in range(n_maj):
        i2 = (i + 1) % n_maj
        for j in range(n_min):
            j2 = (j + 1) % n_min
            bm_rw.faces.new((rings[i][j], rings[i2][j], rings[i2][j2], rings[i][j2]))
    create_mesh_object("VDV_SteeringWheel_Rim", bm_rw, mat_name="black_leather", col=col, parent=sw_piv,
                       smooth=True, edge_split_deg=45.0)
    # Центральная ступица + 2 массивные горизонтальные спицы + нижняя спица + 3D-звезда Mercedes-Benz!
    make_cylinder("VDV_SteeringWheel_Hub", radius=0.082, depth=0.052, segments=28, axis="Z",
                  location=(0.0, 0.0, -0.012), bevel=0.012,
                  mat_name="black_leather", col=col, parent=sw_piv)
    for ang_deg in (0.0, 180.0, -90.0):
        a = math.radians(ang_deg)
        make_box(f"VDV_SteeringWheel_Spoke_{int(ang_deg)}", size=(0.165, 0.044, 0.028),
                 location=(0.145 * math.cos(a), 0.145 * math.sin(a), -0.008),
                 rotation=(0.0, 0.0, a), bevel=0.008,
                 mat_name="black_leather", col=col, parent=sw_piv)
    # Хромированное кольцо + 3 луча звезды Mercedes на ступице руля
    make_hollow_cylinder("VDV_WheelStar_Ring", r_outer=0.036, r_inner=0.030, depth=0.008,
                         segments=28, axis="Z", location=(0.0, 0.0, 0.017),
                         mat_name="chrome", col=col, parent=sw_piv)
    for k in range(3):
        a = math.radians(90.0 + k * 120.0)
        make_box(f"VDV_WheelStar_Ray_{k}", size=(0.006, 0.032, 0.007),
                 location=(0.015 * math.cos(a), 0.015 * math.sin(a), 0.017),
                 rotation=(0.0, 0.0, a - math.pi * 0.5),
                 mat_name="chrome", col=col, parent=sw_piv)

    # Педали газа и пневматического тормоза (на полу кабины)
    make_box("VDV_Pedal_Brake", size=(0.11, 0.16, 0.025),
             location=(xd - 0.06, 5.28, z_cab + 0.045), rotation=(0.45, 0.0, 0.0),
             mat_name="rubber_black", col=col, parent=parent)
    make_box("VDV_Pedal_Gas", size=(0.065, 0.22, 0.020),
             location=(xd + 0.10, 5.30, z_cab + 0.065), rotation=(0.55, 0.0, 0.0),
             mat_name="rubber_black", col=col, parent=parent)

    # Салонное панорамное зеркало обзора пассажиров (на жёстком кронштейне от крыши!)
    make_cylinder("VDV_SalonMirror_Stem", radius=0.012, depth=0.22, axis="Z",
                  location=(-0.38, 5.56, 2.58), mat_name="chassis_black", col=col, parent=parent)
    make_box("VDV_SalonMirror_Frame", size=(0.36, 0.035, 0.11),
             location=(-0.38, 5.56, 2.46), rotation=(0.12, 0.0, -0.22), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("VDV_SalonMirror_Glass", size=(0.33, 0.010, 0.09),
             location=(-0.385, 5.542, 2.46), rotation=(0.12, 0.0, -0.22),
             mat_name="mirror_chrome", col=col, parent=parent)

    return sw_piv, cab_door_piv


def _build_passenger_seats_and_wheelchair_bay(col, parent):
    """Размещает 30 пассажирских сидений по всему 12-метровому салону + площадку для колясок напротив 2-й двери!"""
    z_fl = S.Z_FLOOR              # 0.340 м
    z_pf = 1.030                  # верхняя площадка подиума над передними арками (строго ВЫШЕ шин 22.5"!)
    z_pr = 1.030                  # верхняя площадка подиума над задними спаренными арками!
    z_pg = S.Z_FLOOR + 0.440      # 0.780 м (подиум над АКПП позади задней арки!)
    z_eng = 1.380 + 0.025         # 1.405 м (верхняя полка над задним мотором OM 906!)

    seats = [
        # --- ЛЕВЫЙ БОРТ (-X): 18 мест ---
        # Над передней левой аркой (2 одиночных просторных кресла без пересечений!)
        (-0.96,  3.62, z_pf, -1),
        (-0.96,  2.88, z_pf,  1),
        # Средний низкий пол до колясочной площадки (2 двойных ряда = 4 места)
        (-0.98,  2.08, z_fl,  1), (-0.54,  2.08, z_fl,  1),
        (-0.98,  1.28, z_fl,  1), (-0.54,  1.28, z_fl,  1),
        # Позади колясочной площадки на низком полу (2 двойных ряда = 4 места)
        (-0.98, -0.88, z_fl,  1), (-0.54, -0.88, z_fl,  1),
        (-0.98, -1.62, z_fl,  1), (-0.54, -1.62, z_fl,  1),
        # Над задней левой аркой (4 места с чистым шагом 0.43 м) и подиумом АКПП (4 места)
        (-1.00, -2.28, z_pr, -1), (-0.57, -2.28, z_pr, -1),
        (-1.00, -2.98, z_pr,  1), (-0.57, -2.98, z_pr,  1),
        (-0.98, -3.72, z_pg,  1), (-0.54, -3.72, z_pg,  1),
        (-0.98, -4.38, z_pg,  1), (-0.54, -4.38, z_pg,  1),

        # --- ПРАВЫЙ БОРТ (+X, строго между 3 дверными проёмами!): 8 мест ---
        # Над передней правой аркой (2 одиночных кресла)
        ( 0.96,  3.62, z_pf, -1),
        ( 0.96,  2.88, z_pf,  1),
        # 2 одиночных приоритетных места перед 2-й дверью (2 места)
        ( 0.98,  2.06, z_fl,  1),
        ( 0.98,  1.28, z_fl,  1),
        # Между 2-й дверью и задней аркой (2 двойных ряда на низком полу -> 4 места)
        ( 0.98, -0.92, z_fl,  1), ( 0.54, -0.92, z_fl,  1),
        ( 0.98, -1.64, z_fl,  1), ( 0.54, -1.64, z_fl,  1),

        # --- ЗАДНИЙ РЯД НАД МОТОРНЫМ ОТСЕКОМ OM 906 hLA: 4 места (итого ровно 30 сидений!) ---
        (-0.88, -5.28, z_eng, 1),
        (-0.30, -5.28, z_eng, 1),
        ( 0.28, -5.28, z_eng, 1),
        ( 0.86, -5.28, z_eng, 1),
    ]
    for idx, (sx, sy, sz, sf) in enumerate(seats):
        _make_bus_passenger_seat(f"PassSeat_{idx+1:02d}", sx, sy, sz, sf, col, parent,
                                 has_aisle_handle=(abs(sx) < 0.70 or sx > 0.80))

    # Ступеньки подъёма к заднему ряду над моторным отсеком (на левом проходе)
    make_box("Salon_RearStep_1", size=(0.68, 0.30, 0.34),
             location=(-0.06, -4.55, S.Z_FLOOR + 0.17), bevel=0.010,
             mat_name="bus_floor_altro", col=col, parent=parent)
    make_box("Salon_RearStep_2", size=(0.68, 0.28, 0.68),
             location=(-0.06, -4.82, S.Z_FLOOR + 0.34), bevel=0.010,
             mat_name="bus_floor_altro", col=col, parent=parent)

    # ПЛОЩАДКА ДЛЯ ИНВАЛИДНЫХ И ДЕТСКИХ КОЛЯСОК (напротив средней 2-й двери с рампой, X = -1.16, Y = -0.35..+0.78!)
    # Мягкая упорная спинка для колясок на левом борту + откидной поручень безопасности!
    make_box("WheelchairBay_BackPad", size=(0.08, 1.05, 0.42),
             location=(-1.175, 0.22, 0.84), bevel=0.022,
             mat_name="seat_fabric_bus", col=col, parent=parent)
    make_box("WheelchairBay_FloorMark", size=(0.82, 1.15, 0.006),
             location=(-0.74, 0.22, S.Z_FLOOR + 0.003),
             mat_name="livery_drivesim_blue", col=col, parent=parent)
    # 2 откидных сиденья (в поднятом сложенном виде вдоль левого борта колясочной площадки)
    for k, yk in enumerate([-0.08, 0.50]):
        make_box(f"WheelchairBay_TipUpSeat_{k}", size=(0.075, 0.42, 0.38),
                 location=(-1.14, yk, 0.56), bevel=0.014,
                 mat_name="seat_fabric_bus", col=col, parent=parent)


def _build_yellow_handrails_stops_and_validators(col, parent):
    """
    Полная сеть фирменных ЖЁЛТЫХ ПОРУЧНЕЙ Mercedes-Benz Citaro (RAL 1021):
    - КАЖДЫЙ вертикальный поручень идёт строго от пола/подиума (Z - 0.01 м) до самого потолка (Z = 2.75 м),
      что гарантирует 0 floating по BVH и 100% инженерный реализм!
    - 2 длинных потолочных продольных поручня + подвесные кронштейны к потолку + 14 петель-ручек;
    - Оградительные поручни у всех 3 дверных проёмов (видны на кадре 11_door_card.jpg!);
    - 10 оранжевых кнопок STOP на вертикальных стойках + 3 жёлтых компостера билетов у всех 3 дверей!
    """
    z_ceil = 2.755
    z_rail_hi = 2.160

    # 1. Два длинных потолочных продольных жёлтых поручня (X = ±0.42 м, Y = +4.40..-4.35)
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_cylinder(f"Handrail_OverheadLong_{tag}", radius=0.018, depth=8.75, segments=14, axis="Y",
                      location=(sx * 0.42, 0.025, z_rail_hi), mat_name="handrail_yellow", col=col, parent=parent)
        # Потолочные стойки-кронштейны к потолку (каждые 1.75 м -> жёсткое крепление!)
        for idx, ys in enumerate([4.15, 2.40, 0.65, -1.10, -2.85, -4.25]):
            make_cylinder(f"Handrail_CeilDrop_{tag}_{idx}", radius=0.014, depth=z_ceil - z_rail_hi + 0.02,
                          segments=10, axis="Z", location=(sx * 0.42, ys, 0.5 * (z_ceil + z_rail_hi)),
                          mat_name="handrail_yellow", col=col, parent=parent)
        # 7 подвесных ремешков-петель для стоящих пассажиров на каждом продольном поручне
        for idx, yg in enumerate([3.55, 2.25, 0.95, 0.15, -0.65, -2.05, -3.55]):
            make_tube_along_points(
                f"Handrail_GrabLoop_{tag}_{idx}",
                [(sx * 0.42, yg, z_rail_hi + 0.012),
                 (sx * 0.42, yg - 0.04, z_rail_hi - 0.16),
                 (sx * 0.42, yg + 0.04, z_rail_hi - 0.16),
                 (sx * 0.42, yg, z_rail_hi + 0.012)],
                radius=0.008, segments=6, samples=10, mat_name="trim_black_matte", col=col, parent=parent
            )

    # 2. 16 вертикальных напольно-потолочных жёлтых стоек-поручней (вмонтированы в пол/подиум И в потолок!)
    # Формат: (name, x, y, z_bot, has_stop_btn, has_validator)
    stanchions = [
        # Входная зона 1-й двери (передняя дверь)
        ("D1_Front",    0.78,  5.34, S.Z_FLOOR,        False, False),
        ("D1_Rear",     0.44,  4.08, S.Z_FLOOR,        True,  True),
        # Средний проход перед 2-й дверью
        ("MidF_L",     -0.42,  2.42, S.Z_FLOOR,        True,  False),
        ("MidF_R",      0.42,  2.42, S.Z_FLOOR,        False, False),
        ("MidF2_L",    -0.42,  0.90, S.Z_FLOOR,        True,  False),
        # Зона 2-й (средней) двери + колясочная площадка!
        ("D2_Front",    0.44,  0.88, S.Z_FLOOR,        True,  True),
        ("D2_Rear",     0.44, -0.38, S.Z_FLOOR,        True,  False),
        ("D2_SideWall", 1.12,  0.88, S.Z_FLOOR,        False, False),
        ("D2_SideRear", 1.12, -0.38, S.Z_FLOOR,        False, False),
        ("WC_Bay_L1",  -0.96,  0.76, S.Z_FLOOR,        True,  False),
        ("WC_Bay_L2",  -0.96, -0.38, S.Z_FLOOR,        True,  False),
        # Между 2-й и 3-й дверью
        ("MidR_L",     -0.42, -1.96, S.Z_FLOOR,        True,  False),
        ("MidR_R",      0.42, -1.96, S.Z_FLOOR,        False, False),
        # Зона 3-й (задней) двери!
        ("D3_Front",    0.44, -3.42, S.Z_FLOOR,        True,  True),
        ("D3_Rear",     0.44, -4.64, S.Z_FLOOR,        True,  False),
        ("D3_SideF",    1.12, -3.42, S.Z_FLOOR,        False, False),
    ]
    for stag, px, py, zb, has_stop, has_val in stanchions:
        z_top_local = min(z_ceil - 0.01, BS.eval_roof_z(px) - 0.075)
        h_pole = z_top_local - (zb - 0.015)
        zm = 0.5 * (z_top_local + zb - 0.015)
        make_cylinder(f"Stanchion_{stag}", radius=0.018, depth=h_pole, segments=14, axis="Z",
                      location=(px, py, zm), mat_name="handrail_yellow", col=col, parent=parent)
        # Напольный фланец крепления стойки (0 floating!)
        make_cylinder(f"Stanchion_Flange_{stag}", radius=0.036, depth=0.022, segments=14, axis="Z",
                      location=(px, py, zb + 0.008), mat_name="chassis_black", col=col, parent=parent)

        # Оранжевая/красная кнопка требования остановки "STOP" (надета прямо на жёлтую стойку!)
        if has_stop:
            make_box(f"StopButton_Housing_{stag}", size=(0.056, 0.056, 0.105),
                     location=(px, py, 1.38), bevel=0.008,
                     mat_name="trim_black_matte", col=col, parent=parent)
            make_box(f"StopButton_Cap_{stag}", size=(0.044, 0.064, 0.052),
                     location=(px, py, 1.38), bevel=0.006,
                     mat_name="stop_button_orange", col=col, parent=parent)

        # Немецкий компостер билетов (Fahrscheinentwerter) у каждой из 3 дверей!
        if has_val:
            make_box(f"TicketValidator_Mount_{stag}", size=(0.08, 0.06, 0.08),
                     location=(px + 0.03, py, 1.16), mat_name="chassis_black", col=col, parent=parent)
            make_box(f"TicketValidator_Body_{stag}", size=(0.135, 0.145, 0.245),
                     location=(px + 0.095, py, 1.16), bevel=0.014,
                     mat_name="validator_yellow", col=col, parent=parent)
            make_box(f"TicketValidator_Slot_{stag}", size=(0.095, 0.028, 0.036),
                     location=(px + 0.125, py + 0.068, 1.18), mat_name="trim_black_matte", col=col, parent=parent)

    # 3. Горизонтальные защитные барьеры-перегородки у всех 3 дверных проёмов (жёстко соединяют стойки с бортом!)
    door_guards = [
        ("D1_Guard", 0.44, 1.18, S.DOOR1_Y_REAR - 0.04, 1.05),
        ("D2_GuardF", 0.44, 1.18, S.DOOR2_Y_FRONT + 0.03, 1.05),
        ("D2_GuardR", 0.44, 1.18, S.DOOR2_Y_REAR - 0.03, 1.05),
        ("D3_GuardF", 0.44, 1.18, S.DOOR3_Y_FRONT + 0.03, 1.05),
    ]
    for gname, x0, x1, yg, zg in door_guards:
        make_cylinder(f"DoorGuard_TopRail_{gname}", radius=0.017, depth=(x1 - x0), segments=12, axis="X",
                      location=(0.5 * (x0 + x1), yg, zg), mat_name="handrail_yellow", col=col, parent=parent)
        make_cylinder(f"DoorGuard_MidRail_{gname}", radius=0.015, depth=(x1 - x0), segments=12, axis="X",
                      location=(0.5 * (x0 + x1), yg, zg - 0.34), mat_name="handrail_yellow", col=col, parent=parent)
        make_box(f"DoorGuard_Panel_{gname}", size=(x1 - x0 - 0.06, 0.022, 0.32),
                 location=(0.5 * (x0 + x1), yg, zg - 0.17), bevel=0.005,
                 mat_name="interior_wall_light", col=col, parent=parent)

    # Горизонтальный жёлтый поручень безопасности на колясочной площадке (связывает WC_Bay_L1 и WC_Bay_L2!)
    make_cylinder("WheelchairBay_SideHandrail", radius=0.018, depth=1.16, segments=12, axis="Y",
                  location=(-0.96, 0.19, 0.92), mat_name="handrail_yellow", col=col, parent=parent)


def build_interior(root):
    """Главная функция сборки кабины водителя VDV, пассажирского салона (30 кресел) и сети жёлтых поручней."""
    col_cab = get_or_create_collection("09_Cockpit_VDV_Driver")
    col_sal = get_or_create_collection("10_Passenger_Salon_Handrails")

    sw_piv, cab_door_piv = _build_vdv_driver_cockpit(col_cab, root)
    _build_passenger_seats_and_wheelchair_bay(col_sal, root)
    _build_yellow_handrails_stops_and_validators(col_sal, root)
    return sw_piv, cab_door_piv
