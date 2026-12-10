# -*- coding: utf-8 -*-
"""
Построение Class-A кузова флагманского седана BMW 7 Series E38 (1998 Facelift) · 740i
в цвете Alpinweiß III (300) и всех 6 открываемых элементов (4 двери, капот, багажник):
- Точные пропорции 4.984 x 1.862 x 1.435 м (база 2.930 м, короткий передний свес RWD);
- Ступенчатая нижняя «ресничка» под рестайлинговые фары 1998 года;
- Чёткий изгиб Хофмайстера (Hofmeister kink) на C-стойке и задних дверях + пакет Chrom-Line;
- Полностью БЕЗ СТЁКОЛ (чистые проёмы с резиновыми и хромовыми окантовками — салон виден напрямую);
- Внутренние металлические каркасы дверей на -side * 0.068 с flange_depth=0.012 и точными
  нормалями оконных рамок ny_in, nz_in = (-tz/ln, ty/ln) для 0 mm BVH;
- Круглая 3D-эмблема BMW на капоте и крышке багажника, 3D-шильдик 740i, тонкая хром-планка
  над нишей номера M E3 898, внутренние секции хрустальных фонарей на крышке багажника,
  фирменный откидной набор инструментов BMW на внутренней стороне багажника;
- Крупный брендинг DriveSim.org на капоте, обеих передних дверях, заднем бампере и рамках номеров.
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


def _make_conformal_decal(name, grid_pts, u_vals, v_vals, mat_name, col, parent=None, flip_normal=False):
    """Тонкая конформная виниловая деколь с точными UV и нормалями строго наружу."""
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


def build_bmw_roundel_3d(name, radius, thickness, axis, location, rotation, col, parent, flip_uv_x=False, flip_uv_y=False):
    """Создаёт объёмную 3D-эмблему BMW: хромированный ободок + эмалевый диск с пропеллером BMW."""
    piv = make_empty(f"{name}_Pivot", location=location, rotation=rotation, col=col, parent=parent, size=0.015)
    objs = []
    # Наружный хромированный ободок
    objs.append(make_hollow_cylinder(f"{name}_ChromeRing", r_outer=radius, r_inner=radius * 0.90,
                                     depth=thickness, segments=32, axis=axis,
                                     location=(0, 0, 0), mat_name="chrome", col=col, parent=piv))
    # Эмалевый диск с текстурой bmw_roundel.png (UV-привязка строго по оси!)
    disc = make_cylinder(f"{name}_EnamelFace", radius=radius * 0.92, depth=thickness * 0.78,
                         segments=32, axis=axis, location=(0, 0, 0),
                         mat_name="bmw_roundel", col=col, parent=piv)
    assign_planar_uv(disc.data, axis=axis, flip_x=flip_uv_x, flip_y=flip_uv_y)
    objs.append(disc)
    return piv, objs


def _build_radial_fender(name, side, y_front_limit, y_rear_limit, is_front, col, parent=None):
    """
    Радиальная quad-топология переднего/заднего крыла BMW E38 вокруг колёсной арки:
    - Плавный обвод арки 235/60 R16;
    - Спереди чёткая кромка выреза под угловой поворотник рестайлинговой фары E38;
    - Сзади чистые верхняя и нижняя панели вокруг широкого хрустального L-фонаря!
    """
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    n_ang = 40
    n_rad = 8
    ang_start = math.radians(-14.0) if is_front else math.radians(15.0)
    ang_end = math.radians(165.0) if is_front else math.radians(194.0)
    z_bumper_seam = S.Z_BUMPER_SEAM + 0.002  # 0.564 м
    phi_seam_f = math.pi - math.asin((z_bumper_seam - z_ax) / r_arch)
    phi_seam_r = math.asin((z_bumper_seam - z_ax) / r_arch)
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_s = (BS.eval_z_belt(1.94) - z_ax) / _cz_s
        y_belt_seam_f = min(y_front_limit, y_ax + _s_s * _cy_s)
    else:
        _cy_s, _cz_s = -math.cos(phi_seam_r), math.sin(phi_seam_r)
        _s_s = (BS.eval_z_belt(-2.22) - z_ax) / _cz_s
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
                y0 = y_seam_arch_f + t_seg * (2.012 - y_seam_arch_f)
                z0 = z_bumper_seam
                if t_seg <= 0.48:
                    u_b = t_seg / 0.48
                    y_edge = y_belt_seam_f + u_b * (y_front_limit - y_belt_seam_f)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.48) / 0.52
                    z_top_hl = BS.eval_z_belt(y_front_limit)
                    z_edge = z_top_hl * (1.0 - u_v) + (z_bumper_seam + 0.003) * u_v
                    tz_hl = max(0.0, min(1.0, (z_edge - 0.564) / max(0.05, z_top_hl - 0.564)))
                    y_edge = 2.012 + (y_front_limit - 2.012) * (tz_hl ** 1.15)
            elif in_rear_corner:
                t_seg = (phi_seam_r - phi) / max(1e-4, phi_seam_r - ang_start)
                y0 = y_seam_arch_r + t_seg * (-2.385 - y_seam_arch_r)
                z0 = z_bumper_seam
                if t_seg <= 0.34:
                    u_b = t_seg / 0.34
                    y_edge = y_belt_seam_r + u_b * (y_rear_limit - y_belt_seam_r)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.34) / 0.66
                    z_top_tl = BS.eval_z_belt(y_rear_limit)
                    z_edge = z_top_tl * (1.0 - u_v) + (z_bumper_seam + 0.003) * u_v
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
                    z_bot_e = max(z_bot_e, 0.200)
                if (not is_front) and cy < 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if (not is_front) and y_edge > y_ax + r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.200)
                z_edge = max(z_bot_e, min(BS.eval_z_belt(y_edge), z_ax + s_max * cz))

                if is_front and y_edge > 2.00:
                    tz_hl = max(0.0, min(1.0, (z_edge - 0.564) / max(0.05, BS.eval_z_belt(y_front_limit) - 0.564)))
                    y_hl_cut = 2.012 + (y_front_limit - 2.012) * (tz_hl ** 1.15)
                    y_edge = min(y_edge, y_hl_cut)

            if ir == 0:
                y_p, z_p = y0, z0
                x_p = BS.eval_body_side_x(y_p, z_p) - (0.022 if (in_front_corner or in_rear_corner) else 0.036)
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
                    (is_front and y_p < y_front_limit - 0.004) or ((not is_front) and y_p < S.Y_DOOR_R_REAR - 0.004 and y_p > y_rear_limit + 0.005)
                ):
                    z_p = BS.eval_z_belt(y_p)
                    x_p = BS.eval_x_belt(y_p)

            row.append(Vector((side * x_p, y_p, z_p)))
        grid.append(row)

    top_row_outer = grid[-1]
    top_row_inner = [Vector((side * (abs(p.x) - 0.024), p.y, p.z)) for p in top_row_outer]
    grid.append(top_row_inner)

    bm = build_grid_bmesh(grid, closed_u=False, closed_v=False)
    obj = create_mesh_object(name, bm, mat_name="paint_alpine_white", col=col, parent=parent,
                             smooth=True, edge_split_deg=None)
    add_subsurf(obj, levels=1, render_levels=2)

    # Верхняя горизонтальная полка крыла (до шва капота / багажника)
    g_shelf = []
    if is_front:
        y_s0, y_s1 = S.Y_DOOR_F_FRONT + 0.002, y_front_limit - 0.002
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
                                    mat_name="paint_alpine_white", col=col, parent=parent,
                                    smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_obj, levels=1, render_levels=1)

        # Короткий молдинг с хромом на переднем крыле позади передней арки (от арки Y=1.08 назад к передней двери Y=0.858!)
        for z_m, prot, mat_nm, suf in [
            ([(0.432, 0.003), (0.436, 0.013), (0.466, 0.013), (0.470, 0.003)], None, "trim_black_matte", "RubStrip"),
            ([(0.471, 0.004), (0.473, 0.015), (0.482, 0.015), (0.484, 0.004)], None, "chrome",           "ChromeStrip"),
        ]:
            g_fm = []
            for z_v, pr_v in z_m:
                row_m = []
                for iy in range(8):
                    yy = 0.858 + (1.078 - 0.858) * iy / 7.0
                    xx = BS.eval_body_side_x(yy, z_v, include_wheel_flare=True) + pr_v
                    row_m.append(Vector((side * xx, yy, z_v)))
                g_fm.append(row_m)
            create_mesh_object(f"{name}_{suf}", build_grid_bmesh(g_fm), mat_name=mat_nm,
                               col=col, parent=parent, smooth=True, edge_split_deg=42.0)
    else:
        # Верхняя полка заднего крыла от C-стойки (-1.725) строго до заднего среза крыла (-2.415) и угла багажника (-2.424)!
        y_s0 = -1.725
        n_sy = 16
        for iy in range(n_sy):
            ty = iy / (n_sy - 1)
            row_s = []
            for ix in range(5):
                u = ix / 4.0
                y_s1_u = y_rear_limit * (1.0 - u) + (-2.424) * u
                y_p = y_s0 + (y_s1_u - y_s0) * ty
                x_out = BS.eval_x_belt(y_p)
                z_out = BS.eval_z_belt(y_p)
                x_in = BS.eval_trunk_seam_x(y_p) + S.PANEL_GAP
                z_in = BS.eval_trunk_z(x_in, max(y_p, -2.536))
                xx = x_out * (1.0 - u) + x_in * u
                zz = z_out * (1.0 - u) + z_in * u + 0.002 * math.sin(u * math.pi)
                row_s.append(Vector((side * xx, y_p, zz)))
            y_in_p = y_s0 + (-2.424 - y_s0) * ty
            x_in_f = BS.eval_trunk_seam_x(y_in_p) + S.PANEL_GAP
            z_in_f = BS.eval_trunk_z(x_in_f, max(y_in_p, -2.536))
            row_s.append(Vector((side * x_in_f, y_in_p, z_in_f - 0.026)))
            g_shelf.append(row_s)
        if side < 0:
            g_shelf = [list(reversed(r)) for r in g_shelf]
        sh_obj = create_mesh_object(f"{name}_TopShelf", build_grid_bmesh(g_shelf),
                                    mat_name="paint_alpine_white", col=col, parent=parent,
                                    smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_obj, levels=1, render_levels=1)

        # Задние кузовные вставки ПОД и НАД широким хрустальным L-фонарём E38 (Z=0.564..0.648 и Z=0.858..z_belt)!
        z_belt_rear = BS.eval_z_belt(y_rear_limit)
        for ptag, z_lo, z_hi in [("BelowTaillightPanel", 0.564, 0.648), ("AboveTaillightPanel", 0.858, z_belt_rear)]:
            g_cap = []
            for iz in range(5):
                tv = iz / 4.0
                row_c = []
                for iu in range(10):
                    u = iu / 9.0
                    z_hi_u = (0.918 * (1.0 - u) + z_belt_rear * u) if ptag == "AboveTaillightPanel" else z_hi
                    z_c = z_lo * (1.0 - tv) + z_hi_u * tv
                    x_in = BS.eval_taillight_e38_in_x(z_c) + S.PANEL_GAP
                    x_side = BS.eval_body_side_x(y_rear_limit, min(z_c, z_belt_rear), include_wheel_flare=False)
                    x_cor = max(x_in + 0.04, x_side - 0.042)
                    if u <= 0.68:
                        t = u / 0.68
                        ax = x_in * (1.0 - t) + x_cor * t
                        yy = min(y_rear_limit, BS.eval_rear_face_y(ax, z_c))
                    else:
                        t = (u - 0.68) / 0.32
                        ang = t * math.pi * 0.5
                        y_c = min(y_rear_limit, BS.eval_rear_face_y(x_cor, z_c))
                        ax = x_cor + (x_side - x_cor) * math.sin(ang)
                        yy = y_c + (y_rear_limit - y_c) * (1.0 - math.cos(ang))
                    row_c.append(Vector((side * ax, yy, z_c)))
                g_cap.append(row_c)
            if side < 0:
                g_cap = [list(reversed(r)) for r in g_cap]
            cap_o = create_mesh_object(f"{name}_{ptag}", build_grid_bmesh(g_cap, flange_depth=0.018, flange_dir=(0, 1, 0)),
                                       mat_name="paint_alpine_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0)
            add_subsurf(cap_o, 1, 1)

    return obj


def _build_front_bumper_e38(col, parent=None):
    """
    Стройный передний бампер BMW E38 Facelift (09/1998):
    - Гладкая скорлупа Alpinweiß III + нижняя тёмная губа;
    - Фирменные чёрные защитные молдинги с хромированной верхней полосой (Chrom-Line);
    - Широкая нижняя решётка с горизонтальными ламелями и прямоугольно-овальными ПТФ по краям;
    - СТУПЕНЧАТЫЕ окрашенные подфарные реснички (повторяют волнистый низ фар E38 Facelift!) + омыватели фар;
    - Окрашенная маска носа вокруг широких двойных «ноздрей» BMW!
    """
    objs = []
    n_s = 68

    def bumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.818 * math.sin(u * math.pi * 0.5))
            y = BS.eval_front_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_front_face_y(0.818, z)
            dz_f = z - S.TIRE_RADIUS
            y_arch_end = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.818 + 0.048 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Белая основная скорлупа переднего бампера (Z = 0.222 .. 0.562)
    z_levels_white = [0.222, 0.236, 0.330, 0.355, 0.415, 0.468, 0.515, 0.548, 0.562]
    grid_w = []
    for iz, z in enumerate(z_levels_white):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            # Глубокая ниша под широкую нижнюю решётку и ПТФ E38 (Z in [0.236..0.330], |X| < 0.72)
            if iz in (1, 2) and abs(p.x) < 0.72 and p.y > 2.02:
                p.y -= 0.046
            row.append(p)
        grid_w.append(row)
    row_top_in = []
    for i, p in enumerate(grid_w[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.046 * max(0.0, 1.0 - (abs(s) / 0.85) ** 2) + 0.014
        row_top_in.append(Vector((p.x * (1.0 - 0.025 * (1.0 - abs(s))), p.y - fl, p.z)))
    grid_w.append(row_top_in)
    fb_obj = create_mesh_object("Front_Bumper_White", build_grid_bmesh(grid_w),
                                mat_name="paint_alpine_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(fb_obj, levels=1, render_levels=1)
    objs.append(fb_obj)

    # 2. СТУПЕНЧАТЫЕ ПОДУШКИ/РЕСНИЧКИ ПОД ФАРАМИ BMW E38 FACELIFT (09/1998) — ФИРМЕННАЯ ЧЕРТА РЕСТАЙЛИНГА!
    # Заполняют пространство между верхней полкой бампера (Z=0.562) и волнисто-ступенчатым низом фары BS.eval_headlight_bot_z(x)!
    for side, tag in [(-1, "L"), (1, "R")]:
        g_step = []
        nx_st = 34
        for iz in range(5):
            tv = iz / 4.0
            row_st = []
            for ix in range(nx_st):
                tx = ix / (nx_st - 1)
                if tx <= 0.78:
                    u = tx / 0.78
                    ax = 0.332 * (1.0 - u) + 0.745 * u
                    z_top_st = BS.eval_headlight_bot_z(ax) - 0.002
                    z = 0.560 * (1.0 - tv) + z_top_st * tv
                    yy = BS.eval_front_face_y(ax, z) + 0.001
                else:
                    u = (tx - 0.78) / 0.22
                    z_top_st = BS.eval_headlight_bot_z(0.745) - 0.002
                    z = 0.560 * (1.0 - tv) + z_top_st * tv
                    y_c = BS.eval_front_face_y(0.745, z) + 0.001
                    y_end = 2.016
                    yy = y_c * (1.0 - u) + y_end * u
                    x_side = BS.eval_body_side_x(yy, z, include_wheel_flare=False)
                    ax = 0.745 * (1.0 - u) + x_side * u
                row_st.append(Vector((side * ax, yy, z)))
            g_step.append(row_st)
        if side < 0:
            g_step = [list(reversed(r)) for r in g_step]
        st_o = create_mesh_object(f"Front_Headlight_SteppedTrim_{tag}",
                                  build_grid_bmesh(g_step, flange_depth=0.026, flange_dir=(0, -1, 0)),
                                  mat_name="paint_alpine_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=48.0)
        add_subsurf(st_o, 1, 1)
        objs.append(st_o)

        # Компактная хромированная форсунка омывателя ксеноновых фар E38 на подфарной ресничке!
        xw = side * 0.590
        zw = 0.568
        yw = BS.eval_front_face_y(xw, zw) + 0.006
        objs.append(make_box(f"Front_Headlight_WasherNozzle_{tag}", size=(0.036, 0.016, 0.014),
                             location=(xw, yw, zw), bevel=0.004,
                             mat_name="paint_alpine_white", col=col, parent=parent))

    # 3. Окрашенные вертикальные перемычки маски носа: центральная между «ноздрями» и 2 боковые между «ноздрями» и фарами!
    # Центральная белая стойка между левой и правой ноздрёй (|X| <= 0.022, Z = 0.560 .. 0.728)
    g_cb = []
    for iz in range(7):
        t = iz / 6.0
        z = 0.560 * (1.0 - t) + 0.728 * t
        row = [Vector((xx, BS.eval_front_face_y(xx, z) + 0.004, z)) for xx in [-0.022, -0.010, 0.0, 0.010, 0.022]]
        g_cb.append(row)
    objs.append(create_mesh_object("Front_Nose_KidneyCenterBridge",
                                   build_grid_bmesh(g_cb, flange_depth=0.032, flange_dir=(0, -1, 0)),
                                   mat_name="paint_alpine_white", col=col, parent=parent, smooth=True))

    # Две белые перемычки между наружным краем «ноздрей» (|X|=0.314) и внутренним краем фары (|X|=0.342)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_nb = []
        for iz in range(7):
            t = iz / 6.0
            row = []
            for ix in range(4):
                u = ix / 3.0
                ax = (0.312 + 0.010 * t) * (1.0 - u) + (0.342 + 0.008 * t) * u
                z_top_nb = BS.eval_headlight_top_z(ax) + 0.002
                z = 0.560 * (1.0 - t) + z_top_nb * t
                row.append(Vector((side * ax, BS.eval_front_face_y(ax, z) + 0.002, z)))
            g_nb.append(row)
        if side < 0:
            g_nb = [list(reversed(r)) for r in g_nb]
        objs.append(create_mesh_object(f"Front_Nose_OuterBridge_{tag}",
                                       build_grid_bmesh(g_nb, flange_depth=0.028, flange_dir=(0, -1, 0)),
                                       mat_name="paint_alpine_white", col=col, parent=parent, smooth=True))

    # 4. Нижняя тёмная аэродинамическая губа переднего бампера (Z = 0.165 .. 0.230 — плотный стык с белым бампером!)
    z_levels_val = [0.165, 0.180, 0.205, 0.230]
    grid_v = []
    for iz, z in enumerate(z_levels_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            if iz == 0:
                p.y -= 0.045
                p.x *= 0.96
            row.append(p)
        grid_v.append(row)
    objs.append(create_mesh_object("Front_Bumper_Lower_Valance", build_grid_bmesh(grid_v),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 5. Защитные ЧЁРНЫЕ молдинги бампера (L/R) + ХРОМОВАЯ ПОЛОСА сверху (Chrom-Line, 1-в-1 с фото 03/04!)
    for side, tag in [(-1, "L"), (1, "R")]:
        s_vals = [side * (0.205 + 0.775 * k / 22.0) for k in range(23)]
        g_rub = []
        for z_off, protrude in [(0.432, 0.003), (0.436, 0.014), (0.466, 0.014), (0.470, 0.003)]:
            row = []
            for s in s_vals:
                p = bumper_pt(s, z_off)
                n_out = Vector((p.x, max(0.0, p.y - 1.65), 0.0)).normalized()
                row.append(p + n_out * protrude)
            g_rub.append(row)
        objs.append(create_mesh_object(f"Front_Bumper_RubStrip_{tag}", build_grid_bmesh(g_rub),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        g_chr = []
        for z_off, protrude in [(0.471, 0.005), (0.473, 0.0165), (0.482, 0.0165), (0.484, 0.005)]:
            row = []
            for s in s_vals:
                p = bumper_pt(s, z_off)
                n_out = Vector((p.x, max(0.0, p.y - 1.65), 0.0)).normalized()
                row.append(p + n_out * protrude)
            g_chr.append(row)
        objs.append(create_mesh_object(f"Front_Bumper_Chrome_{tag}", build_grid_bmesh(g_chr),
                                       mat_name="chrome", col=col, parent=parent,
                                       smooth=True, edge_split_deg=40.0))

        # Датчики переднего парктроника PDC (4 шт. в передних молдингах)
        for s_pdc, ptag in [(0.26, "In"), (0.50, "Out")]:
            p_pd = bumper_pt(side * s_pdc, 0.451)
            n_out = Vector((p_pd.x, max(0.0, p_pd.y - 1.65), 0.0)).normalized()
            objs.append(make_cylinder(f"Front_PDC_Sensor_{tag}_{ptag}", radius=0.010, depth=0.006,
                                      segments=14, axis="Y", location=p_pd + n_out * 0.014,
                                      mat_name="gloss_black", col=col, parent=parent))

    # 6. Широкая нижняя решётка бампера E38 + ВСТРОЕННЫЕ ПРЯМОУГОЛЬНО-ОВАЛЬНЫЕ ПТФ (1-в-1 с фото 03/04!)
    g_bg = []
    for z in [0.232, 0.332]:
        row = []
        for i in range(38):
            s = -0.52 + 1.04 * i / 37.0
            p = bumper_pt(s, z)
            p.y -= 0.036
            row.append(p)
        g_bg.append(row)
    objs.append(create_mesh_object("Front_Lower_Intake_Backing", build_grid_bmesh(g_bg),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    for z_lip, ltag in [(0.332, "Top"), (0.234, "Bot")]:
        g_lp = []
        for dy_l in [-0.008, -0.036]:
            row = []
            for i in range(34):
                s = -0.51 + 1.02 * i / 33.0
                p = bumper_pt(s, z_lip)
                p.y += dy_l
                row.append(p)
            g_lp.append(row)
        objs.append(create_mesh_object(f"Front_Lower_Intake_Lip_{ltag}", build_grid_bmesh(g_lp),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Центральная широкая сетка с 3 горизонтальными ламелями (|s| <= 0.275) + крайние воздуховоды охлаждения тормозов
    for sec_tag, s0, s1, n_pts in [("Center", -0.270, 0.270, 20), ("SideL", -0.505, -0.425, 6), ("SideR", 0.425, 0.505, 6)]:
        for il, z_lam in enumerate([0.256, 0.280, 0.304]):
            g_lam = []
            for dz, dy in [(-0.0032, -0.034), (-0.0032, -0.011), (0.0032, -0.011), (0.0032, -0.034)]:
                row = []
                for i in range(n_pts):
                    s = s0 + (s1 - s0) * i / (n_pts - 1)
                    p = bumper_pt(s, z_lam + dz)
                    p.y += dy
                    row.append(p)
                g_lam.append(row)
            objs.append(create_mesh_object(f"Front_Lower_Slat_{sec_tag}_{il+1}", build_grid_bmesh(g_lam, closed_u=True),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # Компактные прямоугольно-овальные противотуманные фары BMW E38 (|x| = 0.565, Z = 0.282!)
    for side, tag in [(-1, "L"), (1, "R")]:
        xf = side * 0.565
        zf = 0.282
        yf = BS.eval_front_face_y(xf, zf) - 0.014
        rot_f = (0.0, 0.0, -side * 0.20)
        objs.append(make_box(f"Front_FogLight_Housing_{tag}", size=(0.145, 0.044, 0.068),
                             location=(xf, yf - 0.008, zf), rotation=rot_f, bevel=0.012,
                             mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_box(f"Front_FogLight_Reflector_{tag}", size=(0.124, 0.022, 0.048),
                             location=(xf, yf - 0.004, zf), rotation=rot_f, bevel=0.008,
                             mat_name="mirror_chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_FogLight_Bulb_{tag}", radius=0.010, depth=0.016,
                                  segments=16, axis="Y", location=(xf, yf + 0.002, zf),
                                  rotation=rot_f, mat_name="chrome", col=col, parent=parent))
        objs.append(make_box(f"Front_FogLight_Lens_{tag}", size=(0.132, 0.008, 0.054),
                             location=(xf, yf + 0.011, zf), rotation=rot_f, bevel=0.008,
                             mat_name="glass_headlight", col=col, parent=parent))

    return objs


def _build_rear_bumper_e38(col, parent=None):
    """
    Задний бампер BMW E38 (1998 Facelift):
    - Плавная широкая белая скорлупа с аккуратным подрезом снизу (глушители строго ВНУТРИ контура!);
    - Чёрный защитный молдинг + сплошная хромовая верхняя полоса Chrom-Line + 4 датчика PDC;
    - Крупная конформная надпись DriveSim.org по центру ниже молдинга!
    """
    objs = []
    n_s = 68

    def rbumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.818 * math.sin(u * math.pi * 0.5))
            y = BS.eval_rear_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_rear_face_y(0.818, z)
            dz_r = z - S.TIRE_RADIUS
            y_arch_end = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.818 + 0.048 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Белая основная скорлупа заднего бампера (Z = 0.284 .. 0.562)
    z_levels = [0.284, 0.340, 0.422, 0.468, 0.514, 0.550, 0.562]
    grid_rb = []
    for z in z_levels:
        row = [rbumper_pt(-1.0 + 2.0 * i / (n_s - 1), z) for i in range(n_s)]
        grid_rb.append(row)
    shelf = []
    for i, p in enumerate(grid_rb[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.052 * max(0.0, 1.0 - (abs(s) / 0.80) ** 2) + 0.014
        shelf.append(Vector((p.x * (1.0 - 0.03 * (1.0 - abs(s))), p.y + fl, 0.562)))
    grid_rb.append(shelf)
    rb_obj = create_mesh_object("Rear_Bumper_White", build_grid_bmesh(grid_rb),
                                mat_name="paint_alpine_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(rb_obj, levels=1, render_levels=1)
    objs.append(rb_obj)

    # 2. Нижняя тёмная юбка-подзор заднего бампера (Z = 0.214 .. 0.283 — закрывает выпуск V8 чисто!)
    z_val = [0.214, 0.238, 0.262, 0.283]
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

    # 3. Сплошной чёрный молдинг + сплошная хромовая верхняя полоса Chrom-Line + 4 датчика PDC
    s_all = [-0.96 + 1.92 * k / 54.0 for k in range(55)]
    g_rrub = []
    for z_off, prot in [(0.458, 0.003), (0.462, 0.014), (0.494, 0.014), (0.498, 0.003)]:
        row = []
        for s in s_all:
            p = rbumper_pt(s, z_off)
            n_out = Vector((p.x, min(0.0, p.y + 1.85), 0.0)).normalized()
            row.append(p + n_out * prot)
        g_rrub.append(row)
    objs.append(create_mesh_object("Rear_Bumper_RubStrip", build_grid_bmesh(g_rrub),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=45.0))

    g_rchr = []
    for z_off, prot in [(0.499, 0.005), (0.501, 0.0165), (0.511, 0.0165), (0.514, 0.005)]:
        row = []
        for s in s_all:
            p = rbumper_pt(s, z_off)
            n_out = Vector((p.x, min(0.0, p.y + 1.85), 0.0)).normalized()
            row.append(p + n_out * prot)
        g_rchr.append(row)
    objs.append(create_mesh_object("Rear_Bumper_Chrome_Bar", build_grid_bmesh(g_rchr),
                                   mat_name="chrome", col=col, parent=parent,
                                   smooth=True, edge_split_deg=40.0))

    for idx, x_pdc in enumerate([-0.58, -0.24, 0.24, 0.58]):
        y_pdc = BS.eval_rear_face_y(x_pdc, 0.478) - 0.0155
        objs.append(make_cylinder(f"Rear_PDC_Sensor_{idx+1}", radius=0.011, depth=0.005,
                                  segments=16, axis="Y", location=(x_pdc, y_pdc, 0.478),
                                  mat_name="gloss_black", col=col, parent=parent))

    # 4. Крупная конформная надпись "DriveSim.org" по центру заднего бампера
    nu_d, nv_d = 18, 6
    u_vals_rb = [k / (nu_d - 1) for k in range(nu_d)]
    v_vals_rb = [k / (nv_d - 1) for k in range(nv_d)]
    g_dec_rb = []
    for v in v_vals_rb:
        zz = 0.308 + v * (0.442 - 0.308)
        row = []
        for u in u_vals_rb:
            xx = -0.46 + u * 0.92
            yy = BS.eval_rear_face_y(xx, zz) - 0.0045
            row.append(Vector((xx, yy, zz)))
        g_dec_rb.append(row)
    objs.append(_make_conformal_decal("Rear_Bumper_Decal_DriveSim", g_dec_rb, u_vals_rb, v_vals_rb,
                                      "decal_drivesim", col=col, parent=parent, flip_normal=False))

    return objs


def _build_roof_pillars_sills_jambs(col, parent=None):
    """
    Крыша с открытым люком, окрашенные рестайлинговые пороги E38, стойки A/B/C
    (с фирменным изгибом Хофмайстера!), дверные проёмы, водосток багажника и лючок бензобака!
    """
    objs = []

    # 1. Крыша (4 патча вокруг выреза люка X in [-0.36, 0.36], Y in [-0.36, +0.02])
    def make_roof_patch(name, x0, x1, y0, y1, nx=14, ny=10):
        grid = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr_lim, _, _ = BS.eval_greenhouse_rail(y)
            xr_roof = xr_lim - 0.052
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_roof, x0) if abs(x0) > 0.52 else x0
                xb = math.copysign(xr_roof, x1) if abs(x1) > 0.52 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y))))
            grid.append(row)
        return create_mesh_object(name, build_grid_bmesh(grid, flange_depth=0.012, flange_dir=(0, 0, -1)),
                                  mat_name="paint_alpine_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)

    objs.append(make_roof_patch("Roof_Front_Header", -0.64,  0.64,  0.022,  0.145, nx=20, ny=6))
    objs.append(make_roof_patch("Roof_Rear_Panel",   -0.65,  0.65, -0.960, -0.362, nx=20, ny=14))
    objs.append(make_roof_patch("Roof_Side_Strip_L", -0.64, -0.362, -0.360, 0.020, nx=6, ny=12))
    objs.append(make_roof_patch("Roof_Side_Strip_R",  0.362, 0.64, -0.360, 0.020, nx=6, ny=12))

    # Плотный прямоугольный уплотнитель открытого проёма люка (без перелёта сплайна!)
    sun_pts = []
    for k in range(7):
        x = -0.354 + 0.708 * k / 6.0
        sun_pts.append(Vector((x, 0.014, BS.eval_roof_z(x, 0.014) - 0.005)))
    for k in range(1, 7):
        y = 0.014 + (-0.354 - 0.014) * k / 6.0
        sun_pts.append(Vector((0.354, y, BS.eval_roof_z(0.354, y) - 0.005)))
    for k in range(1, 7):
        x = 0.354 - 0.708 * k / 6.0
        sun_pts.append(Vector((x, -0.354, BS.eval_roof_z(x, -0.354) - 0.005)))
    for k in range(1, 6):
        y = -0.354 + (0.014 - (-0.354)) * k / 6.0
        sun_pts.append(Vector((-0.354, y, BS.eval_roof_z(-0.354, y) - 0.005)))
    objs.append(make_tube_along_points("Sunroof_Opening_Seal", sun_pts, radius=0.0055, segments=8,
                                       samples=len(sun_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Пороги (рестайлинг 1998 — окрашенные в Alpinweiß III!), стойки A/B/C и дверные проёмы
    for side, tag in [(-1, "L"), (1, "R")]:
        g_sill = []
        for z, x_in in [
            (0.200, 0.002), (0.228, 0.000), (0.258, 0.000),
            (0.259, 0.056), (0.244, 0.118), (0.232, 0.150)
        ]:
            row = []
            for iy in range(26):
                y = -1.070 + (1.070 + 1.070) * iy / 25.0
                x = BS.eval_body_side_x(y, min(z, 0.258), include_wheel_flare=False) - x_in
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        objs.append(create_mesh_object(f"Body_Sill_{tag}", build_grid_bmesh(g_sill),
                                       mat_name="paint_alpine_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        g_bsk = []
        for z, dx in [(0.165, 0.060), (0.172, 0.008), (0.199, 0.001)]:
            row = []
            for iy in range(22):
                y = -1.068 + (1.068 + 1.068) * iy / 21.0
                x = BS.eval_body_side_x(y, max(z, 0.170), include_wheel_flare=False) - dx
                row.append(Vector((side * x, y, z)))
            g_bsk.append(row)
        objs.append(create_mesh_object(f"Sill_Black_Skirt_{tag}", build_grid_bmesh(g_bsk),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Хромированные накладки порогов BMW (строго заподлицо на верхней полке Body_Sill!)
        for y_sc, ln, dtag in [(0.34, 0.60, "Front"), (-0.64, 0.48, "Rear")]:
            objs.append(make_box(f"Door_Scuff_Plate_{dtag}_{tag}", size=(0.050, ln, 0.005),
                                 location=(side * 0.818, y_sc, 0.256), bevel=0.001,
                                 mat_name="chrome", col=col, parent=parent))

        # 3. Силовая стойка A + верхняя дуга крыши CantRail (от Y=0.855 назад до Y=-0.962)
        n_arc = 32
        g_frame = []
        sec_offsets = [(-0.002, 0.000), (0.006, -0.017), (-0.022, -0.018), (-0.050, -0.020), (-0.050, -0.004)]
        for so_x, so_z in sec_offsets:
            row = []
            for k in range(n_arc):
                y = 0.855 - (0.855 - (-0.962)) * k / (n_arc - 1)
                xr, zr, _ = BS.eval_greenhouse_rail(y)
                px = side * (xr + so_x)
                pz = max(BS.eval_z_belt(y) - 0.002, zr + so_z)
                row.append(Vector((px, y, pz)))
            g_frame.append(row)
        objs.append(create_mesh_object(f"Body_CantRail_PillarA_{tag}",
                                       build_grid_bmesh(g_frame, closed_u=True),
                                       mat_name="paint_alpine_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # 4. КУЛЬТОВАЯ C-СТОЙКА BMW E38 С ИЗГИБОМ ХОФМАЙСТЕРА (Hofmeister Kink)!
        g_cp = []
        _, zr_fc_top, _ = BS.eval_greenhouse_rail(-0.962)
        for iz in range(16):
            tz = iz / 15.0
            # Передняя кромка C-стойки точно повторяет изгиб Хофмайстера BS.eval_hofmeister_kink_y(tz)!
            y_fc = BS.eval_hofmeister_kink_y(tz)
            y_rc = -1.732 * (1.0 - tz) + (-0.976) * tz
            z0 = (BS.eval_z_belt(y_fc) + 0.002) * (1.0 - tz) + zr_fc_top * tz
            _, z1, _ = BS.eval_greenhouse_rail(y_rc)
            row = []
            for iy in range(14):
                ty = iy / 13.0
                y = y_fc * (1.0 - ty) + y_rc * ty
                z = z0 * (1.0 - ty) + z1 * ty
                x = BS.eval_greenhouse_side_x(y, z)
                row.append(Vector((side * x, y, z)))
            g_cp.append(row)
        objs.append(create_mesh_object(f"Body_Pillar_C_Panel_{tag}",
                                       build_grid_bmesh(g_cp, flange_depth=0.042, flange_dir=(-side, 0, 0)),
                                       mat_name="paint_alpine_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=55.0))

        # Нижняя стойка A + полная стойка B + задняя арка C-jamb
        objs.append(make_box(f"Body_Pillar_A_Lower_Jamb_{tag}", size=(0.098, 0.098, 0.65),
                             location=(side * 0.822, 0.865, 0.585), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Body_Pillar_B_Lower_{tag}", size=(0.096, 0.138, 0.68),
                             location=(side * 0.822, S.Y_B_PILLAR, 0.590), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        g_bp = []
        for iz in range(8):
            t = iz / 7.0
            z = 0.905 + t * (1.372 - 0.905)
            x_out = BS.eval_greenhouse_side_x(S.Y_B_PILLAR, z) - 0.010
            g_bp.append([
                Vector((side * x_out, S.Y_B_PILLAR + 0.040, z)),
                Vector((side * x_out, S.Y_B_PILLAR - 0.040, z)),
                Vector((side * (x_out - 0.064), S.Y_B_PILLAR - 0.036, z)),
                Vector((side * (x_out - 0.064), S.Y_B_PILLAR + 0.036, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_B_Upper_{tag}", build_grid_bmesh(g_bp, closed_v=True),
                                       mat_name="gloss_black", col=col, parent=parent, smooth=False))

        g_cj = []
        for k in range(11):
            ang = math.radians(5 + 62.0 * k / 10.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = max(0.258, min(0.930, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
            x_o = BS.eval_body_side_x(y_j, z_j) - 0.012
            g_cj.append([
                Vector((side * x_o, y_j, z_j)),
                Vector((side * (x_o - 0.088), y_j, z_j)),
                Vector((side * (x_o - 0.088), y_j - 0.055, z_j)),
                Vector((side * x_o, y_j - 0.055, z_j)),
            ])
        for k in range(1, 6):
            t_v = k / 5.0
            y_j = S.Y_DOOR_R_REAR
            z_j = 0.715 * (1.0 - t_v) + BS.eval_z_belt(y_j) * t_v
            x_o = BS.eval_body_side_x(y_j, z_j) - 0.012
            g_cj.append([
                Vector((side * x_o, y_j, z_j)),
                Vector((side * (x_o - 0.088), y_j, z_j)),
                Vector((side * (x_o - 0.088), y_j - 0.055, z_j)),
                Vector((side * x_o, y_j - 0.055, z_j)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_Lower_Jamb_{tag}", build_grid_bmesh(g_cj, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Резиновые уплотнители переднего и заднего дверных проёмов (строго по металлическим фланцам!)
        f_seal_pts = []
        for k in range(9):
            y_p = (S.Y_B_PILLAR + 0.068) + (0.822 - (S.Y_B_PILLAR + 0.068)) * k / 8.0
            x_p = BS.eval_body_side_x(y_p, 0.258, include_wheel_flare=False) - 0.056
            f_seal_pts.append(Vector((side * x_p, y_p, 0.263)))
        z_a_base = BS.eval_z_belt(0.822)
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.263 * (1.0 - t) + z_a_base * t
            x_p = BS.eval_body_side_x(0.822, z_p, include_wheel_flare=False) - 0.052
            f_seal_pts.append(Vector((side * x_p, 0.822, z_p)))
        y_b_front = S.Y_B_PILLAR + 0.052
        for k in range(1, 17):
            t = k / 16.0
            y_p = 0.822 * (1.0 - t) + y_b_front * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            f_seal_pts.append(Vector((side * (xr - 0.036), y_p, max(BS.eval_z_belt(y_p), zr - 0.021))))
        _, zr_bf, _ = BS.eval_greenhouse_rail(y_b_front)
        for k in range(1, 8):
            t = k / 7.0
            z_p = (zr_bf - 0.021) * (1.0 - t) + 0.905 * t
            x_p = BS.eval_greenhouse_side_x(y_b_front, z_p) - 0.038
            f_seal_pts.append(Vector((side * x_p, y_b_front, z_p)))
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.905 * (1.0 - t) + 0.263 * t
            x_p = BS.eval_body_side_x(S.Y_B_PILLAR + 0.068, z_p, include_wheel_flare=False) - 0.056
            f_seal_pts.append(Vector((side * x_p, S.Y_B_PILLAR + 0.068, z_p)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_seal_pts,
                                           radius=0.0065, segments=8, samples=len(f_seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        r_seal_pts = []
        y_b_rear = S.Y_B_PILLAR - 0.052
        for k in range(7):
            t = k / 6.0
            z_p = 0.263 * (1.0 - t) + 0.905 * t
            x_p = BS.eval_body_side_x(S.Y_B_PILLAR - 0.068, z_p, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_p, S.Y_B_PILLAR - 0.068, z_p)))
        _, zr_br, _ = BS.eval_greenhouse_rail(y_b_rear)
        for k in range(1, 8):
            t = k / 7.0
            z_p = 0.905 * (1.0 - t) + (zr_br - 0.021) * t
            x_p = BS.eval_greenhouse_side_x(y_b_rear, z_p) - 0.038
            r_seal_pts.append(Vector((side * x_p, y_b_rear, z_p)))
        for k in range(1, 13):
            t = k / 12.0
            y_p = y_b_rear * (1.0 - t) + (-0.962) * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            r_seal_pts.append(Vector((side * (xr - 0.036), y_p, zr - 0.021)))
        for k in range(1, 13):
            tz = 1.0 - k / 12.0
            y_p = BS.eval_hofmeister_kink_y(tz)
            z_p = (BS.eval_z_belt(y_p) + 0.002) * (1.0 - tz) + (zr_fc_top - 0.020) * tz
            x_p = BS.eval_greenhouse_side_x(y_p, z_p) - 0.034
            r_seal_pts.append(Vector((side * x_p, y_p, z_p)))
        for k in range(1, 6):
            t_v = k / 5.0
            z_j = BS.eval_z_belt(S.Y_DOOR_R_REAR) * (1.0 - t_v) + 0.715 * t_v
            x_j = BS.eval_body_side_x(S.Y_DOOR_R_REAR, z_j, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_j, S.Y_DOOR_R_REAR, z_j)))
        for k in range(1, 11):
            ang = math.radians(67.0 - 62.0 * k / 10.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = max(0.263, min(0.930, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
            x_j = BS.eval_body_side_x(y_j, z_j, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_j, y_j, z_j)))
        y_arch_bot = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(math.radians(5.0))
        for k in range(1, 8):
            t = k / 7.0
            y_p = y_arch_bot * (1.0 - t) + (S.Y_B_PILLAR - 0.068) * t
            x_p = BS.eval_body_side_x(y_p, 0.258, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_p, y_p, 0.263)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Rear_{tag}", r_seal_pts,
                                           radius=0.0065, segments=8, samples=len(r_seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Ответные скобы замков дверей
        for (ys, zs, dtag) in [(S.Y_B_PILLAR + 0.055, 0.665, "Front"), (-1.140, 0.695, "Rear")]:
            objs.append(make_box(f"Door_Striker_Plate_{dtag}_{tag}", size=(0.008, 0.045, 0.068),
                                 location=(side * 0.862, ys, zs), bevel=0.002,
                                 mat_name="machined_steel", col=col, parent=parent))
            objs.append(make_box(f"Door_Striker_Loop_{dtag}_{tag}", size=(0.022, 0.010, 0.028),
                                 location=(side * 0.874, ys, zs), bevel=0.003,
                                 mat_name="chrome", col=col, parent=parent))

    # 5. Водосточный жёлоб багажника + уплотнитель строго по фланцу проёма (X = ±0.556)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_gut = []
        for iy in range(12):
            ty = iy / 11.0
            y_g = -1.725 * (1.0 - ty) + (-2.385) * ty
            z_deck = BS.eval_z_belt(y_g) - 0.020
            x_out = BS.eval_x_belt(y_g) - 0.014
            x_in = 0.556
            g_gut.append([
                Vector((side * x_out, y_g, z_deck - 0.002)),
                Vector((side * (x_in + 0.052), y_g, z_deck - 0.024)),
                Vector((side * (x_in + 0.010), y_g, z_deck - 0.024)),
                Vector((side * x_in,           y_g, z_deck)),
                Vector((side * (x_in - 0.014), y_g, z_deck - 0.028)),
            ])
        objs.append(create_mesh_object(f"Trunk_Gutter_Channel_{tag}", build_grid_bmesh(g_gut),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))
        g_vgut = []
        for iz in range(10):
            tz = iz / 9.0
            z_g = 0.568 * (1.0 - tz) + 0.896 * tz
            x_fl = 0.556
            x_tl = BS.eval_taillight_e38_in_x(z_g) + 0.004
            y_tl_front = BS.eval_rear_face_y(x_tl, z_g) + 0.048
            y_seal = BS.eval_rear_face_y(x_fl, z_g) + 0.032
            g_vgut.append([
                Vector((side * (x_tl + 0.010), y_tl_front, z_g)),
                Vector((side * (x_fl + 0.020), y_tl_front, z_g)),
                Vector((side * (x_fl + 0.012), y_seal + 0.014, z_g)),
                Vector((side * x_fl,           y_seal, z_g)),
                Vector((side * (x_fl - 0.014), y_seal + 0.022, z_g)),
            ])
        objs.append(create_mesh_object(f"Trunk_RearSide_FlangeWall_{tag}", build_grid_bmesh(g_vgut),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

    g_fgut = []
    for ix in range(12):
        x_g = -0.562 + 1.124 * ix / 11.0
        z_fg = BS.eval_roof_z(x_g, -1.730) - 0.020
        g_fgut.append([
            Vector((x_g, -1.718, z_fg + 0.002)),
            Vector((x_g, -1.732, z_fg - 0.022)),
            Vector((x_g, -1.748, z_fg - 0.022)),
            Vector((x_g, -1.754, z_fg)),
            Vector((x_g, -1.766, z_fg - 0.024)),
        ])
    objs.append(create_mesh_object("Trunk_Front_GutterChannel", build_grid_bmesh(g_fgut),
                                   mat_name="paint_white_inner", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    t_gutter_pts = []
    for k in range(11):
        x_g = -0.556 + 1.112 * k / 10.0
        z_fg = BS.eval_roof_z(x_g, -1.730) - 0.020
        t_gutter_pts.append(Vector((x_g, -1.754, z_fg + 0.002)))
    for k in range(1, 10):
        t = k / 9.0
        y_g = -1.754 * (1.0 - t) + (-2.385) * t
        t_gutter_pts.append(Vector((0.556, y_g, BS.eval_z_belt(y_g) - 0.018)))
    for k in range(1, 8):
        t = k / 7.0
        z_g = 0.896 * (1.0 - t) + 0.580 * t
        t_gutter_pts.append(Vector((0.556, BS.eval_rear_face_y(0.556, z_g) + 0.032, z_g)))
    for k in range(1, 11):
        x_g = 0.556 - 1.112 * k / 10.0
        t_gutter_pts.append(Vector((x_g, BS.eval_rear_face_y(x_g, 0.580) + 0.032, 0.580)))
    for k in range(1, 8):
        t = k / 7.0
        z_g = 0.580 * (1.0 - t) + 0.896 * t
        t_gutter_pts.append(Vector((-0.556, BS.eval_rear_face_y(0.556, z_g) + 0.032, z_g)))
    for k in range(1, 9):
        t = k / 9.0
        y_g = -2.385 * (1.0 - t) + (-1.754) * t
        t_gutter_pts.append(Vector((-0.556, y_g, BS.eval_z_belt(y_g) - 0.018)))
    objs.append(make_tube_along_points("Trunk_Opening_Seal", t_gutter_pts, radius=0.0072,
                                       segments=8, samples=len(t_gutter_pts), closed=True,
                                       mat_name="rubber_black", col=col, parent=parent))

    objs.append(make_box("Trunk_Rear_Valance_Panel", size=(1.12, 0.048, 0.26),
                         location=(0.0, -2.470, 0.425), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Trunk_Sill_Trim_Black", size=(1.08, 0.068, 0.020),
                         location=(0.0, -2.456, 0.568), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Trunk_Lock_Striker", size=(0.042, 0.018, 0.026),
                         location=(0.0, -2.480, 0.586), bevel=0.003,
                         mat_name="machined_steel", col=col, parent=parent))

    # 6. Прямоугольно-скруглённый лючок бензобака BMW E38 на правом заднем крыле (как на фото 05!)
    y_fuel, z_fuel = -1.945, 0.775
    x_fuel = BS.eval_body_side_x(y_fuel, z_fuel, include_wheel_flare=False) + 0.002
    objs.append(make_box("Fuel_Filler_Flap_R", size=(0.008, 0.165, 0.135),
                         location=(x_fuel, y_fuel, z_fuel), bevel=0.012,
                         mat_name="paint_alpine_white", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Pocket_R", radius=0.060, depth=0.065, segments=24,
                              axis="X", location=(x_fuel - 0.036, y_fuel, z_fuel),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Cap_Petrol", radius=0.028, depth=0.032, segments=20,
                              axis="X", location=(x_fuel - 0.028, y_fuel, z_fuel), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=parent))

    return objs


def _build_side_door(side, is_front, col, root_parent):
    """
    Дверь BMW E38 (FL, FR, RL, RR):
    - Class-A наружная панель Alpinweiß III + внутренний металлический каркас Door_Inner_MetalFrame на -side*0.068
      с flange_depth=0.012 (0 mm BVH!);
    - Оконная рама с точными нормалями ny_in, nz_in = (-tz/ln, ty/ln), на задней двери с
      ФИРМЕННЫМ ИЗГИБОМ ХОФМАЙСТЕРА (Hofmeister Kink!) и глянцевой чёрной стойкой форточки;
    - Плоская хромированная окантовка Chrom-Line по всей дуге и подоконной линии + БЕЗ СТЁКОЛ;
    - Чёрный защитный молдинг + хром-кант сверху, фирменные утопленные ручки E38, зеркала E38,
      и крупная виниловая деколь DriveSim.org на передних дверях!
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
        y_r = S.Y_DOOR_R_REAR  # -1.310 м — длинная представительская задняя дверь E38!

    piv_emp = make_empty(f"{d_name}_Pivot", location=pivot, col=col, parent=root_parent, size=0.03)
    pv = Vector(pivot)
    objs = []

    # 1. Наружная филёнка + внутренний каркас на -side * 0.068!
    ny, nz = 20, 14
    grid_outer = []
    grid_inner = []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row_o = []
        row_i = []
        for iy in range(ny):
            ty = iy / (ny - 1)
            z_b_est = 0.260 + tz * (0.930 - 0.260)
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
            z = 0.260 * (1.0 - tz) + z_belt * tz
            x_o = BS.eval_body_side_x(y, z, include_wheel_flare=True)
            row_o.append(Vector((side * x_o, y, z)) - pv)
            row_i.append(Vector((side * (x_o - 0.068), y, z)) - pv)
        grid_outer.append(row_o)
        grid_inner.append(row_i)

    bm_out = build_grid_bmesh(grid_outer, flange_depth=0.024, flange_dir=(-side, 0, 0))
    outer_obj = create_mesh_object(f"{d_name}_Outer_Skin", bm_out, mat_name="paint_alpine_white",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=50.0)
    add_subsurf(outer_obj, levels=1, render_levels=1)
    objs.append(outer_obj)

    # Внутренний стальной каркас двери Door_Inner_MetalFrame (на -side*0.068 с flange_depth=0.012) + замкнутые торцы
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

    # Отдельный внутренний силовой щит двери Door_Inner_MetalFrame (flange_depth=0.012 наружу к Outer_Skin для 0 mm BVH!)
    g_car = [[Vector((grid_inner[iz][iy].x + side * 0.002, grid_inner[iz][iy].y, grid_inner[iz][iy].z))
              for iy in range(2, ny - 2)] for iz in range(2, nz - 2)]
    objs.append(create_mesh_object(f"{d_name}_Inner_MetalFrame",
                                   build_grid_bmesh(g_car, flange_depth=0.012, flange_dir=(side, 0, 0)),
                                   mat_name="cast_aluminum", col=col, parent=piv_emp, smooth=True))

    # Трубчатый брус безопасности внутри двери
    y_mid_f = y_f - 0.012
    y_mid_r = (y_r + 0.012) if is_front else -1.045
    x_beam = side * (BS.eval_body_side_x(0.5 * (y_mid_f + y_mid_r), 0.50) - 0.040)
    objs.append(make_tube_along_points(
        f"{d_name}_Side_Impact_Beam",
        [Vector((x_beam, y_mid_f, 0.52)) - pv, Vector((x_beam, y_mid_r, 0.48)) - pv],
        radius=0.016, segments=12, samples=8, mat_name="forged_steel", col=col, parent=piv_emp
    ))

    # 2. МОНОЛИТНАЯ П-ОБРАЗНАЯ ОКОННАЯ РАМА ДВЕРИ С ТОЧНЫМИ НОРМАЛЯМИ ny_in, nz_in = (-tz/ln, ty/ln)
    #    И ФИРМЕННЫМ ИЗГИБОМ ХОФМАЙСТЕРА НА ЗАДНЕЙ ДВЕРИ!
    def _eval_frame_z_out(yy):
        _, zr, _ = BS.eval_greenhouse_rail(yy)
        return zr - 0.019

    outer_yz = []
    inner_yz = []
    is_bpillar_seg = []
    arch_indices = []

    if is_front:
        y_a0 = y_f - 0.006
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
            yi = max(yo + ny_in * w_fr, y_b0 + 0.044)
            zi = max(zo + nz_in * w_fr, BS.eval_z_belt(yi) + 0.014)
            if k == n_top - 1:
                yi, zi = y_b0 + 0.044, z_b_top - 0.025
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_bpillar_seg.append(False)
            arch_indices.append(len(outer_yz) - 1)
        for k in range(1, 11):
            t = k / 10.0
            outer_yz.append((y_b0, (z_b_top - 0.004) * (1.0 - t) + z_b_bot * t))
            inner_yz.append((y_b0 + 0.044, (z_b_top - 0.025) * (1.0 - t) + (z_b_bot + 0.006) * t))
            is_bpillar_seg.append(True)
    else:
        y_b0 = y_f - 0.003
        y_c_top = -0.958
        z_b_bot = BS.eval_z_belt(y_b0) + 0.006
        z_b_top = _eval_frame_z_out(y_b0)
        z_c_top = _eval_frame_z_out(y_c_top)
        for k in range(10):
            t = k / 10.0
            outer_yz.append((y_b0, z_b_bot * (1.0 - t) + (z_b_top - 0.004) * t))
            inner_yz.append((y_b0 - 0.042, (z_b_bot + 0.006) * (1.0 - t) + (z_b_top - 0.025) * t))
            is_bpillar_seg.append(True)
        n_roof = 14
        n_c = 16
        raw_out = []
        for k in range(n_roof):
            t = k / (n_roof - 1)
            yy = y_b0 * (1.0 - t) + y_c_top * t
            raw_out.append((yy, _eval_frame_z_out(yy)))
        # Спуск по C-стойке строго по кривой изгиба Хофмайстера BS.eval_hofmeister_kink_y(tz)!
        for k in range(1, n_c + 1):
            tz = 1.0 - k / n_c
            yy = BS.eval_hofmeister_kink_y(tz) + 0.005
            z_cb = BS.eval_z_belt(yy) + 0.006
            zz = z_cb * (1.0 - tz) + z_c_top * tz
            raw_out.append((yy, zz))
        n_tot_r = len(raw_out)
        for k in range(n_tot_r):
            yo, zo = raw_out[k]
            yp, zp = raw_out[max(0, k - 1)]
            yn, zn = raw_out[min(n_tot_r - 1, k + 1)]
            ty_t, tz_t = yn - yp, zn - zp
            ln = max(1e-5, math.hypot(ty_t, tz_t))
            ny_in, nz_in = (-tz_t / ln, ty_t / ln)
            w_fr = 0.026 if k < n_roof else (0.026 + 0.010 * ((k - n_roof + 1) / n_c))
            yi = min(yo + ny_in * w_fr, y_b0 - 0.042)
            zi = max(zo + nz_in * w_fr, BS.eval_z_belt(yi) + 0.012)
            if k == 0:
                yi, zi = y_b0 - 0.042, z_b_top - 0.025
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_bpillar_seg.append(False)
            arch_indices.append(len(outer_yz) - 1)

    bm_wf = bmesh.new()
    wf_rings = []
    n_wf_pts = len(outer_yz)
    for k in range(n_wf_pts):
        yo, zo = outer_yz[k]
        yi, zi = inner_yz[k]
        xo = BS.eval_greenhouse_side_x(yo, zo) - 0.004
        xi = BS.eval_greenhouse_side_x(yi, zi) - 0.004
        dx_bp = 0.003 if is_bpillar_seg[k] else 0.0
        sec = [
            Vector((side * (xo + dx_bp),       yo, zo)) - pv,
            Vector((side * (xi + dx_bp + 0.001), yi, zi)) - pv,
            Vector((side * (xi - 0.005),       yi, zi)) - pv,
            Vector((side * (xi - 0.024),       yi, zi)) - pv,
            Vector((side * (xo - 0.026),       yo, zo)) - pv,
            Vector((side * (xo - 0.010),       yo, zo)) - pv,
        ]
        wf_rings.append([bm_wf.verts.new(p) for p in sec])
    for k in range(n_wf_pts - 1):
        bp_face = is_bpillar_seg[k] and is_bpillar_seg[k + 1]
        for j in range(6):
            j2 = (j + 1) % 6
            f = bm_wf.faces.new((wf_rings[k][j], wf_rings[k + 1][j], wf_rings[k + 1][j2], wf_rings[k][j2]))
            f.material_index = 1 if (bp_face and j in (0, 1, 5)) else 0
    bm_wf.faces.new(tuple(wf_rings[0]))
    bm_wf.faces.new(tuple(reversed(wf_rings[-1])))
    bmesh.ops.recalc_face_normals(bm_wf, faces=bm_wf.faces)
    m_wf = bpy.data.meshes.new(f"{d_name}_Window_Frame")
    bm_wf.to_mesh(m_wf)
    bm_wf.free()
    set_smooth(m_wf)
    wf_o = bpy.data.objects.new(f"{d_name}_Window_Frame", m_wf)
    wf_o.data.materials.append(get_material("paint_alpine_white"))
    wf_o.data.materials.append(get_material("gloss_black"))
    col.objects.link(wf_o)
    wf_o.parent = piv_emp
    es_wf = wf_o.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es_wf.split_angle = math.radians(42.0)
    objs.append(wf_o)

    # Чёрный резиновый жёлоб-направляющая проёма окна (без стекла!)
    g_ch = []
    for k in range(n_wf_pts):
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

    # Плоская полированная хромовая окантовка Chrom-Line вдоль дуги окна и изгиба Хофмайстера!
    g_chr_arch = []
    for idx_k in arch_indices:
        yo, zo = outer_yz[idx_k]
        yi, zi = inner_yz[idx_k]
        dy_c, dz_c = yi - yo, zi - zo
        ln_c = max(1e-5, math.hypot(dy_c, dz_c))
        uy, uz = dy_c / ln_c, dz_c / ln_c
        y0_c, z0_c = yo + uy * 0.001, zo + uz * 0.001
        y1_c, z1_c = yo + uy * 0.012, zo + uz * 0.012
        x0_c = BS.eval_greenhouse_side_x(y0_c, z0_c) - 0.003
        x1_c = BS.eval_greenhouse_side_x(y1_c, z1_c) - 0.003
        g_chr_arch.append([
            Vector((side * (x0_c + 0.0005), y0_c, z0_c)) - pv,
            Vector((side * (x0_c + 0.0045), y0_c + uy * 0.0015, z0_c + uz * 0.0015)) - pv,
            Vector((side * (x1_c + 0.0045), y1_c - uy * 0.0015, z1_c - uz * 0.0015)) - pv,
            Vector((side * (x1_c + 0.0005), y1_c, z1_c)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Chrome_Window_Arch", build_grid_bmesh(g_chr_arch, closed_v=True),
                                   mat_name="chrome", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=40.0))

    # Нижний подоконный уплотнитель + хромовая планка Chrom-Line
    y_sill_f = y_f - 0.004
    y_sill_r = (y_r + 0.003) if is_front else (BS.eval_hofmeister_kink_y(0.0) + 0.004)
    g_bsl, g_chr_sill = [], []
    for k in range(16):
        t = k / 15.0
        yy = y_sill_f * (1.0 - t) + y_sill_r * t
        zb = BS.eval_z_belt(yy)
        xb = BS.eval_x_belt(yy)
        g_bsl.append([
            Vector((side * (xb - 0.002), yy, zb + 0.001)) - pv,
            Vector((side * (xb - 0.002), yy, zb + 0.015)) - pv,
            Vector((side * (xb - 0.024), yy, zb + 0.015)) - pv,
            Vector((side * (xb - 0.024), yy, zb + 0.001)) - pv,
        ])
        g_chr_sill.append([
            Vector((side * (xb + 0.0005), yy, zb + 0.002)) - pv,
            Vector((side * (xb + 0.0045), yy, zb + 0.0035)) - pv,
            Vector((side * (xb + 0.0045), yy, zb + 0.0125)) - pv,
            Vector((side * (xb + 0.0005), yy, zb + 0.014)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Belt_RubberSeal", build_grid_bmesh(g_bsl, closed_v=True),
                                   mat_name="rubber_black", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))
    objs.append(create_mesh_object(f"{d_name}_Chrome_Window_Sill", build_grid_bmesh(g_chr_sill, closed_v=True),
                                   mat_name="chrome", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=40.0))

    # Глянцево-чёрная вертикальная стойка задней форточки (перед изгибом Хофмайстера, как на фото 05!)
    if not is_front:
        y_div = -1.045
        z_div_bot = BS.eval_z_belt(y_div) + 0.014
        z_div_top = _eval_frame_z_out(y_div) - 0.022
        g_qbar = []
        for iz in range(8):
            tz = iz / 7.0
            zz = z_div_bot * (1.0 - tz) + z_div_top * tz
            xg = BS.eval_greenhouse_side_x(y_div, zz) - 0.005
            g_qbar.append([
                Vector((side * (xg + 0.001), y_div + 0.009, zz)) - pv,
                Vector((side * (xg + 0.001), y_div - 0.009, zz)) - pv,
                Vector((side * (xg - 0.015), y_div - 0.008, zz)) - pv,
                Vector((side * (xg - 0.015), y_div + 0.008, zz)) - pv,
            ])
        objs.append(create_mesh_object(f"{d_name}_QuarterGlass_Bar", build_grid_bmesh(g_qbar, closed_v=True),
                                       mat_name="gloss_black", col=col, parent=piv_emp,
                                       smooth=True, edge_split_deg=42.0))

    # 3. Крупная конформная надпись "DriveSim.org" на ОБЕИХ ПЕРЕДНИХ ДВЕРЯХ
    if is_front:
        nu_d, nv_d = 18, 6
        u_vals_fd = [k / (nu_d - 1) for k in range(nu_d)]
        v_vals_fd = [k / (nv_d - 1) for k in range(nv_d)]
        g_dec_fd = []
        for v in v_vals_fd:
            zz = 0.515 + v * (0.715 - 0.515)
            row = []
            for u in u_vals_fd:
                yy = (0.76 - u * 0.78) if side < 0 else (-0.02 + u * 0.78)
                xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0024
                row.append(Vector((side * xx, yy, zz)) - pv)
            g_dec_fd.append(row)
        objs.append(_make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec_fd, u_vals_fd, v_vals_fd,
                                          "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 4. Чёрный защитный молдинг двери + хромовый верхний кант Chrom-Line (как на фото 04/05!)
    y_m_start = y_f - 0.008
    y_m_end = (y_r + 0.008) if is_front else -1.040
    for specs_m, mat_nm, suf in [
        ([(0.432, 0.003), (0.436, 0.013), (0.466, 0.013), (0.470, 0.003)], "trim_black_matte", "RubStrip"),
        ([(0.471, 0.004), (0.473, 0.015), (0.482, 0.015), (0.484, 0.004)], "chrome",           "Chrome_Strip"),
    ]:
        g_dm = []
        for z_m, prot in specs_m:
            row = []
            for iy in range(14):
                y = y_m_start + (y_m_end - y_m_start) * iy / 13.0
                xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
                row.append(Vector((side * xm, y, z_m)) - pv)
            g_dm.append(row)
        objs.append(create_mesh_object(f"{d_name}_{suf}", build_grid_bmesh(g_dm),
                                       mat_name=mat_nm, col=col, parent=piv_emp,
                                       smooth=True, edge_split_deg=42.0))

    # 5. Фирменные утопленные ручки дверей BMW E38 (овальная чёрная ниша + гладкий окрашенный рычажок!)
    y_h = -0.025 if is_front else -0.975
    z_h = 0.775 if is_front else 0.790
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    objs.append(make_box(f"{d_name}_Handle_PocketBezel", size=(0.010, 0.168, 0.056),
                         location=Vector((side * (x_h + 0.001), y_h, z_h)) - pv, bevel=0.016, bevel_segs=3,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    g_hdl = []
    h_profile_y = [0.064, 0.048, 0.020, -0.018, -0.046, -0.060]
    h_profile_x = [0.000, 0.015, 0.020,  0.020,  0.015,  0.000]
    sec_xz = [(-0.0045, -0.011), (0.0045, -0.011), (0.0045, 0.011), (-0.0045, 0.011)]
    for iy_h in range(len(h_profile_y)):
        yy = y_h + h_profile_y[iy_h]
        xx_c = BS.eval_body_side_x(yy, z_h, include_wheel_flare=False) + h_profile_x[iy_h]
        g_hdl.append([Vector((side * (xx_c + sx), yy, z_h + sz)) - pv for (sx, sz) in sec_xz])
    hdl_o = create_mesh_object(f"{d_name}_Exterior_Handle", build_grid_bmesh(g_hdl, closed_v=True),
                               mat_name="paint_alpine_white", col=col, parent=piv_emp, smooth=True)
    add_subsurf(hdl_o, 1, 2)
    objs.append(hdl_o)
    if is_front and side < 0:
        objs.append(make_cylinder(f"{d_name}_Key_Cylinder", radius=0.005, depth=0.006, segments=16,
                                  axis="X", location=Vector((side * (x_h + 0.008), y_h - 0.068, z_h)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))

    # 6. Обтекаемые боковые зеркала BMW E38 (Alpinweiß III + утопленное зеркальное полотно!)
    if is_front:
        y_mir = 0.725
        z_mir = 0.922
        x_mir_base = BS.eval_greenhouse_side_x(y_mir, z_mir)
        objs.append(make_box(f"{d_name}_Mirror_Sail", size=(0.022, 0.115, 0.086),
                             location=Vector((side * (x_mir_base - 0.005), y_mir + 0.008, z_mir - 0.010)) - pv,
                             bevel=0.006, mat_name="gloss_black", col=col, parent=piv_emp))
        objs.append(make_box(f"{d_name}_Mirror_Arm", size=(0.058, 0.046, 0.026),
                             location=Vector((side * (x_mir_base + 0.026), y_mir - 0.012, z_mir - 0.008)) - pv,
                             bevel=0.006, mat_name="paint_alpine_white", col=col, parent=piv_emp))
        mir_loc = Vector((side * (x_mir_base + 0.112), y_mir - 0.024, z_mir + 0.008)) - pv
        g_mir = []
        n_ring = 28
        rings = [
            ( 0.056, 0.008, 0.006), ( 0.046, 0.048, 0.034), ( 0.024, 0.076, 0.048),
            (-0.002, 0.086, 0.053), (-0.024, 0.086, 0.052), (-0.028, 0.082, 0.050),
            (-0.027, 0.076, 0.045), (-0.016, 0.072, 0.042), (-0.014, 0.005, 0.004),
        ]
        for yy, rx, rz in rings:
            row = []
            for k in range(n_ring):
                a = 2.0 * math.pi * k / n_ring
                ca, sa = math.cos(a), math.sin(a)
                sx = math.copysign(abs(ca) ** 0.80, ca) * rx
                sz = math.copysign(abs(sa) ** 0.80, sa) * rz
                t_out = max(0.0, (sx * side + rx) / max(2.0 * rx, 0.01))
                sz *= (1.0 - 0.12 * (t_out ** 1.5))
                row.append(Vector((sx, yy, sz)))
            g_mir.append(row)
        mir_o = create_mesh_object(f"{d_name}_Mirror_Housing", build_grid_bmesh(g_mir, closed_v=True),
                                   mat_name="paint_alpine_white", col=col, parent=piv_emp,
                                   smooth=True, location=mir_loc, rotation=(0.0, 0.0, side * 0.14))
        add_subsurf(mir_o, 1, 2)
        objs.append(mir_o)

        def _make_superellipse_plate(pname, rx_p, rz_p, y_front, y_back, mat_nm):
            g_pl = []
            for yy, sc in [(y_front, 0.05), (y_front, 1.0), (y_back, 1.0), (y_back, 0.05)]:
                row = []
                for k in range(n_ring):
                    a = 2.0 * math.pi * k / n_ring
                    ca, sa = math.cos(a), math.sin(a)
                    sx = math.copysign(abs(ca) ** 0.80, ca) * rx_p * sc
                    sz = math.copysign(abs(sa) ** 0.80, sa) * rz_p * sc
                    t_out = max(0.0, (sx * side + rx_p) / max(2.0 * rx_p, 0.01))
                    sz *= (1.0 - 0.12 * (t_out ** 1.5))
                    row.append(Vector((sx, yy, sz)))
                g_pl.append(row)
            return create_mesh_object(pname, build_grid_bmesh(g_pl, closed_v=True),
                                      mat_name=mat_nm, col=col, parent=piv_emp,
                                      smooth=True, edge_split_deg=40.0,
                                      location=mir_loc, rotation=(0.0, 0.0, side * 0.14))

        objs.append(_make_superellipse_plate(f"{d_name}_Mirror_FrameInner", 0.066, 0.037, -0.0215, -0.0245, "trim_black_matte"))
        objs.append(_make_superellipse_plate(f"{d_name}_Mirror_Glass",      0.062, 0.035, -0.0248, -0.0268, "mirror_chrome"))

    # 7. Кованые петли, резиновая гофра проводки, ограничитель и замок двери
    for hz in [0.405, 0.725]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.048, 0.042, 0.056),
                             location=Vector((side * 0.848, y_f - 0.004, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.006, depth=0.062,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.858, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.015, depth=0.075, segments=14,
                              axis="Y", location=Vector((side * 0.832, y_f + 0.015, 0.625)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Check_Strap", size=(0.018, 0.085, 0.022),
                         location=Vector((side * 0.845, y_f + 0.022, 0.555)) - pv, bevel=0.003,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    y_latch = (y_r + 0.012) if is_front else -1.140
    z_latch = 0.665 if is_front else 0.695
    x_latch = BS.eval_body_side_x(y_latch, z_latch, include_wheel_flare=False) - 0.035
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.026, 0.018, 0.085),
                         location=Vector((side * x_latch, y_latch, z_latch)) - pv, bevel=0.003,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_hood(col, root_parent):
    """
    Длинный капот V8 BMW 7 Series E38 (1.37 м):
    - Class-A наружная панель Alpinweiß III с фирменными рёбрами от «ноздрей» к A-стойкам;
    - Круглая 3D-эмблема BMW над центром «ноздрей»;
    - Крупная конформная надпись DriveSim.org на капоте;
    - Внутренний каркас жёсткости, шумоизоляция, двойные газовые упоры, петли и замки!
    """
    pv = Vector(S.PIVOT_HOOD)
    piv_emp = make_empty("Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=root_parent, size=0.14)
    objs = []

    nx, ny = 28, 24
    y_start = S.Y_COWL + 0.038     # +0.893
    y_end = S.Y_GRILLE_TOP - 0.002  # +2.266

    grid_h = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = y_start + (y_end - y_start) * ty
        x_lim = BS.eval_hood_seam_x(y)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            row.append(Vector((x, y, BS.eval_hood_z(x, y))) - pv)
        grid_h.append(row)

    bm_h = build_grid_bmesh(grid_h, flange_depth=0.018, flange_dir=(0, 0, -1))
    hood_obj = create_mesh_object("Hood_Outer_Skin", bm_h, mat_name="paint_alpine_white",
                                  col=col, parent=piv_emp, smooth=True, edge_split_deg=50.0)
    add_subsurf(hood_obj, levels=1, render_levels=1)
    objs.append(hood_obj)

    # Круглая 3D-эмблема BMW (Ø82 мм) по центру носа капота над «ноздрями»!
    y_emb = 2.208
    z_emb = BS.eval_hood_z(0.0, y_emb) + 0.004
    dz_dy = (BS.eval_hood_z(0.0, y_emb + 0.03) - BS.eval_hood_z(0.0, y_emb - 0.03)) / 0.06
    tilt_emb = math.atan(dz_dy)
    # Стоя СПЕРЕДИ (+Y) глядя назад (-Y) на капот: левый край эмблемы +X, верх к лобовому (-Y) -> flip_uv_x=True, flip_uv_y=True!
    _, r_objs = build_bmw_roundel_3d(
        "Hood_BMW_Roundel", radius=0.041, thickness=0.007, axis="Z",
        location=Vector((0.0, y_emb, z_emb)) - pv, rotation=(tilt_emb, 0.0, 0.0),
        col=col, parent=piv_emp, flip_uv_x=True, flip_uv_y=True
    )
    objs.extend(r_objs)

    # Крупная конформная виниловая надпись "DriveSim.org" на капоте позади эмблемы BMW!
    nu_hd, nv_hd = 18, 8
    u_vals_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_vals_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec_hd = []
    for v in v_vals_hd:
        yy = 2.130 - v * (2.130 - 1.875)
        row = []
        for u in u_vals_hd:
            xx = 0.36 - u * 0.72
            zz = BS.eval_hood_z(xx, yy) + 0.0028
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec_hd.append(row)
    objs.append(_make_conformal_decal("Hood_Decal_DriveSim", g_dec_hd, u_vals_hd, v_vals_hd,
                                      "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # Внутренний каркас жёсткости + шумоизоляция капота V8
    grid_hi = []
    for iy in range(14):
        ty = iy / 13.0
        y = (y_start + 0.03) + (y_end - y_start - 0.06) * ty
        x_lim = (BS.eval_x_belt(y) - 0.105) * (1.0 - 0.30 * max(0.0, (y - 2.10) / 0.15) ** 1.5)
        row = []
        for ix in range(16):
            u = -1.0 + 2.0 * ix / 15.0
            x = u * x_lim
            z = BS.eval_hood_z(x, y) - 0.022
            is_rib = (iy in (0, 1, 6, 7, 12, 13)) or (ix in (0, 1, 7, 8, 14, 15))
            if not is_rib:
                z += 0.011
            row.append(Vector((x, y, z)) - pv)
        grid_hi.append(row)
    objs.append(create_mesh_object("Hood_Inner_Reinforcement", build_grid_bmesh(grid_hi),
                                   mat_name="paint_white_inner", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))

    g_ins = []
    for iy in range(8):
        y = 1.04 + (2.06 - 1.04) * iy / 7.0
        row = [Vector((-0.55 + 1.10 * ix / 9.0, y, BS.eval_hood_z(-0.55 + 1.10 * ix / 9.0, y) - 0.025)) - pv
               for ix in range(10)]
        g_ins.append(row)
    ins_obj = create_mesh_object("Hood_Insulation_Pad", build_grid_bmesh(g_ins),
                                 mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True)
    add_solidify(ins_obj, thickness=0.008, offset=-1.0)
    objs.append(ins_obj)

    # Два замка капота BMW (слева и справа, как у настоящего E38!) + петли + 2 газовых упора!
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Hood_Striker_Plate_{tag}", size=(0.068, 0.038, 0.010),
                             location=Vector((side * 0.28, 2.195, 0.708)) - pv, bevel=0.002,
                             mat_name="machined_steel", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Hood_Striker_Pin_{tag}", radius=0.0055, depth=0.034, segments=12,
                                  axis="Z", location=Vector((side * 0.28, 2.195, 0.688)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.018, 0.14, 0.032),
                             location=Vector((side * 0.725, 0.935, 0.892)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.024, 0.032, 0.014),
                             location=Vector((side * 0.35, 0.915, 0.918)) - pv, bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
        # Два симметричных газовых упора капота BMW E38!
        objs.append(make_cylinder(f"Hood_GasStrut_Body_{tag}", radius=0.009, depth=0.25, segments=14,
                                  axis="Y", location=Vector((side * 0.700, 1.34, 0.822)) - pv,
                                  rotation=(-0.12, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Hood_GasStrut_Rod_{tag}", radius=0.0042, depth=0.21, segments=12,
                                  axis="Y", location=Vector((side * 0.700, 1.50, 0.822 - 0.16 * math.sin(0.12))) - pv,
                                  rotation=(-0.12, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))
        objs.append(make_box(f"Hood_GasStrut_Bracket_{tag}", size=(0.024, 0.036, 0.048),
                             location=Vector((side * 0.700, 1.22, 0.855)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_trunk_lid(col, root_parent):
    """
    Крышка багажника BMW 7 Series E38 (1998 Facelift):
    - Длинная ровная горизонтальная дека + вертикальная задняя стенка с нишей номера M E3 898;
    - ВНУТРЕННИЕ СЕКЦИИ хрустальных L-образных задних фонарей E38 (белый ЗХ сверху + рубин ПТФ снизу — поднимаются с крышкой!);
    - Тонкая горизонтальная хромированная накладка над нишей номера (фирменный признак E38 Facelift!);
    - Круглая 3D-эмблема BMW по центру + объёмный хромированный 3D-шильдик 740i справа;
    - Внутренняя ворсовая обивка + культовый откидной ящик с инструментами BMW на внутренней стороне крышки!
    """
    pv = Vector(S.PIVOT_TRUNK)
    piv_emp = make_empty("Trunk_Lid_Pivot", location=S.PIVOT_TRUNK, col=col, parent=root_parent, size=0.14)
    objs = []

    nx = 28
    grid_t = []
    # Верхняя горизонтальная дека (Y = -1.735 .. -2.535)
    for iy in range(11):
        ty = iy / 10.0
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            y_lip = BS.eval_rear_face_y(u * 0.625, 0.916)
            y = -1.735 * (1.0 - ty) + y_lip * ty
            x_lim = BS.eval_trunk_seam_x(y)
            x = u * x_lim
            row.append(Vector((x, y, BS.eval_trunk_z(x, max(y, -2.538)))) - pv)
        grid_t.append(row)

    # Задняя вертикальная стенка крышки багажника (Z = 0.916 .. 0.566)
    for iz in range(1, 13):
        tz = iz / 12.0
        z = 0.916 * (1.0 - tz) + 0.566 * tz
        x_lim = BS.eval_taillight_e38_in_x(z) - S.PANEL_GAP
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            y = BS.eval_rear_face_y(x, z)
            # Чёткая трапециевидная ниша номера BMW E38 (Z in [0.630..0.785], |X| < 0.30..0.34)
            if 0.630 < z < 0.785:
                t_rec = (z - 0.630) / (0.785 - 0.630)
                x_rec_lim = 0.295 + 0.042 * t_rec
                if abs(x) < x_rec_lim:
                    edge_f = min(1.0, (x_rec_lim - abs(x)) / 0.024)
                    vert_f = min(1.0, min(z - 0.630, 0.785 - z) / 0.020)
                    y += 0.028 * edge_f * vert_f
            row.append(Vector((x, y, z)) - pv)
        grid_t.append(row)

    bm_t = build_grid_bmesh(grid_t, flange_depth=0.014, flange_dir=(0, 1, 0))
    trunk_obj = create_mesh_object("Trunk_Lid_Outer_Skin", bm_t, mat_name="paint_alpine_white",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=None)
    add_subsurf(trunk_obj, levels=1, render_levels=2)
    objs.append(trunk_obj)

    # Внутренняя ворсовая обивка крышки багажника + фирменный откидной бокс инструментов BMW E38!
    g_ti = []
    n_gt = len(grid_t)
    for ir_idx in range(1, n_gt - 1):
        row = grid_t[ir_idx]
        k_vert = max(0.0, min(1.0, (ir_idx - 8.5) / 3.0))
        dz_in = -0.032 * (1.0 - k_vert) - 0.014 * k_vert
        dy_in = 0.016 * (1.0 - k_vert) + 0.042 * k_vert
        g_ti.append([Vector((p.x * 0.94, p.y + dy_in, p.z + dz_in)) for p in row[2:-2:2]])
    objs.append(create_mesh_object("Trunk_Lid_Inner_Liner", build_grid_bmesh(g_ti),
                                   mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True))

    # Культовый откидной ящик с инструментами BMW на крышке багажника + красный аварийный треугольник!
    objs.append(make_box("Trunk_BMW_ToolBox_Case", size=(0.46, 0.22, 0.044),
                         location=Vector((0.0, -2.08, 0.916)) - pv, bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_cylinder("Trunk_BMW_ToolBox_Latch", radius=0.014, depth=0.014, segments=16,
                              axis="Z", location=Vector((0.0, -2.18, 0.892)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    objs.append(make_box("Trunk_Warning_Triangle_Case", size=(0.43, 0.034, 0.046),
                         location=Vector((0.0, -2.26, 0.912)) - pv, bevel=0.005,
                         mat_name="badge_red", col=col, parent=piv_emp))

    # Замок багажника + петли «гусиная шея»
    objs.append(make_box("Trunk_Latch_Mechanism", size=(0.075, 0.042, 0.045),
                         location=Vector((0.0, -2.515, 0.596)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        hinge_pts = [
            Vector((side * 0.56, -1.76, 0.945)) - pv,
            Vector((side * 0.56, -1.92, 0.880)) - pv,
            Vector((side * 0.56, -2.08, 0.948)) - pv,
        ]
        objs.append(make_tube_along_points(f"Trunk_Gooseneck_Hinge_{tag}", hinge_pts,
                                           radius=0.011, segments=10, samples=14,
                                           mat_name="paint_white_inner", col=col, parent=piv_emp))

    # ВНУТРЕННИЕ СЕКЦИИ ХРУСТАЛЬНЫХ ЗАДНИХ ФОНАРЕЙ E38 FACELIFT (на крышке багажника, |X| = 0.435 .. 0.576, Z = 0.650 .. 0.854!)
    # Отражатель вынесен строго НАРУЖУ от белой краски крышки багажника (y - 0.0045), а линза на y - 0.0115 с чёрной рамкой!
    for side, tag in [(-1, "L"), (1, "R")]:
        inner_top, inner_bot, inner_l, inner_r = [], [], [], []
        for s_tag, z0, z1, mat_l, mat_bg in [
            ("InnerLowerRed",   0.650, 0.768, "taillight_red",   "taillight_reflector_red"),
            ("InnerUpperClear", 0.768, 0.854, "taillight_clear", "mirror_chrome"),
        ]:
            g_il, g_ib = [], []
            for iz in range(5):
                tz = iz / 4.0
                z = z0 * (1.0 - tz) + z1 * tz
                # Внутренняя кромка слегка сужается вверх (элегантная трапеция, как на фото 05!)
                x_in = 0.435 + 0.025 * ((z - 0.650) / 0.204)
                x_out = BS.eval_taillight_e38_in_x(z) - S.PANEL_GAP - 0.002
                row_l, row_b = [], []
                for ix in range(8):
                    tx = ix / 7.0
                    ax = x_in * (1.0 - tx) + x_out * tx
                    y = BS.eval_rear_face_y(ax, z)
                    p_l = Vector((side * ax, y - 0.0115, z)) - pv
                    p_b = Vector((side * ax, y - 0.0045, z)) - pv
                    row_l.append(p_l)
                    row_b.append(p_b)
                if s_tag == "InnerLowerRed" and iz == 0:
                    inner_bot = list(row_l)
                if s_tag == "InnerUpperClear" and iz == 4:
                    inner_top = list(row_l)
                inner_l.append(row_l[0])
                inner_r.append(row_l[-1])
                g_il.append(row_l)
                g_ib.append(row_b)
            if side < 0:
                g_il = [list(reversed(r)) for r in g_il]
                g_ib = [list(reversed(r)) for r in g_ib]
            objs.append(create_mesh_object(f"Trunk_Taillight_{s_tag}_Reflector_{tag}",
                                           build_grid_bmesh(g_ib, flange_depth=0.008, flange_dir=(0, 1, 0)),
                                           mat_name=mat_bg, col=col, parent=piv_emp, smooth=True))
            objs.append(create_mesh_object(f"Trunk_Taillight_{s_tag}_Lens_{tag}",
                                           build_grid_bmesh(g_il, flange_depth=0.012, flange_dir=(0, 1, 0)),
                                           mat_name=mat_l, col=col, parent=piv_emp, smooth=True))
        # Чёрный резиновый периметр и хромовая горизонтальная разделительная полоса (1-в-1 с наружными фонарями!)
        seal_in = (
            [Vector((p.x, p.y + 0.003, p.z)) for p in inner_bot]
            + [Vector((p.x, p.y + 0.003, p.z)) for p in inner_r[1:]]
            + [Vector((p.x, p.y + 0.003, p.z)) for p in reversed(inner_top[:-1])]
            + [Vector((p.x, p.y + 0.003, p.z)) for p in reversed(inner_l[1:-1])]
        )
        objs.append(make_tube_along_points(f"Trunk_Taillight_InnerSeal_{tag}", seal_in,
                                           radius=0.0030, segments=8, samples=len(seal_in), closed=True,
                                           mat_name="rubber_black", col=col, parent=piv_emp))
        div_pts = []
        for ix in range(8):
            tx = ix / 7.0
            x_in_d = 0.435 + 0.025 * ((0.768 - 0.650) / 0.204)
            x_out_d = BS.eval_taillight_e38_in_x(0.768) - S.PANEL_GAP - 0.002
            ax_d = x_in_d * (1.0 - tx) + x_out_d * tx
            div_pts.append(Vector((side * ax_d, BS.eval_rear_face_y(ax_d, 0.768) - 0.0075, 0.768)) - pv)
        objs.append(make_tube_along_points(f"Trunk_Taillight_InnerDivider_{tag}", div_pts,
                                           radius=0.0022, segments=6, samples=8,
                                           mat_name="mirror_chrome", col=col, parent=piv_emp))

    # ТОНКАЯ ХРОМИРОВАННАЯ НАКЛАДКА НАД НИШЕЙ НОМЕРА BMW E38 FACELIFT (с верхним световым скосом — яркий хром!) + 2 плафона подсветки!
    y_bar_t = BS.eval_rear_face_y(0.0, 0.786) - 0.003
    objs.append(make_box("Trunk_Chrome_GripStrip", size=(0.610, 0.028, 0.017),
                         location=Vector((0.0, y_bar_t, 0.786)) - pv, rotation=(-0.16, 0.0, 0.0), bevel=0.0055,
                         mat_name="chrome", col=col, parent=piv_emp))
    objs.append(make_box("Trunk_Release_SwitchPad", size=(0.082, 0.018, 0.010),
                         location=Vector((0.0, y_bar_t + 0.006, 0.774)) - pv, bevel=0.002,
                         mat_name="rubber_black", col=col, parent=piv_emp))
    for x_lp, ltag in [(-0.145, "L"), (0.145, "R")]:
        objs.append(make_box(f"Trunk_PlateLight_Housing_{ltag}", size=(0.068, 0.020, 0.010),
                             location=Vector((x_lp, y_bar_t + 0.004, 0.774)) - pv, bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"Trunk_PlateLight_Lens_{ltag}", size=(0.056, 0.014, 0.005),
                             location=Vector((x_lp, y_bar_t + 0.004, 0.769)) - pv, bevel=0.001,
                             mat_name="glass_headlight", col=col, parent=piv_emp))

    # Задний госномер Мюнхена M E3 898 (TÜV 00) в 4-сторонней рамке DriveSim.org
    z_pl_c = 0.704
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

    # Круглая 3D-эмблема BMW по центру крышки багажника над хромированной планкой!
    z_bmw = 0.854
    y_bmw = BS.eval_rear_face_y(0.0, z_bmw) - 0.005
    dy_bmw = BS.eval_rear_face_y(0.0, z_bmw + 0.04) - BS.eval_rear_face_y(0.0, z_bmw - 0.04)
    tilt_bmw = -math.atan2(dy_bmw, 0.08)
    _, tr_objs = build_bmw_roundel_3d(
        "Trunk_BMW_Roundel", radius=0.041, thickness=0.008, axis="Y",
        location=Vector((0.0, y_bmw, z_bmw)) - pv, rotation=(tilt_bmw, 0.0, 0.0),
        col=col, parent=piv_emp, flip_uv_x=False, flip_uv_y=False
    )
    objs.extend(tr_objs)

    # Объёмный хромированный 3D-шильдик "740i" на правой стороне крышки багажника (над правым фонарём!)
    def make_3d_badge(bname, text_str, x_w, z_w, mat_nm, size=0.036):
        y_c = BS.eval_rear_face_y(x_w, z_w)
        dy_dx = (BS.eval_rear_face_y(x_w + 0.04, z_w) - BS.eval_rear_face_y(x_w - 0.04, z_w)) / 0.08
        dy_dz = (BS.eval_rear_face_y(x_w, z_w + 0.04) - BS.eval_rear_face_y(x_w, z_w - 0.04)) / 0.08
        rot_z = math.atan(dy_dx)
        rot_x = math.pi / 2.0 + math.atan(dy_dz)
        fc = bpy.data.curves.new(bname + "_Curve", "FONT")
        fc.body = text_str
        fc.size = size
        fc.extrude = 0.0028
        fc.bevel_depth = 0.0006
        fc.align_x = "CENTER"
        fc.align_y = "CENTER"
        fo = bpy.data.objects.new(bname, fc)
        fo.location = Vector((x_w, y_c - 0.007, z_w)) - pv
        fo.rotation_euler = (rot_x, 0.0, rot_z)
        fo.data.materials.append(get_material(mat_nm))
        col.objects.link(fo)
        fo.parent = piv_emp
        return fo

    objs.append(make_3d_badge("Badge_740i_3D", "740i", 0.485, 0.876, "chrome", size=0.036))

    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает весь внешний кузов BMW E38 и все 6 открываемых панелей, возвращает словарь пивотов."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=2.048,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.001, is_front=True,
                             col=col_body, parent=root_parent)
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=-1.030,
                             y_rear_limit=-2.415, is_front=False,
                             col=col_body, parent=root_parent)
        # Прозрачный тонкий повторитель поворота BMW E38 на переднем крыле (вдоль молдинга!)
        y_rep, z_rep = 0.995, 0.452
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=False) + 0.015
        make_box(f"Side_Repeater_E38_{tag}", size=(0.008, 0.068, 0.018),
                 location=(side * x_rep, y_rep, z_rep), bevel=0.005,
                 mat_name="glass_turn_clear", col=col_body, parent=root_parent)

    _build_front_bumper_e38(col_body, parent=root_parent)
    _build_rear_bumper_e38(col_body, parent=root_parent)
    _build_roof_pillars_sills_jambs(col_body, parent=root_parent)

    pivots = {}
    pivots["Door_FL"], _ = _build_side_door(-1, True,  col_clos, root_parent)
    pivots["Door_FR"], _ = _build_side_door( 1, True,  col_clos, root_parent)
    pivots["Door_RL"], _ = _build_side_door(-1, False, col_clos, root_parent)
    pivots["Door_RR"], _ = _build_side_door( 1, False, col_clos, root_parent)
    pivots["Hood"], _    = _build_hood(col_clos, root_parent)
    pivots["Trunk"], _   = _build_trunk_lid(col_clos, root_parent)

    return pivots
