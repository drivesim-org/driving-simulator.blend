# -*- coding: utf-8 -*-
"""
Скульптинг всех 4 дверных карт бизнес-седана Mercedes-Benz E-Class W210 (1999 Mopf):
- Единый 5-материальный Subsurf-корпус карты: светлая кожа Quarz Beige + перфорированная вставка
  + антрацитовый верхний батон + ШИРОКАЯ ГЛЯНЦЕВАЯ ВСТАВКА ДЕРЕВА WURZELNUSS + мягкий подлокотник;
- Фирменный пульт электрорегулировки сиденья Mercedes-Benz в виде МИНИ-КРЕСЛА с кнопками памяти (на передних дверях!);
- Утопленная хромированная ручка открывания двери, солдатик замка, решётка НЧ-динамика Ø165 мм,
  твитер и красный плафон подсветки выхода!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from materials import get_material
from geom_utils import (
    get_or_create_collection, make_box, make_cylinder, make_hollow_cylinder,
    assign_planar_uv, add_subsurf, set_smooth,
)


def _build_single_door_card_w210(side, is_front, door_pivot_emp, col):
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
        y_r = -1.030

    objs = []

    def card_pt(y, z, x_in_offset=0.076):
        x_surf = BS.eval_body_side_x(y, z, include_wheel_flare=False) - x_in_offset
        return Vector((s * x_surf, y, z)) - pv

    # 1. ЕДИНАЯ РЕЛЬЕФНАЯ КАРТА ДВЕРИ MERCEDES W210 (5 материалов в 1 бесшовном Subsurf-меше!)
    # Слот 0 = quarz_plastic (нижняя основа и карман)
    # Слот 1 = interior_dash_top (антрацитовый верхний батон)
    # Слот 2 = wood_wurzelnuss (ШИРОКАЯ глянцевая вставка дерева Wurzelnuss!)
    # Слот 3 = quarz_leather_perf (мягкая кожаная центральная вставка)
    # Слот 4 = quarz_leather (скульптурный интегрированный подлокотник)
    z_prof = [
        (0.282, 0.070),  # 0: контакт с Door_Inner_MetalFrame (-0.068 -> 0 mm BVH!)
        (0.308, 0.118),  # 1: дно нижнего кармана
        (0.382, 0.122),  # 2: наружная стенка кармана
        (0.432, 0.114),  # 3: верх кармана
        (0.455, 0.088),  # 4: выемка под подлокотник
        (0.514, 0.096),  # 5: основание подлокотника
        (0.544, 0.148),  # 6: мягкий кожаный подлокотник W210
        (0.580, 0.144),  # 7: верхняя полка подлокотника
        (0.598, 0.104),  # 8: основание центральной мягкой вставки
        (0.662, 0.110),  # 9: центр кожаной вставки
        (0.718, 0.102),  # 10: верх кожаной вставки
        (0.730, 0.112),  # 11: низ ШИРОКОЙ планки дерева Wurzelnuss!
        (0.792, 0.112),  # 12: верх ШИРОКОЙ планки дерева Wurzelnuss (62 мм!)
        (0.805, 0.098),  # 13: переход на антрацитовый верх
        (0.855, 0.096),  # 14: скругление батона
        (0.884, 0.070),  # 15: контакт с верхней кромкой двери
    ]
    ny = 18
    nz = len(z_prof)
    bm = bmesh.new()
    verts = [[None] * ny for _ in range(nz)]

    for iz, (z, xo_base) in enumerate(z_prof):
        for iy in range(ny):
            ty = iy / (ny - 1)
            if not is_front:
                dz_a = z - S.TIRE_RADIUS
                if abs(dz_a) < (S.ARCH_RADIUS_R + 0.048):
                    y_cut = S.Y_REAR_AXLE + math.sqrt(max(0.0, (S.ARCH_RADIUS_R + 0.048) ** 2 - dz_a * dz_a))
                    yr_eff = max(-1.14, y_cut)
                else:
                    yr_eff = -1.14
            else:
                yr_eff = y_r
            y = y_f * (1.0 - ty) + yr_eff * ty

            xo = xo_base
            if iz in (1, 2, 3):
                poc_env = math.sin(max(0.0, min(1.0, (ty - 0.26) / 0.66)) * math.pi) ** 0.55
                xo = 0.088 + (xo_base - 0.088) * poc_env
            elif iz in (6, 7):
                arm_env = math.sin(max(0.0, min(1.0, (ty - 0.12) / 0.78)) * math.pi) ** 0.45
                xo = 0.095 + (xo_base - 0.095) * arm_env
            elif iy in (0, ny - 1):
                xo = 0.070
            verts[iz][iy] = bm.verts.new(card_pt(y, z, xo))

    for iz in range(nz - 1):
        for iy in range(ny - 1):
            f = bm.faces.new((verts[iz][iy], verts[iz][iy + 1], verts[iz + 1][iy + 1], verts[iz + 1][iy]))
            if iz >= 13:
                f.material_index = 1   # антрацитовый верх
            elif iz == 11:
                f.material_index = 2   # широкая планка Wurzelnuss!
            elif iz in (8, 9) and 1 <= iy <= ny - 3:
                f.material_index = 3   # центральная кожаная вставка
            elif iz in (5, 6, 7) and 2 <= iy <= ny - 3:
                f.material_index = 4   # кожаный подлокотник
            else:
                f.material_index = 0   # светлая нижняя часть

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{d_name}_Sculpted_Panel")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)

    panel_o = bpy.data.objects.new(f"{d_name}_Sculpted_Panel", mesh)
    for m_nm in ["quarz_plastic", "interior_dash_top", "wood_wurzelnuss", "quarz_leather_perf", "quarz_leather"]:
        panel_o.data.materials.append(get_material(m_nm))
    assign_planar_uv(mesh, axis="X")
    col.objects.link(panel_o)
    panel_o.parent = door_pivot_emp
    add_subsurf(panel_o, levels=1, render_levels=2)
    objs.append(panel_o)

    # 2. ФИРМЕННЫЙ ПУЛЬТ ЭЛЕКТРОРЕГУЛИРОВКИ СИДЕНЬЯ MERCEDES В ВИДЕ МИНИ-КРЕСЛА НА ПЕРЕДНИХ ДВЕРЯХ!
    if is_front:
        p_ms = card_pt(y_f - 0.360, 0.760, 0.114)
        # Чёрная рамка-основа пульта, врезанная прямо в широкую деревянную планку Wurzelnuss!
        objs.append(make_box(f"{d_name}_MB_SeatControl_Frame", size=(0.014, 0.118, 0.044),
                             location=p_ms, bevel=0.004,
                             mat_name="interior_dash_top", col=col, parent=door_pivot_emp))
        # Мини-подушка сиденья (горизонтальный бегунок)
        objs.append(make_box(f"{d_name}_MB_SeatCtrl_Cushion", size=(0.012, 0.036, 0.010),
                             location=p_ms + Vector((-s * 0.007, 0.022, -0.006)), bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
        # Мини-спинка сиденья (наклонённый бегунок)
        objs.append(make_box(f"{d_name}_MB_SeatCtrl_Backrest", size=(0.012, 0.010, 0.026),
                             location=p_ms + Vector((-s * 0.007, -0.002, 0.004)),
                             rotation=(0.24, 0.0, 0.0), bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
        # Мини-подголовник
        objs.append(make_box(f"{d_name}_MB_SeatCtrl_Headrest", size=(0.011, 0.012, 0.011),
                             location=p_ms + Vector((-s * 0.007, -0.006, 0.018)), bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
        # 3 кнопки памяти сидений (1, 2, 3) + зелёная кнопка M!
        for kb in range(3):
            objs.append(make_box(f"{d_name}_MB_SeatCtrl_Mem_{kb+1}", size=(0.010, 0.011, 0.012),
                                 location=p_ms + Vector((-s * 0.007, -0.024 - kb * 0.014, -0.004)),
                                 bevel=0.0015, mat_name="chrome", col=col, parent=door_pivot_emp))

    # 3. Утопленная хромированная ручка открывания двери + солдатик замка
    p_ih = card_pt(y_f - 0.165, 0.700, 0.106)
    objs.append(make_box(f"{d_name}_InnerHandle_Cup", size=(0.022, 0.145, 0.056),
                         location=p_ih, bevel=0.009,
                         mat_name="interior_dash_top", col=col, parent=door_pivot_emp))
    objs.append(make_box(f"{d_name}_InnerHandle_ChromeLever", size=(0.014, 0.102, 0.022),
                         location=p_ih + Vector((-s * 0.014, -0.008, 0.0)), bevel=0.005,
                         mat_name="chrome", col=col, parent=door_pivot_emp))

    p_pin = card_pt((y_r + 0.055) if is_front else -0.995, 0.888, 0.074)
    objs.append(make_cylinder(f"{d_name}_LockPin", radius=0.005, depth=0.024, segments=12,
                              axis="Z", location=p_pin, mat_name="trim_black_matte",
                              col=col, parent=door_pivot_emp))

    # 4. Решётка НЧ-динамика BOSE Ø165 мм, твитер и красный плафон выхода!
    p_spk = card_pt(y_f - 0.145, 0.376, 0.094)
    objs.append(make_hollow_cylinder(f"{d_name}_Speaker_OuterRing", r_outer=0.082, r_inner=0.0685,
                                     depth=0.016, segments=32, axis="X", location=p_spk,
                                     mat_name="quarz_plastic", col=col, parent=door_pivot_emp))
    objs.append(make_cylinder(f"{d_name}_Speaker_MeshCore", radius=0.0680, depth=0.010, segments=32,
                              axis="X", location=p_spk + Vector((-s * 0.002, 0.0, 0.0)),
                              mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
    objs.append(make_hollow_cylinder(f"{d_name}_Speaker_InnerRing", r_outer=0.044, r_inner=0.039,
                                     depth=0.006, segments=28, axis="X",
                                     location=p_spk + Vector((-s * 0.0065, 0.0, 0.0)),
                                     mat_name="interior_dash_top", col=col, parent=door_pivot_emp))
    p_tw = card_pt(y_f - 0.080, 0.832, 0.096)
    objs.append(make_cylinder(f"{d_name}_Tweeter_Grille", radius=0.024, depth=0.008, segments=20,
                              axis="X", location=p_tw, mat_name="interior_dash_top",
                              col=col, parent=door_pivot_emp))
    p_wl = card_pt((y_r + 0.095) if is_front else -0.92, 0.310, 0.100)
    objs.append(make_box(f"{d_name}_ExitWarning_Light", size=(0.012, 0.066, 0.024),
                         location=p_wl, bevel=0.004,
                         mat_name="door_warning_red", col=col, parent=door_pivot_emp))

    return objs


def build_all_door_cards(pivots):
    col = get_or_create_collection("09_Interior_W210_Salon")
    _build_single_door_card_w210(-1, True,  pivots["Door_FL"], col)
    _build_single_door_card_w210( 1, True,  pivots["Door_FR"], col)
    _build_single_door_card_w210(-1, False, pivots["Door_RL"], col)
    _build_single_door_card_w210( 1, False, pivots["Door_RR"], col)
