# -*- coding: utf-8 -*-
"""
Профессиональный скульптинг всех 4 дверных карт флагманского Mercedes-Benz S-Class W140 (1996–1998):
- Двухцветная роскошная отделка: тёмно-антрацитовый мягкий верхний батон + широкая вставка
  полированного тёмного корня ореха Wurzelnuss + тёплая кожа Champignon (с перфорированной вставкой);
- ФИРМЕННЫЕ ДВЕРНЫЕ ПУЛЬТЫ ЭЛЕКТРОРЕГУЛИРОВКИ СИДЕНИЙ MERCEDES (в форме миниатюрного кресла:
  подушка + спинка + подголовник + кнопки памяти 1-2-3 — легендарная фишка W140 на обеих передних дверях!);
- Интегрированный мягкий подлокотник, хромированная утопленная ручка открывания, рельефные решётки
  акустики Bose Sound System, солдатик замка и красный плафон на торце двери!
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
        y_r = -1.075

    objs = []

    def card_pt(y, z, x_in_offset=0.078):
        x_surf = BS.eval_body_side_x(y, z, include_wheel_flare=False) - x_in_offset
        return Vector((s * x_surf, y, z)) - pv

    # 1. ЕДИНАЯ РЕЛЬЕФНАЯ СКУЛЬПТУРНАЯ КАРТА ДВЕРИ W140 (5 материалов в одном Subsurf-меше!)
    # 0 = champignon_plastic, 1 = interior_dash_top, 2 = wood_wurzelnuss, 3 = champignon_perforated, 4 = champignon_leather
    z_prof = [
        (0.288, 0.070),  # 0: плотный стык с металлом двери (0 mm BVH!)
        (0.315, 0.122),  # 1: низ дверного кармана
        (0.398, 0.126),  # 2: наружная стенка кармана
        (0.448, 0.116),  # 3: верх кармана
        (0.470, 0.088),  # 4: переход под подлокотник
        (0.530, 0.098),  # 5: основание подлокотника
        (0.562, 0.156),  # 6: массивный мягкий кожаный подлокотник W140!
        (0.600, 0.150),  # 7: верхняя полка подлокотника
        (0.620, 0.104),  # 8: основание центральной вставки
        (0.688, 0.108),  # 9: центр мягкой кожаной вставки
        (0.752, 0.100),  # 10: верх центральной вставки
        (0.764, 0.114),  # 11: нижняя грань полированного тёмного корня ореха Wurzelnuss!
        (0.818, 0.114),  # 12: верхняя грань полированного тёмного корня ореха Wurzelnuss!
        (0.834, 0.098),  # 13: переход на антрацитовый мягкий верхний батон
        (0.884, 0.096),  # 14: скругление верхнего батона
        (0.916, 0.070),  # 15: кромка уплотнителя окна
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
                    yr_eff = max(-1.18, y_cut)
                else:
                    yr_eff = -1.18
            else:
                yr_eff = y_r
            y = y_f * (1.0 - ty) + yr_eff * ty

            xo = xo_base
            if iz in (1, 2, 3):
                poc_env = math.sin(max(0.0, min(1.0, (ty - 0.24) / 0.68)) * math.pi) ** 0.55
                xo = 0.088 + (xo_base - 0.088) * poc_env
            elif iz in (6, 7):
                arm_env = math.sin(max(0.0, min(1.0, (ty - 0.08) / 0.84)) * math.pi) ** 0.45
                xo = 0.096 + (xo_base - 0.096) * arm_env
            elif iy in (0, ny - 1):
                xo = 0.070

            verts[iz][iy] = bm.verts.new(card_pt(y, z, xo))

    for iz in range(nz - 1):
        for iy in range(ny - 1):
            f = bm.faces.new((verts[iz][iy], verts[iz][iy + 1], verts[iz + 1][iy + 1], verts[iz + 1][iy]))
            if iz >= 13:
                f.material_index = 1   # антрацитовый мягкий верх
            elif iz == 11:
                f.material_index = 2   # полированный тёмный корень ореха Wurzelnuss!
            elif iz in (8, 9) and 1 <= iy <= ny - 3:
                f.material_index = 3   # мягкая перфорированная кожа
            elif iz in (5, 6, 7) and 2 <= iy <= ny - 3:
                f.material_index = 4   # кожаный подлокотник Champignon
            else:
                f.material_index = 0   # нижний корпус и карман

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{d_name}_Sculpted_Panel")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)

    panel_o = bpy.data.objects.new(f"{d_name}_Sculpted_Panel", mesh)
    for m_nm in ["champignon_plastic", "interior_dash_top", "wood_wurzelnuss", "champignon_perforated", "champignon_leather"]:
        panel_o.data.materials.append(get_material(m_nm))
    assign_planar_uv(mesh, axis="X")
    col.objects.link(panel_o)
    panel_o.parent = door_pivot_emp
    add_subsurf(panel_o, levels=1, render_levels=2)
    objs.append(panel_o)

    # 2. Солидная кожаная ручка-поручень W140 + ФИРМЕННЫЙ ПУЛЬТ ЭЛЕКТРОРЕГУЛИРОВКИ КРЕСЕЛ MERCEDES НА ОРЕХОВОЙ ВСТАВКЕ!
    y_arm_mid = 0.5 * (y_f + y_r) - (0.04 if is_front else 0.02)
    grip_pts = [
        card_pt(y_arm_mid + 0.16, 0.585, 0.136),
        card_pt(y_arm_mid + 0.07, 0.642, 0.160),
        card_pt(y_arm_mid - 0.07, 0.642, 0.160),
        card_pt(y_arm_mid - 0.16, 0.585, 0.136),
    ]
    objs.append(make_tube_along_points(f"{d_name}_MB_PullHandle", grip_pts, radius=0.016,
                                       segments=12, samples=14, mat_name="champignon_leather",
                                       col=col, parent=door_pivot_emp))

    if is_front:
        # Культовый пульт Mercedes-Benz в форме кресла (прямо на вставке из корня ореха Wurzelnuss!)
        p_seat = card_pt(y_f - 0.36, 0.790, 0.114)
        objs.append(make_box(f"{d_name}_SeatCtrl_Plate", size=(0.014, 0.148, 0.048),
                             location=p_seat, bevel=0.004,
                             mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
        # Мини-подушка, мини-спинка и мини-подголовник регулятора сиденья!
        objs.append(make_box(f"{d_name}_SeatCtrl_CushionBtn", size=(0.012, 0.042, 0.012),
                             location=p_seat + Vector((-s * 0.008, 0.024, -0.008)), bevel=0.002,
                             mat_name="chrome", col=col, parent=door_pivot_emp))
        objs.append(make_box(f"{d_name}_SeatCtrl_BackBtn", size=(0.012, 0.014, 0.032),
                             location=p_seat + Vector((-s * 0.008, -0.002, 0.002)), rotation=(0.25, 0.0, 0.0), bevel=0.002,
                             mat_name="chrome", col=col, parent=door_pivot_emp))
        objs.append(make_box(f"{d_name}_SeatCtrl_HeadrestBtn", size=(0.012, 0.012, 0.012),
                             location=p_seat + Vector((-s * 0.008, -0.010, 0.018)), bevel=0.002,
                             mat_name="chrome", col=col, parent=door_pivot_emp))
        # Кнопки памяти сидений (M 1 2 3)
        for km in range(4):
            objs.append(make_box(f"{d_name}_SeatMemory_Btn_{km+1}", size=(0.010, 0.012, 0.014),
                                 location=p_seat + Vector((-s * 0.007, -0.032 - km * 0.015, -0.004)), bevel=0.002,
                                 mat_name="badge_red" if km == 0 else "interior_dash_top",
                                 col=col, parent=door_pivot_emp))
    else:
        # Задняя дверь W140: кнопка ЭСП + пепельница в ореховой оправе (фирменная роскошь S-Class!)
        p_sw = card_pt(y_arm_mid + 0.15, 0.600, 0.144)
        sw_bz = make_box(f"{d_name}_RearSwitch_WoodBezel", size=(0.040, 0.088, 0.016),
                         location=p_sw, bevel=0.004,
                         mat_name="wood_wurzelnuss", col=col, parent=door_pivot_emp)
        assign_planar_uv(sw_bz.data, axis="Z")
        objs.append(sw_bz)
        objs.append(make_box(f"{d_name}_RearWindowSwitch_Btn", size=(0.015, 0.026, 0.011),
                             location=p_sw + Vector((0.0, 0.0, 0.009)), bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=door_pivot_emp))

    # 3. Хромированная внутренняя ручка открывания двери + солдатик замка + акустика Bose + красный плафон!
    p_ih = card_pt(y_f - 0.165, 0.728, 0.106)
    objs.append(make_box(f"{d_name}_InnerHandle_Cup", size=(0.022, 0.148, 0.056),
                         location=p_ih, bevel=0.009,
                         mat_name="interior_dash_top", col=col, parent=door_pivot_emp))
    objs.append(make_box(f"{d_name}_InnerHandle_ChromeLever", size=(0.014, 0.106, 0.022),
                         location=p_ih + Vector((-s * 0.014, -0.008, 0.0)), bevel=0.005,
                         mat_name="chrome", col=col, parent=door_pivot_emp))

    p_pin = card_pt((y_r + 0.055) if is_front else -0.99, 0.922, 0.074)
    objs.append(make_cylinder(f"{d_name}_LockPin", radius=0.0055, depth=0.028, segments=12,
                              axis="Z", location=p_pin, mat_name="trim_black_matte",
                              col=col, parent=door_pivot_emp))

    # Акустика Bose Sound System W140 (крупный НЧ + ВЧ динамик)
    p_spk = card_pt(y_f - 0.160, 0.390, 0.096)
    objs.append(make_hollow_cylinder(f"{d_name}_BoseSpeaker_Ring", r_outer=0.088, r_inner=0.074,
                                     depth=0.016, segments=32, axis="X", location=p_spk,
                                     mat_name="champignon_plastic", col=col, parent=door_pivot_emp))
    objs.append(make_cylinder(f"{d_name}_BoseSpeaker_Grille", radius=0.0735, depth=0.010, segments=32,
                              axis="X", location=p_spk + Vector((-s * 0.002, 0.0, 0.0)),
                              mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
    p_tw = card_pt(y_f - 0.090, 0.865, 0.096)
    objs.append(make_cylinder(f"{d_name}_BoseTweeter_Grille", radius=0.024, depth=0.008, segments=20,
                              axis="X", location=p_tw, mat_name="interior_dash_top",
                              col=col, parent=door_pivot_emp))

    # Красный плафон безопасности на торце двери
    p_wl = card_pt((y_r + 0.095) if is_front else -0.93, 0.320, 0.102)
    objs.append(make_box(f"{d_name}_ExitWarning_Light", size=(0.012, 0.068, 0.024),
                         location=p_wl, bevel=0.004,
                         mat_name="door_warning_red", col=col, parent=door_pivot_emp))

    return objs


def build_all_door_cards(pivots):
    col = get_or_create_collection("09_Interior_W140_SClass")
    _build_single_door_card(-1, True,  pivots["Door_FL"], col)
    _build_single_door_card( 1, True,  pivots["Door_FR"], col)
    _build_single_door_card(-1, False, pivots["Door_RL"], col)
    _build_single_door_card( 1, False, pivots["Door_RR"], col)
