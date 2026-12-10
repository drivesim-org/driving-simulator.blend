# -*- coding: utf-8 -*-
"""
Построение планера фюзеляжа, 2-секционного капота двигателя (верхняя створка на open_hood),
полностью открытой БЕЗ СТЁКОЛ 2-местной кабины с чёрными резиновыми уплотнителями,
обеих открывающихся дверей пилотов (open_door_FL/FR) с картами и карманами для карт,
открываемой боковой багажной дверцы (open_trunk) с силовым набором багажника,
и фирменной ливреи DriveSim Air (Polarweiß + кобальтово-синяя и красная полосы + D-EDSM).
"""

import math
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection,
    make_empty,
    make_loft_rings,
    make_box,
    make_beam,
    make_rod,
    make_cylinder,
    make_hollow_cylinder,
    make_tube_along_points,
    make_extruded_polygon_2d,
    make_uv_plate,
    create_mesh_object,
    assign_box_uv,
)


def _superellipse_ring(y, hw, zb, zt, n_seg=28, power=2.6):
    """Генерирует скруглённое авиационное сечение фюзеляжа в плоскости Y."""
    zc = 0.5 * (zb + zt)
    hz = 0.5 * (zt - zb)
    ring = []
    for k in range(n_seg):
        a = 2.0 * math.pi * k / n_seg
        ca, sa = math.cos(a), math.sin(a)
        # Более широкие «плечи» и чуть площе днище (классический высокоплан)
        px = hw * math.copysign(abs(ca) ** (2.0 / power), ca)
        pz = hz * math.copysign(abs(sa) ** (2.0 / (power + (0.6 if sa < 0 else -0.2))), sa)
        ring.append((px, y, zc + pz))
    return ring


def _polyline_rounded_loop(corners, corner_r=0.025, segs_edge=4):
    """Создаёт плотный замкнутый контур вдоль прямых отрезков с аккуратно скруглёнными углами (без провисаний сплайна!)."""
    pts = []
    n = len(corners)
    for i in range(n):
        p_prev = Vector(corners[(i - 1) % n])
        p_cur  = Vector(corners[i])
        p_next = Vector(corners[(i + 1) % n])
        v1 = p_prev - p_cur
        v2 = p_next - p_cur
        r1 = min(corner_r, v1.length * 0.3)
        r2 = min(corner_r, v2.length * 0.3)
        a = p_cur + v1.normalized() * r1
        b = p_cur + v2.normalized() * r2
        pts.append(a)
        pts.append(p_cur * 0.5 + 0.25 * (a + b))
        pts.append(b)
        # Промежуточные точки вдоль прямого ребра к следующему углу
        p_nn = Vector(corners[(i + 2) % n])
        v3 = p_cur - p_next
        r3 = min(corner_r, v3.length * 0.3)
        c = p_next + v3.normalized() * r3
        for s in range(1, segs_edge):
            pts.append(b.lerp(c, s / segs_edge))
    return pts


def _make_straight_seal(name, corners, radius=0.012, segments=8, col=None, parent=None):
    """Строит идеально ровный чёрный резиновый уплотнитель по многоугольному проёму окна/двери."""
    pts = _polyline_rounded_loop(corners, corner_r=0.022, segs_edge=3)
    bm = bmesh.new()
    rings = []
    n_pts = len(pts)
    prev_n = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        tang = (pts[(i + 1) % n_pts] - pts[(i - 1) % n_pts]).normalized()
        if tang.length < 1e-6:
            tang = Vector((0, 1, 0))
        if abs(tang.dot(prev_n)) > 0.92:
            prev_n = Vector((1, 0, 0))
        bn = tang.cross(prev_n).normalized()
        nm = bn.cross(tang).normalized()
        prev_n = nm
        ring = [bm.verts.new(p + (nm * math.cos(2.0 * math.pi * k / segments)
                                  + bn * math.sin(2.0 * math.pi * k / segments)) * radius)
                for k in range(segments)]
        rings.append(ring)
    for i in range(n_pts):
        r1, r2 = rings[i], rings[(i + 1) % n_pts]
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((r1[k], r1[k2], r2[k2], r2[k]))
    return create_mesh_object(name, bm, mat_name="rubber_seal_black", col=col, parent=parent,
                              smooth=True, edge_split_deg=45.0)


def _build_tailcone_and_baggage_structure(root, col_fuse, col_livery):
    """Строит коническую хвостовую балку, проём заднего окна Omni-Vision и силовой набор багажника."""
    # 1. Замкнутая часть хвостовой балки от Y = -0.440 (конец заднего окна) до Y = -3.440
    ys_tail = [
        -0.440, -0.680, -1.000, -1.380, -1.780, -2.180, -2.580, -2.960, -3.260, S.Y_TAILCONE_END
    ]
    rings_tail = []
    for y in ys_tail:
        hw, zb, zt = S.fuselage_profile_at_y(y)
        rings_tail.append(_superellipse_ring(y, hw, zb, zt, n_seg=28, power=2.4))
    make_loft_rings("Fuselage_Tailcone", rings_tail, closed_u=True, cap_start=True, cap_end=True,
                    mat_name="paint_polar_white", col=col_fuse, parent=root, edge_split_deg=45.0)

    # Внутренний шпангоут на границе багажника и хвоста (строго внутри обшивки, не торчит наружу!)
    hw_b, zb_b, zt_b = S.fuselage_profile_at_y(-0.440)
    make_box("Bulkhead_RearTail", size=(hw_b * 1.68, 0.028, (zt_b - zb_b) * 0.82),
             location=(0.0, -0.435, 0.5 * (zb_b + zt_b)),
             mat_name="primer_zinc_green", col=col_fuse, parent=root)

    # 2. Секция под задним панорамным окном (Y = +0.205 .. -0.445):
    #    СПЛОШНАЯ гладкая нижняя лодка и борта до подоконной линии (без щелей и дыр снизу!),
    #    верх остаётся ОТКРЫТЫМ БЕЗ СТЕКЛА!
    ys_rw = [S.Y_CABIN_REAR + 0.010, 0.040, -0.140, -0.300, -0.448]
    u_rings_outer = []
    u_rings_inner = []
    for y in ys_rw:
        hw, zb, _ = S.fuselage_profile_at_y(y)
        tw = max(0.0, min(1.0, (S.Y_CABIN_REAR - y) / (S.Y_CABIN_REAR - S.Y_REARWIN_END)))
        z_sill = S.Z_BELTLINE * (1.0 - tw) + 1.430 * tw
        # Профиль U-лотка из 15 точек: правый верх -> правый борт -> скруглённое днище -> левый борт -> левый верх!
        prof_u = [
            (+hw,        z_sill),
            (+hw,        0.5 * (z_sill + zb + 0.08)),
            (+hw * 0.97, zb + 0.14),
            (+hw * 0.88, zb + 0.055),
            (+hw * 0.68, zb + 0.015),
            (+hw * 0.35, zb + 0.002),
            ( 0.0,       zb - 0.004),
            (-hw * 0.35, zb + 0.002),
            (-hw * 0.68, zb + 0.015),
            (-hw * 0.88, zb + 0.055),
            (-hw * 0.97, zb + 0.14),
            (-hw,        0.5 * (z_sill + zb + 0.08)),
            (-hw,        z_sill),
        ]
        u_rings_outer.append([(px, y, pz) for (px, pz) in prof_u])
        # Внутренняя стенка толще на 32 мм внутрь
        ring_i = []
        for idx_p, (px, pz) in enumerate(prof_u):
            xi = px - math.copysign(0.032, px) if abs(px) > 0.05 else px
            zi = pz + (0.032 if idx_p not in (0, len(prof_u) - 1) else 0.0)
            ring_i.append((xi, y, zi))
        u_rings_inner.append(ring_i)

    bm = bmesh.new()
    vo = [[bm.verts.new(Vector(p)) for p in r] for r in u_rings_outer]
    vi = [[bm.verts.new(Vector(p)) for p in r] for r in u_rings_inner]
    n_y = len(ys_rw)
    n_k = len(u_rings_outer[0])
    for i in range(n_y - 1):
        for k in range(n_k - 1):
            bm.faces.new((vo[i][k], vo[i][k + 1], vo[i + 1][k + 1], vo[i + 1][k]))
            bm.faces.new((vi[i + 1][k], vi[i + 1][k + 1], vi[i][k + 1], vi[i][k]))
        bm.faces.new((vo[i][0], vo[i + 1][0], vi[i + 1][0], vi[i][0]))
        bm.faces.new((vi[i][-1], vi[i + 1][-1], vo[i + 1][-1], vo[i][-1]))
    for k in range(n_k - 1):
        bm.faces.new((vo[0][k], vi[0][k], vi[0][k + 1], vo[0][k + 1]))
        bm.faces.new((vo[-1][k + 1], vi[-1][k + 1], vi[-1][k], vo[-1][k]))
    obj_rw = create_mesh_object("Fuselage_RearWindow_LowerTub", bm, mat_name="paint_polar_white",
                                col=col_fuse, parent=root, smooth=True, edge_split_deg=42.0)
    assign_box_uv(obj_rw.data, scale=0.55)

    # Задние наклонные стойки (D-стойки) по краям заднего панорамного окна
    for side, tag in ((-1, "L"), (1, "R")):
        p_bot = (side * 0.445, -0.435, 1.425)
        p_top = (side * 0.485, +0.205, 1.875)
        make_beam(f"Fuselage_RearWindow_Pillar_{tag}", p_bot, p_top, width=0.044, height=0.040,
                  bevel=0.006, mat_name="paint_polar_white_smooth", col=col_fuse, parent=root)

    # Идеально ровный чёрный резиновый уплотнитель ОТКРЫТОГО заднего панорамного окна (БЕЗ СТЕКЛА!)
    pts_rw_seal = [
        (-0.468, +0.195, 1.862),
        (+0.468, +0.195, 1.862),
        (+0.438, -0.430, 1.430),
        (-0.438, -0.430, 1.430),
    ]
    _make_straight_seal("Seal_RearWindow_OmniVision", pts_rw_seal, radius=0.013,
                        segments=10, col=col_fuse, parent=root)

    # 3. Силовой трубчатый набор и шпангоуты в багажном отсеке (строго ВНУТРИ обшивки, без выхода через днище!)
    make_box("Baggage_FloorDeck", size=(0.74, 0.94, 0.024), location=(0.0, 0.38, S.Z_FLOOR + 0.022),
             bevel=0.004, mat_name="cockpit_carpet_navy", col=col_fuse, parent=root)
    for idx, yb in enumerate((+0.22, -0.06, -0.34)):
        hwb, _, _ = S.fuselage_profile_at_y(yb)
        make_beam(f"Baggage_FrameRib_Bot_{idx}", (-hwb * 0.78, yb, S.Z_FLOOR + 0.025),
                  (hwb * 0.78, yb, S.Z_FLOOR + 0.025), width=0.026, height=0.030,
                  mat_name="aluminum_anodized", col=col_fuse, parent=root)
        for s_dir, s_tag in ((-1, "L"), (1, "R")):
            z_top_rib = 1.26 if yb > 0.15 else 1.34
            make_beam(f"Baggage_FrameRib_{s_tag}_{idx}",
                      (s_dir * hwb * 0.78, yb, S.Z_FLOOR + 0.025),
                      (s_dir * hwb * 0.80, yb, z_top_rib),
                      width=0.022, height=0.028, mat_name="aluminum_anodized", col=col_fuse, parent=root)
    # Трубчатая диагональная ферма багажника (полностью внутри фюзеляжа!)
    truss_pairs = [
        ((+0.43, +0.82, 0.75), (+0.41, +0.22, 1.26)),
        ((+0.43, +0.22, 0.75), (+0.41, +0.82, 1.26)),
        ((+0.39, +0.22, 0.75), (+0.34, -0.38, 1.36)),
        ((+0.39, +0.22, 1.26), (+0.34, -0.38, 0.80)),
        ((-0.39, +0.22, 0.75), (-0.34, -0.38, 1.36)),
        ((-0.39, +0.22, 1.26), (+0.39, +0.22, 0.75)),
        ((+0.39, +0.22, 1.26), (-0.39, +0.22, 0.75)),
        ((-0.34, -0.38, 0.80), (+0.34, -0.38, 1.36)),
        ((+0.34, -0.38, 0.80), (-0.34, -0.38, 1.36)),
        ((-0.34, -0.38, 1.36), (+0.34, -0.38, 1.36)),
    ]
    for i, (p1, p2) in enumerate(truss_pairs):
        make_rod(f"Baggage_TrussTube_{i}", p1, p2, radius=0.010, segments=12,
                 mat_name="primer_zinc_green", col=col_fuse, parent=root)

    # Багажные ремни с пряжкой + авиационный чемодан-сумка и огнетушитель в багажнике!
    for i, yb in enumerate((+0.58, +0.34)):
        make_box(f"Baggage_TieDownStrap_{i}", size=(0.70, 0.038, 0.008),
                 location=(0.04, yb, S.Z_FLOOR + 0.032), mat_name="harness_red", col=col_fuse, parent=root)
        make_box(f"Baggage_StrapBuckle_{i}", size=(0.055, 0.048, 0.016),
                 location=(0.04, yb, S.Z_FLOOR + 0.038), mat_name="chrome", col=col_fuse, parent=root)
    make_cylinder("Baggage_FireExtinguisher", radius=0.046, depth=0.30, axis="Z",
                  location=(+0.32, +0.74, S.Z_FLOOR + 0.19), bevel=0.008,
                  mat_name="extinguisher_red", col=col_fuse, parent=root)
    make_cylinder("Baggage_FireExt_Valve", radius=0.020, depth=0.06, axis="Z",
                  location=(+0.32, +0.74, S.Z_FLOOR + 0.36), mat_name="chrome", col=col_fuse, parent=root)
    make_box("Baggage_FireExt_Bracket", size=(0.11, 0.09, 0.04),
             location=(+0.36, +0.74, S.Z_FLOOR + 0.18), mat_name="cockpit_dash_dark", col=col_fuse, parent=root)
    make_box("Baggage_FlightBag", size=(0.30, 0.42, 0.24),
             location=(+0.18, +0.44, S.Z_FLOOR + 0.145), bevel=0.032,
             mat_name="seat_bolster_navy", col=col_fuse, parent=root)
    make_box("Baggage_FlightBag_Stripe", size=(0.306, 0.426, 0.042),
             location=(+0.18, +0.44, S.Z_FLOOR + 0.17), bevel=0.005,
             mat_name="paint_aviation_red", col=col_fuse, parent=root)

    # 4. Конформные полосы ливреи DriveSim Air на хвостовой балке (синяя + красная)
    for side, tag in ((-1, "L"), (1, "R")):
        pts_blue = []
        pts_red = []
        ys_stripe = [0.21, -0.10, -0.44, -0.90, -1.45, -2.05, -2.65, -3.15, -3.40]
        for y in ys_stripe:
            hw, zb, zt = S.fuselage_profile_at_y(y)
            t = max(0.0, min(1.0, (0.21 - y) / 3.61))
            z_mid = 1.075 + 0.135 * (t ** 1.15)
            h_blue = 0.095 * (1.0 - 0.52 * t)
            h_red  = 0.032 * (1.0 - 0.45 * t)
            x_in  = side * (hw - 0.025)
            x_out = side * (hw + 0.005)
            pts_blue.append((x_in, x_out, y, z_mid - h_blue * 0.5, z_mid + h_blue * 0.5))
            pts_red.append((x_in, x_out, y, z_mid - h_blue * 0.5 - h_red - 0.010, z_mid - h_blue * 0.5 - 0.010))

        for s_name, s_pts, mat_s in (
            (f"Livery_TailStripe_Blue_{tag}", pts_blue, "paint_cobalt_blue"),
            (f"Livery_TailStripe_Red_{tag}",  pts_red,  "paint_aviation_red"),
        ):
            rings_s = []
            for (xi, xo, y, z0, z1) in s_pts:
                rings_s.append([(xi, y, z0), (xo, y, z0), (xo, y, z1), (xi, y, z1)])
            make_loft_rings(s_name, rings_s, closed_u=True, cap_start=True, cap_end=True,
                            mat_name=mat_s, col=col_livery, parent=root, edge_split_deg=35.0, box_uv_scale=0.0)

    # 5. Бортовые регистрационные деколи `D-EDSM` и надпись `DriveSim Air · Flight School`
    # ТОЧНЫЙ знак угла сужения хвоста: для левого борта (-X) при +Y ширина растёт в -X -> rot_z = +yaw_tail = -side * yaw_tail!
    hw_f, _, _ = S.fuselage_profile_at_y(-0.70)
    hw_r, _, _ = S.fuselage_profile_at_y(-2.10)
    yaw_tail = math.atan2(hw_f - hw_r, 1.40)

    for side, tag in ((-1, "L"), (1, "R")):
        # Бортовой номер D-EDSM на хвостовой балке (идеально прилегает по всей длине 1.12 м!)
        y_reg = -1.52
        hw_m, _, _ = S.fuselage_profile_at_y(y_reg)
        make_uv_plate(
            f"Decal_Reg_DEDSM_{tag}", width=1.12, height=0.28, thickness=0.012,
            facing="-X" if side < 0 else "+X",
            location=(side * (hw_m + 0.005), y_reg, 1.245),
            rotation=(0.0, 0.0, -side * yaw_tail),
            mat_name="decal_reg_dedsm", col=col_livery, parent=root,
        )
        # Надпись DriveSim Air · Flight School впереди номера (Y = -0.68)
        y_brand = -0.68
        hw_br, _, _ = S.fuselage_profile_at_y(y_brand)
        make_uv_plate(
            f"Decal_DriveSimAir_Side_{tag}", width=0.84, height=0.17, thickness=0.012,
            facing="-X" if side < 0 else "+X",
            location=(side * (hw_br + 0.006), y_brand, 1.270),
            rotation=(0.0, 0.0, -side * yaw_tail),
            mat_name="decal_drivesim_air", col=col_livery, parent=root,
        )


def _build_cabin_frame_and_open_windows(root, col_fuse, col_livery):
    """
    Строит основную кабину пилотов (Y = +0.200 .. +2.380):
    - силовую нижнюю лодку/пол и короб шасси;
    - противопожарную перегородку (Firewall) на Y = +2.380;
    - наклонные A-стойки, B-стойки, C-стойки, крышу центроплана;
    - ПРАВЫЙ задний борт сплошной, ЛЕВЫЙ задний борт с ОТКРЫТЫМ ПРОЁМОМ БАГАЖНИКА;
    - резиновые уплотнители всех открытых проёмов (СТРОГО БЕЗ СТЁКОЛ!).
    """
    # 1. Нижняя силовая ванна кабины (Y = +0.200 .. +2.380, Z = 0.660 .. 0.760)
    ys_belly = [S.Y_CABIN_REAR, 0.60, 1.08, 1.56, 1.96, 2.20, S.Y_FIREWALL]
    rings_belly = []
    for y in ys_belly:
        hw, zb, _ = S.fuselage_profile_at_y(y)
        # Обтекаемое плоское днище со скруглёнными скулами
        ring = [
            (-hw,        y, S.Z_FLOOR + 0.045),
            (-hw,        y, S.Z_FLOOR - 0.015),
            (-hw * 0.88, y, zb + 0.018),
            (-hw * 0.62, y, zb),
            ( 0.0,       y, zb - 0.008),
            ( hw * 0.62, y, zb),
            ( hw * 0.88, y, zb + 0.018),
            ( hw,        y, S.Z_FLOOR - 0.015),
            ( hw,        y, S.Z_FLOOR + 0.045),
        ]
        rings_belly.append(ring)
    make_loft_rings("Fuselage_Cabin_BellyTub", rings_belly, closed_u=True, cap_start=True, cap_end=True,
                    mat_name="paint_polar_white", col=col_fuse, parent=root, edge_split_deg=38.0)

    # Внутренний ковролин пола кабины
    make_box("Cabin_Floor_Carpet", size=(1.04, 1.46, 0.024),
             location=(0.0, 1.56, S.Z_FLOOR + 0.028), bevel=0.004,
             mat_name="cockpit_carpet_navy", col=col_fuse, parent=root)

    # 2. Противопожарная перегородка (Firewall, Y = +2.380)
    hw_fw, zb_fw, zt_fw = S.fuselage_profile_at_y(S.Y_FIREWALL)
    ring_fw_f = _superellipse_ring(S.Y_FIREWALL + 0.018, hw_fw, zb_fw, zt_fw, n_seg=28, power=2.6)
    ring_fw_r = _superellipse_ring(S.Y_FIREWALL - 0.022, hw_fw, zb_fw, zt_fw, n_seg=28, power=2.6)
    make_loft_rings("Fuselage_Firewall", [ring_fw_f, ring_fw_r], closed_u=True, cap_start=True, cap_end=True,
                    mat_name="aluminum_firewall", col=col_fuse, parent=root, edge_split_deg=35.0)

    # 3. Передняя зона кабины (под лобовым проёмом: боковины и верхняя палуба Cowl Deck, Y = +1.96 .. +2.38)
    for side, tag in ((-1, "L"), (1, "R")):
        ys_fc = [S.Y_DOOR_F - 0.010, 2.16, S.Y_FIREWALL + 0.005]
        rings_s = []
        for y in ys_fc:
            hw, zb, zt = S.fuselage_profile_at_y(y)
            z_top_side = 1.320 + 0.145 * ((y - S.Y_DOOR_F) / (S.Y_FIREWALL - S.Y_DOOR_F))
            rings_s.append([
                (side * (hw - 0.048), y, S.Z_FLOOR),
                (side * hw,           y, S.Z_FLOOR + 0.020),
                (side * hw,           y, z_top_side),
                (side * (hw - 0.048), y, z_top_side - 0.010),
            ])
        make_loft_rings(f"Fuselage_FrontCabinSide_{tag}", rings_s, closed_u=True, cap_start=True, cap_end=True,
                        mat_name="paint_polar_white", col=col_fuse, parent=root, edge_split_deg=35.0)

        # Полосы ливреи на передней боковине (связывают капот и двери!)
        make_box(f"Livery_FrontSide_Blue_{tag}", size=(0.028, 0.43, 0.095),
                 location=(side * 0.556, 2.17, 1.075), rotation=(0.0, 0.0, side * -0.055),
                 mat_name="paint_cobalt_blue", col=col_livery, parent=root)
        make_box(f"Livery_FrontSide_Red_{tag}", size=(0.028, 0.43, 0.032),
                 location=(side * 0.556, 2.17, 1.002), rotation=(0.0, 0.0, side * -0.055),
                 mat_name="paint_aviation_red", col=col_livery, parent=root)

    # Верхняя палуба между противопожарной перегородкой и основанием лобового проёма
    ys_deck = [S.Y_WINDSHIELD_B - 0.06, 2.29, S.Y_FIREWALL + 0.008]
    rings_deck = []
    for y in ys_deck:
        hw, _, zt = S.fuselage_profile_at_y(y)
        z_top = 1.465 + (1.540 - 1.465) * max(0.0, (y - S.Y_WINDSHIELD_B) / (S.Y_FIREWALL - S.Y_WINDSHIELD_B))
        rings_deck.append([
            (-hw * 0.96, y, z_top - 0.090),
            (-hw * 0.99, y, z_top - 0.045),
            (-hw * 0.72, y, z_top - 0.006),
            ( 0.0,       y, z_top + 0.008),
            ( hw * 0.72, y, z_top - 0.006),
            ( hw * 0.99, y, z_top - 0.045),
            ( hw * 0.96, y, z_top - 0.090),
        ])
    make_loft_rings("Fuselage_CowlDeck_Top", rings_deck, closed_u=True, cap_start=True, cap_end=True,
                    mat_name="paint_polar_white", col=col_fuse, parent=root, edge_split_deg=38.0)

    # 4. Задняя часть боковин кабины (Y = +0.200 .. +1.030):
    # Правый борт (+X): сплошной до подоконника Z = 1.290
    ys_rc = [S.Y_CABIN_REAR - 0.008, 0.60, S.Y_DOOR_R + 0.008]
    rings_rc_r = []
    for y in ys_rc:
        hw, _, _ = S.fuselage_profile_at_y(y)
        rings_rc_r.append([
            (hw - 0.046, y, S.Z_FLOOR),
            (hw,         y, S.Z_FLOOR + 0.015),
            (hw,         y, S.Z_BELTLINE),
            (hw - 0.046, y, S.Z_BELTLINE),
        ])
    make_loft_rings("Fuselage_RearCabinSide_R", rings_rc_r, closed_u=True, cap_start=True, cap_end=True,
                    mat_name="paint_polar_white", col=col_fuse, parent=root, edge_split_deg=35.0)
    # Полосы ливреи на правом заднем борту
    make_box("Livery_RearCabin_Blue_R", size=(0.028, 0.84, 0.095),
             location=(+0.545, 0.615, 1.075), rotation=(0.0, 0.0, -0.065),
             mat_name="paint_cobalt_blue", col=col_livery, parent=root)
    make_box("Livery_RearCabin_Red_R", size=(0.028, 0.84, 0.032),
             location=(+0.545, 0.615, 1.002), rotation=(0.0, 0.0, -0.065),
             mat_name="paint_aviation_red", col=col_livery, parent=root)

    # Левый борт (-X): проём под багажную дверцу Y = +0.260 .. +0.860, Z = 0.800 .. 1.265!
    # Передняя перемычка между дверью пилота и багажной дверцей (Y = +0.860 .. +1.030)
    make_box("Fuselage_BaggageFrame_Front_L", size=(0.052, 0.178, 0.59),
             location=(-0.544, 0.945, 1.005), mat_name="paint_polar_white", col=col_fuse, parent=root)
    # Задняя перемычка багажного проёма (Y = +0.195 .. +0.268)
    make_box("Fuselage_BaggageFrame_Rear_L", size=(0.052, 0.080, 0.59),
             location=(-0.502, 0.232, 1.005), mat_name="paint_polar_white", col=col_fuse, parent=root)
    # Нижний порог багажного проёма (Z = 0.720 .. 0.805)
    make_box("Fuselage_BaggageFrame_Bot_L", size=(0.056, 0.640, 0.090),
             location=(-0.526, 0.560, 0.760), rotation=(0.0, 0.0, 0.075),
             mat_name="paint_polar_white", col=col_fuse, parent=root)
    # Верхняя балка над багажной дверцей (Z = 1.260 .. 1.298)
    make_box("Fuselage_BaggageFrame_Top_L", size=(0.056, 0.640, 0.044),
             location=(-0.526, 0.560, 1.278), rotation=(0.0, 0.0, 0.075),
             mat_name="paint_polar_white", col=col_fuse, parent=root)
    # Полосы ливреи на перемычке между левой дверью и багажником
    make_box("Livery_BaggageGap_Blue_L", size=(0.026, 0.172, 0.095),
             location=(-0.564, 0.945, 1.075), mat_name="paint_cobalt_blue", col=col_livery, parent=root)
    make_box("Livery_BaggageGap_Red_L", size=(0.026, 0.172, 0.032),
             location=(-0.564, 0.945, 1.002), mat_name="paint_aviation_red", col=col_livery, parent=root)
    # Чёрный резиновый уплотнитель по периметру проёма багажника (идеально ровный!)
    hw_bf, _, _ = S.fuselage_profile_at_y(S.Y_BAGGAGE_F)
    hw_br, _, _ = S.fuselage_profile_at_y(S.Y_BAGGAGE_R)
    pts_bag_seal = [
        (-hw_bf + 0.014, S.Y_BAGGAGE_F, 0.805),
        (-hw_bf + 0.014, S.Y_BAGGAGE_F, 1.260),
        (-hw_br + 0.014, S.Y_BAGGAGE_R, 1.260),
        (-hw_br + 0.014, S.Y_BAGGAGE_R, 0.805),
    ]
    _make_straight_seal("Seal_BaggageOpening_L", pts_bag_seal, radius=0.009,
                        segments=8, col=col_fuse, parent=root)

    # 5. Крыша кабины / переход в центроплан крыла + 6 силовых стоек (A, B, C)
    make_box("Fuselage_CabinRoof_CenterFrame", size=(1.04, 1.58, 0.068),
             location=(0.0, 0.980, S.Z_CABIN_ROOF + 0.015), bevel=0.014,
             mat_name="paint_polar_white", col=col_fuse, parent=root)
    # Внутренние продольные лонжероны крыши (к ним крепятся стойки и двери)
    for side, tag in ((-1, "L"), (1, "R")):
        # Передняя наклонная A-стойка лобового проёма
        make_beam(f"Cabin_Pillar_A_{tag}",
                  (side * 0.542, 2.210, 1.400),
                  (side * 0.505, S.Y_WINDSHIELD_T, S.Z_CABIN_ROOF + 0.010),
                  width=0.044, height=0.046, bevel=0.008,
                  mat_name="paint_polar_white_smooth", col=col_fuse, parent=root)
        # Передняя вертикальная стойка дверного проёма (петлевая стойка)
        make_beam(f"Cabin_Pillar_DoorFront_{tag}",
                  (side * 0.550, S.Y_DOOR_F + 0.015, S.Z_FLOOR + 0.010),
                  (side * 0.525, S.Y_DOOR_F + 0.015, 1.620),
                  width=0.040, height=0.044, bevel=0.006,
                  mat_name="paint_polar_white_smooth", col=col_fuse, parent=root)
        # Средняя силовая B-стойка (за дверями, несёт задний лонжерон)
        make_beam(f"Cabin_Pillar_B_{tag}",
                  (side * 0.548, S.Y_DOOR_R - 0.012, S.Z_BELTLINE - 0.020),
                  (side * 0.505, S.Y_DOOR_R - 0.012, S.Z_CABIN_ROOF + 0.012),
                  width=0.046, height=0.048, bevel=0.008,
                  mat_name="paint_polar_white_smooth", col=col_fuse, parent=root)
        # Задняя C-стойка
        make_beam(f"Cabin_Pillar_C_{tag}",
                  (side * 0.500, S.Y_CABIN_REAR + 0.018, S.Z_BELTLINE - 0.020),
                  (side * 0.490, S.Y_CABIN_REAR + 0.018, S.Z_CABIN_ROOF + 0.012),
                  width=0.044, height=0.046, bevel=0.008,
                  mat_name="paint_polar_white_smooth", col=col_fuse, parent=root)

        # Чёрные резиновые уплотнители открытых проёмов (идеально ровные, БЕЗ СТЕКЛА!)
        pts_side_win = [
            (side * 0.532, S.Y_DOOR_R - 0.036, S.Z_BELTLINE + 0.006),
            (side * 0.505, S.Y_DOOR_R - 0.036, S.Z_CABIN_ROOF - 0.022),
            (side * 0.490, S.Y_CABIN_REAR + 0.042, S.Z_CABIN_ROOF - 0.022),
            (side * 0.500, S.Y_CABIN_REAR + 0.042, S.Z_BELTLINE + 0.006),
        ]
        _make_straight_seal(f"Seal_RearSideWindow_{tag}", pts_side_win, radius=0.011,
                            segments=8, col=col_fuse, parent=root)

        # Чёрный резиновый уплотнитель по периметру дверного проёма
        pts_door_open = [
            (side * 0.545, S.Y_DOOR_F - 0.005, S.Z_FLOOR + 0.042),
            (side * 0.545, S.Y_DOOR_R + 0.012, S.Z_FLOOR + 0.042),
            (side * 0.505, S.Y_DOOR_R + 0.012, S.Z_CABIN_ROOF - 0.020),
            (side * 0.505, S.Y_WINDSHIELD_T + 0.010, S.Z_CABIN_ROOF - 0.020),
            (side * 0.530, S.Y_DOOR_F - 0.005, 1.620),
        ]
        _make_straight_seal(f"Seal_DoorOpening_{tag}", pts_door_open, radius=0.009,
                            segments=8, col=col_fuse, parent=root)

    # Чёрный резиновый уплотнитель ОТКРЫТОГО лобового проёма (БЕЗ СТЕКЛА!)
    pts_ws_seal = [
        (-0.525, 2.200, 1.425),
        (+0.525, 2.200, 1.425),
        (+0.495, S.Y_WINDSHIELD_T + 0.005, S.Z_CABIN_ROOF - 0.012),
        (-0.495, S.Y_WINDSHIELD_T + 0.005, S.Z_CABIN_ROOF - 0.012),
    ]
    _make_straight_seal("Seal_Windshield_Open", pts_ws_seal, radius=0.013,
                        segments=10, col=col_fuse, parent=root)


def _build_doors_and_baggage_hatch(root, col_doors):
    """
    Создаёт:
    1) Две открывающиеся двери кабины пилотов (`Door_FL_Pivot`, `Door_FR_Pivot`, БЕЗ СТЁКОЛ!)
       с наружной ливреей, петлями, ручками, внутренней картой, карманом для VFR-карт и поручнем;
    2) Открывающуюся боковую багажную дверцу слева (`Trunk_BaggageDoor_Pivot`) с петлями и ливреей.
    """
    pivots = {}

    for side, tag, key in ((-1, "FL", "Door_FL"), (1, "FR", "Door_FR")):
        # Пивот петель спереди двери
        piv_loc = (side * 0.562, S.Y_DOOR_F, 1.020)
        piv = make_empty(f"Pivot_{key}", location=piv_loc, col=col_doors, parent=root, size=0.14)
        pivots[key] = piv

        # 2 наружные авиационные петли (на кузове + на двери для физического контакта!)
        for hz in (-0.18, +0.20):
            make_cylinder(f"DoorHinge_{tag}_{hz:+.2f}", radius=0.012, depth=0.068, axis="Z",
                          location=(0.0, 0.0, hz), mat_name="chrome", col=col_doors, parent=piv)
            make_box(f"DoorHingeTab_Body_{tag}_{hz:+.2f}", size=(0.042, 0.036, 0.038),
                     location=(side * 0.548, S.Y_DOOR_F + 0.016, 1.020 + hz),
                     mat_name="paint_polar_white_smooth", col=col_doors, parent=root)
            make_box(f"DoorHingeTab_Leaf_{tag}_{hz:+.2f}", size=(0.036, 0.042, 0.038),
                     location=(-side * 0.012, -0.022, hz),
                     mat_name="paint_polar_white_smooth", col=col_doors, parent=piv)

        # Нижняя панель двери (в локальных координатах piv: Y от 0 до -0.925, Z от -0.265 до +0.270)
        door_len = S.Y_DOOR_F - S.Y_DOOR_R - 0.012  # ~0.928 м
        door_h_low = S.Z_BELTLINE - (S.Z_FLOOR + 0.035)  # ~0.535 м
        z_low_mid = 0.5 * (S.Z_FLOOR + 0.035 + S.Z_BELTLINE) - 1.020  # ~0.0025

        # Наружная белая металлическая створка двери
        make_box(f"Door_OuterSkin_{tag}", size=(0.032, door_len, door_h_low),
                 location=(-side * 0.008, -door_len * 0.5, z_low_mid), bevel=0.007,
                 mat_name="paint_polar_white", col=col_doors, parent=piv, box_uv_scale=0.6)

        # Полосы ливреи DriveSim Air прямо на двери (синяя + красная)
        make_box(f"Door_Livery_Blue_{tag}", size=(0.012, door_len - 0.004, 0.095),
                 location=(side * 0.006, -door_len * 0.5, 1.075 - 1.020),
                 mat_name="paint_cobalt_blue", col=col_doors, parent=piv)
        make_box(f"Door_Livery_Red_{tag}", size=(0.012, door_len - 0.004, 0.032),
                 location=(side * 0.006, -door_len * 0.5, 1.002 - 1.020),
                 mat_name="paint_aviation_red", col=col_doors, parent=piv)

        # Наружная хромированная ручка и замочная скважина
        make_box(f"Door_ExtHandle_{tag}", size=(0.026, 0.115, 0.024),
                 location=(side * 0.018, -door_len + 0.14, 0.195), bevel=0.005,
                 mat_name="chrome", col=col_doors, parent=piv)
        make_cylinder(f"Door_KeyLock_{tag}", radius=0.012, depth=0.018, axis="X",
                      location=(side * 0.012, -door_len + 0.07, 0.195),
                      mat_name="chrome", col=col_doors, parent=piv)

        # ВНУТРЕННЯЯ КАРТА ДВЕРИ (для 11_door_card.jpg!):
        # Обивка, подлокотник, карман для карт с VFR-картой, внутренняя ручка, поручень и чеклист!
        make_box(f"Door_InnerCard_{tag}", size=(0.024, door_len - 0.045, door_h_low - 0.045),
                 location=(-side * 0.026, -door_len * 0.5, z_low_mid), bevel=0.006,
                 mat_name="cockpit_door_trim", col=col_doors, parent=piv)
        # Подлокотник с сине-кожаной накладкой
        make_box(f"Door_Armrest_{tag}", size=(0.058, 0.36, 0.042),
                 location=(-side * 0.052, -0.52, 0.075), bevel=0.010,
                 mat_name="seat_bolster_navy", col=col_doors, parent=piv)
        # Внутренняя ручка открывания (хром + рычажок)
        make_box(f"Door_InnerLatchBase_{tag}", size=(0.024, 0.088, 0.048),
                 location=(-side * 0.038, -door_len + 0.16, 0.165), bevel=0.004,
                 mat_name="cockpit_dash_dark", col=col_doors, parent=piv)
        make_box(f"Door_InnerLatchLever_{tag}", size=(0.022, 0.092, 0.018),
                 location=(-side * 0.054, -door_len + 0.19, 0.165), bevel=0.004,
                 mat_name="chrome", col=col_doors, parent=piv)
        # Поручень закрывания двери (хромированная скоба)
        pts_grab = [
            (-side * 0.032, -0.18, 0.110),
            (-side * 0.072, -0.20, 0.110),
            (-side * 0.072, -0.36, 0.110),
            (-side * 0.032, -0.38, 0.110),
        ]
        make_tube_along_points(f"Door_GrabHandle_{tag}", pts_grab, radius=0.011,
                               segments=10, samples=16, mat_name="chrome", col=col_doors, parent=piv)
        # Кожаный карман для авиационных карт (Map/Chart Pocket) + торчащая VFR-карта!
        make_box(f"Door_MapPocket_{tag}", size=(0.044, 0.34, 0.165),
                 location=(-side * 0.046, -0.44, -0.115), bevel=0.008,
                 mat_name="seat_bolster_navy", col=col_doors, parent=piv)
        make_box(f"Door_MapPocket_TopTrim_{tag}", size=(0.048, 0.345, 0.018),
                 location=(-side * 0.046, -0.44, -0.030), bevel=0.003,
                 mat_name="paint_aviation_red", col=col_doors, parent=piv)
        # Сложенная бумажная VFR-карта внутри кармана
        make_box(f"Door_VFRChart_{tag}", size=(0.014, 0.21, 0.16),
                 location=(-side * 0.046, -0.42, -0.025), rotation=(0.0, 0.0, 0.04 * side),
                 mat_name="aviation_map_paper", col=col_doors, parent=piv)
        # Табличка V-Speeds / D-EDSM на передней части карты двери
        make_uv_plate(f"Door_ChecklistPlacard_{tag}", width=0.14, height=0.18, thickness=0.008,
                      facing="+X" if side < 0 else "-X",
                      location=(-side * 0.038, -0.14, -0.085),
                      mat_name="decal_checklist", col=col_doors, parent=piv)

        # ВЕРХНЯЯ ОКОННАЯ РАМА ДВЕРИ (СТРОГО БЕЗ СТЕКЛА! Полностью открытый чистый проём!)
        z_sill_loc = S.Z_BELTLINE - 1.020        # +0.270
        z_top_loc  = S.Z_CABIN_ROOF - 0.032 - 1.020  # +0.828
        # Уклон внутрь к крыше (от ±0.562 на поясе до ±0.515 у крыши -> dx = -side * 0.045)
        dx_top = -side * 0.045
        p_fr_bot = (-side * 0.008, -0.015, z_sill_loc - 0.010)
        p_fr_mid = (-side * 0.024, -0.015, 0.585)
        p_fr_top = (dx_top,        -0.195, z_top_loc)
        p_rr_top = (dx_top,        -door_len + 0.015, z_top_loc)
        p_rr_bot = (-side * 0.008, -door_len + 0.015, z_sill_loc - 0.010)

        # Металлическая рама окна двери (4 сегмента по периметру, центр СВОБОДНЫЙ!)
        frame_segs = [
            ("F1", p_fr_bot, p_fr_mid),
            ("F2", p_fr_mid, p_fr_top),
            ("Top", p_fr_top, p_rr_top),
            ("Rear", p_rr_top, p_rr_bot),
        ]
        for s_tag, p1, p2 in frame_segs:
            make_beam(f"Door_WindowFrame_{tag}_{s_tag}", p1, p2, width=0.030, height=0.034,
                      bevel=0.006, mat_name="paint_polar_white_smooth", col=col_doors, parent=piv)

        # Идеально ровный чёрный резиновый уплотнитель оконного проёма двери (БЕЗ СТЕКЛА!)
        pts_win_seal = [
            (-side * 0.008, -0.028, z_sill_loc + 0.004),
            (-side * 0.022, -0.028, 0.578),
            (dx_top,        -0.200, z_top_loc - 0.014),
            (dx_top,        -door_len + 0.028, z_top_loc - 0.014),
            (-side * 0.008, -door_len + 0.028, z_sill_loc + 0.004),
        ]
        _make_straight_seal(f"Door_WindowSeal_{tag}", pts_win_seal, radius=0.010,
                            segments=8, col=col_doors, parent=piv)

    # 2. БОКОВАЯ БАГАЖНАЯ ДВЕРЦА (слева -X, open_trunk на 92° вокруг передней петли Y = +0.860!)
    hw_bf, _, _ = S.fuselage_profile_at_y(S.Y_BAGGAGE_F)
    piv_bag = make_empty("Pivot_Trunk_Baggage", location=(-hw_bf + 0.006, S.Y_BAGGAGE_F, 1.032),
                         col=col_doors, parent=root, size=0.12)
    pivots["Trunk"] = piv_bag

    bag_len = S.Y_BAGGAGE_F - S.Y_BAGGAGE_R  # 0.600 м
    bag_h   = 0.455                           # Z = 0.805 .. 1.260
    # Небольшой поворот по конусности задней части кабины (~4.3° внутрь назад)
    bag_yaw = 0.075
    # Наружная петля багажной дверцы (2 шт.)
    for hz in (-0.14, +0.14):
        make_cylinder(f"BaggageHinge_{hz:+.2f}", radius=0.010, depth=0.052, axis="Z",
                      location=(0.0, 0.0, hz), mat_name="chrome", col=col_doors, parent=piv_bag)
    # Створка багажной дверцы
    make_box("BaggageDoor_OuterSkin", size=(0.030, bag_len, bag_h),
             location=(0.022, -bag_len * 0.5, 0.0), rotation=(0.0, 0.0, bag_yaw), bevel=0.006,
             mat_name="paint_polar_white", col=col_doors, parent=piv_bag, box_uv_scale=0.6)
    make_box("BaggageDoor_InnerLiner", size=(0.018, bag_len - 0.05, bag_h - 0.05),
             location=(0.036, -bag_len * 0.5, 0.0), rotation=(0.0, 0.0, bag_yaw), bevel=0.004,
             mat_name="cockpit_door_trim", col=col_doors, parent=piv_bag)
    # Полосы ливреи DriveSim Air прямо по багажной дверце!
    make_box("BaggageDoor_Livery_Blue", size=(0.012, bag_len - 0.006, 0.095),
             location=(0.008, -bag_len * 0.5, 1.075 - 1.032), rotation=(0.0, 0.0, bag_yaw),
             mat_name="paint_cobalt_blue", col=col_doors, parent=piv_bag)
    make_box("BaggageDoor_Livery_Red", size=(0.012, bag_len - 0.006, 0.032),
             location=(0.008, -bag_len * 0.5, 1.002 - 1.032), rotation=(0.0, 0.0, bag_yaw),
             mat_name="paint_aviation_red", col=col_doors, parent=piv_bag)
    # Хромированный поворотный замок багажной дверцы
    make_box("BaggageDoor_Latch", size=(0.024, 0.068, 0.022),
             location=(0.018, -bag_len + 0.09, 0.010), rotation=(0.0, 0.0, bag_yaw), bevel=0.004,
             mat_name="chrome", col=col_doors, parent=piv_bag)

    return pivots


def _build_engine_cowling(root, col_fuse, col_livery):
    """
    Строит 2-секционный обтекаемый капот авиадвигателя (Y = +2.380 .. +3.540):
    1) Нижняя чаша капота (Lower Cowl) — неподвижная, с центральным воздухозаборником
       карбюратора (сетка фильтра) и носовой рулёжно-посадочной фарой;
    2) Верхняя подъёмная створка капота (`Hood_UpperCowl_Pivot`, открывается вверх на 55°
       по драйверу `open_hood`!) с парными симметричными «ноздрями» охлаждения цилиндров
       Boxer, продольными полосами ливреи DriveSim Air и защёлками Dzus!
    """
    piv_hood = make_empty("Pivot_Hood_UpperCowl", location=(0.0, S.Y_FIREWALL, S.Z_COWL_TOP_R),
                          col=col_fuse, parent=root, size=0.14)

    ys_cowl = [S.Y_FIREWALL, 2.62, 2.88, 3.14, 3.36, 3.49, S.Y_COWL_NOSE]
    z_split = 1.130  # линия разъёма верхнего и нижнего капота!

    def _build_cowl_half(name, is_upper, parent_obj, y_off, z_off):
        rings_o, rings_i = [], []
        n_arc = 18
        for y in ys_cowl:
            hw, zb, zt = S.fuselage_profile_at_y(y)
            t = (y - S.Y_FIREWALL) / (S.Y_COWL_NOSE - S.Y_FIREWALL)
            zs_y = z_split + 0.025 * t
            ro, ri = [], []
            for k in range(n_arc + 1):
                frac = k / n_arc
                if is_upper:
                    ang = math.pi * frac  # 0 (+X) -> pi/2 (верх) -> pi (-X)
                    x = hw * math.cos(ang)
                    # У носа делаем изящный приподнятый купол вокруг кока и «ноздрей»
                    z = zs_y + (zt - zs_y) * (math.sin(ang) ** 0.78)
                else:
                    ang = -math.pi * frac  # 0 (+X) -> -pi/2 (низ) -> -pi (-X)
                    x = hw * math.cos(ang)
                    z = zs_y - (zs_y - zb) * (abs(math.sin(ang)) ** 0.80)
                if k == 0:
                    x, z = hw, zs_y
                elif k == n_arc:
                    x, z = -hw, zs_y
                ro.append((x, y - y_off, z - z_off))
                # Толщина капота 18 мм
                xi = x * 0.94
                zi = z - (0.018 if is_upper else -0.018)
                ri.append((xi, y - y_off, zi - z_off))
            rings_o.append(ro)
            rings_i.append(ri)

        bm = bmesh.new()
        vo = [[bm.verts.new(Vector(p)) for p in r] for r in rings_o]
        vi = [[bm.verts.new(Vector(p)) for p in r] for r in rings_i]
        ny = len(ys_cowl)
        nk = len(rings_o[0])
        for i in range(ny - 1):
            for k in range(nk - 1):
                if is_upper:
                    bm.faces.new((vo[i][k], vo[i + 1][k], vo[i + 1][k + 1], vo[i][k + 1]))
                    bm.faces.new((vi[i][k + 1], vi[i + 1][k + 1], vi[i + 1][k], vi[i][k]))
                else:
                    bm.faces.new((vo[i][k + 1], vo[i + 1][k + 1], vo[i + 1][k], vo[i][k]))
                    bm.faces.new((vi[i][k], vi[i + 1][k], vi[i + 1][k + 1], vi[i][k + 1]))
            # Боковые кромки разъёма
            bm.faces.new((vo[i][0], vi[i][0], vi[i + 1][0], vo[i + 1][0]))
            bm.faces.new((vo[i][-1], vo[i + 1][-1], vi[i + 1][-1], vi[i][-1]))
        # Передний и задний торцы кромки
        for k in range(nk - 1):
            bm.faces.new((vo[0][k], vo[0][k + 1], vi[0][k + 1], vi[0][k]))
            bm.faces.new((vi[-1][k], vi[-1][k + 1], vo[-1][k + 1], vo[-1][k]))
        obj = create_mesh_object(name, bm, mat_name="paint_polar_white", col=col_fuse,
                                 parent=parent_obj, smooth=True, edge_split_deg=42.0)
        assign_box_uv(obj.data, scale=0.6)
        return obj

    # 1. Нижняя чаша капота (привязана к root)
    _build_cowl_half("EngineCowl_Lower", False, root, 0.0, 0.0)

    # Передняя носовая маска нижней части (эллиптически вписана строго в нижнюю половину капота Z=0.93..1.14!)
    hw_n, zb_n, _ = S.fuselage_profile_at_y(S.Y_COWL_NOSE)
    n_cap = 16
    bm_cap = bmesh.new()
    v_f, v_b = [], []
    for k in range(n_cap + 1):
        ang = -math.pi * (k / n_cap)
        px = hw_n * 0.95 * math.cos(ang)
        pz = 1.150 - (1.150 - zb_n - 0.008) * (abs(math.sin(ang)) ** 0.80)
        v_f.append(bm_cap.verts.new((px, S.Y_COWL_NOSE - 0.004, pz)))
        v_b.append(bm_cap.verts.new((px, S.Y_COWL_NOSE - 0.044, pz)))
    bm_cap.faces.new(v_f)
    bm_cap.faces.new(list(reversed(v_b)))
    for k in range(n_cap):
        bm_cap.faces.new((v_f[k], v_b[k], v_b[k + 1], v_f[k + 1]))
    bm_cap.faces.new((v_f[-1], v_b[-1], v_b[0], v_f[0]))
    create_mesh_object("EngineCowl_NoseLowerCap", bm_cap, mat_name="paint_polar_white_smooth",
                       col=col_fuse, parent=root, smooth=True, edge_split_deg=35.0)
    # Нижний воздухозаборник с чёрной рамкой и сеткой воздушного фильтра
    make_box("EngineCowl_CarbIntake_Frame", size=(0.24, 0.055, 0.105),
             location=(0.0, S.Y_COWL_NOSE + 0.004, 0.995), bevel=0.018,
             mat_name="cockpit_dash_dark", col=col_fuse, parent=root)
    make_box("EngineCowl_CarbIntake_Filter", size=(0.19, 0.032, 0.070),
             location=(0.0, S.Y_COWL_NOSE + 0.016, 0.995),
             mat_name="oil_cooler_fins", col=col_fuse, parent=root)

    # Носовая посадочно-рулёжная фара в обтекаемом хромированном корпусе слева от заборника (для 07_headlight.jpg!)
    make_cylinder("NoseLight_Housing", radius=0.054, depth=0.062, axis="Y",
                  location=(-0.195, S.Y_COWL_NOSE - 0.002, 1.028), bevel=0.008,
                  mat_name="chrome", col=col_fuse, parent=root)
    make_cylinder("NoseLight_Reflector", radius=0.046, depth=0.024, axis="Y",
                  location=(-0.195, S.Y_COWL_NOSE + 0.012, 1.028),
                  mat_name="spinner_chrome", col=col_fuse, parent=root)
    make_cylinder("NoseLight_Bulb", radius=0.024, depth=0.022, axis="Y",
                  location=(-0.195, S.Y_COWL_NOSE + 0.020, 1.028),
                  mat_name="landing_bulb", col=col_fuse, parent=root)
    make_cylinder("NoseLight_Lens", radius=0.048, depth=0.010, axis="Y",
                  location=(-0.195, S.Y_COWL_NOSE + 0.030, 1.028),
                  mat_name="landing_light_lens", col=col_fuse, parent=root)

    # Полосы ливреи на нижней чаше капота (красная + нижняя часть синей, сходятся к носу!)
    for side, tag in ((-1, "L"), (1, "R")):
        rings_r = []
        for y in ys_cowl:
            hw, _, _ = S.fuselage_profile_at_y(y)
            t = (y - S.Y_FIREWALL) / (S.Y_COWL_NOSE - S.Y_FIREWALL)
            z0 = 0.986 + 0.042 * t
            z1 = 1.018 + 0.042 * t
            xi, xo = side * (hw - 0.028), side * (hw + 0.006)
            rings_r.append([(xi, y, z0), (xo, y, z0), (xo, y, z1), (xi, y, z1)])
        make_loft_rings(f"Livery_CowlLower_Red_{tag}", rings_r, closed_u=True, cap_start=True, cap_end=True,
                        mat_name="paint_aviation_red", col=col_livery, parent=root, edge_split_deg=35.0, box_uv_scale=0.0)

        rings_b = []
        for y in ys_cowl:
            hw, _, _ = S.fuselage_profile_at_y(y)
            t = (y - S.Y_FIREWALL) / (S.Y_COWL_NOSE - S.Y_FIREWALL)
            z0 = 1.028 + 0.042 * t
            z1 = 1.120 + 0.030 * t
            xi, xo = side * (hw - 0.028), side * (hw + 0.006)
            rings_b.append([(xi, y, z0), (xo, y, z0), (xo, y, z1), (xi, y, z1)])
        make_loft_rings(f"Livery_CowlLower_Blue_{tag}", rings_b, closed_u=True, cap_start=True, cap_end=True,
                        mat_name="paint_cobalt_blue", col=col_livery, parent=root, edge_split_deg=35.0, box_uv_scale=0.0)

    # 2. ВЕРХНЯЯ ПОДЪЁМНАЯ СТВОРКА КАПОТА (привязана к piv_hood!)
    _build_cowl_half("EngineCowl_Upper_Hood", True, piv_hood, S.Y_FIREWALL, S.Z_COWL_TOP_R)

    # Задняя рояльная петля капота вдоль противопожарной перегородки
    make_cylinder("Hood_PianoHinge", radius=0.012, depth=0.72, axis="X",
                  location=(0.0, 0.0, 0.0), mat_name="chrome", col=col_fuse, parent=piv_hood)

    # Передняя носовая маска верхнего капота вокруг вала винта + 2 характерные «ноздри» охлаждения Boxer!
    y_nose_loc = S.Y_COWL_NOSE - S.Y_FIREWALL      # +1.160
    z_crank_loc = S.Z_CRANK_AXIS - S.Z_COWL_TOP_R  # -0.300
    # Обтекаемая передняя стенка капота позади кока винта (с вырезом под вал!)
    make_hollow_cylinder("EngineCowl_SpinnerCollar", r_outer=0.195, r_inner=0.105, depth=0.065,
                         segments=32, axis="Y", location=(0.0, y_nose_loc - 0.005, z_crank_loc),
                         mat_name="paint_polar_white_smooth", col=col_fuse, parent=piv_hood)
    # 2 симметричных воздухозаборника охлаждения цилиндров («ноздри» по бокам от кока, аккуратно утоплены!)
    for side, tag in ((-1, "L"), (1, "R")):
        make_box(f"EngineCowl_CoolingIntake_Frame_{tag}", size=(0.165, 0.068, 0.130),
                 location=(side * 0.248, y_nose_loc - 0.022, z_crank_loc + 0.042),
                 rotation=(0.0, side * -0.10, side * -0.14), bevel=0.026,
                 mat_name="paint_cobalt_blue", col=col_fuse, parent=piv_hood)
        make_box(f"EngineCowl_CoolingIntake_Void_{tag}", size=(0.125, 0.042, 0.088),
                 location=(side * 0.248, y_nose_loc + 0.006, z_crank_loc + 0.042),
                 rotation=(0.0, side * -0.10, side * -0.14), bevel=0.012,
                 mat_name="cockpit_dash_dark", col=col_fuse, parent=piv_hood)
        # 3 защёлки Dzus по линии разъёма капота
        for idx, yc in enumerate((0.26, 0.62, 0.96)):
            hw_c, _, _ = S.fuselage_profile_at_y(S.Y_FIREWALL + yc)
            make_cylinder(f"Hood_DzusFastener_{tag}_{idx}", radius=0.011, depth=0.014, axis="X",
                          location=(side * (hw_c + 0.002), yc, z_split - S.Z_COWL_TOP_R + 0.032),
                          mat_name="chrome", col=col_fuse, parent=piv_hood)

    # Конформная кобальтово-синяя антибликовая полоса сверху купола капота (идеально повторяет обвод!)
    rings_ag = []
    for y in ys_cowl:
        hw, _, zt = S.fuselage_profile_at_y(y)
        t = (y - S.Y_FIREWALL) / (S.Y_COWL_NOSE - S.Y_FIREWALL)
        zs_y = z_split + 0.025 * t
        ring_top, ring_bot = [], []
        for k in range(7):
            ang = math.radians(58.0 + 64.0 * (k / 6.0))
            x = hw * math.cos(ang)
            z = zs_y + (zt - zs_y) * (math.sin(ang) ** 0.78)
            ring_top.append((x, y - S.Y_FIREWALL, z - S.Z_COWL_TOP_R + 0.005))
            ring_bot.append((x * 0.97, y - S.Y_FIREWALL, z - S.Z_COWL_TOP_R - 0.012))
        rings_ag.append(ring_top + list(reversed(ring_bot)))
    make_loft_rings("Livery_Hood_AntiGlare_Top", rings_ag, closed_u=True, cap_start=True, cap_end=True,
                    mat_name="paint_cobalt_blue", col=col_livery, parent=piv_hood, edge_split_deg=35.0, box_uv_scale=0.0)

    return piv_hood


def _build_external_antennas_and_details(root, col_fuse):
    """УКВ-антенны, антенна транспондера, дренажи топлива, буксировочное кольцо, поручни."""
    # 1. УКВ-антенна связи (VHF Com blade) на спине хвостовой балки (Y = -0.85)
    _, _, zt_a = S.fuselage_profile_at_y(-0.85)
    make_beam("Antenna_VHF_Com_Top", (0.0, -0.85, zt_a - 0.025), (0.0, -1.04, zt_a + 0.44),
              width=0.010, height=0.036, bevel=0.003, mat_name="paint_polar_white_smooth", col=col_fuse, parent=root)
    make_cylinder("Antenna_VHF_Base", radius=0.034, depth=0.026, axis="Z",
                  location=(0.0, -0.85, zt_a - 0.005), mat_name="rubber_seal_black", col=col_fuse, parent=root)

    # 2. Штыревая антенна транспондера (XPDR) снизу под фюзеляжем
    make_cylinder("Antenna_XPDR_Base", radius=0.026, depth=0.022, axis="Z",
                  location=(0.0, 0.72, S.Z_BELLY - 0.006), mat_name="aluminum_anodized", col=col_fuse, parent=root)
    make_cylinder("Antenna_XPDR_Rod", radius=0.005, depth=0.145, axis="Z",
                  location=(0.0, 0.72, S.Z_BELLY - 0.075), mat_name="chrome", col=col_fuse, parent=root)
    make_cylinder("Antenna_XPDR_Tip", radius=0.010, depth=0.016, axis="Z",
                  location=(0.0, 0.72, S.Z_BELLY - 0.148), mat_name="paint_aviation_red", col=col_fuse, parent=root)

    # 3. Топливные дренажные трубки снизу фюзеляжа (видны на 17_underbody.jpg!)
    for side, tag in ((-1, "L"), (1, "R")):
        make_rod(f"Underbody_FuelDrain_{tag}",
                 (side * 0.22, 1.98, S.Z_BELLY + 0.015),
                 (side * 0.22, 1.92, S.Z_BELLY - 0.095),
                 radius=0.007, segments=10, mat_name="aluminum_anodized", col=col_fuse, parent=root)
        # Наружные ручки-поручни у передней стойки для удобной посадки пилота (для 11_door_card.jpg!)
        pts_assist = [
            (side * 0.540, 2.02, 1.02),
            (side * 0.595, 2.02, 1.05),
            (side * 0.595, 2.02, 1.24),
            (side * 0.540, 2.02, 1.27),
        ]
        make_tube_along_points(f"Cabin_EntryGrabHandle_{tag}", pts_assist, radius=0.010,
                               segments=10, samples=16, mat_name="chrome", col=col_fuse, parent=root)

    # 4. Хвостовое швартовочное кольцо (Tail Tie-Down Ring) под хвостом
    _, zb_td, _ = S.fuselage_profile_at_y(-3.26)
    make_cylinder("Tail_TieDown_Stem", radius=0.012, depth=0.065, axis="Z",
                  location=(0.0, -3.26, zb_td - 0.015), mat_name="forged_steel", col=col_fuse, parent=root)
    make_hollow_cylinder("Tail_TieDown_Ring", r_outer=0.036, r_inner=0.022, depth=0.016,
                         segments=20, axis="X", location=(0.0, -3.26, zb_td - 0.058),
                         mat_name="forged_steel", col=col_fuse, parent=root)


def build_fuselage_and_doors(root):
    """Строит весь фюзеляж, капот, открытую кабину, двери, багажник и ливрею DriveSim Air."""
    col_fuse   = get_or_create_collection("01_Fuselage_Cowling")
    col_doors  = get_or_create_collection("02_Doors_Baggage")
    col_livery = get_or_create_collection("08_Livery_Decals_Details")

    _build_tailcone_and_baggage_structure(root, col_fuse, col_livery)
    _build_cabin_frame_and_open_windows(root, col_fuse, col_livery)
    pivots = _build_doors_and_baggage_hatch(root, col_doors)
    piv_hood = _build_engine_cowling(root, col_fuse, col_livery)
    pivots["Hood"] = piv_hood
    _build_external_antennas_and_details(root, col_livery)

    return pivots
