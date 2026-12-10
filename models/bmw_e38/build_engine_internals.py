# -*- coding: utf-8 -*-
"""
НАСТОЯЩИЙ ПРОДОЛЬНЫЙ 90° V8 M62B44 (4.4L, 286 л.с., 32 клапана, DOHC) — ПОЛНЫЕ ВНУТРЕННОСТИ:
- Алюминиевый блок цилиндров Alusil с развалом V8 строго 90° (±45° от вертикали):
  8 расточенных гильз Ø92.0 мм (левый ряд 5-6-7-8 + правый ряд 1-2-3-4 с продольным смещением 18 мм),
  5 коренных бугелей с 10 болтами, съёмные боковые стенки для учебного разреза,
  2-секционный алюминиевый поддон с рёбрами охлаждения, маслонасос и маслоприёмник;
- Крестообразный кованый коленвал V8 (cross-plane 0°-90°-270°-180°) на пивоте Crankshaft_Pivot
  с 5 коренными шейками, 4 общими шатунными шейками и 8 фигурными противовесами;
- 8 кованых шатунов (по 4 в левом и правом ряду!) и 8 литых алюминиевых поршней Ø92.0 мм
  с 3 поршневыми кольцами и пальцами, с точной V8-кинематикой вдоль осей ±45°!
- ДВЕ ОТДЕЛЬНЫЕ 16-клапанные алюминиевые ГБЦ (32 клапана с пружинами, 4 распредвала DOHC,
  8 индивидуальных катушек зажигания со свечами, 2-рядный цепной привод ГРМ V8 с башмаками и звёздочками!).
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
    Переводит локальные координаты в плоскости (X, Z) полублока V8 под углом ±45° в мировые (x, z).
    side = -1 (левый ряд, наклон -45° в сторону -X), +1 (правый ряд, наклон +45° в сторону +X).
    u_bank = (side * c45, c45) — ось цилиндра вверх;
    v_bank = (c45, -side * c45) — поперёк оси цилиндра.
    """
    c45 = math.sqrt(0.5)
    x = side * c45 * dist_along + c45 * dist_perp
    z = S.Z_CRANK + c45 * dist_along - side * c45 * dist_perp
    return x, z


def _build_v8_aluminum_block_and_oilpan(col, eng_root):
    """Алюминиевый 90° V8 блок M62B44 с 8 гильзами Ø92 мм, 5 коренными бугелями, поддоном и маслонасосом."""
    objs = []
    zc = S.Z_CRANK            # 0.345 м
    y_rear = S.Y_BLOCK_REAR   # 1.245 м
    y_front = S.Y_BLOCK_FRONT # 1.750 м
    blk_len = y_front - y_rear
    y_mid = 0.5 * (y_rear + y_front)
    r_bore = S.ENG_BORE / 2.0  # 0.046 м
    r_wall = r_bore + 0.0045
    cyl_h = S.ENG_BLOCK_HEIGHT - 0.072  # от s=0.072 до s=0.214 вдоль оси ±45°!
    s_cyl_mid = 0.072 + cyl_h * 0.5

    # 1. ВОСЕМЬ РАСТОЧЕННЫХ ГИЛЬЗ ЦИЛИНДРОВ (4 правого ряда +45° и 4 левого ряда -45°!)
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

        # Наружная съёмная стенка водяной рубашки каждого полублока V8 (скрывается на разрезе 15_engine_cutaway!)
        bx_sh, bz_sh = _bank_vec(side, s_cyl_mid, dist_perp=side * 0.056)
        objs.append(make_box(f"Engine_V8_BlockWall_Outer_{btag}", size=(0.020, blk_len, cyl_h + 0.018),
                             location=(bx_sh, y_mid, bz_sh), rotation=rot_bank, bevel=0.004,
                             mat_name="cast_aluminum", col=col, parent=eng_root))
        # Внутренняя стенка развала V8 (образует V-образную долину развала под впускным коллектором!)
        bx_in, bz_in = _bank_vec(side, s_cyl_mid, dist_perp=-side * 0.054)
        objs.append(make_box(f"Engine_V8_BlockWall_Valley_{btag}", size=(0.018, blk_len, cyl_h),
                             location=(bx_in, y_mid, bz_in), rotation=rot_bank, bevel=0.004,
                             mat_name="cast_aluminum", col=col, parent=eng_root))
        # Нижняя юбка картера блока (L/R)
        objs.append(make_box(f"Engine_V8_BlockSkirt_{btag}", size=(0.024, blk_len, 0.075),
                             location=(side * 0.128, y_mid, zc - 0.016), bevel=0.005,
                             mat_name="cast_aluminum", col=col, parent=eng_root))

    # Передняя и задняя торцевые плиты блока + задний фланец стыковки с колоколом Getrag 420G!
    objs.append(make_box("Engine_V8_Block_FrontWall", size=(0.275, 0.018, 0.215),
                         location=(0.0, y_front - 0.009, zc + 0.068), bevel=0.004,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_hollow_cylinder("Engine_V8_BellhousingFlange", r_outer=0.185, r_inner=0.055,
                                     depth=0.022, segments=30, axis="Y",
                                     location=(0.0, y_rear + 0.011, zc + 0.015),
                                     mat_name="cast_aluminum", col=col, parent=eng_root))
    # Дно долины развала V8 (водяная крышка развала между цилиндрами — фирменная деталь M62!)
    objs.append(make_box("Engine_V8_ValleyPan_Cover", size=(0.145, blk_len - 0.02, 0.014),
                         location=(0.0, y_mid, zc + 0.148), bevel=0.003,
                         mat_name="cast_aluminum", col=col, parent=eng_root))

    # 2. Пять массивных коренных постелей и бугелей коленвала V8 с 10 болтами!
    y_mains = [
        S.Y_CRANK_PINS[0] + S.ENG_CYL_PITCH * 0.52,
        0.5 * (S.Y_CRANK_PINS[0] + S.Y_CRANK_PINS[1]),
        0.5 * (S.Y_CRANK_PINS[1] + S.Y_CRANK_PINS[2]),
        0.5 * (S.Y_CRANK_PINS[2] + S.Y_CRANK_PINS[3]),
        S.Y_CRANK_PINS[3] - S.ENG_CYL_PITCH * 0.52,
    ]
    for i, ym in enumerate(y_mains):
        objs.append(make_box(f"Engine_MainBearing_Web_{i+1}", size=(0.235, 0.022, 0.068),
                             location=(0.0, ym, zc + 0.032), bevel=0.003,
                             mat_name="cast_aluminum", col=col, parent=eng_root))
        objs.append(make_box(f"Engine_MainBearing_Cap_{i+1}", size=(0.138, 0.022, 0.038),
                             location=(0.0, ym, zc - 0.036), bevel=0.004,
                             mat_name="forged_steel", col=col, parent=eng_root))
        for bx in [-0.050, 0.050]:
            objs.append(make_cylinder(f"Engine_MainCap_Bolt_{i+1}_{'L' if bx<0 else 'R'}",
                                      radius=0.006, depth=0.050, segments=6, axis="Z",
                                      location=(bx, ym, zc - 0.044),
                                      mat_name="machined_steel", col=col, parent=eng_root))

    # 3. 2-секционный литой алюминиевый поддон V8 M62B44 с рёбрами охлаждения, маслонасосом и маслоприёмником!
    objs.append(make_box("Engine_OilPan_UpperHousing", size=(0.275, blk_len + 0.012, 0.064),
                         location=(0.0, y_mid, zc - 0.084), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_box("Engine_OilPan_LowerSump", size=(0.255, 0.285, 0.052),
                         location=(0.0, y_front - 0.165, zc - 0.128), bevel=0.014,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    for kr in range(6):
        objs.append(make_box(f"Engine_OilPan_Fin_{kr+1}", size=(0.008, 0.245, 0.009),
                             location=(-0.090 + kr * 0.036, y_front - 0.165, zc - 0.156), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_cylinder("Engine_OilPan_DrainPlug", radius=0.011, depth=0.014, segments=6,
                              axis="Y", location=(0.050, y_front - 0.305, zc - 0.135),
                              mat_name="forged_steel", col=col, parent=eng_root))

    # Масляный насос V8 (спереди снизу с цепным приводом) + маслоприёмник с сеткой
    objs.append(make_box("Engine_OilPump_Housing", size=(0.095, 0.068, 0.056),
                         location=(0.0, S.Y_CRANK_PINS[0] + 0.02, zc - 0.092), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_tube_along_points(
        "Engine_OilPickup_Tube",
        [(0.0, S.Y_CRANK_PINS[0] + 0.01, zc - 0.112), (0.0, y_mid + 0.05, zc - 0.136), (0.0, y_front - 0.16, zc - 0.142)],
        radius=0.010, segments=10, samples=10, mat_name="forged_steel", col=col, parent=eng_root
    ))
    objs.append(make_cylinder("Engine_OilPickup_Strainer", radius=0.038, depth=0.016, segments=20,
                              axis="Z", location=(0.0, y_front - 0.16, zc - 0.146),
                              mat_name="machined_steel", col=col, parent=eng_root))

    return objs, y_mains


def _build_v8_crank_8rods_8pistons(col, eng_root, y_mains):
    """
    КРЕСТООБРАЗНЫЙ КОЛЕНВАЛ 90° V8 (0°-90°-270°-180°), 8 КОВАНЫХ ШАТУНОВ И 8 ПОРШНЕЙ Ø92 мм!
    Вычисляет точную кинематику каждого из 8 цилиндров в левом (-45°) и правом (+45°) рядах!
    """
    objs = []
    zc = S.Z_CRANK
    crank_r = S.ENG_CRANK_R   # 41.35 мм
    rod_l = S.ENG_ROD_LEN     # 143.0 мм
    bore_r = S.ENG_BORE / 2.0 - 0.0005  # 45.5 мм

    crank_piv = make_empty("Crankshaft_Pivot", location=(0.0, 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR), zc),
                           col=col, parent=eng_root, size=0.08)
    cpv = Vector(crank_piv.location)

    # 1. Пять коренных шеек + передний носок ГРМ + задний фланец маховика V8
    for i, ym in enumerate(y_mains):
        objs.append(make_cylinder(f"Crank_MainJournal_{i+1}", radius=0.032, depth=0.024, segments=24,
                                  axis="Y", location=Vector((0.0, ym, zc)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))
    objs.append(make_cylinder("Crank_FrontSnout", radius=0.022, depth=0.085, segments=24,
                              axis="Y", location=Vector((0.0, S.Y_BLOCK_FRONT + 0.028, zc)) - cpv,
                              mat_name="machined_steel", col=col, parent=crank_piv))
    objs.append(make_cylinder("Crank_RearFlange", radius=0.048, depth=0.018, segments=28,
                              axis="Y", location=Vector((0.0, S.Y_BLOCK_REAR - 0.006, zc)) - cpv,
                              mat_name="forged_steel", col=col, parent=crank_piv))

    # 2. Четыре общие шатунные шейки cross-plane V8 (0°, 90°, 270°, 180° + 25°!) — по 2 шатуна на каждой шейке!
    base_deg = 25.0
    phases_deg = [base_deg, base_deg + 90.0, base_deg + 270.0, base_deg + 180.0]
    c45 = math.sqrt(0.5)

    for idx, (yc_pin, ph_deg) in enumerate(zip(S.Y_CRANK_PINS, phases_deg)):
        ang = math.radians(ph_deg)
        px = crank_r * math.sin(ang)
        pz = zc + crank_r * math.cos(ang)

        # Удлинённая шатунная шейка V8 (под два рядом сидящих шатуна: правого и левого рядов!)
        objs.append(make_cylinder(f"Crank_V8_Pin_{idx+1}", radius=0.024, depth=0.044, segments=24,
                                  axis="Y", location=Vector((px, yc_pin, pz)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))

        # Две массивные веерные щёки-противовесы V8 по краям кривошипа
        for dy_w, wtag in [(-0.032, "R"), (0.032, "F")]:
            bm_cw = bmesh.new()
            pts_2d = []
            for k in range(11):
                a_s = -math.pi * 0.52 + math.pi * 1.04 * k / 10.0
                pts_2d.append((0.072 * math.sin(a_s), -0.015 - 0.068 * math.cos(a_s)))
            for k in range(9):
                a_s = math.pi * 0.5 - math.pi * k / 8.0
                pts_2d.append((0.030 * math.sin(a_s), 0.042 + 0.025 * math.cos(a_s)))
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

        # 3. ДВА ШАТУНА И ДВА ПОРШНЯ НА КАЖДУЮ ШАТУННУЮ ШЕЙКУ (правый ряд +45° и левый ряд -45° -> ВСЕГО 8!)
        for side, btag, cyl_num, yc in [
            ( 1, "R", idx + 1, S.Y_CYLS_R[idx]),
            (-1, "L", idx + 5, S.Y_CYLS_L[idx]),
        ]:
            # Проекция шатунной шейки на ось цилиндра u_b = (side*c45, c45) и перпендикуляр v_b = (c45, -side*c45)
            dx_c = px
            dz_c = pz - zc
            d_along = dx_c * (side * c45) + dz_c * c45
            d_perp = dx_c * c45 - dz_c * (side * c45)
            s_pin = d_along + math.sqrt(max(1e-6, rod_l * rod_l - d_perp * d_perp))
            x_pin, z_pin = _bank_vec(side, s_pin)

            # Угол стержня шатуна вокруг оси Y в плоскости XZ
            rod_ang = math.atan2(x_pin - px, z_pin - pz)
            rm_x, rm_z = 0.5 * (px + x_pin), 0.5 * (pz + z_pin)

            # Нижняя головка шатуна + 2 шатунных болта + двутавровый стержень + верхняя головка!
            objs.append(make_hollow_cylinder(f"ConRod_{btag}{cyl_num}_BigEnd", r_outer=0.032, r_inner=0.0242,
                                             depth=0.017, segments=22, axis="Y",
                                             location=(px, yc, pz), mat_name="forged_steel",
                                             col=col, parent=eng_root))
            for sb, bt in [(-1, "In"), (1, "Out")]:
                bx = px + sb * 0.030 * math.cos(rod_ang)
                bz = pz - sb * 0.030 * math.sin(rod_ang)
                objs.append(make_cylinder(f"ConRod_{btag}{cyl_num}_Bolt_{bt}", radius=0.0038, depth=0.032,
                                          segments=8, axis="Z", location=(bx, yc, bz),
                                          rotation=(0.0, rod_ang, 0.0), mat_name="machined_steel",
                                          col=col, parent=eng_root))
            objs.append(make_box(f"ConRod_{btag}{cyl_num}_Beam", size=(0.017, 0.013, rod_l - 0.046),
                                 location=(rm_x, yc, rm_z), rotation=(0.0, rod_ang, 0.0),
                                 bevel=0.003, mat_name="forged_steel", col=col, parent=eng_root))
            objs.append(make_hollow_cylinder(f"ConRod_{btag}{cyl_num}_SmallEnd", r_outer=0.018, r_inner=0.012,
                                             depth=0.018, segments=18, axis="Y",
                                             location=(x_pin, yc, z_pin), mat_name="forged_steel",
                                             col=col, parent=eng_root))

            # Литой алюминиевый поршень V8 M62 Ø92.0 мм (ориентирован строго под углом ±45°!) + 3 кольца + палец!
            rot_bank = (0.0, side * S.ENG_BANK_ANGLE, 0.0)
            s_crown = s_pin + 0.031
            xc_p, zc_p = _bank_vec(side, s_crown)
            # Тело поршня (цилиндр с канавками и выемкой в днище)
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
                (bore_r,         -0.052),
                (bore_r - 0.006, -0.052),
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
                                             depth=0.072, segments=18, axis="Y",
                                             location=(x_pin, yc, z_pin), mat_name="machined_steel",
                                             col=col, parent=eng_root))

    return objs, crank_piv


def _build_v8_dual_16v_heads_4cams_chains(col, eng_root, y_mains):
    """
    ДВЕ ОТДЕЛЬНЫЕ 16-КЛАПАННЫЕ АЛЮМИНИЕВЫЕ ГБЦ M62B44 (DOHC, 32 КЛАПАНА):
    - По 2 прокладки ГБЦ, 2 алюминиевые головки под ±45° с 16 клапанами и пружинами в каждой (32 всего!);
    - 4 распредвала (2 впускных + 2 выпускных, с кулачками и звёздочками ГРМ!) + 8 катушек зажигания со свечами;
    - V-образный цепной привод ГРМ V8 (главная цепь от КВ вверх к обеим ГБЦ + 2 межвальные цепи + башмаки-натяжители!).
    """
    objs = []
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)
    s_deck = S.ENG_BLOCK_HEIGHT       # 0.214 м
    head_h = 0.112                    # толщина 16V ГБЦ вдоль оси ±45°
    y_chain = S.Y_BLOCK_FRONT + 0.026 # плоскость цепного привода ГРМ V8 (+1.776 м!)

    cam_pivots = []

    for side, btag, y_list, num_base in [
        ( 1, "R", S.Y_CYLS_R, 1),
        (-1, "L", S.Y_CYLS_L, 5),
    ]:
        rot_bank = (0.0, side * S.ENG_BANK_ANGLE, 0.0)

        # 1. Прокладка ГБЦ (MLS) и алюминиевый корпус 16V ГБЦ
        xg, zg = _bank_vec(side, s_deck + 0.0015)
        objs.append(make_box(f"Engine_V8_HeadGasket_{btag}", size=(0.185, blk_len, 0.003),
                             location=(xg, y_mid, zg), rotation=rot_bank,
                             mat_name="forged_steel", col=col, parent=eng_root))
        xh_b, zh_b = _bank_vec(side, s_deck + 0.022)
        objs.append(make_box(f"Engine_V8_CylinderHead_Base_{btag}", size=(0.192, blk_len, 0.038),
                             location=(xh_b, y_mid, zh_b), rotation=rot_bank, bevel=0.004,
                             mat_name="cast_aluminum", col=col, parent=eng_root))
        for dp_w, w_lbl in [(-side * 0.086, "In"), (side * 0.086, "Out")]:
            xw, zw = _bank_vec(side, s_deck + 0.072, dist_perp=dp_w)
            objs.append(make_box(f"Engine_V8_CylinderHead_Wall_{w_lbl}_{btag}", size=(0.020, blk_len, 0.070),
                                 location=(xw, y_mid, zw), rotation=rot_bank, bevel=0.004,
                                 mat_name="cast_aluminum", col=col, parent=eng_root))

        # 2. 16 клапанов на каждую ГБЦ (32 клапана всего!) + клапанные пружины + свечи и катушки зажигания!
        s_cam = s_deck + 0.098
        for idx, yc in enumerate(y_list):
            cyl_n = num_base + idx
            # 2 впускных (ближе к развалу V8) и 2 выпускных (снаружи!) клапана на каждый цилиндр
            for dp_v, r_vh, vtag in [(-side * 0.028, 0.015, "In"), (side * 0.028, 0.013, "Ex")]:
                for dy_v, vi in [(-0.020, 1), (0.020, 2)]:
                    xvh, zvh = _bank_vec(side, s_deck + 0.006, dist_perp=dp_v)
                    xvs, zvs = _bank_vec(side, s_deck + 0.044, dist_perp=dp_v)
                    xvsp, zvsp = _bank_vec(side, s_deck + 0.056, dist_perp=dp_v)
                    objs.append(make_cylinder(f"Valve_{btag}{cyl_n}_{vtag}{vi}_Head", radius=r_vh, r_top=0.0035,
                                              depth=0.005, segments=14, axis="Z", location=(xvh, yc + dy_v, zvh),
                                              rotation=rot_bank, mat_name="machined_steel", col=col, parent=eng_root))
                    objs.append(make_cylinder(f"Valve_{btag}{cyl_n}_{vtag}{vi}_Stem", radius=0.0030, depth=0.072,
                                              segments=10, axis="Z", location=(xvs, yc + dy_v, zvs),
                                              rotation=rot_bank, mat_name="machined_steel", col=col, parent=eng_root))
                    objs.append(make_coil_spring(f"Valve_{btag}{cyl_n}_{vtag}{vi}_Spring", radius=0.010, wire_radius=0.0018,
                                                 height=0.036, turns=5.0, segs_per_turn=10, wire_segs=5,
                                                 location=(xvsp, yc + dy_v, zvsp), rotation=rot_bank,
                                                 mat_name="forged_steel", col=col, parent=eng_root))

            # Свеча зажигания + индивидуальная катушка зажигания (Coil-on-Plug BMW V8) по центру колодца!
            xsp, zsp = _bank_vec(side, s_deck + 0.055)
            xcp, zcp = _bank_vec(side, s_deck + 0.118)
            objs.append(make_cylinder(f"SparkPlug_{btag}{cyl_n}", radius=0.007, depth=0.068, segments=12,
                                      axis="Z", location=(xsp, yc, zsp), rotation=rot_bank,
                                      mat_name="chrome", col=col, parent=eng_root))
            objs.append(make_box(f"IgnitionCoil_COP_{btag}{cyl_n}", size=(0.032, 0.036, 0.038),
                                 location=(xcp, yc, zcp), rotation=rot_bank, bevel=0.005,
                                 mat_name="trim_black_matte", col=col, parent=eng_root))

        # 3. ДВА РАСПРЕДВАЛА НА КАЖДУЮ ГБЦ (впускной и выпускной -> 4 распредвала DOHC!) + звёздочки цепи ГРМ!
        for dp_c, ctag in [(-side * 0.044, "Intake"), (side * 0.044, "Exhaust")]:
            xc_c, zc_c = _bank_vec(side, s_cam, dist_perp=dp_c)
            cpiv = make_empty(f"Camshaft_{btag}_{ctag}_Pivot", location=(xc_c, y_mid, zc_c),
                              col=col, parent=eng_root, size=0.04)
            cam_pivots.append(cpiv)
            objs.append(make_cylinder(f"Camshaft_{btag}_{ctag}_Shaft", radius=0.011, depth=blk_len + 0.068,
                                      segments=18, axis="Y", location=(0.0, 0.012, 0.0),
                                      mat_name="machined_steel", col=col, parent=cpiv))
            # Кулачки распредвала (по 2 на каждый цилиндр)
            for idx, yc in enumerate(y_list):
                for dy_l in [-0.020, 0.020]:
                    ang_l = math.radians(idx * 90.0 + (35.0 if ctag == "Intake" else 160.0))
                    objs.append(make_cylinder(f"CamLobe_{btag}_{ctag}_{idx+1}_{int(dy_l*100)}", radius=0.016,
                                              depth=0.010, segments=16, axis="Y",
                                              location=(0.008 * math.sin(ang_l), yc + dy_l - y_mid, 0.008 * math.cos(ang_l)),
                                              mat_name="machined_steel", col=col, parent=cpiv))
            # Звёздочка ГРМ распредвала (на передней плоскости цепи y_chain!)
            objs.append(make_helical_gear(f"Timing_CamSprocket_{btag}_{ctag}", teeth=34, pitch_radius=0.042,
                                          width=0.016, bore_radius=0.014, helix_deg=0.0, axis="Y",
                                          location=(0.0, y_chain - y_mid, 0.0), mat_name="forged_steel",
                                          col=col, parent=cpiv, slices=1))
        # 5 крышек опор распредвалов
        for i, ym in enumerate(y_mains):
            xbc, zbc = _bank_vec(side, s_cam + 0.010)
            objs.append(make_box(f"Camshaft_LadderCap_{btag}_{i+1}", size=(0.145, 0.016, 0.020),
                                 location=(xbc, ym, zbc), rotation=rot_bank, bevel=0.003,
                                 mat_name="cast_aluminum", col=col, parent=eng_root))

    # 4. V-ОБРАЗНЫЙ ЦЕПНОЙ ПРИВОД ГРМ BMW M62B44 (звёздочка КВ -> главная V-цепь на оба ряда -> башмаки!)
    objs.append(make_helical_gear("Timing_Crank_Sprocket", teeth=18, pitch_radius=0.030, width=0.024,
                                  bore_radius=0.018, helix_deg=0.0, axis="Y",
                                  location=(0.0, y_chain, S.Z_CRANK), mat_name="forged_steel",
                                  col=col, parent=eng_root, slices=1))
    # Точки звёздочек левого и правого рядов
    xl_in, zl_in = _bank_vec(-1, s_cam, dist_perp= 0.044)
    xl_ex, zl_ex = _bank_vec(-1, s_cam, dist_perp=-0.044)
    xr_in, zr_in = _bank_vec( 1, s_cam, dist_perp=-0.044)
    xr_ex, zr_ex = _bank_vec( 1, s_cam, dist_perp= 0.044)

    # Главная V-образная цепь ГРМ M62 (обнимает звёздочку КВ, выпускную звёздочку левого и правого ряда и U-направляющую в центре!)
    v_chain_pts = [
        (0.0, y_chain, S.Z_CRANK - 0.032),
        (-0.032, y_chain, S.Z_CRANK + 0.010),
        (xl_ex - 0.036, y_chain, zl_ex - 0.018),
        (xl_ex - 0.015, y_chain, zl_ex + 0.038),
        (xl_in + 0.012, y_chain, zl_in + 0.038),
        (0.0, y_chain, S.Z_CRANK + 0.185),       # Знаменитый центральный U-башмак M62 V8!
        (xr_in - 0.012, y_chain, zr_in + 0.038),
        (xr_ex + 0.015, y_chain, zr_ex + 0.038),
        (xr_ex + 0.036, y_chain, zr_ex - 0.018),
        (0.032, y_chain, S.Z_CRANK + 0.010),
    ]
    objs.append(make_tube_along_points("Timing_V8_PrimaryChain", v_chain_pts, radius=0.0085, segments=8,
                                       samples=48, closed=True, mat_name="forged_steel",
                                       col=col, parent=eng_root))
    # Знаменитая U-образная направляющая цепи ГРМ M62 в развале V8 + боковые башмаки-натяжители!
    objs.append(make_tube_along_points("Timing_V8_CenterUGuide",
                                       [(-0.068, y_chain, S.Z_CRANK + 0.235), (0.0, y_chain, S.Z_CRANK + 0.175),
                                        ( 0.068, y_chain, S.Z_CRANK + 0.235)],
                                       radius=0.012, segments=10, samples=16,
                                       mat_name="synchro_bronze", col=col, parent=eng_root))
    for side, btag in [(-1, "L"), (1, "R")]:
        objs.append(make_tube_along_points(f"Timing_V8_OuterGuideRail_{btag}",
                                           [(side * 0.062, y_chain, S.Z_CRANK + 0.032),
                                            (side * 0.185, y_chain, S.Z_CRANK + 0.135)],
                                           radius=0.011, segments=8, samples=10,
                                           mat_name="synchro_bronze", col=col, parent=eng_root))

    return objs, cam_pivots


def build_engine_internals(root_parent):
    """Собирает все внутренности продольного 90° V8 M62B44, возвращает (objs, crank_piv, cam_pivots)."""
    col = get_or_create_collection("07_Engine_V8_M62B44_Internals")
    eng_root = make_empty("Engine_V8_M62B44_Root", (0, 0, 0), col=col, parent=root_parent, size=0.10)
    objs = []
    o1, y_mains = _build_v8_aluminum_block_and_oilpan(col, eng_root)
    o2, crank_piv = _build_v8_crank_8rods_8pistons(col, eng_root, y_mains)
    o3, cam_pivots = _build_v8_dual_16v_heads_4cams_chains(col, eng_root, y_mains)
    objs.extend(o1 + o2 + o3)
    return objs, crank_piv, cam_pivots
