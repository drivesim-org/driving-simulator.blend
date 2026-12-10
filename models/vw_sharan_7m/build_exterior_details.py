# -*- coding: utf-8 -*-
"""
Детали экстерьера VW Sharan I (7M, 1995–1999 Original Shape):
- Компактная округло-трапециевидная матово-чёрная 3-ламельная решётка радиатора VW
  с крупной 3D-эмблемой VW по центру (между фарами, как на оригинальном Sharan I 1995–1999!);
- Передняя объёмная 4-сторонняя рамка номера WOB SH 197 (TÜV 99) с полосой DriveSim.org;
- Широкие рифлёные стеклянные фары H1/H7 + изогнутые прозрачно-белые угловые поворотники
  с закруглённым наружным краем (1-в-1 по фото 01!);
- Наружные закруглённые угловые задние фонари (верх ЯНТАРНЫЙ поворотник, низ РУБИНОВЫЙ стоп),
  бесшовно продолжающие культовую сплошную горизонтальную бленду 5-й двери (1-в-1 по фото 09!);
- Открытый проём огромного лобового стекла (БЕЗ стекла!) с уплотнителем, жабо и 2 дворниками;
- Двухсторонний крышный световой короб 'Driving School' между продольными чёрными рейлингами
  + задняя штыревая радиоантенна на крыше минивэна.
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


def _grille_half_w(z):
    """Трапециевидный профиль полуширины решётки Sharan I (сужается книзу — фото 01!)."""
    t = max(0.0, min(1.0, (z - 0.586) / (0.728 - 0.586)))
    return 0.285 + 0.058 * t


def _build_front_grille_and_plate(col, parent):
    """
    Компактная округло-трапециевидная матово-чёрная 3-ламельная решётка VW Sharan I (1995–1999)
    с 3D-эмблемой VW по центру + объёмная рамка переднего номера WOB SH 197 (DriveSim.org).
    """
    objs = []
    z_bot, z_top = 0.586, 0.728

    # 1. Чёрный внутренний корпус решётки (за 3 горизонтальными ламелями)
    g_back = []
    for iz in range(6):
        z = z_bot + (z_top - z_bot) * iz / 5.0
        xw = _grille_half_w(z)
        row = []
        for ix in range(18):
            x = -xw + 2.0 * xw * ix / 17.0
            y = BS.eval_front_face_y(x, z) - 0.026
            row.append(Vector((x, y, z)))
        g_back.append(row)
    objs.append(create_mesh_object("Grille_Inner_Backing", build_grid_bmesh(g_back),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # 2. Замкнутая скруглённо-трапециевидная чёрная рамка решётки (фото 01!)
    perim_g = []
    # Низ слева направо
    for k in range(10):
        u = -1.0 + 2.0 * k / 9.0
        x = u * _grille_half_w(z_bot)
        perim_g.append((x, z_bot))
    # Правая наклонная стенка вверх
    for k in range(1, 6):
        z = z_bot + (z_top - z_bot) * k / 5.0
        perim_g.append((_grille_half_w(z), z))
    # Верх справа налево
    for k in range(1, 10):
        u = 1.0 - 2.0 * k / 9.0
        x = u * _grille_half_w(z_top)
        perim_g.append((x, z_top))
    # Левая наклонная стенка вниз
    for k in range(1, 5):
        z = z_top - (z_top - z_bot) * k / 5.0
        perim_g.append((-_grille_half_w(z), z))
    pts_g = [Vector((x, BS.eval_front_face_y(x, z) - 0.002, z)) for (x, z) in perim_g]
    objs.append(make_tube_along_points("Grille_Outer_BlackFrame", pts_g, radius=0.0095, segments=8,
                                       samples=len(pts_g), closed=True, mat_name="trim_black_matte",
                                       col=col, parent=parent))

    # 3. Три горизонтальные матово-чёрные ламели решётки VW Sharan I (1995–1999)
    for il, z_bar in enumerate([0.618, 0.656, 0.694]):
        xw = _grille_half_w(z_bar) - 0.004
        g_slat = []
        for dz, dy in [(-0.0065, -0.022), (-0.0065, 0.001), (0.0065, -0.001), (0.0065, -0.022)]:
            row = []
            for k in range(18):
                x = -xw + 2.0 * xw * k / 17.0
                row.append(Vector((x, BS.eval_front_face_y(x, z_bar + dz) + dy, z_bar + dz)))
            g_slat.append(row)
        objs.append(create_mesh_object(f"Grille_Black_Slat_{il+1}",
                                       build_grid_bmesh(g_slat, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

    # 4. Крупная 3D-эмблема VW ровно по центру 3-ламельной решётки (по касательной наклона!)
    z_em = 0.656
    y_em = BS.eval_front_face_y(0.0, z_em) + 0.005
    dy_em = BS.eval_front_face_y(0.0, z_em + 0.05) - BS.eval_front_face_y(0.0, z_em - 0.05)
    tilt_em = -math.atan2(dy_em, 0.10)
    vw_piv = make_empty("Front_VW_Emblem_Pivot", location=(0.0, y_em, z_em),
                        rotation=(tilt_em, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_cylinder("Front_VW_Emblem_Backing", radius=0.048, depth=0.016, segments=36,
                              axis="Y", location=(0.0, -0.006, 0.0), mat_name="gloss_black",
                              col=col, parent=vw_piv))
    objs.append(make_hollow_cylinder("Front_VW_Emblem_Ring", r_outer=0.055, r_inner=0.0475, depth=0.014,
                                     segments=36, axis="Y", location=(0.0, 0.001, 0.0),
                                     mat_name="chrome", col=col, parent=vw_piv))
    for (p1, p2) in [
        ((-0.029, 0.037), (-0.011, -0.037)), ((-0.011, -0.037), (0.000, -0.002)),
        ((0.000, -0.002), (0.011, -0.037)),  ((0.011, -0.037), (0.029, 0.037)),
        ((-0.018, 0.041), (0.000, 0.007)),   ((0.000, 0.007),  (0.018, 0.041)),
    ]:
        objs.append(make_tube_along_points("Front_VW_Emblem_Stroke",
                                           [Vector((p1[0], 0.0072, p1[1])), Vector((p2[0], 0.0072, p2[1]))],
                                           radius=0.0042, segments=8, samples=4,
                                           mat_name="chrome", col=col, parent=vw_piv))

    # 5. Передняя объёмная 4-сторонняя рамка номера WOB SH 197 с нижней полосой DriveSim.org!
    z_fp = 0.448
    y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.015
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


def _build_headlights_sharan(col, parent):
    """
    Широкие рифлёные фары H1/H7 + отдельные изогнутые белые/прозрачные угловые поворотники
    VW Sharan I (1995–1999 Original Shape, 1-в-1 по фото 01!):
    - Основная фара: повторяет скошенную боковину решётки внутри и плавно переходит к повороту снаружи;
      внутри 2 крупных зеркальных рефлектора H7/H1 с лампами, снаружи рифлёное стекло (glass_headlight_fluted)!
    - Отдельный угловой поворотник (прозрачный/белый с вертикальным рифлением и оранжевой лампой внутри),
      мягко заворачивающий на переднее крыло до Y=2.025 с закруглённой наружной кромкой (фото 01!).
    """
    objs = []
    z_bot = 0.586

    for side, tag in [(-1, "L"), (1, "R")]:
        x_split = 0.658  # граница между основной фарой H1/H7 и угловым поворотником!

        def main_hl_pt(u, v, y_off=0.0):
            # u: 0 (скошенный край у решётки) -> 1 (стык с угловым поворотником x_split)
            # v: 0 (низ z_bot) -> 1 (верх у кромки капота)
            z_top_est = BS.eval_headlight_top_z(0.34 + 0.32 * u)
            z = z_bot + (z_top_est - z_bot) * v
            x_in_z = _grille_half_w(z) + 0.010
            x_mag = x_in_z + (x_split - x_in_z) * u
            z_top = BS.eval_headlight_top_z(x_mag)
            z = z_bot + (z_top - z_bot) * v
            y = BS.eval_front_face_y(x_mag, z) + y_off
            return Vector((side * x_mag, y, z))

        def turn_pt(u, v, y_off=0.0):
            # u: 0 (стык с основной фарой x_split) -> 1 (наружный закруглённый край на крыле Y=2.025!)
            # v: 0 (низ) -> 1 (верх)
            # Закругляем наружную кромку поворотника в форме полуовала (фото 01!)
            v_mid = 0.5
            # На наружном конце (u -> 1) сужаем диапазон по вертикали мягкой полуовальной дугой!
            pinch = 1.0 - 0.36 * (max(0.0, (u - 0.55) / 0.45) ** 1.8)
            v_eff = v_mid + (v - v_mid) * pinch
            z_top_s = BS.eval_headlight_top_z(x_split) * (1.0 - u) + BS.eval_z_belt(2.05) * u
            z = z_bot + (z_top_s - z_bot) * v_eff
            y_start = BS.eval_front_face_y(x_split, z)
            y_wing = 2.025 + 0.055 * (v_eff ** 1.15)
            y = y_start * (1.0 - u) + y_wing * u
            x_start = x_split + 0.004
            x_wing = BS.eval_body_side_x(y, z, include_wheel_flare=False) + 0.001
            # Плавная выпуклая дуга угла
            x_mag = x_start * (1.0 - u) + x_wing * u + 0.022 * math.sin(u * math.pi)
            n_out = Vector((side * (0.25 + 0.72 * u), 1.0 - 0.70 * u, 0.0)).normalized()
            return Vector((side * x_mag, y, z)) + n_out * y_off

        # --- ЧАСТЬ A: ОСНОВНАЯ РИФЛЁНАЯ ФАРА H1/H7 ---
        nx, nz = 16, 10
        g_lens = [[main_hl_pt(ix / (nx - 1), iz / (nz - 1), y_off=0.002) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_lens = [list(reversed(r)) for r in g_lens]
        lens_o = create_mesh_object(f"Headlight_MainFlutedLens_{tag}", build_grid_bmesh(g_lens),
                                    mat_name="glass_headlight_fluted", col=col, parent=parent,
                                    smooth=True, edge_split_deg=None)
        assign_planar_uv(lens_o.data, axis="Y")
        add_subsurf(lens_o, 1, 1)
        objs.append(lens_o)

        g_back = [[main_hl_pt(ix / (nx - 1), iz / (nz - 1), y_off=-0.068) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_back = [list(reversed(r)) for r in g_back]
        objs.append(create_mesh_object(f"Headlight_Backplate_{tag}", build_grid_bmesh(g_back),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))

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
            [main_hl_pt(u, v, y_off=-0.002) for (u, v) in perim],
            [main_hl_pt(u, v, y_off=-0.070) for (u, v) in perim],
        ]
        objs.append(create_mesh_object(f"Headlight_HousingWalls_{tag}", build_grid_bmesh(g_box, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        seal_pts = [main_hl_pt(u, v, y_off=-0.001) for (u, v) in perim]
        objs.append(make_tube_along_points(f"Headlight_MainSeal_{tag}", seal_pts, radius=0.0042, segments=6,
                                           samples=len(seal_pts), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # Два крупных параболических рефлектора H7 (ближний снаружи) и H1 (дальний внутри)
        for (um, vm, rad, dep, mtag) in [
            (0.72, 0.50, 0.056, 0.048, "LowBeam_H7"),
            (0.26, 0.50, 0.050, 0.045, "HighBeam_H1"),
        ]:
            p_front = main_hl_pt(um, vm, y_off=-0.009)
            p_c = p_front + Vector((0.0, -dep * 0.50, 0.0))
            yaw_m = -side * (0.10 + 0.14 * um)
            objs.append(make_hollow_cylinder(f"HL_{mtag}_Bowl_{tag}", r_outer=rad, r_inner=rad * 0.78,
                                             depth=dep, segments=28, axis="Y", location=p_c,
                                             rotation=(0.0, 0.0, yaw_m), mat_name="mirror_chrome",
                                             col=col, parent=parent))
            objs.append(make_cylinder(f"HL_{mtag}_BulbCap_{tag}", radius=0.014, depth=0.048,
                                      segments=16, axis="Y", location=p_c - Vector((0.0, 0.004, 0.0)),
                                      rotation=(0.0, 0.0, yaw_m), mat_name="machined_steel",
                                      col=col, parent=parent))
            objs.append(make_hollow_cylinder(f"HL_{mtag}_ChromeBezel_{tag}", r_outer=rad + 0.004, r_inner=rad - 0.003,
                                             depth=0.008, segments=28, axis="Y",
                                             location=p_front - Vector((0.0, 0.004, 0.0)),
                                             rotation=(0.0, 0.0, yaw_m), mat_name="chrome",
                                             col=col, parent=parent))

        # --- ЧАСТЬ B: ИЗОГНУТЫЙ БЕЛЫЙ/ПРОЗРАЧНЫЙ УГЛОВОЙ ПОВОРОТНИК (ФОТО 01!) ---
        nt_u, nt_v = 12, 8
        g_tl = [[turn_pt(iu / (nt_u - 1), iv / (nt_v - 1), y_off=0.002) for iu in range(nt_u)] for iv in range(nt_v)]
        g_tb = [[turn_pt(iu / (nt_u - 1), iv / (nt_v - 1), y_off=-0.042) for iu in range(nt_u)] for iv in range(nt_v)]
        if side < 0:
            g_tl = [list(reversed(r)) for r in g_tl]
            g_tb = [list(reversed(r)) for r in g_tb]
        tl_o = create_mesh_object(f"Headlight_CornerTurnLens_{tag}", build_grid_bmesh(g_tl),
                                  mat_name="glass_corner_turn_clear", col=col, parent=parent,
                                  smooth=True, edge_split_deg=None)
        assign_planar_uv(tl_o.data, axis="Y")
        add_subsurf(tl_o, 1, 1)
        objs.append(tl_o)
        objs.append(create_mesh_object(f"Headlight_CornerTurnBack_{tag}", build_grid_bmesh(g_tb),
                                       mat_name="alloy_silver", col=col, parent=parent, smooth=True))

        t_perim = []
        for k in range(8):
            t_perim.append((k / 7.0, 0.0))
        for k in range(1, 6):
            t_perim.append((1.0, k / 5.0))
        for k in range(1, 8):
            t_perim.append((1.0 - k / 7.0, 1.0))
        for k in range(1, 5):
            t_perim.append((0.0, 1.0 - k / 5.0))
        g_tbox = [
            [turn_pt(u, v, y_off=-0.001) for (u, v) in t_perim],
            [turn_pt(u, v, y_off=-0.044) for (u, v) in t_perim],
        ]
        objs.append(create_mesh_object(f"Headlight_CornerTurnWalls_{tag}", build_grid_bmesh(g_tbox, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        t_seal = [turn_pt(u, v, y_off=-0.001) for (u, v) in t_perim]
        objs.append(make_tube_along_points(f"Headlight_CornerTurnSeal_{tag}", t_seal, radius=0.0038, segments=6,
                                           samples=len(t_seal), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))
        # Тёплая янтарная лампа внутри прозрачного углового поворотника
        p_tb = turn_pt(0.45, 0.50, y_off=-0.022)
        objs.append(make_cylinder(f"Headlight_CornerTurnBulb_{tag}", radius=0.017, depth=0.024, segments=18,
                                  axis="Y", location=p_tb, rotation=(0.0, 0.0, -side * 0.55),
                                  mat_name="amber_bulb", col=col, parent=parent))
    return objs


def _build_taillights_sharan(col, parent):
    """
    Наружные закруглённые угловые задние фонари VW Sharan I (1995–1999 Original Shape, ФОТО 09!):
    - Точно продолжают горизонтальную сплошную световую бленду 5-й двери (Z = 0.806..1.024)!
    - Плавное овальное скругление наружной кромки, заворачивающей на заднее крыло к Y=-2.142;
    - Две яркие изолированные секции (1-в-1 по фото 09!):
      * Верхняя (Z=0.916..1.022): богатый ЯНТАРНЫЙ поворотник (taillight_amber + reflector_amber);
      * Нижняя  (Z=0.808..0.912): глубокий РУБИНОВО-КРАСНЫЙ габарит/стоп (taillight_red + reflector_red);
    - Чёрная горизонтальная перемычка + чёрный резиновый периметральный уплотнитель!
    """
    objs = []
    z_bot, z_mid, z_top = 0.812, 0.915, 1.018
    y_side_cut = -2.140

    for side, tag in [(-1, "L"), (1, "R")]:
        def tl_pt(u, v, depth_off=0.0):
            # Мягкое овальное скругление наружной капсулы Sharan I (1-в-1 по фото 09!)
            pinch = 1.0 - 0.34 * (max(0.0, (u - 0.56) / 0.44) ** 1.7)
            v_eff = 0.5 + (v - 0.5) * pinch
            z = z_bot + (z_top - z_bot) * v_eff
            x_in = BS.eval_tailgate_width_x(z) + 0.003
            x_corner = BS.eval_body_side_x(y_side_cut, z, include_wheel_flare=False) - 0.024
            if u <= 0.65:
                t = u / 0.65
                x_mag = x_in + (x_corner - x_in) * t
                y = BS.eval_rear_face_y(x_mag, z)
                n_out = Vector((side * 0.26 * (t ** 1.4), -1.0, 0.0)).normalized()
            else:
                t = (u - 0.65) / 0.35
                y_c = BS.eval_rear_face_y(x_corner, z)
                y = y_c * (1.0 - t) + y_side_cut * t
                x_side = BS.eval_body_side_x(y, z, include_wheel_flare=False)
                x_mag = x_corner * (1.0 - t) + x_side * t
                n_out = Vector((side * (0.26 + 0.74 * t), -(1.0 - 0.74 * t), 0.0)).normalized()
            return Vector((side * x_mag, y, z)) + n_out * depth_off

        # 1. Глубокий замкнутый тёмный корпус наружного фонаря
        nu_h, nv_h = 14, 10
        g_hsg = [[tl_pt(iu / (nu_h - 1), iv / (nv_h - 1), depth_off=-0.048) for iu in range(nu_h)] for iv in range(nv_h)]
        if side > 0:
            g_hsg = [list(reversed(r)) for r in g_hsg]
        objs.append(create_mesh_object(f"Taillight_OuterHousingBack_{tag}", build_grid_bmesh(g_hsg),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

        tl_perim = []
        for k in range(10):
            tl_perim.append((k / 9.0, 0.0))
        for k in range(1, 8):
            tl_perim.append((1.0, k / 7.0))
        for k in range(1, 10):
            tl_perim.append((1.0 - k / 9.0, 1.0))
        for k in range(1, 7):
            tl_perim.append((0.0, 1.0 - k / 7.0))
        g_tl_walls = [
            [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim],
            [tl_pt(u, v, depth_off=-0.048) for (u, v) in tl_perim],
        ]
        objs.append(create_mesh_object(f"Taillight_OuterHousingWalls_{tag}",
                                       build_grid_bmesh(g_tl_walls, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        # Чёрный периметральный уплотнитель фонаря
        seal_p = [tl_pt(u, v, depth_off=-0.001) for (u, v) in tl_perim]
        objs.append(make_tube_along_points(f"Taillight_OuterSeal_{tag}", seal_p, radius=0.0042, segments=6,
                                           samples=len(seal_p), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # 2. Две яркие секции наружного фонаря Sharan I: верх ЯНТАРНЫЙ (поворот), низ РУБИНОВЫЙ (стоп/габарит)!
        sections = [
            ("TopAmber", 0.515, 0.990, "taillight_amber", "taillight_reflector_amber"),
            ("BotRuby",  0.010, 0.485, "taillight_red",   "taillight_reflector_red"),
        ]
        for s_tag, v0, v1, lens_mat, refl_mat in sections:
            g_l = [[tl_pt(iu / 13.0, v0 + (v1 - v0) * iv / 5.0, depth_off=0.007) for iu in range(14)] for iv in range(6)]
            g_r = [[tl_pt(0.04 + 0.90 * iu / 11.0, v0 + 0.02 + (v1 - v0 - 0.04) * iv / 4.0, depth_off=-0.016)
                    for iu in range(12)] for iv in range(5)]
            if side < 0:
                g_l = [list(reversed(r)) for r in g_l]
                g_r = [list(reversed(r)) for r in g_r]
            lo = create_mesh_object(f"Taillight_Outer_{s_tag}_Lens_{tag}",
                                    build_grid_bmesh(g_l, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=lens_mat, col=col, parent=parent, smooth=True)
            ro = create_mesh_object(f"Taillight_Outer_{s_tag}_Reflector_{tag}",
                                    build_grid_bmesh(g_r, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=refl_mat, col=col, parent=parent, smooth=True)
            assign_planar_uv(lo.data, axis="Y")
            assign_planar_uv(ro.data, axis="Y")
            objs.append(lo)
            objs.append(ro)

        # Горизонтальная чёрная разделительная планка между янтарным верхом и рубиновым низом (фото 09!)
        g_dv = [
            [tl_pt(iu / 12.0, 0.50, depth_off=-0.044) for iu in range(13)],
            [tl_pt(iu / 12.0, 0.50, depth_off=0.001) for iu in range(13)],
        ]
        if side > 0:
            g_dv = [list(reversed(r)) for r in g_dv]
        objs.append(create_mesh_object(f"Taillight_OuterDivider_{tag}", build_grid_bmesh(g_dv),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        # Внутренние круглые отражатели и лампы
        for (ub, vb, rb, btag, bmat) in [
            (0.42, 0.75, 0.032, "TurnAmber", "amber_bulb"),
            (0.42, 0.25, 0.034, "BrakeRuby", "taillight_reflector_red"),
        ]:
            pb = tl_pt(ub, vb, depth_off=-0.024)
            objs.append(make_hollow_cylinder(f"TL_Outer_{btag}_Cup_{tag}", r_outer=rb, r_inner=rb * 0.72,
                                             depth=0.020, segments=20, axis="Y", location=pb,
                                             mat_name="mirror_chrome", col=col, parent=parent))
            objs.append(make_cylinder(f"TL_Outer_{btag}_Bulb_{tag}", radius=rb * 0.45, depth=0.016,
                                      segments=14, axis="Y", location=pb + Vector((0.0, -0.005, 0.0)),
                                      mat_name=bmat, col=col, parent=parent))
    return objs


def _build_cowl_wipers_windshield_seal(col, parent):
    """
    Открытый проём огромного покатого лобового стекла VW Sharan I (БЕЗ стекла — прямой обзор в салон!),
    чёрный резиновый периметральный уплотнитель, жабо ниже кромки капота и 2 длинных MPV-дворника!
    """
    objs = []

    # 1. Периметральный резиновый уплотнитель огромного лобового стекла (Y=1.355 -> Y=0.462!)
    ws_pts = []
    for k in range(11):
        x = -0.78 + 1.56 * k / 10.0
        y = 1.350 + 0.026 * (1.0 - (x / 0.78) ** 2)
        z = BS.eval_hood_z(x, y) - 0.006
        ws_pts.append(Vector((x, y, z)))
    for k in range(1, 11):
        t = k / 10.0
        y = 1.350 * (1.0 - t) + 0.462 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((xr - 0.036, y, zr - 0.010)))
    for k in range(1, 11):
        x = 0.616 - 1.232 * k / 10.0
        ws_pts.append(Vector((x, 0.462, BS.eval_roof_z(x, 0.462) - 0.008)))
    for k in range(1, 10):
        t = k / 10.0
        y = 0.462 * (1.0 - t) + 1.350 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((-(xr - 0.036), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_pts, radius=0.0075, segments=8,
                                       samples=len(ws_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Пластиковое жабо под задней кромкой капота (строго ниже кромки капота — 0 оверлапов!)
    g_cowl = []
    for y_c, dz_c in [(1.320, -0.014), (1.365, -0.012), (1.415, -0.022)]:
        row = []
        for ix in range(16):
            x = -0.76 + 1.52 * ix / 15.0
            row.append(Vector((x, y_c, BS.eval_hood_z(x, y_c) + dz_c)))
        g_cowl.append(row)
    objs.append(create_mesh_object("Cowl_Plenum_Grille", build_grid_bmesh(g_cowl, flange_depth=0.018, flange_dir=(0, 0, -1)),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # 3. Два длинных передних стеклоочистителя минивэна (лежат вдоль основания лобового — фото 01!)
    for w_tag, x_sp, x_end, y_end in [("L", -0.06, -0.66, 1.345), ("R", 0.60, 0.02, 1.362)]:
        z_sp = BS.eval_hood_z(x_sp, 1.362) - 0.004
        objs.append(make_cylinder(f"Wiper_Spindle_{w_tag}", radius=0.011, depth=0.028, segments=12,
                                  axis="Z", location=(x_sp, 1.362, z_sp),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        z_end = BS.eval_hood_z(x_end, y_end) + 0.005
        objs.append(make_tube_along_points(
            f"Wiper_Arm_{w_tag}",
            [(x_sp, 1.362, z_sp + 0.012), (0.5 * (x_sp + x_end), 1.352, 0.5 * (z_sp + z_end) + 0.018),
             (x_end, y_end, z_end + 0.008)],
            radius=0.0065, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=parent
        ))
        x_b0 = x_end + (0.28 if w_tag == "L" else 0.25)
        x_b1 = x_end - (0.14 if w_tag == "L" else 0.16)
        objs.append(make_tube_along_points(
            f"Wiper_Blade_{w_tag}",
            [(x_b0, y_end + 0.006, BS.eval_hood_z(x_b0, y_end) + 0.006),
             (x_b1, y_end - 0.004, BS.eval_hood_z(x_b1, y_end) + 0.004)],
            radius=0.0068, segments=6, samples=8, mat_name="rubber_black", col=col, parent=parent
        ))
    return objs


def _build_roof_driving_school_sign_and_antenna(col, parent):
    """
    Двухсторонний крышный световой короб 'Driving School' на крыше VW Sharan I (7M):
    - установлен в зоне Y=-0.52 (строго между открытым люком Y=-0.18 и задней антенной Y=-1.86);
    - занимает всю свободную ширину крыши между продольными чёрными рейлингами (hw = 0.530 м,
      при рейлингах на X = ±0.574 м — чистый зазор 28 мм до каждого рейлинга, 0 оверлапов!);
    - конформные прорезиненные опоры плотно стоят на крыше!
    """
    objs = []
    y_c = -0.520
    hw = 0.530
    z_roof_mid = BS.eval_roof_z(0.0, y_c)
    z_base = z_roof_mid + 0.012
    h_box = 0.150
    z_top = z_base + h_box

    for x_f, ftag in [(-0.43, "L"), (0.0, "C"), (0.43, "R")]:
        z_rf = BS.eval_roof_z(x_f, y_c)
        h_leg = max(0.018, (z_base + 0.006) - (z_rf - 0.004))
        objs.append(make_box(f"RoofSign_RubberPad_{ftag}", size=(0.115, 0.170, 0.012),
                             location=(x_f, y_c, z_rf + 0.002), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"RoofSign_FootBracket_{ftag}", size=(0.074, 0.120, h_leg),
                             location=(x_f, y_c, z_rf + h_leg * 0.5), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    objs.append(make_box("RoofSign_BasePlinth", size=(hw * 2.0 + 0.012, 0.148, 0.022),
                         location=(0.0, y_c, z_base + 0.004), bevel=0.005,
                         mat_name="roof_sign_frame_blue", col=col, parent=parent))

    prof_yz = [
        (y_c + 0.070, z_base + 0.012),
        (y_c + 0.058, z_top  - 0.016),
        (y_c + 0.036, z_top),
        (y_c - 0.036, z_top),
        (y_c - 0.058, z_top  - 0.016),
        (y_c - 0.070, z_base + 0.012),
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
        objs.append(make_box(f"RoofSign_EndCap_{tag}", size=(0.016, 0.124, h_box - 0.018),
                             location=(side * hw, y_c, z_base + h_box * 0.5 + 0.004), bevel=0.006,
                             mat_name="roof_sign_frame_blue", col=col, parent=parent))

    hw_p = hw - 0.016
    z_p0, z_p1 = z_base + 0.018, z_top - 0.016
    g_pf = [
        [Vector(( hw_p, y_c + 0.071, z_p0)), Vector((-hw_p, y_c + 0.071, z_p0))],
        [Vector(( hw_p, y_c + 0.060, z_p1)), Vector((-hw_p, y_c + 0.060, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Front", g_pf, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    g_pr = [
        [Vector((-hw_p, y_c - 0.071, z_p0)), Vector(( hw_p, y_c - 0.071, z_p0))],
        [Vector((-hw_p, y_c - 0.060, z_p1)), Vector(( hw_p, y_c - 0.060, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Rear", g_pr, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    # Задняя наклонная штыревая антенна на крыше минивэна (Y=-1.86)
    y_ant = -1.860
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
    """Собирает всю оптику, 3-ламельную решётку Sharan I, передний номер, жабо, антенну и короб Driving School."""
    col = get_or_create_collection("03_Exterior_Details_Optics")
    _build_front_grille_and_plate(col, root_parent)
    _build_headlights_sharan(col, root_parent)
    _build_taillights_sharan(col, root_parent)
    _build_cowl_wipers_windshield_seal(col, root_parent)
    _build_roof_driving_school_sign_and_antenna(col, root_parent)
