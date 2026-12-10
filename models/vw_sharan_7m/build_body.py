# -*- coding: utf-8 -*-
"""
Построение Class-A кузова VW Sharan I (7M, 1995–1999 Original Shape) — 7-местного
однообъёмного минивэна (MPV) и всех 6 открываемых элементов:
- 4 двери с монолитными оконными рамками, окрашенными молдингами, чёрными ручками и
  симметричными зеркалами (без оконных стёкол — прямой обзор в 7-местный салон!);
- фирменная треугольная передняя форточка перед передней дверью (без стекла, с уплотнителем!);
- короткий круто покатый однообъёмный капот (без выемки Golf IV — эмблема в решётке!);
- высокая округлая 5-я дверь багажника на верхних петлях с КУЛЬТОВОЙ СПЛОШНОЙ
  ТЁМНО-ДЫМЧАТОЙ И РУБИНОВОЙ СВЕТОВОЙ БЛЕНДОЙ, утопленным номером WOB SH 197,
  3D-эмблемой VW над блендой, шильдиками SHARAN / TDI (красная I) и чёрной ручкой;
- продольные чёрные рейлинги крыши, огромное 3-е боковое окно, круглый лючок бензобака
  сразу за задней дверью и конформные деколи DriveSim.org.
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
    make_tube_along_points, add_subsurf, add_solidify, assign_planar_uv, set_smooth,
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


def _build_radial_fender(name, side, y_front_limit, y_rear_limit, is_front, col, parent=None):
    """
    Строит переднее или заднее крыло VW Sharan I (7M) с чистой радиальной топологией вокруг арок
    и аккуратными стыками с бамперами, передним угловым поворотником и задним фонарём!
    """
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    n_ang = 40
    n_rad = 8
    ang_start = math.radians(-14.0) if is_front else math.radians(10.0)
    ang_end = math.radians(166.0) if is_front else math.radians(194.0)
    z_bumper_seam = 0.584 if is_front else 0.568
    phi_seam_f = math.pi - math.asin((z_bumper_seam - z_ax) / r_arch)
    phi_seam_r = math.asin((z_bumper_seam - z_ax) / r_arch)
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_s = (BS.eval_z_belt(1.90) - z_ax) / _cz_s
        y_belt_seam_f = min(y_front_limit, y_ax + _s_s * _cy_s)
    else:
        _cy_s, _cz_s = -math.cos(phi_seam_r), math.sin(phi_seam_r)
        _s_s = (BS.eval_z_belt(-1.95) - z_ax) / _cz_s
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
                y0 = y_seam_arch_f + t_seg * (2.025 - y_seam_arch_f)
                z0 = z_bumper_seam
                if t_seg <= 0.50:
                    u_b = t_seg / 0.50
                    y_edge = y_belt_seam_f + u_b * (y_front_limit - y_belt_seam_f)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.50) / 0.50
                    z_top_hl = BS.eval_z_belt(y_front_limit)
                    z_edge = z_top_hl * (1.0 - u_v) + (z_bumper_seam + 0.003) * u_v
                    tz_hl = max(0.0, min(1.0, (z_edge - z_bumper_seam) / max(0.05, z_top_hl - z_bumper_seam)))
                    y_edge = 2.025 + 0.055 * (tz_hl ** 1.15)
            elif in_rear_corner:
                t_seg = (phi_seam_r - phi) / max(1e-4, phi_seam_r - ang_start)
                y0 = y_seam_arch_r + t_seg * ((y_rear_limit + 0.025) - y_seam_arch_r)
                z0 = z_bumper_seam
                if t_seg <= 0.45:
                    u_b = t_seg / 0.45
                    y_edge = y_belt_seam_r + u_b * (y_rear_limit - y_belt_seam_r)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.45) / 0.55
                    z_top_tl = BS.eval_z_belt(y_rear_limit)
                    z_edge = z_top_tl * (1.0 - u_v) + (z_bumper_seam + 0.003) * u_v
                    y_edge = y_rear_limit
            else:
                y0 = y_ax + r_arch * cy
                z0 = max(BS.eval_z_bot(y0), z_ax + r_arch * cz)
                s_max = 10.0
                if cy > 1e-4:
                    s_max = min(s_max, (y_front_limit - y_ax) / cy)
                    if not is_front:
                        s_door_arc = r_arch + 0.014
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
                    z_bot_e = max(z_bot_e, 0.224)
                if (not is_front) and cy < 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if (not is_front) and y_edge > y_ax + r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.224)
                z_edge = max(z_bot_e, min(BS.eval_z_belt(y_edge), z_ax + s_max * cz))

                if is_front and y_edge > 2.00:
                    tz_hl = max(0.0, min(1.0, (z_edge - z_bumper_seam) / max(0.05, BS.eval_z_belt(y_front_limit) - z_bumper_seam)))
                    y_hl_cut = 2.025 + 0.055 * (tz_hl ** 1.15)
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

    obj = create_mesh_object(name, build_grid_bmesh(grid), mat_name="paint_candy_white",
                             col=col, parent=parent, smooth=True, edge_split_deg=None)
    add_subsurf(obj, levels=1, render_levels=2)

    # Верхняя полка переднего крыла (от основания лобового стекла Y_COWL=1.36 вперёд до фары Y=2.03!)
    if is_front:
        g_shelf = []
        y_s0, y_s1 = S.Y_COWL + 0.005, 2.025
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
                                  mat_name="paint_candy_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_o, 1, 1)
    else:
        # Нижний и верхний окрашенные углы заднего крыла вокруг ниши заднего фонаря (Z=0.568..0.810 и Z=1.019..1.068)!
        for ctag, z0_c, z1_c, nz_c in [("LowerCorner", 0.568, 0.811, 8), ("UpperCorner", 1.019, 1.068, 4)]:
            g_rc = []
            for iz in range(nz_c):
                tz = iz / (nz_c - 1)
                z = z0_c + (z1_c - z0_c) * tz
                x_tg = BS.eval_tailgate_width_x(z) + 0.004
                x_sd = BS.eval_body_side_x(y_rear_limit, z, include_wheel_flare=False)
                row_c = []
                for iu in range(12):
                    u = iu / 11.0
                    if u <= 0.65:
                        t = u / 0.65
                        x_m = x_tg + (x_sd - 0.025 - x_tg) * t
                        y_m = BS.eval_rear_face_y(x_m, z)
                    else:
                        t = (u - 0.65) / 0.35
                        y_c0 = BS.eval_rear_face_y(x_sd - 0.025, z)
                        y_m = y_c0 * (1.0 - t) + y_rear_limit * t
                        x_m = (x_sd - 0.025) * (1.0 - t) + BS.eval_body_side_x(y_m, z, include_wheel_flare=False) * t
                    row_c.append(Vector((side * x_m, y_m, z)))
                if side < 0:
                    row_c.reverse()
                g_rc.append(row_c)
            rc_o = create_mesh_object(f"{name}_{ctag}",
                                      build_grid_bmesh(g_rc, flange_depth=0.022, flange_dir=(0, 1, 0)),
                                      mat_name="paint_candy_white", col=col, parent=parent,
                                      smooth=True, edge_split_deg=50.0)
            add_subsurf(rc_o, 1, 1)

    return obj


def _build_front_bumper(col, parent=None):
    """
    Гладкий округлый передний бампер VW Sharan I (1995–1999 Original Shape, фото 01):
    - округлая гладкая скорлупа Candy White (Z=0.220..0.580, чистый шов 4 мм под крыльями и фарами);
    - нижняя чёрная аэродинамическая юбка (Z=0.175..0.225);
    - ФИРМЕННЫЙ ШИРОКИЙ НИЖНИЙ ЧЁРНЫЙ ОВАЛЬНЫЙ ВОЗДУХОЗАБОРНИК по центру (Z=0.248..0.346, фото 01!).
    """
    objs = []
    n_s = 64

    def bumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.775 * math.sin(u * math.pi * 0.5))
            y = BS.eval_front_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_front_face_y(0.775, z)
            dz_f = z - S.TIRE_RADIUS
            y_arch_end = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.775 + 0.044 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Гладкая округлая белая скорлупа переднего бампера (Z=0.220..0.580)
    z_levels_w = [0.220, 0.246, 0.296, 0.348, 0.385, 0.445, 0.505, 0.562, 0.580]
    grid_w = []
    for iz, z in enumerate(z_levels_w):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            # Гладкая овальная ниша нижнего воздухозаборника Sharan I (фото 01!)
            if iz in (1, 2, 3) and abs(p.x) < 0.58 and p.y > 2.08:
                oval_k = max(0.0, 1.0 - (abs(p.x) / 0.58) ** 3.2)
                z_k = 1.0 if iz == 2 else 0.72
                p.y -= 0.042 * oval_k * z_k
            row.append(p)
        grid_w.append(row)
    row_top_in = []
    for i, p in enumerate(grid_w[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.044 * max(0.0, 1.0 - (abs(s) / 0.85) ** 2) + 0.014
        row_top_in.append(Vector((p.x * (1.0 - 0.025 * (1.0 - abs(s))), p.y - fl, p.z)))
    grid_w.append(row_top_in)
    fb_obj = create_mesh_object("Front_Bumper_White", build_grid_bmesh(grid_w),
                                mat_name="paint_candy_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(fb_obj, 1, 1)
    objs.append(fb_obj)

    # 2. Нижняя чёрная аэродинамическая юбка бампера (Z=0.175..0.225)
    z_val = [0.175, 0.192, 0.210, 0.226]
    grid_v = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            if iz == 0:
                p.y -= 0.046
                p.x *= 0.96
            row.append(p)
        grid_v.append(row)
    objs.append(create_mesh_object("Front_Bumper_Lower_Valance", build_grid_bmesh(grid_v),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 3. Широкий нижний чёрный овальный воздухозаборник с 2 горизонтальными ламелями (фото 01!)
    g_bg = []
    for z in [0.252, 0.342]:
        row = []
        for i in range(30):
            s = -0.50 + 1.00 * i / 29.0
            p = bumper_pt(s, z)
            p.y -= 0.032
            row.append(p)
        g_bg.append(row)
    objs.append(create_mesh_object("Front_Lower_OvalIntake_Backing", build_grid_bmesh(g_bg),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Овальная чёрная окантовка-губа воздухозаборника + 2 горизонтальных ребра внутри
    ov_pts = []
    n_ov = 44
    for k in range(n_ov):
        ang = 2.0 * math.pi * k / n_ov
        ca, sa = math.cos(ang), math.sin(ang)
        sx = math.copysign(abs(ca) ** 0.45, ca) * 0.49
        zz = 0.297 + math.copysign(abs(sa) ** 0.72, sa) * 0.044
        p = bumper_pt(sx, zz)
        p.y -= 0.018
        ov_pts.append(p)
    objs.append(make_tube_along_points("Front_Lower_OvalIntake_Rim", ov_pts, radius=0.008, segments=8,
                                       samples=n_ov, closed=True, mat_name="trim_black_matte",
                                       col=col, parent=parent))

    for il, z_lam in enumerate([0.281, 0.312]):
        g_lam = []
        for dz, dy in [(-0.0038, -0.040), (-0.0038, -0.022), (0.0038, -0.022), (0.0038, -0.040)]:
            row = []
            for i in range(24):
                s = -0.46 + 0.92 * i / 23.0
                p = bumper_pt(s, z_lam + dz)
                p.y += dy
                row.append(p)
            g_lam.append(row)
        objs.append(create_mesh_object(f"Front_Lower_OvalSlat_{il+1}",
                                       build_grid_bmesh(g_lam, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    return objs


def _build_rear_bumper(col, parent=None):
    """
    Гладкий округлый задний бампер VW Sharan I (7M, фото 09):
    - широкая верхняя погрузочная полка под высокую 5-ю дверь (Z=0.564);
    - округлая гладкая скорлупа Candy White + нижняя чёрная юбка;
    - крупная конформная виниловая надпись 'DriveSim.org' по центру!
    """
    objs = []
    n_s = 64

    def rbumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.775 * math.sin(u * math.pi * 0.5))
            y = BS.eval_rear_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_rear_face_y(0.775, z)
            dz_r = z - S.TIRE_RADIUS
            y_arch_end = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.775 + 0.044 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Гладкая округлая белая скорлупа заднего бампера (Z=0.268..0.564, 4 мм шов под крылом/дверью!)
    z_levels = [0.268, 0.320, 0.395, 0.460, 0.515, 0.554, 0.564]
    grid_rb = []
    for z in z_levels:
        row = [rbumper_pt(-1.0 + 2.0 * i / (n_s - 1), z) for i in range(n_s)]
        grid_rb.append(row)
    shelf = []
    for i, p in enumerate(grid_rb[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.062 * max(0.0, 1.0 - (abs(s) / 0.80) ** 2) + 0.014
        shelf.append(Vector((p.x * (1.0 - 0.03 * (1.0 - abs(s))), p.y + fl, 0.564)))
    grid_rb.append(shelf)
    rb_obj = create_mesh_object("Rear_Bumper_White", build_grid_bmesh(grid_rb),
                                mat_name="paint_candy_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(rb_obj, 1, 1)
    objs.append(rb_obj)

    # 2. Нижняя чёрная юбка заднего бампера (Z=0.208..0.272)
    z_val = [0.208, 0.228, 0.250, 0.272]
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

    # 3. Крупная конформная виниловая надпись "DriveSim.org" по центру заднего бампера!
    nu_d, nv_d = 18, 6
    u_rb = [k / (nu_d - 1) for k in range(nu_d)]
    v_rb = [k / (nv_d - 1) for k in range(nv_d)]
    g_dec = []
    for v in v_rb:
        zz = 0.340 + v * (0.490 - 0.340)
        row = []
        for u in u_rb:
            xx = -0.46 + u * 0.92
            yy = BS.eval_rear_face_y(xx, zz) - 0.0028
            row.append(Vector((xx, yy, zz)))
        g_dec.append(row)
    objs.append(make_conformal_decal("Rear_Bumper_Decal_DriveSim", g_dec, u_rb, v_rb,
                                     "decal_drivesim", col=col, parent=parent, flip_normal=False))

    return objs


def _build_roof_pillars_rails_jambs(col, parent=None):
    """
    Высокая длинная крыша минивэна VW Sharan I (7M, HEIGHT_ROOF = 1.760) до Y=-2.06 с открытым люком,
    заводские продольные чёрные рейлинги на 3 опорах (фото 09!), стойки A/B/C/D,
    ФИРМЕННАЯ ТРЕУГОЛЬНАЯ ПЕРЕДНЯЯ ФОРТОЧКА ПЕРЕД ПЕРЕДНЕЙ ДВЕРЬЮ (без стекла!),
    огромное 3-е боковое окно 3-го ряда сидений (без стекла!), пороги, дверные проёмы и
    круглый лючок бензобака сразу за задней дверью (фото 09!).
    """
    objs = []

    # 1. Длинная крыша минивэна (4 патча вокруг открытого люка X in [-0.36, +0.36], Y in [-0.18, +0.24], до Y=-2.058!)
    def make_roof_patch(name, x0, x1, y0, y1, nx=12, ny=10):
        grid = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr_lim, _, _ = BS.eval_greenhouse_rail(y)
            xr_roof = xr_lim - 0.048
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_roof, x0) if abs(x0) > 0.50 else x0
                xb = math.copysign(xr_roof, x1) if abs(x1) > 0.50 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y))))
            grid.append(row)
        return create_mesh_object(name, build_grid_bmesh(grid, flange_depth=0.012, flange_dir=(0, 0, -1)),
                                  mat_name="paint_candy_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)

    objs.append(make_roof_patch("Roof_Front_Header", -0.62,  0.62,  0.242,  0.460, nx=20, ny=6))
    objs.append(make_roof_patch("Roof_Rear_Panel",   -0.62,  0.62, -2.058, -0.182, nx=20, ny=20))
    objs.append(make_roof_patch("Roof_Side_Strip_L", -0.62, -0.362, -0.180, 0.240, nx=6, ny=12))
    objs.append(make_roof_patch("Roof_Side_Strip_R",  0.362,  0.62, -0.180, 0.240, nx=6, ny=12))

    # Резиновый уплотнитель открытого проёма люка (без стекла!)
    sun_pts = [
        (-0.355,  0.234, BS.eval_roof_z(-0.355,  0.234) - 0.005),
        ( 0.000,  0.234, BS.eval_roof_z( 0.000,  0.234) - 0.005),
        ( 0.355,  0.234, BS.eval_roof_z( 0.355,  0.234) - 0.005),
        ( 0.355,  0.030, BS.eval_roof_z( 0.355,  0.030) - 0.005),
        ( 0.355, -0.174, BS.eval_roof_z( 0.355, -0.174) - 0.005),
        ( 0.000, -0.174, BS.eval_roof_z( 0.000, -0.174) - 0.005),
        (-0.355, -0.174, BS.eval_roof_z(-0.355, -0.174) - 0.005),
        (-0.355,  0.030, BS.eval_roof_z(-0.355,  0.030) - 0.005),
    ]
    objs.append(make_tube_along_points("Sunroof_Opening_Seal", sun_pts, radius=0.0055, segments=8,
                                       samples=48, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. ЗАВОДСКИЕ ПРОДОЛЬНЫЕ ЧЁРНЫЕ РЕЙЛИНГИ КРЫШИ VW SHARAN 7M (фото 09 & 07!)
    for side, tag in [(-1, "L"), (1, "R")]:
        rail_pts = []
        for k in range(20):
            t = k / 19.0
            yr = 0.26 * (1.0 - t) + (-1.92) * t
            xr, zr, _ = BS.eval_greenhouse_rail(yr)
            x_bar = side * (xr - 0.072)
            h_lift = 0.048 * (math.sin(min(1.0, t / 0.10) * math.pi * 0.5) * math.sin(min(1.0, (1.0 - t) / 0.10) * math.pi * 0.5))
            z_bar = BS.eval_roof_z(abs(x_bar), yr) + 0.006 + h_lift
            rail_pts.append(Vector((x_bar, yr, z_bar)))
        objs.append(make_tube_along_points(f"Roof_Rail_Bar_{tag}", rail_pts, radius=0.0145,
                                           segments=12, samples=34, mat_name="trim_black_matte",
                                           col=col, parent=parent))
        for yr_f, ftag in [(0.26, "Front"), (-0.82, "Mid"), (-1.92, "Rear")]:
            xr_f, _, _ = BS.eval_greenhouse_rail(yr_f)
            xf = side * (xr_f - 0.072)
            zf = BS.eval_roof_z(abs(xf), yr_f)
            h_p = 0.026 if ftag != "Mid" else 0.054
            objs.append(make_box(f"Roof_Rail_Foot_{ftag}_{tag}", size=(0.034, 0.105, h_p),
                                 location=(xf, yr_f, zf + h_p * 0.5 - 0.004), bevel=0.006,
                                 mat_name="trim_black_matte", col=col, parent=parent))

    # 3. Боковые пороги, непрерывная силовая дуга A..D, треугольная передняя форточка, стойки B/C/D!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Окрашенный порог (Z=0.224..0.282)
        g_sill = []
        for z, x_in in [(0.224, 0.002), (0.252, 0.0), (0.282, 0.0), (0.283, 0.056), (0.268, 0.115), (0.256, 0.145)]:
            row = []
            for iy in range(26):
                y = -1.07 + (1.06 - (-1.07)) * iy / 25.0
                x = BS.eval_body_side_x(y, min(z, 0.282), include_wheel_flare=False) - x_in
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        objs.append(create_mesh_object(f"Body_Sill_{tag}", build_grid_bmesh(g_sill),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        # Чёрная антигравийная юбка порога (Z=0.185..0.224)
        g_bsk = []
        for z, dx in [(0.185, 0.056), (0.194, 0.008), (0.224, 0.001)]:
            row = []
            for iy in range(22):
                y = -1.06 + (1.05 - (-1.06)) * iy / 21.0
                x = BS.eval_body_side_x(y, max(z, 0.190), include_wheel_flare=False) - dx
                row.append(Vector((side * x, y, z)))
            g_bsk.append(row)
        objs.append(create_mesh_object(f"Sill_Black_Skirt_{tag}", build_grid_bmesh(g_bsk),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        for y_sc, ln, dtag in [(0.45, 0.56, "Front"), (-0.52, 0.54, "Rear")]:
            objs.append(make_box(f"Door_Scuff_Plate_{dtag}_{tag}", size=(0.048, ln, 0.004),
                                 location=(side * 0.752, y_sc, 0.283), bevel=0.001,
                                 mat_name="trim_black_matte", col=col, parent=parent))

        # Непрерывная силовая дуга A-стойки + верхний край крыши от Y=1.36 до Y=-2.058!
        n_arc = 42
        g_frame = []
        sec_offsets = [(-0.002, 0.000), (0.006, -0.018), (-0.024, -0.020), (-0.052, -0.022), (-0.052, -0.004)]
        for so_x, so_z in sec_offsets:
            row = []
            for k in range(n_arc):
                y = S.Y_COWL - (S.Y_COWL - (-2.058)) * k / (n_arc - 1)
                xr, zr, _ = BS.eval_greenhouse_rail(y)
                px = side * (xr + so_x)
                pz = max(BS.eval_z_belt(y) - 0.002, zr + so_z)
                row.append(Vector((px, y, pz)))
            g_frame.append(row)
        objs.append(create_mesh_object(f"Body_CantRail_PillarA_{tag}",
                                       build_grid_bmesh(g_frame, closed_u=True),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # ФИРМЕННАЯ ПЕРЕДНЯЯ ВЕРТИКАЛЬНАЯ ПОДСТОЙКА A2 + УПЛОТНИТЕЛЬ ТРЕУГОЛЬНОЙ ФОРТОЧКИ (фото 01 & 07!)
        # Стоит прямо перед передней дверью (Y = 0.966..0.994), верх обрезается точно под дугой A-стойки — 0 выступов!
        g_a2 = []
        for iz in range(8):
            tz = iz / 7.0
            yf_a2, yr_a2 = 0.994, 0.966
            _, zrt_f, _ = BS.eval_greenhouse_rail(yf_a2)
            _, zrt_r, _ = BS.eval_greenhouse_rail(yr_a2)
            zf = (BS.eval_z_belt(yf_a2) - 0.002) * (1.0 - tz) + (zrt_f - 0.022) * tz
            zr = (BS.eval_z_belt(yr_a2) - 0.002) * (1.0 - tz) + (zrt_r - 0.022) * tz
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
        # Нижняя кромка вдоль поясной линии от Y=1.335 назад к подстойке Y=0.996
        for k in range(6):
            t = k / 5.0
            yy = 1.330 * (1.0 - t) + 0.996 * t
            zz = BS.eval_z_belt(yy) + 0.008
            fq_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.002), yy, zz)))
        # Вертикальная задняя кромка вверх по подстойке A2 (Y=0.996)
        _, z_a2_top, _ = BS.eval_greenhouse_rail(0.996)
        for k in range(1, 6):
            t = k / 5.0
            zz = (BS.eval_z_belt(0.996) + 0.008) * (1.0 - t) + (z_a2_top - 0.022) * t
            fq_pts.append(Vector((side * (BS.eval_greenhouse_side_x(0.996, zz) - 0.002), 0.996, zz)))
        # Наклонная передне-верхняя кромка вниз вдоль A-стойки к основанию лобового Y=1.330
        for k in range(1, 7):
            t = k / 6.0
            yy = 0.996 * (1.0 - t) + 1.330 * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = max(BS.eval_z_belt(yy) + 0.010, zrt - 0.022)
            fq_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.002), yy, zz)))
        objs.append(make_tube_along_points(f"FrontQuarterWindow_Opening_Seal_{tag}", fq_pts,
                                           radius=0.007, segments=8, samples=len(fq_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Стойка C минивэна (разделяет заднюю дверь Y=-1.030 и огромное 3-е окно Y=-1.135!)
        g_cp = []
        for iz in range(10):
            tz = iz / 9.0
            y_fc = -1.036 * (1.0 - tz) + (-1.058) * tz
            y_rc = -1.125 * (1.0 - tz) + (-1.142) * tz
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
                                       build_grid_bmesh(g_cp, flange_depth=0.038, flange_dir=(-side, 0, 0)),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=48.0))
        # Глянцевая чёрная накладка C-стойки (как на фото 09 & 07!)
        g_cgl = []
        for iz in range(8):
            tz = iz / 7.0
            yc = -1.080 - 0.020 * tz
            _, zrt, _ = BS.eval_greenhouse_rail(yc)
            zz = (BS.eval_z_belt(yc) + 0.008) * (1.0 - tz) + (zrt - 0.022) * tz
            xx = BS.eval_greenhouse_side_x(yc, zz) + 0.001
            g_cgl.append([
                Vector((side * xx, yc + 0.040, zz)),
                Vector((side * xx, yc - 0.040, zz)),
                Vector((side * (xx - 0.006), yc - 0.040, zz)),
                Vector((side * (xx - 0.006), yc + 0.040, zz)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_GlossTrim_{tag}",
                                       build_grid_bmesh(g_cgl, closed_v=True),
                                       mat_name="gloss_black", col=col, parent=parent, smooth=False))

        # Стойка D минивэна VW Sharan I (7M) — плавная округлая задняя стойка (фото 09!)
        g_dp = []
        for iz in range(14):
            tz = iz / 13.0
            y_fd = -1.965 * (1.0 - tz) + (-1.855) * tz
            y_rd = -2.145 * (1.0 - tz) + (-2.048) * tz
            _, zr_f, _ = BS.eval_greenhouse_rail(y_fd)
            z0 = (BS.eval_z_belt(y_fd) + 0.001) * (1.0 - tz) + (zr_f - 0.017) * tz
            _, zr_r, _ = BS.eval_greenhouse_rail(y_rd)
            z1 = (BS.eval_z_belt(y_rd) + 0.001) * (1.0 - tz) + (zr_r - 0.017) * tz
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
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=52.0))

        # Задняя закруглённая кромка D-стойки, смыкающаяся с проёмом 5-й двери (0 щелей между D-стойкой и 5-й дверью!)
        g_dc = []
        for iz in range(12):
            tz = iz / 11.0
            z = 1.064 * (1.0 - tz) + 1.678 * tz
            x_tg = BS.eval_tailgate_width_x(z) + 0.004
            y_dp_edge = -2.145 * (1.0 - tz) + (-2.048) * tz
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
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # Чёрный резиновый периметральный уплотнитель ОГРОМНОГО 3-го бокового окна 3-го ряда (БЕЗ СТЕКЛА!)
        q_pts = []
        for k in range(10):
            t = k / 9.0
            yy = -1.132 * (1.0 - t) + (-1.958) * t
            zz = BS.eval_z_belt(yy) + 0.008
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 8):
            t = k / 7.0
            yy = -1.958 * (1.0 - t) + (-1.858) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = (BS.eval_z_belt(yy) + 0.008) * (1.0 - t) + (zrt - 0.022) * t
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 10):
            t = k / 9.0
            yy = -1.858 * (1.0 - t) + (-1.142) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = zrt - 0.022
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 7):
            t = k / 6.0
            yy = -1.142 * (1.0 - t) + (-1.132) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = (zrt - 0.022) * (1.0 - t) + (BS.eval_z_belt(yy) + 0.008) * t
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        objs.append(make_tube_along_points(f"QuarterWindow_Opening_Seal_{tag}", q_pts,
                                           radius=0.0075, segments=8, samples=len(q_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Нижние силовые стойки дверных проёмов A, B, C + скобы замков + уплотнители проёмов
        objs.append(make_box(f"Body_Pillar_A_Lower_Jamb_{tag}", size=(0.092, 0.095, 0.76),
                             location=(side * 0.790, S.Y_DOOR_F_FRONT + 0.015, 0.655), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Body_Pillar_B_Lower_{tag}", size=(0.092, 0.130, 0.78),
                             location=(side * 0.790, S.Y_B_PILLAR, 0.665), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        g_bp = []
        for iz in range(10):
            t = iz / 9.0
            z = 1.045 + t * (1.700 - 1.045)
            x_out = BS.eval_greenhouse_side_x(S.Y_B_PILLAR, z) - 0.012
            g_bp.append([
                Vector((side * x_out, S.Y_B_PILLAR + 0.048, z)),
                Vector((side * x_out, S.Y_B_PILLAR - 0.048, z)),
                Vector((side * (x_out - 0.064), S.Y_B_PILLAR - 0.044, z)),
                Vector((side * (x_out - 0.064), S.Y_B_PILLAR + 0.044, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_B_Upper_{tag}", build_grid_bmesh(g_bp, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent, smooth=False))

        objs.append(make_box(f"Body_Pillar_C_Lower_Jamb_{tag}", size=(0.088, 0.100, 0.78),
                             location=(side * 0.790, S.Y_DOOR_R_REAR - 0.032, 0.665), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))

        # Уплотнители дверных проёмов (аккуратно утоплены внутрь проёма!)
        f_seal = [
            (side * 0.780, 0.92, 0.300), (side * 0.780, 0.92, 1.020),
            (side * 0.705, 0.92, 1.355), (side * 0.618, 0.46, 1.660),
            (side * 0.615, 0.00, 1.695), (side * 0.780, 0.00, 1.020),
            (side * 0.780, 0.00, 0.300), (side * 0.775, 0.45, 0.295),
        ]
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_seal,
                                           radius=0.0068, segments=8, samples=42, closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))
        r_seal = [
            (side * 0.780, -0.05, 0.300), (side * 0.780, -0.05, 1.025),
            (side * 0.615, -0.05, 1.698), (side * 0.610, -1.01, 1.695),
            (side * 0.780, -1.01, 1.035), (side * 0.780, -1.01, 0.305),
            (side * 0.775, -0.52, 0.295),
        ]
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Rear_{tag}", r_seal,
                                           radius=0.0068, segments=8, samples=42, closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        for (ys, zs, dtag) in [(S.Y_B_PILLAR + 0.052, 0.760, "Front"), (S.Y_DOOR_R_REAR + 0.015, 0.780, "Rear")]:
            objs.append(make_box(f"Door_Striker_Plate_{dtag}_{tag}", size=(0.008, 0.044, 0.068),
                                 location=(side * 0.828, ys, zs), bevel=0.002,
                                 mat_name="machined_steel", col=col, parent=parent))
            objs.append(make_box(f"Door_Striker_Loop_{dtag}_{tag}", size=(0.020, 0.010, 0.026),
                                 location=(side * 0.840, ys, zs), bevel=0.003,
                                 mat_name="chrome", col=col, parent=parent))

    # 4. Задний проём высокой 5-й двери минивэна (уплотнитель, низкий порог и скоба замка!)
    tg_seal = []
    for k in range(9):
        x = -0.530 + 1.060 * k / 8.0
        tg_seal.append(Vector((x, -2.062, BS.eval_roof_z(x, -2.062) - 0.016)))
    for k in range(1, 10):
        t = k / 9.0
        z = 1.682 * (1.0 - t) + 0.580 * t
        x = BS.eval_tailgate_width_x(z) - 0.012
        y = BS.eval_rear_face_y(x, z) + 0.028
        tg_seal.append(Vector((x, y, z)))
    for k in range(1, 9):
        x = 0.605 - 1.210 * k / 8.0
        tg_seal.append(Vector((x, BS.eval_rear_face_y(x, 0.580) + 0.028, 0.580)))
    for k in range(1, 9):
        t = k / 8.0
        z = 0.580 * (1.0 - t) + 1.682 * t
        x = -(BS.eval_tailgate_width_x(z) - 0.012)
        y = BS.eval_rear_face_y(x, z) + 0.028
        tg_seal.append(Vector((x, y, z)))
    objs.append(make_tube_along_points("Tailgate_Opening_Seal", tg_seal, radius=0.0075, segments=8,
                                       samples=len(tg_seal), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    objs.append(make_box("Trunk_Rear_Valance_Panel", size=(1.18, 0.050, 0.25),
                         location=(0.0, -2.215, 0.435), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Trunk_Sill_Trim_Black", size=(1.16, 0.075, 0.022),
                         location=(0.0, -2.200, 0.572), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Trunk_Lock_Striker", size=(0.044, 0.018, 0.026),
                         location=(0.0, -2.225, 0.590), bevel=0.003,
                         mat_name="machined_steel", col=col, parent=parent))

    # 5. КРУГЛЫЙ ЛЮЧОК БЕНЗОБАКА на правом заднем крыле сразу за задней дверью (фото 09!)
    y_fuel, z_fuel = -1.245, 0.905
    x_fuel = BS.eval_body_side_x(y_fuel, z_fuel, include_wheel_flare=False) + 0.0025
    objs.append(make_cylinder("Fuel_Filler_Flap_R", radius=0.074, depth=0.008, segments=32,
                              axis="X", location=(x_fuel, y_fuel, z_fuel), bevel=0.002,
                              mat_name="paint_candy_white", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Fuel_Filler_SeamRing_R", r_outer=0.077, r_inner=0.073, depth=0.007,
                                     segments=32, axis="X", location=(x_fuel - 0.001, y_fuel, z_fuel),
                                     mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Pocket_R", radius=0.066, depth=0.064, segments=24,
                              axis="X", location=(x_fuel - 0.036, y_fuel, z_fuel),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Cap_Diesel", radius=0.028, depth=0.056, segments=20,
                              axis="X", location=(x_fuel - 0.036, y_fuel, z_fuel), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=parent))

    return objs


# ============================================================================
# 6 ОТКРЫВАЕМЫХ ЭЛЕМЕНТОВ КУЗОВА SHARAN I (7M): 4 ДВЕРИ + КАПОТ + 5-Я ДВЕРЬ!
# ============================================================================

def _build_side_door(side, is_front, col, root_parent):
    """
    Строит одну из 4 высоких дверей VW Sharan I (7M):
    - передняя дверь начинается ПОЗАДИ треугольной форточки (Y = +0.960..-0.020),
      оконная рама поднимается вертикально вдоль подстойки форточки и переходит в покатую крышу!
    - задняя дверь широкая (Y = -0.020..-1.030) с огромным окном;
    - чёрные матовые наружные ручки (фото 09!), окрашенные в цвет кузова боковые молдинги (фото 09!),
      симметричные округлые зеркала в цвет кузова на передних дверях (фото 01 & 07!) и деколи DriveSim.org!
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

    # 1. Наружная филёнка двери (Z=0.286..z_belt)
    ny, nz = 20, 14
    grid_outer, grid_inner = [], []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row_o, row_i = [], []
        for iy in range(ny):
            ty = iy / (ny - 1)
            z_b_est = 0.286 + tz * (1.060 - 0.286)
            if not is_front:
                dz_a = z_b_est - S.TIRE_RADIUS
                r_door_cut = S.ARCH_RADIUS_R + 0.016
                if abs(dz_a) < r_door_cut:
                    y_arch_cut = S.Y_REAR_AXLE + math.sqrt(max(0.0, r_door_cut ** 2 - dz_a * dz_a))
                    y_r_eff = max(y_r, y_arch_cut)
                else:
                    y_r_eff = y_r
            else:
                y_r_eff = y_r
            y = y_f * (1.0 - ty) + y_r_eff * ty
            z_belt = BS.eval_z_belt(y)
            z = 0.286 * (1.0 - tz) + z_belt * tz
            x_o = BS.eval_body_side_x(y, z, include_wheel_flare=True)
            row_o.append(Vector((side * x_o, y, z)) - pv)
            row_i.append(Vector((side * (x_o - 0.068), y, z)) - pv)
        grid_outer.append(row_o)
        grid_inner.append(row_i)

    outer_obj = create_mesh_object(f"{d_name}_Outer_Skin",
                                   build_grid_bmesh(grid_outer, flange_depth=0.024, flange_dir=(-side, 0, 0)),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=50.0)
    add_subsurf(outer_obj, 1, 1)
    objs.append(outer_obj)

    # 2. Внутренняя штампованная стальная рама двери + алюминиевый щит + брус безопасности
    bm_in = bmesh.new()
    in_verts = [[bm_in.verts.new(grid_inner[iz][iy]) for iy in range(ny)] for iz in range(nz)]
    out_edge_verts = [[bm_in.verts.new(Vector((grid_outer[iz][iy].x - side * 0.025, grid_outer[iz][iy].y, grid_outer[iz][iy].z)))
                       for iy in range(ny)] for iz in range(nz)]
    for iz in range(nz - 1):
        bm_in.faces.new((out_edge_verts[iz][0], out_edge_verts[iz + 1][0], in_verts[iz + 1][0], in_verts[iz][0]))
        bm_in.faces.new((out_edge_verts[iz][-1], in_verts[iz][-1], in_verts[iz + 1][-1], out_edge_verts[iz + 1][-1]))
    for iy in range(ny - 1):
        bm_in.faces.new((out_edge_verts[0][iy], in_verts[0][iy], in_verts[0][iy + 1], out_edge_verts[0][iy + 1]))
        bm_in.faces.new((out_edge_verts[-1][iy], out_edge_verts[-1][iy + 1], in_verts[-1][iy + 1], in_verts[-1][iy]))
    for iz in range(nz - 1):
        for iy in range(ny - 1):
            if iz < 2 or iz >= nz - 3 or iy < 2 or iy >= ny - 3:
                bm_in.faces.new((in_verts[iz][iy], in_verts[iz + 1][iy], in_verts[iz + 1][iy + 1], in_verts[iz][iy + 1]))
    objs.append(create_mesh_object(f"{d_name}_Inner_Shell", bm_in, mat_name="paint_white_inner",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=42.0))

    g_car = [[Vector((grid_inner[iz][iy].x + side * 0.002, grid_inner[iz][iy].y, grid_inner[iz][iy].z))
              for iy in range(2, ny - 2)] for iz in range(2, nz - 2)]
    objs.append(create_mesh_object(f"{d_name}_Window_Carrier_Plate", build_grid_bmesh(g_car),
                                   mat_name="cast_aluminum", col=col, parent=piv_emp, smooth=True))

    y_mid_f = y_f - 0.015
    y_mid_r = (y_r + 0.015) if is_front else -0.960
    x_beam = side * (BS.eval_body_side_x(0.5 * (y_mid_f + y_mid_r), 0.56) - 0.044)
    objs.append(make_tube_along_points(
        f"{d_name}_Side_Impact_Beam",
        [Vector((x_beam, y_mid_f, 0.58)) - pv, Vector((x_beam, y_mid_r, 0.54)) - pv],
        radius=0.018, segments=12, samples=8, mat_name="forged_steel", col=col, parent=piv_emp
    ))

    # 3. МОНОЛИТНАЯ ЗАМКНУТАЯ П-ОБРАЗНАЯ ОКОННАЯ РАМА ДВЕРИ SHARAN 7M + ГЛЯНЦЕВЫЕ СТОЙКИ!
    def _eval_frame_z_out(yy):
        _, zr, _ = BS.eval_greenhouse_rail(yy)
        return zr - 0.020

    outer_yz, inner_yz, is_gloss_seg = [], [], []
    if is_front:
        # Передняя дверь Sharan: вертикальный передний край у форточки -> крутой подъём вдоль A-стойки -> B-стойка!
        y_a0 = y_f - 0.002
        y_b0 = y_r + 0.003
        z_a_bot = BS.eval_z_belt(y_a0) + 0.006
        z_a_top = _eval_frame_z_out(y_a0)
        z_b_bot = BS.eval_z_belt(y_b0) + 0.006
        z_b_top = _eval_frame_z_out(y_b0)
        # Передняя вертикальная стойка двери вдоль форточки (снизу вверх)
        for k in range(8):
            t = k / 8.0
            outer_yz.append((y_a0, z_a_bot * (1.0 - t) + (z_a_top - 0.004) * t))
            inner_yz.append((y_a0 - 0.032, (z_a_bot + 0.008) * (1.0 - t) + (z_a_top - 0.026) * t))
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
            ty, tz = yn - yp, zn - zp
            ln = max(1e-5, math.hypot(ty, tz))
            ny_in, nz_in = -tz / ln, ty / ln
            w_fr = 0.028
            yi = max(min(yo + ny_in * w_fr, y_a0 - 0.032), y_b0 + 0.044)
            zi = max(zo + nz_in * w_fr, BS.eval_z_belt(yi) + 0.016)
            if k == 0:
                yi, zi = y_a0 - 0.032, z_a_top - 0.026
            elif k == n_top - 1:
                yi, zi = y_b0 + 0.044, z_b_top - 0.028
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_gloss_seg.append(False)
        # Задняя вертикальная стойка вдоль B-стойки (сверху вниз)
        for k in range(1, 11):
            t = k / 10.0
            outer_yz.append((y_b0, (z_b_top - 0.004) * (1.0 - t) + z_b_bot * t))
            inner_yz.append((y_b0 + 0.044, (z_b_top - 0.028) * (1.0 - t) + (z_b_bot + 0.006) * t))
            is_gloss_seg.append(True)
    else:
        # Задняя дверь Sharan: вертикальная B-стойка -> длинная верхняя дуга -> C-стойка!
        y_b0 = y_f - 0.003
        y_c0 = y_r + 0.003
        z_b_bot, z_b_top = BS.eval_z_belt(y_b0) + 0.006, _eval_frame_z_out(y_b0)
        z_c_bot, z_c_top = BS.eval_z_belt(y_c0) + 0.006, _eval_frame_z_out(y_c0)
        for k in range(10):
            t = k / 10.0
            outer_yz.append((y_b0, z_b_bot * (1.0 - t) + (z_b_top - 0.004) * t))
            inner_yz.append((y_b0 - 0.044, (z_b_bot + 0.006) * (1.0 - t) + (z_b_top - 0.028) * t))
            is_gloss_seg.append(True)
        n_roof = 18
        raw_out = [(y_b0 * (1.0 - k / (n_roof - 1)) + y_c0 * (k / (n_roof - 1)),
                    _eval_frame_z_out(y_b0 * (1.0 - k / (n_roof - 1)) + y_c0 * (k / (n_roof - 1))))
                   for k in range(n_roof)]
        for k in range(n_roof):
            yo, zo = raw_out[k]
            yi = max(y_c0 + 0.038, min(y_b0 - 0.044, yo))
            zi = zo - 0.028
            if k == 0:
                yi, zi = y_b0 - 0.044, z_b_top - 0.028
            elif k == n_roof - 1:
                yi, zi = y_c0 + 0.038, z_c_top - 0.028
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_gloss_seg.append(False)
        for k in range(1, 11):
            t = k / 10.0
            yo = y_c0 - 0.016 * (1.0 - t)
            outer_yz.append((yo, (z_c_top - 0.004) * (1.0 - t) + z_c_bot * t))
            inner_yz.append((yo + 0.038, (z_c_top - 0.028) * (1.0 - t) + (z_c_bot + 0.006) * t))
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
            Vector((side * (xo + dx_gl),       yo, zo)) - pv,
            Vector((side * (xi + dx_gl + 0.001), yi, zi)) - pv,
            Vector((side * (xi - 0.005),       yi, zi)) - pv,
            Vector((side * (xi - 0.024),       yi, zi)) - pv,
            Vector((side * (xo - 0.026),       yo, zo)) - pv,
            Vector((side * (xo - 0.010),       yo, zo)) - pv,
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
    wf_o.data.materials.append(get_material("paint_candy_white"))
    wf_o.data.materials.append(get_material("gloss_black"))
    col.objects.link(wf_o)
    wf_o.parent = piv_emp
    es_wf = wf_o.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es_wf.split_angle = math.radians(42.0)
    objs.append(wf_o)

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
            zz = 0.615 + v * (0.815 - 0.615)
            row = []
            for u in u_fd:
                yy = (0.88 - u * 0.78) if side < 0 else (0.10 + u * 0.78)
                xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0024
                row.append(Vector((side * xx, yy, zz)) - pv)
            g_dec.append(row)
        objs.append(make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec, u_fd, v_fd,
                                         "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 5. Защитный молдинг двери в цвет кузова Candy White (фото 09!)
    y_ms = y_f - 0.008
    y_me = y_r + 0.008
    g_dm = []
    for z_m, prot in [(0.492, -0.003), (0.496, 0.014), (0.528, 0.014), (0.532, -0.003)]:
        row = []
        for iy in range(14):
            y = y_ms + (y_me - y_ms) * iy / 13.0
            xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
            row.append(Vector((side * xm, y, z_m)) - pv)
        g_dm.append(row)
    objs.append(create_mesh_object(f"{d_name}_RubStrip", build_grid_bmesh(g_dm),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    # 6. МАТОВО-ЧЁРНЫЕ наружные ручки дверей VW Sharan I (1995–1999, фото 09 & 01!)
    y_h = 0.120 if is_front else -0.840
    z_h = 0.890 if is_front else 0.905
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    g_hdl = []
    h_py = [0.068, 0.050, 0.020, -0.018, -0.048, -0.064]
    h_px = [-0.003, 0.015, 0.021, 0.021, 0.015, -0.003]
    sec_xz = [(-0.0048, -0.011), (0.0048, -0.011), (0.0048, 0.011), (-0.0048, 0.011)]
    for iy_h in range(len(h_py)):
        yy = y_h + h_py[iy_h]
        xx_c = BS.eval_body_side_x(yy, z_h, include_wheel_flare=False) + h_px[iy_h]
        g_hdl.append([Vector((side * (xx_c + sx), yy, z_h + sz)) - pv for (sx, sz) in sec_xz])
    hdl_o = create_mesh_object(f"{d_name}_Exterior_Handle", build_grid_bmesh(g_hdl, closed_v=True),
                               mat_name="trim_black_matte", col=col, parent=piv_emp, smooth=True, edge_split_deg=None)
    add_subsurf(hdl_o, 1, 2)
    objs.append(hdl_o)
    cap_h = make_box(f"{d_name}_Handle_Cap", size=(0.018, 0.032, 0.024),
                     location=Vector((side * (x_h + 0.008), y_h - 0.078, z_h)) - pv,
                     bevel=0.005, bevel_segs=3, mat_name="trim_black_matte", col=col, parent=piv_emp)
    add_subsurf(cap_h, 1, 1)
    objs.append(cap_h)
    if is_front and side < 0:
        objs.append(make_cylinder(f"{d_name}_Key_Cylinder", radius=0.005, depth=0.004, segments=16,
                                  axis="X", location=Vector((side * (x_h + 0.018), y_h - 0.078, z_h)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))

    # 7. Симметричные округлые наружные зеркала VW Sharan I (в переднем углу передней двери за форточкой, фото 01!)
    if is_front:
        y_mir, z_mir = 0.895, 1.072
        x_mb = BS.eval_greenhouse_side_x(y_mir, z_mir)
        objs.append(make_box(f"{d_name}_Mirror_Sail", size=(0.022, 0.115, 0.088),
                             location=Vector((side * (x_mb - 0.004), y_mir + 0.006, z_mir - 0.008)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"{d_name}_Mirror_Arm", size=(0.056, 0.046, 0.026),
                             location=Vector((side * (x_mb + 0.026), y_mir - 0.010, z_mir - 0.006)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        mir_loc = Vector((side * (x_mb + 0.115), y_mir - 0.024, z_mir + 0.012)) - pv
        g_mir = []
        n_ring = 28
        rings = [
            ( 0.058, 0.009, 0.007), ( 0.046, 0.052, 0.038),
            ( 0.024, 0.080, 0.055), (-0.002, 0.090, 0.060),
            (-0.026, 0.090, 0.058), (-0.030, 0.086, 0.055),
            (-0.029, 0.078, 0.050), (-0.018, 0.074, 0.046),
            (-0.015, 0.006, 0.005),
        ]
        for yy, rx, rz in rings:
            row = []
            for k in range(n_ring):
                a = 2.0 * math.pi * k / n_ring
                ca, sa = math.cos(a), math.sin(a)
                sx = math.copysign(abs(ca) ** 0.82, ca) * rx
                sz = math.copysign(abs(sa) ** 0.82, sa) * rz
                t_out = max(0.0, (sx * side + rx) / max(2.0 * rx, 0.01))
                sz *= (1.0 - 0.12 * (t_out ** 1.5))
                row.append(Vector((sx, yy, sz)))
            g_mir.append(row)
        mir_o = create_mesh_object(f"{d_name}_Mirror_Housing", build_grid_bmesh(g_mir, closed_v=True),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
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
                    sx = math.copysign(abs(ca) ** 0.82, ca) * rx_p * sc
                    sz = math.copysign(abs(sa) ** 0.82, sa) * rz_p * sc
                    t_out = max(0.0, (sx * side + rx_p) / max(2.0 * rx_p, 0.01))
                    sz *= (1.0 - 0.12 * (t_out ** 1.5))
                    row.append(Vector((sx, yy, sz)))
                gp.append(row)
            return create_mesh_object(pname, build_grid_bmesh(gp, closed_v=True), mat_name=mat_nm,
                                      col=col, parent=piv_emp, smooth=True, edge_split_deg=40.0,
                                      location=mir_loc, rotation=(0.0, 0.0, side * 0.12))

        objs.append(_make_se_plate(f"{d_name}_Mirror_FrameInner", 0.068, 0.042, -0.0235, -0.0265, "trim_black_matte"))
        objs.append(_make_se_plate(f"{d_name}_Mirror_Glass",      0.064, 0.039, -0.0268, -0.0288, "mirror_chrome"))

    # 8. Кованые петли, гофра проводки, ограничитель и замок двери
    for hz in [0.450, 0.820]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.048, 0.042, 0.056),
                             location=Vector((side * 0.820, y_f - 0.004, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.006, depth=0.062,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.828, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.016, depth=0.115, segments=14,
                              axis="Y", location=Vector((side * 0.798, y_f + 0.018, 0.680)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Check_Strap", size=(0.036, 0.098, 0.022),
                         location=Vector((side * 0.812, y_f + 0.012, 0.600)) - pv, bevel=0.003,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    y_latch = (y_r + 0.012) if is_front else (S.Y_DOOR_R_REAR + 0.018)
    z_latch = 0.760 if is_front else 0.780
    x_latch = BS.eval_body_side_x(y_latch, z_latch, include_wheel_flare=False) - 0.034
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.026, 0.018, 0.084),
                         location=Vector((side * x_latch, y_latch, z_latch)) - pv, bevel=0.003,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_hood(col, root_parent):
    """
    Короткий круто покатый однообъёмный капот VW Sharan I (7M, фото 01 & 07):
    - плавно продолжает угол огромного лобового стекла от Y=1.375 до решётки Y=2.222;
    - чистая передняя кромка БЕЗ выемки Golf IV (эмблема VW стоит прямо в чёрной 3-ламельной решётке!);
    - конформная деколь DriveSim.org + внутренний каркас, шумоизоляция, замок, форсунки и газовый упор!
    """
    pv = Vector(S.PIVOT_HOOD)
    piv_emp = make_empty("Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=root_parent, size=0.03)
    objs = []

    nx, ny = 34, 22
    y_start = S.Y_COWL + 0.020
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
                                  build_grid_bmesh(grid_h, flange_depth=0.018, flange_dir=(0, 0, -1)),
                                  mat_name="paint_candy_white", col=col, parent=piv_emp,
                                  smooth=True, edge_split_deg=50.0)
    add_subsurf(hood_obj, 1, 1)
    objs.append(hood_obj)

    # Крупная конформная виниловая надпись "DriveSim.org" на покатом капоте Sharan!
    nu_hd, nv_hd = 18, 8
    u_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec = []
    for v in v_hd:
        yy = 2.090 - v * (2.090 - 1.820)
        row = []
        for u in u_hd:
            xx = 0.38 - u * 0.76
            zz = BS.eval_hood_z(xx, yy) + 0.0032
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec.append(row)
    objs.append(make_conformal_decal("Hood_Decal_DriveSim", g_dec, u_hd, v_hd,
                                     "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # Внутренний каркас жёсткости + войлочный мат шумоизоляции
    grid_hi = []
    for iy in range(12):
        ty = iy / 11.0
        y = (y_start + 0.03) + (2.14 - y_start) * ty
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
        y = 1.48 + (2.04 - 1.48) * iy / 7.0
        row = [Vector((-0.52 + 1.04 * ix / 9.0, y, BS.eval_hood_z(-0.52 + 1.04 * ix / 9.0, y) - 0.025)) - pv
               for ix in range(10)]
        g_ins.append(row)
    ins_o = create_mesh_object("Hood_Insulation_Pad", build_grid_bmesh(g_ins),
                               mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True)
    add_solidify(ins_o, thickness=0.008, offset=-1.0)
    objs.append(ins_o)

    # Замок, петли, форсунки омывателя (как на фото 01!), соосный газовый упор
    objs.append(make_box("Hood_Striker_Plate", size=(0.100, 0.040, 0.010),
                         location=Vector((0.0, 2.135, 0.742)) - pv, bevel=0.002,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_Striker_Hook", radius=0.0055, depth=0.036, segments=12,
                              axis="Z", location=Vector((0.0, 2.135, 0.722)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.018, 0.130, 0.028),
                             location=Vector((side * 0.670, 1.440, 1.005)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.022, 0.030, 0.010),
                             location=Vector((side * 0.30, 1.435, BS.eval_hood_z(0.30, 1.435) + 0.003)) - pv, bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_GasStrut_Body", radius=0.009, depth=0.22, segments=14,
                              axis="Y", location=Vector((-0.660, 1.66, 0.925)) - pv,
                              rotation=(-0.34, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_GasStrut_Rod", radius=0.0042, depth=0.18, segments=12,
                              axis="Y", location=Vector((-0.660, 1.80, 0.925 - 0.14 * math.sin(0.34))) - pv,
                              rotation=(-0.34, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))
    objs.append(make_box("Hood_GasStrut_Bracket", size=(0.024, 0.036, 0.044),
                         location=Vector((-0.660, 1.56, 0.960)) - pv, bevel=0.003,
                         mat_name="paint_white_inner", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_tailgate_sharan(col, root_parent):
    """
    ВЫСОКАЯ ОКРУГЛАЯ 5-Я ДВЕРЬ МИНИВЭНА VW SHARAN I (7M, 1995–1999 Original Shape, ФОТО 09!):
    - пивот наверху у крыши (Y=-2.048, Z=1.712), открывается ВВЕРХ на 2 газовых упорах!
    - КУЛЬТОВАЯ СПЛОШНАЯ ГОРИЗОНТАЛЬНАЯ ЗАДНЯЯ СВЕТОВАЯ БЛЕНДА (Z=0.806..1.024):
      * по центру тёмно-дымчатая глянцевая панель с утопленным евро-номером WOB SH 197 (DriveSim.org);
      * слева и справа от номера — внутренние секции задних фонарей (верх: дымчато-прозрачный ЗХ + рубин,
        низ: ярко-рубиновый стоп/ПТФ), бесшовно стыкующиеся с наружными угловыми фонарями крыльев!
    - небольшая 3D-эмблема VW ровно НАД тёмной блендой (Z=1.068, фото 09!);
    - утопленная матово-чёрная ручка открывания багажника по центру ПОД блендой (Z=0.678, фото 09!);
    - 3D-шильдики SHARAN (слева) и TDI (с красной I справа, 110 л.с. AFN — фото 09!);
    - огромное закруглённое заднее окно (БЕЗ стекла!) с горизонтальным задним дворником!
    """
    pv = Vector(S.PIVOT_TAILGATE)
    piv_emp = make_empty("Tailgate_Pivot", location=S.PIVOT_TAILGATE, col=col, parent=root_parent, size=0.03)
    objs = []

    # 1. Нижняя и верхняя окрашенные части 5-й двери (Z=0.568..1.116) с углублением под сплошную световую бленду!
    nx, nz_l = 28, 16
    grid_low = []
    for iz in range(nz_l):
        tz = iz / (nz_l - 1)
        z = 0.568 + tz * (1.116 - 0.568)
        x_lim = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            y = BS.eval_rear_face_y(x, z)
            # Глубокая ниша под всю сплошную световую бленду (Z=0.805..1.025) — 0 просвечивания белой панели!
            if 0.802 < z < 1.028:
                vf = min(1.0, min(z - 0.802, 1.028 - z) / 0.014)
                y += 0.036 * vf
            row.append(Vector((x, y, z)) - pv)
        grid_low.append(row)
    tg_low = create_mesh_object("Tailgate_Lower_OuterSkin",
                                build_grid_bmesh(grid_low, flange_depth=0.038, flange_dir=(0, 1, 0)),
                                mat_name="paint_candy_white", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=None)
    add_subsurf(tg_low, 1, 2)
    objs.append(tg_low)

    # Внутренняя тёмно-серая обшивка 5-й двери + замок
    g_ti = [[p + Vector((0.0, 0.046, 0.0)) for p in row[2:-2:2]] for row in grid_low[1:-1:2]]
    objs.append(create_mesh_object("Tailgate_Inner_TrimPanel", build_grid_bmesh(g_ti),
                                   mat_name="interior_grey_plastic", col=col, parent=piv_emp, smooth=True))
    objs.append(make_box("Tailgate_Latch_Mechanism", size=(0.078, 0.042, 0.046),
                         location=Vector((0.0, -2.248, 0.600)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    # ========================================================================
    # 2. КУЛЬТОВАЯ СПЛОШНАЯ ГОРИЗОНТАЛЬНАЯ БЛЕНДА + ВНУТРЕННИЕ ФОНАРИ SHARAN I (ФОТО 09!)
    #    Высота Z = 0.812..1.018 во всю ширину 5-й двери, 0 просвечивания белой двери!
    # ========================================================================
    z_bl_bot, z_bl_mid, z_bl_top = 0.812, 0.915, 1.018

    def _tg_strip_mesh(sname, x0, x1, z0, z1, y_off, mat_nm, nx_s=10, nz_s=4):
        g = []
        for iz in range(nz_s):
            z = z0 + (z1 - z0) * iz / (nz_s - 1)
            row = []
            for ix in range(nx_s):
                x = x0 + (x1 - x0) * ix / (nx_s - 1)
                y = BS.eval_rear_face_y(x, z) + y_off
                row.append(Vector((x, y, z)) - pv)
            g.append(row)
        o = create_mesh_object(sname, build_grid_bmesh(g, flange_depth=0.022, flange_dir=(0, 1, 0)),
                               mat_name=mat_nm, col=col, parent=piv_emp, smooth=True, edge_split_deg=48.0)
        assign_planar_uv(o.data, axis="Y")
        return o

    # 2а) Центральная тёмно-дымчатая глянцевая бленда вокруг госномера (|x| <= 0.308)
    objs.append(_tg_strip_mesh("Tailgate_SmokedBlende_Center", -0.308, 0.308, z_bl_bot, z_bl_top,
                               -0.004, "taillight_smoked_blende", nx_s=16, nz_s=6))

    # 2б) Внутренние световые секции фонарей на 5-й двери (слева и справа от номера, |x| = 0.306..0.602!)
    for side, tag in [(-1, "L"), (1, "R")]:
        x_in_b = 0.306
        x_out_b = BS.eval_tailgate_width_x(0.915) - S.PANEL_GAP - 0.002
        xa = side * x_in_b
        xb = side * x_out_b
        x_lo, x_hi = (xb, xa) if side < 0 else (xa, xb)
        # Верхняя часть: тёмно-дымчатый фонарь ЗХ рядом с номером + рубиновый сегмент снаружи (1-в-1 по фото 09!)
        x_rev_mid = side * 0.450
        xr_lo, xr_hi = (x_rev_mid, xa) if side < 0 else (xa, x_rev_mid)
        xs_lo, xs_hi = (xb, x_rev_mid) if side < 0 else (x_rev_mid, xb)
        objs.append(_tg_strip_mesh(f"Tailgate_InnerReverse_Refl_{tag}", xr_lo, xr_hi, z_bl_mid + 0.003, z_bl_top - 0.003,
                                   -0.001, "headlight_dark_chrome", nx_s=6, nz_s=3))
        objs.append(_tg_strip_mesh(f"Tailgate_InnerReverse_Lens_{tag}", xr_lo, xr_hi, z_bl_mid + 0.002, z_bl_top - 0.002,
                                   -0.008, "taillight_smoked", nx_s=6, nz_s=3))
        objs.append(_tg_strip_mesh(f"Tailgate_InnerTopRed_Refl_{tag}", xs_lo, xs_hi, z_bl_mid + 0.003, z_bl_top - 0.003,
                                   -0.001, "taillight_reflector_red", nx_s=6, nz_s=3))
        objs.append(_tg_strip_mesh(f"Tailgate_InnerTopRed_Lens_{tag}", xs_lo, xs_hi, z_bl_mid + 0.002, z_bl_top - 0.002,
                                   -0.008, "taillight_red", nx_s=6, nz_s=3))
        objs.append(_tg_strip_mesh(f"Tailgate_InnerBotRed_Refl_{tag}", x_lo, x_hi, z_bl_bot + 0.003, z_bl_mid - 0.003,
                                   -0.001, "taillight_reflector_red", nx_s=10, nz_s=3))
        objs.append(_tg_strip_mesh(f"Tailgate_InnerBotRed_Lens_{tag}", x_lo, x_hi, z_bl_bot + 0.002, z_bl_mid - 0.002,
                                   -0.008, "taillight_red", nx_s=10, nz_s=3))
        objs.append(_tg_strip_mesh(f"Tailgate_InnerLamp_Divider_{tag}", x_lo, x_hi, z_bl_mid - 0.003, z_bl_mid + 0.003,
                                   -0.010, "trim_black_matte", nx_s=8, nz_s=2))

    x_bar_lim = BS.eval_tailgate_width_x(0.915) - S.PANEL_GAP - 0.002
    objs.append(_tg_strip_mesh("Tailgate_Blende_TopBorder", -x_bar_lim, x_bar_lim, z_bl_top - 0.003, z_bl_top + 0.005,
                               -0.010, "trim_black_matte", nx_s=20, nz_s=2))
    objs.append(_tg_strip_mesh("Tailgate_Blende_BotBorder", -x_bar_lim, x_bar_lim, z_bl_bot - 0.005, z_bl_bot + 0.003,
                               -0.010, "trim_black_matte", nx_s=20, nz_s=2))

    # 2в) Задний евро-номер WOB SH 197 + 4-сторонняя рамка DriveSim.org + подсветка прямо в центре тёмной бленды!
    z_pl_c = 0.912
    y_pl_c = BS.eval_rear_face_y(0.0, z_pl_c) - 0.011
    dy_pl_s = BS.eval_rear_face_y(0.0, z_pl_c + 0.05) - BS.eval_rear_face_y(0.0, z_pl_c - 0.05)
    tilt_pl = -math.atan2(dy_pl_s, 0.10)
    rpl_piv = make_empty("Rear_License_Plate_Pivot", location=Vector((0.0, y_pl_c, z_pl_c)) - pv,
                         rotation=(tilt_pl, 0.0, 0.0), col=col, parent=piv_emp, size=0.02)
    objs.append(make_box("Rear_License_Plate_Backing", size=(0.532, 0.008, 0.132),
                         location=(0.0, 0.004, -0.005), bevel=0.0015,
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
        objs.append(make_box(f"Tailgate_PlateLight_Housing_{stag}", size=(0.062, 0.018, 0.012),
                             location=(x_sc * 0.65, -0.002, 0.078), bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=rpl_piv))

    # 3. Утопленная чёрная ручка открывания багажника ПОД световой блендой (фото 09!)
    z_hdl = 0.680
    y_hdl = BS.eval_rear_face_y(0.0, z_hdl) - 0.002
    objs.append(make_box("Tailgate_PullHandle_Pocket", size=(0.128, 0.022, 0.048),
                         location=Vector((0.0, y_hdl + 0.004, z_hdl)) - pv, bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_box("Tailgate_PullHandle_Bar", size=(0.102, 0.018, 0.020),
                         location=Vector((0.0, y_hdl - 0.005, z_hdl + 0.006)) - pv, bevel=0.005,
                         mat_name="rubber_black", col=col, parent=piv_emp))

    # 4. Малая 3D-эмблема VW ровно НАД тёмной блендой по центру (фото 09!)
    z_vw = 1.072
    y_vw = BS.eval_rear_face_y(0.0, z_vw) - 0.005
    dy_vw = BS.eval_rear_face_y(0.0, z_vw + 0.05) - BS.eval_rear_face_y(0.0, z_vw - 0.05)
    tilt_vw = -math.atan2(dy_vw, 0.10)
    tvw_piv = make_empty("Tailgate_VW_Emblem_Pivot", location=Vector((0.0, y_vw, z_vw)) - pv,
                         rotation=(tilt_vw, 0.0, 0.0), col=col, parent=piv_emp, size=0.02)
    objs.append(make_cylinder("Tailgate_VW_Emblem_Base", radius=0.036, depth=0.006, segments=32,
                              axis="Y", location=(0.0, 0.0, 0.0), mat_name="gloss_black", col=col, parent=tvw_piv))
    objs.append(make_hollow_cylinder("Tailgate_VW_Emblem_Ring", r_outer=0.043, r_inner=0.036, depth=0.009,
                                     segments=32, axis="Y", location=(0.0, -0.001, 0.0),
                                     mat_name="chrome", col=col, parent=tvw_piv))
    for (p1, p2) in [
        ((-0.022, 0.028), (-0.008, -0.028)), ((-0.008, -0.028), (0.000, -0.002)),
        ((0.000, -0.002), (0.008, -0.028)), ((0.008, -0.028), (0.022, 0.028)),
        ((-0.014, 0.031), (0.000, 0.005)), ((0.000, 0.005), (0.014, 0.031)),
    ]:
        objs.append(make_tube_along_points("Tailgate_VW_Stroke",
                                           [Vector((p1[0], -0.005, p1[1])), Vector((p2[0], -0.005, p2[1]))],
                                           radius=0.0030, segments=8, samples=4,
                                           mat_name="chrome", col=col, parent=tvw_piv))

    # 5. Настоящие 3D-шильдики SHARAN (слева) и TD (хром) + I (красная — 110 л.с. AFN!) справа (фото 09!)
    def make_3d_badge(bname, text_str, x_w, z_w, mat_nm, size=0.032):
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
        fo.location = Vector((x_w, y_c - 0.007, z_w)) - pv
        fo.rotation_euler = (math.pi / 2.0 + math.atan(dy_dz), 0.0, math.atan(dy_dx))
        fo.data.materials.append(get_material(mat_nm))
        col.objects.link(fo)
        fo.parent = piv_emp
        return fo

    objs.append(make_3d_badge("Badge_SHARAN_3D", "SHARAN", -0.475, 0.745, "chrome", size=0.031))
    objs.append(make_3d_badge("Badge_TD_3D",     "TD",      0.465, 0.745, "chrome", size=0.034))
    objs.append(make_3d_badge("Badge_I_3D",      "I",       0.496, 0.745, "badge_red", size=0.034))

    # 6. Верхняя высокая П-образная рама 5-й двери вокруг огромного заднего окна (БЕЗ СТЕКЛА!)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_ts = []
        for iz in range(12):
            tz = iz / 11.0
            z = 1.112 + tz * (1.702 - 1.112)
            x_out = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
            x_in = x_out - 0.072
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
                                       mat_name="paint_candy_white", col=col, parent=piv_emp,
                                       smooth=True, edge_split_deg=45.0))

    # Верхняя перекладина 5-й двери (Z=1.638..1.712) + 3-й стоп-сигнал!
    g_sp = []
    for iz, (z_sp, dy_sp) in enumerate([(1.635, 0.0), (1.694, -0.020), (1.712, 0.015), (1.702, 0.054), (1.640, 0.038)]):
        x_lim = BS.eval_tailgate_width_x(min(z_sp, 1.705)) - S.PANEL_GAP
        row = []
        for ix in range(16):
            u = -1.0 + 2.0 * ix / 15.0
            x = u * x_lim
            y = BS.eval_rear_face_y(x, min(z_sp, 1.705)) + dy_sp
            z_cur = z_sp + 0.014 * (1.0 - u * u) if iz in (1, 2) else z_sp
            row.append(Vector((x, y, z_cur)) - pv)
        g_sp.append(row)
    objs.append(create_mesh_object("Tailgate_Upper_Header", build_grid_bmesh(g_sp, closed_u=True),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=48.0))
    objs.append(make_box("Tailgate_Third_BrakeLight", size=(0.30, 0.018, 0.024),
                         location=Vector((0.0, BS.eval_rear_face_y(0.0, 1.682) - 0.012, 1.678)) - pv,
                         bevel=0.004, mat_name="badge_red", col=col, parent=piv_emp))

    # Чёрный периметральный уплотнитель открытого заднего окна (БЕЗ СТЕКЛА!)
    rw_pts = []
    for k in range(8):
        x = -0.50 + 1.00 * k / 7.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 1.120) + 0.004, 1.120)) - pv)
    for k in range(1, 8):
        t = k / 7.0
        z = 1.120 + t * (1.635 - 1.120)
        x = BS.eval_tailgate_width_x(z) - 0.076
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.004, z)) - pv)
    for k in range(1, 8):
        x = 0.46 - 0.92 * k / 7.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 1.635) + 0.004, 1.635)) - pv)
    for k in range(1, 7):
        t = k / 6.0
        z = 1.635 - t * (1.635 - 1.120)
        x = -(BS.eval_tailgate_width_x(z) - 0.076)
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.004, z)) - pv)
    objs.append(make_tube_along_points("Tailgate_RearWindow_Seal", rw_pts, radius=0.007, segments=8,
                                       samples=len(rw_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=piv_emp))

    # Задний дворник минивэна (лежит горизонтально у нижней кромки окна, поводок налево — фото 09!)
    y_rw_p = BS.eval_rear_face_y(0.0, 1.126)
    objs.append(make_cylinder("Tailgate_Wiper_Spindle", radius=0.012, depth=0.024, segments=14,
                              axis="Y", location=Vector((0.0, y_rw_p - 0.008, 1.126)) - pv,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_tube_along_points(
        "Tailgate_Wiper_Arm",
        [Vector((0.0, y_rw_p - 0.018, 1.126)) - pv, Vector((-0.38, y_rw_p - 0.016, 1.142)) - pv],
        radius=0.0065, segments=8, samples=8, mat_name="trim_black_matte", col=col, parent=piv_emp
    ))
    objs.append(make_tube_along_points(
        "Tailgate_Wiper_Blade",
        [Vector((-0.14, y_rw_p - 0.012, 1.136)) - pv, Vector((-0.46, y_rw_p - 0.010, 1.148)) - pv],
        radius=0.0068, segments=6, samples=6, mat_name="rubber_black", col=col, parent=piv_emp
    ))

    # Два газовых упора высокой 5-й двери минивэна
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"Tailgate_GasStrut_Body_{tag}", radius=0.009, depth=0.28, segments=12,
                                  axis="Z", location=Vector((side * 0.545, -2.120, 1.48)) - pv,
                                  rotation=(-0.22, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Tailgate_GasStrut_Rod_{tag}", radius=0.0042, depth=0.24, segments=10,
                                  axis="Z", location=Vector((side * 0.545, -2.165, 1.28)) - pv,
                                  rotation=(-0.22, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))

    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает весь кузов VW Sharan I (7M) и 6 открываемых панелей, возвращает словарь пивотов."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=2.082,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.001, is_front=True,
                             col=col_body, parent=root_parent)
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=-0.960,
                             y_rear_limit=-2.142, is_front=False,
                             col=col_body, parent=root_parent)
        # Янтарный овальный боковой повторитель поворота на переднем крыле (фото 01 & 09!)
        y_rep, z_rep = 1.045, 0.835
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=False) + 0.004
        make_box(f"Side_Repeater_Amber_{tag}", size=(0.011, 0.056, 0.024),
                 location=(side * x_rep, y_rep, z_rep), bevel=0.008,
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
    pivots["Tailgate"], _ = _build_tailgate_sharan(col_clos, root_parent)
    return pivots
