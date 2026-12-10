# -*- coding: utf-8 -*-
"""
Узнаваемые детали экстерьера Opel Omega B (1999 Facelift / B2) · 2.5 V6 ECOTEC:
1. Большие хрустальные прозрачные ксеноновые фары Facelift 1999 (фото 04!):
   - Гладкое прозрачное стекло, яркая зеркально-хромированная многосекционная маска отражателей,
     линзованный ксеноновый прожектор ближнего света, параболический отражатель дальнего света H7
     и интегрированный угловой поворотник с янтарной лампой PY21W;
2. Широкие округлённо-прямоугольные 2-секционные задние фонари Facelift 1999 (фото 05!, крыльевые секции):
   - Рубиново-красный низ + средняя белая/дымчатая хрустальная полоса (поворотник) + рубиновый верх,
     идеально сопряжённые с внутренними секциями на крышке багажника!
3. Чистые проёмы лобового и заднего стёкол БЕЗ СТЁКОЛ (резиновые окантовки, 3-й стоп-сигнал,
   жабо, 2 дворника, короткая задняя антенна и световой короб 'Driving School' между люком и антенной!).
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
)
from build_body import _make_conformal_decal


def _build_headlights_omega_b2(col, parent):
    """
    БОЛЬШИЕ ХРУСТАЛЬНЫЕ ПРОЗРАЧНЫЕ КСЕНОНОВЫЕ ФАРЫ OPEL OMEGA B2 (1999 FACELIFT, ФОТО 04!):
    - Внутренняя кромка точно повторяет наклон трапециевидной решётки радиатора BS.eval_headlight_in_x(z);
    - Наружная кромка плавно заворачивает в вырез переднего крыла (Y = 2.018 .. 2.055);
    - Внутри: зеркально-хромированный отражатель дальнего света (внутри), крупный линзованный
      ксеноновый прожектор ближнего света в центре-снаружи с хромированным кольцом и голубоватой линзой,
      и интегрированный хрустальный угловой поворотник с янтарной лампой PY21W!
    - Полностью герметичный чёрный корпус с резиновыми пыльниками сзади.
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        n_z = 10
        g_main = []
        g_turn = []

        for iz in range(n_z):
            tz = iz / (n_z - 1)
            row_m = []
            for ix in range(26):
                tx = ix / 25.0
                z_est = 0.562 * (1.0 - tz) + 0.692 * tz
                x_in = BS.eval_headlight_in_x(z_est)
                ax = x_in * (1.0 - tx) + 0.655 * tx
                z_bot = BS.eval_headlight_bot_z(ax)
                z_top = BS.eval_headlight_top_z(ax)
                z = z_bot * (1.0 - tz) + z_top * tz
                y = BS.eval_front_face_y(ax, z) + 0.003
                row_m.append(Vector((side * ax, y, z)))
            g_main.append(row_m)

            # Интегрированный хрустальный поворотник (плавно заворачивает в вырез переднего крыла заподлицо!)
            y_cut = 2.018 + (2.055 - 2.018) * (tz ** 1.12)
            z_out_bot = BS.eval_headlight_bot_z(0.735)
            z_out_top = BS.eval_z_belt(y_cut) - 0.011
            z_out = z_out_bot * (1.0 - tz) + z_out_top * tz
            x_out_lim = BS.eval_body_side_x(y_cut, z_out, include_wheel_flare=False) - 0.004
            row_t = []
            for ix in range(9):
                u = ix / 8.0
                x_cor = min(0.722, x_out_lim - 0.022)
                if u <= 0.55:
                    u1 = u / 0.55
                    ax = 0.655 * (1.0 - u1) + x_cor * u1
                    z = BS.eval_headlight_bot_z(ax) * (1.0 - tz) + BS.eval_headlight_top_z(ax) * tz
                    y = BS.eval_front_face_y(ax, z) + 0.003
                else:
                    u2 = (u - 0.55) / 0.45
                    z_c = BS.eval_headlight_bot_z(x_cor) * (1.0 - tz) + BS.eval_headlight_top_z(x_cor) * tz
                    y_c = BS.eval_front_face_y(x_cor, z_c) + 0.003
                    ax = x_cor * (1.0 - u2) + x_out_lim * u2
                    z = z_c * (1.0 - u2) + z_out * u2
                    y = y_c * (1.0 - u2) + min(y_cut - 0.002, y_c - 0.006) * u2
                row_t.append(Vector((side * ax, y, z)))
            g_turn.append(row_t)

        # Единый бесшовный контур всей хрустальной фары Facelift 1999 (фото 04: единый прозрачный поликарбонат!)
        g_full = [g_main[iz] + g_turn[iz][1:] for iz in range(n_z)]
        g_full_o = [list(reversed(r)) for r in g_full] if side < 0 else g_full
        objs.append(create_mesh_object(f"Headlight_MainLens_{tag}", build_grid_bmesh(g_full_o),
                                       mat_name="glass_headlight", col=col, parent=parent, smooth=True))

        # Единый периметр всей фары для уплотнителя и герметичного корпуса
        seal_pts = (
            [Vector((p.x, p.y - 0.0025, p.z)) for p in g_full[0]]
            + [Vector((g_full[iz][-1].x, g_full[iz][-1].y - 0.0025, g_full[iz][-1].z)) for iz in range(1, n_z)]
            + [Vector((p.x, p.y - 0.0025, p.z)) for p in reversed(g_full[-1][:-1])]
            + [Vector((g_full[iz][0].x, g_full[iz][0].y - 0.0025, g_full[iz][0].z)) for iz in range(n_z - 2, 0, -1)]
        )
        objs.append(make_tube_along_points(f"Headlight_Perimeter_Seal_{tag}", seal_pts,
                                           radius=0.0030, segments=8, samples=len(seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Герметичный чёрный корпус фары (14 см вглубь!)
        g_back = []
        cx_h, cz_h = side * 0.545, 0.635
        for dep, shrink in [(0.008, 0.985), (0.048, 0.94), (0.145, 0.84)]:
            g_back.append([Vector((cx_h + (p.x - cx_h) * shrink, p.y - dep, cz_h + (p.z - cz_h) * shrink - 0.002))
                           for p in seal_pts])
        c_rear = Vector((cx_h, BS.eval_front_face_y(0.545, 0.635) - 0.155, cz_h))
        g_back.append([c_rear for _ in seal_pts])
        objs.append(create_mesh_object(f"Headlight_Housing_Shell_{tag}",
                                       build_grid_bmesh(g_back, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        for dx_cap, cname in [(-0.080, "HighBeam"), (0.062, "Xenon")]:
            x_cap = cx_h + side * dx_cap
            yc_cap = BS.eval_front_face_y(abs(x_cap), 0.635) - 0.145
            objs.append(make_cylinder(f"Headlight_DustCap_{cname}_{tag}", radius=0.034, depth=0.042,
                                      segments=20, axis="Y",
                                      location=(x_cap, yc_cap, 0.635),
                                      mat_name="rubber_black", col=col, parent=parent))

        # Единая хрустально-хромированная внутренняя маска фары по всей ширине (включая секцию поворотника, 0 шва!)
        g_mask = []
        n_full_x = len(g_full[0])
        for iz in range(n_z):
            row_m = []
            for ix in range(n_full_x):
                p = g_full[iz][ix]
                pz = p.z + (0.006 if iz == 0 else (-0.006 if iz == n_z - 1 else 0.0))
                tx_f = ix / (n_full_x - 1)
                dep_m = 0.062 * (1.0 - 0.45 * (tx_f ** 2.2))
                row_m.append(Vector((p.x * (1.0 - 0.015 * tx_f), p.y - dep_m, pz)))
            g_mask.append(row_m)
        g_mask_o = [list(reversed(r)) for r in g_mask] if side < 0 else g_mask
        objs.append(create_mesh_object(f"Headlight_ChromeBezel_{tag}", build_grid_bmesh(g_mask_o),
                                       mat_name="alloy_silver", col=col, parent=parent, smooth=True))

        # 1. Внутренний отражатель дальнего света H7 (ближе к трапециевидной решётке!)
        x_hi, z_hi = side * 0.438, 0.628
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
        objs.append(create_mesh_object(f"Headlight_HighBeam_Reflector_{tag}", build_grid_bmesh(g_par, closed_v=True),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))
        objs.append(make_hollow_cylinder(f"Headlight_HighBeam_Ring_{tag}", r_outer=0.056, r_inner=0.047,
                                         depth=0.020, segments=32, axis="Y",
                                         location=(x_hi, y_hi + 0.003, z_hi),
                                         rotation=(0.0, 0.0, -side * 0.14), mat_name="chrome",
                                         col=col, parent=parent))
        objs.append(make_cylinder(f"Headlight_HighBeam_BulbCap_{tag}", radius=0.012, depth=0.036,
                                  segments=16, axis="Y", location=(x_hi, y_hi - 0.014, z_hi),
                                  mat_name="chrome", col=col, parent=parent))

        # 2. Крупный линзованный КСЕНОНОВЫЙ ПРОЖЕКТОР ближнего света Omega B2 (фото 04: ярко выраженная круглая линза!)
        x_lo, z_lo = side * 0.572, 0.634
        y_lo = BS.eval_front_face_y(abs(x_lo), z_lo) - 0.026
        objs.append(make_hollow_cylinder(f"Headlight_Xenon_OuterRing_{tag}", r_outer=0.058, r_inner=0.047,
                                         depth=0.026, segments=36, axis="Y",
                                         location=(x_lo, y_lo + 0.002, z_lo),
                                         rotation=(0.0, 0.0, -side * 0.18), mat_name="chrome",
                                         col=col, parent=parent))
        objs.append(make_hollow_cylinder(f"Headlight_Xenon_Shroud_{tag}", r_outer=0.048, r_inner=0.033,
                                         depth=0.032, segments=32, axis="Y",
                                         location=(x_lo, y_lo - 0.006, z_lo),
                                         rotation=(0.0, 0.0, -side * 0.18), mat_name="mirror_chrome",
                                         col=col, parent=parent))
        bm_pr = bmesh.new()
        bmesh.ops.create_uvsphere(bm_pr, u_segments=24, v_segments=14, radius=0.033)
        bmesh.ops.scale(bm_pr, vec=(1.0, 0.58, 1.0), verts=bm_pr.verts)
        objs.append(create_mesh_object(f"Headlight_Xenon_ProjectorLens_{tag}", bm_pr,
                                       mat_name="projector_lens", col=col, parent=parent,
                                       smooth=True, location=(x_lo, y_lo + 0.009, z_lo)))

        # 3. Интегрированный угловой поворотник (зеркальный отражатель + янтарная лампа PY21W!)
        x_tu, z_tu = side * 0.706, 0.654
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


def _build_taillights_omega_b2(col, parent):
    """
    ШИРОКИЕ ОКРУГЛЁННО-ПРЯМОУГОЛЬНЫЕ 2-СЕКЦИОННЫЕ ЗАДНИЕ ФОНАРИ OPEL OMEGA B2 (1999 FACELIFT, ФОТО 05!):
    Наружные крыльевые секции (Z = 0.652 .. 0.850, идеально сопряжены с внутренними на крышке багажника!):
    - Нижняя рубиново-красная секция (0.652 .. 0.764): габариты и стоп-сигнал с призматическим отражателем;
    - Средняя белая/дымчатая хрустальная полоса (0.764 .. 0.824): поворотник с янтарной лампой;
    - Верхняя рубиново-красная полоса (0.824 .. 0.850): фирменная верхняя рубиновая кайма!
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        y_side_cut = -2.322
        z_bot_tl, z_mid1_tl, z_mid2_tl, z_top_tl = 0.652, 0.764, 0.824, 0.850

        def _tl_surface_pt(tx, z, dy_off=0.0):
            x_in = BS.eval_taillight_omega_in_x(z)
            z_belt_cut = BS.eval_z_belt(y_side_cut)
            x_side = BS.eval_body_side_x(y_side_cut, min(z, z_belt_cut), include_wheel_flare=False) - 0.001
            x_corner = max(x_in + 0.04, x_side - 0.036)
            if tx <= 0.68:
                u = tx / 0.68
                ax = x_in * (1.0 - u) + x_corner * u
                y = BS.eval_rear_face_y(ax, z) - 0.005 + dy_off
            else:
                u = (tx - 0.68) / 0.32
                y_c = BS.eval_rear_face_y(x_corner, z) - 0.005 + dy_off
                ax = x_corner * (1.0 - u) + x_side * u
                y = y_c * (1.0 - u ** 1.15) + (y_side_cut + dy_off * 0.3) * (u ** 1.15)
            return Vector((side * ax, y, z))

        sections = [
            ("LowerRuby",  z_bot_tl,  z_mid1_tl, "taillight_red"),
            ("MidCrystal", z_mid1_tl, z_mid2_tl, "taillight_clear_smoked"),
            ("UpperRuby",  z_mid2_tl, z_top_tl,  "taillight_red"),
        ]
        top_edge_pts, bot_edge_pts, in_edge_pts, side_edge_pts = [], [], [], []
        for s_tag, z0, z1, mat in sections:
            g_tl = []
            for iz in range(5):
                tz = iz / 4.0
                z = z0 * (1.0 - tz) + z1 * tz
                row = [_tl_surface_pt(ix / 13.0, z, dy_off=0.0) for ix in range(14)]
                g_tl.append(row)
                if s_tag == "UpperRuby" and iz == 4:
                    top_edge_pts = row
                if s_tag == "LowerRuby" and iz == 0:
                    bot_edge_pts = row
                in_edge_pts.append(row[0])
                side_edge_pts.append(row[-1])
            g_tl_o = [list(reversed(r)) for r in g_tl] if side < 0 else g_tl
            objs.append(create_mesh_object(f"Taillight_{s_tag}_{tag}", build_grid_bmesh(g_tl_o),
                                           mat_name=mat, col=col, parent=parent, smooth=True))

        def _tl_back_pt(p, tx_frac):
            dy_in = 0.056 * (1.0 - 0.55 * (tx_frac ** 1.5))
            return Vector((p.x, p.y + dy_in, p.z))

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

        # Внутренние оптические отражатели (рубиновый низ + хромовая хрустальная середина + рубиновый верх!)
        for r_nm, z0, z1, m_ref in [
            ("LowerRuby",  z_bot_tl + 0.005,  z_mid1_tl - 0.004, "taillight_reflector_red"),
            ("MidCrystal", z_mid1_tl + 0.004, z_mid2_tl - 0.004, "mirror_chrome"),
            ("UpperRuby",  z_mid2_tl + 0.003, z_top_tl - 0.004,  "taillight_reflector_red"),
        ]:
            g_ref = [[_tl_surface_pt(0.03 + 0.90 * ix / 11.0, z0 + (z1 - z0) * iz / 4.0, dy_off=0.025)
                      for ix in range(12)] for iz in range(5)]
            if side < 0:
                g_ref = [list(reversed(r)) for r in g_ref]
            objs.append(create_mesh_object(f"Taillight_{r_nm}Reflector_{tag}", build_grid_bmesh(g_ref),
                                           mat_name=m_ref, col=col, parent=parent, smooth=True))

        # Горизонтальные оптические разделители и рёбра
        for z_sh, s_nm in [(z_mid1_tl, "DivBot"), (z_mid2_tl, "DivTop"), (0.688, "Rib1"), (0.726, "Rib2")]:
            g_sh = [
                [_tl_surface_pt(0.02 + 0.94 * ix / 11.0, z_sh, dy_off=0.008) for ix in range(12)],
                [_tl_surface_pt(0.02 + 0.94 * ix / 11.0, z_sh, dy_off=0.028) for ix in range(12)],
            ]
            if side < 0:
                g_sh = [list(reversed(r)) for r in g_sh]
            objs.append(create_mesh_object(f"Taillight_OpticShelf_{s_nm}_{tag}", build_grid_bmesh(g_sh),
                                           mat_name="mirror_chrome" if "Div" in s_nm else "taillight_reflector_red",
                                           col=col, parent=parent, smooth=False))

        # Янтарная лампа поворотника в средней хрустальной полосе + 2 лампы стоп/габарит в рубиновом низу!
        ang_tl = side * 0.22
        xm_t = side * 0.695
        ym_t = BS.eval_rear_face_y(abs(xm_t), 0.794) + 0.015
        objs.append(make_cylinder(f"Taillight_TurnBulb_{tag}", radius=0.014, depth=0.018,
                                  segments=18, axis="Y", location=(xm_t, ym_t, 0.794),
                                  rotation=(0.0, 0.0, ang_tl), mat_name="amber_bulb",
                                  col=col, parent=parent))
        for ax_b, btag in [(0.620, "BrakeIn"), (0.720, "BrakeOut")]:
            yb = BS.eval_rear_face_y(ax_b, 0.708) + 0.015
            objs.append(make_cylinder(f"Taillight_{btag}_Bulb_{tag}", radius=0.014, depth=0.018,
                                      segments=18, axis="Y", location=(side * ax_b, yb, 0.708),
                                      rotation=(0.0, 0.0, ang_tl), mat_name="chrome",
                                      col=col, parent=parent))

        # Задняя герметичная стенка корпуса фонаря
        g_bh = [[_tl_back_pt(_tl_surface_pt(ix / 9.0, z_bot_tl + (z_top_tl - z_bot_tl) * iz / 10.0), ix / 9.0)
                 for ix in range(10)] for iz in range(11)]
        if side < 0:
            g_bh = [list(reversed(r)) for r in g_bh]
        objs.append(create_mesh_object(f"Taillight_Housing_{tag}", build_grid_bmesh(g_bh),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    return objs


def _build_windshields_wipers_antenna_roofsign(col, parent):
    """
    Полностью БЕЗ СТЁКОЛ (чистые проёмы с уплотнителями), 3-й стоп-сигнал, жабо,
    2 дворника, короткая задняя антенна и световой короб 'Driving School' между люком и антенной!
    """
    objs = []

    # 1. Резиновый уплотнитель проёма лобового стекла (Y = 0.815 .. 0.130)
    ws_ring = []
    for k in range(10):
        x = -0.745 + 1.490 * k / 9.0
        ws_ring.append(Vector((x, 0.815, BS.eval_roof_z(x, 0.815) - 0.008)))
    for k in range(1, 14):
        y = 0.815 + (0.130 - 0.815) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_ring.append(Vector((xr - 0.046, y, zr - 0.010)))
    for k in range(1, 10):
        x = 0.574 - 1.148 * k / 9.0
        ws_ring.append(Vector((x, 0.130, BS.eval_roof_z(x, 0.130) - 0.008)))
    for k in range(1, 13):
        y = 0.130 + (0.815 - 0.130) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_ring.append(Vector((-(xr - 0.046), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_ring, radius=0.0065, segments=8,
                                       samples=len(ws_ring), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Резиновый уплотнитель проёма заднего стекла (Y = -0.955 .. -1.712)
    rw_ring = []
    for k in range(10):
        x = -0.585 + 1.170 * k / 9.0
        rw_ring.append(Vector((x, -0.955, BS.eval_roof_z(x, -0.955) - 0.006)))
    for k in range(1, 14):
        y = -0.955 + (-1.710 - (-0.955)) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        rw_ring.append(Vector((xr - 0.036, y, zr - 0.006)))
    for k in range(1, 10):
        x = 0.738 - 1.476 * k / 9.0
        rw_ring.append(Vector((x, -1.710, BS.eval_roof_z(x, -1.710) - 0.004)))
    for k in range(1, 13):
        y = -1.710 + (-0.955 - (-1.710)) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        rw_ring.append(Vector((-(xr - 0.036), y, zr - 0.006)))
    objs.append(make_tube_along_points("RearWindow_Opening_Seal", rw_ring, radius=0.0065, segments=8,
                                       samples=len(rw_ring), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # Третий стоп-сигнал на задней полке салона
    objs.append(make_box("Third_Brake_Light", size=(0.30, 0.044, 0.026),
                         location=(0.0, -1.605, 0.948), bevel=0.004,
                         mat_name="badge_red", col=col, parent=parent))

    # 3. Пластиковое жабо под лобовым стеклом + 2 дворника Opel Omega B2
    g_cowl = []
    for iy, y in enumerate([0.805, 0.845, 0.898]):
        row = [Vector((-0.74 + 1.48 * ix / 15.0, y, BS.eval_roof_z(-0.74 + 1.48 * ix / 15.0, 0.815) - 0.028 - iy * 0.008))
               for ix in range(16)]
        g_cowl.append(row)
    objs.append(create_mesh_object("Windshield_Cowl_Grille", build_grid_bmesh(g_cowl),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    for (x_piv, x_tip, tag) in [(-0.08, -0.65, "Driver"), (0.55, 0.02, "Passenger")]:
        z_cowl = BS.eval_roof_z(x_piv, 0.815) - 0.030
        z_p = BS.eval_roof_z(x_piv, 0.810) + 0.002
        z_t = BS.eval_roof_z(x_tip, 0.755) + 0.005
        objs.append(make_cylinder(f"Wiper_Spindle_{tag}", radius=0.009, depth=(z_p - z_cowl) + 0.012,
                                  segments=12, axis="Z", location=(x_piv, 0.820, 0.5 * (z_p + z_cowl)),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_tube_along_points(f"Wiper_Arm_{tag}",
                                           [(x_piv, 0.820, z_p), (0.5 * (x_piv + x_tip), 0.785, 0.5 * (z_p + z_t) + 0.006),
                                            (x_tip, 0.765, z_t)],
                                           radius=0.006, segments=8, samples=12,
                                           mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_tube_along_points(f"Wiper_Blade_{tag}",
                                           [(x_tip + 0.24, 0.782, z_p + 0.005), (x_tip - 0.02, 0.760, z_t)],
                                           radius=0.007, segments=6, samples=8,
                                           mat_name="rubber_black", col=col, parent=parent))

    # 4. Штатная наклонная задняя крышная антенна Opel Omega B2 у заднего стекла (Y = -0.865)
    y_ant = -0.865
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.036, 0.068, 0.022),
                         location=(0.0, y_ant, z_ant + 0.009), bevel=0.007,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Roof_Antenna_Mast", radius=0.0050, r_top=0.0026, depth=0.145, segments=14,
                              axis="Z", location=(0.0, y_ant - 0.026, z_ant + 0.078),
                              rotation=(0.42, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent))

    # 5. Крышный световой короб автошколы "Driving School" между люком (-0.362) и антенной (-0.865) -> Y = -0.615!
    y_sign = -0.615
    xr_s, _, _ = BS.eval_greenhouse_rail(y_sign)
    hw_sign = xr_s - 0.054
    z_roof_c = BS.eval_roof_z(0.0, y_sign)
    z_box_bot = z_roof_c + 0.020
    z_box_top = z_box_bot + 0.175

    for side_m, mtag in [(-1, "L"), (1, "R")]:
        xm = side_m * (hw_sign - 0.090)
        zm_roof = BS.eval_roof_z(xm, y_sign)
        h_foot = (z_box_bot - zm_roof) + 0.012
        objs.append(make_box(f"Roof_DrivingSchool_Mount_{mtag}", size=(0.132, 0.145, h_foot),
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
    _build_headlights_omega_b2(col, root_parent)
    _build_taillights_omega_b2(col, root_parent)
    _build_windshields_wipers_antenna_roofsign(col, root_parent)
