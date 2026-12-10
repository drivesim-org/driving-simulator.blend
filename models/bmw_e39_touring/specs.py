# -*- coding: utf-8 -*-
"""
Точные заводские геометрические параметры BMW 5 Series E39 Touring (2000 Facelift) · 530d,
продольный рядный 6-цилиндровый турбодизель Common Rail M57D30 (193 л.с., 410 Н·м),
5-МКПП ZF S5D-390Z, классический задний привод (RWD) с карданом и задним редуктором,
колёса BMW Style 33 16" (225/55 R16, 5x120), цвет Alpinweiß III (300) + брендинг DriveSim.org.

Система координат (Blender, метры):
  +Y = вперёд (к переднему бамперу и ноздрям BMW)
  -Y = назад (к 5-й двери багажника Touring)
  +X = правый борт (пассажир LHD, выпускной коллектор и турбина Garrett GT2556V)
  -X = левый борт (водитель LHD, впускной коллектор и рампа Common Rail)
  +Z = вверх от плоскости дороги (Z = 0.0)
"""

import os

# --- Пути проекта ---
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR     = os.path.join(PROJECT_DIR, "textures")
RENDER_DIR  = os.path.join(PROJECT_DIR, "renders")
AUDIT_DIR   = os.path.join(PROJECT_DIR, "audit_renders")
EXPORT_DIR  = os.path.join(PROJECT_DIR, "export")
WEB_ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/assets/bmw_e39_touring"
BLEND_PATH  = os.path.join(PROJECT_DIR, "BMW_E39_Touring_2000_530d.blend")

# --- Точные заводские габариты BMW 5 Series E39 Touring (09/2000 Facelift) ---
LENGTH         = 4.805
WIDTH          = 1.800
HALF_W         = WIDTH * 0.5        # 0.900
HEIGHT_ROOF    = 1.445              # по центру крыши без рейлингов
WHEELBASE      = 2.830
FRONT_OVERHANG = 0.855
REAR_OVERHANG  = 1.120              # 0.855 + 2.830 + 1.120 = 4.805 м

TRACK_FRONT    = 1.512
TRACK_REAR     = 1.526
HALF_TRACK_F   = TRACK_FRONT * 0.5  # 0.756
HALF_TRACK_R   = TRACK_REAR * 0.5   # 0.763

# Продольные координаты ключевых осей (+Y вперёд, центр машины в Y=0)
Y_FRONT_BUMPER =  LENGTH * 0.5                      # +2.4025
Y_REAR_BUMPER  = -LENGTH * 0.5                      # -2.4025
Y_FRONT_AXLE   =  Y_FRONT_BUMPER - FRONT_OVERHANG   # +1.5475
Y_REAR_AXLE    =  Y_FRONT_AXLE - WHEELBASE          # -1.2825

# Продольные границы кузовных панелей BMW E39 Touring
Y_GRILLE_TOP   =  2.338    # передняя кромка длинного капота над ноздрями и фарами
Y_COWL         =  0.960    # основание лобового стекла / жабо
Y_DOOR_F_FRONT =  0.940    # передний шов передней двери
Y_B_PILLAR     = -0.080    # центр средней стойки B (передняя дверь 1.02 м!)
Y_DOOR_R_REAR  = -1.030    # верхний задний шов задней двери (длина 0.95 м)
Y_C_PILLAR_TOP = -0.920    # верх C-стойки на крыше
Y_D_PILLAR_TOP = -2.035    # верх наклонной D-стойки Touring у спойлера 5-й двери
Y_TAILGATE_TOP = -2.045    # верхняя петля 5-й двери багажника Touring

# Высотные отметки (Z, метры)
Z_SILL_BOT     = 0.155
Z_FLOOR_BOT    = 0.195
Z_RUB_STRIP    = 0.445     # тонкий чёрный боковой молдинг E39
Z_BELT_FRONT   = 0.892     # поясная линия у основания стойки A
Z_BELT_REAR    = 0.935     # поясная линия у D-стойки Touring
Z_ROOF_PEAK    = HEIGHT_ROOF

# Колёса и шины (BMW Style 33 16" — 225/55 R16, разболтовка 5x120)
TIRE_WIDTH     = 0.225
TIRE_DIAMETER  = 0.654
TIRE_RADIUS    = TIRE_DIAMETER * 0.5   # 0.327
RIM_DIAMETER   = 0.4064                # 16"
RIM_RADIUS     = RIM_DIAMETER * 0.5    # 0.2032
ARCH_RADIUS_F  = 0.368
ARCH_RADIUS_R  = 0.368

# Технологические зазоры кузова BMW E39
PANEL_GAP      = 0.0035

# Точные пивоты всех 6 открываемых элементов (4 двери, длинный капот, верхнепетлевая 5-я дверь Touring!)
PIVOT_DOOR_FL  = (-0.822, Y_DOOR_F_FRONT - 0.014, 0.565)
PIVOT_DOOR_FR  = ( 0.822, Y_DOOR_F_FRONT - 0.014, 0.565)
PIVOT_DOOR_RL  = (-0.822, Y_B_PILLAR - 0.014,     0.565)
PIVOT_DOOR_RR  = ( 0.822, Y_B_PILLAR - 0.014,     0.565)
PIVOT_HOOD     = ( 0.000, Y_COWL + 0.045,         0.895)
PIVOT_TRUNK    = ( 0.000, Y_TAILGATE_TOP + 0.012, 1.402)  # 5-я дверь Touring поднимается вверх!

# --- Продольный 6-цилиндровый рядный турбодизель BMW M57D30 (2926 см³, 193 л.с., Common Rail) ---
# Блок вдоль оси Y (ось коленвала параллельна Y!), развесовка 50:50 на передней оси Y=+1.5475!
Z_CRANK          = 0.340     # высота оси коленвала и первичного/выходного вала 5-МКПП
ENG_BORE         = 0.0840    # диаметр цилиндра 84.0 мм
ENG_STROKE       = 0.0880    # ход поршня 88.0 мм
ENG_CRANK_R      = ENG_STROKE * 0.5  # 44.0 мм
ENG_ROD_LEN      = 0.1380    # длина шатуна M57
ENG_CYL_PITCH    = 0.0910    # заводской шаг цилиндров BMW R6 (91.0 мм)
ENG_BLOCK_HEIGHT = 0.218     # высота блока от оси КВ до плоскости ГБЦ (Z_DECK = 0.558 м)

# 6 цилиндров вдоль Y от переднего (#1) к заднему (#6):
Y_CYLS           = [1.750, 1.659, 1.568, 1.477, 1.386, 1.295]
Y_BLOCK_FRONT    = 1.815     # передний торец чугунного блока M57
Y_BLOCK_REAR     = 1.230     # задний торец блока (стык с колоколом 5-МКПП ZF S5D-390Z)
Y_FLYWHEEL_FACE  = Y_BLOCK_REAR
Y_RADIATOR       = 2.135     # основной радиатор охлаждения ОЖ
Y_INTERCOOLER    = 2.205     # передний интеркулер FMIC внизу бампера!

# --- Продольная 5-МКПП ZF S5D-390Z -> карданный вал -> задний редуктор BMW 188K/210K (RWD!) ---
Y_GBX_REAR       = 0.615     # задний фланец 5-МКПП ZF (к эластичной муфте Guibo)
Y_GUIBO          = 0.585     # резино-металлическая эластичная муфта
Y_CSB            = -0.220    # подвесной подшипник карданного вала в центральном тоннеле
Y_REAR_DIFF      = Y_REAR_AXLE  # -1.2825 м — ось заднего редуктора и полуосей со ШРУСами!
Z_REAR_DIFF      = 0.318     # высота оси выходных фланцев заднего редуктора
