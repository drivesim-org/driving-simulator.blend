# -*- coding: utf-8 -*-
"""
Детальное моделирование внутренностей продольного дизельного ДВС 1.9 TDI (AFN/AJM, 110–115 л.с.)
Audi A4 B5 (1999 Facelift) Avant — все координаты параметризованы через specs.py!
Включает чугунный блок с 4 расточенными гильзами, кованый КВ с секторными противовесами,
4 шатуна, 4 поршня с омега-камерой сгорания и 3 кольцами, алюминиевый оребрённый поддон,
маслонасос, MLS-прокладку, алюминиевую 8V ГБЦ, 8 клапанов с пружинами, распредвал,
форсунки и свечи накаливания с шиной!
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


def _build_engine_block_with_bores(col, eng_root):
    objs = []
    zc = S.Z_CRANK
    y_rear = S.Y_BLOCK_REAR
    y_front = S.Y_BLOCK_FRONT
    blk_len = y_front - y_rear
    y_mid = 0.5 * (y_rear + y_front)

    r_bore = S.ENG_BORE / 2.0
    r_wall = r_bore + 0.0045
    cyl_h = S.ENG_BLOCK_HEIGHT - 0.064
    z_cyl_mid = zc + 0.064 + cyl_h / 2.0
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_hollow_cylinder(
            f"Engine_CylinderBore_{idx+1}", r_outer=r_wall, r_inner=r_bore,
            depth=cyl_h, segments=36, axis="Z", location=(0.0, yc, z_cyl_mid),
            mat_name="machined_steel", col=col, parent=eng_root
        ))

    w_blk = 0.192
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Engine_Block_Wall_{tag}", size=(0.018, blk_len, S.ENG_BLOCK_HEIGHT - 0.012),
                             location=(side * (w_blk / 2.0 - 0.009), y_mid, zc + S.ENG_BLOCK_HEIGHT / 2.0),
                             bevel=0.003, mat_name="cast_iron_block", col=col, parent=eng_root))
        for idx, yc in enumerate(S.Y_CYLS):
            objs.append(make_cylinder(f"Engine_Block_FreezePlug_{tag}_{idx+1}", radius=0.017, depth=0.006,
                                      segments=20, axis="X", location=(side * (w_blk / 2.0 + 0.002), yc, zc + 0.140),
                                      mat_name="machined_steel", col=col, parent=eng_root))
        objs.append(make_box(f"Engine_Block_Skirt_{tag}", size=(0.022, blk_len, 0.064),
                             location=(side * 0.100, y_mid, zc - 0.020), bevel=0.004,
                             mat_name="cast_iron_block", col=col, parent=eng_root))

    objs.append(make_box("Engine_Block_FrontWall", size=(w_blk, 0.016, S.ENG_BLOCK_HEIGHT + 0.036),
                         location=(0.0, y_front - 0.008, zc + S.ENG_BLOCK_HEIGHT / 2.0 - 0.016),
                         bevel=0.003, mat_name="cast_iron_block", col=col, parent=eng_root))
    objs.append(make_hollow_cylinder("Engine_Block_BellhousingFlange", r_outer=0.168, r_inner=0.054,
                                     depth=0.020, segments=28, axis="Y",
                                     location=(0.0, y_rear + 0.010, zc + 0.018),
                                     mat_name="cast_iron_block", col=col, parent=eng_root))

    y_mains = [
        S.Y_CYLS[0] + S.ENG_CYL_PITCH * 0.5,
        0.5 * (S.Y_CYLS[0] + S.Y_CYLS[1]),
        0.5 * (S.Y_CYLS[1] + S.Y_CYLS[2]),
        0.5 * (S.Y_CYLS[2] + S.Y_CYLS[3]),
        S.Y_CYLS[3] - S.ENG_CYL_PITCH * 0.5,
    ]
    for i, ym in enumerate(y_mains):
        objs.append(make_box(f"Engine_MainBearing_Web_{i+1}", size=(0.172, 0.022, 0.062),
                             location=(0.0, ym, zc + 0.031), bevel=0.003,
                             mat_name="cast_iron_block", col=col, parent=eng_root))
        objs.append(make_box(f"Engine_MainBearing_Cap_{i+1}", size=(0.112, 0.022, 0.034),
                             location=(0.0, ym, zc - 0.032), bevel=0.004,
                             mat_name="forged_steel", col=col, parent=eng_root))
        for bx in [-0.041, 0.041]:
            objs.append(make_cylinder(f"Engine_MainCap_Bolt_{i+1}_{'L' if bx<0 else 'R'}",
                                      radius=0.006, depth=0.044, segments=6, axis="Z",
                                      location=(bx, ym, zc - 0.040),
                                      mat_name="machined_steel", col=col, parent=eng_root))

    # Алюминиевый поддон картера (клиренс >= 0.174 м над землёй!)
    objs.append(make_box("Engine_OilPan_UpperSkirt", size=(0.220, blk_len + 0.012, 0.060),
                         location=(0.0, y_mid, zc - 0.082), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_box("Engine_OilPan_DeepSump", size=(0.210, 0.235, 0.064),
                         location=(0.0, y_rear + 0.140, zc - 0.126), bevel=0.016,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    for kr in range(5):
        objs.append(make_box(f"Engine_OilPan_Fin_{kr+1}", size=(0.008, 0.195, 0.009),
                             location=(-0.070 + kr * 0.035, y_rear + 0.140, zc - 0.160),
                             bevel=0.002, mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_cylinder("Engine_OilPan_DrainPlug", radius=0.011, depth=0.014, segments=6,
                              axis="Y", location=(0.045, y_rear + 0.022, zc - 0.144),
                              mat_name="forged_steel", col=col, parent=eng_root))
    objs.append(make_cylinder("Engine_OilLevel_Sensor_G266", radius=0.026, depth=0.014, segments=18,
                              axis="Z", location=(0.0, y_rear + 0.148, zc - 0.161),
                              mat_name="trim_black_matte", col=col, parent=eng_root))

    objs.append(make_box("Engine_OilPump_Housing", size=(0.086, 0.060, 0.052),
                         location=(0.02, S.Y_CYLS[0] - 0.01, zc - 0.088), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_tube_along_points(
        "Engine_OilPickup_Tube",
        [(0.02, S.Y_CYLS[0] - 0.02, zc - 0.106), (0.01, y_mid - 0.04, zc - 0.132), (0.0, y_rear + 0.14, zc - 0.144)],
        radius=0.010, segments=10, samples=12, mat_name="trim_black_matte", col=col, parent=eng_root
    ))
    objs.append(make_cylinder("Engine_OilPickup_Strainer", radius=0.034, depth=0.016, segments=20,
                              axis="Z", location=(0.0, y_rear + 0.14, zc - 0.150),
                              mat_name="machined_steel", col=col, parent=eng_root))

    return objs, y_mains


def _build_crank_rods_pistons(col, eng_root, y_mains):
    objs = []
    zc = S.Z_CRANK
    crank_r = S.ENG_CRANK_R
    rod_l = S.ENG_ROD_LEN
    bore_r = S.ENG_BORE / 2.0 - 0.0004

    crank_piv = make_empty("Crankshaft_Pivot", location=(0.0, 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR), zc),
                           col=col, parent=eng_root, size=0.06)
    cpv = Vector(crank_piv.location)

    for i, ym in enumerate(y_mains):
        objs.append(make_cylinder(f"Crank_MainJournal_{i+1}", radius=0.027, depth=0.024, segments=24,
                                  axis="Y", location=Vector((0.0, ym, zc)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))
    objs.append(make_cylinder("Crank_FrontSnout", radius=0.019, depth=0.068, segments=24,
                              axis="Y", location=Vector((0.0, S.Y_BLOCK_FRONT + 0.022, zc)) - cpv,
                              mat_name="machined_steel", col=col, parent=crank_piv))
    objs.append(make_cylinder("Crank_RearFlange", radius=0.044, depth=0.016, segments=28,
                              axis="Y", location=Vector((0.0, S.Y_BLOCK_REAR - 0.006, zc)) - cpv,
                              mat_name="forged_steel", col=col, parent=crank_piv))
    objs.append(make_hollow_cylinder("Crank_TriggerWheel_60_2", r_outer=0.056, r_inner=0.038,
                                     depth=0.005, segments=48, axis="Y",
                                     location=Vector((0.0, S.Y_BLOCK_REAR + 0.014, zc)) - cpv,
                                     mat_name="forged_steel", col=col, parent=crank_piv))

    base_deg = 35.0
    phases_deg = [base_deg, base_deg + 180.0, base_deg + 180.0, base_deg]

    for idx, (yc, ph_deg) in enumerate(zip(S.Y_CYLS, phases_deg)):
        ang = math.radians(ph_deg)
        px = crank_r * math.sin(ang)
        pz = zc + crank_r * math.cos(ang)

        objs.append(make_cylinder(f"Crank_Pin_{idx+1}", radius=0.0239, depth=0.026, segments=24,
                                  axis="Y", location=Vector((px, yc, pz)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))

        for dy_w, wtag in [(-0.022, "R"), (0.022, "F")]:
            bm_cw = bmesh.new()
            pts_2d = []
            for k in range(11):
                a_s = -math.pi * 0.52 + math.pi * 1.04 * k / 10.0
                pts_2d.append((0.064 * math.sin(a_s), -0.014 - 0.062 * math.cos(a_s)))
            for k in range(9):
                a_s = math.pi * 0.5 - math.pi * k / 8.0
                pts_2d.append((0.028 * math.sin(a_s), 0.044 + 0.025 * math.cos(a_s)))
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

        z_pin = pz + math.sqrt(max(1e-6, rod_l * rod_l - px * px))
        rod_ang = math.atan2(px, z_pin - pz)
        rod_mid_x = 0.5 * px
        rod_mid_z = 0.5 * (pz + z_pin)

        objs.append(make_hollow_cylinder(f"ConRod_BigEnd_{idx+1}", r_outer=0.032, r_inner=0.0242,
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
        objs.append(make_box(f"ConRod_Beam_{idx+1}", size=(0.018, 0.015, rod_l - 0.044),
                             location=(rod_mid_x, yc, rod_mid_z), rotation=(0.0, -rod_ang, 0.0),
                             bevel=0.003, mat_name="forged_steel", col=col, parent=eng_root))
        objs.append(make_hollow_cylinder(f"ConRod_SmallEnd_{idx+1}", r_outer=0.019, r_inner=0.0132,
                                         depth=0.022, segments=20, axis="Y",
                                         location=(0.0, yc, z_pin), mat_name="forged_steel",
                                         col=col, parent=eng_root))

        piston_h = 0.066
        z_crown = min(z_pin + 0.042, zc + S.ENG_BLOCK_HEIGHT - 0.002)
        bm_p = bmesh.new()
        n_seg = 32
        p_prof = [
            (0.000,   z_crown - 0.010),
            (0.010,   z_crown - 0.015),
            (0.022,   z_crown - 0.014),
            (0.020,   z_crown),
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
                                         depth=0.066, segments=20, axis="Y",
                                         location=(0.0, yc, z_pin), mat_name="machined_steel",
                                         col=col, parent=eng_root))

    return objs, crank_piv


def _build_cylinder_head_valves_cam_injectors(col, eng_root, y_mains):
    objs = []
    z_deck = S.Z_CRANK + S.ENG_BLOCK_HEIGHT
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)

    objs.append(make_box("Engine_HeadGasket_MLS", size=(0.195, blk_len + 0.004, 0.003),
                         location=(0.0, y_mid, z_deck + 0.0015),
                         mat_name="forged_steel", col=col, parent=eng_root))

    z_head_bot = z_deck + 0.003
    head_h = 0.122
    objs.append(make_box("Engine_CylinderHead_BasePlate", size=(0.200, blk_len, 0.040),
                         location=(0.0, y_mid, z_head_bot + 0.020), bevel=0.004,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Engine_CylinderHead_SideWall_{tag}", size=(0.024, blk_len, head_h - 0.038),
                             location=(side * 0.090, y_mid, z_head_bot + 0.038 + (head_h - 0.038) / 2.0),
                             bevel=0.004, mat_name="cast_aluminum", col=col, parent=eng_root))
    for y_end, etag in [(S.Y_BLOCK_FRONT - 0.012, "Front"), (S.Y_BLOCK_REAR + 0.012, "Rear")]:
        objs.append(make_box(f"Engine_CylinderHead_EndWall_{etag}", size=(0.200, 0.024, head_h - 0.038),
                             location=(0.0, y_end, z_head_bot + 0.038 + (head_h - 0.038) / 2.0),
                             bevel=0.004, mat_name="cast_aluminum", col=col, parent=eng_root))

    for i, ym in enumerate(y_mains):
        for bx in [-0.066, 0.066]:
            objs.append(make_cylinder(f"Engine_HeadBolt_{i+1}_{'L' if bx<0 else 'R'}",
                                      radius=0.0075, depth=0.022, segments=12, axis="Z",
                                      location=(bx, ym, z_head_bot + 0.052),
                                      mat_name="forged_steel", col=col, parent=eng_root))

    z_cam = z_head_bot + 0.110
    for idx, yc in enumerate(S.Y_CYLS):
        for v_off, r_head, vtag in [(-0.020, 0.0180, "Intake"), (0.020, 0.0158, "Exhaust")]:
            yv = yc + v_off
            xv = 0.018
            objs.append(make_cylinder(f"Valve_{idx+1}_{vtag}_Head", radius=r_head, r_top=0.004,
                                      depth=0.006, segments=20, axis="Z",
                                      location=(xv, yv, z_head_bot + 0.002),
                                      mat_name="machined_steel", col=col, parent=eng_root))
            objs.append(make_cylinder(f"Valve_{idx+1}_{vtag}_Stem", radius=0.0035, depth=0.082,
                                      segments=12, axis="Z", location=(xv, yv, z_head_bot + 0.044),
                                      mat_name="machined_steel", col=col, parent=eng_root))
            objs.append(make_coil_spring(f"Valve_{idx+1}_{vtag}_Spring", radius=0.012, wire_radius=0.0020,
                                         height=0.038, turns=5.5, segs_per_turn=14, wire_segs=6,
                                         location=(xv, yv, z_head_bot + 0.058),
                                         mat_name="forged_steel", col=col, parent=eng_root))
            objs.append(make_cylinder(f"Hydraulic_Lifter_{idx+1}_{vtag}", radius=0.0165, depth=0.020,
                                      segments=20, axis="Z", location=(xv, yv, z_head_bot + 0.086),
                                      bevel=0.002, mat_name="forged_steel", col=col, parent=eng_root))

    cam_piv = make_empty("Camshaft_Pivot", location=(0.018, y_mid, z_cam), col=col, parent=eng_root, size=0.05)
    campv = Vector(cam_piv.location)
    objs.append(make_cylinder("Camshaft_MainShaft", radius=0.013, depth=blk_len + 0.062, segments=24,
                              axis="Y", location=Vector((0.018, y_mid + 0.012, z_cam)) - campv,
                              mat_name="machined_steel", col=col, parent=cam_piv))
    for i, ym in enumerate(y_mains):
        objs.append(make_box(f"Camshaft_BearingCap_{i+1}", size=(0.066, 0.018, 0.024),
                             location=(0.018, ym, z_cam + 0.009), bevel=0.003,
                             mat_name="cast_aluminum", col=col, parent=eng_root))

    cam_phases = [0.0, 270.0, 90.0, 180.0]
    for idx, (yc, cph) in enumerate(zip(S.Y_CYLS, cam_phases)):
        for dy_c, da_c, w_c, ctag in [
            (-0.020, 0.0,   0.012, "In"),
            ( 0.000, 120.0, 0.014, "PD"),
            ( 0.020, 230.0, 0.012, "Ex"),
        ]:
            ang = math.radians(cph + da_c)
            objs.append(make_cylinder(f"CamLobe_{idx+1}_{ctag}_Base", radius=0.0175, depth=w_c,
                                      segments=20, axis="Y",
                                      location=Vector((0.018, yc + dy_c, z_cam)) - campv,
                                      mat_name="machined_steel", col=col, parent=cam_piv))
            objs.append(make_cylinder(f"CamLobe_{idx+1}_{ctag}_Nose", radius=0.0115, depth=w_c - 0.001,
                                      segments=16, axis="Y",
                                      location=Vector((0.018 + 0.010 * math.sin(ang), yc + dy_c, z_cam + 0.010 * math.cos(ang))) - campv,
                                      mat_name="machined_steel", col=col, parent=cam_piv))

    objs.append(make_cylinder("PD_RockerShaft", radius=0.010, depth=blk_len - 0.05, segments=18,
                              axis="Y", location=(-0.018, y_mid, z_cam + 0.026),
                              mat_name="machined_steel", col=col, parent=eng_root))
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_box(f"PD_RockerArm_{idx+1}", size=(0.066, 0.018, 0.016),
                             location=(-0.012, yc, z_cam + 0.028), bevel=0.003,
                             mat_name="forged_steel", col=col, parent=eng_root))
        objs.append(make_cylinder(f"PD_RockerAdjustScrew_{idx+1}", radius=0.005, depth=0.022,
                                  segments=8, axis="Z", location=(-0.036, yc, z_cam + 0.030),
                                  mat_name="machined_steel", col=col, parent=eng_root))
        x_pd = -0.035
        objs.append(make_cylinder(f"PD_Injector_{idx+1}_Nozzle", radius=0.006, depth=0.034,
                                  segments=16, axis="Z", location=(x_pd + 0.014, yc, z_head_bot + 0.015),
                                  rotation=(0.0, 0.22, 0.0), mat_name="machined_steel", col=col, parent=eng_root))
        objs.append(make_cylinder(f"PD_Injector_{idx+1}_CopperWasher", radius=0.009, depth=0.003,
                                  segments=16, axis="Z", location=(x_pd + 0.016, yc, z_head_bot + 0.005),
                                  rotation=(0.0, 0.22, 0.0), mat_name="copper", col=col, parent=eng_root))
        objs.append(make_cylinder(f"PD_Injector_{idx+1}_Body", radius=0.014, depth=0.070,
                                  segments=20, axis="Z", location=(x_pd, yc, z_head_bot + 0.064),
                                  rotation=(0.0, 0.22, 0.0), mat_name="forged_steel", col=col, parent=eng_root))
        objs.append(make_box(f"PD_Injector_{idx+1}_Solenoid", size=(0.025, 0.024, 0.030),
                             location=(x_pd - 0.024, yc, z_head_bot + 0.090), bevel=0.004,
                             mat_name="trim_black_matte", col=col, parent=eng_root))
        objs.append(make_coil_spring(f"PD_Injector_{idx+1}_PlungerSpring", radius=0.009, wire_radius=0.0018,
                                     height=0.026, turns=4.5, segs_per_turn=12, wire_segs=6,
                                     location=(x_pd - 0.006, yc, z_head_bot + 0.110),
                                     mat_name="forged_steel", col=col, parent=eng_root))
        objs.append(make_cylinder(f"GlowPlug_{idx+1}_Body", radius=0.0042, depth=0.066, segments=12,
                                  axis="X", location=(-0.076, yc + 0.018, z_head_bot + 0.036),
                                  rotation=(0.0, -0.52, 0.0), mat_name="machined_steel",
                                  col=col, parent=eng_root))
        objs.append(make_cylinder(f"GlowPlug_{idx+1}_Hex", radius=0.0068, depth=0.010, segments=6,
                                  axis="X", location=(-0.102, yc + 0.018, z_head_bot + 0.050),
                                  rotation=(0.0, -0.52, 0.0), mat_name="forged_steel",
                                  col=col, parent=eng_root))
        objs.append(make_cylinder(f"GlowPlug_{idx+1}_Boot", radius=0.0072, depth=0.018, segments=12,
                                  axis="X", location=(-0.112, yc + 0.018, z_head_bot + 0.056),
                                  rotation=(0.0, -0.52, 0.0), mat_name="rubber_black",
                                  col=col, parent=eng_root))

    objs.append(make_tube_along_points(
        "GlowPlug_BusBar_Harness",
        [(-0.118, S.Y_CYLS[0] + 0.018, z_head_bot + 0.060),
         (-0.118, S.Y_CYLS[3] + 0.018, z_head_bot + 0.060)],
        radius=0.0065, segments=8, samples=8, mat_name="trim_black_matte", col=col, parent=eng_root
    ))

    return objs, cam_piv


def build_engine_internals(root_parent):
    """Собирает внутренний узел продольного 1.9 TDI (AFN/AJM) в коллекции 07_Engine_19TDI_Internals."""
    col_int = get_or_create_collection("07_Engine_19TDI_Internals")
    eng_root = make_empty("Engine_19TDI_Audi_Root", location=(0.0, 0.0, 0.0),
                          col=col_int, parent=root_parent, size=0.08)
    _, y_mains = _build_engine_block_with_bores(col_int, eng_root)
    _, crank_piv = _build_crank_rods_pistons(col_int, eng_root, y_mains)
    _, cam_piv = _build_cylinder_head_valves_cam_injectors(col_int, eng_root, y_mains)
    return eng_root, crank_piv, cam_piv
