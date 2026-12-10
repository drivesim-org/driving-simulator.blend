# -*- coding: utf-8 -*-
"""
Построение Class-A кузова VW T4 (70X, рестайлинг 1995 «Langer Vorderwagen») Multivan
и всех 5 открываемых элементов (2 передние распашные двери с вертикальными чёрными ручками и
высокими фургонными зеркалами, ПРАВАЯ СДВИЖНАЯ ДВЕРЬ вдоль хромированной рельсы,
короткий наклонный капот с чёрной решёткой воздухозаборника, огромная высокая подъёмная 5-я дверь)
без оконных стёкол, с реальными зазорами 3.5 мм, массивными чёрными бамперами,
левым лючком бензобака за водительской дверью и конформными деколями DriveSim.org.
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
    """Строит тонкую конформную виниловую деколь по сетке (nv x nu) с явными UV без зеркалирования."""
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
    Строит переднее или заднее крыло VW T4 с чистой радиальной топологией вокруг круглой арки
    и точным переходом на горизонтальный шов массивного чёрного бампера (Z = 0.556)!
    """
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    n_ang = 40
    n_rad = 8
    ang_start = math.radians(-10.0) if is_front else math.radians(10.0)
    ang_end = math.radians(168.0) if is_front else math.radians(190.0)
    z_bumper_seam = S.Z_BUMPER_TOP  # 0.556
    phi_seam_f = math.pi - math.asin(min(0.98, (z_bumper_seam - z_ax) / r_arch))
    phi_seam_r = math.asin(min(0.98, (z_bumper_seam - z_ax) / r_arch))
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_s = (BS.eval_z_belt(1.92) - z_ax) / _cz_s
        y_belt_seam_f = min(y_front_limit, y_ax + _s_s * _cy_s)
    else:
        _cy_s, _cz_s = -math.cos(phi_seam_r), math.sin(phi_seam_r)
        _s_s = (BS.eval_z_belt(-2.10) - z_ax) / _cz_s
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
                y0 = y_seam_arch_f + t_seg * (2.115 - y_seam_arch_f)
                z0 = z_bumper_seam
                if t_seg <= 0.45:
                    u_b = t_seg / 0.45
                    y_edge = y_belt_seam_f + u_b * (y_front_limit - y_belt_seam_f)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.45) / 0.55
                    z_top_hl = BS.eval_z_belt(y_front_limit)
                    z_edge = z_top_hl * (1.0 - u_v) + (z_bumper_seam + 0.002) * u_v
                    # Чистый вырез под белый угловой поворотник (Z = 0.710..0.880, y_cut = 2.095)!
                    if z_edge > 0.708:
                        y_edge = 2.095 + 0.015 * max(0.0, (z_edge - 0.708) / 0.175)
                    else:
                        y_edge = 2.135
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
                    z_edge = z_top_tl * (1.0 - u_v) + (z_bumper_seam + 0.002) * u_v
                    y_edge = y_rear_limit
            else:
                y0 = y_ax + r_arch * cy
                z0 = max(BS.eval_z_bot(y0), z_ax + r_arch * cz)
                s_max = 10.0
                if cy > 1e-4:
                    s_max = min(s_max, (y_front_limit - y_ax) / cy)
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
                    z_bot_e = max(z_bot_e, S.Z_SILL_BOT)
                if (not is_front) and cy < 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if (not is_front) and y_edge > y_ax + r_arch * 0.85:
                    z_bot_e = max(z_bot_e, S.Z_SILL_BOT)
                z_edge = max(z_bot_e, min(BS.eval_z_belt(y_edge), z_ax + s_max * cz))

                if is_front and y_edge > 2.08:
                    y_edge = min(y_edge, 2.095 if z_edge > 0.708 else 2.135)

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
                if ir == n_rad - 1 and (not on_vertical_lamp_edge) and cz > 0.30 and (
                    (is_front and y_p < y_front_limit - 0.008)
                    or ((not is_front) and y_p < y_front_limit - 0.004 and y_p > y_rear_limit + 0.008)
                ):
                    z_p = BS.eval_z_belt(y_p)
                    x_p = BS.eval_x_belt(y_p)

            row.append(Vector((side * x_p, y_p, z_p)))
        grid.append(row)

    top_row_outer = grid[-1]
    top_row_inner = [Vector((side * (abs(p.x) - 0.022), p.y, p.z)) for p in top_row_outer]
    grid.append(top_row_inner)

    obj = create_mesh_object(name, build_grid_bmesh(grid), mat_name="paint_candy_white",
                             col=col, parent=parent, smooth=True, edge_split_deg=None)
    add_subsurf(obj, levels=1, render_levels=2)

    # Верхняя покатая полка переднего крыла (Langer Vorderwagen — плавно стыкуется с капотом и стойкой A!)
    if is_front:
        g_shelf = []
        y_s0, y_s1 = S.Y_DOOR_F_FRONT + 0.002, 2.110
        for iy in range(18):
            ty_s = iy / 17.0
            y_p = y_s0 + (y_s1 - y_s0) * ty_s
            x_out = BS.eval_x_belt(y_p)
            x_in = BS.eval_hood_seam_x(y_p) + S.PANEL_GAP if y_p > S.Y_COWL - 0.02 else (x_out - 0.068)
            z_out = BS.eval_z_belt(y_p)
            z_in = BS.eval_hood_z(x_in, y_p) if y_p > S.Y_COWL - 0.02 else (z_out + 0.026)
            row_s = []
            for ix in range(5):
                u = ix / 4.0
                xx = x_out * (1.0 - u) + x_in * u
                zz = z_out * (1.0 - u) + z_in * u
                row_s.append(Vector((side * xx, y_p, zz)))
            row_s.append(Vector((side * x_in, y_p, z_in - 0.022)))
            g_shelf.append(row_s)
        sh_o = create_mesh_object(f"{name}_TopShelf", build_grid_bmesh(g_shelf),
                                  mat_name="paint_candy_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_o, 1, 1)

        # Треугольная верхняя косынка крыла между дверным швом (Y=1.017) и основанием стойки A (Y=1.14)!
        g_tri = []
        for iz in range(6):
            tz = iz / 5.0
            z_cur = S.Z_BELT + tz * (1.305 - S.Z_BELT)
            y_front_a = 1.142 - tz * (1.142 - 1.018)
            y_back_a = S.Y_DOOR_F_FRONT + 0.002
            row_t = []
            for iy in range(4):
                u = iy / 3.0
                yy = y_back_a * (1.0 - u) + y_front_a * u
                xx = BS.eval_greenhouse_side_x(yy, z_cur)
                row_t.append(Vector((side * xx, yy, z_cur)))
            g_tri.append(row_t)
        create_mesh_object(f"{name}_APillarCorner",
                           build_grid_bmesh(g_tri, flange_depth=0.026, flange_dir=(-side, 0, 0)),
                           mat_name="paint_candy_white", col=col, parent=parent,
                           smooth=True, edge_split_deg=48.0)

    return obj


def _build_front_nose_white_mask(col, parent=None):
    """
    Окрашенная в Candy White передняя нижняя маска VW T4 рестайлинга 1995 (фото 06!):
    - идёт прямо над массивным чёрным бампером (Z = 0.558..0.710) между крыльями;
    - образует фирменную белую горизонтальную перемычку между верхней и нижней чёрными решётками,
      плавно заходя под скошенные фары и белые поворотники!
    """
    objs = []

    def _mask_strip(sname, x0, x1, z0, z1, nx=18, nz=5):
        g = []
        for iz in range(nz):
            z = z0 + (z1 - z0) * iz / (nz - 1)
            row = []
            for ix in range(nx):
                x = x0 + (x1 - x0) * ix / (nx - 1)
                y = BS.eval_front_face_y(x, z)
                row.append(Vector((x, y, z)))
            g.append(row)
        o = create_mesh_object(sname, build_grid_bmesh(g, flange_depth=0.022, flange_dir=(0, -1, 0)),
                               mat_name="paint_candy_white", col=col, parent=parent,
                               smooth=True, edge_split_deg=48.0)
        return o

    # 1. Верхняя белая перемычка под фарами и между верхней/нижней решётками (Z = 0.672..0.712)
    objs.append(_mask_strip("Front_Nose_UpperWhiteBar", -0.810, 0.810, 0.672, 0.712, nx=32, nz=4))
    # 2. Нижняя белая кромка прямо над чёрным бампером (Z = 0.558..0.588)
    objs.append(_mask_strip("Front_Nose_LowerWhiteLip", -0.810, 0.810, 0.558, 0.588, nx=32, nz=4))
    # 3. Левая и правая белые «щёки» сбоку от нижней 2-ламельной решётки (|x| = 0.402..0.815)
    for side, tag in [(-1, "L"), (1, "R")]:
        xa, xb = (side * 0.815, side * 0.402) if side < 0 else (0.402, 0.815)
        objs.append(_mask_strip(f"Front_Nose_SideCheek_{tag}", xa, xb, 0.584, 0.676, nx=12, nz=5))
        # Плавный боковой поворот белой маски под белым угловым поворотником к переднему крылу (Y = 2.115..2.22)
        g_wrap = []
        for iz in range(6):
            z = 0.558 + (0.712 - 0.558) * iz / 5.0
            y_c = BS.eval_front_face_y(0.810, z)
            row = []
            for iy in range(6):
                u = iy / 5.0
                y = y_c * (1.0 - u) + 2.125 * u
                x_s = BS.eval_body_side_x(y, z, include_wheel_flare=False)
                x = 0.810 * (1.0 - u) + x_s * u
                row.append(Vector((side * x, y, z)))
            if side < 0:
                row.reverse()
            g_wrap.append(row)
        objs.append(create_mesh_object(f"Front_Nose_CornerWrap_{tag}",
                                       build_grid_bmesh(g_wrap, flange_depth=0.018, flange_dir=(-side, 0, 0)),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=48.0))
    return objs


def _build_front_bumper_black(col, parent=None):
    """
    Массивный текстурированный МАТОВО-ЧЁРНЫЙ передний бампер VW T4 1995 (фото 06!):
    - полная ширина с заворотом до передних колёсных арок (Z = 0.236..0.555);
    - скруглённая верхняя ступенька-полка, нижний прорезной воздухозаборник;
    - пара встроенных прямоугольных противотуманных фар в нижних углах бампера (фото 06!).
    """
    objs = []
    n_s = 64

    def bumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.815 * math.sin(u * math.pi * 0.5))
            y = BS.eval_front_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_front_face_y(0.815, z)
            dz_f = z - S.TIRE_RADIUS
            y_arch_end = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.815 + 0.044 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Основная скорлупа массивного чёрного текстурированного бампера (Z = 0.236..0.555)
    z_levels = [0.236, 0.268, 0.315, 0.365, 0.425, 0.485, 0.538, 0.555]
    grid_b = []
    for iz, z in enumerate(z_levels):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            # Нижняя поджатая губа и стильный горизонтальный рельеф бампера T4
            if iz == 0:
                p.y -= 0.052
                p.x *= 0.96
            elif iz == 2 and abs(p.x) < 0.46 and p.y > 2.24:
                p.y -= 0.022  # нижняя прорезь охлаждения
            elif iz in (5, 6):
                p.y += 0.010 * max(0.0, 1.0 - (abs(s) / 0.88) ** 2)  # выразительная полка бампера T4!
            row.append(p)
        grid_b.append(row)
    # Верхняя горизонтальная полка бампера, уходящая под переднюю маску (0 зазоров!)
    row_top_in = []
    for i, p in enumerate(grid_b[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.068 * max(0.0, 1.0 - (abs(s) / 0.85) ** 2) + 0.016
        row_top_in.append(Vector((p.x * (1.0 - 0.020 * (1.0 - abs(s))), p.y - fl, p.z)))
    grid_b.append(row_top_in)

    fb_obj = create_mesh_object("Front_Bumper_Black", build_grid_bmesh(grid_b),
                                mat_name="bumper_black_textured", col=col, parent=parent,
                                smooth=True, edge_split_deg=52.0)
    add_subsurf(fb_obj, 1, 1)
    objs.append(fb_obj)

    # 2. Пара прямоугольных утопленных противотуманных фар в нижних углах бампера (фото 06!)
    for side, tag in [(-1, "L"), (1, "R")]:
        x_fog = side * 0.585
        z_fog = 0.342
        y_fog = BS.eval_front_face_y(x_fog, z_fog)
        yaw_fog = -side * 0.22
        objs.append(make_box(f"Front_FogLight_Bezel_{tag}", size=(0.142, 0.036, 0.056),
                             location=(x_fog, y_fog - 0.010, z_fog), rotation=(0.0, 0.0, yaw_fog),
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_box(f"Front_FogLight_Reflector_{tag}", size=(0.118, 0.018, 0.040),
                             location=(x_fog, y_fog - 0.002, z_fog), rotation=(0.0, 0.0, yaw_fog),
                             bevel=0.004, mat_name="mirror_chrome", col=col, parent=parent))
        objs.append(make_box(f"Front_FogLight_Lens_{tag}", size=(0.122, 0.008, 0.042),
                             location=(x_fog, y_fog + 0.008, z_fog), rotation=(0.0, 0.0, yaw_fog),
                             bevel=0.003, mat_name="glass_headlight", col=col, parent=parent))

    return objs


def _build_rear_bumper_black(col, parent=None):
    """
    Массивный текстурированный МАТОВО-ЧЁРНЫЙ задний бампер VW T4 (фото 04!):
    - заворачивает по углам к задним аркам (Z = 0.265..0.554);
    - широкая горизонтальная верхняя ступенька под 5-ю дверь;
    - пара встроенных рубиново-красных угловых катафотов строго под задними фонарями (фото 04!).
    """
    objs = []
    n_s = 64

    def rbumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.815 * math.sin(u * math.pi * 0.5))
            y = BS.eval_rear_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_rear_face_y(0.815, z)
            dz_r = z - S.TIRE_RADIUS
            y_arch_end = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.815 + 0.044 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    z_levels = [0.265, 0.310, 0.385, 0.460, 0.530, 0.554]
    grid_rb = []
    for iz, z in enumerate(z_levels):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, z)
            if iz == 0:
                p.y += 0.042 * max(0.0, 1.0 - abs(s) * 0.85)
                p.x *= 0.96
            row.append(p)
        grid_rb.append(row)

    # Широкая верхняя ступенька-полка заднего бампера T4 (уходит внутрь под 5-ю дверь!)
    shelf = []
    for i, p in enumerate(grid_rb[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.088 * max(0.0, 1.0 - (abs(s) / 0.84) ** 2) + 0.018
        shelf.append(Vector((p.x * (1.0 - 0.025 * (1.0 - abs(s))), p.y + fl, 0.554)))
    grid_rb.append(shelf)

    rb_obj = create_mesh_object("Rear_Bumper_Black", build_grid_bmesh(grid_rb),
                                mat_name="bumper_black_textured", col=col, parent=parent,
                                smooth=True, edge_split_deg=52.0)
    add_subsurf(rb_obj, 1, 1)
    objs.append(rb_obj)

    # Два прямоугольных рубиново-красных угловых катафота в чёрном бампере прямо под фонарями (фото 04!)
    for side, tag in [(-1, "L"), (1, "R")]:
        x_rf = side * 0.752
        z_rf = 0.445
        y_rf = BS.eval_rear_face_y(x_rf, z_rf)
        yaw_rf = side * 0.24
        objs.append(make_box(f"Rear_Bumper_ReflectorFrame_{tag}", size=(0.098, 0.024, 0.056),
                             location=(x_rf, y_rf + 0.004, z_rf), rotation=(0.0, 0.0, yaw_rf),
                             bevel=0.004, mat_name="trim_black_matte", col=col, parent=parent))
        rf = make_box(f"Rear_Bumper_Reflector_{tag}", size=(0.086, 0.012, 0.044),
                      location=(x_rf, y_rf - 0.005, z_rf), rotation=(0.0, 0.0, yaw_rf),
                      bevel=0.003, mat_name="taillight_reflector_red", col=col, parent=parent)
        assign_planar_uv(rf.data, axis="Y")
        objs.append(rf)

    return objs


def _build_roof_sides_pillars_rails_jambs(col, parent=None):
    """
    Высокая ровная крыша VW T4 (Z = 1.940) с продольными жёлобками водостока,
    глухая левая боковина с большим средним окном и лючком бака за водительской дверью (фото 06!),
    правый проём сдвижной двери с подножкой и ФИРМЕННОЙ ХРОМИРОВАННОЙ РЕЛЬСОЙ (фото 04!),
    стойки A/B/C/D, задние углы над низкими фонарями и проём огромной 5-й двери!
    """
    objs = []

    # 1. Ровная высокая крыша микроавтобуса VW T4 (от Y = -2.255 до Y = +0.648, с плавным скруглением задних углов!)
    nx, ny = 24, 28
    g_roof = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y_c = -2.255 + (0.648 - (-2.255)) * ty
        xr_lim, _, _ = BS.eval_greenhouse_rail(y_c)
        xr_roof = xr_lim - 0.024
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * xr_roof
            # Плавное скругление задней кромки крыши по дуге 5-й двери (0 выступающих углов!)
            y = y_c + (0.044 * (abs(u) ** 2.2) if ty < 0.15 else 0.0) * (1.0 - min(1.0, ty / 0.15))
            z = BS.eval_roof_z(x, y)
            if -2.05 < y < 0.45 and abs(x) < 0.62:
                z += 0.0035 * math.cos(abs(x) * 28.0)
            row.append(Vector((x, y, z)))
        g_roof.append(row)
    objs.append(create_mesh_object("Roof_Main_Panel",
                                   build_grid_bmesh(g_roof, flange_depth=0.018, flange_dir=(0, 0, -1)),
                                   mat_name="paint_candy_white", col=col, parent=parent,
                                   smooth=True, edge_split_deg=50.0))

    # Чёрные резиновые уплотнители продольных водосточных жёлобков крыши T4 (утоплены в жёлоб!)
    for side, tag in [(-1, "L"), (1, "R")]:
        gt_pts = []
        for k in range(24):
            y = 0.635 - (0.635 - (-2.215)) * k / 23.0
            xr, zr, _ = BS.eval_greenhouse_rail(y)
            gt_pts.append(Vector((side * (xr - 0.028), y, BS.eval_roof_z(xr - 0.028, y) - 0.001)))
        objs.append(make_tube_along_points(f"Roof_Gutter_Trim_{tag}", gt_pts, radius=0.0045,
                                           segments=8, samples=24, mat_name="rubber_black",
                                           col=col, parent=parent))

    # 2. ГЛУХАЯ ЛЕВАЯ БОКОВИНА МЕЖДУ B- И C-СТОЙКАМИ (-X: стандартный T4 без левой сдвижной двери!)
    ny_m, nz_m = 20, 14
    g_lmid = []
    for iz in range(nz_m):
        tz = iz / (nz_m - 1)
        z = S.Z_SILL_BOT + tz * (S.Z_BELT - S.Z_SILL_BOT)
        row = []
        for iy in range(ny_m):
            ty = iy / (ny_m - 1)
            y = (S.Y_B_PILLAR - 0.002) * (1.0 - ty) + (S.Y_C_PILLAR + 0.002) * ty
            x = BS.eval_body_side_x(y, z, include_wheel_flare=False)
            row.append(Vector((-x, y, z)))
        g_lmid.append(row)
    lmid_o = create_mesh_object("Body_Left_MidPanel_Solid",
                                build_grid_bmesh(g_lmid, flange_depth=0.028, flange_dir=(1, 0, 0)),
                                mat_name="paint_candy_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(lmid_o, 1, 1)
    objs.append(lmid_o)

    # Левый лючок заливной горловины бака прямо за водительской дверью (-X, Y=-0.095, Z=0.615 — конформно к борту!)
    g_fl, g_flg = [], []
    for iz in range(5):
        zf = 0.535 + 0.160 * iz / 4.0
        rf, rfg = [], []
        for iy in range(5):
            yf = -0.025 - 0.140 * iy / 4.0
            xf = BS.eval_body_side_x(yf, zf, include_wheel_flare=False)
            rf.append(Vector((-(xf + 0.003), yf, zf)))
            rfg.append(Vector((-(xf + 0.0012), yf + (0.004 if iy == 0 else (-0.004 if iy == 4 else 0.0)),
                               zf + (-0.004 if iz == 0 else (0.004 if iz == 4 else 0.0)))))
        g_fl.append(rf)
        g_flg.append(rfg)
    objs.append(create_mesh_object("Fuel_Filler_FlapGap_L",
                                   build_grid_bmesh(g_flg, flange_depth=0.004, flange_dir=(1, 0, 0)),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
    objs.append(create_mesh_object("Fuel_Filler_Flap_L",
                                   build_grid_bmesh(g_fl, flange_depth=0.005, flange_dir=(1, 0, 0)),
                                   mat_name="paint_candy_white", col=col, parent=parent, smooth=True))

    # 3. ХРОМИРОВАННАЯ НАПРАВЛЯЮЩАЯ РЕЛЬСА СДВИЖНОЙ ДВЕРИ НА ПРАВОМ ЗАДНЕМ КРЫЛЕ (+X, фото 04!)
    y_r0, y_r1 = S.Y_C_PILLAR - 0.006, -2.238
    z_rail = S.Z_SLIDE_RAIL  # 0.985
    # Тёмная утопленная ниша-жёлоб направляющей
    g_rtrk = []
    for dz_t, dx_t in [(-0.024, -0.003), (-0.024, 0.006), (0.024, 0.006), (0.024, -0.003)]:
        row = []
        for k in range(18):
            y = y_r0 + (y_r1 - y_r0) * k / 17.0
            x = BS.eval_body_side_x(y, z_rail + dz_t, include_wheel_flare=False) + dx_t
            row.append(Vector((x, y, z_rail + dz_t)))
        g_rtrk.append(row)
    objs.append(create_mesh_object("SlidingDoor_Track_Backing_R",
                                   build_grid_bmesh(g_rtrk, closed_u=True),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
    # Блестящая хромированная накладка рельсы по всей длине (фото 04!)
    g_rchr = []
    for dz_c, dx_c in [(-0.015, 0.005), (-0.015, 0.014), (0.015, 0.014), (0.015, 0.005)]:
        row = []
        for k in range(18):
            y = (y_r0 - 0.025) + ((y_r1 + 0.025) - (y_r0 - 0.025)) * k / 17.0
            x = BS.eval_body_side_x(y, z_rail + dz_c, include_wheel_flare=False) + dx_c
            row.append(Vector((x, y, z_rail + dz_c)))
        g_rchr.append(row)
    objs.append(create_mesh_object("SlidingDoor_ChromeRail_R",
                                   build_grid_bmesh(g_rchr, closed_u=True),
                                   mat_name="chrome", col=col, parent=parent,
                                   smooth=True, edge_split_deg=38.0))
    # Чёрные торцевые заглушки рельсы (спереди и сзади!)
    for y_ec, etag in [(y_r0 - 0.014, "Front"), (y_r1 + 0.014, "Rear")]:
        x_ec = BS.eval_body_side_x(y_ec, z_rail, include_wheel_flare=False) + 0.008
        objs.append(make_box(f"SlidingDoor_RailCap_{etag}_R", size=(0.018, 0.036, 0.048),
                             location=(x_ec, y_ec, z_rail), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    # 4. ПОРОГИ, ПОЛНОРОСТОВЫЕ СТОЙКИ A/B/C/D, ЗАДНИЕ УГЛЫ НАД ФОНАРЯМИ И ОКОННЫЕ УПЛОТНИТЕЛИ (БЕЗ СТЁКОЛ!)
    for side, tag in [(-1, "L"), (1, "R")]:
        # Порог кузова (Z = 0.242..0.285): слева — под передней дверью, справа — под передней и сдвижной дверью!
        y_sill_r = (S.Y_B_PILLAR - 0.01) if side < 0 else (S.Y_C_PILLAR - 0.01)
        g_sill = []
        for z, x_in in [(0.242, 0.006), (0.264, 0.0), (0.285, 0.0), (0.286, 0.068), (0.275, 0.145)]:
            row = []
            for iy in range(24):
                y = y_sill_r + (1.035 - y_sill_r) * iy / 23.0
                x = BS.eval_body_side_x(y, max(z, 0.246), include_wheel_flare=False) - x_in
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        objs.append(create_mesh_object(f"Body_Sill_{tag}", build_grid_bmesh(g_sill),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        # Чёрная антигравийная накладка нижней кромки порога от передней арки до задней арки
        g_bsk = []
        for z, dx in [(0.228, 0.056), (0.236, 0.010), (0.252, 0.002)]:
            row = []
            for iy in range(24):
                y = -1.165 + (1.035 - (-1.165)) * iy / 23.0
                x = BS.eval_body_side_x(y, max(z, 0.244), include_wheel_flare=False) - dx
                row.append(Vector((side * x, y, z)))
            g_bsk.append(row)
        objs.append(create_mesh_object(f"Sill_Black_Skirt_{tag}", build_grid_bmesh(g_bsk),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Ступенька-подножка входа в кабину + у правой сдвижной двери!
        objs.append(make_box(f"Cab_StepWell_Tread_{tag}", size=(0.145, 0.62, 0.022),
                             location=(side * 0.745, 0.52, 0.292), bevel=0.004,
                             mat_name="trim_black_matte", col=col, parent=parent))
        if side > 0:
            objs.append(make_box("SlidingDoor_StepWell_Tread_R", size=(0.165, 1.04, 0.024),
                                 location=(0.740, -0.555, 0.296), bevel=0.005,
                                 mat_name="trim_black_matte", col=col, parent=parent))

        # Непрерывная силовая дуга A-стойки + верхняя балка крыши (Cant Rail) от Y = +1.14 до Y = -2.212!
        n_arc = 40
        g_frame = []
        sec_offsets = [(-0.002, 0.002), (0.008, -0.022), (-0.024, -0.024), (-0.058, -0.024), (-0.056, -0.002)]
        for so_x, so_z in sec_offsets:
            row = []
            for k in range(n_arc):
                y = 1.140 - (1.140 - (-2.212)) * k / (n_arc - 1)
                xr, zr, _ = BS.eval_greenhouse_rail(y)
                px = side * (xr + so_x)
                pz = max(S.Z_BELT - 0.004, zr + so_z)
                row.append(Vector((px, y, pz)))
            g_frame.append(row)
        objs.append(create_mesh_object(f"Body_CantRail_PillarA_{tag}",
                                       build_grid_bmesh(g_frame, closed_u=True),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # Нижняя стойка A (дверной проём передней двери) и стойка B (нижняя + верхняя!)
        objs.append(make_box(f"Body_Pillar_A_LowerJamb_{tag}", size=(0.095, 0.092, 0.85),
                             location=(side * 0.815, S.Y_DOOR_F_FRONT + 0.024, 0.705), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Body_Pillar_B_Lower_{tag}", size=(0.095, 0.115, 0.85),
                             location=(side * 0.815, S.Y_B_PILLAR, 0.705), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        g_bp = []
        for iz in range(10):
            t = iz / 9.0
            z = S.Z_BELT + t * (S.Z_ROOF_RAIL - 0.015 - S.Z_BELT)
            x_out = BS.eval_greenhouse_side_x(S.Y_B_PILLAR, z) - (0.006 if side < 0 else 0.012)
            g_bp.append([
                Vector((side * x_out, S.Y_B_PILLAR + 0.044, z)),
                Vector((side * x_out, S.Y_B_PILLAR - 0.044, z)),
                Vector((side * (x_out - 0.068), S.Y_B_PILLAR - 0.040, z)),
                Vector((side * (x_out - 0.068), S.Y_B_PILLAR + 0.040, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_B_Upper_{tag}", build_grid_bmesh(g_bp, closed_v=True),
                                       mat_name="paint_candy_white" if side < 0 else "paint_white_inner",
                                       col=col, parent=parent, smooth=False))

        # Стойка C (между средним окном / сдвижной дверью и задним окном, Y = -1.125..-1.215!)
        g_cp = []
        for iz in range(10):
            t = iz / 9.0
            z = S.Z_BELT + t * (S.Z_ROOF_RAIL - 0.015 - S.Z_BELT)
            x_out = BS.eval_greenhouse_side_x(-1.170, z)
            g_cp.append([
                Vector((side * x_out, -1.124, z)),
                Vector((side * x_out, -1.216, z)),
                Vector((side * (x_out - 0.062), -1.216, z)),
                Vector((side * (x_out - 0.062), -1.124, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_{tag}", build_grid_bmesh(g_cp, closed_v=True),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=44.0))
        if side > 0:
            # Нижняя стойка C в проёме сдвижной двери
            objs.append(make_box("Body_Pillar_C_LowerJamb_R", size=(0.095, 0.092, 0.84),
                                 location=(0.815, S.Y_C_PILLAR - 0.030, 0.705), bevel=0.008,
                                 mat_name="paint_white_inner", col=col, parent=parent))

        # Задний окрашенный угол кузова НАД низким фонарём (Z = 0.786..1.128, от боковины -2.305 к проёму 5-й двери!)
        g_rcorn = []
        for iz in range(8):
            z = 0.786 + (1.128 - 0.786) * iz / 7.0
            x_tg = BS.eval_tailgate_width_x(z) + 0.004
            x_side = BS.eval_body_side_x(S.Y_REAR_CORNER, z, include_wheel_flare=False)
            y_tg = BS.eval_rear_face_y(x_tg, z)
            row = []
            for k in range(8):
                u = k / 7.0
                if u <= 0.55:
                    t = u / 0.55
                    xx = x_tg + (x_side - 0.025 - x_tg) * t
                    yy = BS.eval_rear_face_y(xx, z)
                else:
                    t = (u - 0.55) / 0.45
                    y_c = BS.eval_rear_face_y(x_side - 0.025, z)
                    yy = y_c * (1.0 - t) + S.Y_REAR_CORNER * t
                    xx = (x_side - 0.025) * (1.0 - t) + x_side * t
                row.append(Vector((side * xx, yy, z)))
            if side < 0:
                row.reverse()
            g_rcorn.append(row)
        objs.append(create_mesh_object(f"Rear_Corner_AboveTL_{tag}",
                                       build_grid_bmesh(g_rcorn, flange_depth=0.036, flange_dir=(0, 1, 0)),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # Высокая D-стойка VW T4 (Z = 1.125..1.872), плавно заваливается вперёд вместе с 5-й дверью к крыше!
        g_dp = []
        for iz in range(12):
            tz = iz / 11.0
            z = S.Z_BELT + tz * (1.868 - S.Z_BELT)
            x_tg = BS.eval_tailgate_width_x(z) + 0.004
            y_front_d = -2.145
            y_rear_d = BS.eval_rear_face_y(x_tg, z)
            # Наружный задний угол D-стойки плавно уходит вперёд синхронно с уклоном 5-й двери (0 выступающих плавников!)
            y_corner_d = S.Y_REAR_CORNER + 0.095 * (tz ** 1.15)
            x_side_f = BS.eval_greenhouse_side_x(y_front_d, z)
            x_side_r = BS.eval_greenhouse_side_x(y_corner_d, z)
            row = []
            for k in range(10):
                u = k / 9.0
                if u <= 0.45:
                    t = u / 0.45
                    yy = y_front_d * (1.0 - t) + y_corner_d * t
                    xx = x_side_f * (1.0 - t) + x_side_r * t
                else:
                    t = (u - 0.45) / 0.55
                    xx = x_side_r * (1.0 - t) + x_tg * t
                    yy = y_corner_d * (1.0 - t) + y_rear_d * t
                row.append(Vector((side * xx, yy, z)))
            if side > 0:
                row.reverse()
            g_dp.append(row)
        objs.append(create_mesh_object(f"Body_Pillar_D_{tag}",
                                       build_grid_bmesh(g_dp, flange_depth=0.044, flange_dir=(-side * 0.5, 0.85, 0)),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=52.0))

        # Резиновые уплотнители открытых проёмов боковых окон (БЕЗ СТЁКОЛ — прямой обзор Multivan!)
        def _add_side_window_seal(sname, y_f, y_r):
            pts = []
            z0 = S.Z_BELT + 0.012
            z1 = S.Z_ROOF_RAIL - 0.042
            for k in range(6):
                yy = y_f + (y_r - y_f) * k / 5.0
                pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, z0) - 0.004), yy, z0)))
            for k in range(1, 6):
                zz = z0 + (z1 - z0) * k / 5.0
                pts.append(Vector((side * (BS.eval_greenhouse_side_x(y_r, zz) - 0.004), y_r, zz)))
            for k in range(1, 6):
                yy = y_r + (y_f - y_r) * k / 5.0
                pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, z1) - 0.004), yy, z1)))
            for k in range(1, 5):
                zz = z1 + (z0 - z1) * k / 5.0
                pts.append(Vector((side * (BS.eval_greenhouse_side_x(y_f, zz) - 0.004), y_f, zz)))
            objs.append(make_tube_along_points(sname, pts, radius=0.009, segments=8,
                                               samples=len(pts), closed=True,
                                               mat_name="rubber_black", col=col, parent=parent))

        # Заднее 3-е окно с обеих сторон
        _add_side_window_seal(f"RearQuarter_WindowSeal_{tag}", -1.224, -2.138)
        # Среднее окно на глухой левой боковине (справа среднее окно — внутри сдвижной двери Door_RR!)
        if side < 0:
            _add_side_window_seal("MidWindow_OpeningSeal_L", -0.048, -1.116)

        # Резиновые уплотнители открываемых дверных проёмов (с плотными углами — 0 выгибания через крышу!)
        f_seal = [
            (side * 0.805, 0.995, 0.305), (side * 0.805, 0.995, 0.720), (side * 0.805, 0.995, 1.125),
            (side * 0.790, 0.910, 1.380), (side * 0.765, 0.780, 1.620), (side * 0.738, 0.655, 1.812),
            (side * 0.732, 0.610, 1.830), (side * 0.730, 0.340, 1.832), (side * 0.730, 0.085, 1.830),
            (side * 0.735, 0.048, 1.805), (side * 0.775, 0.048, 1.480), (side * 0.805, 0.048, 1.125),
            (side * 0.805, 0.048, 0.720), (side * 0.805, 0.048, 0.305), (side * 0.800, 0.520, 0.296),
        ]
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_seal,
                                           radius=0.0065, segments=8, samples=len(f_seal), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"Door_Striker_Plate_Front_{tag}", size=(0.010, 0.046, 0.068),
                             location=(side * 0.848, S.Y_B_PILLAR + 0.052, 0.860), bevel=0.002,
                             mat_name="machined_steel", col=col, parent=parent))
        objs.append(make_box(f"Door_Striker_Loop_Front_{tag}", size=(0.022, 0.010, 0.028),
                             location=(side * 0.862, S.Y_B_PILLAR + 0.052, 0.860), bevel=0.003,
                             mat_name="chrome", col=col, parent=parent))

        if side > 0:
            # Периметральный уплотнитель проёма правой сдвижной двери (плотные углы -> 0 выгибания!)
            sl_seal = [
                (0.805, -0.022, 0.305), (0.805, -0.022, 0.720), (0.805, -0.022, 1.125),
                (0.770, -0.022, 1.480), (0.734, -0.022, 1.805), (0.730, -0.065, 1.830),
                (0.730, -0.560, 1.832), (0.730, -1.060, 1.830), (0.734, -1.105, 1.805),
                (0.770, -1.105, 1.480), (0.805, -1.105, 1.125), (0.805, -1.105, 0.720),
                (0.805, -1.105, 0.305), (0.800, -0.560, 0.296),
            ]
            objs.append(make_tube_along_points("Door_Opening_Seal_Slide_R", sl_seal,
                                               radius=0.0065, segments=8, samples=len(sl_seal), closed=True,
                                               mat_name="rubber_black", col=col, parent=parent))
            # Верхняя и нижняя внутренние направляющие каналы сдвижной двери
            objs.append(make_box("SlidingDoor_UpperTrackChannel_R", size=(0.042, 1.10, 0.024),
                                 location=(0.742, -0.560, 1.842), bevel=0.003,
                                 mat_name="chassis_black", col=col, parent=parent))
            objs.append(make_box("SlidingDoor_LowerTrackChannel_R", size=(0.048, 1.10, 0.024),
                                 location=(0.798, -0.560, 0.285), bevel=0.003,
                                 mat_name="chassis_black", col=col, parent=parent))

    # 5. ПРОЁМ ОГРОМНОЙ 5-Й ДВЕРИ БАГАЖНИКА VW T4 (верхняя перемычка, уплотнитель, порог, скоба замка!)
    tg_seal = []
    for k in range(9):
        x = -0.610 + 1.220 * k / 8.0
        tg_seal.append(Vector((x, -2.268, BS.eval_roof_z(x, -2.268) - 0.028)))
    for k in range(1, 10):
        t = k / 9.0
        z = 1.842 * (1.0 - t) + 0.568 * t
        x = BS.eval_tailgate_width_x(z) - 0.014
        y = BS.eval_rear_face_y(x, z) + 0.028
        tg_seal.append(Vector((x, y, z)))
    for k in range(1, 9):
        x = 0.695 - 1.390 * k / 8.0
        tg_seal.append(Vector((x, BS.eval_rear_face_y(x, 0.568) + 0.028, 0.568)))
    for k in range(1, 9):
        t = k / 9.0
        z = 0.568 * (1.0 - t) + 1.842 * t
        x = -(BS.eval_tailgate_width_x(z) - 0.014)
        y = BS.eval_rear_face_y(x, z) + 0.028
        tg_seal.append(Vector((x, y, z)))
    objs.append(make_tube_along_points("Trunk_Opening_Seal", tg_seal, radius=0.008, segments=8,
                                       samples=len(tg_seal), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    objs.append(make_box("Trunk_Rear_Valance_Panel", size=(1.22, 0.042, 0.16),
                         location=(0.0, -2.255, 0.475), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=parent))
    objs.append(make_box("Trunk_Sill_Trim_Black", size=(1.32, 0.062, 0.018),
                         location=(0.0, -2.265, 0.560), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Trunk_Lock_Striker", size=(0.044, 0.020, 0.026),
                         location=(0.0, -2.290, 0.578), bevel=0.003,
                         mat_name="machined_steel", col=col, parent=parent))

    return objs


# ============================================================================
# 5 ОТКРЫВАЕМЫХ ПАНЕЛЕЙ КУЗОВА VW T4 (2 ПЕРЕДНИЕ ДВЕРИ + ПРАВАЯ СДВИЖНАЯ ДВЕРЬ + КАПОТ + 5-Я ДВЕРЬ!)
# ============================================================================

def _build_front_cab_door(side, col, root_parent):
    """
    Передняя кабинaя дверь VW T4 (FL / FR):
    - ровная филёнка с фирменной горизонтальной подштамповкой Z = 0.785;
    - замкнутая оконная рама по стойке A и B (без стекла — прямой обзор в кабину!);
    - ФИРМЕННАЯ ВЕРТИКАЛЬНАЯ ЧЁРНАЯ РУЧКА В НИШЕ У СТОЙКИ B (фото 04 и 06!);
    - КРУПНЫЕ ВЕРТИКАЛЬНЫЕ МАТОВО-ЧЁРНЫЕ ФУРГОННЫЕ ЗЕРКАЛА НА СДВОЕННОЙ НОЖКЕ (фото 04 и 06!);
    - крупная конформная виниловая надпись DriveSim.org на обеих передних дверях!
    """
    side_tag = "L" if side < 0 else "R"
    d_name = f"Door_F{side_tag}"
    pivot = S.PIVOT_DOOR_FL if side < 0 else S.PIVOT_DOOR_FR
    piv_emp = make_empty(f"{d_name}_Pivot", location=pivot, col=col, parent=root_parent, size=0.025)
    pv = Vector(pivot)
    objs = []

    y_f = S.Y_DOOR_F_FRONT - S.PANEL_GAP  # 1.0115
    y_r = S.Y_B_PILLAR + S.PANEL_GAP      # 0.0235

    # 1. Наружная филёнка передней двери (Z = 0.288..1.125)
    ny, nz = 20, 16
    grid_outer, grid_inner = [], []
    for iz in range(nz):
        tz = iz / (nz - 1)
        z = 0.288 * (1.0 - tz) + S.Z_BELT * tz
        row_o, row_i = [], []
        for iy in range(ny):
            ty = iy / (ny - 1)
            y = y_f * (1.0 - ty) + y_r * ty
            x_o = BS.eval_body_side_x(y, z, include_wheel_flare=False)
            row_o.append(Vector((side * x_o, y, z)) - pv)
            row_i.append(Vector((side * (x_o - 0.072), y, z)) - pv)
        grid_outer.append(row_o)
        grid_inner.append(row_i)

    outer_obj = create_mesh_object(f"{d_name}_Outer_Skin",
                                   build_grid_bmesh(grid_outer, flange_depth=0.026, flange_dir=(-side, 0, 0)),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=50.0)
    add_subsurf(outer_obj, 1, 1)
    objs.append(outer_obj)

    # 2. Внутренний стальной каркас двери + брус безопасности
    bm_in = bmesh.new()
    in_verts = [[bm_in.verts.new(grid_inner[iz][iy]) for iy in range(ny)] for iz in range(nz)]
    out_e = [[bm_in.verts.new(Vector((grid_outer[iz][iy].x - side * 0.027, grid_outer[iz][iy].y, grid_outer[iz][iy].z)))
              for iy in range(ny)] for iz in range(nz)]
    for iz in range(nz - 1):
        bm_in.faces.new((out_e[iz][0], out_e[iz + 1][0], in_verts[iz + 1][0], in_verts[iz][0]))
        bm_in.faces.new((out_e[iz][-1], in_verts[iz][-1], in_verts[iz + 1][-1], out_e[iz + 1][-1]))
    for iy in range(ny - 1):
        bm_in.faces.new((out_e[0][iy], in_verts[0][iy], in_verts[0][iy + 1], out_e[0][iy + 1]))
        bm_in.faces.new((out_e[-1][iy], out_e[-1][iy + 1], in_verts[-1][iy + 1], in_verts[-1][iy]))
    for iz in range(nz - 1):
        for iy in range(ny - 1):
            if iz < 2 or iz >= nz - 3 or iy < 2 or iy >= ny - 3:
                bm_in.faces.new((in_verts[iz][iy], in_verts[iz + 1][iy], in_verts[iz + 1][iy + 1], in_verts[iz][iy + 1]))
    objs.append(create_mesh_object(f"{d_name}_Inner_Shell", bm_in, mat_name="paint_white_inner",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=42.0))

    x_beam = side * (BS.eval_body_side_x(0.52, 0.62, include_wheel_flare=False) - 0.048)
    objs.append(make_tube_along_points(
        f"{d_name}_Side_Impact_Beam",
        [Vector((x_beam, y_f - 0.02, 0.64)) - pv, Vector((x_beam, y_r + 0.02, 0.58)) - pv],
        radius=0.018, segments=10, samples=6, mat_name="forged_steel", col=col, parent=piv_emp
    ))

    # 3. Замкнутая оконная рама передней двери T4 (строго <= y_f = 1.0115 — 0 столкновений при открывании!)
    def _rail_z(yy):
        _, zr, _ = BS.eval_greenhouse_rail(yy)
        return zr - 0.020

    y_a0 = y_f - 0.004
    y_b0 = y_r + 0.002
    z_a_join = _rail_z(y_a0)  # ~1.30
    z_top_b = _rail_z(y_b0)   # ~1.854
    outer_yz, inner_yz = [], []
    # Короткий передний вертикальный столбик у основания зеркала (Z = 1.125 .. 1.30)
    for k in range(5):
        t = k / 4.0
        zz = (S.Z_BELT + 0.002) * (1.0 - t) + z_a_join * t
        outer_yz.append((y_a0, zz))
        inner_yz.append((y_a0 - 0.036, max(S.Z_BELT + 0.018, zz - 0.016)))
    # Наклонная вдоль стойки A до крыши (Y = 1.008 -> 0.64 -> 0.025)
    n_top = 22
    raw_top = [(y_a0 * (1.0 - k / (n_top - 1)) + y_b0 * (k / (n_top - 1)),
                _rail_z(y_a0 * (1.0 - k / (n_top - 1)) + y_b0 * (k / (n_top - 1)))) for k in range(n_top)]
    for k in range(1, n_top):
        yo, zo = raw_top[k]
        yp, zp = raw_top[max(0, k - 1)]
        yn, zn = raw_top[min(n_top - 1, k + 1)]
        ty, tz = yn - yp, zn - zp
        ln = max(1e-5, math.hypot(ty, tz))
        ny_in, nz_in = -tz / ln, ty / ln
        w_fr = 0.034
        yi = max(yo + ny_in * w_fr, y_b0 + 0.044)
        zi = max(zo + nz_in * w_fr, S.Z_BELT + 0.018)
        if k == n_top - 1:
            yi, zi = y_b0 + 0.044, z_top_b - 0.034
        outer_yz.append((yo, zo))
        inner_yz.append((yi, zi))
    # Задняя вертикальная стойка вдоль B-стойки вниз к поясной линии
    for k in range(1, 11):
        t = k / 10.0
        outer_yz.append((y_b0, (z_top_b - 0.004) * (1.0 - t) + (S.Z_BELT + 0.002) * t))
        inner_yz.append((y_b0 + 0.044, (z_top_b - 0.034) * (1.0 - t) + (S.Z_BELT + 0.016) * t))

    bm_wf = bmesh.new()
    wf_rings = []
    for (yo, zo), (yi, zi) in zip(outer_yz, inner_yz):
        xo = BS.eval_greenhouse_side_x(yo, zo) - 0.004
        xi = BS.eval_greenhouse_side_x(yi, zi) - 0.004
        sec = [
            Vector((side * xo,         yo, zo)) - pv,
            Vector((side * (xi + 0.001), yi, zi)) - pv,
            Vector((side * (xi - 0.008), yi, zi)) - pv,
            Vector((side * (xi - 0.028), yi, zi)) - pv,
            Vector((side * (xo - 0.030), yo, zo)) - pv,
            Vector((side * (xo - 0.012), yo, zo)) - pv,
        ]
        wf_rings.append([bm_wf.verts.new(p) for p in sec])
    for k in range(len(wf_rings) - 1):
        for j in range(6):
            j2 = (j + 1) % 6
            bm_wf.faces.new((wf_rings[k][j], wf_rings[k + 1][j], wf_rings[k + 1][j2], wf_rings[k][j2]))
    bm_wf.faces.new(tuple(wf_rings[0]))
    bm_wf.faces.new(tuple(reversed(wf_rings[-1])))
    objs.append(create_mesh_object(f"{d_name}_Window_Frame", bm_wf, mat_name="paint_candy_white",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=42.0))

    # Чёрный резиновый внутренний уплотнитель проёма окна + нижний подоконный водосъёмник
    g_ch = []
    for (yo, zo), (yi, zi) in zip(outer_yz, inner_yz):
        xi = BS.eval_greenhouse_side_x(yi, zi) - 0.004
        dy_i, dz_i = yi - yo, zi - zo
        ln_i = max(1e-5, math.hypot(dy_i, dz_i))
        yn, zn = yi + (dy_i / ln_i) * 0.008, zi + (dz_i / ln_i) * 0.008
        g_ch.append([
            Vector((side * (xi - 0.001), yi, zi)) - pv,
            Vector((side * (xi - 0.002), yn, zn)) - pv,
            Vector((side * (xi - 0.018), yn, zn)) - pv,
            Vector((side * (xi - 0.018), yi, zi)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Window_RunChannel", build_grid_bmesh(g_ch, closed_v=True),
                                   mat_name="rubber_black", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    g_bsl = []
    for k in range(14):
        yy = y_f * (1.0 - k / 13.0) + y_r * (k / 13.0)
        xb = BS.eval_x_belt(yy)
        g_bsl.append([
            Vector((side * (xb + 0.003), yy, S.Z_BELT + 0.001)) - pv,
            Vector((side * (xb + 0.003), yy, S.Z_BELT + 0.018)) - pv,
            Vector((side * (xb - 0.028), yy, S.Z_BELT + 0.018)) - pv,
            Vector((side * (xb - 0.028), yy, S.Z_BELT + 0.001)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Belt_RubberSeal", build_grid_bmesh(g_bsl, closed_v=True),
                                   mat_name="rubber_black", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))

    # 4. Крупная конформная деколь "DriveSim.org" на ровном поле обеих передних дверей (Z = 0.51..0.72!)
    nu_d, nv_d = 18, 6
    u_fd = [k / (nu_d - 1) for k in range(nu_d)]
    v_fd = [k / (nv_d - 1) for k in range(nv_d)]
    g_dec = []
    for v in v_fd:
        zz = 0.505 + v * (0.715 - 0.505)
        row = []
        for u in u_fd:
            yy = (0.93 - u * 0.80) if side < 0 else (0.13 + u * 0.80)
            xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0026
            row.append(Vector((side * xx, yy, zz)) - pv)
        g_dec.append(row)
    objs.append(make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec, u_fd, v_fd,
                                     "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 5. ФИРМЕННАЯ ВЕРТИКАЛЬНАЯ ЧЁРНАЯ РУЧКА VW T4 У ЗАДНЕГО ШВА ПЕРЕДНЕЙ ДВЕРИ (фото 04 & 06!)
    y_h = y_r + 0.052  # ~0.075 (рядом со стойкой B!)
    z_h = 1.015
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    # Утопленная вертикальная чёрная чашка-основание + вертикальная чёрная рукоятка + личинка замка
    objs.append(make_box(f"{d_name}_VerticalHandle_Base", size=(0.014, 0.044, 0.145),
                         location=Vector((side * (x_h + 0.002), y_h, z_h)) - pv, bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_VerticalHandle_Grip", size=(0.024, 0.032, 0.122),
                         location=Vector((side * (x_h + 0.015), y_h, z_h + 0.006)) - pv, bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Key_Cylinder", radius=0.0065, depth=0.008, segments=16,
                              axis="X", location=Vector((side * (x_h + 0.012), y_h, z_h - 0.048)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))

    # 6. КРУПНЫЕ МАТОВО-ЧЁРНЫЕ ФУРГОННЫЕ ЗЕРКАЛА VW T4 НА СДВОЕННОЙ НОЖКЕ (фото 04 & 06!)
    y_mir, z_mir = 0.915, 1.215
    x_mb = BS.eval_greenhouse_side_x(y_mir, z_mir)
    # Основание на двери + сдвоенная чёрная стойка-кронштейн
    objs.append(make_box(f"{d_name}_Mirror_BasePlate", size=(0.024, 0.105, 0.125),
                         location=Vector((side * (x_mb - 0.004), y_mir + 0.015, z_mir - 0.045)) - pv,
                         bevel=0.007, mat_name="trim_black_matte", col=col, parent=piv_emp))
    for dz_arm, atag in [(-0.042, "Bot"), (0.022, "Top")]:
        objs.append(make_box(f"{d_name}_Mirror_Arm_{atag}", size=(0.088, 0.034, 0.022),
                             location=Vector((side * (x_mb + 0.042), y_mir - 0.006, z_mir + dz_arm)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
    # Большой прямоугольный матово-чёрный корпус фургонного зеркала T4 (высокий, со скруглениями!)
    mir_c = Vector((side * (x_mb + 0.135), y_mir - 0.018, z_mir + 0.030)) - pv
    objs.append(make_box(f"{d_name}_Mirror_Housing", size=(0.155, 0.068, 0.190),
                         location=mir_c, rotation=(0.0, 0.0, side * 0.10), bevel=0.020, bevel_segs=3,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Mirror_FrameInner", size=(0.136, 0.014, 0.170),
                         location=mir_c + Vector((0.0, -0.029, 0.0)), rotation=(0.0, 0.0, side * 0.10),
                         bevel=0.006, mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Mirror_Glass", size=(0.126, 0.006, 0.160),
                         location=mir_c + Vector((0.0, -0.034, 0.0)), rotation=(0.0, 0.0, side * 0.10),
                         bevel=0.002, mat_name="mirror_chrome", col=col, parent=piv_emp))

    # 7. Петли, гофра проводки, ограничитель и замок передней двери
    for hz in [0.460, 0.880]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.050, 0.044, 0.058),
                             location=Vector((side * 0.835, y_f - 0.005, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.0065, depth=0.064,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.845, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.015, depth=0.075, segments=14,
                              axis="Y", location=Vector((side * 0.818, y_f + 0.015, 0.680)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.028, 0.020, 0.088),
                         location=Vector((side * (BS.eval_body_side_x(y_r + 0.012, 0.86) - 0.036), y_r + 0.012, 0.860)) - pv,
                         bevel=0.003, mat_name="machined_steel", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_sliding_door_rr(col, root_parent):
    """
    ПРАВАЯ СДВИЖНАЯ ДВЕРЬ МИКРОАВТОБУСА VW T4 (Door_RR, open_door_RR!):
    - движется по драйверу location X/Y: сначала выдвигается наружу (+X на +0.095 м),
      затем сдвигается НАЗАД (-Y на -1.00 м) вдоль хромированной направляющей рельсы (фото 04!);
    - полноростовая прямоугольная панель (Y = +0.016 .. -1.121, Z = 0.288 .. 1.855) с большим
      средним окном БЕЗ СТЕКЛА и чёрным уплотнителем;
    - ФИРМЕННАЯ ВЕРТИКАЛЬНАЯ ЧЁРНАЯ РУЧКА у переднего шва (рядом с ручкой передней двери — фото 04!);
    - стальные роликовые кронштейны (задний центральный входит прямо в хромированную рельсу, верхний и нижний!).
    """
    d_name = "Door_RR"
    pivot = S.PIVOT_DOOR_RR
    piv_emp = make_empty(f"{d_name}_Pivot", location=pivot, col=col, parent=root_parent, size=0.03)
    pv = Vector(pivot)
    objs = []

    y_f = S.Y_B_PILLAR - S.PANEL_GAP      # +0.0165
    y_r = S.Y_C_PILLAR + S.PANEL_GAP      # -1.1215

    # 1. Нижняя наружная филёнка сдвижной двери (Z = 0.288..1.126, повторяет подштамповку Z = 0.785!)
    ny, nz = 22, 16
    g_out, g_in = [], []
    for iz in range(nz):
        tz = iz / (nz - 1)
        z = 0.288 * (1.0 - tz) + S.Z_BELT * tz
        ro, ri = [], []
        for iy in range(ny):
            ty = iy / (ny - 1)
            y = y_f * (1.0 - ty) + y_r * ty
            x_o = BS.eval_body_side_x(y, z, include_wheel_flare=False)
            ro.append(Vector((x_o, y, z)) - pv)
            ri.append(Vector((x_o - 0.068, y, z)) - pv)
        g_out.append(ro)
        g_in.append(ri)
    out_o = create_mesh_object(f"{d_name}_Outer_Skin",
                               build_grid_bmesh(g_out, flange_depth=0.026, flange_dir=(-1, 0, 0)),
                               mat_name="paint_candy_white", col=col, parent=piv_emp,
                               smooth=True, edge_split_deg=50.0)
    add_subsurf(out_o, 1, 1)
    objs.append(out_o)

    # Внутренний стальной каркас нижней части сдвижной двери
    bm_in = bmesh.new()
    iv = [[bm_in.verts.new(g_in[iz][iy]) for iy in range(ny)] for iz in range(nz)]
    oe = [[bm_in.verts.new(Vector((g_out[iz][iy].x - 0.027, g_out[iz][iy].y, g_out[iz][iy].z)))
           for iy in range(ny)] for iz in range(nz)]
    for iz in range(nz - 1):
        bm_in.faces.new((oe[iz][0], oe[iz + 1][0], iv[iz + 1][0], iv[iz][0]))
        bm_in.faces.new((oe[iz][-1], iv[iz][-1], iv[iz + 1][-1], oe[iz + 1][-1]))
    for iy in range(ny - 1):
        bm_in.faces.new((oe[0][iy], iv[0][iy], iv[0][iy + 1], oe[0][iy + 1]))
        bm_in.faces.new((oe[-1][iy], oe[-1][iy + 1], iv[-1][iy + 1], iv[-1][iy]))
    for iz in range(nz - 1):
        for iy in range(ny - 1):
            if iz < 2 or iz >= nz - 3 or iy < 2 or iy >= ny - 3:
                bm_in.faces.new((iv[iz][iy], iv[iz + 1][iy], iv[iz + 1][iy + 1], iv[iz][iy + 1]))
    objs.append(create_mesh_object(f"{d_name}_Inner_Shell", bm_in, mat_name="paint_white_inner",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=42.0))

    # 2. Верхняя П-образная оконная рама сдвижной двери (Z = 1.124 .. 1.852, без стекла!)
    z_t = S.Z_ROOF_RAIL - 0.018
    # Передняя стойка (Y = y_f .. y_f - 0.056), верхняя перекладина (Z = z_t .. z_t - 0.044), задняя стойка (Y = y_r + 0.054 .. y_r)
    outer_yz, inner_yz = [], []
    # Передняя стойка снизу вверх
    for k in range(10):
        t = k / 9.0
        zz = (S.Z_BELT + 0.001) * (1.0 - t) + z_t * t
        outer_yz.append((y_f, zz))
        inner_yz.append((y_f - 0.056, (S.Z_BELT + 0.018) * (1.0 - t) + (z_t - 0.042) * t))
    # Верхняя перекладина спереди назад
    for k in range(1, 16):
        t = k / 15.0
        yy = y_f * (1.0 - t) + y_r * t
        yi = (y_f - 0.056) * (1.0 - t) + (y_r + 0.056) * t
        outer_yz.append((yy, z_t))
        inner_yz.append((yi, z_t - 0.042))
    # Задняя стойка сверху вниз
    for k in range(1, 10):
        t = k / 9.0
        zz = z_t * (1.0 - t) + (S.Z_BELT + 0.001) * t
        outer_yz.append((y_r, zz))
        inner_yz.append((y_r + 0.056, (z_t - 0.042) * (1.0 - t) + (S.Z_BELT + 0.018) * t))

    bm_wf = bmesh.new()
    wf_rings = []
    for (yo, zo), (yi, zi) in zip(outer_yz, inner_yz):
        xo = BS.eval_greenhouse_side_x(yo, zo) - 0.003
        xi = BS.eval_greenhouse_side_x(yi, zi) - 0.003
        sec = [
            Vector((xo,         yo, zo)) - pv,
            Vector((xi + 0.001, yi, zi)) - pv,
            Vector((xi - 0.008, yi, zi)) - pv,
            Vector((xi - 0.028), yi, zi) - pv if False else Vector((xi - 0.028, yi, zi)) - pv,
            Vector((xo - 0.030, yo, zo)) - pv,
            Vector((xo - 0.012, yo, zo)) - pv,
        ]
        wf_rings.append([bm_wf.verts.new(p) for p in sec])
    for k in range(len(wf_rings) - 1):
        for j in range(6):
            j2 = (j + 1) % 6
            bm_wf.faces.new((wf_rings[k][j], wf_rings[k + 1][j], wf_rings[k + 1][j2], wf_rings[k][j2]))
    bm_wf.faces.new(tuple(wf_rings[0]))
    bm_wf.faces.new(tuple(reversed(wf_rings[-1])))
    objs.append(create_mesh_object(f"{d_name}_Window_Frame", bm_wf, mat_name="paint_candy_white",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=42.0))

    # Замкнутый чёрный резиновый уплотнитель большого среднего окна сдвижной двери (БЕЗ СТЕКЛА!)
    w_pts = []
    z0_w, z1_w = S.Z_BELT + 0.016, z_t - 0.042
    yf_w, yr_w = y_f - 0.056, y_r + 0.056
    for k in range(8):
        yy = yf_w + (yr_w - yf_w) * k / 7.0
        w_pts.append(Vector((BS.eval_greenhouse_side_x(yy, z0_w) - 0.006, yy, z0_w)) - pv)
    for k in range(1, 6):
        zz = z0_w + (z1_w - z0_w) * k / 5.0
        w_pts.append(Vector((BS.eval_greenhouse_side_x(yr_w, zz) - 0.006, yr_w, zz)) - pv)
    for k in range(1, 8):
        yy = yr_w + (yf_w - yr_w) * k / 7.0
        w_pts.append(Vector((BS.eval_greenhouse_side_x(yy, z1_w) - 0.006, yy, z1_w)) - pv)
    for k in range(1, 5):
        zz = z1_w + (z0_w - z1_w) * k / 5.0
        w_pts.append(Vector((BS.eval_greenhouse_side_x(yf_w, zz) - 0.006, yf_w, zz)) - pv)
    objs.append(make_tube_along_points(f"{d_name}_Window_Seal", w_pts, radius=0.009, segments=8,
                                       samples=len(w_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=piv_emp))

    # 3. ФИРМЕННАЯ ВЕРТИКАЛЬНАЯ ЧЁРНАЯ РУЧКА СДВИЖНОЙ ДВЕРИ (у переднего шва, рядом с ручкой Door_FR — фото 04!)
    y_h = y_f - 0.055  # -0.0385 (парная ручка через шов B-стойки от +0.075!)
    z_h = 1.015
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    objs.append(make_box(f"{d_name}_VerticalHandle_Base", size=(0.014, 0.044, 0.145),
                         location=Vector((x_h + 0.002, y_h, z_h)) - pv, bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_VerticalHandle_Grip", size=(0.024, 0.032, 0.122),
                         location=Vector((x_h + 0.015, y_h, z_h + 0.006)) - pv, bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))

    # 4. Механизм сдвижной двери: задний центральный роликовый кронштейн (входит в рельсу!), верхний и нижний!
    x_rb = BS.eval_body_side_x(y_r, S.Z_SLIDE_RAIL, include_wheel_flare=False)
    objs.append(make_box(f"{d_name}_RearRoller_Bracket", size=(0.088, 0.058, 0.036),
                         location=Vector((x_rb - 0.036, y_r + 0.010, S.Z_SLIDE_RAIL)) - pv, bevel=0.005,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_RearRoller_Wheel", radius=0.014, depth=0.018, segments=14,
                              axis="Z", location=Vector((x_rb - 0.076, y_r + 0.006, S.Z_SLIDE_RAIL)) - pv,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    # Верхний и нижний внутренние роликовые поводки у переднего угла сдвижной двери (строго внутри рельсов!)
    objs.append(make_box(f"{d_name}_TopRoller_Arm", size=(0.046, 0.046, 0.020),
                         location=Vector((0.720, y_f - 0.045, 1.836)) - pv, bevel=0.004,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_BotRoller_Arm", size=(0.072, 0.054, 0.022),
                         location=Vector((0.820, y_f - 0.045, 0.296)) - pv, bevel=0.004,
                         mat_name="forged_steel", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_hood(col, root_parent):
    """
    Короткий покатый капот VW T4 1995 «Langer Vorderwagen» (фото 06!):
    - плавный покатый контур Candy White от жабо к верхней решётке;
    - ФИРМЕННАЯ ЧЁРНАЯ ЩЕЛЕВАЯ РЕШЁТКА ВОЗДУХОЗАБОРНИКА ВВЕРХУ КАПОТА (подвод воздуха к TMIC и салону — фото 06!);
    - крупная конформная виниловая деколь DriveSim.org по центру капота;
    - внутренний каркас жёсткости, шумоизоляция, уплотнитель воздуховода TMIC, замок, петли и газовый упор!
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
                                  build_grid_bmesh(grid_h, flange_depth=0.020, flange_dir=(0, 0, -1)),
                                  mat_name="paint_candy_white", col=col, parent=piv_emp,
                                  smooth=True, edge_split_deg=50.0)
    add_subsurf(hood_obj, 1, 1)
    objs.append(hood_obj)

    # ФИРМЕННАЯ ШИРОКАЯ ЧЁРНАЯ ВОЗДУХОЗАБОРНАЯ РЕШЁТКА НА КАПОТЕ У ЖАБО (фото 06!)
    # Повторяет наклон капота строго в зоне Y = 1.480..1.568, |x| <= 0.445!
    g_vent_bg = []
    for iy_v in range(5):
        yv = 1.480 + (1.568 - 1.480) * iy_v / 4.0
        row = []
        for ix_v in range(20):
            xv = -0.445 + 0.890 * ix_v / 19.0
            zv = BS.eval_hood_z(xv, yv) + 0.0025
            row.append(Vector((xv, yv, zv)) - pv)
        g_vent_bg.append(row)
    objs.append(create_mesh_object("Hood_AirVent_Frame",
                                   build_grid_bmesh(g_vent_bg, flange_depth=0.012, flange_dir=(0, 0, -1)),
                                   mat_name="trim_black_matte", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=40.0))
    # 3 горизонтальные чёрные планки-жалюзи + 11 вертикальных перемычек внутри решётки капота
    for il, y_sl in enumerate([1.498, 1.524, 1.550]):
        pts_sl = [Vector((-0.435 + 0.870 * k / 15.0, y_sl, BS.eval_hood_z(-0.435 + 0.870 * k / 15.0, y_sl) + 0.0065)) - pv
                  for k in range(16)]
        objs.append(make_tube_along_points(f"Hood_AirVent_Slat_{il+1}", pts_sl, radius=0.0042,
                                           segments=6, samples=16, mat_name="gloss_black",
                                           col=col, parent=piv_emp))
    for ir_v in range(11):
        xr_v = -0.40 + 0.80 * ir_v / 10.0
        p0 = Vector((xr_v, 1.484, BS.eval_hood_z(xr_v, 1.484) + 0.0055)) - pv
        p1 = Vector((xr_v, 1.564, BS.eval_hood_z(xr_v, 1.564) + 0.0055)) - pv
        objs.append(make_tube_along_points(f"Hood_AirVent_Rib_{ir_v+1}", [p0, p1], radius=0.0032,
                                           segments=6, samples=4, mat_name="trim_black_matte",
                                           col=col, parent=piv_emp))

    # Крупная конформная виниловая надпись "DriveSim.org" по центру покатого капота (между носом и решёткой!)
    nu_hd, nv_hd = 18, 8
    u_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec = []
    for v in v_hd:
        yy = 2.130 - v * (2.130 - 1.860)
        row = []
        for u in u_hd:
            xx = 0.42 - u * 0.84
            zz = BS.eval_hood_z(xx, yy) + 0.0035
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec.append(row)
    objs.append(make_conformal_decal("Hood_Decal_DriveSim", g_dec, u_hd, v_hd,
                                     "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # Внутренний каркас капота + шумоизоляция + уплотнитель воздухозаборника на интеркулер TMIC!
    grid_hi = []
    for iy in range(12):
        ty = iy / 11.0
        y = (y_start + 0.03) + (2.18 - y_start) * ty
        x_lim = BS.eval_hood_seam_x(y) - 0.048
        row = []
        for ix in range(14):
            u = -1.0 + 2.0 * ix / 13.0
            x = u * x_lim
            z = BS.eval_hood_z(x, y) - 0.024
            if not ((iy in (0, 1, 5, 6, 10, 11)) or (ix in (0, 1, 6, 7, 12, 13))):
                z += 0.011
            row.append(Vector((x, y, z)) - pv)
        grid_hi.append(row)
    objs.append(create_mesh_object("Hood_Inner_Reinforcement", build_grid_bmesh(grid_hi),
                                   mat_name="paint_white_inner", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))

    # Замок, петли, форсунки омывателя и газовый упор капота
    objs.append(make_box("Hood_Striker_Plate", size=(0.105, 0.042, 0.012),
                         location=Vector((0.0, 2.195, 0.862)) - pv, bevel=0.002,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_Striker_Hook", radius=0.0055, depth=0.036, segments=12,
                              axis="Z", location=Vector((0.0, 2.195, 0.842)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.020, 0.135, 0.028),
                             location=Vector((side * 0.680, 1.460, 1.135)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.024, 0.030, 0.010),
                             location=Vector((side * 0.34, 1.445, BS.eval_hood_z(0.34, 1.445) + 0.003)) - pv,
                             bevel=0.003, mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_GasStrut_Body", radius=0.009, depth=0.26, segments=14,
                              axis="Y", location=Vector((-0.665, 1.66, 1.050)) - pv,
                              rotation=(-0.34, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_GasStrut_Rod", radius=0.0045, depth=0.22, segments=12,
                              axis="Y", location=Vector((-0.665, 1.82, 1.050 - 0.16 * math.sin(0.34))) - pv,
                              rotation=(-0.34, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))
    objs.append(make_box("Hood_GasStrut_Bracket", size=(0.024, 0.036, 0.044),
                         location=Vector((-0.665, 1.54, 1.095)) - pv, bevel=0.003,
                         mat_name="paint_white_inner", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_rear_liftgate_trunk(col, root_parent):
    """
    ОГРОМНАЯ ВЫСОКАЯ ПОДЪЁМНАЯ 5-Я ДВЕРЬ VW T4 (open_trunk, фото 04!):
    - верхние петли у края крыши (Y = -2.265, Z = 1.882), открывается ВВЕРХ на 90°!
    - нижняя широкая металлическая панель (Z = 0.562..1.132) с нишей госномера WOB T4 196;
    - огромное почти квадратное окно БЕЗ СТЕКЛА с чёрным резиновым уплотнителем и задним дворником;
    - крупная 3D-эмблема VW по центру + 3D-шильдики TRANSPORTER (справа — фото 04!) и TDI (красная I!);
    - яркая конформная виниловая надпись DriveSim.org на чистой белой нижней части 5-й двери!
    """
    pv = Vector(S.PIVOT_TRUNK)
    piv_emp = make_empty("Trunk_Pivot", location=S.PIVOT_TRUNK, col=col, parent=root_parent, size=0.03)
    objs = []

    # 1. Нижняя высокая металлическая панель 5-й двери (Z = 0.562..1.132) с нишей номера (Z = 0.742..0.896)
    nx, nz_l = 28, 16
    grid_low = []
    for iz in range(nz_l):
        tz = iz / (nz_l - 1)
        z = 0.562 + tz * (1.132 - 0.562)
        x_lim = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            y = BS.eval_rear_face_y(x, z)
            # Ниша заднего госномера VW T4 (Z = 0.742..0.896, |x| < 0.305 — фото 04!)
            if 0.742 < z < 0.896 and abs(x) < 0.310:
                ef = min(1.0, (0.310 - abs(x)) / 0.024)
                vf = min(1.0, min(z - 0.742, 0.896 - z) / 0.018)
                y += 0.028 * ef * vf
            row.append(Vector((x, y, z)) - pv)
        grid_low.append(row)
    tg_low = create_mesh_object("Trunk_Lower_OuterSkin",
                                build_grid_bmesh(grid_low, flange_depth=0.038, flange_dir=(0, 1, 0)),
                                mat_name="paint_candy_white", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=None)
    add_subsurf(tg_low, 1, 2)
    objs.append(tg_low)

    # Внутренняя серая обшивка Multivan на 5-й двери + петля закрывания + замок
    g_ti = [[p + Vector((0.0, 0.048, 0.0)) for p in row[2:-2:2]] for row in grid_low[1:-1:2]]
    objs.append(create_mesh_object("Trunk_Inner_TrimPanel", build_grid_bmesh(g_ti),
                                   mat_name="interior_grey_plastic", col=col, parent=piv_emp, smooth=True))
    objs.append(make_box("Trunk_Latch_Mechanism", size=(0.082, 0.044, 0.048),
                         location=Vector((0.0, -2.318, 0.590)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    # 2. Верхняя П-образная рама вокруг огромного заднего окна VW T4 (Z = 1.128..1.878, БЕЗ СТЕКЛА!)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_ts = []
        for iz in range(12):
            tz = iz / 11.0
            z = 1.128 + tz * (1.878 - 1.128)
            x_out = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
            x_in = x_out - 0.072
            y_o = BS.eval_rear_face_y(x_out, z)
            y_i = BS.eval_rear_face_y(x_in, z)
            g_ts.append([
                Vector((side * x_out, y_o, z)) - pv,
                Vector((side * x_in,  y_i, z)) - pv,
                Vector((side * x_in,  y_i + 0.038, z)) - pv,
                Vector((side * x_out, y_o + 0.040, z)) - pv,
            ])
        objs.append(create_mesh_object(f"Trunk_WindowFrame_Side_{tag}",
                                       build_grid_bmesh(g_ts, closed_v=True),
                                       mat_name="paint_candy_white", col=col, parent=piv_emp,
                                       smooth=True, edge_split_deg=45.0))

    # Верхняя перекладина 5-й двери (Z = 1.788..1.880)
    g_top = []
    for iz, (z_t, dy_t) in enumerate([(1.788, 0.0), (1.860, -0.006), (1.882, 0.024), (1.872, 0.056), (1.792, 0.042)]):
        x_lim = BS.eval_tailgate_width_x(min(z_t, 1.878)) - S.PANEL_GAP
        row = []
        for ix in range(18):
            u = -1.0 + 2.0 * ix / 17.0
            x = u * x_lim
            y = BS.eval_rear_face_y(x, min(z_t, 1.878)) + dy_t
            z_cur = z_t + 0.012 * (1.0 - u * u) if iz in (1, 2) else z_t
            row.append(Vector((x, y, z_cur)) - pv)
        g_top.append(row)
    objs.append(create_mesh_object("Trunk_Upper_Header", build_grid_bmesh(g_top, closed_u=True),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=48.0))

    # Чёрный периметральный резиновый уплотнитель огромного заднего окна (БЕЗ СТЕКЛА!)
    rw_pts = []
    for k in range(10):
        x = -0.625 + 1.250 * k / 9.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 1.138) + 0.004, 1.138)) - pv)
    for k in range(1, 9):
        t = k / 8.0
        z = 1.138 + t * (1.786 - 1.138)
        x = BS.eval_tailgate_width_x(z) - 0.076
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.004, z)) - pv)
    for k in range(1, 10):
        x = 0.555 - 1.110 * k / 9.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 1.786) + 0.004, 1.786)) - pv)
    for k in range(1, 8):
        t = k / 8.0
        z = 1.786 - t * (1.786 - 1.138)
        x = -(BS.eval_tailgate_width_x(z) - 0.076)
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.004, z)) - pv)
    objs.append(make_tube_along_points("Trunk_RearWindow_Seal", rw_pts, radius=0.008, segments=8,
                                       samples=len(rw_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=piv_emp))

    # Задний дворник VW T4 (внизу слева-от-центра, щётка смотрит влево — точно как на фото 04!)
    y_rw = BS.eval_rear_face_y(-0.14, 1.118)
    objs.append(make_cylinder("Trunk_Wiper_Spindle", radius=0.012, depth=0.024, segments=14,
                              axis="Y", location=Vector((-0.14, y_rw - 0.008, 1.118)) - pv,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_tube_along_points(
        "Trunk_Wiper_Arm",
        [Vector((-0.14, y_rw - 0.020, 1.118)) - pv, Vector((-0.24, y_rw - 0.018, 1.225)) - pv,
         Vector((-0.52, y_rw - 0.012, 1.265)) - pv],
        radius=0.0065, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=piv_emp
    ))
    objs.append(make_tube_along_points(
        "Trunk_Wiper_Blade",
        [Vector((-0.34, y_rw - 0.012, 1.248)) - pv, Vector((-0.60, y_rw - 0.006, 1.275)) - pv],
        radius=0.007, segments=6, samples=6, mat_name="rubber_black", col=col, parent=piv_emp
    ))

    # Два длинных газовых упора высокой подъёмной двери багажника
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"Trunk_GasStrut_Body_{tag}", radius=0.010, depth=0.34, segments=12,
                                  axis="Z", location=Vector((side * 0.640, -2.285, 1.56)) - pv,
                                  rotation=(-0.10, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Trunk_GasStrut_Rod_{tag}", radius=0.0045, depth=0.28, segments=10,
                                  axis="Z", location=Vector((side * 0.640, -2.305, 1.32)) - pv,
                                  rotation=(-0.10, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))

    # 3. Чёрная планка подсветки номера / ручка открывания + 4-сторонняя рамка номера WOB T4 196 DriveSim.org!
    y_bar = BS.eval_rear_face_y(0.0, 0.892) + 0.004
    objs.append(make_box("Trunk_License_LightBar", size=(0.585, 0.038, 0.026),
                         location=Vector((0.0, y_bar, 0.892)) - pv, bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_box("Trunk_Release_Handle", size=(0.115, 0.022, 0.016),
                         location=Vector((0.0, y_bar + 0.004, 0.876)) - pv, bevel=0.003,
                         mat_name="rubber_black", col=col, parent=piv_emp))
    for x_lp, ltag in [(-0.155, "L"), (0.155, "R")]:
        objs.append(make_box(f"Trunk_PlateLight_Lens_{ltag}", size=(0.062, 0.016, 0.008),
                             location=Vector((x_lp, y_bar + 0.002, 0.876)) - pv, bevel=0.001,
                             mat_name="glass_headlight", col=col, parent=piv_emp))

    z_pl_c = 0.812
    y_pl_c = BS.eval_rear_face_y(0.0, z_pl_c) + 0.005
    dy_pl_s = BS.eval_rear_face_y(0.0, z_pl_c + 0.05) - BS.eval_rear_face_y(0.0, z_pl_c - 0.05)
    tilt_pl = -math.atan2(dy_pl_s, 0.10)
    rpl_piv = make_empty("Rear_License_Plate_Pivot", location=Vector((0.0, y_pl_c, z_pl_c)) - pv,
                         rotation=(tilt_pl, 0.0, 0.0), col=col, parent=piv_emp, size=0.02)
    objs.append(make_box("Rear_License_Plate_Backing", size=(0.532, 0.004, 0.132),
                         location=(0.0, 0.002, -0.005), bevel=0.0015,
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

    # 4. Крупная конформная виниловая надпись "DriveSim.org" на нижней белой части 5-й двери (прямо над чёрным бампером!)
    nu_d, nv_d = 18, 6
    u_rd = [k / (nu_d - 1) for k in range(nu_d)]
    v_rd = [k / (nv_d - 1) for k in range(nv_d)]
    g_rdec = []
    for v in v_rd:
        zz = 0.592 + v * (0.718 - 0.592)
        row = []
        for u in u_rd:
            xx = -0.44 + u * 0.88
            yy = BS.eval_rear_face_y(xx, zz) - 0.0045
            row.append(Vector((xx, yy, zz)) - pv)
        g_rdec.append(row)
    objs.append(make_conformal_decal("Trunk_Lower_Decal_DriveSim", g_rdec, u_rd, v_rd,
                                     "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 5. Крупная круглая 3D-эмблема VW по центру 5-й двери (Z = 0.992, фото 04!)
    z_vw = 0.992
    y_vw = BS.eval_rear_face_y(0.0, z_vw) - 0.006
    dy_vw = BS.eval_rear_face_y(0.0, z_vw + 0.05) - BS.eval_rear_face_y(0.0, z_vw - 0.05)
    tilt_vw = -math.atan2(dy_vw, 0.10)
    tvw_piv = make_empty("Trunk_VW_Emblem_Pivot", location=Vector((0.0, y_vw, z_vw)) - pv,
                         rotation=(tilt_vw, 0.0, 0.0), col=col, parent=piv_emp, size=0.02)
    objs.append(make_cylinder("Trunk_VW_Emblem_Base", radius=0.054, depth=0.008, segments=36,
                              axis="Y", location=(0.0, 0.001, 0.0), mat_name="gloss_black", col=col, parent=tvw_piv))
    objs.append(make_hollow_cylinder("Trunk_VW_Emblem_Ring", r_outer=0.064, r_inner=0.0545, depth=0.010,
                                     segments=36, axis="Y", location=(0.0, -0.001, 0.0),
                                     mat_name="chrome", col=col, parent=tvw_piv))
    for (p1, p2) in [
        ((-0.033, 0.042), (-0.012, -0.042)), ((-0.012, -0.042), (0.000, -0.002)),
        ((0.000, -0.002), (0.012, -0.042)),  ((0.012, -0.042), (0.033, 0.042)),
        ((-0.020, 0.046), (0.000, 0.007)),   ((0.000, 0.007),  (0.020, 0.046)),
    ]:
        objs.append(make_tube_along_points("Trunk_VW_Stroke",
                                           [Vector((p1[0], -0.0065, p1[1])), Vector((p2[0], -0.0065, p2[1]))],
                                           radius=0.0042, segments=8, samples=4,
                                           mat_name="chrome", col=col, parent=tvw_piv))

    # 6. Настоящие 3D-шильдики TRANSPORTER (справа — фото 04!) и TDI (TD хром + I красная — 2.5 TDI ACV!)
    def make_3d_badge(bname, text_str, x_w, z_w, mat_nm, size=0.034):
        y_c = BS.eval_rear_face_y(x_w, z_w)
        dy_dx = (BS.eval_rear_face_y(x_w + 0.04, z_w) - BS.eval_rear_face_y(x_w - 0.04, z_w)) / 0.08
        dy_dz = (BS.eval_rear_face_y(x_w, z_w + 0.04) - BS.eval_rear_face_y(x_w, z_w - 0.04)) / 0.08
        fc = bpy.data.curves.new(bname + "_Curve", "FONT")
        fc.body = text_str
        fc.size = size
        fc.extrude = 0.0032
        fc.bevel_depth = 0.0006
        fc.align_x = "CENTER"
        fc.align_y = "CENTER"
        fo = bpy.data.objects.new(bname, fc)
        fo.location = Vector((x_w, y_c - 0.004, z_w)) - pv
        fo.rotation_euler = (math.pi / 2.0 + math.atan(dy_dz), 0.0, math.atan(dy_dx))
        fo.data.materials.append(get_material(mat_nm))
        col.objects.link(fo)
        fo.parent = piv_emp
        return fo

    objs.append(make_3d_badge("Badge_TRANSPORTER_3D", "TRANSPORTER",  0.485, 0.895, "chrome", size=0.034))
    objs.append(make_3d_badge("Badge_MULTIVAN_3D",    "MULTIVAN",    -0.505, 0.895, "chrome", size=0.034))
    objs.append(make_3d_badge("Badge_Rear_TD_3D",     "TD",           0.520, 0.840, "chrome", size=0.038))
    objs.append(make_3d_badge("Badge_Rear_I_3D",      "I",            0.556, 0.840, "badge_red", size=0.038))

    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает кузов VW T4 1995 (Langer Vorderwagen) и все 5 открываемых элементов, возвращает пивоты."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=2.145,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.002, is_front=True,
                             col=col_body, parent=root_parent)
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=S.Y_C_PILLAR - 0.002,
                             y_rear_limit=S.Y_REAR_CORNER, is_front=False,
                             col=col_body, parent=root_parent)
        # Боковой повторитель поворота на переднем крыле VW T4
        y_rep, z_rep = 1.115, 0.855
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=False) + 0.004
        make_box(f"Side_Repeater_T4_{tag}", size=(0.012, 0.056, 0.024),
                 location=(side * x_rep, y_rep, z_rep), bevel=0.007,
                 mat_name="glass_turn_white", col=col_body, parent=root_parent)

    _build_front_nose_white_mask(col_body, parent=root_parent)
    _build_front_bumper_black(col_body, parent=root_parent)
    _build_rear_bumper_black(col_body, parent=root_parent)
    _build_roof_sides_pillars_rails_jambs(col_body, parent=root_parent)

    pivots = {}
    pivots["Door_FL"], _ = _build_front_cab_door(-1, col_clos, root_parent)
    pivots["Door_FR"], _ = _build_front_cab_door( 1, col_clos, root_parent)
    pivots["Door_RR"], _ = _build_sliding_door_rr(col_clos, root_parent)
    pivots["Hood"], _    = _build_hood(col_clos, root_parent)
    pivots["Trunk"], _   = _build_rear_liftgate_trunk(col_clos, root_parent)
    return pivots
