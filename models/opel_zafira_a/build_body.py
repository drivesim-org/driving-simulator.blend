# -*- coding: utf-8 -*-
"""
Построение Class-A кузова Opel Zafira A (T98, 1999 Original Shape, до-2001) — 7-местного
компактвэна MPV (Flex7) в цвете Casablancaweiß (474) и всех 6 открываемых элементов:
- 4 двери с монолитными оконными рамками (строгая нормаль ny_in, nz_in = (-tz_t/ln, ty_t/ln) и
  Door_Inner_MetalFrame на -side * 0.068 с flange_depth=0.012 для 0 mm BVH!), чёрными
  защитными молдингами по бортам, чёрными ручками, задним вертикальным импостом на задней двери,
  окрашенными зеркалами и конформными деколями DriveSim.org (БЕЗ стёкол!);
- фирменная треугольная передняя форточка перед передней дверью (без стекла, с уплотнителем!);
- чёрные защитные окантовки всех 4 колёсных арок (как на реальной Zafira A 1999!);
- передний и задний бамперы в цвет кузова с чёрными угловыми/верхними накладками, широким
  нижним передним воздухозаборником с 3 ламелями и прямоугольными ПТФ;
- короткий крутой капот с тонким центральным ребром Opel + деколь DriveSim.org;
- широкая высокая 5-я дверь с глубокой трапециевидной нишей номера GG ZA 199,
  3D-эмблемой Opel Blitz по центру, 3D-шильдиками ZAFIRA (слева) и 2.0 DTI 16V (справа);
- чистая цельная крыша с продольными чёрными рейлингами (высота 1.684 м), крупное 3-е боковое
  окно и круглый лючок бензобака на правом заднем крыле.
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from materials import get_material
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, add_subsurf, add_solidify, assign_planar_uv,
    set_smooth, make_opel_blitz_emblem,
)


def make_conformal_decal(name, grid_pts, u_vals, v_vals, mat_name, col, parent=None, flip_normal=False):
    """
    Строит тонкую конформную виниловую деколь по сетке точек (nv x nu) с точными явными UV
    и гарантированным направлением нормалей наружу (0 пересечений и 0 зеркалирования!).
    """
    nv = len(grid_pts)
    nu = len(grid_pts[0])
    bm = bmesh.new()
    verts = [[bm.verts.new(grid_pts[iv][iu]) for iu in range(nu)] for iv in range(nv)]
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for iv in range(nv - 1):
        for iu in range(nu - 1):
            quad = (
                (verts[iv][iu], verts[iv][iu + 1], verts[iv + 1][iu + 1], verts[iv + 1][iu])
                if not flip_normal else
                (verts[iv][iu], verts[iv + 1][iu], verts[iv + 1][iu + 1], verts[iv][iu + 1])
            )
            uvs = (
                ((u_vals[iu], v_vals[iv]), (u_vals[iu + 1], v_vals[iv]),
                 (u_vals[iu + 1], v_vals[iv + 1]), (u_vals[iu], v_vals[iv + 1]))
                if not flip_normal else
                ((u_vals[iu], v_vals[iv]), (u_vals[iu], v_vals[iv + 1]),
                 (u_vals[iu + 1], v_vals[iv + 1]), (u_vals[iu + 1], v_vals[iv]))
            )
            f = bm.faces.new(quad)
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(get_material(mat_name))
    if col is not None:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _build_wheel_arch_black_trim(name, side, y_ax, r_arch, is_front, col, parent):
    """
    Фирменная чёрно-графитовая защитная накладка колёсной арки Opel Zafira A (1999, фото zafiraA_02 & c06):
    плотно огибает кромку арки с выступом наружу 12 мм и заходит внутрь арки (0 mm BVH-контакт!).
    """
    z_ax = S.TIRE_RADIUS
    ang0 = math.radians(-8.0) if is_front else math.radians(-8.0)
    ang1 = math.radians(188.0) if is_front else math.radians(188.0)
    n_ang = 32
    prof = [
        (-0.010, -0.020),  # внутренняя отбортовка арки (врезается в крыло/подкрылок)
        ( 0.000,  0.002),  # край арки
        ( 0.012,  0.011),  # выпуклая лицевая грань накладки
        ( 0.030,  0.009),  # верхний край накладки
        ( 0.042, -0.004),  # плотное прилегание в крыло (0 зазора!)
    ]
    grid = []
    for (dr, dx_out) in prof:
        row = []
        for ia in range(n_ang):
            t_end = min(1.0, min(ia, (n_ang - 1) - ia) / 3.0)
            phi = ang0 + (ang1 - ang0) * ia / (n_ang - 1)
            r_cur = r_arch + dr
            yy = y_ax - r_cur * math.cos(phi)
            zz = max(0.226, z_ax + r_cur * math.sin(phi))
            z_b_lim = BS.eval_z_belt(yy) - 0.015
            zz = min(zz, z_b_lim)
            dx_eff = dx_out * (0.35 + 0.65 * t_end) if dx_out > 0.0 else dx_out
            xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=True) + dx_eff
            row.append(Vector((side * xx, yy, zz)))
        grid.append(row)
    return create_mesh_object(name, build_grid_bmesh(grid), mat_name="trim_arch_charcoal",
                              col=col, parent=parent, smooth=True, edge_split_deg=48.0)


def _build_radial_fender(name, side, y_front_limit, y_rear_limit, is_front, col, parent=None):
    """
    Строит переднее или заднее крыло Opel Zafira A (1999) с чистой радиальной топологией вокруг арок,
    аккуратным вырезом под хрустальные фары спереди и высокие вертикальные фонари 1999 года сзади!
    """
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    n_ang = 40
    n_rad = 8
    ang_start = math.radians(-16.0) if is_front else math.radians(10.0)
    ang_end = math.radians(166.0) if is_front else math.radians(196.0)
    z_bumper_seam = 0.562 if is_front else 0.556
    phi_seam_f = math.pi - math.asin((z_bumper_seam - z_ax) / r_arch)
    phi_seam_r = math.asin((z_bumper_seam - z_ax) / r_arch)
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_s = (BS.eval_z_belt(1.80) - z_ax) / _cz_s
        y_belt_seam_f = min(y_front_limit, y_ax + _s_s * _cy_s)
    else:
        _cy_s, _cz_s = -math.cos(phi_seam_r), math.sin(phi_seam_r)
        _s_s = (BS.eval_z_belt(-1.82) - z_ax) / _cz_s
        y_belt_seam_r = max(y_rear_limit, y_ax + _s_s * _cy_s)

    grid = []
    for ir in range(n_rad):
        row = []
        for ia in range(n_ang):
            t_a = ia / (n_ang - 1)
            phi = ang_start + t_a * (ang_end - ang_start)
            cy = -math.cos(phi)
            cz = math.sin(phi)
            in_front_corner = is_front and (phi > phi_seam_f)
            in_rear_corner = (not is_front) and (phi < phi_seam_r)
            on_vertical_lamp_edge = False

            if in_front_corner:
                t_seg = (phi - phi_seam_f) / max(1e-4, ang_end - phi_seam_f)
                y0 = y_seam_arch_f + t_seg * (1.885 - y_seam_arch_f)
                z0 = z_bumper_seam
                if t_seg <= 0.50:
                    u_b = t_seg / 0.50
                    y_edge = y_belt_seam_f + u_b * (y_front_limit - y_belt_seam_f)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.50) / 0.50
                    z_top_hl = BS.eval_z_belt(y_front_limit)
                    z_edge = z_top_hl * (1.0 - u_v) + (z_bumper_seam + 0.002) * u_v
                    tz_hl = max(0.0, min(1.0, (z_edge - z_bumper_seam) / max(0.05, z_top_hl - z_bumper_seam)))
                    y_edge = 1.885 + 0.048 * (tz_hl ** 1.15)
            elif in_rear_corner:
                t_seg = (phi_seam_r - phi) / max(1e-4, phi_seam_r - ang_start)
                y0 = y_seam_arch_r + t_seg * ((y_rear_limit + 0.020) - y_seam_arch_r)
                z0 = z_bumper_seam
                if t_seg <= 0.45:
                    u_b = t_seg / 0.45
                    y_edge = y_belt_seam_r + u_b * (y_rear_limit - y_belt_seam_r)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.45) / 0.55
                    z_top_tl = BS.eval_z_belt(y_rear_limit)
                    z_edge = z_top_tl * (1.0 - u_v) + (z_bumper_seam + 0.002) * u_v
                    y_edge = y_rear_limit
            else:
                y0 = y_ax + r_arch * cy
                z0 = max(BS.eval_z_bot(y0), z_ax + r_arch * cz)
                s_max = 10.0
                if cy > 1e-4:
                    s_max = min(s_max, (y_front_limit - y_ax) / cy)
                    if not is_front:
                        s_door_arc = r_arch + 0.012
                        s_door_vert = (S.Y_DOOR_R_REAR - 0.002 - y_ax) / cy
                        s_max = min(s_max, max(s_door_arc, s_door_vert))
                elif cy < -1e-4:
                    s_max = min(s_max, (y_rear_limit - y_ax) / cy)
                if cz > 1e-4:
                    y_est = max(y_rear_limit, min(y_front_limit, y_ax + s_max * cy))
                    zb_est = BS.eval_z_belt(y_est)
                    s_top = (zb_est - z_ax) / cz
                    if s_top > r_arch:
                        s_max = min(s_max, s_top)

                y_edge = max(y_rear_limit, min(y_front_limit, y_ax + s_max * cy))
                z_bot_e = BS.eval_z_bot(y_edge)
                if is_front and cy > 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if is_front and y_edge < y_ax - r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.218)
                if (not is_front) and cy < 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if (not is_front) and y_edge > y_ax + r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.218)
                z_edge = max(z_bot_e, min(BS.eval_z_belt(y_edge), z_ax + s_max * cz))

                if is_front and y_edge > 1.86:
                    tz_hl = max(0.0, min(1.0, (z_edge - z_bumper_seam) / max(0.05, BS.eval_z_belt(y_front_limit) - z_bumper_seam)))
                    y_hl_cut = 1.885 + 0.048 * (tz_hl ** 1.15)
                    y_edge = min(y_edge, y_hl_cut)

            if ir == 0:
                y_p, z_p = y0, z0
                x_p = BS.eval_body_side_x(y_p, z_p) - (0.022 if (in_front_corner or in_rear_corner) else 0.032)
            elif ir == 1:
                y_p, z_p = y0, z0
                x_p = BS.eval_body_side_x(y_p, z_p) - (0.002 if (in_front_corner or in_rear_corner) else 0.004)
            else:
                u = (ir - 1) / (n_rad - 2)
                u_s = u ** 1.15
                y_p = y0 * (1.0 - u_s) + y_edge * u_s
                z_p = z0 * (1.0 - u_s) + z_edge * u_s
                x_p = BS.eval_body_side_x(y_p, z_p)
                if ir == n_rad - 1 and (not on_vertical_lamp_edge) and cz > 0.35 and (
                    (is_front and y_p < y_front_limit - 0.005)
                    or ((not is_front) and y_p < S.Y_DOOR_R_REAR - 0.004 and y_p > y_rear_limit + 0.005)
                ):
                    z_p = BS.eval_z_belt(y_p)
                    x_p = BS.eval_x_belt(y_p)

            row.append(Vector((side * x_p, y_p, z_p)))
        grid.append(row)

    top_row_outer = grid[-1]
    top_row_inner = [Vector((side * (abs(p.x) - 0.020), p.y, p.z)) for p in top_row_outer]
    grid.append(top_row_inner)

    obj = create_mesh_object(name, build_grid_bmesh(grid), mat_name="paint_casablanca_white",
                             col=col, parent=parent, smooth=True, edge_split_deg=None)
    add_subsurf(obj, levels=1, render_levels=2)

    # Чёрная защитная окантовка колёсной арки Opel Zafira A
    _build_wheel_arch_black_trim(f"{name}_BlackArchTrim", side, y_ax, r_arch, is_front, col, parent)

    if is_front:
        # Верхняя полка переднего крыла (от основания лобового стекла Y_COWL=1.250 вплотную к фаре Y=1.945!)
        g_shelf = []
        y_s0, y_s1 = S.Y_COWL + 0.005, 1.945
        for iy in range(16):
            ty_s = iy / 15.0
            y_p = y_s0 + (y_s1 - y_s0) * ty_s
            x_out = BS.eval_x_belt(y_p)
            x_in = BS.eval_hood_seam_x(y_p) + S.PANEL_GAP
            z_out = BS.eval_z_belt(y_p)
            z_in = BS.eval_hood_z(x_in, y_p)
            z_drop = -0.006 * max(0.0, (ty_s - 0.88) / 0.12) ** 2
            row_s = []
            for ix in range(5):
                u = ix / 4.0
                xx = x_out * (1.0 - u) + x_in * u
                zz = (z_out * (1.0 - u) + z_in * u) + z_drop
                row_s.append(Vector((side * xx, y_p, zz)))
            row_s.append(Vector((side * x_in, y_p, z_in - 0.018)))
            g_shelf.append(row_s)
        sh_o = create_mesh_object(f"{name}_TopShelf", build_grid_bmesh(g_shelf),
                                  mat_name="paint_casablanca_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_o, 1, 1)

        # Короткий чёрный защитный молдинг на переднем крыле между аркой и передней дверью (фото zafiraA_02!)
        y_fm0 = S.Y_DOOR_F_FRONT + 0.010
        y_fm1 = S.Y_FRONT_AXLE - r_arch - 0.008
        if y_fm1 > y_fm0 + 0.02:
            g_fm = []
            for z_m, prot in [(0.456, -0.003), (0.460, 0.014), (0.512, 0.014), (0.516, -0.003)]:
                row_m = []
                for iy in range(6):
                    yy = y_fm0 + (y_fm1 - y_fm0) * iy / 5.0
                    xm = BS.eval_body_side_x(yy, z_m, include_wheel_flare=False) + prot
                    row_m.append(Vector((side * xm, yy, z_m)))
                g_fm.append(row_m)
            create_mesh_object(f"{name}_BlackRubStrip", build_grid_bmesh(g_fm),
                               mat_name="trim_black_matte", col=col, parent=parent,
                               smooth=True, edge_split_deg=45.0)
    else:
        # Заглушка за вертикальным задним фонарём (окрашенный внутренний угол крыла + верхний обвод над фонарём)
        g_rc = []
        for iz in range(12):
            tz = iz / 11.0
            z = 0.558 + (1.044 - 0.558) * tz
            x_tg = BS.eval_tailgate_width_x(z) + 0.004
            x_sd = BS.eval_body_side_x(y_rear_limit, z, include_wheel_flare=False)
            row_c = []
            for iu in range(10):
                u = iu / 9.0
                if u <= 0.65:
                    t = u / 0.65
                    x_m = x_tg + (x_sd - 0.025 - x_tg) * t
                    y_m = BS.eval_rear_face_y(x_m, z) + 0.068
                else:
                    t = (u - 0.65) / 0.35
                    y_c0 = BS.eval_rear_face_y(x_sd - 0.025, z) + 0.068
                    y_m = y_c0 * (1.0 - t) + y_rear_limit * t
                    x_m = (x_sd - 0.025) * (1.0 - t) + (BS.eval_body_side_x(y_m, z, include_wheel_flare=False) - 0.024) * t
                row_c.append(Vector((side * x_m, y_m, z)))
            if side < 0:
                row_c.reverse()
            g_rc.append(row_c)
        create_mesh_object(f"{name}_TaillightBucket",
                           build_grid_bmesh(g_rc, flange_depth=0.016, flange_dir=(0, 1, 0)),
                           mat_name="paint_white_inner", col=col, parent=parent,
                           smooth=True, edge_split_deg=48.0)

    return obj


def _build_front_bumper(col, parent=None):
    """
    Передний бампер Opel Zafira A (1999 Original Shape, фото zafiraA_02 & zafiraA_01):
    - окрашенная скорлупа Casablancaweiß (Z = 0.214..0.558);
    - ФИРМЕННАЯ ЧЁРНАЯ ЗАЩИТНАЯ ПОЛОСА / УГЛОВЫЕ НАКЛАДКИ вдоль верхней ступеньки бампера
      от левой до правой колёсной арки (фото zafiraA_02 & zafiraA_01!);
    - широкий прямоугольно-трапециевидный нижний чёрный воздухозаборник с 3 горизонтальными ламелями;
    - ПРЯМОУГОЛЬНЫЕ ПТФ (противотуманные фары) по краям нижнего воздухозаборника!
    - нижняя чёрная аэродинамическая губа (Z = 0.172..0.218).
    """
    objs = []
    n_s = 64

    def bumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.745 * math.sin(u * math.pi * 0.5))
            y = BS.eval_front_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_front_face_y(0.745, z)
            dz_f = z - S.TIRE_RADIUS
            y_arch_end = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.745 + 0.042 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Окрашенная скорлупа переднего бампера Casablancaweiß (Z = 0.214..0.558)
    z_levels_w = [0.214, 0.244, 0.296, 0.348, 0.390, 0.448, 0.498, 0.542, 0.558]
    grid_w = []
    for iz, z in enumerate(z_levels_w):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            # Глубокая прямоугольная ниша нижнего воздухозаборника и ПТФ Zafira A (фото zafiraA_01!)
            if iz in (1, 2, 3) and abs(p.x) < 0.565 and p.y > 1.94:
                rect_k = max(0.0, 1.0 - (abs(p.x) / 0.565) ** 6.0)
                z_k = 1.0 if iz == 2 else 0.78
                p.y -= 0.044 * rect_k * z_k
            row.append(p)
        grid_w.append(row)
    row_top_in = []
    for i, p in enumerate(grid_w[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.044 * max(0.0, 1.0 - (abs(s) / 0.85) ** 2) + 0.014
        row_top_in.append(Vector((p.x * (1.0 - 0.025 * (1.0 - abs(s))), p.y - fl, p.z)))
    grid_w.append(row_top_in)
    fb_obj = create_mesh_object("Front_Bumper_White", build_grid_bmesh(grid_w),
                                mat_name="paint_casablanca_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(fb_obj, 1, 1)
    objs.append(fb_obj)

    # 2. ФИРМЕННАЯ ЧЁРНАЯ ВЕРХНЯЯ ЗАЩИТНАЯ ПОЛОСА / УГЛОВЫЕ НАКЛАДКИ БАМПЕРА ZAFIRA A (фото zafiraA_02!)
    g_strip = []
    strip_prof = [
        (0.496, -0.004),
        (0.502,  0.012),
        (0.548,  0.013),
        (0.556,  0.006),
        (0.556, -0.012),
    ]
    for (z_st, d_out) in strip_prof:
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z_st)
            a = abs(s)
            sgn = -1.0 if s < 0 else 1.0
            nx = sgn * min(1.0, (a / 0.82) ** 1.6)
            ny = max(0.0, 1.0 - (a / 0.85) ** 2.2)
            n_vec = Vector((nx, ny, 0.0)).normalized()
            row.append(p + n_vec * d_out)
        g_strip.append(row)
    objs.append(create_mesh_object("Front_Bumper_BlackRubStrip", build_grid_bmesh(g_strip),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=44.0))

    # 3. Нижняя чёрная аэродинамическая юбка бампера (Z = 0.172..0.218)
    z_val = [0.172, 0.188, 0.204, 0.218]
    grid_v = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            if iz == 0:
                p.y -= 0.044
                p.x *= 0.96
            row.append(p)
        grid_v.append(row)
    objs.append(create_mesh_object("Front_Bumper_Lower_Valance", build_grid_bmesh(grid_v),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 4. Широкий нижний чёрный воздухозаборник с 3 горизонтальными ламелями (фото zafiraA_01!)
    g_bg = []
    for z in [0.246, 0.344]:
        row = []
        for i in range(32):
            s = -0.52 + 1.04 * i / 31.0
            p = bumper_pt(s, z)
            p.y -= 0.036
            row.append(p)
        g_bg.append(row)
    objs.append(create_mesh_object("Front_Lower_Intake_Backing", build_grid_bmesh(g_bg),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Замкнутая прямоугольно-скруглённая рамка нижнего воздухозаборника
    rect_pts = []
    n_ov = 48
    for k in range(n_ov):
        ang = 2.0 * math.pi * k / n_ov
        ca, sa = math.cos(ang), math.sin(ang)
        sx = math.copysign(abs(ca) ** 0.28, ca) * 0.515
        zz = 0.295 + math.copysign(abs(sa) ** 0.35, sa) * 0.046
        p = bumper_pt(sx, zz)
        p.y -= 0.016
        rect_pts.append(p)
    objs.append(make_tube_along_points("Front_Lower_Intake_Rim", rect_pts, radius=0.0085, segments=8,
                                       samples=n_ov, closed=True, mat_name="trim_black_matte",
                                       col=col, parent=parent))

    # 3 горизонтальные ламели в центральной части воздухозаборника (между ПТФ!)
    for il, z_lam in enumerate([0.270, 0.295, 0.320]):
        g_lam = []
        for dz, dy in [(-0.0036, -0.042), (-0.0036, -0.020), (0.0036, -0.020), (0.0036, -0.042)]:
            row = []
            for i in range(22):
                s = -0.34 + 0.68 * i / 21.0
                p = bumper_pt(s, z_lam + dz)
                p.y += dy
                row.append(p)
            g_lam.append(row)
        objs.append(create_mesh_object(f"Front_Lower_IntakeSlat_{il+1}",
                                       build_grid_bmesh(g_lam, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # 5. ПРЯМОУГОЛЬНЫЕ ПТФ (противотуманные фары Opel Zafira A 1999, фото zafiraA_01 & zafiraA_02!)
    for side, tag in [(-1, "L"), (1, "R")]:
        x_fc = side * 0.458
        z_fc = 0.295
        y_fc = BS.eval_front_face_y(x_fc, z_fc) - 0.022
        dy_dx = (BS.eval_front_face_y(x_fc + 0.04, z_fc) - BS.eval_front_face_y(x_fc - 0.04, z_fc)) / 0.08
        yaw_f = math.atan(dy_dx)
        fog_piv = make_empty(f"Front_FogLight_Pivot_{tag}", location=(x_fc, y_fc, z_fc),
                             rotation=(0.0, 0.0, yaw_f), col=col, parent=parent, size=0.02)
        objs.append(make_box(f"Front_FogLight_Housing_{tag}", size=(0.132, 0.056, 0.068),
                             location=(0.0, -0.022, 0.0), bevel=0.006,
                             mat_name="trim_black_matte", col=col, parent=fog_piv))
        objs.append(make_box(f"Front_FogLight_Reflector_{tag}", size=(0.114, 0.024, 0.052),
                             location=(0.0, -0.008, 0.0), bevel=0.005,
                             mat_name="mirror_chrome", col=col, parent=fog_piv))
        objs.append(make_cylinder(f"Front_FogLight_Bulb_{tag}", radius=0.011, depth=0.020, segments=14,
                                  axis="Y", location=(0.0, -0.002, 0.0),
                                  mat_name="machined_steel", col=col, parent=fog_piv))
        objs.append(make_box(f"Front_FogLight_ClearLens_{tag}", size=(0.120, 0.008, 0.058),
                             location=(0.0, 0.008, 0.0), bevel=0.003,
                             mat_name="glass_foglight_clear", col=col, parent=fog_piv))

    return objs


def _build_rear_bumper(col, parent=None):
    """
    Задний бампер Opel Zafira A (1999 Original Shape, фото c06_Opel_Zafira_rear_20071002.jpg):
    - окрашенная скорлупа Casablancaweiß (Z = 0.260..0.554);
    - верхняя чёрная защитная полоса-молдинг по всему периметру бампера (фото c06!);
    - чёрная рифлёная накладка погрузочной ступеньки на верхней полке бампера;
    - нижняя чёрная юбка (Z = 0.205..0.264);
    - крупная конформная виниловая надпись 'DriveSim.org' по центру белой части бампера!
    """
    objs = []
    n_s = 64

    def rbumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.745 * math.sin(u * math.pi * 0.5))
            y = BS.eval_rear_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_rear_face_y(0.745, z)
            dz_r = z - S.TIRE_RADIUS
            y_arch_end = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.745 + 0.042 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Гладкая белая скорлупа заднего бампера (Z = 0.260..0.554)
    z_levels = [0.260, 0.312, 0.382, 0.450, 0.502, 0.542, 0.554]
    grid_rb = []
    for z in z_levels:
        row = [rbumper_pt(-1.0 + 2.0 * i / (n_s - 1), z) for i in range(n_s)]
        grid_rb.append(row)
    shelf = []
    for i, p in enumerate(grid_rb[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.062 * max(0.0, 1.0 - (abs(s) / 0.80) ** 2) + 0.014
        shelf.append(Vector((p.x * (1.0 - 0.03 * (1.0 - abs(s))), p.y + fl, 0.554)))
    grid_rb.append(shelf)
    rb_obj = create_mesh_object("Rear_Bumper_White", build_grid_bmesh(grid_rb),
                                mat_name="paint_casablanca_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(rb_obj, 1, 1)
    objs.append(rb_obj)

    # 2. Чёрная верхняя защитная полоса заднего бампера Zafira A (продолжает боковые молдинги — фото c06!)
    g_rstrip = []
    for (z_st, d_out) in [(0.484, -0.004), (0.490, 0.012), (0.538, 0.013), (0.548, 0.006), (0.548, -0.014)]:
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, z_st)
            a = abs(s)
            sgn = -1.0 if s < 0 else 1.0
            nx = sgn * min(1.0, (a / 0.82) ** 1.6)
            ny = -max(0.0, 1.0 - (a / 0.85) ** 2.2)
            n_vec = Vector((nx, ny, 0.0)).normalized()
            row.append(p + n_vec * d_out)
        g_rstrip.append(row)
    objs.append(create_mesh_object("Rear_Bumper_BlackRubStrip", build_grid_bmesh(g_rstrip),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=44.0))

    # Чёрная защитная накладка погрузочной полки под 5-й дверью
    g_pad = []
    for dy_p in [-0.006, 0.044]:
        row = []
        for i in range(20):
            x = -0.56 + 1.12 * i / 19.0
            row.append(Vector((x, BS.eval_rear_face_y(x, 0.554) + dy_p, 0.556)))
        g_pad.append(row)
    objs.append(create_mesh_object("Rear_Bumper_LoadSillPad",
                                   build_grid_bmesh(g_pad, flange_depth=0.006, flange_dir=(0, 0, -1)),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # 3. Нижняя чёрная юбка заднего бампера (Z = 0.205..0.264)
    z_val = [0.205, 0.224, 0.244, 0.264]
    grid_rv = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, z)
            if iz == 0:
                p.y += 0.042 * max(0.0, 1.0 - abs(s))
                p.x *= 0.97
            row.append(p)
        grid_rv.append(row)
    objs.append(create_mesh_object("Rear_Bumper_Lower_Valance", build_grid_bmesh(grid_rv),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 4. Крупная конформная виниловая надпись "DriveSim.org" на чистой белой части заднего бампера!
    nu_d, nv_d = 18, 6
    u_rb = [k / (nu_d - 1) for k in range(nu_d)]
    v_rb = [k / (nv_d - 1) for k in range(nv_d)]
    g_dec = []
    for v in v_rb:
        zz = 0.305 + v * (0.455 - 0.305)
        row = []
        for u in u_rb:
            xx = -0.44 + u * 0.88
            yy = BS.eval_rear_face_y(xx, zz) - 0.0030
            row.append(Vector((xx, yy, zz)))
        g_dec.append(row)
    objs.append(make_conformal_decal("Rear_Bumper_Decal_DriveSim", g_dec, u_rb, v_rb,
                                     "decal_drivesim", col=col, parent=parent, flip_normal=False))

    return objs


def _build_roof_pillars_rails_jambs(col, parent=None):
    """
    Цельная крыша Opel Zafira A (HEIGHT_ROOF = 1.634, с рейлингами 1.684 м),
    заводские продольные чёрные рейлинги (фото zafiraA_02 & c06!), стойки A/B/C/D,
    фирменная треугольная передняя форточка (БЕЗ стекла!), крупное 3-е боковое окно (БЕЗ стекла!),
    пороги, дверные проёмы и круглый лючок бензобака на правом заднем крыле (фото c06!).
    """
    objs = []

    # 1. Цельная гладкая крыша Opel Zafira A (Y = +0.390..-1.945)
    grid_roof = []
    nx_r, ny_r = 22, 26
    for iy in range(ny_r):
        y = -1.945 + (0.390 - (-1.945)) * iy / (ny_r - 1)
        xr_lim, _, _ = BS.eval_greenhouse_rail(y)
        xr_roof = xr_lim - 0.044
        row = []
        for ix in range(nx_r):
            u = -1.0 + 2.0 * ix / (nx_r - 1)
            x = u * xr_roof
            row.append(Vector((x, y, BS.eval_roof_z(x, y))))
        grid_roof.append(row)
    roof_o = create_mesh_object("Roof_Main_Panel",
                                build_grid_bmesh(grid_roof, flange_depth=0.014, flange_dir=(0, 0, -1)),
                                mat_name="paint_casablanca_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    objs.append(roof_o)

    # Чёрные продольные водосточные молдинги в канавках крыши
    for side, tag in [(-1, "L"), (1, "R")]:
        m_pts = []
        for k in range(20):
            y = 0.36 * (1.0 - k / 19.0) + (-1.92) * (k / 19.0)
            xr, _, _ = BS.eval_greenhouse_rail(y)
            xm = side * (xr - 0.046)
            m_pts.append(Vector((xm, y, BS.eval_roof_z(abs(xm), y) + 0.002)))
        objs.append(make_tube_along_points(f"Roof_DitchMolding_{tag}", m_pts, radius=0.006,
                                           segments=6, samples=22, mat_name="trim_black_matte",
                                           col=col, parent=parent))

    # 2. ЗАВОДСКИЕ ПРОДОЛЬНЫЕ ЧЁРНЫЕ РЕЙЛИНГИ КРЫШИ OPEL ZAFIRA A (габаритная высота 1.684 м — фото c06!)
    for side, tag in [(-1, "L"), (1, "R")]:
        rail_pts = []
        for k in range(22):
            t = k / 21.0
            yr = 0.24 * (1.0 - t) + (-1.82) * t
            xr, _, _ = BS.eval_greenhouse_rail(yr)
            x_bar = side * (xr - 0.068)
            h_lift = 0.056 * (math.sin(min(1.0, t / 0.11) * math.pi * 0.5) * math.sin(min(1.0, (1.0 - t) / 0.11) * math.pi * 0.5))
            z_bar = BS.eval_roof_z(abs(x_bar), yr) + 0.006 + h_lift
            rail_pts.append(Vector((x_bar, yr, z_bar)))
        objs.append(make_tube_along_points(f"Roof_Rail_Bar_{tag}", rail_pts, radius=0.0155,
                                           segments=12, samples=34, mat_name="trim_black_matte",
                                           col=col, parent=parent))
        for yr_f, ftag in [(0.24, "Front"), (-0.79, "Mid"), (-1.82, "Rear")]:
            xr_f, _, _ = BS.eval_greenhouse_rail(yr_f)
            xf = side * (xr_f - 0.068)
            zf = BS.eval_roof_z(abs(xf), yr_f)
            h_p = 0.028 if ftag != "Mid" else 0.062
            objs.append(make_box(f"Roof_Rail_Foot_{ftag}_{tag}", size=(0.036, 0.115, h_p),
                                 location=(xf, yr_f, zf + h_p * 0.5 - 0.004), bevel=0.007,
                                 mat_name="trim_black_matte", col=col, parent=parent))

    # 3. Боковые пороги, непрерывная дуга A..D, треугольная передняя форточка, стойки B/C/D!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Окрашенный порог (Z = 0.218..0.276)
        g_sill = []
        for z, x_in in [(0.218, 0.002), (0.246, 0.0), (0.276, 0.0), (0.277, 0.054), (0.262, 0.112), (0.250, 0.142)]:
            row = []
            for iy in range(26):
                y = -1.02 + (0.98 - (-1.02)) * iy / 25.0
                x = BS.eval_body_side_x(y, min(z, 0.276), include_wheel_flare=False) - x_in
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        objs.append(create_mesh_object(f"Body_Sill_{tag}", build_grid_bmesh(g_sill),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        # Чёрная антигравийная юбка порога (Z = 0.180..0.218)
        g_bsk = []
        for z, dx in [(0.180, 0.054), (0.189, 0.008), (0.218, 0.001)]:
            row = []
            for iy in range(22):
                y = -1.01 + (0.97 - (-1.01)) * iy / 21.0
                x = BS.eval_body_side_x(y, max(z, 0.186), include_wheel_flare=False) - dx
                row.append(Vector((side * x, y, z)))
            g_bsk.append(row)
        objs.append(create_mesh_object(f"Sill_Black_Skirt_{tag}", build_grid_bmesh(g_bsk),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        for y_sc, ln, dtag in [(0.40, 0.54, "Front"), (-0.52, 0.52, "Rear")]:
            objs.append(make_box(f"Door_Scuff_Plate_{dtag}_{tag}", size=(0.048, ln, 0.004),
                                 location=(side * 0.722, y_sc, 0.277), bevel=0.001,
                                 mat_name="trim_black_matte", col=col, parent=parent))

        # Непрерывная силовая дуга A-стойки + верхний край крыши от Y = 1.250 до Y = -1.945!
        n_arc = 42
        g_frame = []
        sec_offsets = [(-0.002, 0.000), (0.006, -0.017), (-0.024, -0.019), (-0.050, -0.021), (-0.050, -0.004)]
        for so_x, so_z in sec_offsets:
            row = []
            for k in range(n_arc):
                y = S.Y_COWL - (S.Y_COWL - (-1.945)) * k / (n_arc - 1)
                xr, zr, _ = BS.eval_greenhouse_rail(y)
                px = side * (xr + so_x)
                pz = max(BS.eval_z_belt(y) - 0.002, zr + so_z)
                row.append(Vector((px, y, pz)))
            g_frame.append(row)
        objs.append(create_mesh_object(f"Body_CantRail_PillarA_{tag}",
                                       build_grid_bmesh(g_frame, closed_u=True),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # ФИРМЕННАЯ ПЕРЕДНЯЯ ВЕРТИКАЛЬНАЯ ПОДСТОЙКА A2 + ТРЕУГОЛЬНАЯ ФОРТОЧКА OPEL ZAFIRA A (фото zafiraA_02!)
        g_a2 = []
        for iz in range(8):
            tz = iz / 7.0
            yf_a2, yr_a2 = 0.896, 0.870
            _, zrt_f, _ = BS.eval_greenhouse_rail(yf_a2)
            _, zrt_r, _ = BS.eval_greenhouse_rail(yr_a2)
            zf = (BS.eval_z_belt(yf_a2) - 0.002) * (1.0 - tz) + (zrt_f - 0.020) * tz
            zr = (BS.eval_z_belt(yr_a2) - 0.002) * (1.0 - tz) + (zrt_r - 0.020) * tz
            xf = BS.eval_greenhouse_side_x(yf_a2, zf) - 0.002
            xr_a = BS.eval_greenhouse_side_x(yr_a2, zr) - 0.002
            g_a2.append([
                Vector((side * (xf + 0.001), yf_a2, zf)),
                Vector((side * (xr_a + 0.001), yr_a2, zr)),
                Vector((side * (xr_a - 0.036), yr_a2, zr)),
                Vector((side * (xf - 0.036), yf_a2, zf)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_A2_QuarterDivider_{tag}",
                                       build_grid_bmesh(g_a2, closed_v=True),
                                       mat_name="gloss_black", col=col, parent=parent, smooth=False))

        # Чёрный резиновый периметральный уплотнитель ОТКРЫТОЙ ТРЕУГОЛЬНОЙ ПЕРЕДНЕЙ ФОРТОЧКИ (БЕЗ СТЕКЛА!)
        fq_pts = []
        for k in range(6):
            t = k / 5.0
            yy = 1.225 * (1.0 - t) + 0.898 * t
            zz = BS.eval_z_belt(yy) + 0.008
            fq_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.002), yy, zz)))
        _, z_a2_top, _ = BS.eval_greenhouse_rail(0.898)
        for k in range(1, 6):
            t = k / 5.0
            zz = (BS.eval_z_belt(0.898) + 0.008) * (1.0 - t) + (z_a2_top - 0.020) * t
            fq_pts.append(Vector((side * (BS.eval_greenhouse_side_x(0.898, zz) - 0.002), 0.898, zz)))
        for k in range(1, 7):
            t = k / 6.0
            yy = 0.898 * (1.0 - t) + 1.225 * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = max(BS.eval_z_belt(yy) + 0.010, zrt - 0.020)
            fq_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.002), yy, zz)))
        objs.append(make_tube_along_points(f"FrontQuarterWindow_Opening_Seal_{tag}", fq_pts,
                                           radius=0.007, segments=8, samples=len(fq_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Стойка C (между задней дверью Y = -0.985 и крупным 3-м боковым окном Y = -1.070, фото c06!)
        g_cp = []
        for iz in range(10):
            tz = iz / 9.0
            y_fc = -0.990 * (1.0 - tz) + (-1.012) * tz
            y_rc = -1.066 * (1.0 - tz) + (-1.084) * tz
            _, zr_t, _ = BS.eval_greenhouse_rail(y_fc)
            z0 = (BS.eval_z_belt(y_fc) + 0.002) * (1.0 - tz) + (zr_t - 0.018) * tz
            _, zr_r, _ = BS.eval_greenhouse_rail(y_rc)
            z1 = (BS.eval_z_belt(y_rc) + 0.002) * (1.0 - tz) + (zr_r - 0.018) * tz
            row = []
            for iy in range(6):
                ty = iy / 5.0
                yy = y_fc * (1.0 - ty) + y_rc * ty
                zz = z0 * (1.0 - ty) + z1 * ty
                xx = BS.eval_greenhouse_side_x(yy, zz) - 0.002
                row.append(Vector((side * xx, yy, zz)))
            g_cp.append(row)
        objs.append(create_mesh_object(f"Body_Pillar_C_MPV_{tag}",
                                       build_grid_bmesh(g_cp, flange_depth=0.036, flange_dir=(-side, 0, 0)),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=48.0))
        # Тёмно-чёрная накладка стойки C (как на фото c06 & zafiraA_02!)
        g_cgl = []
        for iz in range(8):
            tz = iz / 7.0
            yc = -1.032 - 0.018 * tz
            _, zrt, _ = BS.eval_greenhouse_rail(yc)
            zz = (BS.eval_z_belt(yc) + 0.008) * (1.0 - tz) + (zrt - 0.020) * tz
            xx = BS.eval_greenhouse_side_x(yc, zz) + 0.001
            g_cgl.append([
                Vector((side * xx, yc + 0.034, zz)),
                Vector((side * xx, yc - 0.034, zz)),
                Vector((side * (xx - 0.006), yc - 0.034, zz)),
                Vector((side * (xx - 0.006), yc + 0.034, zz)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_GlossTrim_{tag}",
                                       build_grid_bmesh(g_cgl, closed_v=True),
                                       mat_name="gloss_black", col=col, parent=parent, smooth=False))

        # Стойка D Opel Zafira A (плавно закруглённая наклонная задняя стойка — фото c06!)
        g_dp = []
        for iz in range(14):
            tz = iz / 13.0
            y_fd = -1.845 * (1.0 - tz) + (-1.735) * tz
            y_rd = -2.012 * (1.0 - tz) + (-1.932) * tz
            _, zr_f, _ = BS.eval_greenhouse_rail(y_fd)
            z0 = (BS.eval_z_belt(y_fd) + 0.001) * (1.0 - tz) + (zr_f - 0.016) * tz
            _, zr_r, _ = BS.eval_greenhouse_rail(y_rd)
            z1 = (BS.eval_z_belt(y_rd) + 0.001) * (1.0 - tz) + (zr_r - 0.016) * tz
            row = []
            for iy in range(10):
                ty = iy / 9.0
                yy = y_fd * (1.0 - ty) + y_rd * ty
                zz = z0 * (1.0 - ty) + z1 * ty
                xx = BS.eval_greenhouse_side_x(yy, zz)
                row.append(Vector((side * xx, yy, zz)))
            g_dp.append(row)
        objs.append(create_mesh_object(f"Body_Pillar_D_Panel_{tag}",
                                       build_grid_bmesh(g_dp, flange_depth=0.044, flange_dir=(-side, 0, 0)),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=52.0))

        # Задняя закруглённая обводка D-стойки, смыкающаяся с проёмом 5-й двери (0 щелей!)
        g_dc = []
        for iz in range(12):
            tz = iz / 11.0
            z = 1.042 * (1.0 - tz) + 1.568 * tz
            x_tg = BS.eval_tailgate_width_x(z) + 0.004
            y_dp_edge = -2.012 * (1.0 - tz) + (-1.932) * tz
            x_dp = BS.eval_greenhouse_side_x(y_dp_edge, z)
            row_dc = []
            for iu in range(8):
                u = iu / 7.0
                x_m = x_tg + (x_dp - x_tg) * u
                y_m = BS.eval_rear_face_y(x_m, z) * (1.0 - u * 0.35) + y_dp_edge * (u * 0.35)
                row_dc.append(Vector((side * x_m, y_m, z)))
            if side < 0:
                row_dc.reverse()
            g_dc.append(row_dc)
        objs.append(create_mesh_object(f"Body_Pillar_D_RearWrap_{tag}",
                                       build_grid_bmesh(g_dc, flange_depth=0.028, flange_dir=(0, 1, 0)),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # Чёрный резиновый периметральный уплотнитель КРУПНОГО 3-го бокового окна (БЕЗ СТЕКЛА!)
        q_pts = []
        for k in range(10):
            t = k / 9.0
            yy = -1.072 * (1.0 - t) + (-1.838) * t
            zz = BS.eval_z_belt(yy) + 0.008
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 8):
            t = k / 7.0
            yy = -1.838 * (1.0 - t) + (-1.738) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = (BS.eval_z_belt(yy) + 0.008) * (1.0 - t) + (zrt - 0.020) * t
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 10):
            t = k / 9.0
            yy = -1.738 * (1.0 - t) + (-1.084) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = zrt - 0.020
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 7):
            t = k / 6.0
            yy = -1.084 * (1.0 - t) + (-1.072) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = (zrt - 0.020) * (1.0 - t) + (BS.eval_z_belt(yy) + 0.008) * t
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        objs.append(make_tube_along_points(f"QuarterWindow_Opening_Seal_{tag}", q_pts,
                                           radius=0.0075, segments=8, samples=len(q_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Нижние силовые стойки дверных проёмов A, B, C + скобы замков + уплотнители проёмов
        objs.append(make_box(f"Body_Pillar_A_Lower_Jamb_{tag}", size=(0.088, 0.092, 0.72),
                             location=(side * 0.758, S.Y_DOOR_F_FRONT + 0.015, 0.635), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Body_Pillar_B_Lower_{tag}", size=(0.088, 0.125, 0.74),
                             location=(side * 0.758, S.Y_B_PILLAR, 0.645), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        g_bp = []
        for iz in range(10):
            t = iz / 9.0
            z = 1.005 + t * (1.585 - 1.005)
            x_out = BS.eval_greenhouse_side_x(S.Y_B_PILLAR, z) - 0.012
            g_bp.append([
                Vector((side * x_out, S.Y_B_PILLAR + 0.044, z)),
                Vector((side * x_out, S.Y_B_PILLAR - 0.044, z)),
                Vector((side * (x_out - 0.062), S.Y_B_PILLAR - 0.040, z)),
                Vector((side * (x_out - 0.062), S.Y_B_PILLAR + 0.040, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_B_Upper_{tag}", build_grid_bmesh(g_bp, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent, smooth=False))

        objs.append(make_box(f"Body_Pillar_C_Lower_Jamb_{tag}", size=(0.086, 0.095, 0.74),
                             location=(side * 0.758, S.Y_DOOR_R_REAR - 0.028, 0.645), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))

        # Уплотнители дверных проёмов (утоплены внутрь проёма!)
        f_seal = [
            (side * 0.748,  0.83, 0.292), (side * 0.748,  0.83, 0.980),
            (side * 0.678,  0.83, 1.295), (side * 0.594,  0.39, 1.548),
            (side * 0.592, -0.04, 1.582), (side * 0.748, -0.04, 0.985),
            (side * 0.748, -0.04, 0.292), (side * 0.745,  0.40, 0.288),
        ]
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_seal,
                                           radius=0.0066, segments=8, samples=42, closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))
        r_seal = [
            (side * 0.748, -0.08, 0.292), (side * 0.748, -0.08, 0.988),
            (side * 0.592, -0.08, 1.584), (side * 0.588, -0.96, 1.580),
            (side * 0.748, -0.96, 1.002), (side * 0.748, -0.96, 0.298),
            (side * 0.745, -0.52, 0.288),
        ]
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Rear_{tag}", r_seal,
                                           radius=0.0066, segments=8, samples=42, closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        for (ys, zs, dtag) in [(S.Y_B_PILLAR + 0.048, 0.745, "Front"), (S.Y_DOOR_R_REAR + 0.015, 0.765, "Rear")]:
            objs.append(make_box(f"Door_Striker_Plate_{dtag}_{tag}", size=(0.008, 0.042, 0.066),
                                 location=(side * 0.796, ys, zs), bevel=0.002,
                                 mat_name="machined_steel", col=col, parent=parent))
            objs.append(make_box(f"Door_Striker_Loop_{dtag}_{tag}", size=(0.020, 0.010, 0.024),
                                 location=(side * 0.808, ys, zs), bevel=0.003,
                                 mat_name="chrome", col=col, parent=parent))

    # 4. Задний проём высокой 5-й двери Zafira A (уплотнитель, погрузочный порог и скоба замка!)
    tg_seal = []
    for k in range(9):
        x = -0.505 + 1.010 * k / 8.0
        tg_seal.append(Vector((x, -1.948, BS.eval_roof_z(x, -1.948) - 0.015)))
    for k in range(1, 10):
        t = k / 9.0
        z = 1.568 * (1.0 - t) + 0.568 * t
        x = BS.eval_tailgate_width_x(z) - 0.012
        y = BS.eval_rear_face_y(x, z) + 0.026
        tg_seal.append(Vector((x, y, z)))
    for k in range(1, 9):
        x = 0.580 - 1.160 * k / 8.0
        tg_seal.append(Vector((x, BS.eval_rear_face_y(x, 0.568) + 0.026, 0.568)))
    for k in range(1, 9):
        t = k / 8.0
        z = 0.568 * (1.0 - t) + 1.568 * t
        x = -(BS.eval_tailgate_width_x(z) - 0.012)
        y = BS.eval_rear_face_y(x, z) + 0.026
        tg_seal.append(Vector((x, y, z)))
    objs.append(make_tube_along_points("Tailgate_Opening_Seal", tg_seal, radius=0.0072, segments=8,
                                       samples=len(tg_seal), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    objs.append(make_box("Trunk_Rear_Valance_Panel", size=(1.14, 0.048, 0.24),
                         location=(0.0, -2.062, 0.425), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Trunk_Sill_Trim_Black", size=(1.12, 0.072, 0.022),
                         location=(0.0, -2.048, 0.560), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Trunk_Lock_Striker", size=(0.042, 0.018, 0.026),
                         location=(0.0, -2.072, 0.578), bevel=0.003,
                         mat_name="machined_steel", col=col, parent=parent))

    # 5. КРУГЛЫЙ ЛЮЧОК БЕНЗОБАКА на правом заднем крыле над аркой (фото c06!)
    y_fuel, z_fuel = -1.620, 0.855
    x_fuel = BS.eval_body_side_x(y_fuel, z_fuel, include_wheel_flare=False) + 0.0025
    objs.append(make_cylinder("Fuel_Filler_Flap_R", radius=0.072, depth=0.008, segments=32,
                              axis="X", location=(x_fuel, y_fuel, z_fuel), bevel=0.002,
                              mat_name="paint_casablanca_white", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Fuel_Filler_SeamRing_R", r_outer=0.075, r_inner=0.071, depth=0.007,
                                     segments=32, axis="X", location=(x_fuel - 0.001, y_fuel, z_fuel),
                                     mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Pocket_R", radius=0.064, depth=0.064, segments=24,
                              axis="X", location=(x_fuel - 0.036, y_fuel, z_fuel),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Cap_Diesel", radius=0.028, depth=0.056, segments=20,
                              axis="X", location=(x_fuel - 0.036, y_fuel, z_fuel), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=parent))

    return objs


# ============================================================================
# 6 ОТКРЫВАЕМЫХ ЭЛЕМЕНТОВ КУЗОВА OPEL ZAFIRA A (1999): 4 ДВЕРИ + КАПОТ + 5-Я ДВЕРЬ!
# ============================================================================

def _build_side_door(side, is_front, col, root_parent):
    """
    Строит одну из 4 дверей Opel Zafira A (1999):
    - Строго соблюдена нормаль дверных рамок ny_in, nz_in = (-tz_t / ln, ty_t / ln)
      и Door_Inner_MetalFrame на -side * 0.068 с flange_depth=0.012 для 0 mm BVH!
    - Чёрные защитные боковые молдинги (фото zafiraA_02 & c06!) и чёрные наружные ручки;
    - На задней двери — фирменный тонкий вертикальный чёрный импост заднего окна (фото c06!);
    - На передних дверях — окрашенные зеркала Opel и конформная деколь DriveSim.org!
    """
    side_tag = "L" if side < 0 else "R"
    pos_tag = "F" if is_front else "R"
    d_name = f"Door_{pos_tag}{side_tag}"

    if is_front:
        pivot = S.PIVOT_DOOR_FL if side < 0 else S.PIVOT_DOOR_FR
        y_f = S.Y_DOOR_F_FRONT - S.PANEL_GAP
        y_r = S.Y_B_PILLAR + S.PANEL_GAP * 0.5
    else:
        pivot = S.PIVOT_DOOR_RL if side < 0 else S.PIVOT_DOOR_RR
        y_f = S.Y_B_PILLAR - S.PANEL_GAP * 0.5
        y_r = S.Y_DOOR_R_REAR

    piv_emp = make_empty(f"{d_name}_Pivot", location=pivot, col=col, parent=root_parent, size=0.025)
    pv = Vector(pivot)
    objs = []

    # 1. Наружная филёнка двери (Z = 0.280..z_belt)
    ny, nz = 20, 14
    grid_outer, grid_inner = [], []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row_o, row_i = [], []
        for iy in range(ny):
            ty = iy / (ny - 1)
            z_b_est = 0.280 + tz * (1.028 - 0.280)
            if not is_front:
                dz_a = z_b_est - S.TIRE_RADIUS
                r_door_cut = S.ARCH_RADIUS_R + 0.014
                if abs(dz_a) < r_door_cut:
                    y_arch_cut = S.Y_REAR_AXLE + math.sqrt(max(0.0, r_door_cut ** 2 - dz_a * dz_a))
                    y_r_eff = max(y_r, y_arch_cut)
                else:
                    y_r_eff = y_r
            else:
                y_r_eff = y_r
            y = y_f * (1.0 - ty) + y_r_eff * ty
            z_belt = BS.eval_z_belt(y)
            z = 0.280 * (1.0 - tz) + z_belt * tz
            x_o = BS.eval_body_side_x(y, z, include_wheel_flare=True)
            row_o.append(Vector((side * x_o, y, z)) - pv)
            # Точное смещение на -side * 0.068 для 0 mm BVH-контакта с рамой и картой!
            row_i.append(Vector((side * x_o - side * 0.068, y, z)) - pv)
        grid_outer.append(row_o)
        grid_inner.append(row_i)

    outer_obj = create_mesh_object(f"{d_name}_Outer_Skin",
                                   build_grid_bmesh(grid_outer, flange_depth=0.024, flange_dir=(-side, 0, 0)),
                                   mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=50.0)
    add_subsurf(outer_obj, 1, 1)
    objs.append(outer_obj)

    # 2. Внутренняя штампованная металлическая рама двери Door_Inner_MetalFrame на -side * 0.068 с flange_depth=0.012!
    objs.append(create_mesh_object(f"{d_name}_Inner_MetalFrame",
                                   build_grid_bmesh(grid_inner, flange_depth=0.012, flange_dir=(side, 0, 0)),
                                   mat_name="paint_white_inner", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))

    bm_in = bmesh.new()
    in_verts = [[bm_in.verts.new(grid_inner[iz][iy]) for iy in range(ny)] for iz in range(nz)]
    out_edge_verts = [[bm_in.verts.new(Vector((grid_outer[iz][iy].x - side * 0.024, grid_outer[iz][iy].y, grid_outer[iz][iy].z)))
                       for iy in range(ny)] for iz in range(nz)]
    for iz in range(nz - 1):
        bm_in.faces.new((out_edge_verts[iz][0], out_edge_verts[iz + 1][0], in_verts[iz + 1][0], in_verts[iz][0]))
        bm_in.faces.new((out_edge_verts[iz][-1], in_verts[iz][-1], in_verts[iz + 1][-1], out_edge_verts[iz + 1][-1]))
    for iy in range(ny - 1):
        bm_in.faces.new((out_edge_verts[0][iy], in_verts[0][iy], in_verts[0][iy + 1], out_edge_verts[0][iy + 1]))
        bm_in.faces.new((out_edge_verts[-1][iy], out_edge_verts[-1][iy + 1], in_verts[-1][iy + 1], in_verts[-1][iy]))
    objs.append(create_mesh_object(f"{d_name}_Inner_Perimeter", bm_in, mat_name="paint_white_inner",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=42.0))

    g_car = [[Vector((grid_inner[iz][iy].x + side * 0.002, grid_inner[iz][iy].y, grid_inner[iz][iy].z))
              for iy in range(2, ny - 2)] for iz in range(2, nz - 2)]
    objs.append(create_mesh_object(f"{d_name}_Window_Carrier_Plate", build_grid_bmesh(g_car),
                                   mat_name="cast_aluminum", col=col, parent=piv_emp, smooth=True))

    y_mid_f = y_f - 0.015
    y_mid_r = (y_r + 0.015) if is_front else -0.920
    x_beam = side * (BS.eval_body_side_x(0.5 * (y_mid_f + y_mid_r), 0.54) - 0.044)
    objs.append(make_tube_along_points(
        f"{d_name}_Side_Impact_Beam",
        [Vector((x_beam, y_mid_f, 0.56)) - pv, Vector((x_beam, y_mid_r, 0.52)) - pv],
        radius=0.017, segments=12, samples=8, mat_name="forged_steel", col=col, parent=piv_emp
    ))

    # 3. МОНОЛИТНАЯ ЗАМКНУТАЯ П-ОБРАЗНАЯ ОКОННАЯ РАМА ДВЕРИ ZAFIRA A (нормали (-tz_t/ln, ty_t/ln)!)
    def _eval_frame_z_out(yy):
        _, zr, _ = BS.eval_greenhouse_rail(yy)
        return zr - 0.019

    outer_yz, inner_yz, is_gloss_seg = [], [], []
    if is_front:
        y_a0 = y_f - 0.002
        y_b0 = y_r + 0.003
        z_a_bot = BS.eval_z_belt(y_a0) + 0.006
        z_a_top = _eval_frame_z_out(y_a0)
        z_b_bot = BS.eval_z_belt(y_b0) + 0.006
        z_b_top = _eval_frame_z_out(y_b0)
        # Передняя вертикальная стойка вдоль форточки (снизу вверх)
        for k in range(8):
            t = k / 8.0
            outer_yz.append((y_a0, z_a_bot * (1.0 - t) + (z_a_top - 0.004) * t))
            inner_yz.append((y_a0 - 0.030, (z_a_bot + 0.008) * (1.0 - t) + (z_a_top - 0.025) * t))
            is_gloss_seg.append(True)
        # Верхняя дуга вдоль A-стойки и крыши до B-стойки
        n_top = 20
        raw_out = [(y_a0 * (1.0 - k / (n_top - 1)) + y_b0 * (k / (n_top - 1)),
                    _eval_frame_z_out(y_a0 * (1.0 - k / (n_top - 1)) + y_b0 * (k / (n_top - 1))))
                   for k in range(n_top)]
        for k in range(n_top):
            yo, zo = raw_out[k]
            yp, zp = raw_out[max(0, k - 1)]
            yn, zn = raw_out[min(n_top - 1, k + 1)]
            ty_t, tz_t = yn - yp, zn - zp
            ln = max(1e-5, math.hypot(ty_t, tz_t))
            ny_in, nz_in = (-tz_t / ln, ty_t / ln)
            w_fr = 0.027
            yi = max(min(yo + ny_in * w_fr, y_a0 - 0.030), y_b0 + 0.042)
            zi = max(zo + nz_in * w_fr, BS.eval_z_belt(yi) + 0.016)
            if k == 0:
                yi, zi = y_a0 - 0.030, z_a_top - 0.025
            elif k == n_top - 1:
                yi, zi = y_b0 + 0.042, z_b_top - 0.027
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_gloss_seg.append(False)
        # Задняя вертикальная стойка вдоль B-стойки (сверху вниз)
        for k in range(1, 11):
            t = k / 10.0
            outer_yz.append((y_b0, (z_b_top - 0.004) * (1.0 - t) + z_b_bot * t))
            inner_yz.append((y_b0 + 0.042, (z_b_top - 0.027) * (1.0 - t) + (z_b_bot + 0.006) * t))
            is_gloss_seg.append(True)
    else:
        y_b0 = y_f - 0.003
        y_c0 = y_r + 0.003
        z_b_bot, z_b_top = BS.eval_z_belt(y_b0) + 0.006, _eval_frame_z_out(y_b0)
        z_c_bot, z_c_top = BS.eval_z_belt(y_c0) + 0.006, _eval_frame_z_out(y_c0)
        for k in range(10):
            t = k / 10.0
            outer_yz.append((y_b0, z_b_bot * (1.0 - t) + (z_b_top - 0.004) * t))
            inner_yz.append((y_b0 - 0.042, (z_b_bot + 0.006) * (1.0 - t) + (z_b_top - 0.027) * t))
            is_gloss_seg.append(True)
        n_roof = 18
        raw_out = [(y_b0 * (1.0 - k / (n_roof - 1)) + y_c0 * (k / (n_roof - 1)),
                    _eval_frame_z_out(y_b0 * (1.0 - k / (n_roof - 1)) + y_c0 * (k / (n_roof - 1))))
                   for k in range(n_roof)]
        for k in range(n_roof):
            yo, zo = raw_out[k]
            yp, zp = raw_out[max(0, k - 1)]
            yn, zn = raw_out[min(n_roof - 1, k + 1)]
            ty_t, tz_t = yn - yp, zn - zp
            ln = max(1e-5, math.hypot(ty_t, tz_t))
            ny_in, nz_in = (-tz_t / ln, ty_t / ln)
            w_fr = 0.027
            yi = max(y_c0 + 0.036, min(y_b0 - 0.042, yo + ny_in * w_fr))
            zi = zo + nz_in * w_fr
            if k == 0:
                yi, zi = y_b0 - 0.042, z_b_top - 0.027
            elif k == n_roof - 1:
                yi, zi = y_c0 + 0.036, z_c_top - 0.027
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_gloss_seg.append(False)
        for k in range(1, 11):
            t = k / 10.0
            yo = y_c0 - 0.015 * (1.0 - t)
            outer_yz.append((yo, (z_c_top - 0.004) * (1.0 - t) + z_c_bot * t))
            inner_yz.append((yo + 0.036, (z_c_top - 0.027) * (1.0 - t) + (z_c_bot + 0.006) * t))
            is_gloss_seg.append(True)

    bm_wf = bmesh.new()
    wf_rings = []
    n_wf = len(outer_yz)
    for k in range(n_wf):
        yo, zo = outer_yz[k]
        yi, zi = inner_yz[k]
        xo = BS.eval_greenhouse_side_x(yo, zo) - 0.004
        xi = BS.eval_greenhouse_side_x(yi, zi) - 0.004
        dx_gl = 0.003 if is_gloss_seg[k] else 0.0
        sec = [
            Vector((side * (xo + dx_gl),         yo, zo)) - pv,
            Vector((side * (xi + dx_gl + 0.001), yi, zi)) - pv,
            Vector((side * (xi - 0.005),         yi, zi)) - pv,
            Vector((side * (xi - 0.024),         yi, zi)) - pv,
            Vector((side * (xo - 0.026),         yo, zo)) - pv,
            Vector((side * (xo - 0.010),         yo, zo)) - pv,
        ]
        wf_rings.append([bm_wf.verts.new(p) for p in sec])
    for k in range(n_wf - 1):
        gl_face = is_gloss_seg[k] and is_gloss_seg[k + 1]
        for j in range(6):
            j2 = (j + 1) % 6
            f = bm_wf.faces.new((wf_rings[k][j], wf_rings[k + 1][j], wf_rings[k + 1][j2], wf_rings[k][j2]))
            f.material_index = 1 if (gl_face and j in (0, 1, 5)) else 0
    bm_wf.faces.new(tuple(wf_rings[0]))
    bm_wf.faces.new(tuple(reversed(wf_rings[-1])))
    bmesh.ops.recalc_face_normals(bm_wf, faces=bm_wf.faces)
    m_wf = bpy.data.meshes.new(f"{d_name}_Window_Frame")
    bm_wf.to_mesh(m_wf)
    bm_wf.free()
    set_smooth(m_wf)
    wf_o = bpy.data.objects.new(f"{d_name}_Window_Frame", m_wf)
    wf_o.data.materials.append(get_material("paint_casablanca_white"))
    wf_o.data.materials.append(get_material("gloss_black"))
    col.objects.link(wf_o)
    wf_o.parent = piv_emp
    es_wf = wf_o.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es_wf.split_angle = math.radians(42.0)
    objs.append(wf_o)

    # Тонкий вертикальный чёрный импост на задней двери Zafira A (как на фото c06 & zafiraA_02!)
    if not is_front:
        y_mul = y_r + 0.145
        z_m0 = BS.eval_z_belt(y_mul) + 0.004
        z_m1 = _eval_frame_z_out(y_mul) - 0.018
        g_mul = []
        for iz in range(8):
            tz = iz / 7.0
            ym = y_mul - 0.012 * tz
            zm = z_m0 * (1.0 - tz) + z_m1 * tz
            xm = BS.eval_greenhouse_side_x(ym, zm) - 0.004
            g_mul.append([
                Vector((side * (xm + 0.001), ym + 0.012, zm)) - pv,
                Vector((side * (xm + 0.001), ym - 0.012, zm)) - pv,
                Vector((side * (xm - 0.018), ym - 0.012, zm)) - pv,
                Vector((side * (xm - 0.018), ym + 0.012, zm)) - pv,
            ])
        objs.append(create_mesh_object(f"{d_name}_RearWindow_Mullion", build_grid_bmesh(g_mul, closed_v=True),
                                       mat_name="gloss_black", col=col, parent=piv_emp, smooth=False))

    # Внутренний бархатный чёрный жёлоб-уплотнитель окна
    g_ch = []
    for k in range(n_wf):
        yo, zo = outer_yz[k]
        yi, zi = inner_yz[k]
        xi = BS.eval_greenhouse_side_x(yi, zi) - 0.004
        dy_i, dz_i = yi - yo, zi - zo
        ln_i = max(1e-5, math.hypot(dy_i, dz_i))
        yn, zn = yi + (dy_i / ln_i) * 0.0055, zi + (dz_i / ln_i) * 0.0055
        g_ch.append([
            Vector((side * (xi - 0.002), yi, zi)) - pv,
            Vector((side * (xi - 0.003), yn, zn)) - pv,
            Vector((side * (xi - 0.015), yn, zn)) - pv,
            Vector((side * (xi - 0.015), yi, zi)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Window_RunChannel", build_grid_bmesh(g_ch, closed_v=True),
                                   mat_name="rubber_black", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    # Нижний подоконный резиновый водосъёмник
    y_sf, y_sr = y_f - 0.004, y_r + 0.003
    g_bsl = []
    for k in range(16):
        t = k / 15.0
        yy = y_sf * (1.0 - t) + y_sr * t
        zb, xb = BS.eval_z_belt(yy), BS.eval_x_belt(yy)
        g_bsl.append([
            Vector((side * (xb + 0.002), yy, zb + 0.001)) - pv,
            Vector((side * (xb + 0.002), yy, zb + 0.015)) - pv,
            Vector((side * (xb - 0.024), yy, zb + 0.015)) - pv,
            Vector((side * (xb - 0.024), yy, zb + 0.001)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Belt_RubberSeal", build_grid_bmesh(g_bsl, closed_v=True),
                                   mat_name="rubber_black", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))

    # 4. Крупная конформная виниловая надпись "DriveSim.org" на ОБЕИХ ПЕРЕДНИХ ДВЕРЯХ!
    if is_front:
        nu_d, nv_d = 18, 6
        u_fd = [k / (nu_d - 1) for k in range(nu_d)]
        v_fd = [k / (nv_d - 1) for k in range(nv_d)]
        g_dec = []
        for v in v_fd:
            zz = 0.590 + v * (0.775 - 0.590)
            row = []
            for u in u_fd:
                yy = (0.78 - u * 0.72) if side < 0 else (0.06 + u * 0.72)
                xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0026
                row.append(Vector((side * xx, yy, zz)) - pv)
            g_dec.append(row)
        objs.append(make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec, u_fd, v_fd,
                                         "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 5. ФИРМЕННЫЙ ЧЁРНЫЙ БОКОВОЙ ЗАЩИТНЫЙ МОЛДИНГ OPEL ZAFIRA A (фото zafiraA_02 & c06!)
    y_ms = y_f - 0.006
    y_me = (y_r + 0.006) if is_front else max(y_r + 0.006, S.Y_REAR_AXLE + S.ARCH_RADIUS_R + 0.016)
    g_dm = []
    for z_m, prot in [(0.456, -0.003), (0.460, 0.015), (0.512, 0.015), (0.516, -0.003)]:
        row = []
        for iy in range(14):
            y = y_ms + (y_me - y_ms) * iy / 13.0
            xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
            row.append(Vector((side * xm, y, z_m)) - pv)
        g_dm.append(row)
    objs.append(create_mesh_object(f"{d_name}_BlackRubStrip", build_grid_bmesh(g_dm),
                                   mat_name="trim_black_matte", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    # 6. КЛАССИЧЕСКИЕ МАТОВО-ЧЁРНЫЕ НАРУЖНЫЕ РУЧКИ ДВЕРЕЙ OPEL ZAFIRA A (фото zafiraA_02 & c06!)
    y_h = 0.085 if is_front else -0.800
    z_h = 0.848 if is_front else 0.862
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    # Утопленная рамка-чашка под прямоугольную ручку Opel
    objs.append(make_box(f"{d_name}_Handle_Backing", size=(0.018, 0.145, 0.056),
                         location=Vector((side * (x_h + 0.002), y_h, z_h)) - pv,
                         bevel=0.008, mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Exterior_HandleFlap", size=(0.016, 0.106, 0.032),
                         location=Vector((side * (x_h + 0.012), y_h + 0.006, z_h + 0.004)) - pv,
                         bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
    if is_front and side < 0:
        objs.append(make_cylinder(f"{d_name}_Key_Cylinder", radius=0.0055, depth=0.005, segments=16,
                                  axis="X", location=Vector((side * (x_h + 0.012), y_h - 0.054, z_h)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))

    # 7. Наружные зеркала Opel Zafira A (окрашенный обтекаемый корпус на чёрном треугольнике за форточкой — фото zafiraA_02!)
    if is_front:
        y_mir, z_mir = 0.805, 1.028
        x_mb = BS.eval_greenhouse_side_x(y_mir, z_mir)
        objs.append(make_box(f"{d_name}_Mirror_Sail", size=(0.022, 0.110, 0.084),
                             location=Vector((side * (x_mb - 0.004), y_mir + 0.006, z_mir - 0.008)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"{d_name}_Mirror_Arm", size=(0.054, 0.044, 0.026),
                             location=Vector((side * (x_mb + 0.025), y_mir - 0.010, z_mir - 0.006)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        mir_loc = Vector((side * (x_mb + 0.112), y_mir - 0.024, z_mir + 0.012)) - pv
        g_mir = []
        n_ring = 28
        rings = [
            ( 0.056, 0.009, 0.007), ( 0.044, 0.050, 0.036),
            ( 0.022, 0.078, 0.052), (-0.002, 0.088, 0.058),
            (-0.025, 0.088, 0.056), (-0.029, 0.084, 0.053),
            (-0.028, 0.076, 0.048), (-0.018, 0.072, 0.044),
            (-0.015, 0.006, 0.005),
        ]
        for yy, rx, rz in rings:
            row = []
            for k in range(n_ring):
                a = 2.0 * math.pi * k / n_ring
                ca, sa = math.cos(a), math.sin(a)
                sx = math.copysign(abs(ca) ** 0.80, ca) * rx
                sz = math.copysign(abs(sa) ** 0.80, sa) * rz
                t_out = max(0.0, (sx * side + rx) / max(2.0 * rx, 0.01))
                sz *= (1.0 - 0.14 * (t_out ** 1.5))
                row.append(Vector((sx, yy, sz)))
            g_mir.append(row)
        mir_o = create_mesh_object(f"{d_name}_Mirror_Housing", build_grid_bmesh(g_mir, closed_v=True),
                                   mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=None,
                                   location=mir_loc, rotation=(0.0, 0.0, side * 0.12))
        add_subsurf(mir_o, 1, 2)
        objs.append(mir_o)

        def _make_se_plate(pname, rx_p, rz_p, yf, yb, mat_nm):
            gp = []
            for yy, sc in [(yf, 0.05), (yf, 1.0), (yb, 1.0), (yb, 0.05)]:
                row = []
                for k in range(n_ring):
                    a = 2.0 * math.pi * k / n_ring
                    ca, sa = math.cos(a), math.sin(a)
                    sx = math.copysign(abs(ca) ** 0.80, ca) * rx_p * sc
                    sz = math.copysign(abs(sa) ** 0.80, sa) * rz_p * sc
                    t_out = max(0.0, (sx * side + rx_p) / max(2.0 * rx_p, 0.01))
                    sz *= (1.0 - 0.14 * (t_out ** 1.5))
                    row.append(Vector((sx, yy, sz)))
                gp.append(row)
            return create_mesh_object(pname, build_grid_bmesh(gp, closed_v=True), mat_name=mat_nm,
                                      col=col, parent=piv_emp, smooth=True, edge_split_deg=40.0,
                                      location=mir_loc, rotation=(0.0, 0.0, side * 0.12))

        objs.append(_make_se_plate(f"{d_name}_Mirror_FrameInner", 0.066, 0.040, -0.0225, -0.0255, "trim_black_matte"))
        objs.append(_make_se_plate(f"{d_name}_Mirror_Glass",      0.062, 0.037, -0.0258, -0.0278, "mirror_chrome"))

    # 8. Кованые петли, гофра проводки, ограничитель и замок двери
    for hz in [0.435, 0.790]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.048, 0.042, 0.054),
                             location=Vector((side * 0.788, y_f - 0.004, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.006, depth=0.060,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.796, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.015, depth=0.110, segments=14,
                              axis="Y", location=Vector((side * 0.766, y_f + 0.018, 0.660)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Check_Strap", size=(0.036, 0.095, 0.022),
                         location=Vector((side * 0.780, y_f + 0.012, 0.585)) - pv, bevel=0.003,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    y_latch = (y_r + 0.012) if is_front else (S.Y_DOOR_R_REAR + 0.018)
    z_latch = 0.745 if is_front else 0.765
    x_latch = BS.eval_body_side_x(y_latch, z_latch, include_wheel_flare=False) - 0.034
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.026, 0.018, 0.082),
                         location=Vector((side * x_latch, y_latch, z_latch)) - pv, bevel=0.003,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_hood(col, root_parent):
    """
    Короткий крутой капот Opel Zafira A (1999, в стиле Astra G — фото zafiraA_02 & zafiraA_01):
    - плавно спадает от Y = 1.268 до Y_GRILLE_TOP = 2.065 с мягким центральным ребром Opel;
    - передние углы аккуратно подрезаны ровно по верхней кромке фар (0 торчащих углов!);
    - конформная деколь DriveSim.org + внутренний каркас, шумоизоляция, форсунки, замок и газовый упор!
    """
    pv = Vector(S.PIVOT_HOOD)
    piv_emp = make_empty("Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=root_parent, size=0.03)
    objs = []

    nx, ny = 34, 22
    y_start = S.Y_COWL + 0.018
    grid_h = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            y_est = y_start + (S.Y_GRILLE_TOP - y_start) * ty
            x = u * BS.eval_hood_seam_x(y_est)
            y_front_x = BS.eval_hood_front_y(x)
            y = y_start + (y_front_x - y_start) * ty
            z = BS.eval_hood_z(x, y)
            row.append(Vector((x, y, z)) - pv)
        grid_h.append(row)

    hood_obj = create_mesh_object("Hood_Outer_Skin",
                                  build_grid_bmesh(grid_h, flange_depth=0.016, flange_dir=(0, 0, -1)),
                                  mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                  smooth=True, edge_split_deg=50.0)
    add_subsurf(hood_obj, 1, 1)
    objs.append(hood_obj)

    # Крупная конформная виниловая надпись "DriveSim.org" на капоте Opel Zafira A!
    nu_hd, nv_hd = 18, 8
    u_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec = []
    for v in v_hd:
        yy = 1.945 - v * (1.945 - 1.690)
        row = []
        for u in u_hd:
            xx = 0.36 - u * 0.72
            zz = BS.eval_hood_z(xx, yy) + 0.0032
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec.append(row)
    objs.append(make_conformal_decal("Hood_Decal_DriveSim", g_dec, u_hd, v_hd,
                                     "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # Внутренний каркас жёсткости + войлочный мат шумоизоляции дизеля
    grid_hi = []
    for iy in range(12):
        ty = iy / 11.0
        y = (y_start + 0.03) + (1.98 - y_start) * ty
        x_lim = BS.eval_hood_seam_x(y) - 0.045
        row = []
        for ix in range(16):
            u = -1.0 + 2.0 * ix / 15.0
            x = u * x_lim
            z = BS.eval_hood_z(x, y) - 0.022
            if not ((iy in (0, 1, 5, 6, 10, 11)) or (ix in (0, 1, 7, 8, 14, 15))):
                z += 0.011
            row.append(Vector((x, y, z)) - pv)
        grid_hi.append(row)
    objs.append(create_mesh_object("Hood_Inner_Reinforcement", build_grid_bmesh(grid_hi),
                                   mat_name="paint_white_inner", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))

    g_ins = []
    for iy in range(8):
        y = 1.36 + (1.89 - 1.36) * iy / 7.0
        row = [Vector((-0.48 + 0.96 * ix / 9.0, y, BS.eval_hood_z(-0.48 + 0.96 * ix / 9.0, y) - 0.025)) - pv
               for ix in range(10)]
        g_ins.append(row)
    ins_o = create_mesh_object("Hood_Insulation_Pad", build_grid_bmesh(g_ins),
                               mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True)
    add_solidify(ins_o, thickness=0.008, offset=-1.0)
    objs.append(ins_o)

    # Замок, петли, форсунки омывателя, газовый упор
    objs.append(make_box("Hood_Striker_Plate", size=(0.096, 0.038, 0.010),
                         location=Vector((0.0, 1.985, 0.728)) - pv, bevel=0.002,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_Striker_Hook", radius=0.0055, depth=0.036, segments=12,
                              axis="Z", location=Vector((0.0, 1.985, 0.708)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.018, 0.125, 0.026),
                             location=Vector((side * 0.630, 1.335, 0.955)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.022, 0.030, 0.010),
                             location=Vector((side * 0.28, 1.325, BS.eval_hood_z(0.28, 1.325) + 0.003)) - pv, bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_GasStrut_Body", radius=0.009, depth=0.22, segments=14,
                              axis="Y", location=Vector((-0.620, 1.54, 0.875)) - pv,
                              rotation=(-0.34, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_GasStrut_Rod", radius=0.0042, depth=0.18, segments=12,
                              axis="Y", location=Vector((-0.620, 1.68, 0.875 - 0.14 * math.sin(0.34))) - pv,
                              rotation=(-0.34, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))
    objs.append(make_box("Hood_GasStrut_Bracket", size=(0.024, 0.036, 0.044),
                         location=Vector((-0.620, 1.44, 0.910)) - pv, bevel=0.003,
                         mat_name="paint_white_inner", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_tailgate_zafira(col, root_parent):
    """
    ШИРОКАЯ 5-Я ДВЕРЬ OPEL ZAFIRA A (1999 Original Shape, фото c06_Opel_Zafira_rear_20071002.jpg):
    - пивот наверху у крыши (Y = -1.933, Z = 1.592), открывается ВВЕРХ на 2 газовых упорах!
    - чистая окрашенная нижняя панель Casablancaweiß с ГЛУБОКОЙ ТРАПЕЦИЕВИДНОЙ НИШЕЙ НОМЕРА GG ZA 199;
    - 3D-эмблема Opel Blitz ровно по центру под задним окном (Z = 0.985 — фото c06!);
    - кнопка-личинка открывания багажника прямо над номером;
    - 3D-шильдики ZAFIRA (слева) и 2.0 DTI 16V (справа) из хрома;
    - нижняя чёрная защитная накладка по кромке 5-й двери над бампером (фото c06!);
    - крупное открытое заднее окно (БЕЗ стекла!) с уплотнителем, 3-м стоп-сигналом и горизонтальным дворником!
    """
    pv = Vector(S.PIVOT_TAILGATE)
    piv_emp = make_empty("Tailgate_Pivot", location=S.PIVOT_TAILGATE, col=col, parent=root_parent, size=0.03)
    objs = []

    # 1. Нижняя окрашенная панель 5-й двери (Z = 0.560..1.058) с глубокой трапециевидной нишей номера (фото c06!)
    nx, nz_l = 30, 18
    grid_low = []
    for iz in range(nz_l):
        tz = iz / (nz_l - 1)
        z = 0.560 + tz * (1.058 - 0.560)
        x_lim = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            y = BS.eval_rear_face_y(x, z)
            # Глубокая трапециевидная ниша номера Zafira A (Z = 0.722..0.905, шире наверху чем снизу!)
            if 0.720 < z < 0.908:
                tz_p = (z - 0.720) / (0.908 - 0.720)
                xw_pocket = 0.295 + 0.042 * tz_p  # трапеция: снизу ±0.295, сверху ±0.337!
                if abs(x) < xw_pocket:
                    hf = min(1.0, (xw_pocket - abs(x)) / 0.022)
                    vf = min(1.0, min(z - 0.720, 0.908 - z) / 0.018)
                    y += 0.032 * hf * vf
            row.append(Vector((x, y, z)) - pv)
        grid_low.append(row)
    tg_low = create_mesh_object("Tailgate_Lower_OuterSkin",
                                build_grid_bmesh(grid_low, flange_depth=0.036, flange_dir=(0, 1, 0)),
                                mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=None)
    add_subsurf(tg_low, 1, 2)
    objs.append(tg_low)

    # Нижняя чёрная защитная полоса 5-й двери (продолжает чёрный молдинг бампера — фото c06!)
    g_tstrip = []
    for (zs, dy_s) in [(0.562, 0.002), (0.566, -0.007), (0.602, -0.007), (0.606, 0.002)]:
        row = []
        x_lim = BS.eval_tailgate_width_x(zs) - S.PANEL_GAP - 0.004
        for ix in range(18):
            x = -x_lim + 2.0 * x_lim * ix / 17.0
            row.append(Vector((x, BS.eval_rear_face_y(x, zs) + dy_s, zs)) - pv)
        g_tstrip.append(row)
    objs.append(create_mesh_object("Tailgate_Lower_BlackStrip", build_grid_bmesh(g_tstrip),
                                   mat_name="trim_black_matte", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=44.0))

    # Внутренняя тёмно-серая обшивка 5-й двери + замок
    g_ti = [[p + Vector((0.0, 0.044, 0.0)) for p in row[2:-2:2]] for row in grid_low[1:-1:2]]
    objs.append(create_mesh_object("Tailgate_Inner_TrimPanel", build_grid_bmesh(g_ti),
                                   mat_name="interior_grey_plastic", col=col, parent=piv_emp, smooth=True))
    objs.append(make_box("Tailgate_Latch_Mechanism", size=(0.076, 0.040, 0.046),
                         location=Vector((0.0, -2.095, 0.590)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    # 2. Задний евро-номер GG ZA 199 в глубокой трапециевидной нише + 4-сторонняя рамка DriveSim.org + кнопка замка!
    z_pl_c = 0.806
    y_pl_c = BS.eval_rear_face_y(0.0, z_pl_c) + 0.022
    dy_pl_s = BS.eval_rear_face_y(0.0, z_pl_c + 0.05) - BS.eval_rear_face_y(0.0, z_pl_c - 0.05)
    tilt_pl = -math.atan2(dy_pl_s, 0.10)
    rpl_piv = make_empty("Rear_License_Plate_Pivot", location=Vector((0.0, y_pl_c, z_pl_c)) - pv,
                         rotation=(tilt_pl, 0.0, 0.0), col=col, parent=piv_emp, size=0.02)
    objs.append(make_box("Rear_License_Plate_Backing", size=(0.532, 0.012, 0.132),
                         location=(0.0, 0.005, -0.005), bevel=0.0015,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    objs.append(make_box("Rear_License_Plate_RimTop", size=(0.534, 0.009, 0.008),
                         location=(0.0, -0.002, 0.059), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    objs.append(make_box("Rear_License_Plate_RimL", size=(0.008, 0.009, 0.132),
                         location=(-0.264, -0.002, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    objs.append(make_box("Rear_License_Plate_RimR", size=(0.008, 0.009, 0.132),
                         location=( 0.264, -0.002, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    objs.append(make_box("Rear_License_Plate_RimBot", size=(0.534, 0.009, 0.019),
                         location=(0.0, -0.002, -0.064), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    g_hbot = [
        [Vector((-0.255, -0.0068, -0.0725)), Vector((0.255, -0.0068, -0.0725))],
        [Vector((-0.255, -0.0068, -0.0555)), Vector((0.255, -0.0068, -0.0555))],
    ]
    objs.append(make_conformal_decal("Rear_PlateHolder_Text", g_hbot, [0.0, 1.0], [0.0, 1.0],
                                     "plate_holder_drivesim", col=col, parent=rpl_piv, flip_normal=False))
    pl_obj = make_box("Rear_License_Plate", size=(0.520, 0.004, 0.112),
                      location=(0.0, -0.0025, 0.0), bevel=0.001,
                      mat_name="license_plate", col=col, parent=rpl_piv)
    assign_planar_uv(pl_obj.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(pl_obj)
    for x_sc, stag in [(-0.205, "L"), (0.205, "R")]:
        objs.append(make_cylinder(f"Rear_License_Plate_Bolt_{stag}", radius=0.0032, depth=0.003,
                                  segments=12, axis="Y", location=(x_sc, -0.0052, 0.0),
                                  mat_name="chrome", col=col, parent=rpl_piv))
        objs.append(make_box(f"Tailgate_PlateLight_Housing_{stag}", size=(0.058, 0.022, 0.014),
                             location=(x_sc * 0.65, -0.008, 0.088), bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=rpl_piv))

    # Кнопка-личинка открывания 5-й двери Opel Zafira A прямо над номером (фото c06!)
    z_btn = 0.902
    y_btn = BS.eval_rear_face_y(0.0, z_btn)
    objs.append(make_cylinder("Tailgate_ReleaseButton_Bezel", radius=0.018, depth=0.016, segments=22,
                              axis="Y", location=Vector((0.0, y_btn + 0.002, z_btn)) - pv,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_cylinder("Tailgate_ReleaseButton_Chrome", radius=0.011, depth=0.012, segments=18,
                              axis="Y", location=Vector((0.0, y_btn - 0.004, z_btn)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))

    # 3. 3D-ЭМБЛЕМА OPEL BLITZ ПО ЦЕНТРУ 5-Й ДВЕРИ (под задним окном — фото c06!)
    z_op = 0.985
    y_op = BS.eval_rear_face_y(0.0, z_op) - 0.004
    dy_op = BS.eval_rear_face_y(0.0, z_op + 0.05) - BS.eval_rear_face_y(0.0, z_op - 0.05)
    tilt_op = -math.atan2(dy_op, 0.10)
    _, op_objs = make_opel_blitz_emblem(
        "Tailgate_Opel_Blitz", radius=0.044, depth=0.009, axis="Y", face_sign=-1.0,
        location=Vector((0.0, y_op, z_op)) - pv, rotation=(tilt_op, 0.0, 0.0),
        col=col, parent=piv_emp, with_backing=True, backing_mat="gloss_black"
    )
    objs.extend(op_objs)

    # 4. Настоящие 3D-шильдики ZAFIRA (слева) и 2.0 DTI 16V (справа) — хром, в Mesh при сборке!
    def make_3d_badge(bname, text_str, x_w, z_w, mat_nm, size=0.028):
        y_c = BS.eval_rear_face_y(x_w, z_w)
        dy_dx = (BS.eval_rear_face_y(x_w + 0.04, z_w) - BS.eval_rear_face_y(x_w - 0.04, z_w)) / 0.08
        dy_dz = (BS.eval_rear_face_y(x_w, z_w + 0.04) - BS.eval_rear_face_y(x_w, z_w - 0.04)) / 0.08
        fc = bpy.data.curves.new(bname + "_Curve", "FONT")
        fc.body = text_str
        fc.size = size
        fc.extrude = 0.0028
        fc.bevel_depth = 0.0005
        fc.align_x = "CENTER"
        fc.align_y = "CENTER"
        fo = bpy.data.objects.new(bname, fc)
        fo.location = Vector((x_w, y_c - 0.0055, z_w)) - pv
        fo.rotation_euler = (math.pi / 2.0 + math.atan(dy_dz), 0.0, math.atan(dy_dx))
        fo.data.materials.append(get_material(mat_nm))
        col.objects.link(fo)
        fo.parent = piv_emp
        return fo

    objs.append(make_3d_badge("Badge_ZAFIRA_3D",    "ZAFIRA",      -0.445, 0.678, "chrome", size=0.029))
    objs.append(make_3d_badge("Badge_20DTI16V_3D",  "2.0 DTI 16V",  0.415, 0.678, "chrome", size=0.024))

    # 5. Верхняя высокая П-образная рама 5-й двери вокруг крупного заднего окна (БЕЗ СТЕКЛА!)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_ts = []
        for iz in range(12):
            tz = iz / 11.0
            z = 1.054 + tz * (1.584 - 1.054)
            x_out = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
            x_in = x_out - 0.068
            y_o = BS.eval_rear_face_y(x_out, z)
            y_i = BS.eval_rear_face_y(x_in, z)
            g_ts.append([
                Vector((side * x_out, y_o, z)) - pv,
                Vector((side * x_in,  y_i, z)) - pv,
                Vector((side * x_in,  y_i + 0.036, z)) - pv,
                Vector((side * x_out, y_o + 0.038, z)) - pv,
            ])
        objs.append(create_mesh_object(f"Tailgate_WindowFrame_Side_{tag}",
                                       build_grid_bmesh(g_ts, closed_v=True),
                                       mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                       smooth=True, edge_split_deg=45.0))

    # Верхняя перекладина 5-й двери + интегрированный спойлер с 3-м стоп-сигналом
    g_sp = []
    for iz, (z_sp, dy_sp) in enumerate([(1.522, 0.0), (1.576, -0.018), (1.592, 0.014), (1.584, 0.052), (1.526, 0.036)]):
        x_lim = BS.eval_tailgate_width_x(min(z_sp, 1.588)) - S.PANEL_GAP
        row = []
        for ix in range(16):
            u = -1.0 + 2.0 * ix / 15.0
            x = u * x_lim
            y = BS.eval_rear_face_y(x, min(z_sp, 1.588)) + dy_sp
            z_cur = z_sp + 0.012 * (1.0 - u * u) if iz in (1, 2) else z_sp
            row.append(Vector((x, y, z_cur)) - pv)
        g_sp.append(row)
    objs.append(create_mesh_object("Tailgate_Upper_Header", build_grid_bmesh(g_sp, closed_u=True),
                                   mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=48.0))
    objs.append(make_box("Tailgate_Third_BrakeLight", size=(0.28, 0.018, 0.022),
                         location=Vector((0.0, BS.eval_rear_face_y(0.0, 1.564) - 0.011, 1.560)) - pv,
                         bevel=0.004, mat_name="badge_red", col=col, parent=piv_emp))

    # Чёрный периметральный уплотнитель открытого заднего окна (БЕЗ СТЕКЛА!)
    rw_pts = []
    for k in range(8):
        x = -0.48 + 0.96 * k / 7.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 1.062) + 0.004, 1.062)) - pv)
    for k in range(1, 8):
        t = k / 7.0
        z = 1.062 + t * (1.522 - 1.062)
        x = BS.eval_tailgate_width_x(z) - 0.072
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.004, z)) - pv)
    for k in range(1, 8):
        x = 0.44 - 0.88 * k / 7.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 1.522) + 0.004, 1.522)) - pv)
    for k in range(1, 7):
        t = k / 6.0
        z = 1.522 - t * (1.522 - 1.062)
        x = -(BS.eval_tailgate_width_x(z) - 0.072)
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.004, z)) - pv)
    objs.append(make_tube_along_points("Tailgate_RearWindow_Seal", rw_pts, radius=0.007, segments=8,
                                       samples=len(rw_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=piv_emp))

    # Задний дворник Zafira A (лежит горизонтально у нижней кромки заднего окна — фото c06!)
    y_rw_p = BS.eval_rear_face_y(-0.08, 1.068)
    objs.append(make_cylinder("Tailgate_Wiper_Spindle", radius=0.012, depth=0.024, segments=14,
                              axis="Y", location=Vector((-0.08, y_rw_p - 0.008, 1.068)) - pv,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_tube_along_points(
        "Tailgate_Wiper_Arm",
        [Vector((-0.08, y_rw_p - 0.018, 1.068)) - pv, Vector((0.26, y_rw_p - 0.016, 1.078)) - pv],
        radius=0.0062, segments=8, samples=8, mat_name="trim_black_matte", col=col, parent=piv_emp
    ))
    objs.append(make_tube_along_points(
        "Tailgate_Wiper_Blade",
        [Vector((0.06, y_rw_p - 0.012, 1.074)) - pv, Vector((0.36, y_rw_p - 0.010, 1.082)) - pv],
        radius=0.0065, segments=6, samples=6, mat_name="rubber_black", col=col, parent=piv_emp
    ))

    # Два газовых упора 5-й двери
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"Tailgate_GasStrut_Body_{tag}", radius=0.009, depth=0.26, segments=12,
                                  axis="Z", location=Vector((side * 0.520, -1.995, 1.38)) - pv,
                                  rotation=(-0.20, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Tailgate_GasStrut_Rod_{tag}", radius=0.0042, depth=0.22, segments=10,
                                  axis="Z", location=Vector((side * 0.520, -2.035, 1.19)) - pv,
                                  rotation=(-0.20, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))

    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает весь кузов Opel Zafira A (1999) и 6 открываемых панелей, возвращает словарь пивотов."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=1.940,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.001, is_front=True,
                             col=col_body, parent=root_parent)
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=-0.920,
                             y_rear_limit=-2.012, is_front=False,
                             col=col_body, parent=root_parent)
        # Овальный боковой повторитель поворота на переднем крыле Zafira A (фото zafiraA_02!)
        y_rep, z_rep = 0.945, 0.785
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=False) + 0.004
        make_box(f"Side_Repeater_Amber_{tag}", size=(0.010, 0.048, 0.022),
                 location=(side * x_rep, y_rep, z_rep), bevel=0.007,
                 mat_name="amber_repeater", col=col_body, parent=root_parent)

    _build_front_bumper(col_body, parent=root_parent)
    _build_rear_bumper(col_body, parent=root_parent)
    _build_roof_pillars_rails_jambs(col_body, parent=root_parent)

    pivots = {}
    pivots["Door_FL"], _  = _build_side_door(-1, True,  col_clos, root_parent)
    pivots["Door_FR"], _  = _build_side_door( 1, True,  col_clos, root_parent)
    pivots["Door_RL"], _  = _build_side_door(-1, False, col_clos, root_parent)
    pivots["Door_RR"], _  = _build_side_door( 1, False, col_clos, root_parent)
    pivots["Hood"], _     = _build_hood(col_clos, root_parent)
    pivots["Tailgate"], _ = _build_tailgate_zafira(col_clos, root_parent)
    return pivots
