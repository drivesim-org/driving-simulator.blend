# -*- coding: utf-8 -*-
"""
Модуль крышного силового оборудования DUEWAG NGT 6C (1996) — для ракурсов 13_trunk_open и 14_engine_bay:
Так как 70% пола трамвая низкопольные (Z = 0.35 м), всё тяговое электрооборудование вынесено на крышу
в продольные контейнеры, скрытые крышным фальшбортом-кожухом:
1. Секция B (центр, под открываемым драйвером open_trunk крышным люком!):
   - Главный тяговый IGBT-инвертор (600V DC -> 3~ AC, 2×180 kW): массивный оребрённый алюминиевый радиатор,
     6 силовых IGBT-модулей, 3 медные фазные шины U/V/W, 8 синих электролитических конденсаторов DC-link,
     сетевой дроссель, плата оптических драйверов и заводская табличка DUEWAG NGT 6C;
2. Секция B (перед, Y = +1.70..+3.18): блок тормозных резисторов реостатного торможения с зигзагообразными
   стальными лентами на фарфоровых изоляторах;
3. Секция B (зад, Y = -3.18..-1.70) и секции A/C: крышные кондиционеры салона и кабины с двойными осевыми
   вентиляторами конденсатора и медными теплообменниками;
4. Секция A (позади полупантографа, Y = +5.4..+7.6): главный быстродействующий выключатель 600V DC (БВ),
   ограничитель перенапряжений и высоковольтный ввод кабелей!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, create_mesh_object, assign_planar_uv,
)


def _build_igbt_inverter_bay(root, col):
    """Строит главный крышный контейнер IGBT-инвертора (600V DC -> 3~ AC) в средней секции B
    прямо под откидным сервисным люком IGBT_RoofHatch_Pivot!
    """
    zb = S.Z_ROOF_DECK  # 3.040 м

    # 1. Монтажный алюминиевый короб-ванна контейнера (жёстко прикручен к палубе крыши секции B!)
    make_box("IGBT_Container_BaseTray", (1.68, 3.32, 0.055),
             location=(0.0, 0.0, zb + 0.022), bevel=0.006,
             mat_name="igbt_box_grey", col=col, parent=root)
    # Невысокие боковые стенки короба (люк ложится сверху на них!)
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_box(f"IGBT_Container_Wall_{slbl}", (0.048, 3.32, 0.215),
                 location=(sx * 0.815, 0.0, zb + 0.145), bevel=0.005,
                 mat_name="igbt_box_grey", col=col, parent=root)
    for ey_lbl, ey in [("Front", 1.635), ("Rear", -1.635)]:
        make_box(f"IGBT_Container_Wall_{ey_lbl}", (1.68, 0.052, 0.215),
                 location=(0.0, ey, zb + 0.145), bevel=0.005,
                 mat_name="igbt_box_grey", col=col, parent=root)

    # 2. Массивный оребрённый алюминиевый радиатор охлаждения IGBT (левая половина контейнера)
    make_box("IGBT_Heatsink_Plate", (0.72, 1.48, 0.042),
             location=(-0.34, 0.55, zb + 0.068), bevel=0.004,
             mat_name="heatsink_alu", col=col, parent=root)
    for fi in range(19):
        fx = -0.68 + fi * 0.0375
        make_box(f"IGBT_Heatsink_Fin_{fi+1}", (0.008, 1.44, 0.115),
                 location=(fx, 0.55, zb + 0.135), mat_name="heatsink_alu", col=col, parent=root)

    # 3. 6 силовых IGBT-модулей (2 инверторных моста по 3 фазы U, V, W для тележек A и C!)
    for mi in range(6):
        my = 0.02 + mi * 0.22
        make_box(f"IGBT_Module_{mi+1}_Base", (0.36, 0.165, 0.052),
                 location=(0.34, my, zb + 0.088), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=root)
        # Керамические клеммные изоляторы и медные болтовые контакты
        for ti, tx in enumerate([0.23, 0.34, 0.45]):
            make_cylinder(f"IGBT_Module_{mi+1}_Term_{ti+1}", radius=0.016, depth=0.042, segments=12, axis="Z",
                          location=(tx, my, zb + 0.125), mat_name="brass_gold", col=col, parent=root)
        # Плата оптического драйвера затвора сверху модуля
        make_box(f"IGBT_Module_{mi+1}_GatePCB", (0.28, 0.11, 0.016),
                 location=(0.34, my, zb + 0.148), bevel=0.002,
                 mat_name="btn_green", col=col, parent=root)

    # 4. 3 силовые медные шины 3~ AC (фазы U, V, W) поверх IGBT-модулей + жёлтые изоляторы
    for bi, bx in enumerate([0.23, 0.34, 0.45]):
        make_box(f"IGBT_CopperBusbar_Phase_{bi+1}", (0.022, 1.38, 0.014),
                 location=(bx, 0.57, zb + 0.172), bevel=0.002,
                 mat_name="copper_winding", col=col, parent=root)
    # Выходные оранжевые высоковольтные кабели от шин к передней и задней тележкам
    for ci, cx in enumerate([0.23, 0.34, 0.45]):
        pts = [
            Vector((cx, 1.24, zb + 0.170)),
            Vector((cx + 0.12, 1.46, zb + 0.145)),
            Vector((cx + 0.18, 1.62, zb + 0.095)),
        ]
        make_tube_along_points(f"IGBT_PhaseCable_{ci+1}", pts, radius=0.014, segments=10, samples=10,
                               mat_name="hv_cable_orange", col=col, parent=root)

    # 5. Батарея из 8 мощных синих электролитических конденсаторов DC-Link (в задней части контейнера!)
    for row in range(2):
        for col_i in range(4):
            cx = -0.58 + col_i * 0.22
            cy = -0.45 - row * 0.24
            make_cylinder(f"IGBT_DCLinkCap_{row+1}_{col_i+1}", radius=0.078, depth=0.175, segments=22, axis="Z",
                          location=(cx, cy, zb + 0.128), bevel=0.008,
                          mat_name="capacitor_blue", col=col, parent=root)
            make_cylinder(f"IGBT_DCLinkCapTop_{row+1}_{col_i+1}", radius=0.068, depth=0.012, segments=20, axis="Z",
                          location=(cx, cy, zb + 0.215), mat_name="heatsink_alu", col=col, parent=root)
    # Объединяющие медные шины DC+ / DC- поверх конденсаторов
    for ry in (-0.45, -0.69):
        make_box(f"IGBT_DCBusbar_{abs(ry):.2f}", (0.78, 0.032, 0.012),
                 location=(-0.25, ry, zb + 0.224), mat_name="copper_winding", col=col, parent=root)

    # 6. Входной сетевой дроссель 600V DC (медная катушка на шихтованном сердечнике справа сзади!)
    make_box("IGBT_LineChoke_Core", (0.34, 0.44, 0.155),
             location=(0.40, -0.62, zb + 0.122), bevel=0.010,
             mat_name="silicon_steel_lam", col=col, parent=root)
    make_cylinder("IGBT_LineChoke_Coil", radius=0.145, depth=0.28, segments=24, axis="Y",
                  location=(0.40, -0.62, zb + 0.125), bevel=0.012,
                  mat_name="copper_winding", col=col, parent=root)

    # 7. Блок электронного микропроцессорного контроллера тяги + заводская табличка NGT 6C!
    make_box("IGBT_ControlUnit_Box", (1.36, 0.46, 0.155),
             location=(0.0, -1.25, zb + 0.122), bevel=0.010,
             mat_name="igbt_box_grey", col=col, parent=root)
    # Заводская табличка 'DUEWAG NGT 6C · TRACTION IGBT INVERTER · 600V DC -> 3~ AC' сверху!
    bm_pl = bmesh.new()
    pw, pl = 0.92, 0.34
    zp = zb + 0.203
    v0 = bm_pl.verts.new((-pw * 0.5, -1.25 - pl * 0.5, zp))
    v1 = bm_pl.verts.new(( pw * 0.5, -1.25 - pl * 0.5, zp))
    v2 = bm_pl.verts.new(( pw * 0.5, -1.25 + pl * 0.5, zp))
    v3 = bm_pl.verts.new((-pw * 0.5, -1.25 + pl * 0.5, zp))
    b0 = bm_pl.verts.new((-pw * 0.5, -1.25 - pl * 0.5, zp - 0.008))
    b1 = bm_pl.verts.new(( pw * 0.5, -1.25 - pl * 0.5, zp - 0.008))
    b2 = bm_pl.verts.new(( pw * 0.5, -1.25 + pl * 0.5, zp - 0.008))
    b3 = bm_pl.verts.new((-pw * 0.5, -1.25 + pl * 0.5, zp - 0.008))
    bm_pl.faces.new((v0, v1, v2, v3))
    for a, b, c, d in [(v0, v1, b1, b0), (v1, v2, b2, b1), (v2, v3, b3, b2), (v3, v0, b0, b3)]:
        bm_pl.faces.new((a, b, c, d))
    pl_obj = create_mesh_object("IGBT_Nameplate", bm_pl, mat_name="igbt_label_plate",
                                col=col, parent=root, smooth=False)
    assign_planar_uv(pl_obj.data, axis="Z", flip_x=False, flip_y=False)


def _build_brake_resistors_and_ac_units(root, col):
    """Строит крышной блок тормозных резисторов (перед секции B), крышные кондиционеры салона/кабины
    (зад секции B и секции A/C) и главный быстродействующий выключатель 600V DC за полупантографом!
    """
    zb = S.Z_ROOF_DECK  # 3.040 м

    # 1. БЛОК ТОРМОЗНЫХ РЕЗИСТОРОВ (на крыше секции B спереди, Y = +1.76 .. +3.24!)
    yc_res = 2.50
    make_box("BrakeRes_BaseFrame", (1.58, 1.44, 0.065),
             location=(0.0, yc_res, zb + 0.030), bevel=0.006,
             mat_name="igbt_box_grey", col=col, parent=root)
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_box(f"BrakeRes_SideWall_{slbl}", (0.055, 1.44, 0.215),
                 location=(sx * 0.76, yc_res, zb + 0.145), bevel=0.005,
                 mat_name="igbt_box_grey", col=col, parent=root)
    # 6 рядов стальных зигзагообразных резисторных лент на фарфоровых изоляторах!
    for ri in range(6):
        rx = -0.55 + ri * 0.22
        make_box(f"BrakeRes_ElementGrid_{ri+1}", (0.145, 1.24, 0.135),
                 location=(rx, yc_res, zb + 0.135), bevel=0.004,
                 mat_name="resistor_grid_steel", col=col, parent=root)
        # Поперечные прорези-ламели (имитация волнистой резисторной ленты!)
        for li in range(11):
            ly = yc_res - 0.55 + li * 0.11
            make_box(f"BrakeRes_Ribbon_{ri+1}_{li+1}", (0.158, 0.022, 0.148),
                     location=(rx, ly, zb + 0.142), mat_name="machined_steel", col=col, parent=root)
        # Фарфоровые изоляторы по торцам каждого элемента
        for ey in (yc_res - 0.64, yc_res + 0.64):
            make_cylinder(f"BrakeRes_Iso_{ri+1}_{ey:.1f}", radius=0.026, depth=0.075, segments=12, axis="Y",
                          location=(rx, ey, zb + 0.135), mat_name="ceramic_insulator", col=col, parent=root)
    # Защитные продольные дуги-решётки сверху блока тормозных резисторов + поперечные связи в боковые стенки!
    for gx in (-0.55, -0.22, 0.22, 0.55):
        make_box(f"BrakeRes_TopBar_{gx:+.2f}", (0.018, 1.44, 0.016),
                 location=(gx, yc_res, zb + 0.245), mat_name="machined_steel", col=col, parent=root)
    for ey_lbl, ey in [("Front", yc_res + 0.68), ("Mid", yc_res), ("Rear", yc_res - 0.68)]:
        make_box(f"BrakeRes_TopCross_{ey_lbl}", (1.56, 0.032, 0.024),
                 location=(0.0, ey, zb + 0.242), mat_name="machined_steel", col=col, parent=root)

    # 2. КРЫШНЫЙ КОНДИЦИОНЕР САЛОНА (на крыше секции B сзади, Y = -3.22 .. -1.76!)
    def build_ac_pod(tag, yc, length=1.42):
        make_box(f"RoofAC_{tag}_Case", (1.62, length, 0.235),
                 location=(0.0, yc, zb + 0.115), bevel=0.020,
                 mat_name="paint_polar_white", col=col, parent=root)
        # Тёмная центральная решётка конденсатора + 2 осевых вентилятора с лопастями!
        make_box(f"RoofAC_{tag}_GrilleRecess", (1.18, length - 0.26, 0.035),
                 location=(0.0, yc, zb + 0.225), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=root)
        for fi, fx in enumerate([-0.34, 0.34]):
            make_hollow_cylinder(f"RoofAC_{tag}_FanShroud_{fi+1}", r_outer=0.26, r_inner=0.23,
                                 depth=0.055, segments=24, axis="Z",
                                 location=(fx, yc, zb + 0.232), mat_name="chassis_black", col=col, parent=root)
            make_cylinder(f"RoofAC_{tag}_FanHub_{fi+1}", radius=0.068, depth=0.048, segments=16, axis="Z",
                          location=(fx, yc, zb + 0.232), mat_name="machined_steel", col=col, parent=root)
            for bi in range(6):
                a = 2.0 * math.pi * bi / 6.0
                make_box(f"RoofAC_{tag}_Blade_{fi+1}_{bi+1}", (0.19, 0.052, 0.010),
                         location=(fx + 0.12 * math.cos(a), yc + 0.12 * math.sin(a), zb + 0.232),
                         rotation=(0.35, 0.0, a), mat_name="trim_black_matte", col=col, parent=root)

    build_ac_pod("B_Main", -2.50, length=1.42)
    build_ac_pod("A_Cab",   6.30, length=1.35)
    build_ac_pod("C_Main", -6.80, length=1.65)

    # 3. ГЛАВНЫЙ БЫСТРОДЕЙСТВУЮЩИЙ ВЫКЛЮЧАТЕЛЬ 600V DC (БВ) И РАЗРЯДНИК (на крыше секции A между пантографом и AC!)
    make_box("HV_MainBreaker_Case", (0.78, 0.92, 0.215),
             location=(-0.22, 8.15, zb + 0.105), bevel=0.014,
             mat_name="igbt_box_grey", col=col, parent=root)
    # Керамический ограничитель перенапряжений (разрядник 600V DC)
    make_cylinder("HV_SurgeArrester_Body", radius=0.058, depth=0.24, segments=18, axis="Z",
                  location=(0.42, 8.20, zb + 0.118), mat_name="ceramic_insulator", col=col, parent=root)
    for si in range(4):
        make_cylinder(f"HV_SurgeArrester_Shed_{si+1}", radius=0.088, r_top=0.062, depth=0.022,
                      segments=20, axis="Z", location=(0.42, 8.20, zb + 0.055 + si * 0.045),
                      mat_name="ceramic_insulator", col=col, parent=root)
    # Вспомогательный статический преобразователь 600V -> 24V (на крыше секции C)
    make_box("AuxConverter_24V_Case", (1.42, 1.85, 0.225),
             location=(0.0, -10.10, zb + 0.110), bevel=0.015,
             mat_name="igbt_box_grey", col=col, parent=root)
    for ri in range(10):
        make_box(f"AuxConv_Fin_{ri+1}", (1.46, 0.022, 0.18),
                 location=(0.0, -10.90 + ri * 0.18, zb + 0.115),
                 mat_name="heatsink_alu", col=col, parent=root)


def build_roof_power_equipment(root):
    """Главная функция сборки крышного силового оборудования (IGBT-инвертор, резисторы, кондиционеры, БВ)."""
    col = get_or_create_collection("07_Roof_Power_IGBT_Resistors_AC")
    _build_igbt_inverter_bay(root, col)
    _build_brake_resistors_and_ac_units(root, col)
