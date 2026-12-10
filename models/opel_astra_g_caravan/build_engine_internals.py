# -*- coding: utf-8 -*-
"""
ПОПЕРЕЧНЫЙ 16-клапанный турбодизель Opel ECOTEC 2.0 DI / DTI 16V (X20DTL, 100 л.с., 1998 г.) —
полный учебный макет внутренностей ДВС для учебного разреза:
- Поперечный чугунный блок R4 (диаметр 84 мм, ход 90 мм, шаг цилиндров 93 мм);
- Поперечный коленвал (5 коренных, 4 шатунные шейки, 8 противовесов, драйвер engine_crank_deg!);
- 4 гильзы, 4 поршня с дизельными камерами и 3 кольцами, 4 кованых шатуна;
- Алюминиевая 16-клапанная ГБЦ (16 клапанов с пружинами — 2 впускных + 2 выпускных на цилиндр!,
  распредвал с 16 кулачками/траверсами, 4 дизельные форсунки, 4 свечи накала);
- Радиально-плунжерный ТНВД Bosch VP44 с электронным блоком PSG5 и 4 трубками высокого давления;
- Цепной привод ГРМ на правом торце (+X) с двухрядной цепью, звёздочками и натяжителем!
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
    """Собирает поперечный Opel ECOTEC 2.0 DTI 16V (X20DTL) и возвращает (eng_root, crank_piv)."""
    col = get_or_create_collection("06_Engine_20DTI_16V_Internals")

    tilt_back = math.radians(10.0)
    eng_root = make_empty("Engine_20DTI_X20DTL_Root",
                          location=(S.X_ENG_CENTER, S.Y_ENG_CENTER, S.Z_CRANK_AXIS),
                          rotation=(tilt_back, 0.0, 0.0), col=col, parent=root_parent, size=0.03)
    crank_piv = make_empty("Engine_Crank_Pivot",
                           location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                           col=col, parent=eng_root, size=0.025)

    cyl_xs = [(1.5 - i) * S.CYL_PITCH for i in range(4)]  # [+0.1395, +0.0465, -0.0465, -0.1395]

    # 1. ЧУГУННЫЙ БЛОК ЦИЛИНДРОВ X20DTL + КАРТЕР + АЛЮМИНИЕВЫЙ ПОДДОН + МАСЛЯНЫЙ ФИЛЬТР
    make_box("Engine_CastIron_Block", size=(0.408, 0.172, 0.214),
             location=(0.0, 0.0, 0.144), bevel=0.012,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    make_box("Engine_Crankcase_Skirt", size=(0.412, 0.190, 0.072),
             location=(0.0, 0.0, 0.015), bevel=0.010,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    make_box("Engine_OilPan_Aluminum", size=(0.396, 0.186, 0.092),
             location=(0.0, 0.005, -0.066), bevel=0.018,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Engine_OilPan_DrainPlug", radius=0.010, depth=0.014, segments=6,
                  axis="Y", location=(0.02, -0.094, -0.096),
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_box("Engine_OilCooler_HeatExchanger", size=(0.078, 0.056, 0.056),
             location=(-0.098, 0.114, 0.064), bevel=0.006,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Engine_OilFilter_Housing", radius=0.040, depth=0.116, segments=22,
                  axis="Z", location=(-0.098, 0.120, 0.144), bevel=0.006,
                  mat_name="trim_black_matte", col=col, parent=eng_root)

    # 2. ПОПЕРЕЧНЫЙ КОЛЕНЧАТЫЙ ВАЛ (ось X, 5 коренных шеек, 4 шатунные, 8 противовесов)
    r_crank = S.CYL_STROKE * 0.5  # 0.045 м
    for im in range(5):
        xm = (2.0 - im) * S.CYL_PITCH
        make_cylinder(f"Crank_MainJournal_{im+1}", radius=0.027, depth=0.026, segments=20,
                      axis="X", location=(xm, 0.0, 0.0), mat_name="machined_steel",
                      col=col, parent=crank_piv)
    make_cylinder("Crank_Nose_TimingSide", radius=0.020, depth=0.058, segments=18,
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

        # Поршень 2.0 DTI 16V с дизельной камерой сгорания и 3 кольцами
        z_wrist = pz_pin + math.sqrt(max(0.001, rod_len ** 2 - py_pin ** 2))
        make_cylinder(f"{cname}_Piston_Skirt", radius=S.CYL_BORE * 0.492, depth=0.066, segments=28,
                      axis="Z", location=(xc, 0.0, z_wrist + 0.012), bevel=0.002,
                      mat_name="machined_aluminum", col=col, parent=eng_root)
        make_hollow_cylinder(f"{cname}_Piston_DieselBowl", r_outer=S.CYL_BORE * 0.490,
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

    # 3. АЛЮМИНИЕВАЯ 16-КЛАПАННАЯ ГБЦ OPEL ECOTEC X20DTL + КЛАПАННАЯ КРЫШКА + ЖЁЛТАЯ МАСЛЯНАЯ ПРОБКА!
    make_box("Engine_HeadGasket_MLS", size=(0.412, 0.178, 0.004),
             location=(0.0, 0.0, 0.252), mat_name="copper", col=col, parent=eng_root)
    make_box("Engine_CylinderHead_16V", size=(0.414, 0.186, 0.106),
             location=(0.0, 0.0, 0.308), bevel=0.010,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("Engine_ValveCover_ECOTEC16V", size=(0.404, 0.168, 0.050),
             location=(0.0, 0.0, 0.386), bevel=0.014,
             mat_name="chassis_black", col=col, parent=eng_root)
    # Характерная жёлтая крышка маслозаливной горловины Opel ECOTEC (как на фото 02!)
    make_cylinder("Engine_OilFiller_Neck", radius=0.028, depth=0.044, segments=18,
                  axis="Z", location=(-0.115, 0.030, 0.422), bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=eng_root)
    make_cylinder("Engine_OilFiller_YellowCap", radius=0.030, depth=0.018, segments=20,
                  axis="Z", location=(-0.115, 0.030, 0.450), bevel=0.003,
                  mat_name="cap_yellow", col=col, parent=eng_root)

    # 4. РАСПРЕДВАЛ + 16 КЛАПАНОВ С ПРУЖИНАМИ (4 НА ЦИЛИНДР!) + 4 ФОРСУНКИ + 4 СВЕЧИ НАКАЛА!
    make_cylinder("Engine_Camshaft_Shaft", radius=0.014, depth=0.458, segments=18,
                  axis="X", location=(0.018, 0.0, 0.364), mat_name="machined_steel",
                  col=col, parent=eng_root)
    for idx, xc in enumerate(cyl_xs):
        # 2 впускных (dy=+0.022) и 2 выпускных (dy=-0.022) клапана = 16V!
        for iv_y, (dy_v, ytag) in enumerate([(0.022, "In"), (-0.022, "Ex")]):
            for iv_x, dx_v in enumerate([-0.018, 0.018]):
                vtag = f"{ytag}{iv_x+1}"
                make_cylinder(f"Cyl{idx+1}_ValveStem_{vtag}", radius=0.0032, depth=0.092, segments=8,
                              axis="Z", location=(xc + dx_v, dy_v, 0.304),
                              mat_name="machined_steel", col=col, parent=eng_root)
                make_cylinder(f"Cyl{idx+1}_ValveHead_{vtag}", radius=0.0135 if iv_y == 0 else 0.0122,
                              depth=0.0045, segments=14, axis="Z", location=(xc + dx_v, dy_v, 0.256),
                              mat_name="forged_steel", col=col, parent=eng_root)
                make_hollow_cylinder(f"Cyl{idx+1}_ValveSpring_{vtag}", r_outer=0.0105, r_inner=0.0072,
                                     depth=0.034, segments=12, axis="Z", location=(xc + dx_v, dy_v, 0.326),
                                     mat_name="forged_steel", col=col, parent=eng_root)
        # 2 кулачка + траверса на цилиндр (аутентичная схема Opel X20DTL SOHC 16V!)
        for dx_c, ctag in [(-0.020, "A"), (0.020, "B")]:
            make_box(f"Cyl{idx+1}_CamLobe_{ctag}", size=(0.012, 0.028, 0.044),
                     location=(xc + dx_c, 0.0, 0.364),
                     rotation=(idx * 0.9 + (0.0 if ctag == "A" else 1.5), 0.0, 0.0), bevel=0.006,
                     mat_name="machined_steel", col=col, parent=eng_root)
        make_box(f"Cyl{idx+1}_ValveBridge_16V", size=(0.048, 0.056, 0.010),
                 location=(xc, 0.0, 0.346), bevel=0.003,
                 mat_name="forged_steel", col=col, parent=eng_root)
        # Форсунка высокого давления + свеча накала
        make_cylinder(f"Cyl{idx+1}_Diesel_Injector", radius=0.009, depth=0.108, segments=12,
                      axis="Z", location=(xc, 0.056, 0.348), rotation=(-0.36, 0.0, 0.0),
                      mat_name="machined_steel", col=col, parent=eng_root)
        make_cylinder(f"Cyl{idx+1}_GlowPlug", radius=0.005, depth=0.072, segments=10,
                      axis="Z", location=(xc + 0.018, 0.076, 0.310), rotation=(-0.62, 0.0, 0.0),
                      mat_name="copper", col=col, parent=eng_root)
    make_tube_along_points("Engine_GlowPlug_BusBar",
                           [(cyl_xs[0] + 0.018, 0.100, 0.338), (cyl_xs[-1] + 0.018, 0.100, 0.338)],
                           radius=0.004, segments=8, samples=8, mat_name="trim_black_matte",
                           col=col, parent=eng_root)

    # 5. ТНВД BOSCH VP44 (радиально-плунжерный с чёрным ЭБУ PSG5 сверху!) + 4 ТРУБКИ ВЫСОКОГО ДАВЛЕНИЯ!
    p_vp44 = Vector((0.095, 0.150, 0.224))
    make_box("Bosch_VP44_PumpBody", size=(0.122, 0.098, 0.098),
             location=p_vp44, bevel=0.010, mat_name="cast_aluminum", col=col, parent=eng_root)
    # Фирменный чёрный электронный модуль Bosch PSG5 прямо сверху ТНВД VP44!
    make_box("Bosch_VP44_PSG5_ECU", size=(0.106, 0.088, 0.036),
             location=p_vp44 + Vector((0.004, 0.0, 0.068)), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=eng_root)
    make_cylinder("Bosch_VP44_HighPressureHead", radius=0.034, depth=0.062, segments=18,
                  axis="X", location=p_vp44 + Vector((-0.080, 0.0, -0.004)),
                  mat_name="forged_steel", col=col, parent=eng_root)
    make_box("Bosch_VP44_MountBracket", size=(0.142, 0.066, 0.112),
             location=(0.112, 0.106, 0.218), bevel=0.006,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    for idx, xc in enumerate(cyl_xs):
        y_off = 0.010 * idx
        make_tube_along_points(
            f"HP_FuelLine_VP44_Cyl{idx+1}",
            [
                p_vp44 + Vector((-0.108, -0.015 + y_off, 0.006)),
                Vector((xc, 0.148 + y_off * 0.5, 0.316)),
                Vector((xc, 0.076, 0.392)),
            ],
            radius=0.0033, segments=8, samples=12, mat_name="machined_steel", col=col, parent=eng_root
        )

    # 6. ДВУХРЯДНЫЙ ЦЕПНОЙ ПРИВОД ГРМ OPEL X20DTL НА ПРАВОМ ТОРЦЕ БЛОКА (+X = +0.232!)
    x_tc = 0.232
    make_cylinder("Timing_Crank_Sprocket", radius=0.034, depth=0.028, segments=24,
                  axis="X", location=(x_tc, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=crank_piv)
    make_cylinder("Timing_Cam_Sprocket", radius=0.062, depth=0.026, segments=32,
                  axis="X", location=(x_tc, 0.0, 0.364), mat_name="forged_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_VP44_Sprocket", radius=0.060, depth=0.028, segments=32,
                  axis="X", location=(x_tc, 0.150, 0.224), mat_name="forged_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_VP44_DriveShaft", radius=0.014, depth=0.088, segments=14,
                  axis="X", location=(0.188, 0.150, 0.224), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_Chain_Tensioner", radius=0.026, depth=0.026, segments=18,
                  axis="X", location=(x_tc, -0.044, 0.225), mat_name="machined_steel",
                  col=col, parent=eng_root)

    # Двухрядная металлическая цепь ГРМ (коленвал -> ТНВД VP44 -> распредвал!)
    tc_pts = [
        (x_tc,  0.000, -0.035), (x_tc,  0.034,  0.000),
        (x_tc,  0.198,  0.195), (x_tc,  0.210,  0.224),
        (x_tc,  0.150,  0.285), (x_tc,  0.045,  0.415),
        (x_tc,  0.000,  0.427), (x_tc, -0.062,  0.364),
        (x_tc, -0.066,  0.225), (x_tc, -0.034,  0.000),
    ]
    g_ch = []
    for dx_b in [-0.012, 0.012]:
        g_ch.append([Vector((px + dx_b, py, pz)) for (px, py, pz) in tc_pts])
    create_mesh_object("Timing_Chain_20DTI", build_grid_bmesh(g_ch, closed_v=True),
                       mat_name="machined_steel", col=col, parent=eng_root, smooth=True)

    return eng_root, crank_piv
