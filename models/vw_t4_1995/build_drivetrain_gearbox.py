# -*- coding: utf-8 -*-
"""
Трансмиссия VW T4 2.5 TDI (ACV, 102 л.с.) — усиленная поперечная 5-МКПП VW 02G:
- Двухмассовый маховик (DMF) Ø228 мм, ведомый диск сцепления с 6 демпферными пружинами,
  нажимная корзина с 18 лепестками и выжимной подшипник на левом торце 5-цил. коленвала (X = -0.095);
- Усиленный оребрённый алюминиевый картер 5-МКПП VW 02G (AFK) со стартером и механизмом выбора передач;
- ПОЛНЫЕ ВНУТРЕННОСТИ 5-МКПП 02G ДЛЯ УЧЕБНОГО РАЗРЕЗА:
  первичный вал, вторичный вал, 5 пар шестерён (1..5 передачи), 3 бронзовых синхронизатора с вилками,
  главная пара и дифференциал точно на передней оси (Y = +1.3995);
- Приводные валы РАЗНОЙ ДЛИНЫ (короткий левый и длинный правый с промежуточным валом!) с ШРУСами!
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
    """Строит цилиндрическую шестерню с осью вдоль X и объёмными зубьями."""
    bm = bmesh.new()
    r_root = r_pitch - 0.0034
    r_tip = r_pitch + 0.0030
    r_hub = max(0.013, r_pitch * 0.36)
    hw = width * 0.5
    pts_per_tooth = 4
    n_tot = n_teeth * pts_per_tooth

    ring_l, ring_r, hub_l, hub_r = [], [], [], []
    for i in range(n_tot):
        a = 2.0 * math.pi * i / n_tot
        r = r_tip if (i % pts_per_tooth) in (1, 2) else r_root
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
    """Собирает сцепление DMF, усиленную поперечную 5-МКПП VW 02G и передние приводные валы T4."""
    col = get_or_create_collection("08_Drivetrain_Clutch_02G")

    # Левый торец 5-цил. блока (плоскость маховика): X_loc = -0.260 (X_world = 0.165 - 0.260 = -0.095)!
    x_dmf = -0.260

    # 1. ДВУХМАССОВЫЙ МАХОВИК (DMF) + СЦЕПЛЕНИЕ 2.5 TDI (вращается вместе с crank_piv!)
    make_cylinder("Clutch_DMF_PrimaryMass", radius=0.140, depth=0.024, segments=36,
                  axis="X", location=(x_dmf, 0.0, 0.0), bevel=0.004,
                  mat_name="forged_steel", col=col, parent=crank_piv)
    _make_gear_wheel("Clutch_DMF_StarterRingGear", x_dmf + 0.008, 0.0, 0.0,
                     r_pitch=0.145, width=0.013, n_teeth=44, mat_name="forged_steel",
                     col=col, parent=crank_piv)
    make_cylinder("Clutch_DMF_SecondaryMass", radius=0.128, depth=0.017, segments=32,
                  axis="X", location=(x_dmf - 0.021, 0.0, 0.0), bevel=0.003,
                  mat_name="machined_steel", col=col, parent=crank_piv)

    make_hollow_cylinder("Clutch_FrictionDisc_Lining", r_outer=0.118, r_inner=0.074, depth=0.010,
                         segments=32, axis="X", location=(x_dmf - 0.038, 0.0, 0.0),
                         mat_name="friction_pad", col=col, parent=eng_root)
    make_cylinder("Clutch_FrictionDisc_Hub", radius=0.076, depth=0.015, segments=24,
                  axis="X", location=(x_dmf - 0.038, 0.0, 0.0),
                  mat_name="machined_steel", col=col, parent=eng_root)
    for i_sp in range(6):
        a = 2.0 * math.pi * i_sp / 6.0
        make_cylinder(f"Clutch_DamperSpring_{i_sp+1}", radius=0.0095, depth=0.030, segments=10,
                      axis="Z", location=(x_dmf - 0.038, 0.054 * math.cos(a), 0.054 * math.sin(a)),
                      rotation=(a + math.pi * 0.5, 0.0, 0.0), mat_name="forged_steel",
                      col=col, parent=eng_root)

    make_hollow_cylinder("Clutch_PressurePlate_Cover", r_outer=0.130, r_inner=0.084, depth=0.030,
                         segments=32, axis="X", location=(x_dmf - 0.055, 0.0, 0.0),
                         mat_name="chassis_black", col=col, parent=eng_root)
    for il in range(18):
        a = 2.0 * math.pi * il / 18.0
        make_box(f"Clutch_DiaphragmFinger_{il+1}", size=(0.004, 0.009, 0.054),
                 location=(x_dmf - 0.072, 0.056 * math.cos(a), 0.056 * math.sin(a)),
                 rotation=(a + math.pi * 0.5, 0.16, 0.0), mat_name="forged_steel",
                 col=col, parent=eng_root)
    make_hollow_cylinder("Clutch_Release_Bearing", r_outer=0.034, r_inner=0.019, depth=0.026,
                         segments=22, axis="X", location=(x_dmf - 0.094, 0.0, 0.0),
                         mat_name="machined_steel", col=col, parent=eng_root)

    # 2. УСИЛЕННЫЙ КАРТЕР ПОПЕРЕЧНОЙ 5-МКПП VW 02G (AFK — от X_loc = -0.25 до -0.66!)
    make_cylinder("Gearbox_02G_Bellhousing", radius=0.168, depth=0.145, segments=32,
                  axis="X", location=(x_dmf - 0.062, 0.0, 0.0), bevel=0.015,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("Gearbox_02G_MainCase", size=(0.270, 0.245, 0.235),
             location=(x_dmf - 0.240, -0.042, -0.015), bevel=0.028,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Gearbox_02G_5thGear_EndCover", radius=0.094, depth=0.052, segments=24,
                  axis="X", location=(x_dmf - 0.380, -0.032, -0.010), bevel=0.012,
                  mat_name="chassis_black", col=col, parent=eng_root)
    make_cylinder("Gearbox_02G_DiffCase", radius=0.115, depth=0.175, segments=26,
                  axis="X", location=(x_dmf - 0.155, -0.175, -0.048), bevel=0.015,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Starter_Motor_Main", radius=0.044, depth=0.175, segments=20,
                  axis="X", location=(x_dmf - 0.125, 0.160, 0.038), bevel=0.006,
                  mat_name="chassis_black", col=col, parent=eng_root)
    make_cylinder("Starter_Solenoid", radius=0.028, depth=0.110, segments=16,
                  axis="X", location=(x_dmf - 0.110, 0.192, 0.086), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_cylinder("Gearbox_02G_ShiftTower", radius=0.036, depth=0.105, segments=18,
                  axis="Z", location=(x_dmf - 0.195, -0.022, 0.145), bevel=0.005,
                  mat_name="cast_aluminum", col=col, parent=eng_root)

    # 3. ВНУТРЕННИЕ ВАЛЫ, 5 ПАР ШЕСТЕРЁН, 3 БРОНЗОВЫХ СИНХРОНИЗАТОРА И ДИФФЕРЕНЦИАЛ 5-МКПП VW 02G!
    y_in, z_in = 0.0, 0.0
    y_out, z_out = -0.078, -0.036
    make_cylinder("GBX_02G_InputShaft", radius=0.014, depth=0.395, segments=18,
                  axis="X", location=(x_dmf - 0.210, y_in, z_in),
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_cylinder("GBX_02G_OutputShaft", radius=0.016, depth=0.320, segments=18,
                  axis="X", location=(x_dmf - 0.245, y_out, z_out),
                  mat_name="machined_steel", col=col, parent=eng_root)

    dist_ax = math.hypot(y_out - y_in, z_out - z_in)
    gear_ratios = [
        ("1st", x_dmf - 0.142, 0.024, 16, 38),
        ("2nd", x_dmf - 0.186, 0.032, 20, 34),
        ("3rd", x_dmf - 0.238, 0.040, 24, 30),
        ("4th", x_dmf - 0.282, 0.048, 28, 26),
        ("5th", x_dmf - 0.358, 0.055, 34, 22),
    ]
    for gtag, gx, r_in, t_in, t_out in gear_ratios:
        r_out = dist_ax - r_in
        _make_gear_wheel(f"GBX_02G_Gear_{gtag}_Input", gx, y_in, z_in,
                         r_pitch=r_in, width=0.021, n_teeth=t_in,
                         mat_name="machined_steel", col=col, parent=eng_root)
        _make_gear_wheel(f"GBX_02G_Gear_{gtag}_Output", gx, y_out, z_out,
                         r_pitch=r_out, width=0.021, n_teeth=t_out,
                         mat_name="machined_steel", col=col, parent=eng_root)

    for sname, sx, sy, sz, sr in [
        ("Synchro_1_2", x_dmf - 0.164, y_out, z_out, 0.044),
        ("Synchro_3_4", x_dmf - 0.260, y_in,  z_in,  0.040),
        ("Synchro_5",   x_dmf - 0.332, y_in,  z_in,  0.038),
    ]:
        make_hollow_cylinder(f"GBX_02G_{sname}_BronzeRing", r_outer=sr, r_inner=sr - 0.012,
                             depth=0.017, segments=26, axis="X", location=(sx, sy, sz),
                             mat_name="synchro_bronze", col=col, parent=eng_root)
        make_box(f"GBX_02G_{sname}_ShiftFork", size=(0.013, 0.068, 0.078),
                 location=(sx, sy + 0.012, sz + 0.058), bevel=0.003,
                 mat_name="forged_steel", col=col, parent=eng_root)

    _make_gear_wheel("GBX_02G_FinalDrive_RingGear", x_dmf - 0.120, -0.175, -0.048,
                     r_pitch=0.094, width=0.024, n_teeth=42, mat_name="forged_steel",
                     col=col, parent=eng_root)
    make_cylinder("GBX_02G_Differential_Carrier", radius=0.066, depth=0.125, segments=22,
                  axis="X", location=(x_dmf - 0.158, -0.175, -0.048), bevel=0.008,
                  mat_name="cast_iron_block", col=col, parent=eng_root)

    # 4. ПРИВОДНЫЕ ВАЛЫ РАЗНОЙ ДЛИНЫ (ШРУСы VW T4 02G) НА ПЕРЕДНЮЮ ОСЬ Y = +1.3995!
    # Справа у 02G идёт промежуточный вал с подвесным подшипником на блоке + ШРУС к правому кулаку!
    for stag, x_in_cv, x_out_cv, r_shaft in [
        ("L", -0.220, -0.700, 0.018),
        ("R", -0.055,  0.700, 0.023),
    ]:
        p_in = Vector((x_in_cv, S.Y_FRONT_AXLE, S.Z_GBX_DIFF))
        p_out = Vector((x_out_cv, S.Y_FRONT_AXLE, S.TIRE_RADIUS))
        make_cylinder(f"CV_InnerFlange_{stag}", radius=0.052, depth=0.040, segments=20,
                      axis="X", location=p_in, mat_name="forged_steel", col=col, parent=root_parent)
        make_cylinder(f"CV_InnerBoot_{stag}", radius=0.046, depth=0.092, segments=18,
                      axis="X", location=p_in + Vector((math.copysign(0.058, x_out_cv - x_in_cv), 0.0, 0.0)),
                      bevel=0.015, mat_name="rubber_black", col=col, parent=root_parent)
        make_tube_along_points(f"DriveShaft_Axle_{stag}", [p_in, p_out], radius=r_shaft,
                               segments=14, samples=8, mat_name="chassis_black",
                               col=col, parent=root_parent)
        make_cylinder(f"CV_OuterBoot_{stag}", radius=0.044, depth=0.086, segments=18,
                      axis="X", location=p_out - Vector((math.copysign(0.060, x_out_cv - x_in_cv), 0.0, 0.0)),
                      bevel=0.015, mat_name="rubber_black", col=col, parent=root_parent)
        make_cylinder(f"CV_OuterJoint_{stag}", radius=0.048, depth=0.050, segments=18,
                      axis="X", location=p_out - Vector((math.copysign(0.015, x_out_cv - x_in_cv), 0.0, 0.0)),
                      mat_name="forged_steel", col=col, parent=root_parent)
    # Промежуточная опора правого длинного приводного вала VW 02G
    make_box("Right_DriveShaft_IntermediateSupport", size=(0.060, 0.088, 0.088),
             location=(0.24, S.Y_FRONT_AXLE, S.Z_GBX_DIFF + 0.020), bevel=0.006,
             mat_name="cast_aluminum", col=col, parent=root_parent)
