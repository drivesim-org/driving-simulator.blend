# -*- coding: utf-8 -*-
"""
Интерьер 3-секционного сочленённого двустороннего трамвая DUEWAG N8C (1986):
- 2 зеркальные кабины вагоновожатого (A и B): пульт с рукояткой контроллера Sollwertgeber,
  приборная панель (спидометр 0..80 km/h, вольтметр 600V DC, амперметр, манометр),
  терминал IBIS с кнопками дверей, радиотелефон, кресло вагоновожатого и перегородка;
- Пассажирский салон: ровно 54 трамвайных сиденья по схеме 2+1 (по 18 в секциях A, C, B),
  2 металлических поворотных напольных диска сочленения (как на фото c04!),
  вертикальные (пол-потолок) и продольные потолочные поручни, оранжевые компостеры и светильники!
"""

import math
import specs as S
from geom_utils import (
    get_or_create_collection, make_box, make_cylinder, make_hollow_cylinder,
    make_strut, make_textured_plate, assign_box_uv,
)


def _build_driver_cab(end_tag, y_sign, col, parent):
    """
    Строит детализированную кабину вагоновожатого DUEWAG N8C на оконечности A (+Y) или B (-Y).
    """
    y_front = y_sign * (S.HALF_L - 0.14)  # ±13.180 (внутренняя поверхность передней стенки)
    y_dash  = y_sign * (S.HALF_L - 0.42)  # ±12.900 (центр пульта управления)
    y_seat  = y_sign * (S.HALF_L - 0.96)  # ±12.360 (кресло водителя)
    x_drv   = -y_sign * 0.10              # лёгкое смещение водителя влево по ходу движения
    zf      = S.Z_FLOOR                   # 0.880 м

    # 1. Корпус главного пульта управления N8C (эргономичный рабочий стол вагоновожатого)
    make_box(
        f"CabDashBase_{end_tag}", (1.96, 0.54, 0.50),
        (0.0, y_dash, zf + 0.25), bevel=0.014,
        mat_name="cockpit_dash_grey", col=col, parent=parent
    )
    # Наклонный кожух приборной панели (спинка и боковины, открытые лицом вверх-к-водителю!)
    tilt_g = math.radians(-32.0 * y_sign)  # нормаль лицевой грани смотрит на водителя (-y_sign) и вверх (+Z)!
    make_box(
        f"CabDashBinnacle_{end_tag}", (1.02, 0.22, 0.36),
        (x_drv, y_dash + y_sign * 0.05, zf + 0.61),
        rotation=(tilt_g, 0.0, 0.0), bevel=0.014,
        mat_name="trim_black_matte", col=col, parent=parent
    )
    # Тонкий верхний антибликовый козырёк СТРОГО НАД приборной панелью (не закрывает шкалы!)
    make_box(
        f"CabDashVisor_{end_tag}", (1.06, 0.24, 0.026),
        (x_drv, y_dash + y_sign * 0.06, zf + 0.785),
        bevel=0.006, mat_name="trim_black_matte", col=col, parent=parent
    )
    # Левая тумба под рукоятку контроллера хода/тормоза (Sollwertgeber)
    x_ctrl = x_drv - y_sign * 0.60
    make_box(
        f"CabCtrlConsole_{end_tag}", (0.34, 0.58, 0.58),
        (x_ctrl, y_seat + y_sign * 0.34, zf + 0.29), bevel=0.012,
        mat_name="cockpit_dash_grey", col=col, parent=parent
    )
    # Правая боковая тумба пульта (под IBIS и кнопки дверей)
    x_ibis = x_drv + y_sign * 0.66
    make_box(
        f"CabRightConsole_{end_tag}", (0.42, 0.50, 0.52),
        (x_ibis, y_dash - y_sign * 0.14, zf + 0.26), bevel=0.012,
        mat_name="cockpit_dash_grey", col=col, parent=parent
    )

    # 2. ПРИБОРНАЯ ПАНЕЛЬ (спидометр 0..80 km/h, вольтметр 600V DC, амперметр, манометр, лампы!)
    # Вынесена строго на лицевую наклонную грань кожуха (лицом к водителю и вверх!)
    make_textured_plate(
        f"CabGaugesPanel_{end_tag}", width=0.96, height=0.33, thickness=0.014, axis="Y",
        location=(x_drv, y_dash - y_sign * 0.055, zf + 0.61 + 0.062),
        rotation=(tilt_g, 0.0, 0.0),
        mat_name="cockpit_gauges", col=col, parent=parent,
        flip_x=(y_sign < 0)
    )

    # 3. БОРТОВОЙ ТЕРМИНАЛ IBIS + КНОПКИ ДВЕРЕЙ на наклонном кронштейне справа на пульте!
    make_box(
        f"CabIbisHousing_{end_tag}", (0.38, 0.08, 0.22),
        (x_ibis, y_dash - y_sign * 0.05, zf + 0.60),
        rotation=(math.radians(-36.0 * y_sign), 0.0, math.radians(-16.0 * y_sign)),
        bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent
    )
    make_textured_plate(
        f"CabIbisPanel_{end_tag}", width=0.35, height=0.19, thickness=0.012, axis="Y",
        location=(x_ibis - y_sign * 0.012, y_dash - y_sign * 0.088, zf + 0.60 + 0.028),
        rotation=(math.radians(-36.0 * y_sign), 0.0, math.radians(-16.0 * y_sign)),
        mat_name="cockpit_ibis", col=col, parent=parent,
        flip_x=(y_sign < 0)
    )

    # Объёмные физические клавиши дверей, звонка, песочницы и аварийного грибка на правой полке пульта!
    btn_cols = ["paint_door_yellow", "paint_door_yellow", "paint_door_yellow",
                "livery_drivesim_blue", "controller_knob_red", "paint_door_yellow"]
    for bi, bmat in enumerate(btn_cols):
        make_box(
            f"CabPhysBtn_{end_tag}_{bi}", (0.045, 0.045, 0.036),
            (x_ibis + y_sign * (-0.11 + (bi % 3) * 0.095),
             y_dash - y_sign * (0.22 + (bi // 3) * 0.085),
             zf + 0.535),
            bevel=0.005, mat_name=bmat, col=col, parent=parent
        )
    # Аварийный красный «грибок» Not-Aus!
    make_cylinder(
        f"CabNotAusStem_{end_tag}", radius=0.014, depth=0.038, segments=12, axis="Z",
        location=(x_drv + y_sign * 0.34, y_dash - y_sign * 0.22, zf + 0.515),
        mat_name="machined_steel", col=col, parent=parent
    )
    make_cylinder(
        f"CabNotAusCap_{end_tag}", radius=0.034, depth=0.024, segments=18, axis="Z",
        location=(x_drv + y_sign * 0.34, y_dash - y_sign * 0.22, zf + 0.542),
        bevel=0.006, mat_name="controller_knob_red", col=col, parent=parent
    )

    # 4. РУКОЯТКА КОНТРОЛЛЕРА ХОДА/ТОРМОЗА (SOLLWERTGEBER DUEWAG!) слева от водителя!
    # Направляющая кулиса контроллера (секторная прорезь)
    make_box(
        f"CabCtrlGate_{end_tag}", (0.15, 0.36, 0.055),
        (x_ctrl, y_seat + y_sign * 0.36, zf + 0.595), bevel=0.008,
        mat_name="brushed_aluminum", col=col, parent=parent
    )
    make_box(
        f"CabCtrlSlot_{end_tag}", (0.028, 0.30, 0.022),
        (x_ctrl, y_seat + y_sign * 0.36, zf + 0.620),
        mat_name="rubber_black", col=col, parent=parent
    )
    # Хромированный рычаг контроллера + эргономичная красная Т-рукоятка!
    make_strut(
        f"CabCtrlLever_{end_tag}",
        (x_ctrl, y_seat + y_sign * 0.36, zf + 0.60),
        (x_ctrl, y_seat + y_sign * 0.42, zf + 0.81),
        radius=0.013, segments=12, mat_name="chrome", col=col, parent=parent
    )
    make_cylinder(
        f"CabCtrlGrip_{end_tag}", radius=0.027, depth=0.145, segments=18, axis="X",
        location=(x_ctrl, y_seat + y_sign * 0.425, zf + 0.82),
        bevel=0.012, mat_name="controller_knob_red", col=col, parent=parent
    )
    # Малый рычаг реверсора (Vorwärts / 0 / Rückwärts) рядом с контроллером
    make_strut(
        f"CabReverser_{end_tag}",
        (x_ctrl + y_sign * 0.11, y_seat + y_sign * 0.44, zf + 0.58),
        (x_ctrl + y_sign * 0.11, y_seat + y_sign * 0.46, zf + 0.70),
        radius=0.009, segments=10, mat_name="machined_steel", col=col, parent=parent
    )
    make_cylinder(
        f"CabReverserKnob_{end_tag}", radius=0.019, depth=0.026, segments=14, axis="Z",
        location=(x_ctrl + y_sign * 0.11, y_seat + y_sign * 0.46, zf + 0.71),
        bevel=0.005, mat_name="gloss_black", col=col, parent=parent
    )

    # Радиотелефон (Funkgerät) и микрофон громкой связи на гибкой стойке!
    make_box(
        f"CabRadioBase_{end_tag}", (0.12, 0.22, 0.065),
        (x_ctrl - y_sign * 0.06, y_seat + y_sign * 0.10, zf + 0.60), bevel=0.008,
        mat_name="trim_black_matte", col=col, parent=parent
    )
    make_strut(
        f"CabMicNeck_{end_tag}",
        (x_drv - y_sign * 0.44, y_dash - y_sign * 0.08, zf + 0.56),
        (x_drv - y_sign * 0.30, y_seat + y_sign * 0.32, zf + 0.92),
        radius=0.007, segments=8, mat_name="gloss_black", col=col, parent=parent
    )
    make_cylinder(
        f"CabMicHead_{end_tag}", radius=0.020, depth=0.048, segments=12, axis="Y",
        location=(x_drv - y_sign * 0.30, y_seat + y_sign * 0.31, zf + 0.925),
        bevel=0.006, mat_name="trim_black_matte", col=col, parent=parent
    )

    # Педали безопасности (Totmannpedal / Sifa + педаль звонка) на полу под пультом!
    for px, ptag in ((x_drv - 0.12, "Sifa"), (x_drv + 0.14, "Bell")):
        make_box(
            f"CabPedal_{end_tag}_{ptag}", (0.09, 0.16, 0.045),
            (px, y_dash - y_sign * 0.26, zf + 0.025),
            rotation=(math.radians(-18.0 * y_sign), 0.0, 0.0),
            bevel=0.005, mat_name="step_ribbed_steel", col=col, parent=parent
        )

    # 5. ПНЕВМОКРЕСЛО ВАГОНОВОЖАТОГО (жёстко прикручено к полу Z = 0.88!)
    make_cylinder(f"CabSeatBase_{end_tag}", radius=0.14, depth=0.38, segments=18, axis="Z",
                  location=(x_drv, y_seat, zf + 0.18), mat_name="chassis_black", col=col, parent=parent)
    # Подушка сиденья
    cush = make_box(f"CabSeatCush_{end_tag}", (0.48, 0.46, 0.11),
                    (x_drv, y_seat, zf + 0.40), bevel=0.024,
                    mat_name="seat_fabric", col=col, parent=parent)
    assign_box_uv(cush.data, scale=2.2)
    # Спинка + подголовник
    back = make_box(f"CabSeatBack_{end_tag}", (0.46, 0.11, 0.62),
                    (x_drv, y_seat - y_sign * 0.20, zf + 0.72),
                    rotation=(math.radians(-8.0 * y_sign), 0.0, 0.0),
                    bevel=0.024, mat_name="seat_fabric", col=col, parent=parent)
    assign_box_uv(back.data, scale=2.2)
    make_box(f"CabSeatHead_{end_tag}", (0.28, 0.09, 0.18),
             (x_drv, y_seat - y_sign * 0.24, zf + 1.09), bevel=0.022,
             mat_name="seat_shell_dark", col=col, parent=parent)
    # 2 подлокотника
    for ax in (-0.27, 0.27):
        make_box(f"CabSeatArm_{end_tag}_{ax:+.2f}", (0.075, 0.34, 0.065),
                 (x_drv + ax, y_seat - y_sign * 0.03, zf + 0.62), bevel=0.014,
                 mat_name="seat_shell_dark", col=col, parent=parent)
        make_box(f"CabSeatArmPost_{end_tag}_{ax:+.2f}", (0.045, 0.065, 0.22),
                 (x_drv + ax, y_seat - y_sign * 0.16, zf + 0.50),
                 mat_name="chassis_black", col=col, parent=parent)

    # 6. ПЕРЕГОРОДКА ЗА КАБИНОЙ ВАГОНОВОЖАТОГО (отделяет кабину от салона/передней двери, БЕЗ СТЕКЛА!)
    y_part = y_sign * (S.HALF_L - 1.38)  # ±11.940 (аккуратно за креслом водителя!)
    # Сплошная нижняя часть перегородки слева (за спиной водителя) + рама до потолка
    x_p_side = -y_sign * 0.42
    make_box(f"CabPartitionLow_{end_tag}", (1.32, 0.055, 1.06),
             (x_p_side, y_part, zf + 0.52), bevel=0.008,
             mat_name="interior_wood_trim", col=col, parent=parent)
    # Вертикальные стойки перегородки до потолка (Z = 3.08 -> 0 floating!)
    for px in (-y_sign * 1.06, y_sign * 0.22):
        make_cylinder(f"CabPartPost_{end_tag}_{px:+.2f}", radius=0.022, depth=2.24, segments=12, axis="Z",
                      location=(px, y_part, zf + 1.11), mat_name="handrail_silver", col=col, parent=parent)
    make_box(f"CabPartTopBar_{end_tag}", (1.32, 0.055, 0.08),
             (x_p_side, y_part, 2.98), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)


def _build_articulation_turntable(art_tag, y_ctr, col, parent):
    """
    Строит культовый металлический поворотный напольный круг в узле сочленения DUEWAG N8C
    (строго как на фото салона c04: круглый диск с 4 секторами, кольцом и боковыми поручнями!).
    """
    zf = S.Z_FLOOR
    # Внешнее фиксирующее алюминиевое кольцо на полу
    make_hollow_cylinder(
        f"TurntableRing_{art_tag}", r_outer=0.92, r_inner=0.87, depth=0.026, segments=48, axis="Z",
        location=(0.0, y_ctr, zf + 0.006), mat_name="brushed_aluminum", col=col, parent=parent
    )
    # Основной стальной поворотный диск Ø1.74 м (плотно лежит на мосту сочленения!)
    make_cylinder(
        f"TurntableDisc_{art_tag}", radius=0.87, depth=0.028, segments=48, axis="Z",
        location=(0.0, y_ctr, zf + 0.004), bevel=0.004,
        mat_name="turntable_steel", col=col, parent=parent
    )
    # Крестообразные стальные накладки 4-секторного поворотного диска (точно как на фото c04!)
    make_box(f"TurntableSeamX_{art_tag}", (1.72, 0.032, 0.012),
             (0.0, y_ctr, zf + 0.018), bevel=0.002, mat_name="trim_black_matte", col=col, parent=parent)
    make_box(f"TurntableSeamY_{art_tag}", (0.032, 1.72, 0.012),
             (0.0, y_ctr, zf + 0.018), bevel=0.002, mat_name="trim_black_matte", col=col, parent=parent)
    # 4 лючка ревизии шкворня в центрах четвертьсекторов (как на c04!)
    for sx in (-0.36, 0.36):
        for sy in (-0.36, 0.36):
            make_box(f"TurntablePlate_{art_tag}_{sx:+.1f}_{sy:+.1f}", (0.11, 0.11, 0.010),
                     (sx, y_ctr + sy, zf + 0.018), bevel=0.002,
                     mat_name="brushed_aluminum", col=col, parent=parent)

    # Боковые защитные поручни внутри гармошки (жёстко вварены в переднюю и заднюю рамы портала!)
    for sx, st in ((1.0, "R"), (-1.0, "L")):
        for hz in (1.76, 1.98):
            make_strut(
                f"ArtRail_{art_tag}_{st}_{hz:.2f}",
                (sx * 0.90, y_ctr - 0.44, hz),
                (sx * 0.90, y_ctr + 0.44, hz),
                radius=0.016, segments=10, mat_name="handrail_silver", col=col, parent=parent
            )
        # Боковая вертикальная перекладина-упор к полу
        make_strut(
            f"ArtPost_{art_tag}_{st}",
            (sx * 0.92, y_ctr, zf - 0.01),
            (sx * 0.92, y_ctr, 2.02),
            radius=0.018, segments=10, mat_name="handrail_silver", col=col, parent=parent
        )


def _build_seat_unit(name, x_ctr, y_ctr, face_dir, n_seats, col, parent):
    """
    Строит одиночное (n_seats=1) или сдвоенное (n_seats=2) трамвайное сиденье DUEWAG N8C
    с синей велюровой обивкой, деревянно-пластиковой задней стенкой (как на фото c04!),
    хромированной ручкой сверху и прочной рамой-опорой в пол и стену (0 floating!).
    """
    zf = S.Z_FLOOR
    seat_w = 0.44
    tot_w = seat_w * n_seats + (0.02 if n_seats == 2 else 0.0)
    side_sign = 1.0 if x_ctr > 0 else -1.0

    # 1. Прочная металлическая ножка-опора в пол + консольный кронштейн к боковой стенке (0 floating!)
    make_box(f"{name}_Leg", (0.055, 0.055, 0.42),
             (x_ctr - side_sign * (tot_w * 0.25), y_ctr, zf + 0.20),
             bevel=0.005, mat_name="chassis_black", col=col, parent=parent)
    make_box(f"{name}_FrameBar", (tot_w + 0.08, 0.055, 0.048),
             (x_ctr + side_sign * 0.04, y_ctr, zf + 0.39),
             bevel=0.004, mat_name="chassis_black", col=col, parent=parent)
    # Опора в боковую стенку кузова (X = ±1.09)
    make_box(f"{name}_WallMount", (0.14, 0.08, 0.08),
             (side_sign * 1.04, y_ctr, zf + 0.39), bevel=0.004,
             mat_name="chassis_black", col=col, parent=parent)

    # 2. Каждое посадочное место (подушка + спинка + деревянно-пластиковая задняя оболочка + ручка!)
    for i in range(n_seats):
        dx = (i - 0.5 * (n_seats - 1)) * (seat_w + 0.02)
        sx = x_ctr + dx
        # Нижняя раковина и мягкая подушка
        make_box(f"{name}_ShellB_{i}", (seat_w - 0.01, 0.42, 0.042),
                 (sx, y_ctr + face_dir * 0.02, zf + 0.42), bevel=0.008,
                 mat_name="seat_shell_dark", col=col, parent=parent)
        cush = make_box(f"{name}_Cush_{i}", (seat_w - 0.025, 0.40, 0.068),
                        (sx, y_ctr + face_dir * 0.03, zf + 0.465), bevel=0.018,
                        mat_name="seat_fabric", col=col, parent=parent)
        assign_box_uv(cush.data, scale=2.4)

        # Задняя деревянно-ламинатная оболочка спинки (как на фото c04!)
        y_bk = y_ctr - face_dir * 0.19
        make_box(f"{name}_BackWood_{i}", (seat_w - 0.01, 0.038, 0.54),
                 (sx, y_bk - face_dir * 0.015, zf + 0.72),
                 rotation=(math.radians(-10.0 * face_dir), 0.0, 0.0),
                 bevel=0.008, mat_name="interior_wood_trim", col=col, parent=parent)
        # Мягкая обивка спинки
        back = make_box(f"{name}_BackPad_{i}", (seat_w - 0.030, 0.062, 0.50),
                        (sx, y_bk + face_dir * 0.025, zf + 0.73),
                        rotation=(math.radians(-10.0 * face_dir), 0.0, 0.0),
                        bevel=0.018, mat_name="seat_fabric", col=col, parent=parent)
        assign_box_uv(back.data, scale=2.4)

    # Верхний угловой хромированный поручень на проходном краю спинки!
    x_aisle = x_ctr - side_sign * (tot_w * 0.5 - 0.03)
    y_grab = y_ctr - face_dir * 0.24
    make_cylinder(f"{name}_GrabTop", radius=0.013, depth=0.22, segments=10, axis="X",
                  location=(x_aisle + side_sign * 0.10, y_grab, zf + 1.03),
                  mat_name="handrail_silver", col=col, parent=parent)
    for gx in (x_aisle, x_aisle + side_sign * 0.20):
        make_cylinder(f"{name}_GrabLeg_{gx:+.2f}", radius=0.012, depth=0.085, segments=8, axis="Z",
                      location=(gx, y_grab, zf + 0.995),
                      mat_name="handrail_silver", col=col, parent=parent)


def _build_salon_seats_handrails_and_lights(col, root):
    """
    Размещает 54 пассажирских сиденья (2+1: по 18 в секциях A, C, B),
    непрерывные потолочные и вертикальные поручни (пол-потолок = 0 floating!),
    оранжевые компостеры билетов у дверей и потолочные люминесцентные плафоны!
    """
    zf = S.Z_FLOOR        # 0.880 м
    zc = 3.065            # нижняя плоскость потолка салона

    # 1. РАССТАНОВКА 54 СИДЕНИЙ (схема 2+1: слева сдвоенные X = -0.64, справа одиночные X = +0.84)
    # Секция A: 4 ряда между Door 1 и Door 2 + 2 ряда между Door 2 и гармошкой A-C = 6 рядов * 3 = 18 мест
    # Секция C: 6 рядов между гармошками A-C и C-B = 6 рядов * 3 = 18 мест (визави по 3+3!)
    # Секция B: 6 рядов зеркально секции A = 18 мест! Итого ровно 54 пассажирских места!
    seat_rows = [
        # Секция A (6 рядов -> 18 мест)
        ("A1", 10.35,  1.0), ("A2",  9.50,  1.0), ("A3",  8.50, -1.0), ("A4",  7.60,  1.0),
        ("A5",  5.02, -1.0), ("A6",  4.22,  1.0),
        # Средняя секция C (6 рядов -> 18 мест)
        ("C1",  2.22, -1.0), ("C2",  1.38,  1.0), ("C3",  0.48, -1.0),
        ("C4", -0.48,  1.0), ("C5", -1.38, -1.0), ("C6", -2.22,  1.0),
        # Секция B (6 рядов -> 18 мест)
        ("B1", -4.22, -1.0), ("B2", -5.02,  1.0),
        ("B3", -7.60, -1.0), ("B4", -8.50,  1.0), ("B5", -9.50, -1.0), ("B6", -10.35, -1.0),
    ]
    for rtag, yr, fdir in seat_rows:
        # Слева (-X): сдвоенное сиденье (X_ctr = -0.63 -> занимает -1.08..-0.18, проход остаётся свободным!)
        _build_seat_unit(f"Seat2_{rtag}_L", -0.63, yr, fdir, 2, col, root)
        # Справа (+X): одиночное сиденье (X_ctr = +0.84 -> занимает +0.62..+1.06, широкий проход 0.80 м!)
        _build_seat_unit(f"Seat1_{rtag}_R",  0.84, yr, fdir, 1, col, root)

    # 2. ПРОДОЛЬНЫЕ ПОТОЛОЧНЫЕ ПОРУЧНИ + ПОДВЕСЫ В ПОТОЛОК + ВЕРТИКАЛЬНЫЕ СТОЙКИ ПОЛ-ПОТОЛОК (0 floating!)
    sec_spans = [
        ("A",  3.75, 11.85),
        ("C", -2.65,  2.65),
        ("B", -11.85, -3.75),
    ]
    z_rail_top = 2.66
    for sec, y0, y1 in sec_spans:
        ym = 0.5 * (y0 + y1)
        slen = y1 - y0
        for sx, st in ((-0.32, "L"), (0.48, "R")):
            # Продольный потолочный поручень
            make_cylinder(
                f"CeilHandrail_{sec}_{st}", radius=0.017, depth=slen, segments=12, axis="Y",
                location=(sx, ym, z_rail_top), mat_name="handrail_silver", col=col, parent=root
            )
            # Частые вертикальные кронштейны в потолок (каждые ~1.6 м)
            n_hang = max(3, int(slen / 1.55) + 1)
            for k in range(n_hang):
                yk = y0 + 0.15 + k * ((slen - 0.30) / max(1, n_hang - 1))
                make_strut(
                    f"CeilRailHang_{sec}_{st}_{k}",
                    (sx, yk, z_rail_top - 0.01),
                    (sx, yk, zc + 0.03),
                    radius=0.013, segments=10, mat_name="handrail_silver", col=col, parent=root
                )

        # Центральная линия люминесцентных плафонов освещения на потолке (плотно в потолке -> 0 floating!)
        n_lamps = max(2, int(slen / 2.2))
        for k in range(n_lamps):
            yk = y0 + 0.85 + k * ((slen - 1.70) / max(1, n_lamps - 1))
            make_box(f"CeilLampFrame_{sec}_{k}", (0.28, 1.32, 0.048),
                     (0.0, yk, zc - 0.012), bevel=0.006,
                     mat_name="brushed_aluminum", col=col, parent=root)
            make_box(f"CeilLampDiff_{sec}_{k}", (0.22, 1.24, 0.028),
                     (0.0, yk, zc - 0.032), bevel=0.005,
                     mat_name="interior_lamp_emissive", col=col, parent=root)

    # Вертикальные стойки-поручни ОТ ПОЛА (Z=0.86) ДО ПОТОЛКА (Z=3.09) + оранжевые компостеры билетов (как на c04!)
    stanchions = [
        # У дверей секции A (правых и левых!)
        ("A_D1_R",  0.54, 10.90, True,  True),
        ("A_D2F_R", 0.54,  6.98, True,  True),
        ("A_D2R_R", 0.54,  5.54, True,  False),
        ("A_D2F_L",-0.54,  6.98, True,  True),
        ("A_D2R_L",-0.54,  5.54, True,  False),
        ("A_Mid_L",-0.22,  9.00, False, False),
        ("A_End_R", 0.50,  3.88, False, False),
        # В средней секции C
        ("C_F_L",  -0.22,  1.80, False, False),
        ("C_F_R",   0.52,  1.80, False, False),
        ("C_M_L",  -0.22,  0.00, False, False),
        ("C_M_R",   0.52,  0.00, False, False),
        ("C_R_L",  -0.22, -1.80, False, False),
        ("C_R_R",   0.52, -1.80, False, False),
        # У дверей секции B
        ("B_End_L",-0.50, -3.88, False, False),
        ("B_D1F_R", 0.54, -5.54, True,  False),
        ("B_D1R_R", 0.54, -6.98, True,  True),
        ("B_D1F_L",-0.54, -5.54, True,  False),
        ("B_D1R_L",-0.54, -6.98, True,  True),
        ("B_Mid_R", 0.50, -9.00, False, False),
        ("B_D2_L", -0.54,-10.90, True,  True),
    ]
    for stag, sx, sy, is_door_pole, has_validator in stanchions:
        pmat = "handrail_yellow" if is_door_pole else "handrail_silver"
        # Вертикальная труба от пола (0.86) до потолка (3.09)
        make_cylinder(
            f"Stanchion_{stag}", radius=0.018, depth=2.24, segments=12, axis="Z",
            location=(sx, sy, zf + 1.11), mat_name=pmat, col=col, parent=root
        )
        # Нижний и верхний монтажные фланцы
        make_cylinder(f"StanchFlangeB_{stag}", radius=0.036, depth=0.025, segments=12, axis="Z",
                      location=(sx, sy, zf + 0.008), mat_name="chassis_black", col=col, parent=root)
        make_cylinder(f"StanchFlangeT_{stag}", radius=0.036, depth=0.025, segments=12, axis="Z",
                      location=(sx, sy, zc - 0.005), mat_name="chassis_black", col=col, parent=root)
        # Горизонтальная перемычка к ближайшему продольному потолочному поручню (на Z = 2.66)
        x_target = 0.48 if sx > 0 else -0.32
        if abs(sx - x_target) > 0.02:
            make_strut(f"StanchTie_{stag}", (sx, sy, z_rail_top), (x_target, sy, z_rail_top),
                       radius=0.014, segments=10, mat_name=pmat, col=col, parent=root, extend=0.01)

        # Оранжевый компостер билетов на вертикальном поручне (как на реальном фото c04!)
        if has_validator:
            make_box(f"TicketValidator_{stag}", (0.11, 0.13, 0.22),
                     (sx, sy, zf + 1.18), bevel=0.014,
                     mat_name="validator_orange", col=col, parent=root)
            make_box(f"TicketValSlot_{stag}", (0.116, 0.085, 0.022),
                     (sx, sy, zf + 1.16), mat_name="rubber_black", col=col, parent=root)

    # Поручни спуска на ступеньках в дверных порталах (привязаны к стенкам шахты ступенек -> 0 floating!)
    for doors_list, s_sign in ((S.DOORS_RIGHT, 1.0), (S.DOORS_LEFT, -1.0)):
        for (dh, dl, kind, dtag) in doors_list:
            for ey, et in ((dh - 0.025, "F"), (dl + 0.025, "R")):
                # Наклонный жёлтый поручень вдоль стенки шахты ступенек от пола к входу
                make_strut(
                    f"DoorStepRail_{dtag}_{et}",
                    (s_sign * 0.62, ey, zf + 0.88),
                    (s_sign * 1.02, ey, zf + 0.34),
                    radius=0.016, segments=10, mat_name="handrail_yellow", col=col, parent=root
                )
                # 2 крепления поручня в стенку шахты / стойку
                make_strut(
                    f"DoorStepRailFixT_{dtag}_{et}",
                    (s_sign * 0.62, ey, zf + 0.88),
                    (s_sign * 0.62, ey, zf - 0.01),
                    radius=0.016, segments=10, mat_name="handrail_yellow", col=col, parent=root
                )
                make_strut(
                    f"DoorStepRailFixB_{dtag}_{et}",
                    (s_sign * 1.02, ey, zf + 0.34),
                    (s_sign * 1.11, ey, zf + 0.34),
                    radius=0.014, segments=10, mat_name="handrail_yellow", col=col, parent=root
                )


def build_interior(root):
    """Строит 2 зеркальные кабины вагоновожатого A/B, 2 поворотных диска и 54-местный салон N8C."""
    col_int = get_or_create_collection("10_Interior_Cabs_Salon")
    _build_driver_cab("A",  1.0, col_int, root)
    _build_driver_cab("B", -1.0, col_int, root)
    _build_articulation_turntable("AC", S.Y_ART_AC, col_int, root)
    _build_articulation_turntable("CB", S.Y_ART_CB, col_int, root)
    _build_salon_seats_handrails_and_lights(col_int, root)
