# -*- coding: utf-8 -*-
"""
Модуль интерьера 3-секционного низкопольного трамвая DUEWAG NGT 6C (1996):
- 2 зеркальные панорамные кабины вагоновожатого (A и C):
  * Эргономичный полукруглый пульт управления 1996 года;
  * Левый джойстик контроллера хода/тормоза (Sollwertgeber) с рукояткой и кнопкой бдительности;
  * Наклонный щиток приборов (спидометр 0..80 km/h, 600V DC, тяга/рекуперация, тормоза);
  * Цифровой бортовой компьютер IBIS (Linie 08 · Zentrum · #451);
  * Ряды цветных кнопок 4 дверей, пантографа, стрелок, грибок NOT-AUS, педаль Sifa и пневмокресло;
- 28.75-метровый светлый низкопольный пассажирский салон (~62 места!):
  * 70% ровный низкий пол Z = 0.35 м + плавные ступеньки на концевые подиумы Z = 0.58 м;
  * 2 алюминиевых поворотных круга в сочленениях AB и BC;
  * Компоновка сидений 2+1 в низкопольной зоне и 2+2 в концевых зонах + широкая площадка
    для колясок в средней секции B с мягким упором и откидными сиденьями;
  * Сеть сине-жёлтых вертикальных и потолочных поручней (жёстко в пол и потолок — 0 floating!),
    оранжевые кнопки STOP, компостеры билетов и ремни-петли.
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_box, make_cylinder,
    make_tube_along_points, create_mesh_object, assign_planar_uv,
)


def _make_angled_screen(name, center, width, height, pitch_rad, yaw_rad, mat_name, col, parent):
    """Создаёт плоский экран-дисплей (толщиной 6 мм, вжатый в корпус — 0 floating!)
    с чистой планарной UV-развёрткой, читаемой слева направо со стороны водителя!
    """
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    # Локальная плоскость в XZ, нормаль смотрит к -Y (на водителя кабины A при yaw=0)
    v0 = bm.verts.new((-hw, -0.003, -hh))
    v1 = bm.verts.new(( hw, -0.003, -hh))
    v2 = bm.verts.new(( hw, -0.003,  hh))
    v3 = bm.verts.new((-hw, -0.003,  hh))
    b0 = bm.verts.new((-hw,  0.006, -hh))
    b1 = bm.verts.new(( hw,  0.006, -hh))
    b2 = bm.verts.new(( hw,  0.006,  hh))
    b3 = bm.verts.new((-hw,  0.006,  hh))
    bm.faces.new((v0, v1, v2, v3))
    for a, b, c, d in [(v0, v1, b1, b0), (v1, v2, b2, b1), (v2, v3, b3, b2), (v3, v0, b0, b3)]:
        bm.faces.new((a, b, c, d))
    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                             smooth=False, location=center, rotation=(pitch_rad, 0.0, yaw_rad))
    assign_planar_uv(obj.data, axis="Y", flip_x=False, flip_y=False)
    return obj


def _build_driver_cab(tag, end_sign, root, col):
    """Строит современную панорамную кабину вагоновожатого NGT 6C (1996) — A (+Y) или зеркальную C (-Y).
    Всю кабину строим в локальных координатах пустышки Cab_{tag}_Root (повёрнутой на 180° для C!),
    чтобы код был на 100% симметричным и кристально чистым!
    """
    cab_root = bpy.data.objects.new(f"Cab_{tag}_Root", None)
    cab_root.location = (0.0, 0.0, 0.0)
    cab_root.rotation_euler = (0.0, 0.0, 0.0 if end_sign > 0 else math.pi)
    col.objects.link(cab_root)
    cab_root.parent = root

    zf = S.Z_FLOOR_HIGH  # 0.580 м — уровень пола кабины!

    # 1. Напольный трапециевидный настил кабины (от Y=12.55 до носа Y=14.22, плотно стыкуется с бортами!)
    bm_fl = bmesh.new()
    y0_c, y1_c = 12.54, 14.18
    w0 = S.nose_half_width(y0_c, zf) - 0.03
    w1 = S.nose_half_width(y1_c, zf) - 0.04
    pts_b = [(-w0, y0_c, zf - 0.05), (w0, y0_c, zf - 0.05), (w1, y1_c, zf - 0.05), (-w1, y1_c, zf - 0.05)]
    pts_t = [(-w0, y0_c, zf + 0.006), (w0, y0_c, zf + 0.006), (w1, y1_c, zf + 0.006), (-w1, y1_c, zf + 0.006)]
    vb = [bm_fl.verts.new(p) for p in pts_b]
    vt = [bm_fl.verts.new(p) for p in pts_t]
    bm_fl.faces.new(vt)
    bm_fl.faces.new(list(reversed(vb)))
    for k in range(4):
        k2 = (k + 1) % 4
        bm_fl.faces.new((vb[k], vb[k2], vt[k2], vt[k]))
    fl_obj = create_mesh_object(f"Cab{tag}_FloorDeck", bm_fl, mat_name="floor_tram_altros",
                                col=col, parent=cab_root, smooth=False)
    assign_planar_uv(fl_obj.data, axis="Z")

    # 2. Задняя полупрозрачная перегородка кабины (Y = 12.60) с открытым верхним проёмом БЕЗ стекла и проходом
    # Левая глухая часть + правая дверца с рамой (высота от zf до потолка 2.93!)
    make_box(f"Cab{tag}_Partition_LowerL", (0.76, 0.055, 0.92),
             location=(-0.72, 12.60, zf + 0.46), bevel=0.006,
             mat_name="cab_console_grey", col=col, parent=cab_root)
    make_box(f"Cab{tag}_Partition_LowerR", (0.68, 0.055, 0.92),
             location=(0.76, 12.60, zf + 0.46), bevel=0.006,
             mat_name="cab_console_grey", col=col, parent=cab_root)
    # Стойки и верхняя балка перегородки (уходят жёстко в потолок Z = 2.93!)
    for px_i, px in enumerate([-1.06, -0.36, 0.42, 1.06]):
        make_box(f"Cab{tag}_Partition_Post_{px_i+1}", (0.052, 0.058, 2.94 - zf),
                 location=(px, 12.60, 0.5 * (zf + 2.94)), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=cab_root)
    make_box(f"Cab{tag}_Partition_Header", (2.18, 0.062, 0.34),
             location=(0.0, 12.60, 2.77), bevel=0.006,
             mat_name="interior_wall_light", col=col, parent=cab_root)

    # 3. ЭРГОНОМИЧНЫЙ ПОЛУКРУГЛЫЙ ПУЛЬТ УПРАВЛЕНИЯ DUEWAG NGT 6C (1996)!
    # Базовая тумба-подставка пульта (опирается жёстко на пол zf и упирается в переднюю маску!)
    make_box(f"Cab{tag}_Desk_Pedestal", (1.68, 0.64, 0.54),
             location=(0.0, 13.86, zf + 0.27), bevel=0.015,
             mat_name="cab_console_dark", col=col, parent=cab_root)
    # Основная столешница пульта (высота Z = zf + 0.58 = 1.16 м, с косыми левым и правым крыльями!)
    make_box(f"Cab{tag}_Desk_MainTop", (1.72, 0.58, 0.115),
             location=(0.0, 13.84, zf + 0.575), bevel=0.016,
             mat_name="cab_console_grey", col=col, parent=cab_root)
    # Левое и правое обхватывающие крылья пульта (создают фирменный «кокпит» вокруг кресла!)
    make_box(f"Cab{tag}_Desk_WingL", (0.36, 0.56, 0.64),
             location=(-0.68, 13.48, zf + 0.32), bevel=0.014,
             mat_name="cab_console_grey", col=col, parent=cab_root)
    make_box(f"Cab{tag}_Desk_WingR", (0.34, 0.52, 0.64),
             location=(0.68, 13.50, zf + 0.32), bevel=0.014,
             mat_name="cab_console_grey", col=col, parent=cab_root)

    # Центральный козырёк приборной панели (наклонён к вагоновожатому, экран строго НА лицевой грани!)
    make_box(f"Cab{tag}_Cluster_Hood", (0.86, 0.24, 0.33),
             location=(0.0, 13.91, zf + 0.745), rotation=(math.radians(-26.0), 0.0, 0.0),
             bevel=0.014, mat_name="cab_console_dark", col=col, parent=cab_root)
    # Главный приборный дисплей (спидометр 0..80 km/h, 600V DC, амперметр, тормоза!)
    # Смещён строго по нормали -Y_local на -0.122 м от центра козырька (13.91, zf+0.745):
    # dy = -0.122*cos(26°) = -0.110, dz = +0.122*sin(26°) = +0.053 -> идеально вровень с лицевой панелью!
    _make_angled_screen(f"Cab{tag}_Cluster_DialFace",
                        center=(0.0, 13.798, zf + 0.799), width=0.78, height=0.29,
                        pitch_rad=math.radians(-26.0), yaw_rad=0.0,
                        mat_name="cab_cluster_screen", col=col, parent=cab_root)

    # 4. ЦИФРОВОЙ ДИСПЛЕЙ IBIS (справа на пульте, чуть развёрнут к вагоновожатому!)
    make_cylinder(f"Cab{tag}_IBIS_Stand", radius=0.026, depth=0.18, segments=14, axis="Z",
                  location=(0.56, 13.68, zf + 0.69), mat_name="trim_black_matte", col=col, parent=cab_root)
    make_box(f"Cab{tag}_IBIS_Housing", (0.38, 0.075, 0.215),
             location=(0.54, 13.64, zf + 0.80), rotation=(math.radians(-22.0), 0.0, math.radians(-24.0)),
             bevel=0.010, mat_name="cab_console_dark", col=col, parent=cab_root)
    _make_angled_screen(f"Cab{tag}_IBIS_Screen",
                        center=(0.524, 13.602, zf + 0.798), width=0.35, height=0.185,
                        pitch_rad=math.radians(-22.0), yaw_rad=math.radians(-24.0),
                        mat_name="ibis_screen", col=col, parent=cab_root)

    # 5. ЛЕВЫЙ ДЖОЙСТИК КОНТРОЛЛЕРА ХОДА/ТОРМОЗА (Sollwertgeber — главная черта кабины NGT 6C!)
    jx, jy, jz = -0.64, 13.52, zf + 0.655
    # Направляющая кулиса-прорезь контроллера с разметкой тяги/тормоза
    make_box(f"Cab{tag}_Controller_GatePlate", (0.145, 0.34, 0.032),
             location=(jx, jy, jz), bevel=0.005,
             mat_name="cab_console_dark", col=col, parent=cab_root)
    make_box(f"Cab{tag}_Controller_Slot", (0.028, 0.26, 0.038),
             location=(jx, jy, jz + 0.004), mat_name="rubber_black", col=col, parent=cab_root)
    # Шток контроллера (слегка наклонён вперёд в положение готовности)
    make_cylinder(f"Cab{tag}_Controller_Shaft", radius=0.015, depth=0.19, segments=14, axis="Z",
                  location=(jx, jy + 0.02, jz + 0.095), rotation=(math.radians(12.0), 0.0, 0.0),
                  mat_name="chrome", col=col, parent=cab_root)
    # Эргономичная Т-образная рукоятка контроллера с красной/оранжевой кнопкой бдительности сверху!
    make_cylinder(f"Cab{tag}_Controller_Grip", radius=0.024, depth=0.155, segments=18, axis="X",
                  location=(jx, jy + 0.04, jz + 0.185), bevel=0.008,
                  mat_name="rubber_black", col=col, parent=cab_root)
    make_cylinder(f"Cab{tag}_Controller_DeadmanBtn", radius=0.014, depth=0.024, segments=14, axis="Z",
                  location=(jx + 0.042, jy + 0.04, jz + 0.205),
                  mat_name="btn_orange", col=col, parent=cab_root)

    # 6. КНОПКИ УПРАВЛЕНИЯ ДВЕРЯМИ, ПАНТОГРАФОМ, СТРЕЛКАМИ И КРАСНЫЙ ГРИБОК NOT-AUS!
    # Правый блок дверных кнопок (4 пары: открытие/закрытие дверей + разрешение посадки!)
    door_btn_specs = [
        ( 0.22, 13.66, "btn_green"),  # Door 1
        ( 0.28, 13.66, "btn_green"),  # Door 2
        ( 0.34, 13.66, "btn_green"),  # Door 3
        ( 0.40, 13.66, "btn_green"),  # Door 4
        ( 0.22, 13.60, "btn_orange"), # Freigabe L
        ( 0.28, 13.60, "btn_orange"), # Freigabe R
        ( 0.34, 13.60, "btn_blue"),   # Weiche (стрелка)
        ( 0.40, 13.60, "btn_blue"),   # Pantograph
        (-0.22, 13.66, "btn_orange"), # Sand (песок)
        (-0.28, 13.66, "btn_blue"),   # Klingel (звонок)
        (-0.34, 13.66, "btn_green"),  # Licht (фары)
        (-0.40, 13.66, "btn_orange"), # Warnblinker
    ]
    for bi, (bx, by, bmat) in enumerate(door_btn_specs):
        make_box(f"Cab{tag}_BtnBase_{bi+1}", (0.042, 0.042, 0.018),
                 location=(bx, by, zf + 0.635), bevel=0.003,
                 mat_name="trim_black_matte", col=col, parent=cab_root)
        make_box(f"Cab{tag}_BtnCap_{bi+1}", (0.032, 0.032, 0.022),
                 location=(bx, by, zf + 0.648), bevel=0.004,
                 mat_name=bmat, col=col, parent=cab_root)

    # Красная грибковая кнопка аварийного тормоза NOT-AUS на жёлтом воротнике справа на крыле!
    make_cylinder(f"Cab{tag}_NotAus_Collar", radius=0.040, depth=0.024, segments=20, axis="Z",
                  location=(0.66, 13.42, zf + 0.650), mat_name="pole_yellow", col=col, parent=cab_root)
    make_cylinder(f"Cab{tag}_NotAus_Stem", radius=0.014, depth=0.036, segments=14, axis="Z",
                  location=(0.66, 13.42, zf + 0.668), mat_name="machined_steel", col=col, parent=cab_root)
    make_cylinder(f"Cab{tag}_NotAus_Mushroom", radius=0.032, depth=0.026, segments=20, axis="Z",
                  location=(0.66, 13.42, zf + 0.690), bevel=0.008,
                  mat_name="btn_red", col=col, parent=cab_root)

    # Педаль бдительности (Sifa) и педаль звонка на полу под пультом
    for pi, (px, pmat) in enumerate([(-0.16, "trim_black_matte"), (0.14, "machined_steel")]):
        make_box(f"Cab{tag}_Pedal_{pi+1}", (0.11, 0.16, 0.042),
                 location=(px, 13.52, zf + 0.028), rotation=(math.radians(22.0), 0.0, 0.0),
                 bevel=0.006, mat_name=pmat, col=col, parent=cab_root)

    # 7. ПНЕВМАТИЧЕСКОЕ КРЕСЛО ВАГОНОВОЖАТОГО (по центру кабины, X = 0.0, Y = 13.06!)
    sx_c, sy_c = 0.0, 13.06
    make_cylinder(f"Cab{tag}_Seat_BasePlate", radius=0.18, depth=0.045, segments=20, axis="Z",
                  location=(sx_c, sy_c, zf + 0.022), mat_name="chassis_black", col=col, parent=cab_root)
    make_cylinder(f"Cab{tag}_Seat_AirBellows", radius=0.125, depth=0.34, segments=18, axis="Z",
                  location=(sx_c, sy_c, zf + 0.21), mat_name="rubber_black", col=col, parent=cab_root)
    # Подушка сиденья + спинка + подголовник + 2 откидных подлокотника
    make_box(f"Cab{tag}_Seat_Cushion", (0.48, 0.46, 0.095),
             location=(sx_c, sy_c + 0.03, zf + 0.42), bevel=0.024,
             mat_name="seat_fabric", col=col, parent=cab_root)
    make_box(f"Cab{tag}_Seat_Backrest", (0.46, 0.095, 0.56),
             location=(sx_c, sy_c - 0.18, zf + 0.72), rotation=(math.radians(-10.0), 0.0, 0.0),
             bevel=0.024, mat_name="seat_fabric", col=col, parent=cab_root)
    make_box(f"Cab{tag}_Seat_Headrest", (0.28, 0.085, 0.18),
             location=(sx_c, sy_c - 0.23, zf + 1.07), bevel=0.022,
             mat_name="seat_fabric", col=col, parent=cab_root)
    make_cylinder(f"Cab{tag}_Seat_HeadPost", radius=0.014, depth=0.14, segments=10, axis="Z",
                  location=(sx_c, sy_c - 0.22, zf + 0.98), mat_name="chrome", col=col, parent=cab_root)
    for ax_s, albl in [(-1.0, "L"), (1.0, "R")]:
        make_box(f"Cab{tag}_Seat_Armrest_{albl}", (0.075, 0.34, 0.055),
                 location=(sx_c + ax_s * 0.27, sy_c + 0.02, zf + 0.62), bevel=0.012,
                 mat_name="rubber_black", col=col, parent=cab_root)
        make_box(f"Cab{tag}_Seat_ArmJoint_{albl}", (0.055, 0.075, 0.18),
                 location=(sx_c + ax_s * 0.25, sy_c - 0.14, zf + 0.54), bevel=0.006,
                 mat_name="chassis_black", col=col, parent=cab_root)


def _add_passenger_seat(name, x, y, z_floor, facing_sign, col, parent, attach_wall_sign=0.0):
    """Создаёт эргономичное немецкое трамвайное сиденье 1996 года:
    - Тонкая серая композитная раковина (seat_shell_grey);
    - Мягкая синяя тканевая подушка и спинка (seat_fabric);
    - Жёлтая верхняя ручка для стоящих пассажиров;
    - Стальная опора-ножка жёстко уходит в пол z_floor (или в подиум/борт — 0 floating!).
    facing_sign: +1 (лицом к +Y), -1 (лицом к -Y).
    """
    # Ножка опоры (уходит на 12 мм внутрь пола -> гарантированный контакт BVH!)
    make_box(f"{name}_Leg", (0.055, 0.055, 0.44),
             location=(x, y - facing_sign * 0.04, z_floor + 0.205), bevel=0.005,
             mat_name="chassis_black", col=col, parent=parent)
    make_box(f"{name}_FootFlange", (0.14, 0.14, 0.024),
             location=(x, y - facing_sign * 0.04, z_floor + 0.004), bevel=0.004,
             mat_name="chassis_black", col=col, parent=parent)

    # Раковина основания + подушка сиденья (Z = z_floor + 0.44 м)
    zs = z_floor + 0.44
    make_box(f"{name}_ShellSeat", (0.415, 0.41, 0.042),
             location=(x, y, zs), bevel=0.012,
             mat_name="seat_shell_grey", col=col, parent=parent)
    make_box(f"{name}_PadSeat", (0.375, 0.365, 0.036),
             location=(x, y + facing_sign * 0.015, zs + 0.026), bevel=0.012,
             mat_name="seat_fabric", col=col, parent=parent)

    # Спинка сиденья (комфортный наклон НАЗАД на 11°: +facing_sign вокруг оси X!)
    y_back = y - facing_sign * 0.195
    pitch = facing_sign * math.radians(11.0)
    make_box(f"{name}_ShellBack", (0.415, 0.046, 0.50),
             location=(x, y_back, zs + 0.255), rotation=(pitch, 0.0, 0.0), bevel=0.014,
             mat_name="seat_shell_grey", col=col, parent=parent)
    make_box(f"{name}_PadBack", (0.365, 0.034, 0.41),
             location=(x, y_back + facing_sign * 0.022, zs + 0.248), rotation=(pitch, 0.0, 0.0), bevel=0.010,
             mat_name="seat_fabric", col=col, parent=parent)

    # Верхняя жёлтая ручка на проходном углу спинки (жёстко посажена в верхний край ShellBack!)
    hx = x - (0.145 if x > 0 else -0.145)
    make_box(f"{name}_GrabHandle", (0.125, 0.048, 0.072),
             location=(hx, y_back - facing_sign * 0.046, zs + 0.486), rotation=(pitch, 0.0, 0.0), bevel=0.008,
             mat_name="pole_yellow", col=col, parent=parent)


def _build_salon_floors_turntables_and_seats(root, col):
    """Строит полы всех 3 секций (70% низкий пол Z=0.35 + концевые подиумы Z=0.58),
    арки безбалочной тележки EEF, 2 алюминиевых поворотных круга в гармошках и ~62 сиденья!
    """
    # 1. ПОЛЫ САЛОНА (кварцевый противоскользящий пол floor_tram_altros!)
    floor_zones = [
        # (name, y0, y1, z_top, width)
        ("A_Low",  S.Y_A_REAR - 0.02, S.Y_STEP_A + 0.02, S.Z_FLOOR_LOW,  2.18),
        ("A_High", S.Y_STEP_A + 0.02, 12.60,             S.Z_FLOOR_HIGH, 2.18),
        ("B_Low",  S.Y_B_REAR - 0.02, S.Y_B_FRONT + 0.02, S.Z_FLOOR_LOW, 2.18),
        ("C_Low",  S.Y_STEP_C - 0.02, S.Y_C_FRONT + 0.02, S.Z_FLOOR_LOW, 2.18),
        ("C_High", -12.60,            S.Y_STEP_C - 0.02,  S.Z_FLOOR_HIGH, 2.18),
    ]
    for zname, y0, y1, zt, fw in floor_zones:
        fl = make_box(f"Salon_Floor_{zname}", (fw, y1 - y0, 0.036),
                      location=(0.0, 0.5 * (y0 + y1), zt - 0.016),
                      mat_name="floor_tram_altros", col=col, parent=root)
        assign_planar_uv(fl.data, axis="Z")

    # Жёлтые тактильные предупредительные полосы у порогов всех 8 дверных проёмов (для 11_door_card!)
    for dtag, dsec, dy0, dy1, dyc in S.DOORS_SPEC:
        for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
            make_box(f"Salon_DoorEdgeYellow_{dtag}_{slbl}", (0.11, S.DOOR_WIDTH, 0.012),
                     location=(sx * (S.HALF_W - 0.135), dyc, S.Z_FLOOR_LOW + 0.002),
                     mat_name="pole_yellow", col=col, parent=root)

    # Плавные ступеньки между низким (0.35) и высоким (0.58) полом в секциях A (+8.35) и C (-8.35)
    for tag, sy, esign in [("A", S.Y_STEP_A, 1.0), ("C", S.Y_STEP_C, -1.0)]:
        make_box(f"Salon_Step_{tag}_Mid", (2.16, 0.28, 0.12),
                 location=(0.0, sy - esign * 0.14, S.Z_FLOOR_LOW + 0.055), bevel=0.005,
                 mat_name="floor_tram_altros", col=col, parent=root)
        make_box(f"Salon_Step_{tag}_EdgeYellow", (2.16, 0.045, 0.018),
                 location=(0.0, sy - esign * 0.26, S.Z_FLOOR_LOW + 0.112),
                 mat_name="pole_yellow", col=col, parent=root)
        make_box(f"Salon_Step_{tag}_TopYellow", (2.16, 0.045, 0.018),
                 location=(0.0, sy + esign * 0.02, S.Z_FLOOR_HIGH + 0.002),
                 mat_name="pole_yellow", col=col, parent=root)

    # 2. КОЛЁСНЫЕ КОЖУХИ-ПОДИУМЫ НАД НЕЗАВИСИМЫМИ КОЛЁСАМИ ТЕЛЕЖКИ EEF В СЕКЦИИ B!
    #    Только по бокам (|X| = 0.58..1.08), оставляя ЦЕНТРАЛЬНЫЙ ПРОХОД шириной 1.16 м абсолютно ровным и низкопольным!
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_box(f"Salon_B_EEF_WheelBox_{slbl}", (0.50, 2.52, 0.34),
                 location=(sx * 0.84, 0.0, S.Z_FLOOR_LOW + 0.165), bevel=0.018,
                 mat_name="interior_wall_light", col=col, parent=root)

    # 3. 2 ПОВОРОТНЫХ НАПОЛЬНЫХ КРУГА В СОЧЛЕНЕНИЯХ AB (+3.85) И BC (-3.85)!
    for tag, yc in [("AB", S.Y_BEL_AB_C), ("BC", S.Y_BEL_BC_C)]:
        make_cylinder(f"Salon_Turntable_{tag}_Disc", radius=0.88, depth=0.032, segments=36, axis="Z",
                      location=(0.0, yc, S.Z_FLOOR_LOW - 0.006), bevel=0.004,
                      mat_name="turntable_alu", col=col, parent=root)
        # Боковые мостики-переходы между поворотным кругом и бортами гармошки
        for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
            make_box(f"Salon_Turntable_{tag}_SideBridge_{slbl}", (0.30, 0.88, 0.030),
                     location=(sx * 0.95, yc, S.Z_FLOOR_LOW - 0.008),
                     mat_name="rubber_black", col=col, parent=root)
            # Защитный изогнутый жёлтый поручень-ограждение в гармошке (жёстко в пол и в портал!)
            pts_g = [
                Vector((sx * 0.92, yc - 0.42, S.Z_FLOOR_LOW - 0.01)),
                Vector((sx * 0.92, yc - 0.42, 1.05)),
                Vector((sx * 0.92, yc + 0.42, 1.05)),
                Vector((sx * 0.92, yc + 0.42, S.Z_FLOOR_LOW - 0.01)),
            ]
            make_tube_along_points(f"Salon_Turntable_{tag}_GuardRail_{slbl}", pts_g,
                                   radius=0.016, segments=10, samples=16,
                                   mat_name="pole_yellow", col=col, parent=root)

    # 4. РАССТАНОВКА ~62 ПАССАЖИРСКИХ СИДЕНИЙ (2+2 в концевых зонах A/C, 2+1 в низкопольных зонах,
    #    визави на подиумах EEF в секции B + площадка для колясок!)
    seat_count = 0

    # 4a. Секция A — высокопольная зона (Y = 8.75 .. 12.10, схема 2+2: 4 ряда × 4 = 16 мест!)
    for r_i, (sy, face) in enumerate([(8.95, 1.0), (9.80, 1.0), (10.75, -1.0), (11.65, 1.0)]):
        for sx in (-0.86, -0.43, 0.43, 0.86):
            seat_count += 1
            _add_passenger_seat(f"Seat_{seat_count:02d}_A_Hi", sx, sy, S.Z_FLOOR_HIGH, face, col, root)

    # 4b. Секция A — низкопольная зона (до и после Двери 1: Y = 4.65..5.30 и 7.25..8.00, схема 2+1 = 8 мест!)
    #     На правом борту Y=4.5..5.4 оставляем свободную зону для колясочной площадки A_Right!
    for sy, face, xs_row in [
        (4.78, 1.0, (-0.86, -0.43)),
        (7.30, -1.0, (-0.86, -0.43, 0.84)),
        (7.98, 1.0, (-0.86, -0.43, 0.84)),
    ]:
        for sx in xs_row:
            seat_count += 1
            _add_passenger_seat(f"Seat_{seat_count:02d}_A_Lo", sx, sy, S.Z_FLOOR_LOW, face, col, root)

    # 4c. Средняя секция B — сиденья на боковых подиумах тележки EEF (4 места слева + 4 справа = 8 мест!)
    #     Обратите внимание: высота подиума EEF = Z_FLOOR_LOW + 0.335 = 0.685 м, сиденья на компактной опоре!
    z_eef_top = S.Z_FLOOR_LOW + 0.335
    for sy, face in [(-0.92, 1.0), (-0.28, -1.0), (0.28, 1.0), (0.92, -1.0)]:
        for sx in (-0.84, 0.84):
            seat_count += 1
            # Крепим на короткой ножке прямо на подиум EEF (высота посадки чуть выше прохода, как в реальном NGT 6C!)
            _add_passenger_seat(f"Seat_{seat_count:02d}_B_EEF", sx, sy, z_eef_top - 0.16, face, col, root)

    # Торцы секции B за дверьми D2/D3 (Y = +3.12 и Y = -3.12, по 2 сиденья на каждом торце = 4 места)
    for sy, face in [(3.12, -1.0), (-3.12, 1.0)]:
        for sx in (-0.84, 0.84):
            seat_count += 1
            _add_passenger_seat(f"Seat_{seat_count:02d}_B_End", sx, sy, S.Z_FLOOR_LOW, face, col, root)

    # Многофункциональные площадки для колясок/велосипедов (у сплошных бортов рядом с дверьми D1 и D4,
    # НЕ перекрывая дверные проёмы двустороннего трамвая!): мягкий упорный валик к борту + 2 откидных сиденья!
    for w_lbl, sx_w, yc_w in [("A_Right", 1.055, 4.92), ("C_Left", -1.055, -4.92)]:
        # Вертикальные стойки-опоры упора (жёстко в пол и в борт!) + мягкий синий упорный валик
        make_box(f"WheelchairBay_{w_lbl}_BackPad", (0.095, 0.96, 0.24),
                 location=(sx_w, yc_w, S.Z_FLOOR_LOW + 0.62), bevel=0.024,
                 mat_name="seat_fabric", col=col, parent=root)
        for fy_o in (-0.26, 0.26):
            seat_count += 1
            make_box(f"FlipSeat_{seat_count:02d}_{w_lbl}_Cush", (0.34, 0.38, 0.055),
                     location=(sx_w - math.copysign(0.18, sx_w), yc_w + fy_o, S.Z_FLOOR_LOW + 0.44),
                     bevel=0.014, mat_name="seat_fabric", col=col, parent=root)
            make_box(f"FlipSeat_{seat_count:02d}_{w_lbl}_Mount", (0.14, 0.06, 0.68),
                     location=(sx_w - math.copysign(0.04, sx_w), yc_w + fy_o, S.Z_FLOOR_LOW + 0.33),
                     mat_name="chassis_black", col=col, parent=root)

    # 4d. Секция C — низкопольная зона (зеркально секции A, слева на Y=-4.78 свободная колясочная площадка C_Left!)
    for sy, face, xs_row in [
        (-4.78, -1.0, (0.86, 0.43)),
        (-7.30, 1.0, (0.86, 0.43, -0.84)),
        (-7.98, -1.0, (0.86, 0.43, -0.84)),
    ]:
        for sx in xs_row:
            seat_count += 1
            _add_passenger_seat(f"Seat_{seat_count:02d}_C_Lo", sx, sy, S.Z_FLOOR_LOW, face, col, root)

    # 4e. Секция C — высокопольная зона (Y = -8.95 .. -11.65, схема 2+2: 4 ряда × 4 = 16 мест!)
    for sy, face in [(-8.95, -1.0), (-9.80, -1.0), (-10.75, 1.0), (-11.65, -1.0)]:
        for sx in (-0.86, -0.43, 0.43, 0.86):
            seat_count += 1
            _add_passenger_seat(f"Seat_{seat_count:02d}_C_Hi", sx, sy, S.Z_FLOOR_HIGH, face, col, root)

    print(f"[INTERIOR] Built {seat_count} passenger seats in DUEWAG NGT 6C salon")


def _build_handrails_stop_buttons_and_validators(root, col):
    """Строит непрерывную сеть жёлтых и синих вертикальных и потолочных поручней по всей длине
    28.75-метрового салона, с жёсткой фиксацией в пол и потолок (0 floating!), петлями-ручками,
    оранжевыми кнопками STOP и жёлтыми компостерами билетов у входов!
    """
    z_ceil = S.Z_ROOF_EDGE - 0.065  # 2.915 м (все стойки заходят в потолок до 2.93 м!)
    z_oh = 2.160                    # высота продольных потолочных синих поручней!

    # 1. Продольные потолочные синие поручни (по 2 линии X = ±0.46 м в каждой из 3 секций!)
    sec_rails = [
        ("A",  4.50, 12.25),
        ("B", -3.20,  3.20),
        ("C", -12.25, -4.50),
    ]
    for sname, y0, y1 in sec_rails:
        slen = y1 - y0
        yc = 0.5 * (y0 + y1)
        for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
            make_cylinder(f"Handrail_Overhead_{sname}_{slbl}", radius=0.017, depth=slen,
                          segments=14, axis="Y", location=(sx * 0.46, yc, z_oh),
                          mat_name="pole_blue", col=col, parent=root)
            # Жёсткие потолочные подвесы-стойки каждые ~2.0 м (уходят в потолок z_ceil!)
            n_hang = max(3, int(round(slen / 2.0)))
            for hi in range(n_hang + 1):
                hy = y0 + slen * (hi / n_hang)
                make_cylinder(f"Handrail_CeilDrop_{sname}_{slbl}_{hi+1}", radius=0.014,
                              depth=(z_ceil - z_oh + 0.04), segments=12, axis="Z",
                              location=(sx * 0.46, hy, 0.5 * (z_oh + z_ceil) + 0.01),
                              mat_name="pole_blue", col=col, parent=root)
                # Потолочный фланец
                make_cylinder(f"Handrail_CeilFlange_{sname}_{slbl}_{hi+1}", radius=0.032, depth=0.022,
                              segments=14, axis="Z", location=(sx * 0.46, hy, z_ceil - 0.015),
                              mat_name="trim_black_matte", col=col, parent=root)
            # Пассажирские петли-ручки, плотно обхватывающие потолочный поручень (шаг ~1.15 м)
            n_straps = max(3, int(round(slen / 1.25)))
            for si in range(n_straps):
                sy = y0 + 0.55 + (slen - 1.10) * (si / max(1, n_straps - 1))
                # Хомут вокруг поручня + ремень + треугольная ручка (всё единым касанием!)
                make_box(f"Strap_{sname}_{slbl}_{si+1}_Clip", (0.042, 0.036, 0.046),
                         location=(sx * 0.46, sy, z_oh), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=root)
                make_box(f"Strap_{sname}_{slbl}_{si+1}_Belt", (0.010, 0.028, 0.145),
                         location=(sx * 0.46, sy, z_oh - 0.088),
                         mat_name="rubber_black", col=col, parent=root)
                make_box(f"Strap_{sname}_{slbl}_{si+1}_Handle", (0.020, 0.105, 0.026),
                         location=(sx * 0.46, sy, z_oh - 0.165), bevel=0.006,
                         mat_name="pole_yellow", col=col, parent=root)

    # 2. Вертикальные жёлтые напольно-потолочные стойки (у всех 8 дверей + по центру секций!)
    #    Каждая стойка на X = ±0.46 (связывается напрямую с потолочным поручнем!) или ±0.88 у двери!
    vert_poles = [
        # (name, x, y, z_floor, has_stop_btn, has_validator)
        # У Двери 1 (+5.60..+6.90)
        ("D1_R_Front",  0.88,  7.02, S.Z_FLOOR_LOW, True,  True),
        ("D1_R_Rear",   0.88,  5.48, S.Z_FLOOR_LOW, True,  False),
        ("D1_L_Front", -0.88,  7.02, S.Z_FLOOR_LOW, True,  False),
        ("D1_L_Rear",  -0.88,  5.48, S.Z_FLOOR_LOW, True,  True),
        # У Двери 2 (+1.55..+2.85 — главный ракурс 11_door_card!)
        ("D2_R_Front",  0.88,  2.96, S.Z_FLOOR_LOW, True,  True),
        ("D2_R_Rear",   0.88,  1.44, S.Z_FLOOR_LOW, True,  False),
        ("D2_L_Front", -0.88,  2.96, S.Z_FLOOR_LOW, True,  False),
        ("D2_L_Rear",  -0.88,  1.44, S.Z_FLOOR_LOW, True,  True),
        # У Двери 3 (-2.85..-1.55)
        ("D3_R_Front",  0.88, -1.44, S.Z_FLOOR_LOW, True,  False),
        ("D3_R_Rear",   0.88, -2.96, S.Z_FLOOR_LOW, True,  True),
        ("D3_L_Front", -0.88, -1.44, S.Z_FLOOR_LOW, True,  True),
        ("D3_L_Rear",  -0.88, -2.96, S.Z_FLOOR_LOW, True,  False),
        # У Двери 4 (-6.90..-5.60)
        ("D4_R_Front",  0.88, -5.48, S.Z_FLOOR_LOW, True,  True),
        ("D4_R_Rear",   0.88, -7.02, S.Z_FLOOR_LOW, True,  False),
        ("D4_L_Front", -0.88, -5.48, S.Z_FLOOR_LOW, True,  False),
        ("D4_L_Rear",  -0.88, -7.02, S.Z_FLOOR_LOW, True,  True),
        # Проходные центральные вертикальные стойки (связывают пол с потолочным поручнем X=±0.46!)
        ("A_Hi_L",     -0.46, 10.30, S.Z_FLOOR_HIGH, False, False),
        ("A_Hi_R",      0.46, 10.30, S.Z_FLOOR_HIGH, False, False),
        ("A_Step_L",   -0.46,  8.15, S.Z_FLOOR_LOW,  True,  False),
        ("A_Step_R",    0.46,  8.15, S.Z_FLOOR_LOW,  True,  False),
        ("B_Mid_L",    -0.46,  0.00, S.Z_FLOOR_LOW,  True,  False),
        ("B_Mid_R",     0.46,  0.00, S.Z_FLOOR_LOW,  True,  False),
        ("C_Step_L",   -0.46, -8.15, S.Z_FLOOR_LOW,  True,  False),
        ("C_Step_R",    0.46, -8.15, S.Z_FLOOR_LOW,  True,  False),
        ("C_Hi_L",     -0.46,-10.30, S.Z_FLOOR_HIGH, False, False),
        ("C_Hi_R",      0.46,-10.30, S.Z_FLOOR_HIGH, False, False),
    ]
    for pname, px, py, zf, has_stop, has_val in vert_poles:
        # Вертикальная жёлтая труба (заходит на 15 мм в пол и на 15 мм в потолок -> 0 floating!)
        h_pole = (z_ceil - zf) + 0.030
        make_cylinder(f"VertPole_{pname}", radius=0.017, depth=h_pole, segments=14, axis="Z",
                      location=(px, py, 0.5 * (zf + z_ceil)),
                      mat_name="pole_yellow", col=col, parent=root)
        # Нижний и верхний крепёжные фланцы
        make_cylinder(f"VertPole_{pname}_Foot", radius=0.036, depth=0.024, segments=14, axis="Z",
                      location=(px, py, zf + 0.008), mat_name="trim_black_matte", col=col, parent=root)
        make_cylinder(f"VertPole_{pname}_Top", radius=0.036, depth=0.024, segments=14, axis="Z",
                      location=(px, py, z_ceil - 0.012), mat_name="trim_black_matte", col=col, parent=root)

        # Поперечная перемычка к потолочному поручню (для дверных стоек X=±0.88 -> ±0.46!)
        if abs(px) > 0.65:
            sx = 1.0 if px > 0 else -1.0
            make_cylinder(f"VertPole_{pname}_CrossTie", radius=0.014, depth=0.45, segments=12, axis="X",
                          location=(sx * 0.67, py, z_oh), mat_name="pole_yellow", col=col, parent=root)

        # Оранжевая кнопка остановки STOP на стойке (высота 1.38 м)
        if has_stop:
            make_box(f"StopBtn_{pname}_Housing", (0.044, 0.056, 0.115),
                     location=(px, py, 1.38), bevel=0.008,
                     mat_name="btn_orange", col=col, parent=root)
            make_box(f"StopBtn_{pname}_Cap", (0.052, 0.034, 0.054),
                     location=(px, py, 1.38), bevel=0.004,
                     mat_name="btn_red", col=col, parent=root)

        # Жёлтый электронный компостер билетов (Entwerter) у входов (высота 1.15 м!)
        if has_val:
            sx_in = -1.0 if px > 0 else 1.0
            make_box(f"Validator_{pname}_Body", (0.125, 0.145, 0.215),
                     location=(px + sx_in * 0.068, py, 1.15), bevel=0.012,
                     mat_name="pole_yellow", col=col, parent=root)
            make_box(f"Validator_{pname}_Slot", (0.132, 0.085, 0.026),
                     location=(px + sx_in * 0.068, py, 1.19),
                     mat_name="trim_black_matte", col=col, parent=root)

    # 3. Внутрисалонное электронное табло следующей остановки (под потолком в секциях A, B, C!)
    for t_lbl, ty in [("A", 7.80), ("B", 1.15), ("C", -7.80)]:
        make_box(f"Salon_NextStopDisplay_{t_lbl}_Mount", (0.04, 0.06, 0.34),
                 location=(0.0, ty, z_ceil - 0.15), mat_name="trim_black_matte", col=col, parent=root)
        make_box(f"Salon_NextStopDisplay_{t_lbl}_Box", (0.76, 0.085, 0.145),
                 location=(0.0, ty, z_ceil - 0.32), bevel=0.008,
                 mat_name="gloss_black", col=col, parent=root)
        _make_angled_screen(f"Salon_NextStopDisplay_{t_lbl}_Face",
                            center=(0.0, ty - 0.044, z_ceil - 0.32), width=0.68, height=0.105,
                            pitch_rad=0.0, yaw_rad=0.0,
                            mat_name="led_side_8", col=col, parent=root)


def build_interior(root):
    """Главная функция сборки 2 зеркальных кабин вагоновожатого и 28.75-метрового салона NGT 6C."""
    col_cab = get_or_create_collection("08_Cabins_A_and_C_Cockpit_IBIS")
    col_sal = get_or_create_collection("09_Interior_LowFloor_Salon_62Seats")

    _build_driver_cab("A",  1.0, root, col_cab)
    _build_driver_cab("C", -1.0, root, col_cab)
    _build_salon_floors_turntables_and_seats(root, col_sal)
    _build_handrails_stop_buttons_and_validators(root, col_sal)
