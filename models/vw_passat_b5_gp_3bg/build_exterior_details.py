# -*- coding: utf-8 -*-
"""
Детали экстерьера VW Passat B5 GP (3BG, 10/2000) Highline:
- Хромированная решётка радиатора 3BG (трапеция + 4 горизонтальные хромовые ламели + 3D эмблема VW);
- Фары головного света 3BG (100% по фото Pic04: внутренний дальний отражатель,
  центральный янтарный поворотник, наружная линза ближнего/Bi-Xenon + хром + прозрачный поликарбонат);
- Задние фонари седана 3BG (два фирменных красных круглых блока + средняя матово-прозрачная полоса);
- Лобовое и заднее стёкла с чёрной шелкографией, жабо, дворники, антенна на крыше, передний госномер.
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, create_mesh_object, build_grid_bmesh,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    add_solidify, assign_planar_uv,
)


def _build_front_grille_3bg(col, parent):
    """
    Культовая трапециевидная U-образная решётка радиатора VW Passat B5 GP (3BG):
    - глубоко спускается в вырез бампера (Z = 0.514..0.680, заметно ниже линии фар!);
    - широкая перевёрнутая трапеция со скруглёнными нижними углами и жирной хром-рамкой;
    - 4 чёткие горизонтальные хромированные планки + крупная 3D-эмблема VW по центру!
    """
    objs = []
    z_g_bot, z_g_top = 0.516, 0.676
    xw_bot, xw_top = 0.278, 0.348

    # 1. Глубокая чёрная задняя стенка / воздуховод за решёткой
    g_back = []
    for iz, (z, xw) in enumerate([(z_g_bot + 0.004, xw_bot - 0.004), (z_g_top - 0.002, xw_top - 0.004)]):
        row = []
        for ix in range(14):
            u = -1.0 + 2.0 * ix / 13.0
            x = u * xw
            y = BS.eval_front_face_y(x, z) - 0.048
            row.append(Vector((x, y, z)))
        g_back.append(row)
    objs.append(create_mesh_object("Grille_Backing_Black", build_grid_bmesh(g_back),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # 2. Жирная внешняя хромированная U-рамка 3BG со скруглёнными нижними углами (1-в-1 по фото 3BG!)
    r_c = 0.032
    frame_pts = []
    # Верхняя горизонталь (-X -> +X)
    for k in range(11):
        x = -xw_top + 2.0 * xw_top * k / 10.0
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z_g_top) + 0.002, z_g_top)))
    # Правый наклонный борт вниз к скруглению
    for k in range(1, 7):
        t = k / 6.0
        z = z_g_top * (1.0 - t) + (z_g_bot + r_c) * t
        x = xw_top * (1.0 - t) + (xw_bot + 0.006) * t
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.002, z)))
    # Скруглённый нижний правый угол
    for k in range(1, 6):
        a = -math.pi * 0.5 * k / 5.0
        x = (xw_bot - r_c + 0.006) + r_c * math.cos(a)
        z = (z_g_bot + r_c) + r_c * math.sin(a)
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.002, z)))
    # Нижняя хромовая губа (+X -> -X)
    for k in range(1, 10):
        t = k / 10.0
        x = (xw_bot - r_c) * (1.0 - 2.0 * t)
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z_g_bot) + 0.002, z_g_bot)))
    # Скруглённый нижний левый угол
    for k in range(0, 6):
        a = -math.pi * 0.5 - math.pi * 0.5 * k / 5.0
        x = -(xw_bot - r_c + 0.006) + r_c * math.cos(a)
        z = (z_g_bot + r_c) + r_c * math.sin(a)
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.002, z)))
    # Левый наклонный борт вверх
    for k in range(1, 6):
        t = k / 6.0
        z = (z_g_bot + r_c) * (1.0 - t) + z_g_top * t
        x = -(xw_bot + 0.006) * (1.0 - t) + (-xw_top) * t
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.002, z)))

    objs.append(make_tube_along_points("Grille_Chrome_OuterFrame", frame_pts, radius=0.0082,
                                       segments=12, samples=len(frame_pts), closed=True,
                                       mat_name="chrome", col=col, parent=parent))

    # 3. Четыре фирменные горизонтальные хромированные планки 3BG (2 средние обходят крупный значок VW!)
    for idx in range(4):
        frac = (idx + 1) / 5.0
        z_slat = z_g_bot + (z_g_top - z_g_bot) * frac
        xw = (xw_bot - 0.006) + (xw_top - xw_bot) * frac
        segs = [(-xw, -0.068, "L"), (0.068, xw, "R")] if idx in (1, 2) else [(-xw, xw, "")]
        for x0_s, x1_s, stag in segs:
            suf = f"_{stag}" if stag else ""
            g_bs = []
            for dz, dy in [(-0.0055, -0.044), (-0.0055, -0.004), (0.0055, -0.004), (0.0055, -0.044)]:
                row = []
                for ix in range(8):
                    x = x0_s + (x1_s - x0_s) * ix / 7.0
                    row.append(Vector((x, BS.eval_front_face_y(x, z_slat) + dy, z_slat + dz)))
                g_bs.append(row)
            objs.append(create_mesh_object(f"Grille_Slat_Black_{idx+1}{suf}", build_grid_bmesh(g_bs, closed_u=True),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
            slat_pts = [
                Vector((x0_s + (x1_s - x0_s) * ix / 7.0,
                        BS.eval_front_face_y(x0_s + (x1_s - x0_s) * ix / 7.0, z_slat) + 0.002,
                        z_slat))
                for ix in range(8)
            ]
            objs.append(make_tube_along_points(f"Grille_Slat_Chrome_{idx+1}{suf}", slat_pts, radius=0.0045,
                                               segments=8, samples=12, mat_name="chrome", col=col, parent=parent))

    # 4. Крупная круглая 3D-эмблема VW по центру решётки 3BG (Ø136 мм — 1-в-1 по фото 3BG!)
    from geom_utils import make_empty
    z_em = 0.5 * (z_g_bot + z_g_top) + 0.004
    y_bot_g = BS.eval_front_face_y(0.0, z_g_bot)
    y_top_g = BS.eval_front_face_y(0.0, z_g_top)
    tilt_x = math.atan2(y_bot_g - y_top_g, z_g_top - z_g_bot)
    y_em = BS.eval_front_face_y(0.0, z_em) + 0.009
    em_piv = make_empty("Grille_VW_Emblem_Pivot", location=(0.0, y_em, z_em),
                        rotation=(tilt_x, 0.0, 0.0), col=col, parent=parent, size=0.03)
    objs.append(make_cylinder("Grille_VW_Emblem_Backing", radius=0.061, depth=0.012, segments=36,
                              axis="Y", location=(0.0, -0.004, 0.0),
                              mat_name="gloss_black", col=col, parent=em_piv))
    objs.append(make_hollow_cylinder("Grille_VW_Emblem_Ring", r_outer=0.068, r_inner=0.0612, depth=0.015,
                                     segments=36, axis="Y", location=(0.0, -0.001, 0.0),
                                     mat_name="mirror_chrome", col=col, parent=em_piv))
    for (p1, p2) in [
        ((-0.036, 0.045), (-0.014, -0.045)), ((-0.014, -0.045), (0.000, -0.004)),
        ((0.000, -0.004), (0.014, -0.045)), ((0.014, -0.045), (0.036, 0.045)),
        ((-0.022, 0.050), (0.000, 0.009)), ((0.000, 0.009), (0.022, 0.050)),
    ]:
        pts_s = [Vector((p1[0], 0.005, p1[1])), Vector((p2[0], 0.005, p2[1]))]
        objs.append(make_tube_along_points("Grille_VW_Stroke", pts_s, radius=0.0054, segments=8,
                                           samples=4, mat_name="mirror_chrome", col=col, parent=em_piv))

    # Передний госномер WOB BG 301 в объёмной 4-сторонней немецкой рамке Kennzeichenhalter с полосой "DriveSim.org"!
    from geom_utils import make_empty
    from build_body import _make_conformal_decal
    y_fp = BS.eval_front_face_y(0.0, 0.435) + 0.011
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, 0.435),
                         col=col, parent=parent, size=0.02)
    objs.append(make_box("Front_License_Plate_Backing", size=(0.532, 0.016, 0.132),
                         location=(0.0, -0.008, -0.005), bevel=0.002,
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
    # Надпись DriveSim.org на нижней планке передней рамки (глядя спереди: слева +X, справа -X!)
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


def _build_headlights_3bg(col, parent):
    """
    Фары головного света VW Passat B5 GP (3BG) — точная герметичная посадка БЕЗ ЩЕЛЕЙ:
    - верхняя кромка вычисляется строго по BS.eval_headlight_top_z(x) (зазор 2 мм до капота и крыла!);
    - наружная кромка заворачивается точно по дуге выреза переднего крыла (y=2.042..2.090);
    - однослойный кристально-прозрачный поликарбонат (без молочной дымки!) + чёрный резиновый уплотнитель по периметру;
    - объёмная хромированная 3D-маска с 3 глубокими модулями (дальний H7, средний янтарный поворот, наружный Bi-Xenon) + герметичный корпус!
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        # 1. Идеально подогнанная сетка наружного стекла фары (заворачивается прямо в вырез крыла!)
        g_lens = []
        n_z, n_x = 10, 18
        for iz in range(n_z):
            tz = iz / (n_z - 1)
            row = []
            # Наружный край фары точно повторяет вырез переднего крыла (y_hl_cut = 2.042 + 0.048 * tz^1.15)
            y_cut = 2.042 + 0.048 * (tz ** 1.15)
            z_out_bot = 0.558
            z_out_top = BS.eval_z_belt(y_cut) - 0.002
            z_out = z_out_bot * (1.0 - tz) + z_out_top * tz
            x_out_lim = BS.eval_body_side_x(y_cut, z_out, include_wheel_flare=False) - 0.002

            for ix in range(n_x):
                tx = ix / (n_x - 1)
                # Сильный характерный наклон внутреннего края фары 3BG параллельно трапеции решётки!
                x_in = 0.338 + 0.054 * tz
                if tx <= 0.80:
                    u = tx / 0.80
                    x_corner = min(0.678 - 0.012 * (tz ** 1.2), x_out_lim - 0.024)
                    ax = x_in * (1.0 - u) + x_corner * u
                    z_bot = 0.558
                    z_top = BS.eval_headlight_top_z(ax)
                    z = z_bot * (1.0 - tz) + z_top * tz
                    y = BS.eval_front_face_y(ax, z) + 0.004
                else:
                    u = (tx - 0.80) / 0.20
                    x_corner = min(0.678 - 0.012 * (tz ** 1.2), x_out_lim - 0.024)
                    z_top_c = BS.eval_headlight_top_z(x_corner)
                    z_c = 0.558 * (1.0 - tz) + z_top_c * tz
                    y_c = BS.eval_front_face_y(x_corner, z_c) + 0.004
                    y_cut_eff = min(y_cut, y_c - 0.006)
                    ax = x_corner * (1.0 - u) + x_out_lim * u
                    z = z_c * (1.0 - u) + z_out * u
                    y = y_c * (1.0 - u) + y_cut_eff * u
                row.append(Vector((side * ax, y, z)))
            g_lens.append(row)

        # Кристальное однослойное стекло фары (без Solidify — нулевая мутность, чистые стеклянные блики!)
        lens_obj = create_mesh_object(f"Headlight_Lens_{tag}", build_grid_bmesh(g_lens),
                                      mat_name="glass_headlight", col=col, parent=parent, smooth=True)
        objs.append(lens_obj)

        # Тонкий аккуратный чёрный резиновый уплотнитель по периметру фары (утоплен на 2.5 мм — НОЛЬ торчащего канта!)
        seal_pts = (
            [Vector((p.x, p.y - 0.0025, p.z)) for p in g_lens[0]]
            + [Vector((g_lens[iz][-1].x, g_lens[iz][-1].y - 0.0025, g_lens[iz][-1].z)) for iz in range(1, n_z)]
            + [Vector((p.x, p.y - 0.0025, p.z)) for p in reversed(g_lens[-1][:-1])]
            + [Vector((g_lens[iz][0].x, g_lens[iz][0].y - 0.0025, g_lens[iz][0].z)) for iz in range(n_z - 2, 0, -1)]
        )
        objs.append(make_tube_along_points(f"Headlight_Perimeter_Seal_{tag}", seal_pts,
                                           radius=0.0026, segments=8, samples=len(seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # 2. Замкнутый герметичный 3D-короб фары (от периметра стекла вглубь на 13 см — 100% закрывает любые щели!)
        g_back_shell = []
        # 3 сечения: передний фланец за стеклом, средняя глубина, задняя стенка корпуса
        perim = seal_pts
        for dep, shrink in [(0.008, 0.985), (0.048, 0.94), (0.145, 0.85)]:
            row_p = []
            # Центр корпуса для аккуратного сужения к тыльной стороне (строго под крылом и капотом!)
            cx = side * 0.545
            cz = 0.625
            for p in perim:
                px = cx + (p.x - cx) * shrink
                pz = cz + (p.z - cz) * shrink - 0.003
                py = p.y - dep
                row_p.append(Vector((px, py, pz)))
            g_back_shell.append(row_p)
        # Закрываем тыльную стенку сходясь в центр
        c_rear = Vector((side * 0.545, BS.eval_front_face_y(0.545, 0.635) - 0.158, 0.635))
        g_back_shell.append([c_rear for _ in perim])
        objs.append(create_mesh_object(f"Headlight_Housing_Shell_{tag}",
                                       build_grid_bmesh(g_back_shell, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Резиновые пыльники доступа к лампам на задней стенке фары (для обучения механиков!)
        xc_rear = side * 0.545
        yc_rear = BS.eval_front_face_y(0.545, 0.635) - 0.155
        for dx_cap, cname in [(-0.085, "HighBeam"), (0.075, "LowBeam")]:
            objs.append(make_cylinder(f"Headlight_DustCap_{cname}_{tag}", radius=0.032, depth=0.026,
                                      segments=20, axis="Y",
                                      location=(xc_rear + side * dx_cap, yc_rear + 0.002, 0.635),
                                      mat_name="rubber_black", col=col, parent=parent))

        # 3. Ослепительно светлая зеркально-хромированная маска внутри фары 3BG (1-в-1 светлый хрусталь по фото 3BG!)
        g_mask = []
        for iz in range(n_z):
            row_m = []
            for ix in range(n_x - 2):
                p = g_lens[iz][ix]
                px = p.x - side * (0.005 if ix == 0 else (-0.005 if ix == n_x - 3 else 0.0))
                pz = p.z + (0.006 if iz == 0 else (-0.006 if iz == n_z - 1 else 0.0))
                row_m.append(Vector((px, p.y - 0.044, pz)))
            g_mask.append(row_m)
        objs.append(create_mesh_object(f"Headlight_Chrome_Bezel_{tag}", build_grid_bmesh(g_mask),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))

        # 4. ТРИ выразительных оптических модуля 3BG (все 3 кольца и чаши ПОЛНОСТЬЮ ПЕРЕД маской — ноль обрезки!)
        # 4a. Внутренний дальний свет (глубокая параболическая зеркальная чаша + колпачок лампы H7)
        x_hi = side * 0.452
        z_hi = 0.630
        y_hi = BS.eval_front_face_y(x_hi, z_hi) - 0.026
        g_par = []
        for ir in range(7):
            tr = ir / 6.0
            rr = 0.010 + 0.040 * tr
            dy = -0.032 * (1.0 - tr ** 1.8)
            g_par.append([
                Vector((x_hi + rr * math.cos(2 * math.pi * k / 28),
                        y_hi + dy,
                        z_hi + rr * math.sin(2 * math.pi * k / 28)))
                for k in range(28)
            ])
        objs.append(create_mesh_object(f"Headlight_HighBeam_Bowl_{tag}",
                                       build_grid_bmesh(g_par, closed_v=True),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))
        objs.append(make_hollow_cylinder(f"Headlight_HighBeam_Ring_{tag}", r_outer=0.052, r_inner=0.044,
                                         depth=0.018, segments=32, axis="Y",
                                         location=(x_hi, y_hi + 0.002, z_hi),
                                         rotation=(0.0, 0.0, -side * 0.14), mat_name="chrome",
                                         col=col, parent=parent))
        objs.append(make_cylinder(f"Headlight_HighBeam_BulbCap_{tag}", radius=0.011, depth=0.034,
                                  segments=16, axis="Y", location=(x_hi, y_hi - 0.014, z_hi),
                                  mat_name="chrome", col=col, parent=parent))

        # 4b. Средний круглый поворотник (зеркальная чаша + крупная янтарная лампа PY21W!)
        x_tu = side * 0.556
        z_tu = 0.632
        y_tu = BS.eval_front_face_y(x_tu, z_tu) - 0.026
        objs.append(make_hollow_cylinder(f"Headlight_Turn_Ring_{tag}", r_outer=0.037, r_inner=0.027,
                                         depth=0.024, segments=28, axis="Y",
                                         location=(x_tu, y_tu - 0.004, z_tu),
                                         rotation=(0.0, 0.0, -side * 0.18), mat_name="mirror_chrome",
                                         col=col, parent=parent))
        bm_tb = bmesh.new()
        bmesh.ops.create_uvsphere(bm_tb, u_segments=20, v_segments=12, radius=0.019)
        objs.append(create_mesh_object(f"Headlight_Turn_Bulb_{tag}", bm_tb,
                                       mat_name="amber_bulb", col=col, parent=parent,
                                       smooth=True, location=(x_tu, y_tu - 0.006, z_tu)))

        # 4c. Наружный линзованный ближний свет (Bi-Xenon projector с хром-кожухом и стеклянной линзой!)
        x_lo = side * 0.652
        z_lo = 0.634
        y_lo = BS.eval_front_face_y(x_lo, z_lo) - 0.028
        objs.append(make_hollow_cylinder(f"Headlight_Projector_Shroud_{tag}", r_outer=0.052, r_inner=0.035,
                                         depth=0.030, segments=32, axis="Y",
                                         location=(x_lo, y_lo - 0.006, z_lo), rotation=(0.0, 0.0, -side * 0.22),
                                         mat_name="mirror_chrome", col=col, parent=parent))
        objs.append(make_hollow_cylinder(f"Headlight_Projector_InnerBezel_{tag}", r_outer=0.036, r_inner=0.031,
                                         depth=0.018, segments=28, axis="Y",
                                         location=(x_lo, y_lo + 0.005, z_lo), rotation=(0.0, 0.0, -side * 0.22),
                                         mat_name="chrome", col=col, parent=parent))
        bm_pr = bmesh.new()
        bmesh.ops.create_uvsphere(bm_pr, u_segments=24, v_segments=14, radius=0.032)
        bmesh.ops.scale(bm_pr, vec=(1.0, 0.58, 1.0), verts=bm_pr.verts)
        objs.append(create_mesh_object(f"Headlight_Projector_Lens_{tag}", bm_pr,
                                       mat_name="projector_lens", col=col, parent=parent,
                                       smooth=True, location=(x_lo, y_lo + 0.009, z_lo)))

    return objs


def _build_taillights_3bg(col, parent):
    """
    Культовые КУПОЛЬНО-АРОЧНЫЕ задние фонари седана VW Passat B5 GP (3BG) — 1-в-1 по фото 2007/2009:
    - верхняя часть фонаря (Z=0.765..0.916) плавно закругляется в ПОЛУКРУГЛЫЙ КУПОЛ вокруг верхнего
      красного круга (крышка багажника точно обнимает эту же дугу BS.eval_taillight_3bg_in_x(z)!);
    - два крупных рубиново-красных круга (Ø106 мм верхний и Ø110 мм нижний) с двойными хромовыми кольцами;
    - светлая хрустально-белая средняя полоса, обнимающая оба красных круга знаменитой «восьмёркой» 3BG;
    - герметичный замкнутый непрозрачный корпус внутрь кузова (0 дыр при открытом багажнике!).
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        y_side_cut = -2.1465
        z_bot_tl, z_mid1, z_mid2, z_top_tl = 0.560, 0.695, 0.778, 0.916

        def _tl_surface_pt(tx, z, dy_off=0.0):
            # Внутренний край — плавная полукруглая арка 3BG, совпадающая с крышкой багажника!
            # Внешний край идёт строго заподлицо с задним крылом (НОЛЬ щелей и торчащих углов!)
            x_in = BS.eval_taillight_3bg_in_x(z)
            z_belt_cut = BS.eval_z_belt(y_side_cut)
            x_side = BS.eval_body_side_x(y_side_cut, min(z, z_belt_cut), include_wheel_flare=False) - 0.0015
            x_corner = max(x_in + 0.04, x_side - 0.032)
            # Верхняя линия фонаря плавно сходит к высоте заднего крыла z_belt_cut на внешнем углу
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

        # 1. Наружные гладкие линзы 3 секций + верхняя рубиновая крышка + нижний торец
        sections = [
            ("LowerRed", z_bot_tl, z_mid1, "taillight_red"),
            ("MidClear", z_mid1,   z_mid2, "taillight_clear"),
            ("UpperRed", z_mid2,   z_top_tl, "taillight_red"),
        ]
        top_edge_pts = []
        bot_edge_pts = []
        in_edge_pts = []
        side_edge_pts = []

        for s_tag, z0, z1, mat in sections:
            g_tl = []
            for iz in range(7):
                tz = iz / 6.0
                z = z0 * (1.0 - tz) + z1 * tz
                row = [_tl_surface_pt(ix / 13.0, z, dy_off=0.0) for ix in range(14)]
                g_tl.append(row)
                if s_tag == "UpperRed" and iz == 6:
                    top_edge_pts = row
                if s_tag == "LowerRed" and iz == 0:
                    bot_edge_pts = row
                in_edge_pts.append(row[0])
                side_edge_pts.append(row[-1])
            o = create_mesh_object(f"Taillight_{s_tag}_{tag}", build_grid_bmesh(g_tl),
                                   mat_name=mat, col=col, parent=parent, smooth=True)
            objs.append(o)

        # Вспомогательная точка внутри кузова строго по +Y внутрь (аккуратно 50 мм — 0 торчащего пластика в багажнике!)
        def _tl_back_pt(p, tx_frac):
            dy_in = 0.052 * (1.0 - 0.55 * (tx_frac ** 1.5))
            return Vector((p.x, p.y + dy_in, p.z))

        # ПОЛНОСТЬЮ ЗАМКНУТЫЙ НЕПРОЗРАЧНЫЙ ЧЁРНЫЙ КОРПУС ЗАДНЕГО ФОНАРЯ 3BG (0 пробития спереди, 0 дыр из багажника!)
        if top_edge_pts:
            n_te = len(top_edge_pts)
            g_top_r = [top_edge_pts, [Vector((p.x, p.y + 0.012, p.z)) for p in top_edge_pts]]
            objs.append(create_mesh_object(f"Taillight_TopLensLip_{tag}", build_grid_bmesh(g_top_r),
                                           mat_name="taillight_red", col=col, parent=parent, smooth=True))
            g_top_blk = [[Vector((p.x, p.y + 0.012, p.z)) for p in top_edge_pts],
                         [_tl_back_pt(p, i / (n_te - 1)) - Vector((0, 0, 0.004)) for i, p in enumerate(top_edge_pts)]]
            objs.append(create_mesh_object(f"Taillight_TopHousingCap_{tag}", build_grid_bmesh(g_top_blk),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        if bot_edge_pts:
            n_be = len(bot_edge_pts)
            g_bot = [bot_edge_pts, [_tl_back_pt(p, i / (n_be - 1)) for i, p in enumerate(bot_edge_pts)]]
            objs.append(create_mesh_object(f"Taillight_BotCap_{tag}", build_grid_bmesh(g_bot),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        g_inw = [in_edge_pts, [_tl_back_pt(p, 0.0) for p in in_edge_pts]]
        objs.append(create_mesh_object(f"Taillight_InnerWall_{tag}", build_grid_bmesh(g_inw),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

        # 2. Чёткий чёрный резиновый периметральный уплотнитель вокруг всей фары (утоплен на 2 мм — НОЛЬ оверлапа!)
        seal_loop = (
            [Vector((p.x, p.y + 0.002, p.z)) for p in bot_edge_pts]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in side_edge_pts[1:]]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in reversed(top_edge_pts[:-1])]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in reversed(in_edge_pts[1:-1])]
        )
        objs.append(make_tube_along_points(f"Taillight_Perimeter_Seal_{tag}", seal_loop,
                                           radius=0.0038, segments=8, samples=len(seal_loop),
                                           closed=True, mat_name="rubber_black", col=col, parent=parent))

        # 3. Глубокий внутренний корпус и многокамерная зеркально-хромовая маска (заполняет ВСЮ ширину фонаря!)
        g_mask = []
        for iz in range(13):
            z = (z_bot_tl + 0.006) + (z_top_tl - z_bot_tl - 0.012) * iz / 12.0
            row = [_tl_surface_pt(0.03 + 0.90 * ix / 11.0, z, dy_off=0.044) for ix in range(12)]
            g_mask.append(row)
        objs.append(create_mesh_object(f"Taillight_InnerBacking_{tag}", build_grid_bmesh(g_mask),
                                       mat_name="headlight_dark_chrome", col=col, parent=parent, smooth=True))

        # Две глубокие внутренние разделительные полки между 3 камерами (верх / середина / низ) + хромовый кант
        for z_sep, stag in [(z_mid1, "Low"), (z_mid2, "High")]:
            g_sh = [
                [_tl_surface_pt(0.02 + 0.94 * ix / 11.0, z_sep, dy_off=0.006) for ix in range(12)],
                [_tl_surface_pt(0.02 + 0.94 * ix / 11.0, z_sep, dy_off=0.044) for ix in range(12)],
            ]
            objs.append(create_mesh_object(f"Taillight_Shelf_{stag}_{tag}", build_grid_bmesh(g_sh),
                                           mat_name="mirror_chrome", col=col, parent=parent, smooth=False))

        # 4. КУЛЬТОВАЯ «КРАСНАЯ ВОСЬМЁРКА 3BG» — два крупных перекрывающихся рубиновых круга (Ø114 мм верхний + Ø118 мм нижний)!
        # Круги заходят в среднюю хрустальную зону, оставляя белые хрустальные «крылышки» слева и справа (1-в-1 с фото 2009!)
        x_c = side * 0.664
        ang_tl = side * 0.20
        for z_ring, r_ring, rtag in [(0.830, 0.056, "Upper"), (0.646, 0.058, "Lower")]:
            yr = BS.eval_rear_face_y(abs(x_c), z_ring) + 0.008
            # Рубиново-красный наружный круглый рассеиватель-медальон (образует знаменитую красную «восьмёрку» сквозь белую полосу!)
            objs.append(make_cylinder(f"Taillight_RedCircleMedallion_{rtag}_{tag}", radius=r_ring,
                                      depth=0.006, segments=36, axis="Y",
                                      location=(x_c, yr + 0.001, z_ring),
                                      rotation=(0.0, 0.0, ang_tl),
                                      mat_name="taillight_red", col=col, parent=parent))
            # Наружное широкое зеркальное хромированное кольцо 3BG
            objs.append(make_hollow_cylinder(f"Taillight_CircleOuter_{rtag}_{tag}", r_outer=r_ring,
                                             r_inner=r_ring - 0.0065, depth=0.016, segments=36,
                                             axis="Y", location=(x_c, yr + 0.012, z_ring),
                                             rotation=(0.0, 0.0, ang_tl),
                                             mat_name="mirror_chrome", col=col, parent=parent))
            # Глубокая параболическая гранёная чаша рубинового отражателя (реальная 3D-воронка!)
            g_par = []
            for ir in range(7):
                tr = ir / 6.0
                rr = 0.008 + (r_ring - 0.014) * tr
                dy_p = 0.026 * (1.0 - tr ** 1.7)
                row_p = []
                for k in range(28):
                    a = 2.0 * math.pi * k / 28.0
                    lx = rr * math.cos(a)
                    lz = rr * math.sin(a)
                    wx = x_c + lx * math.cos(ang_tl) - dy_p * math.sin(ang_tl)
                    wy = (yr + 0.008) + lx * math.sin(ang_tl) + dy_p * math.cos(ang_tl)
                    row_p.append(Vector((wx, wy, z_ring + lz)))
                g_par.append(row_p)
            objs.append(create_mesh_object(f"Taillight_RedReflectorBowl_{rtag}_{tag}",
                                           build_grid_bmesh(g_par, closed_v=True),
                                           mat_name="taillight_reflector_red", col=col, parent=parent, smooth=True))
            # Внутреннее второе тонкое хром-кольцо (фирменный двойной световод B5.5!)
            objs.append(make_hollow_cylinder(f"Taillight_CircleInner_{rtag}_{tag}", r_outer=r_ring * 0.62,
                                             r_inner=r_ring * 0.54, depth=0.012, segments=28,
                                             axis="Y", location=(x_c, yr + 0.018, z_ring),
                                             rotation=(0.0, 0.0, ang_tl),
                                             mat_name="mirror_chrome", col=col, parent=parent))
            # Центральная лампа накаливания P21/5W с хромированным цоколем
            objs.append(make_cylinder(f"Taillight_Bulb_{rtag}_{tag}", radius=0.009, depth=0.016,
                                      segments=16, axis="Y", location=(x_c, yr + 0.022, z_ring),
                                      rotation=(0.0, 0.0, ang_tl),
                                      mat_name="chrome", col=col, parent=parent))

        # 5. Нижняя горизонтальная полоса призматического световозвращателя (катафота) во всю ширину фонаря!
        g_cat = [
            [_tl_surface_pt(0.04 + 0.88 * ix / 11.0, z_bot_tl + 0.006, dy_off=0.012) for ix in range(12)],
            [_tl_surface_pt(0.04 + 0.88 * ix / 11.0, z_bot_tl + 0.024, dy_off=0.012) for ix in range(12)],
        ]
        objs.append(create_mesh_object(f"Taillight_LowerCataphote_{tag}", build_grid_bmesh(g_cat),
                                       mat_name="taillight_reflector_red", col=col, parent=parent, smooth=False))

        # 6. Средняя хрустальная полоса: горизонтальные призматические рёбра + лампа ЗХ и поворотник по бокам талии «восьмёрки»!
        for il_r, z_rib in enumerate([0.706, 0.722, 0.738, 0.754, 0.768]):
            g_rib = [
                [_tl_surface_pt(0.03 + 0.90 * ix / 11.0, z_rib - 0.002, dy_off=0.011) for ix in range(12)],
                [_tl_surface_pt(0.03 + 0.90 * ix / 11.0, z_rib + 0.002, dy_off=0.011) for ix in range(12)],
            ]
            objs.append(create_mesh_object(f"Taillight_MidPrismRib_{il_r+1}_{tag}", build_grid_bmesh(g_rib),
                                           mat_name="mirror_chrome", col=col, parent=parent, smooth=False))
        for (ax_m, r_m, m_bulb, mtag) in [
            (0.606, 0.024, "chrome",     "Reverse"),
            (0.716, 0.024, "amber_bulb", "Turn"),
        ]:
            xm = side * ax_m
            ym = BS.eval_rear_face_y(ax_m, 0.738) + 0.014
            objs.append(make_hollow_cylinder(f"Taillight_MidBezel_{mtag}_{tag}", r_outer=r_m,
                                             r_inner=r_m - 0.0045, depth=0.020, segments=28,
                                             axis="Y", location=(xm, ym + 0.010, 0.738),
                                             rotation=(0.0, 0.0, ang_tl),
                                             mat_name="mirror_chrome", col=col, parent=parent))
            objs.append(make_cylinder(f"Taillight_MidReflector_{mtag}_{tag}", radius=r_m - 0.0045,
                                      depth=0.010, segments=24, axis="Y",
                                      location=(xm, ym + 0.020, 0.738),
                                      rotation=(0.0, 0.0, ang_tl),
                                      mat_name="mirror_chrome", col=col, parent=parent))
            objs.append(make_cylinder(f"Taillight_MidBulb_{mtag}_{tag}", radius=0.011, depth=0.016,
                                      segments=20, axis="Y", location=(xm, ym + 0.011, 0.738),
                                      rotation=(0.0, 0.0, ang_tl),
                                      mat_name=m_bulb, col=col, parent=parent))

        # Задняя герметичная конформная крышка корпуса фонаря (СТРОГО позади отражателей +0.068 внутрь — 0 пробивания!)
        g_back_h = []
        for iz in range(11):
            z = z_bot_tl + (z_top_tl - z_bot_tl) * iz / 10.0
            row = []
            for ix in range(10):
                tx_f = ix / 9.0
                p = _tl_surface_pt(tx_f, z, dy_off=0.0)
                row.append(_tl_back_pt(p, tx_f))
            g_back_h.append(row)
        objs.append(create_mesh_object(f"Taillight_Housing_{tag}", build_grid_bmesh(g_back_h),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    return objs


def _build_windshields_wipers_antenna(col, parent):
    """
    По запросу пользователя стёкла (лобовое и заднее) не моделируются — салон виден напрямую!
    Оставляем аккуратные резиновые окантовки проёмов, стоп-сигнал, жабо, дворники и антенну на крыше.
    """
    objs = []

    # 1. Аккуратный периметральный уплотнитель проёма лобового стекла (плотно сидит в канте стоек A!)
    ws_ring = []
    # Нижний край (Y=0.865), правая стойка A, верхняя кромка крыши (Y=0.175), левая стойка A
    for k in range(10):
        x = -0.735 + 1.470 * k / 9.0
        ws_ring.append(Vector((x, 0.865, BS.eval_roof_z(x, 0.865) - 0.008)))
    for k in range(1, 14):
        y = 0.865 + (0.175 - 0.865) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_ring.append(Vector((xr - 0.048, y, zr - 0.010)))
    for k in range(1, 10):
        x = 0.562 - 1.124 * k / 9.0
        ws_ring.append(Vector((x, 0.175, BS.eval_roof_z(x, 0.175) - 0.008)))
    for k in range(1, 13):
        y = 0.175 + (0.865 - 0.175) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_ring.append(Vector((-(xr - 0.048), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_ring, radius=0.0065, segments=8,
                                       samples=len(ws_ring), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Периметральный уплотнитель проёма заднего стекла (плотно по C-стойкам, крыше Y=-0.915 и водостоку багажника!)
    rw_ring = []
    for k in range(10):
        x = -0.578 + 1.156 * k / 9.0
        rw_ring.append(Vector((x, -0.915, BS.eval_roof_z(x, -0.915) - 0.006)))
    for k in range(1, 14):
        t = k / 13.0
        y = -0.915 + (-1.608 - (-0.915)) * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        rw_ring.append(Vector((xr - 0.038, y, zr - 0.006)))
    for k in range(1, 10):
        x = 0.725 - 1.450 * k / 9.0
        rw_ring.append(Vector((x, -1.608, BS.eval_roof_z(x, -1.608) - 0.004)))
    for k in range(1, 13):
        t = k / 13.0
        y = -1.608 + (-0.915 - (-1.608)) * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        rw_ring.append(Vector((-(xr - 0.038), y, zr - 0.006)))
    objs.append(make_tube_along_points("RearWindow_Opening_Seal", rw_ring, radius=0.0065, segments=8,
                                       samples=len(rw_ring), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # Третий стоп-сигнал (плотно установлен на задней полке Interior_RearParcelShelf Z=0.927, НЕ висит в воздухе!)
    objs.append(make_box("Third_Brake_Light", size=(0.28, 0.044, 0.026),
                         location=(0.0, -1.52, 0.935), bevel=0.004,
                         mat_name="badge_red", col=col, parent=parent))

    # 3. Пластиковое жабо (водоотводная решётка под лобовым стеклом, опущено ниже фланца капота — НОЛЬ оверлапа!)
    g_cowl = []
    for iy, y in enumerate([0.855, 0.892, 0.942]):
        row = []
        for ix in range(16):
            x = -0.74 + 1.48 * ix / 15.0
            z = BS.eval_roof_z(x, 0.865) - 0.028 - iy * 0.008
            row.append(Vector((x, y, z)))
        g_cowl.append(row)
    objs.append(create_mesh_object("Windshield_Cowl_Grille", build_grid_bmesh(g_cowl),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # 4. Дворники лобового стекла (два чёрных поводка со щётками + оси трапеции прямо в жабо!)
    for (x_piv, x_tip, tag) in [(-0.08, -0.64, "Driver"), (0.56, 0.02, "Passenger")]:
        z_cowl = BS.eval_roof_z(x_piv, 0.865) - 0.030
        z_p = BS.eval_roof_z(x_piv, 0.860) + 0.002
        z_t = BS.eval_roof_z(x_tip, 0.805) + 0.005
        # Ось-шпиндель дворника, закрепляющая поводок в жабо
        objs.append(make_cylinder(f"Wiper_Spindle_{tag}", radius=0.009, depth=(z_p - z_cowl) + 0.012,
                                  segments=12, axis="Z",
                                  location=(x_piv, 0.870, 0.5 * (z_p + z_cowl)),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        arm_pts = [
            (x_piv, 0.870, z_p),
            (0.5 * (x_piv + x_tip), 0.835, 0.5 * (z_p + z_t) + 0.006),
            (x_tip, 0.815, z_t),
        ]
        objs.append(make_tube_along_points(f"Wiper_Arm_{tag}", arm_pts, radius=0.006, segments=8,
                                           samples=12, mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_tube_along_points(f"Wiper_Blade_{tag}",
                                           [(x_tip + 0.24, 0.832, z_p + 0.005), (x_tip - 0.02, 0.810, z_t)],
                                           radius=0.007, segments=6, samples=8,
                                           mat_name="rubber_black", col=col, parent=parent))

    # 5. Фирменная задняя антенна на крыше (вплотную к заднему стеклу Y=-0.790!)
    y_ant = -0.790
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.036, 0.068, 0.024),
                         location=(0.0, y_ant, z_ant + 0.010), bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points("Roof_Antenna_Whip",
                                       [(0.0, y_ant, z_ant + 0.018), (0.0, y_ant - 0.145, z_ant + 0.235)],
                                       radius=0.0032, segments=8, samples=6,
                                       mat_name="trim_black_matte", col=col, parent=parent))

    # 6. КРЫШНЫЙ СВЕТОВОЙ КОРОБ АВТОШКОЛЫ ВО ВСЮ ШИРИНУ КРЫШИ — "Driving School"!
    # Расположен ровно между задней кромкой люка (Y=-0.382) и антенной (Y=-0.790) -> Y=-0.585!
    from build_body import _make_conformal_decal
    y_sign = -0.585
    xr_s, _, _ = BS.eval_greenhouse_rail(y_sign)
    hw_sign = xr_s - 0.056  # Строго во всю ширину панели крыши (~1.04 м, от края до края!)
    z_roof_c = BS.eval_roof_z(0.0, y_sign)
    z_box_bot = z_roof_c + 0.020
    z_box_top = z_box_bot + 0.175

    # Две прорезиненные магнитные опоры слева и справа, плотно облегающие изгиб крыши (НЕ висит в воздухе!)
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

    # Нижняя конформная резиновая юбка-основание под всем коробом (повторяет купол крыши во всю ширину!)
    g_sbase = []
    for dy_b, dz_b in [(-0.072, 0.0), (0.072, 0.0), (0.068, 1.0), (-0.068, 1.0)]:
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

    # Обтекаемый трапециевидный корпус светового короба (фирменный тёмно-синий глянец по торцам и верху!)
    # Профиль сечения в плоскости (Y, Z): трапеция глубиной 138 мм внизу -> 68 мм наверху, высота 175 мм!
    prof_sign = [
        (-0.069, z_box_bot),
        ( 0.069, z_box_bot),
        ( 0.066, z_box_bot + 0.018),
        ( 0.036, z_box_top - 0.014),
        ( 0.026, z_box_top),
        (-0.026, z_box_top),
        (-0.036, z_box_top - 0.014),
        (-0.066, z_box_bot + 0.018),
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

    # Две подсвечиваемые акриловые лицевые панели СПЕРЕДИ (+Y) и СЗАДИ (-Y) с надписью просто "Driving School"!
    hw_face = hw_sign - 0.024
    z_f0, z_f1 = z_box_bot + 0.018, z_box_top - 0.014
    # Передняя панель (+Y): глядя спереди (-Y), слева +X (u=0), справа -X (u=1)!
    # Наклон панели строго параллелен трапеции короба: y=+0.0685 снизу -> +0.0385 сверху (+2.5 мм наружу от корпуса!)
    g_sf = [
        [Vector(( hw_face, y_sign + 0.0685, z_f0)), Vector((-hw_face, y_sign + 0.0685, z_f0))],
        [Vector(( hw_face, y_sign + 0.0385, z_f1)), Vector((-hw_face, y_sign + 0.0385, z_f1))],
    ]
    objs.append(_make_conformal_decal("Roof_DrivingSchool_Face_Front", g_sf, [0.0, 1.0], [0.0, 1.0],
                                      "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    # Задняя панель (-Y): глядя сзади (+Y), слева -X (u=0), справа +X (u=1)!
    g_sr = [
        [Vector((-hw_face, y_sign - 0.0685, z_f0)), Vector(( hw_face, y_sign - 0.0685, z_f0))],
        [Vector((-hw_face, y_sign - 0.0385, z_f1)), Vector(( hw_face, y_sign - 0.0385, z_f1))],
    ]
    objs.append(_make_conformal_decal("Roof_DrivingSchool_Face_Rear", g_sr, [0.0, 1.0], [0.0, 1.0],
                                      "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    return objs


def build_exterior_details(root_parent):
    col = get_or_create_collection("01_Exterior_Body")
    _build_front_grille_3bg(col, root_parent)
    _build_headlights_3bg(col, root_parent)
    _build_taillights_3bg(col, root_parent)
    _build_windshields_wipers_antenna(col, root_parent)
