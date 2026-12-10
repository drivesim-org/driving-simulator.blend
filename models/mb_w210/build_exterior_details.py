# -*- coding: utf-8 -*-
"""
Культовая оптика и детали экстерьера Mercedes-Benz E-Class W210 (1999 Facelift / Mopf) · E 270 CDI:
- Гладкая белая передняя маска Polarweiß с двойными эллиптическими вырезами и радиально-эллиптической
  подгонкой пограничных вершин строго под уплотнители всех 4 овальных фар (0 щелей, 0 ступенек!);
- ЛЕГЕНДАРНЫЕ 4 ОВАЛЬНЫЕ ХРУСТАЛЬНЫЕ ФАРЫ W210 MOPF 1999 (наклонены назад по покатому носу!):
  2 крупные наружные овальные фары ближнего света Xenon + верхний поворотник
  + 2 меньшие внутренние овальные фары дальнего света H7 + габарит W5W;
- Пониженная наклонная хромированная решётка радиатора Mopf 1999 с центральной вертикальной
  хромированной планкой и 5 горизонтальными хромированными планками (фото 04!);
- Передний госномер 'S E2 199' (Штутгарт, TÜV 01) в объёмной рамке DriveSim.org;
- Наружные секции широких трапециевидных двухцветных задних фонарей W210 Mopf 1999
  (рубиновый верх и низ + средняя белая/дымчатая хрустальная полоса, встык с секциями на багажнике!);
- Открытые проёмы лобового и заднего стёкол (ПОЛНОСТЬЮ БЕЗ СТЁКОЛ!), жабо,
  ФИРМЕННЫЙ ОДИН ЦЕНТРАЛЬНЫЙ ПАНТОГРАФНЫЙ МОНОДВОРНИК MERCEDES-BENZ (Einarmwischer!),
  задняя антенна и световой короб 'Driving School' на крыше!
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


def _eval_front_mask_orient(x, z):
    """Возвращает позицию (x, y, z) и углы Эйлера (pitch, 0, yaw) нормали к передней маске W210 Mopf."""
    y = BS.eval_front_face_y(x, z)
    dy_dx = (BS.eval_front_face_y(x + 0.025, z) - BS.eval_front_face_y(x - 0.025, z)) / 0.05
    dy_dz = (BS.eval_front_face_y(x, z + 0.025) - BS.eval_front_face_y(x, z - 0.025)) / 0.05
    yaw = math.atan(dy_dx)
    pitch = -math.atan(dy_dz)
    return Vector((x, y, z)), (pitch, 0.0, yaw)


def _build_front_mask_grille_and_plate_w210(col, parent):
    """
    Передняя маска W210 Mopf вокруг 4 овальных фар + пониженная наклонная хромированная решётка
    с 1 вертикальной и 5 горизонтальными хромированными планками + передний номер S E2 199!
    """
    objs = []
    z_bot = 0.512
    z_g0, z_g1 = 0.520, 0.674

    def grille_half_w(z):
        t = max(0.0, min(1.0, (z - z_g0) / max(0.01, z_g1 - z_g0)))
        return 0.312 * (1.0 - t) + 0.346 * t

    # 1. Белая передняя маска Polarweiß вокруг наружной и внутренней овальных фар (левая/правая)
    for side, tag in [(-1, "L"), (1, "R")]:
        nx_m, nz_m = 60, 28
        bm = bmesh.new()
        verts = [[None] * nx_m for _ in range(nz_m)]
        x_start = 0.305
        x_end = 0.780
        for iz in range(nz_m):
            tz = iz / (nz_m - 1)
            for ix in range(nx_m):
                tx = ix / (nx_m - 1)
                ax = x_start + (x_end - x_start) * tx
                y_est = min(BS.eval_hood_front_y(ax), 2.185)
                z_hi = BS.eval_hood_z(ax, y_est) + 0.002
                if ax < 0.355:
                    z_hi = min(z_hi, z_g1 + 0.004)
                if ax > 0.680:
                    k_f = (ax - 0.680) / (x_end - 0.680)
                    z_hi = z_hi * (1.0 - k_f) + BS.eval_z_belt(2.025) * k_f
                # Плавный естественный верх маски строго вровень с капотом и крылом (0 ступенек над наружной фарой!)
                if abs(ax - S.HL_OUT_X) < S.HL_OUT_RX + 0.02:
                    z_hi = max(z_hi, S.HL_OUT_Z + S.HL_OUT_RZ + 0.006)
                if abs(ax - S.HL_IN_X) < S.HL_IN_RX + 0.02:
                    z_hi = max(z_hi, S.HL_IN_Z + S.HL_IN_RZ + 0.006)
                z = z_bot + (z_hi - z_bot) * tz
                y = BS.eval_front_face_y(ax, z)
                # Плавный четверть-круговой поворот вокруг угла носа строго в передний срез крыла (0 выступов и щелей!)
                if ax > 0.715:
                    k_w = (ax - 0.715) / (x_end - 0.715)
                    ang_w = k_w * math.pi * 0.5
                    y_c = BS.eval_front_face_y(0.715, z)
                    y_wing = 2.105 - 0.080 * (tz ** 1.05)
                    ax_w = BS.eval_body_side_x(y_wing, z, include_wheel_flare=False) - 0.001
                    ax_eff = 0.715 + (ax_w - 0.715) * math.sin(ang_w)
                    y = y_c + (y_wing - y_c) * (1.0 - math.cos(ang_w))
                else:
                    ax_eff = ax
                verts[iz][ix] = bm.verts.new(Vector((side * ax_eff, y, z)))

        # Вырезаем грани внутри решётки и внутри двух эллипсов овальных фар
        skip_face = [[False] * (nx_m - 1) for _ in range(nz_m - 1)]
        for iz in range(nz_m - 1):
            for ix in range(nx_m - 1):
                v00, v01 = verts[iz][ix], verts[iz][ix + 1]
                v11, v10 = verts[iz + 1][ix + 1], verts[iz + 1][ix]
                cx = 0.25 * (abs(v00.co.x) + abs(v01.co.x) + abs(v11.co.x) + abs(v10.co.x))
                cz = 0.25 * (v00.co.z + v01.co.z + v11.co.z + v10.co.z)
                x_gr_z = grille_half_w(cz) - 0.004
                e_out = math.hypot((cx - S.HL_OUT_X) / S.HL_OUT_RX, (cz - S.HL_OUT_Z) / S.HL_OUT_RZ)
                e_in  = math.hypot((cx - S.HL_IN_X)  / S.HL_IN_RX,  (cz - S.HL_IN_Z)  / S.HL_IN_RZ)
                if (cx < x_gr_z and cz > z_g0 - 0.002) or e_out < 0.96 or e_in < 0.96:
                    skip_face[iz][ix] = True

        # Радиально-эллиптическое выравнивание пограничных вершин строго под резиновый уплотнитель каждой овальной фары!
        for iz in range(nz_m):
            for ix in range(nx_m):
                v = verts[iz][ix]
                ax = abs(v.co.x)
                for (cx_l, cz_l, rx_l, rz_l) in [
                    (S.HL_OUT_X, S.HL_OUT_Z, S.HL_OUT_RX, S.HL_OUT_RZ),
                    (S.HL_IN_X,  S.HL_IN_Z,  S.HL_IN_RX,  S.HL_IN_RZ),
                ]:
                    dx = (ax - cx_l) / rx_l
                    dz = (v.co.z - cz_l) / rz_l
                    e_dist = math.hypot(dx, dz)
                    if 0.12 < e_dist < 0.995:
                        sc = 1.015 / e_dist
                        ax_n = cx_l + dx * sc * rx_l
                        zn = cz_l + dz * sc * rz_l
                        v.co.x = side * ax_n
                        v.co.z = zn
                        v.co.y = BS.eval_front_face_y(ax_n, zn)

        for iz in range(nz_m - 1):
            for ix in range(nx_m - 1):
                if skip_face[iz][ix]:
                    continue
                v00, v01 = verts[iz][ix], verts[iz][ix + 1]
                v11, v10 = verts[iz + 1][ix + 1], verts[iz + 1][ix]
                if side > 0:
                    bm.faces.new((v00, v01, v11, v10))
                else:
                    bm.faces.new((v01, v00, v10, v11))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        objs.append(create_mesh_object(f"Front_Fascia_Mask_W210_{tag}", bm,
                                       mat_name="paint_polar_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

    # 2. ПОНИЖЕННАЯ НАКЛОННАЯ ХРОМИРОВАННАЯ РЕШЁТКА РАДИАТОРА W210 MOPF 1999 (1-в-1 с фото 04!)
    # Чёрная ячеистая подложка в глубине
    g_back = []
    for iz in range(6):
        z = z_g0 + (z_g1 - z_g0) * iz / 5.0
        hw = grille_half_w(z) + 0.004
        g_back.append([Vector((-hw + 2.0 * hw * ix / 17.0,
                               BS.eval_front_face_y(-hw + 2.0 * hw * ix / 17.0, z) - 0.036, z))
                       for ix in range(18)])
    objs.append(create_mesh_object("Grille_Inner_Backing_W210", build_grid_bmesh(g_back),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Массивная полированная ХРОМИРОВАННАЯ наружная трапециевидная рамка решётки Mercedes Mopf 1999!
    r_c = 0.022
    hw_b, hw_t = grille_half_w(z_g0), grille_half_w(z_g1)
    frame_pts = []
    for k in range(13):
        x = -(hw_t - r_c) + 2.0 * (hw_t - r_c) * k / 12.0
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z_g1) + 0.004, z_g1)))
    for k in range(1, 5):
        a = math.pi * 0.5 - math.pi * 0.5 * k / 4.0
        x = (hw_t - r_c) + r_c * math.cos(a)
        z = (z_g1 - r_c) + r_c * math.sin(a)
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.004, z)))
    for k in range(1, 7):
        t = k / 6.0
        z = (z_g1 - r_c) * (1.0 - t) + (z_g0 + r_c) * t
        x = hw_t * (1.0 - t) + hw_b * t
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.004, z)))
    for k in range(1, 5):
        a = -math.pi * 0.5 * k / 4.0
        x = (hw_b - r_c) + r_c * math.cos(a)
        z = (z_g0 + r_c) + r_c * math.sin(a)
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.004, z)))
    for k in range(1, 13):
        x = (hw_b - r_c) - 2.0 * (hw_b - r_c) * k / 12.0
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z_g0) + 0.004, z_g0)))
    for k in range(1, 5):
        a = -math.pi * 0.5 - math.pi * 0.5 * k / 4.0
        x = -(hw_b - r_c) + r_c * math.cos(a)
        z = (z_g0 + r_c) + r_c * math.sin(a)
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.004, z)))
    for k in range(1, 7):
        t = k / 6.0
        z = (z_g0 + r_c) * (1.0 - t) + (z_g1 - r_c) * t
        x = -hw_b * (1.0 - t) + (-hw_t) * t
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.004, z)))
    for k in range(1, 4):
        a = math.pi - math.pi * 0.5 * k / 4.0
        x = -(hw_t - r_c) + r_c * math.cos(a)
        z = (z_g1 - r_c) + r_c * math.sin(a)
        frame_pts.append(Vector((x, BS.eval_front_face_y(x, z) + 0.004, z)))

    objs.append(make_tube_along_points("Grille_Chrome_OuterFrame_W210", frame_pts, radius=0.0115,
                                       segments=12, samples=len(frame_pts), closed=True,
                                       mat_name="chrome", col=col, parent=parent))

    # Внутренняя чёрная коробчатая окантовка решётки (герметизирует тыл рамки!)
    inner_pts = [Vector((p.x * 0.96, p.y - 0.022, p.z)) for p in frame_pts]
    objs.append(make_tube_along_points("Grille_Inner_BlackShroud_W210", inner_pts, radius=0.012,
                                       segments=8, samples=len(inner_pts), closed=True,
                                       mat_name="trim_black_matte", col=col, parent=parent))

    # ЦЕНТРАЛЬНАЯ ВЕРТИКАЛЬНАЯ ХРОМИРОВАННАЯ ПЛАНКА MERCEDES-BENZ!
    v_bar_pts = [
        Vector((0.0, BS.eval_front_face_y(0.0, z_g0 + (z_g1 - z_g0) * k / 7.0) + 0.004,
                z_g0 + (z_g1 - z_g0) * k / 7.0))
        for k in range(8)
    ]
    objs.append(make_tube_along_points("Grille_CenterVertical_ChromeBar", v_bar_pts, radius=0.0062,
                                       segments=10, samples=12, mat_name="chrome", col=col, parent=parent))
    # Тёмная глубина центральной стойки (соединяет хром с подложкой — 0 floating!)
    g_vc = []
    for dx_v, dy_v in [(-0.005, -0.036), (-0.005, 0.001), (0.005, 0.001), (0.005, -0.036)]:
        g_vc.append([Vector((dx_v, p.y + dy_v, p.z)) for p in v_bar_pts])
    objs.append(create_mesh_object("Grille_CenterVertical_Core", build_grid_bmesh(g_vc, closed_u=True),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # ПЯТЬ ГОРИЗОНТАЛЬНЫХ ХРОМИРОВАННЫХ ПЛАНОК MOPF 1999 AVANTGARDE (фото 04!)
    for idx in range(5):
        frac = (idx + 1) / 6.0
        z_slat = z_g0 + (z_g1 - z_g0) * frac
        hw = grille_half_w(z_slat) - 0.004
        # Чёрная несущая ламель вглубь до подложки
        g_bs = []
        for dz, dy in [(-0.0045, -0.035), (-0.0045, -0.002), (0.0045, -0.002), (0.0045, -0.035)]:
            g_bs.append([Vector((-hw + 2.0 * hw * ix / 13.0,
                                 BS.eval_front_face_y(-hw + 2.0 * hw * ix / 13.0, z_slat) + dy,
                                 z_slat + dz)) for ix in range(14)])
        objs.append(create_mesh_object(f"Grille_Slat_Black_{idx+1}", build_grid_bmesh(g_bs, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        # Яркая передняя хромированная планка!
        slat_pts = [Vector((-hw + 2.0 * hw * ix / 13.0,
                            BS.eval_front_face_y(-hw + 2.0 * hw * ix / 13.0, z_slat) + 0.003,
                            z_slat)) for ix in range(14)]
        objs.append(make_tube_along_points(f"Grille_Slat_Chrome_{idx+1}", slat_pts, radius=0.0042,
                                           segments=8, samples=16, mat_name="chrome", col=col, parent=parent))

    # 3. Передний госномер 'S E2 199' (Штутгарт, TÜV 01) в объёмной рамке DriveSim.org
    z_fp = 0.428
    y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.015
    dy_fp = BS.eval_front_face_y(0.0, z_fp + 0.05) - BS.eval_front_face_y(0.0, z_fp - 0.05)
    tilt_fp = -math.atan2(dy_fp, 0.10)
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, z_fp),
                         rotation=(tilt_fp, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_box("Front_License_Plate_Backing", size=(0.532, 0.026, 0.132),
                         location=(0.0, -0.015, -0.005), bevel=0.002,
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
    g_fh = [
        [Vector(( 0.255, 0.0068, -0.0725)), Vector((-0.255, 0.0068, -0.0725))],
        [Vector(( 0.255, 0.0068, -0.0555)), Vector((-0.255, 0.0068, -0.0555))],
    ]
    objs.append(make_conformal_decal("Front_PlateHolder_Text", g_fh, [0.0, 1.0], [0.0, 1.0],
                                     "plate_holder_drivesim", col=col, parent=fpl_piv, flip_normal=False))
    fp_obj = make_box("Front_License_Plate", size=(0.520, 0.004, 0.112),
                      location=(0.0, 0.0025, 0.0), bevel=0.001,
                      mat_name="license_plate", col=col, parent=fpl_piv)
    assign_planar_uv(fp_obj.data, axis="Y", flip_x=True, flip_y=False)
    objs.append(fp_obj)
    for x_sc, stag in [(-0.205, "L"), (0.205, "R")]:
        objs.append(make_cylinder(f"Front_License_Plate_Bolt_{stag}", radius=0.0032, depth=0.003,
                                  segments=12, axis="Y", location=(x_sc, 0.0052, 0.0),
                                  mat_name="chrome", col=col, parent=fpl_piv))

    return objs


def _make_oval_hollow_tube(name, rx_out, rz_out, rx_in, rz_in, y_front, y_back, mat_name, col, parent, n_ang=40):
    """Полый эллиптический цилиндр вдоль оси Y (корпус, уплотнитель или хромовый ободок овальной фары W210)."""
    g = []
    for (rx, rz, yy) in [(rx_out, rz_out, y_back), (rx_out, rz_out, y_front),
                         (rx_in,  rz_in,  y_front), (rx_in,  rz_in,  y_back)]:
        g.append([Vector((rx * math.cos(2 * math.pi * k / n_ang), yy,
                          rz * math.sin(2 * math.pi * k / n_ang))) for k in range(n_ang)])
    return create_mesh_object(name, build_grid_bmesh(g, closed_u=True, closed_v=True),
                              mat_name=mat_name, col=col, parent=parent, smooth=True, edge_split_deg=42.0)


def _make_oval_back_cap(name, rx, rz, y_pos, mat_name, col, parent, n_ang=40):
    """Глухая задняя стенка овального корпуса фары."""
    bm = bmesh.new()
    cv = bm.verts.new(Vector((0.0, y_pos, 0.0)))
    ring = [bm.verts.new(Vector((rx * math.cos(2 * math.pi * k / n_ang), y_pos,
                                 rz * math.sin(2 * math.pi * k / n_ang)))) for k in range(n_ang)]
    for k in range(n_ang):
        bm.faces.new((cv, ring[k], ring[(k + 1) % n_ang]))
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent, smooth=False)


def _make_oval_parabolic_reflector(name, rx, rz, depth, mat_name, col, parent, y_front=-0.004, n_rad=10, n_ang=40):
    """Глубокий параболический эллиптический хрустальный отражатель фары W210."""
    g = []
    for ir in range(n_rad):
        frac = 0.12 + 0.88 * ir / (n_rad - 1)
        yy = (y_front - depth) + depth * (frac ** 1.85)
        g.append([Vector((rx * frac * math.cos(2 * math.pi * k / n_ang), yy,
                          rz * frac * math.sin(2 * math.pi * k / n_ang))) for k in range(n_ang)])
    bm = build_grid_bmesh(g, closed_v=True)
    cv = bm.verts.new(Vector((0.0, y_front - depth, 0.0)))
    iv0 = bm.verts[:n_ang]
    for k in range(n_ang):
        try:
            bm.faces.new((cv, iv0[k], iv0[(k + 1) % n_ang]))
        except ValueError:
            pass
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent, smooth=True)


def _make_oval_domed_lens(name, rx, rz, dome_h, mat_name, col, parent, y_off=0.001, n_rad=9, n_ang=40):
    """Выпуклое овальное прозрачное хрустальное стекло фары W210 (ось +Y наружу)."""
    g = []
    for ir in range(n_rad):
        frac = 0.04 + 0.96 * ir / (n_rad - 1)
        yy = y_off + dome_h * math.sqrt(max(0.0, 1.0 - frac * frac))
        g.append([Vector((rx * frac * math.cos(2 * math.pi * k / n_ang), yy,
                          rz * frac * math.sin(2 * math.pi * k / n_ang))) for k in range(n_ang)])
    bm = build_grid_bmesh(g, closed_v=True)
    cv = bm.verts.new(Vector((0.0, y_off + dome_h, 0.0)))
    iv0 = bm.verts[:n_ang]
    for k in range(n_ang):
        try:
            bm.faces.new((cv, iv0[(k + 1) % n_ang], iv0[k]))
        except ValueError:
            pass
    o = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent, smooth=True)
    add_subsurf(o, 1, 1)
    return o


def _build_quad_oval_headlights_w210(col, parent):
    """
    ЛЕГЕНДАРНЫЕ 4 ОВАЛЬНЫЕ ХРУСТАЛЬНЫЕ ФАРЫ MERCEDES-BENZ W210 MOPF 1999 (1-в-1 с фото 02, 04!):
    1. ДВЕ КРУПНЫЕ НАРУЖНЫЕ ОВАЛЬНЫЕ ФАРЫ (ближний свет Xenon с линзой + верхний поворотник с янтарной лампой);
    2. ДВЕ МЕНЬШИЕ ВНУТРЕННИЕ ОВАЛЬНЫЕ ФАРЫ (дальний свет H7 с гранёным отражателем + нижний габарит W5W).
    Локальные полуоси (rx_loc, rz_loc) компенсируют наклон передней маски Mopf (1/cos), благодаря чему
    проекция каждой овальной фары с точностью до миллиметра совпадает с эллиптическим вырезом маски!
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        # === A. КРУПНАЯ НАРУЖНАЯ ОВАЛЬНАЯ ФАРА (Xenon + Поворотник) ===
        pos_o, rot_o = _eval_front_mask_orient(side * S.HL_OUT_X, S.HL_OUT_Z)
        pitch_o, _, yaw_o = rot_o
        # Компенсация наклона для точной герметичной посадки в эллиптический вырез маски!
        rx_o = S.HL_OUT_RX / max(0.72, math.cos(yaw_o))
        rz_o = S.HL_OUT_RZ / max(0.72, math.cos(pitch_o))

        hl_o = make_empty(f"Headlight_OvalOuter_Pivot_{tag}", location=pos_o + Vector((0.0, 0.003, 0.0)),
                          rotation=rot_o, col=col, parent=parent, size=0.02)
        objs.append(_make_oval_hollow_tube(f"Headlight_Outer_HousingWall_{tag}",
                                           rx_o + 0.005, rz_o + 0.005, rx_o - 0.002, rz_o - 0.002,
                                           y_front=-0.002, y_back=-0.108, mat_name="trim_black_matte",
                                           col=col, parent=hl_o))
        objs.append(_make_oval_back_cap(f"Headlight_Outer_HousingBack_{tag}",
                                        rx_o + 0.004, rz_o + 0.004, y_pos=-0.106,
                                        mat_name="trim_black_matte", col=col, parent=hl_o))
        # Чёрный резиновый овальный уплотнитель — полностью накрывает шов с белой маской/капотом/крылом!
        objs.append(_make_oval_hollow_tube(f"Headlight_Outer_RubberSeal_{tag}",
                                           rx_o + 0.007, rz_o + 0.007, rx_o - 0.002, rz_o - 0.002,
                                           y_front=0.003, y_back=-0.010, mat_name="rubber_black",
                                           col=col, parent=hl_o))
        # Внутренний хрустальный хромированный овальный ободок + глубокий параболический отражатель!
        objs.append(_make_oval_hollow_tube(f"Headlight_Outer_ChromeRing_{tag}",
                                           rx_o - 0.001, rz_o - 0.001, rx_o - 0.011, rz_o - 0.011,
                                           y_front=0.000, y_back=-0.022, mat_name="headlight_crystal_chrome",
                                           col=col, parent=hl_o))
        objs.append(_make_oval_parabolic_reflector(f"Headlight_Outer_Reflector_{tag}",
                                                   rx_o - 0.003, rz_o - 0.003, depth=0.068,
                                                   mat_name="headlight_crystal_chrome", col=col, parent=hl_o))
        # Горизонтальная перегородка между нижней зоной ближнего света Xenon и верхним поворотником!
        objs.append(make_box(f"Headlight_Outer_TurnDivider_{tag}", size=(rx_o * 1.48, 0.044, 0.004),
                             location=(0.0, -0.026, rz_o * 0.42), bevel=0.001,
                             mat_name="headlight_crystal_chrome", col=col, parent=hl_o))
        # Главный модуль ближнего света Xenon (круглая линза с голубым отливом + хромированный ободок + колпачок!)
        objs.append(make_hollow_cylinder(f"Headlight_Outer_XenonBezel_{tag}", r_outer=0.046, r_inner=0.036,
                                         depth=0.026, segments=28, axis="Y", location=(0.0, -0.040, -0.016),
                                         mat_name="mirror_chrome", col=col, parent=hl_o))
        objs.append(make_cylinder(f"Headlight_Outer_XenonLens_{tag}", radius=0.036, depth=0.018,
                                  segments=28, axis="Y", location=(0.0, -0.032, -0.016), bevel=0.008,
                                  mat_name="projector_lens", col=col, parent=hl_o))
        objs.append(make_cylinder(f"Headlight_Outer_BulbShield_{tag}", radius=0.012, depth=0.020,
                                  segments=16, axis="Y", location=(0.0, -0.022, -0.016), bevel=0.004,
                                  mat_name="chrome", col=col, parent=hl_o))
        # Верхний поворотник внутри наружной овальной фары W210 (янтарная лампа + цоколь!)
        objs.append(make_cylinder(f"Headlight_Outer_TurnAmberBulb_{tag}", radius=0.013, depth=0.026,
                                  segments=18, axis="Y", location=(side * 0.014, -0.030, rz_o * 0.64),
                                  bevel=0.005, mat_name="amber_bulb", col=col, parent=hl_o))
        # Выпуклое овальное хрустальное стекло!
        objs.append(_make_oval_domed_lens(f"Headlight_Outer_CrystalLens_{tag}",
                                          rx_o - 0.001, rz_o - 0.001, dome_h=0.018,
                                          mat_name="glass_headlight", col=col, parent=hl_o, y_off=0.001))

        # === B. МЕНЬШАЯ ВНУТРЕННЯЯ ОВАЛЬНАЯ ФАРА (Дальний свет H7 + Габарит W5W) ===
        pos_i, rot_i = _eval_front_mask_orient(side * S.HL_IN_X, S.HL_IN_Z)
        pitch_i, _, yaw_i = rot_i
        rx_i = S.HL_IN_RX / max(0.75, math.cos(yaw_i))
        rz_i = S.HL_IN_RZ / max(0.75, math.cos(pitch_i))

        hl_i = make_empty(f"Headlight_OvalInner_Pivot_{tag}", location=pos_i + Vector((0.0, 0.003, 0.0)),
                          rotation=rot_i, col=col, parent=parent, size=0.016)
        objs.append(_make_oval_hollow_tube(f"Headlight_Inner_HousingWall_{tag}",
                                           rx_i + 0.004, rz_i + 0.004, rx_i - 0.002, rz_i - 0.002,
                                           y_front=-0.002, y_back=-0.088, mat_name="trim_black_matte",
                                           col=col, parent=hl_i))
        objs.append(_make_oval_back_cap(f"Headlight_Inner_HousingBack_{tag}",
                                        rx_i + 0.003, rz_i + 0.003, y_pos=-0.086,
                                        mat_name="trim_black_matte", col=col, parent=hl_i))
        objs.append(_make_oval_hollow_tube(f"Headlight_Inner_RubberSeal_{tag}",
                                           rx_i + 0.006, rz_i + 0.006, rx_i - 0.002, rz_i - 0.002,
                                           y_front=0.003, y_back=-0.008, mat_name="rubber_black",
                                           col=col, parent=hl_i))
        objs.append(_make_oval_hollow_tube(f"Headlight_Inner_ChromeRing_{tag}",
                                           rx_i - 0.001, rz_i - 0.001, rx_i - 0.008, rz_i - 0.008,
                                           y_front=0.000, y_back=-0.018, mat_name="headlight_crystal_chrome",
                                           col=col, parent=hl_i))
        objs.append(_make_oval_parabolic_reflector(f"Headlight_Inner_Reflector_{tag}",
                                                   rx_i - 0.002, rz_i - 0.002, depth=0.052,
                                                   mat_name="headlight_crystal_chrome", col=col, parent=hl_i))
        objs.append(make_cylinder(f"Headlight_Inner_H7BulbCap_{tag}", radius=0.014, depth=0.036,
                                  segments=20, axis="Y", location=(0.0, -0.028, 0.004), bevel=0.005,
                                  mat_name="chrome", col=col, parent=hl_i))
        objs.append(make_cylinder(f"Headlight_Inner_ParkingBulb_{tag}", radius=0.0065, depth=0.016,
                                  segments=14, axis="Y", location=(0.0, -0.026, -rz_i * 0.48),
                                  mat_name="headlight_crystal_chrome", col=col, parent=hl_i))
        objs.append(_make_oval_domed_lens(f"Headlight_Inner_CrystalLens_{tag}",
                                          rx_i - 0.001, rz_i - 0.001, dome_h=0.014,
                                          mat_name="glass_headlight", col=col, parent=hl_i, y_off=0.001))

    return objs


def _build_outer_taillights_w210_mopf(col, parent):
    """
    Наружные секции широких трапециевидных ДВУХЦВЕТНЫХ ЗАДНИХ ФОНАРЕЙ W210 MOPF 1999 (в задних крыльях):
    - стыкуются по шву крышки багажника с внутренними секциями (Trunk_TaillightInner_*);
    - плавно заворачиваются вокруг угла заднего крыла до y = -2.362;
    - 3-полосная оптика Mopf 1999: рубиновый низ (0.562..0.694), СРЕДНЯЯ БЕЛАЯ/ДЫМЧАТАЯ ХРУСТАЛЬНАЯ ПОЛОСА
      поворотника с янтарной лампой внутри (0.694..0.768), рубиновый верх (0.768..0.856)!
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        def eval_tl_outer_pt(tx, z, dy_off=0.0):
            x_in = BS.eval_taillight_w210_in_x(z) + 0.002
            y_cut = -2.130 + 0.068 * max(0.0, min(1.0, (z - 0.556) / 0.36)) ** 1.05
            x_side = BS.eval_body_side_x(y_cut, min(z, BS.eval_z_belt(y_cut)), include_wheel_flare=False) - 0.001
            x_cor = max(x_in + 0.04, x_side - 0.055)
            if tx <= 0.65:
                u = tx / 0.65
                ax = x_in * (1.0 - u) + x_cor * u
                yy = BS.eval_rear_face_y(ax, z) + dy_off
            else:
                u = (tx - 0.65) / 0.35
                ang = u * math.pi * 0.5
                y_c = BS.eval_rear_face_y(x_cor, z)
                ax = x_cor + (x_side - x_cor) * math.sin(ang)
                yy = y_c + (y_cut - y_c) * (1.0 - math.cos(ang)) + dy_off * math.cos(ang)
                ax += (-dy_off) * math.sin(ang)
            return Vector((side * ax, yy, z))

        # Герметичный чёрный корпус-короб наружного фонаря (строго до высоты Z=0.838 — бесшовно под AboveTaillightCap!)
        g_box = []
        for iz in range(8):
            zz = 0.562 + (0.838 - 0.562) * iz / 7.0
            row = [eval_tl_outer_pt(ix / 13.0, zz, dy_off=0.012) for ix in range(14)]
            g_box.append(row)
        if side < 0:
            g_box = [list(reversed(r)) for r in g_box]
        objs.append(create_mesh_object(f"Taillight_Outer_Housing_{tag}",
                                       build_grid_bmesh(g_box, flange_depth=0.075, flange_dir=(0, 1, 0)),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

        # 3 горизонтальные полосы Mopf 1999 (единая линия по высоте с внутренними секциями на багажнике!)
        bands = [
            ("BotRed",   0.564, 0.692, "taillight_reflector_red", "taillight_red"),
            ("MidClear", 0.692, 0.764, "headlight_crystal_chrome", "taillight_smoked_clear"),
            ("TopRed",   0.764, 0.838, "taillight_reflector_red", "taillight_red"),
        ]
        for btag, z0, z1, m_ref, m_lens in bands:
            g_r, g_l = [], []
            for iz in range(5):
                zz = z0 + (z1 - z0) * iz / 4.0
                g_r.append([eval_tl_outer_pt(ix / 13.0, zz, dy_off=0.002) for ix in range(14)])
                g_l.append([eval_tl_outer_pt(ix / 13.0, zz, dy_off=-0.008) for ix in range(14)])
            if side < 0:
                g_r = [list(reversed(r)) for r in g_r]
                g_l = [list(reversed(r)) for r in g_l]
            objs.append(create_mesh_object(f"Taillight_Outer_{btag}_Ref_{tag}",
                                           build_grid_bmesh(g_r, flange_depth=0.012, flange_dir=(0, 1, 0)),
                                           mat_name=m_ref, col=col, parent=parent, smooth=True))
            objs.append(create_mesh_object(f"Taillight_Outer_{btag}_Lens_{tag}",
                                           build_grid_bmesh(g_l, flange_depth=0.011, flange_dir=(0, 1, 0)),
                                           mat_name=m_lens, col=col, parent=parent, smooth=True))

        # Янтарная лампа поворотника внутри средней дымчато-белой секции наружного фонаря!
        p_amb = eval_tl_outer_pt(0.45, 0.731, dy_off=0.014)
        objs.append(make_cylinder(f"Taillight_Outer_TurnAmberBulb_{tag}", radius=0.012, depth=0.022,
                                  segments=16, axis="Y", location=p_amb, bevel=0.004,
                                  mat_name="amber_bulb", col=col, parent=parent))

    return objs


def _build_window_seals_monowiper_and_roof_sign(col, parent):
    """
    Открытые проёмы лобового и заднего стёкол (ПОЛНОСТЬЮ БЕЗ СТЁКОЛ!),
    жабо, ФИРМЕННЫЙ ПАНТОГРАФНЫЙ МОНОДВОРНИК MERCEDES (Einarmwischer!),
    задняя компактная антенна и световой короб 'Driving School' на крыше!
    """
    objs = []

    # 1. Резиновый уплотнитель по периметру открытого проёма ЛОБОВОГО стекла (БЕЗ стекла!)
    ws_pts = []
    # Верхняя кромка у крыши (-X -> +X)
    xr_top, zr_top, _ = BS.eval_greenhouse_rail(S.Y_WINDSHIELD_TOP)
    for k in range(13):
        x = -(xr_top - 0.045) + 2.0 * (xr_top - 0.045) * k / 12.0
        ws_pts.append(Vector((x, S.Y_WINDSHIELD_TOP - 0.005, BS.eval_roof_z(x, S.Y_WINDSHIELD_TOP) - 0.006)))
    # Правая стойка A вниз
    for k in range(1, 10):
        t = k / 9.0
        yy = S.Y_WINDSHIELD_TOP * (1.0 - t) + S.Y_COWL * t
        xr, zr, _ = BS.eval_greenhouse_rail(yy)
        ws_pts.append(Vector((xr - 0.044, yy, zr - 0.008)))
    # Нижняя кромка вдоль жабо (+X -> -X)
    xr_bot, _, _ = BS.eval_greenhouse_rail(S.Y_COWL)
    for k in range(1, 13):
        x = (xr_bot - 0.045) - 2.0 * (xr_bot - 0.045) * k / 12.0
        ws_pts.append(Vector((x, S.Y_COWL, BS.eval_hood_z(x, S.Y_COWL) + 0.002)))
    # Левая стойка A вверх
    for k in range(1, 9):
        t = k / 9.0
        yy = S.Y_COWL * (1.0 - t) + S.Y_WINDSHIELD_TOP * t
        xr, zr, _ = BS.eval_greenhouse_rail(yy)
        ws_pts.append(Vector((-(xr - 0.044), yy, zr - 0.008)))
    objs.append(make_tube_along_points("Windshield_Opening_RubberSeal", ws_pts, radius=0.008,
                                       segments=10, samples=len(ws_pts), closed=True,
                                       mat_name="rubber_black", col=col, parent=parent))

    # 2. Резиновый уплотнитель по периметру открытого проёма ЗАДНЕГО стекла (БЕЗ стекла!)
    rw_pts = []
    xr_rt, _, _ = BS.eval_greenhouse_rail(S.Y_REAR_GLASS_TOP)
    for k in range(13):
        x = -(xr_rt - 0.045) + 2.0 * (xr_rt - 0.045) * k / 12.0
        rw_pts.append(Vector((x, S.Y_REAR_GLASS_TOP + 0.005, BS.eval_roof_z(x, S.Y_REAR_GLASS_TOP) - 0.006)))
    for k in range(1, 10):
        t = k / 9.0
        yy = S.Y_REAR_GLASS_TOP * (1.0 - t) + S.Y_REAR_GLASS_BOT * t
        xr, zr, _ = BS.eval_greenhouse_rail(yy)
        rw_pts.append(Vector((xr - 0.044, yy, zr - 0.008)))
    xr_rb, _, _ = BS.eval_greenhouse_rail(S.Y_REAR_GLASS_BOT)
    for k in range(1, 13):
        x = (xr_rb - 0.045) - 2.0 * (xr_rb - 0.045) * k / 12.0
        rw_pts.append(Vector((x, S.Y_REAR_GLASS_BOT, BS.eval_trunk_z(x, S.Y_REAR_GLASS_BOT) + 0.002)))
    for k in range(1, 9):
        t = k / 9.0
        yy = S.Y_REAR_GLASS_BOT * (1.0 - t) + S.Y_REAR_GLASS_TOP * t
        xr, zr, _ = BS.eval_greenhouse_rail(yy)
        rw_pts.append(Vector((-(xr - 0.044), yy, zr - 0.008)))
    objs.append(make_tube_along_points("RearWindow_Opening_RubberSeal", rw_pts, radius=0.008,
                                       segments=10, samples=len(rw_pts), closed=True,
                                       mat_name="rubber_black", col=col, parent=parent))

    # 3. Пластиковая решётка жабо под лобовым стеклом
    g_cowl = []
    for y_c, z_o in [(0.742, 0.000), (0.785, -0.008), (0.835, -0.022), (0.875, -0.036)]:
        row = []
        for ix in range(16):
            x = -0.745 + 1.490 * ix / 15.0
            row.append(Vector((x, y_c, BS.eval_hood_z(x, max(S.Y_COWL, y_c)) + z_o)))
        g_cowl.append(row)
    objs.append(create_mesh_object("Cowl_Grille_Panel_W210", build_grid_bmesh(g_cowl),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # 4. ФИРМЕННЫЙ ОДИН ЦЕНТРАЛЬНЫЙ ПАНТОГРАФНЫЙ МОНОДВОРНИК MERCEDES-BENZ (EINARMWISCHER!)
    # Культовая особенность W210: строго по центру x = 0.0 крупный поворотный кожух-«черепашка»
    # с телескопическим выдвижным механизмом и ОДНОЙ длинной щёткой, припаркованной вправо!
    y_hub, z_hub = 0.770, BS.eval_hood_z(0.0, 0.770) + 0.004
    objs.append(make_cylinder("Monowiper_Base_Pedestal", radius=0.038, depth=0.034, segments=28,
                              axis="Z", location=(0.0, y_hub, z_hub + 0.006), bevel=0.005,
                              mat_name="trim_black_matte", col=col, parent=parent))
    # Скульптурный купол-черепашка механизма эксцентрика пантографа Mercedes-Benz!
    objs.append(make_cylinder("Monowiper_Hub_Dome", radius=0.044, r_top=0.030, depth=0.026, segments=28,
                              axis="Z", location=(0.0, y_hub - 0.004, z_hub + 0.026), bevel=0.006,
                              mat_name="gloss_black", col=col, parent=parent))
    # Выдвижной корпус пантографа (телескопический кожух + стальной рычаг вправо по нижнему краю лобового!)
    objs.append(make_box("Monowiper_Telescopic_SlideHousing", size=(0.145, 0.030, 0.022),
                         location=(0.068, y_hub - 0.024, z_hub + 0.028), rotation=(0.12, -0.05, -0.22),
                         bevel=0.005, mat_name="trim_black_matte", col=col, parent=parent))
    arm_pts = [
        (0.005, y_hub - 0.008, z_hub + 0.028),
        (0.140, y_hub - 0.044, z_hub + 0.024),
        (0.320, y_hub - 0.072, z_hub + 0.018),
        (0.455, y_hub - 0.088, z_hub + 0.014),
    ]
    objs.append(make_tube_along_points("Monowiper_Arm_Steel", arm_pts, radius=0.0065, segments=8,
                                       samples=14, mat_name="trim_black_matte", col=col, parent=parent))
    # Длинная каркасная щётка стеклоочистителя (~660 мм, от x=0.06 до x=0.70 вдоль основания проёма!)
    blade_pts = [
        (0.055, y_hub - 0.042, z_hub + 0.020),
        (0.280, y_hub - 0.072, z_hub + 0.014),
        (0.500, y_hub - 0.088, z_hub + 0.004),
        (0.685, y_hub - 0.095, z_hub - 0.012),
    ]
    objs.append(make_tube_along_points("Monowiper_Blade_Frame", blade_pts, radius=0.0068, segments=8,
                                       samples=18, mat_name="trim_black_matte", col=col, parent=parent))
    blade_rub = [(p[0], p[1] + 0.004, p[2] - 0.008) for p in blade_pts]
    objs.append(make_tube_along_points("Monowiper_Blade_Rubber", blade_rub, radius=0.0038, segments=6,
                                       samples=18, mat_name="rubber_black", col=col, parent=parent))

    # 5. Короткая штатная антенна GPS/GSM Mercedes W210 сзади на крыше (у заднего стекла)
    y_ant = -0.900
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.036, 0.068, 0.020),
                         location=(0.0, y_ant, z_ant + 0.006), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Roof_Antenna_Mast", radius=0.0045, r_top=0.0022, depth=0.145, segments=12,
                              axis="Z", location=(0.0, y_ant - 0.020, z_ant + 0.050),
                              rotation=(-0.48, 0.0, 0.0), mat_name="rubber_black", col=col, parent=parent))

    # 6. СВЕТОВОЙ КОРОБ АВТОШКОЛЫ 'Driving School' НА КРЫШЕ МЕЖДУ ЛЮКОМ И ЗАДНЕЙ АНТЕННОЙ (Y = -0.665)!
    y_rs = -0.665
    z_rs = BS.eval_roof_z(0.0, y_rs)
    for sx_m, mtag in [(-0.26, "L"), (0.26, "R")]:
        z_m = BS.eval_roof_z(sx_m, y_rs)
        objs.append(make_box(f"RoofSign_MagneticPad_{mtag}", size=(0.145, 0.135, 0.016),
                             location=(sx_m, y_rs, z_m + 0.004), bevel=0.005,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"RoofSign_Pylon_{mtag}", size=(0.068, 0.078, 0.034),
                             location=(sx_m, y_rs, z_m + 0.024), bevel=0.004,
                             mat_name="roof_sign_frame_blue", col=col, parent=parent))
    # Основной аэродинамический корпус короба (плотно сидит на пилонах — 0 floating!)
    z_box_c = z_rs + 0.082
    objs.append(make_box("RoofSign_DrivingSchool_Housing", size=(0.76, 0.138, 0.106),
                         location=(0.0, y_rs, z_box_c), bevel=0.014, bevel_segs=3,
                         mat_name="roof_sign_frame_blue", col=col, parent=parent))
    # Передняя и задняя светящиеся таблички 'Driving School' (строго с правильной ориентацией чтения!)
    # Передняя грань (+Y): глядя спереди (-Y), слева +X (u=0), справа -X (u=1) -> cross=(0,+1,0) наружу!
    g_ds_f = [
        [Vector(( 0.355, y_rs + 0.0705, z_box_c - 0.044)), Vector((-0.355, y_rs + 0.0705, z_box_c - 0.044))],
        [Vector(( 0.355, y_rs + 0.0705, z_box_c + 0.044)), Vector((-0.355, y_rs + 0.0705, z_box_c + 0.044))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Front", g_ds_f, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    # Задняя грань (-Y): глядя сзади (+Y), слева -X (u=0), справа +X (u=1) -> cross=(0,-1,0) наружу!
    g_ds_r = [
        [Vector((-0.355, y_rs - 0.0705, z_box_c - 0.044)), Vector(( 0.355, y_rs - 0.0705, z_box_c - 0.044))],
        [Vector((-0.355, y_rs - 0.0705, z_box_c + 0.044)), Vector(( 0.355, y_rs - 0.0705, z_box_c + 0.044))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Rear", g_ds_r, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    return objs


def build_exterior_details(root_parent):
    """Собирает всю оптику (4 овальные фары, 2-цветные фонари Mopf), решётку, монодворник и короб автошколы."""
    col = get_or_create_collection("01_Exterior_Body")
    _build_front_mask_grille_and_plate_w210(col, root_parent)
    _build_quad_oval_headlights_w210(col, root_parent)
    _build_outer_taillights_w210_mopf(col, root_parent)
    _build_window_seals_monowiper_and_roof_sign(col, root_parent)
