# -*- coding: utf-8 -*-
"""
Скульптинг всех 4 дверных карт Audi A4 B5 (1999 Facelift) Avant в отделке
Anthracite Sport (антрацит + шлифованный алюминий + спортивная ткань + чёрная кожа):
- Единый рельефный multi-material Subsurf-меш с интегрированным кожаным подлокотником,
  утопленной тканевой вставкой, горизонтальной планкой шлифованного алюминия и карманом;
- Блок 4 стеклоподъёмников и джойстик зеркал;
- Утопленная хромированная ручка открывания двери, решётка динамика Bose, твитер,
  солдатик замка и красный плафон подсветки выхода!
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
        y_r = -0.940

    objs = []

    def card_pt(y, z, x_in_offset=0.076):
        x_surf = BS.eval_body_side_x(y, z, include_wheel_flare=False) - x_in_offset
        return Vector((s * x_surf, y, z)) - pv

    # Слот 0 = anthracite_plastic, 1 = interior_dash_top, 2 = audi_brushed_alu,
    # 3 = anthracite_sport_cloth, 4 = anthracite_leather
    z_prof = [
        (0.278, 0.070),
        (0.302, 0.114),
        (0.376, 0.118),
        (0.424, 0.110),
        (0.444, 0.086),
        (0.502, 0.092),
        (0.528, 0.142),
        (0.562, 0.138),
        (0.580, 0.102),
        (0.648, 0.106),
        (0.716, 0.098),
        (0.726, 0.106),
        (0.764, 0.106),
        (0.778, 0.096),
        (0.832, 0.094),
        (0.864, 0.070),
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
                if abs(dz_a) < (S.ARCH_RADIUS_R + 0.046):
                    y_cut = S.Y_REAR_AXLE + math.sqrt(max(0.0, (S.ARCH_RADIUS_R + 0.046) ** 2 - dz_a * dz_a))
                    yr_eff = max(-1.05, y_cut)
                else:
                    yr_eff = -1.05
            else:
                yr_eff = y_r
            y = y_f * (1.0 - ty) + yr_eff * ty

            xo = xo_base
            if iz in (1, 2, 3):
                poc_env = math.sin(max(0.0, min(1.0, (ty - 0.26) / 0.66)) * math.pi) ** 0.55
                xo = 0.086 + (xo_base - 0.086) * poc_env
            elif iz in (6, 7):
                arm_env = math.sin(max(0.0, min(1.0, (ty - 0.12) / 0.78)) * math.pi) ** 0.45
                xo = 0.092 + (xo_base - 0.092) * arm_env
            elif iy in (0, ny - 1):
                xo = 0.072

            verts[iz][iy] = bm.verts.new(card_pt(y, z, xo))

    for iz in range(nz - 1):
        for iy in range(ny - 1):
            f = bm.faces.new((verts[iz][iy], verts[iz][iy + 1], verts[iz + 1][iy + 1], verts[iz + 1][iy]))
            if iz >= 13:
                f.material_index = 1
            elif iz == 11:
                f.material_index = 2
            elif iz in (8, 9) and 1 <= iy <= ny - 3:
                f.material_index = 3
            elif iz in (5, 6, 7) and 2 <= iy <= ny - 3:
                f.material_index = 4
            else:
                f.material_index = 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{d_name}_Sculpted_Panel")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)

    panel_o = bpy.data.objects.new(f"{d_name}_Sculpted_Panel", mesh)
    for m_nm in ["anthracite_plastic", "interior_dash_top", "audi_brushed_alu",
                 "anthracite_sport_cloth", "anthracite_leather"]:
        panel_o.data.materials.append(get_material(m_nm))
    assign_planar_uv(mesh, axis="X")
    col.objects.link(panel_o)
    panel_o.parent = door_pivot_emp
    add_subsurf(panel_o, levels=1, render_levels=2)
    objs.append(panel_o)

    # Блок кнопок ЭСП и зеркал
    y_arm_mid = 0.5 * (y_f + y_r) - (0.04 if is_front else 0.02)
    if is_front and side < 0:
        p_sw = card_pt(y_arm_mid + 0.160, 0.562, 0.135)
        sw_bz = make_box(f"{d_name}_MasterSwitch_Bezel", size=(0.044, 0.160, 0.018),
                         location=p_sw, bevel=0.005,
                         mat_name="interior_dash_top", col=col, parent=door_pivot_emp)
        objs.append(sw_bz)
        for k in range(4):
            row_i, col_i = divmod(k, 2)
            objs.append(make_box(f"{d_name}_WindowSwitch_{k+1}", size=(0.014, 0.023, 0.012),
                                 location=p_sw + Vector(((col_i - 0.5) * 0.018, -0.030 + row_i * 0.036, 0.010)),
                                 bevel=0.002, mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
        objs.append(make_cylinder(f"{d_name}_Mirror_Joystick", radius=0.010, depth=0.020, segments=16,
                                  axis="Z", location=p_sw + Vector((0.0, 0.054, 0.011)), bevel=0.003,
                                  mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
    else:
        p_sw = card_pt(y_arm_mid + 0.120, 0.562, 0.132)
        objs.append(make_box(f"{d_name}_WindowSwitch_Bezel", size=(0.036, 0.068, 0.016),
                             location=p_sw, bevel=0.004,
                             mat_name="interior_dash_top", col=col, parent=door_pivot_emp))
        objs.append(make_box(f"{d_name}_WindowSwitch_Btn", size=(0.014, 0.024, 0.011),
                             location=p_sw + Vector((0.0, 0.0, 0.009)), bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=door_pivot_emp))

    # Хромированная внутренняя ручка открывания двери Audi
    p_ih = card_pt(y_f - 0.145, 0.692, 0.102)
    objs.append(make_box(f"{d_name}_InnerHandle_Cup", size=(0.022, 0.136, 0.054),
                         location=p_ih, bevel=0.009,
                         mat_name="interior_dash_top", col=col, parent=door_pivot_emp))
    objs.append(make_box(f"{d_name}_InnerHandle_ChromeLever", size=(0.014, 0.094, 0.020),
                         location=p_ih + Vector((-s * 0.014, -0.008, 0.0)), bevel=0.005,
                         mat_name="chrome", col=col, parent=door_pivot_emp))

    # Солдатик замка двери
    p_pin = card_pt((y_r + 0.052) if is_front else -0.90, 0.868, 0.074)
    objs.append(make_cylinder(f"{d_name}_LockPin", radius=0.005, depth=0.022, segments=12,
                              axis="Z", location=p_pin, mat_name="trim_black_matte",
                              col=col, parent=door_pivot_emp))

    # Динамик Bose Ø165 мм, твитер и красный плафон подсветки выхода
    p_spk = card_pt(y_f - 0.140, 0.368, 0.092)
    objs.append(make_hollow_cylinder(f"{d_name}_Speaker_OuterRing", r_outer=0.080, r_inner=0.066,
                                     depth=0.016, segments=32, axis="X", location=p_spk,
                                     mat_name="anthracite_plastic", col=col, parent=door_pivot_emp))
    objs.append(make_cylinder(f"{d_name}_Speaker_MeshCore", radius=0.0655, depth=0.010, segments=32,
                              axis="X", location=p_spk + Vector((-s * 0.002, 0.0, 0.0)),
                              mat_name="trim_black_matte", col=col, parent=door_pivot_emp))
    objs.append(make_hollow_cylinder(f"{d_name}_Speaker_InnerRing", r_outer=0.042, r_inner=0.038,
                                     depth=0.006, segments=28, axis="X", location=p_spk + Vector((-s * 0.006, 0.0, 0.0)),
                                     mat_name="audi_brushed_alu", col=col, parent=door_pivot_emp))
    p_tw = card_pt(y_f - 0.078, 0.815, 0.094)
    objs.append(make_cylinder(f"{d_name}_Tweeter_Grille", radius=0.023, depth=0.008, segments=20,
                              axis="X", location=p_tw, mat_name="interior_dash_top",
                              col=col, parent=door_pivot_emp))
    p_wl = card_pt((y_r + 0.090) if is_front else -0.82, 0.304, 0.098)
    objs.append(make_box(f"{d_name}_ExitWarning_Light", size=(0.012, 0.064, 0.022),
                         location=p_wl, bevel=0.004,
                         mat_name="door_warning_red", col=col, parent=door_pivot_emp))

    return objs


def build_all_door_cards(pivots):
    col = get_or_create_collection("09_Interior_Audi_Anthracite")
    _build_single_door_card(-1, True,  pivots["Door_FL"], col)
    _build_single_door_card( 1, True,  pivots["Door_FR"], col)
    _build_single_door_card(-1, False, pivots["Door_RL"], col)
    _build_single_door_card( 1, False, pivots["Door_RR"], col)
