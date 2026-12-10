# -*- coding: utf-8 -*-
"""
НАСТОЯЩИЙ ПРОДОЛЬНЫЙ 90° V8 MERCEDES-BENZ M119.980 (5.0L, 4973 см³, 320 л.с., DOHC 32V) — ПОЛНЫЕ ВНУТРЕННОСТИ:
- Алюминиевый блок цилиндров Alusil с развалом V8 строго 90° (±45° от вертикали):
  8 расточенных гильз Ø96.5 мм (левый ряд 5-6-7-8 + правый ряд 1-2-3-4 со смещением 20 мм),
  5 коренных бугелей с 10 болтами, съёмные наружные стенки для учебного разреза 15_engine_cutaway,
  2-секционный алюминиевый поддон с рёбрами охлаждения, маслонасос и маслоприёмник;
- Крестообразный кованый коленвал V8 (cross-plane 0°-90°-270°-180°) на пивоте Crankshaft_Pivot
  (драйвер engine_crank_deg!) с 5 коренными шейками, 4 общими шатунными шейками и 8 противовесами;
- 8 кованых шатунов (2 ряда по 4!) и 8 поршней Ø96.5 мм с 3 поршневыми кольцами и пальцами,
  выстроенных по точной V8-кинематике вдоль осей цилиндров ±45°;
- ДВЕ ОТДЕЛЬНЫЕ 16-клапанные алюминиевые ГБЦ (32 клапана с пружинами, 4 распредвала DOHC с кулачками
  и звёздочками ГРМ, 8 свечей и катушек, двухрядная V-образная цепь ГРМ M119 с башмаками и натяжителем!).
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    make_coil_spring, make_helical_gear,
)


def _bank_vec(side, dist_along, dist_perp=0.0):
    """
    Переводит локальные координаты в плоскости (X, Z) полублока V8 M119 под углом ±45° в мировые (x, z).
    side = -1 (левый ряд, -45° в сторону -X), +1 (правый ряд, +45° в сторону +X).
    """
    c45 = math.sqrt(0.5)
    x = side * c45 * dist_along + c45 * dist_perp
    z = S.Z_CRANK + c45 * dist_along - side * c45 * dist_perp
    return x, z


def _build_v8_m119_block_and_oilpan(col, eng_root):
    """Алюминиевый 90° V8 блок M119.980 с 8 гильзами Ø96.5 мм, 5 бугелями, поддоном и маслонасосом."""
    objs = []
    zc = S.Z_CRANK            # 0.352 м
    y_rear = S.Y_BLOCK_REAR   # 1.280 м
    y_front = S.Y_BLOCK_FRONT # 1.815 м
    blk_len = y_front - y_rear
    y_mid = 0.5 * (y_rear + y_front)
    r_bore = S.ENG_BORE / 2.0  # 0.04825 м
    r_wall = r_bore + 0.0048
    cyl_h = S.ENG_BLOCK_HEIGHT - 0.074
    s_cyl_mid = 0.074 + cyl_h * 0.5

    # 1. ВОСЕМЬ РАСТОЧЕННЫХ ГИЛЬЗ ЦИЛИНДРОВ (правый ряд 1-4 под +45°, левый ряд 5-8 под -45°!)
    for side, btag, y_list, num_base in [
        ( 1, "R", S.Y_CYLS_R, 1),
        (-1, "L", S.Y_CYLS_L, 5),
    ]:
        rot_bank = (0.0, side * S.ENG_BANK_ANGLE, 0.0)
        cx_c, cz_c = _bank_vec(side, s_cyl_mid)
        for idx, yc in enumerate(y_list):
            objs.append(make_hollow_cylinder(
                f"Engine_V8_CylinderBore_{btag}{num_base+idx}", r_outer=r_wall, r_inner=r_bore,
                depth=cyl_h, segments=32, axis="Z", location=(cx_c, yc, cz_c),
                rotation=rot_bank, mat_name="machined_steel", col=col, parent=eng_root
            ))

        # Съёмная наружная стенка водяной рубашки (скрывается на разрезе 15_engine_cutaway!)
        bx_sh, bz_sh = _bank_vec(side, s_cyl_mid, dist_perp=side * 0.059)
        objs.append(make_box(f"Engine_V8_BlockWall_Outer_{btag}", size=(0.020, blk_len, cyl_h + 0.018),
                             location=(bx_sh, y_mid, bz_sh), rotation=rot_bank, bevel=0.004,
                             mat_name="cast_aluminum", col=col, parent=eng_root))
        # Внутренняя стенка развала V8
        bx_in, bz_in = _bank_vec(side, s_cyl_mid, dist_perp=-side * 0.057)
        objs.append(make_box(f"Engine_V8_BlockWall_Valley_{btag}", size=(0.018, blk_len, cyl_h),
                             location=(bx_in, y_mid, bz_in), rotation=rot_bank, bevel=0.004,
                             mat_name="cast_aluminum", col=col, parent=eng_root))
        # Нижняя юбка картера блока (L/R)
        objs.append(make_box(f"Engine_V8_BlockSkirt_{btag}", size=(0.024, blk_len, 0.078),
                             location=(side * 0.132, y_mid, zc - 0.016), bevel=0.005,
                             mat_name="cast_aluminum", col=col, parent=eng_root))

    # Передняя и задняя торцевые плиты блока + задний фланец стыковки с 5-АКПП Mercedes 722.6!
    objs.append(make_box("Engine_V8_Block_FrontWall", size=(0.285, 0.018, 0.220),
                         location=(0.0, y_front - 0.009, zc + 0.070), bevel=0.004,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_hollow_cylinder("Engine_V8_BellhousingFlange", r_outer=0.192, r_inner=0.056,
                                     depth=0.024, segments=30, axis="Y",
                                     location=(0.0, y_rear + 0.012, zc + 0.014),
                                     mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_box("Engine_V8_ValleyPan_Cover", size=(0.152, blk_len - 0.02, 0.014),
                         location=(0.0, y_mid, zc + 0.152), bevel=0.003,
                         mat_name="cast_aluminum", col=col, parent=eng_root))

    # 2. Пять массивных коренных опор и бугелей коленвала V8 M119 с 10 болтами
    y_mains = [
        S.Y_CRANK_PINS[0] + S.ENG_CYL_PITCH * 0.52,
        0.5 * (S.Y_CRANK_PINS[0] + S.Y_CRANK_PINS[1]),
        0.5 * (S.Y_CRANK_PINS[1] + S.Y_CRANK_PINS[2]),
        0.5 * (S.Y_CRANK_PINS[2] + S.Y_CRANK_PINS[3]),
        S.Y_CRANK_PINS[3] - S.ENG_CYL_PITCH * 0.52,
    ]
    for i, ym in enumerate(y_mains):
        objs.append(make_box(f"Engine_MainBearing_Web_{i+1}", size=(0.242, 0.022, 0.070),
                             location=(0.0, ym, zc + 0.032), bevel=0.003,
                             mat_name="cast_aluminum", col=col, parent=eng_root))
        objs.append(make_box(f"Engine_MainBearing_Cap_{i+1}", size=(0.142, 0.022, 0.038),
                             location=(0.0, ym, zc - 0.036), bevel=0.004,
                             mat_name="forged_steel", col=col, parent=eng_root))
        for bx in [-0.052, 0.052]:
            objs.append(make_cylinder(f"Engine_MainCap_Bolt_{i+1}_{'L' if bx<0 else 'R'}",
                                      radius=0.006, depth=0.050, segments=6, axis="Z",
                                      location=(bx, ym, zc - 0.044),
                                      mat_name="machined_steel", col=col, parent=eng_root))

    # 3. 2-секционный литой алюминиевый поддон V8 M119 с охлаждающими рёбрами + маслонасос + маслоприёмник!
    objs.append(make_box("Engine_OilPan_UpperHousing", size=(0.282, blk_len + 0.012, 0.064),
                         location=(0.0, y_mid, zc - 0.084), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_box("Engine_OilPan_LowerSump", size=(0.262, 0.295, 0.054),
                         location=(0.0, y_front - 0.175, zc - 0.130), bevel=0.014,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    for kr in range(6):
        objs.append(make_box(f"Engine_OilPan_Fin_{kr+1}", size=(0.008, 0.255, 0.009),
                             location=(-0.090 + kr * 0.036, y_front - 0.175, zc - 0.158), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_cylinder("Engine_OilPan_DrainPlug", radius=0.011, depth=0.014, segments=6,
                              axis="Y", location=(0.052, y_front - 0.320, zc - 0.138),
                              mat_name="forged_steel", col=col, parent=eng_root))

    objs.append(make_box("Engine_OilPump_Housing", size=(0.098, 0.070, 0.056),
                         location=(0.0, S.Y_CRANK_PINS[0] + 0.02, zc - 0.092), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_tube_along_points(
        "Engine_OilPickup_Tube",
        [(0.0, S.Y_CRANK_PINS[0] + 0.01, zc - 0.112), (0.0, y_mid + 0.05, zc - 0.138), (0.0, y_front - 0.17, zc - 0.144)],
        radius=0.010, segments=10, samples=10, mat_name="forged_steel", col=col, parent=eng_root
    ))
    objs.append(make_cylinder("Engine_OilPickup_Strainer", radius=0.038, depth=0.016, segments=20,
                              axis="Z", location=(0.0, y_front - 0.17, zc - 0.148),
                              mat_name="machined_steel", col=col, parent=eng_root))

    return objs, y_mains


def _build_v8_m119_crank_8rods_8pistons(col, eng_root, y_mains):
    """
    КРЕСТООБРАЗНЫЙ КОЛЕНВАЛ 90° V8 M119 (0°-90°-270°-180°), 8 КОВАНЫХ ШАТУНОВ И 8 ПОРШНЕЙ Ø96.5 мм!
    """
    objs = []
    zc = S.Z_CRANK
    crank_r = S.ENG_CRANK_R   # 42.5 мм
    rod_l = S.ENG_ROD_LEN     # 148.0 мм
    bore_r = S.ENG_BORE / 2.0 - 0.0005  # 47.75 мм

    crank_piv = make_empty("Crankshaft_Pivot", location=(0.0, 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR), zc),
                           col=col, parent=eng_root, size=0.08)
    cpv = Vector(crank_piv.location)

    for i, ym in enumerate(y_mains):
        objs.append(make_cylinder(f"Crank_MainJournal_{i+1}", radius=0.033, depth=0.024, segments=24,
                                  axis="Y", location=Vector((0.0, ym, zc)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))
    objs.append(make_cylinder("Crank_FrontSnout", radius=0.023, depth=0.088, segments=24,
                              axis="Y", location=Vector((0.0, S.Y_BLOCK_FRONT + 0.028, zc)) - cpv,
                              mat_name="machined_steel", col=col, parent=crank_piv))
    objs.append(make_cylinder("Crank_RearFlange", radius=0.050, depth=0.018, segments=28,
                              axis="Y", location=Vector((0.0, S.Y_BLOCK_REAR - 0.006, zc)) - cpv,
                              mat_name="forged_steel", col=col, parent=crank_piv))

    base_deg = 25.0
    phases_deg = [base_deg, base_deg + 90.0, base_deg + 270.0, base_deg + 180.0]
    c45 = math.sqrt(0.5)

    for idx, (yc_pin, ph_deg) in enumerate(zip(S.Y_CRANK_PINS, phases_deg)):
        ang = math.radians(ph_deg)
        px = crank_r * math.sin(ang)
        pz = zc + crank_r * math.cos(ang)

        objs.append(make_cylinder(f"Crank_V8_Pin_{idx+1}", radius=0.025, depth=0.048, segments=24,
                                  axis="Y", location=Vector((px, yc_pin, pz)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))

        for dy_w, wtag in [(-0.034, "R"), (0.034, "F")]:
            bm_cw = bmesh.new()
            pts_2d = []
            for k in range(11):
                a_s = -math.pi * 0.52 + math.pi * 1.04 * k / 10.0
                pts_2d.append((0.074 * math.sin(a_s), -0.015 - 0.070 * math.cos(a_s)))
            for k in range(9):
                a_s = math.pi * 0.5 - math.pi * k / 8.0
                pts_2d.append((0.031 * math.sin(a_s), 0.044 + 0.026 * math.cos(a_s)))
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
            bmesh.ops.bevel(bm_cw, geom=list(bm_cw.edges), offset=0.0025, segments=2, affect="EDGES", clamp_overlap=True)
            objs.append(create_mesh_object(f"Crank_V8_Counterweight_{idx+1}_{wtag}", bm_cw,
                                           mat_name="forged_steel", col=col, parent=crank_piv,
                                           smooth=True, edge_split_deg=38.0))

        # ДВА ШАТУНА И ДВА ПОРШНЯ НА КАЖДУЮ ШЕЙКУ (итого ровно 8 шатунов и 8 поршней V8 M119!)
        for side, btag, cyl_num, yc in [
            ( 1, "R", idx + 1, S.Y_CYLS_R[idx]),
            (-1, "L", idx + 5, S.Y_CYLS_L[idx]),
        ]:
            dx_c = px
            dz_c = pz - zc
            d_along = dx_c * (side * c45) + dz_c * c45
            d_perp = dx_c * c45 - dz_c * (side * c45)
            s_pin = d_along + math.sqrt(max(1e-6, rod_l * rod_l - d_perp * d_perp))
            x_pin, z_pin = _bank_vec(side, s_pin)

            rod_ang = math.atan2(x_pin - px, z_pin - pz)
            rm_x, rm_z = 0.5 * (px + x_pin), 0.5 * (pz + z_pin)

            objs.append(make_hollow_cylinder(f"ConRod_{btag}{cyl_num}_BigEnd", r_outer=0.033, r_inner=0.0252,
                                             depth=0.019, segments=22, axis="Y",
                                             location=(px, yc, pz), mat_name="forged_steel",
                                             col=col, parent=eng_root))
            for sb, bt in [(-1, "In"), (1, "Out")]:
                bx = px + sb * 0.031 * math.cos(rod_ang)
                bz = pz - sb * 0.031 * math.sin(rod_ang)
                objs.append(make_cylinder(f"ConRod_{btag}{cyl_num}_Bolt_{bt}", radius=0.0038, depth=0.032,
                                          segments=8, axis="Z", location=(bx, yc, bz),
                                          rotation=(0.0, rod_ang, 0.0), mat_name="machined_steel",
                                          col=col, parent=eng_root))
            objs.append(make_box(f"ConRod_{btag}{cyl_num}_Beam", size=(0.018, 0.014, rod_l - 0.048),
                                 location=(rm_x, yc, rm_z), rotation=(0.0, rod_ang, 0.0),
                                 bevel=0.003, mat_name="forged_steel", col=col, parent=eng_root))
            objs.append(make_hollow_cylinder(f"ConRod_{btag}{cyl_num}_SmallEnd", r_outer=0.018, r_inner=0.012,
                                             depth=0.019, segments=18, axis="Y",
                                             location=(x_pin, yc, z_pin), mat_name="forged_steel",
                                             col=col, parent=eng_root))

            rot_bank = (0.0, side * S.ENG_BANK_ANGLE, 0.0)
            s_crown = s_pin + 0.032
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
                (bore_r,         -0.023),
                (bore_r - 0.003, -0.026),
                (bore_r,         -0.029),
                (bore_r,         -0.054),
                (bore_r - 0.006, -0.054),
                (bore_r - 0.008, -0.022),
                (0.000,          -0.020),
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
                                                       (0.026, 0.0028, "chrome")]):
                xr_p, zr_p = _bank_vec(side, s_crown - ds_r)
                objs.append(make_hollow_cylinder(f"Piston_{btag}{cyl_num}_Ring_{r_i+1}", r_outer=bore_r + 0.0005,
                                                 r_inner=bore_r - 0.0026, depth=r_th, segments=28,
                                                 axis="Z", location=(xr_p, yc, zr_p), rotation=rot_bank,
                                                 mat_name=r_mat, col=col, parent=eng_root))
            objs.append(make_hollow_cylinder(f"Piston_{btag}{cyl_num}_WristPin", r_outer=0.012, r_inner=0.007,
                                             depth=0.075, segments=18, axis="Y",
                                             location=(x_pin, yc, z_pin), mat_name="machined_steel",
                                             col=col, parent=eng_root))

    return objs, crank_piv


def _build_v8_m119_dual_16v_heads_4cams_chains(col, eng_root, y_mains):
    """
    ДВЕ ОТДЕЛЬНЫЕ 16-КЛАПАННЫЕ АЛЮМИНИЕВЫЕ ГБЦ MERCEDES M119.980 (DOHC, 32 КЛАПАНА, 4 РАСПРЕДВАЛА):
    - По 16 клапанов с пружинами в каждой ГБЦ (всего 32 клапана!), 4 распредвала с кулачками и звёздочками ГРМ;
    - 8 свечей и индивидуальных катушек зажигания M119;
    - Знаменитый двухрядный цепной привод ГРМ Mercedes V8 с башмаками и натяжителями!
    """
    objs = []
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)
    s_deck = S.ENG_BLOCK_HEIGHT       # 0.222 м
    y_chain = S.Y_BLOCK_FRONT + 0.026 # +1.841 м

    cam_pivots = []

    for side, btag, y_list, num_base in [
        ( 1, "R", S.Y_CYLS_R, 1),
        (-1, "L", S.Y_CYLS_L, 5),
    ]:
        rot_bank = (0.0, side * S.ENG_BANK_ANGLE, 0.0)

        xg, zg = _bank_vec(side, s_deck + 0.0015)
        objs.append(make_box(f"Engine_V8_HeadGasket_{btag}", size=(0.194, blk_len, 0.003),
                             location=(xg, y_mid, zg), rotation=rot_bank,
                             mat_name="forged_steel", col=col, parent=eng_root))
        xh_b, zh_b = _bank_vec(side, s_deck + 0.022)
        objs.append(make_box(f"Engine_V8_CylinderHead_Base_{btag}", size=(0.200, blk_len, 0.038),
                             location=(xh_b, y_mid, zh_b), rotation=rot_bank, bevel=0.004,
                             mat_name="cast_aluminum", col=col, parent=eng_root))
        for dp_w, w_lbl in [(-side * 0.090, "In"), (side * 0.090, "Out")]:
            xw, zw = _bank_vec(side, s_deck + 0.072, dist_perp=dp_w)
            objs.append(make_box(f"Engine_V8_CylinderHead_Wall_{w_lbl}_{btag}", size=(0.020, blk_len, 0.072),
                                 location=(xw, y_mid, zw), rotation=rot_bank, bevel=0.004,
                                 mat_name="cast_aluminum", col=col, parent=eng_root))

        # 16 клапанов с пружинами + 4 свечи и катушки на каждый ряд (всего 32 клапана и 8 свечей!)
        for idx, yc in enumerate(y_list):
            cyl_n = num_base + idx
            for v_side, dp_v, vtag in [(-side, -0.025, "In"), (side, 0.025, "Ex")]:
                for dy_v, ptag in [(-0.019, "F"), (0.019, "R")]:
                    xv, zv = _bank_vec(side, s_deck + 0.044, dist_perp=dp_v)
                    objs.append(make_cylinder(f"Valve_{btag}{cyl_n}_{vtag}_{ptag}", radius=0.0038, depth=0.078,
                                              segments=10, axis="Z", location=(xv, yc + dy_v, zv),
                                              rotation=rot_bank, mat_name="machined_steel", col=col, parent=eng_root))
                    xh_v, zh_v = _bank_vec(side, s_deck + 0.004, dist_perp=dp_v)
                    objs.append(make_cylinder(f"ValveHead_{btag}{cyl_n}_{vtag}_{ptag}", radius=0.0155 if vtag == "In" else 0.0135,
                                              depth=0.005, segments=14, axis="Z", location=(xh_v, yc + dy_v, zh_v),
                                              rotation=rot_bank, mat_name="machined_steel", col=col, parent=eng_root))
                    xs_v, zs_v = _bank_vec(side, s_deck + 0.056, dist_perp=dp_v)
                    objs.append(make_coil_spring(f"ValveSpring_{btag}{cyl_n}_{vtag}_{ptag}", radius=0.0115,
                                                 wire_radius=0.0018, height=0.036, turns=5.0, segs_per_turn=12,
                                                 wire_segs=6, location=(xs_v, yc + dy_v, zs_v),
                                                 rotation=rot_bank, mat_name="forged_steel", col=col, parent=eng_root))
            # Центральная свеча зажигания и катушка
            xsp, zsp = _bank_vec(side, s_deck + 0.068)
            objs.append(make_cylinder(f"SparkPlug_{btag}{cyl_n}", radius=0.007, depth=0.072, segments=12,
                                      axis="Z", location=(xsp, yc, zsp), rotation=rot_bank,
                                      mat_name="paint_polar_white", col=col, parent=eng_root))
            xcl, zcl = _bank_vec(side, s_deck + 0.118)
            objs.append(make_box(f"IgnitionCoil_{btag}{cyl_n}", size=(0.038, 0.038, 0.044),
                                 location=(xcl, yc, zcl), rotation=rot_bank, bevel=0.005,
                                 mat_name="trim_black_matte", col=col, parent=eng_root))

        # 2 распредвала DOHC в каждой ГБЦ (итого 4 распредвала на V8 M119!)
        for dp_c, ctag in [(-side * 0.040, "In"), (side * 0.040, "Ex")]:
            xc_cam, zc_cam = _bank_vec(side, s_deck + 0.094, dist_perp=dp_c)
            cpiv = make_empty(f"Camshaft_Pivot_{btag}_{ctag}", location=(xc_cam, y_mid, zc_cam),
                              col=col, parent=eng_root, size=0.04)
            cam_pivots.append(cpiv)
            objs.append(make_cylinder(f"Camshaft_{btag}_{ctag}_Shaft", radius=0.011, depth=blk_len + 0.068,
                                      segments=18, axis="Y", location=(0.0, 0.014, 0.0),
                                      mat_name="machined_steel", col=col, parent=cpiv))
            # 8 кулачков на каждом распредвале (всего 32 кулачка!)
            for idx, yc in enumerate(y_list):
                for dy_l, ltag in [(-0.019, "F"), (0.019, "R")]:
                    ang_l = (idx * 90.0 + (35.0 if ctag == "Ex" else 0.0)) * math.pi / 180.0
                    objs.append(make_box(f"CamLobe_{btag}_{ctag}_{idx+1}_{ltag}", size=(0.018, 0.011, 0.029),
                                         location=(0.0, (yc + dy_l) - y_mid, 0.0),
                                         rotation=(0.0, ang_l, 0.0), bevel=0.005,
                                         mat_name="machined_steel", col=col, parent=cpiv))
            # Звёздочка ГРМ на переднем торце каждого из 4 распредвалов (с муфтой фазовращателя на впуске M119!)
            objs.append(make_helical_gear(f"CamSprocket_{btag}_{ctag}", teeth=34, pitch_radius=0.036,
                                          width=0.014, bore_radius=0.011, helix_deg=0.0, axis="Y",
                                          location=(0.0, y_chain - y_mid, 0.0),
                                          mat_name="forged_steel", col=col, parent=cpiv, slices=1))
            if ctag == "In":
                objs.append(make_cylinder(f"CamVariator_M119_{btag}", radius=0.025, depth=0.020, segments=20,
                                          axis="Y", location=(0.0, y_chain + 0.012 - y_mid, 0.0), bevel=0.003,
                                          mat_name="machined_aluminum", col=col, parent=cpiv))

        # Постели распредвалов (по 5 на ряд)
        for im, ym in enumerate(y_mains):
            xb_c, zb_c = _bank_vec(side, s_deck + 0.094)
            objs.append(make_box(f"CamBearingBridge_{btag}_{im+1}", size=(0.145, 0.018, 0.026),
                                 location=(xb_c, ym, zb_c), rotation=rot_bank, bevel=0.003,
                                 mat_name="cast_aluminum", col=col, parent=eng_root))

    # 3. ДВУХРЯДНАЯ РОЛИКОВАЯ ЦЕПЬ ГРМ MERCEDES V8 M119 (от звёздочки КВ ко всем 4 распредвалам!)
    objs.append(make_helical_gear("Timing_Crank_Sprocket", teeth=20, pitch_radius=0.028, width=0.018,
                                  bore_radius=0.014, helix_deg=0.0, axis="Y",
                                  location=(0.0, y_chain, S.Z_CRANK),
                                  mat_name="forged_steel", col=col, parent=eng_root, slices=1))
    xl_in, zl_in = _bank_vec(-1, s_deck + 0.094, dist_perp= 0.040)
    xl_ex, zl_ex = _bank_vec(-1, s_deck + 0.094, dist_perp=-0.040)
    xr_in, zr_in = _bank_vec( 1, s_deck + 0.094, dist_perp=-0.040)
    xr_ex, zr_ex = _bank_vec( 1, s_deck + 0.094, dist_perp= 0.040)
    chain_pts = [
        ( 0.0,          y_chain, S.Z_CRANK - 0.030),
        (-0.042,        y_chain, S.Z_CRANK + 0.055),
        (xl_ex - 0.026, y_chain, zl_ex - 0.022),
        (xl_ex - 0.020, y_chain, zl_ex + 0.032),
        (xl_in,         y_chain, zl_in + 0.038),
        (-0.088,        y_chain, S.Z_CRANK + 0.250),
        ( 0.0,          y_chain, S.Z_CRANK + 0.185),
        ( 0.088,        y_chain, S.Z_CRANK + 0.250),
        (xr_in,         y_chain, zr_in + 0.038),
        (xr_ex + 0.020, y_chain, zr_ex + 0.032),
        (xr_ex + 0.026, y_chain, zr_ex - 0.022),
        ( 0.042,        y_chain, S.Z_CRANK + 0.055),
    ]
    objs.append(make_tube_along_points("Timing_V8_DuplexChain_Main", chain_pts, radius=0.0072,
                                       segments=8, samples=54, closed=True, mat_name="forged_steel",
                                       col=col, parent=eng_root))
    # Направляющие башмаки цепи ГРМ Mercedes (коричнево-чёрный полиамид) + центральный обводной башмак
    objs.append(make_tube_along_points("Timing_V8_CenterGuideRail",
                                       [(-0.072, y_chain, S.Z_CRANK + 0.245), (0.0, y_chain, S.Z_CRANK + 0.182),
                                        ( 0.072, y_chain, S.Z_CRANK + 0.245)],
                                       radius=0.012, segments=10, samples=12, mat_name="trim_black_matte",
                                       col=col, parent=eng_root))
    for side, btag in [(-1, "L"), (1, "R")]:
        objs.append(make_tube_along_points(f"Timing_V8_SideTensionerRail_{btag}",
                                           [(side * 0.055, y_chain, S.Z_CRANK + 0.055),
                                            (side * 0.175, y_chain, S.Z_CRANK + 0.165)],
                                           radius=0.011, segments=10, samples=8, mat_name="trim_black_matte",
                                           col=col, parent=eng_root))

    return objs, cam_pivots


def build_engine_internals(root_parent):
    """Собирает все внутренности продольного 90° V8 M119.980, возвращает (eng_root, crank_piv, cam_pivots)."""
    col_eng = get_or_create_collection("07_Engine_V8_M119_Internals")
    eng_root = make_empty("Engine_V8_M119_Root", location=(0, 0, 0), col=col_eng, parent=root_parent, size=0.06)

    _, y_mains = _build_v8_m119_block_and_oilpan(col_eng, eng_root)
    _, crank_piv = _build_v8_m119_crank_8rods_8pistons(col_eng, eng_root, y_mains)
    _, cam_pivots = _build_v8_m119_dual_16v_heads_4cams_chains(col_eng, eng_root, y_mains)
    return eng_root, crank_piv, cam_pivots
