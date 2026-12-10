# -*- coding: utf-8 -*-
"""
Детализированный интерьер кабины водителя немецкого Koffer-RTW:
- Многоуровневая приборная панель коммерческого фургона с VDO-щитком приборов;
- Рулевая колонка и пивот руля `SteeringWheel` (4-спицевой фургонный руль с подрулевыми рычагами);
- Центральная консоль с радиостанцией BOS 4m (FUG 8b), тангентой на витом шнуре,
  пультом управления спецсигналами (Blaulicht / Martinshorn / Frontblitzer), дефлекторами и рычагом КПП;
- Два анатомических сиденья водителя и пассажира на стальных тумбах с подголовниками и ремнями;
- Педальный узел, ручной тормоз, верхняя полка кабины, солнцезащитные козырьки и зеркало.
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_tube_along_points, assign_planar_uv,
)


def _build_cab_seat(tag, x_c, col, parent):
    """Строит сиденье водителя/пассажира на жёсткой стальной тумбе, прикрученной к полу кабины."""
    y_c = 1.020
    z_floor = S.Z_CAB_FLOOR

    # Металлическая тумба основания (под сиденьем водителя в RTW обычно АКБ/предохранители)
    make_box(f"CabSeat_{tag}_Pedestal", size=(0.44, 0.44, 0.28),
             location=(x_c, y_c, z_floor + 0.135), bevel=0.012,
             mat_name="chassis_black", col=col, parent=parent)
    # Салазки
    for sx in (-0.17, 0.17):
        make_box(f"CabSeat_{tag}_Rail_{'L' if sx < 0 else 'R'}", size=(0.035, 0.46, 0.032),
                 location=(x_c + sx, y_c, z_floor + 0.285), bevel=0.004,
                 mat_name="forged_steel", col=col, parent=parent)
    # Подушка сиденья + боковые валики
    z_cush = z_floor + 0.345
    make_box(f"CabSeat_{tag}_Cushion", size=(0.49, 0.48, 0.115),
             location=(x_c, y_c + 0.02, z_cush), bevel=0.032,
             mat_name="cab_seat_fabric", col=col, parent=parent)
    for sx, btag in [(-0.22, "L"), (0.22, "R")]:
        make_box(f"CabSeat_{tag}_CushBolster_{btag}", size=(0.085, 0.46, 0.135),
                 location=(x_c + sx, y_c + 0.02, z_cush + 0.025), bevel=0.025,
                 mat_name="dash_dark_grey", col=col, parent=parent)

    # Спинка с лёгким откидом назад (~11°)
    y_back = y_c - 0.21
    z_back = z_cush + 0.34
    make_box(f"CabSeat_{tag}_Backrest", size=(0.48, 0.115, 0.62),
             location=(x_c, y_back, z_back), rotation=(math.radians(11.0), 0.0, 0.0),
             bevel=0.035, mat_name="cab_seat_fabric", col=col, parent=parent)
    for sx, btag in [(-0.22, "L"), (0.22, "R")]:
        make_box(f"CabSeat_{tag}_BackBolster_{btag}", size=(0.082, 0.135, 0.56),
                 location=(x_c + sx, y_back + 0.015, z_back), rotation=(math.radians(11.0), 0.0, 0.0),
                 bevel=0.024, mat_name="dash_dark_grey", col=col, parent=parent)

    # Подголовник на двух хромированных штырях
    z_hr = z_back + 0.40
    y_hr = y_back - 0.075
    for sx, ptag in [(-0.075, "L"), (0.075, "R")]:
        make_cylinder(f"CabSeat_{tag}_HeadrestPost_{ptag}", radius=0.008, depth=0.14, segments=10, axis="Z",
                      location=(x_c + sx, y_hr + 0.015, z_hr - 0.07),
                      rotation=(math.radians(11.0), 0.0, 0.0),
                      mat_name="chrome", col=col, parent=parent)
    make_box(f"CabSeat_{tag}_Headrest", size=(0.25, 0.095, 0.18),
             location=(x_c, y_hr, z_hr + 0.04), rotation=(math.radians(8.0), 0.0, 0.0),
             bevel=0.030, mat_name="dash_dark_grey", col=col, parent=parent)

    # Внутренний откидной подлокотник
    side_in = 1.0 if x_c < 0 else -1.0
    make_box(f"CabSeat_{tag}_InnerArmrest", size=(0.072, 0.34, 0.068),
             location=(x_c + side_in * 0.275, y_c - 0.03, z_cush + 0.22),
             bevel=0.016, mat_name="dash_dark_grey", col=col, parent=parent)


def _build_steering_wheel(col, root_parent):
    """Строит рулевую колонку и вращаемый пивот `SteeringWheel` (4-спицевой фургонный руль)."""
    piv_loc = Vector(S.PIVOT_STEER_WHEEL)
    # Наклон рулевой колонки фургона (~32° от горизонтали)
    tilt_rad = math.radians(-32.0)

    # Кожух рулевой колонки (жёстко соединён с торпедо и моторным щитом)
    make_cylinder("Steering_Column_Shaft", radius=0.022, depth=0.68, segments=14, axis="Y",
                  location=(piv_loc.x, piv_loc.y + 0.30, piv_loc.z - 0.19),
                  rotation=(tilt_rad, 0.0, 0.0),
                  mat_name="forged_steel", col=col, parent=root_parent)
    make_box("Steering_Column_Shroud", size=(0.135, 0.26, 0.130),
             location=(piv_loc.x, piv_loc.y + 0.14, piv_loc.z - 0.09),
             rotation=(tilt_rad, 0.0, 0.0), bevel=0.018,
             mat_name="dash_dark_grey", col=col, parent=root_parent)
    # Подрулевые переключатели поворотов и дворников
    for sx, stag in [(-1, "Turn"), (1, "Wiper")]:
        make_tube_along_points(
            f"Steering_Stalk_{stag}",
            [Vector((piv_loc.x + sx * 0.055, piv_loc.y + 0.08, piv_loc.z - 0.05)),
             Vector((piv_loc.x + sx * 0.175, piv_loc.y + 0.05, piv_loc.z - 0.02))],
            radius=0.0085, segments=8, samples=4,
            mat_name="trim_black_matte", col=col, parent=root_parent
        )

    # Пивот руля `SteeringWheel` (локальная ось Y — ось вращения руля!)
    sw_piv = make_empty("SteeringWheel", location=piv_loc, rotation=(tilt_rad, 0.0, 0.0),
                        col=col, parent=root_parent, size=0.04)

    # Обод руля Ø410 мм (R = 0.205 м) в плоскости XZ пивота
    r_rim = 0.205
    rim_pts = [Vector((r_rim * math.cos(2.0 * math.pi * k / 32), 0.0,
                       r_rim * math.sin(2.0 * math.pi * k / 32))) for k in range(32)]
    make_tube_along_points("SteeringWheel_Rim", rim_pts, radius=0.0195, segments=12, samples=32,
                           closed=True, cap_ends=False, mat_name="rubber_black", col=col, parent=sw_piv)

    # Центральная ступица (подушка безопасности + кнопка клаксона)
    make_box("SteeringWheel_Hub", size=(0.165, 0.072, 0.125),
             location=(0.0, 0.018, -0.008), bevel=0.022,
             mat_name="dash_dark_grey", col=col, parent=sw_piv)
    make_cylinder("SteeringWheel_Boss", radius=0.052, depth=0.065, segments=18, axis="Y",
                  location=(0.0, 0.055, 0.0), mat_name="trim_black_matte", col=col, parent=sw_piv)

    # 4 спицы руля
    spoke_angles = [math.radians(-16), math.radians(-164), math.radians(-58), math.radians(-122)]
    for idx, ang in enumerate(spoke_angles):
        p0 = Vector((0.055 * math.cos(ang), 0.015, 0.048 * math.sin(ang)))
        p1 = Vector((r_rim * math.cos(ang), 0.0, r_rim * math.sin(ang)))
        make_tube_along_points(f"SteeringWheel_Spoke_{idx}", [p0, p1], radius=0.016, segments=10, samples=5,
                               mat_name="dash_dark_grey", col=col, parent=sw_piv)

    return sw_piv


def build_cab_interior(root_parent):
    """Собирает полный интерьер кабины и возвращает пивот `SteeringWheel`."""
    col = get_or_create_collection("02_Cab_Interior")

    # 1. Торпедо (приборная панель во всю ширину кабины, плотно стыкуется с моторным щитом!)
    make_box("Cab_Dash_Upper", size=(1.76, 0.44, 0.145),
             location=(0.0, 1.88, 1.245), bevel=0.026,
             mat_name="dash_dark_grey", col=col, parent=root_parent)
    make_box("Cab_Dash_Lower", size=(1.74, 0.36, 0.340),
             location=(0.0, 1.92, 1.030), bevel=0.018,
             mat_name="cab_grey_plastic", col=col, parent=root_parent)
    # Козырёк приборного щитка перед водителем
    make_box("Cab_Dash_ClusterHood", size=(0.52, 0.24, 0.205),
             location=(-0.435, 1.77, 1.335), bevel=0.024,
             mat_name="dash_dark_grey", col=col, parent=root_parent)
    # Циферблаты VDO (текстура cab_cluster_vdo.png!)
    cl_face = make_box("Cab_Cluster_VDO_Face", size=(0.45, 0.012, 0.150),
                       location=(-0.435, 1.695, 1.325), rotation=(math.radians(-16.0), 0.0, 0.0),
                       mat_name="cab_cluster_tex", col=col, parent=root_parent)
    assign_planar_uv(cl_face.data, axis="Y", flip_x=False, flip_y=False)

    # Центральная башня консоли с радиостанцией BOS 4m и пультом спецсигналов Sondersignal!
    make_box("Cab_CenterConsole_Tower", size=(0.38, 0.28, 0.56),
             location=(0.0, 1.74, 1.03), bevel=0.016,
             mat_name="dash_dark_grey", col=col, parent=root_parent)
    make_box("Cab_CenterConsole_FloorTunnel", size=(0.32, 0.62, 0.26),
             location=(0.0, 1.56, 0.68), bevel=0.018,
             mat_name="dash_dark_grey", col=col, parent=root_parent)
    # Панель радиостанции и кнопок сирены/мигалок (PIL текстура!)
    rad_face = make_box("Cab_Radio_Siren_Panel", size=(0.32, 0.014, 0.165),
                        location=(0.0, 1.595, 1.165), rotation=(math.radians(-14.0), 0.0, 0.0),
                        mat_name="cab_siren_radio_tex", col=col, parent=root_parent)
    assign_planar_uv(rad_face.data, axis="Y", flip_x=False, flip_y=False)

    # Тангента / трубка радиосвязи BOS на кронштейне + витой шнур
    make_box("Cab_BOS_Handset_Cradle", size=(0.042, 0.036, 0.088),
             location=(0.205, 1.64, 1.17), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Cab_BOS_Handset_Body", size=(0.056, 0.044, 0.165),
             location=(0.235, 1.62, 1.18), rotation=(0.0, 0.0, math.radians(-15.0)),
             bevel=0.012, mat_name="gloss_black", col=col, parent=root_parent)
    make_tube_along_points(
        "Cab_BOS_Handset_Cord",
        [Vector((0.235, 1.62, 1.10)), Vector((0.21, 1.58, 0.99)),
         Vector((0.15, 1.60, 0.96)), Vector((0.12, 1.63, 1.08))],
        radius=0.007, segments=8, samples=14,
        mat_name="rubber_black", col=col, parent=root_parent
    )

    # Дефлекторы обдува и поручень пассажира
    for vx, vtag in [(-0.74, "L"), (-0.11, "CL"), (0.11, "CR"), (0.74, "R")]:
        make_box(f"Cab_AirVent_{vtag}", size=(0.11, 0.024, 0.075),
                 location=(vx, 1.66, 1.24), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=root_parent)
    make_tube_along_points(
        "Cab_Passenger_GrabHandle",
        [Vector((0.36, 1.72, 1.22)), Vector((0.36, 1.62, 1.22)),
         Vector((0.72, 1.62, 1.22)), Vector((0.72, 1.72, 1.22))],
        radius=0.014, segments=10, samples=10,
        mat_name="dash_dark_grey", col=col, parent=root_parent
    )

    # Рычаг КПП и рычаг стояночного тормоза (стержень входит в пыльник и набалдашник без зазора!)
    make_cylinder("Cab_ShiftBoot", radius=0.058, r_top=0.024, depth=0.105, segments=16, axis="Z",
                  location=(0.0, 1.54, 0.84), mat_name="rubber_black", col=col, parent=root_parent)
    make_tube_along_points(
        "Cab_ShiftLever",
        [Vector((0.0, 1.54, 0.82)), Vector((0.0, 1.46, 1.13))],
        radius=0.0095, segments=12, samples=6, mat_name="forged_steel", col=col, parent=root_parent
    )
    make_cylinder("Cab_ShiftKnob", radius=0.026, depth=0.056, segments=16, axis="Z",
                  location=(0.0, 1.46, 1.14), rotation=(math.radians(14.0), 0.0, 0.0),
                  bevel=0.012, mat_name="gloss_black", col=col, parent=root_parent)
    make_box("Cab_Handbrake_Lever", size=(0.032, 0.28, 0.036),
             location=(-0.16, 1.12, 0.72), rotation=(math.radians(18.0), 0.0, 0.0),
             bevel=0.008, mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Cab_Handbrake_Base", size=(0.062, 0.14, 0.16),
             location=(-0.16, 1.02, 0.63), bevel=0.006,
             mat_name="chassis_black", col=col, parent=root_parent)

    # Педальный узел (сцепление, тормоз, газ — крепятся к моторному щиту и накладкам без зазора!)
    for px, ptag in [(-0.56, "Clutch"), (-0.43, "Brake"), (-0.31, "Accel")]:
        make_tube_along_points(
            f"Cab_PedalArm_{ptag}",
            [Vector((px, 1.96, 0.90)), Vector((px, 1.84, 0.70))],
            radius=0.010, segments=8, samples=4, mat_name="forged_steel", col=col, parent=root_parent
        )
        make_box(f"Cab_PedalPad_{ptag}", size=(0.056 if ptag != "Accel" else 0.044, 0.020, 0.075 if ptag != "Accel" else 0.115),
                 location=(px, 1.835, 0.70), rotation=(math.radians(-28.0), 0.0, 0.0),
                 bevel=0.004, mat_name="rubber_black", col=col, parent=root_parent)

    # 2. Рулевая колонка и пивот `SteeringWheel`
    sw_piv = _build_steering_wheel(col, root_parent)

    # 3. Сиденья водителя и пассажира
    _build_cab_seat("Driver", -0.455, col, root_parent)
    _build_cab_seat("Pass",    0.455, col, root_parent)

    # 4. Потолочная полка кабины, козырьки и салонное зеркало
    make_box("Cab_Overhead_Shelf", size=(1.56, 0.34, 0.045),
             location=(0.0, 1.24, 2.02), bevel=0.010,
             mat_name="cab_headliner", col=col, parent=root_parent)
    for sx, stag in [(-0.38, "L"), (0.38, "R")]:
        make_box(f"Cab_SunVisor_{stag}", size=(0.48, 0.15, 0.018),
                 location=(sx, 1.40, 2.06), rotation=(math.radians(28.0), 0.0, 0.0),
                 bevel=0.006, mat_name="cab_headliner", col=col, parent=root_parent)
        make_box(f"Cab_SunVisorMount_{stag}", size=(0.030, 0.030, 0.155),
                 location=(sx, 1.38, 2.13), mat_name="trim_black_matte", col=col, parent=root_parent)
    make_cylinder("Cab_RearviewMirror_Stem", radius=0.009, depth=0.14, segments=10, axis="Z",
                  location=(0.0, 1.44, 2.08), mat_name="trim_black_matte", col=col, parent=root_parent)
    make_box("Cab_RearviewMirror_Head", size=(0.22, 0.036, 0.068),
             location=(0.0, 1.44, 2.00), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=root_parent)

    return sw_piv
