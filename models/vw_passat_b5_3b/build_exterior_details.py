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
    Классическая ЧЁРНАЯ МАТОВАЯ решётка радиатора дорестайлингового VW Passat B5 (3B, 1998):
    - располагается строго ВЫШЕ верхней белой полки бампера (Z = 0.562..0.676), БЕЗ хромовой U-рамки!
    - 4 тонкие чёрные матовые горизонтальные ламели + крупная круглая 3D-эмблема VW по центру!
    """
    objs = []
    z_g_bot, z_g_top = 0.562, 0.676
    xw_bot, xw_top = 0.330, 0.352

    # 1. Глубокая чёрная задняя стенка за решёткой
    g_back = []
    for iz, (z, xw) in enumerate([(z_g_bot + 0.002, xw_bot - 0.004), (z_g_top - 0.002, xw_top - 0.004)]):
        row = []
        for ix in range(14):
            u = -1.0 + 2.0 * ix / 13.0
            x = u * xw
            y = BS.eval_front_face_y(x, z) - 0.044
            row.append(Vector((x, y, z)))
        g_back.append(row)
    objs.append(create_mesh_object("Grille_Backing_Black", build_grid_bmesh(g_back),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # 2. Строгая ЧЁРНАЯ матовая рамка решётки радиатора 3B (БЕЗ хрома — 1-в-1 с фото VW_Passat_B5_front_20080818.jpg!)
    frame_pts = []
    for k in range(11):
        x = -xw_top + 2.0 * xw_top * k / 10.0
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z_g_top) + 0.001, z_g_top)))
    for k in range(1, 6):
        t = k / 5.0
        z = z_g_top * (1.0 - t) + z_g_bot * t
        x = xw_top * (1.0 - t) + xw_bot * t
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.001, z)))
    for k in range(1, 11):
        x = xw_bot - 2.0 * xw_bot * k / 10.0
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z_g_bot) + 0.001, z_g_bot)))
    for k in range(1, 5):
        t = k / 5.0
        z = z_g_bot * (1.0 - t) + z_g_top * t
        x = -xw_bot * (1.0 - t) + (-xw_top) * t
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.001, z)))

    objs.append(make_tube_along_points("Grille_Black_OuterFrame_3B", frame_pts, radius=0.0065,
                                       segments=10, samples=len(frame_pts), closed=True,
                                       mat_name="trim_black_matte", col=col, parent=parent))

    # 3. Четыре строгие ЧЁРНЫЕ матовые горизонтальные ламели Passat B5 (3B)
    for idx in range(4):
        frac = (idx + 1) / 5.0
        z_slat = z_g_bot + (z_g_top - z_g_bot) * frac
        xw = (xw_bot - 0.004) + (xw_top - xw_bot) * frac
        segs = [(-xw, -0.060, "L"), (0.060, xw, "R")] if idx in (1, 2) else [(-xw, xw, "")]
        for x0_s, x1_s, stag in segs:
            suf = f"_{stag}" if stag else ""
            g_bs = []
            for dz, dy in [(-0.0050, -0.042), (-0.0050, 0.002), (0.0050, 0.002), (0.0050, -0.042)]:
                row = []
                for ix in range(8):
                    x = x0_s + (x1_s - x0_s) * ix / 7.0
                    row.append(Vector((x, BS.eval_front_face_y(x, z_slat) + dy, z_slat + dz)))
                g_bs.append(row)
            objs.append(create_mesh_object(f"Grille_Slat_Black_3B_{idx+1}{suf}", build_grid_bmesh(g_bs, closed_u=True),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # 4. Круглая хромированная 3D-эмблема VW по центру чёрной решётки 3B (Ø124 мм!)
    from geom_utils import make_empty
    z_em = 0.5 * (z_g_bot + z_g_top) + 0.002
    y_bot_g = BS.eval_front_face_y(0.0, z_g_bot)
    y_top_g = BS.eval_front_face_y(0.0, z_g_top)
    tilt_x = math.atan2(y_bot_g - y_top_g, z_g_top - z_g_bot)
    y_em = BS.eval_front_face_y(0.0, z_em) + 0.008
    em_piv = make_empty("Grille_VW_Emblem_Pivot", location=(0.0, y_em, z_em),
                        rotation=(tilt_x, 0.0, 0.0), col=col, parent=parent, size=0.03)
    objs.append(make_cylinder("Grille_VW_Emblem_Backing", radius=0.055, depth=0.012, segments=36,
                              axis="Y", location=(0.0, -0.004, 0.0),
                              mat_name="gloss_black", col=col, parent=em_piv))
    objs.append(make_hollow_cylinder("Grille_VW_Emblem_Ring", r_outer=0.062, r_inner=0.0555, depth=0.014,
                                     segments=36, axis="Y", location=(0.0, -0.001, 0.0),
                                     mat_name="mirror_chrome", col=col, parent=em_piv))
    for (p1, p2) in [
        ((-0.032, 0.041), (-0.013, -0.041)), ((-0.013, -0.041), (0.000, -0.004)),
        ((0.000, -0.004), (0.013, -0.041)), ((0.013, -0.041), (0.032, 0.041)),
        ((-0.020, 0.045), (0.000, 0.008)), ((0.000, 0.008), (0.020, 0.045)),
    ]:
        pts_s = [Vector((p1[0], 0.005, p1[1])), Vector((p2[0], 0.005, p2[1]))]
        objs.append(make_tube_along_points("Grille_VW_Stroke", pts_s, radius=0.0048, segments=8,
                                           samples=4, mat_name="mirror_chrome", col=col, parent=em_piv))

    # Передний госномер WOB B5 198 в объёмной 4-сторонней рамке с полосой "DriveSim.org" (сидит ровно на чёрном молдинге 3B!)
    from build_body import _make_conformal_decal
    y_fp = BS.eval_front_face_y(0.0, 0.435) + 0.021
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
    Культовые ДВУХСОСТАВНЫЕ фары дорестайлингового VW Passat B5 (3B, 1998) — 1-в-1 по фото 3B:
    - Часть 1: широкая прямоугольно-скруглённая основная стеклянная фара (H7 + H1 рефлекторы, БЕЗ круглых линз 3BG!);
    - Чёткий вертикальный чёрный резиновый шов-разделитель между основной фарой и поворотником;
    - Часть 2: отдельный обтекаемый белый/хрустальный угловой поворотник, плавно огибающий угол крыла!
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        n_z, n_x = 10, 18

        def _hl_pt_3b(tx, tz, dy_off=0.0):
            y_cut = 2.042 + 0.048 * (tz ** 1.15)
            z_out_bot = 0.558
            z_out_top = BS.eval_z_belt(y_cut) - 0.002
            z_out = z_out_bot * (1.0 - tz) + z_out_top * tz
            x_out_lim = BS.eval_body_side_x(y_cut, z_out, include_wheel_flare=False) - 0.002
            x_in = 0.354 + 0.016 * tz
            x_corner = min(0.678 - 0.010 * (tz ** 1.2), x_out_lim - 0.024)
            if tx <= 0.78:
                u = tx / 0.78
                ax = x_in * (1.0 - u) + x_corner * u
                z_top = BS.eval_headlight_top_z(ax)
                z = 0.558 * (1.0 - tz) + z_top * tz
                y = BS.eval_front_face_y(ax, z) + 0.004 + dy_off
            else:
                u = (tx - 0.78) / 0.22
                z_top_c = BS.eval_headlight_top_z(x_corner)
                z_c = 0.558 * (1.0 - tz) + z_top_c * tz
                y_c = BS.eval_front_face_y(x_corner, z_c) + 0.004 + dy_off
                y_cut_eff = min(y_cut, y_c - 0.006)
                ax = x_corner * (1.0 - u) + x_out_lim * u
                z = z_c * (1.0 - u) + z_out * u
                y = y_c * (1.0 - u) + (y_cut_eff + dy_off * 0.4) * u
            return Vector((side * ax, y, z))

        # 1a. Основная фара 3B (tx = 0.00 .. 0.70) — рифлёное стекло + яркая зеркальная двухсекционная чаша
        g_main = [[_hl_pt_3b(0.70 * ix / 11.0, iz / (n_z - 1)) for ix in range(12)] for iz in range(n_z)]
        objs.append(create_mesh_object(f"Headlight_MainLens_3B_{tag}", build_grid_bmesh(g_main),
                                       mat_name="glass_headlight_3b", col=col, parent=parent, smooth=True))

        # 1b. Отдельный наружный белый/прозрачный угловой поворотник 3B (tx = 0.72 .. 1.00) — визитная карточка 3B!
        g_turn = [[_hl_pt_3b(0.72 + 0.28 * ix / 7.0, iz / (n_z - 1)) for ix in range(8)] for iz in range(n_z)]
        objs.append(create_mesh_object(f"Headlight_CornerTurnLens_3B_{tag}", build_grid_bmesh(g_turn),
                                       mat_name="taillight_reverse_white_3b", col=col, parent=parent, smooth=True))

        # Чёткий вертикальный резиновый шов-разделитель между основной фарой и отдельным поворотником 3B!
        split_pts = [_hl_pt_3b(0.71, iz / (n_z - 1), dy_off=-0.001) for iz in range(n_z)]
        objs.append(make_tube_along_points(f"Headlight_TurnSplitSeam_3B_{tag}", split_pts,
                                           radius=0.0036, segments=8, samples=n_z, closed=False,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Общая полная сетка для герметичного периметрального уплотнителя и заднего корпуса
        g_lens = [[_hl_pt_3b(ix / (n_x - 1), iz / (n_z - 1)) for ix in range(n_x)] for iz in range(n_z)]
        seal_pts = (
            [Vector((p.x, p.y - 0.0025, p.z)) for p in g_lens[0]]
            + [Vector((g_lens[iz][-1].x, g_lens[iz][-1].y - 0.0025, g_lens[iz][-1].z)) for iz in range(1, n_z)]
            + [Vector((p.x, p.y - 0.0025, p.z)) for p in reversed(g_lens[-1][:-1])]
            + [Vector((g_lens[iz][0].x, g_lens[iz][0].y - 0.0025, g_lens[iz][0].z)) for iz in range(n_z - 2, 0, -1)]
        )
        objs.append(make_tube_along_points(f"Headlight_Perimeter_Seal_{tag}", seal_pts,
                                           radius=0.0028, segments=8, samples=len(seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # 2. Герметичный 3D-корпус фары и пыльники ламп
        g_back_shell = []
        perim = seal_pts
        for dep, shrink in [(0.008, 0.985), (0.048, 0.94), (0.145, 0.85)]:
            row_p = []
            cx = side * 0.545
            cz = 0.625
            for p in perim:
                row_p.append(Vector((cx + (p.x - cx) * shrink, p.y - dep, cz + (p.z - cz) * shrink - 0.003)))
            g_back_shell.append(row_p)
        c_rear = Vector((side * 0.545, BS.eval_front_face_y(0.545, 0.635) - 0.158, 0.635))
        g_back_shell.append([c_rear for _ in perim])
        objs.append(create_mesh_object(f"Headlight_Housing_Shell_{tag}",
                                       build_grid_bmesh(g_back_shell, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))
        xc_rear = side * 0.545
        yc_rear = BS.eval_front_face_y(0.545, 0.635) - 0.155
        for dx_cap, cname in [(-0.085, "HighBeam"), (0.075, "LowBeam")]:
            objs.append(make_cylinder(f"Headlight_DustCap_{cname}_{tag}", radius=0.032, depth=0.026,
                                      segments=20, axis="Y",
                                      location=(xc_rear + side * dx_cap, yc_rear + 0.002, 0.635),
                                      mat_name="rubber_black", col=col, parent=parent))

        # 3. Яркий зеркальный многогранный рефлектор основной фары 3B (прямоугольная двойная оптика H1 + H7!)
        g_refl_main = []
        for iz in range(n_z):
            tz = iz / (n_z - 1)
            row_r = []
            for ix in range(12):
                tx_m = ix / 11.0
                # Двойная глубокая параболическая выемка для H1 (внутри) и H7 (снаружи)
                u_cup = abs((tx_m * 2.0) % 1.0 - 0.5) * 2.0
                v_cup = abs(tz - 0.5) * 2.0
                depth_cup = 0.046 - 0.024 * min(1.0, u_cup ** 1.6 + v_cup ** 1.8)
                p = _hl_pt_3b(0.02 + 0.66 * tx_m, 0.06 + 0.88 * tz, dy_off=-depth_cup)
                row_r.append(p)
            g_refl_main.append(row_r)
        objs.append(create_mesh_object(f"Headlight_DualReflector_3B_{tag}", build_grid_bmesh(g_refl_main),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))

        # Вертикальная перегородка между секциями H1 (внутренний дальний) и H7 (наружный ближний)
        g_div_hl = [
            [_hl_pt_3b(0.35, 0.08 + 0.84 * iz / 6.0, dy_off=-0.012) for iz in range(7)],
            [_hl_pt_3b(0.35, 0.08 + 0.84 * iz / 6.0, dy_off=-0.044) for iz in range(7)],
        ]
        objs.append(create_mesh_object(f"Headlight_InnerDivider_3B_{tag}", build_grid_bmesh(g_div_hl),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=False))

        # Колпачки галогеновых ламп H1 (внутри) и H7 (снаружи) — без круглых колец 3BG!
        for x_b, cname in [(0.445, "H1_High"), (0.568, "H7_Low")]:
            yb = BS.eval_front_face_y(x_b, 0.630) - 0.022
            objs.append(make_cylinder(f"Headlight_BulbCap_{cname}_{tag}", radius=0.013, depth=0.032,
                                      segments=18, axis="Y", location=(side * x_b, yb, 0.630),
                                      mat_name="chrome", col=col, parent=parent))

        # 4. Отражатель и янтарная лампа внутри отдельного наружного углового поворотника 3B!
        g_refl_turn = [
            [_hl_pt_3b(0.74 + 0.24 * ix / 5.0, 0.08 + 0.84 * iz / 6.0, dy_off=-0.028) for ix in range(6)]
            for iz in range(7)
        ]
        objs.append(create_mesh_object(f"Headlight_CornerTurnReflector_3B_{tag}", build_grid_bmesh(g_refl_turn),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))
        p_tb = _hl_pt_3b(0.84, 0.50, dy_off=-0.018)
        bm_tb = bmesh.new()
        bmesh.ops.create_uvsphere(bm_tb, u_segments=18, v_segments=10, radius=0.016)
        objs.append(create_mesh_object(f"Headlight_CornerTurnBulb_3B_{tag}", bm_tb,
                                       mat_name="amber_bulb", col=col, parent=parent,
                                       smooth=True, location=p_tb))

    return objs


def _build_taillights_3bg(col, parent):
    """
    Классические задние фонари дорестайлингового VW Passat B5 (3B, 1998) — 1-в-1 с фото VW_Passat_B5_rear_20080818.jpg:
    - широкая прямоугольно-подушкообразная форма с ровным стыком по крышке багажника (БЕЗ полукруглого купола 3BG!);
    - 75% глубокий насыщенно-рубиново-красный стеклянный блок с горизонтальными призмами;
    - культовый БЕЛЫЙ ПРИЗМАТИЧЕСКИЙ ПРЯМОУГОЛЬНИК заднего хода в нижнем внутреннем углу;
    - характерная узкая ДЫМЧАТАЯ полоса поворотника ровно над белым ЗХ;
    - полностью герметичный чёрный корпус внутрь кузова (0 дыр при открытом багажнике!).
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        y_side_cut = -2.1465
        z_bot_tl, z_cat, z_rev, z_turn, z_top_tl = 0.560, 0.576, 0.648, 0.692, 0.914

        def _tl_surface_pt(tx, z, dy_off=0.0):
            x_in = BS.eval_taillight_3bg_in_x(z)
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

        # 1. Пять точных неперекрывающихся оптических секций заднего фонаря Passat B5 (3B)!
        def _make_tl_patch(pname, tx0, tx1, z0, z1, mat_nm, nx_p=8, nz_p=6):
            g = [
                [_tl_surface_pt(tx0 + (tx1 - tx0) * ix / (nx_p - 1), z0 + (z1 - z0) * iz / (nz_p - 1))
                 for ix in range(nx_p)]
                for iz in range(nz_p)
            ]
            return create_mesh_object(pname, build_grid_bmesh(g), mat_name=mat_nm,
                                      col=col, parent=parent, smooth=True)

        # Нижняя тонкая рубиновая полоса катафота (во всю ширину)
        objs.append(_make_tl_patch(f"Taillight_BotCataphote_3B_{tag}", 0.0, 1.0, z_bot_tl, z_cat, "taillight_red_3b", 14, 3))
        # Нижний ВНУТРЕННИЙ белый призматический прямоугольник заднего хода 3B!
        objs.append(_make_tl_patch(f"Taillight_ReverseWhite_3B_{tag}", 0.0, 0.44, z_cat, z_rev, "taillight_reverse_white_3b", 7, 5))
        # Дымчатая тёмно-янтарная полоса поворотника 3B ровно над белым ЗХ!
        objs.append(_make_tl_patch(f"Taillight_TurnSmoked_3B_{tag}", 0.0, 0.44, z_rev, z_turn, "taillight_smoked_3b", 7, 4))
        # Нижняя НАРУЖНАЯ рубиново-красная секция (огибает угол крыла!)
        objs.append(_make_tl_patch(f"Taillight_LowerOuterRed_3B_{tag}", 0.44, 1.0, z_cat, z_turn, "taillight_red_3b", 9, 6))
        # Широкая ВЕРХНЯЯ рубиново-красная секция 3B (во всю ширину!)
        objs.append(_make_tl_patch(f"Taillight_UpperRed_3B_{tag}", 0.0, 1.0, z_turn, z_top_tl, "taillight_red_3b", 14, 9))

        # Кромки для периметрального уплотнителя и замкнутого корпуса
        top_edge_pts = [_tl_surface_pt(ix / 13.0, z_top_tl) for ix in range(14)]
        bot_edge_pts = [_tl_surface_pt(ix / 13.0, z_bot_tl) for ix in range(14)]
        in_edge_pts = [_tl_surface_pt(0.0, z_bot_tl + (z_top_tl - z_bot_tl) * iz / 14.0) for iz in range(15)]
        side_edge_pts = [_tl_surface_pt(1.0, z_bot_tl + (z_top_tl - z_bot_tl) * iz / 14.0) for iz in range(15)]

        def _tl_back_pt(p, tx_frac):
            dy_in = 0.052 * (1.0 - 0.55 * (tx_frac ** 1.5))
            return Vector((p.x, p.y + dy_in, p.z))

        # Герметичные стенки корпуса фонаря 3B
        n_te = len(top_edge_pts)
        g_top_r = [top_edge_pts, [Vector((p.x, p.y + 0.012, p.z)) for p in top_edge_pts]]
        objs.append(create_mesh_object(f"Taillight_TopLensLip_{tag}", build_grid_bmesh(g_top_r),
                                       mat_name="taillight_red_3b", col=col, parent=parent, smooth=True))
        g_top_blk = [[Vector((p.x, p.y + 0.012, p.z)) for p in top_edge_pts],
                     [_tl_back_pt(p, i / (n_te - 1)) - Vector((0, 0, 0.004)) for i, p in enumerate(top_edge_pts)]]
        objs.append(create_mesh_object(f"Taillight_TopHousingCap_{tag}", build_grid_bmesh(g_top_blk),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        n_be = len(bot_edge_pts)
        g_bot = [bot_edge_pts, [_tl_back_pt(p, i / (n_be - 1)) for i, p in enumerate(bot_edge_pts)]]
        objs.append(create_mesh_object(f"Taillight_BotCap_{tag}", build_grid_bmesh(g_bot),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        g_inw = [in_edge_pts, [_tl_back_pt(p, 0.0) for p in in_edge_pts]]
        objs.append(create_mesh_object(f"Taillight_InnerWall_{tag}", build_grid_bmesh(g_inw),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

        # Периметральный чёрный резиновый уплотнитель вокруг фонаря 3B
        seal_loop = (
            [Vector((p.x, p.y + 0.002, p.z)) for p in bot_edge_pts]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in side_edge_pts[1:]]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in reversed(top_edge_pts[:-1])]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in reversed(in_edge_pts[1:-1])]
        )
        objs.append(make_tube_along_points(f"Taillight_Perimeter_Seal_{tag}", seal_loop,
                                           radius=0.0036, segments=8, samples=len(seal_loop),
                                           closed=True, mat_name="rubber_black", col=col, parent=parent))

        # Внутренние многокамерные зеркальные отражатели (белый ЗХ + дымчатый поворотник + рубиновый верх!)
        g_refl_rev = [
            [_tl_surface_pt(0.04 + 0.36 * ix / 5.0, z_cat + 0.005 + (z_rev - z_cat - 0.010) * iz / 4.0, dy_off=0.024)
             for ix in range(6)] for iz in range(5)
        ]
        objs.append(create_mesh_object(f"Taillight_ReverseReflector_3B_{tag}", build_grid_bmesh(g_refl_rev),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))
        g_refl_red = [
            [_tl_surface_pt(0.04 + 0.88 * ix / 9.0, z_turn + 0.008 + (z_top_tl - z_turn - 0.018) * iz / 6.0, dy_off=0.024)
             for ix in range(10)] for iz in range(7)
        ]
        objs.append(create_mesh_object(f"Taillight_UpperRedReflector_3B_{tag}", build_grid_bmesh(g_refl_red),
                                       mat_name="taillight_reflector_red", col=col, parent=parent, smooth=True))

        # Задняя герметичная крышка корпуса фонаря 3B
        g_back_h = [
            [_tl_back_pt(_tl_surface_pt(ix / 9.0, z_bot_tl + (z_top_tl - z_bot_tl) * iz / 10.0), ix / 9.0)
             for ix in range(10)]
            for iz in range(11)
        ]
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
