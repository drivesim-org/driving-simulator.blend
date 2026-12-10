# -*- coding: utf-8 -*-
"""
Высокий магистральный интерьер кабины Mercedes-Benz Actros MP1 (1996, L-Cab / MegaSpace):
- ВСЕ элементы дочерние к Cab_Tilt_Pivot, поэтому безупречно откидываются вперёд вместе с кабиной!
- Опоясывающая водителя асимметричная панель приборов Actros MP1 (кокпит повёрнут к водителю!);
- Классический щиток приборов грузовика (0..125 km/h + тахограф, тахометр с зелёной зоной,
  2 манометра пневмотормозов 0..10 бар, янтарный дисплей Telligent · ACTROS 1843);
- Большой наклонный 4-спицевый руль Mercedes-Benz Ø450 мм с 3D-звездой и рычагом ретардера (драйвер steer_angle_deg);
- Знаменитый ОТКИДНОЙ ДЖОЙСТИК КПП TELLIGENT прямо на правом подлокотнике водительского пневмокресла!;
- 2 высоких пневмокресла на гофрах с подлокотниками и ремнями безопасности + педальный узел;
- Широкая спальная полка (Liege) с простёганным матрасом, подушкой, одеялом и лампой чтения;
- Верхние вещевые отсеки над лобовым окном, обивка потолка и поручни входа!
"""

import math
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object, assign_planar_uv,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
)


def _loc(world_pt, origin):
    return (world_pt[0] - origin[0], world_pt[1] - origin[1], world_pt[2] - origin[2])


def _make_steering_wheel_star(name, radius, col, parent):
    """Миниатюрная хромированная 3D-звезда Mercedes в центре ступицы руля (лицом в -Y к водителю!)."""
    make_hollow_cylinder(f"{name}_Ring", r_outer=radius, r_inner=radius * 0.86, depth=0.008,
                         segments=28, axis="Y", location=(0.0, -0.022, 0.0),
                         mat_name="chrome", col=col, parent=parent)
    for k in range(3):
        a = math.radians(90.0 + k * 120.0)
        make_box(f"{name}_Ray_{k+1}", size=(0.006, 0.007, radius * 0.90),
                 location=(radius * 0.44 * math.cos(a), -0.022, radius * 0.44 * math.sin(a)),
                 rotation=(0.0, math.radians(90.0) - a, 0.0),
                 mat_name="chrome", col=col, parent=parent)


def _build_dashboard_and_steering(col, cab_piv):
    """Опоясывающая кабина-кокпит Actros MP1, приборка Telligent, ручник, педали и 4-спицевый руль."""
    O = S.PIVOT_CAB_TILT

    # 1. Главная балка торпедо по всей ширине кабины (Z = 1.98..2.18, Y = 2.46..2.80)
    make_box("Dash_UpperMainBeam", size=(2.26, 0.36, 0.16),
             location=_loc((0.0, 2.63, 2.11), O), bevel=0.028, bevel_segs=3,
             mat_name="interior_dash_dark", col=col, parent=cab_piv)
    make_box("Dash_LowerBody", size=(2.24, 0.28, 0.32),
             location=_loc((0.0, 2.65, 1.90), O), bevel=0.020,
             mat_name="interior_grey_plastic", col=col, parent=cab_piv)
    # Опоры торпедо к полу кабины
    for sx in (-1.04, 0.0, 1.04):
        make_box(f"Dash_FloorSupport_{sx:+.2f}", size=(0.14, 0.26, 0.36),
                 location=_loc((sx, 2.66, 1.66), O), mat_name="interior_dash_dark", col=col, parent=cab_piv)

    # 2. ВОДИТЕЛЬСКИЙ ЩИТОК ПРИБОРОВ ACTROS MP1 (X = -0.60, Y = 2.48, Z = 2.16)
    make_box("Dash_ClusterHood", size=(0.68, 0.26, 0.25),
             location=_loc((-0.60, 2.53, 2.21), O), bevel=0.028, bevel_segs=3,
             mat_name="interior_dash_dark", col=col, parent=cab_piv)
    make_box("Dash_ClusterBezel", size=(0.62, 0.05, 0.21),
             location=_loc((-0.60, 2.415, 2.19), O),
             rotation=(math.radians(-14.0), 0.0, 0.0), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=cab_piv)
    # Подсвеченная приборная панель 0..125 km/h + манометры 10 bar + Telligent · ACTROS 1843 (вынесена перед рамкой!)
    cl_face = make_box("Dash_ClusterFace_Actros", size=(0.56, 0.012, 0.185),
                       location=_loc((-0.60, 2.382, 2.19), O),
                       rotation=(math.radians(-14.0), 0.0, 0.0),
                       mat_name="gauge_cluster", col=col, parent=cab_piv)
    assign_planar_uv(cl_face.data, axis="Y", flip_x=False)

    # 3. ОПОЯСЫВАЮЩАЯ ЦЕНТРАЛЬНАЯ КОНСОЛЬ (РАЗВЁРНУТА К ВОДИТЕЛЮ НА +20° ВОКРУГ Z!)
    rot_c = (0.0, 0.0, math.radians(-20.0))
    make_box("Dash_CenterWrapConsole", size=(0.56, 0.30, 0.44),
             location=_loc((-0.08, 2.46, 2.00), O), rotation=rot_c, bevel=0.024,
             mat_name="interior_dash_dark", col=col, parent=cab_piv)
    # Верхний ряд квадратных фирменных кнопок Mercedes Actros (аварийка, блокировка моста, свет, пневма!)
    for idx in range(6):
        dx = -0.17 + idx * 0.068
        ca, sa = math.cos(math.radians(-20.0)), math.sin(math.radians(-20.0))
        bx = -0.08 + dx * ca + (-0.155) * (-sa)
        by = 2.46 + dx * sa + (-0.155) * ca
        bmat = "wire_red" if idx == 2 else ("cap_yellow" if idx == 4 else "trim_black_matte")
        make_box(f"Dash_MB_Switch_{idx+1}", size=(0.042, 0.028, 0.044),
                 location=_loc((bx, by, 2.14), O), rotation=rot_c, bevel=0.004,
                 mat_name=bmat, col=col, parent=cab_piv)

    # Магнитола MB Truckline + тахограф (на передней лицевой грани центральной консоли!)
    ca_c, sa_c = math.cos(math.radians(-20.0)), math.sin(math.radians(-20.0))
    rx_face = -0.08 + 0.02 * ca_c + (-0.156) * (-sa_c)
    ry_face =  2.46 + 0.02 * sa_c + (-0.156) * ca_c
    rad = make_box("Dash_MB_RadioTacho", size=(0.35, 0.016, 0.105),
                   location=_loc((rx_face, ry_face, 2.02), O),
                   rotation=(0.0, 0.0, math.radians(-20.0)),
                   mat_name="truck_radio_tacho", col=col, parent=cab_piv)
    assign_planar_uv(rad.data, axis="Y", flip_x=False)
    # Панель климата Actros Climate & Rest Heat (на лицевой грани консоли!)
    clim = make_box("Dash_Actros_Climate", size=(0.35, 0.016, 0.115),
                    location=_loc((rx_face, ry_face, 1.885), O),
                    rotation=(0.0, 0.0, math.radians(-20.0)),
                    mat_name="climate_panel", col=col, parent=cab_piv)
    assign_planar_uv(clim.data, axis="Y", flip_x=False)

    # Ручка СТОЯНОЧНОГО ПНЕВМОТОРМОЗА (классический грузовой ручник справа от руля на консоли!)
    make_box("Dash_ParkingBrake_Base", size=(0.075, 0.075, 0.11),
             location=_loc((-0.26, 2.34, 1.94), O), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=cab_piv)
    make_cylinder("Dash_ParkingBrake_Lever", radius=0.014, depth=0.11, axis="Y",
                  location=_loc((-0.26, 2.28, 1.95), O), rotation=(math.radians(18.0), 0.0, 0.0),
                  mat_name="wire_red", col=col, parent=cab_piv)

    # Пассажирская сторона торпедо: столик-бардачок и поручень пассажира
    make_box("Dash_PassGlovebox", size=(0.76, 0.08, 0.24),
             location=_loc((0.64, 2.51, 1.92), O), bevel=0.012,
             mat_name="interior_grey_plastic", col=col, parent=cab_piv)
    make_tube_along_points(
        "Dash_PassGrabBar",
        [_loc((0.36, 2.52, 2.08), O), _loc((0.36, 2.44, 2.08), O),
         _loc((0.92, 2.44, 2.08), O), _loc((0.92, 2.52, 2.08), O)],
        radius=0.016, segments=10, samples=14, mat_name="interior_dash_dark", col=col, parent=cab_piv
    )
    # 4 дефлектора обдува
    for idx, vx in enumerate((-1.02, -0.22, 0.28, 1.02)):
        make_box(f"Dash_AirVent_{idx+1}", size=(0.12, 0.04, 0.085),
                 location=_loc((vx, 2.48, 2.06), O), bevel=0.005,
                 mat_name="grille_graphite", col=col, parent=cab_piv)

    # 4. ПЕДАЛЬНЫЙ УЗЕЛ ГРУЗОВИКА (сцепление, широкий пневмотормоз, напольный газ!)
    for pname, px, pw, ph in (
        ("Pedal_Clutch", -0.76, 0.075, 0.095),
        ("Pedal_AirBrake", -0.60, 0.110, 0.105),
        ("Pedal_Throttle", -0.44, 0.068, 0.185),
    ):
        make_box(f"{pname}_Arm", size=(0.024, 0.036, 0.30),
                 location=_loc((px, 2.63, 1.72), O), rotation=(math.radians(-22.0), 0.0, 0.0),
                 mat_name="chassis_black", col=col, parent=cab_piv)
        make_box(f"{pname}_Pad", size=(pw, 0.028, ph),
                 location=_loc((px, 2.58, 1.60 if pname != "Pedal_Throttle" else 1.58), O),
                 rotation=(math.radians(34.0), 0.0, 0.0), bevel=0.005,
                 mat_name="rubber_black", col=col, parent=cab_piv)

    # 5. БОЛЬШОЙ НАКЛОННЫЙ 4-СПИЦЕВЫЙ РУЛЬ MERCEDES-BENZ (Ø 450 ММ) + КОЛОНКА + РЫЧАГ РЕТАРДЕРА!
    # Грузовой руль Actros наклонён довольно полого (около 36° от вертикали -> 54° от горизонтали)
    col_top = Vector(_loc((-0.60, 2.24, 2.13), O))
    col_bot = Vector(_loc((-0.60, 2.60, 1.62), O))
    make_tube_along_points("Steering_ColumnJacket", [col_bot, col_top], radius=0.056, segments=18, samples=8,
                           mat_name="interior_dash_dark", col=col, parent=cab_piv)
    # Подрулевые переключатели (левый — поворотники/дворники, правый — рычаг ретардера/моторного тормоза!)
    make_cylinder("Steering_Stalk_Left", radius=0.011, depth=0.19, axis="X",
                  location=_loc((-0.73, 2.28, 2.09), O), mat_name="trim_black_matte", col=col, parent=cab_piv)
    make_cylinder("Steering_Stalk_RetarderR", radius=0.012, depth=0.20, axis="X",
                  location=_loc((-0.46, 2.28, 2.09), O), mat_name="trim_black_matte", col=col, parent=cab_piv)

    # Пивот рулевого колеса (наклонён на +36° вокруг X -> вращение руля вокруг локальной оси Y!)
    sw_mount = make_empty("SteeringWheel_TiltMount", location=col_top,
                          rotation=(math.radians(-36.0), 0.0, 0.0), col=col, parent=cab_piv, size=0.08)
    sw_piv = make_empty("SteeringWheel_Pivot", location=(0.0, 0.0, 0.0),
                        col=col, parent=sw_mount, size=0.08)

    # Большой обод руля Ø 450 мм (R = 0.225 м, толщина сечения 0.022 м!)
    r_sw = 0.225
    rim_pts = [Vector((r_sw * math.cos(2 * math.pi * k / 32), -0.025, r_sw * math.sin(2 * math.pi * k / 32))) for k in range(32)]
    make_tube_along_points("SteeringWheel_Rim_450mm", rim_pts, radius=0.021, segments=12, samples=36,
                           closed=True, mat_name="black_leather", col=col, parent=sw_piv)
    # Массивная 4-спицевая ступица Actros MP1
    make_box("SteeringWheel_HubPad", size=(0.195, 0.068, 0.145),
             location=(0.0, 0.005, -0.01), bevel=0.024, bevel_segs=3,
             mat_name="black_leather", col=col, parent=sw_piv)
    # 4 широких спицы (две горизонтальные и две нижние под углом!)
    for sp_i, ang_deg in enumerate((-15.0, -60.0, -120.0, -165.0)):
        a = math.radians(ang_deg)
        make_tube_along_points(
            f"SteeringWheel_Spoke_{sp_i+1}",
            [(0.06 * math.cos(a), 0.005, 0.06 * math.sin(a)),
             (r_sw * math.cos(a), -0.025, r_sw * math.sin(a))],
            radius=0.018, segments=10, samples=6, mat_name="black_leather", col=col, parent=sw_piv
        )
    # Хромированная 3D-звезда Mercedes по центру ступицы руля!
    _make_steering_wheel_star("SteeringWheel_MB_Star", radius=0.034, col=col, parent=sw_piv)

    return sw_piv


def _build_air_seats_and_telligent_joystick(col, cab_piv):
    """2 высоких пневмокресла на гофрах + легендарный откидной ДЖОЙСТИК КПП TELLIGENT на подлокотнике водителя!"""
    O = S.PIVOT_CAB_TILT

    for sgn, tag in ((-1, "Driver"), (1, "Passenger")):
        xc = sgn * 0.62
        yc = 1.84
        zf = S.Z_CAB_FLOOR  # 1.48

        # 1. Пневмооснование кресла (металлический цоколь + резиновая гофра пневмоподвески Grammer!)
        make_box(f"Seat_{tag}_FloorBase", size=(0.44, 0.44, 0.08),
                 location=_loc((xc, yc, zf + 0.04), O), bevel=0.008,
                 mat_name="chassis_black", col=col, parent=cab_piv)
        # Ребристая резиновая гофра пневмоподвески кресла (3 секции с плотным стыком!)
        for gi, zg in enumerate((zf + 0.11, zf + 0.18, zf + 0.25)):
            make_box(f"Seat_{tag}_AirBellow_{gi+1}", size=(0.42, 0.42, 0.082),
                     location=_loc((xc, yc, zg), O), bevel=0.014,
                     mat_name="rubber_black", col=col, parent=cab_piv)

        # 2. Широкая подушка пневмокресла (Z = 1.80) с боковой поддержкой
        make_box(f"Seat_{tag}_CushionBase", size=(0.52, 0.50, 0.11),
                 location=_loc((xc, yc + 0.03, zf + 0.34), O), bevel=0.026, bevel_segs=3,
                 mat_name="seat_bolster_dark", col=col, parent=cab_piv)
        sc = make_box(f"Seat_{tag}_CushionFabric", size=(0.34, 0.44, 0.035),
                      location=_loc((xc, yc + 0.03, zf + 0.39), O), bevel=0.010,
                      mat_name="seat_center_fabric", col=col, parent=cab_piv)
        assign_planar_uv(sc.data, axis="Z")

        # 3. Высокая анатомическая спинка со встроенным подголовником (Z = 1.85..2.72!)
        make_box(f"Seat_{tag}_Backrest", size=(0.50, 0.13, 0.72),
                 location=_loc((xc, yc - 0.19, zf + 0.72), O),
                 rotation=(math.radians(-10.0), 0.0, 0.0), bevel=0.030, bevel_segs=3,
                 mat_name="seat_bolster_dark", col=col, parent=cab_piv)
        sb = make_box(f"Seat_{tag}_BackFabric", size=(0.32, 0.035, 0.58),
                      location=_loc((xc, yc - 0.13, zf + 0.72), O),
                      rotation=(math.radians(-10.0), 0.0, 0.0), bevel=0.010,
                      mat_name="seat_center_fabric", col=col, parent=cab_piv)
        assign_planar_uv(sb.data, axis="Y")
        make_box(f"Seat_{tag}_Headrest", size=(0.28, 0.11, 0.22),
                 location=_loc((xc, yc - 0.25, zf + 1.14), O),
                 rotation=(math.radians(-6.0), 0.0, 0.0), bevel=0.028, bevel_segs=3,
                 mat_name="seat_bolster_dark", col=col, parent=cab_piv)

        # 4. Встроенный ремень безопасности + откидной внутренний подлокотник
        make_box(f"Seat_{tag}_SeatbeltStrap", size=(0.055, 0.018, 0.62),
                 location=_loc((xc + sgn * 0.20, yc - 0.10, zf + 0.74), O),
                 rotation=(math.radians(-10.0), sgn * math.radians(16.0), 0.0),
                 mat_name="seatbelt_black", col=col, parent=cab_piv)
        # Подлокотник со стороны прохода (у водителя справа -> на нём джойстик TELLIGENT!)
        arm_x = xc - sgn * 0.29
        make_box(f"Seat_{tag}_ArmrestPad", size=(0.085, 0.42, 0.068),
                 location=_loc((arm_x, yc - 0.02, zf + 0.56), O), bevel=0.018,
                 mat_name="interior_dash_dark", col=col, parent=cab_piv)
        make_box(f"Seat_{tag}_ArmrestHinge", size=(0.09, 0.08, 0.08),
                 location=_loc((xc - sgn * 0.24, yc - 0.18, zf + 0.56), O),
                 mat_name="chassis_black", col=col, parent=cab_piv)

        # === ЗНАМЕНИТЫЙ ОТКИДНОЙ ДЖОЙСТИК КПП TELLIGENT (16-МКПП) НА ПРАВОМ ПОДЛОКОТНИКЕ ВОДИТЕЛЯ! ===
        if sgn < 0:
            jx = arm_x + 0.01
            jy = yc + 0.20
            jz = zf + 0.58
            # Корпус селектора Telligent, пристыкованный прямо к переднему торцу подлокотника!
            make_box("Telligent_Shifter_Housing", size=(0.095, 0.14, 0.085),
                     location=_loc((jx, jy, jz), O), bevel=0.014,
                     mat_name="interior_grey_plastic", col=col, parent=cab_piv)
            # Эргономичная качающаяся рукоятка-джойстик переключения вперёд/назад (+1/-1 передача)
            make_box("Telligent_Shifter_Knob", size=(0.082, 0.075, 0.095),
                     location=_loc((jx, jy + 0.02, jz + 0.075), O),
                     rotation=(math.radians(14.0), 0.0, 0.0), bevel=0.018, bevel_segs=3,
                     mat_name="black_leather", col=col, parent=cab_piv)
            # Передний лепесток делителя половинок (Splitter Paddle) и оранжевая кнопка нейтрали N сбоку!
            make_box("Telligent_Splitter_Paddle", size=(0.068, 0.026, 0.052),
                     location=_loc((jx, jy + 0.064, jz + 0.068), O), bevel=0.006,
                     mat_name="chrome", col=col, parent=cab_piv)
            make_cylinder("Telligent_Neutral_Button", radius=0.014, depth=0.024, axis="X",
                          location=_loc((jx - 0.044, jy + 0.015, jz + 0.078), O),
                          mat_name="dipstick_orange", col=col, parent=cab_piv)

    # Невысокий вещевой бокс-столик на моторном тоннеле между креслами
    make_box("Cab_TunnelStorageBox", size=(0.48, 0.52, 0.16),
             location=_loc((0.0, 1.98, S.Z_CAB_FLOOR + 0.22), O), bevel=0.018,
             mat_name="interior_grey_plastic", col=col, parent=cab_piv)


def _build_sleeper_bunk_and_overhead(col, cab_piv):
    """Широкая спальная полка (Liege) с матрасом и подушкой + верхние вещевые отсеки над лобовым окном."""
    O = S.PIVOT_CAB_TILT

    # 1. ШИРОКАЯ СПАЛЬНАЯ ПОЛКА (LIEGE) вдоль всей задней стенки кабины L-Cab (Y = 0.78..1.44, ширина 2.16 м!)
    # Опорный каркас полки (связан со стенками кабины и полом)
    make_box("SleeperBunk_BaseFrame", size=(2.20, 0.68, 0.075),
             location=_loc((0.0, 1.12, 1.86), O), bevel=0.010,
             mat_name="interior_dash_dark", col=col, parent=cab_piv)
    for sx in (-0.82, 0.0, 0.82):
        make_box(f"SleeperBunk_SupportWall_{sx:+.2f}", size=(0.08, 0.64, 0.36),
                 location=_loc((sx, 1.12, 1.66), O), mat_name="interior_dash_dark", col=col, parent=cab_piv)
    # Толстый простёганный матрас спальника Actros MP1!
    mat_obj = make_box("SleeperBunk_Mattress", size=(2.16, 0.66, 0.145),
                       location=_loc((0.0, 1.12, 1.965), O), bevel=0.036, bevel_segs=3,
                       mat_name="bunk_mattress", col=col, parent=cab_piv)
    assign_planar_uv(mat_obj.data, axis="Z")
    # Мягкая подушка у левого борта и аккуратно сложенное одеяло у правого!
    make_box("SleeperBunk_Pillow", size=(0.46, 0.34, 0.115),
             location=_loc((-0.78, 1.10, 2.085), O),
             rotation=(0.0, math.radians(-8.0), math.radians(6.0)), bevel=0.038, bevel_segs=3,
             mat_name="bunk_pillow", col=col, parent=cab_piv)
    make_box("SleeperBunk_FoldedBlanket", size=(0.56, 0.44, 0.105),
             location=_loc((0.72, 1.12, 2.08), O), bevel=0.028, bevel_segs=3,
             mat_name="seat_center_fabric", col=col, parent=cab_piv)
    # Внутренняя мягкая задняя обшивка спальной зоны
    make_box("Sleeper_RearTrimLower", size=(2.24, 0.04, 0.88),
             location=_loc((0.0, 0.80, 1.88), O), mat_name="interior_light_trim", col=col, parent=cab_piv)

    # 2. ВЕРХНИЕ ВЕЩЕВЫЕ ОТСЕКИ НАД ЛОБОВЫМ ОКНОМ (3 дверцы + ниша тахографа/рации + козырьки!)
    make_box("Overhead_StorageMainBox", size=(2.18, 0.42, 0.28),
             location=_loc((0.0, 2.40, 3.19), O), bevel=0.020,
             mat_name="interior_light_trim", col=col, parent=cab_piv)
    for idx, ox in enumerate((-0.72, 0.0, 0.72)):
        make_box(f"Overhead_CompartmentDoor_{idx+1}", size=(0.64, 0.032, 0.22),
                 location=_loc((ox, 2.18, 3.19), O), bevel=0.008,
                 mat_name="interior_grey_plastic", col=col, parent=cab_piv)
        make_box(f"Overhead_CompartmentLatch_{idx+1}", size=(0.11, 0.024, 0.028),
                 location=_loc((ox, 2.16, 3.12), O), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=cab_piv)
    # 2 внутренних солнцезащитных козырька и потолочный плафон освещения кабины
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Interior_SunVisor_{tag}", size=(0.74, 0.022, 0.14),
                 location=_loc((sgn * 0.56, 2.58, 3.01), O),
                 rotation=(math.radians(-16.0), 0.0, 0.0), bevel=0.006,
                 mat_name="interior_light_trim", col=col, parent=cab_piv)
        # Вертикальный поручень подъёма в кабину на стойке B!
        make_tube_along_points(
            f"Cab_EntryGrabHandle_{tag}",
            [_loc((sgn * 1.12, 1.44, 1.62), O), _loc((sgn * 1.04, 1.44, 1.66), O),
             _loc((sgn * 1.04, 1.44, 2.18), O), _loc((sgn * 1.12, 1.44, 2.22), O)],
            radius=0.015, segments=8, samples=12, mat_name="trim_black_matte", col=col, parent=cab_piv
        )

    # Мягкая обивка высокого потолка кабины MegaSpace (Headliner) + плафон
    make_box("Cab_Headliner_Main", size=(2.18, 1.84, 0.045),
             location=_loc((0.0, 1.66, 3.29), O), bevel=0.012,
             mat_name="headliner_grey", col=col, parent=cab_piv)
    make_box("Cab_DomeLight", size=(0.24, 0.12, 0.028),
             location=_loc((0.0, 1.96, 3.26), O), bevel=0.006,
             mat_name="glass_marker_white", col=col, parent=cab_piv)


def build_interior(body_pivots):
    """Собирает весь интерьер высокой кабины Actros MP1 (дочерний к Cab_Tilt_Pivot!)."""
    col = get_or_create_collection("10_Interior_Cab_ActrosMP1")
    cab_piv = body_pivots["Cab_Tilt"]
    sw_piv = _build_dashboard_and_steering(col, cab_piv)
    _build_air_seats_and_telligent_joystick(col, cab_piv)
    _build_sleeper_bunk_and_overhead(col, cab_piv)
    return sw_piv
