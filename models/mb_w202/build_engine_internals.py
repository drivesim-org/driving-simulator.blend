# -*- coding: utf-8 -*-
"""
Детальное моделирование внутренностей продольного турбодизеля
Mercedes-Benz OM 611 (C 220 CDI, 2151 см³, 125 л.с., R4 16V DOHC Common Rail):
- Чугунный блок цилиндров вдоль оси Y с 4 расточенными гильзами (Ø88.0 x 88.4 мм, шаг 97.0 мм),
  5 коренными бугелями с 10 болтами, фланцем КПП 717.4, алюминиевым поддоном с рёбрами охлаждения,
  маслонасосом и маслоприёмником;
- Кованый коленвал (5 коренных шеек, 4 шатунные шейки 0°-180°-180°-0°, 8 секторных противовесов,
  драйвер вращения engine_crank_deg вокруг оси Y!);
- 4 кованых шатуна + 4 литых алюминиевых поршня Ø88 мм с дизельной омега-камерой сгорания,
  3 поршневыми кольцами и полыми пальцами;
- Алюминиевая 16-клапанная ГБЦ DOHC с прокладкой MLS:
  * 16 клапанов (8 впускных + 8 выпускных — по 4 на цилиндр!) с пружинами и гидрокомпенсаторами;
  * ДВА верхних распредвала DOHC (впускной -X и выпускной +X) с 8 кулачками на каждом и 5 крышками опор;
  * 4 электромагнитные форсунки Bosch Common Rail строго по центру между распредвалами;
  * Топливная рампа высокого давления Common Rail (1350 бар) с 4 стальными трубками к форсункам и
    ТНВД Bosch CP1 спереди на ГБЦ + 4 свечи накаливания!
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


def _build_om611_block_and_sump(col, eng_root):
    """Чугунный блок цилиндров OM 611 R4 вдоль оси Y с 4 гильзами Ø88 мм, 5 бугелями и поддоном."""
    objs = []
    zc = S.Z_CRANK            # 0.342 м
    y_rear = S.Y_BLOCK_REAR   # 1.145 м
    y_front = S.Y_BLOCK_FRONT # 1.590 м
    blk_len = y_front - y_rear
    y_mid = 0.5 * (y_rear + y_front)

    # 1. Четыре толстостенные расточенные гильзы цилиндров (внутри видны поршни на разрезе!)
    r_bore = S.ENG_BORE / 2.0  # 0.044 м
    r_wall = r_bore + 0.0042
    cyl_h = S.ENG_BLOCK_HEIGHT - 0.066
    z_cyl_mid = zc + 0.066 + cyl_h / 2.0
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_hollow_cylinder(
            f"Engine_CylinderBore_{idx+1}", r_outer=r_wall, r_inner=r_bore,
            depth=cyl_h, segments=36, axis="Z", location=(0.0, yc, z_cyl_mid),
            mat_name="machined_steel", col=col, parent=eng_root
        ))

    # 2. Разделённые стенки блока (левая стенка скрывается на 15_engine_cutaway.jpg!)
    w_blk = 0.206
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Engine_Block_Wall_{tag}", size=(0.018, blk_len, S.ENG_BLOCK_HEIGHT - 0.010),
                             location=(side * (w_blk / 2.0 - 0.009), y_mid, zc + S.ENG_BLOCK_HEIGHT / 2.0),
                             bevel=0.003, mat_name="cast_iron_block", col=col, parent=eng_root))
        for idx, yc in enumerate(S.Y_CYLS):
            objs.append(make_cylinder(f"Engine_Block_FreezePlug_{tag}_{idx+1}", radius=0.017, depth=0.006,
                                      segments=20, axis="X", location=(side * (w_blk / 2.0 + 0.002), yc, zc + 0.145),
                                      mat_name="machined_steel", col=col, parent=eng_root))
        objs.append(make_box(f"Engine_Block_Skirt_{tag}", size=(0.022, blk_len, 0.066),
                             location=(side * 0.106, y_mid, zc - 0.020), bevel=0.004,
                             mat_name="cast_iron_block", col=col, parent=eng_root))

    objs.append(make_box("Engine_Block_FrontWall", size=(w_blk, 0.016, S.ENG_BLOCK_HEIGHT + 0.036),
                         location=(0.0, y_front - 0.008, zc + S.ENG_BLOCK_HEIGHT / 2.0 - 0.016),
                         bevel=0.003, mat_name="cast_iron_block", col=col, parent=eng_root))
    objs.append(make_hollow_cylinder("Engine_Block_BellhousingFlange", r_outer=0.172, r_inner=0.056,
                                     depth=0.020, segments=28, axis="Y",
                                     location=(0.0, y_rear + 0.010, zc + 0.015),
                                     mat_name="cast_iron_block", col=col, parent=eng_root))

    # 3. Пять коренных бугелей коленвала с 10 болтами
    y_mains = [
        S.Y_CYLS[0] + S.ENG_CYL_PITCH * 0.5,
        0.5 * (S.Y_CYLS[0] + S.Y_CYLS[1]),
        0.5 * (S.Y_CYLS[1] + S.Y_CYLS[2]),
        0.5 * (S.Y_CYLS[2] + S.Y_CYLS[3]),
        S.Y_CYLS[3] - S.ENG_CYL_PITCH * 0.5,
    ]
    for i, ym in enumerate(y_mains):
        objs.append(make_box(f"Engine_MainBearing_Web_{i+1}", size=(0.184, 0.022, 0.064),
                             location=(0.0, ym, zc + 0.032), bevel=0.003,
                             mat_name="cast_iron_block", col=col, parent=eng_root))
        objs.append(make_box(f"Engine_MainBearing_Cap_{i+1}", size=(0.118, 0.022, 0.036),
                             location=(0.0, ym, zc - 0.034), bevel=0.004,
                             mat_name="forged_steel", col=col, parent=eng_root))
        for bx in [-0.044, 0.044]:
            objs.append(make_cylinder(f"Engine_MainCap_Bolt_{i+1}_{'L' if bx<0 else 'R'}",
                                      radius=0.006, depth=0.046, segments=6, axis="Z",
                                      location=(bx, ym, zc - 0.042),
                                      mat_name="machined_steel", col=col, parent=eng_root))

    # 4. Литой алюминиевый поддон картера OM 611 (заднее углубление картера для RWD за передним подрамником!)
    objs.append(make_box("Engine_OilPan_UpperSkirt", size=(0.232, blk_len + 0.012, 0.058),
                         location=(0.0, y_mid, zc - 0.084), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_box("Engine_OilPan_DeepSump", size=(0.218, 0.240, 0.066),
                         location=(0.0, y_rear + 0.140, zc - 0.132), bevel=0.016,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    for kr in range(5):
        objs.append(make_box(f"Engine_OilPan_Fin_{kr+1}", size=(0.008, 0.200, 0.010),
                             location=(-0.072 + kr * 0.036, y_rear + 0.140, zc - 0.168),
                             bevel=0.002, mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_cylinder("Engine_OilPan_DrainPlug", radius=0.010, depth=0.014, segments=6,
                              axis="Y", location=(0.045, y_rear + 0.020, zc - 0.150),
                              mat_name="forged_steel", col=col, parent=eng_root))

    # 5. Маслонасос с маслоприёмником
    objs.append(make_box("Engine_OilPump_Housing", size=(0.086, 0.060, 0.052),
                         location=(0.02, S.Y_CYLS[0] - 0.01, zc - 0.090), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_tube_along_points(
        "Engine_OilPickup_Tube",
        [(0.02, S.Y_CYLS[0] - 0.02, zc - 0.110), (0.01, y_mid - 0.04, zc - 0.142), (0.0, y_rear + 0.14, zc - 0.152)],
        radius=0.010, segments=10, samples=12, mat_name="trim_black_matte", col=col, parent=eng_root
    ))
    objs.append(make_cylinder("Engine_OilPickup_Strainer", radius=0.036, depth=0.016, segments=20,
                              axis="Z", location=(0.0, y_rear + 0.14, zc - 0.158),
                              mat_name="machined_steel", col=col, parent=eng_root))

    return objs, y_mains


def _build_crank_rods_pistons(col, eng_root, y_mains):
    """Кованый коленвал (вращается драйвером engine_crank_deg!), 4 шатуна и 4 поршня Ø88 мм OM 611."""
    objs = []
    zc = S.Z_CRANK
    crank_r = S.ENG_CRANK_R   # 44.2 мм
    rod_l = S.ENG_ROD_LEN     # 145.0 мм
    bore_r = S.ENG_BORE / 2.0 - 0.0005  # 43.5 мм

    crank_piv = make_empty("Crankshaft_Pivot", location=(0.0, 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR), zc),
                           col=col, parent=eng_root, size=0.08)
    cpv = Vector(crank_piv.location)

    for i, ym in enumerate(y_mains):
        objs.append(make_cylinder(f"Crank_MainJournal_{i+1}", radius=0.028, depth=0.024, segments=24,
                                  axis="Y", location=Vector((0.0, ym, zc)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))
    objs.append(make_cylinder("Crank_FrontSnout", radius=0.020, depth=0.072, segments=24,
                              axis="Y", location=Vector((0.0, S.Y_BLOCK_FRONT + 0.024, zc)) - cpv,
                              mat_name="machined_steel", col=col, parent=crank_piv))
    objs.append(make_cylinder("Crank_RearFlange", radius=0.045, depth=0.016, segments=28,
                              axis="Y", location=Vector((0.0, S.Y_BLOCK_REAR - 0.006, zc)) - cpv,
                              mat_name="forged_steel", col=col, parent=crank_piv))
    objs.append(make_hollow_cylinder("Crank_TriggerWheel_60_2", r_outer=0.058, r_inner=0.038,
                                     depth=0.005, segments=48, axis="Y",
                                     location=Vector((0.0, S.Y_BLOCK_REAR + 0.014, zc)) - cpv,
                                     mat_name="forged_steel", col=col, parent=crank_piv))

    base_deg = 38.0
    phases_deg = [base_deg, base_deg + 180.0, base_deg + 180.0, base_deg]
    for idx, (yc, ph_deg) in enumerate(zip(S.Y_CYLS, phases_deg)):
        ang = math.radians(ph_deg)
        px = crank_r * math.sin(ang)
        pz = zc + crank_r * math.cos(ang)

        objs.append(make_cylinder(f"Crank_Pin_{idx+1}", radius=0.0245, depth=0.028, segments=24,
                                  axis="Y", location=Vector((px, yc, pz)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))

        for dy_w, wtag in [(-0.024, "R"), (0.024, "F")]:
            bm_cw = bmesh.new()
            pts_2d = []
            for k in range(11):
                a_s = -math.pi * 0.52 + math.pi * 1.04 * k / 10.0
                pts_2d.append((0.066 * math.sin(a_s), -0.014 - 0.062 * math.cos(a_s)))
            for k in range(9):
                a_s = math.pi * 0.5 - math.pi * k / 8.0
                pts_2d.append((0.029 * math.sin(a_s), 0.042 + 0.025 * math.cos(a_s)))
            ca, sa = math.cos(ang), math.sin(ang)
            v_front, v_back = [], []
            for (u_l, v_l) in pts_2d:
                wx = u_l * ca + v_l * sa
                wz = zc - u_l * sa + v_l * ca
                v_front.append(bm_cw.verts.new(Vector((wx, yc + dy_w + 0.007, wz)) - cpv))
                v_back.append(bm_cw.verts.new(Vector((wx, yc + dy_w - 0.007, wz)) - cpv))
            bm_cw.faces.new(v_front)
            bm_cw.faces.new(list(reversed(v_back)))
            n_pts_cw = len(pts_2d)
            for k in range(n_pts_cw):
                k2 = (k + 1) % n_pts_cw
                bm_cw.faces.new((v_front[k], v_back[k], v_back[k2], v_front[k2]))
            bmesh.ops.bevel(bm_cw, geom=list(bm_cw.edges), offset=0.0025, segments=2, affect="EDGES", clamp_overlap=True)
            objs.append(create_mesh_object(f"Crank_Counterweight_{idx+1}_{wtag}", bm_cw,
                                           mat_name="forged_steel", col=col, parent=crank_piv,
                                           smooth=True, edge_split_deg=38.0))

        # Кинематика шатуна и поршня
        z_pin = pz + math.sqrt(max(1e-6, rod_l * rod_l - px * px))
        rod_ang = math.atan2(px, z_pin - pz)
        rod_mid_x = 0.5 * px
        rod_mid_z = 0.5 * (pz + z_pin)

        objs.append(make_hollow_cylinder(f"ConRod_BigEnd_{idx+1}", r_outer=0.033, r_inner=0.0248,
                                         depth=0.024, segments=24, axis="Y",
                                         location=(px, yc, pz), mat_name="forged_steel",
                                         col=col, parent=eng_root))
        for side_b, btag in [(-1, "L"), (1, "R")]:
            bx = px + side_b * 0.032 * math.cos(rod_ang)
            bz = pz - side_b * 0.032 * math.sin(rod_ang)
            objs.append(make_cylinder(f"ConRod_Bolt_{idx+1}_{btag}", radius=0.0042, depth=0.034,
                                      segments=8, axis="Z", location=(bx, yc, bz),
                                      rotation=(0.0, -rod_ang, 0.0), mat_name="machined_steel",
                                      col=col, parent=eng_root))
        objs.append(make_box(f"ConRod_Beam_{idx+1}", size=(0.018, 0.015, rod_l - 0.044),
                             location=(rod_mid_x, yc, rod_mid_z), rotation=(0.0, -rod_ang, 0.0),
                             bevel=0.003, mat_name="forged_steel", col=col, parent=eng_root))
        objs.append(make_hollow_cylinder(f"ConRod_SmallEnd_{idx+1}", r_outer=0.019, r_inner=0.0132,
                                         depth=0.022, segments=20, axis="Y",
                                         location=(0.0, yc, z_pin), mat_name="forged_steel",
                                         col=col, parent=eng_root))

        # Литой поршень OM 611 Ø88 мм с центральной дизельной омега-камерой под Common Rail форсунку!
        piston_h = 0.068
        z_crown = z_pin + 0.044
        bm_p = bmesh.new()
        n_seg = 32
        p_prof = [
            (0.000,   z_crown - 0.010),
            (0.012,   z_crown - 0.016),
            (0.024,   z_crown - 0.014),
            (0.021,   z_crown),
            (bore_r,  z_crown),
            (bore_r,  z_crown - 0.008),
            (bore_r - 0.003, z_crown - 0.010),
            (bore_r,  z_crown - 0.012),
            (bore_r,  z_crown - 0.017),
            (bore_r - 0.003, z_crown - 0.019),
            (bore_r,  z_crown - 0.021),
            (bore_r,  z_crown - 0.026),
            (bore_r - 0.003, z_crown - 0.029),
            (bore_r,  z_crown - 0.032),
            (bore_r,  z_crown - piston_h),
            (bore_r - 0.006, z_crown - piston_h),
            (bore_r - 0.008, z_crown - 0.025),
            (0.000,   z_crown - 0.022),
        ]
        rings_p = [[bm_p.verts.new((pr * math.cos(2.0 * math.pi * k / n_seg),
                                    yc + pr * math.sin(2.0 * math.pi * k / n_seg), pz_p))
                    for (pr, pz_p) in p_prof] for k in range(n_seg)]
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

        for r_i, (dz_r, r_th, r_mat) in enumerate([
            (0.010, 0.0018, "forged_steel"),
            (0.019, 0.0020, "forged_steel"),
            (0.0285, 0.0030, "chrome"),
        ]):
            objs.append(make_hollow_cylinder(f"Piston_{idx+1}_Ring_{r_i+1}", r_outer=bore_r + 0.0005,
                                             r_inner=bore_r - 0.0026, depth=r_th, segments=32,
                                             axis="Z", location=(0.0, yc, z_crown - dz_r),
                                             mat_name=r_mat, col=col, parent=eng_root))
        objs.append(make_hollow_cylinder(f"Piston_{idx+1}_WristPin", r_outer=0.013, r_inner=0.0075,
                                         depth=0.072, segments=20, axis="Y",
                                         location=(0.0, yc, z_pin), mat_name="machined_steel",
                                         col=col, parent=eng_root))

    return objs, crank_piv


def _build_om611_16v_dohc_head_and_common_rail(col, eng_root, y_mains):
    """
    Алюминиевая 16-клапанная ГБЦ DOHC OM 611 Common Rail:
    - Прокладка ГБЦ MLS + основание ГБЦ + съёмные боковые стенки;
    - 16 КЛАПАНОВ (по 2 впускных слева -X и по 2 выпускных справа +X на каждый цилиндр!) с пружинами;
    - ДВА РАСПРЕДВАЛА DOHC (впускной X=-0.044, выпускной X=+0.044) с 8 кулачками на каждом и 5 крышками опор;
    - 4 ВЕРТИКАЛЬНЫХ ЭЛЕКТРОМАГНИТНЫХ ФОРСУНКИ BOSCH COMMON RAIL строго по центру цилиндров!
    - СТАЛЬНАЯ ТОПЛИВНАЯ РАМПА ВЫСОКОГО ДАВЛЕНИЯ COMMON RAIL (1350 бар) с 4 изогнутыми стальными трубками
      и ТНВД Bosch CP1 спереди на ГБЦ + 4 свечи накаливания!
    """
    objs = []
    z_deck = S.Z_CRANK + S.ENG_BLOCK_HEIGHT  # 0.556 м
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)

    # 1. Прокладка ГБЦ (MLS) и алюминиевая ГБЦ 16V
    objs.append(make_box("Engine_HeadGasket_MLS", size=(0.214, blk_len + 0.004, 0.003),
                         location=(0.0, y_mid, z_deck + 0.0015),
                         mat_name="forged_steel", col=col, parent=eng_root))

    z_head_bot = z_deck + 0.003
    head_h = 0.130
    objs.append(make_box("Engine_CylinderHead_BasePlate", size=(0.220, blk_len, 0.040),
                         location=(0.0, y_mid, z_head_bot + 0.020), bevel=0.004,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Engine_CylinderHead_SideWall_{tag}", size=(0.022, blk_len, head_h - 0.038),
                             location=(side * 0.100, y_mid, z_head_bot + 0.038 + (head_h - 0.038) / 2.0),
                             bevel=0.004, mat_name="cast_aluminum", col=col, parent=eng_root))
    for y_end, etag in [(S.Y_BLOCK_FRONT - 0.012, "Front"), (S.Y_BLOCK_REAR + 0.012, "Rear")]:
        objs.append(make_box(f"Engine_CylinderHead_EndWall_{etag}", size=(0.220, 0.022, head_h - 0.038),
                             location=(0.0, y_end, z_head_bot + 0.038 + (head_h - 0.038) / 2.0),
                             bevel=0.004, mat_name="cast_aluminum", col=col, parent=eng_root))

    for i, ym in enumerate(y_mains):
        for bx in [-0.076, 0.076]:
            objs.append(make_cylinder(f"Engine_HeadBolt_{i+1}_{'L' if bx<0 else 'R'}",
                                      radius=0.007, depth=0.024, segments=12, axis="Z",
                                      location=(bx, ym, z_head_bot + 0.052),
                                      mat_name="forged_steel", col=col, parent=eng_root))

    # 2. ШЕСТНАДЦАТЬ КЛАПАНОВ (4 на цилиндр: 2 впускных слева -X + 2 выпускных справа +X!) с пружинами!
    z_cam = z_head_bot + 0.114  # 0.673 м
    for idx, yc in enumerate(S.Y_CYLS):
        for side_v, vtag, r_hd in [(-1, "Intake", 0.0145), (1, "Exhaust", 0.0132)]:
            xv = side_v * 0.036
            for vi, dy_v in enumerate([-0.021, 0.021]):
                yv = yc + dy_v
                objs.append(make_cylinder(f"Valve_{idx+1}_{vtag}_{vi+1}_Head", radius=r_hd, r_top=0.0036,
                                          depth=0.005, segments=18, axis="Z",
                                          location=(xv * 0.72, yv, z_head_bot + 0.002),
                                          rotation=(0.0, -side_v * 0.12, 0.0),
                                          mat_name="machined_steel", col=col, parent=eng_root))
                objs.append(make_cylinder(f"Valve_{idx+1}_{vtag}_{vi+1}_Stem", radius=0.0030, depth=0.086,
                                          segments=10, axis="Z", location=(xv, yv, z_head_bot + 0.046),
                                          rotation=(0.0, -side_v * 0.12, 0.0),
                                          mat_name="machined_steel", col=col, parent=eng_root))
                objs.append(make_coil_spring(f"Valve_{idx+1}_{vtag}_{vi+1}_Spring", radius=0.010, wire_radius=0.0018,
                                             height=0.036, turns=5.0, segs_per_turn=12, wire_segs=6,
                                             location=(xv, yv, z_head_bot + 0.062),
                                             rotation=(0.0, -side_v * 0.12, 0.0),
                                             mat_name="forged_steel", col=col, parent=eng_root))
                objs.append(make_cylinder(f"Valve_{idx+1}_{vtag}_{vi+1}_Lifter", radius=0.0135, depth=0.018,
                                          segments=16, axis="Z", location=(xv + side_v * 0.006, yv, z_head_bot + 0.092),
                                          bevel=0.002, mat_name="forged_steel", col=col, parent=eng_root))

    # 3. ДВА ВЕРХНИХ РАСПРЕДВАЛА DOHC (впускной X=-0.044 и выпускной X=+0.044!) + 8 кулачков на каждом!
    cam_pivs = []
    cam_phases = [0.0, 270.0, 90.0, 180.0]
    for side_c, c_nm in [(-1, "Intake"), (1, "Exhaust")]:
        xc = side_c * 0.044
        cp = make_empty(f"Camshaft_{c_nm}_Pivot", location=(xc, y_mid, z_cam), col=col, parent=eng_root, size=0.05)
        cpv = Vector(cp.location)
        cam_pivs.append(cp)
        objs.append(make_cylinder(f"Camshaft_{c_nm}_Shaft", radius=0.012, depth=blk_len + 0.056, segments=22,
                                  axis="Y", location=Vector((xc, y_mid + 0.010, z_cam)) - cpv,
                                  mat_name="machined_steel", col=col, parent=cp))
        for i, ym in enumerate(y_mains):
            objs.append(make_box(f"Camshaft_{c_nm}_Cap_{i+1}", size=(0.044, 0.016, 0.022),
                                 location=(xc, ym, z_cam + 0.008), bevel=0.003,
                                 mat_name="cast_aluminum", col=col, parent=eng_root))
        for idx, (yc, cph) in enumerate(zip(S.Y_CYLS, cam_phases)):
            for vi, dy_v in enumerate([-0.021, 0.021]):
                ang = math.radians(cph + (0.0 if side_c < 0 else 195.0))
                objs.append(make_cylinder(f"CamLobe_{c_nm}_{idx+1}_{vi+1}_Base", radius=0.016, depth=0.011,
                                          segments=18, axis="Y",
                                          location=Vector((xc, yc + dy_v, z_cam)) - cpv,
                                          mat_name="machined_steel", col=col, parent=cp))
                objs.append(make_cylinder(f"CamLobe_{c_nm}_{idx+1}_{vi+1}_Nose", radius=0.010, depth=0.010,
                                          segments=14, axis="Y",
                                          location=Vector((xc + 0.010 * math.sin(ang), yc + dy_v, z_cam + 0.010 * math.cos(ang))) - cpv,
                                          mat_name="machined_steel", col=col, parent=cp))

    # 4. ЧЕТЫРЕ ЭЛЕКТРОМАГНИТНЫХ ФОРСУНКИ BOSCH COMMON RAIL (строго по центру X=0 между 2 распредвалами!)
    #    + ТОПЛИВНАЯ РАМПА ВЫСОКОГО ДАВЛЕНИЯ COMMON RAIL (1350 бар) + 4 СТАЛЬНЫЕ ТРУБКИ + ТНВД BOSCH CP1!
    x_rail = -0.125
    z_rail = z_head_bot + 0.118
    # Стальная кованая топливная рампа высокого давления Common Rail вдоль левого борта ГБЦ!
    objs.append(make_cylinder("CommonRail_HighPressure_Pipe", radius=0.014, depth=blk_len - 0.03, segments=22,
                              axis="Y", location=(x_rail, y_mid, z_rail), bevel=0.004,
                              mat_name="machined_steel", col=col, parent=eng_root))
    # Датчик давления топлива спереди и регулятор давления (DRV) сзади рампы
    objs.append(make_cylinder("CommonRail_PressureSensor_Front", radius=0.011, depth=0.042, segments=14,
                              axis="Y", location=(x_rail, S.Y_BLOCK_FRONT + 0.005, z_rail),
                              mat_name="forged_steel", col=col, parent=eng_root))
    objs.append(make_cylinder("CommonRail_Regulator_Rear", radius=0.014, depth=0.052, segments=16,
                              axis="Y", location=(x_rail, S.Y_BLOCK_REAR - 0.006, z_rail),
                              mat_name="trim_black_matte", col=col, parent=eng_root))
    for yr_b in [S.Y_CYLS[0] - 0.02, S.Y_CYLS[3] + 0.02]:
        objs.append(make_box(f"CommonRail_Bracket_{int(yr_b*100)}", size=(0.042, 0.022, 0.024),
                             location=(x_rail + 0.020, yr_b, z_rail - 0.012), bevel=0.003,
                             mat_name="cast_aluminum", col=col, parent=eng_root))

    # ТНВД Bosch CP1 (3-плунжерный насос высокого давления Common Rail спереди на ГБЦ, приводится от впускного РВ!)
    y_cp1 = S.Y_BLOCK_FRONT + 0.046
    objs.append(make_cylinder("CommonRail_HPFP_BoschCP1_Body", radius=0.042, depth=0.072, segments=22,
                              axis="Y", location=(-0.044, y_cp1, z_cam - 0.010), bevel=0.006,
                              mat_name="cast_aluminum", col=col, parent=eng_root))
    for k_pl in range(3):
        a_pl = math.radians(30.0 + k_pl * 120.0)
        objs.append(make_box(f"CommonRail_HPFP_PlungerHead_{k_pl+1}", size=(0.034, 0.036, 0.034),
                             location=(-0.044 + 0.042 * math.cos(a_pl), y_cp1, z_cam - 0.010 + 0.042 * math.sin(a_pl)),
                             rotation=(0.0, a_pl, 0.0), bevel=0.004,
                             mat_name="forged_steel", col=col, parent=eng_root))
    # Стальная трубка высокого давления от ТНВД CP1 к рампе Common Rail!
    objs.append(make_tube_along_points(
        "CommonRail_HPFP_To_Rail_Line",
        [(-0.086, y_cp1, z_cam), (-0.125, y_cp1 - 0.015, z_rail + 0.018), (x_rail, S.Y_BLOCK_FRONT - 0.015, z_rail)],
        radius=0.0045, segments=8, samples=12, mat_name="chrome", col=col, parent=eng_root
    ))

    for idx, yc in enumerate(S.Y_CYLS):
        # Вертикальная форсунка Bosch CDI (сопло + медная шайба + тело + электромагнит + разъём!)
        objs.append(make_cylinder(f"CDI_Injector_{idx+1}_Nozzle", radius=0.0055, depth=0.038, segments=16,
                                  axis="Z", location=(0.0, yc, z_head_bot + 0.018),
                                  mat_name="machined_steel", col=col, parent=eng_root))
        objs.append(make_cylinder(f"CDI_Injector_{idx+1}_CopperWasher", radius=0.0085, depth=0.003, segments=16,
                                  axis="Z", location=(0.0, yc, z_head_bot + 0.004),
                                  mat_name="copper", col=col, parent=eng_root))
        objs.append(make_cylinder(f"CDI_Injector_{idx+1}_Body", radius=0.0115, depth=0.112, segments=20,
                                  axis="Z", location=(0.0, yc, z_head_bot + 0.088),
                                  mat_name="forged_steel", col=col, parent=eng_root))
        objs.append(make_box(f"CDI_Injector_{idx+1}_SolenoidHead", size=(0.028, 0.026, 0.032),
                             location=(0.0, yc, z_head_bot + 0.148), bevel=0.004,
                             mat_name="trim_black_matte", col=col, parent=eng_root))
        # Изогнутая стальная трубка высокого давления Common Rail (рампа -> верх форсунки!)
        objs.append(make_tube_along_points(
            f"CommonRail_InjectorLine_{idx+1}",
            [(x_rail, yc, z_rail + 0.010), (x_rail * 0.55, yc, z_head_bot + 0.165), (0.0, yc, z_head_bot + 0.145)],
            radius=0.0042, segments=8, samples=12, mat_name="chrome", col=col, parent=eng_root
        ))
        # Свеча накаливания CDI слева от ГБЦ + колпачок
        objs.append(make_cylinder(f"GlowPlug_{idx+1}_Body", radius=0.0040, depth=0.068, segments=12,
                                  axis="X", location=(-0.082, yc + 0.026, z_head_bot + 0.040),
                                  rotation=(0.0, -0.45, 0.0), mat_name="machined_steel",
                                  col=col, parent=eng_root))
        objs.append(make_cylinder(f"GlowPlug_{idx+1}_Boot", radius=0.0070, depth=0.020, segments=12,
                                  axis="X", location=(-0.114, yc + 0.026, z_head_bot + 0.056),
                                  rotation=(0.0, -0.45, 0.0), mat_name="rubber_black",
                                  col=col, parent=eng_root))

    objs.append(make_tube_along_points(
        "GlowPlug_BusBar_Harness",
        [(-0.120, S.Y_CYLS[0] + 0.026, z_head_bot + 0.060), (-0.120, S.Y_CYLS[3] + 0.026, z_head_bot + 0.060)],
        radius=0.006, segments=8, samples=8, mat_name="trim_black_matte", col=col, parent=eng_root
    ))

    return objs, cam_pivs


def build_engine_internals(root_parent):
    """Собирает полный внутренний узел турбодизеля OM 611 Common Rail 16V DOHC в 07_Engine_OM611_Internals."""
    col_int = get_or_create_collection("07_Engine_OM611_Internals")
    eng_root = make_empty("Engine_OM611_CDI_Root", location=(0.0, 0.0, 0.0),
                          col=col_int, parent=root_parent, size=0.10)
    _, y_mains = _build_om611_block_and_sump(col_int, eng_root)
    _, crank_piv = _build_crank_rods_pistons(col_int, eng_root, y_mains)
    _, cam_pivs = _build_om611_16v_dohc_head_and_common_rail(col_int, eng_root, y_mains)
    return eng_root, crank_piv, cam_pivs
