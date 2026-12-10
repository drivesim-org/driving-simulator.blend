# -*- coding: utf-8 -*-
"""
Детальные внутренности продольного 5-цилиндрового турбодизеля Common Rail
Mercedes-Benz OM 612 DE 27 LA (E 270 CDI, 2685 см³, 170 л.с., 20V DOHC):
- Чугунный блок цилиндров R5 вдоль оси Y (Y = 1.190 .. 1.722 м) с 5 расточенными гильзами Ø88.0 мм,
  6 коренными опорами с бугелями и 12 болтами, алюминиевым оребрённым поддоном и маслонасосом;
- Кованый 5-шейный коленвал OM 612 с равномерными фазами 72° (порядок работы 1-2-4-5-3!),
  6 коренными шейками, 10 каплевидными противовесами и ведомым драйвером engine_crank_deg;
- 5 кованых шатунов (двутавр + крышка на 2 болтах) и 5 алюминиевых поршней Ø88.0 мм
  с дизельной омега-камерой сгорания, 3 поршневыми кольцами и пальцами;
- Алюминиевая 20-клапанная ГБЦ DOHC (по 4 клапана на цилиндр = 20 клапанов с пружинами!),
  2 верхних распредвала (впускной и выпускной) с 20 кулачками и цепными звёздочками;
- Полная система впрыска Common Rail Bosch: общая стальная рампа высокого давления с датчиком
  и регулятором, 5 стальных трубок высокого давления, 5 электромагнитных форсунок CDI и 5 свечей накаливания!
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


def _build_r5_block_and_oilpan(col, eng_root):
    """Чугунный блок R5 OM 612 с 5 гильзами Ø88 мм, 6 коренными бугелями и алюминиевым поддоном."""
    objs = []
    zc = S.Z_CRANK
    y_rear = S.Y_BLOCK_REAR
    y_front = S.Y_BLOCK_FRONT
    blk_len = y_front - y_rear
    y_mid = 0.5 * (y_rear + y_front)

    # 1. ПЯТЬ расточенных гильз цилиндров Ø88.0 мм
    r_bore = S.ENG_BORE / 2.0
    r_wall = r_bore + 0.0042
    cyl_h = S.ENG_BLOCK_HEIGHT - 0.068
    z_cyl_mid = zc + 0.068 + cyl_h / 2.0
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_hollow_cylinder(
            f"OM612_CylinderBore_{idx+1}", r_outer=r_wall, r_inner=r_bore,
            depth=cyl_h, segments=36, axis="Z", location=(0.0, yc, z_cyl_mid),
            mat_name="machined_steel", col=col, parent=eng_root
        ))

    # 2. Внешние чугунные стенки блока (разборные для учебного разреза 15_engine_cutaway!)
    w_blk = 0.208
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"OM612_Block_Wall_{tag}", size=(0.018, blk_len, S.ENG_BLOCK_HEIGHT - 0.012),
                             location=(side * (w_blk / 2.0 - 0.009), y_mid, zc + S.ENG_BLOCK_HEIGHT / 2.0),
                             bevel=0.003, mat_name="cast_iron_block", col=col, parent=eng_root))
        for idx, yc in enumerate(S.Y_CYLS):
            objs.append(make_cylinder(f"OM612_Block_FreezePlug_{tag}_{idx+1}", radius=0.017, depth=0.006,
                                      segments=20, axis="X", location=(side * (w_blk / 2.0 + 0.002), yc, zc + 0.145),
                                      mat_name="machined_steel", col=col, parent=eng_root))
        objs.append(make_box(f"OM612_Block_Skirt_{tag}", size=(0.022, blk_len, 0.068),
                             location=(side * 0.108, y_mid, zc - 0.022), bevel=0.004,
                             mat_name="cast_iron_block", col=col, parent=eng_root))

    objs.append(make_box("OM612_Block_FrontWall", size=(w_blk, 0.016, S.ENG_BLOCK_HEIGHT + 0.04),
                         location=(0.0, y_front - 0.008, zc + S.ENG_BLOCK_HEIGHT / 2.0 - 0.018),
                         bevel=0.003, mat_name="cast_iron_block", col=col, parent=eng_root))
    objs.append(make_hollow_cylinder("OM612_Block_BellhousingFlange", r_outer=0.175, r_inner=0.055,
                                     depth=0.022, segments=28, axis="Y",
                                     location=(0.0, y_rear + 0.010, zc + 0.018),
                                     mat_name="cast_iron_block", col=col, parent=eng_root))

    # 3. ШЕСТЬ коренных постелей (бугелей) 5-цилиндрового коленвала с 12 болтами!
    y_mains = [
        S.Y_CYLS[0] + S.ENG_CYL_PITCH * 0.5,
        0.5 * (S.Y_CYLS[0] + S.Y_CYLS[1]),
        0.5 * (S.Y_CYLS[1] + S.Y_CYLS[2]),
        0.5 * (S.Y_CYLS[2] + S.Y_CYLS[3]),
        0.5 * (S.Y_CYLS[3] + S.Y_CYLS[4]),
        S.Y_CYLS[4] - S.ENG_CYL_PITCH * 0.5,
    ]
    for i, ym in enumerate(y_mains):
        objs.append(make_box(f"OM612_MainBearing_Web_{i+1}", size=(0.185, 0.022, 0.065),
                             location=(0.0, ym, zc + 0.032), bevel=0.003,
                             mat_name="cast_iron_block", col=col, parent=eng_root))
        objs.append(make_box(f"OM612_MainBearing_Cap_{i+1}", size=(0.120, 0.022, 0.036),
                             location=(0.0, ym, zc - 0.034), bevel=0.004,
                             mat_name="forged_steel", col=col, parent=eng_root))
        for bx in [-0.044, 0.044]:
            objs.append(make_cylinder(f"OM612_MainCap_Bolt_{i+1}_{'L' if bx<0 else 'R'}",
                                      radius=0.006, depth=0.048, segments=6, axis="Z",
                                      location=(bx, ym, zc - 0.042),
                                      mat_name="machined_steel", col=col, parent=eng_root))

    # 4. Литой алюминиевый поддон картера OM 612 (с глубокой задней ванной за передней балкой!) + маслонасос
    objs.append(make_box("OM612_OilPan_UpperSkirt", size=(0.236, blk_len + 0.014, 0.064),
                         location=(0.0, y_mid, zc - 0.086), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_box("OM612_OilPan_DeepSump", size=(0.226, 0.285, 0.072),
                         location=(0.0, y_rear + 0.165, zc - 0.138), bevel=0.018,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    for kr in range(5):
        objs.append(make_box(f"OM612_OilPan_Fin_{kr+1}", size=(0.008, 0.240, 0.010),
                             location=(-0.076 + kr * 0.038, y_rear + 0.165, zc - 0.175),
                             bevel=0.002, mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_cylinder("OM612_OilPan_DrainPlug", radius=0.011, depth=0.014, segments=6,
                              axis="Y", location=(0.048, y_rear + 0.025, zc - 0.158),
                              mat_name="forged_steel", col=col, parent=eng_root))
    objs.append(make_box("OM612_OilPump_Housing", size=(0.088, 0.064, 0.056),
                         location=(0.02, S.Y_CYLS[0] - 0.01, zc - 0.095), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_tube_along_points(
        "OM612_OilPickup_Tube",
        [(0.02, S.Y_CYLS[0] - 0.02, zc - 0.115), (0.01, y_mid - 0.04, zc - 0.144), (0.0, y_rear + 0.16, zc - 0.158)],
        radius=0.010, segments=10, samples=12, mat_name="trim_black_matte", col=col, parent=eng_root
    ))
    objs.append(make_cylinder("OM612_OilPickup_Strainer", radius=0.036, depth=0.018, segments=20,
                              axis="Z", location=(0.0, y_rear + 0.16, zc - 0.164),
                              mat_name="machined_steel", col=col, parent=eng_root))

    return objs, y_mains


def _build_r5_crank_rods_pistons(col, eng_root, y_mains):
    """
    5-ШЕЙНЫЙ КОЛЕНВАЛ OM 612 (равномерный сдвиг 72°, порядок 1-2-4-5-3!),
    5 кованых шатунов и 5 поршней Ø88 мм с омега-камерой сгорания Common Rail!
    """
    objs = []
    zc = S.Z_CRANK
    crank_r = S.ENG_CRANK_R   # 44.15 мм
    rod_l = S.ENG_ROD_LEN     # 145.0 мм
    bore_r = S.ENG_BORE / 2.0 - 0.0005  # 43.5 мм

    crank_piv = make_empty("Crankshaft_Pivot", location=(0.0, 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR), zc),
                           col=col, parent=eng_root, size=0.08)
    cpv = Vector(crank_piv.location)

    # 6 коренных шеек + передний носок + задний фланец маховика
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

    # Настоящие фазы рядной пятёрки R5 (72° шаг, порядок работы 1-2-4-5-3 -> 0°, 144°, 288°, 216°, 72°)!
    base_deg = 24.0
    phases_deg = [base_deg + d for d in (0.0, 144.0, 288.0, 216.0, 72.0)]

    for idx, (yc, ph_deg) in enumerate(zip(S.Y_CYLS, phases_deg)):
        ang = math.radians(ph_deg)
        px = crank_r * math.sin(ang)
        pz = zc + crank_r * math.cos(ang)

        # Шатунная шейка Ø48 мм
        objs.append(make_cylinder(f"Crank_Pin_{idx+1}", radius=0.024, depth=0.026, segments=24,
                                  axis="Y", location=Vector((px, yc, pz)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))

        # Две каплевидно-веерные щеки-противовесы на каждый из 5 кривошипов (итого 10 противовесов!)
        for dy_w, wtag in [(-0.022, "R"), (0.022, "F")]:
            bm_cw = bmesh.new()
            pts_2d = []
            for k in range(11):
                a_s = -math.pi * 0.52 + math.pi * 1.04 * k / 10.0
                pts_2d.append((0.064 * math.sin(a_s), -0.014 - 0.062 * math.cos(a_s)))
            for k in range(9):
                a_s = math.pi * 0.5 - math.pi * k / 8.0
                pts_2d.append((0.028 * math.sin(a_s), 0.042 + 0.025 * math.cos(a_s)))
            ca, sa = math.cos(ang), math.sin(ang)
            v_f, v_b = [], []
            for (u_l, v_l) in pts_2d:
                wx = u_l * ca + v_l * sa
                wz = zc - u_l * sa + v_l * ca
                v_f.append(bm_cw.verts.new(Vector((wx, yc + dy_w + 0.007, wz)) - cpv))
                v_b.append(bm_cw.verts.new(Vector((wx, yc + dy_w - 0.007, wz)) - cpv))
            bm_cw.faces.new(v_f)
            bm_cw.faces.new(list(reversed(v_b)))
            np_cw = len(pts_2d)
            for k in range(np_cw):
                k2 = (k + 1) % np_cw
                bm_cw.faces.new((v_f[k], v_b[k], v_b[k2], v_f[k2]))
            bmesh.ops.bevel(bm_cw, geom=list(bm_cw.edges), offset=0.0022, segments=2, affect="EDGES", clamp_overlap=True)
            objs.append(create_mesh_object(f"Crank_Counterweight_{idx+1}_{wtag}", bm_cw,
                                           mat_name="forged_steel", col=col, parent=crank_piv,
                                           smooth=True, edge_split_deg=38.0))

        # Кинематика поршня и шатуна!
        z_pin = pz + math.sqrt(max(1e-6, rod_l * rod_l - px * px))
        rod_ang = math.atan2(px, z_pin - pz)

        # Нижняя головка шатуна + 2 шатунных болта
        objs.append(make_hollow_cylinder(f"ConRod_BigEnd_{idx+1}", r_outer=0.032, r_inner=0.0244,
                                         depth=0.023, segments=24, axis="Y",
                                         location=(px, yc, pz), mat_name="forged_steel",
                                         col=col, parent=eng_root))
        for side_b, btag in [(-1, "L"), (1, "R")]:
            bx = px + side_b * 0.031 * math.cos(rod_ang)
            bz = pz - side_b * 0.031 * math.sin(rod_ang)
            objs.append(make_cylinder(f"ConRod_Bolt_{idx+1}_{btag}", radius=0.0042, depth=0.034,
                                      segments=8, axis="Z", location=(bx, yc, bz),
                                      rotation=(0.0, -rod_ang, 0.0), mat_name="machined_steel",
                                      col=col, parent=eng_root))
        # Стержень двутаврового шатуна + малая головка + поршневой палец
        objs.append(make_box(f"ConRod_Beam_{idx+1}", size=(0.015, 0.013, rod_l - 0.044),
                             location=(0.5 * px, yc, 0.5 * (pz + z_pin)),
                             rotation=(0.0, -rod_ang, 0.0), bevel=0.002,
                             mat_name="forged_steel", col=col, parent=eng_root))
        objs.append(make_hollow_cylinder(f"ConRod_SmallEnd_{idx+1}", r_outer=0.019, r_inner=0.014,
                                         depth=0.022, segments=20, axis="Y",
                                         location=(0.0, yc, z_pin), mat_name="forged_steel",
                                         col=col, parent=eng_root))
        objs.append(make_cylinder(f"Piston_WristPin_{idx+1}", radius=0.0138, depth=bore_r * 1.72,
                                  segments=20, axis="Y", location=(0.0, yc, z_pin),
                                  mat_name="machined_steel", col=col, parent=eng_root))

        # Алюминиевый поршень Ø88 мм с омега-камерой сгорания CDI и 3 поршневыми кольцами!
        z_crown = z_pin + 0.044
        objs.append(make_hollow_cylinder(f"Piston_Skirt_{idx+1}", r_outer=bore_r, r_inner=bore_r - 0.006,
                                         depth=0.052, segments=32, axis="Z",
                                         location=(0.0, yc, z_pin + 0.006),
                                         mat_name="machined_aluminum", col=col, parent=eng_root))
        objs.append(make_hollow_cylinder(f"Piston_CrownRim_{idx+1}", r_outer=bore_r, r_inner=0.022,
                                         depth=0.016, segments=32, axis="Z",
                                         location=(0.0, yc, z_crown - 0.008),
                                         mat_name="machined_aluminum", col=col, parent=eng_root))
        objs.append(make_cylinder(f"Piston_OmegaBowlFloor_{idx+1}", radius=0.023, depth=0.006,
                                  segments=24, axis="Z", location=(0.0, yc, z_crown - 0.015),
                                  mat_name="forged_steel", col=col, parent=eng_root))
        objs.append(make_cylinder(f"Piston_OmegaCenterCone_{idx+1}", radius=0.011, r_top=0.002, depth=0.012,
                                  segments=18, axis="Z", location=(0.0, yc, z_crown - 0.009),
                                  mat_name="machined_aluminum", col=col, parent=eng_root))
        for kr, dz_r in enumerate([-0.004, -0.010, -0.017]):
            objs.append(make_hollow_cylinder(f"Piston_Ring_{idx+1}_{kr+1}", r_outer=bore_r + 0.0008,
                                             r_inner=bore_r - 0.0025, depth=0.0022, segments=32,
                                             axis="Z", location=(0.0, yc, z_crown + dz_r),
                                             mat_name="forged_steel" if kr < 2 else "chrome",
                                             col=col, parent=eng_root))

    return objs, crank_piv


def _build_20v_dohc_head_and_common_rail(col, eng_root):
    """
    Алюминиевая 20-клапанная ГБЦ DOHC (OM 612), 20 клапанов с пружинами, 2 верхних распредвала,
    5 электромагнитных форсунок CDI, общая стальная рампа Common Rail с 5 трубками высокого давления!
    """
    objs = []
    zc = S.Z_CRANK
    z_deck = zc + S.ENG_BLOCK_HEIGHT   # 0.566 м
    y_rear = S.Y_BLOCK_REAR
    y_front = S.Y_BLOCK_FRONT
    blk_len = y_front - y_rear
    y_mid = 0.5 * (y_rear + y_front)

    # 1. Прокладка ГБЦ (MLS) + алюминиевая ГБЦ 20V DOHC (левая/правая/нижняя плита для разреза!)
    objs.append(make_box("OM612_HeadGasket_MLS", size=(0.214, blk_len + 0.004, 0.003),
                         location=(0.0, y_mid, z_deck + 0.0015), mat_name="forged_steel", col=col, parent=eng_root))
    objs.append(make_box("OM612_CylinderHead_LowerDeck", size=(0.216, blk_len + 0.004, 0.044),
                         location=(0.0, y_mid, z_deck + 0.025), bevel=0.004,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"OM612_CylinderHead_SideWall_{tag}", size=(0.018, blk_len + 0.004, 0.088),
                             location=(side * 0.100, y_mid, z_deck + 0.084), bevel=0.003,
                             mat_name="cast_aluminum", col=col, parent=eng_root))

    # 2. ДВАДЦАТЬ КЛАПАНОВ (4 клапана на цилиндр: 2 впускных слева + 2 выпускных справа!) + пружины!
    for idx, yc in enumerate(S.Y_CYLS):
        for v_side, v_lbl, v_rad in [(-0.028, "In", 0.0145), (0.028, "Ex", 0.0132)]:
            for dy_v, sub in [(-0.019, "R"), (0.019, "F")]:
                # Тарелка + стержень клапана
                objs.append(make_cylinder(f"Valve_{v_lbl}_{idx+1}_{sub}_Head", radius=v_rad, depth=0.004,
                                          segments=16, axis="Z", location=(v_side, yc + dy_v, z_deck + 0.005),
                                          mat_name="machined_steel", col=col, parent=eng_root))
                objs.append(make_cylinder(f"Valve_{v_lbl}_{idx+1}_{sub}_Stem", radius=0.0032, depth=0.092,
                                          segments=10, axis="Z", location=(v_side, yc + dy_v, z_deck + 0.052),
                                          mat_name="machined_steel", col=col, parent=eng_root))
                # Клапанная пружина + верхняя тарелка-сухарь
                objs.append(make_coil_spring(f"Valve_{v_lbl}_{idx+1}_{sub}_Spring", radius=0.0105, wire_radius=0.0018,
                                             height=0.036, turns=4.5, segs_per_turn=10,
                                             location=(v_side, yc + dy_v, z_deck + 0.066),
                                             mat_name="forged_steel", col=col, parent=eng_root))
                objs.append(make_cylinder(f"Valve_{v_lbl}_{idx+1}_{sub}_Retainer", radius=0.012, depth=0.005,
                                          segments=14, axis="Z", location=(v_side, yc + dy_v, z_deck + 0.088),
                                          mat_name="forged_steel", col=col, parent=eng_root))

    # 3. ДВА ВЕРХНИХ РАСПРЕДВАЛА DOHC (впускной X=-0.044, выпускной X=+0.044) С 20 КУЛАЧКАМИ И ЗВЁЗДОЧКАМИ!
    z_cam = z_deck + 0.106  # 0.672 м
    cam_piv = make_empty("Camshaft_DOHC_Pivot", location=(0.0, y_mid, z_cam), col=col, parent=eng_root, size=0.06)
    cpv = Vector(cam_piv.location)

    for cx_cam, ctag in [(-0.044, "Intake"), (0.044, "Exhaust")]:
        objs.append(make_cylinder(f"Camshaft_{ctag}_Shaft", radius=0.012, depth=blk_len + 0.042, segments=20,
                                  axis="Y", location=Vector((cx_cam, y_mid + 0.014, z_cam)) - cpv,
                                  mat_name="machined_steel", col=col, parent=cam_piv))
        # Звёздочка двухрядной цепи ГРМ спереди каждого распредвала!
        objs.append(make_helical_gear(f"Camshaft_{ctag}_Sprocket", teeth=28, pitch_radius=0.036, width=0.016,
                                      bore_radius=0.012, helix_deg=0.0, axis="Y",
                                      location=Vector((cx_cam, y_front + 0.022, z_cam)) - cpv,
                                      mat_name="forged_steel", col=col, parent=cam_piv, slices=1))
        for idx, yc in enumerate(S.Y_CYLS):
            for dy_v, sub in [(-0.019, "R"), (0.019, "F")]:
                a_lobe = math.radians(idx * 72.0 + (20.0 if ctag == "Intake" else 130.0))
                objs.append(make_cylinder(f"CamLobe_{ctag}_{idx+1}_{sub}", radius=0.016, depth=0.011,
                                          segments=16, axis="Y",
                                          location=Vector((cx_cam + 0.005 * math.cos(a_lobe), yc + dy_v,
                                                           z_cam + 0.005 * math.sin(a_lobe))) - cpv,
                                          mat_name="forged_steel", col=col, parent=cam_piv))

    # 6 крышек опор распредвалов
    for idx_b in range(6):
        yb = S.Y_CYLS[0] + 0.046 - idx_b * S.ENG_CYL_PITCH
        objs.append(make_box(f"Camshaft_BearingBridge_{idx_b+1}", size=(0.155, 0.016, 0.026),
                             location=(0.0, yb, z_cam + 0.008), bevel=0.003,
                             mat_name="cast_aluminum", col=col, parent=eng_root))

    # 4. СИСТЕМА COMMON RAIL BOSCH: 5 ФОРСУНОК CDI ПО ЦЕНТРУ ЦИЛИНДРОВ + ОБЩАЯ ТОПЛИВНАЯ РАМПА + 5 ТРУБОК ВД!
    x_rail, z_rail = -0.125, z_deck + 0.088
    # Массивная стальная кованая общая топливная рампа Common Rail (1350 бар!)
    objs.append(make_cylinder("CommonRail_HighPressure_Rail", radius=0.015, depth=0.46, segments=20,
                              axis="Y", location=(x_rail, y_mid, z_rail), bevel=0.003,
                              mat_name="machined_steel", col=col, parent=eng_root))
    # Датчик давления топлива спереди рампы + регулятор давления сзади рампы
    objs.append(make_cylinder("CommonRail_PressureSensor", radius=0.011, depth=0.042, segments=14,
                              axis="Y", location=(x_rail, y_front - 0.015, z_rail),
                              mat_name="chrome", col=col, parent=eng_root))
    objs.append(make_cylinder("CommonRail_PressureRegulator", radius=0.014, depth=0.048, segments=16,
                              axis="Y", location=(x_rail, y_rear + 0.015, z_rail),
                              mat_name="forged_steel", col=col, parent=eng_root))
    # Кронштейны крепления рампы к ГБЦ (0 floating!)
    for y_br in [S.Y_CYLS[0] - 0.02, S.Y_CYLS[4] + 0.02]:
        objs.append(make_box(f"CommonRail_Bracket_{int(y_br*100)}", size=(0.045, 0.022, 0.030),
                             location=(-0.105, y_br, z_rail - 0.012), bevel=0.002,
                             mat_name="forged_steel", col=col, parent=eng_root))

    for idx, yc in enumerate(S.Y_CYLS):
        # Электромагнитная форсунка Bosch CDI ровно по оси цилиндра (с медной шайбой и электроразъёмом сверху!)
        objs.append(make_cylinder(f"CDI_Injector_CopperWasher_{idx+1}", radius=0.0085, depth=0.004,
                                  segments=14, axis="Z", location=(0.0, yc, z_deck + 0.008),
                                  mat_name="copper", col=col, parent=eng_root))
        objs.append(make_cylinder(f"CDI_Injector_Body_{idx+1}", radius=0.0095, depth=0.132,
                                  segments=18, axis="Z", location=(0.0, yc, z_deck + 0.074),
                                  mat_name="forged_steel", col=col, parent=eng_root))
        objs.append(make_cylinder(f"CDI_Injector_SolenoidTop_{idx+1}", radius=0.013, depth=0.026,
                                  segments=18, axis="Z", location=(0.0, yc, z_deck + 0.142), bevel=0.003,
                                  mat_name="trim_black_matte", col=col, parent=eng_root))
        # Стальная изогнутая трубка высокого давления (1350 бар) от рампы к форсунке!
        objs.append(make_tube_along_points(
            f"CommonRail_HP_Pipe_{idx+1}",
            [(x_rail, yc, z_rail + 0.010), (x_rail + 0.025, yc, z_deck + 0.138),
             (-0.045, yc, z_deck + 0.146), (-0.008, yc, z_deck + 0.136)],
            radius=0.0036, segments=8, samples=12, mat_name="machined_steel", col=col, parent=eng_root
        ))
        # Свеча накаливания (под углом слева в камеру сгорания)
        objs.append(make_cylinder(f"CDI_GlowPlug_{idx+1}", radius=0.0045, depth=0.088, segments=10,
                                  axis="Z", location=(-0.056, yc + 0.022, z_deck + 0.056),
                                  rotation=(0.0, 0.55, 0.0), mat_name="chrome", col=col, parent=eng_root))

    return objs, cam_piv


def build_engine_internals(root_parent):
    """Собирает 5-цил. OM 612 (2.7 CDI, 20V DOHC Common Rail), возвращает (eng_root, crank_piv, cam_piv)."""
    col = get_or_create_collection("07_Engine_OM612_Internals")
    eng_root = make_empty("Engine_OM612_R5_Root", (0, 0, 0), col=col, parent=root_parent, size=0.05)
    _, y_mains = _build_r5_block_and_oilpan(col, eng_root)
    _, crank_piv = _build_r5_crank_rods_pistons(col, eng_root, y_mains)
    _, cam_piv = _build_20v_dohc_head_and_common_rail(col, eng_root)
    return eng_root, crank_piv, cam_piv
