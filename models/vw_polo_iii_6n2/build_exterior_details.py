# -*- coding: utf-8 -*-
"""
Детали экстерьера и оптика VW Polo III GP (6N2, 2000) — 1-в-1 с фото 11 и 12 с Википедии:
- Широкая 4-ламельная решётка радиатора 6N2 (4 тонкие окрашенные белые ламели на чёрном фоне!) + крупный логотип VW,
  верхняя дуга которого входит в полукруглый вырез капота!;
- Передняя объёмная рамка номера WOB P2 200 с полосой DriveSim.org;
- Цельные ослепительно светлые ХРУСТАЛЬНЫЕ прозрачные фары Polo 6N2 (двойной гранёный отражатель H7+H1 +
  ПРОЗРАЧНЫЙ БЕЛЫЙ хрустальный угловой поворотник, БЕЗ рифления и БЕЗ оранжевого стекла!);
- ПОЛНОСТЬЮ РУБИНОВО-КРАСНЫЕ хрустальные задние фонари Polo 6N2 (вишнёвый верх/низ + тёмно-рубиновая средняя полоса!);
- Открытый проём лобового стекла (БЕЗ стекла!), жабо, 2 дворника и крышный короб 'Driving School'!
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
    Рестайлинговая решётка радиатора VW Polo III GP (6N2, 2000) — 1-в-1 с фото 11:
    - широкая решётка с 4 тонкими ОКРАШЕННЫМИ В ЦВЕТ КУЗОВА (белыми) горизонтальными ламелями на чёрном фоне;
    - КРУПНАЯ 3D-эмблема VW (Ø118 мм), верхний край которой входит прямо в полукруглый вырез капота 6N2!;
    - передняя рамка номера WOB P2 200 с полосой DriveSim.org.
    """
    objs = []
    x_w = 0.348
    z_bot, z_top = 0.522, 0.666

    # 1. Глубокий чёрный корпус-подложка решётки
    g_back = []
    for iz in range(6):
        z = z_bot + (z_top - z_bot) * iz / 5.0
        row = []
        for ix in range(18):
            x = -x_w + 2.0 * x_w * ix / 17.0
            row.append(Vector((x, BS.eval_front_face_y(x, z) - 0.024, z)))
        g_back.append(row)
    objs.append(create_mesh_object("Grille_Inner_Backing_6N2", build_grid_bmesh(g_back),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Тонкая белая нижняя полоска-основа под решёткой и хрустальными фарами 6N2
    g_bot = []
    for dz, dy in [(0.0, -0.020), (0.0, 0.004), (0.011, 0.004), (0.011, -0.020)]:
        row = []
        for ix in range(22):
            x = -0.68 + 1.36 * ix / 21.0
            row.append(Vector((x, BS.eval_front_face_y(x, z_bot + dz) + dy, z_bot + dz)))
        g_bot.append(row)
    objs.append(create_mesh_object("Grille_WhiteLowerTrim_6N2", build_grid_bmesh(g_bot, closed_u=True),
                                   mat_name="paint_candy_white", col=col, parent=parent, smooth=True))

    # 2. ЧЕТЫРЕ тонкие ОКРАШЕННЫЕ В БЕЛЫЙ ЦВЕТ горизонтальные ламели решётки Polo 6N2 (1-в-1 с фото 11!)
    for il, z_bar in enumerate([0.548, 0.580, 0.612, 0.644]):
        for side, tag in [(-1, "L"), (1, "R")]:
            g_slat = []
            x0 = side * 0.056
            x1 = side * (x_w - 0.002)
            xs = [x0 + (x1 - x0) * k / 11.0 for k in range(12)]
            if side < 0:
                xs.reverse()
            for dz, dy in [(-0.0048, -0.018), (-0.0048, 0.004), (0.0048, 0.002), (0.0048, -0.018)]:
                row = [Vector((x, BS.eval_front_face_y(x, z_bar + dz) + dy, z_bar + dz)) for x in xs]
                g_slat.append(row)
            objs.append(create_mesh_object(f"Grille_WhiteSlat_6N2_{il+1}_{tag}",
                                           build_grid_bmesh(g_slat, closed_u=True),
                                           mat_name="paint_candy_white", col=col, parent=parent,
                                           smooth=True, edge_split_deg=42.0))

    # 3. КРУПНАЯ 3D-эмблема VW 6N2 (Ø118 мм, верхняя дуга входит прямо в полукруглый вырез капота — 1-в-1 с фото 11!)
    z_em = 0.606
    y_em = BS.eval_front_face_y(0.0, z_em) + 0.006
    dy_em = BS.eval_front_face_y(0.0, z_em + 0.04) - BS.eval_front_face_y(0.0, z_em - 0.04)
    tilt_em = -math.atan2(dy_em, 0.08)
    vw_piv = make_empty("Front_VW_Emblem_Pivot", location=(0.0, y_em, z_em),
                        rotation=(tilt_em, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_cylinder("Front_VW_Emblem_Backing", radius=0.054, depth=0.016, segments=36,
                              axis="Y", location=(0.0, -0.006, 0.0), mat_name="gloss_black",
                              col=col, parent=vw_piv))
    objs.append(make_hollow_cylinder("Front_VW_Emblem_Ring", r_outer=0.059, r_inner=0.052, depth=0.015,
                                     segments=36, axis="Y", location=(0.0, 0.001, 0.0),
                                     mat_name="chrome", col=col, parent=vw_piv))
    for (p1, p2) in [
        ((-0.032, 0.041), (-0.011, -0.041)), ((-0.011, -0.041), (0.000, -0.002)),
        ((0.000, -0.002), (0.011, -0.041)),  ((0.011, -0.041),  (0.032, 0.041)),
        ((-0.019, 0.044), (0.000,  0.008)),  ((0.000,  0.008),  (0.019, 0.044)),
    ]:
        objs.append(make_tube_along_points("Front_VW_Emblem_Stroke",
                                           [Vector((p1[0], 0.008, p1[1])), Vector((p2[0], 0.008, p2[1]))],
                                           radius=0.0046, segments=8, samples=4,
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
    Ослепительно светлые ХРУСТАЛЬНЫЕ прозрачные фары VW Polo III GP (6N2, 2000) — 1-в-1 с фото 11:
    - Гладкое прозрачное стекло (glass_headlight, БЕЗ рифления!) на основную фару;
    - Внутри: ДВА гранёных хромированных отражателя H7 (ближний) + H1 (дальний) с блестящими колпачками;
    - Снаружи: ПРОЗРАЧНЫЙ БЕЛЫЙ хрустальный угловой поворотник (glass_headlight!) с блестящим отражателем
      и компактной янтарной лампочкой внутри (НИКАКОГО оранжевого пластика снаружи!).
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        x_in, x_out = 0.352, 0.712
        z_bot = 0.534
        nx_m, nx_t, nz = 16, 10, 10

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

        # 1. Гладкая хрустальная прозрачная линза основной фары H7+H1 (u = 0.00 .. 0.68)
        g_main = [[hl_pt(0.68 * ix / (nx_m - 1), iz / (nz - 1), y_off=0.0025) for ix in range(nx_m)] for iz in range(nz)]
        if side < 0:
            g_main = [list(reversed(r)) for r in g_main]
        lo_m = create_mesh_object(f"Headlight_CrystalLens_6N2_{tag}", build_grid_bmesh(g_main),
                                  mat_name="glass_headlight", col=col, parent=parent,
                                  smooth=True, edge_split_deg=None)
        add_subsurf(lo_m, 1, 1)
        objs.append(lo_m)

        # Двойной гранёный хромированный отражатель H1 (внутри) + H7 (снаружи) + два хромированных колпачка!
        g_refl = []
        for iz in range(nz):
            v = iz / (nz - 1)
            row_r = []
            for ix in range(nx_m):
                u = 0.68 * ix / (nx_m - 1)
                d1 = math.hypot((u - 0.20) / 0.22, (v - 0.50) / 0.48)
                d2 = math.hypot((u - 0.49) / 0.22, (v - 0.50) / 0.48)
                dep_c = 0.056 - 0.036 * min(1.0, min(d1, d2) ** 1.45)
                row_r.append(hl_pt(u, v, y_off=-max(0.010, dep_c)))
            g_refl.append(row_r)
        if side < 0:
            g_refl = [list(reversed(r)) for r in g_refl]
        objs.append(create_mesh_object(f"Headlight_DualCrystalReflector_6N2_{tag}", build_grid_bmesh(g_refl),
                                       mat_name="headlight_crystal_chrome", col=col, parent=parent, smooth=True))
        for u_b, btag, rad_b in [(0.20, "H1_High", 0.013), (0.49, "H7_Low", 0.016)]:
            objs.append(make_cylinder(f"HL_{btag}_Cap_6N2_{tag}", radius=rad_b, depth=0.040, segments=20,
                                      axis="Y", location=hl_pt(u_b, 0.50, y_off=-0.038),
                                      mat_name="headlight_crystal_chrome", col=col, parent=parent))

        # 2. ПРОЗРАЧНЫЙ БЕЛЫЙ ХРУСТАЛЬНЫЙ угловой поворотник Polo 6N2 (u = 0.688 .. 1.00 — 1-в-1 с фото 11!)
        g_turn = [[hl_pt(0.688 + 0.312 * ix / (nx_t - 1), iz / (nz - 1), y_off=0.0025)
                   for ix in range(nx_t)] for iz in range(nz)]
        if side < 0:
            g_turn = [list(reversed(r)) for r in g_turn]
        lo_t = create_mesh_object(f"Headlight_CrystalClearTurn_6N2_{tag}",
                                  build_grid_bmesh(g_turn, flange_depth=0.006, flange_dir=(0, -1, 0)),
                                  mat_name="glass_headlight", col=col, parent=parent,
                                  smooth=True, edge_split_deg=None)
        add_subsurf(lo_t, 1, 1)
        objs.append(lo_t)

        # Яркий хрустальный отражатель поворотника + компактная янтарная лампочка внутри
        g_tr = [[hl_pt(0.70 + 0.28 * ix / (nx_t - 1), 0.05 + 0.90 * iz / (nz - 1), y_off=-0.028)
                 for ix in range(nx_t)] for iz in range(nz)]
        if side < 0:
            g_tr = [list(reversed(r)) for r in g_tr]
        objs.append(create_mesh_object(f"Headlight_ClearTurnReflector_6N2_{tag}", build_grid_bmesh(g_tr),
                                       mat_name="headlight_crystal_chrome", col=col, parent=parent, smooth=True))
        objs.append(make_cylinder(f"HL_TurnAmberBulb_6N2_{tag}", radius=0.011, depth=0.022, segments=16,
                                  axis="Y", location=hl_pt(0.83, 0.50, y_off=-0.024),
                                  mat_name="amber_bulb", col=col, parent=parent))

        # Тонкая серебристо-чёрная перегородка между основной фарой и прозрачным поворотником
        g_sep = [
            [hl_pt(0.684, iz / 6.0, y_off=0.001) for iz in range(7)],
            [hl_pt(0.684, iz / 6.0, y_off=-0.062) for iz in range(7)],
        ]
        objs.append(create_mesh_object(f"Headlight_TurnSeparator_6N2_{tag}", build_grid_bmesh(g_sep),
                                       mat_name="headlight_crystal_chrome", col=col, parent=parent, smooth=False))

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

        # 3 аутентичных рубиново-вишнёвых горизонтальных пояса ПОЛНОСТЬЮ КРАСНЫХ фонарей Polo 6N2 (1-в-1 с фото 12!)
        sectors = [
            ("TopRubyBrake",    0.006, 0.994, 0.625, 0.992, "taillight_red",    "taillight_reflector_red"),
            ("MidSmokedRuby",   0.006, 0.994, 0.365, 0.618, "taillight_smoked", "taillight_reflector_red"),
            ("BotRubyTail",     0.006, 0.994, 0.008, 0.358, "taillight_red",    "taillight_reflector_red"),
        ]
        for s_tag, u0, u1, v0, v1, lmat, rmat in sectors:
            g_l = [[tl_pt(u0 + (u1 - u0) * iu / 11.0, v0 + (v1 - v0) * iv / 6.0, depth_off=0.0015)
                    for iu in range(12)] for iv in range(7)]
            g_r = [[tl_pt(u0 + 0.02 + (u1 - u0 - 0.04) * iu / 9.0,
                          v0 + 0.02 + (v1 - v0 - 0.04) * iv / 4.0, depth_off=-0.020)
                    for iu in range(10)] for iv in range(5)]
            if side < 0:
                g_l = [list(reversed(r)) for r in g_l]
                g_r = [list(reversed(r)) for r in g_r]
            lo = create_mesh_object(f"Taillight_{s_tag}_Lens_6N2_{tag}",
                                    build_grid_bmesh(g_l, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=lmat, col=col, parent=parent, smooth=True)
            ro = create_mesh_object(f"Taillight_{s_tag}_Reflector_6N2_{tag}",
                                    build_grid_bmesh(g_r, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=rmat, col=col, parent=parent, smooth=True)
            assign_planar_uv(lo.data, axis="Y")
            assign_planar_uv(ro.data, axis="Y")
            objs.append(lo)
            objs.append(ro)

        # Горизонтальные внутренние перегородки между поясами красных фонарей 6N2
        for v_div, dtag in [(0.362, "Low"), (0.622, "High")]:
            g_hd = [[tl_pt(iu / 10.0, v_div, depth_off=-0.042) for iu in range(11)],
                    [tl_pt(iu / 10.0, v_div, depth_off=-0.001) for iu in range(11)]]
            objs.append(create_mesh_object(f"Taillight_HorizDivider_6N2_{dtag}_{tag}", build_grid_bmesh(g_hd),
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
