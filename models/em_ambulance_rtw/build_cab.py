# -*- coding: utf-8 -*-
"""
Построение передней кабины немецкого автомобиля скорой помощи Koffer-RTW
(класс Mercedes-Benz Sprinter W903 / VW LT2, конец 1990-х гг.):
- Параметрическая оболочка кабины (альпийский белый #F2F3EF + сигнально-красная полоса #E8321E);
- Открывающиеся двери водителя и пассажира (Door_FL, Door_FR) с дверными картами,
  окнами, ручками, петлями и выносными широкими зеркалами для 2.15-метрового модуля;
- Открывающийся капот (Hood) с внутренним усилителем, петлями и деколью RETTUNGSDIENST 112;
- Массивный текстурированный чёрный передний бампер с ПТФ, ступеньками и номером K RD 112;
- Решётка радиатора с двумя синими фронтальными стробоскопами (FrontFlasher_L / R);
- Прозрачные многосекционные фары головного света с отражателями, лампами и поворотниками;
- Лобовое стекло с уплотнителем, жабо, стеклоочистители и задняя перегородка с окном.
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, assign_planar_uv, add_solidify, interp1d_smooth,
)


def cab_half_w(y, z):
    """Гладкая полуширина наружной поверхности кабины по координатам Y и Z."""
    # Продольное сужение носа к фарам и бамперу
    ys = [0.48, 1.48, 1.95, 2.45, 2.75, 2.86, 2.93]
    ws = [0.960, 0.960, 0.954, 0.932, 0.892, 0.855, 0.810]
    w_base = interp1d_smooth(ys, ws, y)

    # Поперечный профиль по высоте Z (бочкообразность борта + наклон стёкол внутрь)
    if z < S.Z_CAB_BELT:
        # От порога 0.34 до пояса 1.24
        u = max(0.0, min(1.0, (z - S.Z_CAB_SILL) / (S.Z_CAB_BELT - S.Z_CAB_SILL)))
        # Наибольшая ширина в зоне 0.65..0.90, лёгкий поджим к порогу
        tumble = -0.036 * ((1.0 - u) ** 2) + 0.008 * math.sin(u * math.pi)
        return w_base + tumble
    else:
        # Остекление от пояса 1.24 до кромки крыши 2.155
        u = max(0.0, min(1.0, (z - S.Z_CAB_BELT) / (S.Z_CAB_ROOF_EDG - S.Z_CAB_BELT)))
        return w_base - 0.125 * (u ** 1.15)


def hood_z_profile(y, x=0.0):
    """Высота наружной поверхности наклонного капота/крыльев по Y и X."""
    ys = [S.Y_COWL, 2.35, 2.65, S.Y_HOOD_FRONT, S.Y_GRILLE_FACE]
    zs = [S.Z_COWL_TOP, 1.255, 1.148, S.Z_HOOD_FRONT, 1.045]
    z0 = interp1d_smooth(ys, zs, y)
    # Мягкая поперечная выпуклость капота
    u_x = min(1.0, abs(x) / 0.92)
    crown = 0.032 * (1.0 - u_x * u_x)
    # Боковые выштамповки капота (классический Sprinter/van)
    crease = 0.008 * math.exp(-((abs(x) - 0.52) / 0.08) ** 2)
    return z0 + crown + crease


def a_pillar_y(z):
    """Продольная координата переднего края стойки A / лобового стекла."""
    u = max(0.0, min(1.0, (z - S.Z_COWL_TOP) / (S.Z_CAB_ROOF_EDG - S.Z_COWL_TOP)))
    return S.Y_A_PILLAR_BOT * (1.0 - u) + S.Y_A_PILLAR_TOP * u


def _build_fender_with_arch(side, col, parent):
    """Строит переднее крыло с круглой колёсной аркой, чёрным расширителем и подкрылком."""
    s = side
    tag = "L" if s < 0 else "R"
    objs = []

    y_f = S.Y_GRILLE_FACE - 0.005
    y_r = S.Y_DOOR_FRONT + 0.002
    ny = 30
    nz = 12
    grid = []
    for iy in range(ny):
        fy = iy / (ny - 1)
        y = y_r * (1.0 - fy) + y_f * fy
        # Верхняя граница крыла следует профилю капота
        z_top = hood_z_profile(y, 0.88)
        if y < S.Y_COWL:
            # Переход к основанию стойки A и поясу двери
            u_c = (S.Y_COWL - y) / max(S.Y_COWL - y_r, 0.01)
            z_top = z_top * (1.0 - u_c) + S.Z_CAB_BELT * u_c

        # Нижняя граница вырезана по дуге передней колёсной арки!
        dy = y - S.Y_FRONT_AXLE
        r_arch = S.ARCH_RADIUS_F
        if abs(dy) < r_arch - 0.004:
            z_bot = S.TIRE_RADIUS + math.sqrt(max(0.0, r_arch * r_arch - dy * dy))
        else:
            z_bot = S.Z_BUMPER_TOP - 0.015 if y > S.Y_FRONT_AXLE else S.Z_CAB_SILL

        col_pts = []
        for iz in range(nz):
            fz = iz / (nz - 1)
            z = z_bot * (1.0 - fz) + z_top * fz
            x = s * cab_half_w(y, z)
            col_pts.append(Vector((x, y, z)))
        grid.append(col_pts)

    fender = create_mesh_object(
        f"Cab_Fender_{tag}",
        build_grid_bmesh(grid, flange_depth=0.028, flange_dir=Vector((-s, 0.0, 0.0))),
        mat_name="paint_alpine_white", col=col, parent=parent, smooth=True, edge_split_deg=38.0
    )
    add_solidify(fender, thickness=0.005, offset=-1.0)
    objs.append(fender)

    # Сигнально-красная поясная полоса на крыле (плавно стыкуется по высоте Z=0.86..1.205 с дверью!)
    sgrid = []
    for iy in range(18):
        fy = iy / 17.0
        y = (y_r + 0.002) * (1.0 - fy) + (y_f - 0.015) * fy
        dy = y - S.Y_FRONT_AXLE
        z_arch = (S.TIRE_RADIUS + math.sqrt(max(0.0, (r_arch + 0.026) ** 2 - dy * dy))) if abs(dy) < r_arch + 0.022 else 0.72
        z0 = max(0.860, z_arch)
        # Верх полосы у двери 1.205, плавно опускается к верхнему краю поворотника 1.015
        z1_target = 1.205 * (1.0 - fy) + 1.015 * fy
        z1 = min(z1_target, hood_z_profile(y, 0.88) - 0.028)
        if z1 <= z0 + 0.025:
            z0 = z1 - 0.025
        row = []
        for iz in range(4):
            z = z0 + (z1 - z0) * (iz / 3.0)
            x = s * (cab_half_w(y, z) + 0.0028)
            row.append(Vector((x, y, z)))
        sgrid.append(row)
    stripe = create_mesh_object(
        f"Cab_Fender_RedStripe_{tag}", build_grid_bmesh(sgrid),
        mat_name="paint_signal_red", col=col, parent=parent, smooth=True, edge_split_deg=35.0
    )
    add_solidify(stripe, thickness=0.004, offset=-1.0)
    objs.append(stripe)

    # Чёрный текстурированный расширитель колёсной арки
    arc_pts = []
    n_arc = 24
    for k in range(n_arc):
        a = math.radians(-12.0 + (204.0 * k / (n_arc - 1)))
        ay = S.Y_FRONT_AXLE + (r_arch + 0.008) * math.cos(a)
        az = S.TIRE_RADIUS + (r_arch + 0.008) * math.sin(a)
        if az < S.Z_CAB_SILL:
            az = S.Z_CAB_SILL
        ax = s * (cab_half_w(ay, az) + 0.010)
        arc_pts.append(Vector((ax, ay, az)))
    objs.append(make_tube_along_points(
        f"Cab_WheelArch_Flare_{tag}", arc_pts, radius=0.017, segments=10, samples=26,
        mat_name="bumper_black_textured", col=col, parent=parent
    ))

    # Глухой внутренний подкрылок (арка герметично закрыта со стороны мотора и кабины!)
    wh_grid = []
    for k in range(20):
        a = math.radians(-8.0 + (196.0 * k / 19.0))
        ay = S.Y_FRONT_AXLE + (r_arch - 0.005) * math.cos(a)
        az = max(S.Z_CAB_SILL + 0.02, S.TIRE_RADIUS + (r_arch - 0.005) * math.sin(a))
        x_out = s * (cab_half_w(ay, az) - 0.012)
        x_in = s * (S.FRAME_HALF_X + 0.030)
        wh_grid.append([Vector((x_in, ay, az)), Vector((x_out, ay, az))])
    wh = create_mesh_object(
        f"Cab_Wheelhouse_Liner_{tag}", build_grid_bmesh(wh_grid),
        mat_name="chassis_black", col=col, parent=parent, smooth=True, edge_split_deg=45.0
    )
    add_solidify(wh, thickness=0.008, offset=1.0)
    objs.append(wh)

    # Брызговик за передним колесом
    objs.append(make_box(
        f"Cab_Mudflap_F_{tag}", size=(0.24, 0.014, 0.24),
        location=(s * 0.82, S.Y_DOOR_FRONT + 0.032, 0.255),
        bevel=0.004, mat_name="rubber_black", col=col, parent=parent
    ))
    return objs


def _build_cab_door(side, col, root_parent):
    """Строит открывающуюся переднюю дверь кабины (Door_FL или Door_FR) с окном, картой и зеркалом."""
    s = side
    tag = "FL" if s < 0 else "FR"
    piv_world = Vector(S.PIVOT_DOOR_FL if s < 0 else S.PIVOT_DOOR_FR)
    piv = make_empty(f"Door_{tag}", location=piv_world, col=col, parent=root_parent, size=0.04)

    y_f = S.Y_DOOR_FRONT - S.PANEL_GAP
    y_r = S.Y_CAB_REAR + 0.020
    z_bot = S.Z_CAB_SILL + 0.014
    z_belt = S.Z_CAB_BELT

    # 1. Нижняя металлическая панель двери (в локальных координатах пивота!)
    ny, nz = 18, 12
    grid = []
    for iy in range(ny):
        y = y_r + (y_f - y_r) * (iy / (ny - 1))
        row = []
        for iz in range(nz):
            z = z_bot + (z_belt - z_bot) * (iz / (nz - 1))
            x = s * cab_half_w(y, z)
            row.append(Vector((x, y, z)) - piv_world)
        grid.append(row)
    skin = create_mesh_object(
        f"Door_{tag}_OuterSkin",
        build_grid_bmesh(grid, flange_depth=0.055, flange_dir=Vector((-s, 0.0, 0.0))),
        mat_name="paint_alpine_white", col=col, parent=piv, smooth=True, edge_split_deg=35.0
    )
    add_solidify(skin, thickness=0.005, offset=-1.0)

    # Внутренняя стенка двери + дверная карта (плотно смыкается с фланцем!)
    inner_grid = []
    for iy in range(10):
        y = (y_r + 0.025) + ((y_f - 0.025) - (y_r + 0.025)) * (iy / 9.0)
        row = []
        for iz in range(8):
            z = (z_bot + 0.035) + ((z_belt - 0.020) - (z_bot + 0.035)) * (iz / 7.0)
            x = s * (cab_half_w(y, z) - 0.052)
            row.append(Vector((x, y, z)) - piv_world)
        inner_grid.append(row)
    card = create_mesh_object(
        f"Door_{tag}_InnerCard", build_grid_bmesh(inner_grid),
        mat_name="cab_grey_plastic", col=col, parent=piv, smooth=True, edge_split_deg=35.0
    )
    add_solidify(card, thickness=0.018, offset=1.0)

    # Подлокотник, карман карты и динамик на внутренней карте двери
    y_mid = 0.5 * (y_f + y_r)
    x_in_arm = s * (cab_half_w(y_mid, 0.96) - 0.078)
    make_box(f"Door_{tag}_Armrest", size=(0.068, 0.44, 0.062),
             location=Vector((x_in_arm, y_mid - 0.06, 0.94)) - piv_world,
             bevel=0.012, mat_name="dash_dark_grey", col=col, parent=piv)
    make_box(f"Door_{tag}_MapPocket", size=(0.048, 0.58, 0.14),
             location=Vector((x_in_arm + s * 0.012, y_mid + 0.02, 0.58)) - piv_world,
             bevel=0.008, mat_name="dash_dark_grey", col=col, parent=piv)
    make_cylinder(f"Door_{tag}_SpeakerGrille", radius=0.072, depth=0.016, segments=20, axis="X",
                  location=Vector((x_in_arm + s * 0.022, y_f - 0.18, 0.62)) - piv_world,
                  mat_name="trim_black_matte", col=col, parent=piv)
    make_box(f"Door_{tag}_InnerHandle", size=(0.028, 0.11, 0.032),
             location=Vector((x_in_arm + s * 0.016, y_f - 0.24, 1.07)) - piv_world,
             bevel=0.005, mat_name="chrome", col=col, parent=piv)

    # 2. Сигнально-красная полоса #E8321E на наружной панели двери (Z = 0.86..1.20)
    rgrid = []
    for iy in range(12):
        y = (y_r + 0.004) + ((y_f - 0.004) - (y_r + 0.004)) * (iy / 11.0)
        row = []
        for iz in range(5):
            z = 0.860 + (1.205 - 0.860) * (iz / 4.0)
            x = s * (cab_half_w(y, z) + 0.0025)
            row.append(Vector((x, y, z)) - piv_world)
        rgrid.append(row)
    rstripe = create_mesh_object(
        f"Door_{tag}_RedStripe", build_grid_bmesh(rgrid),
        mat_name="paint_signal_red", col=col, parent=piv, smooth=True, edge_split_deg=35.0
    )
    add_solidify(rstripe, thickness=0.004, offset=-1.0)

    # Нижний защитный чёрный молдинг двери
    mgrid = []
    for iy in range(10):
        y = (y_r + 0.010) + ((y_f - 0.010) - (y_r + 0.010)) * (iy / 9.0)
        row = []
        for iz in range(3):
            z = 0.460 + (0.560 - 0.460) * (iz / 2.0)
            x = s * (cab_half_w(y, z) + 0.007)
            row.append(Vector((x, y, z)) - piv_world)
        mgrid.append(row)
    molding = create_mesh_object(
        f"Door_{tag}_RubStrip", build_grid_bmesh(mgrid),
        mat_name="bumper_black_textured", col=col, parent=piv, smooth=True, edge_split_deg=35.0
    )
    add_solidify(molding, thickness=0.010, offset=-1.0)

    # 3. Верхняя рамка окна двери (повторяет наклон передней стойки A!)
    def _pt_win(y_val, z_val, dx=0.0):
        return Vector((s * (cab_half_w(y_val, z_val) + dx), y_val, z_val)) - piv_world

    # Периметр рамки: передний наклонный сегмент, верхний, задний вертикальный, нижний уплотнитель
    z_top_d = S.Z_CAB_ROOF_EDG - 0.018
    y_top_f = a_pillar_y(z_top_d) - 0.045
    y_bot_f = y_f - 0.025
    frame_loop = [
        _pt_win(y_bot_f, z_belt),
        _pt_win(y_bot_f + 0.05, z_belt + 0.28),
        _pt_win(y_top_f + 0.08, z_top_d - 0.25),
        _pt_win(y_top_f, z_top_d),
        _pt_win(y_r + 0.018, z_top_d),
        _pt_win(y_r + 0.018, z_belt),
    ]
    # Строим секции рамки
    for idx_s, (p0, p1) in enumerate(zip(frame_loop[:-1], frame_loop[1:])):
        make_tube_along_points(
            f"Door_{tag}_WinFrame_{idx_s}", [p0, p1], radius=0.022, segments=10, samples=6,
            mat_name="paint_alpine_white", col=col, parent=piv
        )
    # Нижний чёрный уплотнитель окна (бархотка)
    make_tube_along_points(
        f"Door_{tag}_BeltSeal", [_pt_win(y_bot_f, z_belt + 0.008), _pt_win(y_r + 0.018, z_belt + 0.008)],
        radius=0.015, segments=8, samples=6, mat_name="rubber_black", col=col, parent=piv
    )

    # Боковое стекло двери (слегка утоплено внутрь рамки, без просветов!)
    wgrid = []
    for iz in range(8):
        fz = iz / 7.0
        z = (z_belt + 0.012) + ((z_top_d - 0.014) - (z_belt + 0.012)) * fz
        # Передний край стекла вдоль наклона рамки
        yf_z = (y_bot_f - 0.010) * (1.0 - fz) + (y_top_f - 0.010) * fz
        if fz < 0.32:
            # Нижний передний треугольник за зеркалом
            yf_z = min(y_f - 0.030, yf_z + 0.03 * math.sin(fz / 0.32 * math.pi))
        yr_z = y_r + 0.026
        row = []
        for iy in range(6):
            y = yr_z + (yf_z - yr_z) * (iy / 5.0)
            row.append(_pt_win(y, z, dx=-0.012))
        wgrid.append(row)
    wglass = create_mesh_object(
        f"Door_{tag}_WindowGlass", build_grid_bmesh(wgrid),
        mat_name="glass_side_clear", col=col, parent=piv, smooth=True
    )
    add_solidify(wglass, thickness=0.004, offset=0.0)

    # 4. Наружная ручка двери и дверные петли (плотно к стойке A!)
    x_hdl = s * (cab_half_w(y_r + 0.14, 1.04) + 0.016)
    make_box(f"Door_{tag}_OuterHandleBase", size=(0.022, 0.155, 0.056),
             location=Vector((x_hdl - s * 0.008, y_r + 0.14, 1.04)) - piv_world,
             bevel=0.006, mat_name="trim_black_matte", col=col, parent=piv)
    make_box(f"Door_{tag}_OuterHandleGrip", size=(0.028, 0.125, 0.026),
             location=Vector((x_hdl + s * 0.012, y_r + 0.14, 1.04)) - piv_world,
             bevel=0.005, mat_name="trim_black_matte", col=col, parent=piv)

    for hz, htag in [(0.62, "Low"), (1.10, "Up")]:
        make_box(f"Door_{tag}_Hinge_{htag}", size=(0.048, 0.055, 0.042),
                 location=Vector((s * (cab_half_w(y_f, hz) - 0.032), y_f + 0.006, hz)) - piv_world,
                 bevel=0.004, mat_name="forged_steel", col=col, parent=piv)

    # 5. Выносные широкие зеркала заднего вида (обзор мимо широкого 2.15 м модуля Koffer!)
    # Кронштейн крепится в переднем нижнем углу оконной рамки двери
    y_m_base = y_f - 0.10
    z_m_base = z_belt + 0.11
    x_m_base = s * (cab_half_w(y_m_base, z_m_base) - 0.005)
    make_box(f"Mirror_{tag}_MountPlate", size=(0.024, 0.085, 0.135),
             location=Vector((x_m_base, y_m_base, z_m_base)) - piv_world,
             bevel=0.005, mat_name="trim_black_matte", col=col, parent=piv)
    # Две стальные трубчатые штанги выноса до X = ±1.21 м
    x_m_out = s * 1.215
    y_m_head = y_m_base + 0.04
    make_tube_along_points(
        f"Mirror_{tag}_Arm_Upper",
        [Vector((x_m_base, y_m_base, z_m_base + 0.040)) - piv_world,
         Vector((s * 1.08, y_m_head + 0.02, z_m_base + 0.24)) - piv_world,
         Vector((x_m_out,  y_m_head,        z_m_base + 0.24)) - piv_world,
         Vector((x_m_out,  y_m_head,        z_m_base + 0.14)) - piv_world],
        radius=0.011, segments=10, samples=14, mat_name="trim_black_matte", col=col, parent=piv
    )
    make_tube_along_points(
        f"Mirror_{tag}_Arm_Lower",
        [Vector((x_m_base, y_m_base, z_m_base - 0.042)) - piv_world,
         Vector((s * 1.09, y_m_head + 0.02, z_m_base - 0.11)) - piv_world,
         Vector((x_m_out,  y_m_head,        z_m_base - 0.11)) - piv_world,
         Vector((x_m_out,  y_m_head,        z_m_base - 0.01)) - piv_world],
        radius=0.011, segments=10, samples=14, mat_name="trim_black_matte", col=col, parent=piv
    )
    # Основной высокий корпус зеркала + нижнее широкоугольное зеркало
    make_box(f"Mirror_{tag}_MainHousing", size=(0.155, 0.068, 0.290),
             location=Vector((x_m_out, y_m_head + 0.015, z_m_base + 0.09)) - piv_world,
             bevel=0.014, mat_name="trim_black_matte", col=col, parent=piv)
    make_box(f"Mirror_{tag}_MainGlass", size=(0.132, 0.008, 0.260),
             location=Vector((x_m_out, y_m_head - 0.019, z_m_base + 0.09)) - piv_world,
             bevel=0.002, mat_name="mirror_chrome", col=col, parent=piv)
    make_box(f"Mirror_{tag}_WideHousing", size=(0.142, 0.056, 0.110),
             location=Vector((x_m_out, y_m_head + 0.012, z_m_base - 0.125)) - piv_world,
             bevel=0.010, mat_name="trim_black_matte", col=col, parent=piv)
    make_box(f"Mirror_{tag}_WideGlass", size=(0.120, 0.008, 0.088),
             location=Vector((x_m_out, y_m_head - 0.016, z_m_base - 0.125)) - piv_world,
             bevel=0.002, mat_name="mirror_chrome", col=col, parent=piv)

    return piv


def _build_hood(col, root_parent):
    """Строит открывающийся капот (Hood) с внутренним усилителем, воздухозаборником и деколью."""
    piv_world = Vector(S.PIVOT_HOOD)
    piv = make_empty("Hood", location=piv_world, col=col, parent=root_parent, size=0.04)

    nx, ny = 24, 16
    grid = []
    for iy in range(ny):
        fy = iy / (ny - 1)
        y = (S.Y_COWL + 0.012) * (1.0 - fy) + S.Y_HOOD_FRONT * fy
        # Ширина капота чуть меньше крыльев (швы капота вдоль верха крыльев!)
        hw = cab_half_w(y, hood_z_profile(y, 0.80)) - 0.085
        row = []
        for ix in range(nx):
            fx = -1.0 + 2.0 * (ix / (nx - 1))
            x = fx * hw
            z = hood_z_profile(y, x)
            # Плавный передний клюв капота над решёткой
            if fy > 0.85:
                z -= 0.018 * ((fy - 0.85) / 0.15) ** 2
            row.append(Vector((x, y, z)) - piv_world)
        grid.append(row)

    hood_skin = create_mesh_object(
        "Hood_OuterSkin",
        build_grid_bmesh(grid, flange_depth=0.024, flange_dir=Vector((0.0, 0.0, -1.0))),
        mat_name="paint_alpine_white", col=col, parent=piv, smooth=True, edge_split_deg=35.0
    )
    add_solidify(hood_skin, thickness=0.005, offset=-1.0)

    # Внутренний усилительный каркас капота и петли к моторному щиту
    make_box("Hood_InnerCrossbar_F", size=(1.32, 0.06, 0.022),
             location=Vector((0.0, S.Y_HOOD_FRONT - 0.09, hood_z_profile(S.Y_HOOD_FRONT - 0.09, 0.0) - 0.022)) - piv_world,
             bevel=0.003, mat_name="paint_white_inner", col=col, parent=piv)
    for sx, stag in [(-1, "L"), (1, "R")]:
        make_box(f"Hood_Hinge_{stag}", size=(0.026, 0.12, 0.036),
                 location=Vector((sx * 0.64, S.Y_COWL + 0.04, S.Z_COWL_TOP - 0.028)) - piv_world,
                 bevel=0.004, mat_name="forged_steel", col=col, parent=piv)

    # Фирменная правая решётка забора воздуха печки на капоте (как на Sprinter W903!)
    for iv in range(5):
        vy = 2.24 + iv * 0.042
        vz = hood_z_profile(vy, 0.42) + 0.002
        make_box(f"Hood_AirVent_{iv}", size=(0.24, 0.018, 0.008),
                 location=Vector((0.42, vy, vz)) - piv_world,
                 rotation=(math.radians(20.0), 0.0, 0.0),
                 mat_name="trim_black_matte", col=col, parent=piv)

    # Деколь капота RETTUNGSDIENST 112 + синий Star of Life (плотно прилегает к капоту!)
    dgrid = []
    for iy in range(8):
        fy = iy / 7.0
        y = 2.24 + (2.72 - 2.24) * fy
        row = []
        for ix in range(10):
            fx = -1.0 + 2.0 * (ix / 9.0)
            x = fx * 0.46
            z = hood_z_profile(y, x) + 0.0035
            row.append(Vector((x, y, z)) - piv_world)
        dgrid.append(row)
    decal = create_mesh_object(
        "Hood_Decal_Rettungsdienst", build_grid_bmesh(dgrid),
        mat_name="hood_decal_rtw", col=col, parent=piv, smooth=True
    )
    # При взгляде спереди сверху (+Y ближе к зрителю, -Y дальше):
    # u=0 справа (+X), u=1 слева (-X); v=0 внизу (+Y), v=1 вверху (-Y) -> читаемо спереди!
    assign_planar_uv(decal.data, axis="Z", flip_x=True, flip_y=True)
    return piv


def _build_front_bumper_grille_lights(col, root_parent):
    """Строит передний бампер, ПТФ, номер K RD 112, решётку, фары и синие Frontblitzer."""
    objs = []

    # 1. Массивный чёрный текстурированный передний бампер (обхватывает углы до передних арок!)
    ny_prof = 18
    nz_prof = 10
    # Контур бампера в плане (от левой арки вокруг носа к правой арке)
    arc_pts_2d = [
        (-0.960, 2.385),
        (-0.955, 2.550),
        (-0.925, 2.740),
        (-0.855, 2.860),
        (-0.680, 2.905),
        (-0.350, 2.922),
        ( 0.000, 2.925),
        ( 0.350, 2.922),
        ( 0.680, 2.905),
        ( 0.855, 2.860),
        ( 0.925, 2.740),
        ( 0.955, 2.550),
        ( 0.960, 2.385),
    ]
    from geom_utils import sample_curve
    c2d = sample_curve([(p[0], p[1], 0.0) for p in arc_pts_2d], 36)
    bgrid = []
    for pt in c2d:
        bx, by = pt.x, pt.y
        # Вектор наружу в горизонтальной плоскости
        out = Vector((bx, max(0.0, by - 2.35), 0.0))
        if out.length < 1e-4:
            out = Vector((0.0, 1.0, 0.0))
        else:
            out.normalize()
        # Профиль по высоте Z (полка-ступенька вверху, выступ по центру, скос снизу)
        z_prof = [
            (S.Z_BUMPER_BOT,        -0.055),
            (S.Z_BUMPER_BOT + 0.04, -0.015),
            (0.42,                   0.000),
            (0.54,                   0.008),
            (0.61,                   0.002),
            (S.Z_BUMPER_TOP,        -0.010),
            (S.Z_BUMPER_TOP,        -0.135),
        ]
        bgrid.append([Vector((bx + out.x * do, by + out.y * do, pz)) for (pz, do) in z_prof])
    bmp = create_mesh_object(
        "Front_Bumper_Main", build_grid_bmesh(bgrid),
        mat_name="bumper_black_textured", col=col, parent=root_parent, smooth=True, edge_split_deg=40.0
    )
    add_solidify(bmp, thickness=0.018, offset=-1.0)
    objs.append(bmp)

    # Силовая стальная балка переднего бампера, прикрученная к лонжеронам рамы (0 висящих!)
    objs.append(make_box(
        "Front_Bumper_SteelBeam", size=(1.58, 0.085, 0.140),
        location=(0.0, 2.810, 0.455), bevel=0.008,
        mat_name="chassis_black", col=col, parent=root_parent
    ))
    # Нижний воздухозаборник в бампере (решётка радиатора интеркулера)
    objs.append(make_box(
        "Front_Bumper_IntakeRecess", size=(0.86, 0.045, 0.115),
        location=(0.0, 2.905, 0.415), bevel=0.006,
        mat_name="gloss_black", col=col, parent=root_parent
    ))
    for ib in range(3):
        objs.append(make_box(
            f"Front_Bumper_IntakeBar_{ib}", size=(0.84, 0.025, 0.012),
            location=(0.0, 2.918, 0.382 + ib * 0.032),
            mat_name="trim_black_matte", col=col, parent=root_parent
        ))
    # Противотуманные фары в бампере
    for s, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(
            f"Front_FogLamp_Housing_{tag}", size=(0.155, 0.055, 0.082),
            location=(s * 0.64, 2.880, 0.435), bevel=0.008,
            mat_name="headlight_dark_chrome", col=col, parent=root_parent
        ))
        objs.append(make_box(
            f"Front_FogLamp_Lens_{tag}", size=(0.138, 0.014, 0.068),
            location=(s * 0.64, 2.906, 0.435), bevel=0.003,
            mat_name="glass_headlight", col=col, parent=root_parent
        ))

    # Передний немецкий госномер K RD 112
    objs.append(make_box(
        "Front_Plate_Holder", size=(0.540, 0.022, 0.132),
        location=(0.0, 2.922, 0.548), bevel=0.004,
        mat_name="trim_black_matte", col=col, parent=root_parent
    ))
    pl_f = make_box(
        "Front_License_Plate", size=(0.520, 0.008, 0.112),
        location=(0.0, 2.934, 0.548), bevel=0.001,
        mat_name="license_plate", col=col, parent=root_parent
    )
    assign_planar_uv(pl_f.data, axis="Y", flip_x=True, flip_y=False)
    objs.append(pl_f)

    # 2. Передняя маска и решётка радиатора (между фарами и под капотом)
    objs.append(make_box(
        "Front_Mask_CoreSupport", size=(1.74, 0.090, 0.415),
        location=(0.0, 2.775, 0.862), bevel=0.008,
        mat_name="chassis_black", col=col, parent=root_parent
    ))
    # Белая окрашенная накладка под фарами и решёткой (перемычка над бампером)
    objs.append(make_box(
        "Front_Mask_LowerTrim", size=(1.72, 0.055, 0.068),
        location=(0.0, 2.825, 0.688), bevel=0.010,
        mat_name="paint_alpine_white", col=col, parent=root_parent
    ))
    # Основная решётка радиатора (X = -0.52..+0.52, Z = 0.72..1.045)
    objs.append(make_box(
        "Front_Grille_Frame", size=(1.04, 0.052, 0.325),
        location=(0.0, 2.818, 0.882), bevel=0.010,
        mat_name="trim_black_matte", col=col, parent=root_parent
    ))
    objs.append(make_box(
        "Front_Grille_BackMesh", size=(0.98, 0.016, 0.285),
        location=(0.0, 2.808, 0.882),
        mat_name="gloss_black", col=col, parent=root_parent
    ))
    # 5 горизонтальных ламелей решётки (центральная с хромированной планкой!)
    for il in range(5):
        zl = 0.768 + il * 0.056
        objs.append(make_box(
            f"Front_Grille_Slat_{il}", size=(0.98, 0.036, 0.018),
            location=(0.0, 2.834, zl), bevel=0.004,
            mat_name="trim_black_matte", col=col, parent=root_parent
        ))
    objs.append(make_box(
        "Front_Grille_ChromeBar", size=(0.98, 0.014, 0.014),
        location=(0.0, 2.852, 0.880), bevel=0.003,
        mat_name="chrome", col=col, parent=root_parent
    ))
    # Центральный нейтральный хромированный круглый шильдик-кольцо
    objs.append(make_cylinder(
        "Front_Grille_EmblemBase", radius=0.062, depth=0.022, segments=32, axis="Y",
        location=(0.0, 2.845, 0.882), mat_name="gloss_black", col=col, parent=root_parent
    ))
    objs.append(make_hollow_cylinder(
        "Front_Grille_EmblemRing", r_outer=0.068, r_inner=0.056, depth=0.026, segments=32, axis="Y",
        location=(0.0, 2.850, 0.882), mat_name="chrome", col=col, parent=root_parent
    ))
    # Горизонтальная и вертикальная перекладина-крест внутри эмблемы (классический нейтральный герб RTW)
    objs.append(make_box(
        "Front_Grille_EmblemCross_H", size=(0.088, 0.012, 0.018),
        location=(0.0, 2.858, 0.882), bevel=0.002, mat_name="paint_signal_red", col=col, parent=root_parent
    ))
    objs.append(make_box(
        "Front_Grille_EmblemCross_V", size=(0.018, 0.012, 0.088),
        location=(0.0, 2.858, 0.882), bevel=0.002, mat_name="paint_signal_red", col=col, parent=root_parent
    ))

    # 3. Фронтальные синие стробоскопы в решётке радиатора (Frontblitzer: FrontFlasher_L, FrontFlasher_R)
    for s, tag in [(-1, "L"), (1, "R")]:
        fx = s * 0.345
        fz = 0.882
        objs.append(make_box(
            f"FrontFlasher_{tag}_Housing", size=(0.155, 0.048, 0.072),
            location=(fx, 2.842, fz), bevel=0.006,
            mat_name="trim_black_matte", col=col, parent=root_parent
        ))
        objs.append(make_box(
            f"FrontFlasher_{tag}_Core", size=(0.125, 0.022, 0.046),
            location=(fx, 2.856, fz), bevel=0.004,
            mat_name="blue_beacon_core", col=col, parent=root_parent
        ))
        objs.append(make_box(
            f"FrontFlasher_{tag}_Lens", size=(0.142, 0.024, 0.060),
            location=(fx, 2.866, fz), bevel=0.005,
            mat_name="blue_beacon_lens", col=col, parent=root_parent
        ))

    # 4. Прозрачные фары головного света с параболическими отражателями, лампами и угловыми поворотниками
    for s, tag in [(-1, "L"), (1, "R")]:
        hx = s * 0.675
        hz = 0.875
        # Задний корпус фары утоплен ПОЗАДИ отражателей (Y = 2.755..2.790), чтобы не закрывать хром!
        objs.append(make_box(
            f"Headlamp_{tag}_HousingBack", size=(0.310, 0.045, 0.275),
            location=(hx, 2.768, hz), bevel=0.008,
            mat_name="headlight_dark_chrome", col=col, parent=root_parent
        ))
        # Наружная рамка корпуса фары (4 узких бортика вокруг отражателя)
        for (ox, oz, sx, sz, btag) in [
            (0.0,  0.132, 0.310, 0.014, "T"),
            (0.0, -0.132, 0.310, 0.014, "B"),
            (-s * 0.148, 0.0, 0.014, 0.275, "In"),
            ( s * 0.148, 0.0, 0.014, 0.275, "Out"),
        ]:
            objs.append(make_box(
                f"Headlamp_{tag}_Rim_{btag}", size=(sx, 0.085, sz),
                location=(hx + ox, 2.805, hz + oz), bevel=0.003,
                mat_name="headlight_dark_chrome", col=col, parent=root_parent
            ))
        # Яркий параболический хромированный отражатель основного света (хорошо виден сквозь прозрачное стекло!)
        objs.append(make_box(
            f"Headlamp_{tag}_ChromeBowlBack", size=(0.215, 0.016, 0.232),
            location=(s * 0.635, 2.792, hz), bevel=0.004,
            mat_name="mirror_chrome", col=col, parent=root_parent
        ))
        objs.append(make_hollow_cylinder(
            f"Headlamp_{tag}_MainReflector", r_outer=0.098, r_inner=0.032, depth=0.048,
            segments=28, axis="Y", location=(s * 0.635, 2.816, hz),
            mat_name="mirror_chrome", col=col, parent=root_parent
        ))
        objs.append(make_cylinder(
            f"Headlamp_{tag}_BulbH4", radius=0.022, depth=0.038, segments=16, axis="Y",
            location=(s * 0.635, 2.820, hz), mat_name="halogen_bulb", col=col, parent=root_parent
        ))
        # Кристально прозрачная рифлёная линза основной фары
        hl_lens = make_box(
            f"Headlamp_{tag}_ClearLens", size=(0.238, 0.012, 0.252),
            location=(s * 0.640, 2.848, hz), bevel=0.005,
            mat_name="glass_headlight", col=col, parent=root_parent
        )
        assign_planar_uv(hl_lens.data, axis="Y")
        objs.append(hl_lens)

        # Угловой указатель поворота с яркой янтарной лампой и прозрачной призматической линзой
        tx = s * 0.818
        objs.append(make_box(
            f"TurnSignal_{tag}_Housing", size=(0.072, 0.055, 0.248),
            location=(tx, 2.788, hz), rotation=(0.0, 0.0, -s * 0.24), bevel=0.008,
            mat_name="mirror_chrome", col=col, parent=root_parent
        ))
        objs.append(make_cylinder(
            f"TurnSignal_{tag}_AmberBulb", radius=0.024, depth=0.036, segments=14, axis="Y",
            location=(tx + s * 0.006, 2.815, hz), mat_name="amber_bulb", col=col, parent=root_parent
        ))
        ts_lens = make_box(
            f"TurnSignal_{tag}_Lens", size=(0.082, 0.016, 0.250),
            location=(tx + s * 0.016, 2.835, hz), rotation=(0.0, 0.0, -s * 0.26), bevel=0.006,
            mat_name="glass_turn_clear", col=col, parent=root_parent
        )
        assign_planar_uv(ts_lens.data, axis="Y")
        objs.append(ts_lens)

    return objs


def build_cab_and_closures(root_parent):
    """
    Собирает переднюю кабину, крылья, открывающиеся двери (Door_FL, Door_FR),
    открывающийся капот (Hood), лобовое стекло, дворники, бампер, фары и Frontblitzer.
    Возвращает словарь пивотов {"Door_FL", "Door_FR", "Hood"}.
    """
    col = get_or_create_collection("01_Cab_Exterior")

    # 1. Несущий каркас кабины: пол, пороги, моторный щит, стойки A/B, крыша, задняя стенка
    make_box("Cab_Floor_Main", size=(1.82, 1.62, 0.055),
             location=(0.0, 1.32, S.Z_CAB_FLOOR - 0.024), bevel=0.006,
             mat_name="chassis_black", col=col, parent=root_parent)
    # Опоры крепления пола кабины к лонжеронам рамы (жёсткий контакт!)
    for sx, stag in [(-1, "L"), (1, "R")]:
        for py, ptag in [(0.70, "R"), (1.35, "M"), (1.96, "F")]:
            make_box(f"Cab_BodyMount_{stag}_{ptag}", size=(0.11, 0.11, 0.065),
                     location=(sx * S.FRAME_HALF_X, py, 0.518), bevel=0.008,
                     mat_name="rubber_black", col=col, parent=root_parent)

    # Пороги кабины с внутренней ступенькой входа
    for s, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Cab_RockerSill_{tag}", size=(0.16, 1.04, 0.220),
                 location=(s * 0.855, 1.01, S.Z_CAB_SILL + 0.110), bevel=0.010,
                 mat_name="paint_alpine_white", col=col, parent=root_parent)
        make_box(f"Cab_EntryStepPad_{tag}", size=(0.13, 0.62, 0.022),
                 location=(s * 0.865, 1.02, S.Z_CAB_SILL + 0.222), bevel=0.004,
                 mat_name="bumper_black_textured", col=col, parent=root_parent)

    # Моторный щит (Firewall) и решётка жабо под лобовым стеклом
    make_box("Cab_Firewall_Panel", size=(1.82, 0.055, 0.820),
             location=(0.0, S.Y_COWL, 0.935), bevel=0.006,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_box("Cab_Cowl_GrillePanel", size=(1.80, 0.145, 0.048),
             location=(0.0, S.Y_COWL - 0.015, S.Z_COWL_TOP - 0.006),
             rotation=(math.radians(14.0), 0.0, 0.0), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=root_parent)

    # Дворники (стеклоочистители) на жабо, прижатые к лобовому стеклу!
    for wx, wtag in [(-0.42, "L"), (0.14, "R")]:
        make_cylinder(f"Wiper_Pivot_{wtag}", radius=0.014, depth=0.032, segments=12, axis="Z",
                      location=(wx, S.Y_COWL - 0.015, S.Z_COWL_TOP + 0.018),
                      mat_name="trim_black_matte", col=col, parent=root_parent)
        # Поводок и щётка вдоль плоскости лобового стекла (угол ~36° от вертикали)
        p_base = Vector((wx, S.Y_COWL - 0.015, S.Z_COWL_TOP + 0.028))
        p_mid  = Vector((wx + 0.24, a_pillar_y(1.48) + 0.020, 1.48))
        p_tip  = Vector((wx + 0.50, a_pillar_y(1.52) + 0.016, 1.52))
        make_tube_along_points(f"Wiper_Arm_{wtag}", [p_base, p_mid], radius=0.007, segments=8, samples=6,
                               mat_name="trim_black_matte", col=col, parent=root_parent)
        make_tube_along_points(f"Wiper_Blade_{wtag}",
                               [Vector((wx + 0.02, a_pillar_y(1.44) + 0.016, 1.44)), p_mid, p_tip],
                               radius=0.008, segments=8, samples=8,
                               mat_name="rubber_black", col=col, parent=root_parent)

    # Передние стойки A и задние стойки B кабины
    for s, tag in [(-1, "L"), (1, "R")]:
        ap_pts = []
        for k in range(10):
            z = S.Z_COWL_TOP - 0.02 + (S.Z_CAB_ROOF_EDG + 0.02 - (S.Z_COWL_TOP - 0.02)) * (k / 9.0)
            y = a_pillar_y(z)
            x = s * (cab_half_w(y, z) - 0.020)
            ap_pts.append(Vector((x, y, z)))
        make_tube_along_points(f"Cab_A_Pillar_{tag}", ap_pts, radius=0.038, segments=12, samples=14,
                               mat_name="paint_alpine_white", col=col, parent=root_parent)

        # Нижняя передняя дверная стойка (от порога до основания стойки A)
        make_box(f"Cab_HingePillar_{tag}", size=(0.075, 0.095, 0.96),
                 location=(s * 0.905, S.Y_DOOR_FRONT + 0.042, 0.82), bevel=0.008,
                 mat_name="paint_alpine_white", col=col, parent=root_parent)

        # Переднее треугольное глухое окошко-форточка (Dreiecksfenster) между наклонной стойкой A и дверью!
        # Полностью закрывает треугольный просвет между стойкой A (Y=2.055->1.445) и передней стойкой двери (Y=1.495)!
        q_grid = []
        for iz in range(8):
            fz = iz / 7.0
            z = (S.Z_CAB_BELT + 0.005) + ((S.Z_CAB_ROOF_EDG - 0.015) - (S.Z_CAB_BELT + 0.005)) * fz
            y_front_q = a_pillar_y(z) - 0.012
            y_rear_q  = S.Y_DOOR_FRONT - 0.010 if fz < 0.88 else min(y_front_q - 0.005, S.Y_DOOR_FRONT - 0.010)
            if y_front_q < y_rear_q + 0.012:
                y_rear_q = y_front_q - 0.012
            row = []
            for iy in range(4):
                y = y_rear_q + (y_front_q - y_rear_q) * (iy / 3.0)
                x = s * (cab_half_w(y, z) - 0.018)
                row.append(Vector((x, y, z)))
            q_grid.append(row)
        qglass = create_mesh_object(
            f"Cab_QuarterWindow_{tag}", build_grid_bmesh(q_grid),
            mat_name="glass_side_clear", col=col, parent=root_parent, smooth=True
        )
        add_solidify(qglass, thickness=0.005, offset=0.0)
        # Вертикальный чёрный разделитель форточки вдоль переднего края двери + нижняя планка
        q_post_pts = [
            Vector((s * (cab_half_w(S.Y_DOOR_FRONT, S.Z_CAB_BELT) - 0.016), S.Y_DOOR_FRONT - 0.004, S.Z_CAB_BELT)),
            Vector((s * (cab_half_w(S.Y_DOOR_FRONT - 0.05, S.Z_CAB_ROOF_EDG - 0.02) - 0.016),
                    S.Y_A_PILLAR_TOP + 0.01, S.Z_CAB_ROOF_EDG - 0.02)),
        ]
        make_tube_along_points(f"Cab_QuarterDivider_{tag}", q_post_pts, radius=0.018, segments=8, samples=8,
                               mat_name="rubber_black", col=col, parent=root_parent)
        make_tube_along_points(
            f"Cab_QuarterSillSeal_{tag}",
            [Vector((s * (cab_half_w(S.Y_DOOR_FRONT, S.Z_CAB_BELT) - 0.012), S.Y_DOOR_FRONT, S.Z_CAB_BELT + 0.005)),
             Vector((s * (cab_half_w(S.Y_A_PILLAR_BOT, S.Z_COWL_TOP) - 0.012), S.Y_A_PILLAR_BOT, S.Z_COWL_TOP + 0.005))],
            radius=0.018, segments=8, samples=8, mat_name="rubber_black", col=col, parent=root_parent
        )

        # Стойка B (задний край кабины, стыкуется с Kofferaufbau!)
        bp_pts = []
        for k in range(10):
            z = S.Z_CAB_SILL + (S.Z_CAB_ROOF_EDG + 0.02 - S.Z_CAB_SILL) * (k / 9.0)
            x = s * (cab_half_w(S.Y_CAB_REAR, z) - 0.025)
            bp_pts.append(Vector((x, S.Y_CAB_REAR + 0.015, z)))
        make_tube_along_points(f"Cab_B_Pillar_{tag}", bp_pts, radius=0.042, segments=12, samples=12,
                               mat_name="paint_alpine_white", col=col, parent=root_parent)

        # Боковая балка крыши кабины (от A до B)
        make_tube_along_points(
            f"Cab_RoofRail_{tag}",
            [Vector((s * 0.825, S.Y_A_PILLAR_TOP, S.Z_CAB_ROOF_EDG)),
             Vector((s * 0.835, S.Y_CAB_REAR + 0.01, S.Z_CAB_ROOF_EDG))],
            radius=0.040, segments=12, samples=8,
            mat_name="paint_alpine_white", col=col, parent=root_parent
        )

    # Крыша кабины (гладкая выпуклая панель, стыкуется с передним альковом)
    rgrid = []
    for iy in range(10):
        y = S.Y_CAB_REAR + (S.Y_A_PILLAR_TOP - S.Y_CAB_REAR) * (iy / 9.0)
        row = []
        for ix in range(14):
            fx = -1.0 + 2.0 * (ix / 13.0)
            x = fx * 0.835
            z = S.Z_CAB_ROOF_EDG + (S.Z_CAB_ROOF_TOP - S.Z_CAB_ROOF_EDG) * (1.0 - fx * fx)
            row.append(Vector((x, y, z)))
        rgrid.append(row)
    cab_roof = create_mesh_object(
        "Cab_Roof_Panel", build_grid_bmesh(rgrid),
        mat_name="paint_alpine_white", col=col, parent=root_parent, smooth=True, edge_split_deg=35.0
    )
    add_solidify(cab_roof, thickness=0.028, offset=-1.0)

    # Лобовое стекло с мягкой панорамной кривизной и резиновым уплотнителем по периметру
    ws_grid = []
    for iz in range(10):
        fz = iz / 9.0
        z = (S.Z_COWL_TOP + 0.010) + ((S.Z_CAB_ROOF_EDG - 0.012) - (S.Z_COWL_TOP + 0.010)) * fz
        y0 = a_pillar_y(z)
        hw = cab_half_w(y0, z) - 0.026
        row = []
        for ix in range(14):
            fx = -1.0 + 2.0 * (ix / 13.0)
            x = fx * hw
            y = y0 + 0.042 * (1.0 - fx * fx)
            row.append(Vector((x, y, z)))
        ws_grid.append(row)
    ws_obj = create_mesh_object(
        "Cab_Windshield_Glass", build_grid_bmesh(ws_grid),
        mat_name="glass_windshield", col=col, parent=root_parent, smooth=True
    )
    add_solidify(ws_obj, thickness=0.006, offset=-1.0)

    # Резиновый уплотнитель лобового стекла (верх/низ/бока)
    gask_top = [Vector((fx * 0.825, S.Y_A_PILLAR_TOP + 0.042 * (1.0 - fx * fx), S.Z_CAB_ROOF_EDG - 0.006))
                for fx in [-1.0 + 2.0 * i / 12.0 for i in range(13)]]
    gask_bot = [Vector((fx * 0.915, S.Y_A_PILLAR_BOT + 0.042 * (1.0 - fx * fx), S.Z_COWL_TOP + 0.008))
                for fx in [-1.0 + 2.0 * i / 12.0 for i in range(13)]]
    make_tube_along_points("Cab_WS_Gasket_Top", gask_top, radius=0.018, segments=8, samples=16,
                           mat_name="rubber_black", col=col, parent=root_parent)
    make_tube_along_points("Cab_WS_Gasket_Bot", gask_bot, radius=0.018, segments=8, samples=16,
                           mat_name="rubber_black", col=col, parent=root_parent)

    # Задняя перегородка кабины (Trennwand) с проёмным окном связи в медицинский салон!
    # Нижняя глухая часть (Z = 0.54..1.38)
    make_box("Cab_Bulkhead_Lower", size=(1.86, 0.055, 0.84),
             location=(0.0, S.Y_CAB_REAR, 0.96), bevel=0.005,
             mat_name="paint_white_inner", col=col, parent=root_parent)
    # Верхняя перемычка (Z = 1.88..2.20)
    make_box("Cab_Bulkhead_Upper", size=(1.70, 0.055, 0.32),
             location=(0.0, S.Y_CAB_REAR, 2.04), bevel=0.005,
             mat_name="paint_white_inner", col=col, parent=root_parent)
    # Левая и правая боковые стенки перегородки по сторонам окна (X = ±0.34..±0.89, Z = 1.38..1.88)
    for s, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Cab_Bulkhead_Side_{tag}", size=(0.56, 0.055, 0.52),
                 location=(s * 0.62, S.Y_CAB_REAR, 1.63), bevel=0.005,
                 mat_name="paint_white_inner", col=col, parent=root_parent)
    # Окно связи (Durchreiche) между кабиной и салоном
    make_box("Cab_Bulkhead_WindowGlass", size=(0.68, 0.008, 0.50),
             location=(0.0, S.Y_CAB_REAR, 1.63),
             mat_name="glass_side_clear", col=col, parent=root_parent)
    make_box("Cab_Bulkhead_WindowFrame_T", size=(0.72, 0.036, 0.024),
             location=(0.0, S.Y_CAB_REAR, 1.88), mat_name="rubber_black", col=col, parent=root_parent)
    make_box("Cab_Bulkhead_WindowFrame_B", size=(0.72, 0.036, 0.024),
             location=(0.0, S.Y_CAB_REAR, 1.38), mat_name="rubber_black", col=col, parent=root_parent)

    # 2. Передние крылья с арками
    _build_fender_with_arch(-1, col, root_parent)
    _build_fender_with_arch( 1, col, root_parent)

    # 3. Бампер, решётка, фары и Frontblitzer
    _build_front_bumper_grille_lights(col, root_parent)

    # 4. Открывающиеся двери и капот
    piv_fl = _build_cab_door(-1, col, root_parent)
    piv_fr = _build_cab_door( 1, col, root_parent)
    piv_hd = _build_hood(col, root_parent)

    return {
        "Door_FL": piv_fl,
        "Door_FR": piv_fr,
        "Hood":    piv_hd,
    }
