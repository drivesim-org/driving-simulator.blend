# -*- coding: utf-8 -*-
"""
Class-A кузов и 6 открываемых панелей 5-дверного хэтчбека VW Polo III (6N, 1998):
- 4 двери с монолитными П-образными оконными рамками (БЕЗ оконных стёкол!), узкими чёрными молдингами,
  чёрными ручками, характерной форточкой 5-дверного Polo и крупной надписью DriveSim.org на передних дверях;
- капот 6N с ПРЯМОЙ передней кромкой (без выреза под VW!), надписью DriveSim.org и внутренним каркасом;
- крутая 5-я дверь хэтчбека с открытым проёмом заднего стекла, дворником, номером WOB P6 198 на двери,
  утопленной чёрной ручкой с личинкой, эмблемой VW, 3D-шильдиками POLO и SDI;
- гладкие окрашенные бамперы 6N (передний с нижней чёрной решёткой, задний с крупной надписью DriveSim.org);
- массивная наклонная C-стойка хэтчбека (БЕЗ рейлингов), круглый лючок бензобака, оранжевые повторители на крыльях.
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


def _build_radial_fender(name, side, y_front_limit, y_rear_limit, is_front, col, parent=None):
    """Переднее или компактное заднее крыло 5-дверного хэтчбека VW Polo III (6N) с чистой радиальной топологией."""
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    n_ang, n_rad = 40, 8
    ang_start = math.radians(-14.0) if is_front else math.radians(10.0)
    ang_end = math.radians(165.0) if is_front else math.radians(194.0)
    z_bumper_seam = 0.520
    phi_seam_f = math.pi - math.asin((z_bumper_seam - z_ax) / r_arch)
    phi_seam_r = math.asin((z_bumper_seam - z_ax) / r_arch)
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_s = (BS.eval_z_belt(1.52) - z_ax) / _cz_s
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
                y0 = y_seam_arch_f + t_seg * (1.655 - y_seam_arch_f)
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
                    y_edge = 1.665 + 0.044 * (tz_hl ** 1.15)
            elif in_rear_corner:
                t_seg = (phi_seam_r - phi) / max(1e-4, phi_seam_r - ang_start)
                y_top_cut = BS.eval_tl_side_cut_y(0.845)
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
                        s_door_arc = r_arch + 0.0115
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

                if is_front and y_edge > 1.65:
                    tz_hl = max(0.0, min(1.0, (z_edge - z_bumper_seam) / max(0.05, BS.eval_z_belt(y_front_limit) - z_bumper_seam)))
                    y_edge = min(y_edge, 1.665 + 0.044 * (tz_hl ** 1.15))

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
    obj = create_mesh_object(name, build_grid_bmesh(grid), mat_name="paint_candy_white",
                             col=col, parent=parent, smooth=True, edge_split_deg=None)
    add_subsurf(obj, levels=1, render_levels=2)

    if is_front:
        g_shelf = []
        y_s0, y_s1 = S.Y_DOOR_F_FRONT + 0.002, 1.708
        for iy in range(16):
            ty_s = iy / 15.0
            y_p = y_s0 + (y_s1 - y_s0) * ty_s
            x_out = BS.eval_x_belt(y_p)
            x_in = BS.eval_hood_seam_x(y_p) + S.PANEL_GAP
            z_out = BS.eval_z_belt(y_p)
            z_in = BS.eval_hood_z(x_in, y_p)
            z_drop = -0.004 * max(0.0, (ty_s - 0.88) / 0.12) ** 2
            row_s = [Vector((side * (x_out * (1.0 - ix / 4.0) + x_in * (ix / 4.0)),
                             y_p, (z_out * (1.0 - ix / 4.0) + z_in * (ix / 4.0)) + z_drop)) for ix in range(5)]
            row_s.append(Vector((side * x_in, y_p, z_in - 0.018)))
            g_shelf.append(row_s)
        sh_o = create_mesh_object(f"{name}_TopShelf", build_grid_bmesh(g_shelf),
                                  mat_name="paint_candy_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_o, 1, 1)
    else:
        # Белое закруглённое плечо заднего крыла СТРОГО НАД задним фонарём Polo 6N (Z=0.840..0.892) — 0 плавников!
        g_cap = []
        y_cut_top = BS.eval_tl_side_cut_y(0.845)
        for iz in range(6):
            tv = iz / 5.0
            row_c = []
            for ix in range(14):
                u = ix / 13.0
                z_top_u = 0.890 * (1.0 - u) + BS.eval_z_belt(y_cut_top) * u
                z_c = 0.840 * (1.0 - tv) + z_top_u * tv
                x_in = BS.eval_tailgate_width_x(z_c) + S.PANEL_GAP
                x_side = BS.eval_body_side_x(y_cut_top, min(z_c, BS.eval_z_belt(y_cut_top)), include_wheel_flare=False)
                x_cor = max(x_in + 0.04, x_side - 0.044)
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
                                   mat_name="paint_candy_white", col=col, parent=parent,
                                   smooth=True, edge_split_deg=50.0)
        add_subsurf(cap_o, 1, 1)
    return obj


def _build_front_bumper_6n(col, parent=None):
    """
    Рестайлинговый передний бампер VW Polo III GP (6N2, 2000) — 1-в-1 с фото 11:
    - выраженная верхняя накладка-молдинг в цвет кузова с чётким теневым швом;
    - КРУПНАЯ 3-СЕКЦИОННАЯ ЧЁРНАЯ СОТОВАЯ НИЖНЯЯ РЕШЁТКА во всю ширину бампера
      (большая центральная трапеция + 2 боковых воздухозаборника, разделённые белыми перемычками!).
    """
    objs = []
    n_s = 64

    def bumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.704 * math.sin(u * math.pi * 0.5))
            y = BS.eval_front_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_front_face_y(0.704, z)
            dz_f = z - S.TIRE_RADIUS
            y_arch_end = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.704 + 0.038 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Белая скорлупа переднего бампера 6N2 с 3-секционным нижним вырезом и защитным молдингом!
    z_levels_w = [0.214, 0.232, 0.326, 0.348, 0.438, 0.448, 0.486, 0.496, 0.517]
    grid_w = []
    for iz, z in enumerate(z_levels_w):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            a = abs(s)
            p = bumper_pt(s, z)
            # Глубокий 3-секционный вырез нижней решётки Polo 6N2 (Z=0.232..0.326):
            # центр |s|<0.34 и два боковых окна 0.41<|s|<0.68!
            if iz in (1, 2):
                k_c = max(0.0, min(1.0, (0.34 - a) / 0.032))
                k_s = max(0.0, min(1.0, min(a - 0.41, 0.68 - a) / 0.028)) if (0.41 < a < 0.68) else 0.0
                k_r = max(k_c, k_s)
                if k_r > 0.0:
                    p.y -= 0.042 * k_r
            # Фирменная верхняя накладка-молдинг бампера 6N2 (Z=0.448..0.486 с чётким контурным швом!)
            if iz in (5, 6):
                p.y += 0.008 * max(0.0, 1.0 - (a / 0.96) ** 3)
            elif iz in (4, 7):
                p.y -= 0.004 * max(0.0, 1.0 - (a / 0.96) ** 3)
            row.append(p)
        grid_w.append(row)
    grid_w.append([Vector((p.x * 0.97, p.y - 0.030, 0.517)) for p in grid_w[-1]])
    fb_obj = create_mesh_object("Front_Bumper_White_6N2", build_grid_bmesh(grid_w),
                                mat_name="paint_candy_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=48.0)
    add_subsurf(fb_obj, 1, 1)
    objs.append(fb_obj)

    # 2. Тонкая чёрная нижняя губа (Z=0.160..0.226 — плотно входит в скорлупу Z>=0.214, 0 мм BVH!)
    z_lip = [0.160, 0.180, 0.202, 0.226]
    grid_lip = []
    for iz, z in enumerate(z_lip):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            if iz == 0:
                p.y -= 0.026 * max(0.0, 1.0 - abs(s))
                p.x *= 0.96
            row.append(p)
        grid_lip.append(row)
    objs.append(create_mesh_object("Front_Bumper_Lower_Lip", build_grid_bmesh(grid_lip),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 3. 3-секционная чёрная сотовая нижняя решётка Polo 6N2 (центр + левая + правая секции, строго внутри прорезей!)
    for s0, s1, stag in [(-0.315, 0.315, "Center"), (-0.655, -0.435, "Left"), (0.435, 0.655, "Right")]:
        g_bg = []
        for z in [0.232, 0.326]:
            row = []
            for i in range(18):
                s = s0 + (s1 - s0) * i / 17.0
                p = bumper_pt(s, z)
                p.y -= 0.030
                row.append(p)
            g_bg.append(row)
        objs.append(create_mesh_object(f"Front_Lower_Intake_6N2_{stag}", build_grid_bmesh(g_bg),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        for il, z_lam in enumerate([0.254, 0.279, 0.304]):
            g_lam = []
            for dz, dy in [(-0.0028, -0.028), (-0.0028, -0.014), (0.0028, -0.014), (0.0028, -0.028)]:
                row = []
                for i in range(16):
                    s = (s0 + 0.010) + ((s1 - 0.010) - (s0 + 0.010)) * i / 15.0
                    p = bumper_pt(s, z_lam + dz)
                    p.y += dy
                    row.append(p)
                g_lam.append(row)
            objs.append(create_mesh_object(f"Front_Lower_Mesh_6N2_{stag}_{il+1}",
                                           build_grid_bmesh(g_lam, closed_u=True),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
    return objs


def _build_rear_bumper_6n(col, parent=None):
    """
    Рестайлинговый задний бампер VW Polo III GP (6N2, 2000) — ГЛАВНОЕ ОТЛИЧИЕ КОРМЫ 1-в-1 с фото 12:
    - верхняя окрашенная защитная накладка-молдинг с чётким контурным швом;
    - ГЛУБОКАЯ НИША ПОД НОМЕР WOB P2 200 ПРЯМО В ВЕРХНЕЙ ЧАСТИ БАМПЕРА (Z=0.342..0.464) + рамка DriveSim.org!;
    - крупная чистая конформная надпись 'DriveSim.org' на гладкой нижней части бампера ПОД номером (Z=0.228..0.324)!
    """
    objs = []
    n_s = 64

    def rbumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.704 * math.sin(u * math.pi * 0.5))
            y = BS.eval_rear_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_rear_face_y(0.704, z)
            dz_r = z - S.TIRE_RADIUS
            y_arch_end = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.704 + 0.038 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    z_levels = [0.220, 0.268, 0.332, 0.346, 0.402, 0.458, 0.470, 0.506, 0.517]
    grid_rb = []
    for iz, z in enumerate(z_levels):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            a = abs(s)
            p = rbumper_pt(s, z)
            # ГЛУБОКАЯ НИША ПОД ЗАДНИЙ НОМЕР В БАМПЕРЕ 6N2 (Z=0.346..0.458, |x| < 0.285)!
            if iz in (3, 4, 5) and abs(p.x) < 0.292:
                ef = min(1.0, (0.292 - abs(p.x)) / 0.024)
                p.y += 0.032 * ef
            # Верхняя защитная накладка-молдинг заднего бампера 6N2 (Z=0.470..0.506)
            if iz == 7:
                p.y -= 0.009 * max(0.0, 1.0 - (a / 0.96) ** 3)
            elif iz == 6:
                p.y += 0.003 * max(0.0, 1.0 - (a / 0.96) ** 3)
            row.append(p)
        grid_rb.append(row)
    shelf = []
    for i, p in enumerate(grid_rb[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.048 * max(0.0, 1.0 - (abs(s) / 0.80) ** 2) + 0.012
        shelf.append(Vector((p.x * (1.0 - 0.03 * (1.0 - abs(s))), p.y + fl, 0.517)))
    grid_rb.append(shelf)
    rb_obj = create_mesh_object("Rear_Bumper_White_6N2", build_grid_bmesh(grid_rb),
                                mat_name="paint_candy_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=48.0)
    add_subsurf(rb_obj, 1, 1)
    objs.append(rb_obj)

    # Нижняя чёрная юбка заднего бампера (Z=0.194..0.226 — стыкуется со скорлупой Z>=0.220!)
    z_val = [0.194, 0.210, 0.226]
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

    # ЗАДНИЙ НОМЕР WOB P2 200 В НИШЕ ЗАДНЕГО БАМПЕРА 6N2 (1-в-1 с фото 12!) + 2 плафончика подсветки!
    z_pl_c = 0.405
    y_pl_c = BS.eval_rear_face_y(0.0, z_pl_c) + 0.020
    rpl_piv = make_empty("Rear_License_Plate_Pivot", location=(0.0, y_pl_c, z_pl_c),
                         rotation=(0.0, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_box("Rear_License_Plate_Backing", size=(0.510, 0.008, 0.120),
                         location=(0.0, 0.006, -0.004), bevel=0.0015,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    objs.append(make_box("Rear_License_Plate_RimTop", size=(0.512, 0.009, 0.007),
                         location=(0.0, -0.002, 0.055), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    objs.append(make_box("Rear_License_Plate_RimL", size=(0.008, 0.009, 0.122),
                         location=(-0.253, -0.002, -0.004), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    objs.append(make_box("Rear_License_Plate_RimR", size=(0.008, 0.009, 0.122),
                         location=( 0.253, -0.002, -0.004), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    objs.append(make_box("Rear_License_Plate_RimBot", size=(0.512, 0.009, 0.017),
                         location=(0.0, -0.002, -0.060), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=rpl_piv))
    g_hbot = [
        [Vector((-0.244, -0.0068, -0.0680)), Vector((0.244, -0.0068, -0.0680))],
        [Vector((-0.244, -0.0068, -0.0520)), Vector((0.244, -0.0068, -0.0520))],
    ]
    objs.append(make_conformal_decal("Rear_PlateHolder_Text", g_hbot, [0.0, 1.0], [0.0, 1.0],
                                     "plate_holder_drivesim", col=col, parent=rpl_piv, flip_normal=False))
    pl_obj = make_box("Rear_License_Plate", size=(0.498, 0.004, 0.104),
                      location=(0.0, -0.0025, 0.001), bevel=0.001,
                      mat_name="license_plate", col=col, parent=rpl_piv)
    assign_planar_uv(pl_obj.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(pl_obj)
    for xl, ltag in [(-0.12, "L"), (0.12, "R")]:
        objs.append(make_box(f"Rear_Plate_Lamp_6N2_{ltag}", size=(0.052, 0.018, 0.012),
                             location=(xl, y_pl_c - 0.006, 0.464), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=parent))

    # Крупная конформная надпись "DriveSim.org" на гладкой чистой нижней полке заднего бампера ПОД номером!
    nu_d, nv_d = 18, 6
    u_rb = [k / (nu_d - 1) for k in range(nu_d)]
    v_rb = [k / (nv_d - 1) for k in range(nv_d)]
    g_dec = []
    for v in v_rb:
        zz = 0.228 + v * (0.324 - 0.228)
        row = []
        for u in u_rb:
            xx = -0.29 + u * 0.58
            yy = BS.eval_rear_face_y(xx, zz) - 0.005
            row.append(Vector((xx, yy, zz)))
        g_dec.append(row)
    objs.append(make_conformal_decal("RearBumper_Decal_DriveSim", g_dec, u_rb, v_rb,
                                     "decal_drivesim", col=col, parent=parent, flip_normal=False))
    return objs


def _build_roof_pillars_jambs_hatch(col, parent=None):
    """
    Крыша хэтчбека VW Polo III (6N) с открытым люком (БЕЗ рейлингов!),
    стойки A/B, массивная монолитная C-стойка хэтчбека (1-в-1 с фото 01/02!),
    плотные уплотнители всех 4 дверей и проёма 5-й двери, пороги и круглый лючок бензобака.
    """
    objs = []

    # 1. Крыша хэтчбека Polo 6N (Y = -1.500 .. +0.120, открытый люк X in [-0.30, +0.30], Y in [-0.36, +0.02])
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
                               mat_name="paint_candy_white", col=col, parent=parent,
                               smooth=True, edge_split_deg=50.0)
        add_subsurf(o, 1, 1)
        return o

    objs.append(build_roof_patch("Roof_Panel_Front", None, None,  0.020,  0.120, nx=18, ny=5))
    objs.append(build_roof_patch("Roof_Panel_Rear",  None, None, -1.500, -0.360, nx=18, ny=12))
    objs.append(build_roof_patch("Roof_Panel_SideL", None, -0.300, -0.360, 0.020, nx=6, ny=10))
    objs.append(build_roof_patch("Roof_Panel_SideR", 0.300, None,  -0.360, 0.020, nx=6, ny=10))

    sun_pts = [
        (-0.295,  0.015, BS.eval_roof_z(-0.295,  0.015) - 0.005),
        ( 0.000,  0.015, BS.eval_roof_z( 0.000,  0.015) - 0.005),
        ( 0.295,  0.015, BS.eval_roof_z( 0.295,  0.015) - 0.005),
        ( 0.295, -0.170, BS.eval_roof_z( 0.295, -0.170) - 0.005),
        ( 0.295, -0.355, BS.eval_roof_z( 0.295, -0.355) - 0.005),
        ( 0.000, -0.355, BS.eval_roof_z( 0.000, -0.355) - 0.005),
        (-0.295, -0.355, BS.eval_roof_z(-0.295, -0.355) - 0.005),
        (-0.295, -0.170, BS.eval_roof_z(-0.295, -0.170) - 0.005),
    ]
    objs.append(make_tube_along_points("Sunroof_Opening_Seal", sun_pts, radius=0.005, segments=8,
                                       samples=48, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Пороги, стойки A/B, массивная наклонная C-стойка хэтчбека Polo 6N и дверные проёмы!
    for side, tag in [(-1, "L"), (1, "R")]:
        g_sill = []
        for z, x_in in [(0.195, 0.002), (0.220, 0.0), (0.246, 0.0), (0.247, 0.052), (0.232, 0.105), (0.222, 0.132)]:
            row = []
            for iy in range(22):
                y = -0.955 + (0.815 - (-0.955)) * iy / 21.0
                x = BS.eval_body_side_x(y, min(z, 0.246), include_wheel_flare=False) - x_in
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        objs.append(create_mesh_object(f"Body_Sill_{tag}", build_grid_bmesh(g_sill),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        g_bsk = []
        for z, dx in [(0.155, 0.052), (0.164, 0.008), (0.194, 0.001)]:
            row = []
            for iy in range(20):
                y = -0.950 + (0.810 - (-0.950)) * iy / 19.0
                x = BS.eval_body_side_x(y, max(z, 0.162), include_wheel_flare=False) - dx
                row.append(Vector((side * x, y, z)))
            g_bsk.append(row)
        objs.append(create_mesh_object(f"Sill_Black_Skirt_{tag}", build_grid_bmesh(g_bsk),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Накладки порогов (плотно в верхней полке Body_Sill — 0 мм BVH!)
        for y_sc, ln, dtag in [(0.24, 0.46, "Front"), (-0.58, 0.34, "Rear")]:
            objs.append(make_box(f"Door_Scuff_Plate_{dtag}_{tag}", size=(0.054, ln, 0.008),
                                 location=(side * 0.710, y_sc, 0.244), bevel=0.001,
                                 mat_name="trim_black_matte", col=col, parent=parent))

        # Дуга стойки A + край крыши хэтчбека Polo 6N (от Y=+0.715 до Y=-1.500, заподлицо под крышей!)
        n_arc = 30
        g_frame = []
        sec_offsets = [(-0.004, -0.006), (0.003, -0.018), (-0.022, -0.020), (-0.044, -0.020), (-0.044, -0.006)]
        for so_x, so_z in sec_offsets:
            row = []
            for k in range(n_arc):
                y = 0.715 - (0.715 - (-1.500)) * k / (n_arc - 1)
                xr, zr, _ = BS.eval_greenhouse_rail(y)
                px = side * (xr + so_x)
                pz = max(BS.eval_z_belt(y) - 0.002, zr + so_z)
                row.append(Vector((px, y, pz)))
            g_frame.append(row)
        objs.append(create_mesh_object(f"Body_CantRail_PillarA_{tag}",
                                       build_grid_bmesh(g_frame, closed_u=True),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # МАССИВНАЯ НАКЛОННАЯ МОНОЛИТНАЯ C-СТОЙКА 5-ДВЕРНОГО ХЭТЧБЕКА POLO 6N (1-в-1 с фото 01/02!)
        # Передний край идёт вдоль заднего края задней двери (-1.145 внизу -> -1.035 наверху),
        # задний край плавно повторяет наклон 5-й двери хэтчбека (-1.640 внизу -> -1.500 наверху)!
        g_cp = []
        for iz in range(14):
            tz = iz / 13.0
            y_fr = -1.150 * (1.0 - tz) + (-1.045) * tz
            y_rr = BS.eval_tl_side_cut_y(0.845) * (1.0 - tz) + (-1.500) * tz
            _, zr_f, _ = BS.eval_greenhouse_rail(y_fr)
            _, zr_r, _ = BS.eval_greenhouse_rail(y_rr)
            z_f = BS.eval_z_belt(y_fr) * (1.0 - tz) + (zr_f - 0.006) * tz
            z_r = BS.eval_z_belt(y_rr) * (1.0 - tz) + (zr_r - 0.006) * tz
            x_f = BS.eval_greenhouse_side_x(y_fr, z_f)
            x_r = BS.eval_greenhouse_side_x(y_rr, z_r)
            x_in_r = BS.eval_tailgate_width_x(z_r) + S.PANEL_GAP
            y_in_r = BS.eval_rear_face_y(x_in_r, z_r)
            g_cp.append([
                Vector((side * x_f, y_fr, z_f)),
                Vector((side * x_r, y_rr, z_r)),
                Vector((side * x_in_r, y_in_r, z_r)),
                Vector((side * (x_in_r - 0.025), y_in_r + 0.036, z_r)),
                Vector((side * (x_f - 0.048), y_fr - 0.015, z_f)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_Hatch6N_{tag}",
                                       build_grid_bmesh(g_cp, closed_v=True),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Нижняя стойка A, средняя стойка B (верх + низ) и нижний проём C-стойки!
        g_aj = []
        for z in [0.246, 0.42, 0.62, BS.eval_z_belt(0.715)]:
            x_o = BS.eval_body_side_x(0.715, z) - 0.012
            g_aj.append([
                Vector((side * x_o, 0.715, z)),
                Vector((side * (x_o - 0.075), 0.715, z)),
                Vector((side * (x_o - 0.075), 0.640, z)),
                Vector((side * x_o, 0.640, z)),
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
                                       mat_name="gloss_black", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        g_cj = []
        for k in range(8):
            t_v = k / 7.0
            y_j = -1.148
            z_j = 0.625 * (1.0 - t_v) + BS.eval_z_belt(y_j) * t_v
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
        for k in range(9):
            y_p = (S.Y_B_PILLAR + 0.058) + (0.680 - (S.Y_B_PILLAR + 0.058)) * k / 8.0
            f_pts.append(Vector((side * (BS.eval_body_side_x(y_p, 0.246, False) - 0.052), y_p, 0.251)))
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.251 * (1.0 - t) + BS.eval_z_belt(0.680) * t
            f_pts.append(Vector((side * (BS.eval_body_side_x(0.680, z_p, False) - 0.050), 0.680, z_p)))
        for k in range(1, 15):
            t = k / 14.0
            y_p = 0.680 * (1.0 - t) + y_bf * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            f_pts.append(Vector((side * (xr - 0.034), y_p, max(BS.eval_z_belt(y_p), zr - 0.019))))
        _, zr_bf, _ = BS.eval_greenhouse_rail(y_bf)
        for k in range(1, 8):
            t = k / 7.0
            z_p = (zr_bf - 0.019) * (1.0 - t) + 0.875 * t
            f_pts.append(Vector((side * (BS.eval_greenhouse_side_x(y_bf, z_p) - 0.036), y_bf, z_p)))
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.875 * (1.0 - t) + 0.251 * t
            f_pts.append(Vector((side * (BS.eval_body_side_x(S.Y_B_PILLAR + 0.058, z_p, False) - 0.052), S.Y_B_PILLAR + 0.058, z_p)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_pts,
                                           radius=0.0062, segments=8, samples=len(f_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        r_pts = []
        y_br = S.Y_B_PILLAR - 0.048
        for k in range(7):
            t = k / 6.0
            z_p = 0.251 * (1.0 - t) + 0.875 * t
            r_pts.append(Vector((side * (BS.eval_body_side_x(S.Y_B_PILLAR - 0.058, z_p, False) - 0.052), S.Y_B_PILLAR - 0.058, z_p)))
        _, zr_br, _ = BS.eval_greenhouse_rail(y_br)
        for k in range(1, 8):
            t = k / 7.0
            z_p = 0.875 * (1.0 - t) + (zr_br - 0.019) * t
            r_pts.append(Vector((side * (BS.eval_greenhouse_side_x(y_br, z_p) - 0.036), y_br, z_p)))
        for k in range(1, 12):
            t = k / 11.0
            y_p = y_br * (1.0 - t) + (-1.045) * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            r_pts.append(Vector((side * (xr - 0.034), y_p, zr - 0.019)))
        _, zr_c, _ = BS.eval_greenhouse_rail(-1.045)
        for k in range(1, 10):
            tz = 1.0 - k / 9.0
            y_p = -1.148 * (1.0 - tz) + (-1.045) * tz
            z_p = (BS.eval_z_belt(y_p) + 0.002) * (1.0 - tz) + (zr_c - 0.019) * tz
            r_pts.append(Vector((side * (BS.eval_greenhouse_side_x(y_p, z_p) - 0.034), y_p, z_p)))
        for k in range(1, 5):
            tv = k / 4.0
            z_p = BS.eval_z_belt(-1.148) * (1.0 - tv) + 0.625 * tv
            r_pts.append(Vector((side * (BS.eval_body_side_x(-1.148, z_p, False) - 0.052), -1.148, z_p)))
        for k in range(1, 11):
            ang = math.radians(78.0 - 73.0 * k / 10.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.014) * math.cos(ang)
            z_j = max(0.251, min(0.890, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.014) * math.sin(ang)))
            r_pts.append(Vector((side * (BS.eval_body_side_x(y_j, z_j, False) - 0.052), y_j, z_j)))
        y_ab = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.014) * math.cos(math.radians(5.0))
        for k in range(1, 8):
            t = k / 7.0
            y_p = y_ab * (1.0 - t) + (S.Y_B_PILLAR - 0.058) * t
            r_pts.append(Vector((side * (BS.eval_body_side_x(y_p, 0.246, False) - 0.052), y_p, 0.251)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Rear_{tag}", r_pts,
                                           radius=0.0062, segments=8, samples=len(r_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Ответные скобы дверных замков на B-стойке и нижней C-стойке!
        for (ys, zs, dtag) in [(S.Y_B_PILLAR + 0.048, 0.635, "Front"), (-1.148, 0.710, "Rear")]:
            objs.append(make_box(f"Door_Striker_Plate_{dtag}_{tag}", size=(0.008, 0.042, 0.062),
                                 location=(side * 0.750, ys, zs), bevel=0.002,
                                 mat_name="machined_steel", col=col, parent=parent))
            objs.append(make_box(f"Door_Striker_Loop_{dtag}_{tag}", size=(0.018, 0.010, 0.024),
                                 location=(side * 0.762, ys, zs), bevel=0.003,
                                 mat_name="chrome", col=col, parent=parent))

    # 3. Проём 5-й двери хэтчбека Polo 6N: металлический водосток, уплотнитель, задняя панель и скоба замка!
    tg_seal = []
    for k in range(11):
        x_g = -0.495 + 0.990 * k / 10.0
        tg_seal.append(Vector((x_g, BS.eval_rear_face_y(x_g, 1.352) + 0.036, 1.352)))
    for k in range(1, 14):
        z_g = 1.352 - (1.352 - 0.535) * k / 13.0
        x_g = BS.eval_tailgate_width_x(z_g) - 0.020
        tg_seal.append(Vector((x_g, BS.eval_rear_face_y(x_g, z_g) + 0.036, z_g)))
    for k in range(1, 11):
        x_g = 0.495 - 0.990 * k / 10.0
        tg_seal.append(Vector((x_g, BS.eval_rear_face_y(x_g, 0.535) + 0.036, 0.535)))
    for k in range(1, 14):
        z_g = 0.535 + (1.352 - 0.535) * k / 13.0
        x_g = -(BS.eval_tailgate_width_x(z_g) - 0.020)
        tg_seal.append(Vector((x_g, BS.eval_rear_face_y(x_g, z_g) + 0.036, z_g)))
    objs.append(make_tube_along_points("Tailgate_Opening_Seal", tg_seal, radius=0.007, segments=8,
                                       samples=len(tg_seal), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    for side, tag in [(-1, "L"), (1, "R")]:
        g_fl = []
        for k in range(12):
            z_g = 0.535 + (1.352 - 0.535) * k / 11.0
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

    objs.append(make_box("Trunk_Rear_Valance_Panel", size=(0.94, 0.044, 0.24),
                         location=(0.0, -1.705, 0.400), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Trunk_Sill_Trim_Black", size=(0.92, 0.056, 0.018),
                         location=(0.0, -1.702, 0.525), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Trunk_Lock_Striker", size=(0.038, 0.016, 0.024),
                         location=(0.0, -1.718, 0.542), bevel=0.003,
                         mat_name="machined_steel", col=col, parent=parent))

    # 4. Круглый лючок бензобака на правом заднем крыле Polo 6N (1-в-1 с фото 01/06!)
    y_fuel, z_fuel = -1.445, 0.725
    x_fuel = BS.eval_body_side_x(y_fuel, z_fuel, include_wheel_flare=False) + 0.002
    objs.append(make_cylinder("Fuel_Filler_Flap_R", radius=0.066, depth=0.008, segments=32,
                              axis="X", location=(x_fuel, y_fuel, z_fuel), bevel=0.002,
                              mat_name="paint_candy_white", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Pocket_R", radius=0.060, depth=0.056, segments=24,
                              axis="X", location=(x_fuel - 0.032, y_fuel, z_fuel),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Cap_Diesel", radius=0.026, depth=0.050, segments=20,
                              axis="X", location=(x_fuel - 0.032, y_fuel, z_fuel), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=parent))
    return objs


def _build_side_door_6n(side, is_front, col, root_parent):
    """Открываемая боковая дверь 5-дверного VW Polo III (6N) без стекла, с чёрным молдингом и чёрной ручкой!"""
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

    # 1. Наружная штампованная панель двери + фланец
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
                r_cut = S.ARCH_RADIUS_R + 0.015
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
                                mat_name="paint_candy_white", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(skin_o, 1, 1)
    objs.append(skin_o)

    # Внутренний стальной каркас двери строго по заднему торцу фланца (-0.068 м) — стыкуется с Outer_Skin и DoorCard (0 мм BVH!)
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
            y = (y_f - 0.004) * (1.0 - t) + 0.120 * t
            xr, zr, _ = BS.eval_greenhouse_rail(y)
            z = max(BS.eval_z_belt(y) + 0.002, zr - 0.008)
            frame_pts.append((y, z, BS.eval_greenhouse_side_x(y, z) - 0.003))
        for k in range(1, 8):
            t = k / 7.0
            y = 0.120 * (1.0 - t) + (y_r + 0.004) * t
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
        for k in range(1, 10):
            t = k / 9.0
            y = (y_f - 0.004) * (1.0 - t) + (-1.045) * t
            xr, zr, _ = BS.eval_greenhouse_rail(y)
            frame_pts.append((y, zr - 0.008, xr - 0.003))
        _, zr_c, _ = BS.eval_greenhouse_rail(-1.045)
        for k in range(1, 11):
            t = k / 10.0
            # Фирменный плавный скруглённый изгиб заднего угла окна 5-дверного Polo 6N (01/02)!
            y = -1.045 * (1.0 - t) + (y_r + 0.004) * t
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
        # Обе двери обходят контур спереди вверх -> назад по крыше -> вниз по задней стойке,
        # поэтому внутренняя нормаль в плоскости (Y, Z) всегда (-tz_t/ln, ty_t/ln)!
        ny_in, nz_in = (-tz_t / ln, ty_t / ln)
        w_f, th_f = 0.030, 0.022
        g_fr.append([
            Vector((side * (px + 0.001), py, pz)) - pv,
            Vector((side * (px - 0.002), py + ny_in * w_f, pz + nz_in * w_f)) - pv,
            Vector((side * (px - th_f),  py + ny_in * w_f, pz + nz_in * w_f)) - pv,
            Vector((side * (px - th_f),  py, pz)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_WindowFrame_Metal", build_grid_bmesh(g_fr, closed_v=True),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    # Вертикальная стойка форточки задней двери 5-дверного Polo 6N (01/02!)
    if not is_front:
        y_div = -0.925
        _, zr_d, _ = BS.eval_greenhouse_rail(y_div)
        g_qb = []
        for iz in range(8):
            tz = iz / 7.0
            zz = (BS.eval_z_belt(y_div) - 0.004) * (1.0 - tz) + (zr_d - 0.014) * tz
            xg = BS.eval_greenhouse_side_x(y_div, zz)
            g_qb.append([
                Vector((side * (xg + 0.001), y_div + 0.008, zz)) - pv,
                Vector((side * (xg + 0.001), y_div - 0.008, zz)) - pv,
                Vector((side * (xg - 0.014), y_div - 0.007, zz)) - pv,
                Vector((side * (xg - 0.014), y_div + 0.007, zz)) - pv,
            ])
        objs.append(create_mesh_object(f"{d_name}_QuarterGlass_Bar", build_grid_bmesh(g_qb, closed_v=True),
                                       mat_name="gloss_black", col=col, parent=piv_emp,
                                       smooth=True, edge_split_deg=42.0))

    # 3. Крупная конформная надпись "DriveSim.org" на ОБЕИХ ПЕРЕДНИХ ДВЕРЯХ!
    if is_front:
        nu_d, nv_d = 18, 6
        u_fd = [k / (nu_d - 1) for k in range(nu_d)]
        v_fd = [k / (nv_d - 1) for k in range(nv_d)]
        g_dec = []
        for v in v_fd:
            zz = 0.500 + v * (0.675 - 0.500)
            row = []
            for u in u_fd:
                yy = (0.60 - u * 0.68) if side < 0 else (-0.08 + u * 0.68)
                xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0022
                row.append(Vector((side * xx, yy, zz)) - pv)
            g_dec.append(row)
        objs.append(make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec, u_fd, v_fd,
                                         "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 4. ОКРАШЕННЫЙ В ЦВЕТ КУЗОВА (белый) боковой молдинг дверей VW Polo 6N2 (1-в-1 с фото 11/12!)
    y_ms = y_f - 0.008
    y_me = (y_r + 0.008) if is_front else -0.940
    g_dm = []
    for z_m, prot in [(0.420, -0.003), (0.424, 0.013), (0.458, 0.013), (0.462, -0.003)]:
        row = []
        for iy in range(14):
            y = y_ms + (y_me - y_ms) * iy / 13.0
            xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
            row.append(Vector((side * xm, y, z_m)) - pv)
        g_dm.append(row)
    objs.append(create_mesh_object(f"{d_name}_RubStrip_White_6N2", build_grid_bmesh(g_dm),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))

    # 5. Наружная ОКРАШЕННАЯ В БЕЛЫЙ ЦВЕТ ручка двери VW Polo 6N2 (1-в-1 с фото 11/12!)
    y_h = -0.065 if is_front else -0.840
    z_h = 0.748 if is_front else 0.768
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    g_hdl = []
    h_py = [0.060, 0.044, 0.018, -0.016, -0.042, -0.056]
    h_px = [-0.002, 0.013, 0.019, 0.019, 0.013, -0.002]
    sec_xz = [(-0.0042, -0.0095), (0.0042, -0.0095), (0.0042, 0.0095), (-0.0042, 0.0095)]
    for iy_h in range(len(h_py)):
        yy = y_h + h_py[iy_h]
        xx_c = BS.eval_body_side_x(yy, z_h, include_wheel_flare=False) + h_px[iy_h]
        g_hdl.append([Vector((side * (xx_c + sx), yy, z_h + sz)) - pv for (sx, sz) in sec_xz])
    hdl_o = create_mesh_object(f"{d_name}_Exterior_Handle", build_grid_bmesh(g_hdl, closed_v=True),
                               mat_name="paint_candy_white", col=col, parent=piv_emp, smooth=True, edge_split_deg=None)
    add_subsurf(hdl_o, 1, 2)
    objs.append(hdl_o)
    cap_h = make_box(f"{d_name}_Handle_Cap", size=(0.015, 0.028, 0.019),
                     location=Vector((side * (x_h + 0.007), y_h - 0.068, z_h)) - pv,
                     bevel=0.005, bevel_segs=3, mat_name="paint_candy_white", col=col, parent=piv_emp)
    add_subsurf(cap_h, 1, 1)
    objs.append(cap_h)

    # 6. Наружные окрашенные зеркала VW Polo 6N (передние двери)
    if is_front:
        y_mir, z_mir = 0.600, 0.885
        x_mir = BS.eval_greenhouse_side_x(y_mir, z_mir)
        objs.append(make_box(f"{d_name}_Mirror_Triangle", size=(0.018, 0.088, 0.090),
                             location=Vector((side * (x_mir - 0.002), y_mir + 0.012, z_mir + 0.004)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_tube_along_points(
            f"{d_name}_Mirror_Stem",
            [Vector((side * x_mir, y_mir + 0.005, z_mir - 0.005)) - pv,
             Vector((side * (x_mir + 0.068), y_mir - 0.008, z_mir + 0.005)) - pv],
            radius=0.013, segments=10, samples=5, mat_name="trim_black_matte", col=col, parent=piv_emp
        ))
        w_sc = 1.0 if side < 0 else 0.80  # асимметричное правое зеркало VW 90-х!
        mir_loc = Vector((side * (x_mir + 0.070 + 0.044 * w_sc), y_mir - 0.012, z_mir + 0.014)) - pv
        g_mc = []
        n_ring = 24
        for y_s, rx_s, rz_s in [(-0.020, 0.064 * w_sc, 0.040), (-0.012, 0.066 * w_sc, 0.041),
                                ( 0.010, 0.062 * w_sc, 0.038), ( 0.028, 0.046 * w_sc, 0.028), ( 0.038, 0.016 * w_sc, 0.010)]:
            row = []
            for k in range(n_ring):
                a = 2.0 * math.pi * k / n_ring
                ca, sa = math.cos(a), math.sin(a)
                sx = math.copysign(abs(ca) ** 0.80, ca) * rx_s
                sz = math.copysign(abs(sa) ** 0.80, sa) * rz_s
                row.append(Vector((sx, y_s, sz)))
            g_mc.append(row)
        mc_o = create_mesh_object(f"{d_name}_Mirror_Housing", build_grid_bmesh(g_mc, closed_v=True),
                                  mat_name="paint_candy_white", col=col, parent=piv_emp,
                                  smooth=True, edge_split_deg=None, location=mir_loc, rotation=(0.0, 0.0, side * 0.12))
        add_subsurf(mc_o, 1, 2)
        objs.append(mc_o)
        objs.append(make_box(f"{d_name}_Mirror_Glass", size=(0.110 * w_sc, 0.006, 0.068),
                             location=mir_loc + Vector((0.0, -0.022, 0.0)), rotation=(0.0, 0.0, side * 0.12),
                             bevel=0.004, mat_name="mirror_chrome", col=col, parent=piv_emp))

    # 7. Петли, гофра проводки (врезана в A/B-стойку — 0 мм BVH!), ограничитель и замок двери!
    for hz in [0.385, 0.675]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.044, 0.038, 0.050),
                             location=Vector((side * 0.742, y_f - 0.004, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.0055, depth=0.056,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.750, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.013, depth=0.088, segments=14,
                              axis="Y", location=Vector((side * 0.740, y_f + 0.002, 0.585)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Check_Strap", size=(0.032, 0.090, 0.020),
                         location=Vector((side * 0.738, y_f + 0.010, 0.515)) - pv, bevel=0.003,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    y_latch = (y_r + 0.012) if is_front else -1.135
    z_latch = 0.635 if is_front else 0.710
    x_latch = BS.eval_body_side_x(y_latch, z_latch, include_wheel_flare=False) - 0.032
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.024, 0.018, 0.076),
                         location=Vector((side * x_latch, y_latch, z_latch)) - pv, bevel=0.003,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    return piv_emp, objs


def _build_hood_6n(col, root_parent):
    """Открываемый капот VW Polo III (6N) с ПРЯМОЙ передней кромкой (без выреза под VW!) и деколью DriveSim.org."""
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
                                  mat_name="paint_candy_white", col=col, parent=piv_emp,
                                  smooth=True, edge_split_deg=50.0)
    add_subsurf(hood_obj, 1, 1)
    objs.append(hood_obj)

    # Крупная конформная надпись "DriveSim.org" на капоте возле логотипа VW!
    nu_hd, nv_hd = 18, 8
    u_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec = []
    for v in v_hd:
        yy = 1.755 - v * (1.755 - 1.545)
        row = []
        for u in u_hd:
            xx = 0.31 - u * 0.62
            zz = BS.eval_hood_z(xx, yy) + 0.0028
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec.append(row)
    objs.append(make_conformal_decal("Hood_Decal_DriveSim", g_dec, u_hd, v_hd,
                                     "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    grid_hi = []
    for iy in range(12):
        ty = iy / 11.0
        y = (y_start + 0.025) + (1.75 - y_start) * ty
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
                         location=Vector((0.0, 1.745, 0.654)) - pv, bevel=0.002,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_Striker_Hook", radius=0.005, depth=0.034, segments=12,
                              axis="Z", location=Vector((0.0, 1.745, 0.635)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.016, 0.125, 0.026),
                             location=Vector((side * 0.595, 0.785, 0.822)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.020, 0.028, 0.009),
                             location=Vector((side * 0.29, 0.775, BS.eval_hood_z(0.29, 0.775) + 0.002)) - pv, bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
    return piv_emp, objs


def _build_tailgate_polo6n(col, root_parent):
    """
    Открываемая 5-я дверь хэтчбека VW Polo III (6N, 1998) — 1-в-1 с фото 01/06/17:
    - верхние петли на крыше (Y=-1.500), открытый проём заднего стекла (БЕЗ стекла!) с резиновым уплотнителем;
    - задний дворник внизу стекла, 3-й стоп сверху, компактная эмблема VW под стеклом;
    - НОМЕР WOB P6 198 В ГЛУБОКОЙ НИШЕ 5-Й ДВЕРИ МЕЖДУ ФОНАРЯМИ + чёрная утопленная ручка с замком под номером!;
    - 3D-шильдик POLO справа (над правым фонарём — точно как на фото 01/06/17!) и 1.9 SDI слева!
    """
    pv = Vector(S.PIVOT_TAILGATE)
    piv_emp = make_empty("Tailgate_Pivot", location=S.PIVOT_TAILGATE, col=col, parent=root_parent, size=0.03)
    objs = []

    def tg_pt(u, z, y_off=0.0):
        x = u * (BS.eval_tailgate_width_x(z) - S.PANEL_GAP)
        y = BS.eval_rear_face_y(x, z) + y_off
        return Vector((x, y, z)) - pv

    # 1. ГЛАДКАЯ ЧИСТАЯ нижняя панель 5-й двери 6N2 (БЕЗ ниши номера — номер перенесён в задний бампер! 1-в-1 с фото 12!)
    nx, nz = 24, 12
    g_low = []
    for iz in range(nz):
        z = 0.525 + (0.905 - 0.525) * iz / (nz - 1)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * (BS.eval_tailgate_width_x(z) - S.PANEL_GAP)
            y = BS.eval_rear_face_y(x, z)
            row.append(Vector((x, y, z)) - pv)
        g_low.append(row)
    tg_low_o = create_mesh_object("Tailgate_Lower_Skin_6N2",
                                  build_grid_bmesh(g_low, flange_depth=0.044, flange_dir=(0, 1, 0)),
                                  mat_name="paint_candy_white", col=col, parent=piv_emp,
                                  smooth=True, edge_split_deg=50.0)
    add_subsurf(tg_low_o, 1, 1)
    objs.append(tg_low_o)

    # Внутренняя ворсовая/пластиковая карта нижней части 5-й двери (0 пробития!)
    g_lin = [[Vector((p.x * 0.92, p.y + 0.042, p.z)) for p in row[2:-2:2]] for row in g_low[1:-1:2]]
    objs.append(create_mesh_object("Tailgate_Inner_TrimCard", build_grid_bmesh(g_lin),
                                   mat_name="interior_grey_plastic", col=col, parent=piv_emp, smooth=True))

    # 2. Верхняя рамка открытого заднего стекла 5-й двери (левая, правая стойки и верхний спойлер-перемычка!)
    z_w0, z_w1 = 0.902, 1.372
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
                                       mat_name="paint_candy_white", col=col, parent=piv_emp,
                                       smooth=True, edge_split_deg=45.0))

    # Верхняя перемычка-спойлер 5-й двери (Z=1.305..1.374)
    g_top = []
    for z_t in [1.305, 1.340, 1.374]:
        row = [tg_pt(-1.0 + 2.0 * ix / 17.0, z_t) for ix in range(18)]
        g_top.append(row)
    objs.append(create_mesh_object("Tailgate_TopHeader_Spoiler",
                                   build_grid_bmesh(g_top, flange_depth=0.042, flange_dir=(0, 1, 0)),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    # Чёрный резиновый уплотнитель открытого заднего окна 5-й двери (БЕЗ стекла!)
    rw_pts = []
    for k in range(10):
        x = -0.455 + 0.910 * k / 9.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 0.905) + 0.008, 0.905)) - pv)
    for k in range(1, 9):
        z = 0.905 + (1.305 - 0.905) * k / 8.0
        x = BS.eval_tailgate_width_x(z) - 0.072
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.008, z)) - pv)
    for k in range(1, 10):
        x = 0.440 - 0.880 * k / 9.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 1.305) + 0.008, 1.305)) - pv)
    for k in range(1, 8):
        z = 1.305 - (1.305 - 0.905) * k / 8.0
        x = -(BS.eval_tailgate_width_x(z) - 0.072)
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.008, z)) - pv)
    objs.append(make_tube_along_points("Tailgate_RearWindow_Seal", rw_pts, radius=0.007, segments=8,
                                       samples=len(rw_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=piv_emp))

    # Задний дворник Polo 6N внизу стекла + 3-й стоп-сигнал + 2 петли и 2 газовых упора!
    y_rw = BS.eval_rear_face_y(0.0, 0.908) - 0.010
    objs.append(make_cylinder("Rear_Wiper_Pivot", radius=0.011, depth=0.022, segments=14,
                              axis="Y", location=Vector((0.0, y_rw, 0.908)) - pv,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_tube_along_points(
        "Rear_Wiper_ArmBlade",
        [Vector((0.0, y_rw - 0.008, 0.908)) - pv, Vector((-0.27, y_rw - 0.004, 0.922)) - pv],
        radius=0.0065, segments=8, samples=6, mat_name="rubber_black", col=col, parent=piv_emp
    ))
    objs.append(make_box("Tailgate_ThirdBrakeLight", size=(0.24, 0.028, 0.020),
                         location=Vector((0.0, BS.eval_rear_face_y(0.0, 1.318) + 0.010, 1.318)) - pv,
                         bevel=0.004, mat_name="badge_red", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Tailgate_TopHinge_{tag}", size=(0.028, 0.055, 0.024),
                             location=Vector((side * 0.38, -1.505, 1.364)) - pv, bevel=0.004,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_tube_along_points(
            f"Tailgate_GasStrut_{tag}",
            [Vector((side * 0.49, BS.eval_rear_face_y(0.49, 1.18) + 0.040, 1.18)) - pv,
             Vector((side * 0.50, BS.eval_rear_face_y(0.50, 0.90) + 0.044, 0.90)) - pv],
            radius=0.008, segments=10, samples=6, mat_name="chassis_black", col=col, parent=piv_emp
        ))

    # 3. Компактная ОКРАШЕННАЯ В БЕЛЫЙ ЦВЕТ утопленная ручка 5-й двери Polo 6N2 (1-в-1 с фото 12 — БЕЗ номера на двери!)
    z_rh = 0.625
    y_rh = BS.eval_rear_face_y(0.0, z_rh) - 0.004
    objs.append(make_box("Tailgate_HandleBezel_6N2", size=(0.118, 0.014, 0.044),
                         location=Vector((0.0, y_rh + 0.002, z_rh)) - pv, bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_box("Tailgate_HandleWhite_6N2", size=(0.106, 0.016, 0.036),
                         location=Vector((0.0, y_rh - 0.001, z_rh)) - pv, bevel=0.005,
                         mat_name="paint_candy_white", col=col, parent=piv_emp))
    objs.append(make_cylinder("Tailgate_KeyCylinder_6N2", radius=0.0085, depth=0.010, segments=16,
                              axis="Y", location=Vector((0.036, y_rh - 0.008, z_rh)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    objs.append(make_box("Tailgate_Latch_Mechanism", size=(0.068, 0.036, 0.040),
                         location=Vector((0.0, BS.eval_rear_face_y(0.0, 0.548) + 0.034, 0.548)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    # 4. КРУПНАЯ 3D-эмблема VW по центру гладкой 5-й двери 6N2 (1-в-1 с фото 12!)
    z_vw = 0.778
    y_vw = BS.eval_rear_face_y(0.0, z_vw) - 0.005
    dy_vw = BS.eval_rear_face_y(0.0, z_vw + 0.04) - BS.eval_rear_face_y(0.0, z_vw - 0.04)
    tilt_vw = -math.atan2(dy_vw, 0.08)
    tvw_piv = make_empty("Tailgate_VW_Emblem_Pivot", location=Vector((0.0, y_vw, z_vw)) - pv,
                         rotation=(tilt_vw, 0.0, 0.0), col=col, parent=piv_emp, size=0.02)
    objs.append(make_cylinder("Tailgate_VW_Emblem_Base", radius=0.048, depth=0.006, segments=32,
                              axis="Y", location=(0.0, 0.0, 0.0), mat_name="gloss_black", col=col, parent=tvw_piv))
    objs.append(make_hollow_cylinder("Tailgate_VW_Emblem_Ring", r_outer=0.056, r_inner=0.0485, depth=0.009,
                                     segments=32, axis="Y", location=(0.0, -0.001, 0.0),
                                     mat_name="chrome", col=col, parent=tvw_piv))
    for (p1, p2) in [
        ((-0.029, 0.037), (-0.010, -0.037)), ((-0.010, -0.037), (0.000, -0.002)),
        ((0.000, -0.002), (0.010, -0.037)),  ((0.010, -0.037),  (0.029, 0.037)),
        ((-0.017, 0.040), (0.000,  0.006)),  ((0.000,  0.006),  (0.017, 0.040)),
    ]:
        objs.append(make_tube_along_points("Tailgate_VW_Stroke",
                                           [Vector((p1[0], -0.005, p1[1])), Vector((p2[0], -0.005, p2[1]))],
                                           radius=0.0038, segments=8, samples=4,
                                           mat_name="chrome", col=col, parent=tvw_piv))

    # 5. 3D-шильдики Polo 6N2: POLO СЛЕВА и TDI (красная I!) СПРАВА — точное расположение с фото 12!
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

    objs.append(make_3d_badge("Badge_POLO_3D", "POLO", -0.395, 0.818, "chrome",    size=0.036))
    objs.append(make_3d_badge("Badge_TD_3D",   "TD",    0.388, 0.818, "chrome",    size=0.036))
    objs.append(make_3d_badge("Badge_I_Red3D", "I",     0.417, 0.818, "badge_red", size=0.036))
    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает весь кузов 5-дверного хэтчбека VW Polo III GP (6N2, 2000) и 6 открываемых панелей."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=1.709,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.001, is_front=True,
                             col=col_body, parent=root_parent)
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=-0.945,
                             y_rear_limit=BS.eval_tl_side_cut_y(0.520), is_front=False,
                             col=col_body, parent=root_parent)
        # БЕЛЫЙ ХРУСТАЛЬНЫЙ боковой повторитель поворота на переднем крыле Polo 6N2 (1-в-1 с фото 11/12!)
        y_rep, z_rep = 0.785, 0.655
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=False) + 0.0025
        make_box(f"Side_Repeater_Base6N2_{tag}", size=(0.006, 0.048, 0.020),
                 location=(side * (x_rep - 0.001), y_rep, z_rep), bevel=0.005,
                 mat_name="headlight_crystal_chrome", col=col_body, parent=root_parent)
        make_box(f"Side_Repeater_Clear6N2_{tag}", size=(0.008, 0.052, 0.022),
                 location=(side * (x_rep + 0.0015), y_rep, z_rep), bevel=0.007,
                 mat_name="glass_headlight", col=col_body, parent=root_parent)

    _build_front_bumper_6n(col_body, parent=root_parent)
    _build_rear_bumper_6n(col_body, parent=root_parent)
    _build_roof_pillars_jambs_hatch(col_body, parent=root_parent)

    pivots = {}
    pivots["Door_FL"], _  = _build_side_door_6n(-1, True,  col_clos, root_parent)
    pivots["Door_FR"], _  = _build_side_door_6n( 1, True,  col_clos, root_parent)
    pivots["Door_RL"], _  = _build_side_door_6n(-1, False, col_clos, root_parent)
    pivots["Door_RR"], _  = _build_side_door_6n( 1, False, col_clos, root_parent)
    pivots["Hood"], _     = _build_hood_6n(col_clos, root_parent)
    pivots["Tailgate"], _ = _build_tailgate_polo6n(col_clos, root_parent)
    return pivots
