# -*- coding: utf-8 -*-
"""
Детали экстерьера Audi A4 B5 (8D, 1999 Facelift) Avant (100% по фото 08, 09, 10):
- Фирменная трапециевидная решётка радиатора Audi B5: матово-чёрные горизонтальные ламели,
  чёткая хромированная трапециевидная окантовка и 3D ЧЕТЫРЕ ПЕРЕПЛЕТЁННЫХ КОЛЬЦА AUDI по центру!
- Цельные хрустальные фары Valeo 1999 Facelift: гладкий прозрачный поликарбонат,
  внутренний отражатель дальнего света H7, средний линзованный прожектор ближнего света
  и встроенный прозрачный угловой поворотник в одном корпусе!
- Фирменные вертикальные задние фонари Audi A4 B5 Avant: глубокий рубин сверху и снизу,
  притемнённая поворотная полоса и чёткая белая горизонтальная полоса заднего хода!
- Уплотнители проёмов (без стёкол!), жабо, дворники, задняя антенна Avant и световой короб Driving School!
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
from build_body import _make_conformal_decal, make_audi_rings_mesh


def _build_front_grille_audi_b5(col, parent):
    """
    Культовая трапециевидная решётка радиатора Audi A4 B5 (фото 08 & 10):
    - матово-чёрные горизонтальные планки (5 ламелей + вертикальные рёбра жёсткости внутри);
    - чёткая полированная ХРОМОВАЯ трапециевидная рамка по всему периметру;
    - 3D ЧЕТЫРЕ ПЕРЕПЛЕТЁННЫХ ХРОМИРОВАННЫХ КОЛЬЦА AUDI по центру решётки!
    - передний немецкий госномер IN A4 199 в 4-сторонней рамке DriveSim.org.
    """
    objs = []
    z_g_bot, z_g_top = 0.536, 0.664
    xw_bot, xw_top = 0.272, 0.326

    # 1. Глубокая матово-чёрная задняя стенка решётки
    g_back = []
    for z, xw in [(z_g_bot + 0.004, xw_bot - 0.004), (z_g_top - 0.003, xw_top - 0.004)]:
        row = []
        for ix in range(14):
            u = -1.0 + 2.0 * ix / 13.0
            x = u * xw
            y = BS.eval_front_face_y(x, z) - 0.044
            row.append(Vector((x, y, z)))
        g_back.append(row)
    objs.append(create_mesh_object("Grille_Backing_Black", build_grid_bmesh(g_back),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # 2. Чёткая полированная ХРОМОВАЯ трапециевидная окантовка Audi A4 B5 (повторяет изгиб кромки капота!)
    def _z_gr_top(x_val):
        return min(z_g_top, BS.eval_hood_z(x_val, S.Y_GRILLE_TOP - 0.002) - 0.022)

    z_g_corner = _z_gr_top(xw_top)
    r_c = 0.018
    frame_pts = []
    for k in range(11):
        x = -(xw_top - r_c) + 2.0 * (xw_top - r_c) * k / 10.0
        zt = _z_gr_top(x)
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, zt) + 0.004, zt)))
    # Верхний правый скруглённый угол
    for k in range(1, 5):
        a = math.pi * 0.5 - math.pi * 0.44 * k / 4.0
        x = (xw_top - r_c) + r_c * math.cos(a)
        z = (z_g_corner - r_c) + r_c * math.sin(a)
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.004, z)))
    # Правая наклонная сторона вниз
    for k in range(1, 6):
        t = k / 5.0
        z = (z_g_corner - r_c) * (1.0 - t) + (z_g_bot + r_c) * t
        x = xw_top * (1.0 - t) + xw_bot * t
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.004, z)))
    # Нижний правый скруглённый угол
    for k in range(1, 5):
        a = -math.pi * 0.5 * k / 4.0
        x = (xw_bot - r_c) + r_c * math.cos(a)
        z = (z_g_bot + r_c) + r_c * math.sin(a)
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.004, z)))
    # Нижняя горизонтальная губа
    for k in range(1, 10):
        t = k / 10.0
        x = (xw_bot - r_c) * (1.0 - 2.0 * t)
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z_g_bot) + 0.004, z_g_bot)))
    # Нижний левый скруглённый угол
    for k in range(0, 5):
        a = -math.pi * 0.5 - math.pi * 0.5 * k / 4.0
        x = -(xw_bot - r_c) + r_c * math.cos(a)
        z = (z_g_bot + r_c) + r_c * math.sin(a)
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.004, z)))
    # Левая наклонная сторона вверх
    for k in range(1, 6):
        t = k / 5.0
        z = (z_g_bot + r_c) * (1.0 - t) + (z_g_corner - r_c) * t
        x = -xw_bot * (1.0 - t) + (-xw_top) * t
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.004, z)))
    # Верхний левый скруглённый угол
    for k in range(1, 4):
        a = math.pi - math.pi * 0.5 * k / 4.0
        x = -(xw_top - r_c) + r_c * math.cos(a)
        z = (z_g_corner - r_c) + r_c * math.sin(a)
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.004, z)))

    objs.append(make_tube_along_points("Grille_Audi_Chrome_Trapezoid", frame_pts, radius=0.0078,
                                       segments=12, samples=len(frame_pts), closed=True,
                                       mat_name="chrome", col=col, parent=parent))

    # 3. Пять чётких горизонтальных МАТОВО-ЧЁРНЫХ ламелей решётки Audi A4 B5 + вертикальные рёбра!
    for idx in range(5):
        frac = (idx + 1) / 6.0
        z_slat = z_g_bot + (z_g_top - z_g_bot) * frac
        xw = (xw_bot - 0.004) + (xw_top - xw_bot) * frac
        g_bs = []
        for dz, dy in [(-0.0045, -0.042), (-0.0045, -0.003), (0.0045, -0.003), (0.0045, -0.042)]:
            row = []
            for ix in range(14):
                x = -xw + 2.0 * xw * ix / 13.0
                row.append(Vector((x, BS.eval_front_face_y(x, z_slat) + dy, z_slat + dz)))
            g_bs.append(row)
        objs.append(create_mesh_object(f"Grille_Black_Slat_{idx+1}", build_grid_bmesh(g_bs, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # 5 тонких вертикальных несущих перемычек за ламелями (придают глубину решётке Audi B5!)
    for xv_idx, xv in enumerate([-0.20, -0.10, 0.0, 0.10, 0.20]):
        g_vr = []
        for dx, dy in [(-0.0025, -0.042), (0.0025, -0.042), (0.0025, -0.009), (-0.0025, -0.009)]:
            g_vr.append([
                Vector((xv + dx, BS.eval_front_face_y(xv, z_g_bot + 0.004) + dy, z_g_bot + 0.004)),
                Vector((xv + dx, BS.eval_front_face_y(xv, z_g_top - 0.004) + dy, z_g_top - 0.004)),
            ])
        objs.append(create_mesh_object(f"Grille_VertRib_{xv_idx+1}", build_grid_bmesh(g_vr, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # 4. КУЛЬТОВЫЕ 3D ЧЕТЫРЕ ПЕРЕПЛЕТЁННЫХ ХРОМИРОВАННЫХ КОЛЬЦА AUDI по центру решётки (фото 08 & 10!)
    z_em = 0.5 * (z_g_bot + z_g_top) + 0.002
    y_bot_g = BS.eval_front_face_y(0.0, z_g_bot)
    y_top_g = BS.eval_front_face_y(0.0, z_g_top)
    tilt_x = math.atan2(y_bot_g - y_top_g, z_g_top - z_g_bot)
    y_em = BS.eval_front_face_y(0.0, z_em) + 0.0065
    # Чёрная тонкая посадочная перемычка за кольцами (соединяет 4 кольца с ламелями без зазора!)
    objs.append(make_box("Grille_AudiRings_MountBar", size=(0.185, 0.018, 0.018),
                         location=(0.0, y_em - 0.010, z_em), rotation=(tilt_x, 0.0, 0.0),
                         bevel=0.003, mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_audi_rings_mesh(
        "Grille_Audi_FourRings", ring_radius=0.036, tube_radius=0.0048,
        spacing=0.052, axis="Y", location=(0.0, y_em, z_em),
        rotation=(tilt_x, 0.0, 0.0), curve_back=0.32,
        mat_name="mirror_chrome", col=col, parent=parent
    ))

    # 5. Передний немецкий госномер IN A4 199 в объёмной 4-сторонней рамке Kennzeichenhalter "DriveSim.org"
    y_fp = BS.eval_front_face_y(0.0, 0.415) + 0.012
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, 0.415),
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


def _build_headlights_valeo_1999(col, parent):
    """
    Культовые цельные хрустальные фары Valeo 1999 Facelift Audi A4 B5 (фото 08 & 10):
    - единый гладкий кристально-прозрачный поликарбонатный колпак (БЕЗ вертикального шва дорестайла!);
    - внутренняя секция: многогранный зеркально-хромовый отражатель дальнего света H7 + колпачок лампы;
    - центрально-наружная секция: круглый ПРОЖЕКТОР ближнего света со стеклянной линзой в хром-маске;
    - интегрированный наружный прозрачный хрустальный угловой поворотник, плавно заворачивающийся на крыло!
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        g_lens = []
        n_z, n_x = 10, 18
        for iz in range(n_z):
            tz = iz / (n_z - 1)
            row = []
            y_cut = 1.926 + 0.042 * (tz ** 1.15)
            z_out_bot = 0.546
            z_out_top = BS.eval_z_belt(y_cut) - 0.002
            z_out = z_out_bot * (1.0 - tz) + z_out_top * tz
            x_out_lim = BS.eval_body_side_x(y_cut, z_out, include_wheel_flare=False) - 0.002

            for ix in range(n_x):
                tx = ix / (n_x - 1)
                x_in = 0.314 + 0.042 * tz
                if tx <= 0.78:
                    u = tx / 0.78
                    x_corner = min(0.668 - 0.012 * (tz ** 1.2), x_out_lim - 0.024)
                    ax = x_in * (1.0 - u) + x_corner * u
                    z_bot = 0.546
                    z_top = BS.eval_headlight_top_z(ax)
                    z = z_bot * (1.0 - tz) + z_top * tz
                    y = BS.eval_front_face_y(ax, z) + 0.004
                else:
                    u = (tx - 0.78) / 0.22
                    x_corner = min(0.668 - 0.012 * (tz ** 1.2), x_out_lim - 0.024)
                    z_top_c = BS.eval_headlight_top_z(x_corner)
                    z_c = 0.546 * (1.0 - tz) + z_top_c * tz
                    y_c = BS.eval_front_face_y(x_corner, z_c) + 0.004
                    y_cut_eff = min(y_cut, y_c - 0.006)
                    ax = x_corner * (1.0 - u) + x_out_lim * u
                    z = z_c * (1.0 - u) + z_out * u
                    y = y_c * (1.0 - u) + y_cut_eff * u
                row.append(Vector((side * ax, y, z)))
            g_lens.append(row)

        objs.append(create_mesh_object(f"Headlight_Lens_Valeo_{tag}", build_grid_bmesh(g_lens),
                                       mat_name="glass_headlight", col=col, parent=parent, smooth=True))

        # Тонкий чёрный периметральный уплотнитель фары
        seal_pts = (
            [Vector((p.x, p.y - 0.0025, p.z)) for p in g_lens[0]]
            + [Vector((g_lens[iz][-1].x, g_lens[iz][-1].y - 0.0025, g_lens[iz][-1].z)) for iz in range(1, n_z)]
            + [Vector((p.x, p.y - 0.0025, p.z)) for p in reversed(g_lens[-1][:-1])]
            + [Vector((g_lens[iz][0].x, g_lens[iz][0].y - 0.0025, g_lens[iz][0].z)) for iz in range(n_z - 2, 0, -1)]
        )
        objs.append(make_tube_along_points(f"Headlight_Perimeter_Seal_{tag}", seal_pts,
                                           radius=0.0025, segments=8, samples=len(seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Герметичный замкнутый корпус фары (вглубь моторного отсека на 13 см)
        g_back_shell = []
        cx = side * 0.530
        cz = 0.614
        for dep, shrink in [(0.008, 0.985), (0.048, 0.94), (0.140, 0.85)]:
            row_p = []
            for p in seal_pts:
                px = cx + (p.x - cx) * shrink
                pz = cz + (p.z - cz) * shrink - 0.003
                py = p.y - dep
                row_p.append(Vector((px, py, pz)))
            g_back_shell.append(row_p)
        c_rear = Vector((side * 0.530, BS.eval_front_face_y(0.530, 0.620) - 0.152, 0.620))
        g_back_shell.append([c_rear for _ in seal_pts])
        objs.append(create_mesh_object(f"Headlight_Housing_Shell_{tag}",
                                       build_grid_bmesh(g_back_shell, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Пыльники доступа к лампам на задней стенке фары (индивидуально по кривизне задней стенки корпуса!)
        xc_rear = side * 0.530
        for dx_cap, cname in [(-0.080, "HighBeam"), (0.072, "LowBeam")]:
            x_cap = xc_rear + side * dx_cap
            yc_cap = BS.eval_front_face_y(abs(x_cap), 0.620) - 0.125
            objs.append(make_cylinder(f"Headlight_DustCap_{cname}_{tag}", radius=0.030, depth=0.056,
                                      segments=20, axis="Y",
                                      location=(x_cap, yc_cap, 0.620),
                                      mat_name="rubber_black", col=col, parent=parent))

        # Светлая зеркально-хромированная внутренняя маска Valeo 1999 (фото 08 & 10!)
        g_mask = []
        for iz in range(n_z):
            row_m = []
            for ix in range(n_x - 1):
                p = g_lens[iz][ix]
                px = p.x - side * (0.004 if ix == 0 else (-0.004 if ix == n_x - 2 else 0.0))
                pz = p.z + (0.005 if iz == 0 else (-0.005 if iz == n_z - 1 else 0.0))
                row_m.append(Vector((px, p.y - 0.052, pz)))
            g_mask.append(row_m)
        objs.append(create_mesh_object(f"Headlight_Chrome_Bezel_{tag}", build_grid_bmesh(g_mask),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))

        # --- ТРИ ОПТИЧЕСКИХ МОДУЛЯ ЦЕЛЬНОЙ ФАРЫ VALEO 1999 (ВНУТРЬ -> НАРУЖУ, фото 08 & 10!) ---
        # 1) Внутренний дальний свет H7 (зеркальная параболическая чаша с разворотом по кривизне фары!)
        x_hi = side * 0.425
        z_hi = 0.614
        y_hi = BS.eval_front_face_y(x_hi, z_hi) - 0.017
        ang_hi = -side * 0.14
        ca_h, sa_h = math.cos(ang_hi), math.sin(ang_hi)
        g_par = []
        for ir in range(7):
            tr = ir / 6.0
            rr = 0.009 + 0.038 * tr
            dy_l = -0.024 * (1.0 - tr ** 1.8)
            row_p = []
            for k in range(28):
                dx_l = rr * math.cos(2 * math.pi * k / 28)
                dz_l = rr * math.sin(2 * math.pi * k / 28)
                rx_w = dx_l * ca_h - dy_l * sa_h
                ry_w = dx_l * sa_h + dy_l * ca_h
                row_p.append(Vector((x_hi + rx_w, y_hi + ry_w, z_hi + dz_l)))
            g_par.append(row_p)
        objs.append(create_mesh_object(f"Headlight_HighBeam_Bowl_{tag}",
                                       build_grid_bmesh(g_par, closed_v=True),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))
        objs.append(make_hollow_cylinder(f"Headlight_HighBeam_Ring_{tag}", r_outer=0.048, r_inner=0.041,
                                         depth=0.018, segments=32, axis="Y",
                                         location=(x_hi, y_hi + 0.001, z_hi),
                                         rotation=(0.0, 0.0, -side * 0.14), mat_name="chrome",
                                         col=col, parent=parent))
        objs.append(make_cylinder(f"Headlight_HighBeam_BulbCap_{tag}", radius=0.010, depth=0.030,
                                  segments=16, axis="Y", location=(x_hi, y_hi - 0.011, z_hi),
                                  mat_name="chrome", col=col, parent=parent))

        # 2) Средний-наружный ПРОЖЕКТОР БЛИЖНЕГО СВЕТА Valeo (визитка рестайлинга Audi A4 B5 1999!)
        x_lo = side * 0.548
        z_lo = 0.616
        y_lo = BS.eval_front_face_y(x_lo, z_lo) - 0.027
        objs.append(make_hollow_cylinder(f"Headlight_Projector_Shroud_{tag}", r_outer=0.049, r_inner=0.033,
                                         depth=0.038, segments=32, axis="Y",
                                         location=(x_lo, y_lo - 0.010, z_lo), rotation=(0.0, 0.0, -side * 0.20),
                                         mat_name="mirror_chrome", col=col, parent=parent))
        objs.append(make_hollow_cylinder(f"Headlight_Projector_InnerBezel_{tag}", r_outer=0.034, r_inner=0.029,
                                         depth=0.018, segments=28, axis="Y",
                                         location=(x_lo, y_lo + 0.005, z_lo), rotation=(0.0, 0.0, -side * 0.20),
                                         mat_name="chrome", col=col, parent=parent))
        bm_pr = bmesh.new()
        bmesh.ops.create_uvsphere(bm_pr, u_segments=24, v_segments=14, radius=0.030)
        bmesh.ops.scale(bm_pr, vec=(1.0, 0.56, 1.0), verts=bm_pr.verts)
        objs.append(create_mesh_object(f"Headlight_Projector_Lens_{tag}", bm_pr,
                                       mat_name="projector_lens", col=col, parent=parent,
                                       smooth=True, location=(x_lo, y_lo + 0.009, z_lo)))

        # 3) Интегрированный НАРУЖНЫЙ УГЛОВОЙ ПОВОРОТНИК (прозрачный хрусталь + лампа PY21W в углу крыла!)
        x_tu = side * 0.662
        z_tu = 0.616
        y_tu = BS.eval_front_face_y(x_tu, z_tu) - 0.030
        objs.append(make_hollow_cylinder(f"Headlight_CornerTurn_Ring_{tag}", r_outer=0.033, r_inner=0.024,
                                         depth=0.022, segments=28, axis="Y",
                                         location=(x_tu, y_tu - 0.004, z_tu),
                                         rotation=(0.0, 0.0, -side * 0.34), mat_name="mirror_chrome",
                                         col=col, parent=parent))
        bm_tb = bmesh.new()
        bmesh.ops.create_uvsphere(bm_tb, u_segments=18, v_segments=12, radius=0.016)
        objs.append(create_mesh_object(f"Headlight_CornerTurn_Bulb_{tag}", bm_tb,
                                       mat_name="amber_bulb", col=col, parent=parent,
                                       smooth=True, location=(x_tu, y_tu - 0.005, z_tu)))

    return objs


def _build_taillights_audi_b5_avant(col, parent):
    """
    Культовые вертикальные задние фонари Audi A4 B5 (1999 Facelift) Avant (100% по фото 09!):
    - верхняя рубиново-красная секция (Z=0.786..0.920): габарит/стоп + зеркальный отражатель;
    - верхне-средняя внутренняя секция (Z=0.728..0.786): притемнённая поворотная полоса (обрамлена рубином снаружи!);
    - нижне-средняя внутренняя секция (Z=0.668..0.728): чёткая ХРУСТАЛЬНО-БЕЛАЯ полоса заднего хода (фото 09!);
    - нижняя рубиново-красная секция (Z=0.558..0.668): габарит/ПТФ + призматический катафот!
    - герметичный замкнутый непрозрачный корпус внутрь кузова (0 дыр при открытии 5-й двери!).
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        y_side_cut = S.Y_QUARTER_REAR  # -2.075
        z0_b, z1_rev, z2_trn, z3_top = 0.558, 0.668, 0.728, 0.786
        z4_end = 0.920

        def _tl_surface_pt(tx, z, dy_off=0.0):
            x_in = BS.eval_tailgate_width_x(z) + 0.001
            z_belt_cut = BS.eval_z_belt(y_side_cut)
            x_side = BS.eval_body_side_x(y_side_cut, min(z, z_belt_cut), include_wheel_flare=False) - 0.0015
            x_corner = max(x_in + 0.04, x_side - 0.032)
            z_eff = min(z, z_belt_cut) if tx > 0.72 else z
            if tx <= 0.72:
                u = tx / 0.72
                ax = x_in * (1.0 - u) + x_corner * u
                y = BS.eval_rear_face_y(ax, z_eff) - 0.004 + dy_off
            else:
                u = (tx - 0.72) / 0.28
                y_c = BS.eval_rear_face_y(x_corner, z) - 0.004 + dy_off
                ax = x_corner * (1.0 - u) + x_side * u
                z_eff = z * (1.0 - u) + min(z, z_belt_cut) * u
                y = y_c * (1.0 - u ** 1.15) + (y_side_cut + dy_off * 0.3) * (u ** 1.15)
            return Vector((side * ax, y, z_eff))

        # 1. Наружные линзы 4 аутентичных полос (средние полосы — внутренние 70% tx, а наружный поворот 30% — рубин!)
        def make_tl_patch(pname, za, zb, tx0, tx1, mat_nm, nx=10, nz=6):
            g = []
            for iz in range(nz):
                tz = iz / (nz - 1)
                z = za * (1.0 - tz) + zb * tz
                g.append([_tl_surface_pt(tx0 + (tx1 - tx0) * ix / (nx - 1), z) for ix in range(nx)])
            o = create_mesh_object(pname, build_grid_bmesh(g), mat_name=mat_nm,
                                   col=col, parent=parent, smooth=True)
            objs.append(o)
            return g

        g_low = make_tl_patch(f"Taillight_LowerRed_{tag}",         z0_b,   z1_rev, 0.0,  1.0,  "taillight_red", nx=14, nz=6)
        make_tl_patch(f"Taillight_ReverseWhite_In_{tag}",          z1_rev, z2_trn, 0.0,  0.70, "taillight_clear", nx=10, nz=5)
        make_tl_patch(f"Taillight_ReverseWrapRed_Out_{tag}",       z1_rev, z2_trn, 0.70, 1.0,  "taillight_red", nx=6, nz=5)
        make_tl_patch(f"Taillight_TurnSmoked_In_{tag}",            z2_trn, z3_top, 0.0,  0.70, "taillight_smoked_turn", nx=10, nz=5)
        make_tl_patch(f"Taillight_TurnWrapRed_Out_{tag}",          z2_trn, z3_top, 0.70, 1.0,  "taillight_red", nx=6, nz=5)
        g_top = make_tl_patch(f"Taillight_UpperRed_{tag}",         z3_top, z4_end, 0.0,  1.0,  "taillight_red", nx=14, nz=6)

        bot_edge_pts = g_low[0]
        top_edge_pts = g_top[-1]
        in_edge_pts = [_tl_surface_pt(0.0, z0_b + (z4_end - z0_b) * k / 15.0) for k in range(16)]
        side_edge_pts = [_tl_surface_pt(1.0, z0_b + (z4_end - z0_b) * k / 15.0) for k in range(16)]

        def _tl_back_pt(p, tx_frac):
            dy_in = 0.052 * (1.0 - 0.55 * (tx_frac ** 1.5))
            return Vector((p.x, p.y + dy_in, p.z))

        # Замкнутый непрозрачный корпус фонаря (верх, низ, внутренняя и задняя стенки)
        n_te = len(top_edge_pts)
        objs.append(create_mesh_object(
            f"Taillight_TopCap_{tag}",
            build_grid_bmesh([top_edge_pts, [_tl_back_pt(p, i / (n_te - 1)) for i, p in enumerate(top_edge_pts)]]),
            mat_name="trim_black_matte", col=col, parent=parent, smooth=True
        ))
        n_be = len(bot_edge_pts)
        objs.append(create_mesh_object(
            f"Taillight_BotCap_{tag}",
            build_grid_bmesh([bot_edge_pts, [_tl_back_pt(p, i / (n_be - 1)) for i, p in enumerate(bot_edge_pts)]]),
            mat_name="trim_black_matte", col=col, parent=parent, smooth=True
        ))
        objs.append(create_mesh_object(
            f"Taillight_InnerWall_{tag}",
            build_grid_bmesh([in_edge_pts, [_tl_back_pt(p, 0.0) for p in in_edge_pts]]),
            mat_name="trim_black_matte", col=col, parent=parent, smooth=True
        ))

        # Чёрный резиновый периметральный уплотнитель фонаря
        seal_loop = (
            [Vector((p.x, p.y + 0.002, p.z)) for p in bot_edge_pts]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in side_edge_pts[1:]]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in reversed(top_edge_pts[:-1])]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in reversed(in_edge_pts[1:-1])]
        )
        objs.append(make_tube_along_points(f"Taillight_Perimeter_Seal_{tag}", seal_loop,
                                           radius=0.0036, segments=8, samples=len(seal_loop),
                                           closed=True, mat_name="rubber_black", col=col, parent=parent))

        # Внутренние оптические камеры и отражатели (4 этажа!)
        for z_a, z_b, tx_w, mat_r, rtag in [
            (z0_b + 0.006, z1_rev - 0.004, 0.94, "taillight_reflector_red", "Lower"),
            (z1_rev + 0.004, z2_trn - 0.004, 0.68, "mirror_chrome",         "Reverse"),
            (z2_trn + 0.004, z3_top - 0.004, 0.68, "mirror_chrome",         "Turn"),
            (z3_top + 0.004, z4_end - 0.006, 0.94, "taillight_reflector_red", "Upper"),
        ]:
            g_ref = [
                [_tl_surface_pt(0.02 + tx_w * ix / 9.0, z_a, dy_off=0.020) for ix in range(10)],
                [_tl_surface_pt(0.02 + tx_w * ix / 9.0, z_b, dy_off=0.020) for ix in range(10)],
            ]
            objs.append(create_mesh_object(f"Taillight_Reflector_{rtag}_{tag}", build_grid_bmesh(g_ref),
                                           mat_name=mat_r, col=col, parent=parent, smooth=True))

        # 3 горизонтальные хромированные разделительные перегородки между 4 секциями (придают фирменную чёткость полосам!)
        for z_sep, stag in [(z1_rev, "Sep1"), (z2_trn, "Sep2"), (z3_top, "Sep3")]:
            g_sh = [
                [_tl_surface_pt(0.02 + 0.68 * ix / 9.0, z_sep, dy_off=0.006) for ix in range(10)],
                [_tl_surface_pt(0.02 + 0.68 * ix / 9.0, z_sep, dy_off=0.036) for ix in range(10)],
            ]
            objs.append(create_mesh_object(f"Taillight_Shelf_{stag}_{tag}", build_grid_bmesh(g_sh),
                                           mat_name="mirror_chrome", col=col, parent=parent, smooth=False))

        # Задняя герметичная крышка корпуса фонаря
        g_back_h = []
        for iz in range(11):
            z = z0_b + (z4_end - z0_b) * iz / 10.0
            row = []
            for ix in range(10):
                tx_f = ix / 9.0
                p = _tl_surface_pt(tx_f, z, dy_off=0.0)
                row.append(_tl_back_pt(p, tx_f))
            g_back_h.append(row)
        objs.append(create_mesh_object(f"Taillight_Housing_{tag}", build_grid_bmesh(g_back_h),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    return objs


def _build_windshield_cowl_wipers_antenna_roofsign(col, parent):
    """
    Уплотнитель открытого проёма лобового стекла (БЕЗ стекла — прямой обзор салона!),
    жабо, передние дворники, задняя антенна Avant на крыше (фото 09!) и
    полноширинный световой короб автошколы 'Driving School'!
    """
    objs = []

    # 1. Периметральный уплотнитель проёма лобового стекла
    ws_ring = []
    for k in range(10):
        x = -0.725 + 1.450 * k / 9.0
        ws_ring.append(Vector((x, S.Y_COWL, BS.eval_roof_z(x, S.Y_COWL) - 0.008)))
    for k in range(1, 14):
        y = S.Y_COWL + (S.Y_WINDSHIELD_TOP - S.Y_COWL) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_ring.append(Vector((xr - 0.044, y, zr - 0.010)))
    for k in range(1, 10):
        x = 0.548 - 1.096 * k / 9.0
        ws_ring.append(Vector((x, S.Y_WINDSHIELD_TOP, BS.eval_roof_z(x, S.Y_WINDSHIELD_TOP) - 0.008)))
    for k in range(1, 13):
        y = S.Y_WINDSHIELD_TOP + (S.Y_COWL - S.Y_WINDSHIELD_TOP) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_ring.append(Vector((-(xr - 0.044), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_ring, radius=0.0065, segments=8,
                                       samples=len(ws_ring), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Пластиковое жабо под лобовым стеклом
    g_cowl = []
    for iy, y in enumerate([S.Y_COWL - 0.008, S.Y_COWL + 0.030, S.Y_COWL + 0.078]):
        row = []
        for ix in range(16):
            x = -0.72 + 1.44 * ix / 15.0
            z = BS.eval_roof_z(x, S.Y_COWL) - 0.026 - iy * 0.008
            row.append(Vector((x, y, z)))
        g_cowl.append(row)
    objs.append(create_mesh_object("Windshield_Cowl_Grille", build_grid_bmesh(g_cowl),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # 3. Передние дворники (оси трапеции в жабо + поводки + щётки)
    for (x_piv, x_tip, tag) in [(-0.08, -0.62, "Driver"), (0.54, 0.02, "Passenger")]:
        z_cowl = BS.eval_roof_z(x_piv, S.Y_COWL) - 0.028
        z_p = BS.eval_roof_z(x_piv, S.Y_COWL - 0.005) + 0.002
        z_t = BS.eval_roof_z(x_tip, S.Y_COWL - 0.055) + 0.005
        objs.append(make_cylinder(f"Wiper_Spindle_{tag}", radius=0.009, depth=(z_p - z_cowl) + 0.012,
                                  segments=12, axis="Z",
                                  location=(x_piv, S.Y_COWL + 0.005, 0.5 * (z_p + z_cowl)),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        arm_pts = [
            (x_piv, S.Y_COWL + 0.005, z_p),
            (0.5 * (x_piv + x_tip), S.Y_COWL - 0.030, 0.5 * (z_p + z_t) + 0.006),
            (x_tip, S.Y_COWL - 0.048, z_t),
        ]
        objs.append(make_tube_along_points(f"Wiper_Arm_{tag}", arm_pts, radius=0.006, segments=8,
                                           samples=12, mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_tube_along_points(f"Wiper_Blade_{tag}",
                                           [(x_tip + 0.23, S.Y_COWL - 0.032, z_p + 0.005),
                                            (x_tip - 0.02, S.Y_COWL - 0.052, z_t)],
                                           radius=0.007, segments=6, samples=8,
                                           mat_name="rubber_black", col=col, parent=parent))

    # 4. Фирменная задняя антенна Audi A4 B5 Avant на крыше (у самого края 5-й двери, фото 09!)
    y_ant = -1.785
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.034, 0.064, 0.024),
                         location=(0.0, y_ant, z_ant + 0.009), bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points("Roof_Antenna_Whip",
                                       [(0.0, y_ant, z_ant + 0.016), (0.0, y_ant - 0.135, z_ant + 0.225)],
                                       radius=0.0030, segments=8, samples=6,
                                       mat_name="trim_black_matte", col=col, parent=parent))

    # 5. Крышный световой короб автошколы во всю ширину крыши — "Driving School"!
    # Стоит ровно за люком (Y=-0.680), идеально центрирован на длинной крыше Avant!
    y_sign = -0.680
    xr_s, _, _ = BS.eval_greenhouse_rail(y_sign)
    hw_sign = xr_s - 0.052
    z_roof_c = BS.eval_roof_z(0.0, y_sign)
    z_box_bot = z_roof_c + 0.018
    z_box_top = z_box_bot + 0.172

    for side_m, mtag in [(-1, "L"), (1, "R")]:
        xm = side_m * (hw_sign - 0.090)
        zm_roof = BS.eval_roof_z(xm, y_sign)
        h_foot = (z_box_bot - zm_roof) + 0.012
        objs.append(make_box(f"Roof_DrivingSchool_Mount_{mtag}", size=(0.132, 0.142, h_foot),
                             location=(xm, y_sign, zm_roof + h_foot * 0.5 - 0.004), bevel=0.008,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"Roof_DrivingSchool_Clamp_{mtag}", size=(0.044, 0.122, h_foot + 0.010),
                             location=(xm, y_sign, zm_roof + h_foot * 0.5), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    g_sbase = []
    for dy_b, dz_b in [(-0.070, 0.0), (0.070, 0.0), (0.066, 1.0), (-0.066, 1.0)]:
        row_b = []
        for ix in range(14):
            xx = -hw_sign + 2.0 * hw_sign * ix / 13.0
            zr_x = BS.eval_roof_z(xx, y_sign + dy_b)
            zz = (zr_x - 0.001) if dz_b == 0.0 else z_box_bot
            row_b.append(Vector((xx, y_sign + dy_b, zz)))
        g_sbase.append(row_b)
    objs.append(create_mesh_object("Roof_DrivingSchool_BaseRail", build_grid_bmesh(g_sbase, closed_u=True),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    prof_sign = [
        (-0.068, z_box_bot),
        ( 0.068, z_box_bot),
        ( 0.065, z_box_bot + 0.018),
        ( 0.035, z_box_top - 0.014),
        ( 0.025, z_box_top),
        (-0.025, z_box_top),
        (-0.035, z_box_top - 0.014),
        (-0.065, z_box_bot + 0.018),
    ]
    bm_sb = bmesh.new()
    x_s_stations = [-hw_sign, -hw_sign + 0.012, -hw_sign + 0.030, hw_sign - 0.030, hw_sign - 0.012, hw_sign]
    sb_rings = []
    for ix, xx in enumerate(x_s_stations):
        sc_end = 0.88 if ix in (0, len(x_s_stations) - 1) else (0.97 if ix in (1, len(x_s_stations) - 2) else 1.0)
        z_mid_s = 0.5 * (z_box_bot + z_box_top)
        ring = [bm_sb.verts.new((xx, y_sign + py * sc_end, z_mid_s + (pz - z_mid_s) * sc_end))
                for (py, pz) in prof_sign]
        sb_rings.append(ring)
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
        [Vector(( hw_face, y_sign + 0.0675, z_f0)), Vector((-hw_face, y_sign + 0.0675, z_f0))],
        [Vector(( hw_face, y_sign + 0.0375, z_f1)), Vector((-hw_face, y_sign + 0.0375, z_f1))],
    ]
    objs.append(_make_conformal_decal("Roof_DrivingSchool_Face_Front", g_sf, [0.0, 1.0], [0.0, 1.0],
                                      "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    g_sr = [
        [Vector((-hw_face, y_sign - 0.0675, z_f0)), Vector(( hw_face, y_sign - 0.0675, z_f0))],
        [Vector((-hw_face, y_sign - 0.0375, z_f1)), Vector(( hw_face, y_sign - 0.0375, z_f1))],
    ]
    objs.append(_make_conformal_decal("Roof_DrivingSchool_Face_Rear", g_sr, [0.0, 1.0], [0.0, 1.0],
                                      "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    return objs


def build_exterior_details(root_parent):
    col = get_or_create_collection("01_Exterior_Body")
    _build_front_grille_audi_b5(col, root_parent)
    _build_headlights_valeo_1999(col, root_parent)
    _build_taillights_audi_b5_avant(col, root_parent)
    _build_windshield_cowl_wipers_antenna_roofsign(col, root_parent)
