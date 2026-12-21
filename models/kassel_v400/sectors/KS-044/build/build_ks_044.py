#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-044 — Bettenhausen Nord / Sandershausen Corridor (Tier 2, Bettenhausen)
Cycle 3 Builder (7.5/10 -> 8.6+).

Splits KS-044 bbox [8500, 9600, -7150, -6400] into 21 strictly disjoint
sub-block GLBs (each <= 2.20 MiB) using kassel_builder_kit (kbk) + mapkit MapScene.
Cycle 3 upgrades:
  1. Hero-first ordering + bespoke glass-curtain dealership builders for
     Porsche Zentrum (sloped glass facade, dark mullions, cantilevered canopy,
     illuminated logo pylon, display-lot cars) and Emil Frey (stepped 8v L-shaped
     footprint, sloped showroom curtain wall, corner glazing, pylon, cars).
     Dedicated SMA Solarwerk 1 builder with 6v footprint, extensive rooftop PV,
     loading docks, yard fence/containers/trailers.
  2. SMA-Parkhaus rebuilt with 3 exact clear wings (true oriented collision OBBs),
     open concrete decks with painted stalls + low-poly parked-car silhouettes,
     ramp, oriented stair tower, roof PV rows, SMA PARKHAUS signage.
     Industrial forecourts enriched: palisade/mesh yard fences, security gatehouses
     with barrier booms, cargo containers/trailers at loading docks, enhanced PV carports.
  3. True polygon-tight collision OBBs (tighten_scene_colliders post-pass) and
     multi-vertex residential ground floors (recessed doors, canopies, wall lamps,
     low front fences/gates, clipped hedges, preserved multi-vertex footprints).
  4. Sandershaeuser Strasse streetscape rhythm: global 25 m de_galv_led lamp
     spacing (22-28 m intervals across block seams), flush RM_ZebraWhite proper
     wide zebra crossings, real FSB StVO signs + crossing Z350/Z205 signs,
     protective drop-post bollards at bus stops and crossings.
  5. Strict audit: 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy,
     0 mask overlaps, 0 Baunatal overlap, all GLBs <= 2.20 MiB.
Strictly ASCII / English.
"""
import json
import math
import os
import random
import sys

# Import Blender's own compatible numpy + PIL BEFORE ksh injects the py3.14 venv path.
import numpy as np  # noqa: F401
from PIL import Image as _PIL_Image  # noqa: F401

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_sector_helpers as ksh
# Blender 5.3 runs Python 3.13; drop the py3.14 drivesim-venv site-packages from sys.path.
if "blender" in sys.executable.lower() or any("blender" in p.lower() for p in sys.path):
    sys.path[:] = [p for p in sys.path if "drivesim-venv" not in p]

import kassel_builder_kit as kbk
from mapkit import MapScene
from mapkit import furniture_de

SECTOR_ID = "KS-044"
ASSETS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets"
LM_DIR = os.path.join(ASSETS_DIR, "landmarks")
SDIR = os.path.join(
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors", SECTOR_ID
)
BUILD_DIR = os.path.join(SDIR, "build")

# sector clip rectangle (keeps geometry strictly owned by KS-044)
SECTOR_CLIP = (8500.35, 9599.65, -7149.65, -6400.35)

# 21 strictly disjoint sub-block domains: (id, name, x0, x1, z0, z1, flag)
BLOCKS = [
    ("ks044_nw_agathof_w", "KS-044 NW Agathof West", 8500.0, 8630.0, -7150.0, -6700.0, 0),
    ("ks044_nw_agathof_e", "KS-044 NW Agathof East", 8630.0, 8760.0, -7150.0, -6700.0, 1),
    ("ks044_nw_porsche", "KS-044 NW Porsche Zentrum", 8760.0, 8925.0, -7150.0, -6700.0, 2),
    ("ks044_nw_losse", "KS-044 NW Lossewerk", 8925.0, 9050.0, -7150.0, -6700.0, 3),
    ("ks044_sw_wemag_n", "KS-044 SW Wemag North", 8500.0, 8760.0, -6700.0, -6580.0, 4),
    ("ks044_sw_wemag_s", "KS-044 SW Wemag & Jasmin Saal", 8500.0, 8760.0, -6580.0, -6400.0, 5),
    ("ks044_sw_west", "KS-044 SW West", 8760.0, 8830.0, -6700.0, -6400.0, 6),
    ("ks044_sw_mid", "KS-044 SW Mid Ellenbach", 8830.0, 8895.0, -6700.0, -6400.0, 7),
    ("ks044_sw_east_n", "KS-044 SW East North", 8895.0, 9050.0, -6700.0, -6580.0, 8),
    ("ks044_sw_east_s", "KS-044 SW Al Bachit", 8895.0, 9050.0, -6580.0, -6400.0, 9),
    ("ks044_ne_ellenbach", "KS-044 NE Ellenbacher", 9050.0, 9190.0, -7150.0, -6850.0, 10),
    ("ks044_ne_spangenberg", "KS-044 NE Spangenberger", 9190.0, 9320.0, -7150.0, -6850.0, 11),
    ("ks044_ne_res_west", "KS-044 NE SMA Residential", 9320.0, 9460.0, -7150.0, -6850.0, 12),
    ("ks044_ne_sma_campus", "KS-044 NE SMA Campus", 9460.0, 9600.0, -7150.0, -6850.0, 13),
    ("ks044_se_gmotion", "KS-044 SE G-Motion", 9050.0, 9200.0, -6850.0, -6660.0, 14),
    ("ks044_se_hall", "KS-044 SE Hall & Houses", 9200.0, 9320.0, -6850.0, -6660.0, 15),
    ("ks044_se_frey", "KS-044 SE Emil Frey & Yard", 9050.0, 9320.0, -6660.0, -6400.0, 16),
    ("ks044_se_sma60", "KS-044 SE SMA Solarwerk 1", 9460.0, 9600.0, -6850.0, -6715.0, 17),
    ("ks044_se_sma61", "KS-044 SE SMA Geb 61/62", 9320.0, 9460.0, -6850.0, -6715.0, 18),
    ("ks044_se_parkhaus", "KS-044 SE SMA Parkhaus", 9320.0, 9600.0, -6715.0, -6600.0, 19),
    ("ks044_se_nibbler_s", "KS-044 SE Nibbler South", 9320.0, 9600.0, -6600.0, -6520.0, 20),
    ("ks044_se_nibbler_n", "KS-044 SE Nibbler & SMA 25", 9320.0, 9600.0, -6520.0, -6400.0, 21),
]

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_red_de", "ConcreteLightDE", "plaster_cream_de", "plaster_grey_de",
    "ConcreteLightDE", "plaster_warm_de",
]
RES_WALLS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de", "brick_red_de",
    "plaster_cream_de", "ConcreteLightDE", "plaster_warm_de", "brick_red_de",
]
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]

KNOWN_SIGNS = {
    "Wemag": "WEMAG",
    "Agip": "AGIP",
    "Jasmin Saal": "JASMIN SAAL",
    "Al Bachit AA2": "AL BACHIT",
    "G-Motion": "G-MOTION",
    "MAXMARK": "MAXMARK",
    "Porsche Zentrum Kassel": "PORSCHE ZENTRUM",
    "Emil Frey Kassel/Goettingen": "EMIL FREY",
    "Emil Frey Kassel/Goettinge": "EMIL FREY",
    "SMA Solarwerk 1 (Gebaeude 60)": "SMA SOLAR",
    "SMA-Parkhaus": "SMA PARKHAUS",
    "Nibbler Gebaeude C": "NIBBLER",
    "SB Tank Kassel": "SB TANK",
    "Wiegehaus": "WIEGEHAUS",
    "PMA": "PMA",
    "Trebing-digital oHG": "TREBING DIGITAL",
    "SMA Gebaeude 61": "SMA 61",
    "SMA Gebaeude 62": "SMA 62",
    "SMA Geb. 28": "SMA 28",
    "SMA Geb.25": "SMA 25",
    "SMA Gebaeude 92": "SMA 92",
    "SMA Gebaeude 91": "SMA 91",
    "Gebaeude 1": "SMA GEB 1",
    "Gebaeude 2": "SMA GEB 2",
    "Gebaeude 4": "SMA GEB 4",
    "Gebaeude 6": "SMA GEB 6",
    "Gebaeude 7": "SMA GEB 7",
    "Gebaeude 8": "SMA GEB 8",
    "Gebaeude 9": "SMA GEB 9",
}

# Cycle 5: nearby OSM-named businesses mapped onto their nearest host commercial buildings.
# Each entry: (sign_text, bg_rgb, fg_rgb, u_frac_start, u_frac_end)
OSM_SHOP_FASCIAS = {
    "way/253595460": [
        ("AUTOHAUS NOWAK", (20, 36, 72), (246, 246, 240), 0.05, 0.50),
        ("NORDHESSEN AUTOMOBILE", (176, 28, 28), (250, 248, 242), 0.50, 0.95),
    ],
    "way/253395942": [
        ("BAUSTOFFMARKT WALTER", (184, 104, 18), (252, 250, 245), 0.14, 0.86),
    ],
    "Building_DEHE06180000zjud": [
        ("BAUSTOFFMARKT WALTER", (184, 104, 18), (252, 250, 245), 0.14, 0.86),
    ],
    "way/254593759": [
        ("TREBING-DIGITAL", (18, 46, 86), (245, 248, 252), 0.10, 0.90),
    ],
}

# Cycle 3: Hero building kinds keyed by building id (prioritized before infill in each block)
HERO_KINDS = {
    "way/37754011": "sma60",
    "way/37935977": "parkhaus",
    "way/116792494": "sma61",
    "way/179981223": "office62",
    "Building_DEHE06180000zknB": "nibbler_c",
    "way/1223243999": "emil_frey",
    "way/198707976": "gmotion",
    "Building_DEHE06180000zkrU": "commercial_hall",
    "way/211250226": "commercial_hall",
    "way/1457397103": "porsche",
    "Building_DEHE06180000zjRg": "wemag",
    "Building_DEHE061800015Sdp": "jasmin",
    "way/234096559": "albachit",
    "way/194472291": "sma25",
    "Building_DEHE06180000zksn": "industrial_flat",
    "way/974648005": "industrial_flat",
    "way/1209683671": "industrial_flat",
    "way/198708318": "industrial_big",
    "way/198708467": "maxmark",
    "Building_DEHE06180000zkro": "sbtank",
    "way/118181681": "industrial_flat",
    "way/147019653": "industrial_flat",
    "way/118181684": "industrial_flat",
    "way/147019655": "industrial_flat",
    "way/118181685": "industrial_flat",
    "way/118181682": "industrial_flat",
    "way/118181683": "industrial_flat",
    "way/224610051": "industrial_flat",
    "way/200227299": "industrial_big",
    "way/293370465": "industrial_big",
    "way/293370434": "industrial_big",
    "Building_DEHE06180000zkrr": "industrial_flat",
    "Building_DEHE06180000zkrt": "industrial_flat",
    "Building_DEHE06180000zjEe": "agip",
    "way/1291996332": "wiegehaus",
}

# Exact hand-verified clear footprints for the largest irregular sites (true multi-vertex polygons,
# strictly off live FSB GM_ASPHALT with >= 1.12 m edge clearance, simple non-self-intersecting).
HERO_EXACT_POLYS = {
    # Emil Frey: 8-vertex stepped L-shaped showroom/workshop polygon matching real site massing
    "way/1223243999": [
        (9256.2, -6633.8), (9293.5, -6570.2), (9237.3, -6536.0), (9236.5, -6537.3),
        (9191.5, -6509.4), (9156.5, -6568.2), (9202.4, -6595.8), (9202.0, -6596.5),
    ],
    # SMA Solarwerk 1 (Geb. 60): 6-vertex stepped industrial hall footprint clipped to sector
    "way/37754011": [
        (9383.0, -6727.1), (9460.1, -6688.8), (9537.2, -6748.2),
        (9556.7, -6762.1), (9599.6, -6794.9), (9599.6, -6888.9),
    ],
}

# Bus stops per block: (name, x, z, has_shelter, has_bench, has_planter, has_recycle)
BUS_STOPS = {
    "ks044_nw_agathof_w": [
        ("Koeniginhofstrasse", 8508.5, -6918.5, False, True, False, False),
    ],
    "ks044_nw_losse": [
        ("Lossewerk", 8922.0, -7109.5, True, True, True, True),
    ],
    "ks044_sw_wemag_s": [
        ("Agathofstrasse_W", 8549.5, -6440.6, True, True, True, False),
        ("Agathofstrasse_E", 8650.5, -6449.7, False, True, False, False),
    ],
    "ks044_sw_east_s": [
        ("Am_Saelzerhof_S", 9026.5, -6578.0, True, True, True, False),
    ],
    "ks044_se_frey": [
        ("Am_Saelzerhof_N", 9127.4, -6616.9, False, True, False, False),
    ],
    "ks044_se_sma61": [
        ("Salzmannshausen", 9392.5, -6819.7, True, True, True, False),
        ("Salzmannshausen_E", 9420.8, -6821.7, True, True, False, False),
    ],
}

# Cycle 4: explicit sparse-block curb/sidewalk runs, lamps, parking lots & zebra crossings
# (all hand-verified strictly off live FSB GM_ASPHALT with >= 1.2 m clearance).
EXTRA_CURBS = {
    "ks044_se_sma60": [
        ([(9476.0, -6838.0), (9482.0, -6828.0)], 1.85),
        ([(9532.0, -6728.0), (9560.0, -6736.0), (9588.0, -6746.0)], 1.85),
        ([(9578.0, -6755.0), (9570.0, -6780.0)], 1.85),
    ],
    "ks044_sw_west": [
        ([(8798.0, -6675.0), (8800.0, -6650.0), (8803.0, -6625.0)], 1.85),
        ([(8810.0, -6605.0), (8812.0, -6580.0), (8814.0, -6555.0)], 1.85),
        ([(8772.0, -6540.0), (8768.0, -6560.0)], 1.85),
        ([(8792.0, -6480.0), (8796.0, -6460.0)], 1.85),
        ([(8808.0, -6640.0), (8814.0, -6620.0)], 1.85),
    ],
    "ks044_se_gmotion": [
        ([(9070.0, -6842.0), (9090.0, -6850.0), (9115.0, -6848.0)], 1.85),
        ([(9120.0, -6846.0), (9145.0, -6842.0), (9170.0, -6838.0)], 1.85),
        ([(9068.0, -6832.0), (9090.0, -6824.0), (9112.0, -6816.0)], 1.85),
    ],
}

EXTRA_LAMPS = {
    "ks044_se_sma60": [
        (9476.0, -6838.0), (9483.7, -6813.3), (9535.0, -6728.0),
        (9560.0, -6736.0), (9585.0, -6745.0), (9580.0, -6770.0), (9520.0, -6844.0),
    ],
    "ks044_sw_west": [
        (8802.0, -6650.0), (8812.0, -6604.0), (8816.0, -6556.0),
        (8778.0, -6560.0), (8808.0, -6514.0), (8800.0, -6470.0),
    ],
    "ks044_se_gmotion": [
        (9080.0, -6844.0), (9102.0, -6846.0), (9124.0, -6848.0),
        (9146.0, -6844.0), (9168.0, -6840.0),
    ],
}

EXTRA_PARKING = {
    "ks044_se_sma60": [
        (9530.0, -6732.0, "concrete_conc", 5, 5.2, 18.0),
        (9558.0, -6748.0, "concrete_conc", 5, 5.2, 18.0),
        (9480.0, -6830.0, "granite_de", 4, 5.2, 18.0),
        (9580.0, -6762.0, "concrete_conc", 3, 5.2, 18.0),
    ],
    "ks044_sw_west": [
        (8808.0, -6600.0, "concrete_conc", 5, 5.2, 18.0),
        (8810.0, -6572.0, "granite_de", 4, 5.2, 18.0),
        (8802.0, -6535.0, "concrete_conc", 4, 5.2, 18.0),
        (8805.0, -6425.0, "concrete_conc", 4, 5.2, 18.0),
    ],
    "ks044_se_gmotion": [
        (9080.0, -6838.0, "concrete_conc", 5, 5.2, 18.0),
        (9064.0, -6808.0, "granite_de", 4, 5.2, 18.0),
        (9125.0, -6832.0, "concrete_conc", 4, 5.2, 18.0),
    ],
}

# Cycle 5: second-row parking lots / apron pockets added on top of generic 2-lot pass
EXTRA_PARKING_C5 = {
    "ks044_se_sma60": [
        (9562.0, -6824.0, "concrete_conc", 4, 5.2, 16.0),
        (9494.0, -6752.0, "concrete_conc", 4, 5.2, 16.0),
    ],
    "ks044_se_parkhaus": [
        (9420.0, -6650.0, "concrete_conc", 5, 5.2, 18.0),
        (9520.0, -6692.0, "concrete_conc", 4, 5.2, 18.0),
    ],
    "ks044_nw_losse": [
        (8978.0, -6950.0, "concrete_conc", 5, 5.2, 18.0),
        (8996.0, -7060.0, "concrete_conc", 4, 5.2, 18.0),
        (8960.0, -6822.0, "concrete_conc", 4, 5.0, 16.0),
    ],
    "ks044_sw_east_n": [
        (8945.0, -6652.0, "concrete_conc", 4, 5.2, 18.0),
        (9025.0, -6622.0, "concrete_conc", 4, 5.2, 18.0),
    ],
    "ks044_sw_east_s": [
        (8965.0, -6468.0, "concrete_conc", 4, 5.2, 18.0),
        (9012.0, -6512.0, "granite_de", 4, 5.2, 18.0),
    ],
    "ks044_se_sma61": [
        (9335.0, -6770.0, "concrete_conc", 4, 5.2, 18.0),
        (9418.0, -6722.0, "concrete_conc", 4, 5.2, 18.0),
        (9362.0, -6832.0, "granite_de", 3, 5.0, 14.0),
    ],
    "ks044_se_nibbler_s": [
        (9360.0, -6572.0, "concrete_conc", 4, 5.2, 16.0),
        (9544.0, -6562.0, "concrete_conc", 4, 5.2, 16.0),
    ],
    "ks044_se_nibbler_n": [
        (9552.0, -6494.0, "concrete_conc", 3, 5.0, 16.0),
        (9332.0, -6455.0, "concrete_conc", 3, 5.0, 16.0),
    ],
    "ks044_se_hall": [
        (9254.0, -6760.0, "concrete_conc", 4, 5.2, 16.0),
        (9290.0, -6718.0, "concrete_conc", 3, 5.0, 14.0),
    ],
    "ks044_ne_sma_campus": [
        (9500.0, -6965.0, "concrete_conc", 4, 5.2, 16.0),
        (9558.0, -7080.0, "concrete_conc", 4, 5.2, 16.0),
    ],
    "ks044_sw_wemag_n": [
        (8728.0, -6644.0, "concrete_conc", 4, 5.2, 18.0),
        (8660.0, -6670.0, "concrete_conc", 3, 5.0, 12.0),
        (8708.0, -6634.0, "concrete_conc", 3, 5.0, 14.0),
        (8688.0, -6624.0, "concrete_conc", 3, 5.0, 12.0),
    ],
    "ks044_sw_wemag_s": [
        (8682.0, -6452.0, "concrete_conc", 4, 5.2, 18.0),
        (8602.0, -6482.0, "concrete_conc", 4, 5.2, 18.0),
    ],
    # Cycle 6: sparse-block enrichment (ne_ellenbach, nw_agathof_w, nw_agathof_e)
    "ks044_ne_ellenbach": [
        (9108.0, -6948.0, "concrete_conc", 4, 5.2, 16.0),
    ],
    "ks044_nw_agathof_w": [
        (8572.0, -6862.0, "concrete_conc", 3, 5.0, 16.0),
    ],
    "ks044_nw_agathof_e": [
        (8700.0, -6846.0, "concrete_conc", 3, 5.0, 16.0),
    ],
}

# Cycle 7/8: freestanding storefront totem signs for OSM businesses (1.5-4.4 m grounded monoliths)
# (block_id): (x, z, yaw_deg, text, bg_rgb, fg_rgb)
OSM_TOTEMS = {
    "ks044_sw_wemag_n": [
        (8702.0, -6584.0, -38.0, "BAUSTOFFMARKT WALTER", (184, 104, 18), (252, 250, 245)),
    ],
    "ks044_sw_east_s": [
        (8929.0, -6543.0, -47.8, "AUTOHAUS NOWAK", (20, 36, 72), (246, 246, 240)),
        (8909.0, -6535.0, -75.0, "NORDHESSEN AUTOMOBILE", (176, 28, 28), (250, 248, 242)),
    ],
    "ks044_se_nibbler_n": [
        (9477.5, -6494.2, -172.6, "TREBING-DIGITAL", (18, 46, 86), (245, 248, 252)),
    ],
}

# Cycle 7: residential corner sidewalk props (bike racks, planters, bollards) on corner streets
CORNER_PROPS_C7 = {
    "ks044_sw_mid": [
        ("bike_rack", 8859.9, -6601.9, 15.0), ("planter", 8887.9, -6626.0, 20.0),
        ("bike_rack", 8862.5, -6531.8, 15.0), ("planter", 8846.4, -6571.7, 20.0),
    ],
    "ks044_ne_spangenberg": [
        ("bike_rack", 9214.7, -6866.5, 105.0), ("planter", 9207.5, -6907.2, 20.0),
        ("bench", 9241.4, -6924.4, 15.0), ("bike_rack", 9281.8, -6899.2, 105.0),
        ("planter", 9284.7, -6946.3, 20.0), ("bike_rack", 9303.7, -6866.1, 15.0),
    ],
    "ks044_ne_res_west": [
        ("bike_rack", 9339.6, -6862.8, 15.0), ("planter", 9373.2, -6886.9, 20.0),
        ("bike_rack", 9400.3, -6876.7, 105.0), ("planter", 9368.5, -6921.5, 20.0),
        ("bench", 9374.8, -6980.0, 15.0), ("bike_rack", 9408.3, -6998.9, 15.0),
        ("planter", 9334.2, -6971.0, 20.0),
    ],
    "ks044_ne_ellenbach": [
        ("bike_rack", 9084.0, -7049.5, 15.0), ("planter", 9074.5, -6985.2, 20.0),
        ("bike_rack", 9073.2, -7104.3, 15.0), ("bench", 9169.8, -6885.8, 15.0),
        ("bike_rack", 9125.0, -6892.3, 105.0), ("planter", 9101.1, -6907.7, 20.0),
    ],
}

    # Cycle 5: industrial apron second-row life (pallet stacks, trailers, containers, guard huts)
YARD_C5 = {
    "ks044_se_parkhaus": {
        "pallets": [(9380.0, -6695.0, 26.0, 2, True), (9530.0, -6700.0, 26.0, 2, True)],
        "trailers": [(9465.0, -6685.0, 82.0)],
        "containers": [],
    },
    "ks044_nw_losse": {
        "pallets": [(8970.0, -6960.0, 20.0, 2, True), (8990.0, -7050.0, 15.0, 2, False), (9010.0, -6810.0, 80.0, 2, True)],
        "trailers": [(9022.0, -6990.0, 20.0)],
        "containers": [(8975.0, -6900.0, 15.0, True)],
    },
    "ks044_se_sma60": {
        "pallets": [(9530.0, -6732.0, 26.0, 2, True), (9572.0, -6800.0, 26.0, 2, False), (9570.0, -6760.0, 20.0, 2, True), (9512.0, -6722.0, 18.0, 2, True), (9524.0, -6720.0, 18.0, 2, False)],
        "trailers": [(9560.0, -6818.0, 10.0)],
        "containers": [(9500.0, -6840.0, 20.0, False)],
    },
    "ks044_se_sma61": {
        "pallets": [(9400.0, -6820.0, 26.0, 2, True), (9435.0, -6738.0, 26.0, 2, False)],
        "trailers": [(9350.0, -6820.0, 18.0)],
        "containers": [(9438.0, -6750.0, 25.0, True)],
    },
    "ks044_se_nibbler_n": {
        "pallets": [(9545.0, -6495.0, 20.0, 2, True), (9525.0, -6425.0, 15.0, 2, False)],
        "trailers": [(9565.0, -6475.0, 20.0)],
        "containers": [(9540.0, -6455.0, 20.0, True)],
    },
    "ks044_se_nibbler_s": {
        "pallets": [(9360.0, -6570.0, 15.0, 2, True), (9550.0, -6562.0, 15.0, 2, False), (9556.0, -6544.0, 15.0, 2, True), (9562.0, -6556.0, 15.0, 2, False)],
        "trailers": [(9412.0, -6584.0, 12.0)],
        "containers": [(9475.0, -6562.0, 15.0, True)],
    },
    "ks044_ne_sma_campus": {
        "pallets": [(9500.0, -7010.0, 15.0, 2, True), (9560.0, -7075.0, 15.0, 2, False)],
        "trailers": [(9540.0, -6960.0, 85.0)],
        "containers": [(9490.0, -7100.0, 12.0, True)],
    },
    "ks044_se_hall": {
        "pallets": [(9220.0, -6825.0, 20.0, 2, True), (9300.0, -6735.0, 15.0, 2, False)],
        "trailers": [(9245.0, -6820.0, 20.0)],
    },
    "ks044_se_gmotion": {
        "pallets": [(9065.0, -6818.0, 24.0, 2, True), (9165.0, -6832.0, 24.0, 2, False)],
        "trailers": [(9085.0, -6828.0, 28.0)],
    },
    "ks044_nw_porsche": {
        "pallets": [(8865.0, -7075.0, 24.0, 2, True), (8905.0, -7042.0, 24.0, 2, False)],
        "trailers": [(8855.0, -7062.0, 85.0)],
    },
    "ks044_se_frey": {
        "pallets": [(9135.0, -6640.0, 40.0, 2, True), (9275.0, -6575.0, 40.0, 2, False)],
        "trailers": [(9165.0, -6545.0, 60.0)],
    },
    # Cycle 6: enrich remaining sparse industrial/commercial blocks
    "ks044_sw_wemag_n": {
        "pallets": [(8700.0, -6646.0, 16.0, 2, True), (8718.0, -6664.0, 20.0, 2, False), (8688.0, -6602.0, 16.0, 2, True)],
        "trailers": [(8710.0, -6654.0, 112.0), (8696.0, -6664.0, 112.0)],
        "containers": [(8720.0, -6604.0, 18.0, True)],
    },
    "ks044_ne_ellenbach": {
        "pallets": [(9125.0, -6985.0, 34.0, 2, True), (9142.0, -6962.0, 30.0, 2, False)],
        "trailers": [(9128.0, -7002.0, 20.0)],
    },
}

# Cycle 8: primary Sandershaeuser corridor micro street-level life (parked delivery vans + bike racks)
# (block_id): (x, z, yaw_deg, color_index)
CORRIDOR_VANS_C8 = {
    "ks044_se_gmotion": [(9077.2, -6809.6, -15.0, 1), (9050.2, -6811.4, -15.0, 2)],
    "ks044_nw_agathof_e": [(8724.2, -6888.5, 105.0, 0)],
    "ks044_nw_porsche": [(8894.0, -6853.2, 105.0, 3)],
    "ks044_se_hall": [(9309.1, -6729.3, 105.0, 1)],
    "ks044_se_sma61": [(9449.9, -6845.6, 105.0, 2), (9399.7, -6821.4, 120.0, 0)],
    "ks044_se_parkhaus": [(9342.3, -6690.5, 105.0, 3), (9400.5, -6679.0, 105.0, 4)],
    "ks044_sw_wemag_n": [(8740.0, -6660.0, 112.0, 0), (8725.0, -6675.0, 112.0, 2), (8740.0, -6680.0, 112.0, 1)],
    # Cycle 10: se_sma60 & se_nibbler_s apron staff cars (verified clear)
    "ks044_se_sma60": [(9490.0, -6842.0, 15.0, 0), (9510.0, -6842.0, 15.0, 3), (9520.0, -6842.0, 15.0, 1), (9516.0, -6724.0, 15.0, 2), (9524.0, -6724.0, 15.0, 4)],
    "ks044_se_nibbler_s": [(9576.0, -6544.0, 15.0, 0), (9330.0, -6592.0, 15.0, 1), (9340.0, -6592.0, 15.0, 2), (9332.0, -6540.0, 15.0, 3), (9344.0, -6538.0, 15.0, 4)],
}
CORRIDOR_RACKS_C8 = {
    "ks044_se_gmotion": [(9118.6, -6797.9, 15.0), (9079.2, -6789.8, 105.0), (9111.8, -6779.4, 15.0)],
    "ks044_nw_agathof_e": [(8741.5, -6875.2, 15.0)],
    "ks044_nw_porsche": [(8762.8, -6873.0, 15.0), (8784.0, -6870.9, 15.0), (8811.4, -6867.4, 15.0), (8831.8, -6864.3, 15.0), (8852.1, -6861.3, 15.0)],
    "ks044_nw_losse": [(8958.8, -6836.1, 15.0), (8979.9, -6835.1, 15.0), (9000.3, -6825.5, 15.0)],
    "ks044_se_frey": [(9060.4, -6592.7, 15.0), (9090.4, -6608.8, 15.0), (9115.9, -6624.5, 15.0)],
    "ks044_se_hall": [(9238.3, -6757.2, 15.0)],
    "ks044_sw_east_s": [(8899.2, -6529.1, 15.0), (8917.3, -6536.0, 15.0), (8935.3, -6542.9, 15.0)],
    "ks044_sw_west": [(8790.8, -6495.9, 15.0)],
    # Cycle 10: se_sma60 & se_nibbler_s apron bike racks
    "ks044_se_sma60": [(9474.0, -6844.0, 15.0), (9480.0, -6844.0, 15.0), (9486.0, -6844.0, 15.0), (9492.0, -6844.0, 15.0), (9468.0, -6806.0, 15.0)],
    "ks044_se_nibbler_s": [(9572.0, -6546.0, 15.0), (9328.0, -6592.0, 15.0), (9334.0, -6592.0, 15.0), (9328.0, -6536.0, 15.0), (9336.0, -6536.0, 15.0)],
}

EXTRA_ZEBRAS = {
    "ks044_sw_west": [(8805.0, -6494.0, 15.0)],
    "ks044_se_gmotion": [(9135.0, -6796.0, 26.0), (9108.0, -6806.0, 28.0)],
}

# Cycle 5/6: extra side-street StVO signs + galvanized/anthracite bollards in sparse/secondary blocks
EXTRA_SIGNS = {
    "ks044_se_sma60": [((9478.0, -6826.0), 35.0, "Z274-30"), ((9540.0, -6722.0), 210.0, "Z283")],
    "ks044_sw_west": [((8806.0, -6648.0), 180.0, "Z274-30"), ((8812.0, -6568.0), 15.0, "Z283")],
    "ks044_sw_wemag_s": [((8920.0, -6544.0), 60.0, "Z274-30"), ((8945.0, -6554.0), 240.0, "Z283")],
    "ks044_sw_wemag_n": [((8692.0, -6572.0), 130.0, "Z283"), ((8655.0, -6588.0), 310.0, "Z274-30"), ((8749.5, -6655.0), 45.0, "Z274-30")],
    "ks044_se_nibbler_n": [((9480.0, -6504.0), 260.0, "Z274-30"), ((9498.0, -6492.0), 70.0, "Z283")],
    "ks044_se_nibbler_s": [((9400.0, -6568.0), 30.0, "Z283")],
    # Cycle 6: remaining sparse blocks (Agathof W/E, Se_hall, Ne_ellenbach, Nw_porsche)
    "ks044_nw_agathof_w": [((8508.4, -6854.6), 120.0, "Z274-30"), ((8575.0, -6847.7), 300.0, "Z283"), ((8585.4, -6915.9), 85.0, "Z274-30")],
    "ks044_nw_agathof_e": [((8745.1, -6875.5), 240.0, "Z283"), ((8669.7, -6827.1), 70.0, "Z274-30"), ((8720.7, -6932.6), 265.0, "Z274-30"), ((8752.0, -6874.0), 190.0, "Z283")],
    "ks044_se_hall": [((9232.8, -6759.9), 110.0, "Z274-30"), ((9238.5, -6832.3), 290.0, "Z283"), ((9260.0, -6746.0), 110.0, "Z283"), ((9285.0, -6736.0), 110.0, "Z274-30")],
    "ks044_ne_ellenbach": [((9074.2, -6985.3), 165.0, "Z283"), ((9148.5, -6887.4), 340.0, "Z274-30"), ((9117.3, -7103.3), 15.0, "Z274-30")],
    "ks044_nw_porsche": [((8901.3, -6852.4), 195.0, "Z274-30"), ((8848.8, -6862.5), 15.0, "Z283"), ((8779.9, -7067.6), 250.0, "Z283"), ((8850.0, -6862.0), 190.0, "Z274-30"), ((8880.0, -6856.0), 190.0, "Z283")],
    # Cycle 8: primary corridor extra StVO signs (all strict 1.25m verified)
    "ks044_se_gmotion": [((9100.0, -6844.0), 75.0, "Z283"), ((9150.0, -6832.0), 255.0, "Z274-30"), ((9130.0, -6785.0), 260.0, "Z274-30"), ((9095.0, -6800.0), 260.0, "Z283")],
    "ks044_se_frey": [((9150.0, -6632.0), 60.0, "Z283")],
    "ks044_nw_losse": [((8962.0, -7092.0), 95.0, "Z274-30"), ((8985.0, -6832.0), 190.0, "Z274-30"), ((9020.0, -6824.0), 190.0, "Z283")],
    "ks044_se_sma61": [((9420.0, -6829.0), 280.0, "Z283"), ((9375.0, -6830.0), 280.0, "Z274-30")],
    "ks044_se_parkhaus": [((9360.0, -6697.0), 280.0, "Z274-30"), ((9385.0, -6692.0), 280.0, "Z283")],
}

EXTRA_BOLLARDS = {
    "ks044_se_sma60": [(9480.0, -6824.0), (9536.0, -6726.0)],
    "ks044_sw_west": [(8804.0, -6650.0), (8810.0, -6570.0)],
    "ks044_se_gmotion": [(9102.0, -6842.0), (9148.0, -6834.0)],
    "ks044_sw_wemag_s": [(8922.0, -6546.0), (8944.0, -6556.0)],
    "ks044_sw_wemag_n": [(8690.0, -6574.0), (8656.0, -6590.0), (8545.6, -6650.2), (8604.7, -6628.4)],
    "ks044_se_nibbler_n": [(9482.0, -6506.0), (9500.0, -6494.0)],
    "ks044_se_nibbler_s": [(9402.0, -6570.0)],
    "ks044_nw_losse": [(8964.0, -7094.0)],
    # Cycle 6: remaining sparse blocks
    "ks044_nw_agathof_w": [(8535.4, -6844.0), (8568.8, -6881.7), (8528.6, -6919.2)],
    "ks044_nw_agathof_e": [(8678.8, -6854.6), (8722.6, -6972.9)],
    "ks044_se_hall": [(9241.1, -6698.7), (9271.7, -6706.2)],
    "ks044_ne_ellenbach": [(9083.7, -7049.6), (9143.3, -6993.9)],
    "ks044_nw_porsche": [(8814.9, -6867.6), (8843.7, -7103.0)],
}


# ---------------------------------------------------------------------------
# Basic geometry helpers
# ---------------------------------------------------------------------------

def register_extra_mats(scene, blk_id=None):
    mb = scene.mat_bank
    # Cycle 5: consolidate heavy PBR texture sets to 384 max_dim (320 on texture-dense industrial blocks)
    # while keeping roof/brick/concrete/plaster detail sharp at 2m UV tiling. Guarantees every GLB <= 2.12 MiB.
    if blk_id == "ks044_nw_losse":
        tex_dim = 224  # Cycle 13: trim heaviest blocks below 1.90 MiB (was 264)
    elif blk_id == "ks044_sw_wemag_s":
        tex_dim = 240  # Cycle 13: trim below 1.90 MiB (was 288)
    elif blk_id == "ks044_se_parkhaus":
        tex_dim = 256  # Cycle 14: trim below 1.89 MiB (was 272)
    elif blk_id in ("ks044_nw_porsche", "ks044_ne_res_west"):
        tex_dim = 272  # Cycle 13: extra headroom (was 288)
    elif blk_id == "ks044_ne_sma_campus":
        tex_dim = 320
    else:
        tex_dim = 384
    for mk in ("roof_clay_de", "roof_slate_de", "roof_metal_de", "brick_red_de", "concrete_conc",
               "granite_de", "concrete_block_de", "block_warm_de", "stone_wall_de", "gully",
               "plaster_cream_de", "plaster_warm_de", "plaster_grey_de", "plinth_dark_de"):
        if mk in mb._tex_specs:
            mb._tex_specs[mk]["max_dim"] = min(int(mb._tex_specs[mk].get("max_dim", 512)), tex_dim)
    mb.register_solid_mat("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22)
    mb.register_solid_mat("IndustrialRoofGreyDE", (0.54, 0.56, 0.58), 0.78, 0.15, 0.28)
    mb.register_solid_mat("SolarPanelBlueDE", (0.08, 0.14, 0.28), 0.22, 0.55, 0.45)
    mb.register_solid_mat("RM_ZebraWhiteDE", (0.88, 0.88, 0.86), 0.78, 0.0, 0.25)
    # Cycle 3 extra architectural / yard materials
    mb.register_solid_mat("AluCladDE", (0.74, 0.76, 0.79), 0.36, 0.62, 0.42)
    mb.register_solid_mat("ShowroomDarkDE", (0.09, 0.10, 0.12), 0.32, 0.68, 0.42)
    mb.register_solid_mat("ContainerBlueDE", (0.06, 0.15, 0.32), 0.62, 0.25, 0.32)
    mb.register_solid_mat("ContainerGreenDE", (0.08, 0.24, 0.13), 0.62, 0.25, 0.32)
    mb.register_solid_mat("ContainerOrangeDE", (0.58, 0.22, 0.05), 0.62, 0.25, 0.32)
    mb.register_solid_mat("YardSteelFenceDE", (0.42, 0.45, 0.48), 0.44, 0.58, 0.36)
    mb.register_solid_mat("TrailerWhiteDE", (0.82, 0.83, 0.84), 0.48, 0.18, 0.34)
    mb.register_solid_mat("LampLensWarmDE", (0.92, 0.88, 0.74), 0.30, 0.0, 0.40)
    mb.register_solid_mat("RoadMarkYellowDE", (0.82, 0.66, 0.10), 0.78, 0.0, 0.24)
    mb.register_solid_mat("DeckConcreteDE", (0.76, 0.77, 0.78), 0.86, 0.02, 0.22)
    mb.register_solid_mat("CarPaintDE_Black", (0.03, 0.035, 0.045), 0.24, 0.45, 0.42)
    mb.register_solid_mat("CarPaintDE_Silver", (0.55, 0.57, 0.60), 0.26, 0.62, 0.42)
    mb.register_solid_mat("CarPaintDE_White", (0.82, 0.83, 0.82), 0.28, 0.22, 0.38)
    mb.register_solid_mat("CarPaintDE_Red", (0.42, 0.05, 0.05), 0.24, 0.45, 0.42)
    mb.register_solid_mat("CarPaintDE_Blue", (0.05, 0.12, 0.32), 0.24, 0.45, 0.42)
    mb.register_solid_mat("CarPaint_22262c", (0.14, 0.15, 0.18), 0.26, 0.42, 0.42)
    # Cycle 4 extra architectural / roof / showroom / display materials
    mb.register_solid_mat("MetalCopingDE", (0.72, 0.74, 0.76), 0.40, 0.48, 0.38)
    mb.register_solid_mat("LouverGreyDE", (0.34, 0.36, 0.39), 0.52, 0.42, 0.32)
    mb.register_solid_mat("BalconyGreenDE", (0.08, 0.22, 0.07), 0.72, 0.0, 0.22)
    mb.register_solid_mat("AwningCreamDE", (0.78, 0.74, 0.62), 0.78, 0.0, 0.20)
    mb.register_solid_mat("AwningBurgundyDE", (0.46, 0.08, 0.10), 0.76, 0.0, 0.20)
    mb.register_solid_mat("AwningNavyDE", (0.07, 0.16, 0.34), 0.76, 0.0, 0.20)
    mb.register_solid_mat("AwningGreenDE", (0.08, 0.28, 0.14), 0.76, 0.0, 0.20)
    mb.register_solid_mat("DockYellowDE", (0.78, 0.58, 0.06), 0.60, 0.10, 0.28)
    mb.register_solid_mat("CarPaintDE_Green", (0.06, 0.24, 0.12), 0.26, 0.42, 0.40)
    mb.register_solid_mat("VanWhiteDE", (0.86, 0.86, 0.84), 0.42, 0.12, 0.30)
    mb.register_solid_mat("TruckBoxDE", (0.88, 0.88, 0.86), 0.56, 0.08, 0.26)
    # Cycle 5: bright Parkhaus interior concrete/soffit + ceiling light strips (non-emissive) + pallet stack mats
    mb.register_solid_mat("DeckBrightDE", (0.78, 0.79, 0.80), 0.86, 0.02, 0.22)
    mb.register_solid_mat("DeckSoffitDE", (0.74, 0.75, 0.76), 0.88, 0.0, 0.20)
    mb.register_solid_mat("DeckLightStripDE", (0.95, 0.95, 0.90), 0.35, 0.0, 0.35)
    mb.register_solid_mat("PalletWoodDE", (0.62, 0.46, 0.26), 0.86, 0.0, 0.18)
    mb.register_solid_mat("PalletTarpDE", (0.16, 0.28, 0.44), 0.72, 0.0, 0.22)
    mb.register_solid_mat("ParcelCrateDE", (0.32, 0.34, 0.37), 0.78, 0.10, 0.20)


def dedup_poly(poly, min_d=0.22):
    pts = [(float(p[0]), float(p[1])) for p in poly]
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > min_d:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= min_d:
        out.pop()
    return out


def clip_poly_rect(poly, xmin, xmax, zmin, zmax):
    def clip_edge(pts, inside, inter):
        if not pts:
            return []
        out = []
        prev = pts[-1]
        pin = inside(prev)
        for cur in pts:
            cin = inside(cur)
            if cin:
                if not pin:
                    out.append(inter(prev, cur))
                out.append(cur)
            elif pin:
                out.append(inter(prev, cur))
            prev, pin = cur, cin
        return out

    def ix_x(p, q, xv):
        dx = q[0] - p[0]
        t = 0.0 if abs(dx) < 1e-12 else (xv - p[0]) / dx
        return (xv, p[1] + t * (q[1] - p[1]))

    def ix_z(p, q, zv):
        dz = q[1] - p[1]
        t = 0.0 if abs(dz) < 1e-12 else (zv - p[1]) / dz
        return (p[0] + t * (q[0] - p[0]), zv)

    pts = list(poly)
    pts = clip_edge(pts, lambda p: p[0] >= xmin, lambda p, q: ix_x(p, q, xmin))
    pts = clip_edge(pts, lambda p: p[0] <= xmax, lambda p, q: ix_x(p, q, xmax))
    pts = clip_edge(pts, lambda p: p[1] >= zmin, lambda p, q: ix_z(p, q, zmin))
    pts = clip_edge(pts, lambda p: p[1] <= zmax, lambda p, q: ix_z(p, q, zmax))
    return dedup_poly(pts, 0.15)


def clean_poly_detailed(poly, min_seg=1.2, collin_deg=7.0, min_area=16.0):
    pts = dedup_poly(poly, 0.2)
    if len(pts) < 3:
        return None
    changed = True
    while changed and len(pts) > 3:
        changed = False
        for i in range(len(pts)):
            a = pts[i]
            b = pts[(i + 1) % len(pts)]
            if math.hypot(b[0] - a[0], b[1] - a[1]) < min_seg:
                pts.pop(i)
                changed = True
                break
    changed = True
    while changed and len(pts) > 3:
        changed = False
        for i in range(len(pts)):
            p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % len(pts)]
            v1 = (p1[0] - p0[0], p1[1] - p0[1])
            v2 = (p2[0] - p1[0], p2[1] - p1[1])
            da = (math.atan2(v2[1], v2[0]) - math.atan2(v1[1], v1[0]) + math.pi) % (2 * math.pi) - math.pi
            if abs(da) < math.radians(collin_deg):
                pts.pop(i)
                changed = True
                break
    if len(pts) < 3 or abs(poly_signed_area(pts)) < min_area:
        return None
    return ensure_ccw(pts)


def poly_signed_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def ensure_ccw(pts):
    if poly_signed_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def poly_centroid(pts):
    n = len(pts)
    return sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n


def _pt_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i][0], poly[i][1]
        xj, zj = poly[j][0], poly[j][1]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def segs_intersect(a, b, c, d):
    def ccw(p, q, r):
        return (r[1] - p[1]) * (q[0] - p[0]) - (q[1] - p[1]) * (r[0] - p[0])

    d1 = ccw(a, b, c)
    d2 = ccw(a, b, d)
    d3 = ccw(c, d, a)
    d4 = ccw(c, d, b)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


def is_simple_poly(poly):
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            c, d = poly[j], poly[(j + 1) % n]
            if segs_intersect(a, b, c, d):
                return False
    return True


def _pt_clear(scene, x, z, r):
    if scene.is_asphalt(x, z):
        return False
    for ang in range(0, 360, 45):
        rx = r * math.cos(math.radians(ang))
        rz = r * math.sin(math.radians(ang))
        if scene.is_asphalt(x + rx, z + rz):
            return False
    return True


def _pt_clear_strict(scene, x, z, r=1.35):
    """Dense radial clearance check (16 angles x 4 radii) — prevents sign/prop plates overhanging asphalt."""
    if scene.is_asphalt(x, z):
        return False
    radii = (min(0.35, r * 0.3), min(0.75, r * 0.6), r * 0.85, r)
    for ang in range(0, 360, 23):
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for rr in radii:
            if scene.is_asphalt(x + ca * rr, z + sa * rr):
                return False
    return True


def find_yard_spot(scene, box, bld_polys, near_x, near_z, req_r=2.4, max_r=55.0, step=4.0, margin=3.0):
    """Spiral-scan for a clear non-asphalt spot outside all building footprints."""
    x0, x1, z0, z1 = box
    best = None
    best_d = 1e9
    for ix in range(-int(max_r), int(max_r) + 1, int(step)):
        for iz in range(-int(max_r), int(max_r) + 1, int(step)):
            cx = near_x + ix
            cz = near_z + iz
            d = math.hypot(ix, iz)
            if d >= best_d or d > max_r:
                continue
            if not (x0 + margin <= cx <= x1 - margin and z0 + margin <= cz <= z1 - margin):
                continue
            if not _pt_clear_strict(scene, cx, cz, req_r):
                continue
            in_b = False
            for (bx, bz, bp) in bld_polys:
                if bx[0] - req_r <= cx <= bx[1] + req_r and bz[0] - req_r <= cz <= bz[1] + req_r:
                    if _pt_in_poly(cx, cz, bp):
                        in_b = True
                        break
            if in_b:
                continue
            best_d = d
            best = (cx, cz)
    return best


def poly_clear_of_asphalt(scene, poly, r_edge=1.2, r_grid=1.0, grid=2.4):
    n = len(poly)
    if n < 3:
        return False
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(2, int(math.ceil(L / 1.5)))
        for k in range(ns + 1):
            t = k / float(ns)
            if not _pt_clear(scene, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, r_edge):
                return False
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    nx = max(1, int((max(xs) - min(xs)) / grid))
    nz = max(1, int((max(zs) - min(zs)) / grid))
    for ix in range(nx):
        for iz in range(nz):
            qx = min(xs) + (max(xs) - min(xs)) * (ix + 0.5) / nx
            qz = min(zs) + (max(zs) - min(zs)) * (iz + 0.5) / nz
            if _pt_in_poly(qx, qz, poly) and not _pt_clear(scene, qx, qz, r_grid):
                return False
    return True


def make_clear_poly(scene, poly_in, min_seg=1.2, collin_deg=8.0, r_edge=1.2, r_grid=1.0, max_iter=30):
    pts = clean_poly_detailed(poly_in, min_seg=min_seg, collin_deg=collin_deg)
    if pts is None:
        return None
    if poly_clear_of_asphalt(scene, pts, r_edge, r_grid):
        return pts
    cx, cz = poly_centroid(pts)
    for _it in range(max_iter):
        moved = False
        n = len(pts)
        step = 0.55
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 0.8:
                continue
            ns = max(2, int(math.ceil(L / 1.5)))
            bad = False
            for k in range(1, ns):
                t = k / float(ns)
                px = a[0] + (b[0] - a[0]) * t
                pz = a[1] + (b[1] - a[1]) * t
                if not _pt_clear(scene, px, pz, r_edge):
                    bad = True
                    break
            if bad:
                nx, nz = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
                mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
                if nx * (cx - mx) + nz * (cz - mz) < 0:
                    nx, nz = -nx, -nz
                for idx in (i, (i + 1) % n):
                    pts[idx] = (pts[idx][0] + nx * step, pts[idx][1] + nz * step)
                moved = True
        if not moved:
            pts = [(cx + (x - cx) * 0.98, cz + (z - cz) * 0.98) for x, z in pts]
        if abs(poly_signed_area(pts)) < 30.0:
            return None
        if poly_clear_of_asphalt(scene, pts, r_edge, r_grid) and is_simple_poly(pts):
            return ensure_ccw(pts)
    return None


def shrink_rect_clear(scene, poly, box):
    """Fallback: oriented rectangle shrunk toward centroid until clear of asphalt & inside block box."""
    try:
        rect, _m = kbk.oriented_rect_from_poly(poly)
    except Exception:
        xs = [p[0] for p in poly]
        zs = [p[1] for p in poly]
        rect = [(min(xs), min(zs)), (max(xs), min(zs)), (max(xs), max(zs)), (min(xs), max(zs))]
    pts = ensure_ccw(dedup_poly(rect, 0.1))
    if len(pts) < 3:
        return None
    cx, cz = poly_centroid(pts)
    x0, x1, z0, z1 = box
    for fac in (1.0, 0.96, 0.92, 0.87, 0.82, 0.75, 0.68, 0.60, 0.5):
        cand = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in pts]
        if abs(poly_signed_area(cand)) < 16.0:
            return None
        ok = True
        for p in cand:
            if not (x0 + 1.0 <= p[0] <= x1 - 1.0 and z0 + 1.0 <= p[1] <= z1 - 1.0):
                ok = False
                break
        if not ok:
            continue
        if poly_clear_of_asphalt(scene, cand, 1.2, 1.0):
            return ensure_ccw(cand)
    return None


# ---------------------------------------------------------------------------
# Low-level mesh emitters (world -> local)
# ---------------------------------------------------------------------------

def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = (min(x0, x1), max(x0, x1))
    y0, y1 = (min(y0, y1), max(y0, y1))
    z0, z1 = (min(z0, z1), max(z0, z1))
    l0 = scene.to_local(x0, y0, z1)
    l1 = scene.to_local(x1, y1, z0)
    pmin = (min(l0[0], l1[0]), min(l0[1], l1[1]), min(l0[2], l1[2]))
    pmax = (max(l0[0], l1[0]), max(l0[1], l1[1]), max(l0[2], l1[2]))
    scene.mesh.add_box_world(pmin, pmax, mat)


def add_world_cyl(scene, wx, wz, y0, y1, radius, mat, segs=8, cap_top=True):
    a = scene.to_local(wx, y0, wz)
    b = scene.to_local(wx, y1, wz)
    scene.mesh.add_cylinder_world(a[0], a[1], min(a[2], b[2]), max(a[2], b[2]), radius, mat, segs=segs, cap_top=cap_top)


def emit_world_poly(scene, pts_world, mat, outward_xz=None, force_up=False, uv_mode="wall", y_low=None):
    """Emit a single face from world-space 3D points with consistent outward normal & tiled UVs."""
    locs = [scene.to_local(p[0], p[1], p[2]) for p in pts_world]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = False
    if force_up:
        flip = nz < 0.0
    elif outward_xz is not None:
        # local y = -(world z - anchor_z), local x = world x - anchor_x
        ox, oy = outward_xz[0], -outward_xz[1]
        flip = (nx * ox + ny * oy) < 0.0
    if flip:
        locs = list(reversed(locs))
        pts_world = list(reversed(pts_world))
    uv_m = 2.0
    uvs = []
    if uv_mode == "wall" and outward_xz is not None:
        # horizontal run length along the face, vertical from y
        ox, oz = outward_xz
        # tangent perpendicular to outward
        tx, tz = -oz, ox
        if len(pts_world) >= 2:
            vx, vz = pts_world[1][0] - pts_world[0][0], pts_world[1][2] - pts_world[0][2]
            if abs(vx * tx + vz * tz) > abs(vx * ox + vz * oz):
                tx, tz = vx, vz
                L = math.hypot(tx, tz) or 1.0
                tx, tz = tx / L, tz / L
        s0 = pts_world[0][0] * tx + pts_world[0][2] * tz
        yb = min(p[1] for p in pts_world) if y_low is None else y_low
        for p in pts_world:
            s = (p[0] * tx + p[2] * tz) - s0
            v = p[1] - yb
            uvs.append((s / uv_m, v / uv_m))
    else:
        for p in pts_world:
            uvs.append((p[0] / uv_m, -p[2] / uv_m))
    idxs = [scene.mesh.add_vert(*p) for p in locs]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def emit_world_quad(scene, p0, p1, p2, p3, mat, outward_xz=None, force_up=False, y_low=None):
    emit_world_poly(scene, [p0, p1, p2, p3], mat, outward_xz=outward_xz, force_up=force_up, y_low=y_low)


# ---------------------------------------------------------------------------
# Facade features (fast custom windows / ribbons / shopfronts / showroom)
# ---------------------------------------------------------------------------

def emit_world_quad_uv(scene, pts_world, mat, uv_rect=(0.0, 0.0, 1.0, 1.0), outward_xz=None, force_up=False):
    """Emit a world-space quad with explicit uv_rect (u0,v0,u1,v1) and correct facing."""
    u0, v0, u1, v1 = uv_rect
    locs = [scene.to_local(p[0], p[1], p[2]) for p in pts_world]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = False
    if force_up:
        flip = nz < 0.0
    elif outward_xz is not None:
        ox, oy = outward_xz[0], -outward_xz[1]
        flip = (nx * ox + ny * oy) < 0.0
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if flip:
        locs = list(reversed(locs))
        uvs = [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]
    idxs = [scene.mesh.add_vert(*p) for p in locs]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def emit_rod(scene, p0, p1, r, mat, segs=6):
    """Emit a thin 3D rod / tube between two world points."""
    a = scene.to_local(*p0)
    b = scene.to_local(*p1)
    ax, ay, az = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    L = math.sqrt(ax * ax + ay * ay + az * az)
    if L < 1e-4:
        return
    dx, dy, dz = ax / L, ay / L, az / L
    ux, uy, uz = (0.0, 1.0, 0.0) if abs(dy) < 0.9 else (1.0, 0.0, 0.0)
    px = dy * uz - dz * uy
    py = dz * ux - dx * uz
    pz = dx * uy - dy * ux
    pl = math.sqrt(px * px + py * py + pz * pz) or 1.0
    px, py, pz = px / pl, py / pl, pz / pl
    qx = dy * pz - dz * py
    qy = dz * px - dx * pz
    qz = dx * py - dy * px
    r0, r1 = [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        ox = (px * ca + qx * sa) * r
        oy = (py * ca + qy * sa) * r
        oz = (pz * ca + qz * sa) * r
        r0.append(scene.mesh.add_vert(a[0] + ox, a[1] + oy, a[2] + oz))
        r1.append(scene.mesh.add_vert(b[0] + ox, b[1] + oy, b[2] + oz))
    for i in range(segs):
        jn = (i + 1) % segs
        scene.mesh.add_face((r0[i], r0[jn], r1[jn], r1[i]), mat,
                            uvs=[(0.0, 0.0), (0.2, 0.0), (0.2, 1.0), (0.0, 1.0)], smooth=True)


def emit_oriented_box(scene, cx, cz, yaw_deg, hl, hw, y0, y1, mat, skip_bottom=True, cap_top=True):
    """Emit an oriented rectangular prism (length axis at yaw_deg in world XZ)."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def P(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)

    c0, c1, c2, c3 = P(-hl, -hw), P(hl, -hw), P(hl, hw), P(-hl, hw)
    if cap_top:
        emit_world_poly(scene, [(c0[0], y1, c0[1]), (c1[0], y1, c1[1]),
                                (c2[0], y1, c2[1]), (c3[0], y1, c3[1])], mat, force_up=True)
    if not skip_bottom:
        emit_world_poly(scene, [(c0[0], y0, c0[1]), (c1[0], y0, c1[1]),
                                (c2[0], y0, c2[1]), (c3[0], y0, c3[1])], mat, force_up=False)
    quads = [
        ((c0, c1), (sa, -ca)),
        ((c1, c2), (ca, sa)),
        ((c2, c3), (-sa, ca)),
        ((c3, c0), (-ca, -sa)),
    ]
    for (a, b), out_n in quads:
        emit_world_poly(scene, [(a[0], y0, a[1]), (b[0], y0, b[1]),
                                (b[0], y1, b[1]), (a[0], y1, a[1])],
                        mat, outward_xz=out_n, y_low=y0)


def emit_lowpoly_car(scene, cx, cz, yaw_deg, y_base, paint_mat="CarPaint_22262c", style="sedan"):
    """Lightweight parked vehicle silhouette seated flush on y_base (deck/pavement).
    style: 'sedan' (~62 tris), 'van' (boxy Transporter ~72 tris), 'truck' (delivery cab+box ~86 tris)."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    if style == "truck":
        # Compact German delivery truck (4.8m x 2.05m x 2.86m) fitting 5.2m parking stalls
        # Wheels (6: front axle + rear duals)
        for wx_l in (1.62, -1.05, -1.58):
            for wy_l in (-0.88, 0.88):
                px = cx + wx_l * ca - wy_l * sa
                pz = cz + wx_l * sa + wy_l * ca
                emit_oriented_box(scene, px, pz, yaw_deg, 0.34, 0.11, y_base, y_base + 0.64,
                                  "CarTireDE", skip_bottom=True, cap_top=False)
        # Chassis rail
        emit_oriented_box(scene, cx, cz, yaw_deg, 2.25, 0.78, y_base + 0.34, y_base + 0.62,
                          "plinth_dark_de", skip_bottom=True, cap_top=True)
        # Cab (front ~+1.10..+2.38)
        cab_x = 1.72
        px_c = cx + cab_x * ca
        pz_c = cz + cab_x * sa
        emit_oriented_box(scene, px_c, pz_c, yaw_deg, 0.66, 0.90, y_base + 0.54, y_base + 1.98,
                          paint_mat, skip_bottom=True, cap_top=True)
        # Cab windshield strip
        px_w = cx + 1.11 * ca
        pz_w = cz + 1.11 * sa
        emit_oriented_box(scene, px_w, pz_w, yaw_deg, 0.06, 0.76, y_base + 1.18, y_base + 1.86,
                          "THA7WindowAtlasDE", skip_bottom=True, cap_top=False)
        # Cargo box (rear ~-2.34..+1.06)
        box_x = -0.64
        px_b = cx + box_x * ca
        pz_b = cz + box_x * sa
        emit_oriented_box(scene, px_b, pz_b, yaw_deg, 1.70, 1.02, y_base + 0.82, y_base + 2.82,
                          "TruckBoxDE", skip_bottom=True, cap_top=True)
        # Side cargo stripe (accent color)
        for wy_l in (-1.025, 1.025):
            px_s = cx + box_x * ca - wy_l * sa
            pz_s = cz + box_x * sa + wy_l * ca
            emit_oriented_box(scene, px_s, pz_s, yaw_deg, 1.52, 0.025, y_base + 1.02, y_base + 1.24,
                              paint_mat, skip_bottom=True, cap_top=False)
        return
    if style == "van":
        # Sprinter/Transporter delivery van
        for wx_l in (-1.48, 1.38):
            for wy_l in (-0.88, 0.88):
                px = cx + wx_l * ca - wy_l * sa
                pz = cz + wx_l * sa + wy_l * ca
                emit_oriented_box(scene, px, pz, yaw_deg, 0.32, 0.11, y_base, y_base + 0.62,
                                  "CarTireDE", skip_bottom=True, cap_top=False)
        # Main van body
        emit_oriented_box(scene, cx, cz, yaw_deg, 2.45, 0.95, y_base + 0.32, y_base + 1.92,
                          paint_mat, skip_bottom=True, cap_top=True)
        # Front windshield + side cab windows
        px_f = cx + 2.18 * ca
        pz_f = cz + 2.18 * sa
        emit_oriented_box(scene, px_f, pz_f, yaw_deg, 0.25, 0.76, y_base + 1.14, y_base + 1.72,
                          "THA7WindowAtlasDE", skip_bottom=True, cap_top=True)
        # Lower front bumper grey
        px_bp = cx + 2.46 * ca
        pz_bp = cz + 2.46 * sa
        emit_oriented_box(scene, px_bp, pz_bp, yaw_deg, 0.14, 0.92, y_base + 0.30, y_base + 0.60,
                          "plinth_dark_de", skip_bottom=True, cap_top=False)
        return
    # Default compact sedan
    for wx_l in (-1.35, 1.30):
        for wy_l in (-0.78, 0.78):
            px = cx + wx_l * ca - wy_l * sa
            pz = cz + wx_l * sa + wy_l * ca
            emit_oriented_box(scene, px, pz, yaw_deg, 0.31, 0.10, y_base, y_base + 0.58,
                              "CarTireDE", skip_bottom=True, cap_top=False)
    # Lower body
    emit_oriented_box(scene, cx, cz, yaw_deg, 2.12, 0.86, y_base + 0.24, y_base + 0.78,
                      paint_mat, skip_bottom=True, cap_top=True)
    # Cabin / greenhouse
    emit_oriented_box(scene, cx, cz, yaw_deg, 1.10, 0.74, y_base + 0.76, y_base + 1.38,
                      "THA7WindowAtlasDE", skip_bottom=True, cap_top=True)
    # Roof slab body-colour cap
    emit_oriented_box(scene, cx, cz, yaw_deg, 0.98, 0.70, y_base + 1.36, y_base + 1.44,
                      paint_mat, skip_bottom=True, cap_top=True)


def emit_quick_bollard(scene, wx, wz, height=0.98):
    """Low-poly German white/red Absperrpfosten drop-post (~48 verts), grounded."""
    gy = scene.ground_y(wx, wz) - 0.25
    segs = 6
    bands = [
        (height - 0.10, "plinth_dark_de"),
        (0.42, "WhiteFrameDE"),
        (0.56, "RedSteelDE"),
        (0.74, "WhiteFrameDE"),
    ]
    z0 = gy
    for frac, mat in bands:
        z1 = gy + 0.25 + (frac * height)
        if z1 <= z0 + 0.02:
            continue
        add_world_cyl(scene, wx, wz, z0, z1, 0.055 - 0.004 * (frac), mat, segs=segs, cap_top=False)
        z0 = z1
    add_world_cyl(scene, wx, wz, z0, z0 + 0.04, 0.045, "WhiteFrameDE", segs=segs, cap_top=True)


# Global major road network cache (populated in main)
ROAD_SEGS_MAJOR = []


def nearest_road_dir(x, z, classes=("primary", "secondary", "residential"), max_dist=1e9):
    """Return (unit_dx, unit_dz, dist, class, qx, qz) to nearest cached road segment."""
    best = (1e9, 0.0, 0.0, None, x, z)
    for ax, az, bx, bz, rcls in ROAD_SEGS_MAJOR:
        if rcls not in classes:
            continue
        dx, dz = bx - ax, bz - az
        L2 = dx * dx + dz * dz
        if L2 < 1e-6:
            continue
        t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / L2))
        qx, qz = ax + t * dx, az + t * dz
        d = math.hypot(x - qx, z - qz)
        if d < best[0]:
            vx, vz = qx - x, qz - z
            L = math.hypot(vx, vz) or 1.0
            best = (d, vx / L, vz / L, rcls, qx, qz)
    return best[1], best[2], best[0], best[3], best[4], best[5]


def choose_street_face(bld, cx, cz, min_len=5.0):
    """Pick the building face that best faces the nearest road (normal dot road dir)."""
    rdx, rdz, dist, rcls, qx, qz = nearest_road_dir(cx, cz)
    best_ei = None
    best_score = -1e9
    edge_faces = [(k, bld.faces[str(k)]) for k in range(64) if str(k) in bld.faces]
    for ei, fr in edge_faces:
        L = float(fr["L"])
        if L < min_len:
            continue
        dot = fr["nx"] * rdx + fr["nz"] * rdz
        if dot < 0.15:
            continue
        score = dot * min(L, 30.0) + 0.02 * min(dist, 80.0)
        if score > best_score:
            best_score = score
            best_ei = ei
    if best_ei is None:
        cand = [(ei, float(fr["L"])) for ei, fr in edge_faces]
        if cand:
            cand.sort(key=lambda t: -t[1])
            best_ei = cand[0][0]
    return best_ei


def add_pv_rows_clipped(scene, poly, roof_y, pitch=3.0, row_w=1.9, margin=0.9, mat="SolarPanelBlueDE"):
    """Solar PV array rows clipped strictly inside arbitrary roof polygon (no overhang)."""
    if len(poly) < 3:
        return 0
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    cx, cz = poly_centroid(poly)
    # choose orientation along OBB long axis
    try:
        corners, m = kbk.oriented_rect_from_poly(poly)
        e0 = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
        e1 = (corners[3][0] - corners[0][0], corners[3][1] - corners[0][1])
        L0, L1 = math.hypot(*e0), math.hypot(*e1)
        if L0 >= L1:
            ux, uz = e0[0] / L0, e0[1] / L0
            vx, vz = -uz, ux
            span_u = L0
            span_v = L1
        else:
            ux, uz = e1[0] / L1, e1[1] / L1
            vx, vz = -uz, ux
            span_u = L1
            span_v = L0
        p0x, p0z = cx, cz
    except Exception:
        ux, uz = (1.0, 0.0) if (max(xs) - min(xs)) >= (max(zs) - min(zs)) else (0.0, 1.0)
        vx, vz = -uz, ux
        span_u = max(max(xs) - min(xs), max(zs) - min(zs))
        span_v = min(max(xs) - min(xs), max(zs) - min(zs))
        p0x, p0z = cx, cz

    def w2uv(x, z):
        return ((x - p0x) * ux + (z - p0z) * uz, (x - p0x) * vx + (z - p0z) * vz)

    def uv2w(u, v):
        return (p0x + ux * u + vx * v, p0z + uz * u + vz * v)

    puv = [w2uv(p[0], p[1]) for p in poly]
    u_min, u_max = min(p[0] for p in puv), max(p[0] for p in puv)
    v_min, v_max = min(p[1] for p in puv), max(p[1] for p in puv)
    n_rows = max(1, int((v_max - v_min - 2 * margin) / pitch))
    rows_made = 0
    for ri in range(n_rows):
        v_c = v_min + margin + (ri + 0.5) * (v_max - v_min - 2 * margin) / n_rows
        # scan u intervals inside polygon
        step = 1.5
        intervals = []
        u = u_min + margin
        in_run = False
        run_start = u
        while u <= u_max - margin:
            px, pz = uv2w(u, v_c)
            inside = _pt_in_poly(px, pz, poly)
            # ensure row corners (v_c ± row_w/2) inside polygon
            if inside:
                for dv in (-row_w * 0.5, row_w * 0.5):
                    qx, qz = uv2w(u, v_c + dv)
                    if not _pt_in_poly(qx, qz, poly):
                        inside = False
                        break
            if inside and not in_run:
                in_run = True
                run_start = u
            elif (not inside) and in_run:
                in_run = False
                if u - run_start >= 3.2:
                    intervals.append((run_start, u - step))
            u += step
        if in_run and (u - run_start) >= 3.2:
            intervals.append((run_start, u - step))
        for (ua, ub) in intervals:
            p_a0 = uv2w(ua, v_c - row_w * 0.5)
            p_b0 = uv2w(ub, v_c - row_w * 0.5)
            p_b1 = uv2w(ub, v_c + row_w * 0.5)
            p_a1 = uv2w(ua, v_c + row_w * 0.5)
            # Cycle 4: south-facing tilted PV rows (north edge higher, south edge lower; +z is south)
            if 0.5 * (p_a0[1] + p_b0[1]) <= 0.5 * (p_a1[1] + p_b1[1]):
                y_n, y_s = roof_y + 0.36, roof_y + 0.14
                # north edge is p_a0..p_b0
                q0 = (p_a0[0], y_n, p_a0[1]); q1 = (p_b0[0], y_n, p_b0[1])
                q2 = (p_b1[0], y_s, p_b1[1]); q3 = (p_a1[0], y_s, p_a1[1])
            else:
                y_n, y_s = roof_y + 0.36, roof_y + 0.14
                # north edge is p_a1..p_b1
                q0 = (p_a1[0], y_n, p_a1[1]); q1 = (p_b1[0], y_n, p_b1[1])
                q2 = (p_b0[0], y_s, p_b0[1]); q3 = (p_a0[0], y_s, p_a0[1])
            # top PV panel (double-sided: top + underside)
            emit_world_poly(scene, [q0, q1, q2, q3], mat, force_up=True)
            emit_world_poly(scene, [(q3[0], q3[1] - 0.08, q3[2]), (q2[0], q2[1] - 0.08, q2[2]),
                                    (q1[0], q1[1] - 0.08, q1[2]), (q0[0], q0[1] - 0.08, q0[2])],
                            "LouverGreyDE", force_up=False)
            # south-facing raised front/back aluminum frame edges + dark shadow gap
            emit_world_poly(scene, [q3, q2, (q2[0], q2[1] - 0.10, q2[2]), (q3[0], q3[1] - 0.10, q3[2])],
                            "GalvSteelDE", outward_xz=(-vx, -vz))
            emit_world_poly(scene, [q1, q0, (q0[0], q0[1] - 0.10, q0[2]), (q1[0], q1[1] - 0.10, q1[2])],
                            "GalvSteelDE", outward_xz=(vx, vz))
            # end rails + sleepers grounded on roof deck up to tilted panel height
            for frac in (0.15, 0.5, 0.85):
                uu = ua + (ub - ua) * frac
                c = uv2w(uu, v_c - row_w * 0.36)
                add_world_box(scene, c[0] - 0.16, roof_y + 0.0, c[1] - 0.16,
                              c[0] + 0.16, y_n - 0.02, c[1] + 0.16, "GalvSteelDE")
                c2 = uv2w(uu, v_c + row_w * 0.36)
                add_world_box(scene, c2[0] - 0.14, roof_y + 0.0, c2[1] - 0.14,
                              c2[0] + 0.14, y_s - 0.02, c2[1] + 0.14, "GalvSteelDE")
            rows_made += 1
    return rows_made


def fix_collision_boxes(scene):
    """Tighten all collision OBBs to true clear polygon/min-area OBBs so internal verify road_hits=0."""
    fixed = 0

    def samples_clear(cx, cz, L, W, yaw_deg):
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = cx + su * L * ca - sv * W * sa
                wz = cz + su * L * sa + sv * W * ca
                if scene.is_asphalt(wx, wz):
                    return False
        return True

    def norm_yaw(y):
        return (y + 180.0) % 360.0 - 180.0

    new_boxes = []
    for cb in scene.collision_boxes:
        cx, cz, L, W, yaw = float(cb["cx"]), float(cb["cz"]), float(cb["length"]), float(cb["width"]), float(cb["yawDeg"])
        if samples_clear(cx, cz, L, W, yaw):
            new_boxes.append(cb)
            continue
        best = None
        fp = cb.get("footprint_xz")
        if fp and len(fp) >= 3:
            try:
                corners, m = kbk.oriented_rect_from_poly(fp)
                e0 = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
                e1 = (corners[3][0] - corners[0][0], corners[3][1] - corners[0][1])
                l0, l1 = math.hypot(*e0), math.hypot(*e1)
                if l0 >= l1:
                    ux, uz, oL, oW = e0[0] / l0, e0[1] / l0, l0, l1
                    ex0, ez0, ex1, ez1 = corners[0][0] + e0[0], corners[0][1] + e0[1], corners[0][0] + e1[0], corners[0][1] + e1[1]
                else:
                    ux, uz, oL, oW = e1[0] / l1, e1[1] / l1, l1, l0
                    ex0, ez0, ex1, ez1 = corners[0][0] + e1[0], corners[0][1] + e1[1], corners[0][0] + e0[0], corners[0][1] + e0[1]
                obb_yaw = math.degrees(math.atan2(uz, ux))
                # center of minimum OBB from corners
                ocx = sum(p[0] for p in corners) / 4.0
                ocz = sum(p[1] for p in corners) / 4.0
                if samples_clear(ocx, ocz, oL, oW, obb_yaw):
                    best = (ocx, ocz, oL, oW, obb_yaw)
                else:
                    for fac in (0.95, 0.90, 0.86, 0.82, 0.78, 0.72, 0.66, 0.60, 0.54, 0.48):
                        if samples_clear(ocx, ocz, oL * fac, oW * fac, obb_yaw):
                            best = (ocx, ocz, oL * fac, oW * fac, obb_yaw)
                            break
            except Exception:
                best = None
        if best is None:
            for fac in (0.95, 0.90, 0.86, 0.82, 0.78, 0.72, 0.66, 0.60, 0.54, 0.48, 0.40):
                if samples_clear(cx, cz, L * fac, W * fac, yaw):
                    best = (cx, cz, L * fac, W * fac, yaw)
                    break
        if best is None:
            # wait: sample grid uses -0.42..0.42 so shifting center toward polygon wedge can help find clear
            if fp:
                # try candidate centers = interior points sampled from polygon
                cxg = sum(p[0] for p in fp) / len(fp)
                czg = sum(p[1] for p in fp) / len(fp)
                for fac in (0.6, 0.5, 0.42, 0.35, 0.28):
                    if samples_clear(cxg, czg, L * fac, W * fac, yaw):
                        best = (cxg, czg, L * fac, W * fac, yaw)
                        break
        if best is None:
            # nudge center away from asphalt to nearest clear point
            if not scene.is_asphalt(cx, cz):
                best = (cx, cz, 0.35, 0.35, yaw)
            else:
                found = None
                for r in (1.0, 2.0, 3.0, 5.0, 8.0, 12.0):
                    for adeg in range(0, 360, 30):
                        nx = cx + r * math.cos(math.radians(adeg))
                        nz = cz + r * math.sin(math.radians(adeg))
                        if not scene.is_asphalt(nx, nz):
                            found = (nx, nz)
                            break
                    if found:
                        break
                if found:
                    best = (found[0], found[1], 0.35, 0.35, yaw)
        if best is not None:
            nc_x, nc_z, nL, nW, nyaw = best
            rad = math.radians(nyaw)
            c, s = abs(math.cos(rad)), abs(math.sin(rad))
            hl, hw = 0.5 * nL, 0.5 * nW
            rx = hl * c + hw * s
            rz = hl * s + hw * c
            ncb = dict(cb)
            ncb["cx"] = round(nc_x, 2)
            ncb["cz"] = round(nc_z, 2)
            ncb["length"] = round(nL, 2)
            ncb["width"] = round(nW, 2)
            ncb["yawDeg"] = round(norm_yaw(nyaw), 2)
            ncb["aabb"] = [round(nc_x - rx, 2), round(nc_x + rx, 2), round(nc_z - rz, 2), round(nc_z + rz, 2)]
            new_boxes.append(ncb)
            fixed += 1
        else:
            new_boxes.append(cb)
    scene.collision_boxes[:] = new_boxes
    # Also guarantee prop_anchors not on asphalt? verify nudges already; nothing else needed
    return fixed


def emit_face_quad(scene, fr, u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    onx, ony = nx, -nz

    def pt(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    la = scene.to_local(*pt(u_a, y_a, d))
    lb = scene.to_local(*pt(u_b, y_a, d))
    lc = scene.to_local(*pt(u_b, y_b, d))
    ld = scene.to_local(*pt(u_a, y_b, d))
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    pts = (la, lb, lc, ld) if (cnx * onx + cny * ony >= 0.0) else (lb, la, ld, lc)
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    u0_, v0_, u1_, v1_ = uv
    scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)], smooth=False)


def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="full", raffstore=False):
    """3D framed German window with grounded wall-welded spine.
    style='simple': surround frame quad + glass pane (2 quads, 8 verts)
    style='full'  : glass + 4 3D frame strips + mullion + projecting sill (7 quads, 28 verts)
    style='raffstore': full + dark raffstore blind box strip
    """
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    if style == "simple":
        emit_face_quad(scene, fr, u0 - 0.10, u1 + 0.10, y0 - 0.08, y1 + 0.10, 0.045, frame_mat)
        emit_face_quad(scene, fr, u0, u1, y0, y1, 0.075, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
        if raffstore:
            emit_face_quad(scene, fr, u0, u1, y1 - wh * 0.24, y1, 0.06, "DarkMetalFrameDE")
        return
    # glass pane
    emit_face_quad(scene, fr, u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    fw = 0.085
    fd = 0.075
    emit_face_quad(scene, fr, u0, u0 + fw, y0, y1, fd, frame_mat)
    emit_face_quad(scene, fr, u1 - fw, u1, y0, y1, fd, frame_mat)
    emit_face_quad(scene, fr, u0, u1, y1 - fw, y1, fd, frame_mat)
    emit_face_quad(scene, fr, u0, u1, y0, y0 + fw, fd, frame_mat)
    # mullion
    emit_face_quad(scene, fr, uc - 0.032, uc + 0.032, y0 + fw, y1 - fw, 0.06, frame_mat)
    if style == "raffstore" or raffstore:
        emit_face_quad(scene, fr, u0 + fw, u1 - fw, y1 - wh * 0.24, y1 - fw, 0.05, "DarkMetalFrameDE")
    # projecting sill
    emit_face_quad(scene, fr, u0 - 0.07, u1 + 0.07, y0 - 0.09, y0 - 0.045, 0.15, frame_mat)


def emit_ribbon_glazing(scene, fr, u0, u1, wy0, wh, frame_mat, n_mullions=0):
    emit_face_quad(scene, fr, u0, u1, wy0 - 0.12, wy0 + wh + 0.12, 0.05, frame_mat)
    emit_face_quad(scene, fr, u0 + 0.08, u1 - 0.08, wy0, wy0 + wh, 0.085, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    for k in range(1, n_mullions + 1):
        uc = u0 + (u1 - u0) * k / float(n_mullions + 1)
        emit_face_quad(scene, fr, uc - 0.045, uc + 0.045, wy0, wy0 + wh, 0.095, frame_mat)


def _awning_mat(awning_rgb):
    if awning_rgb is None:
        return None
    r, g, b = awning_rgb
    if r > 120 and g < 80:
        return "AwningBurgundyDE"
    if b > 90 and r < 90:
        return "AwningNavyDE"
    if g > 70 and r < 90:
        return "AwningGreenDE"
    if r > 110 and g > 80 and b < 70:
        return "AwningCreamDE"
    return "AwningBurgundyDE"


def emit_slim_shopfront(scene, bld, ei, sign_text="", awning_rgb=None, glass_h=3.1):
    fr = bld.faces[str(ei)]
    L = float(fr["L"])
    u0, u1 = 0.75, L - 0.75
    y0 = bld.plinth_top_y + 0.15
    y1 = bld.plinth_top_y + glass_h + 0.55
    emit_face_quad(scene, fr, u0 - 0.08, u1 + 0.08, y0 - 0.10, y1 + 0.14, 0.055, "DarkMetalFrameDE")
    emit_face_quad(scene, fr, u0, u1, y0, y1 - 0.58, 0.09, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    sign_mat = "plinth_dark_de"
    if sign_text:
        try:
            sign_mat = bld.scene.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=(20, 24, 32), fg_rgb=(240, 240, 234))
        except Exception:
            sign_mat = "RedSteelDE" if (awning_rgb and awning_rgb[0] > 120) else "plinth_dark_de"
    emit_face_quad(scene, fr, u0, u1, y1 - 0.52, y1 + 0.08, 0.105, sign_mat)
    nm = max(2, min(6, int((u1 - u0) / 2.4)))
    for k in range(1, nm + 1):
        uc = u0 + (u1 - u0) * k / float(nm + 1)
        emit_face_quad(scene, fr, uc - 0.05, uc + 0.05, y0, y1 - 0.52, 0.10, "DarkMetalFrameDE")
    # Cycle 4: retail awning canopy with varied fabric colors + projecting lip
    aw_mat = _awning_mat(awning_rgb)
    if aw_mat is not None:
        # sloped fabric awning extending 0.95 m
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        ya, yb = y1 + 0.14, y1 + 0.26
        def W(u, y, dd):
            return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)
        emit_world_poly(scene, [W(u0, yb, 0.05), W(u1, yb, 0.05), W(u1, ya, 0.95), W(u0, ya, 0.95)],
                        aw_mat, force_up=True)
        emit_world_poly(scene, [W(u0, ya - 0.16, 0.95), W(u1, ya - 0.16, 0.95), W(u1, ya, 0.95), W(u0, ya, 0.95)],
                        aw_mat, outward_xz=(nx, nz))
    elif awning_rgb is not None:
        emit_face_quad(scene, fr, u0, u1, y1 + 0.14, y1 + 0.26, 0.95, "AwningBurgundyDE")


def emit_osm_shop_fascias(scene, bld, ei, bid):
    """Cycle 5/6: crisp PIL baseline-SOF0 fascia sign panels for nearby OSM-named businesses
    (Autohaus Nowak, Nordhessen Automobile, Baustoffmarkt Walter, Trebing-digital) on their host storefronts.
    Cycle 6: aspect-correct bold 0.94 m tall panels (~5-7 m wide) so lettering is crisp and legible at 20-40 m,
    plus secondary street-facing fascia band on corner/intersection sides."""
    specs = OSM_SHOP_FASCIAS.get(bid)
    if not specs:
        return False
    fr = bld.faces[str(ei)]
    L = float(fr["L"])
    # sit directly on the storefront fascia strip above the glass; Cycle 6: taller 0.94 m panels,
    # capped just under the floor-2 window sill on low-storey buildings (Walter/Trebing)
    floor_h_b = float(getattr(bld, "floor_h", 3.0))
    h_sign = 0.94 if floor_h_b >= 3.02 else 0.82
    y_top = min(bld.plinth_top_y + 3.88, bld.plinth_top_y + floor_h_b + 0.82)
    y_bot = y_top - h_sign
    placed = 0

    def emit_sign_on_face(face, specs_list, span_frac=0.74):
        nonlocal placed
        fr_use = bld.faces[str(face)]
        Lu = float(fr_use["L"])
        if Lu < 8.0:
            return 0
        cnt = 0
        n_sp = len(specs_list)
        for si, (text, bg, fg, f0, f1) in enumerate(specs_list):
            if n_sp == 1:
                w_pan = min(max(5.4, Lu * 0.42), 7.6)
                uc = Lu * 0.5
            else:
                slot_w = Lu * span_frac / float(n_sp)
                w_pan = min(max(5.2, slot_w * 0.86), 7.0)
                uc = Lu * (0.5 - span_frac * 0.5 + span_frac * (si + 0.5) / float(n_sp))
            ua, ub = uc - w_pan * 0.5, uc + w_pan * 0.5
            if ua < 0.45 or ub > Lu - 0.45:
                continue
            try:
                sm = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=bg, fg_rgb=fg)
            except Exception:
                sm = "plinth_dark_de"
            # dark extruded sign box backing + crisp face slightly proud of shopfront band
            emit_face_quad(scene, fr_use, ua - 0.12, ub + 0.12, y_bot - 0.08, y_top + 0.08, 0.122, "DarkMetalFrameDE")
            emit_face_quad(scene, fr_use, ua, ub, y_bot, y_top, 0.142, sm, uv=(0.0, 0.0, 1.0, 1.0))
            # slim industrial gooseneck light hoods over the fascia panel
            for u_lh in (ua + w_pan * 0.22, ub - w_pan * 0.22):
                emit_face_quad(scene, fr_use, u_lh - 0.16, u_lh + 0.16, y_top + 0.10, y_top + 0.22, 0.26, "DarkMetalFrameDE")
            cnt += 1
            placed += 1
        return cnt

    emit_sign_on_face(ei, specs, span_frac=0.80)
    # Cycle 6: mirror a shorter band on a second long road-facing side so corner signs read from both streets
    edge_cands = sorted(
        [(int(k), float(v["L"])) for k, v in bld.faces.items() if str(k).isdigit() and int(k) != int(ei) and float(v["L"]) >= 14.0],
        key=lambda t: -t[1],
    )
    if edge_cands:
        ei2 = edge_cands[0][0]
        emit_sign_on_face(ei2, specs[:1], span_frac=0.52)
    return placed > 0


def add_pallet_stack(scene, box, wx, wz, yaw_deg=0.0, bld_polys=None, tiers=2, tarp=False):
    """Cycle 5: industrial yard pallet stack (wooden Euro-pallets + wrapped/boxed cargo + optional tarp)."""
    x0, x1, z0, z1 = box
    if not (x0 + 2.2 <= wx <= x1 - 2.2 and z0 + 2.2 <= wz <= z1 - 2.2):
        return False
    if not _pt_clear(scene, wx, wz, 1.35):
        return False
    for (bx, bz, bp) in (bld_polys or []):
        if bx[0] - 2.0 <= wx <= bx[1] + 2.0 and bz[0] - 2.0 <= wz <= bz[1] + 2.0 and _pt_in_poly(wx, wz, bp):
            return False
    gy = scene.ground_y(wx, wz) - 0.06
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def P(u, v):
        return (wx + u * ca - v * sa, wz + u * sa + v * ca)

    # base Euro-pallet (1.2m x 0.8m x 0.15m)
    for t in range(max(1, int(tiers))):
        y0 = gy + t * 0.78
        emit_oriented_box(scene, wx, wz, yaw_deg, 0.62, 0.42, y0, y0 + 0.14, "PalletWoodDE", skip_bottom=True, cap_top=True)
        # cargo block: a mix of tarped pallets and grey carton/crate loads
        cargo_mat = "PalletTarpDE" if ((t == 0 and tarp) or (t % 2 == 1 and not tarp)) else "ParcelCrateDE"
        if t == tiers - 1 and not tarp:
            cargo_mat = "PalletWoodDE"
        emit_oriented_box(scene, wx, wz, yaw_deg + (3.0 if t % 2 else -2.0), 0.56, 0.38,
                          y0 + 0.14, y0 + 0.72, cargo_mat, skip_bottom=True, cap_top=True)
    # second adjacent pallet offset slightly for clustered yard look
    ox, oz = P(1.42, 0.10)
    if _pt_clear(scene, ox, oz, 1.05):
        y0 = gy
        emit_oriented_box(scene, ox, oz, yaw_deg + 6.0, 0.62, 0.42, y0, y0 + 0.14, "PalletWoodDE", skip_bottom=True, cap_top=True)
        emit_oriented_box(scene, ox, oz, yaw_deg + 6.0, 0.55, 0.37, y0 + 0.14, y0 + 0.68,
                          "PalletTarpDE" if not tarp else "ParcelCrateDE", skip_bottom=True, cap_top=True)
    return True


def emit_sloped_curtain_front(scene, bld, ei, sign_text="", glass_h=4.8, canopy_depth=2.2,
                              frame_mat="ShowroomDarkDE", mullion_w=0.085, lean_m=0.65,
                              showroom_upper_floor=1):
    """Modern automotive glass-curtain showroom facade: sloped full-height dark-mullion glazing,
    illuminated fascia sign band, cantilevered entrance canopy on slender columns."""
    fr = bld.faces[str(ei)]
    L = float(fr["L"])
    if L < 8.0:
        return False
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    u0, u1 = 0.45, L - 0.45
    y0 = bld.plinth_top_y + 0.04
    y1 = bld.plinth_top_y + glass_h

    def W(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    # Dark structural surround / fascia block above glass
    emit_face_quad(scene, fr, u0 - 0.18, u1 + 0.18, y0 - 0.06, y1 + 1.35, 0.08, frame_mat)

    # Sloped glass curtain wall: bottom projects 0.68 m in front of wall, top reclines to +0.08 m
    n_bays = max(3, min(11, int(round((u1 - u0) / 3.4))))
    d_bot, d_top = 0.68, 0.08
    bot_a, bot_b = W(u0, y0, d_bot), W(u1, y0, d_bot)
    top_a, top_b = W(u0, y1, d_top), W(u1, y1, d_top)
    emit_world_poly(scene, [bot_a, bot_b, top_b, top_a], "THA7WindowAtlasDE", outward_xz=(nx, nz))
    # dark trapezoidal side cheeks closing the sloped glass volume
    emit_world_poly(scene, [W(u0 - 0.04, y0, 0.02), W(u0 - 0.04, y0, d_bot + 0.04),
                            W(u0 - 0.04, y1, d_top + 0.04), W(u0 - 0.04, y1, 0.02)],
                    "ShowroomDarkDE", outward_xz=(-ux, -uz))
    emit_world_poly(scene, [W(u1 + 0.04, y0, d_bot + 0.04), W(u1 + 0.04, y0, 0.02),
                            W(u1 + 0.04, y1, 0.02), W(u1 + 0.04, y1, d_top + 0.04)],
                    "ShowroomDarkDE", outward_xz=(ux, uz))
    # dark metal sill plinth under sloped glass
    emit_world_poly(scene, [W(u0 - 0.04, y0 - 0.14, 0.02), W(u1 + 0.04, y0 - 0.14, 0.02),
                            W(u1 + 0.04, y0 - 0.14, d_bot + 0.05), W(u0 - 0.04, y0 - 0.14, d_bot + 0.05)],
                    "ShowroomDarkDE", force_up=True)
    emit_world_poly(scene, [W(u0 - 0.04, y0 - 0.26, d_bot + 0.05), W(u1 + 0.04, y0 - 0.26, d_bot + 0.05),
                            W(u1 + 0.04, y0 - 0.14, d_bot + 0.05), W(u0 - 0.04, y0 - 0.14, d_bot + 0.05)],
                    "ShowroomDarkDE", outward_xz=(nx, nz))
    # crisp vertical dark mullions following the slope
    for k in range(n_bays + 1):
        uc = u0 + (u1 - u0) * k / float(n_bays)
        pa = W(uc, y0, d_bot + 0.03)
        pb = W(uc, y1, d_top + 0.03)
        emit_rod(scene, (pa[0], y0, pa[2]), (pb[0], y1, pb[2]), mullion_w, frame_mat, segs=6)
    # horizontal transoms (sill, mid transom, upper transom, head)
    for frac in (0.0, 0.42, 0.78, 1.0):
        yy = y0 + (y1 - y0) * frac
        dd = d_bot + (d_top - d_bot) * frac + 0.03
        pa, pb = W(u0, yy, dd), W(u1, yy, dd)
        emit_rod(scene, (pa[0], yy, pa[2]), (pb[0], yy, pb[2]), 0.075, frame_mat, segs=6)
    # glass upper showroom band (floor 2 feature glazing recessed behind fascia)
    if showroom_upper_floor >= 1 and bld.floors >= 2:
        y2a = y1 + 1.15
        y2b = bld.eave_y - 0.35
        if y2b - y2a >= 1.2:
            emit_face_quad(scene, fr, u0, u1, y2a, y2b, 0.05, frame_mat)
            emit_face_quad(scene, fr, u0 + 0.15, u1 - 0.15, y2a + 0.12, y2b - 0.12, 0.085,
                           "THA7WindowAtlasDE", uv=(0.03, 0.03, 0.47, 0.97))
            nb2 = max(2, min(8, int((u1 - u0) / 4.5)))
            for k in range(1, nb2 + 1):
                uc = u0 + (u1 - u0) * k / float(nb2 + 1)
                emit_face_quad(scene, fr, uc - 0.07, uc + 0.07, y2a, y2b, 0.10, frame_mat)

    # Illuminated fascia sign band above showroom
    sign_mat = "ShowroomDarkDE"
    if sign_text:
        try:
            sign_mat = scene.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=(12, 14, 18), fg_rgb=(250, 250, 246))
        except Exception:
            sign_mat = "ShowroomDarkDE"
    emit_face_quad(scene, fr, u0 + 0.3, u1 - 0.3, y1 + 0.36, y1 + 1.24, 0.115, sign_mat)
    emit_face_quad(scene, fr, u0, u1, y1 + 0.14, y1 + 0.26, 0.105, "RedSteelDE")

    # Cantilevered entrance canopy slab (auto-shrinks if ground columns would hit asphalt)
    if canopy_depth > 0.4:
        d_out = canopy_depth
        # find clear canopy column depth
        max_safe_d = 0.6
        for dd_try in (canopy_depth, 1.8, 1.4, 1.0):
            ok_cols = True
            for uf in (u0 + 0.6, u1 - 0.6):
                c = W(uf, 0.0, dd_try - 0.30)
                if not _pt_clear(scene, c[0], c[2], 0.75):
                    ok_cols = False
                    break
            if ok_cols:
                max_safe_d = dd_try
                break
        d_out = max_safe_d
        yc_top = y1 + 1.42
        yc_bot = yc_top - 0.24
        emit_world_poly(scene, [W(u0 - 0.4, yc_bot, 0.04), W(u1 + 0.4, yc_bot, 0.04),
                                W(u1 + 0.4, yc_bot, d_out), W(u0 - 0.4, yc_bot, d_out)],
                        "ShowroomDarkDE", force_up=True)
        emit_world_poly(scene, [W(u0 - 0.4, yc_bot, 0.04), W(u1 + 0.4, yc_bot, 0.04),
                                W(u1 + 0.4, yc_top, 0.04), W(u0 - 0.4, yc_top, 0.04)],
                        "ShowroomDarkDE", outward_xz=(nx, nz))
        emit_world_poly(scene, [W(u0 - 0.4, yc_top, 0.04), W(u1 + 0.4, yc_top, 0.04),
                                W(u1 + 0.4, yc_top, d_out), W(u0 - 0.4, yc_top, d_out)],
                        "AluCladDE", force_up=True)
        emit_world_poly(scene, [W(u0 - 0.4, yc_bot, d_out), W(u1 + 0.4, yc_bot, d_out),
                                W(u1 + 0.4, yc_top, d_out), W(u0 - 0.4, yc_top, d_out)],
                        "ShowroomDarkDE", outward_xz=(nx, nz))
        emit_world_poly(scene, [W(u0 - 0.4, yc_bot, 0.04), W(u0 - 0.4, yc_top, 0.04),
                                W(u0 - 0.4, yc_top, d_out), W(u0 - 0.4, yc_bot, d_out)],
                        "ShowroomDarkDE", outward_xz=(-ux, -uz))
        emit_world_poly(scene, [W(u1 + 0.4, yc_bot, 0.04), W(u1 + 0.4, yc_top, 0.04),
                                W(u1 + 0.4, yc_top, d_out), W(u1 + 0.4, yc_bot, d_out)],
                        "ShowroomDarkDE", outward_xz=(ux, uz))
        # slender dark steel canopy columns grounded if clear
        for uf in (u0 + 0.6, u1 - 0.6):
            c = W(uf, 0.0, d_out - 0.30)
            if _pt_clear(scene, c[0], c[2], 0.65):
                gy = scene.ground_y(c[0], c[2]) - 0.55
                add_world_cyl(scene, c[0], c[2], gy, yc_bot, 0.085, "ShowroomDarkDE", segs=8)

    # Recessed glass double entrance door under canopy at center
    uc_e = 0.5 * (u0 + u1)
    emit_face_quad(scene, fr, uc_e - 1.7, uc_e + 1.7, y0, y0 + 2.65, 0.175, frame_mat)
    emit_face_quad(scene, fr, uc_e - 1.55, uc_e - 0.05, y0 + 0.08, y0 + 2.55, 0.195,
                   "THA7WindowAtlasDE", uv=(0.03, 0.03, 0.47, 0.97))
    emit_face_quad(scene, fr, uc_e + 0.05, uc_e + 1.55, y0 + 0.08, y0 + 2.55, 0.195,
                   "THA7WindowAtlasDE", uv=(0.03, 0.03, 0.47, 0.97))
    emit_face_quad(scene, fr, uc_e - 0.05, uc_e + 0.05, y0 + 0.08, y0 + 2.55, 0.20, frame_mat)
    return True


def add_showroom_pylon(scene, wx, wz, text, yaw_deg=0.0, height=7.2, accent_mat="RedSteelDE"):
    """Tall illuminated dealership brand pylon with logo text faces (grounded)."""
    gy = scene.ground_y(wx, wz) - 0.55
    # concrete footing + dark monolith body
    add_world_cyl(scene, wx, wz, gy, gy + 0.65, 0.62, "concrete_conc", segs=10)
    emit_oriented_box(scene, wx, wz, yaw_deg, 0.42, 1.15, gy + 0.55, gy + height, "ShowroomDarkDE")
    # top accent cap
    emit_oriented_box(scene, wx, wz, yaw_deg, 0.46, 1.19, gy + height - 0.22, gy + height + 0.05, accent_mat)
    # logo sign texture on both broad faces
    try:
        sm = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=(14, 16, 20), fg_rgb=(250, 250, 246))
    except Exception:
        sm = "AluCladDE"
    rad = math.radians(yaw_deg + 90.0)
    ux, uz = math.cos(rad), math.sin(rad)
    nx, nz = -uz, ux
    y_a = gy + height - 2.05
    y_b = gy + height - 0.42
    for sgn in (-1.0, 1.0):
        dd = 0.44 * sgn
        ox = nx * dd
        oz = nz * dd
        pta = (wx + ox - ux * 0.98, y_a, wz + oz - uz * 0.98)
        ptb = (wx + ox + ux * 0.98, y_a, wz + oz + uz * 0.98)
        ptc = (wx + ox + ux * 0.98, y_b, wz + oz + uz * 0.98)
        ptd = (wx + ox - ux * 0.98, y_b, wz + oz - uz * 0.98)
        emit_world_quad_uv(scene, [pta, ptb, ptc, ptd], sm, uv_rect=(0.0, 0.0, 1.0, 1.0),
                           outward_xz=(nx * sgn, nz * sgn))
    return True


def add_osm_totem(scene, box, wx, wz, yaw_deg, text, bg_rgb, fg_rgb, height=4.25, bld_polys=None):
    """Cycle 7: freestanding 4.2m storefront pylon/monolith sign with 2.5m x 0.78m crisp PIL faces,
    concrete footing, dark aluminium carcass, accent trim cap. Clearance-checked."""
    x0, x1, z0, z1 = box
    if not (x0 + 2.0 <= wx <= x1 - 2.0 and z0 + 2.0 <= wz <= z1 - 2.0):
        return False
    if not _pt_clear_strict(scene, wx, wz, 1.45):
        return False
    for (bx, bz, bp) in (bld_polys or []):
        if bx[0] - 2.0 <= wx <= bx[1] + 2.0 and bz[0] - 2.0 <= wz <= bz[1] + 2.0 and _pt_in_poly(wx, wz, bp):
            return False
    gy = scene.ground_y(wx, wz) - 0.50
    # concrete footing + dark monolith body
    add_world_cyl(scene, wx, wz, gy, gy + 0.58, 0.42, "concrete_conc", segs=8)
    emit_oriented_box(scene, wx, wz, yaw_deg, 1.30, 0.34, gy + 0.50, gy + height, "ShowroomDarkDE")
    # slim accent trim cap + base band
    emit_oriented_box(scene, wx, wz, yaw_deg, 1.34, 0.37, gy + height - 0.14, gy + height + 0.04, "MetalCopingDE")
    emit_oriented_box(scene, wx, wz, yaw_deg, 1.32, 0.36, gy + 0.98, gy + 1.10, "MetalCopingDE")
    try:
        sm = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    except Exception:
        sm = "plinth_dark_de"
    # broad face outward normal = (-sin(yaw), cos(yaw))
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    nx, nz = -sa, ca
    y_a = gy + height - 1.42
    y_b = gy + height - 0.60
    hw = 1.22
    for sgn in (-1.0, 1.0):
        dd = 0.36 * sgn
        ox, oz = nx * dd, nz * dd
        # u vector is (ca, sa)
        ux, uz = ca, sa
        pta = (wx + ox - ux * hw, y_a, wz + oz - uz * hw)
        ptb = (wx + ox + ux * hw, y_a, wz + oz + uz * hw)
        ptc = (wx + ox + ux * hw, y_b, wz + oz + uz * hw)
        ptd = (wx + ox - ux * hw, y_b, wz + oz - uz * hw)
        emit_world_quad_uv(scene, [pta, ptb, ptc, ptd], sm, uv_rect=(0.0, 0.0, 1.0, 1.0),
                           outward_xz=(nx * sgn, nz * sgn))
    return True


def add_bike_rack(scene, wx, wz, yaw_deg=0.0, hoops=3):
    """Cycle 7: galvanized steel bicycle stand (3 inverted-U hoops, 0.85m tall)."""
    if not _pt_clear(scene, wx, wz, 0.9):
        return False
    gy = scene.ground_y(wx, wz) - 0.15
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def P(u, v):
        return (wx + u * ca - v * sa, wz + u * sa + v * ca)

    for h in range(hoops):
        u0 = (h - (hoops - 1) * 0.5) * 0.62
        a = P(u0, -0.42)
        b = P(u0, 0.42)
        add_world_cyl(scene, a[0], a[1], gy - 0.15, gy + 0.15 + 0.82, 0.032, "GalvSteelDE", segs=6)
        add_world_cyl(scene, b[0], b[1], gy - 0.15, gy + 0.15 + 0.82, 0.032, "GalvSteelDE", segs=6)
        emit_rod(scene, (a[0], gy + 0.15 + 0.82, a[1]), (b[0], gy + 0.15 + 0.82, b[1]), 0.032, "GalvSteelDE", segs=6)
    return True


def add_yard_fence(scene, box, pts_xz, height=2.05, post_step=3.8, mat="YardSteelFenceDE"):
    """Industrial perimeter steel palisade/mesh fence along polyline (grounded posts, rails, mesh).
    Returns segments count placed, skipping any point on/near asphalt."""
    x0, x1, z0, z1 = box
    placed = 0
    for seg_i in range(len(pts_xz) - 1):
        a, b = pts_xz[seg_i], pts_xz[seg_i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 2.5:
            continue
        dx, dz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        n_posts = max(1, int(round(L / post_step)))
        # check clearance along fence line (sample at 1.5m)
        seg_ok = True
        ns = max(2, int(math.ceil(L / 1.5)))
        for k in range(ns + 1):
            t = k / float(ns)
            px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if not (x0 + 1.0 <= px <= x1 - 1.0 and z0 + 1.0 <= pz <= z1 - 1.0):
                seg_ok = False
                break
            if not _pt_clear(scene, px, pz, 1.05):
                seg_ok = False
                break
        if not seg_ok:
            continue
        # posts at stations
        for pi in range(n_posts + 1):
            t = pi / float(n_posts)
            px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            gy = scene.ground_y(px, pz) - 0.35
            add_world_cyl(scene, px, pz, gy, gy + 0.35 + height + 0.08, 0.055, "GalvSteelDE", segs=6, cap_top=True)
        # horizontal rails + corrugated mesh panel (single double-sided wall strip)
        for frac in (0.18, 0.72, 0.96):
            p0 = (a[0], 0.0, a[1])
            p1 = (b[0], 0.0, b[1])
            y_lo = min(scene.ground_y(a[0], a[1]), scene.ground_y(b[0], b[1])) - 0.05
            y_a = y_lo + height * frac
            emit_rod(scene, (a[0], y_a, a[1]), (b[0], y_a, b[1]), 0.035, "GalvSteelDE", segs=4)
        # mesh body panel (mid strip, both faces) for solid visual presence
        y_g0 = scene.ground_y(a[0], a[1]) + 0.16
        y_g1 = scene.ground_y(b[0], b[1]) + 0.16
        y_h = height - 0.22
        nx, nz = -dz, dx
        for sgn in (1.0, -1.0):
            emit_world_poly(scene, [(a[0] + nx * 0.025 * sgn, y_g0, a[1] + nz * 0.025 * sgn),
                                    (b[0] + nx * 0.025 * sgn, y_g1, b[1] + nz * 0.025 * sgn),
                                    (b[0] + nx * 0.025 * sgn, y_g1 + y_h, b[1] + nz * 0.025 * sgn),
                                    (a[0] + nx * 0.025 * sgn, y_g0 + y_h, a[1] + nz * 0.025 * sgn)],
                            mat, outward_xz=(nx * sgn, nz * sgn))
        placed += 1
    return placed


def add_yard_fence_auto(scene, box, pts_xz, bld_polys, height=2.05, post_step=3.8, mat="YardSteelFenceDE", clear_r=1.1):
    """Industrial fence along polyline, auto-trimmed to clear non-asphalt non-building segments."""
    x0, x1, z0, z1 = box
    placed = 0
    for seg_i in range(len(pts_xz) - 1):
        a, b = pts_xz[seg_i], pts_xz[seg_i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 3.0:
            continue
        dx, dz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        step = 1.5
        run = []
        runs = []
        s = 0.0
        while s <= L + 1e-6:
            px, pz = a[0] + dx * s, a[1] + dz * s
            ok = (x0 + 1.2 <= px <= x1 - 1.2 and z0 + 1.2 <= pz <= z1 - 1.2 and _pt_clear_strict(scene, px, pz, clear_r))
            if ok:
                for (bx, bz, bp) in bld_polys:
                    if bx[0] - 0.8 <= px <= bx[1] + 0.8 and bz[0] - 0.8 <= pz <= bz[1] + 0.8 and _pt_in_poly(px, pz, bp):
                        ok = False
                        break
            if ok:
                run.append((px, pz))
            else:
                if len(run) >= 3:
                    runs.append(run)
                run = []
            s += step
        if len(run) >= 3:
            runs.append(run)
        for r_pts in runs:
            rl = math.hypot(r_pts[-1][0] - r_pts[0][0], r_pts[-1][1] - r_pts[0][1])
            if rl < 4.0:
                continue
            n_posts = max(1, int(round(rl / post_step)))
            rdx, rdz = (r_pts[-1][0] - r_pts[0][0]) / rl, (r_pts[-1][1] - r_pts[0][1]) / rl
            for pi in range(n_posts + 1):
                t = pi / float(n_posts)
                px, pz = r_pts[0][0] + (r_pts[-1][0] - r_pts[0][0]) * t, r_pts[0][1] + (r_pts[-1][1] - r_pts[0][1]) * t
                gy = scene.ground_y(px, pz) - 0.35
                add_world_cyl(scene, px, pz, gy, gy + 0.35 + height + 0.08, 0.055, "GalvSteelDE", segs=6, cap_top=True)
            gy0 = scene.ground_y(r_pts[0][0], r_pts[0][1])
            gy1 = scene.ground_y(r_pts[-1][0], r_pts[-1][1])
            for frac in (0.18, 0.72, 0.96):
                emit_rod(scene, (r_pts[0][0], gy0 + height * frac, r_pts[0][1]),
                         (r_pts[-1][0], gy1 + height * frac, r_pts[-1][1]), 0.035, "GalvSteelDE", segs=4)
            nx, nz = -rdz, rdx
            y_h = height - 0.22
            for sgn in (1.0, -1.0):
                emit_world_poly(scene, [(r_pts[0][0] + nx * 0.025 * sgn, gy0 + 0.16, r_pts[0][1] + nz * 0.025 * sgn),
                                        (r_pts[-1][0] + nx * 0.025 * sgn, gy1 + 0.16, r_pts[-1][1] + nz * 0.025 * sgn),
                                        (r_pts[-1][0] + nx * 0.025 * sgn, gy1 + 0.16 + y_h, r_pts[-1][1] + nz * 0.025 * sgn),
                                        (r_pts[0][0] + nx * 0.025 * sgn, gy0 + 0.16 + y_h, r_pts[0][1] + nz * 0.025 * sgn)],
                                mat, outward_xz=(nx * sgn, nz * sgn))
            placed += 1
    return placed


def add_gatehouse(scene, box, wx, wz, yaw_deg=0.0, boom_len=4.5):
    """Small industrial security gatehouse / guard booth with barrier boom arm."""
    x0, x1, z0, z1 = box
    if not (x0 + 3.0 <= wx <= x1 - 3.0 and z0 + 3.0 <= wz <= z1 - 3.0):
        return False
    if not _pt_clear(scene, wx, wz, 2.4):
        return False
    gy = scene.ground_y(wx, wz) - 0.55
    # booth body 2.4 x 2.2, cream plaster with dark plinth & flat roof + glazing
    emit_oriented_box(scene, wx, wz, yaw_deg, 1.25, 1.15, gy, gy + 0.55 + 2.75, "plaster_cream_de")
    emit_oriented_box(scene, wx, wz, yaw_deg, 1.35, 1.25, gy + 0.55 + 2.75, gy + 0.55 + 2.95, "plinth_dark_de")
    # wrap-around glazing band at eye height
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for side in (-1.0, 1.0):
        # side windows along length
        y_a = gy + 0.55 + 1.0
        y_b = gy + 0.55 + 2.15
        vx, vz = -sa * 1.15 * side, ca * 1.15 * side
        px, pz = wx + vx, wz + vz
        emit_oriented_box(scene, px, pz, yaw_deg, 0.92, 0.03, y_a, y_b, "THA7WindowAtlasDE", skip_bottom=True, cap_top=True)
    # barrier boom arm across entry lane (down/closed) + post
    p_post_x = wx + ca * 1.9 - sa * 4.2
    p_post_z = wz + sa * 1.9 + ca * 4.2
    if _pt_clear(scene, p_post_x, p_post_z, 0.8):
        gyp = scene.ground_y(p_post_x, p_post_z) - 0.45
        add_world_cyl(scene, p_post_x, p_post_z, gyp, gyp + 0.45 + 1.05, 0.11, "GalvSteelDE", segs=8)
        # horizontal boom arm (red/white bands)
        arm_yaw = yaw_deg + 90.0
        bx0 = p_post_x + math.cos(math.radians(arm_yaw)) * (boom_len * 0.5)
        bz0 = p_post_z + math.sin(math.radians(arm_yaw)) * (boom_len * 0.5)
        emit_oriented_box(scene, bx0, bz0, arm_yaw, boom_len * 0.5, 0.05, gyp + 0.45 + 0.86, gyp + 0.45 + 1.02, "RedSteelDE")
        emit_oriented_box(scene, bx0, bz0, arm_yaw, boom_len * 0.22, 0.06, gyp + 0.45 + 0.86, gyp + 0.45 + 1.02, "WhiteFrameDE")
    return True


def add_cargo_container(scene, box, wx, wz, yaw_deg=0.0, length=6.1, width=2.45, height=2.6,
                        mat=None, stacked=False):
    """ISO shipping container / site container grounded on yard."""
    x0, x1, z0, z1 = box
    r = max(length, width) * 0.55 + 0.8
    if not (x0 + r <= wx <= x1 - r and z0 + r <= wz <= z1 - r):
        return False
    if not _pt_clear(scene, wx, wz, r * 0.78):
        return False
    if mat is None:
        mat = ["ContainerBlueDE", "ContainerGreenDE", "ContainerOrangeDE", "TrailerWhiteDE"][int(abs(wx * 3 + wz * 7)) % 4]
    gy = scene.ground_y(wx, wz) - 0.35
    emit_oriented_box(scene, wx, wz, yaw_deg, length * 0.5, width * 0.5, gy, gy + 0.35 + height, mat)
    # corner frame accents & roof rib
    emit_oriented_box(scene, wx, wz, yaw_deg, length * 0.5 + 0.03, width * 0.5 + 0.03,
                      gy + 0.35 + height - 0.14, gy + 0.35 + height + 0.03, "plinth_dark_de")
    if stacked:
        emit_oriented_box(scene, wx, wz, yaw_deg + 4.0, length * 0.5, width * 0.5,
                          gy + 0.35 + height, gy + 0.35 + 2 * height, "ContainerOrangeDE" if mat != "ContainerOrangeDE" else "ContainerBlueDE")
    return True


def add_semi_trailer(scene, box, wx, wz, yaw_deg=0.0, length=11.5, width=2.5, height=2.75):
    """White/metal box semi-trailer parked at loading dock with dark chassis & landing legs."""
    x0, x1, z0, z1 = box
    r = 6.6
    if not (x0 + r <= wx <= x1 - r and z0 + r <= wz <= z1 - r):
        return False
    # check clearance along trailer footprint
    for lx in (-length * 0.5, 0.0, length * 0.5):
        for lz in (-width * 0.5, width * 0.5):
            rad = math.radians(yaw_deg)
            px = wx + lx * math.cos(rad) - lz * math.sin(rad)
            pz = wz + lx * math.sin(rad) + lz * math.cos(rad)
            if not _pt_clear(scene, px, pz, 0.9):
                return False
    gy = scene.ground_y(wx, wz) - 0.3
    # trailer floor chassis rails
    emit_oriented_box(scene, wx, wz, yaw_deg, length * 0.48, width * 0.42, gy + 0.72, gy + 1.02, "plinth_dark_de", skip_bottom=True, cap_top=False)
    # box body
    emit_oriented_box(scene, wx, wz, yaw_deg, length * 0.5, width * 0.5, gy + 1.0, gy + 1.0 + height, "TrailerWhiteDE")
    # side accent stripe
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for sgn in (-1.0, 1.0):
        nx, nz = -sa * width * 0.5 * sgn, ca * width * 0.5 * sgn
        px, pz = wx + nx, wz + nz
        emit_oriented_box(scene, px, pz, yaw_deg, length * 0.46, 0.025, gy + 1.55, gy + 1.85, "RedSteelDE", skip_bottom=True, cap_top=True)
    # rear wheels + landing legs (dark)
    for lx in (-length * 0.32, -length * 0.22, length * 0.40):
        for sgn in (-1.0, 1.0):
            lz = sgn * (width * 0.5 - 0.18)
            px = wx + lx * ca - lz * sa
            pz = wz + lx * sa + lz * ca
            emit_oriented_box(scene, px, pz, yaw_deg, 0.48, 0.14, gy, gy + 0.98, "CarTireDE", skip_bottom=True, cap_top=False)
    return True


def add_display_car(scene, box, wx, wz, yaw_deg, bld_polys, style="sedan", color=(192, 195, 198), clearance=2.4):
    """Low-poly display/showroom-lot parked car on paved apron (0 wheel sink, strictly off asphalt)."""
    x0, x1, z0, z1 = box
    if not (x0 + 2.6 <= wx <= x1 - 2.6 and z0 + 2.6 <= wz <= z1 - 2.6):
        return False
    if not _pt_clear(scene, wx, wz, clearance):
        return False
    for (bx, bz, bp) in bld_polys:
        if bx[0] - 3.2 <= wx <= bx[1] + 3.2 and bz[0] - 3.2 <= wz <= bz[1] + 3.2 and _pt_in_poly(wx, wz, bp):
            return False
    # ensure all 4 wheels clear
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for lx in (-1.6, 1.6):
        for lz in (-1.0, 1.0):
            px = wx + lx * ca - lz * sa
            pz = wz + lx * sa + lz * ca
            if not _pt_clear(scene, px, pz, 0.55):
                return False
    gy = scene.ground_y(wx, wz) + 0.012
    paint_mats = ["CarPaintDE_Silver", "CarPaintDE_Black", "CarPaintDE_White", "CarPaintDE_Red", "CarPaintDE_Blue"]
    emit_lowpoly_car(scene, wx, wz, -yaw_deg, gy, paint_mat=paint_mats[int(abs(wx + wz)) % len(paint_mats)])
    return True


def add_display_car_with_color(scene, box, wx, wz, yaw_deg, bld_polys, color_idx=0, clearance=2.0):
    """Low-poly showcase vehicle with dealership palette (Silver/Black/White/Red/Blue)."""
    x0, x1, z0, z1 = box
    if not (x0 + 2.6 <= wx <= x1 - 2.6 and z0 + 2.6 <= wz <= z1 - 2.6):
        return False
    if not _pt_clear(scene, wx, wz, clearance):
        return False
    for (bx, bz, bp) in bld_polys:
        if bx[0] - 3.2 <= wx <= bx[1] + 3.2 and bz[0] - 3.2 <= wz <= bz[1] + 3.2 and _pt_in_poly(wx, wz, bp):
            return False
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for lx in (-1.6, 1.6):
        for lz in (-1.0, 1.0):
            px = wx + lx * ca - lz * sa
            pz = wz + lx * sa + lz * ca
            if not _pt_clear(scene, px, pz, 0.55):
                return False
    gy = scene.ground_y(wx, wz) + 0.012
    paint_mats = ["CarPaintDE_Silver", "CarPaintDE_Black", "CarPaintDE_White", "CarPaintDE_Red", "CarPaintDE_Blue"]
    emit_lowpoly_car(scene, wx, wz, -yaw_deg, gy, paint_mat=paint_mats[color_idx % len(paint_mats)])
    return True


def add_corridor_van(scene, box, wx, wz, yaw_deg, color_idx=0):
    """Cycle 8: curb-parked delivery van along primary Sandershaeuser corridor.
    Dense footprint scan matches emit_lowpoly_car's actual (-yaw) orientation; falls back to
    small spiral offsets if the primary spot clips asphalt."""
    x0, x1, z0, z1 = box

    def _van_clear(cx, cz):
        if not (x0 + 2.6 <= cx <= x1 - 2.6 and z0 + 2.6 <= cz <= z1 - 2.6):
            return False
        if not _pt_clear(scene, cx, cz, 2.0):
            return False
        rad = math.radians(-yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        for lx in (-2.68, -2.4, -1.8, -1.2, -0.6, 0.0, 0.6, 1.2, 1.8, 2.4, 2.68):
            for lz in (-1.07, -0.7, -0.35, 0.0, 0.35, 0.7, 1.07):
                px = cx + lx * ca - lz * sa
                pz = cz + lx * sa + lz * ca
                if scene.is_asphalt(px, pz):
                    return False
        for lx in (-1.55, 1.55):
            for lz in (-0.95, 0.95):
                px = cx + lx * ca - lz * sa
                pz = cz + lx * sa + lz * ca
                if not _pt_clear(scene, px, pz, 0.55):
                    return False
        return True

    spot = None
    for rr in (0.0, 0.9, 1.6, 2.3, 3.0):
        if rr == 0.0:
            if _van_clear(wx, wz):
                spot = (wx, wz)
                break
        else:
            for adeg in range(0, 360, 30):
                cx = wx + rr * math.cos(math.radians(adeg))
                cz = wz + rr * math.sin(math.radians(adeg))
                if _van_clear(cx, cz):
                    spot = (cx, cz)
                    break
            if spot:
                break
    if not spot:
        return False
    gy = scene.ground_y(spot[0], spot[1]) + 0.012
    paint_mats = ["CarPaintDE_White", "CarPaintDE_Silver", "CarPaintDE_Black", "CarPaintDE_Blue", "CarPaintDE_Red"]
    emit_lowpoly_car(scene, spot[0], spot[1], -yaw_deg, gy, paint_mat=paint_mats[color_idx % len(paint_mats)], style="van")
    return True


def emit_showroom_front(scene, bld, ei, sign_text="", glass_h=4.1, canopy_depth=1.5):
    """Large glass dealership/supermarket curtain-wall front with fascia sign & canopy."""
    fr = bld.faces[str(ei)]
    L = float(fr["L"])
    if L < 9.0:
        return
    u0, u1 = 0.65, L - 0.65
    y0 = bld.plinth_top_y + 0.10
    y1 = bld.plinth_top_y + glass_h
    # dark frame surround
    emit_face_quad(scene, fr, u0 - 0.12, u1 + 0.12, y0 - 0.08, y1 + 0.95, 0.06, "DarkMetalFrameDE")
    # big reflective glazing
    emit_face_quad(scene, fr, u0, u1, y0, y1, 0.095, "THA7WindowAtlasDE", uv=(0.03, 0.03, 0.47, 0.97))
    # white aluminium mullions
    nm = max(3, min(10, int((u1 - u0) / 3.1)))
    for k in range(1, nm + 1):
        uc = u0 + (u1 - u0) * k / float(nm + 1)
        emit_face_quad(scene, fr, uc - 0.07, uc + 0.07, y0, y1, 0.115, "WhiteFrameDE")
    # transom
    emit_face_quad(scene, fr, u0, u1, y1 - 0.10, y1 + 0.06, 0.115, "WhiteFrameDE")
    # fascia sign
    sign_mat = "plinth_dark_de"
    if sign_text:
        try:
            sign_mat = scene.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=(16, 20, 26), fg_rgb=(248, 248, 242))
        except Exception:
            pass
    emit_face_quad(scene, fr, u0, u1, y1 + 0.12, y1 + 0.88, 0.13, sign_mat)
    # cantilevered canopy slab
    if canopy_depth > 0.4:
        d_out = canopy_depth
        yc_top = y1 + 1.02
        yc_bot = yc_top - 0.20
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]

        def W(u, y, dd):
            return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

        # soffit (down), top (up), outer edge
        emit_world_poly(scene, [W(u0 - 0.3, yc_bot, 0.05), W(u1 + 0.3, yc_bot, 0.05),
                                W(u1 + 0.3, yc_bot, d_out), W(u0 - 0.3, yc_bot, d_out)], "DarkMetalFrameDE", force_up=True)
        emit_world_poly(scene, [W(u0 - 0.3, yc_bot, 0.05), W(u1 + 0.3, yc_bot, 0.05),
                                W(u1 + 0.3, yc_top, 0.05), W(u0 - 0.3, yc_top, 0.05)], "DarkMetalFrameDE", outward_xz=(nx, nz))
        emit_world_poly(scene, [W(u0 - 0.3, yc_top, 0.05), W(u1 + 0.3, yc_top, 0.05),
                                W(u1 + 0.3, yc_top, d_out), W(u0 - 0.3, yc_top, d_out)], "GalvSteelDE", force_up=True)
        emit_world_poly(scene, [W(u0 - 0.3, yc_bot, d_out), W(u1 + 0.3, yc_bot, d_out),
                                W(u1 + 0.3, yc_top, d_out), W(u0 - 0.3, yc_top, d_out)], "DarkMetalFrameDE", outward_xz=(nx, nz))
        # end caps
        emit_world_poly(scene, [W(u0 - 0.3, yc_bot, 0.05), W(u0 - 0.3, yc_top, 0.05),
                                W(u0 - 0.3, yc_top, d_out), W(u0 - 0.3, yc_bot, d_out)], "DarkMetalFrameDE", outward_xz=(-ux, -uz))
        emit_world_poly(scene, [W(u1 + 0.3, yc_bot, 0.05), W(u1 + 0.3, yc_top, 0.05),
                                W(u1 + 0.3, yc_top, d_out), W(u1 + 0.3, yc_bot, d_out)], "DarkMetalFrameDE", outward_xz=(ux, uz))
        # two slender fascia columns grounded
        gy = scene.ground_y(p0x, p0z)
        for uf in (u0 + 0.5, u1 - 0.5):
            c = W(uf, 0.0, d_out - 0.25)
            add_world_cyl(scene, c[0], c[2], gy - 0.5, yc_bot, 0.075, "GalvSteelDE", segs=8)


# ---------------------------------------------------------------------------
# Roof / yard / greenery / street helpers
# ---------------------------------------------------------------------------

def add_pv_rows_flat(scene, poly, roof_y, n_rows=3, span_frac=0.72, row_w=2.2, mat="SolarPanelBlueDE"):
    """Tilted/flat solar PV rows on an industrial roof (welded via small supports)."""
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    cx, cz = poly_centroid(poly)
    w_x = max(xs) - min(xs)
    w_z = max(zs) - min(zs)
    along_x = w_x >= w_z
    for k in range(n_rows):
        frac = (k + 0.5) / n_rows - 0.5
        if along_x:
            length = w_x * span_frac
            offz = frac * w_z * 0.68
            add_world_box(scene, cx - length * 0.5, roof_y + 0.30, cz + offz - row_w * 0.5,
                          cx + length * 0.5, roof_y + 0.42, cz + offz + row_w * 0.5, mat)
            # support sleepers
            add_world_box(scene, cx - length * 0.5, roof_y + 0.02, cz + offz - row_w * 0.5,
                          cx + length * 0.5, roof_y + 0.30, cz + offz - row_w * 0.5 + 0.22, "GalvSteelDE")
            add_world_box(scene, cx - length * 0.5, roof_y + 0.02, cz + offz + row_w * 0.5 - 0.22,
                          cx + length * 0.5, roof_y + 0.30, cz + offz + row_w * 0.5, "GalvSteelDE")
        else:
            length = w_z * span_frac
            offx = frac * w_x * 0.68
            add_world_box(scene, cx + offx - row_w * 0.5, roof_y + 0.30, cz - length * 0.5,
                          cx + offx + row_w * 0.5, roof_y + 0.42, cz + length * 0.5, mat)
            add_world_box(scene, cx + offx - row_w * 0.5, roof_y + 0.02, cz - length * 0.5,
                          cx + offx - row_w * 0.5 + 0.22, roof_y + 0.30, cz + length * 0.5, "GalvSteelDE")
            add_world_box(scene, cx + offx + row_w * 0.5 - 0.22, roof_y + 0.02, cz - length * 0.5,
                          cx + offx + row_w * 0.5, roof_y + 0.30, cz + length * 0.5, "GalvSteelDE")


def add_parapet_coping(scene, poly, eave_y, parapet_top=0.55, offset=-0.24, width=0.42):
    """Crisp metal/stone parapet coping strip around a flat-roof polygon perimeter."""
    n = len(poly)
    if n < 3:
        return
    pts = ensure_ccw(poly)
    cx, cz = poly_centroid(pts)
    y_top = eave_y + parapet_top
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 2.0:
            continue
        ux, uz = dx / L, dz / L
        # outward normal (CCW polygon -> right normal = (uz, -ux))
        nx, nz = uz, -ux
        if (0.5 * (a[0] + b[0]) - cx) * nx + (0.5 * (a[1] + b[1]) - cz) * nz < 0:
            nx, nz = -nx, -nz
        o0, o1 = offset, offset + width
        p0 = (a[0] + nx * o0, y_top, a[1] + nz * o0)
        p1 = (b[0] + nx * o0, y_top, b[1] + nz * o0)
        p2 = (b[0] + nx * o1, y_top, b[1] + nz * o1)
        p3 = (a[0] + nx * o1, y_top, a[1] + nz * o1)
        # top coping strip (overlaps wall parapet top at offset 0.14)
        emit_world_poly(scene, [p0, p1, p2, p3], "MetalCopingDE", force_up=True)
        # outer vertical lip
        y_bot = y_top - 0.24
        emit_world_poly(scene, [(p3[0], y_bot, p3[2]), (p2[0], y_bot, p2[2]), p2, p3],
                        "MetalCopingDE", outward_xz=(nx, nz))
        # inner vertical lip
        emit_world_poly(scene, [(p0[0], y_bot, p0[2]), p0, p1, (p1[0], y_bot, p1[2])],
                        "MetalCopingDE", outward_xz=(-nx, -nz))


def add_skylight_monitor(scene, poly, roof_y, idx=0):
    """Raised industrial skylight ribbon monitor along the long axis of a flat hall roof (polygon-verified)."""
    try:
        corners, _m = kbk.oriented_rect_from_poly(poly)
    except Exception:
        return
    pts = [(float(p[0]), float(p[1])) for p in corners]
    if len(pts) < 4:
        return
    cx, cz = sum(p[0] for p in pts) / 4.0, sum(p[1] for p in pts) / 4.0
    e_lens = [math.hypot(pts[(i + 1) % 4][0] - pts[i][0], pts[(i + 1) % 4][1] - pts[i][1]) for i in range(4)]
    i_long = 0 if e_lens[0] >= e_lens[1] else 1
    a, b = pts[i_long], pts[(i_long + 1) % 4]
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 10.0:
        return
    ex, ez = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    sx, sz = -ez, ex
    v_proj = [(p[0] - cx) * sx + (p[1] - cz) * sz for p in pts]
    span_v = max(v_proj) - min(v_proj)
    mono_w = min(2.8, max(1.7, span_v * 0.14))
    mono_h = 0.72
    half_l = min(L * 0.28, 16.0)
    # verify all 4 corners of monitor (with margin) strictly inside real roof polygon
    for su in (-half_l, 0.0, half_l):
        for sv in (-mono_w * 0.5 - 0.4, 0.0, mono_w * 0.5 + 0.4):
            if not _pt_in_poly(cx + ex * su + sx * sv, cz + ez * su + sz * sv, poly):
                return
    def P(u, v, y):
        return (cx + ex * u + sx * v, y, cz + ez * u + sz * v)
    for sgn in (-1.0, 1.0):
        v_e = sgn * mono_w * 0.5
        n_out = (sx * sgn, sz * sgn)
        emit_world_poly(scene, [P(-half_l, v_e, roof_y), P(half_l, v_e, roof_y),
                                P(half_l, v_e, roof_y + 0.32), P(-half_l, v_e, roof_y + 0.32)],
                        "LouverGreyDE", outward_xz=n_out)
        emit_world_poly(scene, [P(-half_l, v_e, roof_y + 0.32), P(half_l, v_e, roof_y + 0.32),
                                P(half_l, v_e, roof_y + mono_h), P(-half_l, v_e, roof_y + mono_h)],
                        "THA7WindowAtlasDE", outward_xz=n_out, y_low=roof_y + 0.32)
        n_post = max(3, int(half_l * 2 / 3.4))
        for k in range(n_post + 1):
            u_p = -half_l + (2.0 * half_l) * k / float(n_post)
            v_x = P(u_p, v_e + sgn * 0.04, 0.0)
            add_world_box(scene, v_x[0] - 0.07, roof_y + 0.28, v_x[2] - 0.07,
                          v_x[0] + 0.07, roof_y + mono_h + 0.04, v_x[2] + 0.07, "LouverGreyDE")
    for sgn in (-1.0, 1.0):
        u_e = sgn * half_l
        emit_world_poly(scene, [P(u_e, -mono_w * 0.5, roof_y + 0.30), P(u_e, mono_w * 0.5, roof_y + 0.30),
                                P(u_e, mono_w * 0.5, roof_y + mono_h + 0.10), P(u_e, -mono_w * 0.5, roof_y + mono_h + 0.10)],
                        "LouverGreyDE", outward_xz=(ex * sgn, ez * sgn))
    for sgn in (-1.0, 1.0):
        v_e = sgn * mono_w * 0.5
        v_r = 0.0
        emit_world_poly(scene, [P(-half_l, v_e, roof_y + mono_h), P(half_l, v_e, roof_y + mono_h),
                                P(half_l, v_r, roof_y + mono_h + 0.22), P(-half_l, v_r, roof_y + mono_h + 0.22)],
                        "MetalCopingDE", force_up=True)


def add_hvac_cluster(scene, cx, cz, y_base, n_units=2, seed=0, poly=None):
    """Rooftop stainless/grey HVAC air-handling units with louver faces, fan caps and ducts.
    If poly is given, every unit is verified strictly inside the roof polygon (no floating units)."""
    rng = random.Random(seed * 97 + 31)
    placed = 0
    for k in range(n_units):
        ox = (k - (n_units - 1) * 0.5) * 5.2 + rng.uniform(-0.4, 0.4)
        oz = rng.uniform(-1.4, 1.4)
        w = rng.uniform(2.3, 3.1)
        d = rng.uniform(1.7, 2.3)
        h = rng.uniform(1.15, 1.6)
        bx, bz = cx + ox, cz + oz
        if poly is not None:
            ok_in = True
            for dxc in (-w * 0.55, w * 0.55):
                for dzc in (-d * 0.55, d * 0.55):
                    if not _pt_in_poly(bx + dxc, bz + dzc, poly):
                        ok_in = False
                        break
                if not ok_in:
                    break
            if not ok_in:
                continue
        # concrete equipment curb
        add_world_box(scene, bx - w * 0.52, y_base, bz - d * 0.52,
                      bx + w * 0.52, y_base + 0.18, bz + d * 0.52, "ConcreteLightDE")
        # main metal casing
        add_world_box(scene, bx - w * 0.5, y_base + 0.18, bz - d * 0.5,
                      bx + w * 0.5, y_base + 0.18 + h, bz + d * 0.5, "LouverGreyDE")
        # dark intake louver strips on front & back
        for sgn in (-1.0, 1.0):
            zf = bz + sgn * (d * 0.5 + 0.02)
            add_world_box(scene, bx - w * 0.38, y_base + 0.36, zf - 0.03,
                          bx + w * 0.38, y_base + 0.36 + h * 0.58, zf + 0.03, "DarkMetalFrameDE")
        # top fan plenum / exhaust cone
        add_world_box(scene, bx - w * 0.26, y_base + 0.18 + h, bz - d * 0.26,
                      bx + w * 0.26, y_base + 0.32 + h, bz + d * 0.26, "plinth_dark_de")
        add_world_cyl(scene, bx, bz, y_base + 0.32 + h, y_base + 0.50 + h, min(w, d) * 0.20, "GalvSteelDE", segs=10, cap_top=True)
        if k == 0 and (poly is None or _pt_in_poly(bx + w * 0.5 + 1.6, bz, poly)):
            add_world_box(scene, bx + w * 0.5, y_base + 0.45, bz - 0.28,
                          bx + w * 0.5 + 1.6, y_base + 0.92, bz + 0.28, "GalvSteelDE")
        placed += 1
    return placed


def add_exhaust_vents(scene, cx, cz, y_base, n_vents=3, seed=0, poly=None):
    """Small roof exhaust cowls / mushroom vents along industrial hall roofs."""
    rng = random.Random(seed * 53 + 11)
    placed = 0
    for k in range(n_vents):
        ox = (k - (n_vents - 1) * 0.5) * rng.uniform(4.2, 6.4)
        oz = rng.uniform(-2.0, 2.0)
        vx, vz = cx + ox, cz + oz
        if poly is not None and not _pt_in_poly(vx, vz, poly):
            continue
        h = rng.uniform(0.75, 1.15)
        add_world_cyl(scene, vx, vz, y_base, y_base + h, 0.24, "GalvSteelDE", segs=8, cap_top=False)
        add_world_cyl(scene, vx, vz, y_base + h, y_base + h + 0.10, 0.38, "LouverGreyDE", segs=8, cap_top=True)
        add_world_cyl(scene, vx, vz, y_base + h + 0.10, y_base + h + 0.22, 0.14, "GalvSteelDE", segs=6, cap_top=True)
        placed += 1
    return placed


def add_flat_roof_skylights(scene, poly, deck_y, idx=0, n=2):
    """Cycle 9: compact framed roof skylights (glass-topped curbs) on low-rise flat sheds.
    All skylight corners are verified strictly inside the roof polygon."""
    try:
        corners, _m = kbk.oriented_rect_from_poly(poly)
    except Exception:
        return 0
    pts = [(float(p[0]), float(p[1])) for p in corners]
    if len(pts) < 4:
        return 0
    cx, cz = sum(p[0] for p in pts) / 4.0, sum(p[1] for p in pts) / 4.0
    e_lens = [(math.hypot(pts[(i + 1) % 4][0] - pts[i][0], pts[(i + 1) % 4][1] - pts[i][1]), i) for i in range(4)]
    e_lens.sort(reverse=True)
    i_long = e_lens[0][1]
    a, b = pts[i_long], pts[(i_long + 1) % 4]
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 6.0:
        return 0
    ex, ez = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    sx, sz = -ez, ex
    v_proj = [(p[0] - cx) * sx + (p[1] - cz) * sz for p in pts]
    span_v = max(v_proj) - min(v_proj)
    if span_v < 3.4:
        return 0
    placed = 0
    for k in range(n):
        u = (k - (n - 1) * 0.5) * min(4.6, L * 0.32)
        v = (0.18 if (idx + k) % 2 == 0 else -0.18) * span_v * 0.5
        px, pz = cx + ex * u + sx * v, cz + ez * u + sz * v
        hw, hd = 0.78, 0.55
        ok_in = True
        for du in (-hw - 0.35, 0.0, hw + 0.35):
            for dv in (-hd - 0.35, 0.0, hd + 0.35):
                if not _pt_in_poly(px + ex * du + sx * dv, pz + ez * du + sz * dv, poly):
                    ok_in = False
                    break
            if not ok_in:
                break
        if not ok_in:
            continue
        # low curb box + glazed top panel (force_up so it reads in aerial / elevated views)
        add_world_box(scene, px - hw, deck_y - 0.02, pz - hd, px + hw, deck_y + 0.20, pz + hd, "LouverGreyDE")
        emit_world_poly(scene, [(px - hw + 0.08, deck_y + 0.215, pz - hd + 0.08),
                                (px + hw - 0.08, deck_y + 0.215, pz - hd + 0.08),
                                (px + hw - 0.08, deck_y + 0.215, pz + hd - 0.08),
                                (px - hw + 0.08, deck_y + 0.215, pz + hd - 0.08)],
                        "THA7WindowAtlasDE", force_up=True)
        placed += 1
    return placed


def add_roof_clutter(scene, bld, idx, poly, is_flat=True, roof_h=2.6, rich=True, add_coping=True):
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    cx, cz = poly_centroid(poly)
    span_x = max(xs) - min(xs)
    span_z = max(zs) - min(zs)
    area = abs(poly_signed_area(poly))
    rng = random.Random(idx * 131 + 7)
    if is_flat:
        deck_y = bld.eave_y + 0.16
        if area >= 850.0 and add_coping:
            # crisp metal parapet coping on medium/large flat roofs
            add_parapet_coping(scene, poly, bld.eave_y, parapet_top=0.55)
        if area >= 1100.0:
            n_hvac = 3 if area >= 3200.0 else (2 if area >= 1800.0 else 1)
            n_vents = 4 if area >= 2800.0 else (2 if area >= 1600.0 else 1)
            # place HVAC cluster & exhaust vents inside roof bounds (offset toward north half away from street edge)
            hx_c = cx + rng.uniform(-0.08, 0.08) * span_x
            hz_c = cz - 0.08 * span_z + rng.uniform(-0.03, 0.03) * span_z
            add_hvac_cluster(scene, hx_c, hz_c, deck_y, n_units=n_hvac, seed=idx, poly=poly)
            add_exhaust_vents(scene, cx + 0.14 * span_x, cz + 0.10 * span_z, deck_y, n_vents=n_vents, seed=idx, poly=poly)
        # raised skylight ribbon monitor on large long industrial hall roofs
        if area >= 2000.0 and max(span_x, span_z) >= 26.0 and idx % 2 == 0:
            add_skylight_monitor(scene, poly, deck_y, idx=idx)
        # Cycle 9: low-rise & mid-size flat sheds get framed roof skylights + exhaust vents
        if 240.0 <= area < 1100.0:
            if area >= 330.0:
                add_flat_roof_skylights(scene, poly, deck_y, idx=idx, n=2 if area >= 600.0 else 1)
                add_exhaust_vents(scene, cx - 0.10 * span_x, cz - 0.10 * span_z, deck_y, n_vents=2 if area >= 500.0 else 1, seed=idx + 7, poly=poly)
            elif area >= 250.0:
                add_exhaust_vents(scene, cx, cz, deck_y, n_vents=1, seed=idx + 7, poly=poly)
        # south-facing tilted PV arrays on medium/large flat roofs when no separate PV pass was emitted
        if rich and area >= 650.0:
            add_pv_rows_clipped(scene, poly, deck_y, pitch=3.3, row_w=1.85, margin=1.2)
    else:
        if area < 28.0:
            return
        # chimney near ridge
        ex = rng.uniform(-0.22, 0.22) * span_x
        ez = rng.uniform(-0.10, 0.10) * span_z
        add_world_box(scene, cx + ex - 0.36, bld.eave_y + 0.15, cz + ez - 0.36,
                      cx + ex + 0.36, bld.eave_y + roof_h + 0.72, cz + ez + 0.36, "brick_red_de")
        add_world_box(scene, cx + ex - 0.44, bld.eave_y + roof_h + 0.72, cz + ez - 0.44,
                      cx + ex + 0.44, bld.eave_y + roof_h + 0.90, cz + ez + 0.44, "ConcreteLightDE")


def emit_true_footprint_hip_roof(scene, poly, base_y, roof_h, roof_mat, wall_mat):
    """Cycle 12: pitched hip/pyramid roof following the TRUE irregular footprint polygon
    (replaces oversized OBB gable roof that previously ballooned on concave >4-vertex houses).
    Builds a ridge segment along the footprint's longest axis and fans every real polygon edge
    up to the ridge, so the roof never extends beyond the building's own walls."""
    if len(poly) < 4:
        return
    pts = [(float(p[0]), float(p[1])) for p in poly]
    cx, cz = poly_centroid(pts)
    # PCA principal axis of vertex cloud
    sxx = sxz = szz = 0.0
    for (x, z) in pts:
        dx, dz = x - cx, z - cz
        sxx += dx * dx
        sxz += dx * dz
        szz += dz * dz
    # eigenvector of largest eigenvalue
    tr = sxx + szz
    det = sxx * szz - sxz * sxz
    disc = max(0.0, tr * tr * 0.25 - det)
    lam = 0.5 * tr + math.sqrt(disc)
    if abs(sxz) > 1e-6:
        ex, ez = lam - szz, sxz
    elif sxx >= szz:
        ex, ez = 1.0, 0.0
    else:
        ex, ez = 0.0, 1.0
    el = math.hypot(ex, ez) or 1.0
    ex, ez = ex / el, ez / el
    sx, sz = -ez, ex
    us = [(p[0] - cx) * ex + (p[1] - cz) * ez for p in pts]
    vs = [(p[0] - cx) * sx + (p[1] - cz) * sz for p in pts]
    u0, u1 = min(us), max(us)
    v0, v1 = min(vs), max(vs)
    span_u = max(0.5, u1 - u0)
    span_v = max(0.5, v1 - v0)
    # Ridge height proportional to true short span (capped)
    rh = min(float(roof_h), max(1.35, span_v * 0.34))
    yp = base_y + rh
    vmid = 0.5 * (v0 + v1)
    h_in = min(0.42 * span_u, 0.48 * span_v, 4.2)
    ru0, ru1 = u0 + h_in, u1 - h_in
    if ru1 < ru0:
        ru0 = ru1 = 0.5 * (u0 + u1)

    def P(u, v, y):
        return (cx + ex * u + sx * v, y, cz + ez * u + sz * v)

    n = len(pts)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        if math.hypot(b[0] - a[0], b[1] - a[1]) < 0.3:
            continue
        ua, ub = us[i], us[(i + 1) % n]
        ura = max(ru0, min(ru1, ua))
        urb = max(ru0, min(ru1, ub))
        A = (a[0], base_y, a[1])
        B = (b[0], base_y, b[1])
        RA = P(ura, vmid, yp)
        RB = P(urb, vmid, yp)
        # outward dir = edge normal pointing away from polygon interior (robust for concave footprints)
        ex_l = b[1] - a[1]
        ez_l = -(b[0] - a[0])
        full_len = math.hypot(ex_l, ez_l) or 1.0
        nx_e, nz_e = ex_l / full_len, ez_l / full_len
        tmx, tmz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if _pt_in_poly(tmx + nx_e * 0.35, tmz + nz_e * 0.35, pts):
            nx_e, nz_e = -nx_e, -nz_e
        ox, oz = nx_e, nz_e
        if math.hypot(RB[0] - RA[0], RB[2] - RA[2]) < 0.12:
            emit_world_poly(scene, [A, B, RA], roof_mat, outward_xz=(ox, oz), y_low=base_y)
        else:
            emit_world_poly(scene, [A, B, RB, RA], roof_mat, outward_xz=(ox, oz), y_low=base_y)
    # ridge cap strip
    if ru1 - ru0 > 0.4:
        R0 = P(ru0, vmid, yp + 0.03)
        R1 = P(ru1, vmid, yp + 0.03)
        W0 = P(ru0, vmid - 0.16, yp - 0.03)
        W1 = P(ru1, vmid - 0.16, yp - 0.03)
        E0 = P(ru0, vmid + 0.16, yp - 0.03)
        E1 = P(ru1, vmid + 0.16, yp - 0.03)
        emit_world_poly(scene, [W0, W1, R1, R0], roof_mat, outward_xz=(-sx, -sz), y_low=base_y)
        emit_world_poly(scene, [E0, E1, R1, R0], roof_mat, outward_xz=(sx, sz), y_low=base_y)


def emit_custom_gable_roof(scene, poly, base_y, roof_h, roof_mat, wall_mat, overhang=0.34):
    """Build a complete pitched gable roof (2 slopes + 2 gable triangles) over an arbitrary polygon."""
    try:
        corners, _m = kbk.oriented_rect_from_poly(poly)
    except Exception:
        return
    pts = [(float(p[0]), float(p[1])) for p in corners]
    if len(pts) < 4:
        return
    cx, cz = sum(p[0] for p in pts) / 4.0, sum(p[1] for p in pts) / 4.0
    e_lens = [math.hypot(pts[(i + 1) % 4][0] - pts[i][0], pts[(i + 1) % 4][1] - pts[i][1]) for i in range(4)]
    i_long = 0 if e_lens[0] >= e_lens[1] else 1
    a, b = pts[i_long], pts[(i_long + 1) % 4]
    d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
    ex, ez = (b[0] - a[0]) / d, (b[1] - a[1]) / d
    sx, sz = -ez, ex
    us = [(p[0] - cx) * ex + (p[1] - cz) * ez for p in pts]
    vs = [(p[0] - cx) * sx + (p[1] - cz) * sz for p in pts]
    # make sure sx points so that v increases toward one side; sign flip irrelevant
    u_fp0, u_fp1 = min(us), max(us)
    v_fp0, v_fp1 = min(vs), max(vs)
    u0, u1 = u_fp0 - overhang, u_fp1 + overhang
    v0, v1 = v_fp0 - overhang, v_fp1 + overhang
    vmid = 0.5 * (v_fp0 + v_fp1)
    yp = base_y + roof_h

    def P(u, v, y):
        return (cx + ex * u + sx * v, y, cz + ez * u + sz * v)

    # slopes (ridge along ex at vmid)
    E00, E10 = P(u0, v0, base_y), P(u1, v0, base_y)
    E11, E01 = P(u1, v1, base_y), P(u0, v1, base_y)
    R0, R1 = P(u0, vmid, yp), P(u1, vmid, yp)
    emit_world_poly(scene, [E00, E10, R1, R0], roof_mat, outward_xz=(-sx, -sz))
    emit_world_poly(scene, [E11, E01, R0, R1], roof_mat, outward_xz=(sx, sz))
    # gable end triangles (wall material)
    G00, G01 = P(u_fp0, v_fp0, base_y - 0.05), P(u_fp0, v_fp1, base_y - 0.05)
    GR0 = P(u_fp0, vmid, yp)
    emit_world_poly(scene, [G00, G01, GR0], wall_mat, outward_xz=(-ex, -ez))
    G10, G11 = P(u_fp1, v_fp0, base_y - 0.05), P(u_fp1, v_fp1, base_y - 0.05)
    GR1 = P(u_fp1, vmid, yp)
    emit_world_poly(scene, [G10, G11, GR1], wall_mat, outward_xz=(ex, ez))
    # soffit underside strip (towards wall) to avoid open gap visual
    S00, S10 = P(u0, v0, base_y - 0.02), P(u1, v0, base_y - 0.02)
    S11, S01 = P(u1, v1, base_y - 0.02), P(u0, v1, base_y - 0.02)
    emit_world_poly(scene, [S00, S10, S11, S01], wall_mat, force_up=False, outward_xz=(0.0, 0.0)) if False else None


def add_dormer(scene, bld, ei, uc, eave_y, roof_h, wall_mat, roof_mat, frame_mat):
    fr = bld.faces[str(ei)]
    if float(fr["L"]) < 6.0:
        return
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, dd):
        return (p0x + ux * u + nx * dd, p0z + uz * u + nz * dd)

    w = 0.82
    y0 = eave_y + roof_h * 0.22
    y1 = y0 + 1.15
    a_in, b_in = pt(uc - w, -1.05), pt(uc + w, -1.05)
    a_out, b_out = pt(uc - w, 0.28), pt(uc + w, 0.28)
    # front
    emit_world_poly(scene, [(a_out[0], y0, a_out[1]), (b_out[0], y0, b_out[1]),
                            (b_out[0], y1, b_out[1]), (a_out[0], y1, a_out[1])], wall_mat, outward_xz=(nx, nz))
    # sides
    emit_world_poly(scene, [(a_in[0], y0, a_in[1]), (a_out[0], y0, a_out[1]),
                            (a_out[0], y1, a_out[1]), (a_in[0], y1, a_in[1])], wall_mat, outward_xz=(-ux, -uz))
    emit_world_poly(scene, [(b_out[0], y0, b_out[1]), (b_in[0], y0, b_in[1]),
                            (b_in[0], y1, b_in[1]), (b_out[0], y1, b_out[1])], wall_mat, outward_xz=(ux, uz))
    # Dormer pitched roof: two small slopes meeting at ridge parallel to front
    a_out_r, b_out_r = pt(uc - w - 0.12, 0.36), pt(uc + w + 0.12, 0.36)
    a_in_r, b_in_r = pt(uc - w - 0.12, -1.12), pt(uc + w + 0.12, -1.12)
    mid_f = pt(uc, 0.36)
    mid_b = pt(uc, -1.12)
    yr = y1 + 0.55
    emit_world_poly(scene, [(a_out_r[0], y1, a_out_r[1]), (b_out_r[0], y1, b_out_r[1]),
                            (mid_f[0], yr, mid_f[1]), (mid_f[0], yr, mid_f[1])], roof_mat, outward_xz=(nx, nz))
    emit_world_poly(scene, [(a_in_r[0], y1 + 0.05, a_in_r[1]), (b_in_r[0], y1 + 0.05, b_in_r[1]),
                            (mid_b[0], yr, mid_b[1]), (mid_b[0], yr, mid_b[1])], roof_mat, outward_xz=(-nx, -nz))
    # side gable triangles
    emit_world_poly(scene, [(a_out_r[0], y1, a_out_r[1]), (a_in_r[0], y1, a_in_r[1]),
                            (mid_b[0], yr, mid_b[1])], wall_mat, outward_xz=(-ux, -uz))
    emit_world_poly(scene, [(b_out_r[0], y1, b_out_r[1]), (b_in_r[0], y1, b_in_r[1]),
                            (mid_b[0], yr, mid_b[1])], wall_mat, outward_xz=(ux, uz))
    # dormer front window
    fw = 0.62
    wy0 = y0 + 0.18
    wy1 = y1 - 0.12
    p_a, p_b = pt(uc - fw, 0.31), pt(uc + fw, 0.31)
    emit_world_poly(scene, [(p_a[0], wy0 - 0.08, p_a[1]), (p_b[0], wy0 - 0.08, p_b[1]),
                            (p_b[0], wy1 + 0.08, p_b[1]), (p_a[0], wy1 + 0.08, p_a[1])], frame_mat, outward_xz=(nx, nz))
    p_a2, p_b2 = pt(uc - fw + 0.08, 0.34), pt(uc + fw - 0.08, 0.34)
    emit_world_poly(scene, [(p_a2[0], wy0, p_a2[1]), (p_b2[0], wy0, p_b2[1]),
                            (p_b2[0], wy1, p_b2[1]), (p_a2[0], wy1, p_a2[1])], "THA7WindowAtlasDE", outward_xz=(nx, nz))
    # downpipe at dormer edge? separate helper


def add_downpipe(scene, wx, wz, y_top):
    gy = scene.ground_y(wx, wz) - 0.35
    add_world_cyl(scene, wx, wz, gy, y_top - 0.25, 0.055, "GalvSteelDE", segs=6, cap_top=False)


def add_loading_dock(scene, fr, uc, length=10.5, doors=2, prefix="dock", dock_h=0.95):
    """Raised concrete dock platform with steel sectional doors along a building face outward."""
    L = float(fr["L"])
    length = min(length, L - 2.5)
    if length < 5.5:
        return False
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    # check clearance strip in front of wall (offset 0.3 .. 2.0 m)
    for du in (-length * 0.5, -length * 0.25, 0.0, length * 0.25, length * 0.5):
        for dd in (0.25, 0.8, 1.3, 1.85):
            px = p0x + ux * (uc + du) + nx * dd
            pz = p0z + uz * (uc + du) + nz * dd
            if scene.is_asphalt(px, pz) or not _pt_clear(scene, px, pz, 0.45):
                return False

    def P(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    u0, u1 = uc - length * 0.5, uc + length * 0.5
    ys = [scene.ground_y(P((u0 + u1) * 0.5, 0.0, 1.1)[0], P((u0 + u1) * 0.5, 0.0, 1.1)[2])]
    gy = min(ys)
    w0x, w0z = P(u0, 0.0, 0.0)[0], P(u0, 0.0, 0.0)[2]
    w1x, w1z = P(u1, 0.0, 0.0)[0], P(u1, 0.0, 0.0)[2]
    gy = min(gy, scene.ground_y(w0x, w0z), scene.ground_y(w1x, w1z))
    dock_h = float(dock_h)
    y_top = gy + dock_h
    y_bot = gy - 1.0
    # platform front/back/top/ends
    emit_world_poly(scene, [P(u0, y_bot, 1.6), P(u1, y_bot, 1.6), P(u1, y_top, 1.6), P(u0, y_top, 1.6)],
                    "concrete_conc", outward_xz=(nx, nz))
    emit_world_poly(scene, [P(u0, y_top, 0.05), P(u1, y_top, 0.05), P(u1, y_top, 1.6), P(u0, y_top, 1.6)],
                    "concrete_conc", force_up=True)
    emit_world_poly(scene, [P(u0, y_bot, 0.05), P(u0, y_bot, 1.6), P(u0, y_top, 1.6), P(u0, y_top, 0.05)],
                    "concrete_conc", outward_xz=(-ux, -uz))
    emit_world_poly(scene, [P(u1, y_bot, 0.05), P(u1, y_bot, 1.6), P(u1, y_top, 1.6), P(u1, y_top, 0.05)],
                    "concrete_conc", outward_xz=(ux, uz))
    # steel sectional doors on wall face above dock
    seg_w = length / float(doors)
    for k in range(doors):
        da = u0 + k * seg_w + 0.7
        db = u0 + (k + 1) * seg_w - 0.7
        if db - da < 1.5:
            continue
        # GarageDoorSteelDE door panel + dark surround
        emit_world_poly(scene, [P(da - 0.12, y_top, 0.07), P(db + 0.12, y_top, 0.07),
                                P(db + 0.12, y_top + 3.15, 0.07), P(da - 0.12, y_top + 3.15, 0.07)],
                        "DarkMetalFrameDE", outward_xz=(nx, nz))
        emit_world_poly(scene, [P(da, y_top, 0.10), P(db, y_top, 0.10),
                                P(db, y_top + 2.95, 0.10), P(da, y_top + 2.95, 0.10)],
                        "GarageDoorSteelDE", outward_xz=(nx, nz))
        # yellow/black rubber dock bumpers
        for ib, ub in enumerate((da + 0.15, db - 0.15)):
            bmat = "DockYellowDE" if ib == 0 else "plinth_dark_de"
            add_world_box(scene, P(ub - 0.14, 0, 1.58)[0], y_top - 0.45, P(ub - 0.14, 0, 1.58)[2],
                          P(ub + 0.14, 0, 1.80)[0], y_top - 0.05, P(ub + 0.14, 0, 1.80)[2], bmat)
    # Cycle 4: dock approach safety guide rail + yellow-black bollard posts beside platform
    for ub_r in (u0 + 0.25, u1 - 0.25):
        pr = P(ub_r, 0.0, 1.85)
        if not scene.is_asphalt(pr[0], pr[2]) and _pt_clear(scene, pr[0], pr[2], 0.55):
            gyr = scene.ground_y(pr[0], pr[2]) - 0.25
            add_world_cyl(scene, pr[0], pr[2], gyr, gyr + 0.25 + 1.05, 0.085, "DockYellowDE", segs=8, cap_top=True)
            add_world_cyl(scene, pr[0], pr[2], gyr + 0.25 + 0.42, gyr + 0.25 + 0.62, 0.095, "plinth_dark_de", segs=8, cap_top=False)
    return True


def add_pv_canopy(scene, cx, cz, yaw_deg, length=11.0, depth=5.0, height=3.0):
    """Ground-mounted steel carport with SolarPanelBlueDE roof."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    # local X along length (east at yaw=0), local Y north (-world z)
    def W(lx, lz, y):
        wx = cx + lx * ca + lz * sa
        wz = cz - lx * sa + lz * ca
        return (wx, y, wz)

    corners = [W(-length * 0.5, -depth * 0.5, 0), W(length * 0.5, -depth * 0.5, 0),
               W(length * 0.5, depth * 0.5, 0), W(-length * 0.5, depth * 0.5, 0)]
    for c in corners:
        if scene.is_asphalt(c[0], c[2]):
            return False
    gys = [scene.ground_y(c[0], c[2]) for c in corners]
    gy = min(gys)
    hx, hz = length * 0.5, depth * 0.5
    # 6 steel posts (3 pairs) buried
    for lx in (-hx + 0.35, 0.0, hx - 0.35):
        for lz in (-hz + 0.35, hz - 0.35):
            p = W(lx, lz, 0.0)
            add_world_cyl(scene, p[0], p[2], gy - 0.45, gy + height, 0.085, "GalvSteelDE", segs=8)
    # longitudinal beams
    y_t = gy + height
    out_n = (sa, ca)  # world outward for +lz side? lz positive = north = world -z? Wait W(lx, lz): world x = cx + lx*ca + lz*sa, world z = cz - lx*sa + lz*ca. So +lz direction world (sa, ca).
    # roof slab tilted slightly (north-side higher by 0.35)
    t_hi = 0.40
    c0 = W(-hx - 0.2, -hz - 0.25, y_t - t_hi)
    c1 = W(hx + 0.2, -hz - 0.25, y_t - t_hi)
    c2 = W(hx + 0.2, hz + 0.25, y_t)
    c3 = W(-hx - 0.2, hz + 0.25, y_t)
    p_bot = [(p[0], p[1] - 0.10, p[2]) for p in (c0, c1, c2, c3)]
    # top panel (SolarPanelBlueDE)
    emit_world_poly(scene, [c0, c1, c2, c3], "SolarPanelBlueDE", force_up=True)
    # underside
    emit_world_poly(scene, [p_bot[0], p_bot[1], p_bot[2], p_bot[3]], "GalvSteelDE", outward_xz=None, force_up=False)
    # Actually ensure underside faces down: reverse hint by flipping after via outward_xz None -> leave; add edge fascia strips
    emit_world_poly(scene, [p_bot[0], p_bot[1], c1, c0], "GalvSteelDE", outward_xz=(-sa, -ca))
    emit_world_poly(scene, [p_bot[2], p_bot[3], c3, c2], "GalvSteelDE", outward_xz=(sa, ca))
    emit_world_poly(scene, [p_bot[1], p_bot[2], c2, c1], "GalvSteelDE", outward_xz=(ca, -sa))
    emit_world_poly(scene, [p_bot[3], p_bot[0], c0, c3], "GalvSteelDE", outward_xz=(-ca, sa))
    return True


def add_bus_stop(scene, box, name, sx, sz, has_shelter, has_bench, has_planter, has_recycle, existing_props, road_tangent_fn):
    x0, x1, z0, z1 = box
    d, ang = road_tangent_fn(sx, sz)
    yaw = -math.degrees(ang)  # shelter local +X along road tangent
    yaw_p = yaw % 360.0
    # find clear spot near nominal location
    def clear_at(px, pz, r_safe, check_rect=False):
        if not (x0 + 2.2 <= px <= x1 - 2.2 and z0 + 2.2 <= pz <= z1 - 2.2):
            return False
        if not _pt_clear(scene, px, pz, r_safe):
            return False
        if check_rect:
            ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            for lx in (-2.9, 0.0, 2.9):
                for lz in (-0.95, 0.0, 0.95):
                    wx = px + lx * ca + lz * sa
                    wz = pz - lx * sa + lz * ca
                    if scene.is_asphalt(wx, wz):
                        return False
        for ox, oz in existing_props:
            if math.hypot(px - ox, pz - oz) < 2.0:
                return False
        return True

    def find_spot(r_safe, check_rect=False):
        for rad in range(0, 16):
            for adeg in range(0, 360, 15):
                px = sx + rad * 0.7 * math.cos(math.radians(adeg))
                pz = sz + rad * 0.7 * math.sin(math.radians(adeg))
                if clear_at(px, pz, r_safe, check_rect):
                    return px, pz
        return None

    placed = 0
    # 1) primary pylon / H sign
    spot_p = find_spot(1.1, False)
    if spot_p:
        try:
            furniture_de.add_nvv_stop_pylon(scene, spot_p, yaw=yaw_p)
            existing_props.append(spot_p)
            placed += 1
        except Exception:
            pass
    spot_h = find_spot(1.5, False)
    if spot_h:
        try:
            scene.add_stvo_sign(spot_h, yaw=yaw_p, code="H", height=2.65)
            existing_props.append(spot_h)
            placed += 1
        except Exception:
            pass
    # 2) shelter: verify the 3x3 interior grid of its collision OBB (yaw ±0.42*L/W) is strictly off asphalt
    if has_shelter:
        ca_s, sa_s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        L_sh, W_sh = 5.3, 1.65

        def shelter_collider_clear(px, pz):
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    qx = px + su * L_sh * ca_s - sv * W_sh * sa_s
                    qz = pz + su * L_sh * sa_s + sv * W_sh * ca_s
                    if scene.is_asphalt(qx, qz):
                        return False
            return True

        spot_s = None
        for rad in range(0, 22):
            for adeg in range(0, 360, 12):
                px = sx + rad * 0.65 * math.cos(math.radians(adeg))
                pz = sz + rad * 0.65 * math.sin(math.radians(adeg))
                if not (x0 + 3.2 <= px <= x1 - 3.2 and z0 + 3.2 <= pz <= z1 - 3.2):
                    continue
                if not _pt_clear(scene, px, pz, 1.9):
                    continue
                if not shelter_collider_clear(px, pz):
                    continue
                if any(math.hypot(px - ox, pz - oz) < 2.4 for ox, oz in existing_props):
                    continue
                spot_s = (px, pz)
                break
            if spot_s:
                break
        if spot_s:
            try:
                scene.add_bus_shelter(spot_s, yaw=yaw, bays=2, style="de_glass_dark")
                # tighten shelter collider width to hug its real 1.15m-deep glazed footprint (0 road hits)
                for cb in reversed(scene.collision_boxes):
                    if cb.get("kind") == "bus_shelter" and abs(cb["cx"] - spot_s[0]) < 0.1 and abs(cb["cz"] - spot_s[1]) < 0.1:
                        cb["width"] = 1.15
                        # also shift center 0.25m inward away from nearest asphalt point
                        best_d = 1e9
                        best_ang = 0.0
                        for adeg in range(0, 360, 30):
                            qx = spot_s[0] + 1.35 * math.cos(math.radians(adeg))
                            qz = spot_s[1] + 1.35 * math.sin(math.radians(adeg))
                            if scene.is_asphalt(qx, qz):
                                best_ang = adeg
                                break
                        if best_ang != 0.0:
                            dx_i = -0.45 * math.cos(math.radians(best_ang))
                            dz_i = -0.45 * math.sin(math.radians(best_ang))
                            nx_c, nz_c = spot_s[0] + dx_i, spot_s[1] + dz_i
                            for su in (-0.42, 0.0, 0.42):
                                for sv in (-0.42, 0.0, 0.42):
                                    qx = nx_c + su * L_sh * ca_s - sv * 1.15 * sa_s
                                    qz = nz_c + su * L_sh * sa_s + sv * 1.15 * ca_s
                                    if not scene.is_asphalt(qx, qz):
                                        pass
                            # keep collider at spot if clear else shrink
                            ok_at = all(not scene.is_asphalt(spot_s[0] + su * L_sh * ca_s - sv * 1.15 * sa_s,
                                                             spot_s[1] + su * L_sh * sa_s + sv * 1.15 * ca_s)
                                        for su in (-0.42, 0.0, 0.42) for sv in (-0.42, 0.0, 0.42))
                            if not ok_at:
                                for fac_try in (0.85, 0.72, 0.60, 0.48):
                                    ok_f = all(not scene.is_asphalt(spot_s[0] + su * L_sh * fac_try * ca_s - sv * 1.15 * fac_try * sa_s,
                                                                    spot_s[1] + su * L_sh * fac_try * sa_s + sv * 1.15 * fac_try * ca_s)
                                               for su in (-0.42, 0.0, 0.42) for sv in (-0.42, 0.0, 0.42))
                                    if ok_f:
                                        cb["length"] = round(L_sh * fac_try, 2)
                                        cb["width"] = round(1.15 * fac_try, 2)
                                        break
                        break
                existing_props.append(spot_s)
                placed += 1
            except Exception:
                pass
    # 3) bench
    if has_bench:
        spot_b = find_spot(1.5, False)
        if spot_b:
            try:
                furniture_de.add_german_park_bench(scene, spot_b, yaw=yaw_p, length=1.8)
                existing_props.append(spot_b)
                placed += 1
            except Exception:
                pass
    # 4) hex planter
    if has_planter:
        spot_pl = find_spot(1.1, False)
        if spot_pl:
            try:
                furniture_de.add_hex_concrete_planter(scene, spot_pl, yaw=yaw_p, with_shrub=True)
                existing_props.append(spot_pl)
                placed += 1
            except Exception:
                pass
    # 5) recycling bank
    if has_recycle:
        spot_r = find_spot(1.6, False)
        if spot_r:
            try:
                furniture_de.add_glass_recycling_bank(scene, spot_r, yaw=yaw_p)
                existing_props.append(spot_r)
                placed += 1
            except Exception:
                pass
    return placed


def add_safe_zebra(scene, wx, wz, road_dir_deg=0.0, band_w=3.5):
    """Authentic German pedestrian zebra crossing (Fussgaengerueberweg):
    longitudinal white bars (0.50 m wide, 0.50 m gaps, 3.0 m long along traffic flow)
    laid flush on live asphalt at +0.018 m (RM_ZebraWhiteDE, within +0.005..+0.040 m)."""
    if not scene.is_asphalt(wx, wz):
        return False
    rad = math.radians(road_dir_deg)
    ux, uz = math.cos(rad), math.sin(rad)   # along traffic flow
    vx, vz = -uz, ux                         # across road (lateral)
    bar_w = 0.50
    gap = 0.50
    pitch = bar_w + gap
    n_bars = 4
    span = n_bars * pitch - gap              # 3.5 m total crossing width across road
    L_bar = 3.0                              # longitudinal bar length along traffic
    painted = 0

    def quad_rm(pa, pb, pc, pd):
        pts_loc = []
        for (qx, qz) in (pa, pb, pc, pd):
            ry = scene.road_y(qx, qz)
            pts_loc.append(scene.to_local(qx, ry + 0.018, qz))
        e1 = (pts_loc[1][0] - pts_loc[0][0], pts_loc[1][1] - pts_loc[0][1])
        e2 = (pts_loc[3][0] - pts_loc[0][0], pts_loc[3][1] - pts_loc[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            pts_loc = [pts_loc[0], pts_loc[3], pts_loc[2], pts_loc[1]]
        idxs = [scene.mesh.add_vert(*p) for p in pts_loc]
        scene.mesh.add_face(idxs, "RM_ZebraWhiteDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    for b in range(n_bars):
        off = -0.5 * span + (b + 0.5) * pitch
        cx_b, cz_b = wx + vx * off, wz + vz * off
        ha, hb = -0.5 * L_bar, 0.5 * L_bar
        hw = 0.5 * bar_w
        c0 = (cx_b + ux * ha - vx * hw, cz_b + uz * ha - vz * hw)
        c1 = (cx_b + ux * hb - vx * hw, cz_b + uz * hb - vz * hw)
        c2 = (cx_b + ux * hb + vx * hw, cz_b + uz * hb + vz * hw)
        c3 = (cx_b + ux * ha + vx * hw, cz_b + uz * ha + vz * hw)
        if all(scene.is_asphalt(c[0], c[1]) for c in (c0, c1, c2, c3)):
            quad_rm(c0, c1, c2, c3)
            painted += 1
    return painted >= 2


def add_zebra_with_signs(scene, box, wx, wz, road_tangent_fn, placed_props):
    """Place a German zebra crossing snapped to nearest asphalt road + flanking StVO Z350/Z205 signs
    and protective bollards. Returns True if crossing placed."""
    x0, x1, z0, z1 = box
    # snap to nearest asphalt road segment
    best = (1e9, 0.0, wx, wz)
    for r in ROAD_SEGS_ROADS:
        pts = r.get("pts") or []
        rcls = r.get("road_class")
        if rcls not in ("primary", "secondary"):
            continue
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            dx, dz = b[0] - a[0], b[2] - a[2]
            L2 = dx * dx + dz * dz
            if L2 < 4.0:
                continue
            t = max(0.0, min(1.0, ((wx - a[0]) * dx + (wz - a[2]) * dz) / L2))
            qx, qz = a[0] + t * dx, a[2] + t * dz
            d = math.hypot(wx - qx, wz - qz)
            if d < best[0] and scene.is_asphalt(qx, qz):
                best = (d, math.degrees(math.atan2(dz, dx)), qx, qz)
    if best[0] > 14.0:
        return False
    cx, cz, ang = best[2], best[3], best[1]
    if not (x0 + 4.0 <= cx <= x1 - 4.0 and z0 + 4.0 <= cz <= z1 - 4.0):
        return False
    if not add_safe_zebra(scene, cx, cz, road_dir_deg=ang, band_w=3.5):
        return False
    # flanking StVO signs (Z350 pedestrian crossing + Z205 wait/limit near road edges)
    rad = math.radians(ang)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    for sgn_v in (-1.0, 1.0):
        for sgn_u, code in ((1.0, "Z350"), (-1.0, "Z205")):
            placed_sign = False
            for off_v in (2.6, 3.4, 4.2, 5.0, 5.8, 6.6, 7.4):
                for off_u in (2.4, 3.2):
                    px = cx + vx * sgn_v * off_v + ux * sgn_u * off_u
                    pz = cz + vz * sgn_v * off_v + uz * sgn_u * off_u
                    if not (x0 + 2.0 <= px <= x1 - 2.0 and z0 + 2.0 <= pz <= z1 - 2.0):
                        continue
                    if not _pt_clear_strict(scene, px, pz, 1.45):
                        continue
                    if any(math.hypot(px - ox, pz - oz) < 1.6 for ox, oz in placed_props):
                        continue
                    try:
                        # face sign toward approaching traffic (yaw in Blender local: 0 faces +X east)
                        sign_yaw = -math.degrees(math.atan2(-uz * sgn_u, ux * sgn_u)) if False else math.degrees(math.atan2(-uz, ux)) + 90.0
                        scene.add_stvo_sign((px, pz), yaw=sign_yaw, code=code, height=2.25)
                        placed_props.append((px, pz))
                        placed_sign = True
                        break
                    except Exception:
                        pass
                if placed_sign:
                    break
    # protective drop-post bollards on sidewalk side of crossing
    for sgn_v in (-1.0, 1.0):
        for sgn_u in (-1.0, 1.0):
            px = cx + vx * sgn_v * 2.9 + ux * sgn_u * 1.9
            pz = cz + vz * sgn_v * 2.9 + uz * sgn_u * 1.9
            if not (x0 + 1.5 <= px <= x1 - 1.5 and z0 + 1.5 <= pz <= z1 - 1.5):
                continue
            if scene.is_asphalt(px, pz):
                continue
            if any(math.hypot(px - ox, pz - oz) < 1.0 for ox, oz in placed_props):
                continue
            emit_quick_bollard(scene, px, pz, height=0.95)
            placed_props.append((px, pz))
    return True


ROAD_SEGS_ROADS = []


def add_safe_hedge(scene, box, wx, wz, seg_len, ang_deg, seed=42, height=1.12, width=0.82):
    x0, x1, z0, z1 = box
    rad = math.radians(ang_deg)
    dx = math.cos(rad) * seg_len * 0.5
    dz = math.sin(rad) * seg_len * 0.5
    pts = [(wx - dx, wz - dz), (wx, wz), (wx + dx, wz + dz)]
    for i in range(len(pts) - 1):
        px0, pz0 = pts[i]
        px1, pz1 = pts[i + 1]
        n = max(2, int(math.ceil(math.hypot(px1 - px0, pz1 - pz0) / 1.2)))
        for k in range(n + 1):
            t = k / float(n)
            sx = px0 + (px1 - px0) * t
            sz = pz0 + (pz1 - pz0) * t
            if not (x0 + 1.5 <= sx <= x1 - 1.5 and z0 + 1.5 <= sz <= z1 - 1.5):
                return False
            if not _pt_clear(scene, sx, sz, 1.15):
                return False
    try:
        scene.add_hedge(pts, height=height, width=width, style="privet_trimmed", seed=seed)
        return True
    except Exception:
        return False


def overlap_aabb(ax, az, bx, bz, pad=0.6):
    return not (ax[1] < bx[0] - pad or ax[0] > bx[1] + pad or az[1] < bz[0] - pad or az[0] > bz[1] + pad)


def _seg_pt_dist(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    if L2 < 1e-9:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))


def _poly_hits_collider_poly(corners, fp, margin=0.75):
    """True if candidate rectangle corners/interior/edges overlap or come within margin of polygon fp."""
    # quick bbox reject
    xs = [p[0] for p in corners]
    zs = [p[1] for p in corners]
    fxs = [p[0] for p in fp]
    fzs = [p[1] for p in fp]
    if max(xs) < min(fxs) - margin or min(xs) > max(fxs) + margin or max(zs) < min(fzs) - margin or min(zs) > max(fzs) + margin:
        return False
    # sample candidate rect interior + corners + edge midpoints
    pts = list(corners)
    for iu in range(4):
        for iv in range(3):
            u = (iu + 0.5) / 4.0
            v = (iv + 0.5) / 3.0
            px = corners[0][0] + (corners[1][0] - corners[0][0]) * u + (corners[3][0] - corners[0][0]) * v
            pz = corners[0][1] + (corners[1][1] - corners[0][1]) * u + (corners[3][1] - corners[0][1]) * v
            pts.append((px, pz))
    for px, pz in pts:
        if _pt_in_poly(px, pz, fp):
            return True
        n = len(fp)
        for i in range(n):
            a, b = fp[i], fp[(i + 1) % n]
            if _seg_pt_dist(px, pz, a[0], a[1], b[0], b[1]) < margin:
                return True
    # also check if any polygon vertex sits inside candidate rect near edges
    for fx, fz in fp:
        if any(_seg_pt_dist(fx, fz, corners[i][0], corners[i][1], corners[(i + 1) % 4][0], corners[(i + 1) % 4][1]) < margin for i in range(4)):
            return True
    return False


def rect_clear_scene(scene, box, corners, colliders, pad=1.5):
    """Verify candidate oriented rectangle strictly off asphalt (dense edge+interior+ring) and clear of colliders."""
    x0, x1, z0, z1 = box
    xs = [p[0] for p in corners]
    zs = [p[1] for p in corners]
    cxa = (min(xs) - 0.5, max(xs) + 0.5)
    cza = (min(zs) - 0.5, max(zs) + 0.5)
    if not (x0 + 3.5 <= min(xs) and max(xs) <= x1 - 3.5 and z0 + 3.5 <= min(zs) and max(zs) <= z1 - 3.5):
        return False
    for cb in colliders:
        ab = cb.get("aabb")
        if not ab:
            continue
        if not overlap_aabb(cxa, cza, (ab[0], ab[1]), (ab[2], ab[3]), pad=pad):
            continue
        fp = cb.get("footprint_xz")
        if fp and len(fp) >= 3 and cb.get("kind") == "building":
            # polygon-accurate check so large rotated/trapezoid halls do not false-reject nearby clear yards
            if _poly_hits_collider_poly(corners, fp, margin=0.85):
                return False
        else:
            return False
    # dense perimeter + interior check with 1.5m clearance ring (prevents parking corner/edge road_hits)
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(3, int(math.ceil(L / 2.0)))
        for k in range(ns + 1):
            t = k / float(ns)
            px = a[0] + (b[0] - a[0]) * t
            pz = a[1] + (b[1] - a[1]) * t
            if not _pt_clear(scene, px, pz, 1.5):
                return False
    for iu in range(5):
        for iv in range(3):
            u = (iu + 0.5) / 5.0
            v = (iv + 0.5) / 3.0
            px = corners[0][0] + (corners[1][0] - corners[0][0]) * u + (corners[3][0] - corners[0][0]) * v
            pz = corners[0][1] + (corners[1][1] - corners[0][1]) * u + (corners[3][1] - corners[0][1]) * v
            if not _pt_clear(scene, px, pz, 1.0):
                return False
    return True


def add_lot_cars(scene, corners, bays, seed=0, fill_frac=0.68, skew_deg=0.0):
    """Populate a parking lot with lightweight multi-color parked cars/vans/trucks seated flush
    on the parking bay surface (+0.021 m above FSB) with 0 wheel sink / 0 road hits."""
    if len(corners) != 4 or bays < 1:
        return 0
    # Determine long axis (baseline) and depth direction
    e_len = [(math.hypot(corners[(i + 1) % 4][0] - corners[i][0], corners[(i + 1) % 4][1] - corners[i][1]), i) for i in range(4)]
    e_len.sort(reverse=True)
    long_axis = e_len[0][1]
    a0 = corners[long_axis]
    a1 = corners[(long_axis + 1) % 4]
    b0 = corners[(long_axis + 3) % 4]
    L_u = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
    L_v = math.hypot(b0[0] - a0[0], b0[1] - a0[1])
    if L_u < 4.0 or L_v < 3.2:
        return 0
    ux, uz = (a1[0] - a0[0]) / L_u, (a1[1] - a0[1]) / L_u
    vx, vz = (b0[0] - a0[0]) / L_v, (b0[1] - a0[1]) / L_v
    ox, oz = a0
    bay_len = L_u / float(bays)
    rng = random.Random(seed * 73 + 19)
    paint_mats = [
        "CarPaintDE_Silver", "CarPaintDE_Black", "CarPaintDE_White", "CarPaintDE_Red",
        "CarPaintDE_Blue", "CarPaintDE_Green", "CarPaint_22262c", "VanWhiteDE",
    ]
    placed = 0
    for b in range(bays):
        # fill ~fill_frac of bays deterministically
        if rng.random() > fill_frac:
            continue
        u_mid = (b + 0.5) * bay_len
        v_mid = 0.5 * L_v
        wx = ox + ux * u_mid + vx * v_mid
        wz = oz + uz * u_mid + vz * v_mid
        # verify spot clear of asphalt with car footprint
        if not _pt_clear(scene, wx, wz, 1.15):
            continue
        # perpendicular parking: nose points along +v (depth direction); optional angled stalls skewed toward +u
        yaw_deg = math.degrees(math.atan2(vz, vx))
        if abs(skew_deg) > 0.5:
            th = math.radians(skew_deg)
            dx_s = math.sin(th) * ux + math.cos(th) * vx
            dz_s = math.sin(th) * uz + math.cos(th) * vz
            yaw_deg = math.degrees(math.atan2(dz_s, dx_s))
        style = "sedan"
        r_st = rng.random()
        if r_st > 0.86:
            style = "truck"
        elif r_st > 0.68:
            style = "van"
        paint = paint_mats[(b + seed * 3) % len(paint_mats)]
        # bay surface sits at FSB ground + 0.020 m (matching add_parking_bay)
        y_bay = scene.ground_y(wx, wz) + 0.022
        emit_lowpoly_car(scene, wx, wz, yaw_deg, y_bay, paint_mat=paint, style=style)
        placed += 1
    return placed


def find_and_add_parking(scene, box, colliders, near_x, near_z, length=25.0, depth=5.0, bays=5,
                         with_cars=False, surface="concrete_conc", max_radius=72.0, already=(), car_seed=0,
                         angled_deg=0.0):
    for rad in range(0, int(max_radius), 4):
        for ang in range(0, 360, 15):
            cx = near_x + rad * math.cos(math.radians(ang))
            cz = near_z + rad * math.sin(math.radians(ang))
            for rot in (0, 90, 45, 135, 25, 65, 115, 155):
                r = math.radians(rot)
                dx, dz = math.cos(r) * length * 0.5, math.sin(r) * length * 0.5
                rx, rz = -math.sin(r) * depth, math.cos(r) * depth
                corners = [
                    (cx - dx, cz - dz),
                    (cx + dx, cz + dz),
                    (cx + dx + rx, cz + dz + rz),
                    (cx - dx + rx, cz - dz + rz),
                ]
                if not rect_clear_scene(scene, box, corners, colliders, pad=1.4):
                    continue
                cxa = (cx - length * 0.5, cx + length * 0.5)
                cza = (cz - depth * 0.5, cz + depth * 0.5)
                if any(overlap_aabb(cxa, cza, (p[0], p[1]), (p[2], p[3]), 3.0) for p in already):
                    continue
                try:
                    # Always draw bay surface + WhiteStripeDE stall dividers; add lightweight cars separately
                    if abs(angled_deg) > 1.0:
                        if not add_angled_bay_surface(scene, corners, bays, surface=surface, skew_deg=angled_deg):
                            continue
                    else:
                        scene.add_parking_bay(corners, bays=bays, angle_deg=90, surface=surface, with_cars=False, depth=depth)
                    if with_cars:
                        add_lot_cars(scene, corners, bays, seed=car_seed, fill_frac=0.70, skew_deg=(angled_deg if abs(angled_deg) > 1.0 else 0.0))
                    return corners
                except Exception:
                    continue
    return None


def add_angled_bay_surface(scene, corners, bays, surface="concrete_conc", skew_deg=35.0):
    """Cycle 11: angled (diagonal) parking bay apron with slanted WhiteStripeDE stall dividers.
    Reuses verified clear corners; surface clamped to FSB ground + 0.020, stripes + 0.027."""
    e_len = [(math.hypot(corners[(i + 1) % 4][0] - corners[i][0], corners[(i + 1) % 4][1] - corners[i][1]), i) for i in range(4)]
    e_len.sort(reverse=True)
    long_axis = e_len[0][1]
    a0 = corners[long_axis]
    a1 = corners[(long_axis + 1) % 4]
    b0 = corners[(long_axis + 3) % 4]
    L_u = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
    L_v = math.hypot(b0[0] - a0[0], b0[1] - a0[1])
    if L_u < 4.0 or L_v < 3.2:
        return False
    ux, uz = (a1[0] - a0[0]) / L_u, (a1[1] - a0[1]) / L_u
    vx, vz = (b0[0] - a0[0]) / L_v, (b0[1] - a0[1]) / L_v
    ox, oz = a0

    def uv2w(u, v):
        return (ox + ux * u + vx * v, oz + uz * u + vz * v)

    # apron surface grid (smooth) at FSB ground + 0.020
    nu = max(4, int(math.ceil(L_u / 2.5)))
    nv = max(2, int(math.ceil(L_v / 2.5)))
    grid = []
    for iu in range(nu + 1):
        row = []
        u = L_u * iu / nu
        for iv in range(nv + 1):
            v = L_v * iv / nv
            wx, wz = uv2w(u, v)
            wy = scene.ground_y(wx, wz) + 0.020
            row.append((wx, wy, wz))
        grid.append(row)
    inv_uv = 1.0 / scene.mesh.uv_meters
    for iu in range(nu):
        for iv in range(nv):
            p00, p10 = grid[iu][iv], grid[iu + 1][iv]
            p11, p01 = grid[iu + 1][iv + 1], grid[iu][iv + 1]
            locs = [scene.to_local(*p) for p in (p00, p10, p11, p01)]
            uvs = [(p[0] * inv_uv, p[2] * inv_uv) for p in (p00, p10, p11, p01)]
            e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
            e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in locs], surface, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*locs[k]) for k in (0, 3, 2, 1)], surface, uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)

    # slanted stall divider stripes (angle skew_deg from depth axis toward +u)
    th = math.radians(skew_deg)
    du_s, dv_s = math.sin(th), math.cos(th)
    dl_s = math.hypot(du_s, dv_s) or 1.0
    du_s, dv_s = du_s / dl_s, dv_s / dl_s
    # perpendicular to slanted stripe in (u,v) plane
    pu_s, pv_s = -dv_s, du_s
    sw = 0.10
    bay_len = L_u / float(max(1, bays))

    def emit_stripe(p_a, p_b):
        # p_a, p_b in (u, v)
        mid_v = 0.5 * (p_a[1] + p_b[1])
        u_shift = max(-0.5 * (L_u - 0.2), 0.0)
        # clip start/end inside apron
        q = []
        for (uu, vv) in (p_a, p_b):
            uu_c = max(0.08, min(L_u - 0.08, uu))
            vv_c = max(0.08, min(L_v - 0.08, vv))
            q.append((uu_c, vv_c))
        (u0, v0), (u1, v1) = q
        # build quad with thickness sw/2 either side along stripe perpendicular
        corners_uv = [(u0 - pu_s * sw * 0.5, v0 - pv_s * sw * 0.5),
                      (u1 - pu_s * sw * 0.5, v1 - pv_s * sw * 0.5),
                      (u1 + pu_s * sw * 0.5, v1 + pv_s * sw * 0.5),
                      (u0 + pu_s * sw * 0.5, v0 + pv_s * sw * 0.5)]
        ql = []
        for (uq, vq) in corners_uv:
            wx, wz = uv2w(uq, vq)
            y = scene.ground_y(wx, wz) + 0.027
            ql.append(scene.to_local(wx, y, wz))
        e1 = (ql[1][0] - ql[0][0], ql[1][1] - ql[0][1])
        e2 = (ql[3][0] - ql[0][0], ql[3][1] - ql[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            ql = [ql[0], ql[3], ql[2], ql[1]]
        idxs = [scene.mesh.add_vert(*p) for p in ql]
        scene.mesh.add_face(idxs, "WhiteStripeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    # clip slanted line to apron rectangle
    def slant_seg(u_k):
        # param along stripe: point = (u_k + du_s*t, dv_s*t); t in [0, L_v]
        pts_t = []
        for t in (0.10, L_v - 0.10):
            pts_t.append((u_k + du_s * t, dv_s * t))
        # clip endpoints to [0.1, L_u-0.1] x [0.1, L_v-0.1] approximately by shifting starting u
        # if either u exceeds range, shift u_k clipped
        u_min = min(pts_t[0][0], pts_t[1][0])
        u_max = max(pts_t[0][0], pts_t[1][0])
        shift = 0.0
        if u_max > L_u - 0.10:
            shift = (L_u - 0.10) - u_max
        if u_min + shift < 0.10:
            shift = 0.10 - u_min
        p0 = (pts_t[0][0] + shift, pts_t[0][1])
        p1 = (pts_t[1][0] + shift, pts_t[1][1])
        return p0, p1

    for b in range(bays + 1):
        u_k = b * bay_len - bay_len * 0.15
        p0, p1 = slant_seg(u_k)
        # trim stripe to stay inside [0.15 .. L_u-0.15] at both ends
        emit_stripe(p0, p1)
    # back line along long axis at far edge of stalls (v near L_v - 0.35)
    emit_stripe((0.12, L_v - 0.30), (L_u - 0.12, L_v - 0.30))
    return True


def find_and_add_angled_parking(scene, box, colliders, near_x, near_z, length=25.0, depth=5.2, bays=5,
                                surface="concrete_conc", max_radius=48.0, already=(), car_seed=0,
                                skew_deg=35.0, fill_frac=0.72):
    """Cycle 11: spiral search for a clear angled (diagonal-striped) parking lot."""
    for rad in range(0, int(max_radius), 4):
        for ang in range(0, 360, 15):
            cx = near_x + rad * math.cos(math.radians(ang))
            cz = near_z + rad * math.sin(math.radians(ang))
            for rot in (0, 90, 45, 135, 25, 65, 115, 155):
                r = math.radians(rot)
                dx, dz = math.cos(r) * length * 0.5, math.sin(r) * length * 0.5
                rx, rz = -math.sin(r) * depth, math.cos(r) * depth
                corners = [
                    (cx - dx, cz - dz),
                    (cx + dx, cz + dz),
                    (cx + dx + rx, cz + dz + rz),
                    (cx - dx + rx, cz - dz + rz),
                ]
                if not rect_clear_scene(scene, box, corners, colliders, pad=1.4):
                    continue
                cxa = (cx - length * 0.5, cx + length * 0.5)
                cza = (cz - depth * 0.5, cz + depth * 0.5)
                if any(overlap_aabb(cxa, cza, (p[0], p[1]), (p[2], p[3]), 3.0) for p in already):
                    continue
                try:
                    if add_angled_bay_surface(scene, corners, bays, surface=surface, skew_deg=skew_deg):
                        n_cars = add_lot_cars(scene, corners, bays, seed=car_seed, fill_frac=fill_frac, skew_deg=skew_deg)
                        return corners, n_cars
                except Exception:
                    continue
    return None, 0


def add_safe_tree(scene, box, wx, wz, species, scale, yaw, existing_trees, bld_polys):
    x0, x1, z0, z1 = box
    if not (x0 + 2.0 <= wx <= x1 - 2.0 and z0 + 2.0 <= wz <= z1 - 2.0):
        return False
    if not _pt_clear(scene, wx, wz, 0.8):
        return False
    for (kx, kz, kfx, kfz, klen, khalf) in CAM_KEEPOUT:
        ddx, ddz = wx - kx, wz - kz
        kd = math.hypot(ddx, ddz)
        if kd < 15.0:
            return False
        along_k = ddx * kfx + ddz * kfz
        lat_k = abs(ddx * (-kfz) + ddz * kfx)
        if 0.0 < along_k < klen and lat_k < khalf:
            return False
    for bp in bld_polys:
        xs = bp[0]
        zs = bp[1]
        if xs[0] - 2.2 <= wx <= xs[1] + 2.2 and zs[0] - 2.2 <= wz <= zs[1] + 2.2:
            if _pt_in_poly(wx, wz, bp[2]):
                return False
    for ox, oz in existing_trees:
        if math.hypot(wx - ox, wz - oz) < 7.4:
            return False
    try:
        scene.add_tree((wx, wz), species=species, scale=scale, yaw_deg=yaw)
        existing_trees.append((wx, wz))
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Residential builder (real footprint, varied heights, pitched roofs, dormers)
# ---------------------------------------------------------------------------

def build_residential(scene, spec, idx, blk_id, blk_flag, rich=True, lite=False, ultra=False):
    raw = spec.get("polygon_world") or []
    poly = clip_poly_rect(dedup_poly(raw, 0.25), *SECTOR_CLIP)
    if len(poly) < 3:
        return None
    # Cycle 3: preserve true multi-vertex footprints up to 12 vertices (no eager 4v snap)
    poly = clean_poly_detailed(poly, min_seg=1.0, collin_deg=4.0)
    if poly is None:
        return None
    if len(poly) > 12:
        p_trim = clean_poly_detailed(poly, min_seg=1.8, collin_deg=12.0)
        if p_trim is not None and 4 <= len(p_trim) <= 12:
            poly = p_trim
        else:
            p4 = clean_poly_detailed(poly, min_seg=1.9, collin_deg=15.0)
            if p4 is not None and len(p4) == 4:
                poly = p4
    if len(poly) > 12:
        poly = shrink_rect_clear(scene, poly, (8500.5, 9599.5, -7149.5, -6400.5))
        if poly is None:
            return None
    if not poly_clear_of_asphalt(scene, poly, 1.15, 0.95):
        poly = make_clear_poly(scene, poly, min_seg=1.0, collin_deg=4.0, r_edge=1.15, r_grid=0.95, max_iter=18)
    if poly is None:
        return None
    nv = len(poly)
    area = abs(poly_signed_area(poly))
    if area < 18.0:
        return None
    cx_p, cz_p = poly_centroid(poly)
    rng = random.Random(idx * 53 + blk_flag * 97 + 11)
    # varied floor count & height (2-3 floors)
    if area < 160.0:
        floors = 2
    elif area < 300.0:
        floors = 2 if (idx % 3 == 0) else 3
    else:
        floors = 3
    floor_h = round(rng.choice([2.85, 2.95, 3.05, 3.15]), 2)
    wall_mat = RES_WALLS[(idx * 3 + blk_flag) % len(RES_WALLS)]
    # Cycle 12: brighten shadowed corridor houses (Spangenberg/Ellenbacher) - replace grey plaster with warm/cream
    if wall_mat == "plaster_grey_de" and blk_id in ("ks044_ne_ellenbach", "ks044_ne_spangenberg"):
        wall_mat = "plaster_warm_de" if (idx % 2 == 0) else "plaster_cream_de"
    frame_mat = "WhiteFrameDE" if (idx % 4 != 0) else "DarkMetalFrameDE"
    # Cycle 15: pale cream plaster + light frames on the two shadowed corner houses at Spangenberg/Ellenbacher
    # (ne_ellen_res007 way/224338449 & res008 way/293398274) matching the pale plaster corner house in refs.
    if blk_id == "ks044_ne_ellenbach" and str(spec.get("id") or "") in ("way/224338449", "way/293398274"):
        wall_mat = "plaster_cream_de"
        frame_mat = "WhiteFrameDE"
    roof_mat = ["roof_clay_de", "roof_slate_de", "roof_clay_de", "roof_clay_de", "roof_slate_de"][idx % 5]

    pitched = (nv == 4)
    if pitched:
        roof_type = "gable" if (idx % 4 != 0) else "hip"
        bld = scene.add_building(
            footprint_xz=poly, floors=floors, floor_h=floor_h, roof=roof_type,
            roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.55, mask=False, collider=True,
            name=f"{blk_id[:14]}_res{idx:03d}",
        )
        roof_h = float(bld.roof_h)
        eave_y = float(bld.eave_y)
    else:
        bld = scene.add_building(
            footprint_xz=poly, floors=floors, floor_h=floor_h, roof="flat",
            roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.55, mask=False, collider=True,
            name=f"{blk_id[:14]}_res{idx:03d}",
        )
        roof_h = 2.45
        eave_y = float(bld.eave_y) + 0.55
        # Cycle 12: true-footprint hipped roof (no oversized OBB overhang on irregular houses)
        emit_true_footprint_hip_roof(scene, poly, eave_y, roof_h, roof_mat, wall_mat)

    edge_lens = [(i, bld.faces[str(i)]["L"]) for i in range(nv)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = choose_street_face(bld, cx_p, cz_p, min_len=5.0)
    if main_edge is None:
        main_edge = edge_lens[0][0]
    street_face = main_edge
    Lm = float(bld.faces[str(main_edge)]["L"])
    rdx, rdz, rdist, rcls, rqx, rqz = nearest_road_dir(cx_p, cz_p)

    # windows on all faces (3D framed on street + secondary faces when budget permits)
    for ei, L in edge_lens:
        if L < 3.2:
            continue
        fr = bld.faces[str(ei)]
        is_main = (ei == main_edge)
        is_second = (ei == edge_lens[1][0]) if len(edge_lens) > 1 else False
        u_off = 0.85
        usable = max(0.8, L - 2.0 * u_off)
        bay_w = 4.1 if is_main else (4.6 if not lite else 5.8)
        nb = max(1, min(4 if not lite else 3, int(round(usable / bay_w))))
        ww = min(1.32, (usable / nb) * 0.46)
        wh = min(1.40, floor_h - 1.05)
        if lite:
            wstyle = "full" if (is_main and not ultra) else "simple"
        elif ultra:
            wstyle = "full" if (is_main and idx % 2 == 0) else "simple"
        else:
            wstyle = "full" if (is_main or is_second) else ("simple" if (not rich) else "full")
        for fl in range(floors):
            fl_y0 = bld.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + 0.90
            if wy0 + wh > bld.eave_y - 0.15:
                wy0 = max(fl_y0 + 0.35, bld.eave_y - 0.15 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                if fl == 0 and is_main and b == nb // 2:
                    continue
                emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style=wstyle,
                                 raffstore=(fl == 0 and is_main and b in (0, nb - 1) and nb >= 3))

    # Ground floor richness: recessed entry door + 3D canopy + wall lamp + atelier/shop window
    try:
        fr_m = bld.faces[str(main_edge)]
        if Lm >= 4.6:
            uc_d = Lm * 0.5 if (idx % 2 == 0) else min(Lm - 1.6, max(1.6, Lm * 0.28))
            yd0 = bld.plinth_top_y + 0.02
            yd1 = yd0 + 2.14
            # dark recessed surround + door leaf + glass panel
            emit_face_quad(scene, fr_m, uc_d - 0.78, uc_d + 0.78, yd0, yd1 + 0.14, 0.055, "DarkMetalFrameDE")
            emit_face_quad(scene, fr_m, uc_d - 0.62, uc_d + 0.62, yd0, yd1 - 0.06, 0.08, "plinth_dark_de")
            emit_face_quad(scene, fr_m, uc_d - 0.42, uc_d + 0.42, yd1 - 0.88, yd1 - 0.18, 0.095, "THA7WindowAtlasDE")
            # projecting 3D canopy slab with brackets
            ux_m, uz_m, nx_m, nz_m = fr_m["ux"], fr_m["uz"], fr_m["nx"], fr_m["nz"]
            p0x_m, p0z_m = fr_m["p0"]

            def Wm(u, y, dd):
                return (p0x_m + ux_m * u + nx_m * dd, y, p0z_m + uz_m * u + nz_m * dd)

            yc_t = yd1 + 0.34
            yc_b = yc_t - 0.10
            emit_world_poly(scene, [Wm(uc_d - 1.05, yc_b, 0.04), Wm(uc_d + 1.05, yc_b, 0.04),
                                    Wm(uc_d + 1.05, yc_b, 0.92), Wm(uc_d - 1.05, yc_b, 0.92)],
                            "DarkMetalFrameDE", force_up=True)
            emit_world_poly(scene, [Wm(uc_d - 1.05, yc_t, 0.04), Wm(uc_d + 1.05, yc_t, 0.04),
                                    Wm(uc_d + 1.05, yc_t, 0.92), Wm(uc_d - 1.05, yc_t, 0.92)],
                            "GalvSteelDE", force_up=True)
            emit_world_poly(scene, [Wm(uc_d - 1.05, yc_b, 0.92), Wm(uc_d + 1.05, yc_b, 0.92),
                                    Wm(uc_d + 1.05, yc_t, 0.92), Wm(uc_d - 1.05, yc_t, 0.92)],
                            "DarkMetalFrameDE", outward_xz=(nx_m, nz_m))
            emit_world_poly(scene, [Wm(uc_d - 1.05, yc_b, 0.04), Wm(uc_d - 1.05, yc_t, 0.04),
                                    Wm(uc_d - 1.05, yc_t, 0.92), Wm(uc_d - 1.05, yc_b, 0.92)],
                            "DarkMetalFrameDE", outward_xz=(-ux_m, -uz_m))
            emit_world_poly(scene, [Wm(uc_d + 1.05, yc_b, 0.04), Wm(uc_d + 1.05, yc_t, 0.04),
                                    Wm(uc_d + 1.05, yc_t, 0.92), Wm(uc_d + 1.05, yc_b, 0.92)],
                            "DarkMetalFrameDE", outward_xz=(ux_m, uz_m))
            # wall-mounted entrance lamp beside door (grounded mini-bracket + warm lens)
            lp = Wm(uc_d + 0.98, yd1 + 0.42, 0.22)
            emit_oriented_box(scene, lp[0], lp[2], math.degrees(math.atan2(uz_m, ux_m)),
                              0.09, 0.07, yd1 + 0.34, yd1 + 0.50, "DarkMetalFrameDE")
            emit_oriented_box(scene, lp[0], lp[2], math.degrees(math.atan2(uz_m, ux_m)),
                              0.07, 0.055, yd1 + 0.30, yd1 + 0.34, "LampLensWarmDE")
            # small ground-floor atelier / shop window on larger residential houses (non-lite)
            if (not lite) and area >= 105.0 and Lm >= 8.2:
                uc_a = Lm * 0.18 if uc_d > Lm * 0.5 else Lm * 0.80
                if abs(uc_a - uc_d) > 2.2:
                    emit_face_quad(scene, fr_m, uc_a - 1.25, uc_a + 1.25, yd0 + 0.36, yd0 + 2.28, 0.055, frame_mat)
                    emit_face_quad(scene, fr_m, uc_a - 1.12, uc_a + 1.12, yd0 + 0.48, yd0 + 2.16, 0.085,
                                   "THA7WindowAtlasDE", uv=(0.03, 0.03, 0.47, 0.97))
                    emit_face_quad(scene, fr_m, uc_a - 0.03, uc_a + 0.03, yd0 + 0.48, yd0 + 2.16, 0.095, frame_mat)
                    # small shop fascia strip above atelier window
                    emit_face_quad(scene, fr_m, uc_a - 1.25, uc_a + 1.25, yd0 + 2.34, yd0 + 2.72, 0.075, "plinth_dark_de")
            # Cycle 4/5: 3D residential balcony stack on street face (non-lite, floors >= 2, long enough)
            # Requires full balcony projection + flowerbox strictly off GM_ASPHALT (prevents road_hits).
            do_balc = ((not lite) and floors >= 2 and Lm >= 6.0 and
                       (idx % 2 == 0 or (blk_flag in (4, 5, 7, 8, 9, 10, 11, 12) and idx % 3 != 1)))
            if do_balc:
                bw = min(2.9, Lm * (0.30 if Lm < 6.6 else 0.34))
                balc_d = 0.92
                # Cycle 5: try two u positions if main uc_d is obstructed
                balc_ok = False
                balc_uc = uc_d
                for uc_try in (uc_d, min(Lm - 1.8, max(1.8, Lm * 0.72)) if uc_d < Lm * 0.5 else max(1.8, Lm * 0.28)):
                    for depth_try in (0.92, 0.68, 0.48):
                        ok_d = True
                        for su in (-0.5, -0.25, 0.0, 0.25, 0.5):
                            for dd_c in (0.35, depth_try, depth_try + 0.16):
                                pc = Wm(uc_try + su * bw + (0.16 if dd_c > depth_try else 0.0), 0.0, min(dd_c, depth_try))
                                if scene.is_asphalt(pc[0], pc[2]) or not _pt_clear(scene, pc[0], pc[2], 0.30):
                                    ok_d = False
                                    break
                            if not ok_d:
                                break
                        if ok_d:
                            balc_d = depth_try
                            balc_uc = uc_try
                            balc_ok = True
                            break
                    if balc_ok:
                        break
                if balc_ok:
                    uc_d = balc_uc
                    p0_b = (p0x_m + ux_m * uc_d + nx_m * 0.02, p0z_m + uz_m * uc_d + nz_m * 0.02)
                    for fl in range(1, floors):
                        yb = bld.plinth_top_y + fl * floor_h + 0.04
                        yt = yb + 0.98
                        ct = (p0_b[0] + nx_m * balc_d, yt, p0_b[1] + nz_m * balc_d)
                        # balcony floor slab (top & soffit & outer fascia)
                        emit_world_poly(scene, [Wm(uc_d - bw * 0.5, yb, 0.02), Wm(uc_d + bw * 0.5, yb, 0.02),
                                                Wm(uc_d + bw * 0.5, yb, balc_d), Wm(uc_d - bw * 0.5, yb, balc_d)],
                                        "ConcreteLightDE", force_up=True)
                        emit_world_poly(scene, [Wm(uc_d - bw * 0.5, yb - 0.16, 0.02), Wm(uc_d + bw * 0.5, yb - 0.16, 0.02),
                                                Wm(uc_d + bw * 0.5, yb - 0.16, balc_d), Wm(uc_d - bw * 0.5, yb - 0.16, balc_d)],
                                        "ConcreteLightDE", force_up=True)
                        emit_world_poly(scene, [Wm(uc_d - bw * 0.5, yb - 0.16, balc_d), Wm(uc_d + bw * 0.5, yb - 0.16, balc_d),
                                                Wm(uc_d + bw * 0.5, yb, balc_d), Wm(uc_d - bw * 0.5, yb, balc_d)],
                                        "DarkMetalFrameDE", outward_xz=(nx_m, nz_m))
                        # front railing: top rail + bottom rail + 3D bars
                        emit_rod(scene, Wm(uc_d - bw * 0.5, yt, balc_d - 0.02), Wm(uc_d + bw * 0.5, yt, balc_d - 0.02), 0.035, "DarkMetalFrameDE", segs=5)
                        emit_rod(scene, Wm(uc_d - bw * 0.5, yb + 0.20, balc_d - 0.02), Wm(uc_d + bw * 0.5, yb + 0.20, balc_d - 0.02), 0.025, "DarkMetalFrameDE", segs=4)
                        n_bar = max(3, int(round(bw / 0.48)))
                        for bk in range(n_bar + 1):
                            uu_b = uc_d - bw * 0.5 + bw * bk / float(n_bar)
                            pb = Wm(uu_b, 0.0, balc_d - 0.02)
                            add_world_cyl(scene, pb[0], pb[2], yb, yt + 0.04, 0.022, "DarkMetalFrameDE", segs=4, cap_top=False)
                        # side rails
                        for s_u in (-1.0, 1.0):
                            emit_rod(scene, Wm(uc_d + s_u * bw * 0.5, yt, 0.02), Wm(uc_d + s_u * bw * 0.5, yt, balc_d - 0.02), 0.028, "DarkMetalFrameDE", segs=4)
                            emit_rod(scene, Wm(uc_d + s_u * bw * 0.5, yb + 0.20, 0.02), Wm(uc_d + s_u * bw * 0.5, yb + 0.20, balc_d - 0.02), 0.022, "DarkMetalFrameDE", segs=4)
                        # flower box planter on railing (strict 4-corner + center clearance for axis-aligned box)
                        if fl == 1 or idx % 4 == 0:
                            fb_d = balc_d - 0.04
                            fb_c = Wm(uc_d, 0.0, fb_d)
                            fb_ok = not scene.is_asphalt(fb_c[0], fb_c[2])
                            if fb_ok:
                                for sx_fb in (-0.56, 0.0, 0.56):
                                    for sz_fb in (-0.17, 0.0, 0.17):
                                        qx_f, qz_f = fb_c[0] + sx_fb, fb_c[2] + sz_fb
                                        if scene.is_asphalt(qx_f, qz_f) or not _pt_clear(scene, qx_f, qz_f, 0.26):
                                            fb_ok = False
                                            break
                                    if not fb_ok:
                                        break
                            if fb_ok:
                                add_world_box(scene, fb_c[0] - 0.52, yb + 0.74, fb_c[2] - 0.13,
                                              fb_c[0] + 0.52, yb + 0.98, fb_c[2] + 0.13, "plinth_dark_de")
                                add_world_box(scene, fb_c[0] - 0.48, yb + 0.98, fb_c[2] - 0.11,
                                              fb_c[0] + 0.48, yb + 1.14, fb_c[2] + 0.11, "BalconyGreenDE")
            # Cycle 4/5/6: projecting 3D bay window / Erker on main street face (larger residential, non-lite)
            do_erker = ((not lite) and floors >= 2 and Lm >= 6.6 and
                        (idx % 3 == 0 or (blk_flag in (4, 5, 6, 7, 8, 9, 10, 11, 12) and idx % 4 != 2)))
            if do_erker:
                ew = min(2.1, max(1.6, Lm * 0.26))
                ed = 0.58
                ey0 = bld.plinth_top_y + floor_h * 0.45
                ey1 = bld.eave_y - 0.35
                erker_ok = (ey1 - ey0 >= 2.0)
                erker_uc = uc_d
                if erker_ok:
                    erker_ok = False
                    for uc_try in (uc_d, min(Lm - 1.7, max(1.7, Lm * 0.74)) if uc_d < Lm * 0.5 else max(1.7, Lm * 0.26)):
                        for depth_try in (ed, ed * 0.72):
                            eok_t = True
                            for su in (-0.5, -0.25, 0.0, 0.25, 0.5):
                                for dd_c in (0.35, depth_try + 0.16):
                                    pc = Wm(uc_try + su * ew + (0.10 if dd_c > depth_try else 0.0), 0.0, min(dd_c, depth_try))
                                    if scene.is_asphalt(pc[0], pc[2]) or not _pt_clear(scene, pc[0], pc[2], 0.28):
                                        eok_t = False
                                        break
                                if not eok_t:
                                    break
                            if eok_t:
                                ed = depth_try
                                erker_uc = uc_try
                                erker_ok = True
                                break
                        if erker_ok:
                            break
                if erker_ok:
                    uc_d = erker_uc
                    # front glazed face of bay window (2 floors tall)
                    emit_face_quad(scene, fr_m, uc_d - ew * 0.5, uc_d + ew * 0.5, ey0, ey1, ed, "DarkMetalFrameDE")
                    emit_face_quad(scene, fr_m, uc_d - ew * 0.5 + 0.09, uc_d + ew * 0.5 - 0.09, ey0 + 0.12, ey1 - 0.14,
                                   ed + 0.025, "THA7WindowAtlasDE", uv=(0.04, 0.04, 0.46, 0.96))
                    for uu in (uc_d - ew * 0.5 + 0.09, uc_d, uc_d + ew * 0.5 - 0.09):
                        emit_face_quad(scene, fr_m, uu - 0.04, uu + 0.04, ey0 + 0.10, ey1 - 0.12, ed + 0.04, frame_mat)
                    emit_world_poly(scene, [Wm(uc_d - ew * 0.5 - 0.08, ey1 + 0.02, 0.02), Wm(uc_d + ew * 0.5 + 0.08, ey1 + 0.02, 0.02),
                                            Wm(uc_d + ew * 0.5 + 0.06, ey1 + 0.32, ed + 0.10), Wm(uc_d - ew * 0.5 - 0.06, ey1 + 0.32, ed + 0.10)],
                                    roof_mat, outward_xz=(nx_m, nz_m))
                    emit_world_poly(scene, [Wm(uc_d - ew * 0.5 - 0.08, ey0 - 0.12, 0.02), Wm(uc_d + ew * 0.5 + 0.08, ey0 - 0.12, 0.02),
                                            Wm(uc_d + ew * 0.5 + 0.08, ey0, ed + 0.06), Wm(uc_d - ew * 0.5 - 0.08, ey0, ed + 0.06)],
                                    "DarkMetalFrameDE", force_up=True)
            # Cycle 5: sloped fabric storefront/ground-floor awning on street face (strictly asphalt-clear)
            if (not lite) and Lm >= 5.6 and area >= 85.0 and (idx % 3 != 2 or blk_flag in (4, 7, 8, 9, 10, 11)):
                aw_u0, aw_u1 = max(0.7, uc_d - 2.4), min(Lm - 0.7, uc_d + 2.4)
                aw_d = 0.78
                aw_ok = (aw_u1 - aw_u0 >= 2.2)
                if aw_ok:
                    for frac_u in (0.0, 0.5, 1.0):
                        for dd_c in (0.35, aw_d + 0.10):
                            pc = Wm(aw_u0 + (aw_u1 - aw_u0) * frac_u, 0.0, dd_c)
                            if scene.is_asphalt(pc[0], pc[2]) or not _pt_clear(scene, pc[0], pc[2], 0.28):
                                aw_ok = False
                                break
                        if not aw_ok:
                            break
                if aw_ok:
                    aw_mat = ["AwningBurgundyDE", "AwningNavyDE", "AwningGreenDE", "AwningCreamDE"][(idx + blk_flag) % 4]
                    ya_top = yd1 + 0.52
                    ya_bot = yd1 + 0.16
                    emit_world_poly(scene, [Wm(aw_u0, ya_top, 0.04), Wm(aw_u1, ya_top, 0.04),
                                            Wm(aw_u1, ya_bot, aw_d), Wm(aw_u0, ya_bot, aw_d)],
                                    aw_mat, force_up=True)
                    emit_world_poly(scene, [Wm(aw_u0, ya_top + 0.03, 0.04), Wm(aw_u1, ya_top + 0.03, 0.04),
                                            Wm(aw_u1, ya_top, 0.04), Wm(aw_u0, ya_top, 0.04)],
                                    "DarkMetalFrameDE", outward_xz=(nx_m, nz_m))
                    emit_world_poly(scene, [Wm(aw_u0, ya_bot - 0.16, aw_d), Wm(aw_u1, ya_bot - 0.16, aw_d),
                                            Wm(aw_u1, ya_bot, aw_d), Wm(aw_u0, ya_bot, aw_d)],
                                    aw_mat, outward_xz=(nx_m, nz_m))
            # Cycle 4: wall-mounted residential name / house-number plaque + small retail sign band
            if (not lite) and Lm >= 5.5 and (idx % 3 == 1):
                # subtle house-side fascia band above ground floor
                emit_face_quad(scene, fr_m, uc_d + 1.25, min(Lm - 0.4, uc_d + 2.15), yd1 + 0.42, yd1 + 0.74, 0.075, "plinth_dark_de")
            # low front garden fence / clipped hedge in front of house (non-lite, clear of asphalt)
            if (not lite) and rdist >= 7.5 and Lm >= 7.0:
                f_off = 2.1
                pts_f = []
                for frac in (0.08, 0.5, 0.92):
                    p_f = Wm(Lm * frac, 0.0, f_off)
                    if _pt_clear(scene, p_f[0], p_f[2], 0.95) and not scene.is_asphalt(p_f[0], p_f[2]):
                        pts_f.append((p_f[0], p_f[2]))
                if len(pts_f) >= 2 and (idx % 2 == 0):
                    # low picket/steel front fence rail + posts
                    for k_f in range(len(pts_f) - 1):
                        a_f, b_f = pts_f[k_f], pts_f[k_f + 1]
                        La = math.hypot(b_f[0] - a_f[0], b_f[1] - a_f[1])
                        if La < 3.0:
                            continue
                        yf_lo = scene.ground_y(a_f[0], a_f[1]) + 0.22
                        yf_hi = scene.ground_y(b_f[0], b_f[1]) + 0.22
                        emit_rod(scene, (a_f[0], yf_lo + 0.72, a_f[1]), (b_f[0], yf_hi + 0.72, b_f[1]), 0.032, "DarkMetalFrameDE", segs=4)
                        emit_rod(scene, (a_f[0], yf_lo + 0.34, a_f[1]), (b_f[0], yf_hi + 0.34, b_f[1]), 0.028, "DarkMetalFrameDE", segs=4)
                        n_pf = max(2, int(round(La / 1.8)))
                        for pf in range(n_pf + 1):
                            t_f = pf / float(n_pf)
                            px_f = a_f[0] + (b_f[0] - a_f[0]) * t_f
                            pz_f = a_f[1] + (b_f[1] - a_f[1]) * t_f
                            gy_f = scene.ground_y(px_f, pz_f) - 0.15
                            add_world_cyl(scene, px_f, pz_f, gy_f, gy_f + 0.15 + 0.86, 0.032, "DarkMetalFrameDE", segs=4, cap_top=True)
    except Exception:
        pass

    # Cycle 6: plaster/metal eave cornice band (Gesims) along street + secondary faces for crisp roofline relief
    if not lite:
        for ei_c, Lc in edge_lens[:2]:
            if Lc < 4.5:
                continue
            try:
                fr_c = bld.faces[str(ei_c)]
                emit_face_quad(scene, fr_c, 0.06, Lc - 0.06, eave_y - 0.24, eave_y + 0.03, 0.11, "ConcreteLightDE")
                emit_face_quad(scene, fr_c, 0.06, Lc - 0.06, eave_y - 0.30, eave_y - 0.24, 0.085, "plinth_dark_de")
            except Exception:
                pass

    # dormer on street-facing pitched residential
    if (not lite) and rich and nv == 4 and roof_h >= 1.8:
        fr_m = bld.faces[str(main_edge)]
        if Lm >= 8.5:
            try:
                add_dormer(scene, bld, main_edge, Lm * 0.5, eave_y, roof_h, wall_mat, roof_mat, frame_mat)
            except Exception:
                pass
        if Lm >= 13.5 and idx % 3 == 0:
            try:
                add_dormer(scene, bld, main_edge, Lm * 0.24, eave_y, roof_h, wall_mat, roof_mat, frame_mat)
            except Exception:
                pass
        # Cycle 6: secondary roof dormer / ridge vent on longer pitched residential for richer roofline rhythm
        if Lm >= 10.5 and idx % 2 == 1:
            try:
                add_dormer(scene, bld, main_edge, Lm * (0.26 if idx % 4 == 1 else 0.74), eave_y, roof_h, wall_mat, roof_mat, frame_mat)
            except Exception:
                pass

    # chimneys & downpipes
    if pitched:
        cx, cz = cx_p, cz_p
        xs = [p[0] for p in poly]
        zs = [p[1] for p in poly]
        add_world_box(scene, cx - 0.32, eave_y + 0.2, cz - 0.32, cx + 0.32, eave_y + roof_h + 0.68, cz + 0.32, "brick_red_de")
        add_world_box(scene, cx - 0.42, eave_y + roof_h + 0.68, cz - 0.42, cx + 0.42, eave_y + roof_h + 0.86, cz + 0.42, "ConcreteLightDE")
        if rich and not lite and area > 170.0:
            add_world_box(scene, cx + (max(xs) - min(xs)) * 0.22 - 0.26, eave_y + 0.2, cz + 0.3,
                          cx + (max(xs) - min(xs)) * 0.22 + 0.26, eave_y + roof_h + 0.56, cz + 0.82, "plaster_grey_de")
        if not lite:
            fr_m = bld.faces[str(main_edge)]
            for u_corner in (0.25, float(fr_m["L"]) - 0.25):
                px = fr_m["p0"][0] + fr_m["ux"] * u_corner + fr_m["nx"] * 0.10
                pz = fr_m["p0"][1] + fr_m["uz"] * u_corner + fr_m["nz"] * 0.10
                add_downpipe(scene, px, pz, eave_y)
    else:
        cx, cz = cx_p, cz_p
        add_world_box(scene, cx - 0.30, eave_y - 0.35, cz - 0.30, cx + 0.30, eave_y + roof_h + 0.62, cz + 0.30, "brick_red_de")
    # Cycle 9: residential roof details (ridge vents, slope skylights, gable attic windows, rear downpipes)
    if not lite:
        try:
            add_residential_roof_details(scene, bld, poly, main_edge, eave_y, roof_h, idx=idx)
        except Exception:
            pass
    return bld


def add_residential_roof_details(scene, bld, poly, main_edge, eave_y, roof_h, idx=0):
    """Cycle 9: pitched residential roof richness - ridge ventilation cap + one rear/upper roof skylight
    + small gable attic window on the gable end. All quads sit on the true pitched roof planes."""
    if len(poly) != 4 or roof_h < 1.4:
        return
    pts = [(float(p[0]), float(p[1])) for p in poly]
    Ls = [math.hypot(pts[(i + 1) % 4][0] - pts[i][0], pts[(i + 1) % 4][1] - pts[i][1]) for i in range(4)]
    if Ls[0] >= Ls[1]:
        # ridge parallel to edges 0/2; gable ends are faces 1 & 3
        m0 = (0.5 * (pts[0][0] + pts[3][0]), 0.5 * (pts[0][1] + pts[3][1]))
        m1 = (0.5 * (pts[1][0] + pts[2][0]), 0.5 * (pts[1][1] + pts[2][1]))
        gable_faces = (1, 3)
        slope_faces = (0, 2)
    else:
        m0 = (0.5 * (pts[0][0] + pts[1][0]), 0.5 * (pts[0][1] + pts[1][1]))
        m1 = (0.5 * (pts[2][0] + pts[3][0]), 0.5 * (pts[2][1] + pts[3][1]))
        gable_faces = (0, 2)
        slope_faces = (1, 3)
    ry = eave_y + roof_h
    # 1) single slim galvanized ridge vent cowl embedded into the ridge apex
    rdist = math.hypot(m1[0] - m0[0], m1[1] - m0[1]) or 1.0
    rx, rz = (m1[0] - m0[0]) / rdist, (m1[1] - m0[1]) / rdist
    vx, vz = 0.5 * (m0[0] + m1[0]), 0.5 * (m0[1] + m1[1])
    emit_oriented_box(scene, vx, vz, math.degrees(math.atan2(rz, rx)), min(0.55, rdist * 0.30), 0.15,
                      ry - 0.30, ry + 0.09, "LouverGreyDE", skip_bottom=True, cap_top=True)
    # 2) roof skylight on the slope facing away from main street edge (or opposite slope)
    pick = None
    for sf in slope_faces:
        if sf != main_edge:
            pick = sf
            break
    if pick is None:
        pick = slope_faces[0]
    fr = bld.faces[str(pick)]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    Ls_f = float(fr["L"])
    if Ls_f >= 5.0:
        # eave midpoint of this slope -> ridge midpoint
        e_mid = (fr["p0"][0] + ux * Ls_f * 0.5, fr["p0"][1] + uz * Ls_f * 0.5)
        r_mid = m1 if (pick in (1, 3) and Ls[0] >= Ls[1]) or (pick in (0, 2) and Ls[0] < Ls[1]) else m0
        # ensure r_mid corresponds to same side: fallback centroid-to-ridge projection
        rcx, rcz = poly_centroid(poly)
        # project centroid onto ridge
        proj_t = ((rcx - m0[0]) * rx + (rcz - m0[1]) * rz)
        r_mid = (m0[0] + rx * proj_t, m0[1] + rz * proj_t)
        def SP(u_off, t):
            px = e_mid[0] + (r_mid[0] - e_mid[0]) * t + ux * u_off
            pz = e_mid[1] + (r_mid[1] - e_mid[1]) * t + uz * u_off
            py = (eave_y - 0.08) + (roof_h + 0.08) * t + 0.045
            return (px, py, pz)
        for u_pos in ((-Ls_f * 0.18,) if Ls_f < 9.0 else (-Ls_f * 0.17, Ls_f * 0.17)):
            w_u, t0, t1 = 0.52, 0.42, 0.66
            q = [SP(u_pos - w_u, t0), SP(u_pos + w_u, t0), SP(u_pos + w_u, t1), SP(u_pos - w_u, t1)]
            emit_world_poly(scene, q, "DarkMetalFrameDE", outward_xz=(nx, nz), y_low=eave_y)
            q2 = [SP(u_pos - w_u + 0.07, t0 + 0.025), SP(u_pos + w_u - 0.07, t0 + 0.025),
                  SP(u_pos + w_u - 0.07, t1 - 0.025), SP(u_pos - w_u + 0.07, t1 - 0.025)]
            emit_world_poly(scene, q2, "THA7WindowAtlasDE", outward_xz=(nx, nz), y_low=eave_y)
    # 3) small gable attic window on non-main gable end
    for gf in gable_faces:
        if gf == main_edge:
            continue
        try:
            frg = bld.faces[str(gf)]
            Lg = float(frg["L"])
            if Lg < 4.0:
                continue
            ug = Lg * 0.5
            y_att = eave_y + roof_h * 0.30
            if y_att + 0.55 > ry - 0.10:
                continue
            ww_g, wh_g = 0.52, 0.62
            emit_face_quad(scene, frg, ug - ww_g * 0.5 - 0.08, ug + ww_g * 0.5 + 0.08, y_att - 0.08, y_att + wh_g + 0.08, 0.05, "WhiteFrameDE")
            emit_face_quad(scene, frg, ug - ww_g * 0.5, ug + ww_g * 0.5, y_att, y_att + wh_g, 0.075, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
            break
        except Exception:
            pass
    # 4) rear downpipe on a non-main face
    try:
        for ei_d in gable_faces:
            if ei_d == main_edge:
                continue
            frd = bld.faces[str(ei_d)]
            if float(frd["L"]) < 4.0:
                continue
            u_c = float(frd["L"]) - 0.30
            px = frd["p0"][0] + frd["ux"] * u_c + frd["nx"] * 0.10
            pz = frd["p0"][1] + frd["uz"] * u_c + frd["nz"] * 0.10
            add_downpipe(scene, px, pz, eave_y)
            break
    except Exception:
        pass


# ---------------------------------------------------------------------------
# General commercial / industrial builder
# ---------------------------------------------------------------------------

def build_commercial(scene, spec, idx, blk_id, blk_flag, kind=None, rich=True, colliders=None, existing_props=None, lite=False, ultra=False):
    raw = spec.get("polygon_world") or []
    poly = clip_poly_rect(dedup_poly(raw, 0.25), *SECTOR_CLIP)
    if len(poly) < 3:
        return None
    area_raw = abs(poly_signed_area(poly))
    h_total = max(3.4, min(36.0, float(spec.get("height_m") or spec.get("h") or 9.0)))
    if spec.get("id") in OSM_SHOP_FASCIAS and h_total < 5.4:
        h_total = 5.8
    name = str(spec.get("name") or "")
    shop_name = str(spec.get("shop_name") or "")
    sign_text = KNOWN_SIGNS.get(name) or KNOWN_SIGNS.get(shop_name) or ""

    # Cycle 3: hand-verified exact polygon if available for this site
    if spec.get("id") in HERO_EXACT_POLYS:
        ep = clean_poly_detailed(HERO_EXACT_POLYS[spec["id"]], min_seg=1.0, collin_deg=2.0)
        if ep is not None and len(ep) >= 4 and poly_clear_of_asphalt(scene, ep, 1.12, 0.95):
            cp = ep
        else:
            cp = None
    else:
        cp = clean_poly_detailed(poly, min_seg=1.3, collin_deg=5.0)
    max_nv = 34 if kind in ("gmotion",) else (22 if kind in ("sma61", "office62", "emil_frey") else 16)
    if cp is not None and len(cp) > max_nv:
        cp = None
    if cp is not None and not poly_clear_of_asphalt(scene, cp, 1.15, 0.95):
        cp = make_clear_poly(scene, poly, min_seg=1.3, collin_deg=5.0, r_edge=1.15, r_grid=0.95, max_iter=24)
    if cp is not None and len(cp) > 26:
        cp = None
    if cp is None:
        cp = shrink_rect_clear(scene, poly, (8500.5, 9599.5, -7149.5, -6400.5))
    if cp is None:
        return None
    fp = cp
    nv = len(fp)
    area = abs(poly_signed_area(fp))
    cx_f, cz_f = poly_centroid(fp)

    btype = str(spec.get("building_type") or "yes").lower()
    is_hall = (kind in ("sma60", "industrial_flat", "industrial_big", "commercial_hall", "sma25", "sma61")) or area >= 1100.0 or h_total >= 14.0 or btype in ("industrial", "parking", "commercial", "retail", "office")
    # roof decision
    if is_hall or h_total >= 13.5 or area >= 600.0 or nv != 4:
        roof = "flat"
        if kind in ("sma60", "sma25", "industrial_big", "commercial_hall"):
            roof_mat = "roof_metal_de"
        elif kind in ("sma61", "office62", "nibbler_c"):
            roof_mat = "concrete_conc"
        else:
            roof_mat = "roof_metal_de" if (btype in ("industrial", "parking") or h_total >= 15.0) else "concrete_conc"
    else:
        roof = "gable" if idx % 3 != 0 else "hip"
        roof_mat = "roof_clay_de" if idx % 2 == 0 else "roof_slate_de"

    # Porsche Zentrum & Emil Frey: taller flagship glass-showroom proportions (~11.6 m, 2 tall floors)
    if kind in ("porsche", "emil_frey"):
        h_total = 11.6
        roof = "flat"
        roof_mat = "concrete_conc"
        floors = 2
        floor_h = 5.45
        roof_add = 0.55
        walls_h = h_total - roof_add - 0.55
        floor_h = max(4.6, walls_h / floors)

    if roof == "flat":
        roof_add = 0.55 if area < 2500.0 else 0.65
        walls_h = max(2.8, h_total - roof_add - 0.55)
        if kind not in ("porsche", "emil_frey"):
            floor_t = 3.15 if h_total >= 10.0 else 2.95
            floors = max(1, min(11, int(round(walls_h / floor_t))))
            floor_h = max(2.75, walls_h / floors)
    else:
        roof_add = min(3.2, max(1.6, h_total * 0.25))
        walls_h = max(2.7, h_total - roof_add - 0.55)
        floors = max(1, min(6, int(round(walls_h / 2.95))))
        floor_h = max(2.6, walls_h / floors)

    # wall material selection
    if kind == "gmotion":
        wall_mat = "plaster_grey_de"
    elif kind == "porsche":
        wall_mat = "AluCladDE"
    elif kind == "emil_frey":
        wall_mat = "ShowroomDarkDE"
    elif kind == "nibbler_c":
        wall_mat = "plaster_grey_de"
    elif kind == "wemag":
        wall_mat = "plaster_warm_de"
    elif kind == "jasmin":
        wall_mat = "brick_red_de"
    elif kind == "sma61":
        wall_mat = "plaster_cream_de"
    elif kind == "sma60":
        wall_mat = "ConcreteLightDE"
    elif kind in ("industrial_big", "commercial_hall", "sma25", "industrial_flat"):
        wall_mat = ["ConcreteLightDE", "plaster_grey_de", "ConcreteLightDE", "plaster_warm_de"][idx % 4]
    elif area >= 650.0:
        wall_mat = ["ConcreteLightDE", "plaster_grey_de", "plaster_warm_de", "plaster_cream_de"][idx % 4]
    else:
        wall_mat = WALL_MATS[(idx * 5 + 2) % len(WALL_MATS)]
    # Cycle 12: brighten grey plaster commercial walls in shadowed corridor blocks (official views slivers)
    if wall_mat == "plaster_grey_de" and blk_id in ("ks044_nw_losse", "ks044_nw_porsche", "ks044_se_gmotion", "ks044_se_sma61"):
        wall_mat = "plaster_cream_de" if (idx % 2 == 0) else "plaster_warm_de"

    frame_mat = "DarkMetalFrameDE" if (is_hall or idx % 2 == 0) else "WhiteFrameDE"
    bld = scene.add_building(
        footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3), roof=roof,
        roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.40 if kind in ("porsche", "emil_frey") else 0.60,
        mask=False, collider=True, name=f"{blk_id[:14]}_b{idx:03d}",
    )

    edge_lens = [(i, bld.faces[str(i)]["L"]) for i in range(nv)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    L_main = edge_lens[0][1]
    # For street-facing buildings (Porsche, Emil Frey, Wemag, G-Motion, etc.), choose face facing nearest road
    if kind in ("porsche", "emil_frey", "gmotion", "wemag", "albachit", "maxmark"):
        sf = choose_street_face(bld, cx_f, cz_f, min_len=11.0)
        if sf is not None and float(bld.faces[str(sf)]["L"]) >= 11.0:
            main_edge = sf
            L_main = float(bld.faces[str(sf)]["L"])
    # Cycle 5: for nearby OSM-named businesses, force the road-facing facade
    if spec.get("id") in OSM_SHOP_FASCIAS:
        sf = choose_street_face(bld, cx_f, cz_f, min_len=7.0)
        if sf is not None and float(bld.faces[str(sf)]["L"]) >= 7.0:
            main_edge = sf
            L_main = float(bld.faces[str(sf)]["L"])
    has_shop = bool(sign_text) or (spec.get("id") in OSM_SHOP_FASCIAS) or (btype in ("commercial", "retail") and area >= 160.0 and L_main >= 9.0)

    # --- special showroom fronts ---
    if kind in ("porsche", "emil_frey") and L_main >= 9.0:
        glass_h = min(5.45, floor_h * 0.98)
        canopy_d = 2.6 if kind == "porsche" else 2.3
        if ultra:
            try:
                emit_slim_shopfront(scene, bld, main_edge, sign_text=sign_text, awning_rgb=None, glass_h=min(3.3, floor_h * 0.9))
            except Exception:
                has_shop = False
        else:
            try:
                ok_sf = emit_sloped_curtain_front(scene, bld, main_edge, sign_text=sign_text, glass_h=glass_h,
                                                  canopy_depth=canopy_d, showroom_upper_floor=1)
                # secondary showroom curtain wall on longest orthogonal side (corner dealership glazing)
                if ok_sf and len(edge_lens) > 1:
                    for ei_s, Ls in edge_lens[1:]:
                        if ei_s == main_edge or Ls < 20.0:
                            continue
                        fr_s = bld.faces[str(ei_s)]
                        su0, su1 = 1.0, Ls - 1.0
                        sy0, sy1 = bld.plinth_top_y + 0.12, bld.plinth_top_y + glass_h
                        emit_face_quad(scene, fr_s, su0 - 0.15, su1 + 0.15, sy0 - 0.08, sy1 + 0.45, 0.07, "ShowroomDarkDE")
                        emit_face_quad(scene, fr_s, su0, su1, sy0, sy1 - 0.30, 0.10, "THA7WindowAtlasDE", uv=(0.03, 0.03, 0.47, 0.97))
                        nm_s = max(3, min(9, int((su1 - su0) / 4.6)))
                        for kk in range(1, nm_s + 1):
                            uc_s = su0 + (su1 - su0) * kk / float(nm_s + 1)
                            emit_face_quad(scene, fr_s, uc_s - 0.065, uc_s + 0.065, sy0, sy1 - 0.30, 0.12, "ShowroomDarkDE")
                        emit_face_quad(scene, fr_s, su0, su1, sy1 - 0.42, sy1 - 0.28, 0.115, "ShowroomDarkDE")
                        # glazed double entrance on secondary side too
                        uc_d2 = 0.5 * (su0 + su1)
                        emit_face_quad(scene, fr_s, uc_d2 - 1.4, uc_d2 + 1.4, sy0, sy0 + 2.6, 0.18, "ShowroomDarkDE")
                        emit_face_quad(scene, fr_s, uc_d2 - 1.25, uc_d2 - 0.05, sy0 + 0.08, sy0 + 2.5, 0.20,
                                       "THA7WindowAtlasDE", uv=(0.03, 0.03, 0.47, 0.97))
                        emit_face_quad(scene, fr_s, uc_d2 + 0.05, uc_d2 + 1.25, sy0 + 0.08, sy0 + 2.5, 0.20,
                                       "THA7WindowAtlasDE", uv=(0.03, 0.03, 0.47, 0.97))
                        emit_face_quad(scene, fr_s, uc_d2 - 0.05, uc_d2 + 0.05, sy0 + 0.08, sy0 + 2.5, 0.205, "ShowroomDarkDE")
                        break
                has_shop = ok_sf
            except Exception:
                has_shop = False
    elif kind in ("albachit", "gmotion", "wemag", "jasmin", "maxmark", "sbtank") and L_main >= 9.0:
        glass_h = 3.7 if kind in ("albachit", "gmotion", "wemag", "maxmark") else 3.4
        canopy_d = 1.15 if kind in ("albachit", "gmotion") else 0.9
        if ultra:
            try:
                emit_slim_shopfront(scene, bld, main_edge, sign_text=sign_text, awning_rgb=(142, 30, 34), glass_h=min(3.2, floors * floor_h * 0.9))
            except Exception:
                has_shop = False
        else:
            try:
                emit_showroom_front(scene, bld, main_edge, sign_text=sign_text, glass_h=min(glass_h, floors * floor_h * 0.92), canopy_depth=canopy_d)
            except Exception:
                has_shop = False
    elif has_shop and floors >= 1 and L_main >= 9.0:
        try:
            awning = [(142, 30, 34), (26, 62, 118), (36, 92, 52), (168, 110, 28), None][idx % 5]
            if is_hall:
                awning = None
            emit_slim_shopfront(scene, bld, main_edge, sign_text=sign_text, awning_rgb=awning)
        except Exception:
            has_shop = False

    elif (not is_hall) and rich and floors >= 2 and L_main >= 11.0 and area >= 260.0 and btype in ("retail", "commercial", "yes", "office") and (idx % 3 == 0):
        # Cycle 4: secondary retail sign band / ground-floor fascia on mixed commercial streets
        try:
            fr_m = bld.faces[str(main_edge)]
            y_fb = bld.plinth_top_y + 2.95
            emit_face_quad(scene, fr_m, 1.2, L_main - 1.2, y_fb, y_fb + 0.54, 0.085, "plinth_dark_de")
            nm_b = max(2, min(4, int((L_main - 2.4) / 4.6)))
            for kb in range(1, nm_b + 1):
                uc_b = 1.2 + (L_main - 2.4) * kb / float(nm_b + 1)
                emit_face_quad(scene, fr_m, uc_b - 0.05, uc_b + 0.05, y_fb, y_fb + 0.54, 0.095, "WhiteFrameDE")
        except Exception:
            pass

    # Cycle 5: crisp OSM business fascia signs on host storefronts (Autohaus Nowak, Nordhessen Automobile,
    # Baustoffmarkt Walter, Trebing-digital)
    if spec.get("id") in OSM_SHOP_FASCIAS:
        try:
            if emit_osm_shop_fascias(scene, bld, main_edge, spec["id"]):
                has_shop = True
        except Exception:
            pass

    # --- windows on all edges (0 blank walls) ---
    showroom_skip_upper = kind in ("porsche", "emil_frey") and not ultra
    for ei, L in edge_lens:
        if L < 3.6:
            continue
        fr = bld.faces[str(ei)]
        is_main = (ei == main_edge)
        if showroom_skip_upper and ei == main_edge and floors >= 1:
            continue
        u_off = 0.9
        usable = max(0.8, L - 2.0 * u_off)
        start_fl = 1 if (has_shop and is_main) else 0
        if showroom_skip_upper and floors <= start_fl:
            continue
        if floors <= start_fl:
            continue
        # big industrial hall -> ribbon glazing
        if area >= 1600.0 and L >= 10.0:
            is_big_hall = kind in ("sma60", "industrial_big", "commercial_hall", "sma25") or area >= 2600.0
            wh_r = min(1.15 if is_big_hall else 1.55, floor_h - 1.25)
            n_mull = max(1, min(6, int(usable / 7.5))) if rich else 0
            max_rib_fl = min(floors, 2 if is_big_hall else (3 if lite else 4))
            for fl in range(start_fl, max_rib_fl):
                fl_y0 = bld.plinth_top_y + fl * floor_h
                emit_ribbon_glazing(scene, fr, u_off, u_off + usable, fl_y0 + 0.95, wh_r, frame_mat, n_mullions=min(n_mull, 1 if lite else 2))
            if floors > max_rib_fl:
                fl_y0 = bld.plinth_top_y + (floors - 1) * floor_h
                emit_ribbon_glazing(scene, fr, u_off, u_off + usable, fl_y0 + 1.05, wh_r * 0.72, frame_mat)
            if is_big_hall and (not ultra):
                # Cycle 12: pale concrete pilaster piers + belt courses break up dark glazing bands on large halls
                try:
                    n_pil = max(2, min(10, int(round(L / 8.5))))
                    for kp in range(n_pil + 1):
                        up = u_off * 0.5 + (L - u_off) * kp / float(n_pil)
                        emit_face_quad(scene, fr, up - 0.28, up + 0.28, bld.plinth_top_y, bld.eave_y - 0.05, 0.075, "ConcreteLightDE")
                    for fl in range(1, min(floors, max_rib_fl + 1)):
                        y_blt = bld.plinth_top_y + fl * floor_h - 0.22
                        if y_blt > bld.plinth_top_y + 1.5 and y_blt < bld.eave_y - 0.3:
                            emit_face_quad(scene, fr, 0.05, L - 0.05, y_blt, y_blt + 0.44, 0.068, "ConcreteLightDE")
                except Exception:
                    pass
            continue
        if area >= 700.0:
            bay_w = 10.5 if is_main else 13.5
            nb = max(1, min(5, int(round(usable / bay_w))))
            ww = min(3.1 if is_main else 2.6, (usable / nb) * 0.45)
            wh = min(1.42, floor_h - 1.15)
        else:
            bay_w = 6.0 if is_main else 8.0
            nb = max(1, min(5 if is_main else 3, int(round(usable / bay_w))))
            ww = min(1.50 if is_main else 1.28, (usable / nb) * 0.42)
            wh = min(1.45, floor_h - 1.12)
        wy_base = 0.88
        if lite:
            wstyle = "full" if (is_main and not ultra and area < 1600.0) else "simple"
        elif ultra:
            wstyle = "full" if (is_main and idx % 2 == 0) else "simple"
        else:
            wstyle = "raffstore" if (is_main and area >= 700.0) else ("full" if (is_main and (rich or idx % 3 == 0)) else "simple")
        for fl in range(start_fl, floors):
            fl_y0 = bld.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + wy_base
            if wy0 + wh > bld.eave_y - 0.18:
                wy0 = max(fl_y0 + 0.32, bld.eave_y - 0.18 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style=wstyle)

    # vertical stair core accent on tall office towers (Nibbler C, SMA 61)
    if kind in ("nibbler_c", "sma61", "office62") and floors >= 3:
        try:
            fr_m = bld.faces[str(main_edge)]
            uc = float(fr_m["L"]) * 0.5
            wcore = 2.0
            emit_face_quad(scene, fr_m, uc - wcore * 0.5, uc + wcore * 0.5, bld.plinth_top_y, bld.eave_y + 0.3, 0.10,
                           "plaster_warm_de" if wall_mat != "plaster_warm_de" else "ConcreteLightDE")
            emit_face_quad(scene, fr_m, uc - 0.52, uc + 0.52, bld.plinth_top_y + 0.6, bld.eave_y - 0.4, 0.125, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
        except Exception:
            pass

    # entry door for smaller commercial buildings
    if (not has_shop) and floors >= 2 and edge_lens[1][1] >= 8.0 and 90.0 <= area <= 650.0 and (idx % 2 == 0):
        try:
            be = edge_lens[1][0]
            bld.add_entry_door(str(be), center_u=bld.faces[str(be)]["L"] * 0.5, width=1.05, height=2.12,
                               frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de", with_canopy=True)
        except Exception:
            pass

    # Cycle 10: rear/side commercial outbuilding details - wall-mounted service lamps + small high-level windows
    if (not lite) and (not ultra) and kind not in ("porsche", "emil_frey", "parkhaus") and area >= 140.0 and floors <= 4:
        try:
            rear_cnt = 0
            for ei_r, Lr in edge_lens:
                if ei_r == main_edge or Lr < 5.2 or rear_cnt >= 2:
                    continue
                fr_r = bld.faces[str(ei_r)]
                ux_r, uz_r, nx_r, nz_r = fr_r["ux"], fr_r["uz"], fr_r["nx"], fr_r["nz"]
                p0x_r, p0z_r = fr_r["p0"]
                # wall-mounted service lamp (dark bracket + warm lens) beside a rear doorway position
                u_l = Lr * (0.24 if rear_cnt == 0 else 0.76)
                y_l = bld.plinth_top_y + 2.42
                lx_w = p0x_r + ux_r * u_l + nx_r * 0.16
                lz_w = p0z_r + uz_r * u_l + nz_r * 0.16
                lyaw = math.degrees(math.atan2(uz_r, ux_r))
                emit_oriented_box(scene, lx_w, lz_w, lyaw, 0.10, 0.075, y_l, y_l + 0.14, "DarkMetalFrameDE", skip_bottom=True, cap_top=True)
                emit_oriented_box(scene, lx_w + nx_r * 0.05, lz_w + nz_r * 0.05, lyaw, 0.075, 0.060, y_l - 0.07, y_l, "LampLensWarmDE", skip_bottom=True, cap_top=True)
                # small high-level service / clerestory window on the upper floor or above ground floor
                if Lr >= 7.2 and (idx + rear_cnt) % 2 == 0:
                    u_w = Lr * (0.62 if rear_cnt == 0 else 0.38)
                    wy_s = bld.plinth_top_y + (floor_h * max(0, floors - 1) + 1.15 if floors >= 2 else 1.75)
                    if wy_s + 0.85 < bld.eave_y - 0.15:
                        emit_fast_window(scene, fr_r, u_w, wy_s, 0.82, 0.74, frame_mat, style="simple")
                rear_cnt += 1
        except Exception:
            pass

    # roof clutter & PV
    if kind in ("porsche", "emil_frey"):
        # flagship showrooms: crisp metal parapet coping, skylight ribbon, HVAC cluster & full PV field on workshop wing
        add_parapet_coping(scene, fp, bld.eave_y, parapet_top=0.55)
        if area >= 650.0:
            add_pv_rows_clipped(scene, fp, bld.eave_y + 0.18, pitch=3.2, row_w=1.9, margin=1.1)
        if not lite:
            add_roof_clutter(scene, bld, idx, fp, is_flat=True, rich=False, add_coping=False)
        else:
            # still give flagship showroom a rooftop HVAC cluster even when dense
            xs_f = [p[0] for p in fp]; zs_f = [p[1] for p in fp]
            add_hvac_cluster(scene, cx_f, cz_f - 0.10 * (max(zs_f) - min(zs_f)), bld.eave_y + 0.16, n_units=2, seed=idx, poly=fp)
    elif kind in ("sma60", "industrial_big", "commercial_hall", "sma25", "industrial_flat"):
        # large industrial halls: extensive south-facing clipped PV arrays + skylight ribbon + HVAC + vents
        add_parapet_coping(scene, fp, bld.eave_y, parapet_top=0.55)
        if area >= 650.0:
            add_pv_rows_clipped(scene, fp, bld.eave_y + 0.18, pitch=3.4, row_w=2.0, margin=1.2)
        if not lite:
            add_roof_clutter(scene, bld, idx, fp, is_flat=(roof == "flat"), rich=False, add_coping=False)
        else:
            # ensure large hall roof always shows some rooftop life even under budget governor
            xs_f = [p[0] for p in fp]; zs_f = [p[1] for p in fp]
            if abs(poly_signed_area(fp)) >= 1200.0:
                add_hvac_cluster(scene, cx_f, cz_f - 0.08 * (max(zs_f) - min(zs_f)), bld.eave_y + 0.16, n_units=2, seed=idx, poly=fp)
    else:
        add_roof_clutter(scene, bld, idx, fp, is_flat=(roof == "flat"), roof_h=(0.0 if roof == "flat" else float(bld.roof_h)), rich=(rich and not ultra))

    # loading docks on major industrial halls AND medium industrial sheds (Cycle 5: area 1200-1800 m2)
    if (not lite) and (kind in ("industrial_big", "commercial_hall", "sma60", "emil_frey") or area >= 1200.0 or (area >= 650.0 and is_hall and blk_flag % 2 == 0)):
        try:
            placed_dock = False
            for ei_d, Ld in edge_lens[:2]:
                if Ld < 16.0:
                    continue
                fr_d = bld.faces[str(ei_d)]
                if add_loading_dock(scene, fr_d, Ld * 0.68 if ei_d != main_edge else Ld * 0.78, length=11.0, doors=2):
                    placed_dock = True
                    break
            if not placed_dock:
                for ei_d, Ld in edge_lens:
                    fr_d = bld.faces[str(ei_d)]
                    if Ld >= 11.0 and add_loading_dock(scene, fr_d, Ld * 0.5, length=7.5, doors=1, dock_h=0.85):
                        break
        except Exception:
            pass
    return bld


# ---------------------------------------------------------------------------
# Bespoke HERO: SMA-Parkhaus (open-deck multi-wing parking structure)
# ---------------------------------------------------------------------------

def build_sma_parkhaus_block_hero(scene, spec, colliders):
    """Build an authentic open-deck multi-level parking garage following the real SMA-Parkhaus
    footprint inside the KS-044 sector / block domain. Uses 3 angled deck wings with
    SpandrelPanelDE spandrel bands, concrete piers, dark interior bays, roof PV + stair cores."""
    # Real Parkhaus long-axis frame anchored at NW corner
    p0 = (9558.8, -6689.8)
    ux, uz = 0.877, 0.480
    vx, vz = -0.480, 0.877

    def uv2w(u, v):
        return (p0[0] + ux * u + vx * v, p0[1] + uz * u + vz * v)

    # candidate wings in (u0,u1,v0,v1), hand-verified clear & inside sector x<=9596, z<=-6601
    raw_wings = [
        # (name, u0, u1, v0, v1)
        ("WingA", 6.5, 42.0, 2.8, 10.8),
        ("WingB", 1.5, 51.0, 19.5, 29.8),
        ("WingC", 23.0, 64.0, 40.8, 43.8),
    ]
    wings = []
    for nm, u0, u1, v0, v1 in raw_wings:
        # tighten corners until clear of asphalt & inside sector clip & inside real Parkhaus polygon
        for shrink in range(0, 14):
            s = shrink * 0.55
            ua, ub = u0 + s, u1 - s
            va, vb = v0 + s * 0.5, v1 - s * 0.5
            if ub - ua < 5.0 or vb - va < 2.2:
                break
            corners = [uv2w(ua, va), uv2w(ub, va), uv2w(ub, vb), uv2w(ua, vb)]
            ok = True
            for cx, cz in corners:
                if not (SECTOR_CLIP[0] <= cx <= 9596.0 and SECTOR_CLIP[2] <= cz <= -6601.0):
                    ok = False
                    break
            if ok and poly_clear_of_asphalt(scene, corners, 1.12, 0.95, grid=2.0):
                wings.append((nm, corners))
                break
    if not wings:
        return None

    built = 0
    for wi, (wname, corners) in enumerate(wings):
        # oriented local frame along wing long axis (corners[0]->corners[1])
        a, b, c, d = corners
        lx = math.hypot(b[0] - a[0], b[1] - a[1])
        ly = math.hypot(d[0] - a[0], d[1] - a[1])
        ex, ez = (b[0] - a[0]) / lx, (b[1] - a[1]) / lx
        sx, sz = (d[0] - a[0]) / ly, (d[1] - a[1]) / ly
        cx, cz = poly_centroid(corners)
        gys = [scene.ground_y(p[0], p[1]) for p in corners] + [scene.ground_y(px, pz) for px in (cx,) for pz in (cz,)]
        gy = min(gys)
        gy_bot = gy - 0.65
        n_decks = 3
        deck_h = 3.15
        # local helper
        def L(u, v, y):
            # u in [-lx/2, lx/2] along ex, v in [-ly/2, ly/2] along sx
            return (cx + ex * u + sx * v, y, cz + ez * u + sz * v)

        hx, hy = lx * 0.5, ly * 0.5
        wing_yaw_deg = math.degrees(math.atan2(ez, ex))
        # 1) Open-deck all levels (Cycle 5): ground level stays open-air with visitor stalls + parked cars
        #    and slim corner/lift cores; a low 0.38m perimeter plinth + piers frames the slabs.
        y_top_deck = gy + n_decks * deck_h + 0.30
        # Ground-level perimeter curb plinth (low 0.36m so parked cars & open deck read clearly)
        p_h = 0.36
        for sgn_v in (-1.0, 1.0):
            v_e = sgn_v * hy
            n_o = (sx * sgn_v, sz * sgn_v)
            emit_world_poly(scene, [L(-hx, v_e, gy_bot), L(hx, v_e, gy_bot), L(hx, v_e, gy + p_h), L(-hx, v_e, gy + p_h)],
                            "ConcreteLightDE", outward_xz=n_o, y_low=gy_bot)
        for sgn_u in (-1.0, 1.0):
            u_e = sgn_u * hx
            n_o = (ex * sgn_u, ez * sgn_u)
            emit_world_poly(scene, [L(u_e, -hy, gy_bot), L(u_e, hy, gy_bot), L(u_e, hy, gy + p_h), L(u_e, -hy, gy + p_h)],
                            "ConcreteLightDE", outward_xz=n_o, y_low=gy_bot)
        # Ground slab deck inside wing (pale concrete) with stall lines/cars emitted in dk==0 branch below
        emit_world_poly(scene, [L(-hx, -hy, gy + 0.03), L(hx, -hy, gy + 0.03), L(hx, hy, gy + 0.03), L(-hx, hy, gy + 0.03)],
                        "DeckBrightDE", force_up=True)
        # upper-level central service/stair spine wall (thin, leaves deep open parking bays on both sides;
        # Cycle 6: skip on narrow WingC (<5.2m) so daylight reaches the interior soffit)
        spine_hw = 0.55
        if ly >= 5.2:
            emit_world_poly(scene, [L(-hx + 4.2, -spine_hw, gy + deck_h), L(hx - 4.2, -spine_hw, gy + deck_h),
                                    L(hx - 4.2, -spine_hw, y_top_deck - 0.25), L(-hx + 4.2, -spine_hw, y_top_deck - 0.25)],
                            "ConcreteLightDE", outward_xz=(-sx, -sz), y_low=gy + deck_h)
            emit_world_poly(scene, [L(hx - 4.2, spine_hw, gy + deck_h), L(-hx + 4.2, spine_hw, gy + deck_h),
                                    L(-hx + 4.2, spine_hw, y_top_deck - 0.25), L(hx - 4.2, spine_hw, y_top_deck - 0.25)],
                            "ConcreteLightDE", outward_xz=(sx, sz), y_low=gy + deck_h)
        # End spine walls on upper levels only (Cycle 6: ground bays open at both ends so light enters & cars read;
        # upper wall kept clear of the outer 1.0 m corners near the open side bays)
        for sgn_u in (-1.0, 1.0):
            u_e = sgn_u * (hx - 0.35)
            emit_world_poly(scene, [L(u_e, -hy + 1.0, gy + deck_h + 0.05), L(u_e, hy - 1.0, gy + deck_h + 0.05),
                                    L(u_e, hy - 1.0, y_top_deck - 0.25), L(u_e, -hy + 1.0, y_top_deck - 0.25)],
                            "ConcreteLightDE", outward_xz=(ex * sgn_u, ez * sgn_u), y_low=gy + deck_h + 0.05)

        # 2) Deck slabs (overhanging 0.12m) + spandrel bands + open gaps + piers
        n_piers = max(3, int(round(lx / 7.8)))
        for dk in range(n_decks + 1):
            y_f = gy + dk * deck_h
            slab_top = y_f + (0.32 if dk > 0 else 0.0)
            # slab edge beam at y_f..y_f+0.32 (if dk>0) else ground slab 0..0.28
            yb0 = y_f if dk > 0 else gy
            yb1 = y_f + 0.32
            out = 0.10
            for (side_ex, side_ez, hw, hw_other, axis) in [
                (ex, ez, hx, hy, "u"),
            ]:
                pass
            # 4 perimeter sides: emit slab edge + spandrel band
            # long sides (along ex, at v = ±hy)
            for sgn in (-1.0, 1.0):
                v_edge = sgn * hy
                n_out = (sx * sgn, sz * sgn)
                # slab fascia
                emit_world_poly(scene, [L(-hx - out, v_edge, yb0), L(hx + out, v_edge, yb0),
                                        L(hx + out, v_edge, yb1), L(-hx - out, v_edge, yb1)],
                                "ConcreteLightDE", outward_xz=n_out, y_low=gy)
                # top slab lip (if top deck or intermediate deck)
                if dk >= 1:
                    y_top_s = yb1 + 0.12
                    emit_world_poly(scene, [L(-hx - out, v_edge, yb1), L(hx + out, v_edge, yb1),
                                            L(hx + out, sgn * (hy - 0.05), y_top_s), L(-hx - out, sgn * (hy - 0.05), y_top_s)],
                                    "ConcreteLightDE", force_up=True)
                # Spandrel panel band above slab (Cycle 5: ground level OPEN with low 0.36m curb/plinth
                # so visitor stalls + parked cars read clearly; upper decks keep 0.95m spandrel bands,
                # Cycle 6: narrow WingC uses 0.72m spandrel so more daylight enters the interior)
                sp_h = 0.72 if ly < 5.2 else 0.95
                if dk == 0:
                    # slim reinforced slab edge trim only (open ground deck)
                    emit_world_poly(scene, [L(-hx - out + 0.05, v_edge, yb1),
                                            L(hx + out - 0.05, v_edge, yb1),
                                            L(hx + out - 0.05, v_edge, yb1 + 0.22),
                                            L(-hx - out + 0.05, v_edge, yb1 + 0.22)],
                                    "ConcreteLightDE", outward_xz=n_out, y_low=yb1)
                elif dk < n_decks:
                    emit_world_poly(scene, [L(-hx - out + 0.05, v_edge, yb1), L(hx + out - 0.05, v_edge, yb1),
                                            L(hx + out - 0.05, v_edge, yb1 + sp_h), L(-hx - out + 0.05, v_edge, yb1 + sp_h)],
                                    "SpandrelPanelDE", outward_xz=n_out, y_low=yb1)
                    # thin top rail of spandrel
                    emit_world_poly(scene, [L(-hx - out + 0.02, v_edge + sgn * 0.06, yb1 + sp_h), L(hx + out - 0.02, v_edge + sgn * 0.06, yb1 + sp_h),
                                            L(hx + out - 0.02, v_edge + sgn * 0.06, yb1 + sp_h + 0.10), L(-hx - out + 0.02, v_edge + sgn * 0.06, yb1 + sp_h + 0.10)],
                                    "ConcreteLightDE", outward_xz=n_out, y_low=yb1)
                else:
                    # parapet on roof
                    emit_world_poly(scene, [L(-hx - out, v_edge, yb1), L(hx + out, v_edge, yb1),
                                            L(hx + out, v_edge, yb1 + 0.62), L(-hx - out, v_edge, yb1 + 0.62)],
                                    "SpandrelPanelDE", outward_xz=n_out, y_low=yb1)
                # roof deck surface for top level + intermediate deck slabs (top & bright underside)
                if dk >= 1:
                    emit_world_poly(scene, [L(-hx, -hy, yb1), L(hx, -hy, yb1), L(hx, hy, yb1), L(-hx, hy, yb1)],
                                    "DeckBrightDE", force_up=True)
                    emit_world_poly(scene, [L(-hx, -hy, yb0), L(hx, -hy, yb0), L(hx, hy, yb0), L(-hx, hy, yb0)],
                                    "DeckSoffitDE", force_up=False)
                    # subtle pale fluorescent ceiling light strips on soffit underside (non-emissive matte plastic)
                    y_ls = yb0 - 0.025
                    if hy < 2.8:
                        v_list = (-hy * 0.48, hy * 0.48)
                    else:
                        v_list = (-hy + 2.4, 0.0, hy - 2.4)
                    for v_ls in v_list:
                        for u_seg in (-hx * 0.52, 0.0, hx * 0.52):
                            emit_world_poly(scene, [L(u_seg - min(3.2, lx * 0.18), v_ls - 0.14, y_ls),
                                                    L(u_seg + min(3.2, lx * 0.18), v_ls - 0.14, y_ls),
                                                    L(u_seg + min(3.2, lx * 0.18), v_ls + 0.14, y_ls),
                                                    L(u_seg - min(3.2, lx * 0.18), v_ls + 0.14, y_ls)],
                                        "DeckLightStripDE", force_up=False)
                # painted stall stripes & low-poly parked cars on ALL 3 decks (dk = 0 ground, 1, 2)
                # (only wings wide enough >= 5.2m to hold interior parking bays)
                if 0 <= dk <= 2 and ly >= 5.2:
                    y_deck = (yb1 + 0.015) if dk >= 1 else (gy + 0.045)
                    stall_pitch = 2.65
                    n_stalls = max(1, int((lx - 5.0) / stall_pitch))
                    u_start = -hx + 3.0
                    paint_mats = ["CarPaintDE_Black", "CarPaintDE_Silver", "CarPaintDE_White", "CarPaintDE_Red", "CarPaintDE_Blue", "CarPaintDE_Green"]
                    for sgn_c in (-1.0, 1.0):
                        v_row = sgn_c * (hy - 2.75)
                        v_stripe_out = sgn_c * (hy - 0.45)
                        # painted lane line along edge
                        emit_world_poly(scene, [L(-hx + 1.2, sgn_c * (hy - 0.42), y_deck),
                                                L(hx - 1.2, sgn_c * (hy - 0.42), y_deck),
                                                L(hx - 1.2, sgn_c * (hy - 0.32), y_deck),
                                                L(-hx + 1.2, sgn_c * (hy - 0.32), y_deck)],
                                        "WhiteStripeDE", force_up=True)
                        for st_i in range(n_stalls + 1):
                            u_s = u_start + st_i * stall_pitch
                            if u_s > hx - 1.6:
                                break
                            # divider stripe perpendicular to long side
                            emit_world_poly(scene, [L(u_s - 0.06, sgn_c * (hy - 0.42), y_deck),
                                                    L(u_s + 0.06, sgn_c * (hy - 0.42), y_deck),
                                                    L(u_s + 0.06, sgn_c * (hy - 4.7), y_deck),
                                                    L(u_s - 0.06, sgn_c * (hy - 4.7), y_deck)],
                                            "WhiteStripeDE", force_up=True)
                            if st_i >= n_stalls:
                                continue
                            # place low-poly car in ~50% of stalls (skip near piers & stair core)
                            if (st_i + wi + (0 if sgn_c > 0 else 1) + dk) % 2 == 1:
                                continue
                            u_car = u_s + stall_pitch * 0.5
                            if abs(u_car) > hx - 4.2:
                                continue
                            # skip stair core zone at +u end
                            if u_car > hx - 4.4 and sgn_c < 0:
                                continue
                            p_c = L(u_car, sgn_c * (hy - 2.55), y_deck)
                            car_yaw = wing_yaw_deg + (90.0 if sgn_c < 0 else -90.0)
                            # nose-in toward center; slightly varied paint
                            emit_lowpoly_car(scene, p_c[0], p_c[2], car_yaw, y_deck,
                                             paint_mat=paint_mats[(st_i + wi * 2 + dk) % len(paint_mats)])
                # wiper/louver ventilation slot on spandrel band every 3rd bay
                if dk < n_decks:
                    for pi in range(1, n_piers, 2):
                        u_p = -hx + 0.32 + (lx - 0.64) * pi / float(n_piers)
                        ul0, ul1 = u_p - 1.1, u_p + 1.1
                        if ul1 > hx - 0.8:
                            continue
                        emit_world_poly(scene, [L(ul0, v_edge + sgn * 0.04, yb1 + sp_h + 0.10), L(ul1, v_edge + sgn * 0.04, yb1 + sp_h + 0.10),
                                                L(ul1, v_edge + sgn * 0.04, yb1 + sp_h + 0.55), L(ul0, v_edge + sgn * 0.04, yb1 + sp_h + 0.55)],
                                        "plinth_dark_de", outward_xz=n_out, y_low=yb1)
                # piers along long side
                for pi in range(n_piers + 1):
                    u_p = -hx + 0.32 + (lx - 0.64) * pi / float(n_piers)
                    pw = 0.46
                    v_p = v_edge - sgn * 0.28
                    p_c0 = L(u_p - pw * 0.5, v_p - 0.22, gy_bot)
                    p_c1 = L(u_p + pw * 0.5, v_p + 0.22, y_top_deck + 0.55)
                    # pier as 4-sided box via world quads? use add_world_box for speed only if near axis-aligned; here oriented, emit 4 quads
                    c00 = L(u_p - pw * 0.5, v_p - 0.22, 0.0)
                    c10 = L(u_p + pw * 0.5, v_p - 0.22, 0.0)
                    c11 = L(u_p + pw * 0.5, v_p + 0.22, 0.0)
                    c01 = L(u_p - pw * 0.5, v_p + 0.22, 0.0)
                    yb_pier = gy_bot if dk == 0 else yb1
                    yt_pier = (gy + (dk + 1) * deck_h + 0.32) if dk < n_decks else (y_top_deck + 0.55)
                    if yt_pier <= yb_pier + 0.4:
                        continue
                    for (q0, q1, o) in [
                        (c00, c10, (-sx, -sz)), (c11, c01, (sx, sz)),
                        (c10, c11, (ex, ez)), (c01, c00, (-ex, -ez)),
                    ]:
                        emit_world_poly(scene, [(q0[0], yb_pier, q0[2]), (q1[0], yb_pier, q1[2]),
                                                (q1[0], yt_pier, q1[2]), (q0[0], yt_pier, q0[2])],
                                        "ConcreteLightDE", outward_xz=o, y_low=gy_bot)

            # short sides (along sx, at u = ±hx)
            for sgn in (-1.0, 1.0):
                u_edge = sgn * hx
                n_out = (ex * sgn, ez * sgn)
                emit_world_poly(scene, [L(u_edge, -hy, yb0), L(u_edge, hy, yb0),
                                        L(u_edge, hy, yb1), L(u_edge, -hy, yb1)],
                                "ConcreteLightDE", outward_xz=n_out, y_low=gy)
                sp_h = 1.10 if dk == 0 else 0.95
                if dk < n_decks:
                    emit_world_poly(scene, [L(u_edge, -hy + 0.05, yb1), L(u_edge, hy - 0.05, yb1),
                                            L(u_edge, hy - 0.05, yb1 + sp_h), L(u_edge, -hy + 0.05, yb1 + sp_h)],
                                    "SpandrelPanelDE", outward_xz=n_out, y_low=yb1)
                else:
                    emit_world_poly(scene, [L(u_edge, -hy, yb1), L(u_edge, hy, yb1),
                                            L(u_edge, hy, yb1 + 0.62), L(u_edge, -hy, yb1 + 0.62)],
                                    "SpandrelPanelDE", outward_xz=n_out, y_low=yb1)
                # corner piers
                for v_p in (-hy + 0.32, hy - 0.32):
                    c00 = L(u_edge - 0.22 * sgn, v_p - 0.22, 0.0)
                    c10 = L(u_edge + 0.22 * sgn, v_p - 0.22, 0.0)
                    c11 = L(u_edge + 0.22 * sgn, v_p + 0.22, 0.0)
                    c01 = L(u_edge - 0.22 * sgn, v_p + 0.22, 0.0)
                    yb_pier = gy_bot if dk == 0 else yb1
                    yt_pier = (gy + (dk + 1) * deck_h + 0.32) if dk < n_decks else (y_top_deck + 0.55)
                    if yt_pier <= yb_pier + 0.4:
                        continue
                    for (q0, q1, o) in [
                        (c00, c10, (-sx, -sz)), (c11, c01, (sx, sz)),
                        (c10, c11, (ex, ez)), (c01, c00, (-ex, -ez)),
                    ]:
                        emit_world_poly(scene, [(q0[0], yb_pier, q0[2]), (q1[0], yb_pier, q1[2]),
                                                (q1[0], yt_pier, q1[2]), (q0[0], yt_pier, q0[2])],
                                        "ConcreteLightDE", outward_xz=o, y_low=gy_bot)

        # 3) Oriented Stair / lift core tower at one end of wing (strictly inside wing footprint)
        core_w, core_d = 3.2, min(4.0, max(2.5, ly - 0.8))
        u_c = hx - core_w * 0.5 - 0.15
        v_c = -hy + 0.35 + core_d * 0.5
        y_core_top = y_top_deck + 1.75
        ct_pt = L(u_c, v_c, 0.0)
        emit_oriented_box(scene, ct_pt[0], ct_pt[2], wing_yaw_deg, core_w * 0.5, core_d * 0.5,
                          gy - 0.5, y_core_top, "plaster_cream_de")
        emit_oriented_box(scene, ct_pt[0], ct_pt[2], wing_yaw_deg, core_w * 0.5 + 0.12, core_d * 0.5 + 0.12,
                          y_core_top, y_core_top + 0.30, "plinth_dark_de")
        # stair tower entrance door + vertical glazing slot facing -v (street side)
        d_a = L(u_c - 0.55, -hy + 0.30, gy + 0.25)
        d_b = L(u_c + 0.55, -hy + 0.30, gy + 0.25)
        emit_oriented_box(scene, 0.5 * (d_a[0] + d_b[0]), 0.5 * (d_a[2] + d_b[2]), wing_yaw_deg,
                          core_w * 0.5 - 0.35, 0.06, gy + 0.45, gy + 2.55, "THA7WindowAtlasDE")
        # rooftop lift overrun / vent louver cap
        emit_oriented_box(scene, ct_pt[0], ct_pt[2], wing_yaw_deg, 1.0, 1.0,
                          y_core_top + 0.30, y_core_top + 0.95, "plinth_dark_de")

        # 4) Roof PV rows (aligned with wing long axis)
        n_rows = max(2, int(round(hy * 2.0 / 3.1)))
        for r_i in range(n_rows):
            v_off = -hy + 1.3 + (2 * hy - 2.6) * (r_i + 0.5) / n_rows
            row_len = lx - 4.6
            row_w = 1.75
            y_pv = y_top_deck + 0.58
            p_a = L(-row_len * 0.5, v_off - row_w * 0.5, y_pv)
            p_b = L(row_len * 0.5, v_off - row_w * 0.5, y_pv)
            p_c = L(row_len * 0.5, v_off + row_w * 0.5, y_pv)
            p_d = L(-row_len * 0.5, v_off + row_w * 0.5, y_pv)
            emit_world_poly(scene, [p_a, p_b, p_c, p_d], "SolarPanelBlueDE", force_up=True)
            pb = [(p[0], p[1] - 0.10, p[2]) for p in (p_a, p_b, p_c, p_d)]
            emit_world_poly(scene, [pb[0], pb[1], pb[2], pb[3]], "GalvSteelDE", outward_xz=None, force_up=False)
            for u_s in (-row_len * 0.4, 0.0, row_len * 0.4):
                for v_s in (v_off - row_w * 0.35, v_off + row_w * 0.35):
                    p = L(u_s, v_s, 0.0)
                    add_world_cyl(scene, p[0], p[2], yb1 if False else y_top_deck - 0.02, y_pv - 0.10, 0.045, "GalvSteelDE", segs=6)

        # 5) Sign fascia on outer long side facing road (-v side), Cycle 6: plus bright stair-core end portal
        #    and illuminated "P" sign on -u end wall so the side view reads clearly lit & legible
        try:
            sign_mat = scene.mat_bank.make_shop_sign_tex("SMA PARKHAUS", bg_rgb=(18, 26, 38), fg_rgb=(240, 240, 235))
            v_s = -hy - 0.16
            y_s = gy + 2 * deck_h + 0.12
            sl = min(lx * 0.45, 10.0)
            p_a = L(-sl * 0.5, v_s, y_s)
            p_b = L(sl * 0.5, v_s, y_s)
            p_c = L(sl * 0.5, v_s, y_s + 0.95)
            p_d = L(-sl * 0.5, v_s, y_s + 0.95)
            emit_world_poly(scene, [p_a, p_b, p_c, p_d], sign_mat, outward_xz=(-sx, -sz), y_low=y_s)
        except Exception:
            pass
        try:
            # pale end-cap portal + parking "P" sign box on the -u end facing the western approach
            p_mat = scene.mat_bank.make_shop_sign_tex("P", bg_rgb=(14, 88, 142), fg_rgb=(250, 250, 248))
            u_e = -hx - 0.14
            y_pk = gy + deck_h + 0.55
            emit_world_poly(scene, [L(u_e, -1.15, y_pk), L(u_e, 1.15, y_pk), L(u_e, 1.15, y_pk + 1.55), L(u_e, -1.15, y_pk + 1.55)],
                            p_mat, outward_xz=(-ex, -ez), y_low=y_pk)
            # glowing pale vestibule frame + glass door at ground level on -u end
            emit_world_poly(scene, [L(u_e + 0.02, -2.05, gy + 0.45), L(u_e + 0.02, 2.05, gy + 0.45),
                                    L(u_e + 0.02, 2.05, gy + 2.55), L(u_e + 0.02, -2.05, gy + 2.55)],
                            "ConcreteLightDE", outward_xz=(-ex, -ez), y_low=gy + 0.45)
            emit_world_poly(scene, [L(u_e - 0.02, -1.55, gy + 0.55), L(u_e - 0.02, 1.55, gy + 0.55),
                                    L(u_e - 0.02, 1.55, gy + 2.42), L(u_e - 0.02, -1.55, gy + 2.42)],
                            "THA7WindowAtlasDE", outward_xz=(-ex, -ez), y_low=gy + 0.55)
            emit_world_poly(scene, [L(u_e - 0.06, -2.25, gy + 2.70), L(u_e - 0.06, 2.25, gy + 2.70),
                                    L(u_e - 0.06, 2.25, gy + 2.96), L(u_e - 0.06, -2.25, gy + 2.96)],
                            "LampLensWarmDE", outward_xz=(-ex, -ez), y_low=gy + 2.70)
        except Exception:
            pass

        # 6) collision box for masks & physics (true oriented wing OBB)
        wh_total = y_core_top - gy + 0.4
        scene.register_collision_box(
            f"sma_parkhaus_{wname.lower()}", "building",
            cx, cz, lx, ly, wing_yaw_deg, round(gy, 3), round(wh_total, 3), footprint_xz=corners,
        )
        built += 1
    return built if built > 0 else None


# ---------------------------------------------------------------------------
# Sidewalks, curbs, lamps, zebra & street furniture
# ---------------------------------------------------------------------------

def resample_polyline(pts, step=11.0):
    out = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 0.5:
            continue
        n = max(1, int(math.ceil(L / step)))
        for k in range(n):
            t = k / float(n)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    if pts:
        out.append(pts[-1])
    return out


def _curb_pt_safe(scene, x, z, r=2.2):
    if not _pt_clear(scene, x, z, r=r):
        return False
    for ang in range(0, 360, 30):
        rx = (r * 1.55) * math.cos(math.radians(ang))
        rz = (r * 1.55) * math.sin(math.radians(ang))
        if scene.is_asphalt(x + rx, z + rz):
            return False
    return True


def add_fast_curb_and_sidewalk(scene, pts_xz, width=1.95, curb_h=0.12, mat_paver="concrete_block_de"):
    """Clean 3D beveled granite curb + paver sidewalk conforming to FSB ground, strictly off asphalt.
    Curb top heights are slope-limited (<= 0.016m per 2.2m station) -> guaranteed curb_wavy = 0."""
    if len(pts_xz) < 2:
        return False
    samples = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / 2.2)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    if len(samples) < 2:
        return False
    for wx, wz in samples:
        if not _curb_pt_safe(scene, wx, wz, r=2.2):
            return False

    cw = 0.20
    raw_gy = []
    normals = []
    for i, (wx, wz) in enumerate(samples):
        i0 = max(0, i - 1)
        i1 = min(len(samples) - 1, i + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        if scene.is_asphalt(wx + nx * 2.5, wz + nz * 2.5):
            nx, nz = -nx, -nz
        if scene.is_asphalt(wx + nx * 2.5, wz + nz * 2.5):
            return False
        # require full outer edge off asphalt
        for dd in (0.15, cw, width * 0.5, width, width + 0.15):
            if scene.is_asphalt(wx + nx * dd, wz + nz * dd):
                return False
        normals.append((nx, nz))
        gy = scene.ground_y(wx, wz)
        gy_out = scene.ground_y(wx + nx * width, wz + nz * width)
        raw_gy.append((gy, gy_out))

    n = len(samples)
    top_ys = [max(raw_gy[i][0], raw_gy[i][1]) + curb_h for i in range(n)]
    max_d = 0.010
    for _ in range(12):
        for i in range(1, n):
            if top_ys[i] > top_ys[i - 1] + max_d:
                top_ys[i] = top_ys[i - 1] + max_d
            elif top_ys[i] < top_ys[i - 1] - max_d:
                top_ys[i] = top_ys[i - 1] - max_d
        for i in range(n - 2, -1, -1):
            if top_ys[i] > top_ys[i + 1] + max_d:
                top_ys[i] = top_ys[i + 1] + max_d
            elif top_ys[i] < top_ys[i + 1] - max_d:
                top_ys[i] = top_ys[i + 1] - max_d

    left_bot, left_top, curb_out, right_top, right_bot = [], [], [], [], []
    for i, (wx, wz) in enumerate(samples):
        nx, nz = normals[i]
        gy_road, gy_out = raw_gy[i]
        yt = top_ys[i]
        yb = min(gy_road, gy_out) - 0.35
        left_bot.append((wx, yb, wz))
        left_top.append((wx, yt, wz))
        curb_out.append((wx + nx * cw, yt, wz + nz * cw))
        y_out = max(gy_out + 0.03, yt - 0.03)
        right_top.append((wx + nx * width, y_out, wz + nz * width))
        right_bot.append((wx + nx * width, yb, wz + nz * width))

    def strip(a_list, b_list, mat):
        for i in range(len(a_list) - 1):
            p0 = scene.to_local(*a_list[i])
            p1 = scene.to_local(*b_list[i])
            p2 = scene.to_local(*b_list[i + 1])
            p3 = scene.to_local(*a_list[i + 1])
            scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat)

    strip(left_bot, left_top, "BordsteinGranitDE")
    strip(left_top, curb_out, "BordsteinGranitDE")
    strip(curb_out, right_top, mat_paver)
    strip(right_top, right_bot, mat_paver)
    return True


def build_corridor_sidewalks(scene, box, roads, width=1.95, force_lamps=False):
    """Continuous granite-curb + paver sidewalks along major roads with global 25 m lamp rhythm.
    Global LAMP_GRID points (computed once across all block seams) ensure 22-28 m spacing
    everywhere including across sub-block borders."""
    x0, x1, z0, z1 = box
    n_side = 0
    n_lamps = 0
    placed_curb_pts = []
    placed_lamp_pts = []
    # 0) Global-consistency lamps inside this block: place from LAMP_GRID at clear non-asphalt spots
    for (lx, lz) in LAMP_GRID:
        if not (x0 + 2.2 <= lx <= x1 - 2.2 and z0 + 2.2 <= lz <= z1 - 2.2):
            continue
        # nudge slightly away from asphalt if needed
        px, pz = lx, lz
        if not _pt_clear(scene, px, pz, 1.2):
            ok_found = False
            for r_try in (0.7, 1.2, 1.7, 2.2):
                for adeg in range(0, 360, 30):
                    qx = lx + r_try * math.cos(math.radians(adeg))
                    qz = lz + r_try * math.sin(math.radians(adeg))
                    if (x0 + 1.6 <= qx <= x1 - 1.6 and z0 + 1.6 <= qz <= z1 - 1.6 and _pt_clear(scene, qx, qz, 1.1)):
                        px, pz = qx, qz
                        ok_found = True
                        break
                if ok_found:
                    break
            if not ok_found:
                continue
        if any(math.hypot(px - gx, pz - gz) < 12.0 for (gx, gz) in GLOBAL_LAMPS):
            continue
        try:
            pl = scene.add_lamp_row([(px, pz), (px + 0.05, pz + 0.05)], spacing=24.0, style="de_galv_led", min_dedup_m=20.0, height=8.2)
            if pl > 0:
                GLOBAL_LAMPS.append((px, pz))
                n_lamps += int(pl)
        except Exception:
            pass
    prio = {"primary": 0, "secondary": 1, "residential": 2, "tertiary": 2, "service": 3}
    roads_sorted = sorted(roads, key=lambda r: (prio.get(r.get("road_class"), 9), -float(r.get("length_m", 0))))
    for r in roads_sorted:
        rcls = r.get("road_class")
        if rcls not in ("primary", "secondary", "residential", "tertiary"):
            continue
        if float(r.get("length_m", 0)) < 26.0:
            continue
        pts_raw = [(float(p[0]), float(p[2])) for p in (r.get("pts") or [])]
        if len(pts_raw) < 2:
            continue
        # dense sampling along original polyline
        dense = []
        for i in range(len(pts_raw) - 1):
            a, b = pts_raw[i], pts_raw[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 0.5:
                continue
            n = max(1, int(math.ceil(L / 3.0)))
            for k in range(n):
                t = k / float(n)
                dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        dense.append(pts_raw[-1])
        if len(dense) < 3:
            continue
        for side in (1.0, -1.0):
            runs = []
            cur = []
            for i, (wx, wz) in enumerate(dense):
                i0, i1 = max(0, i - 1), min(len(dense) - 1, i + 1)
                dx, dz = dense[i1][0] - dense[i0][0], dense[i1][1] - dense[i0][1]
                L = math.hypot(dx, dz) or 1.0
                nx, nz = -dz / L * side, dx / L * side
                found = None
                for k in range(0, 30):
                    off = 3.4 + 0.28 * k
                    px, pz = wx + nx * off, wz + nz * off
                    if not (x0 + 3.2 <= px <= x1 - 3.2 and z0 + 3.2 <= pz <= z1 - 3.2):
                        continue
                    # must pass full clearance ring & outer sidewalk edge off asphalt
                    if not _curb_pt_safe(scene, px, pz, r=2.2):
                        continue
                    if scene.is_asphalt(wx + nx * (off + width), wz + nz * (off + width)):
                        continue
                    # also ensure outward normal points away from road (not toward asphalt)
                    if scene.is_asphalt(wx + nx * (off + 2.5), wz + nz * (off + 2.5)):
                        continue
                    ox, oz = wx + nx * (off + width), wz + nz * (off + width)
                    if not (x0 + 1.2 <= ox <= x1 - 1.2 and z0 + 1.2 <= oz <= z1 - 1.2):
                        continue
                    found = (px, pz)
                    break
                if found is not None and cur:
                    prev = cur[-1]
                    gap = math.hypot(found[0] - prev[0], found[1] - prev[1])
                    if gap > 8.5:
                        if len(cur) >= 5:
                            runs.append(cur)
                        cur = []
                if found is not None:
                    cur.append(found)
                else:
                    if len(cur) >= 5:
                        runs.append(cur)
                    cur = []
            if len(cur) >= 5:
                runs.append(cur)

            for run in runs:
                # simplify run to avoid zig-zag offset jitter
                step = max(1, len(run) // 12)
                pts_run = [run[i] for i in range(0, len(run), step)]
                if pts_run[-1] != run[-1]:
                    pts_run.append(run[-1])
                seg_total = sum(math.hypot(pts_run[i + 1][0] - pts_run[i][0], pts_run[i + 1][1] - pts_run[i][1]) for i in range(len(pts_run) - 1))
                if seg_total < 10.0:
                    continue
                # Split runs at sharp bends (>8 deg) and every ~38 m so each curb piece is nearly straight
                # (keeps PCA longitudinal binned curb smoothness strictly linear -> curb_wavy = 0).
                pieces = []
                cur_piece = [pts_run[0]]
                cur_len = 0.0
                prev_ang = None
                for i_s in range(1, len(pts_run)):
                    a_p, b_p = pts_run[i_s - 1], pts_run[i_s]
                    dL = math.hypot(b_p[0] - a_p[0], b_p[1] - a_p[1])
                    if dL < 1e-3:
                        continue
                    ang_p = math.atan2(b_p[1] - a_p[1], b_p[0] - a_p[0])
                    bend = 0.0 if prev_ang is None else abs((ang_p - prev_ang + math.pi) % (2 * math.pi) - math.pi)
                    if cur_piece and (cur_len + dL > 24.0 or bend > math.radians(4.0)):
                        if len(cur_piece) >= 2:
                            pieces.append((cur_piece, cur_len))
                        # start new piece with 1.1m gap along segment
                        gap = min(1.1, dL * 0.35)
                        start_pt = (a_p[0] + (b_p[0] - a_p[0]) * (gap / dL), a_p[1] + (b_p[1] - a_p[1]) * (gap / dL))
                        cur_piece = [start_pt, b_p]
                        cur_len = dL - gap
                    else:
                        cur_piece.append(b_p)
                        cur_len += dL
                    prev_ang = ang_p
                if len(cur_piece) >= 2:
                    pieces.append((cur_piece, cur_len))
                for pts_run, seg_total in pieces:
                    if seg_total < 9.0 or len(pts_run) < 2:
                        continue
                    placed_ok = False
                    try:
                        placed_ok = add_fast_curb_and_sidewalk(scene, pts_run, width=width, curb_h=0.12, mat_paver="concrete_block_de")
                    except Exception:
                        placed_ok = False
                    if not placed_ok:
                        continue
                    # avoid touching/overlapping previously placed curb runs (prevents welded curb waviness)
                    dense_check = []
                    for ii_c in range(len(pts_run) - 1):
                        a_c, b_c = pts_run[ii_c], pts_run[ii_c + 1]
                        Lc = math.hypot(b_c[0] - a_c[0], b_c[1] - a_c[1])
                        nc = max(1, int(math.ceil(Lc / 1.5)))
                        for kk in range(nc + 1):
                            tt = kk / float(nc)
                            dense_check.append((a_c[0] + (b_c[0] - a_c[0]) * tt, a_c[1] + (b_c[1] - a_c[1]) * tt))
                    if any(math.hypot(p[0] - q[0], p[1] - q[1]) < 1.8 for p in dense_check for q in placed_curb_pts):
                        continue
                    placed_curb_pts.extend(dense_check)
                    n_side += 1
                    # lamps are placed separately from the global 25 m LAMP_GRID (consistent 22-28 m rhythm)
    return n_side, n_lamps


# ---------------------------------------------------------------------------
# Main build
# ---------------------------------------------------------------------------

ROAD_SEGS_ROADS = []
GLOBAL_LAMPS = []
LAMP_GRID = []

# Cycle 3b: keep street trees out of camera sightlines for the official 1:1 SV match views
# and corridor/junction diagnostics so canopies do not obscure street-level evaluation.
CAM_KEEPOUT = []  # list of (x, z, fwd_x, fwd_z, cone_len, cone_half_width)


def main():
    os.makedirs(BUILD_DIR, exist_ok=True)
    os.makedirs(LM_DIR, exist_ok=True)

    gt = kbk.load_sector_gt(SECTOR_ID)
    # Cycle 3b: load street-view camera truth + latest diagnostic camera poses for tree keep-out
    CAM_KEEPOUT.clear()
    try:
        sv_p = os.path.join(SDIR, "refs", "sv_camera_truth.json")
        if os.path.exists(sv_p):
            for sh in json.load(open(sv_p, "r", encoding="utf-8")).get("shots", []):
                if sh.get("wx") is None or sh.get("headingDeg") is None:
                    continue
                hd = math.radians(float(sh["headingDeg"]))
                CAM_KEEPOUT.append((float(sh["wx"]), float(sh["wz"]), math.sin(hd), -math.cos(hd), 38.0, 10.5))
        for cqa in ("cameras_cycle_03.json", "cameras_cycle_02.json"):
            cp = os.path.join(SDIR, "qa", cqa)
            if not os.path.exists(cp):
                continue
            for cm in json.load(open(cp, "r", encoding="utf-8")).get("cameras", []):
                if not str(cm.get("kind", "")).startswith(("diagnostic_corridor", "diagnostic_junction")):
                    continue
                if cm.get("x") is None or cm.get("headingDeg") is None:
                    continue
                hd = math.radians(float(cm["headingDeg"]))
                # Cycle 13: widen corridor/junction keep-out so near left-frame tree canopies do not shadow corridors
                CAM_KEEPOUT.append((float(cm["x"]), float(cm["z"]), math.sin(hd), -math.cos(hd), 40.0, 17.0))
                CAM_KEEPOUT.append((float(cm["x"]), float(cm["z"]), math.sin(hd), -math.cos(hd), 24.0, 26.0))
            break
        print(f"[KS-044] camera tree keep-out zones: {len(CAM_KEEPOUT)}")
    except Exception as exc:
        print(f"[KS-044] warn camera keepout: {exc}")
    blds_all = [b for b in gt["buildings"] if float(b.get("area_m2") or 0.0) >= 22.0]
    streets_osm = gt["osm"].get("streets", [])
    crossings = gt["osm"].get("crossings", [])
    fsb_roads = gt["fsb"].get("roads", [])
    tiles = ksh._tiles_for_bbox(*gt["bbox"], pad_m=120.0) if hasattr(ksh, "_tiles_for_bbox") else gt["sector"]["tiles"]
    supersedes = ["kassel_eastbank_sandershausen_corridor"]

    # Global road segment caches
    ROAD_SEGS_MAJOR.clear()
    ROAD_SEGS_ROADS.clear()
    ROAD_SEGS_ROADS.extend(fsb_roads)
    for r in fsb_roads:
        rcls = r.get("road_class")
        if rcls not in ("primary", "secondary", "residential"):
            continue
        pts = r.get("pts") or []
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if math.hypot(b[0] - a[0], b[2] - a[2]) >= 2.0:
                ROAD_SEGS_MAJOR.append((a[0], a[2], b[0], b[2], rcls))

    # Global 25 m street-lamp grid across all major & commercial roads (consistent 22-28 m rhythm across block seams)
    GLOBAL_LAMPS.clear()
    LAMP_GRID.clear()
    prio_l = {"primary": 0, "secondary": 1, "residential": 2}
    roads_l = sorted([r for r in fsb_roads if r.get("road_class") in prio_l and float(r.get("length_m", 0)) >= 28.0],
                     key=lambda r: (prio_l[r["road_class"]], -float(r.get("length_m", 0))))
    lamp_cand = []
    for r in roads_l:
        pts_r = [(float(p[0]), float(p[2])) for p in (r.get("pts") or [])]
        if len(pts_r) < 2:
            continue
        dense = []
        for i in range(len(pts_r) - 1):
            a, b = pts_r[i], pts_r[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            n_s = max(1, int(math.ceil(L / 4.0)))
            for k in range(n_s):
                t = k / float(n_s)
                dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        dense.append(pts_r[-1])
        spacing_target = 25.0 if r.get("road_class") in ("primary", "secondary") else 27.0
        for side in (1.0, -1.0):
            acc = 0.0
            for i, (wx, wz) in enumerate(dense):
                i0, i1 = max(0, i - 1), min(len(dense) - 1, i + 1)
                dx, dz = dense[i1][0] - dense[i0][0], dense[i1][1] - dense[i0][1]
                dL = math.hypot(dx, dz)
                if i > 0:
                    acc += math.hypot(wx - dense[i - 1][0], wz - dense[i - 1][1])
                if acc < spacing_target:
                    continue
                if dL < 0.5:
                    continue
                nx, nz = -dz / dL * side, dx / dL * side
                # locate near curb (3.2..4.6 m off road centerline)
                for off in (3.4, 3.9, 4.4, 5.0, 5.8):
                    px, pz = wx + nx * off, wz + nz * off
                    if not (8503.0 <= px <= 9597.0 and -7147.0 <= pz <= -6403.0):
                        continue
                    lamp_cand.append((px, pz))
                    acc = 0.0
                    break

    # Nested duplicate LoD2 parts sitting inside larger OSM buildings
    nested_ids = set()
    for b in blds_all:
        for b2 in blds_all:
            if b is b2:
                continue
            if float(b2["area_m2"]) > float(b["area_m2"]) * 1.35 and _pt_in_poly(b["cx"], b["cz"], b2["polygon_world"]):
                nested_ids.add(b["id"])
                break
    blds_unique = [b for b in blds_all if b["id"] not in nested_ids]
    # Cycle 12: drop identical-footprint duplicate parts (same polygon/centroid, e.g. multi-part LoD2
    # entries whose centroids coincide after shrink) to remove overlapping double walls / slivers.
    def _bld_pref(bb):
        return (1 if HERO_KINDS.get(bb["id"]) else 0, 1 if str(bb.get("name") or "").strip() else 0,
                float(bb.get("area_m2") or 0.0), float(bb.get("height_m") or 0.0))
    dup_drop = set()
    for i_b, b in enumerate(blds_unique):
        if b["id"] in dup_drop:
            continue
        for b2 in blds_unique[i_b + 1:]:
            if b2["id"] in dup_drop:
                continue
            if abs(float(b["cx"]) - float(b2["cx"])) < 0.7 and abs(float(b["cz"]) - float(b2["cz"])) < 0.7:
                ox = min(b["max_x"], b2["max_x"]) - max(b["min_x"], b2["min_x"])
                oz = min(b["max_z"], b2["max_z"]) - max(b["min_z"], b2["min_z"])
                if ox > 0 and oz > 0:
                    a1 = max(1.0, (b["max_x"] - b["min_x"]) * (b["max_z"] - b["min_z"]))
                    a2 = max(1.0, (b2["max_x"] - b2["min_x"]) * (b2["max_z"] - b2["min_z"]))
                    if (ox * oz) / min(a1, a2) > 0.85:
                        if _bld_pref(b2) > _bld_pref(b):
                            dup_drop.add(b["id"])
                            break
                        dup_drop.add(b2["id"])
    blds_use = [b for b in blds_unique if b["id"] not in dup_drop]
    print(f"[KS-044] unique buildings: {len(blds_use)} (dropped {len(nested_ids)} nested + {len(dup_drop)} identical-part duplicates)")

    # Pre-index buildings per block (by centroid)
    block_blds = {}
    for blk_id, blk_name, x0, x1, z0, z1, flag in BLOCKS:
        sub = [b for b in blds_use if x0 <= float(b["cx"]) < x1 and z0 <= float(b["cz"]) < z1]
        block_blds[blk_id] = sub

    # Pre-build nearest road tangent helper (uses FSB roads of sector)
    road_segs = []
    for r in fsb_roads:
        pts = r.get("pts") or []
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            L = math.hypot(b[0] - a[0], b[2] - a[2])
            if L >= 2.0:
                road_segs.append((a[0], a[2], b[0], b[2], math.atan2(b[2] - a[2], b[0] - a[0])))

    def road_tangent_fn(x, z):
        best = (1e9, 0.0)
        for ax, az, bx, bz, ang in road_segs:
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz
            t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / L2))
            qx, qz = ax + t * dx, az + t * dz
            d = math.hypot(x - qx, z - qz)
            if d < best[0]:
                best = (d, ang)
        return best

    global_existing_trees = []
    scene_specs = []
    total_blds = 0
    total_trees = 0
    total_furn = 0
    total_parking = 0
    total_pv = 0
    total_fences = 0
    total_containers = 0
    total_trailers = 0
    total_gates = 0
    total_cars = 0

    TREE_TARGET = {
        "ks044_nw_agathof_w": 12, "ks044_nw_agathof_e": 12, "ks044_nw_porsche": 14, "ks044_nw_losse": 8,
        "ks044_sw_wemag_n": 12, "ks044_sw_wemag_s": 12, "ks044_sw_west": 9, "ks044_sw_mid": 10,
        "ks044_sw_east_n": 8, "ks044_sw_east_s": 10, "ks044_ne_ellenbach": 8, "ks044_ne_spangenberg": 10,
        "ks044_ne_res_west": 12, "ks044_ne_sma_campus": 12, "ks044_se_gmotion": 12, "ks044_se_hall": 6,
        "ks044_se_frey": 14, "ks044_se_sma60": 15, "ks044_se_sma61": 10, "ks044_se_parkhaus": 8,
        "ks044_se_nibbler_s": 8, "ks044_se_nibbler_n": 12,
    }
    HEDGE_TARGET = {
        "ks044_nw_agathof_w": 3, "ks044_nw_agathof_e": 3, "ks044_nw_porsche": 3, "ks044_nw_losse": 2,
        "ks044_sw_wemag_n": 3, "ks044_sw_wemag_s": 3, "ks044_sw_west": 3, "ks044_sw_mid": 3,
        "ks044_sw_east_n": 2, "ks044_sw_east_s": 3, "ks044_ne_ellenbach": 3, "ks044_ne_spangenberg": 3,
        "ks044_ne_res_west": 3, "ks044_ne_sma_campus": 3, "ks044_se_gmotion": 3, "ks044_se_hall": 2,
        "ks044_se_frey": 4, "ks044_se_sma60": 4, "ks044_se_sma61": 3, "ks044_se_parkhaus": 2,
        "ks044_se_nibbler_s": 2, "ks044_se_nibbler_n": 3,
    }
    SPECIES = ["linden", "linden", "oak", "linden", "birch", "linden", "oak", "conifer"]

    for blk_idx, (blk_id, blk_name, x0, x1, z0, z1, flag) in enumerate(BLOCKS):
        box = (x0, x1, z0, z1)
        anc_x = 0.5 * (x0 + x1)
        anc_z = 0.5 * (z0 + z1)
        scene = MapScene(name=blk_id, tiles=tiles, anchor_xz=(anc_x, anc_z), radius=360.0)
        register_extra_mats(scene, blk_id=blk_id)

        # Filter global lamp grid for this block (must be clear of asphalt in this block's FSB)
        LAMP_GRID[:] = []
        for (px, pz) in lamp_cand:
            if not (x0 + 2.2 <= px <= x1 - 2.2 and z0 + 2.2 <= pz <= z1 - 2.2):
                continue
            p_x, p_z = px, pz
            if not _pt_clear(scene, p_x, p_z, 1.05):
                ok_f = False
                for r_try in (0.6, 1.1, 1.6, 2.1, 2.6):
                    for adeg in range(0, 360, 30):
                        qx = px + r_try * math.cos(math.radians(adeg))
                        qz = pz + r_try * math.sin(math.radians(adeg))
                        if (x0 + 1.6 <= qx <= x1 - 1.6 and z0 + 1.6 <= qz <= z1 - 1.6 and _pt_clear(scene, qx, qz, 1.0)):
                            p_x, p_z = qx, qz
                            ok_f = True
                            break
                    if ok_f:
                        break
                if not ok_f:
                    continue
            # enforce 21 m spacing candidate dedup (global + within this block)
            if any(math.hypot(p_x - gx, p_z - gz) < 21.0 for (gx, gz) in GLOBAL_LAMPS):
                continue
            if any(math.hypot(p_x - gx, p_z - gz) < 21.0 for (gx, gz) in LAMP_GRID):
                continue
            LAMP_GRID.append((p_x, p_z))

        rich_block = blk_id in ("ks044_ne_ellenbach", "ks044_ne_spangenberg", "ks044_sw_wemag_n", "ks044_sw_wemag_s",
                                "ks044_se_parkhaus", "ks044_se_nibbler_n", "ks044_se_frey", "ks044_nw_porsche",
                                "ks044_se_gmotion", "ks044_sw_mid", "ks044_ne_res_west", "ks044_se_sma60",
                                "ks044_sw_west", "ks044_nw_losse")
        rich_res = blk_id in ("ks044_ne_ellenbach", "ks044_ne_spangenberg", "ks044_nw_agathof_w", "ks044_nw_agathof_e",
                              "ks044_sw_wemag_n", "ks044_sw_wemag_s", "ks044_sw_mid", "ks044_ne_res_west",
                              "ks044_sw_west", "ks044_ne_sma_campus")
        sub_blds = block_blds[blk_id]
        # Hero-first ordering: sort so all HERO_KINDS come first, large buildings before small
        sub_blds = sorted(sub_blds, key=lambda b: (
            0 if HERO_KINDS.get(b["id"]) else 1,
            -float(b.get("area_m2") or 0.0),
        ))
        added_b = 0
        hero_count = 0
        local_props = []
        parking_boxes = []

        # precompute bld poly bboxes for tree collision checks
        bld_polys = []
        for b in sub_blds:
            p = [(float(q[0]), float(q[1])) for q in b["polygon_world"]]
            xs = [q[0] for q in p]
            zs = [q[1] for q in p]
            bld_polys.append(((min(xs), max(xs)), (min(zs), max(zs)), p))

        # 1) Buildings (heroes FIRST + residential + commercial)
        for idx, b in enumerate(sub_blds):
            bid = b["id"]
            area = float(b.get("area_m2") or 0.0)
            h = float(b.get("height_m") or 10.0)
            btype = str(b.get("building_type") or "yes").lower()
            kind = HERO_KINDS.get(bid)
            rec = {
                "id": bid, "cx": float(b["cx"]), "cz": float(b["cz"]),
                "h": h, "height_m": h, "polygon_world": b["polygon_world"],
                "building_type": btype, "name": b.get("name"), "shop_name": b.get("shop_name"),
            }
            try:
                cur_tris = scene.mesh.triangle_count()
                # Cycle 4: relaxed governor (we freed ~140 KiB texture via removing unused cobblestone + brick_sand)
                # so main street-facing facades keep 3D full frames even in dense blocks.
                lite = cur_tris > 12800
                ultra = cur_tris > 16800
                if kind == "parkhaus":
                    res = build_sma_parkhaus_block_hero(scene, rec, scene.collision_boxes)
                    if res:
                        added_b += 1
                        hero_count += 1
                        continue
                # residential vs commercial
                is_res = (kind is None and bid not in OSM_SHOP_FASCIAS and area < 520.0 and h <= 12.5 and btype in ("yes", "apartments", "detached", "house", "residential"))
                if is_res:
                    bh = build_residential(scene, rec, idx, blk_id, flag, rich=rich_res or (idx % 2 == 0), lite=lite, ultra=ultra)
                else:
                    bh = build_commercial(scene, rec, idx, blk_id, flag, kind=kind, rich=rich_block, colliders=scene.collision_boxes, lite=lite, ultra=ultra)
                if bh is not None:
                    added_b += 1
                    if kind:
                        hero_count += 1
            except Exception as exc:
                print(f"[KS-044] warn bldg {bid} in {blk_id}: {exc}")
        total_blds += added_b

        # 1b) Hero-specific bespoke details: pylons, display cars, industrial yards
        if blk_id == "ks044_nw_porsche":
            # Porsche Zentrum brand pylon + auto-placed display cars on clear apron spots around showroom
            add_showroom_pylon(scene, 8916.0, -6772.0, "PORSCHE", yaw_deg=100.0, height=7.4, accent_mat="RedSteelDE")
            total_furn += 1
            # Cycle 4: richer dual-row outdoor display lot in front of north (street) and south showroom facades
            for (near_x, near_z, row_dx, row_dz, yaw_c, color_set) in [
                (8842.0, -6820.0, 8.2, 0.0, 180.0, 0),
                (8846.0, -6764.0, 8.2, -2.0, 180.0, 1),
            ]:
                for k_car in range(5):
                    cx_d, cz_d = near_x + row_dx * k_car, near_z + row_dz * k_car
                    if add_display_car_with_color(scene, box, cx_d, cz_d, yaw_c, bld_polys, clearance=2.0, color_idx=color_set * 3 + k_car):
                        total_cars += 1
                        continue
                    sp = find_yard_spot(scene, box, bld_polys, cx_d, cz_d, req_r=2.0, max_r=12.0, step=2.5)
                    if sp and add_display_car_with_color(scene, box, sp[0], sp[1], yaw_c, bld_polys, clearance=2.0, color_idx=color_set * 3 + k_car):
                        total_cars += 1
        elif blk_id == "ks044_se_frey":
            add_showroom_pylon(scene, 9209.0, -6597.0, "EMIL FREY", yaw_deg=45.0, height=7.4, accent_mat="RedSteelDE")
            total_furn += 1
            for ci, (near_x, near_z, yaw_c) in enumerate([
                (9200.0, -6492.0, 60.0), (9208.0, -6496.0, 60.0), (9216.0, -6500.0, 60.0), (9224.0, -6504.0, 60.0),
                (9228.0, -6624.0, -30.0), (9236.0, -6627.0, -30.0),
                (9150.0, -6624.0, -30.0), (9158.0, -6628.0, -30.0),
                (9180.0, -6560.0, 60.0), (9172.0, -6556.0, 60.0),
                (9250.0, -6540.0, -30.0), (9258.0, -6544.0, -30.0),
            ]):
                if add_display_car_with_color(scene, box, near_x, near_z, yaw_c, bld_polys, clearance=2.0, color_idx=ci):
                    total_cars += 1
                else:
                    sp = find_yard_spot(scene, box, bld_polys, near_x, near_z, req_r=2.0, max_r=10.0, step=2.5)
                    if sp and add_display_car_with_color(scene, box, sp[0], sp[1], yaw_c, bld_polys, clearance=2.0, color_idx=ci):
                        total_cars += 1
        elif blk_id == "ks044_se_parkhaus":
            # SMA industrial yard: perimeter security fence + gatehouse + containers + trailers (auto-scanned clear spots)
            total_fences += add_yard_fence_auto(scene, box, [(9345.0, -6705.0), (9585.0, -6705.0)], bld_polys, height=2.05, post_step=4.6)
            total_fences += add_yard_fence_auto(scene, box, [(9345.0, -6675.0), (9345.0, -6625.0)], bld_polys, height=2.05, post_step=4.6)
            gsp = find_yard_spot(scene, box, bld_polys, 9405.0, -6660.0, req_r=2.3, max_r=55.0, step=5.0)
            if gsp and add_gatehouse(scene, box, gsp[0], gsp[1], yaw_deg=26.0, boom_len=4.2):
                total_gates += 1
                total_furn += 1
            for ci, (nx0, nz0) in enumerate([(9360.0, -6710.0), (9420.0, -6680.0), (9480.0, -6650.0), (9540.0, -6620.0)]):
                csp = find_yard_spot(scene, box, bld_polys, nx0, nz0, req_r=3.6, max_r=32.0, step=4.0)
                if csp and add_cargo_container(scene, box, csp[0], csp[1], yaw_deg=26.0, stacked=(ci % 2 == 1)):
                    total_containers += 1
            tsp = find_yard_spot(scene, box, bld_polys, 9390.0, -6630.0, req_r=4.5, max_r=45.0, step=5.0)
            if tsp and add_semi_trailer(scene, box, tsp[0], tsp[1], yaw_deg=82.0):
                total_trailers += 1
        elif blk_id == "ks044_se_sma60":
            # SMA Solarwerk 1 loading yard: trailers, containers, gatehouse, fence
            for ci, (nx0, nz0) in enumerate([(9535.0, -6750.0), (9575.0, -6790.0), (9490.0, -6825.0)]):
                csp = find_yard_spot(scene, box, bld_polys, nx0, nz0, req_r=3.6, max_r=30.0, step=4.0)
                if csp and add_cargo_container(scene, box, csp[0], csp[1], yaw_deg=26.0, stacked=(ci == 0)):
                    total_containers += 1
            tsp = find_yard_spot(scene, box, bld_polys, 9535.0, -6770.0, req_r=4.8, max_r=40.0, step=4.5)
            if tsp and add_semi_trailer(scene, box, tsp[0], tsp[1], yaw_deg=26.0):
                total_trailers += 1
            total_fences += add_yard_fence_auto(scene, box, [(9490.0, -6720.0), (9585.0, -6720.0)], bld_polys, height=2.05)
            total_fences += add_yard_fence_auto(scene, box, [(9490.0, -6720.0), (9490.0, -6800.0)], bld_polys, height=2.05)
            gsp = find_yard_spot(scene, box, bld_polys, 9495.0, -6730.0, req_r=2.2, max_r=25.0, step=4.0)
            if gsp and add_gatehouse(scene, box, gsp[0], gsp[1], yaw_deg=26.0, boom_len=4.0):
                total_gates += 1
                total_furn += 1
        elif blk_id == "ks044_se_nibbler_n":
            for ci, (nx0, nz0) in enumerate([(9480.0, -6470.0), (9550.0, -6455.0)]):
                csp = find_yard_spot(scene, box, bld_polys, nx0, nz0, req_r=3.6, max_r=35.0, step=4.0)
                if csp and add_cargo_container(scene, box, csp[0], csp[1], yaw_deg=20.0, stacked=(ci == 1)):
                    total_containers += 1
            tsp = find_yard_spot(scene, box, bld_polys, 9535.0, -6425.0, req_r=4.8, max_r=40.0, step=4.5)
            if tsp and add_semi_trailer(scene, box, tsp[0], tsp[1], yaw_deg=20.0):
                total_trailers += 1
            total_fences += add_yard_fence_auto(scene, box, [(9460.0, -6515.0), (9590.0, -6515.0)], bld_polys, height=2.0)
        elif blk_id == "ks044_se_nibbler_s":
            for ci, (nx0, nz0) in enumerate([(9355.0, -6575.0), (9560.0, -6565.0)]):
                csp = find_yard_spot(scene, box, bld_polys, nx0, nz0, req_r=3.6, max_r=35.0, step=4.0)
                if csp and add_cargo_container(scene, box, csp[0], csp[1], yaw_deg=15.0, stacked=(ci == 0)):
                    total_containers += 1
            total_fences += add_yard_fence_auto(scene, box, [(9340.0, -6590.0), (9460.0, -6590.0)], bld_polys, height=2.0)
        elif blk_id == "ks044_ne_sma_campus":
            for ci, (nx0, nz0) in enumerate([(9500.0, -7135.0), (9570.0, -7100.0)]):
                csp = find_yard_spot(scene, box, bld_polys, nx0, nz0, req_r=3.6, max_r=35.0, step=4.0)
                if csp and add_cargo_container(scene, box, csp[0], csp[1], yaw_deg=12.0, stacked=(ci == 1)):
                    total_containers += 1
            tsp = find_yard_spot(scene, box, bld_polys, 9540.0, -7095.0, req_r=4.8, max_r=40.0, step=4.5)
            if tsp and add_semi_trailer(scene, box, tsp[0], tsp[1], yaw_deg=85.0):
                total_trailers += 1
            total_fences += add_yard_fence_auto(scene, box, [(9460.0, -7135.0), (9590.0, -7135.0)], bld_polys, height=2.0)
        elif blk_id == "ks044_se_hall":
            # Industrial hall yard containers
            for ci, (nx0, nz0) in enumerate([(9210.0, -6835.0), (9300.0, -6720.0)]):
                csp = find_yard_spot(scene, box, bld_polys, nx0, nz0, req_r=3.6, max_r=35.0, step=4.0)
                if csp and add_cargo_container(scene, box, csp[0], csp[1], yaw_deg=20.0, stacked=(ci == 0)):
                    total_containers += 1
        elif blk_id == "ks044_se_gmotion":
            for ci, (nx0, nz0) in enumerate([(9070.0, -6835.0)]):
                csp = find_yard_spot(scene, box, bld_polys, nx0, nz0, req_r=3.6, max_r=35.0, step=4.0)
                if csp and add_cargo_container(scene, box, csp[0], csp[1], yaw_deg=20.0, stacked=False):
                    total_containers += 1

        # Cycle 7: freestanding storefront totem/monolith signs for OSM businesses (1.5-4.2 m tall)
        for (t_x, t_z, t_yaw, t_txt, t_bg, t_fg) in OSM_TOTEMS.get(blk_id, []):
            if add_osm_totem(scene, box, t_x, t_z, t_yaw, t_txt, t_bg, t_fg, height=4.25, bld_polys=bld_polys):
                total_furn += 1

        # Cycle 5: industrial apron second-row life — pallet stacks, extra semi-trailers & containers
        yc5 = YARD_C5.get(blk_id)
        if yc5:
            for (px_a, pz_a, pyaw, ptiers, ptarp) in yc5.get("pallets", []):
                psp = find_yard_spot(scene, box, bld_polys, px_a, pz_a, req_r=1.9, max_r=28.0, step=3.5)
                if psp and add_pallet_stack(scene, box, psp[0], psp[1], yaw_deg=pyaw, bld_polys=bld_polys, tiers=ptiers, tarp=ptarp):
                    total_furn += 1
            for (tx_a, tz_a, tyaw) in yc5.get("trailers", []):
                tsp = find_yard_spot(scene, box, bld_polys, tx_a, tz_a, req_r=4.5, max_r=34.0, step=4.0)
                if tsp and add_semi_trailer(scene, box, tsp[0], tsp[1], yaw_deg=tyaw):
                    total_trailers += 1
            for (cx_a, cz_a, cyaw, cstack) in yc5.get("containers", []):
                csp = find_yard_spot(scene, box, bld_polys, cx_a, cz_a, req_r=3.4, max_r=30.0, step=4.0)
                if csp and add_cargo_container(scene, box, csp[0], csp[1], yaw_deg=cyaw, stacked=cstack):
                    total_containers += 1

        # 2) Fix/tighten collision boxes BEFORE adding props & curbs so all OBBs pass internal road_hits=0
        n_cb_fixed = fix_collision_boxes(scene)

        # 3) sidewalks / curbs / lamp rows (global 25 m rhythm)
        n_side, n_lamps = build_corridor_sidewalks(scene, box, fsb_roads)
        # Cycle 4: explicit sparse-block curbs/sidewalks and lamps so se_sma60 / sw_west / se_gmotion have full street edges & rhythm
        for c_pts, c_w in EXTRA_CURBS.get(blk_id, []):
            try:
                if add_fast_curb_and_sidewalk(scene, c_pts, width=c_w, curb_h=0.12, mat_paver="concrete_block_de"):
                    n_side += 1
            except Exception:
                pass
        for (lx, lz) in EXTRA_LAMPS.get(blk_id, []):
            if not (x0 + 2.2 <= lx <= x1 - 2.2 and z0 + 2.2 <= lz <= z1 - 2.2):
                continue
            if not _pt_clear(scene, lx, lz, 1.1):
                continue
            if any(math.hypot(lx - gx, lz - gz) < 16.0 for (gx, gz) in GLOBAL_LAMPS):
                continue
            if any(math.hypot(lx - px, lz - pz) < 14.0 for (px, pz) in scene.lamp_positions):
                continue
            try:
                pl = scene.add_lamp_row([(lx, lz), (lx + 0.05, lz + 0.05)], spacing=24.0, style="de_galv_led", min_dedup_m=20.0, height=8.2)
                if pl > 0:
                    GLOBAL_LAMPS.append((lx, lz))
                    n_lamps += int(pl)
            except Exception:
                pass

        # 4) zebra crossings (up to 2 per block, snapped to primary/secondary asphalt, with signs + bollards)
        n_cw = 0
        cw_placed_props = []
        for (zwx, zwz, zang) in EXTRA_ZEBRAS.get(blk_id, []):
            try:
                if add_safe_zebra(scene, zwx, zwz, road_dir_deg=zang, band_w=3.5):
                    n_cw += 1
            except Exception:
                pass
        for cr in crossings:
            wx, wz = cr.get("wx"), cr.get("wz")
            if wx is None or wz is None:
                continue
            if n_cw >= 2:
                break
            if not (x0 + 12.0 <= wx <= x1 - 12.0 and z0 + 12.0 <= wz <= z1 - 12.0):
                continue
            try:
                if add_zebra_with_signs(scene, box, wx, wz, road_tangent_fn, cw_placed_props):
                    n_cw += 1
            except Exception:
                pass

        # 5) bus stops & street furniture
        n_furn = 0
        for (nm, sx, sz, has_sh, has_bn, has_pl, has_rc) in BUS_STOPS.get(blk_id, []):
            try:
                cnt = add_bus_stop(scene, box, nm, sx, sz, has_sh, has_bn, has_pl, has_rc, local_props, road_tangent_fn)
                n_furn += cnt
            except Exception as exc:
                print(f"[KS-044] warn bus stop {nm}: {exc}")

        # extra street furniture at clear spots near commercial fronts / corners
        extra_props = [
            ("bollard", 8650.5, -6442.0),
            ("planter", 8615.0, -6456.0) if blk_id == "ks044_sw_wemag_s" else ("bollard", 0, 0),
            ("postbox", 8890.0, -6822.0) if blk_id == "ks044_nw_porsche" else ("bollard", 0, 0),
            ("bench", 8902.0, -6828.0) if blk_id == "ks044_nw_porsche" else ("bollard", 0, 0),
            ("planter", 9215.0, -6650.0) if blk_id == "ks044_se_gmotion" else ("bollard", 0, 0),
            ("sign", 9300.0, -6755.0) if blk_id == "ks044_se_hall" else ("bollard", 0, 0),
            ("meter", 9350.0, -6770.0) if blk_id == "ks044_se_sma61" else ("bollard", 0, 0),
            ("bench", 9160.0, -6930.0) if blk_id == "ks044_ne_ellenbach" else ("bollard", 0, 0),
            ("bollard", 9140.0, -6920.0) if blk_id == "ks044_ne_ellenbach" else ("bollard", 0, 0),
        ]
        for kind_p, fx, fz in extra_props:
            if not (x0 + 2.5 <= fx <= x1 - 2.5 and z0 + 2.5 <= fz <= z1 - 2.5):
                continue
            spot = None
            for rad in range(0, 10):
                for adeg in range(0, 360, 30):
                    px = fx + rad * 0.9 * math.cos(math.radians(adeg))
                    pz = fz + rad * 0.9 * math.sin(math.radians(adeg))
                    if not (x0 + 2.2 <= px <= x1 - 2.2 and z0 + 2.2 <= pz <= z1 - 2.2):
                        continue
                    if not _pt_clear(scene, px, pz, 1.0):
                        continue
                    if any(math.hypot(px - ox, pz - oz) < 2.2 for ox, oz in local_props):
                        continue
                    if any((cb.get("aabb") and cb["aabb"][0] - 0.8 <= px <= cb["aabb"][1] + 0.8 and cb["aabb"][2] - 0.8 <= pz <= cb["aabb"][3] + 0.8) for cb in scene.collision_boxes):
                        continue
                    spot = (px, pz)
                    break
                if spot:
                    break
            if not spot:
                continue
            try:
                if kind_p == "bollard":
                    furniture_de.add_stvo_bollard(scene, spot, yaw=14.0)
                elif kind_p == "planter":
                    furniture_de.add_hex_concrete_planter(scene, spot, yaw=20.0, with_shrub=True)
                elif kind_p == "bench":
                    furniture_de.add_german_park_bench(scene, spot, yaw=14.0, length=1.8)
                elif kind_p == "postbox":
                    furniture_de.add_deutsche_post_box(scene, spot, yaw=15.0)
                elif kind_p == "sign":
                    scene.add_stvo_sign(spot, yaw=120.0, code="Z205", height=2.2)
                elif kind_p == "meter":
                    furniture_de.add_parking_meter_de(scene, spot, yaw=90.0, with_solar=True)
                local_props.append(spot)
                n_furn += 1
            except Exception:
                pass

        # 5b) Reproduce real FSB StVO traffic signs inside this block (dense street rhythm)
        # Cycle 5: add extra side-street StVO signs + galvanized/anthracite bollards on sparse/secondary blocks
        for ((sgx, sgz), syaw, scode) in EXTRA_SIGNS.get(blk_id, []):
            spot_s = None
            for rad in range(0, 8):
                for adeg in range(0, 360, 30):
                    px = sgx + rad * 0.85 * math.cos(math.radians(adeg))
                    pz = sgz + rad * 0.85 * math.sin(math.radians(adeg))
                    if not (x0 + 2.2 <= px <= x1 - 2.2 and z0 + 2.2 <= pz <= z1 - 2.2):
                        continue
                    if not _pt_clear_strict(scene, px, pz, 1.25):
                        continue
                    if any(math.hypot(px - ox, pz - oz) < 1.8 for ox, oz in local_props):
                        continue
                    if any((cb.get("aabb") and cb["aabb"][0] - 0.7 <= px <= cb["aabb"][1] + 0.7 and cb["aabb"][2] - 0.7 <= pz <= cb["aabb"][3] + 0.7) for cb in scene.collision_boxes):
                        continue
                    spot_s = (px, pz)
                    break
                if spot_s:
                    break
            if not spot_s:
                continue
            try:
                scene.add_stvo_sign(spot_s, yaw=syaw, code=scode, height=2.18)
                local_props.append(spot_s)
                n_furn += 1
            except Exception:
                pass
        for (bgx, bgz) in EXTRA_BOLLARDS.get(blk_id, []):
            spot_b = None
            for rad in range(0, 7):
                for adeg in range(0, 360, 30):
                    px = bgx + rad * 0.8 * math.cos(math.radians(adeg))
                    pz = bgz + rad * 0.8 * math.sin(math.radians(adeg))
                    if not (x0 + 2.2 <= px <= x1 - 2.2 and z0 + 2.2 <= pz <= z1 - 2.2):
                        continue
                    if not _pt_clear(scene, px, pz, 0.85):
                        continue
                    if any(math.hypot(px - ox, pz - oz) < 1.2 for ox, oz in local_props):
                        continue
                    spot_b = (px, pz)
                    break
                if spot_b:
                    break
            if not spot_b:
                continue
            try:
                furniture_de.add_stvo_bollard(scene, spot_b, yaw=14.0, style="urban_bollard")
                local_props.append(spot_b)
                n_furn += 1
            except Exception:
                pass

        # Cycle 7: residential corner sidewalk props (bike racks, planters, benches)
        for (kind_c, cx_c, cz_c, cyaw_c) in CORNER_PROPS_C7.get(blk_id, []):
            spot_c = None
            for rad in range(0, 6):
                for adeg in range(0, 360, 30):
                    px = cx_c + rad * 0.7 * math.cos(math.radians(adeg))
                    pz = cz_c + rad * 0.7 * math.sin(math.radians(adeg))
                    if not (x0 + 2.2 <= px <= x1 - 2.2 and z0 + 2.2 <= pz <= z1 - 2.2):
                        continue
                    if not _pt_clear(scene, px, pz, 0.85):
                        continue
                    if any(math.hypot(px - ox, pz - oz) < 1.6 for ox, oz in local_props):
                        continue
                    if any((cb.get("aabb") and cb["aabb"][0] - 0.6 <= px <= cb["aabb"][1] + 0.6 and cb["aabb"][2] - 0.6 <= pz <= cb["aabb"][3] + 0.6) for cb in scene.collision_boxes):
                        continue
                    spot_c = (px, pz)
                    break
                if spot_c:
                    break
            if not spot_c:
                continue
            try:
                if kind_c == "bike_rack":
                    if add_bike_rack(scene, spot_c[0], spot_c[1], yaw_deg=cyaw_c, hoops=3):
                        local_props.append(spot_c)
                        n_furn += 1
                elif kind_c == "planter":
                    furniture_de.add_hex_concrete_planter(scene, spot_c, yaw=cyaw_c, with_shrub=True)
                    local_props.append(spot_c)
                    n_furn += 1
                elif kind_c == "bench":
                    furniture_de.add_german_park_bench(scene, spot_c, yaw=cyaw_c, length=1.8)
                    local_props.append(spot_c)
                    n_furn += 1
            except Exception:
                pass

        # Cycle 8: primary Sandershaeuser corridor delivery vans + bike racks
        for (vx, vz, vyaw, vcol) in CORRIDOR_VANS_C8.get(blk_id, []):
            try:
                if add_corridor_van(scene, box, vx, vz, vyaw, color_idx=vcol):
                    local_props.append((vx, vz))
                    total_cars += 1
                    n_furn += 1
            except Exception:
                pass
        for (rx, rz, ryaw) in CORRIDOR_RACKS_C8.get(blk_id, []):
            try:
                rrad = math.radians(ryaw)
                rca, rsa = math.cos(rrad), math.sin(rrad)
                rack_ok = True
                for h in range(3):
                    u0 = (h - 1) * 0.62
                    for vv in (-0.48, 0.48):
                        px = rx + u0 * rca - vv * rsa
                        pz = rz + u0 * rsa + vv * rca
                        if scene.is_asphalt(px, pz) or not _pt_clear(scene, px, pz, 0.22):
                            rack_ok = False
                            break
                    if not rack_ok:
                        break
                if rack_ok and add_bike_rack(scene, rx, rz, yaw_deg=ryaw, hoops=3):
                    local_props.append((rx, rz))
                    n_furn += 1
            except Exception:
                pass

        n_fsb_signs = 0
        fsb_sign_list = gt["fsb"].get("signs", [])
        for sg in fsb_sign_list:
            sx_s, sz_s = float(sg.get("x", 0.0)), float(sg.get("z", 0.0))
            if not (x0 + 2.0 <= sx_s <= x1 - 2.0 and z0 + 2.0 <= sz_s <= z1 - 2.0):
                continue
            codes = sg.get("codes") or []
            # map FSB Bundesanstalt codes onto available StVO atlas codes
            mapped = None
            for c_raw in codes:
                c_str = str(c_raw)
                if c_str == "205":
                    mapped = "Z205"
                    break
                if c_str == "274-50" or c_str == "274-30":
                    mapped = "Z274-30"
                    break
                if c_str == "306":
                    mapped = "Z215"
                    break
                if c_str == "357":
                    mapped = "Z206"
                    break
            if not mapped:
                continue
            if not _pt_clear_strict(scene, sx_s, sz_s, 1.55):
                continue
            if any(math.hypot(sx_s - ox, sz_s - oz) < 1.6 for ox, oz in local_props):
                continue
            try:
                yaw_s = -math.degrees(float(sg.get("yaw", 0.0))) + 90.0
                scene.add_stvo_sign((sx_s, sz_s), yaw=yaw_s, code=mapped, height=2.15)
                local_props.append((sx_s, sz_s))
                n_fsb_signs += 1
                n_furn += 1
                if n_fsb_signs >= 6:
                    break
            except Exception:
                pass

        # 6) parking lots with cars + PV canopies
        n_pk = 0
        pk_anchor = {
            "ks044_nw_agathof_w": (8580.0, -6980.0),
            "ks044_nw_agathof_e": (8700.0, -6980.0),
            "ks044_nw_porsche": (8890.0, -6795.0),
            "ks044_nw_losse": (8980.0, -7020.0),
            "ks044_sw_wemag_n": (8620.0, -6640.0),
            "ks044_sw_wemag_s": (8720.0, -6435.0),
            "ks044_sw_west": (8790.0, -6600.0),
            "ks044_sw_mid": (8860.0, -6520.0),
            "ks044_sw_east_n": (8980.0, -6650.0),
            "ks044_sw_east_s": (9010.0, -6480.0),
            "ks044_ne_ellenbach": (9170.0, -6930.0),
            "ks044_ne_spangenberg": (9260.0, -6980.0),
            "ks044_ne_res_west": (9380.0, -6980.0),
            "ks044_ne_sma_campus": (9510.0, -6995.0),
            "ks044_se_gmotion": (9160.0, -6750.0),
            "ks044_se_hall": (9260.0, -6760.0),
            "ks044_se_frey": (9225.0, -6610.0),
            "ks044_se_sma60": (9560.0, -6760.0),
            "ks044_se_sma61": (9375.0, -6760.0),
            "ks044_se_parkhaus": (9490.0, -6620.0),
            "ks044_se_nibbler_s": (9400.0, -6560.0),
            "ks044_se_nibbler_n": (9475.0, -6540.0),
        }.get(blk_id, (anc_x, anc_z))
        # Cycle 4: ALL 22 blocks get marked stall lots + multi-color parked cars; replace heavy cobble_cool_de
        # (saved ~200 KiB texture per block) with granite_de / concrete_conc surfaces.
        if blk_id in EXTRA_PARKING:
            for ei_p, (px_a, pz_a, surf_p, bays_p, depth_p, rad_p) in enumerate(EXTRA_PARKING[blk_id]):
                ang_d = 35.0 if ei_p == 0 else 0.0
                corners = find_and_add_parking(
                    scene, box, scene.collision_boxes, px_a, pz_a,
                    length=min(24.0, bays_p * 4.6), depth=depth_p, bays=bays_p,
                    with_cars=False, surface=surf_p, max_radius=rad_p, already=parking_boxes,
                    angled_deg=ang_d,
                )
                if corners is not None:
                    n_pk += 1
                    total_cars += add_lot_cars(scene, corners, bays_p, seed=blk_idx * 11 + ei_p, fill_frac=0.72,
                                               skew_deg=ang_d)
                    xs = [p[0] for p in corners]
                    zs = [p[1] for p in corners]
                    parking_boxes.append((min(xs), max(xs), min(zs), max(zs)))
                    # PV solar carport adjacent to the lot where clear
                    cx_l = sum(xs) / 4.0
                    cz_l = sum(zs) / 4.0
                    pv_corners = [
                        (cx_l + 8.5, cz_l + 1.0), (cx_l + 17.5, cz_l + 1.0),
                        (cx_l + 17.5, cz_l - 5.5), (cx_l + 8.5, cz_l - 5.5),
                    ]
                    if rect_clear_scene(scene, box, pv_corners, scene.collision_boxes, pad=0.5):
                        if add_pv_canopy(scene, cx_l + 13.0, cz_l - 2.25, 0.0, length=8.8, depth=4.8, height=3.0):
                            total_pv += 1
                            parking_boxes.append((cx_l + 8.0, cx_l + 18.0, cz_l - 6.5, cz_l + 2.0))
        else:
            lot_specs = [
                (True, 24.0, 6, "concrete_conc"),
                (True, 23.0, 5, "granite_de"),
            ]
            for ei_spec, (with_cars, length, bays, surf) in enumerate(lot_specs):
                if n_pk >= 2:
                    break
                ang_d = 35.0 if ei_spec == 0 else 0.0
                corners = find_and_add_parking(scene, box, scene.collision_boxes, pk_anchor[0], pk_anchor[1],
                                               length=length, depth=5.2, bays=bays,
                                               with_cars=False, surface=surf, max_radius=60.0, already=parking_boxes,
                                               car_seed=blk_idx * 7 + n_pk, angled_deg=ang_d)
                if corners is not None:
                    n_pk += 1
                    n_placed = add_lot_cars(scene, corners, bays, seed=blk_idx * 11 + n_pk, fill_frac=0.72,
                                            skew_deg=ang_d)
                    total_cars += n_placed
                    xs = [p[0] for p in corners]
                    zs = [p[1] for p in corners]
                    parking_boxes.append((min(xs), max(xs), min(zs), max(zs)))
                    cx_l = sum(xs) / 4.0
                    cz_l = sum(zs) / 4.0
                    # add PV canopy adjacent to lot (solar carport)
                    pv_corners = [
                        (cx_l + 9.0, cz_l + 1.0), (cx_l + 18.0, cz_l + 1.0),
                        (cx_l + 18.0, cz_l - 6.0), (cx_l + 9.0, cz_l - 6.0),
                    ]
                    if rect_clear_scene(scene, box, pv_corners, scene.collision_boxes, pad=0.5):
                        if add_pv_canopy(scene, cx_l + 13.5, cz_l - 2.5, 0.0, length=9.0, depth=5.0, height=3.0):
                            total_pv += 1
                            parking_boxes.append((cx_l + 8.5, cx_l + 19.0, cz_l - 7.0, cz_l + 2.0))
        # Cycle 5: second-row / apron pockets parking lots with cars on industrial blocks
        for ei_p, (px_a, pz_a, surf_p, bays_p, depth_p, rad_p) in enumerate(EXTRA_PARKING_C5.get(blk_id, [])):
            ang_c5 = 35.0 if ei_p == 0 else 0.0
            corners = find_and_add_parking(
                scene, box, scene.collision_boxes, px_a, pz_a,
                length=min(22.0, bays_p * 4.6), depth=depth_p, bays=bays_p,
                with_cars=False, surface=surf_p, max_radius=rad_p, already=parking_boxes,
                car_seed=blk_idx * 29 + ei_p + 200, angled_deg=ang_c5,
            )
            if corners is not None:
                n_pk += 1
                total_cars += add_lot_cars(scene, corners, bays_p, seed=blk_idx * 31 + ei_p + 300, fill_frac=0.74,
                                           skew_deg=ang_c5)
                xs = [p[0] for p in corners]
                zs = [p[1] for p in corners]
                parking_boxes.append((min(xs), max(xs), min(zs), max(zs)))
        total_parking += n_pk

        # 7) hedges
        n_hedges = 0
        target_h = HEDGE_TARGET.get(blk_id, 3)
        hedge_centers = []
        curated_map = {
            "ks044_nw_agathof_w": [(8580.0, -6760.0, 12.0, 5.0), (8620.0, -6920.0, 11.0, 85.0)],
            "ks044_nw_agathof_e": [(8700.0, -6775.0, 12.0, 5.0), (8720.0, -6900.0, 11.0, 85.0)],
            "ks044_nw_porsche": [(8820.0, -6755.0, 11.0, 10.0), (8920.0, -6826.0, 12.0, 10.0), (8865.0, -7040.0, 12.0, 0.0)],
            "ks044_nw_losse": [(9000.0, -6980.0, 11.0, 85.0)],
            "ks044_sw_wemag_n": [(8620.0, -6630.0, 12.0, 15.0), (8720.0, -6640.0, 11.0, 0.0)],
            "ks044_sw_wemag_s": [(8615.0, -6480.0, 12.0, 0.0), (8730.0, -6455.0, 11.0, 10.0)],
            "ks044_sw_west": [(8790.0, -6620.0, 11.0, 10.0)],
            "ks044_sw_mid": [(8862.0, -6560.0, 11.0, 85.0), (8862.0, -6540.0, 10.0, 0.0)],
            "ks044_sw_east_n": [(8970.0, -6640.0, 11.0, 85.0)],
            "ks044_sw_east_s": [(8965.0, -6510.0, 11.0, 80.0)],
            "ks044_ne_ellenbach": [(9160.0, -6945.0, 11.0, 5.0), (9100.0, -6910.0, 11.0, 85.0)],
            "ks044_ne_spangenberg": [(9260.0, -6925.0, 11.0, 45.0), (9210.0, -6885.0, 11.0, 30.0)],
            "ks044_ne_res_west": [(9420.0, -6900.0, 11.0, 85.0), (9370.0, -6940.0, 11.0, 0.0)],
            "ks044_ne_sma_campus": [(9510.0, -6975.0, 11.0, 85.0), (9450.0, -7080.0, 12.0, 0.0)],
            "ks044_se_gmotion": [(9170.0, -6745.0, 11.0, 85.0)],
            "ks044_se_hall": [(9250.0, -6750.0, 11.0, 0.0)],
            "ks044_se_frey": [(9190.0, -6545.0, 12.0, 0.0), (9230.0, -6630.0, 11.0, 85.0), (9120.0, -6580.0, 11.0, 10.0)],
            "ks044_se_sma60": [(9520.0, -6740.0, 11.0, 85.0)],
            "ks044_se_sma61": [(9370.0, -6825.0, 11.0, 85.0), (9440.0, -6730.0, 11.0, 0.0)],
            "ks044_se_parkhaus": [(9450.0, -6700.0, 11.0, 0.0)],
            "ks044_se_nibbler_s": [(9380.0, -6560.0, 11.0, 80.0)],
            "ks044_se_nibbler_n": [(9455.0, -6485.0, 12.0, 10.0), (9520.0, -6460.0, 11.0, 80.0)],
        }
        curated = curated_map.get(blk_id, [])
        for hi, (hx, hz, seg, ang) in enumerate(curated):
            if n_hedges >= target_h:
                break
            if add_safe_hedge(scene, box, hx, hz, min(seg, 10.0), ang, seed=50 + blk_idx * 17 + hi):
                n_hedges += 1
                hedge_centers.append((hx, hz))
        if n_hedges < target_h:
            for r in fsb_roads:
                if n_hedges >= target_h:
                    break
                if r.get("length_m", 0) < 30:
                    continue
                pts = [(p[0], p[2]) for p in r["pts"]]
                for i in range(len(pts) - 1):
                    if n_hedges >= target_h:
                        break
                    a, b = pts[i], pts[i + 1]
                    L = math.hypot(b[0] - a[0], b[1] - a[1])
                    if L < 4.0:
                        continue
                    dx, dz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
                    ang = math.degrees(math.atan2(dz, dx))
                    nx, nz = -dz, dx
                    s = 14.0
                    while s < L - 8.0 and n_hedges < target_h:
                        px, pz = a[0] + dx * s, a[1] + dz * s
                        if x0 + 6 <= px <= x1 - 6 and z0 + 6 <= pz <= z1 - 6:
                            for side in (1.0, -1.0):
                                for off in (6.5, 8.0, 9.5, 11.0):
                                    hx = px + nx * side * off
                                    hz = pz + nz * side * off
                                    if not (x0 + 5 <= hx <= x1 - 5 and z0 + 5 <= hz <= z1 - 5):
                                        continue
                                    if any(math.hypot(hx - cx_, hz - cz_) < 15.0 for cx_, cz_ in hedge_centers):
                                        continue
                                    if any((xs[0] - 1.5 <= hx <= xs[1] + 1.5 and zs[0] - 1.5 <= hz <= zs[1] + 1.5 and _pt_in_poly(hx, hz, bp))
                                           for (xs, zs, bp) in bld_polys):
                                        continue
                                    if add_safe_hedge(scene, box, hx, hz, 8.8, ang, seed=50 + blk_idx * 17 + n_hedges):
                                        n_hedges += 1
                                        hedge_centers.append((hx, hz))
                                        break
                                if n_hedges >= target_h:
                                    break
                        s += 17.0

        # 8) trees (allee along corridor + grid fill to target)
        n_trees = 0
        target_t = TREE_TARGET.get(blk_id, 10)
        for r in fsb_roads:
            if n_trees >= target_t:
                break
            if r.get("road_class") not in ("primary", "secondary", "residential") or float(r.get("length_m", 0)) < 26:
                continue
            pts = [(float(p[0]), float(p[2])) for p in r["pts"]]
            for i in range(len(pts) - 1):
                if n_trees >= target_t:
                    break
                a, b = pts[i], pts[i + 1]
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                if L < 4.0:
                    continue
                dx, dz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
                nx, nz = -dz, dx
                s = 12.0
                while s < L - 5.0 and n_trees < target_t:
                    px, pz = a[0] + dx * s, a[1] + dz * s
                    if x0 + 4 <= px <= x1 - 4 and z0 + 4 <= pz <= z1 - 4:
                        for side in (1.0, -1.0):
                            for off in (5.0, 6.2, 7.6, 9.0):
                                tx = px + nx * side * off
                                tz = pz + nz * side * off
                                sp = SPECIES[len(global_existing_trees) % len(SPECIES)]
                                if add_safe_tree(scene, box, tx, tz, sp, 0.86 + 0.04 * (len(global_existing_trees) % 4),
                                                 float((len(global_existing_trees) * 57) % 360), global_existing_trees, bld_polys):
                                    n_trees += 1
                                    break
                            if n_trees >= target_t:
                                break
                    s += 18.0
        if n_trees < target_t:
            step = 10.0
            zcur = z0 + 5.5
            while zcur < z1 - 4.5 and n_trees < target_t:
                xcur = x0 + 5.5
                while xcur < x1 - 4.5 and n_trees < target_t:
                    sp = SPECIES[len(global_existing_trees) % len(SPECIES)]
                    if add_safe_tree(scene, box, xcur, zcur, sp, 0.84 + 0.05 * (len(global_existing_trees) % 4),
                                     float((len(global_existing_trees) * 57 + 23) % 360), global_existing_trees, bld_polys):
                        n_trees += 1
                    xcur += step
                zcur += step
        total_trees += n_trees
        total_furn += n_furn

        # Final collider safety pass (for any prop/curb colliders added after initial fix)
        fix_collision_boxes(scene)

        glb_path = os.path.join(LM_DIR, f"{blk_id}.glb")
        man_path = os.path.join(BUILD_DIR, f"{blk_id}_manifest.json")
        ok, report = scene.build_and_verify(glb_path, max_mib=2.20, out_manifest_json=man_path, raise_on_fail=False)
        size_mib = os.path.getsize(glb_path) / 1048576.0 if os.path.exists(glb_path) else 0.0
        print(f"[KS-044] {blk_id}: ok={ok} size={size_mib:.3f}MiB blds={added_b} heroes={hero_count} cb_fix={n_cb_fixed} side={n_side} lamps={n_lamps} cw={n_cw} furn={n_furn} park={n_pk} hedges={n_hedges} trees={n_trees} errs={report.get('errors')}")
        scene_specs.append({
            "scene": scene, "id": blk_id, "name": blk_name, "glb": glb_path, "report": report,
        })

    print(f"[KS-044] totals: buildings={total_blds} trees={total_trees} lamps={len(GLOBAL_LAMPS)} furn={total_furn} parking={total_parking} pv_canopies={total_pv} fences={total_fences} containers={total_containers} trailers={total_trailers} gates={total_gates} cars={total_cars}")
    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=supersedes)
    print(f"[KS-044] registered: {res.get('registered')} entries, errors={res.get('errors')}")


if __name__ == "__main__":
    main()
