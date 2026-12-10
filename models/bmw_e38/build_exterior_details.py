# -*- coding: utf-8 -*-
"""
Культовые детали экстерьера BMW 7 Series E38 (1998 Facelift) · 740i:
1. Широкие двойные «ноздри» BMW с толстой хромированной окантовкой и 12 вертикальными
   хромированно-чёрными рёбрами в каждой ноздре (отличительная черта V8 740i!);
2. Знаменитые ступенчатые фары BMW E38 Facelift (09/1998): волнистый выступ-ступенька внизу,
   двойные круглые ксеноновые прожекторы + хрустальный прозрачный угловой поворотник;
3. Широкие хрустальные L-образные задние фонари E38 Facelift (рубиновый низ с оптическими рёбрами +
   хрустально-белый верхний поворотник и секция ЗХ);
4. Чистые проёмы лобового и заднего стёкол БЕЗ СТЁКОЛ (резиновые окантовки, 3-й стоп-сигнал,
   жабо, дворники, короткая телефонная антенна на крыше и световой короб 'Driving School');
5. Передний мюнхенский госномер M E3 898 (TÜV 00) в рамке DriveSim.org.
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object, build_grid_bmesh,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    assign_planar_uv,
)
from build_body import _make_conformal_decal


def _build_bmw_twin_kidneys(col, parent):
    """
    Культовые широкие двойные «ноздри» BMW 7 Series E38 (740i V8):
    - Две отдельные широкие скруглённые хромовые рамки (|X| = 0.025 .. 0.314, Z = 0.576 .. 0.718);
    - По 12 вертикальных рёбер в каждой ноздре (глубокий чёрный корпус + блестящий хром по переднему канту!);
    - Глубокий чёрный воздуховод радиатора позади ноздрей (0 просветов!).
    """
    objs = []
    z_bot, z_top = 0.578, 0.716
    x_in_b, x_out_b = 0.030, 0.304
    x_in_t, x_out_t = 0.026, 0.314
    r_c = 0.024

    for side, tag in [(-1, "L"), (1, "R")]:
        # 1. Чёрный воздуховод-подложка внутри каждой ноздри
        g_bk = []
        for z, xi, xo in [(z_bot + 0.004, x_in_b + 0.002, x_out_b - 0.002),
                          (z_top - 0.004, x_in_t + 0.002, x_out_t - 0.002)]:
            row = []
            for ix in range(10):
                u = ix / 9.0
                ax = xi * (1.0 - u) + xo * u
                row.append(Vector((side * ax, BS.eval_front_face_y(ax, z) - 0.044, z)))
            g_bk.append(row)
        if side < 0:
            g_bk = [list(reversed(r)) for r in g_bk]
        objs.append(create_mesh_object(f"Kidney_Backing_{tag}", build_grid_bmesh(g_bk),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        # 2. Выразительный замкнутый хромированный ободок каждой ноздри (суперэллипс-трапеция!)
        pts_k = []
        n_loop = 44
        cx_k = 0.5 * (x_in_t + x_out_t)
        cz_k = 0.5 * (z_bot + z_top)
        rx_k = 0.5 * (x_out_t - x_in_t)
        rz_k = 0.5 * (z_top - z_bot)
        for k in range(n_loop):
            a = 2.0 * math.pi * k / n_loop
            ca, sa = math.cos(a), math.sin(a)
            # Скруглённая трапеция ноздри E38 (слегка шире сверху, округлые нижние углы!)
            ux = math.copysign(abs(ca) ** 0.52, ca)
            uz = math.copysign(abs(sa) ** 0.52, sa)
            taper = 1.0 - 0.05 * max(0.0, -uz)
            ax = cx_k + ux * rx_k * taper
            zz = cz_k + uz * rz_k
            yy = BS.eval_front_face_y(ax, zz) + 0.009
            pts_k.append(Vector((side * ax, yy, zz)))
        objs.append(make_tube_along_points(f"Kidney_ChromeFrame_{tag}", pts_k, radius=0.0115,
                                           segments=12, samples=n_loop, closed=True,
                                           mat_name="chrome", col=col, parent=parent))

        # 3. Ровно 12 вертикальных рёбер в каждой ноздре (чёрная глубина + хромированная передняя кромка 740i V8!)
        n_slats = 12
        for isl in range(n_slats):
            frac = (isl + 0.7) / (n_slats + 0.4)
            ax = (x_in_t + 0.014) * (1.0 - frac) + (x_out_t - 0.014) * frac
            # Высота ребра с учётом скругления крайних рёбер
            edge_d = min(frac, 1.0 - frac)
            z0_s = z_bot + (0.012 if edge_d < 0.12 else 0.005)
            z1_s = z_top - (0.012 if edge_d < 0.12 else 0.005)
            # Глубокая чёрная лопасть ребра
            g_sl = []
            for dx_s, dy_s in [(-0.0022, -0.042), (-0.0022, 0.002), (0.0022, 0.002), (0.0022, -0.042)]:
                row = []
                for iz in range(5):
                    zz = z0_s + (z1_s - z0_s) * iz / 4.0
                    row.append(Vector((side * ax + dx_s, BS.eval_front_face_y(ax, zz) + dy_s, zz)))
                g_sl.append(row)
            objs.append(create_mesh_object(f"Kidney_SlatBlack_{tag}_{isl+1}", build_grid_bmesh(g_sl, closed_u=True),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
            # Блестящая хромовая передняя кромка каждого ребра (фишка V8 740i / V12 750i!)
            sl_pts = [Vector((side * ax, BS.eval_front_face_y(ax, z0_s + (z1_s - z0_s) * iz / 4.0) + 0.004,
                              z0_s + (z1_s - z0_s) * iz / 4.0)) for iz in range(5)]
            objs.append(make_tube_along_points(f"Kidney_SlatChrome_{tag}_{isl+1}", sl_pts, radius=0.0026,
                                               segments=6, samples=6, mat_name="chrome", col=col, parent=parent))

    # Передний мюнхенский госномер M E3 898 в рамке DriveSim.org
    y_fp = BS.eval_front_face_y(0.0, 0.452) + 0.014
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, 0.452),
                         col=col, parent=parent, size=0.02)
    objs.append(make_box("Front_License_Plate_Backing", size=(0.532, 0.018, 0.132),
                         location=(0.0, -0.009, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimTop", size=(0.534, 0.009, 0.008),
                         location=(0.0, 0.002, 0.059), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimL", size=(0.008, 0.009, 0.132),
                         location=(-0.264, 0.002, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimR", size=(0.008, 0.009, 0.132),
                         location=( 0.264, 0.002, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimBot", size=(0.534, 0.009, 0.019),
                         location=(0.0, 0.002, -0.064), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    g_fh = [
        [Vector(( 0.255, 0.0068, -0.0725)), Vector((-0.255, 0.0068, -0.0725))],
        [Vector(( 0.255, 0.0068, -0.0555)), Vector((-0.255, 0.0068, -0.0555))],
    ]
    objs.append(_make_conformal_decal("Front_PlateHolder_Text", g_fh, [0.0, 1.0], [0.0, 1.0],
                                      "plate_holder_drivesim", col=col, parent=fpl_piv, flip_normal=False))
    fp_obj = make_box("Front_License_Plate", size=(0.520, 0.004, 0.112),
                      location=(0.0, 0.0025, 0.0), bevel=0.001,
                      mat_name="license_plate", col=col, parent=fpl_piv)
    assign_planar_uv(fp_obj.data, axis="Y", flip_x=True, flip_y=False)
    objs.append(fp_obj)
    for x_sc, stag in [(-0.205, "L"), (0.205, "R")]:
        objs.append(make_cylinder(f"Front_License_Plate_Bolt_{stag}", radius=0.0032, depth=0.003,
                                  segments=12, axis="Y", location=(x_sc, 0.0052, 0.0),
                                  mat_name="chrome", col=col, parent=fpl_piv))

    return objs


def _build_headlights_e38_facelift(col, parent):
    """
    ЗНАМЕНИТЫЕ СТУПЕНЧАТЫЕ ФАРЫ BMW 7 SERIES E38 FACELIFT (09/1998):
    - Нижняя кромка точно повторяет BS.eval_headlight_bot_z(x): два округлых выступа-волны
      под круглыми прожекторами и резкая ступенька вверх под угловым прозрачным поворотником!
    - Внутри: двойные круглые рефлекторы/ксеноновые прожекторы (внутренний H7 дальний +
      наружный ксеноновый прожектор с голубоватой стеклянной линзой и хромовыми кольцами)
      + прозрачный угловой поворотник с янтарной лампой PY21W!
    - Полностью замкнутый герметичный чёрный корпус фары сзади с резиновыми пыльниками!
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        # 1. Стекло основной фары (от ноздрей |X|=0.340 до поворотника |X|=0.678) + угловой прозрачный поворотник (0.678 .. крыло!)
        n_z, n_x = 10, 22
        g_main = []
        g_turn = []

        for iz in range(n_z):
            tz = iz / (n_z - 1)
            row_m = []
            for ix in range(28):
                tx = ix / 27.0
                x_in = 0.342 + 0.008 * tz
                ax = x_in * (1.0 - tx) + 0.678 * tx
                z_bot = BS.eval_headlight_bot_z(ax)
                z_top = BS.eval_headlight_top_z(ax)
                z = z_bot * (1.0 - tz) + z_top * tz
                y = BS.eval_front_face_y(ax, z) + 0.005
                row_m.append(Vector((side * ax, y, z)))
            g_main.append(row_m)

            # Отдельный прозрачный хрустальный угловой поворотник E38 (заворачивает точно в вырез переднего крыла!)
            y_cut = 2.012 + (2.048 - 2.012) * (tz ** 1.15)
            z_out_bot = BS.eval_headlight_bot_z(0.750)
            z_out_top = BS.eval_z_belt(y_cut) - 0.003
            z_out = z_out_bot * (1.0 - tz) + z_out_top * tz
            x_out_lim = BS.eval_body_side_x(y_cut, z_out, include_wheel_flare=False) - 0.001
            row_t = []
            for ix in range(9):
                u = ix / 8.0
                if u <= 0.55:
                    u1 = u / 0.55
                    x_cor = min(0.748, x_out_lim - 0.022)
                    ax = 0.680 * (1.0 - u1) + x_cor * u1
                    z = BS.eval_headlight_bot_z(ax) * (1.0 - tz) + BS.eval_headlight_top_z(ax) * tz
                    y = BS.eval_front_face_y(ax, z) + 0.005
                else:
                    u2 = (u - 0.55) / 0.45
                    x_cor = min(0.748, x_out_lim - 0.022)
                    z_c = BS.eval_headlight_bot_z(x_cor) * (1.0 - tz) + BS.eval_headlight_top_z(x_cor) * tz
                    y_c = BS.eval_front_face_y(x_cor, z_c) + 0.005
                    ax = x_cor * (1.0 - u2) + x_out_lim * u2
                    z = z_c * (1.0 - u2) + z_out * u2
                    y = y_c * (1.0 - u2) + min(y_cut, y_c - 0.006) * u2
                row_t.append(Vector((side * ax, y, z)))
            g_turn.append(row_t)

        if side < 0:
            g_main_o = [list(reversed(r)) for r in g_main]
            g_turn_o = [list(reversed(r)) for r in g_turn]
        else:
            g_main_o, g_turn_o = g_main, g_turn

        objs.append(create_mesh_object(f"Headlight_MainLens_{tag}", build_grid_bmesh(g_main_o),
                                       mat_name="glass_headlight", col=col, parent=parent, smooth=True))
        objs.append(create_mesh_object(f"Headlight_ClearCornerTurn_{tag}", build_grid_bmesh(g_turn_o),
                                       mat_name="glass_turn_clear", col=col, parent=parent, smooth=True))

        # Единый периметр всей фары (основная + поворотник) для уплотнителя и герметичного корпуса!
        g_full = [g_main[iz] + g_turn[iz][1:] for iz in range(n_z)]
        seal_pts = (
            [Vector((p.x, p.y - 0.0025, p.z)) for p in g_full[0]]
            + [Vector((g_full[iz][-1].x, g_full[iz][-1].y - 0.0025, g_full[iz][-1].z)) for iz in range(1, n_z)]
            + [Vector((p.x, p.y - 0.0025, p.z)) for p in reversed(g_full[-1][:-1])]
            + [Vector((g_full[iz][0].x, g_full[iz][0].y - 0.0025, g_full[iz][0].z)) for iz in range(n_z - 2, 0, -1)]
        )
        objs.append(make_tube_along_points(f"Headlight_Perimeter_Seal_{tag}", seal_pts,
                                           radius=0.0028, segments=8, samples=len(seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Замкнутый герметичный чёрный корпус фары (уходит на 14 см внутрь под крыло/капот!)
        g_back = []
        cx_h, cz_h = side * 0.565, 0.655
        for dep, shrink in [(0.008, 0.985), (0.048, 0.94), (0.145, 0.84)]:
            g_back.append([Vector((cx_h + (p.x - cx_h) * shrink, p.y - dep, cz_h + (p.z - cz_h) * shrink - 0.002))
                           for p in seal_pts])
        c_rear = Vector((cx_h, BS.eval_front_face_y(0.565, 0.655) - 0.155, cz_h))
        g_back.append([c_rear for _ in seal_pts])
        objs.append(create_mesh_object(f"Headlight_Housing_Shell_{tag}",
                                       build_grid_bmesh(g_back, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Пыльники доступа к лампам на задней стенке фары
        yc_rear = BS.eval_front_face_y(0.565, 0.655) - 0.152
        for dx_cap, cname in [(-0.085, "HighBeam"), (0.065, "Xenon")]:
            objs.append(make_cylinder(f"Headlight_DustCap_{cname}_{tag}", radius=0.034, depth=0.026,
                                      segments=20, axis="Y",
                                      location=(cx_h + side * dx_cap, yc_rear + 0.002, 0.655),
                                      mat_name="rubber_black", col=col, parent=parent))

        # Тёмно-хромированная внутренняя маска BMW E38 строго ПОЗАДИ обеих круглых чашек фар (y - 0.066, одинаковые нормали L/R!)
        g_mask = []
        for iz in range(n_z):
            row_m = []
            for ix in range(len(g_main[0])):
                p = g_main[iz][ix]
                pz = p.z + (0.005 if iz == 0 else (-0.005 if iz == n_z - 1 else 0.0))
                row_m.append(Vector((p.x, p.y - 0.066, pz)))
            g_mask.append(row_m)
        g_mask_o = [list(reversed(r)) for r in g_mask] if side < 0 else g_mask
        objs.append(create_mesh_object(f"Headlight_DarkBezel_{tag}", build_grid_bmesh(g_mask_o),
                                       mat_name="headlight_dark_chrome", col=col, parent=parent, smooth=True))

        # 2. ДВОЙНЫЕ КРУГЛЫЕ ЛАМПЫ BMW E38 FACELIFT (внутренний дальний H7 + наружный КСЕНОН прожектор!)
        # 2a. Внутренняя круглая фара (дальний свет — параболический хром + двойное кольцо + колпачок H7)
        x_hi, z_hi = side * 0.452, 0.646
        y_hi = BS.eval_front_face_y(abs(x_hi), z_hi) - 0.026
        g_par = []
        for ir in range(7):
            tr = ir / 6.0
            rr = 0.010 + 0.044 * tr
            dy = -0.034 * (1.0 - tr ** 1.8)
            g_par.append([
                Vector((x_hi + rr * math.cos(2 * math.pi * k / 28),
                        y_hi + dy,
                        z_hi + rr * math.sin(2 * math.pi * k / 28)))
                for k in range(28)
            ])
        objs.append(create_mesh_object(f"Headlight_InnerHighBeam_Bowl_{tag}", build_grid_bmesh(g_par, closed_v=True),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))
        objs.append(make_hollow_cylinder(f"Headlight_InnerHighBeam_Ring_{tag}", r_outer=0.058, r_inner=0.049,
                                         depth=0.022, segments=32, axis="Y",
                                         location=(x_hi, y_hi + 0.003, z_hi),
                                         rotation=(0.0, 0.0, -side * 0.14), mat_name="chrome",
                                         col=col, parent=parent))
        objs.append(make_cylinder(f"Headlight_InnerHighBeam_BulbCap_{tag}", radius=0.012, depth=0.036,
                                  segments=16, axis="Y", location=(x_hi, y_hi - 0.014, z_hi),
                                  mat_name="chrome", col=col, parent=parent))

        # 2b. Наружная круглая фара (КСЕНОНОВЫЙ ПРОЖЕКТОР E38 с хромовым ободком и голубой стеклянной линзой!)
        x_lo, z_lo = side * 0.588, 0.648
        y_lo = BS.eval_front_face_y(abs(x_lo), z_lo) - 0.026
        objs.append(make_hollow_cylinder(f"Headlight_Xenon_OuterRing_{tag}", r_outer=0.060, r_inner=0.049,
                                         depth=0.026, segments=36, axis="Y",
                                         location=(x_lo, y_lo + 0.002, z_lo),
                                         rotation=(0.0, 0.0, -side * 0.18), mat_name="chrome",
                                         col=col, parent=parent))
        objs.append(make_hollow_cylinder(f"Headlight_Xenon_Shroud_{tag}", r_outer=0.050, r_inner=0.034,
                                         depth=0.032, segments=32, axis="Y",
                                         location=(x_lo, y_lo - 0.006, z_lo),
                                         rotation=(0.0, 0.0, -side * 0.18), mat_name="mirror_chrome",
                                         col=col, parent=parent))
        bm_pr = bmesh.new()
        bmesh.ops.create_uvsphere(bm_pr, u_segments=24, v_segments=14, radius=0.034)
        bmesh.ops.scale(bm_pr, vec=(1.0, 0.58, 1.0), verts=bm_pr.verts)
        objs.append(create_mesh_object(f"Headlight_Xenon_Lens_{tag}", bm_pr,
                                       mat_name="projector_lens", col=col, parent=parent,
                                       smooth=True, location=(x_lo, y_lo + 0.009, z_lo)))

        # 2c. Прозрачный угловой поворотник (отражатель + янтарная лампа PY21W внутри прозрачного рассеивателя!)
        x_tu, z_tu = side * 0.728, 0.668
        y_tu = BS.eval_front_face_y(abs(x_tu), z_tu) - 0.026
        objs.append(make_cylinder(f"Headlight_CornerTurn_Reflector_{tag}", radius=0.036, depth=0.018,
                                  segments=24, axis="Y", location=(x_tu, y_tu - 0.012, z_tu),
                                  rotation=(0.0, 0.0, -side * 0.36), mat_name="mirror_chrome",
                                  col=col, parent=parent))
        bm_tb = bmesh.new()
        bmesh.ops.create_uvsphere(bm_tb, u_segments=20, v_segments=12, radius=0.018)
        objs.append(create_mesh_object(f"Headlight_CornerTurn_AmberBulb_{tag}", bm_tb,
                                       mat_name="amber_bulb", col=col, parent=parent,
                                       smooth=True, location=(x_tu, y_tu - 0.004, z_tu)))

    return objs


def _build_taillights_e38_facelift(col, parent):
    """
    ХРУСТАЛЬНЫЕ L-ОБРАЗНЫЕ ЗАДНИЕ ФОНАРИ BMW E38 FACELIFT (09/1998, наружные секции на задних крыльях):
    - Рубиново-красный низ (Z = 0.650 .. 0.768) с горизонтальными оптическими рёбрами и 2 световыми камерами;
    - Хрустально-белый верх (Z = 0.768 .. 0.856) — прозрачный поворотник с янтарной лампой + прозрачная секция!
    - Сопрягаются заподлицо с внутренними секциями на крышке багажника (образуя единую широкую L-оптику E38!).
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        y_side_cut = -2.416
        z_bot_tl, z_mid_tl, z_top_tl = 0.648, 0.768, 0.858

        def _tl_surface_pt(tx, z, dy_off=0.0):
            x_in = BS.eval_taillight_e38_in_x(z)
            z_belt_cut = BS.eval_z_belt(y_side_cut)
            x_side = BS.eval_body_side_x(y_side_cut, min(z, z_belt_cut), include_wheel_flare=False) - 0.001
            x_corner = max(x_in + 0.04, x_side - 0.036)
            if tx <= 0.70:
                u = tx / 0.70
                ax = x_in * (1.0 - u) + x_corner * u
                y = BS.eval_rear_face_y(ax, z) - 0.005 + dy_off
            else:
                u = (tx - 0.70) / 0.30
                y_c = BS.eval_rear_face_y(x_corner, z) - 0.005 + dy_off
                ax = x_corner * (1.0 - u) + x_side * u
                y = y_c * (1.0 - u ** 1.15) + (y_side_cut + dy_off * 0.3) * (u ** 1.15)
            return Vector((side * ax, y, z))

        sections = [
            ("LowerRuby",  z_bot_tl, z_mid_tl, "taillight_red"),
            ("UpperClear", z_mid_tl, z_top_tl, "taillight_clear"),
        ]
        top_edge_pts, bot_edge_pts, in_edge_pts, side_edge_pts = [], [], [], []
        for s_tag, z0, z1, mat in sections:
            g_tl = []
            for iz in range(7):
                tz = iz / 6.0
                z = z0 * (1.0 - tz) + z1 * tz
                row = [_tl_surface_pt(ix / 13.0, z, dy_off=0.0) for ix in range(14)]
                g_tl.append(row)
                if s_tag == "UpperClear" and iz == 6:
                    top_edge_pts = row
                if s_tag == "LowerRuby" and iz == 0:
                    bot_edge_pts = row
                in_edge_pts.append(row[0])
                side_edge_pts.append(row[-1])
            if side < 0:
                g_tl_o = [list(reversed(r)) for r in g_tl]
            else:
                g_tl_o = g_tl
            objs.append(create_mesh_object(f"Taillight_{s_tag}_{tag}", build_grid_bmesh(g_tl_o),
                                           mat_name=mat, col=col, parent=parent, smooth=True))

        def _tl_back_pt(p, tx_frac):
            dy_in = 0.056 * (1.0 - 0.55 * (tx_frac ** 1.5))
            return Vector((p.x, p.y + dy_in, p.z))

        # Замкнутый корпус + периметральный уплотнитель (единообразный обход нормалей на L и R!)
        if top_edge_pts:
            n_te = len(top_edge_pts)
            g_top_blk = [top_edge_pts, [_tl_back_pt(p, i / (n_te - 1)) for i, p in enumerate(top_edge_pts)]]
            if side < 0:
                g_top_blk = [list(reversed(r)) for r in g_top_blk]
            objs.append(create_mesh_object(f"Taillight_TopCap_{tag}", build_grid_bmesh(g_top_blk),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        if bot_edge_pts:
            n_be = len(bot_edge_pts)
            g_bot = [bot_edge_pts, [_tl_back_pt(p, i / (n_be - 1)) for i, p in enumerate(bot_edge_pts)]]
            if side < 0:
                g_bot = [list(reversed(r)) for r in g_bot]
            objs.append(create_mesh_object(f"Taillight_BotCap_{tag}", build_grid_bmesh(g_bot),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        g_iw = [in_edge_pts, [_tl_back_pt(p, 0.0) for p in in_edge_pts]]
        if side < 0:
            g_iw = [list(reversed(r)) for r in g_iw]
        objs.append(create_mesh_object(f"Taillight_InnerWall_{tag}", build_grid_bmesh(g_iw),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

        seal_loop = (
            [Vector((p.x, p.y + 0.002, p.z)) for p in bot_edge_pts]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in side_edge_pts[1:]]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in reversed(top_edge_pts[:-1])]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in reversed(in_edge_pts[1:-1])]
        )
        objs.append(make_tube_along_points(f"Taillight_Perimeter_Seal_{tag}", seal_loop,
                                           radius=0.0036, segments=8, samples=len(seal_loop),
                                           closed=True, mat_name="rubber_black", col=col, parent=parent))

        # Внутренняя рубиновая камера с горизонтальными хрустальными рёбрами + верхняя хрустальная камера поворотника!
        # Обход нормалей строго симметричен для L (side < 0) и R (side > 0)!
        g_red_bk = [[_tl_surface_pt(0.03 + 0.90 * ix / 11.0, z_bot_tl + 0.006 + (z_mid_tl - z_bot_tl - 0.010) * iz / 6.0, dy_off=0.026)
                     for ix in range(12)] for iz in range(7)]
        if side < 0:
            g_red_bk = [list(reversed(r)) for r in g_red_bk]
        objs.append(create_mesh_object(f"Taillight_RubyReflector_{tag}", build_grid_bmesh(g_red_bk),
                                       mat_name="taillight_reflector_red", col=col, parent=parent, smooth=True))
        g_clr_bk = [[_tl_surface_pt(0.03 + 0.90 * ix / 11.0, z_mid_tl + 0.004 + (z_top_tl - z_mid_tl - 0.008) * iz / 4.0, dy_off=0.026)
                     for ix in range(12)] for iz in range(5)]
        if side < 0:
            g_clr_bk = [list(reversed(r)) for r in g_clr_bk]
        objs.append(create_mesh_object(f"Taillight_ClearReflector_{tag}", build_grid_bmesh(g_clr_bk),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))

        # Внутренняя хромовая горизонтальная перегородка между рубиновым низом и хрустальным верхом + 4 оптических ребра!
        for z_sh, s_nm in [(z_mid_tl, "Divider"), (0.680, "Rib1"), (0.710, "Rib2"), (0.740, "Rib3"), (0.812, "Rib4")]:
            g_sh = [
                [_tl_surface_pt(0.02 + 0.94 * ix / 11.0, z_sh, dy_off=0.008) for ix in range(12)],
                [_tl_surface_pt(0.02 + 0.94 * ix / 11.0, z_sh, dy_off=0.028) for ix in range(12)],
            ]
            if side < 0:
                g_sh = [list(reversed(r)) for r in g_sh]
            objs.append(create_mesh_object(f"Taillight_OpticShelf_{s_nm}_{tag}", build_grid_bmesh(g_sh),
                                           mat_name="mirror_chrome" if s_nm == "Divider" else "taillight_reflector_red",
                                           col=col, parent=parent, smooth=False))

        # Янтарная лампа поворотника внутри верхнего хрустального блока + 2 красные лампы стоп/габарит внизу!
        ang_tl = side * 0.22
        xm_t = side * 0.725
        ym_t = BS.eval_rear_face_y(abs(xm_t), 0.812) + 0.015
        objs.append(make_cylinder(f"Taillight_TurnBulb_{tag}", radius=0.014, depth=0.018,
                                  segments=18, axis="Y", location=(xm_t, ym_t, 0.812),
                                  rotation=(0.0, 0.0, ang_tl), mat_name="amber_bulb",
                                  col=col, parent=parent))
        for ax_b, btag in [(0.640, "BrakeIn"), (0.755, "BrakeOut")]:
            yb = BS.eval_rear_face_y(ax_b, 0.708) + 0.015
            objs.append(make_cylinder(f"Taillight_{btag}_Bulb_{tag}", radius=0.014, depth=0.018,
                                      segments=18, axis="Y", location=(side * ax_b, yb, 0.708),
                                      rotation=(0.0, 0.0, ang_tl), mat_name="chrome",
                                      col=col, parent=parent))

        # Задняя герметичная стенка корпуса
        g_bh = [[_tl_back_pt(_tl_surface_pt(ix / 9.0, z_bot_tl + (z_top_tl - z_bot_tl) * iz / 10.0), ix / 9.0)
                 for ix in range(10)] for iz in range(11)]
        if side < 0:
            g_bh = [list(reversed(r)) for r in g_bh]
        objs.append(create_mesh_object(f"Taillight_Housing_{tag}", build_grid_bmesh(g_bh),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    return objs


def _build_windshields_wipers_antenna_roofsign(col, parent):
    """
    Полностью БЕЗ СТЁКОЛ (чистые проёмы с уплотнителями), жабо, дворники,
    короткая задняя антенна BMW E38 и световой короб 'Driving School' между люком и антенной!
    """
    objs = []

    # 1. Резиновый уплотнитель проёма лобового стекла (Y = 0.855 .. 0.145)
    ws_ring = []
    for k in range(10):
        x = -0.785 + 1.570 * k / 9.0
        ws_ring.append(Vector((x, 0.855, BS.eval_roof_z(x, 0.855) - 0.008)))
    for k in range(1, 14):
        y = 0.855 + (0.145 - 0.855) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_ring.append(Vector((xr - 0.048, y, zr - 0.010)))
    for k in range(1, 10):
        x = 0.606 - 1.212 * k / 9.0
        ws_ring.append(Vector((x, 0.145, BS.eval_roof_z(x, 0.145) - 0.008)))
    for k in range(1, 13):
        y = 0.145 + (0.855 - 0.145) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_ring.append(Vector((-(xr - 0.048), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_ring, radius=0.0065, segments=8,
                                       samples=len(ws_ring), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Резиновый уплотнитель проёма заднего стекла (Y = -0.960 .. -1.720)
    rw_ring = []
    for k in range(10):
        x = -0.620 + 1.240 * k / 9.0
        rw_ring.append(Vector((x, -0.960, BS.eval_roof_z(x, -0.960) - 0.006)))
    for k in range(1, 14):
        y = -0.960 + (-1.718 - (-0.960)) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        rw_ring.append(Vector((xr - 0.038, y, zr - 0.006)))
    for k in range(1, 10):
        x = 0.778 - 1.556 * k / 9.0
        rw_ring.append(Vector((x, -1.718, BS.eval_roof_z(x, -1.718) - 0.004)))
    for k in range(1, 13):
        y = -1.718 + (-0.960 - (-1.718)) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        rw_ring.append(Vector((-(xr - 0.038), y, zr - 0.006)))
    objs.append(make_tube_along_points("RearWindow_Opening_Seal", rw_ring, radius=0.0065, segments=8,
                                       samples=len(rw_ring), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # Третий стоп-сигнал на задней полке салона
    objs.append(make_box("Third_Brake_Light", size=(0.30, 0.044, 0.026),
                         location=(0.0, -1.625, 0.935), bevel=0.004,
                         mat_name="badge_red", col=col, parent=parent))

    # 3. Пластиковое жабо под лобовым стеклом + 2 дворника BMW E38
    g_cowl = []
    for iy, y in enumerate([0.845, 0.885, 0.938]):
        row = [Vector((-0.78 + 1.56 * ix / 15.0, y, BS.eval_roof_z(-0.78 + 1.56 * ix / 15.0, 0.855) - 0.028 - iy * 0.008))
               for ix in range(16)]
        g_cowl.append(row)
    objs.append(create_mesh_object("Windshield_Cowl_Grille", build_grid_bmesh(g_cowl),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    for (x_piv, x_tip, tag) in [(-0.08, -0.68, "Driver"), (0.58, 0.02, "Passenger")]:
        z_cowl = BS.eval_roof_z(x_piv, 0.855) - 0.030
        z_p = BS.eval_roof_z(x_piv, 0.850) + 0.002
        z_t = BS.eval_roof_z(x_tip, 0.795) + 0.005
        objs.append(make_cylinder(f"Wiper_Spindle_{tag}", radius=0.009, depth=(z_p - z_cowl) + 0.012,
                                  segments=12, axis="Z", location=(x_piv, 0.860, 0.5 * (z_p + z_cowl)),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_tube_along_points(f"Wiper_Arm_{tag}",
                                           [(x_piv, 0.860, z_p), (0.5 * (x_piv + x_tip), 0.825, 0.5 * (z_p + z_t) + 0.006),
                                            (x_tip, 0.805, z_t)],
                                           radius=0.006, segments=8, samples=12,
                                           mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_tube_along_points(f"Wiper_Blade_{tag}",
                                           [(x_tip + 0.25, 0.822, z_p + 0.005), (x_tip - 0.02, 0.800, z_t)],
                                           radius=0.007, segments=6, samples=8,
                                           mat_name="rubber_black", col=col, parent=parent))

    # 4. Короткая фирменная телефонная антенна BMW E38 у заднего стекла (Y = -0.865, как на фото 05!)
    y_ant = -0.865
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.034, 0.064, 0.022),
                         location=(0.0, y_ant, z_ant + 0.009), bevel=0.007,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Roof_Antenna_Stub", radius=0.0055, r_top=0.0032, depth=0.088, segments=14,
                              axis="Z", location=(0.0, y_ant - 0.012, z_ant + 0.056),
                              rotation=(0.24, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent))

    # 5. Крышный световой короб автошколы "Driving School" между люком (-0.362) и антенной (-0.865) -> Y = -0.615!
    y_sign = -0.615
    xr_s, _, _ = BS.eval_greenhouse_rail(y_sign)
    hw_sign = xr_s - 0.056
    z_roof_c = BS.eval_roof_z(0.0, y_sign)
    z_box_bot = z_roof_c + 0.020
    z_box_top = z_box_bot + 0.175

    for side_m, mtag in [(-1, "L"), (1, "R")]:
        xm = side_m * (hw_sign - 0.095)
        zm_roof = BS.eval_roof_z(xm, y_sign)
        h_foot = (z_box_bot - zm_roof) + 0.012
        objs.append(make_box(f"Roof_DrivingSchool_Mount_{mtag}", size=(0.135, 0.145, h_foot),
                             location=(xm, y_sign, zm_roof + h_foot * 0.5 - 0.004), bevel=0.008,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"Roof_DrivingSchool_Clamp_{mtag}", size=(0.044, 0.125, h_foot + 0.010),
                             location=(xm, y_sign, zm_roof + h_foot * 0.5), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    g_sbase = []
    for dy_b, dz_b in [(-0.072, 0.0), (0.072, 0.0), (0.068, 1.0), (-0.068, 1.0)]:
        row_b = []
        for ix in range(14):
            xx = -hw_sign + 2.0 * hw_sign * ix / 13.0
            zr_x = BS.eval_roof_z(xx, y_sign + dy_b)
            row_b.append(Vector((xx, y_sign + dy_b, (zr_x - 0.001) if dz_b == 0.0 else z_box_bot)))
        g_sbase.append(row_b)
    objs.append(create_mesh_object("Roof_DrivingSchool_BaseRail", build_grid_bmesh(g_sbase, closed_u=True),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    prof_sign = [
        (-0.069, z_box_bot), ( 0.069, z_box_bot), ( 0.066, z_box_bot + 0.018),
        ( 0.036, z_box_top - 0.014), ( 0.026, z_box_top), (-0.026, z_box_top),
        (-0.036, z_box_top - 0.014), (-0.066, z_box_bot + 0.018),
    ]
    bm_sb = bmesh.new()
    x_s_stations = [-hw_sign, -hw_sign + 0.012, -hw_sign + 0.030, hw_sign - 0.030, hw_sign - 0.012, hw_sign]
    sb_rings = []
    for ix, xx in enumerate(x_s_stations):
        sc_end = 0.88 if ix in (0, len(x_s_stations) - 1) else (0.97 if ix in (1, len(x_s_stations) - 2) else 1.0)
        z_mid_s = 0.5 * (z_box_bot + z_box_top)
        sb_rings.append([bm_sb.verts.new((xx, y_sign + py * sc_end, z_mid_s + (pz - z_mid_s) * sc_end))
                         for (py, pz) in prof_sign])
    n_ps = len(prof_sign)
    for ix in range(len(sb_rings) - 1):
        for j in range(n_ps):
            j2 = (j + 1) % n_ps
            bm_sb.faces.new((sb_rings[ix][j], sb_rings[ix + 1][j], sb_rings[ix + 1][j2], sb_rings[ix][j2]))
    bm_sb.faces.new(tuple(reversed(sb_rings[0])))
    bm_sb.faces.new(tuple(sb_rings[-1]))
    bmesh.ops.recalc_face_normals(bm_sb, faces=bm_sb.faces)
    objs.append(create_mesh_object("Roof_DrivingSchool_Housing", bm_sb, mat_name="roof_sign_frame_blue",
                                   col=col, parent=parent, smooth=True, edge_split_deg=45.0))

    hw_face = hw_sign - 0.024
    z_f0, z_f1 = z_box_bot + 0.018, z_box_top - 0.014
    g_sf = [
        [Vector(( hw_face, y_sign + 0.0685, z_f0)), Vector((-hw_face, y_sign + 0.0685, z_f0))],
        [Vector(( hw_face, y_sign + 0.0385, z_f1)), Vector((-hw_face, y_sign + 0.0385, z_f1))],
    ]
    objs.append(_make_conformal_decal("Roof_DrivingSchool_Face_Front", g_sf, [0.0, 1.0], [0.0, 1.0],
                                      "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    g_sr = [
        [Vector((-hw_face, y_sign - 0.0685, z_f0)), Vector(( hw_face, y_sign - 0.0685, z_f0))],
        [Vector((-hw_face, y_sign - 0.0385, z_f1)), Vector(( hw_face, y_sign - 0.0385, z_f1))],
    ]
    objs.append(_make_conformal_decal("Roof_DrivingSchool_Face_Rear", g_sr, [0.0, 1.0], [0.0, 1.0],
                                      "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    return objs


def build_exterior_details(root_parent):
    col = get_or_create_collection("01_Exterior_Body")
    _build_bmw_twin_kidneys(col, root_parent)
    _build_headlights_e38_facelift(col, root_parent)
    _build_taillights_e38_facelift(col, root_parent)
    _build_windshields_wipers_antenna_roofsign(col, root_parent)
