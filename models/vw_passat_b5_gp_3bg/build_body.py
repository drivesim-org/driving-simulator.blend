# -*- coding: utf-8 -*-
"""
Построение Class-A кузова VW Passat B5 GP (3BG, 10/2000) Седан (3B3)
и всех 6 открываемых элементов (4 двери, капот, крышка багажника)
с реальными зазорами (3.5 мм), дверными проёмами, уплотнителями, петлями,
замками, внутренней штамповкой и точными пивотами открывания.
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
)


def _to_local(pt, pivot):
    return Vector(pt) - Vector(pivot)


def _make_conformal_decal(name, grid_pts, u_vals, v_vals, mat_name, col, parent=None, flip_normal=False):
    """
    Строит тонкую конформную виниловую деколь по сетке точек (nu x nv) с точными явными UV
    и гарантированным направлением нормалей строго наружу (0 пересечений с ЛКП и 0 зеркалирования!).
    grid_pts[iv][iu] — 3D-точка для v_vals[iv], u_vals[iu].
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
    from materials import get_material
    from geom_utils import set_smooth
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


def _build_radial_fender(name, side, y_front_limit, y_rear_limit, is_front,
                         col, parent=None):
    """
    Строит переднее или заднее крыло с чистой радиальной quad-топологией вокруг
    выреза колёсной арки — гарантирует идеально гладкие блики без заломов.
    side: -1 (левое), +1 (правое).
    """
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    # Углы дуги арки: полный диапазон с точным переходом на горизонтальный шов бампера Z=0.559!
    # Нижняя кромка переднего крыла спереди и заднего крыла сзади идёт строго по Z=0.559 (3 мм над бампером Z=0.556),
    # полностью закрывая углы крыльев до фар и задних фонарей при 0 пересечениях с бамперами!
    n_ang = 38
    n_rad = 8
    ang_start = math.radians(-14.0) if is_front else math.radians(15.0)
    ang_end = math.radians(165.0) if is_front else math.radians(194.0)
    z_bumper_seam = 0.559
    phi_seam_f = math.pi - math.asin((z_bumper_seam - z_ax) / r_arch)
    phi_seam_r = math.asin((z_bumper_seam - z_ax) / r_arch)
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    # Предвычислим опорные точки перехода на поясной линии в точке стыка с бампером
    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_s = (BS.eval_z_belt(1.86) - z_ax) / _cz_s
        y_belt_seam_f = min(y_front_limit, y_ax + _s_s * _cy_s)
    else:
        _cy_s, _cz_s = -math.cos(phi_seam_r), math.sin(phi_seam_r)
        _s_s = (BS.eval_z_belt(-2.05) - z_ax) / _cz_s
        y_belt_seam_r = max(y_rear_limit, y_ax + _s_s * _cy_s)

    # Сначала построим внешний контур панели крыла для каждого угла phi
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
                # Нижняя кромка скользит строго по горизонтальному шву переднего бампера Z=0.559!
                y0 = y_seam_arch_f + t_seg * (2.012 - y_seam_arch_f)
                z0 = z_bumper_seam
                if t_seg <= 0.50:
                    u_b = t_seg / 0.50
                    y_edge = y_belt_seam_f + u_b * (2.088 - y_belt_seam_f)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.50) / 0.50
                    z_top_hl = BS.eval_z_belt(2.088)
                    z_edge = z_top_hl * (1.0 - u_v) + (z_bumper_seam + 0.003) * u_v
                    tz_hl = max(0.0, min(1.0, (z_edge - 0.558) / max(0.05, z_top_hl - 0.558)))
                    y_edge = 2.042 + 0.046 * (tz_hl ** 1.15)
            elif in_rear_corner:
                t_seg = (phi_seam_r - phi) / max(1e-4, phi_seam_r - ang_start)
                # Нижняя кромка скользит строго по горизонтальному шву заднего бампера Z=0.559!
                y0 = y_seam_arch_r + t_seg * (-2.112 - y_seam_arch_r)
                z0 = z_bumper_seam
                if t_seg <= 0.32:
                    u_b = t_seg / 0.32
                    y_edge = y_belt_seam_r + u_b * (y_rear_limit - y_belt_seam_r)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.32) / 0.68
                    z_top_tl = BS.eval_z_belt(y_rear_limit)
                    z_edge = z_top_tl * (1.0 - u_v) + (z_bumper_seam + 0.003) * u_v
                    y_edge = y_rear_limit
            else:
                y0 = y_ax + r_arch * cy
                z0 = max(BS.eval_z_bot(y0), z_ax + r_arch * cz)

                y_max_b = y_front_limit
                y_min_b = y_rear_limit

                # Лучевое пересечение с границами [y_min_b, y_max_b] x [z_bot, z_belt]
                s_max = 10.0
                if cy > 1e-4:
                    s_max = min(s_max, (y_max_b - y_ax) / cy)
                    if not is_front:
                        # Передний край заднего крыла повторяет дугу и вертикальный шов задней двери (тонкий шов 3 мм!)
                        s_door_arc = r_arch + 0.0115
                        s_door_vert = (-1.275 - 0.0015 - y_ax) / cy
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
                    z_bot_e = max(z_bot_e, 0.203)
                if (not is_front) and cy < 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if (not is_front) and y_edge > y_ax + r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.203)
                z_edge = max(z_bot_e, min(BS.eval_z_belt(y_edge), z_ax + s_max * cz))

                if is_front and y_edge > 2.02:
                    tz_hl = max(0.0, min(1.0, (z_edge - 0.558) / max(0.05, BS.eval_z_belt(2.088) - 0.558)))
                    y_hl_cut = 2.042 + 0.046 * (tz_hl ** 1.15)
                    y_edge = min(y_edge, y_hl_cut)

            # Для плавного перехода от арки/шва бампера к внешнему краю
            if ir == 0:
                y_p, z_p = y0, z0
                x_p = BS.eval_body_side_x(y_p, z_p) - (0.022 if (in_front_corner or in_rear_corner) else 0.034)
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
                    (is_front and y_p < 2.085) or ((not is_front) and y_p < -1.278 and y_p > y_rear_limit + 0.005)
                ):
                    z_p = BS.eval_z_belt(y_p)
                    x_p = BS.eval_x_belt(y_p)

            row.append(Vector((side * x_p, y_p, z_p)))
        grid.append(row)

    # Чистый ровный внутренний фланец крыла по всему периметру (НОЛЬ диагональных перетяжек на фары и фонари!)
    top_row_outer = grid[-1]
    top_row_inner = [Vector((side * (abs(p.x) - 0.022), p.y, p.z)) for p in top_row_outer]
    grid.append(top_row_inner)

    bm = build_grid_bmesh(grid, closed_u=False, closed_v=False)
    obj = create_mesh_object(name, bm, mat_name="paint_candy_white", col=col, parent=parent,
                             smooth=True, edge_split_deg=None)
    add_subsurf(obj, levels=1, render_levels=2)

    # Отдельная чистая верхняя горизонтальная полка крыла (до шва капота спереди / багажника сзади!)
    # Не заходит на вертикальные кромки фар и задних фонарей — 100% чистая стыковка без треугольных перекрытий!
    g_shelf = []
    if is_front:
        y_s0, y_s1 = S.Y_DOOR_F_FRONT + 0.002, 2.086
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
            # Внутренний водосточный загиб полки вниз под капот
            row_s.append(Vector((side * x_in, y_p, z_in - 0.024)))
            g_shelf.append(row_s)
        sh_obj = create_mesh_object(f"{name}_TopShelf", build_grid_bmesh(g_shelf),
                                    mat_name="paint_candy_white", col=col, parent=parent,
                                    smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_obj, levels=1, render_levels=1)
    else:
        # Верхняя полка заднего крыла от основания C-стойки (-1.620) строго до верхнего края фонаря (-2.145)
        y_s0, y_s1 = -1.615, -2.145
        n_sy = 14
        for iy in range(n_sy):
            y_p = y_s0 + (y_s1 - y_s0) * iy / (n_sy - 1)
            x_out = BS.eval_x_belt(y_p)
            z_out = BS.eval_z_belt(y_p)
            x_in = BS.eval_trunk_seam_x(y_p) + S.PANEL_GAP
            z_in = BS.eval_trunk_z(x_in, max(y_p, -2.238))
            row_s = []
            for ix in range(5):
                u = ix / 4.0
                xx = x_out * (1.0 - u) + x_in * u
                zz = z_out * (1.0 - u) + z_in * u + 0.002 * math.sin(u * math.pi)
                row_s.append(Vector((side * xx, y_p, zz)))
            # Внутренний фланец-водосток проёма багажника
            row_s.append(Vector((side * x_in, y_p, z_in - 0.026)))
            g_shelf.append(row_s)
        sh_obj = create_mesh_object(f"{name}_TopShelf", build_grid_bmesh(g_shelf),
                                    mat_name="paint_candy_white", col=col, parent=parent,
                                    smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_obj, levels=1, render_levels=1)

    return obj


def _build_front_bumper(col, parent=None):
    """
    Строит аэродинамический передний бампер Passat 3BG Highline:
    - единая обтекаемая белая скорлупа с проёмами под решётку, фары и нижние воздухозаборники;
    - чёрная матовая нижняя губа (юбка);
    - выступающие белые защитные молдинги (левый/правый) с хромированными верхними полосами;
    - 3-секционная нижняя чёрная горизонтальная решётка + круглые противотуманки;
    - крышки омывателей фар Highline;
    - немецкий передний госномер WOB BG 301.
    """
    objs = []
    # Параметр s in [-1, 1]: от левого крыла (y=1.714) вокруг носа (y=2.3365) к правому крылу (y=1.714)
    n_s = 64
    # Высотные пояса бампера:
    # 0..1: нижняя чёрная губа (Z=0.165..0.225)
    # 2..8: основная белая часть бампера (Z=0.225..0.558)
    # + 2 белые перемычки между решёткой радиатора и фарами (Z=0.558..0.716)

    def bumper_pt(s, z):
        """Точка на плавном обводе переднего бампера при s in [-1..1] и высоте z."""
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)  # 0 = центр носа, 1 = край у передней арки (y=1.714)
        # Угол обвода от 0 (центр) до pi/2 (борт)
        if a <= 0.62:
            # Фронтальная дуга от центра до угла бампера
            u = a / 0.62
            x = sgn * (0.765 * math.sin(u * math.pi * 0.5))
            y = BS.eval_front_face_y(x, z)
        else:
            # Боковина бампера от угла (y~2.08) назад строго к передней дуге арки (НОЛЬ оверлапа с крылом!)
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_front_face_y(0.765, z)
            dz_f = z - S.TIRE_RADIUS
            y_arch_end = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            # Небольшое сопряжение в точке угла
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.765 + 0.045 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Белая основная скорлупа бампера 3BG (с центральной трапециевидной нишей под глубокую U-решётку 3BG!)
    z_levels_white = [0.226, 0.246, 0.354, 0.376, 0.415, 0.460, 0.506, 0.544, 0.556]
    grid_w = []
    for iz, z in enumerate(z_levels_white):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            # Углубление для нижней 3-секционной чёрной решётки (Z in [0.246..0.354], |X| < 0.70)
            if iz in (1, 2) and abs(p.x) < 0.70 and p.y > 2.02:
                p.y -= 0.044
            # Фирменный вырез в верхней губе бампера 3BG под глубокую хромированную решётку (Z > 0.506, |x| < 0.315)
            if iz >= 7 and abs(p.x) < 0.315 and p.y > 2.15:
                k_gr = max(0.0, min(1.0, (0.315 - abs(p.x)) / 0.045))
                p.z = min(p.z, 0.514 + (p.z - 0.514) * (1.0 - k_gr))
                p.y -= 0.022 * k_gr
            row.append(p)
        grid_w.append(row)
    # Завернём верхнюю полку бампера внутрь под фары и решётку (плавно сходит на боковинах — НОЛЬ оверлапа!)
    row_top_in = []
    for i, p in enumerate(grid_w[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.042 * max(0.0, 1.0 - (abs(s) / 0.85) ** 2) + 0.012
        row_top_in.append(Vector((p.x * (1.0 - 0.025 * (1.0 - abs(s))), p.y - fl, p.z)))
    grid_w.append(row_top_in)
    bm_fb = build_grid_bmesh(grid_w)
    fb_obj = create_mesh_object("Front_Bumper_White", bm_fb, mat_name="paint_candy_white",
                                col=col, parent=parent, smooth=True, edge_split_deg=50.0)
    add_subsurf(fb_obj, levels=1, render_levels=1)
    objs.append(fb_obj)

    # 2. Две характерные наклонные белые перемычки бампера между U-решёткой 3BG и каплевидными фарами!
    for side, tag in [(-1, "L"), (1, "R")]:
        grid_br = []
        for iz in range(7):
            t = iz / 6.0
            row = []
            for ix in range(5):
                u = ix / 4.0
                x_in = side * (0.296 + 0.058 * t)
                x_out = side * (0.336 + 0.054 * t)
                xx = x_in * (1.0 - u) + x_out * u
                z_top_br = BS.eval_headlight_top_z(xx) + 0.001
                z = 0.540 * (1.0 - t) + z_top_br * t
                yy = BS.eval_front_face_y(xx, z) + 0.002
                row.append(Vector((xx, yy, z)))
            grid_br.append(row)
        bm_br = build_grid_bmesh(grid_br, flange_depth=0.024, flange_dir=(0, -1, 0))
        br_o = create_mesh_object(f"Front_Bumper_Bridge_{tag}", bm_br, mat_name="paint_candy_white",
                                  col=col, parent=parent, smooth=True, edge_split_deg=45.0)
        add_subsurf(br_o, levels=1, render_levels=1)
        objs.append(br_o)

    # 3. Нижняя чёрная матовая юбка переднего бампера (Z от 0.165 до 0.225 — чистый шов с белым бампером!)
    z_levels_val = [0.165, 0.180, 0.203, 0.225]
    grid_v = []
    for iz, z in enumerate(z_levels_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            if iz == 0:
                # Нижний подворот юбки к защите картера
                p.y -= 0.045
                p.x *= 0.96
            row.append(p)
        grid_v.append(row)
    bm_fv = build_grid_bmesh(grid_v)
    objs.append(create_mesh_object("Front_Bumper_Lower_Valance", bm_fv, mat_name="trim_black_matte",
                                   col=col, parent=parent, smooth=True, edge_split_deg=48.0))

    # 4. Выступающие белые молдинги бампера (L/R) + ХРОМОВАЯ ПОЛОСА Highline сверху (разделены по Z — НОЛЬ оверлапа!)
    for side, tag in [(-1, "L"), (1, "R")]:
        s_vals = [side * (0.21 + 0.76 * k / 22.0) for k in range(23)]
        # Белый молдинг (высота 0.420..0.456, строго снаружи бампера!)
        g_rub = []
        for z_off, protrude in [(0.420, 0.004), (0.424, 0.015), (0.453, 0.015), (0.456, 0.004)]:
            row = []
            for s in s_vals:
                p = bumper_pt(s, z_off)
                n_out = Vector((p.x, max(0.0, p.y - 1.65), 0.0)).normalized()
                row.append(p + n_out * protrude)
            g_rub.append(row)
        bm_rub = build_grid_bmesh(g_rub)
        objs.append(create_mesh_object(f"Front_Bumper_RubStrip_{tag}", bm_rub, mat_name="paint_candy_white",
                                       col=col, parent=parent, smooth=True, edge_split_deg=45.0))

        # Хромовая верхняя полоска Highline (0.4575..0.4715 — чистый зазор 1.5 мм над молдингом!)
        g_chr = []
        for z_off, protrude in [(0.4575, 0.006), (0.460, 0.018), (0.469, 0.018), (0.4715, 0.006)]:
            row = []
            for s in s_vals:
                p = bumper_pt(s, z_off)
                n_out = Vector((p.x, max(0.0, p.y - 1.65), 0.0)).normalized()
                row.append(p + n_out * protrude)
            g_chr.append(row)
        bm_chr = build_grid_bmesh(g_chr)
        objs.append(create_mesh_object(f"Front_Bumper_Chrome_{tag}", bm_chr, mat_name="chrome",
                                       col=col, parent=parent, smooth=True, edge_split_deg=40.0))

        # Крышка омывателя фары Highline (прямоугольник под фарой)
        g_wsh = []
        for z_w in [0.515, 0.546]:
            row = []
            for x_w in [side * 0.515, side * 0.580]:
                yy = BS.eval_front_face_y(x_w, z_w) + 0.005
                row.append(Vector((x_w, yy, z_w)))
            g_wsh.append(row)
        bm_wsh = build_grid_bmesh(g_wsh, flange_depth=0.006, flange_dir=(0, -1, 0))
        objs.append(create_mesh_object(f"Front_Headlight_WasherCap_{tag}", bm_wsh,
                                       mat_name="paint_candy_white", col=col, parent=parent, smooth=False))

    # 5. Нижняя 3-секционная ЧЁРНАЯ решётка переднего бампера 3BG (1-в-1 с фото: сплошная тёмная ниша + 4 ламели + ПТФ!)
    # Чёрная подложка ВПЕРЕДИ утопленной белой ниши (-0.033 vs -0.044 — никаких белых просветов вокруг ламелей и ПТФ!)
    g_bg = []
    for z in [0.240, 0.354]:
        row = []
        for i in range(36):
            s = -0.52 + 1.04 * i / 35.0
            p = bumper_pt(s, z)
            p.y -= 0.033
            row.append(p)
        g_bg.append(row)
    objs.append(create_mesh_object("Front_Lower_Intake_Backing", build_grid_bmesh(g_bg),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Верхняя и нижняя тёмные полки-окантовки нижней решётки (закрывают белый переход в проём!)
    for z_lip, ltag in [(0.354, "Top"), (0.242, "Bot")]:
        g_lp = []
        for dy_l in [-0.008, -0.034]:
            row = []
            for i in range(32):
                s = -0.51 + 1.02 * i / 31.0
                p = bumper_pt(s, z_lip)
                p.y += dy_l
                row.append(p)
            g_lp.append(row)
        objs.append(create_mesh_object(f"Front_Lower_Intake_Lip_{ltag}", build_grid_bmesh(g_lp),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Центральная секция (|s|<=0.185), белые вертикальные стойки на |s|=0.200,
    # боковые чёрные секции до (0.215..0.268) и после (0.362..0.505) круглых колодцев ПТФ (ПТФ на |s|=0.312)!
    slat_ranges = [
        ("Center", -0.185,  0.185, 16),
        ("SideL1", -0.268, -0.215,  6),
        ("SideL2", -0.505, -0.362,  8),
        ("SideR1",  0.215,  0.268,  6),
        ("SideR2",  0.362,  0.505,  8),
    ]
    for sec_tag, s0, s1, n_pts in slat_ranges:
        for il, z_lam in enumerate([0.264, 0.286, 0.308, 0.330]):
            g_lam = []
            for dz, dy in [(-0.0032, -0.032), (-0.0032, -0.011), (0.0032, -0.011), (0.0032, -0.032)]:
                row = []
                for i in range(n_pts):
                    s = s0 + (s1 - s0) * i / (n_pts - 1)
                    p = bumper_pt(s, z_lam + dz)
                    p.y += dy
                    row.append(p)
                g_lam.append(row)
            objs.append(create_mesh_object(f"Front_Lower_Slat_{sec_tag}_{il+1}", build_grid_bmesh(g_lam, closed_u=True),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # Две аккуратные белые вертикальные перемычки между центральной и боковыми чёрными решётками (|s|=0.200)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_div = []
        for iz in range(5):
            z = 0.244 + 0.108 * iz / 4.0
            row = []
            for ds in [-0.011, 0.011]:
                p = bumper_pt(side * 0.200 + ds, z)
                p.y -= 0.006
                row.append(p)
            g_div.append(row)
        objs.append(create_mesh_object(f"Front_Lower_Divider_{tag}",
                                       build_grid_bmesh(g_div, flange_depth=0.026, flange_dir=(0, -1, 0)),
                                       mat_name="paint_candy_white", col=col, parent=parent, smooth=True))

    # Круглые линзованные противотуманные фары (|x|=0.545 -> |s|=0.312, чистое окно между Side1 и Side2!)
    for side, tag in [(-1, "L"), (1, "R")]:
        xf = side * 0.545
        zf = 0.298
        yf = BS.eval_front_face_y(xf, zf) - 0.014
        # Глубокий конусный колодец-безель ПТФ
        objs.append(make_hollow_cylinder(f"Front_FogLight_Bezel_{tag}", r_outer=0.050, r_inner=0.036,
                                         depth=0.036, segments=28, axis="Y",
                                         location=(xf, yf - 0.002, zf), rotation=(0.0, 0.0, -side * 0.22),
                                         mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_FogLight_Reflector_{tag}", radius=0.035, depth=0.016,
                                  segments=24, axis="Y", location=(xf, yf - 0.010, zf),
                                  rotation=(0.0, 0.0, -side * 0.22),
                                  mat_name="mirror_chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_FogLight_Bulb_{tag}", radius=0.009, depth=0.014,
                                  segments=16, axis="Y", location=(xf, yf - 0.002, zf),
                                  rotation=(0.0, 0.0, -side * 0.22),
                                  mat_name="chrome", col=col, parent=parent))
        objs.append(make_cylinder(f"Front_FogLight_Lens_{tag}", radius=0.036, depth=0.005,
                                  segments=24, axis="Y", location=(xf, yf + 0.010, zf),
                                  rotation=(0.0, 0.0, -side * 0.22),
                                  mat_name="glass_headlight", col=col, parent=parent))

    return objs


def _build_rear_bumper(col, parent=None):
    """
    Строит задний бампер VW Passat 3BG Highline:
    - плавный белый обвод с верхней полкой под проёмом багажника;
    - сплошной задний белый молдинг + сплошная хромовая полоса Highline;
    - 4 датчика парктроника PDC;
    - нижняя матовая чёрная юбка с вырезом слева под двойной выхлоп 1.9 TDI.
    """
    objs = []
    n_s = 64

    def rbumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.765 * math.sin(u * math.pi * 0.5))
            y = BS.eval_rear_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_rear_face_y(0.765, z)
            dz_r = z - S.TIRE_RADIUS
            y_arch_end = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.765 + 0.045 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Белая основная часть заднего бампера (Z=0.296..0.556 — чистые швы с юбкой и крыльями!)
    z_levels = [0.296, 0.345, 0.420, 0.470, 0.515, 0.548, 0.556]
    grid_rb = []
    for iz, z in enumerate(z_levels):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            row.append(rbumper_pt(s, z))
        grid_rb.append(row)
    # Верхняя горизонтальная полка бампера под багажником (на боковинах плавно сходит в 12 мм — НОЛЬ оверлапа!)
    shelf = []
    for i, p in enumerate(grid_rb[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.046 * max(0.0, 1.0 - (abs(s) / 0.80) ** 2) + 0.012
        shelf.append(Vector((p.x * (1.0 - 0.03 * (1.0 - abs(s))), p.y + fl, 0.556)))
    grid_rb.append(shelf)
    rb_obj = create_mesh_object("Rear_Bumper_White", build_grid_bmesh(grid_rb),
                                mat_name="paint_candy_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(rb_obj, levels=1, render_levels=1)
    objs.append(rb_obj)

    # 2. Нижняя чёрная текстурированная юбка (Z=0.218..0.295 — чистый шов 1 мм!)
    z_val = [0.218, 0.242, 0.270, 0.295]
    grid_rv = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, z)
            if iz == 0:
                p.y += 0.035 * max(0.0, 1.0 - abs(s))
                p.x *= 0.97
            row.append(p)
        grid_rv.append(row)
    objs.append(create_mesh_object("Rear_Bumper_Lower_Valance", build_grid_bmesh(grid_rv),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 3. Сплошной белый защитный молдинг + ХРОМОВАЯ ПОЛОСА Highline + 4 датчика PDC (НОЛЬ оверлапа!)
    s_all = [-0.96 + 1.92 * k / 52.0 for k in range(53)]
    g_rrub = []
    for z_off, prot in [(0.456, 0.004), (0.460, 0.015), (0.492, 0.015), (0.495, 0.004)]:
        row = []
        for s in s_all:
            p = rbumper_pt(s, z_off)
            n_out = Vector((p.x, min(0.0, p.y + 1.65), 0.0)).normalized()
            row.append(p + n_out * prot)
        g_rrub.append(row)
    objs.append(create_mesh_object("Rear_Bumper_RubStrip", build_grid_bmesh(g_rrub),
                                   mat_name="paint_candy_white", col=col, parent=parent,
                                   smooth=True, edge_split_deg=45.0))

    g_rchr = []
    for z_off, prot in [(0.4965, 0.006), (0.499, 0.018), (0.509, 0.018), (0.512, 0.006)]:
        row = []
        for s in s_all:
            p = rbumper_pt(s, z_off)
            n_out = Vector((p.x, min(0.0, p.y + 1.65), 0.0)).normalized()
            row.append(p + n_out * prot)
        g_rchr.append(row)
    objs.append(create_mesh_object("Rear_Bumper_Chrome_Bar", build_grid_bmesh(g_rchr),
                                   mat_name="chrome", col=col, parent=parent,
                                   smooth=True, edge_split_deg=40.0))

    # 4 круглых датчика парктроника PDC в заднем молдинге (заподлицо поверх молдинга, без врезки!)
    for idx, x_pdc in enumerate([-0.55, -0.22, 0.22, 0.55]):
        y_pdc = BS.eval_rear_face_y(x_pdc, 0.476) - 0.017
        objs.append(make_cylinder(f"Rear_PDC_Sensor_{idx+1}", radius=0.011, depth=0.004,
                                  segments=16, axis="Y", location=(x_pdc, y_pdc, 0.476),
                                  mat_name="trim_black_matte", col=col, parent=parent))

    # 4. Крупная конформная виниловая надпись "DriveSim.org" по центру заднего бампера (под молдингом!)
    # Глядя сзади (+Y): слева -X (u=0), справа +X (u=1), нормаль наружу (-Y)!
    nu_d, nv_d = 18, 6
    u_vals_rb = [k / (nu_d - 1) for k in range(nu_d)]
    v_vals_rb = [k / (nv_d - 1) for k in range(nv_d)]
    g_dec_rb = []
    for v in v_vals_rb:
        zz = 0.312 + v * (0.442 - 0.312)
        row = []
        for u in u_vals_rb:
            xx = -0.44 + u * 0.88
            yy = BS.eval_rear_face_y(xx, zz) - 0.0045
            row.append(Vector((xx, yy, zz)))
        g_dec_rb.append(row)
    objs.append(_make_conformal_decal("Rear_Bumper_Decal_DriveSim", g_dec_rb, u_vals_rb, v_vals_rb,
                                      "decal_drivesim", col=col, parent=parent, flip_normal=False))

    return objs


def _build_roof_pillars_sills_jambs(col, parent=None):
    """
    Строит крышу с вырезом под стеклянный люк, пороги с накладками PASSAT,
    стойки A/B/C, проёмы всех 4 дверей, резиновые уплотнители и ответные скобы замков!
    """
    objs = []

    # 1. Крыша (4 патча вокруг прямоугольного выреза люка, с аутентичным водосточным зазором вдоль CantRail!)
    def make_roof_patch(name, x0, x1, y0, y1, nx=12, ny=10):
        grid = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr_lim, _, _ = BS.eval_greenhouse_rail(y)
            xr_roof = xr_lim - 0.052  # ровно до внутреннего края дуги CantRail (2 мм водосточный шов!)
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_roof, x0) if abs(x0) > 0.50 else x0
                xb = math.copysign(xr_roof, x1) if abs(x1) > 0.50 else x1
                x = xa + (xb - xa) * u
                z = BS.eval_roof_z(x, y)
                row.append(Vector((x, y, z)))
            grid.append(row)
        o = create_mesh_object(name, build_grid_bmesh(grid, flange_depth=0.010, flange_dir=(0, 0, -1)),
                               mat_name="paint_candy_white", col=col, parent=parent,
                               smooth=True, edge_split_deg=50.0)
        return o

    # Передняя полоса крыши (от лобового Y=0.175 до передней кромки люка Y=0.042 — зазор 2 мм!)
    objs.append(make_roof_patch("Roof_Front_Header", -0.60, 0.60, 0.042, 0.175, nx=20, ny=6))
    # Задняя полоса крыши (от задней кромки люка Y=-0.382 до заднего стекла Y=-0.915 — плавный купол B5!)
    objs.append(make_roof_patch("Roof_Rear_Panel", -0.61, 0.61, -0.915, -0.382, nx=20, ny=12))
    # Левая и правая продольные полосы рядом с люком (компактный проём 70x42 см, НОЛЬ оверлапа с патчами!)
    objs.append(make_roof_patch("Roof_Side_Strip_L", -0.60, -0.352, -0.380, 0.040, nx=6, ny=12))
    objs.append(make_roof_patch("Roof_Side_Strip_R",  0.352,  0.60, -0.380, 0.040, nx=6, ny=12))

    # Аккуратный утопленный уплотнитель открытого проёма люка (строго внутри проёма, не пересекает крышу!)
    sun_pts = [
        (-0.344,  0.034, BS.eval_roof_z(-0.344,  0.034) - 0.005),
        ( 0.000,  0.034, BS.eval_roof_z( 0.000,  0.034) - 0.005),
        ( 0.344,  0.034, BS.eval_roof_z( 0.344,  0.034) - 0.005),
        ( 0.344, -0.170, BS.eval_roof_z( 0.344, -0.170) - 0.005),
        ( 0.344, -0.374, BS.eval_roof_z( 0.344, -0.374) - 0.005),
        ( 0.000, -0.374, BS.eval_roof_z( 0.000, -0.374) - 0.005),
        (-0.344, -0.374, BS.eval_roof_z(-0.344, -0.374) - 0.005),
        (-0.344, -0.170, BS.eval_roof_z(-0.344, -0.170) - 0.005),
    ]
    objs.append(make_tube_along_points("Sunroof_Opening_Seal", sun_pts, radius=0.005, segments=8,
                                       samples=48, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Боковые пороги (левый и правый) + чёрная антигравийная юбка порога + внутренние накладки!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Наружный окрашенный порог (строго выше чёрной юбки Z=0.203..0.256 — НОЛЬ оверлапа!)
        g_sill = []
        for iz, (z, x_in) in enumerate([
            (0.203, 0.002), (0.230, 0.000), (0.256, 0.000),
            (0.257, 0.055), (0.242, 0.115), (0.232, 0.145)
        ]):
            row = []
            for iy in range(24):
                y = -0.986 + 1.972 * iy / 23.0
                x = BS.eval_body_side_x(y, min(z, 0.256), include_wheel_flare=False) - x_in
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        objs.append(create_mesh_object(f"Body_Sill_{tag}", build_grid_bmesh(g_sill),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        # Нижняя чёрная накладка порога (Z=0.165..0.202 — стыкуется встык под Body_Sill!)
        g_bsk = []
        for z, dx in [(0.165, 0.058), (0.172, 0.008), (0.202, 0.001)]:
            row = []
            for iy in range(20):
                y = -0.984 + 1.968 * iy / 19.0
                x = BS.eval_body_side_x(y, max(z, 0.170), include_wheel_flare=False) - dx
                row.append(Vector((side * x, y, z)))
            g_bsk.append(row)
        objs.append(create_mesh_object(f"Sill_Black_Skirt_{tag}", build_grid_bmesh(g_bsk),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Нержавеющие накладки порогов (плотно на верхней полке Body_Sill Z=0.257!)
        for y_sc, ln, dtag in [(0.35, 0.56, "Front"), (-0.58, 0.42, "Rear")]:
            objs.append(make_box(f"Door_Scuff_Plate_{dtag}_{tag}", size=(0.048, ln, 0.004),
                                 location=(side * 0.728, y_sc, 0.257), bevel=0.001,
                                 mat_name="chrome", col=col, parent=parent))

        # 3. Силовая стойка A + верхняя дуга крыши (строго до Y=-0.918 — плавная арка крыши B5!)
        n_arc = 30
        g_frame = []
        sec_offsets = [
            (-0.002,  0.000),
            ( 0.006, -0.017),
            (-0.022, -0.018),
            (-0.050, -0.020),
            (-0.050, -0.004),
        ]
        for so_x, so_z in sec_offsets:
            row = []
            for k in range(n_arc):
                y = 0.865 - (0.865 - (-0.918)) * k / (n_arc - 1)
                xr, zr, _ = BS.eval_greenhouse_rail(y)
                px = side * (xr + so_x)
                pz = max(BS.eval_z_belt(y) - 0.002, zr + so_z)
                row.append(Vector((px, y, pz)))
            g_frame.append(row)
        objs.append(create_mesh_object(f"Body_CantRail_PillarA_{tag}",
                                       build_grid_bmesh(g_frame, closed_u=True),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # Изящная скульптурная C-стойка Passat B5 (реальная ширина ~34 см, задняя форточка над задним колесом!)
        g_cp = []
        for iz in range(14):
            tz = iz / 13.0
            y_fc = -1.280 * (1.0 - tz) + (-0.922) * tz
            y_rc = -1.622 * (1.0 - tz) + (-0.936) * tz
            _, zr_fc_top, _ = BS.eval_greenhouse_rail(-0.922)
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
        cp_o = create_mesh_object(f"Body_Pillar_C_Panel_{tag}",
                                  build_grid_bmesh(g_cp, flange_depth=0.040, flange_dir=(-side, 0, 0)),
                                  mat_name="paint_candy_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=55.0)
        objs.append(cp_o)

        # Нижняя стойка A (передний дверной проём, где крепятся петли передней двери!)
        objs.append(make_box(f"Body_Pillar_A_Lower_Jamb_{tag}", size=(0.095, 0.095, 0.65),
                             location=(side * 0.770, 0.875, 0.585), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))

        # Средняя стойка B (полная высота от порога до крыши! Видна при открывании дверей!)
        # Нижняя часть B-стойки (белая силовая коробка с петлями задней двери и скобой замка передней!)
        objs.append(make_box(f"Body_Pillar_B_Lower_{tag}", size=(0.092, 0.135, 0.68),
                             location=(side * 0.768, S.Y_B_PILLAR, 0.590), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        # Верхняя часть B-стойки (наклонённая внутрь по tumblehome)
        g_bp = []
        for iz in range(8):
            t = iz / 7.0
            z = 0.915 + t * (1.395 - 0.915)
            x_out = BS.eval_greenhouse_side_x(S.Y_B_PILLAR, z) - 0.008
            row = [
                Vector((side * x_out, S.Y_B_PILLAR + 0.052, z)),
                Vector((side * x_out, S.Y_B_PILLAR - 0.052, z)),
                Vector((side * (x_out - 0.068), S.Y_B_PILLAR - 0.048, z)),
                Vector((side * (x_out - 0.068), S.Y_B_PILLAR + 0.048, z)),
            ]
            g_bp.append(row)
        objs.append(create_mesh_object(f"Body_Pillar_B_Upper_{tag}",
                                       build_grid_bmesh(g_bp, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=False))

        # Задняя стойка-арка проёма задней двери (C-jamb от порога по арке + вертикаль до поясной линии у C-стойки!)
        g_cj = []
        for k in range(11):
            ang = math.radians(5 + 73.5 * k / 10.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)
            z_j = max(0.255, min(0.940, z_j))
            x_o = BS.eval_body_side_x(y_j, z_j) - 0.012
            g_cj.append([
                Vector((side * x_o, y_j, z_j)),
                Vector((side * (x_o - 0.085), y_j, z_j)),
                Vector((side * (x_o - 0.085), y_j - 0.055, z_j)),
                Vector((side * x_o, y_j - 0.055, z_j)),
            ])
        for k in range(1, 5):
            t_v = k / 4.0
            y_j = -1.278
            z_j = 0.672 * (1.0 - t_v) + BS.eval_z_belt(y_j) * t_v
            x_o = BS.eval_body_side_x(y_j, z_j) - 0.012
            g_cj.append([
                Vector((side * x_o, y_j, z_j)),
                Vector((side * (x_o - 0.085), y_j, z_j)),
                Vector((side * (x_o - 0.085), y_j - 0.055, z_j)),
                Vector((side * x_o, y_j - 0.055, z_j)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_Lower_Jamb_{tag}",
                                       build_grid_bmesh(g_cj, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Резиновые уплотнители дверных проёмов: плотный контур (samples=len, 0 выбросов сплайна!),
        # каждая точка вычислена СТРОГО по металлическим фланцам стоек A/B/C, дуги крыши и порога!
        # 1) Передний дверной проём (порог -> стойка A -> дуга крыши -> передний край B-стойки -> порог)
        f_seal_pts = []
        # Низ: вдоль верхней внутренней полки порога Body_Sill от заднего угла к переднему
        for k in range(9):
            y_p = (S.Y_B_PILLAR + 0.068) + (0.832 - (S.Y_B_PILLAR + 0.068)) * k / 8.0
            x_p = BS.eval_body_side_x(y_p, 0.256, include_wheel_flare=False) - 0.056
            f_seal_pts.append(Vector((side * x_p, y_p, 0.261)))
        # Передняя вертикаль: строго по внутреннему канту Body_Pillar_A_Lower_Jamb вверх к основанию стойки A
        z_a_base = BS.eval_z_belt(0.832)
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.261 * (1.0 - t) + z_a_base * t
            x_p = BS.eval_body_side_x(0.832, z_p, include_wheel_flare=False) - 0.052
            f_seal_pts.append(Vector((side * x_p, 0.832, z_p)))
        # Стойка A и дуга крыши: СТРОГО по нижнему внутреннему ребру Body_CantRail_PillarA!
        y_b_front = S.Y_B_PILLAR + 0.052
        for k in range(1, 17):
            t = k / 16.0
            y_p = 0.832 * (1.0 - t) + y_b_front * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            f_seal_pts.append(Vector((side * (xr - 0.036), y_p, max(BS.eval_z_belt(y_p), zr - 0.021))))
        # Верхняя часть B-стойки вниз строго по переднему канту Body_Pillar_B_Upper
        _, zr_bf, _ = BS.eval_greenhouse_rail(y_b_front)
        for k in range(1, 8):
            t = k / 7.0
            z_p = (zr_bf - 0.021) * (1.0 - t) + 0.915 * t
            x_p = BS.eval_greenhouse_side_x(y_b_front, z_p) - 0.038
            f_seal_pts.append(Vector((side * x_p, y_b_front, z_p)))
        # Нижняя часть B-стойки вниз к порогу строго по переднему канту Body_Pillar_B_Lower
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.915 * (1.0 - t) + 0.261 * t
            x_p = BS.eval_body_side_x(S.Y_B_PILLAR + 0.068, z_p, include_wheel_flare=False) - 0.056
            f_seal_pts.append(Vector((side * x_p, S.Y_B_PILLAR + 0.068, z_p)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_seal_pts,
                                           radius=0.0065, segments=8, samples=len(f_seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # 2) Задний дверной проём (задний край B-стойки -> дуга крыши -> передний край C-стойки -> дуга задней арки -> порог)
        r_seal_pts = []
        y_b_rear = S.Y_B_PILLAR - 0.052
        # Нижняя часть задней грани B-стойки вверх
        for k in range(7):
            t = k / 6.0
            z_p = 0.261 * (1.0 - t) + 0.915 * t
            x_p = BS.eval_body_side_x(S.Y_B_PILLAR - 0.068, z_p, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_p, S.Y_B_PILLAR - 0.068, z_p)))
        # Верхняя часть задней грани B-стойки вверх к дуге крыши
        _, zr_br, _ = BS.eval_greenhouse_rail(y_b_rear)
        for k in range(1, 8):
            t = k / 7.0
            z_p = 0.915 * (1.0 - t) + (zr_br - 0.021) * t
            x_p = BS.eval_greenhouse_side_x(y_b_rear, z_p) - 0.038
            r_seal_pts.append(Vector((side * x_p, y_b_rear, z_p)))
        # Дуга крыши назад строго до стыка с C-стойкой (Y = -0.922)!
        for k in range(1, 12):
            t = k / 11.0
            y_p = y_b_rear * (1.0 - t) + (-0.922) * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            r_seal_pts.append(Vector((side * (xr - 0.036), y_p, zr - 0.021)))
        # Передний край C-стойки вниз строго по точному фланцу Body_Pillar_C_Panel (tz: 1 -> 0)!
        _, zr_fc_top, _ = BS.eval_greenhouse_rail(-0.922)
        for k in range(1, 11):
            tz = 1.0 - k / 10.0
            y_p = -1.280 * (1.0 - tz) + (-0.922) * tz
            z_p = (BS.eval_z_belt(y_p) + 0.002) * (1.0 - tz) + (zr_fc_top - 0.020) * tz
            x_p = BS.eval_greenhouse_side_x(y_p, z_p) - 0.034
            r_seal_pts.append(Vector((side * x_p, y_p, z_p)))
        # Вертикальный участок вдоль заднего проёма двери от поясной линии вниз к верху арки колеса (Y = -1.278)
        for k in range(1, 5):
            t_v = k / 4.0
            z_j = BS.eval_z_belt(-1.278) * (1.0 - t_v) + 0.672 * t_v
            x_j = BS.eval_body_side_x(-1.278, z_j, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_j, -1.278, z_j)))
        # Нижняя задняя арка проёма: строго по внутреннему канту Body_Pillar_C_Lower_Jamb
        for k in range(1, 11):
            ang = math.radians(78.5 - 73.5 * k / 10.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = max(0.261, min(0.940, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
            x_j = BS.eval_body_side_x(y_j, z_j, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_j, y_j, z_j)))
        # Нижний задний порог вперёд к B-стойке
        y_arch_bot = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(math.radians(5.0))
        for k in range(1, 8):
            t = k / 7.0
            y_p = y_arch_bot * (1.0 - t) + (S.Y_B_PILLAR - 0.068) * t
            x_p = BS.eval_body_side_x(y_p, 0.256, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_p, y_p, 0.261)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Rear_{tag}", r_seal_pts,
                                           radius=0.0065, segments=8, samples=len(r_seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Металлические ответные скобы замков дверей (на B-стойке и C-стойке)
        for (ys, zs, dtag) in [(S.Y_B_PILLAR + 0.055, 0.665, "Front"), (-1.035, 0.695, "Rear")]:
            objs.append(make_box(f"Door_Striker_Plate_{dtag}_{tag}", size=(0.008, 0.045, 0.068),
                                 location=(side * 0.808, ys, zs), bevel=0.002,
                                 mat_name="machined_steel", col=col, parent=parent))
            objs.append(make_box(f"Door_Striker_Loop_{dtag}_{tag}", size=(0.022, 0.010, 0.028),
                                 location=(side * 0.820, ys, zs), bevel=0.003,
                                 mat_name="chrome", col=col, parent=parent))

    # 4. ЗАВОДСКОЙ МЕТАЛЛИЧЕСКИЙ ВОДОСТОЧНЫЙ ЖЁЛОБ БАГАЖНИКА + УПЛОТНИТЕЛЬ НА БОРТИКЕ (0 ДЫР И 0 ВИСЯЩЕЙ РЕЗИНКИ!)
    # По бокам от заднего крыла (X_out) до вертикального фланца проёма багажника (X_in = 0.538) + вертикальный спуск у фонарей!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Верхний горизонтальный водосток вдоль заднего крыла (Y = -1.615 .. -2.085, утоплен на -6 мм под крышку багажника!)
        g_gut = []
        for iy in range(10):
            ty = iy / 9.0
            y_g = -1.615 * (1.0 - ty) + (-2.085) * ty
            z_deck = BS.eval_z_belt(y_g) - 0.020
            x_out = BS.eval_x_belt(y_g) - 0.014
            x_in = 0.536
            g_gut.append([
                Vector((side * x_out, y_g, z_deck - 0.002)),
                Vector((side * (x_in + 0.048), y_g, z_deck - 0.024)),
                Vector((side * (x_in + 0.010), y_g, z_deck - 0.024)),
                Vector((side * x_in,           y_g, z_deck)),
                Vector((side * (x_in - 0.014), y_g, z_deck - 0.028)),
            ])
        objs.append(create_mesh_object(f"Trunk_Gutter_Channel_{tag}", build_grid_bmesh(g_gut),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))
        # Задняя вертикальная металлическая стенка-отбортовка между купольным задним фонарём 3BG и проёмом багажника!
        g_vgut = []
        for iz in range(10):
            tz = iz / 9.0
            z_g = 0.562 * (1.0 - tz) + 0.885 * tz
            x_fl = 0.536
            x_tl = BS.eval_taillight_3bg_in_x(z_g) + 0.004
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

    # Передний металлический поперечный водосток под задним стеклом (Y = -1.615..-1.648)
    g_fgut = []
    for ix in range(12):
        x_g = -0.542 + 1.084 * ix / 11.0
        z_fg = BS.eval_roof_z(x_g, -1.620) - 0.020
        g_fgut.append([
            Vector((x_g, -1.608, z_fg + 0.002)),
            Vector((x_g, -1.622, z_fg - 0.022)),
            Vector((x_g, -1.638, z_fg - 0.022)),
            Vector((x_g, -1.644, z_fg)),
            Vector((x_g, -1.656, z_fg - 0.024)),
        ])
    objs.append(create_mesh_object("Trunk_Front_GutterChannel", build_grid_bmesh(g_fgut),
                                   mat_name="paint_white_inner", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    # Непрерывная резиновая трубка уплотнителя багажника НАДЕТА СТРОГО НА БЕЛЫЙ МЕТАЛЛИЧЕСКИЙ БОРТИК (X=±0.536)!
    t_gutter_pts = []
    # 1. Передняя полка под задним стеклом (-X -> +X)
    for k in range(11):
        x_g = -0.536 + 1.072 * k / 10.0
        z_fg = BS.eval_roof_z(x_g, -1.620) - 0.020
        t_gutter_pts.append(Vector((x_g, -1.644, z_fg + 0.002)))
    # 2. Правый верхний бортик водостока назад (-1.644 -> -2.085)
    for k in range(1, 9):
        t = k / 8.0
        y_g = -1.644 * (1.0 - t) + (-2.085) * t
        z_deck = BS.eval_z_belt(y_g) - 0.020
        t_gutter_pts.append(Vector((0.536, y_g, z_deck + 0.002)))
    # 3. Правый вертикальный бортик вдоль фонаря вниз (Z = 0.884 -> 0.574)
    for k in range(1, 8):
        t = k / 7.0
        z_g = 0.884 * (1.0 - t) + 0.574 * t
        y_s = BS.eval_rear_face_y(0.536, z_g) + 0.032
        t_gutter_pts.append(Vector((0.536, y_s, z_g)))
    # 4. Нижний порог багажника (+X -> -X)
    for k in range(1, 11):
        x_g = 0.536 - 1.072 * k / 10.0
        y_s = BS.eval_rear_face_y(x_g, 0.574) + 0.032
        t_gutter_pts.append(Vector((x_g, y_s, 0.574)))
    # 5. Левый вертикальный бортик вдоль фонаря вверх (Z = 0.574 -> 0.884)
    for k in range(1, 8):
        t = k / 7.0
        z_g = 0.574 * (1.0 - t) + 0.884 * t
        y_s = BS.eval_rear_face_y(0.536, z_g) + 0.032
        t_gutter_pts.append(Vector((-0.536, y_s, z_g)))
    # 6. Левый верхний бортик водостока вперёд (-2.085 -> -1.644)
    for k in range(1, 8):
        t = k / 8.0
        y_g = -2.085 * (1.0 - t) + (-1.644) * t
        z_deck = BS.eval_z_belt(y_g) - 0.020
        t_gutter_pts.append(Vector((-0.536, y_g, z_deck + 0.002)))
    objs.append(make_tube_along_points("Trunk_Opening_Seal", t_gutter_pts, radius=0.0072,
                                       segments=8, samples=len(t_gutter_pts), closed=True,
                                       mat_name="rubber_black", col=col, parent=parent))
    # Задняя поперечная панель кузова (строго ниже полки бампера Z=0.558 — НОЛЬ z-fighting вокруг замка!)
    objs.append(make_box("Trunk_Rear_Valance_Panel", size=(1.08, 0.048, 0.26),
                         location=(0.0, -2.175, 0.420), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    # Пластиковая чёрная накладка порога багажника (строго внутри проёма, не выпирает углами!)
    objs.append(make_box("Trunk_Sill_Trim_Black", size=(1.03, 0.068, 0.020),
                         location=(0.0, -2.162, 0.562), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Trunk_Lock_Striker", size=(0.042, 0.018, 0.026),
                         location=(0.0, -2.185, 0.580), bevel=0.003,
                         mat_name="machined_steel", col=col, parent=parent))

    # 5. Круглая крышка лючка бензобака на правом заднем крыле (как на ref_sedan_03.jpg!)
    y_fuel, z_fuel = -1.685, 0.765
    x_fuel = BS.eval_body_side_x(y_fuel, z_fuel, include_wheel_flare=False) + 0.002
    objs.append(make_cylinder("Fuel_Filler_Flap_R", radius=0.072, depth=0.008, segments=32,
                              axis="X", location=(x_fuel, y_fuel, z_fuel), bevel=0.002,
                              mat_name="paint_candy_white", col=col, parent=parent))
    # Внутренняя горловина и чёрная резьбовая пробка DIESEL под лючком
    objs.append(make_cylinder("Fuel_Filler_Pocket_R", radius=0.066, depth=0.065, segments=24,
                              axis="X", location=(x_fuel - 0.038, y_fuel, z_fuel),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Cap_Diesel", radius=0.028, depth=0.032, segments=20,
                              axis="X", location=(x_fuel - 0.030, y_fuel, z_fuel), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=parent))

    return objs


# ============================================================================
# 6 ОТКРЫВАЕМЫХ ЭЛЕМЕНТОВ КУЗОВА (КАЖДЫЙ НА СВОЁМ ТОЧНОМ ПИВОТЕ ПЕТЛИ!)
# ============================================================================

def _build_side_door(side, is_front, col, root_parent):
    """
    Строит одну из 4 дверей (FL, FR, RL, RR) со всей наружной и внутренней
    металлоконструкцией, оконной рамкой, хромом Highline, стеклом, зеркалом (для передних),
    ручкой, петлями, ограничителем, замком и внутренней алюминиевой панелью-носителем VW B5!
    Возвращает (pivot_empty, список объектов).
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
        y_r = -1.275  # Задняя граница по верху двери над задним колесом (как на реальном Passat B5!)

    piv_emp = make_empty(f"{d_name}_Pivot", location=pivot, col=col, parent=root_parent, size=0.03)
    pv = Vector(pivot)
    objs = []

    # 1. Наружная белая металлическая филёнка двери (от порога Z=0.260 до поясной линии)
    ny, nz = 20, 14
    grid_outer = []
    grid_inner = []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row_o = []
        row_i = []
        for iy in range(ny):
            ty = iy / (ny - 1)
            # Для задней двери задний край плавно повторяет дугу задней колёсной арки (строго монотонно без скачка!)
            z_b_est = 0.260 + tz * (0.935 - 0.260)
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
            # Внутренний стальной каркас двери (отстоит внутрь на 68 мм)
            row_i.append(Vector((side * (x_o - 0.068), y, z)) - pv)
        grid_outer.append(row_o)
        grid_inner.append(row_i)

    # Строим наружную панель с завальцовкой внутрь на 24 мм (для реалистичного торца двери!)
    bm_out = build_grid_bmesh(grid_outer, flange_depth=0.024, flange_dir=(-side, 0, 0))
    outer_obj = create_mesh_object(f"{d_name}_Outer_Skin", bm_out, mat_name="paint_candy_white",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=50.0)
    add_subsurf(outer_obj, levels=1, render_levels=1)
    objs.append(outer_obj)

    # 2. Внутренняя штампованная стальная рама двери + замкнутый торец (начинается на 25 мм — НОЛЬ оверлапа с фланцем!)
    bm_in = bmesh.new()
    in_verts = [[bm_in.verts.new(grid_inner[iz][iy]) for iy in range(ny)] for iz in range(nz)]
    out_edge_verts = [[bm_in.verts.new(Vector((grid_outer[iz][iy].x - side * 0.025, grid_outer[iz][iy].y, grid_outer[iz][iy].z)))
                       for iy in range(ny)] for iz in range(nz)]
    # Торцы двери по 4 сторонам (передний, задний, нижний, верхний)
    for iz in range(nz - 1):
        bm_in.faces.new((out_edge_verts[iz][0], out_edge_verts[iz + 1][0], in_verts[iz + 1][0], in_verts[iz][0]))
        bm_in.faces.new((out_edge_verts[iz][-1], in_verts[iz][-1], in_verts[iz + 1][-1], out_edge_verts[iz + 1][-1]))
    for iy in range(ny - 1):
        bm_in.faces.new((out_edge_verts[0][iy], in_verts[0][iy], in_verts[0][iy + 1], out_edge_verts[0][iy + 1]))
        bm_in.faces.new((out_edge_verts[-1][iy], out_edge_verts[-1][iy + 1], in_verts[-1][iy + 1], in_verts[-1][iy]))
    # Внутренняя штампованная рамка (оставляем центр под алюминиевый щит B5!)
    for iz in range(nz - 1):
        for iy in range(ny - 1):
            if iz < 2 or iz >= nz - 3 or iy < 2 or iy >= ny - 3:
                bm_in.faces.new((in_verts[iz][iy], in_verts[iz + 1][iy], in_verts[iz + 1][iy + 1], in_verts[iz][iy + 1]))
    objs.append(create_mesh_object(f"{d_name}_Inner_Shell", bm_in, mat_name="paint_white_inner",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=42.0))

    # Знаменитый прикручиваемый на болтах алюминиевый щит стеклоподъёмника Passat B5 (примыкает к Inner_Shell!)
    g_car = [[Vector((grid_inner[iz][iy].x + side * 0.002, grid_inner[iz][iy].y, grid_inner[iz][iy].z))
              for iy in range(2, ny - 2)] for iz in range(2, nz - 2)]
    objs.append(create_mesh_object(f"{d_name}_Window_Carrier_Plate", build_grid_bmesh(g_car),
                                   mat_name="cast_aluminum", col=col, parent=piv_emp, smooth=True))

    # Трубчатый брус безопасности внутри двери (концы упираются в передний и задний торцы Inner_Shell!)
    y_mid_f = y_f - 0.012
    y_mid_r = (y_r + 0.012) if is_front else -0.968
    x_beam = side * (BS.eval_body_side_x(0.5 * (y_mid_f + y_mid_r), 0.50) - 0.040)
    objs.append(make_tube_along_points(
        f"{d_name}_Side_Impact_Beam",
        [Vector((x_beam, y_mid_f, 0.52)) - pv, Vector((x_beam, y_mid_r, 0.48)) - pv],
        radius=0.016, segments=12, samples=8, mat_name="forged_steel", col=col, parent=piv_emp
    ))

    # 3. МОНОЛИТНАЯ ЗАМКНУТАЯ П-ОБРАЗНАЯ ОКОННАЯ РАМА ДВЕРИ + ЧЁРНЫЙ ЖЁЛОБ-УПЛОТНИТЕЛЬ + ПЛОСКИЙ ХРОМ HIGHLINE!
    # Строим непрерывную 2D-цепь (y_out, z_out) и (y_in, z_in) по всему периметру окна:
    # - передняя дверь: от переднего угла у зеркала вверх по A-стойке, по крыше и ВНИЗ по вертикальной B-стойке к поясной линии!
    # - задняя дверь: от поясной линии ВВЕРХ по вертикальной B-стойке, по крыше и плавно ВНИЗ по C-стойке (изгиб Хофмайстера)!
    def _eval_frame_z_out(yy):
        _, zr, _ = BS.eval_greenhouse_rail(yy)
        return zr - 0.019

    # Собираем точки наружного и внутреннего контура рамы в плоскости (Y, Z)
    outer_yz = []
    inner_yz = []
    is_bpillar_seg = []
    arch_indices = []

    if is_front:
        y_a0 = y_f - 0.006
        y_b0 = y_r + 0.003
        z_b_bot = BS.eval_z_belt(y_b0) + 0.006
        z_b_top = _eval_frame_z_out(y_b0)
        # Сегмент A: наклонная стойка A + верхняя дуга крыши (22 точки от y_a0 до y_b0)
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
            y_prev, z_prev = raw_out[max(0, k - 1)]
            y_next, z_next = raw_out[min(n_top - 1, k + 1)]
            ty, tz = y_next - y_prev, z_next - z_prev
            ln = max(1e-5, math.hypot(ty, tz))
            # Нормаль внутрь оконного проёма: (-tz, +ty) при движении назад (-Y) и вверх (+Z)
            ny_in, nz_in = -tz / ln, ty / ln
            w_fr = 0.030 if k < 8 else 0.026
            yi = yo + ny_in * w_fr
            zi = zo + nz_in * w_fr
            # Плавное сопряжение в переднем углу у зеркала и в заднем верхнем углу B-стойки
            yi = max(yi, y_b0 + 0.044)
            zi = max(zi, BS.eval_z_belt(yi) + 0.014)
            if k == n_top - 1:
                yi = y_b0 + 0.044
                zi = z_b_top - 0.026
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_bpillar_seg.append(False)
            arch_indices.append(len(outer_yz) - 1)
        # Сегмент B: вертикальная задняя стойка рамы (вдоль B-стойки) сверху вниз к поясной линии!
        n_vert = 10
        for k in range(1, n_vert + 1):
            t = k / n_vert
            yo = y_b0
            zo = (z_b_top - 0.004) * (1.0 - t) + z_b_bot * t
            yi = y_b0 + 0.044
            # Плавное скругление верхнего угла на первых 2 шагах
            zi = (z_b_top - 0.026) * (1.0 - t) + (z_b_bot + 0.006) * t
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_bpillar_seg.append(True)
    else:
        y_b0 = y_f - 0.003
        y_c_top = -0.916
        y_c_bot = -1.268
        z_b_bot = BS.eval_z_belt(y_b0) + 0.006
        z_b_top = _eval_frame_z_out(y_b0)
        z_c_top = _eval_frame_z_out(y_c_top)
        z_c_bot = BS.eval_z_belt(y_c_bot) + 0.006
        # Сегмент A: вертикальная передняя стойка рамы вдоль B-стойки снизу вверх!
        n_vert = 10
        for k in range(n_vert):
            t = k / n_vert
            yo = y_b0
            zo = z_b_bot * (1.0 - t) + (z_b_top - 0.004) * t
            yi = y_b0 - 0.042
            zi = (z_b_bot + 0.006) * (1.0 - t) + (z_b_top - 0.026) * t
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_bpillar_seg.append(True)
        # Сегмент B: верхняя дуга крыши + плавная наклонная дуга вдоль C-стойки вниз к поясной линии!
        n_roof = 14
        n_c = 14
        raw_out = []
        for k in range(n_roof):
            t = k / (n_roof - 1)
            yy = y_b0 * (1.0 - t) + y_c_top * t
            raw_out.append((yy, _eval_frame_z_out(yy)))
        for k in range(1, n_c + 1):
            t = k / n_c
            # Лёгкая плавная выпуклость к C-стойке, строго параллельно Body_Pillar_C_Panel с зазором 5 мм!
            yy = y_c_top * (1.0 - t) + y_c_bot * t
            zz = z_c_top * (1.0 - t) + z_c_bot * t + 0.014 * math.sin(t * math.pi)
            raw_out.append((yy, zz))
        n_tot_r = len(raw_out)
        for k in range(n_tot_r):
            yo, zo = raw_out[k]
            y_prev, z_prev = raw_out[max(0, k - 1)]
            y_next, z_next = raw_out[min(n_tot_r - 1, k + 1)]
            ty, tz = y_next - y_prev, z_next - z_prev
            ln = max(1e-5, math.hypot(ty, tz))
            ny_in, nz_in = -tz / ln, ty / ln
            # В нижней части C-стойки чуть шире для изгиба Хофмайстера
            w_fr = 0.026 if k < n_roof else (0.026 + 0.012 * ((k - n_roof + 1) / n_c))
            yi = yo + ny_in * w_fr
            zi = zo + nz_in * w_fr
            yi = min(yi, y_b0 - 0.042)
            zi = max(zi, BS.eval_z_belt(yi) + 0.012)
            if k == 0:
                yi = y_b0 - 0.042
                zi = z_b_top - 0.026
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_bpillar_seg.append(False)
            arch_indices.append(len(outer_yz) - 1)

    # Строим замкнутый 6-гранный скульптурный профиль оконной рамы (2 материала: Candy White + Gloss Black B-pillar!)
    from materials import get_material
    from geom_utils import set_smooth
    bm_wf = bmesh.new()
    wf_rings = []
    n_wf_pts = len(outer_yz)
    for k in range(n_wf_pts):
        yo, zo = outer_yz[k]
        yi, zi = inner_yz[k]
        xo = BS.eval_greenhouse_side_x(yo, zo) - 0.004
        xi = BS.eval_greenhouse_side_x(yi, zi) - 0.004
        # На вертикальной B-стойке слегка выводим лицевую грань (+2 мм), чтобы B-стойка была заподлицо со стеклом!
        dx_bp = 0.003 if is_bpillar_seg[k] else 0.0
        sec = [
            Vector((side * (xo + dx_bp),       yo, zo)) - pv,  # 0: наружный внешний угол
            Vector((side * (xi + dx_bp + 0.001), yi, zi)) - pv,  # 1: наружный край оконного проёма
            Vector((side * (xi - 0.005),       yi, zi)) - pv,  # 2: уступ под резиновый жёлоб
            Vector((side * (xi - 0.024),       yi, zi)) - pv,  # 3: внутренний край проёма (со стороны салона)
            Vector((side * (xo - 0.026),       yo, zo)) - pv,  # 4: внутренняя задняя стенка рамы
            Vector((side * (xo - 0.010),       yo, zo)) - pv,  # 5: наружный торец рамы
        ]
        wf_rings.append([bm_wf.verts.new(p) for p in sec])
    for k in range(n_wf_pts - 1):
        bp_face = is_bpillar_seg[k] and is_bpillar_seg[k + 1]
        for j in range(6):
            j2 = (j + 1) % 6
            f = bm_wf.faces.new((wf_rings[k][j], wf_rings[k + 1][j], wf_rings[k + 1][j2], wf_rings[k][j2]))
            # На B-стойке наружная и торцевая грани — глянцевый чёрный (как у реального VW B5.5 Highline!), остальная рама — Candy White!
            f.material_index = 1 if (bp_face and j in (0, 1, 5)) else 0
    # Заглушки нижних торцов рамы (чтобы не было открытых дыр при открытии двери)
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

    # 3b. Внутренний бархатистый чёрный резиновый жёлоб-направляющая стекла по всему периметру окна!
    g_ch = []
    for k in range(n_wf_pts):
        yo, zo = outer_yz[k]
        yi, zi = inner_yz[k]
        xi = BS.eval_greenhouse_side_x(yi, zi) - 0.004
        # Сдвигаем на 4 мм вглубь проёма для чёткого чёрного контура
        dy_i = yi - yo
        dz_i = zi - zo
        ln_i = max(1e-5, math.hypot(dy_i, dz_i))
        yn = yi + (dy_i / ln_i) * 0.0055
        zn = zi + (dz_i / ln_i) * 0.0055
        g_ch.append([
            Vector((side * (xi - 0.002), yi, zi)) - pv,
            Vector((side * (xi - 0.003), yn, zn)) - pv,
            Vector((side * (xi - 0.015), yn, zn)) - pv,
            Vector((side * (xi - 0.015), yi, zi)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Window_RunChannel", build_grid_bmesh(g_ch, closed_v=True),
                                   mat_name="rubber_black", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    # 3c. Плоская полированная ХРОМОВАЯ ДУГА Highline (9.5 мм x 3.8 мм — НЕ проволока, а заводской плоский молдинг!)
    g_chr_arch = []
    for idx_k in arch_indices:
        yo, zo = outer_yz[idx_k]
        yi, zi = inner_yz[idx_k]
        dy_c = yi - yo
        dz_c = zi - zo
        ln_c = max(1e-5, math.hypot(dy_c, dz_c))
        uy, uz = dy_c / ln_c, dz_c / ln_c
        # Плоская хромовая лента вдоль наружного края рамы (от 0 до 10 мм внутрь, выступает на 3.8 мм наружу!)
        y0_c, z0_c = yo + uy * 0.001, zo + uz * 0.001
        y1_c, z1_c = yo + uy * 0.011, zo + uz * 0.011
        x0_c = BS.eval_greenhouse_side_x(y0_c, z0_c) - 0.003
        x1_c = BS.eval_greenhouse_side_x(y1_c, z1_c) - 0.003
        g_chr_arch.append([
            Vector((side * (x0_c + 0.0005), y0_c, z0_c)) - pv,
            Vector((side * (x0_c + 0.0042), y0_c + uy * 0.0015, z0_c + uz * 0.0015)) - pv,
            Vector((side * (x1_c + 0.0042), y1_c - uy * 0.0015, z1_c - uz * 0.0015)) - pv,
            Vector((side * (x1_c + 0.0005), y1_c, z1_c)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Chrome_Window_Arch", build_grid_bmesh(g_chr_arch, closed_v=True),
                                   mat_name="chrome", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=40.0))

    # 3d. Нижний подоконный чёрный уплотнитель-бархотка + плоская хромовая подоконная планка Highline!
    y_sill_f = y_f - 0.004
    y_sill_r = (y_r + 0.003) if is_front else -1.270
    g_bsl = []
    g_chr_sill = []
    for k in range(16):
        t = k / 15.0
        yy = y_sill_f * (1.0 - t) + y_sill_r * t
        zb = BS.eval_z_belt(yy)
        xb = BS.eval_x_belt(yy)
        # Чёрный уплотнитель-водосъёмник сверху двери (закрывает щель между наружной и внутренней стенкой!)
        g_bsl.append([
            Vector((side * (xb - 0.002), yy, zb + 0.001)) - pv,
            Vector((side * (xb - 0.002), yy, zb + 0.015)) - pv,
            Vector((side * (xb - 0.024), yy, zb + 0.015)) - pv,
            Vector((side * (xb - 0.024), yy, zb + 0.001)) - pv,
        ])
        # Плоская хромовая подоконная лента снаружи бархотки (9 мм высотой, 3.8 мм выступ)
        g_chr_sill.append([
            Vector((side * (xb + 0.0005), yy, zb + 0.002)) - pv,
            Vector((side * (xb + 0.0045), yy, zb + 0.0035)) - pv,
            Vector((side * (xb + 0.0045), yy, zb + 0.0115)) - pv,
            Vector((side * (xb + 0.0005), yy, zb + 0.013)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Belt_RubberSeal", build_grid_bmesh(g_bsl, closed_v=True),
                                   mat_name="rubber_black", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))
    objs.append(create_mesh_object(f"{d_name}_Chrome_Window_Sill", build_grid_bmesh(g_chr_sill, closed_v=True),
                                   mat_name="chrome", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=40.0))

    # 4. Остекление дверей убрано по запросу пользователя (салон виден напрямую без стёкол!)
    # Профилированная глянцево-чёрная перегородка задней форточки на задней двери (соединяет подоконник с верхней рамой!)
    if not is_front:
        y_div = -1.035
        z_div_bot = BS.eval_z_belt(y_div) + 0.014
        # Вычислим точную высоту внутренней кромки наклонной рамы при y = y_div
        t_div = (y_div - (-0.916)) / (-1.268 - (-0.916))
        z_div_top = (_eval_frame_z_out(-0.916) * (1.0 - t_div) + (BS.eval_z_belt(-1.268) + 0.006) * t_div
                     + 0.014 * math.sin(t_div * math.pi)) - 0.022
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

    # 4b. Крупная конформная виниловая надпись "DriveSim.org" на ОБЕИХ ПЕРЕДНИХ ДВЕРЯХ (открывается вместе с дверью!)
    if is_front:
        nu_d, nv_d = 18, 6
        u_vals_fd = [k / (nu_d - 1) for k in range(nu_d)]
        v_vals_fd = [k / (nv_d - 1) for k in range(nv_d)]
        g_dec_fd = []
        for v in v_vals_fd:
            zz = 0.510 + v * (0.700 - 0.510)
            row = []
            for u in u_vals_fd:
                # Левый борт (side=-1): зритель смотрит с -X -> слева +Y (0.78), справа -Y (0.04)!
                # Правый борт (side=+1): зритель смотрит с +X -> слева -Y (0.04), справа +Y (0.78)!
                yy = (0.78 - u * 0.74) if side < 0 else (0.04 + u * 0.74)
                xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0022
                row.append(Vector((side * xx, yy, zz)) - pv)
            g_dec_fd.append(row)
        # Проверка нормали: на левом борту dP/du=(0,-1,0), dP/dv=(0,0,+1) -> cross=(-1,0,0) НАРУЖУ!
        # На правом борту dP/du=(0,+1,0), dP/dv=(0,0,+1) -> cross=(+1,0,0) НАРУЖУ! -> flip_normal=False для обеих сторон!
        objs.append(_make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec_fd, u_vals_fd, v_vals_fd,
                                          "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 5. Наружный защитный молдинг двери (белый + ХРОМОВАЯ ПОЛОСКА Highline — строго разделены по Z, НОЛЬ оверлапа!)
    y_m_start = y_f - 0.008
    y_m_end = (y_r + 0.008) if is_front else -0.960
    g_dm = []
    for z_m, prot in [(0.420, 0.004), (0.424, 0.014), (0.453, 0.014), (0.456, 0.004)]:
        row = []
        for iy in range(14):
            y = y_m_start + (y_m_end - y_m_start) * iy / 13.0
            xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
            row.append(Vector((side * xm, y, z_m)) - pv)
        g_dm.append(row)
    objs.append(create_mesh_object(f"{d_name}_RubStrip", build_grid_bmesh(g_dm),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    g_dc = []
    for z_m, prot in [(0.4575, 0.005), (0.460, 0.016), (0.469, 0.016), (0.4715, 0.005)]:
        row = []
        for iy in range(14):
            y = y_m_start + (y_m_end - y_m_start) * iy / 13.0
            xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
            row.append(Vector((side * xm, y, z_m)) - pv)
        g_dc.append(row)
    objs.append(create_mesh_object(f"{d_name}_Chrome_Strip", build_grid_bmesh(g_dc),
                                   mat_name="chrome", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=40.0))

    # 6. Изящная обтекаемая наружная ручка двери VW (компактный выступ 21 мм, плоское аэродинамическое сечение!)
    y_h = -0.025 if is_front else -0.895
    z_h = 0.785 if is_front else 0.805
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    # Строим плоскую профилированную дугу ручки (высота 22 мм, толщина 9 мм, выступ ровно 21 мм)
    g_hdl = []
    h_profile_y = [0.068, 0.052, 0.022, -0.018, -0.048, -0.062]
    h_profile_x = [-0.002, 0.015, 0.021,  0.021,  0.015, -0.002]
    sec_xz = [(-0.0045, -0.010), (0.0045, -0.010), (0.0045, 0.010), (-0.0045, 0.010)]
    for iy_h in range(len(h_profile_y)):
        yy = y_h + h_profile_y[iy_h]
        xx_c = BS.eval_body_side_x(yy, z_h, include_wheel_flare=False) + h_profile_x[iy_h]
        row = [Vector((side * (xx_c + sx), yy, z_h + sz)) - pv for (sx, sz) in sec_xz]
        g_hdl.append(row)
    hdl_o = create_mesh_object(f"{d_name}_Exterior_Handle", build_grid_bmesh(g_hdl, closed_v=True),
                               mat_name="paint_candy_white", col=col, parent=piv_emp,
                               smooth=True, edge_split_deg=None)
    add_subsurf(hdl_o, 1, 2)
    objs.append(hdl_o)
    # Компактная заглушка личинки замка (заподлицо с ручкой!)
    cap_h = make_box(f"{d_name}_Handle_Cap", size=(0.016, 0.032, 0.021),
                     location=Vector((side * (x_h + 0.008), y_h - 0.076, z_h)) - pv,
                     bevel=0.005, bevel_segs=3, mat_name="paint_candy_white", col=col, parent=piv_emp)
    add_subsurf(cap_h, 1, 1)
    objs.append(cap_h)
    if is_front and side < 0:
        objs.append(make_cylinder(f"{d_name}_Key_Cylinder", radius=0.005, depth=0.004, segments=16,
                                  axis="X", location=Vector((side * (x_h + 0.017), y_h - 0.076, z_h)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))

    # 7. Наружные зеркала заднего вида (2001 модельный год 3BG — цельный скульптурный корпус с утопленным зеркалом!)
    if is_front:
        y_mir = 0.735
        z_mir = 0.935
        x_mir_base = BS.eval_greenhouse_side_x(y_mir, z_mir)
        # Чёрный треугольник крепления в углу окна (плотно прижат к рамке)
        objs.append(make_box(f"{d_name}_Mirror_Sail", size=(0.020, 0.110, 0.082),
                             location=Vector((side * (x_mir_base - 0.005), y_mir + 0.008, z_mir - 0.010)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        # Изящная наклонная ножка зеркала
        objs.append(make_box(f"{d_name}_Mirror_Arm", size=(0.056, 0.044, 0.026),
                             location=Vector((side * (x_mir_base + 0.026), y_mir - 0.012, z_mir - 0.008)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        # Скульптурный корпус зеркала Candy White с реальным задним ободком (чаша с углублением под стекло!)
        mir_loc = Vector((side * (x_mir_base + 0.106), y_mir - 0.024, z_mir + 0.008)) - pv
        g_mir = []
        n_ring = 28
        # Профильные кольца вдоль Y: от носика (+0.055) через корпус к ободку (-0.028) и внутрь чаши (-0.016)
        rings = [
            ( 0.054, 0.008, 0.006),
            ( 0.044, 0.046, 0.032),
            ( 0.024, 0.072, 0.047),
            (-0.002, 0.082, 0.052),
            (-0.024, 0.082, 0.051),
            (-0.028, 0.079, 0.049),
            (-0.027, 0.073, 0.044),  # внутренний край ободка (углубление под зеркало!)
            (-0.016, 0.070, 0.041),
            (-0.014, 0.005, 0.004),
        ]
        for yy, rx, rz in rings:
            row = []
            for k in range(n_ring):
                a = 2.0 * math.pi * k / n_ring
                # Овально-прямоугольный контур зеркала Passat B5.5 (суперэллипс n=2.4)
                ca, sa = math.cos(a), math.sin(a)
                sx = math.copysign(abs(ca) ** 0.82, ca) * rx
                sz = math.copysign(abs(sa) ** 0.82, sa) * rz
                # Лёгкое сужение к внешнему краю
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
        # Чёрная внутренняя окантовка и утопленное зеркальное полотно ПО ТОЧНОМУ КОНТУРУ СУПЕРЭЛЛИПСА (НОЛЬ пересечения с чашей!)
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

        objs.append(_make_superellipse_plate(f"{d_name}_Mirror_FrameInner", 0.0625, 0.0355, -0.0215, -0.0245, "trim_black_matte"))
        objs.append(_make_superellipse_plate(f"{d_name}_Mirror_Glass",      0.0595, 0.0335, -0.0248, -0.0268, "mirror_chrome"))

    # 8. Кованые петли двери (верхняя и нижняя), резиновая гофра проводки, ограничитель и замок!
    for hz in [0.405, 0.725]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.048, 0.042, 0.056),
                             location=Vector((side * 0.795, y_f - 0.004, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.006, depth=0.062,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.805, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    # Гофрированная резиновая трубка электропроводки двери (видна в открытом проёме!)
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.015, depth=0.075, segments=14,
                              axis="Y", location=Vector((side * 0.778, y_f + 0.015, 0.625)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    # Ограничитель двери (check strap)
    objs.append(make_box(f"{d_name}_Check_Strap", size=(0.018, 0.085, 0.022),
                         location=Vector((side * 0.792, y_f + 0.022, 0.555)) - pv, bevel=0.003,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    # Механизм замка двери на заднем торце (виден при открытии!)
    y_latch = (y_r + 0.012) if is_front else -1.030
    z_latch = 0.665 if is_front else 0.695
    x_latch = BS.eval_body_side_x(y_latch, z_latch, include_wheel_flare=False) - 0.035
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.026, 0.018, 0.085),
                         location=Vector((side * x_latch, y_latch, z_latch)) - pv, bevel=0.003,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_hood(col, root_parent):
    """
    Строит открываемый капот (Hood) VW Passat B5 GP (3BG):
    - Class-A наружная белая панель с силовым куполом и V-рёбрами;
    - внутренняя штампованная рама усиления с технологическими окнами;
    - тёмная шумо-теплоизоляция капота с клипсами;
    - передняя петля замка (striker loop) и предохранительный крюк;
    - петли капота и левый газовый упор!
    """
    pv = Vector(S.PIVOT_HOOD)
    piv_emp = make_empty("Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=root_parent, size=0.16)
    objs = []

    nx, ny = 28, 22
    y_start = S.Y_COWL + 0.038     # +0.903
    y_end = S.Y_GRILLE_TOP - 0.002  # +2.263

    # 1. Наружная Class-A поверхность капота (строго по BS.eval_hood_seam_x — идеальный зазор 3.5 мм с крыльями!)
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

    bm_h = build_grid_bmesh(grid_h, flange_depth=0.018, flange_dir=(0, 0, -1))
    hood_obj = create_mesh_object("Hood_Outer_Skin", bm_h, mat_name="paint_candy_white",
                                  col=col, parent=piv_emp, smooth=True, edge_split_deg=50.0)
    add_subsurf(hood_obj, levels=1, render_levels=1)
    objs.append(hood_obj)

    # 1b. Крупная конформная виниловая надпись "DriveSim.org" на капоте возле логотипа VW (поднимается вместе с капотом!)
    # Стоя СПЕРЕДИ машины (+Y) глядя назад (-Y): слева +X (u=0), справа -X (u=1), внизу ближе к решётке y=2.21 (v=0), вверху y=1.96 (v=1)!
    # dP/du=(-1,0,0), dP/dv=(0,-1,0) -> cross=(0,0,+1) строго ВВЕРХ (+Z)!
    nu_hd, nv_hd = 18, 8
    u_vals_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_vals_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec_hd = []
    for v in v_vals_hd:
        yy = 2.215 - v * (2.215 - 1.975)
        row = []
        for u in u_vals_hd:
            xx = 0.34 - u * 0.68
            zz = BS.eval_hood_z(xx, yy) + 0.0028
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec_hd.append(row)
    objs.append(_make_conformal_decal("Hood_Decal_DriveSim", g_dec_hd, u_vals_hd, v_vals_hd,
                                      "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 2. Внутренний штампованный каркас жёсткости капота (виден при открытом капоте!)
    grid_hi = []
    for iy in range(14):
        ty = iy / 13.0
        y = (y_start + 0.03) + (y_end - y_start - 0.06) * ty
        x_lim = (BS.eval_x_belt(y) - 0.105) * (1.0 - 0.32 * max(0.0, (y - 2.12) / 0.14) ** 1.5)
        row = []
        for ix in range(16):
            u = -1.0 + 2.0 * ix / 15.0
            x = u * x_lim
            z = BS.eval_hood_z(x, y) - 0.022
            # Усиленные диагональные рёбра жёсткости
            is_rib = (iy in (0, 1, 6, 7, 12, 13)) or (ix in (0, 1, 7, 8, 14, 15))
            if not is_rib:
                z += 0.011
            row.append(Vector((x, y, z)) - pv)
        grid_hi.append(row)
    objs.append(create_mesh_object("Hood_Inner_Reinforcement", build_grid_bmesh(grid_hi),
                                   mat_name="paint_white_inner", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))

    # 3. Шумо-теплоизоляционный мат капота (тёмно-серый формованный войлок)
    g_ins = []
    for iy in range(8):
        y = 1.05 + (2.06 - 1.05) * iy / 7.0
        row = []
        for ix in range(10):
            x = -0.52 + 1.04 * ix / 9.0
            z = BS.eval_hood_z(x, y) - 0.025
            row.append(Vector((x, y, z)) - pv)
        g_ins.append(row)
    ins_obj = create_mesh_object("Hood_Insulation_Pad", build_grid_bmesh(g_ins),
                                 mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True)
    add_solidify(ins_obj, thickness=0.008, offset=-1.0)
    objs.append(ins_obj)

    # 4. Замок/петля капота спереди (строго ПОД внутренней кромкой капота Z=0.680 — не пробивает краску!)
    objs.append(make_box("Hood_Striker_Plate", size=(0.105, 0.042, 0.010),
                         location=Vector((0.0, 2.205, 0.678)) - pv, bevel=0.002,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_Striker_Hook", radius=0.0055, depth=0.036, segments=12,
                              axis="Z", location=Vector((0.0, 2.205, 0.658)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.018, 0.14, 0.032),
                             location=Vector((side * 0.675, 0.945, 0.892)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        # Форсунки омывателя лобового стекла под задней кромкой капота
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.022, 0.032, 0.014),
                             location=Vector((side * 0.34, 0.920, 0.916)) - pv, bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))

    # Газовый упор капота (слева под кромкой капота, шток строго соосно входит в цилиндр + шарнир к капоту!)
    objs.append(make_cylinder("Hood_GasStrut_Body", radius=0.009, depth=0.25, segments=14,
                              axis="Y", location=Vector((-0.650, 1.32, 0.815)) - pv,
                              rotation=(-0.14, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_GasStrut_Rod", radius=0.0042, depth=0.21, segments=12,
                              axis="Y", location=Vector((-0.650, 1.48, 0.815 - 0.16 * math.sin(0.14))) - pv,
                              rotation=(-0.14, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))
    objs.append(make_box("Hood_GasStrut_Bracket", size=(0.024, 0.036, 0.048),
                         location=Vector((-0.650, 1.20, 0.848)) - pv, bevel=0.003,
                         mat_name="paint_white_inner", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_trunk_lid(col, root_parent):
    """
    Строит открываемую крышку багажника VW Passat B5 GP (3BG) Седан:
    - верхняя горизонтальная дека + вертикальная задняя стенка с трапециевидной нишей номера;
    - внутренняя штампованная рама + ворсовая обивка багажника + штатный знак аварийной остановки;
    - изогнутые петли «гусиная шея», газовые упоры, электрозамок;
    - эмблема VW, шильдик PASSAT слева, шильдик TDI (с красными DI!) справа, госномер WOB BG 301!
    """
    pv = Vector(S.PIVOT_TRUNK)
    piv_emp = make_empty("Trunk_Lid_Pivot", location=S.PIVOT_TRUNK, col=col, parent=root_parent, size=0.16)
    objs = []

    nx = 26
    # Продольно-вертикальная сетка: 10 шагов по верхней плоскости (Y=-1.625..-2.235)
    # + 10 шагов по задней вертикальной стенке (Z=0.954..0.562)
    grid_t = []
    # Верхняя часть крышки багажника (ширина строго по BS.eval_trunk_seam_x — стык 3.5 мм с задними крыльями!)
    for iy in range(10):
        ty = iy / 9.0
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            y_lip = BS.eval_rear_face_y(u * 0.575, 0.915)
            y = -1.625 * (1.0 - ty) + y_lip * ty
            x_lim = BS.eval_trunk_seam_x(y)
            x = u * x_lim
            z = BS.eval_trunk_z(x, max(y, -2.238))
            row.append(Vector((x, y, z)) - pv)
        grid_t.append(row)

    # Задняя вертикальная плоскость крышки багажника 3BG — ОБНИМАЕТ полукруглую арку задних фонарей 3BG!
    for iz in range(1, 13):
        tz = iz / 12.0
        z = 0.916 * (1.0 - tz) + 0.564 * tz
        x_lim = BS.eval_taillight_3bg_in_x(z) - S.PANEL_GAP
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            y = BS.eval_rear_face_y(x, z)
            if 0.625 < z < 0.785:
                t_rec = (z - 0.625) / (0.785 - 0.625)
                x_rec_lim = 0.305 + 0.045 * t_rec
                if abs(x) < x_rec_lim:
                    edge_f = min(1.0, (x_rec_lim - abs(x)) / 0.025)
                    vert_f = min(1.0, min(z - 0.625, 0.785 - z) / 0.020)
                    y += 0.026 * edge_f * vert_f
            row.append(Vector((x, y, z)) - pv)
        grid_t.append(row)

    bm_t = build_grid_bmesh(grid_t, flange_depth=0.014, flange_dir=(0, 1, 0))
    trunk_obj = create_mesh_object("Trunk_Lid_Outer_Skin", bm_t, mat_name="paint_candy_white",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=None)
    add_subsurf(trunk_obj, levels=1, render_levels=2)
    objs.append(trunk_obj)

    # Внутренняя ворсовая обивка крышки багажника (плавный сдвиг внутрь на сгибе — НОЛЬ пробития внешней панели!)
    g_ti = []
    n_gt = len(grid_t)
    for ir_idx in range(1, n_gt - 1):
        row = grid_t[ir_idx]
        r_in = []
        # Верхняя дека (ir < 9): смещаем вниз по Z; задняя стенка (ir >= 10): смещаем внутрь по +Y; на перегибе — оба!
        k_vert = max(0.0, min(1.0, (ir_idx - 7.5) / 3.0))
        dz_in = -0.032 * (1.0 - k_vert) - 0.014 * k_vert
        dy_in = 0.016 * (1.0 - k_vert) + 0.042 * k_vert
        for p in row[2:-2:2]:
            r_in.append(Vector((p.x * 0.94, p.y + dy_in, p.z + dz_in)))
        g_ti.append(r_in)
    objs.append(create_mesh_object("Trunk_Lid_Inner_Liner", build_grid_bmesh(g_ti),
                                   mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True))

    # Штатный футляр красного знака аварийной остановки на внутренней стороне крышки (фишка VW 3BG!)
    objs.append(make_box("Trunk_Warning_Triangle_Case", size=(0.43, 0.034, 0.052),
                         location=Vector((0.0, -1.96, 0.922)) - pv, bevel=0.005,
                         mat_name="badge_red", col=col, parent=piv_emp))

    # Замок багажника в нижней кромке (прилегает к внутренней панели крышки!) + две петли «гусиная шея»
    objs.append(make_box("Trunk_Latch_Mechanism", size=(0.075, 0.042, 0.045),
                         location=Vector((0.0, -2.222, 0.590)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        hinge_pts = [
            Vector((side * 0.54, -1.65, 0.935)) - pv,
            Vector((side * 0.54, -1.78, 0.875)) - pv,
            Vector((side * 0.54, -1.92, 0.945)) - pv,
        ]
        objs.append(make_tube_along_points(f"Trunk_Gooseneck_Hinge_{tag}", hinge_pts,
                                           radius=0.011, segments=10, samples=14,
                                           mat_name="paint_white_inner", col=col, parent=piv_emp))

    # Фирменная накладка-козырёк над нишей заднего номера VW 3BG + 2 плафона подсветки номера + клавиша замка багажника!
    y_bar_t = BS.eval_rear_face_y(0.0, 0.778) + 0.002
    objs.append(make_box("Trunk_License_LightBar", size=(0.565, 0.032, 0.020),
                         location=Vector((0.0, y_bar_t, 0.778)) - pv, bevel=0.004,
                         mat_name="paint_candy_white", col=col, parent=piv_emp))
    # Клавиша электрозамка багажника (резиновая по центру под козырьком)
    objs.append(make_box("Trunk_Release_SwitchPad", size=(0.088, 0.018, 0.012),
                         location=Vector((0.0, y_bar_t + 0.004, 0.766)) - pv, bevel=0.003,
                         mat_name="rubber_black", col=col, parent=piv_emp))
    # Два прозрачных плафона подсветки заднего номера
    for x_lp, ltag in [(-0.145, "L"), (0.145, "R")]:
        objs.append(make_box(f"Trunk_PlateLight_Housing_{ltag}", size=(0.068, 0.020, 0.011),
                             location=Vector((x_lp, y_bar_t + 0.002, 0.766)) - pv, bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"Trunk_PlateLight_Lens_{ltag}", size=(0.056, 0.014, 0.005),
                             location=Vector((x_lp, y_bar_t + 0.002, 0.761)) - pv, bevel=0.001,
                             mat_name="glass_headlight", col=col, parent=piv_emp))

    # Задний госномер WOB BG 301 в объёмной 4-сторонней немецкой рамке Kennzeichenhalter с полосой "DriveSim.org"!
    # Вычисляем локальный наклон ниши крышки багажника, чтобы номер и рамка сидели строго параллельно плоскости крышки!
    z_pl_c = 0.696
    y_pl_c = BS.eval_rear_face_y(0.0, z_pl_c) + 0.004
    dy_pl_s = BS.eval_rear_face_y(0.0, z_pl_c + 0.05) - BS.eval_rear_face_y(0.0, z_pl_c - 0.05)
    tilt_pl = -math.atan2(dy_pl_s, 0.10)
    rpl_piv = make_empty("Rear_License_Plate_Pivot", location=Vector((0.0, y_pl_c, z_pl_c)) - pv,
                         rotation=(tilt_pl, 0.0, 0.0), col=col, parent=piv_emp, size=0.02)
    # Задняя несущая подложка рамки + 4 объёмных бортика (нижний 18 мм под надпись DriveSim.org!)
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
    # Нижняя расширенная рекламная планка рамки Kennzeichenhalter ("DriveSim.org")
    rim_bot = make_box("Rear_License_Plate_RimBot", size=(0.534, 0.009, 0.019),
                       location=(0.0, -0.002, -0.064), bevel=0.002,
                       mat_name="trim_black_matte", col=col, parent=rpl_piv)
    objs.append(rim_bot)
    # Конформная лицевая табличка нижней полосы рамки с надписью DriveSim.org
    g_hbot = [
        [Vector((-0.255, -0.0068, -0.0725)), Vector((0.255, -0.0068, -0.0725))],
        [Vector((-0.255, -0.0068, -0.0555)), Vector((0.255, -0.0068, -0.0555))],
    ]
    objs.append(_make_conformal_decal("Rear_PlateHolder_Text", g_hbot, [0.0, 1.0], [0.0, 1.0],
                                      "plate_holder_drivesim", col=col, parent=rpl_piv, flip_normal=False))
    # Сама штампованная алюминиевая пластина номера WOB BG 301 (утоплена строго внутри бортиков рамки!)
    pl_obj = make_box("Rear_License_Plate", size=(0.520, 0.004, 0.112),
                      location=(0.0, -0.0025, 0.0), bevel=0.001,
                      mat_name="license_plate", col=col, parent=rpl_piv)
    assign_planar_uv(pl_obj.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(pl_obj)
    # Два аккуратных хромированных винта крепления номера
    for x_sc, stag in [(-0.205, "L"), (0.205, "R")]:
        objs.append(make_cylinder(f"Rear_License_Plate_Bolt_{stag}", radius=0.0032, depth=0.003,
                                  segments=12, axis="Y", location=(x_sc, -0.0052, 0.0),
                                  mat_name="chrome", col=col, parent=rpl_piv))

    # Чёткая 3D-эмблема VW на крышке багажника на наклонном пивоте строго по касательной крышки (НОЛЬ оверлапа!)
    y_vw = BS.eval_rear_face_y(0.0, 0.848) - 0.006
    dy_vw = BS.eval_rear_face_y(0.0, 0.898) - BS.eval_rear_face_y(0.0, 0.798)
    tilt_trunk_vw = -math.atan2(dy_vw, 0.100)
    tvw_piv = make_empty("Trunk_VW_Emblem_Pivot", location=Vector((0.0, y_vw, 0.848)) - pv,
                         col=col, parent=piv_emp, size=0.025)
    tvw_piv.rotation_euler = (tilt_trunk_vw, 0.0, 0.0)
    objs.append(make_cylinder("Trunk_VW_Emblem_Base", radius=0.0468, depth=0.006, segments=32,
                              axis="Y", location=(0.0, 0.0, 0.0),
                              mat_name="gloss_black", col=col, parent=tvw_piv))
    objs.append(make_hollow_cylinder("Trunk_VW_Emblem_Ring", r_outer=0.056, r_inner=0.0472, depth=0.009,
                                     segments=32, axis="Y", location=(0.0, -0.001, 0.0),
                                     mat_name="chrome", col=col, parent=tvw_piv))
    for (p1, p2) in [
        ((-0.028, 0.036), (-0.011, -0.036)), ((-0.011, -0.036), (0.000, -0.002)),
        ((0.000, -0.002), (0.011, -0.036)), ((0.011, -0.036), (0.028, 0.036)),
        ((-0.018, 0.040), (0.000, 0.006)), ((0.000, 0.006), (0.018, 0.040)),
    ]:
        pts_vw = [
            Vector((p1[0], -0.0055, p1[1])),
            Vector((p2[0], -0.0055, p2[1])),
        ]
        objs.append(make_tube_along_points("Trunk_VW_Stroke", pts_vw, radius=0.0036, segments=8,
                                           samples=4, mat_name="chrome", col=col, parent=tvw_piv))

    # Настоящие объёмные 3D-шильдики PASSAT (слева, хром) и T (хром) + DI (красные) справа!
    # Вычисляем локальную касательную крышки багажника, чтобы крайние буквы НЕ тонули в белой краске!
    from materials import get_material
    def make_3d_badge(bname, text_str, x_w, z_w, mat_nm, size=0.032):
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

    objs.append(make_3d_badge("Badge_PASSAT_3D", "PASSAT", -0.435, 0.798, "chrome", size=0.031))
    objs.append(make_3d_badge("Badge_T_3D", "T", 0.402, 0.798, "chrome", size=0.035))
    objs.append(make_3d_badge("Badge_DI_3D", "DI", 0.438, 0.798, "badge_red", size=0.035))

    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает весь внешний кузов и все 6 открываемых панелей, возвращает словарь пивотов."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    # Передние и задние крылья с чистой радиальной топологией арок (ровные вырезы под фары и фонари!)
    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=2.092,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.001, is_front=True,
                             col=col_body, parent=root_parent)
        # Заднее крыло заканчивается ровно по наружной кромке заднего фонаря (-2.145), полностью открывая фонарь!
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=-0.985,
                             y_rear_limit=-2.145, is_front=False,
                             col=col_body, parent=root_parent)
        # Прозрачный овальный повторитель поворота 2001 г. на переднем крыле
        y_rep, z_rep = 0.960, 0.695
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=False) + 0.003
        make_box(f"Side_Repeater_2001_{tag}", size=(0.010, 0.056, 0.024),
                 location=(side * x_rep, y_rep, z_rep), bevel=0.008,
                 mat_name="glass_headlight", col=col_body, parent=root_parent)

    _build_front_bumper(col_body, parent=root_parent)
    _build_rear_bumper(col_body, parent=root_parent)
    _build_roof_pillars_sills_jambs(col_body, parent=root_parent)

    # 6 открываемых элементов на точных пивотах
    pivots = {}
    pivots["Door_FL"], _ = _build_side_door(-1, True,  col_clos, root_parent)
    pivots["Door_FR"], _ = _build_side_door( 1, True,  col_clos, root_parent)
    pivots["Door_RL"], _ = _build_side_door(-1, False, col_clos, root_parent)
    pivots["Door_RR"], _ = _build_side_door( 1, False, col_clos, root_parent)
    pivots["Hood"], _    = _build_hood(col_clos, root_parent)
    pivots["Trunk"], _   = _build_trunk_lid(col_clos, root_parent)

    return pivots
