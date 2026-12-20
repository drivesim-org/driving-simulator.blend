#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-082 -- Waldau Gewerbe / GVZ & IKEA (Tier 3, Cycle 15 Final Builder)

Cycle 5 upgrades over Cycle 4:
  - Hitched tractor-trailer semi-rigs (coupled fifth-wheel kingpin gap 0.10-0.22 m,
    retracted landing legs, cab mirrors, twin exhaust stacks, side fairings, diesel
    tanks, rear underride bumper + tail lights) in GVZ yards & A7 Autohof, plus 5 more
    marshalling tractor units across GVZ aprons.
  - POCO cart-return corral with trolleys, 3 EV charging islands (4 painted bays each,
    raised island, 4 chargers, solar canopy + 2 plugged EVs), illuminated brand totems
    with non-blown-out MastLampDE halo bars + 2 new IKEA/POCO totems.
  - Recovered skipped SE East trailer slot + extra trailers on NW/SW/Autohof aprons,
    13+ ribbed ISO container stacks (including 2-high & 3-high stacked depot rows).
  - Rewritten budget-lean cars with indexed shared-vertex hulls (~145 verts vs ~250):
    raked 4-station glasshouse with front/rear windshields + roof panel, 6-segment
    flush wheels with alloy rims, headlights, taillights and door mirrors; exact SAT
    placement checks recover all dropped vehicle colliders (0 SAT overlaps).
  - Medium-hall facade depth: fascia bands, cladding reveal grooves, corner pilasters,
    dock canopy steel ribs and rubber dock bumpers on all 650-1600 m2 halls; flush
    granite DEKRA curb-cut driveway apron; pedestrian/cart wayfinding signs at IKEA
    & POCO entries; 270+ native mixed trees (0 baked).

Cycle 4 upgrades over Cycle 3:
  - 52 forecourt parking lots / 329 painted bays with 219 realistic parked cars/vans/SUVs
    (40-70% staggered occupancy on IKEA, POCO, Hornbach, Autohof & GVZ lots) using lean
    436-vert sculpted car proxies (~250-300 draw corners) with flush octagonal wheels.
  - Widened double-height glazed atrium portals: Hornbach 17 m (steel space-frame mullions,
    deep canopy, orange fascia + projecting HORNBACH logo cube) and POCO 16 m (red fascia +
    POCO logo cube); DEKRA and Ibis Budget street-facing corner portals with granite
    approach pads, canopies and fascia signs.
  - GVZ logistics yard: dock-aligned white semi-trailers, sculpted tractor units, ribbed
    coloured ISO container stacks (1-2 tiers), heavy-duty double-rail galvanized mesh yard
    fencing with gate posts, gatehouses with red/white barrier booms.
  - Forecourt amenities: IKEA/Hornbach cart-return corrals with trolleys, yellow safety
    bollards, EV charging bollards, illuminated brand totems, lean alpha-MASK privet hedges,
    second NVV bus shelters on dense blocks, 240+ native trees, lean NVV/bench/postbox/planter
    street furniture, and 0 collider overlaps via strip-decomposed disjoint colliders.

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
        "tree_target": 46,
        "lamp_target": 12,
        "stvo_target": 8,
        "hedge_target": 3,
        "trailer_target": 3,
        "tractor_target": 1,
        "shelter_target": 2,
        "bld_budget": 9300,
    },
    "nw_north": {
        "title": "NW GVZ North & Hempelmann",
        "anchor": (8140.0, -2400.0),
        "domain": (7800.0, 8480.0, -2600.0, -2200.0),
        "radius": 450.0,
        "pid": 1,
        "tree_target": 44,
        "lamp_target": 10,
        "stvo_target": 7,
        "hedge_target": 2,
        "trailer_target": 6,
        "tractor_target": 1,
        "shelter_target": 2,
        "bld_budget": 7900,
    },
    "nw_south": {
        "title": "NW Gewerbe South & Dierichs",
        "anchor": (8140.0, -2785.0),
        "domain": (7800.0, 8480.0, -2970.0, -2600.0),
        "radius": 450.0,
        "pid": 2,
        "tree_target": 44,
        "lamp_target": 10,
        "stvo_target": 7,
        "hedge_target": 3,
        "trailer_target": 5,
        "tractor_target": 2,
        "shelter_target": 2,
        "bld_budget": 7900,
    },
    "sw_gvz_logistik": {
        "title": "SW GVZ Logistik & Landefeld",
        "anchor": (8140.0, -3285.0),
        "domain": (7800.0, 8480.0, -3600.0, -2970.0),
        "radius": 450.0,
        "pid": 3,
        "tree_target": 46,
        "lamp_target": 12,
        "stvo_target": 8,
        "hedge_target": 2,
        "trailer_target": 8,
        "tractor_target": 2,
        "shelter_target": 2,
        "bld_budget": 8900,
    },
    "se_west_retail": {
        "title": "SE West Landefeld & Autohof",
        "anchor": (8640.0, -2900.0),
        "domain": (8480.0, 8800.0, -3600.0, -2200.0),
        "radius": 720.0,
        "pid": 4,
        "tree_target": 45,
        "lamp_target": 12,
        "stvo_target": 8,
        "hedge_target": 3,
        "trailer_target": 5,
        "tractor_target": 2,
        "shelter_target": 3,
        "bld_budget": 9400,
    },
    "se_east_a7": {
        "title": "SE East Hornbach POCO & A7",
        "anchor": (8950.0, -2900.0),
        "domain": (8800.0, 9100.0, -3600.0, -2200.0),
        "radius": 720.0,
        "pid": 5,
        "tree_target": 46,
        "lamp_target": 12,
        "stvo_target": 8,
        "hedge_target": 3,
        "trailer_target": 7,
        "tractor_target": 2,
        "shelter_target": 2,
        "bld_budget": 4900,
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

# Cycle 4 portal configuration: face matched by length + p0, widened atria and street portals
PORTAL_CFG = {
    "way/26505960": dict(fl=106.5, p0=(8806.6, -3162.2), pw=17.0, depth=5.2, big=True, logo=True,
                         blade=("HORNBACH", (232, 92, 14))),                                                   # Hornbach west main atrium
    "way/49939569": dict(fl=126.0, p0=(9015.4, -2937.4), pw=16.0, depth=5.6, big=True, logo=True,
                         blade=("POCO", (176, 24, 28))),                                                       # POCO east main atrium
    "way/198562429": dict(fl=14.9, p0=(8683.6, -3191.1), pw=9.2, depth=2.8, big=False, logo=False, apron_ext=3.6),  # DEKRA street corner
    "way/198563676": dict(fl=13.1, p0=(8598.2, -3412.7), pw=9.4, depth=3.8, big=False, logo=False),  # Ibis Budget street face
}

# Explicit forecourt parking lots (cx, cz, yaw, hx, hy, occ_frac) — all validated clear of
# live GM_ASPHALT, buildings and terrain slope <= 0.18 m. Bays derived = round(2*hx / 2.8).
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

# Dock-aligned semi-trailer loading slots (cx, cz, yaw_deg) — re-validated in-builder.
# Any slot failing the strict re-check is recovered via a nearby clear-spot search.
EXPLICIT_TRAILERS = {
    "ikea_hero": [],
    "nw_north": [(8018.3, -2575.8, -81.7), (8116.0, -2535.6, 99.0), (7808.9, -2319.5, -178.7),
                 (7836.7, -2274.0, 89.2),
                 (7985.0, -2560.0, 10.0), (8215.0, -2555.0, 180.0)],
    "nw_south": [(8248.8, -2898.5, 135.5), (8260.5, -2886.6, 135.5), (8272.2, -2874.7, 135.5),
                 (8253.0, -2690.0, 134.7), (8407.7, -2768.7, -42.9)],
    "sw_gvz_logistik": [(8397.4, -3015.8, 135.3), (8395.7, -3313.1, 45.7), (8431.0, -3451.4, 137.0),
                        (8448.6, -3432.5, 137.0), (8219.6, -2979.1, 40.0), (7980.7, -3253.7, -143.0),
                        (8124.7, -3368.4, -58.1), (8074.1, -3298.1, 141.3),
                        (8318.0, -3436.0, 137.0), (8076.0, -3072.0, 40.0)],
    "se_west_retail": [(8578.2, -3450.5, 143.6), (8760.2, -3363.3, -178.8),
                       (8632.0, -3336.0, 90.0)],
    "se_east_a7": [(8868.7, -3312.8, -130.5), (9078.9, -3054.0, 72.4), (9086.4, -3056.4, 72.4),
                   (8995.0, -3524.9, 95.4), (9008.5, -3523.6, 95.4), (8978.5, -3554.5, -174.2),
                   (9016.6, -3459.8, -175.1), (9032.0, -3540.0, 95.0)],
}

# Hitched tractor+trailer semi-rigs: search anchor (cx, cz, yaw) for the coupled rig box.
# Tractor placed ahead of trailer at +6.10 m along +u (fifth wheel under trailer front,
# 0.45 m gap behind cab back wall -> coupled kingpin, retracted landing legs).
EXPLICIT_RIGS = {
    "ikea_hero": [(8765.0, -2620.0, 45.0)],
    "nw_north": [(8235.0, -2525.0, 99.0)],
    "sw_gvz_logistik": [(8335.0, -3268.0, 45.0), (8195.0, -3060.0, 138.0)],
    "se_west_retail": [(8652.0, -2320.0, 0.0)],
    "se_east_a7": [(8920.0, -3350.0, 135.0), (8916.0, -3440.0, 135.0)],
}

# Tractor-unit marshalling spots (cx, cz, yaw_deg) near yard gates / dock aprons.
EXPLICIT_TRACTORS = {
    "ikea_hero": [(8710.0, -2645.0, 180.0)],
    "nw_north": [(8240.0, -2460.0, 90.0)],
    "nw_south": [(8300.0, -2860.0, 45.0), (8100.0, -2895.0, 120.0)],
    "sw_gvz_logistik": [(8360.0, -3300.0, 45.0), (8145.0, -3315.0, 30.0)],
    "se_west_retail": [(8700.0, -3400.0, 120.0), (8665.0, -2330.0, 0.0)],
    "se_east_a7": [(9050.0, -3010.0, 60.0), (8952.0, -3465.0, 95.0)],
}

# Ribbed coloured ISO container stacks in GVZ yards: [(cx, cz, yaw, tier_count)]
# (colour index derived from list position; 2-high and 3-high stacks in depot rows)
EXPLICIT_CONTAINERS = {
    "nw_north": [(8050.0, -2450.0, 12.0, 2), (8058.0, -2438.0, 12.0, 1),
                 (8005.0, -2425.0, 75.0, 2), (7970.0, -2440.0, 75.0, 1),
                 (8046.0, -2470.0, 12.0, 1), (8022.0, -2408.0, 75.0, 2),
                 (8080.0, -2422.0, 12.0, 1)],
    "nw_south": [(8150.0, -2840.0, 60.0, 2), (8138.0, -2820.0, 60.0, 1),
                 (8172.0, -2860.0, 60.0, 3), (8120.0, -2804.0, 60.0, 2),
                 (8192.0, -2828.0, 60.0, 2), (8180.0, -2800.0, 60.0, 1),
                 (8100.0, -2825.0, 60.0, 2)],
    "sw_gvz_logistik": [(8240.0, -3350.0, 30.0, 2), (8252.0, -3368.0, 30.0, 2),
                        (8228.0, -3332.0, 30.0, 1), (8270.0, -3388.0, 30.0, 3),
                        (8215.0, -3392.0, 30.0, 2), (8284.0, -3320.0, 120.0, 1),
                        (8262.0, -3338.0, 30.0, 2), (8296.0, -3352.0, 30.0, 1),
                        (8236.0, -3410.0, 30.0, 2), (8306.0, -3378.0, 30.0, 1)],
    "se_east_a7": [(8950.0, -3510.0, 10.0, 2), (8964.0, -3508.0, 10.0, 1),
                   (8966.0, -3526.0, 10.0, 3)],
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

# Gatehouse + barrier-boom targets (tx, tz, yaw_hint) near yard fence ends / entrances
GATEHOUSE_TARGETS = {
    "ikea_hero": [(8664.0, -2951.0, 150.0), (8617.0, -2550.0, 0.0)],
    "nw_north": [(8148.0, -2394.0, 0.0), (7879.0, -2238.0, 120.0)],
    "nw_south": [(7991.0, -2887.0, 150.0), (8240.0, -2654.0, 60.0)],
    "sw_gvz_logistik": [(8216.0, -3315.0, 0.0), (8232.0, -3384.0, 60.0)],
    "se_west_retail": [(8542.0, -3560.0, 0.0), (8516.0, -3344.0, 150.0)],
    "se_east_a7": [(8854.0, -2636.0, -30.0), (9095.0, -2404.0, -30.0)],
}

# Cart-return corral targets (tx, tz, yaw) near IKEA, Hornbach & POCO customer entrances
BIKE_RACK_TARGETS = {
    "ikea_hero": [(8536.0, -2922.0, 90.0), (8652.0, -2748.0, 0.0), (8542.0, -2864.0, 90.0)],
    "se_east_a7": [(9010.0, -2964.0, 90.0), (8826.0, -3108.0, 55.0), (8982.0, -2962.0, 45.0),
                   (9002.0, -2942.0, 90.0), (8832.0, -3072.0, 55.0), (8966.0, -2928.0, 45.0)],
    "se_west_retail": [(8752.0, -2300.0, 0.0), (8665.0, -2250.0, 0.0)],
}

PLANTER_TARGETS = {
    "ikea_hero": [(8522.0, -2916.0, 0.0), (8522.0, -2890.0, 0.0), (8534.0, -2878.0, 0.0),
                  (8646.0, -2732.0, 0.0), (8524.0, -2854.0, 0.0)],
    "se_east_a7": [(9012.0, -2968.0, 0.0), (9014.0, -2950.0, 0.0), (8820.0, -3118.0, 0.0),
                   (8834.0, -3094.0, 0.0)],
    "se_west_retail": [(8772.0, -2296.0, 0.0), (8772.0, -2324.0, 0.0)],
}

POSTBOX_TARGETS = {
    "ikea_hero": [(8518.0, -2902.0, 90.0)],
    "se_east_a7": [(9008.0, -2960.0, 90.0), (8826.0, -3110.0, 55.0)],
}

BENCH_TARGETS = {
    "ikea_hero": [(8530.0, -2896.0, 90.0), (8530.0, -2932.0, 90.0)],
    "se_east_a7": [(9004.0, -2974.0, 90.0), (9006.0, -2956.0, 90.0), (8822.0, -3114.0, 55.0),
                   (8830.0, -3098.0, 55.0), (8972.0, -2960.0, 45.0)],
    "se_west_retail": [(8682.0, -2246.0, 0.0)],
}

CART_TARGETS = {
    "ikea_hero": [(8528.0, -2904.0, 90.0), (8652.0, -2738.0, 0.0)],
    "se_east_a7": [(8818.0, -3096.0, 55.0), (9020.0, -2945.0, 45.0), (8995.0, -3030.0, 120.0),
                   (8975.0, -2862.0, 95.0)],
}

# EV charging island targets (tx, tz, yaw) — 4-bay islands with solar canopy & 2 plugged EVs
# One island per block (first target that passes the strict clear-spot check wins).
EV_ISLAND_TARGETS = {
    "ikea_hero": [(8612.0, -2732.0, 0.0), (8548.0, -2845.0, 90.0), (8660.0, -2754.0, 0.0)],
    "nw_north": [(7972.0, -2452.0, 0.0)],
    "sw_gvz_logistik": [(8270.0, -3178.0, 110.0)],
    "se_west_retail": [(8718.0, -2320.0, 0.0), (8690.0, -2295.0, 0.0), (8734.0, -2352.0, 0.0)],
    "se_east_a7": [(9026.0, -2948.0, 0.0), (8890.0, -3122.0, 64.0)],
}

# Pedestrian/cart wayfinding sign targets (tx, tz, yaw, brand, sub_kind)
WAYFINDING_TARGETS = {
    "ikea_hero": [(8532.0, -2912.0, 90.0, "IKEA", "ein"),
                  (8526.0, -2872.0, 0.0, "IKEA", "cart"),
                  (8652.0, -2726.0, 0.0, "IKEA", "ein")],
    "se_east_a7": [(9034.0, -2958.0, 45.0, "POCO", "ein"),
                   (9002.0, -2912.0, 90.0, "POCO", "cart"),
                   (8815.0, -3102.0, 55.0, "HORNBACH", "cart")],
}

# EV charging bollard targets (tx, tz, yaw) near IKEA / Autohof / retail lots
EV_TARGETS = {
    "ikea_hero": [(8688.0, -2752.0, 90.0), (8664.0, -2724.0, 0.0)],
    "nw_north": [(8100.0, -2338.0, 0.0)],
    "nw_south": [(8160.0, -2760.0, 0.0)],
    "sw_gvz_logistik": [(8272.0, -3156.0, 0.0)],
    "se_west_retail": [(8764.0, -2322.0, 0.0), (8714.0, -2320.0, 0.0)],
    "se_east_a7": [(8892.0, -3104.0, 45.0), (8884.0, -2914.0, 0.0)],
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
                if _dist_to_poly(wx, wz, poly) < 0.68:
                    return False
            if _in_any_rect(wx, wz, placed_rects, pad=1.2):
                return False
            for ax, az, ar in avoid_pts:
                if math.hypot(wx - ax, wz - az) < ar + 1.0:
                    return False
            ys.append(float(sc.fsb.hgt_at(wx, wz)))
    return (max(ys) - min(ys)) <= 0.30


def _add_horiz_tank(sc, cx, cz, yaw_deg, gy, length=12.5, r=1.18, yc=2.60, mat="IndCladWhite"):
    """Lean horizontal cylinder tank (8-seg rings + end caps + top hatch) for tanker trailers."""
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    n = 8
    u0, u1 = -length * 0.5 + 0.25, length * 0.5 - 0.45
    ring0, ring1 = [], []
    for k in range(n):
        a = math.tau * k / n + math.pi / 8.0
        dv = math.cos(a) * r
        dy = math.sin(a) * r
        ring0.append((cx + ux * u0 + vx * dv, yc + gy + dy, cz + uz * u0 + vz * dv))
        ring1.append((cx + ux * u1 + vx * dv, yc + gy + dy, cz + uz * u1 + vz * dv))
    for k in range(n):
        kn = (k + 1) % n
        am = math.tau * (k + 0.5) / n + math.pi / 8.0
        out_w = (vx * math.cos(am), math.sin(am), vz * math.cos(am))
        _quad_world(sc, ring0[k], ring0[kn], ring1[kn], ring1[k], mat, outward_w=out_w, uv_scale=1.0)
    _quad_world(sc, ring0[0], ring0[1], ring0[2], ring0[3], mat, outward_w=(-ux, 0.0, -uz), uv_scale=1.0)
    _quad_world(sc, ring0[0], ring0[3], ring0[2], ring0[1], mat, outward_w=(ux, 0.0, uz), uv_scale=1.0)
    _quad_world(sc, ring1[0], ring1[1], ring1[2], ring1[3], mat, outward_w=(ux, 0.0, uz), uv_scale=1.0)
    _quad_world(sc, ring1[0], ring1[3], ring1[2], ring1[1], mat, outward_w=(-ux, 0.0, -uz), uv_scale=1.0)
    # top walkway rail + manhole hatch
    _box_oriented(sc, cx, cz, yaw_deg, length * 0.5 - 1.2, 0.06, gy + yc + r - 0.02, gy + yc + r + 0.14, "GalvSteelDE", uv_scale=1.0)
    _cyl_world(sc, cx + ux * (length * 0.5 - 2.2), cz + uz * (length * 0.5 - 2.2), gy + yc + r - 0.05, gy + yc + r + 0.24, 0.24, "IndTrimDark", segs=6, cap_top=True)


def _add_semi_trailer(sc, cx, cz, yaw_deg, length=12.5, width=2.5, height=4.02, hitched=False,
                      collider=True, side_stripe=True, gy_override=None, livery_key=None, variant="box"):
    """Grounded European semi-trailer (box, chassis, landing legs, bogie wheels, rear doors,
    underride guard, tail lights). When hitched=True the landing legs are retracted
    (short stubs), kingpin plate/coupler sits at +5.40 m (over the tractor fifth wheel),
    aerodynamic side underrun skirts and rear mud flaps are added."""
    yaw = math.radians(float(yaw_deg))
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    if gy_override is not None:
        gy = float(gy_override)
    else:
        ys = []
        for su in (-0.45, -1.05, -0.75, -0.25, 0.25, 0.55):
            for sv in (-0.9, 0.0, 0.9):
                ys.append(float(sample_road_or_ground_y_safe(sc.fsb, cx + ux * su * length + vx * sv, cz + uz * su * length + vz * sv)))
        gy = min(ys) - 0.02
    # Landing legs (full when parked, retracted stubs when coupled to tractor)
    leg_bot = gy + 0.66 if hitched else gy - 0.35
    for sv in (-0.82, 0.82):
        lx = cx + ux * 2.6 + vx * sv
        lz = cz + uz * 2.6 + vz * sv
        _box_oriented(sc, lx, lz, yaw_deg, 0.09, 0.09, leg_bot, gy + 1.18, "TrailerDarkDE")
    # Chassis beams
    _box_oriented(sc, cx, cz, yaw_deg, length * 0.5 - 0.25, width * 0.5 - 0.24, gy + 1.02, gy + 1.28, "TrailerDarkDE")
    # Kingpin plate + fifth-wheel coupler under front deck (when hitched)
    if hitched:
        kpu = length * 0.5 - 0.85
        kpx = cx + ux * kpu
        kpz = cz + uz * kpu
        _box_oriented(sc, kpx, kpz, yaw_deg, 0.62, 0.56, gy + 0.86, gy + 1.06, "IndTrimDark", uv_scale=1.0)
        _cyl_world(sc, kpx, kpz, gy + 0.58, gy + 0.92, 0.14, "GalvSteelDE", segs=6, cap_top=True)
        # side underrun fairing skirts along lower trailer edge
        for sv in (-1.0, 1.0):
            fx_ = cx + vx * sv * (width * 0.5 + 0.01)
            fz_ = cz + vz * sv * (width * 0.5 + 0.01)
            _box_oriented(sc, fx_, fz_, yaw_deg, length * 0.5 - 1.25, 0.025, gy + 0.72, gy + 1.24, "IndTrimDark", uv_scale=1.0)
            # mud flaps
            mx_ = cx - ux * (length * 0.5 - 0.42) + vx * sv * (width * 0.5 - 0.28)
            mz_ = cz - uz * (length * 0.5 - 0.42) + vz * sv * (width * 0.5 - 0.28)
            _box_oriented(sc, mx_, mz_, yaw_deg, 0.02, 0.34, gy + 0.18, gy + 0.98, "TrailerDarkDE", uv_scale=1.0)
    # Bogie tyre blocks seated flush on ground (rear triple-axle look)
    for wu in (length * 0.5 - 2.05, length * 0.5 - 3.05):
        _box_oriented(sc, cx - ux * wu, cz - uz * wu, yaw_deg, 0.46, width * 0.5 - 0.04, gy - 0.25, gy + 1.02, "IndTrimDark")
    # Rear underride guard bar (+ vertical stays on hitched rigs)
    rear_u = length * 0.5 - 0.08
    rear_x = cx - ux * rear_u
    rear_z = cz - uz * rear_u
    _box_oriented(sc, rear_x, rear_z, yaw_deg, 0.07, width * 0.5 - 0.20, gy + 0.50, gy + 0.72, "TrailerDarkDE")
    if hitched:
        for sv in (-0.82, 0.82):
            sx_ = rear_x + vx * sv
            sz_ = rear_z + vz * sv
            _box_oriented(sc, sx_, sz_, yaw_deg, 0.045, 0.045, gy + 0.50, gy + 1.04, "TrailerDarkDE")
    # Tail lights (left/right red clusters on rear header beam — lean quads, 8 verts total)
    for sv in (-0.94, 0.94):
        tx_ = cx - ux * (length * 0.5 + 0.025) + vx * sv
        tz_ = cz - uz * (length * 0.5 + 0.025) + vz * sv
        l0 = (tx_ - vx * 0.20, gy + 0.84, tz_ - vz * 0.20)
        l1 = (tx_ + vx * 0.20, gy + 0.84, tz_ + vz * 0.20)
        l2 = (tx_ + vx * 0.20, gy + 1.04, tz_ + vz * 0.20)
        l3 = (tx_ - vx * 0.20, gy + 1.04, tz_ - vz * 0.20)
        _quad_world(sc, l0, l1, l2, l3, "IndAccentRed", outward_w=(-ux, 0.0, -uz), uv_scale=1.0)
    # Box / reefer / tanker body + roof cap + rear door frame
    if variant == "tanker":
        _box_oriented(sc, cx, cz, yaw_deg, length * 0.5 - 0.35, width * 0.5 - 0.24, gy + 1.10, gy + 1.34, "TrailerDarkDE", uv_scale=1.0)
        _add_horiz_tank(sc, cx, cz, yaw_deg, gy, length=length, r=1.22, yc=2.62, mat="IndCladWhite")
        # rear ladder + dark end ladder frame
        _box_oriented(sc, cx - ux * (length * 0.5 - 0.25), cz - uz * (length * 0.5 - 0.25), yaw_deg, 0.04, 0.26, gy + 1.20, gy + 3.55, "GalvSteelDE", uv_scale=1.0)
    else:
        body_mat = "IndCladWhite" if variant == "reefer" else "TrailerWhiteDE"
        _box_oriented(sc, cx, cz, yaw_deg, length * 0.5, width * 0.5, gy + 1.28, gy + height, body_mat, uv_scale=2.0)
        _box_oriented(sc, cx, cz, yaw_deg, length * 0.5 + 0.03, width * 0.5 + 0.03, gy + height, gy + height + 0.09, "TrailerDarkDE")
        _box_oriented(sc, cx - ux * (length * 0.5 + 0.03), cz - uz * (length * 0.5 + 0.03), yaw_deg, 0.04, width * 0.5 - 0.13, gy + 1.42, gy + height - 0.06, "TrailerDarkDE")
        if variant == "reefer":
            # front refrigeration unit box + dark louvre panel + vertical side ribs
            _box_oriented(sc, cx + ux * (length * 0.5 + 0.14), cz + uz * (length * 0.5 + 0.14), yaw_deg, 0.26, width * 0.5 - 0.20, gy + 1.42, gy + height - 0.05, "IndTrimLight", uv_scale=1.0)
            for sv in (-1.0, 1.0):
                for rib_u in (-3.8, -1.3, 1.2, 3.7):
                    rp = (cx + ux * rib_u + vx * sv * (width * 0.5 + 0.012), cz + uz * rib_u + vz * sv * (width * 0.5 + 0.012))
                    _quad_world(sc, (rp[0] - ux * 0.05, gy + 1.36, rp[1] - uz * 0.05), (rp[0] + ux * 0.05, gy + 1.36, rp[1] + uz * 0.05),
                                (rp[0] + ux * 0.05, gy + height - 0.06, rp[1] + uz * 0.05), (rp[0] - ux * 0.05, gy + height - 0.06, rp[1] - uz * 0.05),
                                "IndTrimLight", outward_w=(vx * sv, 0.0, vz * sv), uv_scale=1.0)
    # Side accent stripe (ribbon quads, doubleSided accent materials) + coupled rig livery panel
    if side_stripe:
        ub_ = length * 0.5 - 0.3
        for sv in (-1.0, 1.0):
            sx = cx + vx * sv * (width * 0.5 + 0.012)
            sz = cz + vz * sv * (width * 0.5 + 0.012)
            _quad_world(sc, (sx - ux * ub_, gy + 2.0, sz - uz * ub_), (sx + ux * ub_, gy + 2.0, sz + uz * ub_),
                        (sx + ux * ub_, gy + 2.32, sz + uz * ub_), (sx - ux * ub_, gy + 2.32, sz - uz * ub_),
                        "IndAccentBlue" if sv > 0 else "IndAccentRed",
                        outward_w=(vx * sv, 0.0, vz * sv), uv_scale=1.0)
            # thin lower livery stripe (navy) on coupled rigs
            if hitched:
                _quad_world(sc, (sx - ux * ub_, gy + 1.42, sz - uz * ub_), (sx + ux * ub_, gy + 1.42, sz + uz * ub_),
                            (sx + ux * ub_, gy + 1.66, sz + uz * ub_), (sx - ux * ub_, gy + 1.66, sz - uz * ub_),
                            "IndAccentBlue", outward_w=(vx * sv, 0.0, vz * sv), uv_scale=1.0)
    if hitched and livery_key:
        for sv in (-1.0, 1.0):
            fx_, fz_ = vx * sv, vz * sv
            sx = cx + fx_ * (width * 0.5 + 0.028)
            sz = cz + fz_ * (width * 0.5 + 0.028)
            _sign_quad(sc, sx, gy + 3.02, sz, fx_, fz_, 4.4, 0.82, livery_key)
    # Parked-trailer livery panel (door logo near rear half on both sides, like real GVZ trailers)
    if (not hitched) and collider:
        try:
            liv_code = sc.name.split("_")[-1]
            liv_txt, liv_bg, liv_fg = {
                "hero": ("IKEA", (9, 60, 146), (255, 218, 18)),
                "north": ("GVZ NORD", (20, 62, 122), (255, 255, 255)),
                "south": ("GVZ SUED", (24, 70, 54), (255, 255, 255)),
                "logistik": ("LOGISTIK", (26, 60, 112), (255, 255, 255)),
                "retail": ("AUTOHOF", (34, 46, 74), (255, 222, 30)),
                "a7": ("SPEDITION", (18, 64, 120), (255, 255, 255)),
            }.get(liv_code, ("LOGISTIK", (24, 62, 112), (255, 255, 255)))
            lk = getattr(sc, "_trailer_livery_cache", None)
            if lk is None:
                lk = {}
                sc._trailer_livery_cache = lk
            lk_key = liv_txt
            if lk_key not in lk:
                lk[lk_key] = sc.mat_bank.make_shop_sign_tex(liv_txt, bg_rgb=liv_bg, fg_rgb=liv_fg)
            key_l = lk[lk_key]
            # header strip (dark navy band) + large brand panel near rear half on both sides
            for sv in (-1.0, 1.0):
                fx_, fz_ = vx * sv, vz * sv
                sx = cx + fx_ * (width * 0.5 + 0.026)
                sz = cz + fz_ * (width * 0.5 + 0.026)
                _sign_quad(sc, sx, gy + 3.18, sz, fx_, fz_, 5.6, 1.15, key_l)
                # thin dark edge frame around livery panel (four slim boxes -> shallow relief)
                for (du_, dy_, hu_, hv_) in ((-2.86, 3.18, 0.045, 0.62), (2.86, 3.18, 0.045, 0.62)):
                    _box_oriented(sc, sx + ux * du_, sz + uz * du_, yaw_deg, hu_, hv_, gy + dy_ - 0.035, gy + dy_ + 0.035, "IndTrimDark", uv_scale=1.0)

        except Exception as e:
            print(f"[KS-082] WARN trailer livery failed: {e}")
    if collider:
        sc.register_collision_box(
            f"{sc.name}_trailer_{len(sc.collision_boxes) + 1:02d}", "trailer",
            cx, cz, length, width, float(yaw_deg), gy, height,
        )
    return gy


def _add_yard_fence(sc, p0, p1, height=2.05):
    """Budget-lean industrial galvanized mesh security fence (doubleSided FenceGalvDE mesh panel
    quads per ~4.6 m bay, 3 ribbon-quad horizontal rails, crossed-quad square posts every ~2.5 m,
    collared end gate posts)."""
    ax, az = float(p0[0]), float(p0[1])
    bx, bz = float(p1[0]), float(p1[1])
    seg = math.hypot(bx - ax, bz - az)
    if seg < 3.0:
        return False
    dx, dz = (bx - ax) / seg, (bz - az) / seg
    nx, nz = -dz, dx
    yaw = math.degrees(math.atan2(dz, dx))
    ya = float(sample_road_or_ground_y_safe(sc.fsb, ax, az))
    yb = float(sample_road_or_ground_y_safe(sc.fsb, bx, bz))
    # Bright mesh fabric panels in ~4.6 m bays following ground profile (single doubleSided quad/bay)
    n_bays = max(2, int(round(seg / 5.6)))
    for k in range(n_bays):
        t0, t1 = k / float(n_bays), (k + 1) / float(n_bays)
        xa, za = ax + (bx - ax) * t0, az + (bz - az) * t0
        xb, zb = ax + (bx - ax) * t1, az + (bz - az) * t1
        ga = float(sample_road_or_ground_y_safe(sc.fsb, xa, za))
        gb = float(sample_road_or_ground_y_safe(sc.fsb, xb, zb))
        _quad_world(sc, (xa, ga + 0.16, za), (xb, gb + 0.16, zb),
                    (xb, gb + height - 0.08, zb), (xa, ga + height - 0.08, za),
                    "FenceGalvDE", outward_w=(nx, 0.0, nz), uv_scale=1.2)
    # 3 horizontal galvanized rails (top, mid, bottom) as vertical ribbon quads in ~9 m segments
    n_rs = max(1, int(math.ceil(seg / 9.0)))
    for k in range(n_rs):
        t0, t1 = k / float(n_rs), (k + 1) / float(n_rs)
        xa, za = ax + (bx - ax) * t0, az + (bz - az) * t0
        xb, zb = ax + (bx - ax) * t1, az + (bz - az) * t1
        mx, mz = 0.5 * (xa + xb), 0.5 * (za + zb)
        gm = float(sample_road_or_ground_y_safe(sc.fsb, mx, mz))
        for frac, rh in ((height - 0.10, 0.09), (height * 0.52, 0.076), (0.22, 0.09)):
            y0_, y1_ = gm + frac - rh * 0.5, gm + frac + rh * 0.5
            _quad_world(sc, (xa, y0_, za), (xb, y0_, zb), (xb, y1_, zb), (xa, y1_, za),
                        "GalvSteelDE", outward_w=(nx, 0.0, nz), uv_scale=1.2)
    # Vertical square posts every ~2.5 m as crossed vertical quads (buried -0.42 m)
    n_posts = max(2, int(round(seg / 3.1)))
    for k in range(n_posts + 1):
        t = k / float(n_posts)
        px = ax + (bx - ax) * t
        pz = az + (bz - az) * t
        gy = float(sample_road_or_ground_y_safe(sc.fsb, px, pz))
        w = 0.085
        _quad_world(sc, (px - dx * w, gy - 0.42, pz - dz * w), (px + dx * w, gy - 0.42, pz + dz * w),
                    (px + dx * w, gy + height + 0.10, pz + dz * w), (px - dx * w, gy + height + 0.10, pz - dz * w),
                    "GalvSteelDE", outward_w=(nx, 0.0, nz), uv_scale=1.0)
        _quad_world(sc, (px + nx * w, gy - 0.42, pz + nz * w), (px - nx * w, gy - 0.42, pz - nz * w),
                    (px - nx * w, gy + height + 0.10, pz - nz * w), (px + nx * w, gy + height + 0.10, pz + nz * w),
                    "GalvSteelDE", outward_w=(dx, 0.0, dz), uv_scale=1.0)
    # Bolder end gate posts (crossed quads) with concrete collars on both ends
    for (ex, ez, gy_e) in ((ax, az, ya), (bx, bz, yb)):
        w = 0.175
        _quad_world(sc, (ex - dx * w, gy_e - 0.45, ez - dz * w), (ex + dx * w, gy_e - 0.45, ez + dz * w),
                    (ex + dx * w, gy_e + height + 0.26, ez + dz * w), (ex - dx * w, gy_e + height + 0.26, ez - dz * w),
                    "GalvSteelDE", outward_w=(nx, 0.0, nz), uv_scale=1.0)
        _quad_world(sc, (ex + nx * w, gy_e - 0.45, ez + nz * w), (ex - nx * w, gy_e - 0.45, ez - nz * w),
                    (ex - nx * w, gy_e + height + 0.26, ez - nz * w), (ex + nx * w, gy_e + height + 0.26, ez + nz * w),
                    "GalvSteelDE", outward_w=(dx, 0.0, dz), uv_scale=1.0)
        _box_oriented(sc, ex, ez, yaw, 0.24, 0.24, gy_e - 0.30, gy_e + 0.16, "concrete_conc", uv_scale=1.0)
    midx, midz = 0.5 * (ax + bx), 0.5 * (az + bz)
    gmid = 0.5 * (ya + yb)
    sc.register_collision_box(
        f"{sc.name}_fence_{len(sc.collision_boxes) + 1:02d}", "fence",
        midx, midz, seg, 0.18, float(yaw), gmid, height,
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
            pyaw = float((added * 73) % 360)
            gy_s = max(spot[2], _prop_gy(sc, spot[0], spot[1], 0.45))
            _add_nvv_pylon_lite(sc, round(spot[0], 2), round(spot[1], 2), pyaw, gy_s)
            added += 1
            budget[0] -= (len(sc.mesh.verts) - v0)
            global_pts.append((spot[0], spot[1], "nvv"))
        except Exception as e:
            print(f"[KS-082] WARN NVV stop pylon failed: {e}")
    return added


NAMED_DETAIL_IDS = {
    "way/991897163", "way/26505960", "way/49939569", "way/198873544", "way/992139714",
    "Building_DEHE06180000Y2Rg", "Building_DEHE06180000Y2S2", "way/198561799",
    "Building_DEHE06180000tRRt", "way/198563572", "way/198563622", "way/198562236",
    "Building_DEHE06180000tS0o", "Building_DEHE06180000tRXZ", "Building_DEHE06180000tRYH",
    "way/199001108", "Building_DEHE06180000tRYZ",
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

    # 5b) Roof-edge brand fascia board on named mega roofs (double-sided sign above parapet)
    if area >= 1500.0 and budget[0] > 80 and float(main_fr["L"]) > 20.0:
        try:
            bname = str(bld.get("name") or bld.get("shop_name") or "")
            if bname:
                board_txt = bname.split()[0].upper()[:12]
                bg_rgb = (9, 60, 146) if "IKEA" in board_txt else ((176, 24, 28) if "POCO" in board_txt else ((232, 92, 14) if "HORNBACH" in board_txt else (24, 62, 112)))
                fg_rgb = (255, 218, 18) if "IKEA" in board_txt else (255, 255, 255)
                key_r = sc.mat_bank.make_shop_sign_tex(board_txt, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
                sp = _try_place_roof_box(cx, cz, fp, placed, 5.2, 0.45, yaw_deg, margin=1.4)
                if sp is not None:
                    ux_, uz_ = float(main_fr["ux"]), float(main_fr["uz"])
                    vx_, vz_ = -uz_, ux_
                    yb0 = deck_y + 0.90
                    # slim steel legs + cabinet + MastLampDE halo light bar under both sign faces
                    for lsu in (-4.4, 0.0, 4.4):
                        _box_oriented(sc, sp[0] + ux_ * lsu, sp[1] + uz_ * lsu, yaw_deg, 0.09, 0.09,
                                      deck_y + 0.08, yb0 + 0.10, "GalvSteelDE", uv_scale=1.0)
                    _box_oriented(sc, sp[0], sp[1], yaw_deg, 5.1, 0.30, yb0 + 0.02, yb0 + 1.45, "IndTrimLight", uv_scale=0.6)
                    for fsgn in (-1.0, 1.0):
                        _sign_quad(sc, sp[0] + vx_ * fsgn * 0.34, yb0 + 0.72, sp[1] + vz_ * fsgn * 0.34,
                                   vx_ * fsgn, vz_ * fsgn, 9.8, 1.36, key_r)
                        _box_oriented(sc, sp[0] + vx_ * fsgn * 0.36, sp[1] + vz_ * fsgn * 0.36, yaw_deg,
                                      4.95, 0.025, yb0 - 0.05, yb0 + 0.02, "MastLampDE", uv_scale=1.0)
        except Exception as e:
            print(f"[KS-082] WARN roof brand board failed: {e}")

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


def _add_hall_details(sc, bh, bld, ov, budget, gmin, is_mega, is_named, idx, pid, portal_skip=None):
    if budget[0] <= 0 or bh is None:
        return
    def _pk(fk):
        return portal_skip is not None and fk == portal_skip[0]
    def _overlaps_portal(fk, a, b):
        return portal_skip is not None and fk == portal_skip[0] and not (b < portal_skip[1] or a > portal_skip[2])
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
        if _pk(faces[fi][0]):
            if len(faces) > fi + 1 and not _pk(faces[fi + 1][0]):
                fi2 = fi + 1
            else:
                continue
        else:
            fi2 = fi
        fr = faces[fi2][1]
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
        if L < 6.0 or budget[0] < 150 or _pk(fk):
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
            fk_d = None
            for fk_, fr_ in faces:
                if fr_ is fr:
                    fk_d = fk_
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
                if fk_d is not None and _overlaps_portal(fk_d, uc - dw * 0.5 - 0.8, uc + dw * 0.5 + 0.8):
                    continue
                v0 = len(sc.mesh.verts)
                _add_dock_bay(sc, fr, uc, dw, gmin, accent, budget)
                budget[0] -= (len(sc.mesh.verts) - v0)

    # 4) Fascia sign board(s)
    sign_key = ov.get("_sign_mat") if ov else None
    if sign_key and L_main >= 12.0 and budget[0] > 35 and not _pk(faces[0][0]):
        sw = min(16.0, L_main * 0.42)
        sh = min(2.3, max(1.5, sw / 7.5))
        sy = min(float(main_fr["y_top"]) - 0.60 - sh * 0.5,
                 float(main_fr["y_base"]) + max(2.5, float(main_fr["y_top"]) - float(main_fr["y_base"])) * 0.76)
        v0 = len(sc.mesh.verts)
        _emit_sign(sc, main_fr, L_main * 0.5, sy, sw, sh, sign_key, d=0.20)
        budget[0] -= (len(sc.mesh.verts) - v0)
        if area >= 2500.0 and len(faces) > 1 and budget[0] > 45 and not _pk(faces[1][0]):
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
        bh._roof_detailed = True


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
        # projecting glazed lobby canopy with steel frame + yellow entrance portal + glass doors
        cn_d0, cn_d1 = 0.85, 3.85
        cn_y = y_b + eh - 0.35
        p_c0 = _face_pt(main_fr, uc - ew * 0.46, cn_d0)
        p_c1 = _face_pt(main_fr, uc + ew * 0.46, cn_d0)
        p_c3 = _face_pt(main_fr, uc + ew * 0.46, cn_d1)
        p_c2 = _face_pt(main_fr, uc - ew * 0.46, cn_d1)
        _quad_world(sc, (p_c0[0], cn_y, p_c0[2]), (p_c1[0], cn_y, p_c1[2]),
                    (p_c3[0], cn_y + 0.10, p_c3[2]), (p_c2[0], cn_y + 0.10, p_c2[2]),
                    "THA7WindowAtlasDE", outward_w=(0.0, 1.0, 0.0), uv_scale=0.5)
        box_yaw_ikea = math.degrees(math.atan2(float(main_fr["uz"]), float(main_fr["ux"])))
        for sgn_u in (-1.0, 1.0):
            pe = _face_pt(main_fr, uc + sgn_u * ew * 0.46, 0.5 * (cn_d0 + cn_d1))
            _box_oriented(sc, pe[0], pe[2], box_yaw_ikea, 0.07, 1.55, cn_y - 0.08, cn_y + 0.12, "IkeaYellowDE", uv_scale=0.6)
        pf_ = _face_pt(main_fr, uc, 0.5 * (cn_d0 + cn_d1) + 1.5)
        _box_oriented(sc, pf_[0], pf_[2], box_yaw_ikea + 90.0,
                      ew * 0.46, 0.08, cn_y - 0.06, cn_y + 0.16, "GalvSteelDE", uv_scale=0.6)
        # suspended yellow entrance portal frame + dark automatic door leaves + glazing
        _add_face_panel(sc, main_fr, uc - 2.4, uc + 2.4, y_b + eh - 0.55, y_b + eh - 0.15, 0.05, 0.42, "IkeaYellowDE")
        _add_face_panel(sc, main_fr, uc - 2.1, uc + 2.1, y_b + 0.15, y_b + eh - 0.55, 0.10, 0.20, "DarkMetalFrameDE")
        for sgn_u in (-1.0, 1.0):
            _add_face_panel(sc, main_fr, uc + sgn_u * 2.1 - 0.16, uc + sgn_u * 2.1 + 0.16, y_b, y_b + eh - 0.15, 0.10, 0.22, "IkeaYellowDE")
        _emit_face_front(sc, main_fr, uc - 2.0, uc + 2.0, y_b + 0.18, y_b + 2.50, 0.14, "THA7WindowAtlasDE", uv_scale=0.6)
        try:
            eg_key = sc.mat_bank.make_shop_sign_tex("EINGANG", bg_rgb=(20, 30, 46), fg_rgb=(255, 218, 18))
            _emit_sign(sc, main_fr, uc, y_b + eh - 0.35, 3.2, 0.60, eg_key, d=0.24)
        except Exception:
            pass
        for sgn_u in (-0.55, 0.55):
            _emit_face_front(sc, main_fr, uc + sgn_u - 0.05, uc + sgn_u + 0.05, y_b + 0.18, y_b + 2.50, 0.16, "DarkMetalFrameDE")
        # pavement joint lines on the concrete apron in front of the lobby (ground seams, off-asphalt only)
        try:
            for dd_s in (1.6, 2.9, 4.2, 5.5):
                pa0 = _face_pt(main_fr, uc - 4.2, 0.0, dd_s)
                pa1 = _face_pt(main_fr, uc + 4.2, 0.0, dd_s)
                if sc.is_asphalt(pa0[0], pa0[2]) or sc.is_asphalt(pa1[0], pa1[2]):
                    continue
                ya = float(sample_road_or_ground_y_safe(sc.fsb, pa0[0], pa0[2])) + 0.034
                yb_s = float(sample_road_or_ground_y_safe(sc.fsb, pa1[0], pa1[2])) + 0.034
                nx_s = (pa1[2] - pa0[2]) / max(1e-6, math.hypot(pa1[0] - pa0[0], pa1[2] - pa0[2]))
                nz_s = -(pa1[0] - pa0[0]) / max(1e-6, math.hypot(pa1[0] - pa0[0], pa1[2] - pa0[2]))
                _quad_world(sc, (pa0[0], ya, pa0[2]), (pa1[0], yb_s, pa1[2]),
                            (pa1[0] + nx_s * 0.07, yb_s, pa1[2] + nz_s * 0.07), (pa0[0] + nx_s * 0.07, ya, pa0[2] + nz_s * 0.07),
                            "plinth_dark_de", force_up=True, uv_scale=0.8)
        except Exception as e:
            print(f"[KS-082] WARN IKEA apron seams failed: {e}")
        budget[0] -= 160

    # Side entrance glazed doors + awnings on the next 2 faces (corridor visibility)
    for si_f, (fk_s, fr_s) in enumerate(faces[1:3]):
        try:
            Ls_ = float(fr_s["L"])
            ybs_ = float(fr_s["y_base"])
            yts_ = float(fr_s["y_top"])
            if Ls_ < 14.0 or (yts_ - ybs_) < 4.0:
                continue
            for u_s in (Ls_ * 0.28, Ls_ * 0.68):
                _emit_face_front(sc, fr_s, u_s - 2.0, u_s + 2.0, ybs_ + 0.12, ybs_ + 2.55, 0.10, "DarkMetalFrameDE", uv_scale=0.5)
                _emit_face_front(sc, fr_s, u_s - 1.8, u_s + 1.8, ybs_ + 0.16, ybs_ + 2.42, 0.135, "THA7WindowAtlasDE", uv_scale=0.5)
                for su_d in (-0.6, 0.6):
                    _emit_face_front(sc, fr_s, u_s + su_d - 0.05, u_s + su_d + 0.05, ybs_ + 0.16, ybs_ + 2.42, 0.155, "DarkMetalFrameDE", uv_scale=0.5)
                # blue projecting awning
                _add_face_panel(sc, fr_s, u_s - 2.2, u_s + 2.2, ybs_ + 2.72, ybs_ + 2.96, 0.05, 0.62, "IkeaBlueDE")
        except Exception as e:
            print(f"[KS-082] WARN IKEA side entrance failed: {e}")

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


def _add_high_pylon(sc, wx, wz, yaw_deg, labels, height=9.2, halo=True):
    """Double-post German corporate/Autohof high pylon sign with stacked 512:96 boards and
    slim MastLampDE halo light bars above/below the top cabinet (non-emissive, never blown out)."""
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
    bw0 = labels[0][3]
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
        # slim MastLampDE halo light bars front & back under every cabinet (illuminated look; ribbon quads)
        if halo:
            for sgn in (1.0, -1.0):
                cxp = wx + fx * sgn * 0.19
                czp = wz + fz * sgn * 0.19
                hw = bw * 0.5 + 0.04
                y0_, y1_ = y_bot - 0.055, y_bot - 0.020
                _quad_world(sc, (cxp - rx * hw, y0_, czp - rz * hw), (cxp + rx * hw, y0_, czp + rz * hw),
                            (cxp + rx * hw, y1_, czp + rz * hw), (cxp - rx * hw, y1_, czp - rz * hw),
                            "MastLampDE", outward_w=(fx * sgn, 0.0, fz * sgn), uv_scale=1.0)
        y_cursor = y_bot - 0.16
    # Top cap + overhead halo bar
    _box_oriented(sc, wx, wz, yaw_r, bw0 * 0.5 + 0.10, 0.18, gmin + height + 0.09, gmin + height + 0.17, "IndTrimDark", uv_scale=1.0)
    if halo:
        for sgn in (1.0, -1.0):
            cxp = wx + fx * sgn * 0.19
            czp = wz + fz * sgn * 0.19
            hw = bw0 * 0.5 + 0.06
            y0_, y1_ = gmin + height + 0.20, gmin + height + 0.26
            _quad_world(sc, (cxp - rx * hw, y0_, czp - rz * hw), (cxp + rx * hw, y0_, czp + rz * hw),
                        (cxp + rx * hw, y1_, czp + rz * hw), (cxp - rx * hw, y1_, czp - rz * hw),
                        "MastLampDE", outward_w=(fx * sgn, 0.0, fz * sgn), uv_scale=1.0)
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


def _add_lamp_lite(sc, px, pz, height=8.4):
    """Budget-lean German galvanized LED street lamp (57 verts vs ~130 mapkit):
    6-seg plinth collar + 6-seg pole, outreach ribbon arm, dark head box & down-facing lens quad.
    Plinth foot is anchored to the MIN ground over a 2.3 m radius (covers arm + head footprint)
    and buried 0.45 m -> never floats on road embankments."""
    try:
        gy_c = float(sample_road_or_ground_y_safe(sc.fsb, px, pz))
    except Exception:
        gy_c = float(sc.fsb.hgt_at(px, pz))
    gy = gy_c
    try:
        for k in range(8):
            a = math.tau * k / 8.0
            gy = min(gy, float(sc.fsb.surface_y(px + math.cos(a) * 2.3, pz + math.sin(a) * 2.3, mode="max_ground")))
    except Exception:
        pass
    gy -= 0.06
    _cyl_world(sc, px, pz, gy - 0.45, gy_c + 0.45, 0.125, "plinth_dark_de", segs=6, cap_top=True)
    _cyl_world(sc, px, pz, gy_c + 0.36, gy_c + height, 0.062, "GalvSteelDE", segs=6, cap_top=False)
    _quad_world(sc, (px, gy_c + height - 0.06, pz), (px + 1.55, gy_c + height - 0.06, pz),
                (px + 1.55, gy_c + height + 0.02, pz), (px, gy_c + height + 0.02, pz),
                "GalvSteelDE", outward_w=(0.0, 0.0, 1.0), uv_scale=1.0)
    _box_oriented(sc, px + 1.71, pz, 0.0, 0.34, 0.13, gy_c + height - 0.04, gy_c + height + 0.07, "plinth_dark_de", uv_scale=1.0)
    y_l = gy_c + height - 0.045
    _quad_world(sc, (px + 1.45, y_l, pz - 0.09), (px + 1.97, y_l, pz - 0.09),
                (px + 1.97, y_l, pz + 0.09), (px + 1.45, y_l, pz + 0.09),
                "SpandrelPanelDE", outward_w=(0.0, -1.0, 0.0), uv_scale=1.0)
    try:
        sc.lamp_positions.append((round(px, 2), round(pz, 2)))
    except Exception:
        pass
    return True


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
                        if any(gk == "lamp" and math.hypot(px - gx, pz - gz) < 14.0 for gx, gz, gk in global_pts):
                            continue
                        if _add_lamp_lite(sc, round(px, 2), round(pz, 2), height=8.4):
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
            _sp["max_dim"] = min(int(_sp.get("max_dim", 160)), 160)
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
        ("FenceGalvDE", (0.62, 0.65, 0.68), 0.40, 0.58),
        ("TrailerWhiteDE", (0.78, 0.80, 0.82), 0.40, 0.25),
        ("TrailerDarkDE", (0.09, 0.10, 0.12), 0.55, 0.30),
        ("MastLampDE", (0.86, 0.88, 0.90), 0.25, 0.12),
        ("CarSilverLiteDE", (0.58, 0.60, 0.63), 0.28, 0.42),
        ("CarWhiteLiteDE", (0.78, 0.78, 0.75), 0.30, 0.28),
        ("CarRedLiteDE", (0.42, 0.045, 0.055), 0.28, 0.36),
        ("CarBlueLiteDE", (0.055, 0.14, 0.32), 0.28, 0.38),
        ("CarGraphiteLiteDE", (0.09, 0.10, 0.12), 0.30, 0.40),
        ("CarRoofLiteDE", (0.36, 0.38, 0.41), 0.34, 0.34),
        ("TimberDarkDE", (0.28, 0.19, 0.12), 0.78, 0.0),
        ("FurnDE_AnthraciteSteel", (0.068, 0.075, 0.088), 0.36, 0.48),
        ("FurnDE_PostYellow", (0.92, 0.62, 0.025), 0.32, 0.14),
        ("SoilDarkDE", (0.082, 0.052, 0.030), 0.95, 0.0),
        ("RM_ZebraWhiteDE", (0.89, 0.89, 0.87), 0.72, 0.0),
        ("RM_CycleRedDE", (0.48, 0.14, 0.10), 0.80, 0.0),
        ("RM_BusBayYellowDE", (0.85, 0.68, 0.10), 0.76, 0.0),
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
            sp["max_dim"] = 160
            sc.mat_bank._tex_specs[nm] = sp

    blds_sorted = sorted(blds, key=lambda b: -float(b.get("area_m2") or 0.0))
    budget = [int(cfg.get("bld_budget", 6000))]
    added = 0
    bld_polys = []
    extra_masks = []
    portal_pad_rects = []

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
        portal_cfg = PORTAL_CFG.get(bld["id"])
        portal_fr = None
        portal_face_key = None
        portal_skip = None
        if portal_cfg is not None:
            for fk_, fr_ in uniq:
                if (abs(float(fr_["L"]) - float(portal_cfg["fl"])) <= 1.6
                        and math.hypot(float(fr_["p0"][0]) - float(portal_cfg["p0"][0]),
                                       float(fr_["p0"][1]) - float(portal_cfg["p0"][1])) <= 1.8):
                    portal_fr = fr_
                    portal_face_key = fk_
                    break
            if portal_fr is not None:
                puc0 = float(portal_fr["L"]) * 0.5
                pw0 = float(portal_cfg["pw"])
                portal_skip = (portal_face_key, puc0 - pw0 * 0.5 - 1.2, puc0 + pw0 * 0.5 + 1.2)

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
            _add_hall_details(sc, bh, bld, ov, budget, gmin, False, True, idx, pid, portal_skip=portal_skip)
        elif bld["id"] == "way/991897163":
            _add_hall_details(sc, bh, bld, ov, budget, gmin, True, True, idx, pid, portal_skip=portal_skip)
            try:
                _add_landefeld_cladding(sc, bh)
            except Exception as e:
                print(f"[KS-082] WARN Landefeld cladding failed: {e}")
        else:
            if area >= 650.0:
                _add_hall_details(sc, bh, bld, ov, budget, gmin, is_mega, is_named, idx, pid, portal_skip=portal_skip)
                if area >= 1600.0:
                    try:
                        _add_mega_downspouts(sc, bh)
                    except Exception as e:
                        print(f"[KS-082] WARN mega downspouts failed: {e}")
                if area < 1600.0:
                    v0_m = len(sc.mesh.verts)
                    try:
                        _add_medium_hall_depth(sc, bh, bld, idx, pid, portal_skip=portal_skip)
                        ts = MEDIUM_TENANT_SIGNS.get(bld["id"])
                        if ts is not None:
                            _add_tenant_panel(sc, bh, ts[0], ts[1], ts[2])
                        budget[0] -= (len(sc.mesh.verts) - v0_m)
                    except Exception as e:
                        print(f"[KS-082] WARN medium-hall depth failed for {bld['id']}: {e}")
            else:
                for fk, fr in uniq[:3]:
                    if portal_face_key is not None and fk == portal_face_key:
                        continue
                    L = float(fr["L"])
                    if L < 4.2 or budget[0] < 120:
                        continue
                    is_main = (len(uniq) > 0 and fr is uniq[0][1])
                    bays = max(1, min(5 if is_main else 4, int(round(L / (5.0 if is_main else 6.5)))))
                    _emit_windows_budget(sc, bh, fk, floors, bays, budget, frame_mat=FRAME_MATS[idx % 2])
                _add_hall_details(sc, bh, bld, ov, budget, gmin, False, is_named, idx, pid, portal_skip=portal_skip)
                try:
                    _add_small_roof_features(sc, bh, budget)
                except Exception as e:
                    print(f"[KS-082] WARN small roof features failed for {bld['id']}: {e}")

        if portal_fr is not None and bld["id"] in PORTAL_ACCENTS:
            try:
                puc_ = float(portal_fr["L"]) * 0.5
                if _add_portal_v2(sc, bh, portal_fr, puc_, portal_cfg, PORTAL_ACCENTS[bld["id"]],
                                  sign_mat=ov.get("_sign_mat"), gmin=gmin):
                    budget[0] -= 130
                    pcx = _face_pt(portal_fr, puc_, 0.0, 0.45 + float(portal_cfg["depth"]) * 0.5)
                    pyaw = math.degrees(math.atan2(float(portal_fr["uz"]), float(portal_fr["ux"])))
                    portal_pad_rects.append((pcx[0], pcx[2], float(portal_cfg["depth"]), float(portal_cfg["pw"]), pyaw))
                    global_pts.append((pcx[0], pcx[2], "portal"))
            except Exception as e:
                print(f"[KS-082] WARN portal failed for {bld['id']}: {e}")

    block_bbox = (dom[0], dom[1], dom[2], dom[3])
    rng = random.Random(8200 + pid * 17)
    placed_rects = []
    avoid_pts = []
    for (pcx, pcz, pdepth, ppw, pyaw) in portal_pad_rects:
        prad = math.radians(pyaw)
        pca, psa = math.cos(prad), math.sin(prad)
        placed_rects.append(dict(cx=pcx, cz=pcz, hx=ppw * 0.5, hy=pdepth * 0.5, ca=pca, sa=psa, yaw=pyaw,
                                 corners=_make_rect(pcx, pcz, ppw * 0.5, pdepth * 0.5, pyaw), cars=0))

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
            ((9008.0, -3056.0), 0.0, [("POCO", (176, 24, 28), (255, 255, 255), 5.2),
                                      ("EINGANG", (20, 30, 46), (248, 252, 255), 4.8)], 8.4),
        ]
    elif code == "ikea_hero":
        pylon_specs = [
            ((8522.0, -2960.0), 0.0, [("IKEA", (9, 60, 146), (255, 218, 18), 5.6)], 9.0),
            ((8640.0, -2958.0), 0.0, [("IKEA", (9, 60, 146), (255, 218, 18), 5.6), ("PARKHAUS", (250, 205, 15), (18, 30, 70), 5.2)], 9.2),
            ((8678.0, -2722.0), 180.0, [("IKEA", (9, 60, 146), (255, 218, 18), 5.6),
                                        ("EINGANG", (20, 30, 46), (248, 252, 255), 4.8)], 8.8),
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
    car_idx = 0
    for (cx, cz, yaw, hx, hy, occ) in explicit_lots:
        bays = max(2, min(10, int(round(2.0 * hx / 2.8))))
        n_cars = max(0, min(int(round(bays * float(occ))), bays))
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
        # staggered lean parked cars/vans in selected bays (flush on bay surface)
        if n_cars > 0:
            bay_len = (2.0 * hx) / float(bays)
            car_styles = ("sedan", "wagon", "van", "sedan", "wagon")
            car_paints = ("CarSilverLiteDE", "CarGraphiteLiteDE", "CarRedLiteDE", "CarBlueLiteDE",
                          "CarWhiteLiteDE", "CarSilverLiteDE", "CarGraphiteLiteDE", "CarSilverLiteDE")
            pick = [int((k + 0.5) * bays / float(n_cars)) for k in range(n_cars)]
            seen_b = set()
            for b in pick:
                if b in seen_b or rect["cars"] >= n_cars:
                    continue
                seen_b.add(b)
                u_mid = -hx + (b + 0.5) * bay_len
                wx = cx + u_mid * ca
                wz = cz + u_mid * sa
                vx, vz = -sa, ca
                wx += vx * rng_car.uniform(-0.32, 0.32)
                wz += vz * rng_car.uniform(-0.32, 0.32)
                # Blended yaw: bays front along local +v (perp to lot axis) -> world angle atan2(vz, vx)
                yaw_b = math.degrees(math.atan2(vz, vx))
                if rng_car.random() < 0.5:
                    yaw_b += 180.0
                style = car_styles[int(rng_car.random() * len(car_styles)) % len(car_styles)]
                paint = car_paints[int(rng_car.random() * len(car_paints)) % len(car_paints)]
                try:
                    wy = float(sample_road_or_ground_y_safe(sc.fsb, wx, wz)) + 0.022
                    _add_car_lite(sc, round(wx, 2), round(wz, 2), round(yaw_b, 1), style=style,
                                  paint_mat=paint, block_id="lot", car_idx=car_idx, yg=wy)
                    car_idx += 1
                    cars_count += 1
                    rect["cars"] += 1
                except Exception as e:
                    print(f"[KS-082] WARN {code}: car failed: {e}")
        print(f"[KS-082] {code}: lot at ({cx:.1f},{cz:.1f}) yaw={yaw} bays={bays} cars={rect['cars']}")

    # Trailers (semi-trailers at GVZ / retail loading aprons) + recovery search + hitched rigs
    trailers_added = 0
    for (tx, tz, tyaw) in EXPLICIT_TRAILERS.get(code, []):
        ok_tr = _trailer_spot_ok(sc, tx, tz, tyaw, bld_polys, placed_rects, avoid_pts)
        if not ok_tr:
            # Recovery: search nearby clear spot (recovers skipped SE East / tight apron slots)
            spot_tr = _find_prop_rect(sc, tx, tz, tyaw, 6.30, 1.40, bld_polys, placed_rects, avoid_pts,
                                      block_bbox, code, global_pts=None, pad=0.42, bld_pad=0.72,
                                      slope_max=0.28, g_clear=0.0, max_r=28.0, step=2.4, rect_pad=0.85)
            if spot_tr is not None and _trailer_spot_ok(sc, spot_tr[0], spot_tr[1], spot_tr[3],
                                                        bld_polys, placed_rects, avoid_pts):
                tx, tz, tyaw = spot_tr[0], spot_tr[1], spot_tr[3]
                ok_tr = True
                print(f"[KS-082] {code}: recovered trailer slot -> ({tx:.1f},{tz:.1f}) yaw={tyaw:.0f}")
        if ok_tr:
            v0 = len(sc.mesh.verts)
            if code == "ikea_hero":
                tr_var = ("reefer", "tanker", "box")[trailers_added % 3]
            elif code == "se_west_retail":
                tr_var = ("tanker", "reefer", "box")[trailers_added % 3]
            else:
                tr_var = ("box", "reefer", "box", "tanker", "box", "reefer")[trailers_added % 6]
            if _add_semi_trailer(sc, tx, tz, tyaw, variant=tr_var):
                trailers_added += 1
                budget[0] -= (len(sc.mesh.verts) - v0)
                tra = math.radians(tyaw)
                tca, tsa = math.cos(tra), math.sin(tra)
                for off in (-5.5, 0.0, 5.5):
                    global_pts.append((tx + tca * off, tz + tsa * off, "trailer"))
                avoid_pts.append((tx, tz, 6.0))
        else:
            print(f"[KS-082] WARN {code}: trailer spot ({tx:.1f},{tz:.1f}) failed re-check -> skipped")

    # Hitched tractor+trailer semi-rigs (GVZ yards & A7 Autohof)
    rigs_added = 0
    for ri, (tx, tz, tyaw) in enumerate(EXPLICIT_RIGS.get(code, [])):
        spot_rg = _find_prop_rect(sc, tx, tz, tyaw, 8.05, 1.50, bld_polys, placed_rects, avoid_pts,
                                  block_bbox, code, global_pts=global_pts, pad=0.45, bld_pad=1.05,
                                  slope_max=0.27, g_clear=3.2, max_r=40.0, step=3.0, rect_pad=0.75)
        if spot_rg is None:
            spot_rg = _find_prop_rect(sc, tx, tz, tyaw, 8.05, 1.50, bld_polys, placed_rects, avoid_pts,
                                      block_bbox, code, global_pts=None, pad=0.45, bld_pad=1.05,
                                      slope_max=0.27, g_clear=0.0, max_r=52.0, step=3.5, rect_pad=0.6)
        if spot_rg is None:
            print(f"[KS-082] WARN {code}: no rig spot near ({tx:.0f},{tz:.0f})")
            continue
        px, pz, gy_rg, yw_rg = spot_rg
        paint_rg = ("IndAccentRed", "IndAccentBlue", "IndAccentOrange", "IndAccentGreen")[ri % 4]
        liv_spec = {
            "nw_north": ("GVZ KASSEL", (18, 58, 120), (255, 255, 255)),
            "sw_gvz_logistik": ("GVZ LOGISTIK", (24, 66, 130), (255, 255, 255)),
            "se_west_retail": ("AUTOHOF", (28, 46, 82), (255, 222, 30)),
            "se_east_a7": ("AUTOHOF", (28, 46, 82), (255, 222, 30)),
            "ikea_hero": ("IKEA LOGISTIK", (9, 60, 146), (255, 218, 18)),
        }.get(code, ("LOGISTIK", (24, 58, 96), (255, 255, 255)))
        try:
            livery_key = sc.mat_bank.make_shop_sign_tex(liv_spec[0], bg_rgb=liv_spec[1], fg_rgb=liv_spec[2])
        except Exception:
            livery_key = None
        v0 = len(sc.mesh.verts)
        if _add_semi_rig(sc, px, pz, yw_rg, paint_mat=paint_rg, livery_key=livery_key):
            rigs_added += 1
            budget[0] -= (len(sc.mesh.verts) - v0)
            rca, rsa = math.cos(math.radians(yw_rg)), math.sin(math.radians(yw_rg))
            placed_rects.append(dict(cx=px, cz=pz, hx=8.1, hy=1.6, ca=rca, sa=rsa, yaw=yw_rg,
                                     corners=_make_rect(px, pz, 8.1, 1.6, yw_rg), cars=0))
            avoid_pts.append((px, pz, 8.4))
            for off in (-6.5, -2.5, 1.5, 5.5):
                global_pts.append((px + rca * off, pz + rsa * off, "rig"))
            print(f"[KS-082] {code}: hitched semi-rig at ({px:.1f},{pz:.1f}) yaw={yw_rg:.0f}")

    masts_added = 0
    for (cx, cz, yaw, hx, hy, occ) in explicit_lots:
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
            if _add_yard_fence(sc, (ax, az), (bx, bz), height=2.05):
                fences_added += 1
                budget[0] -= (len(sc.mesh.verts) - v0)
                for t in (0.0, 0.5, 1.0):
                    px = ax + (bx - ax) * t
                    pz = az + (bz - az) * t
                    global_pts.append((px, pz, "fence"))
        else:
            print(f"[KS-082] WARN {code}: fence ({ax:.0f},{az:.0f})-({bx:.0f},{bz:.0f}) failed re-check -> skipped")

    # ------------------------------------------------------------------
    # 2b) Cycle 4 yard kit: tractor rigs, ISO container stacks, gatehouses + booms,
    #     cart-return corrals, EV chargers and yellow bollards
    # ------------------------------------------------------------------
    tractors_added = 0
    for ti, (tx, tz, tyaw) in enumerate(EXPLICIT_TRACTORS.get(code, [])):
        if tractors_added >= int(cfg.get("tractor_target", 0)):
            break
        spot_t = _find_prop_rect(sc, tx, tz, tyaw, 3.15, 1.55, bld_polys, placed_rects, avoid_pts,
                                 block_bbox, code, global_pts=global_pts, pad=0.5, bld_pad=1.1,
                                 slope_max=0.28, g_clear=4.8, max_r=38.0, step=3.0)
        if spot_t is None:
            print(f"[KS-082] WARN {code}: no tractor spot near ({tx:.0f},{tz:.0f})")
            continue
        px, pz, gy_t, yw_t = spot_t
        paint = ("IndAccentRed", "IndAccentBlue", "IndAccentOrange", "IndAccentBlue")[ti % 4]
        v0 = len(sc.mesh.verts)
        if _add_tractor_unit(sc, px, pz, yw_t, paint_mat=paint):
            tractors_added += 1
            budget[0] -= (len(sc.mesh.verts) - v0)
            placed_rects.append(dict(cx=px, cz=pz, hx=3.3, hy=1.6, ca=math.cos(math.radians(yw_t)),
                                     sa=math.sin(math.radians(yw_t)), yaw=yw_t,
                                     corners=_make_rect(px, pz, 3.3, 1.6, yw_t), cars=0))
            avoid_pts.append((px, pz, 4.0))
            global_pts.append((px, pz, "tractor"))
            print(f"[KS-082] {code}: tractor at ({px:.1f},{pz:.1f}) yaw={yw_t:.0f}")

    containers_added = 0
    container_stacks_added = 0
    for ci, (tx, tz, tyaw, tier) in enumerate(EXPLICIT_CONTAINERS.get(code, [])):
        spot_c = _find_prop_rect(sc, tx, tz, tyaw, 3.25, 1.45, bld_polys, placed_rects, avoid_pts,
                                 block_bbox, code, global_pts=global_pts, pad=0.42, bld_pad=0.95,
                                 slope_max=0.24, g_clear=3.2, max_r=32.0, step=2.5)
        if spot_c is None:
            spot_c = _find_prop_rect(sc, tx, tz, tyaw, 3.25, 1.45, bld_polys, placed_rects, avoid_pts,
                                     block_bbox, code, global_pts=None, pad=0.42, bld_pad=0.95,
                                     slope_max=0.26, g_clear=0.0, max_r=40.0, step=3.0, rect_pad=0.35)
        if spot_c is None:
            print(f"[KS-082] WARN {code}: no container spot near ({tx:.0f},{tz:.0f})")
            continue
        px, pz, gy_c, yw_c = spot_c
        try:
            gy_c = _prop_gy(sc, px, pz, 3.1)
        except Exception:
            pass
        v0 = len(sc.mesh.verts)
        if _add_iso_container(sc, px, pz, yw_c, tier=max(1, int(tier)), col_idx=ci):
            containers_added += max(1, int(tier))
            container_stacks_added += 1
            budget[0] -= (len(sc.mesh.verts) - v0)
            placed_rects.append(dict(cx=px, cz=pz, hx=3.3, hy=1.55, ca=math.cos(math.radians(yw_c)),
                                     sa=math.sin(math.radians(yw_c)), yaw=yw_c,
                                     corners=_make_rect(px, pz, 3.3, 1.55, yw_c), cars=0))
            avoid_pts.append((px, pz, 3.6))
            global_pts.append((px, pz, "container"))
            print(f"[KS-082] {code}: container stack tier={tier} at ({px:.1f},{pz:.1f}) yaw={yw_c:.0f}")

    gatehouses_added = 0
    for gi, (gx, gz, gyaw) in enumerate(GATEHOUSE_TARGETS.get(code, [])):
        spot_g = _find_prop_rect(sc, gx, gz, gyaw, 2.15, 1.90, bld_polys, placed_rects, avoid_pts,
                                 block_bbox, code, global_pts=global_pts, pad=0.42, bld_pad=1.05,
                                 slope_max=0.26, g_clear=4.2, max_r=34.0, step=2.5)
        if spot_g is None:
            print(f"[KS-082] WARN {code}: no gatehouse spot near ({gx:.0f},{gz:.0f})")
            continue
        px, pz, gy_g, yw_g = spot_g
        v0 = len(sc.mesh.verts)
        accent_g = ("IndAccentBlue", "IndAccentOrange", "IndAccentGreen", "IndAccentBlue")[gi % 4]
        if _add_gatehouse(sc, px, pz, yw_g, accent=accent_g):
            gatehouses_added += 1
            budget[0] -= (len(sc.mesh.verts) - v0)
            placed_rects.append(dict(cx=px, cz=pz, hx=2.3, hy=2.0, ca=math.cos(math.radians(yw_g)),
                                     sa=math.sin(math.radians(yw_g)), yaw=yw_g,
                                     corners=_make_rect(px, pz, 2.3, 2.0, yw_g), cars=0))
            avoid_pts.append((px, pz, 3.4))
            global_pts.append((px, pz, "gatehouse"))
            print(f"[KS-082] {code}: gatehouse at ({px:.1f},{pz:.1f}) yaw={yw_g:.0f}")

    carts_added = 0
    try:
        cart_sign_key = sc.mat_bank.make_shop_sign_tex("WAGEN", bg_rgb=(20, 30, 46), fg_rgb=(248, 252, 255))
    except Exception:
        cart_sign_key = None
    for ki, (tx, tz, tyaw) in enumerate(CART_TARGETS.get(code, [])):
        spot_k = _find_prop_rect(sc, tx, tz, tyaw, 2.25, 1.75, bld_polys, placed_rects, avoid_pts,
                                 block_bbox, code, global_pts=global_pts, pad=0.45, bld_pad=1.15,
                                 slope_max=0.22, g_clear=3.6, max_r=34.0, step=2.5)
        if spot_k is None:
            print(f"[KS-082] WARN {code}: no cart corral spot near ({tx:.0f},{tz:.0f})")
            continue
        px, pz, gy_k, yw_k = spot_k
        if code == "se_east_a7":
            accent_k = "IndAccentOrange" if ki == 0 else "IndAccentRed"
        else:
            accent_k = "IndAccentYellow"
        v0 = len(sc.mesh.verts)
        if _add_cart_shelter(sc, px, pz, yw_k, accent=accent_k, brand_sign_key=cart_sign_key):
            carts_added += 1
            budget[0] -= (len(sc.mesh.verts) - v0)
            placed_rects.append(dict(cx=px, cz=pz, hx=2.1, hy=1.6, ca=math.cos(math.radians(yw_k)),
                                     sa=math.sin(math.radians(yw_k)), yaw=yw_k,
                                     corners=_make_rect(px, pz, 2.1, 1.6, yw_k), cars=0))
            avoid_pts.append((px, pz, 2.8))
            global_pts.append((px, pz, "carts"))
            print(f"[KS-082] {code}: cart corral at ({px:.1f},{pz:.1f}) yaw={yw_k:.0f}")

    ev_added = 0
    for (tx, tz, tyaw) in EV_TARGETS.get(code, []):
        spot_e = _find_prop_rect(sc, tx, tz, tyaw, 0.70, 0.55, bld_polys, placed_rects, avoid_pts,
                                 block_bbox, code, global_pts=global_pts, pad=0.40, bld_pad=0.85,
                                 slope_max=0.24, g_clear=3.0, max_r=28.0, step=2.2, rect_pad=0.3)
        if spot_e is None:
            continue
        px, pz, gy_e, yw_e = spot_e
        gy_e = max(gy_e, _prop_gy(sc, px, pz, 0.5))
        v0 = len(sc.mesh.verts)
        try:
            _add_ev_charger(sc, px, pz, yw_e, gy_e - 0.02)
            ev_added += 1
            budget[0] -= (len(sc.mesh.verts) - v0)
            placed_rects.append(dict(cx=px, cz=pz, hx=0.85, hy=0.70, ca=math.cos(math.radians(yw_e)),
                                     sa=math.sin(math.radians(yw_e)), yaw=yw_e,
                                     corners=_make_rect(px, pz, 0.85, 0.70, yw_e), cars=0))
            avoid_pts.append((px, pz, 1.4))
            global_pts.append((px, pz, "ev"))
        except Exception as e:
            print(f"[KS-082] WARN EV charger failed: {e}")

    # EV charging islands (4 painted bays + 4 chargers + solar canopy + 2 plugged EVs)
    ev_islands_added = 0
    ev_cars_added = 0
    paint_ev = car_paints[0] if car_paints else "CarWhiteLiteDE"
    for (tx, tz, tyaw) in EV_ISLAND_TARGETS.get(code, []):
        spot_i = _find_prop_rect(sc, tx, tz, tyaw, 5.42, 6.35, bld_polys, placed_rects, avoid_pts,
                                 block_bbox, code, global_pts=global_pts, pad=0.45, bld_pad=1.15,
                                 slope_max=0.26, g_clear=3.0, max_r=36.0, step=3.0, rect_pad=0.5)
        if spot_i is None:
            continue
        px, pz, gy_i, yw_i = spot_i
        v0 = len(sc.mesh.verts)
        try:
            n_ev_cars_req = 3 if code in ("se_east_a7", "se_west_retail", "ikea_hero") else 2
            ev_sign_key = None
            try:
                ev_tag, ev_bg = {"ikea_hero": ("E-LADEN", (9, 60, 146)), "se_east_a7": ("E-LADEN", (20, 84, 60)),
                                 "se_west_retail": ("E-LADEN", (28, 46, 82)), "sw_gvz_logistik": ("E-LADEN", (24, 66, 130)),
                                 "nw_north": ("E-LADEN", (24, 66, 130))}.get(code, ("E-LADEN", (24, 66, 130)))
                ev_sign_key = sc.mat_bank.make_shop_sign_tex(ev_tag, bg_rgb=ev_bg, fg_rgb=(255, 255, 255))
            except Exception:
                ev_sign_key = None
            _, n_evc = _add_ev_island(sc, px, pz, yw_i, car_paint_mat=paint_ev, car_idx_base=car_idx, n_cars=n_ev_cars_req, sign_key=ev_sign_key)
            ev_islands_added += 1
            ev_cars_added += n_evc
            car_idx += n_evc
            cars_count += n_evc
            budget[0] -= (len(sc.mesh.verts) - v0)
            ica, isa = math.cos(math.radians(yw_i)), math.sin(math.radians(yw_i))
            placed_rects.append(dict(cx=px + (-isa) * 3.5, cz=pz + ica * 3.5, hx=5.42, hy=6.35,
                                     ca=ica, sa=isa, yaw=yw_i,
                                     corners=_make_rect(px, pz, 5.42, 6.35, yw_i), cars=n_evc))
            avoid_pts.append((px, pz, 6.8))
            global_pts.append((px, pz, "ev_island"))
            print(f"[KS-082] {code}: EV island at ({px:.1f},{pz:.1f}) yaw={yw_i:.0f} cars={n_evc}")
            break
        except Exception as e:
            print(f"[KS-082] WARN EV island failed: {e}")

    # Pedestrian / cart wayfinding signs at IKEA & POCO entries
    signs_added = 0
    for (tx, tz, tyaw, brand, sub_kind) in WAYFINDING_TARGETS.get(code, []):
        spot_w = _find_prop_rect(sc, tx, tz, tyaw, 0.80, 0.45, bld_polys, placed_rects, avoid_pts,
                                 block_bbox, code, global_pts=global_pts, pad=0.35, bld_pad=0.85,
                                 slope_max=0.24, g_clear=2.2, max_r=24.0, step=2.2, rect_pad=0.25)
        if spot_w is None:
            continue
        px, pz, gy_w, yw_w = spot_w
        v0 = len(sc.mesh.verts)
        try:
            if _add_wayfinding_sign(sc, px, pz, yw_w, brand, sub_kind):
                signs_added += 1
                budget[0] -= (len(sc.mesh.verts) - v0)
                placed_rects.append(dict(cx=px, cz=pz, hx=0.80, hy=0.45, ca=math.cos(math.radians(yw_w)),
                                         sa=math.sin(math.radians(yw_w)), yaw=yw_w,
                                         corners=_make_rect(px, pz, 0.80, 0.45, yw_w), cars=0))
                avoid_pts.append((px, pz, 1.6))
                global_pts.append((px, pz, "wayfinding"))
                print(f"[KS-082] {code}: wayfinding sign {brand}/{sub_kind} at ({px:.1f},{pz:.1f})")
        except Exception as e:
            print(f"[KS-082] WARN wayfinding sign failed: {e}")

    bike_racks_added = 0
    for (tx, tz, tyaw) in BIKE_RACK_TARGETS.get(code, []):
        spot_b = _find_prop_rect(sc, tx, tz, tyaw, 1.15, 0.55, bld_polys, placed_rects, avoid_pts,
                                 block_bbox, code, global_pts=global_pts, pad=0.35, bld_pad=0.85,
                                 slope_max=0.22, g_clear=1.6, max_r=24.0, step=2.2, rect_pad=0.3)
        if spot_b is None:
            continue
        px, pz, gy_b, yw_b = spot_b
        v0 = len(sc.mesh.verts)
        try:
            if _add_bike_rack_lite(sc, px, pz, yw_b, gy_b):
                bike_racks_added += 1
                budget[0] -= (len(sc.mesh.verts) - v0)
                placed_rects.append(dict(cx=px, cz=pz, hx=1.15, hy=0.55, ca=math.cos(math.radians(yw_b)),
                                         sa=math.sin(math.radians(yw_b)), yaw=yw_b,
                                         corners=_make_rect(px, pz, 1.15, 0.55, yw_b), cars=0))
                avoid_pts.append((px, pz, 2.0))
                global_pts.append((px, pz, "bikerack"))
                print(f"[KS-082] {code}: bike rack at ({px:.1f},{pz:.1f}) yaw={yw_b:.0f}")
        except Exception as e:
            print(f"[KS-082] WARN bike rack failed: {e}")

    benches_added = 0
    for (tx, tz, tyaw) in BENCH_TARGETS.get(code, []):
        spot_bn = _find_prop_rect(sc, tx, tz, tyaw, 1.05, 0.45, bld_polys, placed_rects, avoid_pts,
                                  block_bbox, code, global_pts=global_pts, pad=0.35, bld_pad=0.85,
                                  slope_max=0.22, g_clear=1.4, max_r=22.0, step=2.2, rect_pad=0.25)
        if spot_bn is None:
            continue
        px, pz, gy_bn, yw_bn = spot_bn
        v0 = len(sc.mesh.verts)
        try:
            _add_bench_lite(sc, px, pz, yw_bn, gy_bn)
            benches_added += 1
            budget[0] -= (len(sc.mesh.verts) - v0)
            placed_rects.append(dict(cx=px, cz=pz, hx=1.05, hy=0.45, ca=math.cos(math.radians(yw_bn)),
                                     sa=math.sin(math.radians(yw_bn)), yaw=yw_bn,
                                     corners=_make_rect(px, pz, 1.05, 0.45, yw_bn), cars=0))
            avoid_pts.append((px, pz, 1.8))
            global_pts.append((px, pz, "bench"))
            print(f"[KS-082] {code}: bench at ({px:.1f},{pz:.1f}) yaw={yw_bn:.0f}")
        except Exception as e:
            print(f"[KS-082] WARN bench failed: {e}")

    planters_added = 0
    for (tx, tz, tyaw) in PLANTER_TARGETS.get(code, []):
        spot_pl = _find_prop_rect(sc, tx, tz, tyaw, 0.92, 0.92, bld_polys, placed_rects, avoid_pts,
                                  block_bbox, code, global_pts=global_pts, pad=0.35, bld_pad=0.85,
                                  slope_max=0.22, g_clear=1.8, max_r=22.0, step=2.2, rect_pad=0.25)
        if spot_pl is None:
            continue
        px, pz, gy_pl, yw_pl = spot_pl
        v0 = len(sc.mesh.verts)
        try:
            if _add_planter_lite(sc, px, pz, yw_pl, gy_pl):
                planters_added += 1
                budget[0] -= (len(sc.mesh.verts) - v0)
                placed_rects.append(dict(cx=px, cz=pz, hx=0.92, hy=0.92, ca=math.cos(math.radians(yw_pl)),
                                         sa=math.sin(math.radians(yw_pl)), yaw=yw_pl,
                                         corners=_make_rect(px, pz, 0.92, 0.92, yw_pl), cars=0))
                avoid_pts.append((px, pz, 1.8))
                global_pts.append((px, pz, "planter"))
                print(f"[KS-082] {code}: planter at ({px:.1f},{pz:.1f})")
        except Exception as e:
            print(f"[KS-082] WARN planter failed: {e}")

    postboxes_added = 0
    for (tx, tz, tyaw) in POSTBOX_TARGETS.get(code, []):
        spot_pb = _find_prop_rect(sc, tx, tz, tyaw, 0.45, 0.35, bld_polys, placed_rects, avoid_pts,
                                  block_bbox, code, global_pts=global_pts, pad=0.35, bld_pad=0.85,
                                  slope_max=0.22, g_clear=1.6, max_r=22.0, step=2.2, rect_pad=0.25)
        if spot_pb is None:
            continue
        px, pz, gy_pb, yw_pb = spot_pb
        v0 = len(sc.mesh.verts)
        try:
            if _add_postbox_lite(sc, px, pz, yw_pb, gy_pb):
                postboxes_added += 1
                budget[0] -= (len(sc.mesh.verts) - v0)
                placed_rects.append(dict(cx=px, cz=pz, hx=0.45, hy=0.35, ca=math.cos(math.radians(yw_pb)),
                                         sa=math.sin(math.radians(yw_pb)), yaw=yw_pb,
                                         corners=_make_rect(px, pz, 0.45, 0.35, yw_pb), cars=0))
                avoid_pts.append((px, pz, 1.4))
                global_pts.append((px, pz, "postbox"))
                print(f"[KS-082] {code}: postbox at ({px:.1f},{pz:.1f})")
        except Exception as e:
            print(f"[KS-082] WARN postbox failed: {e}")

    flags_added = 0
    if code == "ikea_hero":
        for (tx, tz, tyaw) in ((8620.0, -2915.0, 98.0), (8642.0, -2933.0, 98.0)):
            spot_fl = _find_prop_rect(sc, tx, tz, tyaw, 0.30, 0.30, bld_polys, placed_rects, avoid_pts,
                                      block_bbox, code, global_pts=global_pts, pad=0.30, bld_pad=0.75,
                                      slope_max=0.22, g_clear=2.0, max_r=16.0, step=1.8, rect_pad=0.20)
            if spot_fl is None:
                continue
            px, pz, gy_fl, yw_fl = spot_fl
            v0 = len(sc.mesh.verts)
            try:
                if _add_flag_pole(sc, px, pz, yw_fl, text="IKEA"):
                    flags_added += 1
                    budget[0] -= (len(sc.mesh.verts) - v0)
                    avoid_pts.append((px, pz, 1.2))
                    global_pts.append((px, pz, "flag"))
                    print(f"[KS-082] {code}: flag pole at ({px:.1f},{pz:.1f})")
            except Exception as e:
                print(f"[KS-082] WARN flag pole failed: {e}")

    bollards_added = 0
    lot_rects = [r for r in placed_rects if r.get("cars", 0) > 0]
    for ri, r in enumerate(lot_rects[:6]):
        if bollards_added >= 14:
            break
        ca_r, sa_r = r["ca"], r["sa"]
        vx_r, vz_r = -sa_r, ca_r
        for sgn_u in (-1.0, 1.0):
            if bollards_added >= 14:
                break
            for off_v in (-1.15, 0.0, 1.15):
                px = r["cx"] + sgn_u * (r["hx"] + 0.75) * ca_r + off_v * vx_r
                pz = r["cz"] + sgn_u * (r["hx"] + 0.75) * sa_r + off_v * vz_r
                base_b = _spot_ok(sc, px, pz, block_bbox, bld_polys, clear_r=0.35, near_asphalt_r=0.62,
                                  slope_max=0.36, flat_foot=0.22)
                if base_b is None:
                    continue
                if _in_any_rect(px, pz, placed_rects, pad=0.12):
                    continue
                if any(math.hypot(px - qx, pz - qz) < 1.5 for qx, qz, _k in global_pts):
                    continue
                gy_b = max(base_b, _prop_gy(sc, px, pz, 0.22))
                if _add_bollard(sc, px, pz, gy_b - 0.03):
                    bollards_added += 1
                    global_pts.append((px, pz, "bollard"))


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
        gy_f = max(base, _prop_gy(sc, fx, fz, 0.9)) if i in (1, 2, 3) else max(base, _prop_gy(sc, fx, fz, 0.45))
        try:
            if i == 0:
                _add_nvv_pylon_lite(sc, round(fx, 2), round(fz, 2), yyaw, gy_f)
            elif i == 1:
                _add_planter_lite(sc, round(fx, 2), round(fz, 2), yyaw, gy_f)
            elif i == 2:
                _add_bench_lite(sc, round(fx, 2), round(fz, 2), yyaw, gy_f)
            else:
                _add_postbox_lite(sc, round(fx, 2), round(fz, 2), yyaw, gy_f)
            global_pts.append((fx, fz, "furn"))
        except Exception as e:
            print(f"[KS-082] WARN furniture failed: {e}")

    # Bus shelter: near official OSM bus stop within block if flat clear spot nearby
    stop_candidates = []
    for st in (gt["osm"].get("transit_stops") or []):
        swx, swz = float(st.get("wx") or 0.0), float(st.get("wz") or 0.0)
        if _in_block(swx, swz, block_bbox, code, pad=0.0):
            stop_candidates.append((swx, swz, str(st.get("name") or "")))
    # add block EXTRA_STOPS coordinates as additional shelter anchors (for 2nd shelter)
    for (ex_, ez_) in EXTRA_STOPS.get(code, []):
        if _in_block(ex_, ez_, block_bbox, code, pad=0.0):
            stop_candidates.append((ex_, ez_, "NVV stop"))
    shelter_target = max(1, int(cfg.get("shelter_target", 1)))
    shelter_placed = 0
    for swx, swz, sname in stop_candidates:
        if shelter_placed >= shelter_target:
            break
        if any(math.hypot(swx - qx, swz - qz) < 6.0 and k == "shelter_try" for qx, qz, k in global_pts):
            continue
        used_here = False
        for rad in (0.0, 8.0, 14.0, 22.0, 30.0):
            if used_here:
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
                nbays = 2 if shelter_placed == 0 else 1
                try:
                    sc.add_bus_shelter((round(px, 2), round(pz, 2)), yaw=float((pid * 90 + shelter_placed * 180) % 360),
                                       bays=nbays, style="de_glass_dark")
                    shelter_placed += 1
                    global_pts.append((px, pz, "shelter"))
                    global_pts.append((swx, swz, "shelter_try"))
                    # canopy illumination strip + illuminated timetable light-box on shelter back wall
                    try:
                        sg_y = float(sc.fsb.height_at(px, pz))
                        yaw_s = float((pid * 90 + shelter_placed * 180) % 360)
                        _box_oriented(sc, px, pz, yaw_s, 1.55, 0.16, sg_y + 2.34, sg_y + 2.42, "MastLampDE", uv_scale=1.0)
                        _box_oriented(sc, px, pz, yaw_s, 0.42, 0.07, sg_y + 1.25, sg_y + 1.92, "IndTrimDark", uv_scale=0.5)
                        lf_x = math.cos(math.radians(yaw_s))
                        lf_z = math.sin(math.radians(yaw_s))
                        _sign_plane_quad(sc, px + lf_z * 0.085, sg_y + 1.58, pz - lf_x * 0.085, lf_z, -lf_x, 0.36, 0.56, "FurnDE_NVV_Timetable")
                    except Exception as e:
                        print(f"[KS-082] WARN shelter lightbox failed: {e}")
                    placed_rects.append(dict(cx=px, cz=pz, hx=1.65 if nbays == 1 else 2.75, hy=1.05,
                                             ca=math.cos(math.radians((pid * 90 + shelter_placed * 180) % 180)),
                                             sa=math.sin(math.radians((pid * 90 + shelter_placed * 180) % 180)),
                                             yaw=0.0, corners=_make_rect(px, pz, 1.65, 1.05, 0.0), cars=0))
                    print(f"[KS-082] {code}: bus shelter#{shelter_placed} near '{sname}' at ({px:.1f},{pz:.1f}) bays={nbays}")
                except Exception as e:
                    print(f"[KS-082] WARN bus shelter failed: {e}")
                used_here = True
                break

    stops_added = _place_extra_stops(sc, code, EXTRA_STOPS.get(code, []), bld_polys,
                                      placed_rects, global_pts, budget)
    # Free-standing NVV timetable board next to placed shelters
    tt_boards = 0
    if not getattr(sc, "_furn_de_bound", False):
        try:
            furniture_de._bind_furniture_materials(sc)
            sc._furn_de_bound = True
        except Exception:
            pass
    for sx_, sz_, sk_ in list(global_pts):
        if sk_ != "shelter":
            continue
        if tt_boards >= 3:
            break
        for rad_b in (2.6, 3.4, 4.2):
            placed_b = False
            for ang_b in (0, 90, 180, 270, 45, 135, 225, 315):
                px_b = sx_ + math.cos(math.radians(ang_b)) * rad_b
                pz_b = sz_ + math.sin(math.radians(ang_b)) * rad_b
                if not _in_block(px_b, pz_b, block_bbox, code, pad=2.5):
                    continue
                if sc.is_asphalt(px_b, pz_b) or _in_any_rect(px_b, pz_b, placed_rects, pad=0.6):
                    continue
                if any(math.hypot(px_b - qx, pz_b - qz) < 1.8 for qx, qz, _k in global_pts):
                    continue
                try:
                    gyb = _prop_gy(sc, px_b, pz_b, 0.35)
                    yaw_b = float(ang_b)
                    # galvanized post + dark timetable cabinet + NVV timetable texture faces
                    _cyl_world(sc, px_b, pz_b, gyb - 0.28, gyb + 2.10, 0.045, "GalvSteelDE", segs=6, cap_top=True)
                    _box_oriented(sc, px_b, pz_b, yaw_b, 0.32, 0.09, gyb + 1.05, gyb + 2.02, "IndTrimDark", uv_scale=0.5)
                    fx_b, fz_b = math.cos(math.radians(yaw_b)), math.sin(math.radians(yaw_b))
                    for fsgn in (-1.0, 1.0):
                        _sign_plane_quad(sc, px_b + fx_b * fsgn * 0.10, gyb + 1.54, pz_b + fz_b * fsgn * 0.10,
                                         fx_b * fsgn, fz_b * fsgn, 0.56, 0.86, "FurnDE_NVV_Timetable")
                    global_pts.append((px_b, pz_b, "timetable"))
                    tt_boards += 1
                    placed_b = True
                except Exception as e:
                    print(f"[KS-082] WARN timetable failed: {e}")
                break
            if placed_b:
                break

    # Bus-stop bay dashed yellow outline on nearest road asphalt parallel to shelter frontage
    bus_bays_painted = 0
    for sx_, sz_, sk_ in list(global_pts):
        if sk_ != "shelter" or bus_bays_painted >= 2:
            continue
        if not _in_block(sx_, sz_, block_bbox, code, pad=0.0):
            continue
        try:
            best = None
            for rad_b in (4.5, 6.0, 7.5, 9.0):
                for ang_b in range(0, 360, 30):
                    qx = sx_ + math.cos(math.radians(ang_b)) * rad_b
                    qz = sz_ + math.sin(math.radians(ang_b)) * rad_b
                    if not sc.is_asphalt(qx, qz):
                        continue
                    # find road tangent by probing 8 directions for longest asphalt run
                    for (tx_, tz_) in ((1, 0), (0, 1), (0.707, 0.707), (-0.707, 0.707), (0.707, -0.707), (-0.707, -0.707)):
                        ok_run = 0
                        for step_k in (-6.0, -3.0, 0.0, 3.0, 6.0):
                            if sc.is_asphalt(qx + tx_ * step_k, qz + tz_ * step_k):
                                ok_run += 1
                        if ok_run >= 4:
                            best = (qx, qz, tx_, tz_)
                            break
                    if best:
                        break
                if best:
                    break
            if best and _in_block(best[0], best[1], block_bbox, code, pad=1.0):
                nb = _add_bus_bay_rm(sc, best[0], best[1], best[2], best[3], length=13.0, width=2.3)
                if nb > 0:
                    bus_bays_painted += 1
                    print(f"[KS-082] {code}: bus-bay paint near ({best[0]:.1f},{best[1]:.1f}) dashes={nb}")
        except Exception as e:
            print(f"[KS-082] WARN bus bay failed: {e}")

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
                if _add_lean_hedge(sc, p0, p1, height=1.15, width=0.78, seed=42 + pid * 7 + hedges_done):
                    hedges_done += 1
                    global_pts.append((hx, hz, "hedge"))
                    break
            except Exception:
                pass

    # ------------------------------------------------------------------
    # 2c) Cycle 6 streetscape: junction corner granite paving fan + RM zebra crossings
    # ------------------------------------------------------------------
    corner_cells = 0
    try:
        if code in ("se_west_retail", "se_east_a7"):
            corner_cells = _pave_junction_corner(sc, 8796.0, -3295.0, radius=16.0, cell=1.25,
                                                 dom_x0=dom[0], dom_x1=dom[1])
        if corner_cells:
            print(f"[KS-082] {code}: junction corner paving cells={corner_cells}")
            # plaza lamp posts + low gutter rail edge along the brick corner plaza
            for (lx_p, lz_p) in ((8804.0, -3288.0), (8794.0, -3300.0)):
                if code == "se_west_retail" and lx_p >= 8800.0:
                    continue
                if code == "se_east_a7" and lx_p < 8800.0:
                    continue
                if sc.is_asphalt(lx_p, lz_p) or _in_any_rect(lx_p, lz_p, placed_rects, pad=0.6):
                    continue
                try:
                    if _add_lamp_lite(sc, lx_p, lz_p, height=6.2):
                        global_pts.append((lx_p, lz_p, "lamp"))
                except Exception as e:
                    print(f"[KS-082] WARN plaza lamp failed: {e}")
            # low canopy gutter rail running along the plaza road-facing edge (ribbon + posts)
            try:
                for k_g in range(4):
                    gx_ = 8796.0 + k_g * 2.4
                    gz_ = -3286.0 - k_g * 2.2
                    if code == "se_west_retail" and gx_ >= 8800.0:
                        continue
                    if code == "se_east_a7" and gx_ < 8800.0:
                        continue
                    if sc.is_asphalt(gx_, gz_):
                        continue
                    ggy = float(sample_road_or_ground_y_safe(sc.fsb, gx_, gz_))
                    _cyl_world(sc, gx_, gz_, ggy - 0.25, ggy + 2.35, 0.045, "GalvSteelDE", segs=6, cap_top=True)
                    _box_oriented(sc, gx_ + 1.05, gz_ - 0.95, 42.0 + 90.0, 1.6, 0.06, ggy + 2.25, ggy + 2.36, "IndTrimDark", uv_scale=1.0)
                    _box_oriented(sc, gx_ + 1.05, gz_ - 0.95, 42.0 + 90.0, 1.55, 0.025, ggy + 2.19, ggy + 2.25, "MastLampDE", uv_scale=1.0)
            except Exception as e:
                print(f"[KS-082] WARN plaza canopy rail failed: {e}")
    except Exception as e:
        print(f"[KS-082] WARN junction corner paving failed: {e}")

    zebras_added = 0
    zebra_specs = {
        "se_east_a7": [((9023.76, -2986.14), (9034.04, -2990.06), 3.0),
                       ((8809.56, -3113.60), (8819.44, -3118.40), 3.0)],
        "nw_north": [((8135.5, -2458.0), (8144.5, -2458.0), 3.0)],
        "se_west_retail": [((8635.5, -3164.0), (8644.5, -3164.0), 3.0)],
    }.get(code, [])
    for (p0, p1, wd) in zebra_specs:
        try:
            n_z = _add_zebra_rm(sc, p0, p1, width=wd)
            if n_z > 0:
                zebras_added += 1
                print(f"[KS-082] {code}: zebra crossing at ({p0[0]:.1f},{p0[1]:.1f}) boxes={n_z}")
        except Exception as e:
            print(f"[KS-082] WARN zebra failed: {e}")

    _make_colliders_disjoint(sc)
    verts = len(sc.mesh.verts)
    print(f"[KS-082] sub-block {code}: buildings={added}/{len(blds)}, detail_budget_left={int(budget[0])}, "
          f"trees={tree_added} {sp_counts}, lamps={lamps_added}, stvo={stvo_added}, furn={len(furn_pts)}, "
          f"shelter={shelter_placed}, stops_extra={stops_added}, hedges={hedges_done}, "
          f"parking={parking_count} (cars={cars_count}), trailers={trailers_added}, rigs={rigs_added}, "
          f"tractors={tractors_added}, containers={containers_added} (stacks={container_stacks_added}), "
          f"gatehouses={gatehouses_added}, carts={carts_added}, ev_islands={ev_islands_added}, ev={ev_added}, "
          f"signs={signs_added}, bikeracks={bike_racks_added}, benches={benches_added}, bollards={bollards_added}, masts={masts_added}, fences={fences_added}, "
          f"sidewalks={sw_added}, pylons={pylons_added}, mesh_verts={verts}")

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


def _collider_sat(a, b, eps=0.02):
    ca, sa = math.cos(math.radians(a["yawDeg"])), math.sin(math.radians(a["yawDeg"]))
    cb, sb = math.cos(math.radians(b["yawDeg"])), math.sin(math.radians(b["yawDeg"]))
    haul, hav = a["length"] * 0.5, a["width"] * 0.5
    hbul, hbv = b["length"] * 0.5, b["width"] * 0.5
    dx, dz = b["cx"] - a["cx"], b["cz"] - a["cz"]
    for ax, az in ((ca, sa), (-sa, ca), (cb, sb), (-sb, cb)):
        ra = haul * abs(ca * ax + sa * az) + hav * abs(-sa * ax + ca * az)
        rb = hbul * abs(cb * ax + sb * az) + hbv * abs(-sb * ax + cb * az)
        if abs(dx * ax + dz * az) >= ra + rb - eps:
            return False
    return True


def _collider_strip_decompose(box):
    fp = box.get("footprint_xz") or []
    if len(fp) < 3:
        return [box]
    best = None
    n = len(fp)
    for i in range(n):
        a = fp[i]
        b = fp[(i + 1) % n]
        ex, ez = b[0] - a[0], b[1] - a[1]
        L = math.hypot(ex, ez)
        if L < 1e-4:
            continue
        ux, uz = ex / L, ez / L
        vx, vz = -uz, ux
        pu = [q[0] * ux + q[1] * uz for q in fp]
        pv = [q[0] * vx + q[1] * vz for q in fp]
        area = (max(pu) - min(pu)) * (max(pv) - min(pv))
        if best is None or area < best[0]:
            best = (area, ux, uz, vx, vz, min(pu), max(pu), min(pv), max(pv))
    if best is None:
        return [box]
    _, ux, uz, vx, vz, pu0, pu1, pv0, pv1 = best
    if (pu1 - pu0) < (pv1 - pv0):
        ux, uz, vx, vz = vx, vz, -ux, -uz
        pu = [q[0] * ux + q[1] * uz for q in fp]
        pv = [q[0] * vx + q[1] * vz for q in fp]
        pu0, pu1, pv0, pv1 = min(pu), max(pu), min(pv), max(pv)
    span_u = pu1 - pu0
    if span_u < 1e-3:
        return [box]

    def clip_slab(pts, a, b):
        def clip_one(pl, keep_ge, val):
            out = []
            m = len(pl)
            for k in range(m):
                p = pl[k]
                q = pl[(k + 1) % m]
                pu_ = p[0] * ux + p[1] * uz
                qu_ = q[0] * ux + q[1] * uz
                pin = (pu_ >= val) if keep_ge else (pu_ <= val)
                qin = (qu_ >= val) if keep_ge else (qu_ <= val)
                if pin:
                    out.append(p)
                if pin != qin:
                    t = (val - pu_) / (qu_ - pu_)
                    out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            return out
        res = clip_one(list(pts), True, a)
        if len(res) < 3:
            return []
        res = clip_one(res, False, b)
        return res if len(res) >= 3 else []

    k = max(3, min(8, int(math.ceil(span_u / max(6.0, min(18.0, span_u / 3.0))))))
    yaw = math.degrees(math.atan2(uz, ux))
    out = []
    for i in range(k):
        a = pu0 + span_u * i / k
        b = pu0 + span_u * (i + 1) / k
        cp = clip_slab(fp, a, b)
        if len(cp) < 3:
            continue
        vs = [q[0] * vx + q[1] * vz for q in cp]
        v0, v1 = min(vs), max(vs)
        if v1 - v0 < 0.05:
            continue
        uc, vc = 0.5 * (a + b), 0.5 * (v0 + v1)
        cx = uc * ux + vc * vx
        cz = uc * uz + vc * vz
        nb = dict(box)
        nb.pop("footprint_xz", None)
        nb["cx"] = round(cx, 2)
        nb["cz"] = round(cz, 2)
        nb["length"] = round(b - a, 2)
        nb["width"] = round(v1 - v0, 2)
        nb["yawDeg"] = round(yaw, 2)
        c, s = abs(math.cos(math.radians(yaw))), abs(math.sin(math.radians(yaw)))
        rx = nb["length"] * 0.5 * c + nb["width"] * 0.5 * s
        rz = nb["length"] * 0.5 * s + nb["width"] * 0.5 * c
        nb["aabb"] = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
        out.append(nb)
    return out if out else [box]


def _make_colliders_disjoint(sc):
    """Decompose concave building OBBs into strip boxes and resolve overlaps -> 0 collider overlaps."""
    boxes = list(sc.collision_boxes)
    for b in boxes:
        if "yawDeg" not in b:
            b["yawDeg"] = float(b.get("yaw_deg", b.get("yaw", 0.0)) or 0.0)

    def tb(b):
        return dict(cx=b["cx"], cz=b["cz"], length=b["length"], width=b["width"], yawDeg=b["yawDeg"])

    def grid_ok(b):
        rad = math.radians(b["yawDeg"])
        ca, sa = math.cos(rad), math.sin(rad)
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = b["cx"] + su * b["length"] * ca - sv * b["width"] * sa
                wz = b["cz"] + su * b["length"] * sa + sv * b["width"] * ca
                if sc.is_asphalt(wx, wz):
                    return False
        return True

    props = [b for b in boxes if b.get("kind") != "building"]
    blds = [b for b in boxes if b.get("kind") == "building"]
    props.sort(key=lambda b: -(float(b["length"]) * float(b["width"])))
    accepted = []
    kept = 0
    for b in props:
        if not grid_ok(b):
            print(f"[KS-082] WARN collider drop prop {b['id']} (asphalt hit)")
            continue
        t = tb(b)
        if any(_collider_sat(t, at) for _, at in accepted):
            print(f"[KS-082] WARN collider drop overlapping prop {b['id']}")
            continue
        accepted.append((b, t))
        kept += 1

    def parea(b):
        fpp = b.get("footprint_xz") or []
        if len(fpp) < 3:
            return float(b.get("length", 0.0)) * float(b.get("width", 0.0))
        s = 0.0
        n = len(fpp)
        for i in range(n):
            x0, z0 = fpp[i]
            x1, z1 = fpp[(i + 1) % n]
            s += x0 * z1 - x1 * z0
        return abs(s) * 0.5

    blds.sort(key=lambda b: -parea(b))
    n_bld = 0
    for b in blds:
        fp = b.get("footprint_xz") or []
        for si, sb in enumerate(_collider_strip_decompose(b)):
            if not grid_ok(sb):
                continue
            t = tb(sb)
            if any(_collider_sat(t, at) for _, at in accepted):
                continue
            if len(_collider_strip_decompose(b)) > 1:
                sb["id"] = f"{b['id']}_s{si:02d}"
            accepted.append((sb, t))
            n_bld += 1
    out = [b for b, _ in accepted]
    sc.collision_boxes[:] = out
    print(f"[KS-082] colliders: {len(boxes)} -> {len(out)} (props={kept}, bld_strips={n_bld}), disjoint pass")


def _add_gatehouse(sc, gx, gz, yaw_deg, accent="IndAccentBlue"):
    """Compact 3.2 x 2.8 m yard gatehouse with flat roof overhang, glazing band, door & collider."""
    try:
        gy = float(footprint_min_ground_y(sc.fsb, gx, gz, footprint_r=2.0))
    except Exception:
        gy = float(sc.fsb.hgt_at(gx, gz))
    _box_oriented(sc, gx, gz, yaw_deg, 1.62, 1.42, gy - 0.28, gy + 0.28, "concrete_conc", uv_scale=1.0)
    _box_oriented(sc, gx, gz, yaw_deg, 1.50, 1.28, gy + 0.28, gy + 2.85, "HornbachGreyDE", uv_scale=0.6)
    _box_oriented(sc, gx, gz, yaw_deg, 1.72, 1.50, gy + 2.85, gy + 3.05, "IndTrimDark", uv_scale=1.0)
    # glazing band facing +u and +v (both front sides read from corridor)
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for sgn in (-1.0, 1.0):
        # window on +u / -u faces
        wx = gx + sgn * 1.515 * ca
        wz = gz + sgn * 1.515 * sa
        _box_oriented(sc, wx, wz, yaw_deg, 0.03, 0.92, gy + 1.25, gy + 2.30, "THA7WindowAtlasDE", uv_scale=0.6)
        _box_oriented(sc, wx, wz, yaw_deg, 0.05, 1.02, gy + 1.16, gy + 1.26, "IndTrimLight", uv_scale=1.0)
        # accent fascia strip + inward shutters
        wx2 = gx + sgn * 1.53 * ca
        wz2 = gz + sgn * 1.53 * sa
        _box_oriented(sc, wx2, wz2, yaw_deg, 0.02, 1.34, gy + 2.48, gy + 2.68, accent, uv_scale=1.0)
        for uo in (-0.78, 0.78):
            wx3 = gx + sgn * 1.52 * ca - uo * sa
            wz3 = gz + sgn * 1.52 * sa + uo * ca
            _box_oriented(sc, wx3, wz3, yaw_deg, 0.03, 0.12, gy + 0.28, gy + 2.48, "IndTrimDark", uv_scale=1.0)
    # red/white barrier boom arm on a steel pedestal beside gatehouse
    bx = gx + 2.55 * ca
    bz = gz + 2.55 * sa
    try:
        bgy = float(sc.fsb.hgt_at(bx, bz))
    except Exception:
        bgy = gy
    arm_a = math.radians(yaw_deg + 25.0)
    aca, asa = math.cos(arm_a), math.sin(arm_a)
    arm_ok = not sc.is_asphalt(bx, bz)
    for uo in (-2.3, -1.2, 0.0, 1.2, 2.3):
        if sc.is_asphalt(bx + uo * aca, bz + uo * asa):
            arm_ok = False
            break
    if arm_ok:
        _box_oriented(sc, bx, bz, yaw_deg + 25.0, 0.12, 0.12, bgy - 0.25, bgy + 1.12, "GalvSteelDE", uv_scale=1.0)
        _box_oriented(sc, bx, bz, yaw_deg + 25.0, 2.30, 0.055, bgy + 0.98, bgy + 1.08, "IndAccentRed", uv_scale=1.0)
        for uo in (-1.4, -0.4, 0.6):
            pxw = bx + uo * aca
            pzw = bz + uo * asa
            _box_oriented(sc, pxw, pzw, yaw_deg + 25.0, 0.34, 0.058, bgy + 0.975, bgy + 1.085, "WhiteFrameDE", uv_scale=1.0)
    sc.register_collision_box(
        f"{sc.name}_gatehouse_{len(sc.collision_boxes) + 1:02d}", "structure",
        gx, gz, 3.2, 2.8, float(yaw_deg), gy, 3.05,
    )
    return True


def _add_cart_shelter(sc, cx, cz, yaw_deg, accent="IndAccentYellow", brand_sign_key=None):
    """Cart-return corral: steel frame posts, flat roof, partial glazing, accent fascia,
    lean nested shopping trolleys (single undercarriage + wire basket + handle + child seat) and
    optional illuminated brand fascia sign (double-sided quad)."""
    try:
        gy = float(footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=2.4))
    except Exception:
        gy = float(sc.fsb.hgt_at(cx, cz))
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for su in (-1.55, 0.0, 1.55):
        for sv in (-1.15, 1.15):
            px = cx + su * ca - sv * sa
            pz = cz + su * sa + sv * ca
            _box_oriented(sc, px, pz, yaw_deg, 0.055, 0.055, gy - 0.30, gy + 2.42, "GalvSteelDE", uv_scale=1.0)
    _box_oriented(sc, cx, cz, yaw_deg, 1.78, 1.36, gy + 2.42, gy + 2.54, "IndTrimLight", uv_scale=1.0)
    _box_oriented(sc, cx, cz, yaw_deg, 1.80, 1.38, gy + 2.54, gy + 2.66, accent, uv_scale=1.0)
    # back + side half-glass panels
    _box_oriented(sc, cx - (-1.15) * sa, cz + (-1.15) * ca, yaw_deg, 1.50, 0.025, gy + 0.95, gy + 2.40, "THA7WindowAtlasDE", uv_scale=0.6)
    for su in (-1.58, 1.58):
        px = cx + su * ca
        pz = cz + su * sa
        _box_oriented(sc, px, pz, yaw_deg, 0.025, 1.02, gy + 0.95, gy + 2.40, "THA7WindowAtlasDE", uv_scale=0.6)
    # low side rails
    _box_oriented(sc, cx, cz, yaw_deg, 1.55, 0.035, gy + 0.30, gy + 0.38, "GalvSteelDE", uv_scale=1.0)
    # nested shopping trolleys: 4 compact colored trolley stacks under shelter (lean 3 boxes each)
    for k, (su, col) in enumerate(((-1.08, "IndAccentBlue"), (-0.36, "WhiteFrameDE"), (0.36, "IndAccentRed"),
                                   (1.08, accent))):
        px = cx + su * ca
        pz = cz + su * sa
        _box_oriented(sc, px, pz, yaw_deg, 0.30, 0.44, gy + 0.34, gy + 0.76, "GalvSteelDE", uv_scale=1.0)
        _box_oriented(sc, px, pz, yaw_deg, 0.32, 0.46, gy + 0.76, gy + 0.90, col, uv_scale=1.0)
        _box_oriented(sc, px, pz, yaw_deg, 0.03, 0.42, gy + 0.90, gy + 1.20, "GalvSteelDE", uv_scale=1.0)
        for wv in (-0.36, 0.36):
            wx = px - wv * sa
            wz = pz + wv * ca
            _box_oriented(sc, wx, wz, yaw_deg, 0.24, 0.05, gy, gy + 0.16, "CarTireDE", uv_scale=1.0)
    # brand header sign on front roof fascia (both faces)
    if brand_sign_key:
        for sgn in (1.0, -1.0):
            sx = cx + sgn * 1.43 * sa
            sz = cz - sgn * 1.43 * ca
            fx, fz = sgn * sa, -sgn * ca
            _sign_quad(sc, sx, gy + 2.60, sz, fx, fz, 2.50, 0.46, brand_sign_key)
    sc.register_collision_box(
        f"{sc.name}_carts_{len(sc.collision_boxes) + 1:02d}", "structure",
        cx, cz, 3.5, 2.6, float(yaw_deg), gy, 2.66,
    )
    return True


def _add_iso_container(sc, cx, cz, yaw_deg, tier=1, col_idx=0):
    """20 ft ribbed ISO shipping container stack (6.06 x 2.44 x 2.59 m per tier) — budget-lean:
    inset core box + top/bottom frame rails + V-folded corrugation ribs (2 quads/rib) + lock-bar doors."""
    cols = ("IndAccentBlue", "IndAccentRed", "IndAccentOrange", "IndAccentGreen", "IndAccentYellow")
    try:
        gy = float(footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=3.2))
    except Exception:
        gy = float(sc.fsb.hgt_at(cx, cz))
    h = 2.59
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    ux, uz = ca, sa
    vx, vz = -sa, ca

    def P(lu, y, lv):
        return (cx + ux * lu + vx * lv, y, cz + uz * lu + vz * lv)

    for t_i in range(tier):
        y0 = gy + t_i * h
        y1 = y0 + h
        c = cols[(col_idx + t_i * 2) % len(cols)]
        # inset corrugated core box + protruding top/bottom steel frame rails
        _box_oriented(sc, cx, cz, yaw_deg, 2.97, 1.13, y0 + 0.10, y1 - 0.10, c, uv_scale=1.5)
        _box_oriented(sc, cx, cz, yaw_deg, 3.03, 1.22, y0, y0 + 0.11, "IndTrimDark", uv_scale=1.0)
        _box_oriented(sc, cx, cz, yaw_deg, 3.03, 1.22, y1 - 0.11, y1, "IndTrimDark", uv_scale=1.0)
        # 4 V-folded corrugation ribs per long side (real relief, 2 quads each)
        yr0, yr1 = y0 + 0.18, y1 - 0.18
        for sgn in (-1.0, 1.0):
            out_w = (vx * sgn, 0.0, vz * sgn)
            for rib_u in (-2.15, 0.0, 2.15):
                v_ridge = sgn * 1.245
                v_valley = sgn * 1.135
                p0 = P(rib_u - 0.17, yr0, v_valley)
                p1 = P(rib_u - 0.17, yr1, v_valley)
                p2 = P(rib_u, yr1, v_ridge)
                p3 = P(rib_u, yr0, v_ridge)
                _quad_world(sc, p0, p1, p2, p3, c, outward_w=out_w, uv_scale=0.8)
                q0 = P(rib_u, yr0, v_ridge)
                q1 = P(rib_u, yr1, v_ridge)
                q2 = P(rib_u + 0.17, yr1, v_valley)
                q3 = P(rib_u + 0.17, yr0, v_valley)
                _quad_world(sc, q0, q1, q2, q3, c, outward_w=out_w, uv_scale=0.8)
        # twin end-door leaves + dark vertical lock bars on the -u end
        end_u = -3.025
        d0 = P(end_u, y0 + 0.14, -1.08)
        d1 = P(end_u, y0 + 0.14, 1.08)
        d2 = P(end_u, y1 - 0.14, 1.08)
        d3 = P(end_u, y1 - 0.14, -1.08)
        _quad_world(sc, d0, d1, d2, d3, "IndTrimLight", outward_w=(-ux, 0.0, -uz), uv_scale=1.0)
        for bar_v in (-0.58, -0.20, 0.20, 0.58):
            b0 = P(end_u - 0.012, y0 + 0.20, bar_v - 0.045)
            b1 = P(end_u - 0.012, y0 + 0.20, bar_v + 0.045)
            b2 = P(end_u - 0.012, y1 - 0.20, bar_v + 0.045)
            b3 = P(end_u - 0.012, y1 - 0.20, bar_v - 0.045)
            _quad_world(sc, b0, b1, b2, b3, "IndTrimDark", outward_w=(-ux, 0.0, -uz), uv_scale=0.8)
    sc.register_collision_box(
        f"{sc.name}_container_{len(sc.collision_boxes) + 1:02d}", "container",
        cx, cz, 6.08, 2.44, float(yaw_deg), gy, h * max(1, tier),
    )
    return True


def _add_tractor_unit(sc, cx, cz, yaw_deg, paint_mat="IndAccentRed", gy_override=None, collider=True,
                      fifth_ue=-1.95):
    """Sculpted European cab-over semi-truck tractor unit (~5.35 x 2.5 x 3.26 m):
    cab-over nose with grille/headlights/sun visor, roof deflector, cab side glass, door mirrors,
    twin chrome exhaust stacks, aerodynamic side fairings, diesel tanks, twin rear bogie wheels,
    rear fifth-wheel coupling plate at local u=fifth_ue (coupled under trailer kingpin when in a rig)."""
    if gy_override is not None:
        gy = float(gy_override)
    else:
        try:
            gy = float(footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=3.0))
        except Exception:
            gy = float(sc.fsb.hgt_at(cx, cz))
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    ux, uz = ca, sa
    vx, vz = -sa, ca
    # chassis rails + fifth wheel coupling plate
    _box_oriented(sc, cx, cz, yaw_deg, 2.66, 0.92, gy + 0.56, gy + 0.86, "TrailerDarkDE", uv_scale=1.0)
    _box_oriented(sc, cx + fifth_ue * ux, cz + fifth_ue * uz, yaw_deg, 0.66, 0.60, gy + 0.86, gy + 1.02, "IndTrimDark", uv_scale=1.0)
    _cyl_world(sc, cx + fifth_ue * ux, cz + fifth_ue * uz, gy + 1.00, gy + 1.08, 0.12, "GalvSteelDE", segs=6, cap_top=True)
    # cab-over: engine tunnel, forward cab + windshield slope, high roof sleeper
    _box_oriented(sc, cx + 1.55 * ux, cz + 1.55 * uz, yaw_deg, 0.82, 1.20, gy + 0.56, gy + 2.02, paint_mat, uv_scale=1.0)
    _box_oriented(sc, cx + 0.55 * ux, cz + 0.55 * uz, yaw_deg, 0.98, 1.22, gy + 0.56, gy + 2.95, paint_mat, uv_scale=1.0)
    _box_oriented(sc, cx - 1.35 * ux, cz - 1.35 * uz, yaw_deg, 0.92, 1.18, gy + 0.60, gy + 3.02, paint_mat, uv_scale=1.0)
    # roof air deflector + cab sun visor
    _box_oriented(sc, cx - 1.25 * ux, cz - 1.25 * uz, yaw_deg, 0.55, 1.08, gy + 3.02, gy + 3.26, "WhiteFrameDE", uv_scale=1.0)
    # amber roof beacon light bar (front edge of roof, visible from distance) + twin chrome air horns
    _box_oriented(sc, cx + 1.05 * ux, cz + 1.05 * uz, yaw_deg, 0.10, 0.52, gy + 2.96, gy + 3.14, "IndAccentOrange", uv_scale=1.0)
    _box_oriented(sc, cx + 1.05 * ux, cz + 1.05 * uz, yaw_deg, 0.105, 0.36, gy + 3.04, gy + 3.17, "MastLampDE", uv_scale=1.0)
    for sgn in (-0.34, 0.34):
        _cyl_world(sc, cx + 0.78 * ux + sgn * vx, cz + 0.78 * uz + sgn * vz,
                   gy + 3.00, gy + 3.32, 0.055, "GalvSteelDE", segs=6, cap_top=True)
    _box_oriented(sc, cx + 1.50 * ux, cz + 1.50 * uz, yaw_deg, 0.10, 1.16, gy + 2.74, gy + 2.86, "IndTrimDark", uv_scale=1.0)
    # windshield + side cab glass + sleeper side window
    _box_oriented(sc, cx + 1.45 * ux, cz + 1.45 * uz, yaw_deg, 0.03, 1.08, gy + 1.62, gy + 2.68, "THA7WindowAtlasDE", uv_scale=0.8)
    for sgn in (-1.0, 1.0):
        sx = cx + 0.55 * ux + sgn * 1.235 * vx
        sz = cz + 0.55 * uz + sgn * 1.235 * vz
        _box_oriented(sc, sx, sz, yaw_deg, 0.55, 0.03, gy + 1.72, gy + 2.66, "THA7WindowAtlasDE", uv_scale=0.8)
        # door mirrors on forward arms
        mx_ = cx + 1.28 * ux + sgn * 1.44 * vx
        mz_ = cz + 1.28 * uz + sgn * 1.44 * vz
        _box_oriented(sc, mx_, mz_, yaw_deg, 0.055, 0.11, gy + 1.86, gy + 2.36, "IndTrimDark", uv_scale=1.0)
        _box_oriented(sc, cx + 1.28 * ux + sgn * 1.29 * vx, cz + 1.28 * uz + sgn * 1.29 * vz, yaw_deg,
                      0.035, 0.07, gy + 2.18, gy + 2.24, "IndTrimDark", uv_scale=1.0)
        # chrome twin exhaust stack behind cab (left & right)
        _cyl_world(sc, cx - 0.98 * ux + sgn * 1.12 * vx, cz - 0.98 * uz + sgn * 1.12 * vz,
                   gy + 0.95, gy + 3.10, 0.065, "GalvSteelDE", segs=6, cap_top=True)
        # aerodynamic side fairing skirt between axles
        _box_oriented(sc, cx - 0.55 * ux + sgn * 1.16 * vx, cz - 0.55 * uz + sgn * 1.16 * vz, yaw_deg,
                      0.85, 0.035, gy + 0.62, gy + 1.32, paint_mat, uv_scale=1.0)
    # chrome grille + dark bumper + headlights + amber roof marker bar
    _box_oriented(sc, cx + 2.38 * ux, cz + 2.38 * uz, yaw_deg, 0.05, 0.92, gy + 1.08, gy + 1.86, "IndTrimDark", uv_scale=1.0)
    _box_oriented(sc, cx + 2.38 * ux, cz + 2.38 * uz, yaw_deg, 0.09, 1.16, gy + 0.56, gy + 0.94, "IndTrimDark", uv_scale=1.0)
    for sgn in (-0.80, 0.80):
        px = cx + 2.44 * ux + sgn * vx
        pz = cz + 2.44 * uz + sgn * vz
        _box_oriented(sc, px, pz, yaw_deg, 0.04, 0.24, gy + 0.96, gy + 1.20, "MastLampDE", uv_scale=1.0)
    # diesel tanks with straps + rear mudguards
    for sgn in (-1.0, 1.0):
        tx_ = cx - 0.15 * ux + sgn * 1.06 * vx
        tz_ = cz - 0.15 * uz + sgn * 1.06 * vz
        _box_oriented(sc, tx_, tz_, yaw_deg, 0.72, 0.30, gy + 0.60, gy + 1.12, "GalvSteelDE", uv_scale=1.0)
        _box_oriented(sc, tx_, tz_, yaw_deg, 0.05, 0.32, gy + 0.58, gy + 1.14, "IndTrimDark", uv_scale=1.0)
    # 3 axles (front steer + twin rear bogie), twin tyres
    for wu in (1.72, -1.45, -2.35):
        for sgn in (-1.0, 1.0):
            px = cx + wu * ux + sgn * 0.98 * vx
            pz = cz + wu * uz + sgn * 0.98 * vz
            _cyl_world(sc, px, pz, gy - 0.02, gy + 0.98, 0.50, "CarTireDE", segs=8, cap_top=True)
            _cyl_world(sc, px + sgn * 0.06 * vx, pz + sgn * 0.06 * vz, gy + 0.56, gy + 1.0, 0.50, "CarTireDE", segs=8, cap_top=True)
    # mudguards over rear bogie
    for sgn in (-1.0, 1.0):
        px = cx - 1.90 * ux + sgn * 1.08 * vx
        pz = cz - 1.90 * uz + sgn * 1.08 * vz
        _box_oriented(sc, px, pz, yaw_deg, 1.35, 0.24, gy + 1.02, gy + 1.12, "IndTrimDark", uv_scale=1.0)
    if collider:
        sc.register_collision_box(
            f"{sc.name}_tractor_{len(sc.collision_boxes) + 1:02d}", "tractor",
            cx, cz, 5.4, 2.5, float(yaw_deg), gy, 3.26,
        )
    return gy


def _add_semi_rig(sc, cx, cz, yaw_deg, paint_mat="IndAccentRed", livery_key=None):
    """Hitched tractor + semi-trailer rig centred on the combined 16.1 m bounding box.
    Trailer centre at local u=-1.785 (front kingpin at +5.40 -> +3.615 from rig centre),
    tractor centre at local u=+5.615 (fifth wheel at +3.665 -> 0.05 m kingpin gap over the
    trailer kingpin plate, retracted landing legs, 0.45 m gap behind cab back wall)."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    ys = []
    for su in (-7.4, -5.2, -2.6, 0.0, 2.6, 5.2, 7.8):
        for sv in (-0.95, 0.0, 0.95):
            ys.append(float(sample_road_or_ground_y_safe(sc.fsb, cx + ux * su + vx * sv, cz + uz * su + vz * sv)))
    gy = min(ys) - 0.02
    tcx, tcz = cx - 1.785 * ux, cz - 1.785 * uz
    pcx, pcz = cx + 5.615 * ux, cz + 5.615 * uz
    _add_semi_trailer(sc, tcx, tcz, yaw_deg, hitched=True, collider=False, gy_override=gy, livery_key=livery_key)
    _add_tractor_unit(sc, pcx, pcz, yaw_deg, paint_mat=paint_mat, gy_override=gy, collider=False)
    sc.register_collision_box(
        f"{sc.name}_rig_{len(sc.collision_boxes) + 1:02d}", "rig",
        cx, cz, 16.10, 2.55, float(yaw_deg), gy, 4.11,
    )
    return gy


# ---------------------------------------------------------------------------
# Cycle 4 helpers: lean cars/furniture/hedges, wide atria, props, colliders
# ---------------------------------------------------------------------------

def _tri_world_uv(sc, p0, p1, p2, mat, uvs, outward_w):
    a, b, c = sc.to_local(*p0), sc.to_local(*p1), sc.to_local(*p2)
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    ow = (outward_w[0], -outward_w[2], outward_w[1])
    if fn[0] * ow[0] + fn[1] * ow[1] + fn[2] * ow[2] < 0.0:
        b, c = c, b
        uvs = [uvs[0], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in (a, b, c)]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _facebox(sc, cx, cz, fx, fz, half_w, half_d, y0, y1, mat, uv_scale=0.8):
    """Oriented box whose local u axis runs along the face-right vector (fz, -fx)."""
    yaw_r = math.degrees(math.atan2(-fx, fz))
    _box_oriented(sc, cx, cz, yaw_r, half_w, half_d, y0, y1, mat, uv_scale=uv_scale)


def _sign_plane_quad(sc, cx, yc, cz, fx, fz, w, h, mat, back=False):
    """Textured sign plane facing (fx, fz) (or the opposite side when back=True)."""
    if back:
        fx, fz = -fx, -fz
    rx, rz = fz, -fx
    p_bl = (cx - rx * w * 0.5, yc - h * 0.5, cz - rz * w * 0.5)
    p_br = (cx + rx * w * 0.5, yc - h * 0.5, cz + rz * w * 0.5)
    p_tr = (cx + rx * w * 0.5, yc + h * 0.5, cz + rz * w * 0.5)
    p_tl = (cx - rx * w * 0.5, yc + h * 0.5, cz - rz * w * 0.5)
    _quad_world_uv(sc, p_bl, p_br, p_tr, p_tl, mat, outward_w=(fx, 0.0, fz), uv_rect=(0.0, 0.0, 1.0, 1.0))


def _disc_world_plane(sc, cx, yc, cz, fx, fz, R, mat, segs=10):
    """Double-sided circular sign disc in a vertical plane facing (+/-fx, +/-fz)."""
    rx, rz = fz, -fx
    for sgn in (1.0, -1.0):
        orx, orz = rx * sgn, rz * sgn
        nrm = (fx * sgn, 0.0, fz * sgn)
        pts = [(cx, yc, cz)]
        uvs = [(0.5, 0.5)]
        for k in range(segs):
            a = math.tau * k / segs
            pts.append((cx + orx * math.cos(a) * R, yc + math.sin(a) * R, cz + orz * math.cos(a) * R))
            uvs.append((0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)))
        loc = [sc.to_local(*p) for p in pts]
        idxs = [sc.mesh.add_vert(*q) for q in loc]
        for k in range(segs):
            kn = (k + 1) % segs
            tri = [idxs[0], idxs[k + 1], idxs[kn + 1]]
            uv3 = [uvs[0], uvs[k + 1], uvs[kn + 1]]
            a_, b_, c_ = loc[0], loc[k + 1], loc[kn + 1]
            e1 = (b_[0] - a_[0], b_[1] - a_[1], b_[2] - a_[2])
            e2 = (c_[0] - a_[0], c_[1] - a_[1], c_[2] - a_[2])
            fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            ow = (nrm[0], -nrm[2], nrm[1])
            if fn[0] * ow[0] + fn[1] * ow[1] + fn[2] * ow[2] < 0.0:
                tri = [idxs[0], idxs[kn + 1], idxs[k + 1]]
                uv3 = [uvs[0], uvs[kn + 1], uvs[k + 1]]
            sc.mesh.add_face(tri, mat, uvs=uv3, smooth=False)


def _face_diag(sc, fr, ua, ya, ub, yb, thick, d, mat):
    nx, nz = float(fr["nx"]), float(fr["nz"])
    du, dy = ub - ua, yb - ya
    L = math.hypot(du, dy)
    if L < 0.2:
        return
    nu, ny = -dy / L * thick * 0.5, du / L * thick * 0.5
    p0 = _face_pt(fr, ua + nu, ya + ny, d)
    p1 = _face_pt(fr, ua - nu, ya - ny, d)
    p2 = _face_pt(fr, ub - nu, yb - ny, d)
    p3 = _face_pt(fr, ub + nu, yb + ny, d)
    _quad_world(sc, p0, p1, p2, p3, mat, outward_w=(nx, 0.0, nz), uv_scale=0.5)


def _add_approach_pad(sc, fr, uc, pw, depth, inner_mat="granite_de"):
    """Ground-hugging granite entrance pad with dark border strip in front of a street portal."""
    u0 = uc - pw * 0.5
    layers = (
        ("plinth_dark_de", 0.018, 0.24, 0.34, depth),
        (inner_mat, 0.034, 0.0, 0.58, depth - 0.24),
    )
    emitted = 0
    for (mat, lift, pad_u, d0, d1) in layers:
        if d1 - d0 < 0.6:
            continue
        pu0 = u0 - pad_u
        pu1 = u0 + pw + pad_u
        nu = max(4, int(math.ceil((pu1 - pu0) / 2.0)))
        nd = max(2, int(math.ceil((d1 - d0) / 1.0)))
        grid = []
        ok = True
        for iu in range(nu + 1):
            row = []
            u = pu0 + (pu1 - pu0) * iu / nu
            for idp in range(nd + 1):
                d = d0 + (d1 - d0) * idp / nd
                p = _face_pt(fr, u, 0.0, d)
                if sc.is_asphalt(p[0], p[2]):
                    ok = False
                    break
                y = float(sample_road_or_ground_y_safe(sc.fsb, p[0], p[2])) + lift
                row.append((p[0], y, p[2]))
            if not ok:
                break
            grid.append(row)
        if not ok:
            continue
        for iu in range(nu):
            for idp in range(nd):
                a = grid[iu][idp]
                b = grid[iu + 1][idp]
                c = grid[iu + 1][idp + 1]
                d = grid[iu][idp + 1]
                _quad_world(sc, a, b, c, d, mat, force_up=True, uv_scale=0.7)
        emitted += 1
    return emitted >= 1


def _add_portal_v2(sc, bh, fr, uc, cfg, accent, sign_mat=None, gmin=0.0):
    """Cycle 4 glazed entrance portal: 14-18 m double-height steel space-frame atrium on Hornbach/POCO
    or street-facing corner portal with granite approach pad on DEKRA/Ibis."""
    L = float(fr["L"])
    yb = float(fr["y_base"])
    yt = float(fr["y_top"])
    pw = min(float(cfg["pw"]), max(4.0, L - 1.8))
    depth = float(cfg.get("depth", 4.0))
    big = bool(cfg.get("big"))
    nx, nz = float(fr["nx"]), float(fr["nz"])
    ux_f, uz_f = float(fr["ux"]), float(fr["uz"])
    fa_yaw = math.degrees(math.atan2(uz_f, ux_f))
    u0, u1 = uc - pw * 0.5, uc + pw * 0.5
    gys = []
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        for dd in (0.6, min(depth, 2.4)):
            p = _face_pt(fr, u0 + pw * t, 0.0, dd)
            try:
                gys.append(float(sc.fsb.hgt_at(p[0], p[2])))
            except Exception:
                pass
    gy = max(gys) if gys else gmin
    gy = max(gy, gmin)
    y0 = gy + 0.20
    if big:
        ph = max(4.6, min(6.4, yt - y0 - 2.45))
    else:
        ph = min(4.4, max(3.2, yt - yb - 1.9))
    y1 = min(yt - 0.60, y0 + ph)
    if y1 - y0 < 2.4:
        return False
    bay_w = 2.35 if big else 1.75
    nb = max(3, int(round(pw / bay_w)))
    bay = pw / float(nb)
    frame_mat = "IndTrimDark"
    # 1) Glazing tiers with transoms + space-frame X bracing on upper clerestory zone
    if big:
        ym = y0 + (y1 - y0) * 0.60
        _emit_face_front(sc, fr, u0, u1, y0, ym - 0.09, 0.07, "THA7WindowAtlasDE", uv_scale=0.42)
        _emit_face_front(sc, fr, u0, u1, ym + 0.11, y1, 0.07, "THA7WindowAtlasDE", uv_scale=0.42)
        _emit_face_front(sc, fr, u0 - 0.06, u1 + 0.06, ym - 0.09, ym + 0.11, 0.17, accent, uv_scale=0.5)
        for k in range(nb):
            ua_ = u0 + bay * k + 0.14
            ub_ = u0 + bay * (k + 1) - 0.14
            _face_diag(sc, fr, ua_, ym + 0.24, ub_, y1 - 0.16, 0.09, 0.16, "IndTrimLight")
            _face_diag(sc, fr, ua_, y1 - 0.16, ub_, ym + 0.24, 0.08, 0.14, "IndTrimLight")
        _emit_face_front(sc, fr, u0 - 0.06, u1 + 0.06, y1 - 0.05, y1 + 0.12, 0.17, frame_mat, uv_scale=0.5)
        _emit_face_front(sc, fr, u0 - 0.06, u1 + 0.06, y0 - 0.10, y0 + 0.06, 0.17, frame_mat, uv_scale=0.5)
    else:
        ym = y0 + (y1 - y0) * 0.68
        _emit_face_front(sc, fr, u0, u1, y0, ym - 0.08, 0.07, "THA7WindowAtlasDE", uv_scale=0.45)
        _emit_face_front(sc, fr, u0, u1, ym + 0.10, y1, 0.07, "THA7WindowAtlasDE", uv_scale=0.45)
        _emit_face_front(sc, fr, u0 - 0.05, u1 + 0.05, ym - 0.08, ym + 0.10, 0.16, accent, uv_scale=0.5)
        _emit_face_front(sc, fr, u0 - 0.05, u1 + 0.05, y1 - 0.02, y1 + 0.10, 0.16, frame_mat, uv_scale=0.5)
    # 2) 3D steel mullions
    for k in range(nb + 1):
        uu = max(0.2, min(L - 0.2, u0 + bay * k))
        pt = _face_pt(fr, uu, 0.0, 0.15)
        _box_oriented(sc, pt[0], pt[2], fa_yaw, 0.085, 0.11, y0, y1 + (0.08 if big else 0.04), "IndTrimDark", uv_scale=0.6)
    # 3) Kick plate, accent pilasters and sliding entrance doors
    _emit_face_front(sc, fr, u0 - 0.10, u1 + 0.10, y0 - 0.22, y0, 0.17, "IndTrimDark", uv_scale=0.5)
    for sgn in (-1.0, 1.0):
        u = uc + sgn * (pw * 0.5 + 0.32)
        pta = _face_pt(fr, u, 0.0, 0.32)
        _box_oriented(sc, pta[0], pta[2], fa_yaw, 0.28, 0.18, gy - 0.18, y1 + 0.46, accent, uv_scale=0.7)
    nd = 2 if big else 1
    dw_tot = min(pw * 0.26, 3.0 * nd)
    dw_l = dw_tot / nd
    for k in range(nd):
        u_lf = uc + (k - (nd - 1) * 0.5) * dw_l
        _emit_face_front(sc, fr, u_lf - dw_l * 0.46, u_lf + dw_l * 0.46, y0 + 0.04, y0 + 2.52, 0.15, "DarkMetalFrameDE")
        _emit_face_front(sc, fr, u_lf - dw_l * 0.38, u_lf + dw_l * 0.38, y0 + 0.16, y0 + 2.40, 0.185, "THA7WindowAtlasDE", uv_scale=0.9)
    # 4) Deep projecting canopy with accent fascia + light edge strip + steel posts
    yc = y1 + 0.26
    can_ok = False
    proj = min(depth, 5.8 if big else 4.2)
    if yc + 0.32 < yt + (1.6 if big else -0.2):
        if big or not _portal_over_asphalt(sc, fr, uc, pw, proj):
            can_ok = True
            cu_c = _face_pt(fr, uc, 0.0, 0.02 + proj * 0.5)
            chx = pw * 0.5 + (0.75 if big else 0.45)
            _box_oriented(sc, cu_c[0], cu_c[2], fa_yaw, chx, proj * 0.5, yc, yc + 0.26, accent, uv_scale=0.7)
            fe = _face_pt(fr, uc, 0.0, proj + 0.03)
            _box_oriented(sc, fe[0], fe[2], fa_yaw, chx + 0.03, 0.07, yc - 0.03, yc + 0.30, "IndTrimLight", uv_scale=0.7)
            # steel canopy posts (grounded, buried -0.35)
            if big:
                post_us = [uc - (pw * 0.5 - 0.55), uc, uc + (pw * 0.5 - 0.55)]
            else:
                post_us = [uc - (pw * 0.5 - 0.50), uc + (pw * 0.5 - 0.50)]
            for up in post_us:
                pp = _face_pt(fr, up, 0.0, proj - 0.34)
                if sc.is_asphalt(pp[0], pp[2]):
                    continue
                try:
                    pgy = float(sc.fsb.hgt_at(pp[0], pp[2]))
                except Exception:
                    pgy = gy + 0.02
                _cyl_world(sc, pp[0], pp[2], pgy - 0.35, yc + 0.04, 0.12 if big else 0.085, "GalvSteelDE", segs=8, cap_top=True)
    # 5) Brand signage: fascia board on canopy front (big atria) or wall sign (small portals)
    if sign_mat:
        if big and can_ok:
            sw = min(pw * 0.90, 13.8)
            sh = 1.74 if pw >= 16.0 else 1.50
            sy = yc + 0.14
            fc = _face_pt(fr, uc, 0.0, proj + 0.09)
            _box_oriented(sc, fc[0], fc[2], fa_yaw, sw * 0.5 + 0.16, 0.10, sy - sh * 0.5 - 0.14, sy + sh * 0.5 + 0.14, "IndTrimDark", uv_scale=0.5)
            pf = _face_pt(fr, uc, 0.0, proj + 0.21)
            _sign_quad(sc, pf[0], sy, pf[2], nx, nz, sw, sh, sign_mat)
            # canopy-end illuminated logo returns (both ends, facing along facade)
            ret_w, ret_h = min(proj * 0.86, 3.1), min(sh * 1.12, 1.85)
            for sgn_u in (-1.0, 1.0):
                pe = _face_pt(fr, uc + sgn_u * (chx + 0.055), 0.0, 0.02 + proj * 0.5)
                _sign_quad(sc, pe[0], yc + 0.42, pe[2], ux_f * sgn_u, uz_f * sgn_u, ret_w, ret_h, sign_mat)
        elif not big:
            sw = min(pw * 0.88, 8.8)
            sh = min(2.0, max(1.25, sw / 5.0))
            sy = min(yt - 0.38 - sh * 0.5, yc + 0.42 + sh * 0.5)
            if sy - sh * 0.5 > yc + 0.05:
                _emit_sign(sc, fr, uc, sy, sw, sh, sign_mat, d=0.32)
    # 6) Projecting lit brand cube perched on the canopy roof (big atria)
    if big and sign_mat and can_ok:
        cw, cd, chh = 4.9, 2.5, 1.95
        cy0 = yc + 0.26
        ccz = _face_pt(fr, uc, 0.0, 0.55 + cd * 0.5)
        _box_oriented(sc, ccz[0], ccz[2], fa_yaw, cw * 0.5, cd * 0.5, cy0, cy0 + chh, accent, uv_scale=0.6)
        cyc = cy0 + chh * 0.5
        pf2 = _face_pt(fr, uc, 0.0, 0.55 + cd + 0.02)
        _sign_quad(sc, pf2[0], cyc, pf2[2], nx, nz, cw * 0.90, chh * 0.76, sign_mat)
        for sgn in (-1.0, 1.0):
            ps = _face_pt(fr, uc + sgn * (cw * 0.5 + 0.02), 0.0, 0.55 + cd * 0.5)
            _sign_quad(sc, ps[0], cyc, ps[2], ux_f * sgn, uz_f * sgn, cd * 0.86, chh * 0.76, sign_mat)
    # 6b) Projecting vertical illuminated brand blade signs flanking the big atria
    if big:
        blade_key = None
        try:
            btext, bbg = cfg.get("blade", ("EINGANG", (20, 30, 46)))
            blade_key = sc.mat_bank.make_shop_sign_tex(btext, bg_rgb=bbg, fg_rgb=(255, 255, 255))
        except Exception:
            blade_key = None
        box_yaw = math.degrees(math.atan2(uz_f, ux_f))
        for sgn in (-1.0, 1.0):
            ub = uc + sgn * (pw * 0.5 + 1.35)
            if ub < 0.9 or ub > L - 0.9:
                continue
            d_b0, d_b1 = 0.18, 1.62
            yb0 = y0 + 1.05
            yb1 = min(yt - 0.45, yb0 + 1.85)
            if yb1 - yb0 < 1.2:
                continue
            pt0 = _face_pt(fr, ub, 0.0, d_b0)
            pt1 = _face_pt(fr, ub, 0.0, d_b1)
            bx_c = 0.5 * (pt0[0] + pt1[0])
            bz_c = 0.5 * (pt0[2] + pt1[2])
            _box_oriented(sc, bx_c, bz_c, box_yaw, 0.095, (d_b1 - d_b0) * 0.5, yb0, yb1, accent, uv_scale=0.6)
            for face_sgn in (-1.0, 1.0):
                qx = bx_c + ux_f * face_sgn * 0.102
                qz = bz_c + uz_f * face_sgn * 0.102
                if blade_key:
                    _sign_quad(sc, qx, 0.5 * (yb0 + yb1), qz, ux_f * face_sgn, uz_f * face_sgn, 1.24, 1.46, blade_key)
            # slim MastLampDE halo light strip under blade cabinet + support bracket to facade
            _box_oriented(sc, bx_c, bz_c, box_yaw, 0.104, (d_b1 - d_b0) * 0.5 - 0.08, yb0 - 0.11, yb0 - 0.055,
                          "MastLampDE", uv_scale=1.0)
            br_n = _face_pt(fr, ub, 0.0, 0.03)
            _box_oriented(sc, 0.5 * (pt0[0] + br_n[0]), 0.5 * (pt0[2] + br_n[2]), box_yaw,
                          0.045, (d_b0 + 0.03) * 0.5, yb0 + 0.30, yb0 + 0.46, "GalvSteelDE", uv_scale=1.0)
    # 6c) Secondary glazed lobby canopy over a side entrance door (big atria only)
    if big:
        try:
            box_yaw_b = math.degrees(math.atan2(uz_f, ux_f))
            for side_sgn in (-1.0, 1.0):
                u_side = uc + side_sgn * (pw * 0.5 + 5.5)
                if u_side < 2.2 or u_side > L - 2.2:
                    continue
                # projecting glass slab (1.5 m deep x 4.6 m wide) with 2 yellow/red steel brackets
                d_a, d_b = 0.35, 2.10
                y_cn = yc - 0.15
                q0 = _face_pt(fr, u_side - 2.3, 0.0, d_a)
                q1 = _face_pt(fr, u_side + 2.3, 0.0, d_a)
                q2 = _face_pt(fr, u_side + 2.3, 0.0, d_b)
                q3 = _face_pt(fr, u_side - 2.3, 0.0, d_b)
                _quad_world(sc, (q0[0], y_cn, q0[2]), (q1[0], y_cn, q1[2]),
                            (q2[0], y_cn + 0.10, q2[2]), (q3[0], y_cn + 0.10, q3[2]),
                            "THA7WindowAtlasDE", outward_w=(0.0, 1.0, 0.0), uv_scale=0.5)
                fm = _face_pt(fr, u_side, 0.5 * (d_a + d_b) + 0.95)
                _box_oriented(sc, fm[0], fm[2], box_yaw_b, 2.35, 0.07, y_cn - 0.06, y_cn + 0.16, accent, uv_scale=0.6)
                for sgn_u in (-2.3, 2.3):
                    fm2 = _face_pt(fr, u_side + sgn_u, 0.5 * (d_a + d_b))
                    _box_oriented(sc, fm2[0], fm2[2], box_yaw_b, 0.07, 0.85, y_cn - 0.08, y_cn + 0.12, accent, uv_scale=0.6)
                # side entrance glass door + dark frame + threshold steps
                _emit_face_front(sc, fr, u_side - 1.55, u_side + 1.55, yb + 0.14, yb + 2.45, 0.10, "DarkMetalFrameDE", uv_scale=0.5)
                _emit_face_front(sc, fr, u_side - 1.40, u_side + 1.40, yb + 0.18, yb + 2.36, 0.135, "THA7WindowAtlasDE", uv_scale=0.5)
                _emit_face_front(sc, fr, u_side - 0.05, u_side + 0.05, yb + 0.18, yb + 2.36, 0.155, "DarkMetalFrameDE", uv_scale=0.5)
                # illuminated EINGANG fascia sign + halo strip above side door
                try:
                    eg_key2 = sc.mat_bank.make_shop_sign_tex("EINGANG", bg_rgb=(20, 30, 46), fg_rgb=(255, 255, 255))
                    _emit_sign(sc, fr, u_side, yb + 2.66, 1.8, 0.36, eg_key2, d=0.20)
                except Exception:
                    pass
                _emit_face_front(sc, fr, u_side - 1.35, u_side + 1.35, yb + 2.42, yb + 2.48, 0.17, "MastLampDE", uv_scale=1.0)
                break
        except Exception as e:
            print(f"[KS-082] WARN side lobby canopy failed: {e}")

    # 7) Granite approach pad on street portals (+ flush curb-cut driveway apron toward road)
    if not big:
        _add_approach_pad(sc, fr, uc, pw + 0.5, depth)
        ext = float(cfg.get("apron_ext", 0.0) or 0.0)
        if ext > 0.0:
            _add_curb_cut_apron(sc, fr, uc, pw + 0.5, depth, depth + ext, extra_u=1.9)
    return True


def _add_car_lite(sc, wx, wz, yaw_deg, style="sedan", paint_mat="CarSilverLiteDE", block_id="b", car_idx=0, yg=0.0):
    """Indexed shared-vertex German passenger car (~150 mesh verts): 4-station lofted hull,
    raked 4-station glasshouse (side glass + rear glass + windshield + roof panel),
    6-segment flush wheels with alloy rims, headlights, taillights and door mirrors.
    Bottom of all tyres sits exactly at yg -> 0 levitation, 0 wheel sink."""
    style = str(style).lower()
    if style == "van":
        L, W, H, r_w = 4.85, 1.90, 1.90, 0.35
        belt = 0.96
        stations = [
            (-2.42, 0.76, 0.32, 0.78), (-1.40, 0.94, 0.22, 1.04),
            (1.10, 0.94, 0.22, 1.03), (2.40, 0.78, 0.30, 0.74),
        ]
        roof_z = 1.88
        glass_x0, glass_x1 = -2.05, 1.18
        wheel_x = (-1.52, 1.52)
        gh_r0, gh_r1 = 0.08, 0.14
    elif style == "wagon":
        L, W, H, r_w = 4.65, 1.82, 1.50, 0.33
        belt = 0.86
        stations = [
            (-2.32, 0.72, 0.30, 0.70), (-1.50, 0.89, 0.23, 0.91),
            (0.95, 0.89, 0.22, 0.92), (2.30, 0.72, 0.30, 0.66),
        ]
        roof_z = 1.48
        glass_x0, glass_x1 = -1.95, 1.20
        wheel_x = (-1.42, 1.44)
        gh_r0, gh_r1 = 0.14, 0.30
    else:
        L, W, H, r_w = 4.45, 1.78, 1.44, 0.32
        belt = 0.84
        stations = [
            (-2.20, 0.70, 0.30, 0.70), (-1.40, 0.87, 0.23, 0.90),
            (0.90, 0.88, 0.22, 0.92), (2.18, 0.70, 0.30, 0.64),
        ]
        roof_z = 1.42
        glass_x0, glass_x1 = -1.45, 1.05
        wheel_x = (-1.35, 1.36)
        gh_r0, gh_r1 = 0.22, 0.24
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def WL(lx, y, lz):
        return sc.to_local(wx + lx * ca - lz * sa, y + yg, wz + lx * sa + lz * ca)

    loc = {}

    def addv(lx, y, lz):
        p = WL(lx, y, lz)
        idx = sc.mesh.add_vert(*p)
        loc[idx] = p
        return idx

    def face(ids, mat, exp_c=None, up=False, smooth=True, uvs=None):
        ids = list(ids)
        lp = [loc[int(i)] for i in ids]
        flip = False
        if up:
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                flip = True
        elif exp_c is not None:
            ec = WL(*exp_c)
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            qx = sum(p[0] for p in lp) / len(lp) - ec[0]
            qy = sum(p[1] for p in lp) / len(lp) - ec[1]
            qz = sum(p[2] for p in lp) / len(lp) - ec[2]
            if nx_ * qx + ny_ * qy + nz_ * qz < 0.0:
                flip = True
        if flip:
            ids = ids[::-1]
            if uvs is not None:
                uvs = list(uvs)[::-1]
        sc.mesh.add_face(ids, mat, uvs=uvs, smooth=smooth)

    def quad_tex(pts, mat, exp_c, uv=(0.05, 0.05, 0.45, 0.62)):
        lp = [WL(*p) for p in pts]
        ec = WL(*exp_c)
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        qx = sum(p[0] for p in lp) * 0.25 - ec[0]
        qy = sum(p[1] for p in lp) * 0.25 - ec[1]
        qz = sum(p[2] for p in lp) * 0.25 - ec[2]
        if nx_ * qx + ny_ * qy + nz_ * qz < 0.0:
            lp = [lp[3], lp[2], lp[1], lp[0]]
        idxs = [sc.mesh.add_vert(*p) for p in lp]
        sc.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])], smooth=False)

    def quad_plain(pts, mat, exp_c):
        lp = [WL(*p) for p in pts]
        ec = WL(*exp_c)
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        qx = sum(p[0] for p in lp) * 0.25 - ec[0]
        qy = sum(p[1] for p in lp) * 0.25 - ec[1]
        qz = sum(p[2] for p in lp) * 0.25 - ec[2]
        if nx_ * qx + ny_ * qy + nz_ * qz < 0.0:
            lp = [lp[3], lp[2], lp[1], lp[0]]
        idxs = [sc.mesh.add_vert(*p) for p in lp]
        sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    # 1) Body loft: 4 stations x 6 shared verts = 24 verts + front/rear n-gon caps
    rings = []
    for (sx, hw_b, yb, hw_s) in stations:
        rings.append({
            "b_r": addv(sx, yb + 0.02, -hw_b), "b_l": addv(sx, yb + 0.02, hw_b),
            "s_r": addv(sx, belt, -hw_s),       "s_l": addv(sx, belt, hw_s),
            "t_r": addv(sx, belt + 0.055, -hw_s * 0.96), "t_l": addv(sx, belt + 0.055, hw_s * 0.96),
        })
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        mid_x = 0.5 * (stations[i][0] + stations[i + 1][0])
        for key_a, key_b in (("b_r", "s_r"), ("s_r", "t_r"), ("b_l", "t_l"), ("t_l", "s_l"), ("t_l", "t_r")):
            face((r0[key_a], r1[key_a], r1[key_b], r0[key_b]), paint_mat, exp_c=(mid_x, 0.45, 0.0), smooth=True)
    face((rings[0]["b_r"], rings[0]["s_r"], rings[0]["t_r"], rings[0]["t_l"], rings[0]["s_l"], rings[0]["b_l"]),
         paint_mat, exp_c=(stations[0][0] + 0.7, 0.60, 0.0), smooth=True)
    face((rings[-1]["b_r"], rings[-1]["s_r"], rings[-1]["t_r"], rings[-1]["t_l"], rings[-1]["s_l"], rings[-1]["b_l"]),
         paint_mat, exp_c=(stations[-1][0] - 0.7, 0.60, 0.0), smooth=True)

    # 2) Greenhouse: 4-station shared-vertex indexed loft (16 glass verts + 4 roof verts)
    bw = W * 0.5 - 0.13
    wt = bw - 0.11
    span = glass_x1 - glass_x0
    roof_x0 = glass_x0 + span * gh_r0
    roof_x1 = glass_x1 - span * gh_r1
    gh_st = [
        (glass_x0, belt + 0.06, wt),
        (roof_x0, roof_z, wt - 0.015),
        (roof_x1, roof_z - 0.02, wt - 0.015),
        (glass_x1, belt + 0.06, wt),
    ]
    gv = []
    guv_by_id = {}
    gy_span = max(0.08, roof_z - (belt + 0.02))
    for (gx, yt, wth) in gh_st:
        ugx = 0.05 + 0.40 * max(0.0, min(1.0, (gx - glass_x0) / max(0.05, span)))
        row = {}
        for key, yy, zz in (("br", belt + 0.02, -bw), ("bl", belt + 0.02, bw),
                            ("tr", yt, -wth), ("tl", yt, wth)):
            vid = addv(gx, yy, zz)
            row[key] = vid
            vgy = 0.05 + 0.56 * max(0.0, min(1.0, (yy - (belt + 0.02)) / gy_span))
            guv_by_id[vid] = (ugx, vgy)
        gv.append(row)

    def gh_face(keys_ids, exp_c):
        face(keys_ids, "THA7WindowAtlasDE", exp_c=exp_c, smooth=False,
             uvs=[guv_by_id[int(i)] for i in keys_ids])

    for i in range(3):
        x0, yt0, _w0 = gh_st[i]
        x1, yt1, _w1 = gh_st[i + 1]
        mx_ = 0.5 * (x0 + x1)
        gh_face((gv[i]["br"], gv[i + 1]["br"], gv[i + 1]["tr"], gv[i]["tr"]), (mx_, belt + 0.45, -2.0))
        gh_face((gv[i]["bl"], gv[i + 1]["bl"], gv[i + 1]["tl"], gv[i]["tl"]), (mx_, belt + 0.45, 2.0))
    x0, yt0, _w0 = gh_st[0]
    xr0, yr0, _wr0 = gh_st[1]
    gh_face((gv[0]["tr"], gv[0]["tl"], gv[1]["tl"], gv[1]["tr"]), (0.5 * (x0 + xr0) - 0.6, 0.5 * (yt0 + yr0), 0.0))
    xr1, yr1, _wr1 = gh_st[2]
    x1, yt1, _w1 = gh_st[3]
    gh_face((gv[2]["tr"], gv[2]["tl"], gv[3]["tl"], gv[3]["tr"]), (0.5 * (x1 + xr1) + 0.6, 0.5 * (yt1 + yr1), 0.0))
    # roof panel (CarRoofLiteDE) between the two roof-edge stations
    face((gv[1]["tr"], gv[1]["tl"], gv[2]["tl"], gv[2]["tr"]), "CarRoofLiteDE", up=True, smooth=True)

    # 3) Headlights, taillights and door mirrors
    fx = stations[-1][0] + 0.014
    rx_ = stations[0][0] - 0.014
    yh0, yh1 = belt - 0.30, belt - 0.12
    for sgn in (-1.0, 1.0):
        z0, z1 = sgn * 0.24, sgn * 0.60
        quad_plain(((fx, yh0, z0), (fx, yh0, z1), (fx, yh1, z1), (fx, yh1, z0)), "MastLampDE", (fx - 0.6, 0.6, 0.0))
        quad_plain(((rx_, yh0 + 0.03, z0), (rx_, yh0 + 0.03, z1), (rx_, yh1 + 0.03, z1), (rx_, yh1 + 0.03, z0)),
                   "IndAccentRed", (rx_ + 0.6, 0.6, 0.0))
    mx = glass_x1 - 0.42
    my0, my1 = belt + 0.13, belt + 0.27
    for sgn in (-1.0, 1.0):
        z_b = sgn * (W * 0.5 - 0.02)
        z_o = sgn * (W * 0.5 + 0.20)
        quad_plain(((mx - 0.04, my0, z_b), (mx + 0.06, my0, z_o), (mx + 0.06, my1, z_o), (mx - 0.04, my1, z_b)),
                   "CarRoofLiteDE", (mx, (my0 + my1) * 0.5, sgn * W * 0.30))

    # 4) 6-segment flush wheels: tread + outer sidewall + recessed alloy rim hexagon (18 verts/mesh wheel)
    for wx_l in wheel_x:
        for wz_l in (-W * 0.5 + 0.08, W * 0.5 - 0.08):
            sgn_o = 1.0 if wz_l > 0 else -1.0
            z_out = wz_l + 0.105 * sgn_o
            z_in = wz_l - 0.105 * sgn_o
            ring_in, ring_out, rim_v = [], [], []
            for k in range(6):
                ang = -math.pi * 0.5 + math.tau * k / 6.0
                px_ = wx_l + math.cos(ang) * r_w
                py_ = math.sin(ang) * r_w + r_w
                ring_in.append(addv(px_, py_, z_in))
                ring_out.append(addv(px_, py_, z_out))
                rim_v.append(addv(wx_l + math.cos(ang) * r_w * 0.58,
                                  math.sin(ang) * r_w * 0.58 + r_w, z_out + 0.012 * sgn_o))
            wc = (wx_l, r_w, wz_l)
            for k in range(6):
                kn = (k + 1) % 6
                face((ring_out[k], ring_out[kn], ring_in[kn], ring_in[k]), "CarTireDE", exp_c=wc, smooth=True)
                face((ring_out[k], ring_out[kn], rim_v[kn], rim_v[k]), "CarTireDE", exp_c=wc, smooth=True)
            face(rim_v, "CarRimDE", exp_c=wc, smooth=False)

    sc.prop_anchors.append({
        "kind": f"car_{style}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(yg, 3),
        "anchor_y": round(yg, 3),
        "bottom_y": round(yg, 3),
        "embed_m": 0.0,
        "overridden_base": True,
    })
    yaw_col = float(yaw_deg)
    cr, sr = math.cos(math.radians(yaw_col)), math.sin(math.radians(yaw_col))
    box_ok = True
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            qx = wx + su * (L * 0.96) * cr - sv * (W * 0.92) * sr
            qz = wz + su * (L * 0.96) * sr + sv * (W * 0.92) * cr
            if sc.is_asphalt(qx, qz):
                box_ok = False
                break
        if not box_ok:
            break
    if box_ok:
        sc.register_collision_box(
            f"{sc.name}_car_{block_id}_{car_idx:03d}", "vehicle",
            wx, wz, round(L * 0.96, 2), round(W * 0.92, 2), yaw_col, yg, H,
        )
    return yg


def _add_nvv_pylon_lite(sc, px, pz, yaw_deg, gy):
    """Lean NVV Haltestelle pylon (~104 verts vs 894-vert furniture version): H-disc, sub-plate & timetable."""
    if not getattr(sc, "_furn_de_bound", False):
        try:
            furniture_de._bind_furniture_materials(sc)
            sc._furn_de_bound = True
        except Exception:
            pass
    rad = math.radians(yaw_deg)
    fx, fz = math.cos(rad), math.sin(rad)
    _cyl_world(sc, px, pz, gy - 0.20, gy + 0.13, 0.135, "concrete_conc", segs=6, cap_top=True)
    _cyl_world(sc, px, pz, gy + 0.10, gy + 3.52, 0.046, "GalvSteelDE", segs=6, cap_top=True)
    _disc_world_plane(sc, px + fx * 0.085, gy + 3.02, pz + fz * 0.085, fx, fz, 0.30, "FurnDE_HSign", segs=10)
    _facebox(sc, px + fx * 0.072, pz + fz * 0.072, fx, fz, 0.265, 0.018, gy + 2.47, gy + 2.65, "FurnDE_AnthraciteSteel")
    _sign_plane_quad(sc, px + fx * 0.096, gy + 2.56, pz + fz * 0.096, fx, fz, 0.50, 0.13, "FurnDE_NVV_SubSign")
    _facebox(sc, px + fx * 0.070, pz + fz * 0.070, fx, fz, 0.280, 0.034, gy + 1.12, gy + 1.98, "FurnDE_AnthraciteSteel")
    _sign_plane_quad(sc, px + fx * 0.110, gy + 1.55, pz + fz * 0.110, fx, fz, 0.48, 0.80, "FurnDE_NVV_Timetable")
    sc.register_collision_box(
        f"{sc.name}_nvv_{len(sc.collision_boxes) + 1:02d}", "structure",
        px, pz, 0.62, 0.50, float(yaw_deg), gy, 3.5,
    )
    return True


def _add_bench_lite(sc, wx, wz, yaw_deg, gy):
    """Lean steel-and-timber German park bench (4 boxes = 96 verts vs 1344-vert furniture bench)."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    _box_oriented(sc, wx, wz, yaw_deg, 0.90, 0.24, gy + 0.41, gy + 0.48, "TimberDarkDE", uv_scale=0.6)
    bx, bz = wx - sa * 0.22, wz + ca * 0.22
    _box_oriented(sc, bx, bz, yaw_deg, 0.90, 0.035, gy + 0.60, gy + 0.98, "TimberDarkDE", uv_scale=0.6)
    for su in (-0.72, 0.72):
        px, pz = wx + su * ca, wz + su * sa
        _box_oriented(sc, px, pz, yaw_deg, 0.055, 0.23, gy - 0.12, gy + 0.42, "IndTrimDark", uv_scale=1.0)
    return True


def _add_postbox_lite(sc, wx, wz, yaw_deg, gy):
    """Lean yellow German Deutsche Post mailbox (~124 verts vs 810-vert furniture box; no 20 KB decal textures)."""
    rad = math.radians(yaw_deg)
    fx, fz = math.cos(rad), math.sin(rad)
    _facebox(sc, wx, wz, fx, fz, 0.20, 0.20, gy - 0.15, gy + 0.06, "concrete_conc")
    _facebox(sc, wx, wz, fx, fz, 0.085, 0.09, gy + 0.05, gy + 0.72, "FurnDE_AnthraciteSteel")
    _facebox(sc, wx, wz, fx, fz, 0.275, 0.175, gy + 0.70, gy + 1.22, "FurnDE_PostYellow")
    _facebox(sc, wx, wz, fx, fz, 0.305, 0.195, gy + 1.22, gy + 1.285, "FurnDE_PostYellow")
    _facebox(sc, wx + fx * 0.181, wz + fz * 0.181, fx, fz, 0.21, 0.018, gy + 1.02, gy + 1.09, "FurnDE_AnthraciteSteel")
    _sign_plane_quad(sc, wx + fx * 0.179, gy + 0.88, wz + fz * 0.179, fx, fz, 0.36, 0.14, "WhiteFrameDE")
    return True


def _add_planter_lite(sc, wx, wz, yaw_deg, gy):
    """Lean precast concrete hexagonal planter + dark soil + alpha-MASK shrub cards (~52 verts vs 296
    furniture planter; avoids 42 KB planter-shrub/soil textures)."""
    _cyl_world(sc, wx, wz, gy - 0.25, gy + 0.66, 0.76, "concrete_conc", segs=6, cap_top=False)
    _cyl_world(sc, wx, wz, gy + 0.58, gy + 0.67, 0.82, "concrete_conc", segs=6, cap_top=False)
    _cyl_world(sc, wx, wz, gy + 0.50, gy + 0.585, 0.66, "SoilDarkDE", segs=6, cap_top=True)
    rng_p = random.Random(int(abs(wx * 13 + wz * 7)) % 9973)
    for ci, ang in enumerate((0.0, 1.05, 2.10)):
        a_ = ang + rng_p.uniform(-0.2, 0.2)
        ca_, sa_ = math.cos(a_), math.sin(a_)
        cw = (wx, gy + 0.97, wz)
        u_w = (ca_, 0.0, sa_)
        v_w = (-sa_ * 0.22, 0.94, ca_ * 0.22)
        hu, hv = 0.44, 0.40
        corners = []
        for su in (-1.0, 1.0):
            for sv in (-1.0, 1.0):
                corners.append((cw[0] + u_w[0] * hu * su + v_w[0] * hv * sv,
                                cw[1] + u_w[1] * hu * su + v_w[1] * hv * sv,
                                cw[2] + u_w[2] * hu * su + v_w[2] * hv * sv))
        if any(sc.is_asphalt(qx, qz) for qx, qy, qz in corners):
            continue
        cl = sc.to_local(*cw)
        ul = (u_w[0], -u_w[2], u_w[1])
        vl = (v_w[0], -v_w[2], v_w[1])
        sc.add_foliage_card(cl, ul, vl, hu, hv, mat_name="BotanicalLeafMaskDE" if ci != 2 else "BotanicalLeafDarkDE")
    return True


def _add_lean_hedge(sc, p0, p1, height=1.15, width=0.78, seed=1):
    """Low-poly organic alpha-MASK privet hedge (~90-130 verts for 8 m vs 2316-vert mapkit hedge)."""
    ax, az = float(p0[0]), float(p0[1])
    bx, bz = float(p1[0]), float(p1[1])
    seg_l = math.hypot(bx - ax, bz - az)
    if seg_l < 2.0:
        return False
    ns = max(2, int(math.ceil(seg_l / 1.15)))
    stations = [(ax + (bx - ax) * k / ns, az + (bz - az) * k / ns) for k in range(ns + 1)]
    rng = random.Random(int(seed))
    n_st = len(stations)
    emitted = 0

    def add_card_local(center_w, u_w, v_w, hu, hv, mat):
        nonlocal emitted
        corners = []
        for su in (-1.0, 1.0):
            for sv in (-1.0, 1.0):
                corners.append((center_w[0] + u_w[0] * hu * su + v_w[0] * hv * sv,
                                center_w[1] + u_w[1] * hu * su + v_w[1] * hv * sv,
                                center_w[2] + u_w[2] * hu * su + v_w[2] * hv * sv))
        for cxw, cyw, czw in corners:
            if sc.is_asphalt(cxw, czw):
                return False
        cl = sc.to_local(center_w[0], center_w[1], center_w[2])
        ul = math.hypot(u_w[0], u_w[1], u_w[2]) or 1.0
        vl = math.hypot(v_w[0], v_w[1], v_w[2]) or 1.0
        uloc = (u_w[0] / ul, -u_w[2] / ul, u_w[1] / ul)
        vloc = (v_w[0] / vl, -v_w[2] / vl, v_w[1] / vl)
        sc.add_foliage_card(cl, uloc, vloc, hu, hv, mat_name=mat)
        emitted += 1
        return True

    for idx, (wx, wz) in enumerate(stations):
        i0 = max(0, idx - 1)
        i1 = min(n_st - 1, idx + 1)
        dx, dz = stations[i1][0] - stations[i0][0], stations[i1][1] - stations[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        tx, tz = dx / tl, dz / tl
        nx, nz = -tz, tx
        gy = sc.ground_y(wx, wz)
        h_cur = height * (0.96 + 0.08 * math.sin(idx * 0.8 + seed * 0.37))
        w_cur = width * (0.96 + 0.08 * rng.uniform(-1.0, 1.0))
        mat_l = "BotanicalLeafMaskDE" if (idx + seed) % 3 != 0 else "BotanicalLeafDarkDE"
        cs = 0.62
        u_vec = (tx, 0.0, tz)
        v_vec = (nx, 0.0, nz)
        # grounded bottom card (buried skirt)
        add_card_local((wx, gy + 0.14, wz), u_vec, v_vec, 0.62, 0.30, "BotanicalLeafDarkDE")
        # left & right flank cards
        for sgn in (-1.0, 1.0):
            lat = sgn * (0.5 * w_cur * 0.56)
            cy = gy + h_cur * 0.56
            tilt = sgn * 0.14
            add_card_local((wx + nx * lat, cy, wz + nz * lat),
                           (tx, 0.0, tz), (nx * tilt, 1.0, nz * tilt),
                           cs * 0.86, h_cur * 0.42, mat_l)
        # crown card
        add_card_local((wx, gy + h_cur * 0.92, wz),
                       (tx, 0.0, tz), (nx * 0.86, 0.50, nz * 0.86),
                       cs * 0.82, 0.40, mat_l)
        # occasional front-facing filler
        if (idx + seed) % 2 == 0:
            add_card_local((wx + nx * 0.19, gy + h_cur * 0.60, wz + nz * 0.19),
                           (nx, 0.0, nz), (tx * 0.55, 0.80, tz * 0.55),
                           0.30, 0.38, "BotanicalLeafMaskDE")
        if idx == 0 or idx == n_st - 1:
            add_card_local((wx, gy + h_cur * 0.55, wz), (nx, 0.0, nz), (tx * 0.35, 0.90, tz * 0.35),
                           0.30, h_cur * 0.40, mat_l)
    return emitted >= 6


def _prop_rect_ok(sc, cx, cz, yaw, hx, hy, bld_polys, placed_rects, avoid_pts, block_bbox, code,
                  global_pts=None, pad=0.45, bld_pad=1.0, slope_max=0.30, g_clear=0.0, rect_pad=0.45):
    if not _in_block(cx, cz, block_bbox, code, pad=max(hx, hy) + 1.2):
        return None
    rad = math.radians(yaw)
    ca, sa = math.cos(rad), math.sin(rad)
    ys = []
    for iu in (-1.0, -0.5, 0.0, 0.5, 1.0):
        for iv in (-1.0, 0.0, 1.0):
            wx = cx + iu * hx * ca - iv * hy * sa
            wz = cz + iu * hx * sa + iv * hy * ca
            if not _in_block(wx, wz, block_bbox, code, pad=0.8):
                return None
            for dx, dz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad)):
                if sc.is_asphalt(wx + dx, wz + dz):
                    return None
            for poly in bld_polys:
                if _dist_to_poly(wx, wz, poly) < bld_pad:
                    return None
            if _in_any_rect(wx, wz, placed_rects, pad=rect_pad):
                return None
            for ax_, az_, ar in avoid_pts:
                if math.hypot(wx - ax_, wz - az_) < ar + max(hy, 0.8) * 0.8:
                    return None
            if global_pts and g_clear > 0.0:
                for gx_, gz_, _gk in global_pts:
                    if math.hypot(wx - gx_, wz - gz_) < g_clear:
                        return None
            ys.append(float(sc.fsb.hgt_at(wx, wz)))
    if max(ys) - min(ys) > slope_max:
        return None
    return round(min(ys) - 0.02, 3)


def _find_prop_rect(sc, tx, tz, yaw, hx, hy, bld_polys, placed_rects, avoid_pts, block_bbox, code,
                    global_pts=None, pad=0.45, bld_pad=1.0, slope_max=0.30, g_clear=0.0,
                    max_r=36.0, step=3.0, rect_pad=0.45):
    yaws = (yaw, yaw + 180.0, yaw + 90.0, yaw - 90.0, yaw + 45.0, yaw - 45.0,
            yaw + 135.0, yaw - 135.0)
    for ring in range(0, int(max_r / step) + 1):
        if ring == 0:
            pts = [(tx, tz)]
        else:
            n = 8 + ring * 2
            rr = ring * step
            pts = [(tx + math.cos(i * math.tau / n + ring * 0.37) * rr,
                    tz + math.sin(i * math.tau / n + ring * 0.37) * rr) for i in range(n)]
        for (px, pz) in pts:
            for yw in yaws:
                gy_ = _prop_rect_ok(sc, px, pz, yw, hx, hy, bld_polys, placed_rects, avoid_pts,
                                    block_bbox, code, global_pts=global_pts, pad=pad, bld_pad=bld_pad,
                                    slope_max=slope_max, g_clear=g_clear, rect_pad=rect_pad)
                if gy_ is not None:
                    return (px, pz, gy_, yw)
    return None


def _add_ev_charger(sc, wx, wz, yaw_deg, gy):
    """Compact EV charging bollard: concrete pad, galvanized pedestal, white head with dark screen & green cap."""
    rad = math.radians(yaw_deg)
    fx, fz = math.cos(rad), math.sin(rad)
    _box_oriented(sc, wx, wz, yaw_deg, 0.50, 0.38, gy - 0.10, gy + 0.12, "concrete_conc", uv_scale=1.0)
    _box_oriented(sc, wx, wz, yaw_deg, 0.085, 0.085, gy + 0.06, gy + 1.30, "GalvSteelDE", uv_scale=1.0)
    _facebox(sc, wx, wz, fx, fz, 0.21, 0.13, gy + 1.22, gy + 1.92, "WhiteFrameDE")
    _facebox(sc, wx + fx * 0.135, wz + fz * 0.135, fx, fz, 0.15, 0.012, gy + 1.44, gy + 1.78, "IndTrimDark")
    _facebox(sc, wx, wz, fx, fz, 0.225, 0.145, gy + 1.92, gy + 2.02, "IndAccentGreen")
    sc.register_collision_box(
        f"{sc.name}_ev_{len(sc.collision_boxes) + 1:02d}", "structure",
        wx, wz, 0.75, 0.55, float(yaw_deg), gy, 2.02,
    )
    return True


def _add_flag_pole(sc, wx, wz, yaw_deg, text="IKEA"):
    """8.2 m galvanized flagpole on concrete collar with double-sided blue/yellow brand flag."""
    try:
        gy = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.5))
    except Exception:
        gy = float(sc.fsb.hgt_at(wx, wz))
    _box_oriented(sc, wx, wz, yaw_deg, 0.22, 0.22, gy - 0.30, gy + 0.14, "concrete_conc", uv_scale=1.0)
    _cyl_world(sc, wx, wz, gy - 0.25, gy + 8.2, 0.055, "GalvSteelDE", segs=6, cap_top=True)
    _cyl_world(sc, wx, wz, gy + 8.2, gy + 8.40, 0.09, "MastLampDE", segs=6, cap_top=True)
    try:
        key = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=(9, 60, 146), fg_rgb=(255, 218, 18))
    except Exception:
        return False
    rad = math.radians(yaw_deg)
    fx, fz = math.cos(rad), math.sin(rad)
    rx, rz = fz, -fx
    for sgn in (1.0, -1.0):
        cx_ = wx + fx * sgn * 0.012
        cz_ = wz + fz * sgn * 0.012
        q0 = (cx_, gy + 5.55, cz_)
        q1 = (cx_, gy + 7.65, cz_)
        # flag extends along +r from pole; sign quad takes horizontal vector perpendicular to facing dir
        _sign_quad(sc, cx_ + rx * 1.08, gy + 6.60, cz_ + rz * 1.08, fx * sgn, fz * sgn, 2.16, 2.10, key)
    return True


def _add_bike_rack_lite(sc, wx, wz, yaw_deg, gy):
    """4-hoop galvanized bicycle stand (lean crossed-quad U hoops on a concrete rail)."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    ux, uz = ca, sa
    vx, vz = -sa, ca
    _box_oriented(sc, wx, wz, yaw_deg, 1.55, 0.22, gy - 0.20, gy + 0.09, "concrete_conc", uv_scale=1.0)
    for k in range(4):
        su = -1.05 + k * 0.70
        px = wx + ux * su
        pz = wz + uz * su
        # 2 vertical posts (crossed quads) + top bar
        for sgn in (-1.0, 1.0):
            bx_ = px + vx * sgn * 0.26
            bz_ = pz + vz * sgn * 0.26
            _quad_world(sc, (bx_, gy + 0.06, bz_), (bx_ + ux * 0.035, gy + 0.06, bz_ + uz * 0.035),
                        (bx_ + ux * 0.035, gy + 0.78, bz_ + uz * 0.035), (bx_, gy + 0.78, bz_),
                        "GalvSteelDE", outward_w=(vx, 0.0, vz), uv_scale=1.0)
            _quad_world(sc, (bx_, gy + 0.06, bz_), (bx_, gy + 0.78, bz_),
                        (bx_ + ux * 0.035, gy + 0.78, bz_ + uz * 0.035), (bx_ + ux * 0.035, gy + 0.06, bz_ + uz * 0.035),
                        "GalvSteelDE", outward_w=(-vx, 0.0, -vz), uv_scale=1.0)
        _quad_world(sc, (px - vx * 0.26, gy + 0.78, pz - vz * 0.26), (px + vx * 0.26, gy + 0.78, pz + vz * 0.26),
                    (px + vx * 0.26, gy + 0.82, pz + vz * 0.26), (px - vx * 0.26, gy + 0.82, pz - vz * 0.26),
                    "GalvSteelDE", outward_w=(0.0, 1.0, 0.0), uv_scale=1.0, force_up=True)
    sc.register_collision_box(
        f"{sc.name}_bikerack_{len(sc.collision_boxes) + 1:02d}", "structure",
        wx, wz, 1.9, 0.85, float(yaw_deg), gy, 0.84,
    )
    return True


def _add_wayfinding_sign(sc, tx, tz, yaw_deg, brand, sub_kind):
    """Pedestrian / shopping-cart wayfinding sign (1.24 x 2.46 m): dark steel cabinet on twin
    galvanized posts over a concrete foot, lit brand fascia (front & back), secondary instruction
    panel (EINGANG / WAGEN), slim MastLampDE halo bar and colored accent plate."""
    brand_spec = {
        "IKEA": ("IKEA", (9, 60, 146), (255, 218, 18)),
        "POCO": ("POCO", (176, 24, 28), (255, 255, 255)),
        "HORNBACH": ("HORNBACH", (232, 92, 14), (255, 255, 255)),
    }
    if brand not in brand_spec:
        return False
    try:
        gy = float(footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=1.0))
    except Exception:
        gy = float(sc.fsb.hgt_at(tx, tz))
    btxt, bbg, bfg = brand_spec[brand]
    top_key = sc.mat_bank.make_shop_sign_tex(btxt, bg_rgb=bbg, fg_rgb=bfg)
    sub_txt = "WAGEN" if sub_kind == "cart" else "EINGANG"
    sub_key = sc.mat_bank.make_shop_sign_tex(sub_txt, bg_rgb=(20, 30, 46), fg_rgb=(248, 252, 255))
    rad = math.radians(yaw_deg)
    fx, fz = math.cos(rad), math.sin(rad)
    rx, rz = fz, -fx
    yaw_r = math.degrees(math.atan2(rz, rx))
    _box_oriented(sc, tx, tz, yaw_r, 0.56, 0.20, gy - 0.26, gy + 0.14, "concrete_conc", uv_scale=1.0)
    for side in (-0.38, 0.38):
        px = tx + rx * side
        pz = tz + rz * side
        _box_oriented(sc, px, pz, yaw_r, 0.045, 0.045, gy + 0.10, gy + 2.46, "GalvSteelDE", uv_scale=1.0)
    _box_oriented(sc, tx, tz, yaw_r, 0.62, 0.085, gy + 1.66, gy + 2.36, "IndTrimDark", uv_scale=0.5)
    for sgn in (1.0, -1.0):
        _sign_quad(sc, tx + fx * sgn * 0.102, gy + 2.01, tz + fz * sgn * 0.102, fx * sgn, fz * sgn, 1.16, 0.58, top_key)
        _box_oriented(sc, tx + fx * sgn * 0.10, tz + fz * sgn * 0.10, yaw_r, 0.60, 0.018, gy + 1.615, gy + 1.650, "MastLampDE", uv_scale=1.0)
    _box_oriented(sc, tx, tz, yaw_r, 0.56, 0.075, gy + 1.02, gy + 1.50, "IndTrimDark", uv_scale=0.5)
    for sgn in (1.0, -1.0):
        _sign_quad(sc, tx + fx * sgn * 0.092, gy + 1.26, tz + fz * sgn * 0.092, fx * sgn, fz * sgn, 1.04, 0.36, sub_key)
    ac = "IndAccentBlue" if brand == "IKEA" else ("IndAccentRed" if brand == "POCO" else "IndAccentOrange")
    _box_oriented(sc, tx, tz, yaw_r, 0.52, 0.065, gy + 0.72, gy + 0.94, ac, uv_scale=1.0)
    for sgn in (1.0, -1.0):
        _box_oriented(sc, tx + fx * sgn * 0.072, tz + fz * sgn * 0.072, yaw_r, 0.30, 0.012, gy + 0.78, gy + 0.88,
                      "IndAccentYellow", uv_scale=1.0)
    sc.register_collision_box(
        f"{sc.name}_wfsign_{len(sc.collision_boxes) + 1:02d}", "structure",
        tx, tz, 1.24, 0.42, float(yaw_deg), gy, 2.46,
    )
    return True


def _add_ev_island(sc, cx, cz, yaw_deg, car_paint_mat="CarWhiteLiteDE", car_idx_base=0, n_cars=2,
                   sign_key=None):
    """5-bay EV charging island: raised concrete island with green accent kerb fascia,
    6 painted white stall lines + green EV bay band, 4 EV chargers on the spine, tilted solar
    canopy on 4 galvanized posts, and 3 plugged-in EVs (or n_cars) in alternating bays.
    Footprint: ~10.6 m along local u (spine), bays extend +v from +0.9 to +6.1 m."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    ux, uz = ca, sa
    vx, vz = -sa, ca
    ys = []
    for su in (-5.2, -2.6, 0.0, 2.6, 5.2):
        for sv in (-0.8, 0.3, 1.8, 3.6, 5.6):
            ys.append(float(sample_road_or_ground_y_safe(sc.fsb, cx + ux * su + vx * sv, cz + uz * su + vz * sv)))
    gy = min(ys) - 0.015

    def P(lu, lv, y_lift):
        wx, wz = cx + ux * lu + vx * lv, cz + uz * lu + vz * lv
        gy_l = float(sample_road_or_ground_y_safe(sc.fsb, wx, wz)) + y_lift
        return (wx, max(gy_l, gy + y_lift), wz)

    def stripe(u0, v0, u1, v1, mat="WhiteStripeDE"):
        p0 = P(u0, v0, 0.024)
        p1 = P(u1, v0, 0.024)
        p2 = P(u1, v1, 0.024)
        p3 = P(u0, v1, 0.024)
        _quad_world(sc, p0, p1, p2, p3, mat, force_up=True, uv_scale=1.0)

    # raised concrete island slab (spine along u, 10.44 x 1.84 m) + green kerb fascia strip
    _box_oriented(sc, cx, cz, yaw_deg, 5.20, 0.90, gy - 0.22, gy + 0.14, "concrete_conc", uv_scale=1.0)
    _box_oriented(sc, cx, cz, yaw_deg, 5.23, 0.93, gy + 0.14, gy + 0.21, "IndAccentGreen", uv_scale=1.0)
    # painted bay stalls: 5 perpendicular lines + front edge line + green EV bay band
    for su in (-5.10, -2.55, 0.0, 2.55, 5.10):
        stripe(su - 0.05, 1.0, su + 0.05, 5.9)
    stripe(-5.10, 5.85, 5.10, 5.95)
    stripe(-2.50, 1.05, -0.05, 1.60, "IndAccentGreen")
    # 4 EV chargers along spine (bay centres), facing bays (+v)
    for su in (-3.83, -1.28, 1.28, 3.83):
        px, pz = cx + ux * su, cz + uz * su
        _box_oriented(sc, px, pz, yaw_deg + 90.0, 0.085, 0.085, gy + 0.18, gy + 1.28, "GalvSteelDE", uv_scale=1.0)
        _box_oriented(sc, px, pz, yaw_deg + 90.0, 0.22, 0.13, gy + 1.26, gy + 1.94, "WhiteFrameDE", uv_scale=1.0)
        # dark screen quad on bay side
        sx0, sz0 = px + vx * 0.145, pz + vz * 0.145
        p0 = (sx0 - ux * 0.15, gy + 1.50, sz0 - uz * 0.15)
        p1 = (sx0 + ux * 0.15, gy + 1.50, sz0 + uz * 0.15)
        p2 = (sx0 + ux * 0.15, gy + 1.80, sz0 + uz * 0.15)
        p3 = (sx0 - ux * 0.15, gy + 1.80, sz0 - uz * 0.15)
        _quad_world(sc, p0, p1, p2, p3, "IndTrimDark", outward_w=(vx, 0.0, vz), uv_scale=1.0)
        _box_oriented(sc, px, pz, yaw_deg + 90.0, 0.24, 0.15, gy + 1.94, gy + 2.04, "IndAccentGreen", uv_scale=1.0)
        _box_oriented(sc, px, pz, yaw_deg + 90.0, 0.12, 0.045, gy + 1.95, gy + 2.03, "MastLampDE", uv_scale=1.0)
    # 4 galvanized solar-canopy posts
    for su in (-4.75, 4.75):
        for sv in (-0.85, 1.45):
            px, pz = cx + ux * su + vx * sv, cz + uz * su + vz * sv
            try:
                pgy = float(sample_road_or_ground_y_safe(sc.fsb, px, pz))
            except Exception:
                pgy = gy
            _cyl_world(sc, px, pz, pgy - 0.28, gy + 3.05, 0.075, "GalvSteelDE", segs=6, cap_top=True)
    # tilted solar panel roof (back edge high, bay edge low): frame rails + 4 solar panels
    y_c = gy + 3.06
    y_f = gy + 2.76
    u_l, u_r = -5.15, 5.15
    v_b, v_f = -1.02, 2.02

    def CP(lu, lv, yy):
        return (cx + ux * lu + vx * lv, yy, cz + uz * lu + vz * lv)

    _box_oriented(sc, cx + vx * v_b, cz + vz * v_b, yaw_deg, 5.24, 0.055, y_c - 0.06, y_c + 0.10, "IndTrimLight", uv_scale=1.0)
    _box_oriented(sc, cx + vx * v_f, cz + vz * v_f, yaw_deg, 5.24, 0.055, y_f - 0.06, y_f + 0.10, "IndTrimLight", uv_scale=1.0)
    for su in (u_l, u_r):
        p0 = CP(su, v_b, y_c + 0.02)
        p1 = CP(su, v_f, y_f + 0.02)
        p2 = CP(su, v_f, y_f + 0.10)
        p3 = CP(su, v_b, y_c + 0.10)
        _quad_world(sc, p0, p1, p2, p3, "IndTrimLight", outward_w=(ux * (1 if su > 0 else -1), 0.0, uz * (1 if su > 0 else -1)), uv_scale=1.0)
    n_pan = 4
    for k in range(n_pan):
        ua = u_l + (u_r - u_l) * k / n_pan
        ub = u_l + (u_r - u_l) * (k + 1) / n_pan
        p0 = CP(ua + 0.06, v_b + 0.10, y_c + 0.115)
        p1 = CP(ub - 0.06, v_b + 0.10, y_c + 0.115)
        p2 = CP(ub - 0.06, v_f - 0.10, y_f + 0.115)
        p3 = CP(ua + 0.06, v_f - 0.10, y_f + 0.115)
        _quad_world(sc, p0, p1, p2, p3, "IndSolarBlue", outward_w=(0.0, 1.0, 0.0), uv_scale=1.0, force_up=True)
    p0 = CP(u_l + 0.06, v_b + 0.09, y_c + 0.012)
    p1 = CP(u_r - 0.06, v_b + 0.09, y_c + 0.012)
    p2 = CP(u_r - 0.06, v_f - 0.09, y_f + 0.012)
    p3 = CP(u_l + 0.06, v_f - 0.09, y_f + 0.012)
    _quad_world(sc, p0, p1, p2, p3, "IndTrimDark", outward_w=(0.0, -1.0, 0.0), uv_scale=1.0)

    # plugged-in EVs parked nose-in toward the chargers (bays -3.83, +1.28, -1.28)
    cars_ok = 0
    yaw_bay = yaw_deg - 90.0
    bay_slots = ((-3.83, "wagon", car_paint_mat), (-1.28, "sedan", "CarSilverLiteDE"), (1.28, "wagon", "CarGraphiteLiteDE"))
    for ci_k, (su, st_, pm_) in enumerate(bay_slots[:max(0, min(3, int(n_cars)))]):
        cx_c = cx + ux * su + vx * 3.55
        cz_c = cz + uz * su + vz * 3.55
        try:
            wy = float(sample_road_or_ground_y_safe(sc.fsb, cx_c, cz_c)) + 0.022
            _add_car_lite(sc, round(cx_c, 2), round(cz_c, 2), round(yaw_bay, 1),
                          style=st_, paint_mat=pm_, block_id="ev", car_idx=car_idx_base + ci_k, yg=wy)
            cars_ok += 1
        except Exception as e:
            print(f"[KS-082] WARN EV island car failed: {e}")
    # EV carport brand fascia sign on both roof edges + charging cable loops on bays 1 & 3
    if sign_key:
        for sgn_v, yv_ in ((1.0, y_f + 0.02), (-1.0, y_c + 0.02)):
            sp = CP(0.0, v_f if sgn_v > 0 else v_b, yv_)
            _sign_quad(sc, sp[0], yv_ + 0.06, sp[2], vx * sgn_v, vz * sgn_v, 5.8, 0.95, sign_key)
    for su in (-3.83, 1.28):
        for sgn_v in (1.0,):
            c0 = P(su - 0.12, 1.05, 1.55)
            c1 = P(su + 0.12, 1.05, 1.55)
            c2 = P(su + 0.12, 2.35, 1.55)
            c3 = P(su - 0.12, 2.35, 1.55)
            _quad_world(sc, c0, c1, c2, c3, "CarTireDE", outward_w=(vx, 0.0, vz), uv_scale=1.0)
    sc.register_collision_box(
        f"{sc.name}_evisland_{len(sc.collision_boxes) + 1:02d}", "structure",
        cx, cz, 10.46, 1.86, float(yaw_deg), gy, 0.22,
    )
    return (gy, cars_ok)


# Tenant fascia logo panels on the 10 largest medium halls (650-1600 m2)
MEDIUM_TENANT_SIGNS = {
    "way/163122580": ("GVZ LAGER", (18, 58, 120), (255, 255, 255)),
    "Building_DEHE06180000aXO8": ("LOGISTIK", (24, 58, 96), (255, 255, 255)),
    "Building_DEHE06180000tRYC": ("GVZ NORD", (18, 58, 120), (255, 255, 255)),
    "Building_DEHE06180001vvAF": ("WERKSTATT", (44, 48, 56), (255, 168, 24)),
    "way/198563733": ("SPEDITION", (16, 58, 122), (255, 255, 255)),
    "Building_DEHE06180000Y2Rh": ("TECHNIK", (34, 38, 46), (248, 250, 252)),
    "way/198563708": ("LAGER SUED", (22, 88, 52), (255, 255, 255)),
    "Building_DEHE06180000tRRq": ("GVZ HUB", (24, 66, 130), (255, 255, 255)),
    "way/1201873800": ("PALETTEN", (56, 62, 70), (255, 220, 90)),
    "Building_DEHE06180000tRRC": ("KONTOR", (30, 42, 64), (250, 250, 250)),
    "Building_DEHE06180000tRSQ": ("TEILELAGER", (20, 70, 110), (255, 255, 255)),
    "Building_DEHE06180000tRg1": ("LOGISTIK SUED", (18, 60, 124), (255, 255, 255)),
    "Building_DEHE06180000tRRS": ("VERSAND", (40, 46, 54), (255, 200, 60)),
    "Building_DEHE06180000tS0i": ("DEPOT NORD", (22, 62, 108), (255, 255, 255)),
    "Building_DEHE06180000tRYA": ("HANDWERK", (48, 44, 40), (250, 240, 220)),
    "Building_DEHE06180001toDQ": ("KUEHLHAUS", (16, 84, 120), (255, 255, 255)),
}


def _add_tenant_panel(sc, bh, text, bg, fg):
    """Fascia tenant logo panel just below the accent fascia band on a medium hall's main face."""
    faces = _uniq_faces(bh)
    if not faces:
        return False
    for fk, fr in faces[:2]:
        L = float(fr["L"])
        yb = float(fr["y_base"])
        yt = float(fr["y_top"])
        if L < 11.0 or (yt - yb) < 5.2:
            continue
        sw = min(8.6, max(4.2, L * 0.40))
        sh = min(1.56, max(1.08, sw / 5.333))
        sy_top = yt - 1.30
        if sy_top - sh < yb + 2.55:
            sh = max(0.95, sy_top - (yb + 2.55))
        if sh < 0.85:
            continue
        sy = sy_top - sh * 0.5
        try:
            key = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=bg, fg_rgb=fg)
        except Exception:
            return False
        _emit_sign(sc, fr, L * 0.52, sy, sw, sh, key, d=0.32)
        return True
    return False


def _add_small_roof_features(sc, bh, budget):
    """Chimney stack + dormer on gable/hip roofs of smaller buildings (<=650 m2)."""
    if getattr(bh, "roof", "flat") not in ("gable", "hip") or getattr(bh, "n_edges", 0) != 4:
        return
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    if len(fp) != 4:
        return
    # longest edge -> ridge direction
    best = None
    for i in range(4):
        a, b = fp[i], fp[(i + 1) % 4]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if best is None or L > best[0]:
            best = (L, a, b)
    Lr, a, b = best
    ux, uz = (b[0] - a[0]) / Lr, (b[1] - a[1]) / Lr
    vx, vz = -uz, ux
    cx = sum(p[0] for p in fp) * 0.25
    cz = sum(p[1] for p in fp) * 0.25
    # perp half-width = min distance center->parallel edges
    hw = min(abs((p[0] - cx) * vx + (p[1] - cz) * vz) for p in fp)
    yaw = math.degrees(math.atan2(uz, ux))
    eave = float(bh.eave_y)
    ridge = eave + float(bh.roof_h)
    # chimney stack near 28% along ridge
    chx = cx + ux * (Lr * 0.28)
    chz = cz + uz * (Lr * 0.28)
    _box_oriented(sc, chx, chz, yaw, 0.30, 0.26, eave + 0.12, ridge + 0.62, "plinth_dark_de", uv_scale=1.0)
    _box_oriented(sc, chx, chz, yaw, 0.35, 0.31, ridge + 0.62, ridge + 0.74, "concrete_conc", uv_scale=1.0)
    # dormer on one slope (gable only)
    if bh.roof == "gable" and Lr > 5.5:
        dk = -0.14 * Lr
        dv = hw * 0.42
        dx_ = cx + ux * dk + vx * dv
        dz_ = cz + uz * dk + vz * dv
        _box_oriented(sc, dx_, dz_, yaw, 0.62, 0.42, eave + 0.58, eave + 1.42, "plaster_cream_de", uv_scale=1.0)
        _box_oriented(sc, dx_, dz_, yaw, 0.72, 0.52, eave + 1.42, eave + 1.56, "roof_slate_de", uv_scale=1.0)
        _box_oriented(sc, dx_ + vx * 0.435, dz_ + vz * 0.435, yaw, 0.36, 0.025, eave + 0.82, eave + 1.28, "THA7WindowAtlasDE", uv_scale=0.6)
        _box_oriented(sc, dx_ - vx * 0.435, dz_ - vz * 0.435, yaw, 0.36, 0.025, eave + 0.82, eave + 1.28, "THA7WindowAtlasDE", uv_scale=0.6)
    budget[0] -= 120


def _add_landefeld_cladding(sc, bh):
    """Cycle-14 cladding joint lines + roof ridge vents for the large brown Landefeld hall."""
    faces = _uniq_faces(bh)
    if not faces:
        return
    for fk_, fr_ in faces[:4]:
        L_ = float(fr_["L"])
        yb_ = float(fr_["y_base"])
        yt_ = float(fr_["y_top"])
        if L_ < 12.0 or (yt_ - yb_) < 4.0:
            continue
        n_j = max(4, min(14, int((L_ - 2.0) / 4.5)))
        for k in range(1, n_j):
            u_j = 1.0 + (L_ - 2.0) * k / n_j
            _emit_face_front(sc, fr_, u_j - 0.035, u_j + 0.035, yb_ + 0.55, yt_ - 0.35, 0.055, "IndTrimDark", uv_scale=1.0)
        # horizontal sheet seam line mid-height
        ym_ = 0.5 * (yb_ + yt_)
        _emit_face_front(sc, fr_, 0.6, L_ - 0.6, ym_ - 0.03, ym_ + 0.03, 0.06, "IndTrimDark", uv_scale=1.0)
    # roof ridge vents along the long axis
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    if len(fp) >= 4:
        cx = sum(p[0] for p in fp) / len(fp)
        cz = sum(p[1] for p in fp) / len(fp)
        best = None
        for i in range(len(fp)):
            a, b = fp[i], fp[(i + 1) % len(fp)]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if best is None or L > best[0]:
                best = (L, a, b)
        Lr, a, b = best
        ux, uz = (b[0] - a[0]) / Lr, (b[1] - a[1]) / Lr
        yaw = math.degrees(math.atan2(uz, ux))
        dy = float(bh.eave_y) + 0.22
        for k in (-0.28, 0.0, 0.28):
            vx_ = cx + ux * (Lr * k)
            vz_ = cz + uz * (Lr * k)
            _box_oriented(sc, vx_, vz_, yaw, 1.6, 0.42, dy, dy + 0.36, "GalvSteelDE", uv_scale=1.0)
            _box_oriented(sc, vx_, vz_, yaw, 1.72, 0.52, dy + 0.36, dy + 0.46, "IndTrimDark", uv_scale=1.0)


def _add_mega_downspouts(sc, bh):
    """Galvanized downspouts at the corners of mega-hall faces (area >= 1600 m2)."""
    faces = _uniq_faces(bh)
    if not faces:
        return
    for fk_, fr_ in faces[:2]:
        L_ = float(fr_["L"])
        yb_ = float(fr_["y_base"])
        yt_ = float(fr_["y_top"])
        if L_ < 14.0 or (yt_ - yb_) < 4.5:
            continue
        for u_p in (0.75, L_ - 0.75):
            _emit_face_front(sc, fr_, u_p - 0.085, u_p + 0.085, yb_ + 0.15, yt_ - 0.12, 0.11, "IndTrimDark", uv_scale=1.0)
        # wall-mounted AC condenser boxes at upper wall + a mid downpipe on wide faces
        if L_ >= 20.0 and (yt_ - yb_) >= 5.5:
            box_yaw_ = math.degrees(math.atan2(float(fr_["uz"]), float(fr_["ux"])))
            for u_ac in (L_ * 0.30, L_ * 0.68):
                pt_ac = _face_pt(fr_, u_ac, yt_ - 1.25, 0.32)
                _box_oriented(sc, pt_ac[0], pt_ac[2], box_yaw_, 0.55, 0.24, yt_ - 1.56, yt_ - 0.96, "IndHVACLight", uv_scale=1.0)
            _emit_face_front(sc, fr_, L_ * 0.5 - 0.07, L_ * 0.5 + 0.07, yb_ + 0.15, yt_ - 0.12, 0.10, "IndTrimDark", uv_scale=1.0)


def _add_medium_hall_depth(sc, bh, bld, idx, pid, portal_skip=None):
    """Cycle-6 medium-hall facade & roof depth pass (650-1600 m2):
    projecting accent fascia + parapet shadow line, cladding reveal grooves, capped corner
    pilasters, plinth shadow strip, true recessed deep window band (surround/reveals/mullions)
    on the main face + lean upper ribbon on the second face, entrance door surround with
    accent eyebrow canopy & yellow bumper posts, and roofscape parity (corrugated deck overlay,
    2 HVAC units, 2 raised skylight strips, roof vent, solar bank on >=1000 m2)."""
    faces = _uniq_faces(bh)
    if not faces:
        return
    area = float(bld.get("area_m2") or 0.0)
    accent = ["IndAccentBlue", "IndAccentRed", "IndAccentOrange", "IndAccentGreen"][(idx + pid) % 4]
    for fi, (fk, fr) in enumerate(faces[:2]):
        if portal_skip is not None and fk == portal_skip[0]:
            continue
        L = float(fr["L"])
        yb = float(fr["y_base"])
        yt = float(fr["y_top"])
        wh = yt - yb
        if L < 8.0 or wh < 3.2:
            continue
        has_band = (wh > 4.8 and L > 11.0)
        # 1) projecting accent fascia band near eave (deep 0.23) + parapet cap shadow line
        _add_face_panel(sc, fr, 0.25, L - 0.25, yt - 1.06, yt - 0.64, 0.02, 0.23, accent)
        _emit_face_front(sc, fr, 0.20, L - 0.20, yt - 0.28, yt - 0.13, 0.10, "IndTrimDark")
        # 2) cladding reveal grooves (stop below the window band when present)
        yt_g = (yt - 3.68) if has_band else (yt - 1.14)
        if yt_g - (yb + 0.72) > 0.4:
            ngr = max(3, min(9, int((L - 3.0) / 3.4)))
            for k in range(ngr):
                u = 1.6 + (L - 3.2) * k / max(1, ngr - 1)
                _emit_face_front(sc, fr, u - 0.055, u + 0.055, yb + 0.72, yt_g, 0.07, "IndTrimDark")
        # 3) capped corner pilasters
        for u in (0.32, L - 0.32):
            _add_face_panel(sc, fr, u - 0.22, u + 0.22, yb, yt - 0.30, 0.02, 0.21, "IndTrimLight")
        # 4) plinth shadow strip
        _emit_face_front(sc, fr, 0.20, L - 0.20, yb + 0.22, yb + 0.50, 0.085, "IndTrimDark")
        # 5) glazing: main face -> true recessed deep window band; second face -> lean ribbon
        if has_band:
            if fi == 0:
                y0 = max(yb + 2.45, yt - 3.35)
                y1 = min(yt - 1.30, y0 + 1.22)
                if y1 - y0 >= 0.80:
                    u0, u1 = 1.8, L - 1.8
                    nb = max(2, min(9, int((u1 - u0) / 4.0)))
                    _window_band(sc, fr, u0, u1, y0, y1, nb, frame_mat="IndTrimDark",
                                 glass_mat="THA7WindowAtlasDE", bud=None, sill_mat="IndTrimLight", deep=True)
            else:
                y0 = max(yb + 2.6, yt - 3.35)
                y1 = min(yt - 1.25, y0 + 1.05)
                if y1 - y0 > 0.65:
                    u0, u1 = 2.0, L - 2.0
                    _emit_face_front(sc, fr, u0 - 0.12, u1 + 0.12, y0 - 0.10, y1 + 0.12, 0.10, "IndTrimDark")
                    _emit_face_front(sc, fr, u0, u1, y0, y1, 0.13, "THA7WindowAtlasDE", uv_scale=0.42)
                    nm = max(2, min(8, int((u1 - u0) / 3.6)))
                    for k in range(1, nm):
                        um = u0 + (u1 - u0) * k / nm
                        _emit_face_front(sc, fr, um - 0.055, um + 0.055, y0, y1, 0.155, "IndTrimDark")
        # 6) personnel / loading door surround with accent eyebrow canopy + yellow bumper posts
        if fi == 0 and wh > 4.0:
            ud = L * 0.30
            _emit_face_front(sc, fr, ud - 0.85, ud + 0.85, yb + 0.05, yb + 2.45, 0.10, "IndTrimDark", uv_scale=0.5)
            _emit_face_front(sc, fr, ud - 0.70, ud + 0.70, yb + 0.08, yb + 2.30, 0.135, "IndDockDark", uv_scale=0.5)
            _emit_face_front(sc, fr, ud - 0.95, ud + 0.95, yb + 2.45, yb + 2.68, 0.16, "IndTrimLight", uv_scale=0.5)
            _emit_face_front(sc, fr, ud - 1.15, ud + 1.15, yb + 2.72, yb + 2.92, 0.46, accent, uv_scale=0.5)
            for sgn in (-1.0, 1.0):
                _emit_face_front(sc, fr, ud + sgn * 1.10 - 0.10, ud + sgn * 1.10 + 0.10, yb + 0.08, yb + 0.95, 0.13,
                                 "IndBollardYellow", uv_scale=0.5)

    # 6b2) Punched multi-bay 2nd-floor window row on medium halls (>=650 m2, wide/tall enough)
    if fi == 0 and area >= 650.0 and wh > 4.6 and L > 10.5:
        yw0 = yb + (3.30 if wh > 5.3 else 2.95)
        yw1 = min(yt - 1.30, yw0 + (1.05 if wh > 5.3 else 0.92))
        if yw1 - yw0 > 0.60:
            u0, u1 = 2.0, L - 2.0
            n_pw = max(2, min(9, int((u1 - u0) / (3.4 if area >= 1150.0 else 3.8))))
            pw_w = min(1.45, (u1 - u0) / n_pw * 0.42)
            for k in range(n_pw):
                um = u0 + (u1 - u0) * (k + 0.5) / n_pw
                _emit_face_front(sc, fr, um - pw_w * 0.5 - 0.08, um + pw_w * 0.5 + 0.08, yw0 - 0.08, yw1 + 0.08, 0.10, "IndTrimDark")
                _emit_face_front(sc, fr, um - pw_w * 0.5, um + pw_w * 0.5, yw0, yw1, 0.13, "THA7WindowAtlasDE", uv_scale=0.5)
                _emit_face_front(sc, fr, um - pw_w * 0.5 - 0.10, um + pw_w * 0.5 + 0.10, yw0 - 0.14, yw0 - 0.06, 0.17, "IndTrimLight")
                _emit_face_front(sc, fr, um - 0.04, um + 0.04, yw0, yw1, 0.15, "IndTrimDark")

    # 6c) Downpipes at both pilasters + roof access ladder on the second face (larger halls)
    if area >= 900.0:
        for fk_, fr_ in faces[:2]:
            L_ = float(fr_["L"])
            yb_ = float(fr_["y_base"])
            yt_ = float(fr_["y_top"])
            if L_ < 9.0 or (yt_ - yb_) < 3.6:
                continue
            for u_p in (0.62, L_ - 0.62):
                _emit_face_front(sc, fr_, u_p - 0.075, u_p + 0.075, yb_ + 0.12, yt_ - 0.10, 0.10, "IndTrimDark", uv_scale=1.0)
                _box_oriented(sc, *_face_pt(fr_, u_p, yb_ + 0.16, 0.13)[0:3:2], math.degrees(math.atan2(float(fr_["uz"]), float(fr_["ux"]))),
                              0.12, 0.07, yb_ + 0.12, yb_ + 0.22, "GalvSteelDE", uv_scale=1.0)
        if fi == 1 and area >= 1150.0:
            fr_ = faces[1][1]
            L_ = float(fr_["L"])
            yb_ = float(fr_["y_base"])
            yt_ = float(fr_["y_top"])
            if L_ > 10.0 and (yt_ - yb_) > 4.0:
                u_a, u_b = L_ * 0.72, L_ * 0.72 + 0.48
                for u_r in (u_a, u_b):
                    _emit_face_front(sc, fr_, u_r - 0.035, u_r + 0.035, yb_ + 0.15, yt_ + 0.55, 0.11, "GalvSteelDE", uv_scale=1.0)
                n_rg = max(4, int((yt_ - yb_) / 0.42))
                for k in range(n_rg):
                    yr = yb_ + 0.35 + k * 0.40
                    _emit_face_front(sc, fr_, u_a, u_b, yr - 0.025, yr + 0.025, 0.12, "GalvSteelDE", uv_scale=1.0)

    # 7) Roofscape parity on flat roofs: corrugated deck overlay + 2 HVAC + 2 skylights + vent (+ solar bank)
    if getattr(bh, "roof", "flat") == "flat" and not getattr(bh, "_roof_detailed", False):
        bh._roof_detailed = True
        fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
        n = len(fp)
        if n >= 3:
            deck_y = float(bh.eave_y) + 0.16
            cx = sum(p[0] for p in fp) / n
            cz = sum(p[1] for p in fp) / n
            mfr = faces[0][1]
            ux, uz = float(mfr["ux"]), float(mfr["uz"])
            yaw_deg = math.degrees(math.atan2(uz, ux))
            placed = []
            _add_roof_deck_overlay(sc, bh, "IndRoofMetalLight")
            for k in range(2):
                hu, hv = (1.75, 1.20) if k == 0 else (1.35, 1.05)
                sp = _try_place_roof_box(cx, cz, fp, placed, hu, hv, yaw_deg, margin=0.85)
                if sp is None:
                    break
                _box_oriented(sc, sp[0], sp[1], yaw_deg, hu, hv, deck_y - 0.05, deck_y + 0.95, "IndHVACLight", uv_scale=1.5)
                _box_oriented(sc, sp[0], sp[1], yaw_deg, hu * 0.56, hv * 0.58, deck_y + 0.95, deck_y + 1.14, "IndTrimDark", uv_scale=1.0)
            for k in range(2):
                hu, hv = (2.4, 0.62) if k == 0 else (1.8, 0.55)
                sp = _try_place_roof_box(cx, cz, fp, placed, hu, hv, yaw_deg, margin=0.85)
                if sp is None:
                    break
                _box_oriented(sc, sp[0], sp[1], yaw_deg, hu, hv, deck_y + 0.02, deck_y + 0.36, "IndSkylight", uv_scale=1.0)
            sp = _try_place_roof_box(cx, cz, fp, placed, 0.42, 0.42, yaw_deg, margin=0.85)
            if sp is not None:
                _cyl_world(sc, sp[0], sp[1], deck_y - 0.05, deck_y + 0.88, 0.30, "GalvSteelDE", segs=6, cap_top=True)
            if area >= 1000.0:
                for k in range(2):
                    sp = _try_place_roof_box(cx, cz, fp, placed, 2.6, 1.15, yaw_deg, margin=0.9)
                    if sp is None:
                        break
                    _box_oriented(sc, sp[0], sp[1], yaw_deg, 2.6, 1.15, deck_y + 0.12, deck_y + 0.38, "IndSolarBlue", uv_scale=1.0)


def _add_curb_cut_apron(sc, fr, uc, pw, inner_d, outer_d, extra_u=1.6, cell=1.0, lift=0.030):
    """Flush granite driveway apron extending a street portal out toward the road with a
    curved/stepped curb-cut boundary: emits individual ground grid cells only where every
    corner/edge/centre sample is strictly off live GM_ASPHALT (0 road hits)."""
    u0, u1 = max(0.3, uc - pw * 0.5 - extra_u), min(float(fr["L"]) - 0.3, uc + pw * 0.5 + extra_u)
    d0, d1 = max(0.15, inner_d - 0.35), outer_d
    if d1 - d0 < 0.6 or u1 - u0 < 1.0:
        return 0
    nu = max(2, int(math.ceil((u1 - u0) / 1.8)))
    nd = max(2, int(math.ceil((d1 - d0) / cell)))
    emitted = 0
    for iu in range(nu):
        ua = u0 + (u1 - u0) * iu / nu
        ub = u0 + (u1 - u0) * (iu + 1) / nu
        for idp in range(nd):
            da = d0 + (d1 - d0) * idp / nd
            db = d0 + (d1 - d0) * (idp + 1) / nd
            pts = []
            clear = True
            for (uu, dd) in ((ua, da), (ub, da), (ub, db), (ua, db), (0.5 * (ua + ub), 0.5 * (da + db)),
                             (0.5 * (ua + ub), da), (0.5 * (ua + ub), db), (ua, 0.5 * (da + db)), (ub, 0.5 * (da + db))):
                p = _face_pt(fr, uu, 0.0, dd)
                wx, wz = p[0], p[2]
                if sc.is_asphalt(wx, wz):
                    clear = False
                    break
                for ox, oz in ((0.16, 0.16), (-0.16, 0.16), (0.16, -0.16), (-0.16, -0.16)):
                    if sc.is_asphalt(wx + ox, wz + oz):
                        clear = False
                        break
                if not clear:
                    break
                try:
                    yy = float(sample_road_or_ground_y_safe(sc.fsb, wx, wz)) + lift
                except Exception:
                    clear = False
                    break
                pts.append((wx, yy, wz))
            if not clear:
                continue
            # corner order: (ua,da), (ub,da), (ub,db), (ua,db) -> force_up handles winding
            c00 = _face_pt(fr, ua, 0.0, da); c10 = _face_pt(fr, ub, 0.0, da)
            c11 = _face_pt(fr, ub, 0.0, db); c01 = _face_pt(fr, ua, 0.0, db)
            ys = []
            for (px_, _py_, pz_) in (c00, c10, c11, c01):
                ys.append(float(sample_road_or_ground_y_safe(sc.fsb, px_, pz_)) + lift)
            _quad_world(sc, (c00[0], ys[0], c00[2]), (c10[0], ys[1], c10[2]),
                        (c11[0], ys[2], c11[2]), (c01[0], ys[3], c01[2]),
                        "granite_de", force_up=True, uv_scale=0.7)
            emitted += 1
    return emitted



def _add_bus_bay_rm(sc, cx, cz, ux, uz, length=14.0, width=2.4, lift=0.016):
    """RM_* dashed yellow bus-stop bay outline (parallel to road edge) flush on GM_ASPHALT.
    Only emits dashes whose 4 corners are all asphalt with flat road plane <= 0.30 m."""
    ul = math.hypot(ux, uz)
    if ul < 1e-6:
        return 0
    ux, uz = ux / ul, uz / ul
    vx, vz = -uz, ux
    dash_l, dash_g = 1.05, 0.55
    n_d = max(3, int(length / (dash_l + dash_g)))
    emitted = 0
    for side_v in (-width * 0.5, width * 0.5):
        for k in range(n_d):
            u0 = -length * 0.5 + k * (dash_l + dash_g)
            u1 = u0 + dash_l
            v0, v1 = side_v - 0.065, side_v + 0.065
            qs = [(cx + ux * u0 + vx * v0, cz + uz * u0 + vz * v0), (cx + ux * u0 + vx * v1, cz + uz * u0 + vz * v1),
                  (cx + ux * u1 + vx * v1, cz + uz * u1 + vz * v1), (cx + ux * u1 + vx * v0, cz + uz * u1 + vz * v0)]
            if not all(sc.fsb.has_asphalt(q[0], q[1]) for q in qs):
                continue
            ys = [float(sc.fsb.surface_y(q[0], q[1], mode="road")) + lift for q in qs]
            if max(ys) - min(ys) > 0.30:
                continue
            _quad_world(sc, (qs[0][0], ys[0], qs[0][1]), (qs[1][0], ys[1], qs[1][1]),
                        (qs[2][0], ys[2], qs[2][1]), (qs[3][0], ys[3], qs[3][1]),
                        "RM_BusBayYellowDE", force_up=True, uv_scale=0.6)
            emitted += 1
    return emitted


def _add_zebra_rm(sc, p0, p1, width=3.0):
    """RM_* zebra crossing stripes flush at +0.018 m above live GM_ASPHALT.
    Only emits boxes whose 4 corners are all on asphalt with road-plane flatness <= 0.30 m."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.5 or L > 18.0:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    stripe_w, gap = 0.50, 0.48
    n = max(2, int(width / (stripe_w + gap)))
    total = n * stripe_w + (n - 1) * gap
    start = -total * 0.5
    nu = max(1, int(math.ceil(L / 3.6)))
    emitted = 0
    for k in range(n):
        o0 = start + k * (stripe_w + gap)
        o1 = o0 + stripe_w
        for iu in range(nu):
            ua, ub = L * iu / nu, L * (iu + 1) / nu
            qs = [(x0 + ux * ua + vx * o0, z0 + uz * ua + vz * o0),
                  (x0 + ux * ua + vx * o1, z0 + uz * ua + vz * o1),
                  (x0 + ux * ub + vx * o1, z0 + uz * ub + vz * o1),
                  (x0 + ux * ub + vx * o0, z0 + uz * ub + vz * o0)]
            if not all(sc.fsb.has_asphalt(q[0], q[1]) for q in qs):
                continue
            ys = [float(sc.fsb.surface_y(q[0], q[1], mode="road")) + 0.018 for q in qs]
            if max(ys) - min(ys) > 0.30:
                continue
            # also sample midpoints for coverage safety
            mids = [(0.5 * (qs[0][0] + qs[2][0]), 0.5 * (qs[0][1] + qs[2][1])),
                    (0.5 * (qs[1][0] + qs[3][0]), 0.5 * (qs[1][1] + qs[3][1]))]
            if not all(sc.fsb.has_asphalt(m[0], m[1]) for m in mids):
                continue
            _quad_world(sc, (qs[0][0], ys[0], qs[0][1]), (qs[1][0], ys[1], qs[1][1]),
                        (qs[2][0], ys[2], qs[2][1]), (qs[3][0], ys[3], qs[3][1]),
                        "RM_ZebraWhiteDE", force_up=True, uv_scale=0.6)
            emitted += 1
    return emitted


def _pave_junction_corner(sc, cx, cz, radius=15.0, cell=1.25, margin=0.22, edge=0.12, lift=0.032,
                          dom_x0=None, dom_x1=None):
    """Curbside granite corner paving fan: emits flush granite_de grid cells over flat
    off-asphalt ground within `radius` of (cx, cz), where every corner, edge and margin
    sample is strictly clear of GM_ASPHALT (0 road hits, never crosses road lanes)."""
    ix0 = int(math.floor((cx - radius) / cell))
    ix1 = int(math.ceil((cx + radius) / cell))
    iz0 = int(math.floor((cz - radius) / cell))
    iz1 = int(math.ceil((cz + radius) / cell))
    emitted = 0
    _emitted_cells = []
    for ix in range(ix0, ix1):
        for iz in range(iz0, iz1):
            x0, x1 = ix * cell, (ix + 1) * cell
            z0, z1 = iz * cell, (iz + 1) * cell
            mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            if math.hypot(mx - cx, mz - cz) > radius:
                continue
            if dom_x0 is not None and mx < float(dom_x0):
                continue
            if dom_x1 is not None and mx >= float(dom_x1):
                continue
            clear = True
            ys = {}
            for iu in range(4):
                u = x0 + (x1 - x0) * iu / 3.0
                for iv in range(4):
                    v = z0 + (z1 - z0) * iv / 3.0
                    for ox, oz in ((0.0, 0.0), (margin, margin), (-margin, margin),
                                   (margin, -margin), (-margin, -margin), (edge, 0.0), (-edge, 0.0),
                                   (0.0, edge), (0.0, -edge)):
                        if sc.is_asphalt(u + ox, v + oz):
                            clear = False
                            break
                    if not clear:
                        break
                    if (iu in (0, 3)) and (iv in (0, 3)):
                        ys[(iu, iv)] = float(sample_road_or_ground_y_safe(sc.fsb, u, v)) + lift
                if not clear:
                    break
            if not clear:
                continue
            # 4 corners: (0,0),(3,0),(3,3),(0,3)
            _quad_world(sc,
                        (x0, ys[(0, 0)], z0), (x1, ys[(3, 0)], z0),
                        (x1, ys[(3, 3)], z1), (x0, ys[(0, 3)], z1),
                        "granite_de", force_up=True, uv_scale=0.7)
            emitted += 1
            _emitted_cells.append((ix, iz, x0, x1, z0, z1, ys, lift))
    # dark granite kerb ribbon edging along every road-facing boundary of the corner fan
    # (contiguous boundary cells merged into single continuous strips -> no overlapping wedges)
    cset = {(c[0], c[1]) for c in _emitted_cells}
    cmap = {(c[0], c[1]): c for c in _emitted_cells}
    kw = 0.20
    lift2 = lift + 0.014

    def _gy(a_, b_):
        return float(sample_road_or_ground_y_safe(sc.fsb, a_, b_)) + lift2

    # horizontal boundaries (top z1 with missing (0,+1), bottom z0 with missing (0,-1)): merge along ix
    for iz in sorted({c[1] for c in _emitted_cells}):
        for dz_, zsel, zoff in ((1, 1, -kw), (-1, 0, kw)):
            xs_ = sorted(ix for (ix, iz2) in cset if iz2 == iz and (ix, iz + dz_) not in cset)
            if not xs_:
                continue
            runs = []
            sta = xs_[0]; prv = xs_[0]
            for xv in xs_[1:]:
                if xv == prv + 1:
                    prv = xv
                else:
                    runs.append((sta, prv)); sta = prv = xv
            runs.append((sta, prv))
            for (a_ix, b_ix) in runs:
                xa = a_ix * cell
                xb = (b_ix + 1) * cell
                zt = zsel * cell
                zb = zt + zoff
                _quad_world(sc,
                            (xa, _gy(xa, zt), zt), (xb, _gy(xb, zt), zt),
                            (xb, _gy(xb, zb), zb), (xa, _gy(xa, zb), zb),
                            "plinth_dark_de", force_up=True, uv_scale=0.8)
    # vertical boundaries (right x1 with missing (+1,0), left x0 with missing (-1,0)): merge along iz
    for ix in sorted({c[0] for c in _emitted_cells}):
        for dx_, xsel, xoff in ((1, 1, -kw), (-1, 0, kw)):
            zs_ = sorted(iz for (ix2, iz) in cset if ix2 == ix and (ix + dx_, iz) not in cset)
            if not zs_:
                continue
            runs = []
            sta = zs_[0]; prv = zs_[0]
            for zv in zs_[1:]:
                if zv == prv + 1:
                    prv = zv
                else:
                    runs.append((sta, prv)); sta = prv = zv
            runs.append((sta, prv))
            for (a_iz, b_iz) in runs:
                za = a_iz * cell
                zb = (b_iz + 1) * cell
                xf = xsel * cell
                xb = xf + xoff
                _quad_world(sc,
                            (xf, _gy(xf, za), za), (xf, _gy(xf, zb), zb),
                            (xb, _gy(xb, zb), zb), (xb, _gy(xb, za), za),
                            "plinth_dark_de", force_up=True, uv_scale=0.8)
    # light outer border ring + thin granite rim curb, emitted PER CELL so each strip
    # conforms to local terrain (no long sloped strips that would float over dips)
    bw_ = 0.34
    rc_w = 0.20
    lift3 = lift + 0.014
    lift4 = lift + 0.020

    def _emit_strip(q0, q1, q2, q3, mat, lf):
        """q0..q3 are (x,z) corners; sample ground at each corner + midpoint."""
        pts = [q0, q1, q2, q3]
        mx = sum(p[0] for p in pts) * 0.25
        mz = sum(p[1] for p in pts) * 0.25
        if sc.is_asphalt(mx, mz):
            return 0
        if any(sc.is_asphalt(p[0], p[1]) for p in pts):
            return 0
        ys = [float(sample_road_or_ground_y_safe(sc.fsb, p[0], p[1])) + lf for p in pts]
        ym = float(sample_road_or_ground_y_safe(sc.fsb, mx, mz)) + lf
        # if local terrain variation across the strip exceeds 0.9 m, skip (slope/step)
        if max(ys + [ym]) - min(ys + [ym]) > 0.45:
            return 0
        _quad_world(sc, (q0[0], ys[0], q0[1]), (q1[0], ys[1], q1[1]),
                    (q2[0], ys[2], q2[1]), (q3[0], ys[3], q3[1]),
                    mat, force_up=True, uv_scale=0.8)
        return 1

    for (ix, iz, x0, x1, z0, z1, ys, lf) in _emitted_cells:
        for (dx_, dz_) in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            if (ix + dx_, iz + dz_) in cset:
                continue
            if dx_ != 0:
                xf = x0 if dx_ < 0 else x1
                sgn = -1.0 if dx_ < 0 else 1.0
                # cobble blend strip from cell edge outward bw_
                xb = xf + sgn * bw_
                _emit_strip((xf, z0), (xf, z1), (xb, z1), (xb, z0), "cobble_cool_de", lift3)
                # dark granite-coloured rim strip (plinth_dark_de, per-cell slope-guarded)
                xr = xf + sgn * (bw_ + rc_w)
                _emit_strip((xb, z0), (xb, z1), (xr, z1), (xr, z0), "plinth_dark_de", lift4)
            else:
                zf = z0 if dz_ < 0 else z1
                sgn = -1.0 if dz_ < 0 else 1.0
                zb = zf + sgn * bw_
                _emit_strip((x0, zf), (x1, zf), (x1, zb), (x0, zb), "cobble_cool_de", lift3)
                zr = zf + sgn * (bw_ + rc_w)
                _emit_strip((x0, zb), (x1, zb), (x1, zr), (x0, zr), "plinth_dark_de", lift4)

    return emitted


def _add_bollard(sc, wx, wz, gy, mat="IndBollardYellow"):
    """Yellow safety bollard (1 box + 2 dark reflective ribbon quads = 28 verts vs 48)."""
    _box_oriented(sc, wx, wz, 0.0, 0.075, 0.075, gy - 0.10, gy + 0.24, mat, uv_scale=1.0)
    for (y0_, y1_, mt) in ((gy + 0.24, gy + 0.62, mat), (gy + 0.62, gy + 0.76, "IndTrimDark"), (gy + 0.76, gy + 0.90, mat)):
        _quad_world(sc, (wx - 0.075, y0_, wz - 0.075), (wx + 0.075, y0_, wz - 0.075),
                    (wx + 0.075, y1_, wz - 0.075), (wx - 0.075, y1_, wz - 0.075), mt, outward_w=(0.0, 0.0, -1.0), uv_scale=1.0)
        _quad_world(sc, (wx - 0.075, y0_, wz + 0.075), (wx + 0.075, y0_, wz + 0.075),
                    (wx + 0.075, y1_, wz + 0.075), (wx - 0.075, y1_, wz + 0.075), mt, outward_w=(0.0, 0.0, 1.0), uv_scale=1.0)
        _quad_world(sc, (wx - 0.075, y0_, wz - 0.075), (wx - 0.075, y0_, wz + 0.075),
                    (wx - 0.075, y1_, wz + 0.075), (wx - 0.075, y1_, wz - 0.075), mt, outward_w=(-1.0, 0.0, 0.0), uv_scale=1.0)
        _quad_world(sc, (wx + 0.075, y0_, wz - 0.075), (wx + 0.075, y0_, wz + 0.075),
                    (wx + 0.075, y1_, wz + 0.075), (wx + 0.075, y1_, wz - 0.075), mt, outward_w=(1.0, 0.0, 0.0), uv_scale=1.0)
    return True


def _prop_gy(sc, cx, cz, r):
    try:
        gy = float(footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=r))
    except Exception:
        gy = float(sc.fsb.hgt_at(cx, cz))
    try:
        for k in range(8):
            a = math.tau * k / 8.0
            gy = min(gy, float(sc.fsb.surface_y(cx + math.cos(a) * r, cz + math.sin(a) * r, mode="max_ground")))
    except Exception:
        pass
    return gy - 0.02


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
