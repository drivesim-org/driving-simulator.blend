# -*- coding: utf-8 -*-
"""
Трансмиссия Opel Corsa B 1.5 TD (Isuzu X15DT, GM4200) — поперечная компоновка FWD:
- Маховик (на crank_piv) с зубчатым венцом стартера, ведомый диск сцепления с 6 демпферными пружинами,
  нажимная корзина с 18 лепестками диафрагменной пружины и выжимной подшипник;
- Поперечная 5-ступенчатая МКПП Opel F15 (алюминиевый колокол, основной картер, торцевая крышка 5-й передачи,
  картер дифференциала, верхний механизм выбора передач «вертолёт» Opel и стартер);
- Полные внутренности 5-МКПП Opel F15 для учебного разреза:
  первичный вал, вторичный вал, 5 пар шестерён (1..5 передачи), 3 бронзовых синхронизатора с вилками,
  главная пара и дифференциал;
- 2 передние приводные полуоси разной длины (короткая левая + длинная правая) со внутренними и наружными ШРУСами!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, create_mesh_object,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
)


def _make_gear_wheel(name, x_loc, y_loc, z_loc, r_pitch, width, n_teeth, mat_name, col, parent):
    """Строит настоящую цилиндрическую шестерню с осью вдоль X и объёмными зубьями."""
    bm = bmesh.new()
    r_root = r_pitch - 0.0032
    r_tip = r_pitch + 0.0028
    r_hub = max(0.012, r_pitch * 0.36)
    hw = width * 0.5
    pts_per_tooth = 4
    n_tot = n_teeth * pts_per_tooth

    ring_l, ring_r = [], []
    hub_l, hub_r = [], []
    for i in range(n_tot):
        a = 2.0 * math.pi * i / n_tot
        phase = i % pts_per_tooth
        r = r_tip if phase in (1, 2) else r_root
        ca, sa = math.cos(a), math.sin(a)
        ring_l.append(bm.verts.new(Vector((x_loc - hw, y_loc + r * ca, z_loc + r * sa))))
        ring_r.append(bm.verts.new(Vector((x_loc + hw, y_loc + r * ca, z_loc + r * sa))))
        hub_l.append(bm.verts.new(Vector((x_loc - hw, y_loc + r_hub * ca, z_loc + r_hub * sa))))
        hub_r.append(bm.verts.new(Vector((x_loc + hw, y_loc + r_hub * ca, z_loc + r_hub * sa))))

    for i in range(n_tot):
        j = (i + 1) % n_tot
        bm.faces.new((ring_l[i], ring_l[j], ring_r[j], ring_r[i]))
        bm.faces.new((ring_l[i], hub_l[i], hub_l[j], ring_l[j]))
        bm.faces.new((ring_r[j], hub_r[j], hub_r[i], ring_r[i]))
        bm.faces.new((hub_l[i], hub_r[i], hub_r[j], hub_l[j]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=False, edge_split_deg=None)


def build_drivetrain_and_gearbox(root_parent, eng_root, crank_piv):
    """Собирает маховик, сцепление, поперечную 5-МКПП Opel F15 (в разрезе!) и 2 передние приводные полуоси."""
    col = get_or_create_collection("08_Drivetrain_Clutch_OpelF15")

    x_fw = -0.215  # левый торец 4-цилиндрового блока X15DT (X_world = -0.080)

    # 1. МАХОВИК + СЦЕПЛЕНИЕ OPEL F15 (200 мм, вращается вместе с crank_piv!)
    make_cylinder("Clutch_Flywheel_Main", radius=0.130, depth=0.022, segments=36,
                  axis="X", location=(x_fw, 0.0, 0.0), bevel=0.004,
                  mat_name="forged_steel", col=col, parent=crank_piv)
    _make_gear_wheel("Clutch_Flywheel_StarterRingGear", x_fw + 0.008, 0.0, 0.0,
                     r_pitch=0.135, width=0.012, n_teeth=42, mat_name="forged_steel",
                     col=col, parent=crank_piv)
    make_cylinder("Clutch_Flywheel_FrictionFace", radius=0.118, depth=0.014, segments=32,
                  axis="X", location=(x_fw - 0.018, 0.0, 0.0), bevel=0.003,
                  mat_name="machined_steel", col=col, parent=crank_piv)

    # Ведомый диск сцепления с фрикционной накладкой и 6 демпферными пружинами
    make_hollow_cylinder("Clutch_FrictionDisc_Lining", r_outer=0.108, r_inner=0.068, depth=0.009,
                         segments=32, axis="X", location=(x_fw - 0.034, 0.0, 0.0),
                         mat_name="friction_pad", col=col, parent=eng_root)
    make_cylinder("Clutch_FrictionDisc_Hub", radius=0.070, depth=0.014, segments=24,
                  axis="X", location=(x_fw - 0.034, 0.0, 0.0),
                  mat_name="machined_steel", col=col, parent=eng_root)
    for i_sp in range(6):
        a = 2.0 * math.pi * i_sp / 6.0
        make_cylinder(f"Clutch_DamperSpring_{i_sp+1}", radius=0.0085, depth=0.026, segments=10,
                      axis="Z", location=(x_fw - 0.034, 0.048 * math.cos(a), 0.048 * math.sin(a)),
                      rotation=(a + math.pi * 0.5, 0.0, 0.0), mat_name="forged_steel",
                      col=col, parent=eng_root)

    # Нажимная корзина + 18 лепестков диафрагменной пружины + выжимной подшипник
    make_hollow_cylinder("Clutch_PressurePlate_Cover", r_outer=0.120, r_inner=0.078, depth=0.026,
                         segments=32, axis="X", location=(x_fw - 0.050, 0.0, 0.0),
                         mat_name="chassis_black", col=col, parent=eng_root)
    for il in range(18):
        a = 2.0 * math.pi * il / 18.0
        make_box(f"Clutch_DiaphragmFinger_{il+1}", size=(0.004, 0.009, 0.048),
                 location=(x_fw - 0.064, 0.050 * math.cos(a), 0.050 * math.sin(a)),
                 rotation=(a + math.pi * 0.5, 0.16, 0.0), mat_name="forged_steel",
                 col=col, parent=eng_root)
    make_hollow_cylinder("Clutch_Release_Bearing", r_outer=0.030, r_inner=0.017, depth=0.024,
                         segments=22, axis="X", location=(x_fw - 0.084, 0.0, 0.0),
                         mat_name="machined_steel", col=col, parent=eng_root)

    # 2. АЛЮМИНИЕВЫЙ КАРТЕР ПОПЕРЕЧНОЙ 5-МКПП OPEL F15
    make_cylinder("Gearbox_F15_Bellhousing", radius=0.155, depth=0.130, segments=32,
                  axis="X", location=(x_fw - 0.056, 0.0, 0.0), bevel=0.014,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("Gearbox_F15_MainCase", size=(0.240, 0.222, 0.214),
             location=(x_fw - 0.220, -0.030, -0.010), bevel=0.024,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Gearbox_F15_5thGear_EndCover", radius=0.084, depth=0.046, segments=24,
                  axis="X", location=(x_fw - 0.344, -0.024, -0.005), bevel=0.012,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Gearbox_F15_DiffCase", radius=0.102, depth=0.160, segments=26,
                  axis="X", location=(x_fw - 0.142, -0.102, -0.008), bevel=0.014,
                  mat_name="cast_aluminum", col=col, parent=eng_root)

    # Стартер 1.5 TD + фирменная верхняя турель-кулиса переключения передач Opel F15!
    make_cylinder("Starter_Motor_Main", radius=0.040, depth=0.158, segments=20,
                  axis="X", location=(x_fw - 0.115, 0.148, 0.032), bevel=0.006,
                  mat_name="chassis_black", col=col, parent=eng_root)
    make_cylinder("Starter_Solenoid", radius=0.024, depth=0.100, segments=16,
                  axis="X", location=(x_fw - 0.102, 0.176, 0.078), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_box("Gearbox_F15_ShiftTurret", size=(0.110, 0.095, 0.072),
             location=(x_fw - 0.185, -0.015, 0.128), bevel=0.010,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("Gearbox_F15_ShiftLinkageArm", size=(0.078, 0.042, 0.024),
             location=(x_fw - 0.175, -0.045, 0.172), bevel=0.005,
             mat_name="forged_steel", col=col, parent=eng_root)
    make_tube_along_points("Shifter_Rod_F15",
                           [(x_fw - 0.175, -0.055, 0.170),
                            (x_fw - 0.125, -0.290, 0.120),
                            (-0.12, -0.455, 0.080)],
                           radius=0.0075, segments=8, samples=12,
                           mat_name="forged_steel", col=col, parent=eng_root)

    # 3. ВНУТРЕННОСТИ 5-МКПП OPEL F15 ДЛЯ РАЗРЕЗА: ВАЛЫ, 5 ПАР ШЕСТЕРЁН, 3 СИНХРОНИЗАТОРА, ДИФФЕРЕНЦИАЛ!
    y_in, z_in = 0.0, 0.0
    y_out, z_out = -0.070, -0.030
    make_cylinder("GBX_F15_InputShaft", radius=0.0125, depth=0.355, segments=18,
                  axis="X", location=(x_fw - 0.192, y_in, z_in),
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_cylinder("GBX_F15_OutputShaft", radius=0.0145, depth=0.288, segments=18,
                  axis="X", location=(x_fw - 0.224, y_out, z_out),
                  mat_name="machined_steel", col=col, parent=eng_root)

    dist_ax = math.hypot(y_out - y_in, z_out - z_in)
    gear_ratios = [
        ("1st", x_fw - 0.132, 0.021, 16, 36),
        ("2nd", x_fw - 0.172, 0.028, 20, 32),
        ("3rd", x_fw - 0.220, 0.036, 24, 28),
        ("4th", x_fw - 0.260, 0.043, 28, 24),
        ("5th", x_fw - 0.328, 0.049, 32, 20),
    ]
    for gtag, gx, r_in, t_in, t_out in gear_ratios:
        r_out = dist_ax - r_in
        _make_gear_wheel(f"GBX_F15_Gear_{gtag}_Input", gx, y_in, z_in,
                         r_pitch=r_in, width=0.018, n_teeth=t_in,
                         mat_name="machined_steel", col=col, parent=eng_root)
        _make_gear_wheel(f"GBX_F15_Gear_{gtag}_Output", gx, y_out, z_out,
                         r_pitch=r_out, width=0.018, n_teeth=t_out,
                         mat_name="machined_steel", col=col, parent=eng_root)

    synchros = [
        ("Synchro_1_2", x_fw - 0.152, y_out, z_out, 0.040),
        ("Synchro_3_4", x_fw - 0.240, y_in,  z_in,  0.037),
        ("Synchro_5",   x_fw - 0.305, y_in,  z_in,  0.035),
    ]
    for sname, sx, sy, sz, sr in synchros:
        make_hollow_cylinder(f"GBX_F15_{sname}_BronzeRing", r_outer=sr, r_inner=sr - 0.010,
                             depth=0.015, segments=26, axis="X", location=(sx, sy, sz),
                             mat_name="synchro_bronze", col=col, parent=eng_root)
        make_box(f"GBX_F15_{sname}_ShiftFork", size=(0.012, 0.062, 0.072),
                 location=(sx, sy + 0.012, sz + 0.052), bevel=0.003,
                 mat_name="forged_steel", col=col, parent=eng_root)

    _make_gear_wheel("GBX_F15_FinalDrive_RingGear", x_fw - 0.110, -0.102, -0.012,
                     r_pitch=0.085, width=0.021, n_teeth=40, mat_name="forged_steel",
                     col=col, parent=eng_root)
    make_cylinder("GBX_F15_Differential_Carrier", radius=0.060, depth=0.112, segments=22,
                  axis="X", location=(x_fw - 0.145, -0.102, -0.012), bevel=0.008,
                  mat_name="cast_iron_block", col=col, parent=eng_root)

    # 4. ДВЕ ПЕРЕДНИЕ ПРИВОДНЫЕ ПОЛУОСИ РАЗНОЙ ДЛИНЫ (КОРОТКАЯ ЛЕВАЯ + ДЛИННАЯ ПРАВАЯ) СО ШРУСАМИ!
    driveshafts = [
        ("L", -0.165, -0.608, 0.015),  # короткий левый вал
        ("R", -0.035,  0.608, 0.019),  # длинный правый вал
    ]
    for stag, x_in_cv, x_out_cv, r_shaft in driveshafts:
        p_in = Vector((x_in_cv, S.Y_FRONT_AXLE, S.Z_GBX_DIFF))
        p_out = Vector((x_out_cv, S.Y_FRONT_AXLE, S.TIRE_RADIUS))
        make_cylinder(f"CV_InnerFlange_{stag}", radius=0.046, depth=0.036, segments=20,
                      axis="X", location=p_in, mat_name="forged_steel", col=col, parent=root_parent)
        make_cylinder(f"CV_InnerBoot_{stag}", radius=0.042, depth=0.084, segments=18,
                      axis="X", location=p_in + Vector((math.copysign(0.052, x_out_cv - x_in_cv), 0.0, 0.0)),
                      bevel=0.014, mat_name="rubber_black", col=col, parent=root_parent)
        make_tube_along_points(f"DriveShaft_Axle_{stag}", [p_in, p_out], radius=r_shaft,
                               segments=14, samples=8, mat_name="chassis_black",
                               col=col, parent=root_parent)
        make_cylinder(f"CV_OuterBoot_{stag}", radius=0.040, depth=0.080, segments=18,
                      axis="X", location=p_out - Vector((math.copysign(0.056, x_out_cv - x_in_cv), 0.0, 0.0)),
                      bevel=0.014, mat_name="rubber_black", col=col, parent=root_parent)
        make_cylinder(f"CV_OuterJoint_{stag}", radius=0.044, depth=0.046, segments=18,
                      axis="X", location=p_out - Vector((math.copysign(0.014, x_out_cv - x_in_cv), 0.0, 0.0)),
                      mat_name="forged_steel", col=col, parent=root_parent)
