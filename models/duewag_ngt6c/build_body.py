# -*- coding: utf-8 -*-
"""
Модуль кузова 3-секционного 6-осного низкопольного трамвая DUEWAG NGT 6C (1996):
- 3 секции (A = 10.10 м, B = 6.85 м, C = 10.10 м) общей длиной 28.750 м, шириной 2.300 м, высотой 3.300 м;
- Клиновидные покатые панорамные передняя и задняя кабины с наклонным лобовым проёмом (БЕЗ СТЁКОЛ!),
  горизонтально-ребристой синей маской, овальными нишами сдвоенных фар, резиновым буфером,
  низкой гладкой юбкой и большим оранжевым LED-табло '8 DriveSim Transit · Zentrum';
- Фирменная нейтральная ливрея DriveSim Transit (белый + небесно-голубая и тёмно-синяя полоса);
- Огромные панорамные оконные проёмы БЕЗ стёкол с чёрными рамами и верхними форточными перемычками;
- 2 гофрированные гармошки-сочленения (AB и BC) по 11 объёмных складок + торцевые портальные рамы;
- 8 двустворчатых прислонно-сдвижных дверей (4 справа + 4 слева = 16 створок с выдвижным механизмом!);
- Крышная надстройка-кожух во всю длину + откидной сервисный люк IGBT-контейнера (драйвер open_trunk).
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    create_mesh_object, assign_planar_uv,
)


def _add_prism_from_z_profile(name, x0, x1, y_z_fn, z_list, mat_name, col, parent,
                              y_back_fn=None, end_sign=1.0, flip_normals=False):
    """Строит замкнутый изогнутый брус/панель по профилю (x(y,z), y(z), z)."""
    bm = bmesh.new()
    rings = []
    for z in z_list:
        yf = end_sign * y_z_fn(z)
        yb = end_sign * y_back_fn(z) if y_back_fn is not None else yf - end_sign * 0.065
        w_f0 = x0(z) if callable(x0) else x0
        w_f1 = x1(z) if callable(x1) else x1
        v0 = bm.verts.new((w_f0, yf, z))
        v1 = bm.verts.new((w_f1, yf, z))
        v2 = bm.verts.new((w_f1, yb, z))
        v3 = bm.verts.new((w_f0, yb, z))
        rings.append((v0, v1, v2, v3))

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            try:
                bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
            except ValueError:
                pass
    # Торцы снизу и сверху
    try:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    except ValueError:
        pass
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0)


def _make_tapered_wall_strip(name, y_start, y_end, z0, z1, side_sign, thick, mat_name, col, parent,
                             end_sign=1.0, n_y=12, outer_offset=0.0):
    """Строит сегмент боковой стенки кабины (в зоне клиновидного сужения |Y| >= 12.60)
    с точным следованием за функцией S.nose_half_width(|y|, z)!
    """
    bm = bmesh.new()
    rings = []
    for i in range(n_y + 1):
        f = i / n_y
        abs_y = y_start + (y_end - y_start) * f
        y = end_sign * abs_y
        # Обрезаем y строго до маски на соответствующей высоте
        w0 = S.nose_half_width(abs_y, z0) + outer_offset
        w1 = S.nose_half_width(abs_y, z1) + outer_offset
        v0 = bm.verts.new((side_sign * w0, y, z0))
        v1 = bm.verts.new((side_sign * w1, y, z1))
        v2 = bm.verts.new((side_sign * (w1 - thick), y, z1))
        v3 = bm.verts.new((side_sign * (w0 - thick), y, z0))
        rings.append((v0, v1, v2, v3))

    for i in range(n_y):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0)


def _make_tapered_cab_side_window_surround(tag, end_sign, side_sign, col, parent):
    """Строит боковую стенку кабины (от |Y|=12.60 до передней стойки лобового проёма)
    со скошенной вперёд передней стойкой (как на фото c01, c02, c03, c06!) и открытым оконным проёмом БЕЗ стекла!
    """
    s_lbl = "R" if side_sign > 0 else "L"
    y0 = S.Y_NOSE_TAPER_START  # 12.600

    # Нижние 3 цветные полосы сужающегося борта (синий + голубой + белый, вплоть до передней маски!)
    bands = [
        ("Blue",  S.Z_SKIRT_BOT, S.Z_BLUE_TOP, "livery_drivesim_blue", 0.0),
        ("Cyan",  S.Z_BLUE_TOP - 0.004, S.Z_CYAN_TOP, "livery_drivesim_cyan", 0.001),
        ("White", S.Z_CYAN_TOP - 0.004, S.Z_WIN_BOT + 0.006, "paint_polar_white", 0.0),
    ]
    for bname, za, zb, mat, off in bands:
        y_tip = min(S.nose_y_profile(za), S.nose_y_profile(zb)) - 0.015
        _make_tapered_wall_strip(
            f"Cab{tag}_{s_lbl}_Lower_{bname}", y0 - 0.015, y_tip, za, zb,
            side_sign, 0.068, mat, col, parent, end_sign=end_sign, n_y=10, outer_offset=off
        )

    # Верхний фриз над окном кабины (Z = 2.42 .. 2.98) + крышный кожух (Z = 2.98 .. 3.30)
    y_tip_top = S.nose_y_profile(S.Z_ROOF_EDGE) - 0.010
    _make_tapered_wall_strip(
        f"Cab{tag}_{s_lbl}_UpperFrieze", y0 - 0.015, y_tip_top,
        S.Z_WIN_TOP - 0.005, S.Z_ROOF_EDGE + 0.006, side_sign, 0.072,
        "paint_polar_white", col, parent, end_sign=end_sign, n_y=8
    )
    # Тонкая голубая полоса вдоль крыши кабины
    _make_tapered_wall_strip(
        f"Cab{tag}_{s_lbl}_RoofStripe", y0 - 0.015, y_tip_top - 0.02,
        S.Z_ROOF_EDGE - 0.075, S.Z_ROOF_EDGE + 0.002, side_sign, 0.018,
        "livery_drivesim_cyan", col, parent, end_sign=end_sign, n_y=8, outer_offset=0.003
    )
    # Скошенный крышный кожух над кабиной (плавно сходит к переднему козырьку)
    bm_sh = bmesh.new()
    n_s = 8
    y_sh_end = S.nose_y_profile(S.Z_ROOF_SHROUD)
    y_sh_bot_end = S.nose_y_profile(S.Z_ROOF_EDGE)
    rings = []
    for i in range(n_s + 1):
        f = i / n_s
        yb_a = y0 - 0.015 + (y_sh_bot_end - (y0 - 0.015)) * f
        yt_a = y0 - 0.015 + (y_sh_end - (y0 - 0.015)) * f
        wb = S.nose_half_width(yb_a, S.Z_ROOF_EDGE)
        wt = S.nose_half_width(yt_a, S.Z_ROOF_SHROUD) - 0.025
        v0 = bm_sh.verts.new((side_sign * wb, end_sign * yb_a, S.Z_ROOF_EDGE - 0.006))
        v1 = bm_sh.verts.new((side_sign * wt, end_sign * yt_a, S.Z_ROOF_SHROUD))
        v2 = bm_sh.verts.new((side_sign * (wt - 0.055), end_sign * yt_a, S.Z_ROOF_SHROUD))
        v3 = bm_sh.verts.new((side_sign * (wb - 0.062), end_sign * yb_a, S.Z_ROOF_EDGE - 0.006))
        rings.append((v0, v1, v2, v3))
    for i in range(n_s):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm_sh.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    bm_sh.faces.new(list(reversed(rings[0])))
    bm_sh.faces.new(rings[-1])
    create_mesh_object(f"Cab{tag}_{s_lbl}_RoofShroud", bm_sh, mat_name="paint_polar_white",
                       col=col, parent=parent, smooth=True, edge_split_deg=35.0)

    # Скошенная передняя угловая стойка A-pillar (связывает подоконник с верхом маски, повторяя наклон лобового!)
    bm_ap = bmesh.new()
    z_steps = [S.Z_WIN_BOT - 0.04, 1.35, 1.72, 2.08, S.Z_WIN_TOP + 0.04, S.Z_ROOF_EDGE + 0.01]
    ap_rings = []
    for z in z_steps:
        yf_abs = S.nose_y_profile(z)
        yb_abs = yf_abs - 0.115
        wf = S.nose_half_width(yf_abs, z)
        wb = S.nose_half_width(yb_abs, z)
        v0 = bm_ap.verts.new((side_sign * (wf + 0.004), end_sign * (yf_abs + 0.004), z))
        v1 = bm_ap.verts.new((side_sign * (wb + 0.004), end_sign * yb_abs, z))
        v2 = bm_ap.verts.new((side_sign * (wb - 0.072), end_sign * yb_abs, z))
        v3 = bm_ap.verts.new((side_sign * (wf - 0.080), end_sign * (yf_abs - 0.032), z))
        ap_rings.append((v0, v1, v2, v3))
    for i in range(len(ap_rings) - 1):
        r0, r1 = ap_rings[i], ap_rings[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm_ap.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    bm_ap.faces.new(list(reversed(ap_rings[0])))
    bm_ap.faces.new(ap_rings[-1])
    create_mesh_object(f"Cab{tag}_{s_lbl}_APillar", bm_ap, mat_name="livery_drivesim_blue",
                       col=col, parent=parent, smooth=True, edge_split_deg=35.0)

    # Внутренняя чёрная резиновая рамка открытого бокового окна кабины (низ, верх, задняя стойка, форточка)
    y_win_f_bot = S.nose_y_profile(S.Z_WIN_BOT) - 0.095
    y_win_f_top = S.nose_y_profile(S.Z_WIN_TOP) - 0.095
    _make_tapered_wall_strip(
        f"Cab{tag}_{s_lbl}_WinSealBot", y0, y_win_f_bot,
        S.Z_WIN_BOT - 0.004, S.Z_WIN_BOT + 0.028, side_sign, 0.076,
        "rubber_black", col, parent, end_sign=end_sign, n_y=6, outer_offset=0.003
    )
    _make_tapered_wall_strip(
        f"Cab{tag}_{s_lbl}_WinSealTop", y0, y_win_f_top,
        S.Z_WIN_TOP - 0.028, S.Z_WIN_TOP + 0.005, side_sign, 0.076,
        "rubber_black", col, parent, end_sign=end_sign, n_y=6, outer_offset=0.003
    )
    # Задняя стойка окна кабины на |Y| = 12.60
    make_box(f"Cab{tag}_{s_lbl}_RearPillar", (0.074, 0.110, S.Z_WIN_TOP - S.Z_WIN_BOT + 0.04),
             location=(side_sign * (S.HALF_W - 0.034), end_sign * y0, 0.5 * (S.Z_WIN_BOT + S.Z_WIN_TOP)),
             bevel=0.005, mat_name="trim_black_matte", col=col, parent=parent)


def _build_cab_nose_mask(tag, end_sign, col, parent):
    """Строит узнаваемую переднюю/заднюю маску DUEWAG NGT 6C (1996) строго по фото c01, c02, c03, c06:
    1. Низкая гладкая юбка-обтекатель (скрывает сцепку);
    2. Горизонтально-ребристая синяя передняя панель (7 чётких объёмных рёбер!);
    3. Две овальные/капсулообразные чёрные ниши-рамки под сдвоенные круглые фары и поворотники;
    4. Центральный ребристый резиновый буфер;
    5. Наклонный лобовой проём БЕЗ стекла с чёрной рамой;
    6. Большой чёрный короб оранжевого LED-табло '8 DriveSim Transit · Zentrum' вверху под крышей;
    7. Скошенный белый крышный козырёк и крыша над кабиной.
    """
    # 1. Гладкая низкая передняя юбка-обтекатель (Z = 0.205 .. 0.475)
    z_skirt = [S.Z_SKIRT_BOT, 0.28, 0.36, 0.45, 0.475]
    _add_prism_from_z_profile(
        f"Nose{tag}_LowerSkirt",
        lambda z: -S.nose_half_width(S.nose_y_profile(z), z),
        lambda z:  S.nose_half_width(S.nose_y_profile(z), z),
        S.nose_y_profile, z_skirt, "livery_drivesim_blue", col, parent,
        y_back_fn=lambda z: S.nose_y_profile(z) - 0.110, end_sign=end_sign
    )
    # Аккуратная декоративная разделительная канавка между юбкой и ребристой панелью
    make_box(f"Nose{tag}_SkirtGroove", (1.84, 0.045, 0.016),
             location=(0.0, end_sign * (S.nose_y_profile(0.470) - 0.010), 0.470),
             mat_name="trim_black_matte", col=col, parent=parent)

    # 2. Базовая несущая плита ребристой панели (Z = 0.475 .. 0.995) — тёмно-синий с небесно-голубым кантом!
    z_rib = [0.470, 0.62, 0.78, 0.96, 1.015]
    _add_prism_from_z_profile(
        f"Nose{tag}_RibPanelBase",
        lambda z: -S.nose_half_width(S.nose_y_profile(z), z),
        lambda z:  S.nose_half_width(S.nose_y_profile(z), z),
        lambda z: S.nose_y_profile(z) - 0.018, z_rib, "livery_drivesim_blue", col, parent,
        y_back_fn=lambda z: S.nose_y_profile(z) - 0.125, end_sign=end_sign
    )
    # 7 фирменных горизонтальных рёбер DUEWAG NGT 6C (строго как на фото c02, c03, c06!)
    for i in range(7):
        zr = 0.505 + i * 0.068
        yr = S.nose_y_profile(zr) - 0.004
        # Центральная часть рёбер между овальными блоками фар (и на верхних/нижних уровнях во всю ширину)
        w_rib = 1.84 if (i == 0 or i >= 5) else 1.06
        mat_r = "livery_drivesim_cyan" if i in (4, 5) else "livery_drivesim_blue"
        make_box(f"Nose{tag}_HorizRib_{i+1}", (w_rib, 0.036, 0.034),
                 location=(0.0, end_sign * yr, zr), bevel=0.006,
                 mat_name=mat_r, col=col, parent=parent)

    # 3. Два скруглённо-овальных (капсулообразных) чёрных блока-ниши под сдвоенные круглые фары!
    # Центр по Z = 0.685, X = ±0.710 (главная визитная карточка морды NGT 6C!)
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        z_hl = 0.685
        y_hl = S.nose_y_profile(z_hl) - 0.006
        # Скруглённая капсула (овал длиной 0.38 м, высотой 0.165 м)
        bm_ov = bmesh.new()
        n_seg = 24
        rx, rz = 0.190, 0.082
        front_ring, back_ring = [], []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            ca, sa = math.cos(a), math.sin(a)
            # Форма суперэллипса/капсулы (плоский верх и низ, полукруглые бока!)
            px = math.copysign(abs(ca) ** 0.62, ca) * rx
            pz = math.copysign(abs(sa) ** 0.62, sa) * rz
            front_ring.append(bm_ov.verts.new((px,  end_sign * 0.028, pz)))
            back_ring.append(bm_ov.verts.new((px, -end_sign * 0.048, pz)))
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm_ov.faces.new((front_ring[k], front_ring[k2], back_ring[k2], back_ring[k]))
        bm_ov.faces.new(front_ring)
        bm_ov.faces.new(list(reversed(back_ring)))
        create_mesh_object(f"Nose{tag}_HeadlightBezel_{slbl}", bm_ov, mat_name="gloss_black",
                           col=col, parent=parent, smooth=True, edge_split_deg=35.0,
                           location=(sx * 0.705, end_sign * y_hl, z_hl))

    # 4. Центральный компактный ребристый резиновый буфер (точно как на c02, c03, c06!)
    y_buf = S.nose_y_profile(0.515) + 0.036
    make_box(f"Nose{tag}_RubberBuffer_Body", (0.480, 0.115, 0.145),
             location=(0.0, end_sign * y_buf, 0.515), bevel=0.018,
             mat_name="rubber_black", col=col, parent=parent)
    for bi in range(3):
        make_box(f"Nose{tag}_RubberBuffer_Rib{bi+1}", (0.460, 0.030, 0.022),
                 location=(0.0, end_sign * (y_buf + 0.052), 0.475 + bi * 0.040), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # 5. Чёрная подоконная рама лобового проёма (БЕЗ СТЕКЛА!) + верхняя рама под табло
    y_ws_b = S.nose_y_profile(1.015)
    make_box(f"Nose{tag}_WindshieldSealBot", (1.84, 0.095, 0.055),
             location=(0.0, end_sign * (y_ws_b - 0.025), 1.005), bevel=0.006,
             mat_name="rubber_black", col=col, parent=parent)
    y_ws_t = S.nose_y_profile(2.440)
    make_box(f"Nose{tag}_WindshieldSealTop", (1.79, 0.095, 0.052),
             location=(0.0, end_sign * (y_ws_t - 0.025), 2.455), bevel=0.006,
             mat_name="rubber_black", col=col, parent=parent)

    # 6. Большой верхний короб LED-табло маршрута (Z = 2.46 .. 2.98)
    z_dest = [2.460, 2.72, 2.985]
    _add_prism_from_z_profile(
        f"Nose{tag}_DestBox",
        lambda z: -(S.nose_half_width(S.nose_y_profile(z), z) - 0.012),
        lambda z:  (S.nose_half_width(S.nose_y_profile(z), z) - 0.012),
        S.nose_y_profile, z_dest, "gloss_black", col, parent,
        y_back_fn=lambda z: S.nose_y_profile(z) - 0.240, end_sign=end_sign
    )
    # Само светящееся оранжевое LED-табло '8 DriveSim Transit · Zentrum' (вмонтировано спереди в короб!)
    bm_led = bmesh.new()
    z0_l, z1_l = 2.530, 2.925
    y0_l = end_sign * (S.nose_y_profile(z0_l) + 0.005)
    y1_l = end_sign * (S.nose_y_profile(z1_l) + 0.005)
    hw_l = 0.775
    v0 = bm_led.verts.new((-hw_l, y0_l, z0_l))
    v1 = bm_led.verts.new(( hw_l, y0_l, z0_l))
    v2 = bm_led.verts.new(( hw_l, y1_l, z1_l))
    v3 = bm_led.verts.new((-hw_l, y1_l, z1_l))
    if end_sign > 0:
        bm_led.faces.new((v1, v0, v3, v2))
    else:
        bm_led.faces.new((v0, v1, v2, v3))
    led_obj = create_mesh_object(f"Nose{tag}_LED_Matrix", bm_led, mat_name="led_front_8",
                                 col=col, parent=parent, smooth=False)
    # Если смотрим на +Y снаружи (спереди кабины A), левый край кадра — это +X, правый — -X!
    # Поэтому для +Y flip_x=True, для -Y flip_x=False, чтобы текст читался СЛЕВА НАПРАВО!
    assign_planar_uv(led_obj.data, axis="Y", flip_x=(end_sign > 0), flip_y=False)

    # 7. Белый козырёк над табло и передний скос крышного кожуха (Z = 2.97 .. 3.30)
    z_cap = [2.970, 3.040, 3.180, S.Z_ROOF_SHROUD]
    _add_prism_from_z_profile(
        f"Nose{tag}_RoofCap",
        lambda z: -(S.nose_half_width(S.nose_y_profile(z), z) - 0.015),
        lambda z:  (S.nose_half_width(S.nose_y_profile(z), z) - 0.015),
        S.nose_y_profile, z_cap, "paint_polar_white", col, parent,
        y_back_fn=lambda z: S.Y_NOSE_TAPER_START - 0.030, end_sign=end_sign
    )
    # Внутренний козырёк потолка кабины (связывает короб табло с основной крышей!)
    make_box(f"Nose{tag}_CabCeiling", (1.92, 1.32, 0.080),
             location=(0.0, end_sign * 13.18, 2.945),
             mat_name="interior_ceiling_light", col=col, parent=parent)


def _build_section_straight_shell(sec_name, y_rear, y_front, doors_in_sec, col, parent, bogie_skirt_y=None):
    """Строит прямую часть кузова секции (A, B или C) между y_rear и y_front:
    - Нижняя тёмно-синяя полоса (фальшборт), голубая полоса, белая подоконная панель;
    - Огромные открытые панорамные окна БЕЗ стёкол с чёрными стойками и верхними форточными перемычками;
    - 4 дверных портала (по 2 бортам, для дверей в этой секции);
    - Надоконный белый фриз, палуба крыши, потолок салона и боковые крышные кожухи-фальшборты!
    """
    length = y_front - y_rear
    yc = 0.5 * (y_rear + y_front)

    # Вычисляем сплошные (не-дверные) продольные интервалы на этой секции
    doors_sorted = sorted(doors_in_sec, key=lambda d: d[2])
    solid_spans = []
    cur = y_rear
    for dtag, dsec, dy0, dy1, dyc in doors_sorted:
        if dy0 > cur + 0.02:
            solid_spans.append((cur, dy0))
        cur = dy1
    if y_front > cur + 0.02:
        solid_spans.append((cur, y_front))

    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        # 1. Сплошные нижние борта между дверьми (Z = 0.205 .. 1.020)
        for idx, (ya, yb) in enumerate(solid_spans):
            # Если в этом интервале есть съёмная сервисная крышка над тележкой A (для 09_wheel_brake!),
            # разрежем нижнюю синюю юбку на сегменты, чтобы именно панель над тележкой A была отдельным объектом!
            sub_spans = [(ya, yb, False)]
            if bogie_skirt_y is not None:
                by0, by1 = bogie_skirt_y
                if by0 > ya + 0.05 and by1 < yb - 0.05:
                    sub_spans = [(ya, by0, False), (by0, by1, True), (by1, yb, False)]
            for sidx, (sa, sb, is_bogie_panel) in enumerate(sub_spans):
                slen = sb - sa
                syc = 0.5 * (sa + sb)
                pname_blue = (f"Body_{sec_name}_BogieSkirt_{slbl}" if is_bogie_panel
                              else f"Body_{sec_name}_{slbl}_Blue_{idx}_{sidx}")
                # Нижний тёмно-синий фальшборт
                make_box(pname_blue, (S.Z_WALL_THICK, slen + 0.008, S.Z_BLUE_TOP - S.Z_SKIRT_BOT),
                         location=(sx * (S.HALF_W - S.Z_WALL_THICK * 0.5), syc, 0.5 * (S.Z_SKIRT_BOT + S.Z_BLUE_TOP)),
                         bevel=0.004, mat_name="livery_drivesim_blue", col=col, parent=parent)

            # Небесно-голубая продольная полоса (Z = 0.620 .. 0.790)
            slen_full = yb - ya
            syc_full = 0.5 * (ya + yb)
            make_box(f"Body_{sec_name}_{slbl}_Cyan_{idx}", (S.Z_WALL_THICK + 0.004, slen_full + 0.008, S.Z_CYAN_TOP - S.Z_BLUE_TOP + 0.008),
                     location=(sx * (S.HALF_W - S.Z_WALL_THICK * 0.5), syc_full, 0.5 * (S.Z_BLUE_TOP + S.Z_CYAN_TOP)),
                     bevel=0.003, mat_name="livery_drivesim_cyan", col=col, parent=parent)
            # Белая подоконная полоса (Z = 0.790 .. 1.020)
            make_box(f"Body_{sec_name}_{slbl}_WhiteLow_{idx}", (S.Z_WALL_THICK, slen_full + 0.008, S.Z_WIN_BOT - S.Z_CYAN_TOP + 0.010),
                     location=(sx * (S.HALF_W - S.Z_WALL_THICK * 0.5), syc_full, 0.5 * (S.Z_CYAN_TOP + S.Z_WIN_BOT)),
                     bevel=0.004, mat_name="paint_polar_white", col=col, parent=parent)
            # Внутренняя светлая стенка под окном (над моторными тележками начинается от Z_FLOOR_HIGH!)
            z_in_bot = S.Z_FLOOR_HIGH if (sec_name in ("A", "C") and abs(syc_full) > S.Y_STEP_A - 0.1) else S.Z_FLOOR_LOW
            make_box(f"Body_{sec_name}_{slbl}_InnerWall_{idx}", (0.018, slen_full + 0.004, S.Z_WIN_BOT - z_in_bot + 0.02),
                     location=(sx * (S.HALF_W - S.Z_WALL_THICK - 0.004), syc_full, 0.5 * (z_in_bot + S.Z_WIN_BOT)),
                     mat_name="interior_wall_light", col=col, parent=parent)

            # Чёрный резиновый уплотнитель по низу и верху панорамного оконного проёма
            make_box(f"Body_{sec_name}_{slbl}_WinSealBot_{idx}", (0.078, slen_full + 0.008, 0.032),
                     location=(sx * (S.HALF_W - 0.036), syc_full, S.Z_WIN_BOT + 0.012),
                     bevel=0.004, mat_name="rubber_black", col=col, parent=parent)
            make_box(f"Body_{sec_name}_{slbl}_WinSealTop_{idx}", (0.078, slen_full + 0.008, 0.032),
                     location=(sx * (S.HALF_W - 0.036), syc_full, S.Z_WIN_TOP - 0.012),
                     bevel=0.004, mat_name="rubber_black", col=col, parent=parent)

            # Фирменная горизонтальная перемычка верхних форточек (Z = 2.020 — узнаваемо как на c01, c02, c03!)
            if slen_full > 0.35:
                make_box(f"Body_{sec_name}_{slbl}_Transom_{idx}", (0.034, slen_full + 0.008, 0.032),
                         location=(sx * (S.HALF_W - 0.028), syc_full, S.Z_TRANSOM),
                         bevel=0.003, mat_name="trim_black_matte", col=col, parent=parent)

            # Узкие чёрные межоконные стойки (шаг ~1.45 м — открытые панорамные окна БЕЗ стёкол!)
            n_bays = max(1, int(round(slen_full / 1.48)))
            for bi in range(n_bays + 1):
                py = ya + (bi / n_bays) * slen_full
                is_edge = (bi == 0 or bi == n_bays)
                p_w = 0.095 if is_edge else 0.068
                mat_p = "paint_polar_white" if (is_edge and (abs(py - y_rear) < 0.05 or abs(py - y_front) < 0.05)) else "trim_black_matte"
                make_box(f"Body_{sec_name}_{slbl}_Pillar_{idx}_{bi}", (0.072, p_w, S.Z_WIN_TOP - S.Z_WIN_BOT + 0.04),
                         location=(sx * (S.HALF_W - 0.035), py, 0.5 * (S.Z_WIN_BOT + S.Z_WIN_TOP)),
                         bevel=0.004, mat_name=mat_p, col=col, parent=parent)

        # 2. Портальные дверные коробки (чёрный уплотнитель + порог + верхняя направляющая прислонно-сдвижных дверей)
        for dtag, dsec, dy0, dy1, dyc in doors_sorted:
            # Нижний порог дверного проёма (ровно на уровне низкого пола Z = 0.35!)
            make_box(f"DoorFrame_{dtag}_{slbl}_Sill", (0.120, S.DOOR_WIDTH + 0.06, 0.115),
                     location=(sx * (S.HALF_W - 0.058), dyc, S.Z_FLOOR_LOW - 0.058),
                     bevel=0.005, mat_name="trim_black_matte", col=col, parent=parent)
            # Боковые стойки портала двери
            for e_lbl, ey in [("R", dy0), ("F", dy1)]:
                make_box(f"DoorFrame_{dtag}_{slbl}_Post_{e_lbl}", (0.082, 0.052, S.Z_WIN_TOP - S.Z_SKIRT_BOT + 0.04),
                         location=(sx * (S.HALF_W - 0.038), ey, 0.5 * (S.Z_SKIRT_BOT + S.Z_WIN_TOP)),
                         bevel=0.004, mat_name="rubber_black", col=col, parent=parent)
            # Верхняя рельсовая направляющая прислонно-сдвижного механизма
            make_box(f"DoorFrame_{dtag}_{slbl}_Rail", (0.092, S.DOOR_WIDTH + 1.15, 0.055),
                     location=(sx * (S.HALF_W - 0.036), dyc, S.Z_WIN_TOP + 0.032),
                     bevel=0.004, mat_name="trim_black_matte", col=col, parent=parent)

        # 3. Непрерывный верхний белый фриз над окнами и дверьми (Z = 2.42 .. 2.98)
        make_box(f"Body_{sec_name}_{slbl}_UpperFrieze", (S.Z_WALL_THICK + 0.006, length + 0.012, S.Z_ROOF_EDGE - S.Z_WIN_TOP + 0.012),
                 location=(sx * (S.HALF_W - S.Z_WALL_THICK * 0.5), yc, 0.5 * (S.Z_WIN_TOP + S.Z_ROOF_EDGE)),
                 bevel=0.006, mat_name="paint_polar_white", col=col, parent=parent)
        # Небесно-голубая продольная полоса вверху борта под крышей
        make_box(f"Body_{sec_name}_{slbl}_TopCyanStripe", (0.016, length + 0.010, 0.068),
                 location=(sx * (S.HALF_W + 0.002), yc, S.Z_ROOF_EDGE - 0.040),
                 bevel=0.002, mat_name="livery_drivesim_cyan", col=col, parent=parent)
        # Крышная надстройка-кожух (фальшборт во всю длину крыши секции, прячет крышное оборудование!)
        make_box(f"Body_{sec_name}_{slbl}_RoofShroud", (0.056, length + 0.010, S.Z_ROOF_SHROUD - S.Z_ROOF_EDGE + 0.025),
                 location=(sx * (S.HALF_W - 0.035), yc, 0.5 * (S.Z_ROOF_EDGE + S.Z_ROOF_SHROUD)),
                 bevel=0.008, mat_name="paint_polar_white", col=col, parent=parent)
        make_box(f"Body_{sec_name}_{slbl}_RoofShroudTrim", (0.062, length + 0.012, 0.026),
                 location=(sx * (S.HALF_W - 0.035), yc, S.Z_ROOF_SHROUD - 0.010),
                 bevel=0.004, mat_name="livery_drivesim_blue", col=col, parent=parent)

    # 4. Основная палуба крыши (Z = 2.98 .. 3.04) и светлый потолок салона внутри!
    make_box(f"Body_{sec_name}_RoofDeck", (S.WIDTH - 0.08, length + 0.016, 0.075),
             location=(0.0, yc, S.Z_ROOF_DECK - 0.028),
             bevel=0.006, mat_name="roof_deck_grey", col=col, parent=parent)
    make_box(f"Body_{sec_name}_CeilingPanel", (S.WIDTH - 0.14, length - 0.02, 0.045),
             location=(0.0, yc, S.Z_ROOF_EDGE - 0.065),
             mat_name="interior_ceiling_light", col=col, parent=parent)

    # Центральный продольный светильник-плафон в потолке салона
    make_box(f"Body_{sec_name}_CeilingLightStrip", (0.28, length - 0.30, 0.022),
             location=(0.0, yc, S.Z_ROOF_EDGE - 0.092),
             bevel=0.004, mat_name="salon_light_strip", col=col, parent=parent)


def _build_corrugated_bellows(tag, y_rear, y_front, col, parent):
    """Строит реалистичную гофрированную гармошку-сочленение (AB или BC) с 11 объёмными складками
    по полному замкнутому периметру (бока + крыша + подножие) и мощными торцевыми портальными рамами!
    """
    n_pleats = 11
    length = y_front - y_rear
    dy = length / n_pleats

    # Мощные торцевые стальные портальные рамы на границах секций (обеспечивают 100% стык с кузовами!)
    for e_lbl, ey in [("Rear", y_rear), ("Front", y_front)]:
        # Левая/правая боковины портальной рамы
        for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
            make_box(f"Bellows_{tag}_Frame_{e_lbl}_{slbl}", (0.140, 0.090, S.Z_ROOF_SHROUD - S.Z_SKIRT_BOT - 0.06),
                     location=(sx * (S.HALF_W - 0.072), ey, 0.5 * (S.Z_SKIRT_BOT + S.Z_ROOF_SHROUD)),
                     bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent)
        # Верхняя балка портала
        make_box(f"Bellows_{tag}_Frame_{e_lbl}_Top", (S.WIDTH - 0.06, 0.095, 0.140),
                 location=(0.0, ey, S.Z_ROOF_DECK + 0.06),
                 bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent)
        # Нижняя балка портала
        make_box(f"Bellows_{tag}_Frame_{e_lbl}_Bot", (S.WIDTH - 0.10, 0.105, 0.125),
                 location=(0.0, ey, S.Z_FLOOR_LOW - 0.060),
                 bevel=0.006, mat_name="chassis_black", col=col, parent=parent)

    # Гофрированный кожух гармошки (замкнутый толстостенный профиль из 11 складок, плотно внахлёст!)
    bm = bmesh.new()
    # Создаём сечения в точках вершин (crest) и впадин (valley) складок
    n_steps = n_pleats * 2 + 1
    z_bot_o = S.Z_SKIRT_BOT + 0.035
    z_top_o = S.Z_ROOF_SHROUD - 0.045
    hw_o = S.HALF_W - 0.015
    wall_t = 0.095

    # Контур сечения П-образного замкнутого кольца гармошки (внешний + внутренний контур, 8 точек по кольцу)
    def ring_pts(y_val, crest_amp):
        wo = hw_o + crest_amp
        zt = z_top_o + crest_amp * 0.75
        zb = z_bot_o - crest_amp * 0.40
        wi = wo - wall_t
        zti = zt - wall_t
        zbi = S.Z_FLOOR_LOW - 0.010
        outer = [
            (-wo, y_val, zb), ( wo, y_val, zb), ( wo, y_val, zt - 0.08),
            ( wo - 0.08, y_val, zt), (-wo + 0.08, y_val, zt), (-wo, y_val, zt - 0.08),
        ]
        inner = [
            (-wi, y_val, zbi), ( wi, y_val, zbi), ( wi, y_val, zti - 0.06),
            ( wi - 0.06, y_val, zti), (-wi + 0.06, y_val, zti), (-wi, y_val, zti - 0.06),
        ]
        return [bm.verts.new(p) for p in outer], [bm.verts.new(p) for p in inner]

    out_rings, in_rings = [], []
    for k in range(n_steps):
        y_val = y_rear - 0.015 + (length + 0.030) * (k / (n_steps - 1))
        amp = 0.022 if (k % 2 == 1) else -0.022
        ro, ri = ring_pts(y_val, amp)
        out_rings.append(ro)
        in_rings.append(ri)

    n_p = 6
    for k in range(n_steps - 1):
        for p in range(n_p):
            p2 = (p + 1) % n_p
            bm.faces.new((out_rings[k][p], out_rings[k][p2], out_rings[k + 1][p2], out_rings[k + 1][p]))
            bm.faces.new((in_rings[k + 1][p], in_rings[k + 1][p2], in_rings[k][p2], in_rings[k][p]))
    # Торцы гармошки (замыкают объём)
    for p in range(n_p):
        p2 = (p + 1) % n_p
        bm.faces.new((out_rings[0][p2], out_rings[0][p], in_rings[0][p], in_rings[0][p2]))
        bm.faces.new((out_rings[-1][p], out_rings[-1][p2], in_rings[-1][p2], in_rings[-1][p]))

    create_mesh_object(f"Bellows_{tag}_CorrugatedSkin", bm, mat_name="bellows_grey_rubber",
                       col=col, parent=parent, smooth=True, edge_split_deg=32.0)


def _build_sliding_plug_doors(root, col):
    """Строит ВСЕ 8 двустворчатых прислонно-сдвижных дверей (4 по правому +X, 4 по левому -X борту = 16 створок!).
    Каждая створка имеет:
    - Фирменную окраску DriveSim Transit (синий низ + голубая полоса + белый верх) с открытым оконным проёмом БЕЗ стекла;
    - Чёрный резиновый уплотнитель по периметру и на линии смыкания створок;
    - Верхний и нижний выдвижной рычаг-консоль прислонно-сдвижного механизма;
    - Внутренний жёлтый поручень на створке и наружную/внутреннюю жёлтую кнопку запроса открытия двери!
    Возвращает словарь пивотов всех 16 створок для драйверов open_door_FL/FR/RL/RR.
    """
    door_pivots = {}
    leaf_h = S.Z_WIN_TOP - S.Z_SKIRT_BOT - 0.025
    z_bot = S.Z_SKIRT_BOT + 0.015
    z_top = z_bot + leaf_h
    z_win0 = S.Z_WIN_BOT + 0.010
    z_win1 = S.Z_WIN_TOP - 0.065

    for sx, slbl in [(1.0, "R"), (-1.0, "L")]:
        for dtag, dsec, dy0, dy1, dyc in S.DOORS_SPEC:
            for leaf_lbl, y_leaf_c, dir_y in [("F", dyc + S.DOOR_LEAF_W * 0.5, 1.0),
                                               ("R", dyc - S.DOOR_LEAF_W * 0.5, -1.0)]:
                pkey = f"Door_{slbl}_{dtag}_{leaf_lbl}"
                # Пивот створки в её исходной закрытой позиции (поверхность борта)
                piv = make_empty(f"{pkey}_Pivot",
                                 location=(sx * (S.HALF_W - 0.024), y_leaf_c, 0.5 * (z_bot + z_top)),
                                 col=col, parent=root, size=0.08)
                door_pivots[pkey] = (piv, sx, dir_y)

                # Все координаты створки локально относительно piv (где Z=0 — центр створки по высоте)
                zc = 0.5 * (z_bot + z_top)
                lw = S.DOOR_LEAF_W - 0.008
                thick = 0.048

                # Нижняя панель створки (синий + голубой + белый под окном)
                make_box(f"{pkey}_BlueBot", (thick, lw, S.Z_BLUE_TOP - z_bot),
                         location=(0.0, 0.0, 0.5 * (z_bot + S.Z_BLUE_TOP) - zc),
                         bevel=0.004, mat_name="livery_drivesim_blue", col=col, parent=piv)
                make_box(f"{pkey}_CyanMid", (thick + 0.003, lw, S.Z_CYAN_TOP - S.Z_BLUE_TOP + 0.006),
                         location=(0.0, 0.0, 0.5 * (S.Z_BLUE_TOP + S.Z_CYAN_TOP) - zc),
                         bevel=0.003, mat_name="livery_drivesim_cyan", col=col, parent=piv)
                make_box(f"{pkey}_WhiteSill", (thick, lw, z_win0 - S.Z_CYAN_TOP + 0.008),
                         location=(0.0, 0.0, 0.5 * (S.Z_CYAN_TOP + z_win0) - zc),
                         bevel=0.004, mat_name="paint_polar_white", col=col, parent=piv)

                # Верхняя перекладина створки над окном
                make_box(f"{pkey}_TopBar", (thick, lw, z_top - z_win1 + 0.010),
                         location=(0.0, 0.0, 0.5 * (z_win1 + z_top) - zc),
                         bevel=0.004, mat_name="paint_polar_white", col=col, parent=piv)

                # Вертикальные стойки створки (оставляют чистый открытый оконный проём БЕЗ стекла!)
                stile_w = 0.066
                for st_lbl, sy_off in [("Outer", dir_y * (lw * 0.5 - stile_w * 0.5)),
                                       ("Meet", -dir_y * (lw * 0.5 - stile_w * 0.5))]:
                    make_box(f"{pkey}_Stile_{st_lbl}", (thick, stile_w, z_win1 - z_win0 + 0.025),
                             location=(0.0, sy_off, 0.5 * (z_win0 + z_win1) - zc),
                             bevel=0.004, mat_name="paint_polar_white", col=col, parent=piv)

                # Чёрная резиновая кромка смыкания створок (защита от защемления!)
                make_box(f"{pkey}_RubberMeetEdge", (thick + 0.008, 0.024, leaf_h - 0.01),
                         location=(0.0, -dir_y * (lw * 0.5 - 0.002), 0.0),
                         bevel=0.005, mat_name="rubber_black", col=col, parent=piv)

                # Чёрная рамка-уплотнитель внутри оконного проёма створки
                make_box(f"{pkey}_WinSealB", (thick + 0.006, lw - 0.11, 0.022),
                         location=(0.0, 0.0, z_win0 - zc + 0.006), mat_name="rubber_black", col=col, parent=piv)
                make_box(f"{pkey}_WinSealT", (thick + 0.006, lw - 0.11, 0.022),
                         location=(0.0, 0.0, z_win1 - zc - 0.006), mat_name="rubber_black", col=col, parent=piv)

                # Внутренний жёлтый дверной поручень (жёстко крепится в обе стойки створки!)
                make_cylinder(f"{pkey}_InnerGrabBar", radius=0.014, depth=lw - 0.08, axis="Y",
                              location=(-sx * 0.044, 0.0, 1.12 - zc),
                              mat_name="pole_yellow", col=col, parent=piv)
                for b_i, by_s in enumerate([-0.24, 0.24]):
                    make_box(f"{pkey}_GrabBracket_{b_i}", (0.046, 0.024, 0.028),
                             location=(-sx * 0.026, by_s, 1.12 - zc),
                             mat_name="trim_black_matte", col=col, parent=piv)

                # Выдвижной верхний кронштейн-каретка прислонно-сдвижного механизма (связывает створку с рельсом!)
                make_box(f"{pkey}_UpperCarriage", (0.078, 0.110, 0.042),
                         location=(-sx * 0.022, dir_y * (lw * 0.30), z_top - zc + 0.016),
                         bevel=0.004, mat_name="machined_steel", col=col, parent=piv)
                # Нижний направляющий башмак-кронштейн
                make_box(f"{pkey}_LowerGuideArm", (0.068, 0.075, 0.032),
                         location=(-sx * 0.024, dir_y * (lw * 0.34), z_bot - zc + 0.045),
                         bevel=0.003, mat_name="chassis_black", col=col, parent=piv)

                # Наружная жёлтая кнопка открытия двери (с подсветкой, строго на створках у стыка!)
                make_cylinder(f"{pkey}_ExtButtonRing", radius=0.034, depth=0.016, axis="X",
                              location=(sx * (thick * 0.5 + 0.005), -dir_y * (lw * 0.32), 1.18 - zc),
                              mat_name="pole_yellow", col=col, parent=piv)
                make_cylinder(f"{pkey}_ExtButtonCore", radius=0.022, depth=0.018, axis="X",
                              location=(sx * (thick * 0.5 + 0.008), -dir_y * (lw * 0.32), 1.18 - zc),
                              mat_name="btn_green", col=col, parent=piv)

    return door_pivots


def _build_roof_igbt_hatch(root, col):
    """Строит крышный откидной сервисный люк IGBT-контейнера на средней секции B (драйвер open_trunk!)."""
    hatch_piv = make_empty(
        "IGBT_RoofHatch_Pivot",
        location=(S.X_IGBT_HATCH_HINGE, S.Y_IGBT_CENTER, S.Z_IGBT_HATCH_Z),
        col=col, parent=root, size=0.10
    )
    hatch_w = 1.640
    hatch_l = S.Y_IGBT_HATCH_F - S.Y_IGBT_HATCH_R  # 3.300 м
    # Основная крышка люка (опирается на раму контейнера, при open_trunk=1 поднимается на 82°!)
    make_box("IGBT_RoofHatch_Lid", (hatch_w, hatch_l, 0.042),
             location=(hatch_w * 0.5, 0.0, 0.018), bevel=0.008,
             mat_name="paint_polar_white", col=col, parent=hatch_piv)
    # 3 продольных ребра жёсткости сверху и внутренняя силовая рама + утеплитель снизу люка!
    for i, lx in enumerate([0.32, 0.82, 1.32]):
        make_box(f"IGBT_RoofHatch_Rib_{i+1}", (0.085, hatch_l - 0.18, 0.020),
                 location=(lx, 0.0, 0.044), bevel=0.004,
                 mat_name="roof_deck_grey", col=col, parent=hatch_piv)
    make_box("IGBT_RoofHatch_InnerLiner", (hatch_w - 0.14, hatch_l - 0.16, 0.014),
             location=(hatch_w * 0.5, 0.0, -0.005), bevel=0.003,
             mat_name="igbt_box_grey", col=col, parent=hatch_piv)
    for ri, ry in enumerate([-1.05, 0.0, 1.05]):
        make_box(f"IGBT_RoofHatch_InnerCross_{ri+1}", (hatch_w - 0.12, 0.055, 0.024),
                 location=(hatch_w * 0.5, ry, -0.014), bevel=0.003,
                 mat_name="machined_steel", col=col, parent=hatch_piv)
    # Петли люка вдоль X = X_IGBT_HATCH_HINGE (стыкуются с крышным коробом!)
    for hi, hy in enumerate([-1.20, 0.0, 1.20]):
        make_cylinder(f"IGBT_RoofHatch_Hinge_{hi+1}", radius=0.020, depth=0.120, axis="Y",
                      location=(0.0, hy, 0.0), mat_name="machined_steel", col=col, parent=hatch_piv)
    # Замки-ручки на правой кромке люка
    for li, ly in enumerate([-0.95, 0.95]):
        make_box(f"IGBT_RoofHatch_Latch_{li+1}", (0.042, 0.090, 0.026),
                 location=(hatch_w - 0.03, ly, 0.038), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=hatch_piv)

    return hatch_piv


def build_body_and_closures(root):
    """Главная функция сборки 3-секционного кузова DUEWAG NGT 6C (A, B, C), 2 гармошек,
    8 двустворчатых прислонно-сдвижных дверей и крышного сервисного люка IGBT.
    """
    col = get_or_create_collection("01_Body_3Sections_Bellows_Doors")

    doors_A = [d for d in S.DOORS_SPEC if d[1] == "A"]
    doors_B = [d for d in S.DOORS_SPEC if d[1] == "B"]
    doors_C = [d for d in S.DOORS_SPEC if d[1] == "C"]

    # 1. Прямые участки 3 секций (A: +4.275..+12.600, B: -3.425..+3.425, C: -12.600..-4.275)
    _build_section_straight_shell("A", S.Y_A_REAR, S.Y_NOSE_TAPER_START, doors_A, col, root,
                                  bogie_skirt_y=(8.85, 11.55))
    _build_section_straight_shell("B", S.Y_B_REAR, S.Y_B_FRONT, doors_B, col, root)
    _build_section_straight_shell("C", -S.Y_NOSE_TAPER_START, S.Y_C_FRONT, doors_C, col, root)

    # 2. Клиновидные панорамные кабины и маски A (+Y) и C (-Y) строго по фото NGT 6C!
    for tag, esign in [("A", 1.0), ("C", -1.0)]:
        _build_cab_nose_mask(tag, esign, col, root)
        for ssign in (-1.0, 1.0):
            _make_tapered_cab_side_window_surround(tag, esign, ssign, col, root)

    # 3. 2 гофрированные гармошки-сочленения AB и BC
    _build_corrugated_bellows("AB", S.Y_BEL_AB_R, S.Y_BEL_AB_F, col, root)
    _build_corrugated_bellows("BC", S.Y_BEL_BC_R, S.Y_BEL_BC_F, col, root)

    # 4. 8 двустворчатых прислонно-сдвижных дверей (16 створок)
    door_pivots = _build_sliding_plug_doors(root, col)

    # 5. Крышный откидной сервисный люк IGBT-контейнера на секции B
    hatch_piv = _build_roof_igbt_hatch(root, col)

    return {
        "doors": door_pivots,
        "igbt_hatch": hatch_piv,
    }
