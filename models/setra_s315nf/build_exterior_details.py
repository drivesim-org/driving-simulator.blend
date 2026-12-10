# -*- coding: utf-8 -*-
"""
Внешние детали, оптика, 3D-шильдики и крышное оборудование Setra S 315 NF (1996, MultiClass 300):
- Трапециевидная чёрная панель-решётка Setra с круглым хромированным логотипом (K) Kässbohrer
  и широко разнесёнными 3D-буквами S E T R A (привязана к open_hood!);
- Культовые широкие трапециевидные блок-фары Setra с широкой оранжевой полосой поворотников СВЕРХУ
  и 2 рефлекторами ближнего/дальнего света снизу + прямоугольные ПТФ в сером бампере;
- 2 длинных встречных стеклоочистителя, 2 выносных пригородных зеркала Setra (правый "рог" + левое);
- 3 янтарных маршрутных табло (315 DriveSim Regional · Bahnhof, боковое 315 Bahnhof, заднее 315);
- Горизонтальные ступенчатые 3-цветные задние фонари Setra 300-й серии + 3D-надписи S E T R A и S 315 NF;
- Немецкие номера Ульма (UL • S 315, TÜV 99) в рамках DriveSim.org, боковые деколи DriveSim Regional,
  пригородный блок кондиционера крыши (Z = 3.10 м) и крышная табличка Driving School!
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
    assign_planar_uv, add_solidify,
)


def _make_3d_text(name, text_str, size, location, rotation, mat_name, col, parent,
                  extrude=0.008, bevel=0.0015, space_character=1.0, align_x="CENTER"):
    """Создаёт объёмный 3D-шильдик (FONT -> позже конвертируется в Mesh в assemble.py)."""
    curve = bpy.data.curves.new(name=f"{name}_FontData", type="FONT")
    curve.body = text_str
    curve.size = size
    curve.extrude = extrude
    curve.bevel_depth = bevel
    curve.bevel_resolution = 2
    curve.space_character = space_character
    curve.align_x = align_x
    curve.align_y = "CENTER"
    for fpath in (
        "/usr/share/fonts/truetype/noto/NotoSansDisplay-Black.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        try:
            curve.font = bpy.data.fonts.load(fpath, check_existing=True)
            break
        except Exception:
            pass
    obj = bpy.data.objects.new(name, curve)
    obj.location = location
    obj.rotation_euler = rotation
    from materials import get_material
    obj.data.materials.append(get_material(mat_name))
    col.objects.link(obj)
    obj.parent = parent
    return obj


def _make_kassbohrer_k_emblem(name, loc, rot_z, scale, col, parent):
    """Фирменный круглый хромированный логотип (K) Kässbohrer (Setra 300-й серии!) с объёмным ободком и буквой K."""
    # dir_y = +1 для передка (rot_z = pi, лицом в +Y!), -1 для кормы (rot_z = 0, лицом в -Y!)
    dir_y = 1.0 if abs(rot_z) > 1.0 else -1.0
    make_cylinder(f"{name}_BackDisk", radius=0.068 * scale, depth=0.018 * scale, segments=32, axis="Y",
                  location=loc, mat_name="grille_setra_charcoal", col=col, parent=parent)
    dy_s = 0.009 * scale * dir_y
    make_hollow_cylinder(f"{name}_Ring", r_outer=0.068 * scale, r_inner=0.056 * scale, depth=0.014 * scale,
                         segments=36, axis="Y", location=(loc[0], loc[1] + dy_s, loc[2]),
                         mat_name="chrome", col=col, parent=parent)
    _make_3d_text(f"{name}_LetterK", "K", size=0.095 * scale,
                  location=(loc[0], loc[1] + dy_s * 1.15, loc[2] - 0.002 * scale),
                  rotation=(math.pi * 0.5, 0.0, rot_z), mat_name="chrome", col=col, parent=parent,
                  extrude=0.007 * scale, bevel=0.0012 * scale)


def _build_front_grille_and_badges(col, hood_piv):
    """Трапециевидная чёрная панель-решётка Setra (шире сверху, чуть уже снизу!) с (K) и S E T R A."""
    px_h, py_h, pz_h = S.PIVOT_HOOD
    # 1. Трапециевидная чёрная панель между фарами (Z = 0.572..0.742)
    z0, z1 = 0.572, S.Z_GRILLE_TOP
    x0_bot, x1_top = 0.718, 0.778  # фирменный скос трапеции Setra 300-й серии!
    grid = []
    for j in range(5):
        tz = j / 4.0
        z = z0 + (z1 - z0) * tz
        xlim = x0_bot + (x1_top - x0_bot) * tz
        row = []
        for i in range(15):
            tx = -1.0 + 2.0 * i / 14.0
            x = tx * xlim
            y = BS.eval_front_y(x, z) + 0.007
            row.append(Vector((x - px_h, y - py_h, z - pz_h)))
        grid.append(row)
    bm = build_grid_bmesh(grid)
    gr = create_mesh_object("Front_SetraGrille_Panel", bm, mat_name="grille_setra_charcoal",
                            col=col, parent=hood_piv, smooth=True, edge_split_deg=32.0)
    add_solidify(gr, thickness=0.022, offset=-1.0)

    # Тонкая верхняя хромированная окантовка панели-решётки
    pts_trim = [(x, BS.eval_front_y(x, z1) + 0.009 - py_h, z1 - pz_h)
                for x in [-x1_top + 2.0 * x1_top * k / 12.0 for k in range(13)]]
    make_tube_along_points("Front_SetraGrille_ChromeTrim", pts_trim, radius=0.006, segments=8,
                           samples=13, mat_name="chrome", col=col, parent=hood_piv)

    # 2. Круглый логотип (K) Kässbohrer слева при взгляде спереди (+X = +0.525, строго как на фото 01 и s_05!)
    z_mid = 0.5 * (z0 + z1)
    xk = 0.525
    yk = BS.eval_front_y(xk, z_mid) + 0.008
    _make_kassbohrer_k_emblem("Front_Kassbohrer_Emblem",
                              (xk - px_h, yk - py_h, z_mid - pz_h), math.pi, 0.96, col, hood_piv)

    # 3. Знаменитые разнесённые хромированные объёмные буквы S  E  T  R  A (читаются слева направо спереди -> от +X к -X!)
    letters = ["S", "E", "T", "R", "A"]
    xs_let = [0.25, 0.06, -0.13, -0.32, -0.51]
    for ch, xl in zip(letters, xs_let):
        yl = BS.eval_front_y(xl, z_mid) + 0.009
        _make_3d_text(f"Front_Badge_SETRA_{ch}", ch, size=0.088,
                      location=(xl - px_h, yl - py_h, z_mid - pz_h),
                      rotation=(math.pi * 0.5, 0.0, math.pi), mat_name="chrome", col=col, parent=hood_piv,
                      extrude=0.009, bevel=0.0015)


def _build_setra_headlights_and_fogs(col, parent):
    """
    Культовые трапециевидные широкие блок-фары Setra S 315 NF (1996, MultiClass 300):
    - Внутренний край скошен параллельно трапеции чёрной решётки (шире снизу, чуть уже сверху!);
    - СВЕРХУ (Z = 0.728..0.810): яркая широкая оранжевая полоса поворотника (визитная карточка S 315 NF!);
    - СНИЗУ (Z = 0.575..0.724): 2 мощных рефлектора (ближний и дальний свет) под прозрачным рифлёным стеклом!
    - В сером бампере: прямоугольные противотуманные фары (ПТФ) по углам!
    """
    for side, tag in [(-1, "L"), (1, "R")]:
        z0, z_split, z1 = S.Z_HEADLIGHT_Z0, 0.725, S.Z_HEADLIGHT_Z1

        # 1. Тёмно-хромированный корпус фары (утоплен в переднюю нишу -> 0 floating!)
        grid_h = []
        for j in range(5):
            tz = j / 4.0
            z = z0 + (z1 - z0) * tz
            x_in = 0.732 + 0.062 * tz  # скос внутреннего края фары!
            x_out = 1.132
            row = []
            for i in range(6):
                tx = i / 5.0
                x = side * (x_in + (x_out - x_in) * tx)
                y = BS.eval_front_y(x, z) - 0.042
                row.append(Vector((x, y, z)))
            grid_h.append(row)
        bm_h = build_grid_bmesh(grid_h)
        h_back = create_mesh_object(f"Headlight_Housing_{tag}", bm_h, mat_name="headlight_dark_chrome",
                                    col=col, parent=parent, smooth=True, edge_split_deg=35.0)
        add_solidify(h_back, thickness=0.055, offset=-1.0)

        # 2. Внутренние рефлекторы ближнего (наружного) и дальнего (внутреннего круглого) света + лампы!
        z_ref = 0.5 * (z0 + z_split)
        for rx_abs, r_rad, rtag in [(0.865, 0.056, "HighBeam"), (1.028, 0.058, "LowBeam")]:
            rx = side * rx_abs
            ry = BS.eval_front_y(rx, z_ref) - 0.024
            make_hollow_cylinder(f"Headlight_Reflector_{tag}_{rtag}", r_outer=r_rad, r_inner=r_rad * 0.80,
                                 depth=0.036, segments=24, axis="Y", location=(rx, ry, z_ref),
                                 mat_name="mirror_chrome", col=col, parent=parent)
            make_cylinder(f"Headlight_ReflectorBack_{tag}_{rtag}", radius=r_rad * 0.84, depth=0.018,
                          segments=24, axis="Y", location=(rx, ry - 0.014, z_ref),
                          mat_name="chrome", col=col, parent=parent)
            make_cylinder(f"Headlight_Bulb_{tag}_{rtag}", radius=0.015, depth=0.028,
                          segments=14, axis="Y", location=(rx, ry + 0.002, z_ref),
                          mat_name="marker_white", col=col, parent=parent)

        # 3. Нижнее прозрачное рифлёное стекло блок-фары (ближний + дальний)
        grid_g = []
        for j in range(4):
            tz = j / 3.0
            z = z0 + (z_split - 0.003 - z0) * tz
            x_in = 0.730 + 0.044 * tz
            x_out = 1.138
            row = []
            for i in range(6):
                tx = i / 5.0
                x = side * (x_in + (x_out - x_in) * tx)
                y = BS.eval_front_y(x, z) + 0.008
                row.append(Vector((x, y, z)))
            grid_g.append(row)
        bm_g = build_grid_bmesh(grid_g)
        gl = create_mesh_object(f"Headlight_ClearLens_{tag}", bm_g, mat_name="glass_headlight",
                                col=col, parent=parent, smooth=True, edge_split_deg=35.0)
        assign_planar_uv(gl.data, axis="Y")
        add_solidify(gl, thickness=0.014, offset=-1.0)

        # 4. ГЛАВНАЯ ВИЗИТКА SETRA S 315 NF: ВЕРХНЯЯ ШИРОКАЯ ОРАНЖЕВАЯ ПОЛОСА ПОВОРОТНИКА!
        grid_a = []
        for j in range(4):
            tz = j / 3.0
            z = (z_split + 0.003) + (z1 - (z_split + 0.003)) * tz
            x_in = 0.774 + 0.022 * tz
            x_out = 1.138
            row = []
            for i in range(6):
                tx = i / 5.0
                x = side * (x_in + (x_out - x_in) * tx)
                y = BS.eval_front_y(x, z) + 0.010
                row.append(Vector((x, y, z)))
            grid_a.append(row)
        bm_a = build_grid_bmesh(grid_a)
        amb = create_mesh_object(f"Headlight_AmberTurnBar_{tag}", bm_a, mat_name="headlight_amber_bar",
                                 col=col, parent=parent, smooth=True, edge_split_deg=35.0)
        assign_planar_uv(amb.data, axis="Y")
        add_solidify(amb, thickness=0.022, offset=-1.0)

        # Чёрный тонкий разделитель между поворотником и фарами + периметр уплотнителя
        pts_sep = [(side * (0.768 + 0.372 * k / 6.0),
                    BS.eval_front_y(side * (0.768 + 0.372 * k / 6.0), z_split) + 0.009, z_split)
                   for k in range(7)]
        make_tube_along_points(f"Headlight_MidDivider_{tag}", pts_sep, radius=0.005, segments=6,
                               samples=7, mat_name="rubber_black", col=col, parent=parent)

        # 5. Прямоугольная противотуманная фара (ПТФ) в переднем сером бампере (как на фото 01/s_06!)
        xf = side * 0.965
        zf = 0.422
        yf = BS.eval_front_y(xf, zf) + 0.016
        make_box(f"FrontFog_Housing_{tag}", size=(0.155, 0.045, 0.082),
                 location=(xf, yf - 0.014, zf), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"FrontFog_Reflector_{tag}", size=(0.132, 0.022, 0.064),
                 location=(xf, yf - 0.002, zf), bevel=0.005,
                 mat_name="mirror_chrome", col=col, parent=parent)
        fg = make_box(f"FrontFog_Lens_{tag}", size=(0.138, 0.010, 0.068),
                      location=(xf, yf + 0.009, zf), bevel=0.004,
                      mat_name="glass_headlight", col=col, parent=parent)
        assign_planar_uv(fg.data, axis="Y")


def _build_wipers_and_mirrors(col, parent):
    """Два длинных встречных стеклоочистителя Setra и два аутентичных выносных пригородных зеркала."""
    # 1. Два встречных длинных автобусных стеклоочистителя в основании лобового (Z = 1.03 м, как на фото 01/s_06!)
    #    Левый поводок (pivot слева, щётка лежит к центру) и правый поводок (pivot справа, чуть выше)
    for side, zp, dz_blade, tag in [(-1, 1.022, 0.042, "L"), (1, 1.022, 0.072, "R")]:
        x_piv = side * 0.64
        y_piv = BS.eval_front_y(x_piv, zp) + 0.014
        make_cylinder(f"Wiper_PivotCap_{tag}", radius=0.022, depth=0.042, segments=14, axis="Y",
                      location=(x_piv, y_piv - 0.012, zp), mat_name="trim_black_matte", col=col, parent=parent)
        # Длинный рычаг к центру
        x_end = -side * 0.04
        y_end = BS.eval_front_y(x_end, zp + dz_blade) + 0.022
        make_tube_along_points(f"Wiper_Arm_{tag}",
                               [(x_piv, y_piv + 0.005, zp),
                                (side * 0.30, y_end + 0.008, zp + dz_blade * 0.55),
                                (x_end, y_end, zp + dz_blade)],
                               radius=0.0085, segments=8, samples=10,
                               mat_name="trim_black_matte", col=col, parent=parent)
        # Щётка стеклоочистителя (длина 0.88 м!)
        x_b0 = side * 0.42
        x_b1 = -side * 0.44
        make_tube_along_points(f"Wiper_Blade_{tag}",
                               [(x_b0, BS.eval_front_y(x_b0, zp + dz_blade) + 0.018, zp + dz_blade),
                                (0.0,  BS.eval_front_y(0.0,  zp + dz_blade) + 0.020, zp + dz_blade),
                                (x_b1, BS.eval_front_y(x_b1, zp + dz_blade) + 0.018, zp + dz_blade)],
                               radius=0.010, segments=8, samples=10,
                               mat_name="rubber_black", col=col, parent=parent)

    # 2. Правое выносное пригородное зеркало Setra ("рог" с верхней передней стойки вперёд-вниз — фото 01/s_01/s_06!)
    make_box("MirrorR_RoofMountBase", size=(0.065, 0.14, 0.085),
             location=(1.225, 5.79, 2.58), bevel=0.012,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_tube_along_points(
        "MirrorR_CoachArm",
        [(1.23, 5.80, 2.58), (1.36, 5.98, 2.60), (1.42, 6.20, 2.52), (1.41, 6.24, 2.34)],
        radius=0.020, segments=12, samples=16, mat_name="trim_black_matte", col=col, parent=parent
    )
    # Массивный вертикальный корпус правого зеркала (2 секции: основное + широкоугольное!)
    make_box("MirrorR_Housing", size=(0.145, 0.095, 0.42),
             location=(1.41, 6.24, 2.16), rotation=(0.0, 0.0, -0.18), bevel=0.028,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("MirrorR_ReflectorGlass", size=(0.120, 0.014, 0.37),
             location=(1.402, 6.196, 2.16), rotation=(0.0, 0.0, -0.18), bevel=0.005,
             mat_name="mirror_chrome", col=col, parent=parent)

    # 3. Левое пригородное зеркало водителя Setra (-X, на мощном кронштейне от левой стойки A — фото 01!)
    make_box("MirrorL_PillarMountTop", size=(0.065, 0.09, 0.075),
             location=(-1.230, 5.82, 2.26), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("MirrorL_PillarMountBot", size=(0.065, 0.09, 0.075),
             location=(-1.230, 5.86, 1.88), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_tube_along_points(
        "MirrorL_ArmTop",
        [(-1.23, 5.82, 2.26), (-1.40, 5.95, 2.24), (-1.42, 6.02, 2.15)],
        radius=0.018, segments=10, samples=10, mat_name="trim_black_matte", col=col, parent=parent
    )
    make_tube_along_points(
        "MirrorL_ArmBot",
        [(-1.23, 5.86, 1.88), (-1.40, 5.96, 1.90), (-1.42, 6.02, 1.98)],
        radius=0.016, segments=10, samples=10, mat_name="trim_black_matte", col=col, parent=parent
    )
    make_box("MirrorL_Housing", size=(0.145, 0.095, 0.42),
             location=(-1.42, 6.02, 2.04), rotation=(0.0, 0.0, 0.16), bevel=0.028,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("MirrorL_ReflectorGlass", size=(0.120, 0.014, 0.37),
             location=(-1.412, 5.976, 2.04), rotation=(0.0, 0.0, 0.16), bevel=0.005,
             mat_name="mirror_chrome", col=col, parent=parent)


def _build_matrix_displays(col, parent):
    """3 янтарно-жёлтых маршрутных табло DriveSim Regional: переднее (315 DriveSim Regional · Bahnhof), боковое и заднее."""
    # 1. Переднее табло (+Y: при взгляде спереди +X слева -> flip_x=True!)
    mf = make_box("Matrix_Front_Screen", size=(1.98, 0.025, 0.285),
                  location=(0.0, S.Y_WS_TOP + 0.055, 2.495), rotation=(-0.07, 0.0, 0.0),
                  mat_name="matrix_front", col=col, parent=parent)
    assign_planar_uv(mf.data, axis="Y", flip_x=True)

    # 2. Боковое маршрутное табло (+X: при взгляде справа -Y слева, +Y справа -> flip_x=False!)
    make_box("Matrix_Side_Box", size=(0.12, 0.96, 0.24),
             location=(S.HALF_W - 0.08, 3.82, 2.34), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    ms = make_box("Matrix_Side_Screen", size=(0.016, 0.90, 0.195),
                  location=(S.HALF_W - 0.018, 3.82, 2.34),
                  mat_name="matrix_side", col=col, parent=parent)
    assign_planar_uv(ms.data, axis="X", flip_x=False)

    # 3. Заднее табло номера маршрута 315 (-Y: при взгляде сзади -X слева, +X справа -> flip_x=False!)
    make_box("Matrix_Rear_Box", size=(0.44, 0.12, 0.26),
             location=(0.76, S.Y_REAR_WALL + 0.08, 2.33), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    mr = make_box("Matrix_Rear_Screen", size=(0.38, 0.016, 0.21),
                  location=(0.76, S.Y_REAR_WALL + 0.018, 2.33),
                  mat_name="matrix_rear", col=col, parent=parent)
    assign_planar_uv(mr.data, axis="Y", flip_x=False)


def _build_rear_taillights_and_badges(col, parent, trunk_piv):
    """
    Корма Setra S 315 NF:
    - Характерные горизонтальные ступенчатые 3-цветные задние фонари Setra 300-й серии!
    - 3D-надпись S E T R A, логотип (K) и шильдик S 315 NF на крышке двигателя (trunk_piv);
    - Верхние красные угловые габаритные огни, повторители поворотов и дополнительный стоп-сигнал!
    """
    # 1. Горизонтальные ступенчатые 3-цветные задние фонари Setra 300-й серии (Z = 0.585..0.805, |X| = 0.745..1.115!)
    for side, tag in [(-1, "L"), (1, "R")]:
        xc = side * 0.930
        yc = BS.eval_rear_y(xc, 0.70) - 0.006
        # Чёрный ступенчатый корпус фонаря (врезан в заднюю угловую нишу -> 0 floating!)
        make_box(f"Taillight_Housing_{tag}", size=(0.375, 0.055, 0.215),
                 location=(xc, yc + 0.022, 0.695), bevel=0.010,
                 mat_name="trim_black_matte", col=col, parent=parent)
        # Верхний ярус: наружный красный стоп/габарит + средний оранжевый поворотник + внутренний белый задний ход!
        # Внутренний (белый з/х): |x| = 0.755..0.865
        # Средний (оранжевый поворотник): |x| = 0.870..0.985
        # Наружный (красный габарит/стоп, чуть выше и массивнее — ступенька Setra!): |x| = 0.990..1.108
        sections = [
            ("RedOuter",   1.048, 0.715, 0.112, 0.145, "taillight_red",   "taillight_reflector_red"),
            ("AmberMid",   0.928, 0.735, 0.114, 0.095, "taillight_amber", "taillight_reflector_amber"),
            ("ClearInner", 0.810, 0.735, 0.108, 0.095, "taillight_clear", "mirror_chrome"),
            ("RedLower",   0.870, 0.635, 0.228, 0.072, "taillight_red",   "taillight_reflector_red"),
        ]
        for sname, xabs, zs, sw, sh, mat_lens, mat_ref in sections:
            xs = side * xabs
            ys = BS.eval_rear_y(xs, zs) - 0.008
            make_box(f"Taillight_Ref_{tag}_{sname}", size=(sw - 0.008, 0.018, sh - 0.008),
                     location=(xs, ys + 0.012, zs), mat_name=mat_ref, col=col, parent=parent)
            ln = make_box(f"Taillight_Lens_{tag}_{sname}", size=(sw, 0.012, sh),
                          location=(xs, ys - 0.002, zs), bevel=0.004,
                          mat_name=mat_lens, col=col, parent=parent)
            assign_planar_uv(ln.data, axis="Y")

        # Верхние угловые красные габаритные фонари + оранжевые повторители на верхних углах кормы!
        xu = side * 1.075
        zu = 2.66
        yu = BS.eval_rear_y(xu, zu) - 0.008
        make_box(f"RearUpperMarker_Base_{tag}", size=(0.145, 0.032, 0.072),
                 location=(xu, yu + 0.014, zu), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"RearUpperMarker_Red_{tag}", size=(0.068, 0.016, 0.056),
                 location=(xu + side * 0.030, yu - 0.002, zu), bevel=0.004,
                 mat_name="marker_red", col=col, parent=parent)
        make_box(f"RearUpperMarker_Amber_{tag}", size=(0.056, 0.016, 0.056),
                 location=(xu - side * 0.034, yu - 0.002, zu), bevel=0.004,
                 mat_name="marker_amber", col=col, parent=parent)

    # Центральный верхний дополнительный стоп-сигнал
    make_box("Rear_ThirdBrakeLight", size=(0.36, 0.025, 0.042),
             location=(0.0, BS.eval_rear_y(0.0, 2.55) - 0.005, 2.55), bevel=0.005,
             mat_name="marker_red", col=col, parent=parent)

    # 2. Фирменные 3D-надписи Setra на задней подъёмной крышке моторного отсека (лицом в -Y -> rot_z = 0.0!)
    px_t, py_t, pz_t = S.PIVOT_TRUNK
    # Круглый логотип (K) слева на крышке (Z = 1.38)
    xk_r = -0.84
    _make_kassbohrer_k_emblem("Rear_Kassbohrer_Emblem",
                              (xk_r - px_t, BS.eval_rear_y(xk_r, 1.38) - 0.009 - py_t, 1.38 - pz_t),
                              0.0, 0.94, col, trunk_piv)
    # Разнесённые 3D-буквы S  E  T  R  A по центру крышки двигателя!
    for ch, xl in zip(["S", "E", "T", "R", "A"], [-0.36, -0.18, 0.0, 0.18, 0.36]):
        yl = BS.eval_rear_y(xl, 1.38) - 0.008
        _make_3d_text(f"Rear_Badge_SETRA_{ch}", ch, size=0.098,
                      location=(xl - px_t, yl - py_t, 1.38 - pz_t),
                      rotation=(math.pi * 0.5, 0.0, 0.0), mat_name="chrome", col=col, parent=trunk_piv,
                      extrude=0.009, bevel=0.0015)
    # Шильдик S 315 NF справа на крышке!
    _make_3d_text("Rear_Badge_S315NF", "S 315 NF", size=0.072,
                  location=(0.78 - px_t, BS.eval_rear_y(0.78, 1.38) - 0.008 - py_t, 1.38 - pz_t),
                  rotation=(math.pi * 0.5, 0.0, 0.0), mat_name="chrome", col=col, parent=trunk_piv,
                  extrude=0.008, bevel=0.0012)
    # Две ручки-замка в нижней части крышки двигателя
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Rear_EngineLid_Handle_{tag}", size=(0.115, 0.028, 0.042),
                 location=(sx * 0.42 - px_t, BS.eval_rear_y(sx * 0.42, 0.68) - 0.012 - py_t, 0.68 - pz_t),
                 bevel=0.006, mat_name="trim_black_matte", col=col, parent=trunk_piv)


def _build_license_plates_and_decals(col, parent):
    """Немецкие евро-номера Ульма UL • S 315 (TÜV 99) спереди и сзади + нейтральные деколи DriveSim Regional!"""
    # Передний номер (+Y -> flip_x=True!) и задний номер (-Y -> flip_x=False!)
    for tag, y_pos, flip_x, dir_y in [
        ("Front", BS.eval_front_y(0.0, 0.415) + 0.025, True,   1.0),
        ("Rear",  BS.eval_rear_y(0.0,  0.415) - 0.023, False, -1.0),
    ]:
        # Чёрная рамка DriveSim.org
        make_box(f"LicensePlate_Frame_{tag}", size=(0.542, 0.022, 0.138),
                 location=(0.0, y_pos - dir_y * 0.008, 0.415), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)
        hb = make_box(f"LicensePlate_HolderText_{tag}", size=(0.525, 0.006, 0.022),
                      location=(0.0, y_pos + dir_y * 0.004, 0.354),
                      mat_name="plate_holder_drivesim", col=col, parent=parent)
        assign_planar_uv(hb.data, axis="Y", flip_x=flip_x)
        # Сама пластина номера UL • S 315 (520 × 110 мм!)
        pl = make_box(f"LicensePlate_DE_{tag}", size=(0.520, 0.008, 0.110),
                      location=(0.0, y_pos + dir_y * 0.004, 0.422), bevel=0.002,
                      mat_name="license_plate", col=col, parent=parent)
        assign_planar_uv(pl.data, axis="Y", flip_x=flip_x)

    # 2 плафона подсветки заднего номера
    for sx in (-0.16, 0.16):
        make_box(f"RearPlate_Lamp_{sx:+.2f}", size=(0.075, 0.032, 0.026),
                 location=(sx, BS.eval_rear_y(sx, 0.515) - 0.022, 0.512), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # Прозрачные фирменные бортовые деколи DriveSim Regional (DriveSim.org) на левом и правом борту + сзади!
    # Прижаты к борту (толщина 0.008, центр внутри борта на 1 мм -> 0 floating и 0 z-fighting!)
    decal_specs = [
        ("Decal_Left_Mid",   -S.HALF_W - 0.002, -0.75, 0.52, (0.008, 1.55, 0.255), "X", True),
        ("Decal_Right_Mid",   S.HALF_W + 0.002,  2.15, 0.52, (0.008, 1.55, 0.255), "X", False),
        ("Decal_Left_Rear",  -S.HALF_W - 0.002, -4.40, 0.80, (0.008, 1.35, 0.220), "X", True),
    ]
    for dname, dx, dy, dz, dsz, axis, flx in decal_specs:
        dc = make_box(dname, size=dsz, location=(dx, dy, dz), mat_name="decal_drivesim_regional",
                      col=col, parent=parent)
        assign_planar_uv(dc.data, axis=axis, flip_x=flx)

    # Боковые оранжевые габаритные маркеры вдоль обоих бортов (4 на борт!) + верхние передние белые габариты
    for side, tag in [(-1, "L"), (1, "R")]:
        for idx, ym in enumerate([4.85, 1.95, -1.25, -4.65]):
            if side == 1 and S.DOOR1_Y_REAR - 0.05 <= ym <= S.DOOR1_Y_FRONT + 0.05:
                ym = 5.62  # переносим перед Дверью 1 на правом борту!
            make_box(f"SideMarker_Amber_{tag}_{idx}", size=(0.018, 0.115, 0.044),
                     location=(side * (S.HALF_W - 0.002), ym, 0.44), bevel=0.005,
                     mat_name="marker_amber", col=col, parent=parent)
        # Передние верхние белые габаритные огни на углах лобовой шапки крыши
        xu = side * 1.06
        zu = 2.75
        make_box(f"FrontUpperMarker_White_{tag}", size=(0.095, 0.032, 0.042),
                 location=(xu, BS.eval_front_y(xu, zu) + 0.005, zu), bevel=0.006,
                 mat_name="marker_white", col=col, parent=parent)


def _build_roof_ac_and_driving_school_sign(col, parent):
    """
    Пригородный обтекаемый блок кондиционера на крыше Setra S 315 NF (до Z = 3.100 м!)
    и световой короб Driving School (DriveSim.org) в передней части крыши!
    """
    # 1. Пригородный блок кондиционера крыши (Sütrak / Konvekta, Y = -0.15..-4.35, Z = 2.86..3.100 м!)
    #    Плавный обтекаемый корпус из 2D-сетки (чётко сидит на крыше -> 0 floating!)
    ny_ac, nx_ac = 16, 11
    y0_ac, y1_ac = -0.15, -4.35
    grid_ac = []
    for i in range(ny_ac):
        ty = i / (ny_ac - 1)
        y = y0_ac + (y1_ac - y0_ac) * ty
        # Плавное заострение спереди и сзади обтекателя кондиционера!
        end_taper = 1.0
        if ty < 0.16:
            end_taper = math.sin(ty / 0.16 * math.pi * 0.5)
        elif ty > 0.84:
            end_taper = math.sin((1.0 - ty) / 0.16 * math.pi * 0.5)
        h_ac = 0.235 * (0.28 + 0.72 * end_taper)
        w_ac = 0.90 * (0.72 + 0.28 * end_taper)
        row = []
        for j in range(nx_ac):
            tx = -1.0 + 2.0 * j / (nx_ac - 1)
            x = tx * w_ac
            z_base = BS.eval_roof_z(x) - 0.020
            z_top = BS.eval_roof_z(0.0) + h_ac * (1.0 - 0.28 * (tx ** 4))
            z = z_base if (j == 0 or j == nx_ac - 1 or i == 0 or i == ny_ac - 1) else z_top
            row.append(Vector((x, y, z)))
        grid_ac.append(row)
    bm_ac = build_grid_bmesh(grid_ac)
    ac_obj = create_mesh_object("Roof_AC_Unit_Shell", bm_ac, mat_name="paint_setra_white",
                                col=col, parent=parent, smooth=True, edge_split_deg=35.0)
    add_solidify(ac_obj, thickness=0.028, offset=-1.0)
    # Боковые чёрные решётки забора воздуха кондиционера + 4 верхних вентилятора конденсатора!
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Roof_AC_SideGrille_{tag}", size=(0.14, 2.85, 0.115),
                 location=(side * 0.80, -2.25, 2.95), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=parent)
    for idx, yf in enumerate([-1.05, -1.85, -2.65, -3.45]):
        make_hollow_cylinder(f"Roof_AC_FanRing_{idx}", r_outer=0.25, r_inner=0.21, depth=0.025,
                             segments=24, axis="Z", location=(0.0, yf, S.Z_AC_TOP - 0.006),
                             mat_name="trim_black_matte", col=col, parent=parent)
        make_cylinder(f"Roof_AC_FanHub_{idx}", radius=0.055, depth=0.028, segments=16, axis="Z",
                      location=(0.0, yf, S.Z_AC_TOP - 0.012),
                      mat_name="chassis_frame_grey", col=col, parent=parent)
        for bk in range(4):
            ang = math.radians(bk * 90.0 + 20.0)
            make_box(f"Roof_AC_FanBlade_{idx}_{bk}", size=(0.18, 0.048, 0.008),
                     location=(0.11 * math.cos(ang), yf + 0.11 * math.sin(ang), S.Z_AC_TOP - 0.014),
                     rotation=(0.25, 0.0, ang), mat_name="trim_black_matte", col=col, parent=parent)

    # 2. Обтекаемая крышная табличка Driving School (DriveSim.org) в передней части крыши!
    y_ds = 4.68
    z_ds_base = S.Z_ROOF_PEAK - 0.015
    for sx in (-0.36, 0.36):
        make_box(f"RoofSign_Foot_{sx:+.2f}", size=(0.09, 0.18, 0.06),
                 location=(sx, y_ds, z_ds_base + 0.015), bevel=0.010,
                 mat_name="roof_sign_frame_teal", col=col, parent=parent)
    make_box("RoofSign_Housing", size=(1.04, 0.22, 0.225),
             location=(0.0, y_ds, z_ds_base + 0.145), bevel=0.028,
             mat_name="roof_sign_frame_teal", col=col, parent=parent)
    for stag, dy_s, flx in [("Front", 0.112, True), ("Rear", -0.112, False)]:
        sp = make_box(f"RoofSign_Face_{stag}", size=(0.94, 0.012, 0.195),
                      location=(0.0, y_ds + dy_s, z_ds_base + 0.145),
                      mat_name="roof_sign_driving_school", col=col, parent=parent)
        assign_planar_uv(sp.data, axis="Y", flip_x=flx)

    # 3. Крышная антенна радиосвязи Setra (спереди-слева от таблички!)
    make_cylinder("Roof_Antenna_Base", radius=0.028, depth=0.036, segments=16, axis="Z",
                  location=(-0.55, 5.28, S.Z_ROOF_PEAK - 0.008), mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("Roof_Antenna_Mast", radius=0.0055, depth=0.38, segments=10, axis="Z",
                  location=(-0.55, 5.21, S.Z_ROOF_PEAK + 0.175), rotation=(0.32, 0.0, 0.0),
                  mat_name="trim_black_matte", col=col, parent=parent)


def build_exterior_details(root, body_pivots):
    """Собирает все внешние детали, оптику, зеркала, табло, шильдики и крышной кондиционер Setra S 315 NF."""
    col = get_or_create_collection("02_Exterior_Details_Optics_Setra")
    _build_front_grille_and_badges(col, body_pivots["Hood"])
    _build_setra_headlights_and_fogs(col, root)
    _build_wipers_and_mirrors(col, root)
    _build_matrix_displays(col, root)
    _build_rear_taillights_and_badges(col, root, body_pivots["Trunk"])
    _build_license_plates_and_decals(col, root)
    _build_roof_ac_and_driving_school_sign(col, root)
