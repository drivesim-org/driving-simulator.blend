# -*- coding: utf-8 -*-
"""
Кузов Mercedes-Benz Citaro O 530 (1998 original shape, 1-е поколение, 3-дверный Solo) —
полностью БЕЗ СТЁКОЛ (чистые панорамные оконные проёмы и открытые проёмы створок с чёрными уплотнителями!).

Включает:
- Цельный низкопольный кузов (Z_floor = 0.340 м), внутренние колёсные ниши, потолочный салонный свод,
  силовой каркас, округлую крышу и фирменные скруглённые передние и задние угловые стойки;
- Левый борт (-X) с КУЛЬТОВОЙ ступенчатой линией окна водителя и 6 панорамными окнами + решётками радиатора сзади;
- Правый борт (+X) с 3 сквозными порталами двустворчатых дверей (передняя, средняя с рампой, задняя),
  панорамными окнами и фирменным диагональным задним угловым окном позади 3-й двери;
- Чистую нейтральную ливрею DriveSim Transit (Polarweiß + DriveSim Royal Blue + Sky Cyan полосы);
- Все 6 открываемых/подвижных кузовных элементов с реальными пивотами:
  1) Передняя двустворчатая дверь (open_door_FL) + приводные колонны;
  2) Средняя двустворчатая дверь + откидная рампа для колясок (open_door_FR);
  3) Задняя двустворчатая дверь (open_door_RL);
  4) Левый сервисный люк аккумуляторов + кабина водителя (open_door_RR);
  5) Передний сервисный люк маски со звездой Mercedes (open_hood);
  6) Задняя подъёмная крышка моторного отсека OM 906 hLA (open_trunk) + газовые упоры!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_box, make_cylinder, make_tube_along_points, assign_planar_uv,
    build_grid_bmesh, add_solidify,
)


def _make_dense_ys(y_start, y_end, ny, arch_centers=()):
    """Генерирует массив координат Y с плотным сгущением вокруг колёсных арок для идеально круглых вырезов."""
    step = (y_end - y_start) / max(1, ny - 1)
    pts = [y_start + step * i for i in range(ny)]
    lo_y, hi_y = min(y_start, y_end), max(y_start, y_end)
    for yc, ra in arch_centers:
        for k in range(33):
            ang = math.pi * (k / 32.0)
            ya = yc + ra * math.cos(ang)
            if lo_y + 0.004 < ya < hi_y - 0.004:
                pts.append(ya)
        for edge in (yc - ra - 0.015, yc - ra, yc + ra, yc + ra + 0.015):
            if lo_y + 0.004 < edge < hi_y - 0.004:
                pts.append(edge)
    rev = y_start > y_end
    pts = sorted(pts, reverse=rev)
    dedup = [pts[0]]
    for p in pts[1:]:
        if abs(p - dedup[-1]) > 0.006:
            dedup.append(p)
    if abs(dedup[-1] - y_end) > 0.002:
        dedup.append(y_end)
    return dedup


def _build_side_panel_strip(name, side, y_start, y_end, z_bot_fn, z_top_fn,
                            mat_name, col, parent, ny=36, nz=8, thick=0.045, x_offset=0.0,
                            arch_centers=()):
    """
    Строит объёмную боковую панель кузова (толщиной thick внутрь от наружной обшивки)
    между y_start и y_end с произвольными кривыми z_bot_fn(y) и z_top_fn(y)
    (включая плотно дискретизированные вырезы колёсных арок и ступенчатую поясную линию!).
    """
    bm = bmesh.new()
    ys = _make_dense_ys(y_start, y_end, ny, arch_centers)
    n_y = len(ys)
    out_v = [[None] * nz for _ in range(n_y)]
    in_v = [[None] * nz for _ in range(n_y)]

    for i, y in enumerate(ys):
        zb = z_bot_fn(y)
        zt = max(zb + 0.008, z_top_fn(y))
        for j in range(nz):
            tz = j / (nz - 1)
            z = zb + (zt - zb) * tz
            xo = BS.eval_side_x(z) + x_offset
            xi = xo - thick
            out_v[i][j] = bm.verts.new((side * xo, y, z))
            in_v[i][j] = bm.verts.new((side * xi, y, z))

    for i in range(n_y - 1):
        for j in range(nz - 1):
            if side > 0:
                bm.faces.new((out_v[i][j], out_v[i + 1][j], out_v[i + 1][j + 1], out_v[i][j + 1]))
                bm.faces.new((in_v[i][j + 1], in_v[i + 1][j + 1], in_v[i + 1][j], in_v[i][j]))
            else:
                bm.faces.new((out_v[i][j + 1], out_v[i + 1][j + 1], out_v[i + 1][j], out_v[i][j]))
                bm.faces.new((in_v[i][j], in_v[i + 1][j], in_v[i + 1][j + 1], in_v[i][j + 1]))

    # Закрываем торцы (верх, низ, перед, зад)
    for i in range(n_y - 1):
        bm.faces.new((out_v[i][0], in_v[i][0], in_v[i + 1][0], out_v[i + 1][0]))
        bm.faces.new((out_v[i][-1], out_v[i + 1][-1], in_v[i + 1][-1], in_v[i][-1]))
    for j in range(nz - 1):
        bm.faces.new((out_v[0][j], out_v[0][j + 1], in_v[0][j + 1], in_v[0][j]))
        bm.faces.new((out_v[-1][j], in_v[-1][j], in_v[-1][j + 1], out_v[-1][j + 1]))

    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=38.0)


def _z_arch_floor(y, y_axle, r_arch, z_base):
    """Нижняя кромка панели, аккуратно обходящая колёсную арку."""
    za = BS.wheel_arch_top_z(y, y_axle, r_arch)
    return max(z_base, za) if za is not None else z_base


def _build_livery_side_segment(prefix, side, y0, y1, z_belt_fn, col, parent,
                               check_f_arch=False, check_r_arch=False, ny=48):
    """
    Строит многослойную наружную боковую панель (от юбки до поясной линии)
    с чистой ливреей DriveSim Transit:
      - Чёрный нижний порог (0.265..0.335)
      - Белая полоса Polarweiß (0.335..0.445)
      - Синяя фирменная полоса DriveSim Royal Blue (0.445..0.720)
      - Голубая акцентная полоска DriveSim Sky Cyan (0.720..0.770)
      - Верхняя белая поясная панель Polarweiß (0.770..z_belt_fn(y))
    Аккуратно обходит колёсные арки без артефактов и z-fighting!
    """
    def z_arch(y):
        z = S.Z_SKIRT_BOT
        if check_f_arch:
            z = _z_arch_floor(y, S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, z)
        if check_r_arch:
            z = _z_arch_floor(y, S.Y_REAR_AXLE, S.ARCH_RADIUS_R, z)
        return z

    arches = []
    if check_f_arch:
        arches.append((S.Y_FRONT_AXLE, S.ARCH_RADIUS_F))
    if check_r_arch:
        arches.append((S.Y_REAR_AXLE, S.ARCH_RADIUS_R))

    # 1. Цельная структурная внутренняя/базовая стенка Polarweiß (с плотным вырезом колёсной арки!)
    _build_side_panel_strip(
        f"{prefix}_MainWall", side, y0, y1,
        z_bot_fn=z_arch,
        z_top_fn=z_belt_fn,
        mat_name="paint_polar_white", col=col, parent=parent,
        ny=ny, nz=6, thick=0.055, x_offset=0.0, arch_centers=arches
    )
    # 2. Внутренняя светло-серая облицовка салона поверх внутренней стенки (строго выше колёсной арки!)
    _build_side_panel_strip(
        f"{prefix}_InnerTrim", side, y0 + 0.02, y1 - 0.02,
        z_bot_fn=lambda y: max(S.Z_FLOOR - 0.01, z_arch(y) + 0.04),
        z_top_fn=lambda y: z_belt_fn(y) - 0.015,
        mat_name="interior_wall_light", col=col, parent=parent,
        ny=max(12, ny // 2), nz=3, thick=0.014, x_offset=-0.048, arch_centers=arches
    )

    # 3. Чистые полосы ливреи поверх наружной панели (+3 мм рельефная плёнка, встык без z-fighting!)
    bands = [
        ("SkirtBlack", S.Z_SKIRT_BOT, 0.338, "trim_black_matte", 0.0025),
        ("BlueBand",   0.442,         0.722, "livery_drivesim_blue", 0.0022),
        ("CyanStripe", 0.722,         0.774, "livery_drivesim_cyan", 0.0024),
    ]
    for btag, zb_const, zt_const, bmat, xoff in bands:
        # Проверяем, пересекает ли полоса хоть часть сегмента выше арки и ниже пояса
        ys_test = [y0 + (y1 - y0) * (k / 24.0) for k in range(25)]
        valid_spans = []
        cur = None
        for y in ys_test:
            za = z_arch(y)
            zt_cap = z_belt_fn(y) - 0.01
            lo = max(zb_const, za)
            hi = min(zt_const, zt_cap)
            if hi - lo > 0.012:
                if cur is None:
                    cur = [y, y]
                else:
                    cur[1] = y
            else:
                if cur is not None and abs(cur[1] - cur[0]) > 0.03:
                    valid_spans.append(tuple(cur))
                cur = None
        if cur is not None and abs(cur[1] - cur[0]) > 0.03:
            valid_spans.append(tuple(cur))

        for sidx, (sy0, sy1) in enumerate(valid_spans):
            _build_side_panel_strip(
                f"{prefix}_{btag}_{sidx}", side, sy0, sy1,
                z_bot_fn=lambda y, zb=zb_const: max(zb, z_arch(y)),
                z_top_fn=lambda y, zt=zt_const: min(zt, z_belt_fn(y) - 0.008),
                mat_name=bmat, col=col, parent=parent,
                ny=max(12, int(abs(sy1 - sy0) * 16)), nz=3, thick=0.008, x_offset=xoff, arch_centers=arches
            )

    # 4. Чёрный резиновый уплотнитель по подоконной кромке
    _build_side_panel_strip(
        f"{prefix}_BeltSeal", side, y0, y1,
        z_bot_fn=lambda y: z_belt_fn(y) - 0.016,
        z_top_fn=lambda y: z_belt_fn(y) + 0.016,
        mat_name="rubber_black", col=col, parent=parent,
        ny=max(12, ny // 2), nz=2, thick=0.062, x_offset=0.003
    )


def _build_wheel_arch_surround(name, side, y_axle, r_arch, depth_in, col, parent):
    """Строит чёрную окантовку арки + глубокую внутреннюю колёсную нишу (одинарную спереди, широкую сзади!)."""
    # 1. Наружный чёрный полукруглый кант арки (от нижнего порога 0.265 вверх по дуге, 0 щелей!)
    bm = bmesh.new()
    n_seg = 36
    r_in = r_arch - 0.008
    r_out = r_arch + 0.036
    x_out = side * (S.HALF_W + 0.008)
    x_in = side * (S.HALF_W - 0.055)
    ring_io, ring_oo, ring_ii, ring_oi = [], [], [], []
    # Дуга опускается ниже оси колеса до уровня порога Z_SKIRT_BOT = 0.265!
    ang_ext = math.asin(max(-0.9, min(0.9, (S.TIRE_RADIUS - S.Z_SKIRT_BOT) / r_arch)))
    for k in range(n_seg + 1):
        ang = -ang_ext + (math.pi + 2.0 * ang_ext) * (k / n_seg)
        cy, cz = math.cos(ang), math.sin(ang)
        y_i = y_axle + r_in * cy
        z_i = max(S.Z_SKIRT_BOT, S.TIRE_RADIUS + r_in * cz)
        y_o = y_axle + r_out * cy
        z_o = max(S.Z_SKIRT_BOT, S.TIRE_RADIUS + r_out * cz)
        ring_io.append(bm.verts.new((x_out, y_i, z_i)))
        ring_oo.append(bm.verts.new((x_out, y_o, z_o)))
        ring_ii.append(bm.verts.new((x_in,  y_i, z_i)))
        ring_oi.append(bm.verts.new((x_in,  y_o, z_o)))
    for k in range(n_seg):
        bm.faces.new((ring_io[k], ring_oo[k], ring_oo[k + 1], ring_io[k + 1]))
        bm.faces.new((ring_ii[k], ring_io[k], ring_io[k + 1], ring_ii[k + 1]))
        bm.faces.new((ring_oo[k], ring_oi[k], ring_oi[k + 1], ring_oo[k + 1]))
    create_mesh_object(f"{name}_Lip", bm, mat_name="rubber_black", col=col, parent=parent,
                       smooth=True, edge_split_deg=35.0)

    # 2. Глубокая внутренняя колёсная ниша (арка + внутренняя стенка строго ВНУТРИ колёс, без перекрытия шин!)
    bm2 = bmesh.new()
    x0 = side * (S.HALF_W - 0.042)
    x1 = side * (S.HALF_W - depth_in)
    r_w = r_arch + 0.012
    outer_arc, inner_arc, inner_bot = [], [], []
    for k in range(n_seg + 1):
        ang = -ang_ext + (math.pi + 2.0 * ang_ext) * (k / n_seg)
        y_p = y_axle + r_w * math.cos(ang)
        z_p = max(S.Z_FLOOR_BOT, S.TIRE_RADIUS + r_w * math.sin(ang))
        outer_arc.append(bm2.verts.new((x0, y_p, z_p)))
        inner_arc.append(bm2.verts.new((x1, y_p, z_p)))
        inner_bot.append(bm2.verts.new((x1, y_p, S.Z_FLOOR_BOT)))
    for k in range(n_seg):
        bm2.faces.new((outer_arc[k], inner_arc[k], inner_arc[k + 1], outer_arc[k + 1]))
        bm2.faces.new((inner_arc[k], inner_bot[k], inner_bot[k + 1], inner_arc[k + 1]))
    obj_tub = create_mesh_object(f"{name}_WheelhouseTub", bm2, mat_name="chassis_black", col=col, parent=parent,
                                 smooth=True, edge_split_deg=35.0)
    add_solidify(obj_tub, thickness=0.016, offset=0.0)


def _build_roof_and_cantrails(col, parent):
    """Строит плавно закруглённую крышу O 530, потолочный свод салона, чёрную верхнюю фризу и полосы DriveSim."""
    ny = 44
    nx = 24
    y_min = S.Y_REAR + 0.14
    y_max = S.Y_FRONT - 0.36
    ys = [y_min + (y_max - y_min) * (i / (ny - 1)) for i in range(ny)]

    # 1. Наружная белая крыша (Polarweiß) со скруглёнными краями
    grid_roof = []
    for y in ys:
        row = []
        for j in range(nx):
            tx = -1.0 + 2.0 * (j / (nx - 1))
            x = tx * S.HALF_W
            z = BS.eval_roof_z(x)
            row.append(Vector((x, y, z)))
        grid_roof.append(row)
    bm_r = build_grid_bmesh(grid_roof)
    roof_obj = create_mesh_object("Body_Roof_Shell", bm_r, mat_name="paint_polar_white", col=col, parent=parent,
                                  smooth=True, edge_split_deg=42.0)
    add_solidify(roof_obj, thickness=0.055, offset=-1.0)

    # 2. Внутренний светлый потолок салона + 2 продольных воздуховодных короба с подсветкой
    make_box("Interior_Ceiling_Deck", size=(2.20, 11.15, 0.045),
             location=(0.0, 0.08, 2.745), mat_name="interior_ceiling_white", col=col, parent=parent)
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Interior_Ceiling_Duct_{tag}", size=(0.24, 10.95, 0.16),
                 location=(sx * 1.04, 0.08, 2.665), bevel=0.025,
                 mat_name="interior_wall_light", col=col, parent=parent)
        # Продольные плафоны освещения салона (встроены в потолочные короба!)
        for k in range(6):
            yl = 4.35 - k * 1.65
            make_box(f"Interior_Ceiling_Lamp_{tag}_{k}", size=(0.08, 0.92, 0.025),
                     location=(sx * 0.92, yl, 2.592), bevel=0.005,
                     mat_name="ceiling_lamp_glow", col=col, parent=parent)

    # 3. Верхняя чёрная оконная фриза (Z = 2.38..2.66) + скруглённая белая/синяя верхняя кромка крыши по обоим бортам!
    for side, tag in [(-1, "L"), (1, "R")]:
        _build_side_panel_strip(
            f"Body_UpperFrieze_{tag}", side, S.Y_REAR + 0.12, S.Y_FRONT - 0.22,
            z_bot_fn=lambda y: S.Z_DOOR_TOP,
            z_top_fn=lambda y: S.Z_FRIEZE_TOP,
            mat_name="gloss_black", col=col, parent=parent,
            ny=24, nz=3, thick=0.068, x_offset=0.001
        )
        # Нижний резиновый уплотнитель верхнего края окон
        _build_side_panel_strip(
            f"Body_UpperWindowSeal_{tag}", side, S.Y_REAR + 0.15, S.Y_FRONT - 0.24,
            z_bot_fn=lambda y: S.Z_DOOR_TOP - 0.015,
            z_top_fn=lambda y: S.Z_DOOR_TOP + 0.018,
            mat_name="rubber_black", col=col, parent=parent,
            ny=16, nz=2, thick=0.072, x_offset=0.003
        )
        # Фирменные полосы DriveSim Transit по верхнему закруглению крыши (cantrail)
        _build_side_panel_strip(
            f"Body_Cantrail_Blue_{tag}", side, S.Y_REAR + 0.20, S.Y_FRONT - 0.34,
            z_bot_fn=lambda y: 2.662,
            z_top_fn=lambda y: 2.718,
            mat_name="livery_drivesim_blue", col=col, parent=parent,
            ny=20, nz=3, thick=0.012, x_offset=0.003
        )
        _build_side_panel_strip(
            f"Body_Cantrail_Cyan_{tag}", side, S.Y_REAR + 0.20, S.Y_FRONT - 0.34,
            z_bot_fn=lambda y: 2.718,
            z_top_fn=lambda y: 2.748,
            mat_name="livery_drivesim_cyan", col=col, parent=parent,
            ny=20, nz=2, thick=0.012, x_offset=0.003
        )


def _build_front_end_and_hood(col, parent):
    """
    Строит узнаваемый передок Mercedes-Benz Citaro O 530 (1998 original shape):
    - 3-секционный бампер Polarweiß с нижней синей полосой DriveSim и чёрной юбкой;
    - Левая и правая угловые скулы передка (вокруг фар) и передние скруглённые стойки A;
    - Открывающийся вверх передний сервисный люк (open_hood!) между фарами с 3 фирменными
      горизонтальными рёбрами Citaro (звезда и шильдик CITARO крепятся к нему!);
    - Верхняя белая крышная шапка (лоб) над панорамным лобовым проёмом (БЕЗ СТЕКЛА!);
    - Внутренняя техническая ниша под передним люком (мотор стеклоочистителей, бачок омывателя,
      пневмоблок ABS/EBS и ресивер управления)!
    """
    # 1. 3-секционный передний бампер (Z = 0.265..0.585) — цельный изогнутый по eval_front_y
    nx, nz = 40, 8
    bm_b = bmesh.new()
    ov = [[None] * nz for _ in range(nx)]
    iv = [[None] * nz for _ in range(nx)]
    for i in range(nx):
        tx = -1.0 + 2.0 * (i / (nx - 1))
        x = tx * S.HALF_W
        for j in range(nz):
            tz = j / (nz - 1)
            z = S.Z_SKIRT_BOT + (S.Z_BUMPER_TOP - S.Z_SKIRT_BOT) * tz
            y = BS.eval_front_y(x, z) + 0.010
            ov[i][j] = bm_b.verts.new((x, y, z))
            iv[i][j] = bm_b.verts.new((x * 0.94, y - 0.14, z))
    for i in range(nx - 1):
        for j in range(nz - 1):
            bm_b.faces.new((ov[i][j], ov[i + 1][j], ov[i + 1][j + 1], ov[i][j + 1]))
            bm_b.faces.new((iv[i][j + 1], iv[i + 1][j + 1], iv[i + 1][j], iv[i][j]))
        bm_b.faces.new((ov[i][0], iv[i][0], iv[i + 1][0], ov[i + 1][0]))
        bm_b.faces.new((ov[i][-1], ov[i + 1][-1], iv[i + 1][-1], iv[i][-1]))
    for j in range(nz - 1):
        bm_b.faces.new((ov[0][j], ov[0][j + 1], iv[0][j + 1], iv[0][j]))
        bm_b.faces.new((ov[-1][j], iv[-1][j], iv[-1][j + 1], ov[-1][j + 1]))
    create_mesh_object("Front_Bumper_Main", bm_b, mat_name="paint_polar_white", col=col, parent=parent,
                       smooth=True, edge_split_deg=35.0)

    # Нижняя синяя полоса бампера DriveSim Transit + чёрная нижняя юбка
    for tag, z0, z1, mat_nm, yadd in [
        ("Skirt", 0.265, 0.340, "trim_black_matte", 0.013),
        ("BlueStripe", 0.440, 0.568, "livery_drivesim_blue", 0.013),
    ]:
        bm_s = bmesh.new()
        vv = [[None] * 3 for _ in range(nx)]
        vi = [[None] * 3 for _ in range(nx)]
        for i in range(nx):
            x = (-1.0 + 2.0 * (i / (nx - 1))) * (S.HALF_W - 0.002)
            for j in range(3):
                z = z0 + (z1 - z0) * (j / 2.0)
                y = BS.eval_front_y(x, z) + yadd
                vv[i][j] = bm_s.verts.new((x, y, z))
                vi[i][j] = bm_s.verts.new((x * 0.98, y - 0.016, z))
        for i in range(nx - 1):
            for j in range(2):
                bm_s.faces.new((vv[i][j], vv[i + 1][j], vv[i + 1][j + 1], vv[i][j + 1]))
            bm_s.faces.new((vv[i][0], vi[i][0], vi[i + 1][0], vv[i + 1][0]))
            bm_s.faces.new((vv[i][-1], vv[i + 1][-1], vi[i + 1][-1], vi[i][-1]))
        create_mesh_object(f"Front_Bumper_{tag}", bm_s, mat_name=mat_nm, col=col, parent=parent,
                           smooth=True, edge_split_deg=35.0)

    # Разделительные вертикальные швы 3-секционного бампера на |X|=0.76
    for sx, tag in [(-1, "L"), (1, "R")]:
        x_s = sx * 0.76
        y_s = BS.eval_front_y(x_s, 0.43) + 0.006
        make_box(f"Front_Bumper_SplitSeam_{tag}", size=(0.012, 0.025, 0.320),
                 location=(x_s, y_s, 0.425), mat_name="rubber_black", col=col, parent=parent)

    # 2. Левый и правый угловые обтекатели маски (от бампера 0.585 до низа лобового 1.185, по бокам от люка |X|=0.69..1.275)
    # С аккуратной нишей под каплевидную фару Citaro 1998 (|X|=0.72..1.19, Z=0.605..0.785)!
    for sx, tag in [(-1, "L"), (1, "R")]:
        # Верхняя скула НАД фарой (Z = 0.785..1.185, |X| = 0.68..1.275)
        bm_c = bmesh.new()
        nx_c, nz_c = 16, 8
        ov = [[None] * nz_c for _ in range(nx_c)]
        iv = [[None] * nz_c for _ in range(nx_c)]
        for i in range(nx_c):
            ax = 0.680 + (S.HALF_W - 0.680) * (i / (nx_c - 1))
            x = sx * ax
            for j in range(nz_c):
                z = 0.780 + (S.Z_WS_BOT - 0.780) * (j / (nz_c - 1))
                y = BS.eval_front_y(x, z)
                ov[i][j] = bm_c.verts.new((x, y, z))
                iv[i][j] = bm_c.verts.new((sx * (ax - 0.045), y - 0.085, z))
        for i in range(nx_c - 1):
            for j in range(nz_c - 1):
                bm_c.faces.new((ov[i][j], ov[i + 1][j], ov[i + 1][j + 1], ov[i][j + 1]))
                bm_c.faces.new((iv[i][j + 1], iv[i + 1][j + 1], iv[i + 1][j], iv[i][j]))
            bm_c.faces.new((ov[i][0], iv[i][0], iv[i + 1][0], ov[i + 1][0]))
            bm_c.faces.new((ov[i][-1], ov[i + 1][-1], iv[i + 1][-1], iv[i][-1]))
        for j in range(nz_c - 1):
            bm_c.faces.new((ov[0][j], ov[0][j + 1], iv[0][j + 1], iv[0][j]))
            bm_c.faces.new((ov[-1][j], iv[-1][j], iv[-1][j + 1], ov[-1][j + 1]))
        create_mesh_object(f"Front_Corner_Cheek_{tag}", bm_c, mat_name="paint_polar_white", col=col, parent=parent,
                           smooth=True, edge_split_deg=35.0)

        # Заглушка-корпус позади фары (изогнутая строго позади eval_front_y, чтобы не перекрывать рефлекторы!)
        bm_hb = bmesh.new()
        n_hb = 12
        v_t, v_b = [], []
        for i in range(n_hb):
            ax = 0.695 + (1.205 - 0.695) * (i / (n_hb - 1))
            y_bk = BS.eval_front_y(sx * ax, 0.69) - 0.068
            v_b.append(bm_hb.verts.new((sx * ax, y_bk, 0.590)))
            v_t.append(bm_hb.verts.new((sx * ax, y_bk, 0.790)))
        for i in range(n_hb - 1):
            bm_hb.faces.new((v_b[i], v_b[i + 1], v_t[i + 1], v_t[i]))
        hb_obj = create_mesh_object(f"Front_Headlight_Bucket_{tag}", bm_hb, mat_name="headlight_dark_chrome",
                                    col=col, parent=parent, smooth=True, edge_split_deg=35.0)
        add_solidify(hb_obj, thickness=0.024, offset=-1.0)

        # Плавная внешняя угловая кромка на уровне фары строго по кривой eval_front_y (без ступеньки!)
        bm_op = bmesh.new()
        nx_op, nz_op = 6, 4
        ov_op = [[None] * nz_op for _ in range(nx_op)]
        iv_op = [[None] * nz_op for _ in range(nx_op)]
        for i in range(nx_op):
            ax = 1.192 + (S.HALF_W - 1.192) * (i / (nx_op - 1))
            for j in range(nz_op):
                z = 0.580 + (0.792 - 0.580) * (j / (nz_op - 1))
                y = BS.eval_front_y(sx * ax, z)
                ov_op[i][j] = bm_op.verts.new((sx * ax, y, z))
                iv_op[i][j] = bm_op.verts.new((sx * (ax - 0.04), y - 0.08, z))
        for i in range(nx_op - 1):
            for j in range(nz_op - 1):
                bm_op.faces.new((ov_op[i][j], ov_op[i + 1][j], ov_op[i + 1][j + 1], ov_op[i][j + 1]))
                bm_op.faces.new((iv_op[i][j + 1], iv_op[i + 1][j + 1], iv_op[i + 1][j], iv_op[i][j]))
            bm_op.faces.new((ov_op[i][0], iv_op[i][0], iv_op[i + 1][0], ov_op[i + 1][0]))
            bm_op.faces.new((ov_op[i][-1], ov_op[i + 1][-1], iv_op[i + 1][-1], iv_op[i][-1]))
        create_mesh_object(f"Front_Corner_OuterPillar_{tag}", bm_op, mat_name="paint_polar_white",
                           col=col, parent=parent, smooth=True, edge_split_deg=35.0)

        # Фирменная закруглённая угловая стойка A (от Z = 1.185 до Z = 2.680)!
        bm_a = bmesh.new()
        na_z = 18
        na_x = 8
        ov = [[None] * na_z for _ in range(na_x)]
        iv = [[None] * na_z for _ in range(na_x)]
        for i in range(na_x):
            ax = 1.135 + (S.HALF_W - 1.135) * (i / (na_x - 1))
            x = sx * ax
            for j in range(na_z):
                z = S.Z_WS_BOT - 0.02 + (S.Z_FRIEZE_TOP + 0.03 - (S.Z_WS_BOT - 0.02)) * (j / (na_z - 1))
                y = BS.eval_front_y(x, z)
                ov[i][j] = bm_a.verts.new((x, y, z))
                iv[i][j] = bm_a.verts.new((sx * (ax - 0.055), y - 0.11, z))
        for i in range(na_x - 1):
            for j in range(na_z - 1):
                bm_a.faces.new((ov[i][j], ov[i + 1][j], ov[i + 1][j + 1], ov[i][j + 1]))
                bm_a.faces.new((iv[i][j + 1], iv[i + 1][j + 1], iv[i + 1][j], iv[i][j]))
            bm_a.faces.new((ov[i][0], iv[i][0], iv[i + 1][0], ov[i + 1][0]))
            bm_a.faces.new((ov[i][-1], ov[i + 1][-1], iv[i + 1][-1], iv[i][-1]))
        for j in range(na_z - 1):
            bm_a.faces.new((ov[0][j], ov[0][j + 1], iv[0][j + 1], iv[0][j]))
            bm_a.faces.new((ov[-1][j], iv[-1][j], iv[-1][j + 1], ov[-1][j + 1]))
        create_mesh_object(f"Front_A_Pillar_{tag}", bm_a, mat_name="paint_polar_white", col=col, parent=parent,
                           smooth=True, edge_split_deg=38.0)

        # Чёрный резиновый уплотнитель по краю стойки A
        pts_seal = [
            Vector((sx * 1.135, BS.eval_front_y(sx * 1.135, z) - 0.015, z))
            for z in [S.Z_WS_BOT + k * (S.Z_FRIEZE_TOP - S.Z_WS_BOT) / 10.0 for k in range(11)]
        ]
        make_tube_along_points(f"Front_WS_Seal_{tag}", pts_seal, radius=0.022, segments=10, samples=16,
                               mat_name="rubber_black", col=col, parent=parent)

    # Нижний и верхний резиновые уплотнители панорамного лобового проёма (БЕЗ СТЕКЛА!)
    pts_bot = [Vector((x, BS.eval_front_y(x, S.Z_WS_BOT) - 0.010, S.Z_WS_BOT))
               for x in [-1.14 + 2.28 * (k / 14.0) for k in range(15)]]
    make_tube_along_points("Front_WS_Seal_Bot", pts_bot, radius=0.024, segments=10, samples=20,
                           mat_name="rubber_black", col=col, parent=parent)
    pts_top = [Vector((x, BS.eval_front_y(x, S.Z_FRIEZE_TOP) - 0.010, S.Z_FRIEZE_TOP))
               for x in [-1.14 + 2.28 * (k / 14.0) for k in range(15)]]
    make_tube_along_points("Front_WS_Seal_Top", pts_top, radius=0.024, segments=10, samples=20,
                           mat_name="rubber_black", col=col, parent=parent)

    # 3. Верхняя белая крышная шапка-козырёк лба (Z = 2.66..2.86, плавно переходит в крышу!)
    nx_cap, nz_cap = 32, 10
    bm_cap = bmesh.new()
    ov = [[None] * nz_cap for _ in range(nx_cap)]
    iv = [[None] * nz_cap for _ in range(nx_cap)]
    for i in range(nx_cap):
        x = (-1.0 + 2.0 * (i / (nx_cap - 1))) * S.HALF_W
        z_hi = BS.eval_roof_z(x)
        for j in range(nz_cap):
            tz = j / (nz_cap - 1)
            z = (S.Z_FRIEZE_TOP - 0.01) + (z_hi - (S.Z_FRIEZE_TOP - 0.01)) * tz
            y = BS.eval_front_y(x, z)
            # Заводим задний край шапки на крышу (+5.55), чтобы без щели состыковалась с Body_Roof_Shell
            if j == nz_cap - 1:
                y = S.Y_FRONT - 0.42
            ov[i][j] = bm_cap.verts.new((x, y, z))
            iv[i][j] = bm_cap.verts.new((x * 0.96, y - 0.08, z - 0.045))
    for i in range(nx_cap - 1):
        for j in range(nz_cap - 1):
            bm_cap.faces.new((ov[i][j], ov[i + 1][j], ov[i + 1][j + 1], ov[i][j + 1]))
            bm_cap.faces.new((iv[i][j + 1], iv[i + 1][j + 1], iv[i + 1][j], iv[i][j]))
        bm_cap.faces.new((ov[i][0], iv[i][0], iv[i + 1][0], ov[i + 1][0]))
        bm_cap.faces.new((ov[i][-1], ov[i + 1][-1], iv[i + 1][-1], iv[i][-1]))
    for j in range(nz_cap - 1):
        bm_cap.faces.new((ov[0][j], ov[0][j + 1], iv[0][j + 1], iv[0][j]))
        bm_cap.faces.new((ov[-1][j], iv[-1][j], iv[-1][j + 1], ov[-1][j + 1]))
    create_mesh_object("Front_Roof_Cap", bm_cap, mat_name="paint_polar_white", col=col, parent=parent,
                       smooth=True, edge_split_deg=40.0)

    # 4. Внутренняя перегородка и техническая ниша под передним сервисным люком (open_hood!)
    make_box("Front_Service_Bulkhead", size=(2.26, 0.06, 0.88),
             location=(0.0, 5.56, 0.72), mat_name="chassis_black", col=col, parent=parent)
    make_box("Front_Service_Shelf", size=(1.55, 0.36, 0.03),
             location=(0.0, 5.72, 0.58), mat_name="chassis_frame_grey", col=col, parent=parent)
    # Внутреннее оборудование сервисной ниши (мотор стеклоочистителей, бачок омывателя, кран EBS/ABS!)
    make_cylinder("Front_Wiper_Motor", radius=0.065, depth=0.22, axis="X",
                  location=(0.0, 5.66, 1.02), mat_name="cast_aluminum", col=col, parent=parent)
    make_box("Front_Wiper_LinkageBar", size=(1.15, 0.035, 0.035),
             location=(0.0, 5.71, 1.02), mat_name="machined_steel", col=col, parent=parent)
    make_box("Front_Washer_Tank", size=(0.24, 0.16, 0.28),
             location=(0.44, 5.68, 0.73), bevel=0.02, mat_name="tank_translucent", col=col, parent=parent)
    make_cylinder("Front_Washer_Cap", radius=0.032, depth=0.03, axis="Z",
                  location=(0.44, 5.68, 0.88), mat_name="cap_blue", col=col, parent=parent)
    make_box("Front_EBS_ValveBlock", size=(0.30, 0.14, 0.22),
             location=(-0.38, 5.66, 0.71), bevel=0.015, mat_name="cast_aluminum", col=col, parent=parent)
    make_box("Front_Heater_CoreBox", size=(0.42, 0.18, 0.24),
             location=(0.02, 5.68, 0.71), bevel=0.015, mat_name="trim_black_matte", col=col, parent=parent)

    # 5. Открывающийся вверх ПЕРЕДНИЙ СЕРВИСНЫЙ ЛЮК МАСКИ (open_hood!)
    hood_piv = make_empty("Front_Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=parent, size=0.08)
    px, py, pz = S.PIVOT_HOOD
    nx_h, nz_h = 26, 12
    bm_h = bmesh.new()
    ov = [[None] * nz_h for _ in range(nx_h)]
    iv = [[None] * nz_h for _ in range(nx_h)]
    for i in range(nx_h):
        x = -0.680 + 1.360 * (i / (nx_h - 1))
        for j in range(nz_h):
            z = 0.592 + (1.175 - 0.592) * (j / (nz_h - 1))
            # 3 узнаваемых мягких горизонтальных декоративных ребра на передней маске Citaro O 530 (фото 02/04)!
            rib = 0.0
            for z_rib in (0.76, 0.88, 1.00):
                d = abs(z - z_rib)
                if d < 0.018:
                    rib -= 0.006 * math.cos((d / 0.018) * math.pi * 0.5)
            y = BS.eval_front_y(x, z) + rib
            ov[i][j] = bm_h.verts.new((x - px, y - py, z - pz))
            iv[i][j] = bm_h.verts.new((x - px, y - py - 0.036, z - pz))
    for i in range(nx_h - 1):
        for j in range(nz_h - 1):
            bm_h.faces.new((ov[i][j], ov[i + 1][j], ov[i + 1][j + 1], ov[i][j + 1]))
            bm_h.faces.new((iv[i][j + 1], iv[i + 1][j + 1], iv[i + 1][j], iv[i][j]))
        bm_h.faces.new((ov[i][0], iv[i][0], iv[i + 1][0], ov[i + 1][0]))
        bm_h.faces.new((ov[i][-1], ov[i + 1][-1], iv[i + 1][-1], iv[i][-1]))
    for j in range(nz_h - 1):
        bm_h.faces.new((ov[0][j], ov[0][j + 1], iv[0][j + 1], iv[0][j]))
        bm_h.faces.new((ov[-1][j], iv[-1][j], iv[-1][j + 1], ov[-1][j + 1]))
    create_mesh_object("Front_Service_Hatch_Panel", bm_h, mat_name="paint_polar_white", col=col, parent=hood_piv,
                       smooth=True, edge_split_deg=35.0)

    # Петли переднего люка, стыкующие люк с кузовом
    for sx in (-0.48, 0.48):
        make_box(f"Front_Hood_Hinge_{'L' if sx < 0 else 'R'}", size=(0.045, 0.095, 0.045),
                 location=(sx, -0.045, -0.008), mat_name="chassis_black", col=col, parent=hood_piv)

    return hood_piv


def _build_rear_end_and_engine_lid(col, parent):
    """
    Строит вертикальную корму Mercedes-Benz Citaro O 530 (1998, фото 01!):
    - 3-секционный задний бампер с нишей номера S MB 530;
    - Левая и правая вертикальные угловые колонны с нишами вертикальных 3-секционных фонарей O 530;
    - Большая поднимающаяся вверх крышка моторного отсека OM 906 hLA (open_trunk!) с газовыми упорами;
    - Чёрная декоративная полоса под задним окном (для шильдиков CITARO и Mercedes-Benz);
    - Открытый проём заднего окна (БЕЗ СТЕКЛА!) с резиновым уплотнителем и верхней шапкой крыши!
    """
    # 1. Задний 3-секционный бампер (Z = 0.265..0.585)
    nx, nz = 36, 8
    bm_b = bmesh.new()
    ov = [[None] * nz for _ in range(nx)]
    iv = [[None] * nz for _ in range(nx)]
    for i in range(nx):
        x = (-1.0 + 2.0 * (i / (nx - 1))) * S.HALF_W
        for j in range(nz):
            z = S.Z_SKIRT_BOT + (S.Z_BUMPER_TOP - S.Z_SKIRT_BOT) * (j / (nz - 1))
            y = BS.eval_rear_y(x, z) - 0.010
            # Центральная ниша под задний номер S MB 530 (|X| < 0.30, Z = 0.35..0.52)
            if abs(x) < 0.29 and 0.35 < z < 0.52:
                y += 0.028
            ov[i][j] = bm_b.verts.new((x, y, z))
            iv[i][j] = bm_b.verts.new((x * 0.94, y + 0.14, z))
    for i in range(nx - 1):
        for j in range(nz - 1):
            bm_b.faces.new((ov[i][j + 1], ov[i + 1][j + 1], ov[i + 1][j], ov[i][j]))
            bm_b.faces.new((iv[i][j], iv[i + 1][j], iv[i + 1][j + 1], iv[i][j + 1]))
        bm_b.faces.new((ov[i][0], ov[i + 1][0], iv[i + 1][0], iv[i][0]))
        bm_b.faces.new((ov[i][-1], iv[i][-1], iv[i + 1][-1], ov[i + 1][-1]))
    for j in range(nz - 1):
        bm_b.faces.new((ov[0][j], iv[0][j], iv[0][j + 1], ov[0][j + 1]))
        bm_b.faces.new((ov[-1][j], ov[-1][j + 1], iv[-1][j + 1], iv[-1][j]))
    create_mesh_object("Rear_Bumper_Main", bm_b, mat_name="paint_polar_white", col=col, parent=parent,
                       smooth=True, edge_split_deg=35.0)

    # Нижняя чёрная юбка заднего бампера и синяя полоса строго по наружным углам (без наезда на фонарь/катафот!)
    make_box("Rear_Bumper_LowerSkirt", size=(2.50, 0.12, 0.072),
             location=(0.0, S.Y_REAR + 0.065, 0.300), bevel=0.012,
             mat_name="trim_black_matte", col=col, parent=parent)
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Rear_Bumper_BlueCorner_{tag}", size=(0.24, 0.022, 0.115),
                 location=(sx * 1.09, BS.eval_rear_y(sx * 1.09, 0.50) - 0.006, 0.505),
                 bevel=0.005, mat_name="livery_drivesim_blue", col=col, parent=parent)

    # 2. Левая и правая вертикальные задние угловые стойки (|X| = 0.965..1.275, Z = 0.58..2.68)
    for sx, tag in [(-1, "L"), (1, "R")]:
        bm_p = bmesh.new()
        np_x, np_z = 10, 18
        ov = [[None] * np_z for _ in range(np_x)]
        iv = [[None] * np_z for _ in range(np_x)]
        for i in range(np_x):
            ax = 0.965 + (S.HALF_W - 0.965) * (i / (np_x - 1))
            x = sx * ax
            for j in range(np_z):
                z = S.Z_BUMPER_TOP - 0.01 + (S.Z_FRIEZE_TOP + 0.03 - (S.Z_BUMPER_TOP - 0.01)) * (j / (np_z - 1))
                y = BS.eval_rear_y(x, z)
                ov[i][j] = bm_p.verts.new((x, y, z))
                iv[i][j] = bm_p.verts.new((sx * (ax - 0.045), y + 0.12, z))
        for i in range(np_x - 1):
            for j in range(np_z - 1):
                bm_p.faces.new((ov[i][j + 1], ov[i + 1][j + 1], ov[i + 1][j], ov[i][j]))
                bm_p.faces.new((iv[i][j], iv[i + 1][j], iv[i + 1][j + 1], iv[i][j + 1]))
            bm_p.faces.new((ov[i][0], ov[i + 1][0], iv[i + 1][0], iv[i][0]))
            bm_p.faces.new((ov[i][-1], iv[i][-1], iv[i + 1][-1], ov[i + 1][-1]))
        for j in range(np_z - 1):
            bm_p.faces.new((ov[0][j], iv[0][j], iv[0][j + 1], ov[0][j + 1]))
            bm_p.faces.new((ov[-1][j], ov[-1][j + 1], iv[-1][j + 1], iv[-1][j]))
        create_mesh_object(f"Rear_Corner_Pillar_{tag}", bm_p, mat_name="paint_polar_white", col=col, parent=parent,
                           smooth=True, edge_split_deg=38.0)

    # 3. Чёрная горизонтальная полоса под задним окном (Z = 1.615..1.745, X = -0.97..+0.97)
    make_box("Rear_Badge_BlackBand", size=(1.96, 0.075, 0.135),
             location=(0.0, S.Y_REAR_WALL + 0.035, 1.680), bevel=0.008,
             mat_name="gloss_black", col=col, parent=parent)

    # 4. Задняя верхняя шапка крыши (Z = 2.65..2.86) + уплотнители проёма заднего окна (БЕЗ СТЕКЛА!)
    nx_rc, nz_rc = 28, 8
    bm_rc = bmesh.new()
    ov = [[None] * nz_rc for _ in range(nx_rc)]
    iv = [[None] * nz_rc for _ in range(nx_rc)]
    for i in range(nx_rc):
        x = (-1.0 + 2.0 * (i / (nx_rc - 1))) * S.HALF_W
        z_hi = BS.eval_roof_z(x)
        for j in range(nz_rc):
            tz = j / (nz_rc - 1)
            z = (S.Z_FRIEZE_TOP - 0.01) + (z_hi - (S.Z_FRIEZE_TOP - 0.01)) * tz
            y = BS.eval_rear_y(x, z)
            if j == nz_rc - 1:
                y = S.Y_REAR + 0.18
            ov[i][j] = bm_rc.verts.new((x, y, z))
            iv[i][j] = bm_rc.verts.new((x * 0.96, y + 0.08, z - 0.045))
    for i in range(nx_rc - 1):
        for j in range(nz_rc - 1):
            bm_rc.faces.new((ov[i][j + 1], ov[i + 1][j + 1], ov[i + 1][j], ov[i][j]))
            bm_rc.faces.new((iv[i][j], iv[i + 1][j], iv[i + 1][j + 1], iv[i][j + 1]))
        bm_rc.faces.new((ov[i][0], ov[i + 1][0], iv[i + 1][0], iv[i][0]))
        bm_rc.faces.new((ov[i][-1], iv[i][-1], iv[i + 1][-1], ov[i + 1][-1]))
    for j in range(nz_rc - 1):
        bm_rc.faces.new((ov[0][j], iv[0][j], iv[0][j + 1], ov[0][j + 1]))
        bm_rc.faces.new((ov[-1][j], ov[-1][j + 1], iv[-1][j + 1], iv[-1][j]))
    create_mesh_object("Rear_Roof_Cap", bm_rc, mat_name="paint_polar_white", col=col, parent=parent,
                       smooth=True, edge_split_deg=40.0)

    # Уплотнители открытого заднего окна (X = -0.97..+0.97, Z = 1.74..2.66)
    make_box("Rear_Win_Seal_Bot", size=(1.96, 0.055, 0.032), location=(0.0, S.Y_REAR_WALL + 0.025, S.Z_REAR_WIN_BOT), mat_name="rubber_black", col=col, parent=parent)
    make_box("Rear_Win_Seal_Top", size=(1.96, 0.055, 0.032), location=(0.0, S.Y_REAR_WALL + 0.025, S.Z_FRIEZE_TOP), mat_name="rubber_black", col=col, parent=parent)
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Rear_Win_Seal_{tag}", size=(0.034, 0.055, 0.94),
                 location=(sx * 0.965, S.Y_REAR_WALL + 0.025, 2.20), mat_name="rubber_black", col=col, parent=parent)

    # Силовая переборка моторного отсека спереди от двигателя (отделяет мотор от салона!)
    make_box("Rear_EngineBay_FrontBulkhead", size=(2.38, 0.06, 1.05),
             location=(0.0, -4.70, 0.88), mat_name="chassis_black", col=col, parent=parent)
    make_box("Rear_EngineBay_TopDeck", size=(2.42, 1.24, 0.055),
             location=(0.0, -5.30, 1.38), mat_name="interior_wall_light", col=col, parent=parent)
    # Внутренние левая/правая рамы проёма моторного отсека
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Rear_EngineBay_SideFrame_{tag}", size=(0.06, 1.20, 0.98),
                 location=(sx * 1.18, -5.32, 0.88), mat_name="chassis_frame_grey", col=col, parent=parent)

    # 5. Большая подъёмная ЗАДНЯЯ КРЫШКА МОТОРНОГО ОТСЕКА OM 906 hLA (open_trunk!)
    trunk_piv = make_empty("Rear_EngineLid_Pivot", location=S.PIVOT_TRUNK, col=col, parent=parent, size=0.08)
    px, py, pz = S.PIVOT_TRUNK
    nx_t, nz_t = 24, 12
    bm_t = bmesh.new()
    ov = [[None] * nz_t for _ in range(nx_t)]
    iv = [[None] * nz_t for _ in range(nx_t)]
    for i in range(nx_t):
        x = -0.955 + 1.910 * (i / (nx_t - 1))
        for j in range(nz_t):
            z = 0.592 + (S.Z_REAR_LID_TOP - 0.008 - 0.592) * (j / (nz_t - 1))
            y = BS.eval_rear_y(x, z)
            ov[i][j] = bm_t.verts.new((x - px, y - py, z - pz))
            iv[i][j] = bm_t.verts.new((x - px, y - py + 0.042, z - pz))
    for i in range(nx_t - 1):
        for j in range(nz_t - 1):
            bm_t.faces.new((ov[i][j + 1], ov[i + 1][j + 1], ov[i + 1][j], ov[i][j]))
            bm_t.faces.new((iv[i][j], iv[i + 1][j], iv[i + 1][j + 1], iv[i][j + 1]))
        bm_t.faces.new((ov[i][0], ov[i + 1][0], iv[i + 1][0], iv[i][0]))
        bm_t.faces.new((ov[i][-1], iv[i][-1], iv[i + 1][-1], ov[i + 1][-1]))
    for j in range(nz_t - 1):
        bm_t.faces.new((ov[0][j], iv[0][j], iv[0][j + 1], ov[0][j + 1]))
        bm_t.faces.new((ov[-1][j], ov[-1][j + 1], iv[-1][j + 1], iv[-1][j]))
    create_mesh_object("Rear_Engine_Lid_Panel", bm_t, mat_name="paint_polar_white", col=col, parent=trunk_piv,
                       smooth=True, edge_split_deg=35.0)

    # Полосы DriveSim Transit на задней крышке двигателя (продолжение бортовой ливреи!)
    make_box("Rear_EngineLid_BlueBand", size=(1.90, 0.012, 0.125),
             location=(0.0, -0.022, 0.66 - pz), mat_name="livery_drivesim_blue", col=col, parent=trunk_piv)
    make_box("Rear_EngineLid_CyanStripe", size=(1.90, 0.012, 0.042),
             location=(0.0, -0.022, 0.742 - pz), mat_name="livery_drivesim_cyan", col=col, parent=trunk_piv)
    # Внутренняя шумоизоляция крышки и 2 верхние петли
    make_box("Rear_EngineLid_SoundPad", size=(1.76, 0.024, 0.86),
             location=(0.0, 0.038, 1.09 - pz), mat_name="trim_black_matte", col=col, parent=trunk_piv)
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Rear_EngineLid_Hinge_{tag}", size=(0.055, 0.095, 0.055),
                 location=(sx * 0.72, 0.045, -0.012), mat_name="chassis_black", col=col, parent=trunk_piv)
        # Замки-ручки снизу крышки
        make_box(f"Rear_EngineLid_Latch_{tag}", size=(0.075, 0.018, 0.036),
                 location=(sx * 0.68, -0.020, 0.635 - pz), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=trunk_piv)
        # Вентиляционные жалюзи на крышке двигателя
        for k in range(5):
            make_box(f"Rear_EngineLid_Vent_{tag}_{k}", size=(0.34, 0.016, 0.018),
                     location=(sx * 0.56, -0.022, 0.85 + k * 0.036 - pz),
                     mat_name="trim_black_matte", col=col, parent=trunk_piv)

    return trunk_piv


def _build_double_leaf_bus_door(door_tag, y_front, y_rear, piv_f_loc, piv_r_loc, col, parent):
    """
    Строит настоящую двустворчатую городскую автобусную дверь Mercedes-Benz Citaro O 530 (БЕЗ СТЁКОЛ!):
    - Две поворотные алюминиево-чёрные створки (передняя и задняя) с открытыми оконными проёмами,
      чёрными уплотнителями, резиновым центральным притвором, нижней белой/синей юбкой ливреи,
      внутренними жёлтыми поручнями безопасности и средними поперечинами;
    - Поворотные вертикальные приводные колонны с верхними и нижними рычагами-кривошипами;
    - Порог-ступеньку с жёлтой противоскользящей кромкой и верхний пневмоприводной короб над проёмом!
    """
    y_mid = 0.5 * (y_front + y_rear)
    door_w = y_front - y_rear
    leaf_w = door_w * 0.5 - 0.014

    # Неподвижная рама дверного портала (порог + боковые уплотнители + верхний пневмокороб)
    make_box(f"{door_tag}_ThresholdPlate", size=(0.24, door_w + 0.04, 0.036),
             location=(1.155, y_mid, S.Z_FLOOR - 0.012), mat_name="machined_aluminum", col=col, parent=parent)
    make_box(f"{door_tag}_ThresholdYellowEdge", size=(0.048, door_w, 0.016),
             location=(1.245, y_mid, S.Z_FLOOR + 0.002), mat_name="ramp_yellow_edge", col=col, parent=parent)
    make_box(f"{door_tag}_PneumaticHeaderBox", size=(0.22, door_w + 0.10, 0.165),
             location=(1.155, y_mid, S.Z_DOOR_TOP + 0.085), bevel=0.015,
             mat_name="interior_wall_light", col=col, parent=parent)
    # 2 пневмоцилиндра привода створок на нижней кромке короба (видны на кадре 11_door_card и врезаны в короб!)
    for sy_off, ctag in [(0.26, "F"), (-0.26, "R")]:
        make_cylinder(f"{door_tag}_AirCylinder_{ctag}", radius=0.032, depth=0.34, axis="Y",
                      location=(1.14, y_mid + sy_off, S.Z_DOOR_TOP + 0.012),
                      mat_name="machined_aluminum", col=col, parent=parent)
    # Боковые вертикальные резиновые стойки проёма
    for yp, ptag in [(y_front + 0.012, "F"), (y_rear - 0.012, "R")]:
        make_box(f"{door_tag}_PortalSeal_{ptag}", size=(0.075, 0.034, S.Z_DOOR_TOP - S.Z_SKIRT_BOT),
                 location=(1.245, yp, 0.5 * (S.Z_DOOR_TOP + S.Z_SKIRT_BOT)),
                 mat_name="rubber_black", col=col, parent=parent)

    piv_f = make_empty(f"{door_tag}_LeafF_Pivot", location=piv_f_loc, col=col, parent=parent, size=0.06)
    piv_r = make_empty(f"{door_tag}_LeafR_Pivot", location=piv_r_loc, col=col, parent=parent, size=0.06)

    for piv, sign_y, ltag in [(piv_f, -1.0, "F"), (piv_r, 1.0, "R")]:
        px, py, pz = piv.location
        # Центр створки относительно пивота: вдоль Y смещён на sign_y * (leaf_w / 2)
        yc = sign_y * (leaf_w * 0.5 - 0.012)
        z_bot = 0.305 - pz
        z_top = S.Z_DOOR_TOP - 0.015 - pz
        h_tot = z_top - z_bot
        zc = 0.5 * (z_bot + z_top)

        # Вертикальная приводная колонна (вращается вместе со створкой!) + верхний и нижний рычаги
        make_cylinder(f"{door_tag}_Shaft_{ltag}", radius=0.018, depth=h_tot + 0.08, axis="Z",
                      location=(-0.055, 0.0, zc + 0.02), mat_name="chassis_black", col=col, parent=piv)
        for z_arm, atag in [(z_top - 0.03, "Top"), (z_bot + 0.06, "Bot")]:
            make_box(f"{door_tag}_CrankArm_{ltag}_{atag}", size=(0.085, 0.045, 0.032),
                     location=(-0.022, sign_y * 0.020, z_arm), mat_name="chassis_black", col=col, parent=piv)

        # Внешняя и внутренняя вертикальные стойки рамы створки (чёрный алюминий)
        y_hinge_edge = sign_y * 0.020
        y_meet_edge = sign_y * (leaf_w - 0.030)
        make_box(f"{door_tag}_StileOuter_{ltag}", size=(0.048, 0.052, h_tot),
                 location=(0.004, y_hinge_edge, zc), bevel=0.004, mat_name="gloss_black", col=col, parent=piv)
        make_box(f"{door_tag}_StileMeet_{ltag}", size=(0.048, 0.046, h_tot),
                 location=(0.004, y_meet_edge, zc), bevel=0.004, mat_name="gloss_black", col=col, parent=piv)
        # Широкая мягкая резиновая кромка притвора (защита пальцев пассажиров!)
        make_box(f"{door_tag}_RubberMeet_{ltag}", size=(0.042, 0.038, h_tot - 0.02),
                 location=(0.004, y_meet_edge + sign_y * 0.032, zc), bevel=0.006,
                 mat_name="rubber_black", col=col, parent=piv)

        # Верхняя, средняя поясная и нижняя поперечины створки (верхний и нижний проёмы БЕЗ СТЁКОЛ!)
        make_box(f"{door_tag}_TopRail_{ltag}", size=(0.048, leaf_w, 0.068),
                 location=(0.004, yc, z_top - 0.034), bevel=0.004, mat_name="gloss_black", col=col, parent=piv)
        make_box(f"{door_tag}_MidRail_{ltag}", size=(0.048, leaf_w, 0.058),
                 location=(0.004, yc, 1.060 - pz), bevel=0.004, mat_name="gloss_black", col=col, parent=piv)
        make_box(f"{door_tag}_BotRail_{ltag}", size=(0.048, leaf_w, 0.145),
                 location=(0.004, yc, z_bot + 0.072), bevel=0.004, mat_name="paint_polar_white", col=col, parent=piv)
        # Продолжение чёрного порога и синей/голубой ливреи внизу дверных створок
        make_box(f"{door_tag}_BotSkirt_{ltag}", size=(0.052, leaf_w, 0.052),
                 location=(0.006, yc, z_bot + 0.026), mat_name="trim_black_matte", col=col, parent=piv)
        # Средняя полоса ливреи на нижней части дверной створки (с открытым смотровым проёмом над ней!)
        make_box(f"{door_tag}_LowerKick_{ltag}", size=(0.044, leaf_w - 0.02, 0.340),
                 location=(0.004, yc, 0.600 - pz), mat_name="livery_drivesim_blue", col=col, parent=piv)
        make_box(f"{door_tag}_LowerCyan_{ltag}", size=(0.048, leaf_w - 0.02, 0.046),
                 location=(0.005, yc, 0.750 - pz), mat_name="livery_drivesim_cyan", col=col, parent=piv)

        # Внутренний жёлтый поручень на каждой дверной створке + зелёная кнопка открытия двери снаружи!
        make_tube_along_points(
            f"{door_tag}_InnerGrabRail_{ltag}",
            [(-0.015, y_hinge_edge + sign_y * 0.04, 1.060 - pz),
             (-0.072, y_hinge_edge + sign_y * 0.06, 1.060 - pz),
             (-0.072, y_meet_edge - sign_y * 0.05, 1.060 - pz),
             (-0.015, y_meet_edge - sign_y * 0.03, 1.060 - pz)],
            radius=0.016, segments=10, samples=16, mat_name="handrail_yellow", col=col, parent=piv
        )
        # Внутренняя кнопка аварийного открытия + наружный нажимной пятак на створке
        if ltag == "F":
            make_cylinder(f"{door_tag}_ExtOpenBtn", radius=0.026, depth=0.018, axis="X",
                          location=(0.030, y_meet_edge - sign_y * 0.04, 1.060 - pz),
                          mat_name="door_switch_blue", col=col, parent=piv)

    return piv_f, piv_r


def _build_wheelchair_ramp(col, parent):
    """Откидная ручная/механическая рампа для колясок в проёме средней двери (Door 2, open_door_FR!)."""
    ramp_piv = make_empty("Door2_WheelchairRamp_Pivot", location=S.PIVOT_RAMP, col=col, parent=parent, size=0.06)
    # В сложенном состоянии (val=0) лежит вровень с полом внутри салона (-X от пивота);
    # при открытии Door 2 откидывается наружу (+X, поворот вокруг Y на ~168°!)
    make_box("Door2_Ramp_Deck", size=(0.76, 0.96, 0.022),
             location=(-0.38, 0.0, 0.006), bevel=0.004,
             mat_name="bus_floor_altro", col=col, parent=ramp_piv)
    for sy_e, etag in [(-0.46, "R"), (0.46, "F")]:
        make_box(f"Door2_Ramp_Edge_{etag}", size=(0.76, 0.048, 0.026),
                 location=(-0.38, sy_e, 0.008), mat_name="ramp_yellow_edge", col=col, parent=ramp_piv)
    make_box("Door2_Ramp_TipEdge", size=(0.055, 0.96, 0.024),
             location=(-0.74, 0.0, 0.007), mat_name="ramp_yellow_edge", col=col, parent=ramp_piv)
    make_cylinder("Door2_Ramp_HingePin", radius=0.014, depth=0.96, axis="Y",
                  location=(0.0, 0.0, 0.0), mat_name="machined_steel", col=col, parent=ramp_piv)
    return ramp_piv


def build_body_and_closures(root):
    """Главная функция построения кузова Citaro O 530, всех оконных проёмов (БЕЗ СТЁКОЛ!), 3 дверей и люков."""
    col_body = get_or_create_collection("01_Body_Shell_Citaro")
    col_doors = get_or_create_collection("02_Doors_And_Hatches")

    # 1. Низкопольная палуба (Z_floor = 0.340 м!) с антискользящим покрытием Altro —
    # СТРОГО с вырезами под все 4 колёсные ниши (ни один элемент пола не перекрывает шины 22.5"!)
    floor_zones = [
        ("FrontOverhang", 2.44, 5.62,  3.86),   # перед передней аркой (+3.86..+5.62)
        ("FrontAisle",    1.70, 3.88,  2.66),   # центральный проход МЕЖДУ передними колёсами (|X| <= 0.85!)
        ("MidWheelbase",  2.44, 2.68, -1.98),   # вся широкая база между осями (-1.98..+2.68)
        ("RearAisle",     1.20, -1.96, -3.18),  # центральный проход МЕЖДУ спаренными задними колёсами (|X| <= 0.60!)
        ("RearDoor3Vest", 2.44, -3.16, -4.72),  # площадка у 3-й двери (-4.72..-3.16)
    ]
    for ztag, fw, y_hi, y_lo in floor_zones:
        ym = 0.5 * (y_hi + y_lo)
        fl = y_hi - y_lo
        make_box(f"Body_LowFloor_{ztag}", size=(fw, fl, 0.062),
                 location=(0.0, ym, S.Z_FLOOR - 0.031), mat_name="bus_floor_altro", col=col_body, parent=root)
        # Нижний силовой поддон днища (с открытым проёмом под АКПП сзади слева для вида 17_underbody!)
        if ztag != "RearDoor3Vest":
            make_box(f"Body_Underfloor_{ztag}", size=(fw - 0.02, fl - 0.02, 0.022),
                     location=(0.0, ym, S.Z_FLOOR_BOT), mat_name="chassis_black", col=col_body, parent=root)
        else:
            make_box("Body_Underfloor_RearDoor3Right", size=(1.32, fl - 0.02, 0.022),
                     location=(0.56, ym, S.Z_FLOOR_BOT), mat_name="chassis_black", col=col_body, parent=root)

    # Приподнятый подиум над задним левым моторно-трансмиссионным тоннелем (позади задней арки: Y = -4.72..-3.18!)
    make_box("Body_RearLeft_GearboxPodium", size=(1.12, 1.54, 0.44),
             location=(-0.67, -3.95, S.Z_FLOOR + 0.22), bevel=0.015,
             mat_name="bus_floor_altro", col=col_body, parent=root)

    # Верхние площадки-подиумы НАД колёсными арками (строго ВЫШЕ верха шин Z = 0.96 -> 0 перекрытия колёс!)
    # Подиум опирается на внутреннюю стенку колёсной ниши + передний и задний вертикальные торцы вне арки!
    for sx, stag in [(-1, "L"), (1, "R")]:
        # Передние колёсные подиумы (Z = 0.965..1.035, ширина 0.54 м -> X = ±0.69..±1.23)
        make_box(f"Body_Podium_FrontTop_{stag}", size=(0.56, 1.44, 0.075),
                 location=(sx * 0.95, S.Y_FRONT_AXLE, 0.995), bevel=0.012,
                 mat_name="bus_floor_altro", col=col_body, parent=root)
        make_box(f"Body_Podium_FrontInnerWall_{stag}", size=(0.045, 1.44, 0.66),
                 location=(sx * 0.70, S.Y_FRONT_AXLE, 0.67), mat_name="interior_wall_light", col=col_body, parent=root)
        for dy_w, wtag in [(0.68, "F"), (-0.68, "R")]:
            make_box(f"Body_Podium_FrontEnd_{stag}_{wtag}", size=(0.52, 0.055, 0.66),
                     location=(sx * 0.95, S.Y_FRONT_AXLE + dy_w, 0.67), mat_name="interior_wall_light", col=col_body, parent=root)
        # Задние колёсные подиумы (над двускатными колёсами: Z = 0.965..1.035, ширина 0.68 м -> X = ±0.56..±1.24)
        make_box(f"Body_Podium_RearTop_{stag}", size=(0.68, 1.48, 0.075),
                 location=(sx * 0.89, S.Y_REAR_AXLE, 0.995), bevel=0.012,
                 mat_name="bus_floor_altro", col=col_body, parent=root)
        make_box(f"Body_Podium_RearInnerWall_{stag}", size=(0.045, 1.48, 0.66),
                 location=(sx * 0.56, S.Y_REAR_AXLE, 0.67), mat_name="interior_wall_light", col=col_body, parent=root)
        for dy_w, wtag in [(0.70, "F"), (-0.70, "R")]:
            make_box(f"Body_Podium_RearEnd_{stag}_{wtag}", size=(0.66, 0.055, 0.66),
                     location=(sx * 0.89, S.Y_REAR_AXLE + dy_w, 0.67), mat_name="interior_wall_light", col=col_body, parent=root)

    # Небольшой подиум кабины водителя (на 16 см выше прохода, целиком впереди передней арки Y = 4.18..5.62!)
    make_box("Body_DriverCab_Platform", size=(1.08, 1.44, 0.16),
             location=(-0.68, 4.90, S.Z_FLOOR + 0.08), bevel=0.012,
             mat_name="bus_floor_altro", col=col_body, parent=root)

    # 2. Колёсные арки и внутренние ниши (4 шт.)
    _build_wheel_arch_surround("Arch_FL", -1, S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, 0.44, col_body, root)
    _build_wheel_arch_surround("Arch_FR",  1, S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, 0.44, col_body, root)
    _build_wheel_arch_surround("Arch_RL", -1, S.Y_REAR_AXLE,  S.ARCH_RADIUS_R, 0.68, col_body, root)
    _build_wheel_arch_surround("Arch_RR",  1, S.Y_REAR_AXLE,  S.ARCH_RADIUS_R, 0.68, col_body, root)

    # 3. ЛЕВЫЙ БОРТ (-X): сплошная стена от переднего угла (+5.84) до заднего угла (-5.84)
    # с КУЛЬТОВОЙ ступенчатой линией окна водителя и вырезами передней и задней арок!
    _build_livery_side_segment(
        "SideL_FrontToMid", -1, 5.84, 0.20,
        z_belt_fn=BS.eval_left_belt_z, col=col_body, parent=root,
        check_f_arch=True, check_r_arch=False, ny=76
    )
    _build_livery_side_segment(
        "SideL_MidToRear", -1, 0.22, -5.85,
        z_belt_fn=BS.eval_left_belt_z, col=col_body, parent=root,
        check_f_arch=False, check_r_arch=True, ny=76
    )

    # Тонкие чёрные оконные стойки левого борта (-X): 7 чётких панорамных оконных проёмов (БЕЗ СТЁКОЛ!)
    left_mullions_y = [4.35, 3.95, 2.38, 0.80, -0.78, -2.36, -3.94, -4.45]
    for idx, ym in enumerate(left_mullions_y):
        zb = BS.eval_left_belt_z(ym) - 0.015
        zt = S.Z_DOOR_TOP + 0.02
        w_m = 0.095 if idx in (0, 1) else 0.068
        make_box(f"SideL_WindowMullion_{idx}", size=(0.065, w_m, zt - zb),
                 location=(-(S.HALF_W - 0.028), ym, 0.5 * (zb + zt)),
                 bevel=0.005, mat_name="gloss_black", col=col_body, parent=root)
    # Узкая перемычка форточки водителя
    make_box("SideL_DriverWindow_Divider", size=(0.036, 0.032, S.Z_DOOR_TOP - S.Z_DRIVER_BELT),
             location=(-(S.HALF_W - 0.025), 5.26, 0.5 * (S.Z_DOOR_TOP + S.Z_DRIVER_BELT)),
             mat_name="trim_black_matte", col=col_body, parent=root)

    # Левый внешний сервисный люк отсека АКБ (open_door_RR!) на левом борту (+1.95..+1.15)
    svc_piv = make_empty("Left_ServiceFlap_Pivot", location=S.PIVOT_SVC_FLAP, col=col_doors, parent=root, size=0.06)
    px, py, pz = S.PIVOT_SVC_FLAP
    make_box("Left_SvcFlap_Panel", size=(0.028, 0.78, 0.58),
             location=(-0.004, 0.0, 0.65 - pz), bevel=0.004,
             mat_name="paint_polar_white", col=col_doors, parent=svc_piv)
    make_box("Left_SvcFlap_BlueStripe", size=(0.032, 0.78, 0.278),
             location=(-0.005, 0.0, 0.582 - pz), mat_name="livery_drivesim_blue", col=col_doors, parent=svc_piv)
    make_box("Left_SvcFlap_CyanStripe", size=(0.032, 0.78, 0.052),
             location=(-0.005, 0.0, 0.748 - pz), mat_name="livery_drivesim_cyan", col=col_doors, parent=svc_piv)
    make_box("Left_SvcFlap_Handle", size=(0.018, 0.08, 0.032),
             location=(-0.016, 0.0, 0.42 - pz), mat_name="trim_black_matte", col=col_doors, parent=svc_piv)

    # 4. ПРАВЫЙ БОРТ (+X): 4 кузовные секции между 3 сквозными порталами двустворчатых дверей!
    # Секция A: перед Дверью 1 (+5.84..+5.32) — заниженный передний правый угол
    _build_livery_side_segment(
        "SideR_BeforeDoor1", 1, 5.84, S.DOOR1_Y_FRONT,
        z_belt_fn=lambda y: 0.900 + 0.08 * ((5.84 - y) / 0.52),
        col=col_body, parent=root, ny=16
    )
    # Секция B: между Дверью 1 (+4.12) и Дверью 2 (+0.85), включая переднюю арку (+3.270)!
    _build_livery_side_segment(
        "SideR_BetweenD1D2", 1, S.DOOR1_Y_REAR, S.DOOR2_Y_FRONT,
        z_belt_fn=lambda y: S.Z_BELT, col=col_body, parent=root,
        check_f_arch=True, check_r_arch=False, ny=52
    )
    # Секция C: между Дверью 2 (-0.35) и Дверью 3 (-3.45), включая заднюю арку (-2.575)!
    _build_livery_side_segment(
        "SideR_BetweenD2D3", 1, S.DOOR2_Y_REAR, S.DOOR3_Y_FRONT,
        z_belt_fn=lambda y: S.Z_BELT, col=col_body, parent=root,
        check_f_arch=False, check_r_arch=True, ny=52
    )
    # Секция D: позади Двери 3 (-4.65..-5.85) — с ФИРМЕННЫМ диагональным подъёмом подоконной линии (фото 01!)
    _build_livery_side_segment(
        "SideR_BehindDoor3", 1, S.DOOR3_Y_REAR, -5.85,
        z_belt_fn=BS.eval_right_rear_belt_z, col=col_body, parent=root, ny=26
    )

    # Вертикальные оконные стойки правого борта (между дверями и по краям проёмов, БЕЗ СТЁКОЛ!)
    right_mullions = [
        (S.DOOR1_Y_FRONT + 0.032, 0.96, 0.075),
        (S.DOOR1_Y_REAR  - 0.032, S.Z_BELT, 0.075),
        (2.48,                     S.Z_BELT, 0.068),
        (S.DOOR2_Y_FRONT + 0.032, S.Z_BELT, 0.075),
        (S.DOOR2_Y_REAR  - 0.032, S.Z_BELT, 0.075),
        (-1.90,                    S.Z_BELT, 0.068),
        (S.DOOR3_Y_FRONT + 0.032, S.Z_BELT, 0.075),
        (S.DOOR3_Y_REAR  - 0.032, 1.10, 0.075),
    ]
    for idx, (ym, zb, wm) in enumerate(right_mullions):
        zt = S.Z_DOOR_TOP + 0.02
        make_box(f"SideR_WindowMullion_{idx}", size=(0.065, wm, zt - zb + 0.02),
                 location=(S.HALF_W - 0.028, ym, 0.5 * (zb + zt)),
                 bevel=0.005, mat_name="gloss_black", col=col_body, parent=root)

    # 5. Крыша, внутренний потолок, чёрные верхние фризы и синие полосы скатов
    _build_roof_and_cantrails(col_body, root)

    # 6. Передок (бампер, скулы, стойки A, открывающийся передний люк open_hood)
    hood_piv = _build_front_end_and_hood(col_body, root)

    # 7. Корма (бампер, угловые колонны, заднее окно без стекла, подъёмная крышка двигателя open_trunk)
    trunk_piv = _build_rear_end_and_engine_lid(col_body, root)

    # 8. Все 3 двустворчатые пассажирские двери + выдвижная рампа колясок в средней двери!
    d1_f, d1_r = _build_double_leaf_bus_door(
        "Door1_Front", S.DOOR1_Y_FRONT, S.DOOR1_Y_REAR, S.PIVOT_D1_F, S.PIVOT_D1_R, col_doors, root
    )
    d2_f, d2_r = _build_double_leaf_bus_door(
        "Door2_Mid", S.DOOR2_Y_FRONT, S.DOOR2_Y_REAR, S.PIVOT_D2_F, S.PIVOT_D2_R, col_doors, root
    )
    d3_f, d3_r = _build_double_leaf_bus_door(
        "Door3_Rear", S.DOOR3_Y_FRONT, S.DOOR3_Y_REAR, S.PIVOT_D3_F, S.PIVOT_D3_R, col_doors, root
    )
    ramp_piv = _build_wheelchair_ramp(col_doors, root)

    # Газовые упоры открытой задней крышки двигателя (привязаны к раме моторного отсека)
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_cylinder(f"Rear_Lid_GasStrut_{tag}", radius=0.011, depth=0.46, axis="Z",
                      location=(sx * 0.93, -5.84, 1.32), rotation=(0.15, 0.0, 0.0),
                      mat_name="chassis_black", col=col_doors, parent=root)

    return {
        "Door1_F": d1_f, "Door1_R": d1_r,
        "Door2_F": d2_f, "Door2_R": d2_r, "Ramp": ramp_piv,
        "Door3_F": d3_f, "Door3_R": d3_r,
        "SvcFlap": svc_piv,
        "Hood": hood_piv,
        "Trunk": trunk_piv,
    }
