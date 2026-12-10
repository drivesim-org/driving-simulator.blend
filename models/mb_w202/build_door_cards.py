# -*- coding: utf-8 -*-
"""
Профессиональный скульптинг всех 4 дверных карт Mercedes-Benz C-Class W202 (1997 Mopf):
- Классическая двухцветная отделка W202: антрацитовый верхний батон + узкая полированная планка дерева
  Zebrano / Wurzelnuss + светло-кварцевая кожа и фактурная вставка ткани Mercedes;
- Фирменный интегрированный наклонный поручень-подлокотник W202, хромированная ручка открывания двери,
  решётка динамика, солдатик замка и красный катафот безопасности на торце открытой двери!
- Плотная стыковка с внутренним каркасом двери Door_Inner_MetalFrame (0 mm BVH!).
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
        y_f = S.Y_DOOR_F_FRONT - 0.034
        y_r = S.Y_B_PILLAR + 0.034
    else:
        y_f = S.Y_B_PILLAR - 0.034
        y_r = -0.945

    objs = []

    def card_pt(y, z, x_in_offset=0.076):
        x_surf = BS.eval_body_side_x(y, z, include_wheel_flare=False) - x_in_offset
        return Vector((s * x_surf, y, z)) - pv

    # 1. ЕДИНАЯ РЕЛЬЕФНАЯ ДВЕРНАЯ КАРТА W202 (5 материалов в одном Subsurf-меше!)
    # 0 = quartz_plastic, 1 = interior_dash_top, 2 = wood_zebrano, 3 = quartz_velour, 4 = quartz_leather
    z_prof = [
        (0.282, 0.068),  # 0: плотный стык с металлом двери (0 mm BVH!)
        (0.308, 0.114),  # 1: низ кармана
        (0.382, 0.118),  # 2: наружная стенка кармана
        (0.432, 0.108),  # 3: верх кармана
        (0.452, 0.086),  # 4: переход под подлокотник
        (0.510, 0.094),  # 5: основание подлокотника
        (0.542, 0.146),  # 6: выступ мягкого подлокотника W202!
        (0.580, 0.140),  # 7: верхняя полка подлокотника
        (0.598, 0.100),  # 8: основание центральной вставки
        (0.664, 0.104),  # 9: центр мягкой вставки
        (0.730, 0.098),  # 10: верх центральной вставки
        (0.742, 0.108),  # 11: нижняя грань планки дерева Zebrano / Wurzelnuss
        (0.782, 0.108),  # 12: верхняя грань планки дерева Zebrano / Wurzelnuss
        (0.798, 0.095),  # 13: переход на антрацитовый верхний батон
        (0.848, 0.092),  # 14: скругление верхнего батона
        (0.878, 0.068),  # 15: кромка уплотнителя окна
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
                if abs(dz_a) < (S.ARCH_RADIUS_R + 0.044):
                    y_cut = S.Y_REAR_AXLE + math.sqrt(max(0.0, (S.ARCH_RADIUS_R + 0.044) ** 2 - dz_a * dz_a))
                    yr_eff = max(-1.02, y_cut)
                else:
                    yr_eff = -1.02
            else:
                yr_eff = y_r
            y = y_f * (1.0 - ty) + yr_eff * ty

            xo = xo_base
            if iz in (1, 2, 3):
                poc_env = math.sin(max(0.0, min(1.0, (ty - 0.25) / 0.67)) * math.pi) ** 0.55
                xo = 0.086 + (xo_base - 0.086) * poc_env
            elif iz in (6, 7):
                arm_env = math.sin(max(0.0, min(1.0, (ty - 0.10) / 0.80)) * math.pi) ** 0.45
                xo = 0.094 + (xo_base - 0.094) * arm_env
            elif iy in (0, ny - 1):
                xo = 0.068

            verts[iz][iy] = bm.verts.new(card_pt(y, z, xo))

    for iz in range(nz - 1):
        for iy in range(ny - 1):
            f = bm.faces.new((verts[iz][iy], verts[iz][iy + 1], verts[iz + 1][iy + 1], verts[iz + 1][iy]))
            if iz >= 13:
                f.material_index = 1   # антрацитовый верхний батон
            elif iz == 11:
                f.material_index = 2   # полированное дерево Zebrano / Wurzelnuss!
            elif iz in (8, 9) and 1 <= iy <= ny - 3:
                f.material_index = 3   # тканевая/велюровая вставка
            elif iz in (5, 6, 7) and 2 <= iy <= ny - 3:
                f.material_index = 4   # кожаный подлокотник
            else:
                f.material_index = 0   # нижний пластик и карман

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{d_name}_Sculpted_Panel")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)

    panel_o = bpy.data.objects.new(f"{d_name}_Sculpted_Panel", mesh)
    for m_nm in ["quartz_plastic", "interior_dash_top", "wood_zebrano", "quartz_velour", "quartz_leather"]:
        panel_o.data.materials.append(get_material(m_nm))
    assign_planar_uv(panel_o.data, axis="X")
    col.objects.link(panel_o)
    panel_o.parent = door_pivot_emp
    add_subsurf(panel_o, levels=1, render_levels=2)
    objs.append(panel_o)

    # 2. Фирменный наклонный поручень-ручка закрывания W202 (классика Mercedes 90-х!)
    y_arm_mid = 0.5 * (y_f + y_r) - (0.03 if is_front else 0.01)
    grip_pts = [
        card_pt(y_arm_mid + 0.14, 0.585, 0.128),
        card_pt(y_arm_mid + 0.05, 0.620, 0.150),
        card_pt(y_arm_mid - 0.06, 0.602, 0.148),
        card_pt(y_arm_mid - 0.14, 0.560, 0.126),
    ]
    objs.append(make_tube_along_points(f"{d_name}_MB_PullHandle", grip_pts, radius=0.014,
                                       segments=12, samples=14, mat_name="quartz_leather",
                                       col=col, parent=door_pivot_emp))

    # 3. Хромированная внутренняя ручка открывания двери + солдатик замка + динамик + катафот!
    p_ih = card_pt(y_f - 0.145, 0.700, 0.100)
    objs.append(make_box(f"{d_name}_InnerHandle_Cup", size=(0.022, 0.136, 0.054),
                         location=p_ih, bevel=0.008,
                         mat_name="interior_dash_top", col=col, parent=door_pivot_emp))
    objs.append(make_box(f"{d_name}_InnerHandle_ChromeLever", size=(0.014, 0.096, 0.020),
                         location=p_ih + Vector((-s * 0.013, -0.006, 0.0)), bevel=0.005,
                         mat_name="chrome", col=col, parent=door_pivot_emp))

    p_pin = card_pt((y_r + 0.050) if is_front else -0.885, 0.884, 0.072)
    objs.append(make_cylinder(f"{d_name}_LockPin", radius=0.0048, depth=0.026, segments=12,
                              axis="Z", location=p_pin, mat_name="trim_black_matte",
                              col=col, parent=door_pivot_emp))

    p_spk = card_pt(y_f - 0.142, 0.372, 0.092)
    objs.append(make_hollow_cylinder(f"{d_name}_Speaker_OuterRing", r_outer=0.078, r_inner=0.065,
                                     depth=0.015, segments=32, axis="X", location=p_spk,
                                     mat_name="quartz_plastic", col=col, parent=door_pivot_emp))
    objs.append(make_cylinder(f"{d_name}_Speaker_MeshCore", radius=0.0645, depth=0.010, segments=32,
                              axis="X", location=p_spk + Vector((-s * 0.002, 0.0, 0.0)),
                              mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
    p_tw = card_pt(y_f - 0.080, 0.825, 0.092)
    objs.append(make_cylinder(f"{d_name}_Tweeter_Grille", radius=0.022, depth=0.008, segments=20,
                              axis="X", location=p_tw, mat_name="interior_dash_top",
                              col=col, parent=door_pivot_emp))

    p_wl = card_pt((y_r + 0.088) if is_front else -0.825, 0.308, 0.096)
    objs.append(make_box(f"{d_name}_ExitWarning_Light", size=(0.012, 0.062, 0.022),
                         location=p_wl, bevel=0.004,
                         mat_name="door_warning_red", col=col, parent=door_pivot_emp))

    # На задних дверях — аккуратная кнопка ЭСП
    if not is_front:
        p_sw = card_pt(y_arm_mid + 0.10, 0.578, 0.132)
        objs.append(make_box(f"{d_name}_WindowSwitch_Bezel", size=(0.032, 0.056, 0.014),
                             location=p_sw, bevel=0.004,
                             mat_name="interior_dash_top", col=col, parent=door_pivot_emp))
        objs.append(make_box(f"{d_name}_WindowSwitch_Btn", size=(0.014, 0.022, 0.010),
                             location=p_sw + Vector((0.0, 0.0, 0.008)), bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=door_pivot_emp))

    return objs


def build_all_door_cards(body_pivots):
    col = get_or_create_collection("09_Interior_MB_W202")
    _build_single_door_card(-1, True,  body_pivots["Door_FL"], col)
    _build_single_door_card( 1, True,  body_pivots["Door_FR"], col)
    _build_single_door_card(-1, False, body_pivots["Door_RL"], col)
    _build_single_door_card( 1, False, body_pivots["Door_RR"], col)
