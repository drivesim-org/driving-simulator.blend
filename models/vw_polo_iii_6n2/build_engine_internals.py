# -*- coding: utf-8 -*-
"""
ПОПЕРЕЧНЫЙ 3-ЦИЛИНДРОВЫЙ ТУРБОДИЗЕЛЬ VW 1.4 TDI PD (код AMF, 75 л.с., 2000 г., насос-форсунки Pumpe-Düse!) —
уникальный учебный макет для VW Polo III GP (6N2) и обучения автомехаников:
- 3 цилиндра (79.5 x 95.5 мм = 1422 см³ — ровно 3/4 от легендарного 1.9 TDI!),
- кривошипы коленвала разнесены строго через 120° (0°, 120°, 240°), 4 коренные шейки + 6 противовесов;
- нижний БАЛАНСИРНЫЙ ВАЛ с цепным приводом (фирменная особенность 3-цилиндрового AMF для гашения вибраций!);
- 6-клапанная ГБЦ (2 клапана на цилиндр) + 3 НАСОС-ФОРСУНКИ Pumpe-Düse с приводом от 3 кулачков и коромысел распредвала;
- тандемный топливно-вакуумный насос (Tandempumpe) на левом торце ГБЦ (вместо роторного ТНВД VP37!);
- привод ГРМ на правом торце (+X) с зубчатым ремнём, помпой и роликами!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points,
)


def build_engine_internals(root_parent):
    """Собирает 3-цилиндровый 1.4 TDI PD (AMF) с балансирным валом и 3 насос-форсунками Pumpe-Düse."""
    col = get_or_create_collection("06_Engine_14TDI_AMF_Internals")

    tilt_back = math.radians(12.0)
    eng_root = make_empty("Engine_14TDI_AMF_Root",
                          location=(S.X_ENG_CENTER, S.Y_ENG_CENTER, S.Z_CRANK_AXIS),
                          rotation=(tilt_back, 0.0, 0.0), col=col, parent=root_parent, size=0.03)
    crank_piv = make_empty("Engine_Crank_Pivot",
                           location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                           col=col, parent=eng_root, size=0.025)

    # Локальные координаты X трёх цилиндров (шаг 88 мм: Цил.1 на +X у ГРМ, Цил.2 в центре, Цил.3 на -X у КПП!)
    cyl_xs = [S.CYL_PITCH, 0.0, -S.CYL_PITCH]  # [+0.088, 0.000, -0.088]

    # 1. КОМПАКТНЫЙ 3-ЦИЛИНДРОВЫЙ ЧУГУННЫЙ БЛОК AMF + ПОДДОН С МОДУЛЕМ БАЛАНСИРНОГО ВАЛА!
    make_box("Engine_CastIron_Block", size=(0.315, 0.168, 0.218),
             location=(0.0, 0.0, 0.145), bevel=0.012,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    make_box("Engine_Crankcase_Skirt", size=(0.320, 0.188, 0.072),
             location=(0.0, 0.0, 0.015), bevel=0.010,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    make_box("Engine_OilPan_Aluminum", size=(0.310, 0.184, 0.098),
             location=(0.0, 0.005, -0.070), bevel=0.018,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Engine_OilPan_DrainPlug", radius=0.010, depth=0.014, segments=6,
                  axis="Y", location=(0.02, -0.092, -0.100),
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_box("Engine_OilLevel_Sensor", size=(0.044, 0.044, 0.018),
             location=(0.06, 0.01, -0.120), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=eng_root)
    make_box("Engine_OilCooler_HeatExchanger", size=(0.076, 0.056, 0.056),
             location=(-0.072, 0.112, 0.065), bevel=0.006,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Engine_OilFilter_Housing", radius=0.039, depth=0.118, segments=22,
                  axis="Z", location=(-0.072, 0.118, 0.145), bevel=0.006,
                  mat_name="trim_black_matte", col=col, parent=eng_root)

    # 2. 3-ЦИЛИНДРОВЫЙ КОЛЕНВАЛ (4 коренные шейки, 3 кривошипа через 120°!) + БАЛАНСИРНЫЙ ВАЛ AMF!
    r_crank = S.CYL_STROKE * 0.5  # 0.04775 м
    for im, xm in enumerate([0.132, 0.044, -0.044, -0.132]):
        make_cylinder(f"Crank_MainJournal_{im+1}", radius=0.027, depth=0.024, segments=20,
                      axis="X", location=(xm, 0.0, 0.0), mat_name="machined_steel",
                      col=col, parent=crank_piv)
    make_cylinder("Crank_Nose_TimingSide", radius=0.020, depth=0.095, segments=18,
                  axis="X", location=(0.175, 0.0, 0.0), mat_name="machined_steel",
                  col=col, parent=crank_piv)
    make_cylinder("Crank_Flange_FlywheelSide", radius=0.042, depth=0.068, segments=22,
                  axis="X", location=(-0.168, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=crank_piv)

    # Фирменный НИЖНИЙ БАЛАНСИРНЫЙ ВАЛ 1.4 TDI AMF (противофазное гашение 1-го порядка 3 цилиндров!)
    make_cylinder("BalanceShaft_AMF_Core", radius=0.015, depth=0.280, segments=16,
                  axis="X", location=(0.0, 0.052, -0.062), mat_name="forged_steel",
                  col=col, parent=eng_root)
    for xb, btag in [(0.085, "R"), (-0.085, "L")]:
        make_box(f"BalanceShaft_Weight_{btag}", size=(0.048, 0.036, 0.034),
                 location=(xb, 0.052, -0.072), bevel=0.006,
                 mat_name="cast_iron_block", col=col, parent=eng_root)
    make_cylinder("BalanceShaft_DriveSprocket", radius=0.024, depth=0.016, segments=20,
                  axis="X", location=(0.148, 0.052, -0.062), mat_name="forged_steel",
                  col=col, parent=eng_root)
    make_cylinder("Crank_BalanceChain_Sprocket", radius=0.026, depth=0.016, segments=20,
                  axis="X", location=(0.148, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=crank_piv)
    make_tube_along_points("BalanceShaft_DriveChain",
                           [(0.148, -0.022, 0.012), (0.148, 0.025, 0.014),
                            (0.148, 0.074, -0.055), (0.148, 0.045, -0.084), (0.148, -0.018, -0.022)],
                           radius=0.0045, segments=6, samples=18, closed=True,
                           mat_name="machined_steel", col=col, parent=eng_root)

    # Порядок работы 1-2-3 через 240° (кривошипы через 120°: 0°, 120°, 240°!)
    phases = [0.0, 2.0 * math.pi / 3.0, 4.0 * math.pi / 3.0]
    rod_len = 0.144

    for idx, (xc, ph) in enumerate(zip(cyl_xs, phases)):
        cname = f"Cyl{idx+1}"
        make_hollow_cylinder(f"{cname}_Liner", r_outer=S.CYL_BORE * 0.5 + 0.004,
                             r_inner=S.CYL_BORE * 0.5, depth=0.175, segments=28,
                             axis="Z", location=(xc, 0.0, 0.165),
                             mat_name="machined_steel", col=col, parent=eng_root)

        py_pin = r_crank * math.sin(ph)
        pz_pin = r_crank * math.cos(ph)
        make_cylinder(f"{cname}_CrankPin", radius=0.023, depth=0.032, segments=18,
                      axis="X", location=(xc, py_pin, pz_pin), mat_name="machined_steel",
                      col=col, parent=crank_piv)
        for sgn_w, wtag in [(-1, "L"), (1, "R")]:
            make_box(f"{cname}_Counterweight_{wtag}", size=(0.015, 0.062, 0.105),
                     location=(xc + sgn_w * 0.026, -py_pin * 0.45, -pz_pin * 0.45),
                     bevel=0.006, mat_name="forged_steel", col=col, parent=crank_piv)

        z_wrist = pz_pin + math.sqrt(max(0.001, rod_len ** 2 - py_pin ** 2))
        make_cylinder(f"{cname}_Piston_Skirt", radius=S.CYL_BORE * 0.492, depth=0.068, segments=28,
                      axis="Z", location=(xc, 0.0, z_wrist + 0.012), bevel=0.002,
                      mat_name="machined_aluminum", col=col, parent=eng_root)
        make_hollow_cylinder(f"{cname}_Piston_OmegaBowl", r_outer=S.CYL_BORE * 0.490,
                             r_inner=0.021, depth=0.016, segments=24, axis="Z",
                             location=(xc, 0.0, z_wrist + 0.044),
                             mat_name="machined_aluminum", col=col, parent=eng_root)
        for ir, dz_r in enumerate([0.038, 0.031, 0.024]):
            make_hollow_cylinder(f"{cname}_PistonRing_{ir+1}", r_outer=S.CYL_BORE * 0.498,
                                 r_inner=S.CYL_BORE * 0.465, depth=0.0025, segments=24,
                                 axis="Z", location=(xc, 0.0, z_wrist + dz_r),
                                 mat_name="forged_steel", col=col, parent=eng_root)
        make_cylinder(f"{cname}_WristPin", radius=0.012, depth=0.064, segments=14,
                      axis="X", location=(xc, 0.0, z_wrist),
                      mat_name="machined_steel", col=col, parent=eng_root)
        p_big = Vector((xc, py_pin, pz_pin))
        p_sml = Vector((xc, 0.0, z_wrist))
        make_tube_along_points(f"{cname}_ConRod_Beam", [p_big, p_sml], radius=0.010, segments=8,
                               samples=4, mat_name="forged_steel", col=col, parent=eng_root)
        make_cylinder(f"{cname}_ConRod_BigEnd", radius=0.031, depth=0.028, segments=18,
                      axis="X", location=p_big, mat_name="forged_steel", col=col, parent=eng_root)

    # 3. АЛЮМИНИЕВАЯ 6-КЛАПАННАЯ ГБЦ 1.4 TDI PD + ПРОКЛАДКА + КЛАПАННАЯ КРЫШКА!
    make_box("Engine_HeadGasket_MLS", size=(0.320, 0.174, 0.004),
             location=(0.0, 0.0, 0.256), mat_name="copper", col=col, parent=eng_root)
    make_box("Engine_CylinderHead_8V", size=(0.324, 0.180, 0.104),
             location=(0.0, 0.0, 0.310), bevel=0.010,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("Engine_ValveCover_TDI", size=(0.318, 0.158, 0.054),
             location=(0.0, 0.0, 0.388), bevel=0.014,
             mat_name="chassis_black", col=col, parent=eng_root)
    make_cylinder("Engine_OilFiller_Neck", radius=0.026, depth=0.042, segments=18,
                  axis="Z", location=(-0.115, -0.042, 0.425), bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=eng_root)
    make_cylinder("Engine_OilFiller_Cap", radius=0.028, depth=0.016, segments=20,
                  axis="Z", location=(-0.115, -0.042, 0.450), bevel=0.003,
                  mat_name="trim_black_matte", col=col, parent=eng_root)

    # 4. РАСПРЕДВАЛ С КУЛАЧКАМИ КЛАПАНОВ И НАСОС-ФОРСУНОК + 3 НАСОС-ФОРСУНКИ PUMPE-DÜSE + КОРОМЫСЛА!
    make_cylinder("Engine_Camshaft_Shaft", radius=0.014, depth=0.390, segments=18,
                  axis="X", location=(0.028, 0.0, 0.362), mat_name="machined_steel",
                  col=col, parent=eng_root)
    # Ось коромысел насос-форсунок (Pumpe-Düse Rocker Shaft) над распредвалом!
    make_cylinder("PD_RockerArm_Shaft", radius=0.011, depth=0.265, segments=14,
                  axis="X", location=(0.0, 0.044, 0.394), mat_name="forged_steel",
                  col=col, parent=eng_root)
    for idx, xc in enumerate(cyl_xs):
        for iv, dx_v in enumerate([-0.022, 0.022]):
            vtag = "In" if iv == 0 else "Ex"
            make_box(f"Cyl{idx+1}_CamLobe_{vtag}", size=(0.011, 0.028, 0.044),
                     location=(xc + dx_v, 0.0, 0.362),
                     rotation=(idx * 2.09 + iv * 1.4, 0.0, 0.0), bevel=0.006,
                     mat_name="machined_steel", col=col, parent=eng_root)
            make_cylinder(f"Cyl{idx+1}_ValveStem_{vtag}", radius=0.0035, depth=0.092, segments=10,
                          axis="Z", location=(xc + dx_v, 0.0, 0.305),
                          mat_name="machined_steel", col=col, parent=eng_root)
            make_cylinder(f"Cyl{idx+1}_ValveHead_{vtag}", radius=0.0165 if iv == 0 else 0.0145,
                          depth=0.005, segments=16, axis="Z", location=(xc + dx_v, 0.0, 0.258),
                          mat_name="forged_steel", col=col, parent=eng_root)
            make_hollow_cylinder(f"{cname if False else f'Cyl{idx+1}'}_ValveSpring_{vtag}",
                                 r_outer=0.013, r_inner=0.009, depth=0.036, segments=14,
                                 axis="Z", location=(xc + dx_v, 0.0, 0.326),
                                 mat_name="forged_steel", col=col, parent=eng_root)
        # Кулачок привода насос-форсунки (Bosch PD, 2050 бар!) + коромысло + корпус насос-форсунки!
        make_box(f"Cyl{idx+1}_PD_CamLobe", size=(0.014, 0.032, 0.052),
                 location=(xc, 0.0, 0.362), rotation=(idx * 2.09, 0.0, 0.0), bevel=0.006,
                 mat_name="forged_steel", col=col, parent=eng_root)
        make_box(f"Cyl{idx+1}_PD_RockerArm", size=(0.016, 0.072, 0.018),
                 location=(xc, 0.024, 0.394), bevel=0.004,
                 mat_name="forged_steel", col=col, parent=eng_root)
        make_cylinder(f"Cyl{idx+1}_PumpeDuese_UnitInjector", radius=0.013, depth=0.118, segments=14,
                      axis="Z", location=(xc, 0.048, 0.338),
                      mat_name="machined_steel", col=col, parent=eng_root)
        make_box(f"Cyl{idx+1}_PD_SolenoidHead", size=(0.024, 0.028, 0.024),
                 location=(xc, 0.058, 0.382), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=eng_root)
        make_cylinder(f"Cyl{idx+1}_GlowPlug", radius=0.005, depth=0.072, segments=10,
                      axis="Z", location=(xc + 0.018, 0.074, 0.312), rotation=(-0.65, 0.0, 0.0),
                      mat_name="copper", col=col, parent=eng_root)
    make_tube_along_points("Engine_GlowPlug_BusBar",
                           [(cyl_xs[0] + 0.018, 0.098, 0.340), (cyl_xs[-1] + 0.018, 0.098, 0.340)],
                           radius=0.004, segments=8, samples=8, mat_name="trim_black_matte",
                           col=col, parent=eng_root)

    # 5. ТАНДЕМНЫЙ ТОПЛИВНО-ВАКУУМНЫЙ НАСОС (Tandempumpe) НА ЛЕВОМ ТОРЦЕ ГБЦ (-X, вместо VP37!)
    make_box("PD_TandemPump_Body", size=(0.068, 0.112, 0.096),
             location=(-0.185, 0.010, 0.342), bevel=0.012,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("PD_TandemPump_VacuumPort", radius=0.012, depth=0.042, segments=14,
                  axis="Y", location=(-0.195, -0.058, 0.358),
                  mat_name="trim_black_matte", col=col, parent=eng_root)

    # 6. ПРИВОД ГРМ НА ПРАВОМ ТОРЦЕ БЛОКА (+X = +0.218 — без шкива ТНВД, компактный контур PD!)
    x_tb = 0.218
    make_cylinder("Timing_Crank_Sprocket", radius=0.034, depth=0.028, segments=24,
                  axis="X", location=(x_tb, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=crank_piv)
    make_cylinder("Timing_Cam_Sprocket", radius=0.062, depth=0.026, segments=32,
                  axis="X", location=(x_tb, 0.0, 0.362), mat_name="forged_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_WaterPump_Pulley", radius=0.032, depth=0.028, segments=20,
                  axis="X", location=(x_tb, 0.062, 0.155), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_Tensioner_Roller", radius=0.028, depth=0.026, segments=20,
                  axis="X", location=(x_tb, -0.056, 0.215), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_Idler_Roller", radius=0.024, depth=0.026, segments=18,
                  axis="X", location=(x_tb, 0.058, 0.270), mat_name="machined_steel",
                  col=col, parent=eng_root)

    tb_pts = [
        (x_tb,  0.000, -0.035), (x_tb,  0.034,  0.000),
        (x_tb,  0.094,  0.155), (x_tb,  0.082,  0.270),
        (x_tb,  0.054,  0.402), (x_tb,  0.000,  0.425),
        (x_tb, -0.062,  0.362), (x_tb, -0.084,  0.215),
        (x_tb, -0.034,  0.000),
    ]
    make_tube_along_points("Timing_Belt_14TDI_PD", tb_pts, radius=0.0068, segments=8,
                           samples=36, closed=True, mat_name="timing_belt",
                           col=col, parent=eng_root)
    return eng_root, crank_piv
