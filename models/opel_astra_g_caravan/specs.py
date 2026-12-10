# -*- coding: utf-8 -*-
"""
Точные заводские геометрические параметры Opel Astra G Caravan (1998 original shape) ·
2.0 DI / DTI 16V (X20DTL, 100 л.с., FWD), платформа GM T-Platform (T98),
поперечный турбодизель 2.0 DTI 16V + ТНВД Bosch VP44 + 5-МКПП Opel F23,
15" 5-лучевые литые диски Opel (195/60 R15, 5x110), цвет Casablancaweiß (474) + DriveSim.org.

Система координат (Blender, метры):
  +Y = вперёд (к переднему бамперу)
  -Y = назад (к 5-й двери багажника универсала Caravan)
  +X = правый борт (пассажир LHD, сторона цепи ГРМ)
  -X = левый борт (водитель LHD, сторона 5-МКПП Opel F23)
  +Z = вверх от плоскости дороги (Z = 0.0)
"""

import os

# --- Пути проекта ---
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR     = os.path.join(PROJECT_DIR, "textures")
RENDER_DIR  = os.path.join(PROJECT_DIR, "renders")
AUDIT_DIR   = os.path.join(PROJECT_DIR, "audit_renders")
EXPORT_DIR  = os.path.join(PROJECT_DIR, "export")
BLEND_PATH  = os.path.join(PROJECT_DIR, "Opel_Astra_G_Caravan_1998_20DTI.blend")

# --- Основные заводские габариты Opel Astra G Caravan (1998) ---
LENGTH         = 4.288
WIDTH          = 1.709
HALF_W         = WIDTH * 0.5        # 0.8545
HEIGHT_TOTAL   = 1.510              # полная высота с продольными рейлингами крыши
HEIGHT_ROOF    = 1.462              # высота купола крыши по центру без рейлингов
WHEELBASE      = 2.611
FRONT_OVERHANG = 0.817
REAR_OVERHANG  = 0.860              # проверка: 0.817 + 2.611 + 0.860 = 4.288 м!

TRACK_FRONT    = 1.484
TRACK_REAR     = 1.472
HALF_TRACK_F   = TRACK_FRONT * 0.5  # 0.7420
HALF_TRACK_R   = TRACK_REAR * 0.5   # 0.7360

# Продольные координаты ключевых сечений (+Y вперёд, центр габарита в Y=0)
Y_FRONT_BUMPER =  LENGTH * 0.5                      # +2.144
Y_REAR_BUMPER  = -LENGTH * 0.5                      # -2.144
Y_FRONT_AXLE   =  Y_FRONT_BUMPER - FRONT_OVERHANG   # +1.327
Y_REAR_AXLE    =  Y_FRONT_AXLE - WHEELBASE          # -1.284 (проверка: -1.284 - 0.860 = -2.144!)

# Продольные границы кузовных панелей Opel Astra G Caravan (T98, 1998)
Y_GRILLE_TOP   =  2.078    # передняя кромка капота над трапециевидной решёткой Opel
Y_COWL         =  0.905    # основание лобового стекла / жабо
Y_DOOR_F_FRONT =  0.885    # передний шов передней двери (передняя арка кончается на +0.975)
Y_B_PILLAR     = -0.075    # центр средней стойки B (передняя дверь 0.960 м)
Y_DOOR_R_REAR  = -0.965    # верхний задний шов задней двери (задняя дверь 0.890 м)
Y_C_PILLAR_TOP = -1.035    # центр C-стойки на крыше
Y_D_PILLAR_TOP = -1.915    # верх D-стойки у 5-й двери универсала Caravan
Y_TAILGATE_TOP = -1.945    # верхняя петля 5-й двери багажника универсала Caravan

# Высотные отметки (Z, метры)
Z_SILL_BOT     = 0.162
Z_FLOOR_BOT    = 0.192
Z_RUB_STRIP    = 0.430     # чёрный боковой защитный молдинг Astra G (как на фото 01 и 03!)
Z_BELT_FRONT   = 0.880     # поясная линия у основания стойки A
Z_BELT_REAR    = 0.942     # поясная линия у D-стойки универсала Caravan
Z_ROOF_PEAK    = HEIGHT_ROOF

# Колёса и шины (Opel 15" 5-лучевые литые диски 5x110 — 195/60 R15, фото 01!)
TIRE_WIDTH     = 0.195
RIM_DIAMETER   = 0.3810               # 15"
RIM_RADIUS     = RIM_DIAMETER * 0.5   # 0.1905
TIRE_DIAMETER  = 0.6150               # 195/60 R15 = 381 + 2*117 = 615 мм
TIRE_RADIUS    = TIRE_DIAMETER * 0.5  # 0.3075
ARCH_RADIUS_F  = 0.352
ARCH_RADIUS_R  = 0.352

# Реальные технологические зазоры кузова Opel GM T-Platform
PANEL_GAP      = 0.0035

# Точные пивоты всех 6 открываемых элементов (4 двери, капот, 5-я дверь Caravan!)
PIVOT_DOOR_FL  = (-0.778, Y_DOOR_F_FRONT - 0.014, 0.555)
PIVOT_DOOR_FR  = ( 0.778, Y_DOOR_F_FRONT - 0.014, 0.555)
PIVOT_DOOR_RL  = (-0.778, Y_B_PILLAR - 0.014,     0.555)
PIVOT_DOOR_RR  = ( 0.778, Y_B_PILLAR - 0.014,     0.555)
PIVOT_HOOD     = ( 0.000, Y_COWL + 0.045,         0.892)
PIVOT_TRUNK    = ( 0.000, Y_TAILGATE_TOP + 0.012, 1.425)  # 5-я дверь Caravan открывается ВВЕРХ!

# Координаты поперечного ДВС Opel ECOTEC 2.0 DTI 16V (X20DTL, 100 л.с.) и 5-МКПП Opel F23
# Ось коленвала параллельна оси X! Блок смещён вправо (+X), КПП F23 — влево (-X)!
Y_ENG_CENTER   = 1.430     # ось коленвала по продольной координате Y (впереди оси +1.327!)
Z_CRANK_AXIS   = 0.332     # высота оси коленвала
X_ENG_CENTER   = 0.125     # центр 4-цилиндрового блока R4 (цилиндры 1..4 от +0.264 до -0.014)
CYL_PITCH      = 0.093     # межцилиндровый шаг Opel X20DTL (93 мм)
CYL_BORE       = 0.0840    # диаметр цилиндра 2.0 DTI 16V (84.0 мм)
CYL_STROKE     = 0.0900    # ход поршня 2.0 DTI 16V (90.0 мм, 1995 см³)
X_FLYWHEEL     = -0.095    # плоскость маховика (левый торец блока!)
X_GEARBOX_END  = -0.455    # левая крышка 5-МКПП Opel F23
Y_GBX_OUT_AXLE = Y_FRONT_AXLE  # ось дифференциала совпадает с передней осью (+1.327)
Z_GBX_DIFF     = 0.312     # высота оси выходных фланцев ШРУС

# Ниша запасного колеса 15" в полу багажника (строго внутри контура заднего бампера -2.144!)
Y_SPARE_WELL   = -1.620    # центр ниши (-1.620 - 0.325 = -1.945 >> -2.144 -> 0 клиппинга!)
R_SPARE_WELL   = 0.325
