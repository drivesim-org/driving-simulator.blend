# -*- coding: utf-8 -*-
"""
Построение 3-секционного кузова DUEWAG N8C (1986, длина 26.64 м):
- Секция A (9.72 м), средняя секция C (5.60 м), секция B (9.72 м);
- 2 многоскладчатые гофрированные гармошки сочленения A-C и C-B с внутренними арками;
- Идентичные двусторонние носовая (A) и хвостовая (B) маски с трапециевидным лобовым проёмом БЕЗ СТЕКЛА;
- 8 контрастных жёлтых складных дверей DUEWAG (6 широких 4-створчатых + 2 узкие 2-створчатые)
  с реальным складыванием «книжкой», шахтами ступенек и выдвижными нижними подножками;
- Сервисные крышки (люк chopper на крыше + лючок сцепки) для драйвера open_trunk.
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_box, make_cylinder, make_extruded_profile, make_strut,
    assign_box_uv, assign_planar_uv, make_textured_plate,
)


def _subtract_intervals(y_max, y_min, holes):
    """Вычитает список интервалов [(h_hi, h_lo), ...] из отрезка [y_min, y_max]."""
    segs = [(y_max, y_min)]
    for h_hi, h_lo in holes:
        nxt = []
        for s_hi, s_lo in segs:
            if h_lo >= s_hi or h_hi <= s_lo:
                nxt.append((s_hi, s_lo))
            else:
                if s_hi > h_hi + 1e-4:
                    nxt.append((s_hi, h_hi))
                if h_lo > s_lo + 1e-4:
                    nxt.append((h_lo, s_lo))
        segs = nxt
    return segs


def _build_roof_shell(sec_name, y_hi, y_lo, col, parent):
    """Строит характерную трапециевидную «рубленную» крышу N8C с боковыми голубыми скатами и серой палубой."""
    # Боковые скосы крыши (слева и справа) в небесно-голубом лаке
    for side_sign, stag in ((1.0, "R"), (-1.0, "L")):
        pts_slope = [
            (side_sign * 1.150, S.Z_CANTRAIL - 0.015),
            (side_sign * 1.148, S.Z_CANTRAIL),
            (side_sign * 1.075, 2.900),
            (side_sign * 0.880, S.Z_ROOF_SHLD),
            (side_sign * 0.740, 3.255),
            (side_sign * 0.720, 3.195),
            (side_sign * 0.840, 3.110),
            (side_sign * 1.020, 2.880),
            (side_sign * 1.080, S.Z_CANTRAIL - 0.015),
        ]
        if side_sign < 0:
            pts_slope = list(reversed(pts_slope))
        make_extruded_profile(
            f"RoofSlope_{sec_name}_{stag}", pts_slope, y_lo, y_hi,
            mat_name="paint_sky_blue", col=col, parent=parent, edge_split_deg=32.0
        )

    # Центральная слегка выпуклая палуба крыши (серый защитный лак)
    pts_deck = [
        (-0.745, 3.250),
        (-0.420, 3.288),
        ( 0.000, S.Z_ROOF_PEAK),
        ( 0.420, 3.288),
        ( 0.745, 3.250),
        ( 0.745, 3.175),
        ( 0.000, 3.195),
        (-0.745, 3.175),
    ]
    make_extruded_profile(
        f"RoofDeck_{sec_name}", pts_deck, y_lo, y_hi,
        mat_name="paint_roof_grey", col=col, parent=parent, edge_split_deg=32.0
    )

    # Внутренний потолок салона с коробами вентиляции/освещения по бокам
    pts_ceil = [
        (-1.085, S.Z_CANTRAIL - 0.010),
        (-0.840, 3.105),
        (-0.720, 3.185),
        ( 0.720, 3.185),
        ( 0.840, 3.105),
        ( 1.085, S.Z_CANTRAIL - 0.010),
        ( 1.085, S.Z_CANTRAIL - 0.045),
        ( 0.820, 3.055),
        (-0.820, 3.055),
        (-1.085, S.Z_CANTRAIL - 0.045),
    ]
    make_extruded_profile(
        f"CeilingInner_{sec_name}", pts_ceil, y_lo, y_hi,
        mat_name="interior_ceiling_white", col=col, parent=parent, edge_split_deg=35.0
    )

    # Непрерывный наружный водосточный желобок (кант на уровне Z_CANTRAIL)
    for side_sign, stag in ((1.0, "R"), (-1.0, "L")):
        make_box(
            f"RoofGutter_{sec_name}_{stag}",
            size=(0.024, y_hi - y_lo, 0.028),
            location=(side_sign * 1.156, 0.5 * (y_hi + y_lo), S.Z_CANTRAIL),
            bevel=0.004, mat_name="trim_black_matte", col=col, parent=parent
        )


def _build_side_wall(sec_name, side_sign, y_hi, y_lo, doors, windows, col, parent):
    """Строит один борт секции с точными проёмами дверей, окнами БЕЗ стёкол, резинками и ливреей."""
    stag = "R" if side_sign > 0 else "L"
    x_out = side_sign * S.HALF_W         # ±1.150
    x_mid = side_sign * (S.HALF_W - 0.032)
    x_in  = side_sign * (S.HALF_W - 0.065)

    # Все дверные интервалы внутри этой секции
    sec_doors = [(dh, dl, k, tg) for (dh, dl, k, tg) in doors if dl >= y_lo - 0.01 and dh <= y_hi + 0.01]
    door_holes = [(dh, dl) for (dh, dl, _, _) in sec_doors]

    # 1. НИЖНЯЯ ЧАСТЬ БОРТА (от юбки до подоконной линии, прерывается только дверями!)
    lower_segs = _subtract_intervals(y_hi, y_lo, door_holes)
    for idx, (s_hi, s_lo) in enumerate(lower_segs):
        slen = s_hi - s_lo
        ym = 0.5 * (s_hi + s_lo)

        # Серая юбка — в зонах тележек (Y_bogie ± 1.32) делает аккуратный вырез выше колёс!
        bogie_holes = [(yb + 1.30, yb - 1.30) for yb in S.BOGIE_PIVOTS_Y]
        skirt_full_segs = _subtract_intervals(s_hi, s_lo, bogie_holes)
        for j, (kh, kl) in enumerate(skirt_full_segs):
            # Полная высота юбки (0.35..0.56)
            pts_sk = [
                (side_sign * 1.115, S.Z_SKIRT_BOT),
                (side_sign * 1.150, S.Z_SKIRT_TOP + 0.008),
                (side_sign * 1.078, S.Z_SKIRT_TOP + 0.008),
                (side_sign * 1.078, S.Z_SKIRT_BOT),
            ]
            if side_sign < 0:
                pts_sk = list(reversed(pts_sk))
            make_extruded_profile(
                f"Skirt_{sec_name}_{stag}_{idx}_{j}", pts_sk, kl, kh,
                mat_name="paint_skirt_grey", col=col, parent=parent, edge_split_deg=35.0
            )
        # Над тележками — тонкая кромка юбки (0.52..0.57) чтобы не было разрыва под синей полосой
        make_box(
            f"SkirtRim_{sec_name}_{stag}_{idx}",
            size=(0.068, slen, 0.055),
            location=(x_mid, ym, S.Z_SKIRT_TOP - 0.015),
            bevel=0.004, mat_name="paint_skirt_grey", col=col, parent=parent
        )

        # Фирменная синяя полоса DriveSim Royal Blue (Z = 0.56..0.74)
        make_box(
            f"StripeBlue_{sec_name}_{stag}_{idx}",
            size=(0.068, slen, S.Z_STRIPE_TOP - S.Z_SKIRT_TOP + 0.008),
            location=(x_mid, ym, 0.5 * (S.Z_STRIPE_TOP + S.Z_SKIRT_TOP)),
            bevel=0.003, mat_name="livery_drivesim_blue", col=col, parent=parent
        )

        # Основная бортовая панель ниже окон (Z = 0.74..1.48):
        # у кабин (самый нос A и хвост B) — небесно-голубая (чтобы сливаться с маской!),
        # вдоль всего пассажирского салона — кристально-белая Polarweiß!
        is_cab_end = (sec_name == "A" and s_hi > 12.25) or (sec_name == "B" and s_lo < -12.25)
        panel_mat = "paint_sky_blue" if is_cab_end else "paint_polar_white"
        make_box(
            f"LowerBody_{sec_name}_{stag}_{idx}",
            size=(0.066, slen, S.Z_BELT - S.Z_STRIPE_TOP + 0.012),
            location=(x_mid, ym, 0.5 * (S.Z_BELT + S.Z_STRIPE_TOP)),
            bevel=0.004, mat_name=panel_mat, col=col, parent=parent
        )

        # Тонкая декоративная голубая линия под подоконником (Z = 1.445..1.485)
        make_box(
            f"BeltTrim_{sec_name}_{stag}_{idx}",
            size=(0.072, slen, 0.032),
            location=(x_mid, ym, S.Z_BELT - 0.012),
            bevel=0.003, mat_name="paint_sky_blue", col=col, parent=parent
        )

        # Внутренняя кремовая облицовка борта под окнами (Z = 0.87..1.48)
        make_box(
            f"InnerWall_{sec_name}_{stag}_{idx}",
            size=(0.024, slen, S.Z_BELT - S.Z_FLOOR + 0.02),
            location=(x_in, ym, 0.5 * (S.Z_BELT + S.Z_FLOOR)),
            bevel=0.003, mat_name="interior_wall_cream", col=col, parent=parent
        )

    # 2. ОКОННАЯ ЗОНА (Z = 1.48..2.58): стойки между окнами и дверями + резинки и форточки!
    all_openings = [(dh, dl) for (dh, dl, _, _) in sec_doors] + [(wh, wl) for (wh, wl, _) in windows]
    pillar_segs = _subtract_intervals(y_hi, y_lo, all_openings)
    for idx, (p_hi, p_lo) in enumerate(pillar_segs):
        plen = p_hi - p_lo
        ym = 0.5 * (p_hi + p_lo)
        # Наружная стойка — небесно-голубая (DriveSim Sky Blue!)
        make_box(
            f"Pillar_{sec_name}_{stag}_{idx}",
            size=(0.066, plen, S.Z_WIN_TOP - S.Z_BELT + 0.025),
            location=(x_mid, ym, 0.5 * (S.Z_WIN_TOP + S.Z_BELT)),
            bevel=0.005, mat_name="paint_sky_blue", col=col, parent=parent
        )
        # Внутренняя отделка стойки под дерево/крем (как на фото c04!)
        make_box(
            f"PillarIn_{sec_name}_{stag}_{idx}",
            size=(0.022, max(plen - 0.012, 0.02), S.Z_WIN_TOP - S.Z_BELT + 0.01),
            location=(x_in, ym, 0.5 * (S.Z_WIN_TOP + S.Z_BELT)),
            bevel=0.003, mat_name="interior_wood_trim", col=col, parent=parent
        )

    # 3. ВЕРХНИЙ НАДОКОННЫЙ ФРИЗ (Z = 2.58..2.75) — сплошной небесно-голубой на всю длину секции!
    make_box(
        f"CantrailFrieze_{sec_name}_{stag}",
        size=(0.068, y_hi - y_lo, S.Z_CANTRAIL - S.Z_WIN_TOP + 0.020),
        location=(x_mid, 0.5 * (y_hi + y_lo), 0.5 * (S.Z_CANTRAIL + S.Z_WIN_TOP)),
        bevel=0.005, mat_name="paint_sky_blue", col=col, parent=parent
    )

    # 4. РАМКИ ОКОН БЕЗ СТЁКОЛ: резиновый уплотнитель + перемычка откидной форточки!
    for w_idx, (wh, wl, wkind) in enumerate(windows):
        wlen = wh - wl
        ym = 0.5 * (wh + wl)
        z0, z1 = S.Z_BELT, S.Z_WIN_TOP
        zm = 0.5 * (z0 + z1)
        wh_z = z1 - z0
        t_seal = 0.028
        # Верхняя, нижняя, передняя и задняя кромки резинового уплотнителя (БЕЗ СТЁКОЛ!)
        make_box(f"WinSealB_{sec_name}_{stag}_{w_idx}", (0.074, wlen + 0.02, t_seal),
                 (x_mid, ym, z0 + t_seal * 0.4), bevel=0.005, mat_name="rubber_black", col=col, parent=parent)
        make_box(f"WinSealT_{sec_name}_{stag}_{w_idx}", (0.074, wlen + 0.02, t_seal),
                 (x_mid, ym, z1 - t_seal * 0.4), bevel=0.005, mat_name="rubber_black", col=col, parent=parent)
        make_box(f"WinSealF_{sec_name}_{stag}_{w_idx}", (0.074, t_seal, wh_z + 0.01),
                 (x_mid, wh - t_seal * 0.4, zm), bevel=0.005, mat_name="rubber_black", col=col, parent=parent)
        make_box(f"WinSealR_{sec_name}_{stag}_{w_idx}", (0.074, t_seal, wh_z + 0.01),
                 (x_mid, wl + t_seal * 0.4, zm), bevel=0.005, mat_name="rubber_black", col=col, parent=parent)

        # Горизонтальная перемычка верхней откидной форточки DUEWAG (на Z = 2.24 м!)
        if wkind == "main":
            make_box(f"WinTransom_{sec_name}_{stag}_{w_idx}", (0.042, wlen + 0.01, 0.032),
                     (x_mid, ym, S.Z_TRANSOM_Z), bevel=0.004, mat_name="trim_black_matte", col=col, parent=parent)
            # Центральный замочек-ручка форточки
            make_box(f"WinLatch_{sec_name}_{stag}_{w_idx}", (0.036, 0.075, 0.026),
                     (x_mid - side_sign * 0.012, ym, S.Z_WIN_TOP - 0.045),
                     bevel=0.004, mat_name="brushed_aluminum", col=col, parent=parent)
        else:
            # Сдвижная форточка в кабине водителя (вертикальная перемычка)
            make_box(f"CabWinBar_{sec_name}_{stag}_{w_idx}", (0.036, 0.026, wh_z),
                     (x_mid, ym, zm), bevel=0.003, mat_name="trim_black_matte", col=col, parent=parent)


def _build_floor_and_stepwells(sec_name, y_hi, y_lo, col, parent):
    """Строит высокопольное днище, несущий пол Altro и 3-ступенчатые шахты под каждую дверь."""
    # Укорачиваем пол на 90 мм от наружных масок A и B, чтобы торец пола никогда не проступал наружу!
    y_fl_hi = y_hi - 0.090 if sec_name == "A" else y_hi
    y_fl_lo = y_lo + 0.090 if sec_name == "B" else y_lo

    sec_doors_r = [(dh, dl, k, tg) for (dh, dl, k, tg) in S.DOORS_RIGHT if dl >= y_lo - 0.01 and dh <= y_hi + 0.01]
    sec_doors_l = [(dh, dl, k, tg) for (dh, dl, k, tg) in S.DOORS_LEFT if dl >= y_lo - 0.01 and dh <= y_hi + 0.01]

    # Центральный проход (X от -0.60 до +0.60) идёт непрерывно на всю длину секции
    mid_len = y_fl_hi - y_fl_lo
    ym = 0.5 * (y_fl_hi + y_fl_lo)
    fl_ctr = make_box(
        f"FloorCenter_{sec_name}",
        size=(1.24, mid_len, S.Z_FLOOR - S.Z_FLOOR_BOT),
        location=(0.0, ym, 0.5 * (S.Z_FLOOR + S.Z_FLOOR_BOT)),
        bevel=0.004, mat_name="floor_altro", col=col, parent=parent
    )
    assign_box_uv(fl_ctr.data, scale=1.2)

    # Боковые полосы пола (|X| от 0.60 до 1.12) прерываются только на шахтах ступенек дверей!
    for side_sign, s_doors, stag in ((1.0, sec_doors_r, "R"), (-1.0, sec_doors_l, "L")):
        holes = [(dh, dl) for (dh, dl, _, _) in s_doors]
        segs = _subtract_intervals(y_fl_hi, y_fl_lo, holes)
        for idx, (sh, sl) in enumerate(segs):
            fl_s = make_box(
                f"FloorSide_{sec_name}_{stag}_{idx}",
                size=(0.56, sh - sl + 0.01, S.Z_FLOOR - S.Z_FLOOR_BOT),
                location=(side_sign * 0.86, 0.5 * (sh + sl), 0.5 * (S.Z_FLOOR + S.Z_FLOOR_BOT)),
                bevel=0.003, mat_name="floor_altro", col=col, parent=parent
            )
            assign_box_uv(fl_s.data, scale=1.2)

        # Строим 3-ступенчатую шахту (stepwell) для каждой двери этой секции
        for (dh, dl, kind, tag) in s_doors:
            dlen = dh - dl
            dym = 0.5 * (dh + dl)
            # Боковые стенки шахты ступенек (передняя и задняя) — жёстко соединены с полом и бортом!
            for end_y, etag in ((dh, "F"), (dl, "R")):
                make_box(
                    f"StepWellWall_{tag}_{etag}",
                    size=(0.56, 0.036, S.Z_FLOOR - S.Z_DOOR_BOT + 0.02),
                    location=(side_sign * 0.86, end_y, 0.5 * (S.Z_FLOOR + S.Z_DOOR_BOT)),
                    bevel=0.004, mat_name="chassis_black", col=col, parent=parent
                )
            # Задняя вертикальная стенка шахты под проходом (X = ±0.59)
            make_box(
                f"StepWellBack_{tag}",
                size=(0.036, dlen + 0.03, S.Z_FLOOR - S.Z_DOOR_BOT + 0.02),
                location=(side_sign * 0.60, dym, 0.5 * (S.Z_FLOOR + S.Z_DOOR_BOT)),
                bevel=0.003, mat_name="chassis_black", col=col, parent=parent
            )
            # Ступенька 1 (верхняя, Z = 0.71, X от 0.60 до 0.82)
            make_box(
                f"StepTop_{tag}",
                size=(0.24, dlen + 0.01, 0.038),
                location=(side_sign * 0.71, dym, S.Z_STEP_TOP),
                bevel=0.004, mat_name="step_ribbed_steel", col=col, parent=parent
            )
            make_box(
                f"StepTopEdge_{tag}",
                size=(0.032, dlen, 0.042),
                location=(side_sign * 0.82, dym, S.Z_STEP_TOP),
                bevel=0.003, mat_name="step_edge_yellow", col=col, parent=parent
            )
            make_box(
                f"StepRiser1_{tag}",
                size=(0.030, dlen, S.Z_FLOOR - S.Z_STEP_TOP + 0.02),
                location=(side_sign * 0.61, dym, 0.5 * (S.Z_FLOOR + S.Z_STEP_TOP)),
                mat_name="chassis_black", col=col, parent=parent
            )
            # Ступенька 2 (средняя, Z = 0.54, X от 0.79 до 0.99)
            make_box(
                f"StepMid_{tag}",
                size=(0.22, dlen + 0.01, 0.038),
                location=(side_sign * 0.89, dym, S.Z_STEP_MID),
                bevel=0.004, mat_name="step_ribbed_steel", col=col, parent=parent
            )
            make_box(
                f"StepMidEdge_{tag}",
                size=(0.032, dlen, 0.042),
                location=(side_sign * 0.99, dym, S.Z_STEP_MID),
                bevel=0.003, mat_name="step_edge_yellow", col=col, parent=parent
            )
            make_box(
                f"StepRiser2_{tag}",
                size=(0.030, dlen, S.Z_STEP_TOP - S.Z_STEP_MID + 0.02),
                location=(side_sign * 0.80, dym, 0.5 * (S.Z_STEP_TOP + S.Z_STEP_MID)),
                mat_name="chassis_black", col=col, parent=parent
            )
            # Нижняя опора шахты (Z = 0.37, под выдвижную подножку)
            make_box(
                f"StepBase_{tag}",
                size=(0.48, dlen + 0.02, 0.034),
                location=(side_sign * 0.85, dym, S.Z_DOOR_BOT),
                bevel=0.003, mat_name="chassis_black", col=col, parent=parent
            )
            make_box(
                f"StepRiser3_{tag}",
                size=(0.030, dlen, S.Z_STEP_MID - S.Z_DOOR_BOT + 0.02),
                location=(side_sign * 0.98, dym, 0.5 * (S.Z_STEP_MID + S.Z_DOOR_BOT)),
                mat_name="chassis_black", col=col, parent=parent
            )

    # Нижняя стальная подшивка днища секции (Z = 0.75)
    make_box(
        f"UnderbodyPlate_{sec_name}",
        size=(2.16, mid_len - 0.02, 0.036),
        location=(0.0, ym, S.Z_FLOOR_BOT - 0.010),
        bevel=0.004, mat_name="chassis_black", col=col, parent=parent
    )


def _build_end_mask(end_tag, y_sign, col, parent):
    """
    Строит культовую двустороннюю маску DUEWAG N8C (1986) — кабина A (+Y) и кабина B (-Y):
    - Строгая прямоугольная передняя панель в небесно-голубом лаке;
    - Панорамный трапециевидный лобовой проём БЕЗ СТЕКЛА с резиновым уплотнителем;
    - Наклонённые передние угловые стойки и скруглённый лоб крыши;
    - Встроенное верхнее маршрутное табло '7 DriveSim Transit · Ringlinie';
    - Сервисный лючок на маске B (привязан к open_trunk!).
    """
    y_outer = y_sign * S.HALF_L           # ±13.320
    y_ws_bot = y_sign * (S.HALF_L - 0.015)
    y_ws_top = y_sign * (S.HALF_L - 0.165) # характерный лёгкий наклон лба назад!
    y_roof_edge = y_sign * (S.HALF_L - 0.360)

    # 1. Нижняя передняя панель (Z = 0.72..1.43) — небесно-голубая (с фасками по краям)
    make_box(
        f"MaskLower_{end_tag}",
        size=(S.WIDTH - 0.02, 0.078, S.Z_WS_BOT - S.Z_BUMPER_TOP + 0.04),
        location=(0.0, y_outer - y_sign * 0.036, 0.5 * (S.Z_WS_BOT + S.Z_BUMPER_TOP)),
        bevel=0.014, bevel_segs=3, mat_name="paint_sky_blue", col=col, parent=parent
    )
    # Декоративная синяя полоса под фарами над бампером (стыкуется с бортовой полосой!)
    make_box(
        f"MaskBlueStripe_{end_tag}",
        size=(S.WIDTH - 0.01, 0.082, 0.045),
        location=(0.0, y_outer - y_sign * 0.036, S.Z_BUMPER_TOP + 0.015),
        bevel=0.006, mat_name="livery_drivesim_blue", col=col, parent=parent
    )

    # 2. Внутренняя зашивка передка кабины под пультом (чтобы спереди не просвечивало)
    make_box(
        f"MaskInnerBulkhead_{end_tag}",
        size=(S.WIDTH - 0.12, 0.045, S.Z_WS_BOT - S.Z_FLOOR + 0.04),
        location=(0.0, y_outer - y_sign * 0.075, 0.5 * (S.Z_WS_BOT + S.Z_FLOOR)),
        bevel=0.005, mat_name="cockpit_dash_grey", col=col, parent=parent
    )

    # 3. Угловые стойки лобового проёма (левая и правая) — идут от Z=1.42 до Z=2.98 с наклоном по Y и сужением по X!
    def build_a_pillar(x_sign, xtag):
        # Трапециевидная наклонная стойка через 2D-сечения по высоте
        z_levels = [
            (S.Z_WS_BOT - 0.02, 1.148, 0.960, y_ws_bot),
            (S.Z_WIN_TOP,       1.148, 0.940, y_ws_bot - y_sign * 0.110),
            (S.Z_CANTRAIL,      1.145, 0.925, y_ws_bot - y_sign * 0.128),
            (S.Z_WS_TOP + 0.04, 1.005, 0.835, y_ws_top - y_sign * 0.010),
        ]
        bm = bmesh.new()
        rings = []
        for z, xo, xi, yf in z_levels:
            yb = yf - y_sign * 0.145
            pts = [
                (x_sign * xo, yf, z),
                (x_sign * xi, yf, z),
                (x_sign * xi, yb, z),
                (x_sign * xo, yb, z),
            ]
            if (x_sign * y_sign) < 0:
                pts = list(reversed(pts))
            rings.append([bm.verts.new(p) for p in pts])
        for i in range(len(rings) - 1):
            r1, r2 = rings[i], rings[i + 1]
            for k in range(4):
                k2 = (k + 1) % 4
                bm.faces.new((r1[k], r1[k2], r2[k2], r2[k]))
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
        create_mesh_object(f"MaskPillar_{end_tag}_{xtag}", bm, mat_name="paint_sky_blue",
                           col=col, parent=parent, smooth=True, edge_split_deg=35.0)

        # Чёрный резиновый уплотнитель по боковому краю лобового проёма
        p_bot = Vector((x_sign * 0.955, y_ws_bot - y_sign * 0.02, S.Z_WS_BOT))
        p_top = Vector((x_sign * 0.840, y_ws_top - y_sign * 0.02, S.Z_WS_TOP))
        make_strut(f"WsSealSide_{end_tag}_{xtag}", p_bot, p_top, radius=0.024, segments=10,
                   mat_name="rubber_black", col=col, parent=parent, extend=0.02)

    build_a_pillar( 1.0, "R")
    build_a_pillar(-1.0, "L")

    # Нижняя и верхняя резинки лобового проёма (БЕЗ СТЕКЛА!)
    make_box(f"WsSealBot_{end_tag}", (1.94, 0.055, 0.042),
             (0.0, y_ws_bot - y_sign * 0.025, S.Z_WS_BOT + 0.015),
             bevel=0.008, mat_name="rubber_black", col=col, parent=parent)
    make_box(f"WsSealTop_{end_tag}", (1.72, 0.055, 0.042),
             (0.0, y_ws_top - y_sign * 0.025, S.Z_WS_TOP - 0.015),
             bevel=0.008, mat_name="rubber_black", col=col, parent=parent)

    # 4. Лобовой обтекатель крыши над лобовым окном (Z = 2.98..3.30, плавно соединяется с крышей секции!)
    bm = bmesh.new()
    # Сечение на лбу (y_ws_top) -> сечение стыка с крышей секции (y_roof_edge)
    prof_front = [
        (-1.015, y_ws_top, S.Z_WS_TOP - 0.01),
        (-0.880, y_ws_top - y_sign * 0.03, 3.135),
        (-0.720, y_ws_top - y_sign * 0.07, 3.225),
        ( 0.000, y_ws_top - y_sign * 0.08, 3.255),
        ( 0.720, y_ws_top - y_sign * 0.07, 3.225),
        ( 0.880, y_ws_top - y_sign * 0.03, 3.135),
        ( 1.015, y_ws_top, S.Z_WS_TOP - 0.01),
        ( 0.880, y_ws_top - y_sign * 0.08, S.Z_WS_TOP - 0.04),
        (-0.880, y_ws_top - y_sign * 0.08, S.Z_WS_TOP - 0.04),
    ]
    prof_back = [
        (-1.060, y_roof_edge, S.Z_WS_TOP - 0.04),
        (-0.880, y_roof_edge, S.Z_ROOF_SHLD),
        (-0.740, y_roof_edge, 3.255),
        ( 0.000, y_roof_edge, S.Z_ROOF_PEAK),
        ( 0.740, y_roof_edge, 3.255),
        ( 0.880, y_roof_edge, S.Z_ROOF_SHLD),
        ( 1.060, y_roof_edge, S.Z_WS_TOP - 0.04),
        ( 0.860, y_roof_edge, S.Z_WS_TOP - 0.08),
        (-0.860, y_roof_edge, S.Z_WS_TOP - 0.08),
    ]
    r_f = [bm.verts.new(p) for p in prof_front]
    r_b = [bm.verts.new(p) for p in prof_back]
    n = len(r_f)
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((r_f[k], r_f[k2], r_b[k2], r_b[k]))
    bm.faces.new(list(reversed(r_f)))
    bm.faces.new(r_b)
    create_mesh_object(f"MaskRoofHeader_{end_tag}", bm, mat_name="paint_sky_blue",
                       col=col, parent=parent, smooth=True, edge_split_deg=35.0)

    # 5. Большое маршрутное табло '7 DriveSim Transit · Ringlinie' вверху лобового проёма!
    tilt_x = math.radians(-5.5 * y_sign)
    y_mat_box = y_ws_top - y_sign * 0.075
    make_box(
        f"DestBox_{end_tag}",
        size=(1.62, 0.14, 0.30),
        location=(0.0, y_mat_box, S.Z_WS_TOP - 0.175),
        rotation=(tilt_x, 0.0, 0.0),
        bevel=0.006, mat_name="trim_black_matte", col=col, parent=parent
    )
    # Светящаяся матричная пластина табло (лицом наружу по y_sign!)
    make_textured_plate(
        f"DestDisplay_{end_tag}",
        width=1.54, height=0.255, thickness=0.010, axis="Y",
        location=(0.0, y_mat_box + y_sign * 0.072, S.Z_WS_TOP - 0.175),
        rotation=(tilt_x, 0.0, 0.0),
        mat_name="matrix_front", col=col, parent=parent,
        flip_x=(y_sign > 0)
    )


def _build_articulation_bellows(art_name, y_ctr, col, parent):
    """
    Строит многоскладчатую гофрированную гармошку сочленения DUEWAG N8C (0.80 м)
    с 7 глубокими рёбрами гофра, жёстко состыкованными с торцами секций, и внутренней аркой перехода!
    """
    y0 = y_ctr - S.LEN_ART * 0.5 - 0.025  # лёгкий нахлёст 25 мм в торцы секций (0 floating!)
    y1 = y_ctr + S.LEN_ART * 0.5 + 0.025
    n_folds = 7
    n_rings = n_folds * 2 + 1

    # Базовый замкнутый поперечный профиль гармошки (повторяет форму кузова со скосами крыши!)
    base_pts = [
        (-1.07, S.Z_SKIRT_TOP + 0.02),
        (-1.12, S.Z_BELT),
        (-1.12, S.Z_CANTRAIL),
        (-1.04, 2.90),
        (-0.85, S.Z_ROOF_SHLD - 0.02),
        (-0.70, 3.22),
        ( 0.00, 3.255),
        ( 0.70, 3.22),
        ( 0.85, S.Z_ROOF_SHLD - 0.02),
        ( 1.04, 2.90),
        ( 1.12, S.Z_CANTRAIL),
        ( 1.12, S.Z_BELT),
        ( 1.07, S.Z_SKIRT_TOP + 0.02),
        ( 0.96, S.Z_SKIRT_TOP + 0.02),
        ( 0.96, S.Z_FLOOR - 0.02),
        ( 0.96, 2.66),
        ( 0.74, 2.98),
        ( 0.00, 3.06),
        (-0.74, 2.98),
        (-0.96, 2.66),
        (-0.96, S.Z_FLOOR - 0.02),
        (-0.96, S.Z_SKIRT_TOP + 0.02),
    ]
    n_out = 13  # первые 13 точек — наружный гофр, остальные — внутренняя арка!

    bm = bmesh.new()
    rings = []
    for ir in range(n_rings):
        t = ir / (n_rings - 1)
        yy = y0 + (y1 - y0) * t
        # Наружные вершины гофра попеременно выступают (+0.032) и втянуты (-0.042)
        is_crest = (ir % 2 == 1)
        disp = 0.028 if is_crest else -0.038
        if ir == 0 or ir == n_rings - 1:
            disp = 0.008
        ring = []
        for idx, (bx, bz) in enumerate(base_pts):
            if idx < n_out:
                # Смещаем наружу по нормали от центра (0, 1.90)
                v = Vector((bx, bz - 1.85))
                vn = v.normalized()
                px = bx + vn.x * disp
                pz = bz + vn.y * (disp * 0.75)
            else:
                px, pz = bx, bz
            ring.append(bm.verts.new((px, yy, pz)))
        rings.append(ring)

    np_len = len(base_pts)
    for ir in range(n_rings - 1):
        r1, r2 = rings[ir], rings[ir + 1]
        for k in range(np_len):
            k2 = (k + 1) % np_len
            bm.faces.new((r1[k], r1[k2], r2[k2], r2[k]))
    # Закрываем торцы колец внутри секций
    for k in range(n_out - 1):
        pass
    create_mesh_object(f"Bellows_{art_name}", bm, mat_name="bellows_rubber",
                       col=col, parent=parent, smooth=True, edge_split_deg=42.0)

    # Алюминиевые/чёрные прижимные рамы на обоих торцах гармошки (y_ctr ± 0.40) + нижние резиновые фартуки
    for y_end, etag in ((y_ctr + S.LEN_ART * 0.5, "F"), (y_ctr - S.LEN_ART * 0.5, "R")):
        # Левая, правая и верхняя торцевые прижимные рамки (арка портала как на фото c04!)
        for sx, st in ((1.0, "R"), (-1.0, "L")):
            make_box(f"ArtFrame_{art_name}_{etag}_{st}", (0.14, 0.055, S.Z_CANTRAIL - S.Z_SKIRT_TOP),
                     (sx * 1.075, y_end, 0.5 * (S.Z_CANTRAIL + S.Z_SKIRT_TOP)),
                     bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"ArtFrameTop_{art_name}_{etag}", (2.10, 0.055, 0.14),
                 (0.0, y_end, 3.12), bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent)
        # Внутренняя декоративная торцевая перегородка (кремовая/деревянная окантовка прохода)
        for sx, st in ((1.0, "R"), (-1.0, "L")):
            make_box(f"ArtPortalIn_{art_name}_{etag}_{st}", (0.16, 0.040, S.Z_WIN_TOP - S.Z_FLOOR + 0.12),
                     (sx * 1.01, y_end, 0.5 * (S.Z_WIN_TOP + S.Z_FLOOR)),
                     bevel=0.006, mat_name="interior_wood_trim", col=col, parent=parent)

    # Несущий пол моста сочленения под поворотным кругом (соединяет секции над шкворнем Якобса!)
    make_box(f"ArtFloorBridge_{art_name}", (1.96, S.LEN_ART + 0.16, 0.095),
             (0.0, y_ctr, S.Z_FLOOR_BOT + 0.035), bevel=0.005, mat_name="chassis_black", col=col, parent=parent)


def _build_folding_door_leaf(name, leaf_w, side_sign, y_dir, col, parent):
    """
    Строит одну створку жёлтой складной двери DUEWAG N8C с оконным вырезом БЕЗ СТЕКЛА,
    чёрной резиновой окантовкой, шарнирной трубой и внутренним поручнем!
    Локальные координаты: шарнир на (0, 0, 0), створка тянется вдоль y_dir * [0 .. leaf_w],
    высота от Z_DOOR_BOT - z_piv до Z_DOOR_TOP - z_piv.
    """
    z_h = S.Z_DOOR_TOP - S.Z_DOOR_BOT - 0.02   # ~2.19 м
    z_mid = 0.0                                # пивот ровно по центру высоты двери!
    yc = y_dir * (leaf_w * 0.5)
    t_door = 0.044

    # Нижняя сплошная жёлтая панель (ниже окна двери: от -1.095 до -0.265)
    h_bot = 0.84
    make_box(f"{name}_Lower", (t_door, leaf_w - 0.012, h_bot),
             (0.0, yc, -z_h * 0.5 + h_bot * 0.5),
             bevel=0.006, mat_name="paint_door_yellow", col=col, parent=parent)
    # Нижняя чёрная защитная резиновая юбка двери (как на фото c05!)
    make_box(f"{name}_BotRubber", (t_door + 0.006, leaf_w - 0.008, 0.085),
             (0.0, yc, -z_h * 0.5 + 0.042),
             bevel=0.004, mat_name="rubber_black", col=col, parent=parent)

    # Верхняя жёлтая перемычка над окном двери
    h_top = 0.14
    make_box(f"{name}_Top", (t_door, leaf_w - 0.012, h_top),
             (0.0, yc, z_h * 0.5 - h_top * 0.5),
             bevel=0.006, mat_name="paint_door_yellow", col=col, parent=parent)

    # Левая и правая вертикальные жёлтые стойки створки вокруг оконного проёма БЕЗ СТЕКЛА!
    z_win_c = 0.5 * ((-z_h * 0.5 + h_bot) + (z_h * 0.5 - h_top))
    h_win = (z_h - h_bot - h_top) + 0.02
    stile_w = 0.056
    make_box(f"{name}_StileA", (t_door, stile_w, h_win),
             (0.0, y_dir * (stile_w * 0.5 + 0.004), z_win_c),
             bevel=0.005, mat_name="paint_door_yellow", col=col, parent=parent)
    make_box(f"{name}_StileB", (t_door, stile_w, h_win),
             (0.0, y_dir * (leaf_w - stile_w * 0.5 - 0.004), z_win_c),
             bevel=0.005, mat_name="paint_door_yellow", col=col, parent=parent)

    # Чёрный резиновый уплотнитель оконного проёма створки (БЕЗ СТЕКЛА!)
    w_in = max(leaf_w - 2.0 * stile_w - 0.004, 0.06)
    make_box(f"{name}_SealB", (t_door + 0.008, w_in + 0.015, 0.022),
             (0.0, yc, -z_h * 0.5 + h_bot + 0.008), bevel=0.004, mat_name="rubber_black", col=col, parent=parent)
    make_box(f"{name}_SealT", (t_door + 0.008, w_in + 0.015, 0.022),
             (0.0, yc, z_h * 0.5 - h_top - 0.008), bevel=0.004, mat_name="rubber_black", col=col, parent=parent)
    make_box(f"{name}_SealA", (t_door + 0.008, 0.020, h_win - 0.01),
             (0.0, y_dir * (stile_w + 0.006), z_win_c), bevel=0.004, mat_name="rubber_black", col=col, parent=parent)
    make_box(f"{name}_SealC", (t_door + 0.008, 0.020, h_win - 0.01),
             (0.0, y_dir * (leaf_w - stile_w - 0.006), z_win_c), bevel=0.004, mat_name="rubber_black", col=col, parent=parent)

    # Вертикальный чёрный резиновый уплотнитель стыка (на свободном крае)
    make_box(f"{name}_EdgeRubber", (t_door + 0.006, 0.022, z_h),
             (0.0, y_dir * (leaf_w - 0.006), z_mid),
             bevel=0.004, mat_name="rubber_black", col=col, parent=parent)

    # Внутренний горизонтальный хромированный поручень на двери (закреплён в стойки створки!)
    make_cylinder(f"{name}_HandleBar", radius=0.012, depth=leaf_w - 0.05, segments=10, axis="Y",
                  location=(-side_sign * 0.048, yc, -0.22), mat_name="handrail_silver", col=col, parent=parent)
    for dy in (0.04, leaf_w - 0.04):
        make_cylinder(f"{name}_HandleBrk_{dy:.2f}", radius=0.010, depth=0.052, segments=8, axis="X",
                      location=(-side_sign * 0.026, y_dir * dy, -0.22),
                      mat_name="handrail_silver", col=col, parent=parent)


def _build_all_8_folding_doors(col_doors, root):
    """
    Создаёт все 8 жёлтых складных дверей DUEWAG N8C (4 справа + 4 слева) и их выдвижные подножки.
    Возвращает словарь пивотов для привязки к драйверам open_door_FL/FR/RL/RR!
    """
    door_pivots = {}
    z_piv = 0.5 * (S.Z_DOOR_BOT + S.Z_DOOR_TOP)  # 1.475 м

    def build_door_unit(y_hi, y_lo, kind, tag, side_sign):
        dlen = y_hi - y_lo
        dym = 0.5 * (y_hi + y_lo)
        x_hinge = side_sign * (S.HALF_W - 0.026)

        # Верхний приводной короб механизма двери (внутри проёма под потолком) + резиновый портал
        make_box(f"{tag}_DriveBox", (0.14, dlen + 0.04, 0.12),
                 (side_sign * (S.HALF_W - 0.07), dym, S.Z_DOOR_TOP + 0.055),
                 bevel=0.006, mat_name="trim_black_matte", col=col_doors, parent=root)
        # Вертикальный вал-стойка шарнира у обоих косяков (плотно примыкает к стойке кузова!)
        for ey, et in ((y_hi - 0.012, "F"), (y_lo + 0.012, "R")):
            make_cylinder(f"{tag}_HingeShaft_{et}", radius=0.016, depth=S.Z_DOOR_TOP - S.Z_DOOR_BOT + 0.08,
                          segments=12, axis="Z", location=(x_hinge, ey, z_piv),
                          mat_name="trim_black_matte", col=col_doors, parent=root)

        piv_info = {"kind": kind, "side": side_sign, "pivots": []}

        if kind == "wide":
            # 4-створчатая складная дверь DUEWAG: 2 пары створок (передняя пара + задняя пара)
            leaf_w = dlen * 0.25
            # Передняя пара: крепится у y_hi, тянется в -Y
            p_f1 = make_empty(f"Piv_{tag}_F1", (x_hinge, y_hi - 0.008, z_piv), col=col_doors, parent=root)
            _build_folding_door_leaf(f"{tag}_Leaf_F1", leaf_w, side_sign, -1.0, col_doors, p_f1)
            p_f2 = make_empty(f"Piv_{tag}_F2", (0.0, -leaf_w, 0.0), col=col_doors, parent=p_f1)
            _build_folding_door_leaf(f"{tag}_Leaf_F2", leaf_w, side_sign, -1.0, col_doors, p_f2)
            # Шарнирная петля между F1 и F2
            make_cylinder(f"{tag}_MidPin_F", radius=0.012, depth=S.Z_DOOR_TOP - S.Z_DOOR_BOT - 0.04,
                          segments=10, axis="Z", location=(0.0, 0.0, 0.0),
                          mat_name="rubber_black", col=col_doors, parent=p_f2)

            # Задняя пара: крепится у y_lo, тянется в +Y
            p_r1 = make_empty(f"Piv_{tag}_R1", (x_hinge, y_lo + 0.008, z_piv), col=col_doors, parent=root)
            _build_folding_door_leaf(f"{tag}_Leaf_R1", leaf_w, side_sign, 1.0, col_doors, p_r1)
            p_r2 = make_empty(f"Piv_{tag}_R2", (0.0, leaf_w, 0.0), col=col_doors, parent=p_r1)
            _build_folding_door_leaf(f"{tag}_Leaf_R2", leaf_w, side_sign, 1.0, col_doors, p_r2)
            make_cylinder(f"{tag}_MidPin_R", radius=0.012, depth=S.Z_DOOR_TOP - S.Z_DOOR_BOT - 0.04,
                          segments=10, axis="Z", location=(0.0, 0.0, 0.0),
                          mat_name="rubber_black", col=col_doors, parent=p_r2)

            piv_info["pivots"] = [("F1", p_f1), ("F2", p_f2), ("R1", p_r1), ("R2", p_r2)]
        else:
            # Узкая 2-створчатая складная дверь у кабины (0.76 м): 1 пара створок у дальнего косяка
            leaf_w = dlen * 0.5
            p_f1 = make_empty(f"Piv_{tag}_F1", (x_hinge, y_hi - 0.008, z_piv), col=col_doors, parent=root)
            _build_folding_door_leaf(f"{tag}_Leaf_F1", leaf_w, side_sign, -1.0, col_doors, p_f1)
            p_f2 = make_empty(f"Piv_{tag}_F2", (0.0, -leaf_w, 0.0), col=col_doors, parent=p_f1)
            _build_folding_door_leaf(f"{tag}_Leaf_F2", leaf_w, side_sign, -1.0, col_doors, p_f2)
            make_cylinder(f"{tag}_MidPin_F", radius=0.012, depth=S.Z_DOOR_TOP - S.Z_DOOR_BOT - 0.04,
                          segments=10, axis="Z", location=(0.0, 0.0, 0.0),
                          mat_name="rubber_black", col=col_doors, parent=p_f2)
            piv_info["pivots"] = [("F1", p_f1), ("F2", p_f2)]

        # Выдвижная нижняя трамвайная подножка (Klapptrittstufe) на направляющих!
        p_step = make_empty(f"Piv_{tag}_Step", (side_sign * 1.045, dym, S.Z_STEP_EXT), col=col_doors, parent=root)
        make_box(f"{tag}_ExtStepPlate", (0.20, dlen - 0.04, 0.032), (0.0, 0.0, 0.0),
                 bevel=0.004, mat_name="step_ribbed_steel", col=col_doors, parent=p_step)
        make_box(f"{tag}_ExtStepYellow", (0.032, dlen - 0.04, 0.036), (side_sign * 0.092, 0.0, 0.0),
                 bevel=0.003, mat_name="step_edge_yellow", col=col_doors, parent=p_step)
        # 2 стальные направляющие тяги подножки (уходят глубоко в шахту — 0 floating даже в открытом виде!)
        for dy in (-dlen * 0.36, dlen * 0.36):
            make_box(f"{tag}_ExtStepRail_{dy:+.2f}", (0.34, 0.036, 0.026),
                     (-side_sign * 0.14, dy, -0.016), bevel=0.003,
                     mat_name="chassis_black", col=col_doors, parent=p_step)

        piv_info["step"] = p_step
        door_pivots[tag] = piv_info

    for (dh, dl, kind, tag) in S.DOORS_RIGHT:
        build_door_unit(dh, dl, kind, tag,  1.0)
    for (dh, dl, kind, tag) in S.DOORS_LEFT:
        build_door_unit(dh, dl, kind, tag, -1.0)

    return door_pivots


def build_body_and_closures(root):
    """Строит весь 3-секционный кузов DUEWAG N8C, 2 гармошки и 8 складных дверей."""
    col_body  = get_or_create_collection("01_Body_Shell_N8C")
    col_art   = get_or_create_collection("02_Articulation_Bellows")
    col_doors = get_or_create_collection("03_Folding_Doors_Steps")

    # 3 секции кузова: A (+13.32..+3.60), C (+2.80..-2.80), B (-3.60..-13.32)
    sections = [
        ("A", S.Y_A_FRONT, S.Y_A_REAR, S.WINDOWS_A_RIGHT, S.WINDOWS_A_LEFT),
        ("C", S.Y_C_FRONT, S.Y_C_REAR, S.WINDOWS_C,       S.WINDOWS_C),
        ("B", S.Y_B_FRONT, S.Y_B_REAR, S.WINDOWS_B_RIGHT, S.WINDOWS_B_LEFT),
    ]
    for sec_name, y_hi, y_lo, win_r, win_l in sections:
        # Для крайних секций крыша и борта чуть отступают на лбу под скругление маски
        y_roof_hi = y_hi - 0.34 if sec_name == "A" else y_hi
        y_roof_lo = y_lo + 0.34 if sec_name == "B" else y_lo
        _build_roof_shell(sec_name, y_roof_hi, y_roof_lo, col_body, root)
        _build_side_wall(sec_name,  1.0, y_hi, y_lo, S.DOORS_RIGHT, win_r, col_body, root)
        _build_side_wall(sec_name, -1.0, y_hi, y_lo, S.DOORS_LEFT,  win_l, col_body, root)
        _build_floor_and_stepwells(sec_name, y_hi, y_lo, col_body, root)

    # Двусторонние носовая (A) и хвостовая (B) маски
    _build_end_mask("A",  1.0, col_body, root)
    _build_end_mask("B", -1.0, col_body, root)

    # 2 гофрированные гармошки сочленения A-C и C-B
    _build_articulation_bellows("AC", S.Y_ART_AC, col_art, root)
    _build_articulation_bellows("CB", S.Y_ART_CB, col_art, root)

    # Все 8 жёлтых складных дверей с подножками
    door_pivots = _build_all_8_folding_doors(col_doors, root)

    # Открываемый сервисный лючок над бампером кабины B (связан с open_trunk!)
    piv_hatch = make_empty("Piv_ServiceHatch_B", (0.0, -S.HALF_L - 0.008, 1.36), col=col_body, parent=root)
    make_box("ServiceHatch_B_Lid", (0.64, 0.022, 0.24), (0.0, 0.008, -0.12),
             bevel=0.005, mat_name="paint_sky_blue", col=col_body, parent=piv_hatch)
    make_box("ServiceHatch_B_Latch", (0.08, 0.028, 0.022), (0.0, -0.004, -0.21),
             bevel=0.003, mat_name="trim_black_matte", col=col_body, parent=piv_hatch)

    return {"doors": door_pivots, "service_hatch": piv_hatch}
