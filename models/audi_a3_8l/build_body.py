# -*- coding: utf-8 -*-
"""
Построение Class-A кузова 5-дверного хэтчбека Audi A3 (8L, 1999) платформы PQ34
и всех 6 открываемых панелей (4 двери с монолитными оконными рамками, гладкий капот Audi
без выреза, наклонная 5-я дверь хэтчбека на верхних петлях):
- фирменное 3-е малое боковое окно за задней дверью перед массивной C-стойкой Audi A3 8L (без рейлингов!);
- окрашенные в цвет кузова утопленные откидные ручки дверей, молдинги, овальные оранжевые повторители,
  скруглённо-квадратный лючок бензобака на правом крыле;
- 3D 4 переплетённых хромированных кольца Audi на 5-й двери, 3D-шильдики A3 и 1.9 TDI (красная I),
  ингольштадтский номер IN A3 199 в нише 5-й двери, крупные деколи DriveSim.org;
- 100% открытый обзор в салон (без оконных стёкол!), реальные зазоры 3.5 мм и 0 висящих деталей!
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
    """Тонкая конформная виниловая деколь по сетке точек (nv x nu) с точными явными UV."""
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


def make_audi_4rings(prefix, r_outer, r_inner, depth, pitch, axis="Y",
                     location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                     col=None, parent=None, segments=32,
                     back_bar=True, back_dir=-1.0, back_depth=0.012):
    """
    Строит культовую объёмную 3D-эмблему из ЧЕТЫРЁХ переплетённых хромированных колец Audi!
    Каждое кольцо имеет плавное скруглённое тороидальное сечение для реалистичных бликов,
    а тонкая скрытая монтажная перемычка сзади жёстко крепит все 4 кольца к решётке/двери (0 мм BVH!).
    """
    piv = make_empty(f"{prefix}_Pivot", location=location, rotation=rotation,
                     col=col, parent=parent, size=0.015)
    objs = []
    r_mid = 0.5 * (r_outer + r_inner)
    r_tube_r = 0.5 * (r_outer - r_inner)
    r_tube_d = 0.5 * depth
    n_sec = 12

    for i_ring in range(4):
        offset_lat = (i_ring - 1.5) * pitch
        grid_r = []
        for ia in range(segments):
            ang = 2.0 * math.pi * ia / segments
            ca, sa = math.cos(ang), math.sin(ang)
            row = []
            for isec in range(n_sec):
                phi = 2.0 * math.pi * isec / n_sec
                rc = r_mid + r_tube_r * math.cos(phi)
                dc = r_tube_d * math.sin(phi)
                if axis == "Y":
                    p = Vector((offset_lat + rc * ca, dc, rc * sa))
                elif axis == "X":
                    p = Vector((dc, offset_lat + rc * ca, rc * sa))
                else:
                    p = Vector((offset_lat + rc * ca, rc * sa, dc))
                row.append(p)
            grid_r.append(row)
        ro = create_mesh_object(f"{prefix}_Ring_{i_ring+1}",
                                build_grid_bmesh(grid_r, closed_u=True, closed_v=True),
                                mat_name="chrome", col=col, parent=piv,
                                smooth=True, edge_split_deg=None)
        objs.append(ro)

    if back_bar:
        bar_len = pitch * 3.0 + r_outer * 1.15
        bar_h = max(0.004, r_tube_r * 1.5)
        if axis == "Y":
            objs.append(make_box(f"{prefix}_MountBar",
                                 size=(bar_len, back_depth, bar_h),
                                 location=(0.0, back_dir * (r_tube_d + back_depth * 0.32), 0.0),
                                 bevel=0.001, mat_name="trim_black_matte", col=col, parent=piv))
        elif axis == "X":
            objs.append(make_box(f"{prefix}_MountBar",
                                 size=(back_depth, bar_len, bar_h),
                                 location=(back_dir * (r_tube_d + back_depth * 0.32), 0.0, 0.0),
                                 bevel=0.001, mat_name="trim_black_matte", col=col, parent=piv))
    return piv, objs


def _build_radial_fender(name, side, y_front_limit, y_rear_limit, is_front, col, parent=None):
    """
    Переднее или заднее крыло Audi A3 (8L, 1999) с чистой радиальной топологией вокруг арок,
    ровным стыком с бамперами (Z=0.540) и точной посадкой скруглённого заднего фонаря A3 8L!
    """
    y_ax = S.Y_FRONT_AXLE if is_front else S.Y_REAR_AXLE
    r_arch = S.ARCH_RADIUS_F if is_front else S.ARCH_RADIUS_R
    z_ax = S.TIRE_RADIUS

    n_ang = 40
    n_rad = 8
    ang_start = math.radians(-14.0) if is_front else math.radians(10.0)
    ang_end = math.radians(165.0) if is_front else math.radians(194.0)
    z_bumper_seam = 0.540
    phi_seam_f = math.pi - math.asin((z_bumper_seam - z_ax) / r_arch)
    phi_seam_r = math.asin((z_bumper_seam - z_ax) / r_arch)
    y_seam_arch_f = y_ax + math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))
    y_seam_arch_r = y_ax - math.sqrt(max(0.0, r_arch ** 2 - (z_bumper_seam - z_ax) ** 2))

    if is_front:
        _cy_s, _cz_s = -math.cos(phi_seam_f), math.sin(phi_seam_f)
        _s_s = (BS.eval_z_belt(1.66) - z_ax) / _cz_s
        y_belt_seam_f = min(y_front_limit, y_ax + _s_s * _cy_s)
    else:
        _cy_s, _cz_s = -math.cos(phi_seam_r), math.sin(phi_seam_r)
        _s_s = (BS.eval_z_belt(-1.72) - z_ax) / _cz_s
        y_belt_seam_r = max(y_rear_limit, y_ax + _s_s * _cy_s)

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
                y0 = y_seam_arch_f + t_seg * (1.812 - y_seam_arch_f)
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
                    y_edge = 1.825 + 0.042 * (tz_hl ** 1.15)
            elif in_rear_corner:
                t_seg = (phi_seam_r - phi) / max(1e-4, phi_seam_r - ang_start)
                y_top_cut = BS.eval_tl_side_cut_y(0.862)
                y_bot_cut = BS.eval_tl_side_cut_y(z_bumper_seam)
                y0 = y_seam_arch_r + t_seg * ((y_bot_cut + 0.022) - y_seam_arch_r)
                z0 = z_bumper_seam
                if t_seg <= 0.45:
                    u_b = t_seg / 0.45
                    y_edge = y_belt_seam_r + u_b * (y_top_cut - y_belt_seam_r)
                    z_edge = BS.eval_z_belt(y_edge)
                else:
                    on_vertical_lamp_edge = True
                    u_v = (t_seg - 0.45) / 0.55
                    z_top_tl = BS.eval_z_belt(y_top_cut)
                    z_edge = z_top_tl * (1.0 - u_v) + (z_bumper_seam + 0.003) * u_v
                    y_edge = BS.eval_tl_side_cut_y(z_edge)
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
                    s_top = (BS.eval_z_belt(y_est) - z_ax) / cz
                    if s_top > r_arch:
                        s_max = min(s_max, s_top)

                y_edge = max(y_rear_limit, min(y_front_limit, y_ax + s_max * cy))
                z_bot_e = BS.eval_z_bot(y_edge)
                if is_front and cy > 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if is_front and y_edge < y_ax - r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.204)
                if (not is_front) and cy < 0.0:
                    z_bot_e = max(z_bot_e, z_bumper_seam)
                if (not is_front) and y_edge > y_ax + r_arch * 0.85:
                    z_bot_e = max(z_bot_e, 0.204)
                z_edge = max(z_bot_e, min(BS.eval_z_belt(y_edge), z_ax + s_max * cz))

                if is_front and y_edge > 1.80:
                    tz_hl = max(0.0, min(1.0, (z_edge - z_bumper_seam) / max(0.05, BS.eval_z_belt(y_front_limit) - z_bumper_seam)))
                    y_edge = min(y_edge, 1.825 + 0.042 * (tz_hl ** 1.15))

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
    grid.append([Vector((side * (abs(p.x) - 0.020), p.y, p.z)) for p in top_row_outer])
    obj = create_mesh_object(name, build_grid_bmesh(grid), mat_name="paint_candy_white",
                             col=col, parent=parent, smooth=True, edge_split_deg=None)
    add_subsurf(obj, levels=1, render_levels=2)

    if is_front:
        # Верхняя полка переднего крыла строго по единой поверхности eval_hood_z
        g_shelf = []
        y_s0, y_s1 = S.Y_DOOR_F_FRONT + 0.002, 1.855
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
                                  mat_name="paint_candy_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=50.0)
        add_subsurf(sh_o, 1, 1)
    else:
        # Плавная белая панель-плечо заднего крыла СТРОГО НАД клиновидным верхом фонаря Audi A3 8L (1-в-1 с фото 01!)
        g_cap = []
        y_cut_top = BS.eval_tl_side_cut_y(0.862)
        for iz in range(6):
            tv = iz / 5.0
            row_c = []
            for ix in range(16):
                u = ix / 15.0
                z_bot_u = BS.eval_tl_top_z(u) - 0.003
                z_top_u = (0.922) * (1.0 - u) + (BS.eval_z_belt(y_cut_top) + 0.002) * u
                z_c = z_bot_u * (1.0 - tv) + z_top_u * tv
                x_in = BS.eval_tailgate_width_x(z_c) + S.PANEL_GAP
                x_side = BS.eval_body_side_x(y_cut_top, min(z_c, BS.eval_z_belt(y_cut_top)), include_wheel_flare=False)
                x_cor = max(x_in + 0.04, x_side - 0.046)
                if u <= 0.65:
                    t = u / 0.65
                    ax = x_in * (1.0 - t) + x_cor * t
                    yy = BS.eval_rear_face_y(ax, z_c)
                else:
                    t = (u - 0.65) / 0.35
                    ang = t * math.pi * 0.5
                    y_c = BS.eval_rear_face_y(x_cor, z_c)
                    ax = x_cor + (x_side - x_cor) * math.sin(ang)
                    yy = y_c + (y_cut_top - y_c) * (1.0 - math.cos(ang))
                row_c.append(Vector((side * ax, yy, z_c)))
            g_cap.append(row_c)
        if side < 0:
            g_cap = [list(reversed(r)) for r in g_cap]
        cap_o = create_mesh_object(f"{name}_AboveTaillightPanel",
                                   build_grid_bmesh(g_cap, flange_depth=0.018, flange_dir=(0, 1, 0)),
                                   mat_name="paint_candy_white", col=col, parent=parent,
                                   smooth=True, edge_split_deg=50.0)
        add_subsurf(cap_o, 1, 1)

    return obj


def _build_front_bumper_a3(col, parent=None):
    """
    Передний бампер Audi A3 (8L, 1999) — 1-в-1 с фото 02:
    - чистая округлая белая скорлупа Candy White (Z=0.252..0.538) с мягкой боковой линией
      под фарами и гладкой площадкой номера;
    - ШИРОКАЯ матово-чёрная нижняя юбка-спойлер (Z=0.164..0.258) с 3-секционной чёрной решёткой
      воздухозаборника во всю ширину передка!
    """
    objs = []
    n_s = 64

    def bumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.738 * math.sin(u * math.pi * 0.5))
            y = BS.eval_front_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_front_face_y(0.738, z)
            dz_f = z - S.TIRE_RADIUS
            y_arch_end = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.738 + 0.042 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Гладкая округлая белая скорлупа переднего бампера Audi A3 8L (Z=0.252..0.538)
    z_levels_w = [0.252, 0.278, 0.335, 0.398, 0.448, 0.482, 0.515, 0.538]
    grid_w = []
    for iz, z in enumerate(z_levels_w):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            a = abs(s)
            p = bumper_pt(s, z)
            # Мягкая фирменная боковая складка Audi A3 8L на уровне Z=0.448..0.482
            if iz == 4 and a > 0.34:
                k_cr = min(1.0, (a - 0.34) / 0.16)
                p.y += 0.006 * k_cr * (1.0 - max(0.0, a - 0.72) / 0.28)
            elif iz == 5 and a > 0.34:
                k_cr = min(1.0, (a - 0.34) / 0.16)
                p.y -= 0.003 * k_cr * (1.0 - max(0.0, a - 0.72) / 0.28)
            row.append(p)
        grid_w.append(row)
    row_top_in = []
    for i, p in enumerate(grid_w[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.040 * max(0.0, 1.0 - (abs(s) / 0.85) ** 2) + 0.012
        row_top_in.append(Vector((p.x * (1.0 - 0.025 * (1.0 - abs(s))), p.y - fl, p.z)))
    grid_w.append(row_top_in)
    fb_obj = create_mesh_object("Front_Bumper_White", build_grid_bmesh(grid_w),
                                mat_name="paint_candy_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(fb_obj, 1, 1)
    objs.append(fb_obj)

    # 2. ШИРОКАЯ МАТОВО-ЧЁРНАЯ НИЖНЯЯ ГУБА-СПОЙЛЕР AUDI A3 8L (Z=0.164..0.264 — фото 02!)
    # С глубоким центральным и двумя боковыми воздухозаборниками прямо в чёрной юбке!
    z_val = [0.164, 0.180, 0.194, 0.242, 0.256, 0.264]
    grid_v = []
    for iz, z in enumerate(z_val):
        row = []
        for i in range(n_s):
            s = -1.0 + 2.0 * i / (n_s - 1)
            a = abs(s)
            p = bumper_pt(s, z)
            if iz == 0:
                p.y -= 0.048
                p.x *= 0.96
            elif iz in (2, 3) and a < 0.62:
                # 3-секционный воздухозаборник в чёрной нижней губе (центр |s|<0.31, бока 0.36<|s|<0.60)
                k_c = max(0.0, min(1.0, (0.31 - a) / 0.025))
                k_s = max(0.0, min(1.0, min(a - 0.36, 0.60 - a) / 0.025)) if (0.36 < a < 0.60) else 0.0
                k_r = max(k_c, k_s)
                p.y -= 0.036 * k_r
            row.append(p)
        grid_v.append(row)
    objs.append(create_mesh_object("Front_Bumper_Lower_Valance", build_grid_bmesh(grid_v),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 3. 3-секционная нижняя решётка (подложка + 3 горизонтальные ламели в каждой секции + 2 перегородки!)
    g_bg = []
    for z in [0.190, 0.246]:
        row = []
        for i in range(28):
            s = -0.60 + 1.20 * i / 27.0
            p = bumper_pt(s, z)
            p.y -= 0.036
            row.append(p)
        g_bg.append(row)
    objs.append(create_mesh_object("Front_Lower_Intake_Backing", build_grid_bmesh(g_bg),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    for sec_tag, s0, s1, n_pts in [("Center", -0.29, 0.29, 16), ("SideL", -0.58, -0.37, 10), ("SideR", 0.37, 0.58, 10)]:
        for il, z_lam in enumerate([0.204, 0.220, 0.236]):
            g_lam = []
            for dz, dy in [(-0.0028, -0.032), (-0.0028, -0.014), (0.0028, -0.014), (0.0028, -0.032)]:
                row = []
                for i in range(n_pts):
                    s = s0 + (s1 - s0) * i / (n_pts - 1)
                    p = bumper_pt(s, z_lam + dz)
                    p.y += dy
                    row.append(p)
                g_lam.append(row)
            objs.append(create_mesh_object(f"Front_Lower_Slat_{sec_tag}_{il+1}",
                                           build_grid_bmesh(g_lam, closed_u=True),
                                           mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    for side, tag in [(-1, "L"), (1, "R")]:
        g_div = []
        for iz in range(5):
            z = 0.190 + 0.058 * iz / 4.0
            row = []
            for ds in [-0.014, 0.014]:
                p = bumper_pt(side * 0.335 + ds, z)
                p.y -= 0.006
                row.append(p)
            g_div.append(row)
        objs.append(create_mesh_object(f"Front_Lower_Divider_{tag}",
                                       build_grid_bmesh(g_div, flange_depth=0.026, flange_dir=(0, -1, 0)),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
    return objs


def _build_rear_bumper_a3(col, parent=None):
    """
    Гладкий округлый задний бампер Audi A3 (8L, 1999) — 1-в-1 с фото 01:
    - чистая цельная белая скорлупа Candy White (Z=0.285..0.538) с ровной верхней полкой под 5-ю дверь;
    - широкая матово-чёрная нижняя юбка (Z=0.205..0.292);
    - крупная конформная виниловая надпись 'DriveSim.org' по центру белой части бампера!
    """
    objs = []
    n_s = 64

    def rbumper_pt(s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.738 * math.sin(u * math.pi * 0.5))
            y = BS.eval_rear_face_y(x, z)
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_rear_face_y(0.738, z)
            dz_r = z - S.TIRE_RADIUS
            y_arch_end = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.25:
                k = u / 0.25
                x_c = sgn * (0.738 + 0.042 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    # 1. Гладкая округлая белая скорлупа заднего бампера (Z=0.285..0.538)
    z_levels = [0.285, 0.335, 0.405, 0.460, 0.505, 0.532, 0.538]
    grid_rb = []
    for z in z_levels:
        row = [rbumper_pt(-1.0 + 2.0 * i / (n_s - 1), z) for i in range(n_s)]
        grid_rb.append(row)
    shelf = []
    for i, p in enumerate(grid_rb[-1]):
        s = -1.0 + 2.0 * i / (n_s - 1)
        fl = 0.052 * max(0.0, 1.0 - (abs(s) / 0.80) ** 2) + 0.012
        shelf.append(Vector((p.x * (1.0 - 0.03 * (1.0 - abs(s))), p.y + fl, 0.538)))
    grid_rb.append(shelf)
    rb_obj = create_mesh_object("Rear_Bumper_White", build_grid_bmesh(grid_rb),
                                mat_name="paint_candy_white", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(rb_obj, 1, 1)
    objs.append(rb_obj)

    # 2. Широкая матово-чёрная нижняя юбка заднего бампера (Z=0.205..0.292 — плотный замок в скорлупу!)
    z_val = [0.205, 0.232, 0.264, 0.292]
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

    # 3. Крупная конформная виниловая надпись "DriveSim.org" по центру гладкого белого заднего бампера!
    nu_d, nv_d = 18, 6
    u_rb = [k / (nu_d - 1) for k in range(nu_d)]
    v_rb = [k / (nv_d - 1) for k in range(nv_d)]
    g_dec = []
    for v in v_rb:
        zz = 0.322 + v * (0.460 - 0.322)
        row = []
        for u in u_rb:
            xx = -0.43 + u * 0.86
            yy = BS.eval_rear_face_y(xx, zz) - 0.0045
            row.append(Vector((xx, yy, zz)))
        g_dec.append(row)
    objs.append(make_conformal_decal("Rear_Bumper_Decal_DriveSim", g_dec, u_rb, v_rb,
                                     "decal_drivesim", col=col, parent=parent, flip_normal=False))
    return objs


def _build_roof_pillars_jambs_a3(col, parent=None):
    """
    Гладкая крыша хэтчбека Audi A3 (8L, 1999) с открытым люком (БЕЗ рейлингов!),
    стойки A/B, тонкая чёрная перегородка перед 3-м малым окном, ОТКРЫТОЕ 3-е малое боковое окно
    (фирменная черта 5-дверного A3 8L на фото 01!), широкая обтекаемая белая C-стойка,
    пороги с чёрной юбкой, дверные проёмы, скруглённо-квадратный лючок бензобака и повторители!
    """
    objs = []

    # 1. Гладкая крыша хэтчбека (Y = -1.645 .. +0.100, открытый люк X in [-0.32, +0.32], Y in [-0.38, +0.01])
    def make_roof_patch(name, x0, x1, y0, y1, nx=14, ny=10):
        grid = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr_lim, _, _ = BS.eval_greenhouse_rail(y)
            xr_roof = xr_lim - 0.044
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_roof, x0) if abs(x0) > 0.45 else x0
                xb = math.copysign(xr_roof, x1) if abs(x1) > 0.45 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y))))
            grid.append(row)
        o = create_mesh_object(name, build_grid_bmesh(grid, flange_depth=0.012, flange_dir=(0, 0, -1)),
                               mat_name="paint_candy_white", col=col, parent=parent,
                               smooth=True, edge_split_deg=50.0)
        add_subsurf(o, 1, 1)
        return o

    objs.append(make_roof_patch("Roof_Front_Header", -0.56, 0.56,  0.012,  0.102, nx=20, ny=6))
    objs.append(make_roof_patch("Roof_Rear_Panel",   -0.56, 0.56, -1.645, -0.382, nx=20, ny=16))
    objs.append(make_roof_patch("Roof_Side_Strip_L", -0.56, -0.322, -0.380, 0.010, nx=6, ny=12))
    objs.append(make_roof_patch("Roof_Side_Strip_R",  0.322,  0.56, -0.380, 0.010, nx=6, ny=12))

    # Плотный прямоугольный уплотнитель люка (без перелёта сплайна Катмулла-Рома по углам!)
    sun_pts = []
    for k in range(7):
        x = -0.316 + 0.632 * k / 6.0
        sun_pts.append(Vector((x, 0.006, BS.eval_roof_z(x, 0.006) - 0.005)))
    for k in range(1, 7):
        y = 0.006 - 0.382 * k / 6.0
        sun_pts.append(Vector((0.316, y, BS.eval_roof_z(0.316, y) - 0.005)))
    for k in range(1, 7):
        x = 0.316 - 0.632 * k / 6.0
        sun_pts.append(Vector((x, -0.376, BS.eval_roof_z(x, -0.376) - 0.005)))
    for k in range(1, 6):
        y = -0.376 + 0.382 * k / 6.0
        sun_pts.append(Vector((-0.316, y, BS.eval_roof_z(-0.316, y) - 0.005)))
    objs.append(make_tube_along_points("Sunroof_Opening_Seal", sun_pts, radius=0.005, segments=8,
                                       samples=len(sun_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Пороги, силовые дуги, стойки A/B, 3-е малое окно, широкая C-стойка и проёмы!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Окрашенный порог (Z=0.206..0.258)
        g_sill = []
        for z, x_in in [(0.206, 0.002), (0.232, 0.0), (0.258, 0.0), (0.259, 0.055), (0.244, 0.112), (0.234, 0.140)]:
            row = []
            for iy in range(24):
                y = -0.945 + (0.865 - (-0.945)) * iy / 23.0
                x = BS.eval_body_side_x(y, min(z, 0.258), include_wheel_flare=False) - x_in
                row.append(Vector((side * x, y, z)))
            g_sill.append(row)
        objs.append(create_mesh_object(f"Body_Sill_{tag}", build_grid_bmesh(g_sill),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

        # Матово-чёрный нижний порог-молдинг Audi A3 8L (Z=0.162..0.212 — 1-в-1 с фото 01!)
        g_bsk = []
        for z, dx in [(0.162, 0.056), (0.172, 0.006), (0.212, -0.002)]:
            row = []
            for iy in range(20):
                y = -0.940 + (0.860 - (-0.940)) * iy / 19.0
                x = BS.eval_body_side_x(y, max(z, 0.168), include_wheel_flare=False) - dx
                row.append(Vector((side * x, y, z)))
            g_bsk.append(row)
        objs.append(create_mesh_object(f"Sill_Black_Skirt_{tag}", build_grid_bmesh(g_bsk),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        for y_sc, ln, dtag in [(0.26, 0.50, "Front"), (-0.58, 0.36, "Rear")]:
            objs.append(make_box(f"Door_Scuff_Plate_{dtag}_{tag}", size=(0.048, ln, 0.008),
                                 location=(side * 0.764, y_sc, 0.258), bevel=0.001,
                                 mat_name="trim_black_matte", col=col, parent=parent))

        # Короткий хвостик окрашенного бокового молдинга на переднем и заднем крыле (фото 01!)
        for y0_e, y1_e, etag in [(0.768, 0.848, "FrontFender"), (-0.975, -0.945, "RearQtr")]:
            g_me = []
            for z_m, prot in [(0.420, -0.003), (0.424, 0.012), (0.454, 0.012), (0.458, -0.003)]:
                row = []
                for iy in range(6):
                    yy = y0_e + (y1_e - y0_e) * iy / 5.0
                    xm = BS.eval_body_side_x(yy, z_m, include_wheel_flare=False) + prot
                    row.append(Vector((side * xm, yy, z_m)))
                g_me.append(row)
            objs.append(create_mesh_object(f"Body_RubStripCap_{etag}_{tag}", build_grid_bmesh(g_me),
                                           mat_name="paint_candy_white", col=col, parent=parent,
                                           smooth=True, edge_split_deg=45.0))

        # Непрерывная силовая дуга A-стойки + верхний край крыши от Y=+0.768 до Y=-1.645!
        n_arc = 34
        g_frame = []
        sec_offsets = [(-0.002, 0.000), (0.006, -0.017), (-0.022, -0.018), (-0.046, -0.020), (-0.046, -0.004)]
        for so_x, so_z in sec_offsets:
            row = []
            for k in range(n_arc):
                y = 0.768 - (0.768 - (-1.645)) * k / (n_arc - 1)
                xr, zr, _ = BS.eval_greenhouse_rail(y)
                px = side * (xr + so_x)
                pz = max(BS.eval_z_belt(y) - 0.002, zr + so_z)
                row.append(Vector((px, y, pz)))
            g_frame.append(row)
        objs.append(create_mesh_object(f"Body_CantRail_PillarA_{tag}",
                                       build_grid_bmesh(g_frame, closed_u=True),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=50.0))

        # Тонкая вертикальная стойка-разделитель между задней дверью (-1.038) и 3-м малым окном (-1.092)!
        g_cd = []
        for iz in range(10):
            tz = iz / 9.0
            y_fd = (S.Y_DOOR_R_REAR - 0.004) * (1.0 - tz) + (S.Y_DOOR_R_REAR - 0.014) * tz
            y_rd = S.Y_QWIN_FRONT * (1.0 - tz) + (S.Y_QWIN_FRONT + 0.006) * tz
            _, zr_f, _ = BS.eval_greenhouse_rail(y_fd)
            _, zr_r, _ = BS.eval_greenhouse_rail(y_rd)
            z0 = (BS.eval_z_belt(y_fd) + 0.001) * (1.0 - tz) + (zr_f - 0.016) * tz
            z1 = (BS.eval_z_belt(y_rd) + 0.001) * (1.0 - tz) + (zr_r - 0.016) * tz
            row = []
            for iy in range(4):
                ty = iy / 3.0
                yy = y_fd * (1.0 - ty) + y_rd * ty
                zz = z0 * (1.0 - ty) + z1 * ty
                xx = BS.eval_greenhouse_side_x(yy, zz) - 0.002
                row.append(Vector((side * xx, yy, zz)))
            g_cd.append(row)
        objs.append(create_mesh_object(f"Body_Pillar_C_FrontDivider_{tag}",
                                       build_grid_bmesh(g_cd, flange_depth=0.036, flange_dir=(-side, 0, 0)),
                                       mat_name="gloss_black", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # МАССИВНАЯ ОБТЕКАЕМАЯ БЕЛАЯ C-СТОЙКА AUDI A3 8L (1-в-1 с фото 01!)
        # Идёт от задней кромки 3-го малого окна (-1.365 внизу -> -1.270 наверху) до проёма 5-й двери (-1.842 -> -1.645)!
        g_cp = []
        y_tl_top = BS.eval_tl_side_cut_y(0.862)
        for iz in range(14):
            tz = iz / 13.0
            y_fr = S.Y_QWIN_REAR_BELT * (1.0 - tz) + S.Y_QWIN_REAR_TOP * tz
            y_rr = y_tl_top * (1.0 - tz) + S.Y_TAILGATE_TOP * tz
            _, zr_f, _ = BS.eval_greenhouse_rail(y_fr)
            _, zr_r, _ = BS.eval_greenhouse_rail(y_rr)
            z_f = (BS.eval_z_belt(y_fr) - 0.001) * (1.0 - tz) + (zr_f - 0.014) * tz
            z_r = (BS.eval_z_belt(y_rr) - 0.001) * (1.0 - tz) + (zr_r - 0.014) * tz
            x_f = BS.eval_greenhouse_side_x(y_fr, z_f)
            x_r = BS.eval_greenhouse_side_x(y_rr, z_r)
            x_in_r = BS.eval_tailgate_width_x(z_r) + S.PANEL_GAP
            y_in_r = BS.eval_rear_face_y(x_in_r, z_r)
            g_cp.append([
                Vector((side * x_f, y_fr, z_f)),
                Vector((side * x_r, y_rr, z_r)),
                Vector((side * x_in_r, y_in_r, z_r)),
                Vector((side * (x_in_r - 0.026), y_in_r + 0.038, z_r)),
                Vector((side * (x_f - 0.048), y_fr - 0.014, z_f)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_Main_{tag}",
                                       build_grid_bmesh(g_cp, closed_v=True),
                                       mat_name="paint_candy_white", col=col, parent=parent,
                                       smooth=True, edge_split_deg=48.0))

        # Чёрный резиновый периметральный уплотнитель ОТКРЫТОГО 3-го малого окна Audi A3 8L (БЕЗ стекла!)
        q_pts = []
        for k in range(7):
            t = k / 6.0
            yy = S.Y_QWIN_FRONT * (1.0 - t) + S.Y_QWIN_REAR_BELT * t
            zz = BS.eval_z_belt(yy) + 0.008
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 7):
            t = k / 6.0
            yy = S.Y_QWIN_REAR_BELT * (1.0 - t) + S.Y_QWIN_REAR_TOP * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = (BS.eval_z_belt(yy) + 0.008) * (1.0 - t) + (zrt - 0.020) * t
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 7):
            t = k / 6.0
            yy = S.Y_QWIN_REAR_TOP * (1.0 - t) + (S.Y_QWIN_FRONT + 0.006) * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = zrt - 0.020
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        for k in range(1, 6):
            t = k / 5.0
            yy = (S.Y_QWIN_FRONT + 0.006) * (1.0 - t) + S.Y_QWIN_FRONT * t
            _, zrt, _ = BS.eval_greenhouse_rail(yy)
            zz = (zrt - 0.020) * (1.0 - t) + (BS.eval_z_belt(yy) + 0.008) * t
            q_pts.append(Vector((side * (BS.eval_greenhouse_side_x(yy, zz) - 0.003), yy, zz)))
        objs.append(make_tube_along_points(f"QuarterWindow_Opening_Seal_{tag}", q_pts,
                                           radius=0.007, segments=8, samples=len(q_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Нижние силовые стойки дверных проёмов A, B, C + ответные скобы замков + уплотнители проёмов
        objs.append(make_box(f"Body_Pillar_A_Lower_Jamb_{tag}", size=(0.090, 0.092, 0.62),
                             location=(side * 0.755, S.Y_DOOR_F_FRONT + 0.015, 0.570), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        objs.append(make_box(f"Body_Pillar_B_Lower_{tag}", size=(0.088, 0.130, 0.65),
                             location=(side * 0.755, S.Y_B_PILLAR, 0.580), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=parent))
        g_bp = []
        _, zr_b, _ = BS.eval_greenhouse_rail(S.Y_B_PILLAR)
        for iz in range(8):
            t = iz / 7.0
            z = 0.890 + t * ((zr_b - 0.016) - 0.890)
            x_out = BS.eval_greenhouse_side_x(S.Y_B_PILLAR, z) - 0.012
            g_bp.append([
                Vector((side * x_out, S.Y_B_PILLAR + 0.046, z)),
                Vector((side * x_out, S.Y_B_PILLAR - 0.046, z)),
                Vector((side * (x_out - 0.060), S.Y_B_PILLAR - 0.042, z)),
                Vector((side * (x_out - 0.060), S.Y_B_PILLAR + 0.042, z)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_B_Upper_{tag}", build_grid_bmesh(g_bp, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent, smooth=False))

        g_cj = []
        for k in range(12):
            ang = math.radians(5 + 88 * k / 11.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.015) * math.cos(ang)
            z_j = max(0.255, min(0.905, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.015) * math.sin(ang)))
            x_o = BS.eval_body_side_x(y_j, z_j) - 0.014
            g_cj.append([
                Vector((side * x_o, y_j, z_j)),
                Vector((side * (x_o - 0.080), y_j, z_j)),
                Vector((side * (x_o - 0.080), y_j - 0.052, z_j)),
                Vector((side * x_o, y_j - 0.052, z_j)),
            ])
        objs.append(create_mesh_object(f"Body_Pillar_C_Lower_Jamb_{tag}",
                                       build_grid_bmesh(g_cj, closed_v=True),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Плотные многоточечные уплотнители дверных проёмов (samples=len -> 0 перелёта выше крыши!)
        f_pts = []
        y_bf = S.Y_B_PILLAR + 0.044
        for k in range(9):
            y_p = (S.Y_B_PILLAR + 0.056) + (0.725 - (S.Y_B_PILLAR + 0.056)) * k / 8.0
            f_pts.append(Vector((side * (BS.eval_body_side_x(y_p, 0.258, False) - 0.052), y_p, 0.264)))
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.264 * (1.0 - t) + BS.eval_z_belt(0.725) * t
            f_pts.append(Vector((side * (BS.eval_body_side_x(0.725, z_p, False) - 0.050), 0.725, z_p)))
        for k in range(1, 15):
            t = k / 14.0
            y_p = 0.725 * (1.0 - t) + y_bf * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            f_pts.append(Vector((side * (xr - 0.036), y_p, max(BS.eval_z_belt(y_p), zr - 0.022))))
        _, zr_bf, _ = BS.eval_greenhouse_rail(y_bf)
        for k in range(1, 8):
            t = k / 7.0
            z_p = (zr_bf - 0.022) * (1.0 - t) + 0.880 * t
            f_pts.append(Vector((side * (BS.eval_greenhouse_side_x(y_bf, z_p) - 0.038), y_bf, z_p)))
        for k in range(1, 7):
            t = k / 6.0
            z_p = 0.880 * (1.0 - t) + 0.264 * t
            f_pts.append(Vector((side * (BS.eval_body_side_x(S.Y_B_PILLAR + 0.056, z_p, False) - 0.052), S.Y_B_PILLAR + 0.056, z_p)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Front_{tag}", f_pts,
                                           radius=0.0062, segments=8, samples=len(f_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        r_pts = []
        y_br = S.Y_B_PILLAR - 0.044
        for k in range(7):
            t = k / 6.0
            z_p = 0.264 * (1.0 - t) + 0.880 * t
            r_pts.append(Vector((side * (BS.eval_body_side_x(S.Y_B_PILLAR - 0.056, z_p, False) - 0.052), S.Y_B_PILLAR - 0.056, z_p)))
        _, zr_br, _ = BS.eval_greenhouse_rail(y_br)
        for k in range(1, 8):
            t = k / 7.0
            z_p = 0.880 * (1.0 - t) + (zr_br - 0.022) * t
            r_pts.append(Vector((side * (BS.eval_greenhouse_side_x(y_br, z_p) - 0.038), y_br, z_p)))
        for k in range(1, 13):
            t = k / 12.0
            y_p = y_br * (1.0 - t) + (S.Y_DOOR_R_REAR + 0.020) * t
            xr, zr, _ = BS.eval_greenhouse_rail(y_p)
            r_pts.append(Vector((side * (xr - 0.036), y_p, zr - 0.022)))
        y_rc = S.Y_DOOR_R_REAR + 0.020
        _, zr_rc, _ = BS.eval_greenhouse_rail(y_rc)
        for k in range(1, 8):
            t = k / 7.0
            z_p = (zr_rc - 0.022) * (1.0 - t) + BS.eval_z_belt(y_rc) * t
            r_pts.append(Vector((side * (BS.eval_greenhouse_side_x(y_rc, z_p) - 0.038), y_rc, z_p)))
        for k in range(1, 10):
            ang = math.radians(78.0 - 73.0 * k / 9.0)
            y_j = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.016) * math.cos(ang)
            z_j = max(0.264, min(0.890, S.TIRE_RADIUS + (S.ARCH_RADIUS_R + 0.016) * math.sin(ang)))
            r_pts.append(Vector((side * (BS.eval_body_side_x(y_j, z_j, False) - 0.052), y_j, z_j)))
        y_ab = S.Y_REAR_AXLE + (S.ARCH_RADIUS_R + 0.016) * math.cos(math.radians(5.0))
        for k in range(1, 8):
            t = k / 7.0
            y_p = y_ab * (1.0 - t) + (S.Y_B_PILLAR - 0.056) * t
            r_pts.append(Vector((side * (BS.eval_body_side_x(y_p, 0.258, False) - 0.052), y_p, 0.264)))
        objs.append(make_tube_along_points(f"Door_Opening_Seal_Rear_{tag}", r_pts,
                                           radius=0.0062, segments=8, samples=len(r_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        for (ys, zs, dtag) in [(S.Y_B_PILLAR + 0.052, 0.655, "Front"), (-0.985, 0.685, "Rear")]:
            objs.append(make_box(f"Door_Striker_Plate_{dtag}_{tag}", size=(0.008, 0.044, 0.066),
                                 location=(side * 0.790, ys, zs), bevel=0.002,
                                 mat_name="machined_steel", col=col, parent=parent))
            objs.append(make_box(f"Door_Striker_Loop_{dtag}_{tag}", size=(0.020, 0.010, 0.026),
                                 location=(side * 0.802, ys, zs), bevel=0.003,
                                 mat_name="chrome", col=col, parent=parent))

    # 3. Проём 5-й двери хэтчбека Audi A3 8L (водосток, резиновый уплотнитель, порог погрузки и скоба замка!)
    tg_seal = []
    for k in range(11):
        x = -0.505 + 1.010 * k / 10.0
        tg_seal.append(Vector((x, BS.eval_rear_face_y(x, 1.364) + 0.034, 1.364)))
    for k in range(1, 13):
        t = k / 12.0
        z = 1.364 * (1.0 - t) + 0.555 * t
        x = BS.eval_tailgate_width_x(z) - 0.016
        tg_seal.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.034, z)))
    for k in range(1, 11):
        x = 0.530 - 1.060 * k / 10.0
        tg_seal.append(Vector((x, BS.eval_rear_face_y(x, 0.555) + 0.034, 0.555)))
    for k in range(1, 12):
        t = k / 11.0
        z = 0.555 * (1.0 - t) + 1.364 * t
        x = -(BS.eval_tailgate_width_x(z) - 0.016)
        tg_seal.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.034, z)))
    objs.append(make_tube_along_points("Tailgate_Opening_Seal", tg_seal, radius=0.007, segments=8,
                                       samples=len(tg_seal), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    for side, tag in [(-1, "L"), (1, "R")]:
        g_fl = []
        for k in range(12):
            z_g = 0.552 + (1.364 - 0.552) * k / 11.0
            x_out = BS.eval_tailgate_width_x(z_g) + 0.008
            x_in = x_out - 0.022
            y_f = BS.eval_rear_face_y(x_out, z_g) + 0.014
            g_fl.append([
                Vector((side * x_out, y_f - 0.010, z_g)),
                Vector((side * x_in,  y_f,         z_g)),
                Vector((side * (x_in - 0.022), y_f + 0.028, z_g)),
            ])
        objs.append(create_mesh_object(f"Tailgate_Side_Gutter_{tag}", build_grid_bmesh(g_fl),
                                       mat_name="paint_white_inner", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

    objs.append(make_box("Trunk_Rear_Valance_Panel", size=(1.08, 0.046, 0.25),
                         location=(0.0, -1.965, 0.415), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=parent))
    objs.append(make_box("Trunk_Sill_Trim_Black", size=(1.06, 0.068, 0.020),
                         location=(0.0, -1.956, 0.548), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Trunk_Lock_Striker", size=(0.042, 0.018, 0.026),
                         location=(0.0, -1.980, 0.566), bevel=0.003,
                         mat_name="machined_steel", col=col, parent=parent))

    # 4. СКРУГЛЁННО-КВАДРАТНЫЙ ЛЮЧОК БЕНЗОБАКА AUDI A3 8L на правом заднем крыле (+X, фото 01!)
    y_fuel, z_fuel = -1.468, 0.768
    x_fuel = BS.eval_body_side_x(y_fuel, z_fuel, include_wheel_flare=False)
    objs.append(make_box("Fuel_Filler_SeamFrame_R", size=(0.006, 0.140, 0.132),
                         location=(x_fuel - 0.001, y_fuel, z_fuel), bevel=0.018, bevel_segs=4,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_box("Fuel_Filler_Flap_R", size=(0.009, 0.132, 0.124),
                         location=(x_fuel + 0.002, y_fuel, z_fuel), bevel=0.016, bevel_segs=4,
                         mat_name="paint_candy_white", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Pocket_R", radius=0.056, depth=0.060, segments=22,
                              axis="X", location=(x_fuel - 0.032, y_fuel, z_fuel),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Fuel_Filler_Cap_Diesel", radius=0.026, depth=0.052, segments=20,
                              axis="X", location=(x_fuel - 0.032, y_fuel, z_fuel), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=parent))

    return objs


def _build_side_door_a3(side, is_front, col, root_parent):
    """
    Открываемая боковая дверь Audi A3 (8L, 1999) (FL, FR, RL, RR):
    - монолитная П-образная оконная рама (БЕЗ стекла!) с глянцевыми накладками B/C-стоек;
    - окрашенный в цвет кузова боковой молдинг;
    - ФИРМЕННЫЕ ОКРАШЕННЫЕ УТОПЛЕННЫЕ ОТКИДНЫЕ РУЧКИ ДВЕРЕЙ AUDI A3 8L (1-в-1 с фото 01!);
    - обтекаемые окрашенные зеркала Audi A3 8L + крупная деколь DriveSim.org на передних дверях!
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

    # 1. Наружная филёнка двери (Z=0.260..z_belt)
    ny, nz = 20, 14
    grid_outer, grid_inner = [], []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row_o, row_i = [], []
        for iy in range(ny):
            ty = iy / (ny - 1)
            z_b_est = 0.260 + tz * (0.915 - 0.260)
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
            row_i.append(Vector((side * (x_o - 0.066), y, z)) - pv)
        grid_outer.append(row_o)
        grid_inner.append(row_i)

    outer_obj = create_mesh_object(f"{d_name}_Outer_Skin",
                                   build_grid_bmesh(grid_outer, flange_depth=0.024, flange_dir=(-side, 0, 0)),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=50.0)
    add_subsurf(outer_obj, 1, 1)
    objs.append(outer_obj)

    # 2. Внутренний стальной каркас двери + алюминиевый щит + брус безопасности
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

    y_mid_f = y_f + 0.002
    y_mid_r = (y_r - 0.002) if is_front else -0.920
    x_beam = side * (BS.eval_body_side_x(0.5 * (y_mid_f + y_mid_r), 0.50) - 0.044)
    objs.append(make_tube_along_points(
        f"{d_name}_Side_Impact_Beam",
        [Vector((x_beam, y_mid_f, 0.52)) - pv, Vector((x_beam, y_mid_r, 0.48)) - pv],
        radius=0.017, segments=12, samples=8, mat_name="forged_steel", col=col, parent=piv_emp
    ))

    # 3. Монолитная П-образная оконная рама двери Audi A3 8L (БЕЗ стекла!)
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
            ty, tz = yn - yp, zn - zp
            ln = max(1e-5, math.hypot(ty, tz))
            ny_in, nz_in = -tz / ln, ty / ln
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
        raw_out = [(y_b0 * (1.0 - k / (n_roof - 1)) + y_c0 * (k / (n_roof - 1)),
                    _eval_frame_z_out(y_b0 * (1.0 - k / (n_roof - 1)) + y_c0 * (k / (n_roof - 1))))
                   for k in range(n_roof)]
        for k in range(n_roof):
            yo, zo = raw_out[k]
            yi = max(y_c0 + 0.034, min(y_b0 - 0.040, yo))
            zi = zo - 0.025
            if k == 0:
                yi, zi = y_b0 - 0.040, z_b_top - 0.025
            elif k == n_roof - 1:
                yi, zi = y_c0 + 0.034, z_c_top - 0.025
            outer_yz.append((yo, zo))
            inner_yz.append((yi, zi))
            is_gloss_seg.append(False)
        for k in range(1, 11):
            t = k / 10.0
            yo = y_c0 - 0.010 * (1.0 - t)
            outer_yz.append((yo, (z_c_top - 0.004) * (1.0 - t) + z_c_bot * t))
            inner_yz.append((yo + 0.034, (z_c_top - 0.025) * (1.0 - t) + (z_c_bot + 0.006) * t))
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
    wf_o.data.materials.append(get_material("paint_candy_white"))
    wf_o.data.materials.append(get_material("gloss_black"))
    col.objects.link(wf_o)
    wf_o.parent = piv_emp
    es_wf = wf_o.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es_wf.split_angle = math.radians(42.0)
    objs.append(wf_o)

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
            zz = 0.505 + v * (0.680 - 0.505)
            row = []
            for u in u_fd:
                yy = (0.68 - u * 0.72) if side < 0 else (-0.04 + u * 0.72)
                xx = BS.eval_body_side_x(yy, zz, include_wheel_flare=False) + 0.0022
                row.append(Vector((side * xx, yy, zz)) - pv)
            g_dec.append(row)
        objs.append(make_conformal_decal(f"{d_name}_Decal_DriveSim", g_dec, u_fd, v_fd,
                                         "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # 5. Защитный молдинг двери Audi A3 8L в цвет кузова Candy White (фото 01!)
    y_ms = y_f - 0.008
    y_me = (y_r + 0.008) if is_front else -0.925
    g_dm = []
    for z_m, prot in [(0.420, -0.003), (0.424, 0.012), (0.454, 0.012), (0.458, -0.003)]:
        row = []
        for iy in range(14):
            y = y_ms + (y_me - y_ms) * iy / 13.0
            xm = BS.eval_body_side_x(y, z_m, include_wheel_flare=False) + prot
            row.append(Vector((side * xm, y, z_m)) - pv)
        g_dm.append(row)
    objs.append(create_mesh_object(f"{d_name}_RubStrip", build_grid_bmesh(g_dm),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=45.0))

    # 6. ФИРМЕННАЯ УТОПЛЕННАЯ ОТКИДНАЯ РУЧКА ДВЕРИ AUDI A3 8L В ЦВЕТ КУЗОВА (1-в-1 с фото 01!)
    y_h = -0.025 if is_front else -0.835
    z_h = 0.758 if is_front else 0.774
    x_h = BS.eval_body_side_x(y_h, z_h, include_wheel_flare=False)
    # Аккуратная белая обойма-рамка с тонкой тёмной теневой щелью под пальцы внизу (1-в-1 с фото 01!)
    objs.append(make_box(f"{d_name}_Handle_BezelWhite", size=(0.010, 0.138, 0.056),
                         location=Vector((side * (x_h + 0.001), y_h, z_h - 0.002)) - pv,
                         bevel=0.015, bevel_segs=3, mat_name="paint_candy_white", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Handle_FingerShadow", size=(0.008, 0.114, 0.020),
                         location=Vector((side * (x_h + 0.003), y_h, z_h - 0.015)) - pv,
                         bevel=0.006, bevel_segs=2, mat_name="trim_black_matte", col=col, parent=piv_emp))
    flap = make_box(f"{d_name}_Exterior_Handle", size=(0.018, 0.120, 0.025),
                    location=Vector((side * (x_h + 0.008), y_h, z_h + 0.006)) - pv,
                    bevel=0.007, bevel_segs=3, mat_name="paint_candy_white", col=col, parent=piv_emp)
    add_subsurf(flap, 1, 1)
    objs.append(flap)
    if is_front and side < 0:
        objs.append(make_cylinder(f"{d_name}_Key_Cylinder", radius=0.0055, depth=0.005, segments=16,
                                  axis="X", location=Vector((side * (x_h + 0.009), y_h - 0.054, z_h - 0.008)) - pv,
                                  mat_name="chrome", col=col, parent=piv_emp))

    # 7. Фирменные обтекаемые наружные зеркала Audi A3 8L (1999: правое чуть компактнее — фото 02!)
    if is_front:
        y_mir, z_mir = 0.648, 0.908
        x_mb = BS.eval_greenhouse_side_x(y_mir, z_mir)
        w_sc = 1.0 if side < 0 else 0.82
        objs.append(make_box(f"{d_name}_Mirror_Sail", size=(0.020, 0.102, 0.076),
                             location=Vector((side * (x_mb - 0.005), y_mir + 0.006, z_mir - 0.008)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"{d_name}_Mirror_Arm", size=(0.050, 0.040, 0.024),
                             location=Vector((side * (x_mb + 0.024), y_mir - 0.012, z_mir - 0.006)) - pv,
                             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv_emp))
        mir_loc = Vector((side * (x_mb + 0.094 * w_sc + 0.010), y_mir - 0.024, z_mir + 0.008)) - pv
        g_mir = []
        n_ring = 28
        rings = [
            ( 0.050, 0.008 * w_sc, 0.006), ( 0.040, 0.046 * w_sc, 0.032),
            ( 0.020, 0.070 * w_sc, 0.046), (-0.002, 0.078 * w_sc, 0.049),
            (-0.024, 0.078 * w_sc, 0.048), (-0.028, 0.075 * w_sc, 0.046),
            (-0.027, 0.069 * w_sc, 0.042), (-0.016, 0.066 * w_sc, 0.039),
            (-0.014, 0.005 * w_sc, 0.004),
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
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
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
                    sz *= (1.0 - 0.14 * (t_out ** 1.5))
                    row.append(Vector((sx, yy, sz)))
                gp.append(row)
            return create_mesh_object(pname, build_grid_bmesh(gp, closed_v=True), mat_name=mat_nm,
                                      col=col, parent=piv_emp, smooth=True, edge_split_deg=40.0,
                                      location=mir_loc, rotation=(0.0, 0.0, side * 0.14))

        objs.append(_make_se_plate(f"{d_name}_Mirror_FrameInner", 0.059 * w_sc, 0.034, -0.0215, -0.0245, "trim_black_matte"))
        objs.append(_make_se_plate(f"{d_name}_Mirror_Glass",      0.056 * w_sc, 0.032, -0.0248, -0.0268, "mirror_chrome"))

    # 8. Кованые петли, гофра проводки, ограничитель и замок двери
    for hz in [0.395, 0.700]:
        objs.append(make_box(f"{d_name}_Hinge_{int(hz*100)}", size=(0.046, 0.040, 0.054),
                             location=Vector((side * 0.782, y_f - 0.004, hz)) - pv, bevel=0.005,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_cylinder(f"{d_name}_HingePin_{int(hz*100)}", radius=0.006, depth=0.060,
                                  segments=12, axis="Z",
                                  location=Vector((side * 0.790, y_f + 0.004, hz)) - pv,
                                  mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder(f"{d_name}_Wiring_Boot", radius=0.015, depth=0.105, segments=14,
                              axis="Y", location=Vector((side * 0.764, y_f + 0.002, 0.605)) - pv,
                              mat_name="rubber_black", col=col, parent=piv_emp))
    objs.append(make_box(f"{d_name}_Check_Strap", size=(0.034, 0.095, 0.022),
                         location=Vector((side * 0.775, y_f + 0.012, 0.538)) - pv, bevel=0.003,
                         mat_name="forged_steel", col=col, parent=piv_emp))
    y_latch = (y_r + 0.012) if is_front else -0.985
    z_latch = 0.655 if is_front else 0.685
    x_latch = BS.eval_body_side_x(y_latch, z_latch, include_wheel_flare=False) - 0.034
    objs.append(make_box(f"{d_name}_Latch_Mechanism", size=(0.026, 0.018, 0.082),
                         location=Vector((side * x_latch, y_latch, z_latch)) - pv, bevel=0.003,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    return piv_emp, objs


def _build_hood_a3(col, root_parent):
    """
    Открываемый гладкий капот Audi A3 (8L, 1999) — ровная дуга без выреза VW (фото 02!),
    внутренний каркас, шумоизоляция, газовый упор и крупная деколь DriveSim.org!
    """
    pv = Vector(S.PIVOT_HOOD)
    piv_emp = make_empty("Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=root_parent, size=0.03)
    objs = []

    nx, ny = 34, 22
    y_start = S.Y_COWL + 0.028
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
                                  build_grid_bmesh(grid_h, flange_depth=0.016, flange_dir=(0, 0, -1)),
                                  mat_name="paint_candy_white", col=col, parent=piv_emp,
                                  smooth=True, edge_split_deg=50.0)
    add_subsurf(hood_obj, 1, 1)
    objs.append(hood_obj)

    # Крупная конформная виниловая надпись "DriveSim.org" на передней части капота!
    nu_hd, nv_hd = 18, 8
    u_hd = [k / (nu_hd - 1) for k in range(nu_hd)]
    v_hd = [k / (nv_hd - 1) for k in range(nv_hd)]
    g_dec = []
    for v in v_hd:
        yy = 1.945 - v * (1.945 - 1.715)
        row = []
        for u in u_hd:
            xx = 0.34 - u * 0.68
            zz = BS.eval_hood_z(xx, yy) + 0.0028
            row.append(Vector((xx, yy, zz)) - pv)
        g_dec.append(row)
    objs.append(make_conformal_decal("Hood_Decal_DriveSim", g_dec, u_hd, v_hd,
                                     "decal_drivesim", col=col, parent=piv_emp, flip_normal=False))

    # Внутренний каркас + шумоизоляция
    grid_hi = []
    for iy in range(14):
        ty = iy / 13.0
        y = (y_start + 0.03) + (1.94 - y_start) * ty
        x_lim = BS.eval_hood_seam_x(y) - 0.045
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
        y = 0.93 + (1.80 - 0.93) * iy / 7.0
        row = [Vector((-0.50 + 1.00 * ix / 9.0, y, BS.eval_hood_z(-0.50 + 1.00 * ix / 9.0, y) - 0.025)) - pv
               for ix in range(10)]
        g_ins.append(row)
    ins_o = create_mesh_object("Hood_Insulation_Pad", build_grid_bmesh(g_ins),
                               mat_name="trunk_carpet", col=col, parent=piv_emp, smooth=True)
    add_solidify(ins_o, thickness=0.008, offset=-1.0)
    objs.append(ins_o)

    objs.append(make_box("Hood_Striker_Plate", size=(0.100, 0.040, 0.010),
                         location=Vector((0.0, 1.935, 0.678)) - pv, bevel=0.002,
                         mat_name="machined_steel", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_Striker_Hook", radius=0.0055, depth=0.036, segments=12,
                              axis="Z", location=Vector((0.0, 1.935, 0.658)) - pv,
                              mat_name="chrome", col=col, parent=piv_emp))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Hood_Hinge_Arm_{tag}", size=(0.018, 0.135, 0.028),
                             location=Vector((side * 0.640, 0.855, 0.836)) - pv, bevel=0.003,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_box(f"Washer_Nozzle_{tag}", size=(0.022, 0.030, 0.010),
                             location=Vector((side * 0.32, 0.835, BS.eval_hood_z(0.32, 0.835) + 0.002)) - pv, bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_GasStrut_Body", radius=0.009, depth=0.24, segments=14,
                              axis="Y", location=Vector((-0.630, 1.18, 0.790)) - pv,
                              rotation=(-0.15, 0.0, 0.0), mat_name="chassis_black", col=col, parent=piv_emp))
    objs.append(make_cylinder("Hood_GasStrut_Rod", radius=0.0042, depth=0.20, segments=12,
                              axis="Y", location=Vector((-0.630, 1.34, 0.790 - 0.16 * math.sin(0.15))) - pv,
                              rotation=(-0.15, 0.0, 0.0), mat_name="chrome", col=col, parent=piv_emp))
    objs.append(make_box("Hood_GasStrut_Bracket", size=(0.024, 0.036, 0.044),
                         location=Vector((-0.630, 1.07, 0.820)) - pv, bevel=0.003,
                         mat_name="paint_white_inner", col=col, parent=piv_emp))
    return piv_emp, objs


def _build_tailgate_a3(col, root_parent):
    """
    Открываемая 5-я дверь хэтчбека Audi A3 (8L, 1999) — 1-в-1 с фото 01:
    - верхние петли на крыше (Y=-1.645), наклонный проём заднего стекла (БЕЗ стекла!) с уплотнителем;
    - задний дворник внизу стекла (покоится влево), красный 3-й стоп сверху;
    - гладкая нижняя панель с широкой нишей под номер IN A3 199 + козырёк с 2 плафонами + рамка DriveSim.org;
    - 3D 4 ПЕРЕПЛЕТЁННЫХ ХРОМИРОВАННЫХ КОЛЬЦА AUDI (Audi_Rings_Rear) строго по центру над нишей номера!;
    - 3D хромированные шильдики A3 слева и 1.9 TDI (красная I!) справа!
    """
    pv = Vector(S.PIVOT_TAILGATE)
    piv_emp = make_empty("Tailgate_Pivot", location=S.PIVOT_TAILGATE, col=col, parent=root_parent, size=0.03)
    objs = []

    # 1. Нижняя металлическая панель 5-й двери (Z=0.548..0.922) с фирменной нишей номера Audi A3 8L!
    nx, nz_l = 28, 12
    grid_low = []
    for iz in range(nz_l):
        tz = iz / (nz_l - 1)
        z = 0.548 + tz * (0.922 - 0.548)
        x_lim = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * x_lim
            y = BS.eval_rear_face_y(x, z)
            # Ниша номера Audi A3 8L (Z=0.608..0.772, ширина ±0.305)
            if 0.608 < z < 0.772:
                t_rec = (z - 0.608) / (0.772 - 0.608)
                x_rec = 0.305 + 0.022 * t_rec
                if abs(x) < x_rec:
                    ef = min(1.0, (x_rec - abs(x)) / 0.024)
                    vf = min(1.0, min(z - 0.608, 0.772 - z) / 0.018)
                    y += 0.028 * ef * vf
            row.append(Vector((x, y, z)) - pv)
        grid_low.append(row)
    tg_low = create_mesh_object("Tailgate_Lower_OuterSkin",
                                build_grid_bmesh(grid_low, flange_depth=0.038, flange_dir=(0, 1, 0)),
                                mat_name="paint_candy_white", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=None)
    add_subsurf(tg_low, 1, 2)
    objs.append(tg_low)

    g_ti = [[p + Vector((0.0, 0.044, 0.0)) for p in row[2:-2:2]] for row in grid_low[1:-1:2]]
    objs.append(create_mesh_object("Tailgate_Inner_TrimPanel", build_grid_bmesh(g_ti),
                                   mat_name="interior_grey_plastic", col=col, parent=piv_emp, smooth=True))
    objs.append(make_box("Tailgate_Latch_Mechanism", size=(0.074, 0.038, 0.042),
                         location=Vector((0.0, BS.eval_rear_face_y(0.0, 0.575) + 0.036, 0.575)) - pv, bevel=0.004,
                         mat_name="machined_steel", col=col, parent=piv_emp))

    # 2. Верхняя рама открытого заднего окна хэтчбека (Z=0.918..1.380)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_ts = []
        for iz in range(10):
            tz = iz / 9.0
            z = 0.918 + tz * (1.376 - 0.918)
            x_out = BS.eval_tailgate_width_x(z) - S.PANEL_GAP
            x_in = x_out - 0.066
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

    # Верхняя перемычка / интегрированный спойлер крышки багажника (Z=1.318..1.384)
    g_sp = []
    for iz, (z_sp, dy_sp) in enumerate([(1.318, 0.0), (1.366, -0.016), (1.384, 0.014), (1.376, 0.048), (1.322, 0.036)]):
        x_lim = BS.eval_tailgate_width_x(min(z_sp, 1.382)) - S.PANEL_GAP
        row = []
        for ix in range(16):
            u = -1.0 + 2.0 * ix / 15.0
            x = u * x_lim
            y = BS.eval_rear_face_y(x, min(z_sp, 1.382)) + dy_sp
            z_cur = z_sp + 0.010 * (1.0 - u * u) if iz in (1, 2) else z_sp
            row.append(Vector((x, y, z_cur)) - pv)
        g_sp.append(row)
    objs.append(create_mesh_object("Tailgate_Upper_Header", build_grid_bmesh(g_sp, closed_u=True),
                                   mat_name="paint_candy_white", col=col, parent=piv_emp,
                                   smooth=True, edge_split_deg=48.0))

    objs.append(make_box("Tailgate_Third_BrakeLight", size=(0.28, 0.020, 0.020),
                         location=Vector((0.0, BS.eval_rear_face_y(0.0, 1.326) + 0.008, 1.326)) - pv,
                         bevel=0.004, mat_name="badge_red", col=col, parent=piv_emp))

    # Чёрный резиновый уплотнитель открытого заднего окна (БЕЗ стекла!)
    rw_pts = []
    for k in range(10):
        x = -0.47 + 0.94 * k / 9.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 0.924) + 0.006, 0.924)) - pv)
    for k in range(1, 8):
        t = k / 7.0
        z = 0.924 + t * (1.318 - 0.924)
        x = BS.eval_tailgate_width_x(z) - 0.070
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.006, z)) - pv)
    for k in range(1, 10):
        x = 0.44 - 0.88 * k / 9.0
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, 1.318) + 0.006, 1.318)) - pv)
    for k in range(1, 7):
        t = k / 6.0
        z = 1.318 - t * (1.318 - 0.924)
        x = -(BS.eval_tailgate_width_x(z) - 0.070)
        rw_pts.append(Vector((x, BS.eval_rear_face_y(x, z) + 0.006, z)) - pv)
    objs.append(make_tube_along_points("Tailgate_RearWindow_Seal", rw_pts, radius=0.0065, segments=8,
                                       samples=len(rw_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=piv_emp))

    # Задний дворник Audi A3 8L (ось чуть правее центра, лежит горизонтально влево — фото 01!)
    y_rw_p = BS.eval_rear_face_y(0.05, 0.916)
    objs.append(make_cylinder("Tailgate_Wiper_Spindle", radius=0.011, depth=0.022, segments=14,
                              axis="Y", location=Vector((0.05, y_rw_p - 0.008, 0.916)) - pv,
                              mat_name="trim_black_matte", col=col, parent=piv_emp))
    objs.append(make_tube_along_points(
        "Tailgate_Wiper_Arm",
        [Vector((0.05, y_rw_p - 0.018, 0.916)) - pv, Vector((-0.30, y_rw_p - 0.015, 0.926)) - pv],
        radius=0.006, segments=8, samples=8, mat_name="trim_black_matte", col=col, parent=piv_emp
    ))
    objs.append(make_tube_along_points(
        "Tailgate_Wiper_Blade",
        [Vector((-0.08, y_rw_p - 0.013, 0.922)) - pv, Vector((-0.38, y_rw_p - 0.012, 0.930)) - pv],
        radius=0.0065, segments=6, samples=6, mat_name="rubber_black", col=col, parent=piv_emp
    ))

    # Петли и газовые упоры 5-й двери
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Tailgate_TopHinge_{tag}", size=(0.028, 0.058, 0.024),
                             location=Vector((side * 0.39, S.Y_TAILGATE_TOP - 0.006, 1.372)) - pv, bevel=0.004,
                             mat_name="paint_white_inner", col=col, parent=piv_emp))
        objs.append(make_tube_along_points(
            f"Tailgate_GasStrut_{tag}",
            [Vector((side * 0.50, BS.eval_rear_face_y(0.50, 1.22) + 0.040, 1.22)) - pv,
             Vector((side * 0.51, BS.eval_rear_face_y(0.51, 0.92) + 0.044, 0.92)) - pv],
            radius=0.008, segments=10, samples=6, mat_name="chassis_black", col=col, parent=piv_emp
        ))

    # 3. Козырёк над нишей номера + 2 плафона + ручка открывания + 4-сторонняя рамка DriveSim.org + IN A3 199!
    y_bar = BS.eval_rear_face_y(0.0, 0.768) + 0.002
    objs.append(make_box("Tailgate_License_LightBar", size=(0.560, 0.032, 0.020),
                         location=Vector((0.0, y_bar, 0.768)) - pv, bevel=0.005,
                         mat_name="paint_candy_white", col=col, parent=piv_emp))
    objs.append(make_box("Tailgate_Release_Handle", size=(0.092, 0.020, 0.014),
                         location=Vector((0.0, y_bar + 0.004, 0.754)) - pv, bevel=0.003,
                         mat_name="rubber_black", col=col, parent=piv_emp))
    for x_lp, ltag in [(-0.145, "L"), (0.145, "R")]:
        objs.append(make_box(f"Tailgate_PlateLight_Housing_{ltag}", size=(0.066, 0.020, 0.011),
                             location=Vector((x_lp, y_bar + 0.002, 0.756)) - pv, bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=piv_emp))
        objs.append(make_box(f"Tailgate_PlateLight_Lens_{ltag}", size=(0.054, 0.014, 0.005),
                             location=Vector((x_lp, y_bar + 0.002, 0.751)) - pv, bevel=0.001,
                             mat_name="glass_headlight", col=col, parent=piv_emp))

    z_pl_c = 0.686
    y_pl_c = BS.eval_rear_face_y(0.0, z_pl_c) + 0.006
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

    # 4. ЧЕТЫРЕ ПЕРЕПЛЕТЁННЫХ 3D ХРОМИРОВАННЫХ КОЛЬЦА AUDI по центру 5-й двери (чисто на белой двери БЕЗ чёрной планки!)
    z_au = 0.844
    y_au = BS.eval_rear_face_y(0.0, z_au) - 0.0020
    dy_au = BS.eval_rear_face_y(0.0, z_au + 0.04) - BS.eval_rear_face_y(0.0, z_au - 0.04)
    tilt_au = -math.atan2(dy_au, 0.08)
    _, r_objs = make_audi_4rings(
        "Audi_Rings_Rear", r_outer=0.0295, r_inner=0.0240, depth=0.0095, pitch=0.0435,
        axis="Y", location=Vector((0.0, y_au, z_au)) - pv, rotation=(tilt_au, 0.0, 0.0),
        col=col, parent=piv_emp, segments=32, back_bar=False,
    )
    objs.extend(r_objs)

    # 5. 3D-шильдики Audi A3 8L: 'A3' слева и '1.9 TDI' (красная 'I'!) справа — 1-в-1 с фото 01!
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
        fo.location = Vector((x_w, y_c - 0.0040, z_w)) - pv
        fo.rotation_euler = (math.pi / 2.0 + math.atan(dy_dz), 0.0, math.atan(dy_dx))
        fo.data.materials.append(get_material(mat_nm))
        col.objects.link(fo)
        fo.parent = piv_emp
        return fo

    objs.append(make_3d_badge("Badge_A3_3D",     "A3",    -0.436, 0.654, "chrome",    size=0.038))
    objs.append(make_3d_badge("Badge_19_3D",     "1.9",    0.382, 0.654, "chrome",    size=0.032))
    objs.append(make_3d_badge("Badge_TD_3D",     "TD",     0.440, 0.654, "chrome",    size=0.033))
    objs.append(make_3d_badge("Badge_I_Red3D",   "I",      0.466, 0.654, "badge_red", size=0.033))
    return piv_emp, objs


def build_body_and_closures(root_parent):
    """Собирает весь кузов 5-дверного хэтчбека Audi A3 (8L, 1999) и все 6 открываемых панелей."""
    col_body = get_or_create_collection("01_Exterior_Body")
    col_clos = get_or_create_collection("02_Closures_Openable")

    for side, tag in [(-1, "L"), (1, "R")]:
        _build_radial_fender(f"Fender_Front_{tag}", side, y_front_limit=1.860,
                             y_rear_limit=S.Y_DOOR_F_FRONT + 0.001, is_front=True,
                             col=col_body, parent=root_parent)
        _build_radial_fender(f"Rear_Quarter_{tag}", side, y_front_limit=-0.920,
                             y_rear_limit=BS.eval_tl_side_cut_y(0.540), is_front=False,
                             col=col_body, parent=root_parent)
        # Маленький овальный янтарный боковой повторитель поворота на переднем крыле (фото 01 & 02!)
        y_rep, z_rep = 0.818, 0.652
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=False) + 0.0015
        make_box(f"Side_Repeater_Bezel_{tag}", size=(0.006, 0.044, 0.019),
                 location=(side * (x_rep - 0.001), y_rep, z_rep), bevel=0.007, bevel_segs=3,
                 mat_name="trim_black_matte", col=col_body, parent=root_parent)
        make_box(f"Side_Repeater_Amber_{tag}", size=(0.009, 0.038, 0.015),
                 location=(side * (x_rep + 0.002), y_rep, z_rep), bevel=0.006, bevel_segs=3,
                 mat_name="amber_repeater", col=col_body, parent=root_parent)

    _build_front_bumper_a3(col_body, parent=root_parent)
    _build_rear_bumper_a3(col_body, parent=root_parent)
    _build_roof_pillars_jambs_a3(col_body, parent=root_parent)

    pivots = {}
    pivots["Door_FL"], _  = _build_side_door_a3(-1, True,  col_clos, root_parent)
    pivots["Door_FR"], _  = _build_side_door_a3( 1, True,  col_clos, root_parent)
    pivots["Door_RL"], _  = _build_side_door_a3(-1, False, col_clos, root_parent)
    pivots["Door_RR"], _  = _build_side_door_a3( 1, False, col_clos, root_parent)
    pivots["Hood"], _     = _build_hood_a3(col_clos, root_parent)
    pivots["Tailgate"], _ = _build_tailgate_a3(col_clos, root_parent)
    return pivots
