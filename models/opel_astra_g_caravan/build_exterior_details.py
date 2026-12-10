# -*- coding: utf-8 -*-
"""
Детали экстерьера и оптика Opel Astra G Caravan (1998 original shape, фото 01 и 03!):
- Фирменная трапециевидная чёрная решётка радиатора Opel 1998 с горизонтальными ламелями,
  тонким верхним хромированным кантом и крупной 3D-эмблемой Opel Blitz по центру;
- Объёмная 4-сторонняя передняя рамка номера GG AG 198 с рекламной полосой DriveSim.org;
- Скруглённо-трапециевидные хрустальные фары Astra G (прозрачный колпак, двойные отражатели H7/HB3,
  встроенный угловой поворотник с янтарной лампой);
- Высокие вертикальные закруглённые задние фонари Astra G Caravan (рубиновый низ + дымчато-прозрачная
  средняя полоса ЗХ/поворотника + красный скруглённый верх);
- Открытый проём лобового стекла с уплотнителем (БЕЗ стекла!), жабо, передние дворники;
- Двухсторонний крышный световой короб 'Driving School' между рейлингами и задняя штыревая антенна!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from build_body import make_conformal_decal, build_opel_blitz_3d
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, add_subsurf, assign_planar_uv,
)


def _build_front_grille_and_plate(col, parent):
    """
    Трапециевидная чёрная решётка радиатора Opel Astra G 1998 (фото 01!):
    - сужается книзу по BS.eval_grille_half_w(z) (от ±0.335 вверху до ±0.272 внизу);
    - 5 чётких горизонтальных чёрных ламелей + чёрная трапециевидная окантовка;
    - тонкий верхний хромированный кант прямо под V-вырезом капота;
    - крупная 3D-эмблема Opel Blitz (кольцо + диагональная молния!) по центру;
    - передний номер GG AG 198 в объёмной рамке DriveSim.org.
    """
    objs = []
    z_bot, z_top = 0.550, 0.668

    # 1. Чёрная трапециевидная основа решётки (за ламелями)
    g_back = []
    for iz in range(6):
        z = z_bot + (z_top - z_bot) * iz / 5.0
        xw = BS.eval_grille_half_w(z)
        row = []
        for ix in range(18):
            x = -xw + 2.0 * xw * ix / 17.0
            y = BS.eval_front_face_y(x, z) - 0.026
            row.append(Vector((x, y, z)))
        g_back.append(row)
    objs.append(create_mesh_object("Grille_Inner_Backing", build_grid_bmesh(g_back),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Трапециевидная чёрная окантовка по периметру решётки (низ, бока, верх)
    perim_g = []
    for k in range(10):
        u = -1.0 + 2.0 * k / 9.0
        perim_g.append((u * BS.eval_grille_half_w(z_bot), z_bot))
    for k in range(1, 6):
        zz = z_bot + (z_top - z_bot) * k / 5.0
        perim_g.append((BS.eval_grille_half_w(zz), zz))
    for k in range(1, 10):
        u = 1.0 - 2.0 * k / 9.0
        perim_g.append((u * BS.eval_grille_half_w(z_top), z_top))
    for k in range(1, 5):
        zz = z_top - (z_top - z_bot) * k / 5.0
        perim_g.append((-BS.eval_grille_half_w(zz), zz))

    g_frame_pts = [Vector((px, BS.eval_front_face_y(px, pz) - 0.004, pz)) for (px, pz) in perim_g]
    objs.append(make_tube_along_points("Grille_Trapezoid_BlackRim", g_frame_pts, radius=0.008,
                                       segments=8, samples=len(g_frame_pts), closed=True,
                                       mat_name="trim_black_matte", col=col, parent=parent))

    # Тонкий ВЕРХНИЙ ХРОМИРОВАННЫЙ КАНТ трапециевидной решётки Opel 1998 (по заданию!)
    g_chr = []
    for dz, dy in [(-0.0055, -0.012), (-0.0055, 0.0045), (0.0055, 0.0045), (0.0055, -0.012)]:
        row = []
        xw = BS.eval_grille_half_w(z_top) + 0.004
        for ix in range(18):
            x = -xw + 2.0 * xw * ix / 17.0
            row.append(Vector((x, BS.eval_front_face_y(x, z_top + dz) + dy, z_top + dz)))
        g_chr.append(row)
    objs.append(create_mesh_object("Grille_Top_ChromeTrim", build_grid_bmesh(g_chr, closed_u=True),
                                   mat_name="chrome", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    # 2. Пять чётких горизонтальных чёрных ламелей решётки Opel Astra G 1998 (фото 01!)
    for il, z_bar in enumerate([0.568, 0.588, 0.608, 0.628, 0.648]):
        xw = BS.eval_grille_half_w(z_bar) - 0.004
        g_slat = []
        for dz, dy in [(-0.0042, -0.024), (-0.0042, 0.001), (0.0042, 0.000), (0.0042, -0.024)]:
            row = [Vector((-xw + 2.0 * xw * k / 15.0,
                           BS.eval_front_face_y(-xw + 2.0 * xw * k / 15.0, z_bar + dz) + dy,
                           z_bar + dz)) for k in range(16)]
            g_slat.append(row)
        objs.append(create_mesh_object(f"Grille_Black_Slat_{il+1}",
                                       build_grid_bmesh(g_slat, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # 3. Крупная 3D-эмблема OPEL BLITZ по центру решётки (по касательной наклона!)
    z_em = 0.610
    y_em = BS.eval_front_face_y(0.0, z_em) + 0.005
    dy_em = BS.eval_front_face_y(0.0, z_em + 0.05) - BS.eval_front_face_y(0.0, z_em - 0.05)
    tilt_em = -math.atan2(dy_em, 0.10)
    em_piv = make_empty("Front_OpelBlitz_Pivot", location=(0.0, y_em, z_em),
                        rotation=(tilt_em, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.extend(build_opel_blitz_3d("Front_OpelBlitz", radius=0.048, depth=0.013,
                                    axis="Y", face_sign=1, col=col, parent=em_piv, backing=True))

    # 4. Передняя объёмная 4-сторонняя рамка номера GG AG 198 с полосой DriveSim.org!
    z_fp = 0.428
    y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.016
    dy_fp = BS.eval_front_face_y(0.0, z_fp + 0.05) - BS.eval_front_face_y(0.0, z_fp - 0.05)
    tilt_fp = -math.atan2(dy_fp, 0.10)
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, z_fp),
                         rotation=(tilt_fp, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_box("Front_License_Plate_Plinth", size=(0.530, 0.028, 0.128),
                         location=(0.0, -0.015, -0.004), bevel=0.003,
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


def _build_headlights_astra_g(col, parent):
    """
    Характерные скруглённо-трапециевидные хрустальные фары Opel Astra G (1998, фото 01!):
    - внутренний край наклонён строго вдоль трапеции решётки (BS.eval_grille_half_w(z) + 5 мм);
    - прозрачный хрустальный колпак, светло-хромированный многогранный корпус-маска;
    - двойные отражатели H7 (ближний наружный) + HB3 (дальний внутренний) с галогенными лампами и колпачками;
    - встроенный наружный угловой поворотник с видимой оранжевой лампой (amber_bulb)!
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        z_bot = 0.550
        x_out_base = 0.732
        nx, nz = 18, 10

        def hl_pt(u, v, y_off=0.0):
            # Предварительная оценка Z для расчёта наклонного внутреннего края вдоль трапеции решётки!
            z_est = z_bot + 0.125 * v
            x_in_v = BS.eval_grille_half_w(z_est) + 0.005
            x_mag = x_in_v + (x_out_base - x_in_v) * u
            z_top = BS.eval_headlight_top_z(x_mag)
            # Скруглённый наружный верхний угол фары Astra G (фото 01!)
            if u > 0.80 and v > 0.65:
                kr = ((u - 0.80) / 0.20) * ((v - 0.65) / 0.35)
                z_top -= 0.016 * (kr ** 1.5)
            z = z_bot + (z_top - z_bot) * v
            y = BS.eval_front_face_y(x_mag, z) + y_off
            if u > 0.70:
                k = (u - 0.70) / 0.30
                y_wing = 1.888 + 0.044 * (v ** 1.15)
                y = y * (1.0 - k * 0.55) + (y_wing + y_off) * (k * 0.55)
                x_wing = BS.eval_body_side_x(y, z, include_wheel_flare=False) - 0.002
                x_mag = x_mag * (1.0 - k * 0.45) + x_wing * (k * 0.45)
            return Vector((side * x_mag, y, z))

        # 1. Прозрачный хрустальный поликарбонатный колпак фары
        g_lens = [[hl_pt(ix / (nx - 1), iz / (nz - 1), y_off=0.001) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_lens = [list(reversed(r)) for r in g_lens]
        lens_o = create_mesh_object(f"Headlight_Lens_{tag}", build_grid_bmesh(g_lens),
                                    mat_name="glass_headlight", col=col, parent=parent,
                                    smooth=True, edge_split_deg=None)
        add_subsurf(lens_o, 1, 1)
        objs.append(lens_o)

        # 2. Хрустальная хромированная задняя стенка + герметичный чёрный корпус + резиновый уплотнитель
        g_back_hl = [[hl_pt(ix / (nx - 1), iz / (nz - 1), y_off=-0.088) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_back_hl = [list(reversed(r)) for r in g_back_hl]
        objs.append(create_mesh_object(f"Headlight_Backplate_{tag}", build_grid_bmesh(g_back_hl),
                                       mat_name="alloy_silver", col=col, parent=parent, smooth=True))

        perim = []
        for k in range(10):
            perim.append((k / 9.0, 0.0))
        for k in range(1, 6):
            perim.append((1.0, k / 5.0))
        for k in range(1, 10):
            perim.append((1.0 - k / 9.0, 1.0))
        for k in range(1, 5):
            perim.append((0.0, 1.0 - k / 5.0))
        g_box = [
            [hl_pt(u, v, y_off=-0.003) for (u, v) in perim],
            [hl_pt(u, v, y_off=-0.090) for (u, v) in perim],
        ]
        objs.append(create_mesh_object(f"Headlight_HousingWalls_{tag}", build_grid_bmesh(g_box, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        seal_pts = [hl_pt(u, v, y_off=-0.002) for (u, v) in perim]
        objs.append(make_tube_along_points(f"Headlight_Seal_{tag}", seal_pts, radius=0.0036, segments=6,
                                           samples=len(seal_pts), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # 3. Двойные хрустальные отражатели H7 (ближний) + HB3 (дальний) + угловой поворотник (фото 01!)
        modules = [
            (0.24, 0.48, 0.044, 0.036, "HighBeam_HB3", "chrome"),
            (0.56, 0.50, 0.050, 0.038, "LowBeam_H7",   "chrome"),
            (0.84, 0.46, 0.025, 0.030, "CornerTurn",   "amber_bulb"),
        ]
        for (um, vm, rad, dep, mtag, mat_core) in modules:
            p_front = hl_pt(um, vm, y_off=-0.009)
            p_c = p_front + Vector((0.0, -dep * 0.50, 0.0))
            yaw_m = -side * (0.08 + 0.18 * um)
            objs.append(make_hollow_cylinder(f"HL_{mtag}_Bowl_{tag}", r_outer=rad, r_inner=rad * 0.78,
                                             depth=dep, segments=32, axis="Y", location=p_c,
                                             rotation=(0.0, 0.0, yaw_m), mat_name="mirror_chrome",
                                             col=col, parent=parent))
            objs.append(make_cylinder(f"HL_{mtag}_Back_{tag}", radius=rad * 0.80, depth=0.008,
                                      segments=26, axis="Y",
                                      location=p_c + Vector((0.0, -dep * 0.45, 0.0)),
                                      rotation=(0.0, 0.0, yaw_m), mat_name="mirror_chrome",
                                      col=col, parent=parent))
            objs.append(make_hollow_cylinder(f"HL_{mtag}_Bezel_{tag}", r_outer=rad + 0.004, r_inner=rad - 0.003,
                                             depth=0.007, segments=32, axis="Y",
                                             location=p_front - Vector((0.0, 0.004, 0.0)),
                                             rotation=(0.0, 0.0, yaw_m), mat_name="chrome",
                                             col=col, parent=parent))
            if mtag == "CornerTurn":
                # Характерный оранжевый угловой поворотник Astra G (фото 01!)
                objs.append(make_cylinder(f"HL_AmberBulb_{tag}", radius=rad * 0.62, depth=0.024,
                                          segments=20, axis="Y",
                                          location=p_c + Vector((0.0, 0.005, 0.0)),
                                          rotation=(0.0, 0.0, yaw_m), mat_name="amber_bulb",
                                          col=col, parent=parent))
            else:
                objs.append(make_cylinder(f"HL_{mtag}_BulbCap_{tag}", radius=0.012, depth=0.032,
                                          segments=18, axis="Y",
                                          location=p_c + Vector((0.0, 0.004, 0.0)),
                                          rotation=(0.0, 0.0, yaw_m), mat_name="machined_steel",
                                          col=col, parent=parent))
                objs.append(make_cylinder(f"HL_{mtag}_BulbTip_{tag}", radius=0.008, depth=0.010,
                                          segments=16, axis="Y",
                                          location=p_c + Vector((0.0, 0.018, 0.0)),
                                          rotation=(0.0, 0.0, yaw_m), mat_name="chrome",
                                          col=col, parent=parent))
    return objs


def _build_taillights_caravan(col, parent):
    """
    ВЫСОКИЕ ВЕРТИКАЛЬНЫЕ ЗАКРУГЛЁННЫЕ ЗАДНИЕ ФОНАРИ OPEL ASTRA G CARAVAN (1998, фото 03!):
    - поднимаются от линии бампера Z=0.550 высоко вверх до Z=1.085 (на D-стойке с плавным закруглением вершины!);
    - 3 контрастные изолированные секции (снизу вверх, 1-в-1 с фото 03 и заданием!):
      * Нижняя  (Z=0.550..0.720): крупная рубиново-красная секция (габарит / ПТФ / катафот);
      * Средняя (Z=0.724..0.858): дымчато-прозрачная полоса (нижняя зона — белый задний ход,
        верхняя зона — дымчато-оранжевый поворотник с янтарной лампой!);
      * Верхняя (Z=0.862..1.085): сужающийся закруглённый красный верх (стоп-сигнал!).
    """
    objs = []
    z_bot, z_top = 0.550, 1.080

    for side, tag in [(-1, "L"), (1, "R")]:
        def tl_pt(u, v, depth_off=0.0):
            # u: 0 (внутр. край у 5-й двери) -> 0.72 (задний угол) -> 1.0 (боковина крыла/D-стойки BS.eval_tl_side_cut_y!)
            # v: 0 (Z=0.550) -> 1 (Z=1.080, плавное закругление вершины на D-стойке!)
            z = z_bot + (z_top - z_bot) * v
            x_in = BS.eval_tailgate_width_x(z) + 0.004
            y_sc = BS.eval_tl_side_cut_y(z)
            x_side_full = (BS.eval_body_side_x(y_sc, z, include_wheel_flare=False) if z <= 0.942
                           else BS.eval_greenhouse_side_x(y_sc, z))
            x_corner = x_side_full - 0.028
            if u <= 0.72:
                t = u / 0.72
                x_mag = x_in + (x_corner - x_in) * t
                y = BS.eval_rear_face_y(x_mag, z)
                n_out = Vector((side * 0.24 * (t ** 1.4), -1.0, 0.0)).normalized()
            else:
                t = (u - 0.72) / 0.28
                y_c = BS.eval_rear_face_y(x_corner, z)
                y = y_c * (1.0 - t) + y_sc * t
                x_mag = x_corner * (1.0 - t) + x_side_full * t
                n_out = Vector((side * (0.24 + 0.76 * t), -(1.0 - 0.76 * t), 0.0)).normalized()
            return Vector((side * x_mag, y, z)) + n_out * depth_off

        # 1. Глубокий замкнутый тёмный корпус фонаря + резиновый периметральный уплотнитель
        nu_h, nv_h = 14, 18
        g_hsg = [[tl_pt(iu / (nu_h - 1), iv / (nv_h - 1), depth_off=-0.050) for iu in range(nu_h)] for iv in range(nv_h)]
        if side > 0:
            g_hsg = [list(reversed(r)) for r in g_hsg]
        objs.append(create_mesh_object(f"Taillight_HousingBack_{tag}", build_grid_bmesh(g_hsg),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

        tl_perim = []
        for k in range(10):
            tl_perim.append((k / 9.0, 0.0))
        for k in range(1, 13):
            tl_perim.append((1.0, k / 12.0))
        for k in range(1, 10):
            tl_perim.append((1.0 - k / 9.0, 1.0))
        for k in range(1, 12):
            tl_perim.append((0.0, 1.0 - k / 12.0))
        g_tl_walls = [
            [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim],
            [tl_pt(u, v, depth_off=-0.050) for (u, v) in tl_perim],
        ]
        objs.append(create_mesh_object(f"Taillight_HousingWalls_{tag}",
                                       build_grid_bmesh(g_tl_walls, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        seal_p = [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim]
        objs.append(make_tube_along_points(f"Taillight_Seal_{tag}", seal_p, radius=0.0040, segments=6,
                                           samples=len(seal_p), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # 2. Секции вертикального фонаря Astra G Caravan (снизу вверх: Рубин -> ЗХ прозрачный -> Дымчато-оранжевый поворотник -> Красный закруглённый верх!)
        sections = [
            ("TopRed",      0.585, 0.992, "taillight_red",    "taillight_reflector_red"),
            ("MidTurn",     0.455, 0.578, "taillight_amber",  "alloy_silver"),
            ("MidReverse",  0.326, 0.448, "taillight_clear",  "alloy_silver"),
            ("BotRed",      0.008, 0.318, "taillight_red",    "taillight_reflector_red"),
        ]
        for s_tag, v0, v1, lens_mat, refl_mat in sections:
            nv_s = 8 if s_tag == "TopRed" else 5
            g_l = [[tl_pt(iu / 13.0, v0 + (v1 - v0) * iv / (nv_s - 1), depth_off=0.001) for iu in range(14)] for iv in range(nv_s)]
            g_r = [[tl_pt(0.04 + 0.90 * iu / 11.0, v0 + 0.015 + (v1 - v0 - 0.03) * iv / 4.0, depth_off=-0.025)
                    for iu in range(12)] for iv in range(5)]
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

        # Горизонтальные тёмные перегородки между камерами фонаря
        for idiv, v_div in enumerate([0.322, 0.452, 0.582]):
            g_dv = [
                [tl_pt(iu / 12.0, v_div, depth_off=-0.044) for iu in range(13)],
                [tl_pt(iu / 12.0, v_div, depth_off=-0.002) for iu in range(13)],
            ]
            if side > 0:
                g_dv = [list(reversed(r)) for r in g_dv]
            objs.append(create_mesh_object(f"Taillight_ChamberDivider_{idiv+1}_{tag}",
                                           build_grid_bmesh(g_dv), mat_name="trim_black_matte",
                                           col=col, parent=parent, smooth=False))

        # Внутренние круглые параболы и лампы
        bulbs = [
            (0.42, 0.72, 0.030, "StopTop",   "taillight_reflector_red"),
            (0.45, 0.51, 0.025, "TurnAmber", "amber_bulb"),
            (0.45, 0.39, 0.024, "Reverse",   "taillight_clear"),
            (0.45, 0.16, 0.032, "TailFog",   "taillight_reflector_red"),
        ]
        for (ub, vb, rb, btag, bmat) in bulbs:
            pb = tl_pt(ub, vb, depth_off=-0.025)
            objs.append(make_hollow_cylinder(f"TL_{btag}_Cup_{tag}", r_outer=rb, r_inner=rb * 0.72,
                                             depth=0.022, segments=20, axis="Y", location=pb,
                                             mat_name="mirror_chrome", col=col, parent=parent))
            objs.append(make_cylinder(f"TL_{btag}_Bulb_{tag}", radius=rb * 0.45, depth=0.018,
                                      segments=14, axis="Y", location=pb + Vector((0.0, -0.006, 0.0)),
                                      mat_name=bmat, col=col, parent=parent))
    return objs


def _build_cowl_wipers_windshield_seal(col, parent):
    """Открытый проём лобового стекла с уплотнителем (БЕЗ стекла!), жабо и 2 передних дворника."""
    objs = []
    ws_pts = []
    for k in range(11):
        x = -0.73 + 1.46 * k / 10.0
        y = 0.892 + 0.024 * (1.0 - (x / 0.73) ** 2)
        z = BS.eval_hood_z(x, y) - 0.006
        ws_pts.append(Vector((x, y, z)))
    for k in range(1, 9):
        t = k / 8.0
        y = 0.892 * (1.0 - t) + 0.232 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((xr - 0.035, y, zr - 0.010)))
    for k in range(1, 11):
        x = 0.562 - 1.124 * k / 10.0
        ws_pts.append(Vector((x, 0.232, BS.eval_roof_z(x, 0.232) - 0.008)))
    for k in range(1, 8):
        t = k / 8.0
        y = 0.232 * (1.0 - t) + 0.892 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((-(xr - 0.035), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_pts, radius=0.007, segments=8,
                                       samples=len(ws_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    g_cowl = []
    for y_c, dz_c in [(0.865, -0.014), (0.910, -0.012), (0.960, -0.020)]:
        row = []
        for ix in range(16):
            x = -0.71 + 1.42 * ix / 15.0
            row.append(Vector((x, y_c, BS.eval_hood_z(x, y_c) + dz_c)))
        g_cowl.append(row)
    objs.append(create_mesh_object("Cowl_Plenum_Grille", build_grid_bmesh(g_cowl, flange_depth=0.016, flange_dir=(0, 0, -1)),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    for w_tag, x_sp, x_end, y_end in [("L", -0.06, -0.60, 0.880), ("R", 0.54, 0.04, 0.895)]:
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
        x_b0 = x_end + (0.23 if w_tag == "L" else 0.21)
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
    Двухсторонний крышный световой короб 'Driving School' на крыше Opel Astra G Caravan
    между продольными рейлингами (X = ±0.514 -> hw = 0.480 м, 0 оверлапов!) и перед задней антенной!
    """
    objs = []
    y_c = -0.450
    hw = 0.480
    z_roof_mid = BS.eval_roof_z(0.0, y_c)
    z_base = z_roof_mid + 0.012
    h_box = 0.145
    z_top = z_base + h_box

    for x_f, ftag in [(-0.39, "L"), (0.0, "C"), (0.39, "R")]:
        z_rf = BS.eval_roof_z(x_f, y_c)
        h_leg = max(0.016, (z_base + 0.006) - (z_rf - 0.004))
        objs.append(make_box(f"RoofSign_RubberPad_{ftag}", size=(0.108, 0.165, 0.012),
                             location=(x_f, y_c, z_rf + 0.002), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"RoofSign_FootBracket_{ftag}", size=(0.070, 0.118, h_leg),
                             location=(x_f, y_c, z_rf + h_leg * 0.5), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    objs.append(make_box("RoofSign_BasePlinth", size=(hw * 2.0 + 0.012, 0.146, 0.022),
                         location=(0.0, y_c, z_base + 0.004), bevel=0.005,
                         mat_name="roof_sign_frame_blue", col=col, parent=parent))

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
    objs.append(create_mesh_object("RoofSign_FrameHousing", build_grid_bmesh(g_body, closed_v=True),
                                   mat_name="roof_sign_frame_blue", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"RoofSign_EndCap_{tag}", size=(0.016, 0.122, h_box - 0.018),
                             location=(side * hw, y_c, z_base + h_box * 0.5 + 0.004), bevel=0.006,
                             mat_name="roof_sign_frame_blue", col=col, parent=parent))

    hw_p = hw - 0.016
    z_p0, z_p1 = z_base + 0.018, z_top - 0.016
    g_pf = [
        [Vector(( hw_p, y_c + 0.069, z_p0)), Vector((-hw_p, y_c + 0.069, z_p0))],
        [Vector(( hw_p, y_c + 0.058, z_p1)), Vector((-hw_p, y_c + 0.058, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Front", g_pf, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    g_pr = [
        [Vector((-hw_p, y_c - 0.069, z_p0)), Vector(( hw_p, y_c - 0.069, z_p0))],
        [Vector((-hw_p, y_c - 0.058, z_p1)), Vector(( hw_p, y_c - 0.058, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Rear", g_pr, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    # Задняя штыревая антенна Opel Astra G Caravan на крыше (фото 03!)
    y_ant = -1.720
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.036, 0.062, 0.022),
                         location=(0.0, y_ant, z_ant + 0.008), bevel=0.007,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Roof_Antenna_Mast",
        [(0.0, y_ant - 0.008, z_ant + 0.016), (0.0, y_ant - 0.170, z_ant + 0.250)],
        radius=0.0032, segments=8, samples=8, mat_name="rubber_black", col=col, parent=parent
    ))
    return objs


def build_exterior_details(root_parent):
    """Собирает всю оптику, трапециевидную решётку Opel 1998, передний номер, жабо, антенну и короб Driving School."""
    col = get_or_create_collection("03_Exterior_Details_Optics")
    _build_front_grille_and_plate(col, root_parent)
    _build_headlights_astra_g(col, root_parent)
    _build_taillights_caravan(col, root_parent)
    _build_cowl_wipers_windshield_seal(col, root_parent)
    _build_roof_driving_school_sign_and_antenna(col, root_parent)
