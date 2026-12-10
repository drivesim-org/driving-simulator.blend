# -*- coding: utf-8 -*-
"""
Точные заводские геометрические параметры Opel Vectra B (J96, 1999 Facelift) Caravan · 2.0 DTI 16V
(X20DTH, 100 л.с., FWD, платформа GM2900 с независимой многорычажной задней подвеской),
поперечный 16V турбодизель с ТНВД Bosch VP44 и интеркулером + 5-МКПП Opel F23,
15" 5-лучевые («лепестковые») литые диски Opel (195/65 R15, 5x110),
белый цвет Casablancaweiß (474) + брендинг DriveSim.org / Driving School.

Система координат (Blender, метры):
  +Y = вперёд (к переднему бамперу)
  -Y = назад (к 5-й двери багажника Caravan)
  +X = правый борт (пассажир LHD, сторона цепного привода ГРМ X20DTH!)
  -X = левый борт (водитель LHD, сторона поперечной 5-МКПП Opel F23!)
  +Z = вверх от плоскости дороги (Z = 0.0)
"""

import os

# --- Пути проекта ---
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR     = os.path.join(PROJECT_DIR, "textures")
RENDER_DIR  = os.path.join(PROJECT_DIR, "renders")
AUDIT_DIR   = os.path.join(PROJECT_DIR, "audit_renders")
EXPORT_DIR  = os.path.join(PROJECT_DIR, "export")
BLEND_PATH  = os.path.join(PROJECT_DIR, "Opel_Vectra_B_1999_20DTI.blend")

# --- Точные заводские габариты Opel Vectra B (J96, 1999 Facelift) Caravan ---
LENGTH         = 4.490
WIDTH          = 1.707
HALF_W         = WIDTH * 0.5        # 0.8535
HEIGHT_TOTAL   = 1.490              # полная высота с чёрными продольными рейлингами Caravan!
HEIGHT_ROOF    = 1.442              # высота крыши по центру без рейлингов (+48 мм рейлинги = 1.490 м)
WHEELBASE      = 2.637
FRONT_OVERHANG = 0.903
REAR_OVERHANG  = LENGTH - WHEELBASE - FRONT_OVERHANG  # 0.950 (ровно 0.903 + 2.637 + 0.950 = 4.490!)

TRACK_FRONT    = 1.484
TRACK_REAR     = 1.470
HALF_TRACK_F   = TRACK_FRONT * 0.5  # 0.7420
HALF_TRACK_R   = TRACK_REAR * 0.5   # 0.7350

# Продольные координаты ключевых сечений (+Y вперёд, геометрический центр машины в Y = 0)
Y_FRONT_BUMPER =  LENGTH * 0.5                      # +2.2450
Y_REAR_BUMPER  = -LENGTH * 0.5                      # -2.2450
Y_FRONT_AXLE   =  Y_FRONT_BUMPER - FRONT_OVERHANG   # +1.3420
Y_REAR_AXLE    =  Y_FRONT_AXLE - WHEELBASE          # -1.2950

# Продольные границы кузовных панелей Opel Vectra B Caravan (1999 Facelift)
Y_GRILLE_TOP   =  2.182    # передняя кромка капота над хромированной трапециевидной решёткой Facelift 1999
Y_COWL         =  0.915    # основание лобового проёма / жабо (длинный обтекаемый капот D-класса!)
Y_DOOR_F_FRONT =  0.895    # передний шов передней двери (зона перехода выштамповки капота в зеркало!)
Y_B_PILLAR     = -0.075    # центр средней стойки B (передняя дверь 0.970 м)
Y_DOOR_R_REAR  = -0.985    # задний шов задней двери (задняя дверь 0.910 м)
Y_C_PILLAR_TOP = -0.870    # верх C-стойки на крыше
Y_D_PILLAR_TOP = -1.965    # верх D-стойки у 5-й двери универсала (динамичный наклон Caravan!)
Y_TRUNK_TOP    = -2.015    # верхняя петля 5-й двери багажника (Trunk_Pivot)

# Высотные отметки (Z, метры)
Z_SILL_BOT     = 0.160     # нижняя кромка окрашенного порога Facelift 1999
Z_FLOOR_BOT    = 0.192     # уровень пола днища GM2900
Z_RUB_STRIP    = 0.445     # окрашенный в цвет кузова боковой молдинг Facelift 1999 (фото 02, 04!)
Z_BELT_FRONT   = 0.865     # поясная линия у основания A-стойки и аэродинамического зеркала
Z_BELT_REAR    = 0.928     # поясная линия у D-стойки и верхней кромки задних фонарей Caravan
Z_ROOF_PEAK    = HEIGHT_ROOF

# Колёса и шины (15" 5-лучевые «лепестковые» литые диски Opel Vectra B, 5x110, шины 195/65 R15!)
TIRE_WIDTH     = 0.195
TIRE_DIAMETER  = 0.634     # 195/65 R15 = 381 + 2 * 126.75 = 634.5 мм
TIRE_RADIUS    = TIRE_DIAMETER * 0.5   # 0.3170
RIM_DIAMETER   = 0.3810                # 15"
RIM_RADIUS     = RIM_DIAMETER * 0.5    # 0.1905
ARCH_RADIUS_F  = 0.358
ARCH_RADIUS_R  = 0.358

# Ниша 15" запаски в полу багажника Caravan (строго внутри контура заднего бампера -2.245, 0 клиппинга!)
Y_SPARE_WELL   = -1.730    # задняя кромка ниши -2.058 >> -2.245 (запас 187 мм!), передняя -1.402 за многорычажкой!
R_SPARE_WELL   =  0.328

# Технологические кузовные зазоры
PANEL_GAP      = 0.0035

# Точные пивоты всех 6 открываемых панелей (4 двери, капот, верхнепетлевая 5-я дверь Trunk_Pivot!)
PIVOT_DOOR_FL  = (-0.778, Y_DOOR_F_FRONT - 0.014, 0.555)
PIVOT_DOOR_FR  = ( 0.778, Y_DOOR_F_FRONT - 0.014, 0.555)
PIVOT_DOOR_RL  = (-0.778, Y_B_PILLAR - 0.014,     0.555)
PIVOT_DOOR_RR  = ( 0.778, Y_B_PILLAR - 0.014,     0.555)
PIVOT_HOOD     = ( 0.000, Y_COWL + 0.045,         0.878)
PIVOT_TRUNK    = ( 0.000, Y_TRUNK_TOP + 0.014,    1.408)  # 5-я дверь Caravan (драйвер open_trunk!)

# Координаты поперечного ДВС Opel ECOTEC 2.0 DTI 16V (X20DTH, 100 л.с.) и 5-МКПП Opel F23
# Ось коленвала параллельна оси X! Блок R4 смещён вправо (+X), КПП F23 — влево (-X)!
Y_ENG_CENTER   = 1.448     # ось коленвала по Y (перед передней осью +1.342)
Z_CRANK_AXIS   = 0.338     # высота оси коленвала
X_ENG_CENTER   = 0.128     # центр 4-цилиндрового блока X20DTH
CYL_PITCH      = 0.093     # межцилиндровый шаг Opel Family II / X20DTH (93 мм)
CYL_BORE       = 0.0840    # диаметр цилиндра X20DTH (84.0 мм)
CYL_STROKE     = 0.0900    # ход поршня X20DTH (90.0 мм -> 1995 см³!)
X_FLYWHEEL     = -0.092    # плоскость маховика (левый торец блока)
X_GEARBOX_END  = -0.455    # левая крышка 5-МКПП Opel F23
Y_GBX_OUT_AXLE = Y_FRONT_AXLE  # ось дифференциала совпадает с передней осью (+1.342)
Z_GBX_DIFF     = 0.320     # высота выходных фланцев ШРУС
