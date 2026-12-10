# -*- coding: utf-8 -*-
"""
Построение Class-A кузова BMW 5 Series E39 Touring (2000 Facelift) · 530d (Alpinweiß III 300)
и всех 6 открываемых элементов (4 двери с исправленными нормалями рамок и жёстким BVH-стыком,
длинный капот с 3D-эмблемой BMW и деколью DriveSim.org, 5-я дверь багажника Touring с внутренними
секциями L-образных фонарей Celis, 3D-эмблемой BMW, 3D-шильдиком '530d' и номером 'M E3 900'):
- Полностью БЕЗ оконных стёкол (чистые открытые проёмы с чёрными резиновыми уплотнителями);
- Выраженный изгиб Хофмайстера (Hofmeister kink) на 3-м боковом окне с хром-окантовкой Chromeline;
- Передний бампер Facelift 2000 с чёрными боковыми молдингами, нижней решёткой с перемычкой и 2 круглыми ПТФ;
- Чёрные заводские продольные рейлинги крыши, боковой молдинг и чёткая плечевая грань BMW E39!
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
    make_tube_along_points, make_bmw_roundel, add_subsurf, add_solidify,
    assign_planar_uv, set_smooth,
)


def make_conformal_decal(name, grid_pts, u_vals, v_vals, mat_name, col, parent=None, flip_normal=False):
    """Строит тонкую конформную деколь по сетке (nv x nu) с точными незеркальными UV."""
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
    Радиальное переднее или длинное заднее крыло BMW E39 Touring с переходом на шов бампера Z=0.562
    и точным вырезом под переднюю фару / внешний блок L-образного заднего фонаря!
    """
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    n_ang = 42
    n_rad = 8
    ang_start = math.radians(-14.0) if is_front else math.radians(10.0)
    ang_end = math.radians(165.0) if is_front else math.radians(194.0)
    z_bumper_seam = 0.562
    phi_seam_f = math.pi - math.asin((z_bumper_seam - z_ax) / r_arch)
    phi_seam_r = math.asin((z_bumper_seam - z_ax) / r_arch)
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_s = (BS.eval_z_belt(1.98) - z_ax) / _cz_s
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
                y0 = y_seam_arch_f + t_seg * (2.105 - y_seam_arch_f)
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
                    y_edge = 2.115 + 0.055 * (tz_hl ** 1.15)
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
                    z_bot_e = max(z_bot_e, 0.195)
                if (not is_front) and cy < 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if (not is_front) and y_edge > y_ax + r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.195)
                z_edge = max(z_bot_e, min(BS.eval_z_belt(y_edge), z_ax + s_max * cz))

                if is_front and y_edge > 2.10:
                    tz_hl = max(0.0, min(1.0, (z_edge - z_bumper_seam) / max(0.05, BS.eval_z_belt(y_front_limit) - z_bumper_seam)))
                    y_hl_cut = 2.115 + 0.055 * (tz_hl ** 1.15)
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
    top_row_inner = [Vector((side * (abs(p.x) - 0.022), p.y, p.z)) for p in top_row_outer]
    grid.append(top_row_inner)

    obj = create_mesh_object(name, build_grid_bmesh(grid), mat_name="paint_alpine_white",
                             col=col, parent=parent, smooth=True, edge_split_deg=None)
    add_subsurf(obj, levels=1, render_levels=2)

    # Верхняя горизонтальная полка переднего крыла строго по BS.eval_hood_z
    if is_front:
        g_shelf = []
        y_s0, y_s1 = S.Y_DOOR_F_FRONT + 0.002, 2.135
        for iy in range(18):
            ty_s = iy / 17.0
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
                                  mat_name="paint_alpine_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_o, 1, 1)
    else:
        # Верхний угловой элемент кузова над внешним блоком L-образного заднего фонаря (Z=0.848..0.935)
        # и нижняя узкая полка под фонарём (Z=0.562..0.592) — 100% аутентично фото c03 и 0 щелей!
        for z_a, z_b, ptag in [(0.846, 0.935, "AboveLamp"), (0.562, 0.596, "BelowLamp")]:
            g_c = []
            for iz in range(5):
                z = z_a + (z_b - z_a) * iz / 4.0
                x_in = BS.eval_tailgate_width_x(z) + 0.002
                x_cor = BS.eval_body_side_x(y_rear_limit, z, include_wheel_flare=False) - 0.016
                row = []
                for iu in range(10):
                    u = iu / 9.0
                    if u <= 0.65:
                        t = u / 0.65
                        xm = x_in + (x_cor - x_in) * t
                        yy = BS.eval_rear_face_y(xm, z)
                    else:
                        t = (u - 0.65) / 0.35
                        yc = BS.eval_rear_face_y(x_cor, z)
                        yy = yc * (1.0 - t) + (y_rear_limit + 0.005) * t
                        xm = x_cor * (1.0 - t) + BS.eval_body_side_x(yy, z, include_wheel_flare=False) * t
                    row.append(Vector((side * xm, yy, z)))
                g_c.append(row)
            if side < 0:
                g_c = [list(reversed(r)) for r in g_c]
            create_mesh_object(f"{name}_{ptag}",
                               build_grid_bmesh(g_c, flange_depth=0.022, flange_dir=(0, 1, 0)),
                               mat_name="paint_alpine_white", col=col, parent=parent,
                               smooth=True, edge_split_deg=48.0)

    return obj


def _build_front_bumper_facelift(col, parent=None):
    """
    Передний бампер BMW E39 Facelift (09/2000):
    - Белая обтекаемая скорлупа Alpinweiß III (Z=0.205..0.559);
    - Чёрные защитные боковые/угловые молдинги (с разрывом по центру под рамку номера M E3 900);
    - Широкая нижняя воздухозаборная решётка с окрашенной в белый цвет горизонтальной перемычкой Facelift 2000;
    - 2 КУЛЬТОВЫЕ КРУГЛЫЕ ПТФ (противотуманные фары) в боковых чёрных нишах бампера!
    """
    objs = []
    n_s = 68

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

    # 1. Белая основная скорлупа бампера (Z=0.195..0.559, 3 мм ниже шва крыла/фар Z=0.562!)
    z_levels_w = [0.195, 0.228, 0.358, 0.382, 0.432, 0.482, 0.525, 0.550, 0.559]
    grid_w = []
    for iz, z in enumerate(z_levels_w):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            if iz in (1, 2) and abs(p.x) < 0.70 and p.y > 2.10:
                p.y -= 0.056  # глубокая ниша под нижнюю чёрную решётку и 2 круглые ПТФ!
            row.append(p)
        grid_w.append(row)
    row_top_in = []
    for i, p in enumerate(grid_w[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.045 * max(0.0, 1.0 - (abs(s) / 0.85) ** 2) + 0.012
        row_top_in.append(Vector((p.x * (1.0 - 0.025 * (1.0 - abs(s))), p.y - fl, p.z)))
    grid_w.append(row_top_in)
    fb_obj = create_mesh_object("Front_Bumper_White", build_grid_bmesh(grid_w),
                                mat_name="paint_alpine_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(fb_obj, 1, 1)
    objs.append(fb_obj)

    # 2. Нижний чёрный аэродинамический сплиттер-губа бампера (Z=0.155..0.199)
    z_val = [0.155, 0.168, 0.184, 0.199]
    grid_v = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            if iz == 0:
                p.y -= 0.048
                p.x *= 0.96
            row.append(p)
        grid_v.append(row)
    objs.append(create_mesh_object("Front_Bumper_Lower_Valance", build_grid_bmesh(grid_v),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 3. ЧЁРНЫЙ ЗАЩИТНЫЙ МОЛДИНГ ПО БОКАМ И УГЛАМ БАМПЕРА E39 (с разрывом в центре под номер!)
    for side, tag in [(-1, "L"), (1, "R")]:
        s_vals = [side * (0.215 + 0.755 * k / 22.0) for k in range(23)]
        g_rub = []
        for z_off, protrude in [(0.440, -0.004), (0.445, 0.015), (0.478, 0.015), (0.483, -0.004)]:
            row = []
            for s in s_vals:
                p = bumper_pt(s, z_off)
                n_out = Vector((p.x, max(0.0, p.y - 1.65), 0.0)).normalized()
                row.append(p + n_out * protrude)
            g_rub.append(row)
        objs.append(create_mesh_object(f"Front_Bumper_RubStrip_{tag}", build_grid_bmesh(g_rub),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

    # 4. НИЖНЯЯ РЕШЁТКА БАМПЕРА FACELIFT 2000 С ГОРИЗОНТАЛЬНОЙ БЕЛОЙ ПЕРЕМЫЧКОЙ + ЧЁРНЫЕ РЁБРА!
    g_bg = []
    for z in [0.226, 0.360]:
        row = []
        for i in range(30):
            s = -0.58 + 1.16 * i / 29.0
            p = bumper_pt(s, z)
            p.y -= 0.036  # строго спереди утопленной белой скорлупы (-0.056) -> глубокий чёрный проём!
            row.append(p)
        g_bg.append(row)
    objs.append(create_mesh_object("Front_Lower_Intake_Backing", build_grid_bmesh(g_bg),
                                   mat_name="gloss_black", col=col, parent=parent, smooth=True))

    # Центральная белая горизонтальная перемычка-рассекатель (визитная карточка рестайла 09/2000!)
    g_cbar = []
    for dz, dy in [(-0.011, -0.028), (-0.011, 0.002), (0.011, 0.002), (0.011, -0.028)]:
        row = []
        for i in range(24):
            s = -0.43 + 0.86 * i / 23.0
            p = bumper_pt(s, 0.296 + dz)
            p.y += dy
            row.append(p)
        g_cbar.append(row)
    objs.append(create_mesh_object("Front_Lower_Facelift_CenterBar",
                                   build_grid_bmesh(g_cbar, closed_u=True),
                                   mat_name="paint_alpine_white", col=col, parent=parent,
                                   smooth=True, edge_split_deg=44.0))

    # Тонкие чёрные горизонтальные ламели выше и ниже центральной перемычки
    for il, z_lam in enumerate([0.252, 0.273, 0.320, 0.341]):
        g_lam = []
        for dz, dy in [(-0.0032, -0.034), (-0.0032, -0.012), (0.0032, -0.012), (0.0032, -0.034)]:
            row = []
            for i in range(22):
                s = -0.42 + 0.84 * i / 21.0
                p = bumper_pt(s, z_lam + dz)
                p.y += dy
                row.append(p)
            g_lam.append(row)
        objs.append(create_mesh_object(f"Front_Lower_Slat_{il+1}",
                                       build_grid_bmesh(g_lam, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # 5. ДВЕ КРУГЛЫЕ ПРОТИВОТУМАННЫЕ ФАРЫ (ПТФ) FACELIFT 2000 В БОКОВЫХ НИШАХ БАМПЕРА!
    for side, tag in [(-1, "L"), (1, "R")]:
        p_fog = bumper_pt(side * 0.490, 0.294)
        yaw_f = -side * 0.20
        # Чёрный фигурный подиум-накладка вокруг круглой ПТФ (строго спереди скорлупы -> 0 перекрытия!)
        objs.append(make_box(f"Front_FogLight_BezelBox_{tag}", size=(0.155, 0.044, 0.118),
                             location=(p_fog.x, p_fog.y - 0.016, p_fog.z),
                             rotation=(0.0, 0.0, yaw_f), bevel=0.010,
                             mat_name="trim_black_matte", col=col, parent=parent))
        # Круглый ободок ПТФ + глубокий зеркальный отражатель + лампа + прозрачное стекло!
        objs.append(make_hollow_cylinder(f"Front_FogLight_Ring_{tag}", r_outer=0.048, r_inner=0.040,
                                         depth=0.024, segments=28, axis="Y",
                                         location=(p_fog.x, p_fog.y + 0.004, p_fog.z),
                                         rotation=(0.0, 0.0, yaw_f), mat_name="gloss_black",
                                         col=col, parent=parent))
        objs.append(make_cylinder(f"Front_FogLight_Reflector_{tag}", radius=0.040, depth=0.018,
                                  segments=24, axis="Y",
                                  location=(p_fog.x, p_fog.y - 0.004, p_fog.z),
                                  rotation=(0.0, 0.0, yaw_f), mat_name="mirror_chrome",
                                  col=col, parent=parent))
        objs.append(make_cylinder(f"Front_FogLight_Bulb_{tag}", radius=0.011, depth=0.018,
                                  segments=14, axis="Y",
                                  location=(p_fog.x, p_fog.y + 0.005, p_fog.z),
                                  rotation=(0.0, 0.0, yaw_f), mat_name="chrome",
                                  col=col, parent=parent))
        objs.append(make_cylinder(f"Front_FogLight_Glass_{tag}", radius=0.041, depth=0.006,
                                  segments=26, axis="Y",
                                  location=(p_fog.x, p_fog.y + 0.014, p_fog.z),
                                  rotation=(0.0, 0.0, yaw_f), mat_name="glass_headlight",
                                  col=col, parent=parent))

    return objs


def _build_rear_bumper_touring(col, parent=None):
    """
    Задний бампер BMW E39 Touring (2000 Facelift):
    - Благородная широкая погрузочная полка под 5-й дверью (Z=0.559);
    - Чёрный защитный молдинг E39 по всему периметру бампера;
    - Нижняя чёрная вставка диффузора;
    - Крупная конформная виниловая надпись 'DriveSim.org' по центру!
    """
    objs = []
    n_s = 66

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

    # 1. Белая скорлупа заднего бампера (Z=0.268..0.559)
    z_levels = [0.268, 0.320, 0.405, 0.468, 0.518, 0.548, 0.559]
    grid_rb = []
    for z in z_levels:
        row = [rbumper_pt(-1.0 + 2.0 * i / (n_s - 1), z) for i in range(n_s)]
        grid_rb.append(row)
    shelf = []
    for i, p in enumerate(grid_rb[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.056 * max(0.0, 1.0 - (abs(s) / 0.80) ** 2) + 0.014
        shelf.append(Vector((p.x * (1.0 - 0.03 * (1.0 - abs(s))), p.y + fl, 0.559)))
    grid_rb.append(shelf)
    rb_obj = create_mesh_object("Rear_Bumper_White", build_grid_bmesh(grid_rb),
                                mat_name="paint_alpine_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(rb_obj, 1, 1)
    objs.append(rb_obj)

    # 2. Нижняя чёрная юбка заднего бампера (Z=0.205..0.267)
    z_val = [0.205, 0.225, 0.246, 0.267]
    grid_rv = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, z)
            if iz == 0:
                p.y += 0.038 * max(0.0, 1.0 - abs(s))
                p.x *= 0.97
            row.append(p)
        grid_rv.append(row)
    objs.append(create_mesh_object("Rear_Bumper_Lower_Valance", build_grid_bmesh(grid_rv),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 3. Чёрный защитный молдинг заднего бампера BMW E39
    s_all = [-0.96 + 1.92 * k / 52.0 for k in range(53)]
    g_rrub = []
    for z_off, prot in [(0.478, -0.006), (0.482, 0.014), (0.514, 0.014), (0.518, -0.006)]:
        row = []
        for s in s_all:
            p = rbumper_pt(s, z_off)
            n_out = Vector((p.x, min(0.0, p.y + 1.65), 0.0)).normalized()
            row.append(p + n_out * prot)
        g_rrub.append(row)
    objs.append(create_mesh_object("Rear_Bumper_RubStrip", build_grid_bmesh(g_rrub),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=45.0))

    # 4. Крупная конформная виниловая надпись 'DriveSim.org' по центру заднего бампера!
    nu_d, nv_d = 18, 6
    u_rb = [k / (nu_d - 1) for k in range(nu_d)]
    v_rb = [k / (nv_d - 1) for k in range(nv_d)]
    g_dec = []
    for v in v_rb:
        zz = 0.298 + v * (0.442 - 0.298)
        row = []
        for u in u_rb:
            xx = -0.46 + u * 0.92
            yy = BS.eval_rear_face_y(xx, zz) - 0.0045
            row.append(Vector((xx, yy, zz)))
        g_dec.append(row)
    objs.append(make_conformal_decal("Rear_Bumper_Decal_DriveSim", g_dec, u_rb, v_rb,
                                     "decal_drivesim", col=col, parent=parent, flip_normal=False))
    return objs


def _build_roof_pillars_rails_hofmeister(col, parent=None):
    """
    Длинная крыша BMW E39 Touring с открытым люком (БЕЗ стекла!), чёрными рейлингами на 3 опорах,
    стойками A/B/C/D, 3-м окном багажника с ВЫРАЖЕННЫМ ИЗГИБОМ ХОФМАЙСТЕРА (Hofmeister kink)
    и хромированной окантовкой, порогами, дверными проёмами, уплотнителями и лючком бензобака!
    """
    objs = []

    # 1. Крыша Touring (4 патча вокруг открытого люка X in [-0.35, +0.35], Y in [-0.36, +0.08], до Y=-2.042!)
    def make_roof_patch(name, x0, x1, y0, y1, nx=12, ny=10):
        grid = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr_lim, _, _ = BS.eval_greenhouse_rail(y)
            xr_roof = xr_lim - 0.048
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_roof, x0) if abs(x0) > 0.48 else x0
                xb = math.copysign(xr_roof, x1) if abs(x1) > 0.48 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y))))
            grid.append(row)
        return create_mesh_object(name, build_grid_bmesh(grid, flange_depth=0.010, flange_dir=(0, 0, -1)),
                                  mat_name="paint_alpine_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)

    objs.append(make_roof_patch("Roof_Front_Header", -0.60,  0.60,  0.082,  0.222, nx=20, ny=6))
    objs.append(make_roof_patch("Roof_Rear_Panel",   -0.60,  0.60, -2.042, -0.362, nx=20, ny=18))
    objs.append(make_roof_patch("Roof_Side_Strip_L", -0.60, -0.352, -0.360, 0.080, nx=6, ny=12))
    objs.append(make_roof_patch("Roof_Side_Strip_R",  0.352,  0.60, -0.360, 0.080, nx=6, ny=12))

    # Резиновый уплотнитель открытого проёма люка (БЕЗ стекла!)
    sun_pts = [
        (-0.346,  0.074, BS.eval_roof_z(-0.346,  0.074) - 0.005),
        ( 0.000,  0.074, BS.eval_roof_z( 0.000,  0.074) - 0.005),
        ( 0.346,  0.074, BS.eval_roof_z( 0.346,  0.074) - 0.005),
        ( 0.346, -0.140, BS.eval_roof_z( 0.346, -0.140) - 0.005),
        ( 0.346, -0.354, BS.eval_roof_z( 0.346, -0.354) - 0.005),
        ( 0.000, -0.354, BS.eval_roof_z( 0.000, -0.354) - 0.005),
        (-0.346, -0.354, BS.eval_roof_z(-0.346, -0.354) - 0.005),
        (-0.346, -0.140, BS.eval_roof_z(-0.346, -0.140) - 0.005),
    ]
    objs.append(make_tube_along_points("Sunroof_Opening_Seal", sun_pts, radius=0.005, segments=8,
                                       samples=48, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. ЗАВОДСКИЕ ЧЁРНЫЕ ПРОДОЛЬНЫЕ РЕЙЛИНГИ КРЫШИ BMW E39 TOURING (как на фото c01/c02/c03!)
    for side, tag in [(-1, "L"), (1, "R")]:
        rail_pts = []
        for k in range(20):
            t = k / 19.0
            yr = 0.05 * (1.0 - t) + (-1.94) * t
            xr, _, _ = BS.eval_greenhouse_rail(yr)
            x_bar = side * (xr - 0.074)
            h_lift = 0.044 * (
                math.sin(min(1.0, t / 0.12) * math.pi * 0.5)
                * math.sin(min(1.0, (1.0 - t) / 0.12) * math.pi * 0.5)
            )
            z_bar = BS.eval_roof_z(abs(x_bar), yr) + 0.006 + h_lift
            rail_pts.append(Vector((x_bar, yr, z_bar)))
        objs.append(make_tube_along_points(f"Roof_Rail_Bar_{tag}", rail_pts, radius=0.0135,
                                           segments=12, samples=34, mat_name="trim_black_matte",
                                           col=col, parent=parent))
        for yr_f, ftag in [(0.05, "Front"), (-0.94, "Mid"), (-1.94, "Rear")]:
            xr_f, _, _ = BS.eval_greenhouse_rail(yr_f)
            xf = side * (xr_f - 0.074)
            zf = BS.eval_roof_z(abs(xf), yr_f)
            h_p = 0.026 if ftag != "Mid" else 0.050
            objs.append(make_box(f"Roof_Rail_Foot_{ftag}_{tag}", size=(0.032, 0.105, h_p),
                                 location=(xf, yr_f, zf + h_p * 0.5 - 0.004), bevel=0.006,
                                 mat_name="trim_black_matte", col=col, parent=parent))

    # 3. Боковые пороги, дуги крыши A..D, стойки B, C и наклонная D-стойка с ИЗГИБОМ ХОФМАЙСТЕРА!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Окрашенный порог (Z=0.195..0.252)
        g_sill = []
        for z, x_in in [(0.195, 0.002), (0.222, 0.0), (0.252, 0.0), (0.253, 0.056), (0.238, 0.116), (0.228, 0.145)]:
            row = []
            for iy in range(26):
                y = -0.920 + (1.160 - (-0.920)) * iy / 25.0
                x = BS.eval_body_side_x(y, min(z, 0.252), include_wheel_flare=False) - x_in
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        objs.append(create_mesh_object(f"Body_Sill_{tag}", build_grid_bmesh(g_sill),
                                       mat_name="paint_alpine_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        # Чёрная антигравийная юбка порога (Z=0.155..0.194)
        g_bsk = []
        for z, dx in [(0.155, 0.058), (0.162, 0.008), (0.194, 0.001)]:
            row = []
            for iy in range(22):
                y = -0.915 + (1.155 - (-0.915)) * iy / 21.0
                x = BS.eval_body_side_x(y, max(z, 0.162), include_wheel_flare=False) - dx
                row.append(Vector((side * x, y, z)))
            g_bsk.append(row)
        objs.append(create_mesh_object(f"Sill_Black_Skirt_{tag}", build_grid_bmesh(g_bsk),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        for y_sc, ln, dtag in [(0.42, 0.56, "Front"), (-0.52, 0.42, "Rear")]:
            objs.append(make_box(f"Door_Scuff_Plate_{dtag}_{tag}", size=(0.048, ln, 0.004),
                                 location=(side * 0.752, y_sc, 0.253), bevel=0.001,
                                 mat_name="trim_black_matte", col=col, parent=parent))

        # Непрерывная силовая дуга A-стойки + верхний кант крыши E39 Touring (Y=+0.95..-2.042)
        n_arc = 38
        g_frame = []
        sec_offsets = [(-0.002, 0.000), (0.006, -0.017), (-0.022, -0.018), (-0.048, -0.020), (-0.048, -0.004)]
        for so_x, so_z in sec_offsets:
            row = []
            for k in range(n_arc):
                y = 0.950 - (0.950 - (-2.042)) * k / (n_arc - 1)
                xr, zr, _ = BS.eval_greenhouse_rail(y)
                px = side * (xr + so_x)
                pz = max(BS.eval_z_belt(y) - 0.002, zr + so_z)
                row.append(Vector((px, y, pz)))
            g_frame.append(row)
        objs.append(create_mesh_object(f"Body_CantRail_PillarA_{tag}",
                                       build_grid_bmesh(g_frame, closed_u=True),
                                       mat_name="paint_alpine_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # Стойка C (между задней дверью Y=-1.030 и 3-м боковым окном Y=-1.135!)
        g_cp = []
        for iz in range(10):
            tz = iz / 9.0
            y_fc = -1.035 * (1.0 - tz) + (-1.055) * tz
            y_rc = -1.135 * (1.0 - tz) + (-1.150) * tz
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
        objs.append(create_mesh_object(f"Body_Pillar_C_Touring_{tag}",
                                       build_grid_bmesh(g_cp, flange_depth=0.036, flange_dir=(-side, 0, 0)),
                                       mat_name="paint_alpine_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=48.0))
        g_cgl = []
        for iz in range(8):
            tz = iz / 7.0
            yc = -1.085 - 0.018 * tz
            _, zrt, _ = BS.eval_greenhouse_rail(yc)
            zz = (BS.eval_z_belt(yc) + 0.008) * (1.0 - tz) + (zrt - 0.022) * tz
            xx = BS.eval_greenhouse_side_x(yc, zz) + 0.001
            g_cgl.append([
                Vector((side * xx, yc + 0.044, zz)),
                Vector((side * xx, yc - 0.044, zz)),
                Vector((side * (xx - 0.006), yc - 0.044, zz)),
                Vector((side * (xx - 0.006), yc + 0.044, zz)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_GlossTrim_{tag}",
                                       build_grid_bmesh(g_cgl, closed_v=True),
                                       mat_name="gloss_black", col=col, parent=parent, smooth=False))

        # КУЛЬТОВАЯ D-СТОЙКА BMW E39 TOURING С ВЫРАЖЕННЫМ ИЗГИБОМ ХОФМАЙСТЕРА (HOFMEISTER KINK)!
        # Передняя граница D-стойки (задний край 3-го окна) идёт вниз-назад до tz=0.28, а ниже
        # плавно заворачивает ВПЕРЁД (к +Y) — фирменный BMW Hofmeister kink как на фото c03!
        def _hofmeister_y_front(tz):
            # tz=0 на поясной линии, tz=1 у крыши
            y_linear = -1.965 * (1.0 - tz) + (-1.735) * tz
            # Изгиб Хофмайстера в нижней трети окна (выдвигает D-стойку вперёд внизу!)
            kink = 0.088 * math.exp(-((tz / 0.24) ** 2.2))
            return y_linear + kink

        g_dp = []
        for iz in range(16):
            tz = iz / 15.0
            y_fd = _hofmeister_y_front(tz)
            y_rd = -2.235 * (1.0 - tz) + (-2.032) * tz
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
        objs.append(create_mesh_object(f"Body_Pillar_D_Hofmeister_{tag}",
                                       build_grid_bmesh(g_dp, flange_depth=0.044, flange_dir=(-side, 0, 0)),
                                       mat_name="paint_alpine_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=52.0))

        # Чёрный уплотнитель + тонкая хромированная окантовка BMW Chromeline вокруг 3-го окна с изгибом Хофмайстера!
        q_pts = []
        y_hk0 = _hofmeister_y_front(0.0)
        for k in range(8):
            t = k / 7.0
            yy = -1.140 * (1.0 - t) + y_hk0 * t
            zz = BS.eval_z_belt(yy) + 0.007
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.002), yy, zz)))
        for k in range(1, 11):
            t = k / 10.0
            yy = _hofmeister_y_front(t)
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = (BS.eval_z_belt(yy) + 0.007) * (1.0 - t) + (zrt - 0.022) * t
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.002), yy, zz)))
        for k in range(1, 8):
            t = k / 7.0
            yy = _hofmeister_y_front(1.0) * (1.0 - t) + (-1.150) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = zrt - 0.022
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.002), yy, zz)))
        for k in range(1, 6):
            t = k / 5.0
            yy = -1.150 * (1.0 - t) + (-1.140) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = (zrt - 0.022) * (1.0 - t) + (BS.eval_z_belt(yy) + 0.007) * t
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.002), yy, zz)))
        objs.append(make_tube_along_points(f"QuarterWindow_Opening_Seal_{tag}", q_pts,
                                           radius=0.007, segments=8, samples=len(q_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))
        # Тонкий хромированный кант Chromeline по наружному контуру изгиба Хофмайстера и поясной линии (фото c03!)
        chr_pts = [p + Vector((side * 0.004, 0.0, 0.0)) for p in q_pts[:25]]
        objs.append(make_tube_along_points(f"QuarterWindow_Chromeline_Hofmeister_{tag}", chr_pts,
                                           radius=0.0042, segments=8, samples=len(chr_pts), closed=False,
                                           mat_name="chrome", col=col, parent=parent))

        # Нижние силовые стойки дверных проёмов A, B, C + ответные скобы + уплотнители проёмов
        objs.append(make_box(f"Body_Pillar_A_Lower_Jamb_{tag}", size=(0.092, 0.095, 0.64),
                             location=(side * 0.785, S.Y_DOOR_F_FRONT + 0.015, 0.575), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Body_Pillar_B_Lower_{tag}", size=(0.090, 0.132, 0.66),
                             location=(side * 0.785, S.Y_B_PILLAR, 0.585), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        g_bp = []
        for iz in range(8):
            t = iz / 7.0
            z = 0.905 + t * (1.390 - 0.905)
            x_out = BS.eval_greenhouse_side_x(S.Y_B_PILLAR, z) - 0.012
            g_bp.append([
                Vector((side * x_out, S.Y_B_PILLAR + 0.048, z)),
                Vector((side * x_out, S.Y_B_PILLAR - 0.048, z)),
                Vector((side * (x_out - 0.062), S.Y_B_PILLAR - 0.044, z)),
                Vector((side * (x_out - 0.062), S.Y_B_PILLAR + 0.044, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_B_Upper_{tag}", build_grid_bmesh(g_bp, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent, smooth=False))

        g_cj = []
        for k in range(12):
            ang = math.radians(5 + 88 * k / 11.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = max(0.250, min(0.928, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
            x_o = BS.eval_body_side_x(y_j, z_j) - 0.014
            g_cj.append([
                Vector((side * x_o, y_j, z_j)),
                Vector((side * (x_o - 0.082), y_j, z_j)),
                Vector((side * (x_o - 0.082), y_j - 0.054, z_j)),
                Vector((side * x_o, y_j - 0.054, z_j)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_Lower_Jamb_{tag}",
                                       build_grid_bmesh(g_cj, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Уплотнители дверных проёмов (аккуратно утоплены — 0 оверлапов с дверями!)
        f_seal = [
            (side * 0.772,  0.90, 0.270), (side * 0.772,  0.90, 0.875),
            (side * 0.680,  0.56, 1.150), (side * 0.598,  0.22, 1.365),
            (side * 0.592, -0.05, 1.390), (side * 0.772, -0.05, 0.885),
            (side * 0.772, -0.05, 0.270), (side * 0.768,  0.42, 0.264),
        ]
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_seal,
                                           radius=0.0065, segments=8, samples=40, closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))
        r_seal = [
            (side * 0.772, -0.11, 0.270), (side * 0.772, -0.11, 0.888),
            (side * 0.592, -0.11, 1.390), (side * 0.588, -1.00, 1.385),
            (side * 0.772, -1.00, 0.900), (side * 0.772, -0.92, 0.490),
            (side * 0.768, -0.86, 0.270), (side * 0.768, -0.50, 0.264),
        ]
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Rear_{tag}", r_seal,
                                           radius=0.0065, segments=8, samples=40, closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        for (ys, zs, dtag) in [(S.Y_B_PILLAR + 0.052, 0.665, "Front"), (-0.945, 0.695, "Rear")]:
            objs.append(make_box(f"Door_Striker_Plate_{dtag}_{tag}", size=(0.008, 0.044, 0.066),
                                 location=(side * 0.822, ys, zs), bevel=0.002,
                                 mat_name="machined_steel", col=col, parent=parent))
            objs.append(make_box(f"Door_Striker_Loop_{dtag}_{tag}", size=(0.020, 0.010, 0.026),
                                 location=(side * 0.834, ys, zs), bevel=0.003,
                                 mat_name="chrome", col=col, parent=parent))

    # 4. Задний проём 5-й двери Touring (уплотнитель аккуратно утоплен на +0.042 — НЕ виден под закрытой дверью!)
    tg_seal = []
    for k in range(9):
        x = -0.545 + 1.090 * k / 8.0
        tg_seal.append(Vector((x, -2.044, BS.eval_roof_z(x, -2.044) - 0.020)))
    for k in range(1, 9):
        t = k / 8.0
        z = 1.380 * (1.0 - t) + 0.584 * t
        x = BS.eval_tailgate_width_x(z) - 0.018
        y = BS.eval_rear_face_y(x, z) + 0.042
        tg_seal.append(Vector((x, y, z)))
    for k in range(1, 9):
        x = 0.600 - 1.200 * k / 8.0
        tg_seal.append(Vector((x, BS.eval_rear_face_y(x, 0.584) + 0.044, 0.584)))
    for k in range(1, 8):
        t = k / 8.0
        z = 0.584 * (1.0 - t) + 1.380 * t
        x = -(BS.eval_tailgate_width_x(z) - 0.018)
        y = BS.eval_rear_face_y(x, z) + 0.042
        tg_seal.append(Vector((x, y, z)))
    objs.append(make_tube_along_points("Tailgate_Opening_Seal", tg_seal, radius=0.007, segments=8,
                                       samples=len(tg_seal), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    objs.append(make_box("Trunk_Rear_Valance_Panel", size=(1.12, 0.048, 0.270),
                         location=(0.0, -2.265, 0.432), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Trunk_Sill_Trim_Black", size=(1.04, 0.068, 0.018),
                         location=(0.0, -2.248, 0.568), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Trunk_Lock_Striker", size=(0.042, 0.018, 0.026),
                         location=(0.0, -2.275, 0.584), bevel=0.003,
                         mat_name="machined_steel", col=col, parent=parent))

    # 5. Прямоугольный лючок топливного бака BMW E39 на правом заднем крыле (фото c01!)
    y_fuel, z_fuel = -1.660, 0.775
    x_fuel = BS.eval_body_side_x(y_fuel, z_fuel, include_wheel_flare=False) + 0.002
    objs.append(make_box("Fuel_Filler_Flap_R", size=(0.008, 0.148, 0.125),
                         location=(x_fuel, y_fuel, z_fuel), bevel=0.008,
                         mat_name="paint_alpine_white", col=col, parent=parent))
    objs.append(make_box("Fuel_Filler_Pocket_R", size=(0.064, 0.132, 0.110),
                         location=(x_fuel - 0.036, y_fuel, z_fuel), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Cap_Diesel", radius=0.028, depth=0.056, segments=20,
                              axis="X", location=(x_fuel - 0.036, y_fuel, z_fuel), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=parent))

    return objs


# ============================================================================
# 6 ОТКРЫВАЕМЫХ ЭЛЕМЕНТОВ КУЗОВА BMW E39 TOURING (4 ДВЕРИ + КАПОТ + 5-Я ДВЕРЬ)
# ============================================================================

def _build_side_door_e39(side, is_front, col, root_parent):
    """
    Открываемая боковая дверь BMW E39 (FL, FR, RL, RR):
    - Строгий фикс BVH: Outer_Skin с фланцем 0.068 м, Door_Inner_MetalFrame на -side*0.068 с
      flange_depth=0.012, flange_dir=(-side, 0, 0) для 0 mm BVH-контакта с каркасом и дверной картой!
    - Исправленные нормали оконной рамки: единый обход (спереди вверх -> назад по крыше -> вниз по стойке),
      внутренняя нормаль всегда ny_in, nz_in = (-tz_t / ln, ty_t / ln)!
    - Чёрный тонкий молдинг E39, симметричные элегантные зеркала BMW E39, утопленные белые ручки,
      хромированная окантовка подоконной линии и деколь DriveSim.org на передних дверях!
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

    piv_emp = make_empty(f"{d_name}_Pivot", location=pv, col=col, parent=root_parent, size=0.028)
    objs = []

    # 1. Наружная филёнка двери с глубоким фланцем 68 мм + внутренний стальной каркас на -side * 0.068!
    ny, nz = 20, 14
    grid_o = []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row = []
        for iy in range(ny):
            ty = iy / (ny - 1)
            z_est = 0.255 + tz * (0.930 - 0.255)
            y_r_eff = y_r
            if not is_front:
                dz_a = z_est - S.TIRE_RADIUS
                r_cut = S.ARCH_RADIUS_R + 0.015
                if abs(dz_a) < r_cut:
                    y_r_eff = max(y_r, S.Y_REAR_AXLE + math.sqrt(max(0.0, r_cut ** 2 - dz_a ** 2)))
            y = y_f * (1.0 - ty) + y_r_eff * ty
            z = 0.255 * (1.0 - tz) + BS.eval_z_belt(y) * tz
            x = BS.eval_body_side_x(y, z, include_wheel_flare=True)
            row.append(Vector((side * x, y, z)) - pv)
        grid_o.append(row)
    if side < 0:
        grid_o = [list(reversed(r)) for r in grid_o]

    outer_obj = create_mesh_object(f"{d_name}_Outer_Skin",
                                   build_grid_bmesh(grid_o, flange_depth=0.068, flange_dir=(-side, 0, 0)),
                                   mat_name="paint_alpine_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=50.0)
    add_subsurf(outer_obj, 1, 1)
    objs.append(outer_obj)

    # Строго по правилу BVH: Door_Inner_MetalFrame на -side * 0.068 с flange_depth=0.012, flange_dir=(-side, 0, 0)!
    g_in = [[p + Vector((-side * 0.068, 0.0, 0.0)) for p in row[::2]] for row in grid_o[::2]]
    objs.append(create_mesh_object(f"{d_name}_Inner_MetalFrame",
                                   build_grid_bmesh(g_in, flange_depth=0.012, flange_dir=(-side, 0, 0)),
                                   mat_name="paint_white_inner", col=col, parent=piv_emp, smooth=True))

    # Труба бруса безопасности двери внутри полости (стыкуется вплотную с торцами и Inner_MetalFrame!)
    y_mid_f = y_f - 0.002
    y_mid_r = (y_r + 0.002) if is_front else -0.860
    x_beam = side * (BS.eval_body_side_x(0.5 * (y_mid_f + y_mid_r), 0.50) - 0.056)
    objs.append(make_tube_along_points(
        f"{d_name}_Side_Impact_Beam",
        [Vector((x_beam, y_mid_f, 0.52)) - pv, Vector((x_beam, y_mid_r, 0.48)) - pv],
        radius=0.018, segments=12, samples=8, mat_name="forged_steel", col=col, parent=piv_emp
    ))

    # 2. МОНОЛИТНАЯ П-ОБРАЗНАЯ ОКОННАЯ РАМКА ДВЕРИ (БЕЗ СТЕКЛА!) с исправленной единой нормалью (-tz_t/ln, ty_t/ln)!
    frame_pts = []
    if is_front:
        for k in range(12):
            t = k / 11.0
            y = (y_f - 0.004) * (1.0 - t) + 0.220 * t
            xr, zr, _ = BS.eval_greenhouse_rail(y)
            z = max(BS.eval_z_belt(y) + 0.002, zr - 0.010)
            frame_pts.append((y, z, BS.eval_greenhouse_side_x(y, z) - 0.003))
        for k in range(1, 9):
            t = k / 8.0
            y = 0.220 * (1.0 - t) + (y_r + 0.004) * t
            xr, zr, _ = BS.eval_greenhouse_rail(y)
            frame_pts.append((y, zr - 0.010, xr - 0.003))
        _, zr_e, _ = BS.eval_greenhouse_rail(y_r + 0.004)
        for k in range(1, 10):
            t = k / 9.0
            z = (zr_e - 0.010) * (1.0 - t) + (BS.eval_z_belt(y_r + 0.004) + 0.002) * t
            frame_pts.append((y_r + 0.004, z, BS.eval_greenhouse_side_x(y_r + 0.004, z) - 0.003))
    else:
        _, zr_s, _ = BS.eval_greenhouse_rail(y_f - 0.004)
        for k in range(10):
            t = k / 9.0
            z = (BS.eval_z_belt(y_f - 0.004) + 0.002) * (1.0 - t) + (zr_s - 0.010) * t
            frame_pts.append((y_f - 0.004, z, BS.eval_greenhouse_side_x(y_f - 0.004, z) - 0.003))
        for k in range(1, 12):
            t = k / 11.0
            y = (y_f - 0.004) * (1.0 - t) + (y_r + 0.004) * t
            xr, zr, _ = BS.eval_greenhouse_rail(y)
            frame_pts.append((y, zr - 0.010, xr - 0.003))
        _, zr_c, _ = BS.eval_greenhouse_rail(y_r + 0.004)
        for k in range(1, 10):
            t = k / 9.0
            y = (y_r + 0.004) - 0.012 * (1.0 - t)
            z = (zr_c - 0.010) * (1.0 - t) + (BS.eval_z_belt(y) + 0.002) * t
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
        ny_in, nz_in = (-tz_t / ln, ty_t / ln)
        w_f, th_f = 0.030, 0.024
        g_fr.append([
            Vector((side * (px + 0.001), py, pz)) - pv,
            Vector((side * (px - 0.002), py + ny_in * w_f, pz + nz_in * w_f)) - pv,
            Vector((side * (px - th_f),  py + ny_in * w_f, pz + nz_in * w_f)) - pv,
            Vector((side * (px - th_f),  py, pz)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_WindowFrame_Metal", build_grid_bmesh(g_fr, closed_v=True),
                                   mat_name="paint_alpine_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    # Глянцевая чёрная накладка на B-стойке двери (как у BMW E39)
    y_gl_c = (y_r + 0.022) if is_front else (y_f - 0.022)
    _, zr_gl, _ = BS.eval_greenhouse_rail(y_gl_c)
    g_gl = []
    for iz in range(8):
        tz = iz / 7.0
        zz = (BS.eval_z_belt(y_gl_c) + 0.008) * (1.0 - tz) + (zr_gl - 0.018) * tz
        xx = BS.eval_greenhouse_side_x(y_gl_c, zz) + 0.001
        g_gl.append([
            Vector((side * xx, y_gl_c + 0.020, zz)) - pv,
            Vector((side * xx, y_gl_c - 0.020, zz)) - pv,
            Vector((side * (xx - 0.006), y_gl_c - 0.020, zz)) - pv,
            Vector((side * (xx - 0.006), y_gl_c + 0.020, zz)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_PillarB_GlossTrim", build_grid_bmesh(g_gl, closed_v=True),
                                   mat_name="gloss_black", col=col, parent=piv_emp, smooth=False))

    # Нижний подоконный резиновый водосъёмник + тонкий хромированный молдинг Chromeline (фото c03!)
    y_sf, y_sr = y_f - 0.004, y_r + 0.003
    g_bsl = []
    for k in range(16):
        t = k / 15.0
        yy = y_sf * (1.0 - t) + y_sr * t
        zb, xb = BS.eval_z_belt(yy), BS.eval_x_belt(yy)
        g_bsl.append([
            Vector((side * (xb + 0.002), yy, zb - 0.002)) - pv,
            Vector((side * (xb + 0.002), yy, zb + 0.014)) - pv,
            Vector((side * (xb - 0.024), yy, zb + 0.014)) - pv,
            Vector((side * (xb - 0.024), yy, zb - 0.002)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Belt_RubberSeal", build_grid_bmesh(g_bsl, closed_v=True),
                                   mat_name="rubber_black", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))
    chr_belt = [
        Vector((side * (BS.eval_x_belt(y_sf * (1.0 - k / 11.0) + y_sr * (k / 11.0)) + 0.004),
                y_sf * (1.0 - k / 11.0) + y_sr * (k / 11.0),
                BS.eval_z_belt(y_sf * (1.0 - k / 11.0) + y_sr * (k / 11.0)) + 0.004)) - pv
        for k in range(12)
    ]
    objs.append(make_tube_along_points(f"{d_name}_Belt_ChromeTrim", chr_belt, radius=0.004, segments=6,
                                       samples=12, mat_name="chrome", col=col, parent=piv_emp))

    # Задняя перегородка форточки на задней двери E39 (см. фото c03!)
    if not is_front:
        y_div = -0.840
        _, zr_d, _ = BS.eval_greenhouse_rail(y_div)
        g_qb = []
        for iz in range(8):
            tz = iz / 7.0
            zz = (BS.eval_z_belt(y_div) + 0.008) * (1.0 - tz) + (zr_d - 0.018) * tz
            xg = BS.eval_greenhouse_side_x(y_div, zz) - 0.003
            g_qb.append([
                Vector((side * (xg + 0.001), y_div + 0.009, zz)) - pv,
                Vector((side * (xg + 0.001), y_div - 0.009, zz)) - pv,
                Vector((side * (xg - 0.015), y_div - 0.008, zz)) - pv,
                Vector((side * (xg - 0.015), y_div + 0.008, zz)) - pv,
            ])
        objs.append(create_mesh_object(f"{d_name}_QuarterGlass_Bar", build_grid_bmesh(g_qb, closed_v=True),
                                       mat_name="gloss_black", col=col, parent=piv_emp,
                                       smooth=True, edge_split_deg=42.0))

    # 3. Крупная конформная виниловая надпись 'DriveSim.org' на ОБЕИХ ПЕРЕДНИХ ДВЕРЯХ!
    if is_front:
        nu_d, nv_d = 18, 6
        u_fd = [k / (nu_d - 1) for k in range(nu_d)]
        v_fd = [k / (nv_d - 1) for k in range(nv_d)]
        g_dec = []
        for v in v_fd:
            zz = 0.525 + v * (0.710 - 0.525)
            row = []
            for u in u_fd:
                yy = (0.84 - u * 0.78) if side < 0 else (0.06 + u * 0.78)
                xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0025
                row.append(Vector((side * xx, yy, zz)) - pv)
            g_dec.append(row)
        objs.append(make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec, u_fd, v_fd,
                                         "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 4. Тонкий чёрный защитный боковой молдинг BMW E39 (фото 04, c02!)
    y_ms = y_f - 0.008
    y_me = (y_r + 0.008) if is_front else -0.875
    g_dm = []
    for z_m, prot in [(0.428, -0.003), (0.432, 0.013), (0.460, 0.013), (0.464, -0.003)]:
        row = []
        for iy in range(14):
            y = y_ms + (y_me - y_ms) * iy / 13.0
            xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
            row.append(Vector((side * xm, y, z_m)) - pv)
        g_dm.append(row)
    objs.append(create_mesh_object(f"{d_name}_RubStrip", build_grid_bmesh(g_dm),
                                   mat_name="trim_black_matte", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    # 5. Фирменная обтекаемая ручка двери BMW E39 (строго на уровне плечевой грани!)
    y_h = 0.065 if is_front else -0.790
    z_h = 0.778 if is_front else 0.792
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    # Чёрная подложка-углубление под ручку E39
    objs.append(make_box(f"{d_name}_Handle_BezelRecess", size=(0.010, 0.165, 0.044),
                         location=Vector((side * (x_h + 0.001), y_h, z_h)) - pv, bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    g_hdl = []
    h_py = [0.064, 0.048, 0.020, -0.018, -0.046, -0.060]
    h_px = [0.000, 0.016, 0.022, 0.022, 0.016, 0.000]
    sec_xz = [(-0.0045, -0.011), (0.0045, -0.011), (0.0045, 0.011), (-0.0045, 0.011)]
    for iy_h in range(len(h_py)):
        yy = y_h + h_py[iy_h]
        xx_c = BS.eval_body_side_x(yy, z_h, include_wheel_flare=False) + h_px[iy_h]
        g_hdl.append([Vector((side * (xx_c + sx), yy, z_h + sz)) - pv for (sx, sz) in sec_xz])
    hdl_o = create_mesh_object(f"{d_name}_Exterior_Handle", build_grid_bmesh(g_hdl, closed_v=True),
                               mat_name="paint_alpine_white", col=col, parent=piv_emp, smooth=True, edge_split_deg=None)
    add_subsurf(hdl_o, 1, 2)
    objs.append(hdl_o)
    if is_front and side < 0:
        objs.append(make_cylinder(f"{d_name}_Key_Cylinder", radius=0.005, depth=0.005, segments=16,
                                  axis="X", location=Vector((side * (x_h + 0.012), y_h - 0.068, z_h)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))

    # 6. Симметричные элегантные наружные зеркала BMW E39 (фото 03, 04, c03!)
    if is_front:
        y_mir, z_mir = 0.825, 0.928
        x_mb = BS.eval_greenhouse_side_x(y_mir, z_mir)
        objs.append(make_box(f"{d_name}_Mirror_Sail", size=(0.022, 0.112, 0.082),
                             location=Vector((side * (x_mb - 0.004), y_mir + 0.006, z_mir - 0.008)) - pv,
                             bevel=0.006, mat_name="gloss_black", col=col, parent=piv_emp))
        objs.append(make_box(f"{d_name}_Mirror_Arm", size=(0.056, 0.044, 0.024),
                             location=Vector((side * (x_mb + 0.026), y_mir - 0.012, z_mir - 0.006)) - pv,
                             bevel=0.006, mat_name="gloss_black", col=col, parent=piv_emp))
        mir_loc = Vector((side * (x_mb + 0.106), y_mir - 0.024, z_mir + 0.010)) - pv
        g_mir = []
        n_ring = 28
        rings = [
            ( 0.054, 0.008, 0.006), ( 0.044, 0.048, 0.034),
            ( 0.022, 0.075, 0.048), (-0.002, 0.084, 0.052),
            (-0.024, 0.084, 0.050), (-0.028, 0.080, 0.048),
            (-0.027, 0.074, 0.044), (-0.016, 0.070, 0.041),
            (-0.014, 0.005, 0.004),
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
                                   mat_name="paint_alpine_white", col=col, parent=piv_emp,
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
                    sx = math.copysign(abs(ca) ** 0.82, ca) * rx_p * sc
                    sz = math.copysign(abs(sa) ** 0.82, sa) * rz_p * sc
                    t_out = max(0.0, (sx * side + rx_p) / max(2.0 * rx_p, 0.01))
                    sz *= (1.0 - 0.14 * (t_out ** 1.5))
                    row.append(Vector((sx, yy, sz)))
                gp.append(row)
            return create_mesh_object(pname, build_grid_bmesh(gp, closed_v=True), mat_name=mat_nm,
                                      col=col, parent=piv_emp, smooth=True, edge_split_deg=40.0,
                                      location=mir_loc, rotation=(0.0, 0.0, side * 0.14))

        objs.append(_make_se_plate(f"{d_name}_Mirror_FrameInner", 0.064, 0.036, -0.0215, -0.0245, "trim_black_matte"))
        objs.append(_make_se_plate(f"{d_name}_Mirror_Glass",      0.061, 0.034, -0.0248, -0.0268, "mirror_chrome"))

    # 7. Кованые петли, гофра проводки, ограничитель и замок двери
    for hz in [0.405, 0.715]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.048, 0.042, 0.056),
                             location=Vector((side * 0.812, y_f - 0.004, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.006, depth=0.062,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.822, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.014, depth=0.074, segments=14,
                              axis="Y", location=Vector((side * 0.794, y_f + 0.015, 0.620)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Check_Strap", size=(0.036, 0.098, 0.022),
                         location=Vector((side * 0.805, y_f + 0.012, 0.545)) - pv, bevel=0.003,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    y_latch = (y_r + 0.012) if is_front else -0.945
    z_latch = 0.665 if is_front else 0.695
    x_latch = BS.eval_body_side_x(y_latch, z_latch, include_wheel_flare=False) - 0.034
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.026, 0.018, 0.082),
                         location=Vector((side * x_latch, y_latch, z_latch)) - pv, bevel=0.003,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_hood_e39(col, root_parent):
    """
    Длинный благородный капот BMW E39 (1.375 м длиной!):
    - Наружная Class-A поверхность с рёбрами жёсткости к ноздрям;
    - Объёмная 3D-эмблема BMW (сине-белый круглый пропеллер с хром-кольцом) спереди над ноздрями!
    - Крупная конформная виниловая надпись 'DriveSim.org' на капоте!
    - Внутренний силовой каркас, шумоизоляция, двойные газовые упоры и замок!
    """
    pv = Vector(S.PIVOT_HOOD)
    piv_emp = make_empty("Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=root_parent, size=0.03)
    objs = []

    nx, ny = 36, 24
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
                                  build_grid_bmesh(grid_h, flange_depth=0.020, flange_dir=(0, 0, -1)),
                                  mat_name="paint_alpine_white", col=col, parent=piv_emp,
                                  smooth=True, edge_split_deg=50.0)
    add_subsurf(hood_obj, 1, 1)
    objs.append(hood_obj)

    # 3D-ЭМБЛЕМА BMW НА ПЕРЕДНЕЙ ЧАСТИ КАПОТА НАД НОЗДРЯМИ (Ø82 мм, строго по касательной капота!)
    y_em = 2.255
    z_em = BS.eval_hood_z(0.0, y_em)
    dz_em = BS.eval_hood_z(0.0, y_em + 0.03) - BS.eval_hood_z(0.0, y_em - 0.03)
    tilt_em = math.atan2(-dz_em, 0.06)  # наклон вперёд (+Y) вокруг X!
    objs.append(make_bmw_roundel("Hood_BMW_Roundel_3D", radius=0.042, thickness=0.007,
                                 location=Vector((0.0, y_em, z_em + 0.0025)) - pv,
                                 rotation=(-tilt_em, 0.0, 0.0), col=col, parent=piv_emp))

    # Крупная конформная виниловая надпись 'DriveSim.org' на капоте сразу за эмблемой BMW!
    nu_hd, nv_hd = 18, 8
    u_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec = []
    for v in v_hd:
        yy = 2.155 - v * (2.155 - 1.895)
        row = []
        for u in u_hd:
            xx = 0.37 - u * 0.74
            zz = BS.eval_hood_z(xx, yy) + 0.0028
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec.append(row)
    objs.append(make_conformal_decal("Hood_Decal_DriveSim", g_dec, u_hd, v_hd,
                                     "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # Внутренний каркас жёсткости + шумоизоляция
    grid_hi = []
    for iy in range(14):
        ty = iy / 13.0
        y = (y_start + 0.03) + (2.25 - y_start) * ty
        x_lim = BS.eval_hood_seam_x(y) - 0.048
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
        y = 1.12 + (2.12 - 1.12) * iy / 7.0
        row = [Vector((-0.52 + 1.04 * ix / 9.0, y, BS.eval_hood_z(-0.52 + 1.04 * ix / 9.0, y) - 0.025)) - pv
               for ix in range(10)]
        g_ins.append(row)
    ins_o = create_mesh_object("Hood_Insulation_Pad", build_grid_bmesh(g_ins),
                               mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True)
    add_solidify(ins_o, thickness=0.008, offset=-1.0)
    objs.append(ins_o)

    # Два замка капота BMW (слева и справа), петли, 2 газовых упора и форсунки омывателя
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"Hood_Striker_Pin_{tag}", radius=0.006, depth=0.040, segments=12,
                                  axis="Z", location=Vector((side * 0.42, 2.21, 0.725)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.020, 0.145, 0.028),
                             location=Vector((side * 0.675, 1.045, 0.855)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.022, 0.030, 0.010),
                             location=Vector((side * 0.34, 1.035, BS.eval_hood_z(0.34, 1.035) + 0.002)) - pv,
                             bevel=0.003, mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Hood_GasStrut_Body_{tag}", radius=0.009, depth=0.25, segments=14,
                                  axis="Y", location=Vector((side * 0.665, 1.40, 0.815)) - pv,
                                  rotation=(-0.12, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Hood_GasStrut_Rod_{tag}", radius=0.0042, depth=0.21, segments=12,
                                  axis="Y", location=Vector((side * 0.665, 1.56, 0.815 - 0.16 * math.sin(0.12))) - pv,
                                  rotation=(-0.12, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_tailgate_e39_touring(col, root_parent):
    """
    5-Я ДВЕРЬ БАГАЖНИКА BMW E39 TOURING (2000 Facelift, драйвер open_trunk):
    - Верхнепетлевая дверь Touring с наклонной рамой открытого заднего окна (БЕЗ стекла!) и спойлером;
    - Внутренние секции L-образных задних фонарей Celis (красные световоды + белый фонарь ЗХ) прямо на 5-й двери!
    - Трапециевидная ниша немецкого номера 'M E3 900' с рамкой DriveSim.org и плафонами подсветки;
    - Объёмная 3D-эмблема BMW по центру двери багажника + 3D-шильдик '530d' справа!
    """
    pv = Vector(S.PIVOT_TRUNK)
    piv_emp = make_empty("Trunk_Pivot", location=S.PIVOT_TRUNK, col=col, parent=root_parent, size=0.03)
    objs = []

    # 1. Нижняя металлическая панель 5-й двери (Z=0.574..0.935) с трапециевидной нишей номера!
    nx, nz_l = 28, 12
    grid_low = []
    for iz in range(nz_l):
        tz = iz / (nz_l - 1)
        z = 0.574 + tz * (0.935 - 0.574)
        x_lim = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            y = BS.eval_rear_face_y(x, z)
            # Трапециевидная ниша номера BMW E39 (Z=0.625..0.778, между внутренними фонарями!)
            if 0.625 < z < 0.778:
                t_rec = (z - 0.625) / (0.778 - 0.625)
                x_rec = 0.295 + 0.042 * t_rec
                if abs(x) < x_rec:
                    ef = min(1.0, (x_rec - abs(x)) / 0.022)
                    vf = min(1.0, min(z - 0.625, 0.778 - z) / 0.018)
                    y += 0.026 * ef * vf
            row.append(Vector((x, y, z)) - pv)
        grid_low.append(row)
    tg_low = create_mesh_object("Trunk_Lower_OuterSkin",
                                build_grid_bmesh(grid_low, flange_depth=0.038, flange_dir=(0, 1, 0)),
                                mat_name="paint_alpine_white", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=None)
    add_subsurf(tg_low, 1, 2)
    objs.append(tg_low)

    # Внутренняя обшивка нижней части 5-й двери + ящик для штатного набора инструментов BMW E39!
    g_ti = [[p + Vector((0.0, 0.044, 0.0)) for p in row[2:-2:2]] for row in grid_low[1:-1:2]]
    objs.append(create_mesh_object("Trunk_Inner_TrimPanel", build_grid_bmesh(g_ti),
                                   mat_name="interior_grey_plastic", col=col, parent=piv_emp, smooth=True))
    objs.append(make_box("Trunk_ToolKit_Box", size=(0.44, 0.042, 0.145),
                         location=Vector((0.0, -2.265, 0.720)) - pv, bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_box("Trunk_Latch_Mechanism", size=(0.078, 0.040, 0.044),
                         location=Vector((0.0, -2.332, 0.598)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    # 2. ВНУТРЕННИЕ СЕКЦИИ L-ОБРАЗНЫХ ЗАДНИХ ФОНАРЕЙ CELIS НА 5-Й ДВЕРИ (фото c01/c03!)
    # Расположены слева и справа от трапециевидной ниши номера (|x| = 0.365 .. 0.608, Z = 0.606 .. 0.774)!
    for side, tag in [(-1, "L"), (1, "R")]:
        x_i0, x_i1 = 0.368, 0.606
        z_i0, z_i1 = 0.606, 0.774

        def itl_pt(u, v, y_off=0.0):
            # u=0 внутренний край (ближе к номеру), u=1 наружный край (к шву крыла)
            xm = x_i0 + (x_i1 - x_i0) * u
            zz = z_i0 + (z_i1 - z_i0) * v
            yy = BS.eval_rear_face_y(xm, zz) - y_off
            return Vector((side * xm, yy, zz)) - pv

        # Чёрный корпус-рамка внутренней секции фонаря (плотно врезан в 5-ю дверь)
        g_ibk = [[itl_pt(iu / 9.0, iv / 5.0, y_off=0.004) for iu in range(10)] for iv in range(6)]
        if side < 0:
            g_ibk = [list(reversed(r)) for r in g_ibk]
        objs.append(create_mesh_object(f"Trunk_InnerTailLamp_Base_{tag}",
                                       build_grid_bmesh(g_ibk, flange_depth=0.018, flange_dir=(0, 1, 0)),
                                       mat_name="trim_black_matte", col=col, parent=piv_emp, smooth=True))

        # Красная часть (наружная + нижняя L-зона, u in [0..1] с вырезом под белый фонарь ЗХ!)
        # Делаем 3 чистых прямоугольных сублока как на фото c03:
        # 1) Наружная красная секция (u=0.44..0.98, v=0.03..0.97)
        # 2) Верхняя красная полоска над ЗХ (u=0.03..0.44, v=0.72..0.97)
        # 3) Внутренняя БЕЛАЯ секция заднего хода (u=0.03..0.44, v=0.04..0.70)
        for sub_tag, u0, u1, v0, v1, m_lens, m_refl in [
            ("RedOuter", 0.44, 0.98, 0.03, 0.97, "taillight_red",   "taillight_reflector_red"),
            ("RedTop",   0.03, 0.44, 0.72, 0.97, "taillight_red",   "taillight_reflector_red"),
            ("WhiteRev", 0.03, 0.44, 0.04, 0.70, "taillight_clear", "mirror_chrome"),
        ]:
            gl = [[itl_pt(u0 + (u1 - u0) * iu / 6.0, v0 + (v1 - v0) * iv / 4.0, y_off=0.012)
                   for iu in range(7)] for iv in range(5)]
            gr = [[itl_pt(u0 + (u1 - u0) * (0.06 + 0.88 * iu / 5.0),
                          v0 + (v1 - v0) * (0.06 + 0.88 * iv / 3.0), y_off=0.007)
                   for iu in range(6)] for iv in range(4)]
            if side < 0:
                gl = [list(reversed(r)) for r in gl]
                gr = [list(reversed(r)) for r in gr]
            objs.append(create_mesh_object(f"Trunk_InnerTL_{sub_tag}_Lens_{tag}",
                                           build_grid_bmesh(gl, flange_depth=0.008, flange_dir=(0, 1, 0)),
                                           mat_name=m_lens, col=col, parent=piv_emp, smooth=True))
            ro = create_mesh_object(f"Trunk_InnerTL_{sub_tag}_Refl_{tag}",
                                    build_grid_bmesh(gr), mat_name=m_refl, col=col, parent=piv_emp, smooth=True)
            assign_planar_uv(ro.data, axis="Y")
            objs.append(ro)

        # 3 горизонтальных светящихся рубиновых световода Celis (визитная карточка E39 Facelift 2000!)
        for ic, vc in enumerate([0.24, 0.50, 0.76]):
            u_start = 0.45 if ic < 2 else 0.06
            c_pts = [itl_pt(u_start + (0.96 - u_start) * k / 7.0, vc, y_off=0.010) for k in range(8)]
            objs.append(make_tube_along_points(f"Trunk_InnerTL_CelisBar_{ic+1}_{tag}", c_pts,
                                               radius=0.0042, segments=8, samples=8,
                                               mat_name="celis_led_red", col=col, parent=piv_emp))

    # 3. Верхняя П-образная рама 5-й двери вокруг открытого проёма заднего окна (БЕЗ СТЕКЛА!)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_ts = []
        for iz in range(10):
            tz = iz / 9.0
            z = 0.930 + tz * (1.396 - 0.930)
            x_out = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
            x_in = x_out - 0.070
            y_o = BS.eval_rear_face_y(x_out, z)
            y_i = BS.eval_rear_face_y(x_in, z)
            g_ts.append([
                Vector((side * x_out, y_o, z)) - pv,
                Vector((side * x_in,  y_i, z)) - pv,
                Vector((side * x_in,  y_i + 0.036, z)) - pv,
                Vector((side * x_out, y_o + 0.038, z)) - pv,
            ])
        objs.append(create_mesh_object(f"Trunk_WindowFrame_Side_{tag}",
                                       build_grid_bmesh(g_ts, closed_v=True),
                                       mat_name="paint_alpine_white", col=col, parent=piv_emp,
                                       smooth=True, edge_split_deg=45.0))

    # Верхний козырёк-спойлер E39 Touring (Z=1.340..1.404) + 3-й красный стоп-сигнал!
    g_sp = []
    for iz, (z_sp, dy_sp) in enumerate([(1.338, 0.0), (1.388, -0.022), (1.406, 0.015), (1.396, 0.056), (1.340, 0.040)]):
        x_lim = BS.eval_tailgate_width_x(min(z_sp, 1.40)) - S.PANEL_GAP
        row = []
        for ix in range(16):
            u = -1.0 + 2.0 * ix / 15.0
            x = u * x_lim
            y = BS.eval_rear_face_y(x, min(z_sp, 1.40)) + dy_sp
            z_cur = z_sp + 0.014 * (1.0 - u * u) if iz in (1, 2) else z_sp
            row.append(Vector((x, y, z_cur)) - pv)
        g_sp.append(row)
    objs.append(create_mesh_object("Trunk_Upper_Spoiler", build_grid_bmesh(g_sp, closed_u=True),
                                   mat_name="paint_alpine_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=48.0))
    objs.append(make_box("Trunk_Third_BrakeLight", size=(0.34, 0.018, 0.020),
                         location=Vector((0.0, BS.eval_rear_face_y(0.0, 1.380) - 0.014, 1.376)) - pv,
                         bevel=0.004, mat_name="celis_led_red", col=col, parent=piv_emp))

    # Чёрный уплотнитель открытого заднего окна (БЕЗ стекла!)
    rw_pts = []
    for k in range(8):
        x = -0.49 + 0.98 * k / 7.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 0.938) + 0.004, 0.938)) - pv)
    for k in range(1, 7):
        t = k / 6.0
        z = 0.938 + t * (1.338 - 0.938)
        x = BS.eval_tailgate_width_x(z) - 0.076
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.004, z)) - pv)
    for k in range(1, 8):
        x = 0.47 - 0.94 * k / 7.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 1.338) + 0.004, 1.338)) - pv)
    for k in range(1, 6):
        t = k / 5.0
        z = 1.338 - t * (1.338 - 0.938)
        x = -(BS.eval_tailgate_width_x(z) - 0.076)
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.004, z)) - pv)
    objs.append(make_tube_along_points("Trunk_RearWindow_Seal", rw_pts, radius=0.006, segments=8,
                                       samples=len(rw_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=piv_emp))

    # Задний дворник BMW E39 Touring (ось смещена чуть вправо, как на фото c01/c02/c03!)
    y_rw_p = BS.eval_rear_face_y(0.18, 0.930)
    objs.append(make_cylinder("Trunk_Wiper_Spindle", radius=0.012, depth=0.024, segments=14,
                              axis="Y", location=Vector((0.18, y_rw_p - 0.008, 0.930)) - pv,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_tube_along_points(
        "Trunk_Wiper_Arm",
        [Vector((0.18, y_rw_p - 0.018, 0.930)) - pv, Vector((-0.24, BS.eval_rear_face_y(-0.24, 0.945) - 0.018, 0.945)) - pv],
        radius=0.006, segments=8, samples=8, mat_name="trim_black_matte", col=col, parent=piv_emp
    ))
    objs.append(make_tube_along_points(
        "Trunk_Wiper_Blade",
        [Vector((0.02, BS.eval_rear_face_y(0.02, 0.938) - 0.014, 0.938)) - pv,
         Vector((-0.34, BS.eval_rear_face_y(-0.34, 0.950) - 0.014, 0.950)) - pv],
        radius=0.0065, segments=6, samples=6, mat_name="rubber_black", col=col, parent=piv_emp
    ))

    # Два газовых упора 5-й двери
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"Trunk_GasStrut_Body_{tag}", radius=0.0085, depth=0.22, segments=12,
                                  axis="Z", location=Vector((side * 0.545, -2.14, 1.22)) - pv,
                                  rotation=(-0.42, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Trunk_GasStrut_Rod_{tag}", radius=0.004, depth=0.18, segments=10,
                                  axis="Z", location=Vector((side * 0.545, -2.21, 1.07)) - pv,
                                  rotation=(-0.42, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))

    # 4. Козырёк подсветки номера + 4-сторонняя рамка номера 'M E3 900' с полосой DriveSim.org!
    y_bar = BS.eval_rear_face_y(0.0, 0.774) + 0.002
    objs.append(make_box("Trunk_License_LightBar", size=(0.560, 0.032, 0.020),
                         location=Vector((0.0, y_bar, 0.774)) - pv, bevel=0.004,
                         mat_name="paint_alpine_white", col=col, parent=piv_emp))
    objs.append(make_box("Trunk_Release_Handle", size=(0.092, 0.020, 0.014),
                         location=Vector((0.0, y_bar + 0.004, 0.760)) - pv, bevel=0.003,
                         mat_name="rubber_black", col=col, parent=piv_emp))
    for x_lp, ltag in [(-0.145, "L"), (0.145, "R")]:
        objs.append(make_box(f"Trunk_PlateLight_Housing_{ltag}", size=(0.068, 0.020, 0.011),
                             location=Vector((x_lp, y_bar + 0.002, 0.762)) - pv, bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"Trunk_PlateLight_Lens_{ltag}", size=(0.056, 0.014, 0.005),
                             location=Vector((x_lp, y_bar + 0.002, 0.757)) - pv, bevel=0.001,
                             mat_name="glass_headlight", col=col, parent=piv_emp))

    z_pl_c = 0.695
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

    # 5. ОБЪЁМНАЯ 3D-ЭМБЛЕМА BMW ПО ЦЕНТРУ 5-Й ДВЕРИ (фото c01/c02/c03!)
    z_bmw = 0.855
    y_bmw = BS.eval_rear_face_y(0.0, z_bmw) - 0.004
    dy_bmw = BS.eval_rear_face_y(0.0, z_bmw + 0.04) - BS.eval_rear_face_y(0.0, z_bmw - 0.04)
    tilt_bmw = -math.atan2(dy_bmw, 0.08)
    # make_bmw_roundel смотрит вдоль +Z -> поворачиваем на +pi/2 вокруг X, чтобы смотрел назад (-Y)!
    objs.append(make_bmw_roundel("Trunk_BMW_Roundel_3D", radius=0.040, thickness=0.008,
                                 location=Vector((0.0, y_bmw, z_bmw)) - pv,
                                 rotation=(math.pi * 0.5 + tilt_bmw, 0.0, 0.0),
                                 col=col, parent=piv_emp))

    # 6. НАСТОЯЩИЙ 3D-ШИЛЬДИК '530d' СПРАВА НА 5-Й ДВЕРИ (хром, строго как на фото c01/c02!)
    x_w, z_w = 0.455, 0.835
    y_c = BS.eval_rear_face_y(x_w, z_w)
    dy_dx = (BS.eval_rear_face_y(x_w + 0.04, z_w) - BS.eval_rear_face_y(x_w - 0.04, z_w)) / 0.08
    dy_dz = (BS.eval_rear_face_y(x_w, z_w + 0.04) - BS.eval_rear_face_y(x_w, z_w - 0.04)) / 0.08
    fc = bpy.data.curves.new("Badge_530d_3D_Curve", "FONT")
    fc.body = "530d"
    fc.size = 0.038
    fc.extrude = 0.0030
    fc.bevel_depth = 0.0006
    fc.align_x = "CENTER"
    fc.align_y = "CENTER"
    fo = bpy.data.objects.new("Badge_530d_3D", fc)
    fo.location = Vector((x_w, y_c - 0.006, z_w)) - pv
    fo.rotation_euler = (math.pi / 2.0 + math.atan(dy_dz), 0.0, math.atan(dy_dx))
    fo.data.materials.append(get_material("chrome"))
    col.objects.link(fo)
    fo.parent = piv_emp
    objs.append(fo)

    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает кузов BMW E39 Touring и все 6 открываемых панелей, возвращает словарь пивотов."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=2.172,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.001, is_front=True,
                             col=col_body, parent=root_parent)
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=-0.905,
                             y_rear_limit=-2.235, is_front=False,
                             col=col_body, parent=root_parent)
        # Чёрный боковой молдинг на переднем крыле с белым повторителем Facelift 2000 (фото 04!)
        g_fm = []
        for z_m, prot in [(0.428, -0.003), (0.432, 0.013), (0.460, 0.013), (0.464, -0.003)]:
            row = []
            for iy in range(6):
                y = 0.960 + 0.215 * iy / 5.0
                xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
                row.append(Vector((side * xm, y, z_m)))
            g_fm.append(row)
        create_mesh_object(f"Fender_Front_RubStrip_{tag}", build_grid_bmesh(g_fm),
                           mat_name="trim_black_matte", col=col_body, parent=root_parent, smooth=True)
        y_rep, z_rep = 1.075, 0.446
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=False) + 0.015
        make_box(f"Side_Repeater_Clear_{tag}", size=(0.008, 0.068, 0.022),
                 location=(side * x_rep, y_rep, z_rep), bevel=0.005,
                 mat_name="taillight_clear", col=col_body, parent=root_parent)

    _build_front_bumper_facelift(col_body, parent=root_parent)
    _build_rear_bumper_touring(col_body, parent=root_parent)
    _build_roof_pillars_rails_hofmeister(col_body, parent=root_parent)

    pivots = {}
    pivots["Door_FL"], _ = _build_side_door_e39(-1, True,  col_clos, root_parent)
    pivots["Door_FR"], _ = _build_side_door_e39( 1, True,  col_clos, root_parent)
    pivots["Door_RL"], _ = _build_side_door_e39(-1, False, col_clos, root_parent)
    pivots["Door_RR"], _ = _build_side_door_e39( 1, False, col_clos, root_parent)
    pivots["Hood"], _    = _build_hood_e39(col_clos, root_parent)
    pivots["Trunk"], _   = _build_tailgate_e39_touring(col_clos, root_parent)
    return pivots
