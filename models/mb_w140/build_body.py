# -*- coding: utf-8 -*-
"""
Построение Class-A кузова флагманского седана Mercedes-Benz S-Class W140 (1996–1998 Facelift) · S 500
в цвете Polarweiß (149) со светло-серебристо-серой нижней «листвой» (Sacco-Bretter)
и всех 6 открываемых элементов (4 двери, капот с интегрированной решёткой и стоящей 3D-звездой, крышка багажника):
- Точные заводские пропорции: 5.113 x 1.886 x 1.486 м (база 3.040 м, передний свес 0.900 м, задний 1.173 м);
- Полностью БЕЗ СТЁКОЛ (чистые широкие оконные проёмы с хромированной окантовкой, салон виден напрямую);
- Внутренние металлические каркасы дверей Door_Inner_MetalFrame на -side*0.068 с flange_depth=0.012 и точными
  нормалями дверных рамок ny_in, nz_in = (-tz/ln, ty/ln) для 0 mm BVH;
- Знаменитая нижняя «листва» Sacco-Bretter по всему периметру бортов и массивных бамперов +
  тонкая хромированная полоса сверху + датчики Parktronic;
- Вертикальная хромированная решётка радиатора W140 (1994–1998 стиль) + стоящая на ножке 3D-звезда
  Mercedes на капоте (физически вплавлена в капот, 0 floating!);
- Массивная крышка багажника с 3D-звездой, выдвижной хром-ручкой, 3D-шильдиком S 500 слева,
  горизонтальной соединительной планкой между фонарями и штутгартским номером S W1 498;
- Крупный брендинг DriveSim.org на капоте, обеих передних дверях, заднем бампере и рамках номеров.
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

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


def build_mb_star_3d(name, radius, thickness, axis, location, rotation, col, parent, include_ring=True, ring_ratio=0.11):
    """
    Строит объёмную гранёную 3D трёхлучевую звезду Mercedes-Benz в кольце (100% монолитный mesh, 0 floating!):
    - Локально звезда строится в плоскости XY с толщиной вдоль Z (верхний луч в +Y, нижние в ±120°);
    - Затем поворачивается так, чтобы нормаль звезды смотрела вдоль axis ('X', 'Y' или 'Z').
    """
    bm = bmesh.new()
    r_out = radius
    r_in = radius * (1.0 - ring_ratio)
    r_arm_tip = radius * (1.0 - ring_ratio * 0.45) if include_ring else radius
    r_hub = radius * 0.175
    hz = thickness * 0.5
    hz_crest = thickness * 0.72

    # 1. Объёмное кольцо вокруг звезды (с фаской спереди и сзади)
    if include_ring:
        n_ring = 36
        ring_v = []
        for k in range(n_ring):
            a = 2.0 * math.pi * k / n_ring
            ca, sa = math.cos(a), math.sin(a)
            r_mid = 0.5 * (r_out + r_in)
            sec = [
                (r_out * ca, r_out * sa, -hz),
                (r_out * ca, r_out * sa,  hz * 0.65),
                (r_mid * ca, r_mid * sa,  hz_crest),
                (r_in  * ca, r_in  * sa,  hz * 0.65),
                (r_in  * ca, r_in  * sa, -hz),
            ]
            ring_v.append([bm.verts.new(p) for p in sec])
        for k in range(n_ring):
            k2 = (k + 1) % n_ring
            for j in range(5):
                j2 = (j + 1) % 5
                bm.faces.new((ring_v[k][j], ring_v[k2][j], ring_v[k2][j2], ring_v[k][j2]))

    # 2. Три гранёных «пирамидальных» луча Mercedes (с острой продольной гранью по центру!)
    v_cf = bm.verts.new((0.0, 0.0, hz_crest * 1.12))
    v_cb = bm.verts.new((0.0, 0.0, -hz))
    v_tips_f, v_tips_b = [], []
    v_val_f, v_val_b = [], []
    for k in range(3):
        a_tip = math.radians(90.0 + k * 120.0)
        a_val = math.radians(150.0 + k * 120.0)
        v_tips_f.append(bm.verts.new((r_arm_tip * math.cos(a_tip), r_arm_tip * math.sin(a_tip), hz * 0.20)))
        v_tips_b.append(bm.verts.new((r_arm_tip * math.cos(a_tip), r_arm_tip * math.sin(a_tip), -hz)))
        v_val_f.append(bm.verts.new((r_hub * math.cos(a_val), r_hub * math.sin(a_val), hz * 0.28)))
        v_val_b.append(bm.verts.new((r_hub * math.cos(a_val), r_hub * math.sin(a_val), -hz)))

    for k in range(3):
        kp = (k - 1) % 3
        # Лицевые грани луча (2 треугольника на луч — фирменная огранка звезды Mercedes!)
        bm.faces.new((v_cf, v_val_f[kp], v_tips_f[k]))
        bm.faces.new((v_cf, v_tips_f[k], v_val_f[k]))
        # Задние грани
        bm.faces.new((v_cb, v_tips_b[k], v_val_b[kp]))
        bm.faces.new((v_cb, v_val_b[k], v_tips_b[k]))
        # Боковые стенки луча
        bm.faces.new((v_val_f[kp], v_val_b[kp], v_tips_b[k], v_tips_f[k]))
        bm.faces.new((v_tips_f[k], v_tips_b[k], v_val_b[k], v_val_f[k]))

    # Ориентация плоскости звезды под нужную ось
    if axis == "Y":
        # Плоскость звезды XZ, нормаль вдоль ±Y (верхний луч в +Z!)
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm.verts)
    elif axis == "X":
        # Плоскость звезды YZ, нормаль вдоль ±X (верхний луч в +Z!)
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm.verts)
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Z"), verts=bm.verts)

    return create_mesh_object(name, bm, mat_name="chrome", col=col, parent=parent,
                              smooth=False, location=location, rotation=rotation)


def build_mb_hood_ornament_3d(name, location, col, parent):
    """
    ЛЕГЕНДАРНЫЙ СТОЯЩИЙ НА НОЖКЕ 3D-ПРИЦЕЛ MERCEDES-BENZ НА КАПОТЕ W140 (0 floating!):
    - Синяя эмалевая круглая розетка с серебряным венком, утопленная внутрь капота;
    - Хромированный конический постамент + прочная вертикальная ножка-стойка (входит внутрь розетки и кольца!);
    - Вертикально стоящее тонкое хромированное кольцо Ø74 мм + 3 гранёных луча Mercedes!
    """
    piv = make_empty(f"{name}_Pivot", location=location, col=col, parent=parent, size=0.015)
    objs = []
    # 1. Врезная розетка с синим венком (уходит на 12 мм ВНУТРЬ капота -> 0 floating с Hood_Outer_Skin!)
    base_ring = make_cylinder(f"{name}_ChromeBase", radius=0.023, depth=0.018, segments=28,
                              axis="Z", location=(0.0, 0.0, -0.004), bevel=0.002,
                              mat_name="chrome", col=col, parent=piv)
    objs.append(base_ring)
    wreath = make_cylinder(f"{name}_BlueWreath", radius=0.020, depth=0.005, segments=28,
                           axis="Z", location=(0.0, 0.0, 0.0045),
                           mat_name="mb_wreath_blue", col=col, parent=piv)
    assign_planar_uv(wreath.data, axis="Z")
    objs.append(wreath)
    # 2. Хромированная коническая шейка + прочная стойка вверх к нижней точке кольца (перекрывает кольцо на 6 мм!)
    objs.append(make_cylinder(f"{name}_PedestalCone", radius=0.012, r_top=0.007, depth=0.014,
                              segments=20, axis="Z", location=(0.0, 0.0, 0.010),
                              mat_name="chrome", col=col, parent=piv))
    objs.append(make_cylinder(f"{name}_StemPost", radius=0.0045, r_top=0.0036, depth=0.026,
                              segments=16, axis="Z", location=(0.0, 0.0, 0.026),
                              mat_name="chrome", col=col, parent=piv))
    # 3. Стоящая вертикальная 3D-звезда в кольце (центр на Z = +0.068, низ кольца на +0.032 -> перекрытие 7 мм со стойкой!)
    star = build_mb_star_3d(f"{name}_StarRing", radius=0.037, thickness=0.0055, axis="Y",
                            location=(0.0, 0.0, 0.068), rotation=(0.0, 0.0, 0.0),
                            col=col, parent=piv, include_ring=True, ring_ratio=0.105)
    objs.append(star)
    return piv, objs


def _build_sacco_cladding_strip(name, side, y_start, y_end, col, parent, pv=Vector((0, 0, 0)),
                                include_flare=True, n_y=14, is_rear_door=False):
    """
    Строит знаменитую нижнюю «листву» Mercedes-Benz W140 (Sacco-Bretter):
    - Гладкая объёмная панель светло-серебристо-серого металлика (Z = 0.258 .. 0.495) с продольной канавкой на Z=0.365;
    - Сплошная блестящая хромированная полоска по самому верху листвы (Z = 0.494 .. 0.506)!
    """
    objs = []
    z_prof = [
        (0.258, 0.002),
        (0.264, 0.0125),
        (0.354, 0.0125),
        (0.363, 0.0065),  # Фирменная продольная канавка Sacco-Bretter!
        (0.372, 0.0130),
        (0.486, 0.0130),
        (0.495, 0.003),
    ]
    g_sac = []
    for z_m, prot in z_prof:
        row = []
        for iy in range(n_y):
            ty = iy / (n_y - 1)
            if is_rear_door:
                dz_a = z_m - S.TIRE_RADIUS
                r_cut = S.ARCH_RADIUS_R + 0.015
                if abs(dz_a) < r_cut:
                    y_arch = S.Y_REAR_AXLE + math.sqrt(max(0.0, r_cut * r_cut - dz_a * dz_a))
                    y_end_eff = max(y_end, y_arch)
                else:
                    y_end_eff = y_end
            else:
                y_end_eff = y_end
            yy = y_start * (1.0 - ty) + y_end_eff * ty
            xx = BS.eval_body_side_x(yy, z_m, include_wheel_flare=include_flare) + prot
            row.append(Vector((side * xx, yy, z_m)) - pv)
        g_sac.append(row)
    objs.append(create_mesh_object(f"{name}_SaccoCladding", build_grid_bmesh(g_sac),
                                   mat_name="paint_sacco_grey", col=col, parent=parent,
                                   smooth=True, edge_split_deg=38.0))

    # Тонкая блестящая хромированная полоска по самому верху листвы Sacco-Bretter (фото 04 и 05!)
    z_chr = [(0.494, 0.003), (0.496, 0.015), (0.504, 0.015), (0.506, 0.003)]
    g_chr = []
    for z_m, prot in z_chr:
        row = []
        for iy in range(n_y):
            ty = iy / (n_y - 1)
            if is_rear_door:
                dz_a = z_m - S.TIRE_RADIUS
                r_cut = S.ARCH_RADIUS_R + 0.015
                if abs(dz_a) < r_cut:
                    y_arch = S.Y_REAR_AXLE + math.sqrt(max(0.0, r_cut * r_cut - dz_a * dz_a))
                    y_end_eff = max(y_end, y_arch)
                else:
                    y_end_eff = y_end
            else:
                y_end_eff = y_end
            yy = y_start * (1.0 - ty) + y_end_eff * ty
            xx = BS.eval_body_side_x(yy, z_m, include_wheel_flare=include_flare) + prot
            row.append(Vector((side * xx, yy, z_m)) - pv)
        g_chr.append(row)
    objs.append(create_mesh_object(f"{name}_SaccoChromeStrip", build_grid_bmesh(g_chr),
                                   mat_name="chrome", col=col, parent=parent,
                                   smooth=True, edge_split_deg=38.0))
    return objs


def _build_radial_fender(name, side, y_front_limit, y_rear_limit, is_front, col, parent=None):
    """
    Радиальная quad-топология переднего/заднего крыла Mercedes-Benz W140 вокруг колёсных арок:
    - Спереди: чистый вырез под белый угловой поворотник W140 и накладка листвы Sacco-Bretter позади арки;
    - Сзади: массивное заднее крыло, верхняя и нижняя вставки вокруг культовых трапециевидных фонарей W140!
    """
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    n_ang = 40
    n_rad = 8
    ang_start = math.radians(-14.0) if is_front else math.radians(15.0)
    ang_end = math.radians(165.0) if is_front else math.radians(194.0)
    z_bumper_seam = S.Z_BUMPER_SEAM + 0.002  # 0.566 м
    phi_seam_f = math.pi - math.asin((z_bumper_seam - z_ax) / r_arch)
    phi_seam_r = math.asin((z_bumper_seam - z_ax) / r_arch)
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_s = (BS.eval_z_belt(2.04) - z_ax) / _cz_s
        y_belt_seam_f = min(y_front_limit, y_ax + _s_s * _cy_s)
    else:
        _cy_s, _cz_s = -math.cos(phi_seam_r), math.sin(phi_seam_r)
        _s_s = (BS.eval_z_belt(-2.30) - z_ax) / _cz_s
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
                if t_seg <= 0.48:
                    u_b = t_seg / 0.48
                    y_edge = y_belt_seam_f + u_b * (y_front_limit - y_belt_seam_f)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.48) / 0.52
                    z_top_hl = BS.eval_z_belt(y_front_limit)
                    z_edge = z_top_hl * (1.0 - u_v) + (z_bumper_seam + 0.003) * u_v
                    tz_hl = max(0.0, min(1.0, (z_edge - 0.566) / max(0.05, z_top_hl - 0.566)))
                    y_edge = 2.115 + (y_front_limit - 2.115) * (tz_hl ** 1.12)
            elif in_rear_corner:
                t_seg = (phi_seam_r - phi) / max(1e-4, phi_seam_r - ang_start)
                y0 = y_seam_arch_r + t_seg * (-2.445 - y_seam_arch_r)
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

                if is_front and y_edge > 2.10:
                    tz_hl = max(0.0, min(1.0, (z_edge - 0.566) / max(0.05, BS.eval_z_belt(y_front_limit) - 0.566)))
                    y_hl_cut = 2.115 + (y_front_limit - 2.115) * (tz_hl ** 1.12)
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
    obj = create_mesh_object(name, bm, mat_name="paint_polar_white", col=col, parent=parent,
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
                                    mat_name="paint_polar_white", col=col, parent=parent,
                                    smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_obj, levels=1, render_levels=1)

        # Короткая секция нижней «листвы» Sacco-Bretter на переднем крыле позади арки (от Y=0.946 до арки Y=1.135!)
        _build_sacco_cladding_strip(name, side, y_start=0.946, y_end=1.132,
                                    col=col, parent=parent, include_flare=True, n_y=8)
    else:
        # Верхняя полка заднего крыла от массивной C-стойки (-1.780) до кормы (строго по контуру eval_rear_face_y!)
        y_s0 = -1.780
        n_sy = 16
        for iy in range(n_sy):
            ty = iy / (n_sy - 1)
            row_s = []
            for ix in range(5):
                u = ix / 4.0
                # Начинаем с y_p у C-стойки и идём до точной кромки крыла/багажника по каждому u (0 плавничков!)
                y_est = y_s0 * (1.0 - ty) + (-2.48) * ty
                x_out_e = BS.eval_x_belt(y_est)
                x_in_e = BS.eval_trunk_seam_x(y_est) + S.PANEL_GAP
                xx_e = x_out_e * (1.0 - u) + x_in_e * u
                y_end_u = max(-2.558, min(-2.455, BS.eval_rear_face_y(xx_e, 0.945) + 0.004))
                y_p = y_s0 * (1.0 - ty) + y_end_u * ty
                x_out = BS.eval_x_belt(y_p)
                z_out = BS.eval_z_belt(y_p)
                x_in = BS.eval_trunk_seam_x(y_p) + S.PANEL_GAP
                z_in = BS.eval_trunk_z(x_in, max(y_p, -2.566))
                xx = x_out * (1.0 - u) + x_in * u
                zz = z_out * (1.0 - u) + z_in * u + 0.002 * math.sin(u * math.pi)
                row_s.append(Vector((side * xx, y_p, zz)))
            p_last = row_s[-1]
            row_s.append(Vector((p_last.x, p_last.y, p_last.z - 0.026)))
            g_shelf.append(row_s)
        sh_obj = create_mesh_object(f"{name}_TopShelf", build_grid_bmesh(g_shelf),
                                    mat_name="paint_polar_white", col=col, parent=parent,
                                    smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_obj, levels=1, render_levels=1)

        # Задняя кузовная панель НАД широким трапециевидным фонарём W140 (Z = 0.854 .. плавный стык с TopShelf!)
        g_cap = []
        for iz in range(5):
            tv = iz / 4.0
            row_c = []
            for iu in range(10):
                u = iu / 9.0
                z_hi_in = BS.eval_trunk_z(0.655, -2.548)
                z_hi_out = BS.eval_z_belt(y_rear_limit)
                z_hi_u = z_hi_in * (1.0 - u) + z_hi_out * u
                z_c = 0.854 * (1.0 - tv) + z_hi_u * tv
                x_in = BS.eval_taillight_w140_in_x(min(z_c, 0.855)) + S.PANEL_GAP + 0.036 * tv
                x_side = BS.eval_body_side_x(y_rear_limit, min(z_c, z_hi_out), include_wheel_flare=False)
                x_cor = max(x_in + 0.04, x_side - 0.042)
                if u <= 0.68:
                    t = u / 0.68
                    ax = x_in * (1.0 - t) + x_cor * t
                    yy = BS.eval_rear_face_y(ax, z_c)
                else:
                    t = (u - 0.68) / 0.32
                    ang = t * math.pi * 0.5
                    y_c = BS.eval_rear_face_y(x_cor, z_c)
                    ax = x_cor + (x_side - x_cor) * math.sin(ang)
                    yy = y_c + (y_rear_limit - y_c) * (1.0 - math.cos(ang))
                row_c.append(Vector((side * ax, yy, z_c)))
            g_cap.append(row_c)
        if side < 0:
            g_cap = [list(reversed(r)) for r in g_cap]
        cap_o = create_mesh_object(f"{name}_AboveTaillightPanel", build_grid_bmesh(g_cap, flange_depth=0.018, flange_dir=(0, 1, 0)),
                                   mat_name="paint_polar_white", col=col, parent=parent,
                                   smooth=True, edge_split_deg=50.0)
        add_subsurf(cap_o, 1, 1)

    return obj


def _build_front_bumper_w140(col, parent=None):
    """
    Массивный рестайлинговый передний бампер Mercedes-Benz W140 (1996–1998 Facelift):
    - Полностью в светло-серебристо-сером цвете листвы Sacco-Bretter (paint_sacco_grey);
    - Сплошная блестящая хромированная полоса по верхней кромке бампера (под фарами и сбоку!);
    - Широкая нижняя прорезь воздухозаборника с двумя горизонтальными хромированными планками (фото 04!);
    - 6 датчиков Parktronic (1996–1998 рестайлинг!);
    - Белые окрашенные подфарные планки (Z = 0.564 .. 0.586) под дворники-омыватели фар!
    """
    objs = []
    n_s = 68

    def bumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.60:
            u = a / 0.60
            x = sgn * (0.840 * math.sin(u * math.pi * 0.5))
            y = BS.eval_front_face_y(x, z)
        else:
            u = (a - 0.60) / 0.40
            y_corner = BS.eval_front_face_y(0.840, z)
            dz_f = z - S.TIRE_RADIUS
            y_arch_end = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.840 + 0.050 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Основная скорлупа массивного переднего бампера W140 (Z = 0.245 .. 0.564, paint_sacco_grey!)
    z_levels = [0.245, 0.300, 0.365, 0.435, 0.495, 0.542, 0.564]
    grid_b = []
    for z in z_levels:
        row = [bumper_pt(-1.0 + 2.0 * i / (n_s - 1), z) for i in range(n_s)]
        grid_b.append(row)
    # Глубокая верхняя горизонтальная полка бампера под фарами и решёткой (фирменная «полка» W140!)
    shelf = []
    for i, p in enumerate(grid_b[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.072 * max(0.0, 1.0 - (abs(s) / 0.78) ** 2) + 0.016
        shelf.append(Vector((p.x * (1.0 - 0.02 * (1.0 - abs(s))), p.y - fl, 0.564)))
    grid_b.append(shelf)
    fb_obj = create_mesh_object("Front_Bumper_SaccoGrey", build_grid_bmesh(grid_b),
                                mat_name="paint_sacco_grey", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(fb_obj, levels=1, render_levels=1)
    objs.append(fb_obj)

    # 2. Нижняя тёмная аэродинамическая юбка-спойлер бампера (Z = 0.186 .. 0.248)
    z_val = [0.186, 0.212, 0.232, 0.248]
    grid_v = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = bumper_pt(s, z)
            if iz == 0:
                p.y -= 0.038 * max(0.0, 1.0 - abs(s))
                p.x *= 0.97
            row.append(p)
        grid_v.append(row)
    objs.append(create_mesh_object("Front_Bumper_Lower_Valance", build_grid_bmesh(grid_v),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 3. Характерная широкая продольная выштамповка-молдинг переднего бампера + ХРОМИРОВАННАЯ ПОЛОСА сверху (фото 04!)
    s_all = [-0.97 + 1.94 * k / 56.0 for k in range(57)]
    g_fchr = []
    for z_off, prot in [(0.542, -0.020), (0.545, 0.013), (0.556, 0.013), (0.559, -0.020)]:
        row = []
        for s in s_all:
            p = bumper_pt(s, z_off)
            n_out = Vector((p.x, max(0.0, p.y - 1.65), 0.0)).normalized()
            row.append(p + n_out * prot)
        g_fchr.append(row)
    objs.append(create_mesh_object("Front_Bumper_Chrome_Bar", build_grid_bmesh(g_fchr),
                                   mat_name="chrome", col=col, parent=parent,
                                   smooth=True, edge_split_deg=38.0))

    # Рельефная центральная ударная полоса бампера (Sacco-профиль с датчиками Parktronic!)
    g_fpad = []
    for z_off, prot in [(0.425, 0.002), (0.432, 0.012), (0.492, 0.012), (0.498, 0.002)]:
        row = []
        for s in s_all:
            p = bumper_pt(s, z_off)
            n_out = Vector((p.x, max(0.0, p.y - 1.65), 0.0)).normalized()
            row.append(p + n_out * prot)
        g_fpad.append(row)
    objs.append(create_mesh_object("Front_Bumper_ImpactStrip", build_grid_bmesh(g_fpad),
                                   mat_name="paint_sacco_grey", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    # 6 круглых датчиков Parktronic (1996–1998 Facelift!) на ударной полосе переднего бампера
    for idx, x_pts in enumerate([-0.74, -0.46, -0.22, 0.22, 0.46, 0.74]):
        y_pts = BS.eval_front_face_y(x_pts, 0.462) + 0.013
        rot_z = -math.copysign(0.32 if abs(x_pts) > 0.6 else (0.14 if abs(x_pts) > 0.35 else 0.04), x_pts)
        objs.append(make_cylinder(f"Front_Parktronic_Sensor_{idx+1}", radius=0.011, depth=0.006,
                                  segments=16, axis="Y", location=(x_pts, y_pts, 0.462),
                                  rotation=(0.0, 0.0, rot_z), mat_name="gloss_black", col=col, parent=parent))

    # 4. Широкая нижняя прорезь воздухозаборника W140 с тёмной нишей и ДВУМЯ длинными ХРОМ-ПЛАНКАМИ (фото 04!)
    g_gr = []
    for z_g in [0.276, 0.362]:
        row = []
        for ix in range(24):
            x = -0.68 + 1.36 * ix / 23.0
            row.append(Vector((x, BS.eval_front_face_y(x, z_g) + 0.004, z_g)))
        g_gr.append(row)
    objs.append(create_mesh_object("Front_Bumper_LowerIntake_Backing", build_grid_bmesh(g_gr),
                                   mat_name="grille_dark_mesh", col=col, parent=parent, smooth=True))
    for k_sl, z_sl in enumerate([0.300, 0.336]):
        pts_sl = [Vector((-0.66 + 1.32 * ix / 23.0, BS.eval_front_face_y(-0.66 + 1.32 * ix / 23.0, z_sl) + 0.012, z_sl))
                  for ix in range(24)]
        objs.append(make_tube_along_points(f"Front_Bumper_LowerChromeBar_{k_sl+1}", pts_sl,
                                           radius=0.0052, segments=8, samples=24,
                                           mat_name="chrome", col=col, parent=parent))
    # Вертикальные перемычки нижнего воздухозаборника
    for x_vb in [-0.46, -0.22, 0.22, 0.46]:
        y_vb = BS.eval_front_face_y(x_vb, 0.318) + 0.006
        objs.append(make_box(f"Front_Bumper_IntakeRib_{int(x_vb*100)}", size=(0.012, 0.018, 0.088),
                             location=(x_vb, y_vb, 0.318), mat_name="trim_black_matte", col=col, parent=parent))

    # 5. Окрашенные белые подфарные планки Polarweiß (Z = 0.562 .. 0.588) — из них выходят дворники фар!
    for side, tag in [(-1, "L"), (1, "R")]:
        g_uf = []
        for iz in range(4):
            tz = iz / 3.0
            row = []
            for ix in range(14):
                tx = ix / 13.0
                ax = 0.372 * (1.0 - tx) + 0.785 * tx
                z_v = 0.562 * (1.0 - tz) + (BS.eval_headlight_bot_z(ax) + 0.002) * tz
                y_v = BS.eval_front_face_y(ax, z_v) + 0.008
                row.append(Vector((side * ax, y_v, z_v)))
            g_uf.append(row)
        if side < 0:
            g_uf = [list(reversed(r)) for r in g_uf]
        objs.append(create_mesh_object(f"Front_UnderHeadlight_Strip_{tag}",
                                       build_grid_bmesh(g_uf, flange_depth=0.022, flange_dir=(0, -1, 0)),
                                       mat_name="paint_polar_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

    return objs


def _build_rear_bumper_w140(col, parent=None):
    """
    Массивный монументальный задний бампер Mercedes-Benz W140 (1996–1998 Facelift):
    - Полностью в светло-серебристо-сером цвете листвы Sacco-Bretter (paint_sacco_grey);
    - Сплошная блестящая хромированная полоса по верхней кромке бампера (от задней арки до арки!);
    - Продольная ударная полоса с 4 датчиками Parktronic (1996–1998);
    - Крупная конформная надпись DriveSim.org по центру!
    - Глушитель и ниша запаски строго ВНУТРИ контура бампера (0 клиппинга!).
    """
    objs = []
    n_s = 68

    def rbumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.60:
            u = a / 0.60
            x = sgn * (0.840 * math.sin(u * math.pi * 0.5))
            y = BS.eval_rear_face_y(x, z)
        else:
            u = (a - 0.60) / 0.40
            y_corner = BS.eval_rear_face_y(0.840, z)
            dz_r = z - S.TIRE_RADIUS
            y_arch_end = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.840 + 0.050 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Основная скорлупа массивного заднего бампера W140 (Z = 0.262 .. 0.564, paint_sacco_grey!)
    z_levels = [0.262, 0.320, 0.390, 0.455, 0.515, 0.548, 0.564]
    grid_rb = []
    for z in z_levels:
        row = [rbumper_pt(-1.0 + 2.0 * i / (n_s - 1), z) for i in range(n_s)]
        grid_rb.append(row)
    # Глубокая верхняя горизонтальная полка заднего бампера под крышкой багажника (фирменная черта W140!)
    shelf = []
    for i, p in enumerate(grid_rb[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.072 * max(0.0, 1.0 - (abs(s) / 0.80) ** 2) + 0.016
        shelf.append(Vector((p.x * (1.0 - 0.02 * (1.0 - abs(s))), p.y + fl, 0.564)))
    grid_rb.append(shelf)
    rb_obj = create_mesh_object("Rear_Bumper_SaccoGrey", build_grid_bmesh(grid_rb),
                                mat_name="paint_sacco_grey", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(rb_obj, levels=1, render_levels=1)
    objs.append(rb_obj)

    # 2. Нижняя тёмная юбка-подзор заднего бампера (Z = 0.214 .. 0.264)
    z_val = [0.214, 0.232, 0.250, 0.264]
    grid_rv = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, z)
            if iz == 0:
                p.y += 0.045 * max(0.0, 1.0 - abs(s))
                p.x *= 0.97
            row.append(p)
        grid_rv.append(row)
    objs.append(create_mesh_object("Rear_Bumper_Lower_Valance", build_grid_bmesh(grid_rv),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 3. Сплошная хромированная полоса по верху заднего бампера + ударная полоса с 4 датчиками Parktronic!
    s_all = [-0.97 + 1.94 * k / 56.0 for k in range(57)]
    g_rchr = []
    for z_off, prot in [(0.544, -0.018), (0.548, 0.014), (0.559, 0.014), (0.562, -0.018)]:
        row = []
        for s in s_all:
            p = rbumper_pt(s, z_off)
            n_out = Vector((p.x, min(0.0, p.y + 1.85), 0.0)).normalized()
            row.append(p + n_out * prot)
        g_rchr.append(row)
    objs.append(create_mesh_object("Rear_Bumper_Chrome_Bar", build_grid_bmesh(g_rchr),
                                   mat_name="chrome", col=col, parent=parent,
                                   smooth=True, edge_split_deg=38.0))

    # Продольная канавка-ребро заднего бампера (продолжает рельеф Sacco-Bretter, фото 05!)
    g_rpad = []
    for z_off, prot in [(0.456, 0.002), (0.464, 0.010), (0.506, 0.010), (0.512, 0.002)]:
        row = []
        for s in s_all:
            p = rbumper_pt(s, z_off)
            n_out = Vector((p.x, min(0.0, p.y + 1.85), 0.0)).normalized()
            row.append(p + n_out * prot)
        g_rpad.append(row)
    objs.append(create_mesh_object("Rear_Bumper_ImpactStrip", build_grid_bmesh(g_rpad),
                                   mat_name="paint_sacco_grey", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    for idx, x_pts in enumerate([-0.62, -0.24, 0.24, 0.62]):
        y_pts = BS.eval_rear_face_y(x_pts, 0.484) - 0.0115
        objs.append(make_cylinder(f"Rear_Parktronic_Sensor_{idx+1}", radius=0.011, depth=0.005,
                                  segments=16, axis="Y", location=(x_pts, y_pts, 0.484),
                                  mat_name="gloss_black", col=col, parent=parent))

    # 4. Крупная конформная надпись "DriveSim.org" по центру заднего бампера (ниже ударной полосы!)
    nu_d, nv_d = 18, 6
    u_vals_rb = [k / (nu_d - 1) for k in range(nu_d)]
    v_vals_rb = [k / (nv_d - 1) for k in range(nv_d)]
    g_dec_rb = []
    for v in v_vals_rb:
        zz = 0.300 + v * (0.440 - 0.300)
        row = []
        for u in u_vals_rb:
            xx = -0.48 + u * 0.96
            yy = BS.eval_rear_face_y(xx, zz) - 0.005
            row.append(Vector((xx, yy, zz)))
        g_dec_rb.append(row)
    objs.append(_make_conformal_decal("Rear_Bumper_Decal_DriveSim", g_dec_rb, u_vals_rb, v_vals_rb,
                                      "decal_drivesim", col=col, parent=parent, flip_normal=False))

    return objs


def _build_roof_pillars_sills_jambs(col, parent=None):
    """
    Крыша W140 с открытым люком, пороги в цвете листвы Sacco-Bretter, стойки A/B и
    МОНУМЕНТАЛЬНАЯ ШИРОКАЯ C-СТОЙКА W140, дверные проёмы, водосток багажника и квадратный лючок бензобака!
    """
    objs = []

    # 1. Крыша (4 патча вокруг открытого выреза люка X in [-0.38, 0.38], Y in [-0.36, +0.04])
    def make_roof_patch(name, x0, x1, y0, y1, nx=14, ny=10):
        grid = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr_lim, _, _ = BS.eval_greenhouse_rail(y)
            xr_roof = xr_lim - 0.052
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_roof, x0) if abs(x0) > 0.54 else x0
                xb = math.copysign(xr_roof, x1) if abs(x1) > 0.54 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y))))
            grid.append(row)
        return create_mesh_object(name, build_grid_bmesh(grid, flange_depth=0.012, flange_dir=(0, 0, -1)),
                                  mat_name="paint_polar_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)

    objs.append(make_roof_patch("Roof_Front_Header", -0.68,  0.68,  0.042,  0.215, nx=20, ny=6))
    objs.append(make_roof_patch("Roof_Rear_Panel",   -0.68,  0.68, -0.985, -0.362, nx=20, ny=14))
    objs.append(make_roof_patch("Roof_Side_Strip_L", -0.68, -0.382, -0.360, 0.040, nx=6, ny=12))
    objs.append(make_roof_patch("Roof_Side_Strip_R",  0.382, 0.68, -0.360, 0.040, nx=6, ny=12))

    # Резиновый уплотнитель открытого проёма люка
    sun_pts = []
    for k in range(7):
        x = -0.374 + 0.748 * k / 6.0
        sun_pts.append(Vector((x, 0.034, BS.eval_roof_z(x, 0.034) - 0.005)))
    for k in range(1, 7):
        y = 0.034 + (-0.354 - 0.034) * k / 6.0
        sun_pts.append(Vector((0.374, y, BS.eval_roof_z(0.374, y) - 0.005)))
    for k in range(1, 7):
        x = 0.374 - 0.748 * k / 6.0
        sun_pts.append(Vector((x, -0.354, BS.eval_roof_z(x, -0.354) - 0.005)))
    for k in range(1, 6):
        y = -0.354 + (0.034 - (-0.354)) * k / 6.0
        sun_pts.append(Vector((-0.374, y, BS.eval_roof_z(-0.374, y) - 0.005)))
    objs.append(make_tube_along_points("Sunroof_Opening_Seal", sun_pts, radius=0.0055, segments=8,
                                       samples=len(sun_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Пороги в цвете листвы Sacco-Bretter, стойки A/B, монументальная C-стойка и дверные проёмы!
    for side, tag in [(-1, "L"), (1, "R")]:
        g_sill = []
        for z, x_in in [
            (0.200, 0.002), (0.228, 0.000), (0.258, 0.000),
            (0.259, 0.058), (0.244, 0.122), (0.234, 0.155)
        ]:
            row = []
            for iy in range(26):
                y = -1.125 + (1.125 + 1.125) * iy / 25.0
                x = BS.eval_body_side_x(y, min(z, 0.258), include_wheel_flare=False) - x_in
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        objs.append(create_mesh_object(f"Body_Sill_{tag}", build_grid_bmesh(g_sill),
                                       mat_name="paint_sacco_grey", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        g_bsk = []
        for z, dx in [(0.168, 0.060), (0.175, 0.008), (0.200, 0.001)]:
            row = []
            for iy in range(22):
                y = -1.122 + (1.122 + 1.122) * iy / 21.0
                x = BS.eval_body_side_x(y, max(z, 0.172), include_wheel_flare=False) - dx
                row.append(Vector((side * x, y, z)))
            g_bsk.append(row)
        objs.append(create_mesh_object(f"Sill_Black_Skirt_{tag}", build_grid_bmesh(g_bsk),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Хромированные накладки порогов Mercedes-Benz (строго заподлицо на верхней полке Body_Sill!)
        for y_sc, ln, dtag in [(0.40, 0.62, "Front"), (-0.66, 0.52, "Rear")]:
            objs.append(make_box(f"Door_Scuff_Plate_{dtag}_{tag}", size=(0.052, ln, 0.005),
                                 location=(side * 0.832, y_sc, 0.256), bevel=0.001,
                                 mat_name="chrome", col=col, parent=parent))

        # 3. Силовая стойка A + верхняя дуга крыши CantRail (от Y=0.945 назад до Y=-0.985)
        n_arc = 32
        g_frame = []
        sec_offsets = [(-0.002, 0.000), (0.006, -0.017), (-0.022, -0.018), (-0.050, -0.020), (-0.050, -0.004)]
        for so_x, so_z in sec_offsets:
            row = []
            for k in range(n_arc):
                y = 0.945 - (0.945 - (-0.985)) * k / (n_arc - 1)
                xr, zr, _ = BS.eval_greenhouse_rail(y)
                px = side * (xr + so_x)
                pz = max(BS.eval_z_belt(y) - 0.002, zr + so_z)
                row.append(Vector((px, y, pz)))
            g_frame.append(row)
        objs.append(create_mesh_object(f"Body_CantRail_PillarA_{tag}",
                                       build_grid_bmesh(g_frame, closed_u=True),
                                       mat_name="paint_polar_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # 4. МОНУМЕНТАЛЬНАЯ ШИРОКАЯ C-СТОЙКА MERCEDES-BENZ W140 (фото 04 и 05!)
        g_cp = []
        _, zr_fc_top, _ = BS.eval_greenhouse_rail(-1.035)
        for iz in range(16):
            tz = iz / 15.0
            y_fc = BS.eval_c_pillar_front_y(tz)
            y_rc = -1.782 * (1.0 - tz) + (-0.992) * tz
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
                                       build_grid_bmesh(g_cp, flange_depth=0.044, flange_dir=(-side, 0, 0)),
                                       mat_name="paint_polar_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=55.0))

        # Нижняя стойка A + полная стойка B + задняя арка C-jamb
        objs.append(make_box(f"Body_Pillar_A_Lower_Jamb_{tag}", size=(0.100, 0.102, 0.67),
                             location=(side * 0.836, 0.955, 0.595), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Body_Pillar_B_Lower_{tag}", size=(0.098, 0.140, 0.70),
                             location=(side * 0.836, S.Y_B_PILLAR, 0.600), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        g_bp = []
        for iz in range(8):
            t = iz / 7.0
            z = 0.935 + t * (1.415 - 0.935)
            x_out = BS.eval_greenhouse_side_x(S.Y_B_PILLAR, z) - 0.008
            g_bp.append([
                Vector((side * x_out, S.Y_B_PILLAR + 0.054, z)),
                Vector((side * x_out, S.Y_B_PILLAR - 0.054, z)),
                Vector((side * (x_out - 0.068), S.Y_B_PILLAR - 0.050, z)),
                Vector((side * (x_out - 0.068), S.Y_B_PILLAR + 0.050, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_B_Upper_{tag}", build_grid_bmesh(g_bp, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent, smooth=False))

        g_cj = []
        for k in range(11):
            ang = math.radians(5 + 62.0 * k / 10.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = max(0.258, min(0.960, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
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
            z_j = 0.720 * (1.0 - t_v) + BS.eval_z_belt(y_j) * t_v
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

        # Резиновые уплотнители переднего и заднего дверных проёмов
        f_seal_pts = []
        for k in range(9):
            y_p = (S.Y_B_PILLAR + 0.068) + (0.912 - (S.Y_B_PILLAR + 0.068)) * k / 8.0
            x_p = BS.eval_body_side_x(y_p, 0.258, include_wheel_flare=False) - 0.056
            f_seal_pts.append(Vector((side * x_p, y_p, 0.263)))
        z_a_base = BS.eval_z_belt(0.912)
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.263 * (1.0 - t) + z_a_base * t
            x_p = BS.eval_body_side_x(0.912, z_p, include_wheel_flare=False) - 0.052
            f_seal_pts.append(Vector((side * x_p, 0.912, z_p)))
        y_b_front = S.Y_B_PILLAR + 0.054
        for k in range(1, 17):
            t = k / 16.0
            y_p = 0.912 * (1.0 - t) + y_b_front * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            f_seal_pts.append(Vector((side * (xr - 0.036), y_p, max(BS.eval_z_belt(y_p), zr - 0.021))))
        _, zr_bf, _ = BS.eval_greenhouse_rail(y_b_front)
        for k in range(1, 8):
            t = k / 7.0
            z_p = (zr_bf - 0.021) * (1.0 - t) + 0.935 * t
            x_p = BS.eval_greenhouse_side_x(y_b_front, z_p) - 0.038
            f_seal_pts.append(Vector((side * x_p, y_b_front, z_p)))
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.935 * (1.0 - t) + 0.263 * t
            x_p = BS.eval_body_side_x(S.Y_B_PILLAR + 0.068, z_p, include_wheel_flare=False) - 0.056
            f_seal_pts.append(Vector((side * x_p, S.Y_B_PILLAR + 0.068, z_p)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_seal_pts,
                                           radius=0.0065, segments=8, samples=len(f_seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        r_seal_pts = []
        y_b_rear = S.Y_B_PILLAR - 0.054
        for k in range(7):
            t = k / 6.0
            z_p = 0.263 * (1.0 - t) + 0.935 * t
            x_p = BS.eval_body_side_x(S.Y_B_PILLAR - 0.068, z_p, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_p, S.Y_B_PILLAR - 0.068, z_p)))
        _, zr_br, _ = BS.eval_greenhouse_rail(y_b_rear)
        for k in range(1, 8):
            t = k / 7.0
            z_p = 0.935 * (1.0 - t) + (zr_br - 0.021) * t
            x_p = BS.eval_greenhouse_side_x(y_b_rear, z_p) - 0.038
            r_seal_pts.append(Vector((side * x_p, y_b_rear, z_p)))
        for k in range(1, 13):
            t = k / 12.0
            y_p = y_b_rear * (1.0 - t) + (-1.035) * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            r_seal_pts.append(Vector((side * (xr - 0.036), y_p, zr - 0.021)))
        for k in range(1, 13):
            tz = 1.0 - k / 12.0
            y_p = BS.eval_c_pillar_front_y(tz)
            z_p = (BS.eval_z_belt(y_p) + 0.002) * (1.0 - tz) + (zr_fc_top - 0.020) * tz
            x_p = BS.eval_greenhouse_side_x(y_p, z_p) - 0.034
            r_seal_pts.append(Vector((side * x_p, y_p, z_p)))
        for k in range(1, 6):
            t_v = k / 5.0
            z_j = BS.eval_z_belt(S.Y_DOOR_R_REAR) * (1.0 - t_v) + 0.720 * t_v
            x_j = BS.eval_body_side_x(S.Y_DOOR_R_REAR, z_j, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_j, S.Y_DOOR_R_REAR, z_j)))
        for k in range(1, 11):
            ang = math.radians(67.0 - 62.0 * k / 10.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = max(0.263, min(0.960, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
            x_j = BS.eval_body_side_x(y_j, z_j, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_j, y_j, z_j)))
        for k in range(1, 8):
            t = k / 7.0
            y_p = (-1.115) * (1.0 - t) + (S.Y_B_PILLAR - 0.068) * t
            x_p = BS.eval_body_side_x(y_p, 0.258, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_p, y_p, 0.263)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Rear_{tag}", r_seal_pts,
                                           radius=0.0065, segments=8, samples=len(r_seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Петли-скобы замков дверей на стойках B и C
        objs.append(make_box(f"Door_Striker_Front_{tag}", size=(0.022, 0.024, 0.044),
                             location=(side * 0.858, S.Y_B_PILLAR + 0.062, 0.680), bevel=0.003,
                             mat_name="chrome", col=col, parent=parent))
        objs.append(make_box(f"Door_Striker_Rear_{tag}", size=(0.022, 0.024, 0.044),
                             location=(side * 0.848, -1.195, 0.710), bevel=0.003,
                             mat_name="chrome", col=col, parent=parent))

    # 5. Квадратный лючок бензобака W140 на правом заднем крыле (строго как на фото 04 и 05!)
    g_fuel = []
    for iz in range(5):
        z = 0.775 + 0.145 * iz / 4.0
        row = []
        for iy in range(6):
            y = -1.78 - 0.155 * iy / 5.0
            x = BS.eval_body_side_x(y, z, include_wheel_flare=False) + 0.0025
            row.append(Vector((x, y, z)))
        g_fuel.append(row)
    objs.append(create_mesh_object("Fuel_Filler_Flap_R", build_grid_bmesh(g_fuel, flange_depth=0.008, flange_dir=(-1, 0, 0)),
                                   mat_name="paint_polar_white", col=col, parent=parent,
                                   smooth=True, edge_split_deg=35.0))

    # 6. Замкнутый симметричный водосток и резиновый уплотнитель проёма багажника W140 (строго внутри проёма!)
    y_seal_rear_top = BS.eval_rear_face_y(0.60, 0.945) + 0.038
    t_gutter = []
    # Верхняя передняя кромка у заднего стекла (слева направо)
    for k in range(10):
        x = -0.680 + 1.360 * k / 9.0
        t_gutter.append(Vector((x, -1.792, BS.eval_trunk_z(abs(x), -1.792) - 0.022)))
    # Правая продольная сторона палубы (строго внутри до заднего угла y_seal_rear_top)
    for k in range(1, 9):
        y = -1.792 + (y_seal_rear_top - (-1.792)) * k / 8.0
        x = BS.eval_trunk_seam_x(y) - 0.022
        t_gutter.append(Vector((x, y, BS.eval_trunk_z(abs(x), y) - 0.022)))
    # Правая вертикальная сторона у фонаря (сверху вниз, утоплена внутрь на +0.038)
    for k in range(0, 7):
        z = 0.920 - (0.920 - 0.585) * k / 6.0
        x = BS.eval_taillight_w140_in_x(min(z, 0.855)) - 0.022
        t_gutter.append(Vector((x, BS.eval_rear_face_y(abs(x), z) + 0.038, z)))
    # Нижний порог (справа налево)
    for k in range(1, 10):
        x = 0.475 - 0.950 * k / 9.0
        t_gutter.append(Vector((x, BS.eval_rear_face_y(abs(x), 0.585) + 0.038, 0.585)))
    # Левая вертикальная сторона у фонаря (снизу вверх, строго зеркально правой!)
    for k in range(1, 7):
        z = 0.585 + (0.920 - 0.585) * k / 6.0
        x = -(BS.eval_taillight_w140_in_x(min(z, 0.855)) - 0.022)
        t_gutter.append(Vector((x, BS.eval_rear_face_y(abs(x), z) + 0.038, z)))
    # Левая продольная сторона палубы (сзади вперёд, строго зеркально правой!)
    for k in range(0, 8):
        y = y_seal_rear_top + (-1.792 - y_seal_rear_top) * k / 8.0
        x = -(BS.eval_trunk_seam_x(y) - 0.022)
        t_gutter.append(Vector((x, y, BS.eval_trunk_z(abs(x), y) - 0.022)))
    objs.append(make_tube_along_points("Trunk_Opening_RubberSeal", t_gutter, radius=0.0080, segments=8,
                                       samples=len(t_gutter), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # Задняя панель проёма багажника (порог загрузки + ответная скоба замка)
    objs.append(make_box("Trunk_RearSill_Trim", size=(1.04, 0.072, 0.056),
                         location=(0.0, -2.535, 0.576), bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Trunk_Latch_Striker", size=(0.042, 0.022, 0.028),
                         location=(0.0, -2.548, 0.596), bevel=0.003,
                         mat_name="chrome", col=col, parent=parent))

    return objs


def _build_side_door(side, is_front, col, root_parent):
    """
    Дверь Mercedes-Benz S-Class W140 (FL, FR, RL, RR):
    - Наружная филёнка Polarweiß + внутренний каркас Door_Inner_MetalFrame на -side*0.068
      с flange_depth=0.012 (0 mm BVH!);
    - Оконная рама с точными нормалями ny_in, nz_in = (-tz/ln, ty/ln) + блестящая хромированная окантовка
      по всей дуге крыши и подоконной линии + чёрная глянцевая B-стойка и вертикальная стойка форточки;
    - БЕЗ СТЁКОЛ (чистый широкий проём!);
    - Знаменитая нижняя «листва» Sacco-Bretter с хромированной полоской сверху (фото 04 и 05!);
    - Толстые ручки Mercedes с хром-накладками, солидные зеркала W140, крупная деколь DriveSim.org!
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
        y_r = S.Y_DOOR_R_REAR  # -1.360 м — просторная королевская задняя дверь W140!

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
            z_b_est = 0.260 + tz * (0.966 - 0.260)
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
    outer_obj = create_mesh_object(f"{d_name}_Outer_Skin", bm_out, mat_name="paint_polar_white",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=50.0)
    add_subsurf(outer_obj, levels=1, render_levels=1)
    objs.append(outer_obj)

    # Внутренний стальной каркас двери + замкнутые торцы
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

    # Отдельный внутренний силовой каркас Door_Inner_MetalFrame на -side*0.068 с flange_depth=0.012 наружу (0 mm BVH!)
    g_car = [[Vector((grid_inner[iz][iy].x + side * 0.002, grid_inner[iz][iy].y, grid_inner[iz][iy].z))
              for iy in range(2, ny - 2)] for iz in range(2, nz - 2)]
    objs.append(create_mesh_object(f"{d_name}_Inner_MetalFrame",
                                   build_grid_bmesh(g_car, flange_depth=0.012, flange_dir=(side, 0, 0)),
                                   mat_name="cast_aluminum", col=col, parent=piv_emp, smooth=True))

    # Трубчатый брус безопасности внутри двери
    y_mid_f = y_f - 0.012
    y_mid_r = (y_r + 0.012) if is_front else -1.080
    x_beam = side * (BS.eval_body_side_x(0.5 * (y_mid_f + y_mid_r), 0.52) - 0.040)
    objs.append(make_tube_along_points(
        f"{d_name}_Side_Impact_Beam",
        [Vector((x_beam, y_mid_f, 0.54)) - pv, Vector((x_beam, y_mid_r, 0.50)) - pv],
        radius=0.016, segments=12, samples=8, mat_name="forged_steel", col=col, parent=piv_emp
    ))

    # 2. МОНОЛИТНАЯ П-ОБРАЗНАЯ ОКОННАЯ РАМА W140 С ТОЧНЫМИ НОРМАЛЯМИ ny_in, nz_in = (-tz/ln, ty/ln)!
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
            ny_in, nz_in = -tz_t / ln, ty_t / ln
            w_fr = 0.030 if k < 8 else 0.026
            yi = max(yo + ny_in * w_fr, y_b0 + 0.044)
            zi = max(zo + nz_in * w_fr, BS.eval_z_belt(yi) + 0.014)
            if k == n_top - 1:
                yi, zi = y_b0 + 0.044, z_b_top - 0.026
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_bpillar_seg.append(False)
            arch_indices.append(len(outer_yz) - 1)
        for k in range(0, 11):
            t = k / 10.0
            outer_yz.append((y_b0, (z_b_top - 0.002) * (1.0 - t) + z_b_bot * t))
            inner_yz.append((y_b0 + 0.044, (z_b_top - 0.025) * (1.0 - t) + (z_b_bot + 0.006) * t))
            is_bpillar_seg.append(True)
    else:
        y_b0 = y_f - 0.003
        y_c_top = -1.035
        z_b_bot, z_b_top = BS.eval_z_belt(y_b0) + 0.006, _eval_frame_z_out(y_b0)
        z_c_top = _eval_frame_z_out(y_c_top)
        # Передняя вертикальная B-стойка задней двери (глянцево-чёрная!)
        for k in range(11):
            t = k / 10.0
            outer_yz.append((y_b0, z_b_bot * (1.0 - t) + (z_b_top - 0.002) * t))
            inner_yz.append((y_b0 - 0.042, (z_b_bot + 0.006) * (1.0 - t) + (z_b_top - 0.025) * t))
            is_bpillar_seg.append(True)
        # Верхняя дуга крыши задней двери
        n_roof = 14
        for k in range(n_roof):
            t = k / (n_roof - 1)
            yo = y_b0 * (1.0 - t) + y_c_top * t
            zo = _eval_frame_z_out(yo)
            yi = max(y_c_top + 0.036, min(y_b0 - 0.042, yo))
            zi = zo - 0.026
            if k == 0:
                yi, zi = y_b0 - 0.042, z_b_top - 0.026
            elif k == n_roof - 1:
                yi, zi = y_c_top + 0.034, z_c_top - 0.026
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_bpillar_seg.append(False)
            arch_indices.append(len(outer_yz) - 1)
        # Задняя прямая наклонная кромка окна вдоль массивной C-стойки W140 (фото 04/05!)
        n_c = 14
        raw_c = []
        for k in range(n_c):
            tz = 1.0 - k / (n_c - 1)
            yo = BS.eval_c_pillar_front_y(tz) + 0.003
            zo = (BS.eval_z_belt(yo) + 0.006) * (1.0 - tz) + z_c_top * tz
            raw_c.append((yo, zo))
        for k in range(n_c):
            yo, zo = raw_c[k]
            yp, zp = raw_c[max(0, k - 1)]
            yn, zn = raw_c[min(n_c - 1, k + 1)]
            ty_t, tz_t = yn - yp, zn - zp
            ln = max(1e-5, math.hypot(ty_t, tz_t))
            ny_in, nz_in = -tz_t / ln, ty_t / ln
            w_c = 0.028
            yi = yo + ny_in * w_c
            zi = max(zo + nz_in * w_c, BS.eval_z_belt(yi) + 0.012)
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_bpillar_seg.append(False)
            arch_indices.append(len(outer_yz) - 1)

    bm_wf = bmesh.new()
    wf_rings = []
    n_wf = len(outer_yz)
    for k in range(n_wf):
        yo, zo = outer_yz[k]
        yi, zi = inner_yz[k]
        xo = BS.eval_greenhouse_side_x(yo, zo) - 0.004
        xi = BS.eval_greenhouse_side_x(yi, zi) - 0.004
        dx_gl = 0.003 if is_bpillar_seg[k] else 0.0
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
        gl_face = is_bpillar_seg[k] and is_bpillar_seg[k + 1]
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
    wf_o.data.materials.append(get_material("paint_polar_white"))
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

    # Фирменная блестящая ХРОМИРОВАННАЯ окантовка окон Mercedes-Benz W140 по всей дуге!
    if arch_indices:
        g_chr_arch = []
        for idx in arch_indices:
            yo, zo = outer_yz[idx]
            yi, zi = inner_yz[idx]
            ym = yo * 0.34 + yi * 0.66
            zm = zo * 0.34 + zi * 0.66
            xo = BS.eval_greenhouse_side_x(yo, zo) - 0.004
            xm = BS.eval_greenhouse_side_x(ym, zm) - 0.004
            g_chr_arch.append([
                Vector((side * (xo + 0.0010), yo, zo)) - pv,
                Vector((side * (xo + 0.0048), yo, zo)) - pv,
                Vector((side * (xm + 0.0048), ym, zm)) - pv,
                Vector((side * (xm + 0.0010), ym, zm)) - pv,
            ])
        objs.append(create_mesh_object(f"{d_name}_Chrome_Window_Arch", build_grid_bmesh(g_chr_arch, closed_v=True),
                                       mat_name="chrome", col=col, parent=piv_emp,
                                       smooth=True, edge_split_deg=40.0))

    # Подоконный резиновый уплотнитель + яркая ХРОМИРОВАННАЯ подоконная планка Mercedes-Benz W140!
    g_bsl = []
    g_chr_sill = []
    y_bs0, y_bs1 = y_f - 0.004, y_r + 0.004
    for iy in range(14):
        yy = y_bs0 + (y_bs1 - y_bs0) * iy / 13.0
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
            Vector((side * (xb + 0.0048), yy, zb + 0.0035)) - pv,
            Vector((side * (xb + 0.0048), yy, zb + 0.0135)) - pv,
            Vector((side * (xb + 0.0005), yy, zb + 0.015)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Belt_RubberSeal", build_grid_bmesh(g_bsl, closed_v=True),
                                   mat_name="rubber_black", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))
    objs.append(create_mesh_object(f"{d_name}_Chrome_Window_Sill", build_grid_bmesh(g_chr_sill, closed_v=True),
                                   mat_name="chrome", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=40.0))

    # Глянцево-чёрная вертикальная стойка неподвижной треугольной форточки в задней двери W140 (фото 04/05!)
    if not is_front:
        y_div = -1.070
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

    # 3. Знаменитая нижняя «листва» Sacco-Bretter + хромированная полоска по верху (Z = 0.258..0.506!)
    objs.extend(_build_sacco_cladding_strip(
        d_name, side, y_start=y_f - 0.004, y_end=(y_r + 0.004) if is_front else y_r,
        col=col, parent=piv_emp, pv=pv, include_flare=True, n_y=16, is_rear_door=(not is_front)
    ))

    # 4. Крупная конформная надпись "DriveSim.org" на ОБЕИХ ПЕРЕДНИХ ДВЕРЯХ (строго на белом Polarweiß ВЫШЕ листвы!)
    if is_front:
        nu_d, nv_d = 18, 6
        u_vals_fd = [k / (nu_d - 1) for k in range(nu_d)]
        v_vals_fd = [k / (nv_d - 1) for k in range(nv_d)]
        g_dec_fd = []
        for v in v_vals_fd:
            zz = 0.548 + v * (0.752 - 0.548)
            row = []
            for u in u_vals_fd:
                yy = (0.82 - u * 0.82) if side < 0 else (0.00 + u * 0.82)
                xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0026
                row.append(Vector((side * xx, yy, zz)) - pv)
            g_dec_fd.append(row)
        objs.append(_make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec_fd, u_vals_fd, v_vals_fd,
                                          "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 5. Фирменные толстые дверные ручки Mercedes-Benz W140 (чёрный массивный корпус + хромированная накладка!)
    y_h = 0.005 if is_front else -1.005
    z_h = 0.805 if is_front else 0.822
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    objs.append(make_box(f"{d_name}_Handle_PocketBezel", size=(0.014, 0.190, 0.058),
                         location=Vector((side * (x_h + 0.002), y_h, z_h)) - pv, bevel=0.014, bevel_segs=3,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    # Массивная скоба ручки Mercedes (чёрный корпус)
    g_hdl = []
    h_profile_y = [0.078, 0.056, 0.022, -0.022, -0.056, -0.072]
    h_profile_x = [0.000, 0.022, 0.028,  0.028,  0.022,  0.000]
    sec_xz = [(-0.007, -0.014), (0.007, -0.014), (0.007, 0.014), (-0.007, 0.014)]
    for iy_h in range(len(h_profile_y)):
        yy = y_h + h_profile_y[iy_h]
        xx_c = BS.eval_body_side_x(yy, z_h, include_wheel_flare=False) + h_profile_x[iy_h]
        g_hdl.append([Vector((side * (xx_c + sx), yy, z_h + sz)) - pv for (sx, sz) in sec_xz])
    hdl_o = create_mesh_object(f"{d_name}_Exterior_Handle", build_grid_bmesh(g_hdl, closed_v=True),
                               mat_name="trim_black_matte", col=col, parent=piv_emp, smooth=True)
    add_subsurf(hdl_o, 1, 2)
    objs.append(hdl_o)
    # Блестящая хромированная лицевая накладка вдоль ручки Mercedes W140!
    objs.append(make_box(f"{d_name}_Handle_ChromeInlay", size=(0.008, 0.118, 0.012),
                         location=Vector((side * (x_h + 0.032), y_h + 0.004, z_h)) - pv, bevel=0.003,
                         mat_name="chrome", col=col, parent=piv_emp))
    # ИК-глазок центрального замка / личинка ключа Mercedes
    if is_front:
        objs.append(make_cylinder(f"{d_name}_Key_IR_Port", radius=0.0055, depth=0.007, segments=16,
                                  axis="X", location=Vector((side * (x_h + 0.010), y_h - 0.078, z_h)) - pv,
                                  mat_name="chrome" if side < 0 else "gloss_black", col=col, parent=piv_emp))

    # 6. Солидные трапециевидные боковые зеркала Mercedes-Benz W140 (Polarweiß, фото 04 и 05!)
    if is_front:
        y_mir = 0.805
        z_mir = 0.960
        x_mir_base = BS.eval_greenhouse_side_x(y_mir, z_mir)
        objs.append(make_box(f"{d_name}_Mirror_Sail", size=(0.024, 0.125, 0.095),
                             location=Vector((side * (x_mir_base - 0.004), y_mir + 0.008, z_mir - 0.012)) - pv,
                             bevel=0.006, mat_name="gloss_black", col=col, parent=piv_emp))
        objs.append(make_box(f"{d_name}_Mirror_Arm", size=(0.064, 0.056, 0.036),
                             location=Vector((side * (x_mir_base + 0.028), y_mir - 0.010, z_mir - 0.008)) - pv,
                             bevel=0.006, mat_name="paint_polar_white", col=col, parent=piv_emp))
        mir_loc = Vector((side * (x_mir_base + 0.118), y_mir - 0.022, z_mir + 0.008)) - pv
        g_mir = []
        n_ring = 28
        rings = [
            ( 0.056, 0.010, 0.008), ( 0.046, 0.056, 0.040), ( 0.024, 0.084, 0.054),
            (-0.002, 0.092, 0.058), (-0.024, 0.092, 0.057), (-0.028, 0.088, 0.054),
            (-0.027, 0.082, 0.049), (-0.016, 0.076, 0.045), (-0.014, 0.005, 0.004),
        ]
        for yy, rx, rz in rings:
            row = []
            for k in range(n_ring):
                a = 2.0 * math.pi * k / n_ring
                ca, sa = math.cos(a), math.sin(a)
                sx = math.copysign(abs(ca) ** 0.65, ca) * rx
                sz = math.copysign(abs(sa) ** 0.65, sa) * rz
                t_out = max(0.0, (sx * side + rx) / max(2.0 * rx, 0.01))
                sz *= (1.0 - 0.08 * (t_out ** 1.5))
                row.append(Vector((sx, yy, sz)))
            g_mir.append(row)
        mir_o = create_mesh_object(f"{d_name}_Mirror_Housing", build_grid_bmesh(g_mir, closed_v=True),
                                   mat_name="paint_polar_white", col=col, parent=piv_emp,
                                   smooth=True, location=mir_loc, rotation=(0.0, 0.0, side * 0.10))
        add_subsurf(mir_o, 1, 2)
        objs.append(mir_o)

        def _make_superellipse_plate(pname, rx_p, rz_p, y_front, y_back, mat_nm):
            g_pl = []
            for yy, sc in [(y_front, 0.05), (y_front, 1.0), (y_back, 1.0), (y_back, 0.05)]:
                row = []
                for k in range(n_ring):
                    a = 2.0 * math.pi * k / n_ring
                    ca, sa = math.cos(a), math.sin(a)
                    sx = math.copysign(abs(ca) ** 0.65, ca) * rx_p * sc
                    sz = math.copysign(abs(sa) ** 0.65, sa) * rz_p * sc
                    t_out = max(0.0, (sx * side + rx_p) / max(2.0 * rx_p, 0.01))
                    sz *= (1.0 - 0.08 * (t_out ** 1.5))
                    row.append(Vector((sx, yy, sz)))
                g_pl.append(row)
            return create_mesh_object(pname, build_grid_bmesh(g_pl, closed_v=True),
                                      mat_name=mat_nm, col=col, parent=piv_emp,
                                      smooth=True, edge_split_deg=40.0,
                                      location=mir_loc, rotation=(0.0, 0.0, side * 0.10))

        objs.append(_make_superellipse_plate(f"{d_name}_Mirror_FrameInner", 0.074, 0.042, -0.0215, -0.0245, "trim_black_matte"))
        objs.append(_make_superellipse_plate(f"{d_name}_Mirror_Glass",      0.068, 0.039, -0.0248, -0.0268, "mirror_chrome"))

    # 7. Кованые петли, резиновая гофра проводки, ограничитель и замок-доводчик двери W140!
    for hz in [0.415, 0.745]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.048, 0.042, 0.058),
                             location=Vector((side * 0.860, y_f - 0.004, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.006, depth=0.064,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.870, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.015, depth=0.075, segments=14,
                              axis="Y", location=Vector((side * 0.845, y_f + 0.015, 0.635)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Check_Strap", size=(0.018, 0.088, 0.022),
                         location=Vector((side * 0.858, y_f + 0.022, 0.565)) - pv, bevel=0.003,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    y_latch = (y_r + 0.012) if is_front else -1.195
    z_latch = 0.680 if is_front else 0.710
    x_latch = BS.eval_body_side_x(y_latch, z_latch, include_wheel_flare=False) - 0.035
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.026, 0.018, 0.085),
                         location=Vector((side * x_latch, y_latch, z_latch)) - pv, bevel=0.003,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_hood(col, root_parent):
    """
    Величественный капот Mercedes-Benz S-Class W140 (1.37 м):
    - Class-A наружная панель Polarweiß (149) с интегрированной ВЕРТИКАЛЬНОЙ ХРОМИРОВАННОЙ РЕШЁТКОЙ W140!
      (широкая хромированная рамка, центральная вертикальная хром-полоса, 7 тонких горизонтальных хром-ламелей
      и тёмная сетка внутри — 1-в-1 с фото 04!);
    - СТОЯЩАЯ НА НОЖКЕ 3D трёхлучевая звезда Mercedes в кольце над центром решётки (0 floating!);
    - Крупная конформная надпись DriveSim.org на капоте;
    - Внутренний каркас жёсткости, шумоизоляция V8, 2 петли, замок и 2 газовых упора!
    """
    pv = Vector(S.PIVOT_HOOD)
    piv_emp = make_empty("Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=root_parent, size=0.14)
    objs = []

    nx, ny = 28, 24
    y_start = S.Y_COWL + 0.036     # +0.981

    grid_h = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            # Точный передний контур капота W140 строго заподлицо с решёткой и верхом фар (0 выступающих уголков!)
            y_est = y_start + (2.340 - y_start) * ty
            x_lim_est = BS.eval_hood_seam_x(y_est)
            x_front = u * BS.eval_hood_seam_x(2.340)
            y_end_u = BS.eval_hood_front_edge_y(x_front)
            y = y_start + (y_end_u - y_start) * ty
            x = u * BS.eval_hood_seam_x(y)
            row.append(Vector((x, y, BS.eval_hood_z(x, y))) - pv)
        grid_h.append(row)

    bm_h = build_grid_bmesh(grid_h, flange_depth=0.018, flange_dir=(0, 0, -1))
    hood_obj = create_mesh_object("Hood_Outer_Skin", bm_h, mat_name="paint_polar_white",
                                  col=col, parent=piv_emp, smooth=True, edge_split_deg=50.0)
    add_subsurf(hood_obj, levels=1, render_levels=1)
    objs.append(hood_obj)

    # 1. КУЛЬТОВАЯ ВЕРТИКАЛЬНАЯ ХРОМИРОВАННАЯ РЕШЁТКА РАДИАТОРА W140 (интегрирована в капот, 1994–1998 стиль, фото 04!)
    z_g_bot, z_g_top = 0.578, 0.778
    x_g_bot, x_g_top = 0.346, 0.366

    # Тёмная глубокая подложка внутри решётки (0 просветов!)
    g_gbk = []
    for iz in range(6):
        tz = iz / 5.0
        zz = z_g_bot + (z_g_top - z_g_bot) * tz
        xh = x_g_bot * (1.0 - tz) + x_g_top * tz
        row = []
        for ix in range(14):
            u = -1.0 + 2.0 * ix / 13.0
            xx = u * xh
            yy = BS.eval_front_face_y(xx, zz) - 0.022
            row.append(Vector((xx, yy, zz)) - pv)
        g_gbk.append(row)
    objs.append(create_mesh_object("W140_Grille_DarkBacking",
                                   build_grid_bmesh(g_gbk, flange_depth=0.036, flange_dir=(0, -1, 0)),
                                   mat_name="grille_dark_mesh", col=col, parent=piv_emp, smooth=True))

    # Белый кожух-переходник капота вокруг боковин хромированной решётки (интегрированный «нос» W140, фото 04!)
    for side_g, gtag in [(-1, "L"), (1, "R")]:
        g_gsh = []
        for iz in range(6):
            tz = iz / 5.0
            zz = z_g_bot + (z_g_top - z_g_bot) * tz
            x_in = (x_g_bot * (1.0 - tz) + x_g_top * tz) + 0.006
            x_out = x_in + 0.018
            row = [
                Vector((side_g * x_in,  BS.eval_front_face_y(x_in,  zz) + 0.008, zz)) - pv,
                Vector((side_g * x_out, BS.eval_front_face_y(x_out, zz) + 0.004, zz)) - pv,
                Vector((side_g * x_out, BS.eval_front_face_y(x_out, zz) - 0.035, zz)) - pv,
            ]
            g_gsh.append(row)
        objs.append(create_mesh_object(f"W140_Grille_HoodSurround_{gtag}", build_grid_bmesh(g_gsh),
                                       mat_name="paint_polar_white", col=col, parent=piv_emp,
                                       smooth=True, edge_split_deg=42.0))

    # Замкнутая широкая ХРОМИРОВАННАЯ рамка решётки W140 (скруглённая трапеция, фото 04!)
    n_gloop = 52
    pts_gframe = []
    cx_g, cz_g = 0.0, 0.5 * (z_g_bot + z_g_top)
    rx_g, rz_g = 0.5 * (x_g_bot + x_g_top), 0.5 * (z_g_top - z_g_bot)
    for k in range(n_gloop):
        a = 2.0 * math.pi * k / n_gloop
        ca, sa = math.cos(a), math.sin(a)
        ux = math.copysign(abs(ca) ** 0.28, ca)
        uz = math.copysign(abs(sa) ** 0.28, sa)
        taper = 0.972 + 0.028 * (uz + 1.0) * 0.5
        xx = ux * rx_g * taper
        zz = cz_g + uz * rz_g
        yy = BS.eval_front_face_y(xx, zz) + 0.016
        pts_gframe.append(Vector((xx, yy, zz)) - pv)
    objs.append(make_tube_along_points("W140_Grille_ChromeFrame", pts_gframe, radius=0.0125,
                                       segments=14, samples=n_gloop, closed=True,
                                       mat_name="chrome", col=col, parent=piv_emp))

    # Центральная широкая вертикальная ХРОМИРОВАННАЯ полоса решётки W140!
    pts_cvert = [Vector((0.0, BS.eval_front_face_y(0.0, z_g_bot + (z_g_top - z_g_bot) * k / 7.0) + 0.015,
                         z_g_bot + (z_g_top - z_g_bot) * k / 7.0)) - pv for k in range(8)]
    objs.append(make_tube_along_points("W140_Grille_CenterChromeBar", pts_cvert, radius=0.0082,
                                       segments=10, samples=8, mat_name="chrome", col=col, parent=piv_emp))

    # СЕМЬ тонких горизонтальных хромированных ламелей (1994–1998 стиль W140, фото 04!) + частые тёмные ламели между ними!
    n_h_chrome = 7
    for ih in range(n_h_chrome):
        frac = (ih + 1.0) / (n_h_chrome + 1.0)
        zz = z_g_bot + (z_g_top - z_g_bot) * frac
        xh = (x_g_bot * (1.0 - frac) + x_g_top * frac) - 0.006
        pts_hl = [Vector((-xh + 2.0 * xh * ix / 15.0, BS.eval_front_face_y(-xh + 2.0 * xh * ix / 15.0, zz) + 0.012, zz)) - pv
                  for ix in range(16)]
        objs.append(make_tube_along_points(f"W140_Grille_ChromeSlat_{ih+1}", pts_hl, radius=0.0036,
                                           segments=8, samples=16, mat_name="chrome", col=col, parent=piv_emp))
    # Промежуточные тёмные горизонтальные ламели для густого благородного рельефа W140!
    for idark in range(14):
        frac = (idark + 0.5) / 14.0
        zz = z_g_bot + (z_g_top - z_g_bot) * frac
        xh = (x_g_bot * (1.0 - frac) + x_g_top * frac) - 0.008
        pts_dk = [Vector((-xh + 2.0 * xh * ix / 11.0, BS.eval_front_face_y(-xh + 2.0 * xh * ix / 11.0, zz) + 0.002, zz)) - pv
                  for ix in range(12)]
        objs.append(make_tube_along_points(f"W140_Grille_DarkSlat_{idark+1}", pts_dk, radius=0.0030,
                                           segments=6, samples=12, mat_name="trim_black_matte", col=col, parent=piv_emp))
    # Две тонкие вертикальные боковые хромированные направляющие внутри решётки (левая и правая)
    for sx_v, vtag in [(-0.18, "L"), (0.18, "R")]:
        pts_vv = [Vector((sx_v, BS.eval_front_face_y(sx_v, z_g_bot + (z_g_top - z_g_bot) * k / 5.0) + 0.005,
                          z_g_bot + (z_g_top - z_g_bot) * k / 5.0)) - pv for k in range(6)]
        objs.append(make_tube_along_points(f"W140_Grille_SubVertBar_{vtag}", pts_vv, radius=0.0024,
                                           segments=6, samples=6, mat_name="trim_black_matte", col=col, parent=piv_emp))

    # 2. СТОЯЩАЯ НА НОЖКЕ 3D ТРЁХЛУЧЕВАЯ ЗВЕЗДА MERCEDES В КОЛЬЦЕ НА КАПОТЕ (0 floating!)
    y_star = 2.305
    z_star = BS.eval_hood_z(0.0, y_star)
    _, star_objs = build_mb_hood_ornament_3d(
        "Hood_MB_StandingStar", location=Vector((0.0, y_star, z_star)) - pv,
        col=col, parent=piv_emp
    )
    objs.extend(star_objs)

    # 3. Крупная конформная виниловая надпись "DriveSim.org" на капоте позади звезды Mercedes!
    nu_hd, nv_hd = 18, 8
    u_vals_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_vals_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec_hd = []
    for v in v_vals_hd:
        yy = 2.215 - v * (2.215 - 1.945)
        row = []
        for u in u_vals_hd:
            xx = 0.38 - u * 0.76
            zz = BS.eval_hood_z(xx, yy) + 0.0030
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec_hd.append(row)
    objs.append(_make_conformal_decal("Hood_Decal_DriveSim", g_dec_hd, u_vals_hd, v_vals_hd,
                                      "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 4. Внутренний каркас жёсткости + шумоизоляция капота V8 M119
    grid_hi = []
    for iy in range(14):
        ty = iy / 13.0
        row = []
        for ix in range(16):
            u = -1.0 + 2.0 * ix / 15.0
            x_f = u * (BS.eval_hood_seam_x(2.340) - 0.035)
            y_end_u = BS.eval_hood_front_edge_y(x_f) - 0.035
            y = (y_start + 0.03) + (y_end_u - (y_start + 0.03)) * ty
            x = u * (BS.eval_hood_seam_x(y) - 0.032)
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
        y = 1.12 + (2.14 - 1.12) * iy / 7.0
        row = [Vector((-0.56 + 1.12 * ix / 9.0, y, BS.eval_hood_z(-0.56 + 1.12 * ix / 9.0, y) - 0.026)) - pv
               for ix in range(10)]
        g_ins.append(row)
    ins_obj = create_mesh_object("Hood_Insulation_Pad", build_grid_bmesh(g_ins),
                                 mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True)
    add_solidify(ins_obj, thickness=0.008, offset=-1.0)
    objs.append(ins_obj)

    # Два замка капота + петли + 2 газовых упора (подъём до 90° — фирменный сервисный режим Mercedes!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Hood_Striker_Plate_{tag}", size=(0.068, 0.038, 0.010),
                             location=Vector((side * 0.30, 2.265, 0.768)) - pv, bevel=0.002,
                             mat_name="machined_steel", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Hood_Striker_Pin_{tag}", radius=0.0055, depth=0.034, segments=12,
                                  axis="Z", location=Vector((side * 0.30, 2.265, 0.748)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.018, 0.14, 0.032),
                             location=Vector((side * 0.735, 1.020, 0.935)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.024, 0.032, 0.014),
                             location=Vector((side * 0.36, 1.015, 0.962)) - pv, bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Hood_GasStrut_Body_{tag}", radius=0.009, depth=0.25, segments=14,
                                  axis="Y", location=Vector((side * 0.715, 1.42, 0.862)) - pv,
                                  rotation=(-0.12, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Hood_GasStrut_Rod_{tag}", radius=0.0042, depth=0.21, segments=12,
                                  axis="Y", location=Vector((side * 0.715, 1.58, 0.862 - 0.16 * math.sin(0.12))) - pv,
                                  rotation=(-0.12, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))
        objs.append(make_box(f"Hood_GasStrut_Bracket_{tag}", size=(0.024, 0.036, 0.048),
                             location=Vector((side * 0.715, 1.30, 0.898)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_trunk_lid(col, root_parent):
    """
    Массивная крышка багажника Mercedes-Benz S-Class W140 (фото 05 и 01!):
    - Длинная ровная горизонтальная дека + трапециевидная задняя стенка между широкими фонарями W140;
    - Фирменная ГОРИЗОНТАЛЬНАЯ РЕБРИСТАЯ ПЛАНКА во всю ширину низа крышки между фонарями +
      выдвижная хромированная ручка открывания (1996–1998) и личинка замка в центре!
    - Трапециевидная ниша штутгартского госномера S W1 498 (TÜV 00) в рамке DriveSim.org;
    - Большая объёмная 3D трёхлучевая звезда Mercedes по центру крышки + хромированный 3D-шильдик 'S 500' слева!
    - Внутренняя ворсовая обивка + фирменный красный аварийный треугольник Mercedes на внутренней стороне крышки!
    """
    pv = Vector(S.PIVOT_TRUNK)
    piv_emp = make_empty("Trunk_Lid_Pivot", location=S.PIVOT_TRUNK, col=col, parent=root_parent, size=0.14)
    objs = []

    nx = 28
    grid_t = []
    # Верхняя горизонтальная дека (Y = -1.785 .. -2.565)
    for iy in range(11):
        ty = iy / 10.0
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            y_lip = BS.eval_rear_face_y(u * 0.655, 0.958)
            y = -1.785 * (1.0 - ty) + y_lip * ty
            x_lim = BS.eval_trunk_seam_x(y)
            x = u * x_lim
            row.append(Vector((x, y, BS.eval_trunk_z(x, max(y, -2.566)))) - pv)
        grid_t.append(row)

    # Задняя вертикальная стенка крышки багажника (Z = 0.958 .. 0.576) — строгая трапеция W140!
    for iz in range(1, 13):
        tz = iz / 12.0
        z = 0.958 * (1.0 - tz) + 0.576 * tz
        if z > 0.855:
            t_top = (z - 0.855) / (0.958 - 0.855)
            x_lim = (0.618 + 0.037 * t_top) - S.PANEL_GAP
        else:
            x_lim = BS.eval_taillight_w140_in_x(z) - S.PANEL_GAP
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            y = BS.eval_rear_face_y(x, z)
            # Классическая трапециевидная ниша номера W140 (Z in [0.640..0.818], |X| < 0.30..0.35)
            if 0.640 < z < 0.818:
                t_rec = (z - 0.640) / (0.818 - 0.640)
                x_rec_lim = 0.305 + 0.044 * t_rec
                if abs(x) < x_rec_lim:
                    edge_f = min(1.0, (x_rec_lim - abs(x)) / 0.024)
                    vert_f = min(1.0, min(z - 0.640, 0.818 - z) / 0.020)
                    y += 0.030 * edge_f * vert_f
            row.append(Vector((x, y, z)) - pv)
        grid_t.append(row)

    bm_t = build_grid_bmesh(grid_t, flange_depth=0.014, flange_dir=(0, 1, 0))
    trunk_obj = create_mesh_object("Trunk_Lid_Outer_Skin", bm_t, mat_name="paint_polar_white",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=None)
    add_subsurf(trunk_obj, levels=1, render_levels=2)
    objs.append(trunk_obj)

    # Внутренняя ворсовая обивка крышки багажника + фирменный красный аварийный треугольник Mercedes!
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

    # Культовый треугольный знак аварийной остановки Mercedes на внутренней обивке крышки!
    objs.append(make_box("Trunk_Warning_Triangle_Case", size=(0.45, 0.040, 0.050),
                         location=Vector((0.0, -2.20, 0.942)) - pv, bevel=0.006,
                         mat_name="badge_red", col=col, parent=piv_emp))
    objs.append(make_box("Trunk_Warning_Triangle_ClipL", size=(0.026, 0.048, 0.056),
                         location=Vector((-0.14, -2.20, 0.944)) - pv, bevel=0.003,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_box("Trunk_Warning_Triangle_ClipR", size=(0.026, 0.048, 0.056),
                         location=Vector(( 0.14, -2.20, 0.944)) - pv, bevel=0.003,
                         mat_name="trim_black_matte", col=col, parent=piv_emp))

    # Замок багажника с пневмодоводчиком W140 + петли «гусиная шея»
    objs.append(make_box("Trunk_Latch_Mechanism", size=(0.078, 0.044, 0.048),
                         location=Vector((0.0, -2.548, 0.606)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        hinge_pts = [
            Vector((side * 0.58, -1.81, 0.985)) - pv,
            Vector((side * 0.58, -1.96, 0.915)) - pv,
            Vector((side * 0.58, -2.14, 0.982)) - pv,
        ]
        objs.append(make_tube_along_points(f"Trunk_Gooseneck_Hinge_{tag}", hinge_pts,
                                           radius=0.011, segments=10, samples=14,
                                           mat_name="paint_white_inner", col=col, parent=piv_emp))

    # ФИРМЕННАЯ ГОРИЗОНТАЛЬНАЯ СОЕДИНИТЕЛЬНАЯ ПЛАНКА МЕЖДУ ЗАДНИМИ ФОНАРЯМИ W140 (Z = 0.580 .. 0.634, фото 05 и 01!)
    g_strip = []
    for iz in range(5):
        tz = iz / 4.0
        z = 0.580 * (1.0 - tz) + 0.634 * tz
        x_lim = BS.eval_taillight_w140_in_x(z) - S.PANEL_GAP - 0.001
        row = []
        for ix in range(18):
            u = -1.0 + 2.0 * ix / 17.0
            xx = u * x_lim
            yy = BS.eval_rear_face_y(xx, z) - 0.008
            row.append(Vector((xx, yy, z)) - pv)
        g_strip.append(row)
    objs.append(create_mesh_object("Trunk_W140_CenterBridge_Strip",
                                   build_grid_bmesh(g_strip, flange_depth=0.014, flange_dir=(0, 1, 0)),
                                   mat_name="taillight_center_strip", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=40.0))

    # ВЫДВИЖНАЯ ХРОМИРОВАННАЯ РУЧКА БАГАЖНИКА W140 (под звездой над нишей + центральная кнопка-личинка на планке!)
    y_hdl = BS.eval_rear_face_y(0.0, 0.822) - 0.004
    objs.append(make_box("Trunk_Retractable_ChromeHandle", size=(0.132, 0.024, 0.018),
                         location=Vector((0.0, y_hdl, 0.822)) - pv, bevel=0.005,
                         mat_name="chrome", col=col, parent=piv_emp))
    # Круглая хромированная личинка замка по центру нижней планки (1-в-1 с фото 05 и 01!)
    y_lk = BS.eval_rear_face_y(0.0, 0.607) - 0.010
    objs.append(make_cylinder("Trunk_Lock_ChromeBezel", radius=0.015, depth=0.012, segments=22,
                              axis="Y", location=Vector((0.0, y_lk, 0.607)) - pv, bevel=0.002,
                              mat_name="chrome", col=col, parent=piv_emp))
    objs.append(make_cylinder("Trunk_Lock_KeySlot", radius=0.009, depth=0.014, segments=18,
                              axis="Y", location=Vector((0.0, y_lk - 0.001, 0.607)) - pv,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))

    # Плафоны подсветки номерного знака над нишей
    for x_lp, ltag in [(-0.145, "L"), (0.145, "R")]:
        objs.append(make_box(f"Trunk_PlateLight_Housing_{ltag}", size=(0.068, 0.020, 0.010),
                             location=Vector((x_lp, y_hdl + 0.008, 0.810)) - pv, bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"Trunk_PlateLight_Lens_{ltag}", size=(0.056, 0.014, 0.005),
                             location=Vector((x_lp, y_hdl + 0.008, 0.805)) - pv, bevel=0.001,
                             mat_name="glass_headlight", col=col, parent=piv_emp))

    # Задний штутгартский госномер S W1 498 (TÜV 00) в 4-сторонней рамке DriveSim.org
    z_pl_c = 0.728
    y_pl_c = BS.eval_rear_face_y(0.0, z_pl_c) + 0.004
    dy_pl_s = BS.eval_rear_face_y(0.0, z_pl_c + 0.05) - BS.eval_rear_face_y(0.0, z_pl_c - 0.05)
    tilt_pl = -math.atan2(dy_pl_s, 0.10)
    rpl_piv = make_empty("Rear_License_Plate_Pivot", location=Vector((0.0, y_pl_c, z_pl_c)) - pv,
                         rotation=(tilt_pl, 0.0, 0.0), col=col, parent=piv_emp, size=0.02)
    objs.append(make_box("Rear_License_Plate_Backing", size=(0.532, 0.006, 0.132),
                         location=(0.0, 0.003, -0.005), bevel=0.0015,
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

    # БОЛЬШАЯ ОБЪЁМНАЯ 3D ТРЁХЛУЧЕВАЯ ЗВЕЗДА MERCEDES В КОЛЬЦЕ ПО ЦЕНТРУ КРЫШКИ БАГАЖНИКА (фото 05 и 01!)
    z_mb = 0.890
    y_mb = BS.eval_rear_face_y(0.0, z_mb) - 0.004
    dy_mb = BS.eval_rear_face_y(0.0, z_mb + 0.04) - BS.eval_rear_face_y(0.0, z_mb - 0.04)
    tilt_mb = -math.atan2(dy_mb, 0.08)
    objs.append(build_mb_star_3d(
        "Trunk_MB_Star_3D", radius=0.048, thickness=0.009, axis="Y",
        location=Vector((0.0, y_mb, z_mb)) - pv, rotation=(tilt_mb, 0.0, 0.0),
        col=col, parent=piv_emp, include_ring=True, ring_ratio=0.11
    ))

    # ОБЪЁМНЫЙ ХРОМИРОВАННЫЙ 3D-ШИЛЬДИК 'S 500' СЛЕВА НА КРЫШКЕ БАГАЖНИКА (1-в-1 с фото 05!)
    def make_3d_badge(bname, text_str, x_w, z_w, mat_nm, size=0.036):
        y_c = BS.eval_rear_face_y(x_w, z_w)
        dy_dx = (BS.eval_rear_face_y(x_w + 0.04, z_w) - BS.eval_rear_face_y(x_w - 0.04, z_w)) / 0.08
        dy_dz = (BS.eval_rear_face_y(x_w, z_w + 0.04) - BS.eval_rear_face_y(x_w, z_w - 0.04)) / 0.08
        rot_z = math.atan(dy_dx)
        rot_x = math.pi / 2.0 + math.atan(dy_dz)
        fc = bpy.data.curves.new(bname + "_Curve", "FONT")
        fc.body = text_str
        fc.size = size
        fc.extrude = 0.0032
        fc.bevel_depth = 0.0006
        fc.align_x = "CENTER"
        fc.align_y = "CENTER"
        fo = bpy.data.objects.new(bname, fc)
        fo.location = Vector((x_w, y_c - 0.005, z_w)) - pv
        fo.rotation_euler = (rot_x, 0.0, rot_z)
        fo.data.materials.append(get_material(mat_nm))
        col.objects.link(fo)
        fo.parent = piv_emp
        return fo

    objs.append(make_3d_badge("Badge_S500_3D", "S 500", -0.455, 0.858, "chrome", size=0.044))

    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает весь внешний кузов Mercedes-Benz W140 и все 6 открываемых панелей, возвращает словарь пивотов."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=2.145,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.001, is_front=True,
                             col=col_body, parent=root_parent)
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=-1.085,
                             y_rear_limit=-2.455, is_front=False,
                             col=col_body, parent=root_parent)
        # Маленький классический боковой повторитель поворота на переднем крыле W140 (фото 04 и 05!)
        y_rep, z_rep = 1.075, 0.655
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=False) + 0.004
        make_box(f"Side_Repeater_W140_{tag}", size=(0.010, 0.048, 0.022),
                 location=(side * x_rep, y_rep, z_rep), bevel=0.004,
                 mat_name="glass_turn_clear", col=col_body, parent=root_parent)

    _build_front_bumper_w140(col_body, parent=root_parent)
    _build_rear_bumper_w140(col_body, parent=root_parent)
    _build_roof_pillars_sills_jambs(col_body, parent=root_parent)

    pivots = {}
    pivots["Door_FL"], _ = _build_side_door(-1, True,  col_clos, root_parent)
    pivots["Door_FR"], _ = _build_side_door( 1, True,  col_clos, root_parent)
    pivots["Door_RL"], _ = _build_side_door(-1, False, col_clos, root_parent)
    pivots["Door_RR"], _ = _build_side_door( 1, False, col_clos, root_parent)
    pivots["Hood"], _    = _build_hood(col_clos, root_parent)
    pivots["Trunk"], _   = _build_trunk_lid(col_clos, root_parent)

    return pivots
