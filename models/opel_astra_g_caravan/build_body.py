# -*- coding: utf-8 -*-
"""
Построение Class-A кузова Opel Astra G Caravan (1998 original shape, GM T-Platform / T98)
в белом цвете Casablancaweiß (474) и всех 6 открываемых панелей:
- 4 двери с монолитными П-образными оконными рамками (точные нормали ny_in, nz_in = (-tz_t/ln, ty_t/ln)),
  внутренним силовым щитом Door_Inner_MetalFrame на -side*0.068 с flange_depth=0.012 (0 mm BVH!),
  чёрным боковым защитным молдингом, окрашенными в цвет кузова pull-up ручками дверей и деколями DriveSim.org;
- Капот с V-образными выштамповками и вырезом над трапециевидной решёткой Opel 1998 + деколь DriveSim.org;
- Широкая 5-я дверь Caravan (пивот Trunk_Pivot, драйвер open_trunk) с 3D-эмблемой Opel Blitz,
  чёрной накладкой-ручкой над глубокой нишей номера GG AG 198, 3D-шильдиками ASTRA и 2.0 DTI 16V;
- Длинная крыша универсала с чёрными продольными рейлингами на 3 опорах (высота 1.510 м),
  крупным 3-м боковым окном багажника (без стёкол!) и гладким задним бампером с деколью DriveSim.org.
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
    Строит точную объёмную 3D-эмблему Opel Blitz (хромированное кольцо + диагональная молния Z-формы!).
    axis: 'Y' (решётка, 5-я дверь, руль) или 'X' (колёсные колпачки).
    face_sign: +1 или -1 — направление лицевой стороны вдоль axis.
    """
    objs = []
    r_in = radius * 0.84
    if backing:
        objs.append(make_cylinder(f"{prefix}_Backing", radius=r_in * 1.02, depth=depth * 0.72,
                                  segments=32, axis=axis,
                                  location=Vector(loc) - (Vector((0, face_sign * depth * 0.25, 0)) if axis == "Y"
                                                          else Vector((face_sign * depth * 0.25, 0, 0))),
                                  mat_name="gloss_black", col=col, parent=parent))
    objs.append(make_hollow_cylinder(f"{prefix}_Ring", r_outer=radius, r_inner=r_in, depth=depth,
                                     segments=32, axis=axis, location=loc,
                                     mat_name="chrome", col=col, parent=parent))

    # Объёмная Z-молния Opel Blitz (проходит сквозь кольцо и слегка выступает за края!)
    # Координаты в 2D плоскости эмблемы (u горизонтально, v вертикально)
    s = radius
    poly_2d = [
        (-1.18 * s,  0.14 * s),
        ( 0.12 * s,  0.14 * s),
        (-0.14 * s,  0.34 * s),
        ( 1.18 * s, -0.14 * s),
        (-0.12 * s, -0.14 * s),
        ( 0.14 * s, -0.34 * s),
    ]
    # Разбиваем молнию на 2 чистых выпуклых треугольника/четырёхугольника через единый объёмный BMesh!
    bm = bmesh.new()
    # Верхняя и нижняя половины Z-молнии состыкованы в единой замкнутой призме (2 чистых трапеции)
    half_th = depth * 0.48
    off_face = face_sign * depth * 0.28

    def pt_3d(u, v, n_off):
        if axis == "Y":
            # Если face_sign < 0 (смотрит в -Y, сзади или в салон): u=+X слева-направо сзади
            # Если face_sign > 0 (смотрит в +Y, спереди): инвертируем u, чтобы молния смотрелась одинаково!
            ux = -u if face_sign > 0 else u
            return Vector((loc[0] + ux, loc[1] + n_off, loc[2] + v))
        else:
            # Колесо: ось X, плоскость YZ
            uy = u if face_sign > 0 else -u
            return Vector((loc[0] + n_off, loc[1] + uy, loc[2] + v))

    # 3 сегмента молнии (верхняя перекладина, центральная диагональ, нижняя перекладина) — 100% чистые квады!
    segs = [
        [(-1.16 * s, -0.16 * s), ( 0.14 * s, -0.16 * s), ( 0.04 * s, -0.02 * s), (-0.75 * s, -0.04 * s)],
        [( 1.16 * s,  0.16 * s), (-0.14 * s,  0.16 * s), (-0.04 * s,  0.02 * s), ( 0.75 * s,  0.04 * s)],
        [(-0.22 * s, -0.26 * s), ( 0.22 * s,  0.26 * s), ( 0.06 * s,  0.26 * s), (-0.06 * s, -0.26 * s)],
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
    Строит переднее или заднее крыло Opel Astra G Caravan с чистой радиальной топологией,
    выраженной плоской отбортовкой колёсной арки и точным переходом на шов бампера Z=0.548.
    """
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    n_ang = 40
    n_rad = 8
    ang_start = math.radians(-14.0) if is_front else math.radians(10.0)
    ang_end = math.radians(165.0) if is_front else math.radians(194.0)
    z_bumper_seam = 0.548
    phi_seam_f = math.pi - math.asin((z_bumper_seam - z_ax) / r_arch)
    phi_seam_r = math.asin((z_bumper_seam - z_ax) / r_arch)
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_s = (BS.eval_z_belt(1.74) - z_ax) / _cz_s
        y_belt_seam_f = min(y_front_limit, y_ax + _s_s * _cy_s)
    else:
        _cy_s, _cz_s = -math.cos(phi_seam_r), math.sin(phi_seam_r)
        _s_s = (BS.eval_z_belt(-1.76) - z_ax) / _cz_s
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
                y0 = y_seam_arch_f + t_seg * (1.870 - y_seam_arch_f)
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
                    y_edge = 1.885 + 0.048 * (tz_hl ** 1.15)
            elif in_rear_corner:
                t_seg = (phi_seam_r - phi) / max(1e-4, phi_seam_r - ang_start)
                y0 = y_seam_arch_r + t_seg * ((y_rear_limit + 0.030) - y_seam_arch_r)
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
                    z_bot_e = max(z_bot_e, 0.200)
                if (not is_front) and cy < 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if (not is_front) and y_edge > y_ax + r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.200)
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

    # Верхняя полка переднего крыла строго по BS.eval_hood_z
    if is_front:
        g_shelf = []
        y_s0, y_s1 = S.Y_DOOR_F_FRONT + 0.002, 1.922
        for iy in range(16):
            ty_s = iy / 15.0
            y_p = y_s0 + (y_s1 - y_s0) * ty_s
            x_out = BS.eval_x_belt(y_p)
            x_in = BS.eval_hood_seam_x(y_p) + S.PANEL_GAP
            z_out = BS.eval_z_belt(y_p)
            z_in = BS.eval_hood_z(x_in, y_p)
            z_drop = -0.005 * max(0.0, (ty_s - 0.88) / 0.12) ** 2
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
    Передний бампер Opel Astra G (1998, фото 01!):
    - гладкий в цвет кузова Casablancaweiß с выраженным верхним горизонтальным ребром-полкой (Z=0.495..0.545);
    - широкий нижний чёрный воздухозаборник с горизонтальной перемычкой и ПРЯМОУГОЛЬНЫМИ ПТФ по краям!;
    - тонкая чёрная нижняя юбка-спойлер (Z=0.160..0.218).
    """
    objs = []
    n_s = 64

    def bumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.728 * math.sin(u * math.pi * 0.5))
            y = BS.eval_front_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_front_face_y(0.728, z)
            dz_f = z - S.TIRE_RADIUS
            y_arch_end = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.728 + 0.040 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Гладкая скорлупа переднего бампера Casablancaweiß (Z=0.214..0.545) с чёткой нишей воздухозаборника!
    z_levels_w = [0.214, 0.232, 0.238, 0.336, 0.344, 0.376, 0.435, 0.482, 0.506, 0.534, 0.545]
    grid_w = []
    for iz, z in enumerate(z_levels_w):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            # Чёткая глубокая ниша широкого нижнего воздухозаборника Astra G (с ПТФ по краям!)
            if iz in (2, 3) and abs(s) < 0.54:
                k_e = min(1.0, (0.54 - abs(s)) / 0.045)
                p.y -= 0.048 * k_e
            # Выраженное верхнее ребро-полка бампера Astra G (Z=0.482..0.506, фото 01!)
            if iz == 7:
                p.y += 0.011 * max(0.0, 1.0 - (abs(s) / 0.88) ** 2)
            elif iz == 8:
                p.y += 0.009 * max(0.0, 1.0 - (abs(s) / 0.88) ** 2)
            row.append(p)
        grid_w.append(row)
    row_top_in = []
    for i, p in enumerate(grid_w[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.042 * max(0.0, 1.0 - (abs(s) / 0.85) ** 2) + 0.012
        row_top_in.append(Vector((p.x * (1.0 - 0.025 * (1.0 - abs(s))), p.y - fl, p.z)))
    grid_w.append(row_top_in)
    fb_obj = create_mesh_object("Front_Bumper_White", build_grid_bmesh(grid_w),
                                mat_name="paint_casablanca_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(fb_obj, 1, 1)
    objs.append(fb_obj)

    # 2. Тонкая чёрная нижняя юбка-губа переднего бампера Astra G (Z=0.160..0.218)
    z_val = [0.160, 0.176, 0.198, 0.218]
    grid_v = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            if iz == 0:
                p.y -= 0.040
                p.x *= 0.96
            row.append(p)
        grid_v.append(row)
    objs.append(create_mesh_object("Front_Bumper_Lower_Valance", build_grid_bmesh(grid_v),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 3. Широкий чёрный нижний воздухозаборник с горизонтальными ламелями и утопленными прямоугольными ПТФ (фото 01!)
    g_bg = []
    for z in [0.236, 0.338]:
        row = []
        for i in range(28):
            s = -0.52 + 1.04 * i / 27.0
            p = bumper_pt(s, z)
            p.y -= 0.044
            row.append(p)
        g_bg.append(row)
    objs.append(create_mesh_object("Front_Lower_Intake_Backing", build_grid_bmesh(g_bg),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Две сплошные чёрные горизонтальные ламели воздухозаборника между ПТФ
    for il, z_lam in enumerate([0.270, 0.304]):
        g_lam = []
        for dz, dy in [(-0.0045, -0.042), (-0.0045, -0.016), (0.0045, -0.016), (0.0045, -0.042)]:
            row = []
            for i in range(20):
                s = -0.34 + 0.68 * i / 19.0
                p = bumper_pt(s, z_lam + dz)
                p.y += dy
                row.append(p)
            g_lam.append(row)
        objs.append(create_mesh_object(f"Front_Lower_Slat_{il+1}", build_grid_bmesh(g_lam, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # Прямоугольные противотуманные фары (ПТФ) Astra G строго ВНУТРИ ниши нижнего воздухозаборника (фото 01!)
    for side, tag in [(-1, "L"), (1, "R")]:
        p_fog = bumper_pt(side * 0.425, 0.287)
        yaw_f = -side * 0.24
        objs.append(make_box(f"Front_FogLight_Bezel_{tag}", size=(0.132, 0.036, 0.068),
                             location=p_fog + Vector((0.0, -0.032, 0.0)),
                             rotation=(0.0, 0.0, yaw_f), bevel=0.007,
                             mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_box(f"Front_FogLight_Reflector_{tag}", size=(0.112, 0.018, 0.050),
                             location=p_fog + Vector((0.0, -0.025, 0.0)),
                             rotation=(0.0, 0.0, yaw_f), bevel=0.005,
                             mat_name="mirror_chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_FogLight_Bulb_{tag}", radius=0.010, depth=0.016, segments=14,
                                  axis="Y", location=p_fog + Vector((0.0, -0.018, 0.0)),
                                  rotation=(0.0, 0.0, yaw_f), mat_name="chrome", col=col, parent=parent))
        objs.append(make_box(f"Front_FogLight_Lens_{tag}", size=(0.116, 0.008, 0.054),
                             location=p_fog + Vector((0.0, -0.013, 0.0)),
                             rotation=(0.0, 0.0, yaw_f), bevel=0.004,
                             mat_name="glass_headlight", col=col, parent=parent))

    return objs


def _build_rear_bumper(col, parent=None):
    """
    Задний бампер Opel Astra G Caravan (1998, фото 03!):
    - цельный гладкий Casablancaweiß с выраженной верхней полкой-ступенькой под широкую 5-ю дверь;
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
            x = sgn * (0.728 * math.sin(u * math.pi * 0.5))
            y = BS.eval_rear_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_rear_face_y(0.728, z)
            dz_r = z - S.TIRE_RADIUS
            y_arch_end = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.728 + 0.040 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Гладкая скорлупа заднего бампера Casablancaweiß (Z=0.255..0.545, ровно 3 мм ниже крыла Z=0.548!)
    z_levels = [0.255, 0.295, 0.340, 0.385, 0.430, 0.475, 0.510, 0.538, 0.545]
    grid_rb = []
    for iz, z in enumerate(z_levels):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, z)
            # Небольшая характерная полка-ступенька вверху бампера под широкой 5-й дверью (фото 03!)
            if iz == 7:
                p.y -= 0.008 * max(0.0, 1.0 - (abs(s) / 0.80) ** 2)
            row.append(p)
        grid_rb.append(row)
    shelf = []
    for i, p in enumerate(grid_rb[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.056 * max(0.0, 1.0 - (abs(s) / 0.78) ** 2) + 0.014
        shelf.append(Vector((p.x * (1.0 - 0.03 * (1.0 - abs(s))), p.y + fl, 0.545)))
    grid_rb.append(shelf)
    rb_obj = create_mesh_object("Rear_Bumper_White", build_grid_bmesh(grid_rb),
                                mat_name="paint_casablanca_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(rb_obj, 1, 1)
    objs.append(rb_obj)

    # 2. Тонкая чёрная нижняя кромка-юбка заднего бампера (Z=0.205..0.256)
    z_val = [0.205, 0.224, 0.242, 0.256]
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
        zz = 0.305 + v * (0.440 - 0.305)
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
    Длинная крыша универсала Opel Astra G Caravan до Y=-1.945,
    заводские чёрные продольные рейлинги на 3 опорах (высота до 1.510 м — фото 03!),
    стойки A/B/C/D, крупное 3-е боковое окно багажника (БЕЗ стекла!),
    пороги, чёрный боковой молдинг на крыльях, дверные проёмы, уплотнители и прямоугольный лючок бензобака!
    """
    objs = []

    # 1. Цельная гладкая крыша универсала Opel Astra G Caravan (от лобового Y=0.230 до 5-й двери Y=-1.942!)
    def make_roof_patch(name, x0, x1, y0, y1, nx=20, ny=22):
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

    objs.append(make_roof_patch("Roof_Main_Panel", -0.56, 0.56, -1.942, 0.230, nx=22, ny=24))

    # 2. ЧЁРНЫЕ ПРОДОЛЬНЫЕ РЕЙЛИНГИ КРЫШИ OPEL ASTRA G CARAVAN НА 3 ОПОРАХ (фото 03!, высота ровно ~1.510 м!)
    for side, tag in [(-1, "L"), (1, "R")]:
        rail_pts = []
        for k in range(20):
            t = k / 19.0
            yr = 0.06 * (1.0 - t) + (-1.84) * t
            xr, _, _ = BS.eval_greenhouse_rail(yr)
            x_bar = side * (xr - 0.072)
            # Плавное опускание концов прямо на переднюю и заднюю опоры на крыше; пик Z = 1.500..1.510 м!
            h_lift = 0.056 * (math.sin(min(1.0, t / 0.10) * math.pi * 0.5) *
                              math.sin(min(1.0, (1.0 - t) / 0.10) * math.pi * 0.5))
            z_bar = BS.eval_roof_z(abs(x_bar), yr) + 0.012 + h_lift
            rail_pts.append(Vector((x_bar, yr, z_bar)))
        objs.append(make_tube_along_points(f"Roof_Rail_Bar_{tag}", rail_pts, radius=0.015,
                                           segments=12, samples=36, mat_name="trim_black_matte",
                                           col=col, parent=parent))
        # Три массивные опоры-стойки рейлинга Astra G Caravan (передняя, центральная, задняя — фото 03!)
        for yr_f, ftag, lp in [(0.05, "Front", 0.115), (-0.89, "Mid", 0.095), (-1.83, "Rear", 0.120)]:
            xr_f, _, _ = BS.eval_greenhouse_rail(yr_f)
            xf = side * (xr_f - 0.072)
            zf = BS.eval_roof_z(abs(xf), yr_f)
            h_p = 0.032 if ftag != "Mid" else 0.064
            objs.append(make_box(f"Roof_Rail_Foot_{ftag}_{tag}", size=(0.036, lp, h_p),
                                 location=(xf, yr_f, zf + h_p * 0.5 - 0.005), bevel=0.007,
                                 mat_name="trim_black_matte", col=col, parent=parent))

    # 3. Боковые пороги, дуги крыши A..D, стойки B, C, D и 3-е окно багажника Caravan!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Окрашенный порог (Z=0.200..0.254)
        g_sill = []
        for z, x_in in [(0.200, 0.002), (0.228, 0.0), (0.254, 0.0), (0.255, 0.055), (0.240, 0.112), (0.230, 0.140)]:
            row = []
            for iy in range(24):
                y = -0.945 + (0.985 - (-0.945)) * iy / 23.0
                x = BS.eval_body_side_x(y, min(z, 0.254), include_wheel_flare=False) - x_in
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        objs.append(create_mesh_object(f"Body_Sill_{tag}", build_grid_bmesh(g_sill),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        # Чёрная антигравийная юбка порога (Z=0.162..0.201, как на фото 01 и 03!)
        g_bsk = []
        for z, dx in [(0.162, 0.054), (0.170, 0.008), (0.201, 0.001)]:
            row = []
            for iy in range(20):
                y = -0.940 + (0.980 - (-0.940)) * iy / 19.0
                x = BS.eval_body_side_x(y, max(z, 0.168), include_wheel_flare=False) - dx
                row.append(Vector((side * x, y, z)))
            g_bsk.append(row)
        objs.append(create_mesh_object(f"Sill_Black_Skirt_{tag}", build_grid_bmesh(g_bsk),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Маленький участок чёрного защитного молдинга на переднем крыле между аркой и дверью (фото 01/03!)
        g_fm = []
        for z_m, prot in [(0.415, -0.003), (0.419, 0.011), (0.445, 0.011), (0.449, -0.003)]:
            row = []
            for iy in range(6):
                y = 0.892 + (0.962 - 0.892) * iy / 5.0
                xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=True) + prot
                row.append(Vector((side * xm, y, z_m)))
            g_fm.append(row)
        objs.append(create_mesh_object(f"Fender_Front_RubStrip_{tag}", build_grid_bmesh(g_fm),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        for y_sc, ln, dtag in [(0.38, 0.52, "Front"), (-0.50, 0.38, "Rear")]:
            objs.append(make_box(f"Door_Scuff_Plate_{dtag}_{tag}", size=(0.046, ln, 0.004),
                                 location=(side * 0.708, y_sc, 0.255), bevel=0.001,
                                 mat_name="trim_black_matte", col=col, parent=parent))

        # Непрерывная силовая дуга A-стойки + верхний край крыши от Y=0.890 до Y=-1.942!
        n_arc = 36
        g_frame = []
        sec_offsets = [(-0.002, 0.000), (0.006, -0.017), (-0.022, -0.018), (-0.048, -0.020), (-0.048, -0.004)]
        for so_x, so_z in sec_offsets:
            row = []
            for k in range(n_arc):
                y = 0.890 - (0.890 - (-1.942)) * k / (n_arc - 1)
                xr, zr, _ = BS.eval_greenhouse_rail(y)
                px = side * (xr + so_x)
                pz = max(BS.eval_z_belt(y) - 0.002, zr + so_z)
                row.append(Vector((px, y, pz)))
            g_frame.append(row)
        objs.append(create_mesh_object(f"Body_CantRail_PillarA_{tag}",
                                       build_grid_bmesh(g_frame, closed_u=True),
                                       mat_name="paint_casablanca_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # Стойка C универсала Astra G Caravan (наклонная, отделяет заднюю дверь от крупного 3-го окна, фото 03!)
        g_cp = []
        for iz in range(10):
            tz = iz / 9.0
            y_fc = -0.968 * (1.0 - tz) + (-1.015) * tz
            y_rc = -1.062 * (1.0 - tz) + (-1.095) * tz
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
        # Чёрная окантовка C-стойки (фото 03!)
        g_cgl = []
        for iz in range(8):
            tz = iz / 7.0
            yc = -1.015 - 0.040 * tz
            _, zrt, _ = BS.eval_greenhouse_rail(yc)
            zz = (BS.eval_z_belt(yc) + 0.008) * (1.0 - tz) + (zrt - 0.022) * tz
            xx = BS.eval_greenhouse_side_x(yc, zz) + 0.001
            g_cgl.append([
                Vector((side * xx, yc + 0.038, zz)),
                Vector((side * xx, yc - 0.038, zz)),
                Vector((side * (xx - 0.006), yc - 0.038, zz)),
                Vector((side * (xx - 0.006), yc + 0.038, zz)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_GlossTrim_{tag}",
                                       build_grid_bmesh(g_cgl, closed_v=True),
                                       mat_name="gloss_black", col=col, parent=parent, smooth=False))

        # СТРОГАЯ D-СТОЙКА УНИВЕРСАЛА OPEL ASTRA G CARAVAN (фото 03!)
        # Задняя кромка идёт строго по BS.eval_tl_side_cut_y(z) (-1.908 -> -1.836) — 0 ступенек с фонарём и крылом!
        g_dp = []
        for iz in range(14):
            tz = iz / 13.0
            y_fd = -1.725 * (1.0 - tz) + (-1.655) * tz
            z_est = 0.942 + tz * (1.392 - 0.942)
            y_rd = BS.eval_tl_side_cut_y(z_est)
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

        # Задняя угловая панель D-стойки (плавно огибает угол от 5-й двери к боковине D-стойки выше Z=1.080!)
        g_drear = []
        for iz in range(12):
            tz = iz / 11.0
            z = 1.076 + tz * (1.392 - 1.076)
            x_in = BS.eval_tailgate_width_x(z) + 0.003
            y_s = BS.eval_tl_side_cut_y(z)
            x_out = BS.eval_greenhouse_side_x(y_s, z)
            x_cor = x_out - 0.028
            row = []
            for iu in range(8):
                u = iu / 7.0
                if u <= 0.65:
                    t = u / 0.65
                    xm = x_in * (1.0 - t) + x_cor * t
                    ym = BS.eval_rear_face_y(xm, z)
                else:
                    t = (u - 0.65) / 0.35
                    y_c = BS.eval_rear_face_y(x_cor, z)
                    xm = x_cor * (1.0 - t) + x_out * t
                    ym = y_c * (1.0 - t) + y_s * t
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
            yy = -1.068 * (1.0 - t) + (-1.720) * t
            zz = BS.eval_z_belt(yy) + 0.008
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 7):
            t = k / 6.0
            yy = -1.720 * (1.0 - t) + (-1.656) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = (BS.eval_z_belt(yy) + 0.008) * (1.0 - t) + (zrt - 0.022) * t
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 8):
            t = k / 7.0
            yy = -1.656 * (1.0 - t) + (-1.095) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = zrt - 0.022
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 6):
            t = k / 5.0
            yy = -1.095 * (1.0 - t) + (-1.068) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = (zrt - 0.022) * (1.0 - t) + (BS.eval_z_belt(yy) + 0.008) * t
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        objs.append(make_tube_along_points(f"QuarterWindow_Opening_Seal_{tag}", q_pts,
                                           radius=0.0075, segments=8, samples=len(q_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Нижние силовые стойки дверных проёмов A, B, C + ответные скобы замков + уплотнители проёмов
        objs.append(make_box(f"Body_Pillar_A_Lower_Jamb_{tag}", size=(0.088, 0.092, 0.625),
                             location=(side * 0.744, S.Y_DOOR_F_FRONT + 0.015, 0.570), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Body_Pillar_B_Lower_{tag}", size=(0.086, 0.130, 0.655),
                             location=(side * 0.744, S.Y_B_PILLAR, 0.580), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        g_bp = []
        for iz in range(8):
            t = iz / 7.0
            z = 0.900 + t * (1.402 - 0.900)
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
            z_j = max(0.252, min(0.930, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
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

        # Уплотнители дверных проёмов (строго внутри проёмов — 0 вылезания в окнах!)
        f_seal = [
            (side * 0.722, 0.84, 0.272), (side * 0.722, 0.84, 0.862),
            (side * 0.638, 0.52, 1.135), (side * 0.562, 0.22, 1.368),
            (side * 0.556, 0.08, 1.388), (side * 0.554, -0.05, 1.390),
            (side * 0.722, -0.05, 0.875), (side * 0.722, -0.05, 0.272),
            (side * 0.720, 0.40, 0.265),
        ]
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_seal,
                                           radius=0.006, segments=8, samples=40, closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))
        r_seal = [
            (side * 0.722, -0.11, 0.272), (side * 0.722, -0.11, 0.878),
            (side * 0.554, -0.11, 1.390), (side * 0.550, -0.52, 1.392),
            (side * 0.548, -0.94, 1.384), (side * 0.722, -0.94, 0.888),
            (side * 0.722, -0.92, 0.480), (side * 0.720, -0.90, 0.272),
            (side * 0.720, -0.45, 0.265),
        ]
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Rear_{tag}", r_seal,
                                           radius=0.006, segments=8, samples=40, closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        for (ys, zs, dtag) in [(S.Y_B_PILLAR + 0.052, 0.660, "Front"), (-0.955, 0.690, "Rear")]:
            objs.append(make_box(f"Door_Striker_Plate_{dtag}_{tag}", size=(0.008, 0.044, 0.064),
                                 location=(side * 0.778, ys, zs), bevel=0.002,
                                 mat_name="machined_steel", col=col, parent=parent))
            objs.append(make_box(f"Door_Striker_Loop_{dtag}_{tag}", size=(0.020, 0.010, 0.024),
                                 location=(side * 0.790, ys, zs), bevel=0.003,
                                 mat_name="chrome", col=col, parent=parent))

    # 4. Задний проём 5-й двери универсала Caravan (уплотнитель, низкий порог и скоба замка)
    tg_seal = []
    for k in range(9):
        x = -0.515 + 1.030 * k / 8.0
        tg_seal.append(Vector((x, -1.946, BS.eval_roof_z(x, -1.946) - 0.016)))
    for k in range(1, 9):
        t = k / 8.0
        z = 1.398 * (1.0 - t) + 0.558 * t
        x = BS.eval_tailgate_width_x(z) - 0.012
        y = BS.eval_rear_face_y(x, z) + 0.026
        tg_seal.append(Vector((x, y, z)))
    for k in range(1, 9):
        x = 0.568 - 1.136 * k / 8.0
        tg_seal.append(Vector((x, BS.eval_rear_face_y(x, 0.558) + 0.026, 0.558)))
    for k in range(1, 8):
        t = k / 8.0
        z = 0.558 * (1.0 - t) + 1.398 * t
        x = -(BS.eval_tailgate_width_x(z) - 0.012)
        y = BS.eval_rear_face_y(x, z) + 0.026
        tg_seal.append(Vector((x, y, z)))
    objs.append(make_tube_along_points("Tailgate_Opening_Seal", tg_seal, radius=0.007, segments=8,
                                       samples=len(tg_seal), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    objs.append(make_box("Trunk_Rear_Valance_Panel", size=(1.10, 0.048, 0.24),
                         location=(0.0, -2.048, 0.415), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Trunk_Sill_Trim_Black", size=(1.08, 0.072, 0.020),
                         location=(0.0, -2.035, 0.552), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Trunk_Lock_Striker", size=(0.042, 0.018, 0.026),
                         location=(0.0, -2.058, 0.570), bevel=0.003,
                         mat_name="machined_steel", col=col, parent=parent))

    # 5. Прямоугольно-скруглённый лючок бензобака Opel Astra G на правом заднем крыле (за задним колесом!)
    y_fuel, z_fuel = -1.620, 0.775
    x_fuel = BS.eval_body_side_x(y_fuel, z_fuel, include_wheel_flare=False) + 0.002
    objs.append(make_box("Fuel_Filler_Flap_R", size=(0.008, 0.145, 0.125),
                         location=(x_fuel, y_fuel, z_fuel), bevel=0.012,
                         mat_name="paint_casablanca_white", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Pocket_R", radius=0.056, depth=0.060, segments=22,
                              axis="X", location=(x_fuel - 0.032, y_fuel, z_fuel),
                              mat_name="trim_black_matte", col=col, parent=parent))

    return objs


def _build_side_door(side, is_front, col, root_parent):
    """
    Строит одну из 4 дверей Opel Astra G Caravan (FL, FR, RL, RR):
    - Class-A наружная филёнка Casablancaweiß (474);
    - Внутренний силовой щит Door_Inner_MetalFrame строго на -side * 0.068 с flange_depth=0.012 (0 mm BVH!);
    - Монолитная П-образная оконная рама с точными нормалями ny_in, nz_in = (-tz_t / ln, ty_t / ln);
    - Чёрный боковой защитный молдинг по дверям (как на фото 01 и 03!);
    - Окрашенные в цвет кузова pull-up ручки дверей Astra G (фото 01!);
    - Обтекаемые симметричные зеркала Astra G на чёрном треугольнике + деколь DriveSim.org на передних дверях!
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
            z_b_est = 0.258 + tz * (0.930 - 0.258)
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

    # Силовой щит двери Door_Inner_MetalFrame на -side*0.068 с flange_depth=0.012 наружу (0 mm BVH!)
    g_car = [[Vector((grid_inner[iz][iy].x, grid_inner[iz][iy].y, grid_inner[iz][iy].z))
              for iy in range(2, ny - 2)] for iz in range(2, nz - 2)]
    objs.append(create_mesh_object(f"{d_name}_Inner_MetalFrame",
                                   build_grid_bmesh(g_car, flange_depth=0.012, flange_dir=(side, 0, 0)),
                                   mat_name="cast_aluminum", col=col, parent=piv_emp, smooth=True))

    y_mid_f = y_f - 0.010
    y_mid_r = (y_r + 0.010) if is_front else -0.920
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
        # Задняя дверь Opel Astra G Caravan: B-стойка -> верхняя дуга -> слегка наклонная задняя стойка у C!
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

    # Внутренний чёрный резиновый жёлоб-уплотнитель окна (БЕЗ стекла!)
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

    # На задней двери Astra G: тонкая перегородка задней форточки (как на фото 03!)
    if not is_front:
        y_div = -0.785
        z_db = BS.eval_z_belt(y_div) + 0.014
        z_dt = _eval_frame_z_out(y_div) - 0.024
        g_qb = []
        for iz in range(8):
            tz = iz / 7.0
            yy = y_div - 0.028 * tz
            zz = z_db * (1.0 - tz) + z_dt * tz
            xg = BS.eval_greenhouse_side_x(yy, zz) - 0.004
            g_qb.append([
                Vector((side * (xg + 0.001), yy + 0.008, zz)) - pv,
                Vector((side * (xg + 0.001), yy - 0.008, zz)) - pv,
                Vector((side * (xg - 0.014), yy - 0.008, zz)) - pv,
                Vector((side * (xg - 0.014), yy + 0.008, zz)) - pv,
            ])
        objs.append(create_mesh_object(f"{d_name}_QuarterGlass_Bar", build_grid_bmesh(g_qb, closed_v=True),
                                       mat_name="gloss_black", col=col, parent=piv_emp,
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
                yy = (0.79 - u * 0.72) if side < 0 else (0.07 + u * 0.72)
                xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0022
                row.append(Vector((side * xx, yy, zz)) - pv)
            g_dec.append(row)
        objs.append(make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec, u_fd, v_fd,
                                         "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 5. ЧЁРНЫЙ БОКОВОЙ ЗАЩИТНЫЙ МОЛДИНГ OPEL ASTRA G ПО ДВЕРЯМ (фото 01 и 03!)
    y_ms = y_f - 0.008
    y_me = (y_r + 0.008) if is_front else -0.925
    g_dm = []
    for z_m, prot in [(0.415, -0.003), (0.419, 0.012), (0.446, 0.012), (0.450, -0.003)]:
        row = []
        for iy in range(14):
            y = y_ms + (y_me - y_ms) * iy / 13.0
            xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
            row.append(Vector((side * xm, y, z_m)) - pv)
        g_dm.append(row)
    objs.append(create_mesh_object(f"{d_name}_RubStrip_Black", build_grid_bmesh(g_dm),
                                   mat_name="trim_black_matte", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    # 6. ОКРАШЕННЫЕ В ЦВЕТ КУЗОВА КВАДРАТНО-СКРУГЛЁННЫЕ PULL-UP РУЧКИ ДВЕРЕЙ ASTRA G (фото 01!)
    y_h = 0.055 if is_front else -0.785
    z_h = 0.768 if is_front else 0.784
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    objs.append(make_box(f"{d_name}_Handle_Bezel", size=(0.012, 0.128, 0.068),
                         location=Vector((side * (x_h + 0.001), y_h, z_h)) - pv,
                         bevel=0.016, bevel_segs=3, mat_name="paint_casablanca_white", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Handle_RecessShadow", size=(0.008, 0.104, 0.022),
                         location=Vector((side * (x_h + 0.003), y_h, z_h - 0.014)) - pv,
                         bevel=0.006, bevel_segs=2, mat_name="trim_black_matte", col=col, parent=piv_emp))
    flap = make_box(f"{d_name}_Exterior_Handle", size=(0.018, 0.108, 0.032),
                    location=Vector((side * (x_h + 0.008), y_h, z_h + 0.008)) - pv,
                    bevel=0.009, bevel_segs=3, mat_name="paint_casablanca_white", col=col, parent=piv_emp)
    add_subsurf(flap, 1, 1)
    objs.append(flap)
    if is_front and side < 0:
        objs.append(make_cylinder(f"{d_name}_Key_Cylinder", radius=0.0052, depth=0.005, segments=16,
                                  axis="X", location=Vector((side * (x_h + 0.009), y_h - 0.048, z_h - 0.010)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))

    # 7. Фирменные обтекаемые симметричные наружные зеркала Opel Astra G (фото 01!)
    if is_front:
        y_mir, z_mir = 0.765, 0.916
        x_mb = BS.eval_greenhouse_side_x(y_mir, z_mir)
        objs.append(make_box(f"{d_name}_Mirror_Sail", size=(0.020, 0.112, 0.082),
                             location=Vector((side * (x_mb - 0.005), y_mir + 0.006, z_mir - 0.008)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"{d_name}_Mirror_Arm", size=(0.048, 0.044, 0.026),
                             location=Vector((side * (x_mb + 0.024), y_mir - 0.010, z_mir - 0.006)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        mir_loc = Vector((side * (x_mb + 0.104), y_mir - 0.022, z_mir + 0.008)) - pv
        g_mir = []
        n_ring = 28
        rings = [
            ( 0.052, 0.008, 0.006), ( 0.042, 0.046, 0.032),
            ( 0.022, 0.072, 0.046), (-0.002, 0.082, 0.050),
            (-0.024, 0.082, 0.049), (-0.028, 0.078, 0.047),
            (-0.027, 0.072, 0.043), (-0.016, 0.068, 0.040),
            (-0.014, 0.005, 0.004),
        ]
        for yy, rx, rz in rings:
            row = []
            for k in range(n_ring):
                a = 2.0 * math.pi * k / n_ring
                ca, sa = math.cos(a), math.sin(a)
                sx = math.copysign(abs(ca) ** 0.80, ca) * rx
                sz = math.copysign(abs(sa) ** 0.80, sa) * rz
                t_out = max(0.0, (sx * side + rx) / max(2.0 * rx, 0.01))
                sz *= (1.0 - 0.16 * (t_out ** 1.4))
                row.append(Vector((sx, yy, sz)))
            g_mir.append(row)
        mir_o = create_mesh_object(f"{d_name}_Mirror_Housing", build_grid_bmesh(g_mir, closed_v=True),
                                   mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=None,
                                   location=mir_loc, rotation=(0.0, 0.0, side * 0.14))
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
                    sz *= (1.0 - 0.16 * (t_out ** 1.4))
                    row.append(Vector((sx, yy, sz)))
                gp.append(row)
            return create_mesh_object(pname, build_grid_bmesh(gp, closed_v=True), mat_name=mat_nm,
                                      col=col, parent=piv_emp, smooth=True, edge_split_deg=40.0,
                                      location=mir_loc, rotation=(0.0, 0.0, side * 0.14))

        objs.append(_make_se_plate(f"{d_name}_Mirror_FrameInner", 0.062, 0.0345, -0.0215, -0.0245, "trim_black_matte"))
        objs.append(_make_se_plate(f"{d_name}_Mirror_Glass",      0.059, 0.0325, -0.0248, -0.0268, "mirror_chrome"))

    # 8. Кованые петли, гофра проводки, ограничитель и замок двери
    for hz in [0.398, 0.705]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.046, 0.040, 0.052),
                             location=Vector((side * 0.770, y_f - 0.004, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.006, depth=0.058,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.778, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.014, depth=0.072, segments=14,
                              axis="Y", location=Vector((side * 0.752, y_f + 0.015, 0.610)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Check_Strap", size=(0.034, 0.095, 0.022),
                         location=Vector((side * 0.764, y_f + 0.012, 0.540)) - pv, bevel=0.003,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    y_latch = (y_r + 0.012) if is_front else -0.945
    z_latch = 0.660 if is_front else 0.690
    x_latch = BS.eval_body_side_x(y_latch, z_latch, include_wheel_flare=False) - 0.034
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.026, 0.018, 0.080),
                         location=Vector((side * x_latch, y_latch, z_latch)) - pv, bevel=0.003,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_hood(col, root_parent):
    """
    Открываемый капот Opel Astra G (1998) с фирменными V-образными выштамповками,
    вырезом над трапециевидной решёткой Opel, внутренним каркасом, шумоизоляцией,
    упором капота и крупной конформной деколью DriveSim.org!
    """
    pv = Vector(S.PIVOT_HOOD)
    piv_emp = make_empty("Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=root_parent, size=0.03)
    objs = []

    nx, ny = 34, 22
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
                                  build_grid_bmesh(grid_h, flange_depth=0.018, flange_dir=(0, 0, -1)),
                                  mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                  smooth=True, edge_split_deg=50.0)
    add_subsurf(hood_obj, 1, 1)
    objs.append(hood_obj)

    # Крупная конформная виниловая надпись "DriveSim.org" на капоте Opel Astra G!
    nu_hd, nv_hd = 18, 8
    u_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec = []
    for v in v_hd:
        yy = 1.995 - v * (1.995 - 1.770)
        row = []
        for u in u_hd:
            xx = 0.33 - u * 0.66
            zz = BS.eval_hood_z(xx, yy) + 0.0028
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec.append(row)
    objs.append(make_conformal_decal("Hood_Decal_DriveSim", g_dec, u_hd, v_hd,
                                     "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # Внутренний каркас жёсткости + шумоизоляция
    grid_hi = []
    for iy in range(14):
        ty = iy / 13.0
        y = (y_start + 0.03) + (1.99 - y_start) * ty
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
        y = 1.04 + (1.88 - 1.04) * iy / 7.0
        row = [Vector((-0.48 + 0.96 * ix / 9.0, y, BS.eval_hood_z(-0.48 + 0.96 * ix / 9.0, y) - 0.025)) - pv
               for ix in range(10)]
        g_ins.append(row)
    ins_o = create_mesh_object("Hood_Insulation_Pad", build_grid_bmesh(g_ins),
                               mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True)
    add_solidify(ins_o, thickness=0.008, offset=-1.0)
    objs.append(ins_o)

    # Замок капота, петли, форсунки омывателя и соосный газовый упор
    objs.append(make_box("Hood_Striker_Plate", size=(0.100, 0.040, 0.010),
                         location=Vector((0.0, 1.995, 0.678)) - pv, bevel=0.002,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_Striker_Hook", radius=0.0055, depth=0.036, segments=12,
                              axis="Z", location=Vector((0.0, 1.995, 0.658)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.018, 0.130, 0.028),
                             location=Vector((side * 0.625, 0.975, 0.845)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.022, 0.028, 0.010),
                             location=Vector((side * 0.31, 0.955, BS.eval_hood_z(0.31, 0.955) + 0.002)) - pv, bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_GasStrut_Body", radius=0.009, depth=0.23, segments=14,
                              axis="Y", location=Vector((-0.618, 1.29, 0.798)) - pv,
                              rotation=(-0.15, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_GasStrut_Rod", radius=0.0042, depth=0.19, segments=12,
                              axis="Y", location=Vector((-0.618, 1.44, 0.798 - 0.15 * math.sin(0.15))) - pv,
                              rotation=(-0.15, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))
    objs.append(make_box("Hood_GasStrut_Bracket", size=(0.024, 0.036, 0.044),
                         location=Vector((-0.618, 1.18, 0.828)) - pv, bevel=0.003,
                         mat_name="paint_white_inner", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_trunk_caravan(col, root_parent):
    """
    ШИРОКАЯ 5-Я ДВЕРЬ УНИВЕРСАЛА OPEL ASTRA G CARAVAN (1998, фото 03!):
    - пивот Trunk_Pivot наверху у крыши (Y=-1.933, Z=1.425), управляется драйвером open_trunk;
    - широкая панель (Z=0.554..0.946) с глубокой трапециевидной нишей номера GG AG 198;
    - ЧЁРНАЯ накладка-ручка над нишей номера с личинкой замка и 2 плафонами подсветки;
    - 3D-эмблема Opel Blitz по центру под окном + 3D-шильдики ASTRA (слева) и 2.0 DTI 16V (справа);
    - открытый проём заднего окна с чёрным уплотнителем (БЕЗ стекла!), 3-й стоп-сигнал и задний дворник!
    """
    pv = Vector(S.PIVOT_TRUNK)
    piv_emp = make_empty("Trunk_Pivot", location=S.PIVOT_TRUNK, col=col, parent=root_parent, size=0.03)
    objs = []

    # 1. Нижняя металлическая панель 5-й двери (Z=0.554..0.948) с глубокой нишей номера!
    nx, nz_l = 28, 14
    grid_low = []
    for iz in range(nz_l):
        tz = iz / (nz_l - 1)
        z = 0.554 + tz * (0.948 - 0.554)
        x_lim = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            y = BS.eval_rear_face_y(x, z)
            # Глубокая трапециевидная ниша госномера Astra G Caravan (Z=0.614..0.778, фото 03!)
            if 0.614 < z < 0.778:
                t_rec = (z - 0.614) / (0.778 - 0.614)
                x_rec = 0.298 + 0.038 * t_rec
                if abs(x) < x_rec:
                    ef = min(1.0, (x_rec - abs(x)) / 0.022)
                    vf = min(1.0, min(z - 0.614, 0.778 - z) / 0.016)
                    y += 0.030 * ef * vf
            row.append(Vector((x, y, z)) - pv)
        grid_low.append(row)
    tg_low = create_mesh_object("Trunk_Lower_OuterSkin",
                                build_grid_bmesh(grid_low, flange_depth=0.036, flange_dir=(0, 1, 0)),
                                mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=None)
    add_subsurf(tg_low, 1, 2)
    objs.append(tg_low)

    # Внутренняя тёмно-серая обшивка 5-й двери + замок
    g_ti = [[p + Vector((0.0, 0.044, 0.0)) for p in row[2:-2:2]] for row in grid_low[1:-1:2]]
    objs.append(create_mesh_object("Trunk_Inner_TrimPanel", build_grid_bmesh(g_ti),
                                   mat_name="interior_grey_plastic", col=col, parent=piv_emp, smooth=True))
    objs.append(make_box("Trunk_Latch_Mechanism", size=(0.076, 0.040, 0.044),
                         location=Vector((0.0, -2.088, 0.582)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    # 2. Верхняя П-образная рама 5-й двери вокруг открытого проёма заднего окна (БЕЗ СТЕКЛА!)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_ts = []
        for iz in range(10):
            tz = iz / 9.0
            z = 0.944 + tz * (1.416 - 0.944)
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

    # Верхняя перекладина / козырёк 5-й двери (Z=1.354..1.425) + 3-й стоп-сигнал!
    g_sp = []
    for iz, (z_sp, dy_sp) in enumerate([(1.352, 0.0), (1.406, -0.018), (1.425, 0.014), (1.415, 0.050), (1.356, 0.036)]):
        x_lim = BS.eval_tailgate_width_x(min(z_sp, 1.42)) - S.PANEL_GAP
        row = []
        for ix in range(16):
            u = -1.0 + 2.0 * ix / 15.0
            x = u * x_lim
            y = BS.eval_rear_face_y(x, min(z_sp, 1.42)) + dy_sp
            z_cur = z_sp + 0.012 * (1.0 - u * u) if iz in (1, 2) else z_sp
            row.append(Vector((x, y, z_cur)) - pv)
        g_sp.append(row)
    objs.append(create_mesh_object("Trunk_Upper_Header", build_grid_bmesh(g_sp, closed_u=True),
                                   mat_name="paint_casablanca_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=48.0))
    objs.append(make_box("Trunk_Third_BrakeLight", size=(0.30, 0.016, 0.020),
                         location=Vector((0.0, BS.eval_rear_face_y(0.0, 1.396) - 0.012, 1.392)) - pv,
                         bevel=0.004, mat_name="badge_red", col=col, parent=piv_emp))

    # Чёрный уплотнитель открытого проёма заднего окна 5-й двери
    rw_pts = []
    for k in range(8):
        x = -0.46 + 0.92 * k / 7.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 0.952) + 0.004, 0.952)) - pv)
    for k in range(1, 7):
        t = k / 6.0
        z = 0.952 + t * (1.352 - 0.952)
        x = BS.eval_tailgate_width_x(z) - 0.072
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.004, z)) - pv)
    for k in range(1, 8):
        x = 0.44 - 0.88 * k / 7.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 1.352) + 0.004, 1.352)) - pv)
    for k in range(1, 6):
        t = k / 5.0
        z = 1.352 - t * (1.352 - 0.952)
        x = -(BS.eval_tailgate_width_x(z) - 0.072)
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.004, z)) - pv)
    objs.append(make_tube_along_points("Trunk_RearWindow_Seal", rw_pts, radius=0.0065, segments=8,
                                       samples=len(rw_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=piv_emp))

    # Задний дворник универсала (как на фото 03 — ось внизу окна справа-по-центру, щётка лежит влево!)
    y_rw_p = BS.eval_rear_face_y(0.0, 0.946)
    objs.append(make_cylinder("Trunk_Wiper_Spindle", radius=0.011, depth=0.022, segments=14,
                              axis="Y", location=Vector((0.02, y_rw_p - 0.008, 0.946)) - pv,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_tube_along_points(
        "Trunk_Wiper_Arm",
        [Vector((0.02, y_rw_p - 0.018, 0.946)) - pv, Vector((-0.32, y_rw_p - 0.018, 0.960)) - pv],
        radius=0.006, segments=8, samples=8, mat_name="trim_black_matte", col=col, parent=piv_emp
    ))
    objs.append(make_tube_along_points(
        "Trunk_Wiper_Blade",
        [Vector((-0.12, y_rw_p - 0.014, 0.953)) - pv, Vector((-0.40, y_rw_p - 0.014, 0.964)) - pv],
        radius=0.0065, segments=6, samples=6, mat_name="rubber_black", col=col, parent=piv_emp
    ))

    # Два газовых упора 5-й двери
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"Trunk_GasStrut_Body_{tag}", radius=0.0085, depth=0.22, segments=12,
                                  axis="Z", location=Vector((side * 0.512, -1.985, 1.23)) - pv,
                                  rotation=(-0.22, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Trunk_GasStrut_Rod_{tag}", radius=0.004, depth=0.18, segments=10,
                                  axis="Z", location=Vector((side * 0.512, -2.018, 1.08)) - pv,
                                  rotation=(-0.22, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))

    # 3. ШИРОКАЯ ЧЁРНАЯ НАКЛАДКА-РУЧКА НАД ГЛУБОКОЙ НИШЕЙ НОМЕРА (по заданию и фото 03!) + ЛИЧИНКА + ПЛАФОНЫ!
    y_bar = BS.eval_rear_face_y(0.0, 0.778) - 0.004
    objs.append(make_box("Trunk_Black_HandleBar", size=(0.625, 0.036, 0.036),
                         location=Vector((0.0, y_bar, 0.782)) - pv, bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    # Круглая хромированная кнопка-личинка замка по центру накладки-ручки (как на фото 03!)
    objs.append(make_cylinder("Trunk_Lock_Button", radius=0.012, depth=0.014, segments=18,
                              axis="Y", location=Vector((0.0, y_bar - 0.016, 0.782)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for x_lp, ltag in [(-0.145, "L"), (0.145, "R")]:
        objs.append(make_box(f"Trunk_PlateLight_Housing_{ltag}", size=(0.068, 0.020, 0.011),
                             location=Vector((x_lp, y_bar + 0.004, 0.764)) - pv, bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"Trunk_PlateLight_Lens_{ltag}", size=(0.056, 0.014, 0.005),
                             location=Vector((x_lp, y_bar + 0.004, 0.759)) - pv, bevel=0.001,
                             mat_name="glass_headlight", col=col, parent=piv_emp))

    # Задний госномер GG AG 198 в 4-сторонней рамке DriveSim.org
    z_pl_c = 0.688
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

    # 4. 3D-ЭМБЛЕМА OPEL BLITZ ПО ЦЕНТРУ 5-Й ДВЕРИ (фото 03!)
    z_em = 0.864
    y_em = BS.eval_rear_face_y(0.0, z_em) - 0.006
    dy_em = BS.eval_rear_face_y(0.0, z_em + 0.05) - BS.eval_rear_face_y(0.0, z_em - 0.05)
    tilt_em = -math.atan2(dy_em, 0.10)
    tem_piv = make_empty("Trunk_OpelBlitz_Pivot", location=Vector((0.0, y_em, z_em)) - pv,
                         rotation=(tilt_em, 0.0, 0.0), col=col, parent=piv_emp, size=0.02)
    objs.extend(build_opel_blitz_3d("Trunk_OpelBlitz", radius=0.044, depth=0.009,
                                    axis="Y", face_sign=-1, col=col, parent=tem_piv, backing=False))

    # 5. Настоящие 3D-шильдики ASTRA (слева) и 2.0 DTI 16V (справа) — по заданию!
    def make_3d_badge(bname, text_str, x_w, z_w, mat_nm, size=0.032):
        y_c = BS.eval_rear_face_y(x_w, z_w)
        dy_dx = (BS.eval_rear_face_y(x_w + 0.04, z_w) - BS.eval_rear_face_y(x_w - 0.04, z_w)) / 0.08
        dy_dz = (BS.eval_rear_face_y(x_w, z_w + 0.04) - BS.eval_rear_face_y(x_w, z_w - 0.04)) / 0.08
        fc = bpy.data.curves.new(bname + "_Curve", "FONT")
        fc.body = text_str
        fc.size = size
        fc.extrude = 0.0034
        fc.bevel_depth = 0.0006
        fc.align_x = "CENTER"
        fc.align_y = "CENTER"
        fo = bpy.data.objects.new(bname, fc)
        fo.location = Vector((x_w, y_c - 0.0085, z_w)) - pv
        fo.rotation_euler = (math.pi / 2.0 + math.atan(dy_dz), 0.0, math.atan(dy_dx))
        fo.data.materials.append(get_material(mat_nm))
        col.objects.link(fo)
        fo.parent = piv_emp
        return fo

    objs.append(make_3d_badge("Badge_ASTRA_3D", "ASTRA", -0.435, 0.855, "chrome", size=0.032))
    objs.append(make_3d_badge("Badge_20DTI_3D", "2.0 DTI 16V", 0.420, 0.855, "chrome", size=0.026))

    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает весь кузов Opel Astra G Caravan (1998) и 6 открываемых панелей, возвращает словарь пивотов."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=1.935,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.001, is_front=True,
                             col=col_body, parent=root_parent)
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=-0.925,
                             y_rear_limit=-1.908, is_front=False,
                             col=col_body, parent=root_parent)
        # Прозрачный овальный боковой повторитель поворотника на переднем крыле Astra G (фото 01!)
        y_rep, z_rep = 0.960, 0.675
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=False) + 0.003
        make_box(f"Side_Repeater_AstraG_{tag}", size=(0.010, 0.052, 0.022),
                 location=(side * x_rep, y_rep, z_rep), bevel=0.008,
                 mat_name="glass_headlight", col=col_body, parent=root_parent)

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
