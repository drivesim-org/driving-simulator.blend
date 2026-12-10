# -*- coding: utf-8 -*-
"""
Детали экстерьера и оптика Opel Zafira A (1999 Original Shape, до-2001):
- Трапециевидная матово-чёрная решётка радиатора (в стиле Astra G / Zafira A 1999, фото zafiraA_02!)
  с тонкой ХРОМИРОВАННОЙ рамкой, 3 горизонтальными ламелями и крупной 3D-эмблемой Opel Blitz по центру;
- Передняя объёмная 4-сторонняя рамка евро-номера GG ZA 199 (TÜV 01) с полосой DriveSim.org;
- Крупные скруглённо-трапециевидные ХРУСТАЛЬНЫЕ фары (прозрачное стекло, двойные параболические
  хромированные отражатели H7/HB3 + интегрированные угловые поворотники с янтарной лампой — фото zafiraA_02!);
- Высокие вертикальные прямоугольно-скруглённые задние фонари 1999 года по бокам 5-й двери
  (ЯНТАРНЫЙ поворотник сверху, ПРОЗРАЧНЫЙ задний ход по центру, РУБИНОВЫЙ габарит/стоп снизу — стиль 1999!);
- Открытый проём лобового стекла (БЕЗ стекла!) с уплотнителем, жабо и 2 дворниками;
- Двухсторонний крышный световой короб 'Driving School' между чёрными рейлингами + задняя антенна.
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
    make_tube_along_points, add_subsurf, assign_planar_uv, make_opel_blitz_emblem,
)


def _grille_half_w(z):
    """Трапециевидный профиль полуширины решётки Opel Zafira A (1999, стиль Astra G — фото zafiraA_02!)."""
    t = max(0.0, min(1.0, (z - 0.564) / (0.710 - 0.564)))
    return 0.248 + 0.056 * t


def _build_front_grille_and_plate(col, parent):
    """
    Трапециевидная матово-чёрная решётка Opel Zafira A (1999) с тонкой хромированной рамкой,
    3 горизонтальными ламелями и 3D-эмблемой Opel Blitz по центру + номер GG ZA 199 (DriveSim.org).
    """
    objs = []
    z_bot, z_top = 0.564, 0.710

    # 1. Белая окантовка-панель носа кузова между решёткой, фарами и капотом (0 зазоров!)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_cheek = []
        for iz in range(6):
            z = z_bot + (z_top - z_bot) * iz / 5.0
            x0 = _grille_half_w(z) + 0.004
            x1 = x0 + 0.026
            row = []
            for ix in range(4):
                xx = x0 + (x1 - x0) * ix / 3.0
                row.append(Vector((side * xx, BS.eval_front_face_y(xx, z) - 0.002, z)))
            if side < 0:
                row.reverse()
            g_cheek.append(row)
        objs.append(create_mesh_object(f"Front_Nose_GrilleCheek_{tag}",
                                       build_grid_bmesh(g_cheek, flange_depth=0.022, flange_dir=(0, -1, 0)),
                                       mat_name="paint_casablanca_white", col=col, parent=parent, smooth=True))

    # 2. Чёрная внутренняя стенка решётки радиатора
    g_back = []
    for iz in range(6):
        z = z_bot + (z_top - z_bot) * iz / 5.0
        xw = _grille_half_w(z)
        row = []
        for ix in range(18):
            x = -xw + 2.0 * xw * ix / 17.0
            y = BS.eval_front_face_y(x, z) - 0.028
            row.append(Vector((x, y, z)))
        g_back.append(row)
    objs.append(create_mesh_object("Grille_Inner_Backing", build_grid_bmesh(g_back),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # 3. Замкнутая скруглённо-трапециевидная ТОНКАЯ ХРОМИРОВАННАЯ РАМКА решётки Opel (фото zafiraA_02!)
    perim_g = []
    for k in range(10):
        u = -1.0 + 2.0 * k / 9.0
        perim_g.append((u * _grille_half_w(z_bot), z_bot))
    for k in range(1, 6):
        z = z_bot + (z_top - z_bot) * k / 5.0
        perim_g.append((_grille_half_w(z), z))
    for k in range(1, 10):
        u = 1.0 - 2.0 * k / 9.0
        perim_g.append((u * _grille_half_w(z_top), z_top))
    for k in range(1, 5):
        z = z_top - (z_top - z_bot) * k / 5.0
        perim_g.append((-_grille_half_w(z), z))

    pts_chrome = [Vector((x, BS.eval_front_face_y(x, z) + 0.002, z)) for (x, z) in perim_g]
    objs.append(make_tube_along_points("Grille_Outer_ChromeFrame", pts_chrome, radius=0.0075, segments=10,
                                       samples=len(pts_chrome), closed=True, mat_name="chrome",
                                       col=col, parent=parent))
    pts_black = [Vector((x * 0.96, BS.eval_front_face_y(x, z) - 0.005, z)) for (x, z) in perim_g]
    objs.append(make_tube_along_points("Grille_Inner_BlackFrame", pts_black, radius=0.0085, segments=8,
                                       samples=len(pts_black), closed=True, mat_name="trim_black_matte",
                                       col=col, parent=parent))

    # 4. Три горизонтальные матово-чёрные ламели решётки Opel Zafira A (1999)
    for il, z_bar in enumerate([0.600, 0.637, 0.674]):
        xw = _grille_half_w(z_bar) - 0.005
        g_slat = []
        for dz, dy in [(-0.0062, -0.024), (-0.0062, 0.000), (0.0062, -0.002), (0.0062, -0.024)]:
            row = []
            for k in range(18):
                x = -xw + 2.0 * xw * k / 17.0
                row.append(Vector((x, BS.eval_front_face_y(x, z_bar + dz) + dy, z_bar + dz)))
            g_slat.append(row)
        objs.append(create_mesh_object(f"Grille_Black_Slat_{il+1}",
                                       build_grid_bmesh(g_slat, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

    # 5. КРУПНАЯ 3D-ЭМБЛЕМА OPEL BLITZ РОВНО ПО ЦЕНТРУ РЕШЁТКИ (кольцо + молния — фото zafiraA_02!)
    z_em = 0.637
    y_em = BS.eval_front_face_y(0.0, z_em) + 0.005
    dy_em = BS.eval_front_face_y(0.0, z_em + 0.05) - BS.eval_front_face_y(0.0, z_em - 0.05)
    tilt_em = -math.atan2(dy_em, 0.10)
    _, blitz_objs = make_opel_blitz_emblem(
        "Front_Opel_Blitz", radius=0.048, depth=0.012, axis="Y", face_sign=1.0,
        location=(0.0, y_em, z_em), rotation=(tilt_em, 0.0, 0.0),
        col=col, parent=parent, with_backing=True, backing_mat="gloss_black"
    )
    objs.extend(blitz_objs)

    # 6. Передняя объёмная 4-сторонняя рамка евро-номера GG ZA 199 (DriveSim.org)
    z_fp = 0.422
    y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.014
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


def _build_headlights_zafira(col, parent):
    """
    КРУПНЫЕ СКРУГЛЁННО-ТРАПЕЦИЕВИДНЫЕ ХРУСТАЛЬНЫЕ ФАРЫ OPEL ZAFIRA A (1999, фото zafiraA_02 & zafiraA_01):
    - Единый прозрачный хрустальный колпак (glass_headlight_crystal), плавно заворачивающий
      от трапециевидной решётки до переднего крыла (Y = 1.885);
    - Внутри: яркий многосекционный зеркально-хромированный отражатель, двойные параболические
      чаши ближнего (H7 снаружи) и дальнего (HB3 внутри) света с колпачками ламп +
      угловой поворотник в наружном углу фары с тёплой янтарной лампой и рифлёной призмой!
    """
    objs = []
    z_bot = 0.562

    for side, tag in [(-1, "L"), (1, "R")]:
        x_corner_split = 0.620

        def hl_pt(u, v, depth_off=0.0):
            # u: 0.0 (внутренний край у белой щёчки решётки) -> 0.72 (угол фары) -> 1.0 (крыло Y=1.885!)
            # v: 0.0 (низ на стыке с чёрной полосой бампера) -> 1.0 (верх у кромки капота/крыла)
            pinch = 1.0 - 0.06 * (max(0.0, (u - 0.82) / 0.18) ** 1.6)
            v_eff = 0.5 + (v - 0.5) * pinch
            if u <= 0.72:
                t = u / 0.72
                z_top_est = BS.eval_headlight_top_z(0.32 + (x_corner_split - 0.32) * t)
                z = z_bot + (z_top_est - z_bot) * v_eff
                x_in_z = _grille_half_w(z) + 0.028
                x_mag = x_in_z + (x_corner_split - x_in_z) * t
                z_top = BS.eval_headlight_top_z(x_mag) + 0.002
                z = z_bot + (z_top - z_bot) * v_eff
                y = BS.eval_front_face_y(x_mag, z)
                n_out = Vector((side * 0.22 * (t ** 1.4), 1.0, 0.0)).normalized()
            else:
                t = (u - 0.72) / 0.28
                z_top_s = (BS.eval_headlight_top_z(x_corner_split) + 0.002) * (1.0 - t) + BS.eval_z_belt(1.935) * t
                z = z_bot + (z_top_s - z_bot) * v_eff
                y_start = BS.eval_front_face_y(x_corner_split, z)
                y_wing = 1.882 + 0.048 * (v_eff ** 1.15)
                y = y_start * (1.0 - t) + y_wing * t
                x_wing = BS.eval_body_side_x(y, z, include_wheel_flare=False) + 0.002
                x_mag = x_corner_split * (1.0 - t) + x_wing * t + 0.020 * math.sin(t * math.pi)
                n_out = Vector((side * (0.22 + 0.76 * t), 1.0 - 0.72 * t, 0.0)).normalized()
            return Vector((side * x_mag, y, z)) + n_out * depth_off

        nx, nz = 22, 10
        # 1. Прозрачный хрустальный колпак фары (glass_headlight_crystal)
        g_lens = [[hl_pt(ix / (nx - 1), iz / (nz - 1), depth_off=0.003) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_lens = [list(reversed(r)) for r in g_lens]
        lens_o = create_mesh_object(f"Headlight_CrystalLens_{tag}", build_grid_bmesh(g_lens),
                                    mat_name="glass_headlight_crystal", col=col, parent=parent,
                                    smooth=True, edge_split_deg=None)
        assign_planar_uv(lens_o.data, axis="Y")
        add_subsurf(lens_o, 1, 1)
        objs.append(lens_o)

        # 2. Зеркальный хромированный внутренний отражатель-подложка
        g_back = [[hl_pt(ix / (nx - 1), iz / (nz - 1), depth_off=-0.068) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_back = [list(reversed(r)) for r in g_back]
        objs.append(create_mesh_object(f"Headlight_ChromeReflectorBack_{tag}", build_grid_bmesh(g_back),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))

        # 3. Замкнутые стенки корпуса фары + резиновый периметральный уплотнитель
        perim = []
        for k in range(14):
            perim.append((k / 13.0, 0.0))
        for k in range(1, 7):
            perim.append((1.0, k / 6.0))
        for k in range(1, 14):
            perim.append((1.0 - k / 13.0, 1.0))
        for k in range(1, 6):
            perim.append((0.0, 1.0 - k / 6.0))
        g_box = [
            [hl_pt(u, v, depth_off=-0.001) for (u, v) in perim],
            [hl_pt(u, v, depth_off=-0.070) for (u, v) in perim],
        ]
        objs.append(create_mesh_object(f"Headlight_HousingWalls_{tag}", build_grid_bmesh(g_box, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        seal_pts = [hl_pt(u, v, depth_off=0.000) for (u, v) in perim]
        objs.append(make_tube_along_points(f"Headlight_PerimeterSeal_{tag}", seal_pts, radius=0.0040, segments=6,
                                           samples=len(seal_pts), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # 4. Двойные хромированные параболические отражатели (H7 ближний + HB3 дальний) с лампами!
        for (um, vm, rad, dep, mtag) in [
            (0.56, 0.50, 0.056, 0.048, "LowBeam_H7"),
            (0.22, 0.50, 0.048, 0.044, "HighBeam_HB3"),
        ]:
            p_front = hl_pt(um, vm, depth_off=-0.010)
            p_c = p_front + Vector((0.0, -dep * 0.48, 0.0))
            yaw_m = -side * (0.10 + 0.16 * um)
            objs.append(make_hollow_cylinder(f"HL_{mtag}_Bowl_{tag}", r_outer=rad, r_inner=rad * 0.78,
                                             depth=dep, segments=28, axis="Y", location=p_c,
                                             rotation=(0.0, 0.0, yaw_m), mat_name="mirror_chrome",
                                             col=col, parent=parent))
            objs.append(make_cylinder(f"HL_{mtag}_BulbCap_{tag}", radius=0.014, depth=0.046,
                                      segments=16, axis="Y", location=p_c - Vector((0.0, 0.003, 0.0)),
                                      rotation=(0.0, 0.0, yaw_m), mat_name="machined_steel",
                                      col=col, parent=parent))
            objs.append(make_hollow_cylinder(f"HL_{mtag}_ChromeBezel_{tag}", r_outer=rad + 0.004, r_inner=rad - 0.003,
                                             depth=0.008, segments=28, axis="Y",
                                             location=p_front - Vector((0.0, 0.004, 0.0)),
                                             rotation=(0.0, 0.0, yaw_m), mat_name="chrome",
                                             col=col, parent=parent))

        # 5. Интегрированный угловой поворотник в наружном углу фары (янтарная лампа + хромированный рефлектор!)
        p_tb = hl_pt(0.84, 0.50, depth_off=-0.028)
        objs.append(make_hollow_cylinder(f"HL_CornerTurn_Reflector_{tag}", r_outer=0.036, r_inner=0.026,
                                         depth=0.028, segments=20, axis="Y", location=p_tb,
                                         rotation=(0.0, 0.0, -side * 0.55), mat_name="mirror_chrome",
                                         col=col, parent=parent))
        objs.append(make_cylinder(f"HL_CornerTurn_AmberBulb_{tag}", radius=0.017, depth=0.026, segments=18,
                                  axis="Y", location=p_tb + Vector((side * 0.006, 0.006, 0.0)),
                                  rotation=(0.0, 0.0, -side * 0.55), mat_name="amber_bulb",
                                  col=col, parent=parent))

    return objs


def _build_taillights_zafira(col, parent):
    """
    ВЫСОКИЕ ВЕРТИКАЛЬНЫЕ ПРЯМОУГОЛЬНО-СКРУГЛЁННЫЕ ЗАДНИЕ ФОНАРИ OPEL ZAFIRA A (1999 Original Shape, фото c06!):
    - Установлены вертикально по бокам 5-й двери от бампера (Z = 0.562) до поясной линии (Z = 1.044);
    - Мягкое скругление верхней части (каплевидно-прямоугольный контур 1999 года!);
    - 3 контрастных горизонтальных световых отсека (стиль 1999!):
      * Верхняя секция (v = 0.62..0.99): ЯНТАРНЫЙ поворотник (taillight_amber + reflector_amber);
      * Средняя полоса (v = 0.42..0.60): ПРОЗРАЧНО-БЕЛЫЙ задний ход (taillight_clear + reflector_clear);
      * Нижняя секция  (v = 0.01..0.40): РУБИНОВО-КРАСНЫЙ габарит/стоп/ПТФ (taillight_red + reflector_red);
    - Чёрные горизонтальные перегородки + периметральный резиновый уплотнитель + внутренние лампы!
    """
    objs = []
    z_bot, z_top = 0.562, 1.044
    y_side_cut = -2.012

    for side, tag in [(-1, "L"), (1, "R")]:
        def tl_pt(u, v, depth_off=0.0):
            # u: 0 (внутренний вертикальный край у 5-й двери) -> 1 (наружный край ВПЛОТНУЮ к заднему крылу Y=-2.008!)
            # v: 0 (низ у бампера Z=0.562) -> 1 (верх у D-стойки Z=1.044)
            z = z_bot + (z_top - z_bot) * v
            x_in_base = BS.eval_tailgate_width_x(z) + 0.003
            x_side_full = BS.eval_body_side_x(y_side_cut, z, include_wheel_flare=False)
            x_corner = x_side_full - 0.024
            # Плотная бесшовная посадка наружного края вплотную к заднему крылу (0 щелей по вертикали!)
            if u <= 0.66:
                t = u / 0.66
                x_mag = x_in_base + (x_corner - x_in_base) * t
                y = BS.eval_rear_face_y(x_mag, z)
                n_out = Vector((side * 0.28 * (t ** 1.4), -1.0, 0.0)).normalized()
            else:
                t = (u - 0.66) / 0.34
                y_c = BS.eval_rear_face_y(x_corner, z)
                y = y_c * (1.0 - t) + (y_side_cut + 0.004) * t
                x_side = BS.eval_body_side_x(y, z, include_wheel_flare=False) + 0.002
                x_mag = x_corner * (1.0 - t) + x_side * t
                n_out = Vector((side * (0.28 + 0.72 * t), -(1.0 - 0.72 * t), 0.0)).normalized()
            return Vector((side * x_mag, y, z)) + n_out * depth_off

        # 1. Глубокий тёмный корпус вертикального фонаря
        nu_h, nv_h = 12, 16
        g_hsg = [[tl_pt(iu / (nu_h - 1), iv / (nv_h - 1), depth_off=-0.048) for iu in range(nu_h)] for iv in range(nv_h)]
        if side > 0:
            g_hsg = [list(reversed(r)) for r in g_hsg]
        objs.append(create_mesh_object(f"Taillight_HousingBack_{tag}", build_grid_bmesh(g_hsg),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

        tl_perim = []
        for k in range(8):
            tl_perim.append((k / 7.0, 0.0))
        for k in range(1, 12):
            tl_perim.append((1.0, k / 11.0))
        for k in range(1, 8):
            tl_perim.append((1.0 - k / 7.0, 1.0))
        for k in range(1, 11):
            tl_perim.append((0.0, 1.0 - k / 11.0))
        g_walls = [
            [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim],
            [tl_pt(u, v, depth_off=-0.044) for (u, v) in tl_perim],
        ]
        objs.append(create_mesh_object(f"Taillight_HousingWalls_{tag}", build_grid_bmesh(g_walls, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        seal_p = [tl_pt(u, v, depth_off=-0.001) for (u, v) in tl_perim]
        objs.append(make_tube_along_points(f"Taillight_PerimeterSeal_{tag}", seal_p, radius=0.0042, segments=6,
                                           samples=len(seal_p), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # 2. ТРИ ФИРМЕННЫЕ СЕКЦИИ 1999 ГОДА: Янтарный верх / Прозрачный ЗХ середина / Рубиновый низ!
        sections = [
            ("TopAmberTurn",  0.620, 0.990, "taillight_amber", "taillight_reflector_amber"),
            ("MidClearRev",   0.415, 0.605, "taillight_clear", "taillight_reflector_clear"),
            ("BotRubyStop",   0.010, 0.400, "taillight_red",   "taillight_reflector_red"),
        ]
        for s_tag, v0, v1, lens_mat, refl_mat in sections:
            g_l = [[tl_pt(iu / 11.0, v0 + (v1 - v0) * iv / 6.0, depth_off=0.007) for iu in range(12)] for iv in range(7)]
            g_r = [[tl_pt(0.05 + 0.88 * iu / 9.0, v0 + 0.015 + (v1 - v0 - 0.03) * iv / 4.0, depth_off=-0.015)
                    for iu in range(10)] for iv in range(5)]
            if side < 0:
                g_l = [list(reversed(r)) for r in g_l]
                g_r = [list(reversed(r)) for r in g_r]
            lo = create_mesh_object(f"Taillight_{s_tag}_Lens_{tag}",
                                    build_grid_bmesh(g_l, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=lens_mat, col=col, parent=parent, smooth=True)
            ro = create_mesh_object(f"Taillight_{s_tag}_Reflector_{tag}",
                                    build_grid_bmesh(g_r, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=refl_mat, col=col, parent=parent, smooth=True)
            assign_planar_uv(lo.data, axis="Y")
            assign_planar_uv(ro.data, axis="Y")
            objs.append(lo)
            objs.append(ro)

        # Горизонтальные чёрные перегородки между 3 световыми отсеками
        for idx_d, v_div in enumerate([0.612, 0.408]):
            g_dv = [
                [tl_pt(iu / 10.0, v_div, depth_off=-0.040) for iu in range(11)],
                [tl_pt(iu / 10.0, v_div, depth_off=0.002) for iu in range(11)],
            ]
            if side > 0:
                g_dv = [list(reversed(r)) for r in g_dv]
            objs.append(create_mesh_object(f"Taillight_Divider_{idx_d+1}_{tag}", build_grid_bmesh(g_dv),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        # Внутренние круглые отражатели и лампы в каждой камере
        for (ub, vb, rb, btag, bmat) in [
            (0.42, 0.78, 0.032, "TurnAmber", "amber_bulb"),
            (0.42, 0.51, 0.028, "Reverse",   "machined_steel"),
            (0.42, 0.24, 0.034, "BrakeRuby", "taillight_reflector_red"),
            (0.42, 0.11, 0.028, "TailRuby",  "taillight_reflector_red"),
        ]:
            pb = tl_pt(ub, vb, depth_off=-0.022)
            objs.append(make_hollow_cylinder(f"TL_{btag}_Cup_{tag}", r_outer=rb, r_inner=rb * 0.70,
                                             depth=0.018, segments=20, axis="Y", location=pb,
                                             mat_name="mirror_chrome", col=col, parent=parent))
            objs.append(make_cylinder(f"TL_{btag}_Bulb_{tag}", radius=rb * 0.44, depth=0.015,
                                      segments=14, axis="Y", location=pb + Vector((0.0, -0.004, 0.0)),
                                      mat_name=bmat, col=col, parent=parent))

    return objs


def _build_cowl_wipers_windshield_seal(col, parent):
    """
    Открытый проём лобового стекла Opel Zafira A (БЕЗ стекла — 7-местный салон виден напрямую!),
    чёрный резиновый периметральный уплотнитель, пластиковое жабо и 2 длинных дворника.
    """
    objs = []

    # 1. Периметральный резиновый уплотнитель лобового стекла (Y = 1.242 -> Y = 0.392!)
    ws_pts = []
    for k in range(11):
        x = -0.75 + 1.50 * k / 10.0
        y = 1.242 + 0.024 * (1.0 - (x / 0.75) ** 2)
        z = BS.eval_hood_z(x, y) - 0.005
        ws_pts.append(Vector((x, y, z)))
    for k in range(1, 11):
        t = k / 10.0
        y = 1.242 * (1.0 - t) + 0.392 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((xr - 0.034, y, zr - 0.010)))
    for k in range(1, 11):
        x = 0.594 - 1.188 * k / 10.0
        ws_pts.append(Vector((x, 0.392, BS.eval_roof_z(x, 0.392) - 0.008)))
    for k in range(1, 10):
        t = k / 10.0
        y = 0.392 * (1.0 - t) + 1.242 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((-(xr - 0.034), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_pts, radius=0.0072, segments=8,
                                       samples=len(ws_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Пластиковое жабо под задней кромкой капота
    g_cowl = []
    for y_c, dz_c in [(1.215, -0.014), (1.258, -0.012), (1.305, -0.022)]:
        row = []
        for ix in range(16):
            x = -0.73 + 1.46 * ix / 15.0
            row.append(Vector((x, y_c, BS.eval_hood_z(x, y_c) + dz_c)))
        g_cowl.append(row)
    objs.append(create_mesh_object("Cowl_Plenum_Grille", build_grid_bmesh(g_cowl, flange_depth=0.018, flange_dir=(0, 0, -1)),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # 3. Два передних стеклоочистителя
    for w_tag, x_sp, x_end, y_end in [("L", -0.05, -0.63, 1.236), ("R", 0.57, 0.02, 1.252)]:
        z_sp = BS.eval_hood_z(x_sp, 1.252) - 0.004
        objs.append(make_cylinder(f"Wiper_Spindle_{w_tag}", radius=0.0105, depth=0.026, segments=12,
                                  axis="Z", location=(x_sp, 1.252, z_sp),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        z_end = BS.eval_hood_z(x_end, y_end) + 0.005
        objs.append(make_tube_along_points(
            f"Wiper_Arm_{w_tag}",
            [(x_sp, 1.252, z_sp + 0.012), (0.5 * (x_sp + x_end), 1.242, 0.5 * (z_sp + z_end) + 0.017),
             (x_end, y_end, z_end + 0.008)],
            radius=0.0062, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=parent
        ))
        x_b0 = x_end + (0.26 if w_tag == "L" else 0.24)
        x_b1 = x_end - (0.14 if w_tag == "L" else 0.15)
        objs.append(make_tube_along_points(
            f"Wiper_Blade_{w_tag}",
            [(x_b0, y_end + 0.006, BS.eval_hood_z(x_b0, y_end) + 0.006),
             (x_b1, y_end - 0.004, BS.eval_hood_z(x_b1, y_end) + 0.004)],
            radius=0.0065, segments=6, samples=8, mat_name="rubber_black", col=col, parent=parent
        ))
    return objs


def _build_roof_driving_school_sign_and_antenna(col, parent):
    """
    Двухсторонний крышный световой короб 'Driving School' на крыше Opel Zafira A
    строго между чёрными продольными рейлингами (hw = 0.505 м при рейлингах на X = ±0.554 м — чистый зазор!)
    + задняя штыревая радиоантенна (фото c06!).
    """
    objs = []
    y_c = -0.360
    hw = 0.505
    z_roof_mid = BS.eval_roof_z(0.0, y_c)
    z_base = z_roof_mid + 0.012
    h_box = 0.146
    z_top = z_base + h_box

    for x_f, ftag in [(-0.41, "L"), (0.0, "C"), (0.41, "R")]:
        z_rf = BS.eval_roof_z(x_f, y_c)
        h_leg = max(0.018, (z_base + 0.006) - (z_rf - 0.004))
        objs.append(make_box(f"RoofSign_RubberPad_{ftag}", size=(0.110, 0.165, 0.012),
                             location=(x_f, y_c, z_rf + 0.002), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"RoofSign_FootBracket_{ftag}", size=(0.072, 0.118, h_leg),
                             location=(x_f, y_c, z_rf + h_leg * 0.5), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    objs.append(make_box("RoofSign_BasePlinth", size=(hw * 2.0 + 0.012, 0.144, 0.022),
                         location=(0.0, y_c, z_base + 0.004), bevel=0.005,
                         mat_name="roof_sign_frame_blue", col=col, parent=parent))

    prof_yz = [
        (y_c + 0.068, z_base + 0.012),
        (y_c + 0.056, z_top  - 0.016),
        (y_c + 0.034, z_top),
        (y_c - 0.034, z_top),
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
        objs.append(make_box(f"RoofSign_EndCap_{tag}", size=(0.016, 0.120, h_box - 0.018),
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

    # Задняя наклонная штыревая антенна на крыше Zafira A (Y = -1.78 — фото c06!)
    y_ant = -1.780
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.036, 0.060, 0.022),
                         location=(0.0, y_ant, z_ant + 0.008), bevel=0.007,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Roof_Antenna_Mast",
        [(0.0, y_ant - 0.008, z_ant + 0.016), (0.0, y_ant - 0.175, z_ant + 0.255)],
        radius=0.0032, segments=8, samples=8, mat_name="rubber_black", col=col, parent=parent
    ))
    return objs


def build_exterior_details(root_parent):
    """Собирает всю оптику, трапециевидную решётку Opel с Blitz, номер GG ZA 199, жабо, антенну и короб Driving School."""
    col = get_or_create_collection("03_Exterior_Details_Optics")
    _build_front_grille_and_plate(col, root_parent)
    _build_headlights_zafira(col, root_parent)
    _build_taillights_zafira(col, root_parent)
    _build_cowl_wipers_windshield_seal(col, root_parent)
    _build_roof_driving_school_sign_and_antenna(col, root_parent)
