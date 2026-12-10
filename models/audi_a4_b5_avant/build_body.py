# -*- coding: utf-8 -*-
"""
Построение Class-A кузова Audi A4 B5 (8D, 1999 Facelift) Avant (универсал PL45)
и всех 6 открываемых элементов (4 двери, капот, верхнепетлевая 5-я дверь Avant)
с заводскими зазорами (3.5 мм), непрерывной хромовой окантовкой всех 3 боковых окон,
сильно заваленной спортивной D-стойкой, утопленными ручками 1999 г., тонкими нижними
молдингами в цвет кузова, 3D-эмблемой 4 кольца Audi, шильдиками A4 / 1.9 TDI и
брендингом DriveSim.org.
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, add_subsurf, add_solidify, assign_planar_uv,
    set_smooth,
)
from materials import get_material


def _make_conformal_decal(name, grid_pts, u_vals, v_vals, mat_name, col, parent=None, flip_normal=False):
    """
    Строит тонкую конформную виниловую деколь по сетке точек (nu x nv) с точными явными UV
    и гарантированным направлением нормалей наружу (0 пересечений с ЛКП и 0 зеркалирования!).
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


def make_audi_rings_mesh(name, ring_radius=0.034, tube_radius=0.0044, spacing=None,
                         axis="Y", location=(0, 0, 0), rotation=(0, 0, 0),
                         curve_back=0.0, mat_name="mirror_chrome", col=None, parent=None):
    """
    Строит аутентичную объёмную 3D-эмблему Audi — 4 переплетённых хромированных кольца
    в виде единого гладкого меша (с опциональным изгибом по кривизне решётки/крышки).
    axis='Y': кольца лежат в плоскости XZ (решётка, 5-я дверь, руль).
    axis='X': кольца лежат в плоскости YZ (колпачки колёсных дисков).
    """
    if spacing is None:
        spacing = ring_radius * 1.44
    bm = bmesh.new()
    n_maj = 28
    n_min = 10
    for r_idx in range(4):
        c_lat = (r_idx - 1.5) * spacing
        rings_v = []
        for i in range(n_maj):
            a = 2.0 * math.pi * i / n_maj
            ca, sa = math.cos(a), math.sin(a)
            ring_row = []
            for j in range(n_min):
                b = 2.0 * math.pi * j / n_min
                cb, sb = math.cos(b), math.sin(b)
                rr = ring_radius + tube_radius * cb
                u_l = c_lat + rr * ca
                v_l = rr * sa
                w_l = tube_radius * sb * 0.85
                # Лёгкий плавный изгиб назад к краям (для решётки радиатора и 5-й двери)
                w_bend = -curve_back * (u_l * u_l)
                if axis == "Y":
                    pt = Vector((u_l, w_l + w_bend, v_l))
                else:
                    pt = Vector((w_l + w_bend, u_l, v_l))
                ring_row.append(bm.verts.new(pt))
            rings_v.append(ring_row)
        for i in range(n_maj):
            i2 = (i + 1) % n_maj
            for j in range(n_min):
                j2 = (j + 1) % n_min
                bm.faces.new((rings_v[i][j], rings_v[i2][j], rings_v[i2][j2], rings_v[i][j2]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=None,
                              location=location, rotation=rotation)


def _build_radial_fender(name, side, y_front_limit, y_rear_limit, is_front, col, parent=None):
    """
    Строит переднее или заднее крыло Audi A4 B5 Avant с чистой радиальной quad-топологией
    вокруг колёсной арки (ровные блики без заломов, точные швы с бамперами, дверями и оптикой).
    """
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    n_ang = 38
    n_rad = 8
    ang_start = math.radians(-14.0) if is_front else math.radians(15.0)
    ang_end = math.radians(165.0) if is_front else math.radians(194.0)
    z_bumper_seam = 0.546 if is_front else 0.554
    phi_seam_f = math.pi - math.asin((z_bumper_seam - z_ax) / r_arch)
    phi_seam_r = math.asin((z_bumper_seam - z_ax) / r_arch)
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_s = (BS.eval_z_belt(1.76) - z_ax) / _cz_s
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
                y0 = y_seam_arch_f + t_seg * (1.922 - y_seam_arch_f)
                z0 = z_bumper_seam
                if t_seg <= 0.50:
                    u_b = t_seg / 0.50
                    y_edge = y_belt_seam_f + u_b * (S.Y_FENDER_FRONT - y_belt_seam_f)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.50) / 0.50
                    z_top_hl = BS.eval_z_belt(S.Y_FENDER_FRONT)
                    z_edge = z_top_hl * (1.0 - u_v) + (z_bumper_seam + 0.002) * u_v
                    tz_hl = max(0.0, min(1.0, (z_edge - 0.546) / max(0.05, z_top_hl - 0.546)))
                    y_edge = 1.926 + 0.042 * (tz_hl ** 1.15)
            elif in_rear_corner:
                t_seg = (phi_seam_r - phi) / max(1e-4, phi_seam_r - ang_start)
                y0 = y_seam_arch_r + t_seg * (y_rear_limit + 0.004 - y_seam_arch_r)
                z0 = z_bumper_seam
                if t_seg <= 0.32:
                    u_b = t_seg / 0.32
                    y_edge = y_belt_seam_r + u_b * (y_rear_limit - y_belt_seam_r)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.32) / 0.68
                    z_top_tl = BS.eval_z_belt(y_rear_limit)
                    z_edge = z_top_tl * (1.0 - u_v) + (z_bumper_seam + 0.002) * u_v
                    y_edge = y_rear_limit
            else:
                y0 = y_ax + r_arch * cy
                z0 = max(BS.eval_z_bot(y0), z_ax + r_arch * cz)

                y_max_b = y_front_limit
                y_min_b = y_rear_limit

                s_max = 10.0
                if cy > 1e-4:
                    s_max = min(s_max, (y_max_b - y_ax) / cy)
                    if not is_front:
                        # Передний край заднего крыла повторяет дугу арки и вертикальный стык задней двери (Y_DOOR_R_REAR)!
                        s_door_arc = r_arch + 0.0115
                        s_door_vert = (S.Y_DOOR_R_REAR - 0.0015 - y_ax) / cy
                        s_max = min(s_max, max(s_door_arc, s_door_vert))
                elif cy < -1e-4:
                    s_max = min(s_max, (y_min_b - y_ax) / cy)
                if cz > 1e-4:
                    y_est = max(y_min_b, min(y_max_b, y_ax + s_max * cy))
                    zb_est = BS.eval_z_belt(y_est)
                    s_top = (zb_est - z_ax) / cz
                    if s_top > r_arch:
                        s_max = min(s_max, s_top)

                y_edge = max(y_min_b, min(y_max_b, y_ax + s_max * cy))
                z_bot_e = BS.eval_z_bot(y_edge)
                if is_front and cy > 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if is_front and y_edge < y_ax - r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.194)
                if (not is_front) and cy < 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if (not is_front) and y_edge > y_ax + r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.194)
                z_edge = max(z_bot_e, min(BS.eval_z_belt(y_edge), z_ax + s_max * cz))

                if is_front and y_edge > 1.90:
                    tz_hl = max(0.0, min(1.0, (z_edge - 0.546) / max(0.05, BS.eval_z_belt(S.Y_FENDER_FRONT) - 0.546)))
                    y_hl_cut = 1.926 + 0.042 * (tz_hl ** 1.15)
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
                    (is_front and y_p < S.Y_FENDER_FRONT - 0.003) or
                    ((not is_front) and y_p < S.Y_DOOR_R_REAR - 0.003 and y_p > y_rear_limit + 0.005)
                ):
                    z_p = BS.eval_z_belt(y_p)
                    x_p = BS.eval_x_belt(y_p)

            row.append(Vector((side * x_p, y_p, z_p)))
        grid.append(row)

    top_row_outer = grid[-1]
    top_row_inner = [Vector((side * (abs(p.x) - 0.022), p.y, p.z)) for p in top_row_outer]
    grid.append(top_row_inner)

    bm = build_grid_bmesh(grid, closed_u=False, closed_v=False)
    obj = create_mesh_object(name, bm, mat_name="paint_candy_white", col=col, parent=parent,
                             smooth=True, edge_split_deg=None)
    add_subsurf(obj, levels=1, render_levels=2)

    if is_front:
        # Верхняя полка переднего крыла (до шва капота)
        g_shelf = []
        y_s0, y_s1 = S.Y_DOOR_F_FRONT + 0.002, S.Y_FENDER_FRONT - 0.002
        n_sy = 16
        for iy in range(n_sy):
            y_p = y_s0 + (y_s1 - y_s0) * iy / (n_sy - 1)
            x_out = BS.eval_x_belt(y_p)
            z_out = BS.eval_z_belt(y_p)
            x_in = BS.eval_hood_seam_x(y_p) + S.PANEL_GAP
            z_in = BS.eval_hood_z(x_in, y_p)
            row_s = []
            for ix in range(5):
                u = ix / 4.0
                xx = x_out * (1.0 - u) + x_in * u
                zz = z_out * (1.0 - u) + z_in * u + 0.002 * math.sin(u * math.pi)
                row_s.append(Vector((side * xx, y_p, zz)))
            row_s.append(Vector((side * x_in, y_p, z_in - 0.024)))
            g_shelf.append(row_s)
        sh_obj = create_mesh_object(f"{name}_TopShelf", build_grid_bmesh(g_shelf),
                                    mat_name="paint_candy_white", col=col, parent=parent,
                                    smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_obj, levels=1, render_levels=1)

        # Короткий тонкий боковой молдинг на переднем крыле позади арки (в цвет кузова, фото 08 & 10!)
        g_fm = []
        for z_m, prot in [(0.372, -0.004), (0.376, 0.009), (0.402, 0.009), (0.406, -0.004)]:
            row_m = []
            for iy in range(6):
                yy = 0.838 + (0.940 - 0.838) * iy / 5.0
                xm = BS.eval_body_side_x(yy, z_m, include_wheel_flare=False) + prot
                row_m.append(Vector((side * xm, yy, z_m)))
            g_fm.append(row_m)
        create_mesh_object(f"{name}_LowerMolding", build_grid_bmesh(g_fm),
                           mat_name="paint_candy_white", col=col, parent=parent,
                           smooth=True, edge_split_deg=45.0)

    return obj


def _build_front_bumper(col, parent=None):
    """
    Чистый гладкий передний бампер Audi A4 B5 (1999 Facelift, фото 08 & 10):
    - единая гладкая белая скорлупа Candy White с лёгкой горизонтальной гранью (БЕЗ чёрных молдингов!);
    - 3-секционная нижняя матовая чёрная решётка воздухозаборника с 4 горизонтальными ламелями;
    - круглые утопленные противотуманные фары рестайлинга 1999 г. по внешним краям боковых решёток;
    - аккуратная матово-чёрная нижняя губа (спойлер) бампера;
    - две тонкие белые перемычки между трапециевидной решёткой Audi и цельными фарами Valeo.
    """
    objs = []
    n_s = 64

    def bumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.755 * math.sin(u * math.pi * 0.5))
            y = BS.eval_front_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_front_face_y(0.755, z)
            dz_f = z - S.TIRE_RADIUS
            y_arch_end = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.755 + 0.044 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Гладкая белая скорлупа переднего бампера Audi A4 B5 (1999 Facelift)
    z_levels_white = [0.214, 0.230, 0.326, 0.354, 0.415, 0.456, 0.502, 0.534, 0.544]
    grid_w = []
    for iz, z in enumerate(z_levels_white):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            # Чёткая деликатная горизонтальная грань бампера 1999 Facelift (Z=0.456, фото 08 & 10)
            if iz == 5:
                p.y += 0.004 * max(0.0, 1.0 - (abs(s) / 0.90) ** 2)
            # Глубокая ниша под 3-секционную нижнюю чёрную решётку (Z=0.230..0.326)
            if iz in (1, 2) and abs(p.x) < 0.68 and p.y > 1.92:
                p.y -= 0.044
            # Лёгкая полка под нижнюю хромовую губу трапеции решётки Audi
            if iz >= 7 and abs(p.x) < 0.285 and p.y > 2.04:
                k_gr = max(0.0, min(1.0, (0.285 - abs(p.x)) / 0.036))
                p.z = min(p.z, 0.530 + (p.z - 0.530) * (1.0 - k_gr))
                p.y -= 0.014 * k_gr
            row.append(p)
        grid_w.append(row)

    row_top_in = []
    for i, p in enumerate(grid_w[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.042 * max(0.0, 1.0 - (abs(s) / 0.85) ** 2) + 0.012
        row_top_in.append(Vector((p.x * (1.0 - 0.025 * (1.0 - abs(s))), p.y - fl, p.z)))
    grid_w.append(row_top_in)
    fb_obj = create_mesh_object("Front_Bumper_White", build_grid_bmesh(grid_w),
                                mat_name="paint_candy_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(fb_obj, levels=1, render_levels=1)
    objs.append(fb_obj)

    # 2. Тонкие наклонные белые перемычки между трапециевидной решёткой Audi и цельными фарами Valeo!
    for side, tag in [(-1, "L"), (1, "R")]:
        grid_br = []
        for iz in range(7):
            t = iz / 6.0
            row = []
            for ix in range(5):
                u = ix / 4.0
                x_in = side * (0.286 + 0.046 * t)
                x_out = side * (0.312 + 0.040 * t)
                xx = x_in * (1.0 - u) + x_out * u
                z_top_br = BS.eval_headlight_top_z(xx) + 0.001
                z = 0.536 * (1.0 - t) + z_top_br * t
                yy = BS.eval_front_face_y(xx, z) + 0.002
                row.append(Vector((xx, yy, z)))
            grid_br.append(row)
        br_o = create_mesh_object(f"Front_Bumper_Bridge_{tag}",
                                  build_grid_bmesh(grid_br, flange_depth=0.022, flange_dir=(0, -1, 0)),
                                  mat_name="paint_candy_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=45.0)
        add_subsurf(br_o, levels=1, render_levels=1)
        objs.append(br_o)

    # 3. Нижняя чёрная матовая губа переднего бампера (Z=0.160..0.220 — с нахлёстом в нижний фланец бампера!)
    z_levels_val = [0.160, 0.174, 0.194, 0.220]
    grid_v = []
    for iz, z in enumerate(z_levels_val):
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

    # 4. Нижняя 3-секционная чёрная решётка Audi A4 B5 1999 + круглые ПТФ по внешним краям (фото 08 & 10!)
    g_bg = []
    for z in [0.226, 0.326]:
        row = []
        for i in range(36):
            s = -0.52 + 1.04 * i / 35.0
            p = bumper_pt(s, z)
            p.y -= 0.032
            row.append(p)
        g_bg.append(row)
    objs.append(create_mesh_object("Front_Lower_Intake_Backing", build_grid_bmesh(g_bg),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    for z_lip, ltag in [(0.326, "Top"), (0.228, "Bot")]:
        g_lp = []
        for dy_l in [-0.007, -0.033]:
            row = []
            for i in range(32):
                s = -0.51 + 1.02 * i / 31.0
                p = bumper_pt(s, z_lip)
                p.y += dy_l
                row.append(p)
            g_lp.append(row)
        objs.append(create_mesh_object(f"Front_Lower_Intake_Lip_{ltag}", build_grid_bmesh(g_lp),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Горизонтальные ламели: широкая центральная + боковые решётки (останавливаются строго до круглых ПТФ!)
    slat_ranges = [
        ("Center", -0.232,  0.232, 18),
        ("SideL",  -0.314, -0.258,  6),
        ("SideR",   0.258,  0.314,  6),
    ]
    for sec_tag, s0, s1, n_pts in slat_ranges:
        for il, z_lam in enumerate([0.246, 0.266, 0.286, 0.306]):
            g_lam = []
            for dz, dy in [(-0.0030, -0.031), (-0.0030, -0.011), (0.0030, -0.011), (0.0030, -0.031)]:
                row = []
                for i in range(n_pts):
                    s = s0 + (s1 - s0) * i / (n_pts - 1)
                    p = bumper_pt(s, z_lam + dz)
                    p.y += dy
                    row.append(p)
                g_lam.append(row)
            objs.append(create_mesh_object(f"Front_Lower_Slat_{sec_tag}_{il+1}", build_grid_bmesh(g_lam, closed_u=True),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # Две аккуратные белые стойки-разделители между центральной и боковыми нижними решётками
    for side, tag in [(-1, "L"), (1, "R")]:
        g_div = []
        for iz in range(5):
            z = 0.228 + 0.098 * iz / 4.0
            row = []
            for ds in [-0.010, 0.010]:
                p = bumper_pt(side * 0.245 + ds, z)
                p.y -= 0.005
                row.append(p)
            g_div.append(row)
        objs.append(create_mesh_object(f"Front_Lower_Divider_{tag}",
                                       build_grid_bmesh(g_div, flange_depth=0.025, flange_dir=(0, -1, 0)),
                                       mat_name="paint_candy_white", col=col, parent=parent, smooth=True))

    # Круглые утопленные ПТФ рестайлинга Audi A4 B5 1999 г. по внешним углам нижних решёток (фото 08 & 10!)
    for side, tag in [(-1, "L"), (1, "R")]:
        xf = side * 0.598
        zf = 0.276
        yf = BS.eval_front_face_y(xf, zf) - 0.013
        objs.append(make_hollow_cylinder(f"Front_FogLight_Bezel_{tag}", r_outer=0.046, r_inner=0.033,
                                         depth=0.044, segments=28, axis="Y",
                                         location=(xf, yf - 0.008, zf), rotation=(0.0, 0.0, -side * 0.26),
                                         mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_FogLight_Reflector_{tag}", radius=0.032, depth=0.016,
                                  segments=24, axis="Y", location=(xf, yf - 0.010, zf),
                                  rotation=(0.0, 0.0, -side * 0.26),
                                  mat_name="mirror_chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_FogLight_Bulb_{tag}", radius=0.0085, depth=0.014,
                                  segments=16, axis="Y", location=(xf, yf - 0.002, zf),
                                  rotation=(0.0, 0.0, -side * 0.26),
                                  mat_name="chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_FogLight_Lens_{tag}", radius=0.033, depth=0.005,
                                  segments=24, axis="Y", location=(xf, yf + 0.009, zf),
                                  rotation=(0.0, 0.0, -side * 0.26),
                                  mat_name="glass_headlight", col=col, parent=parent))

    return objs


def _build_rear_bumper(col, parent=None):
    """
    Чистый гладкий задний бампер Audi A4 B5 Avant (фото 09):
    - цельная гладкая белая скорлупа Candy White с верхней ступенькой погрузки под 5-й дверью;
    - нижняя текстурированная матово-чёрная юбка с вырезом слева под двойной выхлоп TDI;
    - крупная конформная виниловая надпись DriveSim.org по центру!
    """
    objs = []
    n_s = 64

    def rbumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.755 * math.sin(u * math.pi * 0.5))
            y = BS.eval_rear_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_rear_face_y(0.755, z)
            dz_r = z - S.TIRE_RADIUS
            y_arch_end = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.755 + 0.044 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Гладкий белый задний бампер Audi A4 B5 Avant (Z=0.282..0.553)
    z_levels = [0.282, 0.335, 0.405, 0.465, 0.514, 0.545, 0.553]
    grid_rb = []
    for iz, z in enumerate(z_levels):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            row.append(rbumper_pt(s, z))
        grid_rb.append(row)
    shelf = []
    for i, p in enumerate(grid_rb[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.056 * max(0.0, 1.0 - (abs(s) / 0.80) ** 2) + 0.012
        shelf.append(Vector((p.x * (1.0 - 0.03 * (1.0 - abs(s))), p.y + fl, 0.553)))
    grid_rb.append(shelf)
    rb_obj = create_mesh_object("Rear_Bumper_White", build_grid_bmesh(grid_rb),
                                mat_name="paint_candy_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(rb_obj, levels=1, render_levels=1)
    objs.append(rb_obj)

    # 2. Нижняя чёрная текстурированная юбка (Z=0.212..0.281) с аккуратной выемкой слева под двойной TDI-выхлоп!
    z_val = [0.212, 0.236, 0.260, 0.281]
    grid_rv = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, z)
            if iz == 0:
                p.y += 0.035 * max(0.0, 1.0 - abs(s))
                p.x *= 0.97
            # Плавная арка выреза юбки под двойные дизельные трубы слева (x ≈ -0.46)
            if iz <= 2 and -0.555 < p.x < -0.365:
                k_ex = math.sin(((p.x - (-0.555)) / 0.190) * math.pi)
                p.z += 0.042 * k_ex * (1.0 - iz * 0.35)
            row.append(p)
        grid_rv.append(row)
    objs.append(create_mesh_object("Rear_Bumper_Lower_Valance", build_grid_bmesh(grid_rv),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 3. Крупная конформная виниловая надпись "DriveSim.org" по центру гладкого заднего бампера!
    nu_d, nv_d = 18, 6
    u_vals_rb = [k / (nu_d - 1) for k in range(nu_d)]
    v_vals_rb = [k / (nv_d - 1) for k in range(nv_d)]
    g_dec_rb = []
    for v in v_vals_rb:
        zz = 0.340 + v * (0.470 - 0.340)
        row = []
        for u in u_vals_rb:
            xx = -0.44 + u * 0.88
            yy = BS.eval_rear_face_y(xx, zz) - 0.0028
            row.append(Vector((xx, yy, zz)))
        g_dec_rb.append(row)
    objs.append(_make_conformal_decal("Rear_Bumper_Decal_DriveSim", g_dec_rb, u_vals_rb, v_vals_rb,
                                      "decal_drivesim", col=col, parent=parent, flip_normal=False))

    return objs


def _build_roof_pillars_sills_jambs(col, parent=None):
    """
    Строит длинную крышу универсала Audi A4 B5 Avant (до Y=-1.905, с компактным открытым люком),
    пороги, стойки A/B/C и сильно заваленную спортивную D-стойку Avant, непрерывную ХРОМОВУЮ
    окантовку вокруг 3-го бокового окна багажника (фото 08 & 09!), дверные проёмы, уплотнители,
    проём 5-й двери Avant и прямоугольный лючок бензобака!
    """
    objs = []

    # 1. Крыша Avant (4 патча вокруг компактного открытого люка X in [-0.34, 0.34], Y in [-0.34, 0.04], до Y=-1.905!)
    def make_roof_patch(name, x0, x1, y0, y1, nx=12, ny=10):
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
                z = BS.eval_roof_z(x, y)
                row.append(Vector((x, y, z)))
            grid.append(row)
        return create_mesh_object(name, build_grid_bmesh(grid, flange_depth=0.010, flange_dir=(0, 0, -1)),
                                  mat_name="paint_candy_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)

    objs.append(make_roof_patch("Roof_Front_Header", -0.58,  0.58,  0.042,  S.Y_WINDSHIELD_TOP, nx=20, ny=6))
    objs.append(make_roof_patch("Roof_Rear_Avant",   -0.58,  0.58,  S.Y_TAILGATE_TOP, -0.342, nx=20, ny=22))
    objs.append(make_roof_patch("Roof_Side_Strip_L", -0.58, -0.342, -0.340, 0.040, nx=6, ny=10))
    objs.append(make_roof_patch("Roof_Side_Strip_R",  0.342,  0.58, -0.340, 0.040, nx=6, ny=10))

    sun_pts = [
        (-0.334,  0.034, BS.eval_roof_z(-0.334,  0.034) - 0.005),
        ( 0.000,  0.034, BS.eval_roof_z( 0.000,  0.034) - 0.005),
        ( 0.334,  0.034, BS.eval_roof_z( 0.334,  0.034) - 0.005),
        ( 0.334, -0.150, BS.eval_roof_z( 0.334, -0.150) - 0.005),
        ( 0.334, -0.334, BS.eval_roof_z( 0.334, -0.334) - 0.005),
        ( 0.000, -0.334, BS.eval_roof_z( 0.000, -0.334) - 0.005),
        (-0.334, -0.334, BS.eval_roof_z(-0.334, -0.334) - 0.005),
        (-0.334, -0.150, BS.eval_roof_z(-0.334, -0.150) - 0.005),
    ]
    objs.append(make_tube_along_points("Sunroof_Opening_Seal", sun_pts, radius=0.005, segments=8,
                                       samples=48, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Пороги, стойки A/B/C/D универсала Avant, непрерывный ХРОМ вокруг 3-го окна и проёмы дверей!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Наружный окрашенный порог (Z=0.194..0.248)
        g_sill = []
        for iz, (z, x_in) in enumerate([
            (0.194, 0.002), (0.220, 0.000), (0.248, 0.000),
            (0.249, 0.055), (0.236, 0.115), (0.226, 0.145)
        ]):
            row = []
            for iy in range(24):
                y = -0.955 + (0.955 - (-0.955)) * iy / 23.0
                x = BS.eval_body_side_x(y, min(z, 0.248), include_wheel_flare=False) - x_in
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        objs.append(create_mesh_object(f"Body_Sill_{tag}", build_grid_bmesh(g_sill),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        # Нижняя чёрная накладка порога (Z=0.160..0.193)
        g_bsk = []
        for z, dx in [(0.160, 0.058), (0.166, 0.008), (0.193, 0.001)]:
            row = []
            for iy in range(20):
                y = -0.952 + (0.952 - (-0.952)) * iy / 19.0
                x = BS.eval_body_side_x(y, max(z, 0.165), include_wheel_flare=False) - dx
                row.append(Vector((side * x, y, z)))
            g_bsk.append(row)
        objs.append(create_mesh_object(f"Sill_Black_Skirt_{tag}", build_grid_bmesh(g_bsk),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Металлические порожки Audi (плотно на верхней полке Body_Sill!)
        for y_sc, ln, dtag in [(0.33, 0.54, "Front"), (-0.56, 0.40, "Rear")]:
            objs.append(make_box(f"Door_Scuff_Plate_{dtag}_{tag}", size=(0.048, ln, 0.006),
                                 location=(side * 0.758, y_sc, 0.250), bevel=0.001,
                                 mat_name="audi_brushed_alu", col=col, parent=parent))

        # 3. Непрерывная силовая дуга крыши + стойка A (от основания лобового Y=0.835 до самого края 5-й двери Y=-1.912!)
        n_arc = 42
        g_frame = []
        sec_offsets = [
            (-0.002,  0.000),
            ( 0.005, -0.017),
            (-0.022, -0.018),
            (-0.048, -0.020),
            (-0.048, -0.004),
        ]
        for so_x, so_z in sec_offsets:
            row = []
            for k in range(n_arc):
                y = S.Y_COWL - (S.Y_COWL - (-1.912)) * k / (n_arc - 1)
                xr, zr, _ = BS.eval_greenhouse_rail(y)
                px = side * (xr + so_x)
                pz = max(BS.eval_z_belt(y) - 0.002, zr + so_z)
                row.append(Vector((px, y, pz)))
            g_frame.append(row)
        objs.append(create_mesh_object(f"Body_CantRail_PillarA_{tag}",
                                       build_grid_bmesh(g_frame, closed_u=True),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # 4. Стойка C универсала Avant (разделяет заднюю дверь Y=-1.145 и 3-е окно багажника Y=-1.218!)
        # Наклон чуть вперёд к крыше, поверх — глянцевая чёрная накладка (точно как на фото 09!)
        g_cp = []
        for iz in range(10):
            tz = iz / 9.0
            y_fc = S.Y_DOOR_R_REAR * (1.0 - tz) + (-1.115) * tz
            y_rc = S.Y_C_PILLAR_REAR * (1.0 - tz) + (-1.186) * tz
            _, zr_f, _ = BS.eval_greenhouse_rail(y_fc)
            z0 = (BS.eval_z_belt(y_fc) + 0.002) * (1.0 - tz) + (zr_f - 0.018) * tz
            _, zr_r, _ = BS.eval_greenhouse_rail(y_rc)
            z1 = (BS.eval_z_belt(y_rc) + 0.002) * (1.0 - tz) + (zr_r - 0.018) * tz
            row = []
            for iy in range(6):
                ty = iy / 5.0
                yy = y_fc * (1.0 - ty) + y_rc * ty
                zz = z0 * (1.0 - ty) + z1 * ty
                xx = BS.eval_greenhouse_side_x(yy, zz) - 0.003
                row.append(Vector((side * xx, yy, zz)))
            g_cp.append(row)
        objs.append(create_mesh_object(f"Body_Pillar_C_Avant_{tag}",
                                       build_grid_bmesh(g_cp, flange_depth=0.036, flange_dir=(-side, 0, 0)),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=48.0))
        # Чёрная глянцевая внешняя накладка C-стойки (визуально объединяет 2-е и 3-е окно внутри единого хрома!)
        g_cgl = []
        for iz in range(8):
            tz = iz / 7.0
            yc = -1.182 * (1.0 - tz) + (-1.150) * tz
            _, zrt, _ = BS.eval_greenhouse_rail(yc)
            zz = (BS.eval_z_belt(yc) + 0.008) * (1.0 - tz) + (zrt - 0.022) * tz
            xx = BS.eval_greenhouse_side_x(yc, zz) + 0.001
            g_cgl.append([
                Vector((side * xx, yc + 0.037, zz)),
                Vector((side * xx, yc - 0.037, zz)),
                Vector((side * (xx - 0.006), yc - 0.037, zz)),
                Vector((side * (xx - 0.006), yc + 0.037, zz)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_GlossTrim_{tag}",
                                       build_grid_bmesh(g_cgl, closed_v=True),
                                       mat_name="gloss_black", col=col, parent=parent, smooth=False))

        # 5. ФИРМЕННАЯ СИЛЬНО ЗАВАЛЕННАЯ СПОРТИВНАЯ D-СТОЙКА AUDI A4 B5 AVANT (фото 08 & 09)!
        # От задней кромки 3-го окна (-1.960 внизу -> -1.785 вверху) до заднего угла кузова у 5-й двери (-2.075 -> -1.912)!
        g_dp = []
        for iz in range(14):
            tz = iz / 13.0
            y_fd = S.Y_QWIN_REAR_BOT * (1.0 - tz) + S.Y_QWIN_REAR_TOP * tz
            y_rd = S.Y_QUARTER_REAR * (1.0 - tz) + (-1.912) * tz
            _, zr_f, _ = BS.eval_greenhouse_rail(y_fd)
            z0 = (BS.eval_z_belt(y_fd) + 0.001) * (1.0 - tz) + (zr_f - 0.015) * tz
            _, zr_r, _ = BS.eval_greenhouse_rail(y_rd)
            z1 = (BS.eval_z_belt(y_rd) + 0.001) * (1.0 - tz) + (zr_r - 0.015) * tz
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

        # Задняя закруглённая угловая грань D-стойки (плавный стык от боковины D-стойки к проёму 5-й двери!)
        g_dwrap = []
        for iz in range(12):
            tz = iz / 11.0
            y_rd = S.Y_QUARTER_REAR * (1.0 - tz) + (-1.912) * tz
            _, zr_r, _ = BS.eval_greenhouse_rail(y_rd)
            zz = (BS.eval_z_belt(y_rd) + 0.001) * (1.0 - tz) + (zr_r - 0.014) * tz
            x_side_d = BS.eval_greenhouse_side_x(y_rd, zz)
            x_tg = BS.eval_tailgate_width_x(zz) + 0.002
            y_tg = BS.eval_rear_face_y(x_tg, zz)
            row = []
            for ix in range(6):
                u = ix / 5.0
                xx = x_side_d * (1.0 - u) + x_tg * u
                yy = y_rd * (1.0 - u ** 1.35) + y_tg * (u ** 1.35)
                row.append(Vector((side * xx, yy, zz)))
            g_dwrap.append(row)
        objs.append(create_mesh_object(f"Body_Pillar_D_RearCorner_{tag}",
                                       build_grid_bmesh(g_dwrap, flange_depth=0.032, flange_dir=(0, 1, 0)),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # 6. НЕПРЕРЫВНЫЙ ХРОМОВЫЙ КОНТУР 3-ГО ОКНА БАГАЖНИКА AVANT + ЧЁРНЫЙ УПЛОТНИТЕЛЬ (фото 08 & 09!)
        # Идёт единой плоской хромовой лентой (10 мм x 4 мм):
        # верхняя кромка от C-стойки -> закруглённый угол на заваленной D-стойке -> вниз по D-стойке ->
        # вперёд по поясной линии до стыка с хромом задней двери!
        q_outer = []
        q_inner = []
        # Верхняя дуга вдоль крыши от Y=-1.145 до Y=-1.785
        for k in range(14):
            t = k / 13.0
            yy = -1.145 * (1.0 - t) + S.Y_QWIN_REAR_TOP * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            q_outer.append((yy, zrt - 0.017))
            q_inner.append((yy, zrt - 0.028))
        # Задняя сильно наклонённая грань вдоль D-стойки от верха (-1.785) вниз к поясной линии (-1.960)
        for k in range(1, 12):
            t = k / 11.0
            yy = S.Y_QWIN_REAR_TOP * (1.0 - t) + S.Y_QWIN_REAR_BOT * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zb = BS.eval_z_belt(yy)
            zo = (zrt - 0.018) * (1.0 - t) + (zb + 0.002) * t
            q_outer.append((yy, zo))
            q_inner.append((yy + 0.012, max(zb + 0.013, zo - 0.004)))
        # Нижняя прямая подоконная хромовая лента вперёд от -1.960 до -1.145!
        for k in range(1, 14):
            t = k / 13.0
            yy = S.Y_QWIN_REAR_BOT * (1.0 - t) + (-1.145) * t
            zb = BS.eval_z_belt(yy)
            q_outer.append((yy, zb + 0.002))
            q_inner.append((yy, zb + 0.013))

        g_qchr = []
        for (yo, zo), (yi, zi) in zip(q_outer, q_inner):
            xo = BS.eval_greenhouse_side_x(yo, zo) - 0.001
            xi = BS.eval_greenhouse_side_x(yi, zi) - 0.001
            g_qchr.append([
                Vector((side * (xo + 0.0005), yo, zo)),
                Vector((side * (xo + 0.0045), yo, zo)),
                Vector((side * (xi + 0.0045), yi, zi)),
                Vector((side * (xi + 0.0005), yi, zi)),
            ])
        objs.append(create_mesh_object(f"QuarterWindow_ChromeSurround_{tag}",
                                       build_grid_bmesh(g_qchr, closed_v=True),
                                       mat_name="chrome", col=col, parent=parent,
                                       smooth=True, edge_split_deg=40.0))

        # Чёрный резиновый периметральный уплотнитель открытого 3-го окна (БЕЗ стекла — прямой вид в багажник Avant!)
        q_seal = []
        for k in range(8):
            t = k / 7.0
            yy = S.Y_C_PILLAR_REAR * (1.0 - t) + S.Y_QWIN_REAR_BOT * t
            zz = BS.eval_z_belt(yy) + 0.013
            q_seal.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.004), yy, zz)))
        for k in range(1, 7):
            t = k / 6.0
            yy = S.Y_QWIN_REAR_BOT * (1.0 - t) + S.Y_QWIN_REAR_TOP * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = (BS.eval_z_belt(yy) + 0.013) * (1.0 - t) + (zrt - 0.028) * t
            q_seal.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.004), yy, zz)))
        for k in range(1, 8):
            t = k / 7.0
            yy = S.Y_QWIN_REAR_TOP * (1.0 - t) + (-1.186) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = zrt - 0.028
            q_seal.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.004), yy, zz)))
        for k in range(1, 6):
            t = k / 5.0
            yy = -1.186 * (1.0 - t) + S.Y_C_PILLAR_REAR * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = (zrt - 0.028) * (1.0 - t) + (BS.eval_z_belt(yy) + 0.013) * t
            q_seal.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.004), yy, zz)))
        objs.append(make_tube_along_points(f"QuarterWindow_Opening_Seal_{tag}", q_seal,
                                           radius=0.0068, segments=8, samples=len(q_seal), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # 7. Нижние силовые стойки дверных проёмов A, B, C + уплотнители + ответные скобы замков!
        objs.append(make_box(f"Body_Pillar_A_Lower_Jamb_{tag}", size=(0.092, 0.092, 0.62),
                             location=(side * 0.762, S.Y_DOOR_F_FRONT + 0.015, 0.568), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Body_Pillar_B_Lower_{tag}", size=(0.090, 0.132, 0.65),
                             location=(side * 0.760, S.Y_B_PILLAR, 0.578), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        g_bp = []
        for iz in range(8):
            t = iz / 7.0
            z = 0.892 + t * (1.360 - 0.892)
            x_out = BS.eval_greenhouse_side_x(S.Y_B_PILLAR, z) - 0.008
            g_bp.append([
                Vector((side * x_out, S.Y_B_PILLAR + 0.050, z)),
                Vector((side * x_out, S.Y_B_PILLAR - 0.050, z)),
                Vector((side * (x_out - 0.065), S.Y_B_PILLAR - 0.046, z)),
                Vector((side * (x_out - 0.065), S.Y_B_PILLAR + 0.046, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_B_Upper_{tag}", build_grid_bmesh(g_bp, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent, smooth=False))

        g_cj = []
        for k in range(11):
            ang = math.radians(5 + 61.0 * k / 10.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = max(0.248, min(0.915, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
            x_o = BS.eval_body_side_x(y_j, z_j) - 0.012
            g_cj.append([
                Vector((side * x_o, y_j, z_j)),
                Vector((side * (x_o - 0.082), y_j, z_j)),
                Vector((side * (x_o - 0.082), y_j - 0.052, z_j)),
                Vector((side * x_o, y_j - 0.052, z_j)),
            ])
        for k in range(1, 5):
            t_v = k / 4.0
            y_j = S.Y_DOOR_R_REAR
            z_j = 0.648 * (1.0 - t_v) + BS.eval_z_belt(y_j) * t_v
            x_o = BS.eval_body_side_x(y_j, z_j) - 0.012
            g_cj.append([
                Vector((side * x_o, y_j, z_j)),
                Vector((side * (x_o - 0.082), y_j, z_j)),
                Vector((side * (x_o - 0.082), y_j - 0.052, z_j)),
                Vector((side * x_o, y_j - 0.052, z_j)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_Lower_Jamb_{tag}",
                                       build_grid_bmesh(g_cj, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Уплотнители переднего и заднего дверных проёмов (плотно по металлическим фланцам!)
        f_seal_pts = []
        y_a_in = S.Y_DOOR_F_FRONT - 0.025
        y_b_f = S.Y_B_PILLAR + 0.066
        for k in range(9):
            y_p = y_b_f + (y_a_in - y_b_f) * k / 8.0
            x_p = BS.eval_body_side_x(y_p, 0.248, include_wheel_flare=False) - 0.056
            f_seal_pts.append(Vector((side * x_p, y_p, 0.254)))
        z_a_base = BS.eval_z_belt(y_a_in)
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.254 * (1.0 - t) + z_a_base * t
            x_p = BS.eval_body_side_x(y_a_in, z_p, include_wheel_flare=False) - 0.052
            f_seal_pts.append(Vector((side * x_p, y_a_in, z_p)))
        y_bf_up = S.Y_B_PILLAR + 0.050
        for k in range(1, 17):
            t = k / 16.0
            y_p = y_a_in * (1.0 - t) + y_bf_up * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            f_seal_pts.append(Vector((side * (xr - 0.036), y_p, max(BS.eval_z_belt(y_p), zr - 0.020))))
        _, zr_bf, _ = BS.eval_greenhouse_rail(y_bf_up)
        for k in range(1, 8):
            t = k / 7.0
            z_p = (zr_bf - 0.020) * (1.0 - t) + 0.892 * t
            x_p = BS.eval_greenhouse_side_x(y_bf_up, z_p) - 0.038
            f_seal_pts.append(Vector((side * x_p, y_bf_up, z_p)))
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.892 * (1.0 - t) + 0.254 * t
            x_p = BS.eval_body_side_x(y_b_f, z_p, include_wheel_flare=False) - 0.056
            f_seal_pts.append(Vector((side * x_p, y_b_f, z_p)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_seal_pts,
                                           radius=0.0065, segments=8, samples=len(f_seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        r_seal_pts = []
        y_b_r = S.Y_B_PILLAR - 0.066
        y_br_up = S.Y_B_PILLAR - 0.050
        for k in range(7):
            t = k / 6.0
            z_p = 0.254 * (1.0 - t) + 0.892 * t
            x_p = BS.eval_body_side_x(y_b_r, z_p, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_p, y_b_r, z_p)))
        _, zr_br, _ = BS.eval_greenhouse_rail(y_br_up)
        for k in range(1, 8):
            t = k / 7.0
            z_p = 0.892 * (1.0 - t) + (zr_br - 0.020) * t
            x_p = BS.eval_greenhouse_side_x(y_br_up, z_p) - 0.038
            r_seal_pts.append(Vector((side * x_p, y_br_up, z_p)))
        y_c_top = -1.115
        for k in range(1, 13):
            t = k / 12.0
            y_p = y_br_up * (1.0 - t) + y_c_top * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            r_seal_pts.append(Vector((side * (xr - 0.036), y_p, zr - 0.020)))
        _, zr_ct, _ = BS.eval_greenhouse_rail(y_c_top)
        for k in range(1, 10):
            t = k / 9.0
            y_p = y_c_top * (1.0 - t) + S.Y_DOOR_R_REAR * t
            z_p = (zr_ct - 0.020) * (1.0 - t) + (BS.eval_z_belt(y_p) + 0.002) * t
            x_p = BS.eval_greenhouse_side_x(y_p, z_p) - 0.036
            r_seal_pts.append(Vector((side * x_p, y_p, z_p)))
        for k in range(1, 5):
            t_v = k / 4.0
            z_j = BS.eval_z_belt(S.Y_DOOR_R_REAR) * (1.0 - t_v) + 0.648 * t_v
            x_j = BS.eval_body_side_x(S.Y_DOOR_R_REAR, z_j, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_j, S.Y_DOOR_R_REAR, z_j)))
        for k in range(1, 10):
            ang = math.radians(66.0 - 61.0 * k / 9.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = max(0.254, min(0.915, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
            x_j = BS.eval_body_side_x(y_j, z_j, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_j, y_j, z_j)))
        y_arch_bot = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(math.radians(5.0))
        for k in range(1, 8):
            t = k / 7.0
            y_p = y_arch_bot * (1.0 - t) + y_b_r * t
            x_p = BS.eval_body_side_x(y_p, 0.248, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_p, y_p, 0.254)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Rear_{tag}", r_seal_pts,
                                           radius=0.0065, segments=8, samples=len(r_seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Ответные скобы замков дверей (задняя строго на стойке Body_Pillar_C_Lower_Jamb!)
        for (ys, zs, dtag) in [(S.Y_B_PILLAR + 0.054, 0.655, "Front"), (S.Y_DOOR_R_REAR - 0.018, 0.710, "Rear")]:
            objs.append(make_box(f"Door_Striker_Plate_{dtag}_{tag}", size=(0.008, 0.044, 0.066),
                                 location=(side * 0.798, ys, zs), bevel=0.002,
                                 mat_name="machined_steel", col=col, parent=parent))
            objs.append(make_box(f"Door_Striker_Loop_{dtag}_{tag}", size=(0.022, 0.010, 0.028),
                                 location=(side * 0.810, ys, zs), bevel=0.003,
                                 mat_name="chrome", col=col, parent=parent))

        # Вертикальная внутренняя стенка-водосток между вертикальным фонарём и проёмом 5-й двери Avant!
        g_vgut = []
        for iz in range(10):
            tz = iz / 9.0
            z_g = 0.560 * (1.0 - tz) + 0.916 * tz
            x_fl = BS.eval_tailgate_width_x(z_g) - 0.018
            x_tl = BS.eval_tailgate_width_x(z_g) + 0.006
            y_tl_front = BS.eval_rear_face_y(x_tl, z_g) + 0.048
            y_seal = BS.eval_rear_face_y(x_fl, z_g) + 0.030
            g_vgut.append([
                Vector((side * (x_tl + 0.010), y_tl_front, z_g)),
                Vector((side * (x_fl + 0.018), y_tl_front, z_g)),
                Vector((side * (x_fl + 0.010), y_seal + 0.014, z_g)),
                Vector((side * x_fl,           y_seal, z_g)),
                Vector((side * (x_fl - 0.014), y_seal + 0.022, z_g)),
            ])
        objs.append(create_mesh_object(f"Tailgate_Side_FlangeWall_{tag}", build_grid_bmesh(g_vgut),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

    # 8. Проём 5-й двери универсала Audi A4 B5 Avant (водосток, уплотнитель, порог погрузки, скоба замка)
    tg_seal = []
    for k in range(9):
        x = -0.495 + 0.990 * k / 8.0
        tg_seal.append(Vector((x, S.Y_TAILGATE_TOP - 0.008, BS.eval_roof_z(x, S.Y_TAILGATE_TOP) - 0.016)))
    for k in range(1, 10):
        t = k / 9.0
        z = 1.368 * (1.0 - t) + 0.566 * t
        x = BS.eval_tailgate_width_x(z) - 0.022
        y = BS.eval_rear_face_y(x, z) + 0.032
        tg_seal.append(Vector((x, y, z)))
    for k in range(1, 9):
        x = 0.538 - 1.076 * k / 8.0
        tg_seal.append(Vector((x, BS.eval_rear_face_y(x, 0.566) + 0.032, 0.566)))
    for k in range(1, 9):
        t = k / 9.0
        z = 0.566 * (1.0 - t) + 1.368 * t
        x = -(BS.eval_tailgate_width_x(z) - 0.022)
        y = BS.eval_rear_face_y(x, z) + 0.032
        tg_seal.append(Vector((x, y, z)))
    objs.append(make_tube_along_points("Tailgate_Opening_Seal", tg_seal, radius=0.0072, segments=8,
                                       samples=len(tg_seal), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    objs.append(make_box("Trunk_Rear_Valance_Panel", size=(1.10, 0.048, 0.25),
                         location=(0.0, -2.145, 0.422), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Trunk_Sill_Trim_Black", size=(1.02, 0.054, 0.018),
                         location=(0.0, -2.114, 0.554), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Trunk_Lock_Striker", size=(0.042, 0.018, 0.026),
                         location=(0.0, -2.165, 0.574), bevel=0.003,
                         mat_name="machined_steel", col=col, parent=parent))

    # 9. Прямоугольный лючок бензобака Audi A4 B5 на правом заднем крыле (скруглённый прямоугольник!)
    y_fuel, z_fuel = -1.675, 0.768
    x_fuel = BS.eval_body_side_x(y_fuel, z_fuel, include_wheel_flare=False) + 0.0025
    objs.append(make_box("Fuel_Filler_Flap_Rect_R", size=(0.008, 0.148, 0.118),
                         location=(x_fuel, y_fuel, z_fuel), bevel=0.004,
                         mat_name="paint_candy_white", col=col, parent=parent))
    objs.append(make_box("Fuel_Filler_Pocket_R", size=(0.062, 0.136, 0.106),
                         location=(x_fuel - 0.036, y_fuel, z_fuel), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Cap_Diesel", radius=0.028, depth=0.046, segments=20,
                              axis="X", location=(x_fuel - 0.032, y_fuel, z_fuel), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=parent))

    return objs


# ============================================================================
# 6 ОТКРЫВАЕМЫХ ЭЛЕМЕНТОВ КУЗОВА (4 ДВЕРИ + КАПОТ + ВЕРХНЕПЕТЛЕВАЯ 5-Я ДВЕРЬ AVANT!)
# ============================================================================

def _build_side_door(side, is_front, col, root_parent):
    """
    Строит одну из 4 дверей Audi A4 B5 (1999 Facelift) Avant:
    - наружная филёнка + внутренний каркас + алюминиевый щит + брус безопасности;
    - замкнутая оконная рама с глянцевой B/C-стойкой и непрерывной ХРОМОВОЙ окантовкой (фото 08 & 09!);
    - тонкий нижний молдинг в цвет кузова (БЕЗ хрома!);
    - аутентичные утопленные ручки дверей 1999 Facelift в цвет кузова (фото 08, 09, 10!);
    - обтекаемые зеркала Audi B5 (на передних дверях);
    - крупная конформная надпись DriveSim.org на обеих передних дверях!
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

    # 1. Наружная белая металлическая филёнка двери (Z=0.252..z_belt)
    ny, nz = 20, 14
    grid_outer, grid_inner = [], []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row_o, row_i = [], []
        for iy in range(ny):
            ty = iy / (ny - 1)
            z_b_est = 0.252 + tz * (0.912 - 0.252)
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
            z = 0.252 * (1.0 - tz) + z_belt * tz
            x_o = BS.eval_body_side_x(y, z, include_wheel_flare=True)
            row_o.append(Vector((side * x_o, y, z)) - pv)
            row_i.append(Vector((side * (x_o - 0.066), y, z)) - pv)
        grid_outer.append(row_o)
        grid_inner.append(row_i)

    outer_obj = create_mesh_object(f"{d_name}_Outer_Skin",
                                   build_grid_bmesh(grid_outer, flange_depth=0.024, flange_dir=(-side, 0, 0)),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=50.0)
    add_subsurf(outer_obj, levels=1, render_levels=1)
    objs.append(outer_obj)

    # 2. Внутренняя штампованная рама двери + алюминиевый щит + брус безопасности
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

    y_mid_f = y_f - 0.012
    y_mid_r = (y_r + 0.012) if is_front else -0.940
    x_beam = side * (BS.eval_body_side_x(0.5 * (y_mid_f + y_mid_r), 0.49) - 0.040)
    objs.append(make_tube_along_points(
        f"{d_name}_Side_Impact_Beam",
        [Vector((x_beam, y_mid_f, 0.50)) - pv, Vector((x_beam, y_mid_r, 0.46)) - pv],
        radius=0.016, segments=12, samples=8, mat_name="forged_steel", col=col, parent=piv_emp
    ))

    # 3. Замкнутая оконная рама двери + чёрные стойки B/C + яркая ХРОМОВАЯ верхняя и нижняя лента Audi!
    def _eval_frame_z_out(yy):
        _, zr, _ = BS.eval_greenhouse_rail(yy)
        return zr - 0.017

    outer_yz, inner_yz, is_gloss_seg, arch_indices = [], [], [], []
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
            ty, tz = yn - yp, zn - zp
            ln = max(1e-5, math.hypot(ty, tz))
            ny_in, nz_in = -tz / ln, ty / ln
            w_fr = 0.028 if k < 8 else 0.025
            yi = max(yo + ny_in * w_fr, y_b0 + 0.042)
            zi = max(zo + nz_in * w_fr, BS.eval_z_belt(yi) + 0.013)
            if k == n_top - 1:
                yi, zi = y_b0 + 0.042, z_b_top - 0.025
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_gloss_seg.append(False)
            arch_indices.append(len(outer_yz) - 1)
        for k in range(0, 11):
            t = k / 10.0
            outer_yz.append((y_b0, (z_b_top - 0.002) * (1.0 - t) + z_b_bot * t))
            inner_yz.append((y_b0 + 0.042, (z_b_top - 0.024) * (1.0 - t) + (z_b_bot + 0.006) * t))
            is_gloss_seg.append(True)
    else:
        y_b0 = y_f - 0.003
        y_c0 = y_r + 0.003
        y_c_top = -1.115
        z_b_bot, z_b_top = BS.eval_z_belt(y_b0) + 0.006, _eval_frame_z_out(y_b0)
        z_c_bot, z_c_top = BS.eval_z_belt(y_c0) + 0.006, _eval_frame_z_out(y_c_top)
        for k in range(11):
            t = k / 10.0
            outer_yz.append((y_b0, z_b_bot * (1.0 - t) + (z_b_top - 0.002) * t))
            inner_yz.append((y_b0 - 0.040, (z_b_bot + 0.006) * (1.0 - t) + (z_b_top - 0.024) * t))
            is_gloss_seg.append(True)
        n_roof = 16
        for k in range(n_roof):
            t = k / (n_roof - 1)
            yo = y_b0 * (1.0 - t) + y_c_top * t
            zo = _eval_frame_z_out(yo)
            yi = max(y_c_top + 0.036, min(y_b0 - 0.040, yo))
            zi = zo - 0.025
            if k == 0:
                yi, zi = y_b0 - 0.040, z_b_top - 0.025
            elif k == n_roof - 1:
                yi, zi = y_c_top + 0.036, z_c_top - 0.025
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_gloss_seg.append(False)
            arch_indices.append(len(outer_yz) - 1)
        # Задняя стойка задней двери вдоль наклонной C-стойки Avant (чёрная глянцевая от самого хрома!)
        for k in range(0, 11):
            t = k / 10.0
            yo = y_c_top * (1.0 - t) + y_c0 * t
            zo = (z_c_top - 0.002) * (1.0 - t) + z_c_bot * t
            outer_yz.append((yo, zo))
            inner_yz.append((yo + 0.036, (z_c_top - 0.024) * (1.0 - t) + (z_c_bot + 0.006) * t))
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
            Vector((side * (xi - 0.023),       yi, zi)) - pv,
            Vector((side * (xo - 0.025),       yo, zo)) - pv,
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

    # Внутренний чёрный резиновый жёлоб стекла (БЕЗ стекла — прямой обзор салона!)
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

    # Плоская полированная ХРОМОВАЯ ДУГА Audi (верхняя окантовка остекления — фото 08 & 09!)
    g_chr_arch = []
    for idx_k in arch_indices:
        yo, zo = outer_yz[idx_k]
        yi, zi = inner_yz[idx_k]
        dy_c, dz_c = yi - yo, zi - zo
        ln_c = max(1e-5, math.hypot(dy_c, dz_c))
        uy, uz = dy_c / ln_c, dz_c / ln_c
        y0_c, z0_c = yo + uy * 0.001, zo + uz * 0.001
        y1_c, z1_c = yo + uy * 0.011, zo + uz * 0.011
        x0_c = BS.eval_greenhouse_side_x(y0_c, z0_c) - 0.002
        x1_c = BS.eval_greenhouse_side_x(y1_c, z1_c) - 0.002
        g_chr_arch.append([
            Vector((side * (x0_c + 0.0005), y0_c, z0_c)) - pv,
            Vector((side * (x0_c + 0.0044), y0_c + uy * 0.0015, z0_c + uz * 0.0015)) - pv,
            Vector((side * (x1_c + 0.0044), y1_c - uy * 0.0015, z1_c - uz * 0.0015)) - pv,
            Vector((side * (x1_c + 0.0005), y1_c, z1_c)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Chrome_Window_Arch", build_grid_bmesh(g_chr_arch, closed_v=True),
                                   mat_name="chrome", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=40.0))

    # Нижний подоконный резиновый уплотнитель + непрерывная ХРОМОВАЯ подоконная лента Audi!
    y_sf = y_f - 0.004
    y_sr = (y_r + 0.003) if is_front else (y_r + 0.002)
    g_bsl, g_chr_sill = [], []
    for k in range(16):
        t = k / 15.0
        yy = y_sf * (1.0 - t) + y_sr * t
        zb, xb = BS.eval_z_belt(yy), BS.eval_x_belt(yy)
        g_bsl.append([
            Vector((side * (xb - 0.002), yy, zb + 0.001)) - pv,
            Vector((side * (xb - 0.002), yy, zb + 0.014)) - pv,
            Vector((side * (xb - 0.024), yy, zb + 0.014)) - pv,
            Vector((side * (xb - 0.024), yy, zb + 0.001)) - pv,
        ])
        g_chr_sill.append([
            Vector((side * (xb + 0.0005), yy, zb + 0.002)) - pv,
            Vector((side * (xb + 0.0046), yy, zb + 0.0035)) - pv,
            Vector((side * (xb + 0.0046), yy, zb + 0.0115)) - pv,
            Vector((side * (xb + 0.0005), yy, zb + 0.013)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Belt_RubberSeal", build_grid_bmesh(g_bsl, closed_v=True),
                                   mat_name="rubber_black", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))
    objs.append(create_mesh_object(f"{d_name}_Chrome_Window_Sill", build_grid_bmesh(g_chr_sill, closed_v=True),
                                   mat_name="chrome", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=40.0))

    # 4. Крупная конформная надпись "DriveSim.org" на ОБЕИХ ПЕРЕДНИХ ДВЕРЯХ!
    if is_front:
        nu_d, nv_d = 18, 6
        u_vals_fd = [k / (nu_d - 1) for k in range(nu_d)]
        v_vals_fd = [k / (nv_d - 1) for k in range(nv_d)]
        g_dec_fd = []
        for v in v_vals_fd:
            zz = 0.480 + v * (0.670 - 0.480)
            row = []
            for u in u_vals_fd:
                yy = (0.74 - u * 0.72) if side < 0 else (0.02 + u * 0.72)
                xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0022
                row.append(Vector((side * xx, yy, zz)) - pv)
            g_dec_fd.append(row)
        objs.append(_make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec_fd, u_vals_fd, v_vals_fd,
                                          "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 5. Тонкий нижний боковой молдинг Audi A4 B5 в цвет кузова (Z=0.372..0.406, БЕЗ хрома — фото 08, 09, 10!)
    y_m_start = y_f - 0.007
    y_m_end = (y_r + 0.007) if is_front else -0.942
    g_dm = []
    for z_m, prot in [(0.372, -0.004), (0.376, 0.009), (0.402, 0.009), (0.406, -0.004)]:
        row = []
        for iy in range(14):
            y = y_m_start + (y_m_end - y_m_start) * iy / 13.0
            xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
            row.append(Vector((side * xm, y, z_m)) - pv)
        g_dm.append(row)
    objs.append(create_mesh_object(f"{d_name}_LowerMolding", build_grid_bmesh(g_dm),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    # 6. Аутентичная утопленная ручка двери Audi A4 B5 (1999 Facelift — гладкая белая в цвет кузова, фото 08, 09, 10!)
    y_h = -0.020 if is_front else -0.925
    z_h = 0.772 if is_front else 0.790
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    # Овальная белая окантовка утопленной чашки ручки (заподлицо с дверью!)
    cup_h = make_box(f"{d_name}_Handle_RecessBezel", size=(0.009, 0.140, 0.052),
                     location=Vector((side * (x_h + 0.0005), y_h, z_h)) - pv,
                     bevel=0.014, bevel_segs=3, mat_name="paint_candy_white", col=col, parent=piv_emp)
    objs.append(cup_h)
    # Аккуратная тёмная теневая выемка строго в нижней части чашки под пальцы
    objs.append(make_box(f"{d_name}_Handle_FingerPocket", size=(0.007, 0.106, 0.018),
                         location=Vector((side * (x_h + 0.0025), y_h, z_h - 0.011)) - pv,
                         bevel=0.006, bevel_segs=2, mat_name="trim_black_matte", col=col, parent=piv_emp))
    # Гладкая белая утопленная рукоятка-клавиша 1999 Facelift (верхняя часть под хват снизу!)
    flap_h = make_box(f"{d_name}_Handle_FlushFlap", size=(0.014, 0.130, 0.032),
                      location=Vector((side * (x_h + 0.0055), y_h, z_h + 0.007)) - pv,
                      bevel=0.009, bevel_segs=3, mat_name="paint_candy_white", col=col, parent=piv_emp)
    add_subsurf(flap_h, 1, 1)
    objs.append(flap_h)
    if is_front and side < 0:
        objs.append(make_cylinder(f"{d_name}_Key_Cylinder", radius=0.0055, depth=0.004, segments=16,
                                  axis="X", location=Vector((side * (x_h + 0.010), y_h - 0.044, z_h - 0.014)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))

    # 7. Наружные зеркала Audi A4 B5 (1999 Facelift, цельный обтекаемый корпус Candy White!)
    if is_front:
        y_mir = 0.708
        z_mir = 0.908
        x_mir_base = BS.eval_greenhouse_side_x(y_mir, z_mir)
        objs.append(make_box(f"{d_name}_Mirror_Sail", size=(0.020, 0.105, 0.078),
                             location=Vector((side * (x_mir_base - 0.005), y_mir + 0.008, z_mir - 0.010)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"{d_name}_Mirror_Arm", size=(0.052, 0.042, 0.024),
                             location=Vector((side * (x_mir_base + 0.025), y_mir - 0.012, z_mir - 0.008)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        mir_loc = Vector((side * (x_mir_base + 0.102), y_mir - 0.024, z_mir + 0.008)) - pv
        g_mir = []
        n_ring = 28
        rings = [
            ( 0.052, 0.008, 0.006),
            ( 0.042, 0.044, 0.031),
            ( 0.022, 0.070, 0.046),
            (-0.002, 0.080, 0.050),
            (-0.023, 0.080, 0.049),
            (-0.027, 0.077, 0.047),
            (-0.026, 0.071, 0.042),
            (-0.015, 0.068, 0.039),
            (-0.013, 0.005, 0.004),
        ]
        for yy, rx, rz in rings:
            row = []
            for k in range(n_ring):
                a = 2.0 * math.pi * k / n_ring
                ca, sa = math.cos(a), math.sin(a)
                sx = math.copysign(abs(ca) ** 0.82, ca) * rx
                sz = math.copysign(abs(sa) ** 0.82, sa) * rz
                t_out = max(0.0, (sx * side + rx) / max(2.0 * rx, 0.01))
                sz *= (1.0 - 0.14 * (t_out ** 1.5))
                row.append(Vector((sx, yy, sz)))
            g_mir.append(row)
        mir_o = create_mesh_object(f"{d_name}_Mirror_Housing", build_grid_bmesh(g_mir, closed_v=True),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=None,
                                   location=mir_loc, rotation=(0.0, 0.0, side * 0.14))
        add_subsurf(mir_o, 1, 2)
        objs.append(mir_o)

        def _make_superellipse_plate(pname, rx_p, rz_p, y_front, y_back, mat_nm):
            g_pl = []
            for yy, sc in [(y_front, 0.05), (y_front, 1.0), (y_back, 1.0), (y_back, 0.05)]:
                row = []
                for k in range(n_ring):
                    a = 2.0 * math.pi * k / n_ring
                    ca, sa = math.cos(a), math.sin(a)
                    sx = math.copysign(abs(ca) ** 0.82, ca) * rx_p * sc
                    sz = math.copysign(abs(sa) ** 0.82, sa) * rz_p * sc
                    t_out = max(0.0, (sx * side + rx_p) / max(2.0 * rx_p, 0.01))
                    sz *= (1.0 - 0.14 * (t_out ** 1.5))
                    row.append(Vector((sx, yy, sz)))
                g_pl.append(row)
            return create_mesh_object(pname, build_grid_bmesh(g_pl, closed_v=True),
                                      mat_name=mat_nm, col=col, parent=piv_emp,
                                      smooth=True, edge_split_deg=40.0,
                                      location=mir_loc, rotation=(0.0, 0.0, side * 0.14))

        objs.append(_make_superellipse_plate(f"{d_name}_Mirror_FrameInner", 0.060, 0.034, -0.0205, -0.0235, "trim_black_matte"))
        objs.append(_make_superellipse_plate(f"{d_name}_Mirror_Glass",      0.057, 0.032, -0.0238, -0.0258, "mirror_chrome"))

    # 8. Петли, резиновая гофра проводки, ограничитель и замок двери
    for hz in [0.395, 0.705]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.048, 0.042, 0.054),
                             location=Vector((side * 0.788, y_f - 0.004, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.006, depth=0.060,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.798, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.014, depth=0.072, segments=14,
                              axis="Y", location=Vector((side * 0.770, y_f + 0.015, 0.610)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Check_Strap", size=(0.018, 0.082, 0.022),
                         location=Vector((side * 0.784, y_f + 0.022, 0.545)) - pv, bevel=0.003,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    y_latch = (y_r + 0.012) if is_front else (S.Y_DOOR_R_REAR + 0.012)
    z_latch = 0.655 if is_front else 0.710
    x_latch = BS.eval_body_side_x(y_latch, z_latch, include_wheel_flare=False) - 0.035
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.026, 0.018, 0.082),
                         location=Vector((side * x_latch, y_latch, z_latch)) - pv, bevel=0.003,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_hood(col, root_parent):
    """
    Открываемый капот Audi A4 B5 (1999 Facelift):
    - Class-A наружная панель со сходящимися V-рёбрами к трапеции решётки Audi;
    - конформная виниловая надпись DriveSim.org на передней части капота;
    - штампованный внутренний каркас усиления, шумоизоляция, замок, петли, форсунки и газовый упор!
    """
    pv = Vector(S.PIVOT_HOOD)
    piv_emp = make_empty("Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=root_parent, size=0.04)
    objs = []

    nx, ny = 28, 22
    y_start = S.Y_COWL + 0.035
    y_end = S.Y_GRILLE_TOP - 0.002

    grid_h = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = y_start + (y_end - y_start) * ty
        x_lim = BS.eval_hood_seam_x(y)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            z = BS.eval_hood_z(x, y)
            row.append(Vector((x, y, z)) - pv)
        grid_h.append(row)

    hood_obj = create_mesh_object("Hood_Outer_Skin",
                                  build_grid_bmesh(grid_h, flange_depth=0.018, flange_dir=(0, 0, -1)),
                                  mat_name="paint_candy_white", col=col, parent=piv_emp,
                                  smooth=True, edge_split_deg=50.0)
    add_subsurf(hood_obj, levels=1, render_levels=1)
    objs.append(hood_obj)

    # Конформная виниловая надпись "DriveSim.org" на капоте возле решётки Audi!
    nu_hd, nv_hd = 18, 8
    u_vals_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_vals_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec_hd = []
    for v in v_vals_hd:
        yy = 2.085 - v * (2.085 - 1.855)
        row = []
        for u in u_vals_hd:
            xx = 0.33 - u * 0.66
            zz = BS.eval_hood_z(xx, yy) + 0.0028
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec_hd.append(row)
    objs.append(_make_conformal_decal("Hood_Decal_DriveSim", g_dec_hd, u_vals_hd, v_vals_hd,
                                      "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # Внутренний каркас усиления капота + шумоизоляция
    grid_hi = []
    for iy in range(14):
        ty = iy / 13.0
        y = (y_start + 0.03) + (y_end - y_start - 0.06) * ty
        x_lim = (BS.eval_x_belt(y) - 0.100) * (1.0 - 0.30 * max(0.0, (y - 1.98) / 0.15) ** 1.5)
        row = []
        for ix in range(16):
            u = -1.0 + 2.0 * ix / 15.0
            x = u * x_lim
            z = BS.eval_hood_z(x, y) - 0.020
            is_rib = (iy in (0, 1, 6, 7, 12, 13)) or (ix in (0, 1, 7, 8, 14, 15))
            if not is_rib:
                z += 0.010
            row.append(Vector((x, y, z)) - pv)
        grid_hi.append(row)
    objs.append(create_mesh_object("Hood_Inner_Reinforcement", build_grid_bmesh(grid_hi),
                                   mat_name="paint_white_inner", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))

    g_ins = []
    for iy in range(8):
        y = 1.00 + (1.94 - 1.00) * iy / 7.0
        row = []
        for ix in range(10):
            x = -0.50 + 1.00 * ix / 9.0
            z = BS.eval_hood_z(x, y) - 0.023
            row.append(Vector((x, y, z)) - pv)
        g_ins.append(row)
    ins_obj = create_mesh_object("Hood_Insulation_Pad", build_grid_bmesh(g_ins),
                                 mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True)
    add_solidify(ins_obj, thickness=0.007, offset=-1.0)
    objs.append(ins_obj)

    # Петля замка, шарниры, форсунки, газовый упор
    objs.append(make_box("Hood_Striker_Plate", size=(0.100, 0.040, 0.010),
                         location=Vector((0.0, 2.080, 0.665)) - pv, bevel=0.002,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_Striker_Hook", radius=0.0055, depth=0.034, segments=12,
                              axis="Z", location=Vector((0.0, 2.080, 0.646)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.018, 0.135, 0.030),
                             location=Vector((side * 0.665, 0.910, 0.866)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.022, 0.030, 0.014),
                             location=Vector((side * 0.33, 0.890, 0.888)) - pv, bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))

    objs.append(make_cylinder("Hood_GasStrut_Body", radius=0.009, depth=0.24, segments=14,
                              axis="Y", location=Vector((-0.635, 1.26, 0.788)) - pv,
                              rotation=(-0.14, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_GasStrut_Rod", radius=0.0042, depth=0.20, segments=12,
                              axis="Y", location=Vector((-0.635, 1.41, 0.788 - 0.15 * math.sin(0.14))) - pv,
                              rotation=(-0.14, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))
    objs.append(make_box("Hood_GasStrut_Bracket", size=(0.024, 0.034, 0.046),
                         location=Vector((-0.635, 1.15, 0.822)) - pv, bevel=0.003,
                         mat_name="paint_white_inner", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_tailgate_avant(col, root_parent):
    """
    Верхнепетлевая спортивно-наклонная 5-я дверь универсала Audi A4 B5 Avant (фото 09):
    - пивот наверху у кромки крыши (Y=-1.905, Z=1.385), открывается вверх на газовых упорах!
    - широкая нижняя панель Candy White (Z=0.556..0.926) с трапециевидной нишей номера;
    - заваленная вперёд (~33°) П-образная оконная рама (БЕЗ стекла!) + верхний козырёк со 3-м стоп-сигналом;
    - задний дворник (лежит горизонтально влево, точно как на фото 09!);
    - 3D-эмблема 4 переплетённых кольца Audi по центру над номером + личинка замка + козырёк подсветки;
    - 3D-шильдики A4 (слева, хром) и 1.9 TD (хром) + I (красная!) справа;
    - немецкий госномер Ингольштадта IN A4 199 в 4-сторонней рамке DriveSim.org!
    """
    pv = Vector(S.PIVOT_TAILGATE)
    piv_emp = make_empty("Tailgate_Pivot", location=S.PIVOT_TAILGATE, col=col, parent=root_parent, size=0.03)
    objs = []

    # 1. Нижняя металлическая панель 5-й двери (Z=0.556..0.926) с нишей номера и верхней гранью!
    nx, nz_l = 26, 12
    grid_low = []
    for iz in range(nz_l):
        tz = iz / (nz_l - 1)
        z = 0.556 + tz * (0.926 - 0.556)
        x_lim = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            y = BS.eval_rear_face_y(x, z)
            # Широкая трапециевидная ниша номера Audi A4 B5 Avant (Z=0.618..0.774)
            if 0.618 < z < 0.774:
                t_rec = (z - 0.618) / (0.774 - 0.618)
                x_rec = 0.308 + 0.044 * t_rec
                if abs(x) < x_rec:
                    ef = min(1.0, (x_rec - abs(x)) / 0.024)
                    vf = min(1.0, min(z - 0.618, 0.774 - z) / 0.018)
                    y += 0.026 * ef * vf
            row.append(Vector((x, y, z)) - pv)
        grid_low.append(row)
    tg_low = create_mesh_object("Tailgate_Lower_OuterSkin",
                                build_grid_bmesh(grid_low, flange_depth=0.036, flange_dir=(0, 1, 0)),
                                mat_name="paint_candy_white", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=None)
    add_subsurf(tg_low, 1, 2)
    objs.append(tg_low)

    # Внутренняя антрацитовая обшивка нижней части 5-й двери + замок (плотно прижата к тыльной стенке двери, 2 мм!)
    g_ti = [[p + Vector((0.0, 0.036, 0.0)) for p in row[3:-3:2]] for row in grid_low[2:-1:2]]
    objs.append(create_mesh_object("Tailgate_Inner_TrimPanel",
                                   build_grid_bmesh(g_ti, flange_depth=0.034, flange_dir=(0, -1, 0)),
                                   mat_name="anthracite_plastic", col=col, parent=piv_emp, smooth=True))
    objs.append(make_box("Tailgate_Latch_Mechanism", size=(0.076, 0.040, 0.044),
                         location=Vector((0.0, -2.185, 0.585)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    # 2. Заваленная вперёд (~33°) П-образная оконная рама 5-й двери Avant (БЕЗ стекла!)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_ts = []
        for iz in range(10):
            tz = iz / 9.0
            z = 0.922 + tz * (1.384 - 0.922)
            x_out = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
            x_in = x_out - 0.064
            y_o = BS.eval_rear_face_y(x_out, z)
            y_i = BS.eval_rear_face_y(x_in, z)
            g_ts.append([
                Vector((side * x_out, y_o, z)) - pv,
                Vector((side * x_in,  y_i, z)) - pv,
                Vector((side * x_in,  y_i + 0.034, z)) - pv,
                Vector((side * x_out, y_o + 0.036, z)) - pv,
            ])
        objs.append(create_mesh_object(f"Tailgate_WindowFrame_Side_{tag}",
                                       build_grid_bmesh(g_ts, closed_v=True),
                                       mat_name="paint_candy_white", col=col, parent=piv_emp,
                                       smooth=True, edge_split_deg=45.0))

    # Верхняя кромка / спойлер 5-й двери Avant (Z=1.330..1.392) + встроенный 3-й стоп-сигнал!
    g_sp = []
    for iz, (z_sp, dy_sp) in enumerate([(1.326, 0.0), (1.372, -0.020), (1.392, 0.015), (1.384, 0.050), (1.330, 0.036)]):
        x_lim = BS.eval_tailgate_width_x(min(z_sp, 1.388)) - S.PANEL_GAP
        row = []
        for ix in range(16):
            u = -1.0 + 2.0 * ix / 15.0
            x = u * x_lim
            y = BS.eval_rear_face_y(x, min(z_sp, 1.388)) + dy_sp
            z_cur = z_sp + 0.012 * (1.0 - u * u) if iz in (1, 2) else z_sp
            row.append(Vector((x, y, z_cur)) - pv)
        g_sp.append(row)
    objs.append(create_mesh_object("Tailgate_Upper_Spoiler", build_grid_bmesh(g_sp, closed_u=True),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=48.0))
    objs.append(make_box("Tailgate_Third_BrakeLight", size=(0.30, 0.018, 0.022),
                         location=Vector((0.0, BS.eval_rear_face_y(0.0, 1.366) - 0.012, 1.362)) - pv,
                         bevel=0.004, mat_name="badge_red", col=col, parent=piv_emp))

    # Чёрный периметральный уплотнитель открытого заднего окна 5-й двери
    rw_pts = []
    for k in range(8):
        x = -0.46 + 0.92 * k / 7.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 0.930) + 0.004, 0.930)) - pv)
    for k in range(1, 7):
        t = k / 6.0
        z = 0.930 + t * (1.326 - 0.930)
        x = BS.eval_tailgate_width_x(z) - 0.068
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.004, z)) - pv)
    for k in range(1, 8):
        x = 0.44 - 0.88 * k / 7.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 1.326) + 0.004, 1.326)) - pv)
    for k in range(1, 6):
        t = k / 5.0
        z = 1.326 - t * (1.326 - 0.930)
        x = -(BS.eval_tailgate_width_x(z) - 0.068)
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.004, z)) - pv)
    objs.append(make_tube_along_points("Tailgate_RearWindow_Seal", rw_pts, radius=0.006, segments=8,
                                       samples=len(rw_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=piv_emp))

    # Задний дворник Audi A4 B5 Avant (поводок и щётка лежат горизонтально влево — 1-в-1 фото 09!)
    y_rw_p = BS.eval_rear_face_y(0.0, 0.928)
    objs.append(make_cylinder("Tailgate_Wiper_Spindle", radius=0.011, depth=0.022, segments=14,
                              axis="Y", location=Vector((0.0, y_rw_p - 0.008, 0.928)) - pv,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_tube_along_points(
        "Tailgate_Wiper_Arm",
        [Vector((0.0, y_rw_p - 0.018, 0.928)) - pv, Vector((-0.34, y_rw_p - 0.018, 0.946)) - pv],
        radius=0.006, segments=8, samples=8, mat_name="trim_black_matte", col=col, parent=piv_emp
    ))
    objs.append(make_tube_along_points(
        "Tailgate_Wiper_Blade",
        [Vector((-0.14, y_rw_p - 0.014, 0.938)) - pv, Vector((-0.42, y_rw_p - 0.014, 0.950)) - pv],
        radius=0.0065, segments=6, samples=6, mat_name="rubber_black", col=col, parent=piv_emp
    ))

    # Газовые упоры 5-й двери Avant (крепятся внутри проёма)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"Tailgate_GasStrut_Body_{tag}", radius=0.0085, depth=0.22, segments=12,
                                  axis="Z", location=Vector((side * 0.505, -1.975, 1.21)) - pv,
                                  rotation=(-0.48, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Tailgate_GasStrut_Rod_{tag}", radius=0.004, depth=0.18, segments=10,
                                  axis="Z", location=Vector((side * 0.505, -2.055, 1.07)) - pv,
                                  rotation=(-0.48, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))

    # 3. Козырёк подсветки номера + личинка замка (точка под 4 кольцами, фото 09!) + 2 плафона + рамка DriveSim.org
    y_bar = BS.eval_rear_face_y(0.0, 0.770) + 0.002
    objs.append(make_box("Tailgate_License_LightBar", size=(0.560, 0.032, 0.020),
                         location=Vector((0.0, y_bar, 0.770)) - pv, bevel=0.004,
                         mat_name="paint_candy_white", col=col, parent=piv_emp))
    objs.append(make_box("Tailgate_Release_Handle", size=(0.092, 0.020, 0.014),
                         location=Vector((0.0, y_bar + 0.004, 0.756)) - pv, bevel=0.003,
                         mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_cylinder("Tailgate_KeyLock_Button", radius=0.0095, depth=0.012, segments=18,
                              axis="Y", location=Vector((0.0, BS.eval_rear_face_y(0.0, 0.790) - 0.002, 0.790)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for x_lp, ltag in [(-0.145, "L"), (0.145, "R")]:
        objs.append(make_box(f"Tailgate_PlateLight_Housing_{ltag}", size=(0.068, 0.020, 0.011),
                             location=Vector((x_lp, y_bar + 0.002, 0.758)) - pv, bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"Tailgate_PlateLight_Lens_{ltag}", size=(0.056, 0.014, 0.005),
                             location=Vector((x_lp, y_bar + 0.002, 0.753)) - pv, bevel=0.001,
                             mat_name="glass_headlight", col=col, parent=piv_emp))

    z_pl_c = 0.690
    y_pl_c = BS.eval_rear_face_y(0.0, z_pl_c) + 0.004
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
    objs.append(_make_conformal_decal("Rear_PlateHolder_Text", g_hbot, [0.0, 1.0], [0.0, 1.0],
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

    # 4. КУЛЬТОВЫЕ 3D ЧЕТЫРЕ КОЛЬЦА AUDI по центру крышки 5-й двери над номером (фото 09!)
    z_aud = 0.844
    y_aud = BS.eval_rear_face_y(0.0, z_aud) - 0.0045
    dy_aud = BS.eval_rear_face_y(0.0, z_aud + 0.04) - BS.eval_rear_face_y(0.0, z_aud - 0.04)
    tilt_aud = -math.atan2(dy_aud, 0.08)
    objs.append(make_audi_rings_mesh(
        "Tailgate_Audi_FourRings", ring_radius=0.028, tube_radius=0.0038,
        spacing=0.040, axis="Y", location=Vector((0.0, y_aud, z_aud)) - pv,
        rotation=(tilt_aud, 0.0, 0.0), curve_back=-0.35,
        mat_name="mirror_chrome", col=col, parent=piv_emp
    ))

    # 5. Настоящие 3D-шильдики A4 (слева, хром) и 1.9 TD (хром) + I (красная — AFN/AJM!) справа!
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
        fo.location = Vector((x_w, y_c - 0.0055, z_w)) - pv
        fo.rotation_euler = (math.pi / 2.0 + math.atan(dy_dz), 0.0, math.atan(dy_dx))
        fo.data.materials.append(get_material(mat_nm))
        col.objects.link(fo)
        fo.parent = piv_emp
        return fo

    objs.append(make_3d_badge("Badge_A4_3D",    "A4",     -0.445, 0.818, "chrome",    size=0.036))
    objs.append(make_3d_badge("Badge_19TD_3D",  "1.9 TD",  0.398, 0.818, "chrome",    size=0.030))
    objs.append(make_3d_badge("Badge_TDI_I_3D", "I",       0.451, 0.818, "badge_red", size=0.031))

    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает весь внешний кузов Audi A4 B5 Avant и 6 открываемых панелей, возвращает словарь пивотов."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=S.Y_FENDER_FRONT,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.001, is_front=True,
                             col=col_body, parent=root_parent)
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=-0.940,
                             y_rear_limit=S.Y_QUARTER_REAR, is_front=False,
                             col=col_body, parent=root_parent)
        # Прозрачный прямоугольный боковой повторитель поворота 1999 Facelift на переднем крыле (фото 08 & 10!)
        y_rep, z_rep = 0.945, 0.678
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=False) + 0.0020
        make_box(f"Side_Repeater_Backing_{tag}", size=(0.008, 0.056, 0.022),
                 location=(side * (x_rep - 0.0015), y_rep, z_rep), bevel=0.003,
                 mat_name="taillight_clear", col=col_body, parent=root_parent)
        make_box(f"Side_Repeater_1999_{tag}", size=(0.009, 0.058, 0.024),
                 location=(side * (x_rep + 0.0020), y_rep, z_rep), bevel=0.005,
                 mat_name="glass_headlight", col=col_body, parent=root_parent)

    _build_front_bumper(col_body, parent=root_parent)
    _build_rear_bumper(col_body, parent=root_parent)
    _build_roof_pillars_sills_jambs(col_body, parent=root_parent)

    pivots = {}
    pivots["Door_FL"], _  = _build_side_door(-1, True,  col_clos, root_parent)
    pivots["Door_FR"], _  = _build_side_door( 1, True,  col_clos, root_parent)
    pivots["Door_RL"], _  = _build_side_door(-1, False, col_clos, root_parent)
    pivots["Door_RR"], _  = _build_side_door( 1, False, col_clos, root_parent)
    pivots["Hood"], _     = _build_hood(col_clos, root_parent)
    pivots["Tailgate"], _ = _build_tailgate_avant(col_clos, root_parent)
    return pivots
