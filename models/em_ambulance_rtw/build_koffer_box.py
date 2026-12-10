# -*- coding: utf-8 -*-
"""
Построение модульного изотермического кузова Kofferaufbau («RETTUNGSDIENST 112»),
двойных распашных задних дверей (RearDoor_L, RearDoor_R), правой боковой двери пациента
(SideDoor_R), задней откидной алюминиевой ступени (Hecktrittstufe), интегрированного
аэродинамического переднего алькова с люстрой `Lightbar` (`BlueBeacon_L`, `BlueBeacon_R`,
двухтоновые пневмогорны Martinshorn, табличка `NOTRUF 112`), задних угловых синих маяков,
задних многосекционных фонарей и наружного светосигнального оборудования.
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, assign_planar_uv, add_solidify,
)


def _assign_world_box_uv(mesh, axis, u_min, u_max, v_min, v_max, flip_u=False, flip_v=False, offset=Vector((0, 0, 0))):
    """Назначает точные UV-координаты в заданных мировых границах (для стыковки ливреи без швов)."""
    uv_layer = mesh.uv_layers.new(name="UVMap") if not mesh.uv_layers else mesh.uv_layers.active
    du = max(u_max - u_min, 1e-6)
    dv = max(v_max - v_min, 1e-6)
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co + offset
            if axis == "X":
                cu, cv = v.y, v.z
            elif axis == "Y":
                cu, cv = v.x, v.z
            else:
                cu, cv = v.x, v.y
            u = (cu - u_min) / du
            vv = (cv - v_min) / dv
            if flip_u:
                u = 1.0 - u
            if flip_v:
                vv = 1.0 - vv
            uv_layer.data[li].uv = (u, vv)


def _make_panel_quad(name, p00, p10, p11, p01, mat_name, col, parent, thickness=0.0):
    """Создаёт плоскую 4-угольную панель с опциональной толщиной и чистыми нормалями."""
    bm = bmesh.new()
    v00 = bm.verts.new(Vector(p00))
    v10 = bm.verts.new(Vector(p10))
    v11 = bm.verts.new(Vector(p11))
    v01 = bm.verts.new(Vector(p01))
    bm.faces.new((v00, v10, v11, v01))
    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent, smooth=False)
    if thickness > 0.0:
        add_solidify(obj, thickness=thickness, offset=-1.0)
    return obj


def _build_lower_skirt_with_rear_arch(side, col, parent):
    """Строит нижнюю юбку модуля (Z = 0.34..0.635) с вырезом задней арки, расширителем и подкрылком."""
    s = side
    tag = "L" if s < 0 else "R"
    x_out = s * S.HALF_W_BOX
    r_arch = S.ARCH_RADIUS_R

    # 1. Передний сегмент юбки (от передней стенки до задней арки)
    y_a_front = S.Y_REAR_AXLE + r_arch  # -1.170
    y_a_rear  = S.Y_REAR_AXLE - r_arch  # -2.030

    if s < 0:
        # Левый борт: сплошная юбка от +0.47 до -1.17
        make_box(f"Koffer_Skirt_Front_{tag}", size=(0.068, S.Y_BOX_FRONT - y_a_front, 0.295),
                 location=(s * (S.HALF_W_BOX - 0.034), 0.5 * (S.Y_BOX_FRONT + y_a_front), 0.487),
                 bevel=0.006, mat_name="paint_alpine_white", col=col, parent=parent)
    else:
        # Правый борт: вырез под боковую дверь пациента (Y = -0.62..+0.26, Z = 0.42..2.40)
        make_box("Koffer_Skirt_FrontA_R", size=(0.068, S.Y_BOX_FRONT - S.SIDE_DOOR_Y_F, 0.295),
                 location=(S.HALF_W_BOX - 0.034, 0.5 * (S.Y_BOX_FRONT + S.SIDE_DOOR_Y_F), 0.487),
                 bevel=0.006, mat_name="paint_alpine_white", col=col, parent=parent)
        make_box("Koffer_Skirt_DoorSill_R", size=(0.095, S.SIDE_DOOR_Y_F - S.SIDE_DOOR_Y_R + 0.02, 0.085),
                 location=(S.HALF_W_BOX - 0.048, 0.5 * (S.SIDE_DOOR_Y_F + S.SIDE_DOOR_Y_R), 0.382),
                 bevel=0.006, mat_name="paint_alpine_white", col=col, parent=parent)
        make_box("Koffer_Skirt_Mid_R", size=(0.068, S.SIDE_DOOR_Y_R - y_a_front, 0.295),
                 location=(S.HALF_W_BOX - 0.034, 0.5 * (S.SIDE_DOOR_Y_R + y_a_front), 0.487),
                 bevel=0.006, mat_name="paint_alpine_white", col=col, parent=parent)

    # Задний сегмент юбки (за задней аркой от -2.03 до -2.84)
    make_box(f"Koffer_Skirt_Rear_{tag}", size=(0.068, y_a_rear - S.Y_BOX_REAR, 0.295),
             location=(s * (S.HALF_W_BOX - 0.034), 0.5 * (y_a_rear + S.Y_BOX_REAR), 0.487),
             bevel=0.006, mat_name="paint_alpine_white", col=col, parent=parent)

    # Дуговая накладка над задней аркой (Z = arch..0.82) + чёрный резиновый расширитель арки
    arc_grid = []
    n_arc = 22
    for k in range(n_arc):
        a = math.radians(4.0 + 172.0 * k / (n_arc - 1))
        ay = S.Y_REAR_AXLE + r_arch * math.cos(a)
        az = max(S.Z_BOX_SKIRT, S.TIRE_RADIUS + r_arch * math.sin(a))
        arc_grid.append([
            Vector((x_out, ay, az)),
            Vector((x_out, ay, 0.820)),
        ])
    arch_patch = create_mesh_object(
        f"Koffer_RearArch_Patch_{tag}", build_grid_bmesh(arc_grid),
        mat_name="paint_alpine_white", col=col, parent=parent, smooth=True, edge_split_deg=35.0
    )
    add_solidify(arch_patch, thickness=0.055, offset=-s)

    flare_pts = []
    for k in range(n_arc):
        a = math.radians(-6.0 + 192.0 * k / (n_arc - 1))
        ay = S.Y_REAR_AXLE + (r_arch + 0.006) * math.cos(a)
        az = max(S.Z_BOX_SKIRT, S.TIRE_RADIUS + (r_arch + 0.006) * math.sin(a))
        flare_pts.append(Vector((s * (S.HALF_W_BOX + 0.010), ay, az)))
    make_tube_along_points(f"Koffer_RearArch_Flare_{tag}", flare_pts, radius=0.018, segments=10, samples=26,
                           mat_name="bumper_black_textured", col=col, parent=parent)

    # Герметичная внутренняя колёсная ниша (барабан арки, уходит в нижнюю часть боковых шкафов)
    wh_grid = []
    for k in range(20):
        a = math.radians(-4.0 + 188.0 * k / 19.0)
        ay = S.Y_REAR_AXLE + (r_arch - 0.006) * math.cos(a)
        az = max(S.Z_BOX_SKIRT + 0.02, S.TIRE_RADIUS + (r_arch - 0.006) * math.sin(a))
        wh_grid.append([
            Vector((s * 0.640, ay, az)),
            Vector((s * (S.HALF_W_BOX - 0.012), ay, az)),
        ])
    wh = create_mesh_object(f"Koffer_RearWheelhouse_{tag}", build_grid_bmesh(wh_grid),
                            mat_name="chassis_black", col=col, parent=parent, smooth=True)
    add_solidify(wh, thickness=0.010, offset=1.0)
    # Торцевая внутренняя стенка колёсной арки (закрывает от рамы)
    make_box(f"Koffer_RearWheelhouse_InnerWall_{tag}", size=(0.018, r_arch * 2.0, 0.44),
             location=(s * 0.640, S.Y_REAR_AXLE, 0.56),
             mat_name="chassis_black", col=col, parent=parent)
    # Задний брызговик
    make_box(f"Koffer_Mudflap_R_{tag}", size=(0.28, 0.016, 0.25),
             location=(s * 0.90, y_a_rear - 0.022, 0.245), bevel=0.004,
             mat_name="rubber_black", col=col, parent=parent)

    # Люки наружных вещевых отсеков (Außenstaufächer) с уплотнением и хромированными замками
    locker_specs = [
        (f"Locker_Front_{tag}", -0.20, 0.36, 0.39, 0.80) if s < 0 else (f"Locker_Mid_{tag}", -1.10, -0.68, 0.39, 0.80),
        (f"Locker_Rear_{tag}", -2.74, -2.12, 0.39, 0.80),
    ]
    for lname, y0, y1, z0, z1 in locker_specs:
        yc, zc = 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        ly, lz = y1 - y0, z1 - z0
        # Тёмная рамка уплотнителя люка
        make_box(f"{lname}_Seal", size=(0.012, ly + 0.018, lz + 0.018),
                 location=(s * (S.HALF_W_BOX + 0.001), yc, zc),
                 mat_name="rubber_black", col=col, parent=parent)
        # Белая крышка люка
        make_box(f"{lname}_Door", size=(0.016, ly, lz),
                 location=(s * (S.HALF_W_BOX + 0.004), yc, zc), bevel=0.005,
                 mat_name="paint_alpine_white", col=col, parent=parent)
        # Замок-ручка из нержавеющей стали
        make_box(f"{lname}_Latch", size=(0.018, 0.085, 0.052),
                 location=(s * (S.HALF_W_BOX + 0.009), yc, z0 + 0.08), bevel=0.004,
                 mat_name="brushed_stainless", col=col, parent=parent)

    # Боковые янтарные габаритные огни вдоль юбки (3 шт. на борт)
    for my_i, my in enumerate([0.32, -0.88, -2.42]):
        make_box(f"SideMarker_{tag}_{my_i}_Base", size=(0.018, 0.092, 0.036),
                 location=(s * (S.HALF_W_BOX + 0.005), my, 0.425), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"SideMarker_{tag}_{my_i}_Lens", size=(0.016, 0.076, 0.024),
                 location=(s * (S.HALF_W_BOX + 0.012), my, 0.425), bevel=0.003,
                 mat_name="marker_amber", col=col, parent=parent)


def _build_side_door_right(col, root_parent):
    """Строит правую боковую дверь пациента (SideDoor_R) с матовым окном, ручкой и ливреей."""
    piv_world = Vector(S.PIVOT_SIDE_DOOR_R)
    piv = make_empty("SideDoor_R", location=piv_world, col=col, parent=root_parent, size=0.04)

    y_f = S.SIDE_DOOR_Y_F - S.PANEL_GAP
    y_r = S.SIDE_DOOR_Y_R + S.PANEL_GAP
    z_b = S.Z_SIDE_DOOR_B + S.PANEL_GAP
    z_t = S.Z_SIDE_DOOR_T - S.PANEL_GAP
    x_out = S.HALF_W_BOX
    x_in  = S.HALF_W_BOX - 0.060

    # Оконный проём в боковой двери: Y = -0.49..+0.13, Z = 1.56..2.22
    wy0, wy1 = -0.49, 0.13
    wz0, wz1 = 1.56, 2.22

    # Сборная створка двери (4 секции вокруг окна для сквозного остекления!)
    parts = [
        ("Low",   y_r, y_f, z_b, wz0),
        ("Top",   y_r, y_f, wz1, z_t),
        ("Front", wy1, y_f, wz0, wz1),
        ("Rear",  y_r, wy0, wz0, wz1),
    ]
    for ptag, py0, py1, pz0, pz1 in parts:
        make_box(
            f"SideDoor_R_Leaf_{ptag}", size=(0.058, py1 - py0, pz1 - pz0),
            location=Vector((0.5 * (x_in + x_out), 0.5 * (py0 + py1), 0.5 * (pz0 + pz1))) - piv_world,
            bevel=0.004, mat_name="med_wall_white", col=col, parent=piv
        )
        # Внешняя панель с текстурой ливреи livery_side_door_right.png!
        px = x_out + 0.0025
        panel = _make_panel_quad(
            f"SideDoor_R_Livery_{ptag}",
            Vector((px, py0, pz0)) - piv_world,
            Vector((px, py1, pz0)) - piv_world,
            Vector((px, py1, pz1)) - piv_world,
            Vector((px, py0, pz1)) - piv_world,
            mat_name="livery_side_door_right", col=col, parent=piv
        )
        _assign_world_box_uv(panel.data, axis="X", u_min=y_r, u_max=y_f, v_min=z_b, v_max=z_t,
                             flip_u=False, flip_v=False, offset=piv_world)

    # Матовое медицинское стекло боковой двери и резиновый уплотнитель
    make_box("SideDoor_R_WindowGlass", size=(0.008, wy1 - wy0 + 0.01, wz1 - wz0 + 0.01),
             location=Vector((x_out - 0.014, 0.5 * (wy0 + wy1), 0.5 * (wz0 + wz1))) - piv_world,
             mat_name="glass_frosted_medical", col=col, parent=piv)
    for (gy, gz, sy, sz, gtag) in [
        (0.5 * (wy0 + wy1), wz0, wy1 - wy0 + 0.03, 0.024, "B"),
        (0.5 * (wy0 + wy1), wz1, wy1 - wy0 + 0.03, 0.024, "T"),
        (wy0, 0.5 * (wz0 + wz1), 0.024, wz1 - wz0 + 0.03, "R"),
        (wy1, 0.5 * (wz0 + wz1), 0.024, wz1 - wz0 + 0.03, "F"),
    ]:
        make_box(f"SideDoor_R_WinSeal_{gtag}", size=(0.028, sy, sz),
                 location=Vector((x_out - 0.008, gy, gz)) - piv_world,
                 bevel=0.004, mat_name="rubber_black", col=col, parent=piv)

    # Наружная ручка двери, внутренний поручень и 2 наружные петли
    make_box("SideDoor_R_OuterHandle", size=(0.036, 0.055, 0.175),
             location=Vector((x_out + 0.016, y_r + 0.095, 1.24)) - piv_world,
             bevel=0.008, mat_name="brushed_stainless", col=col, parent=piv)
    make_tube_along_points(
        "SideDoor_R_InnerGrabRail",
        [Vector((x_in - 0.005, y_r + 0.12, 1.15)) - piv_world,
         Vector((x_in - 0.055, y_r + 0.12, 1.15)) - piv_world,
         Vector((x_in - 0.055, y_r + 0.12, 1.50)) - piv_world,
         Vector((x_in - 0.005, y_r + 0.12, 1.50)) - piv_world],
        radius=0.013, segments=10, samples=10, mat_name="grab_rail_yellow", col=col, parent=piv
    )
    for hz, htag in [(0.82, "Low"), (2.02, "Up")]:
        make_box(f"SideDoor_R_Hinge_{htag}", size=(0.028, 0.075, 0.048),
                 location=Vector((x_out + 0.008, y_f - 0.005, hz)) - piv_world,
                 bevel=0.005, mat_name="brushed_stainless", col=col, parent=piv)
    return piv


def _build_rear_door(side, col, root_parent):
    """Строит левую или правую распашную заднюю дверь (RearDoor_L / RearDoor_R) с окном и шевроном."""
    s = side
    tag = "L" if s < 0 else "R"
    piv_world = Vector(S.PIVOT_REAR_DOOR_L if s < 0 else S.PIVOT_REAR_DOOR_R)
    piv = make_empty(f"RearDoor_{tag}", location=piv_world, col=col, parent=root_parent, size=0.04)

    if s < 0:
        x0 = -S.REAR_PORTAL_HW + S.PANEL_GAP
        x1 = -0.003
        livery_mat = "rear_door_livery_L"
    else:
        x0 =  0.003
        x1 =  S.REAR_PORTAL_HW - S.PANEL_GAP
        livery_mat = "rear_door_livery_R"

    z_b = S.Z_REAR_PORTAL_B + S.PANEL_GAP
    z_t = S.Z_REAR_PORTAL_T - S.PANEL_GAP
    y_out = S.Y_BOX_REAR
    y_in  = S.Y_BOX_REAR + 0.062

    # Оконный проём задней двери: Z = 1.66..2.26 (высота 0.60 м), ширина 0.54 м
    xc = 0.5 * (x0 + x1)
    wx0, wx1 = xc - 0.27, xc + 0.27
    wz0, wz1 = 1.66, 2.26

    parts = [
        ("Low",   x0, x1, z_b, wz0),
        ("Top",   x0, x1, wz1, z_t),
        ("Left",  x0, wx0, wz0, wz1),
        ("Right", wx1, x1, wz0, wz1),
    ]
    for ptag, px0, px1, pz0, pz1 in parts:
        make_box(
            f"RearDoor_{tag}_Leaf_{ptag}", size=(px1 - px0, 0.060, pz1 - pz0),
            location=Vector((0.5 * (px0 + px1), 0.5 * (y_out + y_in), 0.5 * (pz0 + pz1))) - piv_world,
            bevel=0.004, mat_name="med_wall_white", col=col, parent=piv
        )
        # Наружный слой с текстурой ливреи (шевроны, Star of Life, NOTRUF, 112)
        py = y_out - 0.0025
        panel = _make_panel_quad(
            f"RearDoor_{tag}_Livery_{ptag}",
            Vector((px0, py, pz0)) - piv_world,
            Vector((px0, py, pz1)) - piv_world,
            Vector((px1, py, pz1)) - piv_world,
            Vector((px1, py, pz0)) - piv_world,
            mat_name=livery_mat, col=col, parent=piv
        )
        _assign_world_box_uv(panel.data, axis="Y", u_min=x0, u_max=x1, v_min=z_b, v_max=z_t,
                             flip_u=False, flip_v=False, offset=piv_world)

    # Матовое окно с резиновым уплотнителем
    make_box(f"RearDoor_{tag}_WindowGlass", size=(wx1 - wx0 + 0.01, 0.008, wz1 - wz0 + 0.01),
             location=Vector((xc, y_out + 0.014, 0.5 * (wz0 + wz1))) - piv_world,
             mat_name="glass_frosted_medical", col=col, parent=piv)
    for (gx, gz, sx, sz, gtag) in [
        (xc, wz0, wx1 - wx0 + 0.03, 0.024, "B"),
        (xc, wz1, wx1 - wx0 + 0.03, 0.024, "T"),
        (wx0, 0.5 * (wz0 + wz1), 0.024, wz1 - wz0 + 0.03, "L"),
        (wx1, 0.5 * (wz0 + wz1), 0.024, wz1 - wz0 + 0.03, "R"),
    ]:
        make_box(f"RearDoor_{tag}_WinSeal_{gtag}", size=(sx, 0.028, sz),
                 location=Vector((gx, y_out + 0.008, gz)) - piv_world,
                 bevel=0.004, mat_name="rubber_black", col=col, parent=piv)

    # Две мощные наружные петли из нержавеющей стали на наружной кромке двери
    xh = x0 if s < 0 else x1
    for hz, htag in [(0.92, "Low"), (2.14, "Up")]:
        make_box(f"RearDoor_{tag}_Hinge_{htag}", size=(0.082, 0.034, 0.052),
                 location=Vector((xh - s * 0.005, y_out - 0.012, hz)) - piv_world,
                 bevel=0.005, mat_name="brushed_stainless", col=col, parent=piv)

    # Внутренняя алюминиевая отбойная пластина и жёлтый поручень
    make_box(f"RearDoor_{tag}_InnerKickPlate", size=(x1 - x0 - 0.06, 0.008, 0.42),
             location=Vector((xc, y_in + 0.002, z_b + 0.24)) - piv_world,
             mat_name="brushed_stainless", col=col, parent=piv)
    make_tube_along_points(
        f"RearDoor_{tag}_InnerGrab",
        [Vector((xc - s * 0.14, y_in + 0.005, 1.18)) - piv_world,
         Vector((xc - s * 0.14, y_in + 0.052, 1.18)) - piv_world,
         Vector((xc - s * 0.14, y_in + 0.052, 1.52)) - piv_world,
         Vector((xc - s * 0.14, y_in + 0.005, 1.52)) - piv_world],
        radius=0.012, segments=10, samples=10, mat_name="grab_rail_yellow", col=col, parent=piv
    )

    if s > 0:
        # Наружная хромированная ручка открывания на правой двери + центральный резиновый уплотнитель
        make_box("RearDoor_R_OuterHandleBase", size=(0.068, 0.024, 0.185),
                 location=Vector((x0 + 0.065, y_out - 0.012, 1.32)) - piv_world,
                 bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv)
        make_box("RearDoor_R_OuterHandleGrip", size=(0.032, 0.036, 0.135),
                 location=Vector((x0 + 0.065, y_out - 0.032, 1.32)) - piv_world,
                 bevel=0.006, mat_name="brushed_stainless", col=col, parent=piv)
        make_box("RearDoor_CenterAstragalSeal", size=(0.022, 0.014, z_t - z_b),
                 location=Vector((x0 - 0.003, y_out - 0.006, 0.5 * (z_b + z_t))) - piv_world,
                 mat_name="rubber_black", col=col, parent=piv)
    else:
        # Задний немецкий госномер K RD 112 на нижней части левой задней двери с подсветкой!
        make_box("Rear_Plate_Holder", size=(0.540, 0.018, 0.132),
                 location=Vector((xc, y_out - 0.010, 0.94)) - piv_world,
                 bevel=0.004, mat_name="trim_black_matte", col=col, parent=piv)
        pl_r = make_box("Rear_License_Plate", size=(0.520, 0.008, 0.112),
                        location=Vector((xc, y_out - 0.020, 0.94)) - piv_world,
                        bevel=0.001, mat_name="license_plate", col=col, parent=piv)
        assign_planar_uv(pl_r.data, axis="Y", flip_x=False, flip_y=False)
        for lx, ltag in [(-0.15, "L"), (0.15, "R")]:
            make_box(f"Rear_PlateLamp_{ltag}", size=(0.064, 0.026, 0.024),
                     location=Vector((xc + lx, y_out - 0.015, 1.018)) - piv_world,
                     bevel=0.004, mat_name="trim_black_matte", col=col, parent=piv)

    return piv


def _build_aerodynamic_alcove_and_lightbar(col, root_parent):
    """
    Строит интегрированный аэродинамический передний альков (Alkoven) над кабиной
    и пивот `Lightbar` с парными синими маяками (`BlueBeacon_L`, `BlueBeacon_R`),
    двойными хромированными пневмогорнами Martinshorn и передней панелью `NOTRUF 112`.
    """
    # 1. Единая обтекаемая стеклопластиковая оболочка алькова (бесшовный переход от модуля 2.15 м к крыше кабины!)
    ny, nx = 16, 22
    grid_top = []
    for iy in range(ny):
        fy = iy / (ny - 1)  # 0 = передняя стенка модуля (+0.47), 1 = передний козырёк (+1.41)
        y = S.Y_BOX_FRONT * (1.0 - fy) + (S.Y_ALCOVE_FRONT + 0.03) * fy
        # Плавное сужение от 1.075 (модуль) к 0.840 (крыша кабины) без торчащих углов!
        hw = S.HALF_W_BOX * (1.0 - 0.22 * (fy ** 1.15))
        # Высота верха алькова: стыкуется с крышей модуля 2.64 и плавно наклоняется к 2.53 над лобовым
        z_crest = 2.648 - 0.115 * (fy ** 1.8)
        z_bot_e = S.Z_CAB_ROOF_EDG - 0.010
        row = []
        for ix in range(nx):
            fx = -1.0 + 2.0 * (ix / (nx - 1))
            af = abs(fx)
            sgn = 1.0 if fx >= 0 else -1.0
            if af <= 0.68:
                x = fx * hw
                z = z_crest - 0.025 * ((af / 0.68) ** 2)
            else:
                u = (af - 0.68) / 0.32  # 0..1 плавная скруглённая боковина вниз до крыши кабины
                ang = u * math.pi * 0.5
                x = sgn * (hw * (0.68 + 0.32 * math.sin(ang)))
                z = (z_crest - 0.025) * math.cos(ang) + z_bot_e * (1.0 - math.cos(ang))
            row.append(Vector((x, y, z)))
        grid_top.append(row)

    alcove_shell = create_mesh_object(
        "Koffer_Alcove_AerodynamicShell", build_grid_bmesh(grid_top),
        mat_name="paint_alpine_white", col=col, parent=root_parent, smooth=True, edge_split_deg=45.0
    )
    add_solidify(alcove_shell, thickness=0.036, offset=-1.0)

    # Закрытый обтекаемый передний козырёк алькова (плавная наклонная поверхность, без грубых выступов!)
    f_grid = []
    for iz in range(8):
        fz = iz / 7.0
        z = (S.Z_CAB_ROOF_EDG - 0.010) + (2.535 - (S.Z_CAB_ROOF_EDG - 0.010)) * fz
        y_f = 1.445 - 0.055 * fz  # аккуратный аэродинамический наклон назад ~10°
        hw_f = 0.842 - 0.042 * (fz ** 1.6)
        row = []
        for ix in range(14):
            fx = -1.0 + 2.0 * (ix / 13.0)
            x = fx * hw_f
            y = y_f + 0.032 * (1.0 - fx * fx)
            row.append(Vector((x, y, z)))
        f_grid.append(row)
    alcove_front = create_mesh_object(
        "Koffer_Alcove_FrontFascia", build_grid_bmesh(f_grid),
        mat_name="paint_alpine_white", col=col, parent=root_parent, smooth=True, edge_split_deg=40.0
    )
    add_solidify(alcove_front, thickness=0.040, offset=-1.0)

    # Внутреннее основание алькова (герметично стыкует альков с крышей кабины и передней стенкой модуля)
    make_box("Koffer_Alcove_BaseCore", size=(1.60, 0.94, 0.24),
             location=(0.0, 0.94, 2.31), bevel=0.025,
             mat_name="paint_alpine_white", col=col, parent=root_parent)

    # 2. Пивот интегрированной светосигнальной балки `Lightbar`
    lb_piv_w = Vector(S.PIVOT_LIGHTBAR)
    lb_piv = make_empty("Lightbar", location=lb_piv_w, col=col, parent=root_parent, size=0.04)

    # Утопленная графическая табличка NOTRUF 112 заподлицо на наклонном фасаде алькова!
    notruf_panel = make_box("Lightbar_Notruf112_Sign", size=(1.12, 0.018, 0.245),
                            location=Vector((0.0, 1.448, 2.365)) - lb_piv_w,
                            rotation=(math.radians(-10.0), 0.0, 0.0), bevel=0.004,
                            mat_name="alcove_notruf_112", col=col, parent=lb_piv)
    assign_planar_uv(notruf_panel.data, axis="Y", flip_x=True, flip_y=False)

    # Парные интегрированные синие проблесковые маяки: `BlueBeacon_L` и `BlueBeacon_R`
    # Верхняя точка куполов строго на Z = 2.750 м (точная габаритная высота RTW!)
    for s, tag in [(-1, "L"), (1, "R")]:
        bx = s * 0.655
        by = 1.245
        bz = 2.615
        b_piv = make_empty(f"BlueBeacon_{tag}", location=Vector((bx, by, bz)) - lb_piv_w,
                           col=col, parent=lb_piv, size=0.03)
        # Белый интегрированный обтекаемый постамент маяка, вплавленный в альков
        make_cylinder(f"BlueBeacon_{tag}_FairingBase", radius=0.142, r_top=0.118, depth=0.105,
                      segments=28, axis="Z", location=(0.0, -0.02, -0.068),
                      mat_name="paint_alpine_white", col=col, parent=b_piv)
        # Хромированный ободок основания маяка
        make_cylinder(f"BlueBeacon_{tag}_ChromeRing", radius=0.114, depth=0.022,
                      segments=28, axis="Z", location=(0.0, 0.0, -0.012),
                      mat_name="chrome", col=col, parent=b_piv)
        # Внутренний вращающийся параболический хромированный отражатель + яркое синее ядро
        make_cylinder(f"BlueBeacon_{tag}_ReflectorBase", radius=0.062, r_top=0.035, depth=0.095,
                      segments=20, axis="Z", location=(0.0, 0.0, 0.048),
                      mat_name="mirror_chrome", col=col, parent=b_piv)
        make_cylinder(f"BlueBeacon_{tag}_CoreGlow", radius=0.042, depth=0.088,
                      segments=18, axis="Z", location=(0.0, 0.014, 0.058),
                      mat_name="blue_beacon_core", col=col, parent=b_piv)
        # Внешний скруглённый синий поликарбонатный купол (высота верхушки 2.615 + 0.135 = 2.750 м!)
        bm = bmesh.new()
        n_seg = 28
        prof_b = [
            (0.110, -0.012),
            (0.110,  0.002),
            (0.108,  0.048),
            (0.100,  0.092),
            (0.082,  0.118),
            (0.050,  0.132),
            (0.002,  0.135),
        ]
        rings = []
        for r_p, z_p in prof_b:
            ring = []
            for k in range(n_seg):
                a = 2.0 * math.pi * k / n_seg
                ring.append(bm.verts.new((r_p * math.cos(a), r_p * math.sin(a) * 1.18, z_p)))
            rings.append(ring)
        for i in range(len(rings) - 1):
            for k in range(n_seg):
                k2 = (k + 1) % n_seg
                bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
        bm.faces.new(rings[-1])
        dome = create_mesh_object(f"BlueBeacon_{tag}_Dome", bm, mat_name="blue_beacon_lens",
                                  col=col, parent=b_piv, smooth=True, edge_split_deg=55.0)
        assign_planar_uv(dome.data, axis="Z")

    # Двойные хромированные пневмогорны Martinshorn (Presslufthorn) на кронштейнах перед альковом!
    for s, hlen, tag in [(-1, 0.30, "L_Low"), (1, 0.24, "R_High")]:
        hx = s * 0.285
        hy = 1.435
        hz = 2.225
        # Опорная стойка к крыше кабины и основанию алькова
        make_cylinder(f"AirHorn_{tag}_Pedestal", radius=0.014, depth=0.075, segments=12, axis="Z",
                      location=Vector((hx, hy - 0.06, hz - 0.025)) - lb_piv_w,
                      mat_name="trim_black_matte", col=col, parent=lb_piv)
        # Задняя компрессорная камера + хромированный раструб-рупор
        make_cylinder(f"AirHorn_{tag}_Driver", radius=0.024, depth=0.065, segments=16, axis="Y",
                      location=Vector((hx, hy - 0.095, hz)) - lb_piv_w,
                      mat_name="gloss_black", col=col, parent=lb_piv)
        make_cylinder(f"AirHorn_{tag}_Trumpet", radius=0.014, r_top=0.044, depth=hlen,
                      segments=24, axis="Y",
                      location=Vector((hx, hy - 0.06 + hlen * 0.5, hz)) - lb_piv_w,
                      mat_name="mirror_chrome", col=col, parent=lb_piv)
        make_cylinder(f"AirHorn_{tag}_InnerDark", radius=0.036, depth=0.022, segments=20, axis="Y",
                      location=Vector((hx, hy - 0.06 + hlen - 0.014, hz)) - lb_piv_w,
                      mat_name="gloss_black", col=col, parent=lb_piv)

    # Передние белые верхние габаритные огни, плотно встроенные в скулы алькова
    for s, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Alcove_FrontMarker_{tag}", size=(0.068, 0.042, 0.032),
                 location=Vector((s * 0.745, 1.385, 2.465)) - lb_piv_w, bevel=0.006,
                 mat_name="worklight_lens", col=col, parent=lb_piv)

    return lb_piv


def _build_rear_bumper_step_and_lights(col, root_parent):
    """Строит задний бампер, откидную алюминиевую ступень (Hecktrittstufe), фонари и задние синие маяки."""
    # 1. Задняя нижняя силовая юбка / бампер (Z = 0.34..0.64, Y = -2.84..-2.76)
    make_box("Rear_Bumper_Apron", size=(S.WIDTH_BOX, 0.095, 0.295),
             location=(0.0, S.Y_BOX_REAR + 0.042, 0.488), bevel=0.008,
             mat_name="paint_alpine_white", col=col, parent=root_parent)
    # Стальная силовая поперечина, жёстко связанная с лонжеронами рамы
    make_box("Rear_Bumper_ChassisBeam", size=(1.68, 0.095, 0.130),
             location=(0.0, S.Y_FRAME_REAR + 0.03, 0.435), bevel=0.006,
             mat_name="chassis_black", col=col, parent=root_parent)

    # 2. Задняя откидная алюминиевая рифлёная ступень (Hecktrittstufe, до Y = -2.925!)
    step_plate = make_box(
        "Rear_FoldingStep_Deck", size=(1.54, 0.145, 0.036),
        location=(0.0, S.Y_REAR_END + 0.0725, 0.378), bevel=0.005,
        mat_name="aluminum_step", col=col, parent=root_parent
    )
    assign_planar_uv(step_plate.data, axis="Z")
    # Жёлто-чёрная противоскользящая кромка ступени
    make_box("Rear_FoldingStep_EdgeStrip", size=(1.54, 0.016, 0.038),
             location=(0.0, S.Y_REAR_END + 0.008, 0.378), bevel=0.003,
             mat_name="grab_rail_yellow", col=col, parent=root_parent)
    # Мощные шарнирные кронштейны крепления ступени строго ПОД настилом (не рвут жёлтую кромку!)
    for sx, stag in [(-0.56, "L"), (-0.28, "CL"), (0.28, "CR"), (0.56, "R")]:
        make_box(f"Rear_FoldingStep_Bracket_{stag}", size=(0.034, 0.135, 0.056),
                 location=(sx, S.Y_BOX_REAR - 0.018, 0.344), bevel=0.004,
                 mat_name="forged_steel", col=col, parent=root_parent)
    # Угловые чёрные резиновые отбойники (Rammpuffer) слева и справа от ступени
    for s, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Rear_Bumperette_{tag}", size=(0.245, 0.115, 0.165),
                 location=(s * 0.945, S.Y_BOX_REAR - 0.035, 0.425), bevel=0.018,
                 mat_name="bumper_black_textured", col=col, parent=root_parent)

    # 3. Многосекционные задние фонари (красный габарит/стоп + янтарный поворот + белый задний ход!)
    for s, tag in [(-1, "L"), (1, "R")]:
        tx = s * 0.925
        tz = 0.568
        make_box(f"RearTaillight_{tag}_Bezel", size=(0.255, 0.032, 0.096),
                 location=(tx, S.Y_BOX_REAR - 0.012, tz), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=root_parent)
        # Внутренний хромированный отражатель за линзами
        make_box(f"RearTaillight_{tag}_Reflector", size=(0.232, 0.012, 0.072),
                 location=(tx, S.Y_BOX_REAR - 0.016, tz),
                 mat_name="mirror_chrome", col=col, parent=root_parent)
        # 3 секции: наружная красная, средняя янтарная, внутренняя белая (задний ход)
        chambers = [
            ("Red",   s * 0.075, 0.084, "taillight_red"),
            ("Amber", 0.0,       0.068, "taillight_amber"),
            ("Clear", -s * 0.072, 0.068, "taillight_clear"),
        ]
        for ctag, dx, cw, cmat in chambers:
            lens = make_box(f"RearTaillight_{tag}_{ctag}", size=(cw, 0.016, 0.074),
                            location=(tx + dx, S.Y_BOX_REAR - 0.026, tz), bevel=0.004,
                            mat_name=cmat, col=col, parent=root_parent)
            assign_planar_uv(lens.data, axis="Y")

    # 4. Задние верхние угловые синие проблесковые маяки (RearBeacon_L, RearBeacon_R) + прожекторы + камера
    for s, tag in [(-1, "L"), (1, "R")]:
        rx = s * 0.955
        rz = 2.535
        make_box(f"RearBeacon_{tag}_Pod", size=(0.215, 0.145, 0.135),
                 location=(rx, S.Y_BOX_REAR + 0.015, rz), bevel=0.018,
                 mat_name="paint_alpine_white", col=col, parent=root_parent)
        make_box(f"RearBeacon_{tag}_Core", size=(0.145, 0.045, 0.068),
                 location=(rx + s * 0.015, S.Y_BOX_REAR - 0.042, rz), bevel=0.008,
                 mat_name="blue_beacon_core", col=col, parent=root_parent)
        rb_lens = make_box(f"RearBeacon_{tag}_Lens", size=(0.175, 0.056, 0.092),
                           location=(rx + s * 0.018, S.Y_BOX_REAR - 0.052, rz), bevel=0.012,
                           mat_name="blue_beacon_lens", col=col, parent=root_parent)
        assign_planar_uv(rb_lens.data, axis="Y")
        # Верхний красный угловой габарит (Umrissleuchte)
        make_box(f"Rear_CornerMarker_{tag}", size=(0.048, 0.036, 0.036),
                 location=(s * (S.HALF_W_BOX - 0.02), S.Y_BOX_REAR - 0.012, 2.615), bevel=0.005,
                 mat_name="marker_red", col=col, parent=root_parent)

    # Два белых задних рабочих прожектора освещения зоны погрузки + камера заднего вида по центру
    for s, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Rear_WorkLight_{tag}_Housing", size=(0.125, 0.048, 0.065),
                 location=(s * 0.62, S.Y_BOX_REAR - 0.018, 2.585), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=root_parent)
        make_box(f"Rear_WorkLight_{tag}_Lens", size=(0.105, 0.014, 0.048),
                 location=(s * 0.62, S.Y_BOX_REAR - 0.042, 2.585), bevel=0.003,
                 mat_name="worklight_lens", col=col, parent=root_parent)
    make_box("Rear_BackupCamera_Hood", size=(0.088, 0.065, 0.058),
             location=(0.0, S.Y_BOX_REAR - 0.025, 2.595), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("Rear_BackupCamera_Lens", radius=0.015, depth=0.018, segments=14, axis="Y",
                  location=(0.0, S.Y_BOX_REAR - 0.054, 2.592),
                  mat_name="gloss_black", col=col, parent=root_parent)


def build_koffer_box(root_parent):
    """
    Собирает весь модульный кузов Kofferaufbau, альковый блок Lightbar, задние двери
    RearDoor_L/RearDoor_R, правую боковую дверь SideDoor_R и заднюю ступень.
    Возвращает словарь пивотов {"RearDoor_L", "RearDoor_R", "SideDoor_R", "Lightbar"}.
    """
    col = get_or_create_collection("03_Koffer_Superstructure")

    box_len = S.Y_BOX_FRONT - S.Y_BOX_REAR  # 3.310
    y_mid   = 0.5 * (S.Y_BOX_FRONT + S.Y_BOX_REAR)

    # 1. Подрамник кузова (связывает лонжероны рамы шасси Z=0.505 с полом фургона Z=0.560!)
    for sx, stag in [(-1, "L"), (1, "R")]:
        make_box(f"Koffer_Subframe_Long_{stag}", size=(0.085, box_len - 0.08, 0.068),
                 location=(sx * S.FRAME_HALF_X, y_mid, 0.532), bevel=0.004,
                 mat_name="chassis_black", col=col, parent=root_parent)
    for iy, cy in enumerate([0.40, -0.25, -0.95, -1.60, -2.22, -2.78]):
        w_out = 1.24 if abs(cy - S.Y_REAR_AXLE) < 0.45 else 2.04
        make_box(f"Koffer_Subframe_Cross_{iy}", size=(w_out, 0.072, 0.068),
                 location=(0.0, cy, 0.532), bevel=0.004,
                 mat_name="chassis_black", col=col, parent=root_parent)

    # 2. Изотермическая сэндвич-плита пола (Z = 0.560..0.640) + медицинское покрытие сверху
    make_box("Koffer_Floor_Core", size=(S.WIDTH_BOX - 0.02, box_len, 0.076),
             location=(0.0, y_mid, 0.600), bevel=0.004,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_box("Koffer_Floor_MedicalPVC", size=(S.X_INT_HALF * 2.0, S.Y_INT_FRONT - S.Y_INT_REAR, 0.012),
             location=(0.0, 0.5 * (S.Y_INT_FRONT + S.Y_INT_REAR), S.Z_BOX_FLOOR_T - 0.004),
             mat_name="med_floor_pvc", col=col, parent=root_parent)
    # Алюминиевый рифлёный порог в проёме задних дверей
    make_box("Koffer_RearPortal_Threshold", size=(S.REAR_PORTAL_HW * 2.0, 0.095, 0.016),
             location=(0.0, S.Y_BOX_REAR + 0.048, S.Z_BOX_FLOOR_T - 0.002), bevel=0.003,
             mat_name="brushed_stainless", col=col, parent=root_parent)
    # Входная ступенька с подсветкой внутри правой боковой двери пациента
    make_box("Koffer_SideEntry_StepWell", size=(0.30, S.SIDE_DOOR_Y_F - S.SIDE_DOOR_Y_R, 0.215),
             location=(S.HALF_W_BOX - 0.16, 0.5 * (S.SIDE_DOOR_Y_F + S.SIDE_DOOR_Y_R), 0.525),
             bevel=0.004, mat_name="chassis_black", col=col, parent=root_parent)
    step_s = make_box("Koffer_SideEntry_AlumTread", size=(0.24, S.SIDE_DOOR_Y_F - S.SIDE_DOOR_Y_R - 0.04, 0.016),
                      location=(S.HALF_W_BOX - 0.14, 0.5 * (S.SIDE_DOOR_Y_F + S.SIDE_DOOR_Y_R), 0.430),
                      bevel=0.003, mat_name="aluminum_step", col=col, parent=root_parent)
    assign_planar_uv(step_s.data, axis="Z")

    # 3. Левая сплошная стена модуля (-X) с высокой чёткостью ливреи RETTUNGSDIENST 112
    z_w0, z_w1 = 0.620, S.Z_BOX_ROOF_EDG
    make_box("Koffer_Wall_Left_Core", size=(S.BOX_WALL_T, box_len, z_w1 - z_w0),
             location=(-S.HALF_W_BOX + S.BOX_WALL_T * 0.5, y_mid, 0.5 * (z_w0 + z_w1)),
             mat_name="med_wall_white", col=col, parent=root_parent)
    lx = -S.HALF_W_BOX - 0.0018
    left_liv = _make_panel_quad(
        "Koffer_Wall_Left_Livery",
        (lx, S.Y_BOX_REAR,  z_w0),
        (lx, S.Y_BOX_REAR,  z_w1),
        (lx, S.Y_BOX_FRONT, z_w1),
        (lx, S.Y_BOX_FRONT, z_w0),
        mat_name="livery_side_left", col=col, parent=root_parent
    )
    # Левый борт (-X): взгляд снаружи -> слева направо идёт +Y -> -Y -> flip_u = True!
    _assign_world_box_uv(left_liv.data, axis="X", u_min=S.Y_BOX_REAR, u_max=S.Y_BOX_FRONT,
                         v_min=z_w0, v_max=z_w1, flip_u=True, flip_v=False)

    # 4. Правая стена модуля (+X) с проёмом боковой двери (Y = -0.62..+0.26, Z = 0.42..2.40)
    r_segs = [
        ("Rear",  S.Y_BOX_REAR,    S.SIDE_DOOR_Y_R, z_w0,             z_w1),
        ("Front", S.SIDE_DOOR_Y_F, S.Y_BOX_FRONT,   z_w0,             z_w1),
        ("Top",   S.SIDE_DOOR_Y_R, S.SIDE_DOOR_Y_F, S.Z_SIDE_DOOR_T,  z_w1),
    ]
    rx = S.HALF_W_BOX + 0.0018
    for stag, ry0, ry1, rz0, rz1 in r_segs:
        make_box(f"Koffer_Wall_Right_{stag}_Core", size=(S.BOX_WALL_T, ry1 - ry0, rz1 - rz0),
                 location=(S.HALF_W_BOX - S.BOX_WALL_T * 0.5, 0.5 * (ry0 + ry1), 0.5 * (rz0 + rz1)),
                 mat_name="med_wall_white", col=col, parent=root_parent)
        rp = _make_panel_quad(
            f"Koffer_Wall_Right_{stag}_Livery",
            (rx, ry0, rz0),
            (rx, ry1, rz0),
            (rx, ry1, rz1),
            (rx, ry0, rz1),
            mat_name="livery_side_right", col=col, parent=root_parent
        )
        # Правый борт (+X): взгляд снаружи -> слева направо идёт -Y -> +Y -> flip_u = False!
        _assign_world_box_uv(rp.data, axis="X", u_min=S.Y_BOX_REAR, u_max=S.Y_BOX_FRONT,
                             v_min=z_w0, v_max=z_w1, flip_u=False, flip_v=False)

    # 5. Передняя стенка модуля (Y = +0.405..+0.470) с проёмным окном связи в кабину + гофра Faltenbalg!
    make_box("Koffer_FrontWall_Low", size=(S.WIDTH_BOX, S.BOX_WALL_T, 1.38 - 0.56),
             location=(0.0, S.Y_BOX_FRONT - S.BOX_WALL_T * 0.5, 0.5 * (0.56 + 1.38)),
             mat_name="paint_alpine_white", col=col, parent=root_parent)
    make_box("Koffer_FrontWall_High", size=(S.WIDTH_BOX, S.BOX_WALL_T, z_w1 - 1.88),
             location=(0.0, S.Y_BOX_FRONT - S.BOX_WALL_T * 0.5, 0.5 * (1.88 + z_w1)),
             mat_name="paint_alpine_white", col=col, parent=root_parent)
    for s, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Koffer_FrontWall_Side_{tag}", size=(S.HALF_W_BOX - 0.34, S.BOX_WALL_T, 0.52),
                 location=(s * 0.5 * (0.34 + S.HALF_W_BOX), S.Y_BOX_FRONT - S.BOX_WALL_T * 0.5, 1.63),
                 mat_name="paint_alpine_white", col=col, parent=root_parent)
    # Внутренняя отделка передней перегородки салона
    make_box("Koffer_FrontWall_IntLow", size=(S.X_INT_HALF * 2.0, 0.012, 1.38 - S.Z_BOX_FLOOR_T),
             location=(0.0, S.Y_INT_FRONT - 0.005, 0.5 * (S.Z_BOX_FLOOR_T + 1.38)),
             mat_name="med_wall_white", col=col, parent=root_parent)
    # Резиновая гармошка-уплотнитель (Faltenbalg) между кабиной (0.52) и модулем (0.47)!
    for s, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Koffer_Cab_Bellows_Side_{tag}", size=(0.068, 0.072, 1.64),
                 location=(s * 0.90, 0.495, 1.36), bevel=0.012,
                 mat_name="rubber_black", col=col, parent=root_parent)
    make_box("Koffer_Cab_Bellows_Top", size=(1.76, 0.072, 0.068),
             location=(0.0, 0.495, 2.18), bevel=0.012,
             mat_name="rubber_black", col=col, parent=root_parent)
    make_box("Koffer_Cab_Bellows_Bot", size=(1.82, 0.072, 0.068),
             location=(0.0, 0.495, 0.55), bevel=0.012,
             mat_name="rubber_black", col=col, parent=root_parent)

    # 6. Задний портал модуля (угловые стойки с шевронами DIN 30710 + верхняя балка RETTUNGSDIENST 112)
    for s, tag, cmat in [(-1, "L", "rear_chevron_L"), (1, "R", "rear_chevron_R")]:
        pw = S.HALF_W_BOX - S.REAR_PORTAL_HW  # 0.290
        pxc = s * (S.REAR_PORTAL_HW + pw * 0.5)
        make_box(f"Koffer_RearPillar_{tag}_Core", size=(pw, S.BOX_WALL_T, z_w1 - S.Z_REAR_PORTAL_B),
                 location=(pxc, S.Y_BOX_REAR + S.BOX_WALL_T * 0.5, 0.5 * (S.Z_REAR_PORTAL_B + z_w1)),
                 mat_name="med_wall_white", col=col, parent=root_parent)
        # Лицевой щиток угловой стойки с диагональным красно-белым шевроном!
        x_a = pxc - pw * 0.5
        x_b = pxc + pw * 0.5
        py_c = S.Y_BOX_REAR - 0.0022
        cp = _make_panel_quad(
            f"Koffer_RearPillar_{tag}_Chevron",
            (x_a, py_c, S.Z_REAR_PORTAL_B),
            (x_a, py_c, z_w1 - 0.14),
            (x_b, py_c, z_w1 - 0.14),
            (x_b, py_c, S.Z_REAR_PORTAL_B),
            mat_name=cmat, col=col, parent=root_parent
        )
        _assign_world_box_uv(cp.data, axis="Y", u_min=x_a, u_max=x_b,
                             v_min=S.Z_REAR_PORTAL_B, v_max=z_w1 - 0.14, flip_u=False, flip_v=False)
        # Верхняя белая секция над шевроном (под угловым синим маяком)
        make_box(f"Koffer_RearPillar_{tag}_TopWhite", size=(pw, 0.008, 0.145),
                 location=(pxc, S.Y_BOX_REAR - 0.002, z_w1 - 0.070),
                 mat_name="paint_alpine_white", col=col, parent=root_parent)

    # Верхняя задняя перемычка над дверями с надписью RETTUNGSDIENST 112
    make_box("Koffer_RearHeader_Core", size=(S.REAR_PORTAL_HW * 2.0 + 0.02, S.BOX_WALL_T, z_w1 - S.Z_REAR_PORTAL_T),
             location=(0.0, S.Y_BOX_REAR + S.BOX_WALL_T * 0.5, 0.5 * (S.Z_REAR_PORTAL_T + z_w1)),
             mat_name="paint_alpine_white", col=col, parent=root_parent)
    hdr_p = _make_panel_quad(
        "Koffer_RearHeader_TextPanel",
        (-S.REAR_PORTAL_HW, S.Y_BOX_REAR - 0.0025, S.Z_REAR_PORTAL_T + 0.004),
        (-S.REAR_PORTAL_HW, S.Y_BOX_REAR - 0.0025, z_w1 - 0.006),
        ( S.REAR_PORTAL_HW, S.Y_BOX_REAR - 0.0025, z_w1 - 0.006),
        ( S.REAR_PORTAL_HW, S.Y_BOX_REAR - 0.0025, S.Z_REAR_PORTAL_T + 0.004),
        mat_name="rear_header_livery", col=col, parent=root_parent
    )
    _assign_world_box_uv(hdr_p.data, axis="Y", u_min=-S.REAR_PORTAL_HW, u_max=S.REAR_PORTAL_HW,
                         v_min=S.Z_REAR_PORTAL_T + 0.004, v_max=z_w1 - 0.006, flip_u=False, flip_v=False)

    # 7. Крыша модуля Kofferaufbau (слегка выпуклая) + потолок салона + угловые алюминиевые профили
    r_grid = []
    for iy in range(14):
        y = S.Y_BOX_REAR + box_len * (iy / 13.0)
        row = []
        for ix in range(14):
            fx = -1.0 + 2.0 * (ix / 13.0)
            x = fx * S.HALF_W_BOX
            z = S.Z_BOX_ROOF_EDG + (S.Z_BOX_ROOF_TOP - S.Z_BOX_ROOF_EDG) * (1.0 - fx * fx)
            row.append(Vector((x, y, z)))
        r_grid.append(row)
    roof_obj = create_mesh_object("Koffer_Roof_OuterSkin", build_grid_bmesh(r_grid),
                                  mat_name="paint_alpine_white", col=col, parent=root_parent,
                                  smooth=True, edge_split_deg=35.0)
    add_solidify(roof_obj, thickness=0.068, offset=-1.0)
    # Чистый белый медицинский потолок салона на Z = 2.550
    make_box("Koffer_Ceiling_MedicalLiner", size=(S.X_INT_HALF * 2.0, S.Y_INT_FRONT - S.Y_INT_REAR, 0.024),
             location=(0.0, 0.5 * (S.Y_INT_FRONT + S.Y_INT_REAR), S.Z_BOX_CEIL + 0.012),
             mat_name="med_wall_white", col=col, parent=root_parent)

    # Экструдированные угловые профили модуля (4 вертикальных + 2 верхних продольных + 2 поперечных)
    for sx, xtag in [(-1, "L"), (1, "R")]:
        for sy, ytag, py in [(1, "F", S.Y_BOX_FRONT), (-1, "R", S.Y_BOX_REAR)]:
            make_cylinder(f"Koffer_CornerProfile_{xtag}{ytag}", radius=0.032, depth=S.Z_BOX_ROOF_EDG - S.Z_BOX_SKIRT,
                          segments=12, axis="Z",
                          location=(sx * (S.HALF_W_BOX - 0.014), py - sy * 0.014, 0.5 * (S.Z_BOX_SKIRT + S.Z_BOX_ROOF_EDG)),
                          mat_name="paint_koffer_edge_white", col=col, parent=root_parent)
        make_cylinder(f"Koffer_RoofEdgeProfile_{xtag}", radius=0.032, depth=box_len + 0.02,
                      segments=12, axis="Y",
                      location=(sx * (S.HALF_W_BOX - 0.014), y_mid, S.Z_BOX_ROOF_EDG - 0.008),
                      mat_name="paint_koffer_edge_white", col=col, parent=root_parent)
    make_cylinder("Koffer_RearRoofEdgeProfile", radius=0.030, depth=S.WIDTH_BOX - 0.02,
                  segments=12, axis="X", location=(0.0, S.Y_BOX_REAR + 0.014, S.Z_BOX_ROOF_EDG - 0.008),
                  mat_name="paint_koffer_edge_white", col=col, parent=root_parent)

    # 8. Низкопрофильный кондиционер/вентиляция крыши + радиоантенны BOS + розетка Rettbox + боковые прожекторы
    make_box("Koffer_Roof_AC_Pod", size=(0.86, 1.04, 0.095),
             location=(0.0, -1.08, S.Z_BOX_ROOF_TOP + 0.035), bevel=0.028,
             mat_name="paint_alpine_white", col=col, parent=root_parent)
    make_box("Koffer_Roof_AC_VentGrille", size=(0.68, 0.24, 0.035),
             location=(0.0, -1.56, S.Z_BOX_ROOF_TOP + 0.035), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    # 2 низкопрофильные крышные антенны радиосвязи BOS 4m / 2m (вписываются в габарит 2.75 м!)
    for ax, ay, ah, atag in [(-0.34, -0.22, 0.125, "4m"), (0.34, -2.25, 0.110, "2m")]:
        z_r = S.Z_BOX_ROOF_EDG + (S.Z_BOX_ROOF_TOP - S.Z_BOX_ROOF_EDG) * (1.0 - (ax / S.HALF_W_BOX) ** 2)
        make_cylinder(f"Roof_BOS_AntennaBase_{atag}", radius=0.024, depth=0.032, segments=12, axis="Z",
                      location=(ax, ay, z_r + 0.008), mat_name="trim_black_matte", col=col, parent=root_parent)
        make_tube_along_points(
            f"Roof_BOS_AntennaWhip_{atag}",
            [Vector((ax, ay, z_r + 0.012)), Vector((ax, ay - 0.14, z_r + ah))],
            radius=0.0045, segments=8, samples=4, mat_name="gloss_black", col=col, parent=root_parent
        )

    # Фирменная жёлтая розетка внешнего питания 230В Rettbox-Air на левом переднем углу модуля!
    make_box("Koffer_Rettbox_Housing", size=(0.045, 0.125, 0.145),
             location=(-S.HALF_W_BOX - 0.015, 0.31, 0.94), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Koffer_Rettbox_YellowFlap", size=(0.024, 0.095, 0.115),
             location=(-S.HALF_W_BOX - 0.032, 0.31, 0.94), bevel=0.006,
             mat_name="rettbox_yellow", col=col, parent=root_parent)

    # Боковые верхние фонари освещения места происшествия (Umfeldbeleuchtung, 2 шт. на борт)
    for s, tag in [(-1, "L"), (1, "R")]:
        for wy_i, wy in enumerate([-0.15, -2.05]):
            make_box(f"Side_SceneLight_{tag}_{wy_i}_Body", size=(0.042, 0.24, 0.068),
                     location=(s * (S.HALF_W_BOX + 0.012), wy, 2.485), bevel=0.008,
                     mat_name="paint_alpine_white", col=col, parent=root_parent)
            make_box(f"Side_SceneLight_{tag}_{wy_i}_Lens", size=(0.016, 0.20, 0.044),
                     location=(s * (S.HALF_W_BOX + 0.028), wy, 2.480),
                     rotation=(0.0, s * math.radians(18.0), 0.0), bevel=0.003,
                     mat_name="worklight_lens", col=col, parent=root_parent)

    # 9. Нижние юбки с вырезами задних арок, расширителями и люками
    _build_lower_skirt_with_rear_arch(-1, col, root_parent)
    _build_lower_skirt_with_rear_arch( 1, col, root_parent)

    # 10. Аэродинамический альков и люстра Lightbar (BlueBeacon_L, BlueBeacon_R, Martinshorn)
    lb_piv = _build_aerodynamic_alcove_and_lightbar(col, root_parent)

    # 11. Задний бампер, откидная алюминиевая ступень, задние фонари и угловые синие маяки
    _build_rear_bumper_step_and_lights(col, root_parent)

    # 12. Открывающиеся двери: RearDoor_L, RearDoor_R, SideDoor_R
    rd_l = _build_rear_door(-1, col, root_parent)
    rd_r = _build_rear_door( 1, col, root_parent)
    sd_r = _build_side_door_right(col, root_parent)

    return {
        "RearDoor_L": rd_l,
        "RearDoor_R": rd_r,
        "SideDoor_R": sd_r,
        "Lightbar":   lb_piv,
    }
