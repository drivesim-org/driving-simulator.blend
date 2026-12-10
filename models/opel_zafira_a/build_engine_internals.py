# -*- coding: utf-8 -*-
"""
ПОПЕРЕЧНЫЙ 4-цилиндровый 16-клапанный турбодизель Opel ECOTEC 2.0 DTI 16V (X20DTL / Y20DTH,
1995 см³, 84.0 x 90.0 мм, радиально-плунжерный ТНВД Bosch VP44 с электронным блоком PSG5, цепной привод ГРМ) —
полный учебный макет внутренностей ДВС для Opel Zafira A (1999)!

Ключевая компоновка GM T-Platform:
- Ось коленвала параллельна оси X (Y = 1.485, Z = 0.368, драйвер engine_crank_deg!);
- 4 цилиндра с шагом 93 мм (Цил.1 на +X у цепи ГРМ, Цил.4 на -X у 5-МКПП F23);
- 16-клапанная алюминиевая ГБЦ (по 4 клапана с пружинами на каждый цилиндр = 16 клапанов!) +
  распредвал с коромысловыми мостами + 4 центральные форсунки + 4 свечи накала;
- ТНВД Bosch VP44 с чёрным блоком управления PSG5 и 4 стальными трубками высокого давления;
- Двухрядная цепь ГРМ (Timing_Chain_20DTI) на правом торце (+X)!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points,
)


def build_engine_internals(root_parent):
    """
    Собирает поперечный Opel 2.0 DTI 16V (X20DTL / Y20DTH): чугунный блок, поддон, коленвал (вращаемый по X!),
    4 гильзы, 4 поршня с камерой прямого впрыска и 3 кольцами, 4 шатуна, 16V ГБЦ,
    распредвал с 16 клапанами и пружинами, 4 форсунки с 4 трубками ВД от ТНВД Bosch VP44 (PSG5) и цепь ГРМ!
    """
    col = get_or_create_collection("06_Engine_20DTI_16V_Internals")

    tilt_back = math.radians(10.0)
    eng_root = make_empty("Engine_20DTI_16V_Root",
                          location=(S.X_ENG_CENTER, S.Y_ENG_CENTER, S.Z_CRANK_AXIS),
                          rotation=(tilt_back, 0.0, 0.0), col=col, parent=root_parent, size=0.03)
    crank_piv = make_empty("Engine_Crank_Pivot",
                           location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                           col=col, parent=eng_root, size=0.025)

    # Локальные координаты X четырёх цилиндров (шаг 93 мм: +0.1395, +0.0465, -0.0465, -0.1395)
    cyl_xs = [(1.5 - i) * S.CYL_PITCH for i in range(4)]

    # 1. ЧУГУННЫЙ БЛОК ЦИЛИНДРОВ X20DTL / Y20DTH + АЛЮМИНИЕВЫЙ ПОДДОН + ФИЛЬТР
    make_box("Engine_CastIron_Block", size=(0.405, 0.172, 0.214),
             location=(0.0, 0.0, 0.142), bevel=0.012,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    make_box("Engine_Crankcase_Skirt", size=(0.410, 0.190, 0.072),
             location=(0.0, 0.0, 0.015), bevel=0.010,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    make_box("Engine_OilPan_Aluminum", size=(0.392, 0.186, 0.092),
             location=(0.0, 0.005, -0.066), bevel=0.018,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Engine_OilPan_DrainPlug", radius=0.010, depth=0.014, segments=6,
                  axis="Y", location=(0.02, -0.094, -0.095),
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_box("Engine_OilCooler_HeatExchanger", size=(0.078, 0.056, 0.056),
             location=(-0.100, 0.114, 0.065), bevel=0.006,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Engine_OilFilter_Housing", radius=0.040, depth=0.116, segments=22,
                  axis="Z", location=(-0.100, 0.120, 0.142), bevel=0.006,
                  mat_name="trim_black_matte", col=col, parent=eng_root)

    # 2. ПОПЕРЕЧНЫЙ КОВАНЫЙ КОЛЕНЧАТЫЙ ВАЛ (ось X, 5 коренных шеек, 4 шатунных, 8 противовесов!)
    r_crank = S.CYL_STROKE * 0.5  # 0.045 м
    for im in range(5):
        xm = (2.0 - im) * S.CYL_PITCH  # +0.186, +0.093, 0.0, -0.093, -0.186
        make_cylinder(f"Crank_MainJournal_{im+1}", radius=0.027, depth=0.026, segments=20,
                      axis="X", location=(xm, 0.0, 0.0), mat_name="machined_steel",
                      col=col, parent=crank_piv)
    make_cylinder("Crank_Nose_TimingSide", radius=0.020, depth=0.055, segments=18,
                  axis="X", location=(0.218, 0.0, 0.0), mat_name="machined_steel",
                  col=col, parent=crank_piv)
    make_cylinder("Crank_Flange_FlywheelSide", radius=0.042, depth=0.026, segments=22,
                  axis="X", location=(-0.210, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=crank_piv)

    phases = [0.0, math.pi, math.pi, 0.0]
    rod_len = 0.142

    for idx, (xc, ph) in enumerate(zip(cyl_xs, phases)):
        cname = f"Cyl{idx+1}"
        make_hollow_cylinder(f"{cname}_Liner", r_outer=S.CYL_BORE * 0.5 + 0.004,
                             r_inner=S.CYL_BORE * 0.5, depth=0.172, segments=28,
                             axis="Z", location=(xc, 0.0, 0.162),
                             mat_name="machined_steel", col=col, parent=eng_root)

        py_pin = r_crank * math.sin(ph)
        pz_pin = r_crank * math.cos(ph)
        make_cylinder(f"{cname}_CrankPin", radius=0.023, depth=0.032, segments=18,
                      axis="X", location=(xc, py_pin, pz_pin), mat_name="machined_steel",
                      col=col, parent=crank_piv)
        for sgn_w, wtag in [(-1, "L"), (1, "R")]:
            make_box(f"{cname}_Counterweight_{wtag}", size=(0.015, 0.062, 0.104),
                     location=(xc + sgn_w * 0.027, -py_pin * 0.45, -pz_pin * 0.45),
                     bevel=0.006, mat_name="forged_steel", col=col, parent=crank_piv)

        z_wrist = pz_pin + math.sqrt(max(0.001, rod_len ** 2 - py_pin ** 2))
        make_cylinder(f"{cname}_Piston_Skirt", radius=S.CYL_BORE * 0.492, depth=0.066, segments=28,
                      axis="Z", location=(xc, 0.0, z_wrist + 0.012), bevel=0.002,
                      mat_name="machined_aluminum", col=col, parent=eng_root)
        make_hollow_cylinder(f"{cname}_Piston_DIBowl", r_outer=S.CYL_BORE * 0.490,
                             r_inner=0.022, depth=0.016, segments=24, axis="Z",
                             location=(xc, 0.0, z_wrist + 0.043),
                             mat_name="machined_aluminum", col=col, parent=eng_root)
        for ir, dz_r in enumerate([0.037, 0.030, 0.023]):
            make_hollow_cylinder(f"{cname}_PistonRing_{ir+1}", r_outer=S.CYL_BORE * 0.498,
                                 r_inner=S.CYL_BORE * 0.465, depth=0.0025, segments=24,
                                 axis="Z", location=(xc, 0.0, z_wrist + dz_r),
                                 mat_name="forged_steel", col=col, parent=eng_root)
        make_cylinder(f"{cname}_WristPin", radius=0.012, depth=0.066, segments=14,
                      axis="X", location=(xc, 0.0, z_wrist),
                      mat_name="machined_steel", col=col, parent=eng_root)
        p_big = Vector((xc, py_pin, pz_pin))
        p_sml = Vector((xc, 0.0, z_wrist))
        make_tube_along_points(f"{cname}_ConRod_Beam", [p_big, p_sml], radius=0.010, segments=8,
                               samples=4, mat_name="forged_steel", col=col, parent=eng_root)
        make_cylinder(f"{cname}_ConRod_BigEnd", radius=0.031, depth=0.028, segments=18,
                      axis="X", location=p_big, mat_name="forged_steel", col=col, parent=eng_root)

    # 3. АЛЮМИНИЕВАЯ 16-КЛАПАННАЯ ГБЦ OPEL ECOTEC 2.0 DTI 16V + КЛАПАННАЯ КРЫШКА
    make_box("Engine_HeadGasket_MLS", size=(0.408, 0.178, 0.004),
             location=(0.0, 0.0, 0.252), mat_name="copper", col=col, parent=eng_root)
    make_box("Engine_CylinderHead_16V", size=(0.412, 0.188, 0.106),
             location=(0.0, 0.0, 0.307), bevel=0.010,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("Engine_ValveCover_ECOTEC", size=(0.402, 0.168, 0.048),
             location=(0.0, 0.0, 0.384), bevel=0.014,
             mat_name="chassis_black", col=col, parent=eng_root)
    make_cylinder("Engine_OilFiller_Neck", radius=0.026, depth=0.042, segments=18,
                  axis="Z", location=(-0.132, 0.036, 0.420), bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=eng_root)
    make_cylinder("Engine_OilFiller_Cap", radius=0.029, depth=0.016, segments=20,
                  axis="Z", location=(-0.132, 0.036, 0.445), bevel=0.003,
                  mat_name="cap_yellow", col=col, parent=eng_root)

    # 4. РАСПРЕДВАЛ + 16 КЛАПАНОВ (4 КЛАПАНА НА ЦИЛИНДР!) + 16 ПРУЖИН + 4 ЦЕНТРАЛЬНЫЕ ФОРСУНКИ + 4 СВЕЧИ!
    make_cylinder("Engine_Camshaft_Shaft", radius=0.014, depth=0.455, segments=18,
                  axis="X", location=(0.018, 0.0, 0.362), mat_name="machined_steel",
                  col=col, parent=eng_root)
    for idx, xc in enumerate(cyl_xs):
        # 4 клапана на цилиндр (2 впускных спереди/сзади + 2 выпускных = 16V ECOTEC!)
        valve_coords = [
            (-0.020,  0.020, "In1", 0.0135),
            ( 0.020,  0.020, "In2", 0.0135),
            (-0.020, -0.020, "Ex1", 0.0120),
            ( 0.020, -0.020, "Ex2", 0.0120),
        ]
        # 2 кулачка + 2 моста-коромысла на цилиндр (аутентичная схема SOHC 16V X20DTL / Y20DTH!)
        for dy_b, btag in [(0.020, "In"), (-0.020, "Ex")]:
            make_box(f"Cyl{idx+1}_CamLobe_{btag}", size=(0.014, 0.026, 0.042),
                     location=(xc + (0.012 if btag == "In" else -0.012), 0.0, 0.362),
                     rotation=(idx * 0.9 + (0.0 if btag == "In" else 1.4), 0.0, 0.0), bevel=0.005,
                     mat_name="machined_steel", col=col, parent=eng_root)
            make_box(f"Cyl{idx+1}_ValveBridge_{btag}", size=(0.046, 0.012, 0.010),
                     location=(xc, dy_b, 0.348), bevel=0.002,
                     mat_name="forged_steel", col=col, parent=eng_root)
        for dx_v, dy_v, vtag, r_vh in valve_coords:
            make_cylinder(f"Cyl{idx+1}_ValveStem_{vtag}", radius=0.0032, depth=0.092, segments=8,
                          axis="Z", location=(xc + dx_v, dy_v, 0.302),
                          mat_name="machined_steel", col=col, parent=eng_root)
            make_cylinder(f"Cyl{idx+1}_ValveHead_{vtag}", radius=r_vh, depth=0.0045, segments=14,
                          axis="Z", location=(xc + dx_v, dy_v, 0.255),
                          mat_name="forged_steel", col=col, parent=eng_root)
            make_hollow_cylinder(f"Cyl{idx+1}_ValveSpring_{vtag}", r_outer=0.0105, r_inner=0.0072,
                                 depth=0.035, segments=12, axis="Z", location=(xc + dx_v, dy_v, 0.324),
                                 mat_name="forged_steel", col=col, parent=eng_root)

        # Центральная форсунка прямого впрыска DTI 16V + боковой штуцер траверсы!
        make_cylinder(f"Cyl{idx+1}_DTI_Injector", radius=0.0085, depth=0.108, segments=12,
                      axis="Z", location=(xc, 0.0, 0.335),
                      mat_name="machined_steel", col=col, parent=eng_root)
        make_cylinder(f"Cyl{idx+1}_Injector_TraverseStub", radius=0.007, depth=0.070, segments=10,
                      axis="Y", location=(xc, 0.068, 0.348),
                      mat_name="machined_steel", col=col, parent=eng_root)
        # Свеча накала спереди ГБЦ
        make_cylinder(f"Cyl{idx+1}_GlowPlug", radius=0.0048, depth=0.072, segments=10,
                      axis="Z", location=(xc + 0.018, 0.078, 0.308), rotation=(-0.62, 0.0, 0.0),
                      mat_name="copper", col=col, parent=eng_root)
    make_tube_along_points("Engine_GlowPlug_BusBar",
                           [(cyl_xs[0] + 0.018, 0.102, 0.335), (cyl_xs[-1] + 0.018, 0.102, 0.335)],
                           radius=0.004, segments=8, samples=8, mat_name="trim_black_matte",
                           col=col, parent=eng_root)

    # 5. РАДИАЛЬНО-ПЛУНЖЕРНЫЙ ТНВД BOSCH VP44 (с электронным блоком PSG5 сверху!) + 4 ТРУБКИ ВД!
    p_vp44 = Vector((0.088, 0.150, 0.228))
    make_box("Bosch_VP44_PumpBody", size=(0.126, 0.098, 0.100),
             location=p_vp44, bevel=0.010, mat_name="cast_aluminum", col=col, parent=eng_root)
    # Фирменный чёрный электронный модуль управления Bosch PSG5 сверху VP44!
    make_box("Bosch_VP44_PSG5_ECU", size=(0.114, 0.086, 0.036),
             location=p_vp44 + Vector((0.004, 0.0, 0.066)), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=eng_root)
    make_cylinder("Bosch_VP44_DistributorHead", radius=0.034, depth=0.060, segments=18,
                  axis="X", location=p_vp44 + Vector((-0.082, 0.0, -0.004)),
                  mat_name="forged_steel", col=col, parent=eng_root)
    make_box("Bosch_VP44_MountBracket", size=(0.146, 0.066, 0.112),
             location=(0.105, 0.105, 0.220), bevel=0.006,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    # 4 изогнутые стальные топливные трубки высокого давления (от VP44 к штуцерам 4 форсунок!)
    for idx, xc in enumerate(cyl_xs):
        y_off = 0.010 * idx
        make_tube_along_points(
            f"HP_FuelLine_VP44_Cyl{idx+1}",
            [
                p_vp44 + Vector((-0.110, -0.015 + y_off, 0.006)),
                Vector((xc, 0.148 + y_off * 0.5, 0.312)),
                Vector((xc, 0.102, 0.348)),
            ],
            radius=0.0032, segments=8, samples=12, mat_name="machined_steel", col=col, parent=eng_root
        )

    # 6. ДВУХРЯДНЫЙ ЦЕПНОЙ ПРИВОД ГРМ НА ПРАВОМ ТОРЦЕ (+X = +0.230 в локальных координатах блока!)
    x_tc = 0.232
    make_cylinder("Timing_Crank_Sprocket", radius=0.034, depth=0.028, segments=24,
                  axis="X", location=(x_tc, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=crank_piv)
    make_cylinder("Timing_Cam_Sprocket", radius=0.062, depth=0.026, segments=32,
                  axis="X", location=(x_tc, 0.0, 0.362), mat_name="forged_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_VP44_Sprocket", radius=0.058, depth=0.026, segments=32,
                  axis="X", location=(x_tc, 0.150, 0.228), mat_name="forged_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_VP44_DriveShaft", radius=0.014, depth=0.088, segments=14,
                  axis="X", location=(0.184, 0.150, 0.228), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_Guide_Roller", radius=0.028, depth=0.026, segments=20,
                  axis="X", location=(x_tc, -0.044, 0.205), mat_name="machined_steel",
                  col=col, parent=eng_root)

    # Стальная цепь ГРМ Opel 2.0 DTI 16V (замкнутая петля на звёздочках!)
    tc_pts = [
        (x_tc,  0.000, -0.035), (x_tc,  0.034,  0.000),
        (x_tc,  0.148,  0.172), (x_tc,  0.208,  0.228),
        (x_tc,  0.150,  0.286), (x_tc,  0.042,  0.415),
        (x_tc,  0.000,  0.425), (x_tc, -0.062,  0.362),
        (x_tc, -0.072,  0.205), (x_tc, -0.034,  0.000),
    ]
    g_chain = []
    for dx_b in [-0.011, 0.011]:
        g_chain.append([Vector((px + dx_b, py, pz)) for (px, py, pz) in tc_pts])
    create_mesh_object("Timing_Chain_20DTI", build_grid_bmesh(g_chain, closed_v=True),
                       mat_name="timing_chain_steel", col=col, parent=eng_root, smooth=True)

    return eng_root, crank_piv
