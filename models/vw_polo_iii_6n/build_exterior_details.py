# -*- coding: utf-8 -*-
"""
Детали экстерьера и оптика VW Polo III (6N, 1998) — 1-в-1 с фото 01/02/15/16/17 с Википедии:
- Классическая узкая чёрная 3-ламельная решётка радиатора 6N в тонкой окрашенной рамке + логотип VW внутри рамки;
- Передняя объёмная рамка номера WOB P6 198 с полосой DriveSim.org;
- Культовые ДВУХСОСТАВНЫЕ фары Polo 6N: рифлёное стекло H4 внутри + крупный ОТДЕЛЬНЫЙ ЯНТАРНО-ОРАНЖЕВЫЙ поворотник снаружи!;
- Культовые задние фонари Polo 6N: широкая вертикальная ОРАНЖЕВАЯ секция поворотника снаружи + рубиново-красный центр + белый ЗХ внизу внутри!;
- Открытый проём лобового стекла (БЕЗ стекла!), жабо и 2 дворника;
- Крышный световой короб 'Driving School' между люком и задней штыревой антенной Polo 6N!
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
    make_tube_along_points, add_subsurf, assign_planar_uv,
)


def _build_front_grille_and_plate(col, parent):
    """
    Классическая решётка радиатора VW Polo III (6N, 1998) — 1-в-1 с фото 02/15/16:
    - чёрная матовая 3-ламельная решётка (без хрома!);
    - тонкая белая окрашенная нижняя и боковая окантовочная рамка (фирменная деталь Polo 6N!);
    - 3D-эмблема VW по центру СТРОГО в габаритах решётки (капот прямой без выреза!);
    - передняя рамка номера WOB P6 198 с полосой DriveSim.org.
    """
    objs = []
    x_w = 0.340
    z_bot, z_top = 0.522, 0.662

    # 1. Чёрный корпус-подложка решётки (плотно до нижней кромки капота — 0 просветов!)
    g_back = []
    for iz in range(6):
        z = z_bot + (z_top - z_bot) * iz / 5.0
        row = []
        for ix in range(18):
            x = -x_w + 2.0 * x_w * ix / 17.0
            row.append(Vector((x, BS.eval_front_face_y(x, z) - 0.022, z)))
        g_back.append(row)
    objs.append(create_mesh_object("Grille_Inner_Backing_6N", build_grid_bmesh(g_back),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Фирменная белая нижняя и верхняя планки-окантовки решётки Polo 6N (1-в-1 с фото 02/15/16!)
    g_bot = []
    for dz, dy in [(0.0, -0.020), (0.0, 0.004), (0.015, 0.004), (0.015, -0.020)]:
        row = []
        for ix in range(22):
            x = -0.66 + 1.32 * ix / 21.0
            row.append(Vector((x, BS.eval_front_face_y(x, z_bot + dz) + dy, z_bot + dz)))
        g_bot.append(row)
    objs.append(create_mesh_object("Grille_WhiteLowerTrim_6N", build_grid_bmesh(g_bot, closed_u=True),
                                   mat_name="paint_candy_white", col=col, parent=parent, smooth=True))

    g_top = []
    for dz, dy in [(-0.012, -0.020), (-0.012, 0.003), (0.004, 0.002), (0.004, -0.020)]:
        row = []
        for ix in range(18):
            x = -(x_w + 0.006) + 2.0 * (x_w + 0.006) * ix / 17.0
            row.append(Vector((x, BS.eval_front_face_y(x, z_top + dz) + dy, z_top + dz)))
        g_top.append(row)
    objs.append(create_mesh_object("Grille_WhiteUpperTrim_6N", build_grid_bmesh(g_top, closed_u=True),
                                   mat_name="paint_candy_white", col=col, parent=parent, smooth=True))

    # 2. ТРИ чёрные матовые горизонтальные планки решётки Polo 6N (1-в-1 с фото 02/15/16!)
    for il, z_bar in enumerate([0.558, 0.592, 0.626]):
        for side, tag in [(-1, "L"), (1, "R")]:
            g_slat = []
            x0 = side * 0.048
            x1 = side * (x_w - 0.004)
            xs = [x0 + (x1 - x0) * k / 11.0 for k in range(12)]
            if side < 0:
                xs.reverse()
            for dz, dy in [(-0.007, -0.018), (-0.007, 0.003), (0.007, 0.001), (0.007, -0.018)]:
                row = [Vector((x, BS.eval_front_face_y(x, z_bar + dz) + dy, z_bar + dz)) for x in xs]
                g_slat.append(row)
            objs.append(create_mesh_object(f"Grille_BlackSlat_6N_{il+1}_{tag}",
                                           build_grid_bmesh(g_slat, closed_u=True),
                                           mat_name="trim_black_matte", col=col, parent=parent,
                                           smooth=True, edge_split_deg=42.0))

    # Боковые тонкие белые стойки окантовки решётки 6N (заподлицо с нижней и верхней планками!)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_sb = []
        for iz in range(6):
            z = z_bot + (z_top - z_bot) * iz / 5.0
            row = [Vector((side * (x_w + dx), BS.eval_front_face_y(x_w + dx, z) + dy, z))
                   for (dx, dy) in [(-0.006, -0.020), (-0.006, 0.003), (0.006, 0.003), (0.006, -0.020)]]
            g_sb.append(row)
        objs.append(create_mesh_object(f"Grille_SideWhiteFrame_6N_{tag}",
                                       build_grid_bmesh(g_sb, closed_v=True),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

    # 3. 3D-эмблема VW по центру решётки (СТРОГО внутри высоты решётки 6N, без выреза в капоте!)
    z_em = 0.592
    y_em = BS.eval_front_face_y(0.0, z_em) + 0.004
    dy_em = BS.eval_front_face_y(0.0, z_em + 0.04) - BS.eval_front_face_y(0.0, z_em - 0.04)
    tilt_em = -math.atan2(dy_em, 0.08)
    vw_piv = make_empty("Front_VW_Emblem_Pivot", location=(0.0, y_em, z_em),
                        rotation=(tilt_em, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_cylinder("Front_VW_Emblem_Backing", radius=0.0465, depth=0.014, segments=36,
                              axis="Y", location=(0.0, -0.005, 0.0), mat_name="gloss_black",
                              col=col, parent=vw_piv))
    objs.append(make_hollow_cylinder("Front_VW_Emblem_Ring", r_outer=0.052, r_inner=0.0455, depth=0.014,
                                     segments=36, axis="Y", location=(0.0, 0.001, 0.0),
                                     mat_name="chrome", col=col, parent=vw_piv))
    for (p1, p2) in [
        ((-0.028, 0.036), (-0.010, -0.036)), ((-0.010, -0.036), (0.000, -0.002)),
        ((0.000, -0.002), (0.010, -0.036)),  ((0.010, -0.036), (0.028, 0.036)),
        ((-0.017, 0.039), (0.000, 0.007)),   ((0.000, 0.007),  (0.017, 0.039)),
    ]:
        objs.append(make_tube_along_points("Front_VW_Emblem_Stroke",
                                           [Vector((p1[0], 0.007, p1[1])), Vector((p2[0], 0.007, p2[1]))],
                                           radius=0.0040, segments=8, samples=4,
                                           mat_name="chrome", col=col, parent=vw_piv))

    # 4. Передняя объёмная рамка номера WOB P6 198 с полосой DriveSim.org
    z_fp = 0.398
    y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.014
    dy_fp = BS.eval_front_face_y(0.0, z_fp + 0.05) - BS.eval_front_face_y(0.0, z_fp - 0.05)
    tilt_fp = -math.atan2(dy_fp, 0.10)
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, z_fp),
                         rotation=(tilt_fp, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_box("Front_License_Plate_Plinth", size=(0.510, 0.028, 0.124),
                         location=(0.0, -0.016, -0.004), bevel=0.003,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimTop", size=(0.514, 0.009, 0.008),
                         location=(0.0, 0.002, 0.057), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimL", size=(0.008, 0.009, 0.128),
                         location=(-0.254, 0.002, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimR", size=(0.008, 0.009, 0.128),
                         location=( 0.254, 0.002, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimBot", size=(0.514, 0.009, 0.018),
                         location=(0.0, 0.002, -0.062), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    g_fbot = [
        [Vector(( 0.245, 0.0068, -0.0705)), Vector((-0.245, 0.0068, -0.0705))],
        [Vector(( 0.245, 0.0068, -0.0535)), Vector((-0.245, 0.0068, -0.0535))],
    ]
    objs.append(make_conformal_decal("Front_PlateHolder_Text", g_fbot, [0.0, 1.0], [0.0, 1.0],
                                     "plate_holder_drivesim", col=col, parent=fpl_piv, flip_normal=False))
    pl_f = make_box("Front_License_Plate", size=(0.500, 0.004, 0.108),
                    location=(0.0, 0.0025, 0.0), bevel=0.001,
                    mat_name="license_plate", col=col, parent=fpl_piv)
    assign_planar_uv(pl_f.data, axis="Y", flip_x=True, flip_y=False)
    objs.append(pl_f)
    for x_sc, stag in [(-0.195, "L"), (0.195, "R")]:
        objs.append(make_cylinder(f"Front_License_Plate_Bolt_{stag}", radius=0.0032, depth=0.003,
                                  segments=12, axis="Y", location=(x_sc, 0.0052, 0.0),
                                  mat_name="chrome", col=col, parent=fpl_piv))
    return objs


def _build_headlights_polo6n(col, parent):
    """
    Культовые ДВУХСОСТАВНЫЕ фары VW Polo III (6N, 1998) — 1-в-1 с фото 02/15/16:
    - Внутренняя основная фара (u=0.00..0.67): рифлёное стекло H4 (glass_headlight_fluted) + светлый отражатель;
    - Чёткий чёрный вертикальный стык между фарой и угловым поворотником;
    - Наружный угловой блок (u=0.69..1.00): КРУПНЫЙ ЯНТАРНО-ОРАНЖЕВЫЙ поворотник (amber_turn_lens),
      плавно огибающий угол переднего крыла!
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        x_in, x_out = 0.348, 0.708
        z_bot = 0.536
        nx_m, nx_t, nz = 14, 10, 10

        def hl_pt(u, v, y_off=0.0):
            x_mag = x_in + (x_out - x_in) * u
            z_top = BS.eval_headlight_top_z(x_mag)
            z = z_bot + (z_top - z_bot) * v
            y = BS.eval_front_face_y(x_mag, z) + y_off
            if u > 0.68:
                k = (u - 0.68) / 0.32
                ang = k * math.pi * 0.5
                y_wing = min(1.665 + 0.044 * (v ** 1.15), y - 0.006)
                y = y * math.cos(ang * 0.78) + (y_wing + y_off) * (1.0 - math.cos(ang * 0.78))
                x_wing = BS.eval_body_side_x(y, z, include_wheel_flare=False) - 0.002
                x_mag = x_mag * (1.0 - 0.55 * math.sin(ang)) + x_wing * (0.55 * math.sin(ang))
            return Vector((side * x_mag, y, z))

        # 1. Основная рифлёная фара H4 (u = 0.00 .. 0.67)
        g_main = [[hl_pt(0.67 * ix / (nx_m - 1), iz / (nz - 1), y_off=0.002) for ix in range(nx_m)] for iz in range(nz)]
        if side < 0:
            g_main = [list(reversed(r)) for r in g_main]
        lo_m = create_mesh_object(f"Headlight_MainFlutedLens_6N_{tag}", build_grid_bmesh(g_main),
                                  mat_name="glass_headlight_fluted", col=col, parent=parent,
                                  smooth=True, edge_split_deg=None)
        assign_planar_uv(lo_m.data, axis="Y")
        add_subsurf(lo_m, 1, 1)
        objs.append(lo_m)

        # Светлый параболический отражатель H4 + лампа с колпачком
        g_refl = []
        for iz in range(nz):
            v = iz / (nz - 1)
            row_r = []
            for ix in range(nx_m):
                u = 0.67 * ix / (nx_m - 1)
                uc = abs((u - 0.335) / 0.335)
                vc = abs((v - 0.50) / 0.50)
                dep_c = 0.056 - 0.036 * min(1.0, (uc ** 1.6) * 0.65 + (vc ** 1.6) * 0.60)
                row_r.append(hl_pt(u, v, y_off=-max(0.012, dep_c)))
            g_refl.append(row_r)
        if side < 0:
            g_refl = [list(reversed(r)) for r in g_refl]
        objs.append(create_mesh_object(f"Headlight_ReflectorH4_6N_{tag}", build_grid_bmesh(g_refl),
                                       mat_name="headlight_crystal_chrome", col=col, parent=parent, smooth=True))
        objs.append(make_cylinder(f"HL_H4_BulbCap_6N_{tag}", radius=0.015, depth=0.042, segments=20,
                                  axis="Y", location=hl_pt(0.34, 0.50, y_off=-0.042),
                                  mat_name="headlight_crystal_chrome", col=col, parent=parent))

        # 2. КРУПНЫЙ ОТДЕЛЬНЫЙ ЯНТАРНО-ОРАНЖЕВЫЙ УГЛОВОЙ ПОВОРОТНИК Polo 6N (u = 0.685 .. 1.00)!
        g_turn = [[hl_pt(0.685 + 0.315 * ix / (nx_t - 1), iz / (nz - 1), y_off=0.0025)
                   for ix in range(nx_t)] for iz in range(nz)]
        if side < 0:
            g_turn = [list(reversed(r)) for r in g_turn]
        lo_t = create_mesh_object(f"Headlight_CornerTurnAmber_6N_{tag}",
                                  build_grid_bmesh(g_turn, flange_depth=0.008, flange_dir=(0, -1, 0)),
                                  mat_name="amber_turn_lens", col=col, parent=parent,
                                  smooth=True, edge_split_deg=None)
        assign_planar_uv(lo_t.data, axis="Y")
        add_subsurf(lo_t, 1, 1)
        objs.append(lo_t)

        # Отражатель поворотника внутри
        g_tr = [[hl_pt(0.70 + 0.28 * ix / (nx_t - 1), 0.06 + 0.88 * iz / (nz - 1), y_off=-0.026)
                 for ix in range(nx_t)] for iz in range(nz)]
        if side < 0:
            g_tr = [list(reversed(r)) for r in g_tr]
        objs.append(create_mesh_object(f"Headlight_CornerTurnReflector_6N_{tag}", build_grid_bmesh(g_tr),
                                       mat_name="headlight_crystal_chrome", col=col, parent=parent, smooth=True))

        # Чёрная вертикальная перегородка-стык между фарой H4 и оранжевым поворотником 6N!
        g_sep = [
            [hl_pt(0.678, iz / 6.0, y_off=0.001) for iz in range(7)],
            [hl_pt(0.678, iz / 6.0, y_off=-0.062) for iz in range(7)],
        ]
        objs.append(create_mesh_object(f"Headlight_TurnSeparator_6N_{tag}", build_grid_bmesh(g_sep),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        # Герметичный корпус и уплотнитель
        perim = (
            [(k / 9.0, 0.0) for k in range(10)]
            + [(1.0, k / 5.0) for k in range(1, 6)]
            + [(1.0 - k / 9.0, 1.0) for k in range(1, 10)]
            + [(0.0, 1.0 - k / 5.0) for k in range(1, 5)]
        )
        g_box = [[hl_pt(u, v, y_off=-0.004) for (u, v) in perim],
                 [hl_pt(u, v, y_off=-0.072) for (u, v) in perim]]
        objs.append(create_mesh_object(f"Headlight_HousingWalls_{tag}", build_grid_bmesh(g_box, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        g_bk = [[hl_pt(ix / 13.0, iz / (nz - 1), y_off=-0.072) for ix in range(14)] for iz in range(nz)]
        if side < 0:
            g_bk = [list(reversed(r)) for r in g_bk]
        objs.append(create_mesh_object(f"Headlight_HousingBack_{tag}", build_grid_bmesh(g_bk),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        seal_pts = [hl_pt(u, v, y_off=-0.0025) for (u, v) in perim]
        objs.append(make_tube_along_points(f"Headlight_Seal_{tag}", seal_pts, radius=0.0030, segments=6,
                                           samples=len(seal_pts), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))
    return objs


def _build_taillights_polo6n(col, parent):
    """
    Культовые ОРАНЖЕВО-КРАСНЫЕ задние фонари VW Polo III (6N, 1998) — 1-в-1 с фото 01/06/17:
    - Компактные скруглённо-трапециевидные блоки на углах кормы (Z=0.525..0.840), огибающие угол крыла;
    - НАРУЖНАЯ вертикальная секция (u=0.56..1.00 во всю высоту!): ЯНТАРНО-ОРАНЖЕВЫЙ поворотник (amber_turn_lens)!
    - ВНУТРЕННЯЯ верхне-средняя зона (u=0.00..0.55, v=0.27..1.00): рубиново-красный габарит/стоп (taillight_red)!
    - ВНУТРЕННЯЯ нижняя зона (u=0.00..0.55, v=0.00..0.26): белый прозрачный фонарь ЗХ (taillight_clear)!
    """
    objs = []
    z_bot, z_top = 0.525, 0.840

    for side, tag in [(-1, "L"), (1, "R")]:
        def tl_pt(u, v, depth_off=0.0):
            z = z_bot + (z_top - z_bot) * v
            y_side_cut = BS.eval_tl_side_cut_y(z)
            x_in = BS.eval_tailgate_width_x(z) + 0.004
            x_side = BS.eval_body_side_x(y_side_cut, z, include_wheel_flare=False)
            x_corner = max(x_in + 0.04, x_side - 0.044)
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
            return Vector((side * x_mag, y, z)) + n_out * depth_off

        # Герметичный корпус фонаря
        nu_h, nv_h = 14, 12
        g_hsg = [[tl_pt(iu / (nu_h - 1), iv / (nv_h - 1), depth_off=-0.046) for iu in range(nu_h)] for iv in range(nv_h)]
        if side > 0:
            g_hsg = [list(reversed(r)) for r in g_hsg]
        objs.append(create_mesh_object(f"Taillight_HousingBack_{tag}", build_grid_bmesh(g_hsg),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        tl_perim = (
            [(k / 11.0, 0.0) for k in range(12)]
            + [(1.0, k / 8.0) for k in range(1, 9)]
            + [(1.0 - k / 11.0, 1.0) for k in range(1, 12)]
            + [(0.0, 1.0 - k / 8.0) for k in range(1, 8)]
        )
        g_tl_walls = [
            [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim],
            [tl_pt(u, v, depth_off=-0.046) for (u, v) in tl_perim],
        ]
        objs.append(create_mesh_object(f"Taillight_HousingWalls_{tag}",
                                       build_grid_bmesh(g_tl_walls, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        seal_p = [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim]
        objs.append(make_tube_along_points(f"Taillight_Seal_{tag}", seal_p, radius=0.0034, segments=6,
                                           samples=len(seal_p), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # 3 аутентичных сектора Polo 6N: (название, u0, u1, v0, v1, lens_mat, refl_mat)
        sectors = [
            ("OuterAmberTurn", 0.565, 0.994, 0.008, 0.992, "amber_turn_lens",  "headlight_crystal_chrome"),
            ("InnerRubyRed",   0.006, 0.558, 0.275, 0.992, "taillight_red",    "taillight_reflector_red"),
            ("InnerClearRev",  0.006, 0.558, 0.008, 0.268, "taillight_clear",  "headlight_crystal_chrome"),
        ]
        for s_tag, u0, u1, v0, v1, lmat, rmat in sectors:
            g_l = [[tl_pt(u0 + (u1 - u0) * iu / 9.0, v0 + (v1 - v0) * iv / 7.0, depth_off=0.0015)
                    for iu in range(10)] for iv in range(8)]
            g_r = [[tl_pt(u0 + 0.02 + (u1 - u0 - 0.04) * iu / 7.0,
                          v0 + 0.02 + (v1 - v0 - 0.04) * iv / 5.0, depth_off=-0.020)
                    for iu in range(8)] for iv in range(6)]
            if side < 0:
                g_l = [list(reversed(r)) for r in g_l]
                g_r = [list(reversed(r)) for r in g_r]
            lo = create_mesh_object(f"Taillight_{s_tag}_Lens_6N_{tag}",
                                    build_grid_bmesh(g_l, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=lmat, col=col, parent=parent, smooth=True)
            ro = create_mesh_object(f"Taillight_{s_tag}_Reflector_6N_{tag}",
                                    build_grid_bmesh(g_r, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=rmat, col=col, parent=parent, smooth=True)
            assign_planar_uv(lo.data, axis="Y")
            assign_planar_uv(ro.data, axis="Y")
            objs.append(lo)
            objs.append(ro)

        # Вертикальная и горизонтальная внутренние перегородки
        g_vd = [[tl_pt(0.562, iv / 8.0, depth_off=-0.042) for iv in range(9)],
                [tl_pt(0.562, iv / 8.0, depth_off=-0.001) for iv in range(9)]]
        objs.append(create_mesh_object(f"Taillight_VertDivider_6N_{tag}", build_grid_bmesh(g_vd),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        g_hd = [[tl_pt(0.56 * iu / 6.0, 0.272, depth_off=-0.042) for iu in range(7)],
                [tl_pt(0.56 * iu / 6.0, 0.272, depth_off=-0.001) for iu in range(7)]]
        objs.append(create_mesh_object(f"Taillight_HorizDivider_6N_{tag}", build_grid_bmesh(g_hd),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
    return objs


def _build_cowl_wipers_windshield_seal(col, parent):
    """Открытый проём лобового стекла (БЕЗ стекла!), уплотнитель, жабо и 2 дворника Polo 6N."""
    objs = []

    ws_pts = []
    for k in range(11):
        x = -0.70 + 1.40 * k / 10.0
        y = 0.715 + 0.022 * (1.0 - (x / 0.70) ** 2)
        z = BS.eval_hood_z(x, y) - 0.006
        ws_pts.append(Vector((x, y, z)))
    for k in range(1, 9):
        t = k / 8.0
        y = 0.715 * (1.0 - t) + 0.120 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((xr - 0.034, y, zr - 0.010)))
    for k in range(1, 11):
        x = 0.556 - 1.112 * k / 10.0
        ws_pts.append(Vector((x, 0.120, BS.eval_roof_z(x, 0.120) - 0.008)))
    for k in range(1, 8):
        t = k / 8.0
        y = 0.120 * (1.0 - t) + 0.715 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((-(xr - 0.034), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_pts, radius=0.0068, segments=8,
                                       samples=len(ws_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    g_cowl = []
    for y_c, dz_c in [(0.688, -0.014), (0.730, -0.012), (0.775, -0.020)]:
        row = []
        for ix in range(16):
            x = -0.68 + 1.36 * ix / 15.0
            row.append(Vector((x, y_c, BS.eval_hood_z(x, y_c) + dz_c)))
        g_cowl.append(row)
    objs.append(create_mesh_object("Cowl_Plenum_Grille", build_grid_bmesh(g_cowl, flange_depth=0.016, flange_dir=(0, 0, -1)),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    for x_sp, x_end, y_end, w_tag in [(-0.44, -0.04, 0.715, "L"), (0.04, 0.44, 0.708, "R")]:
        z_sp = BS.eval_hood_z(x_sp, 0.725) - 0.006
        z_end = BS.eval_hood_z(x_end, y_end) + 0.002
        objs.append(make_cylinder(f"Wiper_Spindle_{w_tag}", radius=0.009, depth=0.020, segments=12,
                                  axis="Z", location=(x_sp, 0.725, z_sp + 0.004),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Wiper_Arm_{w_tag}",
            [(x_sp, 0.725, z_sp + 0.011), (0.5 * (x_sp + x_end), 0.716, 0.5 * (z_sp + z_end) + 0.014),
             (x_end, y_end, z_end + 0.007)],
            radius=0.0055, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=parent
        ))
        x_b0 = x_end + (0.21 if w_tag == "L" else 0.19)
        x_b1 = x_end - (0.11 if w_tag == "L" else 0.12)
        objs.append(make_tube_along_points(
            f"Wiper_Blade_{w_tag}",
            [(x_b0, y_end + 0.006, BS.eval_hood_z(x_b0, y_end) + 0.006),
             (x_b1, y_end - 0.004, BS.eval_hood_z(x_b1, y_end) + 0.004)],
            radius=0.006, segments=6, samples=8, mat_name="rubber_black", col=col, parent=parent
        ))
    return objs


def _build_roof_driving_school_sign_and_antenna(col, parent):
    """Крышный короб 'Driving School' во всю ширину крыши Polo 6N между люком и задней антенной!"""
    objs = []
    y_c = -0.820
    hw = 0.458
    z_roof_mid = BS.eval_roof_z(0.0, y_c)
    z_base = z_roof_mid + 0.010
    h_box = 0.140
    z_top = z_base + h_box

    for x_f, ftag in [(-0.36, "L"), (0.0, "C"), (0.36, "R")]:
        z_rf = BS.eval_roof_z(x_f, y_c)
        h_leg = max(0.015, (z_base + 0.006) - (z_rf - 0.004))
        objs.append(make_box(f"RoofSign_RubberPad_{ftag}", size=(0.100, 0.155, 0.012),
                             location=(x_f, y_c, z_rf + 0.001), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"RoofSign_FootBracket_{ftag}", size=(0.066, 0.112, h_leg),
                             location=(x_f, y_c, z_rf + h_leg * 0.5), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    objs.append(make_box("RoofSign_BasePlinth", size=(hw * 2.0 + 0.012, 0.140, 0.020),
                         location=(0.0, y_c, z_base + 0.004), bevel=0.005,
                         mat_name="roof_sign_frame_blue", col=col, parent=parent))

    prof_yz = [
        (y_c + 0.064, z_base + 0.012),
        (y_c + 0.052, z_top  - 0.015),
        (y_c + 0.034, z_top),
        (y_c - 0.034, z_top),
        (y_c - 0.052, z_top  - 0.015),
        (y_c - 0.064, z_base + 0.012),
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
        objs.append(make_box(f"RoofSign_EndCap_{tag}", size=(0.015, 0.116, h_box - 0.018),
                             location=(side * hw, y_c, z_base + h_box * 0.5 + 0.004), bevel=0.006,
                             mat_name="roof_sign_frame_blue", col=col, parent=parent))

    hw_p = hw - 0.015
    z_p0, z_p1 = z_base + 0.017, z_top - 0.015
    g_pf = [
        [Vector(( hw_p, y_c + 0.065, z_p0)), Vector((-hw_p, y_c + 0.065, z_p0))],
        [Vector(( hw_p, y_c + 0.054, z_p1)), Vector((-hw_p, y_c + 0.054, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Front", g_pf, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    g_pr = [
        [Vector((-hw_p, y_c - 0.065, z_p0)), Vector(( hw_p, y_c - 0.065, z_p0))],
        [Vector((-hw_p, y_c - 0.054, z_p1)), Vector(( hw_p, y_c - 0.054, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Rear", g_pr, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    # Задняя штыревая антенна Polo 6N на задней кромке крыши (Y=-1.36!)
    y_ant = -1.360
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.034, 0.058, 0.020),
                         location=(0.0, y_ant, z_ant + 0.007), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Roof_Antenna_Mast",
        [(0.0, y_ant - 0.006, z_ant + 0.015), (0.0, y_ant - 0.165, z_ant + 0.255)],
        radius=0.0030, segments=8, samples=8, mat_name="rubber_black", col=col, parent=parent
    ))
    return objs


def build_exterior_details(root_parent):
    """Собирает всю оптику, решётку 6N, номер, жабо, антенну и короб Driving School."""
    col = get_or_create_collection("03_Exterior_Details_Optics")
    _build_front_grille_and_plate(col, root_parent)
    _build_headlights_polo6n(col, root_parent)
    _build_taillights_polo6n(col, root_parent)
    _build_cowl_wipers_windshield_seal(col, root_parent)
    _build_roof_driving_school_sign_and_antenna(col, root_parent)
