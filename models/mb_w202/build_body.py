# -*- coding: utf-8 -*-
"""
Построение Class-A кузова классического седана Mercedes-Benz C-Class W202 (1997 Facelift / Mopf) · C 220 CDI
в белом цвете Polarweiß (149) и всех 6 открываемых элементов (4 двери, капот с решёткой и звездой, багажник):
- Точные заводские габариты: 4.516 x 1.723 x 1.427 м (база 2.690 м, свесы 0.810 / 1.016 м);
- Крашеные бамперы и пороги Mopf 1997: передний бампер с широкой нижней прорезью (2 планки) и 2 овальными
  боковыми дефлекторами, задний бампер со ступенькой, боковые молдинги в цвет кузова с чёрной нижней каймой;
- Встроенная в капот классическая хромированная решётка радиатора Mercedes (трапеция с вертикальной стойкой и
  6 горизонтальными планками) + объёмная стоящая 3D трёхлучевая звезда в кольце на ножке и синей розетке (0 mm BVH!);
- Культовая крышка багажника W202 под треугольно-клиновидные фонари (eval_taillight_w202_in_x):
  3D трёхлучевая звезда по центру, круглая чёрная кнопка замка ниже номера, 3D-шильдик 'C 220 CDI' слева,
  штутгартский номер S C2 097 (TÜV 00) в рамке DriveSim.org;
- Полностью БЕЗ СТЁКОЛ (чистые проёмы окон с уплотнителями), корректные нормали дверных рамок
  ny_in, nz_in = (-tz_t/ln, ty_t/ln) и Door_Inner_MetalFrame на -side*0.068 с flange_depth=0.012 (0 mm BVH);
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


def build_mb_star_3d(name, radius, thickness, axis="Y", location=(0, 0, 0), rotation=(0, 0, 0),
                     with_ring=True, ring_ratio=0.115, col=None, parent=None, mat_name="chrome"):
    """
    Создаёт настоящую объёмную огранённую 3D трёхлучевую звезду Mercedes-Benz (в кольце или без кольца).
    Геометрия строится в локальной плоскости XZ (лицом вдоль оси Y), затем при axis='X' или 'Z'
    разворачивается на пивоте так, чтобы звезда всегда стояла идеально и монолитно стыковалась с кольцом (0 mm BVH!).
    """
    # Поворот пивота под выбранную нормаль axis
    rot_base = Vector(rotation)
    if axis == "X":
        piv_rot = (rot_base.x, rot_base.y, rot_base.z + math.pi * 0.5)
    elif axis == "Z":
        piv_rot = (rot_base.x + math.pi * 0.5, rot_base.y, rot_base.z)
    else:
        piv_rot = (rot_base.x, rot_base.y, rot_base.z)

    piv = make_empty(f"{name}_Pivot", location=location, rotation=piv_rot, col=col, parent=parent, size=0.015)
    objs = []

    # 1. Наружное хромированное кольцо (если with_ring=True) — монолитная трубка-тор!
    if with_ring:
        r_tube = max(0.0014, radius * ring_ratio * 0.55)
        r_mid = radius - r_tube
        ring_pts = [Vector((r_mid * math.cos(2.0 * math.pi * k / 36.0), 0.0,
                            r_mid * math.sin(2.0 * math.pi * k / 36.0))) for k in range(36)]
        objs.append(make_tube_along_points(f"{name}_Ring", ring_pts, radius=r_tube,
                                           segments=12, samples=40, closed=True,
                                           mat_name=mat_name, col=col, parent=piv))
        r_tip = r_mid + r_tube * 0.35   # лучи уверенно входят в кольцо для 0 mm BVH!
    else:
        r_tip = radius

    # 2. Огранённая объёмная 3D трёхлучевая звезда Mercedes (6-вершинная звезда с острым центральным хребтом!)
    bm = bmesh.new()
    ht = max(0.0018, thickness * 0.5)
    r_inner = radius * 0.215
    v_cf = bm.verts.new((0.0,  ht, 0.0))   # передний острый пик центра звезды
    v_cb = bm.verts.new((0.0, -ht, 0.0))   # задний острый пик центра звезды

    outer_v = []
    inner_v = []
    for k in range(3):
        a_tip = math.radians(90.0 + k * 120.0)
        a_in = math.radians(150.0 + k * 120.0)
        outer_v.append(bm.verts.new((r_tip * math.cos(a_tip), 0.0, r_tip * math.sin(a_tip))))
        inner_v.append(bm.verts.new((r_inner * math.cos(a_in), 0.0, r_inner * math.sin(a_in))))

    for k in range(3):
        kp = (k - 1) % 3
        # Две передние грани на каждый луч (острая грань-хребет Mercedes!)
        bm.faces.new((v_cf, inner_v[kp], outer_v[k]))
        bm.faces.new((v_cf, outer_v[k], inner_v[k]))
        # Две задние грани на каждый луч
        bm.faces.new((v_cb, outer_v[k], inner_v[kp]))
        bm.faces.new((v_cb, inner_v[k], outer_v[k]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    objs.append(create_mesh_object(f"{name}_Star", bm, mat_name=mat_name,
                                   col=col, parent=piv, smooth=False))
    return piv, objs


def _build_radial_fender(name, side, y_front_limit, y_rear_limit, is_front, col, parent=None):
    """
    Радиальная quad-топология переднего/заднего крыла Mercedes-Benz W202 вокруг колёсной арки:
    - Плавный аккуратный обвод арки 195/65 R15;
    - Спереди чёткая кромка выреза под белый угловой поворотник Mopf 1997;
    - Сзади чёткая кромка под культовый треугольно-клиновидный фонарь W202 (eval_taillight_w202_in_x)!
    """
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    n_ang = 40
    n_rad = 8
    ang_start = math.radians(-14.0) if is_front else math.radians(15.0)
    ang_end = math.radians(165.0) if is_front else math.radians(194.0)
    z_bumper_seam = S.Z_BUMPER_SEAM + 0.002  # 0.547 м
    phi_seam_f = math.pi - math.asin((z_bumper_seam - z_ax) / r_arch)
    phi_seam_r = math.asin((z_bumper_seam - z_ax) / r_arch)
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    def _solve_belt_s(cy_r, cz_r, s_upper):
        """Точное пересечение радиального луча (y_ax + s*cy, z_ax + s*cz) с поясной линией eval_z_belt(y) (0.00 мм)."""
        if cz_r <= 1e-4:
            return s_upper
        y_hi = max(y_rear_limit, min(y_front_limit, y_ax + s_upper * cy_r))
        if z_ax + s_upper * cz_r <= BS.eval_z_belt(y_hi):
            return s_upper
        lo, hi = r_arch, s_upper
        for _ in range(24):
            mid = 0.5 * (lo + hi)
            ym = max(y_rear_limit, min(y_front_limit, y_ax + mid * cy_r))
            if z_ax + mid * cz_r > BS.eval_z_belt(ym):
                hi = mid
            else:
                lo = mid
        return 0.5 * (lo + hi)

    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_lim = _solve_belt_s(_cy_s, _cz_s, (y_front_limit - y_ax) / max(1e-4, _cy_s))
        y_belt_seam_f = min(y_front_limit, y_ax + _s_lim * _cy_s)
        z_belt_seam_f = BS.eval_z_belt(y_belt_seam_f)
    else:
        _cy_s, _cz_s = -math.cos(phi_seam_r), math.sin(phi_seam_r)
        _s_lim = _solve_belt_s(_cy_s, _cz_s, (y_rear_limit - y_ax) / min(-1e-4, _cy_s))
        y_belt_seam_r = max(y_rear_limit, y_ax + _s_lim * _cy_s)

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
                y0 = y_seam_arch_f + t_seg * (1.845 - y_seam_arch_f)
                z0 = z_bumper_seam
                if y_belt_seam_f < y_front_limit - 0.005 and t_seg <= 0.30:
                    u_b = t_seg / 0.30
                    y_edge = y_belt_seam_f + u_b * (y_front_limit - y_belt_seam_f)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_start = 0.30 if (y_belt_seam_f < y_front_limit - 0.005) else 0.0
                    u_v = (t_seg - u_start) / max(1e-4, 1.0 - u_start)
                    z_top_hl = z_belt_seam_f if u_start == 0.0 else BS.eval_z_belt(y_front_limit)
                    z_edge = z_top_hl * (1.0 - u_v) + (z_bumper_seam + 0.003) * u_v
                    tz_hl = max(0.0, min(1.0, (z_edge - 0.547) / max(0.05, z_top_hl - 0.547)))
                    y_edge = 1.845 + (y_front_limit - 1.845) * (tz_hl ** 1.10)
            elif in_rear_corner:
                t_seg = (phi_seam_r - phi) / max(1e-4, phi_seam_r - ang_start)
                y0 = y_seam_arch_r + t_seg * (-2.135 - y_seam_arch_r)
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
                    # Слегка наклонная вперёд кромка под треугольный фонарь W202 (фото 03!)
                    tz_tl = max(0.0, min(1.0, (z_edge - 0.547) / max(0.05, z_top_tl - 0.547)))
                    y_edge = -2.135 + (y_rear_limit - (-2.135)) * (tz_tl ** 0.92)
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
                    s_max = _solve_belt_s(cy, cz, s_max)

                y_edge = max(y_min_b, min(y_max_b, y_ax + s_max * cy))
                z_edge = max(BS.eval_z_bot(y_edge), min(BS.eval_z_belt(y_edge), z_ax + s_max * cz))
                if not is_front and y_edge > S.Y_DOOR_R_REAR - 0.004:
                    z_edge = min(z_edge, BS.eval_z_belt(y_edge))

            t_r = ir / (n_rad - 1)
            y = y0 * (1.0 - t_r) + y_edge * t_r
            z = z0 * (1.0 - t_r) + z_edge * t_r
            x = BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if ir == 0 and (not in_front_corner) and (not in_rear_corner):
                x -= 0.004
            elif ir == n_rad - 1 and on_vertical_lamp_edge:
                x -= 0.002
            row.append(Vector((side * x, y, z)))
        grid.append(row)

    bm = build_grid_bmesh(grid, flange_depth=0.022, flange_dir=(-side, 0, 0))
    obj = create_mesh_object(name, bm, mat_name="paint_polar_white", col=col, parent=parent,
                             smooth=True, edge_split_deg=52.0)
    add_subsurf(obj, levels=1, render_levels=1)

    # Полочка крыла на поясной линии (спереди — вдоль кромки капота; сзади — над задним крылом к багажнику!)
    if is_front:
        g_top = []
        for iy in range(16):
            ty = iy / 15.0
            y = y_rear_limit * (1.0 - ty) + y_front_limit * ty
            x_out = BS.eval_x_belt(y)
            x_in = BS.eval_hood_seam_x(y) + S.PANEL_GAP
            z_out = BS.eval_z_belt(y)
            z_in = BS.eval_hood_z(x_in, y)
            g_top.append([
                Vector((side * x_out, y, z_out)),
                Vector((side * (0.5 * (x_out + x_in)), y, 0.5 * (z_out + z_in) + 0.003)),
                Vector((side * x_in, y, z_in)),
                Vector((side * x_in, y, z_in - 0.020)),
            ])
        t_obj = create_mesh_object(f"{name}_TopDeck", build_grid_bmesh(g_top),
                                   mat_name="paint_polar_white", col=col, parent=parent,
                                   smooth=True, edge_split_deg=50.0)
        add_subsurf(t_obj, 1, 1)
    else:
        g_top = []
        for iy in range(16):
            ty = iy / 15.0
            y = -1.595 * (1.0 - ty) + y_rear_limit * ty
            x_out = BS.eval_x_belt(y)
            x_in = BS.eval_trunk_seam_x(y) + S.PANEL_GAP
            z_out = BS.eval_z_belt(y)
            z_in = BS.eval_trunk_z(x_in, y)
            g_top.append([
                Vector((side * x_out, y, z_out)),
                Vector((side * (0.5 * (x_out + x_in)), y, 0.5 * (z_out + z_in) + 0.002)),
                Vector((side * x_in, y, z_in)),
                Vector((side * x_in, y, z_in - 0.018)),
            ])
        t_obj = create_mesh_object(f"{name}_TopDeck", build_grid_bmesh(g_top),
                                   mat_name="paint_polar_white", col=col, parent=parent,
                                   smooth=True, edge_split_deg=50.0)
        add_subsurf(t_obj, 1, 1)

        # Задняя узкая панель-угловик над стыком заднего бампера и треугольным фонарём (Z = 0.545 .. 0.562)
        g_und = []
        for iz in range(4):
            z = 0.545 + 0.018 * iz / 3.0
            x_in = BS.eval_taillight_w202_in_x(z) + 0.002
            x_side = BS.eval_body_side_x(y_rear_limit, z, include_wheel_flare=False)
            x_cor = min(x_side - 0.026, 0.725)
            row_u = []
            for ix in range(12):
                u = ix / 11.0
                if u <= 0.65:
                    t = u / 0.65
                    ax = x_in * (1.0 - t) + x_cor * t
                    yy = BS.eval_rear_face_y(ax, z)
                else:
                    t = (u - 0.65) / 0.35
                    ang = t * math.pi * 0.5
                    y_c = BS.eval_rear_face_y(x_cor, z)
                    ax = x_cor + (x_side - x_cor) * math.sin(ang)
                    yy = y_c + (-2.135 - y_c) * (1.0 - math.cos(ang))
                row_u.append(Vector((side * ax, yy, z)))
            g_und.append(row_u)
        if side < 0:
            g_und = [list(reversed(r)) for r in g_und]
        create_mesh_object(f"{name}_UnderTaillightStrip",
                           build_grid_bmesh(g_und, flange_depth=0.016, flange_dir=(0, 1, 0)),
                           mat_name="paint_polar_white", col=col, parent=parent,
                           smooth=True, edge_split_deg=50.0)

        # Верхняя маленькая треугольная шапочка-переход от C-стойки/деки крыла к вершине треугольного фонаря W202!
        g_cap = []
        for iz in range(5):
            tz = iz / 4.0
            z = 0.902 * (1.0 - tz) + BS.eval_z_belt(y_rear_limit) * tz
            x_in = BS.eval_taillight_w202_in_x(min(z, 0.908)) + 0.002
            x_side = BS.eval_body_side_x(y_rear_limit, z, include_wheel_flare=False)
            row_c = []
            for ix in range(8):
                u = ix / 7.0
                ax = x_in * (1.0 - u) + x_side * u
                yy = BS.eval_rear_face_y(ax, z) * (1.0 - u ** 2.2) + y_rear_limit * (u ** 2.2)
                row_c.append(Vector((side * ax, yy, z)))
            g_cap.append(row_c)
        if side < 0:
            g_cap = [list(reversed(r)) for r in g_cap]
        create_mesh_object(f"{name}_AboveTaillightCap",
                           build_grid_bmesh(g_cap, flange_depth=0.016, flange_dir=(0, 1, 0)),
                           mat_name="paint_polar_white", col=col, parent=parent,
                           smooth=True, edge_split_deg=50.0)

    return obj


def _build_front_bumper_w202(col, parent=None):
    """
    Крашеный в Polarweiß (149) передний бампер Mercedes-Benz W202 (1997 Mopf — строго по фото 02 и 04!):
    - Чёткая горизонтальная верхняя полка-выступ с защитным молдингом в цвет кузова;
    - В нижней части (Z = 0.212 .. 0.302): широкая центральная прорезь с 2 горизонтальными планками
      и 2 характерных овальных боковых воздухозаборника/дефлектора (|X| = 0.42..0.56);
    - Нижняя аэродинамическая юбка Mopf 1997 в цвет кузова Polarweiß (149)!
    """
    objs = []
    n_s = 72

    def bumper_pt(s, z):
        s_abs = abs(s)
        sgn = -1.0 if s < 0 else 1.0
        y_arch = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - (z - S.TIRE_RADIUS) ** 2))
        y_arch = max(y_arch, 1.66)
        x_side = BS.eval_body_side_x(y_arch, z, include_wheel_flare=True)
        if s_abs <= 0.72:
            ax = (s_abs / 0.72) * (x_side - 0.055)
            y = BS.eval_front_face_y(ax, z)
            x = sgn * ax
        else:
            t = (s_abs - 0.72) / 0.28
            ang = t * math.pi * 0.5
            x0 = x_side - 0.055
            y0 = BS.eval_front_face_y(x0, z)
            x = sgn * (x0 + (x_side - x0) * math.sin(ang))
            y = y0 + (y_arch - y0) * (1.0 - math.cos(ang))
        return Vector((x, y, z))

    # 1. Единая белая крашеная скорлупа бампера W202 Mopf (Z = 0.174 .. 0.546) с подштамповками!
    z_levels = [0.174, 0.194, 0.214, 0.258, 0.302, 0.338, 0.388, 0.445, 0.462, 0.502, 0.514, 0.546]
    g_bum = []
    for iz, z in enumerate(z_levels):
        row = []
        for iseg in range(n_s):
            s = -1.0 + 2.0 * iseg / (n_s - 1)
            p = bumper_pt(s, z)
            ax = abs(p.x)
            # Защитная полоса-молдинг в цвет кузова по всему периметру бампера (Z = 0.462 .. 0.502, фото 02/04!)
            if iz in (8, 9):
                p.y += 0.008 * max(0.0, 1.0 - (abs(s) / 0.85) ** 2)
                p.x += math.copysign(0.005, s) * min(1.0, abs(s) / 0.60)
            # Нижняя юбка Mopf 1997 слегка выступает внизу (Z = 0.174..0.194)
            if iz in (0, 1):
                p.y += 0.009 * max(0.0, 1.0 - (abs(s) / 0.90) ** 2)
            # Углубление центральной широкой прорези (|X| < 0.365) и 2 овальных боковых прорезей (0.425..0.555)
            if iz in (2, 3, 4) and abs(s) < 0.70:
                if ax < 0.365:
                    d_in = 0.044 * (1.0 if iz == 3 else 0.72) * min(1.0, (0.365 - ax) / 0.032)
                    p.y -= d_in
                elif 0.425 < ax < 0.555:
                    u_ov = (ax - 0.490) / 0.065
                    v_ov = (z - 0.258) / 0.042
                    if u_ov * u_ov + v_ov * v_ov < 1.0:
                        d_ov = 0.046 * math.sqrt(max(0.0, 1.0 - u_ov * u_ov - v_ov * v_ov))
                        p.y -= d_ov
            row.append(p)
        g_bum.append(row)

    bm_b = build_grid_bmesh(g_bum, flange_depth=0.026, flange_dir=(0, -1, 0))
    b_obj = create_mesh_object("Front_Bumper_Mopf_PolarWhite", bm_b, mat_name="paint_polar_white",
                               col=col, parent=parent, smooth=True, edge_split_deg=50.0)
    add_subsurf(b_obj, levels=1, render_levels=1)
    objs.append(b_obj)

    # 2. Верхняя горизонтальная полочка бампера под фарами и решёткой (соединяет бампер с кузовом -> 0 щелей!)
    g_shelf = []
    for dy_sh in [0.0, -0.058]:
        row = []
        for iseg in range(n_s):
            s = -1.0 + 2.0 * iseg / (n_s - 1)
            p = bumper_pt(s, 0.546)
            p.y += dy_sh
            row.append(p)
        g_shelf.append(row)
    objs.append(create_mesh_object("Front_Bumper_TopShelf", build_grid_bmesh(g_shelf),
                                   mat_name="paint_polar_white", col=col, parent=parent, smooth=True))

    # 3. Тёмная чёрная подложка центральной и 2 овальных прорезей + 2 ГОРИЗОНТАЛЬНЫЕ ПЛАНКИ Mopf 1997 (фото 02/04!)
    g_cback = []
    for z in [0.214, 0.302]:
        g_cback.append([Vector((-0.365 + 0.730 * k / 17.0, BS.eval_front_face_y(-0.365 + 0.730 * k / 17.0, z) - 0.042, z))
                        for k in range(18)])
    objs.append(create_mesh_object("Front_LowerIntake_CenterBack", build_grid_bmesh(g_cback),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # ДВЕ чёткие горизонтальные планки в центральной прорези (окрашены в Polarweiß + чёрный нижний срез, как на фото 02!)
    for il, z_bar in enumerate([0.242, 0.274]):
        g_bar = []
        for dz, dy in [(-0.006, -0.036), (-0.006, -0.005), (0.006, -0.005), (0.006, -0.036)]:
            row = []
            for k in range(18):
                ax = -0.372 + 0.744 * k / 17.0
                row.append(Vector((ax, BS.eval_front_face_y(ax, z_bar) + dy, z_bar + dz)))
            g_bar.append(row)
        objs.append(create_mesh_object(f"Front_LowerIntake_Bar_{il+1}", build_grid_bmesh(g_bar, closed_u=True),
                                       mat_name="paint_polar_white", col=col, parent=parent, smooth=True))

    # ДВА овальных боковых воздухозаборника с чёрными внутренними дефлекторами (как на фото 02 и 04!)
    for side, tag in [(-1, "L"), (1, "R")]:
        ov_pts = []
        for k in range(24):
            a = 2.0 * math.pi * k / 24.0
            ax = 0.490 + 0.064 * math.cos(a)
            zz = 0.258 + 0.032 * math.sin(a)
            yy = BS.eval_front_face_y(ax, zz) - 0.012
            ov_pts.append(Vector((side * ax, yy, zz)))
        objs.append(make_tube_along_points(f"Front_SideVent_Rim_{tag}", ov_pts, radius=0.0055,
                                           segments=8, samples=26, closed=True,
                                           mat_name="trim_black_matte", col=col, parent=parent))
        # Чёрная заглушка-воздуховод внутри овала (близко к кромке -> сочный глубокий тёмный овал как на фото 02/04!)
        g_ovb = []
        for iz in range(7):
            zz = 0.228 + 0.060 * iz / 6.0
            row_o = []
            for ix in range(9):
                u_x = -1.0 + 2.0 * ix / 8.0
                v_z = (zz - 0.258) / 0.030
                ax = 0.490 + 0.060 * u_x * math.sqrt(max(0.05, 1.0 - 0.85 * v_z * v_z))
                row_o.append(Vector((side * ax, BS.eval_front_face_y(ax, zz) - 0.011, zz)))
            g_ovb.append(row_o)
        objs.append(create_mesh_object(f"Front_SideVent_Back_{tag}", build_grid_bmesh(g_ovb),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # Тонкая чёрная защитная резиновая губа-кайма в самом низу бампера
    g_lip = []
    for z in [0.162, 0.178]:
        g_lip.append([bumper_pt(-0.96 + 1.92 * k / 35.0, z) - Vector((0.0, 0.008, 0.0)) for k in range(36)])
    objs.append(create_mesh_object("Front_Bumper_BottomLip",
                                   build_grid_bmesh(g_lip, flange_depth=0.022, flange_dir=(0, -1, 0)),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    return objs


def _build_rear_bumper_w202(col, parent=None):
    """
    Крашеный в Polarweiß (149) задний бампер Mercedes-Benz W202 (1997 Mopf — строго по фото 03!):
    - Ровная широкая верхняя ступенька под крышкой багажника и треугольными фонарями (Z = 0.545);
    - Защитный молдинг в цвет кузова по всему периметру (Z = 0.455..0.502);
    - Выраженная нижняя юбка Mopf (Z = 0.214..0.285) с лёгкой продольной подштамповкой;
    - Крупная конформная надпись 'DriveSim.org' по центру белой стенки заднего бампера!
    """
    objs = []
    n_s = 72

    def rbumper_pt(s, z):
        s_abs = abs(s)
        sgn = -1.0 if s < 0 else 1.0
        y_arch = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - (z - S.TIRE_RADIUS) ** 2))
        y_arch = min(y_arch, -1.66)
        x_side = BS.eval_body_side_x(y_arch, z, include_wheel_flare=True)
        if s_abs <= 0.68:
            ax = (s_abs / 0.68) * (x_side - 0.060)
            y = BS.eval_rear_face_y(ax, z)
            x = sgn * ax
        else:
            t = (s_abs - 0.68) / 0.32
            ang = t * math.pi * 0.5
            x0 = x_side - 0.060
            y0 = BS.eval_rear_face_y(x0, z)
            x = sgn * (x0 + (x_side - x0) * math.sin(ang))
            y = y0 + (y_arch - y0) * (1.0 - math.cos(ang))
        return Vector((x, y, z))

    z_levels = [0.214, 0.244, 0.278, 0.312, 0.375, 0.445, 0.460, 0.502, 0.514, 0.545]
    g_rb = []
    for iz, z in enumerate(z_levels):
        row = []
        for iseg in range(n_s):
            s = -1.0 + 2.0 * iseg / (n_s - 1)
            p = rbumper_pt(s, z)
            # Верхний молдинг бампера Mopf (фото 03!)
            if iz in (6, 7):
                p.y -= 0.008 * max(0.0, 1.0 - (abs(s) / 0.85) ** 2)
                p.x += math.copysign(0.005, s) * min(1.0, abs(s) / 0.58)
            # Нижняя характерная ступенька-юбка Mopf 1997
            if iz in (0, 1):
                p.y -= 0.007 * max(0.0, 1.0 - (abs(s) / 0.85) ** 2)
            row.append(p)
        g_rb.append(row)

    bm_rb = build_grid_bmesh(g_rb, flange_depth=0.024, flange_dir=(0, 1, 0))
    rb_obj = create_mesh_object("Rear_Bumper_Mopf_PolarWhite", bm_rb, mat_name="paint_polar_white",
                                col=col, parent=parent, smooth=True, edge_split_deg=50.0)
    add_subsurf(rb_obj, levels=1, render_levels=1)
    objs.append(rb_obj)

    # Широкая горизонтальная верхняя полка заднего бампера W202 (под крышкой багажника!)
    g_shelf = []
    for dy_sh in [0.0, 0.072]:
        row = []
        for iseg in range(n_s):
            s = -1.0 + 2.0 * iseg / (n_s - 1)
            p = rbumper_pt(s, 0.545)
            p.y += dy_sh
            row.append(p)
        g_shelf.append(row)
    objs.append(create_mesh_object("Rear_Bumper_TopShelf", build_grid_bmesh(g_shelf),
                                   mat_name="paint_polar_white", col=col, parent=parent, smooth=True))

    # Крупная конформная виниловая надпись "DriveSim.org" по центру заднего бампера!
    nu_d, nv_d = 18, 6
    u_vals_rb = [k / (nu_d - 1) for k in range(nu_d)]
    v_vals_rb = [k / (nv_d - 1) for k in range(nv_d)]
    g_dec_rb = []
    for v in v_vals_rb:
        zz = 0.296 + v * (0.432 - 0.296)
        row = []
        for u in u_vals_rb:
            xx = -0.34 + u * 0.68
            yy = BS.eval_rear_face_y(xx, zz) - 0.0038
            row.append(Vector((xx, yy, zz)))
        g_dec_rb.append(row)
    objs.append(_make_conformal_decal("RearBumper_Decal_DriveSim", g_dec_rb, u_vals_rb, v_vals_rb,
                                      "decal_drivesim", col=col, parent=parent, flip_normal=False))

    return objs


def _build_roof_pillars_sills_jambs(col, parent=None):
    """
    Крыша с открытым люком (БЕЗ СТЁКОЛ!), строгие A/B/C-стойки W202, крашеные пороги Mopf 1997
    с чёрной нижней каймой под дверями, проёмы дверей с резиновыми уплотнителями, водосток багажника и лючок бака.
    """
    objs = []

    # 1. Гладкая крыша с вырезом люка (X in [-0.34, +0.34], Y in [-0.38, -0.02])
    def make_roof_patch(name, x0, x1, y0, y1, nx=14, ny=10):
        grid = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr_lim, _, _ = BS.eval_greenhouse_rail(y)
            xr_roof = xr_lim - 0.040
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_roof, x0) if abs(x0) > 0.45 else x0
                xb = math.copysign(xr_roof, x1) if abs(x1) > 0.45 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y))))
            grid.append(row)
        o = create_mesh_object(name, build_grid_bmesh(grid, flange_depth=0.012, flange_dir=(0, 0, -1)),
                               mat_name="paint_polar_white", col=col, parent=parent,
                               smooth=True, edge_split_deg=50.0)
        add_subsurf(o, 1, 1)
        return o

    objs.append(make_roof_patch("Roof_Front_Header", -0.58, 0.58, -0.020,  0.125, nx=20, ny=6))
    objs.append(make_roof_patch("Roof_Rear_Panel",   -0.58, 0.58, -0.845, -0.382, nx=20, ny=12))
    objs.append(make_roof_patch("Roof_Side_Strip_L", -0.58, -0.342, -0.380, -0.020, nx=6, ny=10))
    objs.append(make_roof_patch("Roof_Side_Strip_R",  0.342,  0.58, -0.380, -0.020, nx=6, ny=10))

    # Резиновый уплотнитель по периметру открытого проёма люка (БЕЗ СТЕКЛА!)
    sr_pts = [
        Vector((-0.340, -0.020, BS.eval_roof_z(-0.340, -0.020) - 0.002)),
        Vector(( 0.000, -0.020, BS.eval_roof_z( 0.000, -0.020) - 0.002)),
        Vector(( 0.340, -0.020, BS.eval_roof_z( 0.340, -0.020) - 0.002)),
        Vector(( 0.340, -0.200, BS.eval_roof_z( 0.340, -0.200) - 0.002)),
        Vector(( 0.340, -0.380, BS.eval_roof_z( 0.340, -0.380) - 0.002)),
        Vector(( 0.000, -0.380, BS.eval_roof_z( 0.000, -0.380) - 0.002)),
        Vector((-0.340, -0.380, BS.eval_roof_z(-0.340, -0.380) - 0.002)),
        Vector((-0.340, -0.200, BS.eval_roof_z(-0.340, -0.200) - 0.002)),
    ]
    objs.append(make_tube_along_points("Sunroof_Opening_Seal", sr_pts, radius=0.0075, segments=8,
                                       samples=40, closed=True, mat_name="rubber_black", col=col, parent=parent))

    # 2. Крашеные пороги Mopf 1997 (Polarweiß 149) + чёрные накладки проёмов + водосточные канты + стойки A/B/C
    for side, tag in [(-1, "L"), (1, "R")]:
        # Крашеный порог Mopf 1997 (Y = -1.03 .. +1.03, Z = 0.162 .. 0.258)
        g_sill = []
        sill_z = [0.162, 0.186, 0.220, 0.248, 0.256, 0.256, 0.236]
        sill_dx = [0.006, 0.012, 0.014, 0.004, -0.056, -0.105, -0.118]
        for iz in range(len(sill_z)):
            z = sill_z[iz]
            dx = sill_dx[iz]
            row = []
            for iy in range(20):
                y = -1.03 + 2.06 * iy / 19.0
                x = BS.eval_body_side_x(y, min(z, 0.254), include_wheel_flare=False) + dx
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        s_o = create_mesh_object(f"Body_Rocker_Sill_Mopf_{tag}", build_grid_bmesh(g_sill),
                                 mat_name="paint_polar_white", col=col, parent=parent,
                                 smooth=True, edge_split_deg=48.0)
        add_subsurf(s_o, 1, 1)
        objs.append(s_o)

        # Фирменная тонкая чёрная нижняя кайма порога Mopf 1997 (под линией дверей, 1-в-1 с фото 02 и 03!)
        g_trim = []
        for z_t, prot in [(0.244, 0.005), (0.247, 0.012), (0.257, 0.012), (0.260, 0.004)]:
            g_trim.append([Vector((side * (BS.eval_body_side_x(-1.02 + 2.04 * iy / 19.0, z_t, include_wheel_flare=False) + prot),
                                   -1.02 + 2.04 * iy / 19.0, z_t)) for iy in range(20)])
        objs.append(create_mesh_object(f"Body_Sill_BlackAccentStrip_{tag}", build_grid_bmesh(g_trim),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

        # Накладки порогов салона (чёрные + хромированная полоска MERCEDES-BENZ)
        for y0_sc, y1_sc, stag in [(0.68, -0.08, "Front"), (-0.28, -0.88, "Rear")]:
            objs.append(make_box(f"Sill_ScuffPlate_{stag}_{tag}", size=(0.068, abs(y1_sc - y0_sc), 0.008),
                                 location=(side * 0.742, 0.5 * (y0_sc + y1_sc), 0.259), bevel=0.002,
                                 mat_name="trim_black_matte", col=col, parent=parent))
            objs.append(make_box(f"Sill_ScuffChrome_{stag}_{tag}", size=(0.022, abs(y1_sc - y0_sc) * 0.65, 0.003),
                                 location=(side * 0.742, 0.5 * (y0_sc + y1_sc), 0.264), bevel=0.001,
                                 mat_name="chrome", col=col, parent=parent))

        # Непрерывный водосточный брус крыши / A-стойка -> рельс крыши -> C-стойка
        g_rail = []
        for iy in range(36):
            ty = iy / 35.0
            y = 0.775 * (1.0 - ty) + (-1.595) * ty
            xr, zr, _ = BS.eval_greenhouse_rail(y)
            w_rail = 0.044 if (-0.88 < y < 0.14) else 0.056
            g_rail.append([
                Vector((side * (xr - w_rail), y, BS.eval_roof_z(xr - w_rail, y))),
                Vector((side * xr,            y, zr)),
                Vector((side * (xr + 0.004),  y, zr - 0.020)),
                Vector((side * (xr - 0.026),  y, zr - 0.026)),
                Vector((side * (xr - w_rail - 0.014), y, zr - 0.042)),
            ])
        r_obj = create_mesh_object(f"Body_RoofRail_A_C_Pillar_{tag}", build_grid_bmesh(g_rail, closed_v=True),
                                   mat_name="paint_polar_white", col=col, parent=parent,
                                   smooth=True, edge_split_deg=55.0)
        add_subsurf(r_obj, 1, 1)
        objs.append(r_obj)

        # Тонкий чёрно-матовый молдинг жёлоба крыши W202 (как на фото 02 и 03!)
        g_chan = []
        for iy in range(30):
            y = 0.755 * (1.0 - iy / 29.0) + (-1.565) * (iy / 29.0)
            xr, zr, _ = BS.eval_greenhouse_rail(y)
            g_chan.append([
                Vector((side * (xr - 0.036), y, BS.eval_roof_z(xr - 0.036, y) + 0.002)),
                Vector((side * (xr - 0.046), y, BS.eval_roof_z(xr - 0.046, y) + 0.002)),
                Vector((side * (xr - 0.046), y, BS.eval_roof_z(xr - 0.046, y) - 0.005)),
                Vector((side * (xr - 0.036), y, BS.eval_roof_z(xr - 0.036, y) - 0.005)),
            ])
        objs.append(create_mesh_object(f"Body_RoofChannel_Trim_{tag}", build_grid_bmesh(g_chan, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

        # Широкая строгая C-стойка Mercedes-Benz W202 (задняя кромка строго по дуге крыши eval_greenhouse_rail -> 0 щелей!)
        g_cp = []
        _, zr_fc_top, _ = BS.eval_greenhouse_rail(-0.850)
        for iz in range(16):
            tz = iz / 15.0
            y_front = BS.eval_c_pillar_kink_y(tz)
            y_back = -1.595 * (1.0 - tz) + (-0.840) * tz
            _, zr_bk, _ = BS.eval_greenhouse_rail(y_back)
            z0 = (BS.eval_z_belt(y_front) - 0.004) * (1.0 - tz) + (zr_fc_top - 0.014) * tz
            z1 = max(BS.eval_z_belt(y_back) - 0.004, zr_bk - 0.004)
            row = []
            for iy in range(8):
                ty = iy / 7.0
                y = y_front * (1.0 - ty) + y_back * ty
                z = z0 * (1.0 - ty) + z1 * ty
                x = BS.eval_greenhouse_side_x(y, z)
                row.append(Vector((side * x, y, z)))
            g_cp.append(row)
        objs.append(create_mesh_object(f"Body_Pillar_C_Panel_{tag}",
                                       build_grid_bmesh(g_cp, flange_depth=0.044, flange_dir=(-side, 0, 0)),
                                       mat_name="paint_polar_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=55.0))

        # Нижняя стойка A + полная стойка B + задняя арка C-jamb
        objs.append(make_box(f"Body_Pillar_A_Lower_Jamb_{tag}", size=(0.094, 0.094, 0.64),
                             location=(side * 0.772, 0.785, 0.578), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Body_Pillar_B_Lower_{tag}", size=(0.092, 0.132, 0.67),
                             location=(side * 0.772, S.Y_B_PILLAR, 0.585), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        g_bp = []
        for iz in range(8):
            t = iz / 7.0
            z = 0.898 + t * (1.368 - 0.898)
            x_out = BS.eval_greenhouse_side_x(S.Y_B_PILLAR, z) - 0.008
            g_bp.append([
                Vector((side * x_out, S.Y_B_PILLAR + 0.050, z)),
                Vector((side * x_out, S.Y_B_PILLAR - 0.050, z)),
                Vector((side * (x_out - 0.064), S.Y_B_PILLAR - 0.046, z)),
                Vector((side * (x_out - 0.064), S.Y_B_PILLAR + 0.046, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_B_Upper_{tag}", build_grid_bmesh(g_bp, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent, smooth=False))

        g_cj = []
        for k in range(11):
            ang = math.radians(5 + 62.0 * k / 10.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = max(0.256, min(0.922, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
            x_o = BS.eval_body_side_x(y_j, z_j) - 0.012
            g_cj.append([
                Vector((side * x_o, y_j, z_j)),
                Vector((side * (x_o - 0.086), y_j, z_j)),
                Vector((side * (x_o - 0.086), y_j - 0.052, z_j)),
                Vector((side * x_o, y_j - 0.052, z_j)),
            ])
        for k in range(1, 6):
            t_v = k / 5.0
            y_j = S.Y_DOOR_R_REAR
            z_j = 0.675 * (1.0 - t_v) + BS.eval_z_belt(y_j) * t_v
            x_o = BS.eval_body_side_x(y_j, z_j) - 0.012
            g_cj.append([
                Vector((side * x_o, y_j, z_j)),
                Vector((side * (x_o - 0.086), y_j, z_j)),
                Vector((side * (x_o - 0.086), y_j - 0.052, z_j)),
                Vector((side * x_o, y_j - 0.052, z_j)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_Lower_Jamb_{tag}", build_grid_bmesh(g_cj, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Резиновые уплотнители переднего и заднего дверных проёмов (0 mm BVH — строго по фланцам!)
        f_seal_pts = []
        for k in range(9):
            y_p = (S.Y_B_PILLAR + 0.066) + (0.742 - (S.Y_B_PILLAR + 0.066)) * k / 8.0
            x_p = BS.eval_body_side_x(y_p, 0.256, include_wheel_flare=False) - 0.054
            f_seal_pts.append(Vector((side * x_p, y_p, 0.260)))
        z_a_base = BS.eval_z_belt(0.742)
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.260 * (1.0 - t) + z_a_base * t
            x_p = BS.eval_body_side_x(0.742, z_p, include_wheel_flare=False) - 0.050
            f_seal_pts.append(Vector((side * x_p, 0.742, z_p)))
        y_b_front = S.Y_B_PILLAR + 0.050
        for k in range(1, 17):
            t = k / 16.0
            y_p = 0.742 * (1.0 - t) + y_b_front * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            f_seal_pts.append(Vector((side * (xr - 0.036), y_p, max(BS.eval_z_belt(y_p), zr - 0.021))))
        _, zr_bf, _ = BS.eval_greenhouse_rail(y_b_front)
        for k in range(1, 8):
            t = k / 7.0
            z_p = (zr_bf - 0.021) * (1.0 - t) + 0.898 * t
            x_p = BS.eval_greenhouse_side_x(y_b_front, z_p) - 0.036
            f_seal_pts.append(Vector((side * x_p, y_b_front, z_p)))
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.898 * (1.0 - t) + 0.260 * t
            x_p = BS.eval_body_side_x(S.Y_B_PILLAR + 0.066, z_p, include_wheel_flare=False) - 0.054
            f_seal_pts.append(Vector((side * x_p, S.Y_B_PILLAR + 0.066, z_p)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_seal_pts,
                                           radius=0.0065, segments=8, samples=len(f_seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        r_seal_pts = []
        y_b_rear = S.Y_B_PILLAR - 0.050
        for k in range(7):
            t = k / 6.0
            z_p = 0.260 * (1.0 - t) + 0.898 * t
            x_p = BS.eval_body_side_x(S.Y_B_PILLAR - 0.066, z_p, include_wheel_flare=False) - 0.054
            r_seal_pts.append(Vector((side * x_p, S.Y_B_PILLAR - 0.066, z_p)))
        _, zr_br, _ = BS.eval_greenhouse_rail(y_b_rear)
        for k in range(1, 8):
            t = k / 7.0
            z_p = 0.898 * (1.0 - t) + (zr_br - 0.021) * t
            x_p = BS.eval_greenhouse_side_x(y_b_rear, z_p) - 0.036
            r_seal_pts.append(Vector((side * x_p, y_b_rear, z_p)))
        for k in range(1, 13):
            t = k / 12.0
            y_p = y_b_rear * (1.0 - t) + (-0.855) * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            r_seal_pts.append(Vector((side * (xr - 0.036), y_p, zr - 0.021)))
        for k in range(1, 13):
            tz = 1.0 - k / 12.0
            y_p = BS.eval_c_pillar_kink_y(tz)
            z_p = (BS.eval_z_belt(y_p) + 0.002) * (1.0 - tz) + (zr_fc_top - 0.020) * tz
            x_p = BS.eval_greenhouse_side_x(y_p, z_p) - 0.034
            r_seal_pts.append(Vector((side * x_p, y_p, z_p)))
        for k in range(1, 6):
            t_v = k / 5.0
            z_j = BS.eval_z_belt(S.Y_DOOR_R_REAR) * (1.0 - t_v) + 0.675 * t_v
            x_j = BS.eval_body_side_x(S.Y_DOOR_R_REAR, z_j, include_wheel_flare=False) - 0.054
            r_seal_pts.append(Vector((side * x_j, S.Y_DOOR_R_REAR, z_j)))
        for k in range(1, 11):
            ang = math.radians(67.0 - 62.0 * k / 10.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = max(0.260, min(0.922, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
            x_j = BS.eval_body_side_x(y_j, z_j, include_wheel_flare=False) - 0.054
            r_seal_pts.append(Vector((side * x_j, y_j, z_j)))
        y_arch_bot = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(math.radians(5.0))
        for k in range(1, 8):
            t = k / 7.0
            y_p = y_arch_bot * (1.0 - t) + (S.Y_B_PILLAR - 0.066) * t
            x_p = BS.eval_body_side_x(y_p, 0.256, include_wheel_flare=False) - 0.054
            r_seal_pts.append(Vector((side * x_p, y_p, 0.260)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Rear_{tag}", r_seal_pts,
                                           radius=0.0065, segments=8, samples=len(r_seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Ответные скобы замков дверей
        for (ys, zs, dtag) in [(S.Y_B_PILLAR + 0.052, 0.655, "Front"), (-1.015, 0.680, "Rear")]:
            x_st = BS.eval_body_side_x(ys, zs, include_wheel_flare=False) - 0.036
            objs.append(make_box(f"Door_Striker_Plate_{dtag}_{tag}", size=(0.008, 0.044, 0.066),
                                 location=(side * x_st, ys, zs), bevel=0.002,
                                 mat_name="machined_steel", col=col, parent=parent))
            objs.append(make_box(f"Door_Striker_Loop_{dtag}_{tag}", size=(0.022, 0.010, 0.026),
                                 location=(side * (x_st + 0.012), ys, zs), bevel=0.003,
                                 mat_name="chrome", col=col, parent=parent))

    # 3. Водосточный жёлоб багажника + уплотнитель строго ВНУТРИ контура крышки и треугольных фонарей (0 выступов!)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_gut = []
        for iy in range(12):
            ty = iy / 11.0
            y_g = -1.598 * (1.0 - ty) + (-2.135) * ty
            z_deck = BS.eval_z_belt(y_g) - 0.022
            x_out = BS.eval_x_belt(y_g) - 0.018
            x_in = 0.560
            g_gut.append([
                Vector((side * x_out, y_g, z_deck - 0.002)),
                Vector((side * (x_in + 0.050), y_g, z_deck - 0.024)),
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
            z_g = 0.562 * (1.0 - tz) + 0.896 * tz
            x_tl = BS.eval_taillight_w202_in_x(z_g)
            x_fl = x_tl - 0.030
            y_base = BS.eval_rear_face_y(x_fl, z_g) + 0.052
            g_vgut.append([
                Vector((side * (x_tl + 0.006), y_base + 0.018, z_g)),
                Vector((side * (x_fl + 0.012), y_base + 0.016, z_g)),
                Vector((side * x_fl,           y_base,         z_g)),
                Vector((side * (x_fl - 0.016), y_base + 0.022, z_g)),
            ])
        objs.append(create_mesh_object(f"Trunk_RearSide_FlangeWall_{tag}", build_grid_bmesh(g_vgut),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

    g_fgut = []
    for ix in range(12):
        x_g = -0.565 + 1.130 * ix / 11.0
        z_fg = BS.eval_roof_z(x_g, -1.598) - 0.022
        g_fgut.append([
            Vector((x_g, -1.588, z_fg + 0.002)),
            Vector((x_g, -1.602, z_fg - 0.022)),
            Vector((x_g, -1.618, z_fg - 0.022)),
            Vector((x_g, -1.624, z_fg)),
            Vector((x_g, -1.636, z_fg - 0.024)),
        ])
    objs.append(create_mesh_object("Trunk_Front_GutterChannel", build_grid_bmesh(g_fgut),
                                   mat_name="paint_white_inner", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    t_gutter_pts = []
    for k in range(11):
        x_g = -0.560 + 1.120 * k / 10.0
        z_fg = BS.eval_roof_z(x_g, -1.598) - 0.022
        t_gutter_pts.append(Vector((x_g, -1.624, z_fg + 0.002)))
    for k in range(1, 10):
        t = k / 9.0
        y_g = -1.624 * (1.0 - t) + (-2.125) * t
        t_gutter_pts.append(Vector((0.560, y_g, BS.eval_z_belt(y_g) - 0.020)))
    for k in range(1, 8):
        t = k / 7.0
        z_g = 0.896 * (1.0 - t) + 0.568 * t
        x_fl = BS.eval_taillight_w202_in_x(z_g) - 0.030
        t_gutter_pts.append(Vector((x_fl, BS.eval_rear_face_y(x_fl, z_g) + 0.050, z_g)))
    x_bot_fl = BS.eval_taillight_w202_in_x(0.568) - 0.030
    for k in range(1, 11):
        x_g = x_bot_fl - 2.0 * x_bot_fl * k / 10.0
        t_gutter_pts.append(Vector((x_g, BS.eval_rear_face_y(x_g, 0.568) + 0.050, 0.568)))
    for k in range(1, 8):
        t = k / 7.0
        z_g = 0.568 * (1.0 - t) + 0.896 * t
        x_fl = BS.eval_taillight_w202_in_x(z_g) - 0.030
        t_gutter_pts.append(Vector((-x_fl, BS.eval_rear_face_y(x_fl, z_g) + 0.050, z_g)))
    for k in range(1, 9):
        t = k / 9.0
        y_g = -2.125 * (1.0 - t) + (-1.624) * t
        t_gutter_pts.append(Vector((-0.560, y_g, BS.eval_z_belt(y_g) - 0.020)))
    objs.append(make_tube_along_points("Trunk_Opening_Seal", t_gutter_pts, radius=0.0068,
                                       segments=8, samples=len(t_gutter_pts), closed=True,
                                       mat_name="rubber_black", col=col, parent=parent))

    objs.append(make_box("Trunk_Rear_Valance_Panel", size=(1.08, 0.048, 0.25),
                         location=(0.0, -2.230, 0.420), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    # Конформная изогнутая накладка порога багажника строго ВНУТРИ контура закрытой крышки багажника (0 выступов!)
    g_tsill = []
    for ix in range(15):
        tx = -1.0 + 2.0 * ix / 14.0
        xx = tx * 0.515
        y_r_s = BS.eval_rear_face_y(xx, 0.556) + 0.038
        g_tsill.append([
            Vector((xx, y_r_s,         0.544)),
            Vector((xx, y_r_s,         0.562)),
            Vector((xx, y_r_s + 0.064, 0.562)),
            Vector((xx, y_r_s + 0.064, 0.544)),
        ])
    objs.append(create_mesh_object("Trunk_Sill_Trim_Black", build_grid_bmesh(g_tsill, closed_v=True),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))
    objs.append(make_box("Trunk_Lock_Striker", size=(0.042, 0.018, 0.026),
                         location=(0.0, -2.236, 0.574), bevel=0.003,
                         mat_name="machined_steel", col=col, parent=parent))

    # 4. Прямоугольно-скруглённый лючок бензобака W202 на правом заднем крыле (фото 02 и 03!)
    y_fuel, z_fuel = -1.705, 0.775
    x_fuel = BS.eval_body_side_x(y_fuel, z_fuel, include_wheel_flare=False) + 0.002
    objs.append(make_box("Fuel_Filler_Flap_R", size=(0.008, 0.160, 0.132),
                         location=(x_fuel, y_fuel, z_fuel), bevel=0.012,
                         mat_name="paint_polar_white", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Pocket_R", radius=0.058, depth=0.064, segments=24,
                              axis="X", location=(x_fuel - 0.036, y_fuel, z_fuel),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Cap_Diesel", radius=0.028, depth=0.032, segments=20,
                              axis="X", location=(x_fuel - 0.028, y_fuel, z_fuel), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=parent))

    return objs


def _build_side_door(side, is_front, col, root_parent):
    """
    Дверь Mercedes-Benz W202 (FL, FR, RL, RR):
    - Class-A наружная панель Polarweiß (149) + внутренний каркас Door_Inner_MetalFrame на -side*0.068
      с flange_depth=0.012 (0 mm BVH!);
    - Оконная рама с точными нормалями ny_in, nz_in = (-tz_t/ln, ty_t/ln) и глянцевой чёрной стойкой B;
    - Классические белые боковые молдинги Mopf 1997 с тонкой хром-линией, чёрные горизонтальные ручки W202
      (1-в-1 с фото 02 и 03!), фирменные зеркала W202 в цвет кузова;
    - Полностью БЕЗ СТЁКОЛ (чистые проёмы с резиновыми направляющими!);
    - Крупная конформная надпись 'DriveSim.org' на обеих передних дверях!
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
            z_b_est = 0.258 + tz * (0.922 - 0.258)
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

    bm_out = build_grid_bmesh(grid_outer, flange_depth=0.024, flange_dir=(-side, 0, 0))
    outer_obj = create_mesh_object(f"{d_name}_Outer_Skin", bm_out, mat_name="paint_polar_white",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=50.0)
    add_subsurf(outer_obj, levels=1, render_levels=1)
    objs.append(outer_obj)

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

    # Отдельный внутренний силовой щит двери Door_Inner_MetalFrame на -side*0.068 с flange_depth=0.012 (0 mm BVH!)
    g_car = [[Vector((grid_inner[iz][iy].x + side * 0.002, grid_inner[iz][iy].y, grid_inner[iz][iy].z))
              for iy in range(2, ny - 2)] for iz in range(2, nz - 2)]
    objs.append(create_mesh_object(f"{d_name}_Inner_MetalFrame",
                                   build_grid_bmesh(g_car, flange_depth=0.012, flange_dir=(side, 0, 0)),
                                   mat_name="cast_aluminum", col=col, parent=piv_emp, smooth=True))

    # Брус безопасности двери
    y_mid_f = y_f - 0.012
    y_mid_r = (y_r + 0.012) if is_front else -0.955
    x_beam = side * (BS.eval_body_side_x(0.5 * (y_mid_f + y_mid_r), 0.50) - 0.040)
    objs.append(make_tube_along_points(
        f"{d_name}_Side_Impact_Beam",
        [Vector((x_beam, y_mid_f, 0.52)) - pv, Vector((x_beam, y_mid_r, 0.48)) - pv],
        radius=0.015, segments=12, samples=8, mat_name="forged_steel", col=col, parent=piv_emp
    ))

    # 2. МОНОЛИТНАЯ П-ОБРАЗНАЯ ОКОННАЯ РАМА ДВЕРИ W202 С ТОЧНЫМИ НОРМАЛЯМИ ny_in, nz_in = (-tz_t/ln, ty_t/ln)!
    def _eval_frame_z_out(yy):
        _, zr, _ = BS.eval_greenhouse_rail(yy)
        return zr - 0.019

    outer_yz, inner_yz, is_bpillar_seg = [], [], []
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
        for k in range(1, 11):
            t = k / 10.0
            outer_yz.append((y_b0, (z_b_top - 0.004) * (1.0 - t) + z_b_bot * t))
            inner_yz.append((y_b0 + 0.044, (z_b_top - 0.025) * (1.0 - t) + (z_b_bot + 0.006) * t))
            is_bpillar_seg.append(True)
    else:
        y_b0 = y_f - 0.003
        y_c_top = -0.850
        z_b_bot = BS.eval_z_belt(y_b0) + 0.006
        z_b_top = _eval_frame_z_out(y_b0)
        z_c_top = _eval_frame_z_out(y_c_top)
        for k in range(10):
            t = k / 10.0
            outer_yz.append((y_b0, z_b_bot * (1.0 - t) + (z_b_top - 0.004) * t))
            inner_yz.append((y_b0 - 0.042, (z_b_bot + 0.006) * (1.0 - t) + (z_b_top - 0.025) * t))
            is_bpillar_seg.append(True)
        n_roof, n_c = 14, 16
        raw_out = []
        for k in range(n_roof):
            t = k / (n_roof - 1)
            yy = y_b0 * (1.0 - t) + y_c_top * t
            raw_out.append((yy, _eval_frame_z_out(yy)))
        for k in range(1, n_c + 1):
            tz = 1.0 - k / n_c
            yy = BS.eval_c_pillar_kink_y(tz) + 0.005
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
    wf_o.data.materials.append(get_material("paint_polar_white"))
    wf_o.data.materials.append(get_material("gloss_black"))
    col.objects.link(wf_o)
    wf_o.parent = piv_emp
    es_wf = wf_o.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es_wf.split_angle = math.radians(42.0)
    objs.append(wf_o)

    # Чёрный резиновый жёлоб-уплотнитель проёма окна (полностью БЕЗ СТЁКОЛ!)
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

    # Нижний подоконный резиновый уплотнитель + тонкий хром-кант подоконной линии W202
    y_sill_f = y_f - 0.004
    y_sill_r = (y_r + 0.003) if is_front else (BS.eval_c_pillar_kink_y(0.0) + 0.004)
    g_bsl = []
    for k in range(16):
        t = k / 15.0
        yy = y_sill_f * (1.0 - t) + y_sill_r * t
        zb = BS.eval_z_belt(yy)
        xb = BS.eval_x_belt(yy)
        g_bsl.append([
            Vector((side * (xb + 0.001), yy, zb + 0.001)) - pv,
            Vector((side * (xb + 0.001), yy, zb + 0.015)) - pv,
            Vector((side * (xb - 0.024), yy, zb + 0.015)) - pv,
            Vector((side * (xb - 0.024), yy, zb + 0.001)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Belt_RubberSeal", build_grid_bmesh(g_bsl, closed_v=True),
                                   mat_name="rubber_black", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=42.0))

    # Вертикальная чёрная стойка задней форточки W202 (как на фото 02 и 03!)
    if not is_front:
        y_div = -0.945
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

    # 3. Крупная конформная надпись "DriveSim.org" на ОБЕИХ ПЕРЕДНИХ ДВЕРЯХ!
    if is_front:
        nu_d, nv_d = 18, 6
        u_vals_fd = [k / (nu_d - 1) for k in range(nu_d)]
        v_vals_fd = [k / (nv_d - 1) for k in range(nv_d)]
        g_dec_fd = []
        for v in v_vals_fd:
            zz = 0.515 + v * (0.710 - 0.515)
            row = []
            for u in u_vals_fd:
                yy = (0.68 - u * 0.76) if side < 0 else (-0.08 + u * 0.76)
                xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0024
                row.append(Vector((side * xx, yy, zz)) - pv)
            g_dec_fd.append(row)
        objs.append(_make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec_fd, u_vals_fd, v_vals_fd,
                                          "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 4. Белый защитный боковой молдинг W202 Mopf (1-в-1 с фото 02 и 03!) + тонкая чёрная нижняя кромка двери
    y_m_start = y_f - 0.008
    y_m_end = (y_r + 0.008) if is_front else -0.945
    for specs_m, mat_nm, suf in [
        ([(0.436, 0.002), (0.440, 0.012), (0.478, 0.012), (0.482, 0.002)], "paint_polar_white", "Mopf_SideMolding"),
        ([(0.479, 0.004), (0.480, 0.0135), (0.484, 0.0135), (0.485, 0.004)], "chrome",          "Molding_AccentLine"),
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

    # 5. Классические чёрные горизонтальные ручки дверей Mercedes-Benz W202 (строго по фото 02 и 03!)
    y_h = -0.045 if is_front else -0.890
    z_h = 0.772 if is_front else 0.788
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    objs.append(make_box(f"{d_name}_Handle_BaseGasket", size=(0.010, 0.172, 0.036),
                         location=Vector((side * (x_h + 0.001), y_h, z_h)) - pv, bevel=0.008,
                         mat_name="rubber_black", col=col, parent=piv_emp))
    g_hdl = []
    h_profile_y = [0.072, 0.056, 0.022, -0.020, -0.052, -0.068]
    h_profile_x = [0.000, 0.024, 0.030,  0.030,  0.022,  0.000]
    sec_xz = [(-0.006, -0.012), (0.006, -0.012), (0.006, 0.012), (-0.006, 0.012)]
    for iy_h in range(len(h_profile_y)):
        yy = y_h + h_profile_y[iy_h]
        xx_c = BS.eval_body_side_x(yy, z_h, include_wheel_flare=False) + h_profile_x[iy_h]
        g_hdl.append([Vector((side * (xx_c + sx), yy, z_h + sz)) - pv for (sx, sz) in sec_xz])
    hdl_o = create_mesh_object(f"{d_name}_Exterior_Handle", build_grid_bmesh(g_hdl, closed_v=True),
                               mat_name="trim_black_matte", col=col, parent=piv_emp, smooth=True)
    add_subsurf(hdl_o, 1, 2)
    objs.append(hdl_o)
    if is_front:
        objs.append(make_cylinder(f"{d_name}_IR_KeyCylinder", radius=0.0055, depth=0.008, segments=16,
                                  axis="X", location=Vector((side * (x_h + 0.010), y_h - 0.070, z_h)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))

    # 6. Прямоугольно-скруглённые боковые зеркала W202 в цвет кузова Polarweiß (149) (фото 02 и 03!)
    if is_front:
        y_mir = 0.648
        z_mir = 0.908
        x_mir_base = BS.eval_greenhouse_side_x(y_mir, z_mir)
        objs.append(make_box(f"{d_name}_Mirror_Sail", size=(0.022, 0.112, 0.084),
                             location=Vector((side * (x_mir_base - 0.004), y_mir + 0.008, z_mir - 0.010)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"{d_name}_Mirror_Arm", size=(0.056, 0.044, 0.026),
                             location=Vector((side * (x_mir_base + 0.026), y_mir - 0.012, z_mir - 0.008)) - pv,
                             bevel=0.006, mat_name="paint_polar_white", col=col, parent=piv_emp))
        mir_loc = Vector((side * (x_mir_base + 0.108), y_mir - 0.024, z_mir + 0.008)) - pv
        g_mir = []
        n_ring = 28
        rings = [
            ( 0.054, 0.008, 0.006), ( 0.044, 0.052, 0.036), ( 0.022, 0.078, 0.048),
            (-0.002, 0.086, 0.052), (-0.024, 0.086, 0.051), (-0.028, 0.082, 0.049),
            (-0.027, 0.076, 0.044), (-0.016, 0.072, 0.041), (-0.014, 0.005, 0.004),
        ]
        for yy, rx, rz in rings:
            row = []
            for k in range(n_ring):
                a = 2.0 * math.pi * k / n_ring
                ca, sa = math.cos(a), math.sin(a)
                sx = math.copysign(abs(ca) ** 0.62, ca) * rx
                sz = math.copysign(abs(sa) ** 0.62, sa) * rz
                row.append(Vector((sx, yy, sz)))
            g_mir.append(row)
        mir_o = create_mesh_object(f"{d_name}_Mirror_Housing", build_grid_bmesh(g_mir, closed_v=True),
                                   mat_name="paint_polar_white", col=col, parent=piv_emp,
                                   smooth=True, location=mir_loc, rotation=(0.0, 0.0, side * 0.12))
        add_subsurf(mir_o, 1, 2)
        objs.append(mir_o)

        def _make_superellipse_plate(pname, rx_p, rz_p, y_front, y_back, mat_nm):
            g_pl = []
            for yy, sc in [(y_front, 0.05), (y_front, 1.0), (y_back, 1.0), (y_back, 0.05)]:
                row = []
                for k in range(n_ring):
                    a = 2.0 * math.pi * k / n_ring
                    ca, sa = math.cos(a), math.sin(a)
                    sx = math.copysign(abs(ca) ** 0.62, ca) * rx_p * sc
                    sz = math.copysign(abs(sa) ** 0.62, sa) * rz_p * sc
                    row.append(Vector((sx, yy, sz)))
                g_pl.append(row)
            return create_mesh_object(pname, build_grid_bmesh(g_pl, closed_v=True),
                                      mat_name=mat_nm, col=col, parent=piv_emp,
                                      smooth=True, edge_split_deg=40.0,
                                      location=mir_loc, rotation=(0.0, 0.0, side * 0.12))

        objs.append(_make_superellipse_plate(f"{d_name}_Mirror_FrameInner", 0.068, 0.037, -0.0215, -0.0245, "trim_black_matte"))
        objs.append(_make_superellipse_plate(f"{d_name}_Mirror_Glass",      0.064, 0.035, -0.0248, -0.0268, "mirror_chrome"))

    # 7. Кованые петли, резиновая гофра проводки, ограничитель и замок двери
    for hz in [0.400, 0.715]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.048, 0.042, 0.056),
                             location=Vector((side * 0.798, y_f - 0.004, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.006, depth=0.062,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.808, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.015, depth=0.075, segments=14,
                              axis="Y", location=Vector((side * 0.782, y_f + 0.015, 0.615)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Check_Strap", size=(0.018, 0.085, 0.022),
                         location=Vector((side * 0.795, y_f + 0.022, 0.548)) - pv, bevel=0.003,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    y_latch = (y_r + 0.012) if is_front else -1.015
    z_latch = 0.655 if is_front else 0.680
    x_latch = BS.eval_body_side_x(y_latch, z_latch, include_wheel_flare=False) - 0.035
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.026, 0.018, 0.085),
                         location=Vector((side * x_latch, y_latch, z_latch)) - pv, bevel=0.003,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_hood_with_mb_grille_and_star(col, root_parent):
    """
    Длинный строгий капот Mercedes-Benz W202 (Polarweiß 149) со ВСТРОЕННОЙ хромированной решёткой радиатора
    и СТОЯЩЕЙ НА НОЖКЕ 3D трёхлучевой звездой Mercedes (поднимаются вместе с капотом — 100% аутентично!):
    - Class-A панель капота с 2 характерными продольными рёбрами к трапециевидной решётке;
    - Классическая трапециевидная хромированная решётка Mercedes-Benz: широкая хром-рамка +
      центральная вертикальная хром-стойка + 6 горизонтальных хром/тёмно-серых планок + подложка;
    - Стоящая 3D трёхлучевая звезда в кольце: синяя розетка (врезана в капот!) -> хромированный шарнир ->
      вертикальная ножка -> хромированное кольцо + огранённая 3D звезда (0 mm BVH — 0 floating!);
    - Крупная конформная надпись 'DriveSim.org' на капоте;
    - Внутренний каркас жёсткости, шумоизоляция, замок, петли и 2 газовых упора!
    """
    pv = Vector(S.PIVOT_HOOD)
    piv_emp = make_empty("Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=root_parent, size=0.14)
    objs = []

    nx, ny = 28, 24
    y_start = S.Y_COWL + 0.032     # +0.807
    y_end = S.Y_GRILLE_TOP         # +2.092

    # 1. Наружная панель капота Polarweiß (149) — ШИРОКО накрывает ОБЕ фары и решётку вплоть до передних крыльев!
    grid_h = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            # Передняя кромка капота W202 точно повторяет огибающую фар и решётки радиатора (0 щелей над фарами!)
            x_est = u * 0.680
            y_front_u = min(y_end, BS.eval_front_face_y(x_est, 0.715) + 0.006)
            y = y_start + (y_front_u - y_start) * ty
            x_lim = BS.eval_hood_seam_x(y)
            x = u * x_lim
            row.append(Vector((x, y, BS.eval_hood_z(x, y))) - pv)
        grid_h.append(row)

    bm_h = build_grid_bmesh(grid_h, flange_depth=0.020, flange_dir=(0, 0, -1))
    hood_obj = create_mesh_object("Hood_Outer_Skin", bm_h, mat_name="paint_polar_white",
                                  col=col, parent=piv_emp, smooth=True, edge_split_deg=50.0)
    add_subsurf(hood_obj, levels=1, render_levels=1)
    objs.append(hood_obj)

    # 2. ВСТРОЕННАЯ В КАПОТ КЛАССИЧЕСКАЯ ХРОМИРОВАННАЯ РЕШЁТКА РАДИАТОРА MERCEDES-BENZ W202 (фото 02 и 04!)
    z_gb, z_gt = 0.562, 0.720
    # Белая окрашенная передняя кромка-воротник капота, плавно огибающая решётку радиатора по бокам и сверху!
    for side, tag in [(-1, "L"), (1, "R")]:
        g_col = []
        for iz in range(8):
            tz = iz / 7.0
            zz = z_gb * (1.0 - tz) + (z_gt + 0.008) * tz
            xg_in = BS.eval_grille_half_x(zz) - 0.004
            xg_out = xg_in + 0.022
            y_f = BS.eval_front_face_y(xg_in, zz) + 0.004
            g_col.append([
                Vector((side * xg_in,  y_f,          zz)) - pv,
                Vector((side * xg_out, y_f - 0.006,  zz)) - pv,
                Vector((side * xg_out, y_f - 0.036,  zz)) - pv,
                Vector((side * xg_in,  y_f - 0.036,  zz)) - pv,
            ])
        objs.append(create_mesh_object(f"Hood_Grille_SideSurround_{tag}", build_grid_bmesh(g_col, closed_v=True),
                                       mat_name="paint_polar_white", col=col, parent=piv_emp, smooth=True))

    # Глубокая тёмно-серая графитовая подложка решётки (0 просветов!)
    g_gbk = []
    for iz in range(6):
        zz = (z_gb + 0.004) + (z_gt - z_gb - 0.008) * iz / 5.0
        hw = BS.eval_grille_half_x(zz) - 0.004
        g_gbk.append([Vector((-hw + 2.0 * hw * ix / 11.0,
                              BS.eval_front_face_y(-hw + 2.0 * hw * ix / 11.0, zz) - 0.034, zz)) - pv
                      for ix in range(12)])
    objs.append(create_mesh_object("MB_Grille_Backing", build_grid_bmesh(g_gbk),
                                   mat_name="grille_grey_mopf", col=col, parent=piv_emp, smooth=False))

    # Замкнутая трапециевидная полированная хромированная рамка решётки Mercedes-Benz (широкий благородный профиль!)
    frame_pts = []
    # Верхняя дуга (слева направо, чуть закруглённые углы трапеции!)
    for k in range(13):
        u = -1.0 + 2.0 * k / 12.0
        hw = BS.eval_grille_half_x(z_gt)
        xx = u * hw
        zz = z_gt + 0.005 * (1.0 - u * u)
        frame_pts.append(Vector((xx, BS.eval_front_face_y(xx, zz) + 0.011, zz)) - pv)
    # Правая наклонная стенка (сверху вниз)
    for k in range(1, 9):
        t = k / 8.0
        zz = z_gt * (1.0 - t) + z_gb * t
        xx = BS.eval_grille_half_x(zz)
        frame_pts.append(Vector((xx, BS.eval_front_face_y(xx, zz) + 0.011, zz)) - pv)
    # Нижняя планка (справа налево)
    for k in range(1, 13):
        u = 1.0 - 2.0 * k / 12.0
        hw = BS.eval_grille_half_x(z_gb)
        xx = u * hw
        frame_pts.append(Vector((xx, BS.eval_front_face_y(xx, z_gb) + 0.011, z_gb)) - pv)
    # Левая наклонная стенка (снизу вверх)
    for k in range(1, 8):
        t = k / 8.0
        zz = z_gb * (1.0 - t) + z_gt * t
        xx = -BS.eval_grille_half_x(zz)
        frame_pts.append(Vector((xx, BS.eval_front_face_y(xx, zz) + 0.011, zz)) - pv)
    objs.append(make_tube_along_points("MB_Grille_ChromeFrame", frame_pts, radius=0.0115,
                                       segments=14, samples=len(frame_pts), closed=True,
                                       mat_name="chrome", col=col, parent=piv_emp))

    # Центральная вертикальная хромированная стойка решётки Mercedes-Benz (1-в-1 с фото 02 и 04!)
    c_bar_pts = [Vector((0.0, BS.eval_front_face_y(0.0, z_gb + (z_gt - z_gb) * k / 7.0) + 0.011,
                         z_gb + (z_gt - z_gb) * k / 7.0)) - pv for k in range(8)]
    objs.append(make_tube_along_points("MB_Grille_CenterChromeBar", c_bar_pts, radius=0.0068,
                                       segments=10, samples=10, mat_name="chrome", col=col, parent=piv_emp))
    # Глубокая вертикальная перегородка за центральной стойкой (соединяет рамку и подложку!)
    g_cdiv = []
    for dx_d, dy_d in [(-0.004, -0.036), (-0.004, 0.006), (0.004, 0.006), (0.004, -0.036)]:
        g_cdiv.append([Vector((dx_d, BS.eval_front_face_y(0.0, z_gb + (z_gt - z_gb) * k / 5.0) + dy_d,
                               z_gb + (z_gt - z_gb) * k / 5.0)) - pv for k in range(6)])
    objs.append(create_mesh_object("MB_Grille_CenterDivider", build_grid_bmesh(g_cdiv, closed_u=True),
                                   mat_name="grille_grey_mopf", col=col, parent=piv_emp, smooth=False))

    # 6 ГОРИЗОНТАЛЬНЫХ ЛАМЕЛЕЙ РЕШЁТКИ MERCEDES (графитовый корпус + блестящий тонкий хромовый кант спереди!)
    n_slats = 6
    for isl in range(n_slats):
        frac = (isl + 1.0) / (n_slats + 1.0)
        zs = z_gb + (z_gt - z_gb) * frac
        hw = BS.eval_grille_half_x(zs) - 0.002
        # Графитовая глубокая лопасть
        g_sl = []
        for dz_s, dy_s in [(-0.0042, -0.035), (-0.0042, 0.004), (0.0042, 0.004), (0.0042, -0.035)]:
            g_sl.append([Vector((-hw + 2.0 * hw * ix / 11.0,
                                 BS.eval_front_face_y(-hw + 2.0 * hw * ix / 11.0, zs) + dy_s, zs + dz_s)) - pv
                         for ix in range(12)])
        objs.append(create_mesh_object(f"MB_Grille_SlatGrey_{isl+1}", build_grid_bmesh(g_sl, closed_u=True),
                                       mat_name="grille_grey_mopf", col=col, parent=piv_emp, smooth=False))
        # Хромированная передняя накладка-полоска каждой планки!
        ch_pts = [Vector((-hw + 2.0 * hw * ix / 11.0,
                          BS.eval_front_face_y(-hw + 2.0 * hw * ix / 11.0, zs) + 0.0075, zs)) - pv
                  for ix in range(12)]
        objs.append(make_tube_along_points(f"MB_Grille_SlatChrome_{isl+1}", ch_pts, radius=0.0028,
                                           segments=8, samples=12, mat_name="chrome", col=col, parent=piv_emp))

    # 3. КУЛЬТОВАЯ СТОЯЩАЯ НА НОЖКЕ 3D ТРЁХЛУЧЕВАЯ ЗВЕЗДА MERCEDES НА КАПОТЕ (0 mm BVH — всё физически сочленено!)
    y_star = 2.028
    z_hood_s = BS.eval_hood_z(0.0, y_star)
    dz_dy = (BS.eval_hood_z(0.0, y_star + 0.03) - BS.eval_hood_z(0.0, y_star - 0.03)) / 0.06
    tilt_hood = math.atan(dz_dy)

    # 3.1 Круглое хромированное основание + сине-хромированная эмалевая розетка (врезана в капот на 4 мм!)
    objs.append(make_cylinder("Hood_MB_Star_BaseChrome", radius=0.0225, depth=0.010, segments=28,
                              axis="Z", location=Vector((0.0, y_star, z_hood_s + 0.001)) - pv,
                              rotation=(tilt_hood, 0.0, 0.0), bevel=0.002,
                              mat_name="chrome", col=col, parent=piv_emp))
    ros_d = make_cylinder("Hood_MB_Star_BlueRosette", radius=0.0195, depth=0.004, segments=28,
                          axis="Z", location=Vector((0.0, y_star, z_hood_s + 0.0055)) - pv,
                          rotation=(tilt_hood, 0.0, 0.0), mat_name="mb_rosette_blue", col=col, parent=piv_emp)
    assign_planar_uv(ros_d.data, axis="Z")
    objs.append(ros_d)
    # 3.2 Сферический хромированный постамент-шарнир + вертикальная ножка-стебель (уверенно стыкует розетку и кольцо!)
    objs.append(make_cylinder("Hood_MB_Star_PedestalBoss", radius=0.0075, r_top=0.0050, depth=0.014, segments=18,
                              axis="Z", location=Vector((0.0, y_star, z_hood_s + 0.012)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_MB_Star_Stem", radius=0.0036, depth=0.024, segments=16,
                              axis="Z", location=Vector((0.0, y_star, z_hood_s + 0.026)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    # 3.3 Вертикальное хромированное кольцо (R=0.037) + огранённая 3D трёхлучевая звезда Mercedes (центр на z_hood_s+0.068 ->
    #     низ кольца на z_hood_s+0.031 пересекает вершину ножки z_hood_s+0.038 на 7 мм -> 100% монолит, 0 floating!)
    _, st_objs = build_mb_star_3d(
        "Hood_MB_StandingStar", radius=0.037, thickness=0.0065, axis="Y",
        location=Vector((0.0, y_star, z_hood_s + 0.068)) - pv,
        rotation=(0.0, 0.0, 0.0), with_ring=True, ring_ratio=0.125,
        col=col, parent=piv_emp, mat_name="chrome"
    )
    objs.extend(st_objs)

    # 4. Крупная конформная виниловая надпись "DriveSim.org" на капоте позади стоящей звезды Mercedes!
    nu_hd, nv_hd = 18, 8
    u_vals_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_vals_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec_hd = []
    for v in v_vals_hd:
        yy = 1.940 - v * (1.940 - 1.690)
        row = []
        for u in u_vals_hd:
            xx = 0.34 - u * 0.68
            zz = BS.eval_hood_z(xx, yy) + 0.0028
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec_hd.append(row)
    objs.append(_make_conformal_decal("Hood_Decal_DriveSim", g_dec_hd, u_vals_hd, v_vals_hd,
                                      "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 5. Внутренний каркас жёсткости + шумоизоляция капота + петли + замок + 2 газовых упора!
    grid_hi = []
    for iy in range(14):
        ty = iy / 13.0
        y = (y_start + 0.03) + (y_end - y_start - 0.06) * ty
        x_lim = (BS.eval_x_belt(y) - 0.105) * (1.0 - 0.32 * max(0.0, (y - 1.92) / 0.16) ** 1.5)
        row = []
        for ix in range(16):
            u = -1.0 + 2.0 * ix / 15.0
            x = u * x_lim
            z = BS.eval_hood_z(x, y) - 0.022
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
        y = 0.96 + (1.88 - 0.96) * iy / 7.0
        row = [Vector((-0.52 + 1.04 * ix / 9.0, y, BS.eval_hood_z(-0.52 + 1.04 * ix / 9.0, y) - 0.024)) - pv
               for ix in range(10)]
        g_ins.append(row)
    ins_obj = create_mesh_object("Hood_Insulation_Pad", build_grid_bmesh(g_ins),
                                 mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True)
    add_solidify(ins_obj, thickness=0.008, offset=-1.0)
    objs.append(ins_obj)

    # Центральный замок капота + петли + 2 форсунки омывателя + 2 газовых упора Mercedes!
    objs.append(make_box("Hood_Striker_Plate", size=(0.072, 0.040, 0.010),
                         location=Vector((0.0, 2.015, 0.722)) - pv, bevel=0.002,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_Striker_Pin", radius=0.0055, depth=0.036, segments=12,
                              axis="Z", location=Vector((0.0, 2.015, 0.700)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.018, 0.135, 0.032),
                             location=Vector((side * 0.680, 0.855, 0.878)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.022, 0.030, 0.014),
                             location=Vector((side * 0.32, 0.835, 0.902)) - pv, bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Hood_GasStrut_Body_{tag}", radius=0.0085, depth=0.24, segments=14,
                                  axis="Y", location=Vector((side * 0.655, 1.24, 0.808)) - pv,
                                  rotation=(-0.12, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Hood_GasStrut_Rod_{tag}", radius=0.0040, depth=0.20, segments=12,
                                  axis="Y", location=Vector((side * 0.655, 1.40, 0.808 - 0.16 * math.sin(0.12))) - pv,
                                  rotation=(-0.12, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))
        objs.append(make_box(f"Hood_GasStrut_Bracket_{tag}", size=(0.024, 0.034, 0.048),
                             location=Vector((side * 0.655, 1.12, 0.840)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_trunk_lid_w202(col, root_parent):
    """
    Культовая крышка багажника Mercedes-Benz W202 (1997 Mopf — строго по фото 03!):
    - Верхняя ровная дека + слегка наклонная задняя стенка, клиновидно сужающаяся книзу между
      треугольными фонарями (строго по BS.eval_taillight_w202_in_x(z)!);
    - Ниша под штутгартский номер S C2 097 (TÜV 00) в рамке DriveSim.org;
    - Хромированная 3D трёхлучевая звезда Mercedes в кольце по центру выше номера;
    - Культовая круглая чёрная кнопка-личинка замка багажника по центру НИЖЕ номера (1-в-1 с фото 03!);
    - Объёмный хромированный 3D-шильдик 'C 220 CDI' СЛЕВА на крышке багажника!
    - Внутренняя ворсовая обивка, аварийный треугольник, замок и петли «гусиная шея»!
    """
    pv = Vector(S.PIVOT_TRUNK)
    piv_emp = make_empty("Trunk_Lid_Pivot", location=S.PIVOT_TRUNK, col=col, parent=root_parent, size=0.14)
    objs = []

    nx = 28
    grid_t = []
    # Верхняя горизонтальная дека (Y = -1.602 .. -2.238, точно стыкуется с задней стенкой на Z=0.902!)
    for iy in range(11):
        ty = iy / 10.0
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x_lip = u * (BS.eval_taillight_w202_in_x(0.902) - S.PANEL_GAP)
            y_lip = BS.eval_rear_face_y(x_lip, 0.902)
            y = -1.602 * (1.0 - ty) + y_lip * ty
            x_lim = BS.eval_trunk_seam_x(y) * (1.0 - ty) + (BS.eval_taillight_w202_in_x(0.902) - S.PANEL_GAP) * ty
            x = u * x_lim
            z_d = BS.eval_trunk_z(x, max(y, -2.240)) * (1.0 - ty ** 3) + 0.902 * (ty ** 3)
            row.append(Vector((x, y, z_d)) - pv)
        grid_t.append(row)

    # Задняя стенка крышки багажника (Z = 0.902 .. 0.556), точно повторяет треугольный скос фонарей W202!
    for iz in range(1, 13):
        tz = iz / 12.0
        z = 0.902 * (1.0 - tz) + 0.556 * tz
        x_lim = BS.eval_taillight_w202_in_x(z) - S.PANEL_GAP
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            y = BS.eval_rear_face_y(x, z)
            # Чёткая прямоугольно-трапециевидная ниша под номер W202 (Z in [0.642 .. 0.796], |X| < 0.305)
            if 0.642 < z < 0.796:
                t_rec = (z - 0.642) / (0.796 - 0.642)
                x_rec_lim = 0.285 + 0.032 * t_rec
                if abs(x) < x_rec_lim:
                    edge_f = min(1.0, (x_rec_lim - abs(x)) / 0.022)
                    vert_f = min(1.0, min(z - 0.642, 0.796 - z) / 0.018)
                    y += 0.026 * edge_f * vert_f
            row.append(Vector((x, y, z)) - pv)
        grid_t.append(row)

    bm_t = build_grid_bmesh(grid_t, flange_depth=0.014, flange_dir=(0, 1, 0))
    trunk_obj = create_mesh_object("Trunk_Lid_Outer_Skin", bm_t, mat_name="paint_polar_white",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=None)
    add_subsurf(trunk_obj, levels=1, render_levels=2)
    objs.append(trunk_obj)

    # Внутренняя ворсовая обивка + аварийный треугольник Mercedes на крышке багажника!
    g_ti = []
    n_gt = len(grid_t)
    for ir_idx in range(1, n_gt - 1):
        row = grid_t[ir_idx]
        k_vert = max(0.0, min(1.0, (ir_idx - 8.5) / 3.0))
        dz_in = -0.030 * (1.0 - k_vert) - 0.014 * k_vert
        dy_in = 0.016 * (1.0 - k_vert) + 0.042 * k_vert
        g_ti.append([Vector((p.x * 0.94, p.y + dy_in, p.z + dz_in)) for p in row[2:-2:2]])
    objs.append(create_mesh_object("Trunk_Lid_Inner_Liner", build_grid_bmesh(g_ti),
                                   mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True))

    objs.append(make_box("Trunk_Warning_Triangle_MB", size=(0.42, 0.032, 0.034),
                         location=Vector((0.0, -1.96, 0.900)) - pv, bevel=0.005,
                         mat_name="badge_red", col=col, parent=piv_emp))
    objs.append(make_box("Trunk_Latch_Mechanism", size=(0.072, 0.040, 0.044),
                         location=Vector((0.0, -2.265, 0.585)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        hinge_pts = [
            Vector((side * 0.54, -1.62, 0.940)) - pv,
            Vector((side * 0.54, -1.78, 0.875)) - pv,
            Vector((side * 0.54, -1.94, 0.942)) - pv,
        ]
        objs.append(make_tube_along_points(f"Trunk_Gooseneck_Hinge_{tag}", hinge_pts,
                                           radius=0.011, segments=10, samples=14,
                                           mat_name="paint_white_inner", col=col, parent=piv_emp))

    # Планка подсветки номера над нишей
    y_bar_t = BS.eval_rear_face_y(0.0, 0.794) - 0.002
    objs.append(make_box("Trunk_Grip_Bar", size=(0.560, 0.024, 0.014),
                         location=Vector((0.0, y_bar_t, 0.794)) - pv, bevel=0.004,
                         mat_name="paint_polar_white", col=col, parent=piv_emp))
    for x_lp, ltag in [(-0.140, "L"), (0.140, "R")]:
        objs.append(make_box(f"Trunk_PlateLight_Lens_{ltag}", size=(0.056, 0.014, 0.006),
                             location=Vector((x_lp, y_bar_t + 0.005, 0.785)) - pv, bevel=0.001,
                             mat_name="glass_headlight", col=col, parent=piv_emp))

    # Задний штутгартский номер S C2 097 (TÜV 00) в рамке DriveSim.org
    z_pl_c = 0.716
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

    # КУЛЬТОВАЯ КРУГЛАЯ ЧЁРНАЯ КНОПКА-ЛИЧИНКА ЗАМКА БАГАЖНИКА W202 НИЖЕ НОМЕРА (1-в-1 с фото 03!)
    z_btn = 0.606
    y_btn = BS.eval_rear_face_y(0.0, z_btn) - 0.004
    objs.append(make_cylinder("Trunk_LockButton_Bezel", radius=0.019, depth=0.014, segments=24,
                              axis="Y", location=Vector((0.0, y_btn + 0.002, z_btn)) - pv,
                              rotation=(tilt_pl, 0.0, 0.0), bevel=0.002,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_cylinder("Trunk_LockButton_Core", radius=0.0135, depth=0.016, segments=22,
                              axis="Y", location=Vector((0.0, y_btn - 0.002, z_btn)) - pv,
                              rotation=(tilt_pl, 0.0, 0.0), bevel=0.002,
                              mat_name="gloss_black", col=col, parent=piv_emp))
    objs.append(make_box("Trunk_LockButton_KeySlot", size=(0.003, 0.006, 0.012),
                         location=Vector((0.0, y_btn - 0.009, z_btn)) - pv,
                         rotation=(tilt_pl, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))

    # Хромированная 3D трёхлучевая звезда Mercedes по центру крышки багажника (над номером, фото 03!)
    z_st = 0.858
    y_st = BS.eval_rear_face_y(0.0, z_st) - 0.003
    dy_st = BS.eval_rear_face_y(0.0, z_st + 0.04) - BS.eval_rear_face_y(0.0, z_st - 0.04)
    tilt_st = -math.atan2(dy_st, 0.08)
    _, tr_st_objs = build_mb_star_3d(
        "Trunk_MB_Star_3D", radius=0.044, thickness=0.0085, axis="Y",
        location=Vector((0.0, y_st, z_st)) - pv, rotation=(tilt_st, 0.0, 0.0),
        with_ring=True, ring_ratio=0.115, col=col, parent=piv_emp, mat_name="chrome"
    )
    objs.extend(tr_st_objs)

    # Объёмный хромированный 3D-шильдик "C 220 CDI" СЛЕВА на крышке багажника (как 'C 200' на фото 03!)
    def make_3d_badge(bname, text_str, x_w, z_w, mat_nm, size=0.028):
        y_c = BS.eval_rear_face_y(x_w, z_w)
        dy_dx = (BS.eval_rear_face_y(x_w + 0.04, z_w) - BS.eval_rear_face_y(x_w - 0.04, z_w)) / 0.08
        dy_dz = (BS.eval_rear_face_y(x_w, z_w + 0.04) - BS.eval_rear_face_y(x_w, z_w - 0.04)) / 0.08
        rot_z = math.atan(dy_dx)
        rot_x = math.pi / 2.0 + math.atan(dy_dz)
        fc = bpy.data.curves.new(bname + "_Curve", "FONT")
        fc.body = text_str
        fc.size = size
        fc.extrude = 0.0026
        fc.bevel_depth = 0.0005
        fc.align_x = "CENTER"
        fc.align_y = "CENTER"
        fo = bpy.data.objects.new(bname, fc)
        # Плотно врезана в крышку багажника (0 mm BVH — не висит в воздухе!)
        fo.location = Vector((x_w, y_c - 0.002, z_w)) - pv
        fo.rotation_euler = (rot_x, 0.0, rot_z)
        fo.data.materials.append(get_material(mat_nm))
        col.objects.link(fo)
        fo.parent = piv_emp
        return fo

    objs.append(make_3d_badge("Badge_C220CDI_3D", "C 220 CDI", -0.435, 0.834, "chrome", size=0.027))

    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает весь внешний кузов Mercedes-Benz W202 (Polarweiß 149) и все 6 открываемых панелей."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=1.885,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.001, is_front=True,
                             col=col_body, parent=root_parent)
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=-0.960,
                             y_rear_limit=-2.155, is_front=False,
                             col=col_body, parent=root_parent)
        # Белый овальный боковой повторитель поворотника W202 Mopf на переднем крыле (фото 02 и 03!)
        y_rep, z_rep = 0.905, 0.608
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=False) + 0.003
        make_box(f"Side_Repeater_Mopf_{tag}", size=(0.010, 0.056, 0.022),
                 location=(side * x_rep, y_rep, z_rep), bevel=0.008,
                 mat_name="glass_turn_clear", col=col_body, parent=root_parent)
        # Белый фрагмент бокового молдинга на переднем крыле позади арки (с маленьким шильдиком CLASSIC/ELEGANCE!)
        y_fm = 0.875
        x_fm = BS.eval_body_side_x(y_fm, 0.458, include_wheel_flare=False) + 0.006
        make_box(f"FrontFender_MoldingPiece_{tag}", size=(0.012, 0.190, 0.044),
                 location=(side * x_fm, y_fm, 0.458), bevel=0.003,
                 mat_name="paint_polar_white", col=col_body, parent=root_parent)
        make_box(f"FrontFender_TrimBadge_{tag}", size=(0.006, 0.054, 0.014),
                 location=(side * (x_fm + 0.005), y_fm + 0.01, 0.458), bevel=0.002,
                 mat_name="trim_black_matte", col=col_body, parent=root_parent)

    _build_front_bumper_w202(col_body, parent=root_parent)
    _build_rear_bumper_w202(col_body, parent=root_parent)
    _build_roof_pillars_sills_jambs(col_body, parent=root_parent)

    pivots = {}
    pivots["Door_FL"], _ = _build_side_door(-1, True,  col_clos, root_parent)
    pivots["Door_FR"], _ = _build_side_door( 1, True,  col_clos, root_parent)
    pivots["Door_RL"], _ = _build_side_door(-1, False, col_clos, root_parent)
    pivots["Door_RR"], _ = _build_side_door( 1, False, col_clos, root_parent)
    pivots["Hood"], _    = _build_hood_with_mb_grille_and_star(col_clos, root_parent)
    pivots["Trunk"], _   = _build_trunk_lid_w202(col_clos, root_parent)

    return pivots
