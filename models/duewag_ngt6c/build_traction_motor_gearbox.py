# -*- coding: utf-8 -*-
"""
Модуль музейных учебных разрезов тягового привода DUEWAG NGT 6C (1996):
1. Коллекция 05_Traction_Motor_3Phase_AC (для рендера 15_engine_cutaway.jpg!):
   - Трёхфазный асинхронный тяговый электродвигатель (~180 кВт, 3~ AC) на моторной тележке A
     (X = +0.420, Y = +10.200, Z = +0.330, продольная ось Y);
   - Скрываемый оребрённый корпус статора и подшипниковые щиты (для режима разреза!);
   - Шихтованный пакет статора с 24 зубцами/пазами;
   - Пышная 3-фазная медная обмотка статора (24 стержня в пазах + 24 объёмные лобовые дуги спереди
     и сзади + бандажные кольца + 3-фазный токоотвод U/V/W в клеммную коробку!);
   - Короткозамкнутый ротор («беличья клетка») на пивоте TractionMotor_Rotor_Pivot (вращается драйвером
     engine_crank_deg!): вал, шихтованный сердечник, 28 скошенных алюминиевых стержней, 2 короткозамыкающих
     кольца с лопаточками + центробежный вентилятор охлаждения (14 лопаток!) + 2 шарикоподшипника!
2. Коллекция 06_Gearbox_Planetary_Bevel (для рендера 16_gearbox_cutaway.jpg!):
   - Компактный бортовой планетарно-конический редуктор низкопольной тележки
     (X = +0.420, Y = +11.100, Z = +0.330 — на передней оси тележки A!);
   - Скрываемый разъёмный литой картер редуктора (для режима разреза!);
   - Входной вал с эластичной зубчатой муфтой, спирально-коническая угловая пара 90°
     (ведущая коническая шестерня вдоль Y -> крупная ведомая коническая шестерня вдоль X!),
   - Планетарная ступень редукции: косозубая солнечная шестерня (18T), 3 косозубых сателлита (14T)
     на стальном водиле с бронзовыми осями и коронная шестерня (46T) + роликовые подшипники!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_tube_along_points, make_helical_gear,
    make_bevel_gear, create_mesh_object,
)


def _build_3phase_traction_motor(parent_bogie, col):
    """Строит музейный 3-фазный асинхронный тяговый электродвигатель с полной внутренней начинкой."""
    # Центр двигателя в локальных координатах Bogie_A_Steer_Pivot (где Y=0 — центр тележки, Z=0 — ось колёс!)
    mx, my, mz = S.X_MOTOR_AXIS, 0.0, 0.0
    motor_root = make_empty("TractionMotor_3Phase_Root", location=(mx, my, mz),
                            col=col, parent=parent_bogie, size=0.08)

    # --- 1. НАРУЖНЫЙ ОРЕБРЁННЫЙ КОРПУС И ЩИТЫ (скрываются в 15_engine_cutaway.jpg!) ---
    # Нижняя опора двигателя (НЕ скрывается, удерживает статор в раме тележки!)
    make_box("TM_MountingFoot", (0.28, 0.56, 0.085),
             location=(0.0, 0.0, -0.205), bevel=0.008,
             mat_name="cast_iron", col=col, parent=motor_root)
    make_box("TM_FrameStrut", (0.38, 0.14, 0.075),
             location=(0.24, 0.0, 0.055), bevel=0.006,
             mat_name="bogie_frame_grey", col=col, parent=motor_root)

    # Наружный оребрённый корпус (объединён в 1 меш, чтобы легко скрывать на разрезе!)
    bm_case = bmesh.new()
    # Полый корпус R_out=0.208, R_in=0.184, L=0.68 вдоль Y
    n_seg = 36
    L_h = 0.34
    for r_o, r_i in [(0.208, 0.184)]:
        ro_f, ro_r, ri_f, ri_r = [], [], [], []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            ca, sa = math.cos(a), math.sin(a)
            ro_f.append(bm_case.verts.new((r_o * ca,  L_h, r_o * sa)))
            ro_r.append(bm_case.verts.new((r_o * ca, -L_h, r_o * sa)))
            ri_f.append(bm_case.verts.new((r_i * ca,  L_h, r_i * sa)))
            ri_r.append(bm_case.verts.new((r_i * ca, -L_h, r_i * sa)))
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm_case.faces.new((ro_r[k], ro_r[k2], ro_f[k2], ro_f[k]))
            bm_case.faces.new((ri_f[k], ri_f[k2], ri_r[k2], ri_r[k]))
            bm_case.faces.new((ro_f[k], ro_f[k2], ri_f[k2], ri_f[k]))
            bm_case.faces.new((ri_r[k], ri_r[k2], ro_r[k2], ro_r[k]))
    # 16 продольных рёбер охлаждения прямо в корпусе
    for fi in range(16):
        a = 2.0 * math.pi * fi / 16.0
        ret = bmesh.ops.create_cube(bm_case, size=1.0)
        bmesh.ops.scale(bm_case, vec=Vector((0.026, 0.64, 0.012)), verts=ret["verts"])
        bmesh.ops.rotate(bm_case, matrix=Matrix.Rotation(-a, 3, "Y"), verts=ret["verts"])
        bmesh.ops.translate(bm_case, vec=Vector((0.215 * math.cos(a), 0.0, 0.215 * math.sin(a))), verts=ret["verts"])
    create_mesh_object("Motor_Cutaway_OuterHousing", bm_case, mat_name="motor_housing_blue",
                       col=col, parent=motor_root, smooth=True, edge_split_deg=35.0)

    # Передний и задний подшипниковые щиты (также скрываются в 15_engine_cutaway.jpg!)
    make_hollow_cylinder("Motor_Cutaway_FrontShield", r_outer=0.206, r_inner=0.056, depth=0.048,
                         segments=32, axis="Y", location=(0.0, 0.360, 0.0),
                         mat_name="motor_housing_blue", col=col, parent=motor_root)
    make_hollow_cylinder("Motor_Cutaway_RearShield", r_outer=0.206, r_inner=0.056, depth=0.048,
                         segments=32, axis="Y", location=(0.0, -0.360, 0.0),
                         mat_name="motor_housing_blue", col=col, parent=motor_root)
    make_box("Motor_Cutaway_TermBox", (0.14, 0.16, 0.10),
             location=(0.0, 0.12, 0.235), bevel=0.010,
             mat_name="cast_iron", col=col, parent=motor_root)

    # --- 2. ШИХТОВАННЫЙ ПАКЕТ СТАТОРА С 24 ПАЗАМИ (срез на 110° спереди-справа для учебного вида!) ---
    # Нижняя/задняя часть пакета (250°) видна всегда, верхний/правый сектор 110° — отдельный объект
    # Motor_Cutaway_StatorUpperArc (скрывается в 15_engine_cutaway, открывая 3-фазную медную обмотку и ротор!).
    def build_stator_arc(obj_name, a_start_deg, a_end_deg, n_slots):
        bm = bmesh.new()
        r_out = 0.182
        r_slot = 0.156
        r_in = 0.124
        y_h = 0.205
        pts_2d = []
        # Внешняя дуга
        n_ext = n_slots * 4
        for i in range(n_ext + 1):
            a = math.radians(a_start_deg + (a_end_deg - a_start_deg) * (i / n_ext))
            pts_2d.append((r_out * math.cos(a), r_out * math.sin(a)))
        # Внутренний зубчатый профиль (в обратном порядке, образует 24 чётких паза!)
        for s in range(n_slots - 1, -1, -1):
            a0 = math.radians(a_start_deg + (a_end_deg - a_start_deg) * (s / n_slots))
            a1 = math.radians(a_start_deg + (a_end_deg - a_start_deg) * ((s + 1) / n_slots))
            da = a1 - a0
            for rad, af in [
                (r_in,   a0 + da * 0.85),
                (r_slot, a0 + da * 0.72),
                (r_slot, a0 + da * 0.28),
                (r_in,   a0 + da * 0.15),
            ]:
                pts_2d.append((rad * math.cos(af), rad * math.sin(af)))
        front_v = [bm.verts.new((px,  y_h, pz)) for (px, pz) in pts_2d]
        rear_v  = [bm.verts.new((px, -y_h, pz)) for (px, pz) in pts_2d]
        nv = len(pts_2d)
        for k in range(nv):
            k2 = (k + 1) % nv
            bm.faces.new((rear_v[k], rear_v[k2], front_v[k2], front_v[k]))
        bm.faces.new(front_v)
        bm.faces.new(list(reversed(rear_v)))
        return create_mesh_object(obj_name, bm, mat_name="silicon_steel_lam",
                                  col=col, parent=motor_root, smooth=False)

    # Нижние 240° (16 пазов) остаются видны на разрезе; верхне-правый сектор 120° (8 пазов) скрывается!
    build_stator_arc("TM_StatorCore_Main240", 95.0, 335.0, 16)
    build_stator_arc("Motor_Cutaway_StatorUpperArc", -25.0, 95.0, 8)

    # --- 3. ПЫШНАЯ 3-ФАЗНАЯ МЕДНАЯ ОБМОТКА СТАТОРА (24 катушки + лобовые дуги + клеммы U/V/W!) ---
    bm_cu = bmesh.new()
    n_coils = 24
    r_cu = 0.144
    for ci in range(n_coils):
        ang = 2.0 * math.pi * ci / n_coils
        # Оставляем маленькое окошко-вырез на 3 катушки в верхне-правом квадранте? Нет, лучше в самих пазах
        # показывать плотные медные стержни по всему нижнему/боковому сектору + 2 пышных лобовых кольца!
        if 10.0 <= math.degrees(ang) <= 70.0:
            continue  # элегантный учебный вырез в обмотке, чтобы ротор и беличья клетка были видны как на ладони!
        cx, cz = r_cu * math.cos(ang), r_cu * math.sin(ang)
        # Стержень катушки в пазу (проходит через весь статор)
        ret = bmesh.ops.create_cube(bm_cu, size=1.0)
        bmesh.ops.scale(bm_cu, vec=Vector((0.022, 0.45, 0.014)), verts=ret["verts"])
        bmesh.ops.rotate(bm_cu, matrix=Matrix.Rotation(-ang, 3, "Y"), verts=ret["verts"])
        bmesh.ops.translate(bm_cu, vec=Vector((cx, 0.0, cz)), verts=ret["verts"])
        # Лобовые изогнутые части обмотки спереди (+Y) и сзади (-Y)
        for end_y in (-0.255, 0.255):
            ret_e = bmesh.ops.create_icosphere(bm_cu, subdivisions=2, radius=0.024)
            bmesh.ops.scale(bm_cu, vec=Vector((0.85, 1.85, 0.85)), verts=ret_e["verts"])
            bmesh.ops.translate(bm_cu, vec=Vector((r_cu * 1.04 * math.cos(ang), end_y, r_cu * 1.04 * math.sin(ang))), verts=ret_e["verts"])
    create_mesh_object("TM_Stator_CopperWindings", bm_cu, mat_name="copper_winding",
                       col=col, parent=motor_root, smooth=True, edge_split_deg=45.0)

    # Бандажные кольца лобовых частей обмотки (жёлтый стеклобандаж) + 3 фазные медные выводы U, V, W!
    for end_lbl, end_y in [("Front", 0.265), ("Rear", -0.265)]:
        make_hollow_cylinder(f"TM_EndWindingBand_{end_lbl}", r_outer=0.168, r_inner=0.128, depth=0.042,
                             segments=32, axis="Y", location=(0.0, end_y, 0.0),
                             mat_name="copper_winding", col=col, parent=motor_root)
    for fi, fy in enumerate([0.06, 0.12, 0.18]):
        make_cylinder(f"TM_PhaseLead_{fi+1}", radius=0.010, depth=0.11, segments=10, axis="Z",
                      location=(0.0, fy, 0.185), mat_name="copper_winding", col=col, parent=motor_root)

    # --- 4. КОРОТКОЗАМКНУТЫЙ РОТОР («БЕЛИЧЬЯ КЛЕТКА») + ВЕНТИЛЯТОР (драйвер engine_crank_deg!) ---
    rotor_piv = make_empty("TractionMotor_Rotor_Pivot", location=(0.0, 0.0, 0.0),
                           col=col, parent=motor_root, size=0.08)

    # Главный шлицевой вал ротора (выходит вперёд прямо к входной муфте редуктора на Y = +0.90!)
    make_cylinder("TM_Rotor_MainShaft", radius=0.036, depth=0.98, segments=24, axis="Y",
                  location=(0.0, 0.09, 0.0), bevel=0.004,
                  mat_name="machined_steel", col=col, parent=rotor_piv)
    # Шихтованный цилиндрический сердечник ротора
    make_cylinder("TM_Rotor_LaminatedCore", radius=0.106, depth=0.39, segments=32, axis="Y",
                  location=(0.0, 0.0, 0.0), bevel=0.004,
                  mat_name="silicon_steel_lam", col=col, parent=rotor_piv)

    # 28 скошенных алюминиево-медных стержней «беличьей клетки» ротора + 2 торцевых короткозамыкающих кольца!
    bm_cage = bmesh.new()
    n_bars = 28
    r_bar = 0.109
    skew_rad = math.radians(12.0)  # фирменный скос пазов ротора для тихой работы без пульсаций!
    for bi in range(n_bars):
        a0 = 2.0 * math.pi * bi / n_bars
        a1 = a0 + skew_rad
        p0 = Vector((r_bar * math.cos(a0), -0.208, r_bar * math.sin(a0)))
        p1 = Vector((r_bar * math.cos(a1),  0.208, r_bar * math.sin(a1)))
        mid = 0.5 * (p0 + p1)
        vec = p1 - p0
        q = vec.to_track_quat("Y", "Z")
        ret = bmesh.ops.create_cube(bm_cage, size=1.0)
        bmesh.ops.scale(bm_cage, vec=Vector((0.010, vec.length, 0.012)), verts=ret["verts"])
        bmesh.ops.rotate(bm_cage, matrix=q.to_matrix(), verts=ret["verts"])
        bmesh.ops.translate(bm_cage, vec=mid, verts=ret["verts"])
    create_mesh_object("TM_Rotor_SquirrelCageBars", bm_cage, mat_name="rotor_aluminum",
                       col=col, parent=rotor_piv, smooth=True, edge_split_deg=35.0)

    # 2 короткозамыкающих торцевых кольца с литыми вентиляционными лопатками
    for elbl, ey in [("Front", 0.212), ("Rear", -0.212)]:
        make_hollow_cylinder(f"TM_Rotor_ShortRing_{elbl}", r_outer=0.114, r_inner=0.072, depth=0.026,
                             segments=32, axis="Y", location=(0.0, ey, 0.0),
                             mat_name="rotor_aluminum", col=col, parent=rotor_piv)

    # Центробежный вентилятор охлаждения на заднем конце вала ротора (диск + 14 профилированных лопаток!)
    y_fan = -0.295
    make_cylinder("TM_CoolingFan_Hub", radius=0.056, depth=0.052, segments=20, axis="Y",
                  location=(0.0, y_fan, 0.0), mat_name="cast_aluminum", col=col, parent=rotor_piv)
    make_cylinder("TM_CoolingFan_Backplate", radius=0.158, depth=0.012, segments=32, axis="Y",
                  location=(0.0, y_fan + 0.022, 0.0), mat_name="cast_aluminum", col=col, parent=rotor_piv)
    bm_fan = bmesh.new()
    for fi in range(14):
        a = 2.0 * math.pi * fi / 14.0
        ret = bmesh.ops.create_cube(bm_fan, size=1.0)
        bmesh.ops.scale(bm_fan, vec=Vector((0.098, 0.044, 0.008)), verts=ret["verts"])
        bmesh.ops.rotate(bm_fan, matrix=Matrix.Rotation(-a, 3, "Y"), verts=ret["verts"])
        bmesh.ops.translate(bm_fan, vec=Vector((0.104 * math.cos(a), y_fan, 0.104 * math.sin(a))), verts=ret["verts"])
    create_mesh_object("TM_CoolingFan_Blades", bm_fan, mat_name="rotor_aluminum",
                       col=col, parent=rotor_piv, smooth=True, edge_split_deg=35.0)

    # Передний и задний шарикоподшипники вала ротора (кольца + 12 шариков!)
    for blbl, by in [("Front", 0.355), ("Rear", -0.355)]:
        make_hollow_cylinder(f"TM_Bearing_{blbl}_Outer", r_outer=0.068, r_inner=0.056, depth=0.028,
                             segments=24, axis="Y", location=(0.0, by, 0.0),
                             mat_name="gear_hardened_steel", col=col, parent=motor_root)
        make_hollow_cylinder(f"TM_Bearing_{blbl}_Inner", r_outer=0.045, r_inner=0.035, depth=0.028,
                             segments=24, axis="Y", location=(0.0, by, 0.0),
                             mat_name="gear_hardened_steel", col=col, parent=rotor_piv)
        bm_b = bmesh.new()
        for si in range(12):
            a = 2.0 * math.pi * si / 12.0
            ret = bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=0.0075)
            bmesh.ops.translate(bm_b, vec=Vector((0.0505 * math.cos(a), by, 0.0505 * math.sin(a))), verts=ret["verts"])
        create_mesh_object(f"TM_Bearing_{blbl}_Balls", bm_b, mat_name="chrome",
                           col=col, parent=rotor_piv, smooth=True)

    return motor_root, rotor_piv


def _build_planetary_bevel_gearbox(parent_bogie, col):
    """Строит компактный бортовой планетарно-конический редуктор низкопольной тележки
    (расположен на передней оси тележки A: X_local = +0.420, Y_local = +0.900, Z_local = 0.0):
    - Входной вал с эластичной зубчатой муфтой (стыкуется с валом тягового электродвигателя!);
    - Угловая пара спирально-конических шестерён 90° (переводит продольный момент вдоль Y на поперечную ось X);
    - Планетарный редуктор (солнечная шестерня + 3 сателлита на водиле + коронная шестерня);
    - Конические роликоподшипники и скрываемый разъёмный литой алюминиевый картер!
    """
    gx, gy, gz = S.X_GEARBOX_X, S.BOGIE_WB * 0.5, 0.0
    gbx_root = make_empty("Gearbox_PlanetaryBevel_Root", location=(gx, gy, gz),
                          col=col, parent=parent_bogie, size=0.08)

    # --- 1. РАЗЪЁМНЫЙ ЛИТОЙ КАРТЕР РЕДУКТОРА (скрывается в 16_gearbox_cutaway.jpg!) ---
    make_box("Gearbox_Cutaway_HousingUpper", (0.36, 0.38, 0.19),
             location=(0.06, -0.04, 0.10), bevel=0.024,
             mat_name="cast_aluminum", col=col, parent=gbx_root)
    make_box("Gearbox_Cutaway_HousingLower", (0.36, 0.38, 0.19),
             location=(0.06, -0.04, -0.10), bevel=0.024,
             mat_name="cast_aluminum", col=col, parent=gbx_root)
    make_cylinder("Gearbox_Cutaway_InputBell", radius=0.105, depth=0.22, segments=24, axis="Y",
                  location=(0.0, -0.25, 0.0), bevel=0.012,
                  mat_name="cast_aluminum", col=col, parent=gbx_root)

    # Несущий реактивный кронштейн редуктора к раме тележки (остаётся виден на разрезе!)
    make_box("GBX_TorqueReactionArm", (0.085, 0.24, 0.075),
             location=(-0.06, -0.14, -0.165), bevel=0.008,
             mat_name="cast_iron", col=col, parent=gbx_root)

    # --- 2. ВХОДНОЙ ВАЛ И ЭЛАСТИЧНАЯ ЗУБЧАТАЯ МУФТА (стыкуется с валом двигателя!) ---
    make_cylinder("GBX_InputShaft", radius=0.032, depth=0.38, segments=22, axis="Y",
                  location=(0.0, -0.29, 0.0), mat_name="machined_steel", col=col, parent=gbx_root)
    make_helical_gear("GBX_ElasticCoupling_Hub", teeth=24, pitch_radius=0.066, width=0.055,
                      bore_radius=0.030, helix_deg=0.0, axis="Y",
                      location=(0.0, -0.41, 0.0), mat_name="gear_bronze", col=col, parent=gbx_root)
    make_hollow_cylinder("GBX_ElasticCoupling_Sleeve", r_outer=0.076, r_inner=0.058, depth=0.068,
                         segments=24, axis="Y", location=(0.0, -0.41, 0.0),
                         mat_name="rubber_black", col=col, parent=gbx_root)
    # Входной конический подшипник
    make_hollow_cylinder("GBX_InputBearing", r_outer=0.068, r_inner=0.034, depth=0.032,
                         segments=24, axis="Y", location=(0.0, -0.22, 0.0),
                         mat_name="gear_hardened_steel", col=col, parent=gbx_root)

    # --- 3. УГЛОВАЯ ПАРА СПИРАЛЬНО-КОНИЧЕСКИХ ШЕСТЕРЁН (90°: ось Y -> ось X!) ---
    # Ведущая коническая шестерня на входном валу (смотрит вперёд вдоль +Y)
    make_bevel_gear("GBX_BevelPinion_Input", teeth=15, r_outer=0.068, r_inner=0.040, height=0.052,
                    bore=0.028, axis="Y", location=(0.0, -0.125, 0.0),
                    rotation=(math.pi, 0.0, 0.0),
                    mat_name="gear_hardened_steel", col=col, parent=gbx_root)

    # Крупная ведомая коническая шестерня на промежуточном поперечном валу (ось X, зубы смотрят влево/вниз в зацепление!)
    make_bevel_gear("GBX_BevelCrown_Wheel", teeth=29, r_outer=0.132, r_inner=0.088, height=0.048,
                    bore=0.042, axis="X", location=(0.068, 0.0, 0.0),
                    rotation=(0.0, math.pi, 0.0),
                    mat_name="gear_hardened_steel", col=col, parent=gbx_root)
    # Опорная ступица ведомой конической шестерни (жёстко связана с солнечной шестернёй планетарки!)
    make_cylinder("GBX_CrossShaft_Hollow", radius=0.046, depth=0.34, segments=24, axis="X",
                  location=(0.095, 0.0, 0.0), mat_name="machined_steel", col=col, parent=gbx_root)

    # --- 4. КОМПАКТНАЯ ПЛАНЕТАРНАЯ СТУПЕНЬ РЕДУКЦИИ (вдоль оси X, X_local = +0.165!) ---
    xp = 0.168
    # Солнечная косозубая шестерня (центр планетарки, 18 зубьев)
    make_helical_gear("GBX_Planetary_SunGear", teeth=18, pitch_radius=0.056, width=0.058,
                      bore_radius=0.036, helix_deg=18.0, axis="X",
                      location=(xp, 0.0, 0.0), mat_name="gear_hardened_steel", col=col, parent=gbx_root)

    # 3 косозубых сателлита (14 зубьев) на стальном водиле с бронзовыми втулками!
    r_orbit = 0.098
    for pi in range(3):
        ang = 2.0 * math.pi * pi / 3.0 + math.radians(15.0)
        py = r_orbit * math.cos(ang)
        pz = r_orbit * math.sin(ang)
        make_helical_gear(f"GBX_Planetary_Planet_{pi+1}", teeth=14, pitch_radius=0.042, width=0.054,
                          bore_radius=0.016, helix_deg=-18.0, axis="X",
                          location=(xp, py, pz), mat_name="gear_bronze", col=col, parent=gbx_root)
        # Ось сателлита (входит в водило!)
        make_cylinder(f"GBX_Planetary_Pin_{pi+1}", radius=0.016, depth=0.092, segments=16, axis="X",
                      location=(xp + 0.015, py, pz), mat_name="machined_steel", col=col, parent=gbx_root)

    # 3-лучевое ажурное водило планетарного ряда (открывает прямой обзор на солнечную шестерню и сателлиты!)
    make_cylinder("GBX_Planetary_CarrierHub", radius=0.058, depth=0.036, segments=24, axis="X",
                  location=(xp + 0.056, 0.0, 0.0), bevel=0.004,
                  mat_name="cast_iron", col=col, parent=gbx_root)
    for pi in range(3):
        ang = 2.0 * math.pi * pi / 3.0 + math.radians(15.0)
        make_box(f"GBX_Planetary_CarrierArm_{pi+1}", (0.022, 0.105, 0.034),
                 location=(xp + 0.054, 0.052 * math.cos(ang), 0.052 * math.sin(ang)),
                 rotation=(ang, 0.0, 0.0), bevel=0.004,
                 mat_name="cast_iron", col=col, parent=gbx_root)

    # Коронная шестерня (эпицикл — показана с учебным вырезом на верхнем секторе или полным зубчатым венцом!)
    make_hollow_cylinder("GBX_Planetary_RingGearBody", r_outer=0.162, r_inner=0.142, depth=0.062,
                         segments=36, axis="X", location=(xp, 0.0, 0.0),
                         mat_name="gear_hardened_steel", col=col, parent=gbx_root)
    # Внутренние зубья коронной шестерни (42 зубца по внутренней окружности!)
    bm_rg = bmesh.new()
    for ti in range(42):
        a = 2.0 * math.pi * ti / 42.0
        ret = bmesh.ops.create_cube(bm_rg, size=1.0)
        bmesh.ops.scale(bm_rg, vec=Vector((0.056, 0.009, 0.008)), verts=ret["verts"])
        bmesh.ops.rotate(bm_rg, matrix=Matrix.Rotation(a, 3, "X"), verts=ret["verts"])
        bmesh.ops.translate(bm_rg, vec=Vector((xp, 0.140 * math.cos(a), 0.140 * math.sin(a))), verts=ret["verts"])
    create_mesh_object("GBX_Planetary_RingTeeth", bm_rg, mat_name="gear_hardened_steel",
                       col=col, parent=gbx_root, smooth=False)

    # Выходные подшипники на оси тележки
    for bx_lbl, bx in [("Left", -0.02), ("Right", 0.245)]:
        make_hollow_cylinder(f"GBX_AxleBearing_{bx_lbl}", r_outer=0.078, r_inner=0.044, depth=0.032,
                             segments=24, axis="X", location=(bx, 0.0, 0.0),
                             mat_name="gear_hardened_steel", col=col, parent=gbx_root)

    return gbx_root


def build_traction_motor_and_gearbox(bogie_a_piv):
    """Главная функция сборки учебного 3-фазного асинхронного тягового электродвигателя
    и компактного бортового планетарно-конического редуктора на моторной тележке A.
    """
    col_motor = get_or_create_collection("05_Traction_Motor_3Phase_AC")
    col_gbx = get_or_create_collection("06_Gearbox_Planetary_Bevel")

    motor_root, rotor_piv = _build_3phase_traction_motor(bogie_a_piv, col_motor)
    gbx_root = _build_planetary_bevel_gearbox(bogie_a_piv, col_gbx)
    return motor_root, rotor_piv, gbx_root
