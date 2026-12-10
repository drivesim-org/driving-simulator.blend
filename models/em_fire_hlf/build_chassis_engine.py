# -*- coding: utf-8 -*-
"""
Лестничная рама шасси 4x2 (база 4.20 м, длина 7.80 м), мосты и подвеска,
продольный 90° V6 турбодизель Mercedes-Benz OM 501 LA, 16-МКПП + КОМ привода пожарного насоса,
2-секционный карданный вал, глушитель с выхлопом, топливный бак 200 л, АКБ 24V и пневморесиверы
для немецкого пожарного автомобиля HLF 20/16 (FEUERWEHR 112).

Унаследовано и адаптировано из mb_actros_mp1.
"""

import math
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, create_mesh_object, assign_planar_uv,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
)


def _make_c_channel_rail(name, side, col, parent):
    """Строит стальной лонжерон С-профиля (швеллер 280x90x16 мм) по всей длине рамы 7.59 м."""
    bm = bmesh.new()
    y0, y1 = S.Y_FRAME_REAR, S.Y_FRAME_FRONT
    z0, z1 = S.Z_FRAME_BOT, S.Z_FRAME_TOP
    x_out = side * S.FRAME_HALF_W_OUT
    x_in = side * S.FRAME_HALF_W_IN
    tw = 0.016
    x_web_in = x_out - side * tw

    prof = [
        (x_out, z0), (x_in, z0), (x_in, z0 + tw), (x_web_in, z0 + tw),
        (x_web_in, z1 - tw), (x_in, z1 - tw), (x_in, z1), (x_out, z1),
    ]
    if side < 0:
        prof = list(reversed(prof))

    n_seg = 16
    rings = []
    for k in range(n_seg + 1):
        y = y0 + (y1 - y0) * (k / n_seg)
        rings.append([bm.verts.new((px, y, pz)) for (px, pz) in prof])
    n_p = len(prof)
    for k in range(n_seg):
        for j in range(n_p):
            j2 = (j + 1) % n_p
            bm.faces.new((rings[k][j], rings[k][j2], rings[k + 1][j2], rings[k + 1][j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return create_mesh_object(name, bm, mat_name="chassis_black", col=col, parent=parent,
                              smooth=True, edge_split_deg=32.0)


def _make_front_axle_and_steering(col, parent):
    """Кованая передняя балка оси Actros, параболические рессоры, амортизаторы и ГУР ZF."""
    yf = S.Y_FRONT_AXLE   # +2.460
    za = S.TIRE_RADIUS    # 0.535

    beam_pts = [
        (-0.87, yf, za - 0.01), (-0.62, yf, za - 0.06), (-0.34, yf, za - 0.10),
        ( 0.00, yf, za - 0.11), ( 0.34, yf, za - 0.10), ( 0.62, yf, za - 0.06),
        ( 0.87, yf, za - 0.01),
    ]
    make_tube_along_points("FrontAxle_ForgedBeam", beam_pts, radius=0.052, segments=12, samples=22,
                           mat_name="forged_steel", col=col, parent=parent)

    for sgn, tag in ((-1, "L"), (1, "R")):
        xs = sgn * S.FRAME_HALF_W_OUT
        make_cylinder(f"FrontAxle_Kingpin_{tag}", radius=0.044, depth=0.22, axis="Z",
                      location=(sgn * 0.86, yf, za), mat_name="forged_steel", col=col, parent=parent)
        for l_idx, dz in enumerate((0.0, 0.026)):
            leaf_pts = [
                (xs, yf - 0.82, S.Z_FRAME_BOT - 0.06 + dz),
                (xs, yf - 0.42, za + 0.04 + dz),
                (xs, yf,        za + 0.01 + dz),
                (xs, yf + 0.42, za + 0.04 + dz),
                (xs, yf + 0.82, S.Z_FRAME_BOT - 0.06 + dz),
            ]
            make_tube_along_points(f"FrontSpring_Leaf{l_idx+1}_{tag}", leaf_pts, radius=0.020,
                                   segments=8, samples=16, mat_name="forged_steel", col=col, parent=parent)
        make_box(f"FrontSpring_Seat_{tag}", size=(0.14, 0.18, 0.14),
                 location=(xs, yf, za - 0.01), bevel=0.008, mat_name="chassis_black", col=col, parent=parent)
        for dy_h, htag in ((-0.82, "R"), (0.82, "F")):
            make_box(f"FrontSpring_Hanger_{tag}_{htag}", size=(0.11, 0.14, 0.24),
                     location=(xs, yf + dy_h, S.Z_FRAME_BOT - 0.01), bevel=0.006,
                     mat_name="chassis_black", col=col, parent=parent)
        make_cylinder(f"FrontShock_Lower_{tag}", radius=0.032, depth=0.34, axis="Z",
                      location=(sgn * 0.56, yf - 0.12, za + 0.14),
                      rotation=(0.0, sgn * 0.14, 0.0), mat_name="shock_yellow", col=col, parent=parent)
        make_cylinder(f"FrontShock_Upper_{tag}", radius=0.036, depth=0.28, axis="Z",
                      location=(sgn * 0.50, yf - 0.12, S.Z_FRAME_BOT + 0.10),
                      rotation=(0.0, sgn * 0.14, 0.0), mat_name="shock_yellow", col=col, parent=parent)
        make_box(f"FrontShock_TopBracket_{tag}", size=(0.14, 0.10, 0.12),
                 location=(sgn * 0.45, yf - 0.12, S.Z_FRAME_BOT + 0.22),
                 mat_name="chassis_black", col=col, parent=parent)

    make_cylinder("Steering_TieRod", radius=0.022, depth=1.68, axis="X",
                  location=(0.0, yf - 0.14, za - 0.04), mat_name="forged_steel", col=col, parent=parent)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Steering_KnuckleArm_{tag}", size=(0.05, 0.18, 0.05),
                 location=(sgn * 0.84, yf - 0.07, za - 0.04), mat_name="forged_steel", col=col, parent=parent)
    make_cylinder("Steering_Gearbox_ZF", radius=0.088, depth=0.34, axis="Z",
                  location=(-0.50, yf + 0.56, 0.82), bevel=0.010,
                  mat_name="cast_iron_block", col=col, parent=parent)
    make_box("Steering_Gearbox_Mount", size=(0.14, 0.22, 0.22),
             location=(-0.44, yf + 0.56, 0.86), mat_name="chassis_black", col=col, parent=parent)
    make_box("Steering_PitmanArm", size=(0.045, 0.06, 0.24),
             location=(-0.60, yf + 0.54, 0.68), mat_name="forged_steel", col=col, parent=parent)
    make_tube_along_points("Steering_DragLink", [(-0.60, yf + 0.54, 0.58), (-0.72, yf + 0.25, 0.56), (-0.84, yf, za + 0.04)],
                           radius=0.020, segments=10, samples=10, mat_name="forged_steel", col=col, parent=parent)
    make_tube_along_points(
        "Front_AntiRollBar",
        [(-0.56, yf, za + 0.04), (-0.54, yf - 0.42, 0.68), (0.54, yf - 0.42, 0.68), (0.56, yf, za + 0.04)],
        radius=0.022, segments=10, samples=16, mat_name="chassis_black", col=col, parent=parent
    )


def _make_rear_drive_axle_hl6(col, parent):
    """Задний ведущий мост Mercedes HL6 на 4 пневмобаллонах с V-тягой и стабилизатором."""
    yr = S.Y_REAR_AXLE    # -1.740
    za = S.TIRE_RADIUS    # 0.535

    make_cylinder("RearAxle_HL6_DiffHousing", radius=0.225, depth=0.36, axis="Y",
                  location=(0.0, yr, za), bevel=0.045, mat_name="cast_iron_block", col=col, parent=parent)
    make_cylinder("RearAxle_HL6_RearCover", radius=0.195, depth=0.09, axis="Y",
                  location=(0.0, yr - 0.19, za), bevel=0.028, mat_name="chassis_black", col=col, parent=parent)
    make_cylinder("RearAxle_HL6_PinionNose", radius=0.095, depth=0.22, axis="Y",
                  location=(0.0, yr + 0.24, za + 0.04), bevel=0.015, mat_name="cast_iron_block", col=col, parent=parent)
    make_cylinder("RearAxle_HL6_InputFlange", radius=0.088, depth=0.036, axis="Y",
                  location=(0.0, yr + 0.35, za + 0.04), mat_name="forged_steel", col=col, parent=parent)
    make_box("RearAxle_HL6_MainTube", size=(1.56, 0.165, 0.165),
             location=(0.0, yr, za), bevel=0.025, mat_name="cast_iron_block", col=col, parent=parent)
    make_cylinder("RearAxle_HL6_Spindles", radius=0.068, depth=2.16, axis="X",
                  location=(0.0, yr, za), mat_name="forged_steel", col=col, parent=parent)

    for sgn, tag in ((-1, "L"), (1, "R")):
        xb = sgn * S.FRAME_HALF_W_OUT
        arm_pts = [
            (xb, yr + 0.62, S.Z_FRAME_BOT - 0.06),
            (xb, yr + 0.34, za - 0.08),
            (xb, yr,        za - 0.10),
            (xb, yr - 0.38, za - 0.08),
        ]
        make_tube_along_points(f"RearAirSusp_TrailingArm_{tag}", arm_pts, radius=0.038,
                               segments=10, samples=14, mat_name="forged_steel", col=col, parent=parent)
        make_box(f"RearAirSusp_FrontHanger_{tag}", size=(0.12, 0.16, 0.26),
                 location=(xb, yr + 0.62, S.Z_FRAME_BOT - 0.02), bevel=0.008,
                 mat_name="chassis_black", col=col, parent=parent)
        make_box(f"RearAirSusp_AxleClamp_{tag}", size=(0.14, 0.20, 0.22),
                 location=(xb, yr, za - 0.02), bevel=0.010, mat_name="chassis_black", col=col, parent=parent)

        for dy_bag, btag in ((-0.38, "Rear"), (0.36, "Front")):
            make_cylinder(f"AirSpring_Piston_{tag}_{btag}", radius=0.105, depth=0.12, axis="Z",
                          location=(xb, yr + dy_bag, za - 0.02), mat_name="chassis_black", col=col, parent=parent)
            make_cylinder(f"AirSpring_Bellow_{tag}_{btag}", radius=0.142, depth=0.22, axis="Z",
                          location=(xb, yr + dy_bag, za + 0.14), bevel=0.035,
                          mat_name="rubber_black", col=col, parent=parent)
            make_cylinder(f"AirSpring_TopCap_{tag}_{btag}", radius=0.132, depth=0.06, axis="Z",
                          location=(xb, yr + dy_bag, S.Z_FRAME_BOT + 0.02),
                          mat_name="chassis_black", col=col, parent=parent)

        make_cylinder(f"RearShock_{tag}", radius=0.036, depth=0.44, axis="Z",
                      location=(sgn * 0.56, yr - 0.14, za + 0.18),
                      rotation=(0.0, sgn * 0.18, 0.0), mat_name="shock_yellow", col=col, parent=parent)
        make_box(f"RearShock_Bracket_{tag}", size=(0.16, 0.10, 0.12),
                 location=(sgn * 0.46, yr - 0.14, S.Z_FRAME_BOT + 0.08),
                 mat_name="chassis_black", col=col, parent=parent)

    make_box("RearAxle_VStay_Apex", size=(0.16, 0.14, 0.10),
             location=(0.0, yr + 0.02, za + 0.24), bevel=0.010, mat_name="forged_steel", col=col, parent=parent)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_tube_along_points(
            f"RearAxle_VStay_Arm_{tag}",
            [(0.0, yr + 0.02, za + 0.25), (sgn * S.FRAME_HALF_W_IN, yr + 0.56, S.Z_FRAME_BOT + 0.12)],
            radius=0.026, segments=10, samples=8, mat_name="forged_steel", col=col, parent=parent
        )
    make_tube_along_points(
        "Rear_AntiRollBar",
        [(-0.46, yr, za - 0.06), (-0.48, yr - 0.54, za + 0.18), (0.48, yr - 0.54, za + 0.18), (0.46, yr, za - 0.06)],
        radius=0.024, segments=10, samples=16, mat_name="chassis_black", col=col, parent=parent
    )


def _make_diesel_engine_and_drivetrain(col, root):
    """Продольный V6 OM 501 LA + радиатор/интеркулер + 16-МКПП + КОМ насоса + 2-секционный кардан + выхлоп."""
    ye = S.Y_ENG_CENTER  # +2.730
    zc = S.Z_CRANK_AXIS  # 0.880
    yr = S.Y_RADIATOR    # +3.450

    # --- 1. Двигатель V6 OM 501 LA ---
    make_box("Engine_V6_Crankcase", size=(0.44, 0.86, 0.24),
             location=(0.0, ye, zc - 0.02), bevel=0.022, mat_name="mb_engine_grey", col=col, parent=root)
    for bank_sgn, bank_tag in ((1, "R"), (-1, "L")):
        ba = math.radians(bank_sgn * S.V6_HALF_ANGLE)
        make_box(f"Engine_V6_BlockBank_{bank_tag}", size=(0.24, 0.82, 0.34),
                 location=(bank_sgn * 0.19, ye + (0.015 if bank_sgn < 0 else 0.0), zc + 0.22),
                 rotation=(0.0, ba, 0.0), bevel=0.018, mat_name="mb_engine_grey", col=col, parent=root)
        u_dir = Vector((math.sin(ba), 0.0, math.cos(ba)))
        for idx, yc0 in enumerate(S.Y_CYL_PAIRS):
            yc = yc0 + (S.V6_BANK_STAGGER if bank_sgn < 0 else 0.0)
            c_pos = Vector((0.0, yc, zc)) + u_dir * 0.45
            make_box(f"Engine_CylHead_{bank_tag}_{idx+1}", size=(0.20, 0.19, 0.12),
                     location=c_pos, rotation=(0.0, ba, 0.0), bevel=0.012,
                     mat_name="mb_engine_grey", col=col, parent=root)
            vc_pos = Vector((0.0, yc, zc)) + u_dir * 0.54
            vc = make_box(f"Engine_ValveCover_{bank_tag}_{idx+1}", size=(0.185, 0.175, 0.075),
                          location=vc_pos, rotation=(0.0, ba, 0.0), bevel=0.012,
                          mat_name="valve_cover_v6", col=col, parent=root)
            assign_planar_uv(vc.data, axis="Z")

    make_box("Engine_FrontTimingCase", size=(0.48, 0.09, 0.38),
             location=(0.0, ye + 0.40, zc + 0.08), bevel=0.018, mat_name="cast_aluminum", col=col, parent=root)
    make_box("Engine_RearFlywheelHousing", size=(0.54, 0.11, 0.52),
             location=(0.0, ye - 0.45, zc + 0.02), bevel=0.035, mat_name="cast_aluminum", col=col, parent=root)
    make_box("Engine_OilSump_Main", size=(0.42, 0.82, 0.22),
             location=(0.0, ye - 0.02, zc - 0.22), bevel=0.028, mat_name="chassis_black", col=col, parent=root)
    make_box("Engine_OilSump_DeepBowl", size=(0.38, 0.44, 0.12),
             location=(0.0, ye - 0.18, zc - 0.32), bevel=0.022, mat_name="chassis_black", col=col, parent=root)

    # 4 лапы крепления к лонжеронам рамы (X = ±0.38 -> контакт с полками рамы!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        for dy_m, mtag in ((0.30, "Front"), (-0.36, "Rear")):
            make_box(f"Engine_MountArm_{tag}_{mtag}", size=(0.28, 0.12, 0.12),
                     location=(sgn * 0.29, ye + dy_m, zc - 0.02), bevel=0.010,
                     mat_name="cast_iron_block", col=col, parent=root)
            make_cylinder(f"Engine_RubberMount_{tag}_{mtag}", radius=0.048, depth=0.08, axis="Z",
                          location=(sgn * 0.38, ye + dy_m, zc - 0.06), mat_name="rubber_black", col=col, parent=root)

    # Турбокомпрессор и выпускные коллекторы
    make_box("Turbo_MountPedestal", size=(0.14, 0.18, 0.24),
             location=(0.0, ye - 0.36, zc + 0.40), bevel=0.010, mat_name="exhaust_cast_iron", col=col, parent=root)
    make_cylinder("Turbo_HotHousing", radius=0.11, depth=0.11, segments=24, axis="Y",
                  location=(0.0, ye - 0.41, zc + 0.54), bevel=0.024, mat_name="exhaust_cast_iron", col=col, parent=root)
    make_cylinder("Turbo_ColdCompressor", radius=0.115, depth=0.11, segments=24, axis="Y",
                  location=(0.0, ye - 0.28, zc + 0.54), bevel=0.026, mat_name="machined_aluminum", col=col, parent=root)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_tube_along_points(
            f"Exhaust_Manifold_{tag}",
            [(sgn * 0.38, ye + 0.24, zc + 0.28), (sgn * 0.38, ye - 0.26, zc + 0.34), (sgn * 0.06, ye - 0.41, zc + 0.52)],
            radius=0.040, segments=10, samples=14, mat_name="exhaust_cast_iron", col=col, parent=root
        )

    # --- 2. Передний пакет радиаторов ОЖ + Интеркулер + Вентилятор ---
    zr = 1.14
    make_box("Radiator_FrameOuter", size=(1.02, 0.16, 0.80),
             location=(0.0, yr, zr), bevel=0.015, mat_name="chassis_black", col=col, parent=root)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Radiator_FrameMount_{tag}", size=(0.14, 0.24, 0.22),
                 location=(sgn * S.FRAME_HALF_W_OUT, yr - 0.04, 0.88), mat_name="chassis_black", col=col, parent=root)
    rad_core = make_box("Radiator_MainCore", size=(0.94, 0.085, 0.72),
                        location=(0.0, yr - 0.02, zr), mat_name="intercooler_fins", col=col, parent=root)
    assign_planar_uv(rad_core.data, axis="Y")
    cac_core = make_box("Intercooler_CAC_Core", size=(0.90, 0.075, 0.66),
                        location=(0.0, yr + 0.068, zr), mat_name="intercooler_fins", col=col, parent=root)
    assign_planar_uv(cac_core.data, axis="Y")
    make_hollow_cylinder("Radiator_FanShroud", r_outer=0.345, r_inner=0.320, depth=0.22,
                         segments=32, axis="Y", location=(0.0, yr - 0.16, zc + 0.06),
                         mat_name="trim_black_matte", col=col, parent=root)
    make_cylinder("Engine_FanClutch", radius=0.115, depth=0.26, segments=20, axis="Y",
                  location=(0.0, ye + 0.49, zc + 0.04), mat_name="machined_aluminum", col=col, parent=root)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        make_box(f"Engine_FanBlade_{k+1}", size=(0.24, 0.022, 0.082),
                 location=(0.175 * math.cos(ang), yr - 0.21, zc + 0.04 + 0.175 * math.sin(ang)),
                 rotation=(math.radians(24.0), ang, 0.0), bevel=0.005,
                 mat_name="fan_blade_black", col=col, parent=root)
    make_tube_along_points(
        "Intercooler_Pipe_Hot",
        [(0.06, ye - 0.28, zc + 0.54), (0.44, ye + 0.18, zc + 0.50), (0.44, yr + 0.04, zc + 0.42)],
        radius=0.044, segments=12, samples=14, mat_name="machined_aluminum", col=col, parent=root
    )
    make_tube_along_points(
        "Intercooler_Pipe_Cold",
        [(-0.44, yr + 0.04, zc + 0.42), (-0.44, ye + 0.26, zc + 0.46), (0.0, ye + 0.16, zc + 0.40)],
        radius=0.044, segments=12, samples=14, mat_name="machined_aluminum", col=col, parent=root
    )
    make_cylinder("Engine_Alternator_28V", radius=0.080, depth=0.18, segments=20, axis="Y",
                  location=(0.28, ye + 0.30, zc + 0.10), mat_name="cast_aluminum", col=col, parent=root)
    make_cylinder("Engine_AirCompressor", radius=0.076, depth=0.22, segments=20, axis="Y",
                  location=(-0.28, ye + 0.26, zc + 0.08), mat_name="cast_iron_block", col=col, parent=root)

    # --- 3. 16-МКПП + КОМ (Nebenantrieb) + 2-секционный кардан к мосту HL6 + вал привода пожарного насоса! ---
    make_cylinder("Gbx_Bellhousing", radius=0.255, r_top=0.215, depth=0.30, segments=28, axis="Y",
                  location=(0.0, S.Y_GBX_FRONT - 0.13, zc), bevel=0.015, mat_name="cast_aluminum", col=col, parent=root)
    make_box("Gbx_MainCase", size=(0.44, 0.62, 0.44),
             location=(0.0, S.Y_GBX_FRONT - 0.57, zc - 0.04), bevel=0.032, mat_name="cast_aluminum", col=col, parent=root)
    make_cylinder("Gbx_RangeCase", radius=0.205, r_top=0.145, depth=0.30, segments=24, axis="Y",
                  location=(0.0, S.Y_GBX_REAR + 0.16, zc), bevel=0.018, mat_name="cast_aluminum", col=col, parent=root)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Gbx_MountBracket_{tag}", size=(0.24, 0.14, 0.12),
                 location=(sgn * 0.28, S.Y_GBX_FRONT - 0.60, zc - 0.02), mat_name="chassis_black", col=col, parent=root)

    # Раздаточный редуктор КОМ (PTO Nebenantrieb) для привода заднего пожарного насоса FPN 10-2000!
    make_box("PTO_FirePump_TransferBox", size=(0.26, 0.28, 0.22),
             location=(0.0, S.Y_GBX_REAR - 0.02, zc + 0.14), bevel=0.016,
             mat_name="cast_iron_block", col=col, parent=root)
    # Промежуточная опора 2-секционного карданного вала на центральной поперечине (Y = -0.15)
    p_front = Vector((0.0, S.Y_GBX_REAR, zc))
    p_mid = Vector((0.0, -0.15, 0.76))
    p_rear = Vector((0.0, S.Y_REAR_AXLE + 0.35, S.TIRE_RADIUS + 0.04))
    make_box("Driveshaft_CenterBearing_Bracket", size=(0.76, 0.10, 0.18),
             location=(0.0, -0.15, 0.83), bevel=0.008, mat_name="chassis_black", col=col, parent=root)
    make_cylinder("Driveshaft_CenterBearing", radius=0.088, depth=0.10, segments=20, axis="Y",
                  location=p_mid, mat_name="forged_steel", col=col, parent=root)
    make_tube_along_points("Driveshaft_Section1", [p_front, p_mid], radius=0.056, segments=18, samples=10,
                           mat_name="chassis_black", col=col, parent=root)
    make_tube_along_points("Driveshaft_Section2", [p_mid, p_rear], radius=0.056, segments=18, samples=10,
                           mat_name="chassis_black", col=col, parent=root)
    for utag, upos in (("Front", p_front), ("Rear", p_rear)):
        make_box(f"Driveshaft_Yoke_{utag}", size=(0.13, 0.11, 0.13),
                 location=upos, bevel=0.016, mat_name="forged_steel", col=col, parent=root)

    # Приводной вал КОМ от КПП назад через всю раму к пожарному насосу FPN 10-2000 (Y = +1.05 .. -3.35)!
    make_tube_along_points(
        "PTO_FirePump_DriveShaft",
        [(0.0, S.Y_GBX_REAR - 0.04, zc + 0.12), (0.0, -1.74, 0.94), (0.0, -3.42, 0.98)],
        radius=0.032, segments=12, samples=18, mat_name="forged_steel", col=col, parent=root
    )

    # --- 4. Глушитель, выхлоп, топливный бак 200 л, АКБ 24V и 4 пневморесивера под рамой ---
    # Глушитель + тепловой экран справа под средней частью кабины (Y = 1.25..1.65, X = +0.58)
    make_box("Exhaust_MufflerBox", size=(0.36, 0.48, 0.34),
             location=(0.56, 1.38, 0.68), bevel=0.028, mat_name="exhaust_steel", col=col, parent=root)
    make_box("Exhaust_HeatShield", size=(0.39, 0.42, 0.28),
             location=(0.57, 1.38, 0.70), bevel=0.020, mat_name="heat_shield", col=col, parent=root)
    make_box("Exhaust_MufflerBracket", size=(0.24, 0.14, 0.18),
             location=(0.46, 1.38, 0.84), mat_name="chassis_black", col=col, parent=root)
    make_tube_along_points(
        "Exhaust_Downpipe_ToMuffler",
        [(0.0, ye - 0.44, zc + 0.54), (0.28, ye - 0.64, zc + 0.36), (0.48, 1.72, 0.96), (0.56, 1.56, 0.72)],
        radius=0.048, segments=12, samples=16, mat_name="exhaust_steel", col=col, parent=root
    )
    # Выхлопная труба вниз-наружу перед задней частью рамы (с хромированным наконечником)
    make_tube_along_points(
        "Exhaust_Tailpipe",
        [(0.56, 1.24, 0.56), (0.58, 1.06, 0.42), (0.76, 0.96, 0.36)],
        radius=0.046, segments=14, samples=12, mat_name="chrome", col=col, parent=root
    )

    # Топливный бак 200 л внутри/слева под кабиной расчёта (Y = 0.85..1.62, X = -0.58)
    make_box("FuelTank_Diesel_200L", size=(0.38, 0.78, 0.42),
             location=(-0.58, 1.26, 0.72), bevel=0.032, mat_name="chassis_black", col=col, parent=root)
    for dy_s, stag in ((-0.24, "R"), (0.24, "F")):
        make_box(f"FuelTank_Bracket_{stag}", size=(0.28, 0.08, 0.20),
                 location=(-0.48, 1.26 + dy_s, 0.84), mat_name="chassis_black", col=col, parent=root)

    # 4 пневморесивера тормозной системы и осушитель WABCO внутри лестничной рамы
    for idx, (rx, ry, rz) in enumerate([
        (-0.18, -0.78, 0.82), (0.18, -0.78, 0.82),
        (-0.18, -2.58, 0.82), (0.18, -2.58, 0.82),
    ]):
        make_cylinder(f"AirBrake_Tank_{idx+1}", radius=0.110, depth=0.72, axis="Y",
                      location=(rx, ry, rz), bevel=0.018,
                      mat_name="air_tank_blue" if idx % 2 == 0 else "chassis_black", col=col, parent=root)
        make_box(f"AirTank_Mount_{idx+1}", size=(0.24, 0.08, 0.14),
                 location=(rx * 1.45, ry, rz + 0.06), mat_name="chassis_black", col=col, parent=root)

    # Ящик 24V АКБ внутри рамы перед задним мостом
    make_box("BatteryBox_24V_Chassis", size=(0.56, 0.46, 0.28),
             location=(0.0, 0.22, 0.78), bevel=0.012, mat_name="trim_black_matte", col=col, parent=root)
    make_box("BatteryBox_FrameBracket", size=(0.82, 0.16, 0.12),
             location=(0.0, 0.22, 0.88), mat_name="chassis_black", col=col, parent=root)


def build_chassis_and_engine(root):
    """Собирает лестничную раму, мосты, подвеску, V6 дизель, трансмиссию и навесное оборудование."""
    col = get_or_create_collection("02_Chassis_Engine_Drivetrain")

    # 1. Два лонжерона С-профиля
    _make_c_channel_rail("Frame_MainRail_L", -1, col, root)
    _make_c_channel_rail("Frame_MainRail_R",  1, col, root)

    # 2. 7 силовых поперечин лестничной рамы
    crossmembers = [
        ("Crossmember_1_FrontBumper",  3.71, 0.16, 0.24, 0.88),
        ("Crossmember_2_Radiator",     3.33, 0.14, 0.18, 0.84),
        ("Crossmember_3_CabMid",       1.65, 0.16, 0.20, 0.88),
        ("Crossmember_4_BodyFront",    0.58, 0.16, 0.20, 0.88),
        ("Crossmember_5_MidFrame",    -0.55, 0.14, 0.18, 0.88),
        ("Crossmember_6_RearAxle",    -1.74, 0.16, 0.20, 0.88),
        ("Crossmember_7_RearPump",    -3.74, 0.16, 0.24, 0.88),
    ]
    for cname, cy, clen, ch, cz in crossmembers:
        make_box(cname, size=(S.FRAME_HALF_W_OUT * 2.0 - 0.02, clen, ch),
                 location=(0.0, cy, cz), bevel=0.008, mat_name="chassis_black", col=col, parent=root)

    # 3. Передний и задний мосты с подвеской
    _make_front_axle_and_steering(col, root)
    _make_rear_drive_axle_hl6(col, root)

    # 4. Дизель OM 501 LA, радиатор, КПП, кардан, КОМ насоса, глушитель и пневмосистема
    _make_diesel_engine_and_drivetrain(col, root)

    return col
