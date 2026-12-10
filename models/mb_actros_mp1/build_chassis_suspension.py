# -*- coding: utf-8 -*-
"""
Лестничная лонжеронная рама шасси 4x2, передняя рессорная подвеска + рулевое ГУР,
задний ведущий мост Mercedes HL6 на 4 пневмобаллонах, седельно-сцепное устройство JOST (Fifth Wheel),
рифлёная алюминиевая рабочая площадка (Catwalk), спиральные пневмошланги полуприцепа,
два алюминиевых топливных бака (600 л + 400 л), ящик АКБ 24V, 4 ресивера пневмотормозов,
глушитель с выхлопом, задние полукрылья (грязевики) и задняя противоподкатная балка
для Mercedes-Benz Actros MP1 (1996, 1843 LS 4x2).
"""

import math
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, create_mesh_object, assign_planar_uv,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
)


def _make_c_channel_rail(name, side, col, parent):
    """Строит настоящий стальной лонжерон С-профиля (швеллер 280x90x16 мм) вдоль оси Y."""
    bm = bmesh.new()
    y0, y1 = S.Y_FRAME_REAR, S.Y_FRAME_FRONT
    z0, z1 = S.Z_FRAME_BOT, S.Z_FRAME_TOP
    x_out = side * S.FRAME_HALF_W_OUT
    x_in = side * S.FRAME_HALF_W_IN
    tw = 0.016  # толщина стенки и полок
    x_web_in = x_out - side * tw

    # Профиль С-швеллера (8 вершин, полки направлены ВНУТРЬ рамы!)
    prof = [
        (x_out, z0),
        (x_in,  z0),
        (x_in,  z0 + tw),
        (x_web_in, z0 + tw),
        (x_web_in, z1 - tw),
        (x_in,  z1 - tw),
        (x_in,  z1),
        (x_out, z1),
    ]
    if side < 0:
        prof = list(reversed(prof))

    n_seg = 12
    rings = []
    for k in range(n_seg + 1):
        y = y0 + (y1 - y0) * (k / n_seg)
        rings.append([bm.verts.new((px, y, pz)) for (px, pz) in prof])
    n_p = len(prof)
    for k in range(n_seg):
        for j in range(n_p):
            j2 = (j + 1) % n_p
            bm.faces.new((rings[k][j], rings[k][j2], rings[k + 1][j2], rings[k + 1][j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return create_mesh_object(name, bm, mat_name="chassis_black", col=col, parent=parent,
                              smooth=True, edge_split_deg=32.0)


def _make_fifth_wheel(col, parent):
    """Массивное чугунное седельно-сцепное устройство JOST JSK 37C (Sattelkupplung) над задней осью."""
    yc = S.Y_FIFTH_WHEEL
    zt = S.Z_FIFTH_WHEEL

    # 1. Монтажная стальная плита поверх обоих лонжеронов рамы
    make_box("FifthWheel_MountingPlate", size=(0.94, 1.02, 0.028),
             location=(0.0, yc, S.Z_FRAME_TOP + 0.012), bevel=0.004,
             mat_name="chassis_black", col=col, parent=parent)
    # 2 боковых уголка крепления плиты к лонжеронам
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"FifthWheel_SideAngle_{tag}", size=(0.032, 0.98, 0.14),
                 location=(sgn * (S.FRAME_HALF_W_OUT + 0.012), yc, S.Z_FRAME_TOP - 0.055),
                 bevel=0.003, mat_name="chassis_black", col=col, parent=parent)
        # Литая опора-подушка седла с цапфой качания
        make_box(f"FifthWheel_Pedestal_{tag}", size=(0.11, 0.28, 0.145),
                 location=(sgn * 0.34, yc, S.Z_FRAME_TOP + 0.095), bevel=0.012,
                 mat_name="fifth_wheel_iron", col=col, parent=parent)
        make_cylinder(f"FifthWheel_PivotPin_{tag}", radius=0.034, depth=0.18, axis="X",
                      location=(sgn * 0.34, yc, zt - 0.055),
                      mat_name="forged_steel", col=col, parent=parent)

    # 2. Круглая литая чугунная плита седла Ø0.92 м с реальным V-образным вырезом под шкворень сзади!
    bm = bmesh.new()
    r_out = 0.455
    z_bot = zt - 0.055
    z_top = zt
    # Контур плиты в плоскости XY (сзади -Y: V-образный направляющий зев для шкворня!)
    pts_2d = []
    # Дуга от -152° до +152° (от заднего левого рога через перед до заднего правого рога)
    # Угол 0 = +Y (вперёд), ±90° = ±X, ±180° = -Y (назад)
    n_arc = 36
    ang_start = math.radians(-148.0)
    ang_end = math.radians(148.0)
    for k in range(n_arc + 1):
        a = ang_start + (ang_end - ang_start) * (k / n_arc)
        pts_2d.append((r_out * math.sin(a), r_out * math.cos(a)))
    # Задние «рога» и V-образная воронка к центру захвата шкворня
    pts_2d.extend([
        ( 0.255, -0.445),   # край правого рога
        ( 0.145, -0.340),   # правая направляющая
        ( 0.055, -0.050),   # правый край зев-канала
        ( 0.048,  0.035),   # замок шкворня справа
        (-0.048,  0.035),   # замок шкворня слева
        (-0.055, -0.050),   # левый край зев-канала
        (-0.145, -0.340),   # левая направляющая
        (-0.255, -0.445),   # край левого рога
    ])
    v_bot = [bm.verts.new((px, yc + py, z_bot)) for (px, py) in pts_2d]
    v_top = [bm.verts.new((px, yc + py, z_top)) for (px, py) in pts_2d]
    n_v = len(pts_2d)
    for k in range(n_v):
        k2 = (k + 1) % n_v
        bm.faces.new((v_bot[k], v_bot[k2], v_top[k2], v_top[k]))
    bm.faces.new(v_top)
    bm.faces.new(list(reversed(v_bot)))
    # Слегка наклоняем задние «рога» вниз для захода полуприцепа
    for v in bm.verts:
        if v.co.y < yc - 0.26:
            drop = ((yc - 0.26) - v.co.y) * 0.24
            v.co.z -= drop
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    create_mesh_object("FifthWheel_TopPlate_JOST", bm, mat_name="fifth_wheel_iron",
                       col=col, parent=parent, smooth=True, edge_split_deg=30.0)

    # Смазочные дуги-накладки сверху плиты (тёмная смазка седла)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"FifthWheel_GreasePad_{tag}", size=(0.18, 0.42, 0.008),
                 location=(sgn * 0.24, yc + 0.04, zt + 0.002), bevel=0.002,
                 mat_name="fifth_wheel_grease", col=col, parent=parent)

    # Запорный стальной кулак внутри зева и боковая рукоятка расцепления справа (+X)
    make_box("FifthWheel_LockJaw", size=(0.12, 0.07, 0.042),
             location=(0.0, yc + 0.045, zt - 0.032), bevel=0.005,
             mat_name="machined_steel", col=col, parent=parent)
    make_cylinder("FifthWheel_ReleaseRod", radius=0.011, depth=0.58, axis="X",
                  location=(0.30, yc + 0.08, zt - 0.045),
                  mat_name="machined_steel", col=col, parent=parent)
    make_box("FifthWheel_ReleaseHandle", size=(0.032, 0.14, 0.022),
             location=(0.59, yc + 0.08, zt - 0.045), bevel=0.004,
             mat_name="machined_steel", col=col, parent=parent)


def _make_catwalk_and_airlines(col, parent):
    """Рифлёная алюминиевая площадка (Catwalk) за кабиной, лесенка и спиральные шланги для полуприцепа."""
    # 1. Рифлёный алюминиевый настил поверх рамы между кабиной и седлом
    cw = make_box("Catwalk_AluminumDeck", size=(1.04, 1.82, 0.024),
                  location=(0.0, -0.26, S.Z_FRAME_TOP + 0.012), bevel=0.003,
                  mat_name="aluminum_catwalk", col=col, parent=parent)
    assign_planar_uv(cw.data, axis="Z")
    # Поперечные опорные уголки под площадкой
    for yp in (0.52, 0.10, -0.35, -0.82, -1.12):
        make_box(f"Catwalk_Support_{yp:+.2f}", size=(1.00, 0.045, 0.036),
                 location=(0.0, yp, S.Z_FRAME_TOP - 0.004),
                 mat_name="chassis_black", col=col, parent=parent)

    # Боковая ступенька подъёма на рабочую площадку слева (-X)
    make_box("Catwalk_StepStrut_F", size=(0.24, 0.03, 0.03),
             location=(-0.54, 0.56, 0.72), mat_name="chassis_black", col=col, parent=parent)
    make_box("Catwalk_StepStrut_R", size=(0.24, 0.03, 0.03),
             location=(-0.54, 0.24, 0.72), mat_name="chassis_black", col=col, parent=parent)
    st = make_box("Catwalk_SideStep", size=(0.18, 0.36, 0.022),
                  location=(-0.62, 0.40, 0.73), bevel=0.003,
                  mat_name="aluminum_catwalk", col=col, parent=parent)
    assign_planar_uv(st.data, axis="Z")

    # 2. Стойка для спиральных пневмошлангов и электрокабеля полуприцепа (за кабиной в Y = +0.54!)
    y_rack = 0.54
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_cylinder(f"AirLineRack_Post_{tag}", radius=0.022, depth=1.06, axis="Z",
                      location=(sgn * 0.34, y_rack, S.Z_FRAME_TOP + 0.52),
                      mat_name="chassis_black", col=col, parent=parent)
    make_cylinder("AirLineRack_TopBar", radius=0.022, depth=0.74, axis="X",
                  location=(0.0, y_rack, S.Z_FRAME_TOP + 1.04),
                  mat_name="chassis_black", col=col, parent=parent)
    make_box("AirLineRack_SocketBox", size=(0.56, 0.065, 0.09),
             location=(0.0, y_rack, S.Z_FRAME_TOP + 1.02), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)
    # Держатели «парковочных» головок ниже на стойке
    make_box("AirLineRack_DummyBar", size=(0.56, 0.045, 0.045),
             location=(0.0, y_rack - 0.02, S.Z_FRAME_TOP + 0.24), bevel=0.004,
             mat_name="chassis_black", col=col, parent=parent)

    # 3 спиральных шланга (жёлтый, красный, чёрный 24V) — реальные 3D-витые спирали, закреплённые обоими концами!
    hose_specs = [
        ("AirHose_Yellow_Control", -0.18, "air_hose_yellow", "cap_yellow"),
        ("AirHose_Red_Supply",      0.00, "air_hose_red",    "wire_red"),
        ("ElectricCable_24V_Black", 0.18, "rubber_black",    "trim_black_matte"),
    ]
    z_top_h = S.Z_FRAME_TOP + 1.02
    z_bot_h = S.Z_FRAME_TOP + 0.24
    for hname, hx, hmat, cmat in hose_specs:
        # Верхний и нижний разъёмы (Palm coupling / 24V plug)
        make_cylinder(f"{hname}_TopPlug", radius=0.020, depth=0.06, axis="Y",
                      location=(hx, y_rack - 0.035, z_top_h), mat_name=cmat, col=col, parent=parent)
        make_cylinder(f"{hname}_BotCoupling", radius=0.024, depth=0.07, axis="Y",
                      location=(hx, y_rack - 0.045, z_bot_h), mat_name=cmat, col=col, parent=parent)
        # Спиральная траектория вниз с плавным изгибом назад
        pts = [Vector((hx, y_rack - 0.04, z_top_h))]
        turns = 11
        n_steps = 88
        r_coil = 0.034
        for i in range(1, n_steps):
            t = i / n_steps
            ang = t * turns * 2.0 * math.pi
            z = z_top_h + (z_bot_h - z_top_h) * t
            y_bow = y_rack - 0.07 - 0.11 * math.sin(t * math.pi)
            pts.append(Vector((hx + r_coil * math.cos(ang), y_bow + r_coil * math.sin(ang), z)))
        pts.append(Vector((hx, y_rack - 0.05, z_bot_h)))
        make_tube_along_points(hname, pts, radius=0.009, segments=8, samples=len(pts),
                               mat_name=hmat, col=col, parent=parent)


def _make_side_equipment(col, parent):
    """2 больших алюминиевых топливных бака (600 л справа, 400 л слева), ящик АКБ 24V, 4 пневморесивера и глушитель."""
    # === ПРАВЫЙ БОРТ (+X): Огромный алюминиевый топливный бак 600 л ===
    tank_r_y = -0.32
    tank_r_len = 1.56
    make_box("FuelTank_Right_600L", size=(0.64, tank_r_len, 0.56),
             location=(0.79, tank_r_y, 0.72), bevel=0.045, bevel_segs=3,
             mat_name="aluminum_tank", col=col, parent=parent)
    # Заливная горловина с чёрной крышкой и замком
    make_cylinder("FuelTank_Right_Neck", radius=0.048, depth=0.07, axis="Z",
                  location=(0.98, tank_r_y + 0.55, 1.02), mat_name="machined_aluminum", col=col, parent=parent)
    make_cylinder("FuelTank_Right_Cap", radius=0.054, depth=0.034, axis="Z",
                  location=(0.98, tank_r_y + 0.55, 1.055), mat_name="trim_black_matte", col=col, parent=parent)
    # 3 стальных хомута + L-кронштейны к правому лонжерону рамы
    for idx, ys in enumerate((tank_r_y - 0.54, tank_r_y, tank_r_y + 0.54)):
        make_box(f"FuelTank_Right_Strap_{idx+1}", size=(0.67, 0.052, 0.59),
                 location=(0.79, ys, 0.72), bevel=0.046, bevel_segs=2,
                 mat_name="chassis_black", col=col, parent=parent)
        make_box(f"FuelTank_Right_Bracket_{idx+1}", size=(0.38, 0.08, 0.24),
                 location=(0.56, ys, 0.86), mat_name="chassis_black", col=col, parent=parent)

    # Массивный глушитель Actros с перфорированным экраном (правый борт перед баком, Y = +0.58..+0.96)
    make_box("Exhaust_MufflerBox", size=(0.56, 0.42, 0.44),
             location=(0.74, 0.76, 0.70), bevel=0.032, bevel_segs=2,
             mat_name="exhaust_steel", col=col, parent=parent)
    make_box("Exhaust_HeatShield", size=(0.59, 0.36, 0.36),
             location=(0.75, 0.76, 0.72), bevel=0.025,
             mat_name="heat_shield", col=col, parent=parent)
    make_box("Exhaust_MufflerBracket", size=(0.34, 0.14, 0.20),
             location=(0.52, 0.76, 0.84), mat_name="chassis_black", col=col, parent=parent)
    # Выпускная труба вниз-назад в сторону дороги (как на тягачах Actros MP1!)
    make_tube_along_points(
        "Exhaust_Tailpipe",
        [(0.74, 0.62, 0.54), (0.72, 0.52, 0.40), (0.58, 0.42, 0.36)],
        radius=0.052, segments=14, samples=16, mat_name="chrome", col=col, parent=parent
    )

    # === ЛЕВЫЙ БОРТ (-X): Второй алюминиевый бак 400 л + ящик с 2 АКБ 24V + 4 пневморесивера ===
    tank_l_y = -0.58
    make_box("FuelTank_Left_400L", size=(0.64, 1.04, 0.54),
             location=(-0.79, tank_l_y, 0.72), bevel=0.045, bevel_segs=3,
             mat_name="aluminum_tank", col=col, parent=parent)
    make_cylinder("FuelTank_Left_Neck", radius=0.048, depth=0.07, axis="Z",
                  location=(-0.98, tank_l_y + 0.34, 1.01), mat_name="machined_aluminum", col=col, parent=parent)
    make_cylinder("FuelTank_Left_Cap", radius=0.054, depth=0.034, axis="Z",
                  location=(-0.98, tank_l_y + 0.34, 1.045), mat_name="trim_black_matte", col=col, parent=parent)
    for idx, ys in enumerate((tank_l_y - 0.32, tank_l_y + 0.32)):
        make_box(f"FuelTank_Left_Strap_{idx+1}", size=(0.67, 0.052, 0.57),
                 location=(-0.79, ys, 0.72), bevel=0.046, bevel_segs=2,
                 mat_name="chassis_black", col=col, parent=parent)
        make_box(f"FuelTank_Left_Bracket_{idx+1}", size=(0.38, 0.08, 0.24),
                 location=(-0.56, ys, 0.86), mat_name="chassis_black", col=col, parent=parent)

    # Ящик с 2 тяжёлыми аккумуляторами 24V (левый борт, Y = +0.02..+0.56)
    make_box("BatteryTray_24V", size=(0.60, 0.56, 0.06),
             location=(-0.76, 0.29, 0.52), bevel=0.006, mat_name="chassis_black", col=col, parent=parent)
    make_box("BatteryBracket_24V", size=(0.36, 0.44, 0.30),
             location=(-0.54, 0.29, 0.74), mat_name="chassis_black", col=col, parent=parent)
    for b_idx, by in enumerate((0.16, 0.42)):
        make_box(f"Battery_12V_{b_idx+1}", size=(0.50, 0.22, 0.23),
                 location=(-0.76, by, 0.66), bevel=0.010, mat_name="trim_black_matte", col=col, parent=parent)
        make_cylinder(f"Battery_PosPole_{b_idx+1}", radius=0.014, depth=0.036, axis="Z",
                      location=(-0.92, by - 0.06, 0.79), mat_name="wire_red", col=col, parent=parent)
        make_cylinder(f"Battery_NegPole_{b_idx+1}", radius=0.014, depth=0.036, axis="Z",
                      location=(-0.92, by + 0.06, 0.79), mat_name="cap_blue", col=col, parent=parent)
    # Силовая перемычка 24V между двумя батареями + прижимная планка
    make_tube_along_points("Battery_24V_Bridge", [(-0.92, 0.22, 0.80), (-0.92, 0.29, 0.82), (-0.92, 0.36, 0.80)],
                           radius=0.010, segments=8, samples=10, mat_name="wire_red", col=col, parent=parent)
    make_box("Battery_HoldDownBar", size=(0.54, 0.06, 0.025),
             location=(-0.76, 0.29, 0.785), mat_name="chassis_black", col=col, parent=parent)

    # Блок из 4 пневморесиверов (2 внешних слева спереди у ящика АКБ + 2 внутри рамы под Catwalk!)
    # Плюс осушитель воздуха WABCO с белым фильтром-патроном!
    for idx, (rx, ry, rz, rlen) in enumerate([
        (-0.68,  0.76, 0.86, 0.34),
        (-0.68,  0.76, 0.60, 0.34),
        (-0.18, -0.58, 0.84, 0.78),
        ( 0.18, -0.58, 0.84, 0.78),
    ]):
        axis = "X" if idx < 2 else "Y"
        make_cylinder(f"AirBrake_Tank_{idx+1}", radius=0.115, depth=rlen, axis=axis,
                      location=(rx, ry, rz), bevel=0.018,
                      mat_name="air_tank_blue" if idx % 2 == 0 else "chassis_black", col=col, parent=parent)
        # Кронштейн крепления каждого ресивера к раме
        if idx < 2:
            make_box(f"AirTank_Mount_{idx+1}", size=(0.30, 0.14, 0.05),
                     location=(-0.50, ry, rz + 0.09), mat_name="chassis_black", col=col, parent=parent)
        else:
            make_box(f"AirTank_Mount_{idx+1}", size=(0.24, 0.08, 0.14),
                     location=(rx * 1.45, ry, rz + 0.06), mat_name="chassis_black", col=col, parent=parent)

    # Осушитель воздуха WABCO на левом лонжероне
    make_box("AirDryer_Base", size=(0.14, 0.14, 0.12),
             location=(-0.50, 0.62, 0.78), mat_name="cast_aluminum", col=col, parent=parent)
    make_cylinder("AirDryer_Cartridge", radius=0.062, depth=0.18, axis="Z",
                  location=(-0.50, 0.62, 0.92), bevel=0.012,
                  mat_name="paint_polar_white", col=col, parent=parent)


def _make_rear_mudguards_and_bumper(col, parent):
    """Задние чёрные пластиковые полукрылья (грязевики) над двускатными колёсами + задняя противоподкатная балка."""
    yr = S.Y_REAR_AXLE
    r_arch = S.TIRE_RADIUS + 0.085  # 0.620 м — чистый зазор 85 мм над шинами 315/80 R22.5!

    for sgn, tag in ((-1, "L"), (1, "R")):
        x_in = sgn * 0.545
        x_out = sgn * 1.245
        # Изогнутая пластиковая дуга-полукрыло (от -25° сзади до +205° спереди)
        bm = bmesh.new()
        n_seg = 28
        t_thick = 0.014
        ring_out_ext, ring_in_ext = [], []
        ring_out_int, ring_in_int = [], []
        for k in range(n_seg + 1):
            ang = math.radians(-16.0 + 212.0 * (k / n_seg))
            cy = yr + r_arch * math.cos(ang)
            cz = S.TIRE_RADIUS + r_arch * math.sin(ang)
            cy_i = yr + (r_arch - t_thick) * math.cos(ang)
            cz_i = S.TIRE_RADIUS + (r_arch - t_thick) * math.sin(ang)
            ring_out_ext.append(bm.verts.new((x_out, cy, cz)))
            ring_in_ext.append(bm.verts.new((x_in, cy, cz)))
            ring_out_int.append(bm.verts.new((x_out, cy_i, cz_i)))
            ring_in_int.append(bm.verts.new((x_in, cy_i, cz_i)))
        for k in range(n_seg):
            bm.faces.new((ring_in_ext[k], ring_out_ext[k], ring_out_ext[k + 1], ring_in_ext[k + 1]))
            bm.faces.new((ring_out_int[k], ring_in_int[k], ring_in_int[k + 1], ring_out_int[k + 1]))
            bm.faces.new((ring_out_ext[k], ring_out_int[k], ring_out_int[k + 1], ring_out_ext[k + 1]))
            bm.faces.new((ring_in_int[k], ring_in_ext[k], ring_in_ext[k + 1], ring_in_int[k + 1]))
        bm.faces.new((ring_in_ext[0], ring_in_int[0], ring_out_int[0], ring_out_ext[0]))
        bm.faces.new((ring_out_ext[-1], ring_out_int[-1], ring_in_int[-1], ring_in_ext[-1]))
        create_mesh_object(f"RearMudguard_{tag}", bm, mat_name="mudguard_plastic",
                           col=col, parent=parent, smooth=True, edge_split_deg=35.0)

        # Задний вертикальный резиновый брызговик (плотно пристыкован к задней кромке полукрыла!)
        make_box(f"RearMudflap_{tag}", size=(0.66, 0.024, 0.40),
                 location=(sgn * 0.895, yr - r_arch + 0.018, 0.25), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=parent)
        # 2 мощных трубчатых стальных кронштейна крепления полукрыльев к раме
        for dy_b, btag in ((-0.58, "R"), (0.58, "F")):
            make_cylinder(f"Mudguard_Tube_{tag}_{btag}", radius=0.022, depth=0.76, axis="X",
                          location=(sgn * 0.78, yr + dy_b, 0.78),
                          mat_name="chassis_black", col=col, parent=parent)
            make_box(f"Mudguard_Clamp_{tag}_{btag}", size=(0.08, 0.10, 0.14),
                     location=(sgn * (S.FRAME_HALF_W_OUT + 0.02), yr + dy_b, 0.80),
                     mat_name="chassis_black", col=col, parent=parent)

    # Задняя противоподкатная балка (Under-run Protection Bar) и её кронштейны
    make_box("RearUnderrun_Bar", size=(2.28, 0.085, 0.115),
             location=(0.0, S.Y_REAR_END + 0.075, 0.49), bevel=0.008,
             mat_name="chassis_black", col=col, parent=parent)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"RearUnderrun_Strut_{tag}", size=(0.08, 0.14, 0.34),
                 location=(sgn * S.FRAME_HALF_W_OUT, S.Y_FRAME_REAR + 0.04, 0.64),
                 rotation=(math.radians(-16.0), 0.0, 0.0), bevel=0.005,
                 mat_name="chassis_black", col=col, parent=parent)
        # Кронштейн заднего фонаря грузовика (соединяет лонжерон и фонарь!)
        make_box(f"RearLight_Bracket_{tag}", size=(0.62, 0.055, 0.12),
                 location=(sgn * 0.72, S.Y_FRAME_REAR - 0.01, 0.78), bevel=0.004,
                 mat_name="chassis_black", col=col, parent=parent)


def _make_front_axle_and_steering(col, parent):
    """Кованая передняя балка оси, параболические рессоры, амортизаторы, стабилизатор и рулевой механизм с ГУР."""
    yf = S.Y_FRONT_AXLE
    za = S.TIRE_RADIUS  # 0.535

    # Кованая двутавровая передняя балка оси (понижена по центру под поддоном V6!)
    beam_pts = [
        (-0.87, yf, za - 0.01),
        (-0.62, yf, za - 0.06),
        (-0.34, yf, za - 0.10),
        ( 0.00, yf, za - 0.11),
        ( 0.34, yf, za - 0.10),
        ( 0.62, yf, za - 0.06),
        ( 0.87, yf, za - 0.01),
    ]
    make_tube_along_points("FrontAxle_ForgedBeam", beam_pts, radius=0.052, segments=12, samples=22,
                           mat_name="forged_steel", col=col, parent=parent)

    # Передние 2-листовые параболические рессоры + серьги + амортизаторы
    for sgn, tag in ((-1, "L"), (1, "R")):
        xs = sgn * S.FRAME_HALF_W_OUT
        # Поворотный шкворень на конце балки
        make_cylinder(f"FrontAxle_Kingpin_{tag}", radius=0.044, depth=0.22, axis="Z",
                      location=(sgn * 0.86, yf, za), mat_name="forged_steel", col=col, parent=parent)
        # 2 параболических листа рессоры
        for l_idx, dz in enumerate((0.0, 0.026)):
            leaf_pts = [
                (xs, yf - 0.82, S.Z_FRAME_BOT - 0.06 + dz),
                (xs, yf - 0.42, za + 0.04 + dz),
                (xs, yf,        za + 0.01 + dz),
                (xs, yf + 0.42, za + 0.04 + dz),
                (xs, yf + 0.82, S.Z_FRAME_BOT - 0.06 + dz),
            ]
            make_tube_along_points(f"FrontSpring_Leaf{l_idx+1}_{tag}", leaf_pts, radius=0.020,
                                   segments=8, samples=16, mat_name="forged_steel", col=col, parent=parent)
        # Стремянки (U-bolts) + площадка на балке
        make_box(f"FrontSpring_Seat_{tag}", size=(0.14, 0.18, 0.14),
                 location=(xs, yf, za - 0.01), bevel=0.008, mat_name="chassis_black", col=col, parent=parent)
        # Передний и задний кронштейны рессоры к лонжерону рамы
        for dy_h, htag in ((-0.82, "R"), (0.82, "F")):
            make_box(f"FrontSpring_Hanger_{tag}_{htag}", size=(0.11, 0.14, 0.24),
                     location=(xs, yf + dy_h, S.Z_FRAME_BOT - 0.01), bevel=0.006,
                     mat_name="chassis_black", col=col, parent=parent)
        # Телескопический жёлтый амортизатор
        make_cylinder(f"FrontShock_Lower_{tag}", radius=0.032, depth=0.34, axis="Z",
                      location=(sgn * 0.56, yf - 0.12, za + 0.14),
                      rotation=(0.0, sgn * 0.14, 0.0), mat_name="shock_yellow", col=col, parent=parent)
        make_cylinder(f"FrontShock_Upper_{tag}", radius=0.036, depth=0.28, axis="Z",
                      location=(sgn * 0.50, yf - 0.12, S.Z_FRAME_BOT + 0.10),
                      rotation=(0.0, sgn * 0.14, 0.0), mat_name="shock_yellow", col=col, parent=parent)
        make_box(f"FrontShock_TopBracket_{tag}", size=(0.14, 0.10, 0.12),
                 location=(sgn * 0.45, yf - 0.12, S.Z_FRAME_BOT + 0.22),
                 mat_name="chassis_black", col=col, parent=parent)

    # Поперечная рулевая тяга (за балкой передней оси) + рулевой редуктор с ГУР слева и продольная тяга!
    make_cylinder("Steering_TieRod", radius=0.022, depth=1.68, axis="X",
                  location=(0.0, yf - 0.14, za - 0.04), mat_name="forged_steel", col=col, parent=parent)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Steering_KnuckleArm_{tag}", size=(0.05, 0.18, 0.05),
                 location=(sgn * 0.84, yf - 0.07, za - 0.04), mat_name="forged_steel", col=col, parent=parent)
    # Гидроусилитель руля (рулевой редуктор ZF на левом лонжероне)
    make_cylinder("Steering_Gearbox_ZF", radius=0.088, depth=0.34, axis="Z",
                  location=(-0.50, yf + 0.56, 0.82), bevel=0.010,
                  mat_name="cast_iron_block", col=col, parent=parent)
    make_box("Steering_Gearbox_Mount", size=(0.14, 0.22, 0.22),
             location=(-0.44, yf + 0.56, 0.86), mat_name="chassis_black", col=col, parent=parent)
    # Сошка и продольная рулевая тяга к левому поворотному кулаку
    make_box("Steering_PitmanArm", size=(0.045, 0.06, 0.24),
             location=(-0.60, yf + 0.54, 0.68), mat_name="forged_steel", col=col, parent=parent)
    make_tube_along_points("Steering_DragLink", [(-0.60, yf + 0.54, 0.58), (-0.72, yf + 0.25, 0.56), (-0.84, yf, za + 0.04)],
                           radius=0.020, segments=10, samples=10, mat_name="forged_steel", col=col, parent=parent)
    # Передний стабилизатор поперечной устойчивости
    make_tube_along_points(
        "Front_AntiRollBar",
        [(-0.56, yf, za + 0.04), (-0.54, yf - 0.42, 0.68), (0.54, yf - 0.42, 0.68), (0.56, yf, za + 0.04)],
        radius=0.022, segments=10, samples=16, mat_name="chassis_black", col=col, parent=parent
    )


def _make_rear_drive_axle_hl6(col, parent):
    """Массивный задний ведущий мост Mercedes HL6 с центральным редуктором и 4 пневмобаллонами!"""
    yr = S.Y_REAR_AXLE
    za = S.TIRE_RADIUS  # 0.535

    # Центральный литой корпус гипоидного редуктора Mercedes HL6
    make_cylinder("RearAxle_HL6_DiffHousing", radius=0.225, depth=0.36, axis="Y",
                  location=(0.0, yr, za), bevel=0.045, mat_name="cast_iron_block", col=col, parent=parent)
    # Задняя крышка редуктора с кольцом болтов
    make_cylinder("RearAxle_HL6_RearCover", radius=0.195, depth=0.09, axis="Y",
                  location=(0.0, yr - 0.19, za), bevel=0.028, mat_name="chassis_black", col=col, parent=parent)
    # Передний хвостовик (вход карданного вала!)
    make_cylinder("RearAxle_HL6_PinionNose", radius=0.095, depth=0.22, axis="Y",
                  location=(0.0, yr + 0.24, za + 0.04), bevel=0.015, mat_name="cast_iron_block", col=col, parent=parent)
    make_cylinder("RearAxle_HL6_InputFlange", radius=0.088, depth=0.036, axis="Y",
                  location=(0.0, yr + 0.35, za + 0.04), mat_name="forged_steel", col=col, parent=parent)

    # Мощная балка-чулок заднего моста (от левого до правого тормозного щита!)
    make_box("RearAxle_HL6_MainTube", size=(1.56, 0.165, 0.165),
             location=(0.0, yr, za), bevel=0.025, mat_name="cast_iron_block", col=col, parent=parent)
    make_cylinder("RearAxle_HL6_Spindles", radius=0.068, depth=2.16, axis="X",
                  location=(0.0, yr, za), mat_name="forged_steel", col=col, parent=parent)

    # 4 мощных пневмобаллона (по 2 на сторону: передний и задний на Z-образных полурессорах!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        xb = sgn * S.FRAME_HALF_W_OUT
        # Кованая нижняя Z-образная полурессора-рычаг от переднего кронштейна через мост к задней подушке
        arm_pts = [
            (xb, yr + 0.62, S.Z_FRAME_BOT - 0.06),
            (xb, yr + 0.34, za - 0.08),
            (xb, yr,        za - 0.10),
            (xb, yr - 0.38, za - 0.08),
        ]
        make_tube_along_points(f"RearAirSusp_TrailingArm_{tag}", arm_pts, radius=0.038,
                               segments=10, samples=14, mat_name="forged_steel", col=col, parent=parent)
        # Передний кронштейн полурессоры к лонжерону
        make_box(f"RearAirSusp_FrontHanger_{tag}", size=(0.12, 0.16, 0.26),
                 location=(xb, yr + 0.62, S.Z_FRAME_BOT - 0.02), bevel=0.008,
                 mat_name="chassis_black", col=col, parent=parent)
        # Подушка крепления к мосту
        make_box(f"RearAirSusp_AxleClamp_{tag}", size=(0.14, 0.20, 0.22),
                 location=(xb, yr, za - 0.02), bevel=0.010, mat_name="chassis_black", col=col, parent=parent)

        # 2 пневмобаллона на каждой стороне (перед мостом и за мостом, итого 4 пневмобаллона!)
        for dy_bag, btag in ((-0.38, "Rear"), (0.36, "Front")):
            make_cylinder(f"AirSpring_Piston_{tag}_{btag}", radius=0.105, depth=0.12, axis="Z",
                          location=(xb, yr + dy_bag, za - 0.02), mat_name="chassis_black", col=col, parent=parent)
            make_cylinder(f"AirSpring_Bellow_{tag}_{btag}", radius=0.142, depth=0.22, axis="Z",
                          location=(xb, yr + dy_bag, za + 0.14), bevel=0.035,
                          mat_name="rubber_black", col=col, parent=parent)
            make_cylinder(f"AirSpring_TopCap_{tag}_{btag}", radius=0.132, depth=0.06, axis="Z",
                          location=(xb, yr + dy_bag, S.Z_FRAME_BOT + 0.02),
                          mat_name="chassis_black", col=col, parent=parent)

        # Задние жёлтые амортизаторы
        make_cylinder(f"RearShock_{tag}", radius=0.036, depth=0.44, axis="Z",
                      location=(sgn * 0.56, yr - 0.14, za + 0.18),
                      rotation=(0.0, sgn * 0.18, 0.0), mat_name="shock_yellow", col=col, parent=parent)
        make_box(f"RearShock_Bracket_{tag}", size=(0.16, 0.10, 0.12),
                 location=(sgn * 0.46, yr - 0.14, S.Z_FRAME_BOT + 0.08),
                 mat_name="chassis_black", col=col, parent=parent)

    # Верхняя V-образная реактивная тяга (V-Stay) от верха редуктора HL6 к лонжеронам рамы!
    make_box("RearAxle_VStay_Apex", size=(0.16, 0.14, 0.10),
             location=(0.0, yr + 0.02, za + 0.24), bevel=0.010, mat_name="forged_steel", col=col, parent=parent)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_tube_along_points(
            f"RearAxle_VStay_Arm_{tag}",
            [(0.0, yr + 0.02, za + 0.25), (sgn * S.FRAME_HALF_W_IN, yr + 0.56, S.Z_FRAME_BOT + 0.12)],
            radius=0.026, segments=10, samples=8, mat_name="forged_steel", col=col, parent=parent
        )

    # Задний стабилизатор поперечной устойчивости
    make_tube_along_points(
        "Rear_AntiRollBar",
        [(-0.46, yr, za - 0.06), (-0.48, yr - 0.54, za + 0.18), (0.48, yr - 0.54, za + 0.18), (0.46, yr, za - 0.06)],
        radius=0.024, segments=10, samples=16, mat_name="chassis_black", col=col, parent=parent
    )


def build_chassis_and_suspension(root):
    """Собирает всё шасси 4x2 седельного тягача Mercedes-Benz Actros MP1 (1996, 1843 LS)."""
    col = get_or_create_collection("02_Chassis_Frame_Suspension")

    # 1. Два мощных лонжерона С-профиля
    _make_c_channel_rail("Frame_MainRail_L", -1, col, root)
    _make_c_channel_rail("Frame_MainRail_R",  1, col, root)

    # 2. 6 силовых поперечин лестничной рамы + передние опоры шарниров кабины и задние стойки-замки кабины
    crossmembers = [
        ("Crossmember_1_FrontBumper",  2.80, 0.16, 0.24, 0.88),
        ("Crossmember_2_Radiator",     2.42, 0.14, 0.18, 0.84),
        ("Crossmember_3_CabRear_Gbx",  0.74, 0.16, 0.20, 0.88),
        ("Crossmember_4_CenterTube",  -0.36, 0.14, 0.16, 0.88),
        ("Crossmember_5_FifthWheel",  -1.42, 0.16, 0.20, 0.88),
        ("Crossmember_6_RearEnd",     -2.84, 0.14, 0.24, 0.88),
    ]
    for cname, cy, clen, ch, cz in crossmembers:
        make_box(cname, size=(S.FRAME_HALF_W_OUT * 2.0 - 0.02, clen, ch),
                 location=(0.0, cy, cz), bevel=0.008, mat_name="chassis_black", col=col, parent=root)

    # Передние силовые кронштейны шарниров откидывания кабины (аккуратно спрятаны за решёткой!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"CabTilt_FrameBracket_{tag}", size=(0.10, 0.16, 0.28),
                 location=(sgn * S.FRAME_HALF_W_OUT, S.PIVOT_CAB_TILT[1] - 0.08, 1.09),
                 bevel=0.008, mat_name="chassis_black", col=col, parent=root)
        make_cylinder(f"CabTilt_HingePin_{tag}", radius=0.028, depth=0.16, axis="X",
                      location=(sgn * S.FRAME_HALF_W_OUT, S.PIVOT_CAB_TILT[1] - 0.08, S.PIVOT_CAB_TILT[2]),
                      mat_name="forged_steel", col=col, parent=root)
        # Задние пружинные стойки-замки подвески кабины на поперечине #3
        make_cylinder(f"CabRear_LockTower_{tag}", radius=0.048, depth=0.24, axis="Z",
                      location=(sgn * S.FRAME_HALF_W_OUT, 0.74, S.Z_FRAME_TOP + 0.11),
                      mat_name="chassis_black", col=col, parent=root)

    # 3. Седельно-сцепное устройство JOST Fifth Wheel
    _make_fifth_wheel(col, root)

    # 4. Алюминиевый Catwalk + спиральные пневмошланги и электрокабель
    _make_catwalk_and_airlines(col, root)

    # 5. Навесное оборудование по бокам рамы (600л + 400л баки, АКБ 24V, 4 ресивера, глушитель)
    _make_side_equipment(col, root)

    # 6. Задние полукрылья (грязевики) + противоподкатная балка
    _make_rear_mudguards_and_bumper(col, root)

    # 7. Передняя балка на параболических рессорах + ГУР и задний ведущий мост HL6 на 4 пневмобаллонах
    _make_front_axle_and_steering(col, root)
    _make_rear_drive_axle_hl6(col, root)

    return col
