# -*- coding: utf-8 -*-
"""
НАСТОЯЩИЙ ПРОДОЛЬНЫЙ 54° V6 ECOTEC (X25XE, 2.5L 24V DOHC, 170 Л.С.) — ПОЛНЫЕ ВНУТРЕННОСТИ:
- Продольный ЧУГУННЫЙ блок цилиндров с узким фирменным развалом V6 54° (±27° от вертикали!):
  6 расточенных гильз Ø81.6 мм (правый ряд 1-3-5 под +27° и левый ряд 2-4-6 под -27° со смещением 22 мм),
  4 коренных бугеля с 8 болтами, съёмные боковые стенки для учебного разреза,
  2-секционный алюминиевый поддон картера с рёбрами, маслонасос и маслоприёмник;
- Кованый коленвал V6 на пивоте Crankshaft_Pivot (драйвер engine_crank_deg!) с 4 коренными шейками,
  3 шатунными шейками через 120° и 6 противовесами;
- 6 кованых шатунов (2 ряда по 3!) и 6 алюминиевых поршней Ø81.6 мм с 3 поршневыми кольцами и пальцами,
  выстроенных с точной кинематикой V6 вдоль осей ±27°;
- ДВЕ ОТДЕЛЬНЫЕ 12-клапанные алюминиевые ГБЦ DOHC (24 клапана с пружинами, 4 распредвала с кулачками
  и шкивами ГРМ на 0.5x engine_crank_deg, 6 свечей зажигания, знаменитый единый зубчатый ремень ГРМ V6
  с натяжителем и обводными роликами!).
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    make_coil_spring, make_helical_gear,
)

SIN_B = math.sin(S.ENG_BANK_ANGLE)  # sin(27°) = 0.45399
COS_B = math.cos(S.ENG_BANK_ANGLE)  # cos(27°) = 0.89101


def _bank_vec(side, dist_along, dist_perp=0.0):
    """
    Переводит локальные координаты в плоскости (X, Z) полублока 54° V6 (±27°) в мировые (x, z).
    side = -1 (левый ряд, наклон -27° в -X), +1 (правый ряд, наклон +27° в +X).
    u_bank = (side * SIN_B, COS_B) — ось цилиндра вверх;
    v_bank = (COS_B, -side * SIN_B) — поперёк оси цилиндра (наружу при знаке side).
    """
    x = side * SIN_B * dist_along + COS_B * dist_perp
    z = S.Z_CRANK + COS_B * dist_along - side * SIN_B * dist_perp
    return x, z


def _build_v6_cast_iron_block_and_oilpan(col, eng_root):
    """Чугунный 54° V6 блок X25XE с 6 гильзами Ø81.6 мм, 4 коренными бугелями, поддоном и маслонасосом."""
    objs = []
    zc = S.Z_CRANK            # 0.340 м
    y_rear = S.Y_BLOCK_REAR   # 1.185 м
    y_front = S.Y_BLOCK_FRONT # 1.574 м
    blk_len = y_front - y_rear
    y_mid = 0.5 * (y_rear + y_front)
    r_bore = S.ENG_BORE / 2.0  # 0.0408 м
    r_wall = r_bore + 0.0048
    cyl_h = S.ENG_BLOCK_HEIGHT - 0.068  # от s=0.068 до s=0.206 вдоль оси ±27°
    s_cyl_mid = 0.068 + cyl_h * 0.5

    # 1. ШЕСТЬ РАСТОЧЕННЫХ ГИЛЬЗ ЦИЛИНДРОВ (правый ряд 1-3-5 под +27° и левый ряд 2-4-6 под -27°!)
    for side, btag, y_list, cyl_nums in [
        ( 1, "R", S.Y_CYLS_R, [1, 3, 5]),
        (-1, "L", S.Y_CYLS_L, [2, 4, 6]),
    ]:
        rot_bank = (0.0, side * S.ENG_BANK_ANGLE, 0.0)
        cx_c, cz_c = _bank_vec(side, s_cyl_mid)
        for yc, cnum in zip(y_list, cyl_nums):
            objs.append(make_hollow_cylinder(
                f"Engine_V6_CylinderBore_{btag}{cnum}", r_outer=r_wall, r_inner=r_bore,
                depth=cyl_h, segments=32, axis="Z", location=(cx_c, yc, cz_c),
                rotation=rot_bank, mat_name="machined_steel", col=col, parent=eng_root
            ))

        # Наружная съёмная стенка чугунного блока каждого полублока (скрывается на разрезе 15_engine_cutaway!)
        bx_sh, bz_sh = _bank_vec(side, s_cyl_mid, dist_perp=side * 0.052)
        objs.append(make_box(f"Engine_V6_BlockWall_Outer_{btag}", size=(0.020, blk_len, cyl_h + 0.016),
                             location=(bx_sh, y_mid, bz_sh), rotation=rot_bank, bevel=0.004,
                             mat_name="cast_iron_block", col=col, parent=eng_root))
        # Внутренняя стенка узкой долины 54° V6
        bx_in, bz_in = _bank_vec(side, s_cyl_mid, dist_perp=-side * 0.048)
        objs.append(make_box(f"Engine_V6_BlockWall_Valley_{btag}", size=(0.016, blk_len, cyl_h),
                             location=(bx_in, y_mid, bz_in), rotation=rot_bank, bevel=0.003,
                             mat_name="cast_iron_block", col=col, parent=eng_root))
        # Нижняя юбка чугунного картера блока (L/R)
        objs.append(make_box(f"Engine_V6_BlockSkirt_{btag}", size=(0.024, blk_len, 0.076),
                             location=(side * 0.104, y_mid, zc - 0.014), bevel=0.005,
                             mat_name="cast_iron_block", col=col, parent=eng_root))

    # Передняя и задняя торцевые плиты чугунного блока + задний фланец стыковки с 5-МКПП Getrag R25/R28!
    objs.append(make_box("Engine_V6_Block_FrontWall", size=(0.228, 0.018, 0.210),
                         location=(0.0, y_front - 0.009, zc + 0.072), bevel=0.004,
                         mat_name="cast_iron_block", col=col, parent=eng_root))
    objs.append(make_hollow_cylinder("Engine_V6_BellhousingFlange", r_outer=0.172, r_inner=0.052,
                                     depth=0.022, segments=30, axis="Y",
                                     location=(0.0, y_rear + 0.011, zc + 0.012),
                                     mat_name="cast_iron_block", col=col, parent=eng_root))
    # Теплообменник масла в развале 54° V6 (знаменитая деталь X25XE/X30XE!)
    objs.append(make_box("Engine_V6_ValleyOilCooler", size=(0.088, blk_len - 0.06, 0.024),
                         location=(0.0, y_mid, zc + 0.162), bevel=0.005,
                         mat_name="cast_aluminum", col=col, parent=eng_root))

    # 2. Четыре массивные коренные опоры и бугели коленвала V6 с 8 болтами!
    y_mains = [
        S.Y_CRANK_PINS[0] + S.ENG_CYL_PITCH * 0.54,
        0.5 * (S.Y_CRANK_PINS[0] + S.Y_CRANK_PINS[1]),
        0.5 * (S.Y_CRANK_PINS[1] + S.Y_CRANK_PINS[2]),
        S.Y_CRANK_PINS[2] - S.ENG_CYL_PITCH * 0.54,
    ]
    for i, ym in enumerate(y_mains):
        objs.append(make_box(f"Engine_MainBearing_Web_{i+1}", size=(0.195, 0.022, 0.070),
                             location=(0.0, ym, zc + 0.032), bevel=0.003,
                             mat_name="cast_iron_block", col=col, parent=eng_root))
        objs.append(make_box(f"Engine_MainBearing_Cap_{i+1}", size=(0.128, 0.022, 0.038),
                             location=(0.0, ym, zc - 0.036), bevel=0.004,
                             mat_name="forged_steel", col=col, parent=eng_root))
        for bx in [-0.046, 0.046]:
            objs.append(make_cylinder(f"Engine_MainCap_Bolt_{i+1}_{'L' if bx<0 else 'R'}",
                                      radius=0.006, depth=0.050, segments=6, axis="Z",
                                      location=(bx, ym, zc - 0.044),
                                      mat_name="machined_steel", col=col, parent=eng_root))

    # 3. 2-секционный литой алюминиевый поддон V6 X25XE с рёбрами охлаждения, маслонасосом и маслоприёмником
    objs.append(make_box("Engine_OilPan_UpperHousing", size=(0.228, blk_len + 0.012, 0.062),
                         location=(0.0, y_mid, zc - 0.082), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_box("Engine_OilPan_LowerSump", size=(0.212, 0.240, 0.048),
                         location=(0.0, y_front - 0.140, zc - 0.124), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    for kr in range(5):
        objs.append(make_box(f"Engine_OilPan_Fin_{kr+1}", size=(0.007, 0.205, 0.008),
                             location=(-0.072 + kr * 0.036, y_front - 0.140, zc - 0.150), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_cylinder("Engine_OilPan_DrainPlug", radius=0.010, depth=0.014, segments=6,
                              axis="Y", location=(0.045, y_front - 0.258, zc - 0.130),
                              mat_name="forged_steel", col=col, parent=eng_root))

    objs.append(make_box("Engine_OilPump_Housing", size=(0.088, 0.062, 0.052),
                         location=(0.0, S.Y_CRANK_PINS[0] + 0.02, zc - 0.088), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_tube_along_points(
        "Engine_OilPickup_Tube",
        [(0.0, S.Y_CRANK_PINS[0] + 0.01, zc - 0.108), (0.0, y_mid + 0.03, zc - 0.132), (0.0, y_front - 0.14, zc - 0.138)],
        radius=0.009, segments=10, samples=10, mat_name="forged_steel", col=col, parent=eng_root
    ))
    objs.append(make_cylinder("Engine_OilPickup_Strainer", radius=0.034, depth=0.015, segments=20,
                              axis="Z", location=(0.0, y_front - 0.14, zc - 0.142),
                              mat_name="machined_steel", col=col, parent=eng_root))

    return objs, y_mains


def _build_v6_crank_6rods_6pistons(col, eng_root, y_mains):
    """
    КОВАНЫЙ КОЛЕНВАЛ 54° V6 (0°-120°-240°), 6 КОВАНЫХ ШАТУНОВ И 6 ПОРШНЕЙ Ø81.6 мм (2 ряда по 3!)
    с точной кинематикой V6 вдоль осей ±27° и приводом Crankshaft_Pivot от engine_crank_deg!
    """
    objs = []
    zc = S.Z_CRANK
    crank_r = S.ENG_CRANK_R            # 39.8 мм
    rod_l = S.ENG_ROD_LEN              # 138.0 мм
    bore_r = S.ENG_BORE / 2.0 - 0.0005 # 40.3 мм

    crank_piv = make_empty("Crankshaft_Pivot", location=(0.0, 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR), zc),
                           col=col, parent=eng_root, size=0.08)
    cpv = Vector(crank_piv.location)

    # 1. Четыре коренные шейки + передний носок ГРМ + задний фланец маховика V6
    for i, ym in enumerate(y_mains):
        objs.append(make_cylinder(f"Crank_MainJournal_{i+1}", radius=0.030, depth=0.024, segments=24,
                                  axis="Y", location=Vector((0.0, ym, zc)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))
    objs.append(make_cylinder("Crank_FrontSnout", radius=0.020, depth=0.090, segments=24,
                              axis="Y", location=Vector((0.0, S.Y_BLOCK_FRONT + 0.030, zc)) - cpv,
                              mat_name="machined_steel", col=col, parent=crank_piv))
    objs.append(make_cylinder("Crank_RearFlange", radius=0.046, depth=0.018, segments=28,
                              axis="Y", location=Vector((0.0, S.Y_BLOCK_REAR - 0.006, zc)) - cpv,
                              mat_name="forged_steel", col=col, parent=crank_piv))

    # 2. Три кривошипные секции V6 (через 120°: 20°, 140°, 260° — по 2 шатуна и 2 поршня на каждую секцию -> ВСЕГО 6!)
    phases_deg = [20.0, 140.0, 260.0]
    cyl_pairs = [(1, 2), (3, 4), (5, 6)]

    for idx, (yc_pin, ph_deg, (c_r, c_l)) in enumerate(zip(S.Y_CRANK_PINS, phases_deg, cyl_pairs)):
        ang = math.radians(ph_deg)
        px = crank_r * math.sin(ang)
        pz = zc + crank_r * math.cos(ang)

        # Шатунная шейка V6 (под 2 шатуна правого и левого рядов!)
        objs.append(make_cylinder(f"Crank_V6_Pin_{idx+1}", radius=0.022, depth=0.046, segments=24,
                                  axis="Y", location=Vector((px, yc_pin, pz)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))

        # Две массивные веерные щёки-противовесы V6 на каждую кривошипную секцию (всего 6 противовесов!)
        for dy_w, wtag in [(-0.032, "R"), (0.032, "F")]:
            bm_cw = bmesh.new()
            pts_2d = []
            for k in range(11):
                a_s = -math.pi * 0.52 + math.pi * 1.04 * k / 10.0
                pts_2d.append((0.068 * math.sin(a_s), -0.014 - 0.064 * math.cos(a_s)))
            for k in range(9):
                a_s = math.pi * 0.5 - math.pi * k / 8.0
                pts_2d.append((0.028 * math.sin(a_s), 0.040 + 0.024 * math.cos(a_s)))
            ca, sa = math.cos(ang), math.sin(ang)
            v_f, v_b = [], []
            for (u_l, v_l) in pts_2d:
                wx = u_l * ca + v_l * sa
                wz = zc - u_l * sa + v_l * ca
                v_f.append(bm_cw.verts.new(Vector((wx, yc_pin + dy_w + 0.007, wz)) - cpv))
                v_b.append(bm_cw.verts.new(Vector((wx, yc_pin + dy_w - 0.007, wz)) - cpv))
            bm_cw.faces.new(v_f)
            bm_cw.faces.new(list(reversed(v_b)))
            n_pt = len(pts_2d)
            for k in range(n_pt):
                k2 = (k + 1) % n_pt
                bm_cw.faces.new((v_f[k], v_b[k], v_b[k2], v_f[k2]))
            bmesh.ops.bevel(bm_cw, geom=list(bm_cw.edges), offset=0.0022, segments=2, affect="EDGES", clamp_overlap=True)
            objs.append(create_mesh_object(f"Crank_V6_Counterweight_{idx+1}_{wtag}", bm_cw,
                                           mat_name="forged_steel", col=col, parent=crank_piv,
                                           smooth=True, edge_split_deg=38.0))

        # 3. ДВА ШАТУНА И ДВА ПОРШНЯ НА КАЖДУЮ ШЕЙКУ (правый ряд +27° и левый ряд -27° -> 6 ПОРШНЕЙ И 6 ШАТУНОВ!)
        for side, btag, cyl_num, yc in [
            ( 1, "R", c_r, S.Y_CYLS_R[idx]),
            (-1, "L", c_l, S.Y_CYLS_L[idx]),
        ]:
            dx_c = px
            dz_c = pz - zc
            d_along = dx_c * (side * SIN_B) + dz_c * COS_B
            d_perp = dx_c * COS_B - dz_c * (side * SIN_B)
            s_pin = d_along + math.sqrt(max(1e-6, rod_l * rod_l - d_perp * d_perp))
            x_pin, z_pin = _bank_vec(side, s_pin)

            rod_ang = math.atan2(x_pin - px, z_pin - pz)
            rm_x, rm_z = 0.5 * (px + x_pin), 0.5 * (pz + z_pin)

            objs.append(make_hollow_cylinder(f"ConRod_{btag}{cyl_num}_BigEnd", r_outer=0.030, r_inner=0.0222,
                                             depth=0.018, segments=22, axis="Y",
                                             location=(px, yc, pz), mat_name="forged_steel",
                                             col=col, parent=eng_root))
            for sb, bt in [(-1, "In"), (1, "Out")]:
                bx = px + sb * 0.028 * math.cos(rod_ang)
                bz = pz - sb * 0.028 * math.sin(rod_ang)
                objs.append(make_cylinder(f"ConRod_{btag}{cyl_num}_Bolt_{bt}", radius=0.0036, depth=0.030,
                                          segments=8, axis="Z", location=(bx, yc, bz),
                                          rotation=(0.0, rod_ang, 0.0), mat_name="machined_steel",
                                          col=col, parent=eng_root))
            objs.append(make_box(f"ConRod_{btag}{cyl_num}_Beam", size=(0.015, 0.012, rod_l - 0.044),
                                 location=(rm_x, yc, rm_z), rotation=(0.0, rod_ang, 0.0),
                                 bevel=0.003, mat_name="forged_steel", col=col, parent=eng_root))
            objs.append(make_hollow_cylinder(f"ConRod_{btag}{cyl_num}_SmallEnd", r_outer=0.016, r_inner=0.0105,
                                             depth=0.018, segments=18, axis="Y",
                                             location=(x_pin, yc, z_pin), mat_name="forged_steel",
                                             col=col, parent=eng_root))

            # Алюминиевый поршень X25XE Ø81.6 мм (ориентирован строго под ±27°!) + 3 кольца + палец!
            rot_bank = (0.0, side * S.ENG_BANK_ANGLE, 0.0)
            s_crown = s_pin + 0.029
            xc_p, zc_p = _bank_vec(side, s_crown)
            bm_p = bmesh.new()
            n_seg = 28
            p_prof = [
                (0.000,          -0.003),
                (bore_r * 0.72,  -0.003),
                (bore_r * 0.80,   0.000),
                (bore_r,          0.000),
                (bore_r,         -0.007),
                (bore_r - 0.003, -0.009),
                (bore_r,         -0.011),
                (bore_r,         -0.015),
                (bore_r - 0.003, -0.017),
                (bore_r,         -0.019),
                (bore_r,         -0.022),
                (bore_r - 0.003, -0.025),
                (bore_r,         -0.028),
                (bore_r,         -0.049),
                (bore_r - 0.006, -0.049),
                (bore_r - 0.008, -0.020),
                (0.000,          -0.018),
            ]
            rings_p = [[bm_p.verts.new((pr * math.cos(2.0 * math.pi * k / n_seg),
                                        pr * math.sin(2.0 * math.pi * k / n_seg), pz_l))
                        for (pr, pz_l) in p_prof] for k in range(n_seg)]
            for k in range(n_seg):
                k2 = (k + 1) % n_seg
                for j in range(len(p_prof) - 1):
                    v0, v1, v2, v3 = rings_p[k][j], rings_p[k2][j], rings_p[k2][j + 1], rings_p[k][j + 1]
                    if (v0.co - v1.co).length > 1e-6 or (v2.co - v3.co).length > 1e-6:
                        try:
                            bm_p.faces.new((v0, v1, v2, v3))
                        except ValueError:
                            pass
            objs.append(create_mesh_object(f"Piston_{btag}{cyl_num}", bm_p, mat_name="machined_aluminum",
                                           col=col, parent=eng_root, smooth=True, edge_split_deg=35.0,
                                           location=(xc_p, yc, zc_p), rotation=rot_bank))

            for r_i, (ds_r, r_th, r_mat) in enumerate([(0.009, 0.0018, "forged_steel"),
                                                       (0.017, 0.0020, "forged_steel"),
                                                       (0.025, 0.0026, "chrome")]):
                xr_p, zr_p = _bank_vec(side, s_crown - ds_r)
                objs.append(make_hollow_cylinder(f"Piston_{btag}{cyl_num}_Ring_{r_i+1}", r_outer=bore_r + 0.0005,
                                                 r_inner=bore_r - 0.0025, depth=r_th, segments=28,
                                                 axis="Z", location=(xr_p, yc, zr_p), rotation=rot_bank,
                                                 mat_name=r_mat, col=col, parent=eng_root))
            objs.append(make_hollow_cylinder(f"Piston_{btag}{cyl_num}_WristPin", r_outer=0.0105, r_inner=0.006,
                                             depth=0.064, segments=18, axis="Y",
                                             location=(x_pin, yc, z_pin), mat_name="machined_steel",
                                             col=col, parent=eng_root))

    return objs, crank_piv


def _build_v6_dual_12v_heads_4cams_timing(col, eng_root, y_mains):
    """
    ДВЕ ОТДЕЛЬНЫЕ 12-КЛАПАННЫЕ АЛЮМИНИЕВЫЕ ГБЦ OPEL X25XE (24 КЛАПАНА, 4 РАСПРЕДВАЛА DOHC!):
    - По 12 клапанов с пружинами в каждой ГБЦ (всего 24 клапана!);
    - 4 распредвала (2 впускных + 2 выпускных, с кулачками и зубчатыми шкивами ГРМ на 0.5x engine_crank_deg!);
    - 6 свечей зажигания + единый зубчатый ремень ГРМ Opel V6 со звёздочкой КВ, 4 шкивами РВ и роликами!
    """
    objs = []
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)
    s_deck = S.ENG_BLOCK_HEIGHT       # 0.206 м
    y_belt = S.Y_BLOCK_FRONT + 0.028  # плоскость зубчатого ремня ГРМ V6 (+1.602 м!)

    cam_pivots = []
    s_cam = s_deck + 0.092

    for side, btag, y_list, cyl_nums in [
        ( 1, "R", S.Y_CYLS_R, [1, 3, 5]),
        (-1, "L", S.Y_CYLS_L, [2, 4, 6]),
    ]:
        rot_bank = (0.0, side * S.ENG_BANK_ANGLE, 0.0)

        # 1. Прокладка ГБЦ (MLS) и алюминиевый корпус 12V ГБЦ (ширина 156 мм — свободно в развале 54°!)
        xg, zg = _bank_vec(side, s_deck + 0.0015)
        objs.append(make_box(f"Engine_V6_HeadGasket_{btag}", size=(0.156, blk_len, 0.003),
                             location=(xg, y_mid, zg), rotation=rot_bank,
                             mat_name="forged_steel", col=col, parent=eng_root))
        xh_b, zh_b = _bank_vec(side, s_deck + 0.020)
        objs.append(make_box(f"Engine_V6_CylinderHead_Base_{btag}", size=(0.160, blk_len, 0.036),
                             location=(xh_b, y_mid, zh_b), rotation=rot_bank, bevel=0.004,
                             mat_name="cast_aluminum", col=col, parent=eng_root))
        for dp_w, w_lbl in [(-side * 0.072, "In"), (side * 0.072, "Out")]:
            xw, zw = _bank_vec(side, s_deck + 0.068, dist_perp=dp_w)
            objs.append(make_box(f"Engine_V6_CylinderHead_Wall_{w_lbl}_{btag}", size=(0.018, blk_len, 0.066),
                                 location=(xw, y_mid, zw), rotation=rot_bank, bevel=0.004,
                                 mat_name="cast_aluminum", col=col, parent=eng_root))

        # 2. 12 клапанов на каждую ГБЦ (24 клапана всего!) + клапанные пружины + свечи зажигания!
        for yc, cyl_n in zip(y_list, cyl_nums):
            for dp_v, r_vh, vtag in [(-side * 0.024, 0.0135, "In"), (side * 0.024, 0.0120, "Ex")]:
                for dy_v, vi in [(-0.018, 1), (0.018, 2)]:
                    xvh, zvh = _bank_vec(side, s_deck + 0.006, dist_perp=dp_v)
                    xvs, zvs = _bank_vec(side, s_deck + 0.042, dist_perp=dp_v)
                    xvsp, zvsp = _bank_vec(side, s_deck + 0.054, dist_perp=dp_v)
                    objs.append(make_cylinder(f"Valve_{btag}{cyl_n}_{vtag}{vi}_Head", radius=r_vh, r_top=0.0032,
                                              depth=0.005, segments=14, axis="Z", location=(xvh, yc + dy_v, zvh),
                                              rotation=rot_bank, mat_name="machined_steel", col=col, parent=eng_root))
                    objs.append(make_cylinder(f"Valve_{btag}{cyl_n}_{vtag}{vi}_Stem", radius=0.0028, depth=0.068,
                                              segments=10, axis="Z", location=(xvs, yc + dy_v, zvs),
                                              rotation=rot_bank, mat_name="machined_steel", col=col, parent=eng_root))
                    objs.append(make_coil_spring(f"Valve_{btag}{cyl_n}_{vtag}{vi}_Spring", radius=0.0092, wire_radius=0.0017,
                                                 height=0.034, turns=5.0, segs_per_turn=10, wire_segs=5,
                                                 location=(xvsp, yc + dy_v, zvsp), rotation=rot_bank,
                                                 mat_name="forged_steel", col=col, parent=eng_root))

            # Свеча зажигания в глубоком центральном колодце каждой ГБЦ X25XE!
            xsp, zsp = _bank_vec(side, s_deck + 0.056)
            objs.append(make_cylinder(f"SparkPlug_{btag}{cyl_n}", radius=0.0068, depth=0.072, segments=12,
                                      axis="Z", location=(xsp, yc, zsp), rotation=rot_bank,
                                      mat_name="chrome", col=col, parent=eng_root))

        # 3. ДВА РАСПРЕДВАЛА НА КАЖДУЮ ГБЦ (4 распредвала DOHC!) + 4 зубчатых шкива ГРМ на y_belt!
        for dp_c, ctag in [(-side * 0.036, "Intake"), (side * 0.036, "Exhaust")]:
            xc_c, zc_c = _bank_vec(side, s_cam, dist_perp=dp_c)
            cpiv = make_empty(f"Camshaft_{btag}_{ctag}_Pivot", location=(xc_c, y_mid, zc_c),
                              col=col, parent=eng_root, size=0.04)
            cam_pivots.append(cpiv)
            objs.append(make_cylinder(f"Camshaft_{btag}_{ctag}_Shaft", radius=0.010, depth=blk_len + 0.068,
                                      segments=18, axis="Y", location=(0.0, 0.014, 0.0),
                                      mat_name="machined_steel", col=col, parent=cpiv))
            for idx, yc in enumerate(y_list):
                for dy_l in [-0.018, 0.018]:
                    ang_l = math.radians(idx * 120.0 + (35.0 if ctag == "Intake" else 160.0))
                    objs.append(make_cylinder(f"CamLobe_{btag}_{ctag}_{idx+1}_{int(dy_l*100)}", radius=0.015,
                                              depth=0.009, segments=16, axis="Y",
                                              location=(0.007 * math.sin(ang_l), yc + dy_l - y_mid, 0.007 * math.cos(ang_l)),
                                              mat_name="machined_steel", col=col, parent=cpiv))
            # Зубчатый шкив распредвала Opel V6 X25XE (4 крупных шкива спереди!)
            objs.append(make_helical_gear(f"Timing_CamSprocket_{btag}_{ctag}", teeth=36, pitch_radius=0.038,
                                          width=0.022, bore_radius=0.014, helix_deg=0.0, axis="Y",
                                          location=(0.0, y_belt - y_mid, 0.0), mat_name="forged_steel",
                                          col=col, parent=cpiv, slices=1))
        # 4 крышки опор распредвалов
        for i, ym in enumerate(y_mains):
            xbc, zbc = _bank_vec(side, s_cam + 0.010)
            objs.append(make_box(f"Camshaft_LadderCap_{btag}_{i+1}", size=(0.125, 0.015, 0.018),
                                 location=(xbc, ym, zbc), rotation=rot_bank, bevel=0.003,
                                 mat_name="cast_aluminum", col=col, parent=eng_root))

    # 4. ЗНАМЕНИТЫЙ ЕДИНЫЙ ЗУБЧАТЫЙ РЕМЕНЬ ГРМ OPEL 54° V6 (охватывает шкив КВ, все 4 шкива РВ и 3 ролика!)
    objs.append(make_helical_gear("Timing_Crank_Sprocket", teeth=18, pitch_radius=0.028, width=0.026,
                                  bore_radius=0.016, helix_deg=0.0, axis="Y",
                                  location=(0.0, y_belt, S.Z_CRANK), mat_name="forged_steel",
                                  col=col, parent=eng_root, slices=1))
    xl_in, zl_in = _bank_vec(-1, s_cam, dist_perp= 0.036)
    xl_ex, zl_ex = _bank_vec(-1, s_cam, dist_perp=-0.036)
    xr_in, zr_in = _bank_vec( 1, s_cam, dist_perp=-0.036)
    xr_ex, zr_ex = _bank_vec( 1, s_cam, dist_perp= 0.036)

    # 2 обводных ролика и 1 натяжной ролик ГРМ X25XE (на шпильках к передней плите блока -> 0 mm BVH!)
    for (rx, rz, r_rad, rtag) in [
        (-0.072, S.Z_CRANK + 0.145, 0.024, "Idler_L"),
        ( 0.072, S.Z_CRANK + 0.145, 0.024, "Idler_R"),
        ( 0.000, S.Z_CRANK + 0.215, 0.026, "CenterTensioner"),
    ]:
        objs.append(make_cylinder(f"Timing_Roller_{rtag}", radius=r_rad, depth=0.026, segments=22,
                                  axis="Y", location=(rx, y_belt, rz), bevel=0.003,
                                  mat_name="machined_steel", col=col, parent=eng_root))
        objs.append(make_cylinder(f"Timing_RollerBolt_{rtag}", radius=0.009, depth=0.044, segments=12,
                                  axis="Y", location=(rx, y_belt - 0.018, rz),
                                  mat_name="forged_steel", col=col, parent=eng_root))

    v_belt_pts = [
        (0.0, y_belt, S.Z_CRANK - 0.030),
        (-0.030, y_belt, S.Z_CRANK + 0.010),
        (-0.094, y_belt, S.Z_CRANK + 0.145),
        (xl_ex - 0.036, y_belt, zl_ex - 0.012),
        (xl_ex - 0.010, y_belt, zl_ex + 0.038),
        (xl_in + 0.014, y_belt, zl_in + 0.038),
        (0.0, y_belt, S.Z_CRANK + 0.242),
        (xr_in - 0.014, y_belt, zr_in + 0.038),
        (xr_ex + 0.010, y_belt, zr_ex + 0.038),
        (xr_ex + 0.036, y_belt, zr_ex - 0.012),
        (0.094, y_belt, S.Z_CRANK + 0.145),
        (0.030, y_belt, S.Z_CRANK + 0.010),
    ]
    objs.append(make_tube_along_points("Timing_V6_ToothedBelt", v_belt_pts, radius=0.010, segments=8,
                                       samples=48, closed=True, mat_name="rubber_black",
                                       col=col, parent=eng_root))

    return objs, cam_pivots


def build_engine_internals(root_parent):
    """Собирает все внутренности продольного 54° V6 X25XE (6 поршней/6 шатунов/2x12V ГБЦ/4 РВ)."""
    col = get_or_create_collection("07_Engine_V6_X25XE_Internals")
    eng_root = make_empty("Engine_V6_X25XE_Root", (0, 0, 0), col=col, parent=root_parent, size=0.10)
    objs = []
    o1, y_mains = _build_v6_cast_iron_block_and_oilpan(col, eng_root)
    o2, crank_piv = _build_v6_crank_6rods_6pistons(col, eng_root, y_mains)
    o3, cam_pivots = _build_v6_dual_12v_heads_4cams_timing(col, eng_root, y_mains)
    objs.extend(o1 + o2 + o3)
    return objs, crank_piv, cam_pivots
