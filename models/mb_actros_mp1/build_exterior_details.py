# -*- coding: utf-8 -*-
"""
Детали экстерьера Mercedes-Benz Actros MP1 (1996, 1843 LS 4x2):
- 2-ярусная передняя оптика в бампере: нижние прямоугольные галогеновые фары с хром-отражателями
  и рифлёными рассеивателями + верхние блок-фонари (оранжевый поворотник + габарит) + боковые повторители;
- Задние 3-цветные 6-секционные фонари грузовика Hella/Mercedes на задних кронштейнах рамы;
- Номера Штутгарта S MB 184 (спереди в бампере + сзади на раме) в рамках DriveSim.org;
- Вынесенные вертикальные двухсекционные зеркала грузовика + бордюрное зеркало справа + переднее рамповое;
- Аэродинамический солнцезащитный козырёк над лобовым + 2 габаритных маркера крыши;
- Два мощных стеклоочистителя + поручни мойки стекла;
- Два хромированных пневмосигнала (дудки) и световой короб Driving School на крыше (высота 3.65 м!).
"""

import math
import specs as S
from geom_utils import (
    get_or_create_collection, assign_planar_uv,
    make_box, make_cylinder, make_tube_along_points,
)


def _loc(world_pt, origin):
    return (world_pt[0] - origin[0], world_pt[1] - origin[1], world_pt[2] - origin[2])


def _build_front_bumper_lighting(col, root):
    """2-ярусные фары и поворотники Actros MP1 в переднем бампере (жёстко на раме!)."""
    for sgn, tag in ((-1, "L"), (1, "R")):
        # === НИЖНИЙ ЯРУС: Большая прямоугольная галогеновая фара (Z = 0.56..0.73, |X| = 0.72..1.10) ===
        xc = sgn * 0.91
        zc = 0.645
        make_box(f"Headlight_Housing_{tag}", size=(0.39, 0.14, 0.18),
                 location=(xc, 2.89, zc), bevel=0.010,
                 mat_name="headlight_dark_chrome", col=col, parent=root)
        # Двойной параболический хром-отражатель (ближний H7 + дальний H1) и светящиеся галогеновые колбы!
        for dx_r, rtag in ((-0.092, "In"), (0.092, "Out")):
            make_cylinder(f"Headlight_Reflector_{tag}_{rtag}", radius=0.074, depth=0.068,
                          segments=24, axis="Y", location=(xc + sgn * dx_r, 2.930, zc),
                          mat_name="mirror_chrome", col=col, parent=root)
            make_cylinder(f"Headlight_Bulb_{tag}_{rtag}", radius=0.020, depth=0.048,
                          segments=14, axis="Y", location=(xc + sgn * dx_r, 2.948, zc),
                          mat_name="glass_marker_white", col=col, parent=root)
        # Рифлёный хрустальный стеклянный рассеиватель фары (Hella/Bosch)
        lens = make_box(f"Headlight_Lens_{tag}", size=(0.37, 0.014, 0.165),
                        location=(xc, 2.968, zc), bevel=0.004,
                        mat_name="glass_headlight", col=col, parent=root)
        assign_planar_uv(lens.data, axis="Y")

        # === ВЕРХНИЙ ЯРУС: Прямоугольный поворотник (оранжевый снаружи) + белый габарит (внутри) ===
        xu = sgn * 0.94
        zu = 0.975
        make_box(f"UpperLamp_Housing_{tag}", size=(0.38, 0.11, 0.135),
                 location=(xu, 2.91, zu), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=root)
        # Наружная секция — оранжевый поворотник
        t_lens = make_box(f"UpperTurn_AmberLens_{tag}", size=(0.18, 0.022, 0.118),
                          location=(xu + sgn * 0.09, 2.972, zu), bevel=0.004,
                          mat_name="glass_turn_amber", col=col, parent=root)
        assign_planar_uv(t_lens.data, axis="Y")
        # Внутренняя секция — белый габарит / ПТФ
        p_lens = make_box(f"UpperPos_ClearLens_{tag}", size=(0.17, 0.022, 0.118),
                          location=(xu - sgn * 0.09, 2.972, zu), bevel=0.004,
                          mat_name="glass_marker_white", col=col, parent=root)
        assign_planar_uv(p_lens.data, axis="Y")

        # Оранжевый боковой повторитель поворотника на углу бампера (как в c02 и s_05!)
        make_box(f"SideRepeater_Amber_{tag}", size=(0.024, 0.105, 0.048),
                 location=(sgn * 1.242, 2.58, 0.86), bevel=0.005,
                 mat_name="glass_turn_amber", col=col, parent=root)


def _build_rear_truck_taillights(col, root):
    """Задние 3-цветные 6-секционные прямоугольные фонари грузовика Hella/Mercedes на задней балке рамы."""
    yr = S.Y_FRAME_REAR - 0.045
    zt = 0.78
    for sgn, tag in ((-1, "L"), (1, "R")):
        xc = sgn * 0.84
        # Чёрный пылезащищённый корпус фонаря Hella (460 x 135 мм)
        make_box(f"Taillight_Housing_{tag}", size=(0.46, 0.095, 0.140),
                 location=(xc, yr, zt), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=root)
        # 5 цветных призматических секций от наружного края к центру:
        # [Поворотник оранжевый] [Стоп красный] [Габарит + катафот красный] [Задний ход белый] [ПТФ красный]
        sections = [
            ("TurnAmber",  0.175, 0.092, "taillight_amber"),
            ("BrakeRed",   0.082, 0.090, "taillight_red"),
            ("TailRefl",  -0.012, 0.092, "taillight_reflector_red"),
            ("RevClear",  -0.102, 0.084, "taillight_clear"),
            ("FogRed",    -0.184, 0.076, "taillight_red"),
        ]
        for sname, dx_local, sw, smat in sections:
            sx = xc + sgn * dx_local
            sec = make_box(f"Taillight_{sname}_{tag}", size=(sw, 0.024, 0.118),
                           location=(sx, yr - 0.048, zt), bevel=0.004,
                           mat_name=smat, col=col, parent=root)
            assign_planar_uv(sec.data, axis="Y")
        # Габаритный резиновый «рожок» сбоку фонаря (классика европейского грузовика!)
        make_cylinder(f"Taillight_SideMarkerArm_{tag}", radius=0.014, depth=0.11, axis="X",
                      location=(xc + sgn * 0.26, yr, zt), mat_name="rubber_black", col=col, parent=root)
        make_cylinder(f"Taillight_SideMarkerBulb_{tag}", radius=0.022, depth=0.036, axis="Y",
                      location=(xc + sgn * 0.31, yr - 0.01, zt), mat_name="taillight_red", col=col, parent=root)


def _build_license_plates(col, root):
    """Немецкие евро-номера Штутгарта S MB 184 (спереди в бампере + сзади на кронштейне рамы) в рамках DriveSim.org."""
    # Передний номер в центральной нише бампера (+Y -> flip_x=True!) и задний (-Y -> flip_x=False!)
    for tag, loc_p, flip_x in (
        ("Front", (0.0, 2.992, 0.805), True),
        ("Rear",  (0.0, S.Y_FRAME_REAR - 0.068, 0.785), False),
    ):
        dy = -0.010 if tag == "Front" else 0.010
        make_box(f"PlateFrame_{tag}", size=(0.545, 0.018, 0.136),
                 location=(loc_p[0], loc_p[1] + dy, loc_p[2] - 0.008), bevel=0.003,
                 mat_name="trim_black_matte", col=col, parent=root)
        # Кронштейн крепления заднего номера к поперечине рамы
        if tag == "Rear":
            make_box("PlateMount_RearTie", size=(0.52, 0.08, 0.12),
                     location=(0.0, S.Y_FRAME_REAR - 0.02, 0.785),
                     mat_name="chassis_black", col=col, parent=root)
        plate = make_box(f"LicensePlate_{tag}_SMB184", size=(0.520, 0.008, 0.110),
                         location=loc_p, bevel=0.001,
                         mat_name="license_plate", col=col, parent=root)
        assign_planar_uv(plate.data, axis="Y", flip_x=flip_x)
        strip = make_box(f"PlateHolderStrip_{tag}", size=(0.520, 0.008, 0.022),
                         location=(loc_p[0], loc_p[1] + (0.002 if tag == "Front" else -0.002), loc_p[2] - 0.064),
                         mat_name="plate_holder_drivesim", col=col, parent=root)
        assign_planar_uv(strip.data, axis="Y", flip_x=flip_x)


def _build_cab_mounted_details(col, body_pivots):
    """
    Детали, установленные на откидной кабине и дверях (двигаются вместе с ними!):
    - Вынесенные вертикальные 2-секционные грузовые зеркала + бордюрное зеркало справа + переднее рамповое;
    - Аэродинамический солнцезащитный козырёк над лобовым + 2 белых маркера крыши;
    - 2 мощных стеклоочистителя + 2 передних поручня мойки стекла;
    - 2 хромированных пневмосигнала (дудки) + световой короб Driving School на крыше (высота 3.65 м!).
    """
    cab_piv = body_pivots["Cab_Tilt"]
    O_cab = S.PIVOT_CAB_TILT

    # 1. АЭРОДИНАМИЧЕСКИЙ СОЛНЦЕЗАЩИТНЫЙ КОЗЫРЁК (Sonnenblende) над лобовым окном!
    make_box("Cab_SunVisor_Main", size=(2.26, 0.24, 0.22),
             location=_loc((0.0, 2.75, 3.12), O_cab),
             rotation=(math.radians(-22.0), 0.0, 0.0), bevel=0.022, bevel_segs=3,
             mat_name="sunvisor_tinted", col=col, parent=cab_piv)
    for sx in (-0.88, 0.0, 0.88):
        make_box(f"Cab_SunVisor_Strut_{sx:+.2f}", size=(0.045, 0.16, 0.12),
                 location=_loc((sx, 2.68, 3.16), O_cab),
                 mat_name="trim_black_matte", col=col, parent=cab_piv)
    # 2 верхних габаритных белых фонаря-маркера на углах крыши над козырьком!
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"RoofMarker_Base_{tag}", size=(0.095, 0.055, 0.045),
                 location=_loc((sgn * 0.96, 2.66, 3.31), O_cab), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=cab_piv)
        make_box(f"RoofMarker_Lens_{tag}", size=(0.082, 0.020, 0.032),
                 location=_loc((sgn * 0.96, 2.692, 3.31), O_cab), bevel=0.004,
                 mat_name="glass_marker_white", col=col, parent=cab_piv)

    # 2. ДВА МОЩНЫХ СТЕКЛООЧИСТИТЕЛЯ + 2 ПОРУЧНЯ ДЛЯ МОЙКИ ЛОБОВОГО СТЕКЛА (прямо как на c02, c03, s_05!)
    for idx, wx in enumerate((-0.44, 0.34)):
        # Горизонтальная чёрная ручка-поручень под стеклом
        make_tube_along_points(
            f"FrontWashHandle_{idx+1}",
            [_loc((wx - 0.18, 2.86, 2.09), O_cab), _loc((wx - 0.18, 2.93, 2.09), O_cab),
             _loc((wx + 0.18, 2.93, 2.09), O_cab), _loc((wx + 0.18, 2.86, 2.09), O_cab)],
            radius=0.015, segments=10, samples=14, mat_name="trim_black_matte", col=col, parent=cab_piv
        )
        # Вал стеклоочистителя + поводок + длинная щётка (650 мм)
        make_cylinder(f"Wiper_Pivot_{idx+1}", radius=0.018, depth=0.06, axis="Y",
                      location=_loc((wx - 0.24, 2.87, 2.165), O_cab),
                      mat_name="trim_black_matte", col=col, parent=cab_piv)
        make_tube_along_points(
            f"Wiper_Arm_{idx+1}",
            [_loc((wx - 0.24, 2.89, 2.165), O_cab), _loc((wx + 0.04, 2.86, 2.24), O_cab)],
            radius=0.010, segments=8, samples=6, mat_name="trim_black_matte", col=col, parent=cab_piv
        )
        make_box(f"Wiper_Blade_{idx+1}", size=(0.68, 0.022, 0.026),
                 location=_loc((wx + 0.08, 2.85, 2.245), O_cab),
                 rotation=(0.0, math.radians(3.0), 0.0), bevel=0.004,
                 mat_name="rubber_black", col=col, parent=cab_piv)

    # 3. ДВА ХРОМИРОВАННЫХ ПНЕВМОСИГНАЛА (ДУДКИ) НА КРЫШЕ + CB-АНТЕННА!
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_cylinder(f"AirHorn_Mount_{tag}", radius=0.024, depth=0.08, axis="Z",
                      location=_loc((sgn * 0.88, 2.38, 3.43), O_cab),
                      mat_name="chrome", col=col, parent=cab_piv)
        make_cylinder(f"AirHorn_Tube_{tag}", radius=0.026, r_top=0.064, depth=0.52, axis="Y",
                      location=_loc((sgn * 0.88, 2.46, 3.485), O_cab),
                      mat_name="chrome", col=col, parent=cab_piv)
    # Антенна рации CB на левой передней стойке крыши
    make_tube_along_points(
        "Roof_CB_Antenna",
        [_loc((-1.08, 2.52, 3.32), O_cab), _loc((-1.12, 2.46, 3.56), O_cab), _loc((-1.16, 2.38, 3.74), O_cab)],
        radius=0.005, segments=6, samples=6, mat_name="trim_black_matte", col=col, parent=cab_piv
    )

    # 4. СВЕТОВОЙ КОРОБ "Driving School" ПО ЦЕНТРУ КРЫШИ (Z = 3.44..3.650 — общая высота ровно 3.650 м!)
    make_box("RoofSign_MountFoot_L", size=(0.12, 0.14, 0.05),
             location=_loc((-0.44, 2.28, 3.455), O_cab), mat_name="trim_black_matte", col=col, parent=cab_piv)
    make_box("RoofSign_MountFoot_R", size=(0.12, 0.14, 0.05),
             location=_loc(( 0.44, 2.28, 3.455), O_cab), mat_name="trim_black_matte", col=col, parent=cab_piv)
    make_box("RoofSign_FrameBox", size=(1.18, 0.22, 0.178),
             location=_loc((0.0, 2.28, 3.555), O_cab), bevel=0.018, bevel_segs=3,
             mat_name="roof_sign_frame_blue", col=col, parent=cab_piv)
    sf = make_box("RoofSign_Face_Front", size=(1.12, 0.008, 0.148),
                  location=_loc((0.0, 2.392, 3.555), O_cab),
                  mat_name="roof_sign_driving_school", col=col, parent=cab_piv)
    assign_planar_uv(sf.data, axis="Y", flip_x=True)
    sr = make_box("RoofSign_Face_Rear", size=(1.12, 0.008, 0.148),
                  location=_loc((0.0, 2.168, 3.555), O_cab),
                  mat_name="roof_sign_driving_school", col=col, parent=cab_piv)
    assign_planar_uv(sr.data, axis="Y", flip_x=False)

    # 5. ВЫНЕСЕННЫЕ ВЕРТИКАЛЬНЫЕ 2-СЕКЦИОННЫЕ ЗЕРКАЛА ГРУЗОВИКА (на дверях кабины!) + БОРДЮРНОЕ СПРАВА!
    for sgn, dkey in ((-1, "Door_FL"), (1, "Door_FR")):
        dpiv = body_pivots[dkey]
        Od = S.PIVOT_DOOR_FL if sgn < 0 else S.PIVOT_DOOR_FR
        tag = "L" if sgn < 0 else "R"

        # Изогнутая трубчатая дуга кронштейна зеркала (от верхнего угла рамки двери до нижней зоны передней стойки!)
        arm_pts = [
            _loc((sgn * 1.16, 2.43, 2.98), Od),
            _loc((sgn * 1.40, 2.52, 2.94), Od),
            _loc((sgn * 1.44, 2.55, 2.60), Od),
            _loc((sgn * 1.42, 2.54, 2.26), Od),
            _loc((sgn * 1.21, 2.45, 2.16), Od),
        ]
        make_tube_along_points(f"TruckMirror_Arm_{tag}", arm_pts, radius=0.016, segments=10, samples=18,
                               mat_name="trim_black_matte", col=col, parent=dpiv)
        # Верхняя и нижняя монтажные пластины кронштейна на двери
        make_box(f"TruckMirror_TopBracket_{tag}", size=(0.06, 0.09, 0.07),
                 location=_loc((sgn * 1.16, 2.43, 2.98), Od), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=dpiv)
        make_box(f"TruckMirror_BotBracket_{tag}", size=(0.07, 0.09, 0.09),
                 location=_loc((sgn * 1.20, 2.45, 2.16), Od), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=dpiv)

        # Основное высокое зеркало (верхнее, 390 x 195 мм)
        make_box(f"TruckMirror_MainHousing_{tag}", size=(0.205, 0.082, 0.40),
                 location=_loc((sgn * 1.43, 2.56, 2.71), Od), bevel=0.018, bevel_segs=3,
                 mat_name="trim_black_matte", col=col, parent=dpiv)
        make_box(f"TruckMirror_MainGlass_{tag}", size=(0.175, 0.012, 0.365),
                 location=_loc((sgn * 1.43, 2.517, 2.71), Od), bevel=0.002,
                 mat_name="mirror_chrome", col=col, parent=dpiv)

        # Широкоугольное нижнее зеркало (200 x 195 мм)
        make_box(f"TruckMirror_WideHousing_{tag}", size=(0.200, 0.078, 0.21),
                 location=_loc((sgn * 1.425, 2.55, 2.38), Od), bevel=0.016, bevel_segs=3,
                 mat_name="trim_black_matte", col=col, parent=dpiv)
        make_box(f"TruckMirror_WideGlass_{tag}", size=(0.170, 0.012, 0.178),
                 location=_loc((sgn * 1.425, 2.509, 2.38), Od), bevel=0.002,
                 mat_name="mirror_chrome", col=col, parent=dpiv)

        # Бордюрное (подкатное) зеркало справа над окном пассажирской двери (отлично видно на c02!)
        if sgn > 0:
            make_tube_along_points(
                "KerbMirror_Arm_R",
                [_loc((1.15, 2.12, 3.01), Od), _loc((1.34, 2.16, 3.06), Od), _loc((1.38, 2.18, 2.98), Od)],
                radius=0.012, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=dpiv
            )
            make_box("KerbMirror_Housing_R", size=(0.16, 0.24, 0.075),
                     location=_loc((1.38, 2.18, 2.95), Od),
                     rotation=(0.0, math.radians(38.0), 0.0), bevel=0.016,
                     mat_name="trim_black_matte", col=col, parent=dpiv)
            make_box("KerbMirror_Glass_R", size=(0.135, 0.21, 0.010),
                     location=_loc((1.36, 2.18, 2.915), Od),
                     rotation=(0.0, math.radians(38.0), 0.0),
                     mat_name="mirror_chrome", col=col, parent=dpiv)

    # Переднее рамповое зеркало над правым углом лобового стекла (на кабине!)
    make_tube_along_points(
        "FrontRampMirror_Arm",
        [_loc((0.92, 2.66, 3.16), O_cab), _loc((1.06, 2.94, 3.14), O_cab), _loc((1.02, 2.98, 3.02), O_cab)],
        radius=0.012, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=cab_piv
    )
    make_box("FrontRampMirror_Housing", size=(0.24, 0.14, 0.075),
             location=_loc((0.98, 2.98, 2.98), O_cab),
             rotation=(math.radians(-42.0), 0.0, math.radians(-18.0)), bevel=0.016,
             mat_name="trim_black_matte", col=col, parent=cab_piv)


def build_exterior_details(root, body_pivots):
    """Собирает всю оптику, номера, зеркала, козырёк, дудки и вывеску Driving School."""
    col = get_or_create_collection("04_Exterior_Lighting_Details")
    _build_front_bumper_lighting(col, root)
    _build_rear_truck_taillights(col, root)
    _build_license_plates(col, root)
    _build_cab_mounted_details(col, body_pivots)
    return col
