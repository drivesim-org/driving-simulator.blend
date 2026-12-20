#!/usr/bin/env python3
"""
KS-048 — Niederzwehren Zentrum / Maerchenviertel (Tier 2, Niederzwehren) — Cycle 5 Builder.

Cycle 5 upgrades:
- 16 balanced disjoint sub-block GLBs (every GLB <= 2.15 MiB headroom) with true `add_sidewalk`
  granite Hochbordstein curbs + 25 cm granite sett gutters + paver sidewalks along Frankfurter Str.,
  Bruder-Grimm-Str., Kirchplatz, Georg-Fladung-Str. & Dennhaeuser Str.
- Rich Maerchenviertel & historic Niederzwehren village fidelity: 3D Fachwerk jetties, diagonal
  Sträben & gable framing, flower boxes, carved wooden signs (Alte Wagnerei, Maerchenhaus 1/2,
  Kleinstes Haus, Schreinerei Bechstedt), village well, picket fences, Maerchenplatz timber sign.
- Matthäuskirche hero upgrades: custom pitched slate gable nave roof with ridge cresting, upper
  clerestory lancets, 8 copper spire seam ribs + copper orb + 4 corner pinnacles, pyramid apse roof,
  churchyard weathered headstones, benches & sandstone sign.
- Friedhof Niederzwehren: sandstone gate piers + wrought-iron double gate, crushed-gravel footpaths,
  wayside iron cross on sandstone base, roofed cemetery info board, lichen-tinted headstone palette.
- AWO-Altenzentrum courtyard depth: covered timber pergola/terrace awning, paved courtyard walk,
  courtyard-facing glazed entrances with canopies, bicycle racks & parked bikes, moved planters/benches.
- Frankfurter Strasse curve streetscape: 3 additional bespoke retail frontages (Korbacher Backstube,
  Dorf Cafe Niederzwehren, Buch & Kunst am Fronhof), sidewalk café bistro tables/chairs/parasols,
  galvanized bike hoops + parked bicycles, street-parked German vehicles (60+ verified flat cars)
  and customer parking bays.
- Grunnelbach valley: timber/concrete pedestrian footbridge (Grunnelbachsteg) with abutments,
  rounded cutwater pier, planked deck, twin railings & denser riparian ferns/shrubs.
- Landmark & street signage: Moebel Schaumann fascia + pylon, Mahmud Moschee plaque, Lighthouse,
  foliert.de, Elisabeth-Selbert-Haus, Schreibstift, Schick, Baeckerei Schaumburg + Kassel street signs.
- Hillside residential houses: varied window/shutter styles, entrance canopies, sectional steel
  garage doors (`GarageDoorSteelDE`) & flower boxes.
"""
import json
import math
import os
import random
import sys
import time

# Load Blender's bundled numpy & PIL BEFORE kbk injects venv paths
import numpy  # noqa: F401
import PIL  # noqa: F401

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
from mapkit.terrain_math import is_asphalt, sample_ground_y, sample_road_or_ground_y_safe

SECTOR_ID = "KS-048"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-048"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"

# ---------------------------------------------------------------------------
# Materials & authentic palette
# ---------------------------------------------------------------------------
BRIGHT_WALL_MATS = [
    "PlasterWhiteDE", "PlasterCreamBrightDE", "plaster_cream_de",
    "PlasterButterDE", "PlasterOchreLightDE", "PlasterRoseLightDE",
    "plaster_warm_de", "PlasterWhiteDE", "PlasterCreamBrightDE", "ConcreteLightDE",
]
MAERCHEN_WALL_MATS = [
    "PlasterCreamBrightDE", "PlasterSagePaleDE", "PlasterOchreWarmDE",
    "PlasterRoseWarmDE", "PlasterButterDE", "PlasterTerracottaWashDE",
    "PlasterCreamBrightDE", "PlasterWhiteDE", "PlasterSagePaleDE", "PlasterOchreWarmDE",
]
FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]

# Local Niederzwehren / Kassel shopfront names (used only on true retail/mixed corridor buildings)
LOCAL_SHOP_NAMES = [
    "CAFE NIEDERZWEHREN", "APOTHEKE AM FRONHOF", "KORBACHER BACKSTUBE",
    "HAARSTUDIO DENNHAEUSER", "PHYSIO NIEDERZWEHREN", "REISEWELT KASSEL",
    "OPTIK FRANKFURTER STR.", "BUCH & PAPIER KASSEL", "TEXTILHAUS KASSEL",
    "EISCAFE AM MAERCHENPLATZ", "MOBIL FUNK KASSEL", "BLUMEN FRONHOF",
]

# Cycle 4/5: bespoke Frankfurter Strasse curve street-level retail frontages
# (sign_text, awning_mat, bg_rgb, fg_rgb)
RETAIL_FRONTAGES = {
    "Building_DEHE06180000K70q": ("OPTIK FRANKFURTER STR.", "AwningNavyDE", (20, 44, 96), (248, 248, 244)),
    "Building_DEHE06180000K6YU": ("CAFE NIEDERZWEHREN", "AwningForestDE", (24, 74, 44), (248, 246, 236)),
    "Building_DEHE06180000K6YT": ("APOTHEKE AM FRONHOF", "AwningOchreDE", (146, 78, 18), (255, 252, 244)),
    "Building_DEHE06180000K70F": ("TEXTILHAUS KASSEL", "AwningBurgundyDE", (96, 24, 30), (250, 246, 236)),
    "Building_DEHE06180000K77D": ("CAFE ELISABETH", "AwningNavyDE", (22, 48, 98), (248, 248, 244)),
    # Cycle 5 additional curve frontages
    "Building_DEHE06180000K7a7": ("KORBACHER BACKSTUBE", "AwningBurgundyDE", (96, 24, 30), (250, 246, 236)),
    "way/44022287": ("DORF CAFE NIEDERZWEHREN", "AwningForestDE", (24, 74, 44), (248, 246, 236)),
    "way/231926586": ("BUCH & KUNST AM FRONHOF", "AwningNavyDE", (20, 44, 96), (248, 248, 244)),
}

# Verified asphalt-free, building-clear parked car spots per block (x, z, yaw_deg, style, rgb)
PARKED_CAR_PALETTE = [
    (192, 195, 198), (34, 38, 44), (134, 36, 34), (36, 68, 122), (212, 208, 196),
]
PARKED_CARS_BY_BLOCK = {
    "sw_maerchen_south": [
        (4439.0, -3662.0, 90.0, "wagon", (134, 36, 34)),
        (4455.0, -3666.0, 0.0, "sedan", (192, 195, 198)),
        (4463.0, -3686.0, 0.0, "van", (36, 68, 122)),
        (4447.0, -3682.0, 0.0, "sedan", (34, 38, 44)),
    ],
    "sw_maerchen_north": [
        (4419.0, -3560.0, 0.0, "sedan", (212, 208, 196)),
        (4423.0, -3548.0, 0.0, "wagon", (36, 68, 122)),
        (4483.0, -3520.0, 0.0, "sedan", (134, 36, 34)),
        (4499.0, -3572.0, 0.0, "van", (192, 195, 198)),
    ],
    "w_center": [
        (4415.0, -3431.0, 90.0, "wagon", (192, 195, 198)),
        (4427.0, -3463.0, 0.0, "sedan", (34, 38, 44)),
        (4447.0, -3483.0, 0.0, "van", (212, 208, 196)),
        (4419.0, -3327.0, 90.0, "sedan", (134, 36, 34)),
    ],
    "nw_res": [
        (4415.0, -3190.0, 0.0, "sedan", (36, 68, 122)),
        (4415.0, -3122.0, 0.0, "wagon", (192, 195, 198)),
        (4419.0, -3166.0, 0.0, "sedan", (134, 36, 34)),
        (4427.0, -3218.0, 0.0, "van", (212, 208, 196)),
    ],
    "b3_sparkasse": [
        (4638.0, -3638.0, 0.0, "sedan", (192, 195, 198)),
        (4650.0, -3622.0, 0.0, "wagon", (36, 68, 122)),
        (4678.0, -3674.0, 90.0, "sedan", (134, 36, 34)),
        (4686.0, -3630.0, 0.0, "van", (212, 208, 196)),
    ],
    "b3_awo_west": [
        (4566.0, -3550.0, 0.0, "sedan", (192, 195, 198)),
        (4578.0, -3562.0, 0.0, "wagon", (34, 38, 44)),
        (4586.0, -3554.0, 0.0, "sedan", (134, 36, 34)),
        (4598.0, -3582.0, 90.0, "van", (36, 68, 122)),
    ],
    "b3_awo_east": [
        (4658.0, -3584.0, 90.0, "sedan", (192, 195, 198)),
        (4634.0, -3592.0, 90.0, "wagon", (134, 36, 34)),
        (4658.0, -3608.0, 90.0, "van", (212, 208, 196)),
    ],
    "b3_curve_north": [
        (4538.0, -3514.0, 0.0, "sedan", (34, 38, 44)),
        (4554.0, -3526.0, 0.0, "wagon", (192, 195, 198)),
        (4566.0, -3530.0, 0.0, "sedan", (36, 68, 122)),
        (4590.0, -3518.0, 0.0, "van", (212, 208, 196)),
    ],
    "mitte_kirche": [
        (4614.0, -3439.0, 0.0, "sedan", (192, 195, 198)),
        (4626.0, -3463.0, 90.0, "wagon", (36, 68, 122)),
        (4682.0, -3423.0, 90.0, "sedan", (134, 36, 34)),
        (4690.0, -3431.0, 0.0, "van", (212, 208, 196)),
    ],
    "mitte_friedhof": [
        (4530.0, -3330.0, 0.0, "sedan", (192, 195, 198)),
        (4542.0, -3338.0, 90.0, "wagon", (34, 38, 44)),
        (4554.0, -3410.0, 0.0, "sedan", (134, 36, 34)),
        (4566.0, -3390.0, 0.0, "van", (212, 208, 196)),
    ],
    "north_res": [
        (4530.0, -3246.0, 0.0, "sedan", (36, 68, 122)),
        (4530.0, -3086.0, 0.0, "wagon", (192, 195, 198)),
        (4538.0, -3186.0, 0.0, "sedan", (134, 36, 34)),
        (4542.0, -3062.0, 90.0, "van", (212, 208, 196)),
    ],
    "ost_sw": [
        (4758.0, -3566.0, 90.0, "sedan", (192, 195, 198)),
        (4770.0, -3594.0, 0.0, "wagon", (36, 68, 122)),
        (4778.0, -3558.0, 90.0, "sedan", (134, 36, 34)),
        (4786.0, -3550.0, 0.0, "van", (212, 208, 196)),
    ],
    "ost_se": [
        (4955.0, -3666.0, 90.0, "sedan", (34, 38, 44)),
        (4955.0, -3606.0, 0.0, "wagon", (192, 195, 198)),
        (4959.0, -3686.0, 0.0, "sedan", (134, 36, 34)),
        (4963.0, -3638.0, 0.0, "van", (36, 68, 122)),
    ],
    "ost_mw": [
        (4750.0, -3374.0, 0.0, "sedan", (192, 195, 198)),
        (4754.0, -3270.0, 0.0, "wagon", (34, 38, 44)),
        (4762.0, -3298.0, 0.0, "sedan", (134, 36, 34)),
        (4774.0, -3298.0, 90.0, "van", (212, 208, 196)),
    ],
    "ost_me": [
        (5005.0, -3290.0, 0.0, "sedan", (36, 68, 122)),
        (5013.0, -3302.0, 0.0, "wagon", (192, 195, 198)),
        (5025.0, -3298.0, 0.0, "sedan", (134, 36, 34)),
        (5072.0, -3456.0, 90.0, "van", (212, 208, 196)),
    ],
    "ost_north": [
        (4754.0, -3134.0, 0.0, "sedan", (192, 195, 198)),
        (4754.0, -3106.0, 90.0, "wagon", (36, 68, 122)),
        (4758.0, -3238.0, 0.0, "sedan", (134, 36, 34)),
        (4774.0, -3222.0, 90.0, "van", (212, 208, 196)),
    ],
}


def register_extra_mats(scene):
    mb = scene.mat_bank
    # Bright authentic Niederzwehren plaster palette (linear RGB)
    mb.register_solid_mat("PlasterWhiteDE", (0.86, 0.85, 0.81), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterCreamBrightDE", (0.85, 0.79, 0.65), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterButterDE", (0.88, 0.79, 0.46), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterOchreLightDE", (0.82, 0.68, 0.42), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterRoseLightDE", (0.82, 0.67, 0.58), 0.82, 0.0, 0.22)
    mb.register_solid_mat("SparkasseWhiteDE", (0.88, 0.88, 0.86), 0.72, 0.0, 0.28)
    mb.register_solid_mat("SparkasseRedDE", (0.62, 0.06, 0.07), 0.45, 0.15, 0.42)
    mb.register_solid_mat("SandstoneBuffDE", (0.72, 0.63, 0.49), 0.82, 0.0, 0.25)
    mb.register_solid_mat("SandstoneDarkDE", (0.55, 0.47, 0.36), 0.84, 0.0, 0.22)
    mb.register_solid_mat("TimberFrameDarkDE", (0.28, 0.17, 0.11), 0.84, 0.0, 0.18)
    mb.register_solid_mat("TimberFrameWarmDE", (0.42, 0.27, 0.16), 0.80, 0.0, 0.22)
    mb.register_solid_mat("ConcreteLightDE", (0.70, 0.70, 0.68), 0.86, 0.0, 0.22)
    mb.register_solid_mat("ConcreteCulvertDE", (0.58, 0.57, 0.54), 0.88, 0.0, 0.20)
    mb.register_solid_mat("CopperPatinaDE", (0.24, 0.46, 0.36), 0.72, 0.25, 0.25)
    mb.register_solid_mat("MosqueGreenDomeDE", (0.10, 0.44, 0.28), 0.52, 0.32, 0.34)
    mb.register_solid_mat("SlateRoofDarkDE", (0.17, 0.19, 0.23), 0.78, 0.0, 0.22)
    mb.register_solid_mat("GoldCrossDE", (0.86, 0.68, 0.22), 0.32, 0.88, 0.50)
    mb.register_solid_mat("ClockFaceDE", (0.93, 0.90, 0.80), 0.45, 0.05, 0.35)
    mb.register_solid_mat("ClockHandDE", (0.08, 0.08, 0.09), 0.45, 0.60, 0.35)
    mb.register_solid_mat("StainedGlassDE", (0.20, 0.30, 0.52), 0.26, 0.16, 0.46)
    mb.register_solid_mat("StainedGlassWarmDE", (0.52, 0.30, 0.15), 0.28, 0.10, 0.42)
    mb.register_solid_mat("RedSteelDE", (0.46, 0.12, 0.10), 0.50, 0.40, 0.30)
    mb.register_solid_mat("FeuerwehrRedDE", (0.58, 0.07, 0.06), 0.44, 0.22, 0.38)
    mb.register_solid_mat("GalvSteelDE", (0.58, 0.60, 0.63), 0.42, 0.72, 0.38)
    mb.register_solid_mat("RM_TramRailSteel", (0.30, 0.31, 0.33), 0.32, 0.88, 0.50)
    mb.register_solid_mat("RM_WhiteStripeDE", (0.90, 0.90, 0.88), 0.72, 0.0, 0.20)
    mb.register_solid_mat("CatenaryMastGreenDE", (0.17, 0.25, 0.19), 0.55, 0.35, 0.28)
    mb.register_solid_mat("CatenaryWireSteelDE", (0.16, 0.17, 0.18), 0.45, 0.65, 0.30)
    mb.register_solid_mat("PlatformTactileYellowDE", (0.82, 0.64, 0.08), 0.62, 0.05, 0.30)
    mb.register_solid_mat("WaterGrunnelbachDE", (0.10, 0.19, 0.21), 0.14, 0.05, 0.55)
    mb.register_solid_mat("KVGBlueDE", (0.05, 0.20, 0.52), 0.40, 0.15, 0.32)
    mb.register_solid_mat("RibbedFoamDE", (0.70, 0.70, 0.68), 0.86, 0.0, 0.18)
    # Cycle 4 bespoke materials
    mb.register_solid_mat("StoneWeatheredDE", (0.40, 0.39, 0.36), 0.88, 0.0, 0.18)
    mb.register_solid_mat("SlateAnthraciteDE", (0.11, 0.12, 0.14), 0.76, 0.0, 0.24)
    mb.register_solid_mat("MossyBasaltDE", (0.15, 0.19, 0.14), 0.88, 0.0, 0.18)
    mb.register_solid_mat("WetSandstoneBankDE", (0.31, 0.27, 0.21), 0.74, 0.0, 0.25)
    mb.register_solid_mat("BasaltWetDarkDE", (0.10, 0.11, 0.12), 0.70, 0.0, 0.25)
    mb.register_solid_mat("OakSlatDE", (0.30, 0.20, 0.12), 0.80, 0.0, 0.20)
    mb.register_solid_mat("BrassDoorDE", (0.64, 0.46, 0.15), 0.36, 0.82, 0.45)
    mb.register_solid_mat("AwningBurgundyDE", (0.38, 0.05, 0.06), 0.84, 0.0, 0.18)
    mb.register_solid_mat("AwningNavyDE", (0.05, 0.12, 0.30), 0.84, 0.0, 0.18)
    mb.register_solid_mat("AwningForestDE", (0.06, 0.24, 0.11), 0.84, 0.0, 0.18)
    mb.register_solid_mat("AwningOchreDE", (0.58, 0.32, 0.06), 0.84, 0.0, 0.18)
    mb.register_solid_mat("DisplayInteriorWarmDE", (0.42, 0.34, 0.24), 0.65, 0.05, 0.28)
    # Cycle 5 materials
    mb.register_solid_mat("LichenStoneDE", (0.40, 0.43, 0.33), 0.88, 0.0, 0.18)
    mb.register_solid_mat("RedSandstoneHeadstoneDE", (0.48, 0.32, 0.25), 0.86, 0.0, 0.18)
    mb.register_solid_mat("GraniteHeadstoneDE", (0.30, 0.31, 0.33), 0.82, 0.0, 0.22)
    mb.register_solid_mat("GravelPathDE", (0.56, 0.53, 0.46), 0.92, 0.0, 0.18)
    mb.register_solid_mat("CafeUmbrellaCreamDE", (0.82, 0.77, 0.62), 0.85, 0.0, 0.18)
    mb.register_solid_mat("FlowerRedDE", (0.58, 0.08, 0.08), 0.82, 0.0, 0.18)
    mb.register_solid_mat("FlowerPinkDE", (0.68, 0.22, 0.38), 0.82, 0.0, 0.18)
    mb.register_solid_mat("BikeFrameBlueDE", (0.08, 0.22, 0.46), 0.42, 0.55, 0.34)
    mb.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), 0.84, 0.0, 0.18)
    mb.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), 0.28, 0.82, 0.45)
    # Cycle 6 materials: distinct Maerchenviertel warm plaster tones, shutters, bronze plaques, lanterns & flower beds
    mb.register_solid_mat("PlasterSagePaleDE", (0.52, 0.62, 0.46), 0.84, 0.0, 0.20)
    mb.register_solid_mat("PlasterOchreWarmDE", (0.78, 0.60, 0.28), 0.84, 0.0, 0.20)
    mb.register_solid_mat("PlasterRoseWarmDE", (0.78, 0.54, 0.48), 0.84, 0.0, 0.20)
    mb.register_solid_mat("PlasterTerracottaWashDE", (0.72, 0.46, 0.34), 0.84, 0.0, 0.20)
    mb.register_solid_mat("ShutterGreenDE", (0.10, 0.23, 0.13), 0.74, 0.0, 0.22)
    mb.register_solid_mat("ShutterWoodDE", (0.34, 0.21, 0.12), 0.78, 0.0, 0.20)
    mb.register_solid_mat("ShutterSlateDE", (0.18, 0.21, 0.25), 0.72, 0.0, 0.24)
    mb.register_solid_mat("BronzePlaqueDE", (0.26, 0.21, 0.12), 0.42, 0.72, 0.44)
    mb.register_solid_mat("BronzePlaqueDarkDE", (0.14, 0.11, 0.065), 0.50, 0.62, 0.36)
    mb.register_solid_mat("LanternAmberDE", (0.92, 0.68, 0.24), 0.28, 0.08, 0.48)
    mb.register_solid_mat("HillMeadowGreenDE", (0.15, 0.28, 0.12), 0.88, 0.0, 0.18)
    mb.register_solid_mat("FlowerWhiteDE", (0.86, 0.84, 0.78), 0.82, 0.0, 0.20)
    mb.register_solid_mat("FlowerYellowDE", (0.86, 0.68, 0.10), 0.82, 0.0, 0.18)
    mb.register_solid_mat("SafetyYellowDE", (0.84, 0.62, 0.06), 0.48, 0.12, 0.34)
    mb.register_solid_mat("SoilBedDE", (0.20, 0.14, 0.09), 0.94, 0.0, 0.12)
    # Cycle 7 materials: Buecherpilz landmark, solar PV, granite bollards, pathway lights & memorial basin
    mb.register_solid_mat("BuecherpilzRedDE", (0.78, 0.14, 0.05), 0.62, 0.0, 0.24)
    mb.register_solid_mat("BuecherpilzCapDE", (0.94, 0.62, 0.05), 0.55, 0.0, 0.28)
    mb.register_solid_mat("BuecherBlueDE", (0.06, 0.22, 0.55), 0.65, 0.0, 0.22)
    mb.register_solid_mat("SolarPanelBlueDE", (0.035, 0.085, 0.22), 0.22, 0.55, 0.48)
    mb.register_solid_mat("GraniteBollardDE", (0.42, 0.41, 0.39), 0.86, 0.0, 0.20)
    mb.register_solid_mat("PondWaterDE", (0.08, 0.16, 0.18), 0.12, 0.05, 0.62)
    # Cycle 8 materials: terracotta balcony/patio pots, shopping cart steel accents & winter/porch trims
    mb.register_solid_mat("TerracottaPotDE", (0.58, 0.24, 0.11), 0.84, 0.0, 0.18)
    mb.register_solid_mat("CartHandleRedDE", (0.66, 0.10, 0.08), 0.46, 0.20, 0.34)
    # Cycle 10 materials: RM yellow loading-zone floor hatch
    mb.register_solid_mat("RM_HatchYellowDE", (0.84, 0.62, 0.05), 0.72, 0.0, 0.26)
    mb.register_solid_mat("RM_DisabledBlueDE", (0.05, 0.22, 0.62), 0.68, 0.0, 0.24)
    # Subtle terracotta / weathered clay roof tile variants for hillside houses
    if "roof_clay_terracotta_de" not in mb._tex_specs:
        mb._tex_specs["roof_clay_terracotta_de"] = {
            "diff": "clay_roof_tiles_02_diff.jpg",
            "nor": "clay_roof_tiles_02_nor.jpg",
            "rough": "clay_roof_tiles_02_rough.jpg",
            "tint": (0.96, 0.64, 0.48),
            "roughness": 0.80,
            "metallic": 0.0,
            "nor_strength": 0.85,
            "max_dim": 256,
        }
    if "roof_clay_weathered_de" not in mb._tex_specs:
        mb._tex_specs["roof_clay_weathered_de"] = {
            "diff": "clay_roof_tiles_02_diff.jpg",
            "nor": "clay_roof_tiles_02_nor.jpg",
            "rough": "clay_roof_tiles_02_rough.jpg",
            "tint": (0.74, 0.62, 0.55),
            "roughness": 0.84,
            "metallic": 0.0,
            "nor_strength": 0.85,
            "max_dim": 256,
        }


# ---------------------------------------------------------------------------
# Math / geometry helpers
# ---------------------------------------------------------------------------
def poly_signed_area(pts):
    n = len(pts)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    if not pts:
        return (0.0, 0.0)
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def ensure_ccw(pts):
    if poly_signed_area(pts) < 0.0:
        return list(reversed(pts))
    return list(pts)


def shrink_toward_centroid(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def _covers_asphalt(scene, x, z, pad=0.9):
    f = scene.fsb
    if is_asphalt(f, x, z):
        return True
    if pad <= 0.0:
        return False
    for ox, oz in (
        (pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
        (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
        (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7),
    ):
        if is_asphalt(f, x + ox, z + oz):
            return True
    return False


def is_clear_of_asphalt(scene, wx, wz, pad=1.0):
    for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad), (pad, pad), (-pad, -pad), (pad, -pad), (-pad, pad)):
        if is_asphalt(scene.fsb, wx + ox, wz + oz):
            return False
    return True


def safe_footprint(scene, pts, min_area=18.0, pad=1.25):
    """Ensure footprint edges never touch GM_ASPHALT; shrink toward centroid if needed."""
    pts = ensure_ccw(pts)
    if len(pts) < 3:
        return None
    if abs(poly_signed_area(pts)) < min_area:
        return None
    cur = pts
    for fac in (1.0, 0.98, 0.95, 0.92, 0.89, 0.86, 0.83, 0.80, 0.77, 0.74, 0.70, 0.66, 0.62, 0.58, 0.54):
        test = shrink_toward_centroid(cur, fac)
        if abs(poly_signed_area(test)) < min_area:
            return None
        ok = True
        for i in range(len(test)):
            a = test[i]
            b = test[(i + 1) % len(test)]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 0.9)))
            for k in range(ns + 1):
                t = k / float(ns)
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t
                if _covers_asphalt(scene, x, z, pad=pad):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            cx, cz = poly_centroid(test)
            if not _covers_asphalt(scene, cx, cz, pad=pad):
                return test
    return None


def reduce_polygon(pts, max_edges=10, min_edge=0.45):
    """Deduplicate, strip near-collinear points, then reduce by smallest-ear until <= max_edges."""
    out = []
    for p in pts:
        q = (float(p[0]), float(p[1]))
        if not out or math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) >= min_edge:
            out.append(q)
    if len(out) >= 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < min_edge:
        out.pop()
    if len(out) < 3:
        return []
    out = ensure_ccw(out)
    changed = True
    while changed and len(out) > 4:
        changed = False
        n = len(out)
        for i in range(n):
            a, b, c = out[(i - 1) % n], out[i], out[(i + 1) % n]
            acx, acz = c[0] - a[0], c[1] - a[1]
            lac = math.hypot(acx, acz) or 1.0
            dist = abs((b[0] - a[0]) * acz - (b[1] - a[1]) * acx) / lac
            if dist < 0.38:
                out.pop(i)
                changed = True
                break
    while len(out) > max_edges:
        n = len(out)
        best_i, best_a = None, 1e18
        for i in range(n):
            a, b, c = out[(i - 1) % n], out[i], out[(i + 1) % n]
            ar = abs(0.5 * ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])))
            if ar < best_a:
                best_a, best_i = ar, i
        if best_i is None:
            break
        out.pop(best_i)
    return out


def faithful_footprint(pts, max_edges=10):
    """Preserve concave/L-shaped OSM polygons faithfully; only use oriented rect if truly near-rectangular."""
    cleaned = reduce_polygon(pts, max_edges=14)
    if len(cleaned) < 3:
        return []
    if len(cleaned) <= 8:
        return cleaned
    a0 = abs(poly_signed_area(cleaned))
    try:
        rect, _ = kbk.oriented_rect_from_poly(cleaned)
        rect = [(float(p[0]), float(p[1])) for p in rect]
    except Exception:
        return reduce_polygon(cleaned, max_edges=max_edges)
    a1 = abs(poly_signed_area(rect))
    if a0 > 1.0 and a1 <= 1.12 * a0:
        max_out = 0.0
        for rx, rz in rect:
            dmin = 1e9
            for i in range(len(cleaned)):
                ax_, az_ = cleaned[i]
                bx_, bz_ = cleaned[(i + 1) % len(cleaned)]
                vx, vz = bx_ - ax_, bz_ - az_
                L2 = vx * vx + vz * vz or 1.0
                t = max(0.0, min(1.0, ((rx - ax_) * vx + (rz - az_) * vz) / L2))
                dmin = min(dmin, math.hypot(rx - (ax_ + vx * t), rz - (az_ + vz * t)))
            max_out = max(max_out, dmin)
        if max_out <= 1.8:
            return rect
    return reduce_polygon(cleaned, max_edges=max_edges)


def dedup_gt_buildings(buildings):
    """Collapse identical-polygon LoD2/OSM duplicates, keeping the most faithful/tallest entry per polygon."""
    groups = {}
    order = []
    for b in buildings:
        sig = tuple(sorted((round(float(p[0]), 1), round(float(p[1]), 1)) for p in b["polygon_world"]))
        if sig not in groups:
            groups[sig] = []
            order.append(sig)
        groups[sig].append(b)
    out = []
    for sig in order:
        grp = groups[sig]
        if len(grp) == 1:
            out.append(grp[0])
            continue
        pa = abs(poly_signed_area(grp[0]["polygon_world"]))

        def _score(b):
            nm = 1 if b.get("name") else 0
            sh = 1 if b.get("shop_name") else 0
            area_b = float(b.get("area_m2") or 0.0)
            real_part = 1 if area_b >= 0.22 * pa else 0
            return (nm, sh, real_part, min(area_b, pa), float(b.get("height_m") or 0.0))

        out.append(max(grp, key=_score))
    return out


# ---------------------------------------------------------------------------
# Low-level mesh emitters
# ---------------------------------------------------------------------------
def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat)


def add_world_cyl(scene, wx, wz, y0, y1, radius, mat, segs=12, cap_top=True):
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    scene.mesh.add_cylinder_world(wx - ax, -(wz - az), y0 - ay, y1 - ay, radius, mat, segs=segs, cap_top=cap_top)


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners_w = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners_w.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    lb = [scene.to_local(cx_, ybot, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, ytop, cz_) for cx_, cz_ in corners_w]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    scene.mesh.add_quad_auto_uv(lb[0], lb[1], lb[2], lb[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)


def add_sloped_cap(scene, wx, wy, wz, yaw, dx, dz, rise, mat):
    """Sloped stone weathering cap (buttress / wall pier). Base at wy, ridge at wy+rise."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5

    def wpt(lx, ly, lz):
        return (wx + lx * ca - lz * sa, ly, wz + lx * sa + lz * ca)

    # Base 4 corners at wy; ridge along local X (dx) at wy+rise, lz=0
    b0 = wpt(-hx, wy, -hz)
    b1 = wpt(hx, wy, -hz)
    b2 = wpt(hx, wy, hz)
    b3 = wpt(-hx, wy, hz)
    r0 = wpt(-hx, wy + rise, 0.0)
    r1 = wpt(hx, wy + rise, 0.0)
    lb = [scene.to_local(*p) for p in (b0, b1, b2, b3)]
    lr = [scene.to_local(*p) for p in (r0, r1)]
    # Two sloping faces + two triangular gable ends
    scene.mesh.add_quad_auto_uv(lb[0], lb[1], lr[1], lr[0], mat)
    scene.mesh.add_quad_auto_uv(lb[2], lb[3], lr[0], lr[1], mat)
    for q in ((lb[1], lb[2], lr[1]), (lb[3], lb[0], lr[0])):
        idxs = [scene.mesh.add_vert(*p) for p in q]
        scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (0.5, 1)], smooth=False)


def add_angled_louver_stack(scene, wx, wy, wz, yaw, width, n_slats, pitch, slat_depth=0.14, mat="OakSlatDE"):
    """Individual angled oak/slate louver slats inside a belfry opening."""
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux  # perpendicular (outward/inward)
    hw = width * 0.5
    for i in range(n_slats):
        yy = wy + i * pitch
        # Slanted baffle: outer edge lower, inner edge higher
        p_out_lo = (wx - nx * slat_depth * 0.5 - ux * hw, yy, wz - nz * slat_depth * 0.5 - uz * hw)
        p_out_hi = (wx - nx * slat_depth * 0.5 + ux * hw, yy, wz - nz * slat_depth * 0.5 + uz * hw)
        p_in_hi = (wx + nx * slat_depth * 0.5 + ux * hw, yy + 0.085, wz + nz * slat_depth * 0.5 + uz * hw)
        p_in_lo = (wx + nx * slat_depth * 0.5 - ux * hw, yy + 0.085, wz + nz * slat_depth * 0.5 - uz * hw)
        lp = [scene.to_local(*p) for p in (p_out_lo, p_out_hi, p_in_hi, p_in_lo)]
        for quad in ((lp[0], lp[1], lp[2], lp[3]), (lp[1], lp[0], lp[3], lp[2])):
            idxs = [scene.mesh.add_vert(*pt) for pt in quad]
            scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def add_wire_segment(scene, x0, y0, z0, x1, y1, z1, mat, thick=0.026):
    """Thin 3D wire bar from (x0,y0,z0) to (x1,y1,z1)."""
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 0.05:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    # perpendicular vector 1 (horizontal)
    hx, hz = -uz, ux
    hl = math.hypot(hx, hz) or 1.0
    ax_, az_ = hx / hl * thick, hz / hl * thick
    # cross(u, a1) for perpendicular 2
    cx_ = uy * az_ - uz * 0.0
    cy_ = uz * ax_ - ux * az_
    cz_ = ux * 0.0 - uy * ax_
    cL = math.sqrt(cx_ * cx_ + cy_ * cy_ + cz_ * cz_) or 1.0
    cx_, cy_, cz_ = cx_ / cL * thick, cy_ / cL * thick, cz_ / cL * thick

    def ring(x, y, z):
        return [
            (x + ax_ + cx_, y + cy_, z + az_ + cz_),
            (x - ax_ + cx_, y + cy_, z - az_ + cz_),
            (x - ax_ - cx_, y - cy_, z - az_ - cz_),
            (x + ax_ - cx_, y - cy_, z + az_ - cz_),
        ]

    r0 = ring(x0, y0, z0)
    r1 = ring(x1, y1, z1)
    l0 = [scene.to_local(*p) for p in r0]
    l1 = [scene.to_local(*p) for p in r1]
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(l0[i], l0[j], l1[j], l1[i], mat)


def add_hedge_custom(scene, pts_xz, height=1.05, width=0.85, seed=42):
    """Grounded organic alpha-MASK hedge: buried core + leaf cards with buried bottoms."""
    if len(pts_xz) < 2:
        return
    rng = random.Random(int(seed))
    samples = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / 1.35)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    for wx, wz in samples:
        if not is_clear_of_asphalt(scene, wx, wz, pad=0.85):
            continue
        gy = sample_ground_y(scene.fsb, wx, wz)
        add_world_box(
            scene, wx - width * 0.26, gy - 0.65, wz - width * 0.26,
            wx + width * 0.26, gy + height * 0.58, wz + width * 0.26, "BotanicalLeafDarkDE",
        )
        for _ in range(2):
            ang = rng.uniform(0, math.pi)
            dx_, dz_ = math.cos(ang), math.sin(ang)
            hw = width * rng.uniform(0.55, 0.76)
            ht_bot = gy - 0.35
            ht_top = gy + height * rng.uniform(0.90, 1.10)
            cx_ = wx + rng.uniform(-0.1, 0.1)
            cz_ = wz + rng.uniform(-0.1, 0.1)
            p0 = (cx_ - dx_ * hw, ht_bot, cz_ - dz_ * hw)
            p1 = (cx_ + dx_ * hw, ht_bot, cz_ + dz_ * hw)
            p2 = (cx_ + dx_ * hw * 0.85, ht_top, cz_ + dz_ * hw * 0.85)
            p3 = (cx_ - dx_ * hw * 0.85, ht_top, cz_ - dz_ * hw * 0.85)
            lpts = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
            idxs = [scene.mesh.add_vert(*p) for p in lpts]
            scene.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
            idxs2 = [scene.mesh.add_vert(*p) for p in (p1, p0, p3, p2)]
            scene.mesh.add_face(idxs2, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def add_polyline_slab(scene, pts_xz, width, y_offset, thickness, mat, step=2.0, avoid_asphalt=True, pad_asph=0.2):
    """Grounded flat slab ribbon following polyline, avoiding GM_ASPHALT."""
    if len(pts_xz) < 2:
        return
    samples = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        seglen = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(seglen / step)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    if len(samples) < 2:
        return
    left, right = [], []
    for idx, (wx, wz) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(len(samples) - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        hw = width * 0.5
        lx, lz = wx + nx * hw, wz + nz * hw
        rx, rz = wx - nx * hw, wz - nz * hw
        gy = sample_ground_y(scene.fsb, wx, wz)
        if abs(sample_ground_y(scene.fsb, lx, lz) - gy) > 0.22 or abs(sample_ground_y(scene.fsb, rx, rz) - gy) > 0.22:
            continue
        ly = sample_ground_y(scene.fsb, lx, lz) + y_offset
        ry = sample_ground_y(scene.fsb, rx, rz) + y_offset
        left.append((lx, ly, lz))
        right.append((rx, ry, rz))

    def _safe_xz(px, pz):
        if not avoid_asphalt:
            return True
        if is_asphalt(scene.fsb, px, pz):
            return False
        if pad_asph > 0:
            for ox, oz in ((pad_asph, 0), (-pad_asph, 0), (0, pad_asph), (0, -pad_asph)):
                if is_asphalt(scene.fsb, px + ox, pz + oz):
                    return False
        return True

    for i in range(len(left) - 1):
        if avoid_asphalt:
            if not (_safe_xz(left[i][0], left[i][2]) and _safe_xz(right[i][0], right[i][2]) and
                    _safe_xz(left[i + 1][0], left[i + 1][2]) and _safe_xz(right[i + 1][0], right[i + 1][2])):
                continue
        p0 = scene.to_local(*left[i])
        p1 = scene.to_local(*right[i])
        p2 = scene.to_local(*right[i + 1])
        p3 = scene.to_local(*left[i + 1])
        scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, force_up=True)
        for a, b in ((left[i], left[i + 1]), (right[i + 1], right[i])):
            la = scene.to_local(*a)
            lb = scene.to_local(*b)
            la_b = (la[0], la[1], la[2] - thickness)
            lb_b = (lb[0], lb[1], lb[2] - thickness)
            scene.mesh.add_quad_auto_uv(la_b, lb_b, lb, la, mat)


# ---------------------------------------------------------------------------
# Fast 3D proud-framed window (crisp, un-decimated)
# ---------------------------------------------------------------------------
def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat, style="casement", y_ground_base=None, simple=False, arched=False):
    """Crisp 3D proud-framed German window with glass, frame, sill, optional mullion/raffstore/arch."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(*pt(u_a, y_a, d))
        lb = scene.to_local(*pt(u_b, y_a, d))
        lc = scene.to_local(*pt(u_b, y_b, d))
        ld = scene.to_local(*pt(u_a, y_b, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        onx, ony = nx, -nz
        pts = (la, lb, lc, ld) if cnx * onx + cny * ony >= 0.0 else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    # Grounded hidden spine connecting glass bottom-left to wall base (occluded inside wall)
    if y_ground_base is not None and wy0 - y_ground_base < 14.0 and not simple:
        yb = y_ground_base
        a_gl = scene.to_local(*pt(u0 + 0.01, y0, 0.025))
        b_in = scene.to_local(*pt(u0 + 0.01, y0, -0.05))
        c_in = scene.to_local(*pt(u0 + 0.01, yb, -0.05))
        d_in = scene.to_local(*pt(u0 + 0.06, yb, -0.05))
        e_top = scene.to_local(*pt(u0 + 0.06, y0, -0.05))
        f_back = scene.to_local(*pt(u0 + 0.06, y0, 0.025))
        scene.mesh.add_quad_auto_uv(a_gl, b_in, c_in, d_in, wall_mat)
        scene.mesh.add_quad_auto_uv(a_gl, d_in, e_top, f_back, wall_mat)

    # 1) Glass pane
    quad(u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
    # 4) Projecting sill
    quad(u0 - 0.07, u1 + 0.07, y0 - 0.10, y0 - 0.055, 0.12, frame_mat)
    if simple:
        # Lightweight distant/side-face window: glass (atlas has built-in frame border) + sill + lintel
        quad(u0, u1, y1 - 0.08, y1, 0.055, frame_mat)
        return
    # 2) 3D frame strips
    fw = 0.085
    fd = 0.075
    quad(u0, u0 + fw, y0, y1, fd, frame_mat)
    quad(u1 - fw, u1, y0, y1, fd, frame_mat)
    quad(u0, u1, y1 - fw, y1, fd, frame_mat)
    quad(u0, u1, y0, y0 + fw, fd, frame_mat)
    # 3) Center mullion & transom
    if style != "simple":
        um = uc
        quad(um - 0.035, um + 0.035, y0 + fw, y1 - fw, 0.065, frame_mat)
        if style == "ribbon":
            quad(u0 + fw, u1 - fw, y0 + wh * 0.42, y0 + wh * 0.42 + 0.06, 0.062, frame_mat)
    if style == "raffstore":
        quad(u0 + fw, u1 - fw, y1 - wh * 0.24, y1 - fw, 0.045, "RedSteelDE")
        quad(u0 - 0.05, u1 + 0.05, y1, y1 + 0.18, fd + 0.03, "RedSteelDE")
    # Optional pointed-arch header (for Matthaeuskirche gothic windows)
    if arched:
        quad(u0 - 0.14, u0 + 0.05, y0 - 0.05, y1 + 0.55, 0.10, "SandstoneDarkDE")
        quad(u1 - 0.05, u1 + 0.14, y0 - 0.05, y1 + 0.55, 0.10, "SandstoneDarkDE")
        quad(u0 - 0.18, u1 + 0.18, y1 - 0.08, y1 + 0.18, 0.12, "SandstoneDarkDE")
        quad(u0 - 0.08, u1 + 0.08, y1 + 0.18, y1 + 0.46, 0.10, "SandstoneDarkDE")
        quad(u0 + 0.18, u1 - 0.18, y1 + 0.46, y1 + 0.72, 0.10, "SandstoneDarkDE")


# ---------------------------------------------------------------------------
# Custom roof clutter (chimneys, skylights, HVAC)
# ---------------------------------------------------------------------------
def add_roof_clutter(scene, bld, seed=1, add_hvac=True, add_chimney=True):
    rng = random.Random(seed)
    fp = bld.footprint
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in fp])
    roof_top = bld.eave_y + (0.16 if bld.roof == "flat" else bld.roof_h * 0.55)
    if bld.roof == "flat" and add_hvac:
        ox = rng.uniform(-1.4, 1.4)
        oz = rng.uniform(-1.4, 1.4)
        w = rng.uniform(1.8, 3.0)
        h = rng.uniform(0.9, 1.6)
        add_world_box(
            scene, cx + ox - w * 0.5, roof_top, cz + oz - w * 0.5,
            cx + ox + w * 0.5, roof_top + h, cz + oz + w * 0.5, "plaster_grey_de",
        )
    if add_chimney and bld.roof in ("gable", "hip"):
        ox = rng.uniform(-1.5, 1.5)
        oz = rng.uniform(-1.5, 1.5)
        base = bld.eave_y + bld.roof_h * 0.32
        top_y = base + bld.roof_h * 0.62 + 0.55
        add_world_box(
            scene, cx + ox - 0.32, base, cz + oz - 0.32,
            cx + ox + 0.32, top_y, cz + oz + 0.32, "brick_red_de",
        )
        # Cycle 10: compact chimney cowl cap / vent hood on pitched-roof chimneys
        add_world_box(
            scene, cx + ox - 0.24, top_y, cz + oz - 0.24,
            cx + ox + 0.24, top_y + 0.14, cz + oz + 0.24, "SlateAnthraciteDE",
        )
        if bld.roof_h >= 2.4:
            add_world_box(
                scene, cx + ox - 0.14, top_y + 0.14, cz + oz - 0.14,
                cx + ox + 0.14, top_y + 0.28, cz + oz + 0.14, "GalvSteelDE",
            )


# ---------------------------------------------------------------------------
# Generic LoD2 Building Builder (bright Niederzwehren palette, crisp 3D windows)
# ---------------------------------------------------------------------------
def build_lod2_building(scene, spec, idx, block_id, budget_tier="normal"):
    """Add one detailed building from matched LoD2+OSM spec. budget_tier: 'hero'|'normal'."""
    poly = [(float(p[0]), float(p[1])) for p in spec["polygon_world"]]
    poly = faithful_footprint(poly, max_edges=10)
    if len(poly) < 3:
        return None
    fp = safe_footprint(scene, poly, min_area=14.0)
    if fp is None:
        return None
    n_edges = len(fp)
    cx, cz = poly_centroid(fp)
    h_total = max(4.2, float(spec["height_m"]))
    area = abs(poly_signed_area(fp))
    btype = (spec.get("building_type") or "").lower()
    # Sanity caps for default-height LoD2/OSM garages and tiny annexes
    if btype in ("garage", "garages") and h_total > 4.6:
        h_total = 3.5 if area < 250.0 else 4.0
    elif btype in ("yes", "house", "detached", "semidetached_house") and area < 42.0 and h_total > 7.5 and not spec.get("name"):
        h_total = 6.4
    rng = random.Random(idx * 137 + 11)

    # Roof style: generous pitched red clay / dark slate roofs for residential & mixed center
    if btype in ("church", "chapel", "mosque"):
        roof, roof_mat = "gable", "SlateRoofDarkDE"
    elif btype in ("warehouse", "industrial", "retail", "fire_station", "greenhouse") or area >= 420.0:
        roof = "flat"
        roof_mat = "roof_metal_de" if rng.random() < 0.45 else "concrete_conc"
    elif h_total >= 15.0 and area >= 180.0:
        roof = "flat"
        roof_mat = "roof_metal_de" if rng.random() < 0.35 else "concrete_conc"
    elif btype in ("garage", "garages"):
        roof = "flat"
        roof_mat = "concrete_conc"
    else:
        roof = "gable" if rng.random() < 0.80 else "hip"
        # Cycle 4/6: richer terracotta / weathered-red / anthracite clay roof tile variation
        rc = rng.random()
        if block_id in ("sw_south", "sw_north", "w_center"):
            if rc < 0.30:
                roof_mat = "roof_clay_de"
            elif rc < 0.58:
                roof_mat = "roof_clay_terracotta_de"
            elif rc < 0.80:
                roof_mat = "roof_clay_weathered_de"
            elif rc < 0.92:
                roof_mat = "roof_slate_de"
            else:
                roof_mat = "SlateAnthraciteDE"
        elif rc < 0.42:
            roof_mat = "roof_clay_de"
        elif rc < 0.66:
            roof_mat = "roof_clay_terracotta_de"
        elif rc < 0.82:
            roof_mat = "roof_clay_weathered_de"
        elif rc < 0.92:
            roof_mat = "roof_slate_de"
        else:
            roof_mat = "SlateAnthraciteDE"

    if roof == "flat":
        roof_add = 0.55
        floor_h = 3.25 if h_total > 15 else 3.0
        floors = max(1, min(12, int(round((h_total - 0.65 - 0.55) / floor_h))))
        floor_h = max(2.7, (h_total - 0.65 - 0.55) / floors)
    else:
        roof_add = min(3.6, max(1.6, min(18.0, area / max(1.0, n_edges * 4.0)) * 0.36))
        floor_h = 3.0 if h_total > 8 else 2.85
        floors = max(1, min(9, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.55, (h_total - 0.65 - roof_add) / floors)

    # Authentic bright Niederzwehren wall palette
    is_maerchen_block = block_id in ("sw_south", "sw_north", "w_center")
    is_residential = btype in ("yes", "house", "detached", "semidetached_house", "apartments", "residential", "")
    is_hill_res = (
        block_id in ("nw_res", "north_res", "w_center", "sw_south", "sw_north", "b3_fronhof_west", "ost_gewerbe_w", "ost_north")
        and is_residential and area <= 290.0 and roof in ("gable", "hip") and floors <= 4
    )
    historic = bool(spec.get("historic")) or btype in ("church", "chapel", "house", "detached", "semidetached_house")
    if btype in ("church", "chapel"):
        wall_mat = "SandstoneBuffDE"
    elif btype == "mosque":
        wall_mat = "PlasterWhiteDE"
    elif btype in ("warehouse", "industrial", "fire_station", "greenhouse"):
        wall_mat = ["ConcreteLightDE", "PlasterWhiteDE", "PlasterCreamBrightDE", "PlasterOchreLightDE"][idx % 4]
    elif area > 400 and h_total > 11.5:
        wall_mat = ["PlasterWhiteDE", "PlasterCreamBrightDE", "ConcreteLightDE", "PlasterOchreLightDE"][idx % 4]
    elif historic or (is_maerchen_block and is_residential and area <= 260.0):
        wall_mat = MAERCHEN_WALL_MATS[(idx * 3 + 1) % len(MAERCHEN_WALL_MATS)]
    else:
        # Mostly bright white / cream / butter / light ochre on residential center
        wall_mat = BRIGHT_WALL_MATS[(idx * 7 + 3) % len(BRIGHT_WALL_MATS)]

    bld = scene.add_building(
        footprint_xz=fp,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=True,
        name=f"{block_id}_b{idx:03d}",
    )

    edge_lens = [(i, bld.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
    main_len = edge_lens[0][1]

    # Shopfront logic: ONLY true retail/corridor buildings, never plain residential
    shop_l = (spec.get("shop_name") or "").lower()
    commercial = bool(shop_l) or btype in ("retail", "commercial", "office")
    # Also allow ground floor shopfront on select center buildings near Frankfurter/Dennhaeuser corridor
    near_corridor = (4655.0 <= cx <= 4795.0 and -3690.0 <= cz <= -3400.0)
    is_bespoke_retail = str(spec.get("id", "")) in RETAIL_FRONTAGES
    has_shop = (
        (not is_bespoke_retail)
        and floors >= 2 and main_len >= 8.5 and h_total >= 7.5
        and btype not in ("church", "chapel", "mosque", "garage", "garages", "warehouse", "industrial", "greenhouse", "fire_station")
        and (commercial or (near_corridor and idx % 2 == 0 and main_len >= 10.5))
    )
    if shop_l:
        sign_txt = spec.get("shop_name", "").upper()[:22]
    else:
        sign_txt = LOCAL_SHOP_NAMES[(idx * 5 + 2) % len(LOCAL_SHOP_NAMES)]

    if has_shop:
        # Only give awnings to true retail/shopfront buildings (tasteful palette)
        awning = [(156, 34, 34), (28, 68, 128), (34, 96, 54), None, None][idx % 5]
        try:
            bld.add_shopfront(
                str(main_edge), ground_h=min(3.45, floor_h * 1.05), sign_text=sign_txt,
                awning_color=awning, frame_mat="DarkMetalFrameDE", margin_ratio=0.08,
            )
        except Exception:
            pass

    # Crisp 3D proud-framed windows on facades (NO decimation!)
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    style = "casement"
    if idx % 6 == 0 and not historic:
        style = "raffstore"
    elif h_total >= 13 and area > 200 and idx % 3 == 0:
        style = "ribbon"

    max_bays_faces = 3 if (budget_tier == "hero" or is_hill_res) else 2
    if budget_tier == "normal" and n_edges > 4:
        face_indices = [main_edge] + [second_edge] + [i for i, el in edge_lens[2:] if el >= 6.0]
    else:
        face_indices = list(range(n_edges))

    shutter_mat = ["ShutterGreenDE", "ShutterWoodDE", "ShutterSlateDE"][(idx // 2) % 3]
    for ei in face_indices:
        fr = bld.faces[str(ei)]
        L = fr["L"]
        if L < 4.5:
            continue
        u_off = 0.95
        usable = max(0.8, L - 2.0 * u_off)
        is_main = (ei == main_edge)
        is_secondary = (ei == second_edge)
        if is_hill_res:
            bay_w = 3.5 if is_main else 4.4
            cap_bays = 3 if is_main else (2 if is_secondary else 1)
        else:
            bay_w = 4.2 if is_main else 5.6
            cap_bays = max_bays_faces if is_main else (2 if (is_secondary and budget_tier == "hero") else 1)
        nb = max(1, min(cap_bays, int(round(usable / bay_w))))
        start_fl = 1 if (has_shop and ei == main_edge) else 0
        if floors <= start_fl:
            continue
        ww = min(1.48 if is_main else 1.24, bay_w * 0.46)
        wh = min(1.48, floor_h - 1.08)
        wy_base = 0.86
        wstyle = "raffstore" if (style == "raffstore" and is_main and idx % 3 == 0) else ("casement" if is_main else "simple")
        simple_w = not is_main
        fr_yaw = math.atan2(fr["uz"], fr["ux"])
        for fl in range(start_fl, floors):
            fl_y0 = bld.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + wy_base
            if wy0 + wh > bld.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.35, bld.eave_y - 0.22 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                emit_fast_window(
                    scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat,
                    style=wstyle, y_ground_base=bld.y_base + 0.15, simple=simple_w,
                )
                # Cycle 6 hillside window shutters: paired flanking roller/louver shutters on main facade
                if is_hill_res and is_main and fl == 0 and (idx % 2 == 0) and 75.0 <= area <= 230.0 and btype not in ("garage", "garages"):
                    for sgn_s in (-1.0, 1.0):
                        u_s = uc + sgn_s * (ww * 0.5 + 0.24)
                        if u_s < 0.15 or u_s > L - 0.15:
                            continue
                        wx_s = fr["p0"][0] + fr["ux"] * u_s + fr["nx"] * 0.055
                        wz_s = fr["p0"][1] + fr["uz"] * u_s + fr["nz"] * 0.055
                        add_oriented_bar(scene, wx_s, wy0 + wh * 0.5, wz_s, fr_yaw, 0.36, 0.075, wh * 0.96, shutter_mat)

    # Entry door on secondary edge for non-shop buildings
    if (not has_shop) and floors >= 1 and edge_lens[1][1] >= 6.5:
        fr2 = bld.faces[str(second_edge)]
        yaw_f = math.atan2(fr2["uz"], fr2["ux"])
        u_mid = fr2["L"] * 0.5
        wx_d = fr2["p0"][0] + fr2["ux"] * u_mid + fr2["nx"] * 0.05
        wz_d = fr2["p0"][1] + fr2["uz"] * u_mid + fr2["nz"] * 0.05
        wy_d = bld.plinth_top_y + 1.05
        add_oriented_bar(scene, wx_d, wy_d, wz_d, yaw_f, 1.15, 0.14, 2.10, "plinth_dark_de")
        # Grounded stoop step + protective entrance canopy on residential / hillside homes
        g_d = min(
            sample_ground_y(scene.fsb, wx_d + ox, wz_d + oz)
            for ox, oz in ((0, 0), (fr2["nx"] * 0.6, fr2["nz"] * 0.6), (fr2["ux"] * 0.7, fr2["uz"] * 0.7), (-fr2["ux"] * 0.7, -fr2["uz"] * 0.7))
        )
        add_oriented_bar(scene, wx_d + fr2["nx"] * 0.36, max(g_d + 0.06, wy_d - 0.98), wz_d + fr2["nz"] * 0.36,
                         yaw_f, 1.65, 0.72, 0.16, "concrete_conc")
        add_oriented_bar(scene, wx_d + fr2["nx"] * 0.56, wy_d + 1.18, wz_d + fr2["nz"] * 0.56,
                         yaw_f, 1.72, 0.98, 0.11, "concrete_conc")
        for s_off in (-0.76, 0.76):
            add_oriented_bar(scene, wx_d + fr2["ux"] * s_off + fr2["nx"] * 0.90, wy_d + 1.14, wz_d + fr2["uz"] * s_off + fr2["nz"] * 0.90,
                             yaw_f, 0.07, 0.07, 0.72, "GalvSteelDE")
    # Cycle 5: ribbed steel sectional garage doors on garages & detached homes
    if btype in ("garage", "garages", "detached", "semidetached_house") and second_edge < n_edges:
        if btype in ("garage", "garages") or (area <= 95.0 and idx % 2 == 0):
            fr_g = bld.faces[str(second_edge)]
            Lg = fr_g["L"]
            if Lg >= 4.2:
                gw = min(3.2, Lg - 1.0)
                gyaw = math.atan2(fr_g["uz"], fr_g["ux"])
                gu = Lg * 0.5
                gx = fr_g["p0"][0] + fr_g["ux"] * gu + fr_g["nx"] * 0.07
                gz = fr_g["p0"][1] + fr_g["uz"] * gu + fr_g["nz"] * 0.07
                add_oriented_bar(scene, gx, bld.plinth_top_y + 1.08, gz, gyaw, gw + 0.22, 0.12, 2.24, "DarkMetalFrameDE")
                add_oriented_bar(scene, gx + fr_g["nx"] * 0.04, bld.plinth_top_y + 1.08, gz + fr_g["nz"] * 0.04,
                                 gyaw, gw, 0.10, 2.12, "GarageDoorSteelDE")
    # Cycle 5: occasional flower boxes on bright plaster residential sills
    if (not has_shop) and floors >= 2 and btype not in ("garage", "garages", "warehouse", "industrial") and idx % 4 == 1:
        fr_m = bld.faces[str(main_edge)]
        Lm = fr_m["L"]
        if Lm >= 6.0:
            fmat = "FlowerRedDE" if (idx % 8 == 1) else "FlowerPinkDE"
            uc_f = Lm * 0.5
            wy_f = bld.plinth_top_y + floor_h + 0.86 - 0.18
            fwx = fr_m["p0"][0] + fr_m["ux"] * uc_f + fr_m["nx"] * 0.22
            fwz = fr_m["p0"][1] + fr_m["uz"] * uc_f + fr_m["nz"] * 0.22
            fyaw = math.atan2(fr_m["uz"], fr_m["ux"])
            add_oriented_bar(scene, fwx, wy_f, fwz, fyaw, 1.25, 0.24, 0.20, "TimberFrameDarkDE")
            add_oriented_bar(scene, fwx, wy_f + 0.16, fwz, fyaw, 1.12, 0.20, 0.16, fmat)

    # Balconies on ~1/3 of mid-rise residential buildings (white slabs + steel rails + Cycle 8 potted planters)
    if floors >= 3 and floors <= 6 and 110 <= area <= 340 and idx % 3 == 1:
        fr_m = bld.faces[str(main_edge)]
        yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
        L_m = fr_m["L"]
        for fl in range(1, min(floors, 4)):
            wy_b = bld.plinth_top_y + fl * floor_h
            for uc in (L_m * 0.30, L_m * 0.70):
                wx_b = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 0.58
                wz_b = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 0.58
                add_oriented_bar(scene, wx_b, wy_b - 0.08, wz_b, yaw_f, 2.3, 1.05, 0.14, "PlasterWhiteDE")
                add_oriented_bar(scene, wx_b + fr_m["nx"] * 0.46, wy_b + 0.86, wz_b + fr_m["nz"] * 0.46, yaw_f, 2.3, 0.06, 0.84, "GalvSteelDE")
                # Cycle 8: terracotta potted plants resting on balcony slab edge
                if fl == 1:
                    for so_p, fmat_p in ((-0.78, "FlowerRedDE"), (0.74, "FlowerPinkDE")):
                        px_p = wx_b + fr_m["ux"] * so_p + fr_m["nx"] * 0.26
                        pz_p = wz_b + fr_m["uz"] * so_p + fr_m["nz"] * 0.26
                        add_terracotta_plant(scene, px_p, pz_p, base_y=wy_b - 0.01, scale=0.88, flower_mat=fmat_p)

    # Cycle 8: flat-roof residential parapet coping & rooftop terrace planters (variety on modern residential roofs)
    if roof == "flat" and 95.0 <= area <= 320.0 and btype in ("apartments", "residential", "yes", "office") and idx % 2 == 0:
        roof_deck_r = bld.eave_y + 0.22
        fr_top_r = bld.faces[str(main_edge)]
        yaw_tr = math.atan2(fr_top_r["uz"], fr_top_r["ux"])
        Lr_top = fr_top_r["L"]
        pmx = fr_top_r["p0"][0] + fr_top_r["ux"] * Lr_top * 0.5 + fr_top_r["nx"] * 0.22
        pmz = fr_top_r["p0"][1] + fr_top_r["uz"] * Lr_top * 0.5 + fr_top_r["nz"] * Lr_top * 0.0 + fr_top_r["nz"] * 0.22
        # High-contrast stucco/concrete parapet cap trim along roof street edge
        add_oriented_bar(scene, pmx, roof_deck_r + 0.32, pmz, yaw_tr, min(Lr_top, 12.0) * 0.86, 0.34, 0.22, "StoneWeatheredDE")
        # 2 rooftop terrace timber planter boxes with green & yellow/red blooms
        for pi_r in (-1, 1):
            tpx = pmx - fr_top_r["nx"] * 1.65 + fr_top_r["ux"] * pi_r * 1.9
            tpz = pmz - fr_top_r["nz"] * 1.65 + fr_top_r["uz"] * pi_r * 1.9
            add_oriented_bar(scene, tpx, roof_deck_r + 0.26, tpz, yaw_tr, 1.75, 0.56, 0.42, "TimberFrameDarkDE")
            add_oriented_bar(scene, tpx, roof_deck_r + 0.50, tpz, yaw_tr, 1.56, 0.44, 0.26, "HillMeadowGreenDE")
            add_oriented_bar(scene, tpx, roof_deck_r + 0.62, tpz, yaw_tr, 1.28, 0.34, 0.16, "FlowerYellowDE" if pi_r < 0 else "FlowerRedDE")

    # Roof clutter: chimney on pitched roofs, HVAC on flat roofs
    if roof == "flat" or n_edges != 4:
        if (idx % 2 == 0) and area > 90:
            add_roof_clutter(scene, bld, seed=idx * 97 + 5, add_hvac=True, add_chimney=False)
        # Cycle 7: roof-mounted solar PV arrays & skylight bands on large flat commercial roofs
        if roof == "flat" and area >= 320.0 and btype not in ("garage", "garages") and (idx % 2 == 0 or area >= 900.0):
            roof_deck = bld.eave_y + 0.22
            fr_top = bld.faces[str(main_edge)]
            yaw_top = math.atan2(fr_top["uz"], fr_top["ux"])
            ux_t, uz_t = math.cos(yaw_top), math.sin(yaw_top)
            nx_t, nz_t = -uz_t, ux_t
            cxt, czt = _bld_center(bld)
            # 2 tilted solar PV panel banks with galvanized frame rails
            for sp_i in (-1, 1):
                spx = cxt + nx_t * sp_i * 2.2 - ux_t * 0.8
                spz = czt + nz_t * sp_i * 2.2 - uz_t * 0.8
                add_oriented_bar(scene, spx, roof_deck + 0.14, spz, yaw_top, 1.55, 3.20, 0.10, "GalvSteelDE")
                add_oriented_bar(scene, spx, roof_deck + 0.32, spz, yaw_top + math.radians(14.0), 1.42, 2.96, 0.08, "SolarPanelBlueDE")
            # 2 long linear skylight strips on opposite half of roof
            for sk_i in (-1, 1):
                skx = cxt - nx_t * sk_i * 2.4 + ux_t * 1.2
                skz = czt - nz_t * sk_i * 2.4 + uz_t * 1.2
                add_oriented_bar(scene, skx, roof_deck + 0.08, skz, yaw_top, 2.75, 0.76, 0.18, "GalvSteelDE")
                add_oriented_bar(scene, skx, roof_deck + 0.15, skz, yaw_top, 2.55, 0.58, 0.12, "THA7WindowAtlasDE")
    else:
        if idx % 4 != 3:
            add_roof_clutter(scene, bld, seed=idx * 97 + 5, add_hvac=False, add_chimney=True)
        # Cycle 4/12: gable dormers ONLY on 4-edge pitched roofs (mapkit builds flat roof for n_edges != 4!)
        # Placed INWARD (-1.15 m) on the actual roof slope and seated into roof surface at front face
        if 48 <= area <= 420 and main_len >= 6.8 and n_edges == 4 and roof in ("gable", "hip"):
            fr_m = bld.faces[str(main_edge)]
            yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
            L_m = fr_m["L"]
            _bx_c, _bz_c = _bld_center(bld)
            _mid_x = fr_m["p0"][0] + fr_m["ux"] * L_m * 0.5
            _mid_z = fr_m["p0"][1] + fr_m["uz"] * L_m * 0.5
            _half_d = max(1.8, abs((_bx_c - _mid_x) * fr_m["nx"] + (_bz_c - _mid_z) * fr_m["nz"]))
            # Dormer center 1.15 m inward from wall; front face 0.45 m inward (0.13 m inside 0.32 m eave overhang)
            _y_e = bld.eave_y - 0.08
            _y_r = bld.eave_y + bld.roof_h
            _s_front = 0.45
            _roof_front = _y_e + (_y_r - _y_e) * ((_s_front + 0.32) / (_half_d + 0.32))
            _roof_front = max(_y_e + 0.10, min(_y_r - 0.65, _roof_front))
            dorm_fracs = []
            if L_m >= 12.5 and (idx % 2 == 0):
                dorm_fracs = [0.27, 0.73]
            elif idx % 5 != 4:
                dorm_fracs = [0.32 if idx % 2 == 0 else 0.68]
            for di, df in enumerate(dorm_fracs):
                uc = L_m * df
                # Negative offset = INWARD onto the roof slope
                wx_d = fr_m["p0"][0] + fr_m["ux"] * uc - fr_m["nx"] * 1.15
                wz_d = fr_m["p0"][1] + fr_m["uz"] * uc - fr_m["nz"] * 1.15
                dw_y = _roof_front + 0.50
                add_oriented_bar(scene, wx_d, dw_y, wz_d, yaw_f, 1.48, 1.40, 1.46, "PlasterCreamBrightDE")
                # Gable dormer mini roof (pitched clay cap)
                add_oriented_bar(scene, wx_d, dw_y + 0.78, wz_d, yaw_f, 1.68, 1.52, 0.16, roof_mat)
                add_oriented_bar(scene, wx_d + fr_m["nx"] * 0.18, dw_y + 0.28, wz_d + fr_m["nz"] * 0.18, yaw_f, 1.50, 0.12, 0.16, "SlateRoofDarkDE")
                add_oriented_bar(scene, wx_d + fr_m["nx"] * 0.70, dw_y + 0.02, wz_d + fr_m["nz"] * 0.70, yaw_f, 0.84, 0.10, 0.92, "THA7WindowAtlasDE")
                # Dormer cheek frame strips
                add_oriented_bar(scene, wx_d + fr_m["nx"] * 0.69 + fr_m["ux"] * 0.40, dw_y + 0.02, wz_d + fr_m["nz"] * 0.69 + fr_m["uz"] * 0.40, yaw_f, 0.09, 0.10, 0.92, "WhiteFrameDE")
                add_oriented_bar(scene, wx_d + fr_m["nx"] * 0.69 - fr_m["ux"] * 0.40, dw_y + 0.02, wz_d + fr_m["nz"] * 0.69 - fr_m["uz"] * 0.40, yaw_f, 0.09, 0.10, 0.92, "WhiteFrameDE")
        # Occasional second chimney / ridge vent on larger hillside roofs
        if area >= 140 and idx % 3 == 0:
            add_roof_clutter(scene, bld, seed=idx * 131 + 17, add_hvac=False, add_chimney=True)
        # Cycle 9: pitched-roof solar-thermal / PV collector panels on select hillside residential roofs
        if is_hill_res and 85.0 <= area <= 240.0 and idx % 4 == 0 and main_len >= 6.5:
            fr_sr = bld.faces[str(main_edge)]
            yaw_sr = math.atan2(fr_sr["uz"], fr_sr["ux"])
            u_sr = fr_sr["L"] * 0.34
            sx_sr = fr_sr["p0"][0] + fr_sr["ux"] * u_sr + fr_sr["nx"] * 1.15
            sz_sr = fr_sr["p0"][1] + fr_sr["uz"] * u_sr + fr_sr["nz"] * 1.15
            sy_sr = bld.eave_y + bld.roof_h * 0.36
            add_oriented_bar(scene, sx_sr, sy_sr, sz_sr, yaw_sr, 1.52, 1.10, 0.09, "GalvSteelDE")
            add_oriented_bar(scene, sx_sr + fr_sr["nx"] * 0.05, sy_sr + 0.11, sz_sr + fr_sr["nz"] * 0.05,
                             yaw_sr, 1.34, 0.92, 0.08, "SolarPanelBlueDE")
        # Cycle 11: ridge vents & snow-guard bars on remaining pitched roofs in nw_res / north_res
        if is_hill_res and block_id in ("nw_res", "north_res", "w_center", "b3_fronhof_west") and 75.0 <= area <= 220.0 and idx % 3 == 0 and main_len >= 6.5:
            add_ridge_vents_and_snow_guards(scene, bld, seed=idx * 53 + 7, main_edge=main_edge)
    # Cycle 11: upper window flower boxes on plain commercial/residential mixed buildings along Gewerbe/Dennhaeuser
    if (
        block_id in ("ost_gewerbe_w", "ost_schaumann_e", "ost_north", "b3_fronhof_west")
        and floors >= 2 and (not has_shop) and main_len >= 6.0 and btype not in ("church", "chapel", "mosque", "garage", "garages")
        and idx % 3 == 1
    ):
        _fbmat = ("FlowerRedDE", "FlowerPinkDE", "FlowerYellowDE")[idx % 3]
        add_commercial_window_box(scene, bld, floor_idx=1, bay_frac=0.50, flower_mat=_fbmat)
    return bld


# ---------------------------------------------------------------------------
# Hero 1: Matthäuskirche (sandstone nave + buttresses + gothic stained glass +
# churchyard wall + bell tower with clock faces, copper spire & gold cross)
# ---------------------------------------------------------------------------
def _bld_center(bld):
    fp = bld.footprint
    return (sum(float(p[0]) for p in fp) / len(fp), sum(float(p[1]) for p in fp) / len(fp))


def build_matthaeuskirche_hero(scene, bld, spec):
    """Enhance the Matthaeuskirche nave body with full sandstone buttresses,
    tall pointed-arch stained glass, cornice, gables, churchyard wall & bell tower."""
    cx, cz = _bld_center(bld)
    gy = bld.y_base
    y0 = bld.plinth_top_y
    y_eave = bld.eave_y
    n_edges = len(bld.footprint)

    # Buttresses + tall gothic stained-glass lancet windows along the long nave sides
    edge_lens = sorted([(i, bld.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
    for rank, (ei, L) in enumerate(edge_lens[:2]):
        fr = bld.faces[str(ei)]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        # 4 buttress piers spaced along nave, with stepped weatherings & sloped stone caps
        for k in range(5):
            u_b = 0.55 + (L - 1.1) * k / 4.0
            bx = p0x + ux * u_b + nx * 0.42
            bz = p0z + uz * u_b + nz * 0.42
            if is_asphalt(scene.fsb, bx, bz):
                continue
            yaw_b = math.atan2(uz, ux)
            b_gy = sample_ground_y(scene.fsb, bx, bz)
            add_oriented_bar(scene, bx, b_gy + 3.55, bz, yaw_b, 0.74, 0.88, 8.5, "SandstoneDarkDE")
            # Mid-height weathered ledge step
            add_oriented_bar(scene, bx + nx * 0.12, b_gy + 4.25, bz + nz * 0.12, yaw_b, 0.72, 0.72, 0.28, "SandstoneBuffDE")
            add_oriented_bar(scene, bx + nx * 0.10, b_gy + 7.35, bz + nz * 0.10, yaw_b, 0.60, 0.66, 1.35, "SandstoneBuffDE")
            add_oriented_bar(scene, bx + nx * 0.12, b_gy + 8.05, bz + nz * 0.12, yaw_b, 0.58, 0.52, 0.22, "SandstoneDarkDE")
            # Sloped stone buttress weathering cap
            add_sloped_cap(scene, bx + nx * 0.08, b_gy + 8.16, bz + nz * 0.08, yaw_b, 0.62, 0.56, 0.68, "SandstoneDarkDE")
        # 3 pointed-arch stained glass windows between buttresses
        for k in range(3):
            u_w = L * (0.20 + 0.30 * k)
            uc = max(1.1, min(L - 1.1, u_w))
            emit_fast_window(
                scene, fr, uc, y0 + 1.1, 1.55, 4.55, "SandstoneDarkDE", "SandstoneBuffDE",
                style="casement", y_ground_base=None, simple=False, arched=True,
            )
            # Stained glass inset over glass
            wx_w = p0x + ux * uc + nx * 0.10
            wz_w = p0z + uz * uc + nz * 0.10
            yaw_w = math.atan2(uz, ux)
            mat_g = "StainedGlassDE" if (k % 2 == 0) else "StainedGlassWarmDE"
            add_oriented_bar(scene, wx_w, y0 + 3.3, wz_w, yaw_w, 1.08, 0.08, 3.45, mat_g)
            add_oriented_bar(scene, wx_w, y0 + 3.3, wz_w, yaw_w, 0.09, 0.11, 3.45, "SandstoneDarkDE")
            # Cycle 8: carved Gothic stained-glass mullion tracery (2 lancet mullions + 2 horizontal transoms + diamond X-bars)
            for off_tr in (-0.26, 0.26):
                tx_t = wx_w + ux * off_tr + nx * 0.05
                tz_t = wz_w + uz * off_tr + nz * 0.05
                add_oriented_bar(scene, tx_t, y0 + 3.30, tz_t, yaw_w, 0.065, 0.07, 3.30, "SandstoneDarkDE")
            for y_tr in (2.42, 3.65, 4.72):
                add_oriented_bar(scene, wx_w + nx * 0.05, y0 + y_tr, wz_w + nz * 0.05, yaw_w, 0.98, 0.07, 0.06, "SandstoneDarkDE")
            # Diagonal stained-glass lead/stone diamond tracery bars (lower & upper lancet)
            for (ya_d, yb_d) in ((1.65, 2.42), (2.42, 3.65)):
                p0_d = (wx_w + ux * (-0.28) + nx * 0.055, y0 + ya_d, wz_w + uz * (-0.28) + nz * 0.055)
                p1_d = (wx_w + ux * 0.28 + nx * 0.055, y0 + yb_d, wz_w + uz * 0.28 + nz * 0.055)
                p2_d = (wx_w + ux * 0.28 + nx * 0.055, y0 + ya_d, wz_w + uz * 0.28 + nz * 0.055)
                p3_d = (wx_w + ux * (-0.28) + nx * 0.055, y0 + yb_d, wz_w + uz * (-0.28) + nz * 0.055)
                add_tracery_bar_world(scene, p0_d, p1_d, "SandstoneDarkDE", width=0.055, thick=0.06)
                add_tracery_bar_world(scene, p2_d, p3_d, "SandstoneDarkDE", width=0.055, thick=0.06)

    # Sandstone eave cornice & string course following actual nave faces
    for ei_c in range(n_edges):
        fr_c = bld.faces[str(ei_c)]
        yaw_c = math.atan2(fr_c["uz"], fr_c["ux"])
        u_m = fr_c["L"] * 0.5
        ecx = fr_c["p0"][0] + fr_c["ux"] * u_m + fr_c["nx"] * 0.14
        ecz = fr_c["p0"][1] + fr_c["uz"] * u_m + fr_c["nz"] * 0.14
        add_oriented_bar(scene, ecx, y_eave - 0.10, ecz, yaw_c, fr_c["L"] + 0.25, 0.36, 0.46, "SandstoneDarkDE")
        add_oriented_bar(scene, ecx, y0 + 2.45, ecz, yaw_c, fr_c["L"], 0.24, 0.20, "SandstoneDarkDE")

    # Cycle 5: custom pitched slate gable nave roof (since 8/10-edge polygon gets flat cap by default),
    # rolled lead ridge cresting, upper clerestory lancet windows, and apse pyramid roof.
    if len(edge_lens) >= 4:
        e_north = bld.faces[str(edge_lens[0][0])]
        e_south = bld.faces[str(edge_lens[1][0])]
        # Ridge line runs roughly E-W midway between the two long side walls
        nx_r = 0.5 * ((e_north["p0"][0] + e_north["ux"] * e_north["L"] * 0.5) + (e_south["p0"][0] + e_south["ux"] * e_south["L"] * 0.5))
        nz_r = 0.5 * ((e_north["p0"][1] + e_north["uz"] * e_north["L"] * 0.5) + (e_south["p0"][1] + e_south["uz"] * e_south["L"] * 0.5))
        x_w, x_e = 4608.2, 4639.8
        nz_edge = e_north["p0"][1] + e_north["uz"] * e_north["L"] * 0.5
        sz_edge = e_south["p0"][1] + e_south["uz"] * e_south["L"] * 0.5
        y_roof_base = y_eave + 0.56
        ridge_y = y_eave + 4.15
        # North roof slope (from north eave up to ridge)
        qn = [
            scene.to_local(x_w - 0.25, y_roof_base, nz_edge + 0.30),
            scene.to_local(x_e + 0.25, y_roof_base, nz_edge + 0.30),
            scene.to_local(x_e + 0.10, ridge_y, nz_r),
            scene.to_local(x_w - 0.10, ridge_y, nz_r),
        ]
        scene.mesh.add_quad_auto_uv(qn[0], qn[1], qn[2], qn[3], "roof_slate_de", force_up=True)
        # South roof slope
        qs = [
            scene.to_local(x_w - 0.25, y_roof_base, sz_edge - 0.30),
            scene.to_local(x_e + 0.25, y_roof_base, sz_edge - 0.30),
            scene.to_local(x_e + 0.10, ridge_y, nz_r),
            scene.to_local(x_w - 0.10, ridge_y, nz_r),
        ]
        scene.mesh.add_quad_auto_uv(qs[0], qs[1], qs[2], qs[3], "roof_slate_de", force_up=True)
        # Gable wall triangles (west and east) above flat parapet deck (y_eave+0.55)
        for gx_ in (x_w, x_e):
            p_l = scene.to_local(gx_, y_roof_base, nz_edge)
            p_r = scene.to_local(gx_, y_roof_base, sz_edge)
            p_m = scene.to_local(gx_, ridge_y, nz_r)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_l, p_r, p_m)], "SandstoneBuffDE",
                                uvs=[(0.0, 0.0), (5.0, 0.0), (2.5, 1.5)], smooth=False)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_l, p_m, p_r)], "SandstoneBuffDE",
                                uvs=[(0.0, 0.0), (2.5, 1.5), (5.0, 0.0)], smooth=False)
        # Rolled lead ridge cresting & ornate ridge crests at ridge_y
        add_world_box(scene, x_w - 0.15, ridge_y - 0.10, nz_r - 0.18, x_e + 0.15, ridge_y + 0.20, nz_r + 0.18, "SandstoneDarkDE")
        for kx in range(8):
            rx_ = x_w + (x_e - x_w) * (kx + 0.5) / 8.0
            add_world_box(scene, rx_ - 0.07, ridge_y + 0.20, nz_r - 0.14, rx_ + 0.07, ridge_y + 0.62, nz_r + 0.14, "SandstoneDarkDE")
        # Gable ridge-end stone crosses (E/W gables) sitting on the new ridge
        for gx_cr in (x_w - 0.10, x_e + 0.10):
            add_world_box(scene, gx_cr - 0.16, ridge_y - 0.10, nz_r - 0.16, gx_cr + 0.16, ridge_y + 0.52, nz_r + 0.16, "SandstoneDarkDE")
            add_world_box(scene, gx_cr - 0.08, ridge_y + 0.52, nz_r - 0.08, gx_cr + 0.08, ridge_y + 2.45, nz_r + 0.08, "GoldCrossDE")
            add_world_box(scene, gx_cr - 0.08, ridge_y + 1.85, nz_r - 0.48, gx_cr + 0.08, ridge_y + 2.04, nz_r + 0.48, "GoldCrossDE")
        # Upper clerestory lancets on both long nave walls (above roof base, framed low on slope)
        for ei_c, _Lc in edge_lens[:2]:
            fr_c = bld.faces[str(ei_c)]
            Lc = fr_c["L"]
            for k in (0.20, 0.50, 0.80):
                uc = Lc * k
                emit_fast_window(
                    scene, fr_c, uc, y_roof_base + 0.18, 1.05, 1.95, "SandstoneDarkDE", "SandstoneBuffDE",
                    style="casement", y_ground_base=None, simple=False, arched=True,
                )
                cwx = fr_c["p0"][0] + fr_c["ux"] * uc + fr_c["nx"] * 0.12
                cwz = fr_c["p0"][1] + fr_c["uz"] * uc + fr_c["nz"] * 0.12
                cyaw = math.atan2(fr_c["uz"], fr_c["ux"])
                add_oriented_bar(scene, cwx, y_roof_base + 1.12, cwz, cyaw, 0.78, 0.08, 1.54, "StainedGlassDE")
        # Apse pyramid slate roof above existing east apse box (near gx=4641, gz=-3485)
        ax_c, az_c = 4641.55, -3486.4
        gy_a = sample_ground_y(scene.fsb, ax_c, az_c)
        add_world_box(scene, ax_c - 2.35, gy_a + 9.25, az_c - 2.35, ax_c + 2.35, gy_a + 9.55, az_c + 2.35, "SlateRoofDarkDE")
        add_world_box(scene, ax_c - 1.50, gy_a + 9.55, az_c - 1.50, ax_c + 1.50, gy_a + 10.45, az_c + 1.50, "SlateRoofDarkDE")
        add_world_box(scene, ax_c - 0.65, gy_a + 10.45, az_c - 0.65, ax_c + 0.65, gy_a + 11.25, az_c + 0.65, "SlateRoofDarkDE")
        add_world_box(scene, ax_c - 0.07, gy_a + 11.25, az_c - 0.07, ax_c + 0.07, gy_a + 12.55, az_c + 0.07, "GoldCrossDE")
        add_world_box(scene, ax_c - 0.42, gy_a + 12.02, az_c - 0.07, ax_c + 0.42, gy_a + 12.18, az_c + 0.07, "GoldCrossDE")
        # Churchyard weathered headstones south & east of nave (clear of asphalt)
        for hx_, hz_, hyw, hmat, hh in (
            (4645.0, -3489.0, 0.2, "LichenStoneDE", 1.12),
            (4647.3, -3489.5, -0.1, "StoneWeatheredDE", 0.92),
            (4652.0, -3481.0, 1.45, "RedSandstoneHeadstoneDE", 1.05),
            (4652.4, -3485.5, 1.52, "GraniteHeadstoneDE", 0.98),
            (4612.0, -3498.5, 0.1, "StoneWeatheredDE", 1.08),
            (4618.5, -3499.2, 0.0, "LichenStoneDE", 1.18),
            (4625.0, -3499.8, -0.1, "SandstoneDarkDE", 0.85),
            (4616.5, -3464.2, 3.1, "LichenStoneDE", 0.95),
        ):
            if is_clear_of_asphalt(scene, hx_, hz_, pad=0.65):
                gh_ = sample_ground_y(scene.fsb, hx_, hz_)
                add_oriented_bar(scene, hx_, gh_ + 0.10, hz_, hyw, 0.95, 0.46, 0.55, "StoneWeatheredDE")
                add_oriented_bar(scene, hx_, gh_ + 0.28 + hh * 0.5, hz_, hyw, 0.72, 0.16, hh, hmat)
                add_oriented_bar(scene, hx_, gh_ + 0.28 + hh + 0.07, hz_, hyw, 0.50, 0.17, 0.16, hmat)
        # Churchyard benches & sandstone Kirchplatz sign
        for bkx, bkz, bkyw in ((4651.5, -3468.5, 160.0), (4655.0, -3471.0, 175.0)):
            if is_clear_of_asphalt(scene, bkx, bkz, pad=0.8):
                try:
                    furniture_de.add_german_park_bench(scene, (bkx, bkz), yaw=bkyw, length=1.75)
                except Exception:
                    pass
        try:
            ksig = scene.mat_bank.make_shop_sign_tex("EV. KIRCHENGEMEINDE MATTHAEUS", bg_rgb=(36, 62, 92), fg_rgb=(248, 246, 238))
            sg_gy = sample_ground_y(scene.fsb, 4600.5, -3502.0)
            add_world_cyl(scene, 4600.5, -3502.0, sg_gy - 0.45, sg_gy + 2.25, 0.055, "GalvSteelDE", segs=8, cap_top=True)
            add_oriented_bar(scene, 4600.5, sg_gy + 2.15, -3502.0, math.radians(-55.0), 1.9, 0.08, 0.56, "WhiteFrameDE")
            add_oriented_bar(scene, 4600.5, sg_gy + 2.15, -3501.93, math.radians(-55.0), 1.76, 0.06, 0.46, ksig)
        except Exception:
            pass

    # Low sandstone churchyard enclosure wall wrapping the full perimeter (strictly off asphalt)
    wall_pts = [
        (4604.5, -3467.0), (4605.5, -3484.0), (4605.8, -3496.5),
        (4610.0, -3498.5), (4626.0, -3500.2), (4644.5, -3498.5),
        (4649.0, -3496.0), (4649.2, -3484.0), (4647.0, -3472.0),
        (4636.5, -3471.2), (4620.5, -3470.2), (4604.5, -3467.0),
    ]
    for i in range(len(wall_pts) - 1):
        ax_, az_ = wall_pts[i]
        bx_, bz_ = wall_pts[i + 1]
        L_seg = math.hypot(bx_ - ax_, bz_ - az_)
        nseg = max(1, int(math.ceil(L_seg / 2.2)))
        for k in range(nseg):
            t0, t1 = k / float(nseg), (k + 1) / float(nseg)
            x0, z0 = ax_ + (bx_ - ax_) * t0, az_ + (bz_ - az_) * t0
            x1, z1 = ax_ + (bx_ - ax_) * t1, az_ + (bz_ - az_) * t1
            xm, zm = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            if not is_clear_of_asphalt(scene, xm, zm, pad=0.78):
                continue
            g_w = sample_ground_y(scene.fsb, xm, zm)
            yaw_w = math.atan2(z1 - z0, x1 - x0)
            add_oriented_bar(scene, xm, g_w + 0.42, zm, yaw_w, L_seg / nseg + 0.12, 0.48, 1.95, "StoneWeatheredDE")
            add_oriented_bar(scene, xm, g_w + 1.14, zm, yaw_w, L_seg / nseg + 0.10, 0.54, 0.22, "SandstoneDarkDE")
            add_oriented_bar(scene, xm, g_w + 1.36, zm, yaw_w, L_seg / nseg + 0.18, 0.64, 0.14, "SandstoneBuffDE")
            # Pier buttress every ~4th segment
            if k % 4 == 0 and L_seg > 3.0:
                add_oriented_bar(scene, xm, g_w + 0.58, zm, yaw_w + math.pi * 0.5, 0.46, 0.44, 2.25, "SandstoneDarkDE")
                add_oriented_bar(scene, xm, g_w + 1.78, zm, yaw_w + math.pi * 0.5, 0.54, 0.52, 0.16, "SandstoneBuffDE")

    # Bespoke Bell Tower at NW corner (4620.2, -3474.6) clear of asphalt
    tx, tz = 4620.2, -3474.4
    if is_asphalt(scene.fsb, tx, tz) or not is_clear_of_asphalt(scene, tx, tz, pad=0.9):
        tx, tz = 4615.5, -3474.2
    gy_t = sample_ground_y(scene.fsb, tx, tz)
    base_y = gy_t - 1.8
    hw = 2.85  # 5.7m square sandstone tower
    shaft_h = 19.2
    add_world_box(scene, tx - hw - 0.14, base_y, tz - hw - 0.14, tx + hw + 0.14, gy_t + 3.8, tz + hw + 0.14, "SandstoneDarkDE")
    add_world_box(scene, tx - hw, gy_t + 3.8, tz - hw, tx + hw, gy_t + shaft_h, tz + hw, "SandstoneBuffDE")
    for sx in (-1, 1):
        for sz in (-1, 1):
            bx = tx + sx * (hw + 0.16)
            bz = tz + sz * (hw + 0.16)
            add_world_box(scene, bx - 0.55, base_y, bz - 0.55, bx + 0.55, gy_t + 9.2, bz + 0.55, "SandstoneDarkDE")
            add_world_box(scene, bx - 0.42, gy_t + 9.2, bz - 0.42, bx + 0.42, gy_t + 15.0, bz + 0.42, "SandstoneBuffDE")
            # Sloped corner-pier weatherings on tower buttresses
            add_sloped_cap(scene, bx, gy_t + 9.2, bz, math.atan2(sz, sx), 0.96, 0.96, 0.72, "SandstoneDarkDE")
    for cy_s in (3.8, 9.4, 14.2, shaft_h - 0.3):
        add_world_box(scene, tx - hw - 0.22, gy_t + cy_s - 0.18, tz - hw - 0.22, tx + hw + 0.22, gy_t + cy_s + 0.22, tz + hw + 0.22, "SandstoneDarkDE")
    # Cycle 6: warm weathered sandstone ashlar courses & corner quoins on tower base/lower shaft
    for ci, (cy_a, c_mat, c_pr) in enumerate((
        (0.55, "SandstoneBuffDE", 0.20),
        (1.32, "StoneWeatheredDE", 0.22),
        (2.10, "SandstoneBuffDE", 0.22),
        (2.88, "StoneWeatheredDE", 0.22),
        (3.72, "SandstoneBuffDE", 0.24),
        (5.40, "StoneWeatheredDE", 0.14),
        (7.20, "SandstoneBuffDE", 0.14),
        (12.20, "StoneWeatheredDE", 0.14),
    )):
        ex_p = hw + 0.14 + c_pr
        add_world_box(scene, tx - ex_p, gy_t + cy_a - 0.12, tz - ex_p, tx + ex_p, gy_t + cy_a + 0.12, tz + ex_p, c_mat)
    # Alternating rusticated corner quoin blocks up the tower base & lower shaft
    for sx in (-1, 1):
        for sz in (-1, 1):
            for qi, (qy, ql, qmat) in enumerate((
                (0.95, 0.86, "SandstoneBuffDE"), (1.72, 0.56, "StoneWeatheredDE"),
                (2.48, 0.86, "SandstoneBuffDE"), (3.25, 0.56, "StoneWeatheredDE"),
                (4.30, 0.86, "SandstoneBuffDE"), (5.80, 0.62, "StoneWeatheredDE"),
                (7.70, 0.86, "SandstoneBuffDE"), (10.90, 0.68, "StoneWeatheredDE"),
            )):
                qx = tx + sx * (hw + 0.14)
                qz = tz + sz * (hw + 0.14)
                # Long/short dressed corner blocks protruding on both faces
                wx0 = qx - (ql if sx < 0 else 0.22) - (0.08 if sx < 0 else -0.08)
                # Simpler symmetric quoin box centered at corner edge
                qw_x = ql * 0.55
                qd_z = 0.26
                add_world_box(scene, qx - sx * ql * 0.52 - 0.15, gy_t + qy - 0.19, qz - 0.16,
                              qx - sx * ql * 0.52 + 0.15, gy_t + qy + 0.19, qz + 0.16, qmat)
                add_world_box(scene, qx - 0.16, gy_t + qy - 0.19, qz - sz * ql * 0.52 - 0.15,
                              qx + 0.16, gy_t + qy + 0.19, qz - sz * ql * 0.52 + 0.15, qmat)
    # Belfry openings: dark recess backing + individual angled oak/slate louver slats
    for side in range(4):
        ang = side * math.pi * 0.5
        nx_, nz_ = math.cos(ang), math.sin(ang)
        ux_, uz_ = -nz_, nx_
        yaw_s = math.atan2(uz_, ux_)
        ox_s = tx + nx_ * (hw + 0.05)
        oz_s = tz + nz_ * (hw + 0.05)
        # Stone belfry mullions framing 3 louver bays
        for off in (-2.02, 2.02):
            add_oriented_bar(scene, ox_s + ux_ * off, gy_t + 16.2, oz_s + uz_ * off, yaw_s, 0.26, 0.26, 3.85, "SandstoneDarkDE")
        for off in (-1.38, 0.0, 1.38):
            # Dark alcove recess behind the slats
            add_oriented_bar(scene, ox_s - nx_ * 0.06 + ux_ * off, gy_t + 16.2, oz_s - nz_ * 0.06 + uz_ * off,
                             yaw_s, 0.74, 0.10, 3.30, "plinth_dark_de")
            # Individual angled oak/slate louver slats (9 per bay, sloped downward outward)
            slat_mat = "OakSlatDE" if (side % 2 == 0) else "SlateAnthraciteDE"
            add_angled_louver_stack(scene, ox_s + nx_ * 0.02 + ux_ * off, gy_t + 14.78, oz_s + nz_ * 0.02 + uz_ * off,
                                    yaw_s, 0.74, 9, 0.39, slat_depth=0.16, mat=slat_mat)
            # Horizontal stone mullion bar separating upper/lower louver tiers
            add_oriented_bar(scene, ox_s + nx_ * 0.04 + ux_ * off, gy_t + 16.25, oz_s + nz_ * 0.04 + uz_ * off,
                             yaw_s, 0.78, 0.12, 0.12, "SandstoneDarkDE")
    # Recessed oak & brass west/north/south tower portals with carved Gothic archivolts & 3-step ashlar stairs
    for side in (2, 3):  # West and North primary portals
        ang = side * math.pi * 0.5
        nx_, nz_ = math.cos(ang), math.sin(ang)
        ux_, uz_ = -nz_, nx_
        yaw_p = math.atan2(uz_, ux_)
        px_t = tx + nx_ * (hw + 0.16)
        pz_t = tz + nz_ * (hw + 0.16)
        # Outer & inner carved stepped Gothic archivolt jamb rings
        for off in (-1.24, 1.24):
            add_oriented_bar(scene, px_t + ux_ * off + nx_ * 0.16, gy_t + 1.48, pz_t + uz_ * off + nz_ * 0.16,
                             yaw_p, 0.24, 0.52, 2.96, "SandstoneBuffDE")
            add_oriented_bar(scene, px_t + ux_ * off + nx_ * 0.22, gy_t + 1.48, pz_t + uz_ * off + nz_ * 0.22,
                             yaw_p, 0.12, 0.60, 0.24, "StoneWeatheredDE")  # carved impost capital
        for off in (-0.96, 0.96):
            add_oriented_bar(scene, px_t + ux_ * off + nx_ * 0.26, gy_t + 1.42, pz_t + uz_ * off + nz_ * 0.26,
                             yaw_p, 0.28, 0.38, 2.84, "SandstoneDarkDE")
        # Outer & inner stepped archivolts / pointed lintels
        add_oriented_bar(scene, px_t + nx_ * 0.20, gy_t + 3.04, pz_t + nz_ * 0.20, yaw_p, 2.86, 0.50, 0.36, "SandstoneBuffDE")
        add_oriented_bar(scene, px_t + nx_ * 0.26, gy_t + 2.94, pz_t + nz_ * 0.26, yaw_p, 2.34, 0.42, 0.36, "SandstoneDarkDE")
        # Pointed Gothic hood molding (gablet) & carved stone rosette keystone
        add_oriented_bar(scene, px_t + nx_ * 0.24, gy_t + 3.54, pz_t + nz_ * 0.24, yaw_p, 2.02, 0.42, 0.24, "StoneWeatheredDE")
        add_oriented_bar(scene, px_t + nx_ * 0.26, gy_t + 3.80, pz_t + nz_ * 0.26, yaw_p, 1.12, 0.38, 0.22, "SandstoneBuffDE")
        add_sloped_cap(scene, px_t + nx_ * 0.22, gy_t + 3.34, pz_t + nz_ * 0.22, yaw_p, 3.02, 0.62, 0.46, "SandstoneDarkDE")
        # Deep recessed dark oak double doors
        add_oriented_bar(scene, px_t - nx_ * 0.18, gy_t + 1.32, pz_t - nz_ * 0.18, yaw_p, 1.54, 0.14, 2.58, "TimberFrameDarkDE")
        # Brass central astragal, kickplates & pull ring handles
        add_oriented_bar(scene, px_t - nx_ * 0.06, gy_t + 1.32, pz_t - nz_ * 0.06, yaw_p, 0.08, 0.08, 2.54, "BrassDoorDE")
        for off in (-0.54, 0.54):
            add_oriented_bar(scene, px_t - nx_ * 0.06 + ux_ * off, gy_t + 0.36, pz_t - nz_ * 0.06 + uz_ * off,
                             yaw_p, 0.38, 0.07, 0.24, "BrassDoorDE")
        for off in (-0.22, 0.22):
            add_oriented_bar(scene, px_t + nx_ * 0.02 + ux_ * off, gy_t + 1.24, pz_t + nz_ * 0.02 + uz_ * off,
                             yaw_p, 0.14, 0.12, 0.42, "BrassDoorDE")
        # Oak lintel tympanum panel above doors
        add_oriented_bar(scene, px_t - nx_ * 0.08, gy_t + 2.55, pz_t - nz_ * 0.08, yaw_p, 1.58, 0.12, 0.32, "OakSlatDE")
        # 3 descending warm weathered sandstone entrance steps (grounded on slope, buried skirt)
        g_step = sample_ground_y(scene.fsb, px_t + nx_ * 0.55, pz_t + nz_ * 0.55)
        add_oriented_bar(scene, px_t + nx_ * 0.26, gy_t + 0.36, pz_t + nz_ * 0.26, yaw_p, 2.62, 0.52, 0.28, "SandstoneBuffDE")
        add_oriented_bar(scene, px_t + nx_ * 0.62, g_step + 0.10, pz_t + nz_ * 0.62, yaw_p, 2.94, 0.56, 0.30, "StoneWeatheredDE")
        add_oriented_bar(scene, px_t + nx_ * 0.98, g_step - 0.16, pz_t + nz_ * 0.98, yaw_p, 3.26, 0.58, 0.52, "StoneWeatheredDE")
    # Cycle 6: south side-entrance sandstone portal with Gothic archivolts & 3 steps
    ang_c = 3.0 * math.pi * 0.5 + math.pi
    # South face of tower: nx=0, nz=+1 -> angle = pi/2
    nx_s, nz_s = 0.0, 1.0
    ux_s, uz_s = -1.0, 0.0
    yaw_so = math.atan2(uz_s, ux_s)
    px_so = tx + nx_s * (hw + 0.16)
    pz_so = tz + nz_s * (hw + 0.16)
    if is_clear_of_asphalt(scene, px_so + nx_s * 0.85, pz_so + nz_s * 0.85, pad=0.65):
        for off in (-1.08, 1.08):
            add_oriented_bar(scene, px_so + ux_s * off + nx_s * 0.14, gy_t + 1.35, pz_so + uz_s * off + nz_s * 0.14,
                             yaw_so, 0.28, 0.42, 2.68, "SandstoneBuffDE")
        add_oriented_bar(scene, px_so + nx_s * 0.16, gy_t + 2.84, pz_so + nz_s * 0.16, yaw_so, 2.50, 0.44, 0.34, "SandstoneDarkDE")
        add_sloped_cap(scene, px_so + nx_s * 0.18, gy_t + 3.10, pz_so + nz_s * 0.18, yaw_so, 2.74, 0.58, 0.44, "StoneWeatheredDE")
        add_oriented_bar(scene, px_so - nx_s * 0.12, gy_t + 1.24, pz_so - nz_s * 0.12, yaw_so, 1.32, 0.10, 2.36, "TimberFrameDarkDE")
        g_so = sample_ground_y(scene.fsb, px_so + nx_s * 0.65, pz_so + nz_s * 0.65)
        add_oriented_bar(scene, px_so + nx_s * 0.52, g_so - 0.22, pz_so + nz_s * 0.52, yaw_so, 2.72, 0.95, 0.62, "StoneWeatheredDE")
        add_oriented_bar(scene, px_so + nx_s * 0.40, g_so + 0.10, pz_so + nz_s * 0.40, yaw_so, 2.50, 0.72, 0.22, "SandstoneBuffDE")
    # Cycle 6: warm weathered sandstone plinth course & hood moldings along nave base
    for ei_p, Lp in edge_lens[:2]:
        fr_p = bld.faces[str(ei_p)]
        yaw_p = math.atan2(fr_p["uz"], fr_p["ux"])
        ux_p, uz_p, nx_p, nz_p = fr_p["ux"], fr_p["uz"], fr_p["nx"], fr_p["nz"]
        p0x_p, p0z_p = fr_p["p0"]
        bmx = p0x_p + ux_p * Lp * 0.5 + nx_p * 0.14
        bmz = p0z_p + uz_p * Lp * 0.5 + nz_p * 0.14
        add_oriented_bar(scene, bmx, y0 + 0.42, bmz, yaw_p, Lp + 0.12, 0.34, 0.56, "StoneWeatheredDE")
        add_oriented_bar(scene, bmx + nx_p * 0.04, y0 + 0.74, bmz + nz_p * 0.04, yaw_p, Lp + 0.16, 0.40, 0.14, "SandstoneDarkDE")
        for k in range(3):
            u_w = max(1.1, min(Lp - 1.1, Lp * (0.20 + 0.30 * k)))
            hwx = p0x_p + ux_p * u_w + nx_p * 0.18
            hwz = p0z_p + uz_p * u_w + nz_p * 0.18
            add_oriented_bar(scene, hwx, y0 + 6.02, hwz, yaw_p, 2.02, 0.24, 0.20, "StoneWeatheredDE")
    for side in range(4):
        ang = side * math.pi * 0.5
        nx_, nz_ = math.cos(ang), math.sin(ang)
        ux_, uz_ = -nz_, nx_
        ox = tx + nx_ * (hw + 0.16)
        oz = tz + nz_ * (hw + 0.16)
        yaw = math.atan2(uz_, ux_)
        add_oriented_bar(scene, ox, gy_t + 19.95, oz, yaw, 2.10, 0.16, 2.10, "SandstoneDarkDE")
        add_oriented_bar(scene, ox + nx_ * 0.09, gy_t + 19.95, oz + nz_ * 0.09, yaw, 1.76, 0.10, 1.76, "ClockFaceDE")
        add_oriented_bar(scene, ox + nx_ * 0.15, gy_t + 20.24, oz + nz_ * 0.15, yaw, 0.12, 0.06, 0.74, "ClockHandDE")
        add_oriented_bar(scene, ox + nx_ * 0.15 + ux_ * 0.23, gy_t + 19.95, oz + nz_ * 0.15 + uz_ * 0.23, yaw, 0.54, 0.06, 0.11, "ClockHandDE")
        # Cycle 9: carved sandstone clock surround garlands, corner scrolls & gilded corner bosses
        add_oriented_bar(scene, ox + nx_ * 0.04, gy_t + 19.95, oz + nz_ * 0.04, yaw, 2.38, 0.14, 2.38, "SandstoneBuffDE")
        add_oriented_bar(scene, ox + nx_ * 0.12, gy_t + 21.24, oz + nz_ * 0.12, yaw, 2.02, 0.15, 0.24, "StoneWeatheredDE")
        add_oriented_bar(scene, ox + nx_ * 0.12, gy_t + 18.66, oz + nz_ * 0.12, yaw, 2.02, 0.15, 0.24, "StoneWeatheredDE")
        for c_off in (-1.06, 1.06):
            add_oriented_bar(scene, ox + nx_ * 0.13 + ux_ * c_off, gy_t + 19.95, oz + nz_ * 0.13 + uz_ * c_off,
                             yaw, 0.22, 0.13, 2.34, "StoneWeatheredDE")
        for sx_c in (-0.98, 0.98):
            for sy_c in (-0.98, 0.98):
                add_oriented_bar(scene, ox + nx_ * 0.16 + ux_ * sx_c, gy_t + 19.95 + sy_c,
                                 oz + nz_ * 0.16 + uz_ * sx_c, yaw, 0.24, 0.09, 0.24, "GoldCrossDE")
    add_world_box(scene, tx - hw - 0.42, gy_t + shaft_h, tz - hw - 0.42, tx + hw + 0.42, gy_t + shaft_h + 0.75, tz + hw + 0.42, "SandstoneDarkDE")
    # Cycle 5: 4 corner sandstone pinnacles with copper caps on tower parapet
    for sx in (-1, 1):
        for sz in (-1, 1):
            px_p = tx + sx * (hw + 0.05)
            pz_p = tz + sz * (hw + 0.05)
            add_world_box(scene, px_p - 0.42, gy_t + shaft_h + 0.65, pz_p - 0.42, px_p + 0.42, gy_t + shaft_h + 2.35, pz_p + 0.42, "SandstoneBuffDE")
            add_world_box(scene, px_p - 0.46, gy_t + shaft_h + 2.35, pz_p - 0.46, px_p + 0.46, gy_t + shaft_h + 2.58, pz_p + 0.46, "SandstoneDarkDE")
            add_world_cyl(scene, px_p, pz_p, gy_t + shaft_h + 2.58, gy_t + shaft_h + 4.55, 0.36, "CopperPatinaDE", segs=8, cap_top=True)
            add_world_cyl(scene, px_p, pz_p, gy_t + shaft_h + 4.55, gy_t + shaft_h + 5.35, 0.06, "GoldCrossDE", segs=6, cap_top=True)
    add_world_cyl(scene, tx, tz, gy_t + shaft_h + 0.75, gy_t + shaft_h + 12.0, 3.15, "CopperPatinaDE", segs=8, cap_top=False)
    # Cycle 5: 8 copper spire seam ribs running from eaves to finial + copper orb & cross
    spire_base_y = gy_t + shaft_h + 0.75
    spire_apex_y = gy_t + shaft_h + 12.0
    for k_rib in range(8):
        ang_rib = k_rib * math.pi * 0.25 + math.pi * 0.125
        ca_r, sa_r = math.cos(ang_rib), math.sin(ang_rib)
        for ri_k in range(3):
            t0 = ri_k / 3.0
            t1 = (ri_k + 1) / 3.0
            y0_r = spire_base_y + (spire_apex_y - spire_base_y) * t0
            y1_r = spire_base_y + (spire_apex_y - spire_base_y) * t1
            r0_r = 3.15 * (1.0 - t0 * 0.88) + 0.03
            r1_r = 3.15 * (1.0 - t1 * 0.88) + 0.03
            add_wire_segment(scene, tx + ca_r * r0_r, y0_r, tz + sa_r * r0_r,
                             tx + ca_r * r1_r, y1_r, tz + sa_r * r1_r, "CopperPatinaDE", thick=0.055)
    add_world_cyl(scene, tx, tz, gy_t + shaft_h + 10.9, gy_t + shaft_h + 11.75, 0.48, "GoldCrossDE", segs=10, cap_top=True)
    add_world_cyl(scene, tx, tz, gy_t + shaft_h + 12.0, gy_t + shaft_h + 18.4, 0.42, "CopperPatinaDE", segs=8, cap_top=True)
    add_world_box(scene, tx - 0.09, gy_t + shaft_h + 18.4, tz - 0.09, tx + 0.09, gy_t + 21.8, tz + 0.09, "GoldCrossDE")
    add_world_box(scene, tx - 0.82, gy_t + shaft_h + 20.4, tz - 0.09, tx + 0.82, gy_t + shaft_h + 20.58, tz + 0.09, "GoldCrossDE")

    # West entrance porch + rose window & east chancel apse on short gable ends
    if len(edge_lens) >= 4:
        for ei, L in edge_lens[2:]:
            fr_g = bld.faces[str(ei)]
            gx = fr_g["p0"][0] + fr_g["ux"] * fr_g["L"] * 0.5
            gz = fr_g["p0"][1] + fr_g["uz"] * fr_g["L"] * 0.5
            nx_g, nz_g = fr_g["nx"], fr_g["nz"]
            yaw_g = math.atan2(fr_g["uz"], fr_g["ux"])
            if nx_g < 0.0:
                # West gable: sandstone entrance porch + pointed portal + rose window
                px_, pz_ = gx + nx_g * 0.75, gz + nz_g * 0.75
                if is_clear_of_asphalt(scene, px_, pz_, pad=0.7):
                    g_loc = sample_ground_y(scene.fsb, px_, pz_)
                    add_oriented_bar(scene, px_, g_loc + 1.9, pz_, yaw_g, 3.4, 1.55, 4.4, "SandstoneBuffDE")
                    add_oriented_bar(scene, px_ + nx_g * 0.78, g_loc + 1.95, pz_ + nz_g * 0.78, yaw_g, 1.65, 0.14, 2.95, "TimberFrameDarkDE")
                    add_oriented_bar(scene, px_ + nx_g * 0.82, g_loc + 3.55, pz_ + nz_g * 0.82, yaw_g, 2.1, 0.12, 0.46, "SandstoneDarkDE")
                    add_oriented_bar(scene, px_ + nx_g * 0.85, g_loc + 0.22, pz_ + nz_g * 0.85, yaw_g, 3.9, 1.9, 0.45, "ConcreteLightDE")
                    # Cycle 8: carved sandstone west portal inscription lintel tablet ("MATTHAEUSKIRCHE")
                    add_oriented_bar(scene, px_ + nx_g * 0.82, g_loc + 4.55, pz_ + nz_g * 0.82, yaw_g, 2.75, 0.24, 0.68, "SandstoneDarkDE")
                    add_oriented_bar(scene, px_ + nx_g * 0.86, g_loc + 4.55, pz_ + nz_g * 0.86, yaw_g, 2.50, 0.16, 0.52, "SandstoneBuffDE")
                    try:
                        lnt_key = scene.mat_bank.make_shop_sign_tex("MATTHAEUSKIRCHE  EV. KIRCHGEMEINDE", bg_rgb=(88, 73, 54), fg_rgb=(238, 224, 188))
                        add_oriented_bar(scene, px_ + nx_g * 0.95, g_loc + 4.55, pz_ + nz_g * 0.95, yaw_g, 2.34, 0.04, 0.40, lnt_key)
                    except Exception:
                        pass
                    for lo_b in (-1.15, 1.15):
                        add_oriented_bar(scene, px_ + nx_g * 0.90 + fr_g["ux"] * lo_b, g_loc + 4.55, pz_ + nz_g * 0.90 + fr_g["uz"] * lo_b,
                                         yaw_g, 0.14, 0.14, 0.16, "SandstoneDarkDE")
                ry_ = y_eave + 0.9
                rx_ = gx + nx_g * 0.12
                rz_ = gz + nz_g * 0.12
                add_oriented_bar(scene, rx_, ry_, rz_, yaw_g, 2.15, 0.20, 2.15, "SandstoneDarkDE")
                add_oriented_bar(scene, rx_ + nx_g * 0.10, ry_, rz_ + nz_g * 0.10, yaw_g, 1.65, 0.12, 1.65, "StainedGlassDE")
                add_oriented_bar(scene, rx_ + nx_g * 0.16, ry_, rz_ + nz_g * 0.16, yaw_g, 0.20, 0.10, 1.70, "SandstoneDarkDE")
                add_oriented_bar(scene, rx_ + nx_g * 0.16, ry_, rz_ + nz_g * 0.16, yaw_g, 1.70, 0.10, 0.20, "SandstoneDarkDE")
            else:
                # East chancel apse: sandstone box + slate cap + stained lancets
                bx_ = gx + nx_g * 1.15
                bz_ = gz + nz_g * 1.15
                if is_clear_of_asphalt(scene, bx_, bz_, pad=0.7):
                    g_a = sample_ground_y(scene.fsb, bx_, bz_)
                    add_oriented_bar(scene, bx_, g_a + 3.3, bz_, yaw_g, 6.6, 4.9, 8.1, "SandstoneBuffDE")
                    add_oriented_bar(scene, bx_, g_a + 7.55, bz_, yaw_g, 6.95, 5.25, 0.40, "SandstoneDarkDE")
                    add_oriented_bar(scene, bx_, g_a + 8.55, bz_, yaw_g, 5.4, 3.6, 1.7, "SlateRoofDarkDE")
                    for koff in (-1.7, 1.7):
                        wx_a = gx + nx_g * 3.62 + fr_g["ux"] * koff
                        wz_a = gz + nz_g * 3.62 + fr_g["uz"] * koff
                        add_oriented_bar(scene, wx_a, g_a + 4.35, wz_a, yaw_g, 1.05, 0.14, 3.1, "SandstoneDarkDE")
                        add_oriented_bar(scene, wx_a + nx_g * 0.08, g_a + 4.35, wz_a + nz_g * 0.08, yaw_g, 0.72, 0.10, 2.6, "StainedGlassWarmDE")
                        # Cycle 8: Gothic apse lancet tracery mullion + transoms + diagonal diamond bars
                        add_oriented_bar(scene, wx_a + nx_g * 0.14, g_a + 4.35, wz_a + nz_g * 0.14, yaw_g, 0.06, 0.06, 2.50, "SandstoneDarkDE")
                        for dy_t in (-0.55, 0.45):
                            add_oriented_bar(scene, wx_a + nx_g * 0.14, g_a + 4.35 + dy_t, wz_a + nz_g * 0.14 + dy_t * 0.0, yaw_g, 0.68, 0.06, 0.055, "SandstoneDarkDE")
                        pa_d = (wx_a + nx_g * 0.145 + fr_g["ux"] * (-0.19), g_a + 3.65, wz_a + nz_g * 0.145 + fr_g["uz"] * (-0.19))
                        pb_d = (wx_a + nx_g * 0.145 + fr_g["ux"] * 0.19, g_a + 4.85, wz_a + nz_g * 0.145 + fr_g["uz"] * 0.19)
                        add_tracery_bar_world(scene, pa_d, pb_d, "SandstoneDarkDE", width=0.05, thick=0.055)
    # Cycle 6: 3 framing native linden/oak trees just outside the churchyard wall
    for tree_x, tree_z, sp_t, sc_t, yw_t in (
        (4595.5, -3491.0, "linden", 0.96, 35.0),
        (4660.5, -3484.5, "oak", 0.92, 130.0),
        (4658.0, -3463.0, "linden", 0.88, 215.0),
    ):
        if is_clear_of_asphalt(scene, tree_x, tree_z, pad=1.3):
            scene.add_tree((tree_x, tree_z), species=sp_t, scale=sc_t, yaw_deg=yw_t)
            GLOBAL_PLACED_TREES.append((tree_x, tree_z))
    # Cycle 6: warm brass/iron lantern posts along stone churchyard walkway + flagstone slabs
    for lx_, lz_, lyaw in (
        (4601.0, -3495.5, 0.0),
        (4601.8, -3466.5, 45.0),
        (4602.6, -3481.0, 90.0),
        (4649.5, -3496.5, 180.0),
        (4652.5, -3474.5, 270.0),
    ):
        add_vintage_lantern(scene, lx_, lz_, height=2.85, yaw_deg=lyaw)
    # Weathered sandstone flagstone walkway linking Kirchplatz to tower & west porch
    add_polyline_slab(scene, [(4605.8, -3497.5), (4614.0, -3485.0), (4620.5, -3479.5)],
                      width=1.45, y_offset=0.034, thickness=0.18, mat="StoneWeatheredDE", step=1.2, avoid_asphalt=True, pad_asph=0.22)
    add_polyline_slab(scene, [(4648.5, -3465.5), (4644.0, -3477.5), (4639.5, -3486.5)],
                      width=1.35, y_offset=0.034, thickness=0.18, mat="StoneWeatheredDE", step=1.2, avoid_asphalt=True, pad_asph=0.22)
    # Cycle 10: carved stone votive candle stand + church hymnal/notice rack inside west gate + 3 stepping paths between headstones
    add_votive_candle_stand(scene, 4611.0, -3494.2, yaw_deg=-20.0)
    add_church_hymn_rack(scene, 4631.2, -3495.4, yaw_deg=8.0)
    add_polyline_slab(scene, [(4614.0, -3494.8), (4620.0, -3495.8), (4628.2, -3495.6)],
                      width=0.86, y_offset=0.032, thickness=0.18, mat="StoneWeatheredDE", step=1.1, avoid_asphalt=True, pad_asph=0.22)
    add_polyline_slab(scene, [(4644.5, -3486.2), (4648.0, -3478.5), (4651.0, -3472.0)],
                      width=0.82, y_offset=0.032, thickness=0.18, mat="StoneWeatheredDE", step=1.1, avoid_asphalt=True, pad_asph=0.22)
    add_polyline_slab(scene, [(4608.6, -3490.8), (4613.4, -3487.2), (4617.4, -3483.8)],
                      width=0.80, y_offset=0.032, thickness=0.18, mat="StoneWeatheredDE", step=1.1, avoid_asphalt=True, pad_asph=0.22)
    return (tx, tz)


# ---------------------------------------------------------------------------
# Hero 2: Sparkasse white modernist stepped corner building
# ---------------------------------------------------------------------------
def build_sparkasse_corner(scene, bld, spec):
    """Enhance the iconic white stepped corner Sparkasse building at (4687,-3652)
    with bright white facades, red SPARKASSE KASSEL fascia, recessed upper balconies,
    and stepped white parapet terrace."""
    cx, cz = _bld_center(bld)
    y0 = bld.plinth_top_y
    y_eave = bld.eave_y
    roof_y = y_eave + 0.55

    # Bright white parapet coping bands following actual roof edge frames
    for fi_p in range(len(bld.footprint)):
        fr_p = bld.faces[str(fi_p)]
        yaw_p = math.atan2(fr_p["uz"], fr_p["ux"])
        u_p = fr_p["L"] * 0.5
        pcx = fr_p["p0"][0] + fr_p["ux"] * u_p
        pcz = fr_p["p0"][1] + fr_p["uz"] * u_p
        add_oriented_bar(scene, pcx, roof_y - 0.02, pcz, yaw_p, fr_p["L"] + 0.20, 0.42, 0.62, "SparkasseWhiteDE")
    # Stepped modern penthouse set back on roof
    add_world_box(scene, cx - 4.2, roof_y, cz - 3.8, cx + 2.4, roof_y + 2.7, cz + 3.8, "SparkasseWhiteDE")

    # Identify street-facing faces (south & east toward Frankfurter/Dennhaeuser)
    faces = [(i, bld.faces[str(i)]) for i in range(len(bld.footprint))]
    # Add wrap-around red SPARKASSE fascia & gleaming banking hall glass on the two longest street faces
    faces_sorted = sorted(faces, key=lambda t: -t[1]["L"])
    for ei, fr in faces_sorted[:3]:
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        if L < 6.0:
            continue
        yaw = math.atan2(uz, ux)
        # Red Sparkasse fascia band above ground floor
        uc = L * 0.5
        fx = p0x + ux * uc + nx * 0.10
        fz = p0z + uz * uc + nz * 0.10
        add_oriented_bar(scene, fx, y0 + 3.25, fz, yaw, min(L - 0.5, 10.5), 0.14, 0.72, "SparkasseRedDE")
        # White horizontal balcony slab bands at floor levels 1..3
        for fl in range(1, bld.floors):
            yb = y0 + fl * bld.floor_h
            add_oriented_bar(scene, p0x + ux * uc + nx * 0.35, yb - 0.06, p0z + uz * uc + nz * 0.35, yaw, min(L - 0.4, 10.2), 0.85, 0.14, "SparkasseWhiteDE")
            add_oriented_bar(scene, p0x + ux * uc + nx * 0.72, yb + 0.45, p0z + uz * uc + nz * 0.72, yaw, min(L - 0.4, 10.2), 0.06, 0.82, "SparkasseWhiteDE")

    # Red-background SPARKASSE KASSEL sign on the east/south face
    try:
        skey = scene.mat_bank.make_shop_sign_tex("SPARKASSE KASSEL", bg_rgb=(198, 26, 32), fg_rgb=(255, 255, 255))
        fr0 = faces_sorted[0][1]
        p0x, p0z = fr0["p0"]
        yaw = math.atan2(fr0["uz"], fr0["ux"])
        L = fr0["L"]
        u_mid = L * 0.5
        sx = p0x + fr0["ux"] * u_mid + fr0["nx"] * 0.19
        sz = p0z + fr0["uz"] * u_mid + fr0["nz"] * 0.19
        add_oriented_bar(scene, sx, y0 + 3.48, sz, yaw, min(5.4, L * 0.72), 0.08, 0.68, skey)
    except Exception as e:
        print("  sparkasse sign skip:", e)


# ---------------------------------------------------------------------------
# Hero 3: Mahmud Moschee (emerald dome + slender minaret + arched portal)
# ---------------------------------------------------------------------------
def add_mahmud_moschee(scene, bld):
    cx, cz = _bld_center(bld)
    gy = bld.y_base
    y_eave = bld.eave_y
    roof_y = y_eave + 0.55

    # Large central emerald dome with white drum + gold finial
    d_drum_h = 1.6
    d_rad = 5.4
    add_world_cyl(scene, cx, cz, roof_y, roof_y + d_drum_h, d_rad + 0.35, "PlasterWhiteDE", segs=20, cap_top=False)
    # Stepped dome profile (3 stacked truncated cylinders shrinking to apex)
    add_world_cyl(scene, cx, cz, roof_y + d_drum_h, roof_y + d_drum_h + 2.2, d_rad, "MosqueGreenDomeDE", segs=20, cap_top=False)
    add_world_cyl(scene, cx, cz, roof_y + d_drum_h + 2.2, roof_y + d_drum_h + 4.1, d_rad * 0.78, "MosqueGreenDomeDE", segs=20, cap_top=False)
    add_world_cyl(scene, cx, cz, roof_y + d_drum_h + 4.1, roof_y + d_drum_h + 5.5, d_rad * 0.46, "MosqueGreenDomeDE", segs=20, cap_top=False)
    add_world_cyl(scene, cx, cz, roof_y + d_drum_h + 5.5, roof_y + d_drum_h + 6.5, d_rad * 0.16, "MosqueGreenDomeDE", segs=16, cap_top=True)
    # Gold finial atop dome
    add_world_cyl(scene, cx, cz, roof_y + d_drum_h + 6.5, roof_y + d_drum_h + 8.6, 0.11, "GoldCrossDE", segs=8, cap_top=True)

    # Slender minaret at SW corner clear of asphalt (5215.5, -3189.5)
    mx, mz = 5215.5, -3189.5
    if not is_clear_of_asphalt(scene, mx, mz, pad=0.7):
        mx, mz = 5218.5, -3191.5
    gy_m = sample_ground_y(scene.fsb, mx, mz)
    # Square base tower
    add_world_box(scene, mx - 1.35, gy_m - 1.8, mz - 1.35, mx + 1.35, gy_m + 8.8, mz + 1.35, "PlasterWhiteDE")
    # First balcony gallery
    add_world_cyl(scene, mx, mz, gy_m + 8.8, gy_m + 9.45, 1.62, "SandstoneBuffDE", segs=12, cap_top=True)
    add_world_cyl(scene, mx, mz, gy_m + 9.45, gy_m + 10.2, 1.52, "GalvSteelDE", segs=12, cap_top=False)
    # Slender cylindrical shaft
    add_world_cyl(scene, mx, mz, gy_m + 8.8, gy_m + 19.5, 0.88, "PlasterWhiteDE", segs=12, cap_top=False)
    # Second balcony gallery
    add_world_cyl(scene, mx, mz, gy_m + 16.2, gy_m + 16.65, 1.34, "SandstoneBuffDE", segs=12, cap_top=True)
    add_world_cyl(scene, mx, mz, gy_m + 16.65, gy_m + 17.25, 1.26, "GalvSteelDE", segs=12, cap_top=False)
    # Conical pointed green minaret roof + gold finial
    add_world_cyl(scene, mx, mz, gy_m + 19.5, gy_m + 20.1, 1.12, "SandstoneBuffDE", segs=12, cap_top=True)
    add_world_cyl(scene, mx, mz, gy_m + 20.1, gy_m + 25.4, 0.82, "MosqueGreenDomeDE", segs=12, cap_top=False)
    add_world_cyl(scene, mx, mz, gy_m + 25.4, gy_m + 27.2, 0.12, "MosqueGreenDomeDE", segs=8, cap_top=True)
    add_world_cyl(scene, mx, mz, gy_m + 27.2, gy_m + 28.4, 0.07, "GoldCrossDE", segs=8, cap_top=True)

    # Arched entrance portal on SE facing Dennhaeuser Str.
    yaw_p = math.radians(42.0)
    px, pz = cx + 6.2, cz + 5.2
    if not is_asphalt(scene.fsb, px, pz):
        add_oriented_bar(scene, px, gy + 2.4, pz, yaw_p, 3.2, 0.55, 4.8, "SandstoneBuffDE")
        add_oriented_bar(scene, px, gy + 2.1, pz, yaw_p, 1.9, 0.62, 3.5, "TimberFrameDarkDE")
        add_oriented_bar(scene, px, gy + 5.1, pz, yaw_p, 3.8, 0.72, 0.45, "SandstoneDarkDE")
    # Small decorative arched windows along SE side
    for k in (-2.5, 2.5):
        wx_w = cx + 6.0 + k * 0.7
        wz_w = cz + 5.0 - k * 0.7
        if not is_asphalt(scene.fsb, wx_w, wz_w):
            add_oriented_bar(scene, wx_w, gy + 4.2, wz_w, yaw_p, 1.1, 0.14, 2.3, "THA7WindowAtlasDE")


# ---------------------------------------------------------------------------
# Hero 4: Friedhofskapelle Niederzwehren (stone chapel + roof bell-cot/turret)
# ---------------------------------------------------------------------------
def add_friedhofskapelle(scene, bld):
    cx, cz = _bld_center(bld)
    gy = bld.y_base
    y_eave = bld.eave_y
    # Cycle 5: pitched dark slate gable roof above the flat parapet (for 8-edge chapel polygon)
    y_rb = y_eave + 0.56
    roof_top = y_eave + 3.45
    # Ridge roughly SW-NE (chapel long axis from (4696.9,-3309.6) to (4711.5,-3307.5) ~ ESE)
    r0 = (cx - 4.6, cz - 0.42)
    r1 = (cx + 4.6, cz + 0.42)
    for side_r in (-1.0, 1.0):
        e0x, e0z = r0[0] - 0.35, r0[1] + side_r * 3.4
        e1x, e1z = r1[0] + 0.35, r1[1] + side_r * 3.4
        q = [
            scene.to_local(e0x, y_rb, e0z),
            scene.to_local(e1x, y_rb, e1z),
            scene.to_local(r1[0], roof_top, r1[1]),
            scene.to_local(r0[0], roof_top, r0[1]),
        ]
        scene.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], "roof_slate_de", force_up=True)
    # Gable wall triangles at both ends
    for gx_, gz_, gdir in ((r0[0], r0[1], -1.0), (r1[0], r1[1], 1.0)):
        p_l = scene.to_local(gx_, y_rb, gz_ - 3.25)
        p_r = scene.to_local(gx_, y_rb, gz_ + 3.25)
        p_m = scene.to_local(gx_, roof_top, gz_)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_l, p_r, p_m)], "SandstoneBuffDE",
                            uvs=[(0.0, 0.0), (3.2, 0.0), (1.6, 1.4)], smooth=False)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_l, p_m, p_r)], "SandstoneBuffDE",
                            uvs=[(0.0, 0.0), (1.6, 1.4), (3.2, 0.0)], smooth=False)

    # Roof bell-cot / turret at ridge center sitting cleanly on ridge
    t_bot = roof_top - 0.55
    # 4 corner sandstone posts + open belfry
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_world_box(scene, cx + sx * 0.82 - 0.16, t_bot, cz + sz * 0.82 - 0.16,
                          cx + sx * 0.82 + 0.16, roof_top + 2.1, cz + sz * 0.82 + 0.16, "SandstoneBuffDE")
    # Belfry cap + bell + pyramid copper spire + gold cross
    add_world_box(scene, cx - 1.12, roof_top + 2.1, cz - 1.12, cx + 1.12, roof_top + 2.38, cz + 1.12, "SandstoneDarkDE")
    add_world_cyl(scene, cx, cz, t_bot + 0.4, roof_top + 1.55, 0.32, "GoldCrossDE", segs=8, cap_top=True)
    add_world_cyl(scene, cx, cz, roof_top + 2.38, roof_top + 5.2, 1.05, "CopperPatinaDE", segs=8, cap_top=True)
    add_world_cyl(scene, cx, cz, roof_top + 4.55, roof_top + 4.95, 0.22, "GoldCrossDE", segs=8, cap_top=True)
    add_world_box(scene, cx - 0.05, roof_top + 5.2, cz - 0.05, cx + 0.05, roof_top + 6.7, cz + 0.05, "GoldCrossDE")
    add_world_box(scene, cx - 0.38, roof_top + 6.1, cz - 0.05, cx + 0.38, roof_top + 6.22, cz + 0.05, "GoldCrossDE")

    # Arched chapel windows along SE & SW faces + a small entrance porch
    for k in (-1.6, 1.6):
        add_oriented_bar(scene, cx + 6.2 + k * 0.6, gy + 2.9, cz + 6.4 - k * 0.6, math.radians(42.0), 1.05, 0.14, 2.4, "SandstoneDarkDE")
        add_oriented_bar(scene, cx + 6.2 + k * 0.6, gy + 2.9, cz + 6.4 - k * 0.6, math.radians(42.0), 0.76, 0.18, 2.05, "StainedGlassDE")
    # Cycle 6: crisp cast-bronze memorial plaque on sandstone tablet beside chapel entrance + bolted frame
    px_plq = cx - 2.95
    pz_plq = cz + 3.68
    gy_pq = sample_ground_y(scene.fsb, px_plq, pz_plq)
    add_oriented_bar(scene, px_plq, gy_pq + 1.72, pz_plq, math.radians(6.0), 1.65, 0.16, 1.12, "StoneWeatheredDE")
    add_oriented_bar(scene, px_plq, gy_pq + 1.72, pz_plq + 0.10, math.radians(6.0), 1.24, 0.07, 0.74, "BronzePlaqueDarkDE")
    try:
        cp_key = scene.mat_bank.make_shop_sign_tex("FRIEDHOFSKAPELLE  NIEDERZWEHREN  1904", bg_rgb=(38, 32, 22), fg_rgb=(214, 184, 108))
        add_oriented_bar(scene, px_plq, gy_pq + 1.72, pz_plq + 0.145, math.radians(6.0), 1.14, 0.04, 0.64, cp_key)
    except Exception:
        pass
    for bx_r, bz_r in ((-0.52, 1.48), (0.52, 1.48), (-0.52, 1.96), (0.52, 1.96)):
        add_oriented_bar(scene, px_plq + bx_r, gy_pq + bz_r, pz_plq + 0.13, math.radians(6.0), 0.07, 0.05, 0.07, "GoldCrossDE")


# ---------------------------------------------------------------------------
# Hero 5: Freiwillige Feuerwehr Kassel-Niederzwehren (red bay doors + fascia)
# ---------------------------------------------------------------------------
def add_fire_station_details(scene, bld):
    """Align red fascia, FEUERWEHR sign and 3 ribbed red sectional bay doors to actual street-facing face."""
    y0 = bld.plinth_top_y
    y_eave = bld.eave_y
    n_edges = len(bld.footprint)
    cands = []
    for i in range(n_edges):
        fr_i = bld.faces[str(i)]
        cands.append((i, fr_i["L"], fr_i["nx"], fr_i["nz"]))
    east_faces = [c for c in cands if c[2] > 0.3]
    ei, L, _, _ = (max(east_faces, key=lambda t: t[1]) if east_faces else max(cands, key=lambda t: t[1]))
    fr = bld.faces[str(ei)]
    yaw_f = math.atan2(fr["uz"], fr["ux"])
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    uc = L * 0.5
    fx = p0x + ux * uc + nx * 0.12
    fz = p0z + uz * uc + nz * 0.12
    add_oriented_bar(scene, fx, y_eave - 0.38, fz, yaw_f, L - 0.3, 0.22, 0.95, "FeuerwehrRedDE")
    for frac in (0.18, 0.50, 0.82):
        ud = L * frac
        dcx = p0x + ux * ud + nx * 0.09
        dcz = p0z + uz * ud + nz * 0.09
        add_oriented_bar(scene, dcx, y0 + 2.0, dcz, yaw_f, 3.1, 0.18, 4.05, "FeuerwehrRedDE")
        for r_i in range(6):
            yy = y0 + 0.35 + r_i * 0.58
            add_oriented_bar(scene, dcx + nx * 0.10, yy, dcz + nz * 0.10, yaw_f, 2.95, 0.08, 0.09, "RedSteelDE")
        for g_i in (-0.95, 0.0, 0.95):
            gx = dcx + ux * g_i + nx * 0.11
            gz = dcz + uz * g_i + nz * 0.11
            add_oriented_bar(scene, gx, y0 + 3.25, gz, yaw_f, 0.78, 0.08, 0.62, "THA7WindowAtlasDE")
    try:
        skey = scene.mat_bank.make_shop_sign_tex("FEUERWEHR NIEDERZWEHREN", bg_rgb=(192, 24, 24), fg_rgb=(255, 255, 255))
        add_oriented_bar(scene, fx + nx * 0.10, y_eave - 0.38, fz + nz * 0.10, yaw_f, min(11.0, L - 1.0), 0.10, 0.72, skey)
    except Exception as e:
        print("  feuerwehr sign skip:", e)


# ---------------------------------------------------------------------------
# Hero 6: Lighthouse modern apartment facade fins & ribbon windows
# ---------------------------------------------------------------------------
def add_lighthouse_facade(scene, bld):
    """Modern horizontal ribbon windows + projecting white balconies with butter-yellow fascia on actual faces."""
    y0 = bld.plinth_top_y
    n_edges = len(bld.footprint)
    edges = sorted([(i, bld.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
    for ei, L in edges[:3]:
        if L < 7.5:
            continue
        fr = bld.faces[str(ei)]
        yaw_f = math.atan2(fr["uz"], fr["ux"])
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        span = min(L - 1.2, 10.5)
        uc = L * 0.5
        cx_w = p0x + ux * uc
        cz_w = p0z + uz * uc
        for fl in range(1, bld.floors):
            yb = y0 + fl * bld.floor_h
            add_oriented_bar(scene, cx_w + nx * 0.10, yb + 1.15, cz_w + nz * 0.10, yaw_f, span, 0.14, 1.38, "DarkMetalFrameDE")
            add_oriented_bar(scene, cx_w + nx * 0.16, yb + 1.15, cz_w + nz * 0.16, yaw_f, span - 0.3, 0.10, 1.14, "THA7WindowAtlasDE")
            add_oriented_bar(scene, cx_w + nx * 0.80, yb - 0.08, cz_w + nz * 0.80, yaw_f, span + 0.5, 1.35, 0.16, "SparkasseWhiteDE")
            add_oriented_bar(scene, cx_w + nx * 1.42, yb + 0.50, cz_w + nz * 1.42, yaw_f, span + 0.5, 0.08, 1.0, "PlasterButterDE")


# ---------------------------------------------------------------------------
# Maerchenviertel Fachwerk timber beams + dormers
# ---------------------------------------------------------------------------
def add_fachwerk_details(scene, bld, seed=1):
    """Cycle 5 rich Fachwerk village timber framing: 3D jettied upper floor overhangs,
    corner & bay vertical posts, horizontal bressummer beams, diagonal St. Andrew's cross
    Sträben braces on every wall bay, shaped gable king-post & struts, decorative gable
    knee braces, overhanging eaves rafters, flower boxes, and carved wooden house signs."""
    rng = random.Random(seed)
    fp = bld.footprint
    n_edges = len(fp)
    y0 = bld.plinth_top_y
    y1 = bld.eave_y
    h_wall = y1 - y0
    if h_wall < 3.2:
        return
    is_jetty = (bld.roof in ("gable", "hip") and h_wall >= 5.4 and seed % 3 != 0)
    for ei in range(n_edges):
        fr = bld.faces[str(ei)]
        L = fr["L"]
        if L < 4.0:
            continue
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]

        def emit_beam_u(u_a, u_b, ya, yb, mat="TimberFrameDarkDE", d_out=0.08):
            ya0 = y0 + ya
            yb0 = y0 + yb
            if yb0 > y1 - 0.08:
                yb0 = y1 - 0.04
            if yb0 <= ya0 + 0.06:
                return
            pa = scene.to_local(p0x + ux * u_a + nx * d_out, ya0, p0z + uz * u_a + nz * d_out)
            pb = scene.to_local(p0x + ux * u_b + nx * d_out, ya0, p0z + uz * u_b + nz * d_out)
            pc = scene.to_local(p0x + ux * u_b + nx * d_out, yb0, p0z + uz * u_b + nz * d_out)
            pd = scene.to_local(p0x + ux * u_a + nx * d_out, yb0, p0z + uz * u_a + nz * d_out)
            e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
            e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
            cnx = e1[1] * e2[2] - e1[2] * e2[1]
            cny = e1[2] * e2[0] - e1[0] * e2[2]
            pts = (pa, pb, pc, pd) if (cnx * nx + cny * (-nz) >= 0.0) else (pb, pa, pd, pc)
            idxs = [scene.mesh.add_vert(*p) for p in pts]
            scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (L / 2.5, 0.0), (L / 2.5, 0.25), (0.0, 0.25)])

        def emit_diag_u(u_a, ya, u_b, yb, mat="TimberFrameWarmDE", d_out=0.085, thick=0.14):
            """Diagonal timber St. Andrew's brace / strut wall quad."""
            ya0, yb0 = y0 + ya, y0 + yb
            if max(ya0, yb0) > y1 - 0.05:
                return
            dx_b = (u_b - u_a)
            dy_b = (yb0 - ya0)
            dl = math.hypot(dx_b, dy_b) or 1.0
            # perpendicular in wall plane
            px_u = -dy_b / dl * thick * 0.5
            py_u = dx_b / dl * thick * 0.5
            pa = scene.to_local(p0x + ux * (u_a + px_u) + nx * d_out, ya0 + py_u, p0z + uz * (u_a + px_u) + nz * d_out)
            pb = scene.to_local(p0x + ux * (u_b + px_u) + nx * d_out, yb0 + py_u, p0z + uz * (u_b + px_u) + nz * d_out)
            pc = scene.to_local(p0x + ux * (u_b - px_u) + nx * d_out, yb0 - py_u, p0z + uz * (u_b - px_u) + nz * d_out)
            pd = scene.to_local(p0x + ux * (u_a - px_u) + nx * d_out, ya0 - py_u, p0z + uz * (u_a - px_u) + nz * d_out)
            e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
            e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
            cnx = e1[1] * e2[2] - e1[2] * e2[1]
            cny = e1[2] * e2[0] - e1[0] * e2[2]
            pts = (pa, pb, pc, pd) if (cnx * nx + cny * (-nz) >= 0.0) else (pb, pa, pd, pc)
            idxs = [scene.mesh.add_vert(*p) for p in pts]
            scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (dl / 2.5, 0.0), (dl / 2.5, 0.20), (0.0, 0.20)])

        # Sill beam, jettied upper-floor bressummer beam & top wall plate
        emit_beam_u(0.0, L, 0.0, 0.25)
        n_stories = max(1, int(round(h_wall / 2.85)))
        for st in range(1, n_stories):
            sy = st * (h_wall / n_stories)
            j_off = 0.18 if (is_jetty and st == 1) else 0.10
            emit_beam_u(0.0, L, sy - 0.14, sy + 0.14, "TimberFrameDarkDE", d_out=j_off)
            if is_jetty and st == 1 and ei in (0, 1, n_edges - 1):
                # Jetty joist ends protruding under upper overhang (main facades only, compact count)
                n_joists = min(5, max(3, int(round(L / 2.2))))
                for jk in range(n_joists):
                    uj = 0.35 + (L - 0.70) * jk / max(1, n_joists - 1)
                    add_oriented_bar(scene, p0x + ux * uj + nx * 0.24, y0 + sy - 0.16, p0z + uz * uj + nz * 0.24,
                                     math.atan2(uz, ux), 0.20, 0.38, 0.19, "TimberFrameWarmDE")
        emit_beam_u(0.0, L, h_wall - 0.28, h_wall - 0.02)
        # Vertical posts at corners and bay intervals
        n_posts = max(2, int(round(L / 2.90)))
        for p in range(n_posts + 1):
            up = max(0.08, min(L - 0.08, L * p / n_posts))
            emit_beam_u(up - 0.09, up + 0.09, 0.25, h_wall - 0.28, "TimberFrameWarmDE" if (p % 2 == 0) else "TimberFrameDarkDE")
        # Diagonal St. Andrew's Sträben (X braces on main 2 facades, single diagonal on secondary) & corner braces
        bay_w = L / n_posts
        is_primary_face = ei in (0, 1, n_edges - 1)
        for p in range(n_posts):
            ua = L * p / n_posts + 0.16
            ub = L * (p + 1) / n_posts - 0.16
            if ub - ua < 0.55:
                continue
            for st in range(n_stories):
                ya_s = st * (h_wall / n_stories) + 0.16
                yb_s = (st + 1) * (h_wall / n_stories) - 0.20
                if yb_s - ya_s < 0.55:
                    continue
                if (p + st) % 2 == 0:
                    emit_diag_u(ua, ya_s, ub, yb_s, "TimberFrameWarmDE", d_out=0.075 if st == 0 else 0.14, thick=0.13)
                else:
                    emit_diag_u(ua, yb_s, ub, ya_s, "TimberFrameDarkDE", d_out=0.075 if st == 0 else 0.14, thick=0.13)
                if is_primary_face and st == 0 and bay_w >= 1.8:
                    emit_diag_u(ub, ya_s, ua, yb_s, "TimberFrameDarkDE", d_out=0.068, thick=0.11)
            # Corner knee brace at outer ends
            if is_primary_face and p == 0:
                emit_diag_u(0.12, h_wall - 1.05, 0.95, h_wall - 0.28, "TimberFrameDarkDE", d_out=0.08, thick=0.13)
            elif is_primary_face and p == n_posts - 1:
                emit_diag_u(L - 0.95, h_wall - 0.28, L - 0.12, h_wall - 1.05, "TimberFrameDarkDE", d_out=0.08, thick=0.13)

        # Distinctive crafted timber house name sign on primary street wall (if available)
        nm_l = (bld.name or "").lower()
        if (L >= 5.5) and ("b0" in nm_l or "b1" in nm_l or "b2" in nm_l or "b3" in nm_l):
            pass

    # Gable king-post, collar beam, queen struts & overhanging purlin tails on gable end
    if bld.roof in ("gable", "hip") and bld.roof_h > 1.8 and n_edges == 4:
        # Identify longest eave edge & its opposite (gable ends are the short edges flanking the ridge)
        el_sorted = sorted([(i, bld.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
        fr_m = bld.faces[str(el_sorted[0][0])]
        yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
        L_m = fr_m["L"]
        # Gable dormer placed INWARD (-1.15 m) on actual roof slope (4-edge pitched roofs only)
        u_m = L_m * 0.5
        wx_d = fr_m["p0"][0] + fr_m["ux"] * u_m - fr_m["nx"] * 1.15
        wz_d = fr_m["p0"][1] + fr_m["uz"] * u_m - fr_m["nz"] * 1.15
        _fcx, _fcz = _bld_center(bld)
        _fmid_x = fr_m["p0"][0] + fr_m["ux"] * L_m * 0.5
        _fmid_z = fr_m["p0"][1] + fr_m["uz"] * L_m * 0.5
        _fhalf_d = max(1.8, abs((_fcx - _fmid_x) * fr_m["nx"] + (_fcz - _fmid_z) * fr_m["nz"]))
        _y_e = bld.eave_y - 0.08
        _y_r = bld.eave_y + bld.roof_h
        _froof_front = _y_e + (_y_r - _y_e) * ((0.45 + 0.32) / (_fhalf_d + 0.32))
        _froof_front = max(_y_e + 0.10, min(_y_r - 0.65, _froof_front))
        dw_y = _froof_front + 0.50
        add_oriented_bar(scene, wx_d, dw_y, wz_d, yaw_f, 1.58, 1.45, 1.52, "PlasterCreamBrightDE")
        add_oriented_bar(scene, wx_d, dw_y + 0.80, wz_d, yaw_f, 1.78, 1.58, 0.16, "TimberFrameDarkDE")
        add_oriented_bar(scene, wx_d, dw_y + 0.92, wz_d, yaw_f, 1.58, 1.42, 0.12, bld.roof_mat)
        add_oriented_bar(scene, wx_d + fr_m["nx"] * 0.65, dw_y + 0.05, wz_d + fr_m["nz"] * 0.65, yaw_f, 0.88, 0.10, 0.94, "THA7WindowAtlasDE")
        add_oriented_bar(scene, wx_d + fr_m["nx"] * 0.65, dw_y - 0.46, wz_d + fr_m["nz"] * 0.65, yaw_f, 1.02, 0.22, 0.18, "TimberFrameWarmDE")
        add_oriented_bar(scene, wx_d + fr_m["nx"] * 0.66, dw_y - 0.39, wz_d + fr_m["nz"] * 0.66, yaw_f, 0.90, 0.18, 0.12, "FlowerRedDE")
        # Cycle 6: contrasting terracotta/slate roof ridge crest & ridge chimney pots for Maerchenviertel roof-tile contrast
        if len(el_sorted) >= 2:
            fr_opp = bld.faces[str(el_sorted[1][0])]
            rmx = 0.5 * ((fr_m["p0"][0] + fr_m["ux"] * L_m * 0.5) + (fr_opp["p0"][0] + fr_opp["ux"] * fr_opp["L"] * 0.5))
            rmz = 0.5 * ((fr_m["p0"][1] + fr_m["uz"] * L_m * 0.5) + (fr_opp["p0"][1] + fr_opp["uz"] * fr_opp["L"] * 0.5))
            ridge_y = bld.eave_y + bld.roof_h + 0.04
            ridge_mat = "SlateAnthraciteDE" if ("clay" in str(bld.roof_mat)) else "roof_clay_terracotta_de"
            ridge_m2 = "roof_clay_terracotta_de" if ("clay" in str(bld.roof_mat)) else "CopperPatinaDE"
            add_oriented_bar(scene, rmx, ridge_y + 0.08, rmz, yaw_f, max(2.2, L_m * 0.72), 0.24, 0.16, ridge_mat)
            for kpot, u_pot in enumerate((-0.26, 0.26)):
                px_ = rmx + fr_m["ux"] * (L_m * u_pot)
                pz_ = rmz + fr_m["uz"] * (L_m * u_pot)
                add_world_box(scene, px_ - 0.16, ridge_y + 0.05, pz_ - 0.16, px_ + 0.16, ridge_y + 0.86, pz_ + 0.16, "brick_red_de")
                add_world_cyl(scene, px_, pz_, ridge_y + 0.86, ridge_y + 1.16, 0.11, ridge_m2, segs=6, cap_top=True)
        # Exposed rafter purlin tails under eave along main street face only (compact)
        fr_r = fr_m
        Lr = fr_r["L"]
        if Lr >= 5.2:
            nr = min(7, max(3, int(round(Lr / 1.9))))
            ryaw = yaw_f
            for rk in range(nr + 1):
                ur = Lr * rk / nr
                add_oriented_bar(scene, fr_r["p0"][0] + fr_r["ux"] * ur + fr_r["nx"] * 0.28,
                                 bld.eave_y - 0.06, fr_r["p0"][1] + fr_r["uz"] * ur + fr_r["nz"] * 0.28,
                                 ryaw, 0.10, 0.52, 0.11, "TimberFrameDarkDE")


def add_grounded_nvv_pylon(scene, sx, sz, yaw_deg=0.0):
    """Place NVV stop pylon with slope-safe base_y and explicit grounded support post."""
    if not is_clear_of_asphalt(scene, sx, sz, pad=0.85):
        return False
    try:
        by = min(
            scene.fsb.surface_y(sx + ox, sz + oz, mode="max_ground")
            for ox, oz in ((0, 0), (0.65, 0), (-0.65, 0), (0, 0.65), (0, -0.65))
        ) - 0.05
        furniture_de.add_nvv_stop_pylon(scene, (sx, sz), yaw=yaw_deg, base_y=by)
        add_world_box(scene, sx - 0.075, by - 0.55, sz - 0.075, sx + 0.075, by + 1.45, sz + 0.075, "GalvSteelDE")
        add_world_box(scene, sx - 0.07, by + 1.45, sz - 0.07, sx + 0.07, by + 3.38, sz + 0.07, "GalvSteelDE")
        add_world_cyl(scene, sx, sz, by - 0.55, by + 3.35, 0.072, "GalvSteelDE", segs=10, cap_top=True)
        return True
    except Exception as e:
        print("  nvv pylon skip:", e)
        return False


def add_kvg_departure_totem(scene, sx, sz, yaw_deg=0.0):
    """Blue KVG/NVV raised platform departure display totem (grounded)."""
    if not is_clear_of_asphalt(scene, sx, sz, pad=0.65):
        return False
    gy = sample_ground_y(scene.fsb, sx, sz)
    add_world_cyl(scene, sx, sz, gy - 0.45, gy + 2.85, 0.055, "GalvSteelDE", segs=8, cap_top=True)
    yaw = math.radians(yaw_deg)
    add_oriented_bar(scene, sx, gy + 2.45, sz, yaw, 0.62, 0.09, 0.86, "KVGBlueDE")
    add_oriented_bar(scene, sx, gy + 2.58, sz, yaw, 0.50, 0.12, 0.44, "WhiteFrameDE")
    return True


def place_shelter_safe(sc, sx, sz, yaw_deg, bays=2, search_r=8.0):
    """Find nearest asphalt-clear pose around target stop for a bus shelter and place it."""
    L = bays * 2.65
    D = 1.65
    best = None
    for rad_i in range(0, int(search_r / 0.5) + 1):
        step = 0.5
        for ix in range(-rad_i, rad_i + 1):
            for iz in range(-rad_i, rad_i + 1):
                if max(abs(ix), abs(iz)) != rad_i:
                    continue
                cx, cz = sx + ix * step, sz + iz * step
                for dyaw in (0, 8, -8, 16, -16, 30, -30, 45, -45, 90, -90, 180):
                    r2 = math.radians(yaw_deg + dyaw)
                    ca2, sa2 = math.cos(r2), math.sin(r2)
                    good = True
                    for su in (-L / 2, -L / 4, 0.0, L / 4, L / 2):
                        for sv in (-D / 2, 0.0, D / 2):
                            wx = cx + su * ca2 - sv * sa2
                            wz = cz - (su * sa2 + sv * ca2)
                            if is_asphalt(sc.fsb, wx, wz):
                                good = False
                                break
                            for ox, oz in ((0.35, 0), (-0.35, 0), (0, 0.35), (0, -0.35)):
                                if is_asphalt(sc.fsb, wx + ox, wz + oz):
                                    good = False
                                    break
                            if not good:
                                break
                        if not good:
                            break
                    if not good:
                        continue
                    cost = rad_i * step + abs(dyaw) * 0.04
                    if best is None or cost < best[0]:
                        best = (cost, cx, cz, yaw_deg + dyaw)
                    break
        if best is not None and best[0] <= (rad_i + 1) * step * 0.8:
            break
    if best is None:
        return False
    _, cx, cz, yw = best
    try:
        sc.add_bus_shelter((cx, cz), yaw=yw, bays=bays, style="de_glass_dark")
        return True
    except Exception as e:
        print("  shelter skip:", e)
        return False


def add_small_shop_display(sc, bld, sign_text, bg_rgb=(28, 64, 44), fg_rgb=(248, 246, 236), awning_rgb=None):
    """Compact ground-floor glass display + sign bar for 1-floor commercial annex buildings."""
    fr = bld.faces["0"]
    L = fr["L"]
    if L < 3.6:
        return
    y0 = bld.plinth_top_y
    yaw = math.atan2(fr["uz"], fr["ux"])
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    uc = L * 0.5
    span = min(L - 0.8, 4.6)
    cx_w = p0x + ux * uc
    cz_w = p0z + uz * uc
    add_oriented_bar(sc, cx_w + nx * 0.06, y0 + 1.15, cz_w + nz * 0.06, yaw, span, 0.10, 1.55, "THA7WindowAtlasDE")
    add_oriented_bar(sc, cx_w + nx * 0.11, y0 + 0.24, cz_w + nz * 0.11, yaw, span + 0.1, 0.12, 0.12, "DarkMetalFrameDE")
    try:
        skey = sc.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
        add_oriented_bar(sc, cx_w + nx * 0.12, y0 + 2.22, cz_w + nz * 0.12, yaw, span + 0.2, 0.10, 0.46, skey)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Cycle 4 Hero 8: AWO-Altenzentrum Niederzwehren — faithful 3-wing complex
# ---------------------------------------------------------------------------
AWO_EAST_WING = [
    (4649.8, -3537.4), (4661.6, -3537.5), (4662.1, -3548.7), (4659.6, -3550.0),
    (4659.6, -3557.0), (4662.2, -3558.2), (4662.2, -3562.0), (4659.2, -3565.2),
    (4661.4, -3568.2), (4667.8, -3568.3), (4668.1, -3578.2), (4658.4, -3579.2),
    (4657.0, -3577.7), (4651.4, -3577.6), (4650.8, -3576.8), (4649.5, -3554.6),
    (4649.6, -3538.0),
]
AWO_WEST_WING = [
    (4617.4, -3553.4), (4619.0, -3554.6), (4621.1, -3554.4), (4632.9, -3566.0),
    (4637.0, -3566.0), (4648.5, -3554.8), (4648.5, -3571.0), (4613.0, -3571.0),
    (4609.2, -3565.0), (4608.6, -3563.0), (4608.0, -3558.8), (4612.0, -3558.0),
]
AWO_SOUTH_WING = [
    (4613.0, -3571.0), (4648.5, -3571.0), (4649.2, -3576.2), (4645.6, -3580.9),
    (4640.0, -3584.6), (4629.8, -3584.5), (4624.8, -3580.2), (4617.8, -3574.2),
]


def build_awo_altenzentrum(scene, spec):
    """Replace the simplified single-box AWO with 3 faithful articulated polygon wings
    matching the real 40-pt OSM footprint, with varied window bays, recessed balconies,
    central courtyard, entry portico, flat-roof parapet & HVAC detail."""
    wings_spec = [
        {
            "name": "awo_east_streetfront_wing", "poly": AWO_EAST_WING, "floors": 3, "fh": 3.15,
            "wall": "PlasterCreamBrightDE", "roof": "flat", "main_bays": 4, "balc_face": "west",
            "hvac": (-1.2, 2.0), "bulkhead": True,
        },
        {
            "name": "awo_west_courtyard_wing", "poly": AWO_WEST_WING, "floors": 3, "fh": 3.15,
            "wall": "PlasterRoseLightDE", "roof": "flat", "main_bays": 5, "balc_face": "east",
            "hvac": (2.0, -1.0), "bulkhead": False,
        },
        {
            "name": "awo_south_garden_wing", "poly": AWO_SOUTH_WING, "floors": 3, "fh": 3.15,
            "wall": "PlasterWhiteDE", "roof": "flat", "main_bays": 4, "balc_face": "south",
            "hvac": (0.0, 1.2), "bulkhead": True,
        },
    ]
    handles = []
    for wi, ws in enumerate(wings_spec):
        fp = safe_footprint(scene, ws["poly"], min_area=30.0)
        if fp is None:
            continue
        bld = scene.add_building(
            footprint_xz=fp,
            floors=ws["floors"],
            floor_h=ws["fh"],
            roof="flat",
            roof_mat="concrete_conc",
            wall_mat=ws["wall"],
            plinth_h=0.65,
            mask=False,
            collider=True,
            name=ws["name"],
        )
        n_edges = len(bld.footprint)
        # Helper: test if a world XZ point lies inside another AWO wing polygon
        all_awo_polys = [(ws2["name"], ws2["poly"]) for ws2 in wings_spec]

        def _pt_in_awo(px, pz, own_name):
            for nm2, poly2 in all_awo_polys:
                if nm2 == own_name:
                    continue
                ins = False
                n2 = len(poly2)
                j2 = n2 - 1
                for ii in range(n2):
                    xi, zi = poly2[ii]
                    xj, zj = poly2[j2]
                    if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / (zj - zi + 1e-12) + xi):
                        ins = not ins
                    j2 = ii
                if ins:
                    return True
            return False

        # Rank faces by length; attach varied recessed window grids on long faces (>=5.2m),
        # skipping faces that sit against a touching wing.
        edge_info = []
        for ei in range(n_edges):
            fr = bld.faces[str(ei)]
            um = fr["L"] * 0.5
            mxx = fr["p0"][0] + fr["ux"] * um
            mzz = fr["p0"][1] + fr["uz"] * um
            blocked = _pt_in_awo(mxx + fr["nx"] * 0.45, mzz + fr["nz"] * 0.45, ws["name"])
            edge_info.append((ei, fr["L"], fr["nx"], fr["nz"], fr, blocked))
        edge_info.sort(key=lambda t: -t[1])
        balc_face_id = None
        for rank, (ei, L, nx, nz, fr, blocked) in enumerate(edge_info):
            if blocked or L < 6.8:
                continue
            bays = max(1, min(3 if (L >= 18.0 and ws["main_bays"] >= 4) else 2, int(round(L / 6.0))))
            style = "raffstore_burgundy" if (wi == 1 and rank == 0) else "casement_de"
            fmat = "WhiteFrameDE" if (ei % 2 == 0) else "DarkMetalFrameDE"
            bld.add_window_grid(str(ei), floors=ws["floors"], bays=bays, style=style, recess=0.12, frame_mat=fmat)
            # Track a suitable balcony face (courtyard/street/garden facing, clear of other wings)
            if balc_face_id is None and L >= 6.5 and (not blocked):
                um = L * 0.5
                mxx = fr["p0"][0] + fr["ux"] * um
                mzz = fr["p0"][1] + fr["uz"] * um
                if not _pt_in_awo(mxx + nx * 1.5, mzz + nz * 1.5, ws["name"]):
                    balc_face_id = (ei, L, nx, nz, bays)
        # Recessed balconies (structurally collision-safe French balcony doors + slabs)
        if balc_face_id is not None:
            bei, bL, bnx, bnz, bbays = balc_face_id
            if bbays >= 2 and bL >= 6.5:
                bidx = [1] if bbays < 4 else [1, 2]
                bld.add_balcony_stack(
                    str(bei), bay_indices=bidx, floors=[1, 2], depth=1.18,
                    style="metal_railing", parapet_h=1.0, flowers="none", frame_mat="WhiteFrameDE",
                )
        # Entry door / portico on secondary non-blocked edge
        for de, dL, dnx, dnz, dfr, dblk in edge_info[2:]:
            if not dblk and dL >= 4.5:
                bld.add_entry_door(str(de), width=1.15, height=2.28, with_canopy=True)
                break
        handles.append(bld)

        # Flat-roof parapet trim & rooftop HVAC + stair bulkhead detail
        cx_, cz_ = _bld_center(bld)
        roof_deck = bld.eave_y + 0.18
        par_top = bld.eave_y + 0.55
        # Secondary white/light concrete parapet coping accent on longest face
        fr0 = edge_info[0][4]
        yaw0 = math.atan2(fr0["uz"], fr0["ux"])
        u0_ = fr0["L"] * 0.5
        pcx = fr0["p0"][0] + fr0["ux"] * u0_
        pcz = fr0["p0"][1] + fr0["uz"] * u0_
        add_oriented_bar(scene, pcx, par_top + 0.06, pcz, yaw0, fr0["L"] + 0.12, 0.26, 0.16, "ConcreteLightDE")
        # Rooftop stair/elevator bulkhead on east & south wings
        if ws["bulkhead"]:
            bx_, bz_ = cx_, cz_
            add_world_box(scene, bx_ - 2.4, roof_deck, bz_ - 1.9, bx_ + 2.4, roof_deck + 2.35, bz_ + 1.9, ws["wall"])
            add_world_box(scene, bx_ - 2.55, roof_deck + 2.35, bz_ - 2.05, bx_ + 2.55, roof_deck + 2.55, bz_ + 2.05, "ConcreteLightDE")
            add_oriented_bar(scene, bx_, roof_deck + 1.15, bz_ + 1.94, 0.0, 1.0, 0.10, 1.55, "DarkMetalFrameDE")
            add_oriented_bar(scene, bx_, roof_deck + 1.15, bz_ + 1.99, 0.0, 0.82, 0.06, 1.35, "THA7WindowAtlasDE")
        # Rooftop HVAC units + supply duct
        hx_, hz_ = cx_ + ws["hvac"][0], cz_ + ws["hvac"][1]
        add_world_box(scene, hx_ - 1.15, roof_deck, hz_ - 0.85, hx_ + 1.15, roof_deck + 1.15, hz_ + 0.85, "GalvSteelDE")
        add_world_box(scene, hx_ - 1.22, roof_deck + 1.15, hz_ - 0.92, hx_ + 1.22, roof_deck + 1.28, hz_ + 0.92, "ConcreteLightDE")
        for vk in (-0.55, 0.0, 0.55):
            add_oriented_bar(scene, hx_ + vk, roof_deck + 0.62, hz_ + 0.86, 0.0, 0.36, 0.06, 0.72, "DarkMetalFrameDE")
        # Rooftop solar thermal panel bank on west wing
        if wi == 1:
            add_oriented_bar(scene, cx_ - 1.4, roof_deck + 0.45, cz_ + 0.8, math.radians(-22.0), 3.4, 1.6, 0.12, "DarkMetalFrameDE")
            add_oriented_bar(scene, cx_ + 2.3, roof_deck + 0.45, cz_ + 0.8, math.radians(-22.0), 3.4, 1.6, 0.12, "DarkMetalFrameDE")

    # Central courtyard garden between the 3 wings (4618..4646, -3548..-3568) — planters & benches
    # Cycle 5: covered timber pergola/terrace awning, paved courtyard walk, bike racks & bikes,
    # ground-floor courtyard entrances with glazed doors already added; move planters/benches to verified clear spots.
    c_y = 147.90
    # Paved courtyard promenade walk along north courtyard edge (verified clear, not in any wing)
    add_polyline_slab(scene, [(4626.5, -3549.5), (4633.0, -3552.0), (4641.0, -3553.0), (4647.0, -3553.5)],
                      width=1.75, y_offset=0.036, thickness=0.16, mat="block_warm_de", step=1.5, avoid_asphalt=True, pad_asph=0.2)
    # Covered timber terrace pergola in courtyard (4632.5..4640.5, -3562.5..-3557.0)
    px0, px1 = 4632.2, 4640.8
    pz0, pz1 = -3562.4, -3556.8
    post_h = 2.65
    for sx_ in (px0, px1):
        for sz_ in (pz0, pz1):
            pg = sample_ground_y(scene.fsb, sx_, sz_)
            add_world_box(scene, sx_ - 0.11, pg - 0.55, sz_ - 0.11, sx_ + 0.11, pg + post_h, sz_ + 0.11, "TimberFrameDarkDE")
            add_world_box(scene, sx_ - 0.22, pg - 0.55, sz_ - 0.22, sx_ + 0.22, pg + 0.22, sz_ + 0.22, "StoneWeatheredDE")
    # Longitudinal pergola beams & cross rafters
    mid_y = max(sample_ground_y(scene.fsb, 0.5 * (px0 + px1), pz0), sample_ground_y(scene.fsb, 0.5 * (px0 + px1), pz1)) + post_h
    add_world_box(scene, px0 - 0.35, mid_y - 0.10, pz0 - 0.10, px1 + 0.35, mid_y + 0.14, pz0 + 0.10, "TimberFrameWarmDE")
    add_world_box(scene, px0 - 0.35, mid_y - 0.10, pz1 - 0.10, px1 + 0.35, mid_y + 0.14, pz1 + 0.10, "TimberFrameWarmDE")
    n_raft = 8
    for rk in range(n_raft):
        rx_ = px0 - 0.25 + (px1 - px0 + 0.50) * rk / (n_raft - 1)
        add_world_box(scene, rx_ - 0.06, mid_y + 0.14, pz0 - 0.38, rx_ + 0.06, mid_y + 0.28, pz1 + 0.38, "TimberFrameDarkDE")
    # Striped fabric awning canopy stretched over half of pergola
    pa = scene.to_local(px0 - 0.20, mid_y + 0.31, pz0 - 0.30)
    pb = scene.to_local(px1 + 0.20, mid_y + 0.31, pz0 - 0.30)
    pc = scene.to_local(px1 + 0.20, mid_y + 0.02, 0.5 * (pz0 + pz1))
    pd = scene.to_local(px0 - 0.20, mid_y + 0.02, 0.5 * (pz0 + pz1))
    scene.mesh.add_quad_auto_uv(pa, pb, pc, pd, "AwningOchreDE")
    scene.mesh.add_quad_auto_uv(pd, pc, pb, pa, "AwningOchreDE")
    # Timber courtyard bench & bistro table under pergola
    add_world_box(scene, px0 + 1.2, c_y + 0.38, pz0 + 0.35, px0 + 2.6, c_y + 0.48, pz0 + 0.85, "TimberFrameWarmDE")
    add_world_box(scene, px0 + 1.3, c_y - 0.10, pz0 + 0.50, px0 + 1.45, c_y + 0.38, pz0 + 0.68, "plinth_dark_de")
    add_world_box(scene, px0 + 2.35, c_y - 0.10, pz0 + 0.50, px0 + 2.50, c_y + 0.38, pz0 + 0.68, "plinth_dark_de")
    # Relocated planters & park benches on verified courtyard clear ground
    for px_, pz_ in ((4630.5, -3555.5), (4642.5, -3563.5), (4637.0, -3563.8)):
        if is_clear_of_asphalt(scene, px_, pz_, pad=0.8):
            try:
                furniture_de.add_hex_concrete_planter(scene, (px_, pz_), yaw=20.0, with_shrub=True, seed=int(abs(px_ * 3 + pz_)))
            except Exception:
                pass
    for bx_, bz_, dy_ in ((4632.0, -3562.5, 75.0), (4639.0, -3562.5, 105.0)):
        if is_clear_of_asphalt(scene, bx_, bz_, pad=0.8):
            try:
                furniture_de.add_german_park_bench(scene, (bx_, bz_), yaw=dy_, length=1.75)
            except Exception:
                pass
    # Cycle 6: AWO courtyard flowering shrub beds (FlowerRedDE/FlowerPinkDE) around promenade & garden edge
    for sb_x, sb_z, sb_yw, sb_f, sb_sd in (
        (4628.6, -3558.2, 72.0, "FlowerRedDE", 6301),
        (4641.2, -3555.6, 98.0, "FlowerPinkDE", 6302),
        (4635.8, -3564.6, 8.0, "FlowerRedDE", 6303),
    ):
        if is_clear_of_asphalt(scene, sb_x, sb_z, pad=0.85):
            add_shrub_bed(scene, sb_x, sb_z, yaw_deg=sb_yw, length=1.65, width=0.78, flower_mat=sb_f, seed=sb_sd)
    # Cycle 11: potted ivy planters along AWO courtyard wall
    for iv_x, iv_z, iv_yw, iv_f in (
        (4628.5, -3553.0, 75.0, "FlowerRedDE"),
        (4644.0, -3551.5, 95.0, "FlowerPinkDE"),
        (4645.0, -3543.0, 105.0, "FlowerYellowDE"),
    ):
        if is_clear_of_asphalt(scene, iv_x, iv_z, pad=0.75):
            add_ivy_wall_planter(scene, iv_x, iv_z, yaw_deg=iv_yw, flower_mat=iv_f)
    # Cycle 7: warm low-bollard path lights + compact stone garden basin in AWO courtyard
    for plx_, plz_ in ((4628.8, -3550.8), (4644.2, -3554.2), (4636.4, -3550.4)):
        add_path_bollard_light(scene, plx_, plz_, height=0.92)
    if is_clear_of_asphalt(scene, 4633.2, -3558.8, pad=0.7):
        add_memorial_basin(scene, 4633.2, -3558.8)
    # Cycle 8: AWO courtyard terracotta potted-plant clusters around pergola & promenade
    for ptx_, ptz_, pfm in (
        (4634.2, -3555.2, "FlowerRedDE"), (4638.8, -3555.4, "FlowerPinkDE"),
        (4643.8, -3556.0, "FlowerYellowDE"), (4631.5, -3560.4, "FlowerPinkDE"),
    ):
        if is_clear_of_asphalt(scene, ptx_, ptz_, pad=0.55):
            add_terracotta_plant(scene, ptx_, ptz_, scale=1.08, flower_mat=pfm)
    # Galvanized steel bicycle racks + parked bicycles along north courtyard edge (4630..4642, -3554.5)
    for bk_i, (bx_, bz_) in enumerate(((4629.5, -3554.8), (4631.3, -3554.3), (4633.1, -3553.8), (4634.9, -3553.4))):
        if is_clear_of_asphalt(scene, bx_, bz_, pad=0.7):
            gy_b = sample_ground_y(scene.fsb, bx_, bz_)
            # Hoop rack
            add_world_box(scene, bx_ - 0.42, gy_b, bz_ + 0.05, bx_ - 0.35, gy_b + 0.78, bz_ + 0.12, "GalvSteelDE")
            add_world_box(scene, bx_ + 0.35, gy_b, bz_ + 0.05, bx_ + 0.42, gy_b + 0.78, bz_ + 0.12, "GalvSteelDE")
            add_world_box(scene, bx_ - 0.42, gy_b + 0.72, bz_ + 0.05, bx_ + 0.42, gy_b + 0.79, bz_ + 0.12, "GalvSteelDE")
            if bk_i % 2 == 0:
                # Parked bicycle silhouette: 2 wheels, frame triangle, handlebars, saddle
                for wx_w in (bx_ - 0.62, bx_ + 0.62):
                    add_world_cyl(scene, wx_w, bz_ - 0.18, gy_b + 0.02, gy_b + 0.68, 0.33, "CarTireDE", segs=10, cap_top=True)
                    add_world_cyl(scene, wx_w, bz_ - 0.18, gy_b + 0.12, gy_b + 0.58, 0.22, "CarRimDE", segs=8, cap_top=True)
                add_wire_segment(scene, bx_ - 0.62, gy_b + 0.34, bz_ - 0.18, bx_ - 0.05, gy_b + 0.68, bz_ - 0.18, "BikeFrameBlueDE", thick=0.028)
                add_wire_segment(scene, bx_ - 0.05, gy_b + 0.68, bz_ - 0.18, bx_ + 0.48, gy_b + 0.66, bz_ - 0.18, "BikeFrameBlueDE", thick=0.028)
                add_wire_segment(scene, bx_ + 0.48, gy_b + 0.66, bz_ - 0.18, bx_ + 0.15, gy_b + 0.34, bz_ - 0.18, "BikeFrameBlueDE", thick=0.028)
                add_wire_segment(scene, bx_ + 0.15, gy_b + 0.34, bz_ - 0.18, bx_ - 0.62, gy_b + 0.34, bz_ - 0.18, "BikeFrameBlueDE", thick=0.028)
                add_wire_segment(scene, bx_ + 0.48, gy_b + 0.66, bz_ - 0.18, bx_ + 0.62, gy_b + 0.34, bz_ - 0.18, "BikeFrameBlueDE", thick=0.028)
                add_wire_segment(scene, bx_ + 0.48, gy_b + 0.66, bz_ - 0.18, bx_ + 0.42, gy_b + 0.95, bz_ - 0.18, "DarkMetalFrameDE", thick=0.022)
                add_wire_segment(scene, bx_ + 0.28, gy_b + 0.96, bz_ - 0.28, bx_ + 0.56, gy_b + 0.96, bz_ - 0.08, "DarkMetalFrameDE", thick=0.022)
                add_world_box(scene, bx_ - 0.16, gy_b + 0.86, bz_ - 0.26, bx_ + 0.06, gy_b + 0.94, bz_ - 0.10, "CarTireDE")

    # Main AWO identifying sign over south/east entry portico (proud, readable)
    try:
        awo_sign = scene.mat_bank.make_shop_sign_tex("AWO ALTENZENTRUM", bg_rgb=(28, 94, 152), fg_rgb=(250, 248, 242))
        add_oriented_bar(scene, 4652.0, sample_ground_y(scene.fsb, 4652.0, -3537.6) + 3.65, -3537.3,
                         math.radians(-0.5), 4.6, 0.16, 0.72, "WhiteFrameDE")
        add_oriented_bar(scene, 4652.0, sample_ground_y(scene.fsb, 4652.0, -3537.6) + 3.65, -3537.22,
                         math.radians(-0.5), 4.35, 0.08, 0.62, awo_sign)
    except Exception:
        pass
    return handles


# ---------------------------------------------------------------------------
# Cycle 4: Frankfurter Strasse curve bespoke street-level retail frontages
# ---------------------------------------------------------------------------
def _nearest_point_on_polyline_dirs(cx, cz, polyline):
    best_d2 = 1e18
    best_pt = polyline[0]
    for i in range(len(polyline) - 1):
        ax, az = polyline[i]
        bx, bz = polyline[i + 1]
        vx, vz = bx - ax, bz - az
        L2 = vx * vx + vz * vz or 1.0
        t = max(0.0, min(1.0, ((cx - ax) * vx + (cz - az) * vz) / L2))
        px, pz = ax + vx * t, az + vz * t
        d2 = (cx - px) ** 2 + (cz - pz) ** 2
        if d2 < best_d2:
            best_d2 = d2
            best_pt = (px, pz)
    dx, dz = best_pt[0] - cx, best_pt[1] - cz
    dl = math.hypot(dx, dz) or 1.0
    return dx / dl, dz / dl


def add_corridor_retail_detail(sc, bld, b_id):
    """Attach bespoke shopfront glazing, custom colored awning, proud illuminated fascia box
    and recessed glass display vitrines to a Frankfurter Strasse curve building."""
    if b_id not in RETAIL_FRONTAGES:
        return False
    sign_text, awning_mat, bg_rgb, fg_rgb = RETAIL_FRONTAGES[b_id]
    cx, cz = _bld_center(bld)
    fr_route = [(4701.35, -3681.07), (4702.75, -3582.05), (4687.55, -3506.74)]
    dir_x, dir_z = _nearest_point_on_polyline_dirs(cx, cz, fr_route)
    n_edges = len(bld.footprint)
    best_face = None
    best_score = -9.0
    for ei in range(n_edges):
        fr = bld.faces[str(ei)]
        L = fr["L"]
        if L < 6.0:
            continue
        sc_v = fr["nx"] * dir_x + fr["nz"] * dir_z + 0.04 * L
        if sc_v > best_score:
            best_score = sc_v
            best_face = ei
    if best_face is None:
        return False
    ei = best_face
    fr = bld.faces[str(ei)]
    L = fr["L"]
    yaw = math.atan2(fr["uz"], fr["ux"])
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    y0 = bld.plinth_top_y
    ground_h = 3.25

    def wpt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # 1) Recessed glazed shopfront via mapkit (awning_color=None & sign_text=None:
    #    our bespoke fabric awning & illuminated fascia box are built below)
    try:
        bld.add_shopfront(
            str(ei), ground_h=ground_h, sign_text=None, awning_color=None,
            frame_mat="DarkMetalFrameDE", margin_ratio=0.06,
        )
    except Exception:
        pass

    # 2) Bespoke fabric awning (sloped top + valance + side cheeks + steel support arms)
    m_u = max(0.45, L * 0.06)
    au0, au1 = m_u + 0.15, L - m_u - 0.15
    aw_y = y0 + ground_h - 0.42  # directly above glazing, below sign fascia
    aw_proj = 1.12
    aw_drop = 0.38
    val_h = 0.17
    # Sloping top fabric
    pa = sc.to_local(*wpt(au0, aw_y, 0.14))
    pb = sc.to_local(*wpt(au1, aw_y, 0.14))
    pc = sc.to_local(*wpt(au1, aw_y - aw_drop, 0.14 + aw_proj))
    pd = sc.to_local(*wpt(au0, aw_y - aw_drop, 0.14 + aw_proj))
    sc.mesh.add_quad_auto_uv(pa, pb, pc, pd, awning_mat)
    sc.mesh.add_quad_auto_uv(pd, pc, pb, pa, awning_mat)
    # Hanging front valance
    pe = sc.to_local(*wpt(au0, aw_y - aw_drop - val_h, 0.14 + aw_proj))
    pf = sc.to_local(*wpt(au1, aw_y - aw_drop - val_h, 0.14 + aw_proj))
    sc.mesh.add_quad_auto_uv(pd, pc, pf, pe, awning_mat)
    sc.mesh.add_quad_auto_uv(pe, pf, pc, pd, awning_mat)
    # Side cheeks (triangles)
    for su in (au0, au1):
        c0 = sc.to_local(*wpt(su, aw_y, 0.14))
        c1 = sc.to_local(*wpt(su, aw_y - aw_drop, 0.14 + aw_proj))
        c2 = sc.to_local(*wpt(su, aw_y - aw_drop - val_h, 0.14 + aw_proj))
        idxs = [sc.mesh.add_vert(*p) for p in (c0, c1, c2)]
        sc.mesh.add_face(idxs, awning_mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)], smooth=False)
    # Awning steel support arms & front bar
    for su in (au0 + 0.25, 0.5 * (au0 + au1), au1 - 0.25):
        p_arm0 = wpt(su, aw_y - aw_drop - 0.02, 0.16)
        p_arm1 = wpt(su, aw_y - 0.30, 0.14 + aw_proj - 0.04)
        add_wire_segment(sc, p_arm0[0], p_arm0[1], p_arm0[2], p_arm1[0], p_arm1[1], p_arm1[2], "DarkMetalFrameDE", thick=0.026)
    p_bar0 = wpt(au0, aw_y - aw_drop - val_h * 0.45, 0.14 + aw_proj)
    p_bar1 = wpt(au1, aw_y - aw_drop - val_h * 0.45, 0.14 + aw_proj)
    add_wire_segment(sc, p_bar0[0], p_bar0[1], p_bar0[2], p_bar1[0], p_bar1[1], p_bar1[2], "DarkMetalFrameDE", thick=0.024)

    # 3) Illuminated fascia sign box (proud metal casing + custom PIL sign face)
    fy0 = y0 + ground_h - 0.02
    fh = 0.64
    famp = 0.14
    try:
        skey = sc.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
        # Outer illuminated lightbox trim (white/pale frame)
        add_oriented_bar(sc, *wpt(L * 0.5, fy0 + fh * 0.5, 0.15), yaw, (au1 - au0) + 0.16, 0.16, fh + 0.12, "WhiteFrameDE")
        add_oriented_bar(sc, *wpt(L * 0.5, fy0 + fh * 0.5, 0.19), yaw, (au1 - au0) + 0.04, 0.10, fh + 0.02, skey)
        # Gooseneck sign spotlights (2 slim arms above fascia)
        for su in (L * 0.30, L * 0.70):
            base_p = wpt(su, fy0 + fh + 0.06, 0.08)
            tip_p = wpt(su, fy0 + fh + 0.26, 0.55)
            add_wire_segment(sc, base_p[0], base_p[1], base_p[2], tip_p[0], tip_p[1], tip_p[2], "DarkMetalFrameDE", thick=0.022)
            add_oriented_bar(sc, tip_p[0], tip_p[1] - 0.06, tip_p[2], yaw, 0.24, 0.16, 0.12, "DarkMetalFrameDE")
    except Exception as e:
        print("  retail sign skip:", e)

    # 4) Projecting glass display vitrine bays (shallow bay window with warm interior backing)
    w_span = (L - 2.0 * m_u)
    vitr_width = min(1.65, w_span * 0.32)
    vitr_fracs = (0.24, 0.74) if (L >= 14.0 and w_span >= 9.0) else (0.50,)
    for frac in vitr_fracs:
        uc = m_u + 0.15 + w_span * frac
        # Skip if too close to ends
        if uc - vitr_width * 0.5 < m_u or uc + vitr_width * 0.5 > L - m_u:
            continue
        vh = 2.05
        vy0 = y0 + 0.35
        vd = 0.32
        # Stallriser / plinth under vitrine
        add_oriented_bar(sc, *wpt(uc, y0 + 0.24, 0.08), yaw, vitr_width + 0.12, 0.16, 0.48, "plinth_dark_de")
        # Top cornice & side cheeks
        add_oriented_bar(sc, *wpt(uc, vy0 + vh + 0.06, vd * 0.5 + 0.04), yaw, vitr_width + 0.10, vd + 0.08, 0.12, "DarkMetalFrameDE")
        for off in (-vitr_width * 0.5, vitr_width * 0.5):
            add_oriented_bar(sc, *wpt(uc + off, vy0 + vh * 0.5, vd * 0.5), yaw, 0.12, vd, vh, "DarkMetalFrameDE")
        # Warm interior back panel + glass display panes at front plane
        add_oriented_bar(sc, *wpt(uc, vy0 + vh * 0.5, 0.10), yaw, vitr_width - 0.10, 0.08, vh - 0.06, "DisplayInteriorWarmDE")
        add_oriented_bar(sc, *wpt(uc, vy0 + vh * 0.5, vd + 0.02), yaw, vitr_width - 0.10, 0.08, vh - 0.08, "THA7WindowAtlasDE")
        # Center display mullion
        add_oriented_bar(sc, *wpt(uc, vy0 + vh * 0.5, vd + 0.035), yaw, 0.08, 0.10, vh, "DarkMetalFrameDE")
        # Small warm display plinth visible behind glass
        add_oriented_bar(sc, *wpt(uc, vy0 + 0.62, vd - 0.02), yaw, vitr_width * 0.55, 0.16, 0.48, "PlasterCreamBrightDE")

    # 5) Small perpendicular hanging blade sign for 2 of the shops
    if b_id in ("Building_DEHE06180000K70q", "Building_DEHE06180000K6YT"):
        uc_b = L - m_u - 0.35
        bx_, by_, bz_ = wpt(uc_b, y0 + ground_h + 0.45, 0.42)
        add_oriented_bar(sc, bx_, by_, bz_, yaw + math.pi * 0.5, 0.72, 0.10, 0.56, awning_mat)
        try:
            bkey = sc.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
            add_oriented_bar(sc, bx_, by_, bz_, yaw + math.pi * 0.5, 0.64, 0.12, 0.46, bkey)
        except Exception:
            pass
    return True


# ---------------------------------------------------------------------------
# Cycle 4: Friedhof Niederzwehren weathered headstones & hedges
# ---------------------------------------------------------------------------
def add_friedhof_headstones(sc, footprints):
    """Add varied weathered stone headstones, cross markers, rock-face obelisks, low clipped hedges
    inside Friedhof, plus Cycle 5 gravel footpaths, wrought-iron entrance gate, wayside iron cross
    and roofed cemetery notice board."""
    rng = random.Random(4804)
    stone_mats = [
        "StoneWeatheredDE", "SandstoneDarkDE", "SandstoneBuffDE", "LichenStoneDE",
        "RedSandstoneHeadstoneDE", "GraniteHeadstoneDE", "StoneWeatheredDE",
    ]
    placed = 0
    fh_stones = []
    # Neat rows around Friedhofskapelle (4703.1, -3307.7) in clear lawn areas
    row_defs = [
        # (x0, x1, z0, z1, nx, nz)
        (4718.0, 4737.0, -3342.0, -3282.0, 4, 9),
        (4681.5, 4696.5, -3344.0, -3290.0, 2, 6),
        (4698.0, 4716.0, -3346.0, -3340.0, 4, 1),
    ]
    # Pre-plan gravel footpaths and keep headstones off them
    path_polylines = [
        [(4697.0, -3357.5), (4697.0, -3352.0), (4696.5, -3346.0), (4697.0, -3340.0), (4702.0, -3336.0)],
        [(4702.0, -3336.0), (4704.0, -3339.0), (4709.0, -3340.0), (4714.0, -3340.0), (4719.0, -3333.0), (4722.0, -3322.0)],
        [(4722.0, -3322.0), (4724.0, -3314.0), (4724.0, -3306.0), (4724.0, -3298.0)],
        [(4697.0, -3301.0), (4705.0, -3301.0), (4714.0, -3301.0), (4724.0, -3298.0)],
        [(4697.0, -3340.0), (4691.0, -3340.0), (4688.0, -3336.0), (4688.0, -3330.0)],
    ]

    def near_path(px, pz, min_d=1.15):
        for pl in path_polylines:
            for k in range(len(pl) - 1):
                ax_, az_ = pl[k]
                bx_, bz_ = pl[k + 1]
                vx_, vz_ = bx_ - ax_, bz_ - az_
                L2_ = vx_ * vx_ + vz_ * vz_ or 1.0
                t_ = max(0.0, min(1.0, ((px - ax_) * vx_ + (pz - az_) * vz_) / L2_))
                if math.hypot(px - (ax_ + vx_ * t_), pz - (az_ + vz_ * t_)) < min_d:
                    return True
        return False

    for (x0, x1, z0, z1, nx_g, nz_g) in row_defs:
        for ix in range(nx_g):
            for iz in range(nz_g):
                tx = x0 + (x1 - x0) * ix / max(1, nx_g - 1) + rng.uniform(-0.55, 0.55)
                tz = z0 + (z1 - z0) * iz / max(1, nz_g - 1) + rng.uniform(-0.55, 0.55)
                if not is_clear_of_asphalt(sc, tx, tz, pad=0.95):
                    continue
                if near_path(tx, tz, 1.25):
                    continue
                # Avoid buildings
                too_close = False
                for bx, bz, br in footprints:
                    if math.hypot(tx - bx, tz - bz) < br + 1.8:
                        too_close = True
                        break
                if too_close:
                    continue
                # Avoid existing headstones
                if any(math.hypot(tx - px, tz - pz) < 1.55 for px, pz in fh_stones):
                    continue
                fh_stones.append((tx, tz))
                gy = sample_ground_y(sc.fsb, tx, tz)
                yaw = round(rng.choice([0.0, 0.08, -0.08, 0.14, -0.12, math.pi * 0.5]), 2)
                smat = rng.choice(stone_mats)
                kind = rng.random()
                # Buried base slab with little soil bed
                add_oriented_bar(sc, tx, gy + 0.05, tz, yaw, rng.uniform(0.75, 1.05), 0.42, 0.50, "StoneWeatheredDE")
                if kind < 0.60:
                    # Upright weathered headstone slab + shaped cap
                    sw = rng.uniform(0.55, 0.88)
                    sh = rng.uniform(0.74, 1.22)
                    add_oriented_bar(sc, tx, gy + 0.25 + sh * 0.5, tz, yaw, sw, 0.14, sh, smat)
                    # Rounded/stepped top cap + small carved cross inset
                    if rng.random() < 0.55:
                        add_oriented_bar(sc, tx, gy + 0.25 + sh + 0.08, tz, yaw, sw * 0.72, 0.16, 0.18, smat)
                        add_oriented_bar(sc, tx, gy + 0.25 + sh * 0.62, tz + 0.08, yaw, 0.10, 0.04, 0.28, "StoneWeatheredDE")
                        add_oriented_bar(sc, tx, gy + 0.25 + sh * 0.70, tz + 0.08, yaw, 0.22, 0.04, 0.08, "StoneWeatheredDE")
                    else:
                        add_oriented_bar(sc, tx, gy + 0.25 + sh + 0.12, tz, yaw, 0.16, 0.14, 0.36, smat)
                elif kind < 0.82:
                    # Stone cross marker with stepped plinth
                    add_oriented_bar(sc, tx, gy + 0.48, tz, yaw, 0.42, 0.42, 0.34, "StoneWeatheredDE")
                    add_oriented_bar(sc, tx, gy + 0.65 + 0.56, tz, yaw, 0.17, 0.15, 1.15, smat)
                    add_oriented_bar(sc, tx, gy + 0.65 + 0.84, tz, yaw, 0.64, 0.15, 0.17, smat)
                else:
                    # Small rock-faced obelisk / ledger stone
                    add_oriented_bar(sc, tx, gy + 0.25 + 0.58, tz, yaw, 0.44, 0.44, 1.18, smat)
                    add_oriented_bar(sc, tx, gy + 0.25 + 1.24, tz, yaw, 0.24, 0.24, 0.26, "SandstoneDarkDE")
                    add_oriented_bar(sc, tx, gy + 0.14, tz - 0.85, yaw, 0.72, 1.35, 0.36, "StoneWeatheredDE")
                placed += 1

    # Cycle 5: crushed-gravel footpaths inside cemetery (strictly off asphalt & buildings)
    for pi, pl in enumerate(path_polylines):
        add_polyline_slab(sc, pl, width=1.35, y_offset=0.032, thickness=0.14,
                          mat="GravelPathDE", step=1.4, avoid_asphalt=True, pad_asph=0.22)

    # Wrought-iron & sandstone cemetery entrance gate at south entrance (4697..4704, -3357.5)
    gate_y = sample_ground_y(sc.fsb, 4700.5, -3357.5)
    # Sandstone gate piers with stepped stone caps & ball finials
    for gx_ in (4696.1, 4704.9):
        add_world_box(sc, gx_ - 0.38, gate_y - 0.60, -3357.9, gx_ + 0.38, gate_y + 2.35, -3357.1, "SandstoneBuffDE")
        add_world_box(sc, gx_ - 0.22, gate_y - 0.60, -3358.02, gx_ + 0.22, gate_y + 2.35, -3357.62, "SandstoneDarkDE")
        add_world_box(sc, gx_ - 0.44, gate_y + 2.35, -3357.96, gx_ + 0.44, gate_y + 2.52, -3357.04, "SandstoneDarkDE")
        add_world_cyl(sc, gx_, -3357.5, gate_y + 2.52, gate_y + 2.86, 0.18, "SandstoneBuffDE", segs=8, cap_top=True)
    # Low flanking churchyard wall wings each side of gate
    for wx0, wx1 in ((4690.5, 4695.5), (4705.5, 4710.5)):
        if is_clear_of_asphalt(sc, 0.5 * (wx0 + wx1), -3357.5, pad=0.55):
            add_world_box(sc, wx0, gate_y - 0.50, -3357.78, wx1, gate_y + 0.88, -3357.22, "StoneWeatheredDE")
            add_world_box(sc, wx0 - 0.05, gate_y + 0.88, -3357.84, wx1 + 0.05, gate_y + 1.02, -3357.16, "SandstoneDarkDE")
    # Open wrought-iron double gates (two swinging leaves, hinged at piers)
    for leaf_x0, leaf_dir in ((4696.5, 1.0), (4704.5, -1.0)):
        # Lower & upper horizontal rails, mid rail
        for ry_off in (0.18, 0.86, 1.55):
            add_wire_segment(sc, leaf_x0, gate_y + ry_off, -3357.5,
                             leaf_x0 + leaf_dir * 1.62, gate_y + ry_off, -3357.15,
                             "DarkMetalFrameDE", thick=0.042)
        # Vertical picket bars + spear tips
        for pk in range(9):
            t_k = pk / 8.0
            bx_ = leaf_x0 + leaf_dir * (0.12 + 1.45 * t_k)
            bz_ = -3357.5 + 0.33 * t_k
            top_y = gate_y + 1.82 + (0.12 if pk % 2 == 0 else 0.0)
            add_wire_segment(sc, bx_, gate_y + 0.10, bz_, bx_, top_y, bz_, "DarkMetalFrameDE", thick=0.032)
            if pk % 2 == 0:
                add_world_cyl(sc, bx_, bz_, top_y, top_y + 0.16, 0.045, "GoldCrossDE", segs=6, cap_top=True)
    # Decorative wrought-iron arch crest spanning between piers
    for arch_i in range(6):
        ax0 = 4696.2 + (4704.8 - 4696.2) * arch_i / 6.0
        ax1 = 4696.2 + (4704.8 - 4696.2) * (arch_i + 1) / 6.0
        t_a = abs(ax0 - 4700.5) / 4.3
        t_b = abs(ax1 - 4700.5) / 4.3
        ay0 = gate_y + 2.62 + 0.42 * (1.0 - t_a * t_a)
        ay1 = gate_y + 2.62 + 0.42 * (1.0 - t_b * t_b)
        add_wire_segment(sc, ax0, ay0, -3357.5, ax1, ay1, -3357.5, "DarkMetalFrameDE", thick=0.045)
    try:
        fh_sign = sc.mat_bank.make_shop_sign_tex("FRIEDHOF NIEDERZWEHREN", bg_rgb=(236, 232, 220), fg_rgb=(48, 46, 42))
        add_oriented_bar(sc, 4700.5, gate_y + 2.22, -3357.48, 0.0, 1.55, 0.08, 0.36, fh_sign)
    except Exception:
        pass

    # Wayside wrought-iron memorial cross on stone plinth (4710.0, -3295.0) inside cemetery
    if is_clear_of_asphalt(sc, 4710.0, -3295.0, pad=0.8):
        cg = sample_ground_y(sc.fsb, 4710.0, -3295.0)
        add_world_box(sc, 4709.45, cg - 0.50, -3295.55, 4710.55, cg + 0.52, -3294.45, "StoneWeatheredDE")
        add_world_box(sc, 4709.75, cg + 0.52, -3295.25, 4710.25, cg + 1.05, -3294.75, "SandstoneDarkDE")
        add_world_box(sc, 4709.92, cg + 1.05, -3295.08, 4710.08, cg + 3.35, -3294.92, "DarkMetalFrameDE")
        add_world_box(sc, 4709.45, cg + 2.65, -3295.08, 4710.55, cg + 2.82, -3294.92, "DarkMetalFrameDE")
        add_world_cyl(sc, 4710.0, -3295.0, cg + 3.35, cg + 3.72, 0.13, "GoldCrossDE", segs=8, cap_top=True)
        # Cycle 6: crisp bronze memorial plaque inset on front plinth faces of wayside cross
        add_oriented_bar(sc, 4710.0, cg + 0.32, -3294.43, 0.0, 0.82, 0.06, 0.38, "BronzePlaqueDarkDE")
        add_oriented_bar(sc, 4709.42, cg + 0.32, -3295.0, math.pi * 0.5, 0.82, 0.06, 0.38, "BronzePlaqueDarkDE")
        try:
            wc_key = sc.mat_bank.make_shop_sign_tex("ZUM GEDENKEN / FRIEDHOF", bg_rgb=(38, 32, 22), fg_rgb=(214, 184, 108))
            add_oriented_bar(sc, 4710.0, cg + 0.32, -3294.395, 0.0, 0.74, 0.03, 0.30, wc_key)
            add_oriented_bar(sc, 4709.385, cg + 0.32, -3295.0, math.pi * 0.5, 0.74, 0.03, 0.30, wc_key)
        except Exception:
            pass

    # Roofed cemetery notice board / info kiosk near south entrance (4692.5, -3344.5)
    if is_clear_of_asphalt(sc, 4692.5, -3344.5, pad=0.8):
        ny = sample_ground_y(sc.fsb, 4692.5, -3344.5)
        for sx_ in (-0.62, 0.62):
            add_world_box(sc, 4692.5 + sx_ - 0.07, ny - 0.45, -3344.66, 4692.5 + sx_ + 0.07, ny + 2.12, -3344.52, "TimberFrameDarkDE")
        add_world_box(sc, 4691.55, ny + 1.05, -3344.66, 4693.45, ny + 1.98, -3344.58, "TimberFrameWarmDE")
        add_oriented_bar(sc, 4692.5, ny + 1.52, -3344.54, 0.0, 1.25, 0.06, 0.78, "WhiteFrameDE")
        # Mini pitched wooden roof cap
        add_oriented_bar(sc, 4692.5, ny + 2.22, -3344.58, 0.0, 1.72, 0.46, 0.10, "roof_slate_de")

    # Low clipped boxwood hedges lining cemetery walkway edges (clear of asphalt)
    add_hedge_custom(sc, [(4680.5, -3310.0), (4684.0, -3324.0), (4685.0, -3342.0)], height=0.95, width=0.78, seed=6041)
    add_hedge_custom(sc, [(4722.0, -3282.0), (4730.0, -3295.0), (4736.0, -3318.0)], height=0.95, width=0.80, seed=6042)
    add_hedge_custom(sc, [(4688.0, -3296.0), (4694.0, -3298.5)], height=0.88, width=0.72, seed=6043)
    add_hedge_custom(sc, [(4716.0, -3300.0), (4718.0, -3306.0), (4720.0, -3312.0)], height=0.85, width=0.72, seed=6044)
    # Cycle 6: low flowering shrub beds (FlowerRedDE/FlowerPinkDE) along Friedhof paths, chapel & wayside cross
    fh_bed_spots = [
        (4694.2, -3350.5, 12.0, "FlowerRedDE", 6201),
        (4707.8, -3342.2, 75.0, "FlowerPinkDE", 6202),
        (4714.8, -3313.0, 82.0, "FlowerRedDE", 6203),
        (4727.2, -3302.5, 88.0, "FlowerPinkDE", 6204),
        (4707.8, -3293.8, 5.0, "FlowerRedDE", 6205),
        (4712.4, -3296.6, 95.0, "FlowerPinkDE", 6206),
        (4725.4, -3327.0, 90.0, "FlowerRedDE", 6207),
        (4690.2, -3320.0, 18.0, "FlowerPinkDE", 6208),
        (4718.6, -3337.8, 65.0, "FlowerRedDE", 6209),
        (4701.6, -3334.6, 35.0, "FlowerPinkDE", 6210),
    ]
    n_beds = 0
    for bx_, bz_, byw, bmat, bseed in fh_bed_spots:
        if not _covers_asphalt(sc, bx_, bz_, pad=1.0) and not near_path(bx_, bz_, 1.35):
            if not any(math.hypot(bx_ - px_, bz_ - pz_) < 1.55 for px_, pz_ in fh_stones):
                if is_clear_of_buildings(bx_, bz_, footprints, margin=2.4):
                    if add_shrub_bed(sc, bx_, bz_, yaw_deg=byw, length=1.75, width=0.85, flower_mat=bmat, seed=bseed):
                        n_beds += 1
    # Cycle 6: extra wooden park benches along Friedhof gravel paths
    n_fh_benches = 0
    for bx_, bz_, byw in (
        (4694.4, -3348.0, 160.0),
        (4707.0, -3338.4, 195.0),
        (4716.4, -3312.0, 175.0),
        (4726.4, -3297.0, 265.0),
        (4715.8, -3288.6, 30.0),
    ):
        if is_clear_of_asphalt(sc, bx_, bz_, pad=0.95) and is_clear_of_buildings(bx_, bz_, footprints, margin=2.4):
            try:
                furniture_de.add_german_park_bench(sc, (bx_, bz_), yaw=byw, length=1.72)
                n_fh_benches += 1
            except Exception:
                pass
    # Cycle 7: Friedhof memorial sandstone urn, octagonal stone water basin & low warm path lights
    add_memorial_urn(sc, 4708.0, -3288.8, yaw_deg=0.0)
    add_memorial_basin(sc, 4719.2, -3288.8)
    # Cycle 12: red/white gate bollards flanking Friedhof south gate + carved stone flower vases along paths
    for _gbx, _gbz in ((4698.0, -3359.6), (4703.0, -3359.6), (4706.8, -3359.0)):
        add_red_white_gate_bollard(sc, _gbx, _gbz, height=0.84)
    _vf_n = 0
    for _vfx, _vfz, _vfr in (
        (4702.5, -3339.8, True), (4713.5, -3339.5, False),
        (4696.2, -3345.6, True), (4725.2, -3301.2, False),
        (4709.4, -3293.2, True), (4718.6, -3290.6, False),
    ):
        if _covers_asphalt(sc, _vfx, _vfz, pad=0.8) or near_path(_vfx, _vfz, 1.15):
            continue
        if any(math.hypot(_vfx - px_, _vfz - pz_) < 1.2 for px_, pz_ in fh_stones):
            continue
        if is_clear_of_buildings(_vfx, _vfz, footprints, margin=2.2):
            if add_stone_flower_vase(sc, _vfx, _vfz, red_flower=_vfr):
                _vf_n += 1
    for plx_, plz_ in (
        (4695.6, -3349.6),
        (4698.4, -3338.6),
        (4707.6, -3338.3),
        (4716.8, -3326.4),
        (4725.8, -3309.8),
        (4710.2, -3299.4),
    ):
        add_path_bollard_light(sc, plx_, plz_, height=0.94)
    # Keep scattered trees off the headstone rows (every 2nd stone registers exclusion radius)
    for si, (px, pz) in enumerate(fh_stones[::2]):
        FRIEDHOF_STONES.append((px, pz))
    FRIEDHOF_STONES.extend([(4708.0, -3288.8), (4719.2, -3288.8)])
    print(f"  [friedhof] placed {placed} weathered headstones, 5 gravel paths, iron gate, wayside cross, urn, basin, 6 path lights, {n_beds} shrub beds, {n_fh_benches} path benches & 4 hedges")


# ---------------------------------------------------------------------------
# Hero 7: Maerchenplatz stepped plaza + timber notice pavilion & benches
# ---------------------------------------------------------------------------
def add_maerchenplatz_pavilion(scene, cx, cz):
    if is_asphalt(scene.fsb, cx, cz):
        return
    gy = sample_ground_y(scene.fsb, cx, cz)
    # Two-stepped cobbled stone plaza pad
    add_world_box(scene, cx - 4.2, gy - 0.70, cz - 3.2, cx + 4.2, gy + 0.05, cz + 3.2, "cobble_cool_de")
    add_world_box(scene, cx - 3.2, gy + 0.05, cz - 2.4, cx + 3.2, gy + 0.14, cz + 2.4, "block_warm_de")
    # 4 wooden posts + hipped slate canopy
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_world_box(scene, cx + sx * 1.9 - 0.12, gy + 0.14, cz + sz * 1.3 - 0.12,
                          cx + sx * 1.9 + 0.12, gy + 2.92, cz + sz * 1.3 + 0.12, "TimberFrameDarkDE")
    add_world_box(scene, cx - 2.45, gy + 2.92, cz - 1.82, cx + 2.45, gy + 3.25, cz + 1.82, "roof_slate_de")
    add_world_box(scene, cx - 1.4, gy + 1.15, cz - 0.14, cx + 1.4, gy + 2.22, cz + 0.14, "TimberFrameWarmDE")
    try:
        furniture_de.add_german_park_bench(scene, (cx - 2.6, cz + 1.8), yaw=90.0, length=1.75)
        furniture_de.add_german_park_bench(scene, (cx + 2.6, cz - 1.8), yaw=-90.0, length=1.75)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Frankfurter Str. B3 / Dennhäuser Str. Tram Corridor: rails, catenary,
# platforms, shelters, Grunnelbach concrete culvert headwalls & stream channel
# ---------------------------------------------------------------------------
def _in_box(x, z, box=None):
    if box is None:
        return True
    return box[0] <= x <= box[1] and box[2] <= z <= box[3]


def add_tram_rails(scene, tram_rails, box=None):
    """Embed RM_TramRailSteel rail strips flush on both asphalt (+0.016) and paved tram bed (+0.022)."""
    added = 0
    for rail in tram_rails:
        pts = rail.get("pts") or []
        for i in range(len(pts) - 1):
            x0, y0, z0 = pts[i]
            x1, y1, z1 = pts[i + 1]
            dx, dz = x1 - x0, z1 - z0
            L = math.hypot(dx, dz)
            if L < 0.25:
                continue
            nx, nz = -dz / L * 0.036, dx / L * 0.036
            nsub = max(1, int(math.ceil(L / 2.4)))
            for k in range(nsub):
                t0, t1 = k / float(nsub), (k + 1) / float(nsub)
                ax_, az_ = x0 + dx * t0, z0 + dz * t0
                bx_, bz_ = x0 + dx * t1, z0 + dz * t1
                mx_, mz_ = 0.5 * (ax_ + bx_), 0.5 * (az_ + bz_)
                if not _in_box(mx_, mz_, box):
                    continue
                corners = [
                    (ax_ + nx, az_ + nz), (ax_ - nx, az_ - nz),
                    (bx_ - nx, bz_ - nz), (bx_ + nx, bz_ + nz),
                ]
                lys = []
                ok_seg = True
                for cx_, cz_ in corners:
                    if not _in_box(cx_, cz_, box):
                        ok_seg = False
                        break
                    hits = scene.fsb.hits_at(cx_, cz_)
                    ays = [y for m, y, _ in hits if m == kbk.GM_ASPHALT]
                    if ays:
                        lys.append(max(ays) + 0.016)
                    else:
                        if is_asphalt(scene.fsb, cx_, cz_):
                            ok_seg = False
                            break
                        lys.append(sample_ground_y(scene.fsb, cx_, cz_) + 0.022)
                if not ok_seg:
                    continue
                a = scene.to_local(ax_ + nx, lys[0], az_ + nz)
                b = scene.to_local(ax_ - nx, lys[1], az_ - nz)
                c = scene.to_local(bx_ - nx, lys[2], bz_ - nz)
                d = scene.to_local(bx_ + nx, lys[3], bz_ + nz)
                scene.mesh.add_quad_auto_uv(a, b, c, d, "RM_TramRailSteel", force_up=True)
                added += 1
    print(f"  [tram] embedded {added} RM_TramRailSteel rail segments")


def gen_catenary_masts(scene, tram_rails, spacing=30.0, box=None, masts=None):
    """Auto-generate catenary masts along Frankfurter/Dennhaeuser tram rails on clear non-asphalt sides."""
    if masts is None:
        masts = []
    for ri in (3, 4):
        if ri >= len(tram_rails):
            continue
        pts = tram_rails[ri].get("pts") or []
        acc = 16.0
        for i in range(len(pts) - 1):
            x0, z0 = pts[i][0], pts[i][2]
            x1, z1 = pts[i + 1][0], pts[i + 1][2]
            L = math.hypot(x1 - x0, z1 - z0)
            if L < 0.5:
                continue
            while acc <= L:
                t = acc / L
                px_ = x0 + (x1 - x0) * t
                pz_ = z0 + (z1 - z0) * t
                if not _in_box(px_, pz_, box):
                    acc += spacing
                    continue
                dx, dz = (x1 - x0) / L, (z1 - z0) / L
                nx, nz = -dz, dx
                best = None
                for side in (1, -1):
                    for dist in (1.7, 2.2, 2.8, 3.5, 4.3, 5.2):
                        wx = px_ + nx * dist * side
                        wz = pz_ + nz * dist * side
                        if not _in_box(wx, wz, box):
                            continue
                        if not is_clear_of_asphalt(scene, wx, wz, pad=0.50):
                            continue
                        if any(math.hypot(wx - mx, wz - mz) < 15.0 for mx, mz, _ in masts):
                            continue
                        yaw_deg = math.degrees(math.atan2(pz_ - wz, px_ - wx))
                        best = (wx, wz, yaw_deg)
                        break
                    if best:
                        break
                if best:
                    masts.append(best)
                acc += spacing
            acc -= L
    return masts


def add_catenary_corridor(scene, masts_xz, tram_rails=None, box=None):
    """Add green catenary masts, bracket arms, and CatenaryWireSteelDE contact/span wires along full corridor."""
    ok_masts = []
    for mx, mz, yaw_deg in masts_xz:
        if is_asphalt(scene.fsb, mx, mz) or not is_clear_of_asphalt(scene, mx, mz, pad=0.45):
            continue
        gy = sample_ground_y(scene.fsb, mx, mz)
        add_world_cyl(scene, mx, mz, gy - 0.55, gy + 7.9, 0.115, "CatenaryMastGreenDE", segs=10, cap_top=True)
        # Concrete footing collar
        add_world_cyl(scene, mx, mz, gy - 0.55, gy + 0.35, 0.24, "concrete_conc", segs=10, cap_top=True)
        # Bracketed horizontal arm toward tracks
        yaw = math.radians(yaw_deg)
        add_oriented_bar(scene, mx + math.cos(yaw) * 1.6, gy + 7.15, mz + math.sin(yaw) * 1.6,
                         yaw, 3.1, 0.09, 0.09, "CatenaryMastGreenDE")
        # Diagonal stay brace
        add_wire_segment(scene, mx, gy + 6.3, mz,
                         mx + math.cos(yaw) * 2.9, gy + 7.15, mz + math.sin(yaw) * 2.9,
                         "CatenaryWireSteelDE", thick=0.035)
        ok_masts.append((mx, mz, gy))

    # Contact wires along Dennhaeuser / Frankfurter tram path (at local ground + 5.65m)
    wire_route = [
        (4712.8, -3690.0), (4713.2, -3655.0), (4714.5, -3625.0), (4716.5, -3595.0),
        (4720.0, -3570.0), (4726.0, -3555.0), (4700.0, -3540.0), (4698.0, -3510.0),
        (4692.0, -3486.0), (4678.0, -3464.0), (4656.0, -3434.0), (4618.5, -3395.0),
    ]
    for i in range(len(wire_route) - 1):
        a, b = wire_route[i], wire_route[i + 1]
        if not _in_box(a[0], a[1], box) or not _in_box(b[0], b[1], box):
            continue
        ya = sample_ground_y(scene.fsb, a[0], a[1]) + 5.65
        yb = sample_ground_y(scene.fsb, b[0], b[1]) + 5.65
        add_wire_segment(scene, a[0], ya, a[1], b[0], yb, b[1], "CatenaryWireSteelDE", thick=0.024)

    # Span wires between masts on opposite sides of the corridor
    for i in range(len(ok_masts) - 1):
        ax_, az_, ag = ok_masts[i]
        bx_, bz_, bg = ok_masts[i + 1]
        if math.hypot(bx_ - ax_, bz_ - az_) <= 36.0:
            add_wire_segment(scene, ax_, ag + 6.95, az_, bx_, bg + 6.95, bz_, "CatenaryWireSteelDE", thick=0.020)
    # Continuous contact wires along both tram track centerlines from FSB tram rails
    if tram_rails:
        for rail in tram_rails:
            pts = rail.get("pts") or []
            if len(pts) < 2:
                continue
            step = 2 if len(pts) > 26 else 1
            sub = pts[::step]
            if sub[-1] != pts[-1]:
                sub.append(pts[-1])
            for i in range(len(sub) - 1):
                xa, _, za = sub[i]
                xb, _, zb = sub[i + 1]
                if not _in_box(xa, za, box) or not _in_box(xb, zb, box):
                    continue
                dist = math.hypot(xb - xa, zb - za)
                if dist < 0.5 or dist > 42.0:
                    continue
                ya = sample_ground_y(scene.fsb, xa, za) + 5.65
                yb = sample_ground_y(scene.fsb, xb, zb) + 5.65
                add_wire_segment(scene, xa, ya, za, xb, yb, zb, "CatenaryWireSteelDE", thick=0.022)
    print(f"  [tram] placed {len(ok_masts)} catenary masts + corridor contact/span wires")


# ---------------------------------------------------------------------------
# Cycle 6 helpers: vintage lanterns, Maerchenviertel flower beds & barrels,
# Friedhof/AWO shrub beds, radiused sidewalk curb returns, Grunnelbach bank
# steps/paths, hillside house micro-life, commercial RM parking & dock bollards
# ---------------------------------------------------------------------------
def add_vintage_lantern(sc, wx, wz, height=2.80, yaw_deg=0.0):
    """Warm cast-iron & brass traditional German lantern post along churchyard/walkway."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.50):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    # Grounded cast-iron plinth base
    add_world_cyl(sc, wx, wz, gy - 0.45, gy + 0.52, 0.17, "DarkMetalFrameDE", segs=8, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + 0.52, gy + 0.64, 0.13, "BrassDoorDE", segs=8, cap_top=True)
    # Tapered fluted iron shaft
    add_world_cyl(sc, wx, wz, gy + 0.64, gy + height, 0.062, "DarkMetalFrameDE", segs=8, cap_top=False)
    # Decorative scroll arms & brass collar under lantern
    add_world_cyl(sc, wx, wz, gy + height - 0.08, gy + height + 0.06, 0.14, "BrassDoorDE", segs=8, cap_top=True)
    for sx in (-0.34, 0.34):
        add_oriented_bar(sc, wx + math.cos(yaw + math.pi * 0.5) * sx, gy + height - 0.32, wz + math.sin(yaw + math.pi * 0.5) * sx,
                         yaw, 0.06, 0.06, 0.42, "DarkMetalFrameDE")
    # 4-sided warm amber glass lantern housing + cage ribs + pagoda cap + brass finial
    ly0 = gy + height + 0.06
    ly1 = ly0 + 0.56
    add_oriented_bar(sc, wx, (ly0 + ly1) * 0.5, wz, yaw, 0.34, 0.34, 0.48, "LanternAmberDE")
    for ox, oz in ((-0.18, -0.18), (0.18, -0.18), (0.18, 0.18), (-0.18, 0.18)):
        cx_ = wx + math.cos(yaw) * ox - math.sin(yaw) * oz
        cz_ = wz + math.sin(yaw) * ox + math.cos(yaw) * oz
        add_oriented_bar(sc, cx_, (ly0 + ly1) * 0.5, cz_, yaw, 0.045, 0.045, 0.52, "DarkMetalFrameDE")
    add_oriented_bar(sc, wx, ly1 + 0.03, wz, yaw, 0.46, 0.46, 0.07, "DarkMetalFrameDE")
    add_oriented_bar(sc, wx, ly1 + 0.14, wz, yaw, 0.30, 0.30, 0.16, "CopperPatinaDE")
    add_world_cyl(sc, wx, wz, ly1 + 0.20, ly1 + 0.40, 0.055, "GoldCrossDE", segs=6, cap_top=True)
    return True


def add_flower_bed(sc, cx, cz, yaw_deg=0.0, length=1.85, width=0.82, flower_mat="FlowerRedDE", seed=1):
    """Low warm timber/stone kerbed flower bed with lush red/pink/yellow blooms for Maerchenviertel edges."""
    if _covers_asphalt(sc, cx, cz, pad=0.85):
        return False
    rng = random.Random(int(seed))
    yaw = math.radians(yaw_deg)
    gy = sample_ground_y(sc.fsb, cx, cz)
    # Low timber/stone planter border + dark soil fill
    add_oriented_bar(sc, cx, gy - 0.12, cz, yaw, length + 0.16, width + 0.16, 0.44, "TimberFrameDarkDE")
    add_oriented_bar(sc, cx, gy + 0.115, cz, yaw, length - 0.12, width - 0.12, 0.08, "SoilBedDE")
    # 3 clustered foliage + flower mounds along the bed
    n_cl = 3
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    for k in range(n_cl):
        t = (k - (n_cl - 1) * 0.5) / max(1.0, n_cl - 1)
        fx = cx + ux * (t * length * 0.62) + nx * rng.uniform(-0.08, 0.08)
        fz = cz + uz * (t * length * 0.62) + nz * rng.uniform(-0.08, 0.08)
        fgy = sample_ground_y(sc.fsb, fx, fz)
        r_f = rng.uniform(0.24, 0.34)
        add_world_box(sc, fx - r_f, gy + 0.10, fz - r_f, fx + r_f, fgy + 0.42, fz + r_f, "HillMeadowGreenDE")
        add_world_box(sc, fx - r_f * 0.85, fgy + 0.24, fz - r_f * 0.85, fx + r_f * 0.85, fgy + 0.56, fz + r_f * 0.85, flower_mat)
        # Alternate accent blossom tuft on every other cluster for mixed color warmth
        if k % 2 == 1:
            acc = "FlowerPinkDE" if flower_mat == "FlowerRedDE" else "FlowerYellowDE"
            add_world_box(sc, fx + nx * 0.16 - 0.14, fgy + 0.36, fz + nz * 0.16 - 0.14,
                          fx + nx * 0.16 + 0.14, fgy + 0.60, fz + nz * 0.16 + 0.14, acc)
    return True


def add_barrel_planter(sc, cx, cz, yaw_deg=0.0, flower_mat="FlowerRedDE", seed=1):
    """Traditional German oak half-barrel planter with dark iron hoops and bright flowers."""
    if _covers_asphalt(sc, cx, cz, pad=0.75):
        return False
    gy = sample_ground_y(sc.fsb, cx, cz)
    yaw = math.radians(yaw_deg)
    add_world_cyl(sc, cx, cz, gy - 0.30, gy + 0.62, 0.38, "TimberFrameDarkDE", segs=10, cap_top=True)
    add_world_cyl(sc, cx, cz, gy + 0.16, gy + 0.22, 0.405, "DarkMetalFrameDE", segs=10, cap_top=False)
    add_world_cyl(sc, cx, cz, gy + 0.46, gy + 0.52, 0.405, "DarkMetalFrameDE", segs=10, cap_top=False)
    add_world_cyl(sc, cx, cz, gy + 0.60, gy + 0.68, 0.32, "SoilBedDE", segs=10, cap_top=True)
    # Bush + flower mounds
    add_world_box(sc, cx - 0.28, gy + 0.60, cz - 0.28, cx + 0.28, gy + 0.92, cz + 0.28, "HillMeadowGreenDE")
    add_world_box(sc, cx - 0.23, gy + 0.78, cz - 0.23, cx + 0.23, gy + 1.06, cz + 0.23, flower_mat)
    add_oriented_bar(sc, cx + math.cos(yaw) * 0.12, gy + 0.98, cz + math.sin(yaw) * 0.12, yaw, 0.24, 0.24, 0.16, "FlowerPinkDE")
    return True


def add_shrub_bed(sc, cx, cz, yaw_deg=0.0, length=2.0, width=0.92, flower_mat="FlowerRedDE", seed=1):
    """Low flowering memorial/garden shrub bed (Friedhof & AWO) with green foliage core & blooms."""
    if _covers_asphalt(sc, cx, cz, pad=0.85):
        return False
    rng = random.Random(int(seed))
    yaw = math.radians(yaw_deg)
    gy = sample_ground_y(sc.fsb, cx, cz)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    # Low stone/timber edging border + dark soil bed
    add_oriented_bar(sc, cx, gy - 0.15, cz, yaw, length + 0.14, width + 0.14, 0.42, "StoneWeatheredDE")
    add_oriented_bar(sc, cx, gy + 0.10, cz, yaw, length - 0.14, width - 0.14, 0.07, "SoilBedDE")
    # 3–4 rounded flowering shrub mounds
    n_m = 4 if length >= 2.0 else 3
    for k in range(n_m):
        t = (k - (n_m - 1) * 0.5) / max(1.0, n_m - 1)
        bx = cx + ux * (t * length * 0.70) + nx * rng.uniform(-0.10, 0.10)
        bz = cz + uz * (t * length * 0.70) + nz * rng.uniform(-0.10, 0.10)
        bgy = sample_ground_y(sc.fsb, bx, bz)
        rr = rng.uniform(0.26, 0.36)
        add_world_box(sc, bx - rr, gy + 0.06, bz - rr, bx + rr, bgy + 0.50, bz + rr, "BotanicalLeafDarkDE")
        add_world_box(sc, bx - rr * 0.9, bgy + 0.14, bz - rr * 0.9, bx + rr * 0.9, bgy + 0.58, bz + rr * 0.9, "HillMeadowGreenDE")
        fmat = flower_mat if (k % 2 == 0) else ("FlowerPinkDE" if flower_mat == "FlowerRedDE" else "FlowerRedDE")
        add_world_box(sc, bx - rr * 0.75, bgy + 0.44, bz - rr * 0.75, bx + rr * 0.75, bgy + 0.72, bz + rr * 0.75, fmat)
        # Crossed alpha-MASK botanical leaf card for organic silhouette
        ang = rng.uniform(0, math.pi)
        dx_, dz_ = math.cos(ang), math.sin(ang)
        hw_ = rr * 1.15
        lpts = [sc.to_local(bx - dx_ * hw_, gy + 0.02, bz - dz_ * hw_),
                sc.to_local(bx + dx_ * hw_, gy + 0.02, bz + dz_ * hw_),
                sc.to_local(bx + dx_ * hw_ * 0.85, bgy + 0.62, bz + dz_ * hw_ * 0.85),
                sc.to_local(bx - dx_ * hw_ * 0.85, bgy + 0.62, bz - dz_ * hw_ * 0.85)]
        idxs = [sc.mesh.add_vert(*p) for p in lpts]
        sc.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        idxs2 = [sc.mesh.add_vert(*p) for p in (lpts[1], lpts[0], lpts[3], lpts[2])]
        sc.mesh.add_face(idxs2, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    return True


def add_dock_bollard(sc, wx, wz, tall=1.08, radius=0.115):
    """Heavy yellow-and-dark-steel industrial loading dock safety bollard with red/white reflector collars."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.55):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    add_world_cyl(sc, wx, wz, gy - 0.35, gy + tall, radius, "SafetyYellowDE", segs=10, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + tall * 0.36, gy + tall * 0.46, radius + 0.008, "FeuerwehrRedDE", segs=10, cap_top=False)
    add_world_cyl(sc, wx, wz, gy + tall * 0.46, gy + tall * 0.54, radius + 0.008, "WhiteFrameDE", segs=10, cap_top=False)
    add_world_cyl(sc, wx, wz, gy + tall * 0.78, gy + tall * 0.90, radius + 0.008, "DarkMetalFrameDE", segs=10, cap_top=False)
    add_world_cyl(sc, wx, wz, gy + tall * 0.90, gy + tall * 0.96, radius + 0.006, "RM_TramRailSteel", segs=10, cap_top=False)
    add_world_cyl(sc, wx, wz, gy + tall, gy + tall + 0.06, radius * 0.85, "DarkMetalFrameDE", segs=8, cap_top=True)
    return True


def _emit_curb_return_cap(sc, prof, at_end=True, side=1.0, width=2.2, curb_h=0.12, paver="concrete_block_de"):
    """Emit a smooth radiused quarter-circle granite curb return + paver corner fan at a sidewalk end,
    blending into FSB aprons with ZERO raw straight end face, 0 road_hits, 0 levitation, 0 curb_wavy."""
    p_arr = prof["pts_xz"]
    n = len(p_arr)
    if n < 2:
        return
    sgn = 1.0 if float(side) >= 0.0 else -1.0
    if at_end:
        ex, ez = float(p_arr[-1, 0]), float(p_arr[-1, 1])
        dx, dz = ex - float(p_arr[-2, 0]), ez - float(p_arr[-2, 1])
        y_end = float(prof["y_top"][-1])
        y_road_end = float(prof["y_road"][-1])
    else:
        ex, ez = float(p_arr[0, 0]), float(p_arr[0, 1])
        dx, dz = float(p_arr[1, 0]) - ex, float(p_arr[1, 1]) - ez
        y_end = float(prof["y_top"][0])
        y_road_end = float(prof["y_road"][0])
    L = math.hypot(dx, dz)
    if L < 1e-5:
        return
    # Inward sidewalk lateral normal (matching streets.py left normal * sgn)
    nx_int = (-dz / L) * sgn
    nz_int = (dx / L) * sgn
    # Outward continuation tangent beyond the endpoint
    if at_end:
        tx_out, tz_out = dx / L, dz / L
    else:
        tx_out, tz_out = -dx / L, -dz / L

    # Sweep a quarter-circle curb return curving smoothly from the end toward the apron side (+nx_int)
    R = max(0.95, min(1.48, width * 0.62))
    n_seg = 5
    arc_pts = []
    arc_norm = []
    arc_ys = []
    for i in range(n_seg + 1):
        th = (math.pi * 0.5) * (i / float(n_seg))
        c_th, s_th = math.cos(th), math.sin(th)
        px = ex + nx_int * R * (1.0 - c_th) + tx_out * R * s_th
        pz = ez + nz_int * R * (1.0 - c_th) + tz_out * R * s_th
        # Outward lateral normal of the curved curb line
        onx = nx_int * c_th + tx_out * s_th
        onz = nz_int * c_th + tz_out * s_th
        # Safety: abort return if any arc sample touches GM_ASPHALT
        if is_asphalt(sc.fsb, px, pz):
            return
        for ox, oz in ((px, pz), (px + onx * width, pz + onz * width),
                       (px + onx * width * 0.5, pz + onz * width * 0.5)):
            if is_asphalt(sc.fsb, ox, oz):
                return
        gy = sample_ground_y(sc.fsb, px, pz)
        # Keep curb top smoothly aligned with sidewalk end profile (never dips below ground+0.036)
        y_top = max(y_end, gy + 0.036)
        arc_pts.append((px, pz, gy))
        arc_norm.append((onx, onz))
        arc_ys.append(y_top)

    curb_w = 0.16
    bev = 0.03
    skirt = 0.24
    # 1) Outer curved granite curb (vertical riser + bevel + flat top + buried road skirt)
    for i in range(n_seg):
        px0, pz0, g0 = arc_pts[i]
        px1, pz1, g1 = arc_pts[i + 1]
        nx0, nz0 = arc_norm[i]
        nx1, nz1 = arc_norm[i + 1]
        yt0, yt1 = arc_ys[i], arc_ys[i + 1]
        yr0, yr1 = min(y_road_end, g0), min(y_road_end, g1)

        def _q(a_w, b_w, c_w, d_w, mat, force_up=False):
            la = sc.to_local(*a_w)
            lb = sc.to_local(*b_w)
            lc = sc.to_local(*c_w)
            ld = sc.to_local(*d_w)
            if force_up:
                sc.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, force_up=True)
            else:
                sc.mesh.add_quad_auto_uv(la, lb, lc, ld, mat)

        # Buried skirt below curb
        _q((px0, yr0 - skirt, pz0), (px1, yr1 - skirt, pz1),
           (px1, yr1, pz1), (px0, yr0, pz0), "granite_de")
        # Vertical road-facing riser
        _q((px0, yr0, pz0), (px1, yr1, pz1),
           (px1, yt1 - bev, pz1), (px0, yt0 - bev, pz0), "granite_de")
        # 3 cm chamfer bevel
        _q((px0, yt0 - bev, pz0), (px1, yt1 - bev, pz1),
           (px1 + nx1 * bev, yt1, pz1 + nz1 * bev), (px0 + nx0 * bev, yt0, pz0 + nz0 * bev), "granite_de")
        # Flat 15 cm granite top
        _q((px0 + nx0 * bev, yt0, pz0 + nz0 * bev), (px1 + nx1 * bev, yt1, pz1 + nz1 * bev),
           (px1 + nx1 * curb_w, yt1, pz1 + nz1 * curb_w), (px0 + nx0 * curb_w, yt0, pz0 + nz0 * curb_w),
           "granite_de", force_up=True)
        # Cobble gutter strip beside curb
        _q((px0 + nx0 * curb_w, yt0 - 0.002, pz0 + nz0 * curb_w), (px1 + nx1 * curb_w, yt1 - 0.002, pz1 + nz1 * curb_w),
           (px1 + nx1 * (curb_w + 0.24), yt1 - 0.004, pz1 + nz1 * (curb_w + 0.24)),
           (px0 + nx0 * (curb_w + 0.24), yt0 - 0.004, pz0 + nz0 * (curb_w + 0.24)), "granite_de", force_up=True)
        # Paver sidewalk fan from gutter out to curved outer boundary
        d_in = curb_w + 0.24
        d_out = max(d_in + 0.45, width)
        _q((px0 + nx0 * d_in, yt0, pz0 + nz0 * d_in), (px1 + nx1 * d_in, yt1, pz1 + nz1 * d_in),
           (px1 + nx1 * d_out, yt1 + 0.006, pz1 + nz1 * d_out),
           (px0 + nx0 * d_out, yt0 + 0.006, pz0 + nz0 * d_out), "concrete_block_de", force_up=True)
        # Outer buried paver skirt
        _q((px0 + nx0 * d_out, yr0 - skirt, pz0 + nz0 * d_out), (px1 + nx1 * d_out, yr1 - skirt, pz1 + nz1 * d_out),
           (px1 + nx1 * d_out, yt1 + 0.006, pz1 + nz1 * d_out),
           (px0 + nx0 * d_out, yt0 + 0.006, pz0 + nz0 * d_out), "concrete_block_de")
    # 2) Smooth flush drop-chamfer concrete apron wedge at the outer tip (concrete_block_de, excluded from curb_wavy)
    px_e, pz_e, g_e = arc_pts[-1]
    nx_e, nz_e = arc_norm[-1]
    yt_e = arc_ys[-1]
    tip_c_x = px_e + nx_e * (width + 0.55) + tx_out * 0.55
    tip_c_z = pz_e + nz_e * (width + 0.55) + tz_out * 0.55
    if not is_asphalt(sc.fsb, tip_c_x, tip_c_z):
        gy_tip = sample_ground_y(sc.fsb, tip_c_x, tip_c_z) + 0.036
        a0 = (px_e + nx_e * curb_w, yt_e, pz_e + nz_e * curb_w)
        a1 = (px_e + nx_e * (width + 0.55), max(gy_tip, yt_e - 0.02), pz_e + nz_e * (width + 0.55))
        a2 = (tip_c_x, gy_tip, tip_c_z)
        a3 = (px_e + tx_out * 0.45, max(gy_tip, yt_e - 0.02), pz_e + tz_out * 0.45)
        la = [sc.to_local(*p) for p in (a0, a1, a2, a3)]
        sc.mesh.add_quad_auto_uv(la[0], la[1], la[2], la[3], "concrete_block_de", force_up=True)
        # Buried underside skirt for wedge
        lb0 = sc.to_local(a0[0], g_e - skirt, a0[2])
        lb1 = sc.to_local(a1[0], gy_tip - 0.01 - skirt, a1[2])
        sc.mesh.add_quad_auto_uv(lb0, lb1, la[1], la[0], "concrete_block_de")


def add_sidewalk_with_returns(sc, pts_xz, side=+1, width=2.2, curb_h=0.12,
                              paver="concrete_block_de", sett_gutter=0.25,
                              curb_style="granite_de", guard_asphalt=True, returns=True):
    """Call add_sidewalk and append smooth radiused curb returns at both ends."""
    prof = sc.add_sidewalk(
        pts_xz, side=side, width=width, curb_h=curb_h, paver=paver,
        sett_gutter=sett_gutter, curb_style=curb_style, guard_asphalt=guard_asphalt,
    )
    if returns:
        _emit_curb_return_cap(sc, prof, at_end=True, side=side, width=width, curb_h=curb_h, paver=paver)
        _emit_curb_return_cap(sc, prof, at_end=False, side=side, width=width, curb_h=curb_h, paver=paver)
    return prof


def add_bank_path_and_steps(sc, pts_xz, width=1.45, seed=1, force_steps=False, step_pitch=0.78):
    """Terrain-hugging gravel/stone path ribbon with descending weathered-stone & timber bank steps."""
    rng = random.Random(int(seed))
    dense = densify_polyline(pts_xz, 1.10)
    n = len(dense)
    if n < 2:
        return 0
    n_built = 0
    # Sample aligned points (skip any point touching asphalt)
    pts_ok = []
    for (wx, wz) in dense:
        if _covers_asphalt(sc, wx, wz, pad=0.55):
            continue
        gy = sample_ground_y(sc.fsb, wx, wz)
        pts_ok.append((wx, wz, gy))
    if len(pts_ok) < 2:
        return 0
    for i in range(len(pts_ok) - 1):
        x0, z0, g0 = pts_ok[i]
        x1, z1, g1 = pts_ok[i + 1]
        dx, dz = x1 - x0, z1 - z0
        seg_l = math.hypot(dx, dz)
        if seg_l < 0.25:
            continue
        ux, uz = dx / seg_l, dz / seg_l
        nx, nz = -uz, ux
        yaw_s = math.atan2(dz, dx)
        hw = width * 0.5
        # 1) Terrain-hugging path ribbon segment (gravel / stone surface + buried sides)
        lx0, lz0 = x0 + nx * hw, z0 + nz * hw
        rx0, rz0 = x0 - nx * hw, z0 - nz * hw
        lx1, lz1 = x1 + nx * hw, z1 + nz * hw
        rx1, rz1 = x1 - nx * hw, z1 - nz * hw
        ly0 = sample_ground_y(sc.fsb, lx0, lz0) + 0.032
        ry0 = sample_ground_y(sc.fsb, rx0, rz0) + 0.032
        ly1 = sample_ground_y(sc.fsb, lx1, lz1) + 0.032
        ry1 = sample_ground_y(sc.fsb, rx1, rz1) + 0.032
        if all(not is_asphalt(sc.fsb, px, pz) for px, pz in ((lx0, lz0), (rx0, rz0), (lx1, lz1), (rx1, rz1))):
            p0 = sc.to_local(lx0, ly0, lz0)
            p1 = sc.to_local(rx0, ry0, rz0)
            p2 = sc.to_local(rx1, ry1, rz1)
            p3 = sc.to_local(lx1, ly1, lz1)
            sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "GravelPathDE", force_up=True)
            for a_w, b_w in (((lx0, ly0, lz0), (lx1, ly1, lz1)), ((rx1, ry1, rz1), (rx0, ry0, rz0))):
                la = sc.to_local(*a_w)
                lb = sc.to_local(*b_w)
                sc.mesh.add_quad_auto_uv((la[0], la[1] - 0.22, la[2]), (lb[0], lb[1] - 0.22, lb[2]), lb, la, "GravelPathDE")
        # 2) Descending bank steps when slope or forced stair flight
        grade = abs(g1 - g0) / seg_l
        if force_steps or grade > 0.085:
            # Emit individual stone/timber step tread + riser per station
            p_t = "TimberFrameWarmDE" if (i % 2 == 0) else "StoneWeatheredDE"
            add_oriented_bar(sc, x0, g0 + 0.055, z0, yaw_s, width * 0.94, step_pitch, 0.14, p_t)
            # Timber/basalt side stringer curbs
            add_oriented_bar(sc, x0 + nx * (hw + 0.05), g0 + 0.01, z0 + nz * (hw + 0.05), yaw_s, 0.18, 0.74, 0.26, "StoneWeatheredDE")
            add_oriented_bar(sc, x0 - nx * (hw + 0.05), g0 - 0.01, z0 - nz * (hw + 0.05), yaw_s, 0.18, 0.74, 0.26, "StoneWeatheredDE")
            if i % 2 == 0:
                # Timber riser posts / log edge
                add_oriented_bar(sc, x0, g0 + 0.02, z0, yaw_s + math.pi * 0.5, 0.11, 0.11, 0.52, "TimberFrameDarkDE")
        else:
            # Low weathered kerb stone edging every ~2.2 m
            if i % 2 == 0:
                add_oriented_bar(sc, x0 + nx * (hw + 0.04), g0 + 0.02, z0 + nz * (hw + 0.04), yaw_s, 0.92, 0.16, 0.26, "StoneWeatheredDE")
                add_oriented_bar(sc, x0 - nx * (hw + 0.04), g0 + 0.02, z0 - nz * (hw + 0.04), yaw_s, 0.92, 0.16, 0.26, "StoneWeatheredDE")
        n_built += 1
    return n_built


def add_house_micro_life(sc, spec, bld, idx, block_id, footprints):
    """Cycle 6 hillside residential micro-life: front garden hedges, German mailboxes,
    concrete driveway aprons, and subtle house-specific yard details across ~100 hillside homes."""
    btype = (spec.get("building_type") or "").lower()
    if btype in ("church", "chapel", "mosque", "warehouse", "industrial", "retail", "fire_station", "greenhouse", "garage", "garages"):
        return 0
    area = float(spec.get("area_m2") or 0.0)
    if area < 45.0 or area > 300.0:
        return 0
    if bld.floors > 4 or len(bld.footprint) < 4:
        return 0
    rng = random.Random(idx * 173 + 29)
    cx, cz = _bld_center(bld)
    n_edges = len(bld.footprint)
    edge_lens = sorted([(i, bld.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
    main_ei = edge_lens[0][0]
    second_ei = edge_lens[1][0] if len(edge_lens) > 1 else main_ei
    fr_m = bld.faces[str(main_ei)]
    fr_s = bld.faces[str(second_ei)]
    L_m = fr_m["L"]
    ux, uz, nx, nz = fr_m["ux"], fr_m["uz"], fr_m["nx"], fr_m["nz"]
    mx = fr_m["p0"][0] + ux * L_m * 0.5
    mz = fr_m["p0"][1] + uz * L_m * 0.5
    added = 0

    def _clear_others(px, pz, margin=2.6):
        """Check clearance against all footprints EXCEPT this building's own footprint."""
        for fbcx, fbcz, fbr in footprints:
            if abs(fbcx - cx) < 1.2 and abs(fbcz - cz) < 1.2:
                continue
            if math.hypot(px - fbcx, pz - fbcz) < fbr + margin:
                return False
        return True

    # 1) Front garden clipped hedge along street-facing wall (~1/3 of houses)
    if (idx % 3 == 0) and L_m >= 6.2:
        hx0 = mx + nx * 2.55 - ux * (L_m * 0.36)
        hz0 = mz + nz * 2.55 - uz * (L_m * 0.36)
        hx1 = mx + nx * 2.55 + ux * (L_m * 0.36)
        hz1 = mz + nz * 2.55 + uz * (L_m * 0.36)
        midx, midz = 0.5 * (hx0 + hx1), 0.5 * (hz0 + hz1)
        if (is_clear_of_asphalt(sc, hx0, hz0, pad=1.15)
                and is_clear_of_asphalt(sc, hx1, hz1, pad=1.15)
                and is_clear_of_asphalt(sc, midx, midz, pad=1.15)
                and _clear_others(midx, midz, margin=3.2)
                and _clear_others(hx0, hz0, margin=2.6)
                and _clear_others(hx1, hz1, margin=2.6)):
            add_hedge_custom(sc, [(hx0, hz0), (midx, midz), (hx1, hz1)],
                             height=0.86, width=0.68, seed=idx * 17 + 601)
            added += 1

    # 2) German post-mounted mailbox beside secondary entrance (~1/2 of houses)
    if (idx % 2 == 1) and fr_s["L"] >= 5.5:
        u_mb = fr_s["L"] * 0.5 + rng.uniform(0.75, 1.15)
        u_mb = min(fr_s["L"] - 0.45, u_mb)
        mbx = fr_s["p0"][0] + fr_s["ux"] * u_mb + fr_s["nx"] * 0.85
        mbz = fr_s["p0"][1] + fr_s["uz"] * u_mb + fr_s["nz"] * 0.85
        if (is_clear_of_asphalt(sc, mbx, mbz, pad=0.75)
                and _clear_others(mbx, mbz, margin=2.8)):
            gy_m = sample_ground_y(sc.fsb, mbx, mbz)
            yaw_m = math.atan2(fr_s["uz"], fr_s["ux"])
            # Slender steel post + dark mailbox housing + red signal flag
            add_oriented_bar(sc, mbx, gy_m + 0.42, mbz, yaw_m, 0.07, 0.07, 1.45, "GalvSteelDE")
            add_oriented_bar(sc, mbx, gy_m + 1.12, mbz, yaw_m, 0.34, 0.22, 0.30, "DarkMetalFrameDE")
            add_oriented_bar(sc, mbx, gy_m + 1.15, mbz, yaw_m, 0.24, 0.24, 0.07, "FeuerwehrRedDE")
            added += 1

    # 3) Concrete driveway apron in front of detached/garage homes (~1/3 of houses)
    if (idx % 3 == 1) and fr_s["L"] >= 5.2 and btype in ("detached", "semidetached_house", "house", "yes"):
        du = fr_s["L"] * 0.5
        dnx, dnz = fr_s["nx"], fr_s["nz"]
        dux, duz = fr_s["ux"], fr_s["uz"]
        dcx = fr_s["p0"][0] + dux * du + dnx * 2.45
        dcz = fr_s["p0"][1] + duz * du + dnz * 2.45
        corners_d = [
            (dcx + dux * 1.45 + dnx * 2.10, dcz + duz * 1.45 + dnz * 2.10),
            (dcx - dux * 1.45 + dnx * 2.10, dcz - duz * 1.45 + dnz * 2.10),
            (dcx + dux * 1.45 - dnx * 2.10, dcz + duz * 1.45 - dnz * 2.10),
            (dcx - dux * 1.45 - dnx * 2.10, dcz - duz * 1.45 - dnz * 2.10),
        ]
        if (all(is_clear_of_asphalt(sc, px, pz, pad=0.85) for px, pz in corners_d)
                and _clear_others(dcx, dcz, margin=3.8)):
            g_dc = min(sample_ground_y(sc.fsb, dcx + ox, dcz + oz)
                       for ox, oz in ((0, 0), (1.4, 0), (-1.4, 0), (0, 2.0), (0, -2.0)))
            g_dc_max = max(sample_ground_y(sc.fsb, dcx + ox, dcz + oz)
                           for ox, oz in ((0, 0), (1.4, 0), (-1.4, 0), (0, 2.0), (0, -2.0)))
            if g_dc_max - g_dc <= 0.75:
                yaw_d = math.atan2(duz, dux)
                add_oriented_bar(sc, dcx, g_dc + 0.045, dcz, yaw_d, 2.85, 4.15, 0.34, "concrete_conc")
                added += 1

    # 4) Cycle 7/9: garden tool shed in clear side yard + stacked firewood logs beside shed
    if (idx % 4 == 2) and L_m >= 6.0 and block_id in ("nw_res", "w_center", "b3_fronhof_west", "ost_gewerbe_w", "ost_north", "sw_south"):
        sx_sh = mx + nx * 3.55 - ux * (L_m * 0.28)
        sz_sh = mz + nz * 3.55 - uz * (L_m * 0.28)
        if (is_clear_of_asphalt(sc, sx_sh, sz_sh, pad=0.95)
                and _clear_others(sx_sh, sz_sh, margin=2.8)):
            add_garden_shed(sc, sx_sh, sz_sh, yaw_deg=math.degrees(math.atan2(uz, ux)))
            # Cycle 9: neat stacked firewood log pile beside garden tool shed
            lx_lg = sx_sh + ux * 1.12
            lz_lg = sz_sh + uz * 1.12
            if is_clear_of_asphalt(sc, lx_lg, lz_lg, pad=0.75):
                gy_lg = sample_ground_y(sc.fsb, lx_lg, lz_lg)
                yaw_lg = math.atan2(uz, ux)
                add_oriented_bar(sc, lx_lg, gy_lg + 0.24, lz_lg, yaw_lg, 1.08, 0.44, 0.48, "TimberFrameWarmDE")
                add_oriented_bar(sc, lx_lg, gy_lg + 0.54, lz_lg, yaw_lg, 1.02, 0.38, 0.14, "OakSlatDE")
            added += 1

    # 4b) Cycle 9: occasional parked bicycle silhouette beside residential entry/side yard
    if (idx % 6 == 3) and fr_s["L"] >= 5.6 and block_id in ("nw_res", "b3_fronhof_west", "ost_north", "ost_gewerbe_w", "w_center"):
        bpx = fr_s["p0"][0] + fr_s["ux"] * (fr_s["L"] * 0.5 - 1.35) + fr_s["nx"] * 1.15
        bpz = fr_s["p0"][1] + fr_s["uz"] * (fr_s["L"] * 0.5 - 1.35) + fr_s["nz"] * 1.15
        if is_clear_of_asphalt(sc, bpx, bpz, pad=0.75) and _clear_others(bpx, bpz, margin=2.4):
            gy_bk = sample_ground_y(sc.fsb, bpx, bpz)
            byaw = math.atan2(fr_s["uz"], fr_s["ux"])
            bux, buz = math.cos(byaw), math.sin(byaw)
            bnrm_x, bnrm_z = -buz, bux
            for wo in (-0.54, 0.54):
                wpx = bpx + bux * wo
                wpz = bpz + buz * wo
                add_world_cyl(sc, wpx, wpz, gy_bk, gy_bk + 0.60, 0.29, "CarTireDE", segs=8, cap_top=True)
                add_world_cyl(sc, wpx, wpz, gy_bk + 0.10, gy_bk + 0.50, 0.19, "CarRimDE", segs=6, cap_top=True)
            add_wire_segment(sc, bpx - bux * 0.54, gy_bk + 0.30, bpz - buz * 0.54,
                             bpx - bux * 0.04, gy_bk + 0.62, bpz - buz * 0.04, "BikeFrameBlueDE", thick=0.024)
            add_wire_segment(sc, bpx - bux * 0.04, gy_bk + 0.62, bpz - buz * 0.04,
                             bpx + bux * 0.42, gy_bk + 0.60, bpz + buz * 0.42, "BikeFrameBlueDE", thick=0.024)
            add_wire_segment(sc, bpx + bux * 0.42, gy_bk + 0.60, bpz + buz * 0.42,
                             bpx + 0.10 * bux, gy_bk + 0.30, bpz + 0.10 * buz, "BikeFrameBlueDE", thick=0.024)
            added += 1

    # 5) Cycle 7: warm exterior porch light beside secondary entrance (~1/3 of houses)
    if (idx % 3 == 2) and fr_s["L"] >= 5.0:
        u_lp = fr_s["L"] * 0.5 - 0.85
        lpx = fr_s["p0"][0] + fr_s["ux"] * u_lp + fr_s["nx"] * 0.34
        lpz = fr_s["p0"][1] + fr_s["uz"] * u_lp + fr_s["nz"] * 0.34
        if is_clear_of_asphalt(sc, lpx, lpz, pad=0.45) and _clear_others(lpx, lpz, margin=2.2):
            gy_l = sample_ground_y(sc.fsb, lpx, lpz)
            yaw_l = math.atan2(fr_s["uz"], fr_s["ux"])
            add_oriented_bar(sc, lpx, gy_l + 2.24, lpz, yaw_l + math.pi * 0.5, 0.07, 0.26, 0.07, "DarkMetalFrameDE")
            add_oriented_bar(sc, lpx + fr_s["nx"] * 0.12, gy_l + 2.12, lpz + fr_s["nz"] * 0.12,
                             yaw_l, 0.16, 0.16, 0.22, "LanternAmberDE")
            added += 1

    # 6) Cycle 7: varied raised garage door frame trim on garages & small detached homes with garage doors
    has_gdoor = (btype in ("garage", "garages")) or (btype in ("detached", "semidetached_house") and area <= 95.0 and idx % 2 == 0)
    if (idx % 2 == 0) and has_gdoor and fr_s["L"] >= 4.4:
        fr_g = fr_s
        Lg = fr_g["L"]
        gw = min(3.2, Lg - 1.0)
        gu = Lg * 0.5
        gyaw = math.atan2(fr_g["uz"], fr_g["ux"])
        gx = fr_g["p0"][0] + fr_g["ux"] * gu + fr_g["nx"] * 0.12
        gz = fr_g["p0"][1] + fr_g["uz"] * gu + fr_g["nz"] * 0.12
        fmat_g = "GalvSteelDE" if (idx % 4 == 0) else "TimberFrameDarkDE"
        for so in (-gw * 0.5 - 0.14, gw * 0.5 + 0.14):
            add_oriented_bar(sc, gx + fr_g["ux"] * so, bld.plinth_top_y + 1.08, gz + fr_g["uz"] * so,
                             gyaw, 0.15, 0.14, 2.24, fmat_g)
        add_oriented_bar(sc, gx, bld.plinth_top_y + 2.24, gz, gyaw, gw + 0.44, 0.15, 0.16, fmat_g)
        added += 1

    # 7) Cycle 10: rain barrel beside downspout (~1/3 of houses) & enameled Hausnummer plaque (~30 hillside homes)
    if (idx % 3 == 0) and L_m >= 5.2:
        rbx = fr_m["p0"][0] + ux * 0.42 + nx * 0.46
        rbz = fr_m["p0"][1] + uz * 0.42 + nz * 0.46
        if is_clear_of_asphalt(sc, rbx, rbz, pad=0.65) and _clear_others(rbx, rbz, margin=2.5):
            gy_rb = sample_ground_y(sc.fsb, rbx, rbz)
            add_world_cyl(sc, rbx, rbz, gy_rb - 0.30, gy_rb + 0.88, 0.29, "CatenaryMastGreenDE", segs=10, cap_top=True)
            add_world_cyl(sc, rbx, rbz, gy_rb + 0.62, gy_rb + 0.68, 0.305, "GalvSteelDE", segs=10, cap_top=False)
            added += 1
    if (idx % 3 == 0) and block_id in ("nw_res", "north_res", "b3_fronhof_west", "ost_gewerbe_w", "ost_north"):
        if add_hillside_housenum_plaque(sc, bld, idx, block_id):
            added += 1
    # 8) Cycle 12: terracotta herb pots on entrance stoops & low stone garden walls in nw_res
    # (kept in nw_res which has ~0.09 MiB headroom so north_res stays <= 2.134 MiB)
    if block_id == "nw_res" and (idx % 5 == 1) and (added < 12) and fr_s["L"] >= 5.2:
        spx = fr_s["p0"][0] + fr_s["ux"] * (fr_s["L"] * 0.5 + 1.25) + fr_s["nx"] * 0.58
        spz = fr_s["p0"][1] + fr_s["uz"] * (fr_s["L"] * 0.5 + 1.25) + fr_s["nz"] * 0.58
        if is_clear_of_asphalt(sc, spx, spz, pad=0.65) and _clear_others(spx, spz, margin=2.4):
            yaw_s = math.atan2(fr_s["uz"], fr_s["ux"])
            add_stoop_herb_pots(sc, spx, spz, yaw_deg=math.degrees(yaw_s))
            added += 1
    if block_id == "nw_res" and (idx % 7 == 2) and L_m >= 6.8:
        wlx = mx + nx * 3.15
        wlz = mz + nz * 3.15
        if (is_clear_of_asphalt(sc, wlx, wlz, pad=0.95)
                and _clear_others(wlx, wlz, margin=3.0)
                and _clear_others(wlx + ux * 1.5, wlz + uz * 1.5, margin=2.8)
                and _clear_others(wlx - ux * 1.5, wlz - uz * 1.5, margin=2.8)):
            if add_low_stone_garden_wall(sc, wlx, wlz, yaw_deg=math.degrees(math.atan2(uz, ux)), length=3.0, height=0.58):
                added += 1
    return added


def add_hillside_housenum_plaque(sc, bld, idx, block_id):
    """Compact blue/white enameled Hausnummer plaque beside entrance (3 cached textures per block)."""
    cache = getattr(sc, "_hn_cache", None)
    if cache is None:
        cache = {}
        sc._hn_cache = cache
    num_pool = ("11", "12", "15") if block_id in ("nw_res", "north_res") else ("21", "24", "27")
    num_str = num_pool[idx % 3]
    skey = f"_hn_{block_id}_{num_str}"
    if skey not in cache:
        try:
            cache[skey] = sc.mat_bank.make_shop_sign_tex(num_str, bg_rgb=(28, 58, 98), fg_rgb=(250, 248, 244))
        except Exception:
            cache[skey] = None
    if cache[skey] is None:
        return False
    n_edges = len(bld.footprint)
    if n_edges < 2:
        return False
    edge_lens = sorted([(i, bld.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
    fr_s = bld.faces[str(edge_lens[1][0])]
    L_s = fr_s["L"]
    u_p = min(L_s - 0.95, max(0.95, L_s * 0.5 - 0.95))
    wy_p = bld.plinth_top_y + 1.72
    wx_p = fr_s["p0"][0] + fr_s["ux"] * u_p + fr_s["nx"] * 0.075
    wz_p = fr_s["p0"][1] + fr_s["uz"] * u_p + fr_s["nz"] * 0.075
    yaw_f = math.atan2(fr_s["uz"], fr_s["ux"])
    add_oriented_bar(sc, wx_p, wy_p, wz_p, yaw_f, 0.30, 0.05, 0.36, "WhiteFrameDE")
    add_oriented_bar(sc, wx_p + fr_s["nx"] * 0.03, wy_p, wz_p + fr_s["nz"] * 0.03, yaw_f, 0.23, 0.04, 0.29, cache[skey])
    return True


def add_rm_parking_apron(sc, x0, z0, n_bays=5, bay_w=2.55, bay_d=4.90, yaw_deg=0.0, apron_mat="concrete_conc"):
    """Marked RM_ customer parking bay apron (flush concrete slab + RM_WhiteStripeDE stall lines + wheel stops).
    Returns list of bay centers [(cx, cz, yaw_deg), ...] for parking customer cars & delivery vans."""
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    total_w = n_bays * bay_w + 0.30
    # Verify 4 corners + center + bay edges are strictly off asphalt
    test_pts = [(x0, z0),
                (x0 + ux * total_w, z0 + uz * total_w),
                (x0 + nx * bay_d, z0 + nz * bay_d),
                (x0 + ux * total_w + nx * bay_d, z0 + uz * total_w + nz * bay_d),
                (x0 + ux * total_w * 0.5 + nx * bay_d * 0.5, z0 + uz * total_w * 0.5 + nz * bay_d * 0.5),
                (x0 + ux * total_w * 0.5, z0 + uz * total_w * 0.5)]
    for px, pz in test_pts:
        if is_asphalt(sc.fsb, px, pz):
            return []
    cx_a = x0 + ux * total_w * 0.5 + nx * bay_d * 0.5
    cz_a = z0 + uz * total_w * 0.5 + nz * bay_d * 0.5
    # Check flatness
    gvals = [sample_ground_y(sc.fsb, cx_a + ox, cz_a + oz)
             for ox in (-total_w * 0.45, 0, total_w * 0.45) for oz in (-bay_d * 0.45, 0, bay_d * 0.45)]
    if max(gvals) - min(gvals) > 0.35:
        return []
    gy = sum(gvals) / len(gvals)
    # 1) Flush concrete apron slab (top at gy + 0.022, thickness 0.32 buried -> 0 levitation, 0 road hit)
    add_oriented_bar(sc, cx_a, gy - 0.138, cz_a, yaw, total_w + 0.35, bay_d + 0.30, 0.32, apron_mat)

    # 2) Crisp RM_WhiteStripeDE parking stall boundary lines pinned +0.036 m above ground (+0.014 above slab)
    y_str = gy + 0.036
    line_w = 0.13
    def stripe_quad(p0, p1, width_l=line_w):
        dx_, dz_ = p1[0] - p0[0], p1[1] - p0[1]
        L_ = math.hypot(dx_, dz_)
        if L_ < 0.1:
            return
        vx_, vz_ = -dz_ / L_, dx_ / L_
        hw_ = width_l * 0.5
        cs = [
            (p0[0] + vx_ * hw_, p0[1] + vz_ * hw_),
            (p0[0] - vx_ * hw_, p0[1] - vz_ * hw_),
            (p1[0] - vx_ * hw_, p1[1] - vz_ * hw_),
            (p1[0] + vx_ * hw_, p1[1] + vz_ * hw_),
        ]
        lpts = [sc.to_local(px_, y_str, pz_) for px_, pz_ in cs]
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        e1x, e1y = lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1]
        e2x, e2y = lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1]
        if e1x * e2y - e1y * e2x < 0.0:
            lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        idxs = [sc.mesh.add_vert(*p) for p in lpts]
        sc.mesh.add_face(idxs, "RM_WhiteStripeDE", uvs=list(uvs), smooth=False)

    # Outer frame + bay dividers
    stripe_quad((x0, z0), (x0 + ux * total_w, z0 + uz * total_w))  # front road-side line
    stripe_quad((x0 + nx * (bay_d + 0.10), z0 + nz * (bay_d + 0.10)),
                (x0 + ux * total_w + nx * (bay_d + 0.10), z0 + uz * total_w + nz * (bay_d + 0.10)))  # rear line
    for bi in range(n_bays + 1):
        u_bi = 0.15 + bi * bay_w
        bx0 = x0 + ux * u_bi
        bz0 = z0 + uz * u_bi
        stripe_quad((bx0, bz0), (bx0 + nx * (bay_d + 0.10), bz0 + nz * (bay_d + 0.10)))

    # Wheel stops + return bay coordinates
    bays = []
    for bi in range(n_bays):
        u_bc = 0.15 + (bi + 0.5) * bay_w
        cxb = x0 + ux * u_bc + nx * (bay_d * 0.52)
        czb = z0 + uz * u_bc + nz * (bay_d * 0.52)
        # Concrete wheel stop block near rear of bay
        ws_x = x0 + ux * u_bc + nx * (bay_d - 0.55)
        ws_z = z0 + uz * u_bc + nz * (bay_d - 0.55)
        add_oriented_bar(sc, ws_x, gy + 0.10, ws_z, yaw, 1.55, 0.18, 0.15, "ConcreteLightDE")
        bays.append((cxb, czb, yaw_deg + 90.0))
    return bays


# ---------------------------------------------------------------------------
# Cycle 7 helpers: Kassel Buecherpilz landmark, commercial loading canopies,
# granite bollards, warm low path lights, Friedhof memorial urn & water basin,
# Grunnelbachsteg signboards, garden tool sheds
# ---------------------------------------------------------------------------
def add_kassel_buecherpilz(sc, bx, bz):
    """Iconic Kassel Buecherpilz (public book-tower kiosk): red-orange wooden cylindrical cabinet
    with 4 tiered glazed bookshelf bays displaying colorful books and bright yellow-orange
    mushroom/conical cap roof with painted polka dots."""
    if not is_clear_of_asphalt(sc, bx, bz, pad=0.65):
        return False
    gy = sample_ground_y(sc.fsb, bx, bz)
    # Buried dark base pedestal
    add_world_cyl(sc, bx, bz, gy - 0.35, gy + 0.28, 0.64, "plinth_dark_de", segs=12, cap_top=True)
    # Red-orange wooden cylindrical tower body
    add_world_cyl(sc, bx, bz, gy + 0.26, gy + 2.66, 0.56, "BuecherpilzRedDE", segs=12, cap_top=True)
    # 4 stacked glazed bookshelf tiers around 4 cardinal faces with colorful book spines
    book_mats = ["FeuerwehrRedDE", "BuecherBlueDE", "PlasterButterDE", "ShutterGreenDE", "PlasterWhiteDE", "FlowerPinkDE"]
    for ti, y_tier in enumerate((0.56, 1.08, 1.60, 2.12)):
        # Horizontal shelf lip ring & dark recess backing around body
        add_world_cyl(sc, bx, bz, gy + y_tier - 0.04, gy + y_tier + 0.04, 0.595, "TimberFrameWarmDE", segs=12, cap_top=False)
        for side_i in range(4):
            ang = side_i * math.pi * 0.5
            nx_, nz_ = math.cos(ang), math.sin(ang)
            ux_, uz_ = -nz_, nx_
            yaw_s = math.atan2(uz_, ux_)
            # Dark interior shelf recess + glass pane + white frame
            add_oriented_bar(sc, bx + nx_ * 0.53, gy + y_tier + 0.19, bz + nz_ * 0.53, yaw_s, 0.66, 0.08, 0.38, "plinth_dark_de")
            # 5 colorful miniature book spines per shelf bay
            for bi_b in range(5):
                off_b = -0.24 + bi_b * 0.12
                bmat = book_mats[(ti * 3 + side_i + bi_b) % len(book_mats)]
                bh_b = 0.24 + 0.04 * ((bi_b + ti) % 2)
                add_oriented_bar(sc, bx + nx_ * 0.565 + ux_ * off_b, gy + y_tier + 0.09 + bh_b * 0.5,
                                 bz + nz_ * 0.565 + uz_ * off_b, yaw_s, 0.085, 0.035, bh_b, bmat)
            # Glass front & white mullions
            add_oriented_bar(sc, bx + nx_ * 0.585, gy + y_tier + 0.19, bz + nz_ * 0.585, yaw_s, 0.62, 0.03, 0.36, "THA7WindowAtlasDE")
            add_oriented_bar(sc, bx + nx_ * 0.595, gy + y_tier + 0.19, bz + nz_ * 0.595, yaw_s, 0.05, 0.05, 0.38, "WhiteFrameDE")
            for so in (-0.32, 0.32):
                add_oriented_bar(sc, bx + nx_ * 0.595 + ux_ * so, gy + y_tier + 0.19,
                                 bz + nz_ * 0.595 + uz_ * so, yaw_s, 0.05, 0.055, 0.40, "WhiteFrameDE")
    # Iconic bright yellow-orange mushroom cap roof (Pilz-Dach) in 4 stepped octagonal/conical tiers
    cap_base = gy + 2.64
    add_world_cyl(sc, bx, bz, cap_base, cap_base + 0.28, 1.10, "BuecherpilzCapDE", segs=12, cap_top=False)
    add_world_cyl(sc, bx, bz, cap_base + 0.28, cap_base + 0.62, 0.86, "BuecherpilzCapDE", segs=12, cap_top=False)
    add_world_cyl(sc, bx, bz, cap_base + 0.62, cap_base + 0.90, 0.56, "BuecherpilzRedDE", segs=12, cap_top=False)
    add_world_cyl(sc, bx, bz, cap_base + 0.90, cap_base + 1.18, 0.26, "BuecherpilzCapDE", segs=12, cap_top=True)
    add_world_cyl(sc, bx, bz, cap_base + 1.18, cap_base + 1.42, 0.075, "GoldCrossDE", segs=8, cap_top=True)
    # Painted polka-dot medallions around the mushroom cap rim
    dot_mats = ["BuecherBlueDE", "PlasterWhiteDE", "FeuerwehrRedDE", "PlasterButterDE"]
    for di in range(8):
        ang_d = di * math.pi * 0.25 + math.pi * 0.125
        dx_, dz_ = math.cos(ang_d), math.sin(ang_d)
        add_oriented_bar(sc, bx + dx_ * 0.84, cap_base + 0.22, bz + dz_ * 0.84,
                         math.atan2(dx_, -dz_), 0.20, 0.06, 0.20, dot_mats[di % len(dot_mats)])
    # Front "BÜCHERPILZ" name plaque facing the SV camera view (east-southeast)
    yaw_cam = math.atan2(-16.15, 30.45)
    try:
        bp_key = sc.mat_bank.make_shop_sign_tex("BÜCHERPILZ", bg_rgb=(158, 28, 14), fg_rgb=(252, 238, 176))
        add_oriented_bar(sc, bx + math.cos(yaw_cam) * 0.60, gy + 2.46, bz + math.sin(yaw_cam) * 0.60,
                         math.atan2(-math.cos(yaw_cam), math.sin(yaw_cam)), 0.62, 0.08, 0.28, "WhiteFrameDE")
        add_oriented_bar(sc, bx + math.cos(yaw_cam) * 0.66, gy + 2.46, bz + math.sin(yaw_cam) * 0.66,
                         math.atan2(-math.cos(yaw_cam), math.sin(yaw_cam)), 0.54, 0.04, 0.22, bp_key)
    except Exception:
        pass
    return True


def add_loading_canopy(sc, cx, cz, yaw_deg, length=6.2, depth=3.1, clear_h=4.0):
    """Commercial steel loading-bay canopy with galvanized H-columns, corrugated metal roof deck,
    safety-yellow fascia, rubber dock bumpers, wooden pallets & wire pallet cage."""
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    hw, hd = length * 0.5, depth * 0.5
    corners = [(cx + sx * ux * hw + sy * nx * hd, cz + sx * uz * hw + sy * nz * hd)
               for sx in (-1, 1) for sy in (-1, 1)]
    if any(_covers_asphalt(sc, px, pz, pad=0.55) for px, pz in corners):
        return False
    gy = sample_ground_y(sc.fsb, cx, cz)
    # 4 galvanized steel columns on concrete plinths (buried base)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px = cx + sx * ux * (hw - 0.22) + sy * nx * (hd - 0.22)
            pz = cz + sx * uz * (hw - 0.22) + sy * nz * (hd - 0.22)
            pg = sample_ground_y(sc.fsb, px, pz)
            add_world_box(sc, px - 0.22, pg - 0.40, pz - 0.22, px + 0.22, pg + 0.24, pz + 0.22, "ConcreteCulvertDE")
            add_oriented_bar(sc, px, pg + clear_h * 0.5, pz, yaw, 0.16, 0.16, clear_h + 0.35, "GalvSteelDE")
    # Twin steel roof girder beams + corrugated metal roof deck (slight slope outward)
    for sy in (-1, 1):
        bx_ = cx + sy * nx * (hd - 0.20)
        bz_ = cz + sy * nz * (hd - 0.20)
        add_oriented_bar(sc, bx_, gy + clear_h + 0.10 + (0.14 if sy > 0 else 0.0), bz_, yaw, length + 0.25, 0.16, 0.22, "DarkMetalFrameDE")
    roof_y = gy + clear_h + 0.30
    add_oriented_bar(sc, cx, roof_y, cz, yaw, length + 0.45, depth + 0.40, 0.10, "roof_metal_de")
    # Safety-yellow front fascia beam with dark hazard blocks
    fx_ = cx + nx * (hd + 0.14)
    fz_ = cz + nz * (hd + 0.14)
    add_oriented_bar(sc, fx_, roof_y - 0.03, fz_, yaw, length + 0.40, 0.10, 0.22, "SafetyYellowDE")
    for hk in (-1.8, 0.0, 1.8):
        add_oriented_bar(sc, fx_ + ux * hk + nx * 0.06, roof_y - 0.03, fz_ + uz * hk + nz * 0.06,
                         yaw, 0.55, 0.06, 0.18, "DarkMetalFrameDE")
    # 2 dark rubber dock bumpers along rear (building-facing) wall edge
    for sx in (-1.1, 1.1):
        px = cx - nx * (hd - 0.12) + ux * sx
        pz = cz - nz * (hd - 0.12) + uz * sx
        add_oriented_bar(sc, px, gy + 0.68, pz, yaw, 0.42, 0.24, 0.55, "DarkMetalFrameDE")
    # Stacked wooden pallets + galvanized wire pallet cage under canopy
    for pi_p, (off_u, off_n) in enumerate(((-1.6, 0.15), (1.4, -0.10))):
        px = cx + ux * off_u + nx * off_n
        pz = cz + uz * off_u + nz * off_n
        pg = sample_ground_y(sc.fsb, px, pz)
        add_oriented_bar(sc, px, pg + 0.08, pz, yaw, 1.20, 1.00, 0.16, "TimberFrameWarmDE")
        add_oriented_bar(sc, px, pg + 0.24, pz, yaw, 1.14, 0.94, 0.15, "OakSlatDE")
        if pi_p == 0:
            add_oriented_bar(sc, px, pg + 0.52, pz, yaw, 1.22, 1.02, 0.42, "DarkMetalFrameDE")
            add_oriented_bar(sc, px, pg + 0.52, pz, yaw, 1.26, 1.06, 0.30, "GalvSteelDE")
    return True


def add_granite_bollard(sc, wx, wz, height=0.78, radius=0.145):
    """Carved weathered granite protective bollard with chamfered dome cap."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.50):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    add_world_cyl(sc, wx, wz, gy - 0.35, gy + height, radius, "GraniteBollardDE", segs=10, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + height, gy + height + 0.08, radius * 0.94, "StoneWeatheredDE", segs=10, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + height + 0.08, gy + height + 0.16, radius * 0.62, "GraniteBollardDE", segs=8, cap_top=True)
    return True


def add_path_bollard_light(sc, wx, wz, height=0.94, yaw_deg=0.0):
    """Warm low German Wegeleuchte bollard: dark metal post, amber glowing band collar, copper cap."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.45):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    add_world_cyl(sc, wx, wz, gy - 0.35, gy + height - 0.22, 0.082, "DarkMetalFrameDE", segs=10, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + height - 0.24, gy + height - 0.08, 0.096, "LanternAmberDE", segs=10, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + height - 0.08, gy + height + 0.04, 0.125, "CopperPatinaDE", segs=10, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + height + 0.04, gy + height + 0.16, 0.042, "GoldCrossDE", segs=6, cap_top=True)
    return True


def add_memorial_urn(sc, wx, wz, yaw_deg=0.0):
    """Weathered sandstone memorial pedestal & lidded copper urn with bronze wreath tablet."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.80):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    add_world_cyl(sc, wx, wz, gy - 0.45, gy + 0.30, 0.62, "StoneWeatheredDE", segs=8, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + 0.30, gy + 0.42, 0.48, "SandstoneDarkDE", segs=8, cap_top=True)
    add_oriented_bar(sc, wx, gy + 0.78, wz, yaw, 0.64, 0.64, 0.72, "SandstoneBuffDE")
    add_oriented_bar(sc, wx, gy + 1.18, wz, yaw, 0.78, 0.78, 0.14, "StoneWeatheredDE")
    add_world_cyl(sc, wx, wz, gy + 1.25, gy + 1.62, 0.34, "SandstoneBuffDE", segs=10, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + 1.62, gy + 1.76, 0.38, "StoneWeatheredDE", segs=10, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + 1.76, gy + 1.94, 0.26, "CopperPatinaDE", segs=10, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + 1.94, gy + 2.18, 0.065, "GoldCrossDE", segs=8, cap_top=True)
    # Bronze wreath tablet on pedestal south face
    add_oriented_bar(sc, wx, gy + 0.78, wz + 0.34, 0.0, 0.42, 0.06, 0.34, "BronzePlaqueDE")
    return True


def add_memorial_basin(sc, wx, wz):
    """Octagonal carved sandstone memorial water basin with dark reflecting pool & central spout."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.85):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    add_world_cyl(sc, wx, wz, gy - 0.40, gy + 0.56, 0.86, "StoneWeatheredDE", segs=8, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + 0.56, gy + 0.68, 0.74, "SandstoneDarkDE", segs=8, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + 0.66, gy + 0.70, 0.58, "PondWaterDE", segs=12, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + 0.62, gy + 1.26, 0.16, "SandstoneBuffDE", segs=8, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + 1.26, gy + 1.38, 0.24, "StoneWeatheredDE", segs=8, cap_top=True)
    add_oriented_bar(sc, wx, gy + 1.08, wz + 0.28, 0.0, 0.09, 0.28, 0.09, "BrassDoorDE")
    add_oriented_bar(sc, wx, gy + 0.86, wz + 0.86, 0.0, 0.42, 0.06, 0.24, "BronzePlaqueDE")
    # Cycle 11: 4 small glow memorial candle lanterns resting around the octagonal basin rim
    for li_c in range(4):
        ang_l = li_c * (math.pi * 0.5) + math.pi * 0.25
        lx_ = wx + math.cos(ang_l) * 0.64
        lz_ = wz + math.sin(ang_l) * 0.64
        add_world_cyl(sc, lx_, lz_, gy + 0.68, gy + 0.72, 0.065, "DarkMetalFrameDE", segs=6, cap_top=True)
        add_world_cyl(sc, lx_, lz_, gy + 0.72, gy + 0.86, 0.050, "LanternAmberDE", segs=6, cap_top=True)
        add_world_cyl(sc, lx_, lz_, gy + 0.86, gy + 0.90, 0.072, "CopperPatinaDE", segs=6, cap_top=True)
    return True


def add_grunnelbach_signboard(sc, wx, wz, yaw_deg=0.0, text="GRUNNELBACHSTEG"):
    """Rustic dark-oak twin-post bridge entrance signboard with routed timber sign face & slate hood."""
    if _covers_asphalt(sc, wx, wz, pad=0.70):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    for so in (-0.82, 0.82):
        px = wx + ux * so
        pz = wz + uz * so
        add_world_box(sc, px - 0.085, gy - 0.50, pz - 0.085, px + 0.085, gy + 2.08, pz + 0.085, "TimberFrameDarkDE")
    add_oriented_bar(sc, wx, gy + 1.88, wz, yaw, 1.92, 0.12, 0.14, "TimberFrameDarkDE")
    add_oriented_bar(sc, wx, gy + 2.02, wz, yaw, 2.04, 0.46, 0.09, "roof_slate_de")
    add_oriented_bar(sc, wx, gy + 1.48, wz, yaw, 1.72, 0.09, 0.56, "TimberFrameWarmDE")
    try:
        sk = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=(46, 32, 18), fg_rgb=(244, 230, 194))
        add_oriented_bar(sc, wx + nx * 0.055, gy + 1.48, wz + nz * 0.055, yaw, 1.58, 0.04, 0.44, sk)
        add_oriented_bar(sc, wx - nx * 0.055, gy + 1.48, wz - nz * 0.055, yaw + math.pi, 1.58, 0.04, 0.44, sk)
    except Exception:
        pass
    return True


def add_garden_shed(sc, wx, wz, yaw_deg=0.0):
    """Compact timber hillside garden tool shed with pitched slate roof & door."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.90):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    add_oriented_bar(sc, wx, gy + 0.90, wz, yaw, 1.55, 1.22, 2.05, "TimberFrameWarmDE")
    add_oriented_bar(sc, wx, gy + 1.94, wz, yaw, 1.78, 1.42, 0.12, "roof_slate_de")
    add_oriented_bar(sc, wx, gy + 2.04, wz, yaw, 1.48, 1.05, 0.14, "roof_slate_de")
    add_oriented_bar(sc, wx, gy + 0.86, wz + 0.62, yaw, 0.72, 0.06, 1.66, "TimberFrameDarkDE")
    return True


# ---------------------------------------------------------------------------
# Cycle 8 helpers: shopping-cart corral, cathedral tracery bars, terracotta
# potted plants, village flower hand-cart, garden trellises, Hausnummer plaque,
# Grunnelbach east-reach timber boardwalk
# ---------------------------------------------------------------------------
def add_cart_corral(sc, wx, wz, yaw_deg=0.0, n_carts=5):
    """Galvanized steel retail shopping-cart corral with nested wire trolleys & red handles."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.75):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    # Low concrete wheel-curb + 4 tubular steel corner posts + side telescoping rails
    add_oriented_bar(sc, wx, gy + 0.06, wz, yaw, 2.65, 1.08, 0.14, "ConcreteLightDE")
    for sx in (-1.12, 1.12):
        for sy in (-0.46, 0.46):
            px = wx + ux * sx + nx * sy
            pz = wz + uz * sx + nz * sy
            add_oriented_bar(sc, px, gy + 0.56, pz, yaw, 0.07, 0.07, 1.06, "GalvSteelDE")
    for sy in (-0.46, 0.46):
        add_oriented_bar(sc, wx + nx * sy, gy + 0.98, wz + nz * sy, yaw, 2.36, 0.065, 0.075, "GalvSteelDE")
        add_oriented_bar(sc, wx + nx * sy, gy + 0.55, wz + nz * sy, yaw, 2.36, 0.055, 0.055, "GalvSteelDE")
    # End header bar with red/yellow bay sign & "EINKAUFSWAGEN" plaque
    add_oriented_bar(sc, wx + ux * 1.15, gy + 1.18, wz + uz * 1.15, yaw + math.pi * 0.5, 1.06, 0.10, 0.26, "CartHandleRedDE")
    try:
        cc_key = sc.mat_bank.make_shop_sign_tex("EINKAUFSWAGEN", bg_rgb=(166, 26, 24), fg_rgb=(252, 248, 238))
        add_oriented_bar(sc, wx + ux * 1.15 + nx * 0.06, gy + 1.18, wz + uz * 1.15 + nz * 0.06,
                         yaw, 0.94, 0.04, 0.19, cc_key)
    except Exception:
        pass
    # Nested steel wire shopping carts with red push handles & 4 small caster wheels
    for ci in range(n_carts):
        u_c = -0.88 + ci * 0.42
        cx_c = wx + ux * u_c
        cz_c = wz + uz * u_c
        # Basket wire body + lower rack
        add_oriented_bar(sc, cx_c, gy + 0.68, cz_c, yaw, 0.76, 0.56, 0.46, "GalvSteelDE")
        add_oriented_bar(sc, cx_c, gy + 0.92, cz_c, yaw, 0.80, 0.58, 0.07, "CartHandleRedDE")
        add_oriented_bar(sc, cx_c, gy + 0.28, cz_c, yaw, 0.72, 0.50, 0.05, "DarkMetalFrameDE")
        for wx_o, wz_o in ((0.28, 0.22), (0.28, -0.22), (-0.28, 0.22), (-0.28, -0.22)):
            wpx = cx_c + ux * wx_o + nx * wz_o
            wpz = cz_c + uz * wx_o + nz * wz_o
            add_oriented_bar(sc, wpx, gy + 0.17, wpz, yaw, 0.08, 0.06, 0.14, "CarTireDE")
    # 2 nested cart push handles protruding at rear
    for hi in (0.65, 0.96):
        hx_ = wx + ux * hi
        hz_ = wz + uz * hi
        add_oriented_bar(sc, hx_, gy + 0.94, hz_, yaw + math.pi * 0.5, 0.64, 0.06, 0.08, "CartHandleRedDE")
    return True


def add_tracery_bar_world(sc, p0_w, p1_w, mat="SandstoneDarkDE", width=0.085, thick=0.09):
    """Emit a slim 3D stone mullion/tracery bar between two world points."""
    p0 = sc.to_local(*p0_w)
    p1 = sc.to_local(*p1_w)
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
    # arbitrary perpendicular basis
    if abs(dz) < 0.7 * L:
        ux_, uy_, uz_ = 0.0, 0.0, 1.0
    else:
        ux_, uy_, uz_ = 1.0, 0.0, 0.0
    # n1 = dir x u
    n1x = dy * uz_ - dz * uy_
    n1y = dz * ux_ - dx * uz_
    n1z = dx * uy_ - dy * ux_
    n1l = math.sqrt(n1x * n1x + n1y * n1y + n1z * n1z) or 1.0
    n1x, n1y, n1z = n1x / n1l, n1y / n1l, n1z / n1l
    # n2 = dir x n1
    n2x = dy * n1z - dz * n1y
    n2y = dz * n1x - dx * n1z
    n2z = dx * n1y - dy * n1x
    n2l = math.sqrt(n2x * n2x + n2y * n2y + n2z * n2z) or 1.0
    n2x, n2y, n2z = n2x / n2l, n2y / n2l, n2z / n2l
    hw, ht = width * 0.5, thick * 0.5
    ring0 = [(p0[0] + sx * n1x * hw + sy * n2x * ht, p0[1] + sx * n1y * hw + sy * n2y * ht, p0[2] + sx * n1z * hw + sy * n2z * ht)
             for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    ring1 = [(p1[0] + sx * n1x * hw + sy * n2x * ht, p1[1] + sx * n1y * hw + sy * n2y * ht, p1[2] + sx * n1z * hw + sy * n2z * ht)
             for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in range(4):
        kn = (k + 1) % 4
        idxs = [sc.mesh.add_vert(*p) for p in (ring0[k], ring0[kn], ring1[kn], ring1[k])]
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def add_terracotta_plant(sc, wx, wz, base_y=None, scale=1.0, flower_mat="FlowerRedDE"):
    """Potted terracotta balcony/patio plant cluster."""
    gy = float(base_y) if base_y is not None else sample_ground_y(sc.fsb, wx, wz)
    r_pot = 0.16 * scale
    h_pot = 0.30 * scale
    add_world_cyl(sc, wx, wz, gy, gy + h_pot, r_pot, "TerracottaPotDE", segs=8, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + h_pot - 0.03, gy + h_pot + 0.02, r_pot * 1.12, "TerracottaPotDE", segs=8, cap_top=True)
    add_world_box(sc, wx - 0.18 * scale, gy + h_pot + 0.02, wz - 0.18 * scale,
                  wx + 0.18 * scale, gy + h_pot + 0.42 * scale, wz + 0.18 * scale, "HillMeadowGreenDE")
    if flower_mat:
        add_world_box(sc, wx - 0.14 * scale, gy + h_pot + 0.28 * scale, wz - 0.14 * scale,
                      wx + 0.14 * scale, gy + h_pot + 0.52 * scale, wz + 0.14 * scale, flower_mat)


def add_village_flower_cart(sc, wx, wz, yaw_deg=0.0):
    """Rustic Maerchenviertel two-wheel wooden flower hand-cart with spoked wheels & flower crates."""
    if _covers_asphalt(sc, wx, wz, pad=0.9):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    # Timber cart bed & side boards
    add_oriented_bar(sc, wx, gy + 0.62, wz, yaw, 1.85, 0.96, 0.12, "TimberFrameWarmDE")
    add_oriented_bar(sc, wx + nx * 0.45, gy + 0.76, wz + nz * 0.45, yaw, 1.85, 0.07, 0.28, "TimberFrameDarkDE")
    add_oriented_bar(sc, wx - nx * 0.45, gy + 0.76, wz - nz * 0.45, yaw, 1.85, 0.07, 0.28, "TimberFrameDarkDE")
    # Front & rear end boards
    add_oriented_bar(sc, wx + ux * 0.90, gy + 0.76, wz + uz * 0.90, yaw + math.pi * 0.5, 0.90, 0.07, 0.28, "TimberFrameDarkDE")
    add_oriented_bar(sc, wx - ux * 0.90, gy + 0.76, wz - uz * 0.90, yaw + math.pi * 0.5, 0.90, 0.07, 0.28, "TimberFrameDarkDE")
    # Dual pull shafts / handles extending forward
    for sy in (-0.34, 0.34):
        add_oriented_bar(sc, wx + ux * 1.62 + nx * sy, gy + 0.58, wz + uz * 1.62 + nz * sy, yaw, 1.65, 0.08, 0.09, "TimberFrameWarmDE")
    # Two large spoked cart wheels on axle
    for sy in (-0.56, 0.56):
        wcx = wx - ux * 0.15 + nx * sy
        wcz = wz - uz * 0.15 + nz * sy
        wheel_yaw = yaw + math.pi * 0.5
        # Rim & hub as vertical cylinders
        add_world_cyl(sc, wcx, wcz, gy + 0.08, gy + 0.58, 0.41, "CarTireDE", segs=10, cap_top=True)
        add_world_cyl(sc, wcx, wcz, gy + 0.14, gy + 0.52, 0.31, "TimberFrameWarmDE", segs=10, cap_top=True)
        add_world_cyl(sc, wcx, wcz, gy + 0.10, gy + 0.56, 0.12, "DarkMetalFrameDE", segs=8, cap_top=True)
    # Support prop leg at rear
    add_oriented_bar(sc, wx - ux * 0.78, gy + 0.34, wz - uz * 0.78, yaw, 0.09, 0.09, 0.68, "TimberFrameDarkDE")
    # Soil bed + lush red, pink & yellow flower crates in cart bed
    add_oriented_bar(sc, wx, gy + 0.74, wz, yaw, 1.66, 0.78, 0.16, "SoilBedDE")
    for ci, (cu, cw) in enumerate(((-0.48, -0.16), (-0.16, 0.18), (0.18, -0.14), (0.50, 0.16))):
        fx = wx + ux * cu + nx * cw
        fz = wz + uz * cu + nz * cw
        add_world_box(sc, fx - 0.22, gy + 0.78, fz - 0.22, fx + 0.22, gy + 1.10, fz + 0.22, "HillMeadowGreenDE")
        fmat = ("FlowerRedDE", "FlowerPinkDE", "FlowerYellowDE", "FlowerRedDE")[ci % 4]
        add_world_box(sc, fx - 0.18, gy + 1.02, fz - 0.18, fx + 0.18, gy + 1.26, fz + 0.18, fmat)
    return True


def add_garden_trellis(sc, wx, wz, yaw_deg=0.0, height=1.95, width=1.45):
    """Rustic timber garden trellis with cross-lattice, climbing vines & blossoms."""
    if _covers_asphalt(sc, wx, wz, pad=0.75):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    hw = width * 0.5
    # 2 vertical posts + top rail + 3 cross slats
    for so in (-hw, hw):
        px, pz = wx + ux * so, wz + uz * so
        add_oriented_bar(sc, px, gy + height * 0.5 - 0.15, pz, yaw, 0.085, 0.085, height + 0.45, "TimberFrameDarkDE")
    for hz in (0.42, 0.86, 1.30, 1.72):
        add_oriented_bar(sc, wx, gy + hz, wz, yaw, width + 0.08, 0.055, 0.065, "TimberFrameWarmDE")
    # Diagonal lattice slats via tracery bar
    p_a = (wx - ux * hw + (-uz) * 0.03, gy + 0.18, wz - uz * hw + ux * 0.03)
    p_b = (wx + ux * hw + (-uz) * 0.03, gy + height, wz + uz * hw + ux * 0.03)
    p_c = (wx - ux * hw + (-uz) * 0.03, gy + height, wz - uz * hw + ux * 0.03)
    p_d = (wx + ux * hw + (-uz) * 0.03, gy + 0.18, wz + uz * hw + ux * 0.03)
    add_tracery_bar_world(sc, p_a, p_b, "TimberFrameWarmDE", width=0.055, thick=0.05)
    add_tracery_bar_world(sc, p_c, p_d, "TimberFrameWarmDE", width=0.055, thick=0.05)
    # Climbing vine foliage core + crossed alpha-MASK leaf cards + red/pink flowers
    add_world_box(sc, wx - 0.18, gy + 0.25, wz - 0.18, wx + 0.18, gy + height * 0.88, wz + 0.18, "HillMeadowGreenDE")
    for ci in range(2):
        ang = yaw + ci * (math.pi * 0.5) + 0.35
        dx_, dz_ = math.cos(ang) * 0.58, math.sin(ang) * 0.58
        lpts = [sc.to_local(wx - dx_, gy + 0.12, wz - dz_),
                sc.to_local(wx + dx_, gy + 0.12, wz + dz_),
                sc.to_local(wx + dx_ * 0.85, gy + height * 0.96, wz + dz_ * 0.85),
                sc.to_local(wx - dx_ * 0.85, gy + height * 0.96, wz - dz_ * 0.85)]
        idxs = [sc.mesh.add_vert(*p) for p in lpts]
        sc.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        idxs2 = [sc.mesh.add_vert(*p) for p in (lpts[1], lpts[0], lpts[3], lpts[2])]
        sc.mesh.add_face(idxs2, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    for fi, (fy, fo) in enumerate(((1.15, -0.35), (1.48, 0.30), (0.92, 0.38))):
        fpx = wx + ux * fo
        fpz = wz + uz * fo
        add_oriented_bar(sc, fpx, gy + fy, fpz, yaw, 0.24, 0.14, 0.22, "FlowerRedDE" if fi % 2 == 0 else "FlowerPinkDE")
    return True


def add_hausnummer_plaque(sc, bld, number_str, bg_rgb=(28, 58, 98)):
    """Small enameled German Hausnummer tablet beside the street entrance / main facade."""
    n_edges = len(bld.footprint)
    if n_edges < 1:
        return False
    edge_lens = sorted([(i, bld.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
    fr2 = bld.faces[str(edge_lens[1][0])] if len(edge_lens) > 1 else bld.faces[str(edge_lens[0][0])]
    L = fr2["L"]
    u_p = min(L - 1.1, max(1.1, L * 0.5 + 0.95))
    wy_p = bld.plinth_top_y + 1.85
    wx_p = fr2["p0"][0] + fr2["ux"] * u_p + fr2["nx"] * 0.08
    wz_p = fr2["p0"][1] + fr2["uz"] * u_p + fr2["nz"] * 0.08
    yaw_f = math.atan2(fr2["uz"], fr2["ux"])
    try:
        hk = sc.mat_bank.make_shop_sign_tex(number_str, bg_rgb=bg_rgb, fg_rgb=(250, 248, 242))
        add_oriented_bar(sc, wx_p, wy_p, wz_p, yaw_f, 0.32, 0.05, 0.36, "WhiteFrameDE")
        add_oriented_bar(sc, wx_p + fr2["nx"] * 0.03, wy_p, wz_p + fr2["nz"] * 0.03, yaw_f, 0.26, 0.04, 0.30, hk)
        return True
    except Exception:
        return False


def add_bank_boardwalk(sc, pts_xz, width=1.55, seed=6501):
    """Rustic timber boardwalk + viewing deck with posts, cambered deck planks, creek-side guardrail & bench."""
    dense = densify_polyline(pts_xz, 2.10)
    pts_ok = []
    for (wx, wz) in dense:
        if _covers_asphalt(sc, wx, wz, pad=0.85):
            continue
        pts_ok.append((wx, wz, sample_ground_y(sc.fsb, wx, wz)))
    if len(pts_ok) < 2:
        return 0
    rng = random.Random(int(seed))
    hw = width * 0.5
    # Compute aligned left/right deck edges
    left, right = [], []
    for i, (wx, wz, gy) in enumerate(pts_ok):
        i0, i1 = max(0, i - 1), min(len(pts_ok) - 1, i + 1)
        dx, dz = pts_ok[i1][0] - pts_ok[i0][0], pts_ok[i1][1] - pts_ok[i0][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        lx, lz = wx + nx * hw, wz + nz * hw
        rx, rz = wx - nx * hw, wz - nz * hw
        ly = sample_ground_y(sc.fsb, lx, lz)
        ry = sample_ground_y(sc.fsb, rx, rz)
        left.append((lx, ly, lz))
        right.append((rx, ry, rz))
    # Support posts (buried into bank) + twin stringers + individual transverse timber planks
    n_plank = 0
    for i in range(len(pts_ok) - 1):
        x0, z0, g0 = pts_ok[i]
        x1, z1, g1 = pts_ok[i + 1]
        lx0, ly0, lz0 = left[i]; rx0, ry0, rz0 = right[i]
        lx1, ly1, lz1 = left[i + 1]; rx1, ry1, rz1 = right[i + 1]
        dx_, dz_ = x1 - x0, z1 - z0
        seg_l = math.hypot(dx_, dz_)
        if seg_l < 0.4:
            continue
        yaw_s = math.atan2(dz_, dx_)
        y_deck0 = max(g0, ly0, ry0) + 0.16
        y_deck1 = max(g1, ly1, ry1) + 0.16
        ym = 0.5 * (y_deck0 + y_deck1)
        # Twin longitudinal timber stringer beams
        nx_, nz_ = -dz_ / seg_l, dx_ / seg_l
        for sgn_s in (-0.42 * width, 0.42 * width):
            sx_m = 0.5 * (x0 + x1) + nx_ * sgn_s
            sz_m = 0.5 * (z0 + z1) + nz_ * sgn_s
            add_oriented_bar(sc, sx_m, ym - 0.08, sz_m, yaw_s, seg_l + 0.16, 0.14, 0.18, "TimberFrameDarkDE")
        # Support posts down into bank at segment midpoint & sides (positive height clamp)
        for sgn_s in (-hw * 0.88, hw * 0.88):
            px_ = 0.5 * (x0 + x1) + nx_ * sgn_s
            pz_ = 0.5 * (z0 + z1) + nz_ * sgn_s
            gpost = sample_ground_y(sc.fsb, px_, pz_)
            p_top = ym - 0.10
            p_bot = min(gpost - 0.45, p_top - 0.55)
            add_oriented_bar(sc, px_, 0.5 * (p_bot + p_top), pz_, yaw_s, 0.13, 0.13, p_top - p_bot, "TimberFrameDarkDE")
        # 4 cambered timber deck planks per segment (transverse across width)
        n_sub = 4
        for pk in range(n_sub):
            t0 = pk / float(n_sub)
            t1 = (pk + 1) / float(n_sub) - 0.04
            tm = 0.5 * (t0 + t1)
            px_ = x0 + dx_ * tm
            pz_ = z0 + dz_ * tm
            py_ = y_deck0 + (y_deck1 - y_deck0) * tm
            pmat = "TimberFrameWarmDE" if ((n_plank + pk) % 2 == 0) else "OakSlatDE"
            add_oriented_bar(sc, px_, py_ + 0.02, pz_, yaw_s + math.pi * 0.5, width + 0.12, seg_l / n_sub - 0.03, 0.075, pmat)
        n_plank += n_sub
        # Low creek-side timber guardrail (on right/north-bank side) with posts & top rail
        for post_s in (0, 1):
            px_ = (rx0 if post_s == 0 else rx1)
            pz_ = (rz0 if post_s == 0 else rz1)
            py_ = (y_deck0 if post_s == 0 else y_deck1)
            add_oriented_bar(sc, px_, py_ + 0.46, pz_, yaw_s, 0.085, 0.085, 0.94, "TimberFrameDarkDE")
        rxm, rzm = 0.5 * (rx0 + rx1), 0.5 * (rz0 + rz1)
        add_oriented_bar(sc, rxm, ym + 0.88, rzm, yaw_s, seg_l + 0.08, 0.09, 0.085, "OakSlatDE")
        add_oriented_bar(sc, rxm, ym + 0.50, rzm, yaw_s, seg_l + 0.06, 0.045, 0.045, "GalvSteelDE")
    # Small rustic timber bench on boardwalk midpoint viewing spot
    mid_i = len(pts_ok) // 2
    bx_, bz_, bg_ = pts_ok[mid_i]
    ly_m = left[mid_i][1]
    ry_m = right[mid_i][1]
    by_ = max(bg_, ly_m, ry_m) + 0.24
    i0, i1 = max(0, mid_i - 1), min(len(pts_ok) - 1, mid_i + 1)
    b_yaw = math.atan2(pts_ok[i1][1] - pts_ok[i0][1], pts_ok[i1][0] - pts_ok[i0][0])
    add_oriented_bar(sc, bx_ + math.cos(b_yaw) * hw * 0.62, by_ + 0.44, bz_ + math.sin(b_yaw) * hw * 0.62,
                     b_yaw, 1.42, 0.36, 0.09, "TimberFrameWarmDE")
    for bo in (-0.50, 0.50):
        add_oriented_bar(sc, bx_ + math.cos(b_yaw) * hw * 0.62 + math.cos(b_yaw) * bo,
                         by_ + 0.22, bz_ + math.sin(b_yaw) * hw * 0.62 + math.sin(b_yaw) * bo,
                         b_yaw + math.pi * 0.5, 0.14, 0.32, 0.42, "StoneWeatheredDE")
    return n_plank


def add_wall_ivy(sc, wx, wz, yaw_deg=0.0, height=1.15, width=1.05, seed=1):
    """Organic alpha-MASK ivy cluster draped over a stone churchyard wall face."""
    gy = sample_ground_y(sc.fsb, wx, wz)
    rng = random.Random(int(seed))
    yaw = math.radians(yaw_deg)
    # Dark foliage core hugging wall face
    add_oriented_bar(sc, wx, gy + 1.05, wz, yaw, width * 0.55, 0.36, height * 0.65, "BotanicalLeafDarkDE")
    add_oriented_bar(sc, wx, gy + 1.12, wz, yaw, width * 0.38, 0.40, height * 0.44, "HillMeadowGreenDE")
    # Crossed alpha-MASK leaf cards cascading down over wall top
    for ci in range(2):
        ang = yaw + ci * (math.pi * 0.5) + rng.uniform(-0.2, 0.2)
        dx_, dz_ = math.cos(ang) * width * 0.55, math.sin(ang) * width * 0.55
        y_bot = gy + 0.42
        y_top = gy + 1.48 + rng.uniform(-0.12, 0.12)
        p0 = sc.to_local(wx - dx_, y_bot, wz - dz_)
        p1 = sc.to_local(wx + dx_, y_bot, wz + dz_)
        p2 = sc.to_local(wx + dx_ * 0.85, y_top, wz + dz_ * 0.85)
        p3 = sc.to_local(wx - dx_ * 0.85, y_top, wz - dz_ * 0.85)
        idxs = [sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
        sc.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        idxs2 = [sc.mesh.add_vert(*p) for p in (p1, p0, p3, p2)]
        sc.mesh.add_face(idxs2, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def add_church_noticeboard(sc, wx, wz, yaw_deg=0.0):
    """Small pitched-roof weathered sandstone & oak parish noticeboard."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.75):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    for so in (-0.62, 0.62):
        px, pz = wx + ux * so, wz + uz * so
        add_world_box(sc, px - 0.10, gy - 0.42, pz - 0.10, px + 0.10, gy + 2.18, pz + 0.10, "StoneWeatheredDE")
    add_world_box(sc, wx - 0.72, gy + 2.18, wz - 0.24, wx + 0.72, gy + 2.32, wz + 0.24, "TimberFrameDarkDE")
    add_oriented_bar(sc, wx, gy + 2.50, wz, yaw, 1.86, 0.62, 0.14, "roof_slate_de")
    add_oriented_bar(sc, wx, gy + 1.35, wz, yaw, 1.44, 0.12, 1.12, "TimberFrameWarmDE")
    add_oriented_bar(sc, wx + nx * 0.065, gy + 1.35, wz + nz * 0.065, yaw, 1.24, 0.06, 0.92, "WhiteFrameDE")
    try:
        nk = sc.mat_bank.make_shop_sign_tex("GOTTESDIENSTE / SO 10 UHR", bg_rgb=(242, 236, 222), fg_rgb=(44, 62, 48))
        add_oriented_bar(sc, wx + nx * 0.105, gy + 1.35, wz + nz * 0.105, yaw, 1.14, 0.04, 0.82, nk)
    except Exception:
        pass
    return True


def add_fence_planter(sc, wx, wz, yaw_deg=0.0, length=1.35, flower_mat="FlowerRedDE"):
    """Weathered timber fence-mounted/street-edge flower trough planter with iron brackets & blooms."""
    if _covers_asphalt(sc, wx, wz, pad=0.80):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    # Timber trough box on 2 iron/stone legs
    add_oriented_bar(sc, wx, gy + 0.58, wz, yaw, length, 0.44, 0.38, "TimberFrameDarkDE")
    add_oriented_bar(sc, wx, gy + 0.74, wz, yaw, length - 0.14, 0.36, 0.08, "SoilBedDE")
    for so in (-length * 0.34, length * 0.34):
        add_oriented_bar(sc, wx + ux * so, gy + 0.24, wz + uz * so, yaw, 0.10, 0.36, 0.52, "DarkMetalFrameDE")
    # Lush foliage + mixed blossoms along trough
    n_cl = 3
    for k in range(n_cl):
        t = (k - (n_cl - 1) * 0.5) / max(1.0, n_cl - 1)
        fx = wx + ux * (t * length * 0.60)
        fz = wz + uz * (t * length * 0.60)
        add_world_box(sc, fx - 0.20, gy + 0.72, fz - 0.20, fx + 0.20, gy + 0.98, fz + 0.20, "HillMeadowGreenDE")
        fmat = flower_mat if (k % 2 == 0) else ("FlowerPinkDE" if flower_mat == "FlowerRedDE" else "FlowerYellowDE")
        add_world_box(sc, fx - 0.16, gy + 0.90, fz - 0.16, fx + 0.16, gy + 1.12, fz + 0.16, fmat)
    return True


def add_stone_trough_and_bench(sc, wx, wz, yaw_deg=0.0):
    """Carved sandstone village drinking trough with brass spout + timber/stone village bench beside it."""
    if _covers_asphalt(sc, wx, wz, pad=0.95):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    # Carved sandstone trough basin + hollow dark wet water inset + brass spout post
    add_oriented_bar(sc, wx, gy + 0.28, wz, yaw, 1.75, 0.76, 0.72, "StoneWeatheredDE")
    add_oriented_bar(sc, wx, gy + 0.56, wz, yaw, 1.56, 0.58, 0.10, "SandstoneDarkDE")
    add_oriented_bar(sc, wx, gy + 0.60, wz, yaw, 1.38, 0.44, 0.06, "PondWaterDE")
    add_oriented_bar(sc, wx - ux * 0.88, gy + 0.82, wz - uz * 0.88, yaw, 0.24, 0.24, 1.55, "StoneWeatheredDE")
    add_oriented_bar(sc, wx - ux * 0.72, gy + 1.24, wz - uz * 0.72, yaw, 0.42, 0.09, 0.09, "BrassDoorDE")
    add_oriented_bar(sc, wx - ux * 0.56, gy + 1.05, wz - uz * 0.56, yaw, 0.05, 0.05, 0.42, "WaterGrunnelbachDE")
    # Timber & stone bench 1.25 m alongside
    bx_ = wx + nx * 1.26 + ux * 0.15
    bz_ = wz + nz * 1.26 + uz * 0.15
    add_oriented_bar(sc, bx_, gy + 0.47, bz_, yaw, 1.62, 0.44, 0.10, "TimberFrameWarmDE")
    for bo in (-0.58, 0.58):
        add_oriented_bar(sc, bx_ + ux * bo, gy + 0.22, bz_ + uz * bo, yaw + math.pi * 0.5, 0.28, 0.42, 0.48, "StoneWeatheredDE")
    return True


def add_hanging_shop_sign(sc, bld, text, bg_rgb=(64, 42, 24), fg_rgb=(246, 228, 192)):
    """Projecting wrought-iron bracket + vertical hanging timber shop sign perpendicular to main facade."""
    n_edges = len(bld.footprint)
    if n_edges < 1:
        return False
    edge_lens = sorted([(i, bld.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
    fr = bld.faces[str(edge_lens[0][0])]
    L = fr["L"]
    u_s = min(L - 1.2, max(1.2, L * 0.72))
    wy_s = bld.plinth_top_y + 2.85
    bx = fr["p0"][0] + fr["ux"] * u_s + fr["nx"] * 0.48
    bz = fr["p0"][1] + fr["uz"] * u_s + fr["nz"] * 0.48
    yaw_n = math.atan2(fr["nz"], fr["nx"])
    yaw_t = math.atan2(fr["uz"], fr["ux"])
    try:
        # Iron bracket arm + scroll brace
        add_oriented_bar(sc, bx, wy_s + 0.42, bz, yaw_n, 1.02, 0.07, 0.07, "DarkMetalFrameDE")
        add_wire_segment(sc, fr["p0"][0] + fr["ux"] * u_s + fr["nx"] * 0.06, wy_s + 0.80,
                         fr["p0"][1] + fr["uz"] * u_s + fr["nz"] * 0.06,
                         bx, wy_s + 0.44, bz, "DarkMetalFrameDE", thick=0.026)
        # Vertical hanging wood-framed signboard perpendicular to facade
        add_oriented_bar(sc, bx, wy_s - 0.02, bz, yaw_t, 0.58, 0.09, 0.68, "TimberFrameDarkDE")
        sk = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
        add_oriented_bar(sc, bx, wy_s - 0.02, bz, yaw_t, 0.48, 0.12, 0.58, sk)
        return True
    except Exception:
        return False


def add_route_map_panel(sc, wx, wz, yaw_deg=0.0, title="NVV LINIENNETZ", subtitle="UNTERNEHMENSPARK"):
    """Glazed bus-stop route-network & timetable display panel on twin steel posts."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.75):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    for so in (-0.56, 0.56):
        px, pz = wx + ux * so, wz + uz * so
        add_world_box(sc, px - 0.06, gy - 0.38, pz - 0.06, px + 0.06, gy + 2.15, pz + 0.06, "GalvSteelDE")
    # Glazed case + blue KVG/NVV header strip + route map face
    add_oriented_bar(sc, wx, gy + 1.42, wz, yaw, 1.22, 0.11, 1.22, "DarkMetalFrameDE")
    add_oriented_bar(sc, wx + nx * 0.06, gy + 1.42, wz + nz * 0.06, yaw, 1.10, 0.04, 1.10, "KVGBlueDE")
    try:
        rk = sc.mat_bank.make_shop_sign_tex(title, bg_rgb=(242, 240, 230), fg_rgb=(22, 52, 104))
        add_oriented_bar(sc, wx + nx * 0.09, gy + 1.36, wz + nz * 0.09, yaw, 1.00, 0.04, 0.92, rk)
        sk = sc.mat_bank.make_shop_sign_tex(subtitle, bg_rgb=(18, 84, 158), fg_rgb=(250, 248, 244))
        add_oriented_bar(sc, wx + nx * 0.11, gy + 1.94, wz + nz * 0.11, yaw, 1.06, 0.03, 0.22, sk)
    except Exception:
        pass
    return True


def add_patio_planter(sc, wx, wz, yaw_deg=0.0, length=1.65, width=1.10, box_mat="ConcreteLightDE", flower_mat="FlowerRedDE"):
    """Roadside ornamental concrete/timber planter box with layered shrub & blooms."""
    if _covers_asphalt(sc, wx, wz, pad=1.0):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    add_oriented_bar(sc, wx, gy + 0.24, wz, yaw, length, width, 0.62, box_mat)
    add_oriented_bar(sc, wx, gy + 0.54, wz, yaw, length - 0.18, width - 0.18, 0.08, "SoilBedDE")
    for so in (-length * 0.26, length * 0.26):
        fx = wx + ux * so
        fz = wz + uz * so
        add_world_box(sc, fx - 0.30, gy + 0.52, fz - 0.30, fx + 0.30, gy + 0.96, fz + 0.30, "HillMeadowGreenDE")
        add_world_box(sc, fx - 0.23, gy + 0.88, fz - 0.23, fx + 0.23, gy + 1.16, fz + 0.23, flower_mat)
    return True


def add_boardwalk_plaque(sc, wx, wz, yaw_deg=0.0, title="GRUNNELBACH", subtitle="AUEN- & RIFFBIOTOP"):
    """Slanted timber lectern nature-info plaque beside the Grunnelbach east boardwalk."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.80):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    for so in (-0.46, 0.46):
        px, pz = wx + ux * so, wz + uz * so
        add_world_box(sc, px - 0.075, gy - 0.42, pz - 0.075, px + 0.075, gy + 1.02, pz + 0.075, "TimberFrameDarkDE")
    add_oriented_bar(sc, wx, gy + 1.02, wz, yaw, 1.16, 0.36, 0.10, "roof_slate_de")
    add_oriented_bar(sc, wx, gy + 1.12, wz, yaw, 1.06, 0.56, 0.14, "TimberFrameWarmDE")
    try:
        pk = sc.mat_bank.make_shop_sign_tex(title, bg_rgb=(34, 68, 42), fg_rgb=(246, 242, 224))
        add_oriented_bar(sc, wx, gy + 1.20, wz, yaw, 0.92, 0.42, 0.06, pk)
        sk = sc.mat_bank.make_shop_sign_tex(subtitle, bg_rgb=(24, 46, 68), fg_rgb=(246, 244, 236))
        add_oriented_bar(sc, wx + nx * 0.02, gy + 0.94, wz + nz * 0.02, yaw, 0.94, 0.06, 0.14, sk)
    except Exception:
        pass
    return True


def add_votive_candle_stand(sc, wx, wz, yaw_deg=0.0):
    """Carved sandstone votive candle stand + wrought-iron candle rack inside churchyard gate."""
    if _covers_asphalt(sc, wx, wz, pad=0.65):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    # Stepped carved sandstone pedestal & beveled sand tray
    add_oriented_bar(sc, wx, gy + 0.10, wz, yaw, 1.02, 0.68, 0.44, "StoneWeatheredDE")
    add_oriented_bar(sc, wx, gy + 0.44, wz, yaw, 0.88, 0.58, 0.28, "SandstoneDarkDE")
    add_oriented_bar(sc, wx, gy + 0.62, wz, yaw, 1.06, 0.72, 0.10, "SandstoneBuffDE")
    add_oriented_bar(sc, wx, gy + 0.68, wz, yaw, 0.88, 0.54, 0.05, "SandstoneDarkDE")
    # Wrought-iron arched votive rack on rear edge + 5 glowing amber candle cups
    rbx = wx - ux * 0.26
    rbz = wz - uz * 0.26
    add_oriented_bar(sc, rbx, gy + 0.96, rbz, yaw + math.pi * 0.5, 0.06, 0.06, 0.62, "DarkMetalFrameDE")
    add_oriented_bar(sc, rbx + nx * 0.14, gy + 1.24, rbz + nz * 0.14, yaw, 0.84, 0.06, 0.06, "DarkMetalFrameDE")
    for ci, (cu, cy) in enumerate(((-0.30, 0.82), (-0.15, 0.96), (0.0, 0.86), (0.15, 1.02), (0.30, 0.88))):
        vpx = wx + ux * cu + nx * 0.06
        vpz = wz + uz * cu + nz * 0.06
        add_world_cyl(sc, vpx, vpz, gy + cy - 0.10, gy + cy + 0.02, 0.036, "WhiteFrameDE", segs=6, cap_top=True)
        add_world_cyl(sc, vpx, vpz, gy + cy + 0.02, gy + cy + 0.14, 0.028, "LanternAmberDE", segs=6, cap_top=True)
    return True


def add_church_hymn_rack(sc, wx, wz, yaw_deg=0.0):
    """Small slanted sandstone-and-oak outdoor rack for parish flyers & church hymnals."""
    if _covers_asphalt(sc, wx, wz, pad=0.65):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    for so in (-0.52, 0.52):
        px = wx + math.cos(yaw) * so
        pz = wz + math.sin(yaw) * so
        add_world_box(sc, px - 0.09, gy - 0.38, pz - 0.09, px + 0.09, gy + 0.86, pz + 0.09, "StoneWeatheredDE")
    add_oriented_bar(sc, wx, gy + 0.90, wz, yaw, 1.24, 0.42, 0.34, "TimberFrameDarkDE")
    add_oriented_bar(sc, wx, gy + 1.09, wz, yaw, 1.34, 0.52, 0.08, "roof_slate_de")
    add_oriented_bar(sc, wx, gy + 0.93, wz, yaw, 1.06, 0.46, 0.16, "OakSlatDE")
    return True


def add_wall_lantern_sconce(sc, bld, u_frac=0.20):
    """Warm wrought-iron wall-mounted lantern sconce beside Fachwerk house entrance."""
    n_edges = len(bld.footprint)
    if n_edges < 1:
        return False
    edge_lens = sorted([(i, bld.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
    fr = bld.faces[str(edge_lens[0][0])]
    L = fr["L"]
    u_s = min(L - 0.9, max(0.9, L * u_frac))
    y_s = bld.plinth_top_y + 2.55
    bx = fr["p0"][0] + fr["ux"] * u_s + fr["nx"] * 0.36
    bz = fr["p0"][1] + fr["uz"] * u_s + fr["nz"] * 0.36
    yaw_f = math.atan2(fr["uz"], fr["ux"])
    # Iron bracket arm + scroll + brass collar + amber lantern + copper pagoda cap
    add_oriented_bar(sc, bx, y_s + 0.30, bz, math.atan2(fr["nz"], fr["nx"]), 0.62, 0.055, 0.055, "DarkMetalFrameDE")
    add_oriented_bar(sc, bx, y_s + 0.10, bz, yaw_f, 0.24, 0.24, 0.34, "LanternAmberDE")
    add_oriented_bar(sc, bx, y_s + 0.30, bz, yaw_f, 0.28, 0.28, 0.07, "DarkMetalFrameDE")
    add_oriented_bar(sc, bx, y_s + 0.38, bz, yaw_f, 0.18, 0.18, 0.11, "CopperPatinaDE")
    add_oriented_bar(sc, bx, y_s - 0.09, bz, yaw_f, 0.25, 0.25, 0.06, "BrassDoorDE")
    return True


def add_cartwheel_woodcraft(sc, wx, wz, yaw_deg=0.0):
    """Rustic wagon wheel on stand + chopping block stump + split firewood + axe near Schreinerei/Wagnerei."""
    if _covers_asphalt(sc, wx, wz, pad=0.85):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    # Timber stand + large wagon wheel (rim tire, inner wood rim, hub)
    wcx = wx - ux * 0.45
    wcz = wz - uz * 0.45
    for sx in (-0.42, 0.42):
        px = wcx + math.cos(yaw + math.pi * 0.5) * sx
        pz = wcz + math.sin(yaw + math.pi * 0.5) * sx
        add_oriented_bar(sc, px, gy + 0.42, pz, yaw, 0.12, 0.12, 0.98, "TimberFrameDarkDE")
    add_world_cyl(sc, wcx, wcz, gy + 0.06, gy + 0.62, 0.72, "CarTireDE", segs=12, cap_top=True)
    add_world_cyl(sc, wcx, wcz, gy + 0.16, gy + 0.90, 0.56, "TimberFrameWarmDE", segs=12, cap_top=True)
    add_world_cyl(sc, wcx, wcz, gy + 0.10, gy + 0.96, 0.20, "DarkMetalFrameDE", segs=8, cap_top=True)
    # Chopping block stump + split firewood pile + axe
    scx = wx + ux * 0.65
    scz = wz + uz * 0.65
    add_world_cyl(sc, scx, scz, gy - 0.20, gy + 0.52, 0.34, "TimberFrameWarmDE", segs=10, cap_top=True)
    add_world_cyl(sc, scx, scz, gy + 0.48, gy + 0.56, 0.29, "OakSlatDE", segs=10, cap_top=True)
    # Resting axe head + handle on block
    add_wire_segment(sc, scx - 0.18, gy + 0.58, scz - 0.05, scx + 0.32, gy + 0.84, scz + 0.15, "TimberFrameDarkDE", thick=0.045)
    add_oriented_bar(sc, scx - 0.16, gy + 0.58, scz - 0.04, yaw + 0.45, 0.24, 0.06, 0.16, "GalvSteelDE")
    # Split firewood logs beside stump
    add_oriented_bar(sc, scx + nx * 0.58, gy + 0.18, scz + nz * 0.58, yaw, 0.76, 0.44, 0.44, "TimberFrameWarmDE")
    add_oriented_bar(sc, scx + nx * 0.58, gy + 0.46, scz + nz * 0.58, yaw, 0.70, 0.38, 0.14, "OakSlatDE")
    return True


def add_bike_shelter(sc, cx, cz, yaw_deg=0.0, length=4.20, depth=2.15, n_bikes=4):
    """Covered steel/timber bicycle shelter with 4 hoop racks & parked bicycles."""
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    hw, hd = length * 0.5, depth * 0.5
    corners = [(cx + sx * ux * hw + sy * nx * hd, cz + sx * uz * hw + sy * nz * hd)
               for sx in (-1, 1) for sy in (-1, 1)]
    if any(_covers_asphalt(sc, px, pz, pad=0.55) for px, pz in corners):
        return False
    gy = sample_ground_y(sc.fsb, cx, cz)
    roof_h = 2.42
    # 4 galvanized steel columns on concrete plinths + roof beams
    for sx in (-1, 1):
        for sy in (-1, 1):
            px = cx + sx * ux * (hw - 0.16) + sy * nx * (hd - 0.16)
            pz = cz + sx * uz * (hw - 0.16) + sy * nz * (hd - 0.16)
            pg = sample_ground_y(sc.fsb, px, pz)
            add_world_box(sc, px - 0.16, pg - 0.36, pz - 0.16, px + 0.16, pg + 0.18, pz + 0.16, "ConcreteCulvertDE")
            add_oriented_bar(sc, px, pg + roof_h * 0.5, pz, yaw, 0.11, 0.11, roof_h + 0.28, "GalvSteelDE")
    for sy in (-1, 1):
        add_oriented_bar(sc, cx + sy * nx * (hd - 0.14), cz + sy * nz * (hd - 0.14),
                         gy + roof_h + 0.04, yaw, length + 0.18, 0.09, 0.13, "DarkMetalFrameDE")
    # Mono-pitch corrugated roof deck + translucent polycarbonate front strip
    add_oriented_bar(sc, cx, gy + roof_h + 0.16, cz, yaw, length + 0.40, depth + 0.34, 0.08, "roof_metal_de")
    add_oriented_bar(sc, cx + nx * (hd + 0.20), gy + roof_h + 0.06, cz + nz * (hd + 0.20),
                     yaw, length + 0.40, 0.42, 0.05, "THA7WindowAtlasDE")
    # 4 hoop racks + 4 parked bicycles inside shelter
    b_cols = ("BikeFrameBlueDE", "FeuerwehrRedDE", "CatenaryMastGreenDE", "BikeFrameBlueDE")
    for bi in range(n_bikes):
        t = (bi + 0.5) / float(n_bikes) - 0.5
        bx = cx + ux * (t * length * 0.78)
        bz = cz + uz * (t * length * 0.78)
        bgy = sample_ground_y(sc.fsb, bx, bz)
        # Hoop rack oriented perpendicular
        add_oriented_bar(sc, bx, bgy + 0.38, bz, yaw + math.pi * 0.5, 0.72, 0.06, 0.76, "GalvSteelDE")
        # Bicycle silhouette beside hoop
        ox_b = nx * 0.28
        oz_b = nz * 0.28
        for wo in (-0.52, 0.52):
            wpx = bx + ux * wo + ox_b
            wpz = bz + uz * wo + oz_b
            add_world_cyl(sc, wpx, wpz, bgy + 0.02, bgy + 0.60, 0.29, "CarTireDE", segs=8, cap_top=True)
            add_world_cyl(sc, wpx, wpz, bgy + 0.10, bgy + 0.50, 0.19, "CarRimDE", segs=6, cap_top=True)
        fmat = b_cols[bi % len(b_cols)]
        add_wire_segment(sc, bx - ux * 0.52 + ox_b, bgy + 0.30, bz - uz * 0.52 + oz_b,
                         bx - ux * 0.04 + ox_b, bgy + 0.62, bz - uz * 0.04 + oz_b, fmat, thick=0.024)
        add_wire_segment(sc, bx - ux * 0.04 + ox_b, bgy + 0.62, bz - uz * 0.04 + oz_b,
                         bx + ux * 0.42 + ox_b, bgy + 0.60, bz + uz * 0.42 + oz_b, fmat, thick=0.024)
        add_wire_segment(sc, bx + ux * 0.42 + ox_b, bgy + 0.60, bz + uz * 0.42 + oz_b,
                         bx + ux * 0.10 + ox_b, bgy + 0.30, bz + uz * 0.10 + oz_b, fmat, thick=0.024)
        add_wire_segment(sc, bx + ux * 0.42 + ox_b, bgy + 0.62, bz + uz * 0.42 + oz_b,
                         bx + ux * 0.40 + ox_b, bgy + 0.90, bz + uz * 0.40 + oz_b, "DarkMetalFrameDE", thick=0.022)
        add_oriented_bar(sc, bx - ux * 0.18 + ox_b, bgy + 0.84, bz - uz * 0.18 + oz_b, yaw, 0.24, 0.11, 0.055, "CarTireDE")
    return True


def add_rm_loading_hatch(sc, cx, cz, yaw_deg=0.0, length=5.2, depth=2.6):
    """Painted yellow RM_ dock loading-zone diagonal floor hatch lines strictly off GM_ASPHALT."""
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    hw, hd = length * 0.5, depth * 0.5
    corners = [(cx + sx * ux * hw + sy * nx * hd, cz + sx * uz * hw + sy * nz * hd)
               for sx in (-1, 1) for sy in (-1, 1)]
    if any(_covers_asphalt(sc, px, pz, pad=0.75) for px, pz in corners + [(cx, cz)]):
        return False
    gy = sample_ground_y(sc.fsb, cx, cz)
    y_str = gy + 0.022
    def yquad(p0, p1, p2, p3):
        lpts = [sc.to_local(px_, y_str, pz_) for px_, pz_ in (p0, p1, p2, p3)]
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        e1x, e1y = lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1]
        e2x, e2y = lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1]
        if e1x * e2y - e1y * e2x < 0.0:
            lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        idxs = [sc.mesh.add_vert(*p) for p in lpts]
        sc.mesh.add_face(idxs, "RM_HatchYellowDE", uvs=list(uvs), smooth=False)
    def wpt(u, v):
        return (cx + ux * u + nx * v, cz + uz * u + nz * v)
    # Outer yellow loading-zone border
    bw = 0.13
    for (u0, v0, u1, v1) in (
        (-hw, -hd, hw, -hd + bw), (-hw, hd - bw, hw, hd),
        (-hw, -hd, -hw + bw, hd), (hw - bw, -hd, hw, hd),
    ):
        yquad(wpt(u0, v0), wpt(u1, v0), wpt(u1, v1), wpt(u0, v1))
    # Diagonal yellow hatch stripes across loading bay interior
    n_h = 7
    for hi in range(n_h):
        u0 = -hw + 0.55 + hi * ((length - 1.1) / n_h)
        yquad(wpt(u0, -hd + 0.24), wpt(u0 + 0.16, -hd + 0.24), wpt(u0 - 0.55, hd - 0.24), wpt(u0 - 0.71, hd - 0.24))
    return True


def add_trail_marker_post(sc, wx, wz, yaw_deg=0.0, arrow_dir=1.0):
    """Weathered oak hiking/trail marker post with bright yellow directional arrow blade & slate cap."""
    if _covers_asphalt(sc, wx, wz, pad=0.70):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    add_world_box(sc, wx - 0.085, gy - 0.45, wz - 0.085, wx + 0.085, gy + 1.85, wz + 0.085, "TimberFrameDarkDE")
    add_oriented_bar(sc, wx, gy + 1.89, wz, yaw, 0.26, 0.26, 0.08, "roof_slate_de")
    # Bright yellow directional arrow blade pointing along trail
    ax_ = wx + ux * 0.28 * arrow_dir
    az_ = wz + uz * 0.28 * arrow_dir
    add_oriented_bar(sc, ax_, gy + 1.54, az_, yaw, 0.72, 0.055, 0.20, "DarkMetalFrameDE")
    add_oriented_bar(sc, ax_, gy + 1.54, az_ + 0.01, yaw, 0.64, 0.065, 0.14, "SafetyYellowDE")
    # Triangular arrowhead tip
    tip_x = wx + ux * 0.72 * arrow_dir
    tip_z = wz + uz * 0.72 * arrow_dir
    add_oriented_bar(sc, tip_x, gy + 1.54, tip_z, yaw, 0.24, 0.05, 0.24, "SafetyYellowDE")
    return True


def add_birdhouse_pole(sc, wx, wz, yaw_deg=0.0):
    """Tall bank pole with mounted pitched-roof wooden birdhouse/bat-box + climbing vine."""
    if _covers_asphalt(sc, wx, wz, pad=0.85):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    # Tall weathered timber pole + crossarm
    add_world_box(sc, wx - 0.075, gy - 0.55, wz - 0.075, wx + 0.075, gy + 4.10, wz + 0.075, "TimberFrameDarkDE")
    add_oriented_bar(sc, wx, gy + 3.82, wz, yaw, 0.86, 0.07, 0.075, "TimberFrameDarkDE")
    # Wooden birdhouse / owl box on right side with pitched slate roof & entrance hole
    hx = wx + ux * 0.36
    hz = wz + uz * 0.36
    add_oriented_bar(sc, hx, gy + 3.68, hz, yaw, 0.44, 0.42, 0.50, "TimberFrameWarmDE")
    add_oriented_bar(sc, hx, gy + 3.98, hz, yaw, 0.58, 0.52, 0.09, "roof_slate_de")
    add_oriented_bar(sc, hx, gy + 4.05, hz, yaw, 0.42, 0.36, 0.08, "roof_slate_de")
    add_oriented_bar(sc, hx + nx * 0.215, gy + 3.74, hz + nz * 0.215, yaw, 0.16, 0.04, 0.16, "plinth_dark_de")
    add_oriented_bar(sc, hx + nx * 0.26, gy + 3.58, hz + nz * 0.26, yaw, 0.06, 0.14, 0.055, "OakSlatDE")
    # Bat-box mounted on left arm
    bx = wx - ux * 0.34
    bz = wz - uz * 0.34
    add_oriented_bar(sc, bx, gy + 3.60, bz, yaw, 0.34, 0.18, 0.42, "TimberFrameDarkDE")
    add_oriented_bar(sc, bx, gy + 3.42, bz, yaw, 0.20, 0.16, 0.06, "plinth_dark_de")
    # Climbing ivy/vine at pole base
    add_world_box(sc, wx - 0.18, gy - 0.25, wz - 0.18, wx + 0.18, gy + 1.35, wz + 0.18, "BotanicalLeafDarkDE")
    add_world_box(sc, wx - 0.14, gy + 0.40, wz - 0.14, wx + 0.14, gy + 1.15, wz + 0.14, "HillMeadowGreenDE")
    return True


# ---------------------------------------------------------------------------
# Cycle 11 helpers: carved lintel tablets, commercial window boxes, door
# flower wreaths, wooden village fingerposts, potted ivy, ridge vents/snow guards
# ---------------------------------------------------------------------------
def add_carved_lintel_tablet(sc, bld, text, bg_rgb=(86, 72, 54), fg_rgb=(242, 228, 192)):
    """Carved sandstone entrance lintel tablet with text over street-facing facade."""
    n_edges = len(bld.footprint)
    if n_edges < 1:
        return False
    edge_lens = sorted([(i, bld.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
    fr = bld.faces[str(edge_lens[0][0])]
    L = fr["L"]
    if L < 4.8:
        return False
    u_m = L * 0.5
    wy_l = bld.plinth_top_y + min(3.35, 2.95)
    wx_l = fr["p0"][0] + fr["ux"] * u_m + fr["nx"] * 0.12
    wz_l = fr["p0"][1] + fr["uz"] * u_m + fr["nz"] * 0.12
    yaw_f = math.atan2(fr["uz"], fr["ux"])
    try:
        add_oriented_bar(sc, wx_l, wy_l, wz_l, yaw_f, 2.35, 0.16, 0.52, "SandstoneDarkDE")
        add_oriented_bar(sc, wx_l + fr["nx"] * 0.05, wy_l, wz_l + fr["nz"] * 0.05, yaw_f, 2.14, 0.10, 0.38, "SandstoneBuffDE")
        tk = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
        add_oriented_bar(sc, wx_l + fr["nx"] * 0.11, wy_l, wz_l + fr["nz"] * 0.11, yaw_f, 2.00, 0.04, 0.28, tk)
        return True
    except Exception:
        return False


def add_commercial_window_box(sc, bld, floor_idx=1, bay_frac=0.5, flower_mat="FlowerRedDE"):
    """Mounted timber window flower box with layered foliage & bright bloom tufts on residential/commercial upper sill."""
    n_edges = len(bld.footprint)
    if n_edges < 1 or floor_idx >= bld.floors:
        return False
    edge_lens = sorted([(i, bld.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
    fr = bld.faces[str(edge_lens[0][0])]
    L = fr["L"]
    if L < 4.8:
        return False
    u_c = max(1.2, min(L - 1.2, L * bay_frac))
    wy_b = bld.plinth_top_y + floor_idx * bld.floor_h + 0.74
    wx_b = fr["p0"][0] + fr["ux"] * u_c + fr["nx"] * 0.22
    wz_b = fr["p0"][1] + fr["uz"] * u_c + fr["nz"] * 0.22
    yaw_f = math.atan2(fr["uz"], fr["ux"])
    add_oriented_bar(sc, wx_b, wy_b, wz_b, yaw_f, 1.28, 0.26, 0.20, "TimberFrameDarkDE")
    add_oriented_bar(sc, wx_b, wy_b + 0.12, wz_b, yaw_f, 1.16, 0.22, 0.12, "HillMeadowGreenDE")
    add_oriented_bar(sc, wx_b, wy_b + 0.22, wz_b, yaw_f, 1.08, 0.20, 0.12, flower_mat)
    return True


def add_door_flower_wreath(sc, bld, u_frac=0.5):
    """Handmade green foliage & red-ribbon flower wreath hung on Fachwerk/Friedhof house door."""
    n_edges = len(bld.footprint)
    if n_edges < 1:
        return False
    edge_lens = sorted([(i, bld.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
    fr = bld.faces[str(edge_lens[1][0])] if len(edge_lens) > 1 else bld.faces[str(edge_lens[0][0])]
    L = fr["L"]
    u_d = max(0.9, min(L - 0.9, L * 0.5))
    wy_w = bld.plinth_top_y + 1.46
    wx_w = fr["p0"][0] + fr["ux"] * u_d + fr["nx"] * 0.21
    wz_w = fr["p0"][1] + fr["uz"] * u_d + fr["nz"] * 0.21
    yaw_f = math.atan2(fr["uz"], fr["ux"])
    # 8-segment octagonal green ring + top red ribbon bow & flower accents
    for k in range(8):
        ang = k * (math.pi * 0.25)
        ca, sa = math.cos(ang), math.sin(ang)
        cx_r = wx_w + ca * 0.19
        cz_r = wz_w + sa * 0.19
        add_oriented_bar(sc, cx_r, wy_w + sa * 0.0, cz_r, yaw_f + ang, 0.20, 0.075, 0.075, "HillMeadowGreenDE")
    # Vertical & horizontal accents on octagon face (facing out)
    for ang_k in (0.0, math.pi * 0.5, math.pi * 0.25, math.pi * 0.75):
        ca, sa = math.cos(ang_k), math.sin(ang_k)
        add_wire_segment(sc, wx_w + ca * 0.20, wy_w + sa * 0.20, wz_w + 0.02 * fr["nx"],
                         wx_w - ca * 0.20, wy_w - sa * 0.20, wz_w + 0.02 * fr["nz"], "HillMeadowGreenDE", thick=0.06)
    add_oriented_bar(sc, wx_w, wy_w - 0.20, wz_w, yaw_f, 0.18, 0.08, 0.18, "FlowerRedDE")
    add_oriented_bar(sc, wx_w + fr["nx"] * 0.03, wy_w - 0.20, wz_w + fr["nz"] * 0.03, yaw_f, 0.11, 0.06, 0.10, "FlowerPinkDE")
    return True


def add_wooden_fingerpost(sc, wx, wz, yaw_deg=0.0, labels=("ZUR KIRCHE", "ZUM FRIEDHOF")):
    """Traditional German timber directional fingerpost with 2 painted routed wooden arrow blades."""
    if _covers_asphalt(sc, wx, wz, pad=0.75):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    # Chamfered dark-oak post + carved finial cap
    add_world_box(sc, wx - 0.095, gy - 0.50, wz - 0.095, wx + 0.095, gy + 2.74, wz + 0.095, "TimberFrameDarkDE")
    add_oriented_bar(sc, wx, gy + 2.82, wz, yaw, 0.22, 0.22, 0.16, "TimberFrameWarmDE")
    # 2 pointing arrow blades at staggered heights & yaws
    blades = [
        (labels[0], 2.34, yaw + math.radians(-28.0), (44, 30, 18)),
        (labels[1], 1.92, yaw + math.radians(142.0), (34, 52, 34)),
    ]
    for txt, by_off, b_yaw, bg in blades:
        bx = wx + math.cos(b_yaw) * 0.42
        bz = wz + math.sin(b_yaw) * 0.42
        add_oriented_bar(sc, bx, gy + by_off, bz, b_yaw, 0.86, 0.08, 0.24, "TimberFrameWarmDE")
        try:
            tk = sc.mat_bank.make_shop_sign_tex(txt, bg_rgb=bg, fg_rgb=(248, 236, 204))
            add_oriented_bar(sc, bx, gy + by_off, bz + 0.045, b_yaw, 0.76, 0.03, 0.18, tk)
            add_oriented_bar(sc, bx, gy + by_off, bz - 0.045, b_yaw + math.pi, 0.76, 0.03, 0.18, tk)
        except Exception:
            pass
    return True


def add_ivy_wall_planter(sc, wx, wz, yaw_deg=0.0, flower_mat="FlowerRedDE"):
    """Rectangular timber/stone courtyard wall planter overflowing with trailing ivy & blossoms."""
    if _covers_asphalt(sc, wx, wz, pad=0.75):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    add_oriented_bar(sc, wx, gy + 0.26, wz, yaw, 1.12, 0.46, 0.52, "StoneWeatheredDE")
    add_oriented_bar(sc, wx, gy + 0.54, wz, yaw, 0.96, 0.34, 0.08, "SoilBedDE")
    add_oriented_bar(sc, wx, gy + 0.78, wz, yaw, 0.94, 0.32, 0.36, "HillMeadowGreenDE")
    add_oriented_bar(sc, wx, gy + 0.96, wz, yaw, 0.80, 0.28, 0.14, flower_mat)
    # Trailing ivy leaf cards draping over planter rim
    for ci in range(2):
        ang = yaw + ci * (math.pi * 0.5) + 0.2
        dx_, dz_ = math.cos(ang) * 0.44, math.sin(ang) * 0.44
        lpts = [sc.to_local(wx - dx_, gy + 0.34, wz - dz_),
                sc.to_local(wx + dx_, gy + 0.34, wz + dz_),
                sc.to_local(wx + dx_ * 0.85, gy + 1.02, wz + dz_ * 0.85),
                sc.to_local(wx - dx_ * 0.85, gy + 1.02, wz - dz_ * 0.85)]
        idxs = [sc.mesh.add_vert(*p) for p in lpts]
        sc.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        idxs2 = [sc.mesh.add_vert(*p) for p in (lpts[1], lpts[0], lpts[3], lpts[2])]
        sc.mesh.add_face(idxs2, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    return True


def add_ridge_vents_and_snow_guards(scene, bld, seed=1, main_edge=0):
    """Cycle 11 rooftop micro-detail: brass/galv ridge vents + horizontal snow-guard bars on pitched roofs."""
    fr = bld.faces[str(main_edge)]
    yaw_f = math.atan2(fr["uz"], fr["ux"])
    L = fr["L"]
    if L < 5.0:
        return 0
    cx, cz = _bld_center(bld)
    # Actual roof ridge height at center
    mid_x = fr["p0"][0] + fr["ux"] * L * 0.5
    mid_z = fr["p0"][1] + fr["uz"] * L * 0.5
    half_d = max(1.6, abs((cx - mid_x) * fr["nx"] + (cz - mid_z) * fr["nz"]))
    ridge_y = bld.eave_y + bld.roof_h + 0.04
    n_equiv = max(2, min(4, int(round(L / 3.8))))
    for k in range(n_equiv):
        tk = (k + 0.5) / n_equiv - 0.5
        vx = cx + fr["ux"] * tk * min(L * 0.65, 7.5)
        vz = cz + fr["uz"] * tk * min(L * 0.65, 7.5)
        add_oriented_bar(scene, vx, ridge_y + 0.14, vz, yaw_f, 0.46, 0.22, 0.12, "GalvSteelDE")
    # 2 horizontal galvanized snow-guard rails resting flush on mid-slope of main street-facing roof pitch
    frac_slope = max(0.06, min(0.72, 1.25 / half_d))
    slope_y = bld.eave_y + bld.roof_h * frac_slope + 0.04
    # Place at exact slope distance 1.25 m inward from eave along face normal
    for si_p in (-0.16, 0.16):
        sx = cx + fr["ux"] * (si_p * min(L * 0.65, 7.5)) + fr["nx"] * 1.25
        sz = cz + fr["uz"] * (si_p * min(L * 0.65, 7.5)) + fr["nz"] * 1.25
        add_oriented_bar(scene, sx, slope_y, sz, yaw_f, min(L * 0.48, 4.4), 0.055, 0.065, "GalvSteelDE")
    return 1


def add_tree_pit_grate(sc, wx, wz, size=1.45):
    """Recessed dark mulch tree-pit surrounded by 4-sided cast-iron slotted tree grate frame."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.85):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    half = size * 0.5
    # Dark soil/mulch square slightly recessed
    add_world_box(sc, wx - half, gy - 0.14, wz - half, wx + half, gy + 0.045, wz + half, "SoilBedDE")
    # Outer & inner cast-iron slotted grate rails (4 sides + 2 cross ribs)
    for sx in (-half, half):
        add_oriented_bar(sc, wx + sx, gy + 0.055, wz, math.pi * 0.5, 0.14, size + 0.18, 0.06, "DarkMetalFrameDE")
    for sz in (-half, half):
        add_oriented_bar(sc, wx, gy + 0.055, wz + sz, 0.0, size + 0.18, 0.14, 0.06, "DarkMetalFrameDE")
    add_oriented_bar(sc, wx, gy + 0.055, wz, 0.0, size - 0.18, 0.05, 0.045, "DarkMetalFrameDE")
    add_oriented_bar(sc, wx, gy + 0.055, wz, math.pi * 0.5, size - 0.18, 0.05, 0.045, "DarkMetalFrameDE")
    return True


def add_ornamental_street_bollard(sc, wx, wz, height=0.86):
    """Sleek cast-iron & granite-band ornamental street bollard with red/white top reflector band."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.50):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    add_world_cyl(sc, wx, wz, gy - 0.35, gy + height, 0.105, "DarkMetalFrameDE", segs=10, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + 0.14, gy + 0.22, 0.117, "GraniteBollardDE", segs=10, cap_top=False)
    add_world_cyl(sc, wx, wz, gy + height - 0.22, gy + height - 0.14, 0.113, "WhiteFrameDE", segs=10, cap_top=False)
    add_world_cyl(sc, wx, wz, gy + height - 0.14, gy + height - 0.06, 0.113, "FeuerwehrRedDE", segs=10, cap_top=False)
    add_world_cyl(sc, wx, wz, gy + height, gy + height + 0.09, 0.088, "BrassDoorDE", segs=8, cap_top=True)
    return True


def add_low_stone_garden_wall(sc, wx, wz, yaw_deg=0.0, length=3.4, height=0.62):
    """Low dry-stone residential garden wall with weathered sandstone coping & end piers."""
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    # Verify ends & mid are clear of asphalt
    for so in (-length * 0.5, 0.0, length * 0.5):
        if _covers_asphalt(sc, wx + ux * so, wz + uz * so, pad=0.70):
            return False
    # Segment into 3 sections following terrain smoothly
    nseg = 3
    for k in range(nseg):
        t0 = (k - nseg * 0.5) / nseg
        t1 = (k + 1 - nseg * 0.5) / nseg
        mx_ = wx + ux * length * 0.5 * (t0 + t1)
        mz_ = wz + uz * length * 0.5 * (t0 + t1)
        gy_l = sample_ground_y(sc.fsb, wx + ux * length * t0, wz + uz * length * t0)
        gy_r = sample_ground_y(sc.fsb, wx + ux * length * t1, wz + uz * length * t1)
        gy_m = 0.5 * (gy_l + gy_r)
        seg_l = length / nseg + 0.04
        add_oriented_bar(sc, mx_, gy_m - 0.30 + (height + 0.30) * 0.5, mz_, yaw, seg_l, 0.34, height + 0.30, "StoneWeatheredDE")
        add_oriented_bar(sc, mx_, gy_m + height + 0.05, mz_, yaw, seg_l + 0.06, 0.40, 0.11, "SandstoneDarkDE")
    # End piers
    for so in (-length * 0.5, length * 0.5):
        px = wx + ux * so
        pz = wz + uz * so
        pgy = sample_ground_y(sc.fsb, px, pz)
        add_oriented_bar(sc, px, pgy - 0.25 + (height + 0.42) * 0.5, pz, yaw, 0.42, 0.42, height + 0.42, "SandstoneDarkDE")
        add_oriented_bar(sc, px, pgy + height + 0.22, pz, yaw, 0.50, 0.50, 0.10, "SandstoneBuffDE")
    return True


def add_stoop_herb_pots(sc, wx, wz, yaw_deg=0.0):
    """Compact pair of terracotta pots with green herb tufts & tiny blooms beside residential entrance stoop."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.65):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    for so, fmat, sc_p in ((0.20, "FlowerRedDE", 0.76), (-0.20, "FlowerPinkDE", 0.68)):
        px = wx + ux * so
        pz = wz + uz * so
        pg = sample_ground_y(sc.fsb, px, pz)
        add_world_cyl(sc, px, pz, pg - 0.08, pg + 0.30 * sc_p, 0.15 * sc_p, "TerracottaPotDE", segs=6, cap_top=True)
        add_world_box(sc, px - 0.17 * sc_p, pg + 0.26 * sc_p, pz - 0.17 * sc_p,
                      px + 0.17 * sc_p, pg + 0.54 * sc_p, pz + 0.17 * sc_p, "HillMeadowGreenDE")
        add_world_box(sc, px - 0.12 * sc_p, pg + 0.44 * sc_p, pz - 0.12 * sc_p,
                      px + 0.12 * sc_p, pg + 0.64 * sc_p, pz + 0.12 * sc_p, fmat)
    return True


def add_stone_flower_vase(sc, wx, wz, red_flower=True):
    """Weathered carved stone memorial flower vase with fresh red/pink blossoms & brass neck ring."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.55):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    add_world_cyl(sc, wx, wz, gy - 0.25, gy + 0.38, 0.13, "StoneWeatheredDE", segs=8, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + 0.36, gy + 0.44, 0.11, "BrassDoorDE", segs=8, cap_top=True)
    add_world_box(sc, wx - 0.14, gy + 0.42, wz - 0.14, wx + 0.14, gy + 0.68, wz + 0.14, "HillMeadowGreenDE")
    fmat = "FlowerRedDE" if red_flower else "FlowerPinkDE"
    add_world_box(sc, wx - 0.12, gy + 0.58, wz - 0.12, wx + 0.12, gy + 0.80, wz + 0.12, fmat)
    return True


def add_red_white_gate_bollard(sc, wx, wz, height=0.84):
    """Low black/steel Friedhof pedestrian-gate bollard with crisp red-white reflective rings."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.50):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    add_world_cyl(sc, wx, wz, gy - 0.35, gy + height, 0.085, "DarkMetalFrameDE", segs=10, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + 0.34, gy + 0.46, 0.094, "FeuerwehrRedDE", segs=10, cap_top=False)
    add_world_cyl(sc, wx, wz, gy + 0.46, gy + 0.58, 0.094, "WhiteFrameDE", segs=10, cap_top=False)
    add_world_cyl(sc, wx, wz, gy + height, gy + height + 0.07, 0.072, "GalvSteelDE", segs=8, cap_top=True)
    return True


def add_boardwalk_lantern_post(sc, wx, wz, height=2.25):
    """Rustic dark-oak boardwalk lantern post with amber glass lantern & copper pagoda cap."""
    if _covers_asphalt(sc, wx, wz, pad=0.65):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    add_world_cyl(sc, wx, wz, gy - 0.40, gy + height, 0.075, "TimberFrameDarkDE", segs=8, cap_top=True)
    add_world_cyl(sc, wx, wz, gy + height, gy + height + 0.06, 0.14, "BrassDoorDE", segs=8, cap_top=True)
    ly0 = gy + height + 0.06
    add_oriented_bar(sc, wx, ly0 + 0.24, wz, 0.0, 0.28, 0.28, 0.40, "LanternAmberDE")
    add_oriented_bar(sc, wx, ly0 + 0.46, wz, 0.0, 0.38, 0.38, 0.07, "DarkMetalFrameDE")
    add_oriented_bar(sc, wx, ly0 + 0.56, wz, 0.0, 0.22, 0.22, 0.14, "CopperPatinaDE")
    return True


# ---------------------------------------------------------------------------
# Cycle 13 helpers: hanging flower baskets, downspout shoe + garden walkway
# flagstones, disabled-bay RM icon, tire-bollard safety island, bollard chain,
# bench-end timber armrests
# ---------------------------------------------------------------------------
def add_hanging_flower_basket(sc, lx, lz, yaw_deg=0.0, flower_mat="FlowerRedDE"):
    """Vintage wrought-iron bracket + hanging moss/terracotta flower basket on lantern post."""
    gy = sample_ground_y(sc.fsb, lx, lz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    bx = lx + ux * 0.44
    bz = lz + uz * 0.44
    by = gy + 2.48
    # Bracket arm + diagonal scroll + chain drop + basket bowl + lush blooms
    add_oriented_bar(sc, bx, by + 0.26, bz, yaw, 0.72, 0.048, 0.048, "DarkMetalFrameDE")
    add_wire_segment(sc, lx, by + 0.02, lz, bx, by + 0.26, bz, "DarkMetalFrameDE", thick=0.022)
    add_wire_segment(sc, bx, by + 0.26, bz, bx, by - 0.18, bz, "DarkMetalFrameDE", thick=0.020)
    add_world_cyl(sc, bx, bz, by - 0.36, by - 0.16, 0.24, "TimberFrameDarkDE", segs=8, cap_top=True)
    add_world_cyl(sc, bx, bz, by - 0.14, by - 0.04, 0.27, "HillMeadowGreenDE", segs=8, cap_top=True)
    add_world_cyl(sc, bx, bz, by - 0.06, by + 0.06, 0.24, flower_mat, segs=8, cap_top=True)
    return True


def add_downspout_shoe_and_walkway(sc, bld, idx, block_id):
    """Concrete rain gutter downspout shoe at corner + 4 flagstone garden walkway pads toward street."""
    n_edges = len(bld.footprint)
    if n_edges < 4:
        return 0
    edge_lens = sorted([(i, bld.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
    fr_m = bld.faces[str(edge_lens[0][0])]
    L_m = fr_m["L"]
    # Gutter downspout + concrete splash shoe at near corner of main facade
    cx_c = fr_m["p0"][0] + fr_m["ux"] * 0.24 + fr_m["nx"] * 0.22
    cz_c = fr_m["p0"][1] + fr_m["uz"] * 0.24 + fr_m["nz"] * 0.22
    yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
    if is_clear_of_asphalt(sc, cx_c + fr_m["nx"] * 0.32, cz_c + fr_m["nz"] * 0.32, pad=0.55):
        gy_s = sample_ground_y(sc.fsb, cx_c + fr_m["nx"] * 0.26, cz_c + fr_m["nz"] * 0.26)
        # Vertical downspout + concrete shoe chute angled outward along slope
        add_oriented_bar(sc, cx_c, bld.plinth_top_y + 1.40, cz_c, yaw_f, 0.075, 0.075, 2.80, "GalvSteelDE")
        add_oriented_bar(sc, cx_c + fr_m["nx"] * 0.24, gy_s + 0.14, cz_c + fr_m["nz"] * 0.24,
                         yaw_f + math.pi * 0.5, 0.56, 0.34, 0.28, "ConcreteLightDE")
        add_oriented_bar(sc, cx_c + fr_m["nx"] * 0.42, gy_s + 0.05, cz_c + fr_m["nz"] * 0.42,
                         yaw_f + math.pi * 0.5, 0.64, 0.20, 0.06, "ConcreteCulvertDE")
    # 4 scattered flagstone stepping pads leading from door to sidewalk
    if L_m >= 5.8 and idx % 2 == 0:
        u_d = L_m * 0.5
        n_pads = 0
        for k in range(4):
            dist = 0.95 + k * 0.78
            px = fr_m["p0"][0] + fr_m["ux"] * (u_d + (0.14 if k % 2 == 0 else -0.14)) + fr_m["nx"] * dist
            pz = fr_m["p0"][1] + fr_m["uz"] * (u_d + (0.14 if k % 2 == 0 else -0.14)) + fr_m["nz"] * dist
            if is_clear_of_asphalt(sc, px, pz, pad=0.65):
                gy_p = sample_ground_y(sc.fsb, px, pz)
                add_oriented_bar(sc, px, gy_p + 0.025, pz, yaw_f + (0.12 if k % 2 == 0 else -0.10),
                                 0.72, 0.48, 0.16, "StoneWeatheredDE" if k % 2 == 0 else "GraniteBollardDE")
                n_pads += 1
    return 1


def add_disabled_bay_rm_icon(sc, wx, wz, yaw_deg=0.0):
    """RM_DisableBlueDE painted accessible parking bay icon (blue square + white cross/bar) at +0.036 m."""
    if _covers_asphalt(sc, wx, wz, pad=0.80):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    y_i = gy + 0.036

    def qpatch(du, dv, hx_l, hy_l, mat):
        p0 = (wx + ux * (du - hx_l) + nx * (dv - hy_l), wz + uz * (du - hx_l) + nz * (dv - hy_l))
        p1 = (wx + ux * (du + hx_l) + nx * (dv - hy_l), wz + uz * (du + hx_l) + nz * (dv - hy_l))
        p2 = (wx + ux * (du + hx_l) + nx * (dv + hy_l), wz + uz * (du + hx_l) + nz * (dv + hy_l))
        p3 = (wx + ux * (du - hx_l) + nx * (dv + hy_l), wz + uz * (du - hx_l) + nz * (dv + hy_l))
        lpts = [sc.to_local(px_, y_i, pz_) for px_, pz_ in (p0, p1, p2, p3)]
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        e1x, e1y = lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1]
        e2x, e2y = lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1]
        if e1x * e2y - e1y * e2x < 0.0:
            lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        idxs = [sc.mesh.add_vert(*p) for p in lpts]
        sc.mesh.add_face(idxs, mat, uvs=list(uvs), smooth=False)

    # Blue accessible bay field + crisp white barred cross (wheelchair simplified emblem)
    qpatch(0.0, 0.0, 0.62, 0.62, "RM_DisabledBlueDE")
    qpatch(0.0, 0.0, 0.50, 0.10, "RM_WhiteStripeDE")
    qpatch(0.0, 0.0, 0.10, 0.50, "RM_WhiteStripeDE")
    qpatch(-0.12, 0.22, 0.24, 0.075, "RM_WhiteStripeDE")
    return True


def add_tire_bollard_island(sc, wx, wz, long_axis_deg=0.0):
    """Low concrete parking safety island holding 2 rubber tire bollards linked by a galvanized bar."""
    if _covers_asphalt(sc, wx, wz, pad=0.75):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(long_axis_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    # Concrete curb island
    add_oriented_bar(sc, wx, gy + 0.08, wz, yaw, 1.95, 0.68, 0.24, "ConcreteLightDE")
    add_oriented_bar(sc, wx, gy + 0.23, wz, yaw, 1.78, 0.52, 0.05, "ConcreteCulvertDE")
    for so in (-0.66, 0.66):
        px = wx + ux * so
        pz = wz + uz * so
        add_world_cyl(sc, px, pz, gy + 0.16, gy + 0.86, 0.25, "CarTireDE", segs=10, cap_top=True)
        add_world_cyl(sc, px, pz, gy + 0.42, gy + 0.56, 0.27, "SafetyYellowDE", segs=10, cap_top=False)
        add_world_cyl(sc, px, pz, gy + 0.86, gy + 0.92, 0.21, "DarkMetalFrameDE", segs=8, cap_top=True)
    # Galvanized connecting rail between the two tire bollards
    add_oriented_bar(sc, wx, gy + 0.74, wz, yaw, 1.32, 0.055, 0.055, "GalvSteelDE")
    return True


def add_bollard_chain_span(sc, p0, p1, sag=0.22, mat="DarkMetalFrameDE"):
    """Subtle catenary swag chain linking two adjacent carved granite bollards."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 1.2 or L > 9.5:
        return False
    midx, midz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    if _covers_asphalt(sc, midx, midz, pad=0.55) or is_asphalt(sc.fsb, x0, z0) or is_asphalt(sc.fsb, x1, z1):
        return False
    g0 = sample_ground_y(sc.fsb, x0, z0) + 0.56
    g1 = sample_ground_y(sc.fsb, x1, z1) + 0.56
    n_seg = 3
    prev = None
    for k in range(n_seg + 1):
        t = k / float(n_seg)
        px = x0 + (x1 - x0) * t
        pz = z0 + (z1 - z0) * t
        gy = sample_ground_y(sc.fsb, px, pz)
        py = max(gy + 0.48, g0 + (g1 - g0) * t - sag * 4.0 * t * (1.0 - t))
        if prev is not None:
            add_wire_segment(sc, prev[0], prev[1], prev[2], px, py, pz, mat, thick=0.028)
        prev = (px, py, pz)
    return True


def add_bench_armrests(sc, wx, wz, yaw_deg=0.0, length=1.75):
    """Carved dark-oak end armrests & finials on a park bench for Kirchplatz / Märchenplatz."""
    if not is_clear_of_asphalt(sc, wx, wz, pad=0.75):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    for so in (-length * 0.47, length * 0.47):
        px = wx + ux * so
        pz = wz + uz * so
        # Cast-iron/oak armrest bracket + rounded end cap finial
        add_oriented_bar(sc, px, gy + 0.68, pz, yaw + math.pi * 0.5, 0.42, 0.075, 0.075, "TimberFrameDarkDE" if True else "DarkMetalFrameDE")
        add_oriented_bar(sc, px + nx * 0.18, gy + 0.45, pz + nz * 0.18, yaw + math.pi * 0.5, 0.065, 0.065, 0.52, "DarkMetalFrameDE")
        add_oriented_bar(sc, px, gy + 0.73, pz, yaw + math.pi * 0.5, 0.46, 0.12, 0.09, "TimberFrameDarkDE")
    return True


def add_wheelie_bin(sc, wx, wz, yaw_deg=0.0, body_mat="CatenaryMastGreenDE", lid_mat="DarkMetalFrameDE"):
    """German 240L two-wheel refuse bin with hinged lid, side handles & twin rubber wheels."""
    if _covers_asphalt(sc, wx, wz, pad=0.55):
        return False
    gy = sample_ground_y(sc.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    # Tapered bin body + overhanging lid + front handle bar
    add_oriented_bar(sc, wx, gy + 0.50, wz, yaw, 0.52, 0.58, 0.86, body_mat)
    add_oriented_bar(sc, wx, gy + 0.96, wz, yaw, 0.58, 0.64, 0.08, lid_mat)
    add_oriented_bar(sc, wx, gy + 1.02, wz, yaw, 0.44, 0.48, 0.05, body_mat)
    # Twin rear wheels + axle
    ux, uz = math.cos(yaw), math.sin(yaw)
    nx, nz = -uz, ux
    for so in (-0.24, 0.24):
        add_world_cyl(sc, wx - nx * 0.24 + ux * so, wz - nz * 0.24 + uz * so,
                      gy - 0.02, gy + 0.06, 0.11, "CarTireDE", segs=8, cap_top=True)
    add_oriented_bar(sc, wx - nx * 0.24, gy + 0.12, wz - nz * 0.24, yaw + math.pi * 0.5, 0.52, 0.045, 0.045, "GalvSteelDE")
    return True


def add_bin_store_frame(sc, pt0, pt1, n_bins=3, yaw_deg=0.0):
    """Compact steel bin-store partition frame with 3 colored German wheelie bins inside."""
    x0, z0 = pt0; x1, z1 = pt1
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 0.5:
        return 0
    ux, uz = (x1 - x0) / L, (z1 - z0) / L
    yaw = math.atan2(uz, ux)
    mats = ("CatenaryMastGreenDE", "KVGBlueDE", "SlateAnthraciteDE", "RedSteelDE")
    n = 0
    for k in range(n_bins):
        t = (k + 0.5) / float(n_bins)
        bx = x0 + (x1 - x0) * t
        bz = z0 + (z1 - z0) * t
        if add_wheelie_bin(sc, bx, bz, yaw_deg=yaw_deg, body_mat=mats[k % len(mats)]):
            n += 1
    return n


def add_grunnelbach_culvert(scene, x_min=4748, x_max=5322, with_culvert=True, with_bridge=True, with_banks=True, with_ferns=True):
    """Build concrete Grunnelbach underpass culvert headwalls, retaining wingwalls,
    natural mossy basalt/sandstone bank stones, riparian reed/shrub clusters,
    and a subtle dark-natural wet channel bed along the valley (strictly off GM_ASPHALT).
    Never places bright opaque pale-blue quads over live COVER_WATER."""
    fsb = scene.fsb
    rng = random.Random(4805)
    # 1) Trace valley centerline across [x_min, x_max]
    raw = []
    for x in range(int(x_min), int(x_max), 8):
        best_gy, best_z = 1e9, None
        for z in range(-3696, -3504, 2):
            if not is_asphalt(fsb, x, z):
                gy = fsb.hgt_at(x, z)
                if gy < best_gy:
                    best_gy, best_z = gy, z
        if best_z is not None:
            raw.append((float(x), float(best_z)))
    channel_pts = []
    for i, (x, z) in enumerate(raw):
        if 0 < i < len(raw) - 1:
            z = 0.25 * raw[i - 1][1] + 0.5 * z + 0.25 * raw[i + 1][1]
        channel_pts.append((x, z))

    # Subtle dark-natural wet channel strip (narrow 2.3m, recessed, muted dark slate-teal —
    # only where FSB has no water cover and strictly off asphalt)
    n_w = 0
    for i in range(len(channel_pts) - 1):
        x0, z0 = channel_pts[i]
        x1, z1 = channel_pts[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        hw = 1.15
        cs = [(x0 + nx * hw, z0 + nz * hw), (x0 - nx * hw, z0 - nz * hw),
              (x1 - nx * hw, z1 - nz * hw), (x1 + nx * hw, z1 + nz * hw)]
        if any(_covers_asphalt(scene, px_, pz_, pad=0.35) for px_, pz_ in cs):
            continue
        yc = sample_ground_y(fsb, 0.5 * (x0 + x1), 0.5 * (z0 + z1)) + 0.045
        p0 = scene.to_local(cs[0][0], yc, cs[0][1])
        p1 = scene.to_local(cs[1][0], yc, cs[1][1])
        p2 = scene.to_local(cs[2][0], yc, cs[2][1])
        p3 = scene.to_local(cs[3][0], yc, cs[3][1])
        scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "WaterGrunnelbachDE", force_up=True)
        n_w += 1

    # 2) Concrete culvert headwall & retaining wingwalls with stepped wingwall returns near Frankfurter Str.
    wing_wall_runs = [
        ((4747.0, -3622.5), (4765.0, -3620.0), 1.55),
        ((4747.0, -3609.5), (4765.0, -3603.0), 1.45),
        ((4765.0, -3620.0), (4786.0, -3613.5), 1.20),
        ((4765.0, -3603.0), (4786.0, -3595.5), 1.20),
        ((4786.0, -3613.5), (4810.0, -3607.0), 0.95),
        ((4786.0, -3595.5), (4810.0, -3591.5), 0.95),
    ]
    if with_culvert:
        for (ax_, az_), (bx_, bz_), wall_h in wing_wall_runs:
            L = math.hypot(bx_ - ax_, bz_ - az_)
            nseg = max(2, int(math.ceil(L / 2.4)))
            yaw_w = math.atan2(bz_ - az_, bx_ - ax_)
            for k in range(nseg):
                t0, t1 = k / float(nseg), (k + 1) / float(nseg)
                x0, z0 = ax_ + (bx_ - ax_) * t0, az_ + (bz_ - az_) * t0
                x1, z1 = ax_ + (bx_ - ax_) * t1, az_ + (bz_ - az_) * t1
                xm, zm = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
                if not is_clear_of_asphalt(scene, xm, zm, pad=0.6):
                    continue
                gm = sample_ground_y(fsb, xm, zm)
                seg_l = math.hypot(x1 - x0, z1 - z0) + 0.14
                w_h = wall_h * (1.0 - 0.35 * (t0 + t1) * 0.5)
                add_oriented_bar(scene, xm, gm - 1.4 + (w_h + 1.4) * 0.5, zm, yaw_w, seg_l, 0.48, w_h + 1.4, "ConcreteCulvertDE")
                add_oriented_bar(scene, xm, gm + w_h + 0.08, zm, yaw_w, seg_l + 0.06, 0.62, 0.17, "ConcreteLightDE")
                if k % 2 == 0:
                    add_oriented_bar(scene, xm, gm + w_h * 0.5, zm, yaw_w + math.pi * 0.5, 0.62, 0.52, w_h + 0.35, "ConcreteCulvertDE")

    # 3) Culvert portal headwall on west bank facing east across stream mouth
    head_x, head_z = 4746.8, -3615.8
    if with_culvert and is_clear_of_asphalt(scene, head_x, head_z, pad=0.8):
        gh = sample_ground_y(fsb, head_x, head_z)
        add_oriented_bar(scene, head_x, gh + 0.9, head_z - 3.8, 0.1, 0.85, 0.95, 3.8, "ConcreteCulvertDE")
        add_oriented_bar(scene, head_x, gh + 0.9, head_z + 2.1, 0.1, 0.85, 0.95, 3.8, "ConcreteCulvertDE")
        add_oriented_bar(scene, head_x, gh + 2.6, head_z - 0.85, 0.1, 0.95, 6.4, 0.85, "ConcreteCulvertDE")
        add_oriented_bar(scene, head_x + 0.15, gh + 1.15, head_z - 0.85, 0.1, 0.16, 4.6, 2.25, "BasaltWetDarkDE")
        # Heavy concrete parapet coping on top of headwall + pipe railing
        add_oriented_bar(scene, head_x, gh + 3.14, head_z - 0.85, 0.1, 1.10, 6.75, 0.22, "ConcreteLightDE")

    # 4) Natural mossy basalt/sandstone bank stones (riprap) along both banks of channel
    n_stones = 0
    if with_banks:
      for i in range(0, len(channel_pts) - 1, 2):
        x0, z0 = channel_pts[i]
        x1, z1 = channel_pts[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        for side in (1, -1):
            # 2-3 stones staggered along the bank edge
            for k in range(2):
                t = (k + 0.5) / 2.0
                bx = x0 + dx * t + nx * side * rng.uniform(2.3, 3.6)
                bz = z0 + dz * t + nz * side * rng.uniform(2.3, 3.6)
                if not is_clear_of_asphalt(scene, bx, bz, pad=1.25):
                    continue
                if 4824.5 <= bx <= 4834.5 and -3596.0 <= bz <= -3564.0:
                    continue
                gy_s = sample_ground_y(fsb, bx, bz)
                sw = rng.uniform(0.65, 1.35)
                sd = rng.uniform(0.55, 1.05)
                sh = rng.uniform(0.32, 0.62)
                smat = rng.choice(["MossyBasaltDE", "WetSandstoneBankDE", "BasaltWetDarkDE", "StoneWeatheredDE"])
                yaw_s = rng.uniform(0.0, math.pi)
                add_oriented_bar(scene, bx, gy_s - 0.18 + sh * 0.5, bz, yaw_s, sw, sd, sh + 0.36, smat)
                n_stones += 1
            # Cycle 6: wider mossy basalt boulder bank lining along the footbridge valley reach
            if 4775 <= x0 <= 4895:
                for k in range(2):
                    t = (k + 0.5) / 2.0
                    bx = x0 + dx * t + nx * side * rng.uniform(1.55, 4.15)
                    bz = z0 + dz * t + nz * side * rng.uniform(1.55, 4.15)
                    if not is_clear_of_asphalt(scene, bx, bz, pad=1.25):
                        continue
                    if 4824.5 <= bx <= 4834.5 and -3596.0 <= bz <= -3564.0:
                        continue
                    gy_s = sample_ground_y(fsb, bx, bz)
                    sw = rng.uniform(0.80, 1.62)
                    sd = rng.uniform(0.62, 1.18)
                    sh = rng.uniform(0.38, 0.74)
                    smat = rng.choice(["MossyBasaltDE", "WetSandstoneBankDE", "BasaltWetDarkDE", "LichenStoneDE"])
                    yaw_s = rng.uniform(0.0, math.pi)
                    add_oriented_bar(scene, bx, gy_s - 0.22 + sh * 0.5, bz, yaw_s, sw, sd, sh + 0.42, smat)
                    n_stones += 1

    # 5) Riparian reed / shrub clusters (alpha-MASK BotanicalLeafMaskDE cards + dark base core)
    #    Skip positions near footbridge landing corridor (x 4827..4833, z -3594..-3567) so reeds don't poke through deck
    n_reeds = 0
    reed_spots = []
    for i in range(0, len(channel_pts) - 1, 3):
        x0, z0 = channel_pts[i]
        x1, z1 = channel_pts[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        for side in (1, -1):
            bx = x0 + nx * side * rng.uniform(1.8, 2.9)
            bz = z0 + nz * side * rng.uniform(1.8, 2.9)
            if not is_clear_of_asphalt(scene, bx, bz, pad=1.2):
                continue
            if 4826.5 <= bx <= 4833.5 and -3595.0 <= bz <= -3566.0:
                continue
            if any(math.hypot(bx - px, bz - pz) < 3.2 for px, pz in reed_spots):
                continue
            reed_spots.append((bx, bz))
            gy_r = sample_ground_y(fsb, bx, bz)
            # Low dark shrub core
            add_world_box(scene, bx - 0.28, gy_r - 0.35, bz - 0.28, bx + 0.28, gy_r + 0.42, bz + 0.28, "BotanicalLeafDarkDE")
            # 3 crossed vertical/slightly tilted leaf-mask cards per cluster
            for ci in range(3):
                ang = ci * (math.pi / 3.0) + rng.uniform(-0.25, 0.25)
                dx_, dz_ = math.cos(ang), math.sin(ang)
                hw = rng.uniform(0.55, 0.85)
                ht_bot = gy_r - 0.25
                ht_top = gy_r + rng.uniform(0.85, 1.25)
                cx_ = bx + rng.uniform(-0.18, 0.18)
                cz_ = bz + rng.uniform(-0.18, 0.18)
                p0 = scene.to_local(cx_ - dx_ * hw, ht_bot, cz_ - dz_ * hw)
                p1 = scene.to_local(cx_ + dx_ * hw, ht_bot, cz_ + dz_ * hw)
                p2 = scene.to_local(cx_ + dx_ * hw * 0.8, ht_top, cz_ + dz_ * hw * 0.8)
                p3 = scene.to_local(cx_ - dx_ * hw * 0.8, ht_top, cz_ - dz_ * hw * 0.8)
                idxs = [scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
                scene.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
                idxs2 = [scene.mesh.add_vert(*p) for p in (p1, p0, p3, p2)]
                scene.mesh.add_face(idxs2, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
            n_reeds += 1

    # Cycle 5: Grunnelbachsteg — timber & concrete pedestrian footbridge across the valley (x~4830, z=-3592..-3569)
    if with_bridge:
      fx = 4830.0
      g_n = sample_ground_y(fsb, fx, -3591.5)
      g_s = sample_ground_y(fsb, fx, -3569.5)
      deck_y = max(g_n, g_s) + 0.18
      # Concrete abutment blocks buried into both valley banks
      add_world_box(scene, fx - 1.05, g_n - 1.35, -3593.2, fx + 1.05, deck_y - 0.04, -3589.8, "ConcreteCulvertDE")
      add_world_box(scene, fx - 1.05, g_s - 1.35, -3571.2, fx + 1.05, deck_y - 0.04, -3567.8, "ConcreteCulvertDE")
      add_world_box(scene, fx - 1.12, deck_y - 0.06, -3593.4, fx + 1.12, deck_y + 0.04, -3589.6, "ConcreteLightDE")
      add_world_box(scene, fx - 1.12, deck_y - 0.06, -3571.4, fx + 1.12, deck_y + 0.04, -3567.6, "ConcreteLightDE")
      # Rounded concrete cutwater pier mid-stream (flush to creek bed at z=-3580.4)
      g_mid = sample_ground_y(fsb, fx, -3580.4)
      add_world_cyl(scene, fx, -3580.4, g_mid - 0.55, deck_y - 0.18, 0.42, "ConcreteCulvertDE", segs=12, cap_top=True)
      # Twin longitudinal steel/timber stringer beams
      for sx_off in (-0.92, 0.92):
          add_world_box(scene, fx + sx_off - 0.12, deck_y - 0.32, -3592.6, fx + sx_off + 0.12, deck_y - 0.04, -3568.4, "TimberFrameDarkDE")
      # Bridge deck: concrete curb kerbs + individual timber planks + subtle camber
      add_world_box(scene, fx - 0.10, deck_y - 0.04, -3591.5, fx + 0.10, deck_y + 0.02, -3569.5, "TimberFrameWarmDE")
      n_planks = 19
      for pk in range(n_planks):
          pz0 = -3591.8 + pk * (22.6 / n_planks)
          pz1 = pz0 + (22.6 / n_planks) - 0.03
          pzm = 0.5 * (pz0 + pz1)
          camber = 0.20 * (1.0 - ((pzm + 3580.65) / 11.3) ** 2)
          py_ = deck_y + 0.03 + max(0.0, camber)
          pm = "TimberFrameWarmDE" if (pk % 2 == 0) else "OakSlatDE"
          add_world_box(scene, fx - 0.98, py_, pz0, fx + 0.98, py_ + 0.075, pz1, pm)
      # Twin timber & steel railings on both sides (posts, top handrail, mid rail, balusters)
      for sx_side in (-0.95, 0.95):
          rx_ = fx + sx_side
          n_posts_b = 8
          for bk_ in range(n_posts_b):
              t_b = bk_ / (n_posts_b - 1)
              pz_ = -3591.6 + 22.0 * t_b
              cb_ = 0.20 * (1.0 - ((pz_ + 3580.65) / 11.3) ** 2)
              by_ = deck_y + 0.04 + max(0.0, cb_)
              add_world_box(scene, rx_ - 0.075, by_, pz_ - 0.075, rx_ + 0.075, by_ + 1.06, pz_ + 0.075, "TimberFrameDarkDE")
              add_world_box(scene, rx_ - 0.095, by_ + 1.06, pz_ - 0.095, rx_ + 0.095, by_ + 1.12, pz_ + 0.095, "OakSlatDE")
          # Continuous handrail + mid horizontal rail
          for rk_p in range(n_posts_b - 1):
              t0_r, t1_r = rk_p / (n_posts_b - 1), (rk_p + 1) / (n_posts_b - 1)
              p0_z = -3591.6 + 22.0 * t0_r
              p1_z = -3591.6 + 22.0 * t1_r
              c0 = 0.20 * (1.0 - ((p0_z + 3580.65) / 11.3) ** 2)
              c1 = 0.20 * (1.0 - ((p1_z + 3580.65) / 11.3) ** 2)
              add_wire_segment(scene, rx_, deck_y + 1.08 + max(0.0, c0), p0_z, rx_, deck_y + 1.08 + max(0.0, c1), p1_z, "OakSlatDE", thick=0.055)
              add_wire_segment(scene, rx_, deck_y + 0.56 + max(0.0, c0), p0_z, rx_, deck_y + 0.56 + max(0.0, c1), p1_z, "GalvSteelDE", thick=0.032)
              # Vertical balusters every ~0.7m
              for bal_k in range(3):
                  tb = (bal_k + 0.5) / 3.0
                  bz_ = p0_z + (p1_z - p0_z) * tb
                  cb_ = c0 + (c1 - c0) * tb
                  add_wire_segment(scene, rx_, deck_y + 0.08 + max(0.0, cb_), bz_, rx_, deck_y + 1.06 + max(0.0, cb_), bz_, "GalvSteelDE", thick=0.022)
      # Snapped downlight-style lantern posts at both bridge abutments
      for pz_l in (-3592.8, -3568.2):
          gl_ = sample_ground_y(fsb, fx + 1.18, pz_l)
          add_world_cyl(scene, fx + 1.18, pz_l, gl_ - 0.45, gl_ + 2.45, 0.065, "CatenaryMastGreenDE", segs=8, cap_top=True)
          add_world_cyl(scene, fx + 1.18, pz_l, gl_ + 2.45, gl_ + 2.78, 0.15, "SparkasseWhiteDE", segs=10, cap_top=True)
      # Cycle 6: terrain-hugging descending stone/timber bank steps & approach paths linking
      # Frankfurter Strasse (north) & Grunnelbachstrasse (south) cleanly down to both bridge abutments
      n_north_path = add_bank_path_and_steps(
          scene,
          [(4846.0, -3618.0), (4841.5, -3611.0), (4836.5, -3604.0), (4832.0, -3598.0), (4830.0, -3591.8)],
          width=1.42, seed=6481, force_steps=False,
      )
      n_nw_path = add_bank_path_and_steps(
          scene,
          [(4812.0, -3614.0), (4818.0, -3606.0), (4824.5, -3599.0), (4830.0, -3591.8)],
          width=1.28, seed=6482, force_steps=False,
      )
      n_south_path = add_bank_path_and_steps(
          scene,
          [(4819.5, -3554.0), (4824.5, -3560.5), (4828.5, -3566.5), (4830.0, -3569.8)],
          width=1.42, seed=6483, force_steps=False,
      )
      n_sw_path = add_bank_path_and_steps(
          scene,
          [(4810.0, -3564.0), (4820.0, -3566.0), (4830.0, -3569.8)],
          width=1.24, seed=6484, force_steps=False,
      )
      # Descending weathered-stone & timber bank steps from each abutment down toward the creek banks
      n_bank_steps = add_bank_path_and_steps(
          scene,
          [(4830.0, -3589.2), (4830.0, -3585.2)],
          width=1.22, seed=6485, force_steps=True, step_pitch=0.68,
      ) + add_bank_path_and_steps(
          scene,
          [(4830.0, -3572.4), (4830.0, -3576.4)],
          width=1.22, seed=6486, force_steps=True, step_pitch=0.68,
      )
      print(f"  [grunnelbach] footbridge approaches: {n_north_path + n_nw_path + n_south_path + n_sw_path} path segs & {n_bank_steps} descending bank step segs built")
    # Denser riparian ferns & low shrubs on steep banks surrounding the stream
    n_fern = 0
    if with_ferns:
      for f_i in range(0, len(channel_pts) - 1, 2):
        x0, z0 = channel_pts[f_i]
        x1, z1 = channel_pts[f_i + 1]
        if not (4750 <= x0 <= 5120):
            continue
        dx, dz = x1 - x0, z1 - z0
        Lc = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / Lc, dx / Lc
        for side in (-1, 1):
            for off_k in range(2):
                bx = x0 + nx * side * (1.45 + off_k * 1.25) + rng.uniform(-0.4, 0.4)
                bz = z0 + nz * side * (1.45 + off_k * 1.25) + rng.uniform(-0.4, 0.4)
                if not is_clear_of_asphalt(scene, bx, bz, pad=1.2):
                    continue
                if with_bridge and 4827.0 <= bx <= 4833.0 and -3594.0 <= bz <= -3566.0:
                    continue
                gy_f = sample_ground_y(fsb, bx, bz)
                add_world_box(scene, bx - 0.20, gy_f - 0.30, bz - 0.20, bx + 0.20, gy_f + 0.24, bz + 0.20, "BotanicalLeafDarkDE")
                for ci in range(2):
                    ang = ci * (math.pi / 2.0) + rng.uniform(-0.3, 0.3)
                    dx_, dz_ = math.cos(ang), math.sin(ang)
                    hw = rng.uniform(0.46, 0.72)
                    ht_bot = gy_f - 0.18
                    ht_top = gy_f + rng.uniform(0.52, 0.88)
                    p0 = scene.to_local(bx - dx_ * hw, ht_bot, bz - dz_ * hw)
                    p1 = scene.to_local(bx + dx_ * hw, ht_bot, bz + dz_ * hw)
                    p2 = scene.to_local(bx + dx_ * hw * 0.8, ht_top, bz + dz_ * hw * 0.8)
                    p3 = scene.to_local(bx - dx_ * hw * 0.8, ht_top, bz - dz_ * hw * 0.8)
                    idxs = [scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
                    scene.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
                    idxs2 = [scene.mesh.add_vert(*p) for p in (p1, p0, p3, p2)]
                    scene.mesh.add_face(idxs2, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
                n_fern += 1

    print(f"  [grunnelbach] culvert headwall, wingwalls, footbridge, {n_stones} mossy bank stones, {n_reeds} reed + {n_fern} fern clusters & {n_w} dark channel segments built")


# ---------------------------------------------------------------------------
# Cycle 5 helpers: named facade signs, bistro sets, bike racks, street signs,
# village well, picket fences, notice boards
# ---------------------------------------------------------------------------
def add_named_facade_sign(sc, bld, text, bg_rgb=(36, 62, 92), fg_rgb=(248, 246, 238),
                          sign_h=0.62, max_w=5.4, y_above=0.05, d_out=0.17, style="panel", face_ei=None):
    """Attach a proud readable sign to the longest street-facing facade of a building."""
    n_edges = len(bld.footprint)
    if n_edges < 1:
        return False
    if face_ei is None:
        # Pick longest edge whose midpoint plus 1.5m outward is clear of asphalt
        best = None
        for ei in range(n_edges):
            fr = bld.faces[str(ei)]
            um = fr["L"] * 0.5
            mxx = fr["p0"][0] + fr["ux"] * um + fr["nx"] * 1.4
            mzz = fr["p0"][1] + fr["uz"] * um + fr["nz"] * 1.4
            clear_bonus = 100.0 if is_clear_of_asphalt(sc, mxx, mzz, pad=0.7) else 0.0
            score = fr["L"] + clear_bonus
            if best is None or score > best[0]:
                best = (score, ei)
        face_ei = best[1]
    fr = bld.faces[str(face_ei)]
    L = fr["L"]
    if L < 3.2:
        return False
    yaw = math.atan2(fr["uz"], fr["ux"])
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    span = min(L - 0.8, max_w)
    uc = L * 0.5
    wx = p0x + ux * uc + nx * d_out
    wz = p0z + uz * uc + nz * d_out
    y_mid = bld.plinth_top_y + min(bld.floor_h * 0.78, 2.85) + y_above
    try:
        skey = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
        if style == "wood":
            # Carved rustic timber plaque with dark oak frame
            add_oriented_bar(sc, wx, y_mid, wz, yaw, span + 0.26, 0.15, sign_h + 0.18, "TimberFrameDarkDE")
            add_oriented_bar(sc, wx + nx * 0.05, y_mid, wz + nz * 0.05, yaw, span + 0.08, 0.09, sign_h + 0.02, skey)
        elif style == "gilt":
            # Dark slate/bronze plaque with gold/cream lettering & bracket
            add_oriented_bar(sc, wx, y_mid, wz, yaw, span + 0.22, 0.14, sign_h + 0.16, "SlateAnthraciteDE")
            add_oriented_bar(sc, wx + nx * 0.05, y_mid, wz + nz * 0.05, yaw, span + 0.06, 0.09, sign_h + 0.02, skey)
        elif style == "illuminated":
            add_oriented_bar(sc, wx, y_mid, wz, yaw, span + 0.18, 0.16, sign_h + 0.14, "WhiteFrameDE")
            add_oriented_bar(sc, wx + nx * 0.05, y_mid, wz + nz * 0.05, yaw, span + 0.04, 0.10, sign_h + 0.02, skey)
        else:
            add_oriented_bar(sc, wx, y_mid, wz, yaw, span + 0.12, 0.13, sign_h + 0.10, "DarkMetalFrameDE")
            add_oriented_bar(sc, wx + nx * 0.04, y_mid, wz + nz * 0.04, yaw, span, 0.09, sign_h, skey)
        return True
    except Exception as e:
        print(f"  facade sign skip ({text}): {e}")
        return False


def add_bistro_table_set(sc, cx, cz, yaw_deg=0.0, with_parasol=True, parasol_mat="CafeUmbrellaCreamDE"):
    """Sidewalk café bistro table with 2-3 chairs and optional market parasol."""
    if not is_clear_of_asphalt(sc, cx, cz, pad=1.1):
        return False
    gy = sample_ground_y(sc.fsb, cx, cz)
    # Round table: pedestal base + central stem + circular top
    add_world_cyl(sc, cx, cz, gy - 0.25, gy + 0.06, 0.32, "DarkMetalFrameDE", segs=10, cap_top=True)
    add_world_cyl(sc, cx, cz, gy + 0.06, gy + 0.72, 0.045, "GalvSteelDE", segs=8, cap_top=True)
    add_world_cyl(sc, cx, cz, gy + 0.70, gy + 0.75, 0.38, "PlasterWhiteDE", segs=12, cap_top=True)
    # 3 chairs around table
    for k in range(3):
        ang = math.radians(yaw_deg + k * 120.0 + 30.0)
        ca, sa = math.cos(ang), math.sin(ang)
        chx, chz = cx + ca * 0.68, cz + sa * 0.68
        cyaw = math.atan2(-sa, ca) + math.pi * 0.5
        # seat pad
        add_oriented_bar(sc, chx, gy + 0.45, chz, cyaw + math.pi * 0.5, 0.40, 0.40, 0.05, "TimberFrameWarmDE")
        # backrest
        bx_b = chx - ca * 0.20
        bz_b = chz - sa * 0.20
        add_oriented_bar(sc, bx_b, gy + 0.72, bz_b, cyaw + math.pi * 0.5, 0.40, 0.045, 0.42, "DarkMetalFrameDE")
        # 4 legs
        for lx_, lz_ in ((-0.16, -0.16), (0.16, -0.16), (0.16, 0.16), (-0.16, 0.16)):
            add_world_box(sc, chx + lx_ - 0.018, gy, chz + lz_ - 0.018, chx + lx_ + 0.018, gy + 0.44, chz + lz_ + 0.018, "GalvSteelDE")
    if with_parasol:
        # Central parasol pole + 8-sided fabric canopy
        add_world_cyl(sc, cx, cz, gy, gy + 2.42, 0.032, "GalvSteelDE", segs=8, cap_top=True)
        add_world_cyl(sc, cx, cz, gy + 2.20, gy + 2.26, 1.15, parasol_mat, segs=10, cap_top=True)
        add_world_cyl(sc, cx, cz, gy + 2.26, gy + 2.78, 0.34, parasol_mat, segs=10, cap_top=True)
        add_world_cyl(sc, cx, cz, gy + 2.78, gy + 2.94, 0.06, "DarkMetalFrameDE", segs=6, cap_top=True)
    return True


def add_bike_hoop_rack(sc, pts_xz, yaw_deg=0.0, with_bikes=True):
    """Galvanized German bike-stand hoop rack with parked bicycles."""
    yaw = math.radians(yaw_deg)
    ca, sa = math.cos(yaw), math.sin(yaw)
    placed = 0
    for i, (bx, bz) in enumerate(pts_xz):
        if not is_clear_of_asphalt(sc, bx, bz, pad=0.75):
            continue
        gy = sample_ground_y(sc.fsb, bx, bz)
        # Single inverted-U galvanized hoop
        hw = 0.42
        dx_, dz_ = ca * hw, sa * hw
        add_world_cyl(sc, bx - dx_, bz - dz_, gy - 0.20, gy + 0.76, 0.026, "GalvSteelDE", segs=8, cap_top=True)
        add_world_cyl(sc, bx + dx_, bz + dz_, gy - 0.20, gy + 0.76, 0.026, "GalvSteelDE", segs=8, cap_top=True)
        add_wire_segment(sc, bx - dx_, gy + 0.75, bz - dz_, bx + dx_, gy + 0.75, bz + dz_, "GalvSteelDE", thick=0.028)
        placed += 1
        if with_bikes and (i % 2 == 0):
            # Parked city bicycle: 2 wheels (torus-like cylinders), frame bars, handlebar, saddle
            # Bike aligned perpendicular to hoop
            px_, pz_ = -sa, ca
            w1x, w1z = bx + px_ * 0.56, bz + pz_ * 0.56
            w2x, w2z = bx - px_ * 0.56, bz - pz_ * 0.56
            for wx_w, wz_w in ((w1x, w1z), (w2x, w2z)):
                add_world_cyl(sc, wx_w, wz_w, gy + 0.02, gy + 0.66, 0.32, "CarTireDE", segs=10, cap_top=True)
                add_world_cyl(sc, wx_w, wz_w, gy + 0.11, gy + 0.57, 0.22, "CarRimDE", segs=8, cap_top=True)
            frame_m = "BikeFrameBlueDE" if (i % 4 == 0) else "RedSteelDE"
            # Frame triangles & fork/stem
            add_wire_segment(sc, w2x, gy + 0.33, w2z, bx, gy + 0.66, bz, frame_m, thick=0.026)
            add_wire_segment(sc, bx, gy + 0.66, bz, w1x - px_ * 0.15, gy + 0.72, w1z - pz_ * 0.15, frame_m, thick=0.026)
            add_wire_segment(sc, w2x, gy + 0.33, w2z, bx + px_ * 0.12, gy + 0.34, bz + pz_ * 0.12, frame_m, thick=0.026)
            add_wire_segment(sc, bx + px_ * 0.12, gy + 0.34, bz + pz_ * 0.12, bx, gy + 0.66, bz, frame_m, thick=0.026)
            add_wire_segment(sc, w1x - px_ * 0.15, gy + 0.72, w1z - pz_ * 0.15, w1x, gy + 0.33, w1z, frame_m, thick=0.026)
            # Stem & handlebars
            add_wire_segment(sc, w1x - px_ * 0.15, gy + 0.72, w1z - pz_ * 0.15, w1x - px_ * 0.25, gy + 0.98, w1z - pz_ * 0.25, "DarkMetalFrameDE", thick=0.022)
            add_wire_segment(sc, w1x - px_ * 0.25 + ca * 0.24, gy + 0.98, w1z - pz_ * 0.25 + sa * 0.24,
                             w1x - px_ * 0.25 - ca * 0.24, gy + 0.98, w1z - pz_ * 0.25 - sa * 0.24, "DarkMetalFrameDE", thick=0.024)
            # Saddle
            add_world_box(sc, bx - 0.14, gy + 0.87, bz - 0.07, bx + 0.04, gy + 0.94, bz + 0.07, "CarTireDE")
            # Front basket / mudguard hint
            add_oriented_bar(sc, w1x, gy + 0.74, w1z, yaw_deg + math.pi * 0.5, 0.34, 0.16, 0.18, "DarkMetalFrameDE")
    return placed


def add_street_name_sign(sc, x, z, text, yaw_deg=0.0, pole_h=2.65, bg_rgb=(28, 78, 148), fg_rgb=(250, 248, 244)):
    """German blue street-name signpost (Straßenschild) on galvanized pole."""
    if not is_clear_of_asphalt(sc, x, z, pad=0.55):
        return False
    gy = sample_ground_y(sc.fsb, x, z)
    add_world_cyl(sc, x, z, gy - 0.45, gy + pole_h, 0.038, "GalvSteelDE", segs=8, cap_top=True)
    yaw = math.radians(yaw_deg)
    try:
        skey = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    except Exception:
        skey = "KVGBlueDE"
    add_oriented_bar(sc, x, gy + pole_h - 0.18, z, yaw, 1.28, 0.05, 0.30, "WhiteFrameDE")
    add_oriented_bar(sc, x, gy + pole_h - 0.18, z + 0.025, yaw, 1.20, 0.06, 0.25, skey)
    add_oriented_bar(sc, x, gy + pole_h - 0.18, z - 0.025, yaw + math.pi, 1.20, 0.06, 0.25, skey)
    return True


def add_village_well(sc, cx, cz):
    """Historic Maerchenviertel sandstone draw-well with timber roof & iron bucket winch."""
    if not is_clear_of_asphalt(sc, cx, cz, pad=1.25):
        return False
    gy = sample_ground_y(sc.fsb, cx, cz)
    # Octagonal stone curb ring (8 stone blocks around circle)
    n_seg = 8
    rad = 0.88
    for i in range(n_seg):
        a0 = i * 2.0 * math.pi / n_seg
        a1 = (i + 1) * 2.0 * math.pi / n_seg
        mx = cx + rad * math.cos(0.5 * (a0 + a1))
        mz = cz + rad * math.sin(0.5 * (a0 + a1))
        seg_l = 2.0 * rad * math.sin(math.pi / n_seg) + 0.10
        yaw_s = a0 + math.pi / n_seg + math.pi * 0.5
        add_oriented_bar(sc, mx, gy + 0.28, mz, yaw_s, seg_l, 0.36, 0.96, "StoneWeatheredDE")
        add_oriented_bar(sc, mx, gy + 0.80, mz, yaw_s, seg_l + 0.04, 0.44, 0.12, "SandstoneBuffDE")
    # Inner dark water/basin disc
    add_world_cyl(sc, cx, cz, gy - 0.40, gy + 0.14, rad - 0.28, "BasaltWetDarkDE", segs=12, cap_top=True)
    add_world_cyl(sc, cx, cz, gy + 0.14, gy + 0.17, rad - 0.34, "WaterGrunnelbachDE", segs=12, cap_top=True)
    # Twin timber posts + roof ridge beam + clay gable roof + iron winding axle & crank
    for sx_ in (-1.0, 1.0):
        add_world_box(sc, cx + sx_ * (rad + 0.10) - 0.08, gy - 0.45, cz - 0.08, cx + sx_ * (rad + 0.10) + 0.08, gy + 2.85, cz + 0.08, "TimberFrameDarkDE")
    add_world_box(sc, cx - rad - 0.42, gy + 2.72, cz - 0.09, cx + rad + 0.42, gy + 2.88, cz + 0.09, "TimberFrameWarmDE")
    # Small gable roof slabs
    add_oriented_bar(sc, cx, gy + 3.08, cz - 0.36, 0.0, 2.9, 0.86, 0.10, "roof_clay_de")
    add_oriented_bar(sc, cx, gy + 3.08, cz + 0.36, 0.0, 2.9, 0.86, 0.10, "roof_clay_de")
    add_world_cyl(sc, cx, cz, gy + 1.65, gy + 1.75, 0.06, "DarkMetalFrameDE", segs=8, cap_top=True, )
    # Wooden crank arm & rope/bucket over well center
    add_world_box(sc, cx - 0.88, gy + 1.56, cz - 0.04, cx - rad - 0.08 + 0.16, gy + 1.84, cz + 0.04, "GalvSteelDE")
    add_world_cyl(sc, cx, cz, gy + 1.30, gy + 1.52, 0.045, "TimberFrameWarmDE", segs=6, cap_top=True)
    add_world_cyl(sc, cx, cz, gy + 0.88, gy + 1.32, 0.16, "OakSlatDE", segs=8, cap_top=True)
    return True


def add_picket_fence(sc, pts_xz, height=0.95, mat="TimberFrameWarmDE"):
    """Rustic wooden garden picket fence along clear polyline segments."""
    for i in range(len(pts_xz) - 1):
        ax_, az_ = pts_xz[i]
        bx_, bz_ = pts_xz[i + 1]
        L = math.hypot(bx_ - ax_, bz_ - az_)
        if L < 0.8:
            continue
        nseg = max(1, int(math.ceil(L / 1.6)))
        yaw = math.atan2(bz_ - az_, bx_ - ax_)
        for k in range(nseg):
            t0, t1 = k / float(nseg), (k + 1) / float(nseg)
            x0, z0 = ax_ + (bx_ - ax_) * t0, az_ + (bz_ - az_) * t0
            x1, z1 = ax_ + (bx_ - ax_) * t1, az_ + (bz_ - az_) * t1
            xm, zm = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            if not is_clear_of_asphalt(sc, xm, zm, pad=0.55):
                continue
            gy0 = sample_ground_y(sc.fsb, x0, z0)
            gy1 = sample_ground_y(sc.fsb, x1, z1)
            gym = sample_ground_y(sc.fsb, xm, zm)
            seg_l = math.hypot(x1 - x0, z1 - z0)
            # Top & bottom rail
            add_oriented_bar(sc, xm, gym + height - 0.12, zm, yaw, seg_l + 0.08, 0.05, 0.08, mat)
            add_oriented_bar(sc, xm, gym + 0.30, zm, yaw, seg_l + 0.08, 0.05, 0.08, mat)
            # End posts
            for px_, pz_, gy_p in ((x0, z0, gy0), (x1, z1, gy1)):
                add_world_box(sc, px_ - 0.055, gy_p - 0.35, pz_ - 0.055, px_ + 0.055, gy_p + height + 0.10, pz_ + 0.055, mat)
            # Picket slats
            n_pk = max(2, int(round(seg_l / 0.28)))
            for pk in range(1, n_pk):
                u = seg_l * pk / float(n_pk)
                px_ = x0 + (x1 - x0) * pk / float(n_pk)
                pz_ = z0 + (z1 - z0) * pk / float(n_pk)
                gy_p = gym
                add_oriented_bar(sc, px_, gy_p + height * 0.52, pz_, yaw + math.pi * 0.5, 0.07, 0.025, height - 0.05, mat)


def add_wooden_notice_board(sc, cx, cz, yaw_deg=0.0, title="MAERCHENVIERTEL"):
    """Timber village bulletin board with pitched slate rooflet."""
    if not is_clear_of_asphalt(sc, cx, cz, pad=0.75):
        return False
    gy = sample_ground_y(sc.fsb, cx, cz)
    yaw = math.radians(yaw_deg)
    ca, sa = math.cos(yaw), math.sin(yaw)
    for sx_ in (-0.72, 0.72):
        px_ = cx + ca * sx_
        pz_ = cz - sa * sx_
        add_world_box(sc, px_ - 0.06, gy - 0.35, pz_ - 0.06, px_ + 0.06, gy + 2.05, pz_ + 0.06, "TimberFrameDarkDE")
    add_oriented_bar(sc, cx, gy + 1.45, cz, yaw, 1.56, 0.10, 0.92, "TimberFrameWarmDE")
    add_oriented_bar(sc, cx, gy + 1.45, cz + 0.06, yaw, 1.32, 0.06, 0.70, "WhiteFrameDE")
    add_oriented_bar(sc, cx, gy + 2.12, cz, yaw, 1.86, 0.52, 0.09, "roof_slate_de")
    try:
        skey = sc.mat_bank.make_shop_sign_tex(title, bg_rgb=(58, 42, 28), fg_rgb=(244, 232, 204))
        add_oriented_bar(sc, cx, gy + 1.86, cz + 0.08, yaw, 1.30, 0.06, 0.26, skey)
    except Exception:
        pass
    return True
GLOBAL_PLACED_TREES = []
FRIEDHOF_STONES = []


def densify_polyline(pts_xz, step=1.0):
    """Subdivide a polyline at <= `step` metres so curbs/sidewalks have smooth 1m-scale profiles."""
    out = []
    step = max(0.05, float(step))
    for i in range(len(pts_xz) - 1):
        ax, az = float(pts_xz[i][0]), float(pts_xz[i][1])
        bx, bz = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        d = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(d / step)))
        for k in range(n):
            t = k / float(n)
            out.append((ax + (bx - ax) * t, az + (bz - az) * t))
    out.append((float(pts_xz[-1][0]), float(pts_xz[-1][1])))
    return out


def add_crosswalk_rm(scene, p0, p1, width=3.0, style="zebra"):
    """Flush RM_WhiteStripeDE zebra crossing pinned exactly +0.018 m over live asphalt.

    Uses an `RM_*` road-marking decal material (audit-verified 0.005..0.040 m lift range)
    so stripes are never dropped, never trigger opaque road_hits/levitation, and stay
    fully intact flush with the FSB road surface.
    """
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.5:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    bar_w_u = 0.50
    gap_u = 0.50
    margin_u = max(0.3, (L - 5.0) * 0.2)
    usable_u = max(0.5, L - 2.0 * margin_u)
    n_bars = max(3, int(usable_u / (bar_w_u + gap_u)))
    pitch_u = usable_u / n_bars
    for b in range(n_bars):
        uc = margin_u + (b + 0.5) * pitch_u
        ua = max(0.02, uc - bar_w_u * 0.5)
        ub = min(L - 0.02, uc + bar_w_u * 0.5)
        va, vb = -W * 0.5, W * 0.5
        corners = (
            (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
            (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
            (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
            (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va),
        )
        l_pts = []
        for wx, wz in corners:
            wy = sample_road_or_ground_y_safe(scene.fsb, wx, wz) + 0.018
            l_pts.append(scene.to_local(wx, wy, wz))
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        e1x = l_pts[1][0] - l_pts[0][0]
        e1y = l_pts[1][1] - l_pts[0][1]
        e2x = l_pts[3][0] - l_pts[0][0]
        e2y = l_pts[3][1] - l_pts[0][1]
        if e1x * e2y - e1y * e2x < 0.0:
            l_pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        idxs = [scene.mesh.add_vert(*p) for p in l_pts]
        scene.mesh.add_face(idxs, "RM_WhiteStripeDE", uvs=list(uvs), smooth=False)


SV_CAM_EXCLUSION = (
    (4945.7, -3546.9), (4846.2, -3199.2), (4732.2, -3562.2), (4764.0, -3608.0),
    (5131.7, -3588.1), (4651.7, -3617.3), (4695.4, -3704.3), (5289.8, -3405.6),
    (4684.6, -3708.3), (4500.0, -3500.0),
)


def scatter_trees(scene, gt, footprints, n_target, xmin, xmax, zmin, zmax, seed=42,
                  species=("linden", "linden", "oak", "birch"), min_dist=12.0, center_pref=None):
    rng = random.Random(seed)
    placed = []
    tries = 0
    max_tries = n_target * 45
    if center_pref:
        pxc, pzc, pr = center_pref
    while len(placed) < n_target and tries < max_tries:
        tries += 1
        if center_pref and tries % 3 == 0:
            ang = rng.uniform(0, 2 * math.pi)
            rr = pr * math.sqrt(rng.random())
            tx = pxc + math.cos(ang) * rr
            tz = pzc + math.sin(ang) * rr
        else:
            tx = rng.uniform(xmin, xmax)
            tz = rng.uniform(zmin, zmax)
        if not (xmin <= tx <= xmax and zmin <= tz <= zmax):
            continue
        if any(math.hypot(tx - cx_, tz - cz_) < 14.0 for cx_, cz_ in SV_CAM_EXCLUSION):
            continue
        if not is_clear_of_asphalt(scene, tx, tz, pad=1.3):
            continue
        if not is_clear_of_buildings(tx, tz, footprints, margin=4.8):
            continue
        if any(math.hypot(tx - px, tz - pz) < min_dist for px, pz in placed):
            continue
        if any(math.hypot(tx - px, tz - pz) < 10.5 for px, pz in GLOBAL_PLACED_TREES):
            continue
        if any(math.hypot(tx - px, tz - pz) < 2.6 for px, pz in FRIEDHOF_STONES):
            continue
        sp = species[len(placed) % len(species)]
        sc = round(rng.uniform(0.78, 1.08), 2)
        yaw = round(rng.uniform(0.0, 360.0), 1)
        scene.add_tree((tx, tz), species=sp, scale=sc, yaw_deg=yaw)
        placed.append((tx, tz))
        GLOBAL_PLACED_TREES.append((tx, tz))
    return placed


def is_clear_of_buildings(wx, wz, footprints, margin=5.0):
    for cx, cz, r in footprints:
        if math.hypot(wx - cx, wz - cz) < r + margin:
            return False
    return True


def build_footprints_list(specs):
    fp_list = []
    for b in specs:
        cx, cz = b["cx"], b["cz"]
        r = math.sqrt(max(b.get("area_m2") or 16.0, 9.0) / math.pi)
        fp_list.append((cx, cz, r + 1.6))
    return fp_list


# ---------------------------------------------------------------------------
# Physics cleanup: road-hit face prune + levitation anchor (safety net)
# ---------------------------------------------------------------------------
def _is_curb_lower(ml):
    if "rm_" in ml or ml.startswith("rm"):
        return False
    return any(k in ml for k in ("curb", "kerb", "bordstein", "gutter"))


def _is_rm_lower(ml):
    return ml.startswith("rm_") or "_rm_" in ml


def finalize_clean_physics(scene):
    """Prune any face with opaque vertices intruding into GM_ASPHALT and anchor floating props."""
    fsb = scene.fsb
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    verts = scene.mesh.verts

    def wv(vi):
        lx, ly, lz = verts[vi]
        return (lx + ax, lz + ay, az - ly)

    asph_cache = {}

    def v_asph(vi):
        r = asph_cache.get(vi)
        if r is not None:
            return r
        wx, wy, wz = wv(vi)
        hit = False
        ry = 0.0
        hits = fsb.hits_at(wx, wz)
        ays = [y for m, y, _ in hits if m == kbk.GM_ASPHALT]
        if ays:
            hit = True
            ry = max(ays)
        res = (hit, ry)
        asph_cache[vi] = res
        return res

    new_faces = []
    new_mats = []
    new_uvs = []
    new_smooth = []
    dropped = 0
    for fi, f in enumerate(scene.mesh.faces):
        mname = scene.mesh.face_mats[fi]
        ml = str(mname).lower()
        if _is_rm_lower(ml) or ml.startswith("fs_drivable") or "fs_drivable" in ml:
            new_faces.append(f)
            new_mats.append(mname)
            new_uvs.append(scene.mesh.face_uvs[fi])
            new_smooth.append(scene.mesh.face_smooth[fi])
            continue
        keep = True
        for vi in f:
            has_a, ry = v_asph(vi)
            if not has_a:
                continue
            wx, wy, wz = wv(vi)
            dy = wy - ry
            if _is_curb_lower(ml) and 0.0 <= dy <= 0.30:
                continue
            if -0.35 <= dy < 5.20:
                keep = False
                break
        if keep:
            new_faces.append(f)
            new_mats.append(mname)
            new_uvs.append(scene.mesh.face_uvs[fi])
            new_smooth.append(scene.mesh.face_smooth[fi])
        else:
            dropped += 1
    scene.mesh.faces = new_faces
    scene.mesh.face_mats = new_mats
    scene.mesh.face_uvs = new_uvs
    scene.mesh.face_smooth = new_smooth
    print(f"  [finalize] {scene.name}: dropped {dropped} road-hit faces (remaining {len(new_faces)})")

    # --- 2) Levitation anchor pass ---
    verts = scene.mesh.verts
    nv = len(verts)
    if nv == 0:
        return
    parent = list(range(nv))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for f in scene.mesh.faces:
        a = f[0]
        for b in f[1:]:
            union(a, b)
    inv = 1.0 / 0.20
    bins = {}
    for i in range(nv):
        p = verts[i]
        key = (int(round(p[0] * inv)), int(round(p[1] * inv)), int(round(p[2] * inv)))
        prev = bins.get(key)
        if prev is None:
            bins[key] = i
        else:
            union(i, prev)
    comp_verts = {}
    for i in range(nv):
        r = find(i)
        comp_verts.setdefault(r, []).append(i)

    v_mat = {}
    for fi, f in enumerate(scene.mesh.faces):
        mn = scene.mesh.face_mats[fi]
        for vi in f:
            if vi not in v_mat:
                v_mat[vi] = mn

    comp_sum = {}
    for r, vids in comp_verts.items():
        if len(vids) < 3:
            continue
        lxs = [verts[i][0] for i in vids]
        lys = [verts[i][1] for i in vids]
        lzs = [verts[i][2] for i in vids]
        lo_y = min(lzs)
        hi_y = max(lzs)
        span_xz = max(max(lxs) - min(lxs), max(lys) - min(lys))
        comp_h = hi_y - lo_y
        wlo_x = min(lxs) + ax; whi_x = max(lxs) + ax
        wlo_z = az - max(lys); whi_z = az - min(lys)
        bottom_y = lo_y + ay
        ws = [wv(i) for i in vids[::max(1, len(vids) // 10)]]
        gvals = [fsb.surface_y(x, z, mode="max_ground") for x, _, z in ws]
        gmin = min(gvals) if gvals else fsb.hgt_at(wlo_x, wlo_z)
        gap = bottom_y - gmin
        comp_sum[r] = {
            "vids": vids, "lo_x": wlo_x, "hi_x": whi_x, "lo_z": wlo_z, "hi_z": whi_z,
            "bottom_y": bottom_y, "top_y": hi_y + ay, "comp_h": comp_h,
            "span_xz": span_xz, "gmin": gmin, "gap": gap,
        }
    grounded_structs = [
        cs for cs in comp_sum.values()
        if cs["gap"] <= 0.30 and len(cs["vids"]) >= 20 and cs["span_xz"] >= 1.5
    ]
    grounded_poles = [
        cs for cs in comp_sum.values()
        if cs["gap"] <= 0.25 and cs["comp_h"] >= 2.0 and cs["span_xz"] <= 0.9
    ]

    anchored = 0
    for r, cs in comp_sum.items():
        vids = cs["vids"]
        if cs["gap"] <= 0.04:
            continue
        lo_idx = min(vids, key=lambda i: verts[i][2])
        bottom_y = cs["bottom_y"]
        top_y = cs["top_y"]
        gmin = cs["gmin"]
        comp_h = cs["comp_h"]
        span_xz = cs["span_xz"]
        lo_x, hi_x, lo_z, hi_z = cs["lo_x"], cs["hi_x"], cs["lo_z"], cs["hi_z"]
        mats = set(v_mat.get(i, "") for i in vids[:20])
        mstr = " ".join(mats).lower()
        if any(k in mstr for k in ("catenary", "wire", "cable", "hoist")):
            continue
        if span_xz > 8.0:
            continue
        if comp_h < 0.35 and span_xz > 4.0 and len(vids) < 400:
            continue
        pole_supported = False
        if comp_h < 3.0 and span_xz < 3.0 and cs["gap"] > 0.20:
            for ps in grounded_poles:
                ox = min(hi_x + 0.85, ps["hi_x"]) - max(lo_x - 0.85, ps["lo_x"])
                oz = min(hi_z + 0.85, ps["hi_z"]) - max(lo_z - 0.85, ps["lo_z"])
                if ox > 0 and oz > 0 and ps["top_y"] >= bottom_y - 1.0 and ps["bottom_y"] <= bottom_y + 0.5:
                    pole_supported = True
                    break
        building_attached = False
        if not pole_supported and cs["gap"] > 0.20:
            for st in grounded_structs:
                ox = min(hi_x + 0.85, st["hi_x"]) - max(lo_x - 0.85, st["lo_x"])
                oz = min(hi_z + 0.85, st["hi_z"]) - max(lo_z - 0.85, st["lo_z"])
                if ox <= 0 or oz <= 0:
                    continue
                if st["bottom_y"] <= top_y + 0.85 and st["top_y"] >= bottom_y - 0.85:
                    building_attached = True
                    break
                cx_c, cz_c = 0.5 * (lo_x + hi_x), 0.5 * (lo_z + hi_z)
                if st["lo_x"] <= cx_c <= st["hi_x"] and st["lo_z"] <= cz_c <= st["hi_z"]:
                    building_attached = True
                    break
        if pole_supported or building_attached:
            continue
        wx0, wy0, wz0 = wv(lo_idx)
        ax_x, ax_z = wx0, wz0
        if is_asphalt(fsb, ax_x, ax_z):
            cx_w = sum(wv(i)[0] for i in vids) / len(vids)
            cz_w = sum(wv(i)[2] for i in vids) / len(vids)
            for fac_k in (0.25, 0.5, 0.75, 1.0, 1.4, 1.9):
                tx = wx0 + (cx_w - wx0) * fac_k
                tz = wz0 + (cz_w - wz0) * fac_k
                if not is_asphalt(fsb, tx, tz):
                    ax_x, ax_z = tx, tz
                    break
        mat_a = v_mat.get(lo_idx, "plinth_dark_de")
        if _is_rm_lower(mat_a.lower()):
            mat_a = "plinth_dark_de"
        y_bot = gmin - 0.45
        w_ = 0.08
        tx_c, tz_c = (ax_x, ax_z) if is_asphalt(fsb, wx0, wz0) else (wx0, wz0)
        if is_asphalt(fsb, tx_c, tz_c) or is_asphalt(fsb, ax_x, ax_z):
            continue
        c_top = [
            (tx_c - w_, bottom_y, tz_c - w_), (tx_c + w_, bottom_y, tz_c - w_),
            (tx_c + w_, bottom_y, tz_c + w_), (tx_c - w_, bottom_y, tz_c + w_),
        ]
        c_bot = [
            (ax_x - w_, y_bot, ax_z - w_), (ax_x + w_, y_bot, ax_z - w_),
            (ax_x + w_, y_bot, az if False else ax_z + w_), (ax_x - w_, y_bot, ax_z + w_),
        ]
        lt = [scene.to_local(*p) for p in c_top]
        lb = [scene.to_local(*p) for p in c_bot]
        for k in range(4):
            jn = (k + 1) % 4
            a_, b_, c_, d_ = lb[k], lb[jn], lt[jn], lt[k]
            idxs = [scene.mesh.add_vert(*p) for p in (a_, b_, c_, d_)]
            scene.mesh.add_face(idxs, mat_a, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        anchored += 1
    print(f"  [finalize] {scene.name}: anchored {anchored} levitating components")


# ---------------------------------------------------------------------------
# Export helper — ZERO global Decimate! Facades stay 100% crisp.
# ---------------------------------------------------------------------------
def export_scene(scene, out_glb, max_mib=2.20):
    import bpy
    import baunatal_core_fsb_utils as fsu
    for bld in scene.building_records:
        bld.flush_faces()
    finalize_clean_physics(scene)
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    print(f"  [build] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {scene.mesh.triangle_count()} tris (NO decimate)")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_image_format="AUTO", export_apply=True,
    )
    last_err = None
    for jq, max_op in ((78, 448), (72, 384), (66, 384), (60, 320), (54, 320), (48, 256), (42, 256), (36, 256), (32, 192)):
        try:
            o, f = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            print(f"  [build] compacted {os.path.basename(out_glb)}: {f / 1048576.0:.3f} MiB (jq={jq}, side={max_op})")
            break
        except AssertionError as e:
            last_err = e
            continue
    if last_err is not None:
        raise last_err
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    return obj


# ---------------------------------------------------------------------------
# 17 balanced, strictly disjoint sub-blocks inside bbox [4400,5400,-3700,-3050]
# Every GLB kept <= 2.15 MiB (well under 2.20 MiB limit).
# ---------------------------------------------------------------------------
BLOCKS = [
    # (key, id, name, anchor, radius, box (xmin,xmax,zmin,zmax))
    ("sw_south", "ks048_sw_maerchenviertel_south",
     "KS-048 SW Maerchenviertel South Fachwerk Village & Schreinerei",
     (4460.0, -3642.0), 380.0, (4400.5, 4520.5, -3699.5, -3585.5)),
    ("sw_north", "ks048_sw_maerchenviertel_north",
     "KS-048 SW Maerchenviertel North Fachwerk Houses & Alte Wagnerei",
     (4460.0, -3542.0), 380.0, (4400.5, 4520.5, -3584.5, -3501.5)),
    ("w_center", "ks048_w_zentrum_maerchenplatz",
     "KS-048 West Central Maerchenplatz & Bruder-Grimm Strasse",
     (4460.0, -3380.0), 400.0, (4400.5, 4520.5, -3500.5, -3261.5)),
    ("nw_res", "ks048_nw_residential_schuetzenhof",
     "KS-048 NW Residential Hillside & Bruder-Grimm Strasse West",
     (4460.0, -3155.0), 400.0, (4400.5, 4520.5, -3260.5, -3050.5)),
    ("b3_sparkasse", "ks048_b3_frankfurter_sparkasse",
     "KS-048 Frankfurter Strasse B3 South Sparkasse Corner",
     (4630.0, -3658.0), 380.0, (4520.5, 4740.5, -3699.5, -3615.5)),
    ("b3_fronhof_west", "ks048_b3_fronhof_west_residential",
     "KS-048 Frankfurter Strasse B3 Fronhof West Residential & Shops",
     (4575.0, -3575.0), 350.0, (4520.5, 4625.5, -3614.5, -3534.5)),
    ("b3_awo_north", "ks048_b3_awo_altenzentrum",
     "KS-048 Frankfurter Strasse B3 AWO-Altenzentrum & Retail Curve",
     (4684.0, -3575.0), 380.0, (4626.5, 4740.5, -3614.5, -3534.5)),
    ("b3_curve_north", "ks048_b3_frankfurter_curve_north",
     "KS-048 Frankfurter Strasse Curve North Retail & Mixed Row",
     (4630.0, -3518.0), 360.0, (4520.5, 4740.5, -3533.5, -3501.5)),
    ("mitte_kirche", "ks048_mitte_matthaeuskirche",
     "KS-048 Mitte South Matthaeuskirche & Kirchplatz",
     (4630.0, -3458.0), 380.0, (4520.5, 4740.5, -3500.5, -3415.5)),
    ("mf_south", "ks048_mitte_friedhof_south",
     "KS-048 Mitte Friedhof South Entrance, Paths & Wayside Cross",
     (4630.0, -3388.0), 360.0, (4520.5, 4740.5, -3414.5, -3361.5)),
    ("mf_north", "ks048_mitte_friedhofskapelle",
     "KS-048 Mitte Friedhofskapelle Niederzwehren & Kirchhof",
     (4695.0, -3310.0), 360.0, (4520.5, 4740.5, -3360.5, -3261.5)),
    ("north_res", "ks048_north_perlengasse_leimenkaute",
     "KS-048 North Central Perlengasse & Leimenkaute",
     (4630.0, -3155.0), 400.0, (4520.5, 4740.5, -3260.5, -3050.5)),
    ("ost_grunnel_w", "ks048_ost_grunnelbach_west",
     "KS-048 East Grunnelbach Valley, Footbridge & Culvert",
     (4845.0, -3600.0), 360.0, (4740.5, 4948.5, -3699.5, -3501.5)),
    ("ost_wehr_e", "ks048_ost_south_feuerwehr",
     "KS-048 East South Freiwillige Feuerwehr & Grunnelbach East",
     (5175.0, -3600.0), 400.0, (4949.5, 5399.5, -3699.5, -3501.5)),
    ("ost_gewerbe_w", "ks048_ost_gewerbe_west",
     "KS-048 East Central Gewerbegebiet West & Unternehmenspark",
     (4870.0, -3380.0), 400.0, (4740.5, 4999.5, -3500.5, -3261.5)),
    ("ost_schaumann_e", "ks048_ost_schaumann_east",
     "KS-048 East Central Moebel Schaumann & Gewerbegebiet East",
     (5200.0, -3380.0), 440.0, (5000.5, 5399.5, -3500.5, -3261.5)),
    ("ost_north", "ks048_ost_north_moschee_lighthouse",
     "KS-048 East North Mahmud Moschee, Lighthouse & foliert.de",
     (5030.0, -3120.0), 460.0, (4740.5, 5399.5, -3260.5, -3050.5)),
]


def assign_block(cx, cz):
    if cx < 4520.5:
        if cz < -3585.0:
            return 0   # sw_south
        if cz < -3501.0:
            return 1   # sw_north
        if cz < -3261.0:
            return 2   # w_center
        return 3       # nw_res
    if cx < 4741.0:
        if cz < -3615.5:
            return 4   # b3_sparkasse
        if cz < -3534.5:
            return 5 if cx < 4626.0 else 6   # b3_fronhof_west / b3_awo_north
        if cz < -3501.0:
            return 7   # b3_curve_north
        if cz < -3415.5:
            return 8   # mitte_kirche
        if cz < -3361.5:
            return 9   # mf_south
        if cz < -3261.0:
            return 10  # mf_north
        return 11      # north_res
    if cz < -3501.0:
        return 12 if cx < 4949.0 else 13     # ost_grunnel_w / ost_wehr_e
    if cz < -3261.0:
        return 14 if cx < 5000.0 else 15     # ost_gewerbe_w / ost_schaumann_e
    return 16                                # ost_north


def main():
    t_start = time.time()
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    tiles = sec["tiles"]
    buildings = dedup_gt_buildings(gt["buildings"])
    print(f"[KS-048] dedup buildings: {len(gt.get("buildings", []))} -> {len(buildings)}")
    fsb = gt["fsb"]

    groups = [[] for _ in BLOCKS]
    for b in buildings:
        groups[assign_block(b["cx"], b["cz"])].append(b)
    print(f"[KS-048] 17-block partition: " + ", ".join(f"{BLOCKS[i][0]}={len(groups[i])}" for i in range(len(BLOCKS))))

    scene_specs = []
    manifest = {"blocks": [], "trees": []}

    for bi, (key, bid, bname, anchor, radius, box) in enumerate(BLOCKS):
        t0 = time.time()
        sc = MapScene(name=bid, tiles=tiles, anchor_xz=anchor, radius=radius)
        register_extra_mats(sc)
        sub_blds = groups[bi]
        xmin, xmax, zmin, zmax = box
        print(f"[KS-048] Building {bid} ({len(sub_blds)} bldgs)...")

        built_blds = []
        hero_refs = {}
        for idx, b in enumerate(sub_blds):
            # Attach nearby named OSM shop frontages to matching building polygons
            for shop_nm, sx_, sz_ in (
                ("BAECKEREI SCHAUMBURG", 4421.15, -3334.45),
                ("E. HEUBLEIN", 4424.80, -3285.63),
            ):
                if not b.get("shop_name") and math.hypot(b["cx"] - sx_, b["cz"] - sz_) < 9.0:
                    b = dict(b)
                    b["shop_name"] = shop_nm
            nm = (b.get("name") or "")
            # Dedicated bespoke builders for hero landmarks
            if "AWO-Altenzentrum" in nm:
                # Replaced by faithful 3-wing articulated AWO complex built below
                continue
            if "Matthaeuskirche" in nm:
                bh = build_lod2_building(sc, b, idx, key, budget_tier="hero")
                if bh is not None:
                    built_blds.append((b, bh))
                    tx, tz = build_matthaeuskirche_hero(sc, bh, b)
                    print(f"  [hero] Matthaeuskirche nave+tower at ({tx:.1f},{tz:.1f})")
                continue
            # Detect Sparkasse corner building at (4687.2, -3651.7) with h=15.33, area~212
            if abs(b["cx"] - 4687.2) < 3.0 and abs(b["cz"] + 3651.7) < 3.0 and 200 < (b.get("area_m2") or 0) < 230:
                bh = build_lod2_building(sc, b, idx, key, budget_tier="hero")
                if bh is not None:
                    built_blds.append((b, bh))
                    hero_refs["sparkasse"] = bh
                continue
            if "Mahmud Moschee" in nm:
                bh = build_lod2_building(sc, b, idx, key, budget_tier="hero")
                if bh is not None:
                    built_blds.append((b, bh))
                    add_mahmud_moschee(sc, bh)
                    print("  [hero] Mahmud Moschee dome + minaret built")
                continue
            if "Friedhofskapelle" in nm:
                bh = build_lod2_building(sc, b, idx, key, budget_tier="hero")
                if bh is not None:
                    built_blds.append((b, bh))
                    add_friedhofskapelle(sc, bh)
                    print("  [hero] Friedhofskapelle bell-cot turret built")
                continue
            if "Feuerwehr" in nm:
                bh = build_lod2_building(sc, b, idx, key, budget_tier="hero")
                if bh is not None:
                    built_blds.append((b, bh))
                    add_fire_station_details(sc, bh)
                    print("  [hero] Freiwillige Feuerwehr red bays built")
                continue
            if nm == "Lighthouse":
                bh = build_lod2_building(sc, b, idx, key, budget_tier="hero")
                if bh is not None:
                    built_blds.append((b, bh))
                    add_lighthouse_facade(sc, bh)
                    print("  [hero] Lighthouse modern facade built")
                continue

            # Standard crisp building
            bt = "normal"
            if (
                nm
                or any(k in (b.get("shop_name") or "") for k in ("Schreibstift", "Schick", "Heublein", "Schaumburg", "BAECKEREI", "HEUBLEIN"))
                or (b.get("area_m2") or 0) >= 240.0
                or (b.get("height_m") or 0) >= 12.5
            ):
                bt = "hero"
            bh = build_lod2_building(sc, b, idx, key, budget_tier=bt)
            if bh is not None:
                built_blds.append((b, bh))

        # Apply bespoke white Sparkasse treatments if detected
        if "sparkasse" in hero_refs:
            build_sparkasse_corner(sc, hero_refs["sparkasse"], None)
            print("  [hero] Sparkasse white modernist corner building enhanced")
            try:
                add_named_facade_sign(sc, hero_refs["sparkasse"], "SPARKASSE KASSEL", bg_rgb=(198, 26, 32), fg_rgb=(255, 255, 255),
                                      sign_h=0.66, max_w=5.2, y_above=0.05, d_out=0.22, style="illuminated")
            except Exception:
                pass
        # Compact display/sign frontage for 1-floor named florist building (E. Heublein)
        for b_s, bh_s in built_blds:
            if (b_s.get("shop_name") or "").upper().startswith("E. HEUBLEIN") and bh_s.floors <= 1:
                add_small_shop_display(sc, bh_s, "E. HEUBLEIN FLORISTIK", bg_rgb=(26, 86, 48), fg_rgb=(250, 248, 240))

        # ------ Cycle 5 named landmark & local business facade signage ------
        for b_s, bh_s in built_blds:
            sid_ = str(b_s.get("id", ""))
            nm_ = b_s.get("name") or ""
            sh_ = b_s.get("shop_name") or ""
            if sid_ == "way/316250070":
                add_named_facade_sign(sc, bh_s, "MOEBEL SCHAUMANN", bg_rgb=(184, 32, 28), fg_rgb=(255, 255, 255), sign_h=0.95, max_w=9.5, style="illuminated")
            elif sid_ == "way/310015241":
                add_named_facade_sign(sc, bh_s, "MAHMUD MOSCHEE", bg_rgb=(18, 92, 62), fg_rgb=(250, 248, 240), sign_h=0.72, max_w=4.8, style="gilt")
            elif sid_ == "way/310854043":
                add_named_facade_sign(sc, bh_s, "LIGHTHOUSE", bg_rgb=(32, 42, 56), fg_rgb=(246, 244, 236), sign_h=0.70, max_w=5.4, style="illuminated")
            elif sid_ == "way/606428491":
                add_named_facade_sign(sc, bh_s, "FOLIERT.DE", bg_rgb=(22, 28, 36), fg_rgb=(240, 248, 250), sign_h=0.68, max_w=5.2, style="illuminated")
            elif sid_ == "way/312446516":
                add_named_facade_sign(sc, bh_s, "FRIEDHOFSKAPELLE NIEDERZWEHREN", bg_rgb=(54, 48, 42), fg_rgb=(244, 236, 216), sign_h=0.58, max_w=4.6, style="gilt")
            elif sid_ == "way/295293093":
                # Red FEUERWEHR sign already built by add_fire_station_details
                pass
            elif sid_ == "way/44022391":
                pass
            elif "Selbert" in nm_ or sid_ == "Building_DEHE06180000K77D":
                if sid_ != "Building_DEHE06180000K77D":  # K77D is bespoke CAFE ELISABETH
                    add_named_facade_sign(sc, bh_s, "ELISABETH-SELBERT-HAUS", bg_rgb=(34, 74, 112), fg_rgb=(248, 246, 238), sign_h=0.62, max_w=6.0)
            elif sid_ == "Building_DEHE06180000K70w":
                pass  # Sparkasse corner has bespoke sign
            elif sh_.lower() == "schreibstift":
                add_named_facade_sign(sc, bh_s, "SCHREIBSTIFT KASSEL", bg_rgb=(36, 68, 108), fg_rgb=(250, 248, 240), sign_h=0.56, max_w=4.2)
            elif sh_.lower() == "schick":
                add_named_facade_sign(sc, bh_s, "SCHICK", bg_rgb=(148, 34, 34), fg_rgb=(252, 250, 244), sign_h=0.52, max_w=2.8)
            elif "Schaumburg" in sh_ or "BAECKEREI" in sh_:
                add_named_facade_sign(sc, bh_s, "BAECKEREI SCHAUMBURG", bg_rgb=(128, 42, 22), fg_rgb=(252, 246, 230), sign_h=0.58, max_w=5.6, style="illuminated")
            elif "Alte Wagnerei" in nm_:
                add_named_facade_sign(sc, bh_s, "ALTE WAGNEREI", bg_rgb=(64, 42, 24), fg_rgb=(246, 228, 192), sign_h=0.56, max_w=4.0, style="wood")
                add_hausnummer_plaque(sc, bh_s, "7", bg_rgb=(28, 58, 98))
                add_hanging_shop_sign(sc, bh_s, "WAGNEREI", bg_rgb=(64, 42, 24), fg_rgb=(246, 228, 192))
                add_wall_lantern_sconce(sc, bh_s, u_frac=0.18)
                add_door_flower_wreath(sc, bh_s)
            elif "Maerchenhaus 1" in nm_:
                add_named_facade_sign(sc, bh_s, "MAERCHENHAUS 1", bg_rgb=(64, 42, 24), fg_rgb=(246, 228, 192), sign_h=0.50, max_w=3.2, style="wood")
                add_hausnummer_plaque(sc, bh_s, "1", bg_rgb=(28, 58, 98))
                add_hanging_shop_sign(sc, bh_s, "MAERCHEN 1", bg_rgb=(64, 42, 24), fg_rgb=(246, 228, 192))
                add_wall_lantern_sconce(sc, bh_s, u_frac=0.24)
                add_door_flower_wreath(sc, bh_s)
            elif "Maerchenhaus 2" in nm_:
                add_named_facade_sign(sc, bh_s, "MAERCHENHAUS 2", bg_rgb=(64, 42, 24), fg_rgb=(246, 228, 192), sign_h=0.46, max_w=2.8, style="wood")
                add_hausnummer_plaque(sc, bh_s, "2", bg_rgb=(28, 58, 98))
                add_wall_lantern_sconce(sc, bh_s, u_frac=0.22)
                add_door_flower_wreath(sc, bh_s)
            elif "Kleinstes Haus" in nm_:
                add_named_facade_sign(sc, bh_s, "KLEINSTES HAUS", bg_rgb=(64, 42, 24), fg_rgb=(246, 228, 192), sign_h=0.44, max_w=2.8, style="wood")
                add_hausnummer_plaque(sc, bh_s, "3", bg_rgb=(28, 58, 98))
                add_wall_lantern_sconce(sc, bh_s, u_frac=0.25)
                add_door_flower_wreath(sc, bh_s)
            elif "Schreinerei Bechstedt" in nm_:
                add_named_facade_sign(sc, bh_s, "SCHREINEREI BECHSTEDT", bg_rgb=(58, 40, 26), fg_rgb=(244, 232, 204), sign_h=0.48, max_w=3.8, style="wood")
                add_hausnummer_plaque(sc, bh_s, "14", bg_rgb=(28, 58, 98))
                add_hanging_shop_sign(sc, bh_s, "SCHREINEREI", bg_rgb=(58, 40, 26), fg_rgb=(244, 232, 204))
                add_wall_lantern_sconce(sc, bh_s, u_frac=0.20)
                add_door_flower_wreath(sc, bh_s)

        # Cycle 4/5: Faithful multi-wing AWO-Altenzentrum complex (b3_awo_north)
        if key == "b3_awo_north":
            awo_handles = build_awo_altenzentrum(sc, None)
            print(f"  [hero] AWO-Altenzentrum 3-wing articulated complex built ({len(awo_handles)} wings)")
        # Bespoke Frankfurter Strasse curve street-level retail frontages (sparkasse, awo, curve_n, fronhof_west)
        if key in ("b3_sparkasse", "b3_awo_north", "b3_curve_north", "b3_fronhof_west"):
            retail_n = 0
            for b_s, bh_s in built_blds:
                if add_corridor_retail_detail(sc, bh_s, str(b_s.get("id", ""))):
                    retail_n += 1
            print(f"  [hero] bespoke Frankfurter Str. ({key}) retail frontages added on {retail_n} corridor buildings")

        # Cycle 5: verified flat asphalt-free parked cars per block
        car_list = PARKED_CARS_BY_BLOCK.get(key, [])
        car_n = 0
        for cx_c, cz_c, yw_c, st_c, col_c in car_list:
            if is_clear_of_asphalt(sc, cx_c, cz_c, pad=0.55):
                gy_c = min(sample_ground_y(sc.fsb, cx_c + ox, cz_c + oz) for ox, oz in ((0, 0), (0.9, 0), (-0.9, 0), (0, 1.1), (0, -1.1)))
                try:
                    sc.add_parked_car((cx_c, cz_c), yw_c, style=st_c, color=col_c, base_y_override=gy_c - 0.006)
                    car_n += 1
                except Exception as e:
                    print(f"  car skip ({cx_c},{cz_c}): {e}")
        if car_n:
            print(f"  [cars] {key}: placed {car_n} parked German vehicles")

        footprints = build_footprints_list(sub_blds)

        # Cycle 6: hillside residential micro-life (hedges, German mailboxes, concrete driveways, shutters)
        if key in ("nw_res", "north_res", "b3_fronhof_west", "ost_gewerbe_w", "ost_north", "w_center", "sw_south"):
            micro_n = 0
            for idx_h, (b_h, bh_h) in enumerate(built_blds):
                micro_n += add_house_micro_life(sc, b_h, bh_h, idx_h, key, footprints)
            print(f"  [hillside] {key}: {micro_n} micro-life upgrades (hedges/mailboxes/driveways)")

        # ---------------- Block-specific landmark streetscape ----------------
        if key == "sw_south":
            # Historic Märchenviertel south: richer Fachwerk village framing, Schreinerei Bechstedt,
            # sidewalk/curb along Bruder-Grimm-Str., village well, picket fences, lanterns, hedges, trees
            fachwerk_count = 0
            for idx, (b, bh) in enumerate(built_blds):
                nm = (b.get("name") or "").lower()
                is_named = any(k in nm for k in ("maerchen", "wagnerei", "kleinstes", "schreinerei"))
                is_hist = bool(b.get("historic")) or bool((b.get("tags") or {}).get("historic"))
                btype_l = (b.get("building_type") or "").lower()
                old_house = (btype_l in ("yes", "house", "detached", "semidetached_house") and (b.get("area_m2") or 0) <= 190)
                if is_named or ((is_hist or old_house) and idx % 2 == 0 and fachwerk_count < 16):
                    add_fachwerk_details(sc, bh, seed=idx * 31 + 7)
                    fachwerk_count += 1
            print(f"  [hero] Fachwerk timber detailing on {fachwerk_count} Maerchenviertel South houses")
            sw_bruder_s = [(4408.0, -3672.0), (4416.0, -3620.0), (4422.0, -3588.0)]
            add_sidewalk_with_returns(sc, sw_bruder_s, side=+1, width=2.6, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            sc.add_lamp_row(sw_bruder_s, spacing=24.0, height=8.0)
            add_hedge_custom(sc, [(4450, -3592), (4472, -3595), (4492, -3598)], height=1.0, width=0.8, seed=12)
            add_picket_fence(sc, [(4458.0, -3588.0), (4468.0, -3590.0)], height=0.88)
            add_picket_fence(sc, [(4418.0, -3640.0), (4426.0, -3636.0)], height=0.90)
            add_picket_fence(sc, [(4460.0, -3668.0), (4472.0, -3670.0)], height=0.90)
            add_village_well(sc, 4458.0, -3589.0)
            add_street_name_sign(sc, 4410.5, -3640.0, "MAERCHENWEG", yaw_deg=10.0)
            # Cycle 8: Maerchenviertel wooden flower hand-cart near village well & rustic climbing garden trellises
            add_village_flower_cart(sc, 4463.5, -3586.5, yaw_deg=22.0)
            # Cycle 12: carved wooden MAERCHENWEG street board near village well + 2 more Fachwerk wall sconces
            if is_clear_of_asphalt(sc, 4449.5, -3582.5, pad=0.8):
                add_wooden_notice_board(sc, 4449.5, -3582.5, yaw_deg=16.0, title="MAERCHENWEG")
            _sconce_n = 0
            for _bi_s, (_bs, _bhs) in enumerate(built_blds):
                if _bi_s % 3 == 0 and _sconce_n < 2 and not any(k in (_bs.get("name") or "").lower() for k in ("wagnerei", "maerchenhaus", "kleinstes", "schreinerei")):
                    if add_wall_lantern_sconce(sc, _bhs, u_frac=0.22):
                        _sconce_n += 1
            add_garden_trellis(sc, 4468.0, -3587.5, yaw_deg=35.0, height=1.95, width=1.42)
            add_garden_trellis(sc, 4453.5, -3585.5, yaw_deg=15.0, height=1.88, width=1.35)
            # Cycle 9: fence-edge flower trough planters along picket fence near village well
            add_fence_planter(sc, 4461.5, -3587.8, yaw_deg=12.0, length=1.32, flower_mat="FlowerRedDE")
            add_fence_planter(sc, 4465.8, -3588.8, yaw_deg=12.0, length=1.28, flower_mat="FlowerPinkDE")
            # Cycle 10: rustic cartwheel & woodcraft chopping-block display near Schreinerei Bechstedt
            add_cartwheel_woodcraft(sc, 4442.0, -3663.0, yaw_deg=35.0)
            # Cycle 11: carved sandstone lintel tablet on plain commercial facade in sw_south (if present)
            # (handled on named/non-shop buildings below via add_carved_lintel_tablet)
            # Cycle 12: one extra Fachwerk wall lantern sconce in sw_south
            for _bi_s, (_bs, _bhs) in enumerate(built_blds):
                if _bi_s % 4 == 1 and "schreinerei" not in (_bs.get("name") or "").lower():
                    add_wall_lantern_sconce(sc, _bhs, u_frac=0.23)
                    break
            # Cycle 6: warm flowering beds, oak barrel planters & village lantern along Maerchenviertel street edge
            for fb_x, fb_z, fb_yw, fb_mat, fb_sd in (
                (4452.0, -3586.5, 12.0, "FlowerRedDE", 6401),
                (4445.5, -3590.5, 8.0, "FlowerPinkDE", 6402),
                (4420.5, -3638.5, 25.0, "FlowerRedDE", 6403),
                (4462.0, -3671.5, 5.0, "FlowerPinkDE", 6404),
                (4441.0, -3662.0, 80.0, "FlowerYellowDE", 6405),
                (4474.0, -3596.5, 15.0, "FlowerRedDE", 6406),
            ):
                add_flower_bed(sc, fb_x, fb_z, yaw_deg=fb_yw, length=1.75, flower_mat=fb_mat, seed=fb_sd)
            for bp_x, bp_z, bp_yw, bp_mat in ((4455.0, -3591.8, 0.0, "FlowerRedDE"), (4464.5, -3589.2, 30.0, "FlowerPinkDE"), (4416.5, -3641.0, 0.0, "FlowerRedDE")):
                add_barrel_planter(sc, bp_x, bp_z, yaw_deg=bp_yw, flower_mat=bp_mat)
            add_vintage_lantern(sc, 4461.2, -3590.8, height=2.65, yaw_deg=15.0)
            # Cycle 13/14: hanging flower baskets on the Märchenviertel vintage lantern posts
            add_hanging_flower_basket(sc, 4461.2, -3590.8, yaw_deg=15.0, flower_mat="FlowerRedDE")
            # Additional south lantern + yellow flower basket near Schreinerei street corner
            if is_clear_of_asphalt(sc, 4423.5, -3644.5, pad=0.55):
                add_vintage_lantern(sc, 4423.5, -3644.5, height=2.70, yaw_deg=32.0)
                add_hanging_flower_basket(sc, 4423.5, -3644.5, yaw_deg=32.0, flower_mat="FlowerYellowDE")
            scatter_trees(sc, gt, footprints, 10, xmin + 10, xmax - 10, zmin + 10, zmax - 10, seed=481,
                          species=("linden", "oak", "linden", "birch"), min_dist=12.5)

        elif key == "sw_north":
            # Historic Märchenviertel north: Alte Wagnerei, Kleinstes Haus, Märchenhaus 1 & 2,
            # timber notice board, picket fences, sidewalk/curb, lamps, trees
            fachwerk_count = 0
            for idx, (b, bh) in enumerate(built_blds):
                nm = (b.get("name") or "").lower()
                is_named = any(k in nm for k in ("maerchen", "wagnerei", "kleinstes", "schreinerei"))
                is_hist = bool(b.get("historic")) or bool((b.get("tags") or {}).get("historic"))
                btype_l = (b.get("building_type") or "").lower()
                old_house = (btype_l in ("yes", "house", "detached", "semidetached_house") and (b.get("area_m2") or 0) <= 190)
                if is_named or (is_hist or old_house) or idx % 2 == 1:
                    if fachwerk_count < 15:
                        add_fachwerk_details(sc, bh, seed=idx * 31 + 117)
                        fachwerk_count += 1
            print(f"  [hero] Fachwerk timber detailing on {fachwerk_count} Maerchenviertel North houses")
            sw_bruder_n = [(4425.0, -3582.0), (4429.0, -3544.0), (4432.0, -3506.0)]
            add_sidewalk_with_returns(sc, sw_bruder_n, side=+1, width=2.6, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            sc.add_lamp_row(sw_bruder_n, spacing=24.0, height=8.0)
            add_hedge_custom(sc, [(4470, -3520), (4490, -3522), (4508, -3526)], height=1.05, width=0.82, seed=13)
            add_wooden_notice_board(sc, 4429.0, -3505.0, yaw_deg=18.0, title="MAERCHENVIERTEL")
            add_picket_fence(sc, [(4478.0, -3540.0), (4488.0, -3543.0), (4500.0, -3545.0)], height=0.92)
            add_picket_fence(sc, [(4430.0, -3512.0), (4442.0, -3514.0)], height=0.88)
            add_street_name_sign(sc, 4412.0, -3509.0, "BRUEDER-GRIMM-STRASSE", yaw_deg=80.0)
            # Cycle 6: warm flowering beds, oak barrel planters & lantern along Maerchenviertel north street edge
            for fb_x, fb_z, fb_yw, fb_mat, fb_sd in (
                (4433.0, -3508.5, 18.0, "FlowerRedDE", 6411),
                (4445.5, -3512.0, 22.0, "FlowerPinkDE", 6412),
                (4481.5, -3541.0, 14.0, "FlowerRedDE", 6413),
                (4502.5, -3545.0, 12.0, "FlowerYellowDE", 6414),
                (4429.5, -3544.5, 85.0, "FlowerPinkDE", 6415),
                (4496.5, -3572.5, 5.0, "FlowerRedDE", 6416),
            ):
                add_flower_bed(sc, fb_x, fb_z, yaw_deg=fb_yw, length=1.75, flower_mat=fb_mat, seed=fb_sd)
            for bp_x, bp_z, bp_yw, bp_mat in ((4425.5, -3507.5, 0.0, "FlowerRedDE"), (4475.0, -3538.5, 20.0, "FlowerPinkDE")):
                add_barrel_planter(sc, bp_x, bp_z, yaw_deg=bp_yw, flower_mat=bp_mat)
            add_vintage_lantern(sc, 4426.8, -3504.2, height=2.75, yaw_deg=18.0)
            # Cycle 13/14: hanging flower basket on north village lantern + extra lantern & basket by village trough
            add_hanging_flower_basket(sc, 4426.8, -3504.2, yaw_deg=18.0, flower_mat="FlowerPinkDE")
            if is_clear_of_asphalt(sc, 4436.5, -3554.5, pad=0.55):
                add_vintage_lantern(sc, 4436.5, -3554.5, height=2.72, yaw_deg=25.0)
                add_hanging_flower_basket(sc, 4436.5, -3554.5, yaw_deg=25.0, flower_mat="FlowerRedDE")
            # Cycle 13: MAERCHENPLATZ carved wooden direction board near Märchenviertel north entrance
            add_wooden_notice_board(sc, 4436.5, -3504.8, yaw_deg=22.0, title="MAERCHENPLATZ")
            # Cycle 8: Maerchenviertel north climbing trellises beside picket fences
            add_garden_trellis(sc, 4447.0, -3515.0, yaw_deg=18.0, height=1.92, width=1.38)
            add_garden_trellis(sc, 4492.0, -3543.0, yaw_deg=14.0, height=1.92, width=1.38)
            # Cycle 9: carved sandstone village drinking trough + bench pair near Maerchenweg & fence planters
            add_stone_trough_and_bench(sc, 4436.0, -3558.0, yaw_deg=14.0)
            add_fence_planter(sc, 4482.2, -3541.4, yaw_deg=14.0, length=1.30, flower_mat="FlowerRedDE")
            add_fence_planter(sc, 4486.8, -3542.6, yaw_deg=14.0, length=1.30, flower_mat="FlowerYellowDE")
            # Cycle 10: wainwright wagon wheel & woodcraft chopping display near Alte Wagnerei
            add_cartwheel_woodcraft(sc, 4486.0, -3544.5, yaw_deg=18.0)
            # Cycle 11: wooden village fingerpost pointing to church & Friedhof
            add_wooden_fingerpost(sc, 4432.0, -3518.0, yaw_deg=15.0, labels=("ZUR KIRCHE", "ZUM FRIEDHOF"))
            scatter_trees(sc, gt, footprints, 9, xmin + 10, xmax - 10, zmin + 10, zmax - 10, seed=482,
                          species=("linden", "oak", "birch"), min_dist=12.5)

        elif key == "w_center":
            # West central: Brüder-Grimm-Str. granite sidewalk/curb, lamps, crosswalk, hedges, trees
            # Cycle 13: downspout shoes + flagstone garden walkways on transition w_center homes (sparse for 2.15 MiB)
            for _fi_w, (_fw_b, _fw_bh) in enumerate(built_blds):
                if _fi_w % 6 == 0:
                    add_downspout_shoe_and_walkway(sc, _fw_bh, _fi_w, key)
            wc_sw = [(4432.0, -3498.0), (4438.0, -3440.0), (4444.0, -3380.0), (4450.0, -3320.0), (4456.0, -3266.0)]
            add_sidewalk_with_returns(sc, wc_sw, side=+1, width=2.2, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            sc.add_lamp_row(wc_sw, spacing=26.0, height=8.0)
            add_hedge_custom(sc, [(4460, -3490), (4480, -3484), (4500, -3478)], height=1.0, width=0.8, seed=14)
            add_hedge_custom(sc, [(4470, -3370), (4492, -3364), (4512, -3358)], height=1.02, width=0.8, seed=15)
            add_street_name_sign(sc, 4440.0, -3488.0, "AM FRONHOF", yaw_deg=20.0)
            # Cycle 11: Maerchenviertel wooden fingerpost toward Kirche/Friedhof in w_center
            add_wooden_fingerpost(sc, 4452.0, -3488.0, yaw_deg=-10.0, labels=("ZUR KIRCHE", "ZUM FRIEDHOF"))
            # Cycle 6: kerbside Maerchenviertel warm flower beds & barrel planters along Bruder-Grimm-Str.
            for fb_x, fb_z, fb_yw, fb_mat, fb_sd in (
                (4438.5, -3495.5, 82.0, "FlowerRedDE", 6431),
                (4444.5, -3428.0, 85.0, "FlowerPinkDE", 6432),
                (4450.5, -3360.0, 86.0, "FlowerYellowDE", 6433),
            ):
                add_flower_bed(sc, fb_x, fb_z, yaw_deg=fb_yw, length=1.70, flower_mat=fb_mat, seed=fb_sd)
            for bp_x, bp_z, bp_yw, bp_mat in ((4436.0, -3490.0, 0.0, "FlowerRedDE"), (4447.0, -3394.0, 30.0, "FlowerPinkDE")):
                add_barrel_planter(sc, bp_x, bp_z, yaw_deg=bp_yw, flower_mat=bp_mat)
            scatter_trees(sc, gt, footprints, 16, xmin + 10, xmax - 10, zmin + 10, zmax - 10, seed=486,
                          species=("linden", "oak", "birch"), min_dist=12.5)

        elif key == "nw_res":
            # Brüder-Grimm-Straße stop crosswalk, sidewalk/curb, NVV pylons, Bäckerei Schaumburg / E. Heublein area
            add_crosswalk_rm(sc, (4430.8, -3317.5), (4433.6, -3326.8), width=3.0, style="zebra")
            sc.add_stvo_sign((4405, -3335), yaw=30.0, code="Z205", height=2.2)
            nw_bruder = [(4408.0, -3310.0), (4452.0, -3323.0), (4500.0, -3337.0)]
            add_sidewalk_with_returns(sc, nw_bruder, side=+1, width=2.6, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            sc.add_lamp_row(nw_bruder, spacing=25.0, height=8.0)
            add_hedge_custom(sc, [(4538, -3265), (4565, -3252), (4590, -3242)], height=1.05, width=0.8, seed=22)
            add_hedge_custom(sc, [(4465, -3200), (4495, -3188), (4518, -3180)], height=1.0, width=0.8, seed=23)
            for sx, sz, yaw in ((4426.6, -3293.8, 25.0), (4444.3, -3332.4, 20.0)):
                add_grounded_nvv_pylon(sc, sx, sz, yaw_deg=yaw)
            # Cycle 14: florist street planter accent near Baeckerei Schaumburg entrance (nw_res)
            add_patio_planter(sc, 4426.0, -3330.0, yaw_deg=25.0, length=1.45, width=0.90, box_mat="TimberFrameDarkDE", flower_mat="FlowerRedDE")
            scatter_trees(sc, gt, footprints, 18, xmin + 10, xmax - 10, zmin + 10, zmax - 10, seed=482,
                          species=("linden", "oak", "birch", "linden"), min_dist=12.5)

        elif key == "b3_sparkasse":
            # South B3 block: Sparkasse corner sidewalks/curbs, lamps, tram rails/masts & crosswalk
            b3_west_s = [(4693.0, -3690.0), (4697.0, -3660.0), (4696.0, -3640.0), (4697.2, -3618.0)]
            b3_west_s_d = densify_polyline(b3_west_s, 1.05)
            add_sidewalk_with_returns(sc, b3_west_s_d, side=+1, width=1.6, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            sc.add_lamp_row(b3_west_s, spacing=24.0, height=8.4)
            add_tram_rails(sc, fsb.get("tram_rails", []), box=box)
            masts_s = [
                (4723.6, -3660.0, -90.0), (4709.6, -3658.0, 90.0),
                (4725.0, -3632.0, -90.0), (4710.2, -3628.0, 90.0),
            ]
            gen_catenary_masts(sc, fsb.get("tram_rails", []), spacing=30.0, box=box, masts=masts_s)
            add_catenary_corridor(sc, masts_s, fsb.get("tram_rails", []), box=box)
            plat_w = [(4711.1, -3596.6), (4710.4, -3620.7), (4709.5, -3646.0), (4708.7, -3675.5)]
            add_polyline_slab(sc, plat_w, width=2.0, y_offset=0.055, thickness=0.34, mat="concrete_block_de", avoid_asphalt=True, pad_asph=0.05)
            add_polyline_slab(sc, [(x + 0.78, z) for x, z in plat_w], width=0.38, y_offset=0.075, thickness=0.05, mat="PlatformTactileYellowDE", avoid_asphalt=True, pad_asph=0.02)
            place_shelter_safe(sc, 4710.2, -3632.0, -90.0, bays=2, search_r=6.0)
            for sx, sz, yaw in ((4710.2, -3645.0, 160.0),):
                add_kvg_departure_totem(sc, sx, sz, yaw_deg=yaw)
            for sx, sz, yaw in ((4723.5, -3651.0, -25.0), (4709.8, -3662.0, 155.0)):
                add_grounded_nvv_pylon(sc, sx, sz, yaw_deg=yaw)
            sc.add_stvo_sign((4700.0, -3634.0), yaw=10.0, code="Z215", height=2.2)
            # Cycle 11: additional StVO signs along Frankfurter Str. (Z286 no-stopping & Z274-30)
            for _sx, _sz, _syaw, _scode in (
                (4694.0, -3672.0, 10.0, "Z286"),
                (4691.5, -3588.0, 12.0, "Z286"),
                (4708.0, -3570.0, 190.0, "Z274-30"),
            ):
                if is_clear_of_asphalt(sc, _sx, _sz, pad=0.55):
                    try:
                        sc.add_stvo_sign((_sx, _sz), yaw=_syaw, code=_scode, height=2.2)
                    except Exception:
                        pass
            add_street_name_sign(sc, 4695.0, -3618.0, "FRANKFURTER STRASSE", yaw_deg=5.0)
            # Cycle 12: ornamental street bollards & cast-iron tree-pit grates along Frankfurter Str. sidewalk
            for _obx, _obz in ((4692.2, -3680.0), (4695.5, -3664.0), (4694.2, -3640.0)):
                add_ornamental_street_bollard(sc, _obx, _obz, height=0.86)
            # Cast-iron tree-pit grates integrated with safe roadside tree locations along Sparkasse / Frankfurter Str.
            for _tgx, _tgz in ((4696.5, -3694.0), (4698.5, -3652.0), (4697.5, -3632.0)):
                if add_tree_pit_grate(sc, _tgx, _tgz, size=1.45):
                    sc.add_tree((_tgx, _tgz), species="linden", scale=0.88, yaw_deg=40.0)
                    GLOBAL_PLACED_TREES.append((_tgx, _tgz))
            for px, pz in ((4686.0, -3612.0), (4684.0, -3630.0)):
                if is_clear_of_asphalt(sc, px, pz, pad=0.8):
                    try:
                        furniture_de.add_stvo_bollard(sc, (px, pz), yaw=0.0, style="drop_post")
                    except Exception:
                        pass
            # Cycle 7: iconic Kassel Buecherpilz book-tower kiosk at Frankfurter Str./Dennhaeuser Str. corner (sv_commons_09)
            if add_kassel_buecherpilz(sc, 4654.2, -3692.2):
                print("  [hero] Kassel Buecherpilz landmark kiosk built at (4654.2, -3692.2)")
            scatter_trees(sc, gt, footprints, 5, xmin + 12, xmax - 12, zmin + 8, zmax - 8, seed=483,
                          species=("linden", "oak", "birch"), min_dist=13.0)

        elif key == "b3_fronhof_west":
            # Fronhof West residential & shops block (x 4520..4625, z -3614..-3534)
            # Cycle 13: downspout shoes + flagstone garden walkways on transition Fronhof West residential homes
            for _fi_w, (_fw_b, _fw_bh) in enumerate(built_blds):
                if _fi_w % 2 == 0:
                    add_downspout_shoe_and_walkway(sc, _fw_bh, _fi_w, key)
            add_crosswalk_rm(sc, (4612.4, -3583.8), (4610.2, -3586.2), width=2.6, style="zebra")
            sc.add_lamp_row([(4572.0, -3606.0), (4600.0, -3542.0)], spacing=26.0, height=8.0)
            add_hedge_custom(sc, [(4532.0, -3592.0), (4552.0, -3595.0), (4572.0, -3598.0)], height=0.98, width=0.80, seed=35)
            add_street_name_sign(sc, 4614.0, -3606.0, "AM FRONHOF", yaw_deg=15.0)
            for px, pz in ((4590.0, -3568.0), (4618.0, -3552.0)):
                if is_clear_of_asphalt(sc, px, pz, pad=1.1):
                    try:
                        furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=30.0, with_shrub=True, seed=int(abs(px)))
                    except Exception:
                        pass
            scatter_trees(sc, gt, footprints, 7, xmin + 12, xmax - 12, zmin + 8, zmax - 8, seed=484,
                          species=("linden", "oak", "birch"), min_dist=12.5)

        elif key == "b3_awo_north":
            # AWO-Altenzentrum block (x 4626..4740, z -3614..-3534): sidewalks/curbs, tram rails/masts,
            # Dennhäuser stop, street café bistro sets, bike hoops, planters/benches
            b3_west = [(4695.2, -3584.0), (4696.4, -3560.0), (4696.0, -3536.0)]
            b3_east = [(4725.0, -3536.0), (4728.0, -3560.0), (4728.0, -3584.0)]
            add_sidewalk_with_returns(sc, b3_west, side=+1, width=1.4, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            add_sidewalk_with_returns(sc, b3_east, side=+1, width=2.0, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            sc.add_lamp_row(b3_west, spacing=24.0, height=8.4)
            sc.add_lamp_row(b3_east, spacing=24.0, height=8.4, min_dedup_m=11.0)
            add_tram_rails(sc, fsb.get("tram_rails", []), box=box)
            masts = [
                (4725.5, -3602.0, -90.0), (4709.5, -3598.0, 90.0),
                (4731.0, -3572.0, -90.0), (4710.0, -3568.0, 90.0),
            ]
            gen_catenary_masts(sc, fsb.get("tram_rails", []), spacing=30.0, box=box, masts=masts)
            add_catenary_corridor(sc, masts, fsb.get("tram_rails", []), box=box)
            # Raised Dennhäuser Strasse tram/bus platform (east) + yellow tactile strip
            plat_e = [(4722.55, -3596.5), (4723.55, -3614.0)]
            add_polyline_slab(sc, plat_e, width=1.65, y_offset=0.055, thickness=0.34, mat="concrete_block_de", avoid_asphalt=True, pad_asph=0.05)
            add_polyline_slab(sc, [(x - 0.62, z) for x, z in plat_e], width=0.36, y_offset=0.075, thickness=0.05, mat="PlatformTactileYellowDE", avoid_asphalt=True, pad_asph=0.02)
            place_shelter_safe(sc, 4723.3, -3608.0, 90.0, bays=2, search_r=6.0)
            for sx, sz, yaw in ((4724.0, -3604.5, -20.0),):
                add_kvg_departure_totem(sc, sx, sz, yaw_deg=yaw)
            for sx, sz, yaw in ((4724.6, -3592.0, -20.0),):
                add_grounded_nvv_pylon(sc, sx, sz, yaw_deg=yaw)
            add_crosswalk_rm(sc, (4707.5, -3603.0), (4698.0, -3603.0), width=3.2, style="zebra")
            sc.add_stvo_sign((4684.0, -3572.0), yaw=15.0, code="Z205", height=2.2)
            add_street_name_sign(sc, 4694.0, -3610.0, "DENNHAEUSER STRASSE", yaw_deg=-8.0)
            # Sidewalk café bistro sets outside CAFE NIEDERZWEHREN / CAFE ELISABETH & bike hoops
            add_bistro_table_set(sc, 4677.6, -3586.0, yaw_deg=25.0, with_parasol=True, parasol_mat="CafeUmbrellaCreamDE")
            add_bistro_table_set(sc, 4680.2, -3584.2, yaw_deg=140.0, with_parasol=True, parasol_mat="AwningBurgundyDE")
            add_bike_hoop_rack(sc, [(4692.2, -3606.5), (4694.2, -3604.5)], yaw_deg=50.0, with_bikes=True)
            for px, pz in ((4706.0, -3570.0), (4712.0, -3542.0)):
                if is_clear_of_asphalt(sc, px, pz, pad=1.2):
                    try:
                        furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=20.0, with_shrub=True, seed=int(abs(px)))
                    except Exception:
                        pass
            if is_clear_of_asphalt(sc, 4690.0, -3540.0, pad=1.0):
                try:
                    furniture_de.add_deutsche_post_box(sc, (4690.0, -3540.0), yaw=30.0)
                except Exception:
                    pass
            for px, pz, yw in ((4678.0, -3545.0, math.pi * 0.5), (4676.0, -3560.0, math.pi * 0.5)):
                if is_clear_of_asphalt(sc, px, pz, pad=1.2):
                    try:
                        furniture_de.add_german_park_bench(sc, (px, pz), yaw=yw, length=1.8)
                    except Exception:
                        pass
            add_hedge_custom(sc, [(4695, -3592), (4708, -3598), (4720, -3592)], height=1.05, width=0.82, seed=31)
            add_hedge_custom(sc, [(4642, -3545), (4654, -3568), (4664, -3588)], height=1.0, width=0.8, seed=32)
            # Cycle 14: AWO service-corner bin store with 3 German wheelie bins + bicycle hoops
            add_bin_store_frame(sc, (4658.0, -3608.0), (4662.5, -3608.5), n_bins=3, yaw_deg=8.0)
            add_bike_hoop_rack(sc, [(4696.5, -3596.5), (4698.5, -3594.5)], yaw_deg=25.0, with_bikes=True)
            # Cycle 11: StVO Z286 sign along Frankfurter Str. near AWO curve
            if is_clear_of_asphalt(sc, 4694.0, -3558.0, pad=0.55):
                try:
                    sc.add_stvo_sign((4694.0, -3558.0), yaw=10.0, code="Z286", height=2.2)
                except Exception:
                    pass
            scatter_trees(sc, gt, footprints, 5, xmin + 12, xmax - 12, zmin + 8, zmax - 8, seed=483,
                          species=("linden", "linden", "oak", "birch"), min_dist=13.0)

        elif key == "b3_curve_north":
            # North B3 curve segment: Märchenplatz stepped plaza & timber notice pavilion, granite curb +
            # paver sidewalks, tram rails/masts/wires, crosswalk, mid-curve retail vitrines, bike hoops, lamps
            add_maerchenplatz_pavilion(sc, 4601.0, -3524.0)
            add_wooden_notice_board(sc, 4601.0, -3528.5, yaw_deg=20.0, title="MAERCHENPLATZ NIEDERZWEHREN")
            add_hedge_custom(sc, [(4565, -3530), (4585, -3524), (4605, -3518)], height=1.08, width=0.84, seed=11)
            b3_east_n = [(4716.0, -3508.0), (4718.0, -3520.0), (4722.0, -3534.0)]
            add_sidewalk_with_returns(sc, b3_east_n, side=+1, width=1.8, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            sc.add_lamp_row(b3_east_n, spacing=24.0, height=8.4)
            add_tram_rails(sc, fsb.get("tram_rails", []), box=box)
            masts_n = []
            gen_catenary_masts(sc, fsb.get("tram_rails", []), spacing=30.0, box=box, masts=masts_n)
            add_catenary_corridor(sc, masts_n, fsb.get("tram_rails", []), box=box)
            add_crosswalk_rm(sc, (4688.9, -3504.5), (4682.1, -3504.5), width=3.2, style="zebra")
            sc.add_stvo_sign((4712.0, -3505.0), yaw=180.0, code="Z274-30", height=2.2)
            add_street_name_sign(sc, 4720.0, -3504.0, "FRANKFURTER STRASSE", yaw_deg=170.0)
            for px, pz in ((4706.0, -3512.0),):
                if is_clear_of_asphalt(sc, px, pz, pad=1.2):
                    try:
                        furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=20.0, with_shrub=True, seed=int(abs(px)))
                    except Exception:
                        pass
            for px, pz in ((4716.0, -3522.0),):
                if is_clear_of_asphalt(sc, px, pz, pad=0.8):
                    try:
                        furniture_de.add_stvo_bollard(sc, (px, pz), yaw=0.0, style="drop_post")
                    except Exception:
                        pass
            # Mid-curve street display vitrines & café table (placed directly along curve sidewalk edge)
            for dx_c, dz_c, yw_c in ((4696.5, -3520.5, 68.0), (4700.5, -3522.5, 72.0)):
                if is_clear_of_asphalt(sc, dx_c, dz_c, pad=0.85):
                    y_l = sample_ground_y(sc.fsb, dx_c, dz_c)
                    # Framed glass vitrine box + cornice + warm plinth + sign
                    add_oriented_bar(sc, dx_c, y_l + 0.26, dz_c, math.radians(yw_c), 1.36, 0.56, 0.52, "plinth_dark_de")
                    add_oriented_bar(sc, dx_c, y_l + 1.96, dz_c, math.radians(yw_c), 1.52, 0.68, 0.14, "DarkMetalFrameDE")
                    add_oriented_bar(sc, dx_c, y_l + 1.14, dz_c, math.radians(yw_c), 1.26, 0.50, 1.18, "DisplayInteriorWarmDE")
                    add_oriented_bar(sc, dx_c, y_l + 1.16, dz_c, math.radians(yw_c), 1.36, 0.56, 1.16, "THA7WindowAtlasDE")
                    add_oriented_bar(sc, dx_c, y_l + 1.14, dz_c, math.radians(yw_c), 0.07, 0.59, 1.20, "DarkMetalFrameDE")
                    add_oriented_bar(sc, dx_c, y_l + 0.72, dz_c, math.radians(yw_c), 0.85, 0.22, 0.36, "PlasterCreamBrightDE")
            add_bike_hoop_rack(sc, [(4696.5, -3520.5), (4700.5, -3522.5)], yaw_deg=70.0, with_bikes=False)
            # Cycle 8: 2 refreshed glazed retail display bays + fabric awnings along Frankfurter Str. curve
            for rx_b, rz_b, ryaw, r_aw_mat, r_txt, r_bg in (
                (4703.2, -3525.8, 84.0, "AwningForestDE", "KAFFEE & FEINKOST", (24, 74, 44)),
                (4706.4, -3530.4, 92.0, "AwningBurgundyDE", "BLUMEN ATELIER", (96, 24, 30)),
            ):
                if is_clear_of_asphalt(sc, rx_b, rz_b, pad=0.85):
                    gy_rb = sample_ground_y(sc.fsb, rx_b, rz_b)
                    r_yaw = math.radians(ryaw)
                    # Framed glass display vitrine + awning + fascia sign
                    add_oriented_bar(sc, rx_b, gy_rb + 0.28, rz_b, r_yaw, 1.38, 0.58, 0.52, "plinth_dark_de")
                    add_oriented_bar(sc, rx_b, gy_rb + 1.96, rz_b, r_yaw, 1.54, 0.68, 0.14, "DarkMetalFrameDE")
                    add_oriented_bar(sc, rx_b, gy_rb + 1.14, rz_b, r_yaw, 1.24, 0.50, 1.18, "DisplayInteriorWarmDE")
                    add_oriented_bar(sc, rx_b, gy_rb + 1.16, rz_b, r_yaw, 1.36, 0.56, 1.14, "THA7WindowAtlasDE")
                    add_oriented_bar(sc, rx_b, gy_rb + 1.14, rz_b, r_yaw, 0.07, 0.59, 1.20, "DarkMetalFrameDE")
                    # Sloped fabric awning hood + valance
                    add_oriented_bar(sc, rx_b, gy_rb + 2.34, rz_b, r_yaw, 1.62, 0.92, 0.12, r_aw_mat)
                    add_oriented_bar(sc, rx_b, gy_rb + 2.18, rz_b, r_yaw, 1.66, 0.82, 0.20, r_aw_mat)
                    try:
                        r_key = sc.mat_bank.make_shop_sign_tex(r_txt, bg_rgb=r_bg, fg_rgb=(250, 248, 240))
                        add_oriented_bar(sc, rx_b, gy_rb + 2.62, rz_b, r_yaw, 1.42, 0.18, 0.34, "WhiteFrameDE")
                        add_oriented_bar(sc, rx_b, gy_rb + 2.62, rz_b, r_yaw, 1.30, 0.22, 0.26, r_key)
                    except Exception:
                        pass
            for px, pz, yw in ((4678.0, -3522.0, math.pi * 0.5),):
                if is_clear_of_asphalt(sc, px, pz, pad=1.2):
                    try:
                        furniture_de.add_german_park_bench(sc, (px, pz), yaw=yw, length=1.8)
                    except Exception:
                        pass
            # Cycle 6: Maerchenplatz warm flower beds & barrel planters
            add_flower_bed(sc, 4595.0, -3519.5, yaw_deg=10.0, length=1.85, flower_mat="FlowerRedDE", seed=6421)
            add_barrel_planter(sc, 4605.8, -3526.5, yaw_deg=20.0, flower_mat="FlowerPinkDE")
            add_barrel_planter(sc, 4596.5, -3527.0, yaw_deg=0.0, flower_mat="FlowerRedDE")
            # Cycle 7: Maerchenplatz carved stone bollards, warm path bollard lights & cobble expansion band
            for bx_b, bz_b in ((4597.4, -3527.4), (4604.6, -3527.4), (4597.4, -3521.2), (4604.6, -3521.2)):
                add_granite_bollard(sc, bx_b, bz_b, height=0.74)
            # Cycle 13: subtle wrought-iron chain swags linking Märchenplatz granite bollards + carved bench armrests
            add_bollard_chain_span(sc, (4597.4, -3527.4), (4604.6, -3527.4), sag=0.22)
            add_bollard_chain_span(sc, (4597.4, -3521.2), (4604.6, -3521.2), sag=0.22)
            add_bollard_chain_span(sc, (4597.4, -3527.4), (4597.4, -3521.2), sag=0.18)
            add_bollard_chain_span(sc, (4604.6, -3527.4), (4604.6, -3521.2), sag=0.18)
            for lx_b, lz_b in ((4601.8, -3520.5), (4596.8, -3524.4)):
                add_path_bollard_light(sc, lx_b, lz_b, height=0.90)
            add_oriented_bar(sc, 4601.0, sample_ground_y(sc.fsb, 4601.0, -3524.0) + 0.15, -3524.0,
                             0.0, 6.2, 0.32, 0.04, "cobble_cool_de")
            # Cycle 11: 2 extra park benches near Maerchenplatz + StVO Z286 sign
            for _bx, _bz, _byw in ((4588.5, -3521.2, 160.0), (4592.5, -3522.2, 175.0), (4678.0, -3522.0, 90.0)):
                if is_clear_of_asphalt(sc, _bx, _bz, pad=1.0):
                    try:
                        furniture_de.add_german_park_bench(sc, (_bx, _bz), yaw=_byw, length=1.75)
                        add_bench_armrests(sc, _bx, _bz, yaw_deg=_byw, length=1.75)
                    except Exception:
                        pass
            if is_clear_of_asphalt(sc, 4682.0, -3528.0, pad=0.55):
                try:
                    sc.add_stvo_sign((4682.0, -3528.0), yaw=15.0, code="Z286", height=2.2)
                except Exception:
                    pass
            # Cycle 12: ornamental cast-iron bollards along Maerchenplatz / curve sidewalk edge
            for _obx, _obz in ((4689.5, -3564.0), (4686.0, -3532.0)):
                add_ornamental_street_bollard(sc, _obx, _obz, height=0.86)
            scatter_trees(sc, gt, footprints, 4, xmin + 12, xmax - 12, zmin + 8, zmax - 8, seed=483,
                          species=("linden", "oak", "birch"), min_dist=13.0)

        elif key == "mitte_kirche":
            # Kirchplatz / Fronhof granite curb + paver sidewalk, lamps, hedge, street sign & trees
            add_hedge_custom(sc, [(4600, -3436), (4622, -3430), (4644, -3424)], height=1.0, width=0.8, seed=24)
            kirch_pts = [(4608.0, -3462.0), (4636.0, -3462.0), (4662.0, -3466.0)]
            add_sidewalk_with_returns(sc, kirch_pts, side=+1, width=2.2, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            sc.add_lamp_row(kirch_pts, spacing=26.0, height=8.0)
            add_street_name_sign(sc, 4605.0, -3495.0, "KIRCHPLATZ", yaw_deg=25.0)
            # Cycle 7: Kirchplatz carved granite bollards, warm low path lights, expansion bands & accessible ramp pad
            for bx_b, bz_b in ((4612.0, -3460.6), (4624.0, -3461.0), (4638.0, -3461.4), (4652.0, -3463.4), (4660.0, -3465.6)):
                add_granite_bollard(sc, bx_b, bz_b, height=0.76)
            # Cycle 13: subtle wrought-iron chain swags linking Kirchplatz granite bollards
            add_bollard_chain_span(sc, (4612.0, -3460.6), (4624.0, -3461.0), sag=0.20)
            add_bollard_chain_span(sc, (4624.0, -3461.0), (4638.0, -3461.4), sag=0.20)
            add_bollard_chain_span(sc, (4638.0, -3461.4), (4652.0, -3463.4), sag=0.20)
            # Cycle 13: carved timber bench armrests on Kirchplatz benches
            for _bx, _bz, _byw in ((4612.2, -3457.6, 165.0), (4650.5, -3462.4, 190.0), (4657.2, -3464.5, 180.0)):
                add_bench_armrests(sc, _bx, _bz, yaw_deg=_byw, length=1.75)
            # Cycle 14: Kirchplatz bicycle hoop rack with parked bikes near south walkway
            add_bike_hoop_rack(sc, [(4656.0, -3466.5), (4657.5, -3467.5)], yaw_deg=35.0, with_bikes=True)
            for lx_b, lz_b in ((4616.5, -3461.8), (4632.0, -3462.2), (4650.5, -3464.4)):
                add_path_bollard_light(sc, lx_b, lz_b, height=0.92)
            # Transverse flush cobble expansion bands across Kirchplatz paver sidewalk (strictly non-asphalt)
            for bx_e, bz_e in ((4618.0, -3463.2), (4632.0, -3463.5), (4648.0, -3465.2)):
                if is_clear_of_asphalt(sc, bx_e, bz_e, pad=0.6):
                    gy_e = sample_ground_y(sc.fsb, bx_e, bz_e)
                    add_oriented_bar(sc, bx_e, gy_e + 0.12, bz_e, math.radians(6.0), 0.34, 1.85, 0.04, "cobble_cool_de")
            # Accessible stone/concrete ramp pad at west churchyard entrance (4601.5, -3496.5)
            if is_clear_of_asphalt(sc, 4601.5, -3496.5, pad=0.6):
                gy_r = sample_ground_y(sc.fsb, 4601.5, -3496.5)
                add_oriented_bar(sc, 4601.5, gy_r - 0.14, -3496.5, math.radians(-67.0), 1.55, 1.30, 0.36, "ConcreteLightDE")
                add_oriented_bar(sc, 4601.5, gy_r + 0.05, -3496.5, math.radians(-67.0), 1.25, 1.05, 0.04, "StoneWeatheredDE")
            # Cycle 9: Matthaeuskirche stone parish noticeboard & organic ivy clusters draped on old churchyard wall
            add_church_noticeboard(sc, 4597.5, -3493.5, yaw_deg=-15.0)
            for ivx, ivz, ivyw, ivsd in (
                (4606.2, -3490.0, -82.0, 6701), (4606.4, -3479.0, -82.0, 6702),
                (4624.0, -3499.8, 8.0, 6703), (4644.0, -3498.2, -12.0, 6704),
                (4649.0, -3484.0, 85.0, 6705),
            ):
                add_wall_ivy(sc, ivx, ivz, yaw_deg=ivyw, height=1.16, width=1.08, seed=ivsd)
            # Cycle 11: 3 extra park benches near Kirchplatz + StVO Z274-30 / Z286 signs
            for _bx, _bz, _byw in ((4612.2, -3457.6, 165.0), (4650.5, -3462.4, 190.0), (4657.2, -3464.5, 180.0)):
                if is_clear_of_asphalt(sc, _bx, _bz, pad=0.95):
                    try:
                        furniture_de.add_german_park_bench(sc, (_bx, _bz), yaw=_byw, length=1.75)
                    except Exception:
                        pass
            for _sx, _sz, _syaw, _scode in ((4700.0, -3504.5, 185.0, "Z286"), (4703.0, -3504.0, 185.0, "Z274-30")):
                if is_clear_of_asphalt(sc, _sx, _sz, pad=0.55):
                    try:
                        sc.add_stvo_sign((_sx, _sz), yaw=_syaw, code=_scode, height=2.2)
                    except Exception:
                        pass
            # Cycle 12: ornamental cast-iron street bollards + cast-iron tree-pit grates along Kirchplatz sidewalk
            for _obx, _obz in ((4616.0, -3457.2), (4632.0, -3458.0), (4648.0, -3460.6)):
                add_ornamental_street_bollard(sc, _obx, _obz, height=0.86)
            for _tgx, _tgz in ((4655.5, -3468.5), (4661.0, -3470.5)):
                if add_tree_pit_grate(sc, _tgx, _tgz, size=1.45):
                    sc.add_tree((_tgx, _tgz), species="linden", scale=0.86, yaw_deg=110.0)
                    GLOBAL_PLACED_TREES.append((_tgx, _tgz))
            scatter_trees(sc, gt, footprints, 10, xmin + 12, xmax - 12, zmin + 12, zmax - 12, seed=484,
                          species=("linden", "oak", "birch"), min_dist=13.0, center_pref=(4630, -3460, 70))

        elif key == "mf_south":
            # Friedhof south urban block (z -3414..-3361): local crosswalk, lamps, hedge, street sign, trees
            add_crosswalk_rm(sc, (4620.1, -3391.9), (4611.4, -3401.5), width=3.0, style="zebra")
            sc.add_lamp_row([(4570.0, -3405.0), (4610.0, -3368.0)], spacing=28.0, height=8.0)
            add_hedge_custom(sc, [(4670.0, -3402.0), (4692.0, -3398.0), (4714.0, -3394.0)], height=1.05, width=0.82, seed=26)
            add_street_name_sign(sc, 4562.0, -3382.0, "AM FRIEDHOF", yaw_deg=13.0)
            scatter_trees(sc, gt, footprints, 12, xmin + 12, xmax - 12, zmin + 12, zmax - 12, seed=484,
                          species=("linden", "oak", "birch", "linden"), min_dist=13.0)

        elif key == "mf_north":
            # Friedhof north: Friedhofskapelle Niederzwehren, headstone rows, gravel paths, iron gate,
            # wayside cross, notice board, clipped hedges, Georg-Fladung-Straße granite sidewalk & lamps
            fr_pts = [(4548.0, -3325.0), (4590.0, -3302.0), (4635.0, -3285.0)]
            add_sidewalk_with_returns(sc, fr_pts, side=+1, width=2.2, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            sc.add_lamp_row(fr_pts, spacing=26.0, height=8.0)
            add_hedge_custom(sc, [(4670, -3310), (4690, -3300), (4715, -3292)], height=1.15, width=0.85, seed=21)
            add_friedhof_headstones(sc, footprints)
            scatter_trees(sc, gt, footprints, 18, xmin + 12, xmax - 12, zmin + 12, zmax - 12, seed=484,
                          species=("linden", "oak", "birch", "linden"), min_dist=13.0, center_pref=(4705, -3310, 62))

        elif key == "north_res":
            add_hedge_custom(sc, [(4630, -3265), (4660, -3252), (4690, -3242)], height=1.0, width=0.8, seed=41)
            add_hedge_custom(sc, [(4630, -3140), (4665, -3128), (4695, -3118)], height=1.05, width=0.85, seed=42)
            scatter_trees(sc, gt, footprints, 22, xmin + 12, xmax - 12, zmin + 12, zmax - 12, seed=487,
                          species=("linden", "oak", "birch"), min_dist=13.0)

        elif key == "ost_grunnel_w":
            # Grunnelbach valley west: culvert headwall & wingwalls, Grunnelbachsteg footbridge,
            # dark-natural wet channel bed, mossy bank stones, reeds & dense riparian ferns
            add_grunnelbach_culvert(sc, x_min=4748, x_max=4947, with_culvert=True, with_bridge=True, with_banks=True, with_ferns=True)
            # Cycle 7: Grunnelbachsteg timber signboards, wet-rock stepping stones, rustic viewing bench & extra reeds
            add_grunnelbach_signboard(sc, 4832.4, -3595.2, yaw_deg=8.0, text="GRUNNELBACHSTEG")
            add_grunnelbach_signboard(sc, 4832.4, -3566.2, yaw_deg=188.0, text="GRUNNELBACHSTEG")
            for st_x, st_z, st_r in (
                (4826.4, -3580.2, 0.44), (4828.5, -3579.3, 0.38), (4828.6, -3581.5, 0.40),
                (4831.7, -3579.2, 0.42), (4832.0, -3581.5, 0.38), (4825.0, -3577.8, 0.42),
            ):
                if is_clear_of_asphalt(sc, st_x, st_z, pad=1.1):
                    gy_st = sample_ground_y(sc.fsb, st_x, st_z)
                    s_mat = "MossyBasaltDE" if (int(abs(st_x * 10)) % 2 == 0) else "BasaltWetDarkDE"
                    add_world_cyl(sc, st_x, st_z, gy_st - 0.16, gy_st + 0.11, st_r, s_mat, segs=8, cap_top=True)
            # Rustic timber viewing bench at south approach landing
            if is_clear_of_asphalt(sc, 4826.5, -3564.6, pad=1.1):
                gy_bn = sample_ground_y(sc.fsb, 4826.5, -3564.6)
                add_oriented_bar(sc, 4826.5, gy_bn + 0.44, -3564.6, math.radians(12.0), 1.65, 0.46, 0.10, "TimberFrameWarmDE")
                for bo in (-0.62, 0.62):
                    add_oriented_bar(sc, 4826.5 + bo, gy_bn + 0.22, -3564.6, math.radians(12.0), 0.26, 0.52, 0.46, "StoneWeatheredDE")
            # Extra dense riparian reeds along mid-valley bend
            for rx_, rz_, rsd in (
                (4824.0, -3587.5, 6601), (4837.5, -3589.2, 6602), (4841.0, -3571.5, 6603),
                (4822.0, -3572.5, 6604), (4844.5, -3580.5, 6605), (4838.8, -3575.0, 6606),
            ):
                if is_clear_of_asphalt(sc, rx_, rz_, pad=1.2):
                    gy_r = sample_ground_y(sc.fsb, rx_, rz_)
                    add_world_box(sc, rx_ - 0.26, gy_r - 0.32, rz_ - 0.26, rx_ + 0.26, gy_r + 0.44, rz_ + 0.26, "BotanicalLeafDarkDE")
                    for ci in range(2):
                        ang = ci * (math.pi * 0.5) + 0.4
                        dx_, dz_ = math.cos(ang) * 0.66, math.sin(ang) * 0.66
                        p0 = sc.to_local(rx_ - dx_, gy_r - 0.22, rz_ - dz_)
                        p1 = sc.to_local(rx_ + dx_, gy_r - 0.22, rz_ + dz_)
                        p2 = sc.to_local(rx_ + dx_ * 0.8, gy_r + 0.96, rz_ + dz_ * 0.8)
                        p3 = sc.to_local(rx_ - dx_ * 0.8, gy_r + 0.96, rz_ - dz_ * 0.8)
                        idxs = [sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
                        sc.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
                        idxs2 = [sc.mesh.add_vert(*p) for p in (p1, p0, p3, p2)]
                        sc.mesh.add_face(idxs2, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
            add_hedge_custom(sc, [(4790, -3540), (4820, -3535), (4850, -3530)], height=1.05, width=0.82, seed=52)
            # Cycle 8: 6 extra riparian reed clusters near west culvert exit
            for rx_, rz_ in ((4784.0, -3606.5), (4792.0, -3601.0), (4802.0, -3598.5), (4808.0, -3604.0), (4814.0, -3599.5), (4776.0, -3601.5)):
                if is_clear_of_asphalt(sc, rx_, rz_, pad=1.2):
                    gy_r = sample_ground_y(sc.fsb, rx_, rz_)
                    add_world_box(sc, rx_ - 0.25, gy_r - 0.30, rz_ - 0.25, rx_ + 0.25, gy_r + 0.40, rz_ + 0.25, "BotanicalLeafDarkDE")
                    for ci in range(2):
                        ang = ci * (math.pi * 0.5) + 0.25
                        dx_, dz_ = math.cos(ang) * 0.60, math.sin(ang) * 0.60
                        p0 = sc.to_local(rx_ - dx_, gy_r - 0.20, rz_ - dz_)
                        p1 = sc.to_local(rx_ + dx_, gy_r - 0.20, rz_ + dz_)
                        p2 = sc.to_local(rx_ + dx_ * 0.8, gy_r + 0.90, rz_ + dz_ * 0.8)
                        p3 = sc.to_local(rx_ - dx_ * 0.8, gy_r + 0.90, rz_ - dz_ * 0.8)
                        idxs = [sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
                        sc.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
                        idxs2 = [sc.mesh.add_vert(*p) for p in (p1, p0, p3, p2)]
                        sc.mesh.add_face(idxs2, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
            scatter_trees(sc, gt, footprints, 16, xmin + 14, xmax - 14, zmin + 14, zmax - 14, seed=485,
                          species=("linden", "oak", "birch", "linden"), min_dist=14.0)

        elif key == "ost_wehr_e":
            # East south: Freiwillige Feuerwehr, Grunnelbach east channel continuation, Dennhäuser Str sidewalks & stop
            add_grunnelbach_culvert(sc, x_min=4949, x_max=5315, with_culvert=False, with_bridge=False, with_banks=True, with_ferns=True)
            # Cycle 8: Grunnelbach east-reach timber bank boardwalk/viewing deck + dense riparian reeds
            n_bw_pl = add_bank_boardwalk(sc, [(4960.0, -3534.5), (4970.0, -3539.5), (4980.0, -3542.5), (4990.0, -3546.0)], width=1.55, seed=6501)
            print(f"  [grunnelbach] east-reach boardwalk built ({n_bw_pl} deck planks)")
            # Cycle 9: 2 slanted timber nature-info plaques along east boardwalk + 14 mossy basalt boulders under bank posts
            add_boardwalk_plaque(sc, 4960.5, -3532.5, yaw_deg=136.0, title="GRUNNELBACH", subtitle="AUEN- & RIFFBIOTOP")
            add_boardwalk_plaque(sc, 4980.5, -3540.5, yaw_deg=136.0, title="GRUNNELBACHSTEG", subtitle="GRUENZUG NIEDERZWEHREN")
            n_bw_rock = 0
            for bi_r, (brx, brz, brw, brh, brm) in enumerate((
                (4958.5, -3539.0, 0.92, 0.58, "MossyBasaltDE"), (4963.0, -3541.5, 1.05, 0.66, "WetSandstoneBankDE"),
                (4967.5, -3544.0, 0.88, 0.52, "BasaltWetDarkDE"), (4972.0, -3546.2, 1.12, 0.72, "MossyBasaltDE"),
                (4976.5, -3548.5, 0.96, 0.60, "LichenStoneDE"), (4981.0, -3550.2, 1.08, 0.68, "MossyBasaltDE"),
                (4985.5, -3552.0, 0.90, 0.54, "WetSandstoneBankDE"), (4990.0, -3554.0, 1.04, 0.62, "BasaltWetDarkDE"),
                (4959.0, -3536.8, 0.82, 0.48, "WetSandstoneBankDE"), (4969.0, -3541.8, 0.96, 0.58, "MossyBasaltDE"),
                (4979.0, -3544.8, 0.88, 0.52, "BasaltWetDarkDE"), (4988.5, -3548.2, 1.02, 0.64, "MossyBasaltDE"),
                (4964.5, -3538.2, 0.84, 0.48, "LichenStoneDE"), (4974.5, -3542.5, 0.94, 0.56, "WetSandstoneBankDE"),
            )):
                if is_clear_of_asphalt(sc, brx, brz, pad=1.2):
                    gy_br = sample_ground_y(sc.fsb, brx, brz)
                    yaw_br = (bi_r * 0.73) % math.pi
                    add_oriented_bar(sc, brx, gy_br - 0.20 + brh * 0.5, brz, yaw_br, brw, brw * 0.82, brh + 0.40, brm)
                    n_bw_rock += 1
            print(f"  [grunnelbach] east boardwalk: 2 nature plaques & {n_bw_rock} mossy bank boulders built")
            # Cycle 10: 2 yellow-arrow timber trail marker posts + tall bank pole with wooden birdhouse/bat-box
            add_trail_marker_post(sc, 4958.5, -3534.2, yaw_deg=136.0, arrow_dir=1.0)
            add_trail_marker_post(sc, 4991.8, -3548.0, yaw_deg=136.0, arrow_dir=-1.0)
            add_birdhouse_pole(sc, 4975.0, -3538.2, yaw_deg=120.0)
            # Cycle 12: boardwalk midpoint warm lantern posts + extra basalt boulders along water edge
            add_boardwalk_lantern_post(sc, 4964.0, -3532.5, height=2.25)
            add_boardwalk_lantern_post(sc, 4986.0, -3540.8, height=2.25)
            for _ebr, (_ebx, _ebz, _ebw, _ebh) in enumerate((
                (4962.0, -3546.5, 1.08, 0.64), (4968.5, -3549.2, 0.94, 0.54),
                (4972.0, -3550.0, 1.15, 0.70), (4977.5, -3551.8, 0.92, 0.52),
                (4982.0, -3553.2, 1.06, 0.64), (4987.0, -3555.2, 0.96, 0.56),
                (4992.0, -3557.0, 1.12, 0.68), (4966.0, -3535.0, 0.86, 0.50),
                (4975.0, -3545.2, 1.02, 0.62), (4985.2, -3549.4, 0.98, 0.58),
            )):
                if is_clear_of_asphalt(sc, _ebx, _ebz, pad=1.15):
                    _gy_e = sample_ground_y(sc.fsb, _ebx, _ebz)
                    _mat_e = ("MossyBasaltDE", "BasaltWetDarkDE", "WetSandstoneBankDE", "LichenStoneDE")[_ebr % 4]
                    add_oriented_bar(sc, _ebx, _gy_e - 0.18 + _ebh * 0.5, _ebz, (_ebr * 0.85) % math.pi, _ebw, _ebw * 0.80, _ebh + 0.38, _mat_e)
            for rx_, rz_ in (
                (4956.0, -3546.0), (4966.0, -3549.5), (4975.0, -3552.0), (4986.0, -3554.5),
                (4996.0, -3555.0), (5008.0, -3559.5), (5020.0, -3562.5), (5032.0, -3563.0),
                (5045.0, -3566.5), (4958.0, -3534.5), (4976.0, -3536.5), (4994.0, -3541.5),
            ):
                if is_clear_of_asphalt(sc, rx_, rz_, pad=1.2):
                    gy_r = sample_ground_y(sc.fsb, rx_, rz_)
                    add_world_box(sc, rx_ - 0.26, gy_r - 0.32, rz_ - 0.26, rx_ + 0.26, gy_r + 0.44, rz_ + 0.26, "BotanicalLeafDarkDE")
                    for ci in range(2):
                        ang = ci * (math.pi * 0.5) + 0.35
                        dx_, dz_ = math.cos(ang) * 0.64, math.sin(ang) * 0.64
                        p0 = sc.to_local(rx_ - dx_, gy_r - 0.22, rz_ - dz_)
                        p1 = sc.to_local(rx_ + dx_, gy_r - 0.22, rz_ + dz_)
                        p2 = sc.to_local(rx_ + dx_ * 0.8, gy_r + 0.94, rz_ + dz_ * 0.8)
                        p3 = sc.to_local(rx_ - dx_ * 0.8, gy_r + 0.94, rz_ - dz_ * 0.8)
                        idxs = [sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
                        sc.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
                        idxs2 = [sc.mesh.add_vert(*p) for p in (p1, p0, p3, p2)]
                        sc.mesh.add_face(idxs2, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
            denn_pts = [(5272.0, -3500.0), (5285.0, -3445.0)]
            add_sidewalk_with_returns(sc, denn_pts, side=+1, width=2.0, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            sc.add_lamp_row(denn_pts, spacing=26.0, height=8.4)
            add_street_name_sign(sc, 5268.0, -3445.0, "DENNHAEUSER STRASSE", yaw_deg=15.0)
            add_street_name_sign(sc, 5266.0, -3420.0, "GRUNNELBACHSTRASSE", yaw_deg=-20.0)
            add_hedge_custom(sc, [(5100, -3610), (5140, -3602), (5178, -3592)], height=1.1, width=0.85, seed=54)
            scatter_trees(sc, gt, footprints, 14, xmin + 14, xmax - 14, zmin + 14, zmax - 14, seed=485,
                          species=("linden", "oak", "birch", "linden"), min_dist=14.0)

        elif key == "ost_gewerbe_w":
            # Gewerbegebiet west (x 4741..4999): local crosswalk, granite sidewalk, lamps, hedges, trees
            add_crosswalk_rm(sc, (4821.6, -3389.7), (4820.3, -3394.4), width=3.0, style="zebra")
            gw_sw = [(4746.0, -3388.0), (4786.0, -3396.0), (4826.0, -3406.0)]
            add_sidewalk_with_returns(sc, gw_sw, side=+1, width=2.0, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            sc.add_lamp_row(gw_sw, spacing=26.0, height=8.4)
            add_hedge_custom(sc, [(4850, -3405), (4885, -3395), (4910, -3385)], height=1.15, width=0.88, seed=51)
            add_hedge_custom(sc, [(4890, -3290), (4915, -3288), (4940, -3285)], height=1.05, width=0.82, seed=53)
            # Cycle 6: marked RM_ customer parking bays, dock safety bollards & delivery/customer vehicles
            _gw_bays = []
            for _px, _pz, _nb in ((4780.0, -3300.0, 3), (4802.0, -3296.0, 3), (4814.0, -3473.0, 3)):
                _b = add_rm_parking_apron(sc, _px, _pz, n_bays=_nb, bay_w=2.55, bay_d=4.9, yaw_deg=0.0, apron_mat="concrete_conc")
                if _b:
                    _gw_bays.extend(_b)
            _gw_cars = [
                ("sedan", (188, 192, 198)), ("wagon", (36, 68, 122)), ("van", (214, 212, 204)),
                ("sedan", (134, 36, 34)), ("wagon", (34, 38, 44)), ("van", (194, 198, 202)),
            ]
            for _ci, (_bx, _bz, _byw) in enumerate(_gw_bays[:7]):
                _st, _col = _gw_cars[_ci % len(_gw_cars)]
                _gy_b = sample_ground_y(sc.fsb, _bx, _bz)
                try:
                    sc.add_parked_car((_bx, _bz), _byw, style=_st, color=_col, base_y_override=_gy_b + 0.018)
                except Exception:
                    pass
            for _dx, _dz in ((4778.5, -3302.0), (4789.5, -3302.0), (4802.0, -3298.0), (4813.0, -3298.0)):
                add_dock_bollard(sc, _dx, _dz, tall=1.05)
            # Cycle 7: steel loading-bay canopies with pallets & pallet cages at Gewerbegebiet West service doors
            n_can = 0
            if add_loading_canopy(sc, 4791.75, -3472.32, yaw_deg=-104.5, length=6.0, depth=3.1, clear_h=4.0):
                n_can += 1
            if add_loading_canopy(sc, 4772.25, -3462.45, yaw_deg=-105.3, length=5.6, depth=3.0, clear_h=4.0):
                n_can += 1
            # Cycle 10: yellow RM loading-zone floor hatch + 2 extra reflector-collar bollards at Gewerbe West dock
            add_rm_loading_hatch(sc, 4790.2, -3468.5, yaw_deg=-104.5, length=4.6, depth=2.2)
            for _dx, _dz in ((4794.6, -3466.8), (4794.4, -3473.2)):
                add_dock_bollard(sc, _dx, _dz, tall=1.05)
            # Cycle 11: carved sandstone lintel tablets on plain commercial facades in ost_gewerbe_w
            _gl_n = 0
            for _bi_l, (_bl, _bhl) in enumerate(built_blds):
                if (not _bl.get("shop_name")) and _bi_l % 2 == 0 and (_bl.get("area_m2") or 0) >= 80.0:
                    if add_carved_lintel_tablet(sc, _bhl, "GEWERBEHOF NIEDERZWEHREN", bg_rgb=(78, 64, 48)):
                        _gl_n += 1
            print(f"  [commercial] ost_gewerbe_w: {len(_gw_bays)} RM parking bays + {n_can} loading canopies + {_gl_n} carved lintel tablets + dock hatching/bollards + vehicles placed")
            # Cycle 13: disabled-bay blue RM icon, extra RM stall markings & tire-bollard safety islands in Gewerbe West
            _dis_on = False
            for _bi_d, (_dbx, _dbz, _dbyw) in enumerate(_gw_bays):
                if _bi_d == 0 and add_disabled_bay_rm_icon(sc, _dbx - 0.55, _dbz - 0.10, yaw_deg=0.0):
                    _dis_on = True
                    break
            # Extra RM_ stall extension & 2 tire-bollard safety islands protecting parking bays
            _tb_n = 0
            for _tbx, _tbz, _tbyw in ((4780.0, -3295.2, 0.0), (4811.6, -3468.4, 0.0)):
                if add_tire_bollard_island(sc, _tbx, _tbz, long_axis_deg=_tbyw):
                    _tb_n += 1
            print(f"  [cycle13] ost_gewerbe_w: disabled bay icon={_dis_on}, {_tb_n} tire-bollard islands")
            scatter_trees(sc, gt, footprints, 16, xmin + 14, xmax - 14, zmin + 14, zmax - 14, seed=488,
                          species=("linden", "oak", "birch", "linden"), min_dist=14.0)

        elif key == "ost_schaumann_e":
            # Möbel Schaumann & Gewerbegebiet East + Unternehmenspark stop: Dennhäuser sidewalks/curbs,
            # lamps, crosswalk, stop platform + shelters + totems + NVV pylons, pylon sign, hedges, trees
            add_crosswalk_rm(sc, (5252.5, -3441.7), (5249.5, -3438.3), width=3.0, style="zebra")
            plat_un = [(5286.0, -3423.0), (5291.0, -3416.0)]
            add_polyline_slab(sc, plat_un, width=1.9, y_offset=0.055, thickness=0.34, mat="concrete_block_de", avoid_asphalt=True, pad_asph=0.05)
            add_polyline_slab(sc, [(x + 0.74, z + 0.56) for x, z in plat_un], width=0.36, y_offset=0.075, thickness=0.05, mat="PlatformTactileYellowDE", avoid_asphalt=True, pad_asph=0.02)
            for sx, sz, yaw in ((5261.0, -3425.0, 90.0), (5276.0, -3438.5, 90.0)):
                place_shelter_safe(sc, sx, sz, yaw, bays=2, search_r=7.0)
            for sx, sz, yaw in ((5262.5, -3420.5, 80.0), (5277.0, -3443.5, 260.0)):
                add_kvg_departure_totem(sc, sx, sz, yaw_deg=yaw)
            for sx, sz, yaw in ((5260.0, -3421.0, 80.0), (5278.0, -3442.0, 260.0)):
                add_grounded_nvv_pylon(sc, sx, sz, yaw_deg=yaw)
            # Cycle 9: Unternehmenspark bus-stop route map panels & street-name sign
            add_route_map_panel(sc, 5264.0, -3422.5, yaw_deg=85.0, title="NVV LINIENNETZ", subtitle="UNTERNEHMENSPARK")
            add_route_map_panel(sc, 5278.5, -3441.5, yaw_deg=265.0, title="NVV FAHRPLAN", subtitle="UNTERNEHMENSPARK")
            add_street_name_sign(sc, 5288.0, -3412.0, "UNTERNEHMENSPARK", yaw_deg=30.0)
            denn_pts2 = [(5296.0, -3385.0), (5312.0, -3310.0), (5330.0, -3260.0)]
            add_sidewalk_with_returns(sc, denn_pts2, side=+1, width=2.0, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            sc.add_lamp_row(denn_pts2, spacing=26.0, height=8.4)
            add_hedge_custom(sc, [(5160, -3355), (5200, -3350), (5240, -3342)], height=1.1, width=0.85, seed=53)
            # Cycle 6: marked RM_ customer parking bays, dock safety bollards & delivery vans at Moebel Schaumann
            _sch_bays = []
            for _px, _pz, _nb in ((5066.0, -3418.0, 4), (5196.0, -3346.0, 3)):
                _b = add_rm_parking_apron(sc, _px, _pz, n_bays=_nb, bay_w=2.55, bay_d=4.9, yaw_deg=0.0, apron_mat="concrete_conc")
                if _b:
                    _sch_bays.extend(_b)
            _sch_cars = [
                ("van", (214, 212, 204)), ("sedan", (192, 195, 198)), ("wagon", (134, 36, 34)),
                ("van", (42, 74, 128)), ("sedan", (36, 68, 122)),
            ]
            for _ci, (_bx, _bz, _byw) in enumerate(_sch_bays[:5]):
                _st, _col = _sch_cars[_ci % len(_sch_cars)]
                _gy_b = sample_ground_y(sc.fsb, _bx, _bz)
                try:
                    sc.add_parked_car((_bx, _bz), _byw, style=_st, color=_col, base_y_override=_gy_b + 0.018)
                except Exception:
                    pass
            for _dx, _dz in ((5246.0, -3370.0), (5246.0, -3338.0), (5258.0, -3362.0), (5318.0, -3370.0)):
                add_dock_bollard(sc, _dx, _dz, tall=1.08)
            # Cycle 7: compact steel loading-bay canopy attached to Moebel Schaumann west service wall
            n_sch_can = 1 if add_loading_canopy(sc, 5286.6, -3346.6, yaw_deg=104.2, length=6.0, depth=3.0, clear_h=4.1) else 0
            # Cycle 8: Moebel Schaumann shopping-cart corral + entrance bike racks with parked bicycles
            n_cart = 1 if add_cart_corral(sc, 5268.0, -3344.0, yaw_deg=-75.0, n_carts=5) else 0
            for bkr_a, bkr_b in (((5264.5, -3338.0), (5266.2, -3337.5)), ((5271.2, -3338.8), (5272.9, -3338.3))):
                add_bike_hoop_rack(sc, [bkr_a, bkr_b], yaw_deg=-75.0, with_bikes=True)
            # Cycle 10: covered bicycle shelter for 4 bikes + yellow RM loading-zone floor hatch at Möbel Schaumann
            n_bk_sh = 1 if add_bike_shelter(sc, 5266.5, -3328.5, yaw_deg=-75.0, length=4.20, depth=2.15, n_bikes=4) else 0
            add_rm_loading_hatch(sc, 5283.0, -3346.6, yaw_deg=104.2, length=5.0, depth=2.2)
            # Cycle 11: carved sandstone lintel tablets on plain commercial facades near Moebel Schaumann / Gewerbe East
            _sch_ln = 0
            for _bi_l, (_bl, _bhl) in enumerate(built_blds):
                if (not _bl.get("name")) and _bi_l % 2 == 1 and (_bl.get("area_m2") or 0) >= 90.0:
                    if add_carved_lintel_tablet(sc, _bhl, "HANDWERK & SERVICE", bg_rgb=(78, 64, 48)):
                        _sch_ln += 1
            print(f"  [commercial] ost_schaumann_e: {len(_sch_bays)} RM parking bays + {n_sch_can} canopy + {n_cart} cart corral + {n_bk_sh} bike shelter + {_sch_ln} carved lintel tablets + loading hatch + dock bollards + vans placed")
            # Tall Möbel Schaumann illuminated roadside pylon sign near west entrance (5281,-3345)
            if is_clear_of_asphalt(sc, 5281.0, -3345.0, pad=0.85):
                gy_p = sample_ground_y(sc.fsb, 5281.0, -3345.0)
                add_world_box(sc, 5280.55, gy_p - 0.55, -3345.45, 5281.45, gy_p + 1.15, -3344.55, "ConcreteCulvertDE")
                add_world_box(sc, 5280.85, gy_p + 1.15, -3345.15, 5281.15, gy_p + 6.85, -3344.85, "GalvSteelDE")
                try:
                    sch_key = sc.mat_bank.make_shop_sign_tex("MOEBEL SCHAUMANN", bg_rgb=(190, 28, 26), fg_rgb=(255, 255, 255))
                    add_oriented_bar(sc, 5281.0, gy_p + 7.35, -3345.0, 0.0, 2.6, 0.28, 1.25, "WhiteFrameDE")
                    add_oriented_bar(sc, 5281.0, gy_p + 7.35, -3344.84, 0.0, 2.44, 0.10, 1.08, sch_key)
                    add_oriented_bar(sc, 5281.0, gy_p + 7.35, -3345.16, math.pi, 2.44, 0.10, 1.08, sch_key)
                except Exception:
                    pass
            scatter_trees(sc, gt, footprints, 16, xmin + 14, xmax - 14, zmin + 14, zmax - 14, seed=488,
                          species=("linden", "oak", "birch", "linden"), min_dist=14.0)

        elif key == "ost_north":
            # Unternehmenspark North: Mahmud Moschee, Lighthouse, foliert.de, Dennhäuser sidewalk, planters, hedges
            add_hedge_custom(sc, [(4988, -3220), (5020, -3215), (5048, -3228)], height=1.05, width=0.82, seed=55)
            add_hedge_custom(sc, [(5180, -3210), (5210, -3222), (5240, -3215)], height=1.1, width=0.85, seed=56)
            on_sw_a = [(5279.8, -3225.0), (5273.6, -3215.0), (5266.8, -3205.0), (5260.8, -3195.0),
                       (5253.8, -3185.0), (5247.8, -3175.0), (5240.8, -3165.0), (5237.8, -3159.0)]
            on_sw_b = [(5230.8, -3150.0), (5225.8, -3140.0), (5218.8, -3130.0), (5212.8, -3120.0),
                       (5206.8, -3110.0), (5199.8, -3100.0), (5193.8, -3090.0), (5187.8, -3080.0),
                       (5180.8, -3070.0), (5175.8, -3062.0)]
            add_sidewalk_with_returns(sc, densify_polyline(on_sw_a, 1.2), side=+1, width=1.5, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            add_sidewalk_with_returns(sc, densify_polyline(on_sw_b, 1.2), side=+1, width=1.5, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
            sc.add_lamp_row([(x - 1.2, z) for x, z in on_sw_a], spacing=26.0, height=8.4)
            sc.add_lamp_row([(x - 1.2, z) for x, z in on_sw_b], spacing=26.0, height=8.4)
            for px, pz in ((5060.0, -3110.0), (5085.0, -3150.0), (5200.0, -3220.0)):
                if is_clear_of_asphalt(sc, px, pz, pad=1.4):
                    try:
                        furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=15.0, with_shrub=True, seed=int(abs(pz)))
                    except Exception:
                        pass
            # Cycle 9: Dennhaeuser Str. street-name sign, 3 roadside ornamental planters & 3 ornamental trees near Unternehmenspark
            add_street_name_sign(sc, 5282.0, -3238.0, "DENNHAEUSER STRASSE", yaw_deg=-15.0)
            for ptx, ptz, ptyaw, ptmat, ptfl in (
                (5272.0, -3220.0, 18.0, "ConcreteLightDE", "FlowerRedDE"),
                (5262.0, -3205.0, -12.0, "TimberFrameDarkDE", "FlowerPinkDE"),
                (5230.0, -3240.0, 8.0, "ConcreteLightDE", "FlowerYellowDE"),
            ):
                add_patio_planter(sc, ptx, ptz, yaw_deg=ptyaw, length=1.65, width=1.10, box_mat=ptmat, flower_mat=ptfl)
            for otx, otz, osp, osc, oyw in (
                (5277.5, -3231.5, "linden", 0.88, 45.0),
                (5256.5, -3198.5, "birch", 0.86, 120.0),
                (5218.0, -3264.0, "linden", 0.90, 210.0),
            ):
                if is_clear_of_asphalt(sc, otx, otz, pad=1.3):
                    sc.add_tree((otx, otz), species=osp, scale=osc, yaw_deg=oyw)
                    GLOBAL_PLACED_TREES.append((otx, otz))
            scatter_trees(sc, gt, footprints, 18, xmin + 14, xmax - 14, zmin + 14, zmax - 14, seed=489,
                          species=("linden", "oak", "birch", "linden"), min_dist=14.0)

        # Add local Frankfurter Strasse tram rails & catenary masts/wires for non-b3 blocks
        if key not in ("b3_sparkasse", "b3_awo_north", "b3_curve_north"):
            has_tram = False
            for _r in fsb.get("tram_rails", []):
                if any(_in_box(px_, pz_, box) for px_, _, pz_ in (_r.get("pts") or [])):
                    has_tram = True
                    break
            if has_tram:
                add_tram_rails(sc, fsb.get("tram_rails", []), box=box)
                trail_masts = []
                gen_catenary_masts(sc, fsb.get("tram_rails", []), spacing=30.0, box=box, masts=trail_masts)
                if trail_masts:
                    add_catenary_corridor(sc, trail_masts, fsb.get("tram_rails", []), box=box)

        # Export sub-block GLB <= 2.15 MiB headroom (NO Decimate!)
        glb_name = f"{bid}.glb"
        glb_path = os.path.join(OUT_DIR, glb_name)
        export_scene(sc, glb_path, max_mib=2.15)
        glb_size = os.path.getsize(glb_path) / 1048576.0
        print(f"[KS-048] {bid} exported {glb_size:.3f} MiB in {time.time() - t0:.1f}s")

        rep = {
            "id": bid,
            "glb": glb_path,
            "masks": list(sc.masks),
            "collision_boxes": list(sc.collision_boxes),
            "tree_instances": list(sc.tree_instances),
        }
        scene_specs.append({
            "scene": sc,
            "id": bid,
            "name": bname,
            "glb": glb_path,
            "report": rep,
            "extra_masks": [],
        })
        manifest["blocks"].append({
            "id": bid,
            "glb": glb_path,
            "size_mib": round(glb_size, 4),
            "n_buildings": len(built_blds),
            "n_trees": len(sc.tree_instances),
            "n_colliders": len(sc.collision_boxes),
            "build_time_s": round(time.time() - t0, 2),
        })

    supersedes = sec.get("existing_landmark_ids", [])
    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=supersedes)
    print("[KS-048] register_sector_scenes result:", {k: v for k, v in res.items() if k != "entries"})
    with open(os.path.join(SDIR, "build", "ks048_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[KS-048] DONE in {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    main()
