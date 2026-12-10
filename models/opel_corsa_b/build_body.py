# -*- coding: utf-8 -*-
"""
Class-A кузов и 6 открываемых панелей 5-дверного хэтчбека Opel Corsa B (1997 Facelift)
в цвете Casablancaweiß (474):
- округлый биодизайновый 5-дверный кузов без острых граней и БЕЗ стёкол;
- фирменные чёрные матовые накладки-расширители всех 4 колёсных арок (фото 06!);
- 4 открываемые двери с чёрным защитным молдингом, чёрными ручками, фирменными округлыми
  зеркалами Corsa B на плавных ножках и крупными деколями DriveSim.org на передних дверях;
- аутентичная отдельная задняя форточка 5-дверной Corsa B в кузове за задней дверью (фото 06!);
- передний и задний округлые бамперы 1997 Facelift с широкой матово-чёрной защитной полосой,
  нишей под немецкий номер GG CB 197 в заднем бампере и крупной деколью DriveSim.org;
- округлая 5-я дверь с утопленной чёрной ручкой-кнопкой в нижней кромке, 3D-эмблемой Opel Blitz
  по центру и 3D-шильдиками CORSA (слева) и 1.5 TD (справа).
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
    set_smooth, build_opel_blitz_3d,
)


def make_conformal_decal(name, grid_pts, u_vals, v_vals, mat_name, col, parent=None, flip_normal=False):
    """Тонкая конформная виниловая деколь с точными явными UV и гарантированным направлением нормалей."""
    nv, nu = len(grid_pts), len(grid_pts[0])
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


def _build_corsa_wheel_arch_flare(name, side, is_front, col, parent=None):
    """
    Фирменная чёрная матовая пластиковая накладка-расширитель колёсной арки Opel Corsa B (фото 06!):
    - плавно огибает всю кромку арки от порога до защитной чёрной полосы бампера;
    - имеет объёмное скруглённое сечение шириной ~46 мм и выступом +15 мм от крыла,
      внутренняя и наружная кромки загнуты в металл крыла для 0 мм BVH!
    """
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS
    z_bumper_top = 0.516

    if is_front:
        phi_start = math.radians(-11.0)
        phi_end = math.pi - math.asin(min(0.95, (z_bumper_top - z_ax) / r_arch)) + 0.04
    else:
        phi_start = math.asin(min(0.95, (z_bumper_top - z_ax) / r_arch)) - 0.04
        phi_end = math.radians(191.0)

    n_ang = 32
    # Профиль поперёк дуги (радиальное смещение от r_arch, боковой выступ наружу от поверхности крыла)
    prof = [
        (-0.008, -0.014),  # загнуто внутрь арки (плотно в крыло/подкрылок!)
        (-0.002,  0.008),  # внутренний скруглённый кант
        ( 0.010,  0.015),  # вершина объёмной накладки Corsa B
        ( 0.028,  0.014),  # плато накладки
        ( 0.042,  0.008),  # наружный скруглённый край
        ( 0.048, -0.005),  # плотно врезается в поверхность крыла (0 мм BVH!)
    ]
    grid = []
    for dr, dx_out in prof:
        row = []
        for ia in range(n_ang):
            t = ia / (n_ang - 1)
            phi = phi_start + t * (phi_end - phi_start)
            cy, cz = -math.cos(phi), math.sin(phi)
            rr = r_arch + dr
            y_p = y_ax + rr * cy
            z_p = max(0.194, z_ax + rr * cz)
            # Не допускаем выхода накладки выше поясной линии или за шов задней двери на задней арке
            if not is_front and y_p > S.Y_DOOR_R_REAR - 0.004 and z_p > 0.58:
                y_p = S.Y_DOOR_R_REAR - 0.004
            x_base = BS.eval_body_side_x(y_p, min(z_p, BS.eval_z_belt(y_p)), include_wheel_flare=True)
            # Плавное сведение толщины на самом нижнем конце у порога
            end_k = 1.0
            if is_front and t < 0.08:
                end_k = 0.55 + 0.45 * (t / 0.08)
            elif (not is_front) and t > 0.92:
                end_k = 0.55 + 0.45 * ((1.0 - t) / 0.08)
            x_p = x_base + dx_out * end_k
            row.append(Vector((side * x_p, y_p, z_p)))
        grid.append(row)

    obj = create_mesh_object(name, build_grid_bmesh(grid), mat_name="arch_flare_black",
                             col=col, parent=parent, smooth=True, edge_split_deg=45.0)
    add_subsurf(obj, 1, 1)
    return obj


def _build_radial_fender(name, side, y_front_limit, y_rear_limit, is_front, col, parent=None):
    """Переднее или заднее крыло 5-дверного хэтчбека Opel Corsa B с чистой радиальной топологией."""
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    n_ang, n_rad = 40, 8
    ang_start = math.radians(-14.0) if is_front else math.radians(10.0)
    ang_end = math.radians(165.0) if is_front else math.radians(194.0)
    z_bumper_seam = 0.518
    phi_seam_f = math.pi - math.asin((z_bumper_seam - z_ax) / r_arch)
    phi_seam_r = math.asin((z_bumper_seam - z_ax) / r_arch)
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_s = (BS.eval_z_belt(1.50) - z_ax) / _cz_s
        y_belt_seam_f = min(y_front_limit, y_ax + _s_s * _cy_s)
    else:
        _cy_s, _cz_s = -math.cos(phi_seam_r), math.sin(phi_seam_r)
        _s_s = (BS.eval_z_belt(-1.55) - z_ax) / _cz_s
        y_belt_seam_r = max(y_rear_limit, y_ax + _s_s * _cy_s)

    grid = []
    for ir in range(n_rad):
        row = []
        for ia in range(n_ang):
            t_a = ia / (n_ang - 1)
            phi = ang_start + t_a * (ang_end - ang_start)
            cy, cz = -math.cos(phi), math.sin(phi)
            in_front_corner = is_front and (phi > phi_seam_f)
            in_rear_corner = (not is_front) and (phi < phi_seam_r)
            on_vertical_lamp_edge = False

            if in_front_corner:
                t_seg = (phi - phi_seam_f) / max(1e-4, ang_end - phi_seam_f)
                y0 = y_seam_arch_f + t_seg * (1.630 - y_seam_arch_f)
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
                    y_edge = 1.635 + 0.048 * (tz_hl ** 1.10)
            elif in_rear_corner:
                t_seg = (phi_seam_r - phi) / max(1e-4, phi_seam_r - ang_start)
                y_top_cut = BS.eval_tl_side_cut_y(0.855)
                y_bot_cut = BS.eval_tl_side_cut_y(z_bumper_seam)
                y0 = y_seam_arch_r + t_seg * ((y_bot_cut + 0.018) - y_seam_arch_r)
                z0 = z_bumper_seam
                if t_seg <= 0.45:
                    u_b = t_seg / 0.45
                    y_edge = y_belt_seam_r + u_b * (y_top_cut - y_belt_seam_r)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.45) / 0.55
                    z_top_tl = BS.eval_z_belt(y_top_cut)
                    z_edge = z_top_tl * (1.0 - u_v) + (z_bumper_seam + 0.003) * u_v
                    y_edge = BS.eval_tl_side_cut_y(z_edge)
            else:
                y0 = y_ax + r_arch * cy
                z0 = max(BS.eval_z_bot(y0), z_ax + r_arch * cz)
                s_max = 10.0
                if cy > 1e-4:
                    s_max = min(s_max, (y_front_limit - y_ax) / cy)
                    if not is_front:
                        # Заднее крыло 5-дверной Corsa B заходит до шва задней двери с запасом под накладку арки!
                        s_door_arc = r_arch + 0.044
                        s_door_vert = (S.Y_DOOR_R_REAR - 0.002 - y_ax) / cy
                        s_max = min(s_max, max(s_door_arc, s_door_vert))
                elif cy < -1e-4:
                    s_max = min(s_max, (y_rear_limit - y_ax) / cy)
                if cz > 1e-4:
                    y_est = max(y_rear_limit, min(y_front_limit, y_ax + s_max * cy))
                    s_top = (BS.eval_z_belt(y_est) - z_ax) / cz
                    if s_top > r_arch:
                        s_max = min(s_max, s_top)

                y_edge = max(y_rear_limit, min(y_front_limit, y_ax + s_max * cy))
                z_bot_e = BS.eval_z_bot(y_edge)
                if is_front and cy > 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if is_front and y_edge < y_ax - r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.195)
                if (not is_front) and cy < 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if (not is_front) and y_edge > y_ax + r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.195)
                z_edge = max(z_bot_e, min(BS.eval_z_belt(y_edge), z_ax + s_max * cz))

                if is_front and y_edge > 1.62:
                    tz_hl = max(0.0, min(1.0, (z_edge - z_bumper_seam) / max(0.05, BS.eval_z_belt(y_front_limit) - z_bumper_seam)))
                    y_edge = min(y_edge, 1.635 + 0.048 * (tz_hl ** 1.10))

            if ir == 0:
                y_p, z_p = y0, z0
                x_p = BS.eval_body_side_x(y_p, z_p) - (0.020 if (in_front_corner or in_rear_corner) else 0.030)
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
    grid.append([Vector((side * (abs(p.x) - 0.018), p.y, p.z)) for p in top_row_outer])
    obj = create_mesh_object(name, build_grid_bmesh(grid), mat_name="paint_casablanca_white",
                             col=col, parent=parent, smooth=True, edge_split_deg=None)
    add_subsurf(obj, levels=1, render_levels=2)

    # Верхняя полка переднего крыла (вдоль капота) или округлая панель над каплевидным задним фонарём!
    if is_front:
        g_shelf = []
        y_s0, y_s1 = S.Y_DOOR_F_FRONT + 0.002, y_front_limit - 0.014
        for iy in range(18):
            ty_s = iy / 17.0
            y_p = y_s0 + (y_s1 - y_s0) * ty_s
            x_out = BS.eval_x_belt(y_p)
            x_in = BS.eval_hood_seam_x(y_p) - 0.002
            z_out = BS.eval_z_belt(y_p)
            z_in = BS.eval_hood_z(x_in, y_p) - 0.002
            z_drop = -0.007 * max(0.0, (ty_s - 0.84) / 0.16) ** 2
            row_s = [Vector((side * (x_out * (1.0 - ix / 4.0) + x_in * (ix / 4.0)),
                             y_p, (z_out * (1.0 - ix / 4.0) + z_in * (ix / 4.0)) + z_drop)) for ix in range(5)]
            row_s.append(Vector((side * x_in, y_p, z_in - 0.022)))
            g_shelf.append(row_s)
        sh_o = create_mesh_object(f"{name}_TopShelf", build_grid_bmesh(g_shelf),
                                  mat_name="paint_casablanca_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_o, 1, 1)
    else:
        g_cap = []
        y_cut_top = BS.eval_tl_side_cut_y(0.855)
        for iz in range(6):
            tv = iz / 5.0
            row_c = []
            for ix in range(14):
                u = ix / 13.0
                z_top_u = 0.890 * (1.0 - u) + BS.eval_z_belt(y_cut_top) * u
                z_c = 0.848 * (1.0 - tv) + z_top_u * tv
                x_in = BS.eval_tailgate_width_x(z_c) + S.PANEL_GAP
                x_side = BS.eval_body_side_x(y_cut_top, min(z_c, BS.eval_z_belt(y_cut_top)), include_wheel_flare=False)
                x_cor = max(x_in + 0.04, x_side - 0.046)
                if u <= 0.64:
                    t = u / 0.64
                    ax = x_in * (1.0 - t) + x_cor * t
                    yy = BS.eval_rear_face_y(ax, z_c)
                else:
                    t = (u - 0.64) / 0.36
                    ang = t * math.pi * 0.5
                    y_c = BS.eval_rear_face_y(x_cor, z_c)
                    ax = x_cor + (x_side - x_cor) * math.sin(ang)
                    yy = y_c + (y_cut_top - y_c) * (1.0 - math.cos(ang))
                row_c.append(Vector((side * ax, yy, z_c)))
            g_cap.append(row_c)
        if side < 0:
            g_cap = [list(reversed(r)) for r in g_cap]
        cap_o = create_mesh_object(f"{name}_AboveTaillightPanel",
                                   build_grid_bmesh(g_cap, flange_depth=0.016, flange_dir=(0, 1, 0)),
                                   mat_name="paint_casablanca_white", col=col, parent=parent,
                                   smooth=True, edge_split_deg=50.0)
        add_subsurf(cap_o, 1, 1)

    # Фирменная чёрная матовая накладка-расширитель колёсной арки Corsa B!
    _build_corsa_wheel_arch_flare(f"{name}_ArchFlare_Black", side, is_front, col, parent)
    return obj


def _build_front_bumper_corsa(col, parent=None):
    """
    Округлый передний бампер Opel Corsa B (1997 Facelift):
    - окрашенная белая верхняя часть (под фарами/решёткой);
    - широкая матово-чёрная защитная полоса по всей ширине (Z=0.420..0.474, стыкуется с расширителями арок!);
    - округлая белая нижняя часть с широкой нижней чёрной решёткой (Z=0.236..0.324) и нишами под круглые ПТФ по углам!
    """
    objs = []
    n_s = 64

    def bumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.675 * math.sin(u * math.pi * 0.5))
            y = BS.eval_front_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_front_face_y(0.675, z)
            dz_f = z - S.TIRE_RADIUS
            y_arch_end = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.675 + 0.042 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Белая округлая скорлупа переднего бампера Corsa B (с широкой прорезью нижней решётки)
    z_levels_w = [0.214, 0.234, 0.322, 0.344, 0.414, 0.448, 0.476, 0.502, 0.519]
    grid_w = []
    for iz, z in enumerate(z_levels_w):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            a = abs(s)
            p = bumper_pt(s, z)
            # Широкая центральная нижняя решётка Corsa B Facelift (|s| < 0.44, круглые ПТФ интегрированы по углам решётки!)
            if iz in (1, 2):
                k_c = max(0.0, min(1.0, (0.44 - a) / 0.035))
                if k_c > 0.0:
                    p.y -= 0.044 * k_c
            row.append(p)
        grid_w.append(row)
    grid_w.append([Vector((p.x * 0.97, p.y - 0.032, 0.519)) for p in grid_w[-1]])
    fb_obj = create_mesh_object("Front_Bumper_White_CorsaB", build_grid_bmesh(grid_w),
                                mat_name="paint_casablanca_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=48.0)
    add_subsurf(fb_obj, 1, 1)
    objs.append(fb_obj)

    # 2. Широкая МАТОВО-ЧЁРНАЯ защитная полоса переднего бампера 1997 Facelift (Z=0.418..0.474, от арки до арки!)
    g_rub = []
    for z_r, prot in [(0.416, -0.005), (0.422, 0.011), (0.470, 0.011), (0.476, -0.005)]:
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z_r)
            n_out = Vector((p.x, p.y - S.Y_FRONT_AXLE, 0.0))
            if n_out.length > 1e-4:
                n_out.normalize()
            p = p + Vector((n_out.x * prot, n_out.y * prot, 0.0))
            row.append(p)
        g_rub.append(row)
    rub_o = create_mesh_object("Front_Bumper_BlackProtectiveStrip", build_grid_bmesh(g_rub),
                               mat_name="arch_flare_black", col=col, parent=parent,
                               smooth=True, edge_split_deg=45.0)
    add_subsurf(rub_o, 1, 1)
    objs.append(rub_o)

    # 3. Нижняя чёрная губа переднего бампера (Z=0.162..0.226 — плотно стыкуется с Z>=0.214, 0 мм BVH!)
    z_lip = [0.162, 0.182, 0.204, 0.226]
    grid_lip = []
    for iz, z in enumerate(z_lip):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            if iz == 0:
                p.y -= 0.028 * max(0.0, 1.0 - abs(s))
                p.x *= 0.96
            row.append(p)
        grid_lip.append(row)
    objs.append(create_mesh_object("Front_Bumper_Lower_Lip", build_grid_bmesh(grid_lip),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 4. Широкая нижняя чёрная решётка воздухозаборника Corsa B (центр + 3 горизонтальные ламели, без лишних щелей по бокам!)
    for s0, s1, stag in [(-0.430, 0.430, "Center")]:
        g_bg = []
        for z in [0.234, 0.322]:
            row = []
            for i in range(22):
                s = s0 + (s1 - s0) * i / 21.0
                p = bumper_pt(s, z)
                p.y -= 0.032
                row.append(p)
            g_bg.append(row)
        objs.append(create_mesh_object(f"Front_Lower_Intake_CorsaB_{stag}", build_grid_bmesh(g_bg),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
    for il, z_lam in enumerate([0.256, 0.280, 0.304]):
        g_lam = []
        for dz, dy in [(-0.0030, -0.032), (-0.0030, -0.014), (0.0030, -0.014), (0.0030, -0.032)]:
            row = []
            for i in range(22):
                s = -0.422 + 0.844 * i / 21.0
                p = bumper_pt(s, z_lam + dz)
                p.y += dy
                row.append(p)
            g_lam.append(row)
        objs.append(create_mesh_object(f"Front_Lower_GrilleSlat_{il+1}",
                                       build_grid_bmesh(g_lam, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
    return objs


def _build_rear_bumper_corsa(col, parent=None):
    """
    Округлый задний бампер Opel Corsa B (1997 Facelift — фото 02, 06 + ТЗ):
    - широкая матово-чёрная верхняя защитная полоса от арки до арки (Z=0.468..0.520, 1-в-1 с фото 06!);
    - округлая белая нижняя часть с углублённой нишей под немецкий номер GG CB 197 (Z=0.332..0.456);
    - крупная конформная надпись 'DriveSim.org' на гладкой нижней части бампера под номером (Z=0.224..0.316).
    """
    objs = []
    n_s = 64

    def rbumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.668 * math.sin(u * math.pi * 0.5))
            y = BS.eval_rear_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_rear_face_y(0.668, z)
            dz_r = z - S.TIRE_RADIUS
            y_arch_end = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.668 + 0.044 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Белая округлая скорлупа заднего бампера с нишей под номер GG CB 197
    z_levels = [0.218, 0.268, 0.324, 0.336, 0.394, 0.452, 0.466, 0.502, 0.519]
    grid_rb = []
    for iz, z in enumerate(z_levels):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, z)
            # Глубокая аккуратная ниша под задний номер GG CB 197 (Z=0.336..0.452, |x| < 0.288)
            if iz in (3, 4, 5) and abs(p.x) < 0.288:
                ef = min(1.0, (0.288 - abs(p.x)) / 0.024)
                p.y += 0.032 * ef
            row.append(p)
        grid_rb.append(row)
    shelf = []
    for i, p in enumerate(grid_rb[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.048 * max(0.0, 1.0 - (abs(s) / 0.80) ** 2) + 0.012
        shelf.append(Vector((p.x * (1.0 - 0.03 * (1.0 - abs(s))), p.y + fl, 0.519)))
    grid_rb.append(shelf)
    rb_obj = create_mesh_object("Rear_Bumper_White_CorsaB", build_grid_bmesh(grid_rb),
                                mat_name="paint_casablanca_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=48.0)
    add_subsurf(rb_obj, 1, 1)
    objs.append(rb_obj)

    # 2. Фирменная широкая МАТОВО-ЧЁРНАЯ верхняя накладка-ступенька заднего бампера Corsa B Facelift (фото 06!)
    g_rtop = []
    for z_r, prot, fl_in in [
        (0.464, -0.005, 0.0),
        (0.470,  0.012, 0.0),
        (0.516,  0.012, 0.0),
        (0.521,  0.002, 0.046),
    ]:
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, min(z_r, 0.519))
            n_out = Vector((p.x, p.y - S.Y_REAR_AXLE, 0.0))
            if n_out.length > 1e-4:
                n_out.normalize()
            p = p + Vector((n_out.x * prot, n_out.y * prot, 0.0))
            if fl_in > 0.0:
                p.y += fl_in * max(0.0, 1.0 - (abs(s) / 0.82) ** 2) + 0.010
                p.z = z_r
            row.append(p)
        g_rtop.append(row)
    rtop_o = create_mesh_object("Rear_Bumper_BlackTopStrip_CorsaB", build_grid_bmesh(g_rtop),
                                mat_name="arch_flare_black", col=col, parent=parent,
                                smooth=True, edge_split_deg=45.0)
    add_subsurf(rtop_o, 1, 1)
    objs.append(rtop_o)

    # 3. Нижняя чёрная юбка заднего бампера (Z=0.194..0.224 — стыкуется со скорлупой Z>=0.218!)
    z_val = [0.194, 0.210, 0.224]
    grid_rv = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, z)
            if iz == 0:
                p.y += 0.032 * max(0.0, 1.0 - abs(s))
                p.x *= 0.97
            row.append(p)
        grid_rv.append(row)
    objs.append(create_mesh_object("Rear_Bumper_Lower_Valance", build_grid_bmesh(grid_rv),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 4. НЕмецкий номер GG CB 197 В НИШЕ ЗАДНЕГО БАМПЕРА + рамка DriveSim.org + 2 плафончика подсветки!
    z_pl_c = 0.396
    y_pl_c = BS.eval_rear_face_y(0.0, z_pl_c) + 0.019
    rpl_piv = make_empty("Rear_License_Plate_Pivot", location=(0.0, y_pl_c, z_pl_c),
                         rotation=(0.0, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_box("Rear_License_Plate_Backing", size=(0.506, 0.008, 0.118),
                         location=(0.0, 0.006, -0.004), bevel=0.0015,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    objs.append(make_box("Rear_License_Plate_RimTop", size=(0.508, 0.009, 0.007),
                         location=(0.0, -0.002, 0.054), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    objs.append(make_box("Rear_License_Plate_RimL", size=(0.008, 0.009, 0.120),
                         location=(-0.251, -0.002, -0.004), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    objs.append(make_box("Rear_License_Plate_RimR", size=(0.008, 0.009, 0.120),
                         location=( 0.251, -0.002, -0.004), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    objs.append(make_box("Rear_License_Plate_RimBot", size=(0.508, 0.009, 0.017),
                         location=(0.0, -0.002, -0.059), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    g_hbot = [
        [Vector((-0.242, -0.0068, -0.0670)), Vector((0.242, -0.0068, -0.0670))],
        [Vector((-0.242, -0.0068, -0.0510)), Vector((0.242, -0.0068, -0.0510))],
    ]
    objs.append(make_conformal_decal("Rear_PlateHolder_Text", g_hbot, [0.0, 1.0], [0.0, 1.0],
                                     "plate_holder_drivesim", col=col, parent=rpl_piv, flip_normal=False))
    pl_obj = make_box("Rear_License_Plate", size=(0.494, 0.004, 0.102),
                      location=(0.0, -0.0025, 0.001), bevel=0.001,
                      mat_name="license_plate", col=col, parent=rpl_piv)
    assign_planar_uv(pl_obj.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(pl_obj)
    for xl, ltag in [(-0.12, "L"), (0.12, "R")]:
        objs.append(make_box(f"Rear_Plate_Lamp_CorsaB_{ltag}", size=(0.050, 0.018, 0.012),
                             location=(xl, y_pl_c - 0.006, 0.458), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=parent))

    # 5. Крупная конформная надпись "DriveSim.org" на гладкой нижней части заднего бампера ПОД номером!
    nu_d, nv_d = 18, 6
    u_rb = [k / (nu_d - 1) for k in range(nu_d)]
    v_rb = [k / (nv_d - 1) for k in range(nv_d)]
    g_dec = []
    for v in v_rb:
        zz = 0.226 + v * (0.316 - 0.226)
        row = []
        for u in u_rb:
            xx = -0.28 + u * 0.56
            yy = BS.eval_rear_face_y(xx, zz) - 0.005
            row.append(Vector((xx, yy, zz)))
        g_dec.append(row)
    objs.append(make_conformal_decal("RearBumper_Decal_DriveSim", g_dec, u_rb, v_rb,
                                     "decal_drivesim", col=col, parent=parent, flip_normal=False))
    return objs


def _build_roof_pillars_jambs_corsa(col, parent=None):
    """
    Округлая крыша 5-дверного хэтчбека Opel Corsa B с открытым люком,
    стойки A/B, тонкая стойка C + ОТКРЫТАЯ СКРУГЛЁННАЯ ФОРТОЧКА C/D (фото 06!) +
    округлая D-стойка, уплотнители всех проёмов, пороги и круглый лючок бензобака.
    """
    objs = []

    # 1. Округлая крыша Corsa B (Y = -1.520 .. +0.105, открытый люк X in [-0.285, +0.285], Y in [-0.36, +0.01])
    def build_roof_patch(pname, x_min, x_max, y_min, y_max, nx=12, ny=8):
        g = []
        for iy in range(ny):
            y = y_min + (y_max - y_min) * iy / (ny - 1)
            xr, _, _ = BS.eval_greenhouse_rail(y)
            xr_in = xr - 0.012
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                x0 = -xr_in if x_min is None else x_min
                x1 = xr_in if x_max is None else x_max
                x = x0 + (x1 - x0) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y))))
            g.append(row)
        o = create_mesh_object(pname, build_grid_bmesh(g, flange_depth=0.014, flange_dir=(0, 0, -1)),
                               mat_name="paint_casablanca_white", col=col, parent=parent,
                               smooth=True, edge_split_deg=50.0)
        add_subsurf(o, 1, 1)
        return o

    objs.append(build_roof_patch("Roof_Panel_Front", None, None,  0.010,  0.105, nx=18, ny=5))
    objs.append(build_roof_patch("Roof_Panel_Rear",  None, None, -1.520, -0.360, nx=18, ny=12))
    objs.append(build_roof_patch("Roof_Panel_SideL", None, -0.285, -0.360, 0.010, nx=6, ny=10))
    objs.append(build_roof_patch("Roof_Panel_SideR", 0.285, None,  -0.360, 0.010, nx=6, ny=10))

    sun_pts = [
        (-0.280,  0.005, BS.eval_roof_z(-0.280,  0.005) - 0.005),
        ( 0.000,  0.005, BS.eval_roof_z( 0.000,  0.005) - 0.005),
        ( 0.280,  0.005, BS.eval_roof_z( 0.280,  0.005) - 0.005),
        ( 0.280, -0.175, BS.eval_roof_z( 0.280, -0.175) - 0.005),
        ( 0.280, -0.355, BS.eval_roof_z( 0.280, -0.355) - 0.005),
        ( 0.000, -0.355, BS.eval_roof_z( 0.000, -0.355) - 0.005),
        (-0.280, -0.355, BS.eval_roof_z(-0.280, -0.355) - 0.005),
        (-0.280, -0.175, BS.eval_roof_z(-0.280, -0.175) - 0.005),
    ]
    objs.append(make_tube_along_points("Sunroof_Opening_Seal", sun_pts, radius=0.005, segments=8,
                                       samples=48, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Пороги, стойки A/B/C/D, отдельная задняя форточка 5-дверной Corsa B и дверные проёмы!
    for side, tag in [(-1, "L"), (1, "R")]:
        g_sill = []
        for z, x_in in [(0.195, 0.002), (0.220, 0.0), (0.246, 0.0), (0.247, 0.052), (0.232, 0.105), (0.222, 0.132)]:
            row = []
            for iy in range(22):
                y = -0.980 + (0.815 - (-0.980)) * iy / 21.0
                x = BS.eval_body_side_x(y, min(z, 0.246), include_wheel_flare=False) - x_in
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        objs.append(create_mesh_object(f"Body_Sill_{tag}", build_grid_bmesh(g_sill),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        g_bsk = []
        for z, dx in [(0.158, 0.052), (0.166, 0.008), (0.194, 0.001)]:
            row = []
            for iy in range(20):
                y = -0.975 + (0.810 - (-0.975)) * iy / 19.0
                x = BS.eval_body_side_x(y, max(z, 0.164), include_wheel_flare=False) - dx
                row.append(Vector((side * x, y, z)))
            g_bsk.append(row)
        objs.append(create_mesh_object(f"Sill_Black_Skirt_{tag}", build_grid_bmesh(g_bsk),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        for y_sc, ln, dtag in [(0.24, 0.44, "Front"), (-0.56, 0.34, "Rear")]:
            objs.append(make_box(f"Door_Scuff_Plate_{dtag}_{tag}", size=(0.054, ln, 0.008),
                                 location=(side * 0.692, y_sc, 0.244), bevel=0.001,
                                 mat_name="trim_black_matte", col=col, parent=parent))

        # Дуга стойки A + край округлой крыши Corsa B (от Y=+0.695 до Y=-1.520)
        n_arc = 30
        g_frame = []
        sec_offsets = [(-0.004, -0.006), (0.003, -0.018), (-0.022, -0.020), (-0.044, -0.020), (-0.044, -0.006)]
        for so_x, so_z in sec_offsets:
            row = []
            for k in range(n_arc):
                y = 0.695 - (0.695 - (-1.520)) * k / (n_arc - 1)
                xr, zr, _ = BS.eval_greenhouse_rail(y)
                px = side * (xr + so_x)
                pz = max(BS.eval_z_belt(y) - 0.002, zr + so_z)
                row.append(Vector((px, y, pz)))
            g_frame.append(row)
        objs.append(create_mesh_object(f"Body_CantRail_PillarA_{tag}",
                                       build_grid_bmesh(g_frame, closed_u=True),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # ТОНКАЯ СТОЙКА C между задней дверью (Y=-1.045) и ОТДЕЛЬНОЙ ФОРТОЧКОЙ 5-дверной Corsa B (фото 06!)
        g_c_bar = []
        for iz in range(10):
            tz = iz / 9.0
            y_cf = -1.046 * (1.0 - tz) + (-1.022) * tz
            y_cr = -1.088 * (1.0 - tz) + (-1.062) * tz
            _, zr_c, _ = BS.eval_greenhouse_rail(y_cf)
            z_p = (BS.eval_z_belt(y_cf) - 0.004) * (1.0 - tz) + (zr_c - 0.008) * tz
            x_f = BS.eval_greenhouse_side_x(y_cf, z_p)
            x_r = BS.eval_greenhouse_side_x(y_cr, z_p)
            g_c_bar.append([
                Vector((side * x_f, y_cf, z_p)),
                Vector((side * x_r, y_cr, z_p)),
                Vector((side * (x_r - 0.036), y_cr, z_p)),
                Vector((side * (x_f - 0.036), y_cf, z_p)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_ThinBar_{tag}",
                                       build_grid_bmesh(g_c_bar, closed_v=True),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # ОКРУГЛАЯ ЗАДНЯЯ D-СТОЙКА 5-ДВЕРНОЙ CORSA B ЗА ОТДЕЛЬНОЙ ФОРТОЧКОЙ (фото 06!)
        # Передний край формирует плавную дугу заднего края форточки (-1.310 внизу -> -1.215 наверху)!
        g_dp = []
        for iz in range(14):
            tz = iz / 13.0
            # Скруглённая дуга заднего края форточки Corsa B (фото 06!)
            y_fr = -1.315 * (1.0 - tz) + (-1.205) * tz - 0.025 * math.sin(tz * math.pi)
            y_rr = BS.eval_tl_side_cut_y(0.855) * (1.0 - tz) + (-1.520) * tz
            _, zr_f, _ = BS.eval_greenhouse_rail(y_fr)
            _, zr_r, _ = BS.eval_greenhouse_rail(y_rr)
            z_f = BS.eval_z_belt(y_fr) * (1.0 - tz) + (zr_f - 0.006) * tz
            z_r = BS.eval_z_belt(y_rr) * (1.0 - tz) + (zr_r - 0.006) * tz
            x_f = BS.eval_greenhouse_side_x(y_fr, z_f)
            x_r = BS.eval_greenhouse_side_x(y_rr, z_r)
            x_in_r = BS.eval_tailgate_width_x(z_r) + S.PANEL_GAP
            y_in_r = BS.eval_rear_face_y(x_in_r, z_r)
            g_dp.append([
                Vector((side * x_f, y_fr, z_f)),
                Vector((side * x_r, y_rr, z_r)),
                Vector((side * x_in_r, y_in_r, z_r)),
                Vector((side * (x_in_r - 0.025), y_in_r + 0.036, z_r)),
                Vector((side * (x_f - 0.044), y_fr - 0.010, z_f)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_D_CorsaB_{tag}",
                                       build_grid_bmesh(g_dp, closed_v=True),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Резиновый уплотнитель открытой задней форточки Corsa B (БЕЗ стекла — 1-в-1 с фото 06!)
        qw_pts = []
        for k in range(8):
            tz = k / 7.0
            y_p = -1.086 * (1.0 - tz) + (-1.062) * tz
            _, zr_q, _ = BS.eval_greenhouse_rail(y_p)
            z_p = (BS.eval_z_belt(y_p) + 0.006) * (1.0 - tz) + (zr_q - 0.018) * tz
            qw_pts.append(Vector((side * (BS.eval_greenhouse_side_x(y_p, z_p) - 0.004), y_p, z_p)))
        for k in range(1, 7):
            t = k / 6.0
            y_p = -1.062 * (1.0 - t) + (-1.205) * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            qw_pts.append(Vector((side * (xr - 0.006), y_p, zr - 0.018)))
        for k in range(1, 9):
            tz = 1.0 - k / 8.0
            y_p = -1.312 * (1.0 - tz) + (-1.205) * tz - 0.025 * math.sin(tz * math.pi)
            _, zr_q, _ = BS.eval_greenhouse_rail(y_p)
            z_p = (BS.eval_z_belt(y_p) + 0.006) * (1.0 - tz) + (zr_q - 0.018) * tz
            qw_pts.append(Vector((side * (BS.eval_greenhouse_side_x(y_p, z_p) - 0.004), y_p, z_p)))
        for k in range(1, 6):
            t = k / 5.0
            y_p = -1.312 * (1.0 - t) + (-1.086) * t
            z_p = BS.eval_z_belt(y_p) + 0.006
            qw_pts.append(Vector((side * (BS.eval_x_belt(y_p) - 0.004), y_p, z_p)))
        objs.append(make_tube_along_points(f"QuarterWindow_Opening_Seal_{tag}", qw_pts,
                                           radius=0.0075, segments=8, samples=len(qw_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Нижняя стойка A, средняя стойка B (верх + низ) и нижний проём C-стойки
        g_aj = []
        for z in [0.246, 0.42, 0.62, BS.eval_z_belt(0.690)]:
            x_o = BS.eval_body_side_x(0.690, z) - 0.012
            g_aj.append([
                Vector((side * x_o, 0.690, z)),
                Vector((side * (x_o - 0.074), 0.690, z)),
                Vector((side * (x_o - 0.074), 0.618, z)),
                Vector((side * x_o, 0.618, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_A_Lower_Jamb_{tag}",
                                       build_grid_bmesh(g_aj, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        yb = S.Y_B_PILLAR
        g_bl = []
        for z in [0.246, 0.44, 0.66, BS.eval_z_belt(yb)]:
            x_o = BS.eval_body_side_x(yb, z) - 0.024
            g_bl.append([
                Vector((side * x_o, yb + 0.052, z)),
                Vector((side * x_o, yb - 0.052, z)),
                Vector((side * (x_o - 0.068), yb - 0.052, z)),
                Vector((side * (x_o - 0.068), yb + 0.052, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_B_Lower_{tag}",
                                       build_grid_bmesh(g_bl, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        g_bu = []
        _, zr_b, _ = BS.eval_greenhouse_rail(yb)
        for iz in range(8):
            tz = iz / 7.0
            z = BS.eval_z_belt(yb) * (1.0 - tz) + (zr_b - 0.010) * tz
            x_o = BS.eval_greenhouse_side_x(yb, z) - 0.014
            g_bu.append([
                Vector((side * x_o, yb + 0.042, z)),
                Vector((side * x_o, yb - 0.042, z)),
                Vector((side * (x_o - 0.038), yb - 0.040, z)),
                Vector((side * (x_o - 0.038), yb + 0.040, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_B_Upper_{tag}",
                                       build_grid_bmesh(g_bu, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        g_cj = []
        for k in range(8):
            t_v = k / 7.0
            y_j = S.Y_DOOR_R_REAR - 0.004
            z_j = 0.610 * (1.0 - t_v) + BS.eval_z_belt(y_j) * t_v
            x_o = BS.eval_body_side_x(y_j, z_j) - 0.014
            g_cj.append([
                Vector((side * x_o, y_j, z_j)),
                Vector((side * (x_o - 0.074), y_j, z_j)),
                Vector((side * (x_o - 0.074), y_j - 0.048, z_j)),
                Vector((side * x_o, y_j - 0.048, z_j)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_Lower_Jamb_{tag}",
                                       build_grid_bmesh(g_cj, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Плотные многоточечные уплотнители переднего и заднего дверных проёмов (0 висящих!)
        f_pts = []
        y_bf = S.Y_B_PILLAR + 0.048
        y_fa = S.Y_DOOR_F_FRONT - 0.018
        for k in range(9):
            y_p = (S.Y_B_PILLAR + 0.056) + (y_fa - (S.Y_B_PILLAR + 0.056)) * k / 8.0
            f_pts.append(Vector((side * (BS.eval_body_side_x(y_p, 0.246, False) - 0.052), y_p, 0.251)))
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.251 * (1.0 - t) + BS.eval_z_belt(y_fa) * t
            f_pts.append(Vector((side * (BS.eval_body_side_x(y_fa, z_p, False) - 0.050), y_fa, z_p)))
        for k in range(1, 15):
            t = k / 14.0
            y_p = y_fa * (1.0 - t) + y_bf * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            f_pts.append(Vector((side * (xr - 0.034), y_p, max(BS.eval_z_belt(y_p), zr - 0.019))))
        _, zr_bf, _ = BS.eval_greenhouse_rail(y_bf)
        for k in range(1, 8):
            t = k / 7.0
            z_p = (zr_bf - 0.019) * (1.0 - t) + 0.870 * t
            f_pts.append(Vector((side * (BS.eval_greenhouse_side_x(y_bf, z_p) - 0.036), y_bf, z_p)))
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.870 * (1.0 - t) + 0.251 * t
            f_pts.append(Vector((side * (BS.eval_body_side_x(S.Y_B_PILLAR + 0.056, z_p, False) - 0.052), S.Y_B_PILLAR + 0.056, z_p)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_pts,
                                           radius=0.0062, segments=8, samples=len(f_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        r_pts = []
        y_br = S.Y_B_PILLAR - 0.048
        y_rc_top = S.Y_DOOR_R_REAR + 0.022
        y_rc_bot = S.Y_DOOR_R_REAR - 0.002
        for k in range(7):
            t = k / 6.0
            z_p = 0.251 * (1.0 - t) + 0.870 * t
            r_pts.append(Vector((side * (BS.eval_body_side_x(S.Y_B_PILLAR - 0.056, z_p, False) - 0.052), S.Y_B_PILLAR - 0.056, z_p)))
        _, zr_br, _ = BS.eval_greenhouse_rail(y_br)
        for k in range(1, 8):
            t = k / 7.0
            z_p = 0.870 * (1.0 - t) + (zr_br - 0.019) * t
            r_pts.append(Vector((side * (BS.eval_greenhouse_side_x(y_br, z_p) - 0.036), y_br, z_p)))
        for k in range(1, 11):
            t = k / 10.0
            y_p = y_br * (1.0 - t) + y_rc_top * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            r_pts.append(Vector((side * (xr - 0.034), y_p, zr - 0.019)))
        _, zr_c, _ = BS.eval_greenhouse_rail(y_rc_top)
        for k in range(1, 10):
            tz = 1.0 - k / 9.0
            y_p = y_rc_bot * (1.0 - tz) + y_rc_top * tz
            z_p = (BS.eval_z_belt(y_p) + 0.002) * (1.0 - tz) + (zr_c - 0.019) * tz
            r_pts.append(Vector((side * (BS.eval_greenhouse_side_x(y_p, z_p) - 0.034), y_p, z_p)))
        for k in range(1, 5):
            tv = k / 4.0
            z_p = BS.eval_z_belt(y_rc_bot) * (1.0 - tv) + 0.610 * tv
            r_pts.append(Vector((side * (BS.eval_body_side_x(y_rc_bot, z_p, False) - 0.052), y_rc_bot, z_p)))
        for k in range(1, 11):
            ang = math.radians(74.0 - 69.0 * k / 10.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.048) * math.cos(ang)
            z_j = max(0.251, min(0.890, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.048) * math.sin(ang)))
            r_pts.append(Vector((side * (BS.eval_body_side_x(y_j, z_j, False) - 0.052), y_j, z_j)))
        y_ab = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.048) * math.cos(math.radians(5.0))
        for k in range(1, 8):
            t = k / 7.0
            y_p = y_ab * (1.0 - t) + (S.Y_B_PILLAR - 0.056) * t
            r_pts.append(Vector((side * (BS.eval_body_side_x(y_p, 0.246, False) - 0.052), y_p, 0.251)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Rear_{tag}", r_pts,
                                           radius=0.0062, segments=8, samples=len(r_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        for (ys, zs, dtag) in [(S.Y_B_PILLAR + 0.048, 0.635, "Front"), (S.Y_DOOR_R_REAR - 0.004, 0.710, "Rear")]:
            objs.append(make_box(f"Door_Striker_Plate_{dtag}_{tag}", size=(0.008, 0.042, 0.062),
                                 location=(side * 0.730, ys, zs), bevel=0.002,
                                 mat_name="machined_steel", col=col, parent=parent))
            objs.append(make_box(f"Door_Striker_Loop_{dtag}_{tag}", size=(0.018, 0.010, 0.024),
                                 location=(side * 0.742, ys, zs), bevel=0.003,
                                 mat_name="chrome", col=col, parent=parent))

    # 3. Проём 5-й двери хэтчбека Corsa B: металлический водосток, уплотнитель, задняя панель и скоба замка!
    tg_seal = []
    for k in range(11):
        x_g = -0.478 + 0.956 * k / 10.0
        tg_seal.append(Vector((x_g, BS.eval_rear_face_y(x_g, 1.346) + 0.036, 1.346)))
    for k in range(1, 14):
        z_g = 1.346 - (1.346 - 0.535) * k / 13.0
        x_g = BS.eval_tailgate_width_x(z_g) - 0.020
        tg_seal.append(Vector((x_g, BS.eval_rear_face_y(x_g, z_g) + 0.036, z_g)))
    for k in range(1, 11):
        x_g = 0.478 - 0.956 * k / 10.0
        tg_seal.append(Vector((x_g, BS.eval_rear_face_y(x_g, 0.535) + 0.036, 0.535)))
    for k in range(1, 14):
        z_g = 0.535 + (1.346 - 0.535) * k / 13.0
        x_g = -(BS.eval_tailgate_width_x(z_g) - 0.020)
        tg_seal.append(Vector((x_g, BS.eval_rear_face_y(x_g, z_g) + 0.036, z_g)))
    objs.append(make_tube_along_points("Tailgate_Opening_Seal", tg_seal, radius=0.007, segments=8,
                                       samples=len(tg_seal), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    for side, tag in [(-1, "L"), (1, "R")]:
        g_fl = []
        for k in range(12):
            z_g = 0.535 + (1.346 - 0.535) * k / 11.0
            x_out = BS.eval_tailgate_width_x(z_g) + 0.008
            x_in = x_out - 0.032
            y_f = BS.eval_rear_face_y(x_out, z_g) + 0.036
            g_fl.append([
                Vector((side * x_out, y_f - 0.010, z_g)),
                Vector((side * x_in,  y_f,         z_g)),
                Vector((side * (x_in - 0.020), y_f + 0.026, z_g)),
            ])
        objs.append(create_mesh_object(f"Tailgate_Side_Gutter_{tag}", build_grid_bmesh(g_fl),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

    objs.append(make_box("Trunk_Rear_Valance_Panel", size=(0.90, 0.044, 0.24),
                         location=(0.0, -1.720, 0.400), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Trunk_Sill_Trim_Black", size=(0.88, 0.056, 0.018),
                         location=(0.0, -1.716, 0.524), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Trunk_Lock_Striker", size=(0.038, 0.016, 0.024),
                         location=(0.0, -1.732, 0.540), bevel=0.003,
                         mat_name="machined_steel", col=col, parent=parent))

    # 4. Круглый лючок бензобака на правом заднем крыле Corsa B
    y_fuel, z_fuel = -1.480, 0.725
    x_fuel = BS.eval_body_side_x(y_fuel, z_fuel, include_wheel_flare=False) + 0.002
    objs.append(make_cylinder("Fuel_Filler_Flap_R", radius=0.064, depth=0.008, segments=32,
                              axis="X", location=(x_fuel, y_fuel, z_fuel), bevel=0.002,
                              mat_name="paint_casablanca_white", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Pocket_R", radius=0.058, depth=0.056, segments=24,
                              axis="X", location=(x_fuel - 0.032, y_fuel, z_fuel),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Cap_Diesel", radius=0.026, depth=0.050, segments=20,
                              axis="X", location=(x_fuel - 0.032, y_fuel, z_fuel), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=parent))
    return objs


def _build_side_door_corsa(side, is_front, col, root_parent):
    """
    Открываемая боковая дверь 5-дверного Opel Corsa B (1997 Facelift):
    - БЕЗ оконных стёкол, с П-образной оконной рамкой (нормали ny_in, nz_in = (-tz_t/ln, ty_t/ln)!);
    - Door_Inner_MetalFrame на -side * 0.068 с flange_depth=0.012 для 0 мм BVH!;
    - чёрный защитный молдинг и чёрные ручки Corsa B (фото 06!);
    - культовые округлые зеркала Corsa B на плавных аэродинамических ножках (фото 01, 05!);
    - крупная надпись DriveSim.org на обеих передних дверях.
    """
    side_tag = "L" if side < 0 else "R"
    pos_tag = "F" if is_front else "R"
    d_name = f"Door_{pos_tag}{side_tag}"

    if is_front:
        pv = Vector(S.PIVOT_DOOR_FL if side < 0 else S.PIVOT_DOOR_FR)
        y_f = S.Y_DOOR_F_FRONT - S.PANEL_GAP * 0.5
        y_r = S.Y_B_PILLAR + S.PANEL_GAP * 0.5
    else:
        pv = Vector(S.PIVOT_DOOR_RL if side < 0 else S.PIVOT_DOOR_RR)
        y_f = S.Y_B_PILLAR - S.PANEL_GAP * 0.5
        y_r = S.Y_DOOR_R_REAR + S.PANEL_GAP * 0.5

    piv_emp = make_empty(f"{d_name}_Pivot", location=pv, col=col, parent=root_parent, size=0.03)
    objs = []

    # 1. Наружная штампованная панель двери + фланец 68 мм
    ny, nz = 18, 14
    grid_o = []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row = []
        for iy in range(ny):
            ty = iy / (ny - 1)
            z_est = 0.248 + tz * (0.892 - 0.248)
            y_r_eff = y_r
            if not is_front:
                dz_a = z_est - S.TIRE_RADIUS
                r_cut = S.ARCH_RADIUS_R + 0.048
                if abs(dz_a) < r_cut:
                    y_r_eff = max(y_r, S.Y_REAR_AXLE + math.sqrt(max(0.0, r_cut ** 2 - dz_a ** 2)))
            y = y_f * (1.0 - ty) + y_r_eff * ty
            z = 0.248 * (1.0 - tz) + BS.eval_z_belt(y) * tz
            x = BS.eval_body_side_x(y, z, include_wheel_flare=False)
            row.append(Vector((side * x, y, z)) - pv)
        grid_o.append(row)
    if side < 0:
        grid_o = [list(reversed(r)) for r in grid_o]
    skin_o = create_mesh_object(f"{d_name}_Outer_Skin",
                                build_grid_bmesh(grid_o, flange_depth=0.068, flange_dir=(-side, 0, 0)),
                                mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(skin_o, 1, 1)
    objs.append(skin_o)

    # Внутренний стальной каркас двери строго на -side * 0.068 с flange_depth=0.012 (0 мм BVH!)
    g_in = [[p + Vector((-side * 0.068, 0.0, 0.0)) for p in row[::2]] for row in grid_o[::2]]
    objs.append(create_mesh_object(f"{d_name}_Inner_MetalFrame",
                                   build_grid_bmesh(g_in, flange_depth=0.012, flange_dir=(-side, 0, 0)),
                                   mat_name="paint_white_inner", col=col, parent=piv_emp, smooth=True))

    g_ws = []
    for dz, dx_i in [(0.003, 0.002), (0.003, -0.022), (-0.014, -0.022), (-0.014, 0.002)]:
        row = []
        for iy in range(14):
            y = y_f * (1.0 - iy / 13.0) + y_r * (iy / 13.0)
            zb = BS.eval_z_belt(y) + dz
            xb = BS.eval_x_belt(y) + dx_i
            row.append(Vector((side * xb, y, zb)) - pv)
        g_ws.append(row)
    objs.append(create_mesh_object(f"{d_name}_BeltWeatherstrip_Black",
                                   build_grid_bmesh(g_ws, closed_u=True),
                                   mat_name="rubber_black", col=col, parent=piv_emp, smooth=True))

    # 2. Монолитная П-образная оконная рамка двери (БЕЗ стекла!)
    frame_pts = []
    if is_front:
        for k in range(10):
            t = k / 9.0
            y = (y_f - 0.004) * (1.0 - t) + 0.105 * t
            xr, zr, _ = BS.eval_greenhouse_rail(y)
            z = max(BS.eval_z_belt(y) + 0.002, zr - 0.008)
            frame_pts.append((y, z, BS.eval_greenhouse_side_x(y, z) - 0.003))
        for k in range(1, 8):
            t = k / 7.0
            y = 0.105 * (1.0 - t) + (y_r + 0.004) * t
            xr, zr, _ = BS.eval_greenhouse_rail(y)
            frame_pts.append((y, zr - 0.008, xr - 0.003))
        _, zr_e, _ = BS.eval_greenhouse_rail(y_r + 0.004)
        for k in range(1, 9):
            t = k / 8.0
            z = (zr_e - 0.008) * (1.0 - t) + (BS.eval_z_belt(y_r + 0.004) + 0.002) * t
            frame_pts.append((y_r + 0.004, z, BS.eval_greenhouse_side_x(y_r + 0.004, z) - 0.003))
    else:
        _, zr_s, _ = BS.eval_greenhouse_rail(y_f - 0.004)
        for k in range(9):
            t = k / 8.0
            z = (BS.eval_z_belt(y_f - 0.004) + 0.002) * (1.0 - t) + (zr_s - 0.008) * t
            frame_pts.append((y_f - 0.004, z, BS.eval_greenhouse_side_x(y_f - 0.004, z) - 0.003))
        y_rc_top = y_r + 0.026
        for k in range(1, 10):
            t = k / 9.0
            y = (y_f - 0.004) * (1.0 - t) + y_rc_top * t
            xr, zr, _ = BS.eval_greenhouse_rail(y)
            frame_pts.append((y, zr - 0.008, xr - 0.003))
        _, zr_c, _ = BS.eval_greenhouse_rail(y_rc_top)
        for k in range(1, 10):
            t = k / 9.0
            y = y_rc_top * (1.0 - t) + (y_r + 0.004) * t
            z = (zr_c - 0.008) * (1.0 - t) + (BS.eval_z_belt(y) + 0.002) * t
            frame_pts.append((y, z, BS.eval_greenhouse_side_x(y, z) - 0.003))

    g_fr = []
    n_fp = len(frame_pts)
    for idx_p, (py, pz, px) in enumerate(frame_pts):
        if idx_p == 0:
            ty_t = frame_pts[1][0] - py
            tz_t = frame_pts[1][1] - pz
        elif idx_p == n_fp - 1:
            ty_t = py - frame_pts[-2][0]
            tz_t = pz - frame_pts[-2][1]
        else:
            ty_t = frame_pts[idx_p + 1][0] - frame_pts[idx_p - 1][0]
            tz_t = frame_pts[idx_p + 1][1] - frame_pts[idx_p - 1][1]
        ln = max(1e-5, math.hypot(ty_t, tz_t))
        # Критическая формула нормалей дверной рамки (строго внутрь проёма окна!):
        ny_in, nz_in = (-tz_t / ln, ty_t / ln)
        w_f, th_f = 0.030, 0.022
        g_fr.append([
            Vector((side * (px + 0.001), py, pz)) - pv,
            Vector((side * (px - 0.002), py + ny_in * w_f, pz + nz_in * w_f)) - pv,
            Vector((side * (px - th_f),  py + ny_in * w_f, pz + nz_in * w_f)) - pv,
            Vector((side * (px - th_f),  py, pz)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_WindowFrame_Metal", build_grid_bmesh(g_fr, closed_v=True),
                                   mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    # 3. Крупная конформная надпись "DriveSim.org" на ОБЕИХ ПЕРЕДНИХ ДВЕРЯХ!
    if is_front:
        nu_d, nv_d = 18, 6
        u_fd = [k / (nu_d - 1) for k in range(nu_d)]
        v_fd = [k / (nv_d - 1) for k in range(nv_d)]
        g_dec = []
        for v in v_fd:
            zz = 0.515 + v * (0.680 - 0.515)
            row = []
            for u in u_fd:
                yy = (0.58 - u * 0.66) if side < 0 else (-0.08 + u * 0.66)
                xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0024
                row.append(Vector((side * xx, yy, zz)) - pv)
            g_dec.append(row)
        objs.append(make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec, u_fd, v_fd,
                                         "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 4. ЧЁРНЫЙ МАТОВЫЙ защитный молдинг по дверям Opel Corsa B (1-в-1 с фото 06!)
    y_ms = y_f - 0.012
    y_me = (y_r + 0.012) if is_front else -0.945
    g_dm = []
    for z_m, prot in [(0.428, -0.003), (0.432, 0.012), (0.464, 0.012), (0.468, -0.003)]:
        row = []
        for iy in range(14):
            t_m = iy / 13.0
            y = y_ms + (y_me - y_ms) * t_m
            # Мягкое скругление толщины на концах молдинга Corsa B
            taper = 1.0 if (0.06 < t_m < 0.94) else 0.35
            xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot * taper
            row.append(Vector((side * xm, y, z_m)) - pv)
        g_dm.append(row)
    objs.append(create_mesh_object(f"{d_name}_RubStrip_Black_CorsaB", build_grid_bmesh(g_dm),
                                   mat_name="arch_flare_black", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))

    # 5. Классическая ЧЁРНАЯ утопленная дверная ручка Opel Corsa B (1-в-1 с фото 01 и 06!)
    y_h = -0.062 if is_front else -0.845
    z_h = 0.742 if is_front else 0.764
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    objs.append(make_box(f"{d_name}_Handle_Bezel", size=(0.016, 0.118, 0.056),
                         location=Vector((side * (x_h + 0.003), y_h, z_h)) - pv,
                         bevel=0.008, bevel_segs=2, mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Handle_Flap", size=(0.012, 0.092, 0.026),
                         location=Vector((side * (x_h + 0.009), y_h, z_h + 0.004)) - pv,
                         bevel=0.005, bevel_segs=2, mat_name="trim_black_matte", col=col, parent=piv_emp))
    if is_front:
        objs.append(make_cylinder(f"{d_name}_Handle_KeyLock", radius=0.007, depth=0.008, segments=14,
                                  axis="X", location=Vector((side * (x_h + 0.012), y_h - 0.034, z_h - 0.010)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))

    # 6. КУЛЬТОВЫЕ КОМПАКТНЫЕ ОКРУГЛЫЕ ЗЕРКАЛА CORSA B НА ПЛАВНЫХ «НОЖКАХ-ЛАПКАХ» (фото 01 и 05!)
    if is_front:
        y_mir, z_mir = 0.585, 0.878
        x_mir = BS.eval_greenhouse_side_x(y_mir, z_mir)
        objs.append(make_box(f"{d_name}_Mirror_TriangleBase", size=(0.026, 0.095, 0.088),
                             location=Vector((side * (x_mir - 0.004), y_mir + 0.014, z_mir + 0.006)) - pv,
                             bevel=0.009, mat_name="paint_casablanca_white", col=col, parent=piv_emp))
        objs.append(make_tube_along_points(
            f"{d_name}_Mirror_AeroStem",
            [Vector((side * (x_mir - 0.004), y_mir + 0.008, z_mir + 0.004)) - pv,
             Vector((side * (x_mir + 0.034), y_mir - 0.004, z_mir + 0.009)) - pv,
             Vector((side * (x_mir + 0.068), y_mir - 0.012, z_mir + 0.014)) - pv],
            radius=0.018, segments=12, samples=8, mat_name="paint_casablanca_white", col=col, parent=piv_emp
        ))
        mir_loc = Vector((side * (x_mir + 0.090), y_mir - 0.014, z_mir + 0.016)) - pv
        g_mc = []
        n_ring = 24
        for y_s, rx_s, rz_s in [(-0.022, 0.062, 0.042), (-0.012, 0.065, 0.044),
                                ( 0.012, 0.060, 0.040), ( 0.032, 0.044, 0.029), ( 0.044, 0.015, 0.010)]:
            row = []
            for k in range(n_ring):
                a = 2.0 * math.pi * k / n_ring
                ca, sa = math.cos(a), math.sin(a)
                sx = math.copysign(abs(ca) ** 0.88, ca) * rx_s
                sz = math.copysign(abs(sa) ** 0.88, sa) * rz_s
                row.append(Vector((sx, y_s, sz)))
            g_mc.append(row)
        mc_o = create_mesh_object(f"{d_name}_Mirror_Housing", build_grid_bmesh(g_mc, closed_v=True),
                                  mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                  smooth=True, edge_split_deg=None, location=mir_loc, rotation=(0.0, 0.0, side * 0.14))
        add_subsurf(mc_o, 1, 2)
        objs.append(mc_o)
        objs.append(make_box(f"{d_name}_Mirror_Glass", size=(0.108, 0.006, 0.070),
                             location=mir_loc + Vector((0.0, -0.023, 0.0)), rotation=(0.0, 0.0, side * 0.14),
                             bevel=0.005, mat_name="mirror_chrome", col=col, parent=piv_emp))

    # 7. Петли, гофра проводки, ограничитель и замок двери (плотно в кузов — 0 мм BVH!)
    for hz in [0.385, 0.675]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.044, 0.038, 0.050),
                             location=Vector((side * 0.722, y_f - 0.004, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.0055, depth=0.056,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.730, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.013, depth=0.088, segments=14,
                              axis="Y", location=Vector((side * 0.720, y_f + 0.002, 0.585)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Check_Strap", size=(0.032, 0.090, 0.020),
                         location=Vector((side * 0.718, y_f + 0.010, 0.515)) - pv, bevel=0.003,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    y_latch = (y_r + 0.012) if is_front else (S.Y_DOOR_R_REAR + 0.010)
    z_latch = 0.635 if is_front else 0.710
    x_latch = BS.eval_body_side_x(y_latch, z_latch, include_wheel_flare=False) - 0.032
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.024, 0.018, 0.076),
                         location=Vector((side * x_latch, y_latch, z_latch)) - pv, bevel=0.003,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    return piv_emp, objs


def _build_hood_corsa(col, root_parent):
    """Округлый куполообразный капот Opel Corsa B с деколью DriveSim.org и внутренним каркасом."""
    pv = Vector(S.PIVOT_HOOD)
    piv_emp = make_empty("Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=root_parent, size=0.03)
    objs = []

    nx, ny = 32, 20
    y_start = S.Y_COWL + 0.026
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
                                  build_grid_bmesh(grid_h, flange_depth=0.010, flange_dir=(0, 0, -1)),
                                  mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                  smooth=True, edge_split_deg=50.0)
    add_subsurf(hood_obj, 1, 1)
    objs.append(hood_obj)

    # Крупная конформная надпись "DriveSim.org" на капоте Corsa B!
    nu_hd, nv_hd = 18, 8
    u_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec = []
    for v in v_hd:
        yy = 1.720 - v * (1.720 - 1.515)
        row = []
        for u in u_hd:
            xx = 0.295 - u * 0.590
            zz = BS.eval_hood_z(xx, yy) + 0.0028
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec.append(row)
    objs.append(make_conformal_decal("Hood_Decal_DriveSim", g_dec, u_hd, v_hd,
                                     "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    grid_hi = []
    for iy in range(12):
        ty = iy / 11.0
        y = (y_start + 0.025) + (1.72 - y_start) * ty
        x_lim = BS.eval_hood_seam_x(y) - 0.042
        row = []
        for ix in range(14):
            u = -1.0 + 2.0 * ix / 13.0
            x = u * x_lim
            z = BS.eval_hood_z(x, y) - 0.020
            if not ((iy in (0, 1, 5, 6, 10, 11)) or (ix in (0, 1, 6, 7, 12, 13))):
                z += 0.010
            row.append(Vector((x, y, z)) - pv)
        grid_hi.append(row)
    objs.append(create_mesh_object("Hood_Inner_Reinforcement", build_grid_bmesh(grid_hi),
                                   mat_name="paint_white_inner", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))

    objs.append(make_box("Hood_Striker_Plate", size=(0.092, 0.036, 0.009),
                         location=Vector((0.0, 1.720, 0.642)) - pv, bevel=0.002,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_Striker_Hook", radius=0.005, depth=0.034, segments=12,
                              axis="Z", location=Vector((0.0, 1.720, 0.622)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.016, 0.125, 0.026),
                             location=Vector((side * 0.570, 0.765, 0.816)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.020, 0.028, 0.009),
                             location=Vector((side * 0.28, 0.755, BS.eval_hood_z(0.28, 0.755) + 0.002)) - pv, bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
    return piv_emp, objs


def _build_tailgate_corsa(col, root_parent):
    """
    Округлая 5-я дверь Opel Corsa B (1997 Facelift — без острых граней, фото 02, 06 + ТЗ):
    - открытый проём заднего стекла (БЕЗ стекла!) с резиновым уплотнителем, задний дворник и 3-й стоп;
    - утопленная ЧЁРНАЯ ручка-кнопка открывания 5-й двери в нижней кромке (с личинкой замка);
    - 3D-эмблема OPEL BLITZ по центру 5-й двери;
    - 3D-шильдики: CORSA (слева) и 1.5 TD (справа)!
    """
    pv = Vector(S.PIVOT_TAILGATE)
    piv_emp = make_empty("Tailgate_Pivot", location=S.PIVOT_TAILGATE, col=col, parent=root_parent, size=0.03)
    objs = []

    def tg_pt(u, z, y_off=0.0):
        x = u * (BS.eval_tailgate_width_x(z) - S.PANEL_GAP)
        y = BS.eval_rear_face_y(x, z) + y_off
        return Vector((x, y, z)) - pv

    # 1. Гладкая округлая нижняя панель 5-й двери Corsa B (Z=0.524..0.902)
    nx, nz = 24, 12
    g_low = []
    for iz in range(nz):
        z = 0.524 + (0.902 - 0.524) * iz / (nz - 1)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * (BS.eval_tailgate_width_x(z) - S.PANEL_GAP)
            y = BS.eval_rear_face_y(x, z)
            row.append(Vector((x, y, z)) - pv)
        g_low.append(row)
    tg_low_o = create_mesh_object("Tailgate_Lower_Skin_CorsaB",
                                  build_grid_bmesh(g_low, flange_depth=0.044, flange_dir=(0, 1, 0)),
                                  mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                  smooth=True, edge_split_deg=50.0)
    add_subsurf(tg_low_o, 1, 1)
    objs.append(tg_low_o)

    g_lin = [[Vector((p.x * 0.92, p.y + 0.042, p.z)) for p in row[2:-2:2]] for row in g_low[1:-1:2]]
    objs.append(create_mesh_object("Tailgate_Inner_TrimCard", build_grid_bmesh(g_lin),
                                   mat_name="interior_grey_plastic", col=col, parent=piv_emp, smooth=True))

    # 2. Округлая верхняя рамка открытого заднего стекла 5-й двери (БЕЗ стекла!)
    z_w0, z_w1 = 0.898, 1.368
    for side, tag in [(-1, "L"), (1, "R")]:
        g_st = []
        for iz in range(10):
            z = z_w0 + (z_w1 - z_w0) * iz / 9.0
            x_o = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
            x_i = x_o - 0.068
            g_st.append([
                Vector((side * x_o, BS.eval_rear_face_y(x_o, z), z)) - pv,
                Vector((side * x_i, BS.eval_rear_face_y(x_i, z), z)) - pv,
                Vector((side * x_i, BS.eval_rear_face_y(x_i, z) + 0.036, z)) - pv,
                Vector((side * x_o, BS.eval_rear_face_y(x_o, z) + 0.036, z)) - pv,
            ])
        objs.append(create_mesh_object(f"Tailgate_WindowPillar_{tag}", build_grid_bmesh(g_st, closed_v=True),
                                       mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                       smooth=True, edge_split_deg=45.0))

    g_top = []
    for z_t in [1.300, 1.335, 1.370]:
        row = [tg_pt(-1.0 + 2.0 * ix / 17.0, z_t) for ix in range(18)]
        g_top.append(row)
    objs.append(create_mesh_object("Tailgate_TopHeader_Spoiler",
                                   build_grid_bmesh(g_top, flange_depth=0.042, flange_dir=(0, 1, 0)),
                                   mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    rw_pts = []
    for k in range(10):
        x = -0.440 + 0.880 * k / 9.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 0.902) + 0.008, 0.902)) - pv)
    for k in range(1, 9):
        z = 0.902 + (1.300 - 0.902) * k / 8.0
        x = BS.eval_tailgate_width_x(z) - 0.072
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.008, z)) - pv)
    for k in range(1, 10):
        x = 0.425 - 0.850 * k / 9.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 1.300) + 0.008, 1.300)) - pv)
    for k in range(1, 8):
        z = 1.300 - (1.300 - 0.902) * k / 8.0
        x = -(BS.eval_tailgate_width_x(z) - 0.072)
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.008, z)) - pv)
    objs.append(make_tube_along_points("Tailgate_RearWindow_Seal", rw_pts, radius=0.007, segments=8,
                                       samples=len(rw_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=piv_emp))

    # Задний дворник Corsa B (крепится чуть левее центра, как на фото 02 и 06!) + 3-й стоп + петли + газовые упоры
    y_rw = BS.eval_rear_face_y(-0.04, 0.904) - 0.010
    objs.append(make_cylinder("Rear_Wiper_Pivot", radius=0.011, depth=0.022, segments=14,
                              axis="Y", location=Vector((-0.04, y_rw, 0.904)) - pv,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_tube_along_points(
        "Rear_Wiper_ArmBlade",
        [Vector((-0.04, y_rw - 0.008, 0.904)) - pv, Vector((0.24, y_rw - 0.004, 0.935)) - pv],
        radius=0.0065, segments=8, samples=6, mat_name="rubber_black", col=col, parent=piv_emp
    ))
    objs.append(make_box("Tailgate_ThirdBrakeLight", size=(0.22, 0.028, 0.018),
                         location=Vector((0.0, BS.eval_rear_face_y(0.0, 1.314) + 0.010, 1.314)) - pv,
                         bevel=0.004, mat_name="badge_red", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Tailgate_TopHinge_{tag}", size=(0.028, 0.055, 0.024),
                             location=Vector((side * 0.36, -1.522, 1.360)) - pv, bevel=0.004,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_tube_along_points(
            f"Tailgate_GasStrut_{tag}",
            [Vector((side * 0.47, BS.eval_rear_face_y(0.47, 1.18) + 0.040, 1.18)) - pv,
             Vector((side * 0.48, BS.eval_rear_face_y(0.48, 0.90) + 0.044, 0.90)) - pv],
            radius=0.008, segments=10, samples=6, mat_name="chassis_black", col=col, parent=piv_emp
        ))

    # 3. Утопленная ЧЁРНАЯ ручка-кнопка открывания 5-й двери в нижней кромке (аккуратная, без складок!)
    z_rh = 0.592
    y_rh = BS.eval_rear_face_y(0.0, z_rh) - 0.004
    objs.append(make_box("Tailgate_HandleBezel_Black", size=(0.120, 0.018, 0.048),
                         location=Vector((0.0, y_rh + 0.004, z_rh)) - pv, bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_cylinder("Tailgate_PushButton_Black", radius=0.017, depth=0.014, segments=22,
                              axis="Y", location=Vector((0.0, y_rh - 0.003, z_rh)) - pv, bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_cylinder("Tailgate_KeyCylinder_Chrome", radius=0.0085, depth=0.008, segments=16,
                              axis="Y", location=Vector((0.0, y_rh - 0.009, z_rh)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    objs.append(make_box("Tailgate_Latch_Mechanism", size=(0.068, 0.036, 0.040),
                         location=Vector((0.0, BS.eval_rear_face_y(0.0, 0.548) + 0.034, 0.548)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    # 4. 3D-эмблема OPEL BLITZ по центру 5-й двери Corsa B!
    z_em = 0.772
    y_em = BS.eval_rear_face_y(0.0, z_em) - 0.005
    dy_em = BS.eval_rear_face_y(0.0, z_em + 0.04) - BS.eval_rear_face_y(0.0, z_em - 0.04)
    tilt_em = -math.atan2(dy_em, 0.08)
    em_piv = make_empty("Tailgate_OpelBlitz_Pivot", location=Vector((0.0, y_em, z_em)) - pv,
                        rotation=(tilt_em, 0.0, 0.0), col=col, parent=piv_emp, size=0.02)
    objs.extend(build_opel_blitz_3d("Tailgate_OpelBlitz", radius=0.046, depth=0.009,
                                    axis="Y", face_sign=-1, col=col, parent=em_piv, backing=True))

    # 5. 3D-шильдики Corsa B: CORSA (слева) и 1.5 TD (справа) — хромированные объёмные буквы!
    def make_3d_badge(bname, text_str, x_w, z_w, mat_nm, size=0.034):
        y_c = BS.eval_rear_face_y(x_w, z_w)
        dy_dx = (BS.eval_rear_face_y(x_w + 0.04, z_w) - BS.eval_rear_face_y(x_w - 0.04, z_w)) / 0.08
        dy_dz = (BS.eval_rear_face_y(x_w, z_w + 0.04) - BS.eval_rear_face_y(x_w, z_w - 0.04)) / 0.08
        fc = bpy.data.curves.new(bname + "_Curve", "FONT")
        fc.body = text_str
        fc.size = size
        fc.extrude = 0.0028
        fc.bevel_depth = 0.0006
        fc.align_x = "CENTER"
        fc.align_y = "CENTER"
        fo = bpy.data.objects.new(bname, fc)
        fo.location = Vector((x_w, y_c - 0.006, z_w)) - pv
        fo.rotation_euler = (math.pi / 2.0 + math.atan(dy_dz), 0.0, math.atan(dy_dx))
        fo.data.materials.append(get_material(mat_nm))
        col.objects.link(fo)
        fo.parent = piv_emp
        return fo

    objs.append(make_3d_badge("Badge_CORSA_3D", "CORSA",  -0.365, 0.720, "chrome", size=0.034))
    objs.append(make_3d_badge("Badge_15TD_3D",  "1.5 TD",  0.365, 0.720, "chrome", size=0.034))
    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает весь кузов 5-дверного хэтчбека Opel Corsa B (1997 Facelift) и 6 открываемых панелей."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=1.682,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.001, is_front=True,
                             col=col_body, parent=root_parent)
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=-0.940,
                             y_rear_limit=BS.eval_tl_side_cut_y(0.520), is_front=False,
                             col=col_body, parent=root_parent)
        # Овальный оранжевый боковой повторитель поворотника на переднем крыле Corsa B (фото 06!)
        y_rep, z_rep = 0.780, 0.618
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=False) + 0.0020
        make_box(f"Side_Repeater_Base_{tag}", size=(0.006, 0.038, 0.022),
                 location=(side * (x_rep - 0.001), y_rep, z_rep), bevel=0.008,
                 mat_name="trim_black_matte", col=col_body, parent=root_parent)
        make_box(f"Side_Repeater_Amber_{tag}", size=(0.010, 0.034, 0.018),
                 location=(side * (x_rep + 0.002), y_rep, z_rep), bevel=0.007,
                 mat_name="amber_turn_lens", col=col_body, parent=root_parent)

    _build_front_bumper_corsa(col_body, parent=root_parent)
    _build_rear_bumper_corsa(col_body, parent=root_parent)
    _build_roof_pillars_jambs_corsa(col_body, parent=root_parent)

    pivots = {}
    pivots["Door_FL"], _  = _build_side_door_corsa(-1, True,  col_clos, root_parent)
    pivots["Door_FR"], _  = _build_side_door_corsa( 1, True,  col_clos, root_parent)
    pivots["Door_RL"], _  = _build_side_door_corsa(-1, False, col_clos, root_parent)
    pivots["Door_RR"], _  = _build_side_door_corsa( 1, False, col_clos, root_parent)
    pivots["Hood"], _     = _build_hood_corsa(col_clos, root_parent)
    pivots["Tailgate"], _ = _build_tailgate_corsa(col_clos, root_parent)
    return pivots
