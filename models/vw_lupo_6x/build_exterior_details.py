# -*- coding: utf-8 -*-
"""
Детали экстерьера и культовая оптика VW Lupo (6X, 1998) — 1-в-1 с фото 09 и 10:
- Гладкая белая передняя маска-облицовка Candy White вокруг фар, поворотников и узкой решётки;
- Короткая узкая МАТОВО-ЧЁРНАЯ 2-ЛАМЕЛЬНАЯ трапециевидная решётка строго между круглыми поворотниками
  (|x| < 0.315) + крупная 3D-эмблема VW, входящая в полукруглый вырез капота;
- ДВЕ БОЛЬШИЕ КРУГЛЫЕ ХРУСТАЛЬНЫЕ ФАРЫ (R ≈ 0.088 м, x = ±0.545, z = 0.625) с параболическим хром-отражателем,
  колпачком лампы H4, габаритом и выпуклым прозрачным круглым стеклом;
- ДВА ОТДЕЛЬНЫХ МАЛЫХ КРУГЛЫХ ПРОЗРАЧНЫХ ПОВОРОТНИКА (R ≈ 0.036 м, x = ±0.375, z = 0.585) внутрь и чуть ниже фар;
- Передняя объёмная рамка номера WOB LU 198 (TÜV 00) с полосой DriveSim.org;
- КРУПНЫЕ КВАДРАТНО-ТРАПЕЦИЕВИДНЫЕ ПОЛНОСТЬЮ РУБИНОВЫЕ ЗАДНИЕ ФОНАРИ (Z=0.538..0.855) с фирменным
  КРУГЛЫМ БЕЛЫМ ГЛАЗКОМ ЗАДНЕГО ХОДА в нижне-наружном углу!;
- Открытый проём лобового стекла (БЕЗ стекла!), жабо, 2 дворника, антенна и крышный короб 'Driving School'!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from build_body import make_conformal_decal
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, add_subsurf, assign_planar_uv,
)


def _eval_front_mask_orient(x, z):
    """Возвращает позицию (x, y, z) и эйлеровы углы (pitch, 0, yaw) нормали к передней маске Lupo."""
    y = BS.eval_front_face_y(x, z)
    dy_dx = (BS.eval_front_face_y(x + 0.025, z) - BS.eval_front_face_y(x - 0.025, z)) / 0.05
    dy_dz = (BS.eval_front_face_y(x, z + 0.025) - BS.eval_front_face_y(x, z - 0.025)) / 0.05
    yaw = math.atan(dy_dx)
    pitch = -math.atan(dy_dz)
    return Vector((x, y, z)), (pitch, 0.0, yaw)


def _build_front_mask_grille_and_plate(col, parent):
    """
    Передняя облицовка VW Lupo (6X) — 1-в-1 с фото 09:
    - окрашенная в Candy White передняя маска вокруг 2 круглых фар, 2 круглых поворотников и решётки;
    - короткая узкая МАТОВО-ЧЁРНАЯ 2-ЛАМЕЛЬНАЯ трапециевидная решётка (|x| < 0.315);
    - крупная 3D-эмблема VW по центру + передняя рамка номера WOB LU 198 с полосой DriveSim.org.
    """
    objs = []
    z_bot, z_top = 0.522, 0.654

    # 1. Окрашенная в Candy White передняя маска (левая/правая зоны вокруг круглых фар и поворотников + нижняя перемычка)
    # Вырезы строго внутри радиусов круглых фар (R-6мм) и поворотников (R-5мм) — ободки оптики перекрывают кромку без щелей!
    for side, tag in [(-1, "L"), (1, "R")]:
        nx_m, nz_m = 48, 24
        bm = bmesh.new()
        verts = [[None] * nx_m for _ in range(nz_m)]
        x_start = 0.282
        x_end = 0.688
        for iz in range(nz_m):
            tz = iz / (nz_m - 1)
            for ix in range(nx_m):
                tx = ix / (nx_m - 1)
                ax = x_start + (x_end - x_start) * tx
                z_hi = min(0.712, BS.eval_hood_z(ax, min(BS.eval_hood_front_y(ax), 1.688)) - 0.004)
                if ax < 0.34:
                    z_hi = min(z_hi, 0.652)
                if ax > 0.62:
                    k_f = (ax - 0.62) / (x_end - 0.62)
                    z_hi = z_hi * (1.0 - k_f) + BS.eval_z_belt(1.610) * k_f
                z = z_bot + (z_hi - z_bot) * tz
                y = BS.eval_front_face_y(ax, z)
                # Плавный уход на угол крыла за внешней кромкой круглой фары
                if ax > 0.625:
                    k_w = (ax - 0.625) / (x_end - 0.625)
                    y_wing = 1.578 + 0.036 * (tz ** 1.15)
                    y = y * (1.0 - 0.85 * (k_w ** 1.25)) + y_wing * (0.85 * (k_w ** 1.25))
                    ax_w = BS.eval_body_side_x(y, z, include_wheel_flare=False) - 0.001
                    ax_eff = ax * (1.0 - k_w) + ax_w * k_w
                else:
                    ax_eff = ax
                verts[iz][ix] = bm.verts.new(Vector((side * ax_eff, y, z)))

        # 1. Определяем вырезаемые грани по исходным координатам ДО подгонки вершин
        skip_face = [[False] * (nx_m - 1) for _ in range(nz_m - 1)]
        for iz in range(nz_m - 1):
            for ix in range(nx_m - 1):
                v00, v01 = verts[iz][ix], verts[iz][ix + 1]
                v11, v10 = verts[iz + 1][ix + 1], verts[iz + 1][ix]
                cx = 0.25 * (abs(v00.co.x) + abs(v01.co.x) + abs(v11.co.x) + abs(v10.co.x))
                cz = 0.25 * (v00.co.z + v01.co.z + v11.co.z + v10.co.z)
                x_gr_z = 0.286 + (0.315 - 0.286) * max(0.0, min(1.0, (cz - 0.538) / (0.654 - 0.538)))
                if (cx < x_gr_z and cz > 0.538) \
                   or math.hypot(cx - S.HL_CENTER_X, cz - S.HL_CENTER_Z) < (S.HL_RADIUS - 0.002) \
                   or math.hypot(cx - S.TURN_CENTER_X, cz - S.TURN_CENTER_Z) < (S.TURN_RADIUS - 0.001):
                    skip_face[iz][ix] = True

        # 2. Радиально выравниваем пограничные вершины строго под резиновым уплотнителем (0 уголков и 0 щелей!)
        for iz in range(nz_m):
            for ix in range(nx_m):
                v = verts[iz][ix]
                ax = abs(v.co.x)
                for (cx_l, cz_l, r_min, r_push) in [
                    (S.HL_CENTER_X,   S.HL_CENTER_Z,   S.HL_RADIUS - 0.001,   S.HL_RADIUS + 0.0015),
                    (S.TURN_CENTER_X, S.TURN_CENTER_Z, S.TURN_RADIUS - 0.0005, S.TURN_RADIUS + 0.0012),
                ]:
                    dx = ax - cx_l
                    dz = v.co.z - cz_l
                    dist = math.hypot(dx, dz)
                    if 0.005 < dist < r_min:
                        sc = r_push / dist
                        ax_n = cx_l + dx * sc
                        zn = cz_l + dz * sc
                        v.co.x = side * ax_n
                        v.co.z = zn
                        v.co.y = BS.eval_front_face_y(ax_n, zn)

        for iz in range(nz_m - 1):
            for ix in range(nx_m - 1):
                if skip_face[iz][ix]:
                    continue
                v00, v01 = verts[iz][ix], verts[iz][ix + 1]
                v11, v10 = verts[iz + 1][ix + 1], verts[iz + 1][ix]
                if side > 0:
                    bm.faces.new((v00, v01, v11, v10))
                else:
                    bm.faces.new((v01, v00, v10, v11))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mask_o = create_mesh_object(f"Front_Fascia_Mask_Lupo_{tag}", bm,
                                    mat_name="paint_candy_white", col=col, parent=parent,
                                    smooth=True, edge_split_deg=50.0)
        objs.append(mask_o)

    # Нижняя белая планка-перемычка под чёрной решёткой (строго заподлицо с передней маской!)
    g_gbot = []
    for dz, dy in [(0.0, -0.022), (0.0, 0.0), (0.020, 0.0), (0.020, -0.022)]:
        row = [Vector((-0.305 + 0.610 * ix / 17.0,
                       BS.eval_front_face_y(-0.305 + 0.610 * ix / 17.0, 0.521 + dz) + dy,
                       0.521 + dz)) for ix in range(18)]
        g_gbot.append(row)
    objs.append(create_mesh_object("Front_Mask_UnderGrille_Bar", build_grid_bmesh(g_gbot, closed_u=True),
                                   mat_name="paint_candy_white", col=col, parent=parent, smooth=True))

    # 2. КОРОТКАЯ УЗКАЯ МАТОВО-ЧЁРНАЯ 2-ЛАМЕЛЬНАЯ ТРАПЕЦИЕВИДНАЯ РЕШЁТКА LUPO (|x| < 0.315 — фото 09!)
    z_g0, z_g1 = 0.538, 0.652

    def grille_half_w(z):
        t = max(0.0, min(1.0, (z - z_g0) / (z_g1 - z_g0)))
        return 0.286 * (1.0 - t) + 0.316 * t

    # Чёрная подложка-сетка в глубине решётки
    g_back = []
    for iz in range(6):
        z = z_g0 + (z_g1 - z_g0) * iz / 5.0
        hw = grille_half_w(z) + 0.006
        row = [Vector((-hw + 2.0 * hw * ix / 17.0,
                       BS.eval_front_face_y(-hw + 2.0 * hw * ix / 17.0, z) - 0.024, z)) for ix in range(18)]
        g_back.append(row)
    objs.append(create_mesh_object("Grille_Inner_Backing_Lupo", build_grid_bmesh(g_back),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Трапециевидная матово-чёрная окантовка решётки (верх, низ, 2 наклонные боковины)
    for z_f, ftag in [(z_g0 + 0.005, "Bot"), (z_g1 - 0.004, "Top")]:
        hw = grille_half_w(z_f)
        g_fr = []
        for dz, dy in [(-0.005, -0.022), (-0.005, 0.003), (0.005, 0.003), (0.005, -0.022)]:
            row = [Vector((-hw + 2.0 * hw * ix / 15.0,
                           BS.eval_front_face_y(-hw + 2.0 * hw * ix / 15.0, z_f + dz) + dy,
                           z_f + dz)) for ix in range(16)]
            g_fr.append(row)
        objs.append(create_mesh_object(f"Grille_Frame_{ftag}_Lupo", build_grid_bmesh(g_fr, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
    for side, tag in [(-1, "L"), (1, "R")]:
        g_sd = []
        for iz in range(8):
            z = z_g0 + (z_g1 - z_g0) * iz / 7.0
            hw = grille_half_w(z)
            yf = BS.eval_front_face_y(hw, z)
            g_sd.append([
                Vector((side * (hw - 0.005), yf + 0.003, z)),
                Vector((side * (hw + 0.007), yf + 0.003, z)),
                Vector((side * (hw + 0.007), yf - 0.024, z)),
                Vector((side * (hw - 0.005), yf - 0.024, z)),
            ])
        objs.append(create_mesh_object(f"Grille_Frame_Side_{tag}_Lupo", build_grid_bmesh(g_sd, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # ДВЕ чёткие матово-чёрные горизонтальные ламели решётки VW Lupo (строго 2 ламели — фото 09!)
    for il, z_bar in enumerate([0.576, 0.614]):
        hw = grille_half_w(z_bar)
        for side, tag in [(-1, "L"), (1, "R")]:
            g_slat = []
            x0 = side * 0.048
            x1 = side * (hw - 0.002)
            xs = [x0 + (x1 - x0) * k / 11.0 for k in range(12)]
            if side < 0:
                xs.reverse()
            for dz, dy in [(-0.0062, -0.020), (-0.0062, 0.0045), (0.0062, 0.0025), (0.0062, -0.020)]:
                row = [Vector((x, BS.eval_front_face_y(x, z_bar + dz) + dy, z_bar + dz)) for x in xs]
                g_slat.append(row)
            objs.append(create_mesh_object(f"Grille_BlackSlat_Lupo_{il+1}_{tag}",
                                           build_grid_bmesh(g_slat, closed_u=True),
                                           mat_name="trim_black_matte", col=col, parent=parent,
                                           smooth=True, edge_split_deg=42.0))

    # 3. Крупная 3D-эмблема VW по центру чёрной решётки Lupo (верхняя дуга входит в вырез капота — фото 09!)
    z_em = 0.612
    y_em = BS.eval_front_face_y(0.0, z_em) + 0.007
    dy_em = BS.eval_front_face_y(0.0, z_em + 0.04) - BS.eval_front_face_y(0.0, z_em - 0.04)
    tilt_em = -math.atan2(dy_em, 0.08)
    vw_piv = make_empty("Front_VW_Emblem_Pivot", location=(0.0, y_em, z_em),
                        rotation=(tilt_em, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_cylinder("Front_VW_Emblem_Backing", radius=0.052, depth=0.022, segments=36,
                              axis="Y", location=(0.0, -0.008, 0.0), mat_name="gloss_black",
                              col=col, parent=vw_piv))
    objs.append(make_hollow_cylinder("Front_VW_Emblem_Ring", r_outer=0.056, r_inner=0.049, depth=0.014,
                                     segments=36, axis="Y", location=(0.0, 0.001, 0.0),
                                     mat_name="chrome", col=col, parent=vw_piv))
    for (p1, p2) in [
        ((-0.030, 0.039), (-0.010, -0.039)), ((-0.010, -0.039), (0.000, -0.002)),
        ((0.000, -0.002), (0.010, -0.039)),  ((0.010, -0.039),  (0.030, 0.039)),
        ((-0.018, 0.042), (0.000,  0.007)),  ((0.000,  0.007),  (0.018, 0.042)),
    ]:
        objs.append(make_tube_along_points("Front_VW_Emblem_Stroke",
                                           [Vector((p1[0], 0.0075, p1[1])), Vector((p2[0], 0.0075, p2[1]))],
                                           radius=0.0044, segments=8, samples=4,
                                           mat_name="chrome", col=col, parent=vw_piv))

    # 4. Передняя объёмная рамка номера WOB LU 198 (TÜV 00) с полосой DriveSim.org
    z_fp = 0.405
    y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.014
    dy_fp = BS.eval_front_face_y(0.0, z_fp + 0.05) - BS.eval_front_face_y(0.0, z_fp - 0.05)
    tilt_fp = -math.atan2(dy_fp, 0.10)
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, z_fp),
                         rotation=(tilt_fp, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_box("Front_License_Plate_Plinth", size=(0.510, 0.028, 0.124),
                         location=(0.0, -0.016, -0.004), bevel=0.003,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimTop", size=(0.514, 0.009, 0.008),
                         location=(0.0, 0.002, 0.057), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimL", size=(0.008, 0.009, 0.128),
                         location=(-0.254, 0.002, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimR", size=(0.008, 0.009, 0.128),
                         location=( 0.254, 0.002, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimBot", size=(0.514, 0.009, 0.018),
                         location=(0.0, 0.002, -0.062), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    g_fbot = [
        [Vector(( 0.245, 0.0068, -0.0705)), Vector((-0.245, 0.0068, -0.0705))],
        [Vector(( 0.245, 0.0068, -0.0535)), Vector((-0.245, 0.0068, -0.0535))],
    ]
    objs.append(make_conformal_decal("Front_PlateHolder_Text", g_fbot, [0.0, 1.0], [0.0, 1.0],
                                     "plate_holder_drivesim", col=col, parent=fpl_piv, flip_normal=False))
    pl_f = make_box("Front_License_Plate", size=(0.500, 0.004, 0.108),
                    location=(0.0, 0.0025, 0.0), bevel=0.001,
                    mat_name="license_plate", col=col, parent=fpl_piv)
    assign_planar_uv(pl_f.data, axis="Y", flip_x=True, flip_y=False)
    objs.append(pl_f)
    for x_sc, stag in [(-0.195, "L"), (0.195, "R")]:
        objs.append(make_cylinder(f"Front_License_Plate_Bolt_{stag}", radius=0.0032, depth=0.003,
                                  segments=12, axis="Y", location=(x_sc, 0.0052, 0.0),
                                  mat_name="chrome", col=col, parent=fpl_piv))
    return objs


def _make_domed_round_lens(name, radius, dome_h, mat_name, col, parent, y_off=0.0, n_rad=8, n_ang=36):
    """Гладкая выпуклая круглая хрустальная линза (ось +Y наружу)."""
    g = []
    for ir in range(n_rad):
        frac = 0.04 + 0.96 * ir / (n_rad - 1)
        r = radius * frac
        y = y_off + dome_h * math.sqrt(max(0.0, 1.0 - frac * frac))
        row = [Vector((r * math.cos(2.0 * math.pi * k / n_ang), y, r * math.sin(2.0 * math.pi * k / n_ang)))
               for k in range(n_ang)]
        g.append(row)
    bm = build_grid_bmesh(g, closed_v=True)
    # Закрываем центральный полюс линзы
    center_v = bm.verts.new(Vector((0.0, y_off + dome_h, 0.0)))
    inner_verts = bm.verts[:n_ang]
    for k in range(n_ang):
        k2 = (k + 1) % n_ang
        try:
            bm.faces.new((center_v, inner_verts[k2], inner_verts[k]))
        except ValueError:
            pass
    o = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                           smooth=True, edge_split_deg=None)
    add_subsurf(o, 1, 1)
    return o


def _make_parabolic_reflector(name, radius, depth, mat_name, col, parent, y_front=-0.004, n_rad=10, n_ang=36):
    """Параболический гранёный хрустальный отражатель круглой фары/поворотника Lupo."""
    g = []
    for ir in range(n_rad):
        frac = 0.14 + 0.86 * ir / (n_rad - 1)
        r = radius * frac
        y = (y_front - depth) + depth * (frac ** 1.85)
        row = [Vector((r * math.cos(2.0 * math.pi * k / n_ang), y, r * math.sin(2.0 * math.pi * k / n_ang)))
               for k in range(n_ang)]
        g.append(row)
    bm = build_grid_bmesh(g, closed_v=True)
    center_v = bm.verts.new(Vector((0.0, y_front - depth, 0.0)))
    inner_verts = bm.verts[:n_ang]
    for k in range(n_ang):
        k2 = (k + 1) % n_ang
        try:
            bm.faces.new((center_v, inner_verts[k], inner_verts[k2]))
        except ValueError:
            pass
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=None)


def _build_round_headlights_and_turn_signals_lupo(col, parent):
    """
    Культовая четырёхглазая круглая передняя оптика VW Lupo (6X, 1998) — 1-в-1 с фото 09:
    1. ДВЕ БОЛЬШИЕ КРУГЛЫЕ ХРУСТАЛЬНЫЕ ФАРЫ (R = 0.088 м, x = ±0.545, z = 0.625)
       с блестящим параболическим отражателем, колпачком лампы H4, габаритом и круглым прозрачным стеклом;
    2. ДВА ОТДЕЛЬНЫХ МАЛЫХ КРУГЛЫХ ПРОЗРАЧНЫХ ПОВОРОТНИКА (R = 0.036 м, x = ±0.375, z = 0.585)
       внутрь и чуть ниже главных фар, с хрустальным отражателем и янтарной лампой внутри!
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        # === A. БОЛЬШАЯ КРУГЛАЯ ХРУСТАЛЬНАЯ ФАРА VW LUPO (R = 0.088 м) ===
        pos_hl, rot_hl = _eval_front_mask_orient(side * S.HL_CENTER_X, S.HL_CENTER_Z)
        # Выдвигаем слегка вперёд (на 4 мм) для чёткой выпуклой посадки в круглый вырез капота и маски
        hl_piv = make_empty(f"Headlight_Round_Pivot_{tag}", location=pos_hl + Vector((0.0, 0.004, 0.0)),
                            rotation=rot_hl, col=col, parent=parent, size=0.02)

        r_hl = S.HL_RADIUS
        # ПОЛЫЙ чёрный цилиндрический корпус фары + задняя крышка ПОЗАДИ отражателя (не перекрывает стекло!)
        objs.append(make_hollow_cylinder(f"Headlight_Round_HousingWall_{tag}",
                                         r_outer=r_hl + 0.004, r_inner=r_hl - 0.002, depth=0.092,
                                         segments=36, axis="Y", location=(0.0, -0.048, 0.0),
                                         mat_name="trim_black_matte", col=col, parent=hl_piv))
        objs.append(make_cylinder(f"Headlight_Round_HousingBack_{tag}", radius=r_hl + 0.003, depth=0.008,
                                  segments=36, axis="Y", location=(0.0, -0.092, 0.0),
                                  mat_name="trim_black_matte", col=col, parent=hl_piv))
        # Резиновый круговой уплотнитель по стыку с маской/капотом/крылом
        objs.append(make_hollow_cylinder(f"Headlight_Round_RubberSeal_{tag}",
                                         r_outer=r_hl + 0.0055, r_inner=r_hl - 0.002, depth=0.012,
                                         segments=36, axis="Y", location=(0.0, -0.002, 0.0),
                                         mat_name="rubber_black", col=col, parent=hl_piv))
        # Яркий хрустальный внутренний ободок + параболический отражатель H4 + ступенчатые кольца хрусталя!
        objs.append(make_hollow_cylinder(f"Headlight_Round_ChromeRing_{tag}",
                                         r_outer=r_hl - 0.001, r_inner=r_hl - 0.008, depth=0.018,
                                         segments=36, axis="Y", location=(0.0, -0.007, 0.0),
                                         mat_name="headlight_crystal_chrome", col=col, parent=hl_piv))
        objs.append(_make_parabolic_reflector(f"Headlight_Round_Reflector_{tag}",
                                              radius=r_hl - 0.003, depth=0.056,
                                              mat_name="headlight_crystal_chrome", col=col, parent=hl_piv,
                                              y_front=-0.004))
        objs.append(make_hollow_cylinder(f"Headlight_InnerFacetRing_{tag}",
                                         r_outer=0.052, r_inner=0.044, depth=0.012,
                                         segments=24, axis="Y", location=(0.0, -0.036, 0.0),
                                         mat_name="mirror_chrome", col=col, parent=hl_piv))
        # Центральный хромированный колпачок лампы H4 + цоколь + лампа габарита W5W внизу
        objs.append(make_cylinder(f"Headlight_H4_BulbCap_{tag}", radius=0.018, depth=0.042,
                                  segments=24, axis="Y", location=(0.0, -0.034, 0.0), bevel=0.006,
                                  mat_name="chrome", col=col, parent=hl_piv))
        objs.append(make_cylinder(f"Headlight_H4_BulbTip_{tag}", radius=0.009, depth=0.018,
                                  segments=16, axis="Y", location=(0.0, -0.012, 0.0), bevel=0.004,
                                  mat_name="headlight_crystal_chrome", col=col, parent=hl_piv))
        objs.append(make_cylinder(f"Headlight_ParkingBulb_{tag}", radius=0.0075, depth=0.018,
                                  segments=14, axis="Y", location=(0.0, -0.034, -0.046),
                                  mat_name="headlight_crystal_chrome", col=col, parent=hl_piv))
        # Выпуклое круглое прозрачное хрустальное стекло фары Lupo!
        objs.append(_make_domed_round_lens(f"Headlight_Round_CrystalLens_{tag}",
                                           radius=r_hl - 0.001, dome_h=0.016,
                                           mat_name="glass_headlight", col=col, parent=hl_piv, y_off=0.001))

        # === B. ОТДЕЛЬНЫЙ МАЛЫЙ КРУГЛЫЙ ПРОЗРАЧНЫЙ ПОВОРОТНИК VW LUPO (R = 0.036 м) ===
        pos_tn, rot_tn = _eval_front_mask_orient(side * S.TURN_CENTER_X, S.TURN_CENTER_Z)
        tn_piv = make_empty(f"TurnSignal_Round_Pivot_{tag}", location=pos_tn + Vector((0.0, 0.003, 0.0)),
                            rotation=rot_tn, col=col, parent=parent, size=0.015)

        r_tn = S.TURN_RADIUS
        objs.append(make_hollow_cylinder(f"TurnSignal_Round_HousingWall_{tag}",
                                         r_outer=r_tn + 0.0035, r_inner=r_tn - 0.0015, depth=0.056,
                                         segments=28, axis="Y", location=(0.0, -0.030, 0.0),
                                         mat_name="trim_black_matte", col=col, parent=tn_piv))
        objs.append(make_cylinder(f"TurnSignal_Round_HousingBack_{tag}", radius=r_tn + 0.0025, depth=0.006,
                                  segments=28, axis="Y", location=(0.0, -0.056, 0.0),
                                  mat_name="trim_black_matte", col=col, parent=tn_piv))
        objs.append(make_hollow_cylinder(f"TurnSignal_Round_RubberSeal_{tag}",
                                         r_outer=r_tn + 0.004, r_inner=r_tn - 0.0015, depth=0.010,
                                         segments=28, axis="Y", location=(0.0, -0.002, 0.0),
                                         mat_name="rubber_black", col=col, parent=tn_piv))
        objs.append(_make_parabolic_reflector(f"TurnSignal_Round_Reflector_{tag}",
                                              radius=r_tn - 0.002, depth=0.028,
                                              mat_name="headlight_crystal_chrome", col=col, parent=tn_piv,
                                              y_front=-0.003, n_rad=7, n_ang=28))
        objs.append(make_cylinder(f"TurnSignal_Round_AmberBulb_{tag}", radius=0.011, depth=0.022,
                                  segments=16, axis="Y", location=(0.0, -0.016, 0.0), bevel=0.004,
                                  mat_name="amber_bulb", col=col, parent=tn_piv))
        objs.append(_make_domed_round_lens(f"TurnSignal_Round_ClearLens_{tag}",
                                           radius=r_tn - 0.001, dome_h=0.009,
                                           mat_name="glass_headlight", col=col, parent=tn_piv,
                                           y_off=0.001, n_rad=6, n_ang=28))
    return objs


def _build_taillights_lupo(col, parent):
    """
    Культовые КРУПНЫЕ КВАДРАТНО-ТРАПЕЦИЕВИДНЫЕ ПОЛНОСТЬЮ РУБИНОВЫЕ ЗАДНИЕ ФОНАРИ VW Lupo (6X) — фото 10:
    - Высота Z = 0.538 .. 0.855, плавно огибают задний угол крыла сразу за лючком бензобака;
    - Весь блок — насыщенный рубиново-красный с мягкой горизонтальной гранью посередине (v = 0.44);
    - Фирменный КРУГЛЫЙ БЕЛЫЙ/ПРОЗРАЧНЫЙ ГЛАЗОК ФОНАРЯ ЗАДНЕГО ХОДА (R ≈ 0.033 м) в нижне-наружном углу!
    """
    objs = []
    z_bot, z_top = 0.538, 0.855

    for side, tag in [(-1, "L"), (1, "R")]:
        def tl_pt(u, v, depth_off=0.0):
            z = z_bot + (z_top - z_bot) * v
            y_side_cut = BS.eval_tl_side_cut_y(z)
            x_in = BS.eval_tailgate_width_x(z) + 0.004
            x_side = BS.eval_body_side_x(y_side_cut, z, include_wheel_flare=False)
            x_corner = max(x_in + 0.04, x_side - 0.042)
            if u <= 0.66:
                t = u / 0.66
                x_mag = x_in + (x_corner - x_in) * t
                y = BS.eval_rear_face_y(x_mag, z)
                n_out = Vector((side * 0.24 * (t ** 1.5), -1.0, 0.0)).normalized()
            else:
                t = (u - 0.66) / 0.34
                ang = t * math.pi * 0.5
                y_c = BS.eval_rear_face_y(x_corner, z)
                x_mag = x_corner + (x_side - x_corner) * math.sin(ang)
                y = y_c + (y_side_cut - y_c) * (1.0 - math.cos(ang))
                n_out = Vector((side * math.sin(ang), -math.cos(ang), 0.0)).normalized()
            return Vector((side * x_mag, y, z)) + n_out * depth_off

        # Герметичный корпус фонаря + резиновый уплотнитель
        nu_h, nv_h = 14, 12
        g_hsg = [[tl_pt(iu / (nu_h - 1), iv / (nv_h - 1), depth_off=-0.046) for iu in range(nu_h)] for iv in range(nv_h)]
        if side > 0:
            g_hsg = [list(reversed(r)) for r in g_hsg]
        objs.append(create_mesh_object(f"Taillight_HousingBack_{tag}", build_grid_bmesh(g_hsg),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        tl_perim = (
            [(k / 11.0, 0.0) for k in range(12)]
            + [(1.0, k / 8.0) for k in range(1, 9)]
            + [(1.0 - k / 11.0, 1.0) for k in range(1, 12)]
            + [(0.0, 1.0 - k / 8.0) for k in range(1, 8)]
        )
        g_tl_walls = [
            [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim],
            [tl_pt(u, v, depth_off=-0.046) for (u, v) in tl_perim],
        ]
        objs.append(create_mesh_object(f"Taillight_HousingWalls_{tag}",
                                       build_grid_bmesh(g_tl_walls, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        seal_p = [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim]
        objs.append(make_tube_along_points(f"Taillight_Seal_{tag}", seal_p, radius=0.0034, segments=6,
                                           samples=len(seal_p), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # Рубиново-красный верхний и нижний блоки фонаря VW Lupo (с тонкой аккуратной линией шва на v=0.45)
        sectors = [
            ("TopRubyMain", 0.006, 0.994, 0.453, 0.992, "taillight_red", "taillight_reflector_red"),
            ("BotRubyMain", 0.006, 0.994, 0.008, 0.449, "taillight_red", "taillight_reflector_red"),
        ]
        for s_tag, u0, u1, v0, v1, lmat, rmat in sectors:
            g_l = [[tl_pt(u0 + (u1 - u0) * iu / 13.0, v0 + (v1 - v0) * iv / 7.0, depth_off=0.0015)
                    for iu in range(14)] for iv in range(8)]
            g_r = [[tl_pt(u0 + 0.02 + (u1 - u0 - 0.04) * iu / 11.0,
                          v0 + 0.02 + (v1 - v0 - 0.04) * iv / 5.0, depth_off=-0.020)
                    for iu in range(12)] for iv in range(6)]
            if side < 0:
                g_l = [list(reversed(r)) for r in g_l]
                g_r = [list(reversed(r)) for r in g_r]
            lo = create_mesh_object(f"Taillight_{s_tag}_Lens_Lupo_{tag}",
                                    build_grid_bmesh(g_l, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=lmat, col=col, parent=parent, smooth=True)
            ro = create_mesh_object(f"Taillight_{s_tag}_Reflector_Lupo_{tag}",
                                    build_grid_bmesh(g_r, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=rmat, col=col, parent=parent, smooth=True)
            assign_planar_uv(lo.data, axis="Y")
            assign_planar_uv(ro.data, axis="Y")
            objs.append(lo)
            objs.append(ro)

        # Тонкая горизонтальная внутренняя перегородка
        g_hd = [[tl_pt(iu / 10.0, 0.452, depth_off=-0.042) for iu in range(11)],
                [tl_pt(iu / 10.0, 0.452, depth_off=-0.001) for iu in range(11)]]
        objs.append(create_mesh_object(f"Taillight_HorizDivider_Lupo_{tag}", build_grid_bmesh(g_hd),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        # ФИРМЕННЫЙ КРУГЛЫЙ БЕЛЫЙ/ПРОЗРАЧНЫЙ ГЛАЗОК ФОНАРЯ ЗАДНЕГО ХОДА В НИЖНЕ-НАРУЖНОМ УГЛУ LUPO!
        # Расположен на задней наружной части нижнего пояса (u=0.52, v=0.22 — отлично виден сзади и в 3/4!)
        u_rev, v_rev = 0.50, 0.22
        p_rev = tl_pt(u_rev, v_rev, depth_off=0.002)
        p_rev_u = tl_pt(u_rev + 0.04, v_rev, depth_off=0.002)
        p_rev_v = tl_pt(u_rev, v_rev + 0.04, depth_off=0.002)
        t_u = (p_rev_u - p_rev).normalized()
        t_v = (p_rev_v - p_rev).normalized()
        n_rev = (t_v.cross(t_u) if side > 0 else t_u.cross(t_v)).normalized()
        if n_rev.y > 0:
            n_rev = -n_rev
        # Ориентируем ось -Y цилиндра строго вдоль n_rev
        rot_rev = (-n_rev).to_track_quat("Y", "Z").to_euler()
        rev_piv = make_empty(f"Taillight_RoundReverse_Pivot_{tag}", location=p_rev,
                             rotation=rot_rev, col=col, parent=parent, size=0.012)
        objs.append(make_cylinder(f"Taillight_RoundReverse_ChromeCup_{tag}", radius=0.032, depth=0.022,
                                  segments=28, axis="Y", location=(0.0, 0.010, 0.0),
                                  mat_name="headlight_crystal_chrome", col=col, parent=rev_piv))
        objs.append(make_hollow_cylinder(f"Taillight_RoundReverse_Rim_{tag}", r_outer=0.034, r_inner=0.030,
                                         depth=0.008, segments=28, axis="Y", location=(0.0, -0.001, 0.0),
                                         mat_name="chrome", col=col, parent=rev_piv))
        objs.append(make_cylinder(f"Taillight_RoundReverse_WhiteLens_{tag}", radius=0.031, depth=0.006,
                                  segments=28, axis="Y", location=(0.0, -0.003, 0.0), bevel=0.002,
                                  mat_name="taillight_clear", col=col, parent=rev_piv))
    return objs


def _build_cowl_wipers_windshield_seal(col, parent):
    """Открытый проём лобового стекла VW Lupo (БЕЗ стекла!), уплотнитель, жабо и 2 дворника."""
    objs = []

    ws_pts = []
    for k in range(11):
        x = -0.69 + 1.38 * k / 10.0
        y = 0.635 + 0.020 * (1.0 - (x / 0.69) ** 2)
        z = BS.eval_hood_z(x, y) - 0.006
        ws_pts.append(Vector((x, y, z)))
    for k in range(1, 9):
        t = k / 8.0
        y = 0.635 * (1.0 - t) + 0.140 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((xr - 0.034, y, zr - 0.010)))
    for k in range(1, 11):
        x = 0.552 - 1.104 * k / 10.0
        ws_pts.append(Vector((x, 0.140, BS.eval_roof_z(x, 0.140) - 0.008)))
    for k in range(1, 8):
        t = k / 8.0
        y = 0.140 * (1.0 - t) + 0.635 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((-(xr - 0.034), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_pts, radius=0.0068, segments=8,
                                       samples=len(ws_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    g_cowl = []
    for y_c, dz_c in [(0.608, -0.014), (0.648, -0.012), (0.692, -0.020)]:
        row = []
        for ix in range(16):
            x = -0.67 + 1.34 * ix / 15.0
            row.append(Vector((x, y_c, BS.eval_hood_z(x, y_c) + dz_c)))
        g_cowl.append(row)
    objs.append(create_mesh_object("Cowl_Plenum_Grille", build_grid_bmesh(g_cowl, flange_depth=0.016, flange_dir=(0, 0, -1)),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    for x_sp, x_end, y_end, w_tag in [(-0.43, -0.04, 0.635, "L"), (0.04, 0.43, 0.628, "R")]:
        z_sp = BS.eval_hood_z(x_sp, 0.644) - 0.006
        z_end = BS.eval_hood_z(x_end, y_end) + 0.002
        objs.append(make_cylinder(f"Wiper_Spindle_{w_tag}", radius=0.009, depth=0.020, segments=12,
                                  axis="Z", location=(x_sp, 0.644, z_sp + 0.004),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_tube_along_points(
            f"Wiper_Arm_{w_tag}",
            [(x_sp, 0.644, z_sp + 0.011), (0.5 * (x_sp + x_end), 0.636, 0.5 * (z_sp + z_end) + 0.014),
             (x_end, y_end, z_end + 0.007)],
            radius=0.0055, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=parent
        ))
        x_b0 = x_end + (0.20 if w_tag == "L" else 0.18)
        x_b1 = x_end - (0.11 if w_tag == "L" else 0.12)
        objs.append(make_tube_along_points(
            f"Wiper_Blade_{w_tag}",
            [(x_b0, y_end + 0.006, BS.eval_hood_z(x_b0, y_end) + 0.006),
             (x_b1, y_end - 0.004, BS.eval_hood_z(x_b1, y_end) + 0.004)],
            radius=0.006, segments=6, samples=8, mat_name="rubber_black", col=col, parent=parent
        ))
    return objs


def _build_roof_driving_school_sign_and_antenna(col, parent):
    """Крышный короб 'Driving School' между открытым люком и задней антенной VW Lupo (6X)!"""
    objs = []
    y_c = -0.770
    hw = 0.445
    z_roof_mid = BS.eval_roof_z(0.0, y_c)
    z_base = z_roof_mid + 0.010
    h_box = 0.138
    z_top = z_base + h_box

    for x_f, ftag in [(-0.35, "L"), (0.0, "C"), (0.35, "R")]:
        z_rf = BS.eval_roof_z(x_f, y_c)
        h_leg = max(0.015, (z_base + 0.006) - (z_rf - 0.004))
        objs.append(make_box(f"RoofSign_RubberPad_{ftag}", size=(0.100, 0.152, 0.012),
                             location=(x_f, y_c, z_rf + 0.001), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"RoofSign_FootBracket_{ftag}", size=(0.064, 0.110, h_leg),
                             location=(x_f, y_c, z_rf + h_leg * 0.5), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    objs.append(make_box("RoofSign_BasePlinth", size=(hw * 2.0 + 0.012, 0.138, 0.020),
                         location=(0.0, y_c, z_base + 0.004), bevel=0.005,
                         mat_name="roof_sign_frame_blue", col=col, parent=parent))

    prof_yz = [
        (y_c + 0.062, z_base + 0.012),
        (y_c + 0.050, z_top  - 0.015),
        (y_c + 0.032, z_top),
        (y_c - 0.032, z_top),
        (y_c - 0.050, z_top  - 0.015),
        (y_c - 0.062, z_base + 0.012),
    ]
    g_body = []
    for ix, x_val in enumerate([-hw - 0.004, -hw + 0.012, 0.0, hw - 0.012, hw + 0.004]):
        sc = 0.88 if ix in (0, 4) else 1.0
        zc_m = 0.5 * (z_base + z_top)
        row = [Vector((x_val, y_c + (py - y_c) * sc, zc_m + (pz - zc_m) * sc)) for (py, pz) in prof_yz]
        g_body.append(row)
    objs.append(create_mesh_object("RoofSign_FrameHousing", build_grid_bmesh(g_body, closed_v=True),
                                   mat_name="roof_sign_frame_blue", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"RoofSign_EndCap_{tag}", size=(0.015, 0.114, h_box - 0.018),
                             location=(side * hw, y_c, z_base + h_box * 0.5 + 0.004), bevel=0.006,
                             mat_name="roof_sign_frame_blue", col=col, parent=parent))

    hw_p = hw - 0.015
    z_p0, z_p1 = z_base + 0.017, z_top - 0.015
    g_pf = [
        [Vector(( hw_p, y_c + 0.063, z_p0)), Vector((-hw_p, y_c + 0.063, z_p0))],
        [Vector(( hw_p, y_c + 0.052, z_p1)), Vector((-hw_p, y_c + 0.052, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Front", g_pf, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    g_pr = [
        [Vector((-hw_p, y_c - 0.063, z_p0)), Vector(( hw_p, y_c - 0.063, z_p0))],
        [Vector((-hw_p, y_c - 0.052, z_p1)), Vector(( hw_p, y_c - 0.052, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Rear", g_pr, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    # Задняя наклонная штыревая антенна VW Lupo на задней кромке крыши (Y=-1.28 — фото 10!)
    y_ant = -1.280
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.034, 0.056, 0.020),
                         location=(0.0, y_ant, z_ant + 0.007), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Roof_Antenna_Mast",
        [(0.0, y_ant - 0.006, z_ant + 0.015), (0.0, y_ant - 0.160, z_ant + 0.250)],
        radius=0.0030, segments=8, samples=8, mat_name="rubber_black", col=col, parent=parent
    ))
    return objs


def build_exterior_details(root_parent):
    """Собирает всю культовую круглую оптику, решётку, задние фонари, номер, жабо и короб Driving School VW Lupo."""
    col = get_or_create_collection("03_Exterior_Details_Optics")
    _build_front_mask_grille_and_plate(col, root_parent)
    _build_round_headlights_and_turn_signals_lupo(col, root_parent)
    _build_taillights_lupo(col, root_parent)
    _build_cowl_wipers_windshield_seal(col, root_parent)
    _build_roof_driving_school_sign_and_antenna(col, root_parent)
