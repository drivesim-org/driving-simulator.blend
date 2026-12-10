# -*- coding: utf-8 -*-
"""
Модульная пожарная надстройка (Geräteaufbau) и задний насосный отсек (Pumpenraum FPN 10-2000)
немецкого пожарного автомобиля HLF 20/16 (FEUERWEHR 112):
- Подрамник жёстко состыкован с лонжеронами лестничной рамы;
- Пожарно-красный (RAL 3000) каркас надстройки с белой полосой и чисто-белыми задними арками;
- По 3 отсека на каждый борт (G1/G3/G5 слева, G2/G4/G6 справа) с настоящими 3D-гофрированными
  серебристыми алюминиевыми рольставнями, направляющими, тягами-ручками и поворотными замками;
- Боковые откидные подножки под глубокими отсеками G1/G2 и G5/G6 + габаритные маркеры;
- Детализированный задний насосный отсек: полуоткрытая рольставня сверху, приборная панель
  насоса FPN 10-2000 с манометрами и индикаторами баков, коллектор пожарного насоса,
  5 латунных головок Storz (1x A-110 + 2x B-75 + 2x C-52) с клыками и кранами,
  катушка быстрого реагирования (Schnellangriff) с красным рукавом;
- Откидная задняя ступенька (Heckauftritt), красно-белые предупреждающие шевроны DIN 30710,
  задние 3-цветные фонари Hella, госномер S FW 112 и верхняя надпись FEUERWEHR 112!
"""

import math
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, create_mesh_object, assign_planar_uv,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    add_box_to_bm,
)


def _build_curved_rear_arch(name, side, y_center, r_in, r_out, x_in, x_out, mat_name, col, parent):
    """Строит плавную дугу задней колёсной арки / чисто-белого расширителя крыла."""
    bm = bmesh.new()
    n_seg = 28
    ro_e, ri_e, ro_i, ri_i = [], [], [], []
    for k in range(n_seg + 1):
        ang = math.radians(-10.0 + 200.0 * (k / n_seg))
        ca, sa = math.cos(ang), math.sin(ang)
        cy_o, cz_o = y_center + r_out * ca, S.TIRE_RADIUS + r_out * sa
        cy_i, cz_i = y_center + r_in * ca, S.TIRE_RADIUS + r_in * sa
        ro_e.append(bm.verts.new((x_out, cy_o, cz_o)))
        ri_e.append(bm.verts.new((x_in,  cy_o, cz_o)))
        ro_i.append(bm.verts.new((x_out, cy_i, cz_i)))
        ri_i.append(bm.verts.new((x_in,  cy_i, cz_i)))
    for k in range(n_seg):
        bm.faces.new((ri_e[k], ro_e[k], ro_e[k + 1], ri_e[k + 1]))
        bm.faces.new((ro_i[k], ri_i[k], ri_i[k + 1], ro_i[k + 1]))
        bm.faces.new((ro_e[k], ro_i[k], ro_i[k + 1], ro_e[k + 1]))
        bm.faces.new((ri_i[k], ri_e[k], ri_e[k + 1], ri_i[k + 1]))
    bm.faces.new((ri_e[0], ri_i[0], ro_i[0], ro_e[0]))
    bm.faces.new((ro_e[-1], ro_i[-1], ri_i[-1], ri_e[-1]))
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0)


def _build_side_roller_shutter(bay_name, side, y0, y1, z0, z1, col, parent):
    """
    Строит реалистичную гофрированную серебристую алюминиевую рольставню (Rollladen):
    - тёмно-анодированная утопленная рама-направляющие по периметру;
    - объёмные 3D-гофрированные горизонтальные ламели (объединены в один чистый BMesh);
    - нижняя силовая рейка-ручка во всю ширину (Griffstange) на кронштейнах + замок (Drehriegel)!
    """
    ym = 0.5 * (y0 + y1)
    zm = 0.5 * (z0 + z1)
    w_y = y1 - y0
    h_z = z1 - z0
    x_frame = side * 1.210
    x_slat = side * 1.192

    # 1. Периметральная рама-направляющие рольставни
    frame_t = 0.036
    make_box(f"Shutter_{bay_name}_RailF", size=(0.055, frame_t, h_z + 0.02),
             location=(x_frame, y1 - frame_t * 0.5, zm), bevel=0.004,
             mat_name="shutter_frame_alu", col=col, parent=parent)
    make_box(f"Shutter_{bay_name}_RailR", size=(0.055, frame_t, h_z + 0.02),
             location=(x_frame, y0 + frame_t * 0.5, zm), bevel=0.004,
             mat_name="shutter_frame_alu", col=col, parent=parent)
    make_box(f"Shutter_{bay_name}_RailTop", size=(0.062, w_y, 0.048),
             location=(x_frame, ym, z1 - 0.024), bevel=0.005,
             mat_name="shutter_frame_alu", col=col, parent=parent)
    make_box(f"Shutter_{bay_name}_RailBot", size=(0.058, w_y, 0.036),
             location=(x_frame, ym, z0 + 0.018), bevel=0.004,
             mat_name="shutter_frame_alu", col=col, parent=parent)

    # 2. Сплошная внутренняя подложка шторки + реальные 3D-гофрированные алюминиевые ламели!
    bm = bmesh.new()
    # Подложка для идеальной светонепроницаемости и контакта с направляющими
    add_box_to_bm(bm, size=(0.024, w_y - 0.03, h_z - 0.04), location=(x_slat - side * 0.012, ym, zm))
    # Горизонтальные профилированные ламели с шагом 52 мм (3D-гофра!)
    slat_pitch = 0.052
    z_start = z0 + 0.055
    z_end = z1 - 0.055
    n_slats = max(8, int((z_end - z_start) / slat_pitch))
    dz = (z_end - z_start) / n_slats
    for i in range(n_slats):
        zs = z_start + (i + 0.5) * dz
        # Главная выпуклая полка ламели + центральное ребро жёсткости
        add_box_to_bm(bm, size=(0.022, w_y - 0.04, dz * 0.78), location=(x_slat, ym, zs))
        add_box_to_bm(bm, size=(0.014, w_y - 0.05, dz * 0.34), location=(x_slat + side * 0.010, ym, zs))

    sh_obj = create_mesh_object(f"Shutter_{bay_name}_CorrugatedSlats", bm,
                                mat_name="roller_shutter_alu", col=col, parent=parent,
                                smooth=True, edge_split_deg=38.0)
    assign_planar_uv(sh_obj.data, axis="X", tile_u=1.0, tile_v=max(1.0, h_z / 1.2))

    # 3. Нижняя ручка-штанга подъёма (Griffstange) во всю ширину + поворотный замок (Drehriegel)
    z_bar = z0 + 0.105
    make_cylinder(f"Shutter_{bay_name}_PullBar", radius=0.014, depth=w_y - 0.14, axis="Y",
                  location=(side * 1.226, ym, z_bar), mat_name="chrome", col=col, parent=parent)
    for dy_b, btag in ((-w_y * 0.40, "R"), (w_y * 0.40, "F")):
        make_box(f"Shutter_{bay_name}_PullBracket_{btag}", size=(0.042, 0.032, 0.038),
                 location=(side * 1.210, ym + dy_b, z_bar), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)
    # Центральный замок рольставни с красным флажком
    make_box(f"Shutter_{bay_name}_LockBody", size=(0.026, 0.11, 0.068),
             location=(side * 1.214, ym, z_bar + 0.055), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box(f"Shutter_{bay_name}_LockLatch", size=(0.020, 0.065, 0.024),
             location=(side * 1.228, ym, z_bar + 0.055), bevel=0.003,
             mat_name="wire_red", col=col, parent=parent)


def _build_storz_coupling(name, x, y, z, r_outer, valve_color, col, parent):
    """
    Строит аутентичный немецкий латунный пожарный разъём Storz (A-110 / B-75 / C-52):
    - фланец на коллекторе + цилиндр корпуса + рифлёное кольцо Storz;
    - 2 характерных изогнутых клыка захвата (Knaggen) сверху/снизу;
    - латунная крышка-заглушка + рукоятка шарового крана!
    """
    # Трубный отвод из насосного коллектора в -Y
    make_cylinder(f"{name}_PipeNeck", radius=r_outer * 0.68, depth=0.14, segments=20, axis="Y",
                  location=(x, y + 0.07, z), mat_name="pump_body_red", col=col, parent=parent)
    # Латунный корпус и фланцевое кольцо Storz
    make_cylinder(f"{name}_BrassBody", radius=r_outer * 0.88, depth=0.065, segments=24, axis="Y",
                  location=(x, y - 0.015, z), bevel=0.006, mat_name="storz_brass", col=col, parent=parent)
    make_cylinder(f"{name}_StorzRing", radius=r_outer, depth=0.036, segments=24, axis="Y",
                  location=(x, y - 0.052, z), bevel=0.005, mat_name="storz_brass", col=col, parent=parent)
    # 2 клыка-зацепа Storz (сверху и снизу обода)
    for sz, ltag in ((-1, "Bot"), (1, "Top")):
        make_box(f"{name}_StorzLug_{ltag}", size=(r_outer * 0.55, 0.034, r_outer * 0.42),
                 location=(x, y - 0.056, z + sz * (r_outer * 0.92)), bevel=0.004,
                 mat_name="storz_brass", col=col, parent=parent)
    # Латунная крышка-заглушка в центре
    make_cylinder(f"{name}_BlindCap", radius=r_outer * 0.78, depth=0.024, segments=20, axis="Y",
                  location=(x, y - 0.072, z), bevel=0.005, mat_name="storz_brass", col=col, parent=parent)
    make_box(f"{name}_CapBar", size=(r_outer * 1.10, 0.020, 0.022),
             location=(x, y - 0.086, z), bevel=0.003, mat_name="storz_brass", col=col, parent=parent)
    # Кран управления над разъёмом
    make_cylinder(f"{name}_ValveStem", radius=0.012, depth=0.08, segments=12, axis="Z",
                  location=(x, y + 0.03, z + r_outer + 0.03), mat_name="chrome", col=col, parent=parent)
    make_box(f"{name}_ValveHandle", size=(0.026, 0.105, 0.022),
             location=(x, y - 0.01, z + r_outer + 0.07), bevel=0.004,
             mat_name=valve_color, col=col, parent=parent)


def _build_rear_pump_compartment(col, root):
    """Задний насосный отсек (Pumpenraum GR): полуоткрытая рольставня, панель FPN 10-2000, Storz, рукавная катушка."""
    yr = S.Y_BODY_REAR  # -3.820

    # 1. Внутренняя ниша насосного отсека (X = -0.80..+0.80, Z = 0.86..2.66, глубина до Y = -3.38)
    make_box("PumpBay_BackWall", size=(1.66, 0.06, 1.84),
             location=(0.0, yr + 0.44, 1.76), mat_name="shutter_frame_alu", col=col, parent=root)
    pf = make_box("PumpBay_FloorTread", size=(1.64, 0.48, 0.04),
                  location=(0.0, yr + 0.22, 0.88), bevel=0.004,
                  mat_name="aluminum_treadplate", col=col, parent=root)
    assign_planar_uv(pf.data, axis="Z", tile_u=2.0, tile_v=1.0)
    make_box("PumpBay_Ceiling", size=(1.64, 0.48, 0.04),
             location=(0.0, yr + 0.22, 2.66), mat_name="shutter_frame_alu", col=col, parent=root)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"PumpBay_InnerWall_{tag}", size=(0.05, 0.48, 1.82),
                 location=(sgn * 0.80, yr + 0.22, 1.76), mat_name="shutter_frame_alu", col=col, parent=root)
        # Направляющие рельсы задней рольставни
        make_box(f"PumpBay_ShutterRail_{tag}", size=(0.045, 0.055, 1.80),
                 location=(sgn * 0.785, yr + 0.02, 1.76), bevel=0.004,
                 mat_name="shutter_frame_alu", col=col, parent=root)

    # 2. Полуоткрытая верхняя серебристая рольставня насосного отсека (Z = 2.28..2.65 -> насос полностью виден!)
    bm_rs = bmesh.new()
    add_box_to_bm(bm_rs, size=(1.54, 0.024, 0.36), location=(0.0, yr + 0.04, 2.46))
    for i in range(7):
        zs = 2.30 + i * 0.050
        add_box_to_bm(bm_rs, size=(1.52, 0.024, 0.040), location=(0.0, yr + 0.025, zs))
    rs_obj = create_mesh_object("PumpBay_RolledShutter", bm_rs, mat_name="roller_shutter_alu",
                                col=col, parent=root, smooth=True, edge_split_deg=38.0)
    assign_planar_uv(rs_obj.data, axis="Y", flip_x=False)
    # Ручка-штанга на нижней кромке приоткрытой задней рольставни
    make_cylinder("PumpBay_ShutterPullBar", radius=0.013, depth=1.42, axis="X",
                  location=(0.0, yr + 0.002, 2.285), mat_name="chrome", col=col, parent=root)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"PumpBay_ShutterPullBrk_{tag}", size=(0.032, 0.042, 0.036),
                 location=(sgn * 0.62, yr + 0.022, 2.285), mat_name="trim_black_matte", col=col, parent=root)

    # 3. ПРИБОРНАЯ ПАНЕЛЬ ПОЖАРНОГО НАСОСА FPN 10-2000 С МАНОМЕТРАМИ И ИНДИКАТОРАМИ!
    make_box("PumpPanel_SteelHousing", size=(1.46, 0.16, 0.62),
             location=(0.0, yr + 0.34, 1.92), rotation=(math.radians(8.0), 0.0, 0.0),
             bevel=0.014, mat_name="shutter_frame_alu", col=col, parent=root)
    # Высокодетализированная текстурная панель приборов насоса (смотрит в -Y -> flip_x=False!)
    pface = make_box("PumpPanel_InstrumentFace", size=(1.38, 0.016, 0.56),
                     location=(0.0, yr + 0.256, 1.92), rotation=(math.radians(8.0), 0.0, 0.0),
                     mat_name="pump_panel_hlf", col=col, parent=root)
    assign_planar_uv(pface.data, axis="Y", flip_x=False)

    # 2 объёмных хромированных ободка манометров + 3D-кнопка аварийного останова + подсветка отсека!
    for gx, gtag in ((-0.48, "Inlet"), (-0.17, "Outlet")):
        make_hollow_cylinder(f"PumpGauge_ChromeBezel_{gtag}", r_outer=0.105, r_inner=0.092, depth=0.024,
                             segments=28, axis="Y", location=(gx, yr + 0.244, 1.93),
                             rotation=(math.radians(8.0), 0.0, 0.0),
                             mat_name="chrome", col=col, parent=root)
    # Красная грибковая кнопка NOT-AUS и регулятор оборотов (надёжно встроены в наклонную панель!)
    make_cylinder("PumpPanel_EStopButton", radius=0.028, depth=0.068, segments=16, axis="Y",
                  location=(0.24, yr + 0.268, 1.80), mat_name="wire_red", col=col, parent=root)
    make_cylinder("PumpPanel_ThrottleKnob", radius=0.032, depth=0.074, segments=16, axis="Y",
                  location=(-0.02, yr + 0.272, 1.72), mat_name="trim_black_matte", col=col, parent=root)
    # Светодиодная лампа освещения насосного отсека прямо на козырьке приборной панели
    make_box("PumpBay_WorkLight", size=(1.18, 0.075, 0.038),
             location=(0.0, yr + 0.285, 2.225), bevel=0.005,
             mat_name="scene_floodlight_led", col=col, parent=root)

    # 4. ЦЕНТРОБЕЖНЫЙ ПОЖАРНЫЙ НАСОС FPN 10-2000 + КОЛЛЕКТОР + 5 ЛАТУННЫХ РАЗЪЁМОВ STORZ!
    # Корпус улитки пожарного насоса (соединён с валом КОМ PTO_FirePump_DriveShaft на Y = -3.42!)
    make_cylinder("FirePump_MainVolute", radius=0.22, depth=0.26, segments=28, axis="Y",
                  location=(0.0, yr + 0.34, 1.24), bevel=0.025,
                  mat_name="pump_body_red", col=col, parent=root)
    make_box("FirePump_BasePedestal", size=(0.54, 0.34, 0.26),
             location=(0.0, yr + 0.32, 1.02), bevel=0.012,
             mat_name="chassis_black", col=col, parent=root)
    # Поперечный распределительный коллектор давления (соединяет все 5 разъёмов Storz!)
    make_cylinder("FirePump_PressureManifold", radius=0.072, depth=1.38, segments=22, axis="X",
                  location=(0.0, yr + 0.30, 1.24), bevel=0.012,
                  mat_name="pump_body_red", col=col, parent=root)
    # Вертикальные трубы подачи от водяного бака (2000 л) в насос
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_cylinder(f"FirePump_TankFeedPipe_{tag}", radius=0.055, depth=0.42, segments=16, axis="Z",
                      location=(sgn * 0.24, yr + 0.36, 1.44), mat_name="pump_body_red", col=col, parent=root)

    # 5 латунных головок Storz:
    # Центр: Storz-A (110 мм) всасывающий патрубок + 2x Storz-C (52 мм) + 2x Storz-B (75 мм)!
    _build_storz_coupling("Storz_A_Suction_Center", 0.00, yr + 0.16, 1.24, 0.088, "cap_blue",   col, root)
    _build_storz_coupling("Storz_C_Outlet_L",      -0.31, yr + 0.18, 1.24, 0.056, "cap_yellow", col, root)
    _build_storz_coupling("Storz_C_Outlet_R",       0.31, yr + 0.18, 1.24, 0.056, "cap_yellow", col, root)
    _build_storz_coupling("Storz_B_Outlet_L",      -0.59, yr + 0.18, 1.24, 0.070, "wire_red",   col, root)
    _build_storz_coupling("Storz_B_Outlet_R",       0.59, yr + 0.18, 1.24, 0.070, "wire_red",   col, root)

    # 5. Катушка рукава быстрого реагирования (Schnellangriffshaspel) в правой верхней зоне насоса
    make_cylinder("QuickAttack_ReelDrum", radius=0.14, depth=0.18, segments=24, axis="X",
                  location=(0.64, yr + 0.28, 1.54), mat_name="pump_body_red", col=col, parent=root)
    make_cylinder("QuickAttack_RedHoseCoil", radius=0.125, depth=0.14, segments=24, axis="X",
                  location=(0.64, yr + 0.28, 1.54), bevel=0.015, mat_name="hose_red", col=col, parent=root)
    make_cylinder("QuickAttack_BrassNozzle", radius=0.022, depth=0.18, segments=14, axis="Y",
                  location=(0.64, yr + 0.14, 1.54), mat_name="storz_brass", col=col, parent=root)


def _build_rear_chevrons_lights_and_step(col, root):
    """Задние предупреждающие шевроны DIN 30710, фонари Hella, госномер S FW 112, надпись FEUERWEHR 112 и откидная ступенька."""
    yr = S.Y_BODY_REAR  # -3.820

    # 1. Красно-белые предупреждающие шевроны на левой и правой задних стойках кормы!
    for sgn, tag, mat_c in ((-1, "L", "chevrons_rear_l"), (1, "R", "chevrons_rear_r")):
        ch = make_box(f"Rear_WarningChevrons_{tag}", size=(0.38, 0.010, 1.80),
                      location=(sgn * 1.02, yr - 0.004, 1.76),
                      mat_name=mat_c, col=col, parent=root)
        assign_planar_uv(ch.data, axis="Y", flip_x=False)

    # 2. Верхняя надпись "FEUERWEHR 112" на заднем фризе над насосным отсеком
    dec_r = make_box("Decal_RearHeader_FEUERWEHR112", size=(1.54, 0.008, 0.22),
                     location=(0.0, yr - 0.004, 2.795),
                     mat_name="decal_rear_header", col=col, parent=root)
    assign_planar_uv(dec_r.data, axis="Y", flip_x=False)

    # Камера заднего вида по центру под самой кромкой крыши
    make_box("Rear_BackupCamera_Pod", size=(0.12, 0.09, 0.065),
             location=(0.0, yr - 0.035, 2.99), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=root)

    # 3. Задние 3-цветные 5-секционные фонари Hella (врезаны в нижнюю белую/красную балку кормы!)
    zt = 0.71
    for sgn, tag in ((-1, "L"), (1, "R")):
        xc = sgn * 0.88
        make_box(f"RearTaillight_Housing_{tag}", size=(0.46, 0.070, 0.142),
                 location=(xc, yr - 0.010, zt), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=root)
        sections = [
            ("TurnAmber",  0.175, 0.092, "taillight_amber"),
            ("BrakeRed",   0.082, 0.090, "taillight_red"),
            ("TailRefl",  -0.012, 0.092, "taillight_reflector_red"),
            ("RevClear",  -0.102, 0.084, "taillight_clear"),
            ("FogRed",    -0.184, 0.076, "taillight_red"),
        ]
        for sname, dx_local, sw, smat in sections:
            sec = make_box(f"RearTaillight_{sname}_{tag}", size=(sw, 0.022, 0.118),
                           location=(xc + sgn * dx_local, yr - 0.042, zt), bevel=0.004,
                           mat_name=smat, col=col, parent=root)
            assign_planar_uv(sec.data, axis="Y")
        # Габаритный резиновый рожок по бокам кормы
        make_cylinder(f"Rear_SideMarkerArm_{tag}", radius=0.014, depth=0.10, axis="X",
                      location=(sgn * 1.24, yr + 0.06, 0.62), mat_name="rubber_black", col=col, parent=root)
        make_cylinder(f"Rear_SideMarkerBulb_{tag}", radius=0.022, depth=0.036, axis="Y",
                      location=(sgn * 1.28, yr + 0.05, 0.62), mat_name="taillight_red", col=col, parent=root)

    # 4. Задний немецкий госномер S FW 112 по центру под насосным отсеком
    pr_loc = (0.0, yr - 0.026, 0.72)
    make_box("PlateFrame_Rear", size=(0.545, 0.022, 0.136),
             location=(pr_loc[0], pr_loc[1] + 0.010, pr_loc[2] - 0.008), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=root)
    plate_r = make_box("LicensePlate_Rear_SFW112", size=(0.520, 0.010, 0.110),
                       location=pr_loc, bevel=0.001, mat_name="license_plate", col=col, parent=root)
    assign_planar_uv(plate_r.data, axis="Y", flip_x=False)
    strip_r = make_box("PlateHolderStrip_Rear", size=(0.520, 0.010, 0.022),
                       location=(pr_loc[0], pr_loc[1] - 0.002, pr_loc[2] - 0.064),
                       mat_name="plate_holder_fw", col=col, parent=root)
    assign_planar_uv(strip_r.data, axis="Y", flip_x=False)

    # 5. ОТКИДНАЯ ЗАДНЯЯ СТУПЕНЬКА (Heckauftritt) С РИФЛЁНЫМ АЛЮМИНИЕМ И ШЕВРОНАМИ!
    # Выступает до Y = -3.900 (строго 7.800 м общая длина автомобиля!)
    make_box("RearStep_MainBeam", size=(2.36, 0.16, 0.11),
             location=(0.0, -3.82, 0.49), bevel=0.012,
             mat_name="paint_pure_white", col=col, parent=root)
    step_top = make_box("RearStep_Treadplate", size=(2.28, 0.15, 0.022),
                        location=(0.0, -3.825, 0.550), bevel=0.003,
                        mat_name="aluminum_treadplate", col=col, parent=root)
    assign_planar_uv(step_top.data, axis="Z", tile_u=4.0, tile_v=1.0)
    # Красно-белая предупреждающая полоса-шеврон по всей ширине заднего торца ступеньки!
    chev_bar = make_box("RearStep_ChevronBar", size=(2.30, 0.008, 0.088),
                        location=(0.0, -3.900, 0.49),
                        mat_name="chevrons_rear_bar", col=col, parent=root)
    assign_planar_uv(chev_bar.data, axis="Y", flip_x=False)
    # 2 мощных кронштейна ступеньки к задней поперечине (полностью скрыты ЗА белой балкой кормы!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"RearStep_FrameStrut_{tag}", size=(0.10, 0.16, 0.34),
                 location=(sgn * S.FRAME_HALF_W_OUT, -3.72, 0.65), bevel=0.006,
                 mat_name="chassis_black", col=col, parent=root)
        make_box(f"RearStep_LowerLink_{tag}", size=(0.10, 0.14, 0.08),
                 location=(sgn * S.FRAME_HALF_W_OUT, -3.78, 0.50), bevel=0.005,
                 mat_name="chassis_black", col=col, parent=root)
        make_cylinder(f"RearStep_HingePin_{tag}", radius=0.016, depth=0.14, axis="X",
                      location=(sgn * 0.72, -3.81, 0.53), mat_name="machined_steel", col=col, parent=root)


def build_superstructure_and_pump(root):
    """Собирает модульную пожарную надстройку (Geräteaufbau), 6 боковых рольставен и задний насосный отсек."""
    col = get_or_create_collection("04_Superstructure_Shutters_Pump")

    yf, yr = S.Y_BODY_FRONT, S.Y_BODY_REAR    # +0.580 .. -3.820 (длина 4.40 м)
    ym = 0.5 * (yf + yr)                      # -1.620
    blen = yf - yr                            # 4.400

    # =========================================================================
    # 1. ПОЛУРАМА НАДСТРОЙКИ И ОСНОВНОЙ ВНУТРЕННИЙ СИЛОВОЙ КОРОБ (ВОДЯНОЙ БАК 2000 Л + КАРКАС)
    # =========================================================================
    for sgn, tag in ((-1, "L"), (1, "R")):
        # Продольные балки подрамника надстройки прямо на лонжеронах шасси (Z = 1.02..1.14)
        make_box(f"BodySubframe_Rail_{tag}", size=(0.12, blen - 0.06, 0.12),
                 location=(sgn * S.FRAME_HALF_W_OUT, ym, S.Z_FRAME_TOP + 0.055), bevel=0.006,
                 mat_name="chassis_black", col=col, parent=root)
    for idx, cy in enumerate((0.46, -0.55, -1.10, -2.42, -3.65)):
        make_box(f"BodySubframe_Outrigger_{idx+1}", size=(2.36, 0.12, 0.12),
                 location=(0.0, cy, S.Z_FRAME_TOP + 0.055), bevel=0.005,
                 mat_name="chassis_black", col=col, parent=root)

    # Центральный силовой сердечник надстройки (содержит бак воды 2000 л и перегородки отсеков,
    # НЕ пересекает задние колёса и заднюю нишу насоса!)
    # Передняя секция (Y = -1.04..+0.58)
    make_box("BodyCore_FrontTankBlock", size=(2.32, 1.62, 1.88),
             location=(0.0, -0.23, 2.08), bevel=0.010, mat_name="chassis_black", col=col, parent=root)
    make_box("BodyCore_FrontLowerBayBox", size=(2.32, 1.56, 0.64),
             location=(0.0, -0.26, 0.84), mat_name="chassis_black", col=col, parent=root)
    # Средняя верхняя секция над задней осью (Y = -2.44..-1.04, Z = 1.24..3.00 -> чистый зазор над спарками!)
    make_box("BodyCore_OverAxleUpper", size=(2.32, 1.44, 1.76),
             location=(0.0, -1.74, 2.12), bevel=0.010, mat_name="chassis_black", col=col, parent=root)
    # Задняя секция (Y = -3.38..-2.44 — заканчивается перед задней нишей насоса!)
    make_box("BodyCore_RearBlock", size=(2.32, 0.98, 1.88),
             location=(0.0, -2.91, 2.08), bevel=0.010, mat_name="chassis_black", col=col, parent=root)
    make_box("BodyCore_RearLowerBayBox", size=(2.32, 1.26, 0.64),
             location=(0.0, -3.08, 0.84), mat_name="chassis_black", col=col, parent=root)

    # =========================================================================
    # 2. ПОЖАРНО-КРАСНЫЙ (RAL 3000) ВНЕШНИЙ КАРКАС НАДСТРОЙКИ, ФРИЗ, ПЕРЕДНЯЯ И ЗАДНЯЯ СТЕНКИ
    # =========================================================================
    # Передняя красная стенка надстройки (Y = +0.58)
    make_box("Body_FrontWall", size=(2.45, 0.08, 2.50),
             location=(0.0, yf - 0.04, 1.77), bevel=0.018,
             mat_name="paint_fire_red", col=col, parent=root)
    # Верхняя крышная панель надстройки (Z = 2.94..3.02)
    make_box("Body_RoofMainDeck", size=(2.45, blen, 0.085),
             location=(0.0, ym, S.Z_BODY_TOP - 0.042), bevel=0.016,
             mat_name="paint_fire_red", col=col, parent=root)
    # Верхний задний фриз над насосом (Z = 2.66..3.02) и нижняя балка кормы (Z = 0.54..0.88)
    make_box("Body_RearUpperHeader", size=(2.45, 0.12, 0.36),
             location=(0.0, yr + 0.06, 2.84), bevel=0.016,
             mat_name="paint_fire_red", col=col, parent=root)
    make_box("Body_RearLowerValance", size=(2.45, 0.12, 0.34),
             location=(0.0, yr + 0.06, 0.71), bevel=0.014,
             mat_name="paint_pure_white", col=col, parent=root)

    for sgn, tag in ((-1, "L"), (1, "R")):
        # Верхний продольный красный фриз над всеми 3 рольставнями (Z = 2.76..3.02) + белая тонкая полоса!
        make_box(f"Body_SideUpperValance_{tag}", size=(0.10, blen, 0.26),
                 location=(sgn * 1.175, ym, 2.89), bevel=0.018,
                 mat_name="paint_fire_red", col=col, parent=root)
        make_box(f"Body_SideUpperWhitePin_{tag}", size=(0.018, blen - 0.06, 0.045),
                 location=(sgn * 1.224, ym, 2.795), bevel=0.003,
                 mat_name="reflective_white_stripe", col=col, parent=root)

        # 4 вертикальные красные стойки-разделители между 3 отсеками рольставен
        pillars = [
            ("Front",   0.520, 0.125, 2.50, 1.77),
            ("Div12",  -1.060, 0.085, 2.28, 1.72),
            ("Div23",  -2.420, 0.085, 2.28, 1.72),
            ("Rear",   -3.770, 0.110, 2.50, 1.77),
        ]
        for pname, py, pw, ph, pz in pillars:
            make_box(f"Body_SidePillar_{pname}_{tag}", size=(0.10, pw, ph),
                     location=(sgn * 1.175, py, pz), bevel=0.014,
                     mat_name="paint_fire_red", col=col, parent=root)
            # Фрагмент непрерывной белой полосы на стойках!
            make_box(f"Body_PillarWhiteAccent_{pname}_{tag}", size=(0.020, pw - 0.01, 0.135),
                     location=(sgn * 1.224, py, 1.72), bevel=0.003,
                     mat_name="reflective_white_stripe", col=col, parent=root)

        # Задние угловые красные пилоны по бокам насосного отсека (X = ±0.80..±1.225, на них шевроны!)
        make_box(f"Body_RearCornerPillar_{tag}", size=(0.43, 0.12, 1.84),
                 location=(sgn * 1.01, yr + 0.06, 1.76), bevel=0.014,
                 mat_name="paint_fire_red", col=col, parent=root)

        # ЗАДНЯЯ КОЛЁСНАЯ АРКА (чёрный кожух спарки + КРИСТАЛЬНО-БЕЛАЯ НАРУЖНАЯ ДУГА КРЫЛА + брызговик!)
        _build_curved_rear_arch(
            f"RearWheelArch_Liner_{tag}", sgn, S.Y_REAR_AXLE,
            r_in=0.608, r_out=0.625, x_in=sgn * 0.54, x_out=sgn * 1.225,
            mat_name="mudguard_plastic", col=col, parent=root
        )
        _build_curved_rear_arch(
            f"RearWheelArch_WhiteFlare_{tag}", sgn, S.Y_REAR_AXLE,
            r_in=0.622, r_out=0.692, x_in=sgn * 1.155, x_out=sgn * 1.248,
            mat_name="paint_pure_white", col=col, parent=root
        )
        # Красная панель-перемычка между белой аркой и средней рольставней (G3/G4)
        make_box(f"Body_OverWheelFiller_{tag}", size=(0.09, 1.38, 0.22),
                 location=(sgn * 1.178, S.Y_REAR_AXLE, 1.21), bevel=0.010,
                 mat_name="paint_fire_red", col=col, parent=root)
        # Задний брызговик за спаркой
        make_box(f"RearArch_Mudflap_{tag}", size=(0.64, 0.022, 0.34),
                 location=(sgn * 0.89, S.Y_REAR_AXLE - 0.62, 0.34), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=root)

        # НИЖНИЕ БЕЛЫЕ ОТКИДНЫЕ ПОРОГИ-СТУПЕНЬКИ (Klappauftritte) ПОД ГЛУБОКИМИ ОТСЕКАМИ G1/G2 И G5/G6!
        for sk_name, (sy0, sy1) in (("Front", S.BAY_FRONT_Y), ("Rear", S.BAY_REAR_Y)):
            sym = 0.5 * (sy0 + sy1)
            sw = sy1 - sy0
            make_box(f"Body_FoldStepSkirt_{sk_name}_{tag}", size=(0.11, sw + 0.04, 0.14),
                     location=(sgn * 1.185, sym, 0.54), bevel=0.012,
                     mat_name="paint_pure_white", col=col, parent=root)
            # Оранжевый боковой габаритный LED-фонарь в белом пороге
            make_box(f"SideMarker_Amber_{sk_name}_{tag}", size=(0.018, 0.095, 0.036),
                     location=(sgn * 1.240, sym, 0.54), bevel=0.004,
                     mat_name="glass_turn_amber", col=col, parent=root)

        # =====================================================================
        # 3. 3 ГОФРИРОВАННЫЕ СЕРЕБРИСТЫЕ АЛЮМИНИЕВЫЕ РОЛЬСТАВНИ НА КАЖДЫЙ БОРТ!
        # =====================================================================
        bays = [
            ("G1" if sgn < 0 else "G2", S.BAY_FRONT_Y[0], S.BAY_FRONT_Y[1], 0.60, 2.76),
            ("G3" if sgn < 0 else "G4", S.BAY_MID_Y[0],   S.BAY_MID_Y[1],   1.28, 2.76),
            ("G5" if sgn < 0 else "G6", S.BAY_REAR_Y[0],  S.BAY_REAR_Y[1],  0.60, 2.76),
        ]
        for bname, by0, by1, bz0, bz1 in bays:
            _build_side_roller_shutter(bname, sgn, by0, by1, bz0, bz1, col, root)

    # =========================================================================
    # 4. ЗАДНИЙ НАСОСНЫЙ ОТСЕК (PUMPENRAUM) + ШЕВРОНЫ + ФОНАРИ + ОТКИДНАЯ СТУПЕНЬКА!
    # =========================================================================
    _build_rear_pump_compartment(col, root)
    _build_rear_chevrons_lights_and_step(col, root)

    return col
