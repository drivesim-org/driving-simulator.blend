#!/usr/bin/env python3
"""KS-088 - Bettenhausen Ost / Gartenstadt Eichwald (Cycle 2 builder)

Cycle 2 upgrades (addressing Cycle 1 critique):
  - Split into 8 disjoint <= 2.20 MiB GLBs (2 rows x 4 cols) covering the whole loaded FSB:
      n1 ks088_n1_gewerbe_west     x 9600..10065  z -6700..-5940  Dresdener Str commercial west
      n2 ks088_n2_gewerbe_mitte    x 10065..10405 z -6700..-5940  Werkstatt / Wyndham / Gewerbe
      n3 ks088_n3_eichwald_mitte_n x 10405..10680 z -6700..-5940  Gartenstadt Mitte Nord
      n4 ks088_n4_eichwald_ost_n   x 10680..10979 z -6700..-5940  Gartenstadt Ost + Wichtelbrunnenbad
      s1 ks088_s1_eichwald_west_s  x 9600..10065  z -5940..-5300  Gartenstadt West / Lasertag
      s2 ks088_s2_eichwald_mitte_s x 10065..10405 z -5940..-5300  Gartenstadt Mitte Sued
      s3 ks088_s3_kirche_schule_s  x 10405..10680 z -5940..-5300  Jakobuskirche / Schule / Turnhalle
      s4 ks088_s4_eichwald_ost_s   x 10680..10979 z -5940..-5300  Gartenstadt Ost Sued
  - Full polygon-matched coverage (~1300+ of 1409 deduped GT buildings) using compact
    custom shells/windows so every sub-block stays <= 2.20 MiB.
  - True LoD2 heights preserved; OSM 10.65 m fallback replaced with realistic varied
    garden-suburb heights (bungalow / 1.5-story / 2-story mix) + commercial overrides.
  - All named sites placed on their exact OSM polygons (Rewe, ehem. Bahr Baumarkt, Wyndham
    Garden, Musikpark A7, dm, Netto, Cafe Del Sol, Kasseler Werkstatt, SMA Geb.65, Schule,
    Turnhalle, Kindergarten, Wichtelbrunnenbad, Hessisches Amt, etc.), plus:
      * Jakobuskirche bespoke sandstone bell tower + slate spire + cross
      * SMA-Parkhaus clipped eastern multi-bay elevated parking deck (x 9606..9710)
  - Mixed residential architecture: pastel plaster palette, gable/hip/half-hip/cross-gable
    roofs, clay/slate mix, chimneys, dormers, balconies, entry doors, cornices.
  - 200+ mixed native trees (linden/oak/birch/conifer), trimmed alphaMode=MASK hedges,
    driveway aprons, curbs/sidewalks/crosswalks, NVV stops/pylons/shelters, benches,
    planters, bollards, postboxes, recycling banks, parking meters, StVO signs, lamps.
  - All geometry strictly inside x <= 10979.2 (eastern x>=11000 strip has no FSB tile 422).

Strictly ASCII / English (0 Cyrillic). Never bakes 3D trees into GLB.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

# Pre-import Blender-native Python C extensions before ksh prepends venv site-packages
try:
    import PIL
    from PIL import Image, ImageDraw, ImageFont  # noqa: F401
except Exception:
    pass
try:
    import numpy  # noqa: F401
except Exception:
    pass

for p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de
import mapkit.core as _mk_core
import mapkit.furniture_de as _mk_furn

SECTOR_ID = "KS-088"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-088"
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"

# Loaded sector world bounds: strictly x <= 10979.2 < 10980 (east strip x>=11000 has no FSB tile)
WORLD_BOUNDS = (9600.0, 10979.2, -6700.0, -5300.0)

# Cycle 3 per-block vertex-budget tiers (derived from Cycle 2 GLB headroom):
#   deep_street: 1=all street-facing floors, 2=idx%2 street, 3=idx%3 street, 0=off
#   deep_all:    1=idx%2 all faces, 2=idx%3, 3=idx%4, 0=off
#   dormer/chim: divisor (smaller = more dormers/chimneys)
#   roof_det:    2=idx%2 gutters/downpipes, 3=idx%3, 0=off
BLOCK_TIERS = {
    "n1": {"deep_street": 0, "deep_all": 0, "dormer": 6, "chim": 5, "roof_det": 5},
    "n2": {"deep_street": 80, "deep_all": 0, "dormer": 16, "chim": 12, "roof_det": 9},
    "n3": {"deep_street": 14, "deep_all": 40, "dormer": 7, "chim": 6, "roof_det": 4},
    "n4": {"deep_street": 14, "deep_all": 34, "dormer": 5, "chim": 5, "roof_det": 4},
    "s1": {"deep_street": 20, "deep_all": 0, "dormer": 12, "chim": 8, "roof_det": 4},
    "s2": {"deep_street": 40, "deep_all": 0, "dormer": 6, "chim": 5, "roof_det": 3},
    "s3": {"deep_street": 5, "deep_all": 18, "dormer": 5, "chim": 4, "roof_det": 3},
    "s4": {"deep_street": 18, "deep_all": 36, "dormer": 8, "chim": 6, "roof_det": 4},
}


WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "plaster_cream_de",
    "PlasterSageDE", "plaster_warm_de", "PlasterRoseDE", "plaster_grey_de",
    "brick_red_de", "brick_sand_de", "PlasterSlateBlueDE", "plaster_cream_de",
]
FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]

# Named commercial / civic overrides (substring match on lowercase name)
NAMED_H = [
    ("rewe", 9.6), ("bahr", 10.6), ("musikpark", 10.2), ("wyndham", 18.5),
    ("kasseler werkstatt", 9.8), ("wichtelbrunnen", 8.8), ("jakobuskirche", 12.8),
    ("turnhalle", 8.6), ("dm", 8.4), ("netto", 6.6), ("cafe del sol", 6.4),
    ("hessisches amt", 10.4), ("asb rettungswache", 9.2), ("schule", 9.6),
    ("kindergarten", 7.0), ("sonepar", 8.8), ("euromaster", 8.2),
    ("stahlgruber", 8.4), ("reifen.com", 7.6), ("kersting", 8.6),
    ("mcdonald", 6.2), ("phoenix wok", 7.2), ("landwehr", 8.2),
    ("emmeluth", 7.4), ("sachverstaendigen", 7.0), ("vermessungsbuero", 8.2),
    ("lasertag", 8.4), ("pwk", 8.6), ("sma gebaeude 65", 8.6), ("sma geb", 8.6),
]

# Sign textures: (substring key, text, bg_rgb, fg_rgb)
SIGN_SPECS = [
    ("rewe", "REWE", (198, 26, 28), (250, 250, 248)),
    ("bahr", "BAUMARKT", (232, 116, 14), (252, 252, 252)),
    ("musikpark", "MUSIKPARK A7", (22, 22, 26), (255, 96, 28)),
    ("wyndham", "WYNDHAM GARDEN", (18, 52, 100), (242, 242, 240)),
    ("kasseler werkstatt", "KASSELER WERKSTATT", (62, 64, 68), (248, 248, 246)),
    ("cafe del sol", "CAFE DEL SOL", (150, 38, 30), (255, 236, 208)),
    ("hessisches amt", "HESSISCHES AMT", (46, 56, 76), (244, 246, 248)),
    ("sma gebaeude 65", "SMA", (36, 66, 124), (246, 246, 248)),
    ("dm", "dm", (16, 82, 146), (250, 250, 250)),
    ("netto", "NETTO", (248, 204, 16), (206, 24, 24)),
    ("sonepar", "SONEPAR", (196, 22, 30), (250, 250, 248)),
    ("euromaster", "EUROMASTER", (236, 118, 12), (250, 250, 248)),
    ("stahlgruber", "STAHLGRUBER", (18, 90, 52), (250, 250, 248)),
    ("reifen.com", "REIFEN.COM", (248, 200, 16), (22, 22, 24)),
    ("phoenix wok", "PHOENIX WOK", (138, 22, 20), (255, 222, 84)),
    ("mcdonald", "MCDONALD'S", (194, 22, 22), (250, 208, 20)),
    ("kersting", "KERSTING", (22, 60, 138), (248, 248, 250)),
    ("wichtelbrunnen", "WICHTELBRUNNENBAD", (18, 104, 152), (250, 252, 254)),
    ("schule", "SCHULE AM EICHWAELDCHEN", (56, 76, 106), (250, 250, 250)),
    ("turnhalle", "TURNHALLE", (56, 76, 106), (250, 250, 250)),
    ("lasertag", "LASERTAG", (26, 26, 32), (236, 52, 40)),
    ("vermessungsbuero", "VERMESSUNGSBUERO", (44, 66, 96), (244, 246, 248)),
    ("pwk", "PWK", (34, 62, 110), (244, 246, 248)),
    ("landwehr", "LANDWEHR + SCHULTZ", (46, 76, 112), (246, 246, 248)),
    ("emmeluth", "EMMELUTH", (188, 44, 36), (250, 250, 248)),
    ("sachverstaendigen", "SACHVERSTAENDIGEN", (60, 64, 70), (244, 244, 244)),
    ("asb", "ASB RETTUNGSWACHE", (208, 54, 24), (250, 250, 248)),
]


# CYCLE4_DATA_START
# Cycle 4: commercial storefronts, stop furniture, Beuys steles, hero house extras
BOX_SIGNS = {
    'n1_b001': ('REWE', (198, 26, 28), (250, 250, 248)),
    'n1_b000': ('BAUMARKT', (232, 116, 14), (252, 252, 252)),
    'n1_b007': ('SMA', (36, 66, 124), (246, 246, 248)),
    'n1_b002': ('MUSIKPARK A7', (22, 22, 26), (255, 96, 28)),
    'n1_b003': ('NETTO', (248, 204, 16), (206, 24, 24)),
    'n1_b011': ('dm', (16, 82, 146), (250, 250, 250)),
    'n1_b009': ('HESSISCHES AMT', (46, 56, 76), (244, 246, 248)),
    'n1_b008': ('PWK', (34, 62, 110), (244, 246, 248)),
    'n1_b032': ('EINKAUFSZENTRUM', (36, 76, 124), (248, 248, 246)),
    'n1_b064': ('GAERTNEREI OMONSKY', (22, 96, 54), (250, 250, 246)),
    'n2_b001': ('WYNDHAM GARDEN', (18, 52, 100), (242, 242, 240)),
    'n2_b000': ('KASSELER WERKSTATT', (62, 64, 68), (248, 248, 246)),
    'n2_b002': ('PHOENIX WOK', (138, 22, 20), (255, 222, 84)),
    'n2_b003': ('SONEPAR', (196, 22, 30), (250, 250, 248)),
    'n2_b004': ('CAFE DEL SOL', (150, 38, 30), (255, 236, 208)),
    'n2_b023': ('EE HOTEL', (32, 54, 92), (248, 248, 246)),
    'n2_b048': ('MOELLERS BAECKEREI', (118, 62, 28), (252, 244, 226)),
    'n2_b072': ('ZUM OSTERHOLZ', (66, 92, 44), (250, 248, 236)),
    'n2_b034': ('HOTEL + CAFE AM EICHWALD', (108, 70, 34), (252, 248, 236)),
    's1_b000': ('LASERTAG', (26, 26, 32), (236, 52, 40)),
    's1_b016': ('TIERKLINIK', (38, 112, 118), (248, 250, 250)),
    's1_b106': ('HAARSTUDIO', (112, 58, 86), (250, 246, 248)),
    's1_b079': ('HERTRAMPF RACING', (28, 28, 34), (246, 196, 28)),
    's2_b038': ('LISTINGER BAUERNLADEN', (74, 98, 44), (252, 250, 236)),
    's3_b044': ('AUDIOVALVE', (34, 38, 48), (238, 164, 48)),
    's3_b126': ('SALON SCHAEFER', (92, 40, 60), (252, 244, 248)),
    's4_b116': ('KIOSK', (148, 34, 30), (252, 248, 240)),
    'n4_b001': ('VERMESSUNGSBUERO', (44, 66, 96), (244, 246, 248)),
}

# Cycle 4 validated commercial storefront items keyed by collision-box id: (tenant, [(kind, edge, uc, width, depth), ...])
STOREFRONTS = {
    'n1_b001': ('Rewe', [['portal', 0, 29.9, 5.4, 1.0], ['portal', 0, 56.3, 4.6, 0.85], ['portal', 6, 14.3, 4.4, 0.85], ['load', 1, 13.8, 3.4, 1.4], ['glaze', 0, 11.0, 6.0, 0.3], ['glaze', 0, 43.0, 5.0, 0.3], ['glaze', 0, 68.2, 4.6, 0.3], ['glaze', 6, 22.8, 4.8, 0.3]]),
    'n1_b000': ('Bahr', [['portal', 0, 86.4, 4.6, 0.85], ['portal', 2, 21.2, 4.0, 0.8], ['portal', 3, 14.7, 3.6, 0.8], ['load', 6, 37.5, 3.8, 1.25], ['load', 6, 94.0, 3.8, 1.25], ['load', 6, 146.8, 3.8, 1.25], ['glaze', 0, 25.0, 6.0, 0.3], ['glaze', 0, 55.8, 5.5, 0.3], ['glaze', 0, 119.8, 5.5, 0.3], ['glaze', 2, 9.7, 5.0, 0.3], ['glaze', 3, 15.3, 5.0, 0.3], ['glaze', 5, 9.4, 4.4, 0.3]]),
    'n1_b007': ('SMA', [['portal', 1, 13.4, 5.0, 1.0], ['portal', 2, 12.4, 4.6, 0.9], ['load', 3, 9.1, 3.6, 1.15], ['load', 4, 13.6, 3.8, 1.25], ['glaze', 5, 15.3, 5.0, 0.3], ['glaze', 4, 6.0, 4.0, 0.3], ['glaze', 1, 22.4, 4.0, 0.3], ['glaze', 2, 21.2, 4.0, 0.3]]),
    'n1_b002': ('Musikpark', [['portal', 1, 22.2, 5.2, 1.15], ['portal', 8, 12.5, 4.8, 1.0], ['load', 3, 22.7, 3.8, 1.25], ['glaze', 2, 12.3, 4.6, 0.3], ['glaze', 5, 9.1, 4.6, 0.3], ['glaze', 1, 8.9, 5.0, 0.3], ['glaze', 1, 35.3, 5.0, 0.3]]),
    'n1_b003': ('Netto', [['portal', 2, 18.7, 5.2, 1.1], ['portal', 6, 16.5, 4.8, 1.0], ['load', 1, 21.4, 3.6, 1.25], ['glaze', 5, 14.3, 4.6, 0.3], ['glaze', 1, 25.7, 5.0, 0.3], ['glaze', 1, 10.9, 5.0, 0.3]]),
    'n1_b011': ('dm', [['portal', 12, 14.6, 5.0, 1.0], ['portal', 13, 14.5, 4.8, 1.0], ['load', 0, 13.9, 3.6, 1.25], ['glaze', 12, 5.5, 4.6, 0.3], ['glaze', 12, 23.9, 4.6, 0.3], ['glaze', 13, 5.8, 4.4, 0.3], ['glaze', 13, 22.6, 4.4, 0.3]]),
    'n1_b009': ('HessAmt', [['portal', 1, 12.5, 4.8, 1.0], ['portal', 4, 12.4, 4.6, 0.9], ['glaze', 3, 14.7, 5.4, 0.3], ['glaze', 5, 10.9, 5.0, 0.3], ['glaze', 0, 10.4, 4.8, 0.3]]),
    'n1_b008': ('PWK', [['portal', 5, 10.9, 4.8, 1.0], ['portal', 6, 10.4, 4.6, 0.9], ['load', 1, 9.1, 3.6, 1.25], ['glaze', 3, 8.3, 4.6, 0.3], ['glaze', 5, 4.2, 4.4, 0.3], ['glaze', 6, 17.0, 4.4, 0.3]]),
    'n1_b032': ('Einkaufszentrum', [['portal', 0, 25.5, 5.4, 1.1], ['portal', 2, 19.7, 5.0, 1.0], ['load', 1, 18.8, 3.8, 1.25], ['glaze', 0, 10.3, 5.4, 0.3], ['glaze', 0, 41.9, 5.4, 0.3], ['glaze', 2, 8.9, 5.0, 0.3], ['glaze', 2, 30.9, 5.0, 0.3]]),
    'n1_b064': ('Gaertnerei', [['portal', 1, 9.5, 4.4, 0.8], ['glaze', 3, 9.7, 5.0, 0.3], ['glaze', 0, 7.0, 4.4, 0.3]]),
    'n2_b001': ('Wyndham', [['portal', 7, 20.8, 5.6, 1.35], ['portal', 1, 15.2, 4.6, 0.9], ['glaze', 5, 11.0, 6.0, 0.3], ['glaze', 5, 29.0, 5.0, 0.3], ['glaze', 7, 32.5, 5.0, 0.3], ['glaze', 7, 7.3, 5.0, 0.3], ['glaze', 1, 6.3, 4.6, 0.3], ['glaze', 1, 24.3, 4.6, 0.3]]),
    'n2_b000': ('KasselerWerkstatt', [['portal', 17, 10.5, 4.8, 1.0], ['portal', 2, 24.1, 5.0, 1.0], ['portal', 4, 11.1, 4.4, 0.9], ['load', 6, 11.3, 4.0, 1.25], ['load', 6, 25.6, 4.0, 1.25], ['glaze', 2, 7.7, 5.0, 0.3], ['glaze', 2, 40.9, 5.0, 0.3], ['glaze', 16, 10.1, 5.0, 0.3], ['glaze', 11, 7.5, 4.6, 0.3], ['glaze', 4, 11.1, 4.6, 0.3], ['glaze', 17, 17.3, 4.2, 0.3]]),
    'n2_b002': ('Phoenix', [['portal', 2, 10.5, 4.8, 1.0], ['portal', 4, 15.0, 5.0, 1.0], ['load', 0, 12.8, 3.8, 1.25], ['glaze', 1, 14.9, 5.0, 0.3], ['glaze', 5, 9.8, 4.4, 0.3], ['glaze', 4, 6.3, 4.6, 0.3], ['glaze', 4, 23.9, 4.6, 0.3]]),
    'n2_b003': ('Sonepar', [['portal', 1, 12.9, 4.8, 1.0], ['portal', 0, 8.3, 4.4, 0.9], ['load', 4, 10.8, 3.8, 1.25], ['glaze', 3, 5.4, 4.4, 0.3], ['glaze', 1, 5.1, 4.6, 0.3], ['glaze', 1, 20.3, 4.6, 0.3]]),
    'n2_b004': ('CafeDelSol', [['portal', 8, 5.9, 4.4, 1.1], ['portal', 4, 7.5, 4.4, 1.0], ['glaze', 1, 4.5, 4.2, 0.4], ['glaze', 4, 3.2, 4.0, 0.35], ['glaze', 4, 12.0, 4.0, 0.35]]),
    'n2_b023': ('EEHotel', [['portal', 3, 10.5, 4.8, 1.0], ['portal', 17, 14.5, 4.8, 1.0], ['load', 13, 4.7, 3.6, 1.1], ['glaze', 2, 15.7, 5.0, 0.3], ['glaze', 1, 9.4, 4.4, 0.3], ['glaze', 3, 4.3, 4.6, 0.3], ['glaze', 3, 16.7, 4.6, 0.3]]),
    'n2_b048': ('Moeller', [['portal', 1, 9.4, 4.2, 1.0], ['glaze', 3, 9.6, 4.8, 0.4], ['glaze', 2, 5.2, 4.0, 0.3], ['glaze', 1, 4.0, 4.0, 0.3]]),
    'n2_b072': ('ZumOsterholz', [['portal', 0, 6.5, 4.0, 1.0], ['glaze', 2, 4.1, 4.2, 0.4], ['glaze', 2, 9.3, 3.6, 0.35]]),
    'n2_b034': ('HotelCafe', [['portal', 0, 11.4, 4.2, 1.0], ['glaze', 2, 6.9, 4.2, 0.35], ['glaze', 2, 16.1, 4.0, 0.35]]),
    's1_b000': ('Lasertag', [['portal', 3, 18.3, 5.2, 1.1], ['portal', 1, 18.4, 4.8, 1.0], ['glaze', 3, 7.3, 5.0, 0.3], ['glaze', 3, 28.9, 5.0, 0.3], ['glaze', 2, 9.6, 4.8, 0.3], ['glaze', 6, 18.5, 5.0, 0.3]]),
    's1_b016': ('Tierklinik', [['portal', 5, 9.1, 4.4, 1.0], ['portal', 4, 6.2, 4.2, 0.9], ['glaze', 0, 8.3, 4.6, 0.3], ['glaze', 1, 4.8, 4.0, 0.3], ['glaze', 3, 4.3, 3.8, 0.3]]),
    's1_b106': ('Haarstudio', [['portal', 1, 4.3, 3.8, 0.9], ['glaze', 2, 4.1, 4.2, 0.3], ['glaze', 0, 4.3, 3.8, 0.3]]),
    's1_b079': ('Hertrampf', [['portal', 1, 6.0, 4.6, 1.0], ['glaze', 3, 6.0, 4.8, 0.3], ['glaze', 0, 4.3, 3.8, 0.3]]),
    's2_b038': ('Listinger', [['portal', 4, 6.5, 4.0, 1.0], ['glaze', 5, 6.0, 4.8, 0.35], ['glaze', 0, 3.7, 4.2, 0.3], ['glaze', 0, 8.9, 4.0, 0.3]]),
    's3_b044': ('Audiovalve', [['portal', 3, 6.5, 4.0, 0.9], ['glaze', 2, 7.5, 4.6, 0.3], ['glaze', 5, 4.3, 3.8, 0.3], ['glaze', 3, 2.9, 4.2, 0.3]]),
    's3_b126': ('SalonSchaefer', [['portal', 2, 5.4, 3.4, 0.8], ['glaze', 0, 2.9, 3.4, 0.3]]),
    's4_b116': ('Kiosk', [['portal', 0, 5.3, 4.0, 1.0], ['glaze', 2, 5.3, 4.2, 0.35], ['glaze', 1, 4.3, 3.8, 0.3]]),
    'n4_b001': ('Vermessung', [['portal', 0, 10.7, 4.4, 1.0], ['glaze', 2, 8.2, 4.4, 0.35], ['glaze', 1, 4.8, 4.0, 0.3]]),
}

# Cycle 4 live-validated NVV bus-stop furniture (shelter center, yaw deg, bays, bench + furniture yaw, planter, schedule board, pylons)
STOP_FURN = {
    'Bettenh': dict(bk='n1', cx=9877.5, cz=-6529.05, yaw=151.3, bays=2, bench=(9877.51, -6530.4), byaw=151.3, planter=(9879.56, -6529.3), board=(9874.34, -6530.03), pylons=[(9866.5, -6535.3), (9888.4, -6513.3)]),
    'Hagen': dict(bk='n1', cx=9726.55, cz=-6355.7, yaw=118.5, bays=2, bench=(9725.76, -6354.51), byaw=118.5, planter=(9724.39, -6356.35), board=(9725.58, -6358.86), pylons=[(9741.2, -6349.6), (9716.4, -6366.9)]),
    'Osterholz': dict(bk='n2', cx=10160.71, cz=-6364.29, yaw=153.0, bays=2, bench=(10160.24, -6362.94), byaw=153.0, planter=(10158.65, -6363.99), board=(10157.85, -6366.27), pylons=[(10161.4, -6374.1), (10162.88, -6362.27)]),
    'Dahl2': dict(bk='n3', cx=10590.0, cz=-6247.1, yaw=1.0, bays=2, bench=(10590.39, -6245.65), byaw=1.0, planter=(10587.88, -6245.89), board=(10593.6, -6247.16), pylons=[(10575.6, -6235.3), (10632.7, -6263.8)]),
    'Dahl1': dict(bk='n3', cx=10604.1, cz=-6247.5, yaw=2.2, bays=1, bench=(10604.49, -6246.05), byaw=2.2, planter=(10606.1, -6247.5), board=(10607.7, -6247.64), pylons=[(10603.1, -6245.77)]),
    'Umbach': dict(bk='s1', cx=9681.8, cz=-5887.4, yaw=165.8, bays=2, bench=(9681.8, -5885.9), byaw=165.8, planter=(9681.71, -5888.98), board=(9678.31, -5888.28), pylons=[(9668.1, -5886.8), (9691.6, -5893.9)]),
    'GecksW': dict(bk='s1', cx=10027.4, cz=-5812.8, yaw=165.9, bays=2, bench=(10027.4, -5811.3), byaw=165.9, planter=(10027.31, -5814.38), board=(10023.91, -5813.68), pylons=[(10025.4, -5812.05), (10030.46, -5812.65)]),
    'Gecks': dict(bk='s2', cx=10070.2, cz=-5792.4, yaw=166.5, bays=2, bench=(10070.2, -5790.9), byaw=166.5, planter=(10068.03, -5791.15), board=(10066.7, -5793.24), pylons=[(10109.9, -5780.5), (10073.65, -5792.19)]),
    'Rasteb': dict(bk='s2', cx=10382.8, cz=-5717.8, yaw=166.5, bays=2, bench=(10382.8, -5716.3), byaw=166.5, planter=(10380.63, -5716.55), board=(10379.3, -5718.64), pylons=[(10389.5, -5713.2), (10386.25, -5717.59)]),
    'RasteFwd': dict(bk='s3', cx=10415.25, cz=-5720.49, yaw=166.5, bays=2, bench=(10415.25, -5718.99), byaw=166.5, planter=(10415.16, -5722.07), board=(10411.75, -5721.33), pylons=[(10418.7, -5720.28), (10414.05, -5718.8)]),
    'Stellb': dict(bk='s3', cx=10616.8, cz=-5669.1, yaw=166.1, bays=2, bench=(10616.8, -5670.6), byaw=166.1, planter=(10618.97, -5670.35), board=(10613.31, -5669.96), pylons=[(10604.3, -5672.3), (10619.86, -5668.96)]),
    'GartS': dict(bk='s4', cx=10893.22, cz=-5571.7, yaw=74.7, bays=2, bench=(10891.47, -5571.7), byaw=74.7, planter=(10892.22, -5573.87), board=(10894.42, -5575.17), pylons=[(10895.09, -5572.59), (10892.1, -5568.96)]),
    'GartE': dict(bk='s4', cx=10959.8, cz=-5505.2, yaw=179.6, bays=2, bench=(10960.19, -5503.75), byaw=179.6, planter=(10958.03, -5503.43), board=(10956.2, -5505.05), pylons=[(10959.74, -5506.34), (10962.8, -5504.58)]),
}

BEUYS_STELES = {
    'n1': [(10000.57, -6355.6), (9905.94, -6342.47), (9705.0, -6515.61)],
    'n2': [(10213.54, -6163.19), (10191.32, -6251.14), (10399.7, -6259.05), (10297.5, -6273.5), (10108.57, -6436.78)],
    'n3': [(10628.3, -6214.55)],
    's3': [(10648.53, -5812.48)],
}

# Hero residential houses: gt id -> (box_id, [(ei, uc, width, depth), ...] porches, [(ei, uc, width, depth, floor), ...] balconies)
HERO_HOUSES = {
    'way/298414433': ('s3_b078', [(1, 4.7, 3.3, 1.55)], [(1, 4.7, 2.8, 1.15, 1)]),
    'way/298414303': ('s2_b057', [(0, 5.3, 3.3, 1.55)], [(0, 5.3, 2.8, 1.15, 1), (0, 5.3, 2.8, 1.15, 2)]),
    'way/298414603': ('s2_b054', [(1, 6.2, 3.4, 1.6)], []),
    'way/298414248': ('n3_b198', [(4, 3.9, 3.3, 1.55)], [(4, 3.9, 2.8, 1.15, 1)]),
    'way/298414575': ('s3_b105', [(2, 5.8, 3.3, 1.55)], [(2, 5.8, 2.8, 1.15, 1)]),
    'way/298305275': ('s4_b106', [(2, 4.4, 3.3, 1.55)], [(2, 4.4, 2.8, 1.15, 1)]),
}
# CYCLE4_DATA_END

# CYCLE5_DATA_START
# Cycle 5: single centered brand signs + neutral fascia strips, forecourt life, Gothic nave,
# 3D ribbon mullions + parapet coping, roof shade variants, continuous joined hedge/fence runs.

# Per-block cap on 3D upper-ribbon mullion fins (keeps every GLB <= 2.18 MiB)
C5_MULLION_CAP = {"n1": 0, "n2": 0, "n3": 0, "n4": 24, "s1": 22, "s2": 0, "s3": 42, "s4": 0}

# 2-3 neighbourhood fascia brand signs placed on n3 street-facing buildings
C5_N3_SIGNS = [
    ("n3_b000", 6, "GAERTNEREI EICHWALD", (24, 92, 52), (250, 250, 244)),
    ("n3_b011", 1, "CAFE DAHLHEIMER WEG", (116, 66, 32), (252, 246, 232)),
    ("n3_b003", 5, "FLORISTIK EICHWALD", (52, 84, 62), (246, 248, 240)),
]

# Cycle 5 forecourt dressing sites: block -> list of dicts anchored to storefront box + edge
#   kind: "island" (kerbed planted island), "corral" (trolley corral), "pots" (planter pots + StVO)
C5_FORECOURT = {
    "n1": [
        dict(kind="island", box="n1_b001", ei=1, uc=13.8, d=11.0, yaw=0.0, length=6.4, width=2.2),
        dict(kind="island", box="n1_b000", ei=2, uc=19.5, d=11.5, yaw=0.0, length=7.0, width=2.2),
        dict(kind="corral", box="n1_b001", ei=1, uc=21.0, d=11.5, yaw=0.0),
        dict(kind="pots", box="n1_b001", ei=3, uc=16.0, d=11.0),
        dict(kind="pots", box="n1_b000", ei=3, uc=15.0, d=11.5),
        dict(kind="stvo", box="n1_b001", ei=1, uc=6.0, d=9.5, yaw=0.0, code="Z274-30"),
        dict(kind="stvo", box="n1_b000", ei=2, uc=8.0, d=9.0, yaw=0.0, code="Z274-30"),
    ],
    "n2": [
        dict(kind="island", box="n2_b001", ei=7, uc=28.5, d=6.0, yaw=0.0, length=7.0, width=2.2),
        dict(kind="island", box="n2_b000", ei=2, uc=12.6, d=6.0, yaw=0.0, length=7.0, width=2.2),
        dict(kind="corral", box="n2_b001", ei=7, uc=14.0, d=6.0, yaw=0.0),
        dict(kind="pots", box="n2_b001", ei=7, uc=36.0, d=6.0),
        dict(kind="stvo", box="n2_b001", ei=7, uc=6.5, d=6.0, yaw=0.0, code="Z274-30"),
        dict(kind="stvo", box="n2_b000", ei=2, uc=30.0, d=6.0, yaw=0.0, code="Z274-30"),
    ],
    "n4": [
        dict(kind="pots", box="n4_b001", ei=0, uc=8.0, d=8.5),
    ],
    "s1": [
        dict(kind="pots", box="s1_b000", ei=1, uc=12.0, d=9.5),
        dict(kind="stvo", box="s1_b000", ei=1, uc=22.0, d=8.5, yaw=0.0, code="Z274-30"),
    ],
}
# CYCLE5_DATA_END

# CYCLE6_DATA_START
# Cycle 6: hero sign contrast (dark backing + white frame), enlarged forecourts, school wings,
# residential bays/cars, pitched-shop awnings + reveal, more hedges/fences + gates, rooftop extras.
C6_PITCHED_AWNINGS = {
    'n2_b048': ("AwningOchreDE", 0.85),
    's2_b038': ("AwningGreenDE", 0.85),
    's4_b116': ("AwningBlueDE", 0.85),
}
# CYCLE7_DATA_START
# Cycle 7: additional pitched-shop awnings (probed clear on portal edges)
C7_PITCHED_AWNINGS = {
    's1_b079': ("AwningRedDE", 0.85),
    's1_b016': ("AwningGreenDE", 0.85),
    's3_b126': ("AwningOchreDE", 0.85),
    's3_b044': ("AwningBlueDE", 0.85),
}
# Cycle 7: extra forecourt items (s3 cage + bike hoops; n2 second bike hoops)
C7_FORECOURT = {
    "n2": [
        dict(kind="bikes", box="n2_b001", ei=1, uc=22.0, d=4.5, yaw=0.0),
    ],
    "s3": [
        dict(kind="cage", box="", x=10600.0, z=-5710.0, yaw=0.0),
        dict(kind="bikes", box="", x=10555.0, z=-5700.0, yaw=0.0),
    ],
}
# Cycle 7: residential bays + cars in n4 and s1 (probed clear)
C7_EXTRA_CARS = {
    "n4": [(10800.0, -6580.0, 0.0, "n4_bay1")],
    "s1": [(9644.0, -5850.0, 0.0, "s1_bay1"), (9950.0, -5700.0, 90.0, "s1_bay2")],
}
# Cycle 7: yard gates in n4 and s1
C7_YARD_GATES = {
    "n4": [(10810.0, -6272.0, 0.0)],
    "s1": [(9832.0, -5775.5, 0.0)],
}
# Cycle 8: extra n4/s1 bays+cars, extra n1 west bike racks, lower s1_b016 awning
C8_EXTRA_CARS = {
    "n4": [(10700.0, -6680.0, 0.0, "n4_bay3"), (10700.0, -6540.0, 0.0, "n4_bay4")],
    "s1": [(9620.0, -5920.0, 0.0, "s1_bay3"), (9625.0, -5897.0, 0.0, "s1_bay4")],
}
C8_FORECOURT = {
    "n1": [],
}
C8_AWNING_LOWER = {"s1_b016": 0.30}
# Cycle 9: residential bays/cars/gates across s4, s2, s1, n3 (probed clear) + enable n1 cage logo
C9_EXTRA_CARS = {
    "s4": [(10700.0, -5902.0, 0.0, "s4_bay2")],
    "s2": [(10196.0, -5790.0, 0.0, "s2_bay3")],
    "s1": [(9720.0, -5720.0, 0.0, "s1_bay5")],
}
C9_YARD_GATES = {
    "n3": [(10460.0, -6285.0, 0.0)],
    "s4": [(10740.0, -5630.0, 0.0)],
    "s2": [(10236.0, -5720.0, 0.0)],
    "s1": [(9770.0, -5788.0, 0.0), (9855.0, -5770.0, 0.0)],
}
# Cycle 10: n1 west bike rack + hip-roof hero-house eave/cornice trim
C10_FORECOURT = {
    "n1": [
        dict(kind="bikes", box="n1_b000", ei=0, uc=60.0, d=4.5, yaw=0.0),
    ],
}
# Cycle 12: delivery van additions (n1 clear apron spots) + 2 more small-shop awnings + small-shop fascia contrast
C12_VANS = {
    "n1": [(9725.0, -6542.0, 0.0, "sma_van")],
}
C12_AWNINGS = {
    's2_b038': ("AwningOchreDE", 0.85),
    'n4_b001': ("AwningGreenDE", 0.85),
}
# Cycle 13: s4 extra bay/car + hedge + bike rack, s3 school-area benches/planters
C13_EXTRA_CARS = {
    "s4": [(10715.0, -5815.0, 0.0, "s4_bay3")],
}
C13_HEDGES = {
    "s4": [((10898.0, -5560.0), (10926.0, -5560.0))],
}
C13_FORECOURT = {
    "s4": [
        dict(kind="bikes", box="", x=10810.0, z=-5880.0, yaw=0.0),
    ],
}
C13_S3_FURN = [
    ("bench", 10540.0, -5700.0, 0.0),
    ("planter", 10544.0, -5698.0, 3),
    ("stvo", 10552.0, -5692.0, 0.0, "Z274-30"),
]
# CYCLE16_DATA_START
# Cycle 16: Jakobuskirche churchyard stone wall + headstones (s3), Dahlheimer stop tree belt + hedges (n3),
# and residential street-furniture clusters (n4/s4/s1/s2). All coordinates probed clear of asphalt/footprints/slabs/hedges.
C16_HEADSTONES = [
    (10446.0, -5677.6, 0.0, 1), (10492.8, -5628.2, 0.0, 1), (10492.8, -5685.4, 0.0, 1),
    (10446.0, -5630.8, 0.0, 2), (10472.0, -5656.8, 0.0, 2), (10448.6, -5654.2, 0.0, 2),
    (10469.4, -5688.0, 0.0, 2), (10492.8, -5662.0, 0.0, 0), (10466.8, -5628.2, 0.0, 3),
    (10466.4, -5688.0, 0.0, 3), (10469.4, -5669.8, 0.0, 0), (10446.0, -5643.8, 0.0, 3),
]
C16_WALL_SEGS = [
    ((10460.0, -5694.0), (10488.0, -5684.0), 0.62, "SandstoneBuffDE"),
    ((10490.0, -5690.0), (10500.0, -5686.0), 0.62, "SandstoneBuffDE"),
]
C16_N3_HEDGES = [
    ((10572.0, -6234.0), (10590.0, -6232.0)),
    ((10552.0, -6276.0), (10566.0, -6277.0)),
]
C16_N3_TREES = [
    (10586.0, -6280.0, "linden", 1.08), (10570.0, -6295.0, "oak", 1.05),
    (10555.0, -6285.0, "linden", 1.0), (10600.0, -6305.0, "birch", 0.95),
    (10540.0, -6300.0, "oak", 1.10), (10620.0, -6285.0, "linden", 1.05),
]
C16_STREET_FURN = {
    "n4": [("bench", 10800.0, -6300.0, 0.0), ("planter", 10803.5, -6298.5, 11), ("stvo", 10796.0, -6304.0, 0.0, "Z274-30")],
    "s4": [("bench", 10920.0, -5620.0, 180.0), ("planter", 10916.5, -5618.5, 21), ("stvo", 10924.0, -5624.0, 0.0, "Z274-30")],
    "s1": [("bench", 9820.0, -5820.0, 0.0), ("planter", 9823.5, -5818.5, 31), ("stvo", 9816.0, -5824.0, 0.0, "Z274-30")],
    "s2": [("bench", 10200.0, -5700.0, 0.0), ("planter", 10203.5, -5698.5, 41), ("stvo", 10196.0, -5704.0, 0.0, "Z274-30")],
}
# CYCLE16_DATA_END
# CYCLE7_DATA_END
# Extra flush parked cars (+ bay) in the commercial n1/n2 aprons (probed clear)
C6_EXTRA_CARS = {
    "n1": [(9808.0, -6154.0, 20.0, "sma_bay")],
    "n2": [(10230.0, -6228.0, 90.0, "wynd2_bay")],
}
# Extra curbside bays + cars in residential blocks (probed clear)
C6_RES_BEYS = {
    "n3": [(10620.0, -6410.0, 90.0, "n3_bay1")],
    "s2": [(10360.0, -5721.0, 0.0, "s2_bay1"), (10199.0, -5799.0, 0.0, "s2_bay2")],
    "s4": [(10955.0, -5502.0, 0.0, "s4_bay1")],
}
# Cycle 6 extra clear yard-lane hedge / fence runs (probed off asphalt & footprints)
C6_HEDGE_RUNS = {
    "n3": [((10500.0, -6258.0), (10524.0, -6259.0)), ((10555.0, -6270.0), (10582.0, -6272.0))],
    "n4": [((10790.0, -6268.0), (10818.0, -6270.0)), ((10840.0, -6268.0), (10866.0, -6270.0))],
    "s2": [((10120.0, -5718.0), (10146.0, -5718.0)), ((10270.0, -5718.0), (10296.0, -5718.0))],
    "s3": [((10570.0, -5755.0), (10598.0, -5755.0)), ((10476.0, -5755.0), (10506.0, -5755.0))],
}
C6_FENCE_RUNS = {
    "n3": [((10536.0, -6264.0), (10554.0, -6266.0)), ((10590.0, -6276.0), (10612.0, -6277.0))],
    "n4": [((10822.0, -6272.0), (10840.0, -6271.0)), ((10872.0, -6272.0), (10894.0, -6271.0))],
    "s2": [((10154.0, -5720.0), (10176.0, -5721.0)), ((10302.0, -5720.0), (10330.0, -5721.0))],
    "s3": [((10604.0, -5757.0), (10628.0, -5758.0)), ((10506.0, -5757.0), (10526.0, -5758.0))],
}
# Yard gates (block -> [(x, z, yaw_deg)])
C6_YARD_GATES = {
    "n3": [(10548.0, -6265.0, 10.0), (10602.0, -6277.0, 5.0)],
    "n4": [(10830.0, -6271.0, 0.0), (10882.0, -6271.0, 0.0)],
    "s2": [(10164.0, -5720.5, 0.0), (10318.0, -5720.5, 0.0)],
    "s3": [(10518.0, -5757.5, 0.0), (10618.0, -5757.5, 0.0)],
}
# Cycle 6 extra forecourt items: block -> list of dicts anchored to storefront box + edge
C6_FORECOURT = {
    "n1": [
        dict(kind="island", box="n1_b007", ei=5, uc=9.8, d=5.0, yaw=0.0, length=6.0, width=2.2),
        dict(kind="cage", box="n1_b001", ei=1, uc=5.2, d=6.0, yaw=0.0),
        dict(kind="bikes", box="n1_b001", ei=1, uc=26.0, d=5.0, yaw=0.0),
    ],
    "n2": [
        dict(kind="island", box="n2_b000", ei=2, uc=38.0, d=5.0, yaw=0.0, length=5.6, width=2.2),
        dict(kind="cage", box="n2_b001", ei=7, uc=36.0, d=5.0, yaw=0.0),
        dict(kind="bikes", box="n2_b001", ei=5, uc=11.0, d=5.0, yaw=0.0),
    ],
}
# CYCLE6_DATA_END

# ---------------------------------------------------------------------------
# Polygon / footprint helpers
# ---------------------------------------------------------------------------

def _poly_area2(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return s


def _poly_area(pts):
    return 0.5 * _poly_area2(pts)


def _poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _ensure_ccw(pts):
    if _poly_area2(pts) > 0.0:
        return list(reversed(pts))
    return list(pts)


def _clean_poly(pts, eps=0.35, max_pts=16):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    if len(cl) > max_pts:
        step = len(cl) / float(max_pts)
        cl = [cl[int(i * step)] for i in range(max_pts)]
    return cl


def _shrink_toward(pts, factor):
    cx, cz = _poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def _pt_in_poly_early(pt, poly):
    x, z = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-12) + x0):
            inside = not inside
    return inside


def _clip_poly_rect(pts, bounds):
    """Sutherland-Hodgman clip polygon to axis-aligned rect (x0, x1, z0, z1)."""
    x0, x1, z0, z1 = bounds
    poly = [(float(p[0]), float(p[1])) for p in pts]
    for axis, val, ge in ((0, x0, True), (0, x1, False), (1, z0, True), (1, z1, False)):
        if not poly:
            return []
        out = []
        n = len(poly)
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            ina = (a[axis] >= val) if ge else (a[axis] <= val)
            inb = (b[axis] >= val) if ge else (b[axis] <= val)
            if ina:
                out.append(a)
            if ina != inb:
                d = b[axis] - a[axis]
                if abs(d) > 1e-9:
                    t = (val - a[axis]) / d
                    out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        poly = out
    return poly


def _poly_edges_clear(sc, test, pad=0.85):
    """Check polygon edges + dense near-edge band + coarse pad + interior grid vs GM_ASPHALT.

    Dense band [-0.28, +0.28] every ~0.056 m along every edge at 0.40 m spacing
    guarantees all wall/window/sill/frame/sign vertices (max projection 0.165 m)
    stay clear. If pad > 0.28, coarse outward/inward samples up to pad seek extra
    visual setback; pitched-roof OBB overhangs are guarded separately by
    _roof_envelope_clear and canopy/balcony protrusions by explicit point checks."""
    n = len(test)
    if n < 3:
        return False
    cx, cz = _poly_centroid(test)
    if sc.is_asphalt(cx, cz):
        return False
    xs = [p[0] for p in test]
    zs = [p[1] for p in test]
    minx, maxx, minz, maxz = min(xs), max(xs), min(zs), max(zs)
    # Broad interior pre-check
    step_c = 3.8 if (maxx - minx) < 26.0 else 5.5
    gx = minx + step_c * 0.5
    while gx < maxx:
        gz = minz + step_c * 0.5
        while gz < maxz:
            if _pt_in_poly_early((gx, gz), test) and sc.is_asphalt(gx, gz):
                return False
            gz += step_c
        gx += step_c
    # Quick coarse reject pass (fast) before dense edge scan
    for i in range(n):
        a, b = test[i], test[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        dl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / dl, dx / dl
        nsub = max(2, int(math.ceil(dl / 1.1)))
        for k in range(nsub + 1):
            t = k / float(nsub)
            ex, ez = a[0] + dx * t, a[1] + dz * t
            if sc.is_asphalt(ex, ez):
                return False
            if pad > 0.0:
                if (sc.is_asphalt(ex + nx * pad, ez + nz * pad) or
                        sc.is_asphalt(ex - nx * pad, ez - nz * pad)):
                    return False
    # Edge offsets: dense near band [-0.26..+0.26, ~0.074 m steps] + coarse pad samples
    near = min(0.26, pad)
    offs = [0.0]
    for frac in (-1.0, -0.78, -0.56, -0.34, -0.12, 0.12, 0.34, 0.56, 0.78, 1.0):
        offs.append(near * frac)
    if pad > near + 0.05:
        for frac in (0.52, 0.68, 0.84, 1.0):
            offs.append(pad * frac)
    step_e = 0.36
    for i in range(n):
        a, b = test[i], test[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        dl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / dl, dx / dl
        nsub = max(2, int(math.ceil(dl / step_e)))
        for k in range(nsub + 1):
            t = k / float(nsub)
            ex, ez = a[0] + dx * t, a[1] + dz * t
            for off in offs:
                if sc.is_asphalt(ex + nx * off, ez + nz * off):
                    return False
    # Fine interior grid inside polygon bbox
    step_g = 1.6 if (maxx - minx) < 26.0 else 2.6
    gx = minx + step_g * 0.5
    while gx < maxx:
        gz = minz + step_g * 0.5
        while gz < maxz:
            if _pt_in_poly_early((gx, gz), test) and sc.is_asphalt(gx, gz):
                return False
            gz += step_g
        gx += step_g
    return True


def _roof_over_for(roof_type):
    return 0.36 if roof_type in ("gable", "half_hip", "cross_gable") else 0.28


def _roof_envelope_clear(sc, fp, over=0.36, extra=0.22):
    """True if the full expanded OBB roof envelope (wall OBB + eave overhang +
    gutter/trim margin) is clear of GM_ASPHALT on perimeter and interior grid."""
    try:
        obb, _met = kbk.oriented_rect_from_poly(fp)
    except Exception:
        return False
    if len(obb) != 4:
        return False
    cx = sum(p[0] for p in obb) * 0.25
    cz = sum(p[1] for p in obb) * 0.25
    e0 = (obb[1][0] - obb[0][0], obb[1][1] - obb[0][1])
    e1 = (obb[3][0] - obb[0][0], obb[3][1] - obb[0][1])
    l0 = math.hypot(e0[0], e0[1])
    l1 = math.hypot(e1[0], e1[1])
    if l0 < 0.5 or l1 < 0.5:
        return False
    ux, uz = e0[0] / l0, e0[1] / l0
    vx, vz = e1[0] / l1, e1[1] / l1
    us = [(p[0] - cx) * ux + (p[1] - cz) * uz for p in obb]
    vs = [(p[0] - cx) * vx + (p[1] - cz) * vz for p in obb]
    m = float(over) + float(extra)
    u0, u1 = min(us) - m, max(us) + m
    v0, v1 = min(vs) - m, max(vs) + m

    def _wp(uu, vv):
        return (cx + ux * uu + vx * vv, cz + uz * uu + vz * vv)
    for uu in (u0, u1):
        for vv in (v0, v1):
            if sc.is_asphalt(*_wp(uu, vv)):
                return False
    step_p = 0.42
    nu = max(2, int(math.ceil((u1 - u0) / step_p)))
    nv = max(2, int(math.ceil((v1 - v0) / step_p)))
    for k in range(nu + 1):
        uu = u0 + (u1 - u0) * (k / float(nu))
        if sc.is_asphalt(*_wp(uu, v0)) or sc.is_asphalt(*_wp(uu, v1)):
            return False
    for k in range(nv + 1):
        vv = v0 + (v1 - v0) * (k / float(nv))
        if sc.is_asphalt(*_wp(u0, vv)) or sc.is_asphalt(*_wp(u1, vv)):
            return False
    area_env = (u1 - u0) * (v1 - v0)
    step_i = 0.65 if area_env <= 900.0 else 1.0
    nu_i = max(1, int(math.ceil((u1 - u0) / step_i)))
    nv_i = max(1, int(math.ceil((v1 - v0) / step_i)))
    for iu in range(1, nu_i):
        uu = u0 + (u1 - u0) * (iu / float(nu_i))
        for iv in range(1, nv_i):
            vv = v0 + (v1 - v0) * (iv / float(nv_i))
            if sc.is_asphalt(*_wp(uu, vv)):
                return False
    return True


def _ear_clip_tris(pts_xz):
    """Ear-clipping triangulation for a simple polygon (returns index triples)."""
    n = len(pts_xz)
    if n < 3:
        return []
    idx = list(range(n))
    if _poly_area2(pts_xz) < 0.0:
        idx.reverse()

    def _cross(a, b, c):
        return ((pts_xz[b][0] - pts_xz[a][0]) * (pts_xz[c][1] - pts_xz[a][1]) -
                (pts_xz[b][1] - pts_xz[a][1]) * (pts_xz[c][0] - pts_xz[a][0]))

    def _in_tri(p, a, b, c):
        d1 = (pts_xz[p][0] - pts_xz[b][0]) * (pts_xz[a][1] - pts_xz[b][1]) - (pts_xz[a][0] - pts_xz[b][0]) * (pts_xz[p][1] - pts_xz[b][1])
        d2 = (pts_xz[p][0] - pts_xz[c][0]) * (pts_xz[b][1] - pts_xz[c][1]) - (pts_xz[b][0] - pts_xz[c][0]) * (pts_xz[p][1] - pts_xz[c][1])
        d3 = (pts_xz[p][0] - pts_xz[a][0]) * (pts_xz[c][1] - pts_xz[a][1]) - (pts_xz[c][0] - pts_xz[a][0]) * (pts_xz[p][1] - pts_xz[a][1])
        return d1 >= -1e-9 and d2 >= -1e-9 and d3 >= -1e-9

    tris = []
    guard = 0
    while len(idx) > 3 and guard < n * n:
        guard += 1
        ear_found = False
        m = len(idx)
        for k in range(m):
            ia, ib, ic = idx[(k - 1) % m], idx[k], idx[(k + 1) % m]
            if _cross(ia, ib, ic) <= 1e-9:
                continue
            ok = True
            for j in idx:
                if j in (ia, ib, ic):
                    continue
                if _in_tri(j, ia, ib, ic):
                    ok = False
                    break
            if ok:
                tris.append((ia, ib, ic))
                idx.pop(k)
                ear_found = True
                break
        if not ear_found:
            return []
    if len(idx) == 3:
        tris.append((idx[0], idx[1], idx[2]))
    return tris if len(tris) == n - 2 else []


def _safe_footprint(sc, pts, bounds, min_area=13.0, pad=0.85, raw_area=None, max_pad=0.85, facs=None, pads=None):
    """Return CCW footprint shrunk/adaptive until strictly clear of GM_ASPHALT and inside bounds."""
    x0b, x1b, z0b, z1b = bounds
    clean = _clean_poly(pts, eps=0.32, max_pts=18 if abs(_poly_area(pts)) > 500.0 else 12)
    if len(clean) < 3:
        return None
    base = _ensure_ccw(clean)
    area_min = 4.5 if (raw_area is not None and float(raw_area) < 13.0) else float(min_area)
    if abs(_poly_area(base)) < area_min:
        return None
    if pads is None:
        pads = [0.95, 0.82, 0.68, 0.55, 0.44, 0.34, 0.26]
    if facs is None:
        facs = (1.0, 0.985, 0.97, 0.95, 0.92, 0.89, 0.86, 0.83, 0.80, 0.76, 0.72, 0.68, 0.64, 0.60, 0.56, 0.52, 0.48, 0.44, 0.40, 0.36, 0.32)
    for fac in facs:
        test = _shrink_toward(base, fac) if fac < 1.0 else base
        if abs(_poly_area(test)) < area_min:
            break
        tx, tz = _poly_centroid(test)
        if not (x0b <= tx <= x1b and z0b <= tz <= z1b):
            return None
        if any(not (x0b + 0.05 <= p[0] <= x1b - 0.05 and z0b + 0.05 <= p[1] <= z1b - 0.05) for p in test):
            continue
        for pad_ in pads:
            if _poly_edges_clear(sc, test, pad=pad_):
                return test
    return None


def _fit_footprint(sc, bld, fit_bounds, named=False):
    """Try polygon_world then hull_world, clipped to WORLD_BOUNDS; returns (fp, clipped_flag)."""
    raw_area = float(bld.get("area_m2") or 0.0)
    wx0, wx1, wz0, wz1 = WORLD_BOUNDS
    for key in ("polygon_world", "hull_world"):
        src = bld.get(key) or []
        if len(src) < 3:
            continue
        pts = [(float(p[0]), float(p[1])) for p in src]
        clipped = False
        if any(not (wx0 <= p[0] <= wx1 and wz0 <= p[1] <= wz1) for p in pts):
            if any((p[0] > 11100 or p[0] < 9450 or p[1] > -5150 or p[1] < -6850) for p in pts):
                continue
            pts = _clip_poly_rect(pts, WORLD_BOUNDS)
            clipped = True
            if len(pts) < 3:
                continue
        min_a = 30.0 if clipped else 13.0
        fp = _safe_footprint(sc, pts, fit_bounds, min_area=min_a, raw_area=raw_area,
                             pads=(0.95, 0.82, 0.68, 0.55, 0.44, 0.34, 0.26) if named else None)
        if fp is not None:
            return fp, clipped
        if key == "hull_world":
            break
    return None, False


# ---------------------------------------------------------------------------
# Low-level geometry helpers
# ---------------------------------------------------------------------------

def _add_world_box(sc, x0, x1, y0, y1, z0, z1, mat, uv_scale=0.5):
    lx0, ly0, lz0 = sc.to_local(min(x0, x1), min(y0, y1), min(z0, z1))
    lx1, ly1, lz1 = sc.to_local(max(x0, x1), max(y0, y1), max(z0, z1))
    pmin = (min(lx0, lx1), min(ly0, ly1), min(lz0, lz1))
    pmax = (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1))
    sc.mesh.add_box_world(pmin, pmax, mat, uv_scale=uv_scale, skip_bottom=True)


def _emit_quad_out_hint(sc, w_pts, mat, out_hint, uvs=None):
    l_pts = [sc.to_local(*p) for p in w_pts]
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * out_hint[0] + cny * (-out_hint[1]) < 0.0:
        l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    if uvs is None:
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_quad_up(sc, w_pts, mat, uvs=None):
    """Emit quad/roof panel with upward-facing normal (local +Z)."""
    l_pts = [sc.to_local(*p) for p in w_pts]
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    if cnz < 0.0:
        l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    if uvs is None:
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_quad_down(sc, w_pts, mat, uvs=None):
    """Emit quad/ceiling panel with downward-facing normal (local -Z)."""
    l_pts = [sc.to_local(*p) for p in w_pts]
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    if cnz > 0.0:
        l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    if uvs is None:
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_wall_quad(sc, a, b, y0, y1, mat, u_scale=0.5, v_scale=0.5, outward_hint=None, uv_rect=None):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    if L < 1e-4 or y1 <= y0 + 1e-4:
        return
    nx, nz = -dz / L, dx / L
    w_pts = [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])]
    l_pts = [sc.to_local(*p) for p in w_pts]
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    wnx, wnz = (outward_hint if outward_hint is not None else (nx, nz))
    if cnx * wnx + cny * (-wnz) < 0.0:
        l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    if uv_rect is not None:
        uvs = list(uv_rect)
    else:
        u_len = L * u_scale
        v_len = (y1 - y0) * v_scale
        uvs = [(0.0, 0.0), (u_len, 0.0), (u_len, v_len), (0.0, v_len)]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_horizontal_quad(sc, pts_xz, y_or_fn, mat, u_scale=0.5, upward=True):
    if len(pts_xz) < 3:
        return
    if callable(y_or_fn):
        ys = [y_or_fn(p[0], p[1]) for p in pts_xz]
    else:
        ys = [float(y_or_fn)] * len(pts_xz)
    for i in range(1, len(pts_xz) - 1):
        tri_w = [(pts_xz[0][0], ys[0], pts_xz[0][1]),
                 (pts_xz[i][0], ys[i], pts_xz[i][1]),
                 (pts_xz[i + 1][0], ys[i + 1], pts_xz[i + 1][1])]
        l_pts = [sc.to_local(*p) for p in tri_w]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[2][0] - l_pts[0][0], l_pts[2][1] - l_pts[0][1], l_pts[2][2] - l_pts[0][2])
        up = (e1[0] * e2[1] - e1[1] * e2[0]) >= 0.0
        if up != upward:
            l_pts = [l_pts[0], l_pts[2], l_pts[1]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)


def _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style="simple", deep=False, compact=False):
    """German window using THA7WindowAtlasDE glass with 3D framing.

    deep=True    : recessed glass + proud 3D surround frame + mullion/transom + deep sill
    compact=True : lean 2-quad window (frame backplate + glass), no sill
    default      : 3-quad window (frame backplate + glass + projecting sill), optional mullion
    """
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        w_pts = [pt(ua, ya, d), pt(ub, ya, d), pt(ub, yb, d), pt(ua, yb, d)]
        l_pts = [sc.to_local(*p) for p in w_pts]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) < 0.0:
            l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        u0_, v0_, u1_, v1_ = uv
        sc.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)], smooth=False)

    if compact:
        quad(u0 - 0.075, u1 + 0.075, y0 - 0.075, y1 + 0.075, 0.030, frame_mat)
        quad(u0, u1, y0, y1, 0.055, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.46, 0.94))
        return

    if not deep:
        quad(u0 - 0.08, u1 + 0.08, y0 - 0.08, y1 + 0.08, 0.030, frame_mat)
        quad(u0, u1, y0, y1, 0.056, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.46, 0.94))
        quad(u0 - 0.11, u1 + 0.11, y0 - 0.115, y0 - 0.080, 0.105, frame_mat)
        if style != "simple":
            um = uc
            quad(um - 0.035, um + 0.035, y0, y1, 0.062, frame_mat)
        return

    fw = 0.085
    quad(u0, u1, y0, y1, 0.038, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.46, 0.94))
    d_outer = 0.140
    quad(u0 - fw, u0, y0 - fw, y1 + fw, d_outer, frame_mat)
    quad(u1, u1 + fw, y0 - fw, y1 + fw, d_outer, frame_mat)
    quad(u0, u1, y1, y1 + fw, d_outer, frame_mat)
    quad(u0, u1, y0 - fw, y0, d_outer, frame_mat)
    um = uc
    quad(um - 0.040, um + 0.040, y0, y1, 0.130, frame_mat)
    if style != "simple" and wh >= 1.02:
        # crisp horizontal transom bar for taller casement windows
        ty = y0 + wh * 0.64
        quad(u0, u1, ty - 0.028, ty + 0.028, 0.128, frame_mat)
    quad(u0 - 0.14, u1 + 0.14, y0 - 0.12, y0 - 0.075, 0.165, frame_mat)


def _edge_normal(a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz) or 1.0
    return dx / L, dz / L, -dz / L, dx / L, L


def _face_frame(a, b):
    ux, uz, nx, nz, L = _edge_normal(a, b)
    return {"p0": (a[0], a[1]), "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L}


def _edge_max_ground(sc, a, b, step=1.8):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(math.ceil(L / step)))
    vals = []
    for k in range(n + 1):
        t = k / float(n)
        x = a[0] + (b[0] - a[0]) * t
        z = a[1] + (b[1] - a[1]) * t
        vals.append(sc.ground_y(x, z))
    return max(vals), min(vals)


# ---------------------------------------------------------------------------
# Roof helpers
# ---------------------------------------------------------------------------

def _roof_ridge_strip(sc, pa, pb, y_ridge, mat="plinth_dark_de", hw=0.13, hh=0.11):
    dx, dz = pb[0] - pa[0], pb[1] - pa[1]
    L = math.hypot(dx, dz)
    if L < 0.8:
        return
    nx, nz = -dz / L, dx / L
    for sgn in (1.0, -1.0):
        a = (pa[0] + nx * hw * sgn, y_ridge - 0.01, pa[1] + nz * hw * sgn)
        b = (pb[0] + nx * hw * sgn, y_ridge - 0.01, pb[1] + nz * hw * sgn)
        c = (pb[0], y_ridge + hh, pb[1])
        d = (pa[0], y_ridge + hh, pa[1])
        out_hint = (nx * sgn, nz * sgn)
        l_pts = [sc.to_local(*p) for p in (a, b, c, d)]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        if cnx * out_hint[0] + cny * (-out_hint[1]) + cnz * 0.6 < 0.0:
            l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        du = L * 0.5
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du, 0.25), (0.0, 0.25)], smooth=False)


def _roof_gutter_bar(sc, a, b, y_eave, mat="GalvSteelDE", over=0.12, hh=0.10, out_n=(0.0, 0.0)):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    if L < 2.0:
        return
    nx, nz = -dz / L, dx / L
    if nx * out_n[0] + nz * out_n[1] < 0.0:
        nx, nz = -nx, -nz
    cx = nx * over
    cz = nz * over
    for (tx, tz) in ((a[0] + cx, a[1] + cz), (b[0] + cx, b[1] + cz), ((a[0] + b[0]) * 0.5 + cx, (a[1] + b[1]) * 0.5 + cz)):
        if sc.is_asphalt(tx, tz):
            return
    _emit_quad_out_hint(sc, [(a[0] + cx - 0.08, y_eave - hh, a[1] + cz - 0.08),
                             (b[0] + cx - 0.08, y_eave - hh, b[1] + cz - 0.08),
                             (b[0] + cx - 0.08, y_eave + 0.015, b[1] + cz - 0.08),
                             (a[0] + cx - 0.08, y_eave + 0.015, a[1] + cz - 0.08)], mat, (nx, nz))


def _roof_downpipe(sc, wx, wz, y_top, y_bot, mat="GalvSteelDE", r=0.045, n_off=(0.0, 0.0), n_d=0.09):
    px = wx + n_off[0] * n_d
    pz = wz + n_off[1] * n_d
    if sc.is_asphalt(px, pz):
        return
    try:
        y_bot = min(y_bot, sc.ground_y(px, pz) - 0.30)
    except Exception:
        pass
    tx, tz = -n_off[1], n_off[0]
    corners = []
    for (sa, sb) in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        corners.append((px + n_off[0] * r * sa + tx * r * sb, pz + n_off[1] * r * sa + tz * r * sb))
    for k in range(4):
        c0, c1 = corners[k], corners[(k + 1) % 4]
        mx, mz = (c0[0] + c1[0]) * 0.5 - px, (c0[1] + c1[1]) * 0.5 - pz
        ml = math.hypot(mx, mz) or 1.0
        _emit_quad_out_hint(sc, [(c0[0], y_bot, c0[1]), (c1[0], y_bot, c1[1]),
                                 (c1[0], y_top, c1[1]), (c0[0], y_top, c0[1])], mat, (mx / ml, mz / ml))


def _roof_quad_w(sc, b0, b1, r1, r0, y_eave, y_ridge, mat):
    pts_w = [(b0[0], y_eave, b0[1]), (b1[0], y_eave, b1[1]),
             (r1[0], y_ridge, r1[1]), (r0[0], y_ridge, r0[1])]
    l_pts = [sc.to_local(*p) for p in pts_w]
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    if cnz < 0.0:
        l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    du = math.hypot(b1[0] - b0[0], b1[1] - b0[1]) * 0.5
    dv = math.hypot(r0[0] - b0[0], r0[1] - b0[1]) * 0.5
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)], smooth=False)


def _roof_tri_w(sc, p0, p1, apex, y_eave, y_ridge, mat, out_hint=None):
    pts_w = [(p0[0], y_eave, p0[1]), (p1[0], y_eave, p1[1]), (apex[0], y_ridge, apex[1])]
    l_pts = [sc.to_local(*p) for p in pts_w]
    if out_hint is not None:
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[2][0] - l_pts[0][0], l_pts[2][1] - l_pts[0][1], l_pts[2][2] - l_pts[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * out_hint[0] + cny * (-out_hint[1]) < 0.0:
            l_pts = [l_pts[0], l_pts[2], l_pts[1]]
    else:
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[2][0] - l_pts[0][0], l_pts[2][1] - l_pts[0][1])
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        if cnz < 0.0:
            l_pts = [l_pts[0], l_pts[2], l_pts[1]]
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)


def _flat_roof_tris(sc, fp, y, mat, u_scale=0.5, upward=True):
    """Emit exact ear-clipped flat roof triangles strictly inside concave polygon fp."""
    tris = _ear_clip_tris(fp)
    if not tris:
        _emit_horizontal_quad(sc, fp, y, mat, u_scale=u_scale, upward=upward)
        return
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    minx, minz = min(xs), min(zs)
    for (ia, ib, ic) in tris:
        tri_idx = [ia, ib, ic]
        pts_w = [(fp[i][0], y, fp[i][1]) for i in tri_idx]
        l_pts = [sc.to_local(*p) for p in pts_w]
        uvs = [((fp[i][0] - minx) * u_scale, (fp[i][1] - minz) * u_scale) for i in tri_idx]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[2][0] - l_pts[0][0], l_pts[2][1] - l_pts[0][1], l_pts[2][2] - l_pts[0][2])
        up = (e1[0] * e2[1] - e1[1] * e2[0]) >= 0.0
        if up != upward:
            l_pts = [l_pts[0], l_pts[2], l_pts[1]]
            uvs = [uvs[0], uvs[2], uvs[1]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_compact_roof(sc, fp, eave_y, roof_type, roof_mat, wall_mat, seed_idx,
                       wall_base_y=None, with_details=False):
    """Emit compact gable, half-hip, cross-gable or hip roof on OBB of fp at eave_y. Returns rise.
    Falls back to an exact flat polygon roof if the OBB roof envelope would touch asphalt."""
    over = _roof_over_for(roof_type)
    if not _roof_envelope_clear(sc, fp, over=over, extra=0.24):
        cap_y = eave_y + 0.20
        _flat_roof_tris(sc, fp, cap_y, roof_mat, upward=True)
        for i in range(len(fp)):
            _emit_wall_quad(sc, fp[i], fp[(i + 1) % len(fp)], eave_y, cap_y, wall_mat)
        return 0.20
    obb, met = kbk.oriented_rect_from_poly(fp)
    obb_ccw = _ensure_ccw(obb)
    elens = [math.hypot(obb_ccw[(i + 1) % 4][0] - obb_ccw[i][0], obb_ccw[(i + 1) % 4][1] - obb_ccw[i][1]) for i in range(4)]
    best_i = max(range(4), key=lambda i: elens[i])
    long_len = elens[best_i]
    short_len = min(elens[(best_i + 1) % 4], elens[(best_i + 3) % 4])
    flip_ridge = (roof_type in ("gable", "half_hip")) and (seed_idx % 5 == 4) and (long_len > short_len * 1.18)
    if flip_ridge:
        i_adj = (best_i + 1) % 4
        j_adj = (best_i + 3) % 4
        best_i = i_adj if elens[i_adj] >= elens[j_adj] else j_adj
    a0 = obb_ccw[best_i]
    a1 = obb_ccw[(best_i + 1) % 4]
    p_a = obb_ccw[(best_i + 3) % 4]
    Wshort = math.hypot(p_a[0] - a0[0], p_a[1] - a0[1])
    if Wshort < 2.5:
        Wshort = 2.5
    ux, uz, nx, nz, Llong = _edge_normal(a0, a1)
    sx, sz = (p_a[0] - a0[0]) / Wshort, (p_a[1] - a0[1]) / Wshort
    over = 0.36 if roof_type in ("gable", "half_hip", "cross_gable") else 0.28
    pitch_f = 0.30 if roof_type in ("gable", "cross_gable") else (0.34 if roof_type == "half_hip" else 0.38)
    rise = min(3.85, max(1.35, Wshort * pitch_f))
    rise = min(rise, max(1.35, (eave_y - (wall_base_y or eave_y)) * 0.46))
    b0 = (a0[0] - ux * over - sx * over, a0[1] - uz * over - sz * over)
    b1 = (a1[0] + ux * over - sx * over, a1[1] + uz * over - sz * over)
    b2 = (a1[0] + ux * over + sx * (Wshort + over), a1[1] + uz * over + sz * (Wshort + over))
    b3 = (a0[0] - ux * over + sx * (Wshort + over), a0[1] - uz * over + sz * (Wshort + over))
    ox, oz = sx * (Wshort * 0.5), sz * (Wshort * 0.5)
    ea = (a0[0] + ox, a0[1] + oz)
    eb = (a1[0] + ox, a1[1] + oz)
    if roof_type == "hip":
        inset = min(Wshort * 0.42, Llong * 0.30)
        ra = (ea[0] + ux * inset, ea[1] + uz * inset)
        rb = (eb[0] - ux * inset, eb[1] - uz * inset)
        _roof_quad_w(sc, b0, b1, rb, ra, eave_y, eave_y + rise, roof_mat)
        _roof_tri_w(sc, b2, b3, ra, eave_y, eave_y + rise, roof_mat)
        _roof_tri_w(sc, b3, b0, ea, eave_y, eave_y + rise, roof_mat)
        _roof_tri_w(sc, b1, b2, eb, eave_y, eave_y + rise, roof_mat)
        ridge_a, ridge_b = ra, rb
    elif roof_type == "half_hip":
        inset = min(Wshort * 0.40, Llong * 0.26)
        ra = (ea[0] + ux * inset, ea[1] + uz * inset)
        _roof_quad_w(sc, b0, b1, eb, ra, eave_y, eave_y + rise, roof_mat)
        _roof_tri_w(sc, b2, b3, ra, eave_y, eave_y + rise, roof_mat)
        _roof_tri_w(sc, b3, b0, ea, eave_y, eave_y + rise, roof_mat)
        _roof_tri_w(sc, a1, (a1[0] + sx * Wshort, a1[1] + sz * Wshort), eb,
                    eave_y, eave_y + rise, wall_mat, out_hint=(ux, uz))
        ridge_a, ridge_b = ra, eb
    elif roof_type == "cross_gable":
        ra = (a0[0] - ux * over + ox, a0[1] - uz * over + oz)
        rb = (a1[0] + ux * over + ox, a1[1] + uz * over + oz)
        _roof_quad_w(sc, b0, b1, rb, ra, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b2, b3, ra, rb, eave_y, eave_y + rise, roof_mat)
        _roof_tri_w(sc, a0, (a0[0] + sx * Wshort, a0[1] + sz * Wshort), (a0[0] + ox, a0[1] + oz),
                    eave_y, eave_y + rise, wall_mat, out_hint=(-ux, -uz))
        _roof_tri_w(sc, a1, (a1[0] + sx * Wshort, a1[1] + sz * Wshort), (a1[0] + ox, a1[1] + oz),
                    eave_y, eave_y + rise, wall_mat, out_hint=(ux, uz))
        c_len = min(Llong * 0.42, max(3.4, Wshort * 0.92))
        cw = c_len * 0.5
        wing_ridge_y = eave_y + rise * 1.06
        m0 = (a0[0] + ux * (Llong * 0.5 - cw) + ox, a0[1] + uz * (Llong * 0.5 - cw) + oz)
        m1 = (a0[0] + ux * (Llong * 0.5 + cw) + ox, a0[1] + uz * (Llong * 0.5 + cw) + oz)
        w0 = (m0[0] - sx * (Wshort * 0.5 + over), m0[1] - sz * (Wshort * 0.5 + over))
        w1 = (m1[0] - sx * (Wshort * 0.5 + over), m1[1] - sz * (Wshort * 0.5 + over))
        w2 = (m1[0] + sx * (Wshort * 0.5 + over), m1[1] + sz * (Wshort * 0.5 + over))
        w3 = (m0[0] + sx * (Wshort * 0.5 + over), m0[1] + sz * (Wshort * 0.5 + over))
        _roof_quad_w(sc, w0, w1, m1, m0, eave_y, wing_ridge_y, roof_mat)
        _roof_quad_w(sc, w3, w2, m1, m0, eave_y, wing_ridge_y, roof_mat)
        _roof_tri_w(sc, w0, w3, m0, eave_y, wing_ridge_y, wall_mat, out_hint=(-ux, -uz))
        _roof_tri_w(sc, w1, w2, m1, eave_y, wing_ridge_y, wall_mat, out_hint=(ux, uz))
        ridge_a, ridge_b = m0, m1
        rise = wing_ridge_y - eave_y
    else:
        ra = (a0[0] - ux * over + ox, a0[1] - uz * over + oz)
        rb = (a1[0] + ux * over + ox, a1[1] + uz * over + oz)
        _roof_quad_w(sc, b0, b1, rb, ra, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b2, b3, ra, rb, eave_y, eave_y + rise, roof_mat)
        _roof_tri_w(sc, a0, (a0[0] + sx * Wshort, a0[1] + sz * Wshort), (a0[0] + ox, a0[1] + oz),
                    eave_y, eave_y + rise, wall_mat, out_hint=(-ux, -uz))
        _roof_tri_w(sc, a1, (a1[0] + sx * Wshort, a1[1] + sz * Wshort), (a1[0] + ox, a1[1] + oz),
                    eave_y, eave_y + rise, wall_mat, out_hint=(ux, uz))
        ridge_a, ridge_b = ra, rb

    if with_details:
        y_rdg = eave_y + rise
        _roof_ridge_strip(sc, ridge_a, ridge_b, y_rdg, mat="plinth_dark_de", hw=0.13, hh=0.09)
        _roof_gutter_bar(sc, b0, b1, eave_y, out_n=(-sx, -sz))
        _roof_gutter_bar(sc, b2, b3, eave_y, out_n=(sx, sz))
        y_top = eave_y - 0.05
        for (ca_x, ca_z, cu_x, cu_z) in ((a0[0], a0[1], ux, uz), (p_a[0], p_a[1], ux, uz)):
            wpx = ca_x + cu_x * 0.30
            wpz = ca_z + cu_z * 0.30
            yb = (wall_base_y - 0.25) if wall_base_y is not None else (eave_y - 5.0)
            try:
                yb = min(yb, sc.ground_y(wpx, wpz) - 0.30)
            except Exception:
                pass
            _roof_downpipe(sc, wpx, wpz, y_top, yb, n_off=(-sx, -sz), n_d=0.07)
    return rise


def _reg_collision_safe(sc, box_id, kind, fp, gmin, height, footprint_xz=None):
    """Register OBB collision box shrunk/shifted so its 3x3 verify grid never hits GM_ASPHALT."""
    try:
        obb, met = kbk.oriented_rect_from_poly(fp)
        cx0, cz0, L, W = met["cx"], met["cz"], met["length"], met["width"]
        yaw_deg = math.degrees(met["yaw_rad"]) % 360.0
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)

        def grid_clear(cx, cz, Lf, Wf):
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = cx + su * Lf * ca - sv * Wf * sa
                    wz = cz + su * Lf * sa + sv * Wf * ca
                    if sc.is_asphalt(wx, wz):
                        return False
            return True
        for fac in (1.0, 0.93, 0.86, 0.80, 0.74, 0.68, 0.62, 0.56, 0.50, 0.44, 0.38):
            if grid_clear(cx0, cz0, L * fac, W * fac):
                return sc.register_collision_box(box_id, kind, cx0, cz0, L * fac, W * fac, yaw_deg,
                                                 gmin, height, footprint_xz=(footprint_xz if footprint_xz is not None else fp))
        ctr = _poly_centroid(fp)
        for fac in (0.74, 0.62, 0.52, 0.44, 0.36):
            Lf, Wf = L * fac, W * fac
            for tx in (-2, -1, 0, 1, 2):
                for tz in (-2, -1, 0, 1, 2):
                    cx = cx0 + (ctr[0] - cx0) * (0.45 if tx == 0 else 0.25) + tx * L * 0.10 * ca - tz * W * 0.10 * sa
                    cz = cz0 + (ctr[1] - cz0) * (0.45 if tz == 0 else 0.25) + tx * L * 0.10 * sa + tz * W * 0.10 * ca
                    if not _pt_in_poly_early((cx, cz), fp):
                        continue
                    if grid_clear(cx, cz, Lf, Wf):
                        return sc.register_collision_box(box_id, kind, cx, cz, Lf, Wf, yaw_deg,
                                                         gmin, height, footprint_xz=(footprint_xz if footprint_xz is not None else fp))
        for fac in (0.26, 0.18, 0.12):
            Lf, Wf = L * fac, W * fac
            if _pt_in_poly_early(ctr, fp) and grid_clear(ctr[0], ctr[1], Lf, Wf):
                return sc.register_collision_box(box_id, kind, ctr[0], ctr[1], Lf, Wf, yaw_deg,
                                                 gmin, height, footprint_xz=(footprint_xz if footprint_xz is not None else fp))
        return None
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Style / height selection
# ---------------------------------------------------------------------------

def _hash01(*vals):
    h = 2166136261
    for v in vals:
        h ^= int(abs(v) * 97 + 13) & 0xFFFFFFFF
        h = (h * 16777619) & 0xFFFFFFFF
    return ((h >> 8) & 0xFFFFFF) / float(0x1000000)


def _pick_style(bld, idx, is_lod2):
    nm = ((bld.get("name") or "") + " " + (bld.get("shop_name") or "")).lower()
    bt = (bld.get("building_type") or "yes").lower()
    rs = (bld.get("roof_shape") or "").lower()
    area = float(bld.get("area_m2") or 0.0)
    h_orig = float(bld.get("height_m") or 10.65)
    cx = float(bld.get("cx") or 0.0)
    cz = float(bld.get("cz") or 0.0)
    r = _hash01(cx, cz, idx)
    r2 = _hash01(cz * 1.7, cx * 0.9, idx + 5)

    # ---- Height ----
    h = h_orig
    overridden = False
    for key, hval in NAMED_H:
        if key in nm:
            h = hval
            overridden = True
            break
    if not overridden and (not is_lod2) and abs(h_orig - 10.65) < 0.02:
        if bt in ("garage", "garages", "carport", "shed", "roof", "greenhouse"):
            h = 2.6 + 0.7 * r
        elif bt in ("retail", "supermarket", "commercial", "industrial", "warehouse"):
            h = 6.8 + 3.4 * r
        elif bt in ("school", "kindergarten", "sports_hall", "public", "fire_station"):
            h = 8.0 + 2.2 * r
        elif bt in ("church", "chapel"):
            h = 8.5 + 2.5 * r
        elif bt in ("apartments",):
            h = 10.6 + 1.8 * r
        else:
            # Gartenstadt Eichwald residential: bungalows / 1.5-story / 2-story mix
            if r < 0.20:
                h = 5.7 + 0.9 * r2           # bungalow
            elif r < 0.72:
                h = 8.0 + 1.7 * r2           # 2-story family house
            else:
                h = 9.9 + 1.4 * r2           # tall 1.5/2-story or small apartment

    # ---- Wall material ----
    if "bahr" in nm or "baumarkt" in nm:
        wall = "ConcreteLightDE"
    elif "wyndham" in nm:
        wall = "plaster_cream_de"
    elif "rew" in nm or "netto" in nm or "dm" in nm or "cafe del sol" in nm or "phoenix wok" in nm:
        wall = "plaster_cream_de" if ("cafe" in nm or "phoenix" in nm) else "plaster_grey_de"
    elif "sma" in nm or "kasseler werkstatt" in nm:
        wall = "ConcreteLightDE" if idx % 2 == 0 else "plaster_grey_de"
    elif "wichtelbrunnen" in nm:
        wall = "plaster_warm_de"
    elif "schule" in nm or bt == "school":
        wall = "plaster_cream_de"
    elif "turnhalle" in nm or bt == "sports_hall":
        wall = "plaster_warm_de"
    elif "kindergarten" in nm or bt == "kindergarten":
        wall = "PlasterOchreDE"
    elif "jakobuskirche" in nm or bt == "church":
        wall = "SandstoneBuffDE"
    elif bt == "chapel":
        wall = "plaster_cream_de"
    elif any(k in nm for k in ("sonepar", "euromaster", "stahlgruber", "kersting", "reifen", "mcdonald", "musikpark", "landwehr", "emmeluth", "lasertag", "pwk", "asb", "hessisches", "vermessung", "sachverstaendigen")):
        wall = "brick_sand_de" if r < 0.5 else "plaster_grey_de"
    elif bt in ("retail", "supermarket", "commercial", "industrial", "warehouse") or area >= 650.0:
        wall = ["ConcreteLightDE", "plaster_grey_de", "plaster_warm_de", "brick_sand_de"][idx % 4]
    elif bt in ("garage", "garages", "roof", "carport"):
        wall = "plaster_grey_de" if r < 0.5 else "brick_sand_de"
    else:
        if r < 0.16:
            wall = "plaster_cream_de"
        elif r < 0.32:
            wall = "plaster_warm_de"
        elif r < 0.45:
            wall = "PlasterOchreDE"
        elif r < 0.56:
            wall = "PlasterSageDE"
        elif r < 0.64:
            wall = "PlasterRoseDE"
        elif r < 0.74:
            wall = "plaster_grey_de"
        elif r < 0.82:
            wall = "brick_red_de"
        elif r < 0.89:
            wall = "brick_sand_de"
        elif r < 0.95:
            wall = "PlasterSlateBlueDE"
        else:
            wall = "plaster_cream_de"

    # ---- Roof shape & material ----
    is_comm = (bt in ("retail", "supermarket", "commercial", "industrial", "warehouse") and area >= 180.0) or area >= 900.0
    if any(k in nm for k in ("rew", "bahr", "musikpark", "dm", "netto", "cafe del sol", "wyndham", "sma", "kasseler werkstatt", "wichtelbrunnen", "turnhalle", "phoenix wok", "sonepar", "euromaster", "stahlgruber", "kersting", "reifen", "mcdonald", "asb", "hessisches", "landwehr", "emmeluth", "lasertag", "pwk", "vermessung", "sachverstaendigen")):
        roof = "flat"
    elif "jakobuskirche" in nm or bt == "church" or bt == "chapel":
        roof = "gable"
    elif "schule" in nm or bt == "school":
        # Cycle 3: Schule Am Eichwaeldchen = modern flat-roofed classroom blocks
        roof = "flat"
    elif "schule" in nm or bt == "school" or bt == "kindergarten":
        roof = "flat" if r < 0.45 else "hip"
    elif bt in ("garage", "garages", "carport", "greenhouse", "shed", "roof"):
        roof = "flat"
    elif is_comm:
        roof = "flat"
    elif rs == "flat" and area >= 140.0:
        roof = "flat"
    elif h >= 14.5 or bt == "apartments" and r > 0.65:
        roof = "flat" if r > 0.45 else "hip"
    else:
        if "hip" in rs:
            roof = "hip"
        elif "gable" in rs:
            roof = "gable"
        elif r2 < 0.52:
            roof = "gable"
        elif r2 < 0.68:
            roof = "hip"
        elif r2 < 0.80:
            roof = "half_hip"
        elif r2 < 0.88:
            roof = "cross_gable"
        elif r2 < 0.94:
            roof = "gable"
        else:
            roof = "hip"

    if wall == "ConcreteLightDE" or wall == "SandstoneBuffDE" or roof == "flat":
        roof_mat = "RoofMetalLightDE" if (r < 0.45 or "sma" in nm or "bahr" in nm or "kasseler" in nm or "turnhalle" in nm or "schule" in nm or bt == "school") else "roof_slate_de"
    elif "jakobuskirche" in nm or bt in ("church", "chapel"):
        roof_mat = "roof_slate_de"
    else:
        roof_mat = "roof_clay_de" if r2 < 0.64 else "roof_slate_de"
        # Cycle 5: alternate 2-3 terracotta/slate shade variants along roof runs
        _rv = (int(round(cx / 7.0)) * 3 + int(round(cz / 9.0)) * 5 + idx) % 8
        if roof_mat == "roof_clay_de":
            roof_mat = ("roof_clay_aged_de", "roof_clay_de", "roof_clay_light_de", "roof_clay_de",
                        "roof_clay_aged_de", "roof_clay_light_de", "roof_clay_de", "roof_clay_aged_de")[_rv]
        else:
            roof_mat = ("roof_slate_dark_de", "roof_slate_de", "roof_slate_blue_de", "roof_slate_de",
                        "roof_slate_dark_de", "roof_slate_de", "roof_slate_blue_de", "roof_slate_dark_de")[_rv]
    return wall, roof, roof_mat, bt, nm, area, h


# ---------------------------------------------------------------------------
# Custom compact building builder
# ---------------------------------------------------------------------------

def _emit_oriented_box(sc, cx, cz, ux, uz, L, W, y0, y1, mat):
    """Small oriented box (4 wall quads + top quad) for chimneys/dormers/HVAC."""
    sx, sz = -uz, ux
    hl, hw = L * 0.5, W * 0.5
    c = [(cx - ux * hl - sx * hw, cz - uz * hl - sz * hw),
         (cx + ux * hl - sx * hw, cz + uz * hl - sz * hw),
         (cx + ux * hl + sx * hw, cz + uz * hl + sz * hw),
         (cx - ux * hl + sx * hw, cz - uz * hl + sz * hw)]
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        mx, mz = (a[0] + b[0]) * 0.5 - cx, (a[1] + b[1]) * 0.5 - cz
        ml = math.hypot(mx, mz) or 1.0
        _emit_quad_out_hint(sc, [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])],
                            mat, (mx / ml, mz / ml))
    tp = [(c[0][0], y1, c[0][1]), (c[1][0], y1, c[1][1]), (c[2][0], y1, c[2][1]), (c[3][0], y1, c[3][1])]
    lt = [sc.to_local(*p) for p in tp]
    e1 = (lt[1][0] - lt[0][0], lt[1][1] - lt[0][1])
    e2 = (lt[3][0] - lt[0][0], lt[3][1] - lt[0][1])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
        lt = [lt[0], lt[3], lt[2], lt[1]]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in lt], mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def _build_compact_building(sc, bld, fit_bounds, idx, block_id, stats, lean=False, is_lod2=False, named=False):
    fp, clipped = _fit_footprint(sc, bld, fit_bounds, named=named)
    if fp is None:
        return None
    n = len(fp)
    cx, cz = _poly_centroid(fp)
    _box_id = f"{block_id}_b{idx:03d}"
    _sf_ent = STOREFRONTS.get(_box_id)
    _sf_edges = set(int(it[1]) for it in _sf_ent[1]) if _sf_ent else set()
    _hero_here = (_box_id in HERO_BOX_IDS)
    raw_area = float(bld.get("area_m2") or 0.0)
    stats.setdefault("bld_fps", []).append((fp, raw_area, str(bld.get("building_type") or "")))

    # ---- Compact garage / carport / tiny outbuilding pass ----
    if raw_area < 16.0 or (str(bld.get("building_type") or "") in ("garage", "garages", "carport", "roof", "shed") and raw_area < 42.0):
        gys = []
        gmin_g, gmax_g = 1e9, -1e9
        for i in range(n):
            emx, emn = _edge_max_ground(sc, fp[i], fp[(i + 1) % n], step=2.2)
            gys.append(emx)
            gmin_g = min(gmin_g, emn)
            gmax_g = max(gmax_g, emx)
        base_g = gmax_g + 0.14
        eave_g = base_g + min(2.85, max(2.30, float(bld.get("height_m") or 2.85) - 0.35))
        wm = "plaster_grey_de" if idx % 3 else "brick_sand_de"
        rm = "roof_slate_de" if idx % 2 else "roof_clay_de"
        for i in range(n):
            a, b = fp[i], fp[(i + 1) % n]
            _emit_wall_quad(sc, a, b, gmin_g - 1.8, base_g + 0.35, "plinth_dark_de")
            _emit_wall_quad(sc, a, b, base_g + 0.35, eave_g, wm)
        lens = [math.hypot(fp[(i + 1) % n][0] - fp[i][0], fp[(i + 1) % n][1] - fp[i][1]) for i in range(n)]
        if abs(_poly_area(fp)) >= 14.0 and (idx % 3 != 2):
            roof_top_g = eave_g + _emit_compact_roof(sc, fp, eave_g, "gable" if idx % 2 == 0 else "hip", rm, wm, idx)
        else:
            _flat_roof_tris(sc, fp, eave_g + 0.14, rm, upward=True)
            for i in range(n):
                _emit_wall_quad(sc, fp[i], fp[(i + 1) % n], eave_g, eave_g + 0.26, wm)
            roof_top_g = eave_g + 0.26
        mi = max(range(n), key=lambda i: lens[i])
        if 2.4 <= lens[mi] <= 10.0:
            a, b = fp[mi], fp[(mi + 1) % n]
            fr = _face_frame(a, b)
            emx, _ = _edge_max_ground(sc, a, b)
            gw = min(2.5, fr["L"] * 0.60)
            gy0 = max(base_g, emx + 0.14)
            gh = min(2.0, eave_g - gy0 - 0.22)
            if gh >= 1.35:
                ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                p0x, p0z = fr["p0"]
                uc = fr["L"] * 0.5
                qd = [(p0x + ux * (uc - gw / 2) + nx * 0.05, gy0, p0z + uz * (uc - gw / 2) + nz * 0.05),
                      (p0x + ux * (uc + gw / 2) + nx * 0.05, gy0, p0z + uz * (uc + gw / 2) + nz * 0.05),
                      (p0x + ux * (uc + gw / 2) + nx * 0.05, gy0 + gh, p0z + uz * (uc + gw / 2) + nz * 0.05),
                      (p0x + ux * (uc - gw / 2) + nx * 0.05, gy0 + gh, p0z + uz * (uc - gw / 2) + nz * 0.05)]
                _emit_quad_out_hint(sc, qd, "GarageDoorSteelDE", (nx, nz))
        _reg_collision_safe(sc, f"{block_id}_g{idx:03d}", "garage", fp, gmin_g, eave_g - gmin_g + 0.2)
        stats["blds"] += 1
        stats["lod2_built"] += 1 if is_lod2 else 0
        return {"fp": fp, "eave_y": eave_g, "roof": "flat", "h_total": eave_g - gmax_g}

    wall_mat, roof, roof_mat, bt, nm, area, h_total = _pick_style(bld, idx, is_lod2)
    _is_church = (bt in ("church", "chapel")) or ("jakobuskirche" in nm)
    h_total = max(3.0, min(19.0, float(h_total)))
    is_res = bt not in ("retail", "supermarket", "commercial", "industrial", "warehouse", "garage", "garages", "roof", "carport", "school", "sports_hall", "church")

    # Roof / floor geometry calibration
    if roof == "flat":
        roof_rise = 0.42
        floor_h = 3.15 if (h_total > 14.0 or area > 500.0) else 2.92
        floors = max(1, min(7, int(round((h_total - 0.62 - roof_rise) / floor_h))))
        floor_h = max(2.75, (h_total - 0.62 - roof_rise) / floors)
    else:
        try:
            _obb_m, _met_m = kbk.oriented_rect_from_poly(fp)
            span_min = min(_met_m["length"], _met_m["width"])
        except Exception:
            xs = [p[0] for p in fp]
            zs = [p[1] for p in fp]
            span_min = min(max(xs) - min(xs), max(zs) - min(zs))
        pitch_f = 0.30 if roof in ("gable", "cross_gable") else (0.34 if roof == "half_hip" else 0.38)
        roof_rise = min(3.7, max(1.35, span_min * pitch_f))
        roof_rise = min(h_total * 0.44, roof_rise)
        is_apt = (bt == "apartments" or h_total >= 12.0)
        floor_h = 2.86 if is_apt else (2.95 if h_total > 9.2 else 2.78)
        floors = max(1, min(5, int(round((h_total - roof_rise - 0.55) / floor_h))))
        if is_apt and floors < 3:
            floors = 3
        floor_h = max(2.60, (h_total - roof_rise - 0.55) / floors)

    # Per-edge ground heights
    edge_gy = []
    gmin_all, gmax_all = 1e9, -1e9
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        emx, emn = _edge_max_ground(sc, a, b)
        edge_gy.append(emx)
        gmin_all = min(gmin_all, emn)
        gmax_all = max(gmax_all, emx)

    base_top = gmax_all + 0.16
    plinth_top = base_top + 0.55
    eave_y = plinth_top + floors * floor_h
    # keep total height close to target h_total by trimming eave to h_total where overshoot
    if (eave_y - gmax_all) > h_total + 0.9:
        eave_y = base_top + max(2.35, h_total - (roof_rise if roof != "flat" else roof_rise) + 0.1)
        floor_h = max(2.35, (eave_y - plinth_top) / floors)
    wall_bot = gmin_all - 1.8

    # Walls: 2 quads per edge (tall plinth incl. buried skirt, then upper wall)
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        if math.hypot(b[0] - a[0], b[1] - a[1]) < 0.8:
            continue
        _emit_wall_quad(sc, a, b, wall_bot, plinth_top, "plinth_dark_de", u_scale=0.5, v_scale=0.5)
        _emit_wall_quad(sc, a, b, plinth_top, eave_y, wall_mat, u_scale=0.5, v_scale=0.5)

    # Roof
    _tier = BLOCK_TIERS.get(block_id, {"deep_street": 3, "deep_all": 0, "dormer": 5, "chim": 4, "roof_det": 2})
    _rd_div = int(_tier.get("roof_det", 2)) or 99
    roof_details = (not lean) or (area >= 115.0 and idx % 3 == 0) or (named and area < 900.0)
    if roof == "flat":
        cap_y = eave_y + 0.22
        _flat_roof_tris(sc, fp, cap_y, roof_mat, upward=True)
        for i in range(n):
            a, b = fp[i], fp[(i + 1) % n]
            _emit_wall_quad(sc, a, b, eave_y, cap_y + 0.20, wall_mat)
        # Cycle 5: projecting concrete parapet coping cap on hero commercial halls (portal/load edges)
        if (_box_id in STOREFRONTS) or area >= 1500.0:
            _para_e = None
            if _box_id in STOREFRONTS and _sf_ent:
                _para_e = set(int(it[1]) for it in _sf_ent[1] if it[0] in ("portal", "load"))
            for i in range(n):
                a, b = fp[i], fp[(i + 1) % n]
                if math.hypot(b[0] - a[0], b[1] - a[1]) < 3.0:
                    continue
                if _para_e is not None and i not in _para_e:
                    continue
                frc = _face_frame(a, b)
                uxc, uzc, nxc, nzc = frc["ux"], frc["uz"], frc["nx"], frc["nz"]
                p0xc, p0zc = frc["p0"]
                Lc = frc["L"]
                yb_c = cap_y + 0.14
                yt_c = cap_y + 0.33
                q_lip = [(p0xc + nxc * 0.14, yb_c, p0zc + nzc * 0.14),
                         (p0xc + uxc * Lc + nxc * 0.14, yb_c, p0zc + uzc * Lc + nzc * 0.14),
                         (p0xc + uxc * Lc + nxc * 0.14, yt_c, p0zc + uzc * Lc + nzc * 0.14),
                         (p0xc + nxc * 0.14, yt_c, p0zc + nzc * 0.14)]
                _emit_quad_out_hint(sc, q_lip, "ConcreteLightDE", (nxc, nzc))
                q_top = [(p0xc, yt_c, p0zc), (p0xc + uxc * Lc, yt_c, p0zc + uzc * Lc),
                         (p0xc + uxc * Lc + nxc * 0.14, yt_c, p0zc + uzc * Lc + nzc * 0.14),
                         (p0xc + nxc * 0.14, yt_c, p0zc + nzc * 0.14)]
                _emit_quad_up(sc, q_top, "ConcreteLightDE")
        roof_top_y = cap_y + 0.20
    else:
        roof_top_y = eave_y + _emit_compact_roof(sc, fp, eave_y, roof, roof_mat, wall_mat, idx,
                                                 wall_base_y=base_top,
                                                 with_details=bool(roof_details and idx % _rd_div == 0))

    # Windows on ALL faces (0 blank walls; ground-floor sill >= max edge ground + 0.90!)
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    is_flat_hall = (roof == "flat" and area >= 280.0)
    floors_w = min(floors, 2 if (is_res and not is_flat_hall) else 6)
    max_bays_res = 2 if lean else 3

    for i in (() if _is_church else range(n)):
        a, b = fp[i], fp[(i + 1) % n]
        fr = _face_frame(a, b)
        L = fr["L"]
        if L < 3.2:
            continue
        # Street-facing probe (asphalt 2.4..4.8m outward, plus 8..12m for garden-suburb setback houses)
        is_street = False
        if not is_flat_hall:
            for tprobe in (0.35, 0.5, 0.65):
                mx = a[0] + (b[0] - a[0]) * tprobe + fr["nx"] * 2.4
                mz = a[1] + (b[1] - a[1]) * tprobe + fr["nz"] * 2.4
                if sc.is_asphalt(mx, mz) or sc.is_asphalt(mx + fr["nx"] * 2.4, mz + fr["nz"] * 2.4):
                    is_street = True
                    break
                if (not is_street) and (not named) and is_res:
                    for dd in (6.5, 9.0, 11.5):
                        if sc.is_asphalt(mx + fr["nx"] * dd, mz + fr["nz"] * dd):
                            is_street = True
                            break
                    if is_street:
                        break
        emx = edge_gy[i]
        if is_flat_hall:
            # Ribbon glazing strip per floor + dark sill bar on commercial halls
            # Cycle 4: storefront edges skip the generic ground-floor ribbon (bespoke portals/glazing replace it)
            margin = min(1.6, L * 0.10)
            _fl0 = 1 if i in _sf_edges else 0
            for fl in range(_fl0, min(floors_w, 2 if lean else 6)):
                yb = max(plinth_top + 0.35, emx + 0.90) + fl * floor_h if fl == 0 else plinth_top + fl * floor_h + 0.85
                yb = max(yb, base_top + 0.90 if fl == 0 else yb)
                gh_ = min(1.55, floor_h - 1.25)
                if yb + gh_ > eave_y - 0.25:
                    continue
                ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                p0x, p0z = fr["p0"]
                qg = [(p0x + ux * margin + nx * 0.045, yb, p0z + uz * margin + nz * 0.045),
                      (p0x + ux * (L - margin) + nx * 0.045, yb, p0z + uz * (L - margin) + nz * 0.045),
                      (p0x + ux * (L - margin) + nx * 0.045, yb + gh_, p0z + uz * (L - margin) + nz * 0.045),
                      (p0x + ux * margin + nx * 0.045, yb + gh_, p0z + uz * margin + nz * 0.045)]
                if fl >= 1:
                    # Cycle 4: mullioned ribbon window band on upper commercial floors (shared texture)
                    try:
                        _wb = _c4_shared_tex(sc.mat_bank, "winband")
                    except Exception:
                        _wb = "THA7WindowAtlasDE"
                    _ur = max(1.0, round((L - 2.0 * margin) / 6.0))
                    if _wb != "THA7WindowAtlasDE":
                        _emit_quad_out_hint(sc, qg, _wb, (nx, nz),
                                            uvs=[(0.0, 0.0), (_ur, 0.0), (_ur, 1.0), (0.0, 1.0)])
                    else:
                        _emit_quad_out_hint(sc, qg, "THA7WindowAtlasDE", (nx, nz),
                                            uvs=[(0.05, 0.10), (0.45, 0.10), (0.45, 0.90), (0.05, 0.90)])
                    # Cycle 5: true 3D mullion fin depth + projecting head rail on near/hero ribbons
                    _mc5 = max(0, int(C5_MULLION_CAP.get(block_id, 0)) - int(stats.get("c5_mullion_used", 0)))
                    if _mc5 > 0 and ((i in _sf_edges) or (area >= 500.0 and L >= 12.0)):
                        _nfin = max(2, int(round((L - 2.0 * margin) / 2.35)))
                        _nmk = min(_nfin - 1, _mc5)
                        for _kf in range(1, _nmk + 1):
                            _uf = margin + (L - 2.0 * margin) * _kf / float(_nfin)
                            _f0, _f1 = _uf - 0.065, _uf + 0.065
                            qf = [(p0x + ux * _f0 + nx * 0.125, yb - 0.04, p0z + uz * _f0 + nz * 0.125),
                                  (p0x + ux * _f1 + nx * 0.125, yb - 0.04, p0z + uz * _f1 + nz * 0.125),
                                  (p0x + ux * _f1 + nx * 0.125, yb + gh_ + 0.04, p0z + uz * _f1 + nz * 0.125),
                                  (p0x + ux * _f0 + nx * 0.125, yb + gh_ + 0.04, p0z + uz * _f0 + nz * 0.125)]
                            _emit_quad_out_hint(sc, qf, "DarkMetalFrameDE", (nx, nz))
                            qr = [(p0x + ux * _f1 + nx * 0.045, yb - 0.04, p0z + uz * _f1 + nz * 0.045),
                                  (p0x + ux * _f1 + nx * 0.125, yb - 0.04, p0z + uz * _f1 + nz * 0.125),
                                  (p0x + ux * _f1 + nx * 0.125, yb + gh_ + 0.04, p0z + uz * _f1 + nz * 0.125),
                                  (p0x + ux * _f1 + nx * 0.045, yb + gh_ + 0.04, p0z + uz * _f1 + nz * 0.045)]
                            _emit_quad_out_hint(sc, qr, "DarkMetalFrameDE", (ux, uz))
                        if _nmk >= 1:
                            qt = [(p0x + ux * margin + nx * 0.108, yb + gh_, p0z + uz * margin + nz * 0.108),
                                  (p0x + ux * (L - margin) + nx * 0.108, yb + gh_, p0z + uz * (L - margin) + nz * 0.108),
                                  (p0x + ux * (L - margin) + nx * 0.108, yb + gh_ + 0.09, p0z + uz * (L - margin) + nz * 0.108),
                                  (p0x + ux * margin + nx * 0.108, yb + gh_ + 0.09, p0z + uz * margin + nz * 0.108)]
                            _emit_quad_out_hint(sc, qt, "DarkMetalFrameDE", (nx, nz))
                            stats["c5_mullion_edges"] = stats.get("c5_mullion_edges", 0) + 1
                        stats["c5_mullion_used"] = int(stats.get("c5_mullion_used", 0)) + _nmk
                else:
                    _emit_quad_out_hint(sc, qg, "THA7WindowAtlasDE", (nx, nz),
                                        uvs=[(0.05, 0.10), (0.45, 0.10), (0.45, 0.90), (0.05, 0.90)])
                qs = [(p0x + ux * margin + nx * 0.08, yb - 0.14, p0z + uz * margin + nz * 0.08),
                      (p0x + ux * (L - margin) + nx * 0.08, yb - 0.14, p0z + uz * (L - margin) + nz * 0.08),
                      (p0x + ux * (L - margin) + nx * 0.08, yb, p0z + uz * (L - margin) + nz * 0.08),
                      (p0x + ux * margin + nx * 0.08, yb, p0z + uz * margin + nz * 0.08)]
                _emit_quad_out_hint(sc, qs, "DarkMetalFrameDE", (nx, nz))
            continue

        u_off = min(0.85, L * 0.13)
        usable = max(0.8, L - 2.0 * u_off)
        if is_res:
            if is_street:
                nb = max(1, min(max_bays_res, int(round(usable / 4.6))))
            else:
                if lean:
                    nb = 1 if usable < 10.5 else 2
                else:
                    nb = max(1, min(2, int(round(usable / 5.2))))
            ww = min(1.25, (usable / max(1, nb)) * 0.42)
        else:
            nb = max(1, min(3 if lean else 4, int(round(usable / 5.6))))
            ww = min(1.55, (usable / max(1, nb)) * 0.44)
        if ww < 0.52:
            continue
        for fl in range(floors_w):
            if fl == 0 and i in _sf_edges:
                continue   # Cycle 4: storefront portal/glazing replaces generic ground-floor windows
            if fl == 0:
                wy0 = max(base_top + 0.90, emx + 0.90)
            else:
                wy0 = plinth_top + fl * floor_h + 0.80
            wh = min(1.40 if is_res else 1.50, floor_h - 1.12)
            if wh < 0.55:
                wh = 0.55
            if wy0 + wh > eave_y - 0.22:
                wy0 = max(base_top + 0.45, eave_y - 0.22 - wh)
                if fl == 0 and wy0 < emx + 0.90:
                    wy0 = emx + 0.90
                    wh = min(wh, eave_y - 0.10 - wy0)
                    if wh < 0.50:
                        continue
            # Cycle 3: per-block tiered deep 3D window frames + projecting sills.
            if is_street and wh >= 0.85 and area < 500.0:
                _ds = int(_tier.get("deep_street", 0))
                if named:
                    use_deep = True
                elif _ds >= 2 and fl <= 1:
                    use_deep = (idx % _ds == 0)
                else:
                    use_deep = False
            elif (not is_street) and is_res and wh >= 0.85 and area < 320.0 and fl == 0:
                _da = int(_tier.get("deep_all", 0))
                use_deep = bool(_da >= 2 and (idx % _da == 0))
            else:
                use_deep = False
            use_compact = bool((not is_street) and (not use_deep))
            if lean and is_street and not use_deep and idx % 2 == 0:
                use_compact = True
            # Cycle 14: budget trim - every 3rd anonymous small residential street house uses compact windows
            if (not named) and is_street and (not use_deep) and area < 300.0 and idx % 3 == 1:
                use_compact = True
            wstyle = "casement" if (is_street and (fl == 0 or use_deep) and not use_compact) else "simple"
            for bi in range(nb):
                uc = u_off + usable * (bi + 0.5) / nb
                _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style=wstyle, deep=use_deep, compact=use_compact)

    # Entry door on longest edge for residential (skipped on Cycle 4 hero houses w/ bespoke porch & storefront boxes; churches use Gothic portal extras)
    if is_res and floors >= 1 and not _hero_here and not _sf_ent and not _is_church:
        lens = [math.hypot(fp[(i + 1) % n][0] - fp[i][0], fp[(i + 1) % n][1] - fp[i][1]) for i in range(n)]
        mi = max(range(n), key=lambda i: lens[i])
        if lens[mi] >= 5.0:
            a, b = fp[mi], fp[(mi + 1) % n]
            fr = _face_frame(a, b)
            emx, _ = _edge_max_ground(sc, a, b)
            uc = fr["L"] * 0.5
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            dy0 = max(base_top, emx + 0.10)
            dh = min(2.08, eave_y - dy0 - 0.45)
            if dh >= 1.60:
                u0, u1 = uc - 0.48, uc + 0.48
                w_pts = [(p0x + ux * u0 + nx * 0.05, dy0, p0z + uz * u0 + nz * 0.05),
                         (p0x + ux * u1 + nx * 0.05, dy0, p0z + uz * u1 + nz * 0.05),
                         (p0x + ux * u1 + nx * 0.05, dy0 + dh, p0z + uz * u1 + nz * 0.05),
                         (p0x + ux * u0 + nx * 0.05, dy0 + dh, p0z + uz * u0 + nz * 0.05)]
                _emit_quad_out_hint(sc, w_pts, "DarkMetalFrameDE", (nx, nz))
                if (not lean and idx % 4 == 0) or named:
                    # small doorway canopy slab (only if outer edge is clear of asphalt)
                    cw = 0.72
                    yc = dy0 + dh + 0.10
                    can_ok = True
                    for du in (-cw, 0.0, cw):
                        if sc.is_asphalt(p0x + ux * (uc + du) + nx * 0.70, p0z + uz * (uc + du) + nz * 0.70):
                            can_ok = False
                            break
                    if can_ok:
                        cp = [(p0x + ux * (uc - cw) + nx * 0.02, yc, p0z + uz * (uc - cw) + nz * 0.02),
                              (p0x + ux * (uc + cw) + nx * 0.02, yc, p0z + uz * (uc + cw) + nz * 0.02),
                              (p0x + ux * (uc + cw) + nx * 0.70, yc, p0z + uz * (uc + cw) + nz * 0.70),
                              (p0x + ux * (uc - cw) + nx * 0.70, yc, p0z + uz * (uc - cw) + nz * 0.70)]
                        _emit_horizontal_quad(sc, [(p[0], p[2]) for p in cp], yc, "plinth_dark_de", upward=True)

    # Cycle 3: add wooden/steel low garden fence along street-facing plot side on half of houses
    # (handled in bulk by _add_plot_gardens / _add_continuous_hedges to avoid per-house cost)
    # Roof clutter: chimneys, dormers, balconies, commercial HVAC/skylights
    rng = random.Random(int(abs(cx * 17 + cz * 29)) % 100000)
    pitched_ok = (roof != "flat") and ((roof_top_y - eave_y) >= 0.80)
    # Cycle 3: more pitched-roof chimneys with cap plates (per-block tier)
    _chim_mod = max(1, int(_tier.get("chim", 4)))
    if pitched_ok and roof in ("gable", "hip", "half_hip", "cross_gable") and is_res and (idx % _chim_mod == 0):
        ch_y = roof_top_y - roof_rise * 0.40
        cw = 0.28 if idx % 4 else 0.34
        coff = ((idx * 37) % 7 - 3) * 0.22
        chx, chz = cx + coff, cz
        if not any(sc.is_asphalt(chx + dx_, chz + dz_) for dx_ in (-cw, 0.0, cw) for dz_ in (-cw, 0.0, cw)):
            _add_world_box(sc, chx - cw, chx + cw, ch_y, roof_top_y + 0.62, chz - cw, chz + cw,
                           "brick_red_de" if idx % 3 else "brick_sand_de", uv_scale=1.0)
            # chimney cap plate + crown
            _add_world_box(sc, chx - cw - 0.06, chx + cw + 0.06, roof_top_y + 0.62, roof_top_y + 0.74,
                           chz - cw - 0.06, chz + cw + 0.06, "plinth_dark_de", uv_scale=1.0)
    # Cycle 3: more pitched-roof dormers with glazed casement window + gable prism (per-block tier)
    _dorm_mod = max(1, int(_tier.get("dormer", 5)))
    if pitched_ok and roof in ("gable", "hip", "half_hip", "cross_gable") and is_res and floors >= 2 and roof_rise >= 1.50 and (idx % _dorm_mod == 0):
        try:
            obb, met = kbk.oriented_rect_from_poly(fp)
            yaw = met["yaw_rad"]
            ux_d, uz_d = math.cos(yaw), math.sin(yaw)
            sx_d, sz_d = -uz_d, ux_d
            L_m, W_m = met["length"], met["width"]
            if W_m > L_m * 1.12:
                ux_d, uz_d, sx_d, sz_d = sx_d, sz_d, -ux_d, -uz_d
                L_m, W_m = W_m, L_m
            d_off = ((idx * 3) % 5 - 2) * min(1.6, L_m * 0.19)
            slope_shift = W_m * 0.24
            dcx = cx + ux_d * d_off + sx_d * slope_shift
            dcz = cz + uz_d * d_off + sz_d * slope_shift
            if not any(sc.is_asphalt(dcx + kx * sx_d + kz * ux_d, dcz + kx * sz_d + kz * uz_d)
                       for kx in (-0.95, 0.0, 0.95) for kz in (-0.85, 0.0, 0.85)):
                dy0 = roof_top_y - roof_rise * 0.58
                _emit_oriented_box(sc, dcx, dcz, ux_d, uz_d, 1.62, 1.40, dy0, dy0 + 0.96, wall_mat)
                # dormer front window (THA7 glass) + frame bar on down-slope (+sx) face
                wc_x = dcx + sx_d * 0.715
                wc_z = dcz + sz_d * 0.715
                wy_c = dy0 + 0.42
                wq = [(wc_x - ux_d * 0.50, wy_c, wc_z - uz_d * 0.50),
                      (wc_x + ux_d * 0.50, wy_c, wc_z + uz_d * 0.50),
                      (wc_x + ux_d * 0.50, wy_c + 0.44, wc_z + uz_d * 0.50),
                      (wc_x - ux_d * 0.50, wy_c + 0.44, wc_z - uz_d * 0.50)]
                _emit_quad_out_hint(sc, wq, "THA7WindowAtlasDE", (sx_d, sz_d),
                                    uvs=[(0.06, 0.06), (0.46, 0.06), (0.46, 0.94), (0.06, 0.94)])
                # small ridge roof + gable prism
                _emit_oriented_box(sc, dcx, dcz, ux_d, uz_d, 1.78, 1.56, dy0 + 0.96, dy0 + 1.10, roof_mat)
                if roof_rise >= 1.75:
                    y_ap = dy0 + 1.42
                    fb = [(dcx - sx_d * 0.76 - ux_d * 0.88, dy0 + 1.10, dcz - sz_d * 0.76 - uz_d * 0.88),
                          (dcx - sx_d * 0.76 + ux_d * 0.88, dy0 + 1.10, dcz - sz_d * 0.76 + uz_d * 0.88),
                          (dcx + sx_d * 0.76 + ux_d * 0.88, dy0 + 1.10, dcz + sz_d * 0.76 + uz_d * 0.88),
                          (dcx + sx_d * 0.76 - ux_d * 0.88, dy0 + 1.10, dcz + sz_d * 0.76 - uz_d * 0.88)]
                    ap = (dcx, y_ap, dcz)
                    for (pa, pb, oh) in ((fb[0], fb[1], (-sx_d, -sz_d)), (fb[2], fb[3], (sx_d, sz_d))):
                        l_pa, l_pb, l_ap = sc.to_local(*pa), sc.to_local(*pb), sc.to_local(*ap)
                        e1 = (l_pb[0]-l_pa[0], l_pb[1]-l_pa[1], l_pb[2]-l_pa[2])
                        e2 = (l_ap[0]-l_pa[0], l_ap[1]-l_pa[1], l_ap[2]-l_pa[2])
                        cn = (e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2])
                        tri = [l_pa, l_pb, l_ap]
                        if cn[0]*oh[0] + cn[1]*(-oh[1]) < 0.0:
                            tri = [l_pa, l_ap, l_pb]
                        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in tri], roof_mat,
                                         uvs=[(0, 0), (1, 0), (0.5, 1)], smooth=False)
        except Exception:
            pass
    if roof == "flat" and area >= 180.0 and not lean or (roof == "flat" and area >= 420.0):
        hv_n = 2 if area >= 700.0 else 1
        for k in range(hv_n):
            ox = (rng.random() - 0.5) * min(11.0, math.sqrt(area) * 0.34)
            oz = (rng.random() - 0.5) * min(9.0, math.sqrt(area) * 0.28)
            bw, bd, bh = 2.1, 1.5, 1.05
            if _pt_in_poly_early((cx + ox, cz + oz), _shrink_toward(fp, 0.72)):
                _add_world_box(sc, cx + ox - bw / 2, cx + ox + bw / 2, roof_top_y, roof_top_y + bh,
                               cz + oz - bd / 2, cz + oz + bd / 2, "GalvSteelDE", uv_scale=1.0)
        if area >= 480.0:
            sw, sd = 3.6, 1.15
            sy = roof_top_y + 0.14
            _add_world_box(sc, cx - sw / 2, cx + sw / 2, roof_top_y, sy, cz - sd / 2, cz + sd / 2, "plinth_dark_de", uv_scale=1.0)
            _emit_horizontal_quad(sc, [(cx - sw / 2 + 0.12, cz - sd / 2 + 0.10), (cx + sw / 2 - 0.12, cz - sd / 2 + 0.10),
                                       (cx + sw / 2 - 0.12, cz + sd / 2 - 0.10), (cx - sw / 2 + 0.12, cz + sd / 2 - 0.10)],
                                  sy + 0.015, "SpandrelPanelDE", upward=True)
    if is_res and floors >= 2 and (not _hero_here) and (idx % (13 if lean else 7) == 0):
        lens = [math.hypot(fp[(i + 1) % n][0] - fp[i][0], fp[(i + 1) % n][1] - fp[i][1]) for i in range(n)]
        mi = max(range(n), key=lambda i: lens[i])
        if lens[mi] >= 6.0:
            a, b = fp[mi], fp[(mi + 1) % n]
            fr = _face_frame(a, b)
            uc = fr["L"] * 0.5
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            for fl in range(1, min(floors, 3)):
                by = plinth_top + fl * floor_h + 0.05
                bw, bd = 2.4, 1.0
                bal_ok = True
                for du in (-bw * 0.5, 0.0, bw * 0.5):
                    if sc.is_asphalt(p0x + ux * (uc + du) + nx * bd, p0z + uz * (uc + du) + nz * bd):
                        bal_ok = False
                        break
                if not bal_ok:
                    continue
                pts = [(p0x + ux * (uc + du) + nx * dd, by, p0z + uz * (uc + du) + nz * dd)
                       for du, dd in ((-bw / 2, 0.0), (bw / 2, 0.0), (bw / 2, bd), (-bw / 2, bd))]
                _emit_horizontal_quad(sc, [(p[0], p[2]) for p in pts], by, "plinth_dark_de", upward=True)
                _emit_quad_out_hint(sc, [(pts[2][0], by + 0.02, pts[2][2]), (pts[3][0], by + 0.02, pts[3][2]),
                                         (pts[3][0], by + 0.98, pts[3][2]), (pts[2][0], by + 0.98, pts[2][2])],
                                    "GalvSteelDE", (nx, nz))

    _reg_collision_safe(sc, f"{block_id}_b{idx:03d}", "building", fp, gmin_all, eave_y - gmin_all + 0.3)
    stats["blds"] += 1
    if is_lod2:
        stats["lod2_built"] += 1
    return {"fp": fp, "eave_y": eave_y, "roof": roof, "h_total": h_total, "rise": roof_rise,
            "wall": wall_mat, "roof_mat": roof_mat, "gmax": gmax_all, "floors": floors, "floor_h": floor_h,
            "box_id": _box_id, "base_top": base_top, "plinth_top": plinth_top, "edge_gy": list(edge_gy)}


# ---------------------------------------------------------------------------
# Bespoke extras: signs, Jakobuskirche tower, SMA-Parkhaus deck, Wichtelbrunnenbad
# ---------------------------------------------------------------------------

def _add_sign_on_edge(sc, fr, uc, y0, height, width, mat_key, stats):
    """Emit a fascia sign quad on a facade edge frame at height y0..y0+height."""
    L = fr["L"]
    hw = min(width, L * 0.82) * 0.5
    uc = max(hw + 0.25, min(L - hw - 0.25, uc))
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    d = 0.09
    pts = [(p0x + ux * (uc - hw) + nx * d, y0, p0z + uz * (uc - hw) + nz * d),
           (p0x + ux * (uc + hw) + nx * d, y0, p0z + uz * (uc + hw) + nz * d),
           (p0x + ux * (uc + hw) + nx * d, y0 + height, p0z + uz * (uc + hw) + nz * d),
           (p0x + ux * (uc - hw) + nx * d, y0 + height, p0z + uz * (uc - hw) + nz * d)]
    _emit_quad_out_hint(sc, pts, mat_key, (nx, nz), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    stats["signs"] = stats.get("signs", 0) + 1


def _add_named_signs(sc, stats):
    mb = sc.mat_bank
    info = stats.get("named_info") or {}
    block_id = str(stats.get("block_id", ""))
    for key, text, bg, fg in SIGN_SPECS:
        matches = [nm for nm in info if key in nm]
        if not matches:
            continue
        for nm in matches[:1]:
            rec = info[nm]
            if rec.get("box_id") in STOREFRONTS:
                continue
            fp = rec["fp"]
            n = len(fp)
            # pick the longest edge (likely street-facing)
            lens = [math.hypot(fp[(i + 1) % n][0] - fp[i][0], fp[(i + 1) % n][1] - fp[i][1]) for i in range(n)]
            mi = max(range(n), key=lambda i: lens[i])
            if lens[mi] < 5.5:
                continue
            fr = _face_frame(fp[mi], fp[(mi + 1) % n])
            # choose width fitting height; sign at ~2/3 of ground-floor / fascia height
            y0 = max(rec["gmax"] + 2.0, rec["eave_y"] - min(rec["floor_h"] * 0.55, 2.6))
            if rec["roof"] == "flat":
                y0 = rec["eave_y"] - 1.15
            h_s = 0.95 if rec["roof"] == "flat" else 0.85
            w_s = min(11.0, max(4.0, lens[mi] * 0.42))
            try:
                mat_key = mb.make_shop_sign_tex(text, bg_rgb=bg, fg_rgb=fg)
                _add_sign_on_edge(sc, fr, fr["L"] * 0.5, y0, h_s, w_s, mat_key, stats)
                # Cycle 3: add a second fascia sign on hero commercial/civic sites only (save textures on housing)
                _HERO2 = ("rewe", "bahr", "musikpark", "wyndham", "kasseler werkstatt", "wichtelbrunnen",
                          "sma gebaeude 65", "hessisches amt", "cafe del sol", "lasertag", "vermessungsbuero")
                if block_id == "n1":
                    _HERO2 = ("rewe", "bahr", "hessisches amt")
                if rec.get("fp") is not None and len(fp) >= 4 and key in _HERO2 and lens[mi] >= 10.0:
                    order = sorted(range(n), key=lambda i: -lens[i])
                    mi2 = None
                    for ii in order[1:]:
                        if lens[ii] >= 6.5 and abs(ii - mi) not in (0, n - 1, n + 1):
                            mi2 = ii
                            break
                    if mi2 is not None and (rec["eave_y"] - rec["gmax"]) >= 5.5:
                        fr2 = _face_frame(fp[mi2], fp[(mi2 + 1) % n])
                        y0b = max(rec["gmax"] + 2.0, rec["eave_y"] - min(rec["floor_h"] * 0.55, 2.6))
                        if rec["roof"] == "flat":
                            y0b = rec["eave_y"] - 1.15
                        w_s2 = min(9.5, max(4.0, lens[mi2] * 0.40))
                        _add_sign_on_edge(sc, fr2, fr2["L"] * 0.5, y0b, h_s, w_s2, mat_key, stats)
            except Exception as e:
                print("[warn] sign", text, e)


def _emit_polygon_fan_out(sc, cx, cy, cz, t1x, t1z, ox, oz, d_off, pts_uy, mat, uv=None):
    """Emit a convex fan/polygon lying in a vertical facade plane (normal along outward (ox,oz)).
    pts_uy: list of (u, y) offsets relative to (cx,cy,cz); u along tangent t1=(t1x,t1z)."""
    def W(u, y, d=d_off):
        return (cx + t1x * u + ox * d, cy + y, cz + t1z * u + oz * d)
    # fan center = average
    cu = sum(p[0] for p in pts_uy) / len(pts_uy)
    cyc = sum(p[1] for p in pts_uy) / len(pts_uy)
    cw = sc.to_local(*W(cu, cyc))
    for k in range(len(pts_uy)):
        ua, ya = pts_uy[k]
        ub, yb = pts_uy[(k + 1) % len(pts_uy)]
        pa = sc.to_local(*W(ua, ya))
        pb = sc.to_local(*W(ub, yb))
        e1 = (pa[0] - cw[0], pa[1] - cw[1], pa[2] - cw[2])
        e2 = (pb[0] - cw[0], pb[1] - cw[1], pb[2] - cw[2])
        cn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2])
        tri = [cw, pa, pb] if (cn[0] * ox + cn[1] * (-oz)) >= 0.0 else [cw, pb, pa]
        idxs = [sc.mesh.add_vert(*p) for p in tri]
        sc.mesh.add_face(idxs, mat, uvs=uv or [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)


def _build_jakobuskirche_tower(sc, stats):
    """Bespoke sandstone bell tower with slate spire & cross at Jakobuskirche NW corner.
    Cycle 3: true 3D belfry louver slats + stone surrounds, octagonal clock dials with rim & hands,
    tower lancet windows, and sandstone entrance portal."""
    tx, tz = 10467.5, -5649.5
    if sc.is_asphalt(tx, tz):
        tx, tz = 10476.0, -5649.0
    gz = min(sc.ground_y(tx + dx, tz + dz) for dx in (-2.4, 0, 2.4) for dz in (-2.4, 0, 2.4))
    s = 2.35  # half side (4.7m square)
    # Buried foundation + stone shaft
    _add_world_box(sc, tx - s, tx + s, gz - 1.8, gz + 0.6, tz - s, tz + s, "plinth_dark_de", uv_scale=0.5)
    _add_world_box(sc, tx - s, tx + s, gz + 0.6, gz + 21.5, tz - s, tz + s, "SandstoneBuffDE", uv_scale=0.5)
    # Corner buttresses
    for bx in (-1, 1):
        for bz in (-1, 1):
            _add_world_box(sc, tx + bx * 2.12 - 0.36, tx + bx * 2.12 + 0.36, gz - 1.8, gz + 14.0,
                           tz + bz * 2.12 - 0.36, tz + bz * 2.12 + 0.36, "SandstoneBuffDE", uv_scale=0.5)
    # Corbel cornice bands (mid-tower, belfry base, belfry head, clock band)
    for (yb, yt, ext) in ((13.6, 14.15, 2.62), (14.95, 15.22, 2.52), (19.05, 19.28, 2.52), (21.35, 21.85, 2.62)):
        _add_world_box(sc, tx - ext, tx + ext, gz + yb, gz + yt, tz - ext, tz + ext, "SandstoneBuffDE", uv_scale=0.5)
    # Four faces: index 0..3 -> outward (ox,oz), tangent t1=(oz,-ox)
    for ang in (0, 1, 2, 3):
        a = ang * math.pi * 0.5
        ox, oz = math.sin(a), math.cos(a)
        t1x, t1z = oz, -ox
        px, pz = tx + ox * 2.35, tz + oz * 2.35
        # ---- Belfry opening: dark recessed backing + stone surround + 6 3D slatted louvers ----
        _emit_quad_out_hint(sc, [(px - t1x * 0.84 + ox * 0.02, gz + 15.30, pz - t1z * 0.84 + oz * 0.02),
                                 (px + t1x * 0.84 + ox * 0.02, gz + 15.30, pz + t1z * 0.84 + oz * 0.02),
                                 (px + t1x * 0.84 + ox * 0.02, gz + 18.95, pz + t1z * 0.84 + oz * 0.02),
                                 (px - t1x * 0.84 + ox * 0.02, gz + 18.95, pz - t1z * 0.84 + oz * 0.02)],
                            "DarkMetalFrameDE", (ox, oz), uvs=[(0.05, 0.10), (0.45, 0.10), (0.45, 0.90), (0.05, 0.90)])
        # stone jambs + lintel + sill
        for (u0, u1, y0_, y1_) in ((-1.02, -0.82, 15.22, 19.05), (0.82, 1.02, 15.22, 19.05),
                                   (-1.02, 1.02, 18.95, 19.14), (-1.02, 1.02, 15.14, 15.32)):
            _emit_quad_out_hint(sc, [(px + t1x * u0 + ox * 0.13, gz + y0_, pz + t1z * u0 + oz * 0.13),
                                     (px + t1x * u1 + ox * 0.13, gz + y0_, pz + t1z * u1 + oz * 0.13),
                                     (px + t1x * u1 + ox * 0.13, gz + y1_, pz + t1z * u1 + oz * 0.13),
                                     (px + t1x * u0 + ox * 0.13, gz + y1_, pz + t1z * u0 + oz * 0.13)],
                                "SandstoneBuffDE", (ox, oz))
        # 6 protruding sloped louver slats (top surface + front lip)
        for k in range(6):
            ys = gz + 15.48 + k * 0.55
            _emit_quad_out_hint(sc, [(px - t1x * 0.80 + ox * 0.03, ys, pz - t1z * 0.80 + oz * 0.03),
                                     (px + t1x * 0.80 + ox * 0.03, ys, pz + t1z * 0.80 + oz * 0.03),
                                     (px + t1x * 0.80 + ox * 0.22, ys + 0.12, pz + t1z * 0.80 + oz * 0.22),
                                     (px - t1x * 0.80 + ox * 0.22, ys + 0.12, pz - t1z * 0.80 + oz * 0.22)],
                                "plinth_dark_de", (ox, 1.0))
            _emit_quad_out_hint(sc, [(px - t1x * 0.80 + ox * 0.22, ys + 0.01, pz - t1z * 0.80 + oz * 0.22),
                                     (px + t1x * 0.80 + ox * 0.22, ys + 0.01, pz + t1z * 0.80 + oz * 0.22),
                                     (px + t1x * 0.80 + ox * 0.22, ys + 0.12, pz + t1z * 0.80 + oz * 0.22),
                                     (px - t1x * 0.80 + ox * 0.22, ys + 0.12, pz - t1z * 0.80 + oz * 0.22)],
                                "SandstoneBuffDE", (ox, oz))
        # ---- Clock dial: dark outer octagon rim + white octagonal dial + 2 hands + hub ----
        cxc, cyc, czc = px, gz + 20.20, pz
        ring_out = [(0.76 * math.cos(k * math.pi / 4.0 + 0.3927), 0.76 * math.sin(k * math.pi / 4.0 + 0.3927)) for k in range(8)]
        ring_in = [(0.64 * math.cos(k * math.pi / 4.0 + 0.3927), 0.64 * math.sin(k * math.pi / 4.0 + 0.3927)) for k in range(8)]
        _emit_polygon_fan_out(sc, cxc, cyc, czc, t1x, t1z, ox, oz, 0.10, ring_out, "DarkMetalFrameDE")
        _emit_polygon_fan_out(sc, cxc, cyc, czc, t1x, t1z, ox, oz, 0.14, ring_in, "WhiteAccentDE")
        # hands: minute (up to 12) and hour (toward ~10 o'clock)
        for (ang_deg, hl, hw) in ((0.0, 0.54, 0.052), (55.0, 0.36, 0.075)):
            ar = math.radians(ang_deg)
            # hand direction in (u,y) plane: rotate up-vector (0,1) by -ang (clockwise = negative u)
            du_, dy_ = -math.sin(ar), math.cos(ar)
            pu_, py_ = math.cos(ar) * hw, math.sin(ar) * hw
            q = [(-du_ * 0.06 - pu_, -dy_ * 0.06 - py_), (du_ * hl - pu_, dy_ * hl - py_),
                 (du_ * hl + pu_, dy_ * hl + py_), (-du_ * 0.06 + pu_, -dy_ * 0.06 + py_)]
            _emit_quad_out_hint(sc, [(cxc + t1x * u + ox * 0.19, cyc + y, czc + t1z * u + oz * 0.19) for (u, y) in q],
                                "DarkMetalFrameDE", (ox, oz))
        hub = [(-0.09, -0.09), (0.09, -0.09), (0.09, 0.09), (-0.09, 0.09)]
        _emit_quad_out_hint(sc, [(cxc + t1x * u + ox * 0.21, cyc + y, czc + t1z * u + oz * 0.21) for (u, y) in hub],
                            "plinth_dark_de", (ox, oz))
        # ---- Tower lancet windows (2 tall narrow Gothic slits per face, sandstone surround) ----
        for (wy, wh_) in ((5.2, 2.5), (9.2, 2.5)):
            u_l = 0.0
            w_l = 0.27
            for (u0, u1, y0_, y1_) in ((-w_l - 0.12, -w_l, wy - 0.12, wy + wh_ + 0.12), (w_l, w_l + 0.12, wy - 0.12, wy + wh_ + 0.12),
                                       (-w_l - 0.12, w_l + 0.12, wy - 0.18, wy), (-w_l - 0.12, w_l + 0.12, wy + wh_, wy + wh_ + 0.20)):
                _emit_quad_out_hint(sc, [(px + t1x * u0 + ox * 0.09, gz + y0_, pz + t1z * u0 + oz * 0.09),
                                         (px + t1x * u1 + ox * 0.09, gz + y0_, pz + t1z * u1 + oz * 0.09),
                                         (px + t1x * u1 + ox * 0.09, gz + y1_, pz + t1z * u1 + oz * 0.09),
                                         (px + t1x * u0 + ox * 0.09, gz + y1_, pz + t1z * u0 + oz * 0.09)],
                                    "SandstoneBuffDE", (ox, oz))
            _emit_quad_out_hint(sc, [(px - t1x * w_l + ox * 0.05, gz + wy, pz - t1z * w_l + oz * 0.05),
                                     (px + t1x * w_l + ox * 0.05, gz + wy, pz + t1z * w_l + oz * 0.05),
                                     (px + t1x * w_l + ox * 0.05, gz + wy + wh_, pz + t1z * w_l + oz * 0.05),
                                     (px - t1x * w_l + ox * 0.05, gz + wy + wh_, pz - t1z * w_l + oz * 0.05)],
                                "THA7WindowAtlasDE", (ox, oz), uvs=[(0.06, 0.06), (0.46, 0.06), (0.46, 0.94), (0.06, 0.94)])
        # ---- Stone string course band at gz+4.05 ----
        _emit_quad_out_hint(sc, [(px - t1x * 2.36 + ox * 0.14, gz + 3.95, pz - t1z * 2.36 + oz * 0.14),
                                 (px + t1x * 2.36 + ox * 0.14, gz + 3.95, pz + t1z * 2.36 + oz * 0.14),
                                 (px + t1x * 2.36 + ox * 0.14, gz + 4.20, pz + t1z * 2.36 + oz * 0.14),
                                 (px - t1x * 2.36 + ox * 0.14, gz + 4.20, pz - t1z * 2.36 + oz * 0.14)],
                            "SandstoneBuffDE", (ox, oz))
        # ---- Sandstone portal on north (-z) and west (-x) free faces ----
        if ang in (2, 3):
            gy_p = sc.ground_y(px + ox * 0.15, pz + oz * 0.15)
            dw, dh_ = 0.62, 2.35
            for (u0, u1, y0_, y1_) in ((-dw - 0.18, -dw, gy_p - 0.15, gy_p + dh_ + 0.22), (dw, dw + 0.18, gy_p - 0.15, gy_p + dh_ + 0.22),
                                       (-dw - 0.18, dw + 0.18, gy_p + dh_, gy_p + dh_ + 0.30)):
                _emit_quad_out_hint(sc, [(px + t1x * u0 + ox * 0.16, y0_, pz + t1z * u0 + oz * 0.16),
                                         (px + t1x * u1 + ox * 0.16, y0_, pz + t1z * u1 + oz * 0.16),
                                         (px + t1x * u1 + ox * 0.16, y1_, pz + t1z * u1 + oz * 0.16),
                                         (px + t1x * u0 + ox * 0.16, y1_, pz + t1z * u0 + oz * 0.16)],
                                    "SandstoneBuffDE", (ox, oz))
            _emit_quad_out_hint(sc, [(px - t1x * dw + ox * 0.11, gy_p, pz - t1z * dw + oz * 0.11),
                                     (px + t1x * dw + ox * 0.11, gy_p, pz + t1z * dw + oz * 0.11),
                                     (px + t1x * dw + ox * 0.11, gy_p + dh_, pz + t1z * dw + oz * 0.11),
                                     (px - t1x * dw + ox * 0.11, gy_p + dh_, pz - t1z * dw + oz * 0.11)],
                                "brick_sand_de", (ox, oz))
            # center door seam
            _emit_quad_out_hint(sc, [(px - t1x * 0.03 + ox * 0.135, gy_p + 0.05, pz - t1z * 0.03 + oz * 0.135),
                                     (px + t1x * 0.03 + ox * 0.135, gy_p + 0.05, pz + t1z * 0.03 + oz * 0.135),
                                     (px + t1x * 0.03 + ox * 0.135, gy_p + dh_ - 0.08, pz + t1z * 0.03 + oz * 0.135),
                                     (px - t1x * 0.03 + ox * 0.135, gy_p + dh_ - 0.08, pz - t1z * 0.03 + oz * 0.135)],
                                "plinth_dark_de", (ox, oz))
    # Slate spire pyramid to gz + 31.8
    top_y = gz + 31.8
    base_y = gz + 21.85
    r_s = 2.55
    cb = [(tx - r_s, base_y, tz - r_s), (tx + r_s, base_y, tz - r_s),
          (tx + r_s, base_y, tz + r_s), (tx - r_s, base_y, tz + r_s)]
    apex_l = sc.to_local(tx, top_y, tz)
    for k in range(4):
        c0 = sc.to_local(*cb[k])
        c1 = sc.to_local(*cb[(k + 1) % 4])
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (c0, c1, apex_l)], "roof_slate_de",
                         uvs=[(0, 0), (1, 0), (0.5, 1)], smooth=False)
    # Cross finial
    _add_world_box(sc, tx - 0.07, tx + 0.07, top_y - 0.2, top_y + 2.9, tz - 0.07, tz + 0.07, "GalvSteelDE", uv_scale=1.0)
    _add_world_box(sc, tx - 0.68, tx + 0.68, top_y + 1.85, top_y + 2.05, tz - 0.07, tz + 0.07, "GalvSteelDE", uv_scale=1.0)
    stats["hero_tower"] = True


def _build_sma_parkhaus_clipped(sc, stats):
    """Clipped eastern portion of SMA-Parkhaus (x 9605..9711) as an elevated multi-bay
    parking deck: columns on asphalt-free clear spots + 2 elevated decks + stair cores
    + PARKHAUS fascia. Deck vertices stay >= +5.45 m above max FSB road/ground."""
    ang = math.radians(28.7)
    ca, sa = math.cos(ang), math.sin(ang)
    # Clear bay centers (verified asphalt-free 24x10m bars inside clipped OSM polygon)
    bays = [(9654, -6632), (9666, -6624), (9678, -6616), (9690, -6606)]
    # Compute max ground/road beneath all bay plate corners
    y_ref = 139.0
    for (bx, bz) in bays:
        for du in (-11.5, -5.75, 0.0, 5.75, 11.5):
            for dv in (-5.0, 0.0, 5.0):
                px = bx + du * ca - dv * sa
                pz = bz + du * sa + dv * ca
                try:
                    y_ref = max(y_ref, float(sc.fsb.surface_y(px, pz, mode="max_ground")), float(sc.ground_y(px, pz)))
                except Exception:
                    y_ref = max(y_ref, float(sc.ground_y(px, pz)))
    deck1_y = y_ref + 5.50
    deck2_y = deck1_y + 2.95
    top_y = deck2_y + 0.45

    def _spot_clear(px, pz, rad):
        if sc.is_asphalt(px, pz):
            return False
        for rr in (rad * 0.5, rad):
            for k in range(8):
                a = k * math.pi / 4.0
                if sc.is_asphalt(px + rr * math.cos(a), pz + rr * math.sin(a)):
                    return False
        return True

    # Columns at clear corners of each bay module
    col_pts = set()
    for (bx, bz) in bays:
        for du in (-9.5, 0.0, 9.5):
            for dv in (-3.6, 3.6):
                px = bx + du * ca - dv * sa
                pz = bz + du * sa + dv * ca
                if _spot_clear(px, pz, 0.55):
                    col_pts.add((round(px, 1), round(pz, 1)))
    for (px, pz) in sorted(col_pts):
        gy = sc.ground_y(px, pz)
        _emit_oriented_box(sc, px, pz, ca, sa, 0.42, 0.42, gy - 0.6, top_y, "ConcreteLightDE")
    # Elevated deck plates per bay (middle slab + covered roof deck with parapet band)
    for (bx, bz) in bays:
        for (y_deck, mat) in ((deck1_y, "concrete_conc"), (deck2_y, "RoofMetalLightDE")):
            L, W = 23.0, 10.0
            hl, hw = L * 0.5, W * 0.5
            corners = [(bx - hl * ca + hw * sa, bz - hl * sa - hw * ca),
                       (bx + hl * ca + hw * sa, bz + hl * sa - hw * ca),
                       (bx + hl * ca - hw * sa, bz + hl * sa + hw * ca),
                       (bx - hl * ca - hw * sa, bz - hl * sa + hw * ca)]
            l_c = [sc.to_local(c[0], y_deck, c[1]) for c in corners]
            e1 = (l_c[1][0] - l_c[0][0], l_c[1][1] - l_c[0][1])
            e2 = (l_c[3][0] - l_c[0][0], l_c[3][1] - l_c[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                l_c = [l_c[0], l_c[3], l_c[2], l_c[1]]
                corners = [corners[0], corners[3], corners[2], corners[1]]
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in l_c], mat,
                             uvs=[(0, 0), (L * 0.4, 0), (L * 0.4, W * 0.4), (0, W * 0.4)], smooth=False)
            band_h = 2.35 if y_deck == deck2_y else 0.26
            for i in range(4):
                a, b = corners[i], corners[(i + 1) % 4]
                mx, mz = (a[0] + b[0]) * 0.5 - bx, (a[1] + b[1]) * 0.5 - bz
                ml = math.hypot(mx, mz) or 1.0
                _emit_quad_out_hint(sc, [(a[0], y_deck, a[1]), (b[0], y_deck, b[1]),
                                         (b[0], y_deck + band_h, b[1]), (a[0], y_deck + band_h, a[1])],
                                    "ConcreteLightDE" if y_deck == deck2_y else "plinth_dark_de", (mx / ml, mz / ml))
    # Two stair / lift cores (solid concrete shafts) on clear spots only
    for (sx, sz) in ((9656.0, -6640.0), (9688.0, -6602.0)):
        if not _spot_clear(sx, sz, 2.4):
            continue
        gy = sc.ground_y(sx, sz)
        _emit_oriented_box(sc, sx, sz, ca, sa, 4.6, 3.8, gy - 0.8, top_y + 1.4, "ConcreteLightDE")
        _emit_oriented_box(sc, sx, sz, ca, sa, 4.9, 4.1, top_y + 1.4, top_y + 1.75, "RoofMetalLightDE")
    # PARKHAUS sign on the east-facing end of highest bay
    try:
        mat_key = sc.mat_bank.make_shop_sign_tex("PARKHAUS", bg_rgb=(30, 64, 122), fg_rgb=(248, 248, 250))
        fr = _face_frame((9668.0, -6598.0), (9706.0, -6619.0))
        _add_sign_on_edge(sc, fr, fr["L"] * 0.5, deck2_y + 0.15, 1.15, 9.0, mat_key, stats)
    except Exception as e:
        print("[warn] parkhaus sign", e)
    stats["sma_parkhaus"] = True


def _build_wichtelbrunnen_extras(sc, rec, stats):
    """Blue roof lantern + glazed entrance canopy + parking bays + WICHTELBRUNNENBAD sign."""
    if not rec:
        return
    fp = rec["fp"]
    cx, cz = _poly_centroid(fp)
    shrunk = _shrink_toward(fp, 0.72)
    if not _pt_in_poly_early((cx, cz), shrunk):
        return
    if any(sc.is_asphalt(cx + dx_, cz + dz_) for dx_ in (-2.6, 0.0, 2.6) for dz_ in (-2.2, 0.0, 2.2)):
        return
    top_y = rec["eave_y"] + 0.55
    # Glazed skylight lantern box on flat roof
    _add_world_box(sc, cx - 2.6, cx + 2.6, top_y, top_y + 1.25, cz - 2.2, cz + 2.2, "WhiteAccentDE", uv_scale=1.0)
    _emit_horizontal_quad(sc, [(cx - 2.4, cz - 2.0), (cx + 2.4, cz - 2.0), (cx + 2.4, cz + 2.0), (cx - 2.4, cz + 2.0)],
                          top_y + 1.27, "THA7WindowAtlasDE", upward=True)
    # Cycle 3: crisp projecting entrance canopy + blue fascia band on the main (NW) swimming-hall facade
    gmax = float(rec.get("gmax", sc.ground_y(cx, cz)))
    # NW edge of actual Wichtelbrunnenbad polygon: (10947.3,-6691.2) -> (10921.2,-6663.2), outward (-0.60,-0.80)
    a_e = (10947.3, -6691.2)
    b_e = (10921.2, -6663.2)
    fr = _face_frame(a_e, b_e)  # outward normal (-0.603,-0.798) = NW toward pool forecourt
    # verify frame normal orientation points away from building centroid
    if (cx - a_e[0]) * fr["nx"] + (cz - a_e[1]) * fr["nz"] > 0.0:
        fr = _face_frame(b_e, a_e)
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    uc = fr["L"] * 0.5
    y_c = gmax + 3.05
    can_ok = True
    for du in (-3.3, -1.6, 0.0, 1.6, 3.3):
        for dd in (0.9, 1.9, 2.7):
            qx = p0x + ux * (uc + du) + nx * dd
            qz = p0z + uz * (uc + du) + nz * dd
            if sc.is_asphalt(qx, qz):
                can_ok = False
                break
        if not can_ok:
            break
    if can_ok:
        # glass canopy roof panel + white steel edge fascia
        cp = [(p0x + ux * (uc - 3.3) + nx * 0.05, y_c, p0z + uz * (uc - 3.3) + nz * 0.05),
              (p0x + ux * (uc + 3.3) + nx * 0.05, y_c, p0z + uz * (uc + 3.3) + nz * 0.05),
              (p0x + ux * (uc + 3.3) + nx * 2.75, y_c - 0.10, p0z + uz * (uc + 3.3) + nz * 2.75),
              (p0x + ux * (uc - 3.3) + nx * 2.75, y_c - 0.10, p0z + uz * (uc - 3.3) + nz * 2.75)]
        _emit_quad_up(sc, [cp[0], cp[1], cp[2], cp[3]], "THA7WindowAtlasDE")
        _emit_quad_out_hint(sc, [cp[3], cp[2], cp[1], cp[0]], "THA7WindowAtlasDE", (0.0, -1.0))
        # outer white fascia beam
        _emit_quad_out_hint(sc, [(cp[3][0], cp[3][1] - 0.22, cp[3][2]), (cp[2][0], cp[2][1] - 0.22, cp[2][2]),
                                 (cp[2][0], cp[2][1] + 0.06, cp[2][2]), (cp[3][0], cp[3][1] + 0.06, cp[3][2])],
                            "WhiteAccentDE", (nx, nz))
        # two white steel posts anchored into ground (buried 0.4 m)
        for du in (-3.0, 3.0):
            gx = p0x + ux * (uc + du) + nx * 2.6
            gz = p0z + uz * (uc + du) + nz * 2.6
            gy = sc.ground_y(gx, gz)
            _emit_oriented_box(sc, gx, gz, ux, uz, 0.14, 0.14, gy - 0.40, y_c - 0.06, "WhiteAccentDE")
        stats["wichtel_canopy"] = True
    stats["wichtelbrunnen_extras"] = True


def _build_schule_extras(sc, stats):
    """Cycle 3: Schule Am Eichwaeldchen main classroom-wing hero extras:
    glazed entrance canopy + SCHULE AM EICHWAELDCHEN fascia sign + schoolyard bike racks + benches."""
    sch = stats.get("school_recs") or []
    main = None
    for r in sch:
        if r.get("id") == "way/298414101":
            main = r
            break
    if main is None and sch:
        main = sch[0]
    if main is None:
        # fallback: explicit main-wing polygon
        fp = [(10587.2, -5701.0), (10586.5, -5697.9), (10557.4, -5704.8), (10559.3, -5713.1),
              (10559.9, -5713.0), (10560.3, -5714.3), (10562.9, -5725.8), (10555.6, -5727.6),
              (10557.6, -5736.1), (10573.3, -5732.4), (10571.3, -5723.9), (10568.4, -5724.6),
              (10566.0, -5714.3), (10589.1, -5708.8), (10589.6, -5710.6), (10596.9, -5708.9),
              (10594.6, -5699.3), (10587.2, -5701.0)]
        fp_s = _shrink_toward(fp, 0.92)
        gy = sc.ground_y(10573.0, -5715.0)
        main = {"fp": fp_s, "eave_y": gy + 9.4, "h_total": 9.4, "roof": "flat", "gmax": gy + 0.3, "id": "way/298414101"}
    fp = main["fp"]
    cx, cz = _poly_centroid(fp)
    gmax = float(main.get("gmax", sc.ground_y(cx, cz)))
    eave = float(main.get("eave_y", gmax + 9.0))
    # Main classroom wing south-facing facade facing the schoolyard / road: edge (10587.2,-5701.0)->(10557.4,-5704.8)
    # Outward normal (+z / slightly -x) toward open schoolyard at z~-5694..-5685.
    a_e = (10587.2, -5701.0)
    b_e = (10557.4, -5704.8)
    fr = _face_frame(a_e, b_e)
    if (cx - a_e[0]) * fr["nx"] + (cz - a_e[1]) * fr["nz"] > 0.0:
        fr = _face_frame(b_e, a_e)
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    uc = fr["L"] * 0.5
    # Glazed entrance canopy projecting 2.6 m into schoolyard, 7.0 m wide
    y_c = gmax + 3.10
    can_ok = True
    for du in (-3.5, -1.8, 0.0, 1.8, 3.5):
        for dd in (1.2, 1.8, 2.55):
            qx = p0x + ux * (uc + du) + nx * dd
            qz = p0z + uz * (uc + du) + nz * dd
            if sc.is_asphalt(qx, qz):
                can_ok = False
                break
        if not can_ok:
            break
    if can_ok:
        cp = [(p0x + ux * (uc - 3.5) + nx * 0.05, y_c, p0z + uz * (uc - 3.5) + nz * 0.05),
              (p0x + ux * (uc + 3.5) + nx * 0.05, y_c, p0z + uz * (uc + 3.5) + nz * 0.05),
              (p0x + ux * (uc + 3.5) + nx * 2.60, y_c - 0.12, p0z + uz * (uc + 3.5) + nz * 2.60),
              (p0x + ux * (uc - 3.5) + nx * 2.60, y_c - 0.12, p0z + uz * (uc - 3.5) + nz * 2.60)]
        _emit_quad_up(sc, [cp[0], cp[1], cp[2], cp[3]], "THA7WindowAtlasDE")
        # white fascia beam + dark frame edge
        _emit_quad_out_hint(sc, [(cp[3][0], cp[3][1] - 0.26, cp[3][2]), (cp[2][0], cp[2][1] - 0.26, cp[2][2]),
                                 (cp[2][0], cp[2][1] + 0.06, cp[2][2]), (cp[3][0], cp[3][1] + 0.06, cp[3][2])],
                            "WhiteAccentDE", (nx, nz))
        # 4 white steel posts buried to ground
        for du in (-3.2, -1.05, 1.05, 3.2):
            gx = p0x + ux * (uc + du) + nx * 2.45
            gz = p0z + uz * (uc + du) + nz * 2.45
            gy = sc.ground_y(gx, gz)
            _emit_oriented_box(sc, gx, gz, ux, uz, 0.13, 0.13, gy - 0.42, y_c - 0.06, "WhiteAccentDE")
        # SCHULE AM EICHWAELDCHEN fascia sign on canopy front + on main wing parapet
        try:
            mb = sc.mat_bank
            mat_k = mb.make_shop_sign_tex("SCHULE AM EICHWAELDCHEN", bg_rgb=(56, 76, 106), fg_rgb=(250, 250, 250))
            _emit_quad_out_hint(sc, [(cp[3][0], cp[3][1] - 0.44, cp[3][2]), (cp[2][0], cp[2][1] - 0.44, cp[2][2]),
                                     (cp[2][0], cp[2][1] - 0.04, cp[2][2]), (cp[3][0], cp[3][1] - 0.04, cp[3][2])],
                                mat_k, (nx, nz), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            stats["signs"] = stats.get("signs", 0) + 1
            # parapet sign on main wing above entrance
            y_s = eave - 0.55
            _emit_quad_out_hint(sc, [(p0x + ux * (uc - 5.4) + nx * 0.12, y_s, p0z + uz * (uc - 5.4) + nz * 0.12),
                                     (p0x + ux * (uc + 5.4) + nx * 0.12, y_s, p0z + uz * (uc + 5.4) + nz * 0.12),
                                     (p0x + ux * (uc + 5.4) + nx * 0.12, y_s + 0.92, p0z + uz * (uc + 5.4) + nz * 0.12),
                                     (p0x + ux * (uc - 5.4) + nx * 0.12, y_s + 0.92, p0z + uz * (uc - 5.4) + nz * 0.12)],
                                mat_k, (nx, nz), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            stats["signs"] = stats.get("signs", 0) + 1
        except Exception as e:
            print("[warn] schule sign:", e)
    # Cycle 4: schoolyard bike hoops moved to validated rack at (10582,-5692) built inside
    # _c4_school_playground (keeps old hoops clear of swing/play pad).
    stats["schule_extras"] = True


def _build_jakobuskirche_extras(sc, stats):
    """Cycle 3: deepen Jakobuskirche belfry louvres (true 3D slats + stone surrounds), clock dials
    with rings & hands, portal arch, tower lancet windows. Tower geometry lives in _build_jakobuskirche_tower."""
    stats["jakobuskirche_extras"] = True


def _emit_path_slabs(sc, pts, width=1.55, mat="granite_de", stats=None):
    """Segmented terrain-draped churchyard stone path with buried skirts (strictly off asphalt)."""
    if len(pts) < 2:
        return 0
    hw = width * 0.5
    # subdivide polyline every ~1.8 m into small draped quads with buried side skirts
    dense = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(L / 1.8)))
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n)
            dense.append((ax + (bx - ax) * t, az + (bz - az) * t))
    segs = 0
    for i in range(len(dense) - 1):
        ax, az = dense[i]
        bx, bz = dense[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 0.05:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        c = [(ax - nx * hw, az - nz * hw), (ax + nx * hw, az + nz * hw),
             (bx + nx * hw, bz + nz * hw), (bx - nx * hw, bz - nz * hw)]
        # strict asphalt + footprint guard (sample edges, midlines, corners)
        ok = True
        for t in (0.0, 0.5, 1.0):
            mx = ax + dx * t
            mz = az + dz * t
            for s in (-hw, 0.0, hw):
                qx, qz = mx + nx * s, mz + nz * s
                if sc.is_asphalt(qx, qz):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        gys = [sc.ground_y(q[0], q[1]) for q in c]
        ytop = max(gys) + 0.035
        ybot = min(gys) - 0.28
        # top surface slab (2 tris to conform slightly)
        _emit_horizontal_quad(sc, c, ytop, mat, upward=True)
        # side skirts (buried) so component is grounded (no levitation)
        for k in range(4):
            p_a, p_b = c[k], c[(k + 1) % 4]
            mx, mz = (p_a[0] + p_b[0]) * 0.5 - (ax + bx) * 0.5, (p_a[1] + p_b[1]) * 0.5 - (az + bz) * 0.5
            ml = math.hypot(mx, mz) or 1.0
            _emit_quad_out_hint(sc, [(p_a[0], ybot, p_a[1]), (p_b[0], ybot, p_b[1]),
                                     (p_b[0], ytop, p_b[1]), (p_a[0], ytop, p_a[1])], mat, (mx / ml, mz / ml))
        segs += 1
    if stats is not None:
        stats["church_path_slabs"] = stats.get("church_path_slabs", 0) + segs
    return segs


def _emit_garden_fence(sc, pts, bounds, stats=None, style="metal_rail", height=0.92, skip_fps=None, avoid_circles=None):
    """Low garden fence (posts + 2 rails or timber picket panel) strictly off asphalt & building footprints.
    Cycle 5: supports continuous multi-point polylines (joined runs) with posts every ~2.9 m."""
    if len(pts) < 2:
        return 0
    segs = []
    for i in range(len(pts) - 1):
        ax, az = float(pts[i][0]), float(pts[i][1])
        bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 1.8:
            continue
        ux, uz = dx / L, dz / L
        ok = True
        n = max(2, int(math.ceil(L / 0.8)))
        for k in range(n + 1):
            t = k / float(n)
            qx, qz = ax + dx * t, az + dz * t
            if not (bounds[0] + 1.5 < qx < bounds[1] - 1.5 and bounds[2] + 1.5 < qz < bounds[3] - 1.5):
                ok = False
                break
            if sc.is_asphalt(qx, qz):
                ok = False
                break
            for s in (-0.80, 0.80):
                if sc.is_asphalt(qx - uz * s, qz + ux * s):
                    ok = False
                    break
            if not ok:
                break
            if skip_fps and _pt_in_any_fp(qx, qz, skip_fps, pad=0.45):
                ok = False
                break
            if avoid_circles and any(math.hypot(qx - c[0], qz - c[1]) < c[2] for c in avoid_circles):
                ok = False
                break
        if ok:
            segs.append((ax, az, dx, dz, L, ux, uz))
    if not segs:
        return 0
    mat_p = "GalvSteelDE" if style == "metal_rail" else "PlasterOchreDE"
    mat_r = "GalvSteelDE" if style == "metal_rail" else "RoofMetalLightDE"
    total = sum(s[4] for s in segs)
    cum = [0.0]
    for s in segs:
        cum.append(cum[-1] + s[4])

    def pt_at(dist):
        for si, s in enumerate(segs):
            if dist <= cum[si + 1] + 1e-6 or si == len(segs) - 1:
                t = max(0.0, min(1.0, (dist - cum[si]) / max(1e-6, s[4])))
                return (s[0] + s[2] * t, s[1] + s[3] * t)
        return (segs[-1][0] + segs[-1][2], segs[-1][1] + segs[-1][3])

    n_posts = max(2, int(round(total / 2.9)) + 1)
    post_pts = [pt_at(total * k / float(n_posts - 1)) for k in range(n_posts)]
    ys = [sc.ground_y(px, pz) for (px, pz) in post_pts]
    for k, (px, pz) in enumerate(post_pts):
        k0 = max(0, k - 1)
        k1 = min(n_posts - 1, k + 1)
        tdx = post_pts[k1][0] - post_pts[k0][0]
        tdz = post_pts[k1][1] - post_pts[k0][1]
        tl = math.hypot(tdx, tdz) or 1.0
        _emit_oriented_box(sc, px, pz, tdx / tl, tdz / tl, 0.075, 0.075, ys[k] - 0.32, ys[k] + height, mat_p)
    for (ax, az, dx, dz, L, ux, uz) in segs:
        nr = max(1, int(round(L / 2.9)))
        for k in range(nr):
            t0 = k / float(nr)
            t1 = (k + 1) / float(nr)
            p0 = (ax + dx * t0, az + dz * t0)
            p1 = (ax + dx * t1, az + dz * t1)
            y0, y1 = sc.ground_y(p0[0], p0[1]), sc.ground_y(p1[0], p1[1])
            for frac in (0.80, 0.38):
                z0r, z1r = y0 + height * frac, y1 + height * frac
                q = [(p0[0], z0r - 0.032, p0[1]), (p1[0], z1r - 0.032, p1[1]),
                     (p1[0], z1r + 0.032, p1[1]), (p0[0], z0r + 0.032, p0[1])]
                _emit_quad_out_hint(sc, q, mat_r, (uz, -ux))
                _emit_quad_out_hint(sc, [q[1], q[0], q[3], q[2]], mat_r, (-uz, ux))
    if stats is not None:
        stats["garden_fences"] = stats.get("garden_fences", 0) + 1
    return 1


def _add_continuous_hedges(sc, bounds, stats, seed, runs, avoid_circles=None):
    """Cycle 3: attempt longer continuous front-yard privet hedge runs along given polylines.
    Each run is tested segment-by-segment; safe sub-polyline is passed to sc.add_hedge."""
    bld_fps = stats.get("bld_fps") or []
    placed = 0
    for ri, (pts, height, width) in enumerate(runs):
        # trim/clip candidates: test each 2-point subsegment with _safe_hedge; chain adjacent safe ones
        if len(pts) < 2:
            continue
        # build dense samples along polyline and keep contiguous clear runs
        chain = []
        for i in range(len(pts) - 1):
            a = (float(pts[i][0]), float(pts[i][1]))
            b = (float(pts[i + 1][0]), float(pts[i + 1][1]))
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            nsub = max(1, int(round(L / 3.2)))
            for k in range(nsub):
                t0, t1 = k / float(nsub), (k + 1) / float(nsub)
                p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
                p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
                mx, mz = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5
                ok = True
                if not (bounds[0] + 1.5 < mx < bounds[1] - 1.5 and bounds[2] + 1.5 < mz < bounds[3] - 1.5):
                    ok = False
                if ok and sc.is_asphalt(mx, mz):
                    ok = False
                if ok and _pt_in_any_fp(mx, mz, bld_fps, pad=0.65):
                    ok = False
                if ok and avoid_circles and any(math.hypot(mx - c[0], mz - c[1]) < c[2] for c in avoid_circles):
                    ok = False
                if ok:
                    for q in (p0, p1):
                        if sc.is_asphalt(q[0], q[1]) or _pt_in_any_fp(q[0], q[1], bld_fps, pad=0.55):
                            ok = False
                            break
                if ok:
                    if not chain or math.hypot(chain[-1][0] - p0[0], chain[-1][1] - p0[1]) > 0.6:
                        chain = [p0, p1]
                    else:
                        chain.append(p1)
                else:
                    if len(chain) >= 3:
                        if _safe_hedge(sc, chain, bounds, seed=seed * 13 + ri * 97 + placed * 31, height=height, width=width, style="privet_trimmed"):
                            placed += 1
                            stats["continuous_hedges"] = stats.get("continuous_hedges", 0) + 1
                    chain = []
        if len(chain) >= 3:
            if _safe_hedge(sc, chain, bounds, seed=seed * 13 + ri * 97 + placed * 31, height=height, width=width, style="privet_trimmed"):
                placed += 1
                stats["continuous_hedges"] = stats.get("continuous_hedges", 0) + 1
    return placed


_PARKING_SITES_CACHE = None


def _site_anchor_from_stats(stats, substrings):
    """Find footprint record from stats['parking_sites'] matching any substring."""
    for nm, rec in (stats.get("named_info") or {}).items():
        for s in substrings:
            if s in nm:
                return nm, rec
    return None, None


def _safe_parking_bay(sc, bounds, stats, cx, cz, ang_deg, bays=3, length=None, depth=4.9, with_cars=1,
                      avoid_circles=None, pad=1.0, label=""):
    """Cycle 3: place painted parking bay (cobble_cool_de + WhiteStripeDE) + flush cars on a verified
    clear, non-asphalt, off-footprint rectangle. Uses a fast local occupancy raster around (cx,cz)."""
    bld_fps = stats.get("bld_fps") or []
    Lu = float(length) if length else bays * 2.55
    Lv = float(depth)
    fp_boxes = []
    for fp, _a, _bt in bld_fps:
        xs = [p[0] for p in fp]
        zs = [p[1] for p in fp]
        fp_boxes.append((min(xs), max(xs), min(zs), max(zs), fp))

    def in_fp_fast(x, z, pad_=0.30):
        for x0, x1, z0, z1, fp in fp_boxes:
            if x < x0 - pad_ or x > x1 + pad_ or z < z0 - pad_ or z > z1 + pad_:
                continue
            if _pt_in_poly_early((x, z), fp):
                return True
        return False

    # 1) local occupancy raster (step 1.25 m) around requested point
    R = 40.0
    step = 1.25
    wx0 = max(bounds[0] + 1.5, cx - R)
    wx1 = min(bounds[1] - 1.5, cx + R)
    wz0 = max(bounds[2] + 1.5, cz - R)
    wz1 = min(bounds[3] - 1.5, cz + R)
    nx = int((wx1 - wx0) / step) + 1
    nz = int((wz1 - wz0) / step) + 1
    occ = [[False] * nz for _ in range(nx)]  # True = blocked
    for ix in range(nx):
        px = wx0 + ix * step
        for iz in range(nz):
            pz = wz0 + iz * step
            blk = False
            if sc.is_asphalt(px, pz) or in_fp_fast(px, pz, 1.0):
                blk = True
            elif avoid_circles and any(math.hypot(px - c[0], pz - c[1]) < c[2] * 0.85 for c in avoid_circles):
                blk = True
            occ[ix][iz] = blk

    def occ_at(px, pz):
        ix = int(round((px - wx0) / step))
        iz = int(round((pz - wz0) / step))
        if ix < 0 or iz < 0 or ix >= nx or iz >= nz:
            return True
        # conservative 1-cell dilation check on exact point + neighbors at 0.6m
        if occ[ix][iz]:
            return True
        return False

    # 2) exact verification of a candidate bay (expanded border pad*0.7)
    def exact_ok(px, pz):
        a = math.radians(ang)
        ux, uz = math.cos(a), math.sin(a)
        vx, vz = -uz, ux
        q = pad * 0.75
        gmin, gmax = 1e9, -1e9
        nu, nv = 7, 4
        for iu in range(nu + 1):
            u = -(Lu * 0.5 + q) + (Lu + 2 * q) * iu / nu
            for iv in range(nv + 1):
                v = -(Lv * 0.5 + q) + (Lv + 2 * q) * iv / nv
                x = px + ux * u + vx * v
                z = pz + uz * u + vz * v
                if not (bounds[0] + 1.8 < x < bounds[1] - 1.8 and bounds[2] + 1.8 < z < bounds[3] - 1.8):
                    return False
                if sc.is_asphalt(x, z) or in_fp_fast(x, z, 0.35):
                    return False
                if avoid_circles and any(math.hypot(x - c[0], z - c[1]) < c[2] * 0.80 for c in avoid_circles):
                    return False
                gy = sc.ground_y(x, z)
                if gy < gmin:
                    gmin = gy
                if gy > gmax:
                    gmax = gy
        return (gmax - gmin) <= 0.55

    # 3) attempt requested angle first then perpendicular/diagonals
    found = None
    angles = [float(ang_deg) % 180.0, (float(ang_deg) + 90.0) % 180.0,
              (float(ang_deg) + 45.0) % 180.0, (float(ang_deg) - 45.0) % 180.0]
    # order grid centers by distance from requested center
    centers = []
    for ix in range(nx):
        px = wx0 + ix * step
        for iz in range(nz):
            pz = wz0 + iz * step
            if occ[ix][iz]:
                continue
            centers.append((math.hypot(px - cx, pz - cz), px, pz))
    centers.sort()
    for ang in angles:
        if found:
            break
        a = math.radians(ang)
        ux, uz = math.cos(a), math.sin(a)
        vx, vz = -uz, ux
        # template offsets (expanded rect) relative to center
        hl = Lu * 0.5 + pad * 0.6
        hw = Lv * 0.5 + pad * 0.6
        tpl = []
        for su in (-1.0, -0.66, -0.33, 0.0, 0.33, 0.66, 1.0):
            for sv in (-1.0, -0.5, 0.0, 0.5, 1.0):
                tpl.append((ux * hl * su + vx * hw * sv, uz * hl * su + vz * hw * sv))
        tested = 0
        for (_d, px, pz) in centers:
            ok = True
            for (ox, oz) in tpl:
                if occ_at(px + ox, pz + oz):
                    ok = False
                    break
            if not ok:
                continue
            tested += 1
            if exact_ok(px, pz):
                found = (px, pz, ang)
                break
            if tested >= 24:
                break
    if not found:
        return False
    px, pz, ang = found
    a = math.radians(ang)
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux
    try:
        pts = [(px + ux * (Lu * 0.5) + vx * (Lv * 0.5), pz + uz * (Lu * 0.5) + vz * (Lv * 0.5)),
               (px - ux * (Lu * 0.5) + vx * (Lv * 0.5), pz - uz * (Lu * 0.5) + vz * (Lv * 0.5)),
               (px - ux * (Lu * 0.5) - vx * (Lv * 0.5), pz - uz * (Lu * 0.5) - vz * (Lv * 0.5)),
               (px + ux * (Lu * 0.5) - vx * (Lv * 0.5), pz + uz * (Lu * 0.5) - vz * (Lv * 0.5))]
        ncars = max(0, min(int(bays), int(with_cars)))
        sc.add_parking_bay(pts, bays=bays, angle_deg=90, surface="cobble_cool_de", with_cars=False, depth=Lv)
        stats["parking_bays"] = stats.get("parking_bays", 0) + 1
        if ncars > 0:
            bay_len = Lu / float(bays)
            cols = [(192, 195, 198), (34, 38, 44), (134, 36, 34), (36, 68, 122), (212, 208, 196)]
            styles = ("sedan", "wagon", "van", "sedan", "wagon")
            bay_order = list(range(bays))
            if bays >= 3 and ncars < bays:
                step_b = bays / float(max(1, ncars))
                bay_order = [min(bays - 1, int((k + 0.5) * step_b)) for k in range(ncars)]
            placed = 0
            hsh = sum(ord(c) for c in label) if label else 17
            for bi in bay_order:
                if placed >= ncars:
                    break
                u_mid = (bi + 0.5) * bay_len
                v_mid = Lv * 0.5
                wx = px + ux * (u_mid - Lu * 0.5) + vx * (v_mid - Lv * 0.5)
                wz = pz + uz * (u_mid - Lu * 0.5) + vz * (v_mid - Lv * 0.5)
                style = styles[(bi + placed + hsh) % len(styles)]
                Lcar = 4.95 if style == "van" else (4.62 if style == "wagon" else 4.55)
                Wcar = 1.92 if style == "van" else 1.80
                yaw_world = math.atan2(vz, vx)
                yaw_bl_deg = math.degrees(math.atan2(-math.sin(yaw_world), math.cos(yaw_world)))
                c_ok = True
                for su in (-0.42, 0.0, 0.42):
                    for sv in (-0.42, 0.0, 0.42):
                        qx = wx + su * Lcar * vx + sv * Wcar * ux
                        qz = wz + su * Lcar * vz + sv * Wcar * uz
                        if sc.is_asphalt(qx, qz) or in_fp_fast(qx, qz, 0.25):
                            c_ok = False
                            break
                    if not c_ok:
                        break
                if not c_ok:
                    continue
                wy = sc.ground_y(wx, wz) + 0.020
                try:
                    sc.add_parked_car((wx, wz), yaw_bl_deg, style=style, color=cols[(bi + hsh + 1000) % len(cols)], base_y_override=wy)
                    placed += 1
                    stats["parked_cars"] = stats.get("parked_cars", 0) + 1
                except Exception as e:
                    print("[warn] parked car", label, e)
        if label:
            stats.setdefault("parking_labels", []).append(f"{label}@({px:.0f},{pz:.0f},a={ang:.0f})")
        return True
    except Exception as e:
        print("[warn] parking bay", label, e)
        return False


def _add_awning(sc, fr, uc, width, drop=0.45, out=1.45, mat="AwningRedDE", y_base=None):
    """Simple sloped canvas awning wedge attached to facade edge frame (strictly checks asphalt)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    y0 = float(y_base if y_base is not None else 0.0)
    # check outer edge points off asphalt
    for du in (-width * 0.5, 0.0, width * 0.5):
        qx = p0x + ux * (uc + du) + nx * out
        qz = p0z + uz * (uc + du) + nz * out
        if sc.is_asphalt(qx, qz):
            return False
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    p_in = [(p0x + ux * u0 + nx * 0.04, y0, p0z + uz * u0 + nz * 0.04),
            (p0x + ux * u1 + nx * 0.04, y0, p0z + uz * u1 + nz * 0.04)]
    p_out = [(p0x + ux * u0 + nx * out, y0 - drop, p0z + uz * u0 + nz * out),
             (p0x + ux * u1 + nx * out, y0 - drop, p0z + uz * u1 + nz * out)]
    # top sloped surface
    _emit_quad_up(sc, [p_in[0], p_in[1], p_out[1], p_out[0]], mat)
    # front valance strip
    _emit_quad_out_hint(sc, [(p_out[0][0], p_out[0][1] - 0.22, p_out[0][2]), (p_out[1][0], p_out[1][1] - 0.22, p_out[1][2]),
                             p_out[1], p_out[0]], mat, (nx, nz))
    return True


def _emit_parking_line(sc, p0, p1, width=0.10, mat="WhiteStripeDE"):
    """Painted single stall divider stripe off asphalt (checks ground, sits +0.03 above)."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 0.5:
        return False
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    hw = width * 0.5
    c = [(p0[0] - nx * hw, p0[1] - nz * hw), (p0[0] + nx * hw, p0[1] + nz * hw),
         (p1[0] + nx * hw, p1[1] + nz * hw), (p1[0] - nx * hw, p1[1] - nz * hw)]
    for q in c + [(p0[0], p0[1]), (p1[0], p1[1])]:
        if sc.is_asphalt(q[0], q[1]):
            return False
    ys = [sc.ground_y(q[0], q[1]) + 0.030 for q in c]
    _emit_horizontal_quad(sc, c, max(ys), mat, upward=True)
    return True



# ---------------------------------------------------------------------------
# Clean StVO sign (no floating mounting-clamp helpers)
# ---------------------------------------------------------------------------

_STVO_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00),
    "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00),
    "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50),
    "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50),
    "Z286": (0.75, 0.00, 1.00, 0.50),
}


def _add_stvo_sign_clean(sc, pos_xz, yaw=0.0, code="Z205", height=2.2, clear_r=1.0):
    if code not in _STVO_UV:
        code = "Z274-30"
    spot = _safe_spot(sc, pos_xz[0], pos_xz[1], WORLD_BOUNDS, pad_off=0.4, radius_check=clear_r)
    if spot is None:
        return None
    wx, wz = spot
    fsb = sc.fsb
    gmin = float(min([fsb.hgt_at(wx, wz)] + [
        float(fsb.hgt_at(wx + 0.45 * math.cos(k * math.pi / 4.0), wz + 0.45 * math.sin(k * math.pi / 4.0)))
        for k in range(8)
    ]))
    anchor_y = gmin - 0.24
    z_bot = anchor_y - sc.anchor_y
    z_g = gmin - sc.anchor_y
    c_loc = sc.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]

    pole_top = height + 0.08
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.032, "GalvSteelDE", segs=8, cap_top=True)

    pw, ph = (0.76, 0.68) if code in ("Z205", "Z101") else (0.62, 0.62)
    u0, v0, u1, v1 = _STVO_UV[code]
    plate_cz = z_g + (height - 0.40)
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    hw_f, hh_f = pw * 0.5, ph * 0.5

    def plate_quad(d_off, flip):
        p = [
            (lx + fx * d_off - rx * hw_f, ly + fy * d_off - ry * hw_f, plate_cz - hh_f),
            (lx + fx * d_off + rx * hw_f, ly + fy * d_off + ry * hw_f, plate_cz - hh_f),
            (lx + fx * d_off + rx * hw_f, ly + fy * d_off + ry * hw_f, plate_cz + hh_f),
            (lx + fx * d_off - rx * hw_f, ly + fy * d_off - ry * hw_f, plate_cz + hh_f),
        ]
        if flip:
            p = [p[0], p[3], p[2], p[1]]
        return p

    p_f = plate_quad(0.025, False)
    f_idxs = [sc.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    sc.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = plate_quad(0.008, False)
    b_idxs = [sc.mesh.add_vert(*p) for p in p_b]
    sc.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    return {"anchor_y": anchor_y, "min_ground_y": gmin}


# ---------------------------------------------------------------------------
# Safe placement helpers
# ---------------------------------------------------------------------------

def _is_ok(sc, wx, wz, bounds, pad=0.6):
    x0, x1, z0, z1 = bounds
    return (x0 + pad < wx < x1 - pad and z0 + pad < wz < z1 - pad and not sc.is_asphalt(wx, wz))


def _safe_spot(sc, wx, wz, bounds, pad_off=0.8, radius_check=1.5):
    x0, x1, z0, z1 = bounds
    for rad in (0.0, 0.8, 1.6, 2.6, 3.6):
        for k in range(8 if rad > 0 else 1):
            ang = k * math.pi / 4.0
            cx, cz = wx + rad * math.cos(ang), wz + rad * math.sin(ang)
            if not (x0 + pad_off + radius_check < cx < x1 - pad_off - radius_check and
                    z0 + pad_off + radius_check < cz < z1 - pad_off - radius_check):
                continue
            ok = True
            for r in (0.0, radius_check * 0.6, radius_check):
                for a in range(8):
                    if sc.is_asphalt(cx + r * math.cos(a * math.pi / 4.0), cz + r * math.sin(a * math.pi / 4.0)):
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                return (round(cx, 2), round(cz, 2))
    return None


def _safe_prop(sc, fn, wx, wz, bounds, radius_check=1.6, **kwargs):
    p = _safe_spot(sc, wx, wz, bounds, radius_check=radius_check)
    if p is None:
        return None
    try:
        if getattr(fn, "__self__", None) is not None:
            return fn(p, **kwargs)
        return fn(sc, p, **kwargs)
    except Exception as e:
        try:
            print(f"[warn] prop {getattr(fn, '__name__', fn)} at {p}: {e}")
        except Exception:
            pass
        return None


def _safe_tree(sc, wx, wz, bounds, placed_trees, species="linden", scale=0.9, yaw=0.0, min_sep=7.4,
               avoid_fps=None, avoid_circles=None):
    p = _safe_spot(sc, wx, wz, bounds, pad_off=1.2, radius_check=1.5)
    if p is None:
        return False
    if avoid_circles and any(math.hypot(p[0] - c[0], p[1] - c[1]) < c[2] for c in avoid_circles):
        return False
    if avoid_fps and _pt_in_any_fp(p[0], p[1], avoid_fps, pad=1.0):
        return False
    for tx, tz in placed_trees:
        if math.hypot(p[0] - tx, p[1] - tz) < min_sep:
            return False
    try:
        sc.add_tree(p, species=species, scale=scale, yaw_deg=yaw)
        placed_trees.append(p)
        return True
    except Exception:
        return False


def _scatter_trees(sc, bounds, placed_trees, count, seed, species=("linden", "oak", "birch", "conifer"),
                   min_sep=7.6, avoid_rects=None, avoid_circles=None, avoid_fps=None):
    rng = random.Random(seed)
    x0, x1, z0, z1 = bounds
    added = 0
    tries = 0
    while added < count and tries < count * 55:
        tries += 1
        wx = rng.uniform(x0 + 4.0, x1 - 4.0)
        wz = rng.uniform(z0 + 4.0, z1 - 4.0)
        if avoid_rects and any(r[0] <= wx <= r[1] and r[2] <= wz <= r[3] for r in avoid_rects):
            continue
        if avoid_circles and any(math.hypot(wx - c[0], wz - c[1]) < c[2] for c in avoid_circles):
            continue
        sp = species[tries % len(species)]
        scv = round(rng.uniform(0.78, 1.06), 2)
        yw = round(rng.uniform(0, 360), 1)
        if avoid_fps and _pt_in_any_fp(wx, wz, avoid_fps, pad=1.5):
            continue
        if _safe_tree(sc, wx, wz, bounds, placed_trees, species=sp, scale=scv, yaw=yw, min_sep=min_sep,
                      avoid_fps=avoid_fps, avoid_circles=avoid_circles):
            added += 1
    return added


def _hedge_line_ok(sc, safe, rad):
    for i in range(len(safe) - 1):
        ax, az = safe[i]
        bx, bz = safe[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(L / 0.5)))
        for k in range(n + 1):
            t = k / float(n)
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            if sc.is_asphalt(x, z):
                return False
            for a in range(8):
                if sc.is_asphalt(x + rad * math.cos(a * math.pi / 4.0), z + rad * math.sin(a * math.pi / 4.0)):
                    return False
    return True


def _c5_add_organic_hedge(sc, pts, height=1.08, width=0.74, seed=42, step=0.88):
    """Cycle 5 lightweight organic privet hedge: dark inner prism + alpha-MASK leaf cards.
    Same leafy look as stock scene.add_hedge at ~55% of the vertex cost (keeps GLBs <= 2.18 MiB)."""
    import random as _rnd
    rng = _rnd.Random(int(seed))
    P = [(float(p[0]), float(p[1])) for p in pts]
    if len(P) < 2:
        return
    samples = []
    for i in range(len(P) - 1):
        x0, z0 = P[i]
        x1, z1 = P[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        n_st = max(1, int(round(seg / step)))
        for k in range(n_st + (1 if i == len(P) - 2 else 0)):
            t = k / float(n_st)
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            samples.append((wx, wz, sc.ground_y(wx, wz)))
    if len(samples) < 2:
        return
    hl = width * 0.25
    # 1) dark inner prism (3 quads per segment)
    rings = []
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(len(samples) - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / tl, dx / tl
        yb = gy - 0.16
        yt = gy + height * 0.80
        rings.append([(wx + nx * hl, yb, wz + nz * hl), (wx - nx * hl, yb, wz - nz * hl),
                      (wx - nx * hl * 0.80, yt, wz - nz * hl * 0.80), (wx + nx * hl * 0.80, yt, wz + nz * hl * 0.80)])
    for i in range(len(rings) - 1):
        a0, b0, c0, d0 = rings[i]
        a1, b1, c1, d1 = rings[i + 1]
        for pa0, pb0, pa1, pb1 in ((a0, d0, a1, d1), (b0, c0, b1, c1), (d0, c0, d1, c1)):
            _emit_quad_out_hint(sc, [pa0, pa1, pb1, pb0], "BotanicalLeafDarkDE", (0.0, 0.0))
    # 2) exterior botanical leaf cards (alphaMode MASK)
    n_s = len(samples)
    card_sz = 0.50

    def emit_card(idx, px, py, pz, yaw_rad, tilt_rad, size):
        cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
        ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
        u_vec = (cy * ct, sy * ct, st)
        v_vec = (-sy, cy, 0.92)
        c_loc = sc.to_local(px, py, pz)
        mat_c = "BotanicalLeafMaskDE" if (int(yaw_rad * 10 + idx * 7) % 3 != 0) else "BotanicalLeafDarkDE"
        sc.add_foliage_card(c_loc, u_vec, v_vec, size * 0.55, size * 0.52, mat_name=mat_c)

    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        for side in (-1.0, 1.0):
            for tier in (0.34, 0.80):
                lat = side * (0.5 * width + rng.uniform(-0.06, 0.07))
                y_cur = gy + height * tier + rng.uniform(-0.05, 0.05)
                px = wx + nx * lat + ux * rng.uniform(-0.16, 0.16)
                pz = wz + nz * lat + uz * rng.uniform(-0.16, 0.16)
                yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.55, 0.55)
                emit_card(idx, px, y_cur, pz, yaw_c, rng.uniform(-0.34, 0.34), card_sz * rng.uniform(0.90, 1.12))
        if width >= 0.70 and idx % 5 == 0:
            top_ks = (-0.26, 0.0, 0.26)
        elif idx % 2 == 0:
            top_ks = (-0.26, 0.26)
        else:
            top_ks = (0.05,)
        for kt in top_ks:
            lat = kt * width
            dome = -0.14 * (kt * 2.0) ** 2
            px = wx + nx * lat + ux * rng.uniform(-0.16, 0.16)
            pz = wz + nz * lat + uz * rng.uniform(-0.16, 0.16)
            emit_card(idx, px, gy + height + dome + rng.uniform(-0.04, 0.05), pz,
                      rng.uniform(0, math.tau), math.pi * 0.5 + rng.uniform(-0.5, 0.5), card_sz * rng.uniform(0.92, 1.12))
        if idx in (0, n_s - 1):
            sgn = -1.0 if idx == 0 else 1.0
            for iw in (-0.26, 0.0, 0.26):
                for ih in (0.36, 0.82):
                    ex = wx + ux * sgn * rng.uniform(0.03, 0.16) + nx * iw * width
                    ez = wz + uz * sgn * rng.uniform(0.03, 0.16) + nz * iw * width
                    ey = gy + height * ih + rng.uniform(-0.04, 0.05)
                    emit_card(idx, ex, ey, ez, math.atan2(-uz * sgn, ux * sgn) + rng.uniform(-0.45, 0.45),
                              rng.uniform(-0.32, 0.32), card_sz * rng.uniform(0.86, 1.04))


def _safe_hedge(sc, pts, bounds, seed, height=1.08, width=0.74, style="privet_trimmed"):
    """Asphalt-guarded hedge placement; supports 2-point segments and multi-point polylines."""
    rad = width * 0.5 + 0.5
    pts = [(float(p[0]), float(p[1])) for p in pts]
    # drop near-duplicate consecutive points
    cp = []
    for p in pts:
        if not cp or math.hypot(p[0] - cp[-1][0], p[1] - cp[-1][1]) > 0.4:
            cp.append(p)
    if len(cp) < 2:
        return False
    total_len = sum(math.hypot(cp[i + 1][0] - cp[i][0], cp[i + 1][1] - cp[i][1]) for i in range(len(cp) - 1))
    if total_len < 1.4:
        return False
    # validate every vertex with _safe_spot; if a vertex fails, try snapping/trimming to interior safe vertices
    for fac in (1.0, 0.84, 0.68):
        safe = []
        ok = True
        for i, (x, z) in enumerate(cp):
            if fac < 1.0 and len(cp) > 2 and i in (0, len(cp) - 1):
                cx0, cz0 = cp[len(cp) // 2] if i == 0 else cp[0]
                # trim endpoints toward polyline centroid
                gx = sum(q[0] for q in cp) / len(cp)
                gz = sum(q[1] for q in cp) / len(cp)
                x = x + (gx - x) * (1.0 - fac) * 0.6
                z = z + (gz - z) * (1.0 - fac) * 0.6
            p = _safe_spot(sc, x, z, bounds, radius_check=1.1)
            if p is None:
                ok = False
                break
            safe.append(p)
        if not ok:
            continue
        if not _hedge_line_ok(sc, safe, rad):
            continue
        try:
            _c5_add_organic_hedge(sc, safe, height=height, width=width, seed=seed)
            return True
        except Exception as e:
            print("[warn] hedge:", e)
            return False
    return False


def _emit_driveway_apron(sc, cx, cz, width, length, yaw_rad, mat="ConcretePadDE", lift=0.024):
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    hw, hl = width * 0.5, length * 0.5

    def P(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)
    corners = [P(-hw, -hl), P(hw, -hl), P(hw, hl), P(-hw, hl)]
    for px, pz in corners + [(cx, cz)]:
        if sc.is_asphalt(px, pz):
            return False
    for i in range(4):
        q0, q1 = corners[i], corners[(i + 1) % 4]
        if sc.is_asphalt((q0[0] + q1[0]) * 0.5, (q0[1] + q1[1]) * 0.5):
            return False
    gys = [sc.ground_y(px, pz) for px, pz in corners]
    ytop = max(gys) + lift
    if ytop - min(gys) > 0.9:
        return False
    tp = [(corners[i][0], ytop, corners[i][1]) for i in range(4)]
    lt = [sc.to_local(*p) for p in tp]
    e1x, e1y = lt[1][0] - lt[0][0], lt[1][1] - lt[0][1]
    e2x, e2y = lt[3][0] - lt[0][0], lt[3][1] - lt[0][1]
    if e1x * e2y - e1y * e2x < 0.0:
        lt = [lt[0], lt[3], lt[2], lt[1]]
        tp = [tp[0], tp[3], tp[2], tp[1]]
    idxs = [sc.mesh.add_vert(*p) for p in lt]
    sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    sk = 0.55
    for i in range(4):
        a, b = tp[i], tp[(i + 1) % 4]
        q = [(a[0], a[1], a[2]), (b[0], b[1], b[2]), (b[0], b[1] - sk, b[2]), (a[0], a[1] - sk, a[2])]
        sc.mesh.add_face([sc.mesh.add_vert(*sc.to_local(*p)) for p in q], mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    return True


def _pt_in_any_fp(x, z, bld_fps, pad=0.0):
    for fp, _a, _bt in bld_fps:
        if pad > 0.0:
            tx, tz = _poly_centroid(fp)
            in_p = _pt_in_poly_early((x, z), _shrink_toward(fp, 1.0 + pad / max(1.0, math.hypot(x - tx, z - tz))))
        else:
            in_p = _pt_in_poly_early((x, z), fp)
        if in_p:
            return True
    return False


def _add_plot_gardens(sc, bounds, placed_trees, stats, seed, max_hedges=5, max_aprons=4, max_trees=5,
                      avoid_circles=None):
    """Front-yard hedges, driveway aprons and plot-level mixed-species trees at building footprints."""
    bld_fps = stats.get("bld_fps") or []
    if not bld_fps:
        return
    rng = random.Random(seed)
    cands = []
    for fp, area, bt in bld_fps:
        if area < 12.0 or area > 260.0:
            continue
        if bt in ("retail", "commercial", "industrial", "warehouse", "civic", "fire_station", "school", "sports_hall"):
            continue
        n = len(fp)
        lens = [math.hypot(fp[(i + 1) % n][0] - fp[i][0], fp[(i + 1) % n][1] - fp[i][1]) for i in range(n)]
        mx_i = max(range(n), key=lambda i: lens[i])
        if lens[mx_i] < 5.2:
            continue
        cands.append((fp, area, mx_i, lens[mx_i]))
    if not cands:
        return
    rng.shuffle(cands)
    n_hed = n_apr = n_tr = 0
    tree_species = ("linden", "oak", "birch", "conifer", "oak", "linden")
    for (fp, area, mi, Lm) in cands:
        if n_hed >= max_hedges and n_apr >= max_aprons and n_tr >= max_trees:
            break
        n = len(fp)
        best_e = None
        for i in range(n):
            a, b = fp[i], fp[(i + 1) % n]
            fr = _face_frame(a, b)
            if fr["L"] < 4.6:
                continue
            for dm in (1.6, 2.8, 4.2, 6.0, 8.0):
                mxp = a[0] + (b[0] - a[0]) * 0.5 + fr["nx"] * dm
                mzp = a[1] + (b[1] - a[1]) * 0.5 + fr["nz"] * dm
                if sc.is_asphalt(mxp, mzp):
                    best_e = (i, fr, dm)
                    break
            if best_e is not None:
                break
        if best_e is None:
            i = mi
            best_e = (i, _face_frame(fp[i], fp[(i + 1) % n]), 7.5)
        _ei, fr, street_d = best_e
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]

        def P(u, d):
            return (p0x + ux * u + nx * d, p0z + uz * u + nz * d)
        if n_apr < max_aprons and street_d >= 3.2 and L >= 5.5:
            side = 1.0 if (n_apr + int(seed)) % 2 == 0 else -1.0
            u_c = L * (0.74 if side > 0 else 0.26)
            length_ap = min(4.6, street_d - 1.2)
            if length_ap >= 2.2:
                c_ap = P(u_c, 0.75 + length_ap * 0.5)
                clear = True
                for du, dd in ((-1.3, 0.0), (1.3, 0.0), (0.0, 0.0), (0.0, 1.3), (0.0, -1.3)):
                    qx, qz = P(u_c + du, 0.85 + length_ap * 0.5 + dd)
                    if _pt_in_any_fp(qx, qz, bld_fps, pad=0.4) or sc.is_asphalt(qx, qz):
                        clear = False
                        break
                if clear and _emit_driveway_apron(sc, c_ap[0], c_ap[1], 2.6, length_ap, math.atan2(nz, nx)):
                    n_apr += 1
        if n_hed < max_hedges and L >= 4.6:
            side = -1.0 if (n_hed + int(seed)) % 2 == 0 else 1.0
            h_c = L * (0.26 if side > 0 else 0.74)
            hl = min(2.4, L * 0.25)
            for hd in (0.85, 1.45, 2.1, 2.8):
                if hd > street_d - 0.8:
                    break
                a_pt = P(h_c - hl, hd)
                b_pt = P(h_c + hl, hd)
                ok = True
                for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                    qx = a_pt[0] + (b_pt[0] - a_pt[0]) * t
                    qz = a_pt[1] + (b_pt[1] - a_pt[1]) * t
                    if sc.is_asphalt(qx, qz) or _pt_in_any_fp(qx, qz, bld_fps, pad=0.5):
                        ok = False
                        break
                    if avoid_circles and any(math.hypot(qx - c[0], qz - c[1]) < c[2] for c in avoid_circles):
                        ok = False
                        break
                if not ok:
                    continue
                if _safe_hedge(sc, [a_pt, b_pt], bounds, seed=seed * 7 + n_hed * 53 + int(hd * 10),
                               height=1.02 + 0.06 * (n_hed % 3), width=0.72, style="privet_trimmed"):
                    n_hed += 1
                    break
        if n_tr < max_trees:
            for (tu_frac, td) in ((0.12, 1.9), (0.88, 1.9), (0.50, 2.6), (0.25, 3.0), (0.75, 3.0)):
                tx, tz = P(L * tu_frac, td)
                if _pt_in_any_fp(tx, tz, bld_fps, pad=1.6):
                    continue
                sp = tree_species[(n_tr + int(seed)) % len(tree_species)]
                if _safe_tree(sc, tx, tz, bounds, placed_trees, species=sp,
                              scale=round(rng.uniform(0.76, 0.96), 2), yaw=(int(tx * 23 + tz * 7) % 360),
                              min_sep=7.6, avoid_fps=bld_fps, avoid_circles=avoid_circles):
                    n_tr += 1
                    break


def _safe_curb(sc, pts, bounds):
    safe = []
    for x, z in pts:
        p = _safe_spot(sc, x, z, bounds, radius_check=1.2)
        if p is None:
            return
        safe.append(p)
    try:
        sc.add_curb_ribbon(safe, curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
    except Exception:
        pass


def _safe_sidewalk(sc, pts, bounds, side=1, width=1.9):
    safe = []
    for x, z in pts:
        p = _safe_spot(sc, x, z, bounds, radius_check=2.2)
        if p is None:
            return
        safe.append(p)
    try:
        sc.add_sidewalk(safe, side=side, width=width, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.20)
    except Exception:
        pass


def _safe_crosswalk(sc, p0, p1, width=3.0, style="zebra"):
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 3.0:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    bar_w, gap = 0.50, 0.50
    margin = max(0.25, (L - 5.0) * 0.18)
    usable = L - 2.0 * margin
    n_bars = max(3, int(usable / (bar_w + gap)))
    pitch = usable / n_bars
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch
        ua, ub = max(0.02, uc - bar_w * 0.25), min(L - 0.02, uc + bar_w * 0.25)
        va, vb = -W * 0.5, W * 0.5
        w_pts = [(x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
                 (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
                 (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
                 (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va)]
        l_pts, road_ys, ground_ys = [], [], []
        for wx, wz in w_pts:
            ry = sc.fsb.surface_y(wx, wz, mode="road")
            gy = sc.fsb.surface_y(wx, wz, mode="max_ground")
            road_ys.append(ry)
            ground_ys.append(gy)
            l_pts.append(sc.to_local(wx, ry + 0.018, wz))
        if (max(road_ys) - min(ground_ys)) > 0.028:
            continue
        if (max(road_ys) - min(road_ys)) > 0.020:
            lift_y = max(road_ys) + 0.018
            if lift_y - min(road_ys) > 0.038:
                continue
            l_pts = [sc.to_local(wx, lift_y, wz) for wx, wz in w_pts]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1])
        pts = l_pts if (e1[0] * e2[1] - e1[1] * e2[0] >= 0.0) else [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        sc.mesh.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def _safe_lamps(sc, pts, bounds, spacing=32.0, height=8.0):
    if len(pts) < 2:
        return
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    n_l = max(1, int(math.floor(total / spacing)))
    for k in range(n_l + 1):
        st = k * (total / max(1, n_l))
        for i in range(len(pts) - 1):
            if cum[i] <= st <= cum[i + 1] or i == len(pts) - 2:
                seg = max(1e-6, cum[i + 1] - cum[i])
                t = max(0.0, min(1.0, (st - cum[i]) / seg))
                sx = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
                sz = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
                p = _safe_spot(sc, sx, sz, bounds, radius_check=1.6)
                if p is not None:
                    try:
                        sc.add_lamp_row([p], spacing=spacing, style="de_galv_led", min_dedup_m=18.0, height=height)
                    except Exception:
                        pass
                break


# ---------------------------------------------------------------------------
# Per-block streetscape details
# ---------------------------------------------------------------------------

def _sightline_circles(cam_x, cam_z, hdg_deg, length=42.0, radius=7.5):
    h = math.radians(hdg_deg)
    fx, fz = math.sin(h), -math.cos(h)
    out = [(cam_x, cam_z, 8.0)]
    for d in range(0, int(length) + 1, 6):
        out.append((cam_x + fx * d, cam_z + fz * d, radius))
    return out


# ---------------------------------------------------------------------------
# Cycle 4: lightweight bespoke street furniture / storefronts / hero house extras
# (all replace heavy stock furniture to free vertex budget for rich facades)
# ---------------------------------------------------------------------------

_C4_TEX_KEYS = {}

# Validated Cycle 4 misc furniture layout per block (replaces heavy stock props)
C4_MISC = {
    "n1": dict(benches=[(9950, -6000, 0.0)], planters=[(9935, -6380), (9760, -6430), (9958, -6008)],
               posts=[(9946, -5988)], meters=[(9952, -5994), (9740.14, -6043.92)], glass=[(9742, -6368)],
               bollards=[(9958, -5990), (9960, -6000), (9740, -6362), (9775.43, -6074.57)]),
    "n2": dict(benches=[(10175, -6440, 0.0), (10162, -6310, 0.0)], planters=[(10160, -6352), (10175, -6342)],
               posts=[(10189.14, -6373.92)], meters=[(10152, -6360)], glass=[],
               bollards=[(10142, -6358), (10146, -6358), (10230, -6227), (10093, -6248)]),
    "n3": dict(benches=[(10520, -6262, 28.0)], planters=[], posts=[(10540, -6388)], meters=[], glass=[(10532, -6133)],
               bollards=[(10514, -6246.4), (10518, -6246.4)], info=[(10623.34, -6262.77)]),
    "n4": dict(benches=[(10920, -6658, 0.0), (10950, -5938, 0.0)], planters=[(10924, -6658)], posts=[(10950, -5936)], meters=[], glass=[],
               bollards=[(10922, -6666), (10942, -6692), (10944, -6694), (10941.84, -6694.16)]),
    "s1": dict(benches=[(9914.5, -5497.9, 11.0), (9918.8, -5472.5, 17.0), (9652, -5876.75, 0.0), (9648, -5555, 0.0)], planters=[],
               posts=[(9695, -5882)], meters=[], glass=[], bollards=[(9642, -5538), (9644, -5534), (10075, -5802)]),
    "s2": dict(benches=[(10213.6, -5810, 0.0), (10375, -5720, 0.0)], planters=[(10222, -5810)], posts=[(10230, -5790)], meters=[], glass=[],
               bollards=[(10203.2, -5800)]),
    "s3": dict(benches=[(10526, -5653, 0.0), (10487, -5623, 46.0)], planters=[(10482, -5632)], posts=[(10485.5, -5629.5)], meters=[], glass=[],
               bollards=[(10385, -5726), (10569, -5697.5), (10575, -5696.5), (10578, -5668)]),
    "s4": dict(benches=[(10602, -5660, 0.0), (10804.5, -5622.3, 0.0)], planters=[], posts=[(10770, -5610)], meters=[], glass=[], bollards=[]),
}

# Validated Cycle 4 hedge / fence runs along clear yard lanes (2-point polylines)
C4_HEDGE_RUNS = {
    "n1": [((9836.8, -6445.3), (9851.9, -6437.1)), ((9882.6, -6420.4), (9897.6, -6412.2))],
    "n2": [((10087.7, -6136.3), (10102.3, -6127.1)), ((10131.8, -6108.5), (10146.4, -6099.4))],
    "n3": [((10503.8, -6245.2), (10521.0, -6245.4))],
    "n4": [((10796.6, -6538.6), (10811.8, -6530.4)), ((10842.7, -6514.0), (10857.9, -6505.8))],
    "s1": [((9879.5, -5761.9), (9863.0, -5766.7)), ((9829.5, -5776.2), (9813.0, -5781.0))],
    "s2": [((10145.0, -5580.8), (10150.0, -5597.2))],
    "s3": [((10676.5, -5811.7), (10661.1, -5819.2)), ((10629.7, -5834.5), (10614.3, -5842.0))],
    "s4": [((10689.1, -5459.3), (10705.1, -5452.7)), ((10737.4, -5439.4), (10753.3, -5432.8))],
}
C4_FENCE_RUNS = {
    "n1": [((9860.1, -6432.6), (9881.1, -6421.1)), ((9905.8, -6407.7), (9926.9, -6396.2)), ((9951.6, -6382.8), (9972.7, -6371.3))],
    "n2": [((10109.4, -6122.6), (10129.6, -6109.9)), ((10153.5, -6094.9), (10173.8, -6082.2)), ((10197.7, -6067.1), (10217.9, -6054.4))],
    "n3": [((10477.0, -6245.0), (10501.2, -6245.2)), ((10529.3, -6245.5), (10553.5, -6245.8)), ((10592.7, -6392.2), (10595.3, -6416.1))],
    "n4": [((10819.2, -6526.5), (10840.4, -6515.2)), ((10865.3, -6501.9), (10886.6, -6490.7)), ((10911.4, -6477.4), (10932.7, -6466.1))],
    "s1": [((9855.0, -5769.0), (9832.0, -5775.5)), ((9805.0, -5783.3), (9782.0, -5789.9)), ((9755.0, -5797.6), (9732.0, -5804.2))],
    "s2": [((10152.2, -5604.2), (10159.3, -5627.2)), ((10167.5, -5654.1), (10174.6, -5677.0)), ((10182.9, -5704.0), (10190.0, -5726.9))],
    "s3": [((10653.6, -5822.9), (10632.0, -5833.3)), ((10606.8, -5845.7), (10585.1, -5856.1)), ((10559.9, -5868.4), (10538.3, -5878.8))],
    "s4": [((10712.8, -5449.5), (10734.9, -5440.4)), ((10761.1, -5429.6), (10783.2, -5420.4)), ((10809.3, -5409.6), (10831.4, -5400.5))],
}
# CYCLE5_JOINED_START
def _c5_join_2pt_runs(runs, join_flags):
    """Join consecutive 2-point fence/hedge runs into continuous multi-point polylines."""
    if not runs:
        return []
    out = []
    cur = [runs[0][0], runs[0][1]]
    for i in range(1, len(runs)):
        if (i - 1) < len(join_flags) and join_flags[i - 1]:
            cur.append(runs[i][0])
            cur.append(runs[i][1])
        else:
            out.append(cur)
            cur = [runs[i][0], runs[i][1]]
    out.append(cur)
    return out


# Cycle 5 continuous joined fence runs (n3 gap 2->3 crosses Dahlheimer Weg asphalt, kept separate)
C5_FENCE_RUNS = {
    "n1": _c5_join_2pt_runs(C4_FENCE_RUNS["n1"], [True, True]),
    "n2": _c5_join_2pt_runs(C4_FENCE_RUNS["n2"], [True, True]),
    "n3": _c5_join_2pt_runs(C4_FENCE_RUNS["n3"], [True, False]),
    "n4": _c5_join_2pt_runs(C4_FENCE_RUNS["n4"], [True, True]),
    "s1": _c5_join_2pt_runs(C4_FENCE_RUNS["s1"], [True, True]),
    "s2": _c5_join_2pt_runs(C4_FENCE_RUNS["s2"], [True, True]),
    "s3": _c5_join_2pt_runs(C4_FENCE_RUNS["s3"], [True, True]),
    "s4": _c5_join_2pt_runs(C4_FENCE_RUNS["s4"], [True, True]),
}
# Cycle 5 continuous joined hedge runs
C5_HEDGE_RUNS = {
    "n1": _c5_join_2pt_runs(C4_HEDGE_RUNS["n1"], [True]),
    "n2": _c5_join_2pt_runs(C4_HEDGE_RUNS["n2"], [True]),
    "n3": _c5_join_2pt_runs(C4_HEDGE_RUNS["n3"], []),
    "n4": _c5_join_2pt_runs(C4_HEDGE_RUNS["n4"], [True]),
    "s1": _c5_join_2pt_runs(C4_HEDGE_RUNS["s1"], [True]),
    "s2": _c5_join_2pt_runs(C4_HEDGE_RUNS["s2"], []),
    "s3": _c5_join_2pt_runs(C4_HEDGE_RUNS["s3"], [True]),
    "s4": _c5_join_2pt_runs(C4_HEDGE_RUNS["s4"], [True]),
}
# CYCLE5_JOINED_END

HERO_BOX_IDS = set(v[0] for v in HERO_HOUSES.values())


def _c4_frame(cx, cz, yaw_deg):
    """Simple prop frame: local u -> (cos, +sin), local v -> (-sin, +cos) in world XZ (verify frame)."""
    a = math.radians(float(yaw_deg))
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v):
        return (cx + ca * u - sa * v, cz + sa * u + ca * v)
    return ca, sa, P


def _p3(P2, u, v, y):
    """Build world point (x, y, z) from a 2D frame function P2(u, v) -> (x, z)."""
    x, z = P2(u, v)
    return (x, y, z)


def _c4_poly_quad_out(sc, pts_w, mat, out, uvs=None):
    _emit_quad_out_hint(sc, pts_w, mat, out, uvs=uvs)


def _c4_compact_sign_tex(mb, text, bg_rgb, fg_rgb, w=384, h=64, lines=None):
    """Compact baseline SOF0 JPEG sign texture registered under ShopSign_* key."""
    import hashlib
    key = "ShopSign_" + hashlib.md5(f"{text}|{bg_rgb}|{fg_rgb}|{w}x{h}|c4".encode("utf-8")).hexdigest()[:10]
    if key in _C4_TEX_KEYS:
        # IMPORTANT: every block has its own MaterialBank -> always bind the path on the current bank
        mb._proc_files[key] = _C4_TEX_KEYS[key]
        return key
    tex_dir = _BLOCK_TEX_CACHE or os.path.join(SDIR, "build", "tex_cache_opt")
    path = os.path.join(tex_dir, f"mk_{key}.jpg")
    mb._proc_files[key] = path
    if not os.path.exists(path):
        try:
            im = Image.new("RGB", (w, h), tuple(bg_rgb))
            dr = ImageDraw.Draw(im)
            dr.rectangle([2, 2, w - 3, h - 3], outline=tuple(fg_rgb), width=max(2, h // 24))
            fpath = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            if lines is None:
                lines = [text]
            n_lines = max(1, len(lines))
            line_h = (h - 10) // n_lines
            for li, ln in enumerate(lines):
                fsize = int(line_h * 0.72)
                while fsize > 9:
                    try:
                        fnt = ImageFont.truetype(fpath, fsize)
                    except Exception:
                        fnt = ImageFont.load_default()
                    bb = dr.textbbox((0, 0), ln, font=fnt)
                    tw, th = bb[2] - bb[0], bb[3] - bb[1]
                    if tw <= w - 20 and th <= line_h - 2:
                        break
                    fsize -= 1
                yc = 5 + li * line_h + (line_h - (bb[3] - bb[1])) // 2 - bb[1]
                dr.text(((w - (bb[2] - bb[0])) // 2 - bb[0], yc), ln, fill=tuple(fg_rgb), font=fnt)
            im.save(path, format="JPEG", quality=66, progressive=False)
        except Exception as _e:
            print("[warn] c4 sign tex:", text, _e)
    _C4_TEX_KEYS[key] = path
    return key


def _c4_shared_tex(mb, kind):
    """Generate shared tileable procedural strip textures (shopfront band / ribbon window band)."""
    import hashlib
    key = "ShopSign_" + hashlib.md5(("shared|" + kind).encode("utf-8")).hexdigest()[:10]
    if key in _C4_TEX_KEYS:
        # IMPORTANT: every block has its own MaterialBank -> always bind the path on the current bank
        mb._proc_files[key] = _C4_TEX_KEYS[key]
        return key
    tex_dir = _BLOCK_TEX_CACHE or os.path.join(SDIR, "build", "tex_cache_opt")
    path = os.path.join(tex_dir, f"mk_{key}.jpg")
    mb._proc_files[key] = path
    if not os.path.exists(path):
        try:
            if kind == "shopband":
                W, H = 512, 160
                im = Image.new("RGB", (W, H), (26, 30, 36))
                dr = ImageDraw.Draw(im)
                # top lintel header band (y 0..26)
                dr.rectangle([0, 0, W, 26], fill=(40, 43, 48))
                dr.rectangle([0, 24, W, 28], fill=(112, 116, 122))
                dr.rectangle([0, 0, W, 4], fill=(20, 22, 26))
                # bottom kick plinth (y 128..160)
                dr.rectangle([0, 128, W, H], fill=(46, 48, 52))
                dr.rectangle([0, 128, W, 133], fill=(128, 132, 138))
                dr.rectangle([0, 133, W, 137], fill=(18, 20, 24))
                dr.rectangle([0, 152, W, H], fill=(26, 28, 32))
                # transom bar (y 46..51)
                dr.rectangle([0, 46, W, 51], fill=(36, 39, 44))
                dr.rectangle([0, 51, W, 53], fill=(96, 100, 106))
                # glass panes: 6 panes per tile, mullions 10px
                mw = 10
                n_p = 6
                pw = (W - 2 * 5) / float(n_p)
                for k in range(n_p):
                    x0 = int(round(2 + k * (pw + mw)))
                    x1 = int(round(x0 + pw))
                    # pane base gradient (sky reflector)
                    for yy in range(52, 128):
                        t = (yy - 52) / 76.0
                        rc = int(58 - 26 * t)
                        gc = int(72 - 32 * t)
                        bc = int(92 - 40 * t)
                        dr.line([(x0, yy), (x1, yy)], fill=(rc, gc, bc))
                    # subtle diagonal highlight streak
                    dr.polygon([(x0 + 6, 52), (x0 + int(pw * 0.42), 52), (x0 + int(pw * 0.18), 128), (x0 + 2, 128)],
                               fill=(76, 92, 112))
                    # interior warm display glow near bottom
                    dr.rectangle([x0 + 3, 98, x1 - 3, 126], fill=(62, 60, 54))
                    dr.rectangle([x0 + 6, 104, x0 + 14, 124], fill=(92, 84, 66))
                    dr.rectangle([x1 - 16, 108, x1 - 8, 124], fill=(54, 66, 82))
                    # frame highlight + mullion
                    dr.rectangle([x0 - 2, 52, x0, 128], fill=(92, 96, 102))
                    dr.rectangle([x0, 52, x1, 54], fill=(88, 92, 98))
                    dr.rectangle([x1, 52, x1 + 2, 128], fill=(20, 22, 26))
                # second transom shadow line across panes
                dr.rectangle([0, 86, W, 88], fill=(28, 32, 38))
            else:  # winband: subtle mullioned ribbon window band for upper commercial floors
                W, H = 384, 72
                im = Image.new("RGB", (W, H), (32, 40, 52))
                dr = ImageDraw.Draw(im)
                dr.rectangle([0, 0, W, 6], fill=(24, 26, 30))
                dr.rectangle([0, H - 6, W, H], fill=(24, 26, 30))
                dr.rectangle([0, 6, W, 9], fill=(116, 120, 126))
                dr.rectangle([0, H - 9, W, H - 6], fill=(90, 94, 100))
                n_p = 8
                mw = 12
                pw = (W - (n_p - 1) * mw - 8) / float(n_p)
                for k in range(n_p):
                    x0 = int(round(4 + k * (pw + mw)))
                    x1 = int(round(x0 + pw))
                    for yy in range(10, H - 10):
                        t = (yy - 10) / float(H - 20)
                        rc = int(46 - 20 * t)
                        gc = int(58 - 26 * t)
                        bc = int(76 - 34 * t)
                        dr.line([(x0, yy), (x1, yy)], fill=(rc, gc, bc))
                    # reflection streak
                    dr.polygon([(x0 + 4, 10), (x0 + int(pw * 0.35), 10), (x0 + int(pw * 0.14), H - 10), (x0 + 2, H - 10)],
                               fill=(64, 78, 98))
                    # vertical mullion
                    if k < n_p - 1:
                        dr.rectangle([x1, 10, x1 + mw, H - 10], fill=(30, 33, 38))
                        dr.rectangle([x1 + 1, 10, x1 + 3, H - 10], fill=(104, 108, 114))
                    # mid transom
                    dr.rectangle([x0, 50, x1, 53], fill=(28, 31, 36))
                    # end frames
                dr.rectangle([0, 10, 4, H - 10], fill=(30, 33, 38))
                dr.rectangle([W - 4, 10, W, H - 10], fill=(30, 33, 38))
            im.save(path, format="JPEG", quality=66, progressive=False)
        except Exception as _e:
            print("[warn] c4 shared tex:", kind, _e)
    _C4_TEX_KEYS[key] = path
    return key


def _c4_register_anchor(sc, wx, wz, kind, length=0.0, width=0.0, height=1.0, yaw=0.0, gy=None):
    """Register prop_anchor + collision box for a lightweight custom prop (zero levitation)."""
    fsb = sc.fsb
    if gy is None:
        try:
            gy = float(min(fsb.hgt_at(wx, wz), sc.ground_y(wx, wz)))
        except Exception:
            gy = float(sc.ground_y(wx, wz))
    if hasattr(sc, "prop_anchors"):
        sc.prop_anchors.append({
            "kind": str(kind),
            "pos_xz": (round(float(wx), 2), round(float(wz), 2)),
            "min_ground_y": round(gy, 3),
            "anchor_y": round(gy, 3),
            "bottom_y": round(gy, 3),
            "embed_m": 0.0,
            "local_base_z": 0.0,
        })
    if length > 0.0 and hasattr(sc, "register_collision_box"):
        bid = f"{sc.name}_{kind}_{len(getattr(sc, 'collision_boxes', [])) + 1:02d}"
        sc.register_collision_box(bid, str(kind), float(wx), float(wz), float(length), float(width),
                                  float(yaw), float(gy), float(height))


def _c4_bench(sc, x, z, yaw_deg=0.0, length=1.8):
    """Lightweight German park bench (timber slats + galv steel frame, ~150 verts)."""
    ca, sa, P = _c4_frame(x, z, yaw_deg)
    ux, uz = ca, sa
    gy = sc.ground_y(x, z)
    hl = length * 0.5
    # 2 concrete foot blocks
    for fu in (-hl + 0.28, hl - 0.28):
        fx, fz = P(fu, 0.0)
        _emit_oriented_box(sc, fx, fz, ux, uz, 0.16, 0.42, gy - 0.16, gy + 0.07, "ConcreteLightDE")
    # 2 steel leg frames (side panels as thin boxes)
    for fu in (-hl + 0.28, hl - 0.28):
        fx, fz = P(fu, 0.0)
        _emit_oriented_box(sc, fx, fz, ux, uz, 0.055, 0.44, gy + 0.07, gy + 0.44, "GalvSteelDE")
    # seat under-rail
    rx, rz = P(0.0, 0.0)
    _emit_oriented_box(sc, rx, rz, ux, uz, length - 0.20, 0.05, gy + 0.39, gy + 0.44, "GalvSteelDE")
    # 4 seat slats (single quads wood top + front edge)
    for k in range(4):
        v0 = -0.21 + k * 0.115
        v1 = v0 + 0.095
        q = [_p3(P, -hl, v0, gy + 0.465), _p3(P, hl, v0, gy + 0.465),
             _p3(P, hl, v1, gy + 0.465), _p3(P, -hl, v1, gy + 0.465)]
        _emit_quad_up(sc, q, "FurnDE_Timber")
    # 3 backrest slats (tilted slightly backward, -v side is back)
    for k in range(3):
        yb = gy + 0.56 + k * 0.135
        yt = yb + 0.105
        q = [_p3(P, -hl, -0.30, yb), _p3(P, hl, -0.30, yb),
             _p3(P, hl, -0.33, yt), _p3(P, -hl, -0.33, yt)]
        _emit_quad_out_hint(sc, q, "FurnDE_Timber", (sa, -ca))
    # back upright posts
    for fu in (-hl + 0.28, hl - 0.28):
        bx, bz = P(fu, -0.30)
        _emit_oriented_box(sc, bx, bz, ux, uz, 0.05, 0.06, gy + 0.40, gy + 0.92, "GalvSteelDE")
    _c4_register_anchor(sc, x, z, "german_park_bench", length, 0.62, 0.94, yaw_deg, gy=gy)


def _c4_planter(sc, x, z, seed=1, radius=0.78, height=0.60):
    """Lightweight precast concrete octagonal planter bowl with soil + alpha-mask shrubs (~110 verts)."""
    gy = sc.ground_y(x, z)
    segs = 8
    r_bot, r_top = radius * 0.76, radius
    ring_b = []
    ring_t = []
    for i in range(segs):
        ang = math.tau * i / segs + 0.2
        ring_b.append((x + math.cos(ang) * r_bot, gy - 0.25, z + math.sin(ang) * r_bot))
        ring_t.append((x + math.cos(ang) * r_top, gy + height, z + math.sin(ang) * r_top))
    for i in range(segs):
        j = (i + 1) % segs
        a, b = ring_b[i], ring_b[j]
        c, d = ring_t[j], ring_t[i]
        mx = (a[0] + b[0]) * 0.5 - x
        mz = (a[2] + b[2]) * 0.5 - z
        ml = math.hypot(mx, mz) or 1.0
        _emit_quad_out_hint(sc, [a, b, c, d], "ConcreteLightDE", (mx / ml, mz / ml))
        # rim top flat ring segment
        r_in = r_top * 0.84
        ai = (x + math.cos(math.tau * i / segs + 0.2) * r_in, gy + height, z + math.sin(math.tau * i / segs + 0.2) * r_in)
        bi = (x + math.cos(math.tau * j / segs + 0.2) * r_in, gy + height, z + math.sin(math.tau * j / segs + 0.2) * r_in)
        _emit_quad_up(sc, [d, c, bi, ai], "ConcreteLightDE")
    # soil disc (central fan)
    ysoil = gy + height - 0.045
    cx_w = (x, ysoil, z)
    c_loc = sc.to_local(*cx_w)
    c_idx = sc.mesh.add_vert(*c_loc)
    for i in range(segs):
        ang = math.tau * i / segs + 0.2
        ang2 = math.tau * ((i + 1) % segs) / segs + 0.2
        r_in = r_top * 0.83
        p0 = sc.to_local(x + math.cos(ang) * r_in, ysoil, z + math.sin(ang) * r_in)
        p1 = sc.to_local(x + math.cos(ang2) * r_in, ysoil, z + math.sin(ang2) * r_in)
        v0 = sc.mesh.add_vert(*p0)
        v1 = sc.mesh.add_vert(*p1)
        sc.mesh.add_face([c_idx, v0, v1], "FurnDE_Soil", uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
    # crossed shrub cards
    useed = max(1, int(seed))
    for k in range(3):
        ang = (useed * 37 + k * 60) * math.pi / 180.0
        uvec = (math.cos(ang), math.sin(ang), 0.0)
        vvec = (0.0, 0.0, 1.0)
        ctr = sc.to_local(x, gy + height + 0.34, z)
        sc.add_foliage_card(ctr, uvec, vvec, radius * 0.86, 0.36, mat_name="FurnDE_PlanterShrub")
    _c4_register_anchor(sc, x, z, "hex_concrete_planter", radius * 1.9, radius * 1.9, height + 0.45, 0.0, gy=gy)


def _c4_bollard(sc, x, z, yaw_deg=0.0):
    """Lightweight German white/red reflective drop-post bollard (~55 verts)."""
    gy = sc.ground_y(x, z)
    loc = sc.to_local(x, gy, z)
    lx, ly = loc[0], loc[1]
    zb = gy - 0.22 - sc.anchor_y
    zg = gy - sc.anchor_y
    sc.mesh.add_cylinder_world(lx, ly, zb, zg + 0.10, 0.095, "FurnDE_AnthraciteSteel", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, zg + 0.09, zg + 0.50, 0.058, "FurnDE_WhiteReflective", segs=6, cap_top=False)
    sc.mesh.add_cylinder_world(lx, ly, zg + 0.50, zg + 0.61, 0.062, "FurnDE_RedReflective", segs=6, cap_top=False)
    sc.mesh.add_cylinder_world(lx, ly, zg + 0.61, zg + 0.72, 0.056, "FurnDE_WhiteReflective", segs=6, cap_top=False)
    sc.mesh.add_cylinder_world(lx, ly, zg + 0.72, zg + 0.83, 0.060, "FurnDE_RedReflective", segs=6, cap_top=False)
    sc.mesh.add_cylinder_world(lx, ly, zg + 0.83, zg + 0.95, 0.053, "FurnDE_WhiteReflective", segs=6, cap_top=True)
    _c4_register_anchor(sc, x, z, "stvo_bollard_drop_post", 0.22, 0.22, 0.95, yaw_deg, gy=gy)


def _c4_post_box(sc, x, z, yaw_deg=0.0):
    """Lightweight German Deutsche Post yellow street post box with Post horn plate (~80 verts)."""
    gy = sc.ground_y(x, z)
    ca, sa, P = _c4_frame(x, z, yaw_deg)
    ux, uz = ca, sa
    # pedestal + body
    _emit_oriented_box(sc, x, z, ux, uz, 0.56, 0.46, gy - 0.05, gy + 0.46, "FurnDE_AnthraciteSteel")
    bx, bz = P(0.0, 0.0)
    _emit_oriented_box(sc, bx, bz, ux, uz, 0.54, 0.42, gy + 0.46, gy + 1.14, "FurnDE_PostYellow")
    _emit_oriented_box(sc, bx, bz, ux, uz, 0.58, 0.46, gy + 1.14, gy + 1.20, "FurnDE_PostYellow")
    # front (+v? choose local -v as front facing outward normal) Post horn plate + slot
    for sgn_out in (-1.0, 1.0):
        ox, oz = -sa * sgn_out, ca * sgn_out
        dd = 0.215
        y0, y1 = gy + 0.86, gy + 1.06
        q = [_p3(P, -0.15, dd * sgn_out, y0), _p3(P, 0.15, dd * sgn_out, y0),
             _p3(P, 0.15, dd * sgn_out, y1), _p3(P, -0.15, dd * sgn_out, y1)]
        _emit_quad_out_hint(sc, q, "FurnDE_PostHorn", (ox, oz), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        # mail slot dark plate
        q2 = [_p3(P, -0.20, dd * sgn_out, gy + 0.68), _p3(P, 0.20, dd * sgn_out, gy + 0.68),
              _p3(P, 0.20, dd * sgn_out, gy + 0.76), _p3(P, -0.20, dd * sgn_out, gy + 0.76)]
        _emit_quad_out_hint(sc, q2, "FurnDE_AnthraciteSteel", (ox, oz))
    _c4_register_anchor(sc, x, z, "deutsche_post_box", 0.62, 0.52, 1.38, yaw_deg, gy=gy)


def _c4_meter(sc, x, z, yaw_deg=0.0):
    """Lightweight German Parkscheinautomat with solar cap (~55 verts)."""
    gy = sc.ground_y(x, z)
    ca, sa, P = _c4_frame(x, z, yaw_deg)
    ux, uz = ca, sa
    _emit_oriented_box(sc, x, z, ux, uz, 0.12, 0.12, gy - 0.22, gy + 1.30, "GalvSteelDE")
    bx, bz = P(0.0, 0.0)
    _emit_oriented_box(sc, bx, bz, ux, uz, 0.34, 0.26, gy + 1.18, gy + 1.98, "FurnDE_AnthraciteSteel")
    ox, oz = -sa, ca
    # front screen + P sign (both sides for visibility)
    for sgn_out in (-1.0, 1.0):
        nX, nZ = ox * sgn_out, oz * sgn_out
        dd = 0.135 * sgn_out
        q = [_p3(P, -0.11, dd, gy + 1.48), _p3(P, 0.11, dd, gy + 1.48),
             _p3(P, 0.11, dd, gy + 1.72), _p3(P, -0.11, dd, gy + 1.72)]
        _emit_quad_out_hint(sc, q, "FurnDE_ParkScreen", (nX, nZ), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        qp = [_p3(P, -0.13, dd, gy + 1.80), _p3(P, 0.13, dd, gy + 1.80),
              _p3(P, 0.13, dd, gy + 2.04), _p3(P, -0.13, dd, gy + 2.04)]
        _emit_quad_out_hint(sc, qp, "FurnDE_PSign", (nX, nZ), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # solar cap
    _emit_oriented_box(sc, bx, bz, ux, uz, 0.38, 0.32, gy + 2.04, gy + 2.10, "FurnDE_SolarPanel")
    _c4_register_anchor(sc, x, z, "parking_meter_de", 0.44, 0.38, 2.10, yaw_deg, gy=gy)


def _c4_glass_bank(sc, x, z, yaw_deg=0.0):
    """Lightweight 3-bin Weiss/Braun/Gruen Altglas igloo bank with labels (~260 verts)."""
    gy = sc.ground_y(x, z)
    ca, sa, P = _c4_frame(x, z, yaw_deg)
    ux, uz = ca, sa
    pad_w, pad_d = 3.78, 1.14
    pcx, pcz = P(0.0, 0.0)
    _emit_oriented_box(sc, pcx, pcz, ux, uz, pad_w, pad_d, gy - 0.30, gy + 0.085, "granite_de")
    kinds = (("FurnDE_GlassWhite", (0.006, 0.0, 0.326, 1.0)),
             ("FurnDE_GlassBrown", (0.338, 0.0, 0.658, 1.0)),
             ("FurnDE_GlassGreen", (0.670, 0.0, 0.992, 1.0)))
    segs = 10
    for bi, (bmat, luv) in enumerate(kinds):
        bcx_l = (bi - 1) * 1.18
        bcx, bcz = P(bcx_l, 0.0)
        # 3-ring squashed dome (loft via manual ring quads)
        rings = [(gy + 0.085, 0.52, 0.43), (gy + 0.72, 0.56, 0.46), (gy + 1.10, 0.40, 0.33),
                 (gy + 1.325, 0.15, 0.13)]
        ring_pts = []
        for (ry, rx, rz) in rings:
            ring_pts.append([(bcx + ca * (math.cos(math.tau * i / segs) * rx) - sa * (math.sin(math.tau * i / segs) * rz),
                              ry,
                              bcz + sa * (math.cos(math.tau * i / segs) * rx) + ca * (math.sin(math.tau * i / segs) * rz))
                             for i in range(segs)])
        for ri in range(len(ring_pts) - 1):
            r0, r1 = ring_pts[ri], ring_pts[ri + 1]
            for i in range(segs):
                j = (i + 1) % segs
                mx = (r0[i][0] + r0[j][0]) * 0.5 - bcx
                mz = (r0[i][2] + r0[j][2]) * 0.5 - bcz
                ml = math.hypot(mx, mz) or 1.0
                _emit_quad_out_hint(sc, [r0[i], r0[j], r1[j], r1[i]], bmat, (mx / ml, mz / ml))
        # top cap fan
        top = ring_pts[-1]
        ctr_w = (bcx, rings[-1][0], bcz)
        ctr_l = sc.to_local(*ctr_w)
        ci = sc.mesh.add_vert(*ctr_l)
        for i in range(segs):
            j = (i + 1) % segs
            v0 = sc.mesh.add_vert(*sc.to_local(*top[i]))
            v1 = sc.mesh.add_vert(*sc.to_local(*top[j]))
            sc.mesh.add_face([ci, v0, v1], bmat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
        # front label plate (-v side) on both faces for visibility
        for sgn in (-1.0, 1.0):
            ox, oz = -sa * sgn, ca * sgn
            dd = 0.472 * sgn
            q = [_p3(P, bcx_l - 0.21, dd, gy + 0.22), _p3(P, bcx_l + 0.21, dd, gy + 0.22),
                 _p3(P, bcx_l + 0.21, dd, gy + 0.62), _p3(P, bcx_l - 0.21, dd, gy + 0.62)]
            _emit_quad_out_hint(sc, q, "FurnDE_GlassLabel", (ox, oz),
                                uvs=[(luv[0], luv[1]), (luv[2], luv[1]), (luv[2], luv[3]), (luv[0], luv[3])])
    _c4_register_anchor(sc, x, z, "glass_recycling_bank", pad_w, pad_d, 1.52, yaw_deg, gy=gy)


def _c4_pylon(sc, x, z, yaw_deg=0.0):
    """Lightweight NVV Haltestelle stop pylon: pole + circular H flag + timetable vitrine (~95 verts)."""
    gy = sc.ground_y(x, z)
    ca, sa, P = _c4_frame(x, z, yaw_deg)
    loc = sc.to_local(x, gy, z)
    lx, ly = loc[0], loc[1]
    zb = gy - 0.26 - sc.anchor_y
    zg = gy - sc.anchor_y
    sc.mesh.add_cylinder_world(lx, ly, zb, zg + 0.34, 0.21, "ConcreteLightDE", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, zg + 0.30, zg + 3.62, 0.048, "GalvSteelDE", segs=6, cap_top=True)
    # H-sign round disc (StVO atlas H with alpha clip), 0.54 m square, facing local +-v
    for sgn in (-1.0, 1.0):
        ox, oz = -sa * sgn, ca * sgn
        hw = 0.27
        yc = gy + 3.20
        dd = 0.035 * sgn
        q = [_p3(P, -hw, dd, yc - hw), _p3(P, hw, dd, yc - hw),
             _p3(P, hw, dd, yc + hw), _p3(P, -hw, dd, yc + hw)]
        _emit_quad_out_hint(sc, q, "StvoSignsAtlasDE", (ox, oz),
                            uvs=[(0.25, 0.00), (0.50, 0.00), (0.50, 0.50), (0.25, 0.50)])
        if sgn > 0:
            qb = [_p3(P, -hw, -0.01, yc - hw), _p3(P, hw, -0.01, yc - hw),
                  _p3(P, hw, -0.01, yc + hw), _p3(P, -hw, -0.01, yc + hw)]
            _emit_quad_out_hint(sc, qb, "SignBackDE", (-ox, -oz))
    # sub-route sign plate below H disc
    for sgn in (-1.0, 1.0):
        ox, oz = -sa * sgn, ca * sgn
        dd = 0.035 * sgn
        q = [_p3(P, -0.25, dd, gy + 2.74), _p3(P, 0.25, dd, gy + 2.74),
             _p3(P, 0.25, dd, gy + 2.90), _p3(P, -0.25, dd, gy + 2.90)]
        _emit_quad_out_hint(sc, q, "FurnDE_NVV_Stripe", (ox, oz), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # timetable vitrine box (double sided poster)
    for sgn in (-1.0, 1.0):
        ox, oz = -sa * sgn, ca * sgn
        dd = 0.06 * sgn
        q = [_p3(P, -0.23, dd, gy + 1.06), _p3(P, 0.23, dd, gy + 1.06),
             _p3(P, 0.23, dd, gy + 1.78), _p3(P, -0.23, dd, gy + 1.78)]
        _emit_quad_out_hint(sc, q, "FurnDE_NVV_Timetable", (ox, oz), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        qb = [_p3(P, -0.27, dd * 0.4, gy + 1.00), _p3(P, 0.27, dd * 0.4, gy + 1.00),
              _p3(P, 0.27, 0.0, gy + 1.84), _p3(P, -0.27, 0.0, gy + 1.84)]
        if sgn < 0:
            _emit_quad_out_hint(sc, qb, "FurnDE_AnthraciteSteel", (ox, oz))
    _c4_register_anchor(sc, x, z, "nvv_stop_pylon", 0.56, 0.38, 3.56, yaw_deg, gy=gy)


def _c4_schedule_board(sc, x, z, yaw_deg=0.0):
    """NVV bus-stop timetable board: 2 posts + framed vitrine + printed timetable (~80 verts)."""
    gy = sc.ground_y(x, z)
    ca, sa, P = _c4_frame(x, z, yaw_deg)
    ux, uz = ca, sa
    for pu in (-0.24, 0.24):
        px, pz = P(pu, 0.0)
        loc = sc.to_local(px, gy, pz)
        sc.mesh.add_cylinder_world(loc[0], loc[1], gy - 0.26 - sc.anchor_y, gy + 2.32 - sc.anchor_y,
                                   0.030, "GalvSteelDE", segs=6, cap_top=True)
    # header cap
    bx, bz = P(0.0, 0.0)
    _emit_oriented_box(sc, bx, bz, ux, uz, 0.68, 0.14, gy + 2.18, gy + 2.33, "FurnDE_NVV_Stripe")
    # vitrine frame box
    _emit_oriented_box(sc, bx, bz, ux, uz, 0.58, 0.07, gy + 1.06, gy + 2.02, "FurnDE_AnthraciteSteel")
    # timetable poster faces (both sides)
    for sgn in (-1.0, 1.0):
        ox, oz = -sa * sgn, ca * sgn
        dd = 0.042 * sgn
        q = [_p3(P, -0.26, dd, gy + 1.10), _p3(P, 0.26, dd, gy + 1.10),
             _p3(P, 0.26, dd, gy + 1.98), _p3(P, -0.26, dd, gy + 1.98)]
        _emit_quad_out_hint(sc, q, "FurnDE_NVV_Timetable", (ox, oz), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # small route plate under vitrine
    for sgn in (-1.0, 1.0):
        ox, oz = -sa * sgn, ca * sgn
        dd = 0.042 * sgn
        q = [_p3(P, -0.26, dd, gy + 0.90), _p3(P, 0.26, dd, gy + 0.90),
             _p3(P, 0.26, dd, gy + 1.02), _p3(P, -0.26, dd, gy + 1.02)]
        _emit_quad_out_hint(sc, q, "FurnDE_NVV_SubSign", (ox, oz), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    _c4_register_anchor(sc, x, z, "nvv_timetable_board", 0.66, 0.16, 2.33, yaw_deg, gy=gy)


def _c4_stop_furniture(sc, bounds, stats, block_key):
    """Place validated Cycle 4 NVV stop furniture (shelters, boards, light pylons, benches, planters)."""
    for nm, v in STOP_FURN.items():
        if v["bk"] != block_key:
            continue
        cx, cz = v["cx"], v["cz"]
        yaw = v["yaw"]
        # stock glass shelter (validated exact center); collision auto-registered
        if not sc.is_asphalt(cx, cz):
            sc.add_bus_shelter((cx, cz), yaw=yaw, bays=int(v["bays"]), style="de_glass_dark")
            stats["c4_shelters"] = stats.get("c4_shelters", 0) + 1
        b = v["bench"]
        _c4_bench(sc, b[0], b[1], yaw_deg=v["byaw"], length=1.8)
        stats["c4_benches"] = stats.get("c4_benches", 0) + 1
        pl = v["planter"]
        _c4_planter(sc, pl[0], pl[1], seed=int(abs(pl[0] * 7 + pl[1] * 3)) % 997)
        bd = v["board"]
        _c4_schedule_board(sc, bd[0], bd[1], yaw_deg=yaw)
        stats["c4_boards"] = stats.get("c4_boards", 0) + 1
        for (px, pz) in v["pylons"]:
            _c4_pylon(sc, px, pz, yaw_deg=yaw)
            stats["c4_pylons"] = stats.get("c4_pylons", 0) + 1


def _c4_info_board(sc, x, z, yaw_deg=0.0):
    """Gartenstadt Eichwald neighbourhood info board with map/graphic panel (~110 verts)."""
    gy = sc.ground_y(x, z)
    ca, sa, P = _c4_frame(x, z, yaw_deg)
    ux, uz = ca, sa
    for pu in (-0.72, 0.72):
        px, pz = P(pu, 0.0)
        loc = sc.to_local(px, gy, pz)
        sc.mesh.add_cylinder_world(loc[0], loc[1], gy - 0.28 - sc.anchor_y, gy + 2.42 - sc.anchor_y,
                                   0.042, "GalvSteelDE", segs=6, cap_top=True)
    bx, bz = P(0.0, 0.0)
    _emit_oriented_box(sc, bx, bz, ux, uz, 1.84, 0.10, gy + 0.92, gy + 2.20, "FurnDE_AnthraciteSteel")
    _emit_oriented_box(sc, bx, bz, ux, uz, 2.00, 0.22, gy + 2.20, gy + 2.30, "plinth_dark_de")
    mb = sc.mat_bank
    tex = _c4_compact_sign_tex(mb, "GARTENSTADT EICHWALD", (38, 74, 56), (246, 242, 224), w=384, h=270,
                               lines=["GARTENSTADT EICHWALD", "JOSEPH-BEUYS-STELEN", "DAHLHEIMER WEG  |  KASSEL",
                                      "historische Kulturlandschaft  ·  Rundweg 3,4 km", "Jakobuskirche  ·  Wichtelbrunnenbad"])
    for sgn in (-1.0, 1.0):
        ox, oz = -sa * sgn, ca * sgn
        dd = 0.056 * sgn
        q = [_p3(P, -0.84, dd, gy + 1.00), _p3(P, 0.84, dd, gy + 1.00),
             _p3(P, 0.84, dd, gy + 2.12), _p3(P, -0.84, dd, gy + 2.12)]
        _emit_quad_out_hint(sc, q, tex, (ox, oz), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    _c4_register_anchor(sc, x, z, "eichwald_info_board", 2.0, 0.42, 2.32, yaw_deg, gy=gy)


def _c4_stele(sc, x, z, idx=0):
    """Kassel Joseph Beuys basalt stele (~2.05 m) with concrete base & bronze plaque (~70 verts)."""
    gy = sc.ground_y(x, z)
    mb = sc.mat_bank
    tex = _c4_compact_sign_tex(mb, "BEUYS STELE", (58, 42, 24), (226, 186, 96), w=256, h=64)
    # concrete base slab
    _add_world_box(sc, x - 0.38, x + 0.38, gy - 0.30, gy + 0.16, z - 0.38, z + 0.38, "ConcreteLightDE", uv_scale=0.6)
    # basalt shaft with chamfered cap
    _add_world_box(sc, x - 0.25, x + 0.25, gy + 0.16, gy + 2.10, z - 0.25, z + 0.25, "BasaltDarkDE", uv_scale=0.7)
    _add_world_box(sc, x - 0.20, x + 0.20, gy + 2.10, gy + 2.20, z - 0.20, z + 0.20, "BasaltDarkDE", uv_scale=0.7)
    # bronze plaque on all 4 faces
    y0, y1 = gy + 1.12, gy + 1.56
    for (nx, nz, ox, oz) in ((0, -1, 0, 0.256), (0, 1, 0, -0.256), (-1, 0, 0.256, 0), (1, 0, -0.256, 0)):
        pass
    # faces: -z (south? world +z south), +z, -x, +x
    q_s = [(x - 0.20, y0, z + 0.256), (x + 0.20, y0, z + 0.256), (x + 0.20, y1, z + 0.256), (x - 0.20, y1, z + 0.256)]
    _emit_quad_out_hint(sc, q_s, tex, (0.0, 1.0), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    q_n = [(x - 0.20, y0, z - 0.256), (x + 0.20, y0, z - 0.256), (x + 0.20, y1, z - 0.256), (x - 0.20, y1, z - 0.256)]
    _emit_quad_out_hint(sc, q_n, tex, (0.0, -1.0), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    q_e = [(x + 0.256, y0, z - 0.20), (x + 0.256, y0, z + 0.20), (x + 0.256, y1, z + 0.20), (x + 0.256, y1, z - 0.20)]
    _emit_quad_out_hint(sc, q_e, tex, (1.0, 0.0), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    q_w = [(x - 0.256, y0, z - 0.20), (x - 0.256, y0, z + 0.20), (x - 0.256, y1, z + 0.20), (x - 0.256, y1, z - 0.20)]
    _emit_quad_out_hint(sc, q_w, tex, (-1.0, 0.0), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    _c4_register_anchor(sc, x, z, "beuys_stele", 0.6, 0.6, 2.20, 0.0, gy=gy)


def _c4_place_misc(sc, bounds, stats, block_key):
    """Place validated Cycle 4 lightweight misc street furniture for a block."""
    d = C4_MISC.get(block_key)
    if not d:
        return
    for i, (x, z, yw) in enumerate(d.get("benches", [])):
        _c4_bench(sc, x, z, yaw_deg=yw, length=1.8)
    for i, (x, z) in enumerate(d.get("planters", [])):
        _c4_planter(sc, x, z, seed=11 + i * 7 + int(abs(x)) % 13)
    for (x, z) in d.get("posts", []):
        _c4_post_box(sc, x, z, yaw_deg=0.0)
    for (x, z) in d.get("meters", []):
        _c4_meter(sc, x, z, yaw_deg=0.0)
    for (x, z) in d.get("glass", []):
        _c4_glass_bank(sc, x, z, yaw_deg=0.0)
    for (x, z) in d.get("bollards", []):
        _c4_bollard(sc, x, z, yaw_deg=0.0)
    for (x, z) in d.get("info", []):
        _c4_info_board(sc, x, z, yaw_deg=0.0)


# ---------------------------------------------------------------------------
# Cycle 4: commercial storefronts / portals / loading bays / glazing
# ---------------------------------------------------------------------------

def _sf_frame(fp, ei):
    """Outward-facing frame for footprint edge ei (flips normal so it points outward)."""
    n = len(fp)
    a, b = fp[ei], fp[(ei + 1) % n]
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    ux, uz = dx / L, dz / L
    nx, nz = -dz / L, dx / L
    mx, mz = a[0] + ux * (L * 0.5), a[1] + uz * (L * 0.5)
    if _pt_in_poly_early((mx + nx * 0.35, mz + nz * 0.35), fp):
        nx, nz = -nx, -nz
    return {"p0": a, "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L}


def _emit_storefronts_for_box(sc, box_id, rec, stats):
    """Emit crisp 3D commercial storefronts: full shopfront band, projected portals, loading bays, fascia."""
    ent = STOREFRONTS.get(box_id)
    if not ent:
        return
    tenant, items = ent
    fp = rec["fp"]
    n = len(fp)
    base_top = rec.get("base_top", rec["gmax"] + 0.16)
    plinth_top = rec.get("plinth_top", base_top + 0.55)
    eave_y = rec["eave_y"]
    floor_h = rec["floor_h"]
    roof = rec["roof"]
    is_flat = (roof == "flat")
    mb = sc.mat_bank
    sign_spec = BOX_SIGNS.get(box_id)
    sign_tex = _c4_compact_sign_tex(mb, sign_spec[0], sign_spec[1], sign_spec[2], w=384, h=64) if sign_spec else None
    # Cycle 5: wide single centered fascia sign texture (10.67:1 so single sign stays undistorted)
    sign_tex_w = _c4_compact_sign_tex(mb, sign_spec[0], sign_spec[1], sign_spec[2], w=512, h=48) if sign_spec else None
    shopband = _c4_shared_tex(mb, "shopband") if is_flat else None
    frames = {}
    edge_gy = {}

    def frame_for(ei):
        if ei not in frames:
            frames[ei] = _sf_frame(fp, ei)
            a, b = fp[ei], fp[(ei + 1) % n]
            edge_gy[ei] = _edge_max_ground(sc, a, b, step=2.0)
        return frames[ei]

    def emit_quad(u0, u1, y0, y1, d, mat, fr, uv=None):
        p0, ux, uz, nx, nz = fr["p0"], fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        pts = [(p0[0] + ux * u0 + nx * d, y0, p0[1] + uz * u0 + nz * d),
               (p0[0] + ux * u1 + nx * d, y0, p0[1] + uz * u1 + nz * d),
               (p0[0] + ux * u1 + nx * d, y1, p0[1] + uz * u1 + nz * d),
               (p0[0] + ux * u0 + nx * d, y1, p0[1] + uz * u0 + nz * d)]
        if uv is None:
            uvs2 = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        elif len(uv) == 4 and not isinstance(uv[0], (tuple, list)):
            ua, va, ub, vb = uv
            uvs2 = [(ua, va), (ub, va), (ub, vb), (ua, vb)]
        else:
            uvs2 = uv
        _emit_quad_out_hint(sc, pts, mat, (nx, nz), uvs=uvs2)

    def emit_horiz(u0, u1, d0, d1, y, mat, fr, down=False):
        p0, ux, uz, nx, nz = fr["p0"], fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        pts = [(p0[0] + ux * u0 + nx * d0, y, p0[1] + uz * u0 + nz * d0),
               (p0[0] + ux * u1 + nx * d0, y, p0[1] + uz * u1 + nz * d0),
               (p0[0] + ux * u1 + nx * d1, y, p0[1] + uz * u1 + nz * d1),
               (p0[0] + ux * u0 + nx * d1, y, p0[1] + uz * u0 + nz * d1)]
        if down:
            _emit_quad_down(sc, pts, mat)
        else:
            _emit_quad_up(sc, pts, mat)

    def emit_box(u0, u1, d0, d1, y0, y1, mat, fr):
        emit_quad(u0, u1, y0, y1, d1, mat, fr)
        p0, ux, uz, nx, nz = fr["p0"], fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        for uu, sgn in ((u0, -1.0), (u1, 1.0)):
            pts = [(p0[0] + ux * uu + nx * d0, y0, p0[1] + uz * uu + nz * d0),
                   (p0[0] + ux * uu + nx * d1, y0, p0[1] + uz * uu + nz * d1),
                   (p0[0] + ux * uu + nx * d1, y1, p0[1] + uz * uu + nz * d1),
                   (p0[0] + ux * uu + nx * d0, y1, p0[1] + uz * uu + nz * d0)]
            _emit_quad_out_hint(sc, pts, mat, (ux * sgn, uz * sgn))
        emit_horiz(u0, u1, d0, d1, y1, mat, fr, down=False)

    # ---------------- flat commercial halls: continuous textured shopfront band ----------
    if is_flat and shopband is not None:
        # 1) full-length shopfront band on every storefront edge (validated 0.4 .. L-0.4 band)
        band_y = {}
        for ei in sorted(set(int(it[1]) for it in items)):
            fr = frame_for(ei)
            L = fr["L"]
            emx, _emn = edge_gy[ei]
            yb0 = max(base_top + 0.05, emx + 0.08)
            yb1 = min(yb0 + 3.12, plinth_top + floor_h - 0.10, eave_y - 0.34)
            if yb1 - yb0 < 1.6:
                continue
            band_y[ei] = (yb0, yb1)
            u_rep = max(1.0, round((L - 0.8) / 6.2))
            emit_quad(0.40, L - 0.40, yb0, yb1, 0.085, shopband, fr,
                      uv=[(0.0, 0.0), (u_rep, 0.0), (u_rep, 1.0), (0.0, 1.0)])
            # dark header cornice + plinth base band just above/below the shopfront
            emit_quad(0.40, L - 0.40, yb1, yb1 + 0.22, 0.105, "DarkMetalFrameDE", fr)
            emit_quad(0.40, L - 0.40, yb0 - 0.26, yb0, 0.105, "plinth_dark_de", fr)
            stats["c4_storefront_items"] = stats.get("c4_storefront_items", 0) + 1

        # 2) Cycle 5: neutral fascia bands on every storefront edge + ONE centered crisp brand sign
        #    (replaces repeated REWE/BAUMARKT/WERKSTATT logos per ~17 m edge)
        if band_y:
            _sign_edges = set(int(it[1]) for it in items if it[0] in ("portal", "load") and int(it[1]) in band_y)
            if not _sign_edges:
                _sign_edges = {max(band_y.keys(), key=lambda e: fr_L(fp, e))}
            for ei in sorted(band_y.keys()):
                fr = frame_for(ei)
                L = fr["L"]
                yf0 = plinth_top + floor_h + 0.16
                hf = 0.46
                if yf0 + hf > eave_y - 0.20:
                    yf0 = min(yf0, eave_y - 0.20 - hf)
                if yf0 + hf <= eave_y + 0.01:
                    emit_quad(0.40, L - 0.40, yf0, yf0 + hf, 0.102, "FasciaNeutralDE", fr)
                    emit_quad(0.40, L - 0.40, yf0 + hf, yf0 + hf + 0.05, 0.106, "DarkMetalFrameDE", fr)
                    if sign_tex_w and ei in _sign_edges:
                        hs = 0.60
                        sw = min(L - 1.2, 10.2)
                        if sw < hs * 10.67:
                            sw = max(3.6, min(L - 1.0, hs * 10.67))
                        su0, su1 = L * 0.5 - sw * 0.5, L * 0.5 + sw * 0.5
                        sy0 = yf0 - 0.06
                        # Cycle 6: dark backing panel + thin white frame so hero signs read at street distance
                        bp = 0.16
                        emit_quad(su0 - bp, su1 + bp, sy0 - bp, sy0 + hs + bp, 0.110, "plinth_dark_de", fr)
                        fw_ = 0.075
                        for (fa, fb, ya, yb) in ((su0 - bp, su1 + bp, sy0 + hs + bp - fw_, sy0 + hs + bp),
                                                 (su0 - bp, su1 + bp, sy0 - bp, sy0 - bp + fw_),
                                                 (su0 - bp, su0 - bp + fw_, sy0 - bp, sy0 + hs + bp),
                                                 (su1 + bp - fw_, su1 + bp, sy0 - bp, sy0 + hs + bp)):
                            emit_quad(fa, fb, ya, yb, 0.118, "WhiteAccentDE", fr)
                        emit_quad(su0, su1, sy0, sy0 + hs, 0.124, sign_tex_w, fr)
                        stats["signs"] = stats.get("signs", 0) + 1

    # ---------------- per-item 3D relief: portals / loading bays / pitched-shop glazing --------
    order = {"portal": 0, "load": 1, "glaze": 2}
    portal_idx = 0
    for it in sorted(items, key=lambda q: order.get(q[0], 3)):
        kind, ei, uc, w, depth = it[0], int(it[1]), float(it[2]), float(it[3]), float(it[4])
        if ei < 0 or ei >= n:
            continue
        if is_flat and kind == "glaze":
            continue  # replaced by continuous shopfront band above
        fr = frame_for(ei)
        L = fr["L"]
        emx, emn = edge_gy[ei]
        u0, u1 = uc - w * 0.5, uc + w * 0.5
        if is_flat:
            y_floor = max(base_top + 0.05, emx + 0.08)
            top_lim = min(plinth_top + floor_h - 0.12, eave_y - 0.24)
            dp = 0.022  # sits proud of the 0.085 shopfront band
        else:
            y_floor = max(base_top + 0.08, emx + 0.12)
            top_lim = min(plinth_top + floor_h - 0.08, eave_y - 0.26)
            dp = 0.0

        if kind == "portal":
            h_door = max(2.25, min(2.58, top_lim - y_floor - 0.92))
            y_dt = y_floor + h_door
            d_can = max(0.45, depth - 0.04)
            # threshold / doormat slab (within validated clear rect margin)
            emit_horiz(u0 - 0.06, u1 + 0.06, 0.04, d_can - 0.06, y_floor + 0.012, "ConcretePadDE", fr)
            emit_quad(u0 - 0.06, u1 + 0.06, y_floor - 0.22, y_floor + 0.012, d_can - 0.06, "plinth_dark_de", fr)
            # dark portal surround frame: 2 jambs + lintel inside opening width
            jw = 0.20
            for (ja, jb) in ((u0, u0 + jw), (u1 - jw, u1)):
                emit_quad(ja, jb, y_floor, y_dt + 0.30, 0.075 + dp, "DarkMetalFrameDE", fr)
            emit_quad(u0, u1, y_dt, y_dt + 0.30, 0.075 + dp, "DarkMetalFrameDE", fr)
            in0, in1 = u0 + jw, u1 - jw
            door_w = min(2.35, max(1.50, w * 0.56))
            du0, du1 = uc - door_w * 0.5, uc + door_w * 0.5
            # transom frame band + glazed transom + side display windows
            emit_quad(in0, in1, y_dt - 0.30, y_dt, 0.060 + dp, "DarkMetalFrameDE", fr)
            transom_gl = [(in0 + 0.04, du0 - 0.08), (du1 + 0.08, in1 - 0.04)]
            for (ga, gb) in transom_gl:
                if gb > ga + 0.12:
                    emit_quad(ga, gb, y_dt - 0.31, y_dt, 0.080 + dp, "THA7WindowAtlasDE", fr, uv=(0.05, 0.05, 0.45, 0.30))
                    emit_quad(ga, gb, y_floor + 0.44, y_dt - 0.34, 0.070 + dp, "THA7WindowAtlasDE", fr,
                              uv=(0.06, 0.06, 0.46, 0.90))
                    emit_quad(ga, gb, y_floor, y_floor + 0.46, 0.085 + dp, "plinth_dark_de", fr)
                    emit_quad(ga, gb, y_floor + 0.40, y_floor + 0.46, 0.110 + dp, "DarkMetalFrameDE", fr)
            # entrance door: dark frame + two glass leaves + kick plate
            emit_quad(du0 - 0.09, du1 + 0.09, y_floor, y_dt, 0.088 + dp, "DarkMetalFrameDE", fr)
            dm = uc
            emit_quad(du0 + 0.05, dm - 0.035, y_floor + 0.14, y_dt - 0.30, 0.105 + dp, "THA7WindowAtlasDE", fr,
                      uv=(0.055, 0.06, 0.47, 0.94))
            emit_quad(dm + 0.035, du1 - 0.05, y_floor + 0.14, y_dt - 0.30, 0.105 + dp, "THA7WindowAtlasDE", fr,
                      uv=(0.055, 0.06, 0.47, 0.94))
            emit_quad(du0 + 0.03, du1 - 0.03, y_floor, y_floor + 0.16, 0.110 + dp, "GalvSteelDE", fr)
            # projecting flat entrance canopy (within validated depth) + light fascia lip
            y_can = y_dt + 0.26
            if y_can + 0.18 <= top_lim + 0.55:
                emit_horiz(u0 - 0.07, u1 + 0.07, 0.02, d_can, y_can + 0.15, "ConcreteLightDE", fr)
                emit_horiz(u0 - 0.07, u1 + 0.07, 0.02, d_can, y_can, "DarkMetalFrameDE", fr, down=True)
                emit_quad(u0 - 0.07, u1 + 0.07, y_can, y_can + 0.15, d_can, "WhiteAccentDE", fr)
                p0, ux, uz, nx, nz = fr["p0"], fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                for uu, sgn in ((u0 - 0.07, -1.0), (u1 + 0.07, 1.0)):
                    pts = [(p0[0] + ux * uu + nx * 0.02, y_can, p0[1] + uz * uu + nz * 0.02),
                           (p0[0] + ux * uu + nx * d_can, y_can, p0[1] + uz * uu + nz * d_can),
                           (p0[0] + ux * uu + nx * d_can, y_can + 0.15, p0[1] + uz * uu + nz * d_can),
                           (p0[0] + ux * uu + nx * 0.02, y_can + 0.15, p0[1] + uz * uu + nz * 0.02)]
                    _emit_quad_out_hint(sc, pts, "WhiteAccentDE", (ux * sgn, uz * sgn))
                if depth >= 0.95:
                    for pu in (u0 + 0.10, u1 - 0.10):
                        gx = p0[0] + ux * pu + nx * (d_can - 0.10)
                        gz = p0[1] + uz * pu + nz * (d_can - 0.10)
                        gyy = sc.ground_y(gx, gz)
                        _emit_oriented_box(sc, gx, gz, ux, uz, 0.11, 0.11, gyy - 0.28, y_can - 0.02,
                                           "DarkMetalFrameDE")
                # brand sign mounted on canopy front face (pitched small shops only; flat halls use single centered fascia sign)
                if sign_tex and (not is_flat):
                    sh = 0.42
                    sy0 = y_can - 0.30
                    sw = min(w * 0.86, 4.48)
                    su0, su1 = max(u0 - 0.06, uc - sw * 0.5), min(u1 + 0.06, uc + sw * 0.5)
                    emit_quad(su0, su1, sy0, sy0 + sh, d_can + 0.012, sign_tex, fr)
            # single 6:1 brand strip above door only for pitched shops (flat uses centered fascia sign)
            if (not is_flat) and sign_tex and portal_idx == 0 and y_dt + 0.80 <= top_lim + 0.20:
                sh = 0.40
                sy0 = min(y_dt + 0.34, top_lim - sh + 0.15)
                sw = min(w * 0.82, sh * 6.0)
                emit_quad(uc - sw * 0.5, uc + sw * 0.5, sy0, sy0 + sh, 0.085, sign_tex, fr)
                stats["signs"] = stats.get("signs", 0) + 1
            portal_idx += 1

        elif kind == "load":
            d_bay = max(0.55, depth - 0.06)
            h_sh = max(2.20, min(2.60, top_lim - y_floor - 0.62))
            y_top = y_floor + h_sh
            # recessed concrete apron hugging the facade (dock ramp, within validated clear rect)
            emit_horiz(u0 - 0.07, u1 + 0.07, 0.04, d_bay - 0.04, y_floor + 0.10, "ConcretePadDE", fr)
            emit_quad(u0 - 0.07, u1 + 0.07, y_floor - 0.22, y_floor + 0.10, d_bay - 0.04, "plinth_dark_de", fr)
            # steel jambs + lintel inside opening width
            for (ja, jb) in ((u0, u0 + 0.15), (u1 - 0.15, u1)):
                emit_quad(ja, jb, y_floor + 0.06, y_top + 0.34, 0.085 + dp, "GalvSteelDE", fr)
            emit_quad(u0, u1, y_top, y_top + 0.34, 0.085 + dp, "GalvSteelDE", fr)
            # roll-up steel shutter (ribbed GarageDoorSteelDE) proud of shopfront band
            emit_quad(u0 + 0.04, u1 - 0.04, y_floor + 0.12, y_top, 0.100 + dp, "GarageDoorSteelDE", fr,
                      uv=[(0.0, 0.0), (max(0.6, w / 2.6), 0.0), (max(0.6, w / 2.6), 1.0), (0.0, 1.0)])
            # shutter bottom rubber seal + header roller hood
            emit_quad(u0 + 0.03, u1 - 0.03, y_floor + 0.04, y_floor + 0.13, 0.115 + dp, "FurnDE_RubberBlack", fr)
            emit_box(u0, u1, 0.04, 0.27, y_top + 0.06, y_top + 0.38, "GalvSteelDE", fr)
            # yellow warning header strip
            emit_quad(u0 + 0.05, u1 - 0.05, y_top + 0.07, y_top + 0.24, 0.278, "AwningOchreDE", fr)
            # dock rubber bumpers at both sides
            for (bu0, bu1) in ((u0 + 0.06, u0 + 0.24), (u1 - 0.24, u1 - 0.06)):
                emit_box(bu0, bu1, 0.10, 0.24, y_floor + 0.12, y_floor + 0.72, "FurnDE_RubberBlack", fr)
            # two protective steel bollards at apron corners (within validated rect)
            p0, ux, uz, nx, nz = fr["p0"], fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            for bu in (u0 + 0.18, u1 - 0.18):
                gx = p0[0] + ux * bu + nx * (d_bay - 0.18)
                gz = p0[1] + uz * bu + nz * (d_bay - 0.18)
                gyy = sc.ground_y(gx, gz)
                _emit_oriented_cylinder(sc, gx, gz, ux, uz, gyy - 0.26, gyy + 0.86, 0.085, "FurnDE_AnthraciteSteel", segs=6)

        else:  # pitched small-shop glazing display band (Cycle 6: recessed dark shadow reveal behind glass)
            y_g0 = y_floor + 0.46
            h_g = max(1.35, min(2.16, top_lim - y_g0 - 0.34))
            y_g1 = y_g0 + h_g
            emit_quad(u0, u1, y_g0 - 0.10, y_g1 + 0.10, 0.045, "DarkMetalFrameDE", fr)
            emit_quad(u0, u1, y_floor, y_g0 - 0.08, 0.075, "plinth_dark_de", fr)
            emit_quad(u0, u1, y_g0 - 0.13, y_g0 - 0.04, 0.145, "DarkMetalFrameDE", fr)
            emit_quad(u0, u1, y_g1 + 0.02, y_g1 + 0.22, 0.140, "DarkMetalFrameDE", fr)
            emit_horiz(u0, u1, 0.04, 0.165, y_g1 + 0.22, "DarkMetalFrameDE", fr)
            n_m = max(2, int(round(w / 1.65)))
            mw = 0.095
            pw = (w - (n_m - 1) * mw) / n_m
            for k in range(n_m):
                ga = u0 + k * (pw + mw)
                gb = ga + pw
                # Cycle 6: dark recessed reveal strip behind & around each glass pane for depth
                emit_quad(ga - 0.035, gb + 0.035, y_g0 - 0.06, y_g1 + 0.06, 0.050, "plinth_dark_de", fr)
                emit_quad(ga, gb, y_g0, y_g1, 0.078, "THA7WindowAtlasDE", fr, uv=(0.06, 0.06, 0.46, 0.92))
                if k > 0:
                    mu = ga - mw * 0.5
                    emit_quad(mu - mw * 0.5, mu + mw * 0.5, y_g0 - 0.04, y_g1 + 0.04, 0.132, "DarkMetalFrameDE", fr)
            for uu in (u0, u1 - 0.11):
                emit_quad(uu, uu + 0.11, y_g0 - 0.09, y_g1 + 0.11, 0.132, "DarkMetalFrameDE", fr)
            emit_quad(u0 - 0.07, u1 + 0.07, y_g0 - 0.18, y_g0 - 0.07, 0.165, "ConcreteLightDE", fr)
            if w >= 4.8:
                ty = y_g1 - 0.42
                emit_quad(u0, u1, ty - 0.045, ty + 0.045, 0.122, "DarkMetalFrameDE", fr)
        stats["c4_storefront_items"] = stats.get("c4_storefront_items", 0) + 1

    # ---------------- pitched small shops: one compact fascia brand sign on longest storefront edge ----
    _has_portal = any(it[0] == "portal" for it in items)
    if (not is_flat) and sign_tex and not _has_portal:
        dom_edge = None
        best = -1.0
        for it in items:
            ei = int(it[1])
            Ld = fr_L(fp, ei)
            if Ld > best:
                best = Ld
                dom_edge = ei
        if dom_edge is not None:
            fr = frame_for(dom_edge)
            y0 = min(eave_y - 0.92, plinth_top + floor_h - 0.18)
            w_s = min(8.2, max(3.4, fr["L"] * 0.50))
            h_s = w_s / 6.0
            if y0 + h_s > eave_y - 0.10:
                h_s = max(0.34, eave_y - 0.10 - y0)
                w_s = min(w_s, h_s * 6.0)
            p0, ux, uz, nx, nz = fr["p0"], fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            ucs = fr["L"] * 0.5
            # Cycle 6: dark backing + white frame for pitched-shop fascia sign
            bp = 0.11
            emit_quad(ucs - w_s * 0.5 - bp, ucs + w_s * 0.5 + bp, y0 - bp, y0 + h_s + bp, 0.085, "plinth_dark_de", fr)
            fw_ = 0.055
            for (fa, fb, ya, yb) in ((ucs - w_s * 0.5 - bp, ucs + w_s * 0.5 + bp, y0 + h_s + bp - fw_, y0 + h_s + bp),
                                     (ucs - w_s * 0.5 - bp, ucs + w_s * 0.5 + bp, y0 - bp, y0 - bp + fw_)):
                emit_quad(fa, fb, ya, yb, 0.095, "WhiteAccentDE", fr)
            pts = [(p0[0] + ux * (ucs - w_s * 0.5) + nx * 0.105, y0, p0[1] + uz * (ucs - w_s * 0.5) + nz * 0.105),
                   (p0[0] + ux * (ucs + w_s * 0.5) + nx * 0.105, y0, p0[1] + uz * (ucs + w_s * 0.5) + nz * 0.105),
                   (p0[0] + ux * (ucs + w_s * 0.5) + nx * 0.105, y0 + h_s, p0[1] + uz * (ucs + w_s * 0.5) + nz * 0.105),
                   (p0[0] + ux * (ucs - w_s * 0.5) + nx * 0.105, y0 + h_s, p0[1] + uz * (ucs - w_s * 0.5) + nz * 0.105)]
            _emit_quad_out_hint(sc, pts, sign_tex, (nx, nz), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            stats["signs"] = stats.get("signs", 0) + 1


def fr_L(fp, ei):
    n = len(fp)
    a, b = fp[ei], fp[(ei + 1) % n]
    return math.hypot(b[0] - a[0], b[1] - a[1])


# ---------------------------------------------------------------------------
# Cycle 4: hero residential houses (covered entrance porches, balconies w/ railings)
# ---------------------------------------------------------------------------

def _emit_hero_house_extras(sc, box_id, rec, stats):
    """Deep entrance porch + balcony with railings on hero bus-stop-corridor houses.
    Cycle 7: adds decorative gable bargeboard / soffit beam + attic vent trim on gable hero houses."""
    entry = None
    for gtid, v in HERO_HOUSES.items():
        if v[0] == box_id:
            entry = v
            break
    if entry is None:
        return
    fp = rec["fp"]
    n = len(fp)
    plinth_top = rec.get("plinth_top", rec["gmax"] + 0.71)
    floor_h = rec["floor_h"]
    roof_mat = rec.get("roof_mat", "roof_slate_de")
    wall_mat = rec.get("wall", "plaster_cream_de")
    base_top = rec.get("base_top", rec["gmax"] + 0.16)
    mb = sc.mat_bank
    # Cycle 7: gable bargeboard trim on gable hero houses (probed via rec roof & edges)
    if str(rec.get("roof", "")) in ("gable", "cross_gable") and n >= 4:
        try:
            obb, _met = kbk.oriented_rect_from_poly(fp)
            obb_ccw = _ensure_ccw(obb)
            elens = [math.hypot(obb_ccw[(i + 1) % 4][0] - obb_ccw[i][0], obb_ccw[(i + 1) % 4][1] - obb_ccw[i][1]) for i in range(4)]
            best_i = max(range(4), key=lambda i: elens[i])
            for si in ((best_i + 1) % 4, (best_i + 3) % 4):
                a0 = obb_ccw[si]
                a1 = obb_ccw[(si + 1) % 4]
                mx, mz = (a0[0] + a1[0]) * 0.5, (a0[1] + a1[1]) * 0.5
                dx, dz = a1[0] - a0[0], a1[1] - a0[1]
                Ls = math.hypot(dx, dz)
                if Ls < 6.0:
                    continue
                uxs, uzs = dx / Ls, dz / Ls
                nxs, nzs = -uzs, uxs
                if _pt_in_poly_early((mx + nxs * 0.6, mz + nzs * 0.6), fp):
                    nxs, nzs = -nxs, -nzs
                # gable edge line at eave level: sloped bargeboard from eave corners to gable peak (rise*0.9)
                rise = float(rec.get("rise") or (float(rec["eave_y"]) - float(rec["gmax"])) * 0.5)
                y_e = float(rec["eave_y"]) + 0.06
                y_pk = y_e + min(rise * 0.75, 3.0)
                hw = Ls * 0.5
                # 2 sloped bargeboard beams (left/right) as thin oriented boxes tilted — approximate with thin sloped quads
                for sgn in (-1.0, 1.0):
                    bx0 = mx + uxs * (hw * sgn) + nxs * 0.08
                    bz0 = mz + uzs * (hw * sgn) + nzs * 0.08
                    bx1 = mx + nxs * 0.08
                    bz1 = mz + nzs * 0.08
                    p_l = (bx0, y_e, bz0)
                    p_r = (bx1, y_pk, bz1)
                    # vertical fascia quad following the slope
                    q = [p_l, p_r, (p_r[0], p_r[1] + 0.18, p_r[2]), (p_l[0], p_l[1] + 0.18, p_l[2])]
                    _emit_quad_out_hint(sc, q, "TimberFenceDE", (nxs, nzs))
                    # underside soffit strip
                    q2 = [(p_l[0], p_l[1] - 0.18, p_l[2]), (p_r[0], p_r[1] - 0.18, p_r[2]), p_r, p_l]
                    _emit_quad_out_hint(sc, q2, "TimberFenceDE", (0.0, -1.0))
                # small gable attic vent louver louvered slats under peak (3 slats)
                for sl in range(3):
                    yy = y_e + (y_pk - y_e) * (0.30 + 0.16 * sl)
                    ww_ = max(0.32, (y_pk - yy) / max(0.5, (y_pk - y_e)) * 0.9)
                    qv = [(mx + uxs * ww_ + nxs * 0.09, yy, mz + uzs * ww_ + nzs * 0.09),
                          (mx - uxs * ww_ + nxs * 0.09, yy, mz - uzs * ww_ + nzs * 0.09),
                          (mx - uxs * ww_ + nxs * 0.09, yy + 0.09, mz - uzs * ww_ + nzs * 0.09),
                          (mx + uxs * ww_ + nxs * 0.09, yy + 0.09, mz + uzs * ww_ + nzs * 0.09)]
                    _emit_quad_out_hint(sc, qv, "plinth_dark_de", (nxs, nzs))
            stats["c7_gable_trims"] = stats.get("c7_gable_trims", 0) + 1
        except Exception as _e:
            print("[warn] c7 gable trim:", _e)
    # Cycle 10: hip / half-hip hero houses get a projecting dark eave cornice + soffit strip
    if str(rec.get("roof", "")) in ("hip", "half_hip") and n >= 4:
        try:
            eave_y = float(rec["eave_y"])
            cx_ = sum(p[0] for p in fp) / float(n)
            cz_ = sum(p[1] for p in fp) / float(n)
            for i in range(n):
                a, b = fp[i], fp[(i + 1) % n]
                Ls = math.hypot(b[0] - a[0], b[1] - a[1])
                if Ls < 3.0:
                    continue
                frc = _face_frame(a, b)
                uxs, uzs, nxs, nzs = frc["ux"], frc["uz"], frc["nx"], frc["nz"]
                mx, mz = (a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5
                if (mx - cx_) * nxs + (mz - cz_) * nzs < 0.0:
                    nxs, nzs = -nxs, -nzs
                    uxs, uzs = -uxs, -uzs
                    a, b = b, a
                p0 = a
                for (y0_, y1_, dep, mat) in ((eave_y - 0.16, eave_y + 0.04, 0.16, "TimberFenceDE"),
                                             (eave_y + 0.04, eave_y + 0.12, 0.22, "plinth_dark_de")):
                    q = [(p0[0] + nxs * dep, y0_, p0[1] + nzs * dep),
                         (p0[0] + uxs * Ls + nxs * dep, y0_, p0[1] + uzs * Ls + nzs * dep),
                         (p0[0] + uxs * Ls + nxs * dep, y1_, p0[1] + uzs * Ls + nzs * dep),
                         (p0[0] + nxs * dep, y1_, p0[1] + nzs * dep)]
                    _emit_quad_out_hint(sc, q, mat, (nxs, nzs))
                    # soffit underside
                    qs = [(p0[0], y0_, p0[1]), (p0[0] + uxs * Ls, y0_, p0[1] + uzs * Ls),
                          (p0[0] + uxs * Ls + nxs * dep, y0_, p0[1] + uzs * Ls + nzs * dep),
                          (p0[0] + nxs * dep, y0_, p0[1] + nzs * dep)]
                    _emit_quad_down(sc, qs, "TimberFenceDE")
            stats["c10_hip_trim"] = stats.get("c10_hip_trim", 0) + 1
        except Exception as _e:
            print("[warn] c10 hip trim:", _e)

    for (ei, uc, w, d) in entry[1]:
        if ei >= n:
            continue
        fr = _sf_frame(fp, ei)
        p0, ux, uz, nx, nz = fr["p0"], fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        u0, u1 = uc - w * 0.5, uc + w * 0.5

        def P(u, dd, y=None):
            if y is None:
                return (p0[0] + ux * u + nx * dd, p0[1] + uz * u + nz * dd)
            return (p0[0] + ux * u + nx * dd, y, p0[1] + uz * u + nz * dd)

        # ground under porch footprint
        gys = [sc.ground_y(*P(uu, dd)[:2]) for uu in (u0, uc, u1) for dd in (0.25, d * 0.55, d - 0.05)]
        gmin_p, gmax_p = min(gys), max(gys)
        y_floor = max(base_top + 0.06, gmax_p + 0.26)
        y_roof = y_floor + 2.62

        def q_out(pts, mat, out=None, uv=None):
            _emit_quad_out_hint(sc, pts, mat, out or (nx, nz), uvs=uv)

        def h_up(pts, y, mat):
            _emit_quad_up(sc, [(p[0], y, p[1]) for p in pts], mat)

        def h_dn(pts, y, mat):
            _emit_quad_down(sc, [(p[0], y, p[1]) for p in pts], mat)

        # buried masonry porch plinth slab
        pw_u0, pw_u1 = u0 + 0.02, u1 - 0.02
        pd0, pd1 = 0.03, d - 0.32
        # top stone terrace
        h_up([P(pw_u0, pd0)[:2], P(pw_u1, pd0)[:2], P(pw_u1, pd1)[:2], P(pw_u0, pd1)[:2]], y_floor, "ConcreteLightDE")
        # side skirts (front + both sides) down to buried
        q_out([P(pw_u0, pd1, gmin_p - 0.35), P(pw_u1, pd1, gmin_p - 0.35), P(pw_u1, pd1, y_floor), P(pw_u0, pd1, y_floor)],
              "plinth_dark_de")
        for uu, sgn in ((pw_u0, -1.0), (pw_u1, 1.0)):
            pts = [P(uu, pd0, gmin_p - 0.35), P(uu, pd1, gmin_p - 0.35), P(uu, pd1, y_floor), P(uu, pd0, y_floor)]
            q_out(pts, "plinth_dark_de", (ux * sgn, uz * sgn))
        # front skirt wall face upper part under terrace
        # 2 concrete steps down to yard (within validated depth d+0.50)
        _st_a = pd1 - 0.02
        _st_b = min(d + 0.20, d + 0.02)
        _st_c = _st_b - 0.02
        _st_d = min(d + 0.44, d + 0.46)
        for si, (sy, sd0, sd1) in enumerate(((y_floor - 0.14, _st_a, _st_b),
                                             (y_floor - 0.28, _st_c, _st_d))):
            su0, su1 = uc - 0.95, uc + 0.95
            h_up([P(su0, sd0)[:2], P(su1, sd0)[:2], P(su1, sd1)[:2], P(su0, sd1)[:2]], sy, "ConcreteLightDE")
            q_out([P(su0, sd1, gmin_p - 0.30), P(su1, sd1, gmin_p - 0.30), P(su1, sd1, sy), P(su0, sd1, sy)],
                  "ConcreteLightDE")
            for uu, sgn in ((su0, -1.0), (su1, 1.0)):
                pts = [P(uu, sd0, gmin_p - 0.30), P(uu, sd1, gmin_p - 0.30), P(uu, sd1, sy), P(uu, sd0, sy)]
                q_out(pts, "ConcreteLightDE", (ux * sgn, uz * sgn))

        # 2 porch columns (square plastered) at outer corners
        col_d = d - 0.44
        for cu in (u0 + 0.24, u1 - 0.24):
            cgx, cgz = P(cu, col_d)[:2]
            cgy = sc.ground_y(cgx, cgz)
            _emit_oriented_box(sc, cgx, cgz, ux, uz, 0.19, 0.19, cgy - 0.30, y_roof - 0.05, "WhiteAccentDE")
            _emit_oriented_box(sc, cgx, cgz, ux, uz, 0.25, 0.25, y_floor, y_floor + 0.16, "ConcreteLightDE")
        # low side parapet walls between columns and house (0.80 m)
        for side_u, sgn in ((uc - w * 0.5 + 0.12, -1.0), (uc + w * 0.5 - 0.12, 1.0)):
            wx0, wz0 = P(side_u, 0.06)[:2]
            wx1, wz1 = P(side_u, col_d)[:2]
            # thin low wall box along depth
            mcx, mcz = (wx0 + wx1) * 0.5, (wz0 + wz1) * 0.5
            _emit_oriented_box(sc, mcx, mcz, nx, nz, col_d - 0.10, 0.12, y_floor - 0.02, y_floor + 0.78, wall_mat)
            _emit_oriented_box(sc, mcx, mcz, nx, nz, col_d - 0.06, 0.18, y_floor + 0.78, y_floor + 0.86, "plinth_dark_de")

        # little hipped porch roof with overhang (u ±(w/2+0.14), d .02..d+0.18)
        ov_u = w * 0.5 + 0.14
        rd0, rd1 = 0.02, min(d + 0.18, d + 0.20)
        y_eave = y_roof
        y_ridge = y_roof + 0.42
        e_fl = P(uc - ov_u, rd1, y_eave)
        e_fr = P(uc + ov_u, rd1, y_eave)
        e_bl = P(uc - ov_u, rd0, y_eave)
        e_br = P(uc + ov_u, rd0, y_eave)
        r_l = P(uc - w * 0.20, (rd0 + rd1) * 0.5, y_ridge)
        r_r = P(uc + w * 0.20, (rd0 + rd1) * 0.5, y_ridge)
        # 4 roof planes (front trapezoid, back trapezoid, 2 hip triangles)
        for tri, oh in (([e_fl, e_fr, r_r, r_l], (nx, nz)), ([e_br, e_bl, r_l, r_r], (-nx, -nz)),
                        ([e_bl, e_fl, r_l], (-ux, -uz)), ([e_fr, e_br, r_r], (ux, uz))):
            _emit_quad_or_tri_out(sc, tri, roof_mat, oh)
        # eave fascia + soffit
        for (pa, pb, oh) in ((e_bl, e_br, (-nx, -nz)), (e_fr, e_fl, (nx, nz))):
            q_out([(pa[0], pa[1] - 0.14, pa[2]), (pb[0], pb[1] - 0.14, pb[2]), pb, pa], "plinth_dark_de", oh)
        for (pa, pb, oh) in ((e_fl, e_bl, (-ux, -uz)), (e_br, e_fr, (ux, uz))):
            q_out([(pa[0], pa[1] - 0.14, pa[2]), (pb[0], pb[1] - 0.14, pb[2]), pb, pa], "plinth_dark_de", oh)
        h_dn([P(uc - ov_u, rd0)[:2], P(uc + ov_u, rd0)[:2], P(uc + ov_u, rd1)[:2], P(uc - ov_u, rd1)[:2]],
             y_eave - 0.14, "plinth_dark_de")

        # front entrance door (glass-paneled dark frame) at facade plane inside porch
        dw = 1.18
        dy0 = y_floor
        dy1 = min(y_floor + 2.12, y_eave - 0.20)
        emit_portal_door(sc, fr, uc, dw, dy0, dy1)

        # bronze wall lantern beside door
        lx, lz = P(uc - dw * 0.5 - 0.42, 0.10)[:2]
        _add_world_box(sc, lx - 0.07, lx + 0.07, dy0 + 1.75, dy0 + 2.02, lz - 0.07, lz + 0.07, "FurnDE_AnthraciteSteel", uv_scale=1.0)
        q_l = [P(uc - dw * 0.5 - 0.42 - 0.06, 0.16, dy0 + 1.78), P(uc - dw * 0.5 - 0.42 + 0.06, 0.16, dy0 + 1.78),
               P(uc - dw * 0.5 - 0.42 + 0.06, 0.16, dy0 + 1.99), P(uc - dw * 0.5 - 0.42 - 0.06, 0.16, dy0 + 1.99)]
        q_out(q_l, "FurnDE_WhiteReflective")
        stats["c4_hero_porches"] = stats.get("c4_hero_porches", 0) + 1

    for (ei, uc, w, d, fl) in entry[2]:
        if ei >= n:
            continue
        fr = _sf_frame(fp, ei)
        p0, ux, uz, nx, nz = fr["p0"], fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        u0, u1 = uc - w * 0.5, uc + w * 0.5
        y_top = plinth_top + fl * floor_h + 0.04
        y_bot = y_top - 0.16
        db = min(d, 1.15)

        def P(u, dd, y=None):
            if y is None:
                return (p0[0] + ux * u + nx * dd, p0[1] + uz * u + nz * dd)
            return (p0[0] + ux * u + nx * dd, y, p0[1] + uz * u + nz * dd)

        def q_out(pts, mat, out=None):
            _emit_quad_out_hint(sc, pts, mat, out or (nx, nz))

        # cantilever slab (top, underside, front edge, 2 side edges)
        _emit_quad_up(sc, [P(u0, 0.03, y_top), P(u1, 0.03, y_top), P(u1, db, y_top), P(u0, db, y_top)], "ConcreteLightDE")
        _emit_quad_down(sc, [P(u0, 0.03, y_bot), P(u1, 0.03, y_bot), P(u1, db, y_bot), P(u0, db, y_bot)], "plinth_dark_de")
        q_out([P(u0, db, y_bot), P(u1, db, y_bot), P(u1, db, y_top), P(u0, db, y_top)], "ConcreteLightDE")
        for uu, sgn in ((u0, -1.0), (u1, 1.0)):
            q_out([P(uu, 0.03, y_bot), P(uu, db, y_bot), P(uu, db, y_top), P(uu, 0.03, y_top)],
                  "ConcreteLightDE", (ux * sgn, uz * sgn))
        # 2 steel support brackets under slab
        for bu in (u0 + 0.25, u1 - 0.25):
            bx, bz = P(bu, db * 0.45)[:2]
            _emit_oriented_box(sc, bx, bz, ux, uz, 0.08, db * 0.72, y_bot - 0.24, y_bot, "GalvSteelDE")
        # railings: top rail + mid rail + vertical bars on front and 2 sides
        rail_h = 0.98
        yr = y_top + rail_h
        # front railing
        q_out([P(u0, db - 0.02, yr - 0.045), P(u1, db - 0.02, yr - 0.045), P(u1, db - 0.02, yr + 0.045), P(u0, db - 0.02, yr + 0.045)],
              "GalvSteelDE")
        q_out([P(u0, db - 0.02, y_top + 0.10), P(u1, db - 0.02, y_top + 0.10), P(u1, db - 0.02, y_top + 0.16), P(u0, db - 0.02, y_top + 0.16)],
              "GalvSteelDE")
        nb = max(5, int(round(w / 0.26)) + 1)
        for k in range(nb):
            bu = u0 + 0.06 + (w - 0.12) * k / float(max(1, nb - 1))
            q_out([P(bu - 0.016, db - 0.02, y_top + 0.12), P(bu + 0.016, db - 0.02, y_top + 0.12),
                   P(bu + 0.016, db - 0.02, yr), P(bu - 0.016, db - 0.02, yr)], "GalvSteelDE")
        # side railings (front-side rails + 4 bars each side, facing along u)
        for uu, sgn in ((u0, -1.0), (u1, 1.0)):
            so = (ux * sgn, uz * sgn)
            q_out([P(uu, 0.04, yr - 0.045), P(uu, db - 0.02, yr - 0.045), P(uu, db - 0.02, yr + 0.045), P(uu, 0.04, yr + 0.045)],
                  "GalvSteelDE", so)
            q_out([P(uu, 0.04, y_top + 0.10), P(uu, db - 0.02, y_top + 0.10), P(uu, db - 0.02, y_top + 0.16), P(uu, 0.04, y_top + 0.16)],
                  "GalvSteelDE", so)
            for k in range(4):
                bd = 0.14 + (db - 0.22) * k / 3.0
                q_out([P(uu, bd - 0.016, y_top + 0.12), P(uu, bd + 0.016, y_top + 0.12),
                       P(uu, bd + 0.016, yr), P(uu, bd - 0.016, yr)], "GalvSteelDE", so)
        # balcony access door (double-leaf glazed) on facade
        emit_portal_door(sc, fr, uc, 1.26, y_top, min(y_top + 2.14, y_top + floor_h - 0.30))
        stats["c4_hero_balconies"] = stats.get("c4_hero_balconies", 0) + 1


def _emit_quad_or_tri_out(sc, pts, mat, out):
    """Emit triangle (3 pts) or quad (4 pts) oriented outward along `out`."""
    if len(pts) == 3:
        tri = _emit_tri_out_hint(sc, pts, mat, out)
    else:
        _emit_quad_out_hint(sc, pts, mat, out)


def _emit_tri_out_hint(sc, w_pts, mat, out_hint, uvs=None):
    l_pts = [sc.to_local(*p) for p in w_pts]
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[2][0] - l_pts[0][0], l_pts[2][1] - l_pts[0][1], l_pts[2][2] - l_pts[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * out_hint[0] + cny * (-out_hint[1]) < 0.0:
        l_pts = [l_pts[0], l_pts[2], l_pts[1]]
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    sc.mesh.add_face(idxs, mat, uvs=uvs or [(0, 0), (1, 0), (0, 1)], smooth=False)


def emit_portal_door(sc, fr, uc, dw, y0, y1):
    """Glazed double entrance/balcony door with dark frame, mullion, transom & kick plates."""
    p0, ux, uz, nx, nz = fr["p0"], fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    if y1 <= y0 + 1.2:
        return
    u0, u1 = uc - dw * 0.5, uc + dw * 0.5

    def q(u0_, u1_, ya, yb, d, mat, uv=None):
        pts = [(p0[0] + ux * u0_ + nx * d, ya, p0[1] + uz * u0_ + nz * d),
               (p0[0] + ux * u1_ + nx * d, ya, p0[1] + uz * u1_ + nz * d),
               (p0[0] + ux * u1_ + nx * d, yb, p0[1] + uz * u1_ + nz * d),
               (p0[0] + ux * u0_ + nx * d, yb, p0[1] + uz * u0_ + nz * d)]
        _emit_quad_out_hint(sc, pts, mat, (nx, nz), uvs=uv)

    q(u0 - 0.09, u1 + 0.09, y0, y1 + 0.10, 0.095, "DarkMetalFrameDE")
    dm = uc
    q(u0 + 0.04, dm - 0.03, y0 + 0.12, y1 - 0.02, 0.115, "THA7WindowAtlasDE", uv=[(0.055, 0.06), (0.47, 0.06), (0.47, 0.94), (0.055, 0.94)])
    q(dm + 0.03, u1 - 0.04, y0 + 0.12, y1 - 0.02, 0.115, "THA7WindowAtlasDE", uv=[(0.055, 0.06), (0.47, 0.06), (0.47, 0.94), (0.055, 0.94)])
    q(dm - 0.03, dm + 0.03, y0, y1, 0.130, "DarkMetalFrameDE")
    q(u0 + 0.02, u1 - 0.02, y0, y0 + 0.14, 0.118, "GalvSteelDE")
    q(u0 - 0.07, u1 + 0.07, y1 - 0.06, y1 + 0.02, 0.125, "DarkMetalFrameDE")


def _emit_oriented_cylinder(sc, wx, wz, ux, uz, y0, y1, r, mat, segs=6):
    loc = sc.to_local(wx, y0, wz)
    sc.mesh.add_cylinder_world(loc[0], loc[1], y0 - sc.anchor_y, y1 - sc.anchor_y, r, mat, segs=segs, cap_top=True)


# ---------------------------------------------------------------------------
# Cycle 4: Schule Am Eichwaeldchen schoolyard playground
# ---------------------------------------------------------------------------

def _c4_school_playground(sc, bounds, stats):
    """Cycle 4 schoolyard: rubber play pad, climbing tower w/ slide, swing, flagpole, benches, bike rack."""
    def PF(cx, cz, yaw_deg):
        return _c4_frame(cx, cz, yaw_deg)

    # ---- play pad 10 x 5 at (10571,-5692.5) yaw 186
    cx, cz, yaw = 10571.0, -5692.5, 186.0
    ca, sa, P = PF(cx, cz, yaw)
    ux, uz = ca, sa
    hu, hv = 5.0, 2.5
    corners = [P(-hu, -hv), P(hu, -hv), P(hu, hv), P(-hu, hv)]
    gys = [sc.ground_y(x, z) for x, z in corners]
    ytop = max(gys) + 0.035
    _emit_horizontal_quad(sc, corners, ytop, "PlayPadRedDE", upward=True)
    ybot = min(gys) - 0.30
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        mx = (a[0] + b[0]) * 0.5 - cx
        mz = (a[1] + b[1]) * 0.5 - cz
        ml = math.hypot(mx, mz) or 1.0
        _emit_quad_out_hint(sc, [(a[0], ybot, a[1]), (b[0], ybot, b[1]), (b[0], ytop, b[1]), (a[0], ytop, a[1])],
                            "PlayPadRedDE", (mx / ml, mz / ml))
    stats["c4_playpad"] = True

    # ---- climbing tower with platform, blue pyramid roof, slide & climbing bars at (10578.5,-5693.5)
    tx, tz, tyaw = 10578.5, -5693.5, 186.0
    ca, sa, P = PF(tx, tz, tyaw)
    ux, uz = ca, sa
    tgy = min(sc.ground_y(*P(u, v)) for u in (-1.1, 0.0, 1.1) for v in (-1.1, 0.0, 1.1))
    # 4 timber posts
    for (pu, pv) in ((-1.05, -1.05), (1.05, -1.05), (1.05, 1.05), (-1.05, 1.05)):
        px, pz = P(pu, pv)
        _emit_oriented_box(sc, px, pz, ux, uz, 0.13, 0.13, tgy - 0.30, tgy + 2.42, "FurnDE_Timber")
    # platform deck
    px, pz = P(0.0, 0.0)
    _emit_oriented_box(sc, px, pz, ux, uz, 2.30, 2.30, tgy + 1.10, tgy + 1.20, "FurnDE_Timber")
    # platform railings (4 low rails)
    for (pu, pv, L_, W_, ori) in ((0.0, -1.08, 2.2, 0.07, 0), (0.0, 1.08, 2.2, 0.07, 0),
                                  (-1.08, 0.0, 0.07, 2.2, 1), (1.08, 0.0, 0.07, 2.2, 1)):
        px, pz = P(pu, pv)
        _emit_oriented_box(sc, px, pz, ux if ori == 0 else -uz, uz if ori == 0 else ux, L_, W_,
                           tgy + 1.78, tgy + 1.88, "GalvSteelDE")
    # pyramid tower roof
    apex = (tx, tgy + 3.08, tz)
    e = [_p3(P, -1.25, -1.25, tgy + 2.42), _p3(P, 1.25, -1.25, tgy + 2.42),
         _p3(P, 1.25, 1.25, tgy + 2.42), _p3(P, -1.25, 1.25, tgy + 2.42)]
    for i in range(4):
        pa, pb = e[i], e[(i + 1) % 4]
        mx = ((pa[0] + pb[0]) * 0.5) - tx
        mz = ((pa[2] + pb[2]) * 0.5) - tz
        ml = math.hypot(mx, mz) or 1.0
        _emit_tri_out_hint(sc, [pa, pb, apex], "AwningBlueDE", (mx / ml, mz / ml))
    # slide: sloped ramp from platform (+u side) down to pad
    s0a = _p3(P, 1.12, -0.42, tgy + 1.14)
    s0b = _p3(P, 1.12, 0.42, tgy + 1.14)
    s1a = _p3(P, 2.30, -0.40, tgy + 0.10)
    s1b = _p3(P, 2.30, 0.40, tgy + 0.10)
    _emit_quad_up(sc, [s0a, s0b, s1b, s1a], "GalvSteelDE")
    _emit_quad_out_hint(sc, [(s0a[0], s0a[1] - 0.07, s0a[2]), (s1a[0], s1a[1] - 0.07, s1a[2]), s1a, s0a],
                        "AwningRedDE", (-sa, -ca))
    _emit_quad_out_hint(sc, [(s0b[0], s0b[1] - 0.07, s0b[2]), (s1b[0], s1b[1] - 0.07, s1b[2]), s1b, s0b],
                        "AwningRedDE", (sa, ca))
    # climbing bars on -u side (3 horizontal galvanised rungs between posts)
    for k in range(3):
        rr_y = tgy + 0.52 + k * 0.38
        ra = P(-1.05, -0.78)
        rb = P(-1.05, 0.78)
        _emit_oriented_box(sc, (ra[0] + rb[0]) * 0.5, (ra[1] + rb[1]) * 0.5, -sa, ca, 0.07, 1.56, rr_y - 0.035, rr_y + 0.035, "GalvSteelDE")
    _c4_register_anchor(sc, tx, tz, "playground_climbing_tower", 2.6, 2.6, 3.1, tyaw, gy=tgy)

    # ---- swing 3.6 x 1.8 at (10565.5,-5694.5) yaw 186
    sx, sz, syaw = 10565.5, -5694.5, 186.0
    ca, sa, P = PF(sx, sz, syaw)
    ux, uz = ca, sa
    sgy = min(sc.ground_y(*P(u, v)) for u in (-1.7, 0.0, 1.7) for v in (-0.8, 0.0, 0.8))
    # two end frames: 4 splayed-seat posts + crossbars + top beam
    for au in (-1.45, 1.45):
        for sv_ in (-0.62, 0.62):
            px, pz = P(au, sv_)
            _emit_oriented_box(sc, px, pz, ux, uz, 0.085, 0.085, sgy - 0.30, sgy + 2.34, "GalvSteelDE")
        cx_, cz_ = P(au, 0.0)
        _emit_oriented_box(sc, cx_, cz_, -sa, ca, 0.075, 1.38, sgy + 2.16, sgy + 2.26, "GalvSteelDE")
    bx, bz = P(0.0, 0.0)
    _emit_oriented_box(sc, bx, bz, ux, uz, 3.20, 0.10, sgy + 2.24, sgy + 2.34, "GalvSteelDE")
    # 2 swing seats + 4 chains
    for su in (-0.70, 0.70):
        for sv_ in (-0.20, 0.20):
            cx_, cz_ = P(su, sv_)
            _emit_oriented_box(sc, cx_, cz_, ux, uz, 0.032, 0.032, sgy + 0.58, sgy + 2.26, "GalvSteelDE")
        px, pz = P(su, 0.0)
        _emit_oriented_box(sc, px, pz, ux, uz, 0.54, 0.18, sgy + 0.52, sgy + 0.58, "FurnDE_RubberBlack")
    _c4_register_anchor(sc, sx, sz, "playground_swing", 3.6, 1.8, 2.35, syaw, gy=sgy)

    # ---- flagpole at (10560.8,-5697.8)
    fx, fz = 10560.8, -5697.8
    fgy = sc.ground_y(fx, fz)
    loc = sc.to_local(fx, fgy, fz)
    zb, zg = fgy - 0.30 - sc.anchor_y, fgy - sc.anchor_y
    sc.mesh.add_cylinder_world(loc[0], loc[1], zb, zg + 0.34, 0.22, "ConcreteLightDE", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(loc[0], loc[1], zg + 0.30, zg + 7.60, 0.055, "GalvSteelDE", segs=6, cap_top=True)
    # finial sphere-like cap
    sc.mesh.add_cylinder_world(loc[0], loc[1], zg + 7.60, zg + 7.78, 0.09, "FurnDE_PostYellow", segs=6, cap_top=True)
    # flag flying to east (+X, slight wind) at y 6.1..7.1: red Hessian flag with white stripe
    fy0, fy1 = fgy + 6.15, fgy + 7.05
    fq = [(fx + 0.06, fy0, fz + 0.0), (fx + 1.56, fy0 - 0.10, fz + 0.22),
          (fx + 1.56, fy1 - 0.10, fz + 0.22), (fx + 0.06, fy1, fz + 0.0)]
    _emit_quad_out_hint(sc, fq, "AwningRedDE", (0.0, -1.0))
    _emit_quad_out_hint(sc, [fq[1], fq[0], fq[3], fq[2]], "AwningRedDE", (0.0, 1.0))
    wq = [(fx + 0.06, fy0 + 0.36, fz + 0.04), (fx + 1.56, fy0 + 0.28, fz + 0.26),
          (fx + 1.56, fy0 + 0.54, fz + 0.26), (fx + 0.06, fy0 + 0.62, fz + 0.04)]
    _emit_quad_out_hint(sc, wq, "WhiteAccentDE", (0.0, -1.0))
    _c4_register_anchor(sc, fx, fz, "flagpole", 0.45, 0.45, 7.6, 0.0, gy=fgy)

    # ---- 2 schoolyard benches
    _c4_bench(sc, 10575.0, -5688.5, yaw_deg=186.0, length=1.8)
    _c4_bench(sc, 10562.5, -5698.8, yaw_deg=186.0, length=1.8)

    # ---- new bike rack 2.5 x 1.1 at (10582,-5692) yaw 186 (3 U-hoops)
    bx, bz, byaw = 10582.0, -5692.0, 186.0
    ca, sa, P = PF(bx, bz, byaw)
    ux, uz = ca, sa
    bgy = min(sc.ground_y(*P(u, v)) for u in (-1.1, 0.0, 1.1) for v in (-0.4, 0.0, 0.4))
    for hu_rel in (-0.80, 0.0, 0.80):
        for hv_rel in (-0.42, 0.42):
            px, pz = P(hu_rel, hv_rel)
            loc = sc.to_local(px, bgy, pz)
            sc.mesh.add_cylinder_world(loc[0], loc[1], bgy - 0.26 - sc.anchor_y, bgy + 0.82 - sc.anchor_y,
                                       0.030, "GalvSteelDE", segs=6, cap_top=False)
        tx_, tz_ = P(hu_rel, 0.0)
        _emit_oriented_box(sc, tx_, tz_, ux, uz, 0.06, 0.90, bgy + 0.78, bgy + 0.85, "GalvSteelDE")
    _c4_register_anchor(sc, bx, bz, "bike_rack", 2.5, 1.1, 0.9, byaw, gy=bgy)
    stats["c4_schoolyard"] = True


def _c5_kerbed_island(sc, bounds, stats, cx, cz, yaw_deg, length=5.4, width=2.1):
    """Cycle 5 kerbed planted island for commercial hall forecourts (~120 verts, fully grounded)."""
    a = math.radians(yaw_deg)
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux
    hl, hw = length * 0.5, width * 0.5

    def P(u, v):
        return (cx + ux * u + vx * v, cz + uz * u + vz * v)

    gs = [sc.ground_y(*P(u, v)) for u in (-hl, 0, hl) for v in (-hw, 0, hw)]
    if max(gs) - min(gs) > 0.40:
        return False
    for su in (-1.0, -0.5, 0.0, 0.5, 1.0):
        for sv in (-1.0, 0.0, 1.0):
            qx, qz = P(hl * su, hw * sv)
            if not (bounds[0] + 2.0 < qx < bounds[1] - 2.0 and bounds[2] + 2.0 < qz < bounds[3] - 2.0):
                return False
            if sc.is_asphalt(qx, qz):
                return False
            if _pt_in_any_fp(qx, qz, stats.get("bld_fps") or [], pad=0.25):
                return False
    gmin, gmax = min(gs), max(gs)
    top_y = gmax + 0.14
    bot_y = gmin - 0.45
    ku, kv = max(0.25, hl - 0.18), max(0.25, hw - 0.18)
    outer = [P(-hl, -hw), P(hl, -hw), P(hl, hw), P(-hl, hw)]
    inner = [P(-ku, -kv), P(ku, -kv), P(ku, kv), P(-ku, kv)]
    for k in range(4):
        o0, o1 = outer[k], outer[(k + 1) % 4]
        i0, i1 = inner[k], inner[(k + 1) % 4]
        mx, mz = (o0[0] + o1[0]) * 0.5 - cx, (o0[1] + o1[1]) * 0.5 - cz
        ml = math.hypot(mx, mz) or 1.0
        _emit_quad_out_hint(sc, [(o0[0], bot_y, o0[1]), (o1[0], bot_y, o1[1]),
                                 (o1[0], top_y, o1[1]), (o0[0], top_y, o0[1])],
                            "KerbConcreteDE", (mx / ml, mz / ml))
        _emit_quad_up(sc, [(o0[0], top_y, o0[1]), (o1[0], top_y, o1[1]),
                           (i1[0], top_y, i1[1]), (i0[0], top_y, i0[1])], "KerbConcreteDE")
        # inner soil wall (buried look inside)
        _emit_quad_out_hint(sc, [(i0[0], top_y - 0.10, i0[1]), (i1[0], top_y - 0.10, i1[1]),
                                 (i1[0], top_y, i1[1]), (i0[0], top_y, i0[1])],
                            "FurnDE_Soil", (-mx / ml, -mz / ml))
    _emit_quad_up(sc, [(inner[0][0], top_y - 0.05, inner[0][1]), (inner[1][0], top_y - 0.05, inner[1][1]),
                       (inner[2][0], top_y - 0.05, inner[2][1]), (inner[3][0], top_y - 0.05, inner[3][1])], "FurnDE_Soil")
    for k, (fu, fv, sc_c, hs) in enumerate(((-0.30, 0.0, 0.55, 0.62), (0.26, 0.08, 0.50, 0.56))):
        fx, fz = P(fu * length, fv * width)
        for j in range(2):
            ang = (17 + k * 53 + j * 90) * math.pi / 180.0
            uvec = (math.cos(ang), math.sin(ang), 0.0)
            ctr = sc.to_local(fx, top_y + hs * 0.92, fz)
            sc.add_foliage_card(ctr, uvec, (0.0, 0.0, 1.0), sc_c, hs * 0.52, mat_name="FurnDE_PlanterShrub")
    _c4_register_anchor(sc, cx, cz, "kerbed_planted_island", length, width, 0.95, yaw_deg, gy=gmin)
    stats["c5_islands"] = stats.get("c5_islands", 0) + 1
    return True


def _c5_trolley_corral(sc, bounds, stats, cx, cz, yaw_deg, length=3.6, width=1.15):
    """Cycle 5 steel shopping-trolley corral on concrete pad (~180 verts, grounded)."""
    a = math.radians(yaw_deg)
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux
    hl, hw = length * 0.5, width * 0.5

    def P(u, v):
        return (cx + ux * u + vx * v, cz + uz * u + vz * v)

    gs = [sc.ground_y(*P(u, v)) for u in (-hl, 0, hl) for v in (-hw, 0, hw)]
    if max(gs) - min(gs) > 0.35:
        return False
    for su in (-1.0, -0.5, 0.0, 0.5, 1.0):
        for sv in (-1.0, 0.0, 1.0):
            qx, qz = P(hl * su, hw * sv)
            if not (bounds[0] + 2.0 < qx < bounds[1] - 2.0 and bounds[2] + 2.0 < qz < bounds[3] - 2.0):
                return False
            if sc.is_asphalt(qx, qz):
                return False
            if _pt_in_any_fp(qx, qz, stats.get("bld_fps") or [], pad=0.25):
                return False
    gmin, gmax = min(gs), max(gs)
    y_pad = gmax + 0.035
    pad = [P(-hl - 0.08, -hw - 0.08), P(hl + 0.08, -hw - 0.08), P(hl + 0.08, hw + 0.08), P(-hl - 0.08, hw + 0.08)]
    _emit_horizontal_quad(sc, pad, y_pad, "ConcretePadDE", upward=True)
    # skirt so pad edge is grounded
    for k in range(4):
        q0, q1 = pad[k], pad[(k + 1) % 4]
        mx, mz = (q0[0] + q1[0]) * 0.5 - cx, (q0[1] + q1[1]) * 0.5 - cz
        ml = math.hypot(mx, mz) or 1.0
        _emit_quad_out_hint(sc, [(q0[0], gmin - 0.28, q0[1]), (q1[0], gmin - 0.28, q1[1]),
                                 (q1[0], y_pad, q1[1]), (q0[0], y_pad, q0[1])],
                            "ConcretePadDE", (mx / ml, mz / ml))
    y0 = gmin - 0.25
    h_top = gmax + 0.98
    # 4 corner/end uprights + back corners
    for (pu, pv) in ((-hl, -hw), (hl, -hw), (-hl, hw), (hl, hw)):
        px, pz = P(pu, pv)
        _emit_oriented_box(sc, px, pz, ux, uz, 0.07, 0.07, y0, h_top, "GalvSteelDE")
    # 3 horizontal rails at back (v=-hw) + 1 at front top + 2 end rails
    for y_r in (gmax + 0.34, gmax + 0.66, gmax + 0.96):
        bx, bz = P(0.0, -hw)
        _emit_oriented_box(sc, bx, bz, ux, uz, length, 0.055, y_r - 0.03, y_r + 0.03, "GalvSteelDE")
    bx, bz = P(0.0, hw)
    _emit_oriented_box(sc, bx, bz, ux, uz, length, 0.055, h_top - 0.09, h_top - 0.03, "GalvSteelDE")
    for pu in (-hl, hl):
        for v0_, v1_ in ((-hw, hw),):
            mx_, mz_ = P(pu, 0.0)
            _emit_oriented_box(sc, mx_, mz_, vx, vz, width, 0.055, gmax + 0.63, gmax + 0.69, "GalvSteelDE")
    # header plate
    hx, hz = P(0.0, -hw)
    _emit_oriented_box(sc, hx, hz, ux, uz, min(1.8, length * 0.52), 0.05, gmax + 1.02, gmax + 1.30, "WhiteAccentDE")
    _c4_register_anchor(sc, cx, cz, "trolley_corral", length + 0.2, width + 0.2, 1.35, yaw_deg, gy=gmin)
    stats["c5_corrals"] = stats.get("c5_corrals", 0) + 1
    return True


def _c5_place_forecourt(sc, bounds, stats, block_key):
    """Cycle 5: kerbed planted islands, trolley corrals, planter pots + StVO signs on hall forecourts."""
    for d in C5_FORECOURT.get(block_key, []):
        rec = (stats.get("box_recs") or {}).get(d["box"])
        if rec is None:
            continue
        fp = rec["fp"]
        if int(d["ei"]) >= len(fp):
            continue
        fr = _sf_frame(fp, int(d["ei"]))
        cx = fr["p0"][0] + fr["ux"] * float(d["uc"]) + fr["nx"] * float(d["d"])
        cz = fr["p0"][1] + fr["uz"] * float(d["uc"]) + fr["nz"] * float(d["d"])
        edge_yaw = math.degrees(math.atan2(fr["uz"], fr["ux"])) + float(d.get("yaw", 0.0))
        kind = d["kind"]
        if kind == "island":
            _c5_kerbed_island(sc, bounds, stats, cx, cz, edge_yaw, length=float(d.get("length", 5.4)), width=float(d.get("width", 2.1)))
        elif kind == "corral":
            _c5_trolley_corral(sc, bounds, stats, cx, cz, edge_yaw)
        elif kind == "pots":
            for off, sd in ((-1.5, 3), (1.6, 7)):
                px, pz = cx + fr["ux"] * off, cz + fr["uz"] * off
                if _is_ok(sc, px, pz, bounds, pad=3.0) and not _pt_in_any_fp(px, pz, stats.get("bld_fps") or [], pad=0.8):
                    _c4_planter(sc, px, pz, seed=sd + int(abs(px)) % 17)
                    stats["c5_forecourt_pots"] = stats.get("c5_forecourt_pots", 0) + 1
        elif kind == "stvo":
            _add_stvo_sign_clean(sc, (cx, cz), yaw=math.atan2(-fr["nz"], fr["nx"]), code=d.get("code", "Z274-30"), height=2.2)


def _c5_emit_lancet(sc, fr, uc, y_sill, y_spring, w_l, y_apex, mat_glass="THA7WindowAtlasDE", mat_stone="SandstoneBuffDE"):
    """Gothic pointed-arch lancet window with stone jambs, pointed arch surround and sill."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    hw = w_l * 0.5
    h_arch = max(0.4, y_apex - y_spring)

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    pts_uy = [(-hw, y_sill), (hw, y_sill), (hw, y_spring), (hw * 0.58, y_spring + h_arch * 0.64),
              (0.0, y_apex), (-hw * 0.58, y_spring + h_arch * 0.64), (-hw, y_spring)]
    cu = 0.0
    cyc = 0.5 * (y_sill + y_apex)
    cw = sc.to_local(*P(cu, cyc, 0.055))

    def uvfor(u, y):
        fx_ = max(0.0, min(1.0, (u / (w_l * 1.5)) + 0.5))
        fy_ = max(0.0, min(1.0, (y - y_sill) / max(0.5, (y_apex - y_sill))))
        return (0.07 + 0.38 * fx_, 0.07 + 0.86 * fy_)

    for k in range(len(pts_uy)):
        ua, ya = pts_uy[k]
        ub, yb = pts_uy[(k + 1) % len(pts_uy)]
        pa = sc.to_local(*P(ua, ya, 0.055))
        pb = sc.to_local(*P(ub, yb, 0.055))
        idxs = [sc.mesh.add_vert(*p) for p in (cw, pa, pb)]
        sc.mesh.add_face(idxs, mat_glass, uvs=[uvfor(cu, cyc), uvfor(ua, ya), uvfor(ub, yb)], smooth=False)

    def strip(u0, u1, y0, y1, d=0.115):
        _emit_quad_out_hint(sc, [P(u0, y0, d), P(u1, y0, d), P(u1, y1, d), P(u0, y1, d)], mat_stone, (nx, nz))

    sw = 0.24
    strip(-hw - sw, -hw, y_sill - 0.10, y_spring + 0.06)
    strip(hw, hw + sw, y_sill - 0.10, y_spring + 0.06)
    # pointed arch surround (2 sloped quads)
    _emit_quad_out_hint(sc, [P(hw, y_spring, 0.12), P(hw + sw, y_spring + 0.14, 0.12),
                             P(0.0, y_apex + 0.30, 0.12), P(0.0, y_apex, 0.12)], mat_stone, (nx, nz))
    _emit_quad_out_hint(sc, [P(-hw - sw, y_spring + 0.14, 0.12), P(-hw, y_spring, 0.12),
                             P(0.0, y_apex, 0.12), P(0.0, y_apex + 0.30, 0.12)], mat_stone, (nx, nz))
    # projecting sill
    strip(-hw - sw - 0.05, hw + sw + 0.05, y_sill - 0.24, y_sill - 0.08, d=0.17)


def _c5_emit_rose_window(sc, cx, cz, ux, uz, nx, nz, yc, R=1.35, segs=12):
    """Gothic rose-window stone trim: dark glass disc, radial stone spokes, stone annulus & hub."""
    def P(r, ang, d):
        return (cx + ux * (math.cos(ang) * r) + nx * d, yc + math.sin(ang) * r, cz + uz * (math.cos(ang) * r) + nz * d)

    # recessed dark glass disc
    ring_pts = [(math.cos(math.tau * k / segs) * R * 0.86, math.sin(math.tau * k / segs) * R * 0.86) for k in range(segs)]
    _emit_polygon_fan_out(sc, cx, yc, cz, ux, uz, nx, nz, 0.045, ring_pts, "THA7WindowAtlasDE")
    # stone annulus
    for k in range(segs):
        a0 = math.tau * k / segs
        a1 = math.tau * (k + 1) / segs
        _emit_quad_out_hint(sc, [P(R * 0.86, a0, 0.125), P(R * 0.86, a1, 0.125),
                                 P(R, a1, 0.125), P(R, a0, 0.125)], "SandstoneBuffDE", (nx, nz))
    # 8 radial stone spokes (perpendicular offset in facade plane = (-sa, ca))
    for k in range(8):
        ang = math.tau * k / 8.0 + math.pi / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        pu, pv = -sa * 0.085, ca * 0.085
        pts = [(cx + ux * (ca * 0.20 + pu) + nx * 0.135, yc + sa * 0.20 + pv, cz + uz * (ca * 0.20 + pu) + nz * 0.135),
               (cx + ux * (ca * R * 0.86 + pu) + nx * 0.135, yc + sa * R * 0.86 + pv, cz + uz * (ca * R * 0.86 + pu) + nz * 0.135),
               (cx + ux * (ca * R * 0.86 - pu) + nx * 0.135, yc + sa * R * 0.86 - pv, cz + uz * (ca * R * 0.86 - pu) + nz * 0.135),
               (cx + ux * (ca * 0.20 - pu) + nx * 0.135, yc + sa * 0.20 - pv, cz + uz * (ca * 0.20 - pu) + nz * 0.135)]
        _emit_quad_out_hint(sc, pts, "SandstoneBuffDE", (nx, nz))
    # stone hub
    hub_pts = [(math.cos(math.tau * k / 8) * 0.25, math.sin(math.tau * k / 8) * 0.25) for k in range(8)]
    _emit_polygon_fan_out(sc, cx, yc, cz, ux, uz, nx, nz, 0.145, hub_pts, "SandstoneBuffDE")


def _c5_jakobuskirche_nave(sc, stats, block_key):
    """Cycle 5: Gothic nave upgrades for Jakobuskirche on s3 - stepped buttresses along side walls,
    pointed-arch lancet windows, gable rose-window trim and a sandstone west portal."""
    rec = None
    for nm_, r_ in (stats.get("named_info") or {}).items():
        if "jakobus" in nm_:
            rec = r_
            break
    if rec is None:
        return
    fp = rec["fp"]
    n = len(fp)
    if n < 4:
        return
    eave_y = float(rec["eave_y"])
    plinth_top = float(rec.get("plinth_top", rec.get("base_top", rec.get("gmax", eave_y - 8.0)) + 0.55))
    gmax = float(rec.get("gmax", plinth_top))
    # 1) Stepped buttresses + Gothic pointed lancets along the long walls
    frames = [_sf_frame(fp, i) for i in range(n)]
    bay_specs = []
    for ei in range(n):
        fr = frames[ei]
        L = fr["L"]
        if L < 7.5:
            continue
        nb = max(2, int(round(L / 4.5)))
        # skip tiny end-flanks of e6 (east/west) if too near tower
        bay_specs.append((ei, fr, nb))
        for kb in range(1, nb):
            uc_b = L * kb / float(nb)
            # skip buttress/portal zone near tower on west wall (e6)
            if ei == 6 and uc_b > L - 3.4:
                continue
            bx = fr["p0"][0] + fr["ux"] * uc_b + fr["nx"] * 0.29
            bz = fr["p0"][1] + fr["uz"] * uc_b + fr["nz"] * 0.29
            g_b = sc.ground_y(bx, bz)
            if sc.is_asphalt(bx, bz):
                continue
            y_bot = g_b - 0.42
            y_mid = min(eave_y - 2.6, max(g_b + 5.6, y_bot + 6.6))
            y_top = eave_y - 0.30
            _emit_oriented_box(sc, bx, bz, fr["ux"], fr["uz"], 0.92, 0.58, y_bot, y_mid, "SandstoneBuffDE")
            _emit_oriented_box(sc, bx, bz, fr["ux"], fr["uz"], 0.70, 0.38, y_mid, y_top, "SandstoneBuffDE")
            _emit_oriented_box(sc, bx, bz, fr["ux"], fr["uz"], 1.00, 0.66, y_top, eave_y + 0.04, "SandstoneBuffDE")
    # 2) Gothic pointed lancets between buttresses
    for (ei, fr, nb) in bay_specs:
        L = fr["L"]
        for kb in range(nb):
            uc_l = L * (kb + 0.5) / float(nb)
            if ei == 6 and uc_l > L - 3.2:
                continue
            if ei == 6 and abs(uc_l - 6.2) < 0.9:
                continue  # portal bay
            gx = fr["p0"][0] + fr["ux"] * uc_l + fr["nx"] * 0.6
            gz = fr["p0"][1] + fr["uz"] * uc_l + fr["nz"] * 0.6
            g_l = sc.ground_y(gx, gz)
            y_sill = max(plinth_top + 1.15, g_l + 1.55)
            y_spring = eave_y - 1.1
            if y_spring - y_sill < 2.2:
                continue
            y_apex = min(eave_y - 0.30, y_spring + 1.45)
            _c5_emit_lancet(sc, fr, uc_l, y_sill, y_spring, 1.18, y_apex)
    # 3) West wall sandstone Gothic portal (e6 at uc=6.2)
    if n > 6:
        fr = frames[6]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        uc_p = min(6.2, fr["L"] - 3.6)
        px = p0x + ux * uc_p + nx * 0.7
        pz = p0z + uz * uc_p + nz * 0.7
        if not sc.is_asphalt(px, pz):
            g_p = sc.ground_y(px, pz)
            y_d0 = g_p + 0.24
            y_d1 = g_p + 3.05

            def PP(u, y, d):
                return (p0x + ux * (uc_p + u) + nx * d, y, p0z + uz * (uc_p + u) + nz * d)

            # steps
            _emit_oriented_box(sc, p0x + ux * uc_p + nx * 0.42, p0z + uz * uc_p + nz * 0.42,
                               ux, uz, 3.1, 0.84, g_p - 0.55, g_p + 0.16, "SandstoneBuffDE")
            # recessed dark oak double door + seam
            _emit_quad_out_hint(sc, [PP(-1.0, y_d0, 0.075), PP(1.0, y_d0, 0.075),
                                     PP(1.0, y_d1, 0.075), PP(-1.0, y_d1, 0.075)], "plinth_dark_de", (nx, nz))
            _emit_quad_out_hint(sc, [PP(-0.04, y_d0 + 0.06, 0.095), PP(0.04, y_d0 + 0.06, 0.095),
                                     PP(0.04, y_d1 - 0.05, 0.095), PP(-0.04, y_d1 - 0.05, 0.095)], "DarkMetalFrameDE", (nx, nz))
            # stepped stone jambs + pointed arch + tympanum
            for (ja, jb) in ((-1.50, -1.0), (1.0, 1.50)):
                _emit_quad_out_hint(sc, [PP(ja, y_d0 - 0.10, 0.15), PP(jb, y_d0 - 0.10, 0.15),
                                         PP(jb, y_d1 + 0.85, 0.15), PP(ja, y_d1 + 0.85, 0.15)], "SandstoneBuffDE", (nx, nz))
            _emit_quad_out_hint(sc, [PP(-1.0, y_d1, 0.12), PP(0.0, y_d1 + 0.35, 0.12),
                                     PP(0.0, y_d1 + 1.30, 0.15), PP(-1.5, y_d1 + 0.85, 0.15)], "SandstoneBuffDE", (nx, nz))
            _emit_quad_out_hint(sc, [PP(0.0, y_d1 + 0.35, 0.12), PP(1.0, y_d1, 0.12),
                                     PP(1.5, y_d1 + 0.85, 0.15), PP(0.0, y_d1 + 1.30, 0.15)], "SandstoneBuffDE", (nx, nz))
            _emit_quad_out_hint(sc, [PP(-1.0, y_d1, 0.11), PP(1.0, y_d1, 0.11),
                                     PP(1.0, y_d1 + 0.32, 0.11), PP(-1.0, y_d1 + 0.32, 0.11)], "SandstoneBuffDE", (nx, nz))
            stats["c5_gothic_portal"] = True
    # 4) Rose window trim on both gable ends (north & south short OBB edges)
    try:
        obb, met = kbk.oriented_rect_from_poly(fp)
        obb_ccw = _ensure_ccw(obb)
        elens = [math.hypot(obb_ccw[(i + 1) % 4][0] - obb_ccw[i][0], obb_ccw[(i + 1) % 4][1] - obb_ccw[i][1]) for i in range(4)]
        best_i = max(range(4), key=lambda i: elens[i])
        # short edges are the two opposite the long edges
        short_idx = [(best_i + 1) % 4, (best_i + 3) % 4]
        ctr_x = sum(q[0] for q in fp) / float(n)
        ctr_z = sum(q[1] for q in fp) / float(n)
        for si in short_idx:
            a0 = obb_ccw[si]
            a1 = obb_ccw[(si + 1) % 4]
            mx, mz = (a0[0] + a1[0]) * 0.5, (a0[1] + a1[1]) * 0.5
            dx, dz = a1[0] - a0[0], a1[1] - a0[1]
            Ls = math.hypot(dx, dz)
            if Ls < 8.0:
                continue
            uxs, uzs = dx / Ls, dz / Ls
            nxs, nzs = -uzs, uxs
            # ensure normal points outside the polygon
            if _pt_in_poly_early((mx + nxs * 0.6, mz + nzs * 0.6), fp):
                nxs, nzs = -nxs, -nzs
            yc = eave_y + 1.30
            _c5_emit_rose_window(sc, mx, mz, uxs, uzs, nxs, nzs, yc, R=1.45, segs=12)
        stats["c5_rose_windows"] = 2
    except Exception as _e:
        print("[warn] rose window:", _e)
    stats["c5_nave_gothic"] = True


def _emit_cycle5_block_extras(sc, stats, block_key):
    """Cycle 5: n3 neighbourhood fascia brand signs, forecourt life, Gothic Jakobuskirche nave."""
    mb = sc.mat_bank
    # 1) n3 fascia brand signs
    for box_id, ei, text, bg, fg in C5_N3_SIGNS:
        if not box_id.startswith(block_key + "_"):
            continue
        rec = (stats.get("box_recs") or {}).get(box_id)
        if rec is None:
            continue
        fp = rec["fp"]
        if int(ei) >= len(fp):
            continue
        fr = _sf_frame(fp, int(ei))
        L = fr["L"]
        if L < 5.5:
            continue
        w_s = min(6.4, max(3.4, L * 0.40))
        h_s = w_s / 6.0
        y0 = rec["eave_y"] - 1.15
        if y0 + h_s > rec["eave_y"] - 0.14:
            y0 = rec["eave_y"] - 0.14 - h_s
        mat_k = _c4_compact_sign_tex(mb, text, bg, fg, w=384, h=64)
        ucs = L * 0.5
        p0, ux, uz, nx, nz = fr["p0"], fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        pts = [(p0[0] + ux * (ucs - w_s * 0.5) + nx * 0.105, y0, p0[1] + uz * (ucs - w_s * 0.5) + nz * 0.105),
               (p0[0] + ux * (ucs + w_s * 0.5) + nx * 0.105, y0, p0[1] + uz * (ucs + w_s * 0.5) + nz * 0.105),
               (p0[0] + ux * (ucs + w_s * 0.5) + nx * 0.105, y0 + h_s, p0[1] + uz * (ucs + w_s * 0.5) + nz * 0.105),
               (p0[0] + ux * (ucs - w_s * 0.5) + nx * 0.105, y0 + h_s, p0[1] + uz * (ucs - w_s * 0.5) + nz * 0.105)]
        _emit_quad_out_hint(sc, pts, mat_k, (nx, nz), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        stats["signs"] = stats.get("signs", 0) + 1
        stats["c5_n3_signs"] = stats.get("c5_n3_signs", 0) + 1
    # 2) forecourt dressing
    _bd = stats.get("bounds")
    if _bd is not None:
        try:
            _c5_place_forecourt(sc, _bd, stats, block_key)
        except Exception as _e:
            print("[warn] forecourt extras:", _e)
    # 3) Jakobuskirche Gothic nave
    if block_key == "s3":
        try:
            _c5_jakobuskirche_nave(sc, stats, block_key)
        except Exception as _e:
            print("[warn] jakobuskirche nave:", _e)


# ---------------------------------------------------------------------------
# Cycle 6 helpers: delivery cage, bike hoops, yard gates, school wings, awnings, roof extras
# ---------------------------------------------------------------------------

def _c6_delivery_cage(sc, bounds, stats, cx, cz, yaw_deg, length=4.4, width=2.0, with_logo=True):
    """Steel parcel/delivery cage on a concrete pad (~190 verts, grounded)."""
    a = math.radians(yaw_deg)
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux
    hl, hw = length * 0.5, width * 0.5

    def P(u, v):
        return (cx + ux * u + vx * v, cz + uz * u + vz * v)

    gs = [sc.ground_y(*P(u, v)) for u in (-hl, 0, hl) for v in (-hw, 0, hw)]
    if max(gs) - min(gs) > 0.35:
        return False
    for su in (-1.0, -0.5, 0.0, 0.5, 1.0):
        for sv in (-1.0, 0.0, 1.0):
            qx, qz = P(hl * su, hw * sv)
            if not (bounds[0] + 2.0 < qx < bounds[1] - 2.0 and bounds[2] + 2.0 < qz < bounds[3] - 2.0):
                return False
            if sc.is_asphalt(qx, qz):
                return False
            if _pt_in_any_fp(qx, qz, stats.get("bld_fps") or [], pad=0.30):
                return False
    gmin, gmax = min(gs), max(gs)
    y_pad = gmax + 0.035
    pad = [P(-hl - 0.10, -hw - 0.10), P(hl + 0.10, -hw - 0.10), P(hl + 0.10, hw + 0.10), P(-hl - 0.10, hw + 0.10)]
    _emit_horizontal_quad(sc, pad, y_pad, "ConcretePadDE", upward=True)
    for k in range(4):
        q0, q1 = pad[k], pad[(k + 1) % 4]
        mx, mz = (q0[0] + q1[0]) * 0.5 - cx, (q0[1] + q1[1]) * 0.5 - cz
        ml = math.hypot(mx, mz) or 1.0
        _emit_quad_out_hint(sc, [(q0[0], gmin - 0.28, q0[1]), (q1[0], gmin - 0.28, q1[1]),
                                 (q1[0], y_pad, q1[1]), (q0[0], y_pad, q0[1])],
                            "ConcretePadDE", (mx / ml, mz / ml))
    y0 = gmin - 0.25
    h_top = gmax + 1.72
    for (pu, pv) in ((-hl, -hw), (hl, -hw), (-hl, hw), (hl, hw)):
        px, pz = P(pu, pv)
        _emit_oriented_box(sc, px, pz, ux, uz, 0.07, 0.07, y0, h_top, "GalvSteelDE")
    # top & bottom perimeter rails + roof frame
    for (vsign, rl) in ((-hw, length), (hw, length)):
        bx, bz = P(0.0, vsign)
        for yy in (h_top - 0.04, h_top - 0.30, gmax + 0.24):
            _emit_oriented_box(sc, bx, bz, ux, uz, rl, 0.055, yy - 0.03, yy + 0.03, "GalvSteelDE")
    for pu in (-hl, hl):
        cx_, cz_ = P(pu, 0.0)
        for yy in (h_top - 0.04, h_top - 0.30, gmax + 0.24):
            _emit_oriented_box(sc, cx_, cz_, vx, vz, width, 0.055, yy - 0.03, yy + 0.03, "GalvSteelDE")
    # vertical bars along back (v=-hw) and ends
    nb = max(3, int(round(length / 0.62)))
    for k in range(1, nb):
        bu = -hl + length * k / float(nb)
        bx, bz = P(bu, -hw)
        _emit_oriented_box(sc, bx, bz, ux, uz, 0.045, 0.045, gmax + 0.22, h_top - 0.02, "GalvSteelDE")
    for pu in (-hl, hl):
        bx, bz = P(pu, 0.0)
        _emit_oriented_box(sc, bx, bz, vx, vz, 0.045, 0.045, gmax + 0.22, h_top - 0.02, "GalvSteelDE")
    # roof cover slab (slight overhang) + front header sign panel
    rb = [P(-hl - 0.06, -hw - 0.06), P(hl + 0.06, -hw - 0.06), P(hl + 0.06, hw + 0.06), P(-hl - 0.06, hw + 0.06)]
    _emit_quad_up(sc, [(p[0], h_top + 0.04, p[1]) for p in rb], "GalvSteelDE")
    _emit_quad_down(sc, [(p[0], h_top, p[1]) for p in rb], "GalvSteelDE")
    hx, hz = P(0.0, -hw)
    _emit_oriented_box(sc, hx, hz, ux, uz, min(2.4, length * 0.70), 0.05, h_top - 0.30, h_top - 0.04, "WhiteAccentDE")
    # Cycle 7/8: brighter parcel-company header panel + yellow stripe + PAKET logo panel
    _emit_oriented_box(sc, hx, hz, ux, uz, min(2.2, length * 0.62), 0.065, h_top - 0.27, h_top - 0.07, "WhiteAccentDE")
    hx2, hz2 = P(0.0, hw)
    _emit_oriented_box(sc, hx2, hz2, ux, uz, min(2.2, length * 0.62), 0.065, h_top - 0.27, h_top - 0.07, "WhiteAccentDE")
    _emit_oriented_box(sc, hx, hz, ux, uz, length + 0.02, 0.03, h_top - 0.34, h_top - 0.30, "FurnDE_PostYellow")
    try:
        if not with_logo:
            raise RuntimeError("skip logo")
        pk_tex = _c4_compact_sign_tex(sc.mat_bank, "PAKETSTATION", (32, 78, 146), (250, 250, 250), w=256, h=48)
        for (pv, sgn) in ((-hw - 0.045, -1.0), (hw + 0.045, 1.0)):
            q = [(cx + ux * (-1.05) + vx * pv, h_top - 0.26, cz + uz * (-1.05) + vz * pv),
                 (cx + ux * (1.05) + vx * pv, h_top - 0.26, cz + uz * (1.05) + vz * pv),
                 (cx + ux * (1.05) + vx * pv, h_top - 0.07, cz + uz * (1.05) + vz * pv),
                 (cx + ux * (-1.05) + vx * pv, h_top - 0.07, cz + uz * (-1.05) + vz * pv)]
            _emit_quad_out_hint(sc, q, pk_tex, (vx * sgn, vz * sgn), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    except Exception:
        pass
    _c4_register_anchor(sc, cx, cz, "delivery_cage", length + 0.2, width + 0.2, 1.85, yaw_deg, gy=gmin)
    stats["c6_cages"] = stats.get("c6_cages", 0) + 1
    return True


def _c6_bike_hoops(sc, bounds, stats, cx, cz, yaw_deg, n_hoops=3, span=2.2):
    """Row of galvanised U-shaped bicycle hoops on a concrete strip (~95 verts, grounded)."""
    a = math.radians(yaw_deg)
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux
    hl, hw = span * 0.5, 0.42

    def P(u, v):
        return (cx + ux * u + vx * v, cz + uz * u + vz * v)

    gs = [sc.ground_y(*P(u, v)) for u in (-hl, 0, hl) for v in (-hw, 0, hw)]
    if max(gs) - min(gs) > 0.35:
        return False
    for su in (-1.0, 0.0, 1.0):
        for sv in (-1.0, 0.0, 1.0):
            qx, qz = P(hl * su, hw * sv)
            if not (bounds[0] + 2.0 < qx < bounds[1] - 2.0 and bounds[2] + 2.0 < qz < bounds[3] - 2.0):
                return False
            if sc.is_asphalt(qx, qz):
                return False
            if _pt_in_any_fp(qx, qz, stats.get("bld_fps") or [], pad=0.25):
                return False
    gmin, gmax = min(gs), max(gs)
    # concrete pad with buried skirt
    y_pad = gmax + 0.035
    pad = [P(-hl - 0.25, -hw - 0.10), P(hl + 0.25, -hw - 0.10), P(hl + 0.25, hw + 0.10), P(-hl - 0.25, hw + 0.10)]
    _emit_horizontal_quad(sc, pad, y_pad, "ConcretePadDE", upward=True)
    for k in range(4):
        q0, q1 = pad[k], pad[(k + 1) % 4]
        mx, mz = (q0[0] + q1[0]) * 0.5 - cx, (q0[1] + q1[1]) * 0.5 - cz
        ml = math.hypot(mx, mz) or 1.0
        _emit_quad_out_hint(sc, [(q0[0], gmin - 0.28, q0[1]), (q1[0], gmin - 0.28, q1[1]),
                                 (q1[0], y_pad, q1[1]), (q0[0], y_pad, q0[1])],
                            "ConcretePadDE", (mx / ml, mz / ml))
    for k in range(n_hoops):
        hu = -hl + span * (k + 0.5) / float(n_hoops)
        for hv in (-hw, hw):
            px, pz = P(hu, hv)
            _emit_oriented_box(sc, px, pz, ux, uz, 0.055, 0.055, gmin - 0.26, gmax + 0.84, "GalvSteelDE")
        tx_, tz_ = P(hu, 0.0)
        _emit_oriented_box(sc, tx_, tz_, vx, vz, hw * 2.0, 0.055, gmax + 0.79, gmax + 0.85, "GalvSteelDE")
    _c4_register_anchor(sc, cx, cz, "bike_hoops", span + 0.5, 1.0, 0.9, yaw_deg, gy=gmin)
    stats["c6_bike_racks"] = stats.get("c6_bike_racks", 0) + 1
    return True


def _c6_yard_gate(sc, bounds, stats, x, z, yaw_deg):
    """Timber/steel garden yard gate (two posts + 3 rail leaves, ~64 verts, grounded)."""
    a = math.radians(yaw_deg)
    ux, uz = math.cos(a), math.sin(a)
    for du in (-1.12, 0.0, 1.12):
        px, pz = x + ux * du, z + uz * du
        if sc.is_asphalt(px, pz):
            return False
        if not (bounds[0] + 1.5 < px < bounds[1] - 1.5 and bounds[2] + 1.5 < pz < bounds[3] - 1.5):
            return False
    if _pt_in_any_fp(x, z, stats.get("bld_fps") or [], pad=0.35):
        return False
    gy = min(sc.ground_y(x + ux * du, z + uz * du) for du in (-1.12, 0.0, 1.12))
    for du, is_post in ((-1.14, True), (0.0, False), (1.14, True)):
        px, pz = x + ux * du, z + uz * du
        wy = sc.ground_y(px, pz)
        if is_post:
            _emit_oriented_box(sc, px, pz, ux, uz, 0.13, 0.13, wy - 0.30, wy + 1.18, "TimberFenceDE")
        else:
            _emit_oriented_box(sc, px, pz, ux, uz, 0.10, 0.10, wy - 0.24, wy + 1.02, "TimberFenceDE")
    # 3 horizontal timber rails (2 leaves)
    for du_c in (-0.57, 0.57):
        px, pz = x + ux * du_c, z + uz * du_c
        wy = sc.ground_y(px, pz)
        for yy in (0.22, 0.58, 0.94):
            _emit_oriented_box(sc, px, pz, ux, uz, 1.02, 0.045, wy + yy - 0.05, wy + yy + 0.05, "TimberFenceDE")
    _c4_register_anchor(sc, x, z, "yard_gate", 2.4, 0.25, 1.2, yaw_deg, gy=gy)
    stats["c6_yard_gates"] = stats.get("c6_yard_gates", 0) + 1
    return True


def _c6_school_wings(sc, stats, block_key):
    """Cycle 6: secondary Schule Am Eichwaeldchen wings get ribbon window bands + floor cladding
    bands + parapet sign; Turnhalle gets a TURNHALLE fascia sign."""
    if block_key != "s3":
        return
    mb = sc.mat_bank
    try:
        _wb = _c4_shared_tex(mb, "winband")
    except Exception:
        _wb = "THA7WindowAtlasDE"
    sign_tex = _c4_compact_sign_tex(mb, "SCHULE AM EICHWAELDCHEN", (56, 76, 106), (250, 250, 250), w=768, h=72)
    turn_tex = _c4_compact_sign_tex(mb, "TURNHALLE", (56, 76, 106), (250, 250, 250), w=384, h=64)
    wings = [r for r in (stats.get("school_recs") or []) if r.get("id") in ("way/298414104", "way/298414110")]
    c6_verts = 0
    fin_used = 0
    for wi, rec in enumerate(wings):
        fp = rec["fp"]
        n = len(fp)
        eave_y = float(rec["eave_y"])
        plinth_top = float(rec.get("plinth_top", rec.get("base_top", rec.get("gmax", eave_y - 8.0)) + 0.55))
        floor_h = float(rec.get("floor_h", 2.9))
        floors = int(rec.get("floors", 2))
        frames = [_sf_frame(fp, i) for i in range(n)]
        lens = [fr["L"] for fr in frames]
        # pick top 2 longest edges for ribbon bands + cladding band strips
        order = sorted(range(n), key=lambda i: -lens[i])
        for ei in order[:2]:
            fr = frames[ei]
            L = fr["L"]
            if L < 5.5:
                continue
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            margin = 0.55
            # floor-line horizontal cladding band (PlasterSlateBlueDE strip) between floors
            for fl in range(1, min(floors + 1, 4)):
                yb = plinth_top + fl * floor_h
                if yb + 0.20 > eave_y - 0.05:
                    continue
                qb = [(p0x + ux * 0.35 + nx * 0.09, yb - 0.14, p0z + uz * 0.35 + nz * 0.09),
                      (p0x + ux * (L - 0.35) + nx * 0.09, yb - 0.14, p0z + uz * (L - 0.35) + nz * 0.09),
                      (p0x + ux * (L - 0.35) + nx * 0.09, yb + 0.14, p0z + uz * (L - 0.35) + nz * 0.09),
                      (p0x + ux * 0.35 + nx * 0.09, yb + 0.14, p0z + uz * 0.35 + nz * 0.09)]
                _emit_quad_out_hint(sc, qb, "ConcreteLightDE", (nx, nz))
            # mullioned ribbon window band per upper floor (skip floor 0: existing windows/doors stay)
            for fl in range(1, min(floors, 3)):
                yb = plinth_top + fl * floor_h + 0.62
                gh_ = min(1.55, floor_h - 1.10)
                if yb + gh_ > eave_y - 0.30:
                    continue
                qg = [(p0x + ux * margin + nx * 0.05, yb, p0z + uz * margin + nz * 0.05),
                      (p0x + ux * (L - margin) + nx * 0.05, yb, p0z + uz * (L - margin) + nz * 0.05),
                      (p0x + ux * (L - margin) + nx * 0.05, yb + gh_, p0z + uz * (L - margin) + nz * 0.05),
                      (p0x + ux * margin + nx * 0.05, yb + gh_, p0z + uz * margin + nz * 0.05)]
                _ur = max(1.0, round((L - 2.0 * margin) / 4.6))
                if _wb != "THA7WindowAtlasDE":
                    _emit_quad_out_hint(sc, qg, _wb, (nx, nz), uvs=[(0.0, 0.0), (_ur, 0.0), (_ur, 1.0), (0.0, 1.0)])
                else:
                    _emit_quad_out_hint(sc, qg, "THA7WindowAtlasDE", (nx, nz))
                qs = [(p0x + ux * margin + nx * 0.095, yb - 0.13, p0z + uz * margin + nz * 0.095),
                      (p0x + ux * (L - margin) + nx * 0.095, yb - 0.13, p0z + uz * (L - margin) + nz * 0.095),
                      (p0x + ux * (L - margin) + nx * 0.095, yb, p0z + uz * (L - margin) + nz * 0.095),
                      (p0x + ux * margin + nx * 0.095, yb, p0z + uz * margin + nz * 0.095)]
                _emit_quad_out_hint(sc, qs, "DarkMetalFrameDE", (nx, nz))
                # 3D mullion fins
                nfin = max(2, int(round((L - 2.0 * margin) / 2.2)))
                for kf in range(1, nfin):
                    uf = margin + (L - 2.0 * margin) * kf / float(nfin)
                    qf = [(p0x + ux * (uf - 0.06) + nx * 0.115, yb - 0.04, p0z + uz * (uf - 0.06) + nz * 0.115),
                          (p0x + ux * (uf + 0.06) + nx * 0.115, yb - 0.04, p0z + uz * (uf + 0.06) + nz * 0.115),
                          (p0x + ux * (uf + 0.06) + nx * 0.115, yb + gh_ + 0.04, p0z + uz * (uf + 0.06) + nz * 0.115),
                          (p0x + ux * (uf - 0.06) + nx * 0.115, yb + gh_ + 0.04, p0z + uz * (uf - 0.06) + nz * 0.115)]
                    _emit_quad_out_hint(sc, qf, "DarkMetalFrameDE", (nx, nz))
                    fin_used += 1
        # parapet sign on wing 1 (way/298414104) longest edge
        if wi == 1 and order:
            fr = frames[order[0]]
            L = fr["L"]
            if L >= 6.0:
                w_s = min(6.4, max(3.8, L * 0.62))
                h_s = w_s / 10.67
                ucs = L * 0.5
                sy0 = eave_y - 0.44 - h_s * 0.10
                p0, ux, uz, nx, nz = fr["p0"], fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                emit_q = lambda u0, u1, y0, y1, d, mat: _emit_quad_out_hint(
                    sc, [(p0[0] + ux * u0 + nx * d, y0, p0[1] + uz * u0 + nz * d),
                         (p0[0] + ux * u1 + nx * d, y0, p0[1] + uz * u1 + nz * d),
                         (p0[0] + ux * u1 + nx * d, y1, p0[1] + uz * u1 + nz * d),
                         (p0[0] + ux * u0 + nx * d, y1, p0[1] + uz * u0 + nz * d)], mat, (nx, nz))
                emit_q(ucs - w_s * 0.5 - 0.12, ucs + w_s * 0.5 + 0.12, sy0 - 0.12, sy0 + h_s + 0.12, 0.10, "WhiteAccentDE")
                emit_q(ucs - w_s * 0.5, ucs + w_s * 0.5, sy0, sy0 + h_s, 0.12, sign_tex)
                stats["signs"] = stats.get("signs", 0) + 2
        # Cycle 7: second wing (way/298414110) east/south parapet sign (probed clear LOS at 10584,-5750 hdg 178)
        if wi == 0 and order:
            fr = frames[order[0]]
            L = fr["L"]
            if L >= 5.5:
                w_s = min(5.8, max(3.6, L * 0.62))
                h_s = w_s / 10.67
                ucs = L * 0.5
                sy0 = eave_y - 0.44 - h_s * 0.10
                p0, ux, uz, nx, nz = fr["p0"], fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                emit_q = lambda u0, u1, y0, y1, d, mat: _emit_quad_out_hint(
                    sc, [(p0[0] + ux * u0 + nx * d, y0, p0[1] + uz * u0 + nz * d),
                         (p0[0] + ux * u1 + nx * d, y0, p0[1] + uz * u1 + nz * d),
                         (p0[0] + ux * u1 + nx * d, y1, p0[1] + uz * u1 + nz * d),
                         (p0[0] + ux * u0 + nx * d, y1, p0[1] + uz * u0 + nz * d)], mat, (nx, nz))
                emit_q(ucs - w_s * 0.5 - 0.12, ucs + w_s * 0.5 + 0.12, sy0 - 0.12, sy0 + h_s + 0.12, 0.10, "WhiteAccentDE")
                emit_q(ucs - w_s * 0.5, ucs + w_s * 0.5, sy0, sy0 + h_s, 0.12, sign_tex)
                stats["signs"] = stats.get("signs", 0) + 1
    # Turnhalle fascia sign on its longest edge (e7 L=15.9 east or e8 L=14.7 south)
    turn = None
    for nm_, r_ in (stats.get("named_info") or {}).items():
        if "turnhalle" in nm_:
            turn = r_
            break
    if turn is not None:
        fp = turn["fp"]
        n = len(fp)
        frames = [_sf_frame(fp, i) for i in range(n)]
        ei = max(range(n), key=lambda i: frames[i]["L"])
        fr = frames[ei]
        L = fr["L"]
        eave_y = float(turn["eave_y"])
        w_s = min(6.8, max(4.0, L * 0.55))
        h_s = w_s / 6.0
        y0 = eave_y - 1.25
        if y0 + h_s > eave_y - 0.14:
            y0 = eave_y - 0.14 - h_s
        ucs = L * 0.5
        p0, ux, uz, nx, nz = fr["p0"], fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        emit_q = lambda u0, u1, yy0, yy1, d, mat, uv=None: _emit_quad_out_hint(
            sc, [(p0[0] + ux * u0 + nx * d, yy0, p0[1] + uz * u0 + nz * d),
                 (p0[0] + ux * u1 + nx * d, yy0, p0[1] + uz * u1 + nz * d),
                 (p0[0] + ux * u1 + nx * d, yy1, p0[1] + uz * u1 + nz * d),
                 (p0[0] + ux * u0 + nx * d, yy1, p0[1] + uz * u0 + nz * d)], mat, (nx, nz), uvs=uv)
        emit_q(ucs - w_s * 0.5 - 0.14, ucs + w_s * 0.5 + 0.14, y0 - 0.14, y0 + h_s + 0.14, 0.095, "plinth_dark_de")
        emit_q(ucs - w_s * 0.5, ucs + w_s * 0.5, y0, y0 + h_s, 0.12, turn_tex, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        stats["signs"] = stats.get("signs", 0) + 1
    stats["c6_school_wings"] = len(wings)
    stats["c6_school_fins"] = fin_used


def _c6_pitched_awnings(sc, stats, block_key):
    """Cycle 6/7: canvas awnings on pitched small shops (probed clear)."""
    fs = dict(C6_PITCHED_AWNINGS)
    fs.update(C7_PITCHED_AWNINGS)
    fs.update(C12_AWNINGS)
    for box_id, (mat, drop) in fs.items():
        if not box_id.startswith(block_key + "_"):
            continue
        rec = (stats.get("box_recs") or {}).get(box_id)
        if rec is None:
            continue
        ent = STOREFRONTS.get(box_id)
        if not ent:
            continue
        fp = rec["fp"]
        n = len(fp)
        it0 = None
        for it in ent[1]:
            if it[0] == "portal":
                it0 = it
                break
        if it0 is None:
            it0 = ent[1][0]
        ei = int(it0[1])
        uc = float(it0[2])
        if ei >= n:
            continue
        fr = _sf_frame(fp, ei)
        y_base = float(rec["gmax"]) + 3.18 - float(C8_AWNING_LOWER.get(box_id, 0.0))
        w = min(4.4, max(3.2, float(it0[3]) * 0.95))
        ok = _add_awning(sc, fr, uc, w, drop=drop * 0.45, out=1.30, mat=mat, y_base=y_base)
        if ok:
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0 = fr["p0"]
            for du in (-w * 0.42, w * 0.42):
                ax = p0[0] + ux * (uc + du) + nx * 1.22
                az = p0[1] + uz * (uc + du) + nz * 1.22
                bx = p0[0] + ux * (uc + du) + nx * 0.06
                bz = p0[1] + uz * (uc + du) + nz * 0.06
                mx, mz = (ax + bx) * 0.5, (az + bz) * 0.5
                ml = math.hypot(bx - ax, bz - az) or 1.0
                _emit_oriented_box(sc, mx, mz, (bx - ax) / ml, (bz - az) / ml, ml, 0.04,
                                   y_base - drop - 0.02, y_base - drop + 0.02, "DarkMetalFrameDE")
            stats["c6_awnings"] = stats.get("c6_awnings", 0) + 1
    return


def _c6_roof_extras(sc, stats, block_key):
    """Cycle 6: parapet HVAC louver screens + skylight frames on hero flat halls (cheap, ~40 verts)."""
    if block_key not in ("n1", "n2"):
        return
    hero_boxes = () if block_key == "n1" else ("n2_b001", "n2_b000", "n2_b002")
    for box_id in hero_boxes:
        rec = (stats.get("box_recs") or {}).get(box_id)
        if rec is None or rec.get("roof") != "flat":
            continue
        fp = rec["fp"]
        n = len(fp)
        cx, cz = _poly_centroid(fp)
        cap_y = float(rec["eave_y"]) + 0.22
        # place a 3-bay louvered HVAC screen near the longest edge (inset 1.4 m, check off-asphalt)
        lens = [math.hypot(fp[(i + 1) % n][0] - fp[i][0], fp[(i + 1) % n][1] - fp[i][1]) for i in range(n)]
        mi = max(range(n), key=lambda i: lens[i])
        fr = _frame2(fp[mi], fp[(mi + 1) % n], cx, cz)
        if fr is None:
            continue
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        u_c = L * 0.30
        d_in = 1.75
        best_s = None
        for uf in (0.30, 0.70, 0.50, 0.20, 0.80):
            for di in (1.9, 3.2, 4.6, 6.0):
                cx_ = p0x + ux * (L * uf) - nx * di
                cz_ = p0z + uz * (L * uf) - nz * di
                if (not sc.is_asphalt(cx_, cz_)) and _pt_in_poly_early((cx_, cz_), fp):
                    best_s = (cx_, cz_)
                    break
            if best_s is not None:
                break
        if best_s is None:
            continue
        sx, sz = best_s
        # louver screen: 4 posts + 3 horizontal slats + top cap (oriented along ux)
        sl, sw = 3.2, 1.5
        y0 = cap_y + 0.20
        for su in (-sl / 2, sl / 2):
            for sv in (-sw / 2, sw / 2):
                px = sx + ux * su - uz * sv
                pz = sz + uz * su + ux * sv
                _emit_oriented_box(sc, px, pz, ux, uz, 0.07, 0.07, y0, y0 + 1.16, "GalvSteelDE")
        for yy in (y0 + 0.28, y0 + 0.60, y0 + 0.92):
            _emit_oriented_box(sc, sx + uz * sw * 0.5, sz - ux * sw * 0.5, ux, uz, sl, 0.045, yy - 0.03, yy + 0.03, "DarkMetalFrameDE")
        _emit_oriented_box(sc, sx, sz, ux, uz, sl + 0.14, sw + 0.14, y0 + 1.16, y0 + 1.22, "plinth_dark_de")
        # 2 low skylight frames on flat roof (glass inset + curb)
        for k, (su, sv) in enumerate(((0.42, 0.18), (0.62, -0.22))):
            kx = cx + ux * (su - 0.5) * L - nx * 2.4 + uz * sv * 2.2
            kz = cz + uz * (su - 0.5) * L - nz * 2.4 - ux * sv * 2.2
            if sc.is_asphalt(kx, kz) or not _pt_in_poly_early((kx, kz), fp):
                continue
            _emit_oriented_box(sc, kx, kz, ux, uz, 1.8, 1.2, cap_y, cap_y + 0.16, "plinth_dark_de")
            sq = [(kx + ux * sx_ + uz * sz_, cap_y + 0.175, kz + uz * sx_ - ux * sz_)
                  for sx_, sz_ in ((-0.75, -0.45), (0.75, -0.45), (0.75, 0.45), (-0.75, 0.45))]
            _emit_quad_up(sc, sq, "THA7WindowAtlasDE")
        stats["c6_roof_extras"] = stats.get("c6_roof_extras", 0) + 1


def _frame2(a, b, cx, cz):
    """Face frame with normal ensured pointing OUTWARD from polygon centroid (cx, cz)."""
    fr = _face_frame(a, b)
    mx, mz = (a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5
    if (mx - cx) * fr["nx"] + (mz - cz) * fr["nz"] < 0.0:
        fr = _face_frame(b, a)
    return fr




def _c12_delivery_van(sc, bounds, stats, cx, cz, yaw_deg, label):
    """Cycle 12: lightweight white parcel van body (~330 verts, 6.0x2.3x2.6m) grounded on clear apron."""
    a = math.radians(yaw_deg)
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux
    hl, hw = 3.0, 1.15
    gs = [sc.ground_y(cx + ux * su * hl + vx * sv * hw, cz + uz * su * hl + vz * sv * hw)
          for su in (-1, 0, 1) for sv in (-1, 0, 1)]
    if max(gs) - min(gs) > 0.45:
        return False
    for su in (-1, -0.5, 0, 0.5, 1):
        for sv in (-1, 0, 1):
            qx = cx + ux * su * hl + vx * sv * hw
            qz = cz + uz * su * hl + vz * sv * hw
            if not (bounds[0] + 2.0 < qx < bounds[1] - 2.0 and bounds[2] + 2.0 < qz < bounds[3] - 2.0):
                return False
            if sc.is_asphalt(qx, qz):
                return False
            if _pt_in_any_fp(qx, qz, stats.get("bld_fps") or [], pad=0.45):
                return False
    gmin, gmax = min(gs), max(gs)
    # concrete apron pad + skirt
    pad = [(cx + ux * su * (hl + 0.3) + vx * sv * (hw + 0.3), cz + uz * su * (hl + 0.3) + vz * sv * (hw + 0.3))
           for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    y_pad = gmax + 0.035
    _emit_horizontal_quad(sc, pad, y_pad, "ConcretePadDE", upward=True)
    for k in range(4):
        q0, q1 = pad[k], pad[(k + 1) % 4]
        mx_, mz_ = (q0[0] + q1[0]) * 0.5 - cx, (q0[1] + q1[1]) * 0.5 - cz
        ml = math.hypot(mx_, mz_) or 1.0
        _emit_quad_out_hint(sc, [(q0[0], gmin - 0.28, q0[1]), (q1[0], gmin - 0.28, q1[1]),
                                 (q1[0], y_pad, q1[1]), (q0[0], y_pad, q0[1])], "ConcretePadDE", (mx_ / ml, mz_ / ml))
    # wheels (4 simple dark cylinders boxes)
    for su in (-1.85, 1.85):
        for sv in (-hw, hw):
            px = cx + ux * su + vx * (sv * 0.96)
            pz = cz + uz * su + vz * (sv * 0.96)
            _emit_oriented_box(sc, px, pz, ux, uz, 0.72, 0.24, gmax + 0.26, gmax + 0.80, "plinth_dark_de")
    # cargo box (body) from y=gmin+0.30 to gmax+2.55
    b0 = gmin + 0.30
    b1 = gmax + 2.52
    cargo_pts = [(cx + ux * su * 2.45 + vx * sv * hw, cz + uz * su * 2.45 + vz * sv * hw, b0) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    top_pts = [(p[0], b1, p[1]) for p in cargo_pts]
    for k in range(4):
        q0, q1 = cargo_pts[k], cargo_pts[(k + 1) % 4]
        t0, t1 = top_pts[k], top_pts[(k + 1) % 4]
        mx_, mz_ = (q0[0] + q1[0]) * 0.5 - cx, (q0[1] + q1[1]) * 0.5 - cz
        ml = math.hypot(mx_, mz_) or 1.0
        _emit_quad_out_hint(sc, [q0, q1, t1, t0], "WhiteAccentDE", (mx_ / ml, mz_ / ml))
    _emit_quad_up(sc, top_pts, "WhiteAccentDE")
    # cab front (towards +u) lower hood
    cab_a = (cx + ux * 2.45, cz + uz * 2.45)
    q_front = [(cx + ux * 2.45 - vx * hw, b0, cz + uz * 2.45 - vz * hw),
               (cx + ux * 2.45 + vx * hw, b0, cz + uz * 2.45 + vz * hw),
               (cx + ux * 2.45 + vx * hw, b1 - 0.75, cz + uz * 2.45 + vz * hw),
               (cx + ux * 2.45 - vx * hw, b1 - 0.75, cz + uz * 2.45 - vz * hw)]
    _emit_quad_out_hint(sc, q_front, "WhiteAccentDE", (ux, uz))
    # windshield + bumper strips (simple)
    q_ws = [(cx + ux * 2.45 + vx * (hw - 0.14), b1 - 1.45, cz + uz * 2.45 + vz * (hw - 0.14)),
            (cx + ux * 2.45 + vx * (-(hw - 0.14)), b1 - 1.45, cz + uz * 2.45 + vz * (-(hw - 0.14))),
            (cx + ux * 2.45 + vx * (-(hw - 0.14)), b1 - 0.80, cz + uz * 2.45 + vz * (-(hw - 0.14))),
            (cx + ux * 2.45 + vx * (hw - 0.14), b1 - 0.80, cz + uz * 2.45 + vz * (hw - 0.14))]
    _emit_quad_out_hint(sc, q_ws, "THA7WindowAtlasDE", (ux, uz))
    for sv in (-hw, hw):
        px = cx + ux * 2.47 + vx * sv * 0.78
        pz = cz + uz * 2.47 + vz * sv * 0.78
        _emit_oriented_box(sc, px, pz, ux, uz, 0.08, 0.36, gmax + 0.34, gmax + 0.56, "WhiteAccentDE")
        _emit_oriented_box(sc, px, pz, ux, uz, 0.10, 0.40, gmax + 0.86, gmax + 1.08, "FurnDE_PostYellow")
    # roof AC pod
    _emit_oriented_box(sc, cx - ux * 0.6, cz - uz * 0.6, ux, uz, 1.25, 0.85, b1, b1 + 0.20, "ConcreteLightDE")
    # parcel-station side stripe panel (yellow)
    for sv in (-hw - 0.01, hw + 0.01):
        sgn = -1.0 if sv < 0 else 1.0
        q = [(cx + ux * (-2.3) + vx * sv, gmax + 1.12, cz + uz * (-2.3) + vz * sv),
             (cx + ux * 2.30 + vx * sv, gmax + 1.12, cz + uz * 2.30 + vz * sv),
             (cx + ux * 2.30 + vx * sv, gmax + 1.46, cz + uz * 2.30 + vz * sv),
             (cx + ux * (-2.3) + vx * sv, gmax + 1.46, cz + uz * (-2.3) + vz * sv)]
        _emit_quad_out_hint(sc, q, "FurnDE_PostYellow", (vx * sgn, vz * sgn))
    _c4_register_anchor(sc, cx, cz, "parcel_van", 6.3, 2.6, 2.7, yaw_deg, gy=gmin)
    stats["c12_vans"] = stats.get("c12_vans", 0) + 1
    if stats.get("parking_labels") is not None:
        stats["parking_labels"].append(f"{label}@({cx:.0f},{cz:.0f})")
    return True

# ---------------------------------------------------------------------------
# Cycle 16 helpers: churchyard stone wall + headstones, residential street furniture
# ---------------------------------------------------------------------------

def _c16_headstone(sc, x, z, yaw_deg, variant=0):
    """Small weathered sandstone headstone (~14 verts): base plinth + upright slab + optional cross cap."""
    if sc.is_asphalt(x, z):
        return False
    gy = sc.ground_y(x, z)
    a = math.radians(yaw_deg)
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux
    mat = "SandstoneBuffDE" if variant % 2 == 0 else "ConcreteLightDE"
    h = 0.72 + 0.14 * (variant % 3)
    w = 0.46 + 0.08 * (variant % 2)
    # base plinth
    _emit_oriented_box(sc, x, z, ux, uz, w + 0.14, 0.24, gy - 0.22, gy + 0.14, "ConcreteLightDE")
    # upright slab
    _emit_oriented_box(sc, x, z, ux, uz, w, 0.13, gy + 0.14, gy + 0.14 + h, mat)
    # rounded / stepped top cap
    if variant in (1, 3):
        _emit_oriented_box(sc, x, z, ux, uz, w * 0.62, 0.13, gy + 0.14 + h, gy + 0.14 + h + 0.12, mat)
    elif variant == 2:
        # small cross arms
        _emit_oriented_box(sc, x, z, ux, uz, w * 0.54, 0.11, gy + 0.14 + h * 0.72, gy + 0.14 + h * 0.72 + 0.12, mat)
    return True


def _c16_stone_wall(sc, bounds, stats, a, b, height=0.62, mat="SandstoneBuffDE"):
    """Low churchyard sandstone retaining wall with cap stones, grounded & asphalt-guarded."""
    ax, az = float(a[0]), float(a[1])
    bx, bz = float(b[0]), float(b[1])
    L = math.hypot(bx - ax, bz - az)
    if L < 2.0:
        return 0
    n = max(2, int(math.ceil(L / 0.8)))
    ux, uz = (bx - ax) / L, (bz - az) / L
    for k in range(n + 1):
        t = k / float(n)
        qx, qz = ax + (bx - ax) * t, az + (bz - az) * t
        if not (bounds[0] + 1.5 < qx < bounds[1] - 1.5 and bounds[2] + 1.5 < qz < bounds[3] - 1.5):
            return 0
        if sc.is_asphalt(qx, qz) or sc.is_asphalt(qx - uz * 0.5, qz + ux * 0.5) or sc.is_asphalt(qx + uz * 0.5, qz - ux * 0.5):
            return 0
        if _pt_in_any_fp(qx, qz, stats.get("bld_fps") or [], pad=0.35):
            return 0
    seg_n = max(2, int(round(L / 2.4)))
    for k in range(seg_n):
        t0 = k / float(seg_n)
        t1 = (k + 1) / float(seg_n)
        mx, mz = ax + (bx - ax) * (t0 + t1) * 0.5, az + (bz - az) * (t0 + t1) * 0.5
        seg_len = L * (t1 - t0)
        gy = sc.ground_y(mx, mz)
        _emit_oriented_box(sc, mx, mz, ux, uz, seg_len + 0.02, 0.42, gy - 0.35, gy + height - 0.10, mat)
        _emit_oriented_box(sc, mx, mz, ux, uz, seg_len + 0.02, 0.52, gy + height - 0.10, gy + height, "ConcreteLightDE")
    _c4_register_anchor(sc, (ax + bx) * 0.5, (az + bz) * 0.5, "churchyard_wall", L, 0.55, height + 0.25, 0.0, gy=min(sc.ground_y(ax, az), sc.ground_y(bx, bz)))
    stats["c16_walls"] = stats.get("c16_walls", 0) + 1
    return 1


def _c16_churchyard(sc, stats, block_key):
    """Cycle 16: sandstone churchyard wall + rows of weathered headstones west/south of Jakobuskirche."""
    if block_key != "s3":
        return
    bd = stats.get("bounds")
    if bd is None:
        return
    nb = 0
    for a, b, h_, mat in C16_WALL_SEGS:
        try:
            _c16_stone_wall(sc, bd, stats, a, b, height=h_, mat=mat)
        except Exception as _e:
            print("[warn] c16 wall:", _e)
    for (sx, sz, syaw, var) in C16_HEADSTONES:
        try:
            if _c16_headstone(sc, sx, sz, syaw, var):
                nb += 1
        except Exception as _e:
            print("[warn] c16 headstone:", _e)
    stats["c16_headstones"] = nb


def _c16_street_furn(sc, bounds, stats, block_key):
    """Cycle 16: small bench + planter + StVO clusters on residential green verges (n4/s4/s1/s2)."""
    for it in C16_STREET_FURN.get(block_key, []):
        try:
            if it[0] == "bench":
                if not sc.is_asphalt(it[1], it[2]):
                    _c4_bench(sc, it[1], it[2], it[3])
                    stats["c16_benches"] = stats.get("c16_benches", 0) + 1
            elif it[0] == "planter":
                if not sc.is_asphalt(it[1], it[2]):
                    _c4_planter(sc, it[1], it[2], seed=it[3])
                    stats["c16_planters"] = stats.get("c16_planters", 0) + 1
            elif it[0] == "stvo":
                _add_stvo_sign_clean(sc, (it[1], it[2]), yaw=it[3], code=it[4], height=2.2)
                stats["c16_stvo"] = stats.get("c16_stvo", 0) + 1
        except Exception as _e:
            print("[warn] c16 furn:", _e)


def _emit_cycle16_block_extras(sc, stats, block_key, placed_trees=None, bounds=None):
    """Cycle 16: churchyard wall+headstones (s3), Dahlheimer stop tree belt+hedges (n3), street furniture (n4/s4/s1/s2)."""
    _bd = bounds if bounds is not None else stats.get("bounds")
    try:
        if block_key == "s3":
            _c16_churchyard(sc, stats, block_key)
        if block_key == "n3" and _bd is not None:
            for seg in C16_N3_HEDGES:
                try:
                    _safe_hedge(sc, [seg[0], seg[1]], _bd, seed=9710 + int(abs(seg[0][0] + seg[1][1])) % 97, height=1.10, width=0.76)
                except Exception as _e:
                    print("[warn] c16 n3 hedge:", _e)
            _placed = placed_trees if placed_trees is not None else []
            for (tx_, tz_, sp_, sc_) in C16_N3_TREES:
                try:
                    _safe_tree(sc, tx_, tz_, _bd, _placed, species=sp_, scale=sc_, yaw=0.0, min_sep=6.0,
                               avoid_fps=stats.get("bld_fps"), avoid_circles=None)
                except Exception as _e:
                    print("[warn] c16 n3 tree:", _e)
        _c16_street_furn(sc, _bd, stats, block_key)
    except Exception as _e:
        print("[warn] c16 extras:", _e)


def _emit_cycle6_block_extras(sc, stats, block_key):
    """Cycle 6: extra forecourt items, school wings, pitched awnings, roof extras, yard gates."""
    _bd = stats.get("bounds")
    if _bd is not None:
        # extra forecourt items anchored to storefront box/edge (Cycle 6 + 7)
        all_fc = {k: list(v) for k, v in C6_FORECOURT.items()}
        for k, v in C7_FORECOURT.items():
            all_fc.setdefault(k, []).extend(v)
        for k, v in C10_FORECOURT.items():
            all_fc.setdefault(k, []).extend(v)
        for k, v in C13_FORECOURT.items():
            all_fc.setdefault(k, []).extend(v)
        for d in all_fc.get(block_key, []):
            if d.get("box"):
                rec = (stats.get("box_recs") or {}).get(d["box"])
                if rec is None:
                    continue
                fp = rec["fp"]
                if int(d["ei"]) >= len(fp):
                    continue
                fr = _sf_frame(fp, int(d["ei"]))
                cx = fr["p0"][0] + fr["ux"] * float(d["uc"]) + fr["nx"] * float(d["d"])
                cz = fr["p0"][1] + fr["uz"] * float(d["uc"]) + fr["nz"] * float(d["d"])
                edge_yaw = math.degrees(math.atan2(fr["uz"], fr["ux"])) + float(d.get("yaw", 0.0))
            else:
                cx, cz, edge_yaw = float(d["x"]), float(d["z"]), float(d.get("yaw", 0.0))
            kind = d["kind"]
            try:
                if kind == "island":
                    _c5_kerbed_island(sc, _bd, stats, cx, cz, edge_yaw, length=float(d.get("length", 6.0)), width=float(d.get("width", 2.2)))
                elif kind == "cage":
                    _c6_delivery_cage(sc, _bd, stats, cx, cz, edge_yaw, with_logo=True)
                elif kind == "bikes":
                    _c6_bike_hoops(sc, _bd, stats, cx, cz, edge_yaw)
            except Exception as _e:
                print("[warn] c6 forecourt", block_key, kind, _e)
        # yard gates
        all_gates = list(C6_YARD_GATES.get(block_key, [])) + list(C7_YARD_GATES.get(block_key, [])) + list(C9_YARD_GATES.get(block_key, []))
        for (gx, gz, gyaw) in all_gates:
            try:
                _c6_yard_gate(sc, _bd, stats, gx, gz, gyaw)
            except Exception as _e:
                print("[warn] c6 gate", block_key, _e)
    _c6_pitched_awnings(sc, stats, block_key)
    _c6_roof_extras(sc, stats, block_key)
    if block_key == "s3":
        try:
            _c6_school_wings(sc, stats, block_key)
        except Exception as _e:
            print("[warn] c6 school wings:", _e)


def _emit_cycle4_block_extras(sc, stats, block_key):
    """Called after all buildings in a block are built: storefronts, hero house extras, Beuys steles."""
    try:
        _mk_furn._bind_furniture_materials(sc)
    except Exception as _e:
        print("[warn] bind furniture mats:", _e)
    for box_id in list(STOREFRONTS.keys()):
        if not box_id.startswith(block_key + "_"):
            continue
        rec = (stats.get("box_recs") or {}).get(box_id)
        if rec is not None:
            try:
                _emit_storefronts_for_box(sc, box_id, rec, stats)
            except Exception as e:
                print("[warn] storefront", box_id, e)
    for gtid, v in HERO_HOUSES.items():
        box_id = v[0]
        if not box_id.startswith(block_key + "_"):
            continue
        rec = (stats.get("box_recs") or {}).get(box_id)
        if rec is not None:
            try:
                _emit_hero_house_extras(sc, box_id, rec, stats)
            except Exception as e:
                print("[warn] hero house", box_id, e)
    for i, (sx, sz) in enumerate(BEUYS_STELES.get(block_key, [])):
        _c4_stele(sc, sx, sz, idx=i)



def _common_stop(sc, bounds, place_xz, pole_xzs, shelter=True, yaw=0.0, bench=True, planter=True):
    if shelter:
        _safe_prop(sc, sc.add_bus_shelter, place_xz[0] + 2.2, place_xz[1] + 1.4, bounds, radius_check=2.8,
                   yaw=yaw, bays=2, style="de_glass_dark")
    for i, (px, pz) in enumerate(pole_xzs[:2]):
        _safe_prop(sc, furniture_de.add_nvv_stop_pylon, px, pz, bounds, radius_check=0.9, yaw=(yaw + i * math.pi) % 6.283)
    if bench:
        _safe_prop(sc, furniture_de.add_german_park_bench, place_xz[0] + 2.6, place_xz[1] - 2.0, bounds,
                   radius_check=1.3, yaw=yaw, length=1.8)
    if planter:
        _safe_prop(sc, furniture_de.add_hex_concrete_planter, place_xz[0] + 3.2, place_xz[1] + 2.6, bounds,
                   radius_check=1.1, yaw=0.0, with_shrub=True, seed=int(place_xz[0]) % 97)


def _details_n1(sc, bounds, placed_trees, stats):
    """Dresdener Strasse commercial west: Bahr Baumarkt, Rewe, Musikpark A7, dm, Netto,
    McDonald's, ASB, Hessisches Amt, Kersting, SMA Geb.65, StVO, NVV stops.
    Cycle 4: all 13 NVV stop furniture sets, bespoke commercial storefronts (Rewe/Bahr/SMA etc.),
    Beuys steles, light street furniture, expanded hedges + fences along verified clear lanes."""
    _build_sma_parkhaus_clipped(sc, stats)
    for p0, p1 in [((9773.0, -6410.0), (9773.0, -6392.0)), ((9813.0, -6466.0), (9813.0, -6448.0)),
                   ((9761.0, -6411.0), (9761.0, -6429.0)), ((9975.0, -6050.0), (9994.0, -6050.0))]:
        _safe_crosswalk(sc, p0, p1, width=3.0)
    _safe_curb(sc, [(9942.6, -6390.6), (9977.6, -6371.6), (10012.6, -6352.6)], bounds)
    _safe_curb(sc, [(9787.7, -6465.6), (9827.7, -6443.6), (9867.7, -6423.6)], bounds)
    _safe_curb(sc, [(10024.6, -6122.0), (10054.6, -6062.0)], bounds)
    _safe_sidewalk(sc, [(9950.0, -6394.0), (10010.0, -6360.0)], bounds, side=1, width=2.0)
    _c4_stop_furniture(sc, bounds, stats, "n1")
    _c4_place_misc(sc, bounds, stats, "n1")
    for (sx, sz), yaw, code in [((10140.0, -6372.0), 0.0, "Z205"), ((10150.0, -6372.0), 3.14, "Z205"),
                                ((9796.0, -6456.0), 0.55, "Z205"), ((9820.0, -6448.0), 3.7, "Z205"),
                                ((9920.0, -6420.0), 0.55, "Z274-30"), ((10040.0, -6120.0), 2.73, "Z274-30")]:
        _add_stvo_sign_clean(sc, (sx, sz), yaw=yaw, code=code, height=2.2)
    _safe_lamps(sc, [(9945.0, -6392.0), (9978.0, -6376.0), (10012.0, -6356.0)], bounds, spacing=30.0)
    _safe_lamps(sc, [(9788.0, -6466.0), (9868.0, -6424.0)], bounds, spacing=30.0)
    for seg, sd in [([(10170.0, -6368.0), (10190.0, -6364.0)], 61), ([(9740.0, -6342.0), (9762.0, -6336.0)], 62),
                    ([(10030.0, -6085.0), (10042.0, -6062.0)], 63)]:
        _safe_hedge(sc, seg, bounds, seed=sd, height=1.10)
    _safe_parking_bay(sc, bounds, stats, 9885.0, -6058.0, 15.0, bays=2, depth=4.9, with_cars=0, label="rewe_forecourt")
    _safe_parking_bay(sc, bounds, stats, 9774.0, -6077.0, 150.0, bays=2, depth=4.9, with_cars=1, label="bahr_forecourt")
    _safe_parking_bay(sc, bounds, stats, 9992.0, -6251.0, 60.0, bays=2, depth=4.8, with_cars=0, label="dm_bay")
    # Cycle 6: extra flushed parked cars on probed clear commercial apron spots
    for (cx_, cz_, ang_, lab_) in C6_EXTRA_CARS.get("n1", []):
        _safe_parking_bay(sc, bounds, stats, cx_, cz_, ang_, bays=2, depth=4.8, with_cars=1, label=lab_)
    for (vx_, vz_, vang_, vlab_) in C12_VANS.get("n1", []):
        _c12_delivery_van(sc, bounds, stats, vx_, vz_, vang_, vlab_)
    # Cycle 5: continuous joined privet hedge + fence runs along clear yard lanes
    hedge_runs = [(list(C5_HEDGE_RUNS["n1"][0]), 1.10, 0.74)]
    _add_continuous_hedges(sc, bounds, stats, seed=8107, runs=hedge_runs)
    for k, run_pts in enumerate(C5_FENCE_RUNS["n1"]):
        _emit_garden_fence(sc, run_pts, bounds, stats=stats, style="metal_rail" if k % 2 == 0 else "wood_panel",
                           height=0.92, skip_fps=stats.get("bld_fps"))
    avoid = _sightline_circles(9796.8, -6473.07, 117.92, 42.0, 7.5) + _sightline_circles(10134.9, -6388.4, 151.0, 38.0, 7.0) \
        + _sightline_circles(9838.0, -6050.0, 123.7, 48.0, 8.0)
    _add_plot_gardens(sc, bounds, placed_trees, stats, seed=8101, max_hedges=0, max_aprons=0, max_trees=4, avoid_circles=avoid)
    _scatter_trees(sc, bounds, placed_trees, count=24, seed=8111, species=("linden", "oak", "birch", "conifer"),
                   min_sep=7.8, avoid_fps=stats.get("bld_fps"), avoid_circles=avoid)



def _details_n2(sc, bounds, placed_trees, stats):
    """Werkstatt / Wyndham Garden / Gewerbe Mitte. Cycle 4: full storefront portals/glazing/loading bays,
    Am Osterholz stop furniture, Beuys steles, light forecourt furniture, continuous hedges + fences."""
    for p0, p1 in [((10158.0, -6168.9), (10158.0, -6187.0)), ((10160.1, -6273.0), (10160.1, -6291.0)),
                   ((10145.3, -6377.1), (10145.3, -6395.1)), ((10126.6, -6215.2), (10126.6, -6197.2))]:
        _safe_crosswalk(sc, p0, p1, width=3.0)
    _safe_curb(sc, [(10250.0, -6420.0), (10300.0, -6400.0)], bounds)
    _safe_sidewalk(sc, [(10120.0, -6235.0), (10170.0, -6255.0)], bounds, side=1, width=2.0)
    _c4_stop_furniture(sc, bounds, stats, "n2")
    _c4_place_misc(sc, bounds, stats, "n2")
    for (sx, sz), yaw, code in [((10150.0, -6140.0), 0.0, "Z205"), ((10190.0, -6255.0), 1.57, "Z274-30"),
                                ((10256.0, -6410.0), 0.3, "Z205"), ((10350.0, -6350.0), 0.5, "Z274-30")]:
        _add_stvo_sign_clean(sc, (sx, sz), yaw=yaw, code=code, height=2.2)
    _safe_lamps(sc, [(10200.0, -6420.0), (10260.0, -6400.0), (10320.0, -6380.0)], bounds, spacing=84.0)
    _safe_lamps(sc, [(10120.0, -6230.0), (10180.0, -6250.0)], bounds, spacing=90.0)
    _safe_parking_bay(sc, bounds, stats, 10234.0, -6230.0, 90.0, bays=3, depth=4.9, with_cars=1, label="wyndham_forecourt")
    _safe_parking_bay(sc, bounds, stats, 10095.0, -6245.0, 75.0, bays=2, depth=4.8, with_cars=0, label="cafe_del_sol_bay")
    for (cx_, cz_, ang_, lab_) in C6_EXTRA_CARS.get("n2", []):
        _safe_parking_bay(sc, bounds, stats, cx_, cz_, ang_, bays=2, depth=4.8, with_cars=1, label=lab_)
    hedge_runs = [(list(C5_HEDGE_RUNS["n2"][0]), 1.08, 0.74)]
    _add_continuous_hedges(sc, bounds, stats, seed=8207, runs=hedge_runs)
    for k, run_pts in enumerate(C5_FENCE_RUNS["n2"]):
        _emit_garden_fence(sc, run_pts, bounds, stats=stats, style="metal_rail" if k % 2 == 0 else "wood_panel",
                           height=0.92, skip_fps=stats.get("bld_fps"))
    avoid = _sightline_circles(10313.25, -6247.36, 90.8, 42.0, 7.5) + _sightline_circles(10346.93, -6041.89, 12.17, 34.0, 7.0)
    _add_plot_gardens(sc, bounds, placed_trees, stats, seed=8201, max_hedges=1, max_aprons=0, max_trees=4, avoid_circles=avoid)
    _scatter_trees(sc, bounds, placed_trees, count=18, seed=8211, species=("linden", "oak", "birch", "conifer"),
                   min_sep=7.8, avoid_fps=stats.get("bld_fps"), avoid_circles=avoid)



def _details_n3(sc, bounds, placed_trees, stats):
    """Gartenstadt Eichwald Mitte Nord (dense residential). Cycle 4: Dahlheimer Weg stops (Dahl2/Dahl1)
    with shelters/schedule boards, Eichwald info board + Beuys stele, expanded continuous hedges + fences."""
    _safe_curb(sc, [(10520.0, -6420.0), (10570.0, -6400.0)], bounds)
    _safe_sidewalk(sc, [(10500.0, -6300.0), (10550.0, -6280.0)], bounds, side=1, width=1.9)
    _safe_crosswalk(sc, (10510.0, -6250.0), (10526.0, -6256.0), width=2.8)
    _c4_stop_furniture(sc, bounds, stats, "n3")
    _c4_place_misc(sc, bounds, stats, "n3")
    for (sx, sz), yaw, code in [((10560.0, -6150.0), 0.45, "Z205"), ((10610.0, -6130.0), 3.6, "Z274-30"),
                                ((10520.0, -6392.0), -0.1, "Z274-30"), ((10462.0, -6410.0), 3.04, "Z205")]:
        _add_stvo_sign_clean(sc, (sx, sz), yaw=yaw, code=code, height=2.2)
    _safe_lamps(sc, [(10500.0, -6300.0), (10550.0, -6280.0), (10600.0, -6260.0)], bounds, spacing=30.0)
    _safe_lamps(sc, [(10460.0, -6100.0), (10510.0, -6080.0)], bounds, spacing=32.0)
    for seg, sd in [([(10510.0, -6412.0), (10544.0, -6408.0)], 71), ([(10520.0, -6270.0), (10545.0, -6260.0)], 72)]:
        _safe_hedge(sc, seg, bounds, seed=sd, height=1.08)
    # Cycle 6: residential curbside bays + cars in n3
    for (cx_, cz_, ang_, lab_) in C6_RES_BEYS.get("n3", []):
        _safe_parking_bay(sc, bounds, stats, cx_, cz_, ang_, bays=2, depth=4.8, with_cars=1, label=lab_)
    # Cycle 6: extra Dahlheimer/Avenue hedges + fences + yard gates
    for i_, (pa_, pb_) in enumerate(C6_HEDGE_RUNS.get("n3", [])[:1]):
        _safe_hedge(sc, [pa_, pb_], bounds, seed=9110 + i_, height=1.08, width=0.74)
    for i_, (pa_, pb_) in enumerate(C6_FENCE_RUNS.get("n3", [])[:1]):
        _emit_garden_fence(sc, [pa_, pb_], bounds, stats=stats, style="metal_rail" if i_ % 2 == 0 else "wood_panel",
                           height=0.92, skip_fps=stats.get("bld_fps"))
    hedge_runs = [
        ([(10552.0, -6415.0), (10558.0, -6412.5), (10564.0, -6410.0)], 1.12, 0.76),
        ([(10555.0, -6264.0), (10561.0, -6261.5), (10567.0, -6259.0)], 1.06, 0.74),
        ([(10478.0, -6338.0), (10484.0, -6335.5), (10490.0, -6333.0)], 1.10, 0.76),
        (list(C5_HEDGE_RUNS["n3"][0]), 1.10, 0.75),
    ]
    _add_continuous_hedges(sc, bounds, stats, seed=8307, runs=hedge_runs)
    _emit_garden_fence(sc, [(10550.0, -6417.5), (10566.0, -6412.5)], bounds, stats=stats, style="metal_rail", height=0.90,
                       skip_fps=stats.get("bld_fps"))
    _emit_garden_fence(sc, [(10560.0, -6159.0), (10578.0, -6153.6)], bounds, stats=stats, style="metal_rail", height=0.90,
                       skip_fps=stats.get("bld_fps"))
    for k, run_pts in enumerate(C5_FENCE_RUNS["n3"]):
        _emit_garden_fence(sc, run_pts, bounds, stats=stats, style="metal_rail" if k % 2 == 0 else "wood_panel",
                           height=0.92, skip_fps=stats.get("bld_fps"))
    _add_plot_gardens(sc, bounds, placed_trees, stats, seed=8301, max_hedges=1, max_aprons=2, max_trees=5)
    _scatter_trees(sc, bounds, placed_trees, count=28, seed=8311, species=("linden", "oak", "birch", "conifer", "oak"),
                   min_sep=7.8, avoid_fps=stats.get("bld_fps"))



def _details_n4(sc, bounds, placed_trees, stats):
    """Gartenstadt Ost Nord: Wichtelbrunnenbad, LoD2 tall houses, Dahlheimer Weg stop.
    Cycle 4: Dahlheimer Weg stop (shared), Wichtelbrunnen forecourt furniture, Vermessungsbuero storefront + bench,
    expanded privat hedges + fences along hillside lanes."""
    avoid = _sightline_circles(10600.0, -6254.0, 225.83, 42.0, 7.8) + _sightline_circles(10602.7, -6245.5, 225.83, 40.0, 7.5) \
        + _sightline_circles(10912.0, -6695.0, 140.8, 44.0, 8.0)
    _safe_crosswalk(sc, (10624.5, -6034.0), (10631.5, -6030.0), width=3.0)
    _safe_curb(sc, [(10667.1, -6156.5), (10708.1, -6137.5), (10749.1, -6118.5)], bounds)
    _safe_curb(sc, [(10700.0, -6455.0), (10750.0, -6435.0)], bounds)
    _safe_sidewalk(sc, [(10670.0, -6156.0), (10746.0, -6120.0)], bounds, side=1, width=2.0)
    _c4_place_misc(sc, bounds, stats, "n4")
    _safe_parking_bay(sc, bounds, stats, 10932.0, -6674.0, 42.0, bays=3, depth=4.8, with_cars=1, label="wichtelbrunnen_bay")
    _safe_parking_bay(sc, bounds, stats, 10942.0, -6680.0, 42.0, bays=2, depth=4.7, with_cars=1, label="wichtelbrunnen_bay2")
    for (sx, sz), yaw, code in [((10662.0, -6170.0), 0.45, "Z205"), ((10712.0, -6150.0), 3.6, "Z274-30"),
                                ((10520.0, -6392.0), -0.1, "Z274-30"), ((10462.0, -6410.0), 3.04, "Z205")]:
        _add_stvo_sign_clean(sc, (sx, sz), yaw=yaw, code=code, height=2.2)
    _safe_lamps(sc, [(10668.0, -6158.0), (10708.0, -6139.0), (10748.0, -6120.0)], bounds, spacing=30.0)
    _safe_lamps(sc, [(10660.0, -6500.0), (10710.0, -6480.0)], bounds, spacing=32.0)
    for seg, sd in [([(10620.0, -6258.0), (10652.0, -6268.0)], 81), ([(10720.0, -6132.0), (10756.0, -6122.0)], 82),
                    ([(10835.0, -6295.0), (10870.0, -6300.0)], 83)]:
        _safe_hedge(sc, seg, bounds, seed=sd, height=1.10)
    # Cycle 6: extra hedges + fences along Dahlheimer lanes
    for i_, (pa_, pb_) in enumerate(C6_HEDGE_RUNS.get("n4", [])):
        _safe_hedge(sc, [pa_, pb_], bounds, seed=9210 + i_, height=1.08, width=0.74)
    for i_, (pa_, pb_) in enumerate(C6_FENCE_RUNS.get("n4", [])):
        _emit_garden_fence(sc, [pa_, pb_], bounds, stats=stats, style="metal_rail" if i_ % 2 == 0 else "wood_panel",
                           height=0.92, skip_fps=stats.get("bld_fps"))
    # Cycle 7: n4 residential bays + cars (probed clear)
    for (cx_, cz_, ang_, lab_) in C7_EXTRA_CARS.get("n4", []):
        _safe_parking_bay(sc, bounds, stats, cx_, cz_, ang_, bays=2, depth=4.8, with_cars=1, label=lab_)
    hedge_runs = [
        ([(10644.0, -6270.0), (10650.0, -6272.5), (10656.0, -6275.0)], 1.14, 0.78),
        ([(10724.0, -6138.0), (10730.0, -6135.5), (10736.0, -6133.0)], 1.08, 0.74),
        ([(10826.0, -6298.0), (10832.0, -6300.0), (10838.0, -6302.0)], 1.12, 0.76),
        (list(C5_HEDGE_RUNS["n4"][0]), 1.10, 0.75),
    ]
    _add_continuous_hedges(sc, bounds, stats, seed=8407, runs=hedge_runs, avoid_circles=avoid)
    _emit_garden_fence(sc, [(10646.0, -6271.8), (10658.0, -6276.1)], bounds, stats=stats, style="metal_rail", height=0.90,
                       skip_fps=stats.get("bld_fps"), avoid_circles=avoid)
    _emit_garden_fence(sc, [(10726.0, -6135.0), (10738.0, -6131.1)], bounds, stats=stats, style="wood_panel", height=0.95,
                       skip_fps=stats.get("bld_fps"), avoid_circles=avoid)
    for k, run_pts in enumerate(C5_FENCE_RUNS["n4"][:1]):
        _emit_garden_fence(sc, run_pts, bounds, stats=stats, style="metal_rail" if k % 2 == 0 else "wood_panel",
                           height=0.92, skip_fps=stats.get("bld_fps"), avoid_circles=avoid)
    _add_plot_gardens(sc, bounds, placed_trees, stats, seed=8401, max_hedges=3, max_aprons=2, max_trees=5, avoid_circles=avoid)
    _scatter_trees(sc, bounds, placed_trees, count=28, seed=8411, species=("linden", "oak", "birch", "conifer", "oak"),
                   min_sep=7.8, avoid_fps=stats.get("bld_fps"), avoid_circles=avoid)



def _details_s1(sc, bounds, placed_trees, stats):
    """Gartenstadt West Sued: Umbachsweg, Gecksbergstrasse, Lasertag, chapels, allotments.
    Cycle 4: Umbach + Gecksberg West stops furniture, Lasertag/Tierklinik/Haarstudio/Hertrampf storefronts,
    Beuys stele? (none in s1), expanded hedges + fences."""
    _c4_stop_furniture(sc, bounds, stats, "s1")
    _c4_place_misc(sc, bounds, stats, "s1")
    _safe_crosswalk(sc, (9645.0, -5618.0), (9660.0, -5612.0), width=3.0)
    _safe_crosswalk(sc, (9812.0, -5855.0), (9828.0, -5849.0), width=3.0)
    _safe_curb(sc, [(9631.8, -5619.7), (9737.8, -5573.7), (9836.8, -5542.7)], bounds)
    _safe_curb(sc, [(9808.8, -5857.2), (9891.8, -5837.2), (9975.8, -5815.2)], bounds)
    _safe_sidewalk(sc, [(9640.0, -5618.0), (9736.0, -5576.0)], bounds, side=1, width=2.0)
    _safe_parking_bay(sc, bounds, stats, 9625.0, -5535.0, 100.0, bays=2, depth=4.8, with_cars=1, label="lasertag_bay")
    for (sx, sz), yaw, code in [((9645.0, -5618.0), 0.45, "Z205"), ((9745.0, -5570.0), 0.45, "Z274-30"),
                                ((9812.0, -5855.0), -0.18, "Z205"), ((10072.0, -5800.0), 1.57, "Z205")]:
        _add_stvo_sign_clean(sc, (sx, sz), yaw=yaw, code=code, height=2.2)
    _safe_lamps(sc, [(9634.0, -5620.0), (9738.0, -5574.0), (9836.0, -5544.0)], bounds, spacing=32.0)
    _safe_lamps(sc, [(9810.0, -5858.0), (9892.0, -5838.0), (9974.0, -5816.0)], bounds, spacing=32.0)
    for seg, sd in [([(9672.0, -5900.0), (9705.0, -5894.0)], 91), ([(9645.0, -5625.0), (9670.0, -5610.0)], 92),
                    ([(9815.0, -5870.0), (9848.0, -5862.0)], 93), ([(9920.0, -5490.0), (9940.0, -5496.0)], 94)]:
        _safe_hedge(sc, seg, bounds, seed=sd, height=1.10)
    hedge_runs = [
        ([(9674.0, -5906.0), (9680.0, -5903.5), (9686.0, -5901.0)], 1.10, 0.76),
        ([(9820.0, -5873.0), (9826.0, -5870.5), (9832.0, -5868.0)], 1.08, 0.74),
        (list(C5_HEDGE_RUNS["s1"][0]), 1.10, 0.75),
    ]
    _add_continuous_hedges(sc, bounds, stats, seed=8507, runs=hedge_runs)
    for k, run_pts in enumerate(C5_FENCE_RUNS["s1"][:1]):
        _emit_garden_fence(sc, run_pts, bounds, stats=stats, style="metal_rail" if k % 2 == 0 else "wood_panel",
                           height=0.92, skip_fps=stats.get("bld_fps"))
    # Cycle 7: s1 residential bays + cars (probed clear)
    for (cx_, cz_, ang_, lab_) in C7_EXTRA_CARS.get("s1", []):
        _safe_parking_bay(sc, bounds, stats, cx_, cz_, ang_, bays=2, depth=4.8, with_cars=1, label=lab_)
    for (cx_, cz_, ang_, lab_) in C9_EXTRA_CARS.get("s1", []):
        _safe_parking_bay(sc, bounds, stats, cx_, cz_, ang_, bays=2, depth=4.8, with_cars=1, label=lab_)
    _add_plot_gardens(sc, bounds, placed_trees, stats, seed=8501, max_hedges=2, max_aprons=1, max_trees=5)
    _scatter_trees(sc, bounds, placed_trees, count=28, seed=8511, species=("linden", "oak", "birch", "conifer", "oak"),
                   min_sep=7.8, avoid_fps=stats.get("bld_fps"))



def _details_s2(sc, bounds, placed_trees, stats):
    """Gartenstadt Mitte Sued: residential + diag_corridor_01 sightline kept clear.
    Cycle 4: Gecks + Rasteberg stops furniture, Listinger storefront, hero house s2_b057/s2_b054 porches,
    light furniture, continuous hedges + fences."""
    _c4_stop_furniture(sc, bounds, stats, "s2")
    _c4_place_misc(sc, bounds, stats, "s2")
    _safe_crosswalk(sc, (10126.0, -5600.0), (10142.0, -5606.0), width=2.8)
    _safe_curb(sc, [(10200.0, -5800.0), (10240.0, -5800.0)], bounds)
    _safe_sidewalk(sc, [(10210.0, -5796.0), (10220.0, -5840.0)], bounds, side=1, width=1.9)
    for (sx, sz), yaw, code in [((10218.0, -5796.0), 0.3, "Z205"), ((10234.0, -5860.0), 3.44, "Z205"),
                                ((10180.0, -5600.0), 0.5, "Z274-30"), ((10310.0, -5620.0), -0.2, "Z274-30")]:
        _add_stvo_sign_clean(sc, (sx, sz), yaw=yaw, code=code, height=2.2)
    _safe_lamps(sc, [(10200.0, -5806.0), (10204.0, -5850.0), (10208.0, -5894.0)], bounds, spacing=30.0)
    _safe_lamps(sc, [(10260.0, -5620.0), (10320.0, -5650.0)], bounds, spacing=32.0)
    for seg, sd in [([(10240.0, -5780.0), (10260.0, -5786.0)], 101)]:
        _safe_hedge(sc, seg, bounds, seed=sd, height=1.08)
    # Cycle 6: residential curbside bays + cars in s2
    for (cx_, cz_, ang_, lab_) in C6_RES_BEYS.get("s2", []):
        _safe_parking_bay(sc, bounds, stats, cx_, cz_, ang_, bays=2, depth=4.8, with_cars=1, label=lab_)
    for (cx_, cz_, ang_, lab_) in C9_EXTRA_CARS.get("s2", []):
        _safe_parking_bay(sc, bounds, stats, cx_, cz_, ang_, bays=2, depth=4.8, with_cars=1, label=lab_)
    # Cycle 6: extra Rasteberg hedges + fences + yard gates
    for i_, (pa_, pb_) in enumerate(C6_HEDGE_RUNS.get("s2", [])):
        _safe_hedge(sc, [pa_, pb_], bounds, seed=9310 + i_, height=1.08, width=0.74)
    for i_, (pa_, pb_) in enumerate(C6_FENCE_RUNS.get("s2", [])):
        _emit_garden_fence(sc, [pa_, pb_], bounds, stats=stats, style="metal_rail" if i_ % 2 == 0 else "wood_panel",
                           height=0.92, skip_fps=stats.get("bld_fps"))
    avoid = _sightline_circles(10208.4, -5801.3, 17.06, 46.0, 8.0)
    hedge_runs = [
        ([(10244.0, -5776.0), (10250.0, -5778.0), (10256.0, -5780.0)], 1.10, 0.76),
        ([(10150.0, -5868.0), (10156.0, -5866.0), (10162.0, -5864.0)], 1.08, 0.75),
        (list(C5_HEDGE_RUNS["s2"][0]), 1.10, 0.75),
    ]
    _add_continuous_hedges(sc, bounds, stats, seed=8607, runs=hedge_runs, avoid_circles=avoid)
    for k, run_pts in enumerate(C5_FENCE_RUNS["s2"][:1]):
        _emit_garden_fence(sc, run_pts, bounds, stats=stats, style="metal_rail" if k % 2 == 0 else "wood_panel",
                           height=0.92, skip_fps=stats.get("bld_fps"), avoid_circles=avoid)
    _add_plot_gardens(sc, bounds, placed_trees, stats, seed=8601, max_hedges=0, max_aprons=0, max_trees=5, avoid_circles=avoid)
    _scatter_trees(sc, bounds, placed_trees, count=23, seed=8611, species=("linden", "oak", "birch", "conifer", "oak"),
                   min_sep=7.8, avoid_fps=stats.get("bld_fps"), avoid_circles=avoid)



def _details_s3(sc, bounds, placed_trees, stats):
    """Jakobuskirche / Schule Am Eichwaeldchen / Turnhalle / Kindergarten / Rastebergweg.
    Cycle 4: Rasteberg + Rasteberg-Fwd + Stellberg stops furniture, schoolyard playground (pad, climbing tower,
    swing, flagpole, benches, bike rack), expanded churchyard hedges + fences, hero house s3_b078/s3_b105 extras."""
    avoid = _sightline_circles(10415.5, -5710.3, 347.26, 40.0, 7.5) + _sightline_circles(10500.0, -5500.0, 343.3, 34.0, 7.0) \
        + _sightline_circles(10570.0, -5685.0, 7.3, 46.0, 8.0) + _sightline_circles(10499.0, -5644.0, 279.9, 46.0, 8.0) \
        + _sightline_circles(10442.0, -5662.0, 116.1, 30.0, 6.0) + _sightline_circles(10568.0, -5684.0, 35.0, 22.0, 4.5)
    _build_jakobuskirche_tower(sc, stats)
    _build_schule_extras(sc, stats)
    _emit_path_slabs(sc, [(10499.0, -5644.0), (10495.5, -5645.5), (10492.0, -5647.0), (10488.5, -5645.0),
                          (10483.5, -5650.0), (10480.3, -5653.4), (10475.5, -5653.8), (10470.5, -5652.8),
                          (10468.2, -5652.3)], width=1.55, mat="granite_de", stats=stats)
    _emit_path_slabs(sc, [(10493.0, -5625.5), (10488.0, -5626.0), (10483.5, -5626.5), (10480.0, -5627.2),
                          (10478.5, -5628.2)], width=1.40, mat="granite_de", stats=stats)
    _emit_path_slabs(sc, [(10462.0, -5652.5), (10463.5, -5648.0), (10463.5, -5640.0), (10463.8, -5633.0),
                          (10465.2, -5630.6)], width=1.30, mat="granite_de", stats=stats)
    _emit_path_slabs(sc, [(10475.5, -5653.8), (10476.0, -5658.0), (10477.5, -5662.5)], width=1.25, mat="granite_de", stats=stats)
    _c4_stop_furniture(sc, bounds, stats, "s3")
    _c4_place_misc(sc, bounds, stats, "s3")
    _c4_school_playground(sc, bounds, stats)
    for (sx, sz), yaw, code in [((10648.0, -5620.0), 0.24, "Z205"), ((10536.0, -5688.0), -1.9, "Z274-30"),
                                ((10382.0, -5726.0), 0.3, "Z205"), ((10460.0, -5660.0), 0.6, "Z274-30")]:
        _add_stvo_sign_clean(sc, (sx, sz), yaw=yaw, code=code, height=2.2)
    _safe_lamps(sc, [(10546.0, -5692.0), (10520.0, -5742.0)], bounds, spacing=30.0)
    _safe_lamps(sc, [(10430.0, -5760.0), (10470.0, -5760.0), (10510.0, -5760.0)], bounds, spacing=32.0)
    for seg, sd in [([(10360.0, -5732.0), (10395.0, -5726.0)], 111), ([(10490.0, -5626.0), (10514.0, -5618.0)], 112)]:
        _safe_hedge(sc, seg, bounds, seed=sd, height=1.10)
    # Cycle 6: extra Rasteberg/Stellberg hedges + fences
    for i_, (pa_, pb_) in enumerate(C6_HEDGE_RUNS.get("s3", [])):
        _safe_hedge(sc, [pa_, pb_], bounds, seed=9410 + i_, height=1.08, width=0.74)
    for i_, (pa_, pb_) in enumerate(C6_FENCE_RUNS.get("s3", [])):
        _emit_garden_fence(sc, [pa_, pb_], bounds, stats=stats, style="metal_rail" if i_ % 2 == 0 else "wood_panel",
                           height=0.92, skip_fps=stats.get("bld_fps"))
    for it_ in C13_S3_FURN:
        try:
            if it_[0] == "bench":
                _c4_bench(sc, it_[1], it_[2], it_[3])
            elif it_[0] == "planter":
                _c4_planter(sc, it_[1], it_[2], seed=it_[3])
            elif it_[0] == "stvo":
                _add_stvo_sign_clean(sc, (it_[1], it_[2]), yaw=it_[3], code=it_[4], height=2.2)
        except Exception as e_:
            print("[warn] c13 s3 furn:", e_)
    hedge_runs = [
        ([(10444.0, -5666.0), (10447.0, -5661.0), (10450.0, -5656.0)], 1.05, 0.72),
        ([(10504.0, -5636.0), (10506.0, -5628.0), (10509.0, -5620.0)], 1.08, 0.74),
        ([(10478.0, -5618.0), (10484.0, -5616.5), (10490.0, -5615.0)], 1.05, 0.72),
        (list(C5_HEDGE_RUNS["s3"][0]), 1.10, 0.75),
    ]
    _add_continuous_hedges(sc, bounds, stats, seed=8707, runs=hedge_runs, avoid_circles=avoid)
    for k, run_pts in enumerate(C5_FENCE_RUNS["s3"]):
        _emit_garden_fence(sc, run_pts, bounds, stats=stats, style="metal_rail" if k % 2 == 0 else "wood_panel",
                           height=0.92, skip_fps=stats.get("bld_fps"), avoid_circles=avoid)
    _add_plot_gardens(sc, bounds, placed_trees, stats, seed=8701, max_hedges=4, max_aprons=4, max_trees=4, avoid_circles=avoid)
    _scatter_trees(sc, bounds, placed_trees, count=24, seed=8711, species=("linden", "oak", "birch", "conifer"),
                   min_sep=8.0, avoid_fps=stats.get("bld_fps"), avoid_circles=avoid)



def _details_s4(sc, bounds, placed_trees, stats):
    """Gartenstadt Ost Sued: Stellbergweg, Welleroder Strasse, Gartenstadt Eichwald stops.
    Cycle 4: Gartenstadt Sued + Ost stops furniture, Kiosk storefront, hero house s4_b106 porch/balcony,
    expanded hedges + fences."""
    _c4_stop_furniture(sc, bounds, stats, "s4")
    _c4_place_misc(sc, bounds, stats, "s4")
    _safe_crosswalk(sc, (10650.0, -5625.0), (10666.0, -5620.0), width=3.0)
    _safe_crosswalk(sc, (10735.5, -5633.2), (10740.5, -5636.8), width=3.0)
    _safe_curb(sc, [(10650.0, -5625.0), (10750.0, -5600.0)], bounds)
    _safe_curb(sc, [(10820.0, -5600.0), (10880.0, -5585.0)], bounds)
    _safe_sidewalk(sc, [(10652.0, -5622.0), (10746.0, -5598.0)], bounds, side=1, width=2.0)
    for (sx, sz), yaw, code in [((10648.0, -5620.0), 0.24, "Z205"), ((10752.0, -5595.0), 3.38, "Z205"),
                                ((10860.0, -5590.0), 0.6, "Z274-30"), ((10892.0, -5576.0), 0.8, "Z205")]:
        _add_stvo_sign_clean(sc, (sx, sz), yaw=yaw, code=code, height=2.2)
    _safe_lamps(sc, [(10652.0, -5624.0), (10702.0, -5612.0), (10748.0, -5600.0)], bounds, spacing=30.0)
    _safe_lamps(sc, [(10820.0, -5602.0), (10880.0, -5588.0)], bounds, spacing=32.0)
    for seg, sd in [([(10665.0, -5630.0), (10705.0, -5618.0)], 121), ([(10878.0, -5585.0), (10885.0, -5555.0)], 122),
                    ([(10910.0, -5520.0), (10930.0, -5526.0)], 123)]:
        _safe_hedge(sc, seg, bounds, seed=sd, height=1.10)
    # Cycle 6: residential curbside bay + car in s4 (probed clear at Gartenstadt Ost stop)
    for (cx_, cz_, ang_, lab_) in C6_RES_BEYS.get("s4", []):
        _safe_parking_bay(sc, bounds, stats, cx_, cz_, ang_, bays=2, depth=4.8, with_cars=1, label=lab_)
    for (cx_, cz_, ang_, lab_) in C9_EXTRA_CARS.get("s4", []):
        _safe_parking_bay(sc, bounds, stats, cx_, cz_, ang_, bays=2, depth=4.8, with_cars=1, label=lab_)
    for (cx_, cz_, ang_, lab_) in C13_EXTRA_CARS.get("s4", []):
        _safe_parking_bay(sc, bounds, stats, cx_, cz_, ang_, bays=2, depth=4.8, with_cars=1, label=lab_)
    for i_, (pa_, pb_) in enumerate(C13_HEDGES.get("s4", [])):
        _safe_hedge(sc, [pa_, pb_], bounds, seed=9510 + i_, height=1.08, width=0.74)
    hedge_runs = [
        ([(10668.0, -5633.0), (10674.0, -5631.5), (10680.0, -5630.0)], 1.12, 0.76),
        ([(10756.0, -5612.0), (10762.0, -5610.5), (10768.0, -5609.0)], 1.08, 0.74),
        ([(10880.0, -5586.0), (10882.0, -5579.0), (10884.0, -5572.0)], 1.10, 0.75),
        (list(C5_HEDGE_RUNS["s4"][0]), 1.10, 0.75),
    ]
    _add_continuous_hedges(sc, bounds, stats, seed=8807, runs=hedge_runs)
    _emit_garden_fence(sc, [(10670.0, -5634.6), (10682.0, -5630.3)], bounds, stats=stats, style="metal_rail", height=0.90,
                       skip_fps=stats.get("bld_fps"))
    _emit_garden_fence(sc, [(10758.0, -5613.6), (10770.0, -5609.3)], bounds, stats=stats, style="wood_panel", height=0.95,
                       skip_fps=stats.get("bld_fps"))
    for k, run_pts in enumerate(C5_FENCE_RUNS["s4"]):
        _emit_garden_fence(sc, run_pts, bounds, stats=stats, style="metal_rail" if k % 2 == 0 else "wood_panel",
                           height=0.92, skip_fps=stats.get("bld_fps"))
    _add_plot_gardens(sc, bounds, placed_trees, stats, seed=8801, max_hedges=2, max_aprons=1, max_trees=5)
    _scatter_trees(sc, bounds, placed_trees, count=28, seed=8811, species=("linden", "oak", "birch", "conifer", "oak"),
                   min_sep=7.8, avoid_fps=stats.get("bld_fps"))




# ---------------------------------------------------------------------------
# Texture cache / materials
# ---------------------------------------------------------------------------

_BLOCK_TEX_CACHE = None


def _prepare_block_tex_cache(block_key):
    """Per-sector optimized texture cache: 192px Poly Haven cap + NEAREST binary-alpha cards."""
    global _BLOCK_TEX_CACHE
    base_cache = os.path.join(
        "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit", "_tex_cache"
    )
    tight_dir = os.path.join(SDIR, "build", "tex_cache_opt")
    os.makedirs(tight_dir, exist_ok=True)
    opt_alpha = {
        "mk_stvo_signs_atlas.png": (320, 160),
        "mk_botanical_privet_leaf_mask.png": (128, 128),
        "furnde_v2_planter_shrub_card.png": (128, 128),
    }
    opt_opaque = {
        "mk_bordstein_granit_de_diff.jpg": (144, 144),
        "mk_bordstein_granit_de_nor.jpg": (144, 144),
        "mk_bordstein_granit_de_rough.jpg": (144, 144),
        "furnde_v2_planter_soil.jpg": (144, 144),
        "furnde_v2_post_horn_sign.png": (144, 144),
        "furnde_nvv_timetable_sign.png": (144, 216),
        "furnde_parkschein_screen_sign.png": (144, 180),
        "furnde_v2_glass_bank_labels.png": (256, 86),
        "mk_tha7_windows_dark_de.jpg": (144, 144),
        "mk_garage_door_steel_de.jpg": (144, 144),
        "mk_spandrel_panel_de.jpg": (144, 144),
    }
    cached_names = set(opt_alpha.keys()) | set(opt_opaque.keys())
    for fname, (nw, nh) in opt_alpha.items():
        src_p = os.path.join(base_cache, fname)
        dst_p = os.path.join(tight_dir, fname)
        if os.path.exists(src_p) and not os.path.exists(dst_p):
            try:
                from PIL import Image as _PILImage
                im = _PILImage.open(src_p).convert("RGBA")
                if im.size != (nw, nh):
                    im = im.resize((nw, nh), _PILImage.Resampling.NEAREST)
                im.save(dst_p, format="PNG", optimize=True)
            except Exception as _e:
                print("[warn] opt alpha tex:", fname, _e)
    for fname, (nw, nh) in opt_opaque.items():
        src_p = os.path.join(base_cache, fname)
        dst_p = os.path.join(tight_dir, fname)
        if os.path.exists(src_p) and not os.path.exists(dst_p):
            try:
                from PIL import Image as _PILImage
                im = _PILImage.open(src_p)
                if max(im.size) > max(nw, nh):
                    im = im.resize((nw, nh), _PILImage.Resampling.LANCZOS)
                if dst_p.lower().endswith(".jpg"):
                    im.convert("RGB").save(dst_p, format="JPEG", quality=82, optimize=True, progressive=False)
                else:
                    # Cycle 10: opaque PNG sign/label sprites -> palette PNG (keeps alpha for RGBA via RGB quantize + alpha)
                    if im.mode == "RGBA":
                        rgb_q = im.convert("RGB").quantize(colors=48, method=_PILImage.Quantize.FASTOCTREE)
                        out_im = rgb_q.convert("RGBA")
                        out_im.putalpha(im.getchannel("A"))
                        out_im.save(dst_p, format="PNG", optimize=True)
                    else:
                        im.convert("RGB").quantize(colors=48, method=_PILImage.Quantize.FASTOCTREE).save(dst_p, format="PNG", optimize=True)
            except Exception as _e:
                print("[warn] opt opaque tex:", fname, _e)
    try:
        for fn in os.listdir(base_cache):
            if fn in cached_names:
                continue
            src_p = os.path.join(base_cache, fn)
            dst_p = os.path.join(tight_dir, fn)
            if not os.path.exists(dst_p):
                try:
                    os.symlink(src_p, dst_p)
                except FileExistsError:
                    pass
    except Exception as _e:
        print("[warn] opt cache symlink:", _e)
    _BLOCK_TEX_CACHE = tight_dir
    if getattr(_mk_core, "TEX_CACHE_DIR", None) != tight_dir:
        _mk_core.TEX_CACHE_DIR = tight_dir
    if getattr(_mk_furn, "TEX_CACHE_DIR", None) != tight_dir:
        _mk_furn.TEX_CACHE_DIR = tight_dir
    if hasattr(_mk_furn, "_TEX_MAT_DEFS") and isinstance(_mk_furn._TEX_MAT_DEFS, dict):
        _mk_furn._TEX_MAT_DEFS.clear()
    return tight_dir


def _register_custom_materials(sc, block_key=None):
    mb = sc.mat_bank
    # 192px Poly Haven cap keeps each GLB compact and well below 2.20 MiB
    for sp in mb._tex_specs.values():
        if isinstance(sp, dict):
            sp["max_dim"] = min(int(sp.get("max_dim", 512)), 160)
    for name, rgb, rough, metal, spec in [
        ("SandstoneBuffDE", (0.76, 0.66, 0.50), 0.82, 0.0, 0.24),
        ("PlasterOchreDE", (0.82, 0.68, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.72, 0.63), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.80, 0.62, 0.56), 0.82, 0.0, 0.22),
        ("PlasterSlateBlueDE", (0.54, 0.62, 0.70), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.74, 0.74, 0.72), 0.86, 0.0, 0.22),
        ("RoofMetalLightDE", (0.66, 0.68, 0.70), 0.55, 0.30, 0.30),
        ("WhiteAccentDE", (0.95, 0.96, 0.97), 0.52, 0.0, 0.30),
        ("ConcretePadDE", (0.74, 0.75, 0.76), 0.88, 0.0, 0.22),
        ("RM_ZebraStripeDE", (0.90, 0.90, 0.88), 0.72, 0.0, 0.22),
        ("AwningRedDE", (0.60, 0.08, 0.08), 0.86, 0.0, 0.20),
        ("AwningBlueDE", (0.08, 0.24, 0.48), 0.86, 0.0, 0.20),
        ("AwningGreenDE", (0.08, 0.34, 0.16), 0.86, 0.0, 0.20),
        ("AwningOchreDE", (0.80, 0.56, 0.14), 0.86, 0.0, 0.20),
        ("TimberFenceDE", (0.42, 0.28, 0.16), 0.88, 0.0, 0.18),
        ("PlayPadRedDE", (0.54, 0.20, 0.16), 0.88, 0.0, 0.16),
        ("BasaltDarkDE", (0.085, 0.088, 0.094), 0.78, 0.0, 0.22),
        ("FasciaNeutralDE", (0.56, 0.58, 0.60), 0.64, 0.05, 0.26),
        ("KerbConcreteDE", (0.72, 0.72, 0.70), 0.88, 0.0, 0.20),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass
    # Cycle 5: alternate terracotta / slate roof shade variants (share existing normal/rough maps)
    try:
        _rc = dict(mb._tex_specs.get("roof_clay_de") or {})
        if _rc:
            mb._tex_specs["roof_clay_aged_de"] = dict(_rc, tint=(0.70, 0.48, 0.36), max_dim=144)
            mb._tex_specs["roof_clay_light_de"] = dict(_rc, tint=(0.99, 0.82, 0.62), max_dim=144)
        _rs = dict(mb._tex_specs.get("roof_slate_de") or {})
        if _rs:
            mb._tex_specs["roof_slate_dark_de"] = dict(_rs, tint=(0.60, 0.63, 0.70), max_dim=144)
            mb._tex_specs["roof_slate_blue_de"] = dict(_rs, tint=(0.62, 0.70, 0.82), max_dim=144)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def _tiles_for_block(all_tiles, bounds, pad_m=450.0):
    x0, x1, z0, z1 = bounds
    out = []
    for (ix, iz) in all_tiles:
        cx = (ix - 400) * 500.0 + 250.0
        cz = (iz - 400) * 500.0 + 250.0
        if cx + 250.0 >= x0 - pad_m and cx - 250.0 <= x1 + pad_m and cz + 250.0 >= z0 - pad_m and cz - 250.0 <= z1 + pad_m:
            out.append((ix, iz))
    return out or list(all_tiles)


def _select_and_dedupe(gt):
    raw = []
    for b in gt["buildings"]:
        cx, cz = float(b["cx"]), float(b["cz"])
        if not (WORLD_BOUNDS[0] + 0.2 <= cx <= WORLD_BOUNDS[1] - 0.2 and WORLD_BOUNDS[2] + 0.2 <= cz <= WORLD_BOUNDS[3] - 0.2):
            continue
        raw.append(b)
    raw.sort(key=lambda b: (
        0 if (b.get("name") or b.get("shop_name")) else 1,
        0 if str(b.get("id", "")).startswith("Building_") else 1,
        -float(b.get("height_m") or 0.0),
        -float(b.get("area_m2") or 0.0),
    ))
    kept = []
    for b in raw:
        if any(math.hypot(float(b["cx"]) - float(k["cx"]), float(b["cz"]) - float(k["cz"])) < 4.5 for k in kept):
            continue
        kept.append(b)
    return kept


def build_sector():
    gt = kbk.load_sector_gt(SECTOR_ID)
    all_tiles = [tuple(t) for t in gt["sector"]["tiles"]]
    kept = _select_and_dedupe(gt)
    print(f"[KS-088] kept GT buildings: {len(kept)} (LoD2: {sum(1 for b in kept if str(b.get('id','')).startswith('Building_'))})", flush=True)

    subblocks = [
        {"key": "n1", "id": "ks088_n1_gewerbe_west",
         "name": "KS-088 N1 Gewerbe West / Dresdener Strasse (Rewe / Bahr / SMA Parkhaus)",
         "bounds": (9600.0, 10065.0, -6700.0, -5940.0), "anchor": (9832.0, -6320.0),
         "lean": False, "detail_fn": _details_n1},
        {"key": "n2", "id": "ks088_n2_gewerbe_mitte",
         "name": "KS-088 N2 Gewerbe Mitte (Kasseler Werkstatt / Wyndham Garden / Cafe Del Sol)",
         "bounds": (10065.0, 10405.0, -6700.0, -5940.0), "anchor": (10235.0, -6320.0),
         "lean": False, "detail_fn": _details_n2},
        {"key": "n3", "id": "ks088_n3_eichwald_mitte_n",
         "name": "KS-088 N3 Gartenstadt Eichwald Mitte Nord",
         "bounds": (10405.0, 10680.0, -6700.0, -5940.0), "anchor": (10542.0, -6320.0),
         "lean": True, "detail_fn": _details_n3},
        {"key": "n4", "id": "ks088_n4_eichwald_ost_n",
         "name": "KS-088 N4 Gartenstadt Ost Nord / Wichtelbrunnenbad / Dahlheimer Weg",
         "bounds": (10680.0, 10979.2, -6700.0, -5940.0), "anchor": (10830.0, -6320.0),
         "lean": True, "detail_fn": _details_n4},
        {"key": "s1", "id": "ks088_s1_eichwald_west_s",
         "name": "KS-088 S1 Gartenstadt West Sued / Lasertag / Umbachsweg",
         "bounds": (9600.0, 10065.0, -5940.0, -5300.0), "anchor": (9832.0, -5620.0),
         "lean": True, "detail_fn": _details_s1},
        {"key": "s2", "id": "ks088_s2_eichwald_mitte_s",
         "name": "KS-088 S2 Gartenstadt Mitte Sued",
         "bounds": (10065.0, 10405.0, -5940.0, -5300.0), "anchor": (10235.0, -5620.0),
         "lean": False, "detail_fn": _details_s2},
        {"key": "s3", "id": "ks088_s3_kirche_schule_s",
         "name": "KS-088 S3 Jakobuskirche / Schule Am Eichwaeldchen / Turnhalle",
         "bounds": (10405.0, 10680.0, -5940.0, -5300.0), "anchor": (10542.0, -5620.0),
         "lean": False, "detail_fn": _details_s3},
        {"key": "s4", "id": "ks088_s4_eichwald_ost_s",
         "name": "KS-088 S4 Gartenstadt Ost Sued / Stellbergweg / Welleroder Strasse",
         "bounds": (10680.0, 10979.2, -5940.0, -5300.0), "anchor": (10830.0, -5620.0),
         "lean": True, "detail_fn": _details_s4},
    ]

    def block_of(cx, cz):
        for sb in subblocks:
            x0, x1, z0, z1 = sb["bounds"]
            if x0 <= cx < x1 and z0 <= cz < z1:
                return sb["key"]
        return None

    by_key = {sb["key"]: [] for sb in subblocks}
    for b in kept:
        k = block_of(float(b["cx"]), float(b["cz"]))
        if k:
            by_key[k].append(b)
    for k, lst in by_key.items():
        lst.sort(key=lambda b: (
            0 if (b.get("name") or b.get("shop_name")) else 1,
            0 if str(b.get("id", "")).startswith("Building_") else 1,
            -float(b.get("area_m2") or 0.0),
        ))

    scene_specs = []
    for sb in subblocks:
        key = sb["key"]
        x0, x1, z0, z1 = sb["bounds"]
        bounds = sb["bounds"]
        fit_bounds = (max(WORLD_BOUNDS[0], x0 - 6.0), min(WORLD_BOUNDS[1], x1 + 6.0),
                      max(WORLD_BOUNDS[2], z0 - 6.0), min(WORLD_BOUNDS[3], z1 + 6.0))
        _prepare_block_tex_cache(key)
        tiles = _tiles_for_block(all_tiles, bounds, pad_m=420.0)
        cx_a, cz_a = sb["anchor"]
        radius = round(math.hypot(x1 - x0, z1 - z0) * 0.62 + 90.0, 1)
        sc = MapScene(name=sb["id"], tiles=tiles, anchor_xz=(cx_a, cz_a), radius=radius,
                      mask_bounds=[x0, x1, z0, z1], cell_size=4.0)
        _register_custom_materials(sc, block_key=key)

        stats = {"blds": 0, "lod2_built": 0, "named_info": {}, "school_recs": [], "block_id": key, "box_recs": {}, "bounds": bounds}
        picked = by_key[key]
        for idx, bld in enumerate(picked):
            nm = (bld.get("name") or "").strip()
            is_lod2 = str(bld.get("id", "")).startswith("Building_")
            named = bool(nm or bld.get("shop_name"))
            bt_low = str(bld.get("building_type") or "").lower()
            try:
                rec = _build_compact_building(sc, bld, fit_bounds, idx, key, stats,
                                              lean=sb["lean"], is_lod2=is_lod2, named=named)
                if rec is not None:
                    stats["box_recs"][rec.get("box_id", f"{key}_b{idx:03d}")] = rec
                if rec is not None and bt_low == "school":
                    rec_s = dict(rec)
                    rec_s["id"] = bld.get("id")
                    rec_s["area"] = float(bld.get("area_m2") or 0.0)
                    stats["school_recs"].append(rec_s)
                if rec is not None and (named or bld.get("shop_name")):
                    nml = ((nm + " " + (bld.get("shop_name") or "")).strip()).lower()
                    stats["named_info"][nml] = rec
                    if "wichtelbrunnen" in nml:
                        _build_wichtelbrunnen_extras(sc, rec, stats)
            except Exception as e:
                print(f"[warn] {sb['id']} bld {idx} {bld.get('id')} failed: {e}")
        _emit_cycle4_block_extras(sc, stats, key)
        _add_named_signs(sc, stats)
        _emit_cycle5_block_extras(sc, stats, key)
        _emit_cycle6_block_extras(sc, stats, key)
        print(f"  [trig] {sb['id']}: tris={sc.mesh.triangle_count()} verts={len(sc.mesh.verts)} blds={stats['blds']}/{len(picked)} lod2={stats['lod2_built']}", flush=True)

        placed_trees = []
        sb["detail_fn"](sc, bounds, placed_trees, stats)
        _emit_cycle16_block_extras(sc, stats, key, placed_trees=placed_trees, bounds=bounds)
        # Ensure every native tree instance carries its species key so ksh registers the right
        # mixed tree_*_lod1.glb asset (MapScene.register_tree stores glb/id but no species field).
        for _te in sc.tree_instances:
            if "species" not in _te:
                _g = str(_te.get("glb", "tree_linden_lod1.glb"))
                _sp = _g.replace("tree_", "").replace("_lod1.glb", "").split("_")[0].lower()
                if _sp not in ("linden", "oak", "birch", "conifer", "broadleaf"):
                    _sp = "linden"
                _te["species"] = _sp
        print(f"  [after details] {sb['id']}: tris={sc.mesh.triangle_count()} verts={len(sc.mesh.verts)} trees={len(sc.tree_instances)} signs={stats.get('signs',0)} bays={stats.get('parking_bays',0)} cars={stats.get('parked_cars',0)} cont_hedges={stats.get('continuous_hedges',0)} fences={stats.get('garden_fences',0)} path_slabs={stats.get('church_path_slabs',0)} bikes={stats.get('schule_bikes',0)} islands={stats.get('c5_islands',0)} corrals={stats.get('c5_corrals',0)} pots={stats.get('c5_forecourt_pots',0)} cages={stats.get('c6_cages',0)} bikeracks={stats.get('c6_bike_racks',0)} gates={stats.get('c6_yard_gates',0)} awn={stats.get('c6_awnings',0)} roofx={stats.get('c6_roof_extras',0)} swings={stats.get('c6_school_wings',0)} gtrim={stats.get('c7_gable_trims',0)} mull={stats.get('c5_mullion_used',0)} n3signs={stats.get('c5_n3_signs',0)} nave={stats.get('c5_nave_gothic',False)} rose={stats.get('c5_rose_windows',0)} walls={stats.get('c16_walls',0)} stones={stats.get('c16_headstones',0)} c16b={stats.get('c16_benches',0)} c16p={stats.get('c16_planters',0)} c16s={stats.get('c16_stvo',0)} labels={stats.get('parking_labels')}", flush=True)

        glb_path = os.path.join(LANDMARKS_DIR, f"{sb['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{sb['id']}_manifest.json")
        ok, rep = sc.build_and_verify(glb_path, max_mib=2.10, out_manifest_json=manifest_path, raise_on_fail=False)
        size_mib = os.path.getsize(glb_path) / 1048576.0 if os.path.exists(glb_path) else 0.0
        print(f"[{sb['id']}] ok={ok} size={size_mib:.3f}MiB blds={stats['blds']}/{len(picked)} tris={sc.mesh.triangle_count()} "
              f"trees={len(sc.tree_instances)} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation_m')} "
              f"wheel={rep.get('wheel_sink_m')} curb={rep.get('wavy_curb_ok')}", flush=True)
        if not ok:
            print("  FAILURES:", rep.get("errors", [])[:8], "road:", (rep.get("road_hit_details") or [])[:4], flush=True)
        scene_specs.append({
            "scene": sc,
            "id": sb["id"],
            "name": sb["name"],
            "glb": glb_path,
            "report": rep,
            "extra_masks": [{"minX": x0, "maxX": x1, "minZ": z0, "maxZ": z1}],
        })

    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=gt["sector"].get("existing_landmark_ids", []))
    if isinstance(res, dict):
        print("register_sector_scenes:", {k: v for k, v in res.items() if k in ("ok", "n_entries", "n_trees", "n_masks", "overlaps", "total_masks", "count", "glbs", "trees", "mask_overlaps")}, flush=True)
    else:
        print("register_sector_scenes:", res, flush=True)


if __name__ == "__main__":
    build_sector()
