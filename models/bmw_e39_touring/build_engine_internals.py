# -*- coding: utf-8 -*-
"""
Детальное моделирование внутренностей продольного рядного 6-цилиндрового турбодизеля
BMW M57D30 (2926 см³, 193 л.с., 410 Н·м, Common Rail, порядок работы 1-5-3-6-2-4):
- Чугунный блок цилиндров R6 вдоль оси Y с 6 расточенными гильзами Ø84.0 мм (шаг 91.0 мм),
  7 коренными бугелями на 14 болтах, фланцем колокола КПП и алюминиевым поддоном с рёбрами;
- Длинный 6-коленный стальной коленвал (7 коренных шеек, 6 шатунных шеек через 120°,
  12 каплевидных противовесов, вращается драйвером engine_crank_deg!);
- 6 кованых шатунов с крышками и болтами + 6 алюминиевых дизельных поршней с омега-камерой
  сгорания, 3 поршневыми кольцами и поршневыми пальцами;
- Алюминиевая 24-клапанная ГБЦ DOHC с 2 верхними распредвалами, 24 клапанами и пружинами;
- Топливная система Bosch Common Rail: 6 центральных электромагнитных форсунок,
  толстостенная стальная рампа Common Rail с датчиком давления и 6 трубками ВД + 6 свечей накаливания!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    make_coil_spring,
)


def _build_m57_r6_block_and_sump(col, eng_root):
    """Чугунный блок цилиндров R6 M57D30 (6 гильз Ø84 мм, 7 коренных опор, поддон и маслонасос)."""
    objs = []
    zc = S.Z_CRANK
    y_rear = S.Y_BLOCK_REAR
    y_front = S.Y_BLOCK_FRONT
    blk_len = y_front - y_rear
    y_mid = 0.5 * (y_rear + y_front)

    # 1. Шесть расточенных гильз цилиндров Ø84.0 мм вдоль оси Y!
    r_bore = S.ENG_BORE * 0.5
    r_wall = r_bore + 0.0045
    cyl_h = S.ENG_BLOCK_HEIGHT - 0.066
    z_cyl_mid = zc + 0.066 + cyl_h * 0.5
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_hollow_cylinder(
            f"Engine_CylinderBore_{idx+1}", r_outer=r_wall, r_inner=r_bore,
            depth=cyl_h, segments=32, axis="Z", location=(0.0, yc, z_cyl_mid),
            mat_name="machined_steel", col=col, parent=eng_root
        ))

    # 2. Внешние чугунные стенки блока (отдельные L/R/Front для чистого учебного разреза!)
    w_blk = 0.204
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Engine_Block_Wall_{tag}", size=(0.018, blk_len, S.ENG_BLOCK_HEIGHT - 0.010),
                             location=(side * (w_blk * 0.5 - 0.009), y_mid, zc + S.ENG_BLOCK_HEIGHT * 0.5),
                             bevel=0.003, mat_name="cast_iron_block", col=col, parent=eng_root))
        for idx, yc in enumerate(S.Y_CYLS):
            objs.append(make_cylinder(f"Engine_Block_FreezePlug_{tag}_{idx+1}", radius=0.016, depth=0.006,
                                      segments=18, axis="X", location=(side * (w_blk * 0.5 + 0.002), yc, zc + 0.145),
                                      mat_name="machined_steel", col=col, parent=eng_root))
        objs.append(make_box(f"Engine_Block_Skirt_{tag}", size=(0.022, blk_len, 0.068),
                             location=(side * 0.106, y_mid, zc - 0.022), bevel=0.004,
                             mat_name="cast_iron_block", col=col, parent=eng_root))

    objs.append(make_box("Engine_Block_FrontWall", size=(w_blk, 0.016, S.ENG_BLOCK_HEIGHT + 0.04),
                         location=(0.0, y_front - 0.008, zc + S.ENG_BLOCK_HEIGHT * 0.5 - 0.018),
                         bevel=0.003, mat_name="cast_iron_block", col=col, parent=eng_root))
    objs.append(make_hollow_cylinder("Engine_Block_BellhousingFlange", r_outer=0.174, r_inner=0.056,
                                     depth=0.022, segments=28, axis="Y",
                                     location=(0.0, y_rear + 0.011, zc + 0.015),
                                     mat_name="cast_iron_block", col=col, parent=eng_root))

    # 3. СЕМЬ коренных опор (бугелей) длинного 6-цилиндрового коленвала BMW R6!
    y_mains = [S.Y_CYLS[0] + S.ENG_CYL_PITCH * 0.5]
    for i in range(5):
        y_mains.append(0.5 * (S.Y_CYLS[i] + S.Y_CYLS[i + 1]))
    y_mains.append(S.Y_CYLS[-1] - S.ENG_CYL_PITCH * 0.5)

    for i, ym in enumerate(y_mains):
        objs.append(make_box(f"Engine_MainBearing_Web_{i+1}", size=(0.184, 0.020, 0.064),
                             location=(0.0, ym, zc + 0.032), bevel=0.003,
                             mat_name="cast_iron_block", col=col, parent=eng_root))
        objs.append(make_box(f"Engine_MainBearing_Cap_{i+1}", size=(0.118, 0.020, 0.036),
                             location=(0.0, ym, zc - 0.034), bevel=0.004,
                             mat_name="forged_steel", col=col, parent=eng_root))
        for bx in [-0.044, 0.044]:
            objs.append(make_cylinder(f"Engine_MainCap_Bolt_{i+1}_{'L' if bx<0 else 'R'}",
                                      radius=0.0055, depth=0.046, segments=6, axis="Z",
                                      location=(bx, ym, zc - 0.042),
                                      mat_name="machined_steel", col=col, parent=eng_root))

    # 4. Длинный алюминиевый поддон картера M57 с глубокой ванной за передней балкой и рёбрами!
    objs.append(make_box("Engine_OilPan_UpperSkirt", size=(0.232, blk_len + 0.016, 0.062),
                         location=(0.0, y_mid, zc - 0.086), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_box("Engine_OilPan_DeepSump", size=(0.222, 0.285, 0.068),
                         location=(0.0, y_rear + 0.165, zc - 0.132), bevel=0.016,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    for kr in range(5):
        objs.append(make_box(f"Engine_OilPan_Fin_{kr+1}", size=(0.008, 0.245, 0.010),
                             location=(-0.072 + kr * 0.036, y_rear + 0.165, zc - 0.168),
                             bevel=0.002, mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_cylinder("Engine_OilPan_DrainPlug", radius=0.011, depth=0.014, segments=6,
                              axis="Y", location=(0.048, y_rear + 0.022, zc - 0.148),
                              mat_name="forged_steel", col=col, parent=eng_root))
    objs.append(make_box("Engine_OilPump_Housing", size=(0.090, 0.068, 0.056),
                         location=(0.015, S.Y_CYLS[0] - 0.02, zc - 0.092), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_tube_along_points(
        "Engine_OilPickup_Tube",
        [(0.015, S.Y_CYLS[0] - 0.03, zc - 0.110), (0.010, y_mid - 0.06, zc - 0.135), (0.0, y_rear + 0.16, zc - 0.150)],
        radius=0.010, segments=10, samples=12, mat_name="trim_black_matte", col=col, parent=eng_root
    ))
    objs.append(make_cylinder("Engine_OilPickup_Strainer", radius=0.038, depth=0.018, segments=20,
                              axis="Z", location=(0.0, y_rear + 0.16, zc - 0.156),
                              mat_name="machined_steel", col=col, parent=eng_root))

    return objs, y_mains


def _build_m57_r6_crank_rods_pistons(col, eng_root, y_mains):
    """
    Длинный 6-коленный коленвал M57D30 (7 коренных шеек, 6 шатунных шеек через 120° по порядку 1-5-3-6-2-4,
    12 кованых противовесов!), 6 кованых шатунов и 6 алюминиевых поршней Ø84 мм с омега-камерой сгорания!
    """
    objs = []
    zc = S.Z_CRANK
    crank_r = S.ENG_CRANK_R   # 44.0 мм
    rod_l = S.ENG_ROD_LEN     # 138.0 мм
    bore_r = S.ENG_BORE * 0.5 - 0.0005  # 41.5 мм

    crank_piv = make_empty("Crankshaft_Pivot", location=(0.0, 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR), zc),
                           col=col, parent=eng_root, size=0.08)
    cpv = Vector(crank_piv.location)

    # 1. Семь коренных шеек Ø56 мм + передний хвостовик под звёздочку цепи ГРМ + задний фланец маховика
    for i, ym in enumerate(y_mains):
        objs.append(make_cylinder(f"Crank_MainJournal_{i+1}", radius=0.028, depth=0.024, segments=22,
                                  axis="Y", location=Vector((0.0, ym, zc)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))
    objs.append(make_cylinder("Crank_FrontSnout", radius=0.020, depth=0.082, segments=22,
                              axis="Y", location=Vector((0.0, S.Y_BLOCK_FRONT + 0.028, zc)) - cpv,
                              mat_name="machined_steel", col=col, parent=crank_piv))
    objs.append(make_cylinder("Crank_RearFlange", radius=0.046, depth=0.018, segments=28,
                              axis="Y", location=Vector((0.0, S.Y_BLOCK_REAR - 0.007, zc)) - cpv,
                              mat_name="forged_steel", col=col, parent=crank_piv))
    objs.append(make_hollow_cylinder("Crank_TriggerWheel_60_2", r_outer=0.058, r_inner=0.040,
                                     depth=0.005, segments=48, axis="Y",
                                     location=Vector((0.0, S.Y_BLOCK_REAR + 0.014, zc)) - cpv,
                                     mat_name="forged_steel", col=col, parent=crank_piv))

    # Идеально сбалансированные фазы рядной шестёрки BMW (порядок работы 1-5-3-6-2-4 -> 0°, 240°, 120°, 120°, 240°, 0°!)
    base_deg = 25.0
    phases_deg = [base_deg, base_deg + 240.0, base_deg + 120.0, base_deg + 120.0, base_deg + 240.0, base_deg]

    for idx, (yc, ph_deg) in enumerate(zip(S.Y_CYLS, phases_deg)):
        ang = math.radians(ph_deg)
        px = crank_r * math.sin(ang)
        pz = zc + crank_r * math.cos(ang)

        # Шатунная шейка
        objs.append(make_cylinder(f"Crank_Pin_{idx+1}", radius=0.024, depth=0.026, segments=22,
                                  axis="Y", location=Vector((px, yc, pz)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))

        # 2 кованые каплевидные щеки-противовесы на каждый из 6 цилиндров (всего 12 противовесов!)
        for dy_w, wtag in [(-0.023, "R"), (0.023, "F")]:
            bm_cw = bmesh.new()
            pts_2d = []
            for k in range(11):
                a_s = -math.pi * 0.52 + math.pi * 1.04 * k / 10.0
                pts_2d.append((0.064 * math.sin(a_s), -0.012 - 0.062 * math.cos(a_s)))
            for k in range(9):
                a_s = math.pi * 0.5 - math.pi * k / 8.0
                pts_2d.append((0.028 * math.sin(a_s), 0.042 + 0.024 * math.cos(a_s)))
            ca, sa = math.cos(ang), math.sin(ang)
            v_front, v_back = [], []
            for (u_l, v_l) in pts_2d:
                wx = u_l * ca + v_l * sa
                wz = zc - u_l * sa + v_l * ca
                v_front.append(bm_cw.verts.new(Vector((wx, yc + dy_w + 0.0065, wz)) - cpv))
                v_back.append(bm_cw.verts.new(Vector((wx, yc + dy_w - 0.0065, wz)) - cpv))
            bm_cw.faces.new(v_front)
            bm_cw.faces.new(list(reversed(v_back)))
            n_pts_cw = len(pts_2d)
            for k in range(n_pts_cw):
                k2 = (k + 1) % n_pts_cw
                bm_cw.faces.new((v_front[k], v_back[k], v_back[k2], v_front[k2]))
            bmesh.ops.bevel(bm_cw, geom=list(bm_cw.edges), offset=0.002, segments=2, affect="EDGES", clamp_overlap=True)
            objs.append(create_mesh_object(f"Crank_Counterweight_{idx+1}_{wtag}", bm_cw,
                                           mat_name="forged_steel", col=col, parent=crank_piv,
                                           smooth=True, edge_split_deg=38.0))

        # Кинематика 6 шатунов и 6 поршней
        z_pin = pz + math.sqrt(max(1e-6, rod_l * rod_l - px * px))
        rod_ang = math.atan2(px, z_pin - pz)

        objs.append(make_hollow_cylinder(f"ConRod_BigEnd_{idx+1}", r_outer=0.032, r_inner=0.0244,
                                         depth=0.022, segments=22, axis="Y",
                                         location=(px, yc, pz), mat_name="forged_steel",
                                         col=col, parent=eng_root))
        for side_b, btag in [(-1, "L"), (1, "R")]:
            bx = px + side_b * 0.031 * math.cos(rod_ang)
            bz = pz - side_b * 0.031 * math.sin(rod_ang)
            objs.append(make_cylinder(f"ConRod_Bolt_{idx+1}_{btag}", radius=0.004, depth=0.032,
                                      segments=8, axis="Z", location=(bx, yc, bz),
                                      rotation=(0.0, -rod_ang, 0.0), mat_name="machined_steel",
                                      col=col, parent=eng_root))
        objs.append(make_box(f"ConRod_Beam_{idx+1}", size=(0.018, 0.015, rod_l - 0.044),
                             location=(0.5 * px, yc, 0.5 * (pz + z_pin)), rotation=(0.0, -rod_ang, 0.0),
                             bevel=0.003, mat_name="forged_steel", col=col, parent=eng_root))
        objs.append(make_hollow_cylinder(f"ConRod_SmallEnd_{idx+1}", r_outer=0.019, r_inner=0.0132,
                                         depth=0.022, segments=20, axis="Y",
                                         location=(0.0, yc, z_pin), mat_name="forged_steel",
                                         col=col, parent=eng_root))

        # Дизельный поршень M57 Ø84.0 мм с омега-камерой сгорания и 3 кольцами!
        piston_h = 0.066
        z_crown = z_pin + 0.042
        bm_p = bmesh.new()
        n_seg = 28
        p_prof = [
            (0.000,   z_crown - 0.010), (0.011, z_crown - 0.015), (0.024, z_crown - 0.014),
            (0.022,   z_crown),         (bore_r, z_crown),        (bore_r, z_crown - 0.008),
            (bore_r - 0.003, z_crown - 0.010), (bore_r, z_crown - 0.012),
            (bore_r, z_crown - 0.017),  (bore_r - 0.003, z_crown - 0.019),
            (bore_r, z_crown - 0.021),  (bore_r, z_crown - 0.026),
            (bore_r - 0.003, z_crown - 0.029), (bore_r, z_crown - 0.032),
            (bore_r, z_crown - piston_h), (bore_r - 0.006, z_crown - piston_h),
            (bore_r - 0.008, z_crown - 0.025), (0.000, z_crown - 0.022),
        ]
        rings_p = []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            ca, sa = math.cos(a), math.sin(a)
            rings_p.append([bm_p.verts.new((pr * ca, yc + pr * sa, pz_p)) for (pr, pz_p) in p_prof])
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            for j in range(len(p_prof) - 1):
                v0, v1, v2, v3 = rings_p[k][j], rings_p[k2][j], rings_p[k2][j + 1], rings_p[k][j + 1]
                if (v0.co - v1.co).length > 1e-6 or (v2.co - v3.co).length > 1e-6:
                    try:
                        bm_p.faces.new((v0, v1, v2, v3))
                    except ValueError:
                        pass
        objs.append(create_mesh_object(f"Piston_{idx+1}", bm_p, mat_name="machined_aluminum",
                                       col=col, parent=eng_root, smooth=True, edge_split_deg=35.0))
        for r_i, (dz_r, r_th, r_mat) in enumerate([(0.010, 0.0018, "forged_steel"), (0.019, 0.0020, "forged_steel"), (0.0285, 0.0030, "chrome")]):
            objs.append(make_hollow_cylinder(f"Piston_{idx+1}_Ring_{r_i+1}", r_outer=bore_r + 0.0005,
                                             r_inner=bore_r - 0.0026, depth=r_th, segments=28,
                                             axis="Z", location=(0.0, yc, z_crown - dz_r),
                                             mat_name=r_mat, col=col, parent=eng_root))
        objs.append(make_hollow_cylinder(f"Piston_{idx+1}_WristPin", r_outer=0.013, r_inner=0.0075,
                                         depth=0.070, segments=18, axis="Y",
                                         location=(0.0, yc, z_pin), mat_name="machined_steel",
                                         col=col, parent=eng_root))

    return objs, crank_piv


def _build_m57_24v_head_and_common_rail(col, eng_root, y_mains):
    """
    Алюминиевая 24-клапанная ГБЦ DOHC BMW M57D30:
    - Прокладка MLS, основание и стенки ГБЦ;
    - 24 клапана (по 2 впускных слева + 2 выпускных справа на каждый из 6 цилиндров!) с пружинами;
    - 2 верхних распредвала DOHC (Intake -X, Exhaust +X) с 24 кулачками;
    - 6 центральных форсунок Bosch Common Rail + ТОПЛИВНАЯ РАМПА COMMON RAIL с датчиком давления
      и 6 стальными трубками высокого давления + 6 свечей накаливания!
    """
    objs = []
    z_deck = S.Z_CRANK + S.ENG_BLOCK_HEIGHT  # 0.558 м
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)

    objs.append(make_box("Engine_HeadGasket_MLS", size=(0.208, blk_len + 0.004, 0.003),
                         location=(0.0, y_mid, z_deck + 0.0015),
                         mat_name="forged_steel", col=col, parent=eng_root))

    z_head_bot = z_deck + 0.003
    head_h = 0.130  # верх ГБЦ на Z = 0.691 м (идеальный запас под капотом BMW E39!)
    objs.append(make_box("Engine_CylinderHead_BasePlate", size=(0.214, blk_len, 0.038),
                         location=(0.0, y_mid, z_head_bot + 0.019), bevel=0.004,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Engine_CylinderHead_SideWall_{tag}", size=(0.022, blk_len, head_h - 0.036),
                             location=(side * 0.098, y_mid, z_head_bot + 0.036 + (head_h - 0.036) * 0.5),
                             bevel=0.004, mat_name="cast_aluminum", col=col, parent=eng_root))
    for y_end, etag in [(S.Y_BLOCK_FRONT - 0.012, "Front"), (S.Y_BLOCK_REAR + 0.012, "Rear")]:
        objs.append(make_box(f"Engine_CylinderHead_EndWall_{etag}", size=(0.214, 0.024, head_h - 0.036),
                             location=(0.0, y_end, z_head_bot + 0.036 + (head_h - 0.036) * 0.5),
                             bevel=0.004, mat_name="cast_aluminum", col=col, parent=eng_root))

    # 24 клапана (по 4 на цилиндр: 2 впускных на x=-0.036, 2 выпускных на x=+0.036!) + пружины!
    z_cam = z_head_bot + 0.114  # 0.675 м
    for idx, yc in enumerate(S.Y_CYLS):
        for xv, vside, r_h in [(-0.038, "In", 0.0138), (0.038, "Ex", 0.0128)]:
            for dy_v, vnum in [(-0.018, "1"), (0.018, "2")]:
                yv = yc + dy_v
                objs.append(make_cylinder(f"Valve_{idx+1}_{vside}{vnum}_Head", radius=r_h, r_top=0.0035,
                                          depth=0.005, segments=16, axis="Z",
                                          location=(xv, yv, z_head_bot + 0.002),
                                          mat_name="machined_steel", col=col, parent=eng_root))
                objs.append(make_cylinder(f"Valve_{idx+1}_{vside}{vnum}_Stem", radius=0.003, depth=0.086,
                                          segments=10, axis="Z", location=(xv, yv, z_head_bot + 0.046),
                                          mat_name="machined_steel", col=col, parent=eng_root))
                objs.append(make_coil_spring(f"Valve_{idx+1}_{vside}{vnum}_Spring", radius=0.010, wire_radius=0.0018,
                                             height=0.036, turns=5.0, segs_per_turn=12, wire_segs=6,
                                             location=(xv, yv, z_head_bot + 0.060),
                                             mat_name="forged_steel", col=col, parent=eng_root))

    # ДВА ВЕРХНИХ РАСПРЕДВАЛА DOHC (Intake слева -0.044, Exhaust справа +0.044!) + 24 кулачка
    for xc, ctag in [(-0.044, "Intake"), (0.044, "Exhaust")]:
        objs.append(make_cylinder(f"Camshaft_{ctag}_Main", radius=0.012, depth=blk_len + 0.045, segments=20,
                                  axis="Y", location=(xc, y_mid + 0.012, z_cam),
                                  mat_name="machined_steel", col=col, parent=eng_root))
        for i, ym in enumerate(y_mains):
            objs.append(make_box(f"CamBearingCap_{ctag}_{i+1}", size=(0.036, 0.016, 0.022),
                                 location=(xc, ym, z_cam + 0.008), bevel=0.003,
                                 mat_name="cast_aluminum", col=col, parent=eng_root))
        for idx, yc in enumerate(S.Y_CYLS):
            for dy_v, vnum in [(-0.018, "1"), (0.018, "2")]:
                a_lobe = math.radians(idx * 60.0 + (0.0 if ctag == "Intake" else 110.0))
                objs.append(make_cylinder(f"CamLobe_{ctag}_{idx+1}_{vnum}", radius=0.016, depth=0.011,
                                          segments=16, axis="Y",
                                          location=(xc + 0.006 * math.sin(a_lobe), yc + dy_v, z_cam + 0.006 * math.cos(a_lobe)),
                                          mat_name="machined_steel", col=col, parent=eng_root))

    # ШЕСТЬ ФОРСУНОК BOSCH COMMON RAIL (строго вертикально по центру X=0 каждого цилиндра!)
    # + ТОПЛИВНАЯ РАМПА COMMON RAIL (1350 бар) с 6 стальными трубками высокого давления!
    x_rail = -0.108
    z_rail = z_head_bot + 0.140
    objs.append(make_cylinder("CommonRail_HighPressure_Gallery", radius=0.014, depth=blk_len - 0.03,
                              segments=20, axis="Y", location=(x_rail, y_mid, z_rail), bevel=0.004,
                              mat_name="machined_steel", col=col, parent=eng_root))
    # Регулятор давления (задний торец) и датчик давления топлива (передний торец рампы Common Rail)
    objs.append(make_cylinder("CommonRail_PressureRegulator", radius=0.016, depth=0.048, segments=16,
                              axis="Y", location=(x_rail, S.Y_BLOCK_REAR + 0.005, z_rail),
                              mat_name="forged_steel", col=col, parent=eng_root))
    objs.append(make_cylinder("CommonRail_PressureSensor", radius=0.012, depth=0.040, segments=16,
                              axis="Y", location=(x_rail, S.Y_BLOCK_FRONT - 0.005, z_rail),
                              mat_name="synchro_bronze", col=col, parent=eng_root))

    for idx, yc in enumerate(S.Y_CYLS):
        # Медная шайба + корпус форсунки + соленоидная головка сверху
        objs.append(make_cylinder(f"CR_Injector_{idx+1}_CopperWasher", radius=0.008, depth=0.003,
                                  segments=14, axis="Z", location=(0.0, yc, z_head_bot + 0.004),
                                  mat_name="copper", col=col, parent=eng_root))
        objs.append(make_cylinder(f"CR_Injector_{idx+1}_Body", radius=0.010, depth=0.142,
                                  segments=18, axis="Z", location=(0.0, yc, z_head_bot + 0.076),
                                  mat_name="forged_steel", col=col, parent=eng_root))
        objs.append(make_cylinder(f"CR_Injector_{idx+1}_SolenoidHead", radius=0.014, depth=0.032,
                                  segments=18, axis="Z", location=(0.0, yc, z_head_bot + 0.156),
                                  bevel=0.003, mat_name="trim_black_matte", col=col, parent=eng_root))
        # Изогнутая стальная трубка высокого давления (1350 бар) от рампы к форсунке!
        objs.append(make_tube_along_points(
            f"CR_HighPressure_Pipe_{idx+1}",
            [(x_rail + 0.008, yc, z_rail + 0.008),
             (x_rail * 0.5, yc + 0.006, z_rail + 0.032),
             (-0.010, yc, z_head_bot + 0.152)],
            radius=0.0036, segments=8, samples=10, mat_name="machined_steel", col=col, parent=eng_root
        ))
        # Свеча накаливания слева под углом в камеру сгорания
        objs.append(make_cylinder(f"GlowPlug_{idx+1}", radius=0.0042, depth=0.092, segments=10,
                                  axis="Z", location=(-0.068, yc + 0.022, z_head_bot + 0.044),
                                  rotation=(0.0, 0.55, 0.0), mat_name="machined_steel", col=col, parent=eng_root))

    return objs


def build_engine_internals(root_parent):
    """Собирает все внутренности продольной рядной шестёрки BMW M57D30 (3.0d Common Rail)."""
    col = get_or_create_collection("06_Engine_M57D30_R6_Internals")
    eng_root = make_empty("Engine_M57D30_Root", location=(0.0, 0.0, 0.0), col=col, parent=root_parent, size=0.06)
    _, y_mains = _build_m57_r6_block_and_sump(col, eng_root)
    _, crank_piv = _build_m57_r6_crank_rods_pistons(col, eng_root, y_mains)
    _build_m57_24v_head_and_common_rail(col, eng_root, y_mains)
    return eng_root, crank_piv
