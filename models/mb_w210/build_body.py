# -*- coding: utf-8 -*-
"""
Class-A кузов и 6 открываемых панелей Mercedes-Benz E-Class W210 (1999 Facelift / Mopf) · E 270 CDI:
- 4-дверный бизнес-седан Polarweiß (149), ПОЛНОСТЬЮ БЕЗ СТЁКОЛ (чистые проёмы с хром-окантовкой);
- Передние и задние крылья с радиальной топологией арок (БЕЗ боковых повторителей на крыльях — они переехали в зеркала Mopf!);
- Передний бампер Mopf 1999: обтекаемый белый с защитным молдингом и тонкой хромовой полосой,
  широким нижним воздухозаборником с 2 планками и 2 овальными прозрачными ПТФ в нижних нишах;
- Задний бампер Mopf 1999 с молдингом, тонкой хромовой полосой, 4 датчиками Parktronic и конформной деколью DriveSim.org;
- Окрашенные обтекаемые пороги Mopf 1999, крыша с открытым проёмом люка, стойки A/B/C и герметичные водостоки багажника;
- 4 открываемые двери с монолитными оконными рамками (строгие нормали ny_in=-tz/ln, nz_in=ty/ln,
  Inner_MetalFrame на -side*0.068 для 0 mm BVH), зеркалами Mopf 1999 с прозрачными белыми полосками-поворотниками,
  ручками с хромовой накладкой и деколью DriveSim.org на передних дверях;
- Открываемый капот с арочными вырезами над 4 овальными фарами, СТОЯЩЕЙ НА НОЖКЕ 3D-ЗВЕЗДОЙ MERCEDES (0 floating!) и деколью DriveSim.org;
- Открываемая крышка багажника с внутренними секциями двухцветных фонарей Mopf 1999, 3D-звездой Mercedes по центру,
  3D-шильдиком 'E 270 CDI' слева и немецким номером 'S E2 199' (Штутгарт, TÜV 01) в рамке DriveSim.org!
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
    make_tube_along_points, add_solidify, add_subsurf, assign_planar_uv, set_smooth,
)


def make_conformal_decal(name, grid_pts, u_vals, v_vals, mat_name, col, parent=None, flip_normal=False):
    """Тонкая конформная виниловая деколь с явными UV и точным направлением нормалей."""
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


def make_mercedes_star_3d(prefix, r_outer, thickness, axis="Y", location=(0, 0, 0),
                          rotation=(0, 0, 0), mat_name="chrome", col=None, parent=None,
                          with_ring=True, ring_width_frac=0.14):
    """
    Строит аутентичную гранёную объёмную 3D трёхлучевую звезду Mercedes-Benz (в кольце или без),
    где все 3 луча монолитно соединены в центре и с наружным кольцом (0 floating!).
    axis: 'Y' (лицевая плоскость XZ — капот/багажник/руль), 'X' (плоскость YZ — колёсный колпачок).
    """
    objs = []
    piv = make_empty(f"{prefix}_Pivot", location=location, rotation=rotation, col=col, parent=parent, size=0.015)

    r_ring_in = r_outer * (1.0 - ring_width_frac)
    if with_ring:
        objs.append(make_hollow_cylinder(
            f"{prefix}_Ring", r_outer=r_outer, r_inner=r_ring_in, depth=thickness,
            segments=36, axis=axis, location=(0.0, 0.0, 0.0),
            mat_name=mat_name, col=col, parent=piv
        ))

    # Единый гранёный BMesh трёхлучевой звезды с пирамидальным центральным ребром и перекрытием в кольцо!
    bm = bmesh.new()
    r_tip = r_ring_in + r_outer * 0.05 if with_ring else r_outer
    r_hub = r_outer * 0.19
    h_front = thickness * 0.58
    h_back = -thickness * 0.42

    def pt_local(u, v, d):
        if axis == "Y":
            return Vector((u, d, v))
        elif axis == "X":
            return Vector((d, u, v))
        return Vector((u, v, d))

    v_cf = bm.verts.new(pt_local(0.0, 0.0, h_front))
    v_cb = bm.verts.new(pt_local(0.0, 0.0, h_back))
    tips = []
    valleys = []
    for i in range(3):
        a_tip = math.radians(90.0 + i * 120.0)
        a_val = math.radians(150.0 + i * 120.0)
        tips.append(bm.verts.new(pt_local(r_tip * math.cos(a_tip), r_tip * math.sin(a_tip), 0.0)))
        valleys.append(bm.verts.new(pt_local(r_hub * math.cos(a_val), r_hub * math.sin(a_val), 0.0)))

    for i in range(3):
        t_v = tips[i]
        v_r = valleys[i]
        v_l = valleys[(i - 1) % 3]
        # Лицевые грани луча (два чётких скоса от центрального ребра!)
        bm.faces.new((v_cf, v_l, t_v))
        bm.faces.new((v_cf, t_v, v_r))
        # Тыльные грани луча
        bm.faces.new((v_cb, t_v, v_l))
        bm.faces.new((v_cb, v_r, t_v))

    star_o = create_mesh_object(f"{prefix}_StarRays", bm, mat_name=mat_name, col=col, parent=piv,
                                smooth=False, edge_split_deg=None)
    objs.append(star_o)
    return piv, objs


def _build_radial_fender(name, side, y_front_limit, y_rear_limit, is_front, col, parent=None):
    """Переднее или заднее крыло Mercedes W210 Mopf с чистой радиальной топологией вокруг арки."""
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    n_ang, n_rad = (46, 8) if is_front else (54, 10)
    ang_start = math.radians(-14.0) if is_front else math.radians(10.0)
    ang_end = math.radians(168.0) if is_front else math.radians(196.0)
    z_bumper_seam = 0.514 if is_front else 0.556
    phi_seam_f = math.pi - math.asin((z_bumper_seam - z_ax) / r_arch)
    phi_seam_r = math.asin((z_bumper_seam - z_ax) / r_arch)
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_s = (BS.eval_z_belt(1.88) - z_ax) / _cz_s
        y_belt_seam_f = min(2.025, y_ax + _s_s * _cy_s)
    else:
        _cy_s, _cz_s = -math.cos(phi_seam_r), math.sin(phi_seam_r)
        _s_s = (BS.eval_z_belt(-2.10) - z_ax) / _cz_s
        y_belt_seam_r = max(-2.062, y_ax + _s_s * _cy_s)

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
                y0 = y_seam_arch_f + t_seg * (2.105 - y_seam_arch_f)
                z0 = z_bumper_seam
                if t_seg <= 0.50:
                    u_b = t_seg / 0.50
                    y_edge = y_belt_seam_f + u_b * (2.025 - y_belt_seam_f)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.50) / 0.50
                    z_top_hl = BS.eval_z_belt(2.025)
                    z_edge = z_top_hl * (1.0 - u_v) + (z_bumper_seam + 0.003) * u_v
                    tz_hl = max(0.0, min(1.0, (z_edge - z_bumper_seam) / max(0.05, z_top_hl - z_bumper_seam)))
                    y_edge = 2.105 - 0.080 * (tz_hl ** 1.05)
            elif in_rear_corner:
                t_seg = (phi_seam_r - phi) / max(1e-4, phi_seam_r - ang_start)
                y0 = y_seam_arch_r + t_seg * (-2.130 - y_seam_arch_r)
                z0 = z_bumper_seam
                if t_seg <= 0.45:
                    u_b = t_seg / 0.45
                    y_edge = y_belt_seam_r + u_b * (-2.062 - y_belt_seam_r)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.45) / 0.55
                    z_top_tl = BS.eval_z_belt(-2.062)
                    z_edge = z_top_tl * (1.0 - u_v) + (z_bumper_seam + 0.003) * u_v
                    tz_tl = max(0.0, min(1.0, (z_edge - z_bumper_seam) / max(0.05, z_top_tl - z_bumper_seam)))
                    y_edge = -2.130 + 0.068 * (tz_tl ** 1.05)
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
                    s_top = (BS.eval_z_belt(y_est) - z_ax) / cz
                    if s_top > r_arch:
                        s_max = min(s_max, s_top)

                y_edge = max(y_rear_limit, min(y_front_limit, y_ax + s_max * cy))
                z_bot_e = BS.eval_z_bot(y_edge)
                if is_front and cy > 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if is_front and y_edge < y_ax - r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.160)
                if (not is_front) and cy < 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if (not is_front) and y_edge > y_ax + r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.160)
                z_edge = max(z_bot_e, min(BS.eval_z_belt(y_edge), z_ax + s_max * cz))

                if is_front and y_edge > 2.025:
                    tz_hl = max(0.0, min(1.0, (z_edge - z_bumper_seam) / max(0.05, BS.eval_z_belt(2.025) - z_bumper_seam)))
                    y_edge = min(y_edge, 2.105 - 0.080 * (tz_hl ** 1.05))
                if (not is_front) and y_edge < -2.062:
                    tz_tl = max(0.0, min(1.0, (z_edge - z_bumper_seam) / max(0.05, BS.eval_z_belt(-2.062) - z_bumper_seam)))
                    y_edge = max(y_edge, -2.130 + 0.068 * (tz_tl ** 1.05))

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
                    (is_front and y_p < 2.020)
                    or ((not is_front) and y_p < y_front_limit - 0.004 and y_p > -2.057)
                ):
                    z_p = BS.eval_z_belt(y_p)
                    x_p = BS.eval_x_belt(y_p)

            row.append(Vector((side * x_p, y_p, z_p)))
        grid.append(row)

    top_row_outer = grid[-1]
    grid.append([Vector((side * (abs(p.x) - 0.018), p.y, p.z)) for p in top_row_outer])
    obj = create_mesh_object(name, build_grid_bmesh(grid), mat_name="paint_polar_white",
                             col=col, parent=parent, smooth=True, edge_split_deg=None)
    add_subsurf(obj, levels=1, render_levels=2)

    if is_front:
        # Верхняя полка переднего крыла (от стойки A до передней кромки крыла 2.025!)
        g_shelf = []
        y_s0, y_s1 = S.Y_DOOR_F_FRONT + 0.002, 2.025
        for iy in range(18):
            ty_s = iy / 17.0
            y_p = y_s0 + (y_s1 - y_s0) * ty_s
            x_out = BS.eval_x_belt(y_p)
            x_in = BS.eval_hood_seam_x(y_p) + S.PANEL_GAP
            z_out = BS.eval_z_belt(y_p)
            z_in = BS.eval_hood_z(x_in, y_p)
            row_s = [Vector((side * (x_out * (1.0 - ix / 4.0) + x_in * (ix / 4.0)),
                             y_p, z_out * (1.0 - ix / 4.0) + z_in * (ix / 4.0))) for ix in range(5)]
            row_s.append(Vector((side * x_in, y_p, z_in - 0.018)))
            g_shelf.append(row_s)
        sh_o = create_mesh_object(f"{name}_TopShelf", build_grid_bmesh(g_shelf),
                                  mat_name="paint_polar_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_o, 1, 1)

        # Молдинг на переднем крыле с хромовой полоской + компактный бейдж AVANTGARDE (фото 04!)
        g_fm = []
        for z_m, prot in [(0.415, 0.003), (0.420, 0.013), (0.448, 0.013), (0.452, 0.003)]:
            row = []
            for iy in range(10):
                y = (S.Y_DOOR_F_FRONT + 0.008) + (1.015 - (S.Y_DOOR_F_FRONT + 0.008)) * iy / 9.0
                xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
                row.append(Vector((side * xm, y, z_m)))
            g_fm.append(row)
        create_mesh_object(f"{name}_RubStrip", build_grid_bmesh(g_fm),
                           mat_name="paint_polar_white", col=col, parent=parent, smooth=True, edge_split_deg=44.0)
        g_fc = []
        for z_m, prot in [(0.453, 0.004), (0.456, 0.015), (0.464, 0.015), (0.466, 0.004)]:
            row = []
            for iy in range(10):
                y = (S.Y_DOOR_F_FRONT + 0.008) + (1.015 - (S.Y_DOOR_F_FRONT + 0.008)) * iy / 9.0
                xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
                row.append(Vector((side * xm, y, z_m)))
            g_fc.append(row)
        create_mesh_object(f"{name}_ChromeStrip", build_grid_bmesh(g_fc),
                           mat_name="chrome", col=col, parent=parent, smooth=True, edge_split_deg=40.0)
        # Маленькая плашка AVANTGARDE на молдинге крыла (без бокового повторителя — повторители в зеркалах Mopf 1999!)
        x_av = BS.eval_body_side_x(0.885, 0.434, include_wheel_flare=False) + 0.015
        make_box(f"{name}_AvantgardeBadge", size=(0.004, 0.068, 0.015),
                 location=(side * x_av, 0.885, 0.434), bevel=0.001,
                 mat_name="chrome", col=col, parent=parent)
    else:
        # Общая точка верхней дуги заднего плеча (единый контур стыка TopDeck и AboveTaillightCap — 0 ступенек!)
        def eval_rear_cap_pt(tx_in_to_out, z_c):
            x_in = BS.eval_taillight_w210_in_x(z_c) + S.PANEL_GAP
            y_cut_c = -2.130 + 0.068 * max(0.0, min(1.0, (z_c - 0.556) / 0.36)) ** 1.05
            x_side = BS.eval_body_side_x(y_cut_c, min(z_c, BS.eval_z_belt(y_cut_c)), include_wheel_flare=False)
            x_cor = max(x_in + 0.04, x_side - 0.055)
            if tx_in_to_out <= 0.65:
                u = tx_in_to_out / 0.65
                ax = x_in * (1.0 - u) + x_cor * u
                yy = BS.eval_rear_face_y(ax, z_c)
            else:
                u = (tx_in_to_out - 0.65) / 0.35
                ang = u * math.pi * 0.5
                y_c = BS.eval_rear_face_y(x_cor, z_c)
                ax = x_cor + (x_side - x_cor) * math.sin(ang)
                yy = y_c + (y_cut_c - y_c) * (1.0 - math.cos(ang))
            return ax, yy

        # Верхняя палуба заднего крыла — плавно приходит точно в верхнюю дугу AboveTaillightCap (0 выступов!)
        g_rshelf = []
        n_tx_d = 10
        for iy in range(14):
            ty_s = iy / 13.0
            row_s = []
            for ix in range(n_tx_d):
                # ix=0 наружная кромка крыла (tx_cap=1.0), ix=n_tx_d-1 шов багажника (tx_cap=0.0)
                frac_in = ix / (n_tx_d - 1)
                tx_cap = 1.0 - frac_in
                z_cap_top = 0.916 * (1.0 - tx_cap) + BS.eval_z_belt(-2.062) * tx_cap
                x_cap_end, y_cap_end = eval_rear_cap_pt(tx_cap, z_cap_top)
                y_p = -1.795 * (1.0 - ty_s) + y_cap_end * ty_s
                x_out_0 = BS.eval_x_belt(-1.795)
                x_in_0 = BS.eval_trunk_seam_x(-1.795) + S.PANEL_GAP
                x_front_i = x_out_0 * (1.0 - frac_in) + x_in_0 * frac_in
                z_out_0 = BS.eval_z_belt(-1.795)
                z_in_0 = BS.eval_trunk_z(x_in_0, -1.795)
                z_front_i = z_out_0 * (1.0 - frac_in) + z_in_0 * frac_in
                x_p = x_front_i * (1.0 - ty_s) + x_cap_end * ty_s
                z_p = z_front_i * (1.0 - ty_s) + z_cap_top * ty_s
                row_s.append(Vector((side * x_p, y_p, z_p)))
            # Внутренний отворот кромки в водосточный жёлоб багажника
            p_last = row_s[-1]
            row_s.append(Vector((p_last.x, p_last.y, p_last.z - 0.018)))
            g_rshelf.append(row_s)
        rs_o = create_mesh_object(f"{name}_TopDeck", build_grid_bmesh(g_rshelf),
                                  mat_name="paint_polar_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)
        add_subsurf(rs_o, 1, 1)

        # Заднее белое плечо крыла НАД наружным задним фонарём W210 (Z = 0.836..top, бесшовный стык с TopDeck и фонарём!)
        g_cap = []
        for iz in range(6):
            tv = iz / 5.0
            row_c = []
            for ix in range(14):
                tx = ix / 13.0
                z_top_u = 0.916 * (1.0 - tx) + BS.eval_z_belt(-2.062) * tx
                z_c = 0.836 * (1.0 - tv) + z_top_u * tv
                ax, yy = eval_rear_cap_pt(tx, z_c)
                row_c.append(Vector((side * ax, yy, z_c)))
            g_cap.append(row_c)
        if side < 0:
            g_cap = [list(reversed(r)) for r in g_cap]
        cap_o = create_mesh_object(f"{name}_AboveTaillightCap",
                                   build_grid_bmesh(g_cap, flange_depth=0.018, flange_dir=(0, 1, 0)),
                                   mat_name="paint_polar_white", col=col, parent=parent,
                                   smooth=True, edge_split_deg=50.0)
        add_subsurf(cap_o, 1, 1)

        # Короткий молдинг перед задней аркой не нужен, а ЗА аркой молдинг продолжается прямо по заднему бамперу!
    return obj


def _build_front_bumper_w210_mopf(col, parent=None):
    """
    Обтекаемый передний бампер Mercedes-Benz W210 Mopf 1999 (1-в-1 с фото 04!):
    - цельная белая аэродинамическая скорлупа Polarweiß (Z = 0.162 .. 0.514);
    - защитная накладка-молдинг с тонкой ХРОМИРОВАННОЙ ПОЛОСОЙ сверху (Elegance/Avantgarde);
    - широкий нижний центральный воздухозаборник с 2 горизонтальными планками + чёрная сетка;
    - 2 ОВАЛЬНЫЕ ПРОЗРАЧНЫЕ ПТФ в боковых нижних нишах бампера!
    """
    objs = []
    n_s = 72

    def bumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.788 * math.sin(u * math.pi * 0.5))
            y = BS.eval_front_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_front_face_y(0.788, z)
            dz_f = z - S.TIRE_RADIUS
            y_arch_end = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.788 + 0.044 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Основная белая скорлупа бампера W210 Mopf (Z = 0.162 .. 0.514) с глубоким нижним воздухозаборником!
    z_levels = [0.162, 0.186, 0.202, 0.246, 0.292, 0.308, 0.365, 0.422, 0.468, 0.498, 0.514]
    grid_fb = []
    for iz, z in enumerate(z_levels):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            a = abs(s)
            p = bumper_pt(s, z)
            if iz == 0:
                p.y -= 0.032 * max(0.0, 1.0 - a)
                p.x *= 0.96
            # Широкий утопленный воздухозаборник Mopf 1999 + боковые ниши овальных ПТФ (Z=0.202..0.292, |s| < 0.54)
            if iz in (2, 3, 4):
                k_in = max(0.0, min(1.0, (0.55 - a) / 0.045))
                if k_in > 0.0:
                    p.y -= 0.042 * k_in
            row.append(p)
        grid_fb.append(row)
    # Верхняя горизонтальная полка бампера под 4 овальными фарами и решёткой (уходит внутрь — 0 щелей!)
    grid_fb.append([Vector((p.x * 0.96, p.y - 0.048, 0.514)) for p in grid_fb[-1]])
    fb_obj = create_mesh_object("Front_Bumper_White_W210", build_grid_bmesh(grid_fb),
                                mat_name="paint_polar_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(fb_obj, 1, 1)
    objs.append(fb_obj)

    # 2. Защитная белая накладка бампера + ТОНКАЯ ПОЛИРОВАННАЯ ХРОМОВАЯ ПОЛОСА сверху (Elegance/Avantgarde!)
    for side, tag in [(-1, "L"), (1, "R")]:
        s_seg = [side * (0.245 + 0.725 * k / 24.0) for k in range(25)]
        if side < 0:
            s_seg.reverse()
        g_rub = []
        for z_o, prot in [(0.412, 0.003), (0.417, 0.014), (0.456, 0.014), (0.460, 0.003)]:
            row = []
            for sv in s_seg:
                p = bumper_pt(sv, z_o)
                n_out = Vector((p.x, max(0.0, p.y - 1.50), 0.0)).normalized()
                row.append(p + n_out * prot)
            g_rub.append(row)
        objs.append(create_mesh_object(f"Front_Bumper_RubStrip_{tag}", build_grid_bmesh(g_rub),
                                       mat_name="paint_polar_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=44.0))

        g_chr = []
        for z_o, prot in [(0.461, 0.004), (0.463, 0.016), (0.471, 0.016), (0.473, 0.004)]:
            row = []
            for sv in s_seg:
                p = bumper_pt(sv, z_o)
                n_out = Vector((p.x, max(0.0, p.y - 1.50), 0.0)).normalized()
                row.append(p + n_out * prot)
            g_chr.append(row)
        objs.append(create_mesh_object(f"Front_Bumper_ChromeBar_{tag}", build_grid_bmesh(g_chr),
                                       mat_name="chrome", col=col, parent=parent,
                                       smooth=True, edge_split_deg=38.0))

    # 3. Нижняя чёрная сетка-подложка воздухозаборника + 2 горизонтальные планки + 2 вертикальные перегородки (фото 04!)
    g_iback = []
    for z in [0.200, 0.246, 0.294]:
        row = []
        for i in range(24):
            sv = -0.52 + 1.04 * i / 23.0
            p = bumper_pt(sv, z)
            p.y -= 0.036
            row.append(p)
        g_iback.append(row)
    objs.append(create_mesh_object("Front_LowerIntake_Backing", build_grid_bmesh(g_iback),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    for il, z_bar in enumerate([0.228, 0.264]):
        g_bar = []
        for dz, dy in [(-0.004, -0.034), (-0.004, -0.008), (0.004, -0.008), (0.004, -0.034)]:
            row = []
            for i in range(22):
                sv = -0.34 + 0.68 * i / 21.0
                p = bumper_pt(sv, z_bar + dz)
                p.y += dy
                row.append(p)
            g_bar.append(row)
        objs.append(create_mesh_object(f"Front_LowerIntake_Bar_{il+1}", build_grid_bmesh(g_bar, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    for side, tag in [(-1, "L"), (1, "R")]:
        x_div = side * 0.425
        y_div = BS.eval_front_face_y(x_div, 0.246) - 0.018
        objs.append(make_box(f"Front_LowerIntake_Divider_{tag}", size=(0.018, 0.036, 0.094),
                             location=(x_div, y_div, 0.246), bevel=0.003,
                             mat_name="paint_polar_white", col=col, parent=parent))

    # 4. ДВЕ ОВАЛЬНЫЕ ПРОЗРАЧНЫЕ ПТФ W210 MOPF 1999 В НИЖНИХ НИШАХ БАМПЕРА (1-в-1 с фото 04!)
    for side, tag in [(-1, "L"), (1, "R")]:
        xf = side * 0.548
        zf = 0.248
        yf = BS.eval_front_face_y(xf, zf) - 0.012
        dy_dx = (BS.eval_front_face_y(xf + 0.025, zf) - BS.eval_front_face_y(xf - 0.025, zf)) / 0.05
        yaw_f = math.atan(dy_dx)
        fpiv = make_empty(f"Front_FogLamp_Pivot_{tag}", location=(xf, yf, zf),
                          rotation=(0.0, 0.0, yaw_f), col=col, parent=parent, size=0.015)

        rx_f, rz_f = 0.058, 0.028
        n_ef = 28

        def make_oval_part(pname, rx_o, rz_o, rx_i, rz_i, y0, y1, mat_nm, hollow=True):
            bm_o = bmesh.new()
            if hollow:
                g_o = []
                for (rx, rz, yy) in [(rx_o, rz_o, y0), (rx_o, rz_o, y1), (rx_i, rz_i, y1), (rx_i, rz_i, y0)]:
                    g_o.append([Vector((rx * math.cos(2 * math.pi * k / n_ef), yy,
                                        rz * math.sin(2 * math.pi * k / n_ef))) for k in range(n_ef)])
                bm_o = build_grid_bmesh(g_o, closed_u=True, closed_v=True)
            else:
                g_o = []
                for ir in range(5):
                    fr = 0.05 + 0.95 * ir / 4.0
                    yy = y1 + (y0 - y1) * (fr ** 1.6)
                    g_o.append([Vector((rx_o * fr * math.cos(2 * math.pi * k / n_ef), yy,
                                        rz_o * fr * math.sin(2 * math.pi * k / n_ef))) for k in range(n_ef)])
                bm_o = build_grid_bmesh(g_o, closed_v=True)
                cv = bm_o.verts.new(Vector((0.0, y1, 0.0)))
                iv0 = bm_o.verts[:n_ef]
                for k in range(n_ef):
                    try:
                        bm_o.faces.new((cv, iv0[(k + 1) % n_ef], iv0[k]))
                    except ValueError:
                        pass
            return create_mesh_object(pname, bm_o, mat_name=mat_nm, col=col, parent=fpiv, smooth=True)

        objs.append(make_oval_part(f"Front_FogLamp_Bezel_{tag}", rx_f + 0.007, rz_f + 0.006,
                                   rx_f - 0.002, rz_f - 0.002, -0.028, 0.005, "trim_black_matte", hollow=True))
        objs.append(make_oval_part(f"Front_FogLamp_Reflector_{tag}", rx_f - 0.002, rz_f - 0.002,
                                   0, 0, -0.002, -0.024, "headlight_crystal_chrome", hollow=False))
        objs.append(make_cylinder(f"Front_FogLamp_BulbCap_{tag}", radius=0.0085, depth=0.016,
                                  segments=14, axis="Y", location=(0.0, -0.010, 0.0),
                                  mat_name="chrome", col=col, parent=fpiv))
        objs.append(make_oval_part(f"Front_FogLamp_ClearLens_{tag}", rx_f - 0.001, rz_f - 0.001,
                                   0, 0, 0.001, 0.010, "glass_headlight", hollow=False))

    return objs


def _build_rear_bumper_w210_mopf(col, parent=None):
    """
    Задний бампер Mercedes-Benz W210 Mopf 1999 (фото 03, 05, 06!):
    - плавный обтекаемый Polarweiß с защитным молдингом и тонкой хромированной полосой;
    - 4 датчика Parktronic (PTS);
    - крупная конформная надпись 'DriveSim.org' по центру бампера;
    - аккуратная нижняя юбка (вырез слева под двойной загнутый вниз выхлоп CDI!).
    """
    objs = []
    n_s = 68

    def rbumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.785 * math.sin(u * math.pi * 0.5))
            y = BS.eval_rear_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_rear_face_y(0.785, z)
            dz_r = z - S.TIRE_RADIUS
            y_arch_end = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.785 + 0.045 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Белая основная скорлупа заднего бампера (Z = 0.240 .. 0.556 — обтекаемый Mopf 1999!)
    z_levels = [0.240, 0.295, 0.355, 0.420, 0.468, 0.514, 0.546, 0.556]
    grid_rb = []
    for iz, z in enumerate(z_levels):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, z)
            if iz == 0:
                p.y += 0.032 * max(0.0, 1.0 - abs(s))
                p.x *= 0.97
            row.append(p)
        grid_rb.append(row)
    shelf = []
    for i, p in enumerate(grid_rb[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.052 * max(0.0, 1.0 - (abs(s) / 0.80) ** 2) + 0.012
        shelf.append(Vector((p.x * (1.0 - 0.03 * (1.0 - abs(s))), p.y + fl, 0.556)))
    grid_rb.append(shelf)
    rb_obj = create_mesh_object("Rear_Bumper_White_W210", build_grid_bmesh(grid_rb),
                                mat_name="paint_polar_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(rb_obj, 1, 1)
    objs.append(rb_obj)

    # 2. Нижняя тонкая чёрная антигравийная кромка под бампером (Z = 0.214 .. 0.242)
    z_val = [0.214, 0.228, 0.242]
    grid_rv = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            p = rbumper_pt(s, z)
            if iz == 0:
                p.y += 0.044 * max(0.0, 1.0 - abs(s))
                p.x *= 0.96
            row.append(p)
        grid_rv.append(row)
    objs.append(create_mesh_object("Rear_Bumper_LowerValance", build_grid_bmesh(grid_rv),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 3. Защитный белый молдинг + ТОНКАЯ ХРОМИРОВАННАЯ ПОЛОСА Elegance/Avantgarde + 4 датчика Parktronic!
    s_all = [-0.96 + 1.92 * k / 52.0 for k in range(53)]
    g_rrub = []
    for z_off, prot in [(0.456, 0.004), (0.460, 0.015), (0.494, 0.015), (0.497, 0.004)]:
        row = []
        for s in s_all:
            p = rbumper_pt(s, z_off)
            n_out = Vector((p.x, min(0.0, p.y + 1.78), 0.0)).normalized()
            row.append(p + n_out * prot)
        g_rrub.append(row)
    objs.append(create_mesh_object("Rear_Bumper_RubStrip", build_grid_bmesh(g_rrub),
                                   mat_name="paint_polar_white", col=col, parent=parent,
                                   smooth=True, edge_split_deg=44.0))

    g_rchr = []
    for z_off, prot in [(0.498, 0.005), (0.500, 0.017), (0.509, 0.017), (0.511, 0.005)]:
        row = []
        for s in s_all:
            p = rbumper_pt(s, z_off)
            n_out = Vector((p.x, min(0.0, p.y + 1.78), 0.0)).normalized()
            row.append(p + n_out * prot)
        g_rchr.append(row)
    objs.append(create_mesh_object("Rear_Bumper_ChromeBar", build_grid_bmesh(g_rchr),
                                   mat_name="chrome", col=col, parent=parent,
                                   smooth=True, edge_split_deg=38.0))

    for idx, x_pdc in enumerate([-0.56, -0.23, 0.23, 0.56]):
        y_pdc = BS.eval_rear_face_y(x_pdc, 0.478) - 0.016
        objs.append(make_cylinder(f"Rear_PTS_Sensor_{idx+1}", radius=0.010, depth=0.004,
                                  segments=16, axis="Y", location=(x_pdc, y_pdc, 0.478),
                                  mat_name="trim_black_matte", col=col, parent=parent))

    # 4. Крупная конформная надпись "DriveSim.org" по центру заднего бампера!
    nu_d, nv_d = 18, 6
    u_vals_rb = [k / (nu_d - 1) for k in range(nu_d)]
    v_vals_rb = [k / (nv_d - 1) for k in range(nv_d)]
    g_dec_rb = []
    for v in v_vals_rb:
        zz = 0.295 + v * (0.438 - 0.295)
        row = []
        for u in u_vals_rb:
            xx = -0.46 + u * 0.92
            yy = BS.eval_rear_face_y(xx, zz) - 0.0045
            row.append(Vector((xx, yy, zz)))
        g_dec_rb.append(row)
    objs.append(make_conformal_decal("Rear_Bumper_Decal_DriveSim", g_dec_rb, u_vals_rb, v_vals_rb,
                                     "decal_drivesim", col=col, parent=parent, flip_normal=False))

    return objs


def _build_roof_pillars_sills_jambs(col, parent=None):
    """Крыша с открытым проёмом люка, окрашенные пороги Mopf 1999, стойки A/B/C, проёмы дверей и багажника."""
    objs = []

    def make_roof_patch(name, x0, x1, y0, y1, nx=12, ny=10):
        grid = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr_lim, _, _ = BS.eval_greenhouse_rail(y)
            xr_roof = xr_lim - 0.052
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_roof, x0) if abs(x0) > 0.50 else x0
                xb = math.copysign(xr_roof, x1) if abs(x1) > 0.50 else x1
                x = xa + (xb - xa) * u
                z = BS.eval_roof_z(x, y)
                row.append(Vector((x, y, z)))
            grid.append(row)
        return create_mesh_object(name, build_grid_bmesh(grid, flange_depth=0.010, flange_dir=(0, 0, -1)),
                                  mat_name="paint_polar_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)

    # Крыша W210 с вырезом под люк (Y = -0.06 .. -0.48) — между люком и задней антенной ставим короб Driving School!
    objs.append(make_roof_patch("Roof_Front_Header", -0.62, 0.62, -0.058, S.Y_WINDSHIELD_TOP, nx=20, ny=6))
    objs.append(make_roof_patch("Roof_Rear_Panel",   -0.63, 0.63, S.Y_REAR_GLASS_TOP, -0.482, nx=20, ny=12))
    objs.append(make_roof_patch("Roof_Side_Strip_L", -0.62, -0.362, -0.480, -0.060, nx=6, ny=12))
    objs.append(make_roof_patch("Roof_Side_Strip_R",  0.362,  0.62, -0.480, -0.060, nx=6, ny=12))

    # Резиновый уплотнитель открытого проёма люка (БЕЗ стекла!)
    sun_pts = [
        (-0.354, -0.066, BS.eval_roof_z(-0.354, -0.066) - 0.005),
        ( 0.000, -0.066, BS.eval_roof_z( 0.000, -0.066) - 0.005),
        ( 0.354, -0.066, BS.eval_roof_z( 0.354, -0.066) - 0.005),
        ( 0.354, -0.270, BS.eval_roof_z( 0.354, -0.270) - 0.005),
        ( 0.354, -0.474, BS.eval_roof_z( 0.354, -0.474) - 0.005),
        ( 0.000, -0.474, BS.eval_roof_z( 0.000, -0.474) - 0.005),
        (-0.354, -0.474, BS.eval_roof_z(-0.354, -0.474) - 0.005),
        (-0.354, -0.270, BS.eval_roof_z(-0.354, -0.270) - 0.005),
    ]
    objs.append(make_tube_along_points("Sunroof_Opening_Seal", sun_pts, radius=0.005, segments=8,
                                       samples=48, closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Обтекаемые ОКРАШЕННЫЕ ПОРОГИ Mopf 1999 (фото 04!) + внутренние хромированные накладки Mercedes-Benz
    for side, tag in [(-1, "L"), (1, "R")]:
        g_sill = []
        for (z, x_in) in [
            (0.158, 0.056), (0.165, 0.006), (0.205, 0.000), (0.254, 0.000),
            (0.256, 0.056), (0.240, 0.118), (0.228, 0.152)
        ]:
            row = []
            for iy in range(24):
                y = -1.048 + (1.045 - (-1.048)) * iy / 23.0
                x = BS.eval_body_side_x(y, max(0.165, min(z, 0.254)), include_wheel_flare=False) - x_in
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        objs.append(create_mesh_object(f"Body_Sill_Mopf_{tag}", build_grid_bmesh(g_sill),
                                       mat_name="paint_polar_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=44.0))

        for y_sc, ln, dtag in [(0.23, 0.58, "Front"), (-0.70, 0.44, "Rear")]:
            objs.append(make_box(f"Door_Scuff_Plate_{dtag}_{tag}", size=(0.052, ln, 0.006),
                                 location=(side * 0.785, y_sc, 0.255), bevel=0.001,
                                 mat_name="chrome", col=col, parent=parent))

        # 3. Силовая стойка A + верхняя дуга крыши CantRail (от Y=0.755 до Y=-1.040!)
        n_arc = 30
        g_frame = []
        sec_offsets = [(-0.002, 0.000), (0.006, -0.017), (-0.022, -0.018), (-0.052, -0.020), (-0.052, -0.004)]
        for so_x, so_z in sec_offsets:
            row = []
            for k in range(n_arc):
                y = 0.755 - (0.755 - (-1.040)) * k / (n_arc - 1)
                xr, zr, _ = BS.eval_greenhouse_rail(y)
                px = side * (xr + so_x)
                pz = max(BS.eval_z_belt(y) - 0.002, zr + so_z)
                row.append(Vector((px, y, pz)))
            g_frame.append(row)
        objs.append(create_mesh_object(f"Body_CantRail_PillarA_{tag}",
                                       build_grid_bmesh(g_frame, closed_u=True),
                                       mat_name="paint_polar_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # Классическая благородная C-стойка Mercedes-Benz W210 (от Y=-1.365..-1.042 до заднего стекла -1.795!)
        g_cp = []
        for iz in range(14):
            tz = iz / 13.0
            y_fc = -1.368 * (1.0 - tz) + (-1.042) * tz
            y_rc = -1.798 * (1.0 - tz) + (-1.052) * tz
            _, zr_fc_top, _ = BS.eval_greenhouse_rail(-1.042)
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
                                       mat_name="paint_polar_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=55.0))

        # Нижняя стойка A + средняя стойка B + задняя арка проёма C-jamb
        objs.append(make_box(f"Body_Pillar_A_Lower_Jamb_{tag}", size=(0.095, 0.095, 0.65),
                             location=(side * 0.794, 0.760, 0.580), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Body_Pillar_B_Lower_{tag}", size=(0.092, 0.138, 0.67),
                             location=(side * 0.792, S.Y_B_PILLAR, 0.585), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        g_bp = []
        for iz in range(8):
            t = iz / 7.0
            z = 0.905 + t * (1.375 - 0.905)
            x_out = BS.eval_greenhouse_side_x(S.Y_B_PILLAR, z) - 0.008
            g_bp.append([
                Vector((side * x_out, S.Y_B_PILLAR + 0.052, z)),
                Vector((side * x_out, S.Y_B_PILLAR - 0.052, z)),
                Vector((side * (x_out - 0.070), S.Y_B_PILLAR - 0.048, z)),
                Vector((side * (x_out - 0.070), S.Y_B_PILLAR + 0.048, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_B_Upper_{tag}", build_grid_bmesh(g_bp, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent, smooth=False))

        g_cj = []
        for k in range(11):
            ang = math.radians(5 + 73.5 * k / 10.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = max(0.254, min(0.935, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
            x_o = BS.eval_body_side_x(y_j, z_j) - 0.012
            g_cj.append([
                Vector((side * x_o, y_j, z_j)),
                Vector((side * (x_o - 0.088), y_j, z_j)),
                Vector((side * (x_o - 0.088), y_j - 0.055, z_j)),
                Vector((side * x_o, y_j - 0.055, z_j)),
            ])
        for k in range(1, 5):
            t_v = k / 4.0
            y_j = -1.365
            z_j = 0.678 * (1.0 - t_v) + BS.eval_z_belt(y_j) * t_v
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

        # Уплотнители переднего и заднего дверных проёмов (строго по металлическим фланцам стоек!)
        f_seal_pts = []
        for k in range(9):
            y_p = (S.Y_B_PILLAR + 0.068) + (0.715 - (S.Y_B_PILLAR + 0.068)) * k / 8.0
            x_p = BS.eval_body_side_x(y_p, 0.254, include_wheel_flare=False) - 0.056
            f_seal_pts.append(Vector((side * x_p, y_p, 0.259)))
        z_a_base = BS.eval_z_belt(0.715)
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.259 * (1.0 - t) + z_a_base * t
            x_p = BS.eval_body_side_x(0.715, z_p, include_wheel_flare=False) - 0.052
            f_seal_pts.append(Vector((side * x_p, 0.715, z_p)))
        y_b_front = S.Y_B_PILLAR + 0.052
        for k in range(1, 17):
            t = k / 16.0
            y_p = 0.715 * (1.0 - t) + y_b_front * t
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
            z_p = 0.905 * (1.0 - t) + 0.259 * t
            x_p = BS.eval_body_side_x(S.Y_B_PILLAR + 0.068, z_p, include_wheel_flare=False) - 0.056
            f_seal_pts.append(Vector((side * x_p, S.Y_B_PILLAR + 0.068, z_p)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_seal_pts,
                                           radius=0.0065, segments=8, samples=len(f_seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        r_seal_pts = []
        y_b_rear = S.Y_B_PILLAR - 0.052
        for k in range(7):
            t = k / 6.0
            z_p = 0.259 * (1.0 - t) + 0.905 * t
            x_p = BS.eval_body_side_x(S.Y_B_PILLAR - 0.068, z_p, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_p, S.Y_B_PILLAR - 0.068, z_p)))
        _, zr_br, _ = BS.eval_greenhouse_rail(y_b_rear)
        for k in range(1, 8):
            t = k / 7.0
            z_p = 0.905 * (1.0 - t) + (zr_br - 0.021) * t
            x_p = BS.eval_greenhouse_side_x(y_b_rear, z_p) - 0.038
            r_seal_pts.append(Vector((side * x_p, y_b_rear, z_p)))
        for k in range(1, 12):
            t = k / 11.0
            y_p = y_b_rear * (1.0 - t) + (-1.042) * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            r_seal_pts.append(Vector((side * (xr - 0.036), y_p, zr - 0.021)))
        _, zr_fc_top, _ = BS.eval_greenhouse_rail(-1.042)
        for k in range(1, 11):
            tz = 1.0 - k / 10.0
            y_p = -1.368 * (1.0 - tz) + (-1.042) * tz
            z_p = (BS.eval_z_belt(y_p) + 0.002) * (1.0 - tz) + (zr_fc_top - 0.020) * tz
            x_p = BS.eval_greenhouse_side_x(y_p, z_p) - 0.034
            r_seal_pts.append(Vector((side * x_p, y_p, z_p)))
        for k in range(1, 5):
            t_v = k / 4.0
            z_j = BS.eval_z_belt(-1.365) * (1.0 - t_v) + 0.678 * t_v
            x_j = BS.eval_body_side_x(-1.365, z_j, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_j, -1.365, z_j)))
        for k in range(1, 11):
            ang = math.radians(78.5 - 73.5 * k / 10.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = max(0.259, min(0.935, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
            x_j = BS.eval_body_side_x(y_j, z_j, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_j, y_j, z_j)))
        y_arch_bot = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(math.radians(5.0))
        for k in range(1, 8):
            t = k / 7.0
            y_p = y_arch_bot * (1.0 - t) + (S.Y_B_PILLAR - 0.068) * t
            x_p = BS.eval_body_side_x(y_p, 0.254, include_wheel_flare=False) - 0.056
            r_seal_pts.append(Vector((side * x_p, y_p, 0.259)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Rear_{tag}", r_seal_pts,
                                           radius=0.0065, segments=8, samples=len(r_seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Скобы замков дверей
        for (ys, zs, dtag) in [(S.Y_B_PILLAR + 0.055, 0.665, "Front"), (-1.145, 0.695, "Rear")]:
            objs.append(make_box(f"Door_Striker_Plate_{dtag}_{tag}", size=(0.008, 0.045, 0.068),
                                 location=(side * 0.832, ys, zs), bevel=0.002,
                                 mat_name="machined_steel", col=col, parent=parent))
            objs.append(make_box(f"Door_Striker_Loop_{dtag}_{tag}", size=(0.022, 0.010, 0.028),
                                 location=(side * 0.844, ys, zs), bevel=0.003,
                                 mat_name="chrome", col=col, parent=parent))

    # 4. Металлический водосточный жёлоб багажника W210 + резиновый уплотнитель + порог багажника (строго внутри проёма!)
    y_gut_rear = BS.eval_rear_face_y(0.542, 0.875) + 0.064
    for side, tag in [(-1, "L"), (1, "R")]:
        g_gut = []
        for iy in range(10):
            ty = iy / 9.0
            y_g = -1.792 * (1.0 - ty) + y_gut_rear * ty
            z_deck = BS.eval_z_belt(y_g) - 0.024
            x_out = BS.eval_x_belt(y_g) - 0.020
            x_in = 0.540
            g_gut.append([
                Vector((side * x_out, y_g, z_deck - 0.002)),
                Vector((side * (x_in + 0.045), y_g, z_deck - 0.022)),
                Vector((side * (x_in + 0.010), y_g, z_deck - 0.022)),
                Vector((side * x_in,           y_g, z_deck)),
                Vector((side * (x_in - 0.014), y_g, z_deck - 0.026)),
            ])
        objs.append(create_mesh_object(f"Trunk_Gutter_Channel_{tag}", build_grid_bmesh(g_gut),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))
        g_vgut = []
        for iz in range(10):
            tz = iz / 9.0
            z_g = 0.566 * (1.0 - tz) + 0.862 * tz
            x_fl = 0.532
            x_tl = BS.eval_taillight_w210_in_x(z_g) + 0.004
            y_tl_front = BS.eval_rear_face_y(x_tl, z_g) + 0.072
            y_seal = BS.eval_rear_face_y(x_fl, z_g) + 0.064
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
        x_g = -0.548 + 1.096 * ix / 11.0
        z_fg = BS.eval_roof_z(x_g, -1.795) - 0.020
        g_fgut.append([
            Vector((x_g, -1.785, z_fg + 0.002)),
            Vector((x_g, -1.800, z_fg - 0.022)),
            Vector((x_g, -1.816, z_fg - 0.022)),
            Vector((x_g, -1.822, z_fg)),
            Vector((x_g, -1.836, z_fg - 0.024)),
        ])
    objs.append(create_mesh_object("Trunk_Front_GutterChannel", build_grid_bmesh(g_fgut),
                                   mat_name="paint_white_inner", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    y_seal_top_rear = BS.eval_rear_face_y(0.532, 0.862) + 0.064
    t_gutter_pts = []
    for k in range(11):
        x_g = -0.532 + 1.064 * k / 10.0
        z_fg = BS.eval_roof_z(x_g, -1.795) - 0.024
        t_gutter_pts.append(Vector((x_g, -1.822, z_fg + 0.002)))
    for k in range(1, 9):
        t = k / 8.0
        y_g = -1.822 * (1.0 - t) + y_seal_top_rear * t
        t_gutter_pts.append(Vector((0.532, y_g, BS.eval_z_belt(y_g) - 0.024)))
    for k in range(1, 8):
        t = k / 7.0
        z_g = 0.862 * (1.0 - t) + 0.574 * t
        t_gutter_pts.append(Vector((0.532, BS.eval_rear_face_y(0.532, z_g) + 0.064, z_g)))
    for k in range(1, 11):
        x_g = 0.532 - 1.064 * k / 10.0
        t_gutter_pts.append(Vector((x_g, BS.eval_rear_face_y(x_g, 0.574) + 0.064, 0.574)))
    for k in range(1, 8):
        t = k / 7.0
        z_g = 0.574 * (1.0 - t) + 0.862 * t
        t_gutter_pts.append(Vector((-0.532, BS.eval_rear_face_y(0.532, z_g) + 0.064, z_g)))
    for k in range(1, 8):
        t = k / 8.0
        y_g = y_seal_top_rear * (1.0 - t) + (-1.822) * t
        t_gutter_pts.append(Vector((-0.532, y_g, BS.eval_z_belt(y_g) - 0.024)))
    objs.append(make_tube_along_points("Trunk_Opening_Seal", t_gutter_pts, radius=0.0068,
                                       segments=8, samples=len(t_gutter_pts), closed=True,
                                       mat_name="rubber_black", col=col, parent=parent))

    objs.append(make_box("Trunk_Rear_Valance_Panel", size=(1.10, 0.048, 0.26),
                         location=(0.0, -2.355, 0.420), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Trunk_Sill_Trim_Black", size=(1.04, 0.068, 0.020),
                         location=(0.0, -2.342, 0.562), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Trunk_Lock_Striker", size=(0.042, 0.018, 0.026),
                         location=(0.0, -2.365, 0.580), bevel=0.003,
                         mat_name="machined_steel", col=col, parent=parent))

    # 5. Прямоугольно-скруглённый лючок бензобака Mercedes W210 на правом заднем крыле (фото 03!)
    y_fuel, z_fuel = -1.785, 0.785
    x_fuel = BS.eval_body_side_x(y_fuel, z_fuel, include_wheel_flare=False) + 0.002
    objs.append(make_box("Fuel_Filler_Flap_R", size=(0.008, 0.145, 0.125),
                         location=(x_fuel, y_fuel, z_fuel), bevel=0.014, bevel_segs=3,
                         mat_name="paint_polar_white", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Pocket_R", radius=0.056, depth=0.065, segments=24,
                              axis="X", location=(x_fuel - 0.036, y_fuel, z_fuel),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Cap_Diesel", radius=0.026, depth=0.056, segments=20,
                              axis="X", location=(x_fuel - 0.036, y_fuel, z_fuel), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=parent))

    return objs


def _build_side_door(side, is_front, col, root_parent):
    """
    Строит одну из 4 дверей Mercedes-Benz W210 (FL, FR, RL, RR):
    - Polarweiß наружная филёнка + Door_Inner_MetalFrame строго на -side * 0.068 с flange_depth=0.012 (0 mm BVH!);
    - Монолитная П-образная оконная рама (БЕЗ стекла!) со строгими нормалями ny_in, nz_in = (-tz/ln, ty/ln),
      глянцево-чёрной стойкой B и плоским хромом Mercedes по контуру окна;
    - На передних дверях: зеркала Mopf 1999 с прозрачными белыми полосками-поворотниками + деколь DriveSim.org;
    - Защитные молдинги с тонкой хромовой полосой и дверные ручки с хромированной накладкой Elegance/Avantgarde!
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
        y_r = S.Y_DOOR_R_TOP_REAR  # -1.360 м

    piv_emp = make_empty(f"{d_name}_Pivot", location=pivot, col=col, parent=root_parent, size=0.03)
    pv = Vector(pivot)
    objs = []

    ny, nz = 20, 14
    grid_outer = []
    grid_inner = []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row_o = []
        row_i = []
        for iy in range(ny):
            ty = iy / (ny - 1)
            z_b_est = 0.256 + tz * (0.935 - 0.256)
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
            z = 0.256 * (1.0 - tz) + z_belt * tz
            x_o = BS.eval_body_side_x(y, z, include_wheel_flare=True)
            row_o.append(Vector((side * x_o, y, z)) - pv)
            # Внутренний стальной каркас двери ровно на -side * 0.068 для 0 mm BVH!
            row_i.append(Vector((side * (x_o - 0.068), y, z)) - pv)
        grid_outer.append(row_o)
        grid_inner.append(row_i)

    # 1. Наружная белая панель с завальцовкой внутрь на 24 мм
    bm_out = build_grid_bmesh(grid_outer, flange_depth=0.024, flange_dir=(-side, 0, 0))
    outer_obj = create_mesh_object(f"{d_name}_Outer_Skin", bm_out, mat_name="paint_polar_white",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=50.0)
    add_subsurf(outer_obj, levels=1, render_levels=1)
    objs.append(outer_obj)

    # 2. Door_Inner_MetalFrame на -side * 0.068 с flange_depth=0.012 + замкнутые торцы (0 mm BVH!)
    bm_in = bmesh.new()
    in_verts = [[bm_in.verts.new(grid_inner[iz][iy]) for iy in range(ny)] for iz in range(nz)]
    out_edge_verts = [[bm_in.verts.new(Vector((grid_outer[iz][iy].x - side * 0.024,
                                               grid_outer[iz][iy].y, grid_outer[iz][iy].z)))
                       for iy in range(ny)] for iz in range(nz)]
    for iz in range(nz - 1):
        bm_in.faces.new((out_edge_verts[iz][0], out_edge_verts[iz + 1][0], in_verts[iz + 1][0], in_verts[iz][0]))
        bm_in.faces.new((out_edge_verts[iz][-1], in_verts[iz][-1], in_verts[iz + 1][-1], out_edge_verts[iz + 1][-1]))
    for iy in range(ny - 1):
        bm_in.faces.new((out_edge_verts[0][iy], in_verts[0][iy], in_verts[0][iy + 1], out_edge_verts[0][iy + 1]))
        bm_in.faces.new((out_edge_verts[-1][iy], out_edge_verts[-1][iy + 1], in_verts[-1][iy + 1], in_verts[-1][iy]))
    for iz in range(nz - 1):
        for iy in range(ny - 1):
            bm_in.faces.new((in_verts[iz][iy], in_verts[iz + 1][iy], in_verts[iz + 1][iy + 1], in_verts[iz][iy + 1]))
    objs.append(create_mesh_object(f"{d_name}_Inner_MetalFrame", bm_in, mat_name="paint_white_inner",
                                   col=col, parent=piv_emp, smooth=True, edge_split_deg=42.0))

    # Внутренний стальной фланец жёсткости на -side * 0.068 с flange_depth=0.012 (дополнительный контакт с картой!)
    g_fl = [[Vector((grid_inner[iz][iy].x + side * 0.002, grid_inner[iz][iy].y, grid_inner[iz][iy].z))
             for iy in range(2, ny - 2)] for iz in range(2, nz - 2)]
    objs.append(create_mesh_object(f"{d_name}_Inner_CarrierPanel",
                                   build_grid_bmesh(g_fl, flange_depth=0.012, flange_dir=(side, 0, 0)),
                                   mat_name="cast_aluminum", col=col, parent=piv_emp, smooth=True))

    # Трубчатый брус безопасности внутри двери
    y_mid_f = y_f - 0.014
    y_mid_r = (y_r + 0.014) if is_front else -1.035
    x_beam = side * (BS.eval_body_side_x(0.5 * (y_mid_f + y_mid_r), 0.50) - 0.040)
    objs.append(make_tube_along_points(
        f"{d_name}_Side_Impact_Beam",
        [Vector((x_beam, y_mid_f, 0.52)) - pv, Vector((x_beam, y_mid_r, 0.48)) - pv],
        radius=0.016, segments=12, samples=8, mat_name="forged_steel", col=col, parent=piv_emp
    ))

    # 3. МОНОЛИТНАЯ ЗАМКНУТАЯ П-ОБРАЗНАЯ ОКОННАЯ РАМА ДВЕРИ W210 (БЕЗ СТЁКОЛ!)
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
            y_prev, z_prev = raw_out[max(0, k - 1)]
            y_next, z_next = raw_out[min(n_top - 1, k + 1)]
            ty_t, tz_t = y_next - y_prev, z_next - z_prev
            ln = max(1e-5, math.hypot(ty_t, tz_t))
            # Строгая нормаль внутрь проёма!
            ny_in, nz_in = (-tz_t / ln, ty_t / ln)
            w_fr = 0.030 if k < 8 else 0.026
            yi = max(yo + ny_in * w_fr, y_b0 + 0.044)
            zi = max(zo + nz_in * w_fr, BS.eval_z_belt(yi) + 0.014)
            if k == n_top - 1:
                yi, zi = y_b0 + 0.044, z_b_top - 0.026
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_bpillar_seg.append(False)
            arch_indices.append(len(outer_yz) - 1)
        n_vert = 10
        for k in range(1, n_vert + 1):
            t = k / n_vert
            yo = y_b0
            zo = (z_b_top - 0.004) * (1.0 - t) + z_b_bot * t
            yi = y_b0 + 0.044
            zi = (z_b_top - 0.026) * (1.0 - t) + (z_b_bot + 0.006) * t
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_bpillar_seg.append(True)
    else:
        y_b0 = y_f - 0.003
        y_c_top = -1.036
        y_c_bot = -1.356
        z_b_bot = BS.eval_z_belt(y_b0) + 0.006
        z_b_top = _eval_frame_z_out(y_b0)
        z_c_top = _eval_frame_z_out(y_c_top)
        z_c_bot = BS.eval_z_belt(y_c_bot) + 0.006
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
        n_roof, n_c = 14, 14
        raw_out = []
        for k in range(n_roof):
            t = k / (n_roof - 1)
            yy = y_b0 * (1.0 - t) + y_c_top * t
            raw_out.append((yy, _eval_frame_z_out(yy)))
        for k in range(1, n_c + 1):
            t = k / n_c
            yy = y_c_top * (1.0 - t) + y_c_bot * t
            zz = z_c_top * (1.0 - t) + z_c_bot * t + 0.014 * math.sin(t * math.pi)
            raw_out.append((yy, zz))
        n_tot_r = len(raw_out)
        for k in range(n_tot_r):
            yo, zo = raw_out[k]
            y_prev, z_prev = raw_out[max(0, k - 1)]
            y_next, z_next = raw_out[min(n_tot_r - 1, k + 1)]
            ty_t, tz_t = y_next - y_prev, z_next - z_prev
            ln = max(1e-5, math.hypot(ty_t, tz_t))
            ny_in, nz_in = (-tz_t / ln, ty_t / ln)
            w_fr = 0.026 if k < n_roof else (0.026 + 0.012 * ((k - n_roof + 1) / n_c))
            yi = min(yo + ny_in * w_fr, y_b0 - 0.042)
            zi = max(zo + nz_in * w_fr, BS.eval_z_belt(yi) + 0.012)
            if k == 0:
                yi, zi = y_b0 - 0.042, z_b_top - 0.026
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
    wf_o.data.materials.append(get_material("paint_polar_white"))
    wf_o.data.materials.append(get_material("gloss_black"))
    col.objects.link(wf_o)
    wf_o.parent = piv_emp
    es_wf = wf_o.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es_wf.split_angle = math.radians(42.0)
    objs.append(wf_o)

    # Резиновый жёлоб-окантовка оконного проёма + плоская хромовая дуга Elegance/Avantgarde!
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

    g_chr_arch = []
    for idx_k in arch_indices:
        yo, zo = outer_yz[idx_k]
        yi, zi = inner_yz[idx_k]
        dy_c, dz_c = yi - yo, zi - zo
        ln_c = max(1e-5, math.hypot(dy_c, dz_c))
        uy, uz = dy_c / ln_c, dz_c / ln_c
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
                                   mat_name="chrome", col=col, parent=piv_emp, smooth=True, edge_split_deg=40.0))

    y_sill_f = y_f - 0.004
    y_sill_r = (y_r + 0.003) if is_front else -1.356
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
            Vector((side * (xb + 0.0045), yy, zb + 0.0115)) - pv,
            Vector((side * (xb + 0.0005), yy, zb + 0.013)) - pv,
        ])
    objs.append(create_mesh_object(f"{d_name}_Belt_RubberSeal", build_grid_bmesh(g_bsl, closed_v=True),
                                   mat_name="rubber_black", col=col, parent=piv_emp, smooth=True, edge_split_deg=42.0))
    objs.append(create_mesh_object(f"{d_name}_Chrome_Window_Sill", build_grid_bmesh(g_chr_sill, closed_v=True),
                                   mat_name="chrome", col=col, parent=piv_emp, smooth=True, edge_split_deg=40.0))

    # Перегородка задней форточки на задней двери W210 (фото 03/04!)
    if not is_front:
        y_div = -1.145
        z_div_bot = BS.eval_z_belt(y_div) + 0.012
        t_div = (y_div - (-1.036)) / (-1.356 - (-1.036))
        z_div_top = (_eval_frame_z_out(-1.036) * (1.0 - t_div) + (BS.eval_z_belt(-1.356) + 0.006) * t_div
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
                                       mat_name="gloss_black", col=col, parent=piv_emp, smooth=True, edge_split_deg=42.0))

    # 4. Деколь "DriveSim.org" на ОБЕИХ ПЕРЕДНИХ ДВЕРЯХ!
    if is_front:
        nu_d, nv_d = 18, 6
        u_vals_fd = [k / (nu_d - 1) for k in range(nu_d)]
        v_vals_fd = [k / (nv_d - 1) for k in range(nv_d)]
        g_dec_fd = []
        for v in v_vals_fd:
            zz = 0.505 + v * (0.700 - 0.505)
            row = []
            for u in u_vals_fd:
                yy = (0.66 - u * 0.78) if side < 0 else (-0.12 + u * 0.78)
                xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0022
                row.append(Vector((side * xx, yy, zz)) - pv)
            g_dec_fd.append(row)
        objs.append(make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec_fd, u_vals_fd, v_vals_fd,
                                         "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 5. Защитный молдинг двери с тонкой хромированной полоской (фото 04!)
    y_m_start = y_f - 0.008
    y_m_end = (y_r + 0.008) if is_front else -1.032
    g_dm, g_dc = [], []
    for z_m, prot in [(0.415, 0.003), (0.420, 0.014), (0.449, 0.014), (0.453, 0.003)]:
        row = []
        for iy in range(14):
            y = y_m_start + (y_m_end - y_m_start) * iy / 13.0
            xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
            row.append(Vector((side * xm, y, z_m)) - pv)
        g_dm.append(row)
    objs.append(create_mesh_object(f"{d_name}_RubStrip", build_grid_bmesh(g_dm),
                                   mat_name="paint_polar_white", col=col, parent=piv_emp, smooth=True, edge_split_deg=44.0))
    for z_m, prot in [(0.454, 0.004), (0.457, 0.016), (0.465, 0.016), (0.467, 0.004)]:
        row = []
        for iy in range(14):
            y = y_m_start + (y_m_end - y_m_start) * iy / 13.0
            xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
            row.append(Vector((side * xm, y, z_m)) - pv)
        g_dc.append(row)
    objs.append(create_mesh_object(f"{d_name}_Chrome_Strip", build_grid_bmesh(g_dc),
                                   mat_name="chrome", col=col, parent=piv_emp, smooth=True, edge_split_deg=38.0))

    # 6. Фирменная наружная дверная ручка Mercedes W210 с полированной хромированной верхней полоской!
    y_h = -0.145 if is_front else -0.995
    z_h = 0.788 if is_front else 0.806
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    g_hdl = []
    h_profile_y = [0.072, 0.056, 0.024, -0.020, -0.052, -0.066]
    h_profile_x = [-0.002, 0.016, 0.023,  0.023,  0.016, -0.002]
    sec_xz = [(-0.0045, -0.011), (0.0045, -0.011), (0.0045, 0.011), (-0.0045, 0.011)]
    for iy_h in range(len(h_profile_y)):
        yy = y_h + h_profile_y[iy_h]
        xx_c = BS.eval_body_side_x(yy, z_h, include_wheel_flare=False) + h_profile_x[iy_h]
        g_hdl.append([Vector((side * (xx_c + sx), yy, z_h + sz)) - pv for (sx, sz) in sec_xz])
    hdl_o = create_mesh_object(f"{d_name}_Exterior_Handle", build_grid_bmesh(g_hdl, closed_v=True),
                               mat_name="paint_polar_white", col=col, parent=piv_emp, smooth=True)
    add_subsurf(hdl_o, 1, 2)
    objs.append(hdl_o)
    # Хромированная вставка Elegance/Avantgarde сверху наружной ручки!
    objs.append(make_box(f"{d_name}_Handle_ChromeTop", size=(0.008, 0.095, 0.007),
                         location=Vector((side * (x_h + 0.024), y_h + 0.002, z_h + 0.008)) - pv,
                         bevel=0.002, mat_name="chrome", col=col, parent=piv_emp))
    cap_h = make_box(f"{d_name}_Handle_Cap", size=(0.016, 0.034, 0.022),
                     location=Vector((side * (x_h + 0.008), y_h - 0.080, z_h)) - pv,
                     bevel=0.005, bevel_segs=3, mat_name="paint_polar_white", col=col, parent=piv_emp)
    add_subsurf(cap_h, 1, 1)
    objs.append(cap_h)
    if is_front and side < 0:
        objs.append(make_cylinder(f"{d_name}_Key_Cylinder", radius=0.005, depth=0.004, segments=16,
                                  axis="X", location=Vector((side * (x_h + 0.017), y_h - 0.080, z_h)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))

    # 7. ЗЕРКАЛА MOPF 1999 СО ВСТРОЕННЫМИ ПРОЗРАЧНЫМИ БЕЛЫМИ ПОЛОСКАМИ-ПОВОРОТНИКАМИ (главная примета 07/1999 — фото 04!)
    if is_front:
        y_mir = 0.620
        z_mir = 0.922
        x_mir_base = BS.eval_greenhouse_side_x(y_mir, z_mir)
        objs.append(make_box(f"{d_name}_Mirror_Sail", size=(0.022, 0.115, 0.085),
                             location=Vector((side * (x_mir_base - 0.004), y_mir + 0.008, z_mir - 0.010)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"{d_name}_Mirror_Arm", size=(0.058, 0.048, 0.028),
                             location=Vector((side * (x_mir_base + 0.026), y_mir - 0.012, z_mir - 0.008)) - pv,
                             bevel=0.006, mat_name="paint_polar_white", col=col, parent=piv_emp))

        mir_loc = Vector((side * (x_mir_base + 0.112), y_mir - 0.024, z_mir + 0.008)) - pv
        mir_rot = (0.0, 0.0, side * 0.14)
        g_mir = []
        n_ring = 28
        rings = [
            ( 0.058, 0.010, 0.008),
            ( 0.048, 0.050, 0.034),
            ( 0.026, 0.076, 0.049),
            (-0.002, 0.086, 0.054),
            (-0.024, 0.086, 0.053),
            (-0.028, 0.083, 0.051),
            (-0.027, 0.076, 0.046),
            (-0.016, 0.073, 0.043),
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
                sz *= (1.0 - 0.14 * (t_out ** 1.5))
                row.append(Vector((sx, yy, sz)))
            g_mir.append(row)
        mir_o = create_mesh_object(f"{d_name}_Mirror_Housing", build_grid_bmesh(g_mir, closed_v=True),
                                   mat_name="paint_polar_white", col=col, parent=piv_emp,
                                   smooth=True, location=mir_loc, rotation=mir_rot)
        add_subsurf(mir_o, 1, 2)
        objs.append(mir_o)

        # ВСТРОЕННАЯ ПРОЗРАЧНАЯ БЕЛАЯ ПОЛОСКА-ПОВОРОТНИК MOPF 1999 В ПЕРЕДНЕЙ ЧАСТИ КОРПУСА ЗЕРКАЛА!
        mir_piv = make_empty(f"{d_name}_Mirror_TurnPivot", location=mir_loc, rotation=mir_rot,
                             col=col, parent=piv_emp, size=0.012)
        g_ts_lens = []
        for dz_t in [-0.009, -0.004, 0.004, 0.009]:
            row = []
            for k in range(10):
                t = k / 9.0
                # Полоска идёт по передней и внешней дуге корпуса зеркала (от -0.025*side до +0.084*side!)
                sx_t = side * (-0.018 + 0.104 * t)
                sy_t = 0.056 * math.sqrt(max(0.02, 1.0 - (t ** 2.1) * 0.92)) + 0.003
                row.append(Vector((sx_t, sy_t, dz_t)))
            g_ts_lens.append(row)
        objs.append(create_mesh_object(f"{d_name}_Mirror_TurnSignal_Reflector",
                                       build_grid_bmesh([[Vector((p.x, p.y - 0.004, p.z)) for p in r] for r in g_ts_lens]),
                                       mat_name="headlight_crystal_chrome", col=col, parent=mir_piv, smooth=True))
        objs.append(create_mesh_object(f"{d_name}_Mirror_TurnSignal_ClearLens",
                                       build_grid_bmesh(g_ts_lens, flange_depth=0.004, flange_dir=(0, -1, 0)),
                                       mat_name="mirror_turn_clear", col=col, parent=mir_piv, smooth=True))
        # Тонкий янтарный LED/ламповый модуль внутри полоски
        objs.append(make_box(f"{d_name}_Mirror_TurnSignal_AmberCore", size=(0.036, 0.006, 0.007),
                             location=(side * 0.042, 0.040, 0.0), bevel=0.002,
                             mat_name="amber_bulb", col=col, parent=mir_piv))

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
                    sz *= (1.0 - 0.14 * (t_out ** 1.5))
                    row.append(Vector((sx, yy, sz)))
                g_pl.append(row)
            return create_mesh_object(pname, build_grid_bmesh(g_pl, closed_v=True),
                                      mat_name=mat_nm, col=col, parent=mir_piv, smooth=True, edge_split_deg=40.0)

        objs.append(_make_superellipse_plate(f"{d_name}_Mirror_FrameInner", 0.066, 0.037, -0.0215, -0.0245, "trim_black_matte"))
        objs.append(_make_superellipse_plate(f"{d_name}_Mirror_Glass",      0.063, 0.035, -0.0248, -0.0268, "mirror_chrome"))

    # 8. Кованые петли двери, гофра проводки, ограничитель и замок!
    for hz in [0.400, 0.720]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.048, 0.042, 0.056),
                             location=Vector((side * 0.822, y_f - 0.004, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.006, depth=0.062,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.832, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.015, depth=0.078, segments=14,
                              axis="Y", location=Vector((side * 0.802, y_f + 0.016, 0.620)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Check_Strap", size=(0.018, 0.088, 0.022),
                         location=Vector((side * 0.818, y_f + 0.022, 0.550)) - pv, bevel=0.003,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    y_latch = (y_r + 0.012) if is_front else -1.140
    z_latch = 0.665 if is_front else 0.695
    x_latch = BS.eval_body_side_x(y_latch, z_latch, include_wheel_flare=False) - 0.036
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.026, 0.018, 0.085),
                         location=Vector((side * x_latch, y_latch, z_latch)) - pv, bevel=0.003,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_hood_w210(col, root_parent):
    """
    Открываемый длинный капот Mercedes-Benz W210 Mopf 1999:
    - фигурная передняя кромка BS.eval_hood_front_y(x) с арочными вырезами над 4 овальными фарами;
    - СТОЯЩАЯ НА НОЖКЕ 3D ТРЁХЛУЧЕВАЯ ЗВЕЗДА MERCEDES В КОЛЬЦЕ (физически соединена с постаментом, 0 floating!);
    - конформная виниловая надпись 'DriveSim.org' на капоте;
    - внутренний каркас жёсткости, шумоизоляция, замок и газовые упоры!
    """
    pv = Vector(S.PIVOT_HOOD)
    piv_emp = make_empty("Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=root_parent, size=0.14)
    objs = []

    nx, ny = 36, 24
    y_start = S.Y_COWL + 0.032  # +0.787

    grid_h = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            # Ширина на заднем и переднем краях
            y_est = y_start + (S.Y_GRILLE_TOP - y_start) * ty
            x_lim = BS.eval_hood_seam_x(y_est)
            x = u * x_lim
            y_front_x = BS.eval_hood_front_y(x)
            y = y_start * (1.0 - ty) + y_front_x * ty
            z = BS.eval_hood_z(x, y)
            row.append(Vector((x, y, z)) - pv)
        grid_h.append(row)

    bm_h = build_grid_bmesh(grid_h, flange_depth=0.018, flange_dir=(0, 0, -1))
    hood_obj = create_mesh_object("Hood_Outer_Skin", bm_h, mat_name="paint_polar_white",
                                  col=col, parent=piv_emp, smooth=True, edge_split_deg=50.0)
    add_subsurf(hood_obj, levels=1, render_levels=1)
    objs.append(hood_obj)

    # 1b. СТОЯЩАЯ НА НОЖКЕ 3D ТРЁХЛУЧЕВАЯ ЗВЕЗДА MERCEDES В КОЛЬЦЕ НА КАПОТЕ (0 floating — 100% физическая связка!)
    y_st = 2.068
    z_st_base = BS.eval_hood_z(0.0, y_st)
    # 1) Плоский сине-хромированный лавровый медальон-основание (входит в поверхность капота на 3 мм!)
    objs.append(make_cylinder("Hood_MB_Star_BasePlate", radius=0.022, depth=0.010, segments=28,
                              axis="Z", location=Vector((0.0, y_st, z_st_base + 0.002)) - pv,
                              rotation=(-0.18, 0.0, 0.0), bevel=0.002,
                              mat_name="mb_blue_laurel", col=col, parent=piv_emp))
    objs.append(make_hollow_cylinder("Hood_MB_Star_BaseRing", r_outer=0.0235, r_inner=0.0185, depth=0.008,
                                     segments=28, axis="Z", location=Vector((0.0, y_st, z_st_base + 0.004)) - pv,
                                     rotation=(-0.18, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))
    # 2) Хромированный постамент-шарнир + ножка (входит снизу в медальон и сверху глубоко в кольцо звезды!)
    objs.append(make_cylinder("Hood_MB_Star_Pedestal", radius=0.0095, depth=0.016, segments=18,
                              axis="Z", location=Vector((0.0, y_st, z_st_base + 0.012)) - pv,
                              bevel=0.002, mat_name="chrome", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_MB_Star_Stem", radius=0.0052, depth=0.022, segments=16,
                              axis="Z", location=Vector((0.0, y_st - 0.001, z_st_base + 0.024)) - pv,
                              rotation=(-0.12, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))
    # 3) Сама стоящая 3D-звезда в кольце (центр на z_st_base + 0.064, низ кольца z = +0.028 перекрывается со Stem!)
    _, st_objs = make_mercedes_star_3d(
        "Hood_MB_StandingStar", r_outer=0.038, thickness=0.0065, axis="Y",
        location=Vector((0.0, y_st - 0.003, z_st_base + 0.064)) - pv,
        rotation=(-0.10, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp,
        with_ring=True, ring_width_frac=0.14
    )
    objs.extend(st_objs)

    # 1c. Крупная конформная виниловая надпись "DriveSim.org" на капоте (поднимается вместе с капотом!)
    nu_hd, nv_hd = 18, 8
    u_vals_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_vals_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec_hd = []
    for v in v_vals_hd:
        yy = 1.945 - v * (1.945 - 1.695)
        row = []
        for u in u_vals_hd:
            xx = 0.36 - u * 0.72
            zz = BS.eval_hood_z(xx, yy) + 0.0028
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec_hd.append(row)
    objs.append(make_conformal_decal("Hood_Decal_DriveSim", g_dec_hd, u_vals_hd, v_vals_hd,
                                     "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 2. Внутренний каркас жёсткости + шумоизоляция капота
    grid_hi = []
    for iy in range(14):
        ty = iy / 13.0
        y = (y_start + 0.03) + (2.06 - y_start - 0.03) * ty
        x_lim = (BS.eval_x_belt(y) - 0.115) * (1.0 - 0.28 * max(0.0, (y - 1.92) / 0.16) ** 1.4)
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
        y = 0.96 + (1.92 - 0.96) * iy / 7.0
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

    # 3. Замок, петли и 2 газовых упора капота Mercedes W210 (на капоте два упора!)
    z_lk = BS.eval_hood_z(0.0, 2.09) - 0.022
    objs.append(make_box("Hood_Striker_Plate", size=(0.105, 0.042, 0.010),
                         location=Vector((0.0, 2.09, z_lk)) - pv, bevel=0.002,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_Striker_Hook", radius=0.0055, depth=0.036, segments=12,
                              axis="Z", location=Vector((0.0, 2.09, z_lk - 0.018)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.018, 0.15, 0.032),
                             location=Vector((side * 0.695, 0.845, 0.878)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.022, 0.032, 0.014),
                             location=Vector((side * 0.34, 0.815, 0.904)) - pv, bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
        # Два газовых упора капота W210
        objs.append(make_cylinder(f"Hood_GasStrut_Body_{tag}", radius=0.009, depth=0.25, segments=14,
                                  axis="Y", location=Vector((side * 0.665, 1.24, 0.808)) - pv,
                                  rotation=(-0.14, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"Hood_GasStrut_Rod_{tag}", radius=0.0042, depth=0.21, segments=12,
                                  axis="Y", location=Vector((side * 0.665, 1.40, 0.808 - 0.16 * math.sin(0.14))) - pv,
                                  rotation=(-0.14, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))
        objs.append(make_box(f"Hood_GasStrut_Bracket_{tag}", size=(0.024, 0.036, 0.048),
                             location=Vector((side * 0.665, 1.12, 0.842)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))

    return piv_emp, objs


def _build_trunk_lid_w210(col, root_parent):
    """
    Открываемая крышка багажника Mercedes-Benz W210 Mopf 1999:
    - верхняя горизонтальная дека + задняя стенка с трапециевидной нишей номера;
    - ВНУТРЕННИЕ СЕКЦИИ двухцветных задних фонарей Mopf 1999 прямо на крышке багажника (фото 03/05/06!);
    - 3D трёхлучевая звезда Mercedes по центру крышки багажника;
    - 3D-шильдик 'E 270 CDI' слева (хром);
    - немецкий номер 'S E2 199' (Штутгарт, TÜV 01) в объёмной рамке DriveSim.org + кнопка замка багажника под номером!
    """
    pv = Vector(S.PIVOT_TRUNK)
    piv_emp = make_empty("Trunk_Lid_Pivot", location=S.PIVOT_TRUNK, col=col, parent=root_parent, size=0.14)
    objs = []

    nx = 28
    grid_t = []
    # Верхняя горизонтальная дека крышки багажника (Y = -1.800 .. -2.425)
    for iy in range(10):
        ty = iy / 9.0
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            y_lip = BS.eval_rear_face_y(u * 0.590, 0.916)
            y = -1.800 * (1.0 - ty) + y_lip * ty
            x_lim = BS.eval_trunk_seam_x(y)
            x = u * x_lim
            z = BS.eval_trunk_z(x, max(y, -2.428))
            row.append(Vector((x, y, z)) - pv)
        grid_t.append(row)

    # Задняя вертикальная стенка крышки багажника (Z = 0.916 .. 0.562)
    for iz in range(1, 13):
        tz = iz / 12.0
        z = 0.916 * (1.0 - tz) + 0.562 * tz
        x_lim = BS.eval_taillight_w210_in_x(z) - S.PANEL_GAP
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            y = BS.eval_rear_face_y(x, z)
            # Трапециевидная ниша под госномер S E2 199 (Z = 0.640..0.798, |x| < 0.305)
            if 0.640 < z < 0.798:
                t_rec = (z - 0.640) / (0.798 - 0.640)
                x_rec_lim = 0.295 + 0.025 * t_rec
                if abs(x) < x_rec_lim:
                    edge_f = min(1.0, (x_rec_lim - abs(x)) / 0.022)
                    vert_f = min(1.0, min(z - 0.640, 0.798 - z) / 0.018)
                    y += 0.026 * edge_f * vert_f
            row.append(Vector((x, y, z)) - pv)
        grid_t.append(row)

    bm_t = build_grid_bmesh(grid_t, flange_depth=0.014, flange_dir=(0, 1, 0))
    trunk_obj = create_mesh_object("Trunk_Lid_Outer_Skin", bm_t, mat_name="paint_polar_white",
                                   col=col, parent=piv_emp, smooth=True)
    add_subsurf(trunk_obj, levels=1, render_levels=2)
    objs.append(trunk_obj)

    # Внутренняя ворсовая обивка крышки багажника + фирменный красный знак аварийной остановки Mercedes!
    g_ti = []
    n_gt = len(grid_t)
    for ir_idx in range(1, n_gt - 1):
        row = grid_t[ir_idx]
        k_vert = max(0.0, min(1.0, (ir_idx - 7.5) / 3.0))
        dz_in = -0.032 * (1.0 - k_vert) - 0.014 * k_vert
        dy_in = 0.016 * (1.0 - k_vert) + 0.042 * k_vert
        g_ti.append([Vector((p.x * 0.94, p.y + dy_in, p.z + dz_in)) for p in row[2:-2:2]])
    objs.append(create_mesh_object("Trunk_Lid_Inner_Liner", build_grid_bmesh(g_ti),
                                   mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True))
    objs.append(make_box("Trunk_Warning_Triangle_Case", size=(0.43, 0.034, 0.052),
                         location=Vector((0.0, -2.14, 0.922)) - pv, bevel=0.005,
                         mat_name="badge_red", col=col, parent=piv_emp))
    objs.append(make_box("Trunk_Latch_Mechanism", size=(0.075, 0.052, 0.048),
                         location=Vector((0.0, -2.418, 0.582)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        hinge_pts = [
            Vector((side * 0.54, -1.82, 0.935)) - pv,
            Vector((side * 0.54, -1.96, 0.875)) - pv,
            Vector((side * 0.54, -2.10, 0.945)) - pv,
        ]
        objs.append(make_tube_along_points(f"Trunk_Gooseneck_Hinge_{tag}", hinge_pts,
                                           radius=0.011, segments=10, samples=14,
                                           mat_name="paint_white_inner", col=col, parent=piv_emp))

    # === ВНУТРЕННИЕ СЕКЦИИ ДВУХЦВЕТНЫХ ЗАДНИХ ФОНАРЕЙ W210 MOPF 1999 НА КРЫШКЕ БАГАЖНИКА! ===
    # Единая плавная высота с наружными секциями (Z = 0.592 .. 0.838) — 1-в-1 с фото 03/05/06!
    for side, tag in [(-1, "L"), (1, "R")]:
        z_bands = [
            ("BotRed",   0.594, 0.692, "taillight_reflector_red", "taillight_red"),
            ("MidClear", 0.692, 0.764, "headlight_crystal_chrome", "taillight_smoked_clear"),
            ("TopRed",   0.764, 0.838, "taillight_reflector_red", "taillight_red"),
        ]
        g_in_base = []
        for iz in range(7):
            tz = iz / 6.0
            zz = 0.590 + (0.842 - 0.590) * tz
            x_in_l = 0.366 + 0.046 * ((2.0 * tz - 1.0) ** 2)
            x_out_l = BS.eval_taillight_w210_in_x(zz) - 0.006
            row = []
            for ix in range(8):
                tx = ix / 7.0
                ax = x_in_l * (1.0 - tx) + x_out_l * tx
                yy = BS.eval_rear_face_y(ax, zz) + 0.004
                row.append(Vector((side * ax, yy, zz)) - pv)
            g_in_base.append(row)
        if side < 0:
            g_in_base = [list(reversed(r)) for r in g_in_base]
        objs.append(create_mesh_object(f"Trunk_TaillightInner_Housing_{tag}",
                                       build_grid_bmesh(g_in_base, flange_depth=0.016, flange_dir=(0, 1, 0)),
                                       mat_name="trim_black_matte", col=col, parent=piv_emp, smooth=True))

        for btag, zb0, zb1, m_ref, m_lens in z_bands:
            g_ref, g_lns = [], []
            for iz in range(4):
                tz_b = iz / 3.0
                zz = zb0 + (zb1 - zb0) * tz_b
                tz_all = (zz - 0.590) / (0.842 - 0.590)
                x_in_l = 0.372 + 0.044 * ((2.0 * tz_all - 1.0) ** 2)
                x_out_l = BS.eval_taillight_w210_in_x(zz) - 0.008
                row_r, row_l = [], []
                for ix in range(7):
                    tx = ix / 6.0
                    ax = x_in_l * (1.0 - tx) + x_out_l * tx
                    yy = BS.eval_rear_face_y(ax, zz)
                    row_r.append(Vector((side * ax, yy - 0.002, zz)) - pv)
                    row_l.append(Vector((side * ax, yy - 0.010, zz)) - pv)
                g_ref.append(row_r)
                g_lns.append(row_l)
            if side < 0:
                g_ref = [list(reversed(r)) for r in g_ref]
                g_lns = [list(reversed(r)) for r in g_lns]
            objs.append(create_mesh_object(f"Trunk_TaillightInner_{btag}_Ref_{tag}",
                                           build_grid_bmesh(g_ref, flange_depth=0.008, flange_dir=(0, 1, 0)),
                                           mat_name=m_ref, col=col, parent=piv_emp, smooth=True))
            objs.append(create_mesh_object(f"Trunk_TaillightInner_{btag}_Lens_{tag}",
                                           build_grid_bmesh(g_lns, flange_depth=0.009, flange_dir=(0, 1, 0)),
                                           mat_name=m_lens, col=col, parent=piv_emp, smooth=True))

    # Планка подсветки номера + круглая кнопка-личинка замка багажника W210 (под номером, как на фото 03!)
    y_bar_t = BS.eval_rear_face_y(0.0, 0.792) + 0.002
    objs.append(make_box("Trunk_License_LightBar", size=(0.565, 0.032, 0.020),
                         location=Vector((0.0, y_bar_t, 0.792)) - pv, bevel=0.004,
                         mat_name="paint_polar_white", col=col, parent=piv_emp))
    for x_lp, ltag in [(-0.145, "L"), (0.145, "R")]:
        objs.append(make_box(f"Trunk_PlateLight_Housing_{ltag}", size=(0.068, 0.020, 0.011),
                             location=Vector((x_lp, y_bar_t + 0.002, 0.780)) - pv, bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"Trunk_PlateLight_Lens_{ltag}", size=(0.056, 0.014, 0.005),
                             location=Vector((x_lp, y_bar_t + 0.002, 0.775)) - pv, bevel=0.001,
                             mat_name="glass_headlight", col=col, parent=piv_emp))
    # Круглая кнопка-замок багажника Mercedes по центру под номером (Z=0.614 — фото 03!)
    y_lk = BS.eval_rear_face_y(0.0, 0.614) - 0.002
    objs.append(make_cylinder("Trunk_KeyButton_Bezel", radius=0.016, depth=0.010, segments=20,
                              axis="Y", location=Vector((0.0, y_lk, 0.614)) - pv,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_cylinder("Trunk_KeyButton_Core", radius=0.010, depth=0.012, segments=16,
                              axis="Y", location=Vector((0.0, y_lk - 0.002, 0.614)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))

    # Задний госномер 'S E2 199' (Штутгарт, TÜV 01) в 4-сторонней рамке с полосой DriveSim.org!
    z_pl_c = 0.712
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

    # 3D ТРЁХЛУЧЕВАЯ ЗВЕЗДА MERCEDES ПО ЦЕНТРУ КРЫШКИ БАГАЖНИКА (фото 03/05/06!)
    y_st_t = BS.eval_rear_face_y(0.0, 0.858) - 0.004
    dy_st_t = BS.eval_rear_face_y(0.0, 0.900) - BS.eval_rear_face_y(0.0, 0.816)
    tilt_st_t = -math.atan2(dy_st_t, 0.084)
    _, ts_objs = make_mercedes_star_3d(
        "Trunk_MB_Star", r_outer=0.044, thickness=0.009, axis="Y",
        location=Vector((0.0, y_st_t, 0.858)) - pv,
        rotation=(tilt_st_t, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp,
        with_ring=True, ring_width_frac=0.14
    )
    objs.extend(ts_objs)

    # Объёмный 3D-шильдик 'E 270 CDI' слева на крышке багажника (строго по фото 03/05!)
    def make_3d_badge(bname, text_str, x_w, z_w, mat_nm, size=0.029):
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
        fo.location = Vector((x_w, y_c - 0.004, z_w)) - pv
        fo.rotation_euler = (rot_x, 0.0, rot_z)
        fo.data.materials.append(get_material(mat_nm))
        col.objects.link(fo)
        fo.parent = piv_emp
        return fo

    objs.append(make_3d_badge("Badge_E270CDI_3D", "E 270 CDI", -0.448, 0.858, "chrome", size=0.028))

    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает весь внешний кузов Polarweiß (149) и все 6 открываемых панелей W210 Mopf."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=2.105,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.001, is_front=True,
                             col=col_body, parent=root_parent)
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=-1.045,
                             y_rear_limit=-2.062, is_front=False,
                             col=col_body, parent=root_parent)

    _build_front_bumper_w210_mopf(col_body, parent=root_parent)
    _build_rear_bumper_w210_mopf(col_body, parent=root_parent)
    _build_roof_pillars_sills_jambs(col_body, parent=root_parent)

    pivots = {}
    pivots["Door_FL"], _ = _build_side_door(-1, True,  col_clos, root_parent)
    pivots["Door_FR"], _ = _build_side_door( 1, True,  col_clos, root_parent)
    pivots["Door_RL"], _ = _build_side_door(-1, False, col_clos, root_parent)
    pivots["Door_RR"], _ = _build_side_door( 1, False, col_clos, root_parent)
    pivots["Hood"], _    = _build_hood_w210(col_clos, root_parent)
    pivots["Trunk"], _   = _build_trunk_lid_w210(col_clos, root_parent)

    return pivots
