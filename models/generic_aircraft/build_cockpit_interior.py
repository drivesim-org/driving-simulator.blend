# -*- coding: utf-8 -*-
"""
Построение аутентичной 2-местной авиационной кабины пилотов с двойным управлением
(полностью открытой БЕЗ СТЁКОЛ для рендеров 10_cockpit.jpg, 12_seats_salon.jpg и 04_all_6_open.jpg!):
- классическая приборная панель с «шестёркой» пилотажных приборов (Six-Pack:
  IAS, AI, ALT, Turn Coordinator, Heading DG, VSI) + объёмные 3D-ободки;
- стек авионики NAV/COM 118.400, GPS VFR, XPDR 7000 с 3D-крутилками, тахометр RPM,
  двигательные приборы и панель тумблеров Magnetos/Lights;
- 2 авиационных штурвала (Control Yokes) с хромированными колонками (синхронно с элеронами!);
- центральный пьедестал: газ (чёрный), смесь (красный), обогрев карбюратора (серый),
  колесо триммера руля высоты, рычажок закрылков и красный топливный кран;
- 2 пары педалей руля направления (Rudder Pedals + Toe Brakes, синхронно с steer_angle_deg!);
- 2 пилотских кресла на салазках с подголовниками и 4-точечными красными ремнями.
"""

import math
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection,
    make_empty,
    make_box,
    make_beam,
    make_rod,
    make_cylinder,
    make_hollow_cylinder,
    make_sphere,
    make_tube_along_points,
    make_uv_plate,
)


def _build_instrument_panel_and_pedestal(root, col_cockpit):
    """Строит приборную панель Six-Pack, антибликовый козырёк, компас и центральный пьедестал."""
    y_dash = S.Y_DASH_FACE  # +2.100
    z_dash_mid = 1.285
    panel_w = 1.000
    panel_h = 0.420         # соотношение 1.00 : 0.42 == 2048 : 860 (идеально под six_pack_panel.png!)

    # 1. Основной металлический корпус приборной панели (врезается в боковины фюзеляжа и противопожарную перегородку!)
    make_box("Cockpit_DashBody", size=(1.08, 0.28, 0.44),
             location=(0.0, y_dash + 0.145, z_dash_mid), bevel=0.014,
             mat_name="cockpit_dash_dark", col=col_cockpit, parent=root)

    # Мягкий антибликовый козырёк (Glareshield) сверху приборки
    make_box("Cockpit_Glareshield", size=(1.07, 0.34, 0.044),
             location=(0.0, y_dash + 0.105, z_dash_mid + panel_h * 0.5 + 0.012), bevel=0.016,
             mat_name="cockpit_glareshield", col=col_cockpit, parent=root)

    # Магнитный авиационный компас (Wet Compass) по центру сверху козырька!
    make_cylinder("Cockpit_WetCompass_Post", radius=0.012, depth=0.055, axis="Z",
                  location=(0.0, y_dash + 0.02, z_dash_mid + panel_h * 0.5 + 0.048),
                  mat_name="cockpit_dash_dark", col=col_cockpit, parent=root)
    make_box("Cockpit_WetCompass_Housing", size=(0.068, 0.062, 0.058),
             location=(0.0, y_dash + 0.02, z_dash_mid + panel_h * 0.5 + 0.082), bevel=0.012,
             mat_name="cockpit_dash_dark", col=col_cockpit, parent=root)
    make_cylinder("Cockpit_WetCompass_Face", radius=0.022, depth=0.014, axis="Y",
                  location=(0.0, y_dash - 0.008, z_dash_mid + panel_h * 0.5 + 0.082),
                  mat_name="landing_light_lens", col=col_cockpit, parent=root)

    # 2. ЛИЦЕВАЯ ПАНЕЛЬ SIX-PACK + NAV/COM + RPM (UV строго 1:1 с six_pack_panel.png!)
    make_uv_plate("Cockpit_SixPack_Faceplate", width=panel_w, height=panel_h, thickness=0.010,
                  facing="-Y", location=(0.0, y_dash, z_dash_mid),
                  mat_name="cockpit_panel_sixpack", col=col_cockpit, parent=root)

    # Функция перевода пиксельных координат текстуры (2048 x 860) в 3D-координаты на приборке!
    def px_to_dash(px, py):
        u = px / 2048.0
        v = 1.0 - (py / 860.0)
        x = (u - 0.5) * panel_w
        z = z_dash_mid + (v - 0.5) * panel_h
        return x, z

    # Объёмные 3D-ободки (безли) всех 6 приборов Six-Pack + тахометра RPM!
    r_six = (142.0 / 2048.0) * panel_w  # ~ 0.069 м (стандартный авиационный 3-1/8" прибор!)
    six_centers = [
        ("IAS",  205, 206),
        ("AI",   525, 206),
        ("ALT",  845, 206),
        ("TURN", 205, 540),
        ("DG",   525, 540),
        ("VSI",  845, 540),
        ("RPM", 1770, 212),
    ]
    for dname, px, py in six_centers:
        dx, dz = px_to_dash(px, py)
        make_hollow_cylinder(f"Cockpit_Bezel_{dname}", r_outer=r_six + 0.005, r_inner=r_six - 0.004,
                             depth=0.016, segments=32, axis="Y",
                             location=(dx, y_dash - 0.008, dz),
                             mat_name="cockpit_dash_dark", col=col_cockpit, parent=root)
        # Кремальера настройки (барометр ALT, задатчик курса DG, силуэт AI)
        if dname in ("AI", "ALT", "DG"):
            make_cylinder(f"Cockpit_Knob_{dname}", radius=0.009, depth=0.022, segments=14, axis="Y",
                          location=(dx - r_six * 0.72, y_dash - 0.014, dz - r_six * 0.72),
                          mat_name="knob_black", col=col_cockpit, parent=root)

    # 3D-ободки 4 мини-приборов двигателя (OIL, FUEL, VOLT)
    r_mini = (74.0 / 2048.0) * panel_w
    for idx, (px, py) in enumerate(((1646, 446), (1892, 446), (1646, 616), (1892, 616))):
        dx, dz = px_to_dash(px, py)
        make_hollow_cylinder(f"Cockpit_MiniBezel_{idx}", r_outer=r_mini + 0.004, r_inner=r_mini - 0.003,
                             depth=0.014, segments=24, axis="Y",
                             location=(dx, y_dash - 0.007, dz),
                             mat_name="cockpit_dash_dark", col=col_cockpit, parent=root)

    # 3D-крутилки настройки частот на блоке NAV/COM 118.400 и транспондере XPDR 7000!
    for idx, (px, py) in enumerate(((1074, 322), (1498, 322), (1498, 237), (1498, 661), (1074, 661))):
        dx, dz = px_to_dash(px, py)
        make_cylinder(f"Cockpit_AvionicsKnob_{idx}", radius=0.011, depth=0.024, segments=16, axis="Y",
                      location=(dx, y_dash - 0.014, dz),
                      mat_name="knob_black", col=col_cockpit, parent=root)

    # 3D-тумблеры и ключ зажигания магнето в нижней линейке приборной панели!
    for i in range(10):
        px = 532 + i * 148
        dx, dz = px_to_dash(px, 796)
        if i == 0:
            # Ключ зажигания магнето (OFF-R-L-BOTH-START)
            make_cylinder("Cockpit_MagnetoKeyCyl", radius=0.012, depth=0.018, segments=16, axis="Y",
                          location=(dx, y_dash - 0.010, dz), mat_name="chrome", col=col_cockpit, parent=root)
            make_box("Cockpit_MagnetoKeyBlade", size=(0.005, 0.032, 0.020),
                     location=(dx, y_dash - 0.024, dz), rotation=(0.0, 0.45, 0.0),
                     mat_name="bronze_gear", col=col_cockpit, parent=root)
        else:
            mat_sw = "knob_red" if i == 1 else "chrome"
            make_cylinder(f"Cockpit_ToggleSwitch_{i}", radius=0.0045, depth=0.026, segments=10, axis="Y",
                          location=(dx, y_dash - 0.014, dz),
                          rotation=(0.28 if i in (1, 2, 3, 4) else -0.25, 0.0, 0.0),
                          mat_name=mat_sw, col=col_cockpit, parent=root)

    # 3. ЦЕНТРАЛЬНЫЙ ПЬЕДЕСТАЛ УПРАВЛЕНИЯ ДВИГАТЕЛЕМ (ГАЗ, СМЕСЬ, ОБОГРЕВ КАРБЮРАТОРА, ТРИММЕР, ЗАКРЫЛКИ!)
    make_box("Cockpit_CenterPedestal", size=(0.24, 0.34, 0.37),
             location=(0.0, y_dash - 0.04, 0.915), bevel=0.014,
             mat_name="cockpit_dash_dark", col=col_cockpit, parent=root)
    # Продольный центральный тоннель на полу между креслами
    make_box("Cockpit_FloorTunnel", size=(0.18, 1.12, 0.088),
             location=(0.0, 1.48, S.Z_FLOOR + 0.044), bevel=0.012,
             mat_name="cockpit_dash_dark", col=col_cockpit, parent=root)

    # Чёрный рычаг/ручка ГАЗА (Throttle), красная ручка СМЕСИ (Mixture), серая ОБОГРЕВА КАРБЮРАТОРА (Carb Heat)!
    controls = [
        ("CarbHeat", -0.072, 1.035, 0.075, "knob_grey",  0.015),
        ("Throttle",  0.000, 1.045, 0.115, "knob_black", 0.021),
        ("Mixture",  +0.072, 1.035, 0.095, "knob_red",   0.019),
    ]
    for cname, cx, cz, pull_len, mat_k, r_k in controls:
        make_cylinder(f"Control_{cname}_Bezel", radius=0.016, depth=0.016, segments=16, axis="Y",
                      location=(cx, y_dash - 0.21, cz), mat_name="chrome", col=col_cockpit, parent=root)
        make_cylinder(f"Control_{cname}_Rod", radius=0.0055, depth=pull_len, segments=12, axis="Y",
                      location=(cx, y_dash - 0.21 - pull_len * 0.5, cz),
                      mat_name="chrome", col=col_cockpit, parent=root)
        make_cylinder(f"Control_{cname}_Knob", radius=r_k, depth=0.032, segments=20, axis="Y",
                      location=(cx, y_dash - 0.21 - pull_len, cz), bevel=0.006,
                      mat_name=mat_k, col=col_cockpit, parent=root)

    # Колесо триммера руля высоты (Pitch Trim Wheel) на пьедестале
    make_cylinder("Control_TrimWheel", radius=0.068, depth=0.024, segments=28, axis="X",
                  location=(-0.032, y_dash - 0.20, 0.895), bevel=0.004,
                  mat_name="yoke_grip_black", col=col_cockpit, parent=root)
    make_box("Control_TrimIndicator", size=(0.018, 0.018, 0.010),
             location=(-0.006, y_dash - 0.218, 0.895),
             mat_name="paint_polar_white_smooth", col=col_cockpit, parent=root)

    # Рычажок управления закрылками (Flap Selector Lever) с белой рукояткой в форме крыла!
    make_box("Control_FlapSlot", size=(0.026, 0.016, 0.092),
             location=(+0.068, y_dash - 0.210, 0.905), mat_name="aluminum_anodized", col=col_cockpit, parent=root)
    make_cylinder("Control_FlapLever_Stem", radius=0.0045, depth=0.065, segments=10, axis="Y",
                  location=(+0.068, y_dash - 0.235, 0.918), mat_name="chrome", col=col_cockpit, parent=root)
    make_box("Control_FlapLever_WingKnob", size=(0.038, 0.018, 0.014),
             location=(+0.068, y_dash - 0.268, 0.918), bevel=0.004,
             mat_name="paint_polar_white_smooth", col=col_cockpit, parent=root)

    # Красный поворотный топливный кран (Fuel Selector: LEFT - BOTH - RIGHT) на тоннеле между креслами!
    make_cylinder("Control_FuelSelector_Plate", radius=0.056, depth=0.014, segments=24, axis="Z",
                  location=(0.0, 1.66, S.Z_FLOOR + 0.090), mat_name="aluminum_anodized", col=col_cockpit, parent=root)
    make_box("Control_FuelSelector_Handle", size=(0.022, 0.078, 0.026),
             location=(0.0, 1.66, S.Z_FLOOR + 0.106), bevel=0.005,
             mat_name="knob_red", col=col_cockpit, parent=root)


def _build_dual_control_yokes_and_pedals(root, col_cockpit):
    """
    Строит:
    1) ДВА авиационных штурвала (Control Yokes: левый PIC и правый инструктор),
       вращающихся по open_door_RR синхронно с элеронами;
    2) ДВЕ ПАРЫ педалей руля направления (Rudder Pedals + Toe Brakes),
       отклоняющихся по steer_angle_deg синхронно с носовым колесом и рулём направления!
    """
    pivots = {}

    # 1. ДВА АВИАЦИОННЫХ ШТУРВАЛА (CONTROL YOKES)
    for side, tag in ((-1, "L"), (+1, "R")):
        px = side * S.PILOT_X
        piv_yoke = make_empty(f"Pivot_Yoke_{tag}", location=(px, S.Y_DASH_FACE, S.Z_YOKE_AXIS),
                              col=col_cockpit, parent=root, size=0.10)
        pivots[f"Yoke_{tag}"] = piv_yoke

        # Фланец-втулка на приборной доске + хромированная трубчатая колонка штурвала!
        make_cylinder(f"Yoke_PanelCollar_{tag}", radius=0.024, depth=0.024, segments=20, axis="Y",
                      location=(px, S.Y_DASH_FACE - 0.005, S.Z_YOKE_AXIS),
                      mat_name="chrome", col=col_cockpit, parent=root)
        col_len = S.Y_DASH_FACE - S.Y_YOKE_GRIP + 0.18  # уходит внутрь приборки к звездочке элеронов!
        make_cylinder(f"Yoke_Shaft_{tag}", radius=0.015, depth=col_len, segments=20, axis="Y",
                      location=(0.0, -0.5 * (S.Y_DASH_FACE - S.Y_YOKE_GRIP) + 0.08, 0.0),
                      mat_name="chrome", col=col_cockpit, parent=piv_yoke)

        # Центральная ступица рогов штурвала (локально на y_grip = S.Y_YOKE_GRIP - S.Y_DASH_FACE = -0.330)
        yg = S.Y_YOKE_GRIP - S.Y_DASH_FACE
        make_box(f"Yoke_CenterHub_{tag}", size=(0.095, 0.044, 0.068),
                 location=(0.0, yg, 0.0), bevel=0.014,
                 mat_name="yoke_grip_black", col=col_cockpit, parent=piv_yoke)
        # Металлический кружок-эмблема по центру штурвала
        make_cylinder(f"Yoke_CenterCap_{tag}", radius=0.022, depth=0.010, segments=20, axis="Y",
                      location=(0.0, yg - 0.022, 0.0), mat_name="paint_cobalt_blue", col=col_cockpit, parent=piv_yoke)

        # Классические авиационные U-/W-рога штурвала (симметричные эргономичные рукоятки!)
        pts_yoke = [
            (-0.148, yg - 0.012, +0.102),
            (-0.156, yg - 0.005, +0.010),
            (-0.132, yg,         -0.068),
            (-0.065, yg,         -0.055),
            ( 0.000, yg,         -0.018),
            (+0.065, yg,         -0.055),
            (+0.132, yg,         -0.068),
            (+0.156, yg - 0.005, +0.010),
            (+0.148, yg - 0.012, +0.102),
        ]
        make_tube_along_points(f"Yoke_Horns_{tag}", pts_yoke, radius=0.0185,
                               segments=14, samples=34, closed=False, cap_ends=True,
                               mat_name="yoke_grip_black", col=col_cockpit, parent=piv_yoke)
        # Красная кнопка радиосвязи (PTT — Push To Talk) на левом роге командира!
        if side < 0:
            make_cylinder("Yoke_PTT_Button_L", radius=0.008, depth=0.016, segments=14, axis="Y",
                          location=(-0.148, yg - 0.024, +0.088),
                          mat_name="knob_red", col=col_cockpit, parent=piv_yoke)

    # 2. ДВЕ ПАРЫ АВИАЦИОННЫХ ПЕДАЛЕЙ РУЛЯ НАПРАВЛЕНИЯ + РАЗДЕЛЬНЫЕ ТОРМОЗА (TOE BRAKES!)
    # Общая поперечная торсионная труба под приборкой (Y = +2.22, Z = 0.80)
    make_cylinder("RudderPedals_CrossTube", radius=0.016, depth=1.02, segments=18, axis="X",
                  location=(0.0, 2.22, 0.80), mat_name="engine_mount_steel", col=col_cockpit, parent=root)

    # 2 группы педалей (левые педали обоих пилотов движутся вместе, правые — в противофазе!)
    for p_side, p_tag in ((-1, "LeftPedals"), (+1, "RightPedals")):
        piv_ped = make_empty(f"Pivot_Rudder_{p_tag}", location=(0.0, 2.22, 0.80),
                             col=col_cockpit, parent=root, size=0.08)
        pivots[f"Rudder_{p_tag}"] = piv_ped

        # У левого пилота (-0.275) педали на -0.37 и -0.18; у правого (+0.275) на +0.18 и +0.37
        for pilot_x, p_lbl in ((-S.PILOT_X, "PIC"), (+S.PILOT_X, "COP")):
            ped_x = pilot_x + p_side * 0.095
            # Стойка педали
            make_beam(f"RudderPedal_Arm_{p_lbl}_{p_tag}",
                      (ped_x, 0.0, 0.0), (ped_x, -0.055, 0.145),
                      width=0.016, height=0.022, bevel=0.003,
                      mat_name="aluminum_anodized", col=col_cockpit, parent=piv_ped)
            # Нижняя опора пятки + верхняя перфорированная педаль тормоза (Toe Brake!)
            make_box(f"RudderPedal_Pad_{p_lbl}_{p_tag}", size=(0.078, 0.018, 0.135),
                     location=(ped_x, -0.062, 0.155), rotation=(-0.22, 0.0, 0.0), bevel=0.005,
                     mat_name="step_antislip", col=col_cockpit, parent=piv_ped, box_uv_scale=6.0)
            # Маленький гидравлический тормозной цилиндр за педалью (жёстко прикреплён к рычагу и педали!)
            make_cylinder(f"RudderPedal_BrakeCyl_{p_lbl}_{p_tag}", radius=0.011, depth=0.095,
                          segments=12, axis="Y", location=(ped_x, -0.022, 0.160),
                          mat_name="brake_caliper_red", col=col_cockpit, parent=piv_ped)

    return pivots


def _build_pilot_seats_and_overhead(root, col_cockpit):
    """Строит оба пилотских кресла с 4-точечными ремнями и потолочную консоль центроплана."""
    # 1. ДВА ЭРГОНОМИЧНЫХ ПИЛОТСКИХ КРЕСЛА (левое командира PIC и правое инструктора!)
    for side, tag in ((-1, "L"), (+1, "R")):
        sx = side * S.PILOT_X
        sy = S.Y_SEAT_BASE  # +1.360

        # 2 алюминиевые направляющие салазки на полу кабины (X = sx ± 0.16)
        for dx_r in (-0.16, +0.16):
            make_box(f"Seat_FloorRail_{tag}_{dx_r:+.2f}", size=(0.026, 0.62, 0.020),
                     location=(sx + dx_r, sy + 0.02, S.Z_FLOOR + 0.036), bevel=0.003,
                     mat_name="aluminum_anodized", col=col_cockpit, parent=root)
            # Ножки трубчатого каркаса кресла
            make_beam(f"Seat_LegFront_{tag}_{dx_r:+.2f}",
                      (sx + dx_r, sy + 0.18, S.Z_FLOOR + 0.042),
                      (sx + dx_r, sy + 0.18, S.Z_SEAT_CUSHION - 0.02),
                      width=0.022, height=0.022, mat_name="engine_mount_steel", col=col_cockpit, parent=root)
            make_beam(f"Seat_LegRear_{tag}_{dx_r:+.2f}",
                      (sx + dx_r, sy - 0.17, S.Z_FLOOR + 0.042),
                      (sx + dx_r, sy - 0.17, S.Z_SEAT_CUSHION - 0.03),
                      width=0.022, height=0.022, mat_name="engine_mount_steel", col=col_cockpit, parent=root)

        # Подушка сиденья + боковые кожаные валики
        make_box(f"Seat_CushionCenter_{tag}", size=(0.34, 0.44, 0.085),
                 location=(sx, sy + 0.01, S.Z_SEAT_CUSHION), rotation=(0.06, 0.0, 0.0), bevel=0.022,
                 mat_name="seat_aviation_fabric", col=col_cockpit, parent=root, box_uv_scale=2.2)
        for dx_b, btag in ((-0.175, "Out"), (+0.175, "In")):
            make_box(f"Seat_CushionBolster_{tag}_{btag}", size=(0.085, 0.45, 0.105),
                     location=(sx + dx_b, sy + 0.01, S.Z_SEAT_CUSHION + 0.018),
                     rotation=(0.06, 0.0, 0.0), bevel=0.028,
                     mat_name="seat_bolster_navy", col=col_cockpit, parent=root)

        # Профилированная спинка пилотского кресла (наклон назад ~12.6° -> +X rotation!)
        back_tilt = +0.22
        y_bk = sy - 0.23
        z_bk = S.Z_SEAT_CUSHION + 0.30
        make_box(f"Seat_BackrestCenter_{tag}", size=(0.33, 0.078, 0.56),
                 location=(sx, y_bk, z_bk), rotation=(back_tilt, 0.0, 0.0), bevel=0.020,
                 mat_name="seat_aviation_fabric", col=col_cockpit, parent=root, box_uv_scale=2.2)
        for dx_b, btag in ((-0.17, "Out"), (+0.17, "In")):
            make_box(f"Seat_BackBolster_{tag}_{btag}", size=(0.082, 0.095, 0.54),
                     location=(sx + dx_b, y_bk + 0.015, z_bk), rotation=(back_tilt, 0.0, 0.0), bevel=0.026,
                     mat_name="seat_bolster_navy", col=col_cockpit, parent=root)

        # Регулируемый подголовник на 2 хромированных стойках (строго по оси спинки!)
        for dx_h in (-0.065, +0.065):
            make_cylinder(f"Seat_HeadrestPost_{tag}_{dx_h:+.2f}", radius=0.009, depth=0.22,
                          segments=12, axis="Z",
                          location=(sx + dx_h, y_bk - 0.060, z_bk + 0.270), rotation=(back_tilt, 0.0, 0.0),
                          mat_name="chrome", col=col_cockpit, parent=root)
        make_box(f"Seat_Headrest_{tag}", size=(0.24, 0.082, 0.145),
                 location=(sx, y_bk - 0.082, z_bk + 0.375), rotation=(back_tilt * 0.7, 0.0, 0.0), bevel=0.026,
                 mat_name="seat_bolster_navy", col=col_cockpit, parent=root)

        # 4-ТОЧЕЧНЫЙ КРАСНЫЙ АВИАЦИОННЫЙ РЕМЕНЬ БЕЗОПАСНОСТИ (2 плечевые + 2 поясные лямки + пряжка!)
        # 2 плечевые лямки от верха спинки к центральной пряжке на подушке
        for dx_s, stag in ((-0.095, "L"), (+0.095, "R")):
            pts_sh = [
                (sx + dx_s, y_bk - 0.04, z_bk + 0.25),
                (sx + dx_s, y_bk + 0.05, z_bk + 0.24),
                (sx + dx_s * 0.75, y_bk + 0.11, z_bk + 0.02),
                (sx + dx_s * 0.35, sy - 0.02, S.Z_SEAT_CUSHION + 0.062),
            ]
            make_tube_along_points(f"Seat_HarnessShoulder_{tag}_{stag}", pts_sh, radius=0.015,
                                   segments=8, samples=16, mat_name="harness_red", col=col_cockpit, parent=root)
        # 2 поясные лямки
        for dx_w, wtag in ((-0.20, "L"), (+0.20, "R")):
            make_beam(f"Seat_HarnessLap_{tag}_{wtag}",
                      (sx + dx_w, sy - 0.04, S.Z_SEAT_CUSHION + 0.02),
                      (sx,        sy + 0.02, S.Z_SEAT_CUSHION + 0.060),
                      width=0.036, height=0.012, bevel=0.002,
                      mat_name="harness_red", col=col_cockpit, parent=root)
        # Центральная хромированная поворотная авиационная пряжка (Quick-Release Buckle!)
        make_cylinder(f"Seat_HarnessBuckle_{tag}", radius=0.032, depth=0.018, segments=20, axis="Z",
                      location=(sx, sy + 0.02, S.Z_SEAT_CUSHION + 0.066), bevel=0.004,
                      mat_name="chrome", col=col_cockpit, parent=root)

    # 2. ПОТОЛОЧНАЯ КОНСОЛЬ ЦЕНТРОПЛАНА (динамики, плафон, вентиляция — БЕЗ СТЁКОЛ!)
    make_box("Cockpit_OverheadConsole", size=(0.30, 1.05, 0.042),
             location=(0.0, 1.18, S.Z_CABIN_ROOF - 0.022), bevel=0.010,
             mat_name="cockpit_door_trim", col=col_cockpit, parent=root)
    # 2 решётки потолочных динамиков + центральный плафон освещения
    for dy_sp in (-0.28, +0.28):
        make_cylinder(f"Cockpit_OverheadSpeaker_{dy_sp:+.2f}", radius=0.062, depth=0.014, segments=22, axis="Z",
                      location=(0.0, 1.18 + dy_sp, S.Z_CABIN_ROOF - 0.044),
                      mat_name="cockpit_dash_dark", col=col_cockpit, parent=root)
    make_sphere("Cockpit_DomeLight", radius=0.036, scale=(1.0, 1.2, 0.45),
                location=(0.0, 1.18, S.Z_CABIN_ROOF - 0.045),
                mat_name="landing_light_lens", col=col_cockpit, parent=root)
    # 2 трубки приточной вентиляции кабины у передних углов потолка
    for side, tag in ((-1, "L"), (+1, "R")):
        make_cylinder(f"Cockpit_AirVentTube_{tag}", radius=0.016, depth=0.14, segments=14, axis="Y",
                      location=(side * 0.42, 1.66, S.Z_CABIN_ROOF - 0.042),
                      mat_name="chrome", col=col_cockpit, parent=root)


def build_cockpit_interior(root):
    """Строит весь открытый 2-местный учебный кокпит пилотов и возвращает пивоты штурвалов и педалей."""
    col_cockpit = get_or_create_collection("09_Cockpit_Interior")
    _build_instrument_panel_and_pedestal(root, col_cockpit)
    pivots = _build_dual_control_yokes_and_pedals(root, col_cockpit)
    _build_pilot_seats_and_overhead(root, col_cockpit)
    return pivots
