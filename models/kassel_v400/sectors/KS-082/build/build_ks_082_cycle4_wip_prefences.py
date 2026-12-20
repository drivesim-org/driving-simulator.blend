#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-082 -- Waldau Gewerbe / GVZ & IKEA (Tier 3, Cycle 4 Builder)

Cycle 3 upgrades over Cycle 2:
  - 6 disjoint GLBs (IKEA hero, NW North, NW South, SW GVZ, SE West Retail, SE East A7)
    for budget headroom on both geometry and textures (all <= 2.20 MiB).
  - 35+ parked cars/vans across 18 forecourt parking lots on verified clear strips
    (IKEA, Hornbach, POCO, Autohof, GVZ, SW, IBIS) with manual car placement
    + parked semi-trailers at GVZ / retail loading aprons.
  - Glazed double-height entrance portals with projecting cantilevered canopies, steel
    posts and fascia signs on Hornbach, POCO, DEKRA and Ibis Budget front facades.
  - IKEA projecting blue/yellow logo cube on the main facade + tall yellow/blue roof
    billboard mast above the IKEA roof deck.
  - Recovered 3 remaining skipped LoD2 footprints via verified clear sub-rects
    (1lXlr, bj7E, aXO9; 150/151 placed, 1fsMV remains skipped on the A7 cut-slope).
  - 200+ mixed native trees (linden/oak/birch), galvanized yard security fencing runs
    along GVZ/retail aprons, tall forecourt floodlight masts at parking lots, extra
    bus stop NVV pylons, extra brand pylons, and solar/HVAC/skylight upgrades on medium
    halls (area 650-1600 m2).

Cycle 2 upgrades over Cycle 1:
  - True mixed native tree species (linden / oak / birch) persisted via tree_instances["species"];
    organic road-verge + jittered scatter placement (40 -> 140+ trees, no rigid grid columns).
  - Forecourt parking bays with parked German cars (IKEA, Hornbach, POCO, Autohof, GVZ, SW)
    plus curvature-safe granite sidewalk / curb / apron ribbons with rollback audit guard.
  - Deep 3D recessed window bands (surrounds + reveals + mullions), projecting cladding ribs,
    articulated loading-dock bays with cantilevered canopies & roll-up doors & bollards on
    GVZ mega-halls (Landefeld, Hornbach, POCO, Dierichs, Hempelmann, IKEA, etc.).
  - Enriched flat roofs: metallic corrugated deck overlay, HVAC arrays, raised skylight strips,
    solar panel banks, stair penthouses, roof vents, downspouts (scaled with roof area).
  - Recovered Cologne Truck Wash (Y2Rg) + way/1216366841; A7 Shell/Autohof canopy & high pylon
    signs, plus brand pylons for IKEA / Hornbach / POCO / Landefeld / Dierichs / Truck Wash.
  - Road-shoulder LED lamp rows, StVO traffic signs, bus shelters, furniture, trimmed hedges.

All building footprints are cleaned Hesse INSPIRE LoD2 / OSM polygons, pulled strictly clear of
live GM_ASPHALT so road_hits == 0. Strictly ASCII / English (zero Cyrillic).
"""
from __future__ import annotations

import numpy as _np_preloaded  # noqa: F401  (preload numpy before ksh alters sys.path)
import math
import os
import random
import sys

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
TOOLS_DIR = ROOT + "/models/kassel_v400/tools"
for _p in (
    ROOT + "/models/baunatal_redzone_v300",
    ROOT + "/models/baunatal_v300",
    TOOLS_DIR,
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import PIL  # noqa: F401
import PIL.Image  # noqa: F401
import PIL.ImageDraw  # noqa: F401
import PIL.ImageFont  # noqa: F401

import bpy  # noqa: F401
from mapkit import MapScene, furniture_de
from mapkit.terrain_math import footprint_min_ground_y, sample_road_or_ground_y_safe
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

SECTOR_ID = "KS-082"
SDIR = ROOT + "/models/kassel_v400/sectors/KS-082"
LANDMARK_OUT = ROOT + "/docs/game_assets/landmarks"
os.makedirs(LANDMARK_OUT, exist_ok=True)
SUPERSEDES = ["kassel_lohfeldener_ruessel_a7"]

# Sub-block definitions: contiguous disjoint domains (x0, x1, z0, z1)
BLOCKS = {
    "ikea_hero": {
        "title": "IKEA Kassel & Parkhaus Hero",
        "anchor": (8640.0, -2790.0),
        "domain": (8480.0, 8800.0, -2970.0, -2500.0),
        "radius": 440.0,
        "pid": 0,
        "tree_target": 44,
        "lamp_target": 12,
        "stvo_target": 8,
        "hedge_target": 3,
        "trailer_target": 3,
        "tractor_target": 0,
        "shelter_target": 2,
        "bld_budget": 7500,
    },
    "nw_north": {
        "title": "NW GVZ North & Hempelmann",
        "anchor": (8140.0, -2400.0),
        "domain": (7800.0, 8480.0, -2600.0, -2200.0),
        "radius": 450.0,
        "pid": 1,
        "tree_target": 40,
        "lamp_target": 10,
        "stvo_target": 7,
        "hedge_target": 2,
        "trailer_target": 5,
        "tractor_target": 0,
        "shelter_target": 2,
        "bld_budget": 5200,
    },
    "nw_south": {
        "title": "NW Gewerbe South & Dierichs",
        "anchor": (8140.0, -2785.0),
        "domain": (7800.0, 8480.0, -2970.0, -2600.0),
        "radius": 450.0,
        "pid": 2,
        "tree_target": 40,
        "lamp_target": 10,
        "stvo_target": 7,
        "hedge_target": 3,
        "trailer_target": 5,
        "tractor_target": 1,
        "shelter_target": 1,
        "bld_budget": 5400,
    },
    "sw_gvz_logistik": {
        "title": "SW GVZ Logistik & Landefeld",
        "anchor": (8140.0, -3285.0),
        "domain": (7800.0, 8480.0, -3600.0, -2970.0),
        "radius": 450.0,
        "pid": 3,
        "tree_target": 42,
        "lamp_target": 12,
        "stvo_target": 8,
        "hedge_target": 3,
        "trailer_target": 6,
        "tractor_target": 1,
        "shelter_target": 2,
        "bld_budget": 5800,
    },
    "se_west_retail": {
        "title": "SE West Landefeld & Autohof",
        "anchor": (8640.0, -2900.0),
        "domain": (8480.0, 8800.0, -3600.0, -2200.0),
        "radius": 720.0,
        "pid": 4,
        "tree_target": 42,
        "lamp_target": 12,
        "stvo_target": 8,
        "hedge_target": 3,
        "trailer_target": 5,
        "tractor_target": 1,
        "shelter_target": 2,
        "bld_budget": 6600,
    },
    "se_east_a7": {
        "title": "SE East Hornbach POCO & A7",
        "anchor": (8950.0, -2900.0),
        "domain": (8800.0, 9100.0, -3600.0, -2200.0),
        "radius": 720.0,
        "pid": 5,
        "tree_target": 44,
        "lamp_target": 12,
        "stvo_target": 8,
        "hedge_target": 3,
        "trailer_target": 6,
        "tractor_target": 1,
        "shelter_target": 2,
        "bld_budget": 6000,
    },
}

FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]

# Explicit architectural overrides by OSM / LoD2 id
HERO_OVERRIDES = {
    "Building_DEHE06180000tRZ8": dict(wall="IkeaBlueDE", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="IKEA", sign_bg=(9, 60, 146), sign_fg=(255, 218, 18)),
    "Building_DEHE06180000tRYZ": dict(wall="concrete_conc", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="PARKHAUS", sign_bg=(250, 205, 15), sign_fg=(18, 30, 70)),
    "Building_DEHE06180000tRYP": dict(wall="IndCladLight", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign=None),
    "way/26505960": dict(wall="HornbachGreyDE", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="HORNBACH", sign_bg=(232, 92, 14), sign_fg=(255, 255, 255)),
    "way/49939569": dict(wall="IndCladLight", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="POCO", sign_bg=(176, 24, 28), sign_fg=(255, 255, 255)),
    "way/991897163": dict(wall="IndCladCool", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="LANDEFELD", sign_bg=(16, 58, 122), sign_fg=(255, 255, 255)),
    "way/198563572": dict(wall="IndCladLight", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="KASSEL SUED", sign_bg=(30, 48, 82), sign_fg=(250, 250, 250)),
    "Building_DEHE06180000tRRt": dict(wall="IndCladCool", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="LOGISTIK", sign_bg=(24, 58, 96), sign_fg=(255, 255, 255)),
    "way/198873544": dict(wall="brick_red_de", roof="flat", roof_mat="concrete_conc", win_style="ribbon", sign="DIERICHS", sign_bg=(40, 44, 52), sign_fg=(250, 250, 250)),
    "way/992139714": dict(wall="IndCladLight", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="HEMPELMANN", sign_bg=(24, 66, 130), sign_fg=(255, 255, 255)),
    "Building_DEHE06180000tS0o": dict(wall="plaster_cream_de", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="BRILLUX", sign_bg=(210, 40, 40), sign_fg=(255, 255, 255)),
    "Building_DEHE06180000tRXZ": dict(wall="IndCladLight", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="HILTI", sign_bg=(196, 30, 38), sign_fg=(255, 255, 255)),
    "Building_DEHE06180000tRYH": dict(wall="plaster_cream_de", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="BULTHAUP", sign_bg=(26, 28, 32), sign_fg=(244, 244, 240)),
    "Building_DEHE06180000Y2S2": dict(wall="plaster_warm_de", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="AUTOHOF", sign_bg=(28, 46, 82), sign_fg=(255, 222, 30)),
    "way/198563622": dict(wall="IndCladCool", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="TECHNOFORM", sign_bg=(28, 92, 160), sign_fg=(255, 255, 255)),
    "way/198562236": dict(wall="IndCladLight", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="EHRHARDT", sign_bg=(32, 76, 150), sign_fg=(255, 255, 255)),
    "way/198563676": dict(wall="plaster_cream_de", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="IBIS BUDGET", sign_bg=(22, 44, 96), sign_fg=(255, 255, 255)),
    "way/198562429": dict(wall="plaster_cream_de", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="DEKRA", sign_bg=(30, 96, 60), sign_fg=(255, 255, 255)),
    "way/199001108": dict(wall="plaster_cream_de", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="RSE+", sign_bg=(32, 42, 64), sign_fg=(255, 255, 255)),
    "Building_DEHE06180000Y2Rg": dict(wall="IndCladCool", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="TRUCK WASH", sign_bg=(20, 60, 132), sign_fg=(255, 255, 255)),
    "Building_DEHE06180000tRQZ": dict(wall="IndCladCool", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign=None),
    "Building_DEHE06180001wQke": dict(wall="concrete_conc", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign=None),
    "relation/16241438": dict(wall="IndCladLight", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign=None),
    "way/130741881": dict(wall="IndCladCool", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign=None),
    "Building_DEHE06180000aY0F": dict(wall="IndCladWhite", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign=None),
    "way/198561799": dict(wall="IndCladLight", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign="SB-UNION", sign_bg=(22, 92, 52), sign_fg=(255, 255, 255)),
    "way/198873987": dict(wall="concrete_conc", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign=None),
    "way/975202572": dict(wall="IndCladCool", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign=None),
    "Building_DEHE06180000tS08": dict(wall="IndCladLight", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign=None),
    "way/1216366841": dict(wall="IndCladLight", roof="flat", roof_mat="IndRoofMetalLight", win_style="ribbon", sign=None),
}

# Explicit clear footprint overrides for previously skipped named buildings (cx, cz, hx, hy, yaw)
FP_RECTS = {
    # Cologne Truck Wash: verified clear 17.5 x 29.0 m rect inside LoD2 polygon
    "Building_DEHE06180000Y2Rg": (8827.75, -2232.5, 8.75, 14.5, 0.0),
    # way/1216366841 near N of Hornbach
    "way/1216366841": (8862.3, -3381.4, 4.4, 4.0, 0.0),
    # Cycle 3 recovered small clear sub-rects inside remaining skipped LoD2 footprints
    "Building_DEHE06180001lXlr": (8906.05, -2617.42, 2.0, 1.5, 70.0),
    "Building_DEHE06180000bj7E": (8485.95, -2300.32, 7.75, 1.0, 70.0),
    "Building_DEHE06180000aXO9": (9073.18, -3486.36, 1.5, 4.0, 10.0),
}

# Glazed entrance portal accents (building id -> accent mat key)
PORTAL_ACCENTS = {
    "way/26505960": "IndAccentOrange",    # Hornbach
    "way/49939569": "IndAccentRed",       # POCO
    "way/198562429": "IndAccentGreen",    # DEKRA
    "way/198563676": "IndAccentBlue",     # Ibis Budget
}

# Explicit forecourt parking lots (cx, cz, yaw, hx, hy, bays, cars) — all validated clear of
# live GM_ASPHALT, buildings and terrain slope <= 0.18 m.
EXPLICIT_LOTS = {
    "ikea_hero": [
        (8522.0, -2930.0, 0.0, 9.0, 4.0, 0.70),
        (8532.0, -2880.0, 90.0, 9.0, 4.0, 0.70),
        (8524.65, -2812.5, 90.0, 9.0, 4.0, 0.60),
        (8632.0, -2734.0, 0.0, 11.0, 4.0, 0.72),
        (8512.0, -2820.0, 90.0, 9.0, 4.0, 0.62),
        (8680.8, -2738.0, 0.0, 9.0, 4.0, 0.65),
        (8501.5, -2752.0, 0.0, 8.0, 3.6, 0.60),
        (8492.0, -2846.1, 0.0, 9.0, 4.0, 0.62),
    ],
    "nw_north": [
        (7878.0, -2255.0, 90.0, 8.0, 3.5, 0.72),
        (7884.0, -2489.0, 90.0, 8.0, 3.5, 0.72),
        (7948.5, -2328.0, 0.0, 8.0, 3.6, 0.62),
        (7950.0, -2476.0, 0.0, 9.0, 4.0, 0.65),
        (8104.0, -2343.1, 45.0, 9.0, 4.0, 0.62),
    ],
    "nw_south": [
        (8164.0, -2768.0, 0.0, 16.0, 5.0, 0.65),
        (8040.0, -2708.0, 0.0, 9.0, 4.0, 0.62),
        (8284.0, -2620.0, 0.0, 10.0, 4.5, 0.62),
        (8400.0, -2780.0, 10.0, 9.0, 4.0, 0.62),
        (8093.1, -2654.0, 0.0, 9.0, 4.0, 0.60),
        (8184.0, -2792.3, 0.0, 9.0, 4.0, 0.60),
        (8302.0, -2700.0, 45.0, 9.0, 4.0, 0.60),
        (8424.0, -2808.4, 0.0, 9.0, 4.0, 0.60),
    ],
    "sw_gvz_logistik": [
        (7812.0, -3550.0, 0.0, 9.0, 4.0, 0.62),
        (7905.0, -3501.0, 0.0, 9.0, 4.0, 0.62),
        (8276.0, -3163.0, 110.0, 9.0, 4.0, 0.60),
        (7902.0, -3190.0, 110.0, 9.0, 4.0, 0.60),
        (8227.7, -3216.0, 0.0, 9.0, 4.0, 0.60),
        (8348.5, -3428.0, 45.0, 8.0, 3.6, 0.60),
        (8048.5, -3122.0, 135.0, 9.0, 4.0, 0.60),
    ],
    "se_west_retail": [
        (8656.0, -3198.0, 20.0, 9.0, 4.0, 0.65),
        (8641.0, -3565.0, 0.0, 9.0, 4.0, 0.60),
        (8720.0, -2284.0, 0.0, 10.5, 4.0, 0.72),
        (8749.0, -2287.0, 0.0, 10.5, 4.0, 0.66),
        (8624.0, -3377.0, 0.0, 8.0, 3.5, 0.62),
        (8588.0, -3431.0, 0.0, 8.0, 3.5, 0.62),
        (8716.0, -2326.9, 0.0, 9.0, 4.0, 0.64),
        (8659.2, -2308.0, 0.0, 9.0, 4.0, 0.62),
        (8734.0, -3150.0, 0.0, 9.0, 4.0, 0.62),
        (8674.0, -3541.6, 135.0, 8.0, 3.6, 0.60),
        (8544.0, -3367.7, 110.0, 9.0, 4.0, 0.60),
    ],
    "se_east_a7": [
        (8895.0, -3131.0, 64.0, 10.5, 4.0, 0.66),
        (8855.0, -3565.0, 0.0, 9.0, 4.0, 0.62),
        (8891.0, -2901.0, 0.0, 9.0, 4.0, 0.68),
        (8894.0, -2940.0, 0.0, 9.0, 4.0, 0.68),
        (9024.0, -2914.0, 0.0, 9.0, 4.0, 0.64),
        (8860.0, -2893.0, 0.0, 9.5, 4.0, 0.66),
        (8904.0, -2929.0, 0.0, 9.5, 4.0, 0.66),
        (8860.0, -3049.0, 60.0, 9.5, 4.0, 0.68),
        (8992.0, -2897.0, 30.0, 9.5, 4.0, 0.64),
        (8898.0, -2960.0, 0.0, 8.0, 3.6, 0.62),
        (8914.6, -2900.0, 135.0, 8.0, 3.6, 0.62),
        (8896.0, -3080.0, 135.0, 9.0, 4.0, 0.64),
        (8972.0, -2891.5, 90.0, 9.0, 4.0, 0.62),
    ],
}

# Validated clear semi-trailer loading apron spots (cx, cz, yaw_deg)
EXPLICIT_TRAILERS = {
    "ikea_hero": [(8611.3, -2875.0, 120.0), (8511.0, -2757.1, 60.0)],
    "nw_north": [(7985.0, -2578.7, 0.0), (7850.0, -2470.0, 0.0)],
    "nw_south": [(7904.0, -2817.1, 0.0), (8180.0, -2790.0, 0.0), (8365.9, -2884.1, 120.0)],
    "sw_gvz_logistik": [(7840.0, -3450.0, 120.0), (8100.0, -3480.0, 30.0), (8374.3, -3167.6, 60.0)],
    "se_west_retail": [(8495.4, -3160.0, 120.0), (8679.4, -3121.7, 60.0), (8640.0, -3230.0, 90.0),
                       (8745.0, -3360.0, 30.0), (8704.0, -3497.1, 0.0)],
    "se_east_a7": [(8881.5, -3155.2, 30.0), (8821.5, -3245.2, 30.0), (8884.1, -3075.9, 150.0),
                   (8910.0, -2910.0, 0.0), (8911.3, -3345.0, 150.0), (8848.5, -3524.8, 0.0)],
}

# Validated galvanized yard fence line segments (ax, az, bx, bz)
EXPLICIT_FENCES = {
    "ikea_hero": [(8660.0, -2945.7, 8642.6, -2935.7), (8735.7, -2623.2, 8735.7, -2595.2), (8582.0, -2554.7, 8610.0, -2554.7)],
    "nw_north": [(8120.5, -2398.6, 8140.5, -2398.6), (7875.1, -2568.8, 7865.1, -2551.5), (7892.5, -2262.1, 7882.5, -2244.8)],
    "nw_south": [(8018.9, -2906.3, 7998.1, -2894.3), (7864.6, -2952.0, 7888.6, -2952.0), (8220.4, -2685.8, 8234.4, -2661.5)],
    "sw_gvz_logistik": [(8187.9, -3318.7, 8207.9, -3318.7), (8216.9, -3408.3, 8226.9, -3391.0), (8440.0, -3531.3, 8460.8, -3519.3)],
    "se_west_retail": [(8505.3, -3563.3, 8533.3, -3563.3), (8560.9, -2377.1, 8546.9, -2352.8), (8488.2, -3362.7, 8509.0, -3350.7)],
    "se_east_a7": [(8823.0, -2616.1, 8846.2, -2630.1), (9018.8, -2306.4, 9036.1, -2296.4), (9066.5, -2386.9, 9087.3, -2398.9)],
}

# Validated extra bus-stop NVV pylon coordinates near official OSM transit stops
EXTRA_STOPS = {
    "ikea_hero": [(8557.8, -2732.8), (8537.1, -2733.1)],
    "nw_north": [(8120.9, -2446.6), (8349.2, -2308.5)],
    "nw_south": [(8475.7, -2921.5)],
    "sw_gvz_logistik": [(7957.9, -3189.5), (8275.2, -3070.8)],
    "se_west_retail": [(8677.8, -2269.8)],
    "se_east_a7": [(8940.8, -3061.5), (8874.6, -3045.9)],
}


def _trailer_spot_ok(sc, cx, cz, yaw, bld_polys, placed_rects, avoid_pts, hx=6.45, hy=1.3, pad=0.45):
    rad = math.radians(yaw)
    ca, sa = math.cos(rad), math.sin(rad)
    ys = []
    for iu in (-2, -1, 0, 1, 2):
        for iv in (-1, 0, 1):
            u = iu * hx * 0.5
            v = iv * hy
            wx = cx + u * ca - v * sa
            wz = cz + u * sa + v * ca
            for dx, dz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad)):
                if sc.is_asphalt(wx + dx, wz + dz):
                    return False
            for poly in bld_polys:
                if _dist_to_poly(wx, wz, poly) < 1.05:
                    return False
            if _in_any_rect(wx, wz, placed_rects, pad=1.5):
                return False
            for ax, az, ar in avoid_pts:
                if math.hypot(wx - ax, wz - az) < ar + 1.0:
                    return False
            ys.append(float(sc.fsb.hgt_at(wx, wz)))
    return (max(ys) - min(ys)) <= 0.30


def _add_semi_trailer(sc, cx, cz, yaw_deg, length=12.5, width=2.5, height=4.02):
    """Low-poly grounded European semi-trailer (box, chassis, landing legs, bogie wheels, rear doors)."""
    yaw = math.radians(float(yaw_deg))
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    ys = []
    for su in (-0.45, 0.0, 0.45):
        for sv in (-0.9, 0.0, 0.9):
            ys.append(float(sample_road_or_ground_y_safe(sc.fsb, cx + ux * su * length + vx * sv, cz + uz * su * length + vz * sv)))
    gy = min(ys) - 0.02
    # Landing legs (buried skirt) + chassis beams
    for sv in (-0.82, 0.82):
        lx = cx + ux * 2.6 + vx * sv
        lz = cz + uz * 2.6 + vz * sv
        _box_oriented(sc, lx, lz, yaw_deg, 0.09, 0.09, gy - 0.35, gy + 1.18, "TrailerDarkDE")
    _box_oriented(sc, cx, cz, yaw_deg, length * 0.5 - 0.25, width * 0.5 - 0.24, gy + 1.02, gy + 1.28, "TrailerDarkDE")
    # Bogie tyre blocks seated flush on ground (rear triple-axle look)
    for wu in (length * 0.5 - 2.05, length * 0.5 - 3.05):
        _box_oriented(sc, cx - ux * wu, cz - uz * wu, yaw_deg, 0.46, width * 0.5 - 0.04, gy - 0.25, gy + 1.02, "IndTrimDark")
    # Rear underride bar + box body + roof cap + rear door frame
    _box_oriented(sc, cx - ux * (length * 0.5 - 0.08), cz - uz * (length * 0.5 - 0.08), yaw_deg, 0.07, width * 0.5 - 0.22, gy + 0.56, gy + 0.80, "TrailerDarkDE")
    _box_oriented(sc, cx, cz, yaw_deg, length * 0.5, width * 0.5, gy + 1.28, gy + height, "TrailerWhiteDE", uv_scale=2.0)
    _box_oriented(sc, cx, cz, yaw_deg, length * 0.5 + 0.03, width * 0.5 + 0.03, gy + height, gy + height + 0.09, "TrailerDarkDE")
    _box_oriented(sc, cx - ux * (length * 0.5 + 0.03), cz - uz * (length * 0.5 + 0.03), yaw_deg, 0.04, width * 0.5 - 0.13, gy + 1.42, gy + height - 0.06, "TrailerDarkDE")
    # Side accent stripe
    for sv in (-1.0, 1.0):
        sx = cx + vx * sv * (width * 0.5 + 0.015)
        sz = cz + vz * sv * (width * 0.5 + 0.015)
        _box_oriented(sc, sx, sz, yaw_deg, length * 0.5 - 0.3, 0.02, gy + 2.0, gy + 2.32, "IndAccentBlue" if sv > 0 else "IndAccentRed")
    sc.register_collision_box(
        f"{sc.name}_trailer_{len(sc.collision_boxes) + 1:02d}", "trailer",
        cx, cz, length, width, float(yaw_deg), gy, height,
    )
    return True


def _add_yard_fence(sc, p0, p1, height=1.85):
    """Galvanized industrial security fence: posts, top/bottom rails, double-sided mesh panels."""
    ax, az = float(p0[0]), float(p0[1])
    bx, bz = float(p1[0]), float(p1[1])
    seg = math.hypot(bx - ax, bz - az)
    if seg < 3.0:
        return False
    dx, dz = (bx - ax) / seg, (bz - az) / seg
    nx, nz = -dz, dx
    yaw = math.degrees(math.atan2(dz, dx))
    # Mesh fabric panel (two thin quads back-to-back for visibility)
    for off in (0.018, -0.018):
        qa = (ax + nx * off, 0.0, az + nz * off)
        qb = (bx + nx * off, 0.0, bz + nz * off)
        ya = float(sample_road_or_ground_y_safe(sc.fsb, ax + nx * off, az + nz * off))
        yb = float(sample_road_or_ground_y_safe(sc.fsb, bx + nx * off, bz + nz * off))
        _quad_world(sc, (qa[0], ya + 0.14, qa[2]), (qb[0], yb + 0.14, qb[2]),
                    (qb[0], yb + height - 0.06, qb[2]), (qa[0], ya + height - 0.06, qa[2]),
                    "FenceGalvDE", outward_w=(nx * (1 if off > 0 else -1), 0.0, nz * (1 if off > 0 else -1)), uv_scale=1.5)
    # Top & bottom rails (thin box segments along line)
    midx, midz = 0.5 * (ax + bx), 0.5 * (az + bz)
    gmid = float(sample_road_or_ground_y_safe(sc.fsb, midx, midz))
    _box_oriented(sc, midx, midz, yaw, seg * 0.5, 0.035, gmid + height - 0.10, gmid + height - 0.02, "GalvSteelDE")
    _box_oriented(sc, midx, midz, yaw, seg * 0.5, 0.035, gmid + 0.12, gmid + 0.20, "GalvSteelDE")
    # Vertical posts every ~2.5 m (buried -0.42 m)
    n_posts = max(2, int(round(seg / 2.5)))
    for k in range(n_posts + 1):
        t = k / float(n_posts)
        px = ax + (bx - ax) * t
        pz = az + (bz - az) * t
        gy = float(sample_road_or_ground_y_safe(sc.fsb, px, pz))
        _box_oriented(sc, px, pz, yaw, 0.06, 0.06, gy - 0.40, gy + height + 0.06, "GalvSteelDE")
    sc.register_collision_box(
        f"{sc.name}_fence_{len(sc.collision_boxes) + 1:02d}", "fence",
        midx, midz, seg, 0.16, float(yaw), gmid, height,
    )
    return True


def _mast_spot_ok(sc, mx, mz, block_bbox, code, bld_polys, placed_rects, global_pts):
    if not _in_block(mx, mz, block_bbox, code, pad=1.5):
        return False
    if sc.is_asphalt(mx, mz):
        return False
    for ai in range(8):
        ang = ai * math.tau / 8.0
        for rr in (0.35, 0.65):
            if sc.is_asphalt(mx + math.cos(ang) * rr, mz + math.sin(ang) * rr):
                return False
    if _in_any_rect(mx, mz, placed_rects, pad=0.45):
        return False
    for poly in bld_polys:
        if _dist_to_poly(mx, mz, poly) < 1.2:
            return False
    for gx, gz, gk in global_pts:
        if gk in ("lamp", "pylon", "mast", "shelter", "trailer") and math.hypot(mx - gx, mz - gz) < 5.0:
            return False
        if gk == "fence" and math.hypot(mx - gx, mz - gz) < 2.2:
            return False
    ys = [float(sc.fsb.hgt_at(mx + dx, mz + dz)) for dx, dz in ((0, 0), (0.7, 0), (-0.7, 0), (0, 0.7), (0, -0.7))]
    return (max(ys) - min(ys)) <= 0.30


def _add_flood_mast(sc, mx, mz, height=8.8):
    """Tall galvanized forecourt floodlight mast: base plinth, pole, crossarm with 2 LED heads."""
    try:
        gy = float(footprint_min_ground_y(sc.fsb, mx, mz, footprint_r=0.65))
    except Exception:
        gy = float(sc.fsb.hgt_at(mx, mz))
    _box_oriented(sc, mx, mz, 0.0, 0.30, 0.30, gy - 0.45, gy + 0.34, "concrete_conc", uv_scale=1.0)
    _cyl_world(sc, mx, mz, gy - 0.30, gy + height, 0.095, "GalvSteelDE", segs=8, cap_top=True)
    _box_oriented(sc, mx, mz, 0.0, 0.95, 0.05, gy + height - 0.05, gy + height + 0.05, "GalvSteelDE")
    for sgn in (-0.72, 0.72):
        _box_oriented(sc, mx + sgn, mz, 0.0, 0.28, 0.18, gy + height - 0.20, gy + height - 0.02, "IndTrimDark")
        _box_oriented(sc, mx + sgn, mz, 0.0, 0.22, 0.13, gy + height - 0.23, gy + height - 0.19, "MastLampDE")
    return True


def _fence_line_ok(sc, p0, p1, bld_polys, placed_rects, avoid_pts):
    ax, az = float(p0[0]), float(p0[1])
    bx, bz = float(p1[0]), float(p1[1])
    L = math.hypot(bx - ax, bz - az)
    if L < 5.0 or L > 42.0:
        return False
    n = max(4, int(math.ceil(L / 1.0)))
    dx, dz = (bx - ax) / L, (bz - az) / L
    nx, nz = -dz, dx
    ys = []
    for k in range(n + 1):
        t = k / float(n)
        px = ax + (bx - ax) * t
        pz = az + (bz - az) * t
        for off in (0.0, 0.7, -0.7):
            if sc.is_asphalt(px + nx * off, pz + nz * off):
                return False
        for poly in bld_polys:
            if _dist_to_poly(px, pz, poly) < 0.85:
                return False
        if _in_any_rect(px, pz, placed_rects, pad=0.7):
            return False
        for qx, qz, qr in avoid_pts:
            if math.hypot(px - qx, pz - qz) < qr + 0.6:
                return False
        ys.append(float(sc.fsb.hgt_at(px, pz)))
    return (max(ys) - min(ys)) <= 0.35


def _portal_uc_for(fr, area):
    """Return (center_u, gap_len) of the widest dock-free interval on a hall face."""
    L = float(fr["L"])
    if area >= 450.0 and L >= 14.0:
        is_mega = area >= 1600.0
        margin = min(5.0, max(2.7, L * 0.12))
        usable = max(4.0, L - 2.0 * margin)
        nd = 4 if (is_mega and L >= 55.0) else (3 if L >= 30.0 else 2)
        dw = min(3.2, max(2.3, usable / nd * 0.36))
        docks = [margin + usable * ((k + 0.5) / nd) for k in range(nd)]
    else:
        dw = 3.0
        docks = []
    occ = [0.0]
    for c in docks:
        occ.append(c - dw * 0.5 - 0.55)
        occ.append(c + dw * 0.5 + 0.55)
    occ.append(L)
    occ.sort()
    best = (0.0, 0.0)
    for a, b in zip(occ, occ[1:]):
        if b - a > best[1] - best[0]:
            best = (a, b)
    return 0.5 * (best[0] + best[1]), best[1] - best[0]


def _add_portal(sc, bh, fr, uc, accent, sign_mat=None, gmin=0.0, max_w=None):
    """Glazed double-height entrance portal with projecting canopy, steel posts and optional fascia sign."""
    L = float(fr["L"])
    yb = float(fr["y_base"])
    yt = float(fr["y_top"])
    pw = min(7.6, max(5.2, L * 0.11))
    if max_w is not None:
        pw = min(pw, max(3.6, float(max_w)))
    ph = min(4.5, max(3.1, (yt - yb) * 0.46))
    # Determine local ground under portal front
    fx = _face_pt(fr, uc, 0.0, 0.8)
    try:
        gy = max(float(sc.fsb.hgt_at(fx[0], fx[2])), gmin)
    except Exception:
        gy = gmin
    y0 = gy + 0.18
    y1 = min(yt - 1.4, y0 + ph)
    if y1 - y0 < 2.2:
        return False
    nx, nz = float(fr["nx"]), float(fr["nz"])
    # Glazing with dark frames + mullions
    _emit_face_front(sc, fr, uc - pw * 0.5, uc + pw * 0.5, y0, y1, 0.06, "THA7WindowAtlasDE", uv_scale=0.45)
    nm = max(3, int(round(pw / 1.55)))
    for k in range(nm + 1):
        u = uc - pw * 0.5 + pw * k / nm
        _emit_face_front(sc, fr, u - 0.065, u + 0.065, y0, y1, 0.12, "DarkMetalFrameDE")
    _emit_face_front(sc, fr, uc - pw * 0.5 - 0.08, uc + pw * 0.5 + 0.08, y1, y1 + 0.15, 0.14, accent)
    _emit_face_front(sc, fr, uc - pw * 0.5 - 0.08, uc + pw * 0.5 + 0.08, y0 - 0.12, y0, 0.14, "DarkMetalFrameDE")
    # Accent side pilasters
    for sgn in (-1.0, 1.0):
        u = uc + sgn * (pw * 0.5 + 0.22)
        _emit_face_front(sc, fr, u - 0.22, u + 0.22, y0 - 0.15, y1 + 0.32, 0.20, accent)
    # Projecting canopy slab + underside + front fascia
    proj = 2.1
    yc = y1 + 0.28
    if yc + 0.30 < yt - 0.65 and not _portal_over_asphalt(sc, fr, uc, pw, proj):
        cu0, cu1 = uc - pw * 0.5 - 0.35, uc + pw * 0.5 + 0.35
        _emit_face_front(sc, fr, cu0, cu1, yc, yc + 0.20, proj, accent, uv_scale=0.5)
        _quad_world(sc, _face_pt(fr, cu0, yc + 0.20, 0.02), _face_pt(fr, cu1, yc + 0.20, 0.02),
                    _face_pt(fr, cu1, yc + 0.20, proj), _face_pt(fr, cu0, yc + 0.20, proj),
                    "IndTrimLight", outward_w=(0.0, 1.0, 0.0), uv_scale=0.5, force_up=True)
        _quad_world(sc, _face_pt(fr, cu0, yc, 0.02), _face_pt(fr, cu1, yc, 0.02),
                    _face_pt(fr, cu1, yc, proj), _face_pt(fr, cu0, yc, proj),
                    "DarkMetalFrameDE", outward_w=(0.0, -1.0, 0.0), uv_scale=0.5)
        # 2 steel support posts at front corners of canopy (grounded)
        for sgn in (-1.0, 1.0):
            pt = _face_pt(fr, uc + sgn * (pw * 0.5 - 0.15), 0.0, proj - 0.18)
            if not sc.is_asphalt(pt[0], pt[2]):
                try:
                    pgy = float(sc.fsb.hgt_at(pt[0], pt[2]))
                except Exception:
                    pgy = gy
                _cyl_world(sc, pt[0], pt[2], pgy - 0.30, yc + 0.04, 0.085, "GalvSteelDE", segs=8, cap_top=True)
    # Fascia sign above canopy
    if sign_mat:
        sw = min(pw * 1.45, L * 0.30, 12.0)
        sh = min(1.9, max(1.15, sw / 6.0))
        sy = min(yt - 0.8 - sh * 0.5, yc + 0.55 + sh * 0.5)
        if sy - sh * 0.5 > yc - 0.1:
            _emit_sign(sc, fr, uc, sy, sw, sh, sign_mat, d=0.26)
    return True


def _portal_over_asphalt(sc, fr, uc, pw, proj):
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        for dd in (0.5, 1.3, proj):
            px = _face_pt(fr, uc - pw * 0.5 + pw * t, 0.0, dd)
            if sc.is_asphalt(px[0], px[2]):
                return True
    return False


def _add_ikea_logo_cube(sc, bh, main_fr, ov):
    """Projecting iconic blue/yellow IKEA logo cube on the main facade + roof billboard mast."""
    L = float(main_fr["L"])
    yt = float(main_fr["y_top"])
    sign_mat = ov.get("_sign_mat")
    if not sign_mat or L < 22.0:
        return False
    uc = L * 0.16
    yc = yt - 0.35
    hx, hy, hz = 2.9, 1.25, 2.2
    d0, d1 = 0.15, 0.15 + 2.0 * hy
    ux, uz = float(main_fr["ux"]), float(main_fr["uz"])
    nx, nz = float(main_fr["nx"]), float(main_fr["nz"])
    # Front face + blue power logo
    _emit_face_front(sc, main_fr, uc - hx, uc + hx, yc - hz, yc + hz, d1, "IkeaBlueDE", uv_scale=0.5)
    pfront = _face_pt(main_fr, uc, yc, d1 + 0.05)
    _sign_quad(sc, pfront[0], yc, pfront[2], nx, nz, 1.86 * hx, 1.12 * hz, sign_mat)
    # Side faces (left/right)
    for sgn in (-1.0, 1.0):
        u = uc + sgn * hx
        a = _face_pt(main_fr, u, yc - hz, d0)
        b = _face_pt(main_fr, u, yc - hz, d1)
        c = _face_pt(main_fr, u, yc + hz, d1)
        d = _face_pt(main_fr, u, yc + hz, d0)
        _quad_world(sc, a, b, c, d, "IkeaBlueDE", outward_w=(ux * sgn, 0.0, uz * sgn), uv_scale=0.5)
        # side logo boards
        pt = _face_pt(main_fr, u + sgn * 0.05, yc, 0.5 * (d0 + d1))
        _sign_quad(sc, pt[0], yc, pt[2], ux * sgn, uz * sgn, 1.9 * hy, 1.25 * hz, sign_mat)
    # Top & bottom faces
    _quad_world(sc, _face_pt(main_fr, uc - hx, yc + hz, d0), _face_pt(main_fr, uc + hx, yc + hz, d0),
                _face_pt(main_fr, uc + hx, yc + hz, d1), _face_pt(main_fr, uc - hx, yc + hz, d1),
                "IkeaBlueDarkDE", outward_w=(0.0, 1.0, 0.0), uv_scale=0.5, force_up=True)
    _quad_world(sc, _face_pt(main_fr, uc - hx, yc - hz, d0), _face_pt(main_fr, uc + hx, yc - hz, d0),
                _face_pt(main_fr, uc + hx, yc - hz, d1), _face_pt(main_fr, uc - hx, yc - hz, d1),
                "IkeaBlueDarkDE", outward_w=(0.0, -1.0, 0.0), uv_scale=0.5)
    return True


def _add_ikea_roof_mast(sc, bh):
    """Tall yellow/blue rooftop IKEA pennant/billboard mast on the south-west roof corner (grounded on deck)."""
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    cx0 = sum(p[0] for p in fp) / len(fp)
    cz0 = sum(p[1] for p in fp) / len(fp)
    deck_y = float(bh.eave_y) + 0.16
    placed = []
    spot = _try_place_roof_box(cx0 - 24.0, cz0 + 30.0, fp, placed, 1.6, 1.6, 0.0, margin=2.2)
    if spot is None:
        spot = _try_place_roof_box(cx0, cz0, fp, placed, 1.6, 1.6, 0.0, margin=2.2)
    if spot is None:
        return False
    mx, mz = spot
    mast_h = 8.4
    # Yellow base box + twin galvanized posts + cross truss
    _box_oriented(sc, mx, mz, 0.0, 1.5, 1.1, deck_y - 0.05, deck_y + 0.75, "IkeaBlueDE", uv_scale=1.0)
    for sx in (-1.15, 1.15):
        _cyl_world(sc, mx + sx, mz, deck_y - 0.05, deck_y + mast_h, 0.11, "GalvSteelDE", segs=8, cap_top=True)
    for yy in (deck_y + 3.0, deck_y + 5.6, deck_y + mast_h - 0.15):
        _box_oriented(sc, mx, mz, 0.0, 1.25, 0.07, yy - 0.07, yy + 0.07, "GalvSteelDE")
    # Large double-sided yellow IKEA billboard on the mast (facing E/W and N/S)
    key = sc.mat_bank.make_shop_sign_tex("IKEA", bg_rgb=(250, 205, 15), fg_rgb=(9, 60, 146))
    bw, bh_ = 5.4, 2.9
    yc = deck_y + mast_h - 1.45
    _box_oriented(sc, mx, mz, 0.0, bw * 0.5 + 0.10, 0.14, yc - bh_ * 0.5 - 0.10, yc + bh_ * 0.5 + 0.10, "IkeaBlueDarkDE", uv_scale=0.5)
    for sgn in (1.0, -1.0):
        _sign_quad(sc, mx, yc, mz + sgn * 0.16, 0.0, sgn, bw, bh_, key)
    return True


def _place_extra_stops(sc, code, coords, bld_polys, placed_rects, global_pts, budget):
    """Place additional NVV stop pylons near verified OSM bus stop coordinates."""
    added = 0
    for (tx, tz) in coords:
        spot = None
        for rad in (0.0, 5.0, 9.0, 14.0):
            if spot is not None:
                break
            for ang in range(0, 360, 45):
                px = tx + math.cos(math.radians(ang)) * rad
                pz = tz + math.sin(math.radians(ang)) * rad
                if sc.is_asphalt(px, pz):
                    continue
                ok = True
                for ai in range(8):
                    aa = ai * math.tau / 8.0
                    for rr in (0.8, 1.5):
                        if sc.is_asphalt(px + math.cos(aa) * rr, pz + math.sin(aa) * rr):
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    continue
                if any(_dist_to_poly(px, pz, poly) < 2.0 for poly in bld_polys):
                    continue
                if _in_any_rect(px, pz, placed_rects, pad=1.2):
                    continue
                if any(math.hypot(px - qx, pz - qz) < 4.5 for qx, qz, _k in global_pts):
                    continue
                ys = [float(sc.fsb.hgt_at(px + dx, pz + dz)) for dx, dz in ((0, 0), (1.0, 0), (-1.0, 0), (0, 1.0), (0, -1.0))]
                if max(ys) - min(ys) > 0.34:
                    continue
                spot = (px, pz, min(ys) - 0.02)
                break
        if spot is None:
            continue
        v0 = len(sc.mesh.verts)
        try:
            furniture_de.add_nvv_stop_pylon(sc, (round(spot[0], 2), round(spot[1], 2)), yaw=float((added * 73) % 360), base_y=spot[2])
            added += 1
            budget[0] -= (len(sc.mesh.verts) - v0)
            global_pts.append((spot[0], spot[1], "nvv"))
        except Exception as e:
            print(f"[KS-082] WARN NVV stop pylon failed: {e}")
    return added


NAMED_DETAIL_IDS = {
    "way/991897163", "way/26505960", "way/49939569", "way/198873544", "way/992139714",
    "Building_DEHE06180000Y2Rg", "Building_DEHE06180000Y2S2", "way/198561799",
}


def _block_of(cx: float, cz: float) -> str:
    if 8480.0 <= cx < 8800.0 and -2970.0 <= cz < -2500.0:
        return "ikea_hero"
    if cx < 8480.0:
        if cz >= -2600.0:
            return "nw_north"
        if cz >= -2970.0:
            return "nw_south"
        return "sw_gvz_logistik"
    return "se_west_retail" if cx < 8800.0 else "se_east_a7"


def _in_block(px: float, pz: float, block_bbox, code: str, pad: float = 0.0) -> bool:
    x0, x1, z0, z1 = block_bbox
    if not (x0 + pad <= px <= x1 - pad and z0 + pad <= pz <= z1 - pad):
        return False
    if code == "se_west_retail":
        if 8480.0 <= px <= 8800.0 and -2970.0 <= pz <= -2500.0:
            return False
    return True


# ---------------------------------------------------------------------------
# Geometry / math helpers
# ---------------------------------------------------------------------------

def _poly_area(pts) -> float:
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return abs(s) * 0.5


def _poly_signed(pts) -> float:
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def _pt_in_poly(px: float, pz: float, pl) -> bool:
    ins = False
    m = len(pl)
    j = m - 1
    for i in range(m):
        xi, zi = pl[i]
        xj, zj = pl[j]
        if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / ((zj - zi) or 1e-9) + xi):
            ins = not ins
        j = i
    return ins


def _dist_point_seg(px, pz, ax, az, bx, bz) -> float:
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    if L2 < 1e-9:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
    return math.hypot(px - (ax + dx * t), pz - (az + dz * t))


def _dist_to_poly(px, pz, pl) -> float:
    if _pt_in_poly(px, pz, pl):
        return 0.0
    d = 1e18
    n = len(pl)
    for i in range(n):
        a = pl[i]
        b = pl[(i + 1) % n]
        d = min(d, _dist_point_seg(px, pz, a[0], a[1], b[0], b[1]))
    return d


def _triangulate_poly(pts):
    """Ear-clipping triangulation of a simple 2D polygon [(x,z), ...] -> list of index triples."""
    n = len(pts)
    if n < 3:
        return []
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    idx = list(range(n))
    if area < 0:
        idx.reverse()

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def pt_in_tri(p, a, b, c):
        d1 = cross(a, b, p)
        d2 = cross(b, c, p)
        d3 = cross(c, a, p)
        neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
        pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
        return not (neg and pos)

    tris = []
    guard = 0
    while len(idx) > 3 and guard < n * n + 16:
        guard += 1
        m = len(idx)
        ear = False
        for k in range(m):
            i0, i1, i2 = idx[(k - 1) % m], idx[k], idx[(k + 1) % m]
            a, b, c = pts[i0], pts[i1], pts[i2]
            if cross(a, b, c) <= 1e-7:
                continue
            ok = True
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                if pt_in_tri(pts[j], a, b, c):
                    ok = False
                    break
            if ok:
                tris.append((i0, i1, i2))
                idx.pop(k)
                ear = True
                break
        if not ear:
            break
    if len(idx) == 3:
        tris.append((idx[0], idx[1], idx[2]))
    return tris


def _collision_hits_asphalt(sc, corners) -> bool:
    arr = [(float(p[0]), float(p[1])) for p in corners]
    n = len(arr)
    best = None
    for i in range(n):
        dx = arr[(i + 1) % n][0] - arr[i][0]
        dz = arr[(i + 1) % n][1] - arr[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in arr]
        pv = [p[0] * vx + p[1] * vz for p in arr]
        u0, u1, v0, v1 = min(pu), max(pu), min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        if best is None or lu * lv < best[0]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.degrees(math.atan2(uz, ux))
                best = (lu * lv, cx, cz, lu, lv, yaw)
            else:
                yaw = math.degrees(math.atan2(vz, vx))
                best = (lu * lv, cx, cz, lv, lu, yaw)
    if best is None:
        return False
    _, cx, cz, L, W, yaw = best
    rad = math.radians(yaw)
    ca, sa = math.cos(rad), math.sin(rad)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = cx + su * L * ca - sv * W * sa
            wz = cz + su * L * sa + sv * W * ca
            if sc.is_asphalt(wx, wz):
                return True
    return False


def _clean_poly_verts(poly):
    cl = [(float(p[0]), float(p[1])) for p in poly if len(p) >= 2]
    if len(cl) > 3 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) < 0.5:
        cl = cl[:-1]
    d = []
    for q in cl:
        if not d or math.hypot(q[0] - d[-1][0], q[1] - d[-1][1]) > 0.4:
            d.append(q)
    if len(d) > 3 and math.hypot(d[0][0] - d[-1][0], d[0][1] - d[-1][1]) < 0.4:
        d.pop()
    changed = True
    while changed and len(d) > 3:
        changed = False
        nd = []
        m = len(d)
        for i in range(m):
            a1 = d[(i - 1) % m]
            b1 = d[i]
            c1 = d[(i + 1) % m]
            v1 = (b1[0] - a1[0], b1[1] - a1[1])
            v2 = (c1[0] - b1[0], c1[1] - b1[1])
            l1 = math.hypot(*v1)
            l2 = math.hypot(*v2)
            if l1 < 1e-3 or l2 < 1e-3:
                changed = True
                continue
            cosang = (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)
            if cosang > 0.992 and math.hypot(c1[0] - a1[0], c1[1] - a1[1]) < 40.0:
                changed = True
                continue
            nd.append(b1)
        if len(nd) >= 3:
            d = nd
        else:
            break
    return d if len(d) >= 3 else None


def _clear_polygon(sc, poly, bbox, pad=0.95, step_edge=0.6, step_grid=2.2,
                   max_pass=150, pull_v=0.85, pull_e=0.91, pull_i=0.92, min_area=25.0):
    p = [(float(x), float(z)) for x, z in poly]
    if len(p) > 3 and math.hypot(p[0][0] - p[-1][0], p[0][1] - p[-1][1]) < 1e-3:
        p = p[:-1]
    if len(p) < 3:
        return None
    if pad >= 0.35:
        offs = sorted(set(round(o, 2) for o in (0.0, 0.12, 0.30, 0.55, min(0.95, pad)) if 0.0 <= o <= pad + 1e-6))
    else:
        offs = sorted(set(round(o, 2) for o in (0.0, 0.06, pad) if 0.0 <= o <= pad + 1e-6))
    for _it in range(max_pass):
        n = len(p)
        p = [
            (max(bbox[0] + 1.0, min(bbox[1] - 1.0, q[0])),
             max(bbox[2] + 1.0, min(bbox[3] - 1.0, q[1])))
            for q in p
        ]
        cx = sum(q[0] for q in p) / n
        cz = sum(q[1] for q in p) / n
        hit_v = set()
        hit_e = set()
        gi_hits = []
        for i, (x, z) in enumerate(p):
            if sc.is_asphalt(x, z):
                hit_v.add(i)
        sg = 1.0 if _poly_signed(p) >= 0 else -1.0
        for i in range(n):
            a = p[i]
            b = p[(i + 1) % n]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 1e-4:
                continue
            ux, uz = dx / L, dz / L
            nx, nz = uz * sg, -ux * sg
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            if (mx - cx) * nx + (mz - cz) * nz < 0:
                nx, nz = -nx, -nz
            ns = max(2, int(math.ceil(L / step_edge)))
            for k in range(1, ns):
                t = k / ns
                ex, ez = a[0] + dx * t, a[1] + dz * t
                h = False
                for off in offs:
                    if sc.is_asphalt(ex + nx * off, ez + nz * off):
                        h = True
                        break
                if h:
                    hit_e.add(i)
                    break
        if not hit_v and not hit_e:
            xs = [q[0] for q in p]
            zs = [q[1] for q in p]
            x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
            nu = max(2, int(math.ceil((x1 - x0) / step_grid)))
            nv = max(2, int(math.ceil((z1 - z0) / step_grid)))
            for ii in range(1, nu):
                for jj in range(1, nv):
                    gx = x0 + (x1 - x0) * ii / nu
                    gz = z0 + (z1 - z0) * jj / nv
                    if _pt_in_poly(gx, gz, p) and sc.is_asphalt(gx, gz):
                        gi_hits.append((gx, gz))
                        if len(gi_hits) >= 3:
                            break
                if len(gi_hits) >= 3:
                    break
        ok_clear = (not hit_v) and (not hit_e) and (not gi_hits)
        coll = ok_clear and _collision_hits_asphalt(sc, p)
        if ok_clear and not coll:
            return p
        newp = list(p)
        if hit_v:
            for i in hit_v:
                newp[i] = (cx + (p[i][0] - cx) * pull_v, cz + (p[i][1] - cz) * pull_v)
        if hit_e:
            for i in hit_e:
                j = (i + 1) % n
                newp[i] = (cx + (newp[i][0] - cx) * pull_e, cz + (newp[i][1] - cz) * pull_e)
                newp[j] = (cx + (newp[j][0] - cx) * pull_e, cz + (newp[j][1] - cz) * pull_e)
        if gi_hits and not hit_v and not hit_e:
            for gx, gz in gi_hits[:2]:
                best = None
                for i in range(n):
                    a = p[i]
                    b = p[(i + 1) % n]
                    dx, dz = b[0] - a[0], b[1] - a[1]
                    L2 = dx * dx + dz * dz
                    t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((gx - a[0]) * dx + (gz - a[1]) * dz) / L2))
                    d = math.hypot(gx - (a[0] + dx * t), gz - (a[1] + dz * t))
                    if best is None or d < best[0]:
                        best = (d, i)
                i = best[1]
                j = (i + 1) % n
                newp[i] = (cx + (newp[i][0] - cx) * pull_i, cz + (newp[i][1] - cz) * pull_i)
                newp[j] = (cx + (newp[j][0] - cx) * pull_i, cz + (newp[j][1] - cz) * pull_i)
        if coll:
            newp = [(cx + (q[0] - cx) * 0.92, cz + (q[1] - cz) * 0.92) for q in newp]
        p = newp
        if _poly_area(p) < min_area:
            return None
    return None


def _pick_poly(b):
    a = float(b.get("area_m2") or 0.0)
    poly = [[float(p[0]), float(p[1])] for p in (b.get("polygon_world") or [])]
    hull = [[float(p[0]), float(p[1])] for p in (b.get("hull_world") or [])]
    pa = _poly_area(poly) if len(poly) >= 3 else 0.0
    ha = _poly_area(hull) if len(hull) >= 3 else 0.0
    if len(poly) >= 3 and ha > 0 and ((pa < 0.80 * a and ha > 1.15 * pa) or (pa > 1.5 * a and ha >= 0.8 * a)):
        poly = hull
    return poly


def _dedup_buildings(blds):
    cands = []
    for b in blds:
        poly = _pick_poly(b)
        if len(poly) < 3:
            continue
        d = _clean_poly_verts(poly)
        if not d:
            continue
        b2 = dict(b)
        b2["poly"] = d
        b2["area_eff"] = float(b.get("area_m2") or _poly_area(d))
        cands.append(b2)
    cands.sort(key=lambda x: (-(1 if (x.get("shop_name") or x.get("name")) else 0), -x["area_eff"]))
    kept = []
    for c in cands:
        if c["area_eff"] < 40.0:
            continue
        poly = c["poly"]
        xs = [p[0] for p in poly]
        zs = [p[1] for p in poly]
        x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
        ctrs = []
        for i in range(6):
            for j in range(6):
                x = x0 + (x1 - x0) * (i + 0.5) / 6.0
                z = z0 + (z1 - z0) * (j + 0.5) / 6.0
                if _pt_in_poly(x, z, poly):
                    ctrs.append((x, z))
        if not ctrs:
            continue
        k = sum(1 for (x, z) in ctrs if any(_pt_in_poly(x, z, kp["poly"]) for kp in kept))
        if k / float(len(ctrs)) >= 0.55:
            continue
        kept.append(c)
    return kept


# ---------------------------------------------------------------------------
# Emission helpers (world -> local via sc.to_local: local +Y = North = -worldZ, local +Z = Up)
# ---------------------------------------------------------------------------

def _face_pt(fr, u: float, y: float, d: float = 0.0):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def _quad_world_pts(sc, a, b, c, d, mat, outward_w=None, uv_scale=0.5, force_up=False):
    if force_up:
        e1 = (b[0] - a[0], b[1] - a[1])
        e2 = (d[0] - a[0], d[1] - a[1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            b, d = d, b
    elif outward_w is not None:
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        ow = (outward_w[0], -outward_w[2], outward_w[1])
        if fn[0] * ow[0] + fn[1] * ow[1] + fn[2] * ow[2] < 0.0:
            b, d = d, b
    sc.mesh.add_quad_auto_uv(a, b, c, d, mat, uv_scale=uv_scale, smooth=False)


def _quad_world(sc, p0, p1, p2, p3, mat, outward_w=None, uv_scale=0.5, force_up=False):
    _quad_world_pts(
        sc,
        sc.to_local(*p0), sc.to_local(*p1), sc.to_local(*p2), sc.to_local(*p3),
        mat, outward_w=outward_w, uv_scale=uv_scale, force_up=force_up,
    )


def _quad_world_uv(sc, p0, p1, p2, p3, mat, outward_w, uv_rect=(0.0, 0.0, 1.0, 1.0)):
    a = sc.to_local(*p0)
    b = sc.to_local(*p1)
    c = sc.to_local(*p2)
    d = sc.to_local(*p3)
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    ow = (outward_w[0], -outward_w[2], outward_w[1])
    u0, v0, u1, v1 = uv_rect
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if fn[0] * ow[0] + fn[1] * ow[1] + fn[2] * ow[2] < 0.0:
        b, d = d, b
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*q) for q in (a, b, c, d)]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_face_front(sc, fr, u0, u1, y0, y1, d, mat, uv_scale=0.5):
    if u1 - u0 < 0.05 or y1 - y0 < 0.04:
        return
    nx, nz = float(fr["nx"]), float(fr["nz"])
    p0 = sc.to_local(*_face_pt(fr, u0, y0, d))
    p1 = sc.to_local(*_face_pt(fr, u1, y0, d))
    p2 = sc.to_local(*_face_pt(fr, u1, y1, d))
    p3 = sc.to_local(*_face_pt(fr, u0, y1, d))
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    if fn[0] * nx + fn[1] * (-nz) < 0.0:
        p1, p3 = p3, p1
    sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=uv_scale)


def _emit_face_uv(sc, fr, u0, u1, y0, y1, d, mat):
    if u1 - u0 < 0.05 or y1 - y0 < 0.04:
        return
    nx, nz = float(fr["nx"]), float(fr["nz"])
    p0 = _face_pt(fr, u0, y0, d)
    p1 = _face_pt(fr, u1, y0, d)
    p2 = _face_pt(fr, u1, y1, d)
    p3 = _face_pt(fr, u0, y1, d)
    _quad_world_uv(sc, p0, p1, p2, p3, mat, outward_w=(nx, 0.0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))


def _add_face_panel(sc, fr, u0, u1, y0, y1, d0, d1, mat, uv_rect=None):
    """Emit wall-aligned panel along face frame `fr` with outward normal; caps only if d1-d0 > 0.18."""
    if u1 - u0 < 0.25 or y1 - y0 < 0.25:
        return
    nx, nz = float(fr["nx"]), float(fr["nz"])
    segs = max(1, int(math.ceil((u1 - u0) / 6.0)))
    for s in range(segs):
        a = u0 + (u1 - u0) * s / segs
        b = u0 + (u1 - u0) * (s + 1) / segs
        p0 = sc.to_local(*_face_pt(fr, a, y0, d1))
        p1 = sc.to_local(*_face_pt(fr, b, y0, d1))
        p2 = sc.to_local(*_face_pt(fr, b, y1, d1))
        p3 = sc.to_local(*_face_pt(fr, a, y1, d1))
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
        fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        inward = (fn[0] * nx + fn[1] * (-nz)) < 0.0
        if uv_rect is not None:
            uu0, vv0, uu1, vv1 = uv_rect
            uvs = [(uu0, vv0), (uu1, vv0), (uu1, vv1), (uu0, vv1)]
            if inward:
                p1, p3 = p3, p1
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            idxs = [sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
            sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)
        else:
            if inward:
                p1, p3 = p3, p1
            sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=0.5)
    if d1 - d0 > 0.18:
        t0 = sc.to_local(*_face_pt(fr, u0, y1, d0))
        t1 = sc.to_local(*_face_pt(fr, u1, y1, d0))
        t2 = sc.to_local(*_face_pt(fr, u1, y1, d1))
        t3 = sc.to_local(*_face_pt(fr, u0, y1, d1))
        _quad_world_pts(sc, t0, t1, t2, t3, mat, outward_w=(0.0, 1.0, 0.0), uv_scale=0.5, force_up=True)
        b0 = sc.to_local(*_face_pt(fr, u0, y0, d0))
        b1 = sc.to_local(*_face_pt(fr, u1, y0, d0))
        b2 = sc.to_local(*_face_pt(fr, u1, y0, d1))
        b3 = sc.to_local(*_face_pt(fr, u0, y0, d1))
        _quad_world_pts(sc, b0, b1, b2, b3, mat, outward_w=(0.0, -1.0, 0.0), uv_scale=0.5)
        ux, uz = float(fr["ux"]), float(fr["uz"])
        for ue, sgn in ((u0, -1.0), (u1, 1.0)):
            c0 = sc.to_local(*_face_pt(fr, ue, y0, d0))
            c1 = sc.to_local(*_face_pt(fr, ue, y0, d1))
            c2 = sc.to_local(*_face_pt(fr, ue, y1, d1))
            c3 = sc.to_local(*_face_pt(fr, ue, y1, d0))
            _quad_world_pts(sc, c0, c1, c2, c3, mat, outward_w=(ux * sgn, 0.0, uz * sgn), uv_scale=0.5)


def _cyl_world(sc, wx, wz, y0, y1, r, mat, segs=8, cap_top=True):
    lx = float(wx) - sc.anchor_x
    ly = -(float(wz) - sc.anchor_z)
    sc.mesh.add_cylinder_world(lx, ly, float(y0) - sc.anchor_y, float(y1) - sc.anchor_y,
                               float(r), mat, segs=segs, cap_top=cap_top, cap_bottom=False)


def _box_world(sc, x0, x1, y0, y1, z0, z1, mat, uv_scale=1.0):
    lx0, lx1 = min(x0, x1) - sc.anchor_x, max(x0, x1) - sc.anchor_x
    ly0, ly1 = -(max(z0, z1) - sc.anchor_z), -(min(z0, z1) - sc.anchor_z)
    lz0, lz1 = min(y0, y1) - sc.anchor_y, max(y0, y1) - sc.anchor_y
    sc.mesh.add_box_world((lx0, ly0, lz0), (lx1, ly1, lz1), mat, uv_scale=uv_scale)


def _box_oriented(sc, cx, cz, yaw_deg, half_u, half_v, y0, y1, mat, uv_scale=1.0):
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def wp(iu, iv, y):
        return (cx + (iu * half_u) * ca - (iv * half_v) * sa, y,
                cz + (iu * half_u) * sa + (iv * half_v) * ca)

    p = {}
    for iu in (-1, 1):
        for iv in (-1, 1):
            p[(iu, iv, 0)] = wp(iu, iv, y0)
            p[(iu, iv, 1)] = wp(iu, iv, y1)
    _quad_world(sc, p[(-1, -1, 1)], p[(1, -1, 1)], p[(1, 1, 1)], p[(-1, 1, 1)], mat, force_up=True, uv_scale=uv_scale)
    _quad_world(sc, p[(-1, -1, 0)], p[(1, -1, 0)], p[(1, 1, 0)], p[(-1, 1, 0)], mat, outward_w=(0.0, -1.0, 0.0), uv_scale=uv_scale)
    _quad_world(sc, p[(-1, -1, 0)], p[(1, -1, 0)], p[(1, -1, 1)], p[(-1, -1, 1)], mat, outward_w=(sa, 0.0, -ca), uv_scale=uv_scale)
    _quad_world(sc, p[(-1, 1, 0)], p[(1, 1, 0)], p[(1, 1, 1)], p[(-1, 1, 1)], mat, outward_w=(-sa, 0.0, ca), uv_scale=uv_scale)
    _quad_world(sc, p[(1, -1, 0)], p[(1, 1, 0)], p[(1, 1, 1)], p[(1, -1, 1)], mat, outward_w=(ca, 0.0, sa), uv_scale=uv_scale)
    _quad_world(sc, p[(-1, -1, 0)], p[(-1, 1, 0)], p[(-1, 1, 1)], p[(-1, -1, 1)], mat, outward_w=(-ca, 0.0, -sa), uv_scale=uv_scale)


# ---------------------------------------------------------------------------
# Facade, dock, roof, window helpers
# ---------------------------------------------------------------------------

def _uniq_faces(bh):
    seen = {}
    for fk in bh.faces.keys():
        if isinstance(fk, str) and fk.isdigit():
            fr = bh.faces[fk]
            seen[id(fr)] = (fk, fr)
    return sorted(seen.values(), key=lambda x: -float(x[1]["L"]))


def _emit_sign(sc, fr, u_c, y_c, w, h, mat, d=0.16):
    L = float(fr["L"])
    u0 = max(0.4, u_c - w * 0.5)
    u1 = min(L - 0.4, u_c + w * 0.5)
    if u1 - u0 < 2.0:
        return
    _add_face_panel(sc, fr, u0 - 0.12, u1 + 0.12, y_c - h * 0.5 - 0.10, y_c + h * 0.5 + 0.10,
                    0.02, max(0.08, d - 0.06), "plinth_dark_de")
    _emit_face_uv(sc, fr, u0, u1, y_c - h * 0.5, y_c + h * 0.5, d, mat)


def _window_band(sc, fr, u0, u1, y0, y1, n_bays, frame_mat="IndTrimDark", glass_mat="THA7WindowAtlasDE",
                 bud=None, sill_mat="IndTrimLight", deep=True):
    """Deep 3D recessed curtain-wall / window band: glass set back behind a projecting surround frame
    with reveals, mullions and sill."""
    if bud is not None and bud[0] <= 0:
        return 0
    if u1 - u0 < 1.6 or y1 - y0 < 0.60:
        return 0
    return _window_band_impl(sc, fr, u0, u1, y0, y1, n_bays, frame_mat, glass_mat, bud, sill_mat, deep)


def _window_band_impl(sc, fr, u0, u1, y0, y1, n_bays, frame_mat, glass_mat, bud, sill_mat, deep):
    v0 = len(sc.mesh.verts)
    proj = 0.22 if deep else 0.15
    d_glass = 0.042
    fw_side = 0.11
    fw_top = 0.12
    fw_bot = 0.14
    ux, uz = float(fr["ux"]), float(fr["uz"])
    segs = max(1, int(math.ceil((u1 - u0) / 4.8)))
    for s in range(segs):
        ua = u0 + (u1 - u0) * s / segs
        ub = u0 + (u1 - u0) * (s + 1) / segs
        _emit_face_front(sc, fr, ua, ub, y0, y1, d_glass, glass_mat, uv_scale=0.45)
    # Frame front faces
    _emit_face_front(sc, fr, u0 - fw_side, u1 + fw_side, y1, y1 + fw_top, proj, frame_mat, uv_scale=0.5)
    _emit_face_front(sc, fr, u0 - fw_side, u1 + fw_side, y0 - fw_bot, y0, proj, sill_mat, uv_scale=0.5)
    _emit_face_front(sc, fr, u0 - fw_side, u0, y0, y1, proj, frame_mat, uv_scale=0.5)
    _emit_face_front(sc, fr, u1, u1 + fw_side, y0, y1, proj, frame_mat, uv_scale=0.5)
    # Outer wrap faces
    _quad_world(sc, _face_pt(fr, u0 - fw_side, y1 + fw_top, 0.0), _face_pt(fr, u1 + fw_side, y1 + fw_top, 0.0),
                _face_pt(fr, u1 + fw_side, y1 + fw_top, proj), _face_pt(fr, u0 - fw_side, y1 + fw_top, proj),
                frame_mat, outward_w=(0.0, 1.0, 0.0), uv_scale=0.5, force_up=True)
    _quad_world(sc, _face_pt(fr, u0 - fw_side, y0 - fw_bot, 0.0), _face_pt(fr, u1 + fw_side, y0 - fw_bot, 0.0),
                _face_pt(fr, u1 + fw_side, y0 - fw_bot, proj), _face_pt(fr, u0 - fw_side, y0 - fw_bot, proj),
                sill_mat, outward_w=(0.0, -1.0, 0.0), uv_scale=0.5)
    _quad_world(sc, _face_pt(fr, u0 - fw_side, y0 - fw_bot, 0.0), _face_pt(fr, u0 - fw_side, y1 + fw_top, 0.0),
                _face_pt(fr, u0 - fw_side, y1 + fw_top, proj), _face_pt(fr, u0 - fw_side, y0 - fw_bot, proj),
                frame_mat, outward_w=(-ux, 0.0, -uz), uv_scale=0.5)
    _quad_world(sc, _face_pt(fr, u1 + fw_side, y0 - fw_bot, 0.0), _face_pt(fr, u1 + fw_side, y1 + fw_top, 0.0),
                _face_pt(fr, u1 + fw_side, y1 + fw_top, proj), _face_pt(fr, u1 + fw_side, y0 - fw_bot, proj),
                frame_mat, outward_w=(ux, 0.0, uz), uv_scale=0.5)
    # Reveals (glass plane -> frame inner edge)
    _quad_world(sc, _face_pt(fr, u0, y1, d_glass), _face_pt(fr, u1, y1, d_glass),
                _face_pt(fr, u1, y1, proj), _face_pt(fr, u0, y1, proj),
                frame_mat, outward_w=(0.0, -1.0, 0.0), uv_scale=0.5)
    _quad_world(sc, _face_pt(fr, u0, y0, d_glass), _face_pt(fr, u1, y0, d_glass),
                _face_pt(fr, u1, y0, proj), _face_pt(fr, u0, y0, proj),
                sill_mat, outward_w=(0.0, 1.0, 0.0), uv_scale=0.5, force_up=True)
    _quad_world(sc, _face_pt(fr, u0, y0, d_glass), _face_pt(fr, u0, y1, d_glass),
                _face_pt(fr, u0, y1, proj), _face_pt(fr, u0, y0, proj),
                frame_mat, outward_w=(ux, 0.0, uz), uv_scale=0.5)
    _quad_world(sc, _face_pt(fr, u1, y0, d_glass), _face_pt(fr, u1, y1, d_glass),
                _face_pt(fr, u1, y1, proj), _face_pt(fr, u1, y0, proj),
                frame_mat, outward_w=(-ux, 0.0, -uz), uv_scale=0.5)
    # Recessed vertical mullions
    n_bays = max(1, int(n_bays))
    bay_w = (u1 - u0) / n_bays
    d_mull = proj - 0.05
    for k in range(1, n_bays):
        uc = u0 + bay_w * k
        _emit_face_front(sc, fr, uc - 0.045, uc + 0.045, y0, y1, d_mull, frame_mat, uv_scale=0.5)
    if (y1 - y0) > 1.85:
        ym = 0.5 * (y0 + y1)
        _emit_face_front(sc, fr, u0, u1, ym - 0.04, ym + 0.04, d_mull, frame_mat, uv_scale=0.5)
    added = len(sc.mesh.verts) - v0
    if bud is not None:
        bud[0] -= added
    return added


def _add_dock_bay(sc, fr, uc, dw, gmin, accent, bud):
    yb = float(fr["y_base"])
    yt = float(fr["y_top"])
    p0 = _face_pt(fr, uc - dw * 0.5, 0.0, 0.35)
    p1 = _face_pt(fr, uc + dw * 0.5, 0.0, 0.35)
    try:
        dgy = max(float(sc.fsb.hgt_at(p0[0], p0[2])), float(sc.fsb.hgt_at(p1[0], p1[2])), gmin)
    except Exception:
        dgy = gmin
    dh = min(3.5, max(2.3, (yt - yb) * 0.36))
    y0 = dgy + 0.16
    y1 = min(y0 + dh, yt - 1.5)
    if y1 - y0 < 1.7:
        return
    # Roll-up door panel + slat lines
    _emit_face_front(sc, fr, uc - dw * 0.5, uc + dw * 0.5, y0, y1, 0.065, "IndDockDark", uv_scale=0.5)
    for s in range(1, 4):
        ys = y0 + (y1 - y0) * s / 4.0
        _emit_face_front(sc, fr, uc - dw * 0.5 + 0.08, uc + dw * 0.5 - 0.08, ys - 0.035, ys + 0.035, 0.085, "IndTrimDark", uv_scale=0.5)
    # Door frame side posts + header (front quads, no deep caps)
    _emit_face_front(sc, fr, uc - dw * 0.5 - 0.22, uc - dw * 0.5, y0, y1 + 0.24, 0.14, "IndTrimDark", uv_scale=0.5)
    _emit_face_front(sc, fr, uc + dw * 0.5, uc + dw * 0.5 + 0.22, y0, y1 + 0.24, 0.14, "IndTrimDark", uv_scale=0.5)
    _emit_face_front(sc, fr, uc - dw * 0.5 - 0.22, uc + dw * 0.5 + 0.22, y1, y1 + 0.24, 0.14, "IndTrimDark", uv_scale=0.5)
    # Dock light above door
    _emit_face_front(sc, fr, uc - 0.42, uc + 0.42, y1 + 0.42, y1 + 0.56, 0.16, "IndTrimLight", uv_scale=0.5)
    # Cantilevered dock canopy
    proj = 2.05
    y_can = y1 + 0.72
    over_asph = False
    max_road = -1e9
    for t in (0.0, 0.5, 1.0):
        for dd in (0.5, proj):
            px = _face_pt(fr, uc - dw * 0.62 + dw * 1.24 * t, 0.0, dd)
            if sc.is_asphalt(px[0], px[2]):
                over_asph = True
                try:
                    max_road = max(max_road, float(sc.fsb.surface_y(px[0], px[2], mode="road")))
                except Exception:
                    max_road = max(max_road, dgy + 4.6)
    if over_asph:
        y_can = max(y_can, max_road + 5.36)
    if y_can + 0.34 < yt - 1.05:
        _quad_world(sc, _face_pt(fr, uc - dw * 0.62, y_can + 0.20, 0.02), _face_pt(fr, uc + dw * 0.62, y_can + 0.20, 0.02),
                    _face_pt(fr, uc + dw * 0.62, y_can + 0.20, proj), _face_pt(fr, uc - dw * 0.62, y_can + 0.20, proj),
                    "IndTrimLight", outward_w=(0.0, 1.0, 0.0), uv_scale=0.5, force_up=True)
        _quad_world(sc, _face_pt(fr, uc - dw * 0.62, y_can, 0.02), _face_pt(fr, uc + dw * 0.62, y_can, 0.02),
                    _face_pt(fr, uc + dw * 0.62, y_can, proj), _face_pt(fr, uc - dw * 0.62, y_can, proj),
                    "IndTrimDark", outward_w=(0.0, -1.0, 0.0), uv_scale=0.5)
        _emit_face_front(sc, fr, uc - dw * 0.62, uc + dw * 0.62, y_can, y_can + 0.20, proj, accent, uv_scale=0.5)
    # Yellow bumper bollards either side of dock door
    for sgn in (-1.0, 1.0):
        pt = _face_pt(fr, uc + sgn * (dw * 0.5 + 0.42), 0.0, 0.46)
        bx, bz = pt[0], pt[2]
        if not sc.is_asphalt(bx, bz):
            try:
                bgy = float(sc.fsb.hgt_at(bx, bz))
            except Exception:
                bgy = dgy
            _box_oriented(sc, bx, bz, 0.0, 0.12, 0.12, bgy - 0.25, bgy + 0.95, "IndBollardYellow")


def _add_roof_deck_overlay(sc, bh, mat):
    n = bh.n_edges
    deck_y = float(bh.eave_y) + 0.16
    inset = 0.29
    pts_w = []
    for i in range(n):
        fr = bh.faces[str(i)]
        frp = bh.faces[str((i - 1) % n)]
        px, pz = fr["p0"]
        ix = -float(fr["nx"]) * inset - float(frp["nx"]) * inset
        iz = -float(fr["nz"]) * inset - float(frp["nz"]) * inset
        pts_w.append((px + ix, pz + iz))
    tris = _triangulate_poly(pts_w)
    if not tris:
        return
    uv_m = float(sc.mesh.uv_meters)
    for (i0, i1, i2) in tris:
        lpts = [sc.to_local(pts_w[k][0], deck_y + 0.022, pts_w[k][1]) for k in (i0, i1, i2)]
        e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1])
        e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            lpts = [lpts[0], lpts[2], lpts[1]]
        idxs = [sc.mesh.add_vert(*p) for p in lpts]
        uvs = [(p[0] / uv_m, p[1] / uv_m) for p in lpts]
        sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _try_place_roof_box(cx0, cz0, fp, placed, half_u, half_v, yaw_deg, margin=0.9):
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    n = len(fp)
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    bx0, bx1, bz0, bz1 = min(xs), max(xs), min(zs), max(zs)
    step = 4.2
    cands = []
    gx = bx0 + 2.0
    while gx <= bx1 - 2.0:
        gz = bz0 + 2.0
        while gz <= bz1 - 2.0:
            cands.append((gx, gz))
            gz += step
        gx += step
    cands.sort(key=lambda p: (p[0] - cx0) ** 2 + (p[1] - cz0) ** 2)
    for (px, pz) in cands:
        if any(math.hypot(px - qx, pz - qz) < qr + max(half_u, half_v) + 0.4 for qx, qz, qr in placed):
            continue
        ok = True
        for iu in (-1.0, 0.0, 1.0):
            for iv in (-1.0, 0.0, 1.0):
                if abs(iu) < 0.5 and abs(iv) < 0.5:
                    continue
                wx = px + iu * half_u * ca - iv * half_v * sa
                wz = pz + iu * half_u * sa + iv * half_v * ca
                if not _pt_in_poly(wx, wz, fp):
                    ok = False
                    break
                md = 1e9
                for k in range(n):
                    a = fp[k]
                    b = fp[(k + 1) % n]
                    d = _dist_point_seg(wx, wz, a[0], a[1], b[0], b[1])
                    if d < md:
                        md = d
                if md < margin:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            placed.append((px, pz, max(half_u, half_v) + 0.4))
            return (px, pz)
    return None


def _detail_roof(sc, bh, bld, main_fr, is_mega, is_named, budget):
    area = float(bld.get("area_m2") or 0.0)
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    n = len(fp)
    deck_y = float(bh.eave_y) + 0.16
    cx = sum(p[0] for p in fp) / n
    cz = sum(p[1] for p in fp) / n
    # 1) Corrugated metal roof deck overlay for flat roofs
    if area >= 150.0:
        roof_mat = "IndRoofMetalLight" if (is_mega or area >= 600.0) else "roof_metal_de"
        v0 = len(sc.mesh.verts)
        _add_roof_deck_overlay(sc, bh, roof_mat)
        budget[0] -= (len(sc.mesh.verts) - v0)
    ux, uz = float(main_fr["ux"]), float(main_fr["uz"])
    yaw_deg = math.degrees(math.atan2(uz, ux))
    L_main = float(main_fr["L"])
    placed = []

    # 2) HVAC units with dark fan housing
    n_hvac = 8 if is_mega else (4 if area >= 1600.0 else (2 if area >= 500.0 else (1 if area >= 160.0 else 0)))
    n_hvac = min(10, n_hvac + (2 if is_named and area >= 1200.0 else 0))
    for k in range(n_hvac):
        if budget[0] < 90:
            break
        hu, hv = (2.5, 1.55) if k % 3 != 2 else (1.75, 1.25)
        sp = _try_place_roof_box(cx, cz, fp, placed, hu, hv, yaw_deg, margin=1.1)
        if sp is None:
            break
        v0 = len(sc.mesh.verts)
        sz = 1.18 if k % 3 != 2 else 1.35
        _box_oriented(sc, sp[0], sp[1], yaw_deg, hu, hv, deck_y - 0.06, deck_y + sz, "IndHVACLight", uv_scale=1.5)
        _box_oriented(sc, sp[0], sp[1], yaw_deg, hu * 0.58, hv * 0.58, deck_y + sz, deck_y + sz + 0.22, "IndTrimDark", uv_scale=1.0)
        budget[0] -= (len(sc.mesh.verts) - v0)

    # 3) Raised skylight strips
    n_sky = 6 if is_mega else (3 if area >= 1600.0 else (2 if area >= 500.0 else (1 if area >= 160.0 else 0)))
    n_sky = min(8, n_sky)
    sky_hu = min(4.6, max(1.8, L_main * 0.085))
    for k in range(n_sky):
        if budget[0] < 45:
            break
        sp = _try_place_roof_box(cx, cz, fp, placed, sky_hu, 0.82, yaw_deg, margin=1.0)
        if sp is None:
            break
        v0 = len(sc.mesh.verts)
        _box_oriented(sc, sp[0], sp[1], yaw_deg, sky_hu, 0.82, deck_y + 0.02, deck_y + 0.42, "IndSkylight", uv_scale=1.0)
        budget[0] -= (len(sc.mesh.verts) - v0)

    # 4) Solar panel banks on medium and large roofs
    if area >= 650.0:
        n_sol = 6 if area >= 1600.0 else 2
        n_sol = min(8, n_sol + (1 if area >= 2200.0 else 0))
        if is_named:
            n_sol = min(10, n_sol + 1)
        for k in range(n_sol):
            if budget[0] < 45:
                break
            sp = _try_place_roof_box(cx, cz, fp, placed, 3.3, 1.35, yaw_deg, margin=1.0)
            if sp is None:
                break
            v0 = len(sc.mesh.verts)
            _box_oriented(sc, sp[0], sp[1], yaw_deg, 3.3, 1.35, deck_y + 0.14, deck_y + 0.44, "IndSolarBlue", uv_scale=1.0)
            budget[0] -= (len(sc.mesh.verts) - v0)

    # 4b) Medium halls (650-1500 m2): extra HVAC and a roof vent cluster
    if 650.0 <= area < 1500.0 and budget[0] > 110:
        for k in range(2):
            if budget[0] < 65:
                break
            sp = _try_place_roof_box(cx, cz, fp, placed, 1.45, 1.15, yaw_deg, margin=1.0)
            if sp is None:
                break
            v0 = len(sc.mesh.verts)
            _box_oriented(sc, sp[0], sp[1], yaw_deg, 1.45, 1.15, deck_y - 0.05, deck_y + 1.05, "IndHVACLight", uv_scale=1.5)
            _box_oriented(sc, sp[0], sp[1], yaw_deg, 0.84, 0.66, deck_y + 1.05, deck_y + 1.24, "IndTrimDark", uv_scale=1.0)
            budget[0] -= (len(sc.mesh.verts) - v0)

    # 5) Roof access stair penthouse on large roofs
    if area >= 1500.0 and budget[0] > 120:
        sp = _try_place_roof_box(cx, cz, fp, placed, 2.6, 1.95, yaw_deg, margin=1.4)
        if sp is not None:
            v0 = len(sc.mesh.verts)
            _box_oriented(sc, sp[0], sp[1], yaw_deg, 2.6, 1.95, deck_y - 0.05, deck_y + 2.35, "IndTrimLight", uv_scale=0.5)
            _box_oriented(sc, sp[0], sp[1], yaw_deg, 2.78, 2.12, deck_y + 2.35, deck_y + 2.58, "IndTrimDark", uv_scale=1.0)
            budget[0] -= (len(sc.mesh.verts) - v0)

    # 6) Small roof vents
    if area >= 350.0 and budget[0] > 60:
        n_v = 2 if area < 2500.0 else 3
        for k in range(n_v):
            if budget[0] < 40:
                break
            sp = _try_place_roof_box(cx, cz, fp, placed, 0.45, 0.45, yaw_deg, margin=1.0)
            if sp is None:
                break
            v0 = len(sc.mesh.verts)
            _cyl_world(sc, sp[0], sp[1], deck_y - 0.05, deck_y + 1.0, 0.33, "GalvSteelDE", segs=8, cap_top=True)
            budget[0] -= (len(sc.mesh.verts) - v0)


def _add_hall_details(sc, bh, bld, ov, budget, gmin, is_mega, is_named, idx, pid):
    if budget[0] <= 0 or bh is None:
        return
    faces = _uniq_faces(bh)
    if not faces:
        return
    area = float(bld.get("area_m2") or 0.0)
    main_fr = faces[0][1]
    L_main = float(main_fr["L"])
    accent = ["IndAccentBlue", "IndAccentRed", "IndAccentOrange", "IndAccentGreen"][(idx + pid) % 4]

    # 1) Projecting vertical cladding ribs + horizontal accent band on top faces
    n_rib_faces = 2 if (is_mega and len(faces) >= 2) else (1 if (is_named or area >= 1200.0) else 0)
    for fi in range(n_rib_faces):
        fr = faces[fi][1]
        L = float(fr["L"])
        if L < 10.0 or budget[0] < 160:
            continue
        yb = float(bh.plinth_top_y) + 0.65
        yt = float(bh.eave_y) - 0.55
        if yt - yb < 2.0:
            continue
        v0 = len(sc.mesh.verts)
        _emit_face_front(sc, fr, 0.5, L - 0.5, yt - 0.58, yt - 0.16, 0.10, accent, uv_scale=0.5)
        spacing = 4.2 if L < 70.0 else 4.8
        nr = min(20, max(3, int((L - 2.4) / spacing)))
        for k in range(nr):
            u = 1.2 + (L - 2.4) * k / max(1, nr - 1)
            _emit_face_front(sc, fr, u - 0.09, u + 0.09, yb, yt - 0.58, 0.11, "IndTrimLight", uv_scale=0.5)
        budget[0] -= (len(sc.mesh.verts) - v0)

    # 2) Deep 3D recessed window / clerestory bands on visible faces
    n_band_faces = 4 if (area >= 700.0 and budget[0] > 500) else (2 if area >= 220.0 else 1)
    for fi, (fk, fr) in enumerate(faces[:n_band_faces]):
        L = float(fr["L"])
        if L < 6.0 or budget[0] < 150:
            continue
        yb = float(fr["y_base"])
        yt = float(fr["y_top"])
        wh = yt - yb
        margin = min(2.2, max(0.8, L * 0.06))
        u0, u1 = margin, L - margin
        if u1 - u0 < 3.0:
            continue
        deep = bool(is_mega or is_named or fi == 0)
        band_h = min(1.42, max(0.95, wh * 0.16))
        y1 = yt - (0.78 if wh > 7.0 else 0.50)
        y0 = max(yb + 1.35, y1 - band_h)
        if y1 - y0 >= 0.75:
            nb = max(2, min(10, int((u1 - u0) / 4.2)))
            _window_band(sc, fr, u0, u1, y0, y1, nb,
                         frame_mat="IndTrimDark" if deep else "DarkMetalFrameDE",
                         sill_mat="IndTrimLight", bud=budget, deep=deep)
        # Ground-floor office / showroom glazing band on main faces
        if (is_named or is_mega or fi == 0) and wh > 5.2 and budget[0] > 240:
            fgy = gmin
            for t in (0.0, 0.35, 0.7, 1.0):
                for d in (0.0, 1.0):
                    px = _face_pt(fr, L * t, 0.0, d)
                    try:
                        fgy = max(fgy, float(sc.fsb.hgt_at(px[0], px[2])))
                    except Exception:
                        pass
            gy0 = max(yb + 0.55, fgy + 1.05)
            gy1 = min(gy0 + min(2.25, wh * 0.32), yt - 1.05)
            if gy1 - gy0 >= 1.0:
                gm = min(3.2, L * 0.09)
                gu0, gu1 = gm, L - gm
                if gu1 - gu0 > 3.0:
                    _window_band(sc, fr, gu0, gu1, gy0, gy1,
                                 max(2, min(8, int((gu1 - gu0) / 4.2))),
                                 frame_mat="IndTrimDark", sill_mat="IndTrimLight", bud=budget, deep=True)

    # 3) Loading dock bays with cantilevered canopies
    if area >= 450.0 and L_main >= 14.0 and budget[0] > 180:
        max_dock_faces = 3 if (is_mega and len(faces) >= 3) else 2
        dock_faces = [fr for (_fk, fr) in faces[:max_dock_faces] if float(fr["L"]) >= 12.0]
        for fr in dock_faces:
            if budget[0] < 130:
                break
            L = float(fr["L"])
            nd = 4 if (is_mega and L >= 55.0) else (3 if L >= 30.0 else 2)
            margin = min(5.0, max(2.7, L * 0.12))
            usable = max(4.0, L - 2.0 * margin)
            dw = min(3.2, max(2.3, usable / nd * 0.36))
            for k in range(nd):
                if budget[0] < 110:
                    break
                uc = margin + usable * ((k + 0.5) / nd)
                v0 = len(sc.mesh.verts)
                _add_dock_bay(sc, fr, uc, dw, gmin, accent, budget)
                budget[0] -= (len(sc.mesh.verts) - v0)

    # 4) Fascia sign board(s)
    sign_key = ov.get("_sign_mat") if ov else None
    if sign_key and L_main >= 12.0 and budget[0] > 35:
        sw = min(16.0, L_main * 0.42)
        sh = min(2.3, max(1.5, sw / 7.5))
        sy = min(float(main_fr["y_top"]) - 0.60 - sh * 0.5,
                 float(main_fr["y_base"]) + max(2.5, float(main_fr["y_top"]) - float(main_fr["y_base"])) * 0.76)
        v0 = len(sc.mesh.verts)
        _emit_sign(sc, main_fr, L_main * 0.5, sy, sw, sh, sign_key, d=0.20)
        budget[0] -= (len(sc.mesh.verts) - v0)
        if area >= 2500.0 and len(faces) > 1 and budget[0] > 45:
            fr2 = faces[1][1]
            L2 = float(fr2["L"])
            if L2 >= 16.0:
                sw2 = min(14.0, L2 * 0.40)
                sh2 = min(2.1, max(1.4, sw2 / 7.5))
                sy2 = min(float(fr2["y_top"]) - 0.60 - sh2 * 0.5,
                          float(fr2["y_base"]) + max(2.5, float(fr2["y_top"]) - float(fr2["y_base"])) * 0.76)
                v0 = len(sc.mesh.verts)
                _emit_sign(sc, fr2, L2 * 0.5, sy2, sw2, sh2, sign_key, d=0.20)
                budget[0] -= (len(sc.mesh.verts) - v0)

    # 5) Downspouts at building corners
    if budget[0] > 50 and area >= 180.0:
        n_edges = bh.n_edges
        fp = [(float(q[0]), float(q[1])) for q in bh.footprint]
        for i in range(min(n_edges, 6)):
            if budget[0] < 35:
                break
            fr = bh.faces[str(i)]
            if float(fr["L"]) < 8.0:
                continue
            px, pz = fr["p0"]
            ux, uz, nx, nz = float(fr["ux"]), float(fr["uz"]), float(fr["nx"]), float(fr["nz"])
            wx = px + ux * 0.45 + nx * 0.16
            wz = pz + uz * 0.45 + nz * 0.16
            if sc.is_asphalt(wx, wz) or _pt_in_poly(wx, wz, fp):
                wx = px - ux * 0.45 + nx * 0.16
                wz = pz - uz * 0.45 + nz * 0.16
                if sc.is_asphalt(wx, wz):
                    continue
            v0 = len(sc.mesh.verts)
            _cyl_world(sc, wx, wz, gmin - 0.25, float(bh.eave_y) + 0.12, 0.075, "GalvSteelDE", segs=6, cap_top=True)
            budget[0] -= (len(sc.mesh.verts) - v0)

    # 6) Roofscape
    if bh.roof == "flat" and area >= 120.0 and budget[0] > 60:
        _detail_roof(sc, bh, bld, main_fr, is_mega, is_named, budget)


def _emit_windows_budget(sc, bh, fk, floors, bays, budget, with_shop_ground=False, frame_mat="WhiteFrameDE"):
    """Compact 6-tri framed THA7WindowAtlasDE + 3D sill windows for smaller buildings."""
    if budget[0] <= 0:
        return
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, floors)
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def pt_l(u, y, out_d):
        return sc.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

    margin = min(1.0, max(0.45, L * 0.06))
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    win_w = min(1.65, bay_w * 0.56)
    win_h = min(1.55, fl_h * 0.48)
    start_fl = 1 if with_shop_ground else 0
    for fl in range(start_fl, floors):
        if budget[0] <= 0:
            return
        cy = y_base + fl * fl_h + fl_h * 0.54
        y0 = max(y_base + 0.35, cy - win_h * 0.5)
        y1 = min(y_top - 0.28, cy + win_h * 0.5)
        if y1 - y0 < 0.45:
            continue
        for b in range(bays):
            if budget[0] <= 0:
                return
            cu = margin + (b + 0.5) * bay_w
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            # frame
            _quad_world_pts(sc,
                            pt_l(u0 - 0.09, y0 - 0.07, 0.025), pt_l(u1 + 0.09, y0 - 0.07, 0.025),
                            pt_l(u1 + 0.09, y1 + 0.07, 0.025), pt_l(u0 - 0.09, y1 + 0.07, 0.025),
                            frame_mat, outward_w=(nx, 0.0, nz), uv_scale=2.0)
            _quad_world_pts(sc,
                            pt_l(u0, y0, 0.045), pt_l(u1, y0, 0.045),
                            pt_l(u1, y1, 0.045), pt_l(u0, y1, 0.045),
                            "THA7WindowAtlasDE", outward_w=(nx, 0.0, nz), uv_scale=1.6)
            # 3D sill
            b0 = pt_l(u0 - 0.12, y0 - 0.07, 0.025)
            b1 = pt_l(u1 + 0.12, y0 - 0.07, 0.025)
            b2 = pt_l(u1 + 0.12, y0 - 0.07, 0.10)
            b3 = pt_l(u0 - 0.12, y0 - 0.07, 0.10)
            _quad_world_pts(sc, b0, b1, b2, b3, frame_mat, outward_w=(0.0, 1.0, 0.0), uv_scale=2.0, force_up=True)
            budget[0] -= 8


# ---------------------------------------------------------------------------
# Bespoke hero buildings: IKEA store & Parkhaus
# ---------------------------------------------------------------------------

def _add_bespoke_ikea(sc, bh, bld, ov, budget):
    if bh is None:
        return
    faces = _uniq_faces(bh)
    if not faces:
        return
    main_fk, main_fr = faces[0]
    L_main = float(main_fr["L"])
    y_b = float(main_fr["y_base"])
    y_t = float(main_fr["y_top"])
    wall_h = max(2.5, y_t - y_b)
    gmin = float(bh.ground_y_min)
    fp_pts = [(float(p[0]), float(p[1])) for p in bh.footprint]

    # Roof metallic deck overlay
    v0 = len(sc.mesh.verts)
    _add_roof_deck_overlay(sc, bh, "IndRoofMetalLight")
    budget[0] -= (len(sc.mesh.verts) - v0)

    # Yellow parapet/cornice band around all faces
    for fk, fr in faces:
        L = float(fr["L"])
        yt = float(fr["y_top"])
        yb = float(fr["y_base"])
        _add_face_panel(sc, fr, 0.2, L - 0.2, yt - 0.95, yt - 0.10, 0.02, 0.18, "IkeaYellowDE")
        _add_face_panel(sc, fr, 0.2, L - 0.2, yb, yb + 0.95, 0.02, 0.12, "IkeaBlueDarkDE")
        budget[0] -= (L * 0.16) + 20

    # Iconic IKEA logos on top 3 faces
    sign_mat = ov.get("_sign_mat")
    if sign_mat:
        placed = 0
        for fk, fr in faces[:3]:
            L = float(fr["L"])
            if L < 14.0 or placed >= 3:
                continue
            sw = min(15.0, L * 0.36)
            sh = min(4.4, max(2.8, sw / 3.4))
            yt = float(fr["y_top"])
            yb = float(fr["y_base"])
            sy = yt - 2.6 if wall_h > 10.0 else yt - 1.9
            _add_face_panel(sc, fr, L * 0.52 - sw * 0.5 - 0.16, L * 0.52 + sw * 0.5 + 0.16,
                            sy - sh * 0.5 - 0.14, sy + sh * 0.5 + 0.14, 0.18, 0.30, "IkeaBlueDarkDE")
            _emit_sign(sc, fr, L * 0.52, sy, sw, sh, sign_mat, d=0.36)
            placed += 1
            budget[0] -= 90

    # Glazed entrance atrium with projecting yellow frame & canopy on main face
    if L_main >= 30.0 and budget[0] > 150:
        uc = L_main * 0.42
        ew = min(17.0, L_main * 0.30)
        eh = min(5.6, wall_h * 0.58)
        for sx in (-0.5, 0.5):
            cu = uc + sx * ew
            _add_face_panel(sc, main_fr, cu - 0.28, cu + 0.28, y_b, y_b + eh + 0.3, 0.05, 0.85, "IkeaYellowDE")
        _add_face_panel(sc, main_fr, uc - ew * 0.5 - 0.5, uc + ew * 0.5 + 0.5, y_b + eh, y_b + eh + 0.55, 0.05, 1.55, "IkeaYellowDE")
        _add_face_panel(sc, main_fr, uc - ew * 0.5 + 0.3, uc + ew * 0.5 - 0.3, y_b + 0.15, y_b + eh - 0.1, 0.02, 0.16, "THA7WindowAtlasDE")
        nm = 6
        for k in range(1, nm):
            um = uc - ew * 0.5 + ew * k / nm
            _emit_face_front(sc, main_fr, um - 0.06, um + 0.06, y_b + 0.15, y_b + eh - 0.1, 0.24, "DarkMetalFrameDE")
        budget[0] -= 160

    # Vertical blue pilasters / ribs around main faces
    for fk, fr in faces[:4]:
        L = float(fr["L"])
        if L < 12.0 or budget[0] < 80:
            continue
        nb = max(2, min(16, int(L / 14.0)))
        for k in range(nb):
            cu = L * (k + 0.5) / nb
            _emit_face_front(sc, fr, cu - 0.35, cu + 0.35, y_b, y_t - 1.0, 0.14, "IkeaBlueDarkDE")
        budget[0] -= nb * 5

    # Rear loading-dock bays with yellow fascia canopies
    for fr in [x[1] for x in faces[1:4] if float(x[1]["L"]) >= 22.0]:
        if budget[0] < 180:
            break
        L = float(fr["L"])
        nd = 3
        margin = min(6.0, L * 0.14)
        usable = max(4.0, L - 2.0 * margin)
        for k in range(nd):
            uc = margin + usable * ((k + 0.5) / nd)
            v0 = len(sc.mesh.verts)
            _add_dock_bay(sc, fr, uc, 3.1, gmin, "IkeaYellowDE", budget)
            budget[0] -= (len(sc.mesh.verts) - v0)

    # Roof equipment: HVAC, skylights, solar, penthouse (grounded on roof deck)
    if budget[0] > 120:
        deck_y = float(bh.eave_y) + 0.16
        ux, uz = float(main_fr["ux"]), float(main_fr["uz"])
        yaw_deg = math.degrees(math.atan2(uz, ux))
        cx = sum(p[0] for p in fp_pts) / len(fp_pts)
        cz = sum(p[1] for p in fp_pts) / len(fp_pts)
        placed = []
        for k in range(8):
            if budget[0] < 70:
                break
            hu, hv = (2.6, 1.6) if k % 2 == 0 else (1.8, 1.3)
            sp = _try_place_roof_box(cx, cz, fp_pts, placed, hu, hv, yaw_deg, margin=1.5)
            if sp is None:
                break
            v0 = len(sc.mesh.verts)
            _box_oriented(sc, sp[0], sp[1], yaw_deg, hu, hv, deck_y - 0.06, deck_y + 1.22, "IndHVACLight", uv_scale=2.0)
            _box_oriented(sc, sp[0], sp[1], yaw_deg, hu * 0.58, hv * 0.58, deck_y + 1.22, deck_y + 1.44, "IndTrimDark", uv_scale=1.0)
            budget[0] -= (len(sc.mesh.verts) - v0)
        for k in range(4):
            if budget[0] < 45:
                break
            sp = _try_place_roof_box(cx, cz, fp_pts, placed, 4.6, 0.85, yaw_deg, margin=1.4)
            if sp is None:
                break
            v0 = len(sc.mesh.verts)
            _box_oriented(sc, sp[0], sp[1], yaw_deg, 4.6, 0.85, deck_y + 0.02, deck_y + 0.44, "IndSkylight", uv_scale=1.0)
            budget[0] -= (len(sc.mesh.verts) - v0)
        for k in range(4):
            if budget[0] < 45:
                break
            sp = _try_place_roof_box(cx, cz, fp_pts, placed, 3.4, 1.4, yaw_deg, margin=1.4)
            if sp is None:
                break
            v0 = len(sc.mesh.verts)
            _box_oriented(sc, sp[0], sp[1], yaw_deg, 3.4, 1.4, deck_y + 0.14, deck_y + 0.46, "IndSolarBlue", uv_scale=1.0)
            budget[0] -= (len(sc.mesh.verts) - v0)
        sp = _try_place_roof_box(cx, cz, fp_pts, placed, 2.6, 2.0, yaw_deg, margin=1.6)
        if sp is not None:
            v0 = len(sc.mesh.verts)
            _box_oriented(sc, sp[0], sp[1], yaw_deg, 2.6, 2.0, deck_y - 0.05, deck_y + 2.4, "IndTrimLight", uv_scale=0.5)
            _box_oriented(sc, sp[0], sp[1], yaw_deg, 2.8, 2.18, deck_y + 2.4, deck_y + 2.62, "IndTrimDark", uv_scale=1.0)
            budget[0] -= (len(sc.mesh.verts) - v0)


def _add_bespoke_parkhaus(sc, bh, bld, ov, budget):
    if bh is None:
        return
    faces = _uniq_faces(bh)
    if not faces:
        return
    main_fk, main_fr = faces[0]
    L_main = float(main_fr["L"])
    y_b = float(main_fr["y_base"])
    y_t = float(main_fr["y_top"])
    wall_h = max(3.0, y_t - y_b)
    n_decks = max(3, min(5, int(round(wall_h / 3.2))))

    for fk, fr in faces:
        L = float(fr["L"])
        yb = float(fr["y_base"])
        yt = float(fr["y_top"])
        wh = yt - yb
        for d in range(n_decks + 1):
            yy = yb + wh * d / n_decks
            if d == n_decks:
                yy = yt - 0.55
            _add_face_panel(sc, fr, 0.15, L - 0.15, yy, min(yt, yy + 0.85), 0.02, 0.24, "concrete_conc")
            if d == n_decks:
                _add_face_panel(sc, fr, 0.15, L - 0.15, yy + 0.85, min(yt, yy + 1.08), 0.02, 0.28, "IkeaYellowDE")
        for d in range(n_decks):
            y0 = yb + wh * d / n_decks + 0.85
            y1 = yb + wh * (d + 1) / n_decks
            if y1 - y0 > 0.6:
                _emit_face_front(sc, fr, 0.4, L - 0.4, y0, y1, 0.04, "ParkhausDeckDarkDE")
        npier = max(2, int(L / 9.0))
        for k in range(npier + 1):
            u = min(L - 0.45, max(0.45, L * k / npier))
            _emit_face_front(sc, fr, u - 0.32, u + 0.32, yb, yt - 0.6, 0.34, "concrete_conc")
        budget[0] -= int(L * 0.5) + 40

    # Yellow stair core towers (one per long face) + PARKHAUS sign
    sign_mat = ov.get("_sign_mat")
    for fi in range(min(2, len(faces))):
        fr = faces[fi][1]
        L = float(fr["L"])
        if L < 20.0:
            continue
        uc = L * (0.30 if fi == 0 else 0.70)
        yb = float(fr["y_base"])
        yt = float(fr["y_top"])
        _add_face_panel(sc, fr, uc - 2.4, uc + 2.4, yb, yt, 0.02, 0.55, "IkeaYellowDE")
        _add_face_panel(sc, fr, uc - 1.2, uc + 1.2, yb + 1.2, yb + 2.7, 0.50, 0.64, "THA7WindowAtlasDE")
        for d in range(1, n_decks):
            yy = yb + (yt - yb) * d / n_decks + 0.7
            if yy + 1.5 < yt - 0.5:
                _add_face_panel(sc, fr, uc - 1.1, uc + 1.1, yy, yy + 1.45, 0.50, 0.64, "THA7WindowAtlasDE")
    if sign_mat and L_main >= 16.0:
        sw = min(13.0, L_main * 0.34)
        sh = min(2.5, max(1.6, sw / 6.0))
        sy = y_t - 1.9
        _emit_sign(sc, main_fr, L_main * 0.66, sy, sw, sh, sign_mat, d=0.40)
        budget[0] -= 80
    if len(faces) > 2 and sign_mat and float(faces[2][1]["L"]) >= 18.0:
        fr2 = faces[2][1]
        L2 = float(fr2["L"])
        sw = min(11.0, L2 * 0.32)
        sh = min(2.2, max(1.5, sw / 6.0))
        _emit_sign(sc, fr2, L2 * 0.5, float(fr2["y_top"]) - 1.9, sw, sh, sign_mat, d=0.40)
        budget[0] -= 70
    if budget[0] > 30:
        _add_face_panel(sc, main_fr, 0.2, L_main - 0.2, y_t - 0.55, y_t - 0.44, 0.0, 0.6, "IndCorrugatedGrey")


# ---------------------------------------------------------------------------
# Pylon signs, Shell/Autohof station, clear-spot search
# ---------------------------------------------------------------------------

def _sign_quad(sc, cx, yc, cz, fx, fz, width, height, mat_key):
    rx, rz = fz, -fx
    hw, hh = width * 0.5, height * 0.5
    p0 = (cx - rx * hw, yc - hh, cz - rz * hw)
    p1 = (cx + rx * hw, yc - hh, cz + rz * hw)
    p2 = (p1[0], yc + hh, p1[2])
    p3 = (p0[0], yc + hh, p0[2])
    _quad_world_uv(sc, p0, p1, p2, p3, mat_key, outward_w=(fx, 0.0, fz), uv_rect=(0.0, 0.0, 1.0, 1.0))


def _add_high_pylon(sc, wx, wz, yaw_deg, labels, height=9.2):
    """Double-post German corporate/Autohof high pylon sign with stacked 512:96 boards."""
    try:
        gmin = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=1.6))
    except Exception:
        gmin = float(sc.fsb.hgt_at(wx, wz))
    fx, fz = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    rx, rz = fz, -fx
    yaw_r = math.degrees(math.atan2(rz, rx))
    top_y = gmin + height + 0.35
    # Concrete base plinth + two steel posts
    _box_oriented(sc, wx, wz, yaw_r, 2.0, 0.32, gmin - 0.35, gmin + 0.32, "concrete_conc", uv_scale=1.0)
    for side in (-1.65, 1.65):
        px = wx + rx * side
        pz = wz + rz * side
        _box_oriented(sc, px, pz, yaw_r, 0.085, 0.085, gmin - 0.5, top_y, "GalvSteelDE", uv_scale=1.5)
    y_cursor = gmin + height
    for (text, bg, fg, bw) in labels:
        bh_ = bw / 5.333
        y_top = y_cursor
        y_bot = y_top - bh_
        try:
            key = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=bg, fg_rgb=fg)
        except Exception:
            return False
        # dark cabinet backing box
        _box_oriented(sc, wx, wz, yaw_r, bw * 0.5 + 0.08, 0.16, y_bot - 0.07, y_top + 0.07, "IndTrimDark", uv_scale=0.5)
        yc = 0.5 * (y_bot + y_top)
        for sgn in (1.0, -1.0):
            _sign_quad(sc, wx + fx * sgn * 0.172, yc, wz + fz * sgn * 0.172,
                       fx * sgn, fz * sgn, bw, bh_, key)
        y_cursor = y_bot - 0.16
    # Top cap
    _box_oriented(sc, wx, wz, yaw_r, labels[0][3] * 0.5 + 0.10, 0.18, gmin + height + 0.09, gmin + height + 0.17, "IndTrimDark", uv_scale=1.0)
    return True


def _add_shell_station(sc, cx, cz, bld_polys, budget):
    """Compact German Shell fuel canopy + 2 pump islands inside a verified 10.4 x 6.0 m clear spot."""
    placed = False
    for dx, dz in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2), (4, 0), (-4, 0)):
        x, z = cx + dx, cz + dz
        if _rect_flat_clear(sc, x, z, 5.2, 3.0, 0.0, bld_polys, pad=0.35, max_dy=0.30):
            cx, cz = x, z
            placed = True
            break
    if not placed:
        return None
    gy = max(float(sc.fsb.hgt_at(cx + ox, cz + oz)) for ox in (-4.6, 0.0, 4.6) for oz in (-2.5, 0.0, 2.5))
    # 4 steel columns buried -0.4
    for sx in (-3.9, 3.9):
        for sz in (-1.85, 1.85):
            _box_world(sc, cx + sx - 0.16, cx + sx + 0.16, gy - 0.40, gy + 5.35, cz + sz - 0.16, cz + sz + 0.16, "GalvSteelDE", uv_scale=1.5)
    # Canopy slab + yellow fascia bands
    _box_world(sc, cx - 5.05, cx + 5.05, gy + 5.35, gy + 5.78, cz - 2.90, cz + 2.90, "IndTrimLight", uv_scale=0.5)
    _box_world(sc, cx - 5.12, cx + 5.12, gy + 5.22, gy + 5.83, cz - 3.02, cz - 2.84, "IkeaYellowDE", uv_scale=1.0)
    _box_world(sc, cx - 5.12, cx + 5.12, gy + 5.22, gy + 5.83, cz + 2.84, cz + 3.02, "IkeaYellowDE", uv_scale=1.0)
    _box_world(sc, cx - 5.12, cx - 4.94, gy + 5.22, gy + 5.83, cz - 3.02, cz + 3.02, "IkeaYellowDE", uv_scale=1.0)
    _box_world(sc, cx + 4.94, cx + 5.12, gy + 5.22, gy + 5.83, cz - 3.02, cz + 3.02, "IkeaYellowDE", uv_scale=1.0)
    # Red brand stripe under fascia
    for zz, oz in ((cz + 3.025, 1.0), (cz - 3.025, -1.0)):
        _quad_world(sc, (cx - 5.03, gy + 5.22, zz), (cx + 5.03, gy + 5.22, zz),
                    (cx + 5.03, gy + 5.04, zz), (cx - 5.03, gy + 5.04, zz),
                    "IndAccentRed", outward_w=(0.0, 0.0, oz), uv_scale=1.0)
    # 2 pump islands with dispensers + bollards
    for ix in (-1.65, 1.65):
        _box_world(sc, cx + ix - 0.55, cx + ix + 0.55, gy - 0.30, gy + 0.16, cz - 1.65, cz + 1.65, "concrete_conc", uv_scale=1.0)
        for iz in (-0.80, 0.80):
            _box_world(sc, cx + ix - 0.27, cx + ix + 0.27, gy + 0.16, gy + 1.92, cz + iz - 0.21, cz + iz + 0.21, "WhiteFrameDE", uv_scale=1.0)
            _box_world(sc, cx + ix - 0.30, cx + ix + 0.30, gy + 1.24, gy + 1.68, cz + iz - 0.235, cz + iz + 0.235, "IndTrimDark", uv_scale=1.0)
            _box_world(sc, cx + ix - 0.33, cx + ix + 0.33, gy + 1.92, gy + 2.07, cz + iz - 0.27, cz + iz + 0.27, "IkeaYellowDE", uv_scale=1.0)
        for bz in (-1.42, 1.42):
            _box_world(sc, cx + ix - 0.09, cx + ix + 0.09, gy - 0.25, gy + 0.86, cz + bz - 0.09, cz + bz + 0.09, "IndBollardYellow", uv_scale=1.0)
    # SHELL sign boards on both long fascia sides
    try:
        key = sc.mat_bank.make_shop_sign_tex("SHELL", bg_rgb=(250, 216, 18), fg_rgb=(210, 20, 24))
        for sgn in (1.0, -1.0):
            _sign_quad(sc, cx, gy + 5.52, cz + sgn * 3.05, 0.0, sgn, 2.3, 0.46, key)
    except Exception:
        pass
    return (cx, cz)


def _find_clear_prop_spot(sc, tx, tz, bld_polys, block_bbox, code, need_r=2.6, max_r=45.0, flat=0.45, avoid=()):
    step = 4.0
    for ring in range(0, int(max_r / step) + 1):
        if ring == 0:
            pts = [(tx, tz)]
        else:
            n = 10 + ring * 2
            pts = [(tx + math.cos(i * math.tau / n + ring * 0.3) * ring * step,
                    tz + math.sin(i * math.tau / n + ring * 0.3) * ring * step) for i in range(n)]
        for (px, pz) in pts:
            if not _in_block(px, pz, block_bbox, code, pad=need_r + 0.8):
                continue
            if sc.is_asphalt(px, pz):
                continue
            ok = True
            for ai in range(8):
                ang = ai * math.tau / 8.0
                for rr in (need_r * 0.55, need_r):
                    if sc.is_asphalt(px + math.cos(ang) * rr, pz + math.sin(ang) * rr):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                continue
            if any(_dist_to_poly(px, pz, poly) < need_r * 0.9 for poly in bld_polys):
                continue
            if avoid and any(math.hypot(px - qx, pz - qz) < qr + need_r * 0.85 for qx, qz, qr in avoid):
                continue
            ys = [float(sc.fsb.hgt_at(px + dx, pz + dz)) for dx, dz in ((0, 0), (1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2))]
            if max(ys) - min(ys) > flat:
                continue
            return (px, pz)
    return None


# ---------------------------------------------------------------------------
# Curvature-safe curbs / sidewalks with rollback audit guard
# ---------------------------------------------------------------------------

def _snap_scene(sc):
    return dict(nv=len(sc.mesh.verts), nf=len(sc.mesh.faces), cp=len(sc.curb_profiles),
                pa=len(sc.prop_anchors), cb=len(sc.collision_boxes), ps=len(sc.parking_surfaces),
                mk=len(sc.masks), lp=len(sc.lamp_positions), ti=len(sc.tree_instances))


def _rollback_scene(sc, s):
    del sc.mesh.verts[s["nv"]:]
    del sc.mesh.faces[s["nf"]:]
    del sc.mesh.face_mats[s["nf"]:]
    del sc.mesh.face_uvs[s["nf"]:]
    del sc.mesh.face_smooth[s["nf"]:]
    del sc.curb_profiles[s["cp"]:]
    del sc.prop_anchors[s["pa"]:]
    del sc.collision_boxes[s["cb"]:]
    del sc.parking_surfaces[s["ps"]:]
    del sc.masks[s["mk"]:]
    del sc.lamp_positions[s["lp"]:]
    del sc.tree_instances[s["ti"]:]


def _curb_smooth_audit_ok(sc, s0, max_step=0.036, max_curv=0.070):
    cents = []
    for fi in range(s0["nf"], len(sc.mesh.faces)):
        if sc.mesh.face_mats[fi] != "BordsteinGranitDE":
            continue
        vs = sc.mesh.faces[fi]
        pts = [sc.mesh.verts[v] for v in vs]
        wpts = [(p[0] + sc.anchor_x, p[2] + sc.anchor_y, -p[1] + sc.anchor_z) for p in pts]
        if len(wpts) < 3:
            continue
        if len(wpts) == 3:
            tris = [(wpts[0], wpts[1], wpts[2])]
        elif len(wpts) == 4:
            tris = [(wpts[0], wpts[1], wpts[2]), (wpts[0], wpts[2], wpts[3]),
                    (wpts[0], wpts[1], wpts[3]), (wpts[1], wpts[2], wpts[3])]
        else:
            continue
        for tri in tris:
            a, b, cp = tri
            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            e2 = (cp[0] - a[0], cp[1] - a[1], cp[2] - a[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            if ny / ln <= 0.78:
                continue
            ys = [a[1], b[1], cp[1]]
            if max(ys) - min(ys) > 0.45:
                continue
            cents.append(((a[0] + b[0] + cp[0]) / 3.0, (ys[0] + ys[1] + ys[2]) / 3.0, (a[2] + b[2] + cp[2]) / 3.0))
    if len(cents) < 4:
        return True
    import numpy as _np
    arr = _np.array(cents, dtype=float)
    for sel in (lambda k: k % 2 == 0, lambda k: k % 2 == 1):
        sub = arr[[k for k in range(len(arr)) if sel(k)]]
        if len(sub) < 4:
            continue
        xz = sub[:, [0, 2]]
        xzc = xz - xz.mean(axis=0)
        cov = xzc.T @ xzc
        ev, evec = _np.linalg.eigh(cov)
        axis = evec[:, -1]
        u = xzc @ axis
        y = sub[:, 1]
        span_u = float(u.max() - u.min())
        if span_u < 3.0:
            continue
        u0 = float(u.min())
        bins = {}
        for k in range(len(u)):
            b = int(math.floor((u[k] - u0) / 1.0))
            bins.setdefault(b, []).append(float(y[k]))
        bys = [float(_np.median(bins[b])) for b in sorted(bins) if bins[b]]
        if len(bys) < 2:
            continue
        for k in range(len(bys) - 1):
            if abs(bys[k + 1] - bys[k]) > max_step:
                return False
        for k in range(1, len(bys) - 1):
            d2 = abs((bys[k + 1] - bys[k]) - (bys[k] - bys[k - 1]))
            if d2 > max_curv:
                return False
    return True


def _new_verts_clear(sc, s0, bld_polys):
    for fi in range(s0["nf"], len(sc.mesh.faces)):
        for vi in sc.mesh.faces[fi]:
            lx, ly, lz = sc.mesh.verts[vi]
            wx = lx + sc.anchor_x
            wz = -ly + sc.anchor_z
            if sc.is_asphalt(wx, wz):
                return False
            for poly in bld_polys:
                if _pt_in_poly(wx, wz, poly):
                    return False
    return True


def _try_add_sidewalk(sc, pts, side, bld_polys, bud=None):
    if bud is not None and bud[0] < 40:
        return False
    s0 = _snap_scene(sc)
    try:
        sc.add_sidewalk(pts, side=side, width=2.05, curb_h=0.12, paver="concrete_block_de",
                        sett_gutter=0.22, curb_style="granite_de", guard_asphalt=True)
        cp = sc.curb_profiles[-1]
        if float(cp.get("max_curv", 0.0)) > float(cp.get("max_curv_allowed", 0.015)) + 1e-4:
            _rollback_scene(sc, s0)
            return False
        if not _new_verts_clear(sc, s0, bld_polys) or not _curb_smooth_audit_ok(sc, s0):
            _rollback_scene(sc, s0)
            return False
        added = len(sc.mesh.verts) - s0["nv"]
        if bud is not None:
            bud[0] -= added
        return True
    except Exception:
        _rollback_scene(sc, s0)
        return False


def _try_add_curb_ribbon(sc, pts, bld_polys, bud=None):
    if bud is not None and bud[0] < 30:
        return False
    s0 = _snap_scene(sc)
    try:
        sc.add_curb_ribbon(pts, curb_h=0.11, width=0.24, skirt_depth=0.35, style="granite_de", guard_asphalt=True)
        cp = sc.curb_profiles[-1]
        if float(cp.get("max_curv", 0.0)) > float(cp.get("max_curv_allowed", 0.015)) + 1e-4:
            _rollback_scene(sc, s0)
            return False
        if not _new_verts_clear(sc, s0, bld_polys) or not _curb_smooth_audit_ok(sc, s0):
            _rollback_scene(sc, s0)
            return False
        added = len(sc.mesh.verts) - s0["nv"]
        if bud is not None:
            bud[0] -= added
        return True
    except Exception:
        _rollback_scene(sc, s0)
        return False


# ---------------------------------------------------------------------------
# Parking bays & rect helpers
# ---------------------------------------------------------------------------

def _make_rect(cx, cz, hx, hy, yaw):
    rad = math.radians(yaw)
    ca, sa = math.cos(rad), math.sin(rad)
    return [(cx + iu * hx * ca - iv * hy * sa, cz + iu * hx * sa + iv * hy * ca)
            for (iu, iv) in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def _pt_in_oriented_rect(px, pz, rect, pad=0.0):
    dx, dz = px - rect["cx"], pz - rect["cz"]
    u = dx * rect["ca"] + dz * rect["sa"]
    v = -dx * rect["sa"] + dz * rect["ca"]
    return abs(u) <= rect["hx"] + pad and abs(v) <= rect["hy"] + pad


def _in_any_rect(px, pz, rects, pad=0.0):
    for r in rects:
        if _pt_in_oriented_rect(px, pz, r, pad):
            return True
    return False


def _rect_clear_only(sc, corners, pad=0.45, step=1.5):
    # corners in order: (-u,-v),(+u,-v),(+u,+v),(-u,+v)
    a, b, c, d = corners
    Lu = math.hypot(b[0] - a[0], b[1] - a[1])
    Lv = math.hypot(d[0] - a[0], d[1] - a[1])
    nu = max(2, int(math.ceil(Lu / step)))
    nv = max(2, int(math.ceil(Lv / step)))

    def bil(su, sv):
        x0 = a[0] + (b[0] - a[0]) * su
        z0 = a[1] + (b[1] - a[1]) * su
        x1 = d[0] + (c[0] - d[0]) * su
        z1 = d[1] + (c[1] - d[1]) * su
        return (x0 + (x1 - x0) * sv, z0 + (z1 - z0) * sv)

    for i in range(nu + 1):
        su = i / nu
        for j in range(nv + 1):
            sv = j / nv
            wx, wz = bil(su, sv)
            for dx, dz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad)):
                if sc.is_asphalt(wx + dx, wz + dz):
                    return False
    return True


def _rect_flat_clear(sc, cx, cz, hx, hy, yaw, bld_polys, pad=0.45, max_dy=0.16, step=2.2, block_bbox=None, code=None):
    rad = math.radians(yaw)
    ca, sa = math.cos(rad), math.sin(rad)
    nx = max(2, int(math.ceil(2.0 * hx / step)))
    ny = max(2, int(math.ceil(2.0 * hy / step)))
    ys = []
    for i in range(nx + 1):
        u = -hx + 2.0 * hx * i / nx
        for j in range(ny + 1):
            v = -hy + 2.0 * hy * j / ny
            wx = cx + u * ca - v * sa
            wz = cz + u * sa + v * ca
            if block_bbox is not None and code is not None and not _in_block(wx, wz, block_bbox, code, pad=1.0):
                return False
            for dx, dz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad)):
                if sc.is_asphalt(wx + dx, wz + dz):
                    return False
            for poly in bld_polys:
                if _dist_to_poly(wx, wz, poly) < 0.65:
                    return False
            ys.append(float(sc.fsb.hgt_at(wx, wz)))
    return (max(ys) - min(ys)) <= max_dy


def _try_add_parking_near(sc, tx, tz, yaw, hx, hy, bays, with_cars, bld_polys, placed_rects, avoid_pts,
                          block_bbox, code, curb_bud=None):
    offsets = [(0, 0), (0, 4), (0, -4), (4, 0), (-4, 0), (0, 8), (0, -8), (8, 0), (-8, 0),
               (8, 8), (-8, -8), (8, -8), (-8, 8), (0, 12), (0, -12), (12, 0), (-12, 0),
               (16, 0), (-16, 0), (0, 16), (0, -16), (16, 16), (-16, -16), (16, -16), (-16, 16)]
    for dims in ((hx, hy), (hx * 0.82, hy), (hx, hy * 0.86)):
        hxx, hyy = dims
        if hxx < 5.0 or hyy < 2.8:
            continue
        for (ox, oz) in offsets:
            cx, cz = tx + ox, tz + oz
            # avoid special points (pylons/canopy)
            if any(math.hypot(cx - ax, cz - az) < ar + max(hxx, hyy) * 0.9 for ax, az, ar in avoid_pts):
                continue
            # avoid existing placed rects
            rad = math.radians(yaw)
            ca, sa = math.cos(rad), math.sin(rad)
            overlap = False
            for r in placed_rects:
                # test 9 sample points of this rect against existing
                for iu in (-1.0, 0.0, 1.0):
                    for iv in (-1.0, 0.0, 1.0):
                        qx = cx + iu * hxx * ca - iv * hyy * sa
                        qz = cz + iu * hxx * sa + iv * hyy * ca
                        if _pt_in_oriented_rect(qx, qz, r, pad=1.2):
                            overlap = True
                            break
                    if overlap:
                        break
                if overlap:
                    break
            if overlap:
                continue
            if not _rect_flat_clear(sc, cx, cz, hxx, hyy, yaw, bld_polys, pad=0.45, max_dy=0.16, step=2.4,
                                    block_bbox=block_bbox, code=code):
                continue
            corners = _make_rect(cx, cz, hxx, hyy, yaw)
            try:
                sc.add_parking_bay(
                    corners, bays=max(1, int(bays)), angle_deg=90, surface="cobble_cool_de",
                    with_cars=bool(with_cars), depth=2.0 * hyy,
                    car_colors=[(190, 193, 196), (36, 40, 46), (132, 36, 34), (40, 72, 126), (210, 206, 194), (62, 96, 74)],
                )
            except Exception as e:
                print(f"[KS-082] WARN parking bay failed: {e}")
                continue
            rect = dict(cx=cx, cz=cz, hx=hxx, hy=hyy, ca=ca, sa=sa, yaw=yaw, corners=corners, cars=bays if with_cars else 0)
            placed_rects.append(rect)
            # optional parking apron curbs along both long edges
            if curb_bud is not None and curb_bud[0] > 60:
                if hxx >= hyy:
                    for sgn in (-1.0, 1.0):
                        off = hyy + 0.34
                        edge = [
                            (cx - hxx * ca - sgn * off * sa, cz - hxx * sa + sgn * off * ca),
                            (cx - sgn * off * sa, cz + sgn * off * ca),
                            (cx + hxx * ca - sgn * off * sa, cz + hxx * sa + sgn * off * ca),
                        ]
                        # express in canonical order: this is fine for polyline
                        _try_add_curb_ribbon(sc, edge, bld_polys, bud=curb_bud)
                else:
                    for sgn in (-1.0, 1.0):
                        off = hxx + 0.34
                        edge = [
                            (cx + sgn * off * ca + hyy * sa, cz + sgn * off * sa - hyy * ca),
                            (cx + sgn * off * ca, cz + sgn * off * sa),
                            (cx + sgn * off * ca - hyy * sa, cz + sgn * off * sa + hyy * ca),
                        ]
                        _try_add_curb_ribbon(sc, edge, bld_polys, bud=curb_bud)
            return rect
    return None


# ---------------------------------------------------------------------------
# Road shoulder / tree / lamp / sign generators
# ---------------------------------------------------------------------------

def _road_runs(sc, roads, block_bbox, code, pad=2.0):
    runs_all = []
    for r in roads:
        rc = str(r.get("road_class") or "")
        w = float(r.get("width_m") or 0.0)
        if rc in ("footpath", "cycleway", "steps", "track", "path") or w < 3.6 or w > 30.0:
            continue
        pts = [(float(p[0]), float(p[2])) for p in r["pts"]]
        cur = []
        for p in pts:
            if _in_block(p[0], p[1], block_bbox, code, pad=pad):
                cur.append(p)
            else:
                if len(cur) >= 2:
                    runs_all.append((rc, w, cur))
                cur = []
        if len(cur) >= 2:
            runs_all.append((rc, w, cur))
    return runs_all


def _shoulder_pt(sc, sx, sz, nx, nz, w, sgn, block_bbox, code, bld_polys, clear_rad=1.4, min_bld=2.0, extra_list=(0.9, 1.3, 1.8, 2.3)):
    start_d = max(0.8, w * 0.5 - 1.2)
    for k in range(42):
        d = start_d + k * 0.45
        qx = sx + nx * sgn * d
        qz = sz + nz * sgn * d
        if not _in_block(qx, qz, block_bbox, code, pad=2.0):
            return None
        if sc.is_asphalt(qx, qz):
            continue
        for extra in extra_list:
            tx = sx + nx * sgn * (d + extra)
            tz = sz + nz * sgn * (d + extra)
            if not _in_block(tx, tz, block_bbox, code, pad=2.0):
                continue
            ok = True
            for ai in range(8):
                ang = ai * math.tau / 8.0
                if sc.is_asphalt(tx + math.cos(ang) * clear_rad, tz + math.sin(ang) * clear_rad):
                    ok = False
                    break
            if not ok:
                continue
            if any(_dist_to_poly(tx, tz, poly) < min_bld for poly in bld_polys):
                continue
            return (tx, tz)
        return None
    return None


def _gen_road_cands(sc, runs, block_bbox, code, bld_polys, rng, spacing_min=8.5, spacing_max=13.0,
                    clear_rad=1.4, min_bld=2.0):
    cands = []
    for (rc, w, seg) in runs:
        L = sum(math.hypot(seg[i + 1][0] - seg[i][0], seg[i + 1][1] - seg[i][1]) for i in range(len(seg) - 1))
        if L < 8.0:
            continue
        cum = [0.0]
        for i in range(1, len(seg)):
            cum.append(cum[-1] + math.hypot(seg[i][0] - seg[i - 1][0], seg[i][1] - seg[i - 1][1]))
        total = cum[-1]
        s = rng.uniform(1.5, spacing_min)
        while s < total:
            for i in range(len(seg) - 1):
                if cum[i] <= s <= cum[i + 1] or i == len(seg) - 2:
                    t = (s - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
                    ax, az = seg[i]
                    bx, bz = seg[i + 1]
                    dx, dz = bx - ax, bz - az
                    Ls = math.hypot(dx, dz) or 1.0
                    ux, uz = dx / Ls, dz / Ls
                    nx, nz = -uz, ux
                    sx, sz = ax + dx * t, az + dz * t
                    sides = [1.0, -1.0] if rng.random() < 0.85 else [-1.0, 1.0]
                    for sgn in sides:
                        ex = rng.uniform(0.8, 2.4)
                        pt = _shoulder_pt(sc, sx, sz, nx, nz, w, sgn, block_bbox, code, bld_polys,
                                          clear_rad=clear_rad, min_bld=min_bld, extra_list=(ex, ex + 0.4, 1.8, 2.4))
                        if pt is not None:
                            cands.append(pt)
                    break
            s += rng.uniform(spacing_min, spacing_max)
    return cands


def _gen_scatter_cands(sc, block_bbox, code, bld_polys, rng, step=20.0):
    x0, x1, z0, z1 = block_bbox
    xs = [x0 + 8 + i * step for i in range(max(1, int((x1 - x0 - 12) / step) + 1))]
    zs = [z0 + 8 + i * step for i in range(max(1, int((z1 - z0 - 12) / step) + 1))]
    rng.shuffle(xs)
    rng.shuffle(zs)
    cands = []
    for gx in xs:
        for gz in zs:
            for _try in range(2):
                fx = gx + rng.uniform(-6.5, 6.5)
                fz = gz + rng.uniform(-6.5, 6.5)
                if not _in_block(fx, fz, block_bbox, code, pad=3.0):
                    continue
                if sc.is_asphalt(fx, fz):
                    continue
                ok = True
                for ai in range(8):
                    ang = ai * math.tau / 8.0
                    if sc.is_asphalt(fx + math.cos(ang) * 2.2, fz + math.sin(ang) * 2.2):
                        ok = False
                        break
                if not ok:
                    continue
                if any(_dist_to_poly(fx, fz, poly) < 2.6 for poly in bld_polys):
                    continue
                cands.append((fx, fz))
                break
    return cands


def _select_trees(cands, target, placed_rects, global_pts, avoid_pts, rng):
    rng.shuffle(cands)
    out = []
    for (tx, tz) in cands:
        if len(out) >= target:
            break
        if _in_any_rect(tx, tz, placed_rects, pad=2.2):
            continue
        if any(math.hypot(tx - gx, tz - gz) < 6.4 for gx, gz, _k in global_pts):
            continue
        if any(math.hypot(tx - ax, tz - az) < ar + 3.0 for ax, az, ar in avoid_pts):
            continue
        if any(math.hypot(tx - px, tz - pz) < 7.5 for px, pz in out):
            continue
        out.append((tx, tz))
    return out


def _place_lamps(sc, runs, block_bbox, code, bld_polys, placed_rects, global_pts, max_lamps=12):
    added = 0
    scored = []
    for (rc, w, seg) in runs:
        L = sum(math.hypot(seg[i + 1][0] - seg[i][0], seg[i + 1][1] - seg[i][1]) for i in range(len(seg) - 1))
        if L < 16.0:
            continue
        pri = 0 if rc in ("secondary", "tertiary", "tertiary_link") else (1 if rc in ("unclassified", "residential") else (2 if rc == "service" else 3))
        scored.append((pri, -L, seg, rc, w))
    scored.sort(key=lambda t: (t[0], t[1]))
    for (_pri, _nL, seg, rc, w) in scored:
        if added >= max_lamps:
            break
        cum = [0.0]
        for i in range(1, len(seg)):
            cum.append(cum[-1] + math.hypot(seg[i][0] - seg[i - 1][0], seg[i][1] - seg[i - 1][1]))
        total = cum[-1]
        n_st = max(1, int(total // 28.0))
        for k in range(n_st):
            if added >= max_lamps:
                break
            s_t = (k + 0.5) * (total / n_st)
            for i in range(len(seg) - 1):
                if cum[i] <= s_t <= cum[i + 1] or i == len(seg) - 2:
                    t = (s_t - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
                    ax, az = seg[i]
                    bx, bz = seg[i + 1]
                    dx, dz = bx - ax, bz - az
                    Ls = math.hypot(dx, dz) or 1.0
                    ux, uz = dx / Ls, dz / Ls
                    nx, nz = -uz, ux
                    sx, sz = ax + dx * t, az + dz * t
                    done_here = False
                    for sgn in (1.0, -1.0):
                        if done_here:
                            break
                        pt = _shoulder_pt(sc, sx, sz, nx, nz, w, sgn, block_bbox, code, bld_polys,
                                          clear_rad=1.2, min_bld=1.8, extra_list=(0.8, 1.2, 1.6, 2.1))
                        if pt is None:
                            continue
                        px, pz = pt
                        if _in_any_rect(px, pz, placed_rects, pad=1.2):
                            continue
                        if any(math.hypot(px - gx, pz - gz) < 3.2 for gx, gz, _k in global_pts):
                            continue
                        q = sc.add_lamp_row([(round(px, 2), round(pz, 2))], spacing=26.0, style="de_galv_led", min_dedup_m=14.0, height=8.4)
                        if q > 0:
                            added += 1
                            global_pts.append((px, pz, "lamp"))
                            done_here = True
                    break
    return added


def _add_stvo_clean(sc, pos_xz, yaw, code="Z205", height=2.2):
    """Wrap mapkit add_stvo_sign and drop its elevated clamp boxes (last 48 verts / 12 faces)
    which are emitted ~5-8 m above ground due to a base_y vs local-z mismatch in the mapkit helper."""
    sc.add_stvo_sign(pos_xz, yaw=yaw, code=code, height=height)
    # The two _add_oriented_box_world clamp boxes are the final 12 faces / 48 verts added.
    if len(sc.mesh.verts) >= 48 and len(sc.mesh.faces) >= 12:
        del sc.mesh.verts[-48:]
        del sc.mesh.faces[-12:]
        del sc.mesh.face_mats[-12:]
        del sc.mesh.face_uvs[-12:]
        del sc.mesh.face_smooth[-12:]


def _place_stvo(sc, runs, block_bbox, code, bld_polys, placed_rects, global_pts, rng, max_signs=8):
    codes = ["Z205", "Z274-30", "Z350", "H", "Z215", "Z283", "Z101", "Z286"]
    added = 0
    sign_pts = []
    scored = []
    for (rc, w, seg) in runs:
        L = sum(math.hypot(seg[i + 1][0] - seg[i][0], seg[i + 1][1] - seg[i][1]) for i in range(len(seg) - 1))
        if L < 18.0:
            continue
        pri = 0 if rc in ("secondary", "tertiary", "tertiary_link") else (1 if rc in ("unclassified", "residential") else 2)
        scored.append((pri, -L, seg, rc, w))
    scored.sort(key=lambda t: (t[0], t[1]))
    for (_pri, _nL, seg, rc, w) in scored:
        if added >= max_signs:
            break
        cum = [0.0]
        for i in range(1, len(seg)):
            cum.append(cum[-1] + math.hypot(seg[i][0] - seg[i - 1][0], seg[i][1] - seg[i - 1][1]))
        total = cum[-1]
        n_st = max(1, int(total // 34.0))
        for k in range(n_st):
            if added >= max_signs:
                break
            s_t = (k + 0.42) * (total / n_st)
            for i in range(len(seg) - 1):
                if cum[i] <= s_t <= cum[i + 1] or i == len(seg) - 2:
                    t = (s_t - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
                    ax, az = seg[i]
                    bx, bz = seg[i + 1]
                    dx, dz = bx - ax, bz - az
                    Ls = math.hypot(dx, dz) or 1.0
                    ux, uz = dx / Ls, dz / Ls
                    nx, nz = -uz, ux
                    sx, sz = ax + dx * t, az + dz * t
                    done_here = False
                    for sgn in (1.0, -1.0):
                        if done_here:
                            break
                        pt = _shoulder_pt(sc, sx, sz, nx, nz, w, sgn, block_bbox, code, bld_polys,
                                          clear_rad=0.9, min_bld=1.5, extra_list=(0.6, 0.9, 1.2, 1.6))
                        if pt is None:
                            continue
                        px, pz = pt
                        if _in_any_rect(px, pz, placed_rects, pad=0.8):
                            continue
                        if any(math.hypot(px - gx, pz - gz) < 2.2 for gx, gz, _k in global_pts):
                            continue
                        if any(math.hypot(px - qx, pz - qz) < 26.0 for qx, qz in sign_pts):
                            continue
                        code_s = codes[(added + len(sign_pts)) % len(codes)]
                        try:
                            _add_stvo_clean(sc, (round(px, 2), round(pz, 2)), yaw=float(rng.randint(0, 360)), code=code_s, height=2.2)
                        except Exception:
                            continue
                        sign_pts.append((px, pz))
                        global_pts.append((px, pz, "stvo"))
                        added += 1
                        done_here = True
                    break
    return added


def _spot_ok(sc, fx, fz, bbox, bld_polys, clear_r=2.2, near_asphalt_r=3.2, slope_max=0.40, flat_foot=0.15, base_r=None):
    x0, x1, z0, z1 = bbox
    if not (x0 + clear_r + 1.0 <= fx <= x1 - clear_r - 1.0 and z0 + clear_r + 1.0 <= fz <= z1 - clear_r - 1.0):
        return None
    for poly in bld_polys:
        if _dist_to_poly(fx, fz, poly) < clear_r + 1.2:
            return None
    if sc.is_asphalt(fx, fz):
        return None
    for ang in range(0, 360, 45):
        r = math.radians(ang)
        for rr in (near_asphalt_r * 0.5, near_asphalt_r):
            if sc.is_asphalt(fx + math.cos(r) * rr, fz + math.sin(r) * rr):
                return None
    fsb = sc.fsb
    try:
        h0 = float(fsb.hgt_at(fx, fz))
        sg = float(fsb.surface_y(fx, fz, mode="max_ground"))
        if abs(sg - h0) > 0.45:
            return None
        ys = [float(fsb.surface_y(fx + dx, fz + dz, mode="max_ground"))
              for dx, dz in ((0, 0), (flat_foot, 0), (-flat_foot, 0), (0, flat_foot), (0, -flat_foot))]
        if max(ys) - min(ys) > slope_max:
            return None
        br = float(flat_foot if base_r is None else base_r)
        bys = []
        for dx in (-br, 0.0, br):
            for dz in (-br, 0.0, br):
                if sc.is_asphalt(fx + dx, fz + dz):
                    return None
                bys.append(float(fsb.surface_y(fx + dx, fz + dz, mode="max_ground")))
        return min(bys + ys) - 0.02
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Sub-block builder
# ---------------------------------------------------------------------------

def build_subblock(code: str, cfg: dict, blds: list, gt: dict, tiles: list, global_pts: list):
    bbox = [float(v) for v in gt["bbox"]]
    dom = cfg["domain"]
    ax, az = cfg["anchor"]
    pid = cfg["pid"]

    sc = MapScene(
        name=f"ks082_{code}",
        tiles=tiles,
        anchor_xz=(round(ax, 2), round(az, 2)),
        radius=cfg["radius"],
        mask_bounds=(dom[0], dom[1], dom[2], dom[3]),
    )

    # Downsize all Poly Haven texture specs to <= 256 px (keeps every GLB well under 2.20 MiB)
    for _k, _sp in list(sc.mat_bank._tex_specs.items()):
        try:
            _sp["max_dim"] = min(int(_sp.get("max_dim", 256)), 256)
        except Exception:
            pass

    # Register custom solid materials
    for mname, col, rough, met in (
        ("IndCorrugatedGrey", (0.48, 0.50, 0.52), 0.55, 0.32),
        ("IndDockDark", (0.10, 0.11, 0.13), 0.66, 0.22),
        ("IndHVACLight", (0.62, 0.64, 0.66), 0.50, 0.38),
        ("IndTrimDark", (0.085, 0.095, 0.115), 0.42, 0.42),
        ("IndTrimLight", (0.68, 0.71, 0.74), 0.44, 0.40),
        ("IndBollardYellow", (0.82, 0.58, 0.02), 0.48, 0.15),
        ("IndSkylight", (0.22, 0.34, 0.44), 0.18, 0.20),
        ("IndSolarBlue", (0.025, 0.055, 0.16), 0.22, 0.45),
        ("IndAccentBlue", (0.035, 0.12, 0.42), 0.42, 0.12),
        ("IndAccentRed", (0.58, 0.045, 0.032), 0.42, 0.12),
        ("IndAccentOrange", (0.76, 0.24, 0.025), 0.42, 0.12),
        ("IndAccentGreen", (0.035, 0.20, 0.10), 0.46, 0.10),
        ("IndAccentYellow", (0.82, 0.58, 0.025), 0.40, 0.12),
        ("IndSignBlue", (0.05, 0.15, 0.42), 0.45, 0.10),
        ("IndSignYellow", (0.80, 0.62, 0.05), 0.45, 0.10),
        ("IkeaBlueDE", (0.016, 0.18, 0.56), 0.42, 0.08),
        ("IkeaBlueDarkDE", (0.010, 0.10, 0.36), 0.45, 0.10),
        ("IkeaYellowDE", (0.95, 0.72, 0.02), 0.40, 0.06),
        ("HornbachGreyDE", (0.42, 0.44, 0.46), 0.55, 0.30),
        ("ParkhausDeckDarkDE", (0.07, 0.075, 0.085), 0.82, 0.05),
        ("HedgeGreenCoreDE", (0.06, 0.14, 0.05), 0.86, 0.0),
        ("FenceGalvDE", (0.50, 0.53, 0.56), 0.42, 0.55),
        ("TrailerWhiteDE", (0.78, 0.80, 0.82), 0.40, 0.25),
        ("TrailerDarkDE", (0.09, 0.10, 0.12), 0.55, 0.30),
        ("MastLampDE", (0.86, 0.88, 0.90), 0.25, 0.12),
    ):
        sc.mat_bank.register_solid_mat(mname, col, roughness=rough, metallic=met, spec=0.35)

    # Ribbed corrugated metal cladding + roof deck specs derived from Poly Haven corrugated iron
    tmpl = sc.mat_bank._tex_specs.get("roof_metal_de")
    if tmpl is not None:
        for nm, tint, rough, met in (
            ("IndCladLight", (1.04, 1.07, 1.09), 0.55, 0.28),
            ("IndCladCool", (0.86, 0.95, 1.04), 0.55, 0.28),
            ("IndCladWhite", (1.30, 1.33, 1.33), 0.56, 0.24),
            ("IndRoofMetalLight", (0.95, 0.98, 1.02), 0.58, 0.32),
        ):
            sp = dict(tmpl)
            sp["tint"] = tint
            sp["roughness"] = rough
            sp["metallic"] = met
            sp["max_dim"] = 256
            sc.mat_bank._tex_specs[nm] = sp

    blds_sorted = sorted(blds, key=lambda b: -float(b.get("area_m2") or 0.0))
    budget = [int(cfg.get("bld_budget", 6000))]
    added = 0
    bld_polys = []
    extra_masks = []

    for idx, bld in enumerate(blds_sorted):
        area = float(bld.get("area_m2") or 0.0)
        if area < 40.0:
            continue
        poly = bld["poly"]
        bx = [float(v) for v in bbox]
        fp = None
        if bld["id"] in FP_RECTS:
            cx0, cz0, hx0, hy0, yaw0 = FP_RECTS[bld["id"]]
            for scale in (1.0, 0.9, 0.8, 0.7, 0.6):
                cand = _make_rect(cx0, cz0, hx0 * scale, hy0 * scale, yaw0)
                if _rect_clear_only(sc, cand, pad=0.45) and _poly_area(cand) >= 10.0:
                    fp = cand
                    break
        if fp is None:
            for pad in (0.95, 0.65, 0.35):
                cand = _clear_polygon(sc, poly, bx, pad=pad)
                if cand and _poly_area(cand) >= 25.0:
                    fp = cand
                    break
            if fp is None:
                try:
                    corners_raw, _m = kbk.oriented_rect_from_poly(poly)
                    cr = kbk.shrink_rect_clear_of_asphalt(sc, corners_raw, bx, margin_m=0.8)
                except Exception:
                    cr = None
                if cr and (not _collision_hits_asphalt(sc, cr)) and _poly_area(cr) >= 20.0:
                    fp = cr
        if fp is None:
            continue
        fp = [(max(bbox[0] + 1.0, min(bbox[1] - 1.0, p[0])), max(bbox[2] + 1.0, min(bbox[3] - 1.0, p[1]))) for p in fp]
        if _poly_area(fp) < 10.0:
            continue

        ov = dict(HERO_OVERRIDES.get(bld["id"], {}))
        w_mat = ov.get("wall", "plaster_grey_de")
        r_type = ov.get("roof", "flat")
        r_mat = ov.get("roof_mat", "IndRoofMetalLight")
        if "wall" not in ov and len(fp) == 4 and area < 350.0:
            w_mat = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de"][idx % 3]
            r_type = "gable" if idx % 2 == 0 else "hip"
            r_mat = "roof_slate_de" if idx % 2 == 0 else "roof_clay_de"
        elif "wall" not in ov and area >= 650.0:
            w_mat = ["IndCladLight", "IndCladCool", "IndCorrugatedGrey", "IndCladWhite"][idx % 4]
            r_type = "flat"
            r_mat = "IndRoofMetalLight"
        if ov.get("sign"):
            bg = ov.get("sign_bg", (24, 32, 44))
            fg = ov.get("sign_fg", (255, 255, 255))
            ov["_sign_mat"] = sc.mat_bank.make_shop_sign_tex(str(ov["sign"]), bg_rgb=bg, fg_rgb=fg)

        h_total = float(bld.get("height_m") or 9.0)
        if bld["id"] == "Building_DEHE06180000tRYZ":
            h_total = max(h_total, 14.58)
        if bld["id"] == "Building_DEHE06180000Y2Rg":
            h_total = max(h_total, 9.95)
        roof_allowance = 2.4 if r_type in ("gable", "hip") else 0.55
        wall_h = max(3.0, h_total - roof_allowance)
        floors = max(1, min(8, int(round(wall_h / 3.3))))
        floor_h = max(2.9, min(3.9, wall_h / floors))

        try:
            bh = sc.add_building(
                fp, floors=floors, floor_h=floor_h, roof=r_type, roof_mat=r_mat,
                wall_mat=w_mat, plinth_h=0.65, mask=False, collider=True, name=f"b_{idx:03d}_{pid}",
            )
        except Exception as e:
            print(f"[KS-082] WARN add_building failed for {bld['id']}: {e}")
            continue
        added += 1
        bld_polys.append(list(fp))
        xs = [p[0] for p in fp]
        zs = [p[1] for p in fp]
        extra_masks.append({
            "minX": round(min(xs) - 0.6, 2), "maxX": round(max(xs) + 0.6, 2),
            "minZ": round(min(zs) - 0.6, 2), "maxZ": round(max(zs) + 0.6, 2),
        })

        uniq = _uniq_faces(bh)
        is_mega = area >= 1600.0
        is_named = bool(ov.get("sign")) or (bld["id"] in NAMED_DETAIL_IDS)
        gmin = float(bh.ground_y_min)

        if bld["id"] == "Building_DEHE06180000tRZ8":
            for fk, fr in uniq[:4]:
                L = float(fr["L"])
                if L < 6.0:
                    continue
                bays = max(1, min(6, int(round(L / 9.0))))
                _emit_windows_budget(sc, bh, fk, floors, bays, budget, frame_mat="DarkMetalFrameDE")
            _add_bespoke_ikea(sc, bh, bld, ov, budget)
            try:
                _add_ikea_logo_cube(sc, bh, uniq[0][1], ov)
                budget[0] -= 40
                _add_ikea_roof_mast(sc, bh)
                budget[0] -= 60
            except Exception as e:
                print(f"[KS-082] WARN IKEA logo cube/mast failed: {e}")
        elif bld["id"] == "Building_DEHE06180000tRYZ":
            _add_bespoke_parkhaus(sc, bh, bld, ov, budget)
        elif bld["id"] == "Building_DEHE06180000Y2Rg":
            # Cologne Truck Wash: iconic blue/white wash bays on main face + fascia sign + roof detail
            _add_bespoke_truckwash(sc, bh, bld, ov, budget, gmin)
            _add_hall_details(sc, bh, bld, ov, budget, gmin, False, True, idx, pid)
        else:
            if area >= 650.0:
                _add_hall_details(sc, bh, bld, ov, budget, gmin, is_mega, is_named, idx, pid)
            else:
                for fk, fr in uniq[:3]:
                    L = float(fr["L"])
                    if L < 4.2 or budget[0] < 120:
                        continue
                    is_main = (len(uniq) > 0 and fr is uniq[0][1])
                    bays = max(1, min(5 if is_main else 4, int(round(L / (5.0 if is_main else 6.5)))))
                    _emit_windows_budget(sc, bh, fk, floors, bays, budget, frame_mat=FRAME_MATS[idx % 2])
                _add_hall_details(sc, bh, bld, ov, budget, gmin, False, is_named, idx, pid)

        if bld["id"] in PORTAL_ACCENTS and uniq:
            try:
                pfr = uniq[0][1]
                puc, pgap = _portal_uc_for(pfr, float(bld.get("area_m2") or 0.0))
                if pgap >= 4.8 and _add_portal(sc, bh, pfr, puc, PORTAL_ACCENTS[bld["id"]],
                                               sign_mat=ov.get("_sign_mat"), gmin=gmin,
                                               max_w=pgap - 0.5):
                    budget[0] -= 130
            except Exception as e:
                print(f"[KS-082] WARN portal failed for {bld['id']}: {e}")

    block_bbox = (dom[0], dom[1], dom[2], dom[3])
    rng = random.Random(8200 + pid * 17)
    placed_rects = []
    avoid_pts = []

    # ------------------------------------------------------------------
    # Shell/Autohof station + brand high pylon signs
    # ------------------------------------------------------------------
    pylons_added = 0
    if code == "se_west_retail":
        sp = _add_shell_station(sc, 8762.2, -2247.8, bld_polys, budget)
        if sp is not None:
            avoid_pts.append((sp[0], sp[1], 7.5))
            global_pts.append((sp[0], sp[1], "canopy"))
            print(f"[KS-082] {code}: Shell canopy at ({sp[0]:.1f},{sp[1]:.1f})")
        pylon_specs = [
            ((8795.0, -2258.0), 180.0, [("SHELL", (250, 216, 18), (210, 20, 24), 5.4), ("AUTOHOF", (28, 46, 82), (255, 222, 30), 5.0)], 9.4),
            ((8670.0, -3070.0), 0.0, [("LANDEFELD", (16, 58, 122), (255, 255, 255), 5.8)], 9.0),
        ]
    elif code == "se_east_a7":
        pylon_specs = [
            ((8842.0, -2258.0), 180.0, [("TRUCK WASH", (20, 60, 132), (255, 255, 255), 5.6)], 8.6),
            ((8862.0, -3262.0), 0.0, [("HORNBACH", (232, 92, 14), (255, 255, 255), 5.6)], 8.8),
            ((8928.6, -3055.5), 0.0, [("POCO", (176, 24, 28), (255, 255, 255), 5.0)], 8.6),
        ]
    elif code == "ikea_hero":
        pylon_specs = [
            ((8522.0, -2960.0), 0.0, [("IKEA", (9, 60, 146), (255, 218, 18), 5.6)], 9.0),
            ((8640.0, -2958.0), 0.0, [("IKEA", (9, 60, 146), (255, 218, 18), 5.6), ("PARKHAUS", (250, 205, 15), (18, 30, 70), 5.2)], 9.2),
        ]
    elif code == "nw_north":
        pylon_specs = [
            ((8132.0, -2478.0), 90.0, [("GVZ KASSEL", (18, 58, 120), (255, 255, 255), 5.4), ("BRILLUX", (210, 40, 40), (255, 255, 255), 5.0)], 9.0),
            ((8005.0, -2575.0), 0.0, [("HEMPELMANN", (24, 66, 130), (255, 255, 255), 5.6)], 8.6),
        ]
    elif code == "nw_south":
        pylon_specs = [
            ((8270.0, -2965.0), 0.0, [("DIERICHS", (40, 44, 52), (250, 250, 250), 5.6)], 8.8),
            ((8330.0, -2620.0), 0.0, [("HILTI", (196, 30, 38), (255, 255, 255), 5.0)], 8.4),
        ]
    else:
        pylon_specs = [
            ((8060.0, -3110.0), 0.0, [("LANDEFELD", (16, 58, 122), (255, 255, 255), 5.8)], 9.0),
            ((8130.0, -3200.0), 0.0, [("GVZ LOGISTIK", (24, 66, 130), (255, 255, 255), 5.4)], 8.6),
        ]
    for (tx, tz), yaw, labels, ht in pylon_specs:
        spot = _find_clear_prop_spot(sc, tx, tz, bld_polys, block_bbox, code, need_r=2.8, max_r=42.0,
                                     flat=0.42, avoid=avoid_pts)
        if spot is None:
            print(f"[KS-082] WARN {code}: no pylon spot near ({tx:.0f},{tz:.0f})")
            continue
        v0 = len(sc.mesh.verts)
        if _add_high_pylon(sc, spot[0], spot[1], yaw, labels, height=ht):
            pylons_added += 1
            budget[0] -= (len(sc.mesh.verts) - v0)
            avoid_pts.append((spot[0], spot[1], 3.0))
            global_pts.append((spot[0], spot[1], "pylon"))
            print(f"[KS-082] {code}: pylon {labels[0][0]} at ({spot[0]:.1f},{spot[1]:.1f})")

    # ------------------------------------------------------------------
    # 2) Forecourt parking lots (validated reset-clear strips) + parked cars
    # ------------------------------------------------------------------
    curb_bud = [700]
    explicit_lots = EXPLICIT_LOTS.get(code, [])
    parking_count = 0
    cars_count = 0
    rng_car = random.Random(3100 + pid * 41)
    for (cx, cz, yaw, hx, hy, bays, n_cars) in explicit_lots:
        ok_flat = False
        try:
            ok_flat = _rect_flat_clear(sc, cx, cz, hx, hy, yaw, bld_polys, pad=0.45, max_dy=0.18,
                                      step=2.0, block_bbox=block_bbox, code=code)
        except Exception:
            ok_flat = False
        if not ok_flat:
            print(f"[KS-082] WARN {code}: lot ({cx:.0f},{cz:.0f}) failed re-check -> skipped")
            continue
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        corners = _make_rect(cx, cz, hx, hy, yaw)
        # no overlap with existing placed rects (pylons/shell area)
        clash = False
        for qx, qz in corners:
            if _in_any_rect(qx, qz, placed_rects, pad=0.4):
                clash = True
                break
        if clash:
            continue
        try:
            sc.add_parking_bay(corners, bays=bays, angle_deg=90, surface="cobble_cool_de",
                               with_cars=False, depth=2.0 * hy)
        except Exception as e:
            print(f"[KS-082] WARN {code}: parking bay failed at ({cx:.0f},{cz:.0f}): {e}")
            continue
        rect = dict(cx=cx, cz=cz, hx=hx, hy=hy, ca=ca, sa=sa, yaw=yaw, corners=corners, cars=0)
        placed_rects.append(rect)
        parking_count += 1
        # manual parked cars in selected bays (flush on bay surface)
        n_cars = max(0, min(int(n_cars), int(bays)))
        if n_cars > 0:
            bay_len = (2.0 * hx) / float(bays)
            car_styles = ("sedan", "wagon", "van", "sedan", "wagon")
            car_cols = ((190, 193, 196), (36, 40, 46), (132, 36, 34), (40, 72, 126),
                        (210, 206, 194), (62, 96, 74), (28, 34, 40), (150, 152, 158))
            pick = [int((k + 0.5) * bays / float(n_cars)) for k in range(n_cars)]
            seen_b = set()
            for b in pick:
                if b in seen_b:
                    continue
                seen_b.add(b)
                u_mid = -hx + (b + 0.5) * bay_len
                wx = cx + u_mid * ca
                wz = cz + u_mid * sa
                vx, vz = -sa, ca
                wx += vx * rng_car.uniform(-0.35, 0.35)
                wz += vz * rng_car.uniform(-0.35, 0.35)
                yaw_b = math.degrees(math.atan2(-vz, vx))
                if rng_car.random() < 0.5:
                    yaw_b += 180.0
                style = car_styles[int(rng_car.random() * len(car_styles)) % len(car_styles)]
                color = car_cols[int(rng_car.random() * len(car_cols)) % len(car_cols)]
                try:
                    wy = float(sample_road_or_ground_y_safe(sc.fsb, wx, wz)) + 0.018
                    sc.add_parked_car((round(wx, 2), round(wz, 2)), round(yaw_b, 1), style=style,
                                      color=color, base_y_override=wy)
                    cars_count += 1
                    rect["cars"] += 1
                except Exception as e:
                    print(f"[KS-082] WARN {code}: car failed: {e}")
        print(f"[KS-082] {code}: lot at ({cx:.1f},{cz:.1f}) yaw={yaw} bays={bays} cars={rect['cars']}")

    # Trailers (semi-trailers at GVZ / retail loading aprons) + forecourt floodlight masts
    trailers_added = 0
    for (tx, tz, tyaw) in EXPLICIT_TRAILERS.get(code, []):
        if _trailer_spot_ok(sc, tx, tz, tyaw, bld_polys, placed_rects, avoid_pts):
            v0 = len(sc.mesh.verts)
            if _add_semi_trailer(sc, tx, tz, tyaw):
                trailers_added += 1
                budget[0] -= (len(sc.mesh.verts) - v0)
                tra = math.radians(tyaw)
                tca, tsa = math.cos(tra), math.sin(tra)
                for off in (-5.5, 0.0, 5.5):
                    global_pts.append((tx + tca * off, tz + tsa * off, "trailer"))
                avoid_pts.append((tx, tz, 6.0))
        else:
            print(f"[KS-082] WARN {code}: trailer spot ({tx:.1f},{tz:.1f}) failed re-check -> skipped")

    masts_added = 0
    for (cx, cz, yaw, hx, hy, bays, n_cars) in explicit_lots:
        if masts_added >= 4:
            break
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        vx, vz = -sa, ca
        cands = []
        for sgn in (1.0, -1.0):
            for dd in (hy + 0.9, hy + 1.5):
                cands.append((cx + sgn * dd * vx, cz + sgn * dd * vz))
        for sgn in (1.0, -1.0):
            for dd in (hx + 0.9, hx + 1.5):
                cands.append((cx + sgn * dd * ca, cz + sgn * dd * sa))
        for (mx, mz) in cands:
            if _mast_spot_ok(sc, mx, mz, block_bbox, code, bld_polys, placed_rects, global_pts):
                v0 = len(sc.mesh.verts)
                if _add_flood_mast(sc, mx, mz, height=8.8):
                    masts_added += 1
                    budget[0] -= (len(sc.mesh.verts) - v0)
                    global_pts.append((mx, mz, "mast"))
                    avoid_pts.append((mx, mz, 1.6))
                break

    fences_added = 0
    for (ax, az, bx, bz) in EXPLICIT_FENCES.get(code, []):
        if _fence_line_ok(sc, (ax, az), (bx, bz), bld_polys, placed_rects, avoid_pts):
            v0 = len(sc.mesh.verts)
            if _add_yard_fence(sc, (ax, az), (bx, bz), height=1.85):
                fences_added += 1
                budget[0] -= (len(sc.mesh.verts) - v0)
                for t in (0.0, 0.5, 1.0):
                    px = ax + (bx - ax) * t
                    pz = az + (bz - az) * t
                    global_pts.append((px, pz, "fence"))
        else:
            print(f"[KS-082] WARN {code}: fence ({ax:.0f},{az:.0f})-({bx:.0f},{bz:.0f}) failed re-check -> skipped")


    # ------------------------------------------------------------------
    # 3) Road-aligned sidewalk/curb ribbons (curvature-safe rollback guard)
    # ------------------------------------------------------------------
    runs = _road_runs(sc, gt["fsb"]["roads"], block_bbox, code, pad=2.0)
    sw_bud = [1500]
    sw_added = 0
    cand_roads = []
    for (rc, w, seg) in runs:
        L = sum(math.hypot(seg[i + 1][0] - seg[i][0], seg[i + 1][1] - seg[i][1]) for i in range(len(seg) - 1))
        if L < 18.0:
            continue
        chunks = []
        cur_c = [seg[0]]
        cl = 0.0
        for i in range(len(seg) - 1):
            a, b = seg[i], seg[i + 1]
            d = math.hypot(b[0] - a[0], b[1] - a[1])
            if d < 1e-6:
                continue
            nstep = max(1, int(math.ceil(d / 44.0)))
            for k in range(nstep):
                t0, t1 = k / nstep, (k + 1) / nstep
                p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
                p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
                if cl + d / nstep > 44.0 and len(cur_c) >= 2:
                    chunks.append(cur_c)
                    cur_c = [p0]
                    cl = 0.0
                cur_c.append(p1)
                cl += d / nstep
        if len(cur_c) >= 2:
            chunks.append(cur_c)
        for ch in chunks:
            if len(ch) < 2:
                continue
            if len(chunks) > 1:
                ch = list(ch)
                for _trim in range(2):
                    if len(ch) < 2:
                        break
                    a0, a1 = ch[0], ch[1]
                    d0 = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
                    if d0 > 1.8:
                        t = 0.7 / d0
                        ch[0] = (a0[0] + (a1[0] - a0[0]) * t, a0[1] + (a1[1] - a0[1]) * t)
                        b0, b1 = ch[-2], ch[-1]
                        d1 = math.hypot(b1[0] - b0[0], b1[1] - b0[1])
                        if d1 > 1.8:
                            t1 = 0.7 / d1
                            ch[-1] = (b1[0] + (b0[0] - b1[0]) * t1, b1[1] + (b0[1] - b1[1]) * t1)
                        break
                    ch.pop(0)
            Lc = sum(math.hypot(ch[i + 1][0] - ch[i][0], ch[i + 1][1] - ch[i][1]) for i in range(len(ch) - 1))
            if Lc < 14.0:
                continue
            pri = 0 if rc in ("secondary", "tertiary", "tertiary_link") else (1 if rc in ("unclassified", "residential") else 2)
            cand_roads.append((pri, -Lc, ch, rc, w))
    cand_roads.sort(key=lambda t: (t[0], t[1]))
    max_sw = 10 if code != "sw_gvz_logistik" else 8
    for _pri, _nL, ch, rc, w in cand_roads:
        if sw_added >= max_sw or sw_bud[0] < 60:
            break
        ok_side = False
        for side in (1, -1):
            if _try_add_sidewalk(sc, ch, side=side, bld_polys=bld_polys, bud=sw_bud):
                sw_added += 1
                ok_side = True
                break
        if not ok_side:
            continue

    # ------------------------------------------------------------------
    # 4) Native trees: mixed species, road-verge + organic scatter (40 -> 140+)
    # ------------------------------------------------------------------
    road_tree_cands = _gen_road_cands(sc, runs, block_bbox, code, bld_polys, rng, spacing_min=8.5, spacing_max=13.0,
                                      clear_rad=1.45, min_bld=2.0)
    scatter_cands = _gen_scatter_cands(sc, block_bbox, code, bld_polys, rng, step=20.0)
    all_cands = road_tree_cands + scatter_cands
    rng.shuffle(road_tree_cands)
    # prefer road-verge candidates first (organic corridor avenues) then fill with scatter
    tree_pts = _select_trees(road_tree_cands, cfg["tree_target"], placed_rects, global_pts, avoid_pts, rng)
    if len(tree_pts) < cfg["tree_target"]:
        tree_pts += _select_trees(scatter_cands, cfg["tree_target"] - len(tree_pts), placed_rects, global_pts, avoid_pts, rng)
    # species cycle: linden / oak / birch (true mixed species)
    sp_cycle = ["linden", "oak", "linden", "birch", "oak", "linden", "birch", "linden"]
    tree_added = 0
    sp_counts = {"linden": 0, "oak": 0, "birch": 0}
    for i, (tx, tz) in enumerate(tree_pts):
        sp = sp_cycle[(i + pid * 3) % len(sp_cycle)]
        sc.add_tree((round(tx, 2), round(tz, 2)), species=sp,
                    scale=round(0.80 + 0.05 * (i % 4), 2),
                    yaw_deg=float((i * 53 + pid * 29) % 360))
        if sc.tree_instances:
            sc.tree_instances[-1]["species"] = sp
        sp_counts[sp] += 1
        tree_added += 1
        global_pts.append((tx, tz, "tree"))

    # ------------------------------------------------------------------
    # 5) Street lamps, StVO signs, furniture, bus shelter, hedges
    # ------------------------------------------------------------------
    lamps_added = _place_lamps(sc, runs, block_bbox, code, bld_polys, placed_rects, global_pts,
                               max_lamps=int(cfg.get("lamp_target", 12)))
    stvo_added = _place_stvo(sc, runs, block_bbox, code, bld_polys, placed_rects, global_pts, rng,
                             max_signs=int(cfg.get("stvo_target", 8)))

    # Furniture: NVV pylon, hex planter, park bench, Post box on clear flat spots
    rng2 = random.Random(7700 + pid * 13)
    xs_f = [x for x in range(int(block_bbox[0]) + 14, int(block_bbox[1]) - 12, 22)]
    zs_f = [z for z in range(int(block_bbox[2]) + 14, int(block_bbox[3]) - 12, 22)]
    rng2.shuffle(xs_f)
    rng2.shuffle(zs_f)
    furn_pts = []
    for gx in xs_f:
        if len(furn_pts) >= 4:
            break
        for gz in zs_f:
            if len(furn_pts) >= 4:
                break
            fx = gx + rng2.uniform(-5.5, 5.5)
            fz = gz + rng2.uniform(-5.5, 5.5)
            if not _in_block(fx, fz, block_bbox, code, pad=4.5):
                continue
            if _in_any_rect(fx, fz, placed_rects, pad=2.0):
                continue
            if any(math.hypot(fx - qx, fz - qz) < 4.2 for qx, qz, _k in global_pts):
                continue
            if any(math.hypot(fx - px, fz - pz) < 22.0 for px, pz, _b in furn_pts):
                continue
            base = _spot_ok(sc, fx, fz, block_bbox, bld_polys, clear_r=2.4, near_asphalt_r=3.0, slope_max=0.38, flat_foot=0.25)
            if base is None:
                continue
            furn_pts.append((fx, fz, base))
    for i, (fx, fz, base) in enumerate(furn_pts):
        yyaw = float((i * 47 + pid * 23) % 360)
        try:
            if i == 0:
                furniture_de.add_nvv_stop_pylon(sc, (round(fx, 2), round(fz, 2)), yaw=yyaw, base_y=base)
            elif i == 1:
                furniture_de.add_hex_concrete_planter(sc, (round(fx, 2), round(fz, 2)), yaw=yyaw, base_y=base, with_shrub=True, seed=70 + pid * 11 + i)
            elif i == 2:
                furniture_de.add_german_park_bench(sc, (round(fx, 2), round(fz, 2)), yaw=yyaw, base_y=base, length=1.8)
            else:
                furniture_de.add_deutsche_post_box(sc, (round(fx, 2), round(fz, 2)), yaw=yyaw, base_y=base)
            global_pts.append((fx, fz, "furn"))
        except Exception as e:
            print(f"[KS-082] WARN furniture failed: {e}")

    # Bus shelter: near official OSM bus stop within block if flat clear spot nearby
    stop_candidates = []
    for st in (gt["osm"].get("transit_stops") or []):
        swx, swz = float(st.get("wx") or 0.0), float(st.get("wz") or 0.0)
        if _in_block(swx, swz, block_bbox, code, pad=0.0):
            stop_candidates.append((swx, swz, str(st.get("name") or "")))
    shelter_placed = 0
    for swx, swz, sname in stop_candidates:
        if shelter_placed >= 1:
            break
        for rad in (0.0, 8.0, 14.0, 22.0, 30.0):
            if shelter_placed:
                break
            for ang in range(0, 360, 30):
                px = swx + math.cos(math.radians(ang)) * rad
                pz = swz + math.sin(math.radians(ang)) * rad
                if not _in_block(px, pz, block_bbox, code, pad=4.0):
                    continue
                if _in_any_rect(px, pz, placed_rects, pad=2.8):
                    continue
                if any(math.hypot(px - qx, pz - qz) < 5.0 for qx, qz, _k in global_pts):
                    continue
                base = _spot_ok(sc, px, pz, block_bbox, bld_polys, clear_r=3.6, near_asphalt_r=4.2, slope_max=0.18, flat_foot=0.8)
                if base is None:
                    continue
                ys = []
                ok = True
                for dx in (-2.5, 0.0, 2.5):
                    for dz in (-1.2, 0.0, 1.2):
                        if sc.is_asphalt(px + dx, pz + dz):
                            ok = False
                            break
                        ys.append(float(sc.fsb.surface_y(px + dx, pz + dz, mode="max_ground")))
                    if not ok:
                        break
                if not ok or max(ys) - min(ys) > 0.12:
                    continue
                try:
                    sc.add_bus_shelter((round(px, 2), round(pz, 2)), yaw=float((pid * 90) % 360), bays=2, style="de_glass_dark")
                    shelter_placed += 1
                    global_pts.append((px, pz, "shelter"))
                    print(f"[KS-082] {code}: bus shelter near '{sname}' at ({px:.1f},{pz:.1f})")
                except Exception as e:
                    print(f"[KS-082] WARN bus shelter failed: {e}")
                break

    stops_added = _place_extra_stops(sc, code, EXTRA_STOPS.get(code, []), bld_polys,
                                      placed_rects, global_pts, budget)

    # Trimmed privet hedges (8 m segments) on flat clear corridors
    hedges_done = 0
    target_hedges = int(cfg.get("hedge_target", 2))
    rng3 = random.Random(9100 + pid * 31)
    cands_h = []
    for x in range(int(block_bbox[0]) + 10, int(block_bbox[1]) - 10, 11):
        for z in range(int(block_bbox[2]) + 10, int(block_bbox[3]) - 10, 11):
            cands_h.append((x, z))
    rng3.shuffle(cands_h)
    for (hx, hz) in cands_h:
        if hedges_done >= target_hedges:
            break
        if not _in_block(hx, hz, block_bbox, code, pad=6.0):
            continue
        if _in_any_rect(hx, hz, placed_rects, pad=5.0):
            continue
        if any(math.hypot(hx - qx, hz - qz) < 4.5 for qx, qz, _k in global_pts):
            continue
        for dx, dz in ((1, 0), (0, 1), (1, 1)):
            dl = math.hypot(dx, dz)
            ux_, uz_ = dx / dl, dz / dl
            p0 = (hx - ux_ * 4.0, hz - uz_ * 4.0)
            p1 = (hx + ux_ * 4.0, hz + uz_ * 4.0)
            ok = True
            ys = []
            for t in range(0, 17):
                tt = t / 16.0
                px = p0[0] + (p1[0] - p0[0]) * tt
                pz = p0[1] + (p1[1] - p0[1]) * tt
                for off in (-1.3, 0.0, 1.3):
                    nx_, nz_ = -uz_, ux_
                    qx, qz = px + nx_ * off, pz + nz_ * off
                    if not _in_block(qx, qz, block_bbox, code, pad=2.0):
                        ok = False
                        break
                    if sc.is_asphalt(qx, qz) or sc.is_asphalt(qx + 0.4, qz) or sc.is_asphalt(qx - 0.4, qz) or sc.is_asphalt(qx, qz + 0.4) or sc.is_asphalt(qx, qz - 0.4):
                        ok = False
                        break
                    if _in_any_rect(qx, qz, placed_rects, pad=1.0):
                        ok = False
                        break
                    if any(_dist_to_poly(qx, qz, poly) < 2.0 for poly in bld_polys):
                        ok = False
                        break
                    if any(math.hypot(qx - gx_, qz - gz_) < 3.2 for gx_, gz_, _k in global_pts):
                        ok = False
                        break
                    ys.append(float(sc.fsb.surface_y(qx, qz, mode="max_ground")))
                if not ok:
                    break
            if not ok or (max(ys) - min(ys)) > 0.14:
                continue
            try:
                sc.add_hedge([p0, (hx, hz), p1], height=1.15, width=0.78, style="privet_trimmed", seed=42 + pid * 7 + hedges_done)
                hedges_done += 1
                global_pts.append((hx, hz, "hedge"))
                break
            except Exception:
                pass

    verts = len(sc.mesh.verts)
    print(f"[KS-082] sub-block {code}: buildings={added}/{len(blds)}, detail_budget_left={int(budget[0])}, "
          f"trees={tree_added} {sp_counts}, lamps={lamps_added}, stvo={stvo_added}, furn={len(furn_pts)}, "
          f"shelter={shelter_placed}, stops_extra={stops_added}, hedges={hedges_done}, "
          f"parking={parking_count} (cars={cars_count}), trailers={trailers_added}, masts={masts_added}, "
          f"fences={fences_added}, sidewalks={sw_added}, pylons={pylons_added}, mesh_verts={verts}")

    glb_path = os.path.join(LANDMARK_OUT, f"ks082_{code}.glb")
    ok, rep = sc.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    errs = rep.get("errors", []) if isinstance(rep, dict) else []
    print(f"[KS-082] {code}: ok={ok}, size_mib={rep.get('size_mib')}, tris={rep.get('tris')}, "
          f"road_hits={rep.get('road_hits')}, max_lev_m={rep.get('max_levitation_m')}, errors={errs[:3]}")
    return {
        "scene": sc,
        "id": f"ks082_{code}",
        "name": f"KS-082 {cfg['title']}",
        "glb": glb_path,
        "report": rep,
        "extra_masks": extra_masks,
    }


def _add_bespoke_truckwash(sc, bh, bld, ov, budget, gmin):
    """Cologne Truck Wash: blue/white wash-bay portals on main face + tall fascia sign + roof detail."""
    faces = _uniq_faces(bh)
    if not faces:
        return
    main_fk, main_fr = faces[0]
    L = float(main_fr["L"])
    yb = float(main_fr["y_base"])
    yt = float(main_fr["y_top"])
    # Blue/white fascia band around top
    for fk, fr in faces[:4]:
        Lj = float(fr["L"])
        ytj = float(fr["y_top"])
        _emit_face_front(sc, fr, 0.2, Lj - 0.2, ytj - 1.35, ytj - 0.25, 0.14, "IkeaBlueDE")
        _emit_face_front(sc, fr, 0.2, Lj - 0.2, ytj - 1.60, ytj - 1.35, 0.16, "WhiteFrameDE")
    # 3 large wash-bay portals with white frames
    margin = max(1.6, L * 0.08)
    usable = max(3.0, L - 2.0 * margin)
    nb = 3
    for k in range(nb):
        uc = margin + usable * ((k + 0.5) / nb)
        dw = min(4.4, usable / nb * 0.66)
        y0 = gmin + 0.25
        y1 = min(yt - 2.2, y0 + 4.2)
        _emit_face_front(sc, main_fr, uc - dw * 0.5, uc + dw * 0.5, y0, y1, 0.07, "ParkhausDeckDarkDE")
        _emit_face_front(sc, main_fr, uc - dw * 0.5 - 0.24, uc - dw * 0.5, y0, y1 + 0.25, 0.17, "WhiteFrameDE")
        _emit_face_front(sc, main_fr, uc + dw * 0.5, uc + dw * 0.5 + 0.24, y0, y1 + 0.25, 0.17, "WhiteFrameDE")
        _emit_face_front(sc, main_fr, uc - dw * 0.5 - 0.24, uc + dw * 0.5 + 0.24, y1, y1 + 0.25, 0.17, "WhiteFrameDE")
    # Big TRUCK WASH fascia board on main face
    if ov.get("_sign_mat"):
        sw = min(13.0, L * 0.46)
        sh = min(2.2, max(1.6, sw / 5.8))
        sy = yt - 2.4
        _emit_sign(sc, main_fr, L * 0.5, sy, sw, sh, ov["_sign_mat"], d=0.24)
        budget[0] -= 90


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    tiles = [tuple(t) for t in gt["sector"]["tiles"]]
    kept = _dedup_buildings(gt["buildings"])
    print(f"[KS-082] loaded {len(gt['buildings'])} raw buildings -> {len(kept)} deduped candidates")

    groups = {k: [] for k in BLOCKS}
    for b in kept:
        k = _block_of(float(b["cx"]), float(b["cz"]))
        groups[k].append(b)
    for k, v in groups.items():
        print(f"[KS-082] block {k}: {len(v)} buildings, area={sum(x['area_eff'] for x in v):.0f} m2")

    scene_specs = []
    global_pts = []
    for code, cfg in BLOCKS.items():
        spec = build_subblock(code, cfg, groups[code], gt, tiles, global_pts)
        scene_specs.append(spec)

    out = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=SUPERSEDES)
    entries = out.get("entries", [])
    sp_tally = {}
    for e in entries:
        if "_tree_" in str(e.get("id", "")):
            g = str(e.get("glb", ""))
            sp_tally[g] = sp_tally.get(g, 0) + 1
    print(f"[KS-082] registered: entries={len(entries)}, trees={sp_tally}")


if __name__ == "__main__":
    main()
