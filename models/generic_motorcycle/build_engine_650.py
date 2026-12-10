# -*- coding: utf-8 -*-
"""
Модуль открытого 2-цилиндрового рядного 4-тактного двигателя 650cc DOHC (`generic_motorcycle`):
1. Внешний корпус и навесное (`14_engine_bay.jpg`, `01_front34`, `17_underbody`):
   - Картер двигателя + оребрённый поддон + синий масляный фильтр спереди-внизу + левая круглая крышка генератора `DS-650`;
   - Оребрённый блок цилиндров (наклон вперёд 15°) + 2-вальная ГБЦ + крышка ГБЦ `DOHC 8V · DS-650`;
   - 2 блестящих хромированных выхлопных коллектора-колена -> сборник 2-в-1 под картером ->
     восходящий классический хромированный глушитель справа с кронштейном;
   - 2 карбюратора постоянного разрежения (CV) с куполами мембран, поплавковыми камерами,
     впускными патрубками к аирбоксу и 2 тросами газа;
   - Радиатор охлаждения с сотами, вентилятором, пробкой и резиновыми патрубками.
2. Внутренние рабочие механизмы для учебного разреза (`15_engine_cutaway.jpg`):
   - Коленвал 180° (с драйвером `engine_crank_deg`), 4 противовеса, шатунные шейки, звезда ГРМ;
   - 2 алюминиевых поршня Ø82 мм (с 3 кольцами и пальцами) + 2 кованых шатуна (с честным ходом по `engine_crank_deg`!);
   - 8 клапанов DOHC (4 на цилиндр) с винтовыми пружинами, стаканчиками, 2 распредвалами с кулачками,
     2 звёздами распредвалов, натянутой цепью ГРМ (Cam Chain) с башмаком натяжителя и 2 свечами зажигания!
   - Все наружные передние разрезные стенки названы `Eng_Cut_*`, чтобы чисто скрываться в `15_engine_cutaway.jpg`!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_beam, make_rod,
    make_cylinder, make_hollow_cylinder, make_tube_along_points, make_coil_spring,
    make_helical_gear, make_uv_plate, make_uv_disc, create_mesh_object,
)


def _make_half_cylinder_shell(name, r_outer, r_inner, depth, start_deg, end_deg, segments=22,
                              location=(0, 0, 0), mat_name="engine_block_dark", col=None, parent=None):
    """Создаёт дуговую полугильзу (ось Z), чтобы переднюю половину можно было скрыть в разрезе!"""
    bm = bmesh.new()
    h = depth * 0.5
    ob, ot, ib, it = [], [], [], []
    for k in range(segments + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * (k / segments))
        ca, sa = math.cos(a), math.sin(a)
        ob.append(bm.verts.new((r_outer * ca, r_outer * sa, -h)))
        ot.append(bm.verts.new((r_outer * ca, r_outer * sa,  h)))
        ib.append(bm.verts.new((r_inner * ca, r_inner * sa, -h)))
        it.append(bm.verts.new((r_inner * ca, r_inner * sa,  h)))
    for k in range(segments):
        bm.faces.new((ob[k], ob[k + 1], ot[k + 1], ot[k]))
        bm.faces.new((it[k], it[k + 1], ib[k + 1], ib[k]))
        bm.faces.new((ot[k], ot[k + 1], it[k + 1], it[k]))
        bm.faces.new((ib[k], ib[k + 1], ob[k + 1], ob[k]))
    # Торцевые стенки разреза
    bm.faces.new((ib[0], it[0], ot[0], ob[0]))
    bm.faces.new((ob[-1], ot[-1], it[-1], ib[-1]))
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0, location=location)


def build_engine_650(root):
    col_eng = get_or_create_collection("08_Engine_650cc_Twin_DOHC")
    col_aux = get_or_create_collection("09_Engine_Carbs_Rad_Exhaust")

    # Наклонённая система координат блока цилиндров (+15° вперёд от коленвала!)
    # В этой системе: ось коленвала = X в (0, 0, 0), вверх по цилиндрам = +Z, вперёд (выпуск) = +Y, назад (впуск) = -Y!
    cyl_bank = make_empty(
        "Engine_CylBank_Tilt", location=(0.0, S.Y_CRANK, S.Z_CRANK),
        rotation=(-S.CYL_TILT_RAD, 0.0, 0.0), col=col_eng, parent=root, size=0.05
    )

    # Пивот вращения коленвала 180° (вращается вокруг локальной оси X!)
    crank_piv = make_empty(
        "Engine_Crank_Pivot", location=(0.0, 0.0, 0.0),
        col=col_eng, parent=cyl_bank, size=0.05
    )

    eng_pivots = {
        "CylBank": cyl_bank,
        "Crank": crank_piv,
        "Pistons": [],
        "Conrods": [],
        "Cams": [],
    }

    # =========================================================================
    # 1. КОЛЕНВАЛ 180°, 2 ПОРШНЯ С 3 КОЛЬЦАМИ И 2 КОВАНЫХ ШАТУНА (ВСЕГДА ВИДНЫ В РАЗРЕЗЕ!)
    # =========================================================================
    # Коренные шейки коленвала (3 опоры: слева, по центру, справа)
    for xj, lj in [(-0.106, 0.036), (0.0, 0.026), (+0.106, 0.038)]:
        make_cylinder(f"Crank_MainJournal_{int(xj*1000)}", radius=0.017, depth=lj,
                      segments=24, axis="X", location=(xj, 0.0, 0.0),
                      mat_name="machined_steel", col=col_eng, parent=crank_piv)
    # Хвостовик коленвала слева (под ротор генератора) и справа (под первичную шестерню + звезду ГРМ)
    make_cylinder("Crank_LeftAltShaft", radius=0.014, depth=0.048, segments=20, axis="X",
                  location=(-0.132, 0.0, 0.0), mat_name="machined_steel", col=col_eng, parent=crank_piv)
    make_cylinder("Crank_RightDriveShaft", radius=0.015, depth=0.052, segments=20, axis="X",
                  location=(+0.135, 0.0, 0.0), mat_name="machined_steel", col=col_eng, parent=crank_piv)
    # Ротор генератора (магнето) слева
    make_hollow_cylinder("Engine_AlternatorRotor", r_outer=0.058, r_inner=0.016, depth=0.034,
                         segments=32, axis="X", location=(-0.145, 0.0, 0.0),
                         mat_name="forged_steel", col=col_eng, parent=crank_piv)
    # Ведущая косозубая шестерня первичной передачи на коленвале справа (X = +0.132 -> зацепляется с корзиной сцепления!)
    make_helical_gear("Crank_PrimaryDriveGear", teeth=24, pitch_radius=0.036, width=0.018,
                      bore_radius=0.014, helix_deg=18.0, axis="X",
                      location=(+0.132, 0.0, 0.0), mat_name="machined_steel", col=col_eng, parent=crank_piv)
    # Ведущая звезда цепи ГРМ на коленвале (X = +0.114)
    make_helical_gear("Crank_CamChainSprocket", teeth=18, pitch_radius=0.022, width=0.010,
                      bore_radius=0.015, helix_deg=0.0, axis="X",
                      location=(+0.114, 0.0, 0.0), mat_name="forged_steel", col=col_eng, parent=crank_piv)

    # 2 кривошипа со сдвигом фаз 180° (левый цилиндр вверх в ВМТ при crank=0, правый вниз в НМТ!)
    for ci, (xc, phase_sgn) in enumerate([(S.CYL_X_LIST[0], +1.0), (S.CYL_X_LIST[1], -1.0)]):
        # 2 массивных кованых противовеса-щеки кривошипа на каждый цилиндр
        for wside, dxw in (("L", -0.024), ("R", +0.024)):
            make_cylinder(f"Crank_Web_C{ci+1}_{wside}", radius=0.050, depth=0.015, segments=26, axis="X",
                          location=(xc + dxw, 0.0, -phase_sgn * 0.010), bevel=0.002,
                          mat_name="forged_steel", col=col_eng, parent=crank_piv)
            make_box(f"Crank_Arm_C{ci+1}_{wside}", size=(0.015, 0.044, 0.056),
                     location=(xc + dxw, 0.0, phase_sgn * 0.018), bevel=0.003,
                     mat_name="forged_steel", col=col_eng, parent=crank_piv)
        # Шатунная шейка (Crankpin) на радиусе R = 31 мм
        make_cylinder(f"Crank_Pin_C{ci+1}", radius=0.016, depth=0.036, segments=22, axis="X",
                      location=(xc, 0.0, phase_sgn * S.CRANK_R),
                      mat_name="machined_steel", col=col_eng, parent=crank_piv)

        # Пивот поршня (движется вверх-вниз строго по оси Z в cyl_bank по драйверу `engine_crank_deg`!)
        z_pist_0 = phase_sgn * S.CRANK_R + S.CONROD_L
        p_piv = make_empty(f"Engine_Piston_C{ci+1}_Pivot", location=(xc, 0.0, z_pist_0),
                           col=col_eng, parent=cyl_bank, size=0.025)
        eng_pivots["Pistons"].append((p_piv, phase_sgn))

        # Полированный кованый алюминиевый поршень Ø81.4 мм с юбкой и выточками под клапаны!
        make_cylinder(f"Piston_C{ci+1}_Crown", radius=S.CYL_BORE * 0.494, depth=0.038, segments=32, axis="Z",
                      location=(0.0, 0.0, 0.008), bevel=0.002,
                      mat_name="aluminum_machined", col=col_eng, parent=p_piv)
        make_hollow_cylinder(f"Piston_C{ci+1}_Skirt", r_outer=S.CYL_BORE * 0.492, r_inner=S.CYL_BORE * 0.40,
                             depth=0.022, segments=28, axis="Z", location=(0.0, 0.0, -0.016),
                             mat_name="aluminum_satin", col=col_eng, parent=p_piv)
        # 3 поршневых кольца (2 хромированных компрессионных + бронзовое маслосъёмное)
        for ri, (rz, rmat) in enumerate([(0.022, "chrome"), (0.016, "forged_steel"), (0.010, "bronze_brass")]):
            make_hollow_cylinder(f"Piston_C{ci+1}_Ring{ri+1}", r_outer=S.CYL_BORE * 0.500,
                                 r_inner=S.CYL_BORE * 0.465, depth=0.0028, segments=32, axis="Z",
                                 location=(0.0, 0.0, rz), mat_name=rmat, col=col_eng, parent=p_piv)
        # Поршневой палец (Wrist Pin)
        make_cylinder(f"Piston_C{ci+1}_WristPin", radius=0.0095, depth=0.064, segments=18, axis="X",
                      location=(0.0, 0.0, -0.004), mat_name="machined_steel", col=col_eng, parent=p_piv)

        # Пивот шатуна (закреплён на поршневом пальце, качается вокруг X, нижняя головка сидит на шатунной шейке!)
        r_piv = make_empty(f"Engine_Conrod_C{ci+1}_Pivot", location=(0.0, 0.0, -0.004),
                           col=col_eng, parent=p_piv, size=0.02)
        eng_pivots["Conrods"].append((r_piv, phase_sgn))
        # Верхняя головка, двутавровый стержень и разъёмная нижняя головка шатуна с 2 болтами!
        make_hollow_cylinder(f"Conrod_C{ci+1}_SmallEnd", r_outer=0.0145, r_inner=0.0095, depth=0.020,
                             segments=18, axis="X", location=(0.0, 0.0, 0.0),
                             mat_name="forged_steel", col=col_eng, parent=r_piv)
        make_box(f"Conrod_C{ci+1}_Beam", size=(0.015, 0.018, S.CONROD_L - 0.024),
                 location=(0.0, 0.0, -(S.CONROD_L * 0.5 - 0.004)), bevel=0.003,
                 mat_name="forged_steel", col=col_eng, parent=r_piv)
        make_hollow_cylinder(f"Conrod_C{ci+1}_BigEnd", r_outer=0.025, r_inner=0.016, depth=0.026,
                             segments=22, axis="X", location=(0.0, 0.0, -S.CONROD_L + 0.004),
                             mat_name="forged_steel", col=col_eng, parent=r_piv)
        for bsgn in (-1.0, +1.0):
            make_cylinder(f"Conrod_C{ci+1}_CapBolt_{int(bsgn+2)}", radius=0.0042, depth=0.032, segments=6, axis="Z",
                          location=(0.0, bsgn * 0.022, -S.CONROD_L - 0.006),
                          mat_name="bronze_brass", col=col_eng, parent=r_piv)

    # =========================================================================
    # 2. ГИЛЬЗЫ ЦИЛИНДРОВ, ОРЕБРЁННЫЙ БЛОК, ГБЦ, 8 КЛАПАНОВ DOHC, 2 РАСПРЕДВАЛА И ЦЕПЬ ГРМ!
    # =========================================================================
    z_block_bot = 0.068
    z_block_top = 0.178
    z_head_bot  = z_block_top
    z_head_top  = 0.258
    z_cam_axis  = 0.250

    for ci, xc in enumerate(S.CYL_X_LIST):
        # ЗАДНЯЯ ПОЛОВИНА ГИЛЬЗЫ (видна в разрезе 15_engine_cutaway!)
        _make_half_cylinder_shell(
            f"Cyl{ci+1}_Liner_RearHalf", r_outer=S.CYL_BORE * 0.545, r_inner=S.CYL_BORE * 0.502,
            depth=(z_block_top - z_block_bot), start_deg=180.0, end_deg=360.0, segments=22,
            location=(xc, 0.0, 0.5 * (z_block_bot + z_block_top)),
            mat_name="machined_steel", col=col_eng, parent=cyl_bank
        )
        # ПЕРЕДНЯЯ ПОЛОВИНА ГИЛЬЗЫ (скрывается в 15_engine_cutaway.jpg!)
        _make_half_cylinder_shell(
            f"Eng_Cut_Cyl{ci+1}_LinerFront", r_outer=S.CYL_BORE * 0.545, r_inner=S.CYL_BORE * 0.502,
            depth=(z_block_top - z_block_bot), start_deg=0.0, end_deg=180.0, segments=22,
            location=(xc, 0.0, 0.5 * (z_block_bot + z_block_top)),
            mat_name="machined_steel", col=col_eng, parent=cyl_bank
        )

        # 4 КЛАПАНА НА ЦИЛИНДР (ИТОГО 8 КЛАПАНОВ DOHC!): 2 выпускных спереди (+Y), 2 впускных сзади (-Y)
        for vtype, vy_sgn, v_tilt_deg, v_rad in [("Exh", +1.0, +16.0, 0.0135), ("Int", -1.0, -16.0, 0.0155)]:
            for vi, vx_off in enumerate((-0.018, +0.018)):
                vloc = (xc + vx_off, vy_sgn * 0.017, z_head_bot + 0.008)
                vrot = (math.radians(-v_tilt_deg), 0.0, 0.0)
                vpiv = make_empty(f"Valve_C{ci+1}_{vtype}{vi+1}_Piv", location=vloc, rotation=vrot,
                                  col=col_eng, parent=cyl_bank, size=0.012)
                # Тарелка клапана + стержень + стаканчик-толкатель + винтовая пружина клапана!
                make_cylinder(f"Valve_C{ci+1}_{vtype}{vi+1}_Head", radius=v_rad, r_top=0.004, depth=0.006,
                              segments=18, axis="Z", location=(0.0, 0.0, 0.0),
                              mat_name="chrome", col=col_eng, parent=vpiv)
                make_cylinder(f"Valve_C{ci+1}_{vtype}{vi+1}_Stem", radius=0.0028, depth=0.056,
                              segments=10, axis="Z", location=(0.0, 0.0, 0.030),
                              mat_name="machined_steel", col=col_eng, parent=vpiv)
                make_coil_spring(f"Valve_C{ci+1}_{vtype}{vi+1}_Spring", radius=0.0092, wire_radius=0.0017,
                                 height=0.034, turns=5.5, segs_per_turn=14, wire_segs=6,
                                 location=(0.0, 0.0, 0.032), mat_name="bronze_brass", col=col_eng, parent=vpiv)
                make_cylinder(f"Valve_C{ci+1}_{vtype}{vi+1}_Bucket", radius=0.0115, depth=0.012,
                              segments=16, axis="Z", location=(0.0, 0.0, 0.052),
                              mat_name="machined_steel", col=col_eng, parent=vpiv)

        # Свеча зажигания точно по центру камеры сгорания каждого цилиндра!
        make_cylinder(f"SparkPlug_C{ci+1}_Shell", radius=0.007, depth=0.032, segments=6, axis="Z",
                      location=(xc, 0.0, z_head_bot + 0.022), mat_name="chrome", col=col_eng, parent=cyl_bank)
        make_cylinder(f"SparkPlug_C{ci+1}_Ceramic", radius=0.0055, depth=0.036, segments=14, axis="Z",
                      location=(xc, 0.0, z_head_bot + 0.052), mat_name="spark_ceramic", col=col_eng, parent=cyl_bank)
        make_cylinder(f"SparkPlug_C{ci+1}_Boot", radius=0.009, depth=0.032, segments=14, axis="Z",
                      location=(xc, 0.0, z_head_bot + 0.074), mat_name="wire_red", col=col_eng, parent=cyl_bank)
        # Высоковольтный бронепровод к катушке зажигания под баком
        make_tube_along_points(
            f"SparkPlug_C{ci+1}_Wire",
            [(xc, 0.0, z_head_bot + 0.088), (xc * 0.9, -0.028, z_head_bot + 0.132), (xc * 0.7, -0.065, z_head_bot + 0.135)],
            radius=0.0042, segments=8, samples=10, mat_name="wire_red", col=col_aux, parent=cyl_bank
        )

    # 2 ВЕРХНИХ РАСПРЕДВАЛА DOHC (выпускной спереди +Y, впускной сзади -Y) + ЗВЁЗДЫ + ЦЕПЬ ГРМ!
    for cname, cy_off in [("Exhaust", +0.030), ("Intake", -0.030)]:
        cam_piv = make_empty(f"Camshaft_{cname}_Pivot", location=(0.0, cy_off, z_cam_axis),
                             col=col_eng, parent=cyl_bank, size=0.02)
        eng_pivots["Cams"].append(cam_piv)
        make_cylinder(f"Camshaft_{cname}_Shaft", radius=0.0095, depth=0.228, segments=20, axis="X",
                      location=(0.008, 0.0, 0.0), mat_name="machined_steel", col=col_eng, parent=cam_piv)
        # 4 эксцентриковых кулачка на каждом распредвале (по 2 на цилиндр!)
        for ci, xc in enumerate(S.CYL_X_LIST):
            for li, lx in enumerate((-0.018, +0.018)):
                ang_lobe = math.radians(ci * 180.0 + (25.0 if cname == "Exhaust" else -35.0))
                make_cylinder(f"CamLobe_{cname}_C{ci+1}_{li+1}", radius=0.0145, depth=0.010, segments=18, axis="X",
                              location=(xc + lx, 0.0045 * math.cos(ang_lobe), 0.0045 * math.sin(ang_lobe)),
                              mat_name="chrome", col=col_eng, parent=cam_piv)
        # Зубчатая звезда распредвала ГРМ справа (X = +0.114, точно в плоскости звезды коленвала!)
        make_helical_gear(f"CamSprocket_{cname}", teeth=36, pitch_radius=0.027, width=0.009,
                          bore_radius=0.010, helix_deg=0.0, axis="X",
                          location=(+0.114, 0.0, 0.0), mat_name="forged_steel", col=col_eng, parent=cam_piv)

    # Цепь ГРМ (Cam Chain — стальная пластинчатая цепь справа X=+0.114, связывающая коленвал и оба распредвала!)
    cam_chain_pts = [
        (+0.114, +0.021,  0.000),
        (+0.114, +0.048,  0.125),
        (+0.114, +0.056,  z_cam_axis),
        (+0.114, +0.030,  z_cam_axis + 0.027),
        (+0.114,  0.000,  z_cam_axis + 0.026),
        (+0.114, -0.030,  z_cam_axis + 0.027),
        (+0.114, -0.056,  z_cam_axis),
        (+0.114, -0.044,  0.125),
        (+0.114, -0.021,  0.000),
        (+0.114,  0.000, -0.022),
    ]
    make_tube_along_points("Engine_CamChain_Loop", cam_chain_pts, radius=0.0045, segments=10, samples=44,
                           closed=True, mat_name="chain_gold_plate", col=col_eng, parent=cyl_bank)
    # Башмак и натяжитель цепи ГРМ
    make_beam("Engine_CamChain_TensionerGuide", (+0.114, -0.050, 0.035), (+0.114, -0.060, 0.215),
              width=0.012, height=0.008, mat_name="trim_black_matte", col=col_eng, parent=cyl_bank)

    # =========================================================================
    # 3. ОРЕБРЁННЫЙ БЛОК ЦИЛИНДРОВ, ГБЦ И КАРТЕР (ЗАДНЯЯ ЧАСТЬ ПОСТОЯННА, ПЕРЕДНЯЯ = Eng_Cut_*)
    # =========================================================================
    # Задняя половина блока цилиндров с классическим горизонтальным оребрением (видна и в разрезе!)
    make_box("Engine_Block_RearBody", size=(0.244, 0.068, z_block_top - z_block_bot),
             location=(0.006, -0.038, 0.5 * (z_block_bot + z_block_top)), bevel=0.006,
             mat_name="engine_block_dark", col=col_eng, parent=cyl_bank)
    # Передняя половина блока цилиндров (скрывается в разрезе `15_engine_cutaway.jpg`!)
    make_box("Eng_Cut_Block_FrontBody", size=(0.244, 0.066, z_block_top - z_block_bot),
             location=(0.006, +0.036, 0.5 * (z_block_bot + z_block_top)), bevel=0.006,
             mat_name="engine_block_dark", col=col_eng, parent=cyl_bank)
    # 7 горизонтальных рёбер охлаждения по периметру блока (задние и передние разрезные отдельно!)
    for fi in range(7):
        zf = z_block_bot + 0.010 + fi * 0.0155
        make_box(f"Engine_BlockFin_Rear_{fi+1}", size=(0.278, 0.072, 0.0045),
                 location=(0.006, -0.052, zf), bevel=0.001,
                 mat_name="aluminum_machined", col=col_eng, parent=cyl_bank)
        make_box(f"Eng_Cut_BlockFin_Front_{fi+1}", size=(0.278, 0.104, 0.0045),
                 location=(0.006, +0.034, zf), bevel=0.001,
                 mat_name="aluminum_machined", col=col_eng, parent=cyl_bank)

    # ГБЦ (задняя постоянная часть с впускными окнами и бугелями распредвалов + передняя разрезная Eng_Cut_*)
    make_box("Engine_Head_RearBody", size=(0.256, 0.074, z_head_top - z_head_bot),
             location=(0.006, -0.040, 0.5 * (z_head_bot + z_head_top)), bevel=0.006,
             mat_name="aluminum_cast", col=col_eng, parent=cyl_bank)
    make_box("Eng_Cut_Head_FrontBody", size=(0.256, 0.072, z_head_top - z_head_bot),
             location=(0.006, +0.038, 0.5 * (z_head_bot + z_head_top)), bevel=0.006,
             mat_name="aluminum_cast", col=col_eng, parent=cyl_bank)
    # 3 горизонтальных ребра ГБЦ (задние постоянные, передние Eng_Cut_*)
    for fi in range(3):
        zf = z_head_bot + 0.014 + fi * 0.019
        make_box(f"Engine_HeadFin_Rear_{fi+1}", size=(0.284, 0.076, 0.005),
                 location=(0.006, -0.055, zf), bevel=0.001,
                 mat_name="aluminum_satin", col=col_eng, parent=cyl_bank)
        make_box(f"Eng_Cut_HeadFin_Front_{fi+1}", size=(0.284, 0.110, 0.005),
                 location=(0.006, +0.036, zf), bevel=0.001,
                 mat_name="aluminum_satin", col=col_eng, parent=cyl_bank)

    # Крышка ГБЦ DOHC (полированный алюминий + фирменная табличка "DOHC 8V · DS-650", скрывается в разрезе!)
    make_box("Eng_Cut_ValveCover_Main", size=(0.264, 0.164, 0.042),
             location=(0.006, 0.0, z_head_top + 0.018), bevel=0.012,
             mat_name="aluminum_satin", col=col_eng, parent=cyl_bank)
    # 2 полукруглые «торцевые пробки» распредвалов сбоку крышки ГБЦ (культовая деталь классического DOHC!)
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        for cy_off in (-0.030, +0.030):
            make_cylinder(f"Eng_Cut_CamPlug_{side}_{int(cy_off*100)}", radius=0.016, depth=0.014,
                          segments=18, axis="X", location=(0.006 + sgn * 0.134, cy_off, z_head_top + 0.006),
                          mat_name="chrome", col=col_eng, parent=cyl_bank)
    make_uv_plate("Eng_Cut_ValveCover_Plaque", width=0.215, height=0.092, thickness=0.004,
                  facing="+Z", location=(0.006, 0.0, z_head_top + 0.041),
                  mat_name="engine_valve_cover", col=col_eng, parent=cyl_bank)

    # Картер двигателя (задне-нижняя часть постоянная, передне-верхняя = Eng_Cut_*)
    make_box("Engine_Crankcase_RearHalf", size=(0.236, 0.105, 0.138),
             location=(0.0, S.Y_CRANK - 0.055, S.Z_CRANK - 0.012), bevel=0.014,
             mat_name="engine_crankcase_silver", col=col_eng, parent=root)
    make_box("Eng_Cut_Crankcase_FrontHalf", size=(0.232, 0.102, 0.134),
             location=(0.0, S.Y_CRANK + 0.045, S.Z_CRANK - 0.012), bevel=0.016,
             mat_name="engine_crankcase_silver", col=col_eng, parent=root)
    # Нижний оребрённый масляный поддон картера (Oil Sump, хорошо виден в `17_underbody.jpg`!)
    make_box("Eng_Cut_OilSump_Pan", size=(0.205, 0.255, 0.056),
             location=(0.0, -0.005, 0.254), bevel=0.010,
             mat_name="engine_block_dark", col=col_eng, parent=root)
    for sf in range(6):
        fx = -0.075 + sf * 0.030
        make_box(f"Eng_Cut_OilSump_Fin_{sf+1}", size=(0.006, 0.230, 0.014),
                 location=(fx, -0.005, 0.222), mat_name="aluminum_satin", col=col_eng, parent=root)

    # Левая круглая крышка генератора с эмблемой DS-650 + болты по кругу!
    make_cylinder("Engine_LeftAltCover", radius=0.068, depth=0.042, segments=32, axis="X",
                  location=(-0.150, S.Y_CRANK, S.Z_CRANK), bevel=0.008,
                  mat_name="engine_crankcase_silver", col=col_eng, parent=root)
    make_uv_disc("Engine_LeftAltBadge", radius=0.046, thickness=0.004, segments=28, facing="-X",
                 location=(-0.172, S.Y_CRANK, S.Z_CRANK), mat_name="engine_side_badge", col=col_eng, parent=root)
    # Синий накручиваемый масляный фильтр спереди-внизу картера (между выхлопными трубами!)
    make_cylinder("Engine_OilFilter_Blue", radius=0.034, depth=0.072, segments=24, axis="Y",
                  location=(0.0, S.Y_CRANK + 0.132, S.Z_CRANK - 0.055), bevel=0.005,
                  mat_name="oil_filter_blue", col=col_aux, parent=root)
    make_cylinder("Engine_OilFilter_Boss", radius=0.038, depth=0.026, segments=22, axis="Y",
                  location=(0.0, S.Y_CRANK + 0.096, S.Z_CRANK - 0.055),
                  mat_name="aluminum_cast", col=col_aux, parent=root)
    # Электростартер сверху позади блока цилиндров (классическая компоновка!)
    make_cylinder("Engine_StarterMotor", radius=0.032, depth=0.145, segments=22, axis="X",
                  location=(-0.015, -0.045, 0.488), bevel=0.005,
                  mat_name="engine_block_dark", col=col_aux, parent=root)
    # Водяная помпа слева-внизу картера
    make_cylinder("Engine_WaterPump", radius=0.032, depth=0.038, segments=20, axis="X",
                  location=(-0.132, 0.025, 0.292), bevel=0.005,
                  mat_name="aluminum_cast", col=col_aux, parent=root)
    # 2 катушки зажигания под топливным баком (прикручены стальным кронштейном к хребтовой трубе рамы!)
    make_box("Engine_IgnitionCoil_Bracket", size=(0.105, 0.024, 0.058),
             location=(0.0, 0.085, 0.778), bevel=0.002,
             mat_name="frame_graphite", col=col_aux, parent=root)
    for ci, xc in enumerate(S.CYL_X_LIST):
        make_cylinder(f"Engine_IgnitionCoil_{ci+1}", radius=0.019, depth=0.072, segments=16, axis="Y",
                      location=(xc * 0.72, 0.085, 0.752), bevel=0.003,
                      mat_name="trim_black_matte", col=col_aux, parent=root)

    # =========================================================================
    # 4. ДВА КАРБЮРАТОРА ПОСТОЯННОГО РАЗРЕЖЕНИЯ (CV) С ТРОСАМИ + РАДИАТОР ОХЛАЖДЕНИЯ
    # =========================================================================
    for ci, xc in enumerate(S.CYL_X_LIST):
        # Резиновый впускной патрубок от ГБЦ к карбюратору
        make_cylinder(f"Carb_{ci+1}_IntakeBoot", radius=0.024, depth=0.052, segments=18, axis="Y",
                      location=(xc, 0.032, 0.592), rotation=(math.radians(8.0), 0.0, 0.0),
                      mat_name="rubber_black", col=col_aux, parent=root)
        # Литой алюминиевый корпус карбюратора CV
        make_cylinder(f"Carb_{ci+1}_Body", radius=0.026, depth=0.068, segments=20, axis="Y",
                      location=(xc, -0.026, 0.600), mat_name="aluminum_satin", col=col_aux, parent=root)
        # Хромированный верхний купол вакуумной мембраны (культовая деталь классического байка!)
        make_cylinder(f"Carb_{ci+1}_VacuumCap", radius=0.029, r_top=0.024, depth=0.044, segments=22, axis="Z",
                      location=(xc, -0.026, 0.642), bevel=0.006,
                      mat_name="chrome", col=col_aux, parent=root)
        # Нижняя поплавковая камера с латунным сливным винтом
        make_box(f"Carb_{ci+1}_FloatBowl", size=(0.048, 0.054, 0.042),
                 location=(xc, -0.026, 0.562), bevel=0.008,
                 mat_name="aluminum_cast", col=col_aux, parent=root)
        # Задний резиновый патрубок к коробу воздушного фильтра (`Underseat_Airbox_Body`)!
        make_cylinder(f"Carb_{ci+1}_AirboxBoot", radius=0.025, depth=0.115, segments=18, axis="Y",
                      location=(xc, -0.108, 0.612), rotation=(math.radians(-8.0), 0.0, 0.0),
                      mat_name="rubber_black", col=col_aux, parent=root)

    # Ось синхронизации дроссельных заслонок + сектор привода тросов газа (между карбюраторами!)
    make_cylinder("Carb_ThrottleSyncShaft", radius=0.006, depth=0.172, segments=12, axis="X",
                  location=(0.0, -0.026, 0.605), mat_name="chrome", col=col_aux, parent=root)
    make_cylinder("Carb_ThrottlePulley", radius=0.022, depth=0.012, segments=20, axis="X",
                  location=(0.0, -0.026, 0.615), mat_name="bronze_brass", col=col_aux, parent=root)
    # Два троса газа (Push-Pull Throttle Cables) от карбюраторов вдоль рамы к рулевой колонке!
    for ti, tx in enumerate((-0.010, +0.010)):
        make_tube_along_points(
            f"Carb_ThrottleCable_{ti+1}",
            [(tx, -0.026, 0.625), (0.048 + tx, 0.145, 0.755), (0.055 + tx, 0.360, 0.855)],
            radius=0.0038, segments=8, samples=16, mat_name="rubber_black", col=col_aux, parent=root
        )
    # Топливный шланг от краника бака к тройнику карбюраторов
    make_tube_along_points(
        "Carb_FuelLine",
        [(-0.095, 0.010, 0.730), (-0.068, -0.015, 0.665), (0.0, -0.026, 0.595)],
        radius=0.0045, segments=8, samples=12, mat_name="rubber_black", col=col_aux, parent=root
    )

    # --- РАДИАТОР ЖИДКОСТНОГО ОХЛАЖДЕНИЯ С СОТАМИ, ВЕНТИЛЯТОРОМ И ПАТРУБКАМИ ---
    rad_loc = (0.0, S.Y_RADIATOR, S.Z_RADIATOR)
    rad_rot = (math.radians(-10.0), 0.0, 0.0)
    make_box("Radiator_Frame", size=(0.315, 0.036, 0.195), location=rad_loc, rotation=rad_rot,
             bevel=0.005, mat_name="frame_graphite", col=col_aux, parent=root)
    # Боковые алюминиевые бачки радиатора + сердцевина с bump-сотами!
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        make_box(f"Radiator_SideTank_{side}", size=(0.028, 0.044, 0.198),
                 location=(sgn * 0.152, S.Y_RADIATOR, S.Z_RADIATOR), rotation=rad_rot,
                 bevel=0.005, mat_name="aluminum_satin", col=col_aux, parent=root)
        # Крепление радиатора к передним трубам дуплексной рамы
        make_beam(f"Radiator_Mount_{side}",
                  (sgn * 0.145, S.Y_RADIATOR - 0.012, S.Z_RADIATOR + 0.060),
                  (sgn * 0.122, 0.355, 0.580),
                  width=0.012, height=0.018, mat_name="frame_graphite", col=col_aux, parent=root)
    rad_core = make_uv_plate("Radiator_FinsCore", width=0.278, height=0.172, thickness=0.028,
                             facing="+Y", location=(0.0, S.Y_RADIATOR + 0.006, S.Z_RADIATOR),
                             rotation=rad_rot, mat_name="radiator_fins", col=col_aux, parent=root,
                             u_scale=1.5, v_scale=1.0)
    # Заливная пробка радиатора справа-сверху + электровентилятор сзади радиатора
    make_cylinder("Radiator_Cap", radius=0.020, depth=0.016, segments=18, axis="Z",
                  location=(+0.132, S.Y_RADIATOR + 0.016, S.Z_RADIATOR + 0.106),
                  mat_name="chrome", col=col_aux, parent=root)
    make_cylinder("Radiator_FanShroud", radius=0.072, depth=0.026, segments=24, axis="Y",
                  location=(0.0, S.Y_RADIATOR - 0.028, S.Z_RADIATOR), rotation=rad_rot,
                  mat_name="trim_black_matte", col=col_aux, parent=root)
    # Два толстых резиновых патрубка охлаждения (верхний к ГБЦ, нижний к водяной помпе слева!)
    make_tube_along_points(
        "Radiator_HoseUpper",
        [(+0.145, S.Y_RADIATOR - 0.018, S.Z_RADIATOR + 0.068),
         (+0.138, 0.255, 0.618), (+0.088, 0.175, 0.605)],
        radius=0.013, segments=14, samples=16, mat_name="rubber_black", col=col_aux, parent=root
    )
    make_tube_along_points(
        "Radiator_HoseLower",
        [(-0.145, S.Y_RADIATOR - 0.018, S.Z_RADIATOR - 0.065),
         (-0.152, 0.220, 0.370), (-0.132, 0.040, 0.295)],
        radius=0.013, segments=14, samples=18, mat_name="rubber_black", col=col_aux, parent=root
    )

    # =========================================================================
    # 5. ВЫХЛОПНАЯ СИСТЕМА 2-В-1: 2 ХРОМИРОВАННЫХ КОЛЕНА -> СБОРНИК ПОД КАРТЕРОМ -> ГЛУШИТЕЛЬ СПРАВА!
    # =========================================================================
    for ci, xc in enumerate(S.CYL_X_LIST):
        # Выпускной фланец с рёбрами охлаждения на передней стенке ГБЦ
        exh_y0 = S.Y_CRANK + 0.220 * math.sin(S.CYL_TILT_RAD) + 0.062
        exh_z0 = S.Z_CRANK + 0.220 * math.cos(S.CYL_TILT_RAD)
        make_cylinder(f"Exhaust_Flange_C{ci+1}", radius=0.028, depth=0.016, segments=18, axis="Y",
                      location=(xc, exh_y0, exh_z0), mat_name="aluminum_satin", col=col_aux, parent=root)
        # Блестящее изогнутое колено выхлопного коллектора от ГБЦ вниз под картер к сборнику 2-в-1!
        header_pts = [
            (xc,             exh_y0 - 0.008, exh_z0),
            (xc * 1.15,      0.325,          0.535),
            (xc * 1.20,      0.338,          0.375),
            (xc * 1.05,      0.265,          0.222),
            (xc * 0.55 + 0.025, 0.085,       0.200),
            (+0.055,        -0.060,          0.200),
        ]
        make_tube_along_points(
            f"Exhaust_HeaderPipe_C{ci+1}", header_pts, radius=0.0195, segments=18, samples=34,
            mat_name="exhaust_chrome", col=col_aux, parent=root
        )

    # Сборник-катализатор 2-в-1 под картером + соединительная труба вправо к глушителю!
    make_cylinder("Exhaust_Collector_2in1", radius=0.036, depth=0.165, segments=22, axis="Y",
                  location=(+0.058, -0.105, 0.202), bevel=0.008,
                  mat_name="exhaust_heat_tint", col=col_aux, parent=root)
    # Кронштейн сборника к нижней трубе рамы (гарантирует жёсткость по BVH!)
    make_beam("Exhaust_CollectorMount", (+0.058, -0.145, 0.215), (+0.125, -0.150, 0.228),
              width=0.012, height=0.016, mat_name="frame_graphite", col=col_aux, parent=root)

    # Переходная труба от сборника вправо вокруг маятника к классическому восходящему глушителю!
    midpipe_pts = [
        (+0.058, -0.175, 0.202),
        (+0.138, -0.245, 0.218),
        (+0.188, -0.325, 0.265),
        (+0.196, -0.420, 0.315),
    ]
    make_tube_along_points("Exhaust_MidPipe", midpipe_pts, radius=0.024, segments=18, samples=22,
                           mat_name="exhaust_chrome", col=col_aux, parent=root)

    # Длинный классический хромированный глушитель-мегафон справа (под углом вверх +17°, до Y = -0.84!)
    muf_p1 = Vector((+0.196, -0.405, 0.310))
    muf_p2 = Vector((+0.202, -0.855, 0.448))
    muf_diff = muf_p2 - muf_p1
    muf_len = muf_diff.length
    muf_mid = 0.5 * (muf_p1 + muf_p2)
    muf_rot = muf_diff.normalized().to_track_quat("Z", "Y").to_euler()

    make_cylinder("Exhaust_Muffler_ChromeCan", radius=0.044, r_top=0.056, depth=muf_len,
                  segments=32, axis="Z", location=muf_mid, rotation=muf_rot, bevel=0.008,
                  mat_name="exhaust_chrome", col=col_aux, parent=root)
    # Задний полированный колпак глушителя и тёмное выпускное сопло (dB-killer)
    make_cylinder("Exhaust_Muffler_EndCap", radius=0.055, r_top=0.036, depth=0.042,
                  segments=28, axis="Z", location=muf_p2 + muf_diff.normalized() * 0.018,
                  rotation=muf_rot, bevel=0.004, mat_name="chrome", col=col_aux, parent=root)
    make_hollow_cylinder("Exhaust_Muffler_Outlet", r_outer=0.024, r_inner=0.018, depth=0.038,
                         segments=22, axis="Z", location=muf_p2 + muf_diff.normalized() * 0.034,
                         rotation=muf_rot, mat_name="frame_black_gloss", col=col_aux, parent=root)
    # Хомут и кронштейн подвеса глушителя к правой пассажирской подножке (`PassPeg_Clevis_R`)!
    make_cylinder("Exhaust_Muffler_ClampBand", radius=0.054, depth=0.026, segments=28, axis="Z",
                  location=muf_p1 + muf_diff * 0.42, rotation=muf_rot,
                  mat_name="aluminum_machined", col=col_aux, parent=root)
    make_beam("Exhaust_Muffler_Hanger",
              (+0.198, -0.590, 0.405), (+0.162, S.PASS_PEG_Y, S.PASS_PEG_Z - 0.008),
              width=0.010, height=0.024, bevel=0.002, mat_name="aluminum_satin", col=col_aux, parent=root)

    return eng_pivots
