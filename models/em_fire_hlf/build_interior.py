# -*- coding: utf-8 -*-
"""
Детализированный кокпит (унаследованный от Mercedes-Benz Actros MP1) и интерьер
отсека боевого расчёта (Gruppenkabine 1+8) пожарного автомобиля HLF 20/16:
- Кокпит: асимметричное торпедо Actros, щиток приборов HLF 20/16, пульт BOS-Funk & Sondersignal,
  пивот рулевого колеса SteeringWheel (4-спицевый руль Ø450 мм с 3D-звездой), педали,
  2 пневмокресла водителя и командира на гофрах + джойстик КПП Telligent;
- Кабина расчёта (Mannschaftsraum): два ряда сидений лицом друг к другу (3 против хода + 4 по ходу),
  4 ВСТРОЕННЫХ ДЫХАТЕЛЬНЫХ АППАРАТА SCBA (Atemschutzgeräte / PA) в спинках сидений расчёта
  с ярко-жёлтыми баллонами сжатого воздуха, латунными вентилями, редукторами, шлангами и ремнями!
"""

import math
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, assign_planar_uv,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
)


def _make_steering_wheel_star(name, radius, col, parent):
    """Миниатюрная хромированная 3D-звезда Mercedes в центре ступицы руля (лицом в -Y)."""
    make_hollow_cylinder(f"{name}_Ring", r_outer=radius, r_inner=radius * 0.86, depth=0.008,
                         segments=28, axis="Y", location=(0.0, -0.022, 0.0),
                         mat_name="chrome", col=col, parent=parent)
    for k in range(3):
        a = math.radians(90.0 + k * 120.0)
        make_box(f"{name}_Ray_{k+1}", size=(0.006, 0.007, radius * 0.90),
                 location=(radius * 0.44 * math.cos(a), -0.022, radius * 0.44 * math.sin(a)),
                 rotation=(0.0, math.radians(90.0) - a, 0.0),
                 mat_name="chrome", col=col, parent=parent)


def _build_dashboard_and_steering(col, root):
    """Торпедо Actros MP1, приборы HLF 20/16, пульт BOS-Funk/сирены, педали и пивот SteeringWheel."""
    dy = S.DY_FRONT          # +0.910
    zf = S.Z_CAB_FLOOR       # 1.420 (на 0.06 м ниже высокого MegaSpace!)
    dz = zf - 1.480          # -0.060

    # 1. Торпедо и нижняя панель
    make_box("Dash_UpperMainBeam", size=(2.26, 0.36, 0.16),
             location=(0.0, 2.63 + dy, 2.11 + dz), bevel=0.028, bevel_segs=3,
             mat_name="interior_dash_dark", col=col, parent=root)
    make_box("Dash_LowerBody", size=(2.24, 0.28, 0.32),
             location=(0.0, 2.65 + dy, 1.90 + dz), bevel=0.020,
             mat_name="interior_grey_plastic", col=col, parent=root)
    for sx in (-1.04, 0.0, 1.04):
        make_box(f"Dash_FloorSupport_{sx:+.2f}", size=(0.14, 0.26, 0.38),
                 location=(sx, 2.66 + dy, 1.65 + dz), mat_name="interior_dash_dark", col=col, parent=root)

    # 2. Щиток приборов водителя HLF 20/16
    make_box("Dash_ClusterHood", size=(0.68, 0.26, 0.24),
             location=(-0.60, 2.53 + dy, 2.20 + dz), bevel=0.028, bevel_segs=3,
             mat_name="interior_dash_dark", col=col, parent=root)
    make_box("Dash_ClusterBezel", size=(0.62, 0.05, 0.20),
             location=(-0.60, 2.415 + dy, 2.18 + dz),
             rotation=(math.radians(-14.0), 0.0, 0.0), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=root)
    cl_face = make_box("Dash_ClusterFace_HLF", size=(0.56, 0.012, 0.180),
                       location=(-0.60, 2.382 + dy, 2.18 + dz),
                       rotation=(math.radians(-14.0), 0.0, 0.0),
                       mat_name="gauge_cluster", col=col, parent=root)
    assign_planar_uv(cl_face.data, axis="Y", flip_x=False)

    # 3. Центральная консоль с пультом BOS-Funk 4m + Sondersignal (сирена / маяки!)
    rot_c = (0.0, 0.0, math.radians(-20.0))
    make_box("Dash_CenterWrapConsole", size=(0.56, 0.30, 0.44),
             location=(-0.08, 2.46 + dy, 1.99 + dz), rotation=rot_c, bevel=0.024,
             mat_name="interior_dash_dark", col=col, parent=root)
    ca_c, sa_c = math.cos(math.radians(-20.0)), math.sin(math.radians(-20.0))
    for idx in range(6):
        dx = -0.17 + idx * 0.068
        bx = -0.08 + dx * ca_c + (-0.155) * (-sa_c)
        by = 2.46 + dy + dx * sa_c + (-0.155) * ca_c
        bmat = "flasher_blue_led" if idx in (0, 1) else ("wire_red" if idx == 2 else ("cap_yellow" if idx == 4 else "trim_black_matte"))
        make_box(f"Dash_EmergencySwitch_{idx+1}", size=(0.042, 0.028, 0.044),
                 location=(bx, by, 2.13 + dz), rotation=rot_c, bevel=0.004,
                 mat_name=bmat, col=col, parent=root)

    rx_face = -0.08 + 0.02 * ca_c + (-0.156) * (-sa_c)
    ry_face = 2.46 + dy + 0.02 * sa_c + (-0.156) * ca_c
    rad = make_box("Dash_BOS_RadioSiren", size=(0.35, 0.016, 0.110),
                   location=(rx_face, ry_face, 2.01 + dz), rotation=rot_c,
                   mat_name="radio_siren_panel", col=col, parent=root)
    assign_planar_uv(rad.data, axis="Y", flip_x=False)
    clim = make_box("Dash_HLF_Climate", size=(0.35, 0.016, 0.112),
                    location=(rx_face, ry_face, 1.875 + dz), rotation=rot_c,
                    mat_name="climate_panel", col=col, parent=root)
    assign_planar_uv(clim.data, axis="Y", flip_x=False)

    # Стояночный пневмотормоз + тангента пожарной рации BOS-Funk на консоли
    make_box("Dash_ParkingBrake_Base", size=(0.075, 0.075, 0.11),
             location=(-0.26, 2.34 + dy, 1.93 + dz), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=root)
    make_cylinder("Dash_ParkingBrake_Lever", radius=0.014, depth=0.11, axis="Y",
                  location=(-0.26, 2.28 + dy, 1.94 + dz), rotation=(math.radians(18.0), 0.0, 0.0),
                  mat_name="wire_red", col=col, parent=root)

    # Сторона командира (Gruppenführer): поручень, ящик карт и трубка радиостанции!
    make_box("Dash_PassGlovebox", size=(0.76, 0.08, 0.24),
             location=(0.64, 2.51 + dy, 1.91 + dz), bevel=0.012,
             mat_name="interior_grey_plastic", col=col, parent=root)
    make_tube_along_points(
        "Dash_PassGrabBar",
        [(0.36, 2.52 + dy, 2.07 + dz), (0.36, 2.44 + dy, 2.07 + dz),
         (0.92, 2.44 + dy, 2.07 + dz), (0.92, 2.52 + dy, 2.07 + dz)],
        radius=0.016, segments=10, samples=14, mat_name="interior_dash_dark", col=col, parent=root
    )
    make_box("Dash_BOS_HandsetCradle", size=(0.07, 0.06, 0.16),
             location=(0.24, 2.49 + dy, 1.96 + dz), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=root)
    make_box("Dash_BOS_Handset", size=(0.055, 0.055, 0.19),
             location=(0.24, 2.45 + dy, 1.98 + dz), bevel=0.014,
             mat_name="gloss_black", col=col, parent=root)

    # 4. Педальный узел
    for pname, px, pw, ph in (
        ("Pedal_Clutch", -0.76, 0.075, 0.095),
        ("Pedal_AirBrake", -0.60, 0.110, 0.105),
        ("Pedal_Throttle", -0.44, 0.068, 0.185),
    ):
        make_box(f"{pname}_Arm", size=(0.024, 0.036, 0.30),
                 location=(px, 2.63 + dy, 1.72 + dz), rotation=(math.radians(-22.0), 0.0, 0.0),
                 mat_name="chassis_black", col=col, parent=root)
        make_box(f"{pname}_Pad", size=(pw, 0.028, ph),
                 location=(px, 2.58 + dy, (1.60 if pname != "Pedal_Throttle" else 1.58) + dz),
                 rotation=(math.radians(34.0), 0.0, 0.0), bevel=0.005,
                 mat_name="rubber_black", col=col, parent=root)

    # 5. Рулевая колонка + ТОЧНЫЙ ПИВОТ SteeringWheel (вращается вокруг локальной оси Y!)
    col_top = Vector((-0.60, 2.24 + dy, 2.11 + dz))
    col_bot = Vector((-0.60, 2.60 + dy, 1.60 + dz))
    make_tube_along_points("Steering_ColumnJacket", [col_bot, col_top], radius=0.056, segments=18, samples=8,
                           mat_name="interior_dash_dark", col=col, parent=root)
    make_cylinder("Steering_Stalk_Left", radius=0.011, depth=0.19, axis="X",
                  location=(-0.73, 2.28 + dy, 2.07 + dz), mat_name="trim_black_matte", col=col, parent=root)
    make_cylinder("Steering_Stalk_RetarderR", radius=0.012, depth=0.20, axis="X",
                  location=(-0.46, 2.28 + dy, 2.07 + dz), mat_name="trim_black_matte", col=col, parent=root)

    sw_mount = make_empty("SteeringWheel_TiltMount", location=col_top,
                          rotation=(math.radians(-36.0), 0.0, 0.0), col=col, parent=root, size=0.08)
    sw_piv = make_empty("SteeringWheel", location=(0.0, 0.0, 0.0),
                        col=col, parent=sw_mount, size=0.10)

    r_sw = 0.225
    rim_pts = [Vector((r_sw * math.cos(2 * math.pi * k / 32), -0.025, r_sw * math.sin(2 * math.pi * k / 32))) for k in range(32)]
    make_tube_along_points("SteeringWheel_Rim_450mm", rim_pts, radius=0.021, segments=12, samples=36,
                           closed=True, mat_name="black_leather", col=col, parent=sw_piv)
    make_box("SteeringWheel_HubPad", size=(0.195, 0.068, 0.145),
             location=(0.0, 0.005, -0.01), bevel=0.024, bevel_segs=3,
             mat_name="black_leather", col=col, parent=sw_piv)
    for sp_i, ang_deg in enumerate((-15.0, -60.0, -120.0, -165.0)):
        a = math.radians(ang_deg)
        make_tube_along_points(
            f"SteeringWheel_Spoke_{sp_i+1}",
            [(0.06 * math.cos(a), 0.005, 0.06 * math.sin(a)),
             (r_sw * math.cos(a), -0.025, r_sw * math.sin(a))],
            radius=0.018, segments=10, samples=6, mat_name="black_leather", col=col, parent=sw_piv
        )
    _make_steering_wheel_star("SteeringWheel_MB_Star", radius=0.034, col=col, parent=sw_piv)

    return sw_piv


def _build_front_seats_and_console(col, root):
    """2 передних пневмокресла (водитель + командир Gruppenführer) + джойстик Telligent + фонари."""
    dy = S.DY_FRONT
    zf = S.Z_CAB_FLOOR

    for sgn, tag in ((-1, "Driver"), (1, "Commander")):
        xc = sgn * 0.64
        yc = 1.84 + dy  # +2.75

        make_box(f"Seat_{tag}_FloorBase", size=(0.44, 0.44, 0.08),
                 location=(xc, yc, zf + 0.04), bevel=0.008, mat_name="chassis_black", col=col, parent=root)
        for gi, zg in enumerate((zf + 0.10, zf + 0.17, zf + 0.24)):
            make_box(f"Seat_{tag}_AirBellow_{gi+1}", size=(0.42, 0.42, 0.082),
                     location=(xc, yc, zg), bevel=0.014, mat_name="rubber_black", col=col, parent=root)

        make_box(f"Seat_{tag}_CushionBase", size=(0.52, 0.50, 0.11),
                 location=(xc, yc + 0.03, zf + 0.33), bevel=0.026, bevel_segs=3,
                 mat_name="seat_bolster_dark", col=col, parent=root)
        sc = make_box(f"Seat_{tag}_CushionFabric", size=(0.34, 0.44, 0.035),
                      location=(xc, yc + 0.03, zf + 0.38), bevel=0.010,
                      mat_name="seat_center_fabric", col=col, parent=root)
        assign_planar_uv(sc.data, axis="Z")

        make_box(f"Seat_{tag}_Backrest", size=(0.50, 0.13, 0.68),
                 location=(xc, yc - 0.19, zf + 0.69), rotation=(math.radians(-10.0), 0.0, 0.0),
                 bevel=0.030, bevel_segs=3, mat_name="seat_bolster_dark", col=col, parent=root)
        sb = make_box(f"Seat_{tag}_BackFabric", size=(0.32, 0.035, 0.54),
                      location=(xc, yc - 0.13, zf + 0.69), rotation=(math.radians(-10.0), 0.0, 0.0),
                      bevel=0.010, mat_name="seat_center_fabric", col=col, parent=root)
        assign_planar_uv(sb.data, axis="Y")
        make_box(f"Seat_{tag}_Headrest", size=(0.28, 0.11, 0.20),
                 location=(xc, yc - 0.25, zf + 1.09), rotation=(math.radians(-6.0), 0.0, 0.0),
                 bevel=0.026, bevel_segs=3, mat_name="seat_bolster_dark", col=col, parent=root)

        arm_x = xc - sgn * 0.29
        make_box(f"Seat_{tag}_ArmrestPad", size=(0.085, 0.42, 0.068),
                 location=(arm_x, yc - 0.02, zf + 0.54), bevel=0.018,
                 mat_name="interior_dash_dark", col=col, parent=root)
        make_box(f"Seat_{tag}_ArmrestHinge", size=(0.09, 0.08, 0.08),
                 location=(xc - sgn * 0.24, yc - 0.18, zf + 0.54),
                 mat_name="chassis_black", col=col, parent=root)

        if sgn < 0:
            jx, jy, jz = arm_x + 0.01, yc + 0.20, zf + 0.56
            make_box("Telligent_Shifter_Housing", size=(0.095, 0.14, 0.085),
                     location=(jx, jy, jz), bevel=0.014, mat_name="interior_grey_plastic", col=col, parent=root)
            make_box("Telligent_Shifter_Knob", size=(0.082, 0.075, 0.095),
                     location=(jx, jy + 0.02, jz + 0.075), rotation=(math.radians(14.0), 0.0, 0.0),
                     bevel=0.018, bevel_segs=3, mat_name="black_leather", col=col, parent=root)

    # Центральный бокс между передними сиденьями с зарядками 2 пожарных фонарей (Adalit) и раций!
    make_box("Cab_CenterFireConsole", size=(0.46, 0.62, 0.28),
             location=(0.0, 2.74, zf + 0.24), bevel=0.018,
             mat_name="interior_dash_dark", col=col, parent=root)
    for idx, fx in enumerate((-0.11, 0.11)):
        make_box(f"Cab_TorchCharger_{idx+1}", size=(0.09, 0.10, 0.16),
                 location=(fx, 2.84, zf + 0.44), bevel=0.012,
                 mat_name="scba_yellow", col=col, parent=root)
        make_cylinder(f"Cab_TorchHead_{idx+1}", radius=0.042, depth=0.06, axis="Y",
                      location=(fx, 2.86, zf + 0.52), mat_name="trim_black_matte", col=col, parent=root)


def _build_scba_pack(name, x, y_backrest, face_dir, z_base, col, parent):
    """
    Строит детальный дыхательный аппарат SCBA (Atemschutzgerät / PA 300 bar)
    в нише спинки кресла боевого расчёта:
    - эргономичная чёрная спинка-рама с замком крепления в кресле;
    - ярко-жёлтый 6-литровый баллон сжатого воздуха с чёрно-белой полосой безопасности;
    - латунный вентиль + чёрный маховик + редуктор давления + чёрный шланг лёгочного автомата и плечевые лямки!
    face_dir: +1 = кресло смотрит вперёд (+Y), -1 = кресло смотрит назад (-Y).
    """
    # Крепление-защёлка SCBA в спинке кресла
    make_box(f"{name}_CradleBackplate", size=(0.26, 0.065, 0.52),
             location=(x, y_backrest + face_dir * 0.05, z_base + 0.30), bevel=0.012,
             mat_name="trim_black_matte", col=col, parent=parent)
    # Ярко-жёлтый баллон сжатого воздуха Ø146 мм, высота 500 мм (выступает в сторону прохода!)
    yb = y_backrest + face_dir * 0.115
    zb = z_base + 0.31
    make_cylinder(f"{name}_YellowTank", radius=0.074, depth=0.46, segments=24, axis="Z",
                  location=(x, yb, zb), bevel=0.042, mat_name="scba_yellow", col=col, parent=parent)
    # Опознавательные чёрно-белые кольца на горловине баллона (стандарт EN 1089-3 для дыхательного воздуха!)
    make_cylinder(f"{name}_SafetyBand_W", radius=0.0755, depth=0.042, segments=24, axis="Z",
                  location=(x, yb, zb + 0.14), mat_name="paint_pure_white", col=col, parent=parent)
    make_cylinder(f"{name}_SafetyBand_B", radius=0.0755, depth=0.026, segments=24, axis="Z",
                  location=(x, yb, zb + 0.105), mat_name="trim_black_matte", col=col, parent=parent)
    # Хомут крепления баллона к спинке
    make_box(f"{name}_TankStrap", size=(0.18, 0.16, 0.042),
             location=(x, y_backrest + face_dir * 0.095, zb - 0.02), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)
    # Латунный вентиль снизу баллона (как у реальных PA-аппаратов: баллон вентилем вниз!) + редуктор и маховик
    make_cylinder(f"{name}_BrassValve", radius=0.024, depth=0.075, segments=16, axis="Z",
                  location=(x, yb, zb - 0.25), mat_name="storz_brass", col=col, parent=parent)
    make_cylinder(f"{name}_ValveWheel", radius=0.032, depth=0.022, segments=14, axis="Y",
                  location=(x, yb + face_dir * 0.028, zb - 0.26), mat_name="rubber_black", col=col, parent=parent)
    # Плечевые ремни (2 лямки по бокам жёлтого баллона) + дыхательный шланг
    for sgn, st in ((-1, "L"), (1, "R")):
        make_box(f"{name}_HarnessStrap_{st}", size=(0.042, 0.028, 0.44),
                 location=(x + sgn * 0.105, yb + face_dir * 0.045, zb + 0.02), bevel=0.005,
                 mat_name="seatbelt_black", col=col, parent=parent)
    make_tube_along_points(
        f"{name}_AirHose",
        [(x, yb, zb - 0.24), (x + 0.11, yb + face_dir * 0.05, zb - 0.12),
         (x + 0.12, yb + face_dir * 0.06, zb + 0.14), (x + 0.06, yb + face_dir * 0.05, zb + 0.22)],
        radius=0.011, segments=8, samples=12, mat_name="rubber_black", col=col, parent=parent
    )


def _build_crew_compartment_scba(col, root):
    """Задний отсек боевого расчёта (Mannschaftsraum) с 7 сиденьями и 4 встроенными аппаратами SCBA!"""
    zf = S.Z_CAB_FLOOR  # 1.420

    # 1. Рифлёный алюминиевый пол отсека расчёта (отлично виден при открытых дверях!)
    fl = make_box("CrewCab_TreadplateFloor", size=(2.22, 1.54, 0.022),
                  location=(0.0, 1.44, zf + 0.012), bevel=0.003,
                  mat_name="aluminum_treadplate", col=col, parent=root)
    assign_planar_uv(fl.data, axis="Z", tile_u=3.0, tile_v=2.0)

    # 2. РЯД ПРОТИВ ХОДА (3 сиденья за передними креслами, Y = 2.02, смотрят в -Y, 2 SCBA внутри!)
    y_row_f = 2.02
    make_box("CrewBench_Front_BaseBox", size=(1.68, 0.48, 0.34),
             location=(0.0, y_row_f, zf + 0.17), bevel=0.012,
             mat_name="interior_dash_dark", col=col, parent=root)
    # 3 подушки сидений (X = -0.54, 0.0, +0.54)
    for idx, sx in enumerate((-0.54, 0.0, 0.54)):
        cush = make_box(f"CrewSeat_FrontRow_Cushion_{idx+1}", size=(0.50, 0.46, 0.10),
                        location=(sx, y_row_f - 0.02, zf + 0.38), bevel=0.024, bevel_segs=3,
                        mat_name="seat_center_fabric", col=col, parent=root)
        assign_planar_uv(cush.data, axis="Z")
        # Спинка сиденья (у крайних 2 мест — с глубоким вырезом под жёлтый SCBA!)
        make_box(f"CrewSeat_FrontRow_Back_{idx+1}", size=(0.48, 0.11, 0.68),
                 location=(sx, y_row_f + 0.19, zf + 0.72), bevel=0.022,
                 mat_name="seat_bolster_dark", col=col, parent=root)
        make_box(f"CrewSeat_FrontRow_Head_{idx+1}", size=(0.28, 0.10, 0.18),
                 location=(sx, y_row_f + 0.20, zf + 1.12), bevel=0.022,
                 mat_name="seat_bolster_dark", col=col, parent=root)
        if idx in (0, 2):
            _build_scba_pack(f"SCBA_FrontRow_{idx+1}", sx, y_row_f + 0.17, -1.0, zf + 0.42, col, root)

    # 3. РЯД ПО ХОДУ ДВИЖЕНИЯ (4 сиденья вдоль задней стенки кабины, Y = 0.90, смотрят в +Y, 2 SCBA по краям/центру!)
    y_row_r = 0.90
    make_box("CrewBench_Rear_BaseBox", size=(2.12, 0.50, 0.34),
             location=(0.0, y_row_r, zf + 0.17), bevel=0.012,
             mat_name="interior_dash_dark", col=col, parent=root)
    for idx, sx in enumerate((-0.78, -0.26, 0.26, 0.78)):
        cush = make_box(f"CrewSeat_RearRow_Cushion_{idx+1}", size=(0.48, 0.46, 0.10),
                        location=(sx, y_row_r + 0.02, zf + 0.38), bevel=0.024, bevel_segs=3,
                        mat_name="seat_center_fabric", col=col, parent=root)
        assign_planar_uv(cush.data, axis="Z")
        make_box(f"CrewSeat_RearRow_Back_{idx+1}", size=(0.46, 0.11, 0.68),
                 location=(sx, y_row_r - 0.19, zf + 0.72), bevel=0.022,
                 mat_name="seat_bolster_dark", col=col, parent=root)
        make_box(f"CrewSeat_RearRow_Head_{idx+1}", size=(0.26, 0.10, 0.18),
                 location=(sx, y_row_r - 0.20, zf + 1.12), bevel=0.022,
                 mat_name="seat_bolster_dark", col=col, parent=root)
        # 2 встроенных SCBA в центральных креслах (прекрасно видны сквозь открытые двери RL/RR с обоих бортов!)
        if idx in (1, 2):
            _build_scba_pack(f"SCBA_RearRow_{idx+1}", sx, y_row_r - 0.17, +1.0, zf + 0.42, col, root)

    # Внутренняя светлая обшивка задней стенки и потолка кабины расчёта + потолочный поручень + плафоны
    make_box("CrewCab_RearLiner", size=(2.24, 0.04, 1.38),
             location=(0.0, 0.68, zf + 0.72), mat_name="interior_light_trim", col=col, parent=root)
    make_box("Cab_Headliner_Main", size=(2.20, 2.74, 0.045),
             location=(0.0, 2.06, 2.84), bevel=0.012,
             mat_name="headliner_grey", col=col, parent=root)
    # Верхняя полка над лобовым стеклом
    make_box("Overhead_StorageBox", size=(2.16, 0.38, 0.16),
             location=(0.0, 3.36, 2.78), bevel=0.016,
             mat_name="interior_light_trim", col=col, parent=root)
    # Потолочный поручень безопасности по всей ширине отсека расчёта + 2 LED-плафона
    make_tube_along_points(
        "CrewCab_CeilingGrabRail",
        [(-1.05, 1.44, 2.83), (-0.98, 1.44, 2.72), (0.98, 1.44, 2.72), (1.05, 1.44, 2.83)],
        radius=0.016, segments=10, samples=14, mat_name="chrome", col=col, parent=root
    )
    for dy_l, ltag in ((2.85, "Front"), (1.44, "Crew")):
        make_box(f"Cab_DomeLight_{ltag}", size=(0.28, 0.12, 0.026),
                 location=(0.0, dy_l, 2.81), bevel=0.006,
                 mat_name="scene_floodlight_led", col=col, parent=root)

    # Внутренние вертикальные поручни входа на стойках B и C
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_tube_along_points(
            f"Cab_EntryGrab_Front_{tag}",
            [(sgn * 1.12, 2.30, 1.56), (sgn * 1.04, 2.30, 1.60),
             (sgn * 1.04, 2.30, 2.12), (sgn * 1.12, 2.30, 2.16)],
            radius=0.015, segments=8, samples=12, mat_name="trim_black_matte", col=col, parent=root
        )
        make_tube_along_points(
            f"Cab_EntryGrab_Crew_{tag}",
            [(sgn * 1.12, 1.84, 1.56), (sgn * 1.04, 1.84, 1.60),
             (sgn * 1.04, 1.84, 2.12), (sgn * 1.12, 1.84, 2.16)],
            radius=0.015, segments=8, samples=12, mat_name="trim_black_matte", col=col, parent=root
        )


def build_interior(root):
    """Собирает весь интерьер кокпита и кабины боевого расчёта (SCBA); возвращает пивот SteeringWheel."""
    col = get_or_create_collection("06_Interior_Cockpit_Crew_SCBA")
    sw_piv = _build_dashboard_and_steering(col, root)
    _build_front_seats_and_console(col, root)
    _build_crew_compartment_scba(col, root)
    return sw_piv
