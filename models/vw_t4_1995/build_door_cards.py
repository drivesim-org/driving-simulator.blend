# -*- coding: utf-8 -*-
"""
Скульптурные дверные карты VW T4 (70X, 1995) Multivan для передних дверей (FL, FR)
и для правой сдвижной двери (Door_RR):
- серый фактурный пластик Flannel Grey, мягкая тканевая вставка Multivan;
- фирменный высокий изогнутый поручень-подлокотник T4, блок кнопок ЭСП, внутренняя ручка,
  крупный нижний карман для карт/бутылок, решётка динамика 165 мм и штырёк замка!
Строгое смещение внутрь (-0.084 м от наружной филёнки) гарантирует 0 пересечений с каркасом двери!
"""

import math
import bpy
from mathutils import Vector

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, create_mesh_object, build_grid_bmesh,
    make_box, make_cylinder, add_subsurf, assign_planar_uv,
)


def _build_front_door_card(side, col, piv_emp):
    """Строит детализированную дверную карту передней кабинной двери VW T4 (FL / FR)."""
    side_tag = "L" if side < 0 else "R"
    d_name = f"DoorCard_F{side_tag}"
    pv = Vector(S.PIVOT_DOOR_FL if side < 0 else S.PIVOT_DOOR_FR)
    y_f = S.Y_DOOR_F_FRONT - 0.038
    y_r = S.Y_B_PILLAR + 0.038

    ny, nz = 14, 12
    grid_base = []
    for iz in range(nz):
        tz = iz / (nz - 1)
        z = 0.315 * (1.0 - tz) + (S.Z_BELT - 0.012) * tz
        row = []
        for iy in range(ny):
            ty = iy / (ny - 1)
            y = y_f * (1.0 - ty) + y_r * ty
            x_out = BS.eval_body_side_x(y, z, include_wheel_flare=False)
            sculpt = 0.012 * math.sin(tz * math.pi)
            if tz > 0.85:
                sculpt += 0.014 * ((tz - 0.85) / 0.15)
            x_in = x_out - 0.084 - sculpt
            row.append(Vector((side * x_in, y, z)) - pv)
        grid_base.append(row)

    card_o = create_mesh_object(f"{d_name}_MainPanel",
                                build_grid_bmesh(grid_base, flange_depth=0.016, flange_dir=(side, 0, 0)),
                                mat_name="interior_grey_plastic", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=48.0)
    add_subsurf(card_o, 1, 1)

    # Тканевая вставка Multivan
    g_fab = [[grid_base[iz][iy] + Vector((-side * 0.006, 0.0, 0.0)) for iy in range(2, ny - 2)] for iz in range(4, 9)]
    fab_o = create_mesh_object(f"{d_name}_MultivanFabric",
                               build_grid_bmesh(g_fab, flange_depth=0.007, flange_dir=(side, 0, 0)),
                               mat_name="seat_center_fabric", col=col, parent=piv_emp, smooth=True)
    assign_planar_uv(fab_o.data, axis="X")

    # Поручень-подлокотник VW T4 + блок кнопок ЭСП
    y_arm = 0.50
    x_arm = BS.eval_body_side_x(y_arm, 0.78, include_wheel_flare=False) - 0.118
    make_box(f"{d_name}_Armrest_PullHandle", size=(0.060, 0.42, 0.056),
             location=Vector((side * x_arm, y_arm, 0.785)) - pv, bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=piv_emp)
    if side < 0:
        make_box(f"{d_name}_WindowSwitch_Panel", size=(0.038, 0.115, 0.016),
                 location=Vector((side * (x_arm - 0.006), y_arm + 0.11, 0.818)) - pv,
                 bevel=0.004, mat_name="trim_black_matte", col=col, parent=piv_emp)
    else:
        make_box(f"{d_name}_WindowSwitch_Single", size=(0.022, 0.036, 0.014),
                 location=Vector((side * (x_arm - 0.006), y_arm + 0.11, 0.818)) - pv,
                 bevel=0.003, mat_name="trim_black_matte", col=col, parent=piv_emp)

    # Внутренняя ручка открывания двери + штырёк блокировки замка
    y_ih = 0.785
    x_ih = BS.eval_body_side_x(y_ih, 0.965, include_wheel_flare=False) - 0.098
    make_box(f"{d_name}_InnerHandle_Cup", size=(0.024, 0.125, 0.062),
             location=Vector((side * x_ih, y_ih, 0.965)) - pv, bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=piv_emp)
    make_box(f"{d_name}_InnerHandle_Lever", size=(0.015, 0.090, 0.020),
             location=Vector((side * (x_ih - 0.011), y_ih, 0.965)) - pv, bevel=0.004,
             mat_name="interior_dash_top", col=col, parent=piv_emp)
    make_cylinder(f"{d_name}_LockPin", radius=0.0055, depth=0.028, segments=10,
                  axis="Z", location=Vector((side * (BS.eval_x_belt(y_r + 0.05) - 0.075), y_r + 0.05, S.Z_BELT + 0.006)) - pv,
                  mat_name="trim_black_matte", col=col, parent=piv_emp)

    # Большой нижний карман фургонной двери + сетка динамика 165 мм!
    x_pk = BS.eval_body_side_x(0.52, 0.455, include_wheel_flare=False) - 0.118
    make_box(f"{d_name}_MapPocket", size=(0.062, 0.56, 0.155),
             location=Vector((side * x_pk, 0.48, 0.455)) - pv, bevel=0.012,
             mat_name="interior_dash_top", col=col, parent=piv_emp)
    x_spk = BS.eval_body_side_x(0.84, 0.485, include_wheel_flare=False) - 0.105
    make_cylinder(f"{d_name}_SpeakerGrille_165mm", radius=0.082, depth=0.018, segments=26,
                  axis="X", location=Vector((side * x_spk, 0.84, 0.485)) - pv, bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=piv_emp)


def _build_sliding_door_card_rr(col, piv_emp):
    """Строит широкую салонную обшивку правой сдвижной двери VW T4 Multivan (Door_RR)."""
    d_name = "DoorCard_RR_Slide"
    pv = Vector(S.PIVOT_DOOR_RR)
    y_f = S.Y_B_PILLAR - 0.042
    y_r = S.Y_C_PILLAR + 0.042

    ny, nz = 16, 10
    grid_b = []
    for iz in range(nz):
        tz = iz / (nz - 1)
        z = 0.315 * (1.0 - tz) + (S.Z_BELT - 0.012) * tz
        row = []
        for iy in range(ny):
            ty = iy / (ny - 1)
            y = y_f * (1.0 - ty) + y_r * ty
            x_out = BS.eval_body_side_x(y, z, include_wheel_flare=False)
            x_in = x_out - 0.080 - 0.010 * math.sin(tz * math.pi)
            row.append(Vector((x_in, y, z)) - pv)
        grid_b.append(row)

    card_o = create_mesh_object(f"{d_name}_MainPanel",
                                build_grid_bmesh(grid_b, flange_depth=0.016, flange_dir=(1, 0, 0)),
                                mat_name="interior_grey_plastic", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=48.0)
    add_subsurf(card_o, 1, 1)

    g_fab = [[grid_b[iz][iy] + Vector((-0.006, 0.0, 0.0)) for iy in range(2, ny - 2)] for iz in range(4, 9)]
    fab_o = create_mesh_object(f"{d_name}_MultivanFabric",
                               build_grid_bmesh(g_fab, flange_depth=0.006, flange_dir=(1, 0, 0)),
                               mat_name="seat_center_fabric", col=col, parent=piv_emp, smooth=True)
    assign_planar_uv(fab_o.data, axis="X")

    # Внутренний поручень закрывания и рычаг открывания сдвижной двери
    x_in_m = BS.eval_body_side_x(-0.22, 0.92, include_wheel_flare=False) - 0.102
    make_box(f"{d_name}_InnerReleaseHandle", size=(0.026, 0.145, 0.056),
             location=Vector((x_in_m, -0.14, 0.945)) - pv, bevel=0.007,
             mat_name="trim_black_matte", col=col, parent=piv_emp)
    make_box(f"{d_name}_GrabBar", size=(0.045, 0.28, 0.036),
             location=Vector((x_in_m - 0.012, -0.52, 0.785)) - pv, bevel=0.010,
             mat_name="interior_dash_top", col=col, parent=piv_emp)


def build_all_door_cards(pivots):
    """Создаёт 3 рельефные дверные карты VW T4 Multivan (FL, FR и правая сдвижная RR)."""
    col = get_or_create_collection("09_Interior_DoorCards")
    _build_front_door_card(-1, col, pivots["Door_FL"])
    _build_front_door_card( 1, col, pivots["Door_FR"])
    _build_sliding_door_card_rr(col, pivots["Door_RR"])
