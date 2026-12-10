# -*- coding: utf-8 -*-
"""
Детали экстерьера VW Golf IV (1J5) Variant (1999):
- Фирменная 2-ламельная решётка радиатора Golf IV в цвет кузова с чёрной сеткой и
  крупной наклонной 3D-эмблемой VW в полукруглом вырезе капота;
- Передняя объёмная 4-сторонняя рамка номера WOB G4 199 с полосой DriveSim.org;
- 4-глазые прозрачные фары Golf IV (H7 ближний, H1 дальний, верхний поворотник, нижняя круглая ПТФ);
- Вертикально-прямоугольные 3-секционные задние фонари Golf IV Variant (1J5, Hella);
- Открытый проём лобового стекла с уплотнителем (БЕЗ стекла!), жабо, передние дворники;
- Двухсторонний крышный световой короб 'Driving School' между люком и антенной во всю ширину между рейлингами;
- Задняя штыревая антенна Golf IV на крыше универсала.
"""

import math
import bpy
import bmesh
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
    2-ламельная решётка радиатора VW Golf IV (1999):
    - две широкие белые планки в цвет кузова Candy White с вырезом в центре под эмблему VW;
    - чёрная подложка и мелкие горизонтальные рёбра сзади;
    - крупная 3D-эмблема VW на наклонном пивоте (идеально вписана в вырез капота!);
    - объёмная передняя рамка номера WOB G4 199 с полосой DriveSim.org.
    """
    objs = []
    x_w = 0.376
    z_bot, z_top = 0.548, 0.676

    # 1. Чёрный внутренний корпус решётки (за ламелями)
    g_back = []
    for iz in range(6):
        z = z_bot + (z_top - z_bot) * iz / 5.0
        row = []
        for ix in range(18):
            x = -x_w + 2.0 * x_w * ix / 17.0
            y = BS.eval_front_face_y(x, z) - 0.024
            row.append(Vector((x, y, z)))
        g_back.append(row)
    objs.append(create_mesh_object("Grille_Inner_Backing", build_grid_bmesh(g_back),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Нижняя чёрная окантовка решётки (стык с бампером Z=0.548)
    g_bot = []
    for dz, dy in [(0.0, -0.020), (0.0, 0.002), (0.012, 0.002), (0.012, -0.020)]:
        row = []
        for ix in range(18):
            x = -x_w + 2.0 * x_w * ix / 17.0
            row.append(Vector((x, BS.eval_front_face_y(x, z_bot + dz) + dy, z_bot + dz)))
        g_bot.append(row)
    objs.append(create_mesh_object("Grille_Lower_Trim", build_grid_bmesh(g_bot, closed_u=True),
                                   mat_name="paint_candy_white", col=col, parent=parent, smooth=True))

    # 2. ТРИ фирменные горизонтальные окрашенные планки решётки VW Bora (1J2, 1-в-1 с фото 04_VW_Bora_front_20071012.jpg!)
    for il, z_bar in enumerate([0.576, 0.614, 0.652]):
        for side, tag in [(-1, "L"), (1, "R")]:
            g_slat = []
            x0 = side * 0.056
            x1 = side * (x_w - 0.002)
            xs = [x0 + (x1 - x0) * k / 11.0 for k in range(12)]
            if side < 0:
                xs.reverse()
            for dz, dy in [(-0.0095, -0.020), (-0.0095, 0.004), (0.0095, 0.002), (0.0095, -0.020)]:
                row = [Vector((x, BS.eval_front_face_y(x, z_bar + dz) + dy, z_bar + dz)) for x in xs]
                g_slat.append(row)
            objs.append(create_mesh_object(f"Grille_White_Slat_Bora_{il+1}_{tag}",
                                           build_grid_bmesh(g_slat, closed_u=True),
                                           mat_name="paint_candy_white", col=col, parent=parent,
                                           smooth=True, edge_split_deg=42.0))

    # Чёрные горизонтальные прорези между 3 белыми планками Bora
    for il, z_mesh in enumerate([0.558, 0.595, 0.633, 0.670]):
        g_ms = []
        for dz, dy in [(-0.003, -0.022), (-0.003, -0.008), (0.003, -0.008), (0.003, -0.022)]:
            row = [Vector((-x_w + 2.0 * x_w * k / 17.0,
                           BS.eval_front_face_y(-x_w + 2.0 * x_w * k / 17.0, z_mesh + dz) + dy,
                           z_mesh + dz)) for k in range(18)]
            g_ms.append(row)
        objs.append(create_mesh_object(f"Grille_Black_SubSlat_{il+1}",
                                       build_grid_bmesh(g_ms, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # 3. Крупная 3D-эмблема VW по центру решётки (СТРОГО по касательной наклона решётки!)
    z_em = 0.632
    y_em = BS.eval_front_face_y(0.0, z_em) + 0.005
    dy_em = BS.eval_front_face_y(0.0, z_em + 0.05) - BS.eval_front_face_y(0.0, z_em - 0.05)
    tilt_em = -math.atan2(dy_em, 0.10)  # наклон назад: верх к -Y (+tilt_x!)
    vw_piv = make_empty("Front_VW_Emblem_Pivot", location=(0.0, y_em, z_em),
                        rotation=(tilt_em, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_cylinder("Front_VW_Emblem_Backing", radius=0.0545, depth=0.014, segments=36,
                              axis="Y", location=(0.0, -0.005, 0.0), mat_name="gloss_black",
                              col=col, parent=vw_piv))
    objs.append(make_hollow_cylinder("Front_VW_Emblem_Ring", r_outer=0.061, r_inner=0.0535, depth=0.014,
                                     segments=36, axis="Y", location=(0.0, 0.001, 0.0),
                                     mat_name="chrome", col=col, parent=vw_piv))
    for (p1, p2) in [
        ((-0.033, 0.042), (-0.012, -0.042)), ((-0.012, -0.042), (0.000, -0.002)),
        ((0.000, -0.002), (0.012, -0.042)),  ((0.012, -0.042), (0.033, 0.042)),
        ((-0.020, 0.046), (0.000, 0.008)),   ((0.000, 0.008),  (0.020, 0.046)),
    ]:
        objs.append(make_tube_along_points("Front_VW_Emblem_Stroke",
                                           [Vector((p1[0], 0.0075, p1[1])), Vector((p2[0], 0.0075, p2[1]))],
                                           radius=0.0046, segments=8, samples=4,
                                           mat_name="chrome", col=col, parent=vw_piv))

    # 4. Передняя объёмная 4-сторонняя рамка номера WOB G4 199 с нижней полосой DriveSim.org!
    z_fp = 0.432
    y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.014
    dy_fp = BS.eval_front_face_y(0.0, z_fp + 0.05) - BS.eval_front_face_y(0.0, z_fp - 0.05)
    tilt_fp = -math.atan2(dy_fp, 0.10)
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, z_fp),
                         rotation=(tilt_fp, 0.0, 0.0), col=col, parent=parent, size=0.02)
    # Клиновидный подиум, уходящий в кривизну бампера (0 зазоров по краям!)
    objs.append(make_box("Front_License_Plate_Plinth", size=(0.530, 0.026, 0.128),
                         location=(0.0, -0.014, -0.004), bevel=0.003,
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
    # Полоса DriveSim.org на передней рамке (глядя спереди -Y: слева +X u=0, справа -X u=1, нормаль +Y!)
    g_fbot = [
        [Vector(( 0.255, 0.0068, -0.0725)), Vector((-0.255, 0.0068, -0.0725))],
        [Vector(( 0.255, 0.0068, -0.0555)), Vector((-0.255, 0.0068, -0.0555))],
    ]
    objs.append(make_conformal_decal("Front_PlateHolder_Text", g_fbot, [0.0, 1.0], [0.0, 1.0],
                                     "plate_holder_drivesim", col=col, parent=fpl_piv, flip_normal=False))
    pl_f = make_box("Front_License_Plate", size=(0.520, 0.004, 0.112),
                    location=(0.0, 0.0025, 0.0), bevel=0.001,
                    mat_name="license_plate", col=col, parent=fpl_piv)
    assign_planar_uv(pl_f.data, axis="Y", flip_x=True, flip_y=False)
    objs.append(pl_f)
    for x_sc, stag in [(-0.205, "L"), (0.205, "R")]:
        objs.append(make_cylinder(f"Front_License_Plate_Bolt_{stag}", radius=0.0032, depth=0.003,
                                  segments=12, axis="Y", location=(x_sc, 0.0052, 0.0),
                                  mat_name="chrome", col=col, parent=fpl_piv))
    return objs


def _build_headlights_golf4(col, parent):
    """
    Культовые строгие ПРЯМОУГОЛЬНЫЕ ХРУСТАЛЬНЫЕ блок-фары VW Bora (1J2, 1999) — 1-в-1 с фото 04_VW_Bora_front_20071012.jpg:
    - строгая ровная линия верха встык с капотом и крылом (без ступенек!);
    - ослепительно светлый многогранный хрустальный отражатель (headlight_crystal_chrome) с хромовыми фасетами по периметру:
      * крупный наружный прямоугольный H4 (ближний/дальний с колпачком на цоколе);
      * внутренний верхний хрустальный поворотник (лампа глубоко в цоколе отражателя — 0 висящих!);
      * внутренний нижний круглый хрустальный отражатель ПТФ/габарита.
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        x_in, x_out = 0.378, 0.746
        z_bot = 0.550
        nx, nz = 20, 12

        def hl_pt(u, v, y_off=0.0):
            x_mag = x_in + (x_out - x_in) * u
            z_top = BS.eval_headlight_top_z(x_mag)
            z = z_bot + (z_top - z_bot) * v
            y = BS.eval_front_face_y(x_mag, z) + y_off
            if u > 0.78:
                k = (u - 0.78) / 0.22
                y_wing = min(1.982 + 0.042 * (v ** 1.15), y - 0.004)
                y = y * (1.0 - k * 0.62) + (y_wing + y_off) * (k * 0.62)
                x_wing = BS.eval_body_side_x(y, z, include_wheel_flare=False) - 0.002
                x_mag = x_mag * (1.0 - k * 0.50) + x_wing * (k * 0.50)
            return Vector((side * x_mag, y, z))

        # 1. Кристальный прозрачный поликарбонат блок-фары Bora (0 серой мути!)
        g_lens = [[hl_pt(ix / (nx - 1), iz / (nz - 1), y_off=0.002) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_lens = [list(reversed(r)) for r in g_lens]
        lens_o = create_mesh_object(f"Headlight_Lens_Bora_{tag}", build_grid_bmesh(g_lens),
                                    mat_name="glass_headlight", col=col, parent=parent,
                                    smooth=True, edge_split_deg=None)
        add_subsurf(lens_o, 1, 1)
        objs.append(lens_o)

        # 2. Ослепительно-светлый многогранный хрустальный отражатель VW Bora (2 вертикальные секции + фасеты!)
        g_refl = []
        for iz in range(nz):
            v = iz / (nz - 1)
            row_r = []
            for ix in range(nx):
                u = ix / (nx - 1)
                if u >= 0.35:
                    # Большой наружный прямоугольно-параболический отражатель H4 с фасетными рёбрами
                    uc = abs((u - 0.66) / 0.31)
                    vc = abs((v - 0.50) / 0.50)
                    facet = 0.004 * math.cos(uc * math.pi * 4.0) * math.cos(vc * math.pi * 3.0)
                    dep_c = 0.064 - 0.042 * min(1.0, (uc ** 1.55) * 0.68 + (vc ** 1.55) * 0.58) + facet
                elif v >= 0.49:
                    # Верхний внутренний ребристый хрустальный поворотник
                    uc = abs((u - 0.18) / 0.17)
                    vc = abs((v - 0.74) / 0.25)
                    dep_c = 0.056 - 0.036 * min(1.0, (uc ** 1.5) * 0.6 + (vc ** 1.5) * 0.6)
                else:
                    # Нижний внутренний круглый отражатель ПТФ/габарита
                    uc = abs((u - 0.18) / 0.17)
                    vc = abs((v - 0.24) / 0.24)
                    dep_c = 0.056 - 0.036 * min(1.0, (uc ** 1.6) * 0.6 + (vc ** 1.6) * 0.6)
                row_r.append(hl_pt(u, v, y_off=-max(0.012, dep_c)))
            g_refl.append(row_r)
        if side < 0:
            g_refl = [list(reversed(r)) for r in g_refl]
        objs.append(create_mesh_object(f"Headlight_CrystalReflector_Bora_{tag}", build_grid_bmesh(g_refl),
                                       mat_name="headlight_crystal_chrome", col=col, parent=parent,
                                       smooth=True, edge_split_deg=35.0))

        # Хромированный внутренний воротник-маска по периметру фары (убирает тёмные дыры при взгляде 3/4!)
        perim = (
            [(k / 9.0, 0.0) for k in range(10)]
            + [(1.0, k / 5.0) for k in range(1, 6)]
            + [(1.0 - k / 9.0, 1.0) for k in range(1, 10)]
            + [(0.0, 1.0 - k / 5.0) for k in range(1, 5)]
        )
        g_bezel = [[hl_pt(u, v, y_off=-0.005) for (u, v) in perim],
                   [hl_pt(u, v, y_off=-0.034) for (u, v) in perim]]
        objs.append(create_mesh_object(f"Headlight_InnerChromeBezel_{tag}", build_grid_bmesh(g_bezel, closed_v=True),
                                       mat_name="headlight_crystal_chrome", col=col, parent=parent, smooth=False))

        # Внутренняя вертикальная и горизонтальная хром-перегородки (чёткое зонирование фары Bora!)
        g_vdiv = [
            [hl_pt(0.35, 0.04 + 0.92 * iz / 6.0, y_off=-0.009) for iz in range(7)],
            [hl_pt(0.35, 0.04 + 0.92 * iz / 6.0, y_off=-0.056) for iz in range(7)],
        ]
        objs.append(create_mesh_object(f"Headlight_VertDivider_Bora_{tag}", build_grid_bmesh(g_vdiv),
                                       mat_name="headlight_crystal_chrome", col=col, parent=parent, smooth=False))
        g_hdiv = [
            [hl_pt(0.03 + 0.32 * ix / 5.0, 0.49, y_off=-0.010) for ix in range(6)],
            [hl_pt(0.03 + 0.32 * ix / 5.0, 0.49, y_off=-0.054) for ix in range(6)],
        ]
        objs.append(create_mesh_object(f"Headlight_HorizDivider_Bora_{tag}", build_grid_bmesh(g_hdiv),
                                       mat_name="headlight_crystal_chrome", col=col, parent=parent, smooth=False))

        # Лампа H4 с хромовым колпачком на цоколе (входит в отражатель), поворотник и ПТФ в цоколях (0 мм BVH!)
        p_h4 = hl_pt(0.66, 0.50, y_off=-0.048)
        objs.append(make_cylinder(f"HL_H4_BulbCap_{tag}", radius=0.016, depth=0.042, segments=20,
                                  axis="Y", location=p_h4, mat_name="headlight_crystal_chrome",
                                  col=col, parent=parent))
        objs.append(make_hollow_cylinder(f"HL_H4_InnerRing_{tag}", r_outer=0.036, r_inner=0.029, depth=0.012,
                                         segments=24, axis="Y", location=hl_pt(0.66, 0.50, y_off=-0.052),
                                         mat_name="chrome", col=col, parent=parent))
        p_turn = hl_pt(0.18, 0.74, y_off=-0.046)
        objs.append(make_cylinder(f"HL_TurnAmberBulb_Bora_{tag}", radius=0.011, depth=0.036, segments=18,
                                  axis="Y", location=p_turn, mat_name="amber_bulb", col=col, parent=parent))
        p_fog = hl_pt(0.18, 0.24, y_off=-0.046)
        objs.append(make_cylinder(f"HL_InnerFogBulb_Bora_{tag}", radius=0.013, depth=0.036, segments=18,
                                  axis="Y", location=p_fog, mat_name="headlight_crystal_chrome",
                                  col=col, parent=parent))

        # Герметичный корпус фары и тонкий резиновый уплотнитель по периметру
        g_box = [[hl_pt(u, v, y_off=-0.004) for (u, v) in perim],
                 [hl_pt(u, v, y_off=-0.078) for (u, v) in perim]]
        objs.append(create_mesh_object(f"Headlight_HousingWalls_{tag}", build_grid_bmesh(g_box, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        g_bk = [[hl_pt(ix / (nx - 1), iz / (nz - 1), y_off=-0.078) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_bk = [list(reversed(r)) for r in g_bk]
        objs.append(create_mesh_object(f"Headlight_HousingBack_{tag}", build_grid_bmesh(g_bk),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        seal_pts = [hl_pt(u, v, y_off=-0.0025) for (u, v) in perim]
        objs.append(make_tube_along_points(f"Headlight_Seal_{tag}", seal_pts, radius=0.0030, segments=6,
                                           samples=len(seal_pts), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))
    return objs


def _build_taillights_variant(col, parent):
    """
    Культовые ШИРОКИЕ ТРАПЕЦИЕВИДНЫЕ ОГИБАЮЩИЕ задние фонари седана VW Bora (1J2, 1999) — 1-в-1 с фото 05_VW_Bora_rear_20071012.jpg:
    - плавно огибают угол заднего крыла до единой наклонной кромки BS.eval_tl_side_cut_y(z) (0 «плавников» и 0 щелей!);
    - расположены строго под скруглённым белым плечом крыла (Z = 0.550..0.858);
    - фирменная 3-зонная графика VW Bora:
      * Нижние 26% во всю ширину — светло-прозрачная хрустально-белая полоса заднего хода;
      * Средние 49% — глубокий насыщенный рубиново-красный габарит/стоп;
      * Верхние 25% — тёмно-рубиновая верхняя полоса поворотника/габарита!
    - герметичный корпус (0 дыр при открытом багажнике!).
    """
    objs = []
    z_bot, z_top = 0.550, 0.858

    for side, tag in [(-1, "L"), (1, "R")]:
        def tl_pt(u, v, depth_off=0.0):
            z = z_bot + (z_top - z_bot) * v
            y_side_cut = BS.eval_tl_side_cut_y(z)
            x_in = BS.eval_trunk_width_x(z) + 0.004
            x_side = BS.eval_body_side_x(y_side_cut, z, include_wheel_flare=False)
            x_corner = max(x_in + 0.04, x_side - 0.042)
            if u <= 0.68:
                t = u / 0.68
                x_mag = x_in + (x_corner - x_in) * t
                y = BS.eval_rear_face_y(x_mag, z)
                n_out = Vector((side * 0.22 * (t ** 1.5), -1.0, 0.0)).normalized()
            else:
                t = (u - 0.68) / 0.32
                ang = t * math.pi * 0.5
                y_c = BS.eval_rear_face_y(x_corner, z)
                x_mag = x_corner + (x_side - x_corner) * math.sin(ang)
                y = y_c + (y_side_cut - y_c) * (1.0 - math.cos(ang))
                n_out = Vector((side * math.sin(ang), -math.cos(ang), 0.0)).normalized()
            return Vector((side * x_mag, y, z)) + n_out * depth_off

        nu_h, nv_h = 16, 14
        g_hsg = [[tl_pt(iu / (nu_h - 1), iv / (nv_h - 1), depth_off=-0.048) for iu in range(nu_h)] for iv in range(nv_h)]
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
            [tl_pt(u, v, depth_off=-0.048) for (u, v) in tl_perim],
        ]
        objs.append(create_mesh_object(f"Taillight_HousingWalls_{tag}",
                                       build_grid_bmesh(g_tl_walls, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        seal_p = [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim]
        objs.append(make_tube_along_points(f"Taillight_Seal_{tag}", seal_p, radius=0.0034, segments=6,
                                           samples=len(seal_p), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # 3 фирменные полосы VW Bora (1J2): светлый хрустально-белый низ + рубиново-красный центр + тёмно-рубиновый верх!
        sections = [
            ("TopSmokedRed",  0.755, 0.992, "taillight_smoked", "taillight_reflector_red"),
            ("MidRubyRed",    0.265, 0.750, "taillight_red",    "taillight_reflector_red"),
            ("BotClearWhite", 0.008, 0.260, "taillight_clear",  "headlight_crystal_chrome"),
        ]
        for s_tag, v0, v1, lens_mat, refl_mat in sections:
            g_l = [[tl_pt(iu / 15.0, v0 + (v1 - v0) * iv / 5.0, depth_off=0.001) for iu in range(16)] for iv in range(6)]
            g_r = [[tl_pt(0.03 + 0.92 * iu / 13.0, v0 + 0.018 + (v1 - v0 - 0.036) * iv / 4.0, depth_off=-0.022)
                    for iu in range(14)] for iv in range(5)]
            if side < 0:
                g_l = [list(reversed(r)) for r in g_l]
                g_r = [list(reversed(r)) for r in g_r]
            lo = create_mesh_object(f"Taillight_{s_tag}_Lens_{tag}",
                                    build_grid_bmesh(g_l, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=lens_mat, col=col, parent=parent, smooth=True)
            ro = create_mesh_object(f"Taillight_{s_tag}_Reflector_{tag}",
                                    build_grid_bmesh(g_r, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=refl_mat, col=col, parent=parent, smooth=True)
            assign_planar_uv(ro.data, axis="Y")
            objs.append(lo)
            objs.append(ro)

        for idiv, v_div in enumerate([0.262, 0.752]):
            g_dv = [
                [tl_pt(iu / 14.0, v_div, depth_off=-0.042) for iu in range(15)],
                [tl_pt(iu / 14.0, v_div, depth_off=-0.002) for iu in range(15)],
            ]
            if side > 0:
                g_dv = [list(reversed(r)) for r in g_dv]
            objs.append(create_mesh_object(f"Taillight_ChamberDivider_{idiv+1}_{tag}",
                                           build_grid_bmesh(g_dv), mat_name="trim_black_matte",
                                           col=col, parent=parent, smooth=False))
    return objs


def _build_cowl_wipers_windshield_seal(col, parent):
    """
    Открытый проём лобового стекла (БЕЗ стекла — прямой обзор в салон!),
    чёрный резиновый уплотнитель по периметру, пластиковое жабо ниже кромки капота и 2 дворника!
    """
    objs = []

    # 1. Чёрный резиновый уплотнитель открытого проёма лобового стекла
    ws_pts = []
    # Нижняя кромка у жабо
    for k in range(11):
        x = -0.74 + 1.48 * k / 10.0
        y = 0.892 + 0.024 * (1.0 - (x / 0.74) ** 2)
        z = BS.eval_hood_z(x, y) - 0.006
        ws_pts.append(Vector((x, y, z)))
    # Правая стойка A вверх к крыше (Y=0.180 для седана Bora!)
    for k in range(1, 9):
        t = k / 8.0
        y = 0.892 * (1.0 - t) + 0.180 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((xr - 0.036, y, zr - 0.010)))
    # Верхняя кромка крыши справа налево
    for k in range(1, 11):
        x = 0.572 - 1.144 * k / 10.0
        ws_pts.append(Vector((x, 0.180, BS.eval_roof_z(x, 0.180) - 0.008)))
    # Левая стойка A вниз к жабо
    for k in range(1, 8):
        t = k / 8.0
        y = 0.180 * (1.0 - t) + 0.892 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((-(xr - 0.036), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_pts, radius=0.007, segments=8,
                                       samples=len(ws_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 1b. Периметральный уплотнитель открытого проёма заднего стекла СЕДАНА VW Bora (БЕЗ стекла!)
    rw_ring = []
    for k in range(10):
        x = -0.562 + 1.124 * k / 9.0
        rw_ring.append(Vector((x, -0.840, BS.eval_roof_z(x, -0.840) - 0.006)))
    for k in range(1, 13):
        t = k / 12.0
        y = -0.840 + (-1.535 - (-0.840)) * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        rw_ring.append(Vector((xr - 0.036, y, zr - 0.006)))
    for k in range(1, 10):
        x = 0.720 - 1.440 * k / 9.0
        rw_ring.append(Vector((x, -1.535, BS.eval_roof_z(x, -1.535) - 0.004)))
    for k in range(1, 12):
        t = k / 12.0
        y = -1.535 + (-0.840 - (-1.535)) * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        rw_ring.append(Vector((-(xr - 0.036), y, zr - 0.006)))
    objs.append(make_tube_along_points("RearWindow_Opening_Seal", rw_ring, radius=0.0065, segments=8,
                                       samples=len(rw_ring), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))
    # Третий стоп-сигнал седана на задней полке Bora!
    objs.append(make_box("Third_Brake_Light", size=(0.28, 0.044, 0.026),
                         location=(0.0, -1.44, 0.922), bevel=0.004,
                         mat_name="badge_red", col=col, parent=parent))

    # 2. Чёрное пластиковое жабо под капотом (строго ниже задней кромки капота на 12 мм — 0 оверлапов!)
    g_cowl = []
    for y_c, dz_c in [(0.865, -0.014), (0.910, -0.012), (0.960, -0.020)]:
        row = []
        for ix in range(16):
            x = -0.72 + 1.44 * ix / 15.0
            row.append(Vector((x, y_c, BS.eval_hood_z(x, y_c) + dz_c)))
        g_cowl.append(row)
    objs.append(create_mesh_object("Cowl_Plenum_Grille", build_grid_bmesh(g_cowl, flange_depth=0.016, flange_dir=(0, 0, -1)),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # 3. Передние стеклоочистители (левый и правый, лежат вдоль нижней кромки проёма)
    for w_tag, x_sp, x_end, y_end in [("L", -0.06, -0.62, 0.880), ("R", 0.56, 0.04, 0.895)]:
        z_sp = BS.eval_hood_z(x_sp, 0.905) - 0.004
        objs.append(make_cylinder(f"Wiper_Spindle_{w_tag}", radius=0.010, depth=0.026, segments=12,
                                  axis="Z", location=(x_sp, 0.905, z_sp),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        z_end = BS.eval_hood_z(x_end, y_end) + 0.004
        objs.append(make_tube_along_points(
            f"Wiper_Arm_{w_tag}",
            [(x_sp, 0.905, z_sp + 0.012), (0.5 * (x_sp + x_end), 0.895, 0.5 * (z_sp + z_end) + 0.016),
             (x_end, y_end, z_end + 0.008)],
            radius=0.006, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=parent
        ))
        x_b0 = x_end + (0.24 if w_tag == "L" else 0.22)
        x_b1 = x_end - (0.12 if w_tag == "L" else 0.14)
        objs.append(make_tube_along_points(
            f"Wiper_Blade_{w_tag}",
            [(x_b0, y_end + 0.006, BS.eval_hood_z(x_b0, y_end) + 0.006),
             (x_b1, y_end - 0.004, BS.eval_hood_z(x_b1, y_end) + 0.004)],
            radius=0.0065, segments=6, samples=8, mat_name="rubber_black", col=col, parent=parent
        ))
    return objs


def _build_roof_driving_school_sign_and_antenna(col, parent):
    """
    Двухсторонний крышный световой короб 'Driving School' на крыше Golf IV Variant (1J5):
    - установлен строго между люком (Y=-0.36) и задней антенной (Y=-1.78), в зоне Y=-0.62;
    - занимает ВСЮ свободную ширину крыши между продольными рейлингами (hw = 0.502 м, ширина 1.004 м,
      при рейлингах на X = ±0.525 м — чистый зазор ~8 мм до каждого рейлинга, 0 оверлапов!);
    - конформные прорезиненные магнитные опоры плотно прилегают к кривизне крыши;
    - спереди (+Y) и сзади (-Y) яркие подсвеченные световые панели с крупной надписью 'Driving School'
      (проверенные незеркальные UV с обеих сторон!).
    - Сзади на крыше (Y=-1.78) — аутентичная наклонная штыревая антенна Golf IV 1999!
    """
    objs = []
    y_c = -0.555
    hw = 0.515
    z_roof_edge = BS.eval_roof_z(hw, y_c)
    z_roof_mid = BS.eval_roof_z(0.0, y_c)
    z_base = z_roof_mid + 0.012
    h_box = 0.145
    z_top = z_base + h_box

    # 1. Прорезиненные магнитные опоры-башмаки по краям и центру (плотно повторяют дугу крыши!)
    for x_f, ftag in [(-0.41, "L"), (0.0, "C"), (0.41, "R")]:
        z_rf = BS.eval_roof_z(x_f, y_c)
        h_leg = max(0.016, (z_base + 0.006) - (z_rf - 0.004))
        objs.append(make_box(f"RoofSign_RubberPad_{ftag}", size=(0.110, 0.165, 0.012),
                             location=(x_f, y_c, z_rf + 0.002), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"RoofSign_FootBracket_{ftag}", size=(0.072, 0.118, h_leg),
                             location=(x_f, y_c, z_rf + h_leg * 0.5), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    # Нижняя тёмно-синяя поперечная балка-основание во всю ширину короба
    objs.append(make_box("RoofSign_BasePlinth", size=(hw * 2.0 + 0.012, 0.146, 0.022),
                         location=(0.0, y_c, z_base + 0.004), bevel=0.005,
                         mat_name="roof_sign_frame_blue", col=col, parent=parent))

    # 2. Аэродинамический трапециевидный корпус светового короба (тёмно-синий пластик с закруглениями)
    # Профиль сечения в плоскости YZ (трапеция со скруглённым верхом)
    prof_yz = [
        (y_c + 0.068, z_base + 0.012),
        (y_c + 0.056, z_top  - 0.016),
        (y_c + 0.036, z_top),
        (y_c - 0.036, z_top),
        (y_c - 0.056, z_top  - 0.016),
        (y_c - 0.068, z_base + 0.012),
    ]
    g_body = []
    for ix, x_val in enumerate([-hw - 0.004, -hw + 0.012, 0.0, hw - 0.012, hw + 0.004]):
        sc = 0.88 if ix in (0, 4) else 1.0
        zc_m = 0.5 * (z_base + z_top)
        row = [Vector((x_val, y_c + (py - y_c) * sc, zc_m + (pz - zc_m) * sc)) for (py, pz) in prof_yz]
        g_body.append(row)
    body_o = create_mesh_object("RoofSign_FrameHousing", build_grid_bmesh(g_body, closed_v=True),
                                mat_name="roof_sign_frame_blue", col=col, parent=parent,
                                smooth=True, edge_split_deg=42.0)
    objs.append(body_o)

    # Торцевые заглушки короба (левая и правая)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"RoofSign_EndCap_{tag}", size=(0.016, 0.122, h_box - 0.018),
                             location=(side * hw, y_c, z_base + h_box * 0.5 + 0.004), bevel=0.006,
                             mat_name="roof_sign_frame_blue", col=col, parent=parent))

    # 3. Две крупные подсвеченные лицевые панели с надписью 'Driving School' (спереди +Y и сзади -Y!)
    hw_p = hw - 0.016
    z_p0, z_p1 = z_base + 0.018, z_top - 0.016
    # Передняя панель (смотрит на +Y: стоя спереди слева +X -> u=0, справа -X -> u=1, нормаль +Y!)
    g_pf = [
        [Vector(( hw_p, y_c + 0.069, z_p0)), Vector((-hw_p, y_c + 0.069, z_p0))],
        [Vector(( hw_p, y_c + 0.058, z_p1)), Vector((-hw_p, y_c + 0.058, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Front", g_pf, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    # Задняя панель (смотрит на -Y: стоя сзади слева -X -> u=0, справа +X -> u=1, нормаль -Y!)
    g_pr = [
        [Vector((-hw_p, y_c - 0.069, z_p0)), Vector(( hw_p, y_c - 0.069, z_p0))],
        [Vector((-hw_p, y_c - 0.058, z_p1)), Vector(( hw_p, y_c - 0.058, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Rear", g_pr, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    # 4. Задняя штыревая радиоантенна седана VW Bora (1J2, 1999) на краю крыши (Y=-0.755!)
    y_ant = -0.755
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.036, 0.062, 0.022),
                         location=(0.0, y_ant, z_ant + 0.008), bevel=0.007,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Roof_Antenna_Mast",
        [(0.0, y_ant - 0.008, z_ant + 0.016), (0.0, y_ant - 0.175, z_ant + 0.255)],
        radius=0.0032, segments=8, samples=8, mat_name="rubber_black", col=col, parent=parent
    ))
    return objs


def build_exterior_details(root_parent):
    """Собирает всю оптику, 2-ламельную решётку Golf IV, передний номер, жабо, антенну и короб Driving School."""
    col = get_or_create_collection("03_Exterior_Details_Optics")
    _build_front_grille_and_plate(col, root_parent)
    _build_headlights_golf4(col, root_parent)
    _build_taillights_variant(col, root_parent)
    _build_cowl_wipers_windshield_seal(col, root_parent)
    _build_roof_driving_school_sign_and_antenna(col, root_parent)
