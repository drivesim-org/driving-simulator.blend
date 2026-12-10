# -*- coding: utf-8 -*-
"""
Построение Class-A кузова Opel Vectra B (J96, 1999 Facelift) Caravan · 2.0 DTI 16V (GM2900)
в белом цвете Casablancaweiß (474) и всех 6 открываемых панелей:
- КУЛЬТОВЫЙ КАПОТ VECTRA B с двумя выразительными V-образными скульптурными выштамповками,
  плавно перетекающими в вытянутые аэродинамические боковые зеркала на ножках-«крылышках» (фото 02, 05, 06!);
- 4 двери с монолитными П-образными оконными рамками (точные нормали ny_in, nz_in = (-tz_t/ln, ty_t/ln)),
  внутренним силовым щитом Door_Inner_MetalFrame на -side*0.068 с flange_depth=0.012 (0 mm BVH!),
  окрашенными боковыми молдингами и ручками Facelift 1999, и деколями DriveSim.org на передних дверях;
- Крашеные обтекаемые бамперы 1999 Facelift (спереди — с тонкой канавкой, широким воздухозаборником
  и ПТФ; сзади — со ступенькой и деколью DriveSim.org) и окрашенные объёмные пороги Facelift 1999;
- 5-я дверь Caravan (пивот Trunk_Pivot, драйвер open_trunk) с плавным верхним спойлером,
  полукруглой крышкой мотора заднего дворника, 3D-эмблемой Opel Blitz, 3D-шильдиками VECTRA и 2.0 DTI 16V,
  и номером GG VB 199 в объёмной рамке DriveSim.org;
- Крыша универсала с чёрными продольными рейлингами на 3 опорах (высота ровно 1.490 м) и
  чистыми проёмами окон с резиновыми уплотнителями (ПОЛНОСТЬЮ БЕЗ СТЁКОЛ!).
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
    """Строит тонкую конформную виниловую деколь по сетке точек с точными явными UV."""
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


def build_opel_blitz_3d(prefix, radius, depth, axis, face_sign, col, parent,
                        backing=True, loc=(0.0, 0.0, 0.0)):
    """
    Строит точную объёмную 3D-эмблему Opel Blitz (хромированное кольцо + острая Z-молния Opel!).
    axis: 'Y' (решётка, 5-я дверь, руль), 'X' (колёсные колпачки) или 'Z' (крышка двигателя ECOTEC!).
    face_sign: +1 или -1 — направление лицевой стороны вдоль axis.
    """
    objs = []
    r_in = radius * 0.84
    if axis == "Y":
        back_off = Vector((0.0, face_sign * depth * 0.25, 0.0))
    elif axis == "X":
        back_off = Vector((face_sign * depth * 0.25, 0.0, 0.0))
    else:
        back_off = Vector((0.0, 0.0, face_sign * depth * 0.25))

    if backing:
        objs.append(make_cylinder(f"{prefix}_Backing", radius=r_in * 1.02, depth=depth * 0.72,
                                  segments=32, axis=axis,
                                  location=Vector(loc) - back_off,
                                  mat_name="gloss_black", col=col, parent=parent))
    objs.append(make_hollow_cylinder(f"{prefix}_Ring", r_outer=radius, r_inner=r_in, depth=depth,
                                     segments=32, axis=axis, location=loc,
                                     mat_name="chrome", col=col, parent=parent))

    s = radius
    bm = bmesh.new()
    half_th = depth * 0.48
    off_face = face_sign * depth * 0.28

    def pt_3d(u, v, n_off):
        if axis == "Y":
            ux = -u if face_sign > 0 else u
            return Vector((loc[0] + ux, loc[1] + n_off, loc[2] + v))
        elif axis == "X":
            uy = u if face_sign > 0 else -u
            return Vector((loc[0] + n_off, loc[1] + uy, loc[2] + v))
        else:
            # Крышка двигателя: ось Z, смотрит вверх (+Z), перед машины в +Y
            return Vector((loc[0] + u, loc[1] + v, loc[2] + n_off))

    # Изящная острая Z-молния Opel Blitz (нижний острый клин влево, верхний клин вправо + диагональ)
    segs = [
        [(-1.20 * s, -0.14 * s), ( 0.16 * s, -0.18 * s), ( 0.05 * s, -0.02 * s), (-0.72 * s, -0.05 * s)],
        [( 1.20 * s,  0.14 * s), (-0.16 * s,  0.18 * s), (-0.05 * s,  0.02 * s), ( 0.72 * s,  0.05 * s)],
        [(-0.20 * s, -0.25 * s), ( 0.20 * s,  0.25 * s), ( 0.06 * s,  0.25 * s), (-0.06 * s, -0.25 * s)],
    ]
    for quad2 in segs:
        vf = [bm.verts.new(pt_3d(u, v, off_face + face_sign * half_th)) for (u, v) in quad2]
        vb = [bm.verts.new(pt_3d(u, v, off_face - face_sign * half_th)) for (u, v) in quad2]
        bm.faces.new(vf)
        bm.faces.new(list(reversed(vb)))
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((vf[k], vf[k2], vb[k2], vb[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    objs.append(create_mesh_object(f"{prefix}_Blitz", bm, mat_name="chrome",
                                   col=col, parent=parent, smooth=False, edge_split_deg=None))
    return objs


def _build_radial_fender(name, side, y_front_limit, y_rear_limit, is_front, col, parent=None):
    """
    Строит переднее или заднее крыло Opel Vectra B (1999 Facelift) Caravan с чистой
    радиальной топологией, аккуратной аркой и точным стыком на швы бамперов и фар/фонарей.
    """
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    n_ang = 40
    n_rad = 8
    ang_start = math.radians(-14.0) if is_front else math.radians(10.0)
    ang_end = math.radians(165.0) if is_front else math.radians(194.0)
    z_bumper_seam = 0.526 if is_front else 0.546
    phi_seam_f = math.pi - math.asin((z_bumper_seam - z_ax) / r_arch)
    phi_seam_r = math.asin((z_bumper_seam - z_ax) / r_arch)
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_s = (BS.eval_z_belt(1.78) - z_ax) / _cz_s
        y_belt_seam_f = min(y_front_limit, y_ax + _s_s * _cy_s)
    else:
        _cy_s, _cz_s = -math.cos(phi_seam_r), math.sin(phi_seam_r)
        _s_s = (BS.eval_z_belt(-1.78) - z_ax) / _cz_s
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
                y0 = y_seam_arch_f + t_seg * (1.920 - y_seam_arch_f)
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
                    y_edge = 1.930 + 0.052 * (tz_hl ** 1.15)
            elif in_rear_corner:
                t_seg = (phi_seam_r - phi) / max(1e-4, phi_seam_r - ang_start)
                y0 = y_seam_arch_r + t_seg * ((y_rear_limit + 0.028) - y_seam_arch_r)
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
                        s_door_arc = r_arch + 0.0115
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
                    z_bot_e = max(z_bot_e, 0.163)
                if (not is_front) and cy < 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if (not is_front) and y_edge > y_ax + r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.163)
                z_edge = max(z_bot_e, min(BS.eval_z_belt(y_edge), z_ax + s_max * cz))

                if is_front and y_edge > 1.91:
                    tz_hl = max(0.0, min(1.0, (z_edge - z_bumper_seam) / max(0.05, BS.eval_z_belt(y_front_limit) - z_bumper_seam)))
                    y_hl_cut = 1.930 + 0.052 * (tz_hl ** 1.15)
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

    # Верхняя полка переднего крыла строго по BS.eval_hood_z + плавное сопряжение с крылышком зеркала и фарой!
    if is_front:
        g_shelf = []
        y_s0, y_s1 = S.Y_DOOR_F_FRONT + 0.002, 1.926
        for iy in range(18):
            ty_s = iy / 17.0
            y_p = y_s0 + (y_s1 - y_s0) * ty_s
            x_out = BS.eval_x_belt(y_p)
            x_in = BS.eval_hood_seam_x(y_p) + S.PANEL_GAP
            z_out = BS.eval_z_belt(y_p)
            z_in = BS.eval_hood_z(x_in, y_p)
            z_drop = -0.011 * max(0.0, (ty_s - 0.82) / 0.18) ** 1.6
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

    return obj


def _build_front_bumper(col, parent=None):
    """
    Крашеный обтекаемый передний бампер Opel Vectra B (1999 Facelift, фото 02!):
    - полностью окрашен в белый Casablancaweiß (Z=0.206..0.525) БЕЗ чёрной верхней накладки;
    - фирменная тонкая горизонтальная скульптурная канавка под фарами на Z=0.478 (фото 02!);
    - широкий обтекаемый центральный нижний воздухозаборник с чёрными ламелями +
      овально-прямоугольные ПТФ в боковых нишах (фото 02, 05!);
    - тонкая чёрная нижняя губа-спойлер (Z=0.158..0.208).
    """
    objs = []
    n_s = 64

    def bumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.722 * math.sin(u * math.pi * 0.5))
            y = BS.eval_front_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_front_face_y(0.722, z)
            dz_f = z - S.TIRE_RADIUS
            y_arch_end = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.722 + 0.042 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Гладкая скорлупа переднего бампера 1999 Facelift (Z=0.206..0.525) со скульптурной канавкой!
    z_levels_w = [0.206, 0.228, 0.318, 0.342, 0.410, 0.464, 0.478, 0.492, 0.525]
    grid_w = []
    for iz, z in enumerate(z_levels_w):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            # Ровная глубокая ниша под широкий нижний воздухозаборник и ПТФ Vectra B 1999 (0 клиппинга!)
            if iz in (1, 2) and abs(s) < 0.52:
                p.y -= 0.044
            # Фирменная тонкая горизонтальная канавка-выемка Facelift 1999 на Z=0.478 (фото 02!)
            if iz == 6 and abs(s) < 0.94:
                p.y -= 0.008 * max(0.0, 1.0 - (abs(s) / 0.94) ** 4)
                p.x -= math.copysign(0.005 * max(0.0, (abs(s) - 0.55) / 0.39), p.x) if abs(s) > 0.55 else 0.0
            elif iz in (5, 7):
                p.y += 0.005 * max(0.0, 1.0 - (abs(s) / 0.88) ** 2)
            row.append(p)
        grid_w.append(row)

    row_top_in = []
    for i, p in enumerate(grid_w[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.044 * max(0.0, 1.0 - (abs(s) / 0.85) ** 2) + 0.012
        row_top_in.append(Vector((p.x * (1.0 - 0.025 * (1.0 - abs(s))), p.y - fl, p.z)))
    grid_w.append(row_top_in)
    fb_obj = create_mesh_object("Front_Bumper_White", build_grid_bmesh(grid_w),
                                mat_name="paint_casablanca_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(fb_obj, 1, 1)
    objs.append(fb_obj)

    # 2. Тонкая чёрная нижняя губа-спойлер переднего бампера Vectra B (Z=0.158..0.208, фото 02!)
    z_val = [0.158, 0.172, 0.192, 0.208]
    grid_v = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            if iz == 0:
                p.y -= 0.038
                p.x *= 0.96
            row.append(p)
        grid_v.append(row)
    objs.append(create_mesh_object("Front_Bumper_Lower_Valance", build_grid_bmesh(grid_v),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 3. Широкий чёрный нижний воздухозаборник с 2 горизонтальными ламелями и аккуратными перемычками (фото 02!)
    g_bg = []
    for z in [0.228, 0.318]:
        row = []
        for i in range(28):
            s = -0.50 + 1.00 * i / 27.0
            p = bumper_pt(s, z)
            p.y -= 0.036
            row.append(p)
        g_bg.append(row)
    objs.append(create_mesh_object("Front_Lower_Intake_Backing", build_grid_bmesh(g_bg),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    for il, z_lam in enumerate([0.258, 0.288]):
        g_lam = []
        for dz, dy in [(-0.004, -0.034), (-0.004, -0.016), (0.004, -0.016), (0.004, -0.034)]:
            row = []
            for i in range(20):
                s = -0.32 + 0.64 * i / 19.0
                p = bumper_pt(s, z_lam + dz)
                p.y += dy
                row.append(p)
            g_lam.append(row)
        objs.append(create_mesh_object(f"Front_Lower_Slat_{il+1}", build_grid_bmesh(g_lam, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # Аккуратные белые окрашенные перемычки заподлицо с бампером между воздухозаборником и ПТФ (фото 02!)
    for side, tag in [(-1, "L"), (1, "R")]:
        p_div = bumper_pt(side * 0.345, 0.273)
        objs.append(make_box(f"Front_Bumper_IntakeDivider_{tag}", size=(0.048, 0.034, 0.094),
                             location=p_div + Vector((0.0, -0.028, 0.0)),
                             rotation=(0.0, 0.0, -side * 0.22), bevel=0.012,
                             mat_name="paint_casablanca_white", col=col, parent=parent))

    # 4. Овально-прямоугольные противотуманные фары (ПТФ) Vectra B 1999 Facelift — чисто в нишах без клиппинга!
    for side, tag in [(-1, "L"), (1, "R")]:
        p_fog = bumper_pt(side * 0.425, 0.273)
        yaw_f = -side * 0.28
        objs.append(make_box(f"Front_FogLight_Bezel_{tag}", size=(0.118, 0.036, 0.066),
                             location=p_fog + Vector((0.0, -0.018, 0.0)),
                             rotation=(0.0, 0.0, yaw_f), bevel=0.016,
                             mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_box(f"Front_FogLight_Reflector_{tag}", size=(0.098, 0.018, 0.048),
                             location=p_fog + Vector((0.0, -0.012, 0.0)),
                             rotation=(0.0, 0.0, yaw_f), bevel=0.012,
                             mat_name="mirror_chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_FogLight_Bulb_{tag}", radius=0.010, depth=0.016, segments=14,
                                  axis="Y", location=p_fog + Vector((0.0, -0.006, 0.0)),
                                  rotation=(0.0, 0.0, yaw_f), mat_name="chrome", col=col, parent=parent))
        objs.append(make_box(f"Front_FogLight_Lens_{tag}", size=(0.102, 0.008, 0.052),
                             location=p_fog + Vector((0.0, 0.002, 0.0)),
                             rotation=(0.0, 0.0, yaw_f), bevel=0.012,
                             mat_name="glass_headlight", col=col, parent=parent))

    return objs


def _build_rear_bumper(col, parent=None):
    """
    Полностью окрашенный задний бампер Opel Vectra B Caravan (1999 Facelift, фото 04!):
    - цельная белая скорлупа Casablancaweiß (Z=0.228..0.544) со скульптурной горизонтальной канавкой
      и широкой полкой-ступенькой под 5-ю дверь Caravan;
    - тонкая чёрная нижняя кромка;
    - крупная конформная виниловая надпись 'DriveSim.org' по центру!
    """
    objs = []
    n_s = 64

    def rbumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.725 * math.sin(u * math.pi * 0.5))
            y = BS.eval_rear_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_rear_face_y(0.725, z)
            dz_r = z - S.TIRE_RADIUS
            y_arch_end = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.725 + 0.042 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Гладкая скорлупа заднего бампера 1999 Facelift (Z=0.228..0.544)
    z_levels = [0.228, 0.275, 0.330, 0.390, 0.455, 0.486, 0.506, 0.532, 0.544]
    grid_rb = []
    for iz, z in enumerate(z_levels):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, z)
            # Элегантная полка-ступенька вверху заднего бампера Vectra B Caravan (фото 04!)
            if iz == 7:
                p.y -= 0.010 * max(0.0, 1.0 - (abs(s) / 0.78) ** 2)
            row.append(p)
        grid_rb.append(row)
    shelf = []
    for i, p in enumerate(grid_rb[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.062 * max(0.0, 1.0 - (abs(s) / 0.78) ** 2) + 0.014
        shelf.append(Vector((p.x * (1.0 - 0.03 * (1.0 - abs(s))), p.y + fl, 0.544)))
    grid_rb.append(shelf)
    rb_obj = create_mesh_object("Rear_Bumper_White", build_grid_bmesh(grid_rb),
                                mat_name="paint_casablanca_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(rb_obj, 1, 1)
    objs.append(rb_obj)

    # 2. Тонкая чёрная нижняя кромка заднего бампера (Z=0.194..0.230)
    z_val = [0.194, 0.208, 0.220, 0.230]
    grid_rv = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, z)
            if iz == 0:
                p.y += 0.036 * max(0.0, 1.0 - abs(s))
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
        zz = 0.295 + v * (0.435 - 0.295)
        row = []
        for u in u_rb:
            xx = -0.43 + u * 0.86
            yy = BS.eval_rear_face_y(xx, zz) - 0.0022
            row.append(Vector((xx, yy, zz)))
        g_dec.append(row)
    objs.append(make_conformal_decal("Rear_Bumper_Decal_DriveSim", g_dec, u_rb, v_rb,
                                     "decal_drivesim", col=col, parent=parent, flip_normal=False))

    return objs


def _build_roof_pillars_rails_jambs(col, parent=None):
    """
    Элегантная крыша универсала Opel Vectra B Caravan до Y=-2.012:
    - заводские чёрные продольные рейлинги на 3 опорах (высота ровно 1.490 м, фото 01 и 04!);
    - ОКРАШЕННЫЕ объёмные пороги Facelift 1999 (фото 02 и 04!) + окрашенный сегмент молдинга на переднем крыле;
    - стойки A/B/C/D, крупное 3-е окно багажника (БЕЗ стекла!) с чёрной глянцевой вставкой D-стойки (фото 04!);
    - круглый лючок бензобака на правом заднем крыле (фото 04!);
    - дверные проёмы, уплотнители и проём 5-й двери!
    """
    objs = []

    # 1. Цельная гладкая крыша универсала Opel Vectra B Caravan (от лобового Y=0.250 до 5-й двери Y=-2.012!)
    def make_roof_patch(name, x0, x1, y0, y1, nx=22, ny=26):
        grid = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr_lim, _, _ = BS.eval_greenhouse_rail(y)
            xr_roof = xr_lim - 0.048
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_roof, x0) if abs(x0) > 0.45 else x0
                xb = math.copysign(xr_roof, x1) if abs(x1) > 0.45 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y))))
            grid.append(row)
        o = create_mesh_object(name, build_grid_bmesh(grid, flange_depth=0.012, flange_dir=(0, 0, -1)),
                               mat_name="paint_casablanca_white", col=col, parent=parent,
                               smooth=True, edge_split_deg=50.0)
        add_subsurf(o, 1, 1)
        return o

    objs.append(make_roof_patch("Roof_Main_Panel", -0.56, 0.56, -2.012, 0.250, nx=22, ny=26))

    # 2. ЧЁРНЫЕ ПРОДОЛЬНЫЕ РЕЙЛИНГИ OPEL VECTRA B CARAVAN НА 3 ОПОРАХ (фото 01 и 04, пик Z = 1.490 м!)
    for side, tag in [(-1, "L"), (1, "R")]:
        rail_pts = []
        for k in range(22):
            t = k / 21.0
            yr = 0.04 * (1.0 - t) + (-1.90) * t
            xr, _, _ = BS.eval_greenhouse_rail(yr)
            x_bar = side * (xr - 0.072)
            # Крыша у края ~1.418 м -> +0.012 + 0.045 + R(0.015) = ровно 1.490 м!
            h_lift = 0.048 * (math.sin(min(1.0, t / 0.10) * math.pi * 0.5) *
                              math.sin(min(1.0, (1.0 - t) / 0.10) * math.pi * 0.5))
            z_bar = BS.eval_roof_z(abs(x_bar), yr) + 0.011 + h_lift
            rail_pts.append(Vector((x_bar, yr, z_bar)))
        objs.append(make_tube_along_points(f"Roof_Rail_Bar_{tag}", rail_pts, radius=0.015,
                                           segments=12, samples=38, mat_name="trim_black_matte",
                                           col=col, parent=parent))
        # Три опоры-стойки рейлинга Vectra B Caravan (передняя, центральная, задняя — фото 01 и 04!)
        for yr_f, ftag, lp in [(0.03, "Front", 0.125), (-0.93, "Mid", 0.095), (-1.89, "Rear", 0.125)]:
            xr_f, _, _ = BS.eval_greenhouse_rail(yr_f)
            xf = side * (xr_f - 0.072)
            zf = BS.eval_roof_z(abs(xf), yr_f)
            h_p = 0.032 if ftag != "Mid" else 0.056
            objs.append(make_box(f"Roof_Rail_Foot_{ftag}_{tag}", size=(0.036, lp, h_p),
                                 location=(xf, yr_f, zf + h_p * 0.5 - 0.005), bevel=0.007,
                                 mat_name="trim_black_matte", col=col, parent=parent))

    # 3. Боковые ОКРАШЕННЫЕ пороги Facelift 1999, дуги крыши A..D, стойки B, C, D и 3-е окно Caravan!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Объёмная ОКРАШЕННАЯ в цвет кузова накладка порога Facelift 1999 (Z=0.162..0.255, фото 02 и 04!)
        g_sill = []
        for z, x_off in [
            (0.162, -0.052), (0.170, 0.005), (0.205, 0.008), (0.236, 0.004),
            (0.254, 0.000), (0.255, -0.055), (0.240, -0.112), (0.230, -0.142),
        ]:
            row = []
            for iy in range(26):
                y = -0.960 + (0.990 - (-0.960)) * iy / 25.0
                x = BS.eval_body_side_x(y, min(max(z, 0.166), 0.254), include_wheel_flare=False) + x_off
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        objs.append(create_mesh_object(f"Body_Sill_FaceliftWhite_{tag}", build_grid_bmesh(g_sill),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=44.0))

        # Участок ОКРАШЕННОГО бокового молдинга Facelift 1999 на переднем крыле (фото 02!)
        g_fm = []
        for z_m, prot in [(0.426, -0.003), (0.430, 0.011), (0.462, 0.011), (0.466, -0.003)]:
            row = []
            for iy in range(6):
                y = 0.902 + (0.985 - 0.902) * iy / 5.0
                xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=True) + prot
                row.append(Vector((side * xm, y, z_m)))
            g_fm.append(row)
        objs.append(create_mesh_object(f"Fender_Front_RubStrip_White_{tag}", build_grid_bmesh(g_fm),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        for y_sc, ln, dtag in [(0.38, 0.54, "Front"), (-0.52, 0.40, "Rear")]:
            objs.append(make_box(f"Door_Scuff_Plate_{dtag}_{tag}", size=(0.046, ln, 0.004),
                                 location=(side * 0.708, y_sc, 0.255), bevel=0.001,
                                 mat_name="trim_black_matte", col=col, parent=parent))

        # Непрерывная силовая дуга A-стойки + верхний край крыши от Y=0.900 до Y=-2.012!
        n_arc = 38
        g_frame = []
        sec_offsets = [(-0.002, 0.000), (0.006, -0.017), (-0.022, -0.018), (-0.048, -0.020), (-0.048, -0.004)]
        for so_x, so_z in sec_offsets:
            row = []
            for k in range(n_arc):
                y = 0.900 - (0.900 - (-2.012)) * k / (n_arc - 1)
                xr, zr, _ = BS.eval_greenhouse_rail(y)
                px = side * (xr + so_x)
                pz = max(BS.eval_z_belt(y) - 0.002, zr + so_z)
                row.append(Vector((px, y, pz)))
            g_frame.append(row)
        objs.append(create_mesh_object(f"Body_CantRail_PillarA_{tag}",
                                       build_grid_bmesh(g_frame, closed_u=True),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # Стойка C универсала Vectra B Caravan (отделяет заднюю дверь от панорамного 3-го окна, фото 04!)
        g_cp = []
        for iz in range(10):
            tz = iz / 9.0
            y_fc = -0.988 * (1.0 - tz) + (-1.032) * tz
            y_rc = -1.078 * (1.0 - tz) + (-1.110) * tz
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
        objs.append(create_mesh_object(f"Body_Pillar_C_Caravan_{tag}",
                                       build_grid_bmesh(g_cp, flange_depth=0.036, flange_dir=(-side, 0, 0)),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=48.0))
        # Тонкая чёрная глянцевая окантовка передней кромки C-стойки (как на фото 04!)
        g_cgl = []
        for iz in range(8):
            tz = iz / 7.0
            yc = -1.006 - 0.038 * tz
            _, zrt, _ = BS.eval_greenhouse_rail(yc)
            zz = (BS.eval_z_belt(yc) + 0.008) * (1.0 - tz) + (zrt - 0.022) * tz
            xx = BS.eval_greenhouse_side_x(yc, zz) + 0.001
            g_cgl.append([
                Vector((side * xx, yc + 0.018, zz)),
                Vector((side * xx, yc - 0.018, zz)),
                Vector((side * (xx - 0.006), yc - 0.018, zz)),
                Vector((side * (xx - 0.006), yc + 0.018, zz)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_GlossTrim_{tag}",
                                       build_grid_bmesh(g_cgl, closed_v=True),
                                       mat_name="gloss_black", col=col, parent=parent, smooth=False))

        # ДИНАМИЧНАЯ НАКЛОННАЯ D-СТОЙКА OPEL VECTRA B CARAVAN (фото 01 и 04!)
        # Идёт от задней кромки 3-го окна (-1.865 внизу -> -1.780 вверху) до заднего ребра (-2.075 внизу -> -1.990 вверху)!
        g_dp = []
        for iz in range(14):
            tz = iz / 13.0
            y_fd = -1.865 * (1.0 - tz) + (-1.780) * tz
            y_rd = -2.075 * (1.0 - tz) + (-1.990) * tz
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
                                       build_grid_bmesh(g_dp, flange_depth=0.042, flange_dir=(-side, 0, 0)),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=52.0))

        # Чёрная глянцевая вертикальная накладка на передней кромке D-стойки (характерная черта Vectra B Caravan, фото 04!)
        g_dgl = []
        for iz in range(10):
            tz = iz / 9.0
            y_f1 = -1.865 * (1.0 - tz) + (-1.780) * tz
            y_f2 = y_f1 - 0.068
            _, zrt, _ = BS.eval_greenhouse_rail(y_f1)
            zz = (BS.eval_z_belt(y_f1) + 0.004) * (1.0 - tz) + (zrt - 0.020) * tz
            x1 = BS.eval_greenhouse_side_x(y_f1, zz) + 0.0015
            x2 = BS.eval_greenhouse_side_x(y_f2, zz) + 0.0015
            g_dgl.append([
                Vector((side * x1, y_f1, zz)),
                Vector((side * x2, y_f2, zz)),
                Vector((side * (x2 - 0.006), y_f2, zz)),
                Vector((side * (x1 - 0.006), y_f1, zz)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_D_GlossTrim_{tag}",
                                       build_grid_bmesh(g_dgl, closed_v=True),
                                       mat_name="gloss_black", col=col, parent=parent, smooth=False))

        # Задняя торцевая панель D-стойки (гладко спускается от крыши Z=1.375 прямо до верха фонаря Z=0.928 — фото 04!)
        g_drear = []
        for iz in range(14):
            tz = iz / 13.0
            z = 0.926 + tz * (1.376 - 0.926)
            x_in = BS.eval_tailgate_width_x(z) + 0.003
            y_s = -2.075 + tz * 0.085
            x_out = BS.eval_greenhouse_side_x(y_s, z)
            row = []
            for iu in range(6):
                u = iu / 5.0
                xm = x_in * (1.0 - u) + x_out * u
                ym = BS.eval_rear_face_y(xm, z) * (1.0 - u * 0.25) + y_s * (u * 0.25)
                row.append(Vector((side * xm, ym, z)))
            g_drear.append(row)
        if side < 0:
            g_drear = [list(reversed(r)) for r in g_drear]
        objs.append(create_mesh_object(f"Body_Pillar_D_RearFace_{tag}",
                                       build_grid_bmesh(g_drear, flange_depth=0.024, flange_dir=(0, 1, 0)),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=48.0))

        # Чёрный резиновый периметральный уплотнитель крупного 3-го окна багажника Caravan (БЕЗ СТЕКЛА!)
        q_pts = []
        for k in range(8):
            t = k / 7.0
            yy = -1.084 * (1.0 - t) + (-1.858) * t
            zz = BS.eval_z_belt(yy) + 0.008
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 7):
            t = k / 6.0
            yy = -1.858 * (1.0 - t) + (-1.780) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = (BS.eval_z_belt(yy) + 0.008) * (1.0 - t) + (zrt - 0.022) * t
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 8):
            t = k / 7.0
            yy = -1.780 * (1.0 - t) + (-1.110) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = zrt - 0.022
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 6):
            t = k / 5.0
            yy = -1.110 * (1.0 - t) + (-1.084) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = (zrt - 0.022) * (1.0 - t) + (BS.eval_z_belt(yy) + 0.008) * t
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        objs.append(make_tube_along_points(f"QuarterWindow_Opening_Seal_{tag}", q_pts,
                                           radius=0.0075, segments=8, samples=len(q_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Нижние силовые стойки дверных проёмов A, B, C + ответные скобы замков + уплотнители проёмов
        objs.append(make_box(f"Body_Pillar_A_Lower_Jamb_{tag}", size=(0.088, 0.092, 0.610),
                             location=(side * 0.742, S.Y_DOOR_F_FRONT + 0.015, 0.562), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Body_Pillar_B_Lower_{tag}", size=(0.086, 0.132, 0.640),
                             location=(side * 0.742, S.Y_B_PILLAR, 0.575), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        g_bp = []
        for iz in range(8):
            t = iz / 7.0
            z = 0.888 + t * (1.384 - 0.888)
            x_out = BS.eval_greenhouse_side_x(S.Y_B_PILLAR, z) - 0.012
            g_bp.append([
                Vector((side * x_out, S.Y_B_PILLAR + 0.048, z)),
                Vector((side * x_out, S.Y_B_PILLAR - 0.048, z)),
                Vector((side * (x_out - 0.060), S.Y_B_PILLAR - 0.044, z)),
                Vector((side * (x_out - 0.060), S.Y_B_PILLAR + 0.044, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_B_Upper_{tag}", build_grid_bmesh(g_bp, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent, smooth=False))

        g_cj = []
        for k in range(12):
            ang = math.radians(5 + 88 * k / 11.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = max(0.252, min(0.920, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
            x_o = BS.eval_body_side_x(y_j, z_j) - 0.014
            g_cj.append([
                Vector((side * x_o, y_j, z_j)),
                Vector((side * (x_o - 0.078), y_j, z_j)),
                Vector((side * (x_o - 0.078), y_j - 0.052, z_j)),
                Vector((side * x_o, y_j - 0.052, z_j)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_Lower_Jamb_{tag}",
                                       build_grid_bmesh(g_cj, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Уплотнители дверных проёмов (аккуратно утоплены — 0 пересечений!)
        f_seal = [
            (side * 0.728, 0.85, 0.270), (side * 0.728, 0.85, 0.855),
            (side * 0.644, 0.54, 1.132), (side * 0.568, 0.24, 1.362),
            (side * 0.560, -0.05, 1.384), (side * 0.728, -0.05, 0.865),
            (side * 0.728, -0.05, 0.270), (side * 0.724, 0.40, 0.264),
        ]
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_seal,
                                           radius=0.0065, segments=8, samples=40, closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))
        r_seal = [
            (side * 0.728, -0.11, 0.270), (side * 0.728, -0.11, 0.870),
            (side * 0.560, -0.11, 1.384), (side * 0.556, -0.96, 1.378),
            (side * 0.728, -0.96, 0.882), (side * 0.728, -0.93, 0.480),
            (side * 0.724, -0.91, 0.270), (side * 0.724, -0.45, 0.264),
        ]
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Rear_{tag}", r_seal,
                                           radius=0.0065, segments=8, samples=40, closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        for (ys, zs, dtag) in [(S.Y_B_PILLAR + 0.052, 0.650, "Front"), (-0.970, 0.680, "Rear")]:
            objs.append(make_box(f"Door_Striker_Plate_{dtag}_{tag}", size=(0.008, 0.044, 0.064),
                                 location=(side * 0.776, ys, zs), bevel=0.002,
                                 mat_name="machined_steel", col=col, parent=parent))
            objs.append(make_box(f"Door_Striker_Loop_{dtag}_{tag}", size=(0.020, 0.010, 0.024),
                                 location=(side * 0.788, ys, zs), bevel=0.003,
                                 mat_name="chrome", col=col, parent=parent))

    # 4. Задний проём 5-й двери универсала Caravan (уплотнитель, низкий порог и скоба замка)
    tg_seal = []
    for k in range(9):
        x = -0.505 + 1.010 * k / 8.0
        tg_seal.append(Vector((x, -2.012, BS.eval_roof_z(x, -2.012) - 0.016)))
    for k in range(1, 9):
        t = k / 8.0
        z = 1.380 * (1.0 - t) + 0.556 * t
        x = BS.eval_tailgate_width_x(z) - 0.012
        y = BS.eval_rear_face_y(x, z) + 0.026
        tg_seal.append(Vector((x, y, z)))
    for k in range(1, 9):
        x = 0.546 - 1.092 * k / 8.0
        tg_seal.append(Vector((x, BS.eval_rear_face_y(x, 0.556) + 0.026, 0.556)))
    for k in range(1, 8):
        t = k / 8.0
        z = 0.556 * (1.0 - t) + 1.380 * t
        x = -(BS.eval_tailgate_width_x(z) - 0.012)
        y = BS.eval_rear_face_y(x, z) + 0.026
        tg_seal.append(Vector((x, y, z)))
    objs.append(make_tube_along_points("Tailgate_Opening_Seal", tg_seal, radius=0.007, segments=8,
                                       samples=len(tg_seal), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    objs.append(make_box("Trunk_Rear_Valance_Panel", size=(1.08, 0.048, 0.24),
                         location=(0.0, -2.142, 0.415), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Trunk_Sill_Trim_Black", size=(1.04, 0.072, 0.020),
                         location=(0.0, -2.094, 0.548), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Trunk_Lock_Striker", size=(0.042, 0.018, 0.026),
                         location=(0.0, -2.118, 0.566), bevel=0.003,
                         mat_name="machined_steel", col=col, parent=parent))

    # 5. Фирменный КРУГЛЫЙ лючок бензобака Opel Vectra B на правом заднем крыле (фото 04!)
    y_fuel, z_fuel = -1.585, 0.768
    x_fuel = BS.eval_body_side_x(y_fuel, z_fuel, include_wheel_flare=False) + 0.0025
    objs.append(make_cylinder("Fuel_Filler_Flap_Round_R", radius=0.074, depth=0.008, segments=28,
                              axis="X", location=(x_fuel, y_fuel, z_fuel), bevel=0.002,
                              mat_name="paint_casablanca_white", col=col, parent=parent))
    objs.append(make_hollow_cylinder("Fuel_Filler_SeamRing_R", r_outer=0.077, r_inner=0.073, depth=0.007,
                                     segments=28, axis="X", location=(x_fuel - 0.001, y_fuel, z_fuel),
                                     mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Pocket_R", radius=0.062, depth=0.064, segments=22,
                              axis="X", location=(x_fuel - 0.034, y_fuel, z_fuel),
                              mat_name="trim_black_matte", col=col, parent=parent))

    return objs


def _build_vectra_wing_mirror(d_name, side, pv, col, piv_emp):
    """
    ЛЕГЕНДАРНОЕ АЭРОДИНАМИЧЕСКОЕ ЗЕРКАЛО OPEL VECTRA B НА ВЫТЯНУТОЙ НОЖКЕ-«КРЫЛЫШКЕ» (фото 02, 05, 06!):
    - Начинается острым горизонтальным белым клином прямо у стыка капота и передней двери
      (Y = Y_DOOR_F_FRONT - 0.003 = 0.892, X = 0.755..0.795, Z = 0.872), визуально продолжая
      V-образную выштамповку капота Vectra B!
    - Плавно вытягивается вбок и назад, переходя в цельную обтекаемую белую каплю-корпус зеркала!
    - Опирается на чёрный треугольник-основание у рамки двери + зеркальное полотно сзади!
    """
    objs = []
    y_start = S.Y_DOOR_F_FRONT - 0.003   # +0.892 — точно на стыке с выштамповкой капота!
    z_base = BS.eval_z_belt(y_start) + 0.009  # 0.874
    x_door = BS.eval_x_belt(y_start)          # 0.808

    # 1. Чёрный треугольник-основание на переднем углу оконной рамки двери (надёжный контакт с дверью!)
    objs.append(make_box(f"{d_name}_Mirror_SailTriangle", size=(0.024, 0.140, 0.078),
                         location=Vector((side * (x_door - 0.006), y_start - 0.072, z_base + 0.028)) - pv,
                         bevel=0.008, mat_name="trim_black_matte", col=col, parent=piv_emp))
    # Скрытый несущий силовой кронштейн внутри ножки-крылышка
    objs.append(make_box(f"{d_name}_Mirror_SupportCore", size=(0.125, 0.080, 0.032),
                         location=Vector((side * (x_door + 0.048), y_start - 0.095, z_base + 0.018)) - pv,
                         bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))

    # 2. МОНОЛИТНАЯ СКУЛЬПТУРНАЯ БЕЛАЯ НОЖКА-«КРЫЛЫШКО» + КОРПУС ЗЕРКАЛА VECTRA B (фото 02, 05, 06!)
    # Проводим 12 плавных эллиптических сечений от острого переднего носика на линии капота (y=0.892)
    # наружу в обтекаемую каплю зеркала (до x_door + 0.175, y=0.690)!
    # Каждое сечение: (y_world, x_center_mag, z_center, rx_width, rz_height, sq_exp)
    wing_secs = [
        (y_start + 0.002, x_door - 0.022, z_base + 0.003, 0.022, 0.011, 0.85),  # стык прямо с выштамповкой капота!
        (y_start - 0.014, x_door + 0.006, z_base + 0.008, 0.046, 0.019, 0.82),  # начало вытянутого «крылышка»
        (y_start - 0.036, x_door + 0.034, z_base + 0.014, 0.064, 0.026, 0.80),  # расширение ножки-крыла
        (y_start - 0.062, x_door + 0.064, z_base + 0.020, 0.078, 0.034, 0.78),  # переход в корпус зеркала
        (y_start - 0.090, x_door + 0.092, z_base + 0.026, 0.088, 0.044, 0.78),  # передняя обтекаемая часть
        (y_start - 0.120, x_door + 0.106, z_base + 0.030, 0.092, 0.049, 0.76),  # максимальный обхват
        (y_start - 0.150, x_door + 0.112, z_base + 0.031, 0.090, 0.050, 0.75),  # задняя кромка корпуса
        (y_start - 0.172, x_door + 0.113, z_base + 0.030, 0.086, 0.048, 0.74),  # тонкий кант вокруг зеркала
        (y_start - 0.174, x_door + 0.113, z_base + 0.030, 0.078, 0.043, 0.74),  # загиб внутрь полости
        (y_start - 0.158, x_door + 0.112, z_base + 0.030, 0.072, 0.039, 0.74),  # дно полости
        (y_start - 0.156, x_door + 0.112, z_base + 0.030, 0.006, 0.004, 0.80),  # чистое закрытие дна
    ]
    n_ring = 28
    g_wing = []
    # Замыкаем острый передний носик
    p0 = wing_secs[0]
    g_wing.append([Vector((side * p0[1], p0[0] + 0.003, p0[2])) - pv for _ in range(n_ring)])
    for (yw, xc, zc, rx, rz, exp_s) in wing_secs:
        row = []
        for k in range(n_ring):
            a = 2.0 * math.pi * k / n_ring
            ca, sa = math.cos(a), math.sin(a)
            dx = math.copysign(abs(ca) ** exp_s, ca) * rx
            dz = math.copysign(abs(sa) ** exp_s, sa) * rz
            # Лёгкое заострение внешнего края зеркала (аэродинамическая капля Vectra B!)
            t_out = max(0.0, (dx + rx) / max(2.0 * rx, 0.01))
            dz *= (1.0 - 0.22 * (t_out ** 1.5))
            row.append(Vector((side * (xc + dx), yw, zc + dz)) - pv)
        if side < 0:
            row = list(reversed(row))
        g_wing.append(row)

    wing_o = create_mesh_object(f"{d_name}_Mirror_WingHousing", build_grid_bmesh(g_wing, closed_v=True),
                                mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=None)
    add_subsurf(wing_o, 1, 2)
    objs.append(wing_o)

    # 3. Внутренняя чёрная оправа + зеркальное полотно сзади корпуса (Y = y_start - 0.165)
    mir_c = Vector((side * (x_door + 0.113), y_start - 0.164, z_base + 0.030)) - pv

    def _make_mirror_plate(pname, rx_p, rz_p, dy_f, dy_b, mat_nm):
        gp = []
        for yy, sc in [(dy_f, 0.05), (dy_f, 1.0), (dy_b, 1.0), (dy_b, 0.05)]:
            row = []
            for k in range(n_ring):
                a = 2.0 * math.pi * k / n_ring
                ca, sa = math.cos(a), math.sin(a)
                dx = math.copysign(abs(ca) ** 0.74, ca) * rx_p * sc
                dz = math.copysign(abs(sa) ** 0.74, sa) * rz_p * sc
                t_out = max(0.0, (dx + rx_p) / max(2.0 * rx_p, 0.01))
                dz *= (1.0 - 0.22 * (t_out ** 1.5))
                row.append(Vector((side * dx, yy, dz)))
            if side < 0:
                row = list(reversed(row))
            gp.append(row)
        return create_mesh_object(pname, build_grid_bmesh(gp, closed_v=True), mat_name=mat_nm,
                                  col=col, parent=piv_emp, smooth=True, edge_split_deg=40.0,
                                  location=mir_c)

    objs.append(_make_mirror_plate(f"{d_name}_Mirror_FrameInner", 0.074, 0.040, 0.004, -0.002, "trim_black_matte"))
    objs.append(_make_mirror_plate(f"{d_name}_Mirror_Glass",      0.070, 0.037, -0.002, -0.005, "mirror_chrome"))
    return objs


def _build_side_door(side, is_front, col, root_parent):
    """
    Строит одну из 4 дверей Opel Vectra B (1999 Facelift) Caravan (FL, FR, RL, RR):
    - Class-A наружная филёнка Casablancaweiß (474);
    - Внутренний силовой щит Door_Inner_MetalFrame строго на -side * 0.068 с flange_depth=0.012 (0 mm BVH!);
    - Монолитная П-образная оконная рама с точными нормалями ny_in, nz_in = (-tz_t / ln, ty_t / ln);
    - ОКРАШЕННЫЙ боковой молдинг Facelift 1999 (фото 02, 04!);
    - ОКРАШЕННЫЕ утопленные ручки дверей Facelift 1999 (фото 04!);
    - Легендарные обтекаемые зеркала Vectra B на вытянутой ножке-«крылышке» + деколь DriveSim.org!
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

    # 1. Наружная филёнка двери (Z=0.258..z_belt) + внутренний каркас на -side * 0.068!
    ny, nz = 20, 14
    grid_outer, grid_inner = [], []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row_o, row_i = [], []
        for iy in range(ny):
            ty = iy / (ny - 1)
            z_b_est = 0.258 + tz * (0.918 - 0.258)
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
            z = 0.258 * (1.0 - tz) + z_belt * tz
            x_o = BS.eval_body_side_x(y, z, include_wheel_flare=True)
            row_o.append(Vector((side * x_o, y, z)) - pv)
            row_i.append(Vector((side * (x_o - 0.068), y, z)) - pv)
        grid_outer.append(row_o)
        grid_inner.append(row_i)

    outer_obj = create_mesh_object(f"{d_name}_Outer_Skin",
                                   build_grid_bmesh(grid_outer, flange_depth=0.024, flange_dir=(-side, 0, 0)),
                                   mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=50.0)
    add_subsurf(outer_obj, 1, 1)
    objs.append(outer_obj)

    # 2. Внутренний стальной каркас двери + силовой щит Door_Inner_MetalFrame на -side*0.068 с flange_depth=0.012!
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
    for iz in range(nz - 1):
        for iy in range(ny - 1):
            if iz < 2 or iz >= nz - 3 or iy < 2 or iy >= ny - 3:
                bm_in.faces.new((in_verts[iz][iy], in_verts[iz + 1][iy], in_verts[iz + 1][iy + 1], in_verts[iz][iy + 1]))
    objs.append(create_mesh_object(f"{d_name}_Inner_Shell", bm_in, mat_name="paint_white_inner",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=42.0))

    # Силовой щит двери Door_Inner_MetalFrame строго на -side * 0.068 с flange_depth=0.012 (0 mm BVH!)
    g_car = [[Vector((grid_inner[iz][iy].x, grid_inner[iz][iy].y, grid_inner[iz][iy].z))
              for iy in range(2, ny - 2)] for iz in range(2, nz - 2)]
    objs.append(create_mesh_object(f"{d_name}_Inner_MetalFrame",
                                   build_grid_bmesh(g_car, flange_depth=0.012, flange_dir=(side, 0, 0)),
                                   mat_name="cast_aluminum", col=col, parent=piv_emp, smooth=True))

    y_mid_f = y_f - 0.010
    y_mid_r = (y_r + 0.010) if is_front else -0.940
    x_beam = side * (BS.eval_body_side_x(0.5 * (y_mid_f + y_mid_r), 0.50) - 0.042)
    objs.append(make_tube_along_points(
        f"{d_name}_Side_Impact_Beam",
        [Vector((x_beam, y_mid_f, 0.51)) - pv, Vector((x_beam, y_mid_r, 0.47)) - pv],
        radius=0.016, segments=12, samples=8, mat_name="forged_steel", col=col, parent=piv_emp
    ))

    # 3. МОНОЛИТНАЯ П-ОБРАЗНАЯ ОКОННАЯ РАМА ДВЕРИ С ТОЧНЫМИ НОРМАЛЯМИ ny_in, nz_in = (-tz_t / ln, ty_t / ln)!
    def _eval_frame_z_out(yy):
        _, zr, _ = BS.eval_greenhouse_rail(yy)
        return zr - 0.018

    outer_yz, inner_yz, is_gloss_seg = [], [], []
    if is_front:
        y_a0 = y_f - 0.005
        y_b0 = y_r + 0.003
        z_b_bot = BS.eval_z_belt(y_b0) + 0.006
        z_b_top = _eval_frame_z_out(y_b0)
        n_top = 22
        raw_out = []
        for k in range(n_top):
            t = k / (n_top - 1)
            yy = y_a0 * (1.0 - t) + y_b0 * t
            zz = _eval_frame_z_out(yy)
            if k == 0:
                zz = max(zz, BS.eval_z_belt(yy) + 0.006)
            raw_out.append((yy, zz))
        for k in range(n_top):
            yo, zo = raw_out[k]
            yp, zp = raw_out[max(0, k - 1)]
            yn, zn = raw_out[min(n_top - 1, k + 1)]
            ty_t, tz_t = yn - yp, zn - zp
            ln = max(1e-5, math.hypot(ty_t, tz_t))
            ny_in, nz_in = (-tz_t / ln, ty_t / ln)
            w_fr = 0.030 if k < 8 else 0.025
            yi = max(yo + ny_in * w_fr, y_b0 + 0.042)
            zi = max(zo + nz_in * w_fr, BS.eval_z_belt(yi) + 0.014)
            if k == n_top - 1:
                yi, zi = y_b0 + 0.042, z_b_top - 0.025
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_gloss_seg.append(False)
        for k in range(1, 11):
            t = k / 10.0
            outer_yz.append((y_b0, (z_b_top - 0.004) * (1.0 - t) + z_b_bot * t))
            inner_yz.append((y_b0 + 0.042, (z_b_top - 0.025) * (1.0 - t) + (z_b_bot + 0.006) * t))
            is_gloss_seg.append(True)
    else:
        y_b0 = y_f - 0.003
        y_c0 = y_r + 0.003
        z_b_bot, z_b_top = BS.eval_z_belt(y_b0) + 0.006, _eval_frame_z_out(y_b0)
        z_c_bot, z_c_top = BS.eval_z_belt(y_c0) + 0.006, _eval_frame_z_out(y_c0)
        for k in range(10):
            t = k / 10.0
            outer_yz.append((y_b0, z_b_bot * (1.0 - t) + (z_b_top - 0.004) * t))
            inner_yz.append((y_b0 - 0.040, (z_b_bot + 0.006) * (1.0 - t) + (z_b_top - 0.025) * t))
            is_gloss_seg.append(True)
        n_roof = 16
        raw_out = [(y_b0 * (1.0 - k / (n_roof - 1)) + (y_c0 - 0.036) * (k / (n_roof - 1)),
                    _eval_frame_z_out(y_b0 * (1.0 - k / (n_roof - 1)) + (y_c0 - 0.036) * (k / (n_roof - 1))))
                   for k in range(n_roof)]
        for k in range(n_roof):
            yo, zo = raw_out[k]
            yp, zp = raw_out[max(0, k - 1)]
            yn, zn = raw_out[min(n_roof - 1, k + 1)]
            ty_t, tz_t = yn - yp, zn - zp
            ln = max(1e-5, math.hypot(ty_t, tz_t))
            ny_in, nz_in = (-tz_t / ln, ty_t / ln)
            yi = max(y_c0 - 0.002, min(y_b0 - 0.040, yo + ny_in * 0.025))
            zi = zo + nz_in * 0.025
            if k == 0:
                yi, zi = y_b0 - 0.040, z_b_top - 0.025
            elif k == n_roof - 1:
                yi, zi = y_c0 - 0.002, z_c_top - 0.025
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_gloss_seg.append(False)
        for k in range(1, 11):
            t = k / 10.0
            yo = (y_c0 - 0.036) * (1.0 - t) + y_c0 * t
            outer_yz.append((yo, (z_c_top - 0.004) * (1.0 - t) + z_c_bot * t))
            inner_yz.append((yo + 0.036, (z_c_top - 0.025) * (1.0 - t) + (z_c_bot + 0.006) * t))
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
            Vector((side * (xi - 0.023),         yi, zi)) - pv,
            Vector((side * (xo - 0.025),         yo, zo)) - pv,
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

    # Внутренний чёрный резиновый уплотнитель оконного проёма (БЕЗ стекла!)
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

    y_sf, y_sr = y_f - 0.004, (y_r + 0.003) if is_front else (y_r + 0.002)
    g_bsl = []
    for k in range(16):
        t = k / 15.0
        yy = y_sf * (1.0 - t) + y_sr * t
        zb, xb = BS.eval_z_belt(yy), BS.eval_x_belt(yy)
        g_bsl.append([
            Vector((side * (xb + 0.002), yy, zb + 0.001)) - pv,
            Vector((side * (xb + 0.002), yy, zb + 0.014)) - pv,
            Vector((side * (xb - 0.024), yy, zb + 0.014)) - pv,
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
            zz = 0.505 + v * (0.688 - 0.505)
            row = []
            for u in u_fd:
                yy = (0.80 - u * 0.72) if side < 0 else (0.08 + u * 0.72)
                xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0022
                row.append(Vector((side * xx, yy, zz)) - pv)
            g_dec.append(row)
        objs.append(make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec, u_fd, v_fd,
                                         "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 5. ОКРАШЕННЫЙ БОКОВОЙ МОЛДИНГ FACELIFT 1999 (фото 02 и 04!)
    y_ms = y_f - 0.008
    y_me = (y_r + 0.008) if is_front else -0.945
    g_dm = []
    for z_m, prot in [(0.426, -0.003), (0.430, 0.012), (0.462, 0.012), (0.466, -0.003)]:
        row = []
        for iy in range(14):
            y = y_ms + (y_me - y_ms) * iy / 13.0
            xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
            row.append(Vector((side * xm, y, z_m)) - pv)
        g_dm.append(row)
    objs.append(create_mesh_object(f"{d_name}_RubStrip_FaceliftWhite", build_grid_bmesh(g_dm),
                                   mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    # 6. ОКРАШЕННЫЕ УТОПЛЕННЫЕ РУЧКИ ДВЕРЕЙ VECTRA B FACELIFT 1999 (фото 04!)
    y_h = 0.055 if is_front else -0.795
    z_h = 0.752 if is_front else 0.768
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    objs.append(make_box(f"{d_name}_Handle_Bezel", size=(0.012, 0.126, 0.068),
                         location=Vector((side * (x_h + 0.001), y_h, z_h)) - pv,
                         bevel=0.016, bevel_segs=3, mat_name="paint_casablanca_white", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Handle_RecessShadow", size=(0.008, 0.102, 0.022),
                         location=Vector((side * (x_h + 0.003), y_h, z_h - 0.014)) - pv,
                         bevel=0.006, bevel_segs=2, mat_name="trim_black_matte", col=col, parent=piv_emp))
    flap = make_box(f"{d_name}_Exterior_Handle", size=(0.018, 0.106, 0.032),
                    location=Vector((side * (x_h + 0.008), y_h, z_h + 0.008)) - pv,
                    bevel=0.009, bevel_segs=3, mat_name="paint_casablanca_white", col=col, parent=piv_emp)
    add_subsurf(flap, 1, 1)
    objs.append(flap)
    if is_front and side < 0:
        objs.append(make_cylinder(f"{d_name}_Key_Cylinder", radius=0.0052, depth=0.005, segments=16,
                                  axis="X", location=Vector((side * (x_h + 0.009), y_h - 0.048, z_h - 0.010)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))

    # 7. ЛЕГЕНДАРНЫЕ АЭРОДИНАМИЧЕСКИЕ ЗЕРКАЛА VECTRA B НА ВЫТЯНУТОЙ НОЖКЕ-«КРЫЛЫШКЕ» (фото 02, 05, 06!)
    if is_front:
        objs.extend(_build_vectra_wing_mirror(d_name, side, pv, col, piv_emp))

    # 8. Кованые петли, гофра проводки, ограничитель и замок двери
    for hz in [0.398, 0.695]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.046, 0.040, 0.052),
                             location=Vector((side * 0.768, y_f - 0.004, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.006, depth=0.058,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.776, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.014, depth=0.072, segments=14,
                              axis="Y", location=Vector((side * 0.750, y_f + 0.015, 0.600)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Check_Strap", size=(0.034, 0.095, 0.022),
                         location=Vector((side * 0.762, y_f + 0.012, 0.535)) - pv, bevel=0.003,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    y_latch = (y_r + 0.012) if is_front else -0.960
    z_latch = 0.650 if is_front else 0.680
    x_latch = BS.eval_body_side_x(y_latch, z_latch, include_wheel_flare=False) - 0.034
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.026, 0.018, 0.080),
                         location=Vector((side * x_latch, y_latch, z_latch)) - pv, bevel=0.003,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_hood(col, root_parent):
    """
    КУЛЬТОВЫЙ КАПОТ OPEL VECTRA B (1999 Facelift, фото 02, 05, 06!):
    - высокая плотность сетки (44x26) идеально передаёт две выразительные V-образные выштамповки,
      идущие от краёв хромированной решётки к основаниям стоек A и перетекающие прямо в боковые зеркала!
    - крупная конформная деколь DriveSim.org на капоте;
    - внутренний каркас жёсткости, шумоизоляция, форсунки омывателя и два газовых упора!
    """
    pv = Vector(S.PIVOT_HOOD)
    piv_emp = make_empty("Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=root_parent, size=0.03)
    objs = []

    nx, ny = 44, 26
    y_start = S.Y_COWL + 0.012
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
                                  mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                  smooth=True, edge_split_deg=52.0)
    add_subsurf(hood_obj, 1, 1)
    objs.append(hood_obj)

    # Крупная конформная виниловая надпись "DriveSim.org" на капоте Opel Vectra B!
    nu_hd, nv_hd = 22, 8
    u_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec = []
    for v in v_hd:
        yy = 2.060 - v * (2.060 - 1.825)
        row = []
        for u in u_hd:
            xx = 0.34 - u * 0.68
            zz = BS.eval_hood_z(xx, yy) + 0.0028
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec.append(row)
    objs.append(make_conformal_decal("Hood_Decal_DriveSim", g_dec, u_hd, v_hd,
                                     "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # Внутренний каркас жёсткости + шумоизоляция капота
    grid_hi = []
    for iy in range(14):
        ty = iy / 13.0
        y = (y_start + 0.03) + (2.08 - y_start) * ty
        x_lim = BS.eval_hood_seam_x(y) - 0.044
        row = []
        for ix in range(16):
            u = -1.0 + 2.0 * ix / 15.0
            x = u * x_lim
            z = BS.eval_hood_z(x, y) - 0.022
            if not ((iy in (0, 1, 6, 7, 12, 13)) or (ix in (0, 1, 7, 8, 14, 15))):
                z += 0.011
            row.append(Vector((x, y, z)) - pv)
        grid_hi.append(row)
    objs.append(create_mesh_object("Hood_Inner_Reinforcement", build_grid_bmesh(grid_hi),
                                   mat_name="paint_white_inner", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))

    g_ins = []
    for iy in range(8):
        y = 1.06 + (1.96 - 1.06) * iy / 7.0
        row = [Vector((-0.48 + 0.96 * ix / 9.0, y, BS.eval_hood_z(-0.48 + 0.96 * ix / 9.0, y) - 0.025)) - pv
               for ix in range(10)]
        g_ins.append(row)
    ins_o = create_mesh_object("Hood_Insulation_Pad", build_grid_bmesh(g_ins),
                               mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True)
    add_solidify(ins_o, thickness=0.008, offset=-1.0)
    objs.append(ins_o)

    # Замок капота, петли, форсунки омывателя (фото 02!) и два газовых упора Vectra B!
    objs.append(make_box("Hood_Striker_Plate", size=(0.100, 0.040, 0.010),
                         location=Vector((0.0, 2.085, 0.652)) - pv, bevel=0.002,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_Striker_Hook", radius=0.0055, depth=0.036, segments=12,
                              axis="Z", location=Vector((0.0, 2.085, 0.632)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.018, 0.130, 0.028),
                             location=Vector((side * 0.625, 0.985, 0.832)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.020, 0.026, 0.010),
                             location=Vector((side * 0.28, 1.035, BS.eval_hood_z(0.28, 1.035) + 0.002)) - pv, bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
        # Два газовых упора капота Opel Vectra B (D-класс!)
        objs.append(make_cylinder(f"Hood_GasStrut_Body_{tag}", radius=0.009, depth=0.23, segments=14,
                                  axis="Y", location=Vector((side * 0.618, 1.31, 0.780)) - pv,
                                  rotation=(-0.15, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Hood_GasStrut_Rod_{tag}", radius=0.0042, depth=0.19, segments=12,
                                  axis="Y", location=Vector((side * 0.618, 1.46, 0.780 - 0.15 * math.sin(0.15))) - pv,
                                  rotation=(-0.15, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))
        objs.append(make_box(f"Hood_GasStrut_Bracket_{tag}", size=(0.024, 0.036, 0.044),
                             location=Vector((side * 0.618, 1.20, 0.812)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_trunk_caravan(col, root_parent):
    """
    ЭЛЕГАНТНАЯ 5-Я ДВЕРЬ УНИВЕРСАЛА OPEL VECTRA B CARAVAN (1999 Facelift, фото 01 и 04!):
    - пивот Trunk_Pivot наверху у крыши (Y=-2.001, Z=1.408), управляется драйвером open_trunk;
    - плавный встроенный верхний спойлер 5-й двери с 3-м стоп-сигналом;
    - открытый проём заднего окна БЕЗ стекла с уплотнителем + задний дворник с характерной
      полукруглой чёрной крышкой мотора (фото 01, 04!);
    - 3D-эмблема Opel Blitz по центру под задним окном;
    - окрашенная в цвет кузова планка-ручка открывания багажника с личинкой замка над нишей номера (фото 04!);
    - 3D-шильдики VECTRA (слева) и 2.0 DTI 16V (справа);
    - немецкий номер GG VB 199 в 4-сторонней рамке DriveSim.org!
    """
    pv = Vector(S.PIVOT_TRUNK)
    piv_emp = make_empty("Trunk_Pivot", location=S.PIVOT_TRUNK, col=col, parent=root_parent, size=0.03)
    objs = []

    # 1. Нижняя металлическая панель 5-й двери (Z=0.550..0.934) с нишей номера и нижней канавкой (фото 04!)
    nx, nz_l = 28, 14
    grid_low = []
    for iz in range(nz_l):
        tz = iz / (nz_l - 1)
        z = 0.550 + tz * (0.934 - 0.550)
        x_lim = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            y = BS.eval_rear_face_y(x, z)
            # Глубокая трапециевидная ниша госномера Vectra B Caravan (Z=0.610..0.770, фото 04!)
            if 0.610 < z < 0.772:
                t_rec = (z - 0.610) / (0.772 - 0.610)
                x_rec = 0.295 + 0.038 * t_rec
                if abs(x) < x_rec:
                    ef = min(1.0, (x_rec - abs(x)) / 0.022)
                    vf = min(1.0, min(z - 0.610, 0.772 - z) / 0.016)
                    y += 0.030 * ef * vf
            # Характерная нижняя тонкая выемка-канавка 5-й двери Facelift 1999 (Z ~ 0.578, фото 04!)
            if abs(z - 0.578) < 0.012:
                y += 0.005 * math.cos((z - 0.578) / 0.012 * math.pi * 0.5)
            row.append(Vector((x, y, z)) - pv)
        grid_low.append(row)
    tg_low = create_mesh_object("Trunk_Lower_OuterSkin",
                                build_grid_bmesh(grid_low, flange_depth=0.036, flange_dir=(0, 1, 0)),
                                mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=None)
    add_subsurf(tg_low, 1, 2)
    objs.append(tg_low)

    # Внутренняя обшивка 5-й двери + замок
    g_ti = [[p + Vector((0.0, 0.044, 0.0)) for p in row[2:-2:2]] for row in grid_low[1:-1:2]]
    objs.append(create_mesh_object("Trunk_Inner_TrimPanel", build_grid_bmesh(g_ti),
                                   mat_name="interior_grey_plastic", col=col, parent=piv_emp, smooth=True))
    objs.append(make_box("Trunk_Latch_Mechanism", size=(0.076, 0.040, 0.044),
                         location=Vector((0.0, -2.182, 0.578)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    # 2. Верхняя П-образная рама 5-й двери вокруг открытого проёма заднего окна (БЕЗ СТЕКЛА!)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_ts = []
        for iz in range(10):
            tz = iz / 9.0
            z = 0.930 + tz * (1.398 - 0.930)
            x_out = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
            x_in = x_out - 0.068
            y_o = BS.eval_rear_face_y(x_out, z)
            y_i = BS.eval_rear_face_y(x_in, z)
            g_ts.append([
                Vector((side * x_out, y_o, z)) - pv,
                Vector((side * x_in,  y_i, z)) - pv,
                Vector((side * x_in,  y_i + 0.034, z)) - pv,
                Vector((side * x_out, y_o + 0.036, z)) - pv,
            ])
        objs.append(create_mesh_object(f"Trunk_WindowFrame_Side_{tag}",
                                       build_grid_bmesh(g_ts, closed_v=True),
                                       mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                       smooth=True, edge_split_deg=45.0))

    # Плавный встроенный верхний спойлер 5-й двери Vectra B Caravan (Z=1.335..1.410) + 3-й стоп-сигнал!
    g_sp = []
    for iz, (z_sp, dy_sp) in enumerate([(1.336, 0.0), (1.388, -0.028), (1.410, 0.012), (1.400, 0.052), (1.340, 0.036)]):
        x_lim = BS.eval_tailgate_width_x(min(z_sp, 1.404)) - S.PANEL_GAP
        row = []
        for ix in range(18):
            u = -1.0 + 2.0 * ix / 17.0
            x = u * x_lim
            y = BS.eval_rear_face_y(x, min(z_sp, 1.404)) + dy_sp
            z_cur = z_sp + 0.013 * (1.0 - u * u) if iz in (1, 2) else z_sp
            row.append(Vector((x, y, z_cur)) - pv)
        g_sp.append(row)
    objs.append(create_mesh_object("Trunk_Upper_Spoiler", build_grid_bmesh(g_sp, closed_u=True),
                                   mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=48.0))
    objs.append(make_box("Trunk_Third_BrakeLight", size=(0.30, 0.016, 0.020),
                         location=Vector((0.0, BS.eval_rear_face_y(0.0, 1.378) - 0.020, 1.375)) - pv,
                         bevel=0.004, mat_name="badge_red", col=col, parent=piv_emp))

    # Чёрный уплотнитель открытого проёма заднего окна 5-й двери (БЕЗ СТЕКЛА!)
    rw_pts = []
    for k in range(8):
        x = -0.45 + 0.90 * k / 7.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 0.938) + 0.004, 0.938)) - pv)
    for k in range(1, 7):
        t = k / 6.0
        z = 0.938 + t * (1.336 - 0.938)
        x = BS.eval_tailgate_width_x(z) - 0.072
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.004, z)) - pv)
    for k in range(1, 8):
        x = 0.43 - 0.86 * k / 7.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 1.336) + 0.004, 1.336)) - pv)
    for k in range(1, 6):
        t = k / 5.0
        z = 1.336 - t * (1.336 - 0.938)
        x = -(BS.eval_tailgate_width_x(z) - 0.072)
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.004, z)) - pv)
    objs.append(make_tube_along_points("Trunk_RearWindow_Seal", rw_pts, radius=0.0065, segments=8,
                                       samples=len(rw_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=piv_emp))

    # Задний дворник Vectra B Caravan с характерной полукруглой чёрной накладкой-крышкой мотора (фото 01, 04!)
    y_rw_p = BS.eval_rear_face_y(0.0, 0.948)
    objs.append(make_cylinder("Trunk_Wiper_MotorDome", radius=0.036, depth=0.020, segments=20,
                              axis="Y", location=Vector((0.00, y_rw_p - 0.005, 0.950)) - pv,
                              bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_cylinder("Trunk_Wiper_Spindle", radius=0.010, depth=0.022, segments=14,
                              axis="Y", location=Vector((0.00, y_rw_p - 0.014, 0.952)) - pv,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_tube_along_points(
        "Trunk_Wiper_Arm",
        [Vector((0.00, y_rw_p - 0.024, 0.952)) - pv, Vector((-0.34, y_rw_p - 0.020, 0.966)) - pv],
        radius=0.006, segments=8, samples=8, mat_name="trim_black_matte", col=col, parent=piv_emp
    ))
    objs.append(make_tube_along_points(
        "Trunk_Wiper_Blade",
        [Vector((-0.14, y_rw_p - 0.016, 0.959)) - pv, Vector((-0.42, y_rw_p - 0.016, 0.970)) - pv],
        radius=0.0065, segments=6, samples=6, mat_name="rubber_black", col=col, parent=piv_emp
    ))

    # Два газовых упора 5-й двери
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"Trunk_GasStrut_Body_{tag}", radius=0.0085, depth=0.22, segments=12,
                                  axis="Z", location=Vector((side * 0.502, -2.060, 1.21)) - pv,
                                  rotation=(-0.22, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Trunk_GasStrut_Rod_{tag}", radius=0.004, depth=0.18, segments=10,
                                  axis="Z", location=Vector((side * 0.502, -2.094, 1.06)) - pv,
                                  rotation=(-0.22, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))

    # 3. ОКРАШЕННАЯ В ЦВЕТ КУЗОВА ПЛАНКА-РУЧКА НАД НИШЕЙ НОМЕРА (фото 04!) + ЛИЧИНКА + ПЛАФОНЫ!
    y_bar = BS.eval_rear_face_y(0.0, 0.774) - 0.004
    objs.append(make_box("Trunk_Painted_HandleBar", size=(0.562, 0.030, 0.032),
                         location=Vector((0.0, y_bar, 0.776)) - pv, bevel=0.010,
                         mat_name="paint_casablanca_white", col=col, parent=piv_emp))
    objs.append(make_cylinder("Trunk_Lock_Button", radius=0.011, depth=0.012, segments=18,
                              axis="Y", location=Vector((0.0, y_bar - 0.014, 0.776)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for x_lp, ltag in [(-0.145, "L"), (0.145, "R")]:
        objs.append(make_box(f"Trunk_PlateLight_Housing_{ltag}", size=(0.068, 0.020, 0.011),
                             location=Vector((x_lp, y_bar + 0.004, 0.760)) - pv, bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"Trunk_PlateLight_Lens_{ltag}", size=(0.056, 0.014, 0.005),
                             location=Vector((x_lp, y_bar + 0.004, 0.755)) - pv, bevel=0.001,
                             mat_name="glass_headlight", col=col, parent=piv_emp))

    # Задний госномер GG VB 199 в 4-сторонней рамке DriveSim.org
    z_pl_c = 0.684
    y_pl_c = BS.eval_rear_face_y(0.0, z_pl_c) + 0.008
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

    # 4. 3D-ЭМБЛЕМА OPEL BLITZ ПО ЦЕНТРУ 5-Й ДВЕРИ (фото 04 — чистый белый зазор под крышкой дворника!)
    z_em = 0.848
    y_em = BS.eval_rear_face_y(0.0, z_em) - 0.006
    dy_em = BS.eval_rear_face_y(0.0, z_em + 0.05) - BS.eval_rear_face_y(0.0, z_em - 0.05)
    tilt_em = -math.atan2(dy_em, 0.10)
    tem_piv = make_empty("Trunk_OpelBlitz_Pivot", location=Vector((0.0, y_em, z_em)) - pv,
                         rotation=(tilt_em, 0.0, 0.0), col=col, parent=piv_emp, size=0.02)
    objs.extend(build_opel_blitz_3d("Trunk_OpelBlitz", radius=0.040, depth=0.009,
                                    axis="Y", face_sign=-1, col=col, parent=tem_piv, backing=False))

    # 5. Настоящие 3D-шильдики VECTRA (слева) и 2.0 DTI 16V (справа) — строго по ТЗ!
    def make_3d_badge(bname, text_str, x_w, z_w, mat_nm, size=0.032):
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
        fo.location = Vector((x_w, y_c - 0.0065, z_w)) - pv
        fo.rotation_euler = (math.pi / 2.0 + math.atan(dy_dz), 0.0, math.atan(dy_dx))
        fo.data.materials.append(get_material(mat_nm))
        col.objects.link(fo)
        fo.parent = piv_emp
        return fo

    objs.append(make_3d_badge("Badge_VECTRA_3D", "VECTRA",      -0.425, 0.848, "chrome", size=0.031))
    objs.append(make_3d_badge("Badge_20DTI_3D",  "2.0 DTI 16V",  0.415, 0.848, "chrome", size=0.025))

    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает весь кузов Opel Vectra B (1999 Facelift) Caravan и 6 открываемых панелей."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=1.985,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.001, is_front=True,
                             col=col_body, parent=root_parent)
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=-0.945,
                             y_rear_limit=-2.075, is_front=False,
                             col=col_body, parent=root_parent)
        # Оранжевый овальный повторитель поворотника на переднем крыле в линии молдинга (фото 02, 05, 06!)
        y_rep, z_rep = 0.992, 0.448
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=True) + 0.005
        make_box(f"Side_Repeater_Amber_{tag}", size=(0.012, 0.048, 0.020),
                 location=(side * x_rep, y_rep, z_rep), bevel=0.008,
                 mat_name="side_repeater_amber", col=col_body, parent=root_parent)

    _build_front_bumper(col_body, parent=root_parent)
    _build_rear_bumper(col_body, parent=root_parent)
    _build_roof_pillars_rails_jambs(col_body, parent=root_parent)

    pivots = {}
    pivots["Door_FL"], _ = _build_side_door(-1, True,  col_clos, root_parent)
    pivots["Door_FR"], _ = _build_side_door( 1, True,  col_clos, root_parent)
    pivots["Door_RL"], _ = _build_side_door(-1, False, col_clos, root_parent)
    pivots["Door_RR"], _ = _build_side_door( 1, False, col_clos, root_parent)
    pivots["Hood"], _    = _build_hood(col_clos, root_parent)
    pivots["Trunk"], _   = _build_trunk_caravan(col_clos, root_parent)
    return pivots
