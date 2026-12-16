# -*- coding: utf-8 -*-
"""
Модульный процедурный генератор аутентичных заводских рулевых колес,
рулевых колонок, замков зажигания и артикулируемых подрулевых переключателей
для 14 автомобилей (BMW, Mercedes-Benz, Opel, коммерческий транспорт).

Создаёт:
  1. Отдельные готовые сборки `<id>_wheel_assembly.blend` с иерархией:
     - SteeringColumn_Root (кожух колонки, пыльник, замок зажигания)
       ├── SteeringWheel_Pivot (вращаемый руль, подушка Airbag, 3D-эмблема, кнопки MFL/сигнала)
       ├── Stalk_Turn_Pivot (левый рычаг поворотников / Mercedes Kombischalter)
       ├── Stalk_Wiper_Pivot (правый рычаг дворников — BMW и Opel)
       ├── Stalk_Cruise_Pivot (верхний левый рычаг Mercedes Tempomat)
       ├── Stalk_Tilt_Pivot (нижний левый электрорегулятор колонки — E38 / W140)
       └── Stalk_Retarder_Pivot (правый многоступенчатый рычаг ретардера — Actros / Citaro / Setra)
  2. Рендеры ДО (BEFORE) и ПОСЛЕ (AFTER) с идентичной камерой и освещением в EEVEE,
     склеенные в `compare_<id>.png` (1920x540).

НЕ перезаписывает существующие `docs/game_assets/*_lod*.glb` и исходные `.blend`!
"""

import argparse
import json
import math
import os
import subprocess
import sys
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/steering_wheels/bmw_mb_opel"
COMPARE_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/steering_wheels_compare"
RENDER_TMP_DIR = os.path.join(OUT_DIR, "renders_tmp")


# ==============================================================================
# СПЕЦИФИКАЦИИ 14 ЗАВОДСКИХ РУЛЕВЫХ КОЛЕС И ПОДРУЛЕВЫХ ПЕРЕКЛЮЧАТЕЛЕЙ
# ==============================================================================
VEHICLE_SPECS = {
    "e39": {
        "title": "BMW 5er E39 (1999) — 4-Spoke MFL + BMW Stalks",
        "before_title": "BMW 5er E39 (1999) — Original",
        "pivot_name": "SteeringWheel_Pivot",
        "radius": 0.192,
        "rim_rx": 0.0175,
        "rim_ry": 0.0160,
        "rim_style": "leather",
        "thumb_bolsters": 0.0045,
        "dish": 0.032,
        "spokes": [
            {"ang": 182.0, "w_root": 0.036, "w_mid": 0.031, "w_rim": 0.034, "h": 0.020},
            {"ang": -2.0,  "w_root": 0.036, "w_mid": 0.031, "w_rim": 0.034, "h": 0.020},
            {"ang": 236.0, "w_root": 0.028, "w_mid": 0.024, "w_rim": 0.029, "h": 0.018},
            {"ang": 304.0, "w_root": 0.028, "w_mid": 0.024, "w_rim": 0.029, "h": 0.018},
        ],
        "airbag_shape": "bmw_4spoke",
        "emblem": "bmw",
        "emblem_r": 0.0235,
        "mfl_style": "bmw_e39",
        "opel_horn_pads": "none",
        "wood_bridge": False,
        "stalk_config": "bmw",
        "column_style": "car",
        "mount_euler_x_override": None,
        "cam_dist": 0.62,
        "cam_elev_deg": 10.0,
    },
    "e38": {
        "title": "BMW 7er E38 (1999) — 4-Spoke Walnut & Leather MFL + Tilt Stalk",
        "before_title": "BMW 7er E38 (1999) — Original",
        "pivot_name": "SteeringWheel_Pivot",
        "radius": 0.195,
        "rim_rx": 0.0180,
        "rim_ry": 0.0165,
        "rim_style": "wood_walnut",
        "thumb_bolsters": 0.0038,
        "dish": 0.034,
        "spokes": [
            {"ang": 182.0, "w_root": 0.038, "w_mid": 0.033, "w_rim": 0.036, "h": 0.021},
            {"ang": -2.0,  "w_root": 0.038, "w_mid": 0.033, "w_rim": 0.036, "h": 0.021},
            {"ang": 238.0, "w_root": 0.029, "w_mid": 0.025, "w_rim": 0.030, "h": 0.018},
            {"ang": 302.0, "w_root": 0.029, "w_mid": 0.025, "w_rim": 0.030, "h": 0.018},
        ],
        "airbag_shape": "bmw_4spoke",
        "emblem": "bmw",
        "emblem_r": 0.0245,
        "mfl_style": "bmw_e38",
        "opel_horn_pads": "none",
        "wood_bridge": True,
        "stalk_config": "bmw_e38",
        "column_style": "car",
        "mount_euler_x_override": None,
        "cam_dist": 0.63,
        "cam_elev_deg": 10.0,
    },
    "w202": {
        "title": "Mercedes-Benz C-Klasse W202 (1998) — 4-Spoke + Left Kombischalter & Tempomat",
        "before_title": "Mercedes-Benz W202 (1998) — Original",
        "pivot_name": "SteeringWheel_Pivot",
        "radius": 0.192,
        "rim_rx": 0.0178,
        "rim_ry": 0.0165,
        "rim_style": "leather",
        "thumb_bolsters": 0.0032,
        "dish": 0.034,
        "spokes": [
            {"ang": 179.0, "w_root": 0.036, "w_mid": 0.030, "w_rim": 0.034, "h": 0.020},
            {"ang": 1.0,   "w_root": 0.036, "w_mid": 0.030, "w_rim": 0.034, "h": 0.020},
            {"ang": 235.0, "w_root": 0.029, "w_mid": 0.024, "w_rim": 0.029, "h": 0.018},
            {"ang": 305.0, "w_root": 0.029, "w_mid": 0.024, "w_rim": 0.029, "h": 0.018},
        ],
        "airbag_shape": "mb_classic",
        "emblem": "mercedes",
        "emblem_r": 0.0255,
        "mfl_style": "none",
        "opel_horn_pads": "none",
        "wood_bridge": False,
        "stalk_config": "mb_car",
        "column_style": "car_mb",
        "mount_euler_x_override": None,
        "cam_dist": 0.62,
        "cam_elev_deg": 10.0,
    },
    "w210": {
        "title": "Mercedes-Benz E-Klasse W210 Mopf (2000) — Elegance Wood/Leather MFL + Kombischalter",
        "before_title": "Mercedes-Benz W210 (2000) — Original",
        "pivot_name": "Steering_Wheel_Pivot",
        "radius": 0.195,
        "rim_rx": 0.0180,
        "rim_ry": 0.0165,
        "rim_style": "wood_walnut",
        "thumb_bolsters": 0.0040,
        "dish": 0.035,
        "spokes": [
            {"ang": 182.0, "w_root": 0.042, "w_mid": 0.034, "w_rim": 0.036, "h": 0.021},
            {"ang": -2.0,  "w_root": 0.042, "w_mid": 0.034, "w_rim": 0.036, "h": 0.021},
            {"ang": 238.0, "w_root": 0.030, "w_mid": 0.025, "w_rim": 0.030, "h": 0.018},
            {"ang": 302.0, "w_root": 0.030, "w_mid": 0.025, "w_rim": 0.030, "h": 0.018},
        ],
        "airbag_shape": "mb_mopf",
        "emblem": "mercedes",
        "emblem_r": 0.0260,
        "mfl_style": "mb_w210",
        "opel_horn_pads": "none",
        "wood_bridge": False,
        "stalk_config": "mb_car",
        "column_style": "car_mb",
        "mount_euler_x_override": None,
        "cam_dist": 0.63,
        "cam_elev_deg": 10.0,
    },
    "w140": {
        "title": "Mercedes-Benz S-Klasse W140 (1996) — Wurzelholz & Leather + Kombischalter",
        "before_title": "Mercedes-Benz W140 (1996) — Original",
        "pivot_name": "SteeringWheel_Pivot",
        "radius": 0.202,
        "rim_rx": 0.0190,
        "rim_ry": 0.0175,
        "rim_style": "wood_walnut",
        "thumb_bolsters": 0.0030,
        "dish": 0.038,
        "spokes": [
            {"ang": 179.0, "w_root": 0.040, "w_mid": 0.033, "w_rim": 0.037, "h": 0.022},
            {"ang": 1.0,   "w_root": 0.040, "w_mid": 0.033, "w_rim": 0.037, "h": 0.022},
            {"ang": 234.0, "w_root": 0.032, "w_mid": 0.027, "w_rim": 0.032, "h": 0.020},
            {"ang": 306.0, "w_root": 0.032, "w_mid": 0.027, "w_rim": 0.032, "h": 0.020},
        ],
        "airbag_shape": "mb_w140",
        "emblem": "mercedes",
        "emblem_r": 0.0285,
        "mfl_style": "none",
        "opel_horn_pads": "none",
        "wood_bridge": True,
        "stalk_config": "mb_w140",
        "column_style": "car_mb",
        "mount_euler_x_override": None,
        "cam_dist": 0.66,
        "cam_elev_deg": 10.0,
    },
    "astrag": {
        "title": "Opel Astra G (1999) — 3-Spoke Blitz, Dual Horn Pads & Audio + Opel Stalks",
        "before_title": "Opel Astra G (1999) — Original",
        "pivot_name": "SteeringWheel_Pivot",
        "radius": 0.188,
        "rim_rx": 0.0178,
        "rim_ry": 0.0162,
        "rim_style": "leather",
        "thumb_bolsters": 0.0052,
        "dish": 0.032,
        "spokes": [
            {"ang": 182.0, "w_root": 0.040, "w_mid": 0.032, "w_rim": 0.035, "h": 0.020},
            {"ang": -2.0,  "w_root": 0.040, "w_mid": 0.032, "w_rim": 0.035, "h": 0.020},
            {"ang": 270.0, "w_root": 0.046, "w_mid": 0.038, "w_rim": 0.044, "h": 0.020, "y_pocket": True},
        ],
        "airbag_shape": "opel_trapezoid",
        "emblem": "opel",
        "emblem_r": 0.0235,
        "mfl_style": "opel_audio",
        "opel_horn_pads": "wedge",
        "wood_bridge": False,
        "stalk_config": "opel_mfl",
        "column_style": "car",
        "mount_euler_x_override": None,
        "cam_dist": 0.61,
        "cam_elev_deg": 10.0,
    },
    "zafira": {
        "title": "Opel Zafira A (2000) — 4-Spoke MPV Blitz, Dual Horn Pads & Audio + Stalks",
        "before_title": "Opel Zafira A (2000) — Original",
        "pivot_name": "SteeringWheel_Pivot",
        "radius": 0.190,
        "rim_rx": 0.0180,
        "rim_ry": 0.0165,
        "rim_style": "leather",
        "thumb_bolsters": 0.0040,
        "dish": 0.034,
        "spokes": [
            {"ang": 181.0, "w_root": 0.038, "w_mid": 0.031, "w_rim": 0.034, "h": 0.020},
            {"ang": -1.0,  "w_root": 0.038, "w_mid": 0.031, "w_rim": 0.034, "h": 0.020},
            {"ang": 240.0, "w_root": 0.028, "w_mid": 0.024, "w_rim": 0.028, "h": 0.018},
            {"ang": 300.0, "w_root": 0.028, "w_mid": 0.024, "w_rim": 0.028, "h": 0.018},
        ],
        "airbag_shape": "opel_trapezoid",
        "emblem": "opel",
        "emblem_r": 0.0235,
        "mfl_style": "opel_audio",
        "opel_horn_pads": "wedge",
        "wood_bridge": False,
        "stalk_config": "opel_mfl",
        "column_style": "car",
        "mount_euler_x_override": None,
        "cam_dist": 0.62,
        "cam_elev_deg": 10.0,
    },
    "vectrab": {
        "title": "Opel Vectra B Facelift (1999) — 4-Spoke Leather Blitz, Horn Pads & Audio",
        "before_title": "Opel Vectra B (1999) — Original",
        "pivot_name": "SteeringWheel_Pivot",
        "radius": 0.190,
        "rim_rx": 0.0176,
        "rim_ry": 0.0162,
        "rim_style": "leather",
        "thumb_bolsters": 0.0046,
        "dish": 0.033,
        "spokes": [
            {"ang": 182.0, "w_root": 0.039, "w_mid": 0.032, "w_rim": 0.035, "h": 0.020},
            {"ang": -2.0,  "w_root": 0.039, "w_mid": 0.032, "w_rim": 0.035, "h": 0.020},
            {"ang": 238.0, "w_root": 0.027, "w_mid": 0.023, "w_rim": 0.028, "h": 0.018},
            {"ang": 302.0, "w_root": 0.027, "w_mid": 0.023, "w_rim": 0.028, "h": 0.018},
        ],
        "airbag_shape": "opel_trapezoid",
        "emblem": "opel",
        "emblem_r": 0.0235,
        "mfl_style": "opel_audio",
        "opel_horn_pads": "wedge",
        "wood_bridge": False,
        "stalk_config": "opel_mfl",
        "column_style": "car",
        "mount_euler_x_override": None,
        "cam_dist": 0.61,
        "cam_elev_deg": 10.0,
    },
    "corsab": {
        "title": "Opel Corsa B (1998) — Compact 3-Spoke Y-Spoke Blitz & Crescent Horn Pads",
        "before_title": "Opel Corsa B (1998) — Original",
        "pivot_name": "SteeringWheel_Pivot",
        "radius": 0.183,
        "rim_rx": 0.0172,
        "rim_ry": 0.0158,
        "rim_style": "polyurethane",
        "thumb_bolsters": 0.0036,
        "dish": 0.030,
        "spokes": [
            {"ang": 186.0, "w_root": 0.036, "w_mid": 0.028, "w_rim": 0.032, "h": 0.019},
            {"ang": -6.0,  "w_root": 0.036, "w_mid": 0.028, "w_rim": 0.032, "h": 0.019},
            {"ang": 270.0, "w_root": 0.048, "w_mid": 0.040, "w_rim": 0.048, "h": 0.020, "y_pocket": True},
        ],
        "airbag_shape": "opel_corsa_tri",
        "emblem": "opel",
        "emblem_r": 0.0220,
        "mfl_style": "none",
        "opel_horn_pads": "crescent",
        "wood_bridge": False,
        "stalk_config": "opel_basic",
        "column_style": "car",
        "mount_euler_x_override": None,
        "cam_dist": 0.42,
        "cam_lens": 23.5,
        "cam_elev_deg": 8.0,
    },
    "omegab": {
        "title": "Opel Omega B Facelift (2000) — Executive Wood/Leather 4-Spoke Blitz + MFL",
        "before_title": "Opel Omega B (2000) — Original",
        "pivot_name": "SteeringWheel_Pivot",
        "radius": 0.194,
        "rim_rx": 0.0182,
        "rim_ry": 0.0166,
        "rim_style": "wood_mahogany",
        "thumb_bolsters": 0.0042,
        "dish": 0.034,
        "spokes": [
            {"ang": 181.0, "w_root": 0.040, "w_mid": 0.033, "w_rim": 0.036, "h": 0.020},
            {"ang": -1.0,  "w_root": 0.040, "w_mid": 0.033, "w_rim": 0.036, "h": 0.020},
            {"ang": 238.0, "w_root": 0.029, "w_mid": 0.025, "w_rim": 0.030, "h": 0.018},
            {"ang": 302.0, "w_root": 0.029, "w_mid": 0.025, "w_rim": 0.030, "h": 0.018},
        ],
        "airbag_shape": "opel_trapezoid",
        "emblem": "opel",
        "emblem_r": 0.0240,
        "mfl_style": "opel_audio",
        "opel_horn_pads": "wedge",
        "wood_bridge": True,
        "stalk_config": "opel_mfl",
        "column_style": "car",
        "mount_euler_x_override": None,
        "cam_dist": 0.63,
        "cam_elev_deg": 10.0,
    },
    "kastenwagen": {
        "title": "Mercedes-Benz Sprinter W901/W903 CDI (2000) — 4-Spoke + Hazard Switch & Full Cockpit",
        "before_title": "Euro 3.5t Kastenwagen — Original",
        "pivot_name": "SteeringWheel_Pivot",
        "radius": 0.205,
        "rim_rx": 0.0200,
        "rim_ry": 0.0185,
        "rim_style": "polyurethane",
        "thumb_bolsters": 0.0046,
        "finger_ridges": True,
        "dish": 0.042,
        "spokes": [
            {"ang": 185.0, "w_root": 0.045, "w_mid": 0.036, "w_rim": 0.039, "h": 0.023},
            {"ang": -5.0,  "w_root": 0.045, "w_mid": 0.036, "w_rim": 0.039, "h": 0.023},
            {"ang": 238.0, "w_root": 0.036, "w_mid": 0.030, "w_rim": 0.034, "h": 0.021},
            {"ang": 302.0, "w_root": 0.036, "w_mid": 0.030, "w_rim": 0.034, "h": 0.021},
        ],
        "airbag_shape": "commercial_van",
        "emblem": "mercedes",
        "emblem_r": 0.0295,
        "mfl_style": "none",
        "opel_horn_pads": "comm_horn",
        "wood_bridge": False,
        "stalk_config": "sprinter_w901",
        "column_style": "sprinter_w901",
        "mount_euler_x_override": -25.0,
        "cam_dist": 0.72,
        "cam_lens": 25.5,
        "cam_elev_deg": 10.0,
        "cam_shift_x": 0.095,
        "target_shift_x": 0.085,
        "target_shift_z": 0.012,
        "cockpit_upgrade": "sprinter",
    },
    "semi_tractor": {
        "title": "Mercedes-Benz Actros MP1 (1996) — 450mm Truck Wheel + Kombischalter & Retarder",
        "before_title": "Mercedes-Benz Actros MP1 — Original",
        "pivot_name": "SteeringWheel_Pivot",
        "radius": 0.225,
        "rim_rx": 0.0215,
        "rim_ry": 0.0200,
        "rim_style": "polyurethane",
        "thumb_bolsters": 0.0025,
        "dish": 0.046,
        "spokes": [
            {"ang": 188.0, "w_root": 0.048, "w_mid": 0.039, "w_rim": 0.042, "h": 0.024},
            {"ang": -8.0,  "w_root": 0.048, "w_mid": 0.039, "w_rim": 0.042, "h": 0.024},
            {"ang": 238.0, "w_root": 0.040, "w_mid": 0.032, "w_rim": 0.036, "h": 0.022},
            {"ang": 302.0, "w_root": 0.040, "w_mid": 0.032, "w_rim": 0.036, "h": 0.022},
        ],
        "airbag_shape": "commercial_actros",
        "emblem": "mercedes",
        "emblem_r": 0.0355,
        "mfl_style": "none",
        "opel_horn_pads": "none",
        "wood_bridge": False,
        "stalk_config": "mb_commercial_retarder",
        "column_style": "truck",
        "mount_euler_x_override": None,
        "cam_dist": 0.78,
        "cam_elev_deg": 12.0,
    },
    "bus_citaro": {
        "title": "Mercedes-Benz Citaro O530 (1998) — 460mm VDV Wheel, Kombischalter, Retarder & VDV Pod",
        "before_title": "Mercedes-Benz Citaro O530 — Original",
        "pivot_name": "VDV_SteeringWheel_Pivot",
        "radius": 0.224,
        "rim_rx": 0.0215,
        "rim_ry": 0.0195,
        "rim_style": "polyurethane",
        "thumb_bolsters": 0.0040,
        "finger_ridges": True,
        "dish": 0.050,
        "spokes": [
            {"ang": 185.0, "w_root": 0.050, "w_mid": 0.040, "w_rim": 0.043, "h": 0.025},
            {"ang": -5.0,  "w_root": 0.050, "w_mid": 0.040, "w_rim": 0.043, "h": 0.025},
            {"ang": 240.0, "w_root": 0.040, "w_mid": 0.032, "w_rim": 0.036, "h": 0.023},
            {"ang": 300.0, "w_root": 0.040, "w_mid": 0.032, "w_rim": 0.036, "h": 0.023},
        ],
        "airbag_shape": "commercial_citaro",
        "emblem": "mercedes",
        "emblem_r": 0.0360,
        "mfl_style": "none",
        "opel_horn_pads": "comm_horn_bus",
        "wood_bridge": False,
        "stalk_config": "mb_commercial_retarder",
        "column_style": "bus",
        "mount_euler_x_override": -56.0,
        "cam_dist": 0.76,
        "cam_lens": 22.0,
        "cam_elev_deg": 10.0,
        "cam_shift_x": 0.045,
        "target_shift_x": 0.040,
        "target_world_dz": 0.125,
        "retarder_elev": 0.056,
        "retarder_y_pull": -0.028,
        "retarder_x_len": 0.186,
        "cockpit_upgrade": "citaro",
    },
    "bus_setra": {
        "title": "Setra S315NF (1996) — 460mm Coach Wheel, Kässbohrer (K), Intarder & MultiClass Pod",
        "before_title": "Setra S315NF (1996) — Original",
        "pivot_name": "Setra_SteeringWheel_Pivot",
        "radius": 0.228,
        "rim_rx": 0.0215,
        "rim_ry": 0.0195,
        "rim_style": "leather",
        "thumb_bolsters": 0.0040,
        "finger_ridges": True,
        "dish": 0.050,
        "spokes": [
            {"ang": 188.0, "w_root": 0.050, "w_mid": 0.039, "w_rim": 0.043, "h": 0.025},
            {"ang": -8.0,  "w_root": 0.050, "w_mid": 0.039, "w_rim": 0.043, "h": 0.025},
            {"ang": 238.0, "w_root": 0.040, "w_mid": 0.032, "w_rim": 0.037, "h": 0.023},
            {"ang": 302.0, "w_root": 0.040, "w_mid": 0.032, "w_rim": 0.037, "h": 0.023},
        ],
        "airbag_shape": "commercial_setra",
        "emblem": "setra",
        "emblem_r": 0.0365,
        "mfl_style": "none",
        "opel_horn_pads": "comm_horn_bus",
        "wood_bridge": False,
        "stalk_config": "mb_commercial_retarder",
        "column_style": "bus",
        "mount_euler_x_override": -54.0,
        "cam_dist": 0.76,
        "cam_lens": 25.0,
        "cam_elev_deg": -1.0,
        "cam_shift_x": 0.040,
        "target_shift_x": 0.035,
        "target_world_dz": 0.032,
        "retarder_elev": 0.074,
        "retarder_x_len": 0.258,
        "cockpit_upgrade": "setra",
    },
}


# ==============================================================================
# МАТЕРИАЛЫ (ПРОЦЕДУРНАЯ КОЖА, КАП ОРЕХА, ХРОМ, МАТОВЫЙ ПЛАСТИК, ПОДСВЕТКА)
# ==============================================================================
def _set_bsdf(bsdf, names, value):
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return


def _make_grain_mat(name, base_col, roughness, grain_scale=420.0, bump_strength=0.06,
                    metallic=0.0, coat=0.0, coat_rough=0.1):
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_col, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    _set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], coat)
    _set_bsdf(bsdf, ["Coat Roughness", "Clearcoat Roughness"], coat_rough)
    _set_bsdf(bsdf, ["Specular IOR Level", "Specular"], 0.48)

    if grain_scale > 0.0 and bump_strength > 0.0:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = grain_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.65
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.0012
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_burl_wood_mat(name, col_dark, col_mid, col_light):
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.08
    _set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], 1.0)
    _set_bsdf(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.03)
    _set_bsdf(bsdf, ["Specular IOR Level", "Specular"], 0.58)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (18.0, 22.0, 18.0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.8
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.62
    noise.inputs["Distortion"].default_value = 2.8

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.24
    ramp.color_ramp.elements[0].color = (*col_dark, 1.0)
    e1 = ramp.color_ramp.elements.new(0.55)
    e1.color = (*col_mid, 1.0)
    ramp.color_ramp.elements[2].position = 0.80
    ramp.color_ramp.elements[2].color = (*col_light, 1.0)

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_emissive_mat(name, base_col, emit_col, emit_strength, roughness=0.30, metallic=0.0):
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_col, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    _set_bsdf(bsdf, ["Emission Color", "Emission"], (*emit_col, 1.0))
    _set_bsdf(bsdf, ["Emission Strength"], emit_strength)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_materials():
    """Создать полный набор реалистичных материалов для рулей и подрулевых переключателей."""
    mats = {
        # Глубокие аутентичные линейные альбедо (в линейном пространстве 0.014-0.024 = натуральная чёрная кожа!)
        "leather": _make_grain_mat("SW_Leather_Black", (0.015, 0.016, 0.018), 0.36, grain_scale=420.0, bump_strength=0.09),
        "airbag": _make_grain_mat("SW_Airbag_Vinyl", (0.021, 0.022, 0.025), 0.45, grain_scale=520.0, bump_strength=0.08),
        "airbag_setra": _make_grain_mat("SW_Airbag_SetraSlate", (0.032, 0.036, 0.042), 0.46, grain_scale=440.0, bump_strength=0.07),
        "polyurethane": _make_grain_mat("SW_Polyurethane_Comm", (0.022, 0.023, 0.027), 0.46, grain_scale=300.0, bump_strength=0.11),
        "trim_matte": _make_grain_mat("SW_Trim_MatteABS", (0.018, 0.019, 0.022), 0.43, grain_scale=340.0, bump_strength=0.05),
        "rubber": _make_grain_mat("SW_Rubber_Boot", (0.010, 0.011, 0.013), 0.72, grain_scale=260.0, bump_strength=0.09),
        "horn_pad": _make_grain_mat("SW_Opel_HornPad", (0.012, 0.013, 0.016), 0.56, grain_scale=320.0, bump_strength=0.09),
        "button_cap": _make_grain_mat("SW_Button_SoftTouch", (0.011, 0.012, 0.015), 0.32, grain_scale=0.0, bump_strength=0.0),
        "recess": _make_grain_mat("SW_Recess_DarkGap", (0.003, 0.003, 0.004), 0.88, grain_scale=0.0, bump_strength=0.0),
        "chrome": _make_grain_mat("SW_Chrome_Polished", (0.94, 0.95, 0.97), 0.05, grain_scale=0.0, bump_strength=0.0, metallic=1.0),
        "satin_alu": _make_grain_mat("SW_Satin_Aluminum", (0.70, 0.72, 0.76), 0.22, grain_scale=0.0, bump_strength=0.0, metallic=0.92),
        "gloss_black": _make_grain_mat("SW_Gloss_BlackEnamel", (0.005, 0.006, 0.008), 0.07, grain_scale=0.0, bump_strength=0.0, coat=0.95, coat_rough=0.04),
        "bmw_blue": _make_grain_mat("SW_BMW_BavarianBlue", (0.003, 0.14, 0.58), 0.09, grain_scale=0.0, bump_strength=0.0, coat=0.95, coat_rough=0.04),
        "bmw_white": _make_grain_mat("SW_BMW_PearlWhite", (0.86, 0.88, 0.90), 0.09, grain_scale=0.0, bump_strength=0.0, coat=0.95, coat_rough=0.04),
        "setra_navy": _make_grain_mat("SW_Setra_NavyEnamel", (0.012, 0.032, 0.095), 0.14, grain_scale=0.0, bump_strength=0.0, metallic=0.35, coat=0.95, coat_rough=0.04),
        "wood_walnut": _make_burl_wood_mat("SW_Walnut_Wurzelholz", (0.025, 0.008, 0.002), (0.14, 0.048, 0.011), (0.28, 0.105, 0.022)),
        "wood_mahogany": _make_burl_wood_mat("SW_Mahogany_Executive", (0.035, 0.007, 0.003), (0.19, 0.036, 0.010), (0.33, 0.075, 0.020)),
        "icon_white": _make_emissive_mat("SW_Icon_WhiteLegend", (0.86, 0.88, 0.90), (0.85, 0.88, 0.92), 0.18, roughness=0.28),
        "amber_led": _make_emissive_mat("SW_Amber_Backlight", (0.95, 0.34, 0.03), (1.0, 0.36, 0.03), 1.6, roughness=0.22),
        "red_accent": _make_emissive_mat("SW_Red_RetarderAccent", (0.78, 0.05, 0.04), (0.75, 0.05, 0.03), 0.18, roughness=0.28),
    }
    return mats


# ==============================================================================
# УТИЛИТЫ BMesh / СОЗДАНИЯ ОБЪЕКТОВ
# ==============================================================================
def _finalize_mesh(name, bm, mat_list, col, parent, smooth=True, edge_split_deg=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth and len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    for m in mat_list:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    if edge_split_deg is not None:
        mod = obj.modifiers.new("EdgeSplit", 'EDGE_SPLIT')
        mod.split_angle = math.radians(edge_split_deg)
        mod.use_edge_angle = True
    return obj


def _make_empty(name, col, parent=None, location=(0, 0, 0), rotation=(0, 0, 0), size=0.04):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = size
    obj.location = location
    obj.rotation_euler = Euler(rotation, 'XYZ')
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _add_loft(bm, rings, closed_u=False, closed_v=True, cap_start=False, cap_end=False, mat_idx=0):
    """Соединить список колец вершин в единую гладкую поверхность."""
    bm_rings = []
    for ring in rings:
        bm_rings.append([bm.verts.new(p) for p in ring])
    nu = len(bm_rings)
    nv = len(bm_rings[0])
    u_lim = nu if closed_u else nu - 1
    v_lim = nv if closed_v else nv - 1
    for i in range(u_lim):
        i2 = (i + 1) % nu
        for j in range(v_lim):
            j2 = (j + 1) % nv
            try:
                f = bm.faces.new((bm_rings[i][j], bm_rings[i2][j], bm_rings[i2][j2], bm_rings[i][j2]))
                f.material_index = mat_idx
            except ValueError:
                pass
    if cap_start and not closed_u:
        try:
            f = bm.faces.new(list(reversed(bm_rings[0])))
            f.material_index = mat_idx
        except ValueError:
            pass
    if cap_end and not closed_u:
        try:
            f = bm.faces.new(bm_rings[-1])
            f.material_index = mat_idx
        except ValueError:
            pass
    return bm_rings


def _rounded_rect_2d(hw, hh, r, n_corner=2):
    """Сгенерировать 2D-контур скруглённого прямоугольника (в плоскости XZ или XY)."""
    r = min(r, hw * 0.92, hh * 0.92)
    pts = []
    corners = [
        ( hw - r,  hh - r, 0.0,            math.pi * 0.5),
        (-hw + r,  hh - r, math.pi * 0.5,  math.pi),
        (-hw + r, -hh + r, math.pi,        math.pi * 1.5),
        ( hw - r, -hh + r, math.pi * 1.5,  math.pi * 2.0),
    ]
    for cx, cz, a0, a1 in corners:
        for k in range(n_corner):
            t = k / max(n_corner - 1, 1)
            a = a0 + (a1 - a0) * t
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def _add_beveled_box(bm, center, size, rot_euler=(0, 0, 0), bevel=0.002, segs=1, mat_idx=0):
    prev_verts = set(bm.verts)
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    bmesh.ops.scale(bm, vec=Vector(size), verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, offset_type='OFFSET',
                        segments=min(segs, 1), profile=0.5, affect='EDGES', clamp_overlap=True)
    all_v = [v for v in bm.verts if v not in prev_verts]
    mat_xform = Matrix.Translation(Vector(center)) @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=mat_xform, verts=all_v)
    for f in {f for v in all_v for f in v.link_faces}:
        f.material_index = mat_idx
    return all_v


def _add_extruded_poly_y(bm, poly_xz, y_back, y_front, mat_idx=0, bevel_front=0.0):
    """Экструдировать 2D-полигон (в плоскости XZ) вдоль оси Y (y_front < y_back)."""
    n = len(poly_xz)
    if bevel_front > 0.0:
        # 3-слойная экструзия: зад -> боковая кромка -> фаска спереди
        cx = sum(p[0] for p in poly_xz) / n
        cz = sum(p[1] for p in poly_xz) / n
        r0 = [Vector((x, y_back, z)) for (x, z) in poly_xz]
        r1 = [Vector((x, y_front + bevel_front, z)) for (x, z) in poly_xz]
        r2 = [Vector((cx + (x - cx) * 0.88, y_front, cz + (z - cz) * 0.88)) for (x, z) in poly_xz]
        _add_loft(bm, [r0, r1, r2], closed_u=False, closed_v=True, cap_start=True, cap_end=True, mat_idx=mat_idx)
    else:
        r0 = [Vector((x, y_back, z)) for (x, z) in poly_xz]
        r1 = [Vector((x, y_front, z)) for (x, z) in poly_xz]
        _add_loft(bm, [r0, r1], closed_u=False, closed_v=True, cap_start=True, cap_end=True, mat_idx=mat_idx)


def _add_tube_spline(bm, pts, radii, n_seg=10, mat_idx=0, cap_start=True, cap_end=True,
                     scale_xy=None):
    """Построить гладкую профильную трубку переменного сечения вдоль кривой pts."""
    rings = []
    n_pts = len(pts)
    for i, p in enumerate(pts):
        p_v = Vector(p)
        if i == 0:
            tang = (Vector(pts[1]) - p_v).normalized()
        elif i == n_pts - 1:
            tang = (p_v - Vector(pts[-2])).normalized()
        else:
            tang = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        up_ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((0, 1, 0))
        u = tang.cross(up_ref).normalized()
        v = tang.cross(u).normalized()
        rad = radii[i] if isinstance(radii, (list, tuple)) else radii
        sx, sy = (scale_xy[i] if isinstance(scale_xy, list) else scale_xy) if scale_xy else (1.0, 1.0)
        ring = []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            ring.append(p_v + u * (rad * sx * math.cos(a)) + v * (rad * sy * math.sin(a)))
        rings.append(ring)
    _add_loft(bm, rings, closed_u=False, closed_v=True,
              cap_start=cap_start, cap_end=cap_end, mat_idx=mat_idx)


# ==============================================================================
# 1. СКУЛЬПТУРНЫЙ ОБОД РУЛЯ (КОЖА, КАП ОРЕХА / МАХАГОНИ, НАПЛЫВЫ ПОД ПАЛЬЦЫ)
# ==============================================================================
def build_sculpted_rim(spec, mats, col, parent):
    """Построить анатомический обод руля с наплывами 10-и-2 и вставками дерева."""
    R = spec["radius"]
    rx_base = spec["rim_rx"]
    ry_base = spec["rim_ry"]
    rim_style = spec["rim_style"]
    bolster = spec["thumb_bolsters"]

    n_maj = 36
    n_min = 10
    bm = bmesh.new()

    if rim_style == "wood_walnut":
        mat_list = [mats["leather"], mats["wood_walnut"], mats["recess"]]
        has_wood = True
    elif rim_style == "wood_mahogany":
        mat_list = [mats["leather"], mats["wood_mahogany"], mats["recess"]]
        has_wood = True
    elif rim_style == "polyurethane":
        mat_list = [mats["polyurethane"], mats["polyurethane"], mats["recess"]]
        has_wood = False
    else:
        mat_list = [mats["leather"], mats["leather"], mats["recess"]]
        has_wood = False

    # Угловые границы деревянных вставок (верхняя дуга 40..140° и нижняя дуга 242..298°)
    wood_seams = [40.0, 140.0, 242.0, 298.0] if has_wood else [38.0, 142.0, 238.0, 302.0]

    rings = []
    ring_angles = []
    for i in range(n_maj):
        ang_deg = 360.0 * i / n_maj
        a = math.radians(ang_deg)
        ca, sa = math.cos(a), math.sin(a)
        ring_angles.append(ang_deg)

        # Эргономические наплывы под большие пальцы на 10 и 2 часах (36° и 144°)
        def _gauss(deg, center, sigma):
            d = ((deg - center + 180.0) % 360.0) - 180.0
            return math.exp(-(d * d) / (2.0 * sigma * sigma))

        b_thumb = bolster * (_gauss(ang_deg, 36.0, 10.0) + _gauss(ang_deg, 144.0, 10.0))
        # Рельефные подпальцевые выемки на коммерческих полиуретановых ободах (Sprinter / Citaro / Setra)
        f_ridge = 0.0
        if spec.get("finger_ridges"):
            f_ridge = 0.0012 * math.sin(math.radians(ang_deg * 18.0))
        # Тонкие декоративные канавки стыков кожи и дерева
        seam_dip = 0.0
        for sd in wood_seams:
            d = abs(((ang_deg - sd + 180.0) % 360.0) - 180.0)
            if d < 4.5:
                seam_dip = max(seam_dip, 0.0014 * (1.0 - d / 4.5))

        rx = rx_base + b_thumb * 0.45 - seam_dip
        ry = ry_base + b_thumb * 0.35 - seam_dip
        r_center = R - b_thumb * 0.55

        ring = []
        for j in range(n_min):
            b = 2.0 * math.pi * j / n_min
            cb, sb = math.cos(b), math.sin(b)
            # Анатомическое сечение: слегка приплюснуто на задней стороне под пальцы (+Y)
            local_rad = rx * cb
            local_y = ry * sb
            if sb > 0.25:
                local_y *= 0.90
                if f_ridge != 0.0:
                    local_y += f_ridge * sb
            # Внутренний наплыв под большой палец (cb < 0)
            if cb < -0.15 and b_thumb > 0.0005:
                local_rad -= b_thumb * 0.85 * (-cb)
            if cb < -0.20 and f_ridge != 0.0:
                local_rad += f_ridge * 0.8 * (-cb)
            rr = r_center + local_rad
            ring.append(bm.verts.new(Vector((rr * ca, local_y, rr * sa))))
        rings.append(ring)

    for i in range(n_maj):
        i2 = (i + 1) % n_maj
        mid_ang = (ring_angles[i] + 360.0 / (2.0 * n_maj)) % 360.0
        # Выбор материала для сегмента обода
        mat_idx = 0
        if has_wood:
            if (42.0 <= mid_ang <= 138.0) or (244.0 <= mid_ang <= 296.0):
                mat_idx = 1
            for sd in wood_seams:
                if abs(((mid_ang - sd + 180.0) % 360.0) - 180.0) < 3.8:
                    mat_idx = 2
                    break
        for j in range(n_min):
            j2 = (j + 1) % n_min
            f = bm.faces.new((rings[i][j], rings[i2][j], rings[i2][j2], rings[i][j2]))
            f.material_index = mat_idx

    return _finalize_mesh("SteeringWheel_Rim", bm, mat_list, col, parent, smooth=True, edge_split_deg=55.0)


# ==============================================================================
# 2. СКУЛЬПТУРНЫЕ СПИЦЫ + ЗАДНИЙ КОРПУС СТУПИЦЫ
# ==============================================================================
def build_sculpted_spokes_and_boss(spec, mats, col, parent):
    """Построить плавно профилированные спицы с переходом в обод и задний корпус ступицы."""
    R = spec["radius"]
    dish = spec["dish"]
    rim_mat_key = "polyurethane" if spec["rim_style"] == "polyurethane" else "leather"
    accent_wood = mats["wood_mahogany"] if spec["rim_style"] == "wood_mahogany" else mats["wood_walnut"]
    mat_list = [mats[rim_mat_key], mats["trim_matte"], accent_wood, mats["recess"]]

    bm = bmesh.new()
    for sp in spec["spokes"]:
        ang = math.radians(sp["ang"])
        ca, sa = math.cos(ang), math.sin(ang)
        rad_dir = Vector((ca, 0.0, sa))
        tan_dir = Vector((-sa, 0.0, ca))
        y_dir = Vector((0.0, 1.0, 0.0))

        # Станции вдоль спицы от центра ступицы до обода (с плавным раструбом у обода!)
        r_start = 0.042
        r_end = R - spec["rim_rx"] * 0.25
        stations = [
            (0.00, sp["w_root"] * 1.15, sp["h"] * 1.15, dish * 0.72),
            (0.30, sp["w_root"] * 0.98, sp["h"] * 1.00, dish * 0.56),
            (0.68, sp["w_mid"]  * 0.98, sp["h"] * 0.90, dish * 0.22),
            (0.92, sp["w_rim"]  * 1.12, sp["h"] * 0.94, dish * 0.02),
            (1.00, sp["w_rim"]  * 1.24, sp["h"] * 0.84, 0.000),
        ]

        rings = []
        for t, w, h, y_off in stations:
            r_cur = r_start + (r_end - r_start) * t
            center = rad_dir * r_cur + y_dir * y_off
            prof = _rounded_rect_2d(w * 0.5, h * 0.5, min(w, h) * 0.36, n_corner=2)
            ring = [center + tan_dir * px + y_dir * py for (px, py) in prof]
            rings.append(ring)

        _add_loft(bm, rings, closed_u=False, closed_v=True, cap_start=True, cap_end=True, mat_idx=0)

        # Для 3-спицевых Opel Corsa B / Astra G — скульптурная Y-выемка на широкой нижней спице
        if sp.get("y_pocket"):
            p_mid = rad_dir * (r_start + (r_end - r_start) * 0.58) + y_dir * (dish * 0.34 - sp["h"] * 0.44)
            _add_beveled_box(bm, p_mid, (0.016, 0.006, 0.046), bevel=0.002, segs=2, mat_idx=3)

    # Плавная изогнутая деревянная перемычка-арка между нижними спицами (E38 / W140 / Omega B) —
    # органично втекает в контур обеих нижних спиц без угловатых выступов!
    if spec.get("wood_bridge"):
        br_rings = []
        for k in range(7):
            t = -1.0 + 2.0 * k / 6.0  # -1..+1
            bx = t * 0.058
            # Мягкий изгиб вверх в центре и заглубление краёв внутрь спиц
            bz = -0.094 + 0.007 * (1.0 - t * t)
            by = dish * 0.44 + 0.004 * (t * t)
            bw_y = 0.0072 * (1.0 - 0.22 * (t * t))
            bh_z = 0.0086 * (1.0 - 0.18 * (t * t))
            prof = _rounded_rect_2d(bw_y, bh_z, min(bw_y, bh_z) * 0.65, n_corner=2)
            br_rings.append([Vector((bx, by + py, bz + pz)) for (py, pz) in prof])
        _add_loft(bm, br_rings, closed_u=False, closed_v=True, cap_start=True, cap_end=True, mat_idx=2)

    # Задний конический кожух ступицы (Rear Boss) — закрывает зазор до рулевой колонки!
    r_boss_front = 0.066 if R < 0.21 else 0.078
    r_boss_back = 0.052 if R < 0.21 else 0.062
    n_b = 16
    boss_rings = []
    for y_cur, r_cur in [
        (dish * 0.35, r_boss_front),
        (dish + 0.016, r_boss_back),
        (dish + 0.032, r_boss_back * 0.96),
    ]:
        boss_rings.append([Vector((r_cur * math.cos(2 * math.pi * k / n_b), y_cur,
                                   r_cur * math.sin(2 * math.pi * k / n_b))) for k in range(n_b)])
    _add_loft(bm, boss_rings, closed_u=False, closed_v=True, cap_start=True, cap_end=True, mat_idx=1)

    return _finalize_mesh("SteeringWheel_Spokes_Boss", bm, mat_list, col, parent, smooth=True, edge_split_deg=44.0)


# ==============================================================================
# 3. КОНТУРНАЯ ПОДУШКА БЕЗОПАСНОСТИ (AIRBAG / HORN PAD) С ЗАЗОРОМ И ШВАМИ
# ==============================================================================
def _airbag_contour_2d(shape, scale=1.0):
    """Вернуть 2D-контур (x, z) подушки Airbag для конкретной марки (против часовой стрелки)."""
    pts = []
    n = 24
    for i in range(n):
        a = 2.0 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        if shape == "bmw_4spoke":
            # Закруглённый трапециевидный щит BMW E39/E38 с лёгкими боковыми вырезами под MFL
            rx = 0.078 - 0.013 * max(0.0, -sa) - 0.005 * (abs(ca) ** 3) * (1.0 - abs(sa))
            rz = 0.062 if sa >= 0 else 0.068
            # Суперэллипс для выраженных скруглённых углов
            s_fac = (abs(ca) ** 2.6 + abs(sa) ** 2.6) ** (-1.0 / 2.6)
            x = rx * ca * (0.55 + 0.45 * s_fac)
            z = rz * sa * (0.55 + 0.45 * s_fac) - 0.004
        elif shape == "mb_classic":
            # Классическая глубокая трапеция Mercedes W202
            w_top, w_bot = 0.088, 0.060
            t_z = (sa + 1.0) * 0.5
            rx = w_bot + (w_top - w_bot) * (t_z ** 0.72)
            rz = 0.060 if sa >= 0 else 0.072
            s_fac = (abs(ca) ** 2.8 + abs(sa) ** 2.8) ** (-1.0 / 2.8)
            x = rx * ca * (0.58 + 0.42 * s_fac)
            z = rz * sa * (0.58 + 0.42 * s_fac) - 0.006
        elif shape == "mb_mopf":
            # Обтекаемая трапеция W210 Facelift (под боковые кнопки Mopf!)
            w_top, w_bot = 0.082, 0.062
            t_z = (sa + 1.0) * 0.5
            rx = w_bot + (w_top - w_bot) * (t_z ** 0.80)
            rz = 0.058 if sa >= 0 else 0.070
            s_fac = (abs(ca) ** 2.6 + abs(sa) ** 2.6) ** (-1.0 / 2.6)
            x = rx * ca * (0.55 + 0.45 * s_fac)
            z = rz * sa * (0.55 + 0.45 * s_fac) - 0.005
        elif shape == "mb_w140":
            # Массивная широкая люксовая подушка W140 S-Klasse
            w_top, w_bot = 0.098, 0.068
            t_z = (sa + 1.0) * 0.5
            rx = w_bot + (w_top - w_bot) * (t_z ** 0.70)
            rz = 0.065 if sa >= 0 else 0.076
            s_fac = (abs(ca) ** 3.0 + abs(sa) ** 3.0) ** (-1.0 / 3.0)
            x = rx * ca * (0.58 + 0.42 * s_fac)
            z = rz * sa * (0.58 + 0.42 * s_fac) - 0.006
        elif shape == "opel_trapezoid":
            # Фирменный высокий скруглённый щит Opel (Astra G / Zafira A / Vectra B / Omega B)
            # с местом по бокам под двойные кнопки сигнала!
            w_top, w_bot = 0.072, 0.056
            t_z = (sa + 1.0) * 0.5
            rx = w_bot + (w_top - w_bot) * (t_z ** 0.75)
            rz = 0.064 if sa >= 0 else 0.072
            s_fac = (abs(ca) ** 2.6 + abs(sa) ** 2.6) ** (-1.0 / 2.6)
            x = rx * ca * (0.55 + 0.45 * s_fac)
            z = rz * sa * (0.55 + 0.45 * s_fac) - 0.003
        elif shape == "opel_corsa_tri":
            # Компактный округлый треугольный щит Opel Corsa B 3-spoke
            w_top, w_bot = 0.070, 0.044
            t_z = (sa + 1.0) * 0.5
            rx = w_bot + (w_top - w_bot) * (t_z ** 0.65)
            rz = 0.058 if sa >= 0 else 0.070
            s_fac = (abs(ca) ** 2.4 + abs(sa) ** 2.4) ** (-1.0 / 2.4)
            x = rx * ca * (0.62 + 0.38 * s_fac)
            z = rz * sa * (0.62 + 0.38 * s_fac) - 0.004
        elif shape == "commercial_van":
            # Sprinter W901/W903: гранёная широкая трапециевидная подушка Airbag с чёткими плечами
            w_top, w_bot = 0.104, 0.072
            t_z = (sa + 1.0) * 0.5
            rx = w_bot + (w_top - w_bot) * (t_z ** 0.72)
            rz = 0.064 if sa >= 0 else 0.074
            s_fac = (abs(ca) ** 4.4 + abs(sa) ** 4.4) ** (-1.0 / 4.4)
            x = rx * ca * (0.48 + 0.52 * s_fac)
            z = rz * sa * (0.48 + 0.52 * s_fac) - 0.006
        elif shape in ("commercial_citaro", "commercial_setra"):
            # EvoBus Citaro O530 / Setra S315NF: массивная гранёная трапециевидная коммерческая ступица
            w_top, w_bot = 0.112, 0.078
            t_z = (sa + 1.0) * 0.5
            rx = w_bot + (w_top - w_bot) * (t_z ** 0.74)
            rz = 0.072 if sa >= 0 else 0.082
            s_fac = (abs(ca) ** 4.6 + abs(sa) ** 4.6) ** (-1.0 / 4.6)
            x = rx * ca * (0.46 + 0.54 * s_fac)
            z = rz * sa * (0.46 + 0.54 * s_fac) - 0.007
        else:
            # Actros MP1: крупная коммерческая ступица-трапеция
            w_top, w_bot = 0.106, 0.082
            t_z = (sa + 1.0) * 0.5
            rx = w_bot + (w_top - w_bot) * (t_z ** 0.80)
            rz = 0.072 if sa >= 0 else 0.082
            s_fac = (abs(ca) ** 3.4 + abs(sa) ** 3.4) ** (-1.0 / 3.4)
            x = rx * ca * (0.54 + 0.46 * s_fac)
            z = rz * sa * (0.54 + 0.46 * s_fac) - 0.007
        pts.append((x * scale, z * scale))
    return pts


def build_sculpted_airbag(spec, mats, col, parent):
    """Построить объёмную куполообразную подушку Airbag с зазором по периметру и линией шва."""
    shape = spec["airbag_shape"]
    dish = spec["dish"]
    ab_mat = mats["airbag_setra"] if shape == "commercial_setra" else (
        mats["polyurethane"] if shape.startswith("commercial_") else mats["airbag"]
    )
    mat_list = [ab_mat, mats["recess"], mats["trim_matte"]]
    bm = bmesh.new()

    contour = _airbag_contour_2d(shape)
    y_base = dish * 0.55
    y_face = -0.016 if not shape.startswith("commercial_") else -0.018

    # 1. Тёмная окантовка зазора (Shadow Gap Collar) позади подушки
    collar_rings = []
    for sc, yy in [(1.045, y_base + 0.008), (1.032, y_base * 0.28)]:
        collar_rings.append([Vector((x * sc, yy, z * sc)) for (x, z) in contour])
    _add_loft(bm, collar_rings, closed_u=False, closed_v=True, cap_start=True, cap_end=False, mat_idx=1)

    # 2. Основная скульптурная оболочка Airbag
    is_faceted_comm = shape in ("commercial_van", "commercial_citaro", "commercial_setra")
    if is_faceted_comm:
        # Гранёная ступенчатая коммерческая подушка (Sprinter W901 / Citaro / Setra):
        # выраженная скошенная боковая грань + утопленная канавка по периметру + плоская грань центра!
        dome_layers = [
            (1.000, y_base * 0.42),
            (0.992, y_face + 0.015),
            (0.895, y_face + 0.0025),
            (0.865, y_face + 0.0040),
            (0.830, y_face + 0.0005),
            (0.450, y_face - 0.0022),
        ]
    else:
        dome_layers = [
            (0.995, y_base * 0.38),
            (0.988, y_face + 0.012),
            (0.860, y_face + 0.0028),
            (0.460, y_face - 0.0020),
        ]
    rings = []
    for sc, yy in dome_layers:
        rings.append([Vector((x * sc, yy, z * sc)) for (x, z) in contour])
    bm_rings = _add_loft(bm, rings, closed_u=False, closed_v=True, cap_start=True, cap_end=False, mat_idx=0)
    # На гранёных коммерческих подушках красим утопленную периферийную канавку (между кольцами 2 и 3) в тёмный цвет зазора!
    if is_faceted_comm:
        ring_a = set(bm_rings[2])
        ring_b = set(bm_rings[3])
        for f in bm.faces:
            fv = set(f.verts)
            if fv.issubset(ring_a | ring_b) and (fv & ring_a) and (fv & ring_b):
                f.material_index = 1

    # Центральная вершина купола (закрывает передний центр плавно без н-гона)
    cx = sum(p[0] for p in contour) / len(contour)
    cz = sum(p[1] for p in contour) / len(contour)
    v_center = bm.verts.new(Vector((cx, y_face - 0.0032, cz)))
    inner_ring = bm_rings[-1]
    n_r = len(inner_ring)
    for k in range(n_r):
        f = bm.faces.new((inner_ring[k], inner_ring[(k + 1) % n_r], v_center))
        f.material_index = 0

    # 3. Характерная выштампованная линия шва разрыва Airbag (аккуратно читается в нижней трети подушки!)
    def _add_curved_srs_groove(z_pos, half_w, thickness=0.0019, y_shift=0.0):
        pts_g = []
        for k in range(5):
            t = -1.0 + 2.0 * k / 4.0
            gx = half_w * t
            gy = y_face + 0.0012 + y_shift + 0.0028 * (t * t)
            pts_g.append((gx, gy, z_pos))
        _add_tube_spline(bm, pts_g, thickness * 0.5, n_seg=5, mat_idx=1, cap_start=True, cap_end=True)

    if shape in ("bmw_4spoke", "mb_classic", "mb_mopf", "mb_w140"):
        _add_curved_srs_groove(-0.044 if shape != "mb_w140" else -0.050, 0.032 if shape != "mb_w140" else 0.040)
    elif shape.startswith("opel_"):
        _add_curved_srs_groove(-0.045, 0.025)
    elif is_faceted_comm:
        # Выраженный шов SRS AIRBAG на передней грани Sprinter / Citaro / Setra!
        _add_curved_srs_groove(-0.048 if shape == "commercial_van" else -0.054,
                               0.044 if shape == "commercial_van" else 0.050,
                               thickness=0.0024, y_shift=-0.0018)
    else:
        _add_curved_srs_groove(-0.054, 0.044, thickness=0.0022)

    obj = _finalize_mesh("SteeringWheel_Airbag", bm, mat_list, col, parent, smooth=True,
                         edge_split_deg=32.0 if is_faceted_comm else 48.0)
    # Вернуть точную координату лицевой поверхности для установки 3D-эмблемы без Z-fighting!
    return obj, Vector((cx, y_face - 0.0034, cz))


# ==============================================================================
# 4. АУТЕНТИЧНЫЕ 3D-ЭМБЛЕМЫ МАРОК (BMW, MERCEDES, OPEL, SETRA, VAN)
# ==============================================================================
def _add_ring_y(bm, center, r_out, r_in, y_back, y_front, segs=20, mat_idx=0, bevel=0.0008):
    """Построить 3D-кольцо со скошенными кромками в плоскости XZ."""
    cx, cz = center[0], center[2]
    profile = [
        (r_out,           y_back),
        (r_out,           y_front + bevel),
        (r_out - bevel,   y_front),
        (r_in + bevel,    y_front),
        (r_in,            y_back),
    ]
    rings = []
    for rr, yy in profile:
        rings.append([Vector((cx + rr * math.cos(2 * math.pi * k / segs), yy,
                              cz + rr * math.sin(2 * math.pi * k / segs))) for k in range(segs)])
    _add_loft(bm, rings, closed_u=True, closed_v=True, mat_idx=mat_idx)


def _add_disc_y(bm, center, radius, y_back, y_front, segs=20, mat_idx=0):
    cx, cz = center[0], center[2]
    r0 = [Vector((cx + radius * math.cos(2 * math.pi * k / segs), y_back,
                  cz + radius * math.sin(2 * math.pi * k / segs))) for k in range(segs)]
    r1 = [Vector((cx + radius * math.cos(2 * math.pi * k / segs), y_front,
                  cz + radius * math.sin(2 * math.pi * k / segs))) for k in range(segs)]
    _add_loft(bm, [r0, r1], closed_u=False, closed_v=True, cap_start=True, cap_end=True, mat_idx=mat_idx)


def build_brand_emblem(spec, face_center, mats, col, parent):
    """Построить детализированную объёмную 3D-эмблему на центре подушки Airbag."""
    emblem = spec["emblem"]
    R = spec["emblem_r"]
    cx, y0, cz = face_center.x, face_center.y, face_center.z
    bm = bmesh.new()

    if emblem == "bmw":
        # 0: chrome, 1: gloss_black, 2: bmw_blue, 3: bmw_white, 4: recess
        mat_list = [mats["chrome"], mats["gloss_black"], mats["bmw_blue"], mats["bmw_white"], mats["recess"]]
        # Тёмное посадочное гнездо
        _add_disc_y(bm, (cx, 0, cz), R * 1.07, y0 + 0.003, y0 - 0.0002, segs=16, mat_idx=4)
        # Наружное хромированное кольцо BMW
        _add_ring_y(bm, (cx, 0, cz), R * 1.02, R * 0.91, y0 + 0.002, y0 - 0.0034, segs=18, mat_idx=0, bevel=0.0006)
        # Глянцевое чёрное кольцо для надписи BMW
        _add_ring_y(bm, (cx, 0, cz), R * 0.91, R * 0.62, y0 + 0.001, y0 - 0.0026, segs=16, mat_idx=1, bevel=0.0003)
        # Внутреннее тонкое хромированное кольцо
        _add_ring_y(bm, (cx, 0, cz), R * 0.63, R * 0.57, y0 + 0.001, y0 - 0.0034, segs=16, mat_idx=0, bevel=0.0003)
        # 4 фирменных сектора (верх-лево и низ-право — синий, верх-право и низ-лево — белый!)
        r_q = R * 0.585
        n_q = 4
        quads = [
            (0.0,   90.0,  3),  # Top-Right: White
            (90.0,  180.0, 2),  # Top-Left: BMW Blue
            (180.0, 270.0, 3),  # Bottom-Left: White
            (270.0, 360.0, 2),  # Bottom-Right: BMW Blue
        ]
        y_q_front = y0 - 0.0031
        y_q_center = y0 - 0.0038  # лёгкая купольная линза!
        for a0_d, a1_d, m_idx in quads:
            vc = bm.verts.new(Vector((cx, y_q_center, cz)))
            arc_v = []
            for k in range(n_q + 1):
                a = math.radians(a0_d + (a1_d - a0_d) * k / n_q)
                arc_v.append(bm.verts.new(Vector((cx + r_q * math.cos(a), y_q_front, cz + r_q * math.sin(a)))))
            for k in range(n_q):
                f = bm.faces.new((vc, arc_v[k], arc_v[k + 1]))
                f.material_index = m_idx
        # Тонкое хромированное перекрестие между квадрантами + 3 микро-метки букв B M W сверху
        _add_beveled_box(bm, (cx, y0 - 0.0034, cz), (r_q * 1.98, 0.0012, R * 0.045), bevel=0.0, mat_idx=0)
        _add_beveled_box(bm, (cx, y0 - 0.0034, cz), (R * 0.045, 0.0012, r_q * 1.98), bevel=0.0, mat_idx=0)
        for ang_l in (128.0, 90.0, 52.0):
            al = math.radians(ang_l)
            lx = cx + R * 0.77 * math.cos(al)
            lz = cz + R * 0.77 * math.sin(al)
            _add_beveled_box(bm, (lx, y0 - 0.0029, lz), (R * 0.14, 0.0008, R * 0.14),
                             rot_euler=(0.0, al - math.pi * 0.5, 0.0), bevel=0.0, mat_idx=0)
        return _finalize_mesh("SteeringWheel_Emblem_BMW", bm, mat_list, col, parent, smooth=True, edge_split_deg=36.0)

    elif emblem == "mercedes":
        # 0: chrome, 1: recess (подложка)
        mat_list = [mats["chrome"], mats["recess"]]
        # Круглое углублённое посадочное гнездо
        _add_disc_y(bm, (cx, 0, cz), R * 1.05, y0 + 0.003, y0 - 0.0003, segs=22, mat_idx=1)
        # Полированное скошенное хромированное кольцо Mercedes
        _add_ring_y(bm, (cx, 0, cz), R * 1.00, R * 0.86, y0 + 0.002, y0 - 0.0042, segs=22, mat_idx=0, bevel=0.0010)
        # АУТЕНТИЧНАЯ ОБЪЁМНАЯ ГРАНЁНАЯ 3-ЛУЧЕВАЯ ЗВЕЗДА MERCEDES (острый призматический гребень!)
        y_back = y0 + 0.0015
        y_base = y0 - 0.0012
        y_peak = y0 - 0.0064
        v_peak = bm.verts.new(Vector((cx, y_peak, cz)))
        v_back_c = bm.verts.new(Vector((cx, y_back, cz)))
        r_tip = R * 0.89
        r_val = R * 0.175
        tips = []
        vals = []
        for k in range(3):
            at = math.radians(90.0 + k * 120.0)
            av = math.radians(150.0 + k * 120.0)
            tips.append(bm.verts.new(Vector((cx + r_tip * math.cos(at), y_base - 0.0010, cz + r_tip * math.sin(at)))))
            vals.append(bm.verts.new(Vector((cx + r_val * math.cos(av), y_base,          cz + r_val * math.sin(av)))))
        # 6 острых треугольных граней спереди (по 2 грани на каждый луч -> фирменный блик!)
        for k in range(3):
            t_cur = tips[k]
            v_left = vals[k]
            v_right = vals[(k - 1) % 3]
            f1 = bm.faces.new((v_peak, v_right, t_cur))
            f2 = bm.faces.new((v_peak, t_cur, v_left))
            f1.material_index = 0
            f2.material_index = 0
            # Замыкаем тыльную грань для водонепроницаемости
            fb1 = bm.faces.new((v_back_c, t_cur, v_right))
            fb2 = bm.faces.new((v_back_c, v_left, t_cur))
            fb1.material_index = 0
            fb2.material_index = 0
        # EdgeSplit 18° сохраняет БРИТВЕННО-ЧЁТКИЙ гранёный гребень 3-лучевой звезды!
        return _finalize_mesh("SteeringWheel_Emblem_Mercedes", bm, mat_list, col, parent, smooth=True, edge_split_deg=18.0)

    elif emblem == "opel":
        # 0: chrome, 1: gloss_black, 2: recess
        mat_list = [mats["chrome"], mats["gloss_black"], mats["recess"]]
        # Тёмный медальон-подложка
        _add_disc_y(bm, (cx, 0, cz), R * 1.06, y0 + 0.003, y0 - 0.0004, segs=20, mat_idx=1)
        # Хромированное кольцо Opel
        _add_ring_y(bm, (cx, 0, cz), R * 0.98, R * 0.82, y0 + 0.002, y0 - 0.0036, segs=22, mat_idx=0, bevel=0.0008)
        # 100% аутентичная 3D-молния OPEL BLITZ (острый верхне-левый и нижне-правый концы выходят за кольцо!)
        blitz_2d = [
            (cx - 1.24 * R, cz + 0.13 * R),  # левый верхний острый кончик
            (cx + 0.30 * R, cz + 0.25 * R),  # верхний правый излом
            (cx + 0.05 * R, cz - 0.03 * R),  # внутренний правый уступ
            (cx + 1.24 * R, cz - 0.13 * R),  # правый нижний острый кончик
            (cx - 0.30 * R, cz - 0.25 * R),  # нижний левый излом
            (cx - 0.05 * R, cz + 0.03 * R),  # внутренний левый уступ
        ]
        _add_extruded_poly_y(bm, blitz_2d, y0 + 0.001, y0 - 0.0048, mat_idx=0, bevel_front=0.0009)
        return _finalize_mesh("SteeringWheel_Emblem_Opel", bm, mat_list, col, parent, smooth=True, edge_split_deg=25.0)

    elif emblem == "setra":
        # 0: chrome, 1: setra_navy, 2: recess
        mat_list = [mats["chrome"], mats["setra_navy"], mats["recess"]]
        # Глубокий сине-антрацитовый медальон Setra
        _add_disc_y(bm, (cx, 0, cz), R * 1.04, y0 + 0.003, y0 - 0.0010, segs=22, mat_idx=1)
        # Наружное хромированное кольцо Setra
        _add_ring_y(bm, (cx, 0, cz), R * 1.02, R * 0.87, y0 + 0.002, y0 - 0.0044, segs=22, mat_idx=0, bevel=0.0009)
        # Фирменный стилизованный монограммный знак Kässbohrer (K) внутри кольца
        stem_2d = [
            (cx - 0.42 * R, cz - 0.54 * R),
            (cx - 0.18 * R, cz - 0.54 * R),
            (cx - 0.14 * R, cz + 0.54 * R),
            (cx - 0.38 * R, cz + 0.54 * R),
        ]
        upper_diag = [
            (cx - 0.20 * R, cz - 0.06 * R),
            (cx + 0.02 * R, cz - 0.02 * R),
            (cx + 0.50 * R, cz + 0.52 * R),
            (cx + 0.26 * R, cz + 0.54 * R),
        ]
        lower_diag = [
            (cx - 0.12 * R, cz + 0.08 * R),
            (cx + 0.08 * R, cz + 0.14 * R),
            (cx + 0.52 * R, cz - 0.54 * R),
            (cx + 0.26 * R, cz - 0.54 * R),
        ]
        for poly in (stem_2d, upper_diag, lower_diag):
            _add_extruded_poly_y(bm, poly, y0 + 0.0005, y0 - 0.0046, mat_idx=0, bevel_front=0.0007)
        return _finalize_mesh("SteeringWheel_Emblem_SetraK", bm, mat_list, col, parent, smooth=True, edge_split_deg=24.0)

    else:
        # Коммерческий фургон (Sprinter 901-style): строгий утопленный коммерческий медальон с тремя ребрами-секторами
        mat_list = [mats["satin_alu"], mats["recess"], mats["trim_matte"]]
        _add_disc_y(bm, (cx, 0, cz), R * 1.08, y0 + 0.003, y0 - 0.0004, segs=20, mat_idx=1)
        _add_ring_y(bm, (cx, 0, cz), R * 1.00, R * 0.85, y0 + 0.002, y0 - 0.0036, segs=20, mat_idx=0, bevel=0.0007)
        _add_disc_y(bm, (cx, 0, cz), R * 0.84, y0 + 0.001, y0 - 0.0018, segs=20, mat_idx=2)
        _add_ring_y(bm, (cx, 0, cz), R * 0.56, R * 0.44, y0 + 0.001, y0 - 0.0034, segs=18, mat_idx=0, bevel=0.0005)
        _add_disc_y(bm, (cx, 0, cz), R * 0.24, y0 + 0.001, y0 - 0.0038, segs=16, mat_idx=0)
        return _finalize_mesh("SteeringWheel_Emblem_Van", bm, mat_list, col, parent, smooth=True, edge_split_deg=30.0)


# ==============================================================================
# 5. КНОПКИ МУЛЬТИРУЛЯ (MFL) И ФИРМЕННЫЕ ДВОЙНЫЕ КНОПКИ СИГНАЛА OPEL
# ==============================================================================
def build_buttons_and_horn_pads(spec, mats, col, parent):
    """Построить скульптурные блоки кнопок мультируля (BMW/W210/Opel) и кнопки сигнала Opel."""
    mfl = spec["mfl_style"]
    horn = spec["opel_horn_pads"]
    if mfl == "none" and horn == "none":
        return None

    # 0: trim_matte (корпус блока), 1: button_cap, 2: icon_white, 3: amber_led, 4: horn_pad, 5: recess
    mat_list = [mats["trim_matte"], mats["button_cap"], mats["icon_white"],
                mats["amber_led"], mats["horn_pad"], mats["recess"]]
    bm = bmesh.new()
    dish = spec["dish"]

    if mfl in ("bmw_e39", "bmw_e38"):
        # Фирменные изогнутые блоки MFL BMW E39 / E38 на левой (Audio/Phone/R-T) и правой (Cruise) спицах!
        is_e38 = (mfl == "bmw_e38")
        y_pod = dish * 0.24 - 0.011
        for side in (-1, 1):
            # Корпус блока MFL, плотно прилегающий к подушке Airbag и спице
            px = side * 0.098
            pz = -0.001
            pw = 0.044 if not is_e38 else 0.048
            ph = 0.040 if not is_e38 else 0.046
            _add_beveled_box(bm, (px, y_pod + 0.005, pz), (pw, 0.016, ph),
                             rot_euler=(0.0, side * 0.06, 0.0), bevel=0.004, segs=2, mat_idx=0)

            # Отдельные тактильные кнопки (2 столбца x 2 ряда на E39; 2 столбца x 3 ряда на E38)
            rows = 3 if is_e38 else 2
            cols = 2
            bw = (pw - 0.010) / cols - 0.0025
            bh = (ph - 0.010) / rows - 0.0025
            for r_i in range(rows):
                for c_i in range(cols):
                    bx = px + (c_i - 0.5) * (bw + 0.0032)
                    bz = pz + ((rows - 1) * 0.5 - r_i) * (bh + 0.0030)
                    _add_beveled_box(bm, (bx, y_pod - 0.0025, bz), (bw, 0.006, bh),
                                     bevel=0.0, mat_idx=1)
                    # Контрастные белые/янтарные пиктограммы на каждой кнопке (+/-/R-T/I-O/стрелки)
                    is_amber = is_e38 and (r_i == rows - 1)
                    ic_mat = 3 if is_amber else 2
                    if (side == -1 and c_i == 0 and r_i == 0) or (side == 1 and c_i == 1 and r_i == 0):
                        # Символ "+"
                        _add_beveled_box(bm, (bx, y_pod - 0.0058, bz), (bw * 0.50, 0.0009, 0.0016), bevel=0.0, mat_idx=ic_mat)
                        _add_beveled_box(bm, (bx, y_pod - 0.0058, bz), (0.0016, 0.0009, bh * 0.50), bevel=0.0, mat_idx=ic_mat)
                    elif (side == -1 and c_i == 0 and r_i == 1) or (side == 1 and c_i == 1 and r_i == 1):
                        # Символ "-"
                        _add_beveled_box(bm, (bx, y_pod - 0.0058, bz), (bw * 0.52, 0.0009, 0.0017), bevel=0.0, mat_idx=ic_mat)
                    else:
                        # Символы R/T, I/O, Seek, Phone, Recirc
                        _add_beveled_box(bm, (bx, y_pod - 0.0058, bz), (bw * 0.46, 0.0009, 0.0022), bevel=0.0, mat_idx=ic_mat)

    elif mfl == "mb_w210":
        # Фирменные изогнутые боковые кнопки-качельки Mercedes W210 Mopf (2 широких блока слева и справа)
        y_pod = dish * 0.24 - 0.012
        for side in (-1, 1):
            px = side * 0.098
            pz = 0.004
            # Изогнутая рамка блока
            _add_beveled_box(bm, (px, y_pod + 0.004, pz), (0.044, 0.014, 0.044),
                             rot_euler=(0.0, side * 0.08, 0.0), bevel=0.005, segs=2, mat_idx=0)
            # Верхняя и нижняя широкие качельки W210 Mopf (лево: стрелки/страницы; право: громкость +/- и телефон)
            for row_s, dz in ((1, 0.0105), (-1, -0.0105)):
                _add_beveled_box(bm, (px, y_pod - 0.0025, pz + dz), (0.036, 0.006, 0.0165),
                                 bevel=0.0018, segs=1, mat_idx=1)
                # Полоска-разделитель левой/правой половины качельки
                _add_beveled_box(bm, (px, y_pod - 0.0056, pz + dz), (0.0014, 0.0010, 0.013), bevel=0.0, mat_idx=5)
                # Иконки по бокам качельки
                for sub_s in (-1, 1):
                    ix = px + sub_s * 0.0095
                    if side == 1 and row_s == 1 and sub_s == 1:
                        # '+' громкость
                        _add_beveled_box(bm, (ix, y_pod - 0.0058, pz + dz), (0.0065, 0.0009, 0.0016), bevel=0.0, mat_idx=2)
                        _add_beveled_box(bm, (ix, y_pod - 0.0058, pz + dz), (0.0016, 0.0009, 0.0065), bevel=0.0, mat_idx=2)
                    else:
                        _add_beveled_box(bm, (ix, y_pod - 0.0058, pz + dz), (0.0068, 0.0009, 0.0019), bevel=0.0, mat_idx=2)

    # Текстурированные нажимные зоны сигнала с пиктограммами клаксона на Sprinter W901 / Citaro / Setra!
    if horn in ("comm_horn", "comm_horn_bus"):
        is_bus_h = (horn == "comm_horn_bus")
        hx_off = 0.068 if not is_bus_h else 0.074
        hz_off = -0.004 if not is_bus_h else -0.006
        y_hf = -0.0175
        for side in (-1, 1):
            hx = side * hx_off
            # Рельефная текстурированная накладка-зона сигнала на левом/правом фланге подушки
            _add_beveled_box(bm, (hx, y_hf, hz_off), (0.022, 0.0055, 0.034),
                             rot_euler=(0.0, side * 0.14, 0.0), bevel=0.0022, segs=1, mat_idx=4)
            # Чёткая белая пиктограмма клаксона (горн-труба!)
            _add_beveled_box(bm, (hx - side * 0.001, y_hf - 0.0030, hz_off), (0.0095, 0.0009, 0.0026),
                             rot_euler=(0.0, side * 0.14, 0.0), bevel=0.0, mat_idx=2)
            _add_beveled_box(bm, (hx + side * 0.0035, y_hf - 0.0030, hz_off), (0.0035, 0.0009, 0.0062),
                             rot_euler=(0.0, side * 0.14, 0.0), bevel=0.0, mat_idx=2)

    # ФИРМЕННЫЕ ДВОЙНЫЕ БОКОВЫЕ КНОПКИ СИГНАЛА OPEL (слева и справа от подушки Airbag!)
    if horn in ("wedge", "crescent"):
        y_horn = dish * 0.20 - 0.014
        for side in (-1, 1):
            if horn == "crescent":
                # Corsa B: округлые полумесяцы по бокам треугольного Airbag
                hx = side * 0.072
                hz = 0.004
                pts_h = [
                    (hx - side * 0.011, hz + 0.022),
                    (hx + side * 0.011, hz + 0.016),
                    (hx + side * 0.015, hz - 0.002),
                    (hx + side * 0.009, hz - 0.020),
                    (hx - side * 0.012, hz - 0.016),
                    (hx - side * 0.007, hz + 0.002),
                ]
            else:
                # Astra G / Zafira A / Vectra B / Omega B: скульптурные боковые клинья-клавиши сигнала
                hx = side * 0.077
                hz = -0.005
                pts_h = [
                    (hx - side * 0.010, hz + 0.024),
                    (hx + side * 0.012, hz + 0.019),
                    (hx + side * 0.014, hz - 0.016),
                    (hx - side * 0.011, hz - 0.022),
                    (hx - side * 0.009, hz + 0.001),
                ]
            if side == -1:
                pts_h = list(reversed(pts_h))
            # Тёмная рамка-зазор вокруг кнопки сигнала + рельефная резиновая клавиша
            _add_extruded_poly_y(bm, pts_h, y_horn + 0.010, y_horn - 0.0038, mat_idx=4, bevel_front=0.0018)
            # Миниатюрный светлый значок клаксона-трубы на каждой боковой клавише!
            _add_beveled_box(bm, (hx + side * 0.001, y_horn - 0.0042, hz), (0.0085, 0.0009, 0.0026), bevel=0.0, mat_idx=2)
            _add_beveled_box(bm, (hx + side * 0.005, y_horn - 0.0042, hz), (0.0032, 0.0009, 0.0054), bevel=0.0, mat_idx=2)

    # Аудиокнопки Opel на горизонтальных спицах (3+3 овальные кнопки снаружи от кнопок сигнала)
    if mfl == "opel_audio":
        y_aud = dish * 0.24 - 0.011
        for side in (-1, 1):
            ax = side * 0.114
            az = 0.000
            _add_beveled_box(bm, (ax, y_aud + 0.004, az), (0.028, 0.013, 0.036),
                             rot_euler=(0.0, side * 0.07, 0.0), bevel=0.004, segs=2, mat_idx=0)
            for k, dz in enumerate((0.0105, 0.0, -0.0105)):
                _add_beveled_box(bm, (ax, y_aud - 0.0028, az + dz), (0.020, 0.0055, 0.0078),
                                 bevel=0.0016, segs=1, mat_idx=1)
                ic_m = 3 if (spec["wood_bridge"] and k == 1) else 2
                _add_beveled_box(bm, (ax, y_aud - 0.0058, az + dz), (0.0085, 0.0008, 0.0017), bevel=0.0, mat_idx=ic_m)

    return _finalize_mesh("SteeringWheel_Buttons_HornPads", bm, mat_list, col, parent, smooth=True, edge_split_deg=40.0)


# ==============================================================================
# 6. РУЛЕВАЯ КОЛОНКА, ЗАМОК ЗАЖИГАНИЯ И АРТИКУЛИРУЕМЫЕ ПОДРУЛЕВЫЕ РЫЧАГИ
# ==============================================================================
def build_column_shroud_and_ignition(spec, mats, col, col_root):
    """Построить реалистичный двухсекционный кожух рулевой колонки, пыльник и замок зажигания."""
    style = spec["column_style"]
    dish = spec["dish"]
    # 0: trim_matte, 1: rubber, 2: recess, 3: chrome, 4: satin_alu, 5: red_accent, 6: icon_white, 7: gloss_black
    mat_list = [mats["trim_matte"], mats["rubber"], mats["recess"], mats["chrome"],
                mats["satin_alu"], mats["red_accent"], mats["icon_white"], mats["gloss_black"]]
    bm = bmesh.new()

    y_start = dish + 0.034
    if style in ("car", "car_mb", "sprinter_w901"):
        is_sprinter = (style == "sprinter_w901")
        y_end = y_start + (0.245 if is_sprinter else 0.195)
        hw0 = 0.056 if is_sprinter else 0.050
        hh0 = 0.048 if is_sprinter else 0.041
        stations = [
            (y_start,        hw0,        hh0,        0.017),
            (y_start + 0.03, hw0 + 0.003, hh0 + 0.002, 0.017),
            (y_start + 0.11, hw0 + 0.006, hh0 + 0.005, 0.015),
            (y_end,          hw0 + 0.010, hh0 + 0.008, 0.014),
        ]
        rings = []
        for yy, hw, hh, rad in stations:
            prof = _rounded_rect_2d(hw, hh, rad, n_corner=3)
            rings.append([Vector((px, yy, pz - (0.004 if is_sprinter else 0.008))) for (px, pz) in prof])
        _add_loft(bm, rings, closed_u=False, closed_v=True, cap_start=True, cap_end=True, mat_idx=0)

        # Линия разъёма верхней и нижней половин кожуха (тонкие тёмные прорези по бокам)
        for side in (-1, 1):
            _add_beveled_box(bm, (side * (hw0 + 0.004), y_start + 0.080, -0.008), (0.004, 0.150, 0.0025), bevel=0.0, mat_idx=2)

        # Пылезащитная манжета входа колонки в панель приборов
        _add_beveled_box(bm, (0.0, y_start + 0.145, 0.042 if is_sprinter else 0.034), (0.114, 0.080, 0.015),
                         rot_euler=(-0.12, 0.0, 0.0), bevel=0.005, segs=1, mat_idx=1)

        # ФИРМЕННАЯ КРАСНАЯ КНОПКА АВАРИЙКИ SPRINTER W901/W903 ПРЯМО СВЕРХУ НА КОЖУХЕ КОЛОНКИ!!
        if is_sprinter:
            hz_p = Vector((0.0, y_start + 0.032, 0.056))
            # Тёмная рамка-колодец сверху кожуха
            _add_beveled_box(bm, hz_p + Vector((0.0, 0.0, -0.007)), (0.044, 0.036, 0.016), bevel=0.004, segs=1, mat_idx=2)
            # Выступающая красная полупрозрачная кнопка аварийки Sprinter (отчётливо видна за ободом на 12 часах!)
            _add_beveled_box(bm, hz_p + Vector((0.0, 0.0, 0.006)), (0.034, 0.026, 0.019), bevel=0.004, segs=1, mat_idx=5)
            # Чёткий белый равносторонний треугольник аварийной сигнализации (вершиной ВВЕРХ △!)
            tri_c = hz_p + Vector((0.0, -0.0135, 0.007))
            _add_beveled_box(bm, tri_c + Vector((0.0, 0.0, -0.0040)), (0.015, 0.0014, 0.0020), bevel=0.0, mat_idx=6)
            _add_beveled_box(bm, tri_c + Vector((-0.0038, 0.0, 0.0012)), (0.014, 0.0014, 0.0020),
                             rot_euler=(0.0, -1.05, 0.0), bevel=0.0, mat_idx=6)
            _add_beveled_box(bm, tri_c + Vector(( 0.0038, 0.0, 0.0012)), (0.014, 0.0014, 0.0020),
                             rot_euler=(0.0,  1.05, 0.0), bevel=0.0, mat_idx=6)

            # ЗАМОК ЗАЖИГАНИЯ SPRINTER СПРАВА НА КОЛОНКЕ + ВСТАВЛЕННЫЙ ФИРМЕННЫЙ ЧЁРНЫЙ КЛЮЧ MERCEDES!
            ig_pos = Vector((0.072, y_start + 0.036, -0.024))
            _add_beveled_box(bm, ig_pos, (0.024, 0.032, 0.032), rot_euler=(0.0, 0.0, -0.25), bevel=0.005, segs=1, mat_idx=0)
            ig_face = ig_pos + Vector((0.013, -0.010, 0.0))
            _add_beveled_box(bm, ig_face, (0.016, 0.020, 0.020), rot_euler=(0.0, 0.0, -0.38), bevel=0.004, segs=1, mat_idx=3)
            # Металлическое жало ключа + объёмная чёрная трапециевидная головка ключа Mercedes Sprinter (видна в правом окне руля!)
            key_blade = ig_face + Vector((0.020, -0.007, -0.002))
            _add_beveled_box(bm, key_blade, (0.022, 0.0038, 0.008), rot_euler=(0.0, 0.0, -0.32), bevel=0.0, mat_idx=4)
            key_bow = ig_face + Vector((0.048, -0.016, -0.004))
            _add_beveled_box(bm, key_bow, (0.042, 0.012, 0.028), rot_euler=(0.0, 0.0, -0.32), bevel=0.004, segs=1, mat_idx=7)
            _add_beveled_box(bm, key_bow + Vector((0.015, -0.005, 0.0)), (0.007, 0.006, 0.009),
                             rot_euler=(0.0, 0.0, -0.32), bevel=0.001, segs=1, mat_idx=3)

        # ЗАМОК ЗАЖИГАНИЯ (справа на кожухе колонки — хром-ободок + личинка + прорезь ключа!)
        elif style == "car":
            ig_pos = Vector((0.066, y_start + 0.036, -0.032))
            _add_beveled_box(bm, ig_pos, (0.022, 0.028, 0.028), rot_euler=(0.0, 0.0, -0.25), bevel=0.005, segs=1, mat_idx=0)
            ig_face = ig_pos + Vector((0.010, -0.011, 0.0))
            _add_beveled_box(bm, ig_face, (0.014, 0.018, 0.018), rot_euler=(0.0, 0.0, -0.42), bevel=0.004, segs=1, mat_idx=3)
            _add_beveled_box(bm, ig_face + Vector((0.005, -0.006, 0.0)), (0.004, 0.004, 0.011),
                             rot_euler=(0.0, 0.0, -0.42), bevel=0.0, mat_idx=2)
        else:
            # Mercedes: элегантная утопленная рамка электронного замка EIS/FBS3 чуть правее кожуха
            ig_pos = Vector((0.072, y_start + 0.048, -0.030))
            _add_beveled_box(bm, ig_pos, (0.024, 0.026, 0.026), bevel=0.005, segs=1, mat_idx=0)
            _add_beveled_box(bm, ig_pos + Vector((0.003, -0.012, 0.0)), (0.018, 0.006, 0.018), bevel=0.003, segs=1, mat_idx=3)
            _add_beveled_box(bm, ig_pos + Vector((0.003, -0.015, 0.0)), (0.008, 0.003, 0.008), bevel=0.001, segs=1, mat_idx=2)

    else:
        # Коммерческая колонка (Actros MP1 / Citaro O530 / Setra S315NF):
        # Верхний блок переключателей + выразительный гофрированный чехол-гармошка + труба
        y_end = y_start + 0.44
        is_bus_col = (style == "bus")
        rings_sw = []
        for yy, hw, hh, rad in [
            (y_start,         0.064, 0.060, 0.022),
            (y_start + 0.052, 0.068, 0.064, 0.022),
            (y_start + 0.078, 0.058, 0.058, 0.024),
        ]:
            prof = _rounded_rect_2d(hw, hh, rad, n_corner=3)
            rings_sw.append([Vector((px, yy, pz)) for (px, pz) in prof])
        _add_loft(bm, rings_sw, closed_u=False, closed_v=True, cap_start=True, cap_end=True, mat_idx=0)

        # Рельефный гофрированный резиновый чехол-гармошка регулируемой рулевой колонки (чётко виден на автобусах!)
        n_c = 18
        bellow_rings = []
        y_b0 = y_start + (0.076 if is_bus_col else 0.092)
        for k in range(9):
            yy = y_b0 + k * 0.016
            rr = 0.065 if k % 2 == 0 else 0.051
            bellow_rings.append([Vector((rr * math.cos(2 * math.pi * j / n_c), yy,
                                         rr * math.sin(2 * math.pi * j / n_c))) for j in range(n_c)])
        _add_loft(bm, bellow_rings, closed_u=False, closed_v=True, cap_start=True, cap_end=True, mat_idx=1)

        # Нижняя массивная труба/пьедестал рулевой колонки, уходящая в пол
        n_p = 18
        ped_rings = []
        for yy, rr in [(y_b0 + 0.125, 0.056), (y_end, 0.062)]:
            ped_rings.append([Vector((rr * math.cos(2 * math.pi * j / n_p), yy,
                                      rr * math.sin(2 * math.pi * j / n_p))) for j in range(n_p)])
        _add_loft(bm, ped_rings, closed_u=False, closed_v=True, cap_start=True, cap_end=True, mat_idx=0)

        # Замок зажигания (на truck справа внизу блока колонки)
        if style == "truck":
            ig_pos = Vector((0.064, y_start + 0.055, -0.020))
            _add_beveled_box(bm, ig_pos, (0.022, 0.030, 0.030), bevel=0.006, segs=1, mat_idx=0)
            _add_beveled_box(bm, ig_pos + Vector((0.008, -0.010, 0.0)), (0.014, 0.016, 0.016), bevel=0.004, segs=1, mat_idx=4)
            _add_beveled_box(bm, ig_pos + Vector((0.012, -0.012, 0.0)), (0.004, 0.004, 0.010), bevel=0.0, mat_idx=2)

    return _finalize_mesh("SteeringColumn_Shroud_Ignition", bm, mat_list, col, col_root, smooth=True, edge_split_deg=44.0)


def _build_bmw_stalk(name, side, mats, col, pivot, has_rotary_wiper=False, has_bc_tip=False):
    """Построить аутентичный гранёный подрулевой рычаг BMW E39/E38 (левый BC или правый с кольцом дворников)."""
    # 0: trim_matte, 1: rubber, 2: button_cap, 3: icon_white
    mat_list = [mats["trim_matte"], mats["rubber"], mats["button_cap"], mats["icon_white"]]
    bm = bmesh.new()

    # Резиновый пыльник на выходе из колонки
    _add_beveled_box(bm, (side * 0.006, 0.0, 0.0), (0.018, 0.022, 0.022), bevel=0.005, segs=2, mat_idx=1)

    # Слегка приподнятый и изогнутый к водителю гранёный стержень BMW (кончик чётко выступает за обод!)
    length = 0.184
    pts = [
        (side * 0.008,  0.000, 0.000),
        (side * 0.065, -0.004, 0.015),
        (side * 0.128, -0.009, 0.030),
        (side * length, -0.014, 0.043),
    ]
    radii = [0.0068, 0.0062, 0.0078, 0.0102]
    scale_xy = [(0.95, 1.15), (0.90, 1.15), (0.95, 1.25), (1.00, 1.32)]
    _add_tube_spline(bm, pts, radii, n_seg=8, mat_idx=0, scale_xy=scale_xy)

    # Уширенная скошенная головка рычага BMW + пиктограммы
    head_p = Vector((side * (length - 0.015), -0.013, 0.040))
    ang_y = -side * 0.22
    _add_beveled_box(bm, head_p, (0.042, 0.016, 0.020), rot_euler=(0.0, ang_y, 0.0), bevel=0.0038, segs=1, mat_idx=0)
    _add_beveled_box(bm, head_p + Vector((0.0, -0.0082, 0.0035)), (0.016, 0.0008, 0.0018),
                     rot_euler=(0.0, ang_y, 0.0), bevel=0.0, mat_idx=3)
    _add_beveled_box(bm, head_p + Vector((0.0, -0.0082, -0.0035)), (0.012, 0.0008, 0.0018),
                     rot_euler=(0.0, ang_y, 0.0), bevel=0.0, mat_idx=3)

    if has_bc_tip:
        tip_p = Vector((side * (length + 0.008), -0.015, 0.045))
        _add_beveled_box(bm, tip_p, (0.011, 0.012, 0.014), rot_euler=(0.0, ang_y, 0.0), bevel=0.0028, segs=1, mat_idx=2)
        _add_beveled_box(bm, tip_p + Vector((0.0, -0.0062, 0.0)), (0.005, 0.0008, 0.0032),
                         rot_euler=(0.0, ang_y, 0.0), bevel=0.0, mat_idx=3)

    if has_rotary_wiper:
        mid_p = Vector((side * 0.112, -0.008, 0.026))
        _add_beveled_box(bm, mid_p, (0.014, 0.019, 0.022), rot_euler=(0.0, ang_y, 0.0), bevel=0.004, segs=1, mat_idx=2)
        for rz in (-0.005, 0.0, 0.005):
            _add_beveled_box(bm, mid_p + Vector((0.0, -0.0096, rz)), (0.009, 0.0012, 0.0015),
                             rot_euler=(0.0, ang_y, 0.0), bevel=0.0, mat_idx=3)

    return _finalize_mesh(name, bm, mat_list, col, pivot, smooth=True, edge_split_deg=38.0)


def _build_mb_kombischalter(name, mats, col, pivot, heavy=False):
    """Построить культовый левый Mercedes Kombischalter с поворотным барабаном дворников и торцевым омывателем."""
    # 0: trim_matte, 1: rubber, 2: button_cap (барабан), 3: icon_white, 4: chrome (кольцо-разделитель)
    mat_list = [mats["trim_matte"], mats["rubber"], mats["button_cap"], mats["icon_white"], mats["satin_alu"]]
    bm = bmesh.new()

    s = 1.36 if heavy else 1.06
    # Резиновый пыльник на левой стенке колонки
    _add_beveled_box(bm, (-0.006 * s, 0.0, 0.0), (0.020 * s, 0.024 * s, 0.024 * s), bevel=0.005 * s, segs=1, mat_idx=1)

    # 1. Основной цилиндрический стержень до поворотной муфты (приподнят для чёткой читаемости!)
    pts_shaft = [
        (-0.008 * s,  0.000,  0.000),
        (-0.052 * s, -0.004,  0.010 * s),
        (-0.098 * s, -0.008,  0.019 * s),
    ]
    _add_tube_spline(bm, pts_shaft, [0.0070 * s, 0.0066 * s, 0.0080 * s], n_seg=10, mat_idx=0)

    # 2. Поворотный барабан управления дворниками (0 / I / II / III) с рифлением!
    pts_barrel = [
        (-0.098 * s, -0.008,  0.019 * s),
        (-0.109 * s, -0.009,  0.021 * s),
        (-0.156 * s, -0.012,  0.030 * s),
        (-0.166 * s, -0.013,  0.032 * s),
    ]
    _add_tube_spline(bm, pts_barrel, [0.0082 * s, 0.0110 * s, 0.0114 * s, 0.0104 * s], n_seg=10, mat_idx=2)

    ang_y = 0.195
    mid_b = Vector((-0.130 * s, -0.010, 0.025 * s))
    for k, dz in enumerate((-0.0055 * s, 0.0, 0.0055 * s)):
        _add_beveled_box(bm, mid_b + Vector((0.0, -0.0114 * s, dz)), (0.024 * s, 0.0012, 0.0016 * s),
                         rot_euler=(0.0, ang_y, 0.0), bevel=0.0, mat_idx=3 if k == 1 else 0)
    _add_beveled_box(bm, Vector((-0.106 * s, -0.0200 * s, 0.020 * s)), (0.008 * s, 0.0010, 0.0024 * s),
                     rot_euler=(0.0, ang_y, 0.0), bevel=0.0, mat_idx=3)

    # 3. Торцевая нажимная кнопка омывателя стекла
    pts_cap = [
        (-0.166 * s, -0.013, 0.032 * s),
        (-0.178 * s, -0.014, 0.034 * s),
        (-0.185 * s, -0.015, 0.0355 * s),
    ]
    _add_tube_spline(bm, pts_cap, [0.0100 * s, 0.0094 * s, 0.0058 * s], n_seg=10, mat_idx=0)
    _add_beveled_box(bm, Vector((-0.172 * s, -0.0235 * s, 0.033 * s)), (0.007 * s, 0.0010, 0.0022 * s),
                     rot_euler=(0.0, ang_y, 0.0), bevel=0.0, mat_idx=3)

    return _finalize_mesh(name, bm, mat_list, col, pivot, smooth=True, edge_split_deg=38.0)


def _build_mb_tempomat(name, mats, col, pivot, has_lim_led=False):
    """Построить тонкий верхний левый рычажок круиз-контроля Mercedes Tempomat."""
    mat_list = [mats["trim_matte"], mats["rubber"], mats["icon_white"], mats["amber_led"]]
    bm = bmesh.new()

    _add_beveled_box(bm, (-0.004, 0.0, 0.0), (0.014, 0.016, 0.016), bevel=0.004, segs=2, mat_idx=1)
    pts = [
        (-0.005,  0.000, 0.000),
        (-0.052, -0.004, 0.020),
        (-0.102, -0.008, 0.042),
    ]
    _add_tube_spline(bm, pts, [0.0050, 0.0046, 0.0058], n_seg=10, mat_idx=0)
    # Характерный плоский прямоугольно-скошенный наконечник Tempomat
    tip = Vector((-0.105, -0.008, 0.043))
    ang_y = 0.38
    _add_beveled_box(bm, tip, (0.028, 0.011, 0.013), rot_euler=(0.0, ang_y, 0.0), bevel=0.0028, segs=2, mat_idx=0)
    _add_beveled_box(bm, tip + Vector((0.0, -0.0058, 0.0)), (0.014, 0.0008, 0.0018),
                     rot_euler=(0.0, ang_y, 0.0), bevel=0.0, mat_idx=2)
    if has_lim_led:
        # Индикаторный светодиод LIM на торце Tempomat W210 Mopf
        _add_beveled_box(bm, tip + Vector((-0.014, -0.001, 0.005)), (0.004, 0.004, 0.004),
                         rot_euler=(0.0, ang_y, 0.0), bevel=0.001, segs=1, mat_idx=3)
    return _finalize_mesh(name, bm, mat_list, col, pivot, smooth=True, edge_split_deg=38.0)


def _build_electric_tilt_stalk(name, mats, col, pivot):
    """Построить короткий нижний левый джойстик электрорегулировки колонки (BMW E38 / MB W140)."""
    mat_list = [mats["trim_matte"], mats["rubber"], mats["button_cap"]]
    bm = bmesh.new()
    _add_beveled_box(bm, (-0.004, 0.0, 0.0), (0.014, 0.016, 0.016), bevel=0.004, segs=1, mat_idx=1)
    pts = [(-0.004, 0.0, 0.0), (-0.062, -0.005, -0.015), (-0.095, -0.008, -0.023)]
    _add_tube_spline(bm, pts, [0.0052, 0.0048, 0.0078], n_seg=8, mat_idx=0)
    _add_beveled_box(bm, (-0.100, -0.009, -0.025), (0.018, 0.014, 0.014),
                     rot_euler=(0.0, -0.24, 0.0), bevel=0.0035, segs=1, mat_idx=2)
    return _finalize_mesh(name, bm, mat_list, col, pivot, smooth=True, edge_split_deg=38.0)


def _build_opel_stalk(name, side, mats, col, pivot, has_tip_buttons=True):
    """Построить фирменный овальный слегка изогнутый подрулевой рычаг Opel (Turn/Cruise или Wiper/MID)."""
    mat_list = [mats["trim_matte"], mats["rubber"], mats["button_cap"], mats["icon_white"]]
    bm = bmesh.new()

    _add_beveled_box(bm, (side * 0.005, 0.0, 0.0), (0.018, 0.022, 0.022), bevel=0.005, segs=1, mat_idx=1)
    length = 0.182
    pts = [
        (side * 0.006,  0.000, 0.000),
        (side * 0.062, -0.004, 0.015),
        (side * 0.124, -0.009, 0.029),
        (side * length, -0.014, 0.040),
    ]
    radii = [0.0064, 0.0058, 0.0086, 0.0105]
    scale_xy = [(0.9, 1.15), (0.85, 1.18), (0.78, 1.38), (0.76, 1.44)]
    _add_tube_spline(bm, pts, radii, n_seg=10, mat_idx=0, scale_xy=scale_xy)

    head_p = Vector((side * (length - 0.016), -0.013, 0.038))
    ang_y = -side * 0.21
    _add_beveled_box(bm, head_p + Vector((0.0, -0.0084, 0.002)), (0.018, 0.0008, 0.0018),
                     rot_euler=(0.0, ang_y, 0.0), bevel=0.0, mat_idx=3)
    _add_beveled_box(bm, head_p + Vector((0.0, -0.0084, -0.003)), (0.013, 0.0008, 0.0018),
                     rot_euler=(0.0, ang_y, 0.0), bevel=0.0, mat_idx=3)

    if has_tip_buttons:
        for dz in (0.0045, -0.0045):
            tp = Vector((side * (length + 0.005), -0.014, 0.040 + dz))
            _add_beveled_box(bm, tp, (0.009, 0.009, 0.0072), rot_euler=(0.0, ang_y, 0.0), bevel=0.0018, segs=1, mat_idx=2)

    return _finalize_mesh(name, bm, mat_list, col, pivot, smooth=True, edge_split_deg=38.0)


def _build_commercial_retarder_stalk(name, mats, col, pivot, is_bus=False,
                                     z_top_override=None, y_pull_override=None, x_len_override=None):
    """Построить массивный правый многоступенчатый рычаг ретардера / горного тормоза (Actros / Citaro / Setra)."""
    # 0: trim_matte, 1: rubber, 2: button_cap, 3: icon_white, 4: red_accent
    mat_list = [mats["trim_matte"], mats["rubber"], mats["button_cap"], mats["icon_white"], mats["red_accent"]]
    bm = bmesh.new()

    _add_beveled_box(bm, (0.008, 0.0, 0.0), (0.024, 0.028, 0.028), bevel=0.006, segs=1, mat_idx=1)
    # На автобусах (Citaro / Setra) приподнимаем и слегка выводим рукоятку к водителю, чтобы 5-ступенчатая лопатка не касалась консоли VDV!
    z_top = z_top_override if z_top_override is not None else (0.068 if is_bus else 0.042)
    x_end = x_len_override if x_len_override is not None else (0.242 if is_bus else 0.232)
    y_end = y_pull_override if y_pull_override is not None else -0.018
    ang_y = -math.atan2(z_top, x_end)
    pts = [
        (0.010,        0.000,        0.000),
        (x_end * 0.36, y_end * 0.35, z_top * 0.36),
        (x_end * 0.72, y_end * 0.70, z_top * 0.72),
        (x_end,        y_end,        z_top),
    ]
    _add_tube_spline(bm, pts, [0.0095, 0.0088, 0.0108, 0.0128], n_seg=10, mat_idx=0)

    # Широкая эргономичная лопатка-рукоятка ретардера (5 ступеней торможения 0..5!)
    pad = Vector((x_end - 0.002, y_end, z_top))
    _add_beveled_box(bm, pad, (0.072, 0.020, 0.030), rot_euler=(0.0, ang_y, 0.0), bevel=0.0055, segs=1, mat_idx=2)
    # Рельефные риски ступеней ретардера (0-1-2-3-4-5) + красный маркер горного тормоза
    for k in range(5):
        kx = pad.x - 0.022 + k * 0.0095
        _add_beveled_box(bm, (kx, pad.y - 0.0102, pad.z + 0.004), (0.0026, 0.0012, 0.010),
                         rot_euler=(0.0, ang_y, 0.0), bevel=0.0, mat_idx=3)
    # Красная вставка/индикатор Retarder на внешней кромке лопатки
    _add_beveled_box(bm, (pad.x + 0.026, pad.y - 0.0102, pad.z - 0.003), (0.012, 0.0014, 0.012),
                     rot_euler=(0.0, ang_y, 0.0), bevel=0.001, segs=1, mat_idx=4)

    return _finalize_mesh(name, bm, mat_list, col, pivot, smooth=True, edge_split_deg=36.0)


def build_stalks(spec, mats, col, col_root):
    """Создать артикулируемые пивоты Stalk_*_Pivot и все аутентичные подрулевые переключатели."""
    cfg = spec["stalk_config"]
    dish = spec["dish"]
    is_heavy = spec["column_style"] in ("truck", "bus")
    y_st = dish + (0.056 if not is_heavy else 0.072)
    x_mount = 0.054 if not is_heavy else 0.064
    pivots_created = []

    if cfg in ("bmw", "bmw_e38"):
        p_turn = _make_empty("Stalk_Turn_Pivot", col, col_root, location=(-x_mount, y_st, 0.006), size=0.02)
        _build_bmw_stalk("Stalk_Turn_BMW", -1, mats, col, p_turn, has_bc_tip=True)
        pivots_created.append("Stalk_Turn_Pivot")

        p_wiper = _make_empty("Stalk_Wiper_Pivot", col, col_root, location=(x_mount, y_st, 0.006), size=0.02)
        _build_bmw_stalk("Stalk_Wiper_BMW", 1, mats, col, p_wiper, has_rotary_wiper=True)
        pivots_created.append("Stalk_Wiper_Pivot")

        if cfg == "bmw_e38":
            p_tilt = _make_empty("Stalk_Tilt_Pivot", col, col_root, location=(-x_mount * 0.92, y_st + 0.028, -0.028), size=0.015)
            _build_electric_tilt_stalk("Stalk_Tilt_BMW_E38", mats, col, p_tilt)
            pivots_created.append("Stalk_Tilt_Pivot")

    elif cfg in ("mb_car", "mb_w140"):
        # АУТЕНТИЧНАЯ СХЕМА MERCEDES: ТОЛЬКО СЛЕВА (Kombischalter + верхний Tempomat), справа чисто!
        p_turn = _make_empty("Stalk_Turn_Pivot", col, col_root, location=(-x_mount, y_st, 0.000), size=0.02)
        _build_mb_kombischalter("Stalk_Kombischalter_MB", mats, col, p_turn, heavy=False)
        pivots_created.append("Stalk_Turn_Pivot")

        p_cruise = _make_empty("Stalk_Cruise_Pivot", col, col_root, location=(-x_mount * 0.85, y_st + 0.012, 0.032), size=0.018)
        _build_mb_tempomat("Stalk_Tempomat_MB", mats, col, p_cruise, has_lim_led=(spec["mfl_style"] == "mb_w210"))
        pivots_created.append("Stalk_Cruise_Pivot")

        if cfg == "mb_w140":
            p_tilt = _make_empty("Stalk_Tilt_Pivot", col, col_root, location=(-x_mount * 0.90, y_st + 0.030, -0.028), size=0.015)
            _build_electric_tilt_stalk("Stalk_Tilt_MB_W140", mats, col, p_tilt)
            pivots_created.append("Stalk_Tilt_Pivot")

    elif cfg in ("opel_mfl", "opel_basic"):
        has_btn = (cfg == "opel_mfl")
        p_turn = _make_empty("Stalk_Turn_Pivot", col, col_root, location=(-x_mount, y_st, 0.006), size=0.02)
        _build_opel_stalk("Stalk_Turn_Opel", -1, mats, col, p_turn, has_tip_buttons=has_btn)
        pivots_created.append("Stalk_Turn_Pivot")

        p_wiper = _make_empty("Stalk_Wiper_Pivot", col, col_root, location=(x_mount, y_st, 0.006), size=0.02)
        _build_opel_stalk("Stalk_Wiper_Opel", 1, mats, col, p_wiper, has_tip_buttons=has_btn)
        pivots_created.append("Stalk_Wiper_Pivot")

    elif cfg in ("mb_van", "sprinter_w901"):
        # Mercedes-Benz Sprinter W901/W903: левый коммерческий Kombischalter + верхний левый Tempomat!
        p_turn = _make_empty("Stalk_Turn_Pivot", col, col_root, location=(-x_mount * 1.06, y_st + 0.004, 0.002), size=0.022)
        _build_mb_kombischalter("Stalk_Kombischalter_Sprinter", mats, col, p_turn, heavy=True)
        pivots_created.append("Stalk_Turn_Pivot")

        if cfg == "sprinter_w901":
            p_cruise = _make_empty("Stalk_Cruise_Pivot", col, col_root, location=(-x_mount * 0.92, y_st + 0.014, 0.036), size=0.018)
            _build_mb_tempomat("Stalk_Tempomat_Sprinter", mats, col, p_cruise, has_lim_led=False)
            pivots_created.append("Stalk_Cruise_Pivot")

    elif cfg == "mb_commercial_retarder":
        # Actros MP1 / Citaro O530 / Setra S315NF: слева Kombischalter, справа массивный рычаг ретардера!
        p_turn = _make_empty("Stalk_Turn_Pivot", col, col_root, location=(-x_mount, y_st, 0.004), size=0.024)
        _build_mb_kombischalter("Stalk_Kombischalter_Commercial", mats, col, p_turn, heavy=True)
        pivots_created.append("Stalk_Turn_Pivot")

        p_ret = _make_empty("Stalk_Retarder_Pivot", col, col_root, location=(x_mount, y_st, 0.004), size=0.024)
        _build_commercial_retarder_stalk("Stalk_Retarder_Lever", mats, col, p_ret,
                                         is_bus=(spec["column_style"] == "bus"),
                                         z_top_override=spec.get("retarder_elev"),
                                         y_pull_override=spec.get("retarder_y_pull"),
                                         x_len_override=spec.get("retarder_x_len"))
        pivots_created.append("Stalk_Retarder_Pivot")

    return pivots_created


# ==============================================================================
# ГЛАВНЫЙ СБОРЩИК УЗЛА РУЛЕВОГО УПРАВЛЕНИЯ
# ==============================================================================
def build_steering_assembly(vid, col, parent=None, location=(0, 0, 0), rotation=(0, 0, 0)):
    """Собрать полный узел (SteeringColumn_Root + SteeringWheel_Pivot + Stalk_*_Pivot)."""
    spec = VEHICLE_SPECS[vid]
    mats = create_materials()

    col_root = _make_empty("SteeringColumn_Root", col, parent=parent, location=location, rotation=rotation, size=0.05)
    col_root["vehicle_id"] = vid
    col_root["target_pivot_name"] = spec["pivot_name"]
    col_root["factory_title"] = spec["title"]

    sw_piv = _make_empty("SteeringWheel_Pivot", col, parent=col_root, location=(0, 0, 0), rotation=(0, 0, 0), size=0.04)

    # Рулевое колесо (дети SteeringWheel_Pivot)
    build_sculpted_rim(spec, mats, col, sw_piv)
    build_sculpted_spokes_and_boss(spec, mats, col, sw_piv)
    _, emblem_anchor = build_sculpted_airbag(spec, mats, col, sw_piv)
    build_brand_emblem(spec, emblem_anchor, mats, col, sw_piv)
    build_buttons_and_horn_pads(spec, mats, col, sw_piv)

    # Колонка и подрулевые рычаги (дети стационарного SteeringColumn_Root)
    build_column_shroud_and_ignition(spec, mats, col, col_root)
    stalk_pivots = build_stalks(spec, mats, col, col_root)

    # Подсчёт треугольников всей сборки (с учётом модификаторов)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    all_objs = []
    def _walk(o):
        all_objs.append(o)
        for c in o.children:
            _walk(c)
    _walk(col_root)

    for o in all_objs:
        if o.type == 'MESH':
            eo = o.evaluated_get(depsgraph)
            me = eo.to_mesh()
            me.calc_loop_triangles()
            total_tris += len(me.loop_triangles)
            eo.to_mesh_clear()

    return col_root, sw_piv, stalk_pivots, total_tris


# ==============================================================================
# ОЧИСТКА СТАРОЙ ПРИМИТИВНОЙ КОЛОНКИ/РЫЧАГОВ В СЦЕНЕ AFTER (ТОЛЬКО В ПАМЯТИ!)
# ==============================================================================
def _remove_hierarchy(obj):
    for c in list(obj.children):
        _remove_hierarchy(c)
    bpy.data.objects.remove(obj, do_unlink=True)


def strip_old_column_and_stalk_islands(col_matrix_world, spec):
    """Удалить из Merged_*_Root только мелкие несвязные острова старых примитивных рычагов и кожуха."""
    inv_m = col_matrix_world.inverted()
    is_comm = spec["column_style"] in ("van", "sprinter_w901", "truck", "bus")
    # Строго ограниченный коридор рулевой колонки и рычагов (никогда не затрагивает шкалы приборки!)
    y_max = 0.56 if is_comm else 0.185
    x_lim = 0.28 if is_comm else 0.20
    z_min = -0.11 if not is_comm else -0.22
    z_max = 0.068 if not is_comm else 0.12
    max_island_span = 0.68 if is_comm else 0.28

    # Удалить отдельный SteeringWheel_Column (актуально для kastenwagen)
    for o in list(bpy.data.objects):
        nl = o.name.lower()
        if o.type == 'MESH' and ("steeringwheel_column" in nl or "steering_column" in nl or "steeringstalk" in nl):
            bpy.data.objects.remove(o, do_unlink=True)

    # Очистка мелких несвязных островов в объединённом меше кузова/интерьера
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or not o.name.startswith("Merged_"):
            continue
        if len(o.data.vertices) < 10:
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        visited = set()
        to_delete = []
        mw = o.matrix_world

        for v in bm.verts:
            if v.index in visited:
                continue
            # BFS по связному острову вершин
            comp = []
            stack = [v]
            visited.add(v.index)
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for e in cur.link_edges:
                    ov = e.other_vert(cur)
                    if ov.index not in visited:
                        visited.add(ov.index)
                        stack.append(ov)
            if len(comp) > 450:
                continue  # крупные части торпеды/кузова никогда не трогаем!

            # Преобразуем координаты острова в локальную СК рулевой колонки
            lpts = [inv_m @ (mw @ cv.co) for cv in comp]
            xs = [p.x for p in lpts]
            ys = [p.y for p in lpts]
            zs = [p.z for p in lpts]
            span_x = max(xs) - min(xs)
            span_y = max(ys) - min(ys)
            span_z = max(zs) - min(zs)
            if max(span_x, span_y, span_z) > max_island_span:
                continue

            # Проверяем, находится ли остров целиком в зоне старых подрулевых рычагов / кожуха
            cx = 0.5 * (min(xs) + max(xs))
            cy = 0.5 * (min(ys) + max(ys))
            cz = 0.5 * (min(zs) + max(zs))
            in_column_zone = (
                min(ys) > 0.015 and max(ys) < y_max
                and abs(cx) < x_lim
                and min(zs) > z_min and max(zs) < z_max
                and min(xs) > -x_lim - 0.05 and max(xs) < x_lim + 0.05
            )
            if in_column_zone:
                to_delete.extend(comp)

        if to_delete:
            bmesh.ops.delete(bm, geom=to_delete, context='VERTS')
            bm.to_mesh(o.data)
            o.data.update()
        bm.free()


def strip_old_cockpit_parts_for_upgrade(vid):
    """Удалить в памяти (НЕ на диске!) только старые примитивные блоки торпеды/кнопок перед монтажом апгрейда кокпита."""
    if vid == "kastenwagen":
        # Удалить отдельный NavScreen и 3 плоских серых короба старой торпеды из Merged___ROOT__
        for o in list(bpy.data.objects):
            if o.name in ("NavScreen", "Interior_NavBezel"):
                bpy.data.objects.remove(o, do_unlink=True)
        for o in list(bpy.data.objects):
            if o.type != 'MESH' or not o.name.startswith("Merged_"):
                continue
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.verts.ensure_lookup_table()
            visited = set()
            to_del = []
            mw = o.matrix_world
            for v in bm.verts:
                if v.index in visited:
                    continue
                comp, stack = [], [v]
                visited.add(v.index)
                while stack:
                    cur = stack.pop()
                    comp.append(cur)
                    for e in cur.link_edges:
                        ov = e.other_vert(cur)
                        if ov.index not in visited:
                            visited.add(ov.index)
                            stack.append(ov)
                if len(comp) > 220:
                    continue
                wpts = [mw @ cv.co for cv in comp]
                xs = [p.x for p in wpts]
                ys = [p.y for p in wpts]
                zs = [p.z for p in wpts]
                # Старые коробки Interior_Dash, Interior_InstrumentHood, Interior_NavBezel лежат строго в y=[1.46..1.96], z=[1.02..1.52]
                if min(ys) > 1.45 and max(ys) < 1.97 and min(zs) > 1.02 and max(zs) < 1.52 and min(xs) > -0.95 and max(xs) < 0.95:
                    to_del.extend(comp)
            if to_del:
                bmesh.ops.delete(bm, geom=to_del, context='VERTS')
                bm.to_mesh(o.data)
                o.data.update()
            bm.free()

    elif vid == "bus_citaro":
        # Удалить грубый оранжевый куб ручника слева и 6 грубых цветных кубов-кнопок справа (VDV_RightWing_Console оставляем!)
        for o in list(bpy.data.objects):
            if o.type != 'MESH' or not o.name.startswith("Merged_"):
                continue
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.verts.ensure_lookup_table()
            visited = set()
            to_del = []
            mw = o.matrix_world
            for v in bm.verts:
                if v.index in visited:
                    continue
                comp, stack = [], [v]
                visited.add(v.index)
                while stack:
                    cur = stack.pop()
                    comp.append(cur)
                    for e in cur.link_edges:
                        ov = e.other_vert(cur)
                        if ov.index not in visited:
                            visited.add(ov.index)
                            stack.append(ov)
                if len(comp) > 220:
                    continue
                wpts = [mw @ cv.co for cv in comp]
                xs, ys, zs = [p.x for p in wpts], [p.y for p in wpts], [p.z for p in wpts]
                max_sp = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
                # Левый оранжевый куб + шток ручника
                is_left_brake = (min(xs) > -1.14 and max(xs) < -0.98 and min(ys) > 4.94 and max(ys) < 5.14
                                 and min(zs) > 0.90 and max(zs) < 1.15 and max_sp < 0.24)
                # 6 правых грубых кубов дверей/АКПП на правом крыле VDV
                is_right_cubes = (min(xs) > -0.46 and max(xs) < -0.14 and min(ys) > 4.98 and max(ys) < 5.26
                                  and min(zs) > 1.09 and max(zs) < 1.24 and max_sp < 0.10)
                if is_left_brake or is_right_cubes:
                    to_del.extend(comp)
            if to_del:
                bmesh.ops.delete(bm, geom=to_del, context='VERTS')
                bm.to_mesh(o.data)
                o.data.update()
            bm.free()

    elif vid == "bus_setra":
        # Удалить грубый жёлтый куб ручника слева и 3 красных/синих куба + плоскую площадку справа
        for o in list(bpy.data.objects):
            if o.type != 'MESH' or not o.name.startswith("Merged_"):
                continue
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.verts.ensure_lookup_table()
            visited = set()
            to_del = []
            mw = o.matrix_world
            for v in bm.verts:
                if v.index in visited:
                    continue
                comp, stack = [], [v]
                visited.add(v.index)
                while stack:
                    cur = stack.pop()
                    comp.append(cur)
                    for e in cur.link_edges:
                        ov = e.other_vert(cur)
                        if ov.index not in visited:
                            visited.add(ov.index)
                            stack.append(ov)
                if len(comp) > 220:
                    continue
                wpts = [mw @ cv.co for cv in comp]
                xs, ys, zs = [p.x for p in wpts], [p.y for p in wpts], [p.z for p in wpts]
                max_sp = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
                is_left_brake = (min(xs) > -1.12 and max(xs) < -0.96 and min(ys) > 4.88 and max(ys) < 5.06
                                 and min(zs) > 1.02 and max(zs) < 1.24 and max_sp < 0.22)
                is_right_sw = (min(xs) > -0.34 and max(xs) < -0.04 and min(ys) > 5.02 and max(ys) < 5.38
                               and min(zs) > 1.09 and max(zs) < 1.20 and max_sp < 0.18)
                if is_left_brake or is_right_sw:
                    to_del.extend(comp)
            if to_del:
                bmesh.ops.delete(bm, geom=to_del, context='VERTS')
                bm.to_mesh(o.data)
                o.data.update()
            bm.free()


def mount_cockpit_upgrade_if_any(vid, spec):
    """Смонтировать апгрейд торпеды/кокпита в сцену AFTER (Sprinter W901 / Citaro VDV / Setra S315NF)."""
    upg = spec.get("cockpit_upgrade")
    if not upg:
        return 0
    if OUT_DIR not in sys.path:
        sys.path.insert(0, OUT_DIR)
    strip_old_cockpit_parts_for_upgrade(vid)
    if upg == "sprinter":
        import build_sprinter_cockpit
        root = build_sprinter_cockpit.build_sprinter_w901_cockpit(bpy.context.scene.collection)
    elif upg == "citaro":
        import build_bus_cockpits
        root = build_bus_cockpits.build_citaro_vdv_cockpit_upgrade(bpy.context.scene.collection)
    elif upg == "setra":
        import build_bus_cockpits
        root = build_bus_cockpits.build_setra_s315_cockpit_upgrade(bpy.context.scene.collection)
    else:
        return 0

    depsgraph = bpy.context.evaluated_depsgraph_get()
    upg_tris = 0
    def _walk(o):
        nonlocal upg_tris
        if o.type == 'MESH':
            eo = o.evaluated_get(depsgraph)
            me = eo.to_mesh()
            me.calc_loop_triangles()
            upg_tris += len(me.loop_triangles)
            eo.to_mesh_clear()
        for c in o.children:
            _walk(c)
    _walk(root)
    return upg_tris


# ==============================================================================
# СТУДИЙНАЯ КОКПИТ-КАМЕРА И ОСВЕЩЕНИЕ (ИДЕНТИЧНЫ ДЛЯ BEFORE И AFTER!)
# ==============================================================================
def setup_render_and_cockpit_rig(mount_loc, mount_rot_euler, spec):
    """Настроить быстрый EEVEE, единую камеру водителя и 3-точечный свет в кокпите."""
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 16
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'

    # Цветокоррекция AgX / Filmic
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        try:
            scene.view_settings.view_transform = 'Filmic'
        except Exception:
            pass
    scene.view_settings.exposure = -0.20

    # Мягкий дневной фон мира через лобовое стекло (сбалансированная экспозиция без пересвета!)
    if scene.world is None:
        scene.world = bpy.data.worlds.new("CockpitWorld")
    wnt = scene.world.node_tree
    if wnt:
        bg = wnt.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (0.36, 0.42, 0.50, 1.0)
            bg.inputs["Strength"].default_value = 0.28

    # Вычислить базис рулевой колонки в мировых координатах
    rot_m = mount_rot_euler.to_matrix()
    ax_x = rot_m @ Vector((1, 0, 0))   # вправо
    ax_y = rot_m @ Vector((0, 1, 0))   # вперёд вдоль вала в торпеду
    ax_z = rot_m @ Vector((0, 0, 1))   # вверх в плоскости обода

    # Позиция камеры: строго со стороны водителя (-ax_y), чуть выше оси вала (+ax_z),
    # чтобы ВЕСЬ обод (от 12 до 6 часов), ОБА подрулевых рычага с кончиками, замок зажигания
    # и приборная панель были полностью в кадре!
    dist = spec["cam_dist"] * 1.18
    elev = math.radians(spec["cam_elev_deg"])
    cam_dir = (-ax_y * math.cos(elev) + ax_z * math.sin(elev)).normalized()
    cam_pos = mount_loc + cam_dir * dist + ax_x * spec.get("cam_shift_x", 0.008)
    target = (mount_loc + ax_y * 0.025 + ax_x * spec.get("target_shift_x", 0.0)
              + ax_z * spec.get("target_shift_z", 0.012)
              + Vector((0.0, 0.0, spec.get("target_world_dz", 0.0))))

    cam_data = bpy.data.cameras.new("CockpitCam")
    cam_data.lens = spec.get("cam_lens", 30.5)
    cam_data.clip_start = 0.04
    cam_data.clip_end = 100.0
    cam_obj = bpy.data.objects.new("CockpitCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = cam_pos
    direction = (target - cam_pos).normalized()
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj

    # Сбалансированный студийный свет кокпита: богатый чёрный тон кожи + чёткие блики на хроме и дереве!
    def _add_area(name, loc, aim, energy, size, color):
        ld = bpy.data.lights.new(name=name, type='AREA')
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (aim - loc).normalized().to_track_quat('-Z', 'Y').to_euler()
        return lo

    # 1. Ключевой направленный свет со стороны лобового стекла (выявляет хром, дерево и рельеф кожи!)
    _add_area(
        "CockpitKeyLight",
        mount_loc + ax_z * 0.38 - ax_x * 0.26 - ax_y * 0.22,
        mount_loc + ax_y * 0.04,
        energy=5.5, size=0.45, color=(1.0, 0.96, 0.90),
    )
    # 2. Мягкий заполняющий свет со стороны плеча водителя
    _add_area(
        "CockpitFillLight",
        cam_pos + ax_x * 0.28 + ax_z * 0.14,
        mount_loc + ax_y * 0.05,
        energy=2.6, size=0.60, color=(0.88, 0.94, 1.0),
    )
    # 3. Контурный контровой свет от бокового окна (подчёркивает левые рычаги и форму обода!)
    _add_area(
        "CockpitRimLight",
        mount_loc - ax_x * 0.36 + ax_z * 0.18 + ax_y * 0.04,
        mount_loc + ax_y * 0.06,
        energy=3.0, size=0.35, color=(0.94, 0.97, 1.0),
    )
    # 4. Акцент на зону замка зажигания и правого рычага
    _add_area(
        "CockpitDashLight",
        mount_loc + ax_x * 0.30 - ax_z * 0.06 - ax_y * 0.18,
        mount_loc + ax_y * 0.10,
        energy=1.7, size=0.30, color=(1.0, 0.96, 0.90),
    )
    return cam_obj


# ==============================================================================
# СКЛЕЙКА BEFORE | AFTER (1920x540) С ЧЁТКИМИ ПОДПИСЯМИ ЧЕРЕЗ SYSTEM PYTHON + PIL
# ==============================================================================
def stitch_before_after(before_png, after_png, out_png, spec, tris, stalk_pivots):
    piv_str = "SteeringWheel_Pivot + " + " + ".join(stalk_pivots)
    stitch_script = os.path.join(OUT_DIR, "stitch_compare.py")
    subprocess.run([
        "/usr/bin/python3", stitch_script,
        before_png, after_png, out_png,
        spec["before_title"], spec["title"], str(tris), piv_str,
    ], check=True)


# ==============================================================================
# ОБРАБОТКА ОДНОГО АВТОМОБИЛЯ: BEFORE -> ЗАМЕНА -> AFTER -> .BLEND -> COMPARE PNG
# ==============================================================================
def process_vehicle(vid):
    spec = VEHICLE_SPECS[vid]
    glb_path = os.path.join(GLB_DIR, f"{vid}_lod0.glb")
    os.makedirs(RENDER_TMP_DIR, exist_ok=True)
    os.makedirs(COMPARE_DIR, exist_ok=True)

    # 1. Импорт исходного GLB (только в память!)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    bpy.context.view_layer.update()

    old_piv = bpy.data.objects.get(spec["pivot_name"])
    if old_piv is None:
        raise RuntimeError(f"[{vid}] Не найден пивот {spec['pivot_name']} в {glb_path}")

    mw = old_piv.matrix_world.copy()
    mount_loc, rot_q, _ = mw.decompose()
    mount_euler = rot_q.to_euler('XYZ')
    if spec["mount_euler_x_override"] is not None:
        mount_euler = Euler((math.radians(spec["mount_euler_x_override"]), 0.0, 0.0), 'XYZ')
    mount_mat = Matrix.Translation(mount_loc) @ mount_euler.to_matrix().to_4x4()

    # 2. Настройка единой камеры и освещения
    setup_render_and_cockpit_rig(mount_loc, mount_euler, spec)

    # 3. Рендер BEFORE
    before_png = os.path.join(RENDER_TMP_DIR, f"before_{vid}.png")
    bpy.context.scene.render.filepath = before_png
    bpy.ops.render.render(write_still=True)

    # 4. Удаление старого руля и старых примитивных рычагов/кожуха в памяти
    old_parent_name = old_piv.parent.name if old_piv.parent else ""
    _remove_hierarchy(old_piv)
    strip_old_column_and_stalk_islands(mount_mat, spec)

    # 5. Монтаж новой заводской сборки руля + колонки + подрулевых рычагов (+ апгрейд кокпита при наличии)
    col_root, sw_piv, stalk_pivots, tris = build_steering_assembly(
        vid, bpy.context.scene.collection, parent=None,
        location=mount_loc, rotation=tuple(mount_euler)
    )
    cockpit_tris = mount_cockpit_upgrade_if_any(vid, spec)
    bpy.context.view_layer.update()

    # 6. Рендер AFTER с ТОЙ ЖЕ самой камеры и освещения!
    after_png = os.path.join(RENDER_TMP_DIR, f"after_{vid}.png")
    bpy.context.scene.render.filepath = after_png
    bpy.ops.render.render(write_still=True)

    # 7. Склейка BEFORE | AFTER
    compare_png = os.path.join(COMPARE_DIR, f"compare_{vid}.png")
    stitch_before_after(before_png, after_png, compare_png, spec, tris, stalk_pivots)

    # 8. Сохранение чистой переиспользуемой сборки `<id>_wheel_assembly.blend`
    bpy.ops.wm.read_factory_settings(use_empty=True)
    asm_col = bpy.data.collections.new(f"SteeringAssembly_{vid}")
    bpy.context.scene.collection.children.link(asm_col)
    c_root, _, s_pivs, asm_tris = build_steering_assembly(
        vid, asm_col, parent=None,
        location=tuple(mount_loc), rotation=tuple(mount_euler)
    )
    c_root["mount_location"] = [round(v, 5) for v in mount_loc]
    c_root["mount_euler_deg"] = [round(math.degrees(v), 3) for v in mount_euler]
    c_root["parent_hint"] = old_parent_name
    blend_path = os.path.join(OUT_DIR, f"{vid}_wheel_assembly.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    info = {
        "id": vid,
        "title": spec["title"],
        "target_pivot_name": spec["pivot_name"],
        "mount_location": [round(v, 4) for v in mount_loc],
        "mount_euler_deg": [round(math.degrees(v), 2) for v in mount_euler],
        "tris": asm_tris,
        "cockpit_upgrade_tris": cockpit_tris,
        "pivots": ["SteeringColumn_Root", "SteeringWheel_Pivot"] + s_pivs,
        "blend_path": blend_path,
        "compare_png": compare_png,
    }
    print(f"DONE [{vid:12s}] tris={asm_tris:4d} pivots={info['pivots']} -> {compare_png}")
    return info


def main():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []

    parser = argparse.ArgumentParser()
    parser.add_argument("--vehicles", nargs="+", default=None)
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args(argv)

    if args.all or not args.vehicles:
        targets = list(VEHICLE_SPECS.keys())
    else:
        targets = args.vehicles

    summary_path = os.path.join(OUT_DIR, "build_summary.json")
    summary = {}
    if os.path.exists(summary_path):
        try:
            with open(summary_path, "r", encoding="utf-8") as f:
                summary = json.load(f)
        except Exception:
            summary = {}

    for vid in targets:
        if vid not in VEHICLE_SPECS:
            print(f"UNKNOWN VEHICLE: {vid}")
            continue
        summary[vid] = process_vehicle(vid)

    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"Summary saved to {summary_path}")


if __name__ == "__main__":
    main()
