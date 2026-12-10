# -*- coding: utf-8 -*-
"""
Высокодетализированный экстерьер Mercedes-Benz Citaro O 530 (1998 original shape, 1-е поколение):
- Большая 3D трёхлучевая звезда Mercedes-Benz в центре передней маски + 3D-шильдики CITARO, O 530, Mercedes-Benz;
- Каплевидно-трапециевидные фары 1-го поколения (сдвоенные рефлекторы, янтарные поворотники, ПТФ в бампере);
- Вертикальные 3-секционные задние фонари O 530 (рубиновый/янтарный/красный), фонарь заднего хода и ПТФ в бампере;
- 3 янтарных светодиодных табло маршрута (10 DriveSim Transit · Hauptbahnhof, боковое и заднее);
- 2 огромных пантографных автобусных стеклоочистителя;
- Культовые асимметричные роговидные автобусные зеркала (выносная "рогатка" справа + кронштейн слева);
- Номера Штутгарта S MB 530 (TÜV 00) с рамками DriveSim.org;
- Крышный кондиционер Konvekta (высота 3.080 м!), 2 аварийных люка, вывеска Driving School;
- Вентиляционные решётки радиатора OM 906 по левому заднему борту, боковые маркеры и деколи DriveSim Transit!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
import body_surface as BS
from materials import get_material
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    assign_planar_uv,
)


def _make_mb_3d_star(name, radius, depth, location, rotation, col, parent):
    """Строит точную гранёную 3D трёхлучевую звезду Mercedes-Benz в хромированном кольце."""
    piv = make_empty(f"{name}_Pivot", location=location, rotation=rotation, col=col, parent=parent, size=0.04)
    # 1. Тёмная подложка крепления (обеспечивает жёсткий контакт со щитком/люком!)
    make_cylinder(f"{name}_MountDisc", radius=radius * 0.96, depth=depth * 0.7, axis="Y",
                  location=(0.0, -depth * 0.35, 0.0), mat_name="gloss_black", col=col, parent=piv)
    # 2. Хромированное наружное кольцо
    make_hollow_cylinder(f"{name}_Ring", r_outer=radius, r_inner=radius * 0.86, depth=depth,
                         segments=40, axis="Y", location=(0.0, 0.0, 0.0),
                         mat_name="chrome", col=col, parent=piv)
    # 3. Объёмная 3-лучевая гранёная звезда (3 пирамидальных ребра под 120°!)
    bm = bmesh.new()
    y_back = -depth * 0.35
    y_ridge = depth * 0.62
    r_tip = radius * 0.89
    r_val = radius * 0.165
    v_center_f = bm.verts.new((0.0, y_ridge, 0.0))
    v_center_b = bm.verts.new((0.0, y_back, 0.0))
    tips = []
    vals = []
    for k in range(3):
        a_tip = math.radians(90.0 + k * 120.0)
        a_val = math.radians(90.0 + k * 120.0 + 60.0)
        tips.append(bm.verts.new((r_tip * math.cos(a_tip), y_back + depth * 0.15, r_tip * math.sin(a_tip))))
        vals.append(bm.verts.new((r_val * math.cos(a_val), y_back + depth * 0.28, r_val * math.sin(a_val))))
    for k in range(3):
        kp = (k - 1) % 3
        bm.faces.new((v_center_f, vals[kp], tips[k]))
        bm.faces.new((v_center_f, tips[k], vals[k]))
        bm.faces.new((v_center_b, tips[k], vals[kp]))
        bm.faces.new((v_center_b, vals[k], tips[k]))
    create_mesh_object(f"{name}_StarRays", bm, mat_name="chrome", col=col, parent=piv,
                       smooth=False, edge_split_deg=25.0)
    return piv


def _make_3d_text_badge(name, text, size, extrude, location, rotation, mat_name, col, parent):
    """Создаёт 3D-шильдик из FONT-кривой (конвертируется в Mesh в assemble.py)."""
    fc = bpy.data.curves.new(name + "_Curve", "FONT")
    fc.body = text
    fc.size = size
    fc.extrude = extrude
    fc.bevel_depth = 0.0007
    fc.align_x = "CENTER"
    fc.align_y = "CENTER"
    fo = bpy.data.objects.new(name, fc)
    fo.location = location
    fo.rotation_euler = rotation
    fo.data.materials.append(get_material(mat_name))
    col.objects.link(fo)
    fo.parent = parent
    return fo


def _build_headlights_and_front_lamps(col, parent):
    """
    Культовые фары Mercedes-Benz Citaro O 530 (1998, 1-е поколение, фото 02/03/04!):
    - Характерная трапециевидно-каплевидная форма со скошенным к центру внутренним краем;
    - Внутренняя секция дальнего света + средняя секция ближнего света + наружный поворотник с янтарной лампой;
    - Прозрачный рифлёный колпак фары + круглые/прямоугольные ПТФ в переднем бампере + верхние габариты!
    """
    for sx, tag in [(-1, "L"), (1, "R")]:
        # Контур фары в координатах |X| = 0.71..1.185, Z = 0.605..0.778
        x_in, x_out = 0.710, 1.185
        z_bot = 0.606

        # 1. Яркий хромированный внутренний рефлектор-подложка строго по кривой eval_front_y!
        bm_rf = bmesh.new()
        nx_r = 14
        vb, vt = [], []
        for i in range(nx_r):
            tx = i / (nx_r - 1)
            ax = x_in + (x_out - x_in) * tx
            z_hi = 0.695 + 0.080 * (tx ** 0.65)
            z_lo = z_bot + 0.008 * (1.0 - tx)
            yb = BS.eval_front_y(sx * ax, 0.69) - 0.042
            vb.append(bm_rf.verts.new((sx * ax, yb, z_lo)))
            vt.append(bm_rf.verts.new((sx * ax, yb, z_hi)))
        for i in range(nx_r - 1):
            bm_rf.faces.new((vb[i], vb[i + 1], vt[i + 1], vt[i]))
        rf_obj = create_mesh_object(f"Headlight_ReflectorBack_{tag}", bm_rf, mat_name="steel_wheel_silver",
                                    col=col, parent=parent, smooth=True, edge_split_deg=35.0)
        mod_s = rf_obj.modifiers.new("Solidify", "SOLIDIFY")
        mod_s.thickness = 0.022
        mod_s.offset = -1.0

        # 2. Сдвоенные круглые хромированные рефлекторы (дальний + ближний свет), строго вдоль eval_front_y!
        for x_ref, r_ref, rtag in [(0.815, 0.056, "High"), (0.965, 0.066, "Low")]:
            yr = BS.eval_front_y(sx * x_ref, 0.692) - 0.024
            # Лёгкий разворот по касательной передка
            dy_dx = (BS.eval_front_y(sx * (x_ref + 0.03), 0.692) - BS.eval_front_y(sx * (x_ref - 0.03), 0.692)) / (sx * 0.06)
            yaw_r = math.atan(dy_dx)
            make_hollow_cylinder(f"Headlight_Reflector_{tag}_{rtag}", r_outer=r_ref, r_inner=r_ref * 0.68,
                                 depth=0.052, segments=28, axis="Y",
                                 location=(sx * x_ref, yr, 0.686), rotation=(0.0, 0.0, yaw_r),
                                 mat_name="mirror_chrome", col=col, parent=parent)
            make_cylinder(f"Headlight_Bulb_{tag}_{rtag}", radius=0.020, depth=0.044, axis="Y",
                          location=(sx * x_ref, yr + 0.010, 0.686), rotation=(0.0, 0.0, yaw_r),
                          mat_name="marker_white", col=col, parent=parent)

        # 3. Наружная секция поворотника (яркий янтарный призматический поворотник у внешнего угла фары!)
        x_trn = sx * 1.115
        y_trn = BS.eval_front_y(x_trn, 0.692) - 0.020
        dy_dx_t = (BS.eval_front_y(sx * 1.15, 0.692) - BS.eval_front_y(sx * 1.08, 0.692)) / (sx * 0.07)
        yaw_t = math.atan(dy_dx_t)
        make_box(f"Headlight_TurnChamber_{tag}", size=(0.118, 0.042, 0.134),
                 location=(x_trn, y_trn, 0.694), rotation=(0.0, 0.0, yaw_t), bevel=0.014,
                 mat_name="taillight_reflector_amber", col=col, parent=parent)
        make_cylinder(f"Headlight_TurnBulb_{tag}", radius=0.022, depth=0.036, axis="Y",
                      location=(x_trn, y_trn + 0.012, 0.694), rotation=(0.0, 0.0, yaw_t),
                      mat_name="amber_bulb", col=col, parent=parent)

        # 4. Фирменная профилированная стеклянная/поликарбонатная линза O 530 (поверхности строго по eval_front_y!)
        bm = bmesh.new()
        nx_l, nz_l = 16, 6
        ov = [[None] * nz_l for _ in range(nx_l)]
        iv = [[None] * nz_l for _ in range(nx_l)]
        for i in range(nx_l):
            tx = i / (nx_l - 1)
            ax = x_in + (x_out - x_in) * tx
            # Характерный скошенный верхний контур фары 1-го поколения Citaro:
            # низкий у внутреннего края (0.695), поднимается вверх к наружному углу (0.778)!
            z_hi = 0.695 + 0.083 * (tx ** 0.65)
            z_lo = z_bot + 0.008 * (1.0 - tx)
            for j in range(nz_l):
                tz = j / (nz_l - 1)
                z = z_lo + (z_hi - z_lo) * tz
                y = BS.eval_front_y(sx * ax, z) + 0.006
                ov[i][j] = bm.verts.new((sx * ax, y, z))
                iv[i][j] = bm.verts.new((sx * ax, y - 0.018, z))
        for i in range(nx_l - 1):
            for j in range(nz_l - 1):
                bm.faces.new((ov[i][j], ov[i + 1][j], ov[i + 1][j + 1], ov[i][j + 1]))
                bm.faces.new((iv[i][j + 1], iv[i + 1][j + 1], iv[i + 1][j], iv[i][j]))
            bm.faces.new((ov[i][0], iv[i][0], iv[i + 1][0], ov[i + 1][0]))
            bm.faces.new((ov[i][-1], ov[i + 1][-1], iv[i + 1][-1], iv[i][-1]))
        for j in range(nz_l - 1):
            bm.faces.new((ov[0][j], ov[0][j + 1], iv[0][j + 1], iv[0][j]))
            bm.faces.new((ov[-1][j], iv[-1][j], iv[-1][j + 1], ov[-1][j + 1]))
        lens_obj = create_mesh_object(f"Headlight_Lens_{tag}", bm, mat_name="glass_headlight", col=col, parent=parent,
                                      smooth=True, edge_split_deg=40.0)
        assign_planar_uv(lens_obj.data, axis="Y")

        # 5. Противотуманные фары (ПТФ) в нижнем переднем бампере (|X|=0.96, Z=0.395)
        x_fog = sx * 0.96
        y_fog = BS.eval_front_y(x_fog, 0.395) + 0.010
        make_box(f"Front_Fog_Housing_{tag}", size=(0.155, 0.045, 0.072),
                 location=(x_fog, y_fog - 0.008, 0.395), bevel=0.010,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_cylinder(f"Front_Fog_Reflector_{tag}", radius=0.028, depth=0.032, axis="Y",
                      location=(x_fog, y_fog + 0.006, 0.395), mat_name="mirror_chrome", col=col, parent=parent)
        make_cylinder(f"Front_Fog_Lens_{tag}", radius=0.030, depth=0.012, axis="Y",
                      location=(x_fog, y_fog + 0.016, 0.395), mat_name="glass_headlight", col=col, parent=parent)

        # 6. Верхние белые габаритные огни на лбу крыши (Z=2.76)
        x_mk = sx * 0.96
        y_mk = BS.eval_front_y(x_mk, 2.75) + 0.006
        make_box(f"Front_Roof_MarkerBase_{tag}", size=(0.078, 0.032, 0.036),
                 location=(x_mk, y_mk - 0.006, 2.755), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"Front_Roof_MarkerLens_{tag}", size=(0.062, 0.022, 0.026),
                 location=(x_mk, y_mk + 0.006, 2.755), bevel=0.005,
                 mat_name="marker_white", col=col, parent=parent)


def _build_taillights_and_rear_lamps(col, parent):
    """
    Фирменные вертикальные 3-секционные задние фонари Mercedes-Benz Citaro O 530 (1998, фото 01!):
    - Рубиново-красный верхний сектор (стоп/габарит);
    - Янтарно-оранжевый средний сектор (поворотник);
    - Красный нижний сектор с катафотом;
    - В заднем бампере: белый фонарь заднего хода справа, красный задний ПТФ слева, катафоты и габариты;
    - Верхние красные габаритные огни в углах задней крыши!
    """
    for sx, tag in [(-1, "L"), (1, "R")]:
        x_tl = sx * 1.075
        y_tl = BS.eval_rear_y(x_tl, 0.94) - 0.008
        # Общая чёрная уплотнительная рамка вертикального фонаря (строго симметрично по центру секций!)
        make_box(f"Taillight_Frame_{tag}", size=(0.204, 0.046, 0.402),
                 location=(x_tl, y_tl + 0.010, 0.945), bevel=0.018,
                 mat_name="trim_black_matte", col=col, parent=parent)

        # 3 вертикальные секции (верх красный, центр янтарный, низ красный!)
        chambers = [
            ("TopBrake", 1.075, 0.122, "taillight_reflector_red", "taillight_red"),
            ("MidTurn",  0.945, 0.118, "taillight_reflector_amber", "taillight_amber"),
            ("BotTail",  0.815, 0.122, "taillight_reflector_red", "taillight_red"),
        ]
        for ctag, zc, hz, mat_ref, mat_lens in chambers:
            make_box(f"Taillight_{ctag}_Ref_{tag}", size=(0.178, 0.036, hz - 0.010),
                     location=(x_tl, y_tl + 0.004, zc), bevel=0.014,
                     mat_name=mat_ref, col=col, parent=parent)
            lo = make_box(f"Taillight_{ctag}_Lens_{tag}", size=(0.186, 0.022, hz - 0.004),
                          location=(x_tl, y_tl - 0.014, zc), bevel=0.012,
                          mat_name=mat_lens, col=col, parent=parent)
            assign_planar_uv(lo.data, axis="Y")

        # В заднем бампере: справа белый фонарь заднего хода, слева красный ПТФ (фото 01!)
        x_bl = sx * 0.72
        y_bl = BS.eval_rear_y(x_bl, 0.44) - 0.014
        make_box(f"Rear_Bumper_LampFrame_{tag}", size=(0.112, 0.030, 0.112),
                 location=(x_bl, y_bl + 0.008, 0.440), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=parent)
        lmat = "taillight_clear" if sx > 0 else "taillight_red"
        make_box(f"Rear_Bumper_LampLens_{tag}", size=(0.092, 0.020, 0.092),
                 location=(x_bl, y_bl - 0.006, 0.440), bevel=0.006,
                 mat_name=lmat, col=col, parent=parent)

        # Вертикальный красный катафот + боковой янтарный маркер угла заднего бампера
        x_rf = sx * 0.90
        y_rf = BS.eval_rear_y(x_rf, 0.44) - 0.012
        make_box(f"Rear_Bumper_Reflector_{tag}", size=(0.036, 0.024, 0.125),
                 location=(x_rf, y_rf - 0.004, 0.440), bevel=0.004,
                 mat_name="taillight_reflector_red", col=col, parent=parent)
        make_box(f"Rear_Corner_AmberMarker_{tag}", size=(0.022, 0.045, 0.095),
                 location=(sx * (S.HALF_W - 0.002), -5.80, 0.435), bevel=0.005,
                 mat_name="marker_amber", col=col, parent=parent)

        # Верхние красные габаритные огни на корме (Z=2.55, фото 01!)
        x_top = sx * 0.86
        y_top = S.Y_REAR_WALL - 0.006
        make_box(f"Rear_Upper_MarkerFrame_{tag}", size=(0.092, 0.030, 0.068),
                 location=(x_top, y_top + 0.010, 2.555), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"Rear_Upper_MarkerRed_{tag}", size=(0.072, 0.022, 0.048),
                 location=(x_top, y_top - 0.006, 2.555), bevel=0.005,
                 mat_name="marker_red", col=col, parent=parent)

    # 4 боковых янтарных габаритных огня-маркера вдоль нижней юбки каждого борта
    marker_ys = [4.65, 1.85, -1.15, -4.95]
    for sx, tag in [(-1, "L"), (1, "R")]:
        for idx, ym in enumerate(marker_ys):
            # Не ставим на дверных проёмах правого борта!
            if sx > 0 and (
                (S.DOOR1_Y_REAR - 0.08 <= ym <= S.DOOR1_Y_FRONT + 0.08) or
                (S.DOOR2_Y_REAR - 0.08 <= ym <= S.DOOR2_Y_FRONT + 0.08) or
                (S.DOOR3_Y_REAR - 0.08 <= ym <= S.DOOR3_Y_FRONT + 0.08)
            ):
                ym_use = 2.05 if idx == 0 else (-1.20 if idx == 2 else -5.15)
            else:
                ym_use = ym
            make_box(f"Side_Marker_{tag}_{idx}", size=(0.022, 0.095, 0.036),
                     location=(sx * (S.HALF_W + 0.002), ym_use, 0.390), bevel=0.005,
                     mat_name="marker_amber", col=col, parent=parent)


def _build_route_matrix_displays(col, parent):
    """Строит 3 маршрутных светодиодных табло (переднее, правое боковое и заднее) в чёрных корпусах."""
    # 1. Переднее широкое верхнее табло: "10  DriveSim Transit · Hauptbahnhof"
    make_box("Matrix_Front_Housing", size=(1.96, 0.20, 0.285),
             location=(0.0, 5.66, 2.505), bevel=0.012,
             mat_name="trim_black_matte", col=col, parent=parent)
    # Боковые кронштейны крепления короба к потолочной раме (гарантирует 0 floating!)
    make_box("Matrix_Front_TopMount", size=(1.96, 0.24, 0.085),
             location=(0.0, 5.64, 2.665), mat_name="chassis_black", col=col, parent=parent)
    scr_f = make_box("Matrix_Front_Screen", size=(1.86, 0.018, 0.255),
                     location=(0.0, 5.762, 2.505), mat_name="matrix_front", col=col, parent=parent)
    assign_planar_uv(scr_f.data, axis="Y", flip_x=True)

    # 2. Правое боковое маршрутное табло ("10 Hauptbahnhof") позади 1-й двери вверху окна
    make_box("Matrix_Side_Housing", size=(0.14, 1.18, 0.235),
             location=(S.HALF_W - 0.115, 3.30, 2.265), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Matrix_Side_Mount", size=(0.14, 1.18, 0.065),
             location=(S.HALF_W - 0.115, 3.30, 2.405), mat_name="chassis_black", col=col, parent=parent)
    scr_s = make_box("Matrix_Side_Screen", size=(0.018, 1.10, 0.205),
                     location=(S.HALF_W - 0.044, 3.30, 2.265), mat_name="matrix_side", col=col, parent=parent)
    assign_planar_uv(scr_s.data, axis="X", flip_x=False)

    # 3. Заднее верхнее табло номера маршрута ("10")
    make_box("Matrix_Rear_Housing", size=(0.56, 0.18, 0.265),
             location=(0.0, -5.82, 2.515), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Matrix_Rear_Mount", size=(0.56, 0.22, 0.075),
             location=(0.0, -5.80, 2.665), mat_name="chassis_black", col=col, parent=parent)
    scr_r = make_box("Matrix_Rear_Screen", size=(0.48, 0.018, 0.235),
                     location=(0.0, -5.912, 2.515), mat_name="matrix_rear", col=col, parent=parent)
    assign_planar_uv(scr_r.data, axis="Y", flip_x=False)


def _build_wipers_and_bus_mirrors(col, parent):
    """
    2 огромных пантографных автобусных стеклоочистителя +
    культовые асимметричные выносные зеркала Mercedes-Benz Citaro O 530 (фото 02, 03, 04!).
    """
    # 1. Пара мощных автобусных стеклоочистителей (пантографная кинематика, щётки по 0.92 м!)
    for sx, tag in [(-1, "L"), (1, "R")]:
        x0 = sx * 0.56
        y0 = BS.eval_front_y(x0, 1.19) + 0.008
        make_cylinder(f"Wiper_PivotHub_{tag}", radius=0.026, depth=0.055, axis="Y",
                      location=(x0, y0, 1.195), mat_name="trim_black_matte", col=col, parent=parent)
        # Основной и параллельный пантографный рычаги
        x_tip = x0 - sx * 0.42
        y_tip = BS.eval_front_y(x_tip, 1.32) + 0.024
        make_tube_along_points(
            f"Wiper_ArmMain_{tag}",
            [(x0, y0 + 0.018, 1.195), (0.5 * (x0 + x_tip), y_tip + 0.012, 1.265), (x_tip, y_tip, 1.315)],
            radius=0.010, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=parent
        )
        make_tube_along_points(
            f"Wiper_ArmSub_{tag}",
            [(x0 + sx * 0.028, y0 + 0.014, 1.188), (x_tip + sx * 0.024, y_tip - 0.004, 1.300)],
            radius=0.006, segments=8, samples=8, mat_name="trim_black_matte", col=col, parent=parent
        )
        # Широкая резиновая щётка (прижата вдоль низа лобового проёма)
        x_b0 = sx * 0.06
        x_b1 = sx * 0.96
        make_tube_along_points(
            f"Wiper_Blade_{tag}",
            [(x_b0, BS.eval_front_y(x_b0, 1.31) + 0.014, 1.315),
             (x_tip, y_tip, 1.315),
             (x_b1, BS.eval_front_y(x_b1, 1.31) + 0.014, 1.315)],
            radius=0.011, segments=8, samples=12, mat_name="rubber_black", col=col, parent=parent
        )

    # 2. ЛЕВОЕ ЗЕРКАЛО ВОДИТЕЛЯ (-X): массивный верхний кронштейн от стойки A + высокий вертикальный корпус
    make_box("Mirror_L_MountPlate", size=(0.055, 0.14, 0.14),
             location=(-S.HALF_W + 0.015, 5.66, 2.38), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_tube_along_points(
        "Mirror_L_Arm",
        [(-S.HALF_W + 0.01, 5.66, 2.38),
         (-S.HALF_W - 0.14, 5.74, 2.40),
         (-S.HALF_W - 0.22, 5.78, 2.32),
         (-S.HALF_W - 0.22, 5.78, 2.15)],
        radius=0.024, segments=12, samples=16, mat_name="trim_black_matte", col=col, parent=parent
    )
    make_box("Mirror_L_Head", size=(0.185, 0.095, 0.42),
             location=(-S.HALF_W - 0.22, 5.77, 2.02), bevel=0.024,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Mirror_L_Glass", size=(0.155, 0.014, 0.38),
             location=(-S.HALF_W - 0.22, 5.722, 2.02), bevel=0.004,
             mat_name="mirror_chrome", col=col, parent=parent)

    # 3. ПРАВОЕ ВЫНОСНОЕ РОГОВИДНОЕ ЗЕРКАЛО ("рогатка" Citaro O 530, фото 02/04!):
    # Длинная аэродинамическая дуга, выходящая из верхнего правого угла лба вперёд за лобовое!
    make_box("Mirror_R_MountPlate", size=(0.10, 0.16, 0.16),
             location=(S.HALF_W - 0.035, 5.72, 2.60), bevel=0.012,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_tube_along_points(
        "Mirror_R_HornArm",
        [(S.HALF_W - 0.04, 5.72, 2.60),
         (S.HALF_W + 0.06, 5.96, 2.64),
         (S.HALF_W + 0.14, 6.16, 2.52),
         (S.HALF_W + 0.16, 6.20, 2.26)],
        radius=0.028, segments=14, samples=20, mat_name="trim_black_matte", col=col, parent=parent
    )
    make_box("Mirror_R_HeadMain", size=(0.195, 0.105, 0.44),
             location=(S.HALF_W + 0.16, 6.18, 2.12), bevel=0.026,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Mirror_R_GlassMain", size=(0.165, 0.014, 0.40),
             location=(S.HALF_W + 0.16, 6.126, 2.12), bevel=0.004,
             mat_name="mirror_chrome", col=col, parent=parent)
    # Нижнее широкоугольное бордюрное зеркало под правым корпусом
    make_box("Mirror_R_HeadWide", size=(0.155, 0.085, 0.145),
             location=(S.HALF_W + 0.16, 6.17, 1.84), bevel=0.020,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Mirror_R_GlassWide", size=(0.132, 0.014, 0.120),
             location=(S.HALF_W + 0.16, 6.126, 1.84), bevel=0.004,
             mat_name="mirror_chrome", col=col, parent=parent)


def _build_badges_and_plates(col, parent, hood_piv, trunk_piv):
    """3D-звёзды Mercedes-Benz (перед/зад), шильдики CITARO / O 530 / Mercedes-Benz и номера S MB 530."""
    px_h, py_h, pz_h = S.PIVOT_HOOD
    # 1. Огромная 3D-звезда Mercedes-Benz в центре переднего сервисного люка (крепится к hood_piv!)
    z_st = 0.875
    y_st = BS.eval_front_y(0.0, z_st) + 0.014
    _make_mb_3d_star("Front_MB_Star", radius=0.128, depth=0.022,
                     location=(0.0 - px_h, y_st - py_h, z_st - pz_h), rotation=(0.0, 0.0, 0.0),
                     col=col, parent=hood_piv)

    # 2. 3D-шильдик "CITARO" на левой стороне переднего люка (аккуратно прямо на белой маске, фото 02/04!)
    x_cb = -0.44
    z_cb = 0.865
    y_cb = BS.eval_front_y(x_cb, z_cb) + 0.005
    _make_3d_text_badge("Front_Badge_CITARO", "CITARO", size=0.044, extrude=0.006,
                        location=(x_cb - px_h, y_cb - py_h - 0.002, z_cb - pz_h),
                        rotation=(math.pi * 0.5, 0.0, math.pi),
                        mat_name="chrome", col=col, parent=hood_piv)

    # 3. Задние 3D-шильдики и 3D-звезда на чёрной полосе кормы и крышке двигателя (фото 01!)
    y_rb = S.Y_REAR_WALL - 0.004
    _make_3d_text_badge("Rear_Badge_CITARO", "CITARO", size=0.056, extrude=0.0045,
                        location=(-0.64, y_rb, 1.675), rotation=(math.pi * 0.5, 0.0, 0.0),
                        mat_name="chrome", col=col, parent=parent)
    _make_3d_text_badge("Rear_Badge_MercedesBenz", "Mercedes-Benz", size=0.048, extrude=0.004,
                        location=(0.56, y_rb, 1.675), rotation=(math.pi * 0.5, 0.0, 0.0),
                        mat_name="chrome", col=col, parent=parent)
    _make_3d_text_badge("Rear_Badge_O530", "O 530", size=0.046, extrude=0.004,
                        location=(0.0, y_rb, 1.675), rotation=(math.pi * 0.5, 0.0, 0.0),
                        mat_name="chrome", col=col, parent=parent)

    # Задняя 3D-звезда Mercedes-Benz в центре верхней части крышки двигателя (поднимается вместе с trunk_piv!)
    px_t, py_t, pz_t = S.PIVOT_TRUNK
    z_rst = 1.38
    y_rst = BS.eval_rear_y(0.0, z_rst) - 0.012
    _make_mb_3d_star("Rear_MB_Star", radius=0.095, depth=0.018,
                     location=(0.0 - px_t, y_rst - py_t, z_rst - pz_t), rotation=(0.0, 0.0, math.pi),
                     col=col, parent=trunk_piv)

    # 4. Немецкие евро-номера Штутгарта "S MB 530" (перед и зад) + чёрные рамки DriveSim.org
    plate_specs = [
        ("Front", BS.eval_front_y(0.0, 0.425) + 0.022, 0.425, True),
        ("Rear",  BS.eval_rear_y(0.0, 0.435) + 0.008,  0.435, False),
    ]
    for ptag, yp, zp, is_front in plate_specs:
        sgn = 1.0 if is_front else -1.0
        make_box(f"Plate_Frame_{ptag}", size=(0.545, 0.018, 0.138),
                 location=(0.0, yp - sgn * 0.005, zp - 0.006), bevel=0.003,
                 mat_name="trim_black_matte", col=col, parent=parent)
        pl = make_box(f"Plate_Metal_{ptag}", size=(0.520, 0.008, 0.112),
                      location=(0.0, yp + sgn * 0.006, zp + 0.002), bevel=0.002,
                      mat_name="license_plate", col=col, parent=parent)
        assign_planar_uv(pl.data, axis="Y", flip_x=is_front)
        bar = make_box(f"Plate_HolderBar_{ptag}", size=(0.480, 0.006, 0.024),
                       location=(0.0, yp + sgn * 0.007, zp - 0.062),
                       mat_name="plate_holder_drivesim", col=col, parent=parent)
        assign_planar_uv(bar.data, axis="Y", flip_x=is_front)


def _build_roof_ac_hatches_and_sign(col, parent):
    """
    Крышное оборудование Citaro O 530:
    - Белый обтекаемый блок кондиционера Konvekta (высота ровно 3.080 м!) с боковыми решётками;
    - 2 аварийных крышных люка (передний и задний);
    - Фирменная табличка Driving School на передней части крыши!
    """
    # 1. Крышный блок кондиционера Konvekta (Y = +2.40..-2.10, X = ±0.86, Z_top = 3.080 м!)
    ny_ac, nx_ac = 24, 16
    bm_ac = bmesh.new()
    verts = [[None] * nx_ac for _ in range(ny_ac)]
    y0, y1 = -2.15, 2.45
    for i in range(ny_ac):
        ty = i / (ny_ac - 1)
        y = y0 + (y1 - y0) * ty
        # Плавные аэродинамические скаты спереди и сзади обтекателя
        end_fade = 1.0
        if ty < 0.14:
            end_fade = math.sin((ty / 0.14) * math.pi * 0.5)
        elif ty > 0.86:
            end_fade = math.sin(((1.0 - ty) / 0.14) * math.pi * 0.5)
        for j in range(nx_ac):
            tx = -1.0 + 2.0 * (j / (nx_ac - 1))
            w_half = 0.86 * (0.82 + 0.18 * end_fade)
            x = tx * w_half
            arch_x = math.sqrt(max(0.0, 1.0 - (tx * 0.92) ** 2))
            z_base = BS.eval_roof_z(x) - 0.015
            z = z_base + (S.Z_AC_TOP - z_base) * (0.35 + 0.65 * arch_x) * (0.15 + 0.85 * end_fade)
            verts[i][j] = bm_ac.verts.new((x, y, z))
    for i in range(ny_ac - 1):
        for j in range(nx_ac - 1):
            bm_ac.faces.new((verts[i][j], verts[i][j + 1], verts[i + 1][j + 1], verts[i + 1][j]))
    ac_obj = create_mesh_object("Roof_Konvekta_AC_Pod", bm_ac, mat_name="paint_polar_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=42.0)
    # Нижнее основание кондиционера, вмурованное в крышу (0 floating!)
    make_box("Roof_Konvekta_AC_Base", size=(1.66, 4.35, 0.12),
             location=(0.0, 0.15, 2.865), bevel=0.025,
             mat_name="trim_black_matte", col=col, parent=parent)
    # Боковые решётки теплообменника и 3 верхних вентилятора кондиционера
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Roof_Konvekta_SideGrille_{tag}", size=(0.026, 2.85, 0.11),
                 location=(sx * 0.835, 0.15, 2.945), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=parent)
    for k, yf in enumerate([-0.95, 0.15, 1.25]):
        make_hollow_cylinder(f"Roof_Konvekta_FanRing_{k}", r_outer=0.26, r_inner=0.22, depth=0.032,
                             segments=24, axis="Z", location=(0.0, yf, 3.068),
                             mat_name="trim_black_matte", col=col, parent=parent)

    # 2. 2 аварийных крышных люка (спереди и сзади от кондиционера)
    for idx, yh in enumerate([3.55, -3.55]):
        make_box(f"Roof_EscapeHatch_Frame_{idx}", size=(0.82, 0.68, 0.065),
                 location=(0.0, yh, 2.865), bevel=0.012,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"Roof_EscapeHatch_Lid_{idx}", size=(0.86, 0.72, 0.042),
                 location=(0.0, yh, 2.905), bevel=0.015,
                 mat_name="paint_polar_white", col=col, parent=parent)

    # 3. Короб-табличка "Driving School" на передней части крыши (Y = +4.88, прочно закреплён на крыше!)
    y_ds = 4.88
    z_ds = 2.955
    make_box("Roof_DrivingSchool_MountBar", size=(1.12, 0.18, 0.075),
             location=(0.0, y_ds, 2.862), bevel=0.008,
             mat_name="roof_sign_frame_blue", col=col, parent=parent)
    make_box("Roof_DrivingSchool_BoxBody", size=(1.14, 0.17, 0.175),
             location=(0.0, y_ds, z_ds), bevel=0.016,
             mat_name="roof_sign_frame_blue", col=col, parent=parent)
    # Лицевая и тыльная световые панели "Driving School"
    ds_f = make_box("Roof_DrivingSchool_FaceF", size=(1.04, 0.014, 0.145),
                    location=(0.0, y_ds + 0.084, z_ds), mat_name="roof_sign_driving_school", col=col, parent=parent)
    assign_planar_uv(ds_f.data, axis="Y", flip_x=True)
    ds_r = make_box("Roof_DrivingSchool_FaceR", size=(1.04, 0.014, 0.145),
                    location=(0.0, y_ds - 0.084, z_ds), mat_name="roof_sign_driving_school", col=col, parent=parent)
    assign_planar_uv(ds_r.data, axis="Y", flip_x=False)


def _build_side_grilles_and_livery_decals(col, parent):
    """
    Вентиляционные решётки бокового радиатора OM 906 hLA по левому заднему борту (-X),
    лючок дизельного бака на правом борту и чистые нейтральные надписи DriveSim.org · DriveSim Transit!
    """
    # 1. Большая нижняя вентиляционная решётка радиатора на левом заднем борту (-X, Y = -4.60..-5.65)
    make_box("SideL_RadiatorGrille_Frame", size=(0.036, 1.06, 0.68),
             location=(-(S.HALF_W - 0.006), -5.12, 0.94), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=parent)
    for k in range(11):
        zl = 0.65 + k * 0.056
        make_box(f"SideL_RadiatorGrille_Slat_{k}", size=(0.022, 1.00, 0.018),
                 location=(-(S.HALF_W + 0.004), -5.12, zl), rotation=(0.0, 0.28, 0.0),
                 mat_name="chassis_frame_grey", col=col, parent=parent)
    # Верхняя воздухозаборная решётка у заднего левого угла (фото 03!)
    make_box("SideL_UpperIntake_Frame", size=(0.032, 0.54, 0.20),
             location=(-(S.HALF_W - 0.005), -5.44, 2.52), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)
    for k in range(5):
        make_box(f"SideL_UpperIntake_Slat_{k}", size=(0.020, 0.48, 0.016),
                 location=(-(S.HALF_W + 0.004), -5.44, 2.45 + k * 0.034),
                 mat_name="chassis_frame_grey", col=col, parent=parent)

    # Лючок топливного бака ДТ (300 л) на правом борту позади передней оси
    make_box("SideR_DieselFuelDoor", size=(0.014, 0.24, 0.22),
             location=(S.HALF_W + 0.002, 1.48, 0.58), bevel=0.004,
             mat_name="livery_drivesim_blue", col=col, parent=parent)
    make_box("SideR_DieselFuelDoor_Recess", size=(0.010, 0.25, 0.23),
             location=(S.HALF_W + 0.001, 1.48, 0.58), mat_name="rubber_black", col=col, parent=parent)

    # 2. Чистые нейтральные бортовые надписи "DriveSim.org · DriveSim Transit" (в белой зоне пояса Z=0.79..1.03!)
    # Левый борт (-X): по центру между осями
    dec_l = make_box("Decal_DriveSim_Left", size=(0.008, 1.95, 0.275),
                     location=(-(S.HALF_W + 0.002), 0.15, 0.915),
                     mat_name="decal_drivesim_transit", col=col, parent=parent)
    assign_planar_uv(dec_l.data, axis="X", flip_x=True)

    # Правый борт (+X): на чистых панелях между 1-2 и 2-3 дверями (не заходят на двери и арки!)
    dec_r1 = make_box("Decal_DriveSim_Right_Front", size=(0.008, 1.48, 0.245),
                      location=(S.HALF_W + 0.002, 1.72, 0.915),
                      mat_name="decal_drivesim_transit", col=col, parent=parent)
    assign_planar_uv(dec_r1.data, axis="X", flip_x=False)

    dec_r2 = make_box("Decal_DriveSim_Right_Rear", size=(0.008, 1.48, 0.245),
                      location=(S.HALF_W + 0.002, -1.20, 0.915),
                      mat_name="decal_drivesim_transit", col=col, parent=parent)
    assign_planar_uv(dec_r2.data, axis="X", flip_x=False)


def build_exterior_details(root, body_pivots):
    """Главная функция сборки всего экстерьера Citaro O 530 (1998)."""
    col = get_or_create_collection("03_Exterior_Details_Optics")
    _build_headlights_and_front_lamps(col, root)
    _build_taillights_and_rear_lamps(col, root)
    _build_route_matrix_displays(col, root)
    _build_wipers_and_bus_mirrors(col, root)
    _build_badges_and_plates(col, root, body_pivots["Hood"], body_pivots["Trunk"])
    _build_roof_ac_hatches_and_sign(col, root)
    _build_side_grilles_and_livery_decals(col, root)
