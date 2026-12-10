# -*- coding: utf-8 -*-
"""
Профессиональный скульптинг всех 4 дверных карт («карт дверей») VW Passat B5 GP (3BG) Highline
в светлой отделке Sonnenbeige / Pure Beige + антрацитовый верх + глянцевый орех Vavona + Alcantara:
- Единый рельефно-отскульпченный корпус карты с плавно интегрированным подлокотником,
  утопленной вставкой Alcantara, заподлицо вписанной полосой ореха Vavona и формованным нижним карманом;
- Интегрированная наклонная ручка-поручень с блоком 4 стеклоподъёмников и джойстиком зеркал
  (аккуратная посадка без висящих брусков!);
- Утопленная хромированная ручка открывания двери, чистая непересекающаяся решётка динамика Ø165 мм,
  твитер, солдатик замка и красный плафон подсветки выхода!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from materials import get_material
from geom_utils import (
    get_or_create_collection, create_mesh_object, build_grid_bmesh,
    make_box, make_cylinder, make_hollow_cylinder, assign_planar_uv,
    add_subsurf, set_smooth,
)


def _build_single_door_card(side, is_front, door_pivot_emp, col):
    side_tag = "L" if side < 0 else "R"
    pos_tag = "F" if is_front else "R"
    d_name = f"DoorCard_{pos_tag}{side_tag}"
    pv = Vector(door_pivot_emp.location)
    s = float(side)

    if is_front:
        y_f = S.Y_DOOR_F_FRONT - 0.036
        y_r = S.Y_B_PILLAR + 0.036
    else:
        y_f = S.Y_B_PILLAR - 0.036
        y_r = -0.955

    objs = []

    def card_pt(y, z, x_in_offset=0.078):
        x_surf = BS.eval_body_side_x(y, z, include_wheel_flare=False) - x_in_offset
        return Vector((s * x_surf, y, z)) - pv

    # 1. ЕДИНАЯ РЕЛЬЕФНАЯ СКУЛЬПТУРНАЯ ПАНЕЛЬ КАРТЫ ДВЕРИ (4 материала в одном бесшовном Subsurf-меше!):
    # Слот 0 = beige_plastic (основной корпус и нижний карман)
    # Слот 1 = interior_dash_top (тёмный антрацитовый верхний батон)
    # Слот 2 = wood_vavona (горизонтальная планка ореха Vavona)
    # Слот 3 = beige_alcantara (центральная мягкая замшевая вставка)
    # Слот 4 = beige_leather (скульптурный интегрированный кожаный подлокотник!)
    # Вертикальные станции (z, base_x_in_offset) — формируют плавный 3D-рельеф!
    z_prof = [
        (0.285, 0.072),  # 0: нижняя кромка прилегания к металлу двери
        (0.310, 0.118),  # 1: нижняя стенка формованного кармана
        (0.385, 0.122),  # 2: наружная стенка кармана
        (0.435, 0.114),  # 3: верхняя кромка кармана
        (0.455, 0.088),  # 4: плавный переход под подлокотник
        (0.515, 0.095),  # 5: основание подлокотника
        (0.542, 0.146),  # 6: выступ мягкого кожаного подлокотника!
        (0.578, 0.142),  # 7: верхняя мягкая полка подлокотника
        (0.596, 0.104),  # 8: основание центральной вставки Alcantara
        (0.665, 0.108),  # 9: выпуклый центр Alcantara
        (0.735, 0.100),  # 10: верхняя граница Alcantara
        (0.745, 0.108),  # 11: нижняя грань планки ореха Vavona
        (0.785, 0.108),  # 12: верхняя грань планки ореха Vavona
        (0.800, 0.098),  # 13: переход на тёмный верхний батон
        (0.855, 0.096),  # 14: скругление верхнего батона
        (0.888, 0.072),  # 15: кромка уплотнителя стекла
    ]
    ny = 18
    nz = len(z_prof)
    bm = bmesh.new()
    verts = [[None] * ny for _ in range(nz)]

    for iz, (z, xo_base) in enumerate(z_prof):
        for iy in range(ny):
            ty = iy / (ny - 1)
            # Подрезка задней карты по дуге колёсной арки
            if not is_front:
                dz_a = z - S.TIRE_RADIUS
                if abs(dz_a) < (S.ARCH_RADIUS_R + 0.048):
                    y_cut = S.Y_REAR_AXLE + math.sqrt(max(0.0, (S.ARCH_RADIUS_R + 0.048) ** 2 - dz_a * dz_a))
                    yr_eff = max(-1.07, y_cut)
                else:
                    yr_eff = -1.07
            else:
                yr_eff = y_r
            y = y_f * (1.0 - ty) + yr_eff * ty

            xo = xo_base
            # Плавное затухание выступа подлокотника и кармана у переднего и заднего края карты
            # (передний край оставляем ровным под круглый динамик Ø165 мм!)
            if iz in (1, 2, 3):
                # Карман начинается позади зоны динамика (ty > 0.28)
                poc_env = math.sin(max(0.0, min(1.0, (ty - 0.26) / 0.66)) * math.pi) ** 0.55
                xo = 0.088 + (xo_base - 0.088) * poc_env
            elif iz in (6, 7):
                # Подлокотник плавно начинается от ty=0.14 до ty=0.88
                arm_env = math.sin(max(0.0, min(1.0, (ty - 0.12) / 0.78)) * math.pi) ** 0.45
                xo = 0.095 + (xo_base - 0.095) * arm_env
            elif iy in (0, ny - 1):
                xo = 0.074  # аккуратная окантовка прилегания к металлу двери

            verts[iz][iy] = bm.verts.new(card_pt(y, z, xo))

    for iz in range(nz - 1):
        for iy in range(ny - 1):
            f = bm.faces.new((verts[iz][iy], verts[iz][iy + 1], verts[iz + 1][iy + 1], verts[iz + 1][iy]))
            # Назначение материалов по полосам скульптуры
            if iz >= 13:
                f.material_index = 1   # антрацитовый верхний батон
            elif iz == 11:
                f.material_index = 2   # глянцевый орех Vavona!
            elif iz in (8, 9) and 1 <= iy <= ny - 3:
                f.material_index = 3   # центральная вставка Alcantara!
            elif iz in (5, 6, 7) and 2 <= iy <= ny - 3:
                f.material_index = 4   # кожаный подлокотник Sonnenbeige!
            else:
                f.material_index = 0   # светло-бежевая нижняя основа и карман

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{d_name}_Sculpted_Panel")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)

    panel_o = bpy.data.objects.new(f"{d_name}_Sculpted_Panel", mesh)
    for m_nm in ["beige_plastic", "interior_dash_top", "wood_vavona", "beige_alcantara", "beige_leather"]:
        panel_o.data.materials.append(get_material(m_nm))
    assign_planar_uv(mesh, axis="X")
    col.objects.link(panel_o)
    panel_o.parent = door_pivot_emp
    add_subsurf(panel_o, levels=1, render_levels=2)
    objs.append(panel_o)

    # 2. Блок кнопок ЭСП, джойстик зеркал и наклонная ручка-поручень (аккуратно интегрированы в подлокотник!)
    y_arm_mid = 0.5 * (y_f + y_r) - (0.04 if is_front else 0.02)
    if is_front and side < 0:
        p_sw = card_pt(y_arm_mid + 0.165, 0.578, 0.138)
        sw_bz = make_box(f"{d_name}_MasterSwitch_Bezel", size=(0.046, 0.165, 0.018),
                         location=p_sw, bevel=0.005,
                         mat_name="wood_vavona", col=col, parent=door_pivot_emp)
        assign_planar_uv(sw_bz.data, axis="Z")
        objs.append(sw_bz)
        for k in range(4):
            row_i, col_i = divmod(k, 2)
            objs.append(make_box(f"{d_name}_WindowSwitch_{k+1}", size=(0.014, 0.024, 0.012),
                                 location=p_sw + Vector(((col_i - 0.5) * 0.019, -0.032 + row_i * 0.038, 0.010)),
                                 bevel=0.002, mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
        objs.append(make_cylinder(f"{d_name}_Mirror_Joystick", radius=0.011, depth=0.022, segments=16,
                                  axis="Z", location=p_sw + Vector((0.0, 0.056, 0.012)), bevel=0.003,
                                  mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
        # Кнопки дистанционного открытия багажника и лючка бензобака — заподлицо в кармане ПОЗАДИ динамика (НОЛЬ пересечения!)
        p_rel = card_pt(y_f - 0.325, 0.428, 0.104)
        objs.append(make_box(f"{d_name}_TrunkFuel_ReleaseSwitches", size=(0.016, 0.068, 0.022),
                             location=p_rel, bevel=0.004,
                             mat_name="interior_dash_top", col=col, parent=door_pivot_emp))
    else:
        p_sw = card_pt(y_arm_mid + 0.125, 0.578, 0.136)
        sw_bz = make_box(f"{d_name}_WindowSwitch_Bezel", size=(0.038, 0.072, 0.016),
                         location=p_sw, bevel=0.004,
                         mat_name="wood_vavona", col=col, parent=door_pivot_emp)
        assign_planar_uv(sw_bz.data, axis="Z")
        objs.append(sw_bz)
        objs.append(make_box(f"{d_name}_WindowSwitch_Btn", size=(0.015, 0.026, 0.011),
                             location=p_sw + Vector((0.0, 0.0, 0.009)), bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=door_pivot_emp))

    # 3. Хромированная внутренняя ручка открывания двери (выразительная утопленная чашка + полированный рычаг!)
    p_ih = card_pt(y_f - 0.150, 0.710, 0.104)
    objs.append(make_box(f"{d_name}_InnerHandle_Cup", size=(0.022, 0.140, 0.056),
                         location=p_ih, bevel=0.009,
                         mat_name="interior_dash_top", col=col, parent=door_pivot_emp))
    objs.append(make_box(f"{d_name}_InnerHandle_ChromeLever", size=(0.014, 0.098, 0.022),
                         location=p_ih + Vector((-s * 0.014, -0.008, 0.0)), bevel=0.005,
                         mat_name="chrome", col=col, parent=door_pivot_emp))

    # 4. Солдатик замка двери (у заднего края верхнего батона)
    p_pin = card_pt((y_r + 0.055) if is_front else -0.92, 0.892, 0.076)
    objs.append(make_cylinder(f"{d_name}_LockPin", radius=0.005, depth=0.024, segments=12,
                              axis="Z", location=p_pin, mat_name="trim_black_matte",
                              col=col, parent=door_pivot_emp))

    # 5. Чистая рельефная решётка НЧ-динамика Ø165 мм (с ободком и концентрическим кольцом, НОЛЬ пересечений!)
    p_spk = card_pt(y_f - 0.145, 0.378, 0.094)
    objs.append(make_hollow_cylinder(f"{d_name}_Speaker_OuterRing", r_outer=0.082, r_inner=0.0685,
                                     depth=0.016, segments=32, axis="X", location=p_spk,
                                     mat_name="beige_plastic", col=col, parent=door_pivot_emp))
    objs.append(make_cylinder(f"{d_name}_Speaker_MeshCore", radius=0.0680, depth=0.010, segments=32,
                              axis="X", location=p_spk + Vector((-s * 0.002, 0.0, 0.0)),
                              mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
    objs.append(make_hollow_cylinder(f"{d_name}_Speaker_InnerRing", r_outer=0.044, r_inner=0.039,
                                     depth=0.004, segments=28, axis="X", location=p_spk + Vector((-s * 0.0095, 0.0, 0.0)),
                                     mat_name="interior_dash_top", col=col, parent=door_pivot_emp))
    p_tw = card_pt(y_f - 0.080, 0.835, 0.096)
    objs.append(make_cylinder(f"{d_name}_Tweeter_Grille", radius=0.024, depth=0.008, segments=20,
                              axis="X", location=p_tw, mat_name="interior_dash_top",
                              col=col, parent=door_pivot_emp))
    p_wl = card_pt((y_r + 0.095) if is_front else -0.84, 0.312, 0.100)
    objs.append(make_box(f"{d_name}_ExitWarning_Light", size=(0.012, 0.066, 0.024),
                         location=p_wl, bevel=0.004,
                         mat_name="door_warning_red", col=col, parent=door_pivot_emp))

    return objs


def build_all_door_cards(pivots):
    col = get_or_create_collection("09_Interior_Highline_Beige")
    _build_single_door_card(-1, True,  pivots["Door_FL"], col)
    _build_single_door_card( 1, True,  pivots["Door_FR"], col)
    _build_single_door_card(-1, False, pivots["Door_RL"], col)
    _build_single_door_card( 1, False, pivots["Door_RR"], col)
