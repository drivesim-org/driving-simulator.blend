# -*- coding: utf-8 -*-
"""
Детали экстерьера и культовая оптика BMW 5 Series E39 Touring (2000 Facelift):
- Двойные «ноздри» BMW Facelift 2000 (широкие хромированные рамки + чёрные вертикальные ламели,
  утопленные в белую переднюю маску кузова);
- Передняя объёмная 4-сторонняя рамка номера Мюнхена 'M E3 900' с полосой DriveSim.org;
- Культовые фары E39 Facelift (09/2000, Hella Celis): 4 круглых прожектора (ближний ксенон + дальний H7),
  4 СВЕТЯЩИХСЯ КОЛЬЦА 'ANGEL EYES / CELIS' + белые рифлёные угловые поворотники!
- Внешние секции широких L-образных задних фонарей Touring Facelift 2000:
  белая верхняя секция поворотника + рубиновая нижняя с 3 светящимися световодами Celis!
- Открытый проём лобового стекла с уплотнителем (БЕЗ стекла!), жабо, передние дворники;
- Двухсторонний бело-синий крышный световой короб 'Driving School' между люком и антенной!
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


def _build_bmw_kidney_grille_and_plate(col, parent):
    """
    Двойные «ноздри» BMW E39 Facelift (09/2000):
    - Белая передняя маска-перемычка (Alpinweiß III) между фарами (Z=0.562..0.728);
    - Две широкие хромированные рамки Facelift 2000 с характерным сужением по внутренним углам;
    - По 11 вертикальных чёрных ламелей в каждой ноздре + глубокая тёмная подложка за ними;
    - Передняя объёмная 4-сторонняя рамка номера 'M E3 900' с полосой DriveSim.org!
    """
    objs = []
    x_mask = 0.376
    z_bot, z_top = 0.562, 0.726

    # 1. Окрашенная в Alpinweiß III передняя маска между фарами (вокруг ноздрей, 0 щелей!)
    g_mask = []
    for iz in range(8):
        z = z_bot + (z_top - z_bot) * iz / 7.0
        row = []
        for ix in range(20):
            x = -x_mask + 2.0 * x_mask * ix / 19.0
            y = BS.eval_front_face_y(x, z) - 0.002
            row.append(Vector((x, y, z)))
        g_mask.append(row)
    objs.append(create_mesh_object("Front_Nose_Mask_White",
                                   build_grid_bmesh(g_mask, flange_depth=0.032, flange_dir=(0, -1, 0)),
                                   mat_name="paint_alpine_white", col=col, parent=parent,
                                   smooth=True, edge_split_deg=48.0))

    # 2. ДВОЙНЫЕ ХРОМИРОВАННЫЕ «НОЗДРИ» BMW E39 FACELIFT 2000 (левая и правая!)
    # Каждая ноздря: по X от |x|=0.024 до 0.312 (ширина 288 мм!), по Z от 0.578 до 0.718 (высота 140 мм!)
    for side, tag in [(-1, "L"), (1, "R")]:
        cx_k = side * 0.168
        cz_k = 0.648
        rx_k = 0.136
        rz_k = 0.068
        n_ring = 36

        def _kidney_pt(ang, scale=1.0):
            # Узнаваемый контур ноздри BMW E39 Facelift: шире сверху, мягко скруглена снизу-внутри!
            ca, sa = math.cos(ang), math.sin(ang)
            ux = math.copysign(abs(ca) ** 0.52, ca) * scale
            uz = math.copysign(abs(sa) ** 0.52, sa) * scale
            # Скос нижнего внутреннего угла к центру (side * ux < 0 и uz < 0)
            inward = max(0.0, -(side * ux))
            bot_f  = max(0.0, -uz)
            ux -= side * 0.12 * inward * bot_f
            uz += 0.10 * inward * bot_f
            # Лёгкое сужение нижнего наружного края (классика E39!)
            outward = max(0.0, side * ux)
            ux -= side * 0.08 * outward * bot_f
            xx = cx_k + ux * rx_k
            zz = cz_k + uz * rz_k
            return xx, zz

        # Глубокая чёрная ниша-подложка внутри ноздри (строго СПЕРЕДИ белой маски -> 0 белого просвета!)
        bm_bk = bmesh.new()
        vc = bm_bk.verts.new(Vector((cx_k, BS.eval_front_face_y(cx_k, cz_k) + 0.001, cz_k)))
        ring_v = []
        for k in range(n_ring):
            xx, zz = _kidney_pt(2.0 * math.pi * k / n_ring, scale=0.92)
            ring_v.append(bm_bk.verts.new(Vector((xx, BS.eval_front_face_y(xx, zz) + 0.001, zz))))
        for k in range(n_ring):
            k2 = (k + 1) % n_ring
            bm_bk.faces.new((vc, ring_v[k], ring_v[k2]))
        objs.append(create_mesh_object(f"BMW_Kidney_Backing_{tag}", bm_bk,
                                       mat_name="gloss_black", col=col, parent=parent, smooth=True))

        # Широкая объёмная хромированная рамка Facelift 2000 (замкнутый тор по контуру ноздри!)
        g_rim = []
        prof_s_dy = [
            (1.04, -0.014), (1.06,  0.009), (1.01,  0.021),
            (0.91,  0.020), (0.87,  0.005), (0.87, -0.014),
        ]
        for k in range(n_ring):
            ang = 2.0 * math.pi * k / n_ring
            row = []
            for sc, dy in prof_s_dy:
                xx, zz = _kidney_pt(ang, scale=sc)
                yy = BS.eval_front_face_y(xx, zz) + dy
                row.append(Vector((xx, yy, zz)))
            g_rim.append(row)
        rim_o = create_mesh_object(f"BMW_Kidney_ChromeFrame_{tag}",
                                   build_grid_bmesh(g_rim, closed_u=True, closed_v=True),
                                   mat_name="chrome", col=col, parent=parent,
                                   smooth=True, edge_split_deg=44.0)
        objs.append(rim_o)

        # 11 чётких чёрных вертикальных ламелей (рёбер) внутри каждой ноздри (фото 03/04!)
        n_slats = 11
        for islat in range(n_slats):
            u_sl = -0.78 + 1.56 * islat / (n_slats - 1)
            x_sl = cx_k + u_sl * rx_k
            h_frac = math.sqrt(max(0.15, 1.0 - (u_sl ** 2) * 0.72))
            z0_sl = cz_k - rz_k * 0.84 * h_frac
            z1_sl = cz_k + rz_k * 0.84 * h_frac
            y_sl = BS.eval_front_face_y(x_sl, cz_k) + 0.008
            objs.append(make_box(f"BMW_Kidney_Slat_{tag}_{islat+1}",
                                 size=(0.0055, 0.016, max(0.03, z1_sl - z0_sl)),
                                 location=(x_sl, y_sl, 0.5 * (z0_sl + z1_sl)),
                                 rotation=(0.14, 0.0, 0.0), bevel=0.0012,
                                 mat_name="trim_black_matte", col=col, parent=parent))

    # 3. Передняя объёмная 4-сторонняя рамка номера Мюнхена 'M E3 900' с полосой DriveSim.org!
    z_fp = 0.452
    y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.015
    dy_fp = BS.eval_front_face_y(0.0, z_fp + 0.05) - BS.eval_front_face_y(0.0, z_fp - 0.05)
    tilt_fp = -math.atan2(dy_fp, 0.10)
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, z_fp),
                         rotation=(tilt_fp, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_box("Front_License_Plate_Plinth", size=(0.532, 0.028, 0.130),
                         location=(0.0, -0.015, -0.004), bevel=0.003,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimTop", size=(0.534, 0.009, 0.008),
                         location=(0.0, 0.002, 0.059), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimL", size=(0.008, 0.009, 0.132),
                         location=(-0.264, 0.002, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimR", size=(0.008, 0.009, 0.132),
                         location=( 0.264, 0.002, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimBot", size=(0.534, 0.009, 0.019),
                         location=(0.0, 0.002, -0.064), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    g_fbot = [
        [Vector(( 0.255, 0.0068, -0.0725)), Vector((-0.255, 0.0068, -0.0725))],
        [Vector(( 0.255, 0.0068, -0.0555)), Vector((-0.255, 0.0068, -0.0555))],
    ]
    objs.append(make_conformal_decal("Front_PlateHolder_Text", g_fbot, [0.0, 1.0], [0.0, 1.0],
                                     "plate_holder_drivesim", col=col, parent=fpl_piv, flip_normal=False))
    pl_f = make_box("Front_License_Plate", size=(0.520, 0.004, 0.112),
                    location=(0.0, 0.0025, 0.0), bevel=0.001,
                    mat_name="license_plate", col=col, parent=fpl_piv)
    assign_planar_uv(pl_f.data, axis="Y", flip_x=True, flip_y=False)
    objs.append(pl_f)
    for x_sc, stag in [(-0.205, "L"), (0.205, "R")]:
        objs.append(make_cylinder(f"Front_License_Plate_Bolt_{stag}", radius=0.0032, depth=0.003,
                                  segments=12, axis="Y", location=(x_sc, 0.0052, 0.0),
                                  mat_name="chrome", col=col, parent=fpl_piv))
    return objs


def _build_headlights_e39_angel_eyes(col, parent):
    """
    КУЛЬТОВЫЕ ФАРЫ BMW E39 FACELIFT (09/2000, Hella Celis Angel Eyes — фото 03 и 04!):
    - Широкий цельный кристально-прозрачный колпак + чёрный корпус + резиновый уплотнитель;
    - Тёмно-хромированная внутренняя маска с 2 крупными круглыми оптическими прожекторами (4 на машину!):
      1) Наружный: ксеноновая линза ближнего света в зеркальной бленде;
      2) Внутренний: крупный параболический рефлектор дальнего света H7 с лампой;
    - 4 СВЕТЯЩИХСЯ КОЛЬЦА 'ANGEL EYES / CELIS' (по 2 тёплых золотисто-янтарных световода в каждой фаре!);
    - Белый рифлёный угловой поворотник на наружном крыле фары!
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        x_in, x_out = 0.376, 0.785
        z_bot = 0.564
        nx, nz = 20, 10

        def hl_pt(u, v, y_off=0.0):
            x_mag = x_in + (x_out - x_in) * u
            z_top = BS.eval_headlight_top_z(x_mag)
            z = z_bot + (z_top - z_bot) * v
            y = BS.eval_front_face_y(x_mag, z) + y_off
            if u > 0.72:
                k = (u - 0.72) / 0.28
                y_wing = 2.118 + 0.052 * (v ** 1.15)
                y = y * (1.0 - k * 0.55) + (y_wing + y_off) * (k * 0.55)
                x_wing = BS.eval_body_side_x(y, z, include_wheel_flare=False) - 0.002
                x_mag = x_mag * (1.0 - k * 0.45) + x_wing * (k * 0.45)
            return Vector((side * x_mag, y, z))

        # 1. Прозрачный поликарбонатный колпак фары
        g_lens = [[hl_pt(ix / (nx - 1), iz / (nz - 1), y_off=0.002) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_lens = [list(reversed(r)) for r in g_lens]
        lens_o = create_mesh_object(f"Headlight_Lens_{tag}", build_grid_bmesh(g_lens),
                                    mat_name="glass_headlight", col=col, parent=parent,
                                    smooth=True, edge_split_deg=None)
        add_subsurf(lens_o, 1, 1)
        objs.append(lens_o)

        # 2. Тёмная внутренняя маска E39 Facelift + стенки корпуса + уплотнитель
        g_back = [[hl_pt(ix / (nx - 1), iz / (nz - 1), y_off=-0.078) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_back = [list(reversed(r)) for r in g_back]
        objs.append(create_mesh_object(f"Headlight_DarkMask_{tag}", build_grid_bmesh(g_back),
                                       mat_name="headlight_dark_chrome", col=col, parent=parent, smooth=True))

        perim = []
        for k in range(10):
            perim.append((k / 9.0, 0.0))
        for k in range(1, 6):
            perim.append((1.0, k / 5.0))
        for k in range(1, 10):
            perim.append((1.0 - k / 9.0, 1.0))
        for k in range(1, 5):
            perim.append((0.0, 1.0 - k / 5.0))
        g_box = [
            [hl_pt(u, v, y_off=-0.003) for (u, v) in perim],
            [hl_pt(u, v, y_off=-0.080) for (u, v) in perim],
        ]
        objs.append(create_mesh_object(f"Headlight_HousingWalls_{tag}", build_grid_bmesh(g_box, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        seal_pts = [hl_pt(u, v, y_off=-0.002) for (u, v) in perim]
        objs.append(make_tube_along_points(f"Headlight_Seal_{tag}", seal_pts, radius=0.0042, segments=6,
                                           samples=len(seal_pts), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # 3. ДВА КРУПНЫХ КРУГЛЫХ ПРОЖЕКТОРА + 2 СВЕТЯЩИХСЯ КОЛЬЦА 'ANGEL EYES / CELIS' В КАЖДОЙ ФАРЕ!
        # Внутренний (u=0.22): Дальний свет H7 + кольцо Angel Eye;
        # Центрально-наружный (u=0.56): Ксеноновый линзовый прожектор ближнего света + кольцо Angel Eye!
        for um, rad, mtag, is_xenon in [
            (0.22, 0.052, "HighBeam_Inner", False),
            (0.56, 0.054, "LowBeam_Xenon",  True),
        ]:
            p_front = hl_pt(um, 0.49, y_off=-0.012)
            dep = 0.054
            p_c = p_front + Vector((0.0, -dep * 0.50, 0.0))
            yaw_m = -side * (0.07 + 0.14 * um)

            # Глубокий зеркальный параболический рефлектор + заднее дно
            objs.append(make_hollow_cylinder(f"HL_{mtag}_Bowl_{tag}", r_outer=rad, r_inner=rad * 0.80,
                                             depth=dep, segments=36, axis="Y", location=p_c,
                                             rotation=(0.0, 0.0, yaw_m), mat_name="mirror_chrome",
                                             col=col, parent=parent))
            objs.append(make_cylinder(f"HL_{mtag}_Back_{tag}", radius=rad * 0.82, depth=0.008,
                                      segments=28, axis="Y",
                                      location=p_c + Vector((0.0, -dep * 0.44, 0.0)),
                                      rotation=(0.0, 0.0, yaw_m), mat_name="mirror_chrome",
                                      col=col, parent=parent))

            # Хромированный ободок колодца прожектора
            objs.append(make_hollow_cylinder(f"HL_{mtag}_ChromeBezel_{tag}", r_outer=rad + 0.004, r_inner=rad - 0.002,
                                             depth=0.009, segments=36, axis="Y",
                                             location=p_front - Vector((0.0, 0.007, 0.0)),
                                             rotation=(0.0, 0.0, yaw_m), mat_name="chrome",
                                             col=col, parent=parent))

            # СВЕТЯЩЕЕСЯ КОЛЬЦО 'ANGEL EYES / CELIS' (незамкнутая сверху классическая BMW-подкова/кольцо!)
            ae_pts = []
            n_ae = 34
            r_ae = rad * 0.96
            for k in range(n_ae):
                # Небольшой аутентичный зазор в самом верху кольца как у Hella E39 Angel Eyes!
                a = math.radians(104.0 + 332.0 * k / (n_ae - 1))
                lx = r_ae * math.cos(a)
                lz = r_ae * math.sin(a)
                # Поворот на yaw_m вокруг Z
                wx = p_front.x + lx * math.cos(yaw_m)
                wy = p_front.y - 0.002 + lx * math.sin(yaw_m)
                wz = p_front.z + lz
                ae_pts.append(Vector((wx, wy, wz)))
            objs.append(make_tube_along_points(f"HL_AngelEye_CelisRing_{mtag}_{tag}", ae_pts,
                                               radius=0.0044, segments=10, samples=n_ae, closed=False,
                                               mat_name="angel_eyes_glow", col=col, parent=parent))

            # Оптическое ядро прожектора (ксеноновая линза ближнего ИЛИ лампа H7 с колпачком дальнего!)
            if is_xenon:
                objs.append(make_hollow_cylinder(f"HL_Xenon_Shroud_{tag}", r_outer=rad * 0.68, r_inner=rad * 0.54,
                                                 depth=0.020, segments=28, axis="Y",
                                                 location=p_c + Vector((0.0, 0.012, 0.0)),
                                                 rotation=(0.0, 0.0, yaw_m), mat_name="chrome",
                                                 col=col, parent=parent))
                objs.append(make_cylinder(f"HL_Xenon_ProjectorLens_{tag}", radius=rad * 0.53, depth=0.018,
                                          segments=28, axis="Y",
                                          location=p_c + Vector((0.0, 0.016, 0.0)),
                                          rotation=(0.0, 0.0, yaw_m), mat_name="xenon_lens",
                                          col=col, parent=parent))
            else:
                objs.append(make_cylinder(f"HL_HighBeam_BulbCap_{tag}", radius=0.012, depth=0.032,
                                          segments=18, axis="Y",
                                          location=p_c + Vector((0.0, 0.006, 0.0)),
                                          rotation=(0.0, 0.0, yaw_m), mat_name="machined_steel",
                                          col=col, parent=parent))
                objs.append(make_cylinder(f"HL_HighBeam_BulbTip_{tag}", radius=0.008, depth=0.010,
                                          segments=16, axis="Y",
                                          location=p_c + Vector((0.0, 0.020, 0.0)),
                                          rotation=(0.0, 0.0, yaw_m), mat_name="chrome",
                                          col=col, parent=parent))

        # 4. БЕЛЫЙ УГЛОВОЙ ПОВОРОТНИК FACELIFT 2000 (u=0.78..0.97, рифлёный прозрачный блок + круглая лампа!)
        g_ts = [[hl_pt(0.77 + 0.21 * iu / 6.0, 0.14 + 0.72 * iv / 5.0, y_off=-0.014)
                 for iu in range(7)] for iv in range(6)]
        if side < 0:
            g_ts = [list(reversed(r)) for r in g_ts]
        ts_o = create_mesh_object(f"HL_WhiteTurnSignal_Diffuser_{tag}",
                                  build_grid_bmesh(g_ts, flange_depth=0.016, flange_dir=(0, -1, 0)),
                                  mat_name="taillight_clear", col=col, parent=parent, smooth=True)
        assign_planar_uv(ts_o.data, axis="Y")
        objs.append(ts_o)
        p_ts = hl_pt(0.84, 0.50, y_off=-0.034)
        objs.append(make_cylinder(f"HL_TurnSignal_Bulb_{tag}", radius=0.016, depth=0.020,
                                  segments=18, axis="Y", location=p_ts,
                                  rotation=(0.0, 0.0, -side * 0.34), mat_name="amber_bulb",
                                  col=col, parent=parent))

    return objs


def _build_taillights_e39_touring_outer(col, parent):
    """
    ВНЕШНИЕ СЕКЦИИ ШИРОКИХ L-ОБРАЗНЫХ ЗАДНИХ ФОНАРЕЙ BMW E39 TOURING FACELIFT (2000, Hella Celis):
    - Идеально вписаны в заднее крыло между швом 5-й двери и боковым вырезом y=-2.235 (Z=0.594..0.852);
    - Верхняя секция (Z=0.774..0.850): БЕЛЫЙ рифлёный угловой поворотник (как на фото c03!);
    - Нижняя широкая секция (Z=0.596..0.770): РУБИНОВО-КРАСНАЯ секция с 3 горизонтальными светящимися
      трубками-световодами Celis, точно продолжающимися на внутреннюю секцию 5-й двери!
    """
    objs = []
    z_bot, z_top = 0.594, 0.850
    y_side_cut = -2.234

    for side, tag in [(-1, "L"), (1, "R")]:
        def tl_pt(u, v, depth_off=0.0):
            z = z_bot + (z_top - z_bot) * v
            x_in = BS.eval_tailgate_width_x(z) + 0.004
            x_corner = BS.eval_body_side_x(y_side_cut, z, include_wheel_flare=False) - 0.022
            if u <= 0.68:
                t = u / 0.68
                x_mag = x_in + (x_corner - x_in) * t
                y = BS.eval_rear_face_y(x_mag, z)
                n_out = Vector((side * 0.25 * (t ** 1.5), -1.0, 0.0)).normalized()
            else:
                t = (u - 0.68) / 0.32
                y_c = BS.eval_rear_face_y(x_corner, z)
                y = y_c * (1.0 - t) + y_side_cut * t
                x_side = BS.eval_body_side_x(y, z, include_wheel_flare=False)
                x_mag = x_corner * (1.0 - t) + x_side * t
                n_out = Vector((side * (0.25 + 0.75 * t), -(1.0 - 0.75 * t), 0.0)).normalized()
            return Vector((side * x_mag, y, z)) + n_out * depth_off

        # 1. Глубокий замкнутый корпус фонаря + периметральный уплотнитель
        nu_h, nv_h = 14, 12
        g_hsg = [[tl_pt(iu / (nu_h - 1), iv / (nv_h - 1), depth_off=-0.052) for iu in range(nu_h)] for iv in range(nv_h)]
        if side > 0:
            g_hsg = [list(reversed(r)) for r in g_hsg]
        objs.append(create_mesh_object(f"Taillight_Outer_HousingBack_{tag}", build_grid_bmesh(g_hsg),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        tl_perim = []
        for k in range(10):
            tl_perim.append((k / 9.0, 0.0))
        for k in range(1, 9):
            tl_perim.append((1.0, k / 8.0))
        for k in range(1, 10):
            tl_perim.append((1.0 - k / 9.0, 1.0))
        for k in range(1, 8):
            tl_perim.append((0.0, 1.0 - k / 8.0))
        g_tl_walls = [
            [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim],
            [tl_pt(u, v, depth_off=-0.052) for (u, v) in tl_perim],
        ]
        objs.append(create_mesh_object(f"Taillight_Outer_HousingWalls_{tag}",
                                       build_grid_bmesh(g_tl_walls, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        seal_p = [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim]
        objs.append(make_tube_along_points(f"Taillight_Outer_Seal_{tag}", seal_p, radius=0.0040, segments=6,
                                           samples=len(seal_p), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # 2. Две чёткие секции E39 Touring Facelift 2000:
        #    - Верхняя (v=0.70..0.992): БЕЛЫЙ прозрачный поворотник (фото c03!)
        #    - Нижняя  (v=0.008..0.69): РУБИНОВО-КРАСНАЯ со световодами Celis!
        for s_tag, v0, v1, lens_mat, refl_mat in [
            ("TopWhiteTurn", 0.705, 0.992, "taillight_clear", "mirror_chrome"),
            ("BotRedCelis",  0.008, 0.695, "taillight_red",   "taillight_reflector_red"),
        ]:
            g_l = [[tl_pt(iu / 13.0, v0 + (v1 - v0) * iv / 5.0, depth_off=0.002) for iu in range(14)] for iv in range(6)]
            g_r = [[tl_pt(0.04 + 0.90 * iu / 11.0, v0 + 0.02 + (v1 - v0 - 0.04) * iv / 4.0, depth_off=-0.024)
                    for iu in range(12)] for iv in range(5)]
            if side < 0:
                g_l = [list(reversed(r)) for r in g_l]
                g_r = [list(reversed(r)) for r in g_r]
            objs.append(create_mesh_object(f"Taillight_Outer_{s_tag}_Lens_{tag}",
                                           build_grid_bmesh(g_l, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                           mat_name=lens_mat, col=col, parent=parent, smooth=True))
            ro = create_mesh_object(f"Taillight_Outer_{s_tag}_Reflector_{tag}",
                                    build_grid_bmesh(g_r, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=refl_mat, col=col, parent=parent, smooth=True)
            assign_planar_uv(ro.data, axis="Y")
            objs.append(ro)

        # Горизонтальная тёмная перегородка между белым поворотником и красной секцией
        g_dv = [
            [tl_pt(iu / 12.0, 0.700, depth_off=-0.046) for iu in range(13)],
            [tl_pt(iu / 12.0, 0.700, depth_off=-0.001) for iu in range(13)],
        ]
        if side > 0:
            g_dv = [list(reversed(r)) for r in g_dv]
        objs.append(create_mesh_object(f"Taillight_Outer_Divider_{tag}", build_grid_bmesh(g_dv),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        # 3 ГОРИЗОНТАЛЬНЫХ СВЕТЯЩИХСЯ СВЕТОВОДА CELIS (идут по дуге на боковину крыла, совпадают по Z с 5-й дверью!)
        for ic, z_cel in enumerate([0.646, 0.690, 0.734]):
            vc = (z_cel - z_bot) / (z_top - z_bot)
            c_pts = [tl_pt(0.02 + 0.94 * k / 11.0, vc, depth_off=-0.006) for k in range(12)]
            objs.append(make_tube_along_points(f"Taillight_Outer_CelisBar_{ic+1}_{tag}", c_pts,
                                               radius=0.0042, segments=8, samples=12,
                                               mat_name="celis_led_red", col=col, parent=parent))

        # Лампы поворотника и стоп-сигнала за рассеивателями
        for ub, vb, rb, btag, bmat in [
            (0.55, 0.85, 0.022, "TurnAmber", "amber_bulb"),
            (0.45, 0.36, 0.032, "StopRed",   "taillight_reflector_red"),
        ]:
            pb = tl_pt(ub, vb, depth_off=-0.028)
            objs.append(make_hollow_cylinder(f"TL_Outer_{btag}_Cup_{tag}", r_outer=rb, r_inner=rb * 0.72,
                                             depth=0.020, segments=20, axis="Y", location=pb,
                                             mat_name="mirror_chrome", col=col, parent=parent))
            objs.append(make_cylinder(f"TL_Outer_{btag}_Bulb_{tag}", radius=rb * 0.45, depth=0.016,
                                      segments=14, axis="Y", location=pb + Vector((0.0, -0.005, 0.0)),
                                      mat_name=bmat, col=col, parent=parent))
    return objs


def _build_cowl_wipers_windshield_seal(col, parent):
    """Открытый проём лобового стекла с уплотнителем (БЕЗ стекла!), жабо и передние дворники BMW E39."""
    objs = []
    ws_pts = []
    for k in range(11):
        x = -0.77 + 1.54 * k / 10.0
        y = 0.948 + 0.024 * (1.0 - (x / 0.77) ** 2)
        z = BS.eval_hood_z(x, y) - 0.006
        ws_pts.append(Vector((x, y, z)))
    for k in range(1, 9):
        t = k / 8.0
        y = 0.948 * (1.0 - t) + 0.222 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((xr - 0.036, y, zr - 0.010)))
    for k in range(1, 11):
        x = 0.595 - 1.190 * k / 10.0
        ws_pts.append(Vector((x, 0.222, BS.eval_roof_z(x, 0.222) - 0.008)))
    for k in range(1, 8):
        t = k / 8.0
        y = 0.222 * (1.0 - t) + 0.948 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((-(xr - 0.036), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_pts, radius=0.007, segments=8,
                                       samples=len(ws_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    g_cowl = []
    for y_c, dz_c in [(0.922, -0.014), (0.968, -0.012), (1.018, -0.020)]:
        row = [Vector((-0.75 + 1.50 * ix / 15.0, y_c, BS.eval_hood_z(-0.75 + 1.50 * ix / 15.0, y_c) + dz_c))
               for ix in range(16)]
        g_cowl.append(row)
    objs.append(create_mesh_object("Cowl_Plenum_Grille", build_grid_bmesh(g_cowl, flange_depth=0.016, flange_dir=(0, 0, -1)),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    for w_tag, x_sp, x_end, y_end in [("L", -0.06, -0.65, 0.935), ("R", 0.58, 0.05, 0.950)]:
        z_sp = BS.eval_hood_z(x_sp, 0.962) - 0.004
        objs.append(make_cylinder(f"Wiper_Spindle_{w_tag}", radius=0.010, depth=0.026, segments=12,
                                  axis="Z", location=(x_sp, 0.962, z_sp),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        z_end = BS.eval_hood_z(x_end, y_end) + 0.004
        objs.append(make_tube_along_points(
            f"Wiper_Arm_{w_tag}",
            [(x_sp, 0.962, z_sp + 0.012), (0.5 * (x_sp + x_end), 0.952, 0.5 * (z_sp + z_end) + 0.016),
             (x_end, y_end, z_end + 0.008)],
            radius=0.006, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=parent
        ))
        x_b0 = x_end + (0.26 if w_tag == "L" else 0.24)
        x_b1 = x_end - (0.12 if w_tag == "L" else 0.14)
        objs.append(make_tube_along_points(
            f"Wiper_Blade_{w_tag}",
            [(x_b0, y_end + 0.006, BS.eval_hood_z(x_b0, y_end) + 0.006),
             (x_b1, y_end - 0.004, BS.eval_hood_z(x_b1, y_end) + 0.004)],
            radius=0.0065, segments=6, samples=8, mat_name="rubber_black", col=col, parent=parent
        ))
    return objs


def _build_roof_driving_school_sign_and_antenna(col, parent):
    """
    Бело-синий двухсторонний световой короб 'Driving School' на крыше BMW E39 Touring
    строго между люком (Y=-0.36) и задней антенной (Y=-1.82), на всю ширину между рейлингами!
    """
    objs = []
    y_c = -0.660
    hw = 0.518  # при рейлингах на X = ±0.554 — чистый зазор между рейлингами!
    z_roof_mid = BS.eval_roof_z(0.0, y_c)
    z_base = z_roof_mid + 0.012
    h_box = 0.145
    z_top = z_base + h_box

    for x_f, ftag in [(-0.42, "L"), (0.0, "C"), (0.42, "R")]:
        z_rf = BS.eval_roof_z(x_f, y_c)
        h_leg = max(0.016, (z_base + 0.006) - (z_rf - 0.004))
        objs.append(make_box(f"RoofSign_RubberPad_{ftag}", size=(0.112, 0.165, 0.012),
                             location=(x_f, y_c, z_rf + 0.002), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"RoofSign_FootBracket_{ftag}", size=(0.072, 0.118, h_leg),
                             location=(x_f, y_c, z_rf + h_leg * 0.5), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    objs.append(make_box("RoofSign_BasePlinth", size=(hw * 2.0 + 0.012, 0.146, 0.022),
                         location=(0.0, y_c, z_base + 0.004), bevel=0.005,
                         mat_name="roof_sign_frame_blue", col=col, parent=parent))

    prof_yz = [
        (y_c + 0.068, z_base + 0.012), (y_c + 0.056, z_top - 0.016),
        (y_c + 0.036, z_top),          (y_c - 0.036, z_top),
        (y_c - 0.056, z_top - 0.016),  (y_c - 0.068, z_base + 0.012),
    ]
    g_body = []
    for ix, x_val in enumerate([-hw - 0.004, -hw + 0.012, 0.0, hw - 0.012, hw + 0.004]):
        sc = 0.88 if ix in (0, 4) else 1.0
        zc_m = 0.5 * (z_base + z_top)
        g_body.append([Vector((x_val, y_c + (py - y_c) * sc, zc_m + (pz - zc_m) * sc)) for (py, pz) in prof_yz])
    objs.append(create_mesh_object("RoofSign_FrameHousing", build_grid_bmesh(g_body, closed_v=True),
                                   mat_name="roof_sign_frame_blue", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"RoofSign_EndCap_{tag}", size=(0.016, 0.122, h_box - 0.018),
                             location=(side * hw, y_c, z_base + h_box * 0.5 + 0.004), bevel=0.006,
                             mat_name="roof_sign_frame_blue", col=col, parent=parent))

    hw_p = hw - 0.016
    z_p0, z_p1 = z_base + 0.018, z_top - 0.016
    g_pf = [
        [Vector(( hw_p, y_c + 0.069, z_p0)), Vector((-hw_p, y_c + 0.069, z_p0))],
        [Vector(( hw_p, y_c + 0.058, z_p1)), Vector((-hw_p, y_c + 0.058, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Front", g_pf, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    g_pr = [
        [Vector((-hw_p, y_c - 0.069, z_p0)), Vector(( hw_p, y_c - 0.069, z_p0))],
        [Vector((-hw_p, y_c - 0.058, z_p1)), Vector(( hw_p, y_c - 0.058, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Rear", g_pr, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    # Задняя компактная антенна BMW E39 Touring (как на фото c01!)
    y_ant = -1.820
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.036, 0.064, 0.022),
                         location=(0.0, y_ant, z_ant + 0.008), bevel=0.007,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Roof_Antenna_Mast",
        [(0.0, y_ant - 0.006, z_ant + 0.016), (0.0, y_ant - 0.055, z_ant + 0.145)],
        radius=0.0040, segments=8, samples=8, mat_name="rubber_black", col=col, parent=parent
    ))
    return objs


def build_exterior_details(root_parent):
    """Собирает ноздри BMW Facelift, передний номер, фары Angel Eyes, задние фонари Celis, жабо и короб Driving School."""
    col = get_or_create_collection("03_Exterior_Details_Optics")
    _build_bmw_kidney_grille_and_plate(col, root_parent)
    _build_headlights_e39_angel_eyes(col, root_parent)
    _build_taillights_e39_touring_outer(col, root_parent)
    _build_cowl_wipers_windshield_seal(col, root_parent)
    _build_roof_driving_school_sign_and_antenna(col, root_parent)
