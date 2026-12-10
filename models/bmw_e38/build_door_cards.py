# -*- coding: utf-8 -*-
"""
Профессиональный скульптинг всех 4 дверных карт флагманского BMW 7 Series E38 (1998 Facelift):
- Двухцветная представительская отделка: антрацитовый мягкий верхний батон + непрерывная полоса
  полированного корня ореха Vavona/Nussbaum + тёплая бежевая кожа Montana Sandbeige;
- Плавно интегрированный кожаный подлокотник с фирменной изогнутой ручкой-поручнем E38 (как на фото 01_007-BMW!),
  блок 4 ЭСП и управления зеркалами на водительской двери;
- Хромированная утопленная ручка открывания двери, рельефные решётки акустики BMW Hi-Fi (НЧ + СЧ + ВЧ),
  солдатик замка и красный катафот/плафон на торце двери!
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
    make_tube_along_points, assign_planar_uv, add_subsurf, set_smooth,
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
        y_r = -1.035

    objs = []

    def card_pt(y, z, x_in_offset=0.078):
        x_surf = BS.eval_body_side_x(y, z, include_wheel_flare=False) - x_in_offset
        return Vector((s * x_surf, y, z)) - pv

    # 1. ЕДИНАЯ РЕЛЬЕФНАЯ СКУЛЬПТУРНАЯ КАРТА ДВЕРИ E38 (5 материалов в одном Subsurf-меше!)
    # 0 = beige_plastic, 1 = interior_dash_top, 2 = wood_vavona, 3 = beige_velour, 4 = beige_leather
    z_prof = [
        (0.285, 0.070),  # 0: плотный стык с металлом двери (0 mm BVH!)
        (0.310, 0.120),  # 1: низ кармана
        (0.388, 0.124),  # 2: наружная стенка кармана
        (0.438, 0.114),  # 3: верх кармана
        (0.458, 0.088),  # 4: переход под подлокотник
        (0.515, 0.096),  # 5: основание подлокотника
        (0.544, 0.152),  # 6: выступ мягкого кожаного подлокотника E38!
        (0.582, 0.146),  # 7: верхняя полка подлокотника
        (0.600, 0.104),  # 8: основание центральной кожаной вставки
        (0.668, 0.108),  # 9: центр мягкой вставки
        (0.735, 0.100),  # 10: верх центральной вставки
        (0.745, 0.112),  # 11: нижняя грань полированного ореха Vavona
        (0.790, 0.112),  # 12: верхняя грань полированного ореха Vavona
        (0.805, 0.098),  # 13: переход на антрацитовый верхний батон
        (0.855, 0.096),  # 14: скругление верхнего батона
        (0.886, 0.070),  # 15: кромка уплотнителя окна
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
                poc_env = math.sin(max(0.0, min(1.0, (ty - 0.25) / 0.67)) * math.pi) ** 0.55
                xo = 0.088 + (xo_base - 0.088) * poc_env
            elif iz in (6, 7):
                arm_env = math.sin(max(0.0, min(1.0, (ty - 0.10) / 0.80)) * math.pi) ** 0.45
                xo = 0.096 + (xo_base - 0.096) * arm_env
            elif iy in (0, ny - 1):
                xo = 0.070

            verts[iz][iy] = bm.verts.new(card_pt(y, z, xo))

    for iz in range(nz - 1):
        for iy in range(ny - 1):
            f = bm.faces.new((verts[iz][iy], verts[iz][iy + 1], verts[iz + 1][iy + 1], verts[iz + 1][iy]))
            if iz >= 13:
                f.material_index = 1   # антрацитовый верхний батон
            elif iz == 11:
                f.material_index = 2   # глянцевый орех Vavona / Nussbaum!
            elif iz in (8, 9) and 1 <= iy <= ny - 3:
                f.material_index = 3   # центральная мягкая вставка
            elif iz in (5, 6, 7) and 2 <= iy <= ny - 3:
                f.material_index = 4   # кожаный подлокотник Montana Sandbeige!
            else:
                f.material_index = 0   # нижний корпус и карман

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{d_name}_Sculpted_Panel")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)

    panel_o = bpy.data.objects.new(f"{d_name}_Sculpted_Panel", mesh)
    for m_nm in ["beige_plastic", "interior_dash_top", "wood_vavona", "beige_velour", "beige_leather"]:
        panel_o.data.materials.append(get_material(m_nm))
    assign_planar_uv(mesh, axis="X")
    col.objects.link(panel_o)
    panel_o.parent = door_pivot_emp
    add_subsurf(panel_o, levels=1, render_levels=2)
    objs.append(panel_o)

    # 2. Фирменная изогнутая ручка-поручень BMW E38 + блок 4 ЭСП (водитель) / кнопка ЭСП (пассажиры)!
    y_arm_mid = 0.5 * (y_f + y_r) - (0.04 if is_front else 0.02)
    grip_pts = [
        card_pt(y_arm_mid + 0.15, 0.565, 0.132),
        card_pt(y_arm_mid + 0.06, 0.618, 0.156),
        card_pt(y_arm_mid - 0.06, 0.618, 0.156),
        card_pt(y_arm_mid - 0.14, 0.565, 0.132),
    ]
    objs.append(make_tube_along_points(f"{d_name}_BMW_PullHandle", grip_pts, radius=0.015,
                                       segments=12, samples=14, mat_name="beige_leather",
                                       col=col, parent=door_pivot_emp))

    if is_front and side < 0:
        p_sw = card_pt(y_arm_mid + 0.185, 0.582, 0.142)
        sw_bz = make_box(f"{d_name}_MasterSwitch_Bezel", size=(0.046, 0.175, 0.018),
                         location=p_sw, bevel=0.005,
                         mat_name="wood_vavona", col=col, parent=door_pivot_emp)
        assign_planar_uv(sw_bz.data, axis="Z")
        objs.append(sw_bz)
        for k in range(4):
            row_i, col_i = divmod(k, 2)
            objs.append(make_box(f"{d_name}_WindowSwitch_{k+1}", size=(0.014, 0.024, 0.012),
                                 location=p_sw + Vector(((col_i - 0.5) * 0.019, -0.036 + row_i * 0.038, 0.010)),
                                 bevel=0.002, mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
        objs.append(make_cylinder(f"{d_name}_Mirror_Switch", radius=0.011, depth=0.020, segments=16,
                                  axis="Z", location=p_sw + Vector((0.0, 0.060, 0.011)), bevel=0.003,
                                  mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
        # Кнопки памяти сидений (M 1 2 3 — фирменная фишка E38!)
        p_mem = card_pt(y_f - 0.34, 0.435, 0.106)
        objs.append(make_box(f"{d_name}_SeatMemory_Pod", size=(0.016, 0.072, 0.022),
                             location=p_mem, bevel=0.004,
                             mat_name="interior_dash_top", col=col, parent=door_pivot_emp))
    else:
        p_sw = card_pt(y_arm_mid + 0.145, 0.582, 0.140)
        sw_bz = make_box(f"{d_name}_WindowSwitch_Bezel", size=(0.038, 0.076, 0.016),
                         location=p_sw, bevel=0.004,
                         mat_name="wood_vavona", col=col, parent=door_pivot_emp)
        assign_planar_uv(sw_bz.data, axis="Z")
        objs.append(sw_bz)
        objs.append(make_box(f"{d_name}_WindowSwitch_Btn", size=(0.015, 0.026, 0.011),
                             location=p_sw + Vector((0.0, 0.0, 0.009)), bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=door_pivot_emp))

    # 3. Хромированная внутренняя ручка открывания двери + солдатик замка + акустика BMW DSP Hi-Fi!
    p_ih = card_pt(y_f - 0.155, 0.708, 0.104)
    objs.append(make_box(f"{d_name}_InnerHandle_Cup", size=(0.022, 0.144, 0.056),
                         location=p_ih, bevel=0.009,
                         mat_name="interior_dash_top", col=col, parent=door_pivot_emp))
    objs.append(make_box(f"{d_name}_InnerHandle_ChromeLever", size=(0.014, 0.102, 0.022),
                         location=p_ih + Vector((-s * 0.014, -0.008, 0.0)), bevel=0.005,
                         mat_name="chrome", col=col, parent=door_pivot_emp))

    p_pin = card_pt((y_r + 0.055) if is_front else -0.96, 0.892, 0.074)
    objs.append(make_cylinder(f"{d_name}_LockPin", radius=0.005, depth=0.026, segments=12,
                              axis="Z", location=p_pin, mat_name="trim_black_matte",
                              col=col, parent=door_pivot_emp))

    # Акустика BMW DSP: НЧ-динамик + СЧ-динамик + твитер (как на фото 02_1997_BMW_L7_rear_interior!)
    p_spk = card_pt(y_f - 0.150, 0.378, 0.094)
    objs.append(make_hollow_cylinder(f"{d_name}_Speaker_OuterRing", r_outer=0.084, r_inner=0.070,
                                     depth=0.016, segments=32, axis="X", location=p_spk,
                                     mat_name="beige_plastic", col=col, parent=door_pivot_emp))
    objs.append(make_cylinder(f"{d_name}_Speaker_MeshCore", radius=0.0695, depth=0.010, segments=32,
                              axis="X", location=p_spk + Vector((-s * 0.002, 0.0, 0.0)),
                              mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
    p_tw = card_pt(y_f - 0.085, 0.835, 0.096)
    objs.append(make_cylinder(f"{d_name}_Tweeter_Grille", radius=0.024, depth=0.008, segments=20,
                              axis="X", location=p_tw, mat_name="interior_dash_top",
                              col=col, parent=door_pivot_emp))

    # Красный катафот безопасности на торце открытой двери (1-в-1 с фото 01_007-BMW!)
    p_wl = card_pt((y_r + 0.095) if is_front else -0.90, 0.312, 0.100)
    objs.append(make_box(f"{d_name}_ExitWarning_Light", size=(0.012, 0.066, 0.024),
                         location=p_wl, bevel=0.004,
                         mat_name="door_warning_red", col=col, parent=door_pivot_emp))

    return objs


def build_all_door_cards(pivots):
    col = get_or_create_collection("09_Interior_E38_Executive")
    _build_single_door_card(-1, True,  pivots["Door_FL"], col)
    _build_single_door_card( 1, True,  pivots["Door_FR"], col)
    _build_single_door_card(-1, False, pivots["Door_RL"], col)
    _build_single_door_card( 1, False, pivots["Door_RR"], col)
