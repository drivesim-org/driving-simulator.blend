# -*- coding: utf-8 -*-
"""
Геометрические и компоновочные параметры немецкого модульного автомобиля скорой помощи
Koffer-RTW («RETTUNGSDIENST 112», эпоха до 2001 г., база Sprinter W903 / LT2 312D-класса,
модульный изотермический кузов Kofferaufbau типа Strobel/WAS).

Система координат (Blender, метры):
  +Y = вперёд (к переднему бамперу и решётке радиатора)
  -Y = назад (к распашным задним дверям и откидной алюминиевой ступени)
  -X = левый борт (водитель LHD, медицинская шкафная стенка с ЭКГ и кислородом)
  +X = правый борт (пассажир LHD, боковая дверь медперсонала, кресло сопровождающего)
  +Z = вверх от плоскости земли (Z = 0.0)
"""

import os

# --- Пути проекта ---
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR     = os.path.join(PROJECT_DIR, "textures")
RENDER_DIR  = os.path.join(PROJECT_DIR, "renders")
EXPORT_DIR  = os.path.join(PROJECT_DIR, "export")
BLEND_PATH  = os.path.join(PROJECT_DIR, "EM_Ambulance_RTW.blend")
GLB_PATH    = os.path.join(EXPORT_DIR,  "em_ambulance_rtw.glb")

# --- Основные габариты Koffer-RTW (~5.85 м x 2.15 м x 2.75 м) ---
LENGTH         = 5.850
WIDTH_BOX      = 2.150
HALF_W_BOX     = WIDTH_BOX * 0.5          # 1.075
WIDTH_CAB      = 1.920
HALF_W_CAB     = WIDTH_CAB * 0.5          # 0.960
HEIGHT_TOTAL   = 2.750                    # верх интегрированного алькова и синих маяков
WHEELBASE      = 3.550                    # стандартная база RTW (3550 мм)
FRONT_OVERHANG = 0.975
REAR_OVERHANG  = LENGTH - WHEELBASE - FRONT_OVERHANG  # 1.325

# Продольные координаты осей (центр в Y = 0)
Y_FRONT_BUMPER =  LENGTH * 0.5            # +2.925
Y_REAR_END     = -LENGTH * 0.5            # -2.925 (задний край откидной ступени)
Y_FRONT_AXLE   =  Y_FRONT_BUMPER - FRONT_OVERHANG     # +1.950
Y_REAR_AXLE    =  Y_FRONT_AXLE - WHEELBASE            # -1.600

# --- Колёса и шины (коммерческие 225/70 R15C) ---
TIRE_WIDTH     = 0.225
TIRE_DIAMETER  = 0.716
TIRE_RADIUS    = TIRE_DIAMETER * 0.5      # 0.358
RIM_DIAMETER   = 0.3810                   # 15"
RIM_RADIUS     = RIM_DIAMETER * 0.5       # 0.1905
ARCH_RADIUS_F  = 0.425
ARCH_RADIUS_R  = 0.430

HALF_TRACK_F   = 0.835                    # внешняя боковина 0.9475 (< 0.960 кабины)
HALF_TRACK_R   = 0.900                    # внешняя боковина 1.0125 (< 1.075 фургона)

# --- Лонжеронная рама шасси ---
FRAME_HALF_X   = 0.410                    # центр левого/правого лонжерона
FRAME_W        = 0.082
Z_FRAME_BOT    = 0.365
Z_FRAME_TOP    = 0.505
Y_FRAME_FRONT  = 2.830
Y_FRAME_REAR   = -2.835

# --- Кабина (передняя часть фургона/шасси) ---
Y_GRILLE_FACE  = 2.835
Y_HOOD_FRONT   = 2.815
Y_COWL         = 2.095                    # основание лобового стекла / задний край капота
Y_A_PILLAR_BOT = 2.055
Y_A_PILLAR_TOP = 1.445
Y_DOOR_FRONT   = 1.495                    # передний шов дверей кабины (позади передней арки!)
Y_CAB_REAR     = 0.520                    # задняя стенка кабины (длина двери 0.975 м)

Z_CAB_SILL     = 0.340
Z_CAB_FLOOR    = 0.560
Z_BUMPER_BOT   = 0.320
Z_BUMPER_TOP   = 0.665
Z_HOOD_FRONT   = 1.065
Z_COWL_TOP     = 1.325
Z_CAB_BELT     = 1.240
Z_CAB_ROOF_EDG = 2.155
Z_CAB_ROOF_TOP = 2.220

# --- Модульный кузов Kofferaufbau ---
Y_BOX_FRONT    = 0.470                    # передняя стенка модуля (между 0.520 и 0.470 — гофра)
Y_BOX_REAR     = -2.840                   # задняя плоскость модуля (длина модуля 3.310 м)
BOX_WALL_T     = 0.065                    # толщина изотермической сэндвич-панели

X_INT_HALF     = HALF_W_BOX - BOX_WALL_T  # 1.010 (чистая ширина салона 2.020 м)
Y_INT_FRONT    = Y_BOX_FRONT - BOX_WALL_T # +0.405
Y_INT_REAR     = Y_BOX_REAR + BOX_WALL_T  # -2.775

Z_BOX_SKIRT    = 0.340                    # нижняя кромка боковых юбок/рундуков
Z_BOX_FLOOR_B  = 0.560                    # нижняя плоскость пола модуля
Z_BOX_FLOOR_T  = 0.640                    # уровень антискользящего медицинского пола
Z_BOX_CEIL     = 2.550                    # внутренний потолок (высота стояния 1.91 м)
Z_BOX_ROOF_EDG = 2.615                    # боковой верхний край крыши модуля
Z_BOX_ROOF_TOP = 2.650                    # центр слегка выпуклой крыши модуля

# --- Проёмы дверей модуля ---
REAR_PORTAL_HW = 0.785                    # ширина проёма задних дверей 1.570 м (-0.785..+0.785)
Z_REAR_PORTAL_B = Z_BOX_FLOOR_T           # 0.640
Z_REAR_PORTAL_T = 2.430                   # высота проёма 1.790 м

SIDE_DOOR_Y_F  =  0.260                   # передний край правой боковой двери пациента
SIDE_DOOR_Y_R  = -0.620                   # задний край (ширина 0.880 м)
Z_SIDE_DOOR_B  =  0.420                   # нижняя ступенька входа
Z_SIDE_DOOR_T  =  2.400

# --- Интегрированный аэродинамический альков и люстра Lightbar ---
Y_ALCOVE_FRONT = 1.380                    # передний козырёк алькова над лобовым стеклом
Z_ALCOVE_TOP   = 2.750                    # габаритная высота 2.750 м!

# --- Точные мировые координаты пивотов подвижных элементов ---
PIVOT_DOOR_FL     = (-0.935, Y_DOOR_FRONT - 0.010, 0.820)
PIVOT_DOOR_FR     = ( 0.935, Y_DOOR_FRONT - 0.010, 0.820)
PIVOT_HOOD        = ( 0.000, Y_COWL + 0.025,       Z_COWL_TOP - 0.010)
PIVOT_REAR_DOOR_L = (-REAR_PORTAL_HW - 0.005, Y_BOX_REAR - 0.006, 1.535)
PIVOT_REAR_DOOR_R = ( REAR_PORTAL_HW + 0.005, Y_BOX_REAR - 0.006, 1.535)
PIVOT_SIDE_DOOR_R = ( HALF_W_BOX + 0.004, SIDE_DOOR_Y_F + 0.004, 1.410)
PIVOT_LIGHTBAR    = ( 0.000, 1.240, 2.520)
PIVOT_STEER_WHEEL = (-0.435, 1.495, 1.225)

# --- Продольный 5-цилиндровый турбодизель 2.9 TD (OM602-класса) ---
Y_ENG_FRONT       = 2.520
Y_ENG_REAR        = 1.840
Z_CRANK_AXIS      = 0.555
Y_GBX_REAR        = 1.180

PANEL_GAP         = 0.0035
