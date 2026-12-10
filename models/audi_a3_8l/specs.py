# -*- coding: utf-8 -*-
"""
Точные заводские геометрические параметры Audi A3 (8L, 1999) — 5-дверный хэтчбек,
платформа VW/Audi PQ34 (A4), поперечный ДВС 1.9 TDI (AHF 110 л.с., ТНВД VP37) + 5-МКПП 02J,
колёса Audi A3 8L 16" 5-спицевые (205/55 R16, 5x100), Candy White (LB9A) + брендинг DriveSim.org.

Система координат (Blender, метры):
  +Y = вперёд (к переднему бамперу)
  -Y = назад (к 5-й двери хэтчбека)
  +X = правый борт (пассажир LHD, сторона ремня ГРМ и лючка бензобака!)
  -X = левый борт (водитель LHD, сторона 5-МКПП 02J!)
  +Z = вверх от плоскости дороги (Z = 0.0)
"""

import os

# --- Пути проекта ---
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR     = os.path.join(PROJECT_DIR, "textures")
RENDER_DIR  = os.path.join(PROJECT_DIR, "renders")
AUDIT_DIR   = os.path.join(PROJECT_DIR, "audit_renders")
EXPORT_DIR  = os.path.join(PROJECT_DIR, "export")
BLEND_PATH  = os.path.join(PROJECT_DIR, "Audi_A3_8L_1999_19TDI.blend")

# --- Основные заводские габариты Audi A3 (8L, 1999, 5-дв. хэтчбек) ---
LENGTH         = 4.152
WIDTH          = 1.735
HALF_W         = WIDTH * 0.5        # 0.8675
HEIGHT_ROOF    = 1.427              # обтекаемая крыша хэтчбека A3 8L (без рейлингов!)
WHEELBASE      = 2.513
FRONT_OVERHANG = 0.858
REAR_OVERHANG  = LENGTH - WHEELBASE - FRONT_OVERHANG  # 0.781 (компактный свес хэтчбека!)

TRACK_FRONT    = 1.513
TRACK_REAR     = 1.494
HALF_TRACK_F   = TRACK_FRONT * 0.5  # 0.7565
HALF_TRACK_R   = TRACK_REAR * 0.5   # 0.7470

# Продольные координаты ключевых сечений (+Y вперёд, центр машины в Y = 0)
Y_FRONT_BUMPER =  LENGTH * 0.5                      # +2.0760
Y_REAR_BUMPER  = -LENGTH * 0.5                      # -2.0760
Y_FRONT_AXLE   =  Y_FRONT_BUMPER - FRONT_OVERHANG   # +1.2180
Y_REAR_AXLE    =  Y_FRONT_AXLE - WHEELBASE          # -1.2950

# Продольные границы кузовных панелей 5-дверного хэтчбека Audi A3 (8L)
Y_GRILLE_TOP     =  2.018    # гладкая изогнутая передняя кромка капота Audi (без выреза VW!)
Y_COWL           =  0.782    # основание лобового стекла / жабо
Y_DOOR_F_FRONT   =  0.762    # передний шов передней двери
Y_B_PILLAR       = -0.158    # центр средней стойки B (передняя дверь 0.920 м)
Y_DOOR_R_REAR    = -1.038    # верхний задний шов задней двери (задняя дверь 0.880 м)
Y_QWIN_FRONT     = -1.092    # передняя кромка 3-го малого окна за задней дверью (визитная карточка A3 8L 5-дв.!)
Y_QWIN_REAR_BELT = -1.365    # задняя нижняя кромка 3-го окна у C-стойки
Y_QWIN_REAR_TOP  = -1.270    # задняя верхняя кромка 3-го окна у крыши
Y_TAILGATE_TOP   = -1.645    # задняя кромка крыши / верхние петли 5-й двери хэтчбека
Y_ROOF_REAR      =  Y_TAILGATE_TOP
Y_SPARE_WELL     = -1.565    # центр ниши запаски (65 мм запаса до заднего бампера и 90 мм до балки!)

# Высотные отметки (Z, метры)
Z_SILL_BOT     = 0.162
Z_FLOOR_BOT    = 0.192
Z_RUB_STRIP    = 0.435      # окрашенный в цвет кузова боковой молдинг дверей Audi A3 8L
Z_BELT_FRONT   = 0.870      # поясная линия у основания стойки A
Z_BELT_REAR    = 0.916      # слегка восходящая поясная линия к C-стойке и фонарям
Z_ROOF_PEAK    = HEIGHT_ROOF

# Колёса и шины (Audi A3 8L OEM 16" 5-spoke alloys — 205/55 R16, разболтовка 5x100)
TIRE_WIDTH     = 0.205
TIRE_DIAMETER  = 0.632
TIRE_RADIUS    = TIRE_DIAMETER * 0.5   # 0.316
RIM_DIAMETER   = 0.4064                # 16"
RIM_RADIUS     = RIM_DIAMETER * 0.5    # 0.2032
ARCH_RADIUS_F  = 0.356
ARCH_RADIUS_R  = 0.356

# Реальные технологические зазоры кузова Audi PQ34
PANEL_GAP      = 0.0035

# Точные пивоты всех 6 открываемых элементов (4 двери, капот, верхнепетлевая 5-я дверь хэтчбека!)
PIVOT_DOOR_FL  = (-0.790, Y_DOOR_F_FRONT - 0.014, 0.555)
PIVOT_DOOR_FR  = ( 0.790, Y_DOOR_F_FRONT - 0.014, 0.555)
PIVOT_DOOR_RL  = (-0.790, Y_B_PILLAR - 0.014,     0.555)
PIVOT_DOOR_RR  = ( 0.790, Y_B_PILLAR - 0.014,     0.555)
PIVOT_HOOD     = ( 0.000, Y_COWL + 0.044,         0.880)
PIVOT_TAILGATE = ( 0.000, Y_TAILGATE_TOP + 0.010, 1.376)

# Координаты поперечного ДВС 1.9 TDI (AHF, 110 л.с.) и 5-МКПП 02J (платформа PQ34!)
# Ось коленвала параллельна оси X! Блок смещён вправо (+X), КПП 02J — влево (-X)!
Y_ENG_CENTER   = 1.322     # ось коленвала по продольной координате Y (на +0.104 м впереди передней оси!)
Z_CRANK_AXIS   = 0.335     # высота оси коленвала
X_ENG_CENTER   = 0.130     # центр 4-цилиндрового блока (цилиндры 1..4 от +0.262 до -0.002!)
CYL_PITCH      = 0.088     # фирменный межцилиндровый шаг VAG EA113 (88 мм)
CYL_BORE       = 0.0795    # диаметр цилиндра 1.9 TDI (79.5 мм)
CYL_STROKE     = 0.0955    # ход поршня 1.9 TDI (95.5 мм)
X_FLYWHEEL     = -0.085    # плоскость двухмассового маховика DMF (левый торец блока!)
X_GEARBOX_END  = -0.445    # левая крышка 5-й передачи КПП 02J
Y_GBX_OUT_AXLE = Y_FRONT_AXLE  # ось дифференциала совпадает с передней осью (+1.218)!
Z_GBX_DIFF     = 0.318     # высота оси выходных фланцев ШРУС
