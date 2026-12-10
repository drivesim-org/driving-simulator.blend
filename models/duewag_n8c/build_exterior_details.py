# -*- coding: utf-8 -*-
"""
Детали экстерьера классического 3-секционного двустороннего трамвая DUEWAG N8C (1986):
- Обе оконечности (A и B): массивные серые бамперы со световозвращателями, автосцепки Scharfenberg (Schaku),
  парные прямоугольные галогеновые фары + двухсекционные блоки поворотник/габарит,
  верхние маркерные фонари и радиоантенны, мощный дворник и зеркала заднего вида;
- Нейтральная бортовая ливрея DriveSim.org · DriveSim Transit (СТРОГО БЕЗ сторонних логотипов!),
  3D-бортовые номера 401 / 401A / 401B, боковые маршрутные табло и наружные кнопки дверей.
"""

import math
import specs as S
from geom_utils import (
    get_or_create_collection, make_box, make_cylinder, make_strut,
    make_textured_plate, add_3d_text,
)


def _build_scharfenberg_coupler(end_tag, y_sign, col, parent):
    """
    Строит детализированную автосцепку Scharfenberg (Schaku) на передней (A) и задней (B) оконечностях,
    жёстко закреплённую в балке бампера и силовой хребтовой раме!
    """
    y_face = y_sign * S.HALF_L
    z_coup = 0.560

    # 1. Центральный прочный защитный короб/карман в балке бампера (как на фото c05/c07)
    make_box(
        f"CouplerPocket_{end_tag}",
        size=(0.48, 0.24, 0.20),
        location=(0.0, y_face - y_sign * 0.04, z_coup + 0.03),
        bevel=0.010, mat_name="bumper_anthracite", col=col, parent=parent
    )
    # 2. Несущая демпферная труба-тяга сцепки (уходит глубоко под раму до тележки -> 0 floating!)
    make_cylinder(
        f"CouplerShank_{end_tag}",
        radius=0.052, depth=0.92, segments=18, axis="Y",
        location=(0.0, y_face - y_sign * 0.14, z_coup),
        bevel=0.005, mat_name="chassis_black", col=col, parent=parent
    )
    # Амортизаторный резино-стальной воротник
    make_cylinder(
        f"CouplerBufferCollar_{end_tag}",
        radius=0.072, depth=0.14, segments=18, axis="Y",
        location=(0.0, y_face + y_sign * 0.10, z_coup),
        bevel=0.006, mat_name="rubber_black", col=col, parent=parent
    )
    # 3. Литая головка автосцепки Scharfenberg (Schaku)
    y_head = y_face + y_sign * 0.30
    make_box(
        f"CouplerHead_{end_tag}",
        size=(0.24, 0.18, 0.17),
        location=(0.0, y_head, z_coup),
        bevel=0.014, mat_name="cast_iron", col=col, parent=parent
    )
    # Выступающий центрирующий конус (слева по ходу) и ответная воронка (справа по ходу)
    make_cylinder(
        f"CouplerCone_{end_tag}",
        radius=0.046, r_top=0.016, depth=0.11, segments=16, axis="Y",
        location=(-y_sign * 0.068, y_head + y_sign * 0.12, z_coup),
        rotation=(0.0, 0.0, 0.0 if y_sign > 0 else math.pi),
        mat_name="machined_steel", col=col, parent=parent
    )
    make_cylinder(
        f"CouplerSocket_{end_tag}",
        radius=0.048, depth=0.05, segments=16, axis="Y",
        location=(y_sign * 0.068, y_head + y_sign * 0.085, z_coup),
        mat_name="chassis_black", col=col, parent=parent
    )
    # 4. Верхняя коробка электрических контактов (E-Kupplung) с крышкой!
    make_box(
        f"CouplerEBox_{end_tag}",
        size=(0.21, 0.14, 0.095),
        location=(0.0, y_head - y_sign * 0.01, z_coup + 0.125),
        bevel=0.008, mat_name="bogie_grey", col=col, parent=parent
    )
    # Защитная крышка контактной группы и жёлтый предупредительный торец
    make_box(
        f"CouplerEBoxCap_{end_tag}",
        size=(0.19, 0.025, 0.082),
        location=(0.0, y_head + y_sign * 0.068, z_coup + 0.125),
        bevel=0.004, mat_name="rail_brake_yellow", col=col, parent=parent
    )
    # Поддерживающая скоба-упор под бампером (жёстко связывает сцепку и юбку!)
    make_box(
        f"CouplerSupportTray_{end_tag}",
        size=(0.34, 0.24, 0.028),
        location=(0.0, y_face + y_sign * 0.04, z_coup - 0.082),
        bevel=0.004, mat_name="chassis_black", col=col, parent=parent
    )


def _build_end_bumper_and_lights(end_tag, y_sign, col, parent):
    """Строит массивный серый бампер, парные прямоугольные фары, поворотники/габариты, дворник и зеркала."""
    y_face = y_sign * S.HALF_L
    is_front = (y_sign > 0)

    # 1. Массивный серый противоударный бампер DUEWAG N8C (как на c05, c06, c07, c08!)
    # Нижний скошенный серый фартук (Z = 0.35..0.62)
    make_box(
        f"BumperApron_{end_tag}",
        size=(S.WIDTH - 0.02, 0.18, 0.27),
        location=(0.0, y_face + y_sign * 0.02, 0.485),
        bevel=0.022, bevel_segs=3, mat_name="paint_skirt_grey", col=col, parent=parent
    )
    # Верхняя горизонтальная балка бампера тёмно-антрацитового цвета (Z = 0.62..0.74)
    make_box(
        f"BumperBeam_{end_tag}",
        size=(S.WIDTH + 0.01, 0.16, 0.125),
        location=(0.0, y_face + y_sign * 0.015, 0.675),
        bevel=0.012, mat_name="bumper_anthracite", col=col, parent=parent
    )
    # 2 красных прямоугольных световозвращателя (катафота) в балке бампера (X = ±0.92, как на c05/c07!)
    for sx, st in ((1.0, "R"), (-1.0, "L")):
        make_box(
            f"BumperReflector_{end_tag}_{st}",
            size=(0.11, 0.026, 0.085),
            location=(sx * 0.94, y_face + y_sign * 0.092, 0.675),
            bevel=0.004, mat_name="marker_red", col=col, parent=parent
        )

    # Автосцепка Scharfenberg по центру бампера
    _build_scharfenberg_coupler(end_tag, y_sign, col, parent)

    # 2. ПАРНАЯ ПРЯМОУГОЛЬНАЯ ОПТИКА DUEWAG N8C (слева и справа: X = ±0.855)
    for sx, st in ((1.0, "R"), (-1.0, "L")):
        xc = sx * 0.855

        # Нижняя крупная прямоугольная галогеновая фара (Z = 0.860)
        make_box(
            f"HeadlightBezel_{end_tag}_{st}",
            size=(0.255, 0.068, 0.168),
            location=(xc, y_face + y_sign * 0.012, S.Z_HEADLIGHT_Z),
            bevel=0.010, mat_name="rubber_black", col=col, parent=parent
        )
        # Хромированный рефлектор внутри фары
        make_box(
            f"HeadlightReflector_{end_tag}_{st}",
            size=(0.215, 0.036, 0.132),
            location=(xc, y_face + y_sign * 0.026, S.Z_HEADLIGHT_Z),
            bevel=0.006, mat_name="chrome", col=col, parent=parent
        )
        # Галогеновая лампа H4 (спереди горит ярче, сзади приглушена)
        make_cylinder(
            f"HeadlightBulb_{end_tag}_{st}",
            radius=0.026, depth=0.032, segments=16, axis="Y",
            location=(xc, y_face + y_sign * 0.034, S.Z_HEADLIGHT_Z),
            mat_name="headlight_bulb_warm" if is_front else "chrome", col=col, parent=parent
        )
        # Рифлёный стеклянный рассеиватель фары
        make_box(
            f"HeadlightLens_{end_tag}_{st}",
            size=(0.220, 0.014, 0.136),
            location=(xc, y_face + y_sign * 0.044, S.Z_HEADLIGHT_Z),
            bevel=0.004, mat_name="glass_headlight", col=col, parent=parent
        )

        # Верхний двухсекционный блок: поворотник (наружная половина) + габарит/стоп (внутренняя половина)
        make_box(
            f"SignalHousing_{end_tag}_{st}",
            size=(0.245, 0.056, 0.112),
            location=(xc, y_face + y_sign * 0.010, S.Z_TURN_Z),
            bevel=0.008, mat_name="rubber_black", col=col, parent=parent
        )
        # Наружная секция — янтарный поворотник
        make_box(
            f"SignalAmber_{end_tag}_{st}",
            size=(0.105, 0.024, 0.084),
            location=(xc + sx * 0.054, y_face + y_sign * 0.032, S.Z_TURN_Z),
            bevel=0.005, mat_name="taillight_amber", col=col, parent=parent
        )
        # Внутренняя секция — красный габарит / стоп-сигнал (на маске B светится как задний фонарь!)
        make_box(
            f"SignalRed_{end_tag}_{st}",
            size=(0.105, 0.024, 0.084),
            location=(xc - sx * 0.054, y_face + y_sign * 0.032, S.Z_TURN_Z),
            bevel=0.005, mat_name="taillight_red", col=col, parent=parent
        )

    # 3. Верхний центральный габаритный фонарь над лобовым + антенна-штырь (как на c05/c07/c08!)
    make_box(
        f"TopMarkerBase_{end_tag}",
        size=(0.14, 0.075, 0.068),
        location=(0.0, y_face - y_sign * 0.21, 3.245),
        bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent
    )
    make_box(
        f"TopMarkerLens_{end_tag}",
        size=(0.11, 0.020, 0.048),
        location=(0.0, y_face - y_sign * 0.172, 3.245),
        bevel=0.004, mat_name="marker_white" if is_front else "marker_red", col=col, parent=parent
    )
    # Небольшой цилиндрический датчик / радиоантенна на кромке крыши кабины
    make_cylinder(
        f"RoofBeaconStub_{end_tag}",
        radius=0.036, depth=0.14, segments=16, axis="Z",
        location=(-y_sign * 0.34, y_face - y_sign * 0.28, 3.31),
        bevel=0.006, mat_name="paint_sky_blue", col=col, parent=parent
    )

    # 4. Один мощный маятниковый дворник лобового окна (как на c05, c06, c07, c08!)
    y_wip = y_face - y_sign * 0.010
    make_box(
        f"WiperBase_{end_tag}",
        size=(0.24, 0.055, 0.042),
        location=(0.0, y_wip + y_sign * 0.020, S.Z_WS_BOT - 0.065),
        bevel=0.006, mat_name="trim_black_matte", col=col, parent=parent
    )
    p_w0 = (0.0, y_wip + y_sign * 0.042, S.Z_WS_BOT - 0.055)
    p_w1 = (y_sign * 0.42, y_wip - y_sign * 0.005, S.Z_WS_BOT + 0.46)
    make_strut(f"WiperArm_{end_tag}", p_w0, p_w1, radius=0.010, segments=8,
               mat_name="gloss_black", col=col, parent=parent)
    p_b0 = (y_sign * 0.24, y_wip + y_sign * 0.010, S.Z_WS_BOT + 0.18)
    p_b1 = (y_sign * 0.58, y_wip - y_sign * 0.025, S.Z_WS_BOT + 0.72)
    make_strut(f"WiperBlade_{end_tag}", p_b0, p_b1, radius=0.012, segments=8,
               mat_name="rubber_black", col=col, parent=parent)

    # 5. Наружное зеркало заднего вида у кабины (на правом борту по ходу движения!)
    x_mir_side = 1.0 if is_front else -1.0
    y_mir_base = y_face - y_sign * 0.36
    # Кронштейн из двух стальных трубок к верхней стойке кузова
    p_m_top = (x_mir_side * 1.145, y_mir_base, 2.52)
    p_m_bot = (x_mir_side * 1.145, y_mir_base, 2.18)
    p_m_out_t = (x_mir_side * 1.32, y_mir_base + y_sign * 0.18, 2.48)
    p_m_out_b = (x_mir_side * 1.32, y_mir_base + y_sign * 0.18, 2.20)
    make_strut(f"MirrorArmTop_{end_tag}", p_m_top, p_m_out_t, radius=0.011, segments=10,
               mat_name="trim_black_matte", col=col, parent=parent, extend=0.02)
    make_strut(f"MirrorArmBot_{end_tag}", p_m_bot, p_m_out_b, radius=0.011, segments=10,
               mat_name="trim_black_matte", col=col, parent=parent, extend=0.02)
    make_strut(f"MirrorArmVert_{end_tag}", p_m_out_b, p_m_out_t, radius=0.011, segments=10,
               mat_name="trim_black_matte", col=col, parent=parent, extend=0.01)
    # Корпус зеркала и отражающая пластина
    make_box(
        f"MirrorCase_{end_tag}",
        size=(0.065, 0.155, 0.34),
        location=(x_mir_side * 1.335, y_mir_base + y_sign * 0.18, 2.34),
        bevel=0.012, mat_name="trim_black_matte", col=col, parent=parent
    )
    make_box(
        f"MirrorGlass_{end_tag}",
        size=(0.016, 0.135, 0.31),
        location=(x_mir_side * 1.335, y_mir_base + y_sign * 0.12, 2.34),
        bevel=0.002, mat_name="chrome", col=col, parent=parent
    )

    # 6. Чистый 3D бортовой номер '401' по центру маски (как на фото c05/c08, строго без чужих логотипов!)
    add_3d_text(
        f"FleetNum_Mask_{end_tag}", "401", size=0.19, extrude=0.005,
        location=(0.0, y_face + y_sign * 0.006, 0.965),
        rotation=(math.pi * 0.5, 0.0, math.pi if is_front else 0.0),
        mat_name="paint_polar_white", col=col, parent=parent
    )


def _build_side_branding_and_details(col, parent):
    """
    Добавляет нейтральную фирменную графику 'DriveSim.org · DriveSim Transit',
    боковые табло маршрута '7 Ringlinie', боковые габариты, кнопки дверей и бортовые номера 401A / 401B.
    """
    for side_sign, stag in ((1.0, "R"), (-1.0, "L")):
        x_surf = side_sign * (S.HALF_W + 0.003)  # плотно на поверхности борта (3 мм -> 0 floating по BVH!)
        rot_y_txt = (math.pi * 0.5, 0.0, math.pi * 0.5 if side_sign > 0 else -math.pi * 0.5)

        # 1. Главные бортовые логотипы 'DriveSim.org · DriveSim Transit' на белых панелях секции C и секций A/B!
        decal_placements = [
            ("SecC",  0.00, 3.10, 0.52),
            ("SecA",  8.95, 2.55, 0.43),
            ("SecB", -8.95, 2.55, 0.43),
        ]
        for dtag, y_pos, dw, dh in decal_placements:
            make_textured_plate(
                f"Decal_DriveSim_{dtag}_{stag}",
                width=dw, height=dh, thickness=0.005, axis="X",
                location=(x_surf, y_pos, 1.10),
                mat_name="decal_drivesim_transit", col=col, parent=parent,
                flip_x=(side_sign < 0)
            )

        # 2. Небольшие 3D-номера секций '401A' и '401B' в нижней части у кабин
        add_3d_text(
            f"FleetNum_401A_{stag}", "401A", size=0.11, extrude=0.003,
            location=(x_surf + side_sign * 0.001, 10.25, 0.88),
            rotation=rot_y_txt, mat_name="livery_drivesim_blue", col=col, parent=parent
        )
        add_3d_text(
            f"FleetNum_401B_{stag}", "401B", size=0.11, extrude=0.003,
            location=(x_surf + side_sign * 0.001, -10.25, 0.88),
            rotation=rot_y_txt, mat_name="livery_drivesim_blue", col=col, parent=parent
        )

        # 3. Боковые маршрутные табло '7 Ringlinie' (в верхних частях первых пассажирских окон A и B)
        for ttag, yt in (("A", 9.89), ("B", -9.89)):
            make_box(
                f"SideMatrixBox_{ttag}_{stag}",
                size=(0.06, 0.92, 0.22),
                location=(side_sign * (S.HALF_W - 0.04), yt, 2.41),
                bevel=0.005, mat_name="trim_black_matte", col=col, parent=parent
            )
            make_textured_plate(
                f"SideMatrixFace_{ttag}_{stag}",
                width=0.86, height=0.18, thickness=0.008, axis="X",
                location=(side_sign * (S.HALF_W - 0.008), yt, 2.41),
                mat_name="matrix_side", col=col, parent=parent,
                flip_x=(side_sign < 0)
            )

        # 4. Боковые оранжевые повторители поворотников + наружные зелёные/жёлтые кнопки открытия дверей
        for iy, ym in enumerate((12.40, 4.70, 0.00, -4.70, -12.40)):
            make_box(
                f"SideMarker_{stag}_{iy}",
                size=(0.022, 0.095, 0.044),
                location=(side_sign * (S.HALF_W + 0.006), ym, 0.96),
                bevel=0.005, mat_name="taillight_amber", col=col, parent=parent
            )

        doors_list = S.DOORS_RIGHT if side_sign > 0 else S.DOORS_LEFT
        for (dh, dl, _, dtag) in doors_list:
            # Кнопка запроса открытия двери на стойке рядом с дверью
            y_btn = dh + 0.085 if dh < 12.25 else dl - 0.085
            make_box(
                f"DoorReqBase_{dtag}",
                size=(0.024, 0.068, 0.092),
                location=(side_sign * (S.HALF_W + 0.005), y_btn, 1.34),
                bevel=0.005, mat_name="trim_black_matte", col=col, parent=parent
            )
            make_cylinder(
                f"DoorReqBtn_{dtag}",
                radius=0.022, depth=0.018, segments=14, axis="X",
                location=(side_sign * (S.HALF_W + 0.014), y_btn, 1.34),
                mat_name="paint_door_yellow", col=col, parent=parent
            )


def build_exterior_details(root):
    """Строит все детали экстерьера DUEWAG N8C (обе маски, оптика, сцепки Scharfenberg, ливрея)."""
    col_ext = get_or_create_collection("04_Exterior_Lights_Couplers")
    _build_end_bumper_and_lights("A",  1.0, col_ext, root)
    _build_end_bumper_and_lights("B", -1.0, col_ext, root)
    _build_side_branding_and_details(col_ext, root)
