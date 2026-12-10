# -*- coding: utf-8 -*-
"""
Детали экстерьера Audi A3 (8L, 1999) — 1-в-1 с референсными фото 01 & 02:
- Фирменная трапециевидная решётка радиатора Audi A3 8L: матово-чёрные горизонтальные ламели,
  чётка хромированная внешняя трапециевидная рамка и 3D ЧЕТЫРЕ ПЕРЕПЛЕТЁННЫХ КОЛЬЦА AUDI (Audi_Rings_Front);
- Передняя объёмная рамка номера IN A3 199 с полосой DriveSim.org;
- 2-секционные дорестайлинговые фары Audi A3 8L (pre-2000): рифлёная основная фара H7/H1 +
  вертикальный уплотнитель + отдельный наружный прозрачный угловой поворотник с янтарной лампой!;
- Фирменные округлые клиновидные задние фонари Audi A3 8L: рубиново-красный верх и низ +
  чёткая светлая/дымчатая горизонтальная полоса поворотника и заднего хода;
- Открытый проём лобового стекла с уплотнителем (БЕЗ стекла!), жабо, 2 передних дворника;
- Крышный световой короб 'Driving School' и задняя наклонная антенна Audi A3 8L.
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from build_body import make_conformal_decal, make_audi_4rings
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, add_subsurf, assign_planar_uv,
)


def _eval_grille_half_w(z):
    """Полуширина фирменной трапециевидной решётки Audi A3 8L (шире вверху, чуть уже внизу)."""
    t = max(0.0, min(1.0, (z - 0.542) / (0.672 - 0.542)))
    return 0.338 + 0.036 * t


def _build_front_grille_and_plate_a3(col, parent):
    """
    Культовая трапециевидная решётка Audi A3 (8L, 1999) с хромированным кантом,
    чёрными ламелями и 3D ЧЕТЫРЬМЯ КОЛЬЦАМИ AUDI (фото 02!) + передний номер IN A3 199!
    """
    objs = []
    z_bot, z_top = 0.542, 0.672

    # 1. Чёрная подложка внутри трапециевидной решётки
    g_back = []
    for iz in range(7):
        z = z_bot + (z_top - z_bot) * iz / 6.0
        hw = _eval_grille_half_w(z) - 0.004
        row = []
        for ix in range(18):
            x = -hw + 2.0 * hw * ix / 17.0
            y = BS.eval_front_face_y(x, z) - 0.024
            row.append(Vector((x, y, z)))
        g_back.append(row)
    objs.append(create_mesh_object("Grille_Inner_Backing", build_grid_bmesh(g_back),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # 2. Пять чётких матово-чёрных горизонтальных ламелей решётки Audi A3 8L + 4 вертикальных ребра!
    for il, z_bar in enumerate([0.562, 0.584, 0.607, 0.630, 0.652]):
        hw = _eval_grille_half_w(z_bar) - 0.006
        g_slat = []
        for dz, dy in [(-0.0040, -0.022), (-0.0040, -0.002), (0.0040, -0.002), (0.0040, -0.022)]:
            row = []
            for k in range(18):
                x = -hw + 2.0 * hw * k / 17.0
                row.append(Vector((x, BS.eval_front_face_y(x, z_bar + dz) + dy, z_bar + dz)))
            g_slat.append(row)
        objs.append(create_mesh_object(f"Grille_Black_Slat_{il+1}",
                                       build_grid_bmesh(g_slat, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    for iv, x_rib in enumerate([-0.24, -0.10, 0.10, 0.24]):
        g_vr = []
        for iz in range(6):
            z = z_bot + 0.008 + (z_top - z_bot - 0.016) * iz / 5.0
            y0 = BS.eval_front_face_y(x_rib, z) - 0.023
            y1 = BS.eval_front_face_y(x_rib, z) - 0.008
            g_vr.append([
                Vector((x_rib - 0.004, y0, z)), Vector((x_rib + 0.004, y0, z)),
                Vector((x_rib + 0.004, y1, z)), Vector((x_rib - 0.004, y1, z)),
            ])
        objs.append(create_mesh_object(f"Grille_Vertical_Rib_{iv+1}",
                                       build_grid_bmesh(g_vr, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # 3. ФИРМЕННАЯ ЧЁТКАЯ ХРОМИРОВАННАЯ ТРАПЕЦИЕВИДНАЯ РАМКА ПО ПЕРИМЕТРУ РЕШЁТКИ AUDI A3 8L (фото 02!)
    # Генерируем замкнутый плавно скруглённый трапециевидный контур в плоскости (X, Z)
    def _trap_perim_pts(shrink=0.0):
        pts = []
        r_c = 0.016
        zb = z_bot + shrink
        zt = z_top - shrink
        wb = _eval_grille_half_w(z_bot) - shrink
        wt = _eval_grille_half_w(z_top) - shrink
        # Нижняя сторона слева направо
        for k in range(12):
            t = k / 11.0
            pts.append((-(wb - r_c) * (1.0 - t) + (wb - r_c) * t, zb))
        # Нижний правый скруглённый угол
        for k in range(1, 5):
            a = -math.pi * 0.5 + (math.pi * 0.5) * k / 4.0
            pts.append(((wb - r_c) + r_c * math.cos(a), (zb + r_c) + r_c * math.sin(a)))
        # Правая наклонная сторона снизу вверх
        for k in range(1, 6):
            t = k / 5.0
            z_cur = (zb + r_c) * (1.0 - t) + (zt - r_c) * t
            pts.append((_eval_grille_half_w(z_cur) - shrink, z_cur))
        # Верхний правый скруглённый угол
        for k in range(1, 5):
            a = 0.0 + (math.pi * 0.5) * k / 4.0
            pts.append(((wt - r_c) + r_c * math.cos(a), (zt - r_c) + r_c * math.sin(a)))
        # Верхняя сторона справа налево
        for k in range(1, 12):
            t = k / 11.0
            pts.append(((wt - r_c) * (1.0 - t) - (wt - r_c) * t, zt))
        # Верхний левый скруглённый угол
        for k in range(1, 5):
            a = math.pi * 0.5 + (math.pi * 0.5) * k / 4.0
            pts.append((-(wt - r_c) + r_c * math.cos(a), (zt - r_c) + r_c * math.sin(a)))
        # Левая наклонная сторона сверху вниз
        for k in range(1, 6):
            t = k / 5.0
            z_cur = (zt - r_c) * (1.0 - t) + (zb + r_c) * t
            pts.append((-(_eval_grille_half_w(z_cur) - shrink), z_cur))
        # Нижний левый скруглённый угол
        for k in range(1, 4):
            a = math.pi + (math.pi * 0.5) * k / 4.0
            pts.append((-(wb - r_c) + r_c * math.cos(a), (zb + r_c) + r_c * math.sin(a)))
        return pts

    p_out = _trap_perim_pts(shrink=0.0)
    p_in  = _trap_perim_pts(shrink=0.0115)
    g_chr = []
    for (xo, zo), (xi, zi) in zip(p_out, p_in):
        yo = BS.eval_front_face_y(xo, zo)
        yi = BS.eval_front_face_y(xi, zi)
        xm = 0.5 * (xo + xi)
        zm = 0.5 * (zo + zi)
        ym = BS.eval_front_face_y(xm, zm)
        g_chr.append([
            Vector((xo, yo - 0.022, zo)),
            Vector((xo, yo + 0.004, zo)),
            Vector((xm, ym + 0.008, zm)),
            Vector((xi, yi + 0.005, zi)),
            Vector((xi, yi - 0.022, zi)),
        ])
    objs.append(create_mesh_object("Grille_Chrome_TrapezoidFrame",
                                   build_grid_bmesh(g_chr, closed_u=True, closed_v=True),
                                   mat_name="chrome", col=col, parent=parent,
                                   smooth=True, edge_split_deg=55.0))

    # 4. ЧЕТЫРЕ ПЕРЕПЛЕТЁННЫХ 3D ХРОМИРОВАННЫХ КОЛЬЦА AUDI (Audi_Rings_Front) по центру решётки (фото 02!)
    z_em = 0.608
    y_em = BS.eval_front_face_y(0.0, z_em) + 0.005
    dy_em = BS.eval_front_face_y(0.0, z_em + 0.05) - BS.eval_front_face_y(0.0, z_em - 0.05)
    tilt_em = -math.atan2(dy_em, 0.10)
    _, r_objs = make_audi_4rings(
        "Audi_Rings_Front", r_outer=0.0365, r_inner=0.0295, depth=0.010, pitch=0.054,
        axis="Y", location=(0.0, y_em, z_em), rotation=(tilt_em, 0.0, 0.0),
        col=col, parent=parent, segments=34, back_bar=True, back_dir=-1.0, back_depth=0.024,
    )
    objs.extend(r_objs)

    # 5. Передняя объёмная 4-сторонняя рамка номера IN A3 199 с нижней полосой DriveSim.org!
    z_fp = 0.376
    y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.014
    dy_fp = BS.eval_front_face_y(0.0, z_fp + 0.05) - BS.eval_front_face_y(0.0, z_fp - 0.05)
    tilt_fp = -math.atan2(dy_fp, 0.10)
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, z_fp),
                         rotation=(tilt_fp, 0.0, 0.0), col=col, parent=parent, size=0.02)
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


def _build_headlights_a3_2piece(col, parent):
    """
    2-секционные дорестайлинговые фары Audi A3 (8L, 1999 pre-2000) — 1-в-1 с фото 02:
    - Внутренний основной блок (u=0.00..0.71): рифлёное прозрачное стекло, зеркальный двойной рефлектор
      H7 ближнего + H1 дальнего света с галогенными лампами и колпачками;
    - Чёткий вертикальный резиновый разделительный шов (u=0.715..0.735) — главный признак pre-2000 A3 8L!;
    - Отдельный наружный угловой прозрачный поворотник (u=0.735..1.00), огибающий угол переднего крыла,
      с хромированным отражателем и видимой янтарной лампой внутри!
    """
    objs = []
    z_bot = 0.542

    for side, tag in [(-1, "L"), (1, "R")]:
        x_out = 0.748

        def hl_pt(u, v, y_off=0.0):
            # Внутренний край чётко повторяет трапецию решётки Audi!
            z_est = z_bot + 0.130 * v
            x_in_v = _eval_grille_half_w(z_est) + 0.005
            x_mag = x_in_v + (x_out - x_in_v) * u
            z_top = BS.eval_headlight_top_z(x_mag)
            z = z_bot + (z_top - z_bot) * v
            y = BS.eval_front_face_y(x_mag, z) + y_off
            if u > 0.72:
                k = (u - 0.72) / 0.28
                y_wing = 1.828 + 0.040 * (v ** 1.15)
                y = y * (1.0 - k * 0.56) + (y_wing + y_off) * (k * 0.56)
                x_wing = BS.eval_body_side_x(y, z, include_wheel_flare=False) - 0.002
                x_mag = x_mag * (1.0 - k * 0.44) + x_wing * (k * 0.44)
            return Vector((side * x_mag, y, z))

        # 1. Основное рифлёное стекло фары (u=0.00..0.715) + отдельное стекло углового поворотника (u=0.730..1.00)!
        for utag, u0, u1, lmat, nx_s in [
            ("MainLens",   0.000, 0.716, "glass_headlight",   14),
            ("CornerLens", 0.728, 1.000, "glass_corner_clear", 8),
        ]:
            g_l = [[hl_pt(u0 + (u1 - u0) * ix / (nx_s - 1), iz / 9.0, y_off=0.001)
                    for ix in range(nx_s)] for iz in range(10)]
            if side < 0:
                g_l = [list(reversed(r)) for r in g_l]
            lo = create_mesh_object(f"Headlight_{utag}_{tag}", build_grid_bmesh(g_l),
                                    mat_name=lmat, col=col, parent=parent,
                                    smooth=True, edge_split_deg=None)
            assign_planar_uv(lo.data, axis="Y")
            add_subsurf(lo, 1, 1)
            objs.append(lo)

        # 2. Общий герметичный корпус + яркий рифлёный хромированный рефлектор Audi A3 8L
        nx, nz = 18, 10
        g_back_hl = [[hl_pt(ix / (nx - 1), iz / (nz - 1), y_off=-0.064) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_back_hl = [list(reversed(r)) for r in g_back_hl]
        bp_o = create_mesh_object(f"Headlight_Backplate_{tag}", build_grid_bmesh(g_back_hl),
                                  mat_name="headlight_reflector_bright", col=col, parent=parent, smooth=True)
        assign_planar_uv(bp_o.data, axis="Y")
        objs.append(bp_o)

        perim = (
            [(k / 9.0, 0.0) for k in range(10)]
            + [(1.0, k / 5.0) for k in range(1, 6)]
            + [(1.0 - k / 9.0, 1.0) for k in range(1, 10)]
            + [(0.0, 1.0 - k / 5.0) for k in range(1, 5)]
        )
        g_box = [
            [hl_pt(u, v, y_off=-0.004) for (u, v) in perim],
            [hl_pt(u, v, y_off=-0.070) for (u, v) in perim],
        ]
        objs.append(create_mesh_object(f"Headlight_HousingWalls_{tag}", build_grid_bmesh(g_box, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        seal_pts = [hl_pt(u, v, y_off=-0.002) for (u, v) in perim]
        objs.append(make_tube_along_points(f"Headlight_Seal_{tag}", seal_pts, radius=0.0036, segments=6,
                                           samples=len(seal_pts), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # 3. ФИРМЕННЫЙ ВЕРТИКАЛЬНЫЙ РАЗДЕЛИТЕЛЬНЫЙ ШОВ 2-СЕКЦИОННОЙ ФАРЫ PRE-2000 AUDI A3 8L!
        div_pts = [hl_pt(0.722, iz / 7.0, y_off=0.001) for iz in range(8)]
        objs.append(make_tube_along_points(f"Headlight_2Piece_Seam_{tag}", div_pts, radius=0.0032, segments=8,
                                           samples=8, mat_name="rubber_black", col=col, parent=parent))
        g_div_wall = [
            [hl_pt(0.722, iz / 7.0, y_off=-0.003) for iz in range(8)],
            [hl_pt(0.722, iz / 7.0, y_off=-0.066) for iz in range(8)],
        ]
        objs.append(create_mesh_object(f"Headlight_2Piece_Wall_{tag}", build_grid_bmesh(g_div_wall),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        # 4. Внутренние оптические камеры: ближний H7, дальний H1 и ОТДЕЛЬНЫЙ ЯНТАРНЫЙ ПОВОРОТНИК В УГЛУ!
        modules = [
            (0.51, 0.50, 0.050, 0.044, "LowBeam_H7",  "chrome"),
            (0.19, 0.50, 0.046, 0.042, "HighBeam_H1", "chrome"),
            (0.86, 0.50, 0.036, 0.040, "CornerTurn",  "amber_bulb"),
        ]
        for (um, vm, rad, dep, mtag, mat_core) in modules:
            p_front = hl_pt(um, vm, y_off=-0.008)
            p_c = p_front + Vector((0.0, -dep * 0.50, 0.0))
            yaw_m = -side * (0.08 + 0.24 * um)
            objs.append(make_hollow_cylinder(f"HL_{mtag}_Bowl_{tag}", r_outer=rad, r_inner=rad * 0.78,
                                             depth=dep, segments=30, axis="Y", location=p_c,
                                             rotation=(0.0, 0.0, yaw_m), mat_name="headlight_reflector_bright",
                                             col=col, parent=parent))
            objs.append(make_cylinder(f"HL_{mtag}_Back_{tag}", radius=rad * 0.80, depth=0.008,
                                      segments=24, axis="Y",
                                      location=p_c + Vector((0.0, -dep * 0.45, 0.0)),
                                      rotation=(0.0, 0.0, yaw_m), mat_name="headlight_reflector_bright",
                                      col=col, parent=parent))
            objs.append(make_hollow_cylinder(f"HL_{mtag}_ChromeTrim_{tag}", r_outer=rad + 0.003, r_inner=rad - 0.003,
                                             depth=0.006, segments=30, axis="Y",
                                             location=p_front - Vector((0.0, 0.004, 0.0)),
                                             rotation=(0.0, 0.0, yaw_m), mat_name="chrome",
                                             col=col, parent=parent))
            if mtag == "CornerTurn":
                # Яркая янтарная лампа внутри прозрачного углового поворотника (1-в-1 с фото 02!)
                objs.append(make_cylinder(f"HL_CornerAmberBulb_{tag}", radius=rad * 0.56, depth=0.026,
                                          segments=20, axis="Y",
                                          location=p_c + Vector((0.0, 0.006, 0.0)),
                                          rotation=(0.0, 0.0, yaw_m), mat_name="amber_bulb",
                                          col=col, parent=parent))
            else:
                objs.append(make_cylinder(f"HL_{mtag}_BulbCap_{tag}", radius=0.012, depth=0.032,
                                          segments=18, axis="Y",
                                          location=p_c + Vector((0.0, 0.005, 0.0)),
                                          rotation=(0.0, 0.0, yaw_m), mat_name="machined_steel",
                                          col=col, parent=parent))
                objs.append(make_cylinder(f"HL_{mtag}_BulbTip_{tag}", radius=0.008, depth=0.010,
                                          segments=16, axis="Y",
                                          location=p_c + Vector((0.0, 0.019, 0.0)),
                                          rotation=(0.0, 0.0, yaw_m), mat_name="chrome",
                                          col=col, parent=parent))
    return objs


def _build_taillights_a3_8l(col, parent):
    """
    Культовые округлые клиновидные задние фонари Audi A3 (8L, 1999) — 1-в-1 с фото 01:
    - нижний край на Z=0.544 вдоль бампера, верхний купол следует за BS.eval_tl_top_z(u),
      боковой стык с крылом по BS.eval_tl_side_cut_y(z), внутренний стык с 5-й дверью по eval_tailgate_width_x!
    - 3 аутентичные горизонтальные световые зоны:
      * Верхний округлый купол (v=0.535..0.992): насыщенный рубиново-красный габарит/стоп;
      * Средне-нижняя полоса (v=0.285..0.528): светлая дымчато-прозрачная полоса ЗХ и поворотника
        с горизонтальным призматическим рифлением, видимой янтарной лампой снаружи и белым ЗХ внутри!;
      * Нижняя полоса (v=0.008..0.278): рубиново-красный стоп/ПТФ + призматический катафот!
    """
    objs = []
    z_bot = 0.544

    for side, tag in [(-1, "L"), (1, "R")]:
        def tl_pt(u, v, depth_off=0.0):
            z_top_u = BS.eval_tl_top_z(u)
            z = z_bot + (z_top_u - z_bot) * v
            y_side_cut = BS.eval_tl_side_cut_y(z)
            x_in = BS.eval_tailgate_width_x(z) + 0.004
            x_side = BS.eval_body_side_x(y_side_cut, min(z, BS.eval_z_belt(y_side_cut)), include_wheel_flare=False)
            x_corner = max(x_in + 0.04, x_side - 0.046)
            if u <= 0.65:
                t = u / 0.65
                x_mag = x_in + (x_corner - x_in) * t
                y = BS.eval_rear_face_y(x_mag, z)
                n_out = Vector((side * 0.25 * (t ** 1.5), -1.0, 0.0)).normalized()
            else:
                t = (u - 0.65) / 0.35
                ang = t * math.pi * 0.5
                y_c = BS.eval_rear_face_y(x_corner, z)
                x_mag = x_corner + (x_side - x_corner) * math.sin(ang)
                y = y_c + (y_side_cut - y_c) * (1.0 - math.cos(ang))
                n_out = Vector((side * math.sin(ang), -math.cos(ang), 0.0)).normalized()
            return Vector((side * x_mag, y, z)) + n_out * depth_off

        # 1. Глубокий замкнутый тёмный корпус фонаря
        nu_h, nv_h = 16, 14
        g_hsg = [[tl_pt(iu / (nu_h - 1), iv / (nv_h - 1), depth_off=-0.050) for iu in range(nu_h)] for iv in range(nv_h)]
        if side > 0:
            g_hsg = [list(reversed(r)) for r in g_hsg]
        objs.append(create_mesh_object(f"Taillight_HousingBack_{tag}", build_grid_bmesh(g_hsg),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

        tl_perim = (
            [(k / 13.0, 0.0) for k in range(14)]
            + [(1.0, k / 9.0) for k in range(1, 10)]
            + [(1.0 - k / 13.0, 1.0) for k in range(1, 14)]
            + [(0.0, 1.0 - k / 9.0) for k in range(1, 9)]
        )
        g_tl_walls = [
            [tl_pt(u, v, depth_off=-0.006) for (u, v) in tl_perim],
            [tl_pt(u, v, depth_off=-0.050) for (u, v) in tl_perim],
        ]
        objs.append(create_mesh_object(f"Taillight_HousingWalls_{tag}",
                                       build_grid_bmesh(g_tl_walls, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        seal_p = [tl_pt(u, v, depth_off=-0.004) for (u, v) in tl_perim]
        objs.append(make_tube_along_points(f"Taillight_Seal_{tag}", seal_p, radius=0.0032, segments=6,
                                           samples=len(seal_p), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # 2. Три горизонтальные световые секции Audi A3 8L (1-в-1 с фото 01!)
        sections = [
            ("TopRuby",    0.535, 0.992, "taillight_red",    "taillight_reflector_red"),
            ("MidClear",   0.285, 0.528, "taillight_smoked", "alloy_silver"),
            ("BotRuby",    0.008, 0.278, "taillight_red",    "taillight_reflector_red"),
        ]
        for s_tag, v0, v1, lens_mat, refl_mat in sections:
            g_l = [[tl_pt(iu / 15.0, v0 + (v1 - v0) * iv / 6.0, depth_off=0.0015) for iu in range(16)] for iv in range(7)]
            g_r = [[tl_pt(0.03 + 0.92 * iu / 11.0, v0 + 0.015 + (v1 - v0 - 0.03) * iv / 4.0, depth_off=-0.024)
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
            assign_planar_uv(lo.data, axis="Y")
            assign_planar_uv(ro.data, axis="Y")
            objs.append(lo)
            objs.append(ro)

        # Горизонтальные тёмные перегородки между камерами (читаются чёткими полосами сквозь стекло!)
        for idiv, v_div in enumerate([0.282, 0.532]):
            g_dv = [
                [tl_pt(iu / 14.0, v_div, depth_off=-0.044) for iu in range(15)],
                [tl_pt(iu / 14.0, v_div, depth_off=-0.001) for iu in range(15)],
            ]
            if side > 0:
                g_dv = [list(reversed(r)) for r in g_dv]
            objs.append(create_mesh_object(f"Taillight_ChamberDivider_{idiv+1}_{tag}",
                                           build_grid_bmesh(g_dv), mat_name="trim_black_matte",
                                           col=col, parent=parent, smooth=False))

        # Внутренние круглые параболические отражатели и лампы
        bulbs = [
            (0.42, 0.76, 0.034, "StopTail",  "taillight_reflector_red"),
            (0.62, 0.40, 0.025, "TurnAmber", "amber_bulb"),
            (0.24, 0.40, 0.025, "Reverse",   "taillight_clear"),
            (0.42, 0.14, 0.028, "RearFog",   "taillight_reflector_red"),
        ]
        for (ub, vb, rb, btag, bmat) in bulbs:
            pb = tl_pt(ub, vb, depth_off=-0.024)
            objs.append(make_hollow_cylinder(f"TL_{btag}_Cup_{tag}", r_outer=rb, r_inner=rb * 0.72,
                                             depth=0.020, segments=20, axis="Y", location=pb,
                                             mat_name="mirror_chrome", col=col, parent=parent))
            objs.append(make_cylinder(f"TL_{btag}_Bulb_{tag}", radius=rb * 0.46, depth=0.016,
                                      segments=14, axis="Y", location=pb + Vector((0.0, -0.005, 0.0)),
                                      mat_name=bmat, col=col, parent=parent))
    return objs


def _build_cowl_wipers_windshield_seal(col, parent):
    """Открытый проём лобового стекла (БЕЗ стекла — прямой обзор салона!), уплотнитель, жабо и 2 дворника."""
    objs = []

    ws_pts = []
    for k in range(11):
        x = -0.74 + 1.48 * k / 10.0
        y = 0.770 + 0.024 * (1.0 - (x / 0.74) ** 2)
        z = BS.eval_hood_z(x, y) - 0.006
        ws_pts.append(Vector((x, y, z)))
    for k in range(1, 9):
        t = k / 8.0
        y = 0.770 * (1.0 - t) + 0.102 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((xr - 0.036, y, zr - 0.010)))
    for k in range(1, 11):
        x = 0.572 - 1.144 * k / 10.0
        ws_pts.append(Vector((x, 0.102, BS.eval_roof_z(x, 0.102) - 0.008)))
    for k in range(1, 8):
        t = k / 8.0
        y = 0.102 * (1.0 - t) + 0.770 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((-(xr - 0.036), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_pts, radius=0.007, segments=8,
                                       samples=len(ws_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    g_cowl = []
    for y_c, dz_c in [(0.742, -0.014), (0.788, -0.012), (0.838, -0.020)]:
        row = []
        for ix in range(16):
            x = -0.72 + 1.44 * ix / 15.0
            row.append(Vector((x, y_c, BS.eval_hood_z(x, y_c) + dz_c)))
        g_cowl.append(row)
    objs.append(create_mesh_object("Cowl_Plenum_Grille", build_grid_bmesh(g_cowl, flange_depth=0.016, flange_dir=(0, 0, -1)),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    for w_tag, x_sp, x_end, y_end in [("L", -0.06, -0.62, 0.758), ("R", 0.56, 0.04, 0.772)]:
        z_sp = BS.eval_hood_z(x_sp, 0.782) - 0.004
        objs.append(make_cylinder(f"Wiper_Spindle_{w_tag}", radius=0.010, depth=0.026, segments=12,
                                  axis="Z", location=(x_sp, 0.782, z_sp),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        z_end = BS.eval_hood_z(x_end, y_end) + 0.004
        objs.append(make_tube_along_points(
            f"Wiper_Arm_{w_tag}",
            [(x_sp, 0.782, z_sp + 0.012), (0.5 * (x_sp + x_end), 0.772, 0.5 * (z_sp + z_end) + 0.016),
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
    Двухсторонний крышный световой короб 'Driving School' на крыше Audi A3 8L (без рейлингов!)
    строго между люком (Y=-0.38) и задней штыревой антенной Audi A3 (Y=-1.485, фото 01!).
    """
    objs = []
    y_c = -0.820
    hw = 0.485
    z_roof_mid = BS.eval_roof_z(0.0, y_c)
    z_base = z_roof_mid + 0.011
    h_box = 0.144
    z_top = z_base + h_box

    for x_f, ftag in [(-0.39, "L"), (0.0, "C"), (0.39, "R")]:
        z_rf = BS.eval_roof_z(x_f, y_c)
        h_leg = max(0.016, (z_base + 0.006) - (z_rf - 0.004))
        objs.append(make_box(f"RoofSign_RubberPad_{ftag}", size=(0.108, 0.160, 0.012),
                             location=(x_f, y_c, z_rf + 0.002), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"RoofSign_FootBracket_{ftag}", size=(0.070, 0.116, h_leg),
                             location=(x_f, y_c, z_rf + h_leg * 0.5), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    objs.append(make_box("RoofSign_BasePlinth", size=(hw * 2.0 + 0.012, 0.144, 0.022),
                         location=(0.0, y_c, z_base + 0.004), bevel=0.005,
                         mat_name="roof_sign_frame_blue", col=col, parent=parent))

    prof_yz = [
        (y_c + 0.066, z_base + 0.012),
        (y_c + 0.054, z_top  - 0.016),
        (y_c + 0.035, z_top),
        (y_c - 0.035, z_top),
        (y_c - 0.054, z_top  - 0.016),
        (y_c - 0.066, z_base + 0.012),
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
        [Vector(( hw_p, y_c + 0.067, z_p0)), Vector((-hw_p, y_c + 0.067, z_p0))],
        [Vector(( hw_p, y_c + 0.056, z_p1)), Vector((-hw_p, y_c + 0.056, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Front", g_pf, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    g_pr = [
        [Vector((-hw_p, y_c - 0.067, z_p0)), Vector(( hw_p, y_c - 0.067, z_p0))],
        [Vector((-hw_p, y_c - 0.056, z_p1)), Vector(( hw_p, y_c - 0.056, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Rear", g_pr, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    # Короткая задняя наклонная радиоантенна Audi A3 8L на крыше (Y=-1.485 — 1-в-1 с фото 01!)
    y_ant = -1.485
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.036, 0.060, 0.022),
                         location=(0.0, y_ant, z_ant + 0.008), bevel=0.007,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Roof_Antenna_Mast",
        [(0.0, y_ant - 0.008, z_ant + 0.016), (0.0, y_ant - 0.145, z_ant + 0.225)],
        radius=0.0032, segments=8, samples=8, mat_name="rubber_black", col=col, parent=parent
    ))
    return objs


def build_exterior_details(root_parent):
    """Собирает всю оптику Audi A3 8L, трапециевидную решётку с 4 кольцами, передний номер, жабо и короб."""
    col = get_or_create_collection("03_Exterior_Details_Optics")
    _build_front_grille_and_plate_a3(col, root_parent)
    _build_headlights_a3_2piece(col, root_parent)
    _build_taillights_a3_8l(col, root_parent)
    _build_cowl_wipers_windshield_seal(col, root_parent)
    _build_roof_driving_school_sign_and_antenna(col, root_parent)
