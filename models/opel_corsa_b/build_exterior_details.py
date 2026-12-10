# -*- coding: utf-8 -*-
"""
Детали экстерьера и оптика Opel Corsa B (1997 Facelift — строго по фото 01, 02, 03, 06):
- Узкая чёрная горизонтальная прорезь-решётка между фарами с круглым центральным медальоном
  и хромированной 3D-эмблемой Opel Blitz (фото 01, 03!);
- Округлые «миндалевидные/каплевидные» фары Corsa B с рифлёным стеклом (glass_headlight_fluted),
  хромированным отражателем H4 и встроенным угловым поворотником;
- Круглые/овальные противотуманные фары (ПТФ) в углах переднего бампера 1997 Facelift;
- Передняя объёмная рамка номера GG CB 197 (Грос-Герау / Рюссельсхайм, TÜV 99) с полосой DriveSim.org;
- Вертикально-каплевидные задние фонари Corsa B (рубиновый низ + дымчато-прозрачная середина +
  красный верх, округло сужающиеся кверху — 1-в-1 с фото 02 и 06!);
- Открытый проём лобового стекла (БЕЗ стекла!), жабо, 2 дворника, короб 'Driving School' и антенна.
"""

import math
import bpy
from mathutils import Vector

import specs as S
import body_surface as BS
from build_body import make_conformal_decal
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, add_subsurf, assign_planar_uv, build_opel_blitz_3d,
)


def _build_front_grille_mask_fog_plate(col, parent):
    """
    Узнаваемый «милый» передок Opel Corsa B (1997 Facelift — фото 01, 03):
    - окрашенная белая верхняя маска под узкой решёткой и миндалевидными фарами;
    - узкая чёрная горизонтальная прорезь-решётка (3 тонких чёрных ребра) между фарами;
    - центральный круглый медальон-кружочек с хромированной 3D-эмблемой Opel Blitz;
    - круглые ПТФ в углах переднего бампера + объёмная рамка номера GG CB 197.
    """
    objs = []
    x_w = 0.304
    z_bot_mask = 0.516
    z_gr_bot, z_gr_top = 0.568, 0.634

    # 1. Окрашенная в Casablancaweiß передняя маска (между бампером Z=0.516 и решёткой/фарами)
    g_mask = []
    for iz in range(6):
        tv = iz / 5.0
        row = []
        for ix in range(26):
            x = -0.685 + 1.370 * ix / 25.0
            ax = abs(x)
            if ax <= x_w:
                z_hi = z_gr_bot + 0.004
            else:
                z_hi = BS.eval_headlight_bot_z(x) + 0.006
            z = z_bot_mask * (1.0 - tv) + z_hi * tv
            y = BS.eval_front_face_y(x, z) + 0.002
            row.append(Vector((x, y, z)))
        g_mask.append(row)
    mask_o = create_mesh_object("Front_Painted_Mask_CorsaB",
                                build_grid_bmesh(g_mask, flange_depth=0.022, flange_dir=(0, -1, 0)),
                                mat_name="paint_casablanca_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(mask_o, 1, 1)
    objs.append(mask_o)

    # Боковые окрашенные «щёчки»-перемычки между узкой решёткой и скруглёнными уголками фар (0 щелей!)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_ck = []
        for iz in range(6):
            z = z_gr_bot + (0.642 - z_gr_bot) * iz / 5.0
            row = []
            for ix in range(5):
                x_mag = (x_w - 0.006) + 0.036 * ix / 4.0
                row.append(Vector((side * x_mag, BS.eval_front_face_y(x_mag, z) - 0.004, z)))
            g_ck.append(row)
        if side < 0:
            g_ck = [list(reversed(r)) for r in g_ck]
        objs.append(create_mesh_object(f"Front_Mask_GrilleCorner_{tag}",
                                       build_grid_bmesh(g_ck, flange_depth=0.020, flange_dir=(0, -1, 0)),
                                       mat_name="paint_casablanca_white", col=col, parent=parent, smooth=True))

    # 2. УЗКАЯ ЧЁРНАЯ ГОРИЗОНТАЛЬНАЯ ПРОРЕЗЬ-РЕШЁТКА CORSA B (фото 01, 03!)
    g_back = []
    for iz in range(6):
        z = z_gr_bot + (z_gr_top - z_gr_bot) * iz / 5.0
        row = []
        for ix in range(18):
            x = -x_w + 2.0 * x_w * ix / 17.0
            row.append(Vector((x, BS.eval_front_face_y(x, z) - 0.028, z)))
        g_back.append(row)
    objs.append(create_mesh_object("Grille_Inner_Backing_CorsaB", build_grid_bmesh(g_back),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Чёрный контурный ободок прорези решётки
    gr_perim = (
        [(-x_w + 2.0 * x_w * k / 11.0, z_gr_bot) for k in range(12)]
        + [(x_w, z_gr_bot + (z_gr_top - z_gr_bot) * k / 4.0) for k in range(1, 5)]
        + [(x_w - 2.0 * x_w * k / 11.0, z_gr_top) for k in range(1, 12)]
        + [(-x_w, z_gr_top - (z_gr_top - z_gr_bot) * k / 4.0) for k in range(1, 4)]
    )
    gr_pts = [Vector((px, BS.eval_front_face_y(px, pz) - 0.002, pz)) for (px, pz) in gr_perim]
    objs.append(make_tube_along_points("Grille_Slot_BlackBezel", gr_pts, radius=0.0055, segments=8,
                                       samples=len(gr_pts), closed=True, mat_name="trim_black_matte",
                                       col=col, parent=parent))

    # 3 чётких тонких чёрных горизонтальных ребра решётки Corsa B (разделены у центрального медальона — 0 зубчиков!)
    for il, z_bar in enumerate([0.584, 0.601, 0.618]):
        for side_s, stag in [(-1, "L"), (1, "R")]:
            x0 = side_s * 0.0465
            x1 = side_s * x_w
            xs = [x0 + (x1 - x0) * k / 9.0 for k in range(10)]
            if side_s < 0:
                xs.reverse()
            g_slat = []
            for dz, dy in [(-0.0032, -0.024), (-0.0032, -0.001), (0.0032, -0.001), (0.0032, -0.024)]:
                row = [Vector((x, BS.eval_front_face_y(x, z_bar + dz) + dy, z_bar + dz)) for x in xs]
                g_slat.append(row)
            objs.append(create_mesh_object(f"Grille_BlackSlat_CorsaB_{il+1}_{stag}",
                                           build_grid_bmesh(g_slat, closed_u=True),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # 3. ЦЕНТРАЛЬНЫЙ КРУЖОЧЕК-МЕДАЛЬОН + ХРОМИРОВАННАЯ 3D-ЭМБЛЕМА OPEL BLITZ (фото 01, 03!)
    z_em = 0.602
    y_em = BS.eval_front_face_y(0.0, z_em) + 0.008
    dy_em = BS.eval_front_face_y(0.0, z_em + 0.04) - BS.eval_front_face_y(0.0, z_em - 0.04)
    tilt_em = -math.atan2(dy_em, 0.08)
    em_piv = make_empty("Front_OpelBlitz_Pivot", location=(0.0, y_em, z_em),
                        rotation=(tilt_em, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_cylinder("Front_OpelBlitz_MedallionPod", radius=0.046, depth=0.036, segments=36,
                              axis="Y", location=(0.0, -0.012, 0.0), bevel=0.006,
                              mat_name="paint_casablanca_white", col=col, parent=em_piv))
    objs.extend(build_opel_blitz_3d("Front_OpelBlitz", radius=0.038, depth=0.010,
                                    axis="Y", face_sign=1, col=col, parent=em_piv,
                                    backing=True, loc=(0.0, 0.007, 0.0)))

    # 4. КРУГЛЫЕ ПРОТИВОТУМАННЫЕ ФАРЫ (ПТФ) ПО УГЛАМ НИЖНЕЙ РЕШЁТКИ БАМПЕРА 1997 FACELIFT!
    for side, tag in [(-1, "L"), (1, "R")]:
        xf, zf = side * 0.458, 0.278
        yf = BS.eval_front_face_y(xf, zf) - 0.014
        yaw_f = side * (-0.22)
        fog_piv = make_empty(f"FogLight_Pivot_{tag}", location=(xf, yf, zf),
                             rotation=(0.0, 0.0, yaw_f), col=col, parent=parent, size=0.018)
        objs.append(make_hollow_cylinder(f"FogLight_Bezel_{tag}", r_outer=0.046, r_inner=0.036,
                                         depth=0.032, segments=26, axis="Y", location=(0.0, -0.004, 0.0),
                                         mat_name="trim_black_matte", col=col, parent=fog_piv))
        objs.append(make_cylinder(f"FogLight_Reflector_{tag}", radius=0.037, depth=0.022, segments=24,
                                  axis="Y", location=(0.0, -0.012, 0.0),
                                  mat_name="headlight_crystal_chrome", col=col, parent=fog_piv))
        objs.append(make_cylinder(f"FogLight_BulbCap_{tag}", radius=0.011, depth=0.014, segments=16,
                                  axis="Y", location=(0.0, -0.002, 0.0),
                                  mat_name="chrome", col=col, parent=fog_piv))
        flens = make_cylinder(f"FogLight_FlutedLens_{tag}", radius=0.038, depth=0.006, segments=24,
                              axis="Y", location=(0.0, 0.007, 0.0), bevel=0.002,
                              mat_name="glass_headlight_fluted", col=col, parent=fog_piv)
        assign_planar_uv(flens.data, axis="Y")
        objs.append(flens)

    # 5. Передняя объёмная рамка номера GG CB 197 с полосой DriveSim.org
    z_fp = 0.376
    y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.014
    dy_fp = BS.eval_front_face_y(0.0, z_fp + 0.05) - BS.eval_front_face_y(0.0, z_fp - 0.05)
    tilt_fp = -math.atan2(dy_fp, 0.10)
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, z_fp),
                         rotation=(tilt_fp, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_box("Front_License_Plate_Plinth", size=(0.506, 0.028, 0.122),
                         location=(0.0, -0.016, -0.004), bevel=0.003,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimTop", size=(0.510, 0.009, 0.008),
                         location=(0.0, 0.002, 0.056), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimL", size=(0.008, 0.009, 0.126),
                         location=(-0.252, 0.002, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimR", size=(0.008, 0.009, 0.126),
                         location=( 0.252, 0.002, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimBot", size=(0.510, 0.009, 0.018),
                         location=(0.0, 0.002, -0.061), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    g_fbot = [
        [Vector(( 0.242, 0.0068, -0.0695)), Vector((-0.242, 0.0068, -0.0695))],
        [Vector(( 0.242, 0.0068, -0.0525)), Vector((-0.242, 0.0068, -0.0525))],
    ]
    objs.append(make_conformal_decal("Front_PlateHolder_Text", g_fbot, [0.0, 1.0], [0.0, 1.0],
                                     "plate_holder_drivesim", col=col, parent=fpl_piv, flip_normal=False))
    pl_f = make_box("Front_License_Plate", size=(0.496, 0.004, 0.106),
                    location=(0.0, 0.0025, 0.0), bevel=0.001,
                    mat_name="license_plate", col=col, parent=fpl_piv)
    assign_planar_uv(pl_f.data, axis="Y", flip_x=True, flip_y=False)
    objs.append(pl_f)
    for x_sc, stag in [(-0.195, "L"), (0.195, "R")]:
        objs.append(make_cylinder(f"Front_License_Plate_Bolt_{stag}", radius=0.0032, depth=0.003,
                                  segments=12, axis="Y", location=(x_sc, 0.0052, 0.0),
                                  mat_name="chrome", col=col, parent=fpl_piv))
    return objs


def _build_headlights_corsa(col, parent):
    """
    Культовые округлые «миндалевидные/каплевидные» фары Opel Corsa B (фото 01, 03):
    - миндалевидный контур (eval_headlight_top_z / eval_headlight_bot_z): заострённо-округлый к решётке,
      высокий округлый купол снаружи, плавно заходящий на крыло;
    - рифлёное стекло (glass_headlight_fluted) + хромированный отражатель H4 с колпачком +
      встроенный угловой поворотник с янтарной лампой + чёрный резиновый кант по контуру!
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        x_in, x_out = 0.305, 0.675
        nx_m, nx_t, nz = 18, 10, 12

        def hl_pt(u, v, y_off=0.0):
            x_mag = x_in + (x_out - x_in) * u
            z_top = BS.eval_headlight_top_z(x_mag)
            z_bot = BS.eval_headlight_bot_z(x_mag)
            # Гарантируем ненулевую толщину кончика миндалины на самых краях
            if z_top - z_bot < 0.022:
                zm = 0.5 * (z_top + z_bot)
                z_top, z_bot = zm + 0.011, zm - 0.011
            z = z_bot + (z_top - z_bot) * v
            # Мягкая купольная выпуклость стекла фары Corsa B в центре
            bulge = 0.014 * math.sin(u * math.pi) * math.sin(v * math.pi)
            y = BS.eval_front_face_y(x_mag, z) + bulge + y_off
            if u > 0.72:
                k = (u - 0.72) / 0.28
                ang = k * math.pi * 0.5
                y_wing = min(1.635 + 0.048 * (v ** 1.10), y - 0.006)
                y = y * math.cos(ang * 0.76) + (y_wing + y_off) * (1.0 - math.cos(ang * 0.76))
                x_wing = BS.eval_body_side_x(y, z, include_wheel_flare=False) - 0.002
                x_mag = x_mag * (1.0 - 0.52 * math.sin(ang)) + x_wing * (0.52 * math.sin(ang))
            return Vector((side * x_mag, y, z))

        # 1. Рифлёное стекло основной миндалевидной фары (u = 0.00 .. 0.76)
        g_main = [[hl_pt(0.76 * ix / (nx_m - 1), iz / (nz - 1), y_off=0.003) for ix in range(nx_m)] for iz in range(nz)]
        if side < 0:
            g_main = [list(reversed(r)) for r in g_main]
        lo_m = create_mesh_object(f"Headlight_FlutedLens_CorsaB_{tag}", build_grid_bmesh(g_main),
                                  mat_name="glass_headlight_fluted", col=col, parent=parent,
                                  smooth=True, edge_split_deg=None)
        assign_planar_uv(lo_m.data, axis="Y")
        add_subsurf(lo_m, 1, 1)
        objs.append(lo_m)

        # Глубокий хромированный параболический отражатель H4 + блестящий колпачок лампы
        g_refl = []
        for iz in range(nz):
            v = iz / (nz - 1)
            row_r = []
            for ix in range(nx_m):
                u = 0.76 * ix / (nx_m - 1)
                d_c = math.hypot((u - 0.42) / 0.36, (v - 0.50) / 0.48)
                dep_c = 0.058 - 0.038 * min(1.0, d_c ** 1.50)
                row_r.append(hl_pt(u, v, y_off=-max(0.010, dep_c)))
            g_refl.append(row_r)
        if side < 0:
            g_refl = [list(reversed(r)) for r in g_refl]
        objs.append(create_mesh_object(f"Headlight_Reflector_H4_CorsaB_{tag}", build_grid_bmesh(g_refl),
                                       mat_name="headlight_crystal_chrome", col=col, parent=parent, smooth=True))
        objs.append(make_cylinder(f"HL_H4_BulbCap_CorsaB_{tag}", radius=0.018, depth=0.042, segments=22,
                                  axis="Y", location=hl_pt(0.42, 0.50, y_off=-0.036),
                                  mat_name="headlight_crystal_chrome", col=col, parent=parent))

        # 2. Встроенный угловой поворотник в наружной части миндалевидной фары (u = 0.765 .. 1.00)
        g_turn = [[hl_pt(0.765 + 0.235 * ix / (nx_t - 1), iz / (nz - 1), y_off=0.0025)
                   for ix in range(nx_t)] for iz in range(nz)]
        if side < 0:
            g_turn = [list(reversed(r)) for r in g_turn]
        lo_t = create_mesh_object(f"Headlight_TurnLens_CorsaB_{tag}",
                                  build_grid_bmesh(g_turn, flange_depth=0.006, flange_dir=(0, -1, 0)),
                                  mat_name="glass_headlight_fluted", col=col, parent=parent,
                                  smooth=True, edge_split_deg=None)
        assign_planar_uv(lo_t.data, axis="Y")
        add_subsurf(lo_t, 1, 1)
        objs.append(lo_t)

        g_tr = [[hl_pt(0.77 + 0.21 * ix / (nx_t - 1), 0.08 + 0.84 * iz / (nz - 1), y_off=-0.026)
                 for ix in range(nx_t)] for iz in range(nz)]
        if side < 0:
            g_tr = [list(reversed(r)) for r in g_tr]
        objs.append(create_mesh_object(f"Headlight_TurnReflector_CorsaB_{tag}", build_grid_bmesh(g_tr),
                                       mat_name="headlight_crystal_chrome", col=col, parent=parent, smooth=True))
        objs.append(make_cylinder(f"HL_TurnAmberBulb_CorsaB_{tag}", radius=0.012, depth=0.024, segments=16,
                                  axis="Y", location=hl_pt(0.86, 0.50, y_off=-0.022),
                                  mat_name="amber_bulb", col=col, parent=parent))

        # Внутренняя перегородка между фарой и поворотником
        g_sep = [
            [hl_pt(0.762, iz / 6.0, y_off=0.001) for iz in range(7)],
            [hl_pt(0.762, iz / 6.0, y_off=-0.060) for iz in range(7)],
        ]
        objs.append(create_mesh_object(f"Headlight_TurnSeparator_CorsaB_{tag}", build_grid_bmesh(g_sep),
                                       mat_name="headlight_crystal_chrome", col=col, parent=parent, smooth=False))

        # Герметичный корпус фары + характерный чёрный резиновый уплотнитель-ободок вокруг всей фары (фото 03!)
        perim = (
            [(k / 11.0, 0.0) for k in range(12)]
            + [(1.0, k / 5.0) for k in range(1, 6)]
            + [(1.0 - k / 11.0, 1.0) for k in range(1, 12)]
            + [(0.0, 1.0 - k / 5.0) for k in range(1, 5)]
        )
        g_box = [[hl_pt(u, v, y_off=-0.004) for (u, v) in perim],
                 [hl_pt(u, v, y_off=-0.070) for (u, v) in perim]]
        objs.append(create_mesh_object(f"Headlight_HousingWalls_{tag}", build_grid_bmesh(g_box, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        g_bk = [[hl_pt(ix / 13.0, iz / (nz - 1), y_off=-0.070) for ix in range(14)] for iz in range(nz)]
        if side < 0:
            g_bk = [list(reversed(r)) for r in g_bk]
        objs.append(create_mesh_object(f"Headlight_HousingBack_{tag}", build_grid_bmesh(g_bk),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        seal_pts = [hl_pt(u, v, y_off=-0.001) for (u, v) in perim]
        objs.append(make_tube_along_points(f"Headlight_Seal_{tag}", seal_pts, radius=0.0042, segments=8,
                                           samples=len(seal_pts), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))
    return objs


def _build_taillights_corsa(col, parent):
    """
    Узнаваемые вертикально-каплевидные («арочные») задние фонари Opel Corsa B (фото 02 и 06):
    - Внизу широкие вдоль полки бампера (Z=0.525), кверху (Z=0.856) мягко округло-каплевидно сужаются!;
    - 3 аутентичных зоны по ТЗ и фото 02/06:
      * ВЕРХ (v=0.58..0.99): рубиново-красный / чуть дымчатый купол стоп-сигнала;
      * СЕРЕДИНА (v=0.28..0.57): дымчато-прозрачная полоса (янтарно-дымчатый поворотник + прозрачно-белый ЗХ);
      * НИЗ (v=0.01..0.27): рубиново-красный световозвращатель / габарит.
    """
    objs = []
    z_bot, z_top = 0.525, 0.855

    for side, tag in [(-1, "L"), (1, "R")]:
        def tl_pt(u, v, depth_off=0.0):
            z = z_bot + (z_top - z_bot) * v
            y_side_cut = BS.eval_tl_side_cut_y(z)
            # Плавное каплевидное сужение вершины фонаря строго внутри контура заднего крыла (0 торчащих углов!)
            arch_in = 0.012 * (max(0.0, (v - 0.65) / 0.35) ** 2.0)
            x_in = BS.eval_tailgate_width_x(z) + 0.004 + arch_in
            x_side = BS.eval_body_side_x(y_side_cut, z, include_wheel_flare=False)
            x_corner = max(x_in + 0.036, x_side - 0.044)
            dome = 0.008 * math.sin(u * math.pi) * math.sin(v * math.pi)
            if u <= 0.64:
                t = u / 0.64
                x_mag = x_in + (x_corner - x_in) * t
                y = BS.eval_rear_face_y(x_mag, z)
                n_out = Vector((side * 0.24 * (t ** 1.5), -1.0, 0.0)).normalized()
            else:
                t = (u - 0.64) / 0.36
                ang = t * math.pi * 0.5
                y_c = BS.eval_rear_face_y(x_corner, z)
                x_mag = x_corner + (x_side - x_corner) * math.sin(ang)
                y = y_c + (y_side_cut - y_c) * (1.0 - math.cos(ang))
                n_out = Vector((side * math.sin(ang), -math.cos(ang), 0.0)).normalized()
            return Vector((side * x_mag, y, z)) + n_out * (depth_off + (dome if depth_off >= 0.0 else 0.0))

        # Герметичный корпус фонаря + резиновый уплотнитель
        nu_h, nv_h = 14, 12
        g_hsg = [[tl_pt(iu / (nu_h - 1), iv / (nv_h - 1), depth_off=-0.046) for iu in range(nu_h)] for iv in range(nv_h)]
        if side > 0:
            g_hsg = [list(reversed(r)) for r in g_hsg]
        objs.append(create_mesh_object(f"Taillight_HousingBack_{tag}", build_grid_bmesh(g_hsg),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        tl_perim = (
            [(k / 11.0, 0.0) for k in range(12)]
            + [(1.0, k / 9.0) for k in range(1, 10)]
            + [(1.0 - k / 11.0, 1.0) for k in range(1, 12)]
            + [(0.0, 1.0 - k / 9.0) for k in range(1, 9)]
        )
        g_tl_walls = [
            [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim],
            [tl_pt(u, v, depth_off=-0.046) for (u, v) in tl_perim],
        ]
        objs.append(create_mesh_object(f"Taillight_HousingWalls_{tag}",
                                       build_grid_bmesh(g_tl_walls, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        seal_p = [tl_pt(u, v, depth_off=-0.0015) for (u, v) in tl_perim]
        objs.append(make_tube_along_points(f"Taillight_Seal_{tag}", seal_p, radius=0.0038, segments=6,
                                           samples=len(seal_p), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # Аутентичные секции заднего фонаря Corsa B (фото 02 и 06!):
        # рубиновый низ + дымчато-прозрачная середина (поворотник + белый ЗХ) + красный верх!
        sectors = [
            ("TopRubyBrake",     0.006, 0.994, 0.585, 0.992, "taillight_red",    "taillight_reflector_red"),
            ("MidSmokedTurn",    0.006, 0.994, 0.430, 0.578, "taillight_smoked", "amber_bulb"),
            ("MidClearReverse",  0.006, 0.994, 0.282, 0.424, "taillight_clear",  "headlight_crystal_chrome"),
            ("BotRubyTail",      0.006, 0.994, 0.008, 0.275, "taillight_red",    "taillight_reflector_red"),
        ]
        for s_tag, u0, u1, v0, v1, lmat, rmat in sectors:
            g_l = [[tl_pt(u0 + (u1 - u0) * iu / 11.0, v0 + (v1 - v0) * iv / 6.0, depth_off=0.0018)
                    for iu in range(12)] for iv in range(7)]
            g_r = [[tl_pt(u0 + 0.02 + (u1 - u0 - 0.04) * iu / 9.0,
                          v0 + 0.02 + (v1 - v0 - 0.04) * iv / 4.0, depth_off=-0.020)
                    for iu in range(10)] for iv in range(5)]
            if side < 0:
                g_l = [list(reversed(r)) for r in g_l]
                g_r = [list(reversed(r)) for r in g_r]
            lo = create_mesh_object(f"Taillight_{s_tag}_Lens_CorsaB_{tag}",
                                    build_grid_bmesh(g_l, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=lmat, col=col, parent=parent, smooth=True)
            ro = create_mesh_object(f"Taillight_{s_tag}_Reflector_CorsaB_{tag}",
                                    build_grid_bmesh(g_r, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=rmat, col=col, parent=parent, smooth=True)
            assign_planar_uv(lo.data, axis="Y")
            assign_planar_uv(ro.data, axis="Y")
            objs.append(lo)
            objs.append(ro)

        for v_div, dtag in [(0.278, "Low"), (0.427, "Mid"), (0.582, "High")]:
            g_hd = [[tl_pt(iu / 10.0, v_div, depth_off=-0.042) for iu in range(11)],
                    [tl_pt(iu / 10.0, v_div, depth_off=-0.001) for iu in range(11)]]
            objs.append(create_mesh_object(f"Taillight_HorizDivider_CorsaB_{dtag}_{tag}", build_grid_bmesh(g_hd),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
    return objs


def _build_cowl_wipers_windshield_seal(col, parent):
    """Открытый проём лобового стекла (БЕЗ стекла!), уплотнитель, жабо и 2 дворника Corsa B."""
    objs = []

    ws_pts = []
    for k in range(11):
        x = -0.68 + 1.36 * k / 10.0
        y = 0.695 + 0.022 * (1.0 - (x / 0.68) ** 2)
        z = BS.eval_hood_z(x, y) - 0.006
        ws_pts.append(Vector((x, y, z)))
    for k in range(1, 9):
        t = k / 8.0
        y = 0.695 * (1.0 - t) + 0.105 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((xr - 0.034, y, zr - 0.010)))
    for k in range(1, 11):
        x = 0.538 - 1.076 * k / 10.0
        ws_pts.append(Vector((x, 0.105, BS.eval_roof_z(x, 0.105) - 0.008)))
    for k in range(1, 8):
        t = k / 8.0
        y = 0.105 * (1.0 - t) + 0.695 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((-(xr - 0.034), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_pts, radius=0.0068, segments=8,
                                       samples=len(ws_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    g_cowl = []
    for y_c, dz_c in [(0.668, -0.014), (0.710, -0.012), (0.755, -0.020)]:
        row = []
        for ix in range(16):
            x = -0.66 + 1.32 * ix / 15.0
            row.append(Vector((x, y_c, BS.eval_hood_z(x, y_c) + dz_c)))
        g_cowl.append(row)
    objs.append(create_mesh_object("Cowl_Plenum_Grille", build_grid_bmesh(g_cowl, flange_depth=0.016, flange_dir=(0, 0, -1)),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    for x_sp, x_end, y_end, w_tag in [(-0.42, -0.04, 0.695, "L"), (0.04, 0.42, 0.688, "R")]:
        z_sp = BS.eval_hood_z(x_sp, 0.705) - 0.006
        z_end = BS.eval_hood_z(x_end, y_end) + 0.002
        objs.append(make_cylinder(f"Wiper_Spindle_{w_tag}", radius=0.009, depth=0.020, segments=12,
                                  axis="Z", location=(x_sp, 0.705, z_sp + 0.004),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Wiper_Arm_{w_tag}",
            [(x_sp, 0.705, z_sp + 0.011), (0.5 * (x_sp + x_end), 0.696, 0.5 * (z_sp + z_end) + 0.014),
             (x_end, y_end, z_end + 0.007)],
            radius=0.0055, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=parent
        ))
        x_b0 = x_end + (0.20 if w_tag == "L" else 0.18)
        x_b1 = x_end - (0.11 if w_tag == "L" else 0.12)
        objs.append(make_tube_along_points(
            f"Wiper_Blade_{w_tag}",
            [(x_b0, y_end + 0.006, BS.eval_hood_z(x_b0, y_end) + 0.006),
             (x_b1, y_end - 0.004, BS.eval_hood_z(x_b1, y_end) + 0.004)],
            radius=0.006, segments=6, samples=8, mat_name="rubber_black", col=col, parent=parent
        ))
    return objs


def _build_roof_driving_school_sign_and_antenna(col, parent):
    """Крышный короб 'Driving School' между люком и задней антенной Opel Corsa B!"""
    objs = []
    y_c = -0.840
    hw = 0.440
    z_roof_mid = BS.eval_roof_z(0.0, y_c)
    z_base = z_roof_mid + 0.010
    h_box = 0.138
    z_top = z_base + h_box

    for x_f, ftag in [(-0.34, "L"), (0.0, "C"), (0.34, "R")]:
        z_rf = BS.eval_roof_z(x_f, y_c)
        h_leg = max(0.015, (z_base + 0.006) - (z_rf - 0.004))
        objs.append(make_box(f"RoofSign_RubberPad_{ftag}", size=(0.096, 0.150, 0.012),
                             location=(x_f, y_c, z_rf + 0.001), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"RoofSign_FootBracket_{ftag}", size=(0.064, 0.110, h_leg),
                             location=(x_f, y_c, z_rf + h_leg * 0.5), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    objs.append(make_box("RoofSign_BasePlinth", size=(hw * 2.0 + 0.012, 0.138, 0.020),
                         location=(0.0, y_c, z_base + 0.004), bevel=0.005,
                         mat_name="roof_sign_frame_blue", col=col, parent=parent))

    prof_yz = [
        (y_c + 0.062, z_base + 0.012),
        (y_c + 0.050, z_top  - 0.015),
        (y_c + 0.032, z_top),
        (y_c - 0.032, z_top),
        (y_c - 0.050, z_top  - 0.015),
        (y_c - 0.062, z_base + 0.012),
    ]
    g_body = []
    for ix, x_val in enumerate([-hw - 0.004, -hw + 0.012, 0.0, hw - 0.012, hw + 0.004]):
        sc = 0.88 if ix in (0, 4) else 1.0
        zc_m = 0.5 * (z_base + z_top)
        row = [Vector((x_val, y_c + (py - y_c) * sc, zc_m + (pz - zc_m) * sc)) for (py, pz) in prof_yz]
        g_body.append(row)
    objs.append(create_mesh_object("RoofSign_FrameHousing", build_grid_bmesh(g_body, closed_v=True),
                                   mat_name="roof_sign_frame_blue", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"RoofSign_EndCap_{tag}", size=(0.015, 0.114, h_box - 0.018),
                             location=(side * hw, y_c, z_base + h_box * 0.5 + 0.004), bevel=0.006,
                             mat_name="roof_sign_frame_blue", col=col, parent=parent))

    hw_p = hw - 0.015
    z_p0, z_p1 = z_base + 0.017, z_top - 0.015
    g_pf = [
        [Vector(( hw_p, y_c + 0.063, z_p0)), Vector((-hw_p, y_c + 0.063, z_p0))],
        [Vector(( hw_p, y_c + 0.052, z_p1)), Vector((-hw_p, y_c + 0.052, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Front", g_pf, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    g_pr = [
        [Vector((-hw_p, y_c - 0.063, z_p0)), Vector(( hw_p, y_c - 0.063, z_p0))],
        [Vector((-hw_p, y_c - 0.052, z_p1)), Vector(( hw_p, y_c - 0.052, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Rear", g_pr, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    # Задняя наклонная штыревая антенна Opel Corsa B (фото 02 и 06!)
    y_ant = -1.390
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.034, 0.058, 0.020),
                         location=(0.0, y_ant, z_ant + 0.007), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Roof_Antenna_Mast",
        [(0.0, y_ant - 0.006, z_ant + 0.015), (0.0, y_ant - 0.160, z_ant + 0.255)],
        radius=0.0030, segments=8, samples=8, mat_name="rubber_black", col=col, parent=parent
    ))
    return objs


def build_exterior_details(root_parent):
    """Собирает всю оптику Corsa B, узкую решётку с Opel Blitz, ПТФ, номер, жабо, антенну и короб Driving School."""
    col = get_or_create_collection("03_Exterior_Details_Optics")
    _build_front_grille_mask_fog_plate(col, root_parent)
    _build_headlights_corsa(col, root_parent)
    _build_taillights_corsa(col, root_parent)
    _build_cowl_wipers_windshield_seal(col, root_parent)
    _build_roof_driving_school_sign_and_antenna(col, root_parent)
