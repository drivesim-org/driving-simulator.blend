# -*- coding: utf-8 -*-
"""
Культовые детали экстерьера Mercedes-Benz S-Class W140 (1996–1998 Facelift) · S 500:
1. Передний штутгартский еврономер S W1 498 (TÜV 00) в 4-сторонней рамке DriveSim.org;
2. Большие прямоугольные рифлёные фары W140 с внутренней противотуманкой, ксеноновым/галогенным
   рефлектором, БЕЛЫМИ прозрачными угловыми поворотниками (1996–1998 Facelift!) и знаменитыми
   маленькими ДВОРНИКАМИ-ОМЫВАТЕЛЯМИ ФАР на нижней кромке (физически закреплены, 0 floating!);
3. Широкие монументальные ребристые двухцветные задние фонари W140 (трапеция с объёмными
   горизонтальными рёбрами Mercedes: рубиновый низ + дымчато-белая верхняя секция поворотников и ЗХ!);
4. Чистые проёмы лобового и заднего стёкол БЕЗ СТЁКОЛ (резиновые уплотнители, 3-й стоп-сигнал,
   жабо, ДВА синхронных дворника с асимметричным правым поводком W140, задняя антенна и
   световой короб 'Driving School' на крыше между люком и антенной!).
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


def _build_front_license_plate(col, parent):
    """Передний штутгартский госномер S W1 498 (TÜV 00) в 4-сторонней рамке DriveSim.org на переднем бампере W140."""
    objs = []
    y_fp = BS.eval_front_face_y(0.0, 0.456) + 0.017
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, 0.456),
                         col=col, parent=parent, size=0.02)
    objs.append(make_box("Front_License_Plate_Backing", size=(0.532, 0.022, 0.132),
                         location=(0.0, -0.011, -0.005), bevel=0.002,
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


def _build_headlights_w140_with_wipers(col, parent):
    """
    БОЛЬШИЕ ПРЯМОУГОЛЬНЫЕ РИФЛЁНЫЕ ФАРЫ MERCEDES-BENZ W140 (1996–1998 FACELIFT, фото 04!):
    - Основная прямоугольная стеклянная рифлёная фара (|X| = 0.378 .. 0.715, Z = 0.586 .. 0.772)
      с внутренней противотуманной секцией (ближе к решётке) и большой основной секцией ближнего/дальнего света;
    - БЕЛЫЙ прозрачный угловой поворотник (1996–1998 Facelift!) заворачивающий на переднее крыло (|X| = 0.717 .. крыло);
    - ЗНАМЕНИТЫЕ МАЛЕНЬКИЕ ДВОРНИКИ-ОМЫВАТЕЛИ ФАР W140 (ось утоплена внутрь белой подфарной планки,
      рычаг + резиновая щётка плотно прилегают к рифлёному стеклу фары -> 0 floating!).
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        n_z = 10
        g_main = []
        g_turn = []

        for iz in range(n_z):
            tz = iz / (n_z - 1)
            row_m = []
            for ix in range(15):
                tx = ix / 14.0
                x_in = 0.376 + 0.014 * tz  # Лёгкий трапециевидный стык с вертикальной решёткой W140!
                ax = x_in * (1.0 - tx) + 0.715 * tx
                z_bot = BS.eval_headlight_bot_z(ax)
                z_top = BS.eval_headlight_top_z(ax)
                z = z_bot * (1.0 - tz) + z_top * tz
                y = BS.eval_front_face_y(ax, z) + 0.012
                row_m.append(Vector((side * ax, y, z)))
            g_main.append(row_m)

            # БЕЛЫЙ прозрачный угловой поворотник W140 1996–1998 (плавно уходит в вырез переднего крыла Y=2.115..2.145!)
            y_cut = 2.115 + (2.145 - 2.115) * (tz ** 1.12)
            z_out_bot = BS.eval_headlight_bot_z(0.790)
            z_out_top = BS.eval_z_belt(y_cut) - 0.003
            z_out = z_out_bot * (1.0 - tz) + z_out_top * tz
            x_out_lim = BS.eval_body_side_x(y_cut, z_out, include_wheel_flare=False) - 0.001
            row_t = []
            for ix in range(9):
                u = ix / 8.0
                if u <= 0.55:
                    u1 = u / 0.55
                    x_cor = min(0.788, x_out_lim - 0.022)
                    ax = 0.717 * (1.0 - u1) + x_cor * u1
                    z = BS.eval_headlight_bot_z(ax) * (1.0 - tz) + BS.eval_headlight_top_z(ax) * tz
                    y = BS.eval_front_face_y(ax, z) + 0.012
                else:
                    u2 = (u - 0.55) / 0.45
                    x_cor = min(0.788, x_out_lim - 0.022)
                    z_c = BS.eval_headlight_bot_z(x_cor) * (1.0 - tz) + BS.eval_headlight_top_z(x_cor) * tz
                    y_c = BS.eval_front_face_y(x_cor, z_c) + 0.012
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

        hl_lens = create_mesh_object(f"Headlight_MainLens_W140_{tag}", build_grid_bmesh(g_main_o),
                                     mat_name="glass_headlight_fluted", col=col, parent=parent, smooth=True)
        assign_planar_uv(hl_lens.data, axis="Y")
        objs.append(hl_lens)

        turn_lens = create_mesh_object(f"Headlight_WhiteCornerTurn_{tag}", build_grid_bmesh(g_turn_o),
                                       mat_name="glass_turn_clear", col=col, parent=parent, smooth=True)
        assign_planar_uv(turn_lens.data, axis="Y")
        objs.append(turn_lens)

        # Вертикальный чёрный разделительный уплотнитель между фарой и белым угловым поворотником
        div_pts = [Vector((g_main[iz][-1].x, g_main[iz][-1].y - 0.001, g_main[iz][-1].z)) for iz in range(n_z)]
        objs.append(make_tube_along_points(f"Headlight_TurnDivider_{tag}", div_pts, radius=0.0032,
                                           segments=8, samples=n_z, mat_name="rubber_black", col=col, parent=parent))

        # Периметральный резиновый уплотнитель и замкнутый чёрный корпус фары
        g_full = [g_main[iz] + g_turn[iz][1:] for iz in range(n_z)]
        seal_pts = (
            [Vector((p.x, p.y - 0.0025, p.z)) for p in g_full[0]]
            + [Vector((g_full[iz][-1].x, g_full[iz][-1].y - 0.0025, g_full[iz][-1].z)) for iz in range(1, n_z)]
            + [Vector((p.x, p.y - 0.0025, p.z)) for p in reversed(g_full[-1][:-1])]
            + [Vector((g_full[iz][0].x, g_full[iz][0].y - 0.0025, g_full[iz][0].z)) for iz in range(n_z - 2, 0, -1)]
        )
        objs.append(make_tube_along_points(f"Headlight_Perimeter_Seal_{tag}", seal_pts,
                                           radius=0.0034, segments=8, samples=len(seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        g_back = []
        cx_h, cz_h = side * 0.595, 0.680
        for dep, shrink in [(0.008, 0.985), (0.052, 0.94), (0.155, 0.84)]:
            g_back.append([Vector((cx_h + (p.x - cx_h) * shrink, p.y - dep, cz_h + (p.z - cz_h) * shrink - 0.002))
                           for p in seal_pts])
        c_rear = Vector((cx_h, BS.eval_front_face_y(0.595, 0.680) - 0.165, cz_h))
        g_back.append([c_rear for _ in seal_pts])
        objs.append(create_mesh_object(f"Headlight_Housing_Shell_{tag}",
                                       build_grid_bmesh(g_back, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Задние пыльники доступа к лампам
        yc_rear = BS.eval_front_face_y(0.595, 0.680) - 0.162
        for dx_cap, cname in [(-0.095, "FogBeam"), (0.072, "XenonMain")]:
            objs.append(make_cylinder(f"Headlight_DustCap_{cname}_{tag}", radius=0.036, depth=0.026,
                                      segments=20, axis="Y",
                                      location=(cx_h + side * dx_cap, yc_rear + 0.002, 0.680),
                                      mat_name="rubber_black", col=col, parent=parent))

        # Светло-хромированный внутренний прямоугольный отражатель W140 (2 секции: ПТФ внутри + большой рефлектор снаружи!)
        g_refl = []
        for iz in range(n_z):
            row_r = []
            for ix in range(len(g_main[0])):
                p = g_main[iz][ix]
                pz = p.z + (0.006 if iz == 0 else (-0.006 if iz == n_z - 1 else 0.0))
                row_r.append(Vector((p.x, p.y - 0.052, pz)))
            g_refl.append(row_r)
        objs.append(create_mesh_object(f"Headlight_InnerReflector_Back_{tag}", build_grid_bmesh(g_refl),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))

        # Внутренняя перегородка между ПТФ (внутренний отсек |X|=0.38..0.49) и основным светом (|X|=0.49..0.71)
        y_sep = BS.eval_front_face_y(0.495, 0.680) - 0.024
        objs.append(make_box(f"Headlight_FogMain_Divider_{tag}", size=(0.012, 0.068, 0.165),
                             location=(side * 0.495, y_sep, 0.680), bevel=0.002,
                             mat_name="headlight_dark_chrome", col=col, parent=parent))

        # 1) Внутренняя противотуманная фара H3 (ближе к решётке, |X| = 0.438, открытая вперёд чаша!)
        x_fog, z_fog = side * 0.438, 0.678
        y_fog = BS.eval_front_face_y(abs(x_fog), z_fog) - 0.028
        objs.append(make_cylinder(f"Headlight_FogReflectorCup_{tag}", radius=0.046, r_top=0.018, depth=0.056,
                                  segments=24, axis="Y", location=(x_fog, y_fog - 0.010, z_fog),
                                  cap_ends=False, mat_name="mirror_chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Headlight_FogBulb_{tag}", radius=0.012, depth=0.030, segments=16,
                                  axis="Y", location=(x_fog, y_fog - 0.006, z_fog),
                                  mat_name="xenon_bulb", col=col, parent=parent))

        # 2) Главный большой параболический ксеноновый/галогенный отражатель W140 (|X| = 0.605, открыт вперёд!)
        x_lo, z_lo = side * 0.605, 0.680
        y_lo = BS.eval_front_face_y(abs(x_lo), z_lo) - 0.030
        objs.append(make_cylinder(f"Headlight_MainReflectorCup_{tag}", radius=0.074, r_top=0.030, depth=0.068,
                                  segments=32, axis="Y", location=(x_lo, y_lo - 0.014, z_lo),
                                  cap_ends=False, mat_name="mirror_chrome", col=col, parent=parent))
        objs.append(make_hollow_cylinder(f"Headlight_MainShroudRing_{tag}", r_outer=0.076, r_inner=0.066,
                                         depth=0.016, segments=32, axis="Y",
                                         location=(x_lo, y_lo + 0.016, z_lo),
                                         mat_name="chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Headlight_XenonBulbCap_{tag}", radius=0.016, depth=0.038, segments=18,
                                  axis="Y", location=(x_lo, y_lo - 0.002, z_lo),
                                  mat_name="xenon_bulb", col=col, parent=parent))

        # 3) Отражатель, патрон и янтарная лампа внутри белого углового поворотника (|X| = 0.755)
        x_tu, z_tu = side * 0.755, 0.676
        y_tu = BS.eval_front_face_y(abs(x_tu), z_tu) - 0.028
        objs.append(make_cylinder(f"Headlight_CornerTurn_Reflector_{tag}", radius=0.038, r_top=0.015, depth=0.052,
                                  segments=20, axis="Y", location=(x_tu, y_tu - 0.012, z_tu),
                                  rotation=(0.0, 0.0, -side * 0.35), cap_ends=False, mat_name="mirror_chrome",
                                  col=col, parent=parent))
        # Патрон лампы поворотника, физически соединяющий лампу, отражатель и корпус фары (0 floating!)
        objs.append(make_cylinder(f"Headlight_CornerTurn_BulbSocket_{tag}", radius=0.018, depth=0.110,
                                  segments=16, axis="Y", location=(x_tu - side * 0.012, y_tu - 0.044, z_tu),
                                  rotation=(0.0, 0.0, -side * 0.35), mat_name="trim_black_matte",
                                  col=col, parent=parent))
        bm_tb = bmesh.new()
        bmesh.ops.create_uvsphere(bm_tb, u_segments=18, v_segments=12, radius=0.017)
        objs.append(create_mesh_object(f"Headlight_CornerTurn_AmberBulb_{tag}", bm_tb,
                                       mat_name="amber_bulb", col=col, parent=parent,
                                       smooth=True, location=(x_tu, y_tu + 0.002, z_tu)))

        # 4) ЗНАМЕНИТЫЕ ДВОРНИКИ-ОМЫВАТЕЛИ ФАР MERCEDES-BENZ W140 (строго 0 floating!)
        # Ось-вал выходит прямо ИЗ белой подфарной планки Front_UnderHeadlight_Strip (Z = 0.575)!
        x_wp_piv = side * 0.422
        z_wp_piv = 0.576
        y_wp_piv = BS.eval_front_face_y(abs(x_wp_piv), z_wp_piv) + 0.006
        # Вал уходит на 22 мм внутрь подфарной планки и выступает вперёд к головке поводка
        objs.append(make_cylinder(f"HeadlightWiper_Spindle_{tag}", radius=0.0065, depth=0.036,
                                  segments=14, axis="Y", location=(x_wp_piv, y_wp_piv + 0.002, z_wp_piv),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_cylinder(f"HeadlightWiper_Cap_{tag}", radius=0.010, depth=0.014,
                                  segments=14, axis="Y", location=(x_wp_piv, y_wp_piv + 0.018, z_wp_piv),
                                  bevel=0.002, mat_name="trim_black_matte", col=col, parent=parent))
        # Поводок дворника фары (от оси у решётки X=±0.422 наружу вдоль нижней кромки стекла фары до X=±0.635!)
        x_wp_mid = side * 0.530
        x_wp_tip = side * 0.650
        y_wp_mid = BS.eval_front_face_y(abs(x_wp_mid), 0.606) + 0.022
        y_wp_tip = BS.eval_front_face_y(abs(x_wp_tip), 0.614) + 0.019
        objs.append(make_tube_along_points(
            f"HeadlightWiper_Arm_{tag}",
            [(x_wp_piv, y_wp_piv + 0.020, z_wp_piv + 0.002),
             (side * 0.455, y_wp_piv + 0.023, 0.598),
             (x_wp_mid, y_wp_mid, 0.606),
             (x_wp_tip, y_wp_tip, 0.612)],
            radius=0.0042, segments=8, samples=12, mat_name="trim_black_matte", col=col, parent=parent
        ))
        # Резиновая щёточка омывателя фары (прилегает плотно к рифлёному стеклу фары!)
        x_bl0, x_bl1 = side * 0.485, side * 0.662
        y_bl0 = BS.eval_front_face_y(abs(x_bl0), 0.604) + 0.014
        y_bl1 = BS.eval_front_face_y(abs(x_bl1), 0.612) + 0.014
        objs.append(make_tube_along_points(
            f"HeadlightWiper_Blade_{tag}",
            [(x_bl0, y_bl0, 0.604), (x_wp_mid, y_wp_mid - 0.006, 0.608), (x_bl1, y_bl1, 0.612)],
            radius=0.0052, segments=6, samples=8, mat_name="rubber_black", col=col, parent=parent
        ))
        # Парковочный упор-ограничитель щётки на нижней кромке фары (прикреплён к подфарной планке!)
        x_st = side * 0.640
        y_st = BS.eval_front_face_y(abs(x_st), 0.584) + 0.012
        objs.append(make_box(f"HeadlightWiper_ParkStop_{tag}", size=(0.018, 0.022, 0.022),
                             location=(x_st, y_st, 0.590), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=parent))

    return objs


def _build_taillights_w140_ribbed(col, parent):
    """
    МОНУМЕНТАЛЬНЫЕ РЕБРИСТЫЕ ДВУХЦВЕТНЫЕ ЗАДНИЕ ФОНАРИ MERCEDES-BENZ W140 (1996–1998 Facelift, фото 05 и 01!):
    - Классическая трапеция W140 (широкая внизу у бампера, сужается к крышке багажника наверх!);
    - Насыщенный рубиново-красный низ (Z = 0.580 .. 0.728) + БЕЛАЯ / ДЫМЧАТАЯ верхняя секция
      поворотников и заднего хода (Z = 0.728 .. 0.855);
    - НАСТОЯЩИЕ 3D ГОРИЗОНТАЛЬНЫЕ ГРЯЗЕОТВОДЯЩИЕ РЁБРА MERCEDES по всей поверхности фонаря!
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        y_side_cut = -2.455
        z_bot_tl, z_mid_tl, z_top_tl = 0.580, 0.728, 0.855

        def _tl_surface_pt(tx, z, dy_off=0.0, add_ribs=False):
            x_in = BS.eval_taillight_w140_in_x(z)
            z_belt_cut = BS.eval_z_belt(y_side_cut)
            x_side = BS.eval_body_side_x(y_side_cut, min(z, z_belt_cut), include_wheel_flare=False) - 0.001
            x_corner = max(x_in + 0.05, x_side - 0.036)
            # Знаменитые глубокие горизонтальные рёбра Mercedes-Benz W140 (7 рёбер по высоте фонаря!)
            rib_dy = 0.0
            if add_ribs:
                frac_z = (z - z_bot_tl) / max(0.01, z_top_tl - z_bot_tl)
                rib_dy = -0.0042 * (0.5 + 0.5 * math.cos(frac_z * 2.0 * math.pi * 7.0))
            if tx <= 0.72:
                u = tx / 0.72
                ax = x_in * (1.0 - u) + x_corner * u
                y = BS.eval_rear_face_y(ax, z) - 0.006 + dy_off + rib_dy
            else:
                u = (tx - 0.72) / 0.28
                y_c = BS.eval_rear_face_y(x_corner, z) - 0.006 + dy_off + rib_dy
                ax = x_corner * (1.0 - u) + x_side * u
                y = y_c * (1.0 - u ** 1.15) + (y_side_cut + dy_off * 0.3) * (u ** 1.15)
            return Vector((side * ax, y, z))

        sections = [
            ("LowerRuby",        z_bot_tl, z_mid_tl, "taillight_red",          15),
            ("UpperSmokedWhite", z_mid_tl, z_top_tl, "taillight_smoked_white", 13),
        ]
        top_edge_pts, bot_edge_pts, in_edge_pts, side_edge_pts = [], [], [], []
        for s_tag, z0, z1, mat, n_vz in sections:
            g_tl = []
            for iz in range(n_vz):
                tz = iz / (n_vz - 1)
                z = z0 * (1.0 - tz) + z1 * tz
                row = [_tl_surface_pt(ix / 15.0, z, dy_off=0.0, add_ribs=(0 < iz < n_vz - 1)) for ix in range(16)]
                g_tl.append(row)
                if s_tag == "UpperSmokedWhite" and iz == n_vz - 1:
                    top_edge_pts = row
                if s_tag == "LowerRuby" and iz == 0:
                    bot_edge_pts = row
                in_edge_pts.append(row[0])
                side_edge_pts.append(row[-1])
            if side < 0:
                g_tl_o = [list(reversed(r)) for r in g_tl]
            else:
                g_tl_o = g_tl
            tl_o = create_mesh_object(f"Taillight_{s_tag}_{tag}", build_grid_bmesh(g_tl_o),
                                      mat_name=mat, col=col, parent=parent, smooth=True, edge_split_deg=55.0)
            assign_planar_uv(tl_o.data, axis="Y")
            objs.append(tl_o)

        def _tl_back_pt(p, tx_frac):
            dy_in = 0.062 * (1.0 - 0.55 * (tx_frac ** 1.5))
            return Vector((p.x, p.y + dy_in, p.z))

        # Замкнутый чёрный корпус + резиновый уплотнитель по периметру фонаря
        if top_edge_pts:
            n_te = len(top_edge_pts)
            objs.append(create_mesh_object(f"Taillight_TopCap_{tag}",
                                           build_grid_bmesh([top_edge_pts, [_tl_back_pt(p, i / (n_te - 1)) for i, p in enumerate(top_edge_pts)]]),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        if bot_edge_pts:
            n_be = len(bot_edge_pts)
            objs.append(create_mesh_object(f"Taillight_BotCap_{tag}",
                                           build_grid_bmesh([bot_edge_pts, [_tl_back_pt(p, i / (n_be - 1)) for i, p in enumerate(bot_edge_pts)]]),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        objs.append(create_mesh_object(f"Taillight_InnerWall_{tag}",
                                       build_grid_bmesh([in_edge_pts, [_tl_back_pt(p, 0.0) for p in in_edge_pts]]),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

        seal_loop = (
            [Vector((p.x, p.y + 0.002, p.z)) for p in bot_edge_pts]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in side_edge_pts[1:]]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in reversed(top_edge_pts[:-1])]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in reversed(in_edge_pts[1:-1])]
        )
        objs.append(make_tube_along_points(f"Taillight_Perimeter_Seal_{tag}", seal_loop,
                                           radius=0.0038, segments=8, samples=len(seal_loop),
                                           closed=True, mat_name="rubber_black", col=col, parent=parent))

        # Внутренние световые камеры и отражатели (рубин внизу + хром-отражатель с янтарной лампой сверху!)
        g_red_bk = [[_tl_surface_pt(0.03 + 0.90 * ix / 11.0, z_bot_tl + 0.008 + (z_mid_tl - z_bot_tl - 0.012) * iz / 6.0, dy_off=0.036)
                     for ix in range(12)] for iz in range(7)]
        objs.append(create_mesh_object(f"Taillight_RubyReflector_{tag}", build_grid_bmesh(g_red_bk),
                                       mat_name="taillight_reflector_red", col=col, parent=parent, smooth=True))
        g_clr_bk = [[_tl_surface_pt(0.03 + 0.90 * ix / 11.0, z_mid_tl + 0.006 + (z_top_tl - z_mid_tl - 0.010) * iz / 4.0, dy_off=0.036)
                     for ix in range(12)] for iz in range(5)]
        objs.append(create_mesh_object(f"Taillight_SmokedWhiteReflector_{tag}", build_grid_bmesh(g_clr_bk),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))

        # Внутренняя хромовая полка-разделитель между рубиновым низом и дымчато-белым верхом
        g_div = [
            [_tl_surface_pt(0.02 + 0.94 * ix / 11.0, z_mid_tl, dy_off=0.004) for ix in range(12)],
            [_tl_surface_pt(0.02 + 0.94 * ix / 11.0, z_mid_tl, dy_off=0.038) for ix in range(12)],
        ]
        objs.append(create_mesh_object(f"Taillight_MidDivider_{tag}", build_grid_bmesh(g_div),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        # Задняя герметичная стенка корпуса фонаря
        g_bh = [[_tl_back_pt(_tl_surface_pt(ix / 9.0, z_bot_tl + (z_top_tl - z_bot_tl) * iz / 10.0), ix / 9.0)
                 for ix in range(10)] for iz in range(11)]
        objs.append(create_mesh_object(f"Taillight_Housing_{tag}", build_grid_bmesh(g_bh),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    return objs


def _build_windshields_wipers_antenna_roofsign(col, parent):
    """
    Чистые проёмы лобового и заднего стёкол БЕЗ СТЁКОЛ (резиновые и хромовые окантовки),
    3-й стоп-сигнал, жабо, ДВА синхронных дворника W140 с асимметричным правым поводком,
    задняя антенна на крыше и световой короб 'Driving School' между люком и антенной!
    """
    objs = []

    # 1. Уплотнитель проёма лобового стекла (Y = 0.945 .. 0.215) + тонкий хром-кант по верху!
    ws_ring = []
    for k in range(10):
        x = -0.820 + 1.640 * k / 9.0
        ws_ring.append(Vector((x, 0.945, BS.eval_roof_z(x, 0.945) - 0.008)))
    for k in range(1, 14):
        y = 0.945 + (0.215 - 0.945) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_ring.append(Vector((xr - 0.048, y, zr - 0.010)))
    for k in range(1, 10):
        x = 0.625 - 1.250 * k / 9.0
        ws_ring.append(Vector((x, 0.215, BS.eval_roof_z(x, 0.215) - 0.008)))
    for k in range(1, 13):
        y = 0.215 + (0.945 - 0.215) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_ring.append(Vector((-(xr - 0.048), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_ring, radius=0.0070, segments=8,
                                       samples=len(ws_ring), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Уплотнитель проёма заднего стекла (Y = -0.985 .. -1.775)
    rw_ring = []
    for k in range(10):
        x = -0.628 + 1.256 * k / 9.0
        rw_ring.append(Vector((x, -0.985, BS.eval_roof_z(x, -0.985) - 0.006)))
    for k in range(1, 14):
        y = -0.985 + (-1.772 - (-0.985)) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        rw_ring.append(Vector((xr - 0.038, y, zr - 0.006)))
    for k in range(1, 10):
        x = 0.805 - 1.610 * k / 9.0
        rw_ring.append(Vector((x, -1.772, BS.eval_roof_z(x, -1.772) - 0.004)))
    for k in range(1, 13):
        y = -1.772 + (-0.985 - (-1.772)) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        rw_ring.append(Vector((-(xr - 0.038), y, zr - 0.006)))
    objs.append(make_tube_along_points("RearWindow_Opening_Seal", rw_ring, radius=0.0070, segments=8,
                                       samples=len(rw_ring), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # Третий стоп-сигнал на задней полке салона W140
    objs.append(make_box("Third_Brake_Light", size=(0.31, 0.044, 0.028),
                         location=(0.0, -1.685, 0.968), bevel=0.004,
                         mat_name="badge_red", col=col, parent=parent))

    # 3. Пластиковое жабо под лобовым стеклом + ДВА МОЩНЫХ СИНХРОННЫХ ДВОРНИКА W140
    #    (в отличие от W202/W210 на W140 стояли ДВА дворника с асимметричным параллелограммным правым поводком!)
    g_cowl = []
    for iy, y in enumerate([0.935, 0.975, 1.028]):
        row = [Vector((-0.80 + 1.60 * ix / 15.0, y, BS.eval_roof_z(-0.80 + 1.60 * ix / 15.0, 0.945) - 0.028 - iy * 0.008))
               for ix in range(16)]
        g_cowl.append(row)
    objs.append(create_mesh_object("Windshield_Cowl_Grille", build_grid_bmesh(g_cowl),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # 3a. Левый водительский дворник (классический прямой мощный поводок Mercedes)
    x_lp, x_lt = -0.10, -0.74
    z_lc = BS.eval_roof_z(x_lp, 0.945) - 0.030
    z_lp = BS.eval_roof_z(x_lp, 0.940) + 0.003
    z_lt = BS.eval_roof_z(x_lt, 0.885) + 0.006
    objs.append(make_cylinder("Wiper_Spindle_Driver", radius=0.0095, depth=(z_lp - z_lc) + 0.014,
                              segments=12, axis="Z", location=(x_lp, 0.950, 0.5 * (z_lp + z_lc)),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points("Wiper_Arm_Driver",
                                       [(x_lp, 0.950, z_lp), (0.5 * (x_lp + x_lt), 0.915, 0.5 * (z_lp + z_lt) + 0.008),
                                        (x_lt, 0.892, z_lt)],
                                       radius=0.0065, segments=8, samples=12,
                                       mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points("Wiper_Blade_Driver",
                                       [(x_lt + 0.28, 0.910, z_lp + 0.006), (x_lt - 0.02, 0.888, z_lt)],
                                       radius=0.0075, segments=6, samples=8,
                                       mat_name="rubber_black", col=col, parent=parent))

    # 3b. Правый пассажирский дворник W140 с ФИРМЕННЫМ АСИММЕТРИЧНЫМ ДВУХЗВЕННЫМ ПОВОДКОМ (2 оси-рычага!)
    x_rp1, x_rp2, x_rt = 0.56, 0.65, 0.02
    z_rc = BS.eval_roof_z(x_rp1, 0.945) - 0.030
    z_rp = BS.eval_roof_z(x_rp1, 0.940) + 0.004
    z_rt = BS.eval_roof_z(x_rt, 0.885) + 0.007
    objs.append(make_cylinder("Wiper_Spindle_PassengerMain", radius=0.010, depth=(z_rp - z_rc) + 0.014,
                              segments=12, axis="Z", location=(x_rp1, 0.950, 0.5 * (z_rp + z_rc)),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Wiper_Spindle_PassengerAux", radius=0.0075, depth=(z_rp - z_rc) + 0.014,
                              segments=12, axis="Z", location=(x_rp2, 0.952, 0.5 * (z_rp + z_rc)),
                              mat_name="trim_black_matte", col=col, parent=parent))
    # Главный изогнутый поводок + вспомогательная параллелограммная тяга W140!
    objs.append(make_tube_along_points("Wiper_Arm_PassengerMain",
                                       [(x_rp1, 0.950, z_rp), (0.34, 0.910, 0.5 * (z_rp + z_rt) + 0.012),
                                        (x_rt, 0.892, z_rt)],
                                       radius=0.0065, segments=8, samples=12,
                                       mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points("Wiper_Arm_PassengerParallelLink",
                                       [(x_rp2, 0.952, z_rp + 0.002), (0.42, 0.922, 0.5 * (z_rp + z_rt) + 0.010),
                                        (0.24, 0.902, z_rt + 0.004)],
                                       radius=0.0045, segments=8, samples=10,
                                       mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points("Wiper_Blade_Passenger",
                                       [(x_rt + 0.30, 0.912, z_rp + 0.006), (x_rt - 0.02, 0.888, z_rt)],
                                       radius=0.0075, segments=6, samples=8,
                                       mat_name="rubber_black", col=col, parent=parent))

    # 4. Задняя телефонная антенна Mercedes-Benz на крыше у заднего стекла (Y = -0.900!)
    y_ant = -0.900
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.036, 0.068, 0.022),
                         location=(0.0, y_ant, z_ant + 0.008), bevel=0.007,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Roof_Antenna_Mast", radius=0.0052, r_top=0.0030, depth=0.095, segments=14,
                              axis="Z", location=(0.0, y_ant - 0.012, z_ant + 0.058),
                              rotation=(0.24, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent))

    # 5. Крышный световой короб автошколы "Driving School" между люком (-0.362) и антенной (-0.900) -> Y = -0.635!
    y_sign = -0.635
    xr_s, _, _ = BS.eval_greenhouse_rail(y_sign)
    hw_sign = xr_s - 0.058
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
    _build_front_license_plate(col, root_parent)
    _build_headlights_w140_with_wipers(col, root_parent)
    _build_taillights_w140_ribbed(col, root_parent)
    _build_windshields_wipers_antenna_roofsign(col, root_parent)
