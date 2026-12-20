#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-076 - Philippinenhof-Warteberg / Warteberg (Tier 3) Cycle 11 Builder.

Splits KS-076 ([5800, 7400] x [-10850, -9400]) into 12 strictly disjoint sub-block GLBs
(<= 2.20 MiB each):
  1. ks076_n1a_hollaendische_west_retail     x[5800,5975] z[-10050,-9400]
       tedox, REWE, Werner Stange, west retail halls.
  2. ks076_n1b_hollaendische_west_ost        x[5975,6175] z[-10050,-9400]
       ALDI, Fatih Camii, Spar Express, Anka Markt, Fraeulein Klecks, KITA Ahnabreite.
  3. ks076_n2_hollaendische_mitte            x[6175,6330] z[-10050,-9400]
       Lidl, Outlaw, Becker Sonderposten, commercial forecourts.
  4. ks076_n3_hegelsberg_zionskirche         x[6330,6470] z[-10050,-9400]
       Zionskirche (Otto Bartning 1949 folded-roof Notkirche + tower), Rossmann.
  5. ks076_n4_hegelsberg_ost                 x[6470,7400] z[-10050,-9400]
       Sporthalle / Schule Hegelsberg & eastern housing.
  6. ks076_s1_ahnabreite_west                x[5800,6112] z[-10850,-10050]
  7. ks076_s2_staufenberg                    x[6112,6322] z[-10850,-10050]
  8. ks076_s3a_caldener_nahkauf_west         x[6322,6450] z[-10850,-10050]
  9. ks076_s3b_nahkauf                       x[6450,6504] z[-10850,-10050]
 10. ks076_s4a_weidestrasse_kita_schule      x[6504,6620] z[-10850,-10050]
 11. ks076_s4b_laurentius                    x[6620,6712] z[-10850,-10050]
 12. ks076_s5_alt_philippinenhof_ost         x[6712,7400] z[-10850,-10050]

Cycle 3 upgrades:
  * Footprints assigned by polygon centroid and ONLY clipped to the outer sector bbox
    (no internal block-cut clipping -> boundary footprint recovery; tiny sheds fitted down
    to 4.5 m2).
  * Slope-tolerant residential street-edge coverage: sigma=4.0 smoothed granite curb
    ribbons + terrain-draped paver aprons with buried retaining skirts, verified against
    the exact 1 m-bin curb smoothness audit simulation -> continuous sidewalks in s1-s5.
  * Residential ground kit: pleated front-garden fences, paved driveways, hedges, plus
    higher facade kit density (>=50% dormer/porch/balcony coverage; fixed dormer placement).
  * Hilly commercial forecourts: 2.6-3.3 m terrain-draped paver cells for Lidl/Becker/
    tedox/REWE/ALDI/Nahkauf/Riede/Buergerhaus etc., parking-bay stripes, cart corrals,
    bollards, larger crisp fascia signs and double-sided pylon signs.
  * Heroes: Zionskirche dark slate folded-plate roof contrast + raised clerestory fold +
    prominent 3D timber roof fins + taller campanile; St. Laurentius 8 large saw-tooth
    glazed monitors + concrete belfry gallery with horizontal louvers + concrete crown.
  * RM_ZebraWhite bars thickened (0.66 m x 3.4 m) + dashed centre lines on main roads.
  * Base PBR textures capped at 256 px to free image bytes for geometry detail.
  Strictly ASCII / English.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import sys
import time

# Pre-load Blender's bundled py3.13 numpy & PIL BEFORE mapkit/kbk inject venv site-packages
try:
    import numpy  # noqa: F401
    import PIL  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
    from PIL import ImageDraw as _PIL_ImageDraw  # noqa: F401
except Exception as _e:
    print("Preload warn:", _e)

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de
from mapkit.terrain_math import is_asphalt as tm_is_asphalt, sample_ground_y

SECTOR_ID = "KS-076"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-076"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_DIR, exist_ok=True)

# key, entry_id, display name, (x0, x1, z0, z1)
# 16 strictly disjoint sub-blocks: every GLB <= 2.20 MiB even with full Cycle 3 kit.
BLOCKS = [
    ("n1a", "ks076_n1a_hollaendische_west_retail", "KS-076 N1a Hollaendische Strasse West / tedox & REWE",
     (5800.0, 5975.0, -10050.0, -9400.0)),
    ("n1b", "ks076_n1b_hollaendische_west_ost", "KS-076 N1b Hollaendische Strasse West Ost / ALDI & Fatih Camii",
     (5975.0, 6175.0, -10050.0, -9400.0)),
    ("n2", "ks076_n2_hollaendische_mitte", "KS-076 N2 Hollaendische Strasse Mitte / Lidl & Becker Forecourts",
     (6175.0, 6330.0, -10050.0, -9400.0)),
    ("n3", "ks076_n3_hegelsberg_zionskirche", "KS-076 N3 Hegelsberg / Zionskirche & Rossmann",
     (6330.0, 6470.0, -10050.0, -9400.0)),
    ("n4a", "ks076_n4a_hegelsberg_nord", "KS-076 N4a Hegelsberg Nord / Sporthalle & Schule",
     (6470.0, 6680.0, -10050.0, -9400.0)),
    ("n4b", "ks076_n4b_hegelsberg_ost", "KS-076 N4b Hegelsberg Ost Residential",
     (6680.0, 7400.0, -10050.0, -9400.0)),
    ("s1a", "ks076_s1a_ahnabreite_west", "KS-076 S1a Ahnabreite West Residential",
     (5800.0, 5990.0, -10850.0, -10050.0)),
    ("s1b", "ks076_s1b_ahnabreite_ost", "KS-076 S1b Ahnabreite Ost / Kita Residential",
     (5990.0, 6112.0, -10850.0, -10050.0)),
    ("s2a", "ks076_s2a_staufenberg_west", "KS-076 S2a Staufenberg West Residential",
     (6112.0, 6220.0, -10850.0, -10050.0)),
    ("s2b", "ks076_s2b_staufenberg_ost", "KS-076 S2b Staufenberg Ost / Baeckerei Riede",
     (6220.0, 6322.0, -10850.0, -10050.0)),
    ("s3a", "ks076_s3a_caldener_nahkauf_west", "KS-076 S3a Caldener Strasse / Buergerhaus West",
     (6322.0, 6385.0, -10850.0, -10050.0)),
    ("s3b", "ks076_s3b_nahkauf", "KS-076 S3b Nahkauf Caldener Strasse Ost",
     (6385.0, 6504.0, -10850.0, -10050.0)),
    ("s4a", "ks076_s4a_weidestrasse_kita_schule", "KS-076 S4a Weidestrasse / Spielhaus, Kita & Schule",
     (6504.0, 6620.0, -10850.0, -10050.0)),
    ("s4b", "ks076_s4b_laurentius", "KS-076 S4b Weidestrasse / St. Laurentius & Kiosk Niemeyer",
     (6620.0, 6712.0, -10850.0, -10050.0)),
    ("s5a", "ks076_s5a_alt_philippinenhof", "KS-076 S5a Alt Philippinenhof West",
     (6712.0, 6920.0, -10850.0, -10050.0)),
    ("s5b", "ks076_s5b_philippinenhof_ost", "KS-076 S5b Philippinenhof Ost",
     (6920.0, 7400.0, -10850.0, -10050.0)),
]

PARENT_KEY = {
    "n4a": "n4", "n4b": "n4", "s1a": "s1", "s1b": "s1",
    "s2a": "s2", "s2b": "s2", "s5a": "s5", "s5b": "s5",
}


def pkey(key):
    return PARENT_KEY.get(key, key)


# Outer sector bbox inset used for footprint fitting (never clip at internal block cuts!)
OUTER_FIT_RECT = (5800.15, 7399.85, -10849.85, -9399.85)

STVO_ATLAS_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00),
    "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00),
    "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50),
    "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50),
    "Z286": (0.75, 0.00, 1.00, 0.50),
}

# (cx, cz, text, bg_rgb, fg_rgb, radius tolerance)
SIGN_TABLE = [
    (5942.9, -9624.8, "TEDOX", (168, 22, 28), (250, 248, 242), 6.0),
    (5816.8, -9714.6, "REWE", (196, 24, 32), (250, 248, 242), 6.0),
    (6118.1, -9605.0, "ALDI", (0, 72, 150), (255, 255, 255), 6.0),
    (6214.6, -9676.8, "LIDL", (0, 82, 148), (255, 218, 40), 6.0),
    (6471.0, -10221.7, "NAHKAUF", (205, 20, 40), (255, 252, 246), 5.0),
    (6269.0, -9579.1, "BECKER SONDERPOSTEN", (232, 122, 20), (25, 25, 25), 5.0),
    (5920.0, -9839.2, "WERNER STANGE", (32, 58, 104), (246, 246, 242), 5.0),
    (6168.8, -9569.0, "OUTLAW KASSEL", (28, 28, 32), (246, 246, 242), 5.0),
    (6012.9, -9559.7, "FATIH CAMII", (0, 105, 68), (250, 248, 240), 5.0),
    (6561.4, -9817.8, "SPORTHALLE HEGELSBERG", (40, 62, 96), (246, 246, 242), 6.0),
    (6556.7, -9759.0, "SCHULE HEGELSBERG", (32, 58, 92), (246, 246, 242), 6.0),
    (6564.9, -10420.7, "SCHULE PHILIPPINENHOF", (32, 58, 92), (246, 246, 242), 6.0),
    (6563.1, -10067.2, "SPIELHAUS", (110, 64, 30), (248, 242, 230), 5.0),
    (6362.0, -9715.7, "ROSSMANN", (200, 20, 48), (255, 250, 248), 5.0),
    (6313.5, -10136.0, "BAECKEREI RIEDE", (92, 54, 30), (250, 236, 210), 5.0),
    (6069.1, -9570.4, "SPAR EXPRESS", (0, 124, 58), (255, 255, 255), 5.0),
    (6707.8, -10319.5, "KIOSK NIEMEYER", (26, 68, 128), (248, 248, 246), 5.0),
    (5813.8, -10153.1, "MUEHLENLADEN", (108, 70, 40), (250, 246, 236), 5.0),
    (6117.4, -9414.6, "ANKA MARKT", (26, 104, 56), (252, 250, 244), 5.0),
    (6139.2, -9460.0, "FRAEULEIN KLECKS", (184, 62, 108), (252, 248, 246), 5.0),
    (6426.6, -10190.5, "BUERGERHAUS", (28, 66, 108), (248, 244, 232), 5.0),
    (6111.2, -9890.8, "KITA AHNABREITE", (206, 142, 32), (32, 28, 22), 5.0),
    (6528.0, -10376.2, "KITA PHILIPPINENHOF", (206, 142, 32), (32, 28, 22), 26.0),
    (6587.7, -10481.1, "SCHULE AM WARTEBERG", (32, 58, 92), (246, 246, 242), 6.0),
]

# Candidate stop shelter / furniture anchor coordinates per block (safe_spot nudge applied)
SHELTER_ANCHORS = {
    "n1a": [(5866.0, -9690.0)],
    "n1b": [(6158.0, -9414.0), (6022.0, -9668.0)],
    "n2": [(6225.0, -9668.0)],
    "n3": [(6380.0, -9736.0)],
    "n4": [(6560.0, -9742.0)],
    "s1": [(5964.0, -10122.0)],
    "s2": [(6165.0, -10295.0), (6262.0, -10108.0)],
    "s3a": [(6444.0, -10242.0)],
    "s3b": [(6472.0, -10232.0)],
    "s4a": [(6564.0, -10086.0)],
    "s4b": [(6652.0, -10108.0)],
    "s5": [(6770.0, -10315.0), (6978.0, -10308.0)],
}
SIGNAL_ANCHORS = {
    "n1a": [(5884.0, -9646.0)],
    "n1b": [(6137.6, -9419.7), (6148.5, -9431.3)],
    "n2": [(6191.3, -9368.6), (6181.9, -9377.9)],
    "n3": [(6407.8, -9139.8), (6361.7, -9626.2)],
    "n4": [(6522.6, -9272.9), (6529.0, -9263.1)],
    "s1": [], "s2": [], "s3a": [], "s3b": [], "s4a": [], "s4b": [], "s5": [],
}
HEDGE_ANCHORS = {
    "n1a": [(5868.0, -9745.0), (5910.0, -9850.0), (5876.0, -9810.0)],
    "n1b": [(6025.0, -9780.0), (6090.0, -9890.0), (6005.0, -9560.0)],
    "n2": [(6240.0, -9490.0), (6210.0, -9800.0), (6300.0, -9620.0)],
    "n3": [(6350.0, -9800.0), (6430.0, -9560.0), (6380.0, -9460.0)],
    "n4": [(6760.0, -9650.0), (6740.0, -9860.0), (7000.0, -9800.0), (6620.0, -9620.0)],
    "s1": [(5900.0, -10220.0), (6040.0, -10400.0), (5940.0, -10620.0)],
    "s2": [(6200.0, -10520.0), (6260.0, -10320.0), (6180.0, -10190.0)],
    "s3a": [(6380.0, -10450.0), (6440.0, -10180.0), (6400.0, -10650.0)],
    "s3b": [(6470.0, -10710.0), (6480.0, -10300.0)],
    "s4a": [(6540.0, -10220.0), (6560.0, -10680.0), (6580.0, -10100.0)],
    "s4b": [(6620.0, -10540.0), (6685.0, -10360.0), (6650.0, -10250.0)],
    "s5": [(6860.0, -10260.0), (7050.0, -10340.0), (6900.0, -10520.0)],
}
TREE_COUNTS = {"n1a": 40, "n1b": 60, "n2": 96, "n3": 104,
               "n4a": 74, "n4b": 60, "s1a": 68, "s1b": 46,
               "s2a": 46, "s2b": 66, "s3a": 80, "s3b": 32,
               "s4a": 64, "s4b": 52, "s5a": 66, "s5b": 58}

# Curated forecourt slabs: key -> [(label, cx, cz, half_w, half_d, mat, cars)]
# Coordinates verified against FSB asphalt / building footprints; clipped to block rect.
FORECOURTS = {
    "n1a": [("REWE_N", 5816.0, -9670.0, 30.0, 17.0, "concrete_block_de", 5),
            ("TEDOX_N", 5918.0, -9598.0, 25.0, 17.0, "concrete_block_de", 4),
            ("TEDOX_E", 5966.0, -9654.0, 18.0, 16.0, "cobble_cool_de", 2),
            ("WERNER", 5920.0, -9845.0, 12.0, 10.0, "cobble_cool_de", 1)],
    "n1b": [("ALDI_N", 6116.0, -9580.0, 33.0, 17.0, "concrete_block_de", 6),
            ("SPAR_E", 6085.0, -9560.0, 17.0, 13.0, "concrete_block_de", 2),
            ("FATIH_N", 6015.0, -9538.0, 17.0, 11.0, "block_warm_de", 2),
            ("OUTLAW_N", 6172.0, -9540.0, 12.0, 12.0, "cobble_cool_de", 2)],
    "n2": [("LIDL_NW", 6196.0, -9702.0, 21.0, 13.0, "concrete_block_de", 5),
           ("LIDL_NE", 6238.0, -9672.0, 13.0, 19.0, "concrete_block_de", 4),
           ("LIDL_SE", 6242.0, -9652.0, 11.0, 15.0, "cobble_cool_de", 3),
           ("BECKER_NW", 6248.0, -9622.0, 25.0, 13.0, "concrete_block_de", 5),
           ("BECKER_W", 6225.0, -9580.0, 15.0, 33.0, "concrete_block_de", 5),
           ("BECKER_S", 6270.0, -9525.0, 33.0, 12.0, "cobble_cool_de", 4)],
    "n3": [("ROSSMANN_NW", 6345.0, -9742.0, 17.0, 13.0, "concrete_block_de", 4),
           ("ROSSMANN_E", 6390.0, -9720.0, 11.0, 21.0, "concrete_block_de", 3),
           ("ZION_N", 6405.0, -9855.0, 24.0, 9.0, "block_warm_de", 2)],
    "n4": [("SPORT_N", 6555.0, -9855.0, 25.0, 11.0, "concrete_block_de", 5),
           ("SCHULE_E", 6600.0, -9760.0, 19.0, 17.0, "concrete_block_de", 4),
           ("SCHULE_W", 6510.0, -9772.0, 13.0, 15.0, "cobble_cool_de", 3),
           ("MARIEN_N", 6920.0, -9825.0, 19.0, 13.0, "concrete_block_de", 3)],
    "s1": [("MUEHLEN_N", 5812.0, -10130.0, 23.0, 13.0, "concrete_block_de", 4),
           ("MUEHLEN_S", 5810.0, -10172.0, 21.0, 11.0, "block_warm_de", 3),
           ("KITA_AHNA", 6100.0, -9860.0, 10.0, 12.0, "concrete_block_de", 2),
           ("S1_B", 6040.0, -10410.0, 15.0, 9.0, "cobble_cool_de", 2)],
    "s2": [("RIEDE_N", 6302.0, -10120.0, 23.0, 17.0, "concrete_block_de", 4),
           ("RIEDE_S", 6310.0, -10158.0, 25.0, 13.0, "block_warm_de", 3),
           ("S2_C", 6188.0, -10275.0, 17.0, 9.0, "cobble_cool_de", 2),
           ("S2_D", 6270.0, -10335.0, 15.0, 9.0, "concrete_block_de", 2)],
    "s3a": [("BUERGER_N", 6430.0, -10158.0, 17.0, 17.0, "concrete_block_de", 4),
            ("S3A_X", 6380.0, -10255.0, 15.0, 9.0, "block_warm_de", 2)],
    "s3b": [("NAHKAUF_E", 6488.0, -10210.0, 16.0, 25.0, "concrete_block_de", 5),
            ("NAHKAUF_S", 6475.0, -10252.0, 22.0, 12.0, "concrete_block_de", 3)],
    "s4a": [("SPIELHAUS_S", 6560.0, -10062.0, 21.0, 15.0, "concrete_block_de", 4),
            ("SPIELHAUS_W", 6540.0, -10075.0, 15.0, 17.0, "block_warm_de", 3),
            ("S4A_X", 6560.0, -10355.0, 15.0, 11.0, "cobble_cool_de", 2),
            ("S4A_Y", 6580.0, -10675.0, 21.0, 9.0, "concrete_block_de", 2)],
    "s4b": [("KIOSK_E", 6724.0, -10325.0, 18.0, 21.0, "concrete_block_de", 3),
            ("LAUR_W", 6665.0, -10070.0, 17.0, 13.0, "block_warm_de", 1)],
    "s5": [("S5_A", 6770.0, -10310.0, 21.0, 11.0, "cobble_cool_de", 3),
           ("S5_B", 6820.0, -10415.0, 19.0, 9.0, "concrete_block_de", 2),
           ("S5_C", 7040.0, -10520.0, 23.0, 9.0, "concrete_block_de", 2)],
}

# Curated pylon signs: key -> [(sign_key_text, wx, wz, yaw_deg)]
PYLON_ANCHORS = {
    "n1a": [("REWE", 5850.0, -9668.0, 15.0), ("TEDOX", 5964.0, -9598.0, 25.0)],
    "n1b": [("ALDI", 6138.0, -9562.0, 10.0)],
    "n2": [("LIDL", 6218.0, -9690.0, 35.0), ("BECKER SONDERPOSTEN", 6238.0, -9558.0, 20.0)],
    "n3": [("ROSSMANN", 6342.0, -9746.0, 30.0)],
    "s1": [("MUEHLENLADEN", 5838.0, -10152.0, 0.0)],
    "s2": [("BAECKEREI RIEDE", 6298.0, -10150.0, 0.0)],
    "s3b": [("NAHKAUF", 6492.0, -10242.0, 90.0)],
    "s4a": [("SPIELHAUS", 6544.0, -10092.0, 0.0)],
    "s4b": [("KIOSK NIEMEYER", 6714.0, -10342.0, 0.0)],
}

# Cart corral anchors (supermarket forecourts): key -> [(wx, wz, yaw_deg)]
CORRAL_ANCHORS = {
    "n1a": [(5846.0, -9672.0, 0.0), (5942.0, -9604.0, 15.0)],
    "n1b": [(6126.0, -9572.0, 0.0)],
    "n2": [(6212.0, -9692.0, 30.0), (6244.0, -9612.0, 0.0), (6236.0, -9576.0, 90.0)],
    "n3": [(6352.0, -9738.0, 25.0)],
    "s3b": [(6482.0, -10220.0, 90.0)],
}

GLOBAL_TREES = []
OTHER_TREES = []
FORECOURT_RECTS = []
FORECOURT_CARS = []
RETAIL_ISLANDS_BY_PK = {}

# PBR tinted wall / roof palettes (registered per-scene, cheap small diff tiles)
EXTRA_PBR_WALLS = {
    "plaster_sand_de": ("painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", (1.12, 1.03, 0.83), 256),
    "plaster_ochre_de": ("painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", (1.20, 0.94, 0.60), 256),
    "plaster_sage_de": ("painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", (0.82, 0.93, 0.78), 256),
    "plaster_rose_de": ("painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", (1.10, 0.84, 0.77), 256),
    "plaster_sky_de": ("painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", (0.78, 0.88, 0.98), 256),
    "plaster_white_de": ("painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", (1.24, 1.22, 1.14), 256),
    "plaster_terracotta_de": ("painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", (1.06, 0.72, 0.56), 256),
    "plaster_mint_de": ("painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", (0.84, 0.97, 0.89), 256),
    "brick_dark_de": ("red_brick_03_diff.jpg", "red_brick_03_nor.jpg", "red_brick_03_rough.jpg", (0.70, 0.62, 0.58), 256),
    "brick_sand_de": ("brick_wall_001_diff.jpg", "brick_wall_001_nor.jpg", "brick_wall_001_rough.jpg", (0.98, 0.93, 0.86), 256),
    "brick_ochre_de": ("brick_wall_001_diff.jpg", "brick_wall_001_nor.jpg", "brick_wall_001_rough.jpg", (1.04, 0.88, 0.68), 256),
    "brick_grey_de": ("brick_wall_001_diff.jpg", "brick_wall_001_nor.jpg", "brick_wall_001_rough.jpg", (0.82, 0.82, 0.83), 256),
}
EXTRA_PBR_ROOFS = {
    "roof_clay_dark_de": ("clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg", (0.66, 0.50, 0.44), 256),
    "roof_clay_orange_de": ("clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg", (1.04, 0.74, 0.54), 256),
    "roof_slate_dark_de": ("roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg", None, (0.60, 0.62, 0.68), 256),
    "roof_slate_blue_de": ("roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg", None, (0.68, 0.76, 0.86), 256),
    "roof_green_de": ("corrugated_iron_diff.jpg", "corrugated_iron_nor.jpg", "corrugated_iron_rough.jpg", (0.42, 0.54, 0.48), 256),
    "roof_zion_slate_de": ("roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg", None, (0.44, 0.49, 0.60), 256),
    "roof_zion_charcoal_de": ("roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg", None, (0.26, 0.29, 0.35), 256),
    "roof_laurentius_slate_de": ("roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg", None, (0.40, 0.43, 0.50), 256),
}


# ---------------------------------------------------------------------------
# Extra solid materials (zero texture-byte cost!)
# ---------------------------------------------------------------------------
def register_extra_mats(scene):
    mb = scene.mat_bank
    # Cap all PBR base presets at 256 px -> saves ~40-55% image bytes per GLB
    for _k, _sp in list(mb._tex_specs.items()):
        if isinstance(_sp, dict) and int(_sp.get("max_dim", 512)) > 256:
            _sp["max_dim"] = 256
    if "grass" in mb._tex_specs:
        mb._tex_specs["grass"]["max_dim"] = 256
    # Register tinted PBR wall / roof variants (small 256 px diff/nor tiles -> tiny GLB cost)
    for key, (diff, nor, rough, tint, md) in EXTRA_PBR_WALLS.items():
        if key not in mb._tex_specs:
            mb._tex_specs[key] = {
                "diff": diff, "nor": nor, "rough": rough,
                "tint": tint, "roughness": 0.84, "metallic": 0.0,
                "nor_strength": 0.60, "max_dim": md,
            }
    for key, (diff, nor, rough, tint, md) in EXTRA_PBR_ROOFS.items():
        if key not in mb._tex_specs:
            mb._tex_specs[key] = {
                "diff": diff, "nor": nor, "rough": rough,
                "tint": tint, "roughness": 0.78, "metallic": 0.03,
                "nor_strength": 0.80, "max_dim": md,
            }
    for name, rgb, rough, metal, spec in (
        ("PlasterOchreDE", (0.82, 0.68, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.63, 0.68, 0.59), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.78, 0.63, 0.56), 0.82, 0.0, 0.22),
        ("PlasterSlateBlueDE", (0.52, 0.60, 0.67), 0.82, 0.0, 0.22),
        ("SandstoneBuffDE", (0.74, 0.65, 0.50), 0.84, 0.0, 0.22),
        ("ConcreteLightDE", (0.70, 0.70, 0.68), 0.86, 0.0, 0.20),
        ("BrickSandSolidDE", (0.72, 0.56, 0.42), 0.86, 0.0, 0.20),
        ("PlasterWhiteDE", (0.88, 0.87, 0.83), 0.82, 0.0, 0.22),
        ("GreenhouseGlassDE", (0.58, 0.68, 0.64), 0.38, 0.10, 0.42),
        ("RoofMembraneDarkDE", (0.20, 0.21, 0.22), 0.86, 0.0, 0.20),
        ("GoldCrossDE", (0.84, 0.68, 0.22), 0.32, 0.86, 0.46),
        ("CopperDomeDE", (0.24, 0.52, 0.42), 0.60, 0.28, 0.30),
        ("AcousticSlatDE", (0.26, 0.17, 0.10), 0.80, 0.0, 0.20),
        ("ShopRedAwningDE", (0.54, 0.09, 0.09), 0.74, 0.0, 0.20),
        ("ShopGreenAwningDE", (0.09, 0.32, 0.18), 0.74, 0.0, 0.20),
        ("ShopBlueAwningDE", (0.08, 0.20, 0.44), 0.74, 0.0, 0.20),
        ("LidlBlueDE", (0.05, 0.20, 0.54), 0.42, 0.12, 0.36),
        ("LidlYellowDE", (0.88, 0.72, 0.10), 0.46, 0.08, 0.34),
        ("LidlRedDE", (0.64, 0.07, 0.09), 0.44, 0.12, 0.36),
        ("AldiBlueDE", (0.03, 0.20, 0.52), 0.44, 0.12, 0.36),
        ("ReweRedDE", (0.62, 0.05, 0.10), 0.44, 0.10, 0.34),
        ("TedoxRedDE", (0.60, 0.06, 0.08), 0.46, 0.10, 0.34),
        ("NahkaufRedDE", (0.68, 0.05, 0.10), 0.44, 0.10, 0.34),
        ("CatenaryMastGreenDE", (0.16, 0.24, 0.18), 0.56, 0.34, 0.28),
        ("CatenaryWireSteelDE", (0.15, 0.16, 0.17), 0.46, 0.65, 0.30),
        ("TrafficSignalBlackDE", (0.05, 0.06, 0.06), 0.46, 0.30, 0.32),
        ("SignalRedDE", (0.78, 0.07, 0.05), 0.34, 0.05, 0.42),
        ("SignalGreenDE", (0.10, 0.66, 0.22), 0.34, 0.05, 0.42),
        ("SignalAmberDE", (0.86, 0.58, 0.05), 0.34, 0.05, 0.42),
        ("RM_ZebraCrossingDE", (0.86, 0.86, 0.83), 0.72, 0.0, 0.24),
        ("RM_ZebraWhite", (0.92, 0.92, 0.89), 0.64, 0.0, 0.24),
        ("RM_LaneLineWhite", (0.90, 0.90, 0.87), 0.66, 0.0, 0.22),
        ("RM_ParkingStripeWhite", (0.90, 0.90, 0.87), 0.68, 0.0, 0.22),
        ("RM_TramRailSteel", (0.28, 0.29, 0.31), 0.30, 0.86, 0.50),
        ("ShutterGreenDE", (0.11, 0.28, 0.17), 0.72, 0.0, 0.22),
        ("ShutterBurgundyDE", (0.36, 0.08, 0.10), 0.72, 0.0, 0.22),
        ("ShutterGreyDE", (0.36, 0.39, 0.42), 0.72, 0.0, 0.22),
        ("ShutterCreamDE", (0.78, 0.74, 0.64), 0.72, 0.0, 0.22),
        ("DownpipeZincDE", (0.34, 0.36, 0.39), 0.44, 0.70, 0.34),
        ("SolarPanelDE", (0.04, 0.07, 0.14), 0.24, 0.20, 0.44),
        ("PorchTimberDE", (0.32, 0.20, 0.11), 0.78, 0.0, 0.22),
        ("DormerTrimDE", (0.86, 0.85, 0.80), 0.74, 0.0, 0.24),
        ("RoofRidgeDarkDE", (0.16, 0.17, 0.19), 0.66, 0.10, 0.26),
        # Cycle 4: NVV / KVG transit + street life solids (zero texture bytes)
        ("NVV_WhiteDE", (0.93, 0.93, 0.90), 0.36, 0.06, 0.34),
        ("NVV_BlueDE", (0.035, 0.17, 0.46), 0.38, 0.08, 0.34),
        ("NVV_GreenDE", (0.07, 0.40, 0.18), 0.38, 0.08, 0.34),
        ("BusRoofGreyDE", (0.70, 0.71, 0.72), 0.52, 0.16, 0.30),
        ("TramGlassDE", (0.045, 0.06, 0.085), 0.16, 0.24, 0.48),
        ("HeadlightWhiteDE", (0.95, 0.94, 0.86), 0.20, 0.10, 0.44),
        ("PlanterSoilDE", (0.17, 0.12, 0.075), 0.94, 0.0, 0.10),
        ("BenchSteelDE", (0.24, 0.26, 0.28), 0.42, 0.66, 0.36),
        # Cycle 4: lawn / garden soil / allotment patches (tiny 256px grass tile reused)
        ("AllotmentSoilDE", (0.17, 0.12, 0.075), 0.94, 0.0, 0.10),
        # Cycle 5: vehicle glass reflection / interior silhouettes, flower borders
        ("TramGlassReflectDE", (0.22, 0.29, 0.36), 0.10, 0.35, 0.60),
        ("TramInteriorDE", (0.10, 0.11, 0.12), 0.82, 0.0, 0.12),
        ("NVV_DarkTrimDE", (0.045, 0.05, 0.06), 0.55, 0.15, 0.28),
        ("PostYellowDE", (0.94, 0.74, 0.06), 0.55, 0.08, 0.32),
        ("FlowerYellowDE", (0.82, 0.66, 0.12), 0.90, 0.0, 0.10),
        ("FlowerLavenderDE", (0.48, 0.36, 0.68), 0.90, 0.0, 0.10),
        # Cycle 7: glass sky reflection, cast-iron lantern glow
        ("TramGlassSkyDE", (0.36, 0.46, 0.58), 0.07, 0.52, 0.68),
        ("LampGlowWarmDE", (0.98, 0.88, 0.62), 0.22, 0.05, 0.42),
        # Cycle 8: vehicle cabin depth + translucent glass (BLEND mats built lazily below)
        ("CabinWallDE", (0.52, 0.55, 0.58), 0.82, 0.0, 0.16),
        # Cycle 9: dark seat/dash/driver silhouettes read against the light cabin wall
        ("CabinSeatDE", (0.085, 0.095, 0.11), 0.80, 0.0, 0.14),
        ("CabinDashDE", (0.045, 0.05, 0.06), 0.70, 0.05, 0.20),
        ("CabinFloorDE", (0.12, 0.125, 0.13), 0.88, 0.0, 0.12),
        # Cycle 10: lighter headliner + warmer seat trim for deeper cabin parallax contrast
        ("CabinHeadlinerDE", (0.70, 0.72, 0.73), 0.86, 0.0, 0.14),
        ("CabinSeatTrimDE", (0.32, 0.34, 0.37), 0.80, 0.0, 0.16),
        # Cycle 10: roof ballast gravel + roof paver pads
        ("RoofBallastDE", (0.30, 0.31, 0.33), 0.92, 0.0, 0.10),
        ("RoofPaverDE", (0.62, 0.62, 0.60), 0.88, 0.0, 0.14),
        # Cycle 9: per-retailer roof-plant accent colors
        ("RetailOrangeDE", (0.86, 0.43, 0.06), 0.46, 0.10, 0.34),
        ("RetailRedDE", (0.76, 0.06, 0.13), 0.44, 0.10, 0.34),
    ):
        mb.register_solid_mat(name, rgb, rough, metal, spec)
    # Cycle 8: real glTF alphaMode=BLEND vehicle glazing. Blender wipes bpy.data on each
    # export_scene reset, so build these lazily inside mat_bank.get().
    if not getattr(mb, "_ks_blend_hooked", False):
        _orig_get = mb.get
        _BLEND_SPECS = {
            # Cycle 9: lower alpha so seat/dash/stanchion silhouettes behind the glazing read clearly
            # Cycle 10: slightly clearer glazing so deep cabin silhouettes read at oblique angles
            "VehGlassBlueDE": ((0.40, 0.54, 0.68), 0.30, 0.06, 0.16, 0.84, 0.82),
            "VehGlassSmokeDE": ((0.14, 0.18, 0.24), 0.36, 0.08, 0.14, 0.78, 0.66),
        }

        def _ks_get(name):
            sp = _BLEND_SPECS.get(name)
            if sp is not None:
                import bpy
                if name in bpy.data.materials:
                    return bpy.data.materials[name]
                rgb, alpha, rough, metal, spec_, coat = sp
                mat = bpy.data.materials.new(name=name)
                mat.use_nodes = True
                mat.use_backface_culling = False
                if hasattr(mat, "blend_method"):
                    mat.blend_method = "BLEND"
                if hasattr(mat, "surface_render_method"):
                    mat.surface_render_method = "BLENDED"
                if hasattr(mat, "show_transparent_back"):
                    mat.show_transparent_back = True
                nt = mat.node_tree
                nt.nodes.clear()
                out = nt.nodes.new("ShaderNodeOutputMaterial")
                bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
                bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
                bsdf.inputs["Roughness"].default_value = float(rough)
                bsdf.inputs["Metallic"].default_value = float(metal)
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = float(spec_)
                if "Coat Weight" in bsdf.inputs:
                    bsdf.inputs["Coat Weight"].default_value = float(coat)
                    bsdf.inputs["Coat Roughness"].default_value = 0.05
                bsdf.inputs["Alpha"].default_value = float(alpha)
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = 0.0
                nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
                return mat
            return _orig_get(name)
        mb.get = _ks_get
        mb._ks_blend_hooked = True


# ---------------------------------------------------------------------------
# Polygon helpers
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
        return 0.0, 0.0
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def clean_poly(poly, tol=0.35, angle_tol=0.04, max_pts=12):
    out = []
    for p in poly:
        q = (float(p[0]), float(p[1]))
        if not out or math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) >= tol:
            out.append(q)
    if len(out) >= 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < tol:
        out.pop()
    changed = True
    while changed and len(out) >= 4:
        changed = False
        res = []
        n = len(out)
        for i in range(n):
            a = out[(i - 1) % n]
            b = out[i]
            c = out[(i + 1) % n]
            cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            la = math.hypot(b[0] - a[0], b[1] - a[1])
            lc = math.hypot(c[0] - b[0], c[1] - b[1])
            if abs(cross) / (la * lc + 1e-9) < angle_tol:
                changed = True
            else:
                res.append(b)
        if len(res) >= 3:
            out = res
        else:
            break
    if len(out) > max_pts:
        step = len(out) / float(max_pts)
        out = [out[int(i * step) % len(out)] for i in range(max_pts)]
    return out


def ensure_ccw(pts):
    if poly_signed_area(pts) > 0.0:
        return list(reversed(pts))
    return list(pts)


def shrink_toward_centroid(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def poly_is_convex(pts):
    n = len(pts)
    if n <= 4:
        return True
    sgn = None
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        c = pts[(i + 2) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cr) < 1e-5:
            continue
        s = 1 if cr > 0 else -1
        if sgn is None:
            sgn = s
        elif s != sgn:
            return False
    return True


def clip_poly_rect(poly, rect):
    """Sutherland-Hodgman clip of polygon to axis-aligned rect (x0, x1, z0, z1)."""
    x0, x1, z0, z1 = rect
    pts = [(float(p[0]), float(p[1])) for p in poly]
    if len(pts) >= 2 and abs(pts[0][0] - pts[-1][0]) < 1e-6 and abs(pts[0][1] - pts[-1][1]) < 1e-6:
        pts = pts[:-1]

    def clip_edge(pts_in, inside, intersect):
        if not pts_in:
            return []
        out = []
        prev = pts_in[-1]
        prev_in = inside(prev)
        for cur in pts_in:
            cur_in = inside(cur)
            if cur_in:
                if not prev_in:
                    out.append(intersect(prev, cur))
                out.append(cur)
            elif prev_in:
                out.append(intersect(prev, cur))
            prev, prev_in = cur, cur_in
        return out

    def make_ix(axis, val):
        def f(a, b):
            t = (val - a[axis]) / ((b[axis] - a[axis]) or 1e-9)
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) if axis == 0 else (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        return f

    pts = clip_edge(pts, lambda p: p[0] >= x0, make_ix(0, x0))
    pts = clip_edge(pts, lambda p: p[0] <= x1, make_ix(0, x1))
    pts = clip_edge(pts, lambda p: p[1] >= z0, make_ix(1, z0))
    pts = clip_edge(pts, lambda p: p[1] <= z1, make_ix(1, z1))
    return pts


def _covers_asphalt(scene, x, z, pad=0.0):
    fsb = scene.fsb
    if tm_is_asphalt(fsb, x, z):
        return True
    if pad <= 0.0:
        return False
    for ox, oz in ((pad, 0), (-pad, 0), (0, pad), (0, -pad)):
        if tm_is_asphalt(fsb, x + ox, z + oz):
            return True
    return False


def footprint_clear_of_asphalt(scene, pts, pad=0.25, min_area=12.0):
    n = len(pts)
    if n < 3 or abs(poly_signed_area(pts)) < min_area:
        return False
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(1, int(math.ceil(seg / 0.8)))
        for k in range(ns + 1):
            t = k / float(ns)
            x = a[0] + (b[0] - a[0]) * t
            z = a[1] + (b[1] - a[1]) * t
            if _covers_asphalt(scene, x, z, pad=pad):
                return False
    cx, cz = poly_centroid(pts)
    if _covers_asphalt(scene, cx, cz, pad=0.0):
        return False
    for i in range(n):
        for f in (0.5,):
            x = cx + (pts[i][0] - cx) * f
            z = cz + (pts[i][1] - cz) * f
            if _covers_asphalt(scene, x, z, pad=0.0):
                return False
    return True


def fit_footprint_clear(scene, raw_poly, rect, min_area=12.0, pad=0.28, max_pts=10):
    for tol, atol in ((0.38, 0.045), (0.30, 0.06)):
        cp = clean_poly(raw_poly, tol=tol, angle_tol=atol, max_pts=max_pts + 4)
        if len(cp) < 3:
            continue
        cp = clip_poly_rect(cp, rect)
        if len(cp) < 3:
            continue
        cp = ensure_ccw(cp)
        for fac in (1.0, 0.97, 0.94, 0.90, 0.86, 0.82, 0.78, 0.74, 0.70, 0.65, 0.60, 0.55, 0.50, 0.44, 0.38, 0.32, 0.26, 0.21, 0.16):
            test = cp if fac == 1.0 else shrink_toward_centroid(cp, fac)
            if abs(poly_signed_area(test)) < min_area:
                break
            if footprint_clear_of_asphalt(scene, test, pad=pad, min_area=min_area):
                if len(test) > max_pts:
                    test = clean_poly(test, tol=0.35, angle_tol=0.08, max_pts=max_pts)
                    if len(test) < 3 or abs(poly_signed_area(test)) < min_area:
                        continue
                return test
    return None


def is_clear_of_asphalt(scene, wx, wz, pad=1.0):
    for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad),
                   (pad * 0.71, pad * 0.71), (-pad * 0.71, pad * 0.71),
                   (pad * 0.71, -pad * 0.71), (-pad * 0.71, -pad * 0.71)):
        if tm_is_asphalt(scene.fsb, wx + ox, wz + oz):
            return False
    return True


def is_clear_of_boxes(wx, wz, footprints, margin=4.0):
    for cx, cz, r in footprints:
        if math.hypot(wx - cx, wz - cz) < r + margin:
            return False
    return True


def safe_spot(scene, wx, wz, footprints, pad=1.0, bld_margin=2.0, max_r=5.0):
    def ok(x, z):
        return is_clear_of_asphalt(scene, x, z, pad=pad) and is_clear_of_boxes(x, z, footprints, margin=bld_margin)

    if ok(wx, wz):
        return (wx, wz)
    for r in (0.6, 1.0, 1.5, 2.0, 2.8, 3.6, 4.5, 5.5, max_r):
        if r > max_r + 0.01:
            break
        for k in range(12):
            ang = math.tau * k / 12.0
            x, z = wx + math.cos(ang) * r, wz + math.sin(ang) * r
            if ok(x, z):
                return (x, z)
    return None


def ground_min(scene, wx, wz, r=0.5):
    vals = [float(scene.fsb.surface_y(wx, wz, mode="max_ground"))]
    for k in range(6):
        a = k * math.pi / 3.0
        vals.append(float(scene.fsb.surface_y(wx + r * math.cos(a), wz + r * math.sin(a), mode="max_ground")))
    return min(vals)


# ---------------------------------------------------------------------------
# Low-level mesh emitters (world coords -> scene local)
# ---------------------------------------------------------------------------
def _emit_quad(scene, pts_w, mat, uvs=None, out_n=None, smooth=False):
    lpts = [scene.to_local(*p) for p in pts_w]
    if uvs is None:
        u0, v0 = 0.0, 0.0
        Lu = math.sqrt((lpts[1][0] - lpts[0][0]) ** 2 + (lpts[1][1] - lpts[0][1]) ** 2 + (lpts[1][2] - lpts[0][2]) ** 2) / 2.0
        Lv = math.sqrt((lpts[3][0] - lpts[0][0]) ** 2 + (lpts[3][1] - lpts[0][1]) ** 2 + (lpts[3][2] - lpts[0][2]) ** 2) / 2.0
        uvs = [(u0, v0), (u0 + Lu, v0), (u0 + Lu, v0 + Lv), (u0, v0 + Lv)]
    if out_n is not None:
        e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
        e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1], lpts[3][2] - lpts[0][2])
        fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        on = (out_n[0], -out_n[2], out_n[1])
        if fn[0] * on[0] + fn[1] * on[1] + fn[2] * on[2] < 0.0:
            lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in lpts]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def _emit_tri(scene, pts_w, mat, uvs=None, out_n=None, smooth=False):
    lpts = [scene.to_local(*p) for p in pts_w]
    if uvs is None:
        uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
    if out_n is not None:
        e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
        e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
        fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        on = (out_n[0], -out_n[2], out_n[1])
        if fn[0] * on[0] + fn[1] * on[1] + fn[2] * on[2] < 0.0:
            lpts = [lpts[0], lpts[2], lpts[1]]
            uvs = [uvs[0], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in lpts]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat, skip_bottom=True):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat, skip_bottom=skip_bottom)


def add_world_cyl(scene, wx, wz, y0, y1, radius, mat, segs=10, cap_top=True):
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    scene.mesh.add_cylinder_world(wx - ax, -(wz - az), y0 - ay, y1 - ay, radius, mat, segs=segs, cap_top=cap_top)


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat, uv_scale=None):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners_w = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners_w.append((wx + lx * ca + lz * sa, wz - lx * sa + lz * ca))
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    lb = [scene.to_local(cx_, ybot, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, ytop, cz_) for cx_, cz_ in corners_w]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, uv_scale=uv_scale, force_up=True)
    scene.mesh.add_quad_auto_uv(lb[3], lb[2], lb[1], lb[0], mat, uv_scale=uv_scale, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat, uv_scale=uv_scale)


def add_wire_segment(scene, x0, y0, z0, x1, y1, z1, mat, thick=0.022):
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 0.05:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    hx, hz = -uz, ux
    hl = math.hypot(hx, hz) or 1.0
    ax_, az_ = hx / hl * thick, hz / hl * thick
    cx_ = uy * az_
    cy_ = uz * ax_ - ux * az_
    cz_ = -uy * ax_
    cL = math.sqrt(cx_ * cx_ + cy_ * cy_ + cz_ * cz_) or 1.0
    cx_, cy_, cz_ = cx_ / cL * thick, cy_ / cL * thick, cz_ / cL * thick

    def ring(x, y, z):
        return [
            (x + ax_ + cx_, y + cy_, z + az_ + cz_),
            (x - ax_ + cx_, y + cy_, z - az_ + cz_),
            (x - ax_ - cx_, y - cy_, z - az_ - cz_),
            (x + ax_ - cx_, y - cy_, z + az_ - cz_),
        ]

    l0 = [scene.to_local(*p) for p in ring(x0, y0, z0)]
    l1 = [scene.to_local(*p) for p in ring(x1, y1, z1)]
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(l0[i], l0[j], l1[j], l1[i], mat, uv_scale=2.0)


def add_sign_face(scene, fr, uc, yc, w, h, mat_key, d=0.12):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    y0, y1 = yc - h * 0.5, yc + h * 0.5

    def pt(u, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    pts = [pt(u0, y0), pt(u1, y0), pt(u1, y1), pt(u0, y1)]
    _emit_quad(scene, pts, mat_key, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(nx, 0, nz))


def emit_face_quad(scene, fr, u0, u1, y0, y1, d, mat, uv=(0.0, 0.0, 1.0, 1.0), out_d=None):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    pts = [pt(u0, y0), pt(u1, y0), pt(u1, y1), pt(u0, y1)]
    _emit_quad(scene, pts, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])], out_n=(nx, 0, nz))


def emit_window(scene, fr, uc, y0, ww, wh, frame_mat, framed=True, sill=False, shutter_mat=None):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y1 = y0 + wh
    if shutter_mat:
        sw = min(0.34, ww * 0.30)
        emit_face_quad(scene, fr, u0 - sw - 0.05, u0 - 0.02, y0 - 0.03, y1 + 0.03, 0.095, shutter_mat, uv=(0, 0, 1, 1))
        emit_face_quad(scene, fr, u1 + 0.02, u1 + sw + 0.05, y0 - 0.03, y1 + 0.03, 0.095, shutter_mat, uv=(0, 0, 1, 1))
    if framed:
        emit_face_quad(scene, fr, u0 - 0.08, u1 + 0.08, y0 - 0.07, y1 + 0.07, 0.035, frame_mat, uv=(0, 0, 1, 1))
    emit_face_quad(scene, fr, u0, u1, y0, y1, 0.055, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
    if sill:
        emit_face_quad(scene, fr, u0 - 0.14, u1 + 0.14, y0 - 0.13, y0 - 0.05, 0.13, "DormerTrimDE", uv=(0, 0, 1, 1))


def add_facade_kit(scene, bh, spec, idx, rng, density=0.85):
    """Cycle 2 residential facade kit: 3D balconies, entrance porches, bay windows,
    shutters, sills, dormers, eaves gutters + downpipes and bay divider strips."""
    edges = bh["edges"]
    n = len(edges)
    if n < 3:
        return
    ranks = sorted(range(n), key=lambda i: -edges[i]["L"])
    main_i = ranks[0]
    sec_i = ranks[1] if n > 1 else main_i
    ptop = bh["plinth_top"]
    eave = bh["eave_y"]
    floors = int(spec["floors"])
    floor_h = float(spec["floor_h"])
    wall = spec["wall"]
    role = spec["role"]
    roof = spec["roof"]
    area = abs(poly_signed_area(bh["fp"])) if bh["fp"] else 0.0
    if role in ("greenhouse", "garage", "commercial", "school", "church", "sports_hall"):
        # still allow gutter on sports hall / school not needed
        return

    # 1) Gutter + downpipes on BOTH pitched eaves (all n>=4 incl. nonconvex ridge roofs)
    if roof in ("gable", "hip") and not bh.get("roof_is_flat", False):
        if density >= 0.7 or (idx % 2 == 0):
            gutter_edges = [main_i, (main_i + 2) % 4] if n == 4 else ([main_i, sec_i] if edges[sec_i]["L"] >= 4.0 else [main_i])
            for ge in gutter_edges:
                e = edges[ge]
                L = e["L"]
                if L < 3.2:
                    continue
                emit_face_quad(scene, e, -0.15, L + 0.15, eave - 0.18, eave - 0.04, 0.16, "DownpipeZincDE", uv=(0, 0, 1, 1))
                # eave fascia shadow board (proud dark strip under gutter)
                emit_face_quad(scene, e, 0.0, L, eave - 0.34, eave - 0.06, 0.10, "DormerTrimDE", uv=(0, 0, 1, 1))
        if n >= 4 and (idx % 3 == 0) and density >= 0.5:
            xx, zz = edges[0]["p0"]
            nx, nz = edges[0]["nx"], edges[0]["nz"]
            add_world_box(scene, xx + nx * 0.11 - 0.045, ptop - 0.1, zz + nz * 0.11 - 0.045,
                          xx + nx * 0.11 + 0.045, eave - 0.06, zz + nz * 0.11 + 0.045, "DownpipeZincDE", skip_bottom=False)
        if n > 4 and (idx % 2 == 0) and density >= 0.5:
            xx, zz = edges[main_i]["p1"]
            nx, nz = edges[main_i]["nx"], edges[main_i]["nz"]
            add_world_box(scene, xx + nx * 0.11 - 0.045, ptop - 0.1, zz + nz * 0.11 - 0.045,
                          xx + nx * 0.11 + 0.045, eave - 0.06, zz + nz * 0.11 + 0.045, "DownpipeZincDE", skip_bottom=False)

    # 2) Dormers on main slope for pitched roofs (Cycle 5: also nonconvex ridge roofs)
    if spec.get("dormers", 0) > 0 and n >= 4 and roof in ("gable", "hip") and not bh.get("roof_is_flat", False):
        # place dormers along the longest edge slope
        e = edges[main_i]
        L = e["L"]
        nx, nz = e["nx"], e["nz"]
        r = bh["roof_h"]
        nd = int(spec["dormers"])
        if n > 4:
            nd = 1
        for k in range(nd):
            dw = min(1.55, max(1.15, L * 0.20)) if n == 4 else min(1.38, max(1.05, L * 0.15))
            dh = min(1.42, max(0.95, r * 0.50)) if n == 4 else min(1.22, max(0.88, r * 0.42))
            prot = 0.82 if n == 4 else 0.70
            if n > 4:
                # Cycle 6: ridge-distance check -> mid-slope placement, never on/above the ridge
                rc = bh.get("ridge")
                if not rc or rc.get("kind") == "apex":
                    continue
                uc = None
                px = pz = 0.0
                for cf in (0.36, 0.62, 0.48, 0.24, 0.76):
                    uc_try = L * cf
                    px_try = e["p0"][0] + e["ux"] * uc_try
                    pz_try = e["p0"][1] + e["uz"] * uc_try
                    rv = (px_try - rc["cx"]) * rc["vx"] + (pz_try - rc["cz"]) * rc["vz"]
                    sd_ = 1.0 if rc["vc"] >= rv else -1.0
                    rd = abs(rc["vc"] - rv)
                    if rd < 1.75 or rd > rc["width"] * 0.47:
                        continue
                    v_back = rv + sd_ * (prot + 0.40)
                    ry_back = rc["y_r"] - min(1.0, abs(v_back - rc["vc"]) / max(0.6, 0.5 * rc["width"])) * rc["rh"]
                    if (eave + 0.12 + dh + 0.10) > ry_back - 0.12:
                        continue
                    uc, px, pz = uc_try, px_try, pz_try
                    break
                if uc is None:
                    continue
            else:
                uc = L * (0.34 if nd == 1 else (0.28 + 0.44 * k))
                px = e["p0"][0] + e["ux"] * uc
                pz = e["p0"][1] + e["uz"] * uc
            dy0 = eave + 0.12
            if n == 4:
                # Cycle 7: keep 4-pt dormers below the ridge line (shallow roofs shrink or skip)
                ridge_y = eave + float(bh["roof_h"])
                max_dh = ridge_y - 0.42 - dy0
                if dh > max_dh:
                    dh = max_dh
                if dh < 0.55:
                    continue
            dy1 = dy0 + dh
            p_fx, p_fz = px + nx * prot, pz + nz * prot
            fr_d = {"p0": (p_fx, p_fz), "ux": e["ux"], "uz": e["uz"], "nx": nx, "nz": nz}
            # dormer front wall + glazing + trim
            emit_face_quad(scene, fr_d, -dw * 0.5, dw * 0.5, dy0, dy1, 0.0, wall, uv=(0, 0, 1, 1))
            emit_face_quad(scene, fr_d, -dw * 0.5 + 0.18, dw * 0.5 - 0.18, dy0 + 0.16, dy1 - 0.10, 0.03, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
            emit_face_quad(scene, fr_d, -dw * 0.5 - 0.05, dw * 0.5 + 0.05, dy1, dy1 + 0.16, 0.05, "DormerTrimDE", uv=(0, 0, 1, 1))
            # vertical mullion
            emit_face_quad(scene, fr_d, -0.04, 0.04, dy0 + 0.16, dy1 - 0.10, 0.045, "WhiteFrameDE", uv=(0, 0, 1, 1))
            # cheeks connecting back to roof plane
            for sgn, uu in ((-1.0, uc - dw * 0.5), (1.0, uc + dw * 0.5)):
                c0x = e["p0"][0] + e["ux"] * uu
                c0z = e["p0"][1] + e["uz"] * uu
                pts_cheek = [
                    (c0x, dy0 - 0.15, c0z),
                    (c0x + nx * prot, dy0, c0z + nz * prot),
                    (c0x + nx * prot, dy1, c0z + nz * prot),
                    (c0x - nx * 0.25, dy0 + dh * 0.55, c0z - nz * 0.25),
                ]
                _emit_quad(scene, pts_cheek, wall, out_n=(e["ux"] * sgn, 0.0, e["uz"] * sgn))
            # small pitched dormer cap (front eave to ridge on roof)
            if n == 4:
                cap_rise = min(0.80, max(0.30, (eave + float(bh["roof_h"])) - dy1 - 0.06))
            else:
                cap_rise = 0.58
            pts_s = [
                (p_fx + e["ux"] * (dw * 0.5 + 0.12) + nx * 0.10, dy1 + 0.14, p_fz + e["uz"] * (dw * 0.5 + 0.12) + nz * 0.10),
                (p_fx - e["ux"] * (dw * 0.5 + 0.12) + nx * 0.10, dy1 + 0.14, p_fz - e["uz"] * (dw * 0.5 + 0.12) + nz * 0.10),
                (px - e["ux"] * (dw * 0.5 + 0.04) - nx * 0.18, dy1 + cap_rise, pz - e["uz"] * (dw * 0.5 + 0.04) - nz * 0.18),
                (px + e["ux"] * (dw * 0.5 + 0.04) - nx * 0.18, dy1 + cap_rise, pz + e["uz"] * (dw * 0.5 + 0.04) - nz * 0.18),
            ]
            _emit_quad(scene, pts_s, spec["roof_mat"], out_n=(nx * 0.45, 1.0, nz * 0.45),
                       uvs=[(0, 0), (1.2, 0), (1.2, 0.7), (0, 0.7)])

    # 3) Balcony: 3D slab + front + side railings rather than a flat band
    if spec.get("balcony") and floors >= 2 and area < 420:
        e = edges[main_i]
        L = e["L"]
        uc = L * (0.5 if role != "apartments" else 0.34)
        bw = min(3.4 if role != "apartments" else 2.8, L * 0.32)
        u0, u1 = max(0.4, uc - bw * 0.5), min(L - 0.4, uc + bw * 0.5)
        if u1 - u0 >= 1.6:
            yb = ptop + floor_h + 0.12 if role == "apartments" else ptop + floor_h + 0.10
            emit_face_quad(scene, e, u0, u1, yb - 0.08, yb + 0.10, 0.92, "ConcreteLightDE", uv=(0, 0, 1, 1))
            # front railing / parapet
            emit_face_quad(scene, e, u0, u1, yb + 0.10, yb + 1.02, 0.90, "plaster_grey_de" if role != "apartments" else "ConcreteLightDE", uv=(0, 0, 1, 1))
            # side cheeks
            for uu in (u0, u1 - 0.10):
                emit_face_quad(scene, e, uu, uu + 0.10, yb + 0.10, yb + 1.02, 0.88, "plaster_grey_de", uv=(0, 0, 1, 1))
            # top rail
            emit_face_quad(scene, e, u0 - 0.03, u1 + 0.03, yb + 1.02, yb + 1.09, 0.94, "DormerTrimDE", uv=(0, 0, 1, 1))
            # balcony door behind
            emit_face_quad(scene, e, uc - 0.5, uc + 0.5, yb + 0.12, yb + 2.05, 0.06, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))

    # 4) Entrance porch on ground floor (secondary or main face)
    if spec.get("porch") and floors >= 1 and area < 260:
        e = edges[sec_i] if edges[sec_i]["L"] >= 4.5 else edges[main_i]
        L = e["L"]
        if L >= 4.2:
            uc = L * (0.5 + (0.10 if idx % 2 else -0.10))
            pw = 2.3
            u0, u1 = max(0.5, uc - pw * 0.5), min(L - 0.5, uc + pw * 0.5)
            py0, py1 = ptop + 0.06, ptop + floor_h * 0.72
            # side posts + porch roof
            for uu in (u0, u1 - 0.14):
                emit_face_quad(scene, e, uu, uu + 0.14, py0, py1, 1.12, "PorchTimberDE", uv=(0, 0, 1, 1))
            # door
            emit_face_quad(scene, e, uc - 0.48, uc + 0.48, py0, py1 - 0.25, 0.07, "AcousticSlatDE", uv=(0, 0, 1, 1))
            # porch roof slab (tilted/dark)
            emit_face_quad(scene, e, u0 - 0.15, u1 + 0.15, py1, py1 + 0.16, 1.24, "DormerTrimDE", uv=(0, 0, 1, 1))
            # step
            emit_face_quad(scene, e, u0 - 0.10, u1 + 0.10, py0 - 0.18, py0 + 0.02, 0.78, "concrete_conc", uv=(0, 0, 1, 1))

    # 5) Bay window (Erker) on main face
    if spec.get("bay") and floors >= 2 and area < 280:
        e = edges[main_i]
        L = e["L"]
        if L >= 7.0:
            uc = L * (0.62 if idx % 2 == 0 else 0.38)
            bw = 2.15
            u0, u1 = uc - bw * 0.5, uc + bw * 0.5
            y0 = ptop + floor_h + 0.06
            y1 = min(eave - 0.22, y0 + floor_h * 1.85)
            if y1 - y0 >= 3.2:
                emit_face_quad(scene, e, u0, u1, y0 - 0.25, y0, 0.72, "DormerTrimDE", uv=(0, 0, 1, 1))
                emit_face_quad(scene, e, u0, u1, y0, y1, 0.70, wall, uv=(0, 0, 1, 1))
                emit_face_quad(scene, e, u0 + 0.20, u1 - 0.20, y0 + 0.55, y0 + 1.62, 0.73, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
                emit_face_quad(scene, e, u0 + 0.20, u1 - 0.20, y0 + floor_h + 0.35, y0 + floor_h + 1.42, 0.73, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
                emit_face_quad(scene, e, u0 - 0.08, u1 + 0.08, y1, y1 + 0.22, 0.84, "DormerTrimDE", uv=(0, 0, 1, 1))
                # bay cap
                emit_face_quad(scene, e, u0 - 0.05, u1 + 0.05, y1 + 0.22, y1 + 0.72, 0.55, spec["roof_mat"], uv=(0, 0, 1, 1))

    # 6) Gable vent louvre on gable-end walls
    if roof == "gable" and n == 4 and bh["roof_h"] >= 1.8 and (idx % 2 == 0):
        for gi in ranks[2:4]:
            e = edges[gi]
            if e["L"] >= 4.0:
                uc = e["L"] * 0.5
                emit_face_quad(scene, e, uc - 0.36, uc + 0.36, eave + bh["roof_h"] * 0.30,
                               eave + bh["roof_h"] * 0.30 + 0.55, 0.055, "AcousticSlatDE", uv=(0, 0, 1, 1))


def add_garden_kit(scene, bh, spec, idx, rng, rect=None, polys=None, footprints=None):
    """Cycle 3 residential front-garden kit: pleated timber fence with posts and rails,
    paved driveway apron + front walkway hugging terrain, and low stone retaining wall
    on sloped frontages. All elements verified strictly clear of GM_ASPHALT and
    inside the block rect; buried skirts guarantee zero levitation."""
    if not (spec.get("fence") or spec.get("driveway") or spec.get("retaining")):
        return
    edges = bh["edges"]
    n = len(edges)
    if n < 3:
        return
    ranks = sorted(range(n), key=lambda i: -edges[i]["L"])
    main_i = ranks[0]
    sec_i = ranks[1] if n > 1 else main_i
    e = edges[main_i]
    L = e["L"]
    if L < 5.0:
        return
    rect = rect or OUTER_FIT_RECT
    x0r, x1r, z0r, z1r = rect
    wall = spec["wall"]
    wood = "PorchTimberDE"
    fsb = scene.fsb

    def in_rect(qx, qz, pad=1.1):
        return x0r + pad <= qx <= x1r - pad and z0r + pad <= qz <= z1r - pad

    def clear_g(x, z, pad=0.85):
        if not is_clear_of_asphalt(scene, x, z, pad=pad):
            return False
        if polys and not _clear_of_polys(x, z, polys, margin=0.35):
            return False
        if footprints and not is_clear_of_boxes(x, z, footprints, margin=0.45):
            return False
        return True

    # Choose front face: prefer the main face; offset outward from wall
    e = edges[main_i]
    L = e["L"]
    nx, nz = e["nx"], e["nz"]
    ux, uz = e["ux"], e["uz"]
    p0x, p0z = e["p0"]
    # ---- 1) Paved driveway (or entrance path) ----
    if spec.get("driveway") and L >= 5.5:
        # driveway aligned near one third of the main face, 3.0 m wide, extends until asphalt or 6.5m
        uc = L * (0.28 if idx % 2 == 0 else 0.72)
        dw = 2.8
        max_d = 3.6
        dist = 0.0
        cell_len = 1.8
        n_cells = int(max_d / cell_len)
        yaw_d = math.atan2(-uz, ux)
        # test walking outward cell by cell
        c_pts = []
        cur_d = 0.0
        for k in range(n_cells):
            d0, d1 = cur_d, cur_d + cell_len
            cs = []
            ok = True
            for uu, dd in ((-dw * 0.5, d0), (dw * 0.5, d0), (dw * 0.5, d1), (-dw * 0.5, d1), (0.0, 0.5 * (d0 + d1))):
                qx = p0x + ux * (uc + uu) + nx * dd
                qz = p0z + uz * (uc + uu) + nz * dd
                if not in_rect(qx, qz, 0.9) or tm_is_asphalt(fsb, qx, qz) or not is_clear_of_asphalt(scene, qx, qz, pad=0.75):
                    ok = False
                    break
                if footprints and not is_clear_of_boxes(qx, qz, footprints, margin=0.35):
                    ok = False
                    break
                cs.append((qx, qz))
            if not ok:
                break
            c_pts.append(cs)
            cur_d = d1
        # emit draped cells (one terrain-draped quad per 1.8 m cell)
        mat_d = "concrete_block_de" if (idx % 3 != 0) else "cobble_cool_de"
        for cs in c_pts:
            qa, qb, qc, qd, _cc = cs
            _drape_direct_quad(scene, [qa, qb, qc, qd], 0.05, mat_d, uv_s=2.0, skirt_depth=0.22)

    # ---- 2) Front garden fence with posts and rails ----
    if spec.get("fence") and L >= 5.0:
        f_off = 2.05 + 0.25 * (idx % 3)
        f_len = min(L * 0.70, 6.4)
        u_mid = L * (0.5 + 0.06 * ((idx % 3) - 1))
        u_a = max(0.6, u_mid - f_len * 0.5)
        u_b = min(L - 0.6, u_mid + f_len * 0.5)
        if u_b - u_a >= 3.2:
            # collect contiguous clear sub-run along fence line
            n_pan = max(2, int(round((u_b - u_a) / 2.1)))
            du = (u_b - u_a) / n_pan
            run_ok = []
            for k in range(n_pan + 1):
                uu = u_a + du * k
                qx = p0x + ux * uu + nx * f_off
                qz = p0z + uz * uu + nz * f_off
                run_ok.append(in_rect(qx, qz, 1.1) and clear_g(qx, qz, 0.85))
            # find longest consecutive run of True
            best_a, best_b = 0, -1
            ca_ = None
            for k, ok in enumerate(run_ok + [False]):
                if ok and ca_ is None:
                    ca_ = k
                elif not ok and ca_ is not None:
                    if k - 1 - ca_ > best_b - best_a:
                        best_a, best_b = ca_, k - 1
                    ca_ = None
            if best_b - best_a >= 1:
                f_h = 0.88 if spec["role"] == "house" else 0.80
                fence_mat = wood if (idx % 3 != 0) else "DormerTrimDE"
                rail_mat = "DormerTrimDE" if fence_mat == wood else wood
                # per-panel ground-hugging fence slat + rail
                prev_top = None
                prev_bot = None
                prev_lx = None
                prev_lz = None
                for k in range(best_a, best_b + 1):
                    uu = u_a + du * k
                    qx = p0x + ux * uu + nx * f_off
                    qz = p0z + uz * uu + nz * f_off
                    gy = sample_ground_y(fsb, qx, qz)
                    # sample along panel edge slightly wider for downhill
                    gy_l = sample_ground_y(fsb, qx - ux * du * 0.5, qz - uz * du * 0.5)
                    gy_r = sample_ground_y(fsb, qx + ux * du * 0.5, qz + uz * du * 0.5)
                    y_bot = min(gy, gy_l, gy_r) - 0.28
                    y_top = max(gy, gy_l, gy_r) + f_h
                    # single timber post quad per panel boundary
                    _emit_quad(scene, [
                        (qx - nx * 0.06 - ux * 0.075, y_bot, qz - nz * 0.06 - uz * 0.075),
                        (qx - nx * 0.06 + ux * 0.075, y_bot, qz - nz * 0.06 + uz * 0.075),
                        (qx + nx * 0.04 + ux * 0.075, y_top + 0.14, qz + nz * 0.04 + uz * 0.075),
                        (qx + nx * 0.04 - ux * 0.075, y_top + 0.14, qz + nz * 0.04 - uz * 0.075),
                    ], wood, out_n=(nx + ux, 0.25, nz + uz))
                    if prev_top is not None:
                        # panel body slat (vertical board wall) + top rail
                        _emit_quad(scene, [
                            (prev_lx, prev_bot, prev_lz),
                            (qx, y_bot, qz),
                            (qx, y_top - 0.16, qz),
                            (prev_lx, prev_top - 0.16, prev_lz),
                        ], fence_mat, out_n=(nx, 0.0, nz), uvs=[(0, 0), (2, 0), (2, 1), (0, 1)])
                        # top rail proud
                        ra = 0.04
                        _emit_quad(scene, [
                            (prev_lx + nx * ra, prev_top - 0.16, prev_lz + nz * ra),
                            (qx + nx * ra, y_top - 0.16, qz + nz * ra),
                            (qx + nx * ra, y_top, qz + nz * ra),
                            (prev_lx + nx * ra, prev_top, prev_lz + nz * ra),
                        ], rail_mat, out_n=(nx, 0.15, nz))
                        # vertical dark batten midway for timber board rhythm
                        frac = 0.5
                        mx_ = prev_lx + (qx - prev_lx) * frac + nx * 0.02
                        mz_ = prev_lz + (qz - prev_lz) * frac + nz * 0.02
                        yb_ = 0.5 * (prev_bot + y_bot)
                        yt_ = 0.5 * ((prev_top - 0.16) + (y_top - 0.16))
                        _emit_quad(scene, [
                            (mx_ - ux * 0.028, yb_, mz_ - uz * 0.028),
                            (mx_ + ux * 0.028, yb_, mz_ + uz * 0.028),
                            (mx_ + ux * 0.028, yt_, mz_ + uz * 0.028),
                            (mx_ - ux * 0.028, yt_, mz_ - uz * 0.028),
                        ], rail_mat, out_n=(nx, 0.0, nz))
                    prev_top, prev_bot, prev_lx, prev_lz = y_top, y_bot, qx, qz

    # ---- 3) Low stone/concrete retaining wall on hilly frontage ----
    if spec.get("retaining") and L >= 5.5 and spec["role"] == "house":
        w_off = 1.55
        w_len = min(L * 0.62, 6.2)
        u_a = max(0.5, L * 0.5 - w_len * 0.5)
        n_seg = max(2, int(round(w_len / 2.0)))
        du = w_len / n_seg
        seg_ok = []
        for k in range(n_seg + 1):
            uu = u_a + du * k
            qx = p0x + ux * uu + nx * w_off
            qz = p0z + uz * uu + nz * w_off
            seg_ok.append(in_rect(qx, qz, 1.1) and clear_g(qx, qz, 0.85))
        if all(seg_ok):
            w_mat = "stone_wall_de" if idx % 2 == 0 else "concrete_conc"
            for k in range(n_seg):
                u0_, u1_ = u_a + du * k, u_a + du * (k + 1)
                qx0 = p0x + ux * u0_ + nx * w_off
                qz0 = p0z + uz * u0_ + nz * w_off
                qx1 = p0x + ux * u1_ + nx * w_off
                qz1 = p0z + uz * u1_ + nz * w_off
                gy0 = sample_ground_y(fsb, qx0, qz0)
                gy1 = sample_ground_y(fsb, qx1, qz1)
                gy0_out = sample_ground_y(fsb, qx0 + nx * 0.45, qz0 + nz * 0.45)
                gy1_out = sample_ground_y(fsb, qx1 + nx * 0.45, qz1 + nz * 0.45)
                dy = max(gy0, gy1) - min(gy0_out, gy1_out)
                if dy < 0.18:
                    continue
                w_top0 = max(gy0, gy1) + 0.12
                w_bot0 = min(gy0, gy0_out, gy1_out) - 0.55
                # front face
                _emit_quad(scene, [(qx0, w_bot0, qz0), (qx1, w_bot0, qz1), (qx1, w_top0, qz1), (qx0, w_top0, qz0)],
                           w_mat, out_n=(nx, 0.0, nz), uvs=[(0, 0), (1.0, 0), (1.0, (w_top0 - w_bot0) / 2.0), (0, (w_top0 - w_bot0) / 2.0)])
                # top cap (narrow concrete coping)
                _emit_quad(scene, [
                    (qx0, w_top0, qz0), (qx1, w_top0, qz1),
                    (qx1 + nx * 0.32, w_top0 + 0.02, qz1 + nz * 0.32),
                    (qx0 + nx * 0.32, w_top0 + 0.02, qz0 + nz * 0.32),
                ], "DormerTrimDE", out_n=(0.1 * nx, 1.0, 0.1 * nz), uvs=[(0, 0), (1, 0), (1, 0.16), (0, 0.16)])


# ---------------------------------------------------------------------------
# Building typology spec
# ---------------------------------------------------------------------------
# Per-block curated PBR wall / roof palettes: each block embeds only 5 wall PBRs
# (2-3 base + 2-3 tinted) and 3 roof PBRs so every GLB stays comfortably <= 2.20 MiB
# while diverse across the 9 blocks (20 wall tones, 8 roof tones sector-wide).
BLOCK_WALLS = {
    "n1a": ["plaster_cream_de", "plaster_sand_de", "plaster_ochre_de", "brick_red_de", "brick_sand_de"],
    "n1b": ["plaster_warm_de", "plaster_ochre_de", "plaster_sand_de", "brick_red_de", "brick_sand_de"],
    "n2": ["plaster_warm_de", "plaster_sage_de", "plaster_rose_de", "brick_red_de", "brick_dark_de"],
    "n3": ["plaster_cream_de", "plaster_sky_de", "plaster_terracotta_de", "brick_red_de", "brick_ochre_de"],
    "n4": ["plaster_warm_de", "plaster_sand_de", "plaster_mint_de", "brick_sand_de", "brick_grey_de"],
    "s1": ["plaster_cream_de", "plaster_ochre_de", "plaster_white_de", "PlasterOchreDE", "PlasterSageDE"],
    "s2": ["plaster_warm_de", "plaster_rose_de", "plaster_sand_de", "brick_dark_de", "PlasterRoseDE"],
    "s3a": ["plaster_cream_de", "plaster_sky_de", "plaster_grey_de", "brick_red_de", "PlasterSlateBlueDE"],
    "s3b": ["plaster_cream_de", "plaster_ochre_de", "plaster_sand_de", "brick_red_de", "brick_sand_de"],
    "s4a": ["plaster_warm_de", "plaster_terracotta_de", "plaster_sage_de", "brick_ochre_de", "brick_red_de"],
    "s4b": ["plaster_cream_de", "plaster_white_de", "plaster_terracotta_de", "brick_red_de", "brick_ochre_de"],
    "s5": ["plaster_cream_de", "plaster_white_de", "plaster_mint_de", "brick_sand_de", "SandstoneBuffDE"],
}
BLOCK_ROOFS = {
    "n1a": ["roof_clay_de", "roof_clay_dark_de", "roof_slate_de"],
    "n1b": ["roof_clay_de", "roof_clay_dark_de", "roof_slate_de"],
    "n2": ["roof_clay_de", "roof_slate_dark_de", "roof_slate_blue_de"],
    "n3": ["roof_clay_orange_de", "roof_clay_de", "roof_slate_de"],
    "n4": ["roof_clay_dark_de", "roof_slate_de", "roof_metal_de"],
    "s1": ["roof_clay_de", "roof_clay_orange_de", "roof_slate_de"],
    "s2": ["roof_clay_dark_de", "roof_slate_dark_de", "roof_clay_de"],
    "s3a": ["roof_clay_de", "roof_slate_de", "roof_clay_orange_de"],
    "s3b": ["roof_clay_de", "roof_clay_dark_de", "roof_slate_de"],
    "s4a": ["roof_clay_dark_de", "roof_slate_blue_de", "roof_clay_de"],
    "s4b": ["roof_clay_de", "roof_slate_dark_de", "roof_clay_orange_de"],
    "s5": ["roof_clay_orange_de", "roof_slate_de", "roof_green_de"],
}
BLOCK_METAL_ROOFS = {
    "n1a": ["roof_metal_de", "roof_green_de"],
    "n1b": ["roof_metal_de", "roof_green_de"],
    "n2": ["roof_metal_de", "roof_slate_dark_de"],
    "n3": ["roof_metal_de", "roof_green_de"],
    "n4": ["roof_metal_de", "roof_green_de"],
    "s1": ["roof_metal_de", "roof_green_de"],
    "s2": ["roof_metal_de", "roof_slate_dark_de"],
    "s3a": ["roof_metal_de", "roof_green_de"],
    "s3b": ["roof_metal_de", "roof_green_de"],
    "s4a": ["roof_metal_de", "roof_green_de"],
    "s4b": ["roof_metal_de", "roof_green_de"],
    "s5": ["roof_metal_de", "roof_green_de"],
}
CURRENT_BLOCK = ["n1a"]
SHUTTER_MATS = ["ShutterGreenDE", "ShutterBurgundyDE", "ShutterGreyDE", "ShutterCreamDE"]
# Cycle 5: exact portal anchors captured by hero builders for the plaza stair links
PORTAL_INFO = {}

# Per-block facade detail multiplier to keep every GLB comfortably <= 2.20 MiB
# Cycle 3: 12 sub-blocks with 256px PBRs -> full facade kit density even in the south!
KIT_DENSITY = {
    "n1a": 1.15, "n1b": 1.05, "n2": 1.25, "n3": 1.15, "n4": 1.15,
    "n4a": 1.10, "n4b": 1.10,
    "s1": 1.10, "s1a": 1.05, "s1b": 1.05,
    "s2": 1.10, "s2a": 1.05, "s2b": 1.05,
    "s3a": 1.10, "s3b": 1.10, "s4a": 1.05, "s4b": 1.10,
    "s5": 1.10, "s5a": 1.05, "s5b": 1.05,
}


def pick_wall(rng, typ="house"):
    pal = BLOCK_WALLS.get(CURRENT_BLOCK[0], BLOCK_WALLS["n1a"])
    if typ == "apartment":
        return rng.choice(pal)
    if typ == "brick":
        br = [w for w in pal if w.startswith("brick")] or pal
        return rng.choice(br)
    return rng.choice(pal)


def pick_roof(rng, kind="gable"):
    if kind == "metal":
        return rng.choice(BLOCK_METAL_ROOFS.get(CURRENT_BLOCK[0], BLOCK_METAL_ROOFS["n1a"]))
    return rng.choice(BLOCK_ROOFS.get(CURRENT_BLOCK[0], BLOCK_ROOFS["n1a"]))


def find_sign(cx, cz):
    for sx, sz, text, bg, fg, tol in SIGN_TABLE:
        if math.hypot(cx - sx, cz - sz) <= tol:
            return {"text": text, "bg": bg, "fg": fg}
    return None


def make_spec(b, dens=1.0):
    nm = (b.get("name") or "").strip()
    nm_l = nm.lower()
    btype = (b.get("building_type") or "").lower()
    area = float(b.get("area_m2") or 80.0)
    h_gt = float(b.get("height_m") or 10.0)
    lv = b.get("levels")
    rshape = (b.get("roof_shape") or "").lower()
    cx, cz = float(b["cx"]), float(b["cz"])
    rng = random.Random(int(round(cx * 131.0)) * 31 + int(round(cz * 97.0)))
    sign = find_sign(cx, cz)

    h_real = abs(h_gt - 10.65) > 0.08 or lv is not None
    spec = {
        "role": "house", "wall": "plaster_cream_de", "plinth_mat": "plinth_dark_de",
        "roof": "gable", "roof_mat": "roof_clay_de", "deck_mat": "concrete_conc",
        "floors": 2, "floor_h": 2.85, "plinth_h": 0.55, "roof_h": 2.6,
        "frame_mat": "WhiteFrameDE" if rng.random() < 0.70 else "DarkMetalFrameDE",
        "sign": sign, "named": bool(nm), "skip_plinth": False, "hero": None,
        "shopfront": False, "clerestory": False, "garage": False, "brand": None,
        "school": False, "apart": False, "greenhouse": False, "tower": False,
        "window_budget": 1.0,
        "shutter_mat": None, "dormers": 0, "balcony": False, "porch": False,
        "bay": False, "solar": False, "shop_band": False,
    }
    if nm_l and ("zionskirche" in nm_l):
        spec["hero"] = "zionskirche"
        spec["role"] = "church"
        return spec
    if btype == "church" and not nm:
        spec["hero"] = "laurentius"
        spec["role"] = "church"
        return spec
    if "fatih" in nm_l:
        # Authentic VIKZ community centre: plain 2-storey cream plaster block, flat roof,
        # modest parapet with small metal finial (NO large mosque dome), arched entry loggia.
        spec["hero"] = "fatih"
        spec["role"] = "mosque"
        spec["shopfront"] = True
        spec["shop_band"] = True
        spec["brand"] = (0, 105, 68)
        spec["wall"] = "plaster_cream_de"
        spec["roof"] = "flat"
        spec["deck_mat"] = "RoofMembraneDarkDE"
        spec["floors"] = 2
        spec["floor_h"] = 3.05
        spec["plinth_h"] = 0.6
        return spec
    if "sporthalle" in nm_l or btype == "sports_hall":
        spec["role"] = "sports_hall"
        spec["hero"] = "sporthalle"
        spec["wall"] = "brick_sand_de"
        spec["plinth_mat"] = "concrete_conc"
        spec["roof"] = "ridge_poly"
        spec["roof_mat"] = "roof_slate_dark_de"
        spec["floors"] = 1
        spec["floor_h"] = 7.4
        spec["plinth_h"] = 0.65
        spec["roof_h"] = 3.6
        spec["shopfront"] = True
        spec["brand"] = (40, 62, 96)
        return spec

    is_garage = btype in ("garages", "garage", "shed", "hut", "carport", "roof")
    is_greenhouse = btype == "greenhouse" or area >= 380 and "greenhouse" in (b.get("tags") or {}).get("building", "").lower()
    if is_garage:
        spec["role"] = "garage"
        spec["garage"] = True
        spec["roof"] = "flat"
        spec["roof_h"] = 0.30
        spec["floors"] = 1
        spec["floor_h"] = max(2.25, min(2.75, h_gt - 0.4)) if h_real else 2.55
        spec["plinth_h"] = 0.25
        spec["skip_plinth"] = True
        spec["wall"] = "plaster_grey_de" if rng.random() < 0.45 else "concrete_conc"
        spec["plinth_mat"] = "concrete_conc"
        spec["deck_mat"] = "concrete_conc"
        spec["sign"] = None
        return spec
    if is_greenhouse:
        spec["role"] = "greenhouse"
        spec["greenhouse"] = True
        spec["wall"] = "GreenhouseGlassDE"
        spec["plinth_mat"] = "concrete_conc"
        spec["roof"] = "gable"
        spec["roof_mat"] = "GreenhouseGlassDE"
        spec["floors"] = 1
        spec["floor_h"] = 2.55
        spec["plinth_h"] = 0.35
        spec["roof_h"] = 1.25
        spec["sign"] = None
        spec["skip_plinth"] = False
        return spec

    if btype == "school" or (spec["named"] and "schule" in nm_l):
        spec["role"] = "school"
        spec["school"] = True
        spec["wall"] = rng.choice(BLOCK_WALLS.get(CURRENT_BLOCK[0], BLOCK_WALLS["n1a"]))
        spec["plinth_mat"] = "concrete_conc"
        spec["roof"] = "flat"
        spec["deck_mat"] = pick_roof(rng, "metal")
        spec["floors"] = 3 if area >= 1800 else 2
        spec["floor_h"] = 3.25
        spec["plinth_h"] = 0.6
        spec["roof_h"] = 0.45
        spec["named"] = True
        return spec

    if btype in ("kindergarten", "public", "civic", "dormitory"):
        spec["role"] = "public"
        spec["wall"] = rng.choice(BLOCK_WALLS.get(CURRENT_BLOCK[0], BLOCK_WALLS["n1a"]))
        spec["roof"] = "gable" if "gable" in rshape or area < 300 else "flat"
        spec["roof_mat"] = pick_roof(rng)
        spec["deck_mat"] = "RoofMembraneDarkDE"
        spec["floors"] = 1
        spec["floor_h"] = 3.6 if btype == "kindergarten" else 3.2
        spec["plinth_h"] = 0.5
        if spec["named"]:
            spec["shopfront"] = True
            spec["brand"] = None
        return spec

    if btype == "apartments" or (btype == "residential" and area >= 520):
        spec["role"] = "apartments"
        spec["apart"] = True
        spec["wall"] = pick_wall(rng, "apartment")
        if lv is not None:
            try:
                spec["floors"] = max(2, min(8, int(round(float(lv)))))
            except Exception:
                spec["floors"] = 3
        elif h_real:
            spec["floors"] = max(3, min(6, int(round(h_gt / 3.15))))
        else:
            spec["floors"] = 3
        spec["floor_h"] = 2.95
        spec["plinth_h"] = 0.6
        spec["roof"] = "flat" if rng.random() < 0.62 else "hip"
        spec["roof_mat"] = pick_roof(rng)
        spec["deck_mat"] = "RoofMembraneDarkDE"
        spec["roof_h"] = 1.8
        spec["balcony"] = True
        spec["solar"] = (rng.random() < 0.35)
        return spec

    # Commercial / retail halls (non-named generic boxes too)
    is_commercial_big = btype in ("commercial", "retail", "supermarket", "industrial", "warehouse") or area >= 900.0
    if is_commercial_big:
        spec["role"] = "commercial"
        spec["wall"] = rng.choice([w for w in BLOCK_WALLS.get(CURRENT_BLOCK[0], BLOCK_WALLS["n1a"]) if not w.startswith("brick")] + ["concrete_conc"])
        spec["plinth_mat"] = "concrete_conc"
        spec["roof"] = "flat"
        spec["roof_mat"] = pick_roof(rng, "metal")
        spec["deck_mat"] = pick_roof(rng, "metal") if rng.random() < 0.6 else "RoofMembraneDarkDE"
        spec["floors"] = 1
        spec["floor_h"] = min(7.6, max(3.9, 3.1 + area / 520.0))
        spec["plinth_h"] = 0.6
        spec["roof_h"] = 0.45
        spec["clerestory"] = True
        if sign:
            spec["shopfront"] = True
            spec["shop_band"] = True
            spec["brand"] = sign["bg"]
        elif area >= 1400.0 or rng.random() < 0.5:
            spec["shopfront"] = True
        return spec

    # Small shop (sign-matched house/apartment of small area)
    if sign:
        spec["shopfront"] = True
        spec["shop_band"] = True
        spec["brand"] = sign["bg"]

    # Residential houses
    use_brick = rng.random() < 0.24
    spec["wall"] = pick_wall(rng, "brick" if use_brick else "house")
    if lv is not None:
        try:
            spec["floors"] = max(1, min(4, int(round(float(lv)))))
        except Exception:
            spec["floors"] = 2
    elif h_real and h_gt < 13.0:
        spec["floors"] = max(1, min(3, int(round((h_gt - 1.8) / 2.95))))
    else:
        spec["floors"] = 2 if area >= 80 else 1
    if h_real and h_gt <= 4.2:
        spec["floors"] = 1
        spec["floor_h"] = max(2.45, h_gt - 0.9)
    else:
        spec["floor_h"] = 2.85 if spec["floors"] >= 2 else 3.0
    spec["plinth_h"] = 0.55 if spec["floors"] >= 2 else 0.35
    if "hip" in rshape or rng.random() < 0.20:
        spec["roof"] = "hip"
        spec["roof_mat"] = pick_roof(rng)
    elif "flat" in rshape:
        spec["roof"] = "flat"
        spec["deck_mat"] = "RoofMembraneDarkDE"
        spec["roof_h"] = 0.45
    else:
        spec["roof"] = "gable"
        spec["roof_mat"] = pick_roof(rng)
    if spec["roof"] in ("gable", "hip"):
        spec["roof_h"] = 2.7
    # Residential facade kit (density-scaled per block for GLB budget)
    # Cycle 3: raised coverage to >= 50% for dormer/porch/balcony combinations
    if spec["roof"] in ("gable", "hip") and area < 280 and spec["floors"] >= 1:
        if rng.random() < min(0.88, 0.68 * dens):
            spec["dormers"] = 1 if area < 115 or rng.random() < 0.65 else 2
        if area < 150 and rng.random() < min(0.55, 0.36 * dens) :
            spec["dormers"] = max(spec.get("dormers", 0), 1)
    if spec["floors"] >= 2 and area < 280 and rng.random() < min(0.72, 0.50 * dens):
        spec["balcony"] = True
    if spec["floors"] >= 1 and area < 240 and rng.random() < min(0.68, 0.46 * dens):
        spec["porch"] = True
    if spec["floors"] >= 2 and area >= 95 and area < 260 and rng.random() < min(0.45, 0.28 * dens):
        spec["bay"] = True
    if spec["roof"] in ("gable", "hip") and rng.random() < min(0.80, 0.58 * dens):
        spec["shutter_mat"] = rng.choice(SHUTTER_MATS)
    if spec["roof"] in ("gable", "hip") and rng.random() < min(0.30, 0.18 * dens):
        spec["solar"] = True
    # Cycle 3 front-garden kit flags
    spec["fence"] = (spec["role"] == "house" and area < 280 and rng.random() < min(0.72, 0.50 * dens))
    spec["driveway"] = (spec["role"] == "house" and area < 300 and rng.random() < min(0.70, 0.45 * dens))
    spec["retaining"] = (spec["role"] == "house" and area < 280 and cz < -10050.0 and rng.random() < min(0.55, 0.36 * dens))
    return spec


# ---------------------------------------------------------------------------
# Custom shell + roofs
# ---------------------------------------------------------------------------
def make_edges(fp, plinth_top, eave_y):
    n = len(fp)
    out = []
    for i in range(n):
        p0 = fp[i]
        p1 = fp[(i + 1) % n]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        out.append({
            "i": i, "p0": (p0[0], p0[1]), "p1": (p1[0], p1[1]), "L": L,
            "ux": ux, "uz": uz, "nx": -uz, "nz": ux,
        })
    return out


def obb_of_poly(fp):
    n = len(fp)
    best = None
    for i in range(n):
        dx = fp[(i + 1) % n][0] - fp[i][0]
        dz = fp[(i + 1) % n][1] - fp[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-5:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in fp]
        pv = [p[0] * vx + p[1] * vz for p in fp]
        u0, u1, v0, v1 = min(pu), max(pu), min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best[0]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.atan2(uz, ux)
                L2, W2 = lu, lv
            else:
                yaw = math.atan2(vz, vx)
                L2, W2 = lv, lu
            best = (area, cx, cz, L2, W2, yaw)
    if best is None:
        cx, cz = poly_centroid(fp)
        return cx, cz, 2.0, 2.0, 0.0
    return best[1], best[2], best[3], best[4], best[5]


def register_building_collider(scene, name, fp, base_y, height):
    cx, cz, L, W, yaw = obb_of_poly(fp)
    ca, sa = math.cos(yaw), math.sin(yaw)

    def hits(Lv, Wv):
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = cx + su * Lv * ca - sv * Wv * sa
                wz = cz + su * Lv * sa + sv * Wv * ca
                if tm_is_asphalt(scene.fsb, wx, wz):
                    return True
        return False

    for fac in (1.0, 0.90, 0.80, 0.70, 0.60, 0.50):
        Ll, Wl = L * fac, W * fac
        if Ll < 1.6 or Wl < 1.6:
            break
        if not hits(Ll, Wl):
            scene.register_collision_box(
                name, "building", cx, cz, Ll, Wl, math.degrees(yaw),
                base_y, height, footprint_xz=[(round(x, 2), round(z, 2)) for x, z in fp],
            )
            return True
    return False


def _poly_margin(px, pz, poly):
    """Signed inward clearance (m) of a point inside a polygon; negative if outside."""
    if not _point_in_poly(px, pz, poly):
        return -1.0
    m = 1e9
    n = len(poly)
    for i in range(n):
        ax_, az_ = poly[i]
        bx_, bz_ = poly[(i + 1) % n]
        d = _seg_point_dist(px, pz, ax_, az_, bx_, bz_)
        if d < m:
            m = d
    return m


def _tent_ray_extent(margin_fn, px, pz, dx, dz, cap=42.0, step=0.25):
    """March a ray from (px,pz) inside the polygon, returning distance to boundary."""
    t = 0.0
    while t < cap:
        nt = min(cap, t + step)
        if margin_fn(px + dx * nt, pz + dz * nt) >= 0.02:
            t = nt
        else:
            lo, hi = t, nt
            for _ in range(6):
                mid = 0.5 * (lo + hi)
                if margin_fn(px + dx * mid, pz + dz * mid) >= 0.02:
                    lo = mid
                else:
                    hi = mid
            return lo
    return t


def _hist_max_rect(grid):
    """Largest all-True rectangle in a boolean 2D grid (histogram stack)."""
    R = len(grid)
    C = len(grid[0]) if R else 0
    best = (0, 0, 0, 0, 0)
    heights = [0] * C
    for r in range(R):
        row = grid[r]
        for c in range(C):
            heights[c] = heights[c] + 1 if row[c] else 0
        stack = []
        for c in range(C + 1):
            h = heights[c] if c < C else 0
            start = c
            while stack and stack[-1][1] > h:
                idx, hh = stack.pop()
                w = c - idx
                area = hh * w
                if area > best[0]:
                    best = (area, r - hh + 1, r + 1, idx, c)
                start = idx
            if not stack or stack[-1][1] < h:
                stack.append((start, h))
    return best


def _find_tent_rects(poly, pad=0.26, step=1.0, min_dim=1.75, max_tents=4):
    """Cycle 9: multi-tent decomposition of deeply concave fallback footprints. Greedily
    picks up to max_tents inscribed axis-aligned rectangles (in rotated frames) with the
    largest remaining area -> every fallback house gets a real pitched multi-gable roof."""
    margin = lambda px, pz: _poly_margin(px, pz, poly)
    n = len(poly)
    angles = set()
    for i in range(n):
        ax_, az_ = poly[i]
        bx_, bz_ = poly[(i + 1) % n]
        a = math.atan2(bz_ - az_, bx_ - ax_) % math.pi
        angles.add(round(a, 4))
        angles.add(round((a + math.pi * 0.5) % math.pi, 4))
    for k in range(18):
        angles.add(round(k * math.pi / 18.0, 4))
    angles = sorted(angles)
    placed = []
    for _ti in range(max_tents):
        best = None
        for th in angles:
            ux, uz = math.cos(th), math.sin(th)
            vx, vz = -uz, ux
            us = [p[0] * ux + p[1] * uz for p in poly]
            vs = [p[0] * vx + p[1] * vz for p in poly]
            u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
            nu = max(2, min(90, int((u1 - u0) / step)))
            nv = max(2, min(90, int((v1 - v0) / step)))
            du = (u1 - u0) / nu
            dv = (v1 - v0) / nv
            grid = []
            any_ok = False
            for iv in range(nv):
                vc = v0 + (iv + 0.5) * dv
                row = []
                for iu in range(nu):
                    uc = u0 + (iu + 0.5) * du
                    px = uc * ux + vc * vx
                    pz = uc * uz + vc * vz
                    good = margin(px, pz) >= pad + 0.42 * min(du, dv)
                    if good:
                        for (ocx, ocz, ohu, ohv, oth) in placed:
                            ox_, oz_ = math.cos(oth), math.sin(oth)
                            ovx_, ovz_ = -oz_, ox_
                            ddu = (px - ocx) * ox_ + (pz - ocz) * oz_
                            ddv = (px - ocx) * ovx_ + (pz - ocz) * ovz_
                            if abs(ddu) < ohu + 0.12 and abs(ddv) < ohv + 0.12:
                                good = False
                                break
                    row.append(good)
                    if good:
                        any_ok = True
                grid.append(row)
            if not any_ok:
                continue
            ac, r0, r1, c0, c1 = _hist_max_rect(grid)
            if ac <= 0:
                continue
            hu = 0.5 * (c1 - c0) * du
            hv = 0.5 * (r1 - r0) * dv
            if 2.0 * hu < min_dim or 2.0 * hv < min_dim:
                continue
            uc_mid = u0 + 0.5 * (c0 + c1) * du
            vc_mid = v0 + 0.5 * (r0 + r1) * dv
            ccx = uc_mid * ux + vc_mid * vx
            ccz = uc_mid * uz + vc_mid * vz

            def rect_valid(hu_, hv_):
                for su in (-1.0, -0.5, 0.0, 0.5, 1.0):
                    for sv in (-1.0, -0.5, 0.0, 0.5, 1.0):
                        px = ccx + ux * hu_ * su + vx * hv_ * sv
                        pz = ccz + uz * hu_ * su + vz * hv_ * sv
                        if margin(px, pz) < pad:
                            return False
                for (ocx, ocz, ohu, ohv, oth) in placed:
                    ox_, oz_ = math.cos(oth), math.sin(oth)
                    ovx_, ovz_ = -oz_, ox_
                    for su in (-1.0, 0.0, 1.0):
                        for sv in (-1.0, 0.0, 1.0):
                            px = ccx + ux * hu_ * su + vx * hv_ * sv
                            pz = ccz + uz * hu_ * su + vz * hv_ * sv
                            if (abs((px - ocx) * ox_ + (pz - ocz) * oz_) < ohu + 0.06 and
                                    abs((px - ocx) * ovx_ + (pz - ocz) * ovz_) < ohv + 0.06):
                                return False
                return True

            for _ in range(5):
                lo, hi = hu, hu + step
                if rect_valid(hi, hv):
                    hu = hi
                else:
                    for _ in range(4):
                        mid = 0.5 * (lo + hi)
                        if rect_valid(mid, hv):
                            lo = mid
                        else:
                            hi = mid
                    hu = lo
                    break
            for _ in range(5):
                lo, hi = hv, hv + step
                if rect_valid(hu, hi):
                    hv = hi
                else:
                    for _ in range(4):
                        mid = 0.5 * (lo + hi)
                        if rect_valid(hu, mid):
                            lo = mid
                        else:
                            hi = mid
                    hv = lo
                    break
            area = 4.0 * hu * hv
            if best is None or area > best[0]:
                best = (area, ccx, ccz, hu, hv, th)
        if best is None:
            break
        placed.append((best[1], best[2], best[3], best[4], best[5]))
    return placed


def _band_overlap_interval(uc, uz, vx, vz, tcx, tcz, rows, other):
    """Cycle 10: overlap interval along band-A ridge line where band-A's footprint rectangle
    intersects another tent band's (t_c, ux, uz, vx, vz, rows)."""
    ocx, ocz, oux, ouz, ovx, ovz, orows = other
    t0, t1 = 1e9, -1e9
    for (du_, lo_, hi_) in rows:
        px = tcx + uc * du_
        pz = tcz + uz * du_
        # A's lateral span bounds v in [-lo, hi]; sample corners and center in v
        for vv in (-lo_, 0.0, hi_):
            qx = px + vx * vv
            qz = pz + vz * vv
            # coords in B frame
            bu = (qx - ocx) * oux + (qz - ocz) * ouz
            bv = (qx - ocx) * ovx + (qz - ocz) * ovz
            # B lateral half-width at bu (nearest row)
            if bu < orows[0][0] - 0.2 or bu > orows[-1][0] + 0.2:
                continue
            lo_b = of_lo = orows[0][1]
            hi_b = orows[0][2]
            for kr in range(len(orows) - 1):
                d0_, l0_, h0_ = orows[kr]
                d1_, l1_, h1_ = orows[kr + 1]
                if d0_ <= bu <= d1_:
                    fn_ = (bu - d0_) / max(1e-6, d1_ - d0_)
                    lo_b = l0_ + (l1_ - l0_) * fn_
                    hi_b = h0_ + (h1_ - h0_) * fn_
                    break
            if -lo_b - 0.25 <= bv <= hi_b + 0.25:
                if du_ < t0:
                    t0 = du_
                if du_ > t1:
                    t1 = du_
    return t0, t1


def build_shell(scene, fp, spec, idx, name, ptag="b"):
    """Emit plinth + walls + roof; returns bh dict. All vertices strictly grounded."""
    fsb = scene.fsb
    n = len(fp)
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    bx0, bx1, bz0, bz1 = min(xs), max(xs), min(zs), max(zs)
    cx, cz = poly_centroid(fp)

    foot_pts = []
    for i in range(n):
        a = fp[i]
        b = fp[(i + 1) % n]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(1, int(math.ceil(seg / 2.5)))
        for k in range(ns + 1):
            t = k / float(ns)
            foot_pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    def _samp(x, z):
        try:
            v = float(fsb.surface_y(x, z, mode="max_ground"))
            return v if math.isfinite(v) and -50.0 < v < 600.0 else None
        except Exception:
            return None
    foot_ys = [v for v in (_samp(x, z) for x, z in foot_pts) if v is not None]
    gmin_fp = float(min(foot_ys)) if foot_ys else float(scene.ground_y(cx, cz))
    bbox_corners = [(bx0, bz0), (bx1, bz0), (bx1, bz1), (bx0, bz1), (cx, cz)]
    all_ys = list(foot_ys) + [v for v in (_samp(x, z) for x, z in bbox_corners) if v is not None]
    gmin_all = float(min(all_ys)) if all_ys else gmin_fp

    plinth_h = float(spec["plinth_h"])
    floors = int(spec["floors"])
    floor_h = float(spec["floor_h"])
    plinth_top = gmin_fp + plinth_h
    eave_y = plinth_top + floors * floor_h
    y_base = gmin_all - 1.30

    roof = spec["roof"]
    roof_h = 2.6
    if roof in ("gable", "hip", "ridge_poly"):
        if roof == "ridge_poly":
            roof_h = float(spec.get("roof_h", 2.8))
        elif n == 4:
            L0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
            L1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
            short = min(L0, L1)
            roof_h = min(3.6, max(1.7, short * (0.30 if roof == "gable" else 0.28)))
        else:
            # estimate width via OBB
            _, _, Lo, Wo, _ = obb_of_poly(fp)
            roof_h = min(3.3, max(1.7, min(Lo, Wo) * 0.27))
    elif roof == "flat":
        roof_h = float(spec.get("roof_h", 0.45))
    roof_h_out = roof_h
    roof_is_flat = (roof == "flat")
    ridge_meta = None

    edges = make_edges(fp, plinth_top, eave_y)
    wall = spec["wall"]
    wall_top_y = eave_y + (roof_h if roof == "flat" else 0.0)
    wall_band_top = eave_y + 0.45 if roof == "flat" else eave_y

    # Wall quads (from buried base up to eave/parapet top)
    for e in edges:
        L = e["L"]
        p0, p1 = e["p0"], e["p1"]
        H = wall_band_top - y_base
        pts = [(p0[0], y_base, p0[1]), (p1[0], y_base, p1[1]),
               (p1[0], wall_band_top, p1[1]), (p0[0], wall_band_top, p0[1])]
        uvs = [(0.0, 0.0), (L / 2.0, 0.0), (L / 2.0, H / 2.0), (0.0, H / 2.0)]
        _emit_quad(scene, pts, wall, uvs=uvs, out_n=(e["nx"], 0.0, e["nz"]))

    # Proud plinth band
    if not spec.get("skip_plinth", False):
        pm = spec["plinth_mat"]
        d = 0.055
        for e in edges:
            L = e["L"]
            p0, p1 = e["p0"], e["p1"]
            nx, nz = e["nx"], e["nz"]
            y0 = y_base
            y1 = plinth_top + 0.02
            H = y1 - y0
            pts = [
                (p0[0] + nx * d, y0, p0[1] + nz * d),
                (p1[0] + nx * d, y0, p1[1] + nz * d),
                (p1[0] + nx * d, y1, p1[1] + nz * d),
                (p0[0] + nx * d, y1, p0[1] + nz * d),
            ]
            uvs = [(0.0, 0.0), (L / 2.0, 0.0), (L / 2.0, H / 2.0), (0.0, H / 2.0)]
            _emit_quad(scene, pts, pm, uvs=uvs, out_n=(nx, 0.0, nz))

    # ---- Roof ----
    roof_mat = spec["roof_mat"]
    deck_mat = spec["deck_mat"]
    top_y = eave_y
    if roof == "flat":
        inner = shrink_toward_centroid(fp, 0.94)
        cy = eave_y + 0.13
        if len(inner) == 4:
            pts = [(p[0], cy, p[1]) for p in inner]
            _emit_quad(scene, pts, deck_mat, out_n=(0.0, 1.0, 0.0), uvs=[(p[0] / 2.0, p[1] / 2.0) for p in pts])
        elif len(inner) == 3:
            pts = [(p[0], cy, p[1]) for p in inner]
            _emit_tri(scene, pts, deck_mat, out_n=(0.0, 1.0, 0.0), uvs=[(p[0] / 2.0, p[1] / 2.0) for p in pts])
        else:
            # triangle fan from centroid (shared center vertex)
            lc = scene.to_local(cx, cy, cz)
            ci = scene.mesh.add_vert(*lc)
            lidxs = [scene.mesh.add_vert(*scene.to_local(p[0], cy, p[1])) for p in inner]
            for k in range(len(inner)):
                jn = (k + 1) % len(inner)
                p_a, p_b = inner[k], inner[jn]
                # outward up normal: ensure (a,b,center) is CCW from above (world x east, z south -> up normal = -y?)
                la = scene.to_local(p_a[0], cy, p_a[1])
                lb = scene.to_local(p_b[0], cy, p_b[1])
                e1 = (lb[0] - la[0], lb[1] - la[1])
                e2 = (lc[0] - la[0], lc[1] - la[1])
                # local z up: normal z = e1x*e2y - e1y*e2x; want >0
                if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                    scene.mesh.add_face((ci, lidxs[k], lidxs[jn]), deck_mat,
                                        uvs=[(cx / 2.0, cz / 2.0), (p_a[0] / 2.0, p_a[1] / 2.0), (p_b[0] / 2.0, p_b[1] / 2.0)], smooth=False)
                else:
                    scene.mesh.add_face((ci, lidxs[jn], lidxs[k]), deck_mat,
                                        uvs=[(cx / 2.0, cz / 2.0), (p_b[0] / 2.0, p_b[1] / 2.0), (p_a[0] / 2.0, p_a[1] / 2.0)], smooth=False)
        top_y = eave_y + 0.45
    elif roof in ("gable", "hip") and n == 4:
        over = 0.30 if (eave_y - gmin_fp) > 5.4 else 0.0
        cn = []
        for i in range(4):
            e_prev = edges[(i - 1) % 4]
            e_cur = edges[i % len(edges)]
            ov = over
            cn.append((
                fp[i][0] + (e_prev["nx"] + e_cur["nx"]) * ov * 0.55,
                fp[i][1] + (e_prev["nz"] + e_cur["nz"]) * ov * 0.55,
            ))
        y_e = eave_y - 0.02
        y_r = eave_y + roof_h
        L0 = edges[0]["L"] if len(edges) > 0 else 1.0
        L1 = edges[1]["L"] if len(edges) > 1 else 1.0
        ridge_tex = roof_mat
        if L0 >= L1:
            r0 = (0.5 * (cn[3][0] + cn[0][0]), 0.5 * (cn[3][1] + cn[0][1]))
            r1 = (0.5 * (cn[1][0] + cn[2][0]), 0.5 * (cn[1][1] + cn[2][1]))
            ux_, uz_ = edges[0]["ux"], edges[0]["uz"]
            if roof == "gable":
                ext = 0.14 if over > 0 else 0.0
                r0e = (r0[0] - ux_ * ext, r0[1] - uz_ * ext)
                r1e = (r1[0] + ux_ * ext, r1[1] + uz_ * ext)
                slopes = [
                    ([(cn[0][0], y_e, cn[0][1]), (cn[1][0], y_e, cn[1][1]), (r1e[0], y_r, r1e[1]), (r0e[0], y_r, r0e[1])], (edges[0]["nx"] * 0.45, 1.0, edges[0]["nz"] * 0.45)),
                    ([(cn[2][0], y_e, cn[2][1]), (cn[3][0], y_e, cn[3][1]), (r0e[0], y_r, r0e[1]), (r1e[0], y_r, r1e[1])], (edges[2]["nx"] * 0.45, 1.0, edges[2]["nz"] * 0.45)),
                ]
                for pts, on in slopes:
                    w_u = math.hypot(pts[1][0] - pts[0][0], pts[1][2] - pts[0][2]) / 2.0
                    w_v = math.sqrt((pts[3][0] - pts[0][0]) ** 2 + (pts[3][1] - pts[0][1]) ** 2 + (pts[3][2] - pts[0][2]) ** 2) / 2.0
                    _emit_quad(scene, pts, ridge_tex, uvs=[(0, 0), (w_u, 0), (w_u, w_v), (0, w_v)], out_n=on)
                # Gable triangles on edge 1 and edge 3
                for gi, re in ((1, r1), (3, r0)):
                    e = edges[gi]
                    p0, p1 = e["p0"], e["p1"]
                    pts = [(p0[0], eave_y, p0[1]), (p1[0], eave_y, p1[1]), (re[0], y_r, re[1])]
                    _emit_tri(scene, pts, wall, uvs=[(0, 0), (e["L"] / 2.0, 0), (e["L"] / 4.0, roof_h / 2.0)], out_n=(e["nx"], 0, e["nz"]))
            else:
                # hip along edge 0 axis
                W_ = edges[1]["L"]
                inset = min(0.42 * L0, 0.5 * W_ * 0.92)
                ins = max(0.0, L0 * 0.5 - inset)
                r0h = (r0[0] + ux_ * ins, r0[1] + uz_ * ins)
                r1h = (r1[0] - ux_ * ins, r1[1] - uz_ * ins)
                is_pyramid = (r0h[0] - r1h[0]) * ux_ + (r0h[1] - r1h[1]) * uz_ <= 0.05
                if is_pyramid:
                    apex = (0.5 * (r0h[0] + r1h[0]), 0.5 * (r0h[1] + r1h[1]))
                    for ei in range(4):
                        e = edges[ei]
                        p0, p1 = cn[ei], cn[(ei + 1) % 4]
                        pts = [(p0[0], y_e, p0[1]), (p1[0], y_e, p1[1]), (apex[0], y_r, apex[1])]
                        _emit_tri(scene, pts, ridge_tex, uvs=[(0, 0), (e["L"] / 2.0, 0), (e["L"] / 4.0, roof_h / 2.0)],
                                  out_n=(e["nx"] * 0.45, 1.0, e["nz"] * 0.45))
                else:
                    slopes = [
                        ([(cn[0][0], y_e, cn[0][1]), (cn[1][0], y_e, cn[1][1]), (r1h[0], y_r, r1h[1]), (r0h[0], y_r, r0h[1])], (edges[0]["nx"] * 0.45, 1.0, edges[0]["nz"] * 0.45)),
                        ([(cn[2][0], y_e, cn[2][1]), (cn[3][0], y_e, cn[3][1]), (r0h[0], y_r, r0h[1]), (r1h[0], y_r, r1h[1])], (edges[2]["nx"] * 0.45, 1.0, edges[2]["nz"] * 0.45)),
                    ]
                    for pts, on in slopes:
                        w_u = math.hypot(pts[1][0] - pts[0][0], pts[1][2] - pts[0][2]) / 2.0
                        w_v = math.sqrt((pts[3][0] - pts[0][0]) ** 2 + (pts[3][1] - pts[0][1]) ** 2 + (pts[3][2] - pts[0][2]) ** 2) / 2.0
                        _emit_quad(scene, pts, ridge_tex, uvs=[(0, 0), (w_u, 0), (w_u, w_v), (0, w_v)], out_n=on)
                    for ei, re in ((1, r1h), (3, r0h)):
                        e = edges[ei]
                        p0, p1 = cn[ei], cn[(ei + 1) % 4]
                        pts = [(p0[0], y_e, p0[1]), (p1[0], y_e, p1[1]), (re[0], y_r, re[1])]
                        _emit_tri(scene, pts, ridge_tex, uvs=[(0, 0), (e["L"] / 2.0, 0), (e["L"] / 4.0, roof_h / 2.0)],
                                  out_n=(e["nx"] * 0.45, 1.0, e["nz"] * 0.45))
        else:
            # ridge parallel to edge 1/3
            r0 = (0.5 * (cn[0][0] + cn[1][0]), 0.5 * (cn[0][1] + cn[1][1]))
            r1 = (0.5 * (cn[2][0] + cn[3][0]), 0.5 * (cn[2][1] + cn[3][1]))
            ux_, uz_ = edges[1]["ux"], edges[1]["uz"]
            if roof == "gable":
                ext = 0.14 if over > 0 else 0.0
                r0e = (r0[0] - ux_ * ext, r0[1] - uz_ * ext)
                r1e = (r1[0] + ux_ * ext, r1[1] + uz_ * ext)
                slopes = [
                    ([(cn[1][0], y_e, cn[1][1]), (cn[2][0], y_e, cn[2][1]), (r1e[0], y_r, r1e[1]), (r0e[0], y_r, r0e[1])], (edges[1]["nx"] * 0.45, 1.0, edges[1]["nz"] * 0.45)),
                    ([(cn[3][0], y_e, cn[3][1]), (cn[0][0], y_e, cn[0][1]), (r0e[0], y_r, r0e[1]), (r1e[0], y_r, r1e[1])], (edges[3]["nx"] * 0.45, 1.0, edges[3]["nz"] * 0.45)),
                ]
                for pts, on in slopes:
                    w_u = math.hypot(pts[1][0] - pts[0][0], pts[1][2] - pts[0][2]) / 2.0
                    w_v = math.sqrt((pts[3][0] - pts[0][0]) ** 2 + (pts[3][1] - pts[0][1]) ** 2 + (pts[3][2] - pts[0][2]) ** 2) / 2.0
                    _emit_quad(scene, pts, ridge_tex, uvs=[(0, 0), (w_u, 0), (w_u, w_v), (0, w_v)], out_n=on)
                for gi, re in ((0, r0), (2, r1)):
                    e = edges[gi]
                    p0, p1 = e["p0"], e["p1"]
                    pts = [(p0[0], eave_y, p0[1]), (p1[0], eave_y, p1[1]), (re[0], y_r, re[1])]
                    _emit_tri(scene, pts, wall, uvs=[(0, 0), (e["L"] / 2.0, 0), (e["L"] / 4.0, roof_h / 2.0)], out_n=(e["nx"], 0, e["nz"]))
            else:
                W_ = edges[0]["L"]
                inset = min(0.42 * L1, 0.5 * W_ * 0.92)
                ins = max(0.0, L1 * 0.5 - inset)
                r0h = (r0[0] + ux_ * ins, r0[1] + uz_ * ins)
                r1h = (r1[0] - ux_ * ins, r1[1] - uz_ * ins)
                is_pyramid = (r0h[0] - r1h[0]) * ux_ + (r0h[1] - r1h[1]) * uz_ <= 0.05
                if is_pyramid:
                    apex = (0.5 * (r0h[0] + r1h[0]), 0.5 * (r0h[1] + r1h[1]))
                    for ei in range(4):
                        e = edges[ei]
                        p0, p1 = cn[ei], cn[(ei + 1) % 4]
                        pts = [(p0[0], y_e, p0[1]), (p1[0], y_e, p1[1]), (apex[0], y_r, apex[1])]
                        _emit_tri(scene, pts, ridge_tex, uvs=[(0, 0), (e["L"] / 2.0, 0), (e["L"] / 4.0, roof_h / 2.0)],
                                  out_n=(e["nx"] * 0.45, 1.0, e["nz"] * 0.45))
                else:
                    slopes = [
                        ([(cn[1][0], y_e, cn[1][1]), (cn[2][0], y_e, cn[2][1]), (r1h[0], y_r, r1h[1]), (r0h[0], y_r, r0h[1])], (edges[1]["nx"] * 0.45, 1.0, edges[1]["nz"] * 0.45)),
                        ([(cn[3][0], y_e, cn[3][1]), (cn[0][0], y_e, cn[0][1]), (r0h[0], y_r, r0h[1]), (r1h[0], y_r, r1h[1])], (edges[3]["nx"] * 0.45, 1.0, edges[3]["nz"] * 0.45)),
                    ]
                    for pts, on in slopes:
                        w_u = math.hypot(pts[1][0] - pts[0][0], pts[1][2] - pts[0][2]) / 2.0
                        w_v = math.sqrt((pts[3][0] - pts[0][0]) ** 2 + (pts[3][1] - pts[0][1]) ** 2 + (pts[3][2] - pts[0][2]) ** 2) / 2.0
                        _emit_quad(scene, pts, ridge_tex, uvs=[(0, 0), (w_u, 0), (w_u, w_v), (0, w_v)], out_n=on)
                    for ei, re in ((0, r0h), (2, r1h)):
                        e = edges[ei]
                        p0, p1 = cn[ei], cn[(ei + 1) % 4]
                        pts = [(p0[0], y_e, p0[1]), (p1[0], y_e, p1[1]), (re[0], y_r, re[1])]
                        _emit_tri(scene, pts, ridge_tex, uvs=[(0, 0), (e["L"] / 2.0, 0), (e["L"] / 4.0, roof_h / 2.0)],
                                  out_n=(e["nx"] * 0.45, 1.0, e["nz"] * 0.45))
        top_y = eave_y + roof_h
    elif roof == "ridge_poly" or (roof in ("gable", "hip") and n > 4):
        # Cycle 4/5/6: pitched ridge/hip roof for ALL n>4 footprints (convex AND nonconvex).
        # Cycle 6: tries multiple ridge axes (PCA major/minor, OBB long/short, two longest
        # edge axes) with validation thresholds -0.08 then 0.0, then a star-shaped apex roof,
        # so most previously flat-fallback concave outlines now get pitched roofs.
        rmat = roof_mat
        cxx = sum((p[0] - cx) ** 2 for p in fp) / n
        czz = sum((p[1] - cz) ** 2 for p in fp) / n
        cxz = sum((p[0] - cx) * (p[1] - cz) for p in fp) / n
        theta0 = 0.5 * math.atan2(2.0 * cxz, cxx - czz)
        try:
            _, _, _oL, _oW, oyaw = obb_of_poly(fp)
        except Exception:
            oyaw = theta0
        cand_axes = [theta0, theta0 + math.pi / 2.0, oyaw, oyaw + math.pi / 2.0]
        for ei in sorted(range(len(edges)), key=lambda i: -edges[i]["L"])[:4]:
            ang_e = math.atan2(edges[ei]["uz"], edges[ei]["ux"])
            cand_axes.append(ang_e)
            cand_axes.append(ang_e + math.pi / 2.0)
        # Cycle 7: uniform axis sweep so deeply notched / skewed footprints find a valid ridge
        for k_ax in range(12):
            cand_axes.append(theta0 + k_ax * math.pi / 12.0)

        def eval_axis(theta_, thresh):
            ux_, uz_ = math.cos(theta_), math.sin(theta_)
            vx_, vz_ = -uz_, ux_
            us_ = [(p[0] - cx) * ux_ + (p[1] - cz) * uz_ for p in fp]
            vs_ = [(p[0] - cx) * vx_ + (p[1] - cz) * vz_ for p in fp]
            umin_, umax_ = min(us_), max(us_)
            vmin_, vmax_ = min(vs_), max(vs_)
            vc_ = 0.5 * (vmin_ + vmax_)
            span_ = umax_ - umin_
            width_ = vmax_ - vmin_
            if width_ < 2.6 or span_ < 2.6:
                return None
            if roof == "ridge_poly":
                rh_ = float(spec.get("roof_h", 2.8))
            else:
                rh_ = min(3.4, max(1.7, width_ * 0.27))
            inset_ = min(0.30 * span_, max(0.05, 0.42 * width_))
            uc0_, uc1_ = umin_ + inset_, umax_ - inset_
            if uc1_ < uc0_:
                uc0_ = uc1_ = 0.5 * (umin_ + umax_)
            y_r_ = eave_y + rh_
            y_e_ = eave_y - 0.02

            def rpt_(u):
                uc = min(max(u, uc0_), uc1_)
                return (cx + uc * ux_ + vc_ * vx_, y_r_, cz + uc * uz_ + vc_ * vz_)
            for i in range(n):
                e = edges[i]
                p0, p1 = fp[i], fp[(i + 1) % n]
                u0 = (p0[0] - cx) * ux_ + (p0[1] - cz) * uz_
                u1 = (p1[0] - cx) * ux_ + (p1[1] - cz) * uz_
                ra, rb = rpt_(u0), rpt_(u1)
                rx = 0.5 * (ra[0] + rb[0])
                rz = 0.5 * (ra[2] + rb[2])
                mx = 0.5 * (p0[0] + p1[0])
                mz = 0.5 * (p0[1] + p1[1])
                dot = (rx - mx) * e["nx"] + (rz - mz) * e["nz"]
                if dot > thresh:
                    return None
            return {"ux": ux_, "uz": uz_, "vx": vx_, "vz": vz_, "vc": vc_, "span": span_,
                    "width": width_, "rh": rh_, "uc0": uc0_, "uc1": uc1_, "y_r": y_r_, "y_e": y_e_}

        chosen = None
        # Cycle 7: also accept slightly overhanging ridges (thresh 0.12 / 0.26) so more
        # strongly concave footprints get a pitched ridge roof instead of a flat deck.
        for thresh in (-0.08, 0.0, 0.12, 0.26, 0.42):
            for theta_ in cand_axes:
                a = eval_axis(theta_, thresh)
                if a is not None:
                    chosen = a
                    break
            if chosen is not None:
                break

        if chosen is not None:
            ux_, uz_ = chosen["ux"], chosen["uz"]
            vx_, vz_ = chosen["vx"], chosen["vz"]
            vc_ = chosen["vc"]
            rh = chosen["rh"]
            uc0_, uc1_ = chosen["uc0"], chosen["uc1"]
            y_r, y_e = chosen["y_r"], chosen["y_e"]
            width = chosen["width"]

            def ridge_pt(u):
                uc = min(max(u, uc0_), uc1_)
                return (cx + uc * ux_ + vc_ * vx_, y_r, cz + uc * uz_ + vc_ * vz_)
            for i in range(n):
                e = edges[i]
                p0, p1 = fp[i], fp[(i + 1) % n]
                u0 = (p0[0] - cx) * ux_ + (p0[1] - cz) * uz_
                u1 = (p1[0] - cx) * ux_ + (p1[1] - cz) * uz_
                ra, rb = ridge_pt(u0), ridge_pt(u1)
                on = (e["nx"] * 0.45, 1.0, e["nz"] * 0.45)
                if math.hypot(rb[0] - ra[0], rb[2] - ra[2]) < 0.15:
                    rm = (0.5 * (ra[0] + rb[0]), 0.5 * (ra[1] + rb[1]), 0.5 * (ra[2] + rb[2]))
                    pts = [(p0[0], y_e, p0[1]), (p1[0], y_e, p1[1]), rm]
                    _emit_tri(scene, pts, rmat, uvs=[(0, 0), (e["L"] / 2.0, 0), (e["L"] / 4.0, rh / 2.0)], out_n=on)
                else:
                    pts = [(p0[0], y_e, p0[1]), (p1[0], y_e, p1[1]), rb, ra]
                    w_u = e["L"] / 2.0
                    # Cycle 8: per-corner slope length so clamped/skewed ridge facets keep square tiles
                    va = math.sqrt((ra[0] - p0[0]) ** 2 + (ra[1] - y_e) ** 2 + (ra[2] - p0[1]) ** 2) / 2.0
                    vb = math.sqrt((rb[0] - p1[0]) ** 2 + (rb[1] - y_e) ** 2 + (rb[2] - p1[1]) ** 2) / 2.0
                    _emit_quad(scene, pts, rmat, uvs=[(0, 0), (w_u, 0), (w_u, vb), (0, va)], out_n=on)
            top_y = eave_y + rh
            roof_h_out = rh
            roof_is_flat = False
            ridge_meta = {"cx": cx, "cz": cz, "ux": ux_, "uz": uz_, "vx": vx_, "vz": vz_,
                          "vc": vc_, "width": width, "y_r": y_r, "y_e": y_e, "rh": rh,
                          "uc0": uc0_, "uc1": uc1_}
        else:
            # try star-shaped apex roof: centroid if visible by >= 0.25 m, else grid-search the
            # point of maximum clearance from all edge half-planes (Cycle 7 handles strongly concave
            # footprints with d0 >= 0.06 m that previously fell back to flat decks).
            def _min_margin(px_, pz_):
                mm = 1e9
                for i in range(n):
                    p0, p1 = fp[i], fp[(i + 1) % n]
                    e = edges[i]
                    mx = 0.5 * (p0[0] + p1[0])
                    mz = 0.5 * (p0[1] + p1[1])
                    dd = -((px_ - mx) * e["nx"] + (pz_ - mz) * e["nz"])
                    if dd < mm:
                        mm = dd
                return mm
            apx, apz = cx, cz
            d0 = _min_margin(cx, cz)
            if d0 < 0.25:
                best_d, best_p = d0, (cx, cz)
                minx_p = min(p[0] for p in fp); maxx_p = max(p[0] for p in fp)
                minz_p = min(p[1] for p in fp); maxz_p = max(p[1] for p in fp)
                for gi in range(11):
                    gx = minx_p + (maxx_p - minx_p) * (gi + 0.5) / 11.0
                    for gj in range(11):
                        gz = minz_p + (maxz_p - minz_p) * (gj + 0.5) / 11.0
                        if not _point_in_poly(gx, gz, fp):
                            continue
                        dd = _min_margin(gx, gz)
                        if dd > best_d:
                            best_d, best_p = dd, (gx, gz)
                if best_d > d0:
                    d0 = best_d
                    apx, apz = best_p
            if d0 >= 0.03:
                if roof == "ridge_poly":
                    rh = float(spec.get("roof_h", 2.8))
                elif d0 >= 0.25:
                    rh = min(3.2, max(1.7, min(2.0 * d0, 12.0) * 0.42))
                else:
                    rh = max(0.85, min(1.7, 1.05 + 1.8 * d0))
                y_r = eave_y + rh
                y_e = eave_y - 0.02
                for i in range(n):
                    e = edges[i]
                    p0, p1 = fp[i], fp[(i + 1) % n]
                    on = (e["nx"] * 0.45, 1.0, e["nz"] * 0.45)
                    pts = [(p0[0], y_e, p0[1]), (p1[0], y_e, p1[1]), (apx, y_r, apz)]
                    _emit_tri(scene, pts, rmat, uvs=[(0, 0), (e["L"] / 2.0, 0), (e["L"] / 4.0, rh / 2.0)], out_n=on)
                top_y = eave_y + rh
                roof_h_out = rh
                roof_is_flat = False
                ridge_meta = {"kind": "apex", "cx": apx, "cz": apz, "y_r": y_r, "y_e": y_e, "rh": rh, "d0": d0,
                              "edges": [(0.5 * (fp[i][0] + fp[(i + 1) % n][0]), 0.5 * (fp[i][1] + fp[(i + 1) % n][1]),
                                         edges[i]["nx"], edges[i]["nz"]) for i in range(n)]}
            else:
                # Cycle 9: multi-band pitched gable "tent" roof decomposition for deeply concave
                # footprints. Greedily finds up to 4 inscribed gable bands whose lateral extents span
                # the polygon cross-section (clipped per row), so the whole footprint is covered by
                # real sloped tiled roof planes with ridges, gable ends, eave gutters, downpipes and
                # ridge skylights - no flat skirt deck remains.
                tent_ok = False
                try:
                    tent_rects = _find_tent_rects(fp, pad=0.26, step=1.0, min_dim=1.75, max_tents=4)
                    if tent_rects:
                        margin_fn = lambda px_, pz_: _poly_margin(px_, pz_, fp)
                        y_et = eave_y - 0.02
                        bands_meta = []
                        top_y = eave_y + 0.45
                        roof_h_out = 0.45
                        # Cycle 10: precompute band frames so each band can be clipped against
                        # already-placed (higher-priority) bands. Main band (bi=0) spans the full
                        # cross-section; secondary bands are clipped longitudinally AND laterally so
                        # they tuck under the main band's slopes instead of crossing its ridge.
                        band_frames = []
                        for bi, (tcx, tcz, hu, hv, th) in enumerate(tent_rects):
                            if hu >= hv:
                                ux_, uz_ = math.cos(th), math.sin(th)
                            else:
                                ux_, uz_ = -math.sin(th), math.cos(th)
                            vx_, vz_ = -uz_, ux_
                            hl_t, hw_t = max(hu, hv), min(hu, hv)
                            band_frames.append({
                                "bi": bi, "tcx": tcx, "tcz": tcz, "ux": ux_, "uz": uz_, "vx": vx_, "vz": vz_,
                                "hl": hl_t, "hw": hw_t,
                                "rh": min(3.0, max(1.55, hw_t * 2.0 * (0.27 if bi == 0 else 0.24))),
                            })
                        priors = []   # already-built bands (main first) for overlap clipping
                        for fr in band_frames:
                            bi = fr["bi"]
                            tcx, tcz = fr["tcx"], fr["tcz"]
                            ux_, uz_, vx_, vz_ = fr["ux"], fr["uz"], fr["vx"], fr["vz"]
                            hl_t, hw_t, rh_ = fr["hl"], fr["hw"], fr["rh"]
                            u_neg = _tent_ray_extent(margin_fn, tcx, tcz, -ux_, -uz_)
                            u_pos = _tent_ray_extent(margin_fn, tcx, tcz, ux_, uz_)
                            if bi > 0:
                                u_neg = min(u_neg, hl_t + 1.2)
                                u_pos = min(u_pos, hl_t + 1.2)
                            if u_neg + u_pos < 1.2:
                                continue
                            lat_cap = 1e9 if bi == 0 else (hw_t * 1.22 + 2.4)
                            nu_ = max(2, int((u_neg + u_pos) / 1.0) + 1)
                            rows = []
                            for i_r in range(nu_):
                                du_ = -u_neg + (u_neg + u_pos) * i_r / (nu_ - 1)
                                px_ = tcx + ux_ * du_
                                pz_ = tcz + uz_ * du_
                                # clip secondary bands where they would collide with a prior band's body
                                if bi > 0 and any(_point_in_poly(px_, pz_, fp) is False for _ in ()):
                                    pass
                                if margin_fn(px_, pz_) < -0.35:
                                    rows.append((du_, 0.0, 0.0))
                                    continue
                                lo_ = min(_tent_ray_extent(margin_fn, px_, pz_, -vx_, -vz_), lat_cap)
                                hi_ = min(_tent_ray_extent(margin_fn, px_, pz_, vx_, vz_), lat_cap)
                                if lo_ + hi_ < 0.4:
                                    rows.append((du_, 0.0, 0.0))
                                else:
                                    rows.append((du_, lo_, hi_))
                            while rows and rows[0][1] + rows[0][2] < 0.4:
                                rows.pop(0)
                            while rows and rows[-1][1] + rows[-1][2] < 0.4:
                                rows.pop()
                            if len(rows) < 2:
                                continue
                            y_rt = eave_y + rh_
                            top_y = max(top_y, y_rt)
                            roof_h_out = max(roof_h_out, rh_)

                            def band_pt(u_, v_, y_):
                                return (tcx + ux_ * u_ + vx_ * v_, y_, tcz + uz_ * u_ + vz_ * v_)

                            # overlap intervals (for secondary bands) against prior bands
                            ov_iv = []
                            if bi > 0:
                                for pb in priors:
                                    t0_, t1_ = _band_overlap_interval(
                                        ux_, uz_, vx_, vz_, tcx, tcz, rows,
                                        (pb["cx"], pb["cz"], pb["ux"], pb["uz"], pb["vx"], pb["vz"], pb["rows"]))
                                    if t1_ > t0_ - 0.1:
                                        ov_iv.append((t0_, t1_))
                            in_ov = lambda du_: any(a_ - 0.1 <= du_ <= b_ + 0.1 for (a_, b_) in ov_iv)

                            # slopes (skipped inside main-band overlap so secondary roofs tuck under)
                            prev = None
                            for (du_, lo_, hi_) in rows:
                                vc_ = 0.5 * (hi_ - lo_)
                                cur = {
                                    "u": du_,
                                    "rl": band_pt(du_, -lo_, y_et),
                                    "rr": band_pt(du_, hi_, y_et),
                                    "rc": band_pt(du_, vc_, y_rt),
                                    "vc": vc_, "lo": lo_, "hi": hi_,
                                }
                                if prev is not None and not in_ov(0.5 * (cur["u"] + prev["u"])):
                                    u_span = 0.5 * (cur["u"] - prev["u"])
                                    for (e_a, e_b, c_a, c_b, sgn_) in (
                                        (prev["rl"], cur["rl"], prev["rc"], cur["rc"], -1.0),
                                        (cur["rr"], prev["rr"], cur["rc"], prev["rc"], 1.0),
                                    ):
                                        pts_s = [e_a, e_b, c_b, c_a]
                                        run_a = math.hypot(c_a[0] - e_a[0], c_a[2] - e_a[2])
                                        run_b = math.hypot(c_b[0] - e_b[0], c_b[2] - e_b[2])
                                        sl_a = math.sqrt(run_a * run_a + rh_ * rh_) / 2.0
                                        sl_b = math.sqrt(run_b * run_b + rh_ * rh_) / 2.0
                                        on_s = (vx_ * sgn_ * 0.55, 1.0, vz_ * sgn_ * 0.55)
                                        _emit_quad(scene, pts_s, rmat,
                                                   uvs=[(0, 0), (u_span, 0), (u_span, sl_b), (0, sl_a)], out_n=on_s)
                                prev = cur
                            # gable end triangles closing free band ends (not where band is buried)
                            for (row_e, sgn_) in ((rows[0], -1.0), (rows[-1], 1.0)):
                                du_, lo_, hi_ = row_e
                                if lo_ + hi_ < 0.5 or in_ov(du_):
                                    continue
                                vc_e = 0.5 * (hi_ - lo_)
                                pa_ = band_pt(du_, -lo_, y_et)
                                pb_ = band_pt(du_, hi_, y_et)
                                pc_ = band_pt(du_, vc_e, y_rt)
                                _emit_tri(scene, [pa_, pb_, pc_], wall,
                                          uvs=[(0, 0), ((lo_ + hi_) / 2.0, 0), ((lo_ + hi_) / 4.0, rh_ / 2.0)],
                                          out_n=(ux_ * sgn_, 0.0, uz_ * sgn_))
                            # dark metal ridge cap ribbon along the ridge line (clipped at overlaps)
                            cap_hw = 0.17
                            for k_r in range(len(rows) - 1):
                                u0_, l0_, h0_ = rows[k_r]
                                u1_, l1_, h1_ = rows[k_r + 1]
                                if in_ov(0.5 * (u0_ + u1_)):
                                    continue
                                vc0_, vc1_ = 0.5 * (h0_ - l0_), 0.5 * (h1_ - l1_)
                                for sgn_ in (-1.0, 1.0):
                                    p_a = band_pt(u0_, vc0_ + sgn_ * cap_hw, y_rt - 0.04)
                                    p_b = band_pt(u1_, vc1_ + sgn_ * cap_hw, y_rt - 0.04)
                                    p_c = band_pt(u1_, vc1_, y_rt + 0.055)
                                    p_d = band_pt(u0_, vc0_, y_rt + 0.055)
                                    _emit_quad(scene, [p_a, p_b, p_c, p_d], "RoofRidgeDarkDE",
                                               uvs=[(0, 0), (1, 0), (1, 1), (0, 1)],
                                               out_n=(vx_ * sgn_ * 0.7, 1.0, vz_ * sgn_ * 0.7))
                            # main band: zinc eave gutters, fascia, downpipes, ridge skylights
                            if bi == 0:
                                for side_v, sgn_ in ((-1.0, -1.0), (1.0, 1.0)):
                                    for k_r in range(len(rows) - 1):
                                        u0_, l0_, h0_ = rows[k_r]
                                        u1_, l1_, h1_ = rows[k_r + 1]
                                        v0_ = side_v * (l0_ if side_v < 0 else h0_)
                                        v1_ = side_v * (l1_ if side_v < 0 else h1_)
                                        pf = [band_pt(u0_, v0_, y_et - 0.24), band_pt(u1_, v1_, y_et - 0.24),
                                              band_pt(u1_, v1_, y_et + 0.02), band_pt(u0_, v0_, y_et + 0.02)]
                                        _emit_quad(scene, pf, "DormerTrimDE", uvs=[(0, 0), (1, 0), (1, 11), (0, 11)],
                                                   out_n=(vx_ * sgn_, 0.0, vz_ * sgn_))
                                        pg0 = band_pt(u0_, v0_ + sgn_ * 0.06, y_et - 0.10)
                                        pg1 = band_pt(u1_, v1_ + sgn_ * 0.06, y_et - 0.10)
                                        add_wire_segment(scene, pg0[0], pg0[1], pg0[2], pg1[0], pg1[1], pg1[2],
                                                         "DownpipeZincDE", thick=0.090)
                                    # larger end profiles for the main zinc gutter (outlet heads)
                                    for row_e in (rows[0], rows[-1]):
                                        du_, lo_, hi_ = row_e
                                        vv_e = side_v * ((lo_ if side_v < 0 else hi_) - 0.10)
                                        pe_ = band_pt(du_, vv_e, y_et - 0.12)
                                        add_world_box(scene, pe_[0] - 0.11, pe_[1] - 0.11, pe_[2] - 0.11,
                                                      pe_[0] + 0.11, pe_[1] + 0.11, pe_[2] + 0.11,
                                                      "DownpipeZincDE", skip_bottom=False)
                                for (row_e, _sg) in ((rows[0], -1.0), (rows[-1], 1.0)):
                                    du_, lo_, hi_ = row_e
                                    for side_v in (-1.0, 1.0):
                                        vv_ = side_v * ((lo_ if side_v < 0 else hi_) - 0.10)
                                        pd_ = band_pt(du_, vv_, 0.0)
                                        add_world_box(scene, pd_[0] - 0.042, plinth_top - 0.1, pd_[2] - 0.042,
                                                      pd_[0] + 0.042, eave_y - 0.10, pd_[2] + 0.042,
                                                      "DownpipeZincDE", skip_bottom=False)
                                # framed ridge skylights (white trim surround + glass + dark curb)
                                for frac_u in (0.34, 0.67):
                                    kk = min(len(rows) - 2, max(0, int(round(frac_u * (len(rows) - 1)))))
                                    ua_, la_, ha_ = rows[kk]
                                    ub_, lb_, hb_ = rows[kk + 1]
                                    vca_, vcb_ = 0.5 * (ha_ - la_), 0.5 * (hb_ - lb_)
                                    if (ha_ - vca_) >= (vca_ + la_):
                                        sgn_ = 1.0
                                        wa_, wb_ = ha_ - vca_, hb_ - vcb_
                                    else:
                                        sgn_ = -1.0
                                        wa_, wb_ = vca_ + la_, vcb_ + lb_
                                    if wa_ < 1.2 or wb_ < 1.2:
                                        continue
                                    def sk_pt(uu_, vc_, ww_, sf_):
                                        return band_pt(uu_, vc_ + sgn_ * ww_ * sf_, y_rt - rh_ * sf_ + 0.062)
                                    du_mid = 0.5 * (ua_ + ub_)
                                    half_u = 0.56
                                    ua1, ub1 = du_mid - half_u, du_mid + half_u
                                    q_f0 = [sk_pt(ua1, vca_, wa_, 0.86), sk_pt(ub1, vcb_, wb_, 0.86),
                                            sk_pt(ub1, vcb_, wb_, 0.34), sk_pt(ua1, vca_, wa_, 0.34)]
                                    q_f1 = [sk_pt(ua1 - 0.08, vca_, wa_, 0.92), sk_pt(ub1 + 0.08, vcb_, wb_, 0.92),
                                            sk_pt(ub1 + 0.08, vcb_, wb_, 0.28), sk_pt(ua1 - 0.08, vca_, wa_, 0.28)]
                                    on_sk = (vx_ * sgn_ * 0.6, 1.0, vz_ * sgn_ * 0.6)
                                    _emit_quad(scene, q_f1, "DormerTrimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=on_sk)
                                    _emit_quad(scene, q_f0, "THA7WindowAtlasDE",
                                               uvs=[(0.06, 0.06), (0.44, 0.06), (0.44, 0.94), (0.06, 0.94)], out_n=on_sk)
                            # Cycle 10: secondary bands get clipped zinc gutter / eave trim + valley
                            # flashing strips where they meet the prior band, and 1 small skylight.
                            else:
                                for side_v, sgn_ in ((-1.0, -1.0), (1.0, 1.0)):
                                    for k_r in range(len(rows) - 1):
                                        u0_, l0_, h0_ = rows[k_r]
                                        u1_, l1_, h1_ = rows[k_r + 1]
                                        if in_ov(0.5 * (u0_ + u1_)):
                                            continue
                                        v0_ = side_v * (l0_ if side_v < 0 else h0_)
                                        v1_ = side_v * (l1_ if side_v < 0 else h1_)
                                        pg0 = band_pt(u0_, v0_, y_et - 0.07)
                                        pg1 = band_pt(u1_, v1_, y_et - 0.07)
                                        add_wire_segment(scene, pg0[0], pg0[1], pg0[2], pg1[0], pg1[1], pg1[2],
                                                         "DownpipeZincDE", thick=0.070)
                                # valley / step-flashing strips along both ends of this secondary band
                                for (row_e, sgn_) in ((rows[0], -1.0), (rows[-1], 1.0)):
                                    du_, lo_, hi_ = row_e
                                    if lo_ + hi_ < 0.6 or in_ov(du_):
                                        continue
                                    vc_e = 0.5 * (hi_ - lo_)
                                    p_a = band_pt(du_, -lo_, y_et + 0.015)
                                    p_b = band_pt(du_, hi_, y_et + 0.015)
                                    p_c = band_pt(du_ + sgn_ * 0.28, vc_e, y_rt + 0.02)
                                    _emit_tri(scene, [p_a, p_b, p_c], "RoofRidgeDarkDE",
                                              uvs=[(0, 0), (1, 0), (0.5, 1)],
                                              out_n=(ux_ * sgn_, 0.8, uz_ * sgn_))
                                if len(rows) >= 4:
                                    kk = len(rows) // 2
                                    ua_, la_, ha_ = rows[kk - 1]
                                    ub_, lb_, hb_ = rows[kk + 1]
                                    if min(ha_ - la_, hb_ - lb_) >= 1.8:
                                        vca_, vcb_ = 0.5 * (ha_ - la_), 0.5 * (hb_ - lb_)
                                        du_mid = 0.5 * (ua_ + ub_)
                                        q_s = [band_pt(du_mid - 0.30, vca_ + 0.42 * (ha_ - vca_), y_rt - 0.42 * rh_ + 0.06),
                                               band_pt(du_mid + 0.30, vcb_ + 0.42 * (hb_ - vcb_), y_rt - 0.42 * rh_ + 0.06),
                                               band_pt(du_mid + 0.30, vcb_ + 0.30 * (hb_ - vcb_), y_rt - 0.30 * rh_ + 0.06),
                                               band_pt(du_mid - 0.30, vca_ + 0.30 * (ha_ - vca_), y_rt - 0.30 * rh_ + 0.06)]
                                        _emit_quad(scene, q_s, "THA7WindowAtlasDE",
                                                   uvs=[(0.06, 0.06), (0.44, 0.06), (0.44, 0.94), (0.06, 0.94)],
                                                   out_n=(vx_ * 0.5, 1.0, vz_ * 0.5))
                            priors.append({
                                "cx": tcx, "cz": tcz, "ux": ux_, "uz": uz_, "vx": vx_, "vz": vz_,
                                "rows": [(r[0], r[1], r[2]) for r in rows], "hl": hl_t, "hw": hw_t,
                                "rh": rh_, "y_r": y_rt, "y_e": y_et,
                            })
                            bands_meta.append({
                                "cx": tcx, "cz": tcz, "ux": ux_, "uz": uz_, "vx": vx_, "vz": vz_,
                                "hl": hl_t, "hw": hw_t, "rh": rh_, "y_r": y_rt, "y_e": y_et,
                                "rows": [(r[0], r[1], r[2]) for r in rows],
                            })
                        if bands_meta:
                            mb0 = bands_meta[0]
                            ridge_meta = {
                                "kind": "tent", "bands": bands_meta,
                                "cx": mb0["cx"], "cz": mb0["cz"], "ux": mb0["ux"], "uz": mb0["uz"],
                                "vx": mb0["vx"], "vz": mb0["vz"], "vc": 0.0, "width": mb0["hw"] * 2.0,
                                "y_r": mb0["y_r"], "y_e": mb0["y_e"], "rh": mb0["rh"],
                                "uc0": -mb0["hl"], "uc1": mb0["hl"],
                            }
                            roof_is_flat = False
                            tent_ok = True
                    if not tent_ok:
                        raise ValueError("no tent bands found")
                except Exception as exc_t:
                    tent_ok = False
                if not tent_ok:
                    # last-resort low pitched hip tile cap (never a flat skirt deck)
                    inner = shrink_toward_centroid(fp, 0.92)
                    cy = eave_y + 0.46
                    lc = scene.to_local(cx, cy, cz)
                    ci = scene.mesh.add_vert(*lc)
                    lidxs = [scene.mesh.add_vert(*scene.to_local(p[0], eave_y - 0.02, p[1])) for p in inner]
                    for k in range(len(inner)):
                        jn = (k + 1) % len(inner)
                        p_a, p_b = inner[k], inner[jn]
                        on_ = ((p_a[0] + p_b[0]) * 0.5 - cx, 1.0, (p_a[1] + p_b[1]) * 0.5 - cz)
                        tri_ = [ci, lidxs[k], lidxs[jn]]
                        scene.mesh.add_face(tuple(tri_), rmat, uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)
                    top_y = eave_y + 0.46
                    roof_h_out = 0.46
                    roof_is_flat = False
    else:
        # non-convex n>4 pitched -> flat deck fallback
        inner = shrink_toward_centroid(fp, 0.94)
        cy = eave_y + 0.13
        lc = scene.to_local(cx, cy, cz)
        ci = scene.mesh.add_vert(*lc)
        lidxs = [scene.mesh.add_vert(*scene.to_local(p[0], cy, p[1])) for p in inner]
        for k in range(len(inner)):
            jn = (k + 1) % len(inner)
            p_a, p_b = inner[k], inner[jn]
            la = scene.to_local(p_a[0], cy, p_a[1])
            lb = scene.to_local(p_b[0], cy, p_b[1])
            e1 = (lb[0] - la[0], lb[1] - la[1])
            e2 = (lc[0] - la[0], lc[1] - la[1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                scene.mesh.add_face((ci, lidxs[k], lidxs[jn]), deck_mat,
                                    uvs=[(cx / 2.0, cz / 2.0), (p_a[0] / 2.0, p_a[1] / 2.0), (p_b[0] / 2.0, p_b[1] / 2.0)], smooth=False)
            else:
                scene.mesh.add_face((ci, lidxs[jn], lidxs[k]), deck_mat,
                                    uvs=[(cx / 2.0, cz / 2.0), (p_b[0] / 2.0, p_b[1] / 2.0), (p_a[0] / 2.0, p_a[1] / 2.0)], smooth=False)
        top_y = eave_y + 0.45
        roof_h_out = 0.45
        roof_is_flat = True

    bh = {
        "fp": fp, "edges": edges, "n": n, "cx": cx, "cz": cz,
        "gmin_fp": gmin_fp, "gmin_all": gmin_all, "plinth_top": plinth_top,
        "eave_y": eave_y, "roof_h": roof_h_out, "roof_is_flat": roof_is_flat,
        "ridge": ridge_meta, "top_y": top_y, "y_base": y_base,
        "wall": wall, "spec": spec, "wall_top": wall_band_top,
    }
    base_y = gmin_fp
    h_coll = max(top_y, wall_band_top) - base_y + 0.2
    register_building_collider(scene, name, fp, base_y, h_coll)
    return bh


def add_windows(scene, bh, spec, idx, rng):
    edges = bh["edges"]
    n = len(edges)
    if n < 3:
        return
    eave = bh["eave_y"]
    ptop = bh["plinth_top"]
    floors = int(spec["floors"])
    floor_h = float(spec["floor_h"])
    frame_mat = spec["frame_mat"]
    role = spec["role"]
    area = float(poly_signed_area(bh["fp"])) if bh["fp"] else 1.0
    area = abs(area)

    # Face ranking by length
    ranks = sorted(range(n), key=lambda i: -edges[i]["L"])
    main_i = ranks[0]
    sec_i = ranks[1] if n > 1 else main_i

    if role == "greenhouse":
        # Glasshouse: GalvSteel mullion ribs along long faces + ridge bar
        for i in ranks[:2]:
            e = edges[i]
            L = e["L"]
            if L < 3.0:
                continue
            nm = max(2, int(round(L / 2.4)))
            for k in range(nm + 1):
                uc = 0.12 + (L - 0.24) * k / nm
                emit_face_quad(scene, e, uc - 0.04, uc + 0.04, ptop, eave, 0.05, "GalvSteelDE", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, 0.05, L - 0.05, ptop + 0.03, ptop + 0.12, 0.055, "GalvSteelDE", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, 0.05, L - 0.05, eave - 0.14, eave - 0.04, 0.055, "GalvSteelDE", uv=(0, 0, 1, 1))
        return

    if role == "commercial" and floors == 1:
        # Clerestory ribbon/tall strip windows + glass entrance band handled in shopfront
        for rank, i in enumerate(ranks):
            e = edges[i]
            L = e["L"]
            if L < 5.0:
                continue
            is_main = (i == main_i)
            if rank > 2 and L < 9.0:
                continue
            if is_main and spec.get("shopfront"):
                # upper clerestory strip near eave above shopfront fascia
                y1 = eave - 0.35
                y0 = max(ptop + 2.9, y1 - 1.15)
                if y1 - y0 > 0.5:
                    ns = max(2, min(7, int(round(L / 4.2))))
                    for b in range(ns):
                        uc = 0.8 + (L - 1.6) * (b + 0.5) / ns
                        ww = min(2.8, (L - 1.6) / ns * 0.66)
                        emit_face_quad(scene, e, uc - ww * 0.5, uc + ww * 0.5, y0, y1, 0.055, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
                continue
            y0 = ptop + max(1.2, floor_h * 0.42)
            y1 = min(eave - 0.4, y0 + 1.25)
            if y1 - y0 < 0.6:
                continue
            ns = max(1, min(5, int(round(L / 5.2))))
            for b in range(ns):
                uc = 0.8 + (L - 1.6) * (b + 0.5) / ns
                ww = min(1.5, (L - 1.6) / ns * 0.48)
                emit_window(scene, e, uc, y0, ww, y1 - y0, frame_mat, framed=(b == 0 and rank < 2), sill=False)
        return

    if role == "garage":
        e = edges[main_i]
        L = e["L"]
        if L >= 2.2:
            u0, u1 = L * 0.10, L * 0.90
            ya = ptop + 0.05
            yb = ptop + min(2.2, max(1.8, floor_h - 0.15))
            emit_face_quad(scene, e, u0, u1, ya, yb, 0.045, "GarageDoorSteelDE", uv=(0, 0, 1, 1))
        return

    # Generic residential / apartments / school / public / church fallback
    school = spec.get("school", False)
    hero = spec.get("hero") is not None
    for rank, i in enumerate(ranks):
        e = edges[i]
        L = e["L"]
        if L < 3.2:
            continue
        is_main = (i == main_i)
        is_sec = (i == sec_i)
        if hero or school:
            if is_main:
                nb = max(2, min(6, int(round(L / 4.0))))
            elif is_sec:
                nb = max(2, min(5, int(round(L / 4.6))))
            else:
                nb = max(1, min(3, int(round(L / 5.5)))) if L >= 4.5 else 0
        elif role == "apartments":
            if is_main:
                nb = max(2, min(3, int(round(L / 4.8))))
            elif is_sec:
                nb = max(1, min(2, int(round(L / 5.8))))
            else:
                nb = 1 if L >= 5.0 else 0
        else:
            if is_main:
                nb = max(1, min(3, int(round(L / 4.8))))
            elif is_sec:
                nb = max(1, min(3, int(round(L / 5.4)))) if L >= 4.2 else 0
            else:
                nb = max(1, min(2, int(round(L / 7.0)))) if L >= 5.5 else 0
        if nb <= 0:
            continue
        u_off = 0.75
        usable = max(0.8, L - 2.0 * u_off)
        bw = usable / nb
        ww = min(1.36, bw * 0.50)
        wh = min(1.36, max(0.82, floor_h - 1.16))
        if school:
            ww = min(1.9, bw * 0.64)
            wh = min(1.55, max(0.95, floor_h - 1.10))
        wy_base = 0.88 if not school else 0.95
        start_fl = 1 if (spec.get("shopfront") and (is_main or is_sec) and floors >= 2) else 0
        if rank > 2 and not (hero or school) and floors > 1:
            # upper small faces only ground + 1st floor
            max_fl = min(floors, 2)
        else:
            max_fl = floors
        if max_fl <= start_fl:
            continue
        for fl in range(start_fl, max_fl):
            fl_y0 = ptop + fl * floor_h
            wy0 = fl_y0 + wy_base
            if wy0 + wh > eave - 0.18:
                wy0 = max(fl_y0 + 0.30, eave - 0.18 - wh)
            if wy0 + wh - wy0 < 0.45:
                continue
            for b in range(nb):
                uc = u_off + bw * (b + 0.5)
                # Cycle 4: per-bay window aspect variation for less repetitive facades
                hv = (idx * 7 + b * 13 + fl * 5) % 5
                ww_b = min(1.42, ww * (0.90 + 0.055 * hv))
                wh_b = min(1.42, wh * (0.94 + 0.035 * ((idx + b + fl) % 3)))
                if wy0 + wh_b > eave - 0.18:
                    wy0 = max(fl_y0 + 0.30, eave - 0.18 - wh_b)
                framed = (is_main and not school) or (school and b == 0 and rank < 2)
                shutter_m = spec.get("shutter_mat") if (role == "house" and is_main and fl <= 1) else None
                if school:
                    framed = True
                    emit_window(scene, e, uc, wy0, ww_b, wh_b, frame_mat, framed=True, sill=False)
                else:
                    sill = (is_main and fl == 0 and (b == 0) and not spec.get("shopfront")) or (is_main and fl >= 1 and role == "house" and ((idx + b) % 5 == 0))
                    emit_window(scene, e, uc, wy0, ww_b, wh_b, frame_mat, framed=framed, sill=sill, shutter_mat=shutter_m)

    # Apartments: stairwell vertical glazing strip + balcony band on main face
    if role == "apartments" and bh["eave_y"] - bh["plinth_top"] > 6.0:
        e = edges[main_i]
        L = e["L"]
        if L >= 10.0:
            um = L * (0.5 + 0.08 * (idx % 2))
            ur = 0.28
            emit_face_quad(scene, e, um - 0.72, um + 0.72, ptop + 0.2, eave - 0.35, 0.06, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
            emit_face_quad(scene, e, um - ur, um + ur, ptop + 0.2, eave - 0.35, 0.075, frame_mat, uv=(0, 0, 1, 1))
            # lightweight horizontal balcony band only if kit balcony not active
            if not spec.get("balcony"):
                for fl in range(1, min(floors, 6)):
                    yb = ptop + fl * floor_h + 0.10
                    emit_face_quad(scene, e, L * 0.10, L * 0.90, yb, yb + 0.16, 0.55, "ConcreteLightDE", uv=(0, 0, 1, 1))
                    emit_face_quad(scene, e, L * 0.10, L * 0.90, yb + 0.16, yb + 1.02, 0.84, "plaster_grey_de", uv=(0, 0, 1, 1))
                    break

    # Doors (residential / public)
    if role not in ("commercial", "greenhouse"):
        if spec["named"] or (idx % 4 == 0 and floors >= 1):
            e = edges[sec_i]
            L = e["L"]
            if L >= 4.0:
                uc = L * (0.5 if spec["named"] else 0.28 + 0.44 * ((idx % 5) / 4.0))
                y0 = ptop + 0.06
                y1 = ptop + min(2.14, floor_h - 0.45)
                emit_face_quad(scene, e, uc - 0.55, uc + 0.55, y0, y1, 0.05, "plinth_dark_de", uv=(0, 0, 1, 1))
                emit_face_quad(scene, e, uc - 0.66, uc + 0.66, y1, y1 + 0.22, 0.09, frame_mat, uv=(0, 0, 1, 1))
                if spec["named"]:
                    emit_face_quad(scene, e, uc - 1.15, uc + 1.15, y1 + 0.55, y1 + 0.72, 1.05, frame_mat, uv=(0, 0, 1, 1))


def add_shopfront(scene, bh, spec, idx):
    sign = spec.get("sign") or {}
    edges = bh["edges"]
    n = len(edges)
    if n < 3:
        return
    ranks = sorted(range(n), key=lambda i: -edges[i]["L"])
    main_i = ranks[0]
    ptop = bh["plinth_top"]
    eave = bh["eave_y"]
    floors = int(spec["floors"])
    floor_h = float(spec["floor_h"])
    brand = spec.get("brand")
    if brand is None and sign:
        brand = tuple(sign.get("bg", (40, 46, 54)))
    fm = "DarkMetalFrameDE"

    # Sign blocks to dress: main face + secondary long face for big commercial halls
    faces_to_do = [main_i]
    if spec["role"] in ("commercial", "retail") and len(ranks) > 1:
        sec_i = ranks[1]
        if edges[sec_i]["L"] >= 12.0:
            faces_to_do.append(sec_i)

    for fi_rank, fi in enumerate(faces_to_do):
        e = edges[fi]
        L = e["L"]
        if L < 5.0:
            continue
        is_main = (fi_rank == 0)
        u0, u1 = L * 0.08, L * 0.92
        y0 = ptop + 0.14
        if spec.get("shop_band") and not spec.get("sign"):
            return
        if floors == 1 and bh["spec"]["roof"] == "flat":
            gh = min(3.15, max(2.35, floor_h - 1.55))
        else:
            gh = min(2.55, max(2.0, floor_h - 0.55))
        y1 = y0 + gh
        if y1 > eave - 0.5:
            y1 = max(y0 + 1.8, eave - 0.5)
        if not spec.get("shop_band"):
            emit_face_quad(scene, e, u0, u1, y0, y1, 0.055, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
            # frame strips
            emit_face_quad(scene, e, u0, u1, y0, y0 + 0.10, 0.075, fm, uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, u0, u1, y1, y1 + 0.12, 0.075, fm, uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, u0 - 0.10, u0, y0, y1, 0.075, fm, uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, u1, u1 + 0.10, y0, y1, 0.075, fm, uv=(0, 0, 1, 1))
            nm = max(1, min(7, int(round((u1 - u0) / 2.6))))
            for k in range(1, nm):
                um = u0 + (u1 - u0) * k / nm
                emit_face_quad(scene, e, um - 0.045, um + 0.045, y0, y1, 0.068, fm, uv=(0, 0, 1, 1))
        else:
            # simple band above loggia for fascia placement
            y1 = ptop + 2.86
            y0 = ptop + 2.50
        # Fascia band above glazing (taller for single-storey retail halls -> crisp brand read)
        fy0 = y1 + 0.14
        fh = 0.78 if (floors == 1 and bh["spec"]["roof"] == "flat") else 0.62
        fy1 = fy0 + fh
        if fy1 > eave - 0.08:
            fy1 = max(fy0 + 0.40, eave - 0.08)
            fy0 = fy1 - 0.56
        if brand is not None:
            kmat = "brand_" + hashlib.md5((str(sign.get("text", "x")) + str(brand)).encode("utf-8")).hexdigest()[:8]
            try:
                scene.mat_bank.register_solid_mat(kmat, (brand[0] / 255.0, brand[1] / 255.0, brand[2] / 255.0), 0.55, 0.05, 0.28)
            except Exception:
                kmat = fm
            emit_face_quad(scene, e, u0 - 0.06, u1 + 0.06, fy0, fy1, 0.095, kmat, uv=(0, 0, 1, 1))
        # Sign text board (bigger, crisper)
        if sign.get("text") and (is_main or spec["role"] in ("commercial", "retail")):
            try:
                skey = scene.mat_bank.make_shop_sign_tex(
                    sign["text"], bg_rgb=tuple(sign.get("bg", (30, 36, 44))), fg_rgb=tuple(sign.get("fg", (244, 242, 236))))
                sw = min(u1 - u0, max(3.6, len(sign["text"]) * 0.48 + 1.0))
                sw = min(sw, L * 0.80)
                sh = max(0.52, min(0.76, fh - 0.06))
                add_sign_face(scene, e, 0.5 * (u0 + u1), 0.5 * (fy0 + fy1), sw, sh, skey, d=0.13)
            except Exception as exc:
                print("  sign warn:", exc)
                pass
        if is_main and spec["named"] and floors <= 2:
            um = 0.5 * (u0 + u1)
            yaw_f = math.atan2(-e["uz"], e["ux"])
            ex = e["p0"][0] + e["ux"] * um + e["nx"] * 0.85
            ez = e["p0"][1] + e["uz"] * um + e["nz"] * 0.85
            if not tm_is_asphalt(scene.fsb, ex, ez) and is_clear_of_asphalt(scene, ex, ez, pad=1.0):
                add_oriented_bar(scene, ex, fy0 - 0.10, ez, yaw_f, min(3.6, L * 0.35), 1.45, 0.14, fm)

    # Parapet brand accent band on single-storey retail halls (reads crisp from distance)
    if brand is not None and floors == 1 and bh["spec"]["roof"] == "flat":
        try:
            bmat = "brand_" + hashlib.md5((str(sign.get("text", "x")) + str(brand)).encode("utf-8")).hexdigest()[:8]
            scene.mat_bank.register_solid_mat(bmat, (brand[0] / 255.0, brand[1] / 255.0, brand[2] / 255.0), 0.55, 0.05, 0.28)
            for e in edges:
                L = e["L"]
                if L < 6.0:
                    continue
                emit_face_quad(scene, e, 0.5, L - 0.5, eave - 0.58, eave - 0.06, 0.085, bmat, uv=(0, 0, 1, 1))
        except Exception:
            pass


def add_roof_clutter(scene, bh, spec, idx, rng):
    """Cycle 5: roof clutter for ALL pitched roofs incl. nonconvex ridge roofs:
    chimneys grounded on the actual roof plane, skylights, solar panels; flat roofs and
    fallback decks get HVAC/hatch/vent clutter."""
    cx, cz = bh["cx"], bh["cz"]
    eave = bh["eave_y"]
    roof = spec["roof"]
    fp = bh["fp"]
    area = abs(poly_signed_area(fp))
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    w = max(xs) - min(xs)
    d = max(zs) - min(zs)
    is_flat_fb = bool(bh.get("roof_is_flat", False)) and roof != "flat"
    ridge = bh.get("ridge")

    def inside(px, pz):
        return _point_in_poly(px, pz, fp)

    def spot(frac_x, frac_z, tries=10, small=False):
        for _ in range(tries):
            px = cx + rng.uniform(-w * frac_x, w * frac_x)
            pz = cz + rng.uniform(-d * frac_z, d * frac_z)
            if not inside(px, pz):
                continue
            if ridge is not None:
                if ridge.get("kind") == "apex":
                    dmin = min(-((px - mxx) * nnx + (pz - mzz) * nnz) for (mxx, mzz, nnx, nnz) in ridge["edges"])
                    if dmin < 0.45 or dmin > ridge["d0"] - 0.25:
                        continue
                    ry = ridge["y_r"] - (dmin / max(0.25, ridge["d0"])) * ridge["rh"]
                    if ry < eave + 0.25:
                        continue
                    return px, pz, ry
                if ridge.get("kind") == "tent":
                    # Cycle 9: place clutter on the main pitched band's slope (mid-slope only)
                    mb = ridge["bands"][0]
                    du_ = (px - mb["cx"]) * mb["ux"] + (pz - mb["cz"]) * mb["uz"]
                    dv_ = (px - mb["cx"]) * mb["vx"] + (pz - mb["cz"]) * mb["vz"]
                    rows_b = mb["rows"]
                    if du_ < rows_b[0][0] + 0.6 or du_ > rows_b[-1][0] - 0.6:
                        continue
                    for kk in range(len(rows_b) - 1):
                        d0_, l0_, h0_ = rows_b[kk]
                        d1_, l1_, h1_ = rows_b[kk + 1]
                        if d0_ <= du_ <= d1_:
                            f_ = (du_ - d0_) / max(1e-6, d1_ - d0_)
                            lo_ = l0_ + (l1_ - l0_) * f_
                            hi_ = h0_ + (h1_ - h0_) * f_
                            vc_ = 0.5 * (hi_ - lo_)
                            dv_rel = dv_ - vc_
                            frac_ = abs(dv_rel) / max(0.5, (hi_ - vc_) if dv_rel >= 0 else (vc_ + lo_))
                            if frac_ < 0.28 or frac_ > 0.72:
                                break
                            ry = mb["y_r"] - frac_ * mb["rh"]
                            if ry < eave + 0.25 or ry > mb["y_r"] - 0.10:
                                break
                            return px, pz, ry
                    continue
                rx = (px - ridge["cx"]) * ridge["vx"] + (pz - ridge["cz"]) * ridge["vz"]
                rr = abs(rx - ridge["vc"]) / max(0.5, 0.5 * ridge["width"])
                ry = ridge["y_r"] - min(1.0, rr) * ridge["rh"]
                if ry < eave + 0.25 or ry > ridge["y_r"] - 0.08:
                    continue
                return px, pz, ry
            return px, pz, eave + bh["roof_h"] * 0.5
        return None

    if roof in ("gable", "hip", "ridge_poly") and not bh.get("roof_is_flat", False) and spec["role"] not in ("greenhouse",):
        is_nc = (ridge is not None)
        if area < 2600:
            if spec["role"] in ("house", "apartments") and area >= 45.0:
                sp = spot(0.14, 0.14)
                if sp is not None:
                    px, pz, ry = sp
                    if is_nc:
                        base_y = ry - 0.35
                        top_y = max(ry + 0.72, eave + bh["roof_h"] + 0.55)
                    else:
                        base_y = eave + bh["roof_h"] * 0.25
                        top_y = eave + bh["roof_h"] + 0.62
                    add_world_box(scene, px - 0.31, base_y, pz - 0.31, px + 0.31, top_y, pz + 0.31,
                                  "brick_red_de" if idx % 2 == 0 else "plaster_grey_de", skip_bottom=False)
                    # chimney cap slab for a crisp top silhouette (odd idx leaner for headroom)
                    if idx % 2 == 0:
                        add_world_box(scene, px - 0.38, top_y, pz - 0.38, px + 0.38, top_y + 0.10, pz + 0.38,
                                      "ConcreteLightDE", skip_bottom=True)
            if (idx % (4 if is_nc else 5) == 0) and spec["role"] == "house" and area < 400:
                sp = spot(0.15, 0.10)
                if sp is not None:
                    sx, sz, ry = sp
                    sy = (ry - 0.14) if is_nc else (eave + bh["roof_h"] * 0.55)
                    add_world_box(scene, sx - 0.42, sy, sz - 0.55, sx + 0.42, sy + 0.20, sz + 0.55, "THA7WindowAtlasDE", skip_bottom=False)
            if spec.get("solar") and area < 420:
                sp = spot(0.10, 0.06)
                if sp is not None:
                    sx, sz, ry = sp
                    sy = (ry - 0.16) if is_nc else (eave + bh["roof_h"] * 0.52)
                    add_world_box(scene, sx - 1.4, sy, sz - 0.85, sx + 1.4, sy + 0.20, sz + 0.85, "SolarPanelDE", skip_bottom=False)
    elif roof == "flat" or is_flat_fb:
        deck_y = eave + 0.13
        if is_flat_fb and spec["role"] in ("house", "apartments") and area >= 45.0:
            # fallback deck on awkward concave outlines: roof hatch + vent box
            sp = spot(0.18, 0.18)
            if sp is not None:
                px, pz, _ry = sp
                add_world_box(scene, px - 0.55, deck_y, pz - 0.55, px + 0.55, deck_y + 0.62, pz + 0.55,
                              "plaster_grey_de", skip_bottom=False)
                add_world_box(scene, px - 0.68, deck_y + 0.62, pz - 0.68, px + 0.68, deck_y + 0.72, pz + 0.68,
                              "ConcreteLightDE", skip_bottom=True)
        if area >= 250.0 or spec["role"] in ("commercial", "school", "apartments", "public"):
            if spec["role"] == "commercial":
                # Cycle 9: per-retailer roof-plant engineering plans anchored on the hall's long
                # axis. Each chain gets a distinct, recognisable rooftop signature (AHU count &
                # rows, exhaust stacks, duct runs, skylights, solar bays, hatch cages and brand
                # accent stripes) instead of one generic layout.
                try:
                    ocx_, ocz_, oL_, oW_, oyaw_ = obb_of_poly(fp)
                except Exception:
                    ocx_, ocz_, oL_, oW_, oyaw_ = cx, cz, w, d, 0.0
                ca_o, sa_o = math.cos(oyaw_), math.sin(oyaw_)
                ux_, uz_ = (ca_o, sa_o) if abs(ca_o) >= abs(sa_o) else (-sa_o, ca_o)
                vx_, vz_ = (-uz_, ux_)
                row_cx = 0.5 * (min(xs) + max(xs))
                row_cz = 0.5 * (min(zs) + max(zs))
                ryaw = math.degrees(math.atan2(uz_, ux_))
                sgn_txt = str((spec.get("sign") or {}).get("text") or "").upper()
                if "LIDL" in sgn_txt:
                    rcfg = {"n_ahu": 4, "n_stk": 3, "ducts": 1, "sky": 2, "solar": 3, "hatch": True, "rail": True,
                            "acc": "LidlRedDE", "tworow": False, "ahu_scale": 1.0, "stk_scale": 1.0}
                elif "ALDI" in sgn_txt:
                    rcfg = {"n_ahu": 3, "n_stk": 4, "ducts": 1, "sky": 1, "solar": 2, "hatch": True, "rail": False,
                            "acc": "AldiBlueDE", "tworow": False, "ahu_scale": 1.0, "stk_scale": 0.95}
                elif "REWE" in sgn_txt:
                    rcfg = {"n_ahu": 4, "n_stk": 2, "ducts": 2, "sky": 2, "solar": 3, "hatch": True, "rail": False,
                            "acc": "ReweRedDE", "tworow": False, "ahu_scale": 0.95, "stk_scale": 1.0}
                elif "TEDOX" in sgn_txt:
                    rcfg = {"n_ahu": 5, "n_stk": 3, "ducts": 2, "sky": 2, "solar": 2, "hatch": True, "rail": True,
                            "acc": "TedoxRedDE", "tworow": True, "ahu_scale": 0.95, "stk_scale": 0.92}
                elif "BECKER" in sgn_txt:
                    rcfg = {"n_ahu": 3, "n_stk": 5, "ducts": 1, "sky": 0, "solar": 1, "hatch": True, "rail": True,
                            "acc": "RetailOrangeDE", "tworow": False, "ahu_scale": 1.22, "stk_scale": 1.12,
                            "heavy_vents": True, "skystrip": False}
                elif "ROSSMANN" in sgn_txt:
                    rcfg = {"n_ahu": 2, "n_stk": 2, "ducts": 1, "sky": 1, "solar": 1, "hatch": False, "rail": False,
                            "acc": "RetailRedDE", "tworow": False, "ahu_scale": 0.88, "stk_scale": 0.88, "short": True}
                else:
                    rcfg = None
                if rcfg is not None:
                    # Cycle 10: per-chain engineering defaults (walkway zebra pads, ballast gravel
                    # pads, duct elbows + heavy industrial vents on BECKER vs glass skylight strips)
                    rcfg.setdefault("walkway", True)
                    rcfg.setdefault("ballast", True)
                    rcfg.setdefault("elbows", 2)
                    rcfg.setdefault("heavy_vents", False)
                    rcfg.setdefault("skystrip", True)
                    halfL = max(1.6, oL_ * 0.34)
                    latd = max(1.25, min(oL_, oW_) * 0.21)
                    acc_m = rcfg["acc"]
                    rng_w = random.Random(int(abs(cx * 13 + cz * 7)) + idx * 3)

                    def rp(uu, vv):
                        return (row_cx + ux_ * uu + vx_ * vv, row_cz + uz_ * uu + vz_ * vv)

                    def rp_ok(uu, vv, m=1.0):
                        x_, z_ = rp(uu, vv)
                        if not inside(x_, z_):
                            return False
                        for (a_, b_) in ((m, 0.0), (-m, 0.0), (0.0, m), (0.0, -m)):
                            if not inside(x_ + a_ * ux_ + b_ * vx_, z_ + a_ * uz_ + b_ * vz_):
                                return False
                        return True

                    def ahu_box(uu, vv, sc=1.0, yaw_add=0.0):
                        if not rp_ok(uu, vv, 1.15 * sc):
                            return False
                        hx, hz = rp(uu, vv)
                        hw_u, hw_v = 1.02 * sc, 0.60 * sc
                        _box_oriented(scene, hx, hz, ryaw + yaw_add, -hw_u, hw_u, -hw_v, hw_v,
                                      deck_y, deck_y + 0.92 * sc, "GalvSteelDE", skip_bottom=False)
                        _box_oriented(scene, hx, hz, ryaw + yaw_add, -hw_u * 0.92, hw_u * 0.92, -hw_v - 0.045, -hw_v + 0.02,
                                      deck_y + 0.20 * sc, deck_y + 0.74 * sc, "NVV_DarkTrimDE", skip_bottom=False)
                        # brand accent stripe along the top lip of the AHU
                        _box_oriented(scene, hx, hz, ryaw + yaw_add, -hw_u * 0.98, hw_u * 0.98, -hw_v - 0.02, hw_v + 0.02,
                                      deck_y + 0.82 * sc, deck_y + 0.90 * sc, acc_m, skip_bottom=False, skip_top=True)
                        # top fan shroud ring
                        add_world_cyl(scene, hx, hz, deck_y + 0.92 * sc, deck_y + 1.02 * sc, 0.37 * sc, "plinth_dark_de", segs=8, cap_top=True)
                        return True

                    def stack_cyl(uu, vv, sc=1.0):
                        if not rp_ok(uu, vv, 0.55 * sc):
                            return False
                        hx, hz = rp(uu, vv)
                        add_world_cyl(scene, hx, hz, deck_y, deck_y + 1.22 * sc, 0.32 * sc, "GalvSteelDE", segs=8, cap_top=True)
                        add_world_cyl(scene, hx, hz, deck_y + 0.28 * sc, deck_y + 0.40 * sc, 0.38 * sc, acc_m, segs=8, cap_top=False)
                        add_world_cyl(scene, hx, hz, deck_y + 1.22 * sc, deck_y + 1.32 * sc, 0.42 * sc, "plinth_dark_de", segs=8, cap_top=True)
                        return True

                    n_ahu, n_stk = rcfg["n_ahu"], rcfg["n_stk"]
                    asc = rcfg["ahu_scale"]
                    ssc = rcfg["stk_scale"]
                    lat = (0.18 if (idx % 2 == 0) else -0.18) * min(oL_, oW_)
                    # AHU row(s) along the long axis
                    if rcfg["tworow"]:
                        n_r1 = (n_ahu + 1) // 2
                        n_r2 = n_ahu - n_r1
                        for rr_k, (cnt_, lat_off) in enumerate(((n_r1, lat), (n_r2, lat - 2.2 * asc))):
                            if cnt_ <= 0:
                                continue
                            sp_ = min(2.0 * halfL, cnt_ * 2.35 * asc)
                            for k in range(cnt_):
                                uu = (-sp_ * 0.5 + 0.3) + (sp_ - 0.6) * (k + 0.5) / cnt_
                                ahu_box(uu, lat_off, sc=asc)
                    else:
                        sp_ = min(2.0 * halfL, n_ahu * 2.45 * asc)
                        for k in range(n_ahu):
                            uu = (-sp_ * 0.5 + 0.3) + (sp_ - 0.6) * (k + 0.5) / n_ahu
                            ahu_box(uu, lat, sc=asc)
                    # exhaust stack row on the opposite roof bay
                    sp_s = min(2.0 * halfL, n_stk * 2.1)
                    for k in range(n_stk):
                        uu = (-sp_s * 0.5 + 0.4) + (sp_s - 0.8) * (k + 0.5) / n_stk
                        stack_cyl(uu, -lat * 0.95, sc=ssc)
                    # duct runs linking AHUs and stacks
                    if rcfg["ducts"] >= 1:
                        d_len = max(2.4, min((1.7 if rcfg.get("short") else 2.35) * halfL, n_ahu * 2.2 * asc))
                        off_v = lat + (1.05 * asc if lat >= 0 else -1.05 * asc)
                        dcx, dcz = rp(0.0, off_v)
                        _box_oriented(scene, dcx, dcz, ryaw, -d_len * 0.5, d_len * 0.5, -0.20, 0.20,
                                      deck_y, deck_y + 0.34, "GalvSteelDE", skip_bottom=False)
                        _box_oriented(scene, dcx, dcz, ryaw, -d_len * 0.5, d_len * 0.5, -0.13, 0.13,
                                      deck_y + 0.34, deck_y + 0.40, acc_m, skip_bottom=False, skip_top=True)
                        for k in range(0, n_ahu, 2):
                            uu = -d_len * 0.35 + d_len * 0.70 * (k + 0.5) / max(1, n_ahu)
                            xc_, zc_ = rp(uu, lat * 0.52)
                            _box_oriented(scene, xc_, zc_, ryaw + 90.0, -0.9, 0.9, -0.16, 0.16,
                                          deck_y + 0.06, deck_y + 0.34, "GalvSteelDE", skip_bottom=False)
                    if rcfg["ducts"] >= 2:
                        off_v2 = -lat * 0.97 + (0.95 * ssc if -lat * 0.95 >= 0 else -0.95 * ssc)
                        d2_len = max(2.0, min(halfL * 1.45, n_stk * 1.8))
                        dcx2, dcz2 = rp(0.2, off_v2)
                        _box_oriented(scene, dcx2, dcz2, ryaw, -d2_len * 0.5, d2_len * 0.5, -0.17, 0.17,
                                      deck_y + 0.10, deck_y + 0.42, "GalvSteelDE", skip_bottom=False)
                    # Cycle 10: duct elbows connecting the supply main to the plant row ends
                    if rcfg["ducts"] >= 1 and rcfg["elbows"] > 0:
                        d_off_v = lat + (1.05 * asc if lat >= 0 else -1.05 * asc)
                        e_len = max(1.8, min((1.7 if rcfg.get("short") else 2.35) * halfL, n_ahu * 2.2 * asc))
                        for sgn_e in (-1.0, 1.0):
                            eu_, ev_ = sgn_e * (e_len * 0.5 - 0.25), d_off_v * 0.58
                            if not rp_ok(eu_, ev_, 0.35):
                                continue
                            ex_, ez_ = rp(eu_, ev_)
                            # short transverse elbow box + dark flange collar
                            _box_oriented(scene, ex_, ez_, ryaw + 90.0, -abs(d_off_v - lat) * 0.5, abs(d_off_v - lat) * 0.5,
                                          -0.19, 0.19, deck_y, deck_y + 0.34, "GalvSteelDE", skip_bottom=False)
                            _box_oriented(scene, ex_, ez_, ryaw + 90.0, -0.06, 0.06, -0.24, 0.24,
                                          deck_y, deck_y + 0.39, acc_m, skip_bottom=False, skip_top=True)
                    # Cycle 10: pitched roof skylights (glass strips on LIDL/ALDI/REWE/TEDOX/ROSSMANN)
                    # or heavy industrial mushroom vents / exhaust cowls on BECKER SONDERPOSTEN
                    if rcfg["heavy_vents"]:
                        n_v = max(2, rcfg["sky"] + 2)
                        spv_ = min(2.0 * halfL, n_v * 2.25)
                        for sk in range(n_v):
                            uu = (-spv_ * 0.5 + 0.6) + (spv_ - 1.2) * (sk + 0.5) / n_v
                            vv = lat * 0.06 + (0.85 if sk % 2 == 0 else -0.85)
                            if not rp_ok(uu, vv, 0.55):
                                continue
                            sx_, sz_ = rp(uu, vv)
                            # Cycle 11: heavy industrial vent with outer cowl ring, louvre collar,
                            # mushroom cap, top stub + accent band
                            add_world_cyl(scene, sx_, sz_, deck_y, deck_y + 0.46, 0.30, "GalvSteelDE", segs=8, cap_top=True)
                            add_world_cyl(scene, sx_, sz_, deck_y + 0.06, deck_y + 0.14, 0.42, "NVV_DarkTrimDE", segs=8, cap_top=False)
                            add_world_cyl(scene, sx_, sz_, deck_y + 0.46, deck_y + 0.68, 0.46, "NVV_DarkTrimDE", segs=8, cap_top=True)
                            add_world_cyl(scene, sx_, sz_, deck_y + 0.60, deck_y + 0.68, 0.53, "GalvSteelDE", segs=8, cap_top=True)
                            add_world_cyl(scene, sx_, sz_, deck_y + 0.68, deck_y + 0.76, 0.24, "GalvSteelDE", segs=8, cap_top=True)
                            _box_oriented(scene, sx_, sz_, ryaw, -0.10, 0.10, -0.10, 0.10,
                                          deck_y + 0.76, deck_y + 0.88, acc_m, skip_bottom=True)
                            # cowl support struts (cross brace on the mushroom cap)
                            for (aa_, bb_) in ((-0.47, 0.0), (0.47, 0.0), (0.0, -0.47), (0.0, 0.47)):
                                p_s_ = (sx_ + aa_ * ux_ + bb_ * vx_, sz_ + aa_ * uz_ + bb_ * vz_)
                                add_wire_segment(scene, p_s_[0], deck_y + 0.58, p_s_[1], p_s_[0] * 0.5 + sx_ * 0.5,
                                                 deck_y + 0.18, p_s_[1] * 0.5 + sz_ * 0.5, "GalvSteelDE", thick=0.022)
                    for sk in range(rcfg["sky"]):
                        uu = (sk - (rcfg["sky"] - 1) * 0.5) * min(3.6, halfL * 0.9)
                        vv = lat * 0.06
                        if not rp_ok(uu, vv, 0.85):
                            continue
                        sx_, sz_ = rp(uu, vv)
                        if rcfg["skystrip"]:
                            # long twin-bay ridge skylight strip: dark curb + trim frame + glazing
                            _box_oriented(scene, sx_, sz_, ryaw, -1.06, 1.06, -0.58, 0.58,
                                          deck_y, deck_y + 0.22, "NVV_DarkTrimDE", skip_bottom=False)
                            _box_oriented(scene, sx_, sz_, ryaw, -0.98, 0.98, -0.50, 0.50,
                                          deck_y + 0.22, deck_y + 0.33, "DormerTrimDE", skip_bottom=False)
                            _box_oriented(scene, sx_, sz_, ryaw, -0.88, -0.03, -0.40, 0.40,
                                          deck_y + 0.33, deck_y + 0.38, "THA7WindowAtlasDE", skip_bottom=False)
                            _box_oriented(scene, sx_, sz_, ryaw, 0.03, 0.88, -0.40, 0.40,
                                          deck_y + 0.33, deck_y + 0.38, "THA7WindowAtlasDE", skip_bottom=False)
                        else:
                            _box_oriented(scene, sx_, sz_, ryaw, -0.78, 0.78, -0.56, 0.56,
                                          deck_y, deck_y + 0.30, "DormerTrimDE", skip_bottom=False)
                            _box_oriented(scene, sx_, sz_, ryaw, -0.70, 0.70, -0.49, 0.49,
                                          deck_y + 0.30, deck_y + 0.36, "THA7WindowAtlasDE", skip_bottom=False)
                    # roof access hatch + railing cage on the quieter end bay
                    if rcfg["hatch"] and area >= 380.0:
                        hu_ = -halfL * 0.98
                        hv_ = -lat * 0.98
                        if rp_ok(hu_, hv_, 0.85):
                            hx_, hz_ = rp(hu_, hv_)
                            _box_oriented(scene, hx_, hz_, ryaw, -0.58, 0.58, -0.54, 0.54,
                                          deck_y, deck_y + 0.72, "plaster_grey_de", skip_bottom=False)
                            _box_oriented(scene, hx_, hz_, ryaw, -0.72, 0.72, -0.68, 0.68,
                                          deck_y + 0.72, deck_y + 0.84, "ConcreteLightDE", skip_bottom=True)
                            for rx_ in (-0.70, 0.70):
                                for rz_ in (-0.70, 0.70):
                                    c3_ = (hx_ + rx_ * ux_ + rz_ * vx_, hz_ + rx_ * uz_ + rz_ * vz_)
                                    add_world_cyl(scene, c3_[0], c3_[1], deck_y, deck_y + 1.40, 0.025, acc_m, segs=5, cap_top=True)
                            for (a_l, b_l) in ((-0.72, 0.0), (0.72, 0.0), (0.0, -0.72), (0.0, 0.72)):
                                pa_ = (hx_ + a_l * ux_ + b_l * vx_, hz_ + a_l * uz_ + b_l * vz_)
                                pb_ = (hx_ - a_l * ux_ - b_l * vx_, hz_ - a_l * uz_ - b_l * vz_)
                                add_wire_segment(scene, pa_[0], deck_y + 1.36, pa_[1], pb_[0], deck_y + 1.36, pb_[1], "GalvSteelDE", thick=0.024)
                    # solar panel rows aligned with the hall axis on the free bay(s)
                    for q in range(rcfg["solar"]):
                        su_ = (q - (rcfg["solar"] - 1) * 0.5) * min(2.55, halfL * 0.72)
                        sv_ = lat * 1.65
                        if not rp_ok(su_, sv_, 0.75):
                            continue
                        sx_, sz_ = rp(su_, sv_)
                        _box_oriented(scene, sx_, sz_, ryaw, -1.42, 1.42, -0.62, 0.62,
                                      deck_y + 0.04, deck_y + 0.20, "SolarPanelDE", skip_bottom=False)
                        _box_oriented(scene, sx_, sz_, ryaw, -1.35, 1.35, -0.04, 0.04,
                                      deck_y + 0.20, deck_y + 0.27, acc_m, skip_bottom=False, skip_top=True)
                    # Cycle 10: gravel ballast pads under the plant rows + paved service
                    # walkway strips between the rows, plus edge ballast trays on the parapet
                    if rcfg["ballast"]:
                        # ballast pad under AHU row and stack row (low profile, slightly proud)
                        b_len = min(halfL * 1.95, max(2.6, n_ahu * 2.45 * asc + 1.6))
                        for (bv_, b_w, bl_) in ((lat, 1.15 * asc, b_len), (-lat * 0.95, 0.95 * ssc, min(halfL * 1.9, n_stk * 2.1 + 1.4))):
                            bu0, bu1 = -bl_ * 0.5, bl_ * 0.5
                            if rp_ok(bu0 + 0.5, bv_, 0.4) and rp_ok(bu1 - 0.5, bv_, 0.4):
                                bx_, bz_ = rp(0.0, bv_)
                                _box_oriented(scene, bx_, bz_, ryaw, bu0, bu1, -b_w, b_w,
                                              deck_y, deck_y + 0.055, "RoofBallastDE", skip_bottom=False)
                        # perimeter ballast strips near the roof edges (wind-uplift ballast gutter)
                        for sgn_v in (-1.0, 1.0):
                            ev_ = sgn_v * max(1.0, min(oL_, oW_) * 0.43)
                            for sgn_u in (-1.0, 1.0):
                                for frac_e in (0.20, 0.52, 0.84):
                                    bu_ = sgn_u * oL_ * frac_e
                                    if not rp_ok(bu_, ev_, 0.50):
                                        continue
                                    sx_, sz_ = rp(bu_, ev_)
                                    _box_oriented(scene, sx_, sz_, ryaw, -0.85, 0.85, -0.34, 0.34,
                                                  deck_y, deck_y + 0.075, "RoofPaverDE", skip_bottom=False)
                                    _box_oriented(scene, sx_, sz_, ryaw, -0.78, 0.78, -0.27, 0.27,
                                                  deck_y + 0.075, deck_y + 0.115, "RoofBallastDE", skip_bottom=False)
                    if rcfg["walkway"]:
                        # paved service walkway strip between AHU row and stack row (twin pads)
                        wv_ = lat * 0.04
                        w_len = min(halfL * 1.85, max(2.4, n_ahu * 1.45))
                        for w_sgn in (-1.0, 1.0):
                            wx_, wz_ = rp(w_sgn * w_len * 0.26, wv_)
                            _box_oriented(scene, wx_, wz_, ryaw, -w_len * 0.22, w_len * 0.22, -0.42, 0.42,
                                          deck_y, deck_y + 0.085, "RoofPaverDE", skip_bottom=False)
                            _box_oriented(scene, wx_, wz_, ryaw, -w_len * 0.22, w_len * 0.22, -0.045, 0.045,
                                          deck_y + 0.085, deck_y + 0.10, "ConcreteLightDE", skip_bottom=False)
                    # low parapet safety rail along the plant side
                    if rcfg["rail"] and area >= 560.0:
                        rail_off = 0.42 * min(oW_, oL_)
                        p_a = rp(-oL_ * 0.28, lat + rail_off * (1.0 if lat >= 0 else -1.0))
                        p_b = rp(oL_ * 0.28, lat + rail_off * (1.0 if lat >= 0 else -1.0))
                        if inside(p_a[0], p_a[1]) and inside(p_b[0], p_b[1]):
                            add_wire_segment(scene, p_a[0], deck_y + 0.62, p_a[1], p_b[0], deck_y + 0.62, p_b[1], "GalvSteelDE", thick=0.030)
                            for t_r in (0.0, 0.34, 0.68, 1.0):
                                px_ = p_a[0] + (p_b[0] - p_a[0]) * t_r
                                pz_ = p_a[1] + (p_b[1] - p_a[1]) * t_r
                                add_world_cyl(scene, px_, pz_, deck_y, deck_y + 0.64, 0.026, "GalvSteelDE", segs=5, cap_top=True)
                else:
                    # generic unnamed commercial / industrial hall: planned row layout
                    rng_w = random.Random(int(abs(cx * 13 + cz * 7)) + idx * 3)
                    lat = (0.16 if (idx % 2 == 0) else -0.16) * min(oL_, oW_) * 0.5
                    n_units = max(2, min(4, int(area / 380.0) + 1))
                    span_u = max(2.2, min(oL_ * 0.56, n_units * 2.55))
                    base_u = -span_u * 0.5 + 0.2
                    for k in range(n_units):
                        uu = base_u + span_u * (k + 0.5) / n_units
                        hx = row_cx + ux_ * uu + vx_ * lat
                        hz = row_cz + uz_ * uu + vz_ * lat
                        if not inside(hx, hz):
                            continue
                        if k % 2 == 1:
                            add_world_cyl(scene, hx, hz, deck_y, deck_y + 1.22, 0.34, "GalvSteelDE", segs=8, cap_top=True)
                            add_world_cyl(scene, hx, hz, deck_y + 0.30, deck_y + 0.42, 0.40, "NVV_DarkTrimDE", segs=8, cap_top=False)
                            add_world_cyl(scene, hx, hz, deck_y + 1.22, deck_y + 1.32, 0.44, "plinth_dark_de", segs=8, cap_top=True)
                        else:
                            _box_oriented(scene, hx, hz, ryaw, -1.05, 1.05, -0.62, 0.62,
                                          deck_y, deck_y + 0.92, "GalvSteelDE", skip_bottom=False)
                            _box_oriented(scene, hx, hz, ryaw, -0.95, 0.95, -0.66, -0.60,
                                          deck_y + 0.20, deck_y + 0.74, "NVV_DarkTrimDE", skip_bottom=False)
                            add_world_cyl(scene, hx, hz, deck_y + 0.92, deck_y + 1.02, 0.38, "plinth_dark_de", segs=8, cap_top=True)
                    # Cycle 11: gravel ballast pad under the plant row + perimeter ballast/paver
                    # trays + duct elbow collars on unnamed industrial halls
                    b_len_u = min(oL_ * 0.60, max(3.0, n_units * 2.45))
                    bx_u, bz_u = row_cx, row_cz
                    _box_oriented(scene, bx_u + vx_ * lat, bz_u + vz_ * lat, ryaw, -b_len_u * 0.5, b_len_u * 0.5,
                                  -0.95, 0.95, deck_y, deck_y + 0.055, "RoofBallastDE", skip_bottom=False)
                    for sgv in (-1.0, 1.0):
                        ev_ = sgv * max(1.0, min(oL_, oW_) * 0.41)
                        for sgu in (-1.0, 1.0):
                            for frac_e in (0.26, 0.74):
                                bu_ = sgu * oL_ * frac_e
                                xx_e = row_cx + ux_ * bu_ + vx_ * ev_
                                zz_e = row_cz + uz_ * bu_ + vz_ * ev_
                                if not inside(xx_e, zz_e):
                                    continue
                                _box_oriented(scene, xx_e, zz_e, ryaw, -0.82, 0.82, -0.32, 0.32,
                                              deck_y, deck_y + 0.075, "RoofPaverDE", skip_bottom=False)
                                _box_oriented(scene, xx_e, zz_e, ryaw, -0.74, 0.74, -0.25, 0.25,
                                              deck_y + 0.075, deck_y + 0.115, "RoofBallastDE", skip_bottom=False)
                    duct_len = max(2.6, min(oL_ * 0.44, n_units * 2.55 - 1.6))
                    dcx = row_cx + vx_ * (lat + 1.15 * (1 if lat >= 0 else -1))
                    dcz = row_cz + vz_ * (lat + 1.15 * (1 if lat >= 0 else -1))
                    _box_oriented(scene, dcx, dcz, ryaw, -duct_len * 0.5, duct_len * 0.5, -0.20, 0.20,
                                  deck_y, deck_y + 0.34, "GalvSteelDE", skip_bottom=False)
                    for k in range(0, n_units, 2):
                        uu = base_u + span_u * (k + 0.5) / n_units
                        xc_ = row_cx + ux_ * uu + vx_ * lat * 0.45
                        zc_ = row_cz + uz_ * uu + vz_ * lat * 0.45
                        if inside(xc_, zc_):
                            _box_oriented(scene, xc_, zc_, ryaw + 90.0, -0.95, 0.95, -0.16, 0.16,
                                          deck_y + 0.06, deck_y + 0.34, "GalvSteelDE", skip_bottom=False)
                    # duct end elbow collars (two transverse stubs with dark flanges)
                    for sgn_e in (-1.0, 1.0):
                        eu_ = sgn_e * (duct_len * 0.5 - 0.20)
                        ex2 = row_cx + ux_ * eu_ + vx_ * (lat + 1.15 * (1 if lat >= 0 else -1))
                        ez2 = row_cz + uz_ * eu_ + vz_ * (lat + 1.15 * (1 if lat >= 0 else -1))
                        if inside(ex2, ez2):
                            _box_oriented(scene, ex2, ez2, ryaw + 90.0, -0.52, 0.52, -0.19, 0.19,
                                          deck_y, deck_y + 0.34, "GalvSteelDE", skip_bottom=False)
                            _box_oriented(scene, ex2, ez2, ryaw + 90.0, -0.055, 0.055, -0.24, 0.24,
                                          deck_y, deck_y + 0.39, "NVV_DarkTrimDE", skip_bottom=False, skip_top=True)
                    if area >= 500.0:
                        hx_ = row_cx - vx_ * lat * 1.8 - ux_ * oL_ * 0.24
                        hz_ = row_cz - vz_ * lat * 1.8 - uz_ * oL_ * 0.24
                        _box_oriented(scene, hx_, hz_, ryaw, -0.62, 0.62, -0.58, 0.58,
                                      deck_y, deck_y + 0.72, "plaster_grey_de", skip_bottom=False)
                        _box_oriented(scene, hx_, hz_, ryaw, -0.76, 0.76, -0.72, 0.72,
                                      deck_y + 0.72, deck_y + 0.84, "ConcreteLightDE", skip_bottom=True)
                    if area >= 760.0:
                        for q in range(3):
                            su_ = (q - 1) * 2.75
                            sx_ = row_cx + ux_ * (su_ - oL_ * 0.14) + vx_ * (lat * -1.7)
                            sz_ = row_cz + uz_ * (su_ - oL_ * 0.14) + vz_ * (lat * -1.7)
                            _box_oriented(scene, sx_, sz_, ryaw, -1.55, 1.55, -0.64, 0.64,
                                          deck_y + 0.04, deck_y + 0.20, "SolarPanelDE", skip_bottom=False)
                            _box_oriented(scene, sx_, sz_, ryaw, -1.48, 1.48, -0.04, 0.04,
                                          deck_y + 0.20, deck_y + 0.27, "NVV_DarkTrimDE", skip_bottom=False)
                n_units = 0
            else:
                n_units = 1 if area >= 320.0 else 0
            for k in range(n_units):
                hx = cx + rng.uniform(-w * 0.27, w * 0.27)
                hz = cz + rng.uniform(-d * 0.25, d * 0.25)
                ww = rng.uniform(1.0, 1.9)
                dd = rng.uniform(0.8, 1.4)
                hh = rng.uniform(0.55, 1.05)
                add_world_box(scene, hx - ww * 0.5, deck_y, hz - dd * 0.5, hx + ww * 0.5, deck_y + hh, hz + dd * 0.5,
                              "GalvSteelDE", skip_bottom=False)
                add_world_box(scene, hx - ww * 0.5 + 0.06, deck_y + hh * 0.25, hz - dd * 0.5 - 0.025,
                              hx + ww * 0.5 - 0.06, deck_y + hh * 0.78, hz - dd * 0.5 + 0.03, "NVV_DarkTrimDE", skip_bottom=False)
            if spec["role"] == "school" and area >= 600.0:
                px = cx + rng.uniform(-w * 0.18, w * 0.18)
                pz = cz + rng.uniform(-d * 0.18, d * 0.18)
                add_world_box(scene, px - 1.5, deck_y, pz - 1.2, px + 1.5, deck_y + 2.1, pz + 1.2,
                              spec["wall"], skip_bottom=False)
            if spec["role"] == "apartments" and spec.get("solar") and area >= 280.0:
                sx = cx + rng.uniform(-w * 0.12, w * 0.12)
                sz = cz + rng.uniform(-d * 0.12, d * 0.12)
                add_world_box(scene, sx - 2.0, deck_y, sz - 1.1, sx + 2.0, deck_y + 0.18, sz + 1.1, "SolarPanelDE", skip_bottom=False)


# ---------------------------------------------------------------------------
# Bespoke landmarks
# ---------------------------------------------------------------------------
def _uv_helpers(ox, oz, yaw_deg):
    a = math.radians(yaw_deg)
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux

    def to_w(uc, vc, y):
        return (ox + uc * ux + vc * vx, y, oz + uc * uz + vc * vz)

    def rect_uv(u0, u1, v0, v1):
        return [to_w(u0, v0, 0)[0:2], to_w(u1, v0, 0)[0:2], to_w(u1, v1, 0)[0:2], to_w(u0, v1, 0)[0:2]]

    return to_w, rect_uv, (ux, uz, vx, vz)


def _rect_poly_local(cx, cz, L, W, yaw_rad):
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    out = []
    for sx, sz in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
        lx, lz = sx * L, sz * W
        out.append((cx + lx * ca + lz * sa, cz - lx * sa + lz * ca))
    return ensure_ccw(out)


def _add_tower(scene, wx, wz, base_y, hw, shaft_h, shaft_mat, cap_mat, cap_h, cap_kind="saddle", yaw=0.0,
               belfry_mat=None, cross=True, taper=0.86, band_mat=None):
    """Bespoke grounded bell tower shaft + belfry openings + cap + finial cross."""
    # Shaft as tapered frustum (4 quads)
    ca, sa = math.cos(yaw), math.sin(yaw)
    vx, vz = -sa, ca
    y_bot = base_y - 1.2
    y_mid = base_y + shaft_h * 0.78
    y_top = base_y + shaft_h
    hw_t = hw * taper

    def corner(sx, sz, hw_, y):
        lx, lz = sx * hw_, sz * hw_
        return (wx + lx * ca + lz * vx, y, wz + lx * sa + lz * vz)

    corners_b = [corner(-1, -1, hw, y_bot), corner(1, -1, hw, y_bot), corner(1, 1, hw, y_bot), corner(-1, 1, hw, y_bot)]
    corners_m = [corner(-1, -1, hw, y_mid), corner(1, -1, hw, y_mid), corner(1, 1, hw, y_mid), corner(-1, 1, hw, y_mid)]
    corners_t = [corner(-1, -1, hw_t, y_top), corner(1, -1, hw_t, y_top), corner(1, 1, hw_t, y_top), corner(-1, 1, hw_t, y_top)]
    normals = [(-sa, 0.0, ca), (ca, 0.0, sa), (sa, 0.0, -ca), (-ca, 0.0, -sa)]
    # NOTE: corner ordering CCW xz; build faces edge by edge using make_edges-like normals
    ring = corners_b
    for i in range(4):
        j = (i + 1) % 4
        a_ = ring[i]
        b_ = ring[j]
        # compute outward normal in xz from CCW ordering
        dx, dz = b_[0] - a_[0], b_[2] - a_[2]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        # lower shaft
        pts = [a_, b_, (corners_m[j][0], y_mid, corners_m[j][2]), (corners_m[i][0], y_mid, corners_m[i][2])]
        _emit_quad(scene, pts, shaft_mat, uvs=[(0, 0), (2 * hw / 2.0, 0), (2 * hw * 0.75 / 2.0, (y_mid - y_bot) / 2.0), (0, (y_mid - y_bot) / 2.0)], out_n=(nx, 0, nz))
        if band_mat:
            yb0 = y_mid - 0.14
            yb1 = y_mid + 0.14
            # slightly proud band
            pts_b = [
                (a_[0] + nx * 0.07, yb0, a_[2] + nz * 0.07), (b_[0] + nx * 0.07, yb0, b_[2] + nz * 0.07),
                (b_[0] + nx * 0.07, yb1, b_[2] + nz * 0.07), (a_[0] + nx * 0.07, yb1, a_[2] + nz * 0.07),
            ]
            _emit_quad(scene, pts_b, band_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(nx, 0, nz))
        # upper tapered shaft
        pts2 = [(corners_m[i][0], y_mid, corners_m[i][2]), (corners_m[j][0], y_mid, corners_m[j][2]),
                corners_t[j], corners_t[i]]
        _emit_quad(scene, pts2, shaft_mat, uvs=[(0, 0), (1.5, 0), (1.5, 1.6), (0, 1.6)], out_n=(nx, 0, nz))
        # belfry opening (3 dark vertical louvre slits near top)
        if belfry_mat:
            yb_hi = y_top - 0.25
            yb_lo = y_top - min(2.6, shaft_h * 0.22)
            if yb_hi - yb_lo > 0.8:
                for fk in (-0.42, 0.0, 0.42):
                    cxm = 0.5 * (corners_t[i][0] + corners_t[j][0]) + nx * 0.05
                    czm = 0.5 * (corners_t[i][2] + corners_t[j][2]) + nz * 0.05
                    tx, tz = dx / L, dz / L
                    p_a = (cxm + tx * fk * hw_t - tx * 0.16, yb_lo, czm + tz * fk * hw_t - tz * 0.16)
                    p_b = (cxm + tx * fk * hw_t + tx * 0.16, yb_lo, czm + tz * fk * hw_t + tz * 0.16)
                    pts_o = [p_a, p_b, (p_b[0], yb_hi, p_b[2]), (p_a[0], yb_hi, p_a[2])]
                    _emit_quad(scene, pts_o, belfry_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(nx, 0, nz))
        # recessed belfry stage behind louvers: slightly darker material strip
    # Cap
    if cap_kind == "saddle":
        # ridge along u (yaw) axis of tower
        ux_, uz_ = ca, sa
        r0 = (wx - ux_ * (hw_t * 1.12), base_y + shaft_h + cap_h, wz - uz_ * (hw_t * 1.12))
        r1 = (wx + ux_ * (hw_t * 1.12), base_y + shaft_h + cap_h, wz + uz_ * (hw_t * 1.12))
        p0 = corners_t[0]
        p1 = corners_t[1]
        p2 = corners_t[2]
        p3 = corners_t[3]
        # slopes: which two edges are parallel to ridge (u axis)? corners order: (-,-),(+,-),(+,+),(-,+)
        # edge0 from (-,-) to (+,-) is along local x (u axis) -> side face; edge1 along local z (v) -> gable end
        for pts, on in (
            ([p0, p1, r1, r0], (-sa * 0.45, 1.0, ca * 0.45)),
            ([p2, p3, r0, r1], (sa * 0.45, 1.0, -ca * 0.45)),
        ):
            _emit_quad(scene, pts, cap_mat, uvs=[(0, 0), (1.5, 0), (1.5, 1.2), (0, 1.2)], out_n=on)
        for gi, rp in ((1, r1), (3, r0)):
            a_ = corners_t[gi]
            b_ = corners_t[(gi + 1) % 4]
            _emit_tri(scene, [a_, b_, rp], shaft_mat, uvs=[(0, 0), (1, 0), (0.5, 0.8)],
                      out_n=((b_[2] - a_[2]) * 0 + (0 if gi == 1 else 0), 0, 0) if False else ((1.0 if gi == 1 else -1.0) * ca, 0, (1.0 if gi == 1 else -1.0) * sa))
        apex_y = base_y + shaft_h + cap_h
    else:
        # pyramidal spire
        apex = (wx, base_y + shaft_h + cap_h, wz)
        for i in range(4):
            j = (i + 1) % 4
            a_ = corners_t[i]
            b_ = corners_t[j]
            dx, dz = b_[0] - a_[0], b_[2] - a_[2]
            L = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / L, dx / L
            _emit_tri(scene, [a_, b_, apex], cap_mat, uvs=[(0, 0), (1.5, 0), (0.75, 1.5)], out_n=(nx * 0.4, 1.0, nz * 0.4))
        apex_y = base_y + shaft_h + cap_h
    if cross:
        add_world_box(scene, wx - 0.055, apex_y - 0.15, wz - 0.055, wx + 0.055, apex_y + 1.85, wz + 0.055, "GoldCrossDE", skip_bottom=False)
        add_world_box(scene, wx - 0.50, apex_y + 1.15, wz - 0.05, wx + 0.50, apex_y + 1.28, wz + 0.05, "GoldCrossDE", skip_bottom=False)
    return apex_y


def build_zionskirche(scene, b, rect):
    """Otto Bartning 1949 Notkirche (first post-war Notkirche in Kassel, Type B with
    masonry chancel) + 1950s tapered bell tower with saddle slate roof.
    Cycle 2: expressive folded-plate / timber truss roof silhouette with rhythmic
    external buttresses along both long eave walls, clerestory ribbon directly under
    the eave, masonry chancel apse with large cross window + rubble-brick banding,
    stepped tower plinth, belfry louvres and gold cross."""
    fsb = scene.fsb
    ox, oz = 6406.1, -9823.7
    yaw = -52.0
    to_w, _, (ux, uz, vx, vz) = _uv_helpers(ox, oz, yaw)

    def rect_uv(u0, u1, v0, v1):
        return [(to_w(u0, v0, 0)[0], to_w(u0, v0, 0)[2]), (to_w(u1, v0, 0)[0], to_w(u1, v0, 0)[2]),
                (to_w(u1, v1, 0)[0], to_w(u1, v1, 0)[2]), (to_w(u0, v1, 0)[0], to_w(u0, v1, 0)[2])]

    # Nave footprint (real 16-pt LoD2 outline decomposed in PCA frame)
    fp_nave = ensure_ccw(rect_uv(-15.8, 23.2, -5.6, 4.9))
    fp_nave = clip_poly_rect(fp_nave, rect)
    fp_nave = clean_poly(fp_nave, tol=0.15, angle_tol=0.02, max_pts=8)
    spec_n = {
        "role": "church", "wall": "plaster_cream_de", "plinth_mat": "stone_wall_de",
        "roof": "gable", "roof_mat": "roof_zion_slate_de", "deck_mat": "roof_zion_slate_de",
        "floors": 2, "floor_h": 3.25, "plinth_h": 1.15, "roof_h": 4.35,
        "frame_mat": "WhiteFrameDE", "sign": None, "named": True, "skip_plinth": False,
        "hero": "zionskirche", "shopfront": False, "clerestory": False, "garage": False,
        "brand": None, "school": False, "apart": False, "greenhouse": False, "tower": True,
    }
    bh = build_shell(scene, fp_nave, spec_n, 0, "zion_nave")
    edges = bh["edges"]
    ranks = sorted(range(len(edges)), key=lambda i: -edges[i]["L"])
    ptop = bh["plinth_top"]
    eave = bh["eave_y"]
    rh = bh["roof_h"]

    # 1) Bartning signature: continuous clerestory ribbon window directly under the eave
    for i in ranks[:2]:
        e = edges[i]
        L = e["L"]
        if L < 12.0:
            continue
        y1 = eave - 0.32
        y0 = y1 - 1.30
        u0, u1 = 0.85, L - 0.85
        emit_face_quad(scene, e, u0, u1, y0, y1, 0.055, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
        emit_face_quad(scene, e, u0 - 0.10, u1 + 0.10, y0 - 0.12, y0, 0.085, "WhiteFrameDE", uv=(0, 0, 1, 1))
        emit_face_quad(scene, e, u0 - 0.10, u1 + 0.10, y1, y1 + 0.12, 0.085, "WhiteFrameDE", uv=(0, 0, 1, 1))
        nb = max(5, int(round((u1 - u0) / 1.9)))
        for k in range(nb + 1):
            um = u0 + (u1 - u0) * k / nb
            emit_face_quad(scene, e, max(u0 - 0.06, um - 0.065), min(u1 + 0.06, um + 0.065), y0, y1, 0.08, "WhiteFrameDE", uv=(0, 0, 1, 1))

    # 2) Rhythmic external buttresses + vertical timber-rib relief along both long sides
    #    (handles notch edges where nave narrows: only add on edges with L >= 8)
    for rank, i in enumerate(ranks[:2]):
        e = edges[i]
        L = e["L"]
        if L < 8.0:
            continue
        nb = 5 if rank == 0 else 4
        for k in range(nb):
            uc = L * (0.06 + 0.88 * k / max(1, nb - 1)) if nb > 1 else L * 0.5
            # external buttress blade 0.30 x 0.62 proud, from ground plinth to eave
            emit_face_quad(scene, e, uc - 0.19, uc + 0.19, ptop - 0.35, eave - 0.08, 0.62, "plaster_grey_de", uv=(0, 0, 1, 1))
            # buttress cap slope
            emit_face_quad(scene, e, uc - 0.23, uc + 0.23, eave - 0.08, eave + 0.10, 0.45, "stone_wall_de", uv=(0, 0, 1, 1))
            # dark acoustic timber slat between buttresses below clerestory
            if k < nb - 1:
                um = uc + L * 0.88 / (nb - 1) * 0.5
                bw = L * 0.88 / (nb - 1) * 0.42
                for fl in range(1):
                    wy0 = ptop + 0.65
                    wy1 = min(eave - 1.75, wy0 + 2.1)
                    if wy1 - wy0 > 0.8:
                        emit_face_quad(scene, e, um - bw * 0.5, um + bw * 0.5, wy0, wy1, 0.055, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
                        emit_face_quad(scene, e, um - bw * 0.5 - 0.10, um + bw * 0.5 + 0.10, wy0 - 0.12, wy0, 0.085, "WhiteFrameDE", uv=(0, 0, 1, 1))
                        emit_face_quad(scene, e, um - 0.055, um + 0.055, wy0, wy1, 0.08, "WhiteFrameDE", uv=(0, 0, 1, 1))

    # 3) Bartning asymmetric folded-plate ridge (Cycle 3: high-contrast charcoal folded
    #    ridge monitor + raised clerestory slots + 7 bold 3D timber roof fins projecting
    #    above the dark slate roof and past the eaves so the silhouette pops from 45 deg)
    y_e = eave - 0.02
    y_r = eave + rh
    u_a_, u_b_ = -13.5, 21.5
    # Raised central folded ridge monitor (wider ridge box: 3.4 m wide, +1.05 m tall)
    hw_mon = 1.45
    y_mon_side = y_r + 0.65
    y_mon_top = y_r + 1.35
    # sloped dark charcoal plates from ridge slopes up to monitor sides
    for sgn in (-1.0, 1.0):
        # hinge line on the roof slope halfway between ridge and monitor edge
        va, vb = to_w(u_a_, -0.35 + sgn * 1.55, 0)[0], to_w(u_b_, -0.35 + sgn * 1.55, 0)[0]
        vaz, vbz = to_w(u_a_, -0.35 + sgn * 1.55, 0)[2], to_w(u_b_, -0.35 + sgn * 1.55, 0)[2]
        ta, tb = to_w(u_a_, -0.35 + sgn * hw_mon, 0)[0], to_w(u_b_, -0.35 + sgn * hw_mon, 0)[0]
        taz, tbz = to_w(u_a_, -0.35 + sgn * hw_mon, 0)[2], to_w(u_b_, -0.35 + sgn * hw_mon, 0)[2]
        # lower folded plate (brighter blue-slate) and vertical/steep upper fold (charcoal)
        pts_lower = [(va, y_r - 0.28, vaz), (vb, y_r - 0.28, vbz), (tb, y_mon_side - 0.55, tbz), (ta, y_mon_side - 0.55, taz)]
        _emit_quad(scene, pts_lower, "roof_zion_slate_de", out_n=(sgn * vx * 0.55, 1.0, sgn * vz * 0.55),
                   uvs=[(0, 0), (16, 0), (16, 2.2), (0, 2.2)])
        pts_upper = [(ta, y_mon_side - 0.55, taz), (tb, y_mon_side - 0.55, tbz), (tb, y_mon_top, tbz), (ta, y_mon_top, taz)]
        _emit_quad(scene, pts_upper, "roof_zion_charcoal_de", out_n=(sgn * vx, 0.85, sgn * vz),
                   uvs=[(0, 0), (16, 0), (16, 0.9), (0, 0.9)])
    # folded roof top cap between monitor sides (dark charcoal)
    ca0, ca1 = to_w(u_a_, -0.35 - hw_mon, 0), to_w(u_b_, -0.35 - hw_mon, 0)
    cb0, cb1 = to_w(u_a_, -0.35 + hw_mon, 0), to_w(u_b_, -0.35 + hw_mon, 0)
    _emit_quad(scene, [(ca0[0], y_mon_top, ca0[2]), (ca1[0], y_mon_top, ca1[2]),
                       (cb1[0], y_mon_top, cb1[2]), (cb0[0], y_mon_top, cb0[2])],
               "roof_zion_charcoal_de", out_n=(0.0, 1.0, 0.0),
               uvs=[(0, 0), (16, 0), (16, 1.4), (0, 1.4)])
    # continuous clerestory slot under both sides of the raised folded monitor
    for sgn in (-1.0, 1.0):
        pa0, pb0 = to_w(u_a_ + 0.8, -0.35 + sgn * hw_mon, 0), to_w(u_b_ - 0.8, -0.35 + sgn * hw_mon, 0)
        for k in range(10):
            u_s = u_a_ + 1.0 + (u_b_ - u_a_ - 2.0) * k / 10.0
            u_e = u_a_ + 1.0 + (u_b_ - u_a_ - 2.0) * (k + 1) / 10.0
            wa = to_w(u_s, -0.35 + sgn * hw_mon, 0)
            wb = to_w(u_e, -0.35 + sgn * hw_mon, 0)
            _emit_quad(scene, [(wa[0], y_mon_side - 0.62, wa[2]), (wb[0], y_mon_side - 0.62, wb[2]),
                               (wb[0], y_mon_side - 0.14, wb[2]), (wa[0], y_mon_side - 0.14, wa[2])],
                       "THA7WindowAtlasDE", uvs=[(0.06, 0.06), (0.44, 0.06), (0.44, 0.94), (0.06, 0.94)],
                       out_n=(sgn * vx, 0.35, sgn * vz))
    # ridge dark tile cap
    a0, a1 = to_w(u_a_ - 0.1, -0.35, 0), to_w(u_b_ + 0.1, -0.35, 0)
    _emit_quad(scene, [(a0[0], y_mon_top + 0.06, a0[2]), (a1[0], y_mon_top + 0.06, a1[2]),
                       (a1[0] + vx * 0.28, y_mon_top + 0.06, a1[2] + vz * 0.28),
                       (a0[0] + vx * 0.28, y_mon_top + 0.06, a0[2] + vz * 0.28)],
               "RoofRidgeDarkDE", out_n=(0, 1, 0), uvs=[(0, 0), (16, 0), (16, 0.3), (0, 0.3)])
    # Bold 3D transverse timber roof fins / rafters (9 along nave, projecting 0.55m at eave
    # and rising 0.42m above the roof surface -> unmistakable Bartning rib silhouette)
    for k in range(9):
        uu = -14.0 + 36.0 * k / 8.0
        for sgn in (-1.0, 1.0):
            # fin from ridge fold down beyond eave
            p_rx = to_w(uu, -0.35 + sgn * 0.9, 0)
            p_mx = to_w(uu, -0.35 + sgn * 3.2, 0)
            p_ex = to_w(uu, -0.35 + sgn * 5.95, 0)
            p_ox = to_w(uu, -0.35 + sgn * 6.55, 0)
            y_rx = y_mon_top + 0.38
            y_mx = y_r + rh * 0.50 + 0.40
            y_ex = y_e + 0.05
            y_ox = eave - 0.32
            # fin thickness 0.24 m across u
            du_v = (ux * 0.12, uz * 0.12)
            segs = [(p_rx, y_rx, p_mx, y_mx), (p_mx, y_mx, p_ex, y_ex), (p_ex, y_ex, p_ox, y_ox)]
            for (qa, ya, qb, yb_) in segs:
                # two parallel faces + top + bottom
                for side_u in (-1.0, 1.0):
                    _emit_quad(scene, [
                        (qa[0] + du_v[0] * side_u, ya - 0.30, qa[2] + du_v[1] * side_u),
                        (qb[0] + du_v[0] * side_u, yb_ - 0.30, qb[2] + du_v[1] * side_u),
                        (qb[0] + du_v[0] * side_u, yb_, qb[2] + du_v[1] * side_u),
                        (qa[0] + du_v[0] * side_u, ya, qa[2] + du_v[1] * side_u),
                    ], "PorchTimberDE", out_n=(ux * side_u, 0.15, uz * side_u),
                           uvs=[(0, 0), (1.2, 0), (1.2, 0.3), (0, 0.3)])
                _emit_quad(scene, [
                    (qa[0] - du_v[0], ya, qa[2] - du_v[1]),
                    (qb[0] - du_v[0], yb_, qb[2] - du_v[1]),
                    (qb[0] + du_v[0], yb_, qb[2] + du_v[1]),
                    (qa[0] + du_v[0], ya, qa[2] + du_v[1]),
                ], "PorchTimberDE", out_n=(0.0, 1.0, 0.0), uvs=[(0, 0), (1.2, 0), (1.2, 0.24), (0, 0.24)])

    # 4) Gable-end glazing + entrance portal (west gable) and east chancel cross window
    gable_edges = [edges[i] for i in ranks[2:]]
    for k, e in enumerate(gable_edges[:2]):
        L = e["L"]
        if L < 4.0:
            continue
        # tall multipane gable window rising into the gable triangle
        u0, u1 = L * 0.34, L * 0.66
        wy0 = ptop + 1.25
        wy1 = eave + (rh * 0.55 if k == 1 else -0.15)
        emit_face_quad(scene, e, u0, u1, wy0, wy1, 0.055, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
        emit_face_quad(scene, e, u0 - 0.12, u1 + 0.12, wy0 - 0.12, wy0, 0.085, "WhiteFrameDE", uv=(0, 0, 1, 1))
        emit_face_quad(scene, e, u0, u0 + 0.06, wy0, wy1, 0.075, "WhiteFrameDE", uv=(0, 0, 1, 1))
        emit_face_quad(scene, e, u1 - 0.06, u1, wy0, wy1, 0.075, "WhiteFrameDE", uv=(0, 0, 1, 1))
        emit_face_quad(scene, e, 0.5 * (u0 + u1) - 0.055, 0.5 * (u0 + u1) + 0.055, wy0, wy1, 0.075, "WhiteFrameDE", uv=(0, 0, 1, 1))
        # horizontal transoms
        for frac in (0.33, 0.66):
            yy = wy0 + (wy1 - wy0) * frac
            emit_face_quad(scene, e, u0, u1, yy - 0.05, yy + 0.05, 0.075, "WhiteFrameDE", uv=(0, 0, 1, 1))
        if k == 0:
            # entrance porch: rubble-brick side piers + dark timber doors + projecting canopy + steps
            uc = L * 0.5
            emit_face_quad(scene, e, uc - 1.5, uc - 0.98, ptop - 0.55, ptop + 2.35, 0.34, "brick_red_de", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, uc + 0.98, uc + 1.5, ptop - 0.55, ptop + 2.35, 0.34, "brick_red_de", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, uc - 1.78, uc + 1.78, ptop + 2.35, ptop + 2.62, 0.95, "plaster_grey_de", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, uc - 1.0, uc + 1.0, ptop - 0.84, ptop + 0.04, 0.50, "concrete_conc", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, uc - 0.96, uc + 0.96, ptop + 0.05, ptop + 2.30, 0.10, "AcousticSlatDE", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, uc - 0.05, uc + 0.05, ptop + 0.05, ptop + 2.30, 0.115, "WhiteFrameDE", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, uc - 0.28, uc + 0.28, ptop + 1.55, ptop + 1.72, 0.12, "GalvSteelDE", uv=(0, 0, 1, 1))

    # 5) East masonry chancel apse (rubble brick from Kassel ruins - Bartning Type B feature)
    fp_apse = ensure_ccw(rect_uv(23.0, 27.2, -3.0, 3.4))
    fp_apse = clip_poly_rect(fp_apse, rect)
    if len(fp_apse) >= 3:
        fp_apse = clean_poly(fp_apse, tol=0.15, angle_tol=0.02, max_pts=6)
        spec_ap = dict(spec_n)
        spec_ap.update({"wall": "brick_dark_de", "roof": "flat", "roof_h": 0.35, "deck_mat": "roof_slate_de",
                        "floors": 1, "floor_h": 4.9, "plinth_h": 0.9, "hero": "zion_apse"})
        bh_ap = build_shell(scene, fp_apse, spec_ap, 4, "zion_apse")
        for rank, i in enumerate(sorted(range(len(bh_ap["edges"])), key=lambda q: -bh_ap["edges"][q]["L"])[:2]):
            e = bh_ap["edges"][i]
            L = e["L"]
            if L < 3.0:
                continue
            uc = L * 0.5
            emit_face_quad(scene, e, uc - 0.9, uc + 0.9, bh_ap["plinth_top"] + 0.85, bh_ap["eave_y"] - 0.55, 0.06, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
            emit_face_quad(scene, e, uc - 0.07, uc + 0.07, bh_ap["plinth_top"] + 0.85, bh_ap["eave_y"] - 0.55, 0.075, "AcousticSlatDE", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, uc - 0.9, uc + 0.9, bh_ap["eave_y"] - 0.85, bh_ap["eave_y"] - 0.70, 0.08, "ConcreteLightDE", uv=(0, 0, 1, 1))

    # 6) West community hall wing
    fp_w = ensure_ccw(rect_uv(-23.0, -6.4, 4.6, 13.2))
    fp_w = clip_poly_rect(fp_w, rect)
    fp_w = clean_poly(fp_w, tol=0.15, angle_tol=0.02, max_pts=8)
    spec_w = dict(spec_n)
    spec_w.update({"wall": "plaster_cream_de", "plinth_mat": "stone_wall_de", "floors": 1, "floor_h": 3.25,
                   "plinth_h": 1.0, "roof": "gable", "roof_mat": "roof_slate_de", "roof_h": 2.2, "hero": "zion_wing"})
    bh_w = build_shell(scene, fp_w, spec_w, 1, "zion_west_wing")
    add_windows_wing(scene, bh_w)
    # East parish hall wing
    fp_e = ensure_ccw(rect_uv(11.2, 20.4, 4.7, 12.8))
    fp_e = clip_poly_rect(fp_e, rect)
    fp_e = clean_poly(fp_e, tol=0.15, angle_tol=0.02, max_pts=8)
    spec_e = dict(spec_w)
    spec_e.update({"floors": 1, "floor_h": 3.05, "roof_h": 1.95})
    bh_e = build_shell(scene, fp_e, spec_e, 2, "zion_east_wing")
    add_windows_wing(scene, bh_e)

    # 7) Tapered bell tower at the NW corner of the community hall (Cycle 3: taller 21.2 m
    #    shaft, concrete gallery cornice band, deep belfry louvres + clock plates + saddle cap)
    twx, twz = to_w(-20.6, 9.2, 0)[0], to_w(-20.6, 9.2, 0)[2]
    gy = ground_min(scene, twx, twz, r=3.0)
    if is_clear_of_asphalt(scene, twx, twz, pad=2.9):
        # stepped square plinth base
        add_world_box(scene, twx - 3.0, gy - 0.6, twz - 3.0, twx + 3.0, gy + 2.3, twz + 3.0, "stone_wall_de", skip_bottom=False)
        add_world_box(scene, twx - 2.72, gy + 2.3, twz - 2.72, twx + 2.72, gy + 2.55, twz + 2.72, "ConcreteLightDE", skip_bottom=False)
        apex = _add_tower(scene, twx, twz, gy, 2.45, 21.4, "plaster_cream_de", "roof_zion_slate_de", 3.35,
                          cap_kind="saddle", yaw=math.radians(-52.0) + math.pi / 2.0,
                          belfry_mat="plinth_dark_de", band_mat="stone_wall_de", taper=0.80)
        # clock plates (4 faces)
        for sgn in (-1.0, 1.0):
            for (ox_c, oz_c) in ((sgn * 2.22, 0.0), (0.0, sgn * 2.22)):
                add_world_cyl(scene, twx + ox_c, twz + oz_c, gy + 13.6, gy + 13.74, 0.66, "RoofRidgeDarkDE", segs=12, cap_top=True)
        # crown cornice edge + belfry corner posts projecting
        for ox_, oz_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            add_world_box(scene, twx + ox_ * 2.15 - 0.13, gy + 18.6, twz + oz_ * 2.15 - 0.13,
                          twx + ox_ * 2.15 + 0.13, gy + 21.8, twz + oz_ * 2.15 + 0.13, "ConcreteLightDE", skip_bottom=False)
        register_building_collider(scene, "zion_tower", _rect_poly_local(twx, twz, 5.8, 5.8, math.radians(-52.0)), gy, 24.5)
    return {"cx": ox, "cz": oz, "r": 27.0}


def add_windows_wing(scene, bh):
    """Simple windows for the Zionskirche community/parish wings."""
    edges = bh["edges"]
    ranks = sorted(range(len(edges)), key=lambda i: -edges[i]["L"])
    for rank, i in enumerate(ranks):
        e = edges[i]
        L = e["L"]
        if L < 4.0:
            continue
        nb = max(1, min(3, int(round(L / 4.6))))
        for b in range(nb):
            uc = 0.8 + (L - 1.6) * (b + 0.5) / nb
            emit_window(scene, e, uc, bh["plinth_top"] + 0.92, 1.25, 1.35, "WhiteFrameDE", framed=True, sill=(b == 0 and rank == 0))


def build_laurentius(scene, b, rect):
    """St. Laurentius (Josef Bieling 1962, red Dutch clinker hall church known as
    'rote Kirche'): tall vertical slit windows between prominent folded concrete fins,
    folded concrete/wood ceiling relief expressed in a stepped saw-tooth ridge profile,
    massive concrete entrance portal, east gable cross window, and leaning free-standing
    red-brick campanile with concrete belfry fins and tall cross."""
    fsb = scene.fsb
    ox, oz = 6695.2, -10098.6
    yaw = -23.4
    to_w, _, (ux, uz, vx, vz) = _uv_helpers(ox, oz, yaw)
    # Real OSM polygon in uv frame: u[-15.2, 12.9], v[-10.6, 5.3]
    # Keep within block rect (6504..6712): west end trimmed slightly to stay inside boundary
    u_lo = -14.6
    fp = ensure_ccw([(to_w(u_lo, -10.55, 0)[0], to_w(u_lo, -10.55, 0)[2]), (to_w(12.9, -10.55, 0)[0], to_w(12.9, -10.55, 0)[2]),
                     (to_w(12.9, 5.3, 0)[0], to_w(12.9, 5.3, 0)[2]), (to_w(u_lo, 5.3, 0)[0], to_w(u_lo, 5.3, 0)[2])])
    fp = clip_poly_rect(fp, rect)
    fp = clean_poly(fp, tol=0.15, angle_tol=0.02, max_pts=8)
    spec = {
        "role": "church", "wall": "brick_red_de", "plinth_mat": "concrete_conc",
        "roof": "gable", "roof_mat": "roof_laurentius_slate_de", "deck_mat": "roof_laurentius_slate_de",
        "floors": 2, "floor_h": 3.50, "plinth_h": 0.85, "roof_h": 4.6,
        "frame_mat": "DarkMetalFrameDE", "sign": None, "named": True, "skip_plinth": False,
        "hero": "laurentius", "shopfront": False, "clerestory": False, "garage": False,
        "brand": None, "school": False, "apart": False, "greenhouse": False, "tower": True,
    }
    bh = build_shell(scene, fp, spec, 0, "laurentius_nave")
    edges = bh["edges"]
    ranks = sorted(range(len(edges)), key=lambda i: -edges[i]["L"])
    ptop = bh["plinth_top"]
    eave = bh["eave_y"]
    rh = bh["roof_h"]

    # 1) Tall vertical slit windows with chunky projecting folded concrete fins on both long sides
    for rank, i in enumerate(ranks[:2]):
        e = edges[i]
        L = e["L"]
        if L < 10.0:
            continue
        nb = 5 if rank == 0 else 4
        y0 = ptop + 1.25
        y1 = eave - 0.55
        for b in range(nb):
            uc = L * (0.10 + 0.80 * (b + 0.5) / nb)
            # recessed dark glazing slit (wide 0.62m, full height)
            emit_face_quad(scene, e, uc - 0.34, uc + 0.34, y0, y1, 0.055, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
            # chunky folded concrete fins on both sides, projecting 0.62 m for strong street-level relief
            for fside in (-1.0, 1.0):
                uf = uc + fside * 0.50
                u0, u1 = uf - 0.17, uf + 0.17
                emit_face_quad(scene, e, u0, u1, y0 - 0.35, y1 + 0.55, 0.62, "ConcreteLightDE", uv=(0, 0, 1, 1))
                # fin return sides (narrow)
                emit_face_quad(scene, e, u0 - 0.04, u0, y0 - 0.35, y1 + 0.55, 0.30, "ConcreteLightDE", uv=(0, 0, 1, 1))
                emit_face_quad(scene, e, u1, u1 + 0.04, y0 - 0.35, y1 + 0.55, 0.30, "ConcreteLightDE", uv=(0, 0, 1, 1))
            # concrete sill + head
            emit_face_quad(scene, e, uc - 0.72, uc + 0.72, y0 - 0.36, y0 - 0.12, 0.48, "ConcreteLightDE", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, uc - 0.72, uc + 0.72, y1 + 0.15, y1 + 0.55, 0.44, "ConcreteLightDE", uv=(0, 0, 1, 1))
            # horizontal mullion bar
            emit_face_quad(scene, e, uc - 0.34, uc + 0.34, 0.5 * (y0 + y1) - 0.04, 0.5 * (y0 + y1) + 0.04, 0.075, "DarkMetalFrameDE", uv=(0, 0, 1, 1))

    # 2) Folded concrete/wood ceiling relief expressed as rhythmic saw-tooth roof monitors
    #    along the ridge axis (Cycle 3: 8 larger 2.0 m wide monitors rising +1.35 m above
    #    the ridge with broad clerestory glazing + concrete side cheeks -> unmistakable
    #    Bieling saw-tooth silhouette from 45 deg and street level)
    n_teeth = 8
    for k in range(n_teeth):
        uu = -10.6 + 20.6 * k / (n_teeth - 1)
        half_u = 0.98
        ax_, az_ = to_w(uu - half_u, -2.55, 0)[0], to_w(uu - half_u, -2.55, 0)[2]
        bx_, bz_ = to_w(uu + half_u, -2.55, 0)[0], to_w(uu + half_u, -2.55, 0)[2]
        ax_f, az_f = to_w(uu - half_u, -3.55, 0)[0], to_w(uu - half_u, -3.55, 0)[2]
        bx_f, bz_f = to_w(uu + half_u, -3.55, 0)[0], to_w(uu + half_u, -3.55, 0)[2]
        ax_b, az_b = to_w(uu - half_u, -1.15, 0)[0], to_w(uu - half_u, -1.15, 0)[2]
        bx_b, bz_b = to_w(uu + half_u, -1.15, 0)[0], to_w(uu + half_u, -1.15, 0)[2]
        y_base = eave + rh * 0.60
        y_tip = eave + rh + 1.38
        # concrete front face facing road (-v) with broad glazed clerestory slot
        _emit_quad(scene, [(ax_, y_tip, az_), (bx_, y_tip, bz_), (bx_, y_base, bz_), (ax_, y_base, az_)],
                   "ConcreteLightDE", out_n=(-vx, 0.35, -vz), uvs=[(0, 0), (1.6, 0), (1.6, 1.0), (0, 1.0)])
        # concrete back face (+v) sloped down to roof
        _emit_quad(scene, [(ax_b, y_tip, az_b), (bx_b, y_tip, bz_b), (bx_, y_base, bz_), (ax_, y_base, az_)],
                   "ConcreteLightDE", out_n=(vx, 0.9, vz), uvs=[(0, 0), (1.6, 0), (1.6, 1.2), (0, 1.2)])
        # concrete side cheeks (left/right) for 3D volume
        for sgn_u, (pa, pb) in ((-1.0, ((ax_, y_tip, az_), (ax_b, y_tip, az_b))),
                                (1.0, ((bx_, y_tip, bz_), (bx_b, y_tip, bz_b)))):
            _emit_quad(scene, [pa, pb,
                               (0.5 * (pa[0] + pb[0]) + vx * 0.0, y_base, 0.5 * (pa[2] + pb[2]) + vz * 0.0),
                               (pa[0], y_base, pa[2])][:3] + [(0.5 * (pa[0] + pb[0]), y_base, 0.5 * (pa[2] + pb[2]))],
                       "brick_red_de", out_n=(ux * sgn_u, 0.2, uz * sgn_u))
        # wide glazed clerestory on front face
        _emit_quad(scene, [(ax_ - vx * 0.06, y_base + 0.26, az_ - vz * 0.06),
                           (bx_ - vx * 0.06, y_base + 0.26, bz_ - vz * 0.06),
                           (bx_ - vx * 0.06, y_tip - 0.18, bz_ - vz * 0.06),
                           (ax_ - vx * 0.06, y_tip - 0.18, az_ - vz * 0.06)],
                   "THA7WindowAtlasDE", uvs=[(0.06, 0.06), (0.44, 0.06), (0.44, 0.94), (0.06, 0.94)],
                   out_n=(-vx, 0.25, -vz))
        # vertical mullion + slab cap
        um0 = to_w(uu, -2.75, 0)
        _emit_quad(scene, [(ax_ - vx * 0.08, y_base + 0.26, az_ - vz * 0.08),
                           (bx_ - vx * 0.08, y_base + 0.26, bz_ - vz * 0.08),
                           (bx_ - vx * 0.08, y_base + 0.38, bz_ - vz * 0.08),
                           (ax_ - vx * 0.08, y_base + 0.38, az_ - vz * 0.08)],
                   "DarkMetalFrameDE", out_n=(-vx, 0.2, -vz))
        # dark folded roof flashing along the top edge
        _emit_quad(scene, [(ax_, y_tip, az_), (bx_, y_tip, bz_), (bx_b, y_tip, bz_b), (ax_b, y_tip, az_b)],
                   "RoofRidgeDarkDE", out_n=(0.0, 1.0, 0.0), uvs=[(0, 0), (1.6, 0), (1.6, 1.2), (0, 1.2)])

    # 3) Massive concrete entrance portal on the street-facing long side (normal toward -v)
    front_edge = None
    for i in ranks[:2]:
        e = edges[i]
        dot = e["nx"] * (-vx) + e["nz"] * (-vz)
        if dot > 0.5:
            front_edge = e
            break
    if front_edge is not None:
        e = front_edge
        L = e["L"]
        uc = L * 0.42
        yc = ptop
        # Cycle 5: record portal anchor (local frame) for the plaza stair link
        pwx = e["p0"][0] + e["ux"] * uc
        pwz = e["p0"][1] + e["uz"] * uc
        PORTAL_INFO["laurentius"] = {
            "yc": float(yc),
            "u": float((pwx - ox) * ux + (pwz - oz) * uz),
            "v": float((pwx - ox) * vx + (pwz - oz) * vz),
            "half_w": 2.75,
        }
        # projecting folded concrete portal frame
        emit_face_quad(scene, e, uc - 2.15, uc + 2.15, yc - 0.35, yc + 3.35, 0.95, "ConcreteLightDE", uv=(0, 0, 1, 1))
        emit_face_quad(scene, e, uc - 1.55, uc + 1.55, yc + 0.05, yc + 2.72, 1.02, "AcousticSlatDE", uv=(0, 0, 1, 1))
        emit_face_quad(scene, e, uc - 0.05, uc + 0.05, yc + 0.05, yc + 2.72, 1.04, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
        # tall cross relief cantilevered above canopy
        emit_face_quad(scene, e, uc - 0.14, uc + 0.14, yc + 3.35, yc + 6.35, 0.92, "ConcreteLightDE", uv=(0, 0, 1, 1))
        emit_face_quad(scene, e, uc - 1.45, uc + 1.45, yc + 4.95, yc + 5.28, 0.92, "ConcreteLightDE", uv=(0, 0, 1, 1))
        # broad concrete steps + forecourt apron
        emit_face_quad(scene, e, uc - 2.35, uc + 2.35, yc - 0.95, yc + 0.05, 1.25, "concrete_conc", uv=(0, 0, 1, 1))
        emit_face_quad(scene, e, uc - 2.75, uc + 2.75, yc - 1.50, yc - 0.95, 2.10, "concrete_block_de", uv=(0, 0, 1, 1))
    # 4) East gable large cross-window (cruciform concrete tracery)
    if len(ranks) > 2:
        e = edges[ranks[2]]
        L = e["L"]
        if L >= 4.0:
            wy0 = ptop + 1.4
            wy1 = eave + rh * 0.55
            emit_face_quad(scene, e, L * 0.27, L * 0.73, wy0, wy1, 0.055, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
            emit_face_quad(scene, e, L * 0.50 - 0.09, L * 0.50 + 0.09, wy0, wy1, 0.095, "ConcreteLightDE", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, L * 0.27, L * 0.73, wy0 + (wy1 - wy0) * 0.45 - 0.10, wy0 + (wy1 - wy0) * 0.45 + 0.10, 0.095, "ConcreteLightDE", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, L * 0.27, L * 0.30, wy0, wy1, 0.075, "ConcreteLightDE", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, L * 0.70, L * 0.73, wy0, wy1, 0.075, "ConcreteLightDE", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, L * 0.27, L * 0.73, wy1, wy1 + 0.18, 0.09, "ConcreteLightDE", uv=(0, 0, 1, 1))

    # 5) Free-standing red-brick campanile on SW flank left of the short-landing
    candidates = [(-18.4, -11.8), (-18.8, -12.2), (-18.0, -13.2), (-19.2, -10.8), (-17.6, -13.8)]
    chosen = None
    for (uc, vc) in candidates:
        twx, twz = to_w(uc, vc, 0)[0], to_w(uc, vc, 0)[2]
        if not (rect[0] + 3.0 < twx < rect[1] - 3.0 and rect[2] + 3.0 < twz < rect[3] - 3.0):
            continue
        if is_clear_of_asphalt(scene, twx, twz, pad=2.9):
            chosen = (twx, twz)
            break
    if chosen is not None:
        twx, twz = chosen
        gy = ground_min(scene, twx, twz, r=2.9)
        # stepped concrete plinth + brick drying crown
        add_world_box(scene, twx - 2.75, gy - 0.6, twz - 2.75, twx + 2.75, gy + 1.8, twz + 2.75, "concrete_conc", skip_bottom=False)
        add_world_box(scene, twx - 2.55, gy + 1.8, twz - 2.55, twx + 2.55, gy + 2.05, twz + 2.55, "ConcreteLightDE", skip_bottom=False)
        apex = _add_tower(scene, twx, twz, gy, 2.25, 20.6, "brick_red_de", "concrete_conc", 2.4,
                          cap_kind="saddle", yaw=math.radians(-23.4) + math.pi / 2.0,
                          belfry_mat="plinth_dark_de", band_mat="ConcreteLightDE", taper=0.88)
        # Cycle 3 campanile concrete belfry gallery: projecting corner posts + 3-tier
        # horizontal louver slats on all 4 faces + concrete crown ring + cross
        ca, sa = math.cos(math.radians(-23.4)), math.sin(math.radians(-23.4))
        bx_e, bz_e = -sa, ca
        # concrete gallery cornice ring around top of shaft
        add_world_box(scene, twx - 2.45, gy + 15.2, twz - 2.45, twx + 2.45, gy + 15.65, twz + 2.45, "ConcreteLightDE", skip_bottom=False)
        add_world_box(scene, twx - 2.35, gy + 18.9, twz - 2.35, twx + 2.35, gy + 19.30, twz + 2.35, "ConcreteLightDE", skip_bottom=False)
        for ox_, oz_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            fx = twx + (ox_ * 2.15 * ca + oz_ * 2.15 * bx_e)
            fz = twz + (ox_ * 2.15 * sa + oz_ * 2.15 * bz_e)
            add_world_box(scene, fx - 0.22, gy + 15.2, fz - 0.22, fx + 0.22, gy + 20.6, fz + 0.22, "ConcreteLightDE", skip_bottom=False)
        # 3 horizontal belfry louver bands on each face (dark recess + concrete slat strips)
        for face_i in range(4):
            ang = math.radians(-23.4) + face_i * math.pi * 0.5
            # outward normal & tangent in XZ
            fnx, fnz = -math.sin(ang + math.pi * 0.5), math.cos(ang + math.pi * 0.5)
            ftx, ftz = -fnz, fnx
            fx_c = twx + fnx * 2.06
            fz_c = twz + fnz * 2.06
            # dark recess backing
            pa = (fx_c - ftx * 1.25, gy + 15.85, fz_c - ftz * 1.25)
            pb = (fx_c + ftx * 1.25, gy + 15.85, fz_c + ftz * 1.25)
            _emit_quad(scene, [(pa[0], pa[1], pa[2]), (pb[0], pb[1], pb[2]),
                               (pb[0], gy + 18.75, pb[2]), (pa[0], gy + 18.75, pa[2])],
                       "plinth_dark_de", out_n=(fnx, 0.0, fnz))
            # horizontal concrete louvers
            for lv in range(6):
                yl = gy + 16.05 + lv * 0.46
                _emit_quad(scene, [(pa[0] + fnx * 0.05, yl, pa[2] + fnz * 0.05), (pb[0] + fnx * 0.05, yl, pb[2] + fnz * 0.05),
                                   (pb[0] + fnx * 0.05, yl + 0.10, pb[2] + fnz * 0.05), (pa[0] + fnx * 0.05, yl + 0.10, pa[2] + fnz * 0.05)],
                           "ConcreteLightDE", out_n=(fnx, 0.1, fnz))
        # tall concrete cross finial
        add_world_box(scene, twx - 0.11, apex - 0.1, twz - 0.11, twx + 0.11, apex + 3.6, twz + 0.11, "ConcreteLightDE", skip_bottom=False)
        add_world_box(scene, twx - 1.15, apex + 2.15, twz - 0.09, twx + 1.15, apex + 2.35, twz + 0.09, "ConcreteLightDE", skip_bottom=False)
        register_building_collider(scene, "laurentius_tower", _rect_poly_local(twx, twz, 5.0, 5.0, math.radians(-23.4)), gy, 24.0)
    return {"cx": ox, "cz": oz, "r": 20.0}


def build_fatih(scene, b, fp, spec, idx):
    """Fatih Camii (VIKZ community centre on Hollaendische Strasse): plain, well-kept
    2-storey cream-plaster community centre with flat roof, small parapet finial,
    arched ground-floor loggia/entry and simple framed upper windows - NO large dome."""
    bh = build_shell(scene, fp, spec, idx, "fatih_camii")
    edges = bh["edges"]
    ranks = sorted(range(len(edges)), key=lambda i: -edges[i]["L"])
    ptop = bh["plinth_top"]
    eave = bh["eave_y"]
    fl_h = float(spec["floor_h"])
    # 1) Upper-floor windows with subtle plaster arches on all faces
    for rank, i in enumerate(ranks):
        e = edges[i]
        L = e["L"]
        if L < 3.2:
            continue
        nb = max(1, min(4, int(round(L / 3.6))))
        # upper floor windows
        for bb in range(nb):
            uc = 0.8 + (L - 1.6) * (bb + 0.5) / nb
            y0 = ptop + fl_h + 0.92
            wh = min(1.50, fl_h - 1.15)
            emit_window(scene, e, uc, y0, 1.0, wh, "WhiteFrameDE", framed=True, sill=True)
            # shallow arch-head plaster trim
            emit_face_quad(scene, e, uc - 0.60, uc + 0.60, y0 + wh + 0.10, y0 + wh + 0.28, 0.085, "DormerTrimDE", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, uc - 0.56, uc - 0.44, y0 + 0.02, y0 + 1.05, 0.045, "plaster_cream_de", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, uc + 0.44, uc + 0.56, y0 + 0.02, y0 + 1.05, 0.045, "plaster_cream_de", uv=(0, 0, 1, 1))
        # ground floor: white-framed windows on side faces, loggia glazing on main
        if rank > 0:
            for bb in range(nb):
                uc = 0.8 + (L - 1.6) * (bb + 0.5) / nb
                y0 = ptop + 0.95
                wh = min(1.45, fl_h - 1.25)
                emit_window(scene, e, uc, y0, 1.05, wh, "WhiteFrameDE", framed=True, sill=True)
        else:
            # recessed glazed entrance loggia between cream plaster piers
            uc_mid = L * 0.5
            emit_face_quad(scene, e, uc_mid - min(3.2, L * 0.26), uc_mid + min(3.2, L * 0.26), ptop + 0.15, ptop + 2.72, 0.06, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
            nm = max(2, int(round(min(6.4, L * 0.52) / 1.25)))
            x0_ = uc_mid - min(3.2, L * 0.26)
            x1_ = uc_mid + min(3.2, L * 0.26)
            emit_face_quad(scene, e, x0_ - 0.10, x1_ + 0.10, ptop + 0.10, ptop + 0.32, 0.09, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, x0_ - 0.10, x1_ + 0.10, ptop + 2.66, ptop + 2.90, 0.14, "DormerTrimDE", uv=(0, 0, 1, 1))
            for k in range(nm + 1):
                um = x0_ + (x1_ - x0_) * k / nm
                emit_face_quad(scene, e, um - 0.07, um + 0.07, ptop + 0.15, ptop + 2.72, 0.085, "DormerTrimDE", uv=(0, 0, 1, 1))
            # entrance door + shallow flat canopy
            emit_face_quad(scene, e, uc_mid - 0.85, uc_mid + 0.85, ptop + 0.1, ptop + 2.45, 0.11, "AcousticSlatDE", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, uc_mid - 1.6, uc_mid + 1.6, ptop + 2.90, ptop + 3.12, 0.95, "DormerTrimDE", uv=(0, 0, 1, 1))
    # 2) Sign board only
    add_shopfront(scene, bh, spec, idx)
    # 3) Plain flat roof with modest parapet coping band + small metal finial (NO ornate dome)
    cx, cz = bh["cx"], bh["cz"]
    deck = eave + 0.16
    add_world_box(scene, cx - 0.055, deck, cz - 0.055, cx + 0.055, deck + 2.15, cz + 0.055, "ConcreteLightDE", skip_bottom=False)
    add_world_box(scene, cx - 0.42, deck + 1.55, cz - 0.045, cx + 0.42, deck + 1.68, cz + 0.045, "ConcreteLightDE", skip_bottom=False)
    # small rooftop VRF/HVAC + access hatch realistic for a community centre
    add_world_box(scene, cx - 2.2, deck, cz - 1.1, cx - 0.4, deck + 0.95, cz + 0.6, "GalvSteelDE", skip_bottom=False)
    add_roof_clutter(scene, bh, spec, idx, random.Random(76))
    return bh


def decorate_sports_hall(scene, bh, spec, idx):
    edges = bh["edges"]
    ranks = sorted(range(len(edges)), key=lambda i: -edges[i]["L"])
    for rank, i in enumerate(ranks):
        e = edges[i]
        L = e["L"]
        if L < 5.0:
            continue
        # tall sports-hall glazing strips high on walls
        y0 = bh["plinth_top"] + 3.9
        y1 = min(bh["eave_y"] - 0.55, y0 + 2.2)
        if y1 - y0 < 0.9:
            continue
        ns = max(1, min(5, int(round(L / 5.8))))
        for b in range(ns):
            uc = 0.9 + (L - 1.8) * (b + 0.5) / ns
            ww = min(2.4, (L - 1.8) / ns * 0.62)
            emit_face_quad(scene, e, uc - ww * 0.5, uc + ww * 0.5, y0, y1, 0.055, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
            emit_face_quad(scene, e, uc - ww * 0.5 - 0.08, uc + ww * 0.5 + 0.08, y0 - 0.08, y0, 0.085, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
            emit_face_quad(scene, e, uc - ww * 0.5 - 0.08, uc + ww * 0.5 + 0.08, y1, y1 + 0.08, 0.085, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
            for fk in (-0.5, 0.0, 0.5):
                um = uc + fk * ww
                emit_face_quad(scene, e, um - 0.045, um + 0.045, y0, y1, 0.07, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
    add_shopfront(scene, bh, spec, idx)


# ---------------------------------------------------------------------------
# Cycle 4: NVV/KVG transit vehicles, tram platform, church plazas, street life
# ---------------------------------------------------------------------------
def _box_oriented(sc, cx, cz, yaw_deg, lx0, lx1, lz0, lz1, y0, y1, mat, skip_bottom=True, skip_top=False, uv_scale=None):
    """Oriented box helper for vehicles/street furniture.
    Local x = along yaw (cos, sin in world XZ), local z = left normal (-sin, cos)."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    nx, nz = -sa, ca

    def p(lx, lz, y):
        return (cx + lx * ca + lz * nx, y, cz + lx * sa + lz * nz)

    def quad(pts, mat_, force_up=False, on=None):
        lpts = [sc.to_local(*q) for q in pts]
        if force_up or on is not None:
            e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
            e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1], lpts[3][2] - lpts[0][2])
            fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            if on is None:
                # local +Z up -> in world helper use explicit normal (0,1,0)
                want = (0.0, 1.0, 0.0)
            else:
                want = on
            # world->local normal: (x, -z, y)
            wl = (want[0], -want[2], want[1])
            if fn[0] * wl[0] + fn[1] * wl[1] + fn[2] * wl[2] < 0.0:
                lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
        if uv_scale is None:
            L1 = math.hypot(lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1]) / 2.0
            L2 = math.hypot(lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1]) / 2.0
            uvs = [(0.0, 0.0), (L1, 0.0), (L1, L2), (0.0, L2)]
        else:
            uvs = [(0.0, 0.0), (uv_scale, 0.0), (uv_scale, uv_scale), (0.0, uv_scale)]
        idxs = [sc.mesh.add_vert(*q) for q in lpts]
        sc.mesh.add_face(idxs, mat_, uvs=uvs, smooth=False)

    # top / bottom
    quad([p(lx0, lz0, y1), p(lx1, lz0, y1), p(lx1, lz1, y1), p(lx0, lz1, y1)], mat, force_up=True)
    if not skip_bottom:
        quad([p(lx0, lz1, y0), p(lx1, lz1, y0), p(lx1, lz0, y0), p(lx0, lz0, y0)], mat, force_up=True)
    # sides (normals computed from geometry)
    for (quad_pts, nrm) in (
        ([p(lx1, lz0, y0), p(lx1, lz1, y0), p(lx1, lz1, y1), p(lx1, lz0, y1)], (ca, 0.0, sa)),
        ([p(lx0, lz1, y0), p(lx0, lz0, y0), p(lx0, lz0, y1), p(lx0, lz1, y1)], (-ca, 0.0, -sa)),
        ([p(lx0, lz1, y0), p(lx1, lz1, y0), p(lx1, lz1, y1), p(lx0, lz1, y1)], (nx, 0.0, nz)),
        ([p(lx1, lz0, y0), p(lx0, lz0, y0), p(lx0, lz0, y1), p(lx1, lz0, y1)], (-nx, 0.0, -nz)),
    ):
        quad(quad_pts, mat, on=nrm)


def _panel(sc, cx, cz, yaw_deg, lx, lz, y0, y1, w, mat, facing=1.0, out=0.02):
    """Flat quad at local x=lx on vehicle side (facing +local z if facing=1 else -z)."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    nx, nz = -sa, ca
    lz_ = lz + facing * out

    def p(x_, y_):
        return (cx + x_ * ca + lz_ * nx, y_, cz + x_ * sa + lz_ * nz)
    pts = [p(lx - w * 0.5, y0), p(lx + w * 0.5, y0), p(lx + w * 0.5, y1), p(lx - w * 0.5, y1)]
    on = (nx * facing, 0.0, nz * facing)
    _emit_quad(sc, pts, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=on)


def _wheel_arch_ring(scene, wx, wz, yaw_deg, lx, side, y_c, wr, lz_off, mat, nseg=6, outer_f=1.22, ang0=-0.12, ang1=3.26):
    """Cycle 8: rounded wheel-arch lip (quad strip between inner and outer arc) proud of body side."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    nx, nz = -sa, ca
    px = wx + lx * ca + side * lz_off * nx
    pz = wz + lx * sa + side * lz_off * nz
    r_in = wr * 0.94
    r_out = wr * outer_f
    on = (-sa * side, 0.0, ca * side)
    on_l = (on[0], -on[2], on[1])
    # shared-vertex strip: 2*(nseg+1) verts instead of 4*nseg
    l_in, l_out = [], []
    for i in range(nseg + 1):
        aa = ang0 + (ang1 - ang0) * i / float(nseg)
        ri_v = scene.to_local(px + math.cos(aa) * r_in * ca, y_c + math.sin(aa) * r_in, pz + math.cos(aa) * r_in * sa)
        ro_v = scene.to_local(px + math.cos(aa) * r_out * ca, y_c + math.sin(aa) * r_out, pz + math.cos(aa) * r_out * sa)
        l_in.append(scene.mesh.add_vert(*ri_v))
        l_out.append(scene.mesh.add_vert(*ro_v))
    verts = scene.mesh.verts
    for i in range(nseg):
        ids = [l_in[i], l_out[i], l_out[i + 1], l_in[i + 1]]
        p0 = verts[ids[0]]; p1 = verts[ids[1]]; p3 = verts[ids[3]]
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
        fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        if fn[0] * on_l[0] + fn[1] * on_l[1] + fn[2] * on_l[2] < 0.0:
            ids = [ids[0], ids[3], ids[2], ids[1]]
        scene.mesh.add_face(tuple(ids), mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)


def _wheel_disc(scene, wx, wz, yaw_deg, lx, side, wr, gy_y, lz_off, hub_frac=0.46, segs=8):
    """Cycle 9: 8-gon wheel with real tire sidewall depth, tread band and a recessed alloy
    rim dish (CarRimDE) recessed behind the tire lip. `lz_off` is the outer sidewall plane;
    the tread inner ring sits 7.5 cm inboard (inside the wheel arch)."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    nx, nz = -sa, ca
    z_out = lz_off
    z_in = lz_off - 0.075
    z_rim = lz_off - 0.016
    z_hub = lz_off - 0.052
    r_rim = wr * 0.62
    y_c = gy_y

    def W(lx_, ly_, lz_):
        return (wx + lx_ * ca + lz_ * nx, y_c + ly_, wz + lx_ * sa + lz_ * nz)

    rings = {}
    for (nm_, rr, zz) in (("in", wr, z_in), ("out", wr, z_out), ("rim", r_rim, z_rim)):
        ids = []
        for k in range(segs):
            ang = math.tau * k / float(segs) + math.pi / float(segs)
            p_w = W(lx + math.cos(ang) * rr, math.sin(ang) * rr, side * zz)
            ids.append(scene.mesh.add_vert(*scene.to_local(*p_w)))
        rings[nm_] = ids

    def ring_quads(ra, rb, mat, smooth_=True):
        A, B = rings[ra], rings[rb]
        for k in range(segs):
            jn = (k + 1) % segs
            ids = [A[k], A[jn], B[jn], B[k]] if side > 0 else [A[jn], A[k], B[k], B[jn]]
            scene.mesh.add_face(tuple(ids), mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=smooth_)

    # tread band (inner -> outer), outer tire sidewall (outer edge -> rim lip), recessed alloy dish
    ring_quads("in", "out", "CarTireDE")
    ring_quads("out", "rim", "CarTireDE")
    ring_quads("rim", "out" if False else "rim", "CarRimDE") if False else None
    # rim dish funnel from rim lip down to the recessed hub center
    c_w = W(lx, 0.0, side * z_hub)
    ci = scene.mesh.add_vert(*scene.to_local(*c_w))
    R = rings["rim"]
    for k in range(segs):
        jn = (k + 1) % segs
        tri = (ci, R[k], R[jn]) if side > 0 else (ci, R[jn], R[k])
        scene.mesh.add_face(tri, "CarRimDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=True)


def _veh_sign(scene, text, bg, fg):
    try:
        return scene.mat_bank.make_shop_sign_tex(text, bg_rgb=bg, fg_rgb=fg)
    except Exception:
        return None


def _streak_panel(sc, wx, wz, yaw_deg, lx, lz, y0, y1, w, slant, mat, facing=1.0, out=0.026):
    """Cycle 7 slanted sky-reflection streak quad on a vehicle glass side (proud of the glass)."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    nx, nz = -sa, ca
    lz_ = lz + facing * out

    def p(x_, y_):
        return (wx + x_ * ca + lz_ * nx, y_, wz + x_ * sa + lz_ * nz)
    pts = [p(lx - slant * 0.5 - w * 0.5, y0), p(lx - slant * 0.5 + w * 0.5, y0),
           p(lx + slant * 0.5 + w * 0.5, y1), p(lx + slant * 0.5 - w * 0.5, y1)]
    _emit_quad(sc, pts, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(nx * facing, 0.0, nz * facing))


def add_nvv_bus(scene, wx, wz, yaw_deg, line="52", route="HEGELSBERG", length=11.6, width=2.45):
    """Cycle 5 NVV regional/low-floor city bus: white body with NVV blue skirt & green
    waist stripe, split glass band (dark lower + sky-reflection upper), seat-headrest
    interior silhouettes, recessed doors with frames/steps, 8-gon wheels, destination
    displays front/sides/rear, NVV logo plates, roof AC pod, lights."""
    L, W = length, width
    gvals = []
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    nx, nz = -sa, ca
    for lx in (-L * 0.48, 0.0, L * 0.48):
        for lz in (-W * 0.45, 0.0, W * 0.45):
            gvals.append(sample_ground_y(scene.fsb, wx + lx * ca + lz * nx, wz + lx * sa + lz * nz))
    gy = min(gvals) - 0.03
    # main body 0.34 .. 3.02
    body0, body1 = gy + 0.34, gy + 3.02
    _box_oriented(scene, wx, wz, yaw_deg, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, body0, body1, "NVV_WhiteDE")
    # NVV blue lower skirt band (overlay slightly proud all round) 0.34..1.08
    _box_oriented(scene, wx, wz, yaw_deg, -L * 0.495, L * 0.495, -W * 0.5 - 0.025, W * 0.5 + 0.025, body0, gy + 1.06, "NVV_BlueDE")
    # green waist stripe 1.06..1.24
    _box_oriented(scene, wx, wz, yaw_deg, -L * 0.495, L * 0.495, -W * 0.5 - 0.03, W * 0.5 + 0.03, gy + 1.06, gy + 1.24, "NVV_GreenDE")
    skey = _veh_sign(scene, f"LINIE {line} {route}", (18, 22, 28), (255, 196, 28))
    lkey = _veh_sign(scene, "NVV", (8, 52, 128), (248, 248, 248))
    # window band + reflection pane + interior seat silhouettes + doors
    for face in (-1.0, 1.0):
        lz_ = face * (W * 0.5 + 0.03)
        panes = [(-L * 0.40, L * 0.24), (-L * 0.10, L * 0.24), (L * 0.24, L * 0.30)]
        for (pc, pw) in panes:
            # Cycle 9: LIGHT opaque cabin interior wall sits BEHIND true GL.BLEND glazing, so the
            # dark 3D seat backs / headrests / floor / stanchions / ceiling lights read clearly
            # through the tinted translucent glass (lower smoke pane + sky-blue upper pane).
            _panel(scene, wx, wz, yaw_deg, pc, lz_, gy + 1.32, gy + 2.48, pw, "CabinWallDE", facing=face, out=0.004)
            # interior floor strip + bench base
            _panel(scene, wx, wz, yaw_deg, pc, lz_, gy + 1.38, gy + 1.50, pw, "CabinFloorDE", facing=face, out=0.006)
            # rows of seat backs + separate headrests (dark silhouettes on light wall)
            ns_seat = max(2, int(round(pw / 0.82)))
            for q in range(ns_seat):
                sx = pc + (q - (ns_seat - 1) * 0.5) * (pw / max(1, ns_seat))
                _panel(scene, wx, wz, yaw_deg, sx, lz_, gy + 1.50, gy + 1.84, 0.44, "CabinSeatDE", facing=face, out=0.008)
                _panel(scene, wx, wz, yaw_deg, sx, lz_, gy + 1.84, gy + 1.97, 0.23, "CabinSeatDE", facing=face, out=0.009)
                # slim seat gap / armrest highlight
                _panel(scene, wx, wz, yaw_deg, sx + 0.25, lz_, gy + 1.50, gy + 1.74, 0.045, "CabinWallDE", facing=face, out=0.008)
            # interior vertical stanchion poles + overhead handrail + ceiling light strip
            for q in range(max(2, int(round(pw / 1.55)))):
                sx = pc + (q - (max(2, int(round(pw / 1.55))) - 1) * 0.5) * 0.82
                _panel(scene, wx, wz, yaw_deg, sx, lz_, gy + 1.50, gy + 2.36, 0.040, "BusRoofGreyDE", facing=face, out=0.010)
            _panel(scene, wx, wz, yaw_deg, pc, lz_, gy + 2.02, gy + 2.06, pw, "BusRoofGreyDE", facing=face, out=0.011)
            _panel(scene, wx, wz, yaw_deg, pc, lz_, gy + 2.31, gy + 2.37, pw * 0.86, "LampGlowWarmDE", facing=face, out=0.011)
            # translucent BLEND glazing: tinted lower pane + sky-reflecting upper pane
            _panel(scene, wx, wz, yaw_deg, pc, lz_, gy + 1.38, gy + 2.12, pw, "VehGlassSmokeDE", facing=face, out=0.018)
            _panel(scene, wx, wz, yaw_deg, pc, lz_, gy + 2.12, gy + 2.44, pw, "VehGlassBlueDE", facing=face, out=0.020)
            # bright sky-reflection crown band + diagonal specular streaks proud of the glass
            _panel(scene, wx, wz, yaw_deg, pc, lz_, gy + 2.35, gy + 2.44, pw, "TramGlassSkyDE", facing=face, out=0.024)
            _streak_panel(scene, wx, wz, yaw_deg, pc - pw * 0.18, lz_, gy + 1.44, gy + 2.42, 0.24, 0.34, "TramGlassSkyDE", facing=face, out=0.026)
            _streak_panel(scene, wx, wz, yaw_deg, pc + pw * 0.16, lz_, gy + 1.50, gy + 2.40, 0.12, 0.22, "TramGlassReflectDE", facing=face, out=0.025)
            # finered mullion grid: two slim vertical mullions per pane + horizontal transom
            for mf in (-0.25, 0.25):
                _panel(scene, wx, wz, yaw_deg, pc + pw * mf, lz_, gy + 1.36, gy + 2.46, 0.048, "BusRoofGreyDE", facing=face, out=0.030)
            # horizontal glass waist transom
            _panel(scene, wx, wz, yaw_deg, pc, lz_, gy + 2.10, gy + 2.15, pw, "BusRoofGreyDE", facing=face, out=0.030)
        # pillars between panes (white narrow strips slightly proud)
        for px_ in (-L * 0.26, -L * 0.12, L * 0.02, L * 0.16):
            _panel(scene, wx, wz, yaw_deg, px_, lz_, gy + 1.34, gy + 2.48, 0.09, "BusRoofGreyDE", facing=face, out=0.035)
        # doors (right side = facing -1, two double doors) recessed glass + jambs + step
        if face < 0:
            for dx_ in (-L * 0.30, L * 0.13):
                _panel(scene, wx, wz, yaw_deg, dx_, lz_, gy + 0.52, gy + 2.40, 1.25, "NVV_DarkTrimDE", facing=face, out=0.034)
                _panel(scene, wx, wz, yaw_deg, dx_, lz_, gy + 0.58, gy + 2.12, 1.13, "VehGlassSmokeDE", facing=face, out=0.040)
                _panel(scene, wx, wz, yaw_deg, dx_, lz_, gy + 2.12, gy + 2.36, 1.13, "VehGlassBlueDE", facing=face, out=0.041)
                _panel(scene, wx, wz, yaw_deg, dx_, lz_, gy + 2.26, gy + 2.36, 1.13, "TramGlassSkyDE", facing=face, out=0.043)
                _streak_panel(scene, wx, wz, yaw_deg, dx_ - 0.18, lz_, gy + 1.46, gy + 2.34, 0.20, 0.26, "TramGlassSkyDE", facing=face, out=0.044)
                # door step + interior floor edge behind glass
                _panel(scene, wx, wz, yaw_deg, dx_, lz_, gy + 0.56, gy + 0.72, 1.11, "CabinFloorDE", facing=face, out=0.037)
                for jx in (-0.60, 0.60):
                    _panel(scene, wx, wz, yaw_deg, dx_ + jx, lz_, gy + 0.50, gy + 2.46, 0.08, "NVV_DarkTrimDE", facing=face, out=0.046)
                _panel(scene, wx, wz, yaw_deg, dx_, lz_, gy + 2.40, gy + 2.50, 1.31, "BusRoofGreyDE", facing=face, out=0.046)
                # center leaf split + kickplate step
                _panel(scene, wx, wz, yaw_deg, dx_, lz_, gy + 0.58, gy + 2.36, 0.045, "NVV_DarkTrimDE", facing=face, out=0.048)
                _panel(scene, wx, wz, yaw_deg, dx_, lz_, gy + 0.44, gy + 0.56, 1.20, "BusRoofGreyDE", facing=face, out=0.046)
        # green roof-edge stripe under windows
        _panel(scene, wx, wz, yaw_deg, 0.0, lz_, gy + 2.80, gy + 2.94, L * 0.92, "NVV_GreenDE", facing=face, out=0.032)
        # side destination rollsign strip + NVV logo plate
        if skey:
            _panel(scene, wx, wz, yaw_deg, -L * 0.08, lz_, gy + 2.55, gy + 2.88, 1.45, skey, facing=face, out=0.040)
        if lkey and face > 0:
            _panel(scene, wx, wz, yaw_deg, L * 0.30, lz_, gy + 1.42, gy + 1.86, 1.30, lkey, facing=face, out=0.044)
        elif lkey:
            _panel(scene, wx, wz, yaw_deg, -L * 0.40, lz_, gy + 1.42, gy + 1.86, 1.30, lkey, facing=face, out=0.044)
    # roof pod (AC / CNG covers) + front/rear roof curve block
    _box_oriented(scene, wx, wz, yaw_deg, -L * 0.26, L * 0.12, -W * 0.30, W * 0.30, body1, body1 + 0.26, "BusRoofGreyDE")
    _box_oriented(scene, wx, wz, yaw_deg, L * 0.24, L * 0.42, -W * 0.30, W * 0.30, body1, body1 + 0.16, "BusRoofGreyDE")

    def front_pt(lz, y, extra=0.038):
        return (wx + (L * 0.5 + extra) * ca + lz * nx, y, wz + (L * 0.5 + extra) * sa + lz * nz)
    ptsf = [front_pt(-1.0, gy + 2.52), front_pt(1.0, gy + 2.52), front_pt(1.0, gy + 2.94), front_pt(-1.0, gy + 2.94)]
    _emit_quad(scene, ptsf, skey or "TramGlassDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    # Cycle 9: LIGHT cockpit backing + dark dashboard, steering wheel, driver seat & stairs
    # silhouettes sit BEHIND the translucent BLEND windscreen (warm ceiling lamp above).
    def front_rect(lz0, lz1, y0, y1, extra):
        return [front_pt(lz0, y0, extra), front_pt(lz1, y0, extra), front_pt(lz1, y1, extra), front_pt(lz0, y1, extra)]
    _emit_quad(scene, front_rect(-W * 0.44, W * 0.44, gy + 1.35, gy + 2.46, 0.030), "CabinWallDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, front_rect(-W * 0.40, W * 0.40, gy + 1.35, gy + 1.58, 0.032), "CabinFloorDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    # dark dashboard cowl across the lower windscreen + instrument binnacle
    _emit_quad(scene, front_rect(-W * 0.36, W * 0.08, gy + 1.56, gy + 1.76, 0.033), "CabinDashDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    # driver seat back + headrest (left driver position) and steering wheel ring + column
    _emit_quad(scene, front_rect(-W * 0.30, -W * 0.15, gy + 1.55, gy + 2.04, 0.034), "CabinSeatDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, front_rect(-W * 0.27, -W * 0.18, gy + 2.02, gy + 2.16, 0.035), "CabinSeatDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, front_rect(-W * 0.29, -W * 0.16, gy + 1.80, gy + 1.94, 0.039), "CabinDashDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, front_rect(-W * 0.245, -W * 0.205, gy + 1.76, gy + 1.98, 0.039), "CabinDashDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    # centre stanchion pole + fare box + valance light strip segments
    _emit_quad(scene, front_rect(W * 0.13, W * 0.19, gy + 1.44, gy + 2.26, 0.034), "BusRoofGreyDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, front_rect(W * 0.02, W * 0.12, gy + 1.44, gy + 1.74, 0.034), "CabinSeatDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, front_rect(-W * 0.38, W * 0.38, gy + 2.34, gy + 2.40, 0.034), "LampGlowWarmDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    # translucent windscreen: smoke lower pane + sky-blue upper pane (alpha 0.42/0.34)
    pts_ws = [front_pt(-W * 0.44, gy + 1.35), front_pt(W * 0.44, gy + 1.35), front_pt(W * 0.44, gy + 2.10), front_pt(-W * 0.44, gy + 2.10)]
    _emit_quad(scene, pts_ws, "VehGlassSmokeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    pts_ws2 = [front_pt(-W * 0.44, gy + 2.10), front_pt(W * 0.44, gy + 2.10), front_pt(W * 0.44, gy + 2.46), front_pt(-W * 0.44, gy + 2.46)]
    _emit_quad(scene, pts_ws2, "VehGlassBlueDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    # slim wiper blades + A-pillar mullions proud of the windscreen
    for wx_ in (-W * 0.16, W * 0.10):
        pw0 = [front_pt(wx_ - 0.03, gy + 1.44, 0.043), front_pt(wx_ + 0.01, gy + 1.44, 0.043),
               front_pt(wx_ + 0.13, gy + 2.00, 0.043), front_pt(wx_ + 0.09, gy + 2.00, 0.043)]
        _emit_quad(scene, pw0, "NVV_DarkTrimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    for wf in (-W * 0.44, 0.0, W * 0.44):
        pwm = [front_pt(wf - 0.035, gy + 1.36, 0.042), front_pt(wf + 0.035, gy + 1.36, 0.042),
               front_pt(wf + 0.035, gy + 2.46, 0.042), front_pt(wf - 0.035, gy + 2.46, 0.042)]
        _emit_quad(scene, pwm, "NVV_DarkTrimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    pts_ws3 = [front_pt(-W * 0.38, gy + 2.32, 0.045), front_pt(W * 0.16, gy + 2.32, 0.045), front_pt(W * 0.16, gy + 2.45, 0.045), front_pt(-W * 0.38, gy + 2.45, 0.045)]
    _emit_quad(scene, pts_ws3, "TramGlassSkyDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    pts_ws4 = [front_pt(-W * 0.30, gy + 2.14, 0.046), front_pt(-W * 0.05, gy + 2.14, 0.046), front_pt(W * 0.06, gy + 2.44, 0.046), front_pt(-W * 0.19, gy + 2.44, 0.046)]
    _emit_quad(scene, pts_ws4, "TramGlassSkyDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    if lkey:
        p_lg = [front_pt(-W * 0.22, gy + 0.78), front_pt(W * 0.22, gy + 0.78), front_pt(W * 0.22, gy + 1.16), front_pt(-W * 0.22, gy + 1.16)]
        _emit_quad(scene, p_lg, lkey, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))

    def rear_pt(lz, y, extra=0.038):
        return (wx - (L * 0.5 + extra) * ca + lz * nx, y, wz - (L * 0.5 + extra) * sa + lz * nz)
    def rear_rect(lz0, lz1, y0, y1, extra):
        return [rear_pt(lz0, y0, extra), rear_pt(lz1, y0, extra), rear_pt(lz1, y1, extra), rear_pt(lz0, y1, extra)]
    _emit_quad(scene, rear_rect(W * 0.42, -W * 0.42, gy + 1.45, gy + 2.42, 0.030), "CabinWallDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    _emit_quad(scene, rear_rect(W * 0.38, -W * 0.38, gy + 1.48, gy + 1.68, 0.032), "CabinFloorDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    for q in range(3):
        sx_ = (q - 1) * W * 0.20
        _emit_quad(scene, rear_rect(sx_ + 0.24, sx_ - 0.24, gy + 1.62, gy + 1.98, 0.033), "CabinSeatDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    _emit_quad(scene, rear_rect(W * 0.36, -W * 0.36, gy + 2.30, gy + 2.36, 0.033), "LampGlowWarmDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    pts_rw = [rear_pt(W * 0.42, gy + 1.45), rear_pt(-W * 0.42, gy + 1.45), rear_pt(-W * 0.42, gy + 2.42), rear_pt(W * 0.42, gy + 2.42)]
    _emit_quad(scene, pts_rw, "VehGlassSmokeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    pts_rw2 = [rear_pt(W * 0.42, gy + 2.10, 0.038), rear_pt(-W * 0.42, gy + 2.10, 0.038), rear_pt(-W * 0.42, gy + 2.42, 0.038), rear_pt(W * 0.42, gy + 2.42, 0.038)]
    _emit_quad(scene, pts_rw2, "VehGlassBlueDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    pts_rw3 = [rear_pt(W * 0.38, gy + 2.28, 0.046), rear_pt(-W * 0.38, gy + 2.28, 0.046), rear_pt(-W * 0.38, gy + 2.42, 0.046), rear_pt(W * 0.38, gy + 2.42, 0.046)]
    _emit_quad(scene, pts_rw3, "TramGlassSkyDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    if skey:
        pts_rd = [rear_pt(0.72, gy + 2.52), rear_pt(-0.72, gy + 2.52), rear_pt(-0.72, gy + 2.86), rear_pt(0.72, gy + 2.86)]
        _emit_quad(scene, pts_rd, skey, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    # front grille band + dark lens surrounds + headlight/indicator lenses; rear light surrounds
    p_gr = [front_pt(-W * 0.24, gy + 0.70), front_pt(W * 0.24, gy + 0.70), front_pt(W * 0.24, gy + 0.98), front_pt(-W * 0.24, gy + 0.98)]
    _emit_quad(scene, p_gr, "NVV_DarkTrimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    for sgn in (-1.0, 1.0):
        for lz_ in (-W * 0.32, W * 0.32):
            if sgn > 0:
                p_sur = [front_pt(lz_ - 0.20, gy + 0.69, 0.024), front_pt(lz_ + 0.20, gy + 0.69, 0.024),
                         front_pt(lz_ + 0.20, gy + 0.95, 0.024), front_pt(lz_ - 0.20, gy + 0.95, 0.024)]
                _emit_quad(scene, p_sur, "NVV_DarkTrimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
                p_h = [front_pt(lz_ - 0.17, gy + 0.74, 0.040), front_pt(lz_ + 0.17, gy + 0.74, 0.040),
                       front_pt(lz_ + 0.17, gy + 0.92, 0.040), front_pt(lz_ - 0.17, gy + 0.92, 0.040)]
                _emit_quad(scene, p_h, "HeadlightWhiteDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
                p_l = [front_pt(lz_ - 0.12, gy + 0.74, 0.046), front_pt(lz_ + 0.12, gy + 0.74, 0.046),
                       front_pt(lz_ + 0.12, gy + 0.80, 0.046), front_pt(lz_ - 0.12, gy + 0.80, 0.046)]
                _emit_quad(scene, p_l, "SignalAmberDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
                p_t = [front_pt(lz_ - 0.11, gy + 1.00), front_pt(lz_ + 0.11, gy + 1.00), front_pt(lz_ + 0.11, gy + 1.14), front_pt(lz_ - 0.11, gy + 1.14)]
                _emit_quad(scene, p_t, "SignalAmberDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
            else:
                p_sur = [rear_pt(lz_ - 0.18, gy + 0.91, 0.024), rear_pt(lz_ + 0.18, gy + 0.91, 0.024),
                         rear_pt(lz_ + 0.18, gy + 1.39, 0.024), rear_pt(lz_ - 0.18, gy + 1.39, 0.024)]
                _emit_quad(scene, p_sur, "NVV_DarkTrimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
                p_t = [rear_pt(lz_ - 0.15, gy + 0.95, 0.040), rear_pt(lz_ + 0.15, gy + 0.95, 0.040),
                       rear_pt(lz_ + 0.15, gy + 1.35, 0.040), rear_pt(lz_ - 0.15, gy + 1.35, 0.040)]
                _emit_quad(scene, p_t, "SignalRedDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
                p_t2 = [rear_pt(lz_ - 0.15, gy + 0.96, 0.046), rear_pt(lz_ + 0.15, gy + 0.96, 0.046),
                        rear_pt(lz_ + 0.15, gy + 1.06, 0.046), rear_pt(lz_ - 0.15, gy + 1.06, 0.046)]
                _emit_quad(scene, p_t2, "SignalAmberDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    # bumpers dark
    _box_oriented(scene, wx, wz, yaw_deg, L * 0.5, L * 0.5 + 0.08, -W * 0.47, W * 0.47, gy + 0.32, gy + 0.66, "plinth_dark_de")
    _box_oriented(scene, wx, wz, yaw_deg, -L * 0.5 - 0.08, -L * 0.5, -W * 0.47, W * 0.47, gy + 0.32, gy + 0.66, "plinth_dark_de")
    # side mirror arms (front)
    for face in (-1.0, 1.0):
        mx_ = wx + (L * 0.47) * ca + face * (W * 0.5 + 0.22) * nx
        mz_ = wz + (L * 0.47) * sa + face * (W * 0.5 + 0.22) * nz
        add_world_box(scene, mx_ - 0.08, gy + 2.05, mz_ - 0.08, mx_ + 0.08, gy + 2.36, mz_ + 0.08, "plinth_dark_de", skip_bottom=False)
    # wheel arches + 8-gon wheels (2 axles, 4 corners)
    wr = 0.48
    for wlx in (L * 0.30, -L * 0.28):
        for side in (-1.0, 1.0):
            # Cycle 8: dark wheel-well recess + rounded 7-segment arch lip proud of the skirt,
            # with the 8-gon tire/rim disc seated flush just outside the body side (was hidden).
            _box_oriented(scene, wx, wz, yaw_deg, wlx - wr * 1.02, wlx + wr * 1.02, side * (W * 0.42), side * (W * 0.495), gy + 0.24, gy + wr * 1.92, "plinth_dark_de")
            _wheel_arch_ring(scene, wx, wz, yaw_deg, wlx, side, gy + wr, wr, W * 0.5 + 0.030, "plinth_dark_de")
            _wheel_disc(scene, wx, wz, yaw_deg, wlx, side, wr, gy + wr, W * 0.5 + 0.050, hub_frac=0.46, segs=8)
    scene.prop_anchors.append({
        "kind": "nvv_bus", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy + 0.03, 3), "anchor_y": round(gy, 3), "bottom_y": round(gy, 3), "embed_m": 0.0,
    })
    return True


def scene_wz(scene, wx, wz, yaw_deg, lx, lz):
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    return (wx + lx * ca + lz * (-sa), wz + lx * sa + lz * ca)


def add_kvg_tram(scene, wx, wz, yaw_deg, line="4", dest="DRUSELTAL", length=20.9, width=2.12):
    """Cycle 5 KVG Kassel articulated low-floor tram: white/green/blue KVG livery,
    3 modules with bellows, split dark + reflection glass band with mullions and
    seat-headrest silhouettes, recessed doors with jambs, front/side/rear destination
    displays + KVG logo plates, pantograph, roof HVAC pods, 8-gon bogie wheels."""
    L, W = length, width
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    nx, nz = -sa, ca
    gvals = []
    for lx in (-L * 0.48, -L * 0.24, 0.0, L * 0.24, L * 0.48):
        for lz in (-W * 0.45, 0.0, W * 0.45):
            gvals.append(sample_ground_y(scene.fsb, wx + lx * ca + lz * nx, wz + lx * sa + lz * nz))
    gy = min(gvals) - 0.02
    body0, body1 = gy + 0.30, gy + 3.22
    m_front = (L * 0.135, L * 0.5)
    m_mid = (-L * 0.145, L * 0.115)
    m_rear = (-L * 0.5, -L * 0.165)
    for (x0, x1) in (m_rear, m_mid, m_front):
        _box_oriented(scene, wx, wz, yaw_deg, x0, x1, -W * 0.5, W * 0.5, gy + 1.28, body1, "NVV_WhiteDE")
        _box_oriented(scene, wx, wz, yaw_deg, x0 + 0.02, x1 - 0.02, -W * 0.5, W * 0.5, gy + 0.30, gy + 1.06, "NVV_WhiteDE")
        _box_oriented(scene, wx, wz, yaw_deg, x0 + 0.03, x1 - 0.03, -W * 0.5 - 0.025, W * 0.5 + 0.025, gy + 0.62, gy + 0.92, "NVV_GreenDE")
        _box_oriented(scene, wx, wz, yaw_deg, x0 + 0.03, x1 - 0.03, -W * 0.5 - 0.028, W * 0.5 + 0.028, gy + 0.96, gy + 1.10, "NVV_BlueDE")
    # bellows between modules (dark ribbed)
    for (bx0, bx1) in ((L * 0.115, L * 0.135), (-L * 0.165, -L * 0.145)):
        _box_oriented(scene, wx, wz, yaw_deg, bx0, bx1, -W * 0.46, W * 0.46, gy + 0.44, body1 - 0.07, "plinth_dark_de")
    skey = _veh_sign(scene, f"LINIE {line} {dest}", (18, 22, 28), (255, 196, 28))
    lkey = _veh_sign(scene, "KVG", (0, 108, 60), (248, 248, 248))
    for (x0, x1) in (m_rear, m_mid, m_front):
        for face in (-1.0, 1.0):
            lz_ = face * (W * 0.5 + 0.025)
            xc = 0.5 * (x0 + x1)
            ww_p = (x1 - x0) * 0.86
            # Cycle 9: LIGHT cabin wall + dark 3D seat backs, headrests, stanchion poles,
            # handrail and warm ceiling lights BEHIND true translucent BLEND glazing.
            _panel(scene, wx, wz, yaw_deg, xc, lz_, gy + 1.46, gy + 2.68, ww_p, "CabinWallDE", facing=face, out=0.004)
            _panel(scene, wx, wz, yaw_deg, xc, lz_, gy + 1.52, gy + 1.64, ww_p, "CabinFloorDE", facing=face, out=0.006)
            ns_seat = max(3, int(round(ww_p / 0.80)))
            for q in range(ns_seat):
                sx = xc + (q - (ns_seat - 1) * 0.5) * (ww_p / max(1, ns_seat))
                _panel(scene, wx, wz, yaw_deg, sx, lz_, gy + 1.64, gy + 2.00, 0.40, "CabinSeatDE", facing=face, out=0.008)
                _panel(scene, wx, wz, yaw_deg, sx, lz_, gy + 2.00, gy + 2.13, 0.22, "CabinSeatDE", facing=face, out=0.009)
                _panel(scene, wx, wz, yaw_deg, sx + 0.235, lz_, gy + 1.64, gy + 1.88, 0.042, "CabinWallDE", facing=face, out=0.008)
            for q in range(max(2, int(round(ww_p / 1.55)))):
                sx = xc + (q - (max(2, int(round(ww_p / 1.55))) - 1) * 0.5) * 0.80
                _panel(scene, wx, wz, yaw_deg, sx, lz_, gy + 1.64, gy + 2.50, 0.040, "BusRoofGreyDE", facing=face, out=0.010)
            _panel(scene, wx, wz, yaw_deg, xc, lz_, gy + 2.14, gy + 2.18, ww_p, "BusRoofGreyDE", facing=face, out=0.011)
            _panel(scene, wx, wz, yaw_deg, xc, lz_, gy + 2.48, gy + 2.54, ww_p * 0.86, "LampGlowWarmDE", facing=face, out=0.011)
            _panel(scene, wx, wz, yaw_deg, xc, lz_, gy + 1.52, gy + 2.24, ww_p, "VehGlassSmokeDE", facing=face, out=0.018)
            _panel(scene, wx, wz, yaw_deg, xc, lz_, gy + 2.24, gy + 2.62, ww_p, "VehGlassBlueDE", facing=face, out=0.020)
            # bright sky-reflection crown band + diagonal reflection streaks proud of the glass
            _panel(scene, wx, wz, yaw_deg, xc, lz_, gy + 2.51, gy + 2.62, ww_p, "TramGlassSkyDE", facing=face, out=0.024)
            _streak_panel(scene, wx, wz, yaw_deg, xc - ww_p * 0.17, lz_, gy + 1.58, gy + 2.60, 0.24, 0.34, "TramGlassSkyDE", facing=face, out=0.026)
            _streak_panel(scene, wx, wz, yaw_deg, xc + ww_p * 0.18, lz_, gy + 1.64, gy + 2.58, 0.12, 0.22, "TramGlassReflectDE", facing=face, out=0.025)
            # waist rail / rubber gasket strip between panes
            _panel(scene, wx, wz, yaw_deg, xc, lz_, gy + 2.22, gy + 2.27, ww_p, "NVV_WhiteDE", facing=face, out=0.029)
            # mullion grid: slim vertical sub-mullions spanning the full glass band
            nseg_m = max(2, int(round((x1 - x0) / 1.9)))
            for k in range(nseg_m):
                mx_ = x0 + (x1 - x0) * (k + 0.5) / nseg_m
                _panel(scene, wx, wz, yaw_deg, mx_, lz_, gy + 1.50, gy + 2.66, 0.046, "BusRoofGreyDE", facing=face, out=0.030)
            # green roof-line accent above windows
            _panel(scene, wx, wz, yaw_deg, xc, lz_, gy + 2.82, gy + 2.98, (x1 - x0) * 0.94, "NVV_GreenDE", facing=face, out=0.03)
            # pillar strips
            nseg = max(2, int(round((x1 - x0) / 1.9)))
            for k in range(1, nseg):
                px_ = x0 + (x1 - x0) * k / nseg
                _panel(scene, wx, wz, yaw_deg, px_, lz_, gy + 1.50, gy + 2.66, 0.082, "NVV_WhiteDE", facing=face, out=0.034)
            # doors on the right (-z) side: recessed double doors with jambs + step
            if face < 0:
                for frac in ((0.28, 0.62) if x0 < 0 and x1 > 0 else ((0.5,) if x0 > -L * 0.2 else (0.55,))):
                    px_ = x0 + (x1 - x0) * frac
                    _panel(scene, wx, wz, yaw_deg, px_, lz_, gy + 0.48, gy + 2.62, 1.26, "NVV_DarkTrimDE", facing=face, out=0.036)
                    _panel(scene, wx, wz, yaw_deg, px_, lz_, gy + 1.54, gy + 2.24, 1.14, "VehGlassSmokeDE", facing=face, out=0.042)
                    _panel(scene, wx, wz, yaw_deg, px_, lz_, gy + 2.24, gy + 2.58, 1.14, "VehGlassBlueDE", facing=face, out=0.043)
                    _panel(scene, wx, wz, yaw_deg, px_, lz_, gy + 2.44, gy + 2.58, 1.14, "TramGlassSkyDE", facing=face, out=0.045)
                    _streak_panel(scene, wx, wz, yaw_deg, px_ - 0.20, lz_, gy + 1.60, gy + 2.56, 0.20, 0.26, "TramGlassSkyDE", facing=face, out=0.046)
                    _panel(scene, wx, wz, yaw_deg, px_, lz_, gy + 0.54, gy + 0.70, 1.12, "CabinFloorDE", facing=face, out=0.039)
                    for jx in (-0.60, 0.60):
                        _panel(scene, wx, wz, yaw_deg, px_ + jx, lz_, gy + 0.48, gy + 2.66, 0.075, "NVV_DarkTrimDE", facing=face, out=0.047)
                    _panel(scene, wx, wz, yaw_deg, px_, lz_, gy + 2.58, gy + 2.68, 1.30, "NVV_WhiteDE", facing=face, out=0.046)
                    _panel(scene, wx, wz, yaw_deg, px_, lz_, gy + 0.42, gy + 0.54, 1.22, "BusRoofGreyDE", facing=face, out=0.044)
            # side destination rollsign + KVG logo near module ends
            if skey and ((face > 0 and x0 < 0 < x1) or (face < 0 and x0 > 0)):
                _panel(scene, wx, wz, yaw_deg, xc, lz_, gy + 2.68, gy + 2.92, min(2.15, (x1 - x0) * 0.52), skey, facing=face, out=0.038)
            if lkey and ((face > 0 and x0 > 0) or (face < 0 and x1 < 0)):
                _panel(scene, wx, wz, yaw_deg, xc + (0.35 if face > 0 else -0.35), lz_, gy + 1.14, gy + 1.46, 1.05, lkey, facing=face, out=0.042)

    def fpt(lz, y, extra=0.038):
        return (wx + (L * 0.5 + extra) * ca + lz * nx, y, wz + (L * 0.5 + extra) * sa + lz * nz)
    _emit_quad(scene, [fpt(-1.0, gy + 2.66), fpt(1.0, gy + 2.66), fpt(1.0, gy + 3.06), fpt(-1.0, gy + 3.06)],
               skey or "TramGlassDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    def ftrect(lz0, lz1, y0, y1, extra):
        return [fpt(lz0, y0, extra), fpt(lz1, y0, extra), fpt(lz1, y1, extra), fpt(lz0, y1, extra)]
    _emit_quad(scene, ftrect(-W * 0.44, W * 0.44, gy + 1.34, gy + 2.58, 0.030), "CabinWallDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, ftrect(-W * 0.38, W * 0.38, gy + 1.34, gy + 1.56, 0.032), "CabinFloorDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    # dark dashboard cowl, driver seat back + headrest, steering wheel ring, stanchion + lamp
    _emit_quad(scene, ftrect(-W * 0.35, W * 0.06, gy + 1.54, gy + 1.74, 0.033), "CabinDashDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, ftrect(-W * 0.29, -W * 0.14, gy + 1.54, gy + 2.02, 0.034), "CabinSeatDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, ftrect(-W * 0.26, -W * 0.17, gy + 2.00, gy + 2.15, 0.035), "CabinSeatDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, ftrect(-W * 0.28, -W * 0.15, gy + 1.78, gy + 1.92, 0.039), "CabinDashDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, ftrect(-W * 0.235, -W * 0.195, gy + 1.74, gy + 1.96, 0.039), "CabinDashDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, ftrect(W * 0.13, W * 0.18, gy + 1.42, gy + 2.30, 0.034), "BusRoofGreyDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, ftrect(-W * 0.38, W * 0.38, gy + 2.44, gy + 2.50, 0.034), "LampGlowWarmDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, [fpt(-W * 0.44, gy + 1.34), fpt(W * 0.44, gy + 1.34), fpt(W * 0.44, gy + 2.04), fpt(-W * 0.44, gy + 2.04)],
               "VehGlassSmokeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, [fpt(-W * 0.44, gy + 2.04), fpt(W * 0.44, gy + 2.04), fpt(W * 0.44, gy + 2.58), fpt(-W * 0.44, gy + 2.58)],
               "VehGlassBlueDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    # wiper blades + centre mullion + A-pillar frame strips proud of the windscreen
    for wx_ in (-W * 0.17, W * 0.08):
        pw0 = [fpt(wx_ - 0.03, gy + 1.44, 0.043), fpt(wx_ + 0.01, gy + 1.44, 0.043),
               fpt(wx_ + 0.12, gy + 2.02, 0.043), fpt(wx_ + 0.08, gy + 2.02, 0.043)]
        _emit_quad(scene, pw0, "NVV_DarkTrimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    for wf in (-W * 0.44, 0.0, W * 0.44):
        pwm = [fpt(wf - 0.035, gy + 1.35, 0.042), fpt(wf + 0.035, gy + 1.35, 0.042),
               fpt(wf + 0.035, gy + 2.58, 0.042), fpt(wf - 0.035, gy + 2.58, 0.042)]
        _emit_quad(scene, pwm, "NVV_DarkTrimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, [fpt(-W * 0.38, gy + 2.40, 0.045), fpt(W * 0.16, gy + 2.40, 0.045), fpt(W * 0.16, gy + 2.56, 0.045), fpt(-W * 0.38, gy + 2.56, 0.045)],
               "TramGlassSkyDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    _emit_quad(scene, [fpt(-W * 0.30, gy + 2.10, 0.046), fpt(-W * 0.06, gy + 2.10, 0.046), fpt(W * 0.06, gy + 2.54, 0.046), fpt(-W * 0.18, gy + 2.54, 0.046)],
               "TramGlassSkyDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    if lkey:
        _emit_quad(scene, [fpt(-W * 0.20, gy + 0.60), fpt(W * 0.20, gy + 0.60), fpt(W * 0.20, gy + 0.92), fpt(-W * 0.20, gy + 0.92)],
                   lkey, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    # dark splitter/grille band between the headlamps
    _emit_quad(scene, [fpt(-W * 0.22, gy + 0.76), fpt(W * 0.22, gy + 0.76), fpt(W * 0.22, gy + 0.98), fpt(-W * 0.22, gy + 0.98)],
               "NVV_DarkTrimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
    for lz_ in (-W * 0.32, W * 0.32):
        _emit_quad(scene, [fpt(lz_ - 0.19, gy + 0.74, 0.024), fpt(lz_ + 0.19, gy + 0.74, 0.024),
                           fpt(lz_ + 0.19, gy + 1.02, 0.024), fpt(lz_ - 0.19, gy + 1.02, 0.024)],
                   "NVV_DarkTrimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
        _emit_quad(scene, [fpt(lz_ - 0.16, gy + 0.78, 0.030), fpt(lz_ + 0.16, gy + 0.78, 0.030),
                           fpt(lz_ + 0.16, gy + 0.98, 0.030), fpt(lz_ - 0.16, gy + 0.98, 0.030)],
                   "HeadlightWhiteDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))
        _emit_quad(scene, [fpt(lz_ - 0.13, gy + 0.78, 0.036), fpt(lz_ + 0.13, gy + 0.78, 0.036),
                           fpt(lz_ + 0.13, gy + 0.84, 0.036), fpt(lz_ - 0.13, gy + 0.84, 0.036)],
                   "SignalAmberDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(ca, 0.0, sa))

    def rpt(lz, y, extra=0.038):
        return (wx - (L * 0.5 + extra) * ca + lz * nx, y, wz - (L * 0.5 + extra) * sa + lz * nz)
    def rtrect(lz0, lz1, y0, y1, extra):
        return [rpt(lz0, y0, extra), rpt(lz1, y0, extra), rpt(lz1, y1, extra), rpt(lz0, y1, extra)]
    _emit_quad(scene, rtrect(W * 0.42, -W * 0.42, gy + 1.45, gy + 2.55, 0.030), "CabinWallDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    _emit_quad(scene, rtrect(W * 0.38, -W * 0.38, gy + 1.48, gy + 1.68, 0.032), "CabinFloorDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    for q in range(3):
        sx_ = (q - 1) * W * 0.20
        _emit_quad(scene, rtrect(sx_ + 0.23, sx_ - 0.23, gy + 1.62, gy + 2.00, 0.033), "CabinSeatDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    _emit_quad(scene, rtrect(W * 0.36, -W * 0.36, gy + 2.42, gy + 2.48, 0.033), "LampGlowWarmDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    _emit_quad(scene, [rpt(W * 0.42, gy + 1.45), rpt(-W * 0.42, gy + 1.45), rpt(-W * 0.42, gy + 2.10), rpt(W * 0.42, gy + 2.10)],
               "VehGlassSmokeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    _emit_quad(scene, [rpt(W * 0.42, gy + 2.10), rpt(-W * 0.42, gy + 2.10), rpt(-W * 0.42, gy + 2.55), rpt(W * 0.42, gy + 2.55)],
               "VehGlassBlueDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    _emit_quad(scene, [rpt(W * 0.38, gy + 2.40, 0.042), rpt(-W * 0.38, gy + 2.40, 0.042), rpt(-W * 0.38, gy + 2.55, 0.042), rpt(W * 0.38, gy + 2.55, 0.042)],
               "TramGlassSkyDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    if skey:
        _emit_quad(scene, [rpt(0.75, gy + 2.66), rpt(-0.75, gy + 2.66), rpt(-0.75, gy + 3.00), rpt(0.75, gy + 3.00)],
                   skey, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    for lz_ in (-W * 0.32, W * 0.32):
        _emit_quad(scene, [rpt(lz_ - 0.18, gy + 0.92, 0.024), rpt(lz_ + 0.18, gy + 0.92, 0.024),
                           rpt(lz_ + 0.18, gy + 1.38, 0.024), rpt(lz_ - 0.18, gy + 1.38, 0.024)],
                   "NVV_DarkTrimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
        _emit_quad(scene, [rpt(lz_ - 0.14, gy + 0.96, 0.030), rpt(lz_ + 0.14, gy + 0.96, 0.030),
                           rpt(lz_ + 0.14, gy + 1.32, 0.030), rpt(lz_ - 0.14, gy + 1.32, 0.030)],
                   "SignalRedDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
        _emit_quad(scene, [rpt(lz_ - 0.14, gy + 0.96, 0.036), rpt(lz_ + 0.14, gy + 0.96, 0.036),
                           rpt(lz_ + 0.14, gy + 1.04, 0.036), rpt(lz_ - 0.14, gy + 1.04, 0.036)],
                   "SignalAmberDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(-ca, 0.0, -sa))
    # roof equipment: HVAC pods on front/rear modules + pantograph frame on mid module
    _box_oriented(scene, wx, wz, yaw_deg, L * 0.25, L * 0.43, -W * 0.34, W * 0.34, body1, body1 + 0.24, "BusRoofGreyDE")
    _box_oriented(scene, wx, wz, yaw_deg, -L * 0.43, -L * 0.25, -W * 0.34, W * 0.34, body1, body1 + 0.24, "BusRoofGreyDE")
    _box_oriented(scene, wx, wz, yaw_deg, -L * 0.09, L * 0.06, -W * 0.28, W * 0.28, body1, body1 + 0.16, "BusRoofGreyDE")
    pb = body1 + 0.14
    for lz_ in (-0.44, 0.44):
        for lx_ in (-0.42, 0.36):
            bx_ = wx + lx_ * ca + lz_ * nx
            bz_ = wz + lx_ * sa + lz_ * nz
            add_world_cyl(scene, bx_, bz_, body1 + 0.04, pb + 0.14, 0.07, "PorchTimberDE", segs=6, cap_top=True)
    knee_x = 0.12
    knee_y = pb + 1.02
    for lz_ in (-0.22, 0.22):
        p0 = (wx + (-0.36) * ca + lz_ * nx, pb + 0.16, wz + (-0.36) * sa + lz_ * nz)
        p1 = (wx + knee_x * ca + lz_ * 0.55 * nx, knee_y, wz + knee_x * sa + lz_ * 0.55 * nz)
        p2 = (wx + (0.40) * ca + lz_ * 0.22 * nx, pb + 1.78, wz + (0.40) * sa + lz_ * 0.22 * nz)
        add_wire_segment(scene, p0[0], p0[1], p0[2], p1[0], p1[1], p1[2], "DarkMetalFrameDE", thick=0.035)
        add_wire_segment(scene, p0[0], p0[1], p0[2], p1[0], p1[1], p1[2], "DarkMetalFrameDE", thick=0.030)
        add_wire_segment(scene, p1[0], p1[1], p1[2], p2[0], p2[1], p2[2], "DarkMetalFrameDE", thick=0.030)
    cwx = wx + 0.40 * ca
    cwz = wz + 0.40 * sa
    add_oriented_bar(scene, cwx, pb + 1.80, cwz, math.radians(yaw_deg) + math.pi * 0.5, 1.50, 0.10, 0.07, "GalvSteelDE")
    # bogies with 8-gon wheels (3 bogies x 2 sides)
    for bxl in (L * 0.34, 0.0, -L * 0.34):
        for side in (-1.0, 1.0):
            _box_oriented(scene, wx, wz, yaw_deg, bxl - 0.55, bxl + 0.55, side * (W * 0.40), side * (W * 0.495), gy + 0.14, gy + 0.68, "plinth_dark_de")
            _wheel_arch_ring(scene, wx, wz, yaw_deg, bxl, side, gy + 0.34, 0.34, W * 0.5 + 0.030, "plinth_dark_de")
            _wheel_disc(scene, wx, wz, yaw_deg, bxl, side, 0.34, gy + 0.34, W * 0.5 + 0.050, hub_frac=0.48, segs=8)
    scene.prop_anchors.append({
        "kind": "kvg_tram", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy + 0.02, 3), "anchor_y": round(gy, 3), "bottom_y": round(gy, 3), "embed_m": 0.0,
    })
    return True


def add_tram_platform(scene, wx, wz, yaw_deg, length=12.0, width=2.1, name="HEGELSBERGSTRASSE"):
    """Cycle 5 raised tram stop platform: granite-edged concrete deck 0.24 m above
    terrain, tactile warning strips, NVV name board, KVG destination/timetable pylon,
    compact glass canopy shelter with bench + litter bin directly on the platform."""
    L, W = length, width
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    nx, nz = -sa, ca

    def g(x, z):
        return float(scene.fsb.surface_y(x, z, mode="max_ground"))

    def wp(lx, lz):
        return (wx + lx * ca + lz * nx, wz + lx * sa + lz * nz)

    def pt(lx, lz, y=None):
        x, z = wp(lx, lz)
        return (x, g(x, z) if y is None else y, z)
    mids = [pt(lx, 0)[1] for lx in (-L * 0.45, 0.0, L * 0.45)]
    y_top = max(mids) + 0.24
    # deck top (shared strip) + side granite skirts + tactile strips
    nsec = 4
    rows_top, rows_tac = [], []
    for i in range(nsec + 1):
        a = -L * 0.5 + L * i / nsec
        p1_ = pt(a, -W * 0.5); p2_ = pt(a, W * 0.5)
        rows_top.append([(p1_[0], y_top, p1_[2], a / 2.0, -W * 0.25), (p2_[0], y_top, p2_[2], a / 2.0, W * 0.25)])
    _emit_strip_shared(scene, rows_top, "concrete_block_de", want_n=(0.0, 1.0, 0.0), smooth=True)
    for side in (-1.0, 1.0):
        rows_side = []
        rows_t = []
        for i in range(nsec + 1):
            a = -L * 0.5 + L * i / nsec
            pa = pt(a, side * W * 0.5)
            pb = pt(a, side * (W * 0.5 - 0.14))
            rows_side.append([(pa[0], pa[1] - 0.25, pa[2], a / 2.0, 0.0), (pa[0], y_top, pa[2], a / 2.0, 0.45)])
            rows_t.append([(pb[0], y_top + 0.012, pb[2], a / 2.0, 0.0),
                           (pt(a, side * (W * 0.5 - 0.36))[0], y_top + 0.012, pt(a, side * (W * 0.5 - 0.36))[2], a / 2.0, 1.0)])
        _emit_strip_shared(scene, rows_side, "BordsteinGranitDE", want_n=(nx * side, 0.0, nz * side), smooth=False)
        _emit_strip_shared(scene, rows_t, "RM_ParkingStripeWhite", want_n=(0.0, 1.0, 0.0), smooth=True)
    for sgn in (-1.0, 1.0):
        la = sgn * L * 0.5
        pa = pt(la, -W * 0.5); pb = pt(la, W * 0.5)
        _emit_quad(scene, [(pa[0], pa[1] - 0.25, pa[2]), (pb[0], pb[1] - 0.25, pb[2]),
                           (pb[0], y_top, pb[2]), (pa[0], y_top, pa[2])],
                   "BordsteinGranitDE", out_n=(ca * sgn, 0.0, sa * sgn), uvs=[(0, 0), (2, 0), (2, 0.45), (0, 0.45)])
    # name sign board on a slim pole at +L end
    end_x, end_z = wp(L * 0.5 - 0.55, 0.70)
    add_world_cyl(scene, end_x, end_z, y_top - 0.05, y_top + 2.55, 0.035, "GalvSteelDE", segs=6, cap_top=True)
    skey = _veh_sign(scene, f"H {name}", (0, 102, 58), (248, 246, 238))
    if skey:
        for sg in (-1.0, 1.0):
            pts = [(end_x - ca * 0.95 + nx * 0.045 * sg, y_top + 2.50 + sg * 0.19, end_z - sa * 0.95 + nz * 0.045 * sg),
                   (end_x + ca * 0.95 + nx * 0.045 * sg, y_top + 2.50 + sg * 0.19, end_z + sa * 0.95 + nz * 0.045 * sg),
                   (end_x + ca * 0.95 + nx * 0.045 * sg, y_top + 2.50 - sg * 0.19, end_z + sa * 0.95 + nz * 0.045 * sg),
                   (end_x - ca * 0.95 + nx * 0.045 * sg, y_top + 2.50 - sg * 0.19, end_z - sa * 0.95 + nz * 0.045 * sg)]
            _emit_quad(scene, pts, skey, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(nx * sg, 0.0, nz * sg))
    # Cycle 6: wider glass halt canopy (4.6 x 0.9 m) between lx=-0.35..+4.25 near +z edge
    cx0_, cx1_ = -0.35, 4.25
    cz0_, cz1_ = 0.0, 0.90
    roof_y0, roof_y1 = y_top + 2.42, y_top + 2.58

    def wbox(lx0, lx1, lz0, lz1, y0, y1, mat, skip_bottom=True):
        c_ = wp(0.5 * (lx0 + lx1), 0.5 * (lz0 + lz1))
        _box_oriented(scene, c_[0], c_[1], yaw_deg, lx0 - 0.5 * (lx0 + lx1), lx1 - 0.5 * (lx0 + lx1),
                      lz0 - 0.5 * (lz0 + lz1), lz1 - 0.5 * (lz0 + lz1), y0, y1, mat, skip_bottom=skip_bottom)
    # 6 galvanized posts (4 corners + 2 mid on back wall) + 2 front return posts
    for (px_, pz_) in ((cx0_ + 0.06, cz0_ + 0.08), (cx1_ - 0.06, cz0_ + 0.08), (0.5 * (cx0_ + cx1_), cz0_ + 0.08),
                       (cx0_ + 0.06, cz1_ - 0.08), (cx1_ - 0.06, cz1_ - 0.08), (0.5 * (cx0_ + cx1_), cz1_ - 0.08)):
        wbox(px_ - 0.035, px_ + 0.035, pz_ - 0.035, pz_ + 0.035, y_top - 0.05, roof_y1, "GalvSteelDE", skip_bottom=False)
    # back glass wall (full length) + full-depth end windscreens + 0.62 m front return screens
    wbox(cx0_ + 0.06, cx1_ - 0.06, cz1_ - 0.030, cz1_ - 0.008, y_top + 0.16, roof_y0 - 0.05, "GreenhouseGlassDE", skip_bottom=True)
    for gx0, gx1, ret0, ret1 in ((cx0_ + 0.04, cx0_ + 0.066, cx0_, cx0_ + 0.66), (cx1_ - 0.066, cx1_ - 0.04, cx1_ - 0.66, cx1_)):
        wbox(gx0, gx1, cz0_ + 0.06, cz1_ - 0.04, y_top + 0.16, roof_y0 - 0.05, "GreenhouseGlassDE", skip_bottom=True)
        wbox(ret0, ret1, cz0_ + 0.010, cz0_ + 0.032, y_top + 0.16, roof_y0 - 0.05, "GreenhouseGlassDE", skip_bottom=True)
        wbox(gx0 - 0.014, gx1 + 0.014, cz0_ + 0.06, cz1_ - 0.04, y_top + 1.00, y_top + 1.07, "GalvSteelDE", skip_bottom=False)
    # back wall mullions
    for mx_ in (cx0_ + 0.07, cx0_ + (cx1_ - cx0_) / 3.0, cx0_ + 2.0 * (cx1_ - cx0_) / 3.0, cx1_ - 0.07):
        wbox(mx_ - 0.03, mx_ + 0.03, cz1_ - 0.046, cz1_ - 0.004, y_top + 0.12, roof_y0, "GalvSteelDE", skip_bottom=False)
    # roof slab, green fascia + LED soffit lighting strip under the roof
    wbox(cx0_ - 0.08, cx1_ + 0.08, cz0_ - 0.12, cz1_ + 0.06, roof_y0, roof_y1, "BusRoofGreyDE", skip_bottom=False)
    wbox(cx0_ - 0.10, cx1_ + 0.10, cz0_ - 0.14, cz0_ - 0.02, roof_y0 - 0.02, roof_y1 + 0.04, "NVV_GreenDE", skip_bottom=False)
    wbox(cx0_ + 0.45, cx1_ - 0.45, cz0_ + 0.36, cz0_ + 0.50, roof_y0 - 0.060, roof_y0 - 0.005, "HeadlightWhiteDE", skip_bottom=False)
    # illuminated timetable case + network map board on the inside face of the back wall
    wbox(0.10, 0.84, cz1_ - 0.118, cz1_ - 0.036, y_top + 1.04, y_top + 1.98, "plinth_dark_de", skip_bottom=False)
    tkey = _veh_sign(scene, "FAHRPLAN 4 + 52", (244, 242, 236), (24, 34, 52))
    if tkey:
        _panel(scene, wx, wz, yaw_deg, 0.47, cz1_ - 0.118, y_top + 1.10, y_top + 1.92, 0.66, tkey, facing=-1.0, out=0.012)
    wbox(1.20, 1.94, cz1_ - 0.090, cz1_ - 0.036, y_top + 1.12, y_top + 1.90, "GalvSteelDE", skip_bottom=False)
    mkey = _veh_sign(scene, "LINIENNETZ KASSEL NORD", (10, 84, 132), (244, 244, 240))
    if mkey:
        _panel(scene, wx, wz, yaw_deg, 1.57, cz1_ - 0.090, y_top + 1.16, y_top + 1.86, 0.66, mkey, facing=-1.0, out=0.012)
    # bench under canopy (back toward +z glass) + litter bin
    bx_, bz_ = wp(0.5 * (cx0_ + cx1_) + 0.35, 0.20)
    add_lean_bench(scene, bx_, bz_, yaw_deg, base_y=y_top + 0.02)
    rx_, rz_ = wp(cx0_ - 0.35, 0.55)
    add_litter_bin(scene, rx_, rz_, base_y=y_top + 0.02)
    # destination/time pylon at -L end (double-sided)
    px_, pz_ = wp(-L * 0.5 + 0.55, 0.58)
    add_world_cyl(scene, px_, pz_, y_top - 0.05, y_top + 2.62, 0.038, "GalvSteelDE", segs=6, cap_top=True)
    dkey = _veh_sign(scene, "4 DRUSELTAL | 52 HEGELSBERG", (12, 62, 138), (248, 248, 244))
    t1key = _veh_sign(scene, "FAHRPLAN 4 DRUSELTAL 07 15 23", (244, 242, 236), (24, 34, 52))
    t2key = _veh_sign(scene, "FAHRPLAN 52 HEGELSBERG 08 18 28", (244, 242, 236), (24, 34, 52))
    for sg in (-1.0, 1.0):
        nxo_, nzo_ = nx * sg, nz * sg
        for (key_, yc_, hw_, hh_) in ((dkey, y_top + 2.44, 0.98, 0.20), (t1key, y_top + 1.78, 0.82, 0.16), (t2key, y_top + 1.42, 0.82, 0.16)):
            if not key_:
                continue
            cxw, czw = px_ + nxo_ * 0.048, pz_ + nzo_ * 0.048
            pts = [(cxw - ca * hw_, yc_ + hh_, czw - sa * hw_), (cxw + ca * hw_, yc_ + hh_, czw + sa * hw_),
                   (cxw + ca * hw_, yc_ - hh_, czw + sa * hw_), (cxw - ca * hw_, yc_ - hh_, czw - sa * hw_)]
            _emit_quad(scene, pts, key_, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(nxo_, 0.0, nzo_))
    # dark timetable backing panel between rows (double-sided)
    c_ = wp(-L * 0.5 + 0.55, 0.58)
    _box_oriented(scene, c_[0], c_[1], yaw_deg, -0.030, 0.030, -0.66, 0.66, y_top + 1.24, y_top + 2.66, "GalvSteelDE", skip_bottom=False)
    return True


def add_lean_bench(scene, wx, wz, yaw_deg, base_y=None):
    """Compact timber-slat park bench (~110 verts) with galvanized steel frame; grounded."""
    gy = ground_min(scene, wx, wz, r=0.8) if base_y is None else float(base_y)
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    nx, nz = -sa, ca
    # seat slats (3) + back slats (2) + 2 steel end frames
    for i, lz in enumerate((-0.20, 0.0, 0.20)):
        _box_oriented(scene, wx, wz, yaw_deg, -0.95, 0.95, lz - 0.075, lz + 0.075, gy + 0.42, gy + 0.47, "PorchTimberDE")
    # back rest tilted via two slats at rear edge
    for i, (yy, lzz) in enumerate(((0.62, 0.40), (0.82, 0.45))):
        _box_oriented(scene, wx, wz, yaw_deg, -0.95, 0.95, lzz - 0.035, lzz + 0.035, gy + yy, gy + yy + 0.11, "PorchTimberDE")
    for lx_ in (-0.82, 0.82):
        for lz_ in (-0.22, 0.40):
            _box_oriented(scene, wx, wz, yaw_deg, lx_ - 0.035, lx_ + 0.035, lz_ - 0.035, lz_ + 0.035, gy - 0.22, gy + (0.86 if lz_ > 0 else 0.44), "BenchSteelDE")
        # arm rest top bar
        _box_oriented(scene, wx, wz, yaw_deg, lx_ - 0.03, lx_ + 0.03, -0.22, 0.42, gy + 0.62, gy + 0.66, "BenchSteelDE")
    return True


def add_lean_glass_bank(scene, pos, yaw=0.0, base_y=None):
    """Cycle 4 lean German Altglas container bank (~340 verts instead of 4,292):
    three white/green/yellow/blue steel igloos on a concrete pad with deposit slots."""
    wx, wz = float(pos[0]), float(pos[1])
    gy = base_y if base_y is not None else ground_min(scene, wx, wz, r=1.6)
    rad = math.radians(float(yaw))
    ca, sa = math.cos(rad), math.sin(rad)
    nx, nz = -sa, ca
    # concrete pad 3.4 x 1.5 m
    _box_oriented(scene, wx, wz, yaw, -1.75, 1.75, -0.85, 0.85, gy - 0.22, gy + 0.09, "concrete_conc")
    cols = ("NVV_WhiteDE", "NVV_GreenDE", "NVV_BlueDE")
    for k in (-1.15, 0.0, 1.15):
        # tapered container body (lower box + sloped lid block + slot recess)
        _box_oriented(scene, wx, wz, yaw, k - 0.50, k + 0.50, -0.62, 0.62, gy + 0.09, gy + 1.12, cols[(k > -0.5) + (k > 0.5)])
        _box_oriented(scene, wx, wz, yaw, k - 0.44, k + 0.44, -0.56, 0.56, gy + 1.12, gy + 1.30, "plinth_dark_de")
        # deposit slot (dark recessed panel on front +z face) + instruction plate
        _panel(scene, wx, wz, yaw, k, 0.62, gy + 0.82, gy + 0.98, 0.52, "plinth_dark_de", facing=1.0, out=0.015)
        _panel(scene, wx, wz, yaw, k, 0.62, gy + 1.14, gy + 1.26, 0.60, "DormerTrimDE", facing=1.0, out=0.012)
    return True


def add_litter_bin(scene, wx, wz, yaw_deg=0.0, base_y=None):
    """Small German public litter bin: pole + orange/dark bin bucket (~90 verts)."""
    gy = ground_min(scene, wx, wz, r=0.35) if base_y is None else float(base_y)
    add_world_cyl(scene, wx, wz, gy - 0.30, gy + 1.15, 0.035, "GalvSteelDE", segs=6, cap_top=True)
    add_world_cyl(scene, wx, wz, gy + 0.62, gy + 1.04, 0.19, "plinth_dark_de", segs=8, cap_top=False)
    add_world_cyl(scene, wx, wz, gy + 1.04, gy + 1.09, 0.21, "SignalAmberDE", segs=8, cap_top=True)
    return True


def add_bike_rack(scene, wx, wz, yaw_deg=0.0):
    """Galvanized bicycle hoop rack (~60 verts)."""
    gy = ground_min(scene, wx, wz, r=0.5)
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    for k in range(3):
        off = (k - 1) * 0.62
        px = wx + off * sa
        pz = wz - off * ca
        # U-hoop: single wire loop approximated by 3 segments
        add_wire_segment(scene, px - 0.26 * ca, gy - 0.15, pz - 0.26 * sa, px - 0.26 * ca, gy + 0.82, pz - 0.26 * sa, "GalvSteelDE", thick=0.022)
        add_wire_segment(scene, px + 0.26 * ca, gy - 0.15, pz + 0.26 * sa, px + 0.26 * ca, gy + 0.82, pz + 0.26 * sa, "GalvSteelDE", thick=0.022)
        add_wire_segment(scene, px - 0.26 * ca, gy + 0.82, pz - 0.26 * sa, px + 0.26 * ca, gy + 0.82, pz + 0.26 * sa, "GalvSteelDE", thick=0.022)
    return True


def add_hedge_lite(sc, p0, p1, height=0.82, width=0.58, seed=42, step=0.80):
    """Cycle 6 lean low screening hedge (~40 verts per 3.5 m run): alternating tilted leaf
    cards + flat crown cards at each station plus two rounded end cards."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    seg = math.hypot(x1 - x0, z1 - z0)
    if seg < 1.2:
        return 0
    rng = random.Random(int(seed))
    n = max(2, int(round(seg / step)))
    ux_, uz_ = (x1 - x0) / seg, (z1 - z0) / seg
    nx_, nz_ = -uz_, ux_

    def emit(px, py, pz, yaw, tilt, hu, hv):
        cy, sy = math.cos(yaw), math.sin(yaw)
        ct, st = math.cos(tilt), math.sin(tilt)
        sc.add_foliage_card(sc.to_local(px, py, pz), (cy * ct, sy * ct, st), (-sy, cy, 0.0), hu, hv,
                            mat_name="BotanicalLeafMaskDE")
    for k in range(n + 1):
        t = k / float(n)
        wx_ = x0 + (x1 - x0) * t
        wz_ = z0 + (z1 - z0) * t
        gy = sample_ground_y(sc.fsb, wx_, wz_)
        side = 1.0 if k % 2 == 0 else -1.0
        emit(wx_ + nx_ * side * width * 0.18, gy + height * 0.50, wz_ + nz_ * side * width * 0.18,
             math.atan2(-nz_ * side, nx_ * side) + rng.uniform(-0.35, 0.35), rng.uniform(-0.22, 0.22),
             0.48, 0.50 * height + 0.08)
        if k % 2 == 0:
            emit(wx_ + ux_ * 0.15, gy + height * 0.90, wz_ + uz_ * 0.15,
                 rng.uniform(0.0, math.tau), math.pi * 0.5 + rng.uniform(-0.4, 0.4), 0.50, 0.46)
    for (ex, ez, sgn) in ((x0, z0, -1.0), (x1, z1, 1.0)):
        gy = sample_ground_y(sc.fsb, ex, ez)
        emit(ex + ux_ * sgn * 0.12, gy + height * 0.52, ez + uz_ * sgn * 0.12,
             math.atan2(-uz_ * sgn, ux_ * sgn) + rng.uniform(-0.3, 0.3), rng.uniform(-0.2, 0.2), 0.42, 0.44)
    return 1


def add_allotment_cluster(sc, cx, cz, yaw_deg, footprints=None, seed=0):
    """Cycle 6 allotment cluster: lean glazed greenhouse (3.2 x 2.2 m, gable roof) +
    timber tool shed (2.1 x 1.7 m, mono-pitch) + raised timber bed, all draped to terrain."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def P(lx, lz):
        return (cx + lx * ca - lz * sa, cz + lx * sa + lz * ca)
    for lx, lz in ((-1.9, -1.35), (1.9, -1.35), (1.9, 1.35), (-1.9, 1.35), (0.0, 0.0),
                   (-0.9, 3.1), (-0.9, 4.7), (1.1, 3.1), (1.1, 4.7), (-2.6, 3.9), (0.0, 3.9),
                   (0.15, 2.25)):
        x, z = P(lx, lz)
        for ox_, oz_ in ((0.0, 0.0), (0.55, 0.0), (-0.55, 0.0), (0.0, 0.55), (0.0, -0.55)):
            if tm_is_asphalt(sc.fsb, x + ox_, z + oz_):
                return False
        if footprints and not is_clear_of_boxes(x, z, footprints, margin=0.55):
            return False
    # ---------------- glasshouse (centered at local 0,0; ridge along local x) ----------------
    gcx, gcz = P(0.0, 0.0)
    gy = ground_min(sc, gcx, gcz, r=1.8)
    GL, GW, GH = 3.2, 2.2, 2.02
    _box_oriented(sc, gcx, gcz, yaw_deg, -GL * 0.5 - 0.04, GL * 0.5 + 0.04, -GW * 0.5 - 0.04, GW * 0.5 + 0.04,
                  gy - 0.32, gy + 0.13, "concrete_conc")
    y_eave = gy + GH
    y_ridge = y_eave + 0.58
    # glass side walls (+ side alley = full glazing; street-side -1 has a real doorway opening)
    _panel(sc, gcx, gcz, yaw_deg, 0.0, GW * 0.5, gy + 0.14, y_eave, GL - 0.08, "GreenhouseGlassDE", facing=1.0)
    _panel(sc, gcx, gcz, yaw_deg, -1.385, -GW * 0.5, gy + 0.14, y_eave, 0.43, "GreenhouseGlassDE", facing=-1.0)
    _panel(sc, gcx, gcz, yaw_deg, 0.81, -GW * 0.5, gy + 0.14, y_eave, 1.58, "GreenhouseGlassDE", facing=-1.0)
    _panel(sc, gcx, gcz, yaw_deg, -0.56, -GW * 0.5, gy + 1.90, y_eave, 1.06, "GreenhouseGlassDE", facing=-1.0)
    # glass gable end walls (panels perpendicular to local x via yaw+90)
    for side in (-1.0, 1.0):
        _panel(sc, gcx, gcz, yaw_deg + 90.0, 0.0, -side * GL * 0.5, gy + 0.14, y_eave, GW - 0.10, "GreenhouseGlassDE", facing=-side)
        e0 = P(side * GL * 0.5, -GW * 0.5); e1 = P(side * GL * 0.5, GW * 0.5); rp = P(side * GL * 0.5, 0.0)
        _emit_tri(sc, [(e0[0], y_eave, e0[1]), (e1[0], y_eave, e1[1]), (rp[0], y_ridge, rp[1])],
                  "GreenhouseGlassDE", out_n=(ca * side, 0.0, sa * side))
    # glass roof slopes
    for sgn in (-1.0, 1.0):
        ea = P(-GL * 0.5 - 0.05, sgn * GW * 0.5); eb = P(GL * 0.5 + 0.05, sgn * GW * 0.5)
        ra = P(-GL * 0.5 - 0.05, 0.0); rb = P(GL * 0.5 + 0.05, 0.0)
        _emit_quad(sc, [(ea[0], y_eave, ea[1]), (eb[0], y_eave, eb[1]), (rb[0], y_ridge, rb[1]), (ra[0], y_ridge, ra[1])],
                   "GreenhouseGlassDE", out_n=(sgn * -sa * 0.55, 1.0, sgn * ca * 0.55),
                   uvs=[(0, 0), (1.6, 0), (1.6, 0.8), (0, 0.8)])
    # Cycle 8: slender glazing bars subdividing the side and gable glass panes (proud 0.012)
    for side in (-1.0, 1.0):
        for gx_ in ((-0.80, 0.80) if side > 0 else (0.80,)):
            _panel(sc, gcx, gcz, yaw_deg, gx_, side * (GW * 0.5 + 0.010), gy + 0.14, y_eave, 0.042, "GalvSteelDE", facing=side, out=0.0)
        _panel(sc, gcx, gcz, yaw_deg, 0.0, side * (GW * 0.5 + 0.010), gy + 1.02, y_eave - 0.05, GL - 0.10, "GalvSteelDE", facing=side, out=0.0)
    for side in (-1.0, 1.0):
        for gz_ in (-0.55, 0.55):
            _panel(sc, gcx, gcz, yaw_deg + 90.0, gz_, -side * (GL * 0.5 + 0.010), gy + 0.14, y_eave, 0.042, "GalvSteelDE", facing=-side, out=0.0)
    # frame: 6 posts, eave rails, ridge bar
    for lx in (-GL * 0.5 + 0.04, 0.0, GL * 0.5 - 0.04):
        for side in (-1.0, 1.0):
            px_, pz_ = P(lx, side * (GW * 0.5 - 0.02))
            add_world_box(sc, px_ - 0.028, gy, pz_ - 0.028, px_ + 0.028, y_eave, pz_ + 0.028, "GalvSteelDE", skip_bottom=False)
    for side in (-1.0, 1.0):
        px_, pz_ = P(0.0, side * (GW * 0.5 - 0.02))
        _box_oriented(sc, px_, pz_, yaw_deg, -GL * 0.5, GL * 0.5, -0.025, 0.025, y_eave - 0.05, y_eave, "GalvSteelDE", skip_bottom=False)
    rxb, rzb = P(0.0, 0.0)
    _box_oriented(sc, rxb, rzb, yaw_deg, -GL * 0.5 - 0.03, GL * 0.5 + 0.03, -0.035, 0.035, y_ridge - 0.04, y_ridge + 0.02, "GalvSteelDE", skip_bottom=False)
    # Cycle 7: greenhouse front (-lz) has a real 1.02 m open doorway (left of centre) with a
    # slid-open glazed door leaf, lintel + jamb strip, exposing the staged interior benches/plants
    _panel(sc, gcx, gcz, yaw_deg, -0.56, -GW * 0.5 - 0.050, gy + 1.80, gy + 1.88, 1.12, "GalvSteelDE", facing=-1.0, out=0.0)
    for jx_ in (-1.12, 0.0):
        _panel(sc, gcx, gcz, yaw_deg, jx_, -GW * 0.5 - 0.050, gy + 0.14, gy + 1.86, 0.065, "GalvSteelDE", facing=-1.0, out=0.0)
    # open sliding door leaf parked to the right of the doorway (frame + glass)
    _panel(sc, gcx, gcz, yaw_deg, 0.52, -GW * 0.5 - 0.060, gy + 0.16, gy + 1.82, 0.94, "GalvSteelDE", facing=-1.0, out=0.0)
    _panel(sc, gcx, gcz, yaw_deg, 0.52, -GW * 0.5 - 0.072, gy + 0.24, gy + 1.74, 0.80, "THA7WindowAtlasDE", facing=-1.0, out=0.0)
    # interior staging visible through the doorway: 2 timber benches with soil trays,
    # potted flowers / seedlings, plant cards and a water butt inside the glasshouse
    gy_i = gy + 0.13
    for (bx_, bl_, bz_, top_soil) in ((-0.52, 1.02, -0.52, True), (-0.52, 1.02, 0.46, False)):
        c_ = P(bx_, bz_)
        _box_oriented(sc, c_[0], c_[1], yaw_deg, -bl_ * 0.5, bl_ * 0.5, -0.24, 0.24, gy_i + 0.50, gy_i + 0.56, "PorchTimberDE", skip_bottom=False)
        for lxs in (-bl_ * 0.5 + 0.05, bl_ * 0.5 - 0.05):
            for lzs in (-0.20, 0.20):
                c2_ = P(bx_ + lxs, bz_ + lzs)
                add_world_box(sc, c2_[0] - 0.028, gy_i, c2_[1] - 0.028, c2_[0] + 0.028, gy_i + 0.50, c2_[1] + 0.028, "PorchTimberDE", skip_bottom=False)
        if top_soil:
            _box_oriented(sc, c_[0], c_[1], yaw_deg, -bl_ * 0.5 + 0.06, bl_ * 0.5 - 0.06, -0.18, 0.18, gy_i + 0.54, gy_i + 0.61, "AllotmentSoilDE", skip_bottom=False)
        # potted plants / flowers along the bench
        for q in range(3):
            px_ = -bl_ * 0.34 + q * (bl_ * 0.34)
            p_ = P(bx_ + px_, bz_ + (0.02 if q % 2 else -0.02))
            add_world_box(sc, p_[0] - 0.10, gy_i + 0.56, p_[1] - 0.10, p_[0] + 0.10, gy_i + 0.71, p_[1] + 0.10, "brick_red_de" if q % 2 else "plinth_dark_de", skip_bottom=False)
            add_world_box(sc, p_[0] - 0.085, gy_i + 0.70, p_[1] - 0.085, p_[0] + 0.085, gy_i + 0.93, p_[1] + 0.085,
                          ("FlowerYellowDE", "NVV_GreenDE", "FlowerLavenderDE", "NVV_GreenDE")[q], skip_bottom=False)
            # crossed leaf card for volume
            lc_ = sc.to_local(p_[0], gy_i + 0.92, p_[1])
            sc.add_foliage_card(lc_, (0.72, 0.20 * q - 0.3, 0.1), (-0.20 * q + 0.3, 0.72, 0.0), 0.32, 0.34, mat_name="BotanicalLeafMaskDE")
    # tall tomato/bean stake plants + water butt in the far corner
    for (px_, pz_, hm_) in ((0.95, 0.55, 1.38), (-1.18, 0.62, 1.45)):
        p_ = P(px_, pz_)
        add_world_cyl(sc, p_[0], p_[1], gy_i, gy_i + hm_, 0.024, "PorchTimberDE", segs=5, cap_top=False)
        for hh_ in (0.46, 0.86):
            if hh_ > hm_:
                continue
            q_ = P(px_, pz_)
            add_world_box(sc, q_[0] - 0.14, gy_i + hh_, q_[1] - 0.14, q_[0] + 0.14, gy_i + hh_ + 0.20, q_[1] + 0.14,
                          "NVV_GreenDE" if int(hh_ * 10) % 2 else "FlowerYellowDE", skip_bottom=False)
    wb_ = P(-1.05, -0.55)
    add_world_cyl(sc, wb_[0], wb_[1], gy_i, gy_i + 0.78, 0.21, "NVV_BlueDE", segs=8, cap_top=True)
    add_world_cyl(sc, wb_[0], wb_[1], gy_i + 0.78, gy_i + 0.83, 0.16, "plinth_dark_de", segs=8, cap_top=True)
    # Cycle 8: deep interior staging visible through the open doorway:
    # 1) two-tier seed shelf against the +lz back glass with trays of seedlings
    sc_ = P(0.10, 0.80)
    _box_oriented(sc, sc_[0], sc_[1], yaw_deg, -1.25, 1.25, -0.20, 0.20, gy_i + 0.74, gy_i + 0.79, "PorchTimberDE", skip_bottom=False)
    _box_oriented(sc, sc_[0], sc_[1], yaw_deg, -1.25, 1.25, -0.20, 0.20, gy_i + 1.28, gy_i + 1.33, "PorchTimberDE", skip_bottom=False)
    for lxs in (-1.18, 0.0, 1.18):
        c2_ = P(0.10 + lxs, 0.80)
        add_world_box(sc, c2_[0] - 0.026, gy_i, c2_[1] - 0.026, c2_[0] + 0.026, gy_i + 1.33, c2_[1] + 0.026, "PorchTimberDE", skip_bottom=False)
    for tier, yy in ((0, gy_i + 0.79), (1, gy_i + 1.33)):
        for q, lxs in enumerate((-0.92, -0.42, 0.12, 0.66)):
            t_ = P(0.10 + lxs, 0.80)
            add_world_box(sc, t_[0] - 0.20, yy, t_[1] - 0.13, t_[0] + 0.20, yy + 0.085, t_[1] + 0.13, "AllotmentSoilDE", skip_bottom=False)
            # seedling row (2 small clumps per tray)
            for sx_ in (-0.09, 0.09):
                sp_ = P(0.10 + lxs + sx_, 0.80)
                add_world_box(sc, sp_[0] - 0.06, yy + 0.08, sp_[1] - 0.06, sp_[0] + 0.06, yy + 0.22 + 0.04 * ((q + tier) % 2), sp_[1] + 0.06,
                              ("NVV_GreenDE", "FlowerYellowDE", "NVV_GreenDE", "FlowerLavenderDE")[(q + tier) % 4], skip_bottom=False)
    # 2) timber trellis / bean frame against the back glass with climbing leaf cards
    tr_ = P(0.10, 0.97)
    _box_oriented(sc, tr_[0], tr_[1], yaw_deg, -1.10, 1.10, -0.018, 0.018, gy_i + 1.42, gy_i + 1.46, "PorchTimberDE", skip_bottom=False)
    for lxs in (-1.05, -0.35, 0.35, 1.05):
        tp_ = P(0.10 + lxs, 0.97)
        add_world_box(sc, tp_[0] - 0.020, gy_i + 0.55, tp_[1] - 0.020, tp_[0] + 0.020, gy_i + 1.75, tp_[1] + 0.020, "PorchTimberDE", skip_bottom=False)
    for q, lxs in enumerate((-0.70, 0.0, 0.70)):
        lp_ = P(0.10 + lxs, 0.95)
        lc_ = sc.to_local(lp_[0], gy_i + 1.60, lp_[1])
        sc.add_foliage_card(lc_, (0.80, 0.0, 0.35), (0.0, 0.0, 0.0), 0.42, 0.50, mat_name="BotanicalLeafMaskDE")
        sc.add_foliage_card(sc.to_local(lp_[0], gy_i + 1.18, lp_[1]), (-0.2, 0.75, 0.0), (0.0, 0.0, 0.0), 0.44, 0.40, mat_name="BotanicalLeafMaskDE")
    # 3) two hanging baskets from the eave rail (wire + green/flower ball)
    for lxs in (-0.25, 0.86):
        hb_ = P(lxs, 0.0)
        add_wire_segment(sc, hb_[0], y_eave - 0.06, hb_[1], hb_[0], gy_i + 1.86, hb_[1], "BenchSteelDE", thick=0.010)
        add_world_cyl(sc, hb_[0], hb_[1], gy_i + 1.62, gy_i + 1.82, 0.17, "NVV_GreenDE", segs=8, cap_top=True)
        add_world_cyl(sc, hb_[0], hb_[1], gy_i + 1.82, gy_i + 1.89, 0.19, "FlowerYellowDE" if lxs < 0 else "FlowerLavenderDE", segs=8, cap_top=True)
    # 4) floor pots along the front-left glass + seedling tray on the ground
    for (lxs, lzs, hh, mm) in ((-1.15, -0.15, 0.34, "NVV_GreenDE"), (-0.92, -0.78, 0.28, "FlowerLavenderDE"), (0.42, -0.72, 0.30, "FlowerYellowDE")):
        fp_ = P(lxs, lzs)
        add_world_cyl(sc, fp_[0], fp_[1], gy_i, gy_i + 0.24, 0.115, "brick_red_de" if lzs > -0.5 else "plinth_dark_de", segs=6, cap_top=True)
        add_world_cyl(sc, fp_[0], fp_[1], gy_i + 0.24, gy_i + 0.24 + hh, 0.135, mm, segs=6, cap_top=True)
    # 5) glazed timber cold frame between glasshouse and shed, with lettuce rows
    cf_ = P(0.15, 2.25)
    cfy = ground_min(sc, cf_[0], cf_[1], r=0.7)
    _box_oriented(sc, cf_[0], cf_[1], yaw_deg, -0.66, 0.66, -0.38, 0.38, cfy - 0.18, cfy + 0.36, "PorchTimberDE", skip_bottom=False)
    _box_oriented(sc, cf_[0], cf_[1], yaw_deg, -0.60, 0.60, -0.32, 0.32, cfy + 0.34, cfy + 0.42, "THA7WindowAtlasDE", skip_bottom=False)
    for q in range(4):
        pp_ = P(0.15 + (q - 1.5) * 0.29, 2.25)
        add_world_box(sc, pp_[0] - 0.10, cfy + 0.40, pp_[1] - 0.10, pp_[0] + 0.10, cfy + 0.56, pp_[1] + 0.10,
                      "NVV_GreenDE" if q % 2 else "FlowerYellowDE", skip_bottom=False)
    # ---------------- timber tool shed (right-rear corner) ----------------
    scx, scz = P(-0.45, 3.85)
    sy_ = ground_min(sc, scx, scz, r=1.2)
    SL, SW, SH = 2.15, 1.70, 1.90
    _box_oriented(sc, scx, scz, yaw_deg, -SL * 0.5, SL * 0.5, -SW * 0.5, SW * 0.5, sy_ - 0.30, sy_ + SH, "PorchTimberDE")
    # mono-pitch roof slab (rotated steep enough to read as corrugated lean-to)
    _box_oriented(sc, scx, scz, yaw_deg, -SL * 0.5 - 0.08, SL * 0.5 + 0.08, -SW * 0.5 - 0.10, SW * 0.5 + 0.10,
                  sy_ + SH, sy_ + SH + 0.11, "roof_metal_de")
    # door + hinges + small window + corner trims
    _panel(sc, scx, scz, yaw_deg, 0.28, -SW * 0.5 - 0.012, sy_ + 0.04, sy_ + 1.78, 0.82, "DormerTrimDE", facing=-1.0, out=0.0)
    _panel(sc, scx, scz, yaw_deg, 0.28, -SW * 0.5 - 0.022, sy_ + 0.10, sy_ + 1.70, 0.70, "AcousticSlatDE", facing=-1.0, out=0.0)
    _panel(sc, scx, scz, yaw_deg, -0.55, -SW * 0.5 - 0.014, sy_ + 1.02, sy_ + 1.46, 0.48, "THA7WindowAtlasDE", facing=-1.0, out=0.0)
    for lx in (-SL * 0.5, SL * 0.5):
        px_, pz_ = P(-0.45 + lx, 3.85)
        add_world_box(sc, px_ - 0.065, sy_, pz_ - 0.065, px_ + 0.065, sy_ + SH + 0.05, pz_ + 0.065, "DormerTrimDE", skip_bottom=False)
    # ---------------- raised timber bed with soil (front-left) ----------------
    bcx, bcz = P(2.7, 0.2)
    by_ = ground_min(sc, bcx, bcz, r=0.9)
    _box_oriented(sc, bcx, bcz, yaw_deg, -0.95, 0.95, -0.55, 0.55, by_ - 0.25, by_ + 0.34, "PorchTimberDE")
    _box_oriented(sc, bcx, bcz, yaw_deg, -0.86, 0.86, -0.46, 0.46, by_ + 0.30, by_ + 0.38, "AllotmentSoilDE", skip_bottom=True)
    for q in range(4):
        px_, pz_ = bcx + (q - 1.5) * 0.40 * ca, bcz + (q - 1.5) * 0.40 * sa
        add_world_box(sc, px_ - 0.12, by_ + 0.37, pz_ - 0.12, px_ + 0.12, by_ + 0.56 + 0.05 * (q % 2), pz_ + 0.12,
                      ("FlowerYellowDE", "NVV_GreenDE", "FlowerLavenderDE", "NVV_GreenDE")[q], skip_bottom=False)
    # collision boxes
    try:
        sc.register_collision_box(f"{sc.name}_greenhouse_{int(abs(cx))%97}", "greenhouse", gcx, gcz, GL + 0.1, GW + 0.1,
                                  yaw_deg, gy, GH + 0.58, footprint_xz=[(round(a, 2), round(b, 2)) for a, b in
                                                                          (P(-GL * 0.5, -GW * 0.5), P(GL * 0.5, -GW * 0.5), P(GL * 0.5, GW * 0.5), P(-GL * 0.5, GW * 0.5))])
        sc.register_collision_box(f"{sc.name}_toolshed_{int(abs(cz))%97}", "garage", scx, scz, SL + 0.1, SW + 0.1,
                                  yaw_deg, sy_, SH + 0.11)
    except Exception:
        pass
    return True


def add_garden_lawns(sc, key, rect, footprints, target=20):
    """Cycle 6: terrain-draped natural lawn/allotment patches in residential interiors.
    Cycle 7: most patches are reshaped into clipped/beveled octagon plots with a
    continuous beveled border bed (fallback rectangular grid only if ring blocked);
    all patches carry a soil / flower border bed, ~70% get a lean low screening
    hedge, and 8 selected blocks receive an allotment cluster (glasshouse with open
    door + staged interior benches/plants + timber tool shed + raised bed)."""
    rng = random.Random(7604 + sum(ord(c) for c in key) * 7)
    x0, x1, z0, z1 = rect
    made = 0
    placed = []
    tries = 0
    mat_choice = ["grass", "grass", "grass", "AllotmentSoilDE"]
    CLUSTER_BLOCKS = ("s1a", "s1b", "s2a", "s2b", "s3a", "s3b", "s4a", "s4b", "s5a", "s5b", "n4a", "n4b")
    cluster_done = False

    def ok_rect(cx, cz, w, d, yaw_deg):
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        ys = []
        for ix in (-0.5, -0.25, 0.0, 0.25, 0.5):
            for iz in (-0.5, 0.0, 0.5):
                lx, lz = ix * w, iz * d
                x = cx + lx * ca + lz * sa
                z = cz - lx * sa + lz * ca
                if tm_is_asphalt(sc.fsb, x, z):
                    return False, None
                for a in range(0, 360, 90):
                    if tm_is_asphalt(sc.fsb, x + 0.9 * math.cos(math.radians(a)), z + 0.9 * math.sin(math.radians(a))):
                        return False, None
                if not is_clear_of_boxes(x, z, footprints, margin=1.1):
                    return False, None
                ys.append(float(sc.fsb.surface_y(x, z, mode="max_ground")))
        if max(ys) - min(ys) > 1.0:
            return False, None
        return True, ys

    while made < target and tries < 600:
        tries += 1
        w = rng.uniform(5.5, 9.5)
        d = rng.uniform(4.0, 7.0)
        cx = rng.uniform(x0 + 5, x1 - 5)
        cz = rng.uniform(z0 + 5, z1 - 5)
        yaw = rng.choice([0, 15, 30, 45, 60, 75, 90, 105, 120, 135, 150, 165])
        ok, ys = ok_rect(cx, cz, w, d, yaw)
        if not ok:
            continue
        if any(math.hypot(cx - px, cz - pz) < max(w, d) + 2.2 for px, pz, *_ in placed):
            continue
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        mat = mat_choice[made % len(mat_choice)]
        bmat = "PlanterSoilDE" if (made % 3 != 0) else ("FlowerLavenderDE" if made % 2 == 0 else "FlowerYellowDE")
        bw = 0.42

        def l2w(uu, vv):
            return (cx + uu * ca + vv * sa, cz - uu * sa + vv * ca)
        bevel = made not in (7, 13)
        did_bevel = False
        if bevel:
            hw_, hd_ = w * 0.5, d * 0.5
            ch = max(1.1, 0.24 * min(w, d))
            inner = [(-hw_ + ch, -hd_), (hw_ - ch, -hd_), (hw_, -hd_ + ch), (hw_, hd_ - ch),
                     (hw_ - ch, hd_), (-hw_ + ch, hd_), (-hw_, hd_ - ch), (-hw_, -hd_ + ch)]
            outer = [(-hw_ - bw + ch, -hd_ - bw), (hw_ + bw - ch, -hd_ - bw), (hw_ + bw, -hd_ - bw + ch), (hw_ + bw, hd_ + bw - ch),
                     (hw_ + bw - ch, hd_ + bw), (-hw_ - bw + ch, hd_ + bw), (-hw_ - bw, hd_ + bw - ch), (-hw_ - bw, -hd_ - bw + ch)]
            iw = [l2w(uu, vv) for uu, vv in inner]
            ow = [l2w(uu, vv) for uu, vv in outer]
            ring_ok = True
            for (qx, qz) in ow:
                if tm_is_asphalt(sc.fsb, qx, qz) or not is_clear_of_boxes(qx, qz, footprints, margin=0.55):
                    ring_ok = False
                    break
            if ring_ok:
                # shared fan lawn
                def gyv(qx, qz):
                    return float(sc.fsb.surface_y(qx, qz, mode="max_ground")) + 0.036
                lc = sc.to_local(cx, gyv(cx, cz), cz)
                ci_ = sc.mesh.add_vert(*lc)
                ridx = [sc.mesh.add_vert(*sc.to_local(q[0], gyv(q[0], q[1]), q[1])) for q in iw]
                for k in range(8):
                    kn = (k + 1) % 8
                    a_q, b_q = iw[k], iw[kn]
                    la = sc.mesh.verts[ridx[k]]; lb = sc.mesh.verts[ridx[kn]]
                    e1x, e1y = lb[0] - la[0], lb[1] - la[1]
                    e2x, e2y = lc[0] - la[0], lc[1] - la[1]
                    uvs = [(cx / 2.5, cz / 2.5), (a_q[0] / 2.5, a_q[1] / 2.5), (b_q[0] / 2.5, b_q[1] / 2.5)]
                    if e1x * e2y - e1y * e2x >= 0.0:
                        sc.mesh.add_face((ci_, ridx[k], ridx[kn]), mat, uvs=uvs, smooth=True)
                    else:
                        sc.mesh.add_face((ci_, ridx[kn], ridx[k]), mat, uvs=[uvs[0], uvs[2], uvs[1]], smooth=True)
                # continuous beveled border bed ring
                rows = []
                for k in range(9):
                    kk = k % 8
                    qi = iw[kk]; qo = ow[kk]
                    gi = gyv(qi[0], qi[1]) + 0.010; go = gyv(qo[0], qo[1]) + 0.010
                    rows.append([(qi[0], gi, qi[1], k * 0.9, 0.0), (qo[0], go, qo[1], k * 0.9, bw)])
                _emit_strip_shared(sc, rows, bmat, want_n=(0.0, 1.0, 0.0), smooth=True)
                did_bevel = True

        if not did_bevel:
            nu = max(2, int(round(w / 3.2)))
            nv = max(2, int(round(d / 3.0)))
            nodes = [[l2w(-w * 0.5 + w * i / nu, -d * 0.5 + d * j / nv) for j in range(nv + 1)] for i in range(nu + 1)]
            keep = [[False] * nv for _ in range(nu)]
            for iu in range(nu):
                for iv in range(nv):
                    qs = [nodes[iu][iv], nodes[iu + 1][iv], nodes[iu + 1][iv + 1], nodes[iu][iv + 1]]
                    if all(not tm_is_asphalt(sc.fsb, qx, qz) for qx, qz in qs):
                        keep[iu][iv] = True
            _drape_grid_shared(sc, nodes, lambda ix, iz: mat if keep[ix][iz] else None,
                               y_lift=0.035, uv_s=2.5, skirt_depth=0.28)
            bed_runs = [
                [l2w(-w * 0.5 - bw, -d * 0.5 - bw), l2w(w * 0.5 + bw, -d * 0.5 - bw),
                 l2w(w * 0.5 + bw, -d * 0.5), l2w(-w * 0.5 - bw, -d * 0.5)],
                [l2w(-w * 0.5 - bw, d * 0.5), l2w(w * 0.5 + bw, d * 0.5),
                 l2w(w * 0.5 + bw, d * 0.5 + bw), l2w(-w * 0.5 - bw, d * 0.5 + bw)],
                [l2w(-w * 0.5 - bw, -d * 0.5), l2w(-w * 0.5, -d * 0.5),
                 l2w(-w * 0.5, d * 0.5), l2w(-w * 0.5 - bw, d * 0.5)],
                [l2w(w * 0.5, -d * 0.5), l2w(w * 0.5 + bw, -d * 0.5),
                 l2w(w * 0.5 + bw, d * 0.5), l2w(w * 0.5, d * 0.5)],
            ]
            for run in bed_runs:
                segs = max(2, int(round((w if abs(run[1][1] - run[0][1]) < 0.5 else d) / 2.4)))
                cols = []
                for si_ in range(segs + 1):
                    t = si_ / float(segs)
                    a_i = run[0][0] + (run[1][0] - run[0][0]) * t, run[0][1] + (run[1][1] - run[0][1]) * t
                    b_i = run[3][0] + (run[2][0] - run[3][0]) * t, run[3][1] + (run[2][1] - run[3][1]) * t
                    cols.append([a_i, b_i])
                k_seg = []
                for si_ in range(segs):
                    qs = [cols[si_][0], cols[si_][1], cols[si_ + 1][1], cols[si_ + 1][0]]
                    k_seg.append(all(not tm_is_asphalt(sc.fsb, qx, qz) and is_clear_of_boxes(qx, qz, footprints, margin=0.55) for qx, qz in qs))
                if any(k_seg):
                    _drape_ribbon_shared(sc, cols, k_seg, bmat, y_lift=0.046, uv_s=1.6, skirt_depth=0.18)
        # Cycle 6: lean low hedge on ~70% of patches (first long edge, clear of roads/buildings)
        if made % 10 not in (3, 7, 9):
            if did_bevel:
                hx0, hz0 = l2w(-w * 0.36, -d * 0.5 - bw * 0.55)
                hx1, hz1 = l2w(w * 0.36, -d * 0.5 - bw * 0.55)
            else:
                hx0, hz0 = l2w(-w * 0.36, -d * 0.5 - bw * 0.5)
                hx1, hz1 = l2w(w * 0.36, -d * 0.5 - bw * 0.5)
            okh = all(not tm_is_asphalt(sc.fsb, hx0 + (hx1 - hx0) * t / 4.0, hz0 + (hz1 - hz0) * t / 4.0)
                      and is_clear_of_boxes(hx0 + (hx1 - hx0) * t / 4.0, hz0 + (hz1 - hz0) * t / 4.0, footprints, margin=1.0)
                      for t in range(5))
            if okh and math.hypot(hx1 - hx0, hz1 - hz0) >= 2.8:
                add_hedge_lite(sc, (hx0, hz0), (hx1, hz1), height=0.82, width=0.58, seed=7610 + made * 13 + ord(key[0]))
        placed.append((cx, cz, yaw, w, d))
        made += 1
        # Cycle 6: place one allotment cluster per selected block on a later patch
        if (not cluster_done) and key in CLUSTER_BLOCKS and made == 5:
            if add_allotment_cluster(sc, cx, cz, yaw, footprints=footprints, seed=made):
                cluster_done = True
                placed[-1] = (cx, cz, yaw, w, d)
    if (not cluster_done) and key in CLUSTER_BLOCKS:
        for (pcx, pcz, pyaw, pw, pd) in placed:
            if add_allotment_cluster(sc, pcx, pcz, pyaw, footprints=footprints, seed=99):
                cluster_done = True
                break
    try:
        sc._ks_allotment_cluster = 1 if cluster_done else 0
    except Exception:
        pass
    return made


def add_curated_tree(sc, x, z, species="linden", scale=0.98):
    """Register a curated native tree if far enough from existing trees and clear of asphalt/buildings."""
    if tm_is_asphalt(sc.fsb, x, z):
        return False
    for ox, oz in ((1.6, 0), (-1.6, 0), (0, 1.6), (0, -1.6)):
        if tm_is_asphalt(sc.fsb, x + ox, z + oz):
            return False
    if any(math.hypot(x - px, z - pz) < 6.4 for px, pz in GLOBAL_TREES):
        return False
    if any(math.hypot(x - px, z - pz) < 6.4 for px, pz in OTHER_TREES):
        return False
    try:
        ent = sc.add_tree((x, z), species=species, scale=scale, yaw_deg=(x * 13.0 + z * 7.0) % 360.0)
        if isinstance(ent, dict):
            ent["species"] = species
        GLOBAL_TREES.append((x, z))
        return True
    except Exception:
        return False


def add_street_life(sc, key, rect, footprints):
    """Cycle 4 micro street life: litter bins, bike hoops, parking meters in retail strips."""
    x0, x1, z0, z1 = rect
    rng = random.Random(7604 + sum(ord(c) for c in key) * 11)
    got = {"bins": 0, "bikes": 0, "meters": 0}
    anch = []
    for k_, lst in (("shelters", SHELTER_ANCHORS.get(pkey(key), [])),):
        for a in lst:
            anch.append((a[0] + 2.4, a[1] - 2.0, "bin"))
            anch.append((a[0] - 2.6, a[1] + 2.2, "bike"))
    for sx, sz, text, bg, fg, tol in SIGN_TABLE:
        if x0 + 6 <= sx <= x1 - 6 and z0 + 6 <= sz <= z1 - 6:
            anch.append((sx + 6.2, sz - 3.4, "meter" if key in ("n1a", "n1b", "n2", "n3") else "bin"))
            anch.append((sx - 6.4, sz + 3.6, "bike"))
            break
    for bx, bz, kind in anch:
        sp = safe_spot(sc, bx, bz, footprints, pad=0.9, bld_margin=1.6, max_r=5.0)
        if sp is None:
            continue
        if kind == "bin" and got["bins"] < 3:
            add_litter_bin(sc, sp[0], sp[1], yaw_deg=0.0)
            got["bins"] += 1
        elif kind == "bike" and got["bikes"] < 3:
            add_bike_rack(sc, sp[0], sp[1], yaw_deg=rng.uniform(0, 180))
            got["bikes"] += 1
        elif kind == "meter" and got["meters"] < 2:
            try:
                furniture_de.add_parking_meter_de(sc, sp, yaw=rng.uniform(-20, 20), base_y=ground_min(sc, sp[0], sp[1], 0.4) - 0.05)
                got["meters"] += 1
            except Exception:
                pass
    return got


# ---------------------------------------------------------------------------
# Cycle 4: church plazas (St. Laurentius square + Zionskirche Bartning forecourt)
# ---------------------------------------------------------------------------
def build_st_laurentius_plaza(sc, footprints):
    """Cycle 5 paved church square in front of the St. Laurentius portal
    (local frame ox=6695.2, oz=-10098.6, yaw=-23.4; portal at local u=+1.35, v=-10.55).
    Fine shared-vertex 0.9 m stone paving with a warm axial runner from the portal
    straight down the square, a real 5-step granite stair flight joining the portal
    landing to the plaza deck (flanked by sloping cheek walls with end piers),
    periodic retaining-wall piers with overhanging cap stones, plus benches, planters,
    notice board, lamp, bin and bike hoops."""
    ox, oz, yaw = 6695.2, -10098.6, -23.4
    to_w, _, (ux, uz, vx, vz) = _uv_helpers(ox, oz, yaw)

    def W(u, v):
        p = to_w(u, v, 0)
        return (p[0], p[2])

    def gy_at(u, v):
        x, z = W(u, v)
        return float(sc.fsb.surface_y(x, z, mode="max_ground"))

    def lbox(u_c, v_c, su, sv, y0, y1, mat, skip_bottom=True):
        x, z = W(u_c, v_c)
        _box_oriented(sc, x, z, yaw, -su * 0.5, su * 0.5, -sv * 0.5, sv * 0.5, y0, y1, mat, skip_bottom=skip_bottom)

    def emit_plane(pts_uv, y_fn, mat, out_n, uv_scale=2.0, smooth=True):
        """Emit flat/shared strip between two uv polylines (each 2+ (u,v) pairs) using rows."""
        rows = []
        comb = [p[0] + "/" + p[1] for p in pts_uv]  # unused placeholder
        return rows

    # 1) Fine shared-vertex paving: u[-5.0..6.2], v[-20.2..-13.0], ~0.93 x 0.90 m cells
    u0, u1, v0, v1 = -5.0, 6.2, -20.2, -13.0
    nu, nv = 12, 8
    nodes = [[W(u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * j / nv) for j in range(nv + 1)] for i in range(nu + 1)]

    def pmat(ix, iz):
        uc = u0 + (u1 - u0) * (ix + 0.5) / nu
        vc = v0 + (v1 - v0) * (iz + 0.5) / nv
        # check cell corners for asphalt / building clearance
        qs = [nodes[ix][iz], nodes[ix + 1][iz], nodes[ix + 1][iz + 1], nodes[ix][iz + 1]]
        if any(tm_is_asphalt(sc.fsb, q[0], q[1]) for q in qs):
            return None
        if footprints and not all(_clear_of_polys(q[0], q[1], footprints, margin=0.30) for q in qs):
            return None
        # warm axial runner from the stair foot + cross band in front of the stairs
        if (-1.65 <= uc <= 4.35 and vc <= -13.4) or (abs(vc + 14.0) <= 0.55):
            return "block_warm_de"
        return "concrete_block_de" if (iz % 2 == 0) else "cobble_cool_de"
    cell_ok = _drape_grid_shared(sc, nodes, pmat, y_lift=0.045, uv_s=2.2, skirt_depth=0.42)

    # 2) Real granite stair flight joining portal landing (yc+0.03) to plaza deck
    pinfo = PORTAL_INFO.get("laurentius", {"yc": 175.46, "u": 1.35, "v": -10.55, "half_w": 2.75})
    yc = float(pinfo["yc"])
    pu = float(pinfo["u"])
    pv = float(pinfo["v"])  # -10.55
    hw = 2.75
    su_a, su_b = pu - hw - 0.10, pu + hw + 0.10  # slightly proud of portal step plates
    # top landing overlapping the old step plates down to v=-11.78, then 4 risers
    y_plaza = gy_at(pu, -13.4) + 0.10
    y_top = yc + 0.03
    n_ris = 4
    step_run = 0.40
    v_land = pv - 1.23  # -11.78
    riser_h = max(0.12, min(0.20, (y_top - y_plaza) / n_ris))
    # levels: landing + 4 treads
    steps = [(v_land, -13.55) if False else None]
    stripe_rows_warm = []
    step_defs = []
    for k in range(n_ris + 1):
        vt0 = v_land - k * step_run
        vt1 = v_land - (k + 1) * step_run if k < n_ris else -13.52
        yk = y_top - k * riser_h
        if k == n_ris:
            yk = max(y_plaza, y_top - n_ris * riser_h + 0.02)
        step_defs.append((vt0, vt1, yk))
    # top landing (portal floor to first riser)
    rows = []
    for vv in (pv - 0.05, v_land):
        p1_ = W(su_a, vv); p2_ = W(su_b, vv)
        rows.append([(p1_[0], y_top, p1_[1], su_a / 2.0, vv / 2.0), (p2_[0], y_top, p2_[1], su_b / 2.0, vv / 2.0)])
    _emit_strip_shared(sc, rows, "block_warm_de", want_n=(0.0, 1.0, 0.0), smooth=True)
    # top landing front riser down to 1st tread
    y_r0 = step_defs[1][2] if n_ris >= 1 else y_plaza
    qa = W(su_a, v_land); qb = W(su_b, v_land)
    _emit_quad(sc, [(qa[0], y_r0 - 0.30, qa[1]), (qb[0], y_r0 - 0.30, qb[1]), (qb[0], y_top, qb[1]), (qa[0], y_top, qa[1])],
               "ConcreteLightDE", out_n=(-vx, 0.0, -vz), uvs=[(0, 0), (2.2, 0), (2.2, 0.4), (0, 0.4)])
    _emit_quad(sc, [(qa[0], y_top - 0.07, qa[1] - 0.012), (qb[0], y_top - 0.07, qb[1] - 0.012),
                    (qb[0], y_top + 0.012, qb[1] - 0.012), (qa[0], y_top + 0.012, qa[1] - 0.012)],
               "SandstoneBuffDE", out_n=(-vx, 0.2, -vz), uvs=[(0, 0), (2.2, 0), (2.2, 0.08), (0, 0.08)])
    for k in range(1, n_ris + 1):
        vt0, vt1, yk = step_defs[k]
        rows = []
        for vv in (vt0, vt1):
            p1_ = W(su_a, vv); p2_ = W(su_b, vv)
            rows.append([(p1_[0], yk, p1_[1], su_a / 2.0, vv / 2.0), (p2_[0], yk, p2_[1], su_b / 2.0, vv / 2.0)])
        _emit_strip_shared(sc, rows, "cobble_cool_de", want_n=(0.0, 1.0, 0.0), smooth=True)
        # front riser face + fresh granite nosing strip
        y_next = step_defs[k + 1][2] if (k + 1) <= n_ris else (yk - 0.36)
        if k < n_ris:
            y_down = step_defs[k + 1][2]
        else:
            y_down = min(gy_at(su_a, vt1), gy_at(su_b, vt1)) - 0.32
        pa = W(su_a, vt0); pb_ = W(su_b, vt0)
        _emit_quad(sc, [(pa[0], y_down - 0.02, pa[1]), (pb_[0], y_down - 0.02, pb_[1]), (pb_[0], yk, pb_[1]), (pa[0], yk, pa[1])],
                   "ConcreteLightDE", out_n=(-vx, 0.0, -vz), uvs=[(0, 0), (2.2, 0), (2.2, 0.4), (0, 0.4)])
        # Cycle 11: warm sandstone granite nosing strip with slight front overhang
        _emit_quad(sc, [(pa[0], yk - 0.072, pa[1] - 0.015), (pb_[0], yk - 0.072, pb_[1] - 0.015),
                        (pb_[0], yk + 0.016, pb_[1] - 0.015), (pa[0], yk + 0.016, pa[1] - 0.015)],
                   "SandstoneBuffDE", out_n=(-vx, 0.2, -vz), uvs=[(0, 0), (2.4, 0), (2.4, 0.10), (0, 0.10)])
        # matching warm top strip along the tread front edge (1/3 of run) for crisp stair read
        _emit_quad(sc, [(pa[0], yk + 0.017, pa[1] - 0.015), (pb_[0], yk + 0.017, pb_[1] - 0.015),
                        (pb_[0], yk + 0.017, pb_[1] + 0.13), (pa[0], yk + 0.017, pa[1] + 0.13)],
                   "SandstoneBuffDE", out_n=(0.0, 1.0, 0.0), uvs=[(0, 0), (2.4, 0), (2.4, 0.14), (0, 0.14)])
        # thin shadow reveal under each nosing (reads as real rain drip groove)
        _emit_quad(sc, [(pa[0], yk - 0.090, pa[1] - 0.015), (pb_[0], yk - 0.090, pb_[1] - 0.015),
                        (pb_[0], yk - 0.072, pb_[1] - 0.015), (pa[0], yk - 0.072, pa[1] - 0.015)],
                   "plinth_dark_de", out_n=(-vx, -0.2, -vz), uvs=[(0, 0), (2.2, 0), (2.2, 0.03), (0, 0.03)])
    # sloping cheek walls flanking the stairs + stone end piers with caps
    for su_side, uc_edge in ((-1.0, su_a - 0.16), (1.0, su_b + 0.16)):
        cheek_rows = []
        for (vv, y_hi) in ((pv - 0.10, y_top + 0.26), (v_land, y_top + 0.26), (v_land - 1.60, y_top - 1.60 * riser_h / step_run + 0.26),
                           (-13.45, y_plaza + 0.26)):
            g_ = gy_at(uc_edge, vv)
            p1_ = W(uc_edge - 0.16, vv); p2_ = W(uc_edge + 0.16, vv)
            cheek_rows.append([(p1_[0], min(g_, y_hi) - 0.45, p1_[1]),
                               (p1_[0], y_hi, p1_[1]),
                               (p2_[0], y_hi, p2_[1]),
                               (p2_[0], min(g_, y_hi) - 0.45, p2_[1])])
        # outer face + cap + inner face via simple boxes between stations (few verts)
        for j in range(len(cheek_rows) - 1):
            r0, r1 = cheek_rows[j], cheek_rows[j + 1]
            y0a = r0[1][1]; y0b = r1[1][1]
            # outer face
            if su_side < 0:
                face_pts = [r0[0], r1[0], r1[1], r0[1]]
            else:
                face_pts = [r1[3], r0[3], r0[2], r1[2]]
            _emit_quad(sc, face_pts, "SandstoneBuffDE", out_n=(ux * su_side, 0.0, uz * su_side),
                       uvs=[(0, 0), (1.2, 0), (1.2, 0.45), (0, 0.45)])
            # inner face toward the stairs
            if su_side < 0:
                face_pts = [r1[3], r0[3], r0[2], r1[2]]
            else:
                face_pts = [r0[0], r1[0], r1[1], r0[1]]
            _emit_quad(sc, face_pts, "SandstoneBuffDE", out_n=(-ux * su_side, 0.0, -uz * su_side),
                       uvs=[(0, 0), (1.2, 0), (1.2, 0.45), (0, 0.45)])
            # cap
            _emit_quad(sc, [r0[1], r1[1], r1[2], r0[2]], "ConcreteLightDE", out_n=(0.0, 1.0, 0.0),
                       uvs=[(0, 0), (1.2, 0), (1.2, 0.34), (0, 0.34)])
        # top end pier at portal side + bottom newel pier at stair foot
        pier_tops = []
        for (vv, yb_off, hgt, sx_) in ((pv - 0.12, 0.0, 0.86, 0.64), (-13.46, 0.0, 0.78, 0.64)):
            g_ = gy_at(uc_edge, vv)
            y_base_ = min(g_, y_top + 0.26) if vv > -12 else min(g_, y_plaza + 0.26)
            y_cap = (y_top + 0.26 + hgt - 0.55) if vv > -12 else (y_plaza + 0.30 + hgt - 0.42)
            lbox(uc_edge, vv, sx_, sx_, y_base_ - 0.45, y_cap, "SandstoneBuffDE", skip_bottom=True)
            lbox(uc_edge, vv, sx_ + 0.16, sx_ + 0.16, y_cap, y_cap + 0.13, "ConcreteLightDE", skip_bottom=True)
            pier_tops.append((vv, y_cap + 0.13))
        # Cycle 6: sloped stone balustrade parapet + coping on both cheeks, tied into the newel piers
        stations = ((pv - 0.12, pier_tops[0][1]), (v_land, y_top + 0.26 + 0.52),
                    (v_land - 1.60, y_top - 1.60 * riser_h / step_run + 0.26 + 0.52), (-13.46, pier_tops[1][1] + 0.06))
        rows_out_b, rows_out_t, rows_in_b, rows_in_t, rows_cap_i, rows_cap_o = [], [], [], [], [], []
        for (vv, y_par) in stations:
            g_ = gy_at(uc_edge, vv)
            y_hi = max(y_par, y_top + 0.26 + 0.34) if vv > -12 else max(y_par, y_plaza + 0.26 + 0.34)
            p_l = W(uc_edge - 0.15, vv); p_r = W(uc_edge + 0.15, vv)
            rows_out_b.append([(p_l[0], y_hi - 0.52, p_l[1], vv / 2.0, 0.0)] if su_side < 0 else [(p_r[0], y_hi - 0.52, p_r[1], vv / 2.0, 0.0)])
            rows_out_t.append([(p_l[0], y_hi, p_l[1], vv / 2.0, 0.28)] if su_side < 0 else [(p_r[0], y_hi, p_r[1], vv / 2.0, 0.28)])
            rows_in_b.append([(p_r[0], y_hi - 0.52, p_r[1], vv / 2.0, 0.0)] if su_side < 0 else [(p_l[0], y_hi - 0.52, p_l[1], vv / 2.0, 0.0)])
            rows_in_t.append([(p_r[0], y_hi, p_r[1], vv / 2.0, 0.28)] if su_side < 0 else [(p_l[0], y_hi, p_l[1], vv / 2.0, 0.28)])
            rows_cap_i.append([(W(uc_edge - 0.21, vv)[0], y_hi + 0.05, W(uc_edge - 0.21, vv)[1], vv / 2.0, 0.0)])
            rows_cap_o.append([(W(uc_edge + 0.21, vv)[0], y_hi + 0.05, W(uc_edge + 0.21, vv)[1], vv / 2.0, 0.42)])
        # outer face
        rows_a = []
        rows_b2 = []
        for i_ in range(len(stations)):
            rows_a.append([rows_out_b[i_][0], rows_out_t[i_][0]])
            rows_b2.append([rows_in_b[i_][0], rows_in_t[i_][0]])
        if su_side < 0:
            _emit_strip_shared(sc, rows_a, "SandstoneBuffDE", want_n=(ux * su_side, 0.0, uz * su_side), smooth=False)
            _emit_strip_shared(sc, rows_b2, "SandstoneBuffDE", want_n=(-ux * su_side, 0.0, -uz * su_side), smooth=False)
        else:
            _emit_strip_shared(sc, rows_a, "SandstoneBuffDE", want_n=(-ux * su_side, 0.0, -uz * su_side), smooth=False)
            _emit_strip_shared(sc, rows_b2, "SandstoneBuffDE", want_n=(ux * su_side, 0.0, uz * su_side), smooth=False)
        # concrete coping cap with slight overhang
        rows_cap = [[rows_cap_i[i_][0], rows_cap_o[i_][0]] for i_ in range(len(stations))]
        _emit_strip_shared(sc, rows_cap, "ConcreteLightDE", want_n=(0.0, 1.0, 0.0), smooth=True)
        # slim galvanized handrail bar along the balustrade top (3 segments, 2 faces)
        rail_pts = []
        for (vv, y_par) in stations:
            g_ = gy_at(uc_edge, vv)
            y_hi = (max(y_par, y_top + 0.26 + 0.34) if vv > -12 else max(y_par, y_plaza + 0.26 + 0.34))
            rail_pts.append(W(uc_edge, vv) + (y_hi + 0.10,))
        for i_ in range(len(rail_pts) - 1):
            a0, a1 = rail_pts[i_], rail_pts[i_ + 1]
            _emit_quad(sc, [(a0[0] - ux * 0.035, a0[2] - 0.045, a0[1] - uz * 0.035), (a1[0] - ux * 0.035, a1[2] - 0.045, a1[1] - uz * 0.035),
                            (a1[0] - ux * 0.035, a1[2] + 0.045, a1[1] - uz * 0.035), (a0[0] - ux * 0.035, a0[2] + 0.045, a0[1] - uz * 0.035)],
                       "GalvSteelDE", out_n=(-ux, 0.0, -uz), uvs=[(0, 0), (1, 0), (1, 0.1), (0, 0.1)])
            _emit_quad(sc, [(a0[0] + ux * 0.035, a0[2] - 0.045, a0[1] + uz * 0.035), (a1[0] + ux * 0.035, a1[2] - 0.045, a1[1] + uz * 0.035),
                            (a1[0] + ux * 0.035, a1[2] + 0.045, a1[1] + uz * 0.035), (a0[0] + ux * 0.035, a0[2] + 0.045, a0[1] + uz * 0.035)],
                       "GalvSteelDE", out_n=(ux, 0.0, uz), uvs=[(0, 0), (1, 0), (1, 0.1), (0, 0.1)])
            _emit_quad(sc, [(a0[0] - ux * 0.035, a0[2] + 0.045, a0[1] - uz * 0.035), (a1[0] - ux * 0.035, a1[2] + 0.045, a1[1] - uz * 0.035),
                            (a1[0] + ux * 0.035, a1[2] + 0.045, a1[1] + uz * 0.035), (a0[0] + ux * 0.035, a0[2] + 0.045, a0[1] + uz * 0.035)],
                       "GalvSteelDE", out_n=(0.0, 1.0, 0.0), uvs=[(0, 0), (1, 0), (1, 0.1), (0, 0.1)])
        # 3 intermediate stone balusters under the handrail per side
        for (vv, y_par) in (stations[1], ((stations[1][0] + stations[2][0]) * 0.5, (stations[1][1] + stations[2][1]) * 0.5), stations[2]):
            g_ = gy_at(uc_edge, vv)
            y_hi = (max(y_par, y_top + 0.26 + 0.34) if vv > -12 else max(y_par, y_plaza + 0.26 + 0.34))
            lbox(uc_edge, vv, 0.15, 0.15, y_hi - 0.05, y_hi + 0.16, "ConcreteLightDE", skip_bottom=True)
        # Cycle 10: inner wrought-iron stair handrail on the stair-facing cheek face:
        # twin parallel bars (top + mid) on 4 brackets + scrolled end balls + wall return
        # at the top landing and newel return at the bottom.
        u_in = uc_edge - su_side * 0.18     # offset toward the stair treads
        inner_rail = []
        for (vv, y_par) in stations:
            g_ = gy_at(uc_edge, vv)
            y_hi = (max(y_par, y_top + 0.26 + 0.34) if vv > -12 else max(y_par, y_plaza + 0.26 + 0.34))
            inner_rail.append((W(u_in, vv), y_hi + 0.04))
        for hb_off in (0.0, 0.28):
            for i_ in range(len(inner_rail) - 1):
                (a0x, a0z), a0y = inner_rail[i_]
                (a1x, a1z), a1y = inner_rail[i_ + 1]
                y0_ = a0y + hb_off + 0.10
                y1_ = a1y + hb_off + 0.10
                # round-bar look: 3 slim faces (top, inner, outer)
                _emit_quad(sc, [(a0x - ux * 0.026, y0_ + 0.026, a0z - uz * 0.026), (a1x - ux * 0.026, y1_ + 0.026, a1z - uz * 0.026),
                                (a1x + ux * 0.026, y1_ + 0.026, a1z + uz * 0.026), (a0x + ux * 0.026, y0_ + 0.026, a0z + uz * 0.026)],
                           "plinth_dark_de", out_n=(0.0, 1.0, 0.0), uvs=[(0, 0), (1, 0), (1, 0.08), (0, 0.08)])
                _emit_quad(sc, [(a0x - ux * 0.026, y0_ - 0.026, a0z - uz * 0.026), (a1x - ux * 0.026, y1_ - 0.026, a1z - uz * 0.026),
                                (a1x - ux * 0.026, y1_ + 0.026, a1z - uz * 0.026), (a0x - ux * 0.026, y0_ + 0.026, a0z - uz * 0.026)],
                           "plinth_dark_de", out_n=(-ux, 0.0, -uz), uvs=[(0, 0), (1, 0), (1, 0.08), (0, 0.08)])
        # vertical bracket posts from balustrade face to bar + scroll finials at both ends
        for (rb_x, rb_z), rb_y in inner_rail:
            for hb_off, hh_ in ((0.10, 0.10), (0.38, 0.10)):
                _emit_quad(sc, [(rb_x - ux * 0.028, rb_y + hb_off - 0.04, rb_z - uz * 0.028), (rb_x + ux * 0.028, rb_y + hb_off - 0.04, rb_z + uz * 0.028),
                                (rb_x + ux * 0.028, rb_y + hb_off + hh_, rb_z + uz * 0.028), (rb_x - ux * 0.028, rb_y + hb_off + hh_, rb_z - uz * 0.028)],
                           "plinth_dark_de", out_n=(-ux * su_side, 0.0, -uz * su_side), uvs=[(0, 0), (1, 0), (1, 0.2), (0, 0.2)])
        for (rb_x, rb_z), rb_y in (inner_rail[0], inner_rail[-1]):
            add_world_cyl(sc, rb_x, rb_z, rb_y + 0.08, rb_y + 0.25, 0.055, "plinth_dark_de", segs=6, cap_top=True)
        # Cycle 7: cast-iron stair lanterns on the 4 newel piers (warm glowing cage + pyramid cap)
        for (vv, yp_) in pier_tops:
            lx_, lz_ = W(uc_edge, vv)
            post_h = 1.18
            add_world_cyl(sc, lx_, lz_, yp_ - 0.05, yp_ + post_h, 0.040, "plinth_dark_de", segs=6, cap_top=False)
            add_world_cyl(sc, lx_, lz_, yp_ + 0.02, yp_ + 0.15, 0.085, "plinth_dark_de", segs=6, cap_top=True)
            hy0, hy1 = yp_ + post_h, yp_ + post_h + 0.34
            add_world_box(sc, lx_ - 0.095, hy0, lz_ - 0.095, lx_ + 0.095, hy0 + 0.05, lz_ + 0.095, "plinth_dark_de", skip_bottom=False)
            add_world_box(sc, lx_ - 0.070, hy0 + 0.05, lz_ - 0.070, lx_ + 0.070, hy1 - 0.06, lz_ + 0.070, "LampGlowWarmDE", skip_bottom=False)
            for (cxs, czs) in ((-0.086, -0.086), (0.086, -0.086), (0.086, 0.086), (-0.086, 0.086)):
                add_world_box(sc, lx_ + cxs - 0.014, hy0 + 0.04, lz_ + czs - 0.014,
                              lx_ + cxs + 0.014, hy1 - 0.04, lz_ + czs + 0.014, "plinth_dark_de", skip_bottom=False)
            # pyramid cap + finial ball
            apex_ = (lx_, hy1 + 0.15, lz_)
            bx_ = 0.115
            for (ax_, az_) in ((-bx_, -bx_), (bx_, -bx_), (bx_, bx_), (-bx_, bx_)):
                pass
            c00 = (lx_ - bx_, hy1 - 0.04, lz_ - bx_); c10 = (lx_ + bx_, hy1 - 0.04, lz_ - bx_)
            c11 = (lx_ + bx_, hy1 - 0.04, lz_ + bx_); c01 = (lx_ - bx_, hy1 - 0.04, lz_ + bx_)
            _emit_tri(sc, [c00, c10, apex_], "plinth_dark_de", out_n=(-0.5, 0.7, -0.5))
            _emit_tri(sc, [c10, c11, apex_], "plinth_dark_de", out_n=(0.5, 0.7, -0.5))
            _emit_tri(sc, [c11, c01, apex_], "plinth_dark_de", out_n=(0.5, 0.7, 0.5))
            _emit_tri(sc, [c01, c00, apex_], "plinth_dark_de", out_n=(-0.5, 0.7, 0.5))
            add_world_cyl(sc, lx_, lz_, apex_[1] - 0.02, apex_[1] + 0.09, 0.032, "plinth_dark_de", segs=6, cap_top=True)

    # 3) Low stone retaining wall along downhill outer edge v=-20.6 + two side stubs
    #    (shared strips) with periodic piers and overhanging cap stones
    wall_runs = [("u", (-5.2, 6.4), -20.7, 0.62), ("v", (-17.2, -20.7), -5.3, 0.62), ("v", (-17.2, -20.7), 6.5, 0.62)]
    for orient, span_uv, fixed_c, cap_h in wall_runs:
        a0, a1 = span_uv
        steps_ = 4
        rows_in, rows_out, rows_cap = [], [], []
        for k in range(steps_ + 1):
            t = k / float(steps_)
            cc = a0 + (a1 - a0) * t
            uu = cc if orient == "u" else fixed_c
            vv = fixed_c if orient == "u" else cc
            pa_ = W(uu, vv)
            g_ = float(sc.fsb.surface_y(pa_[0], pa_[1], mode="max_ground"))
            if orient == "u":
                pin1 = W(uu, vv + 0.22); pin2 = W(uu, vv - 0.22)
            else:
                pin1 = W(uu + 0.22, vv); pin2 = W(uu - 0.22, vv)
            ytop = g_ + cap_h
            ybot = g_ - 0.55
            s = cc
            rows_in.append([(pin1[0], ybot, pin1[1], s, 0.0), (pin1[0], ytop, pin1[1], s, 0.8)])
            rows_out.append([(pin2[0], ybot, pin2[1], s, 0.0), (pin2[0], ytop, pin2[1], s, 0.8)])
            rows_cap.append([(W(uu, vv - 0.32)[0], ytop + 0.02, W(uu, vv - 0.32)[1], s, 0.0) if orient == "u" else (W(uu - 0.32, vv)[0], ytop + 0.02, W(uu - 0.32, vv)[1], s, 0.0),
                             (W(uu, vv + 0.32)[0], ytop + 0.02, W(uu, vv + 0.32)[1], s, 0.5) if orient == "u" else (W(uu + 0.32, vv)[0], ytop + 0.02, W(uu + 0.32, vv)[1], s, 0.5)])
        # face toward plaza: for 'u' run toward +v; for 'v' runs toward centre (u sign depends on side)
        if orient == "u":
            _emit_strip_shared(sc, rows_in, "stone_wall_de", want_n=(vx, 0.0, vz), smooth=False)
            _emit_strip_shared(sc, rows_out, "stone_wall_de", want_n=(-vx, 0.0, -vz), smooth=False)
            _emit_strip_shared(sc, rows_cap, "ConcreteLightDE", want_n=(0.0, 1.0, 0.0), smooth=True)
        else:
            sgn_n = 1.0 if fixed_c < 0 else -1.0
            _emit_strip_shared(sc, rows_in, "stone_wall_de", want_n=(-ux * sgn_n, 0.0, -uz * sgn_n), smooth=False)
            _emit_strip_shared(sc, rows_out, "stone_wall_de", want_n=(ux * sgn_n, 0.0, uz * sgn_n), smooth=False)
            _emit_strip_shared(sc, rows_cap, "ConcreteLightDE", want_n=(0.0, 1.0, 0.0), smooth=True)
        # piers along the wall with cap stones
        np_ = 7 if orient == "u" else 3
        for k in range(np_):
            t = (k + 0.5) / float(np_)
            cc = a0 + (a1 - a0) * t
            uu = cc if orient == "u" else fixed_c
            vv = fixed_c if orient == "u" else cc
            pa_ = W(uu, vv)
            g_ = float(sc.fsb.surface_y(pa_[0], pa_[1], mode="max_ground"))
            yt = g_ + cap_h + 0.46
            sx_u, sx_v = (0.56, 0.56) if orient == "u" else (0.56, 0.56)
            lbox(uu, vv, sx_u, sx_v, g_ - 0.45, yt, "SandstoneBuffDE", skip_bottom=True)
            lbox(uu, vv, sx_u + 0.18, sx_v + 0.18, yt, yt + 0.13, "ConcreteLightDE", skip_bottom=True)

    # 4) Street furniture on the plaza: benches, planters, notice board, lamp, bin, bike hoops
    furn = [("bench", -2.8, -16.8, -20.0), ("bench", 4.0, -17.2, -20.0),
            ("planter", -4.0, -14.3, 0.0), ("planter", 5.0, -14.4, 0.5),
            ("board", -1.7, -21.3, -20.0), ("lamp", 5.6, -21.0, 0.0),
            ("bin", 2.0, -21.0, 0.0), ("bike", -6.2, -15.4, -23.4)]
    for kind, lu, lv, yw in furn:
        x, z = W(lu, lv)
        if tm_is_asphalt(sc.fsb, x, z):
            continue
        if kind == "bench":
            add_lean_bench(sc, x, z, yw)
        elif kind == "planter":
            try:
                add_lean_planter(sc, (x, z), yaw=yw, base_y=ground_min(sc, x, z, 0.5) - 0.06, radius=0.68, height=0.56, with_shrub=True, seed=int(abs(x)) % 97)
            except Exception:
                pass
        elif kind == "board":
            gy = ground_min(sc, x, z, 0.4)
            add_world_cyl(sc, x, z, gy - 0.35, gy + 2.05, 0.045, "GalvSteelDE", segs=6, cap_top=True)
            add_oriented_bar(sc, x, gy + 1.48, z, math.radians(yaw) + math.pi * 0.5, 1.24, 0.09, 0.82, "PorchTimberDE")
            try:
                skey = sc.mat_bank.make_shop_sign_tex("ST. LAURENTIUS", bg_rgb=(238, 232, 212), fg_rgb=(34, 44, 62))
                for sg in (-1.0, 1.0):
                    cx_ = x + sg * 0.055 * vx; cz_ = z + sg * 0.055 * vz
                    hw_, hh_ = 0.86, 0.36
                    pts = [(cx_ + ux * hw_, gy + 1.48 + hh_, cz_ + uz * hw_), (cx_ - ux * hw_, gy + 1.48 + hh_, cz_ - uz * hw_),
                           (cx_ - ux * hw_, gy + 1.48 - hh_, cz_ - uz * hw_), (cx_ + ux * hw_, gy + 1.48 - hh_, cz_ + uz * hw_)]
                    _emit_quad(sc, pts, skey, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(vx * sg, 0.0, vz * sg))
            except Exception:
                pass
        elif kind == "lamp":
            if sc.register_lamp(x, z, min_dedup_m=10.0):
                gy = ground_min(sc, x, z, 0.35)
                add_world_cyl(sc, x, z, gy - 0.55, gy + 4.4, 0.065, "GalvSteelDE", segs=6, cap_top=True)
                add_world_box(sc, x - 0.34, gy + 4.36, z - 0.15, x + 0.34, gy + 4.50, z + 0.15, "plinth_dark_de", skip_bottom=False)
        elif kind == "bin":
            add_litter_bin(sc, x, z)
        elif kind == "bike":
            add_bike_rack(sc, x, z, yaw)
    return {"cells": cell_ok}


def build_zionskirche_plaza(sc, footprints):
    """Cycle 5 paved church forecourt at the Zionskirche SE gable (local frame
    ox=6406.1, oz=-9823.7, yaw=-52.0). Fine 0.96 m shared-vertex stone paving with a
    warm axial runner toward the gable entrance, shared-strip retaining walls with
    piers + overhanging caps, benches, planters, parish notice board, lamp, bin, bike hoops."""
    ox, oz, yaw = 6406.1, -9823.7, -52.0
    to_w, _, (ux, uz, vx, vz) = _uv_helpers(ox, oz, yaw)

    def W(u, v):
        p = to_w(u, v, 0)
        return (p[0], p[2])

    def gy_at(u, v):
        x, z = W(u, v)
        return float(sc.fsb.surface_y(x, z, mode="max_ground"))

    def lbox(u_c, v_c, su, sv, y0, y1, mat, skip_bottom=True):
        x, z = W(u_c, v_c)
        _box_oriented(sc, x, z, yaw, -su * 0.5, su * 0.5, -sv * 0.5, sv * 0.5, y0, y1, mat, skip_bottom=skip_bottom)

    # 1) Fine shared-vertex paving u[25.1 .. 32.8], v[-4.4 .. 3.5]
    u0, u1, v0, v1 = 25.1, 32.8, -4.4, 3.5
    nu, nv = 7, 7
    nodes = [[W(u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * j / nv) for j in range(nv + 1)] for i in range(nu + 1)]

    def pmat(ix, iz):
        uc = u0 + (u1 - u0) * (ix + 0.5) / nu
        vc = v0 + (v1 - v0) * (iz + 0.5) / nv
        qs = [nodes[ix][iz], nodes[ix + 1][iz], nodes[ix + 1][iz + 1], nodes[ix][iz + 1]]
        if any(tm_is_asphalt(sc.fsb, q[0], q[1]) for q in qs):
            return None
        if footprints and not all(_clear_of_polys(q[0], q[1], footprints, margin=0.25) for q in qs):
            return None
        # warm axial runner from the entrance toward the plaza + edge band
        if abs(vc + 0.35) <= 1.15:
            return "block_warm_de"
        return "concrete_block_de" if (iz % 2 == 0) else "cobble_cool_de"
    cell_ok = _drape_grid_shared(sc, nodes, pmat, y_lift=0.045, uv_s=2.2, skirt_depth=0.40)

    # 2) Entrance walkway from gable porch to plaza (shared draped ribbon) + 2 stone steps
    cols = []
    for k in range(4):
        uu = 23.7 + (25.2 - 23.7) * k / 3.0
        cols.append([W(uu, -1.7), W(uu, 1.1)])
    keep = []
    for k in range(3):
        qs = [cols[k][0], cols[k][1], cols[k + 1][1], cols[k + 1][0]]
        keep.append(all(not tm_is_asphalt(sc.fsb, q[0], q[1]) for q in qs))
    _drape_ribbon_shared(sc, cols, keep, "block_warm_de", y_lift=0.050, uv_s=2.0, skirt_depth=0.34)
    # two broad granite steps descending from plaza edge (u=25.1) to gable threshold
    y_a = gy_at(25.25, -0.3) + 0.09
    y_b = gy_at(24.55, -0.3) + 0.10
    for (uu0, uu1, yt_, mat_) in ((24.30, 24.80, y_b, "cobble_cool_de"), (24.80, 25.30, (y_a + y_b) * 0.5 + 0.02, "cobble_cool_de")):
        va, vb_ = -1.85, 1.25
        p0_ = W(uu0, va); p1_ = W(uu1, va); p2_ = W(uu1, vb_); p3_ = W(uu0, vb_)
        _emit_quad(sc, [(p0_[0], yt_, p0_[1]), (p1_[0], yt_, p1_[1]), (p2_[0], yt_, p2_[1]), (p3_[0], yt_, p3_[1])],
                   mat_, out_n=(0.0, 1.0, 0.0), uvs=[(0, 0), (1.0, 0), (1.0, 1.6), (0, 1.6)])
        # riser facing toward the church (-u)
        g_dn = min(gy_at(uu0, va), gy_at(uu0, vb_)) - 0.30
        _emit_quad(sc, [(p0_[0], g_dn, p0_[1]), (p3_[0], g_dn, p3_[1]), (p3_[0], yt_, p3_[1]), (p0_[0], yt_, p0_[1])],
                   "ConcreteLightDE", out_n=(-ux, 0.0, -uz), uvs=[(0, 0), (1.8, 0), (1.8, 0.4), (0, 0.4)])
    # stair cheek piers at the two ends of the entrance steps + granite nosing + handrails
    step_tops = ((24.30, y_b), (24.80, (y_a + y_b) * 0.5 + 0.02))
    for (uu0, yt_) in step_tops:
        va, vb_ = -1.85, 1.25
        p0_ = W(uu0, va); p1_ = W(uu0 + 0.11, va); p2_ = W(uu0 + 0.11, vb_); p3_ = W(uu0, vb_)
        _emit_quad(sc, [(p0_[0], yt_ + 0.014, p0_[1]), (p1_[0], yt_ + 0.014, p1_[1]),
                        (p2_[0], yt_ + 0.014, p2_[1]), (p3_[0], yt_ + 0.014, p3_[1])],
                   "DormerTrimDE", out_n=(0.0, 1.0, 0.0), uvs=[(0, 0), (0.1, 0), (0.1, 1.7), (0, 1.7)])
    for vv in (-1.98, 1.38):
        g_ = gy_at(24.8, vv)
        ycap = max(y_a, g_) + 0.65
        lbox(24.8, vv, 0.52, 0.52, g_ - 0.45, ycap - 0.13, "SandstoneBuffDE", skip_bottom=True)
        lbox(24.8, vv, 0.70, 0.70, ycap - 0.13, ycap, "ConcreteLightDE", skip_bottom=True)
        # lean steel handrail: 2 posts + sloped top bar along the stoop
        hx_a, hz_a = W(24.25, vv)
        hx_b, hz_b = W(25.15, vv)
        ha_top = y_a + 0.88
        hb_top = y_b + 0.88
        for (px_, pz_, ptop_) in ((hx_a + 0.0, hz_a + 0.0, max(y_b, g_) + 0.84), (hx_b + 0.0, hz_b + 0.0, y_a + 0.84)):
            _box_oriented(sc, px_, pz_, yaw, -0.03, 0.03, -0.03, 0.03, min(y_b, y_a, g_) - 0.10, ptop_, "BenchSteelDE", skip_bottom=False)
        # sloped top rail (2 side faces + top face)
        for (off_u, face_sgn) in ((-0.028, -1.0), (0.028, 1.0)):
            q0 = (hx_a + ux * off_u, max(y_b, g_) + 0.84, hz_a + uz * off_u)
            q1 = (hx_b + ux * off_u, y_a + 0.84, hz_b + uz * off_u)
            _emit_quad(sc, [(q0[0], q0[1], q0[2]), (q1[0], q1[1], q1[2]),
                            (q1[0], q1[1] + 0.05, q1[2]), (q0[0], q0[1] + 0.05, q0[2])],
                       "BenchSteelDE", out_n=(ux * face_sgn, 0.0, uz * face_sgn), uvs=[(0, 0), (1, 0), (1, 0.1), (0, 0.1)])
        q0 = (hx_a - ux * 0.028, max(y_b, g_) + 0.89, hz_a - uz * 0.028)
        q1 = (hx_b - ux * 0.028, y_a + 0.89, hz_b - uz * 0.028)
        q2 = (hx_b + ux * 0.028, y_a + 0.89, hz_b + uz * 0.028)
        q3 = (hx_a + ux * 0.028, max(y_b, g_) + 0.89, hz_a + uz * 0.028)
        _emit_quad(sc, [q0, q1, q2, q3], "BenchSteelDE", out_n=(0.0, 1.0, 0.0), uvs=[(0, 0), (1, 0), (1, 0.08), (0, 0.08)])
        # Cycle 10: mid-post + scrolled finial balls on both end posts of the stoop handrail
        mx_p, mz_p = 0.5 * (hx_a + hx_b), 0.5 * (hz_a + hz_b)
        my_lo = 0.5 * (max(y_b, g_) + y_b) + 0.84
        _box_oriented(sc, mx_p, mz_p, yaw, -0.028, 0.028, -0.028, 0.028, my_lo - 0.78, my_lo - 0.02, "BenchSteelDE", skip_bottom=False)
        for (px_, pz_, ptop_) in ((hx_a, hz_a, max(y_b, g_) + 0.84), (hx_b, hz_b, y_a + 0.84)):
            add_world_cyl(sc, px_, pz_, ptop_ + 0.03, ptop_ + 0.15, 0.052, "BenchSteelDE", segs=6, cap_top=True)

    # 3) Low stone walls along uphill edge (v=+3.95) and outer end (u=33.6) with piers + caps
    wall_runs = [("u", (25.0, 33.2), 3.95, 0.55), ("v", (-4.5, 3.8), 33.6, 0.55)]
    for orient, span_uv, fixed_c, cap_h in wall_runs:
        a0, a1 = span_uv
        steps_ = 4
        rows_in, rows_out, rows_cap = [], [], []
        for k in range(steps_ + 1):
            t = k / float(steps_)
            cc = a0 + (a1 - a0) * t
            uu = cc if orient == "u" else fixed_c
            vv = fixed_c if orient == "u" else cc
            pa_ = W(uu, vv)
            g_ = float(sc.fsb.surface_y(pa_[0], pa_[1], mode="max_ground"))
            if orient == "u":
                pin1 = W(uu, vv - 0.22); pin2 = W(uu, vv + 0.22)
                c1 = W(uu, vv - 0.32); c2 = W(uu, vv + 0.32)
            else:
                pin1 = W(uu - 0.22, vv); pin2 = W(uu + 0.22, vv)
                c1 = W(uu - 0.32, vv); c2 = W(uu + 0.32, vv)
            ytop = g_ + cap_h
            ybot = g_ - 0.55
            rows_in.append([(pin1[0], ybot, pin1[1], cc, 0.0), (pin1[0], ytop, pin1[1], cc, 0.7)])
            rows_out.append([(pin2[0], ybot, pin2[1], cc, 0.0), (pin2[0], ytop, pin2[1], cc, 0.7)])
            rows_cap.append([(c1[0], ytop + 0.02, c1[1], cc, 0.0), (c2[0], ytop + 0.02, c2[1], cc, 0.5)])
        if orient == "u":
            _emit_strip_shared(sc, rows_in, "stone_wall_de", want_n=(-vx, 0.0, -vz), smooth=False)
            _emit_strip_shared(sc, rows_out, "stone_wall_de", want_n=(vx, 0.0, vz), smooth=False)
        else:
            _emit_strip_shared(sc, rows_in, "stone_wall_de", want_n=(-ux, 0.0, -uz), smooth=False)
            _emit_strip_shared(sc, rows_out, "stone_wall_de", want_n=(ux, 0.0, uz), smooth=False)
        _emit_strip_shared(sc, rows_cap, "ConcreteLightDE", want_n=(0.0, 1.0, 0.0), smooth=True)
        np_ = 5 if orient == "u" else 5
        for k in range(np_):
            t = (k + 0.5) / float(np_)
            cc = a0 + (a1 - a0) * t
            uu = cc if orient == "u" else fixed_c
            vv = fixed_c if orient == "u" else cc
            pa_ = W(uu, vv)
            g_ = float(sc.fsb.surface_y(pa_[0], pa_[1], mode="max_ground"))
            yt = g_ + cap_h + 0.42
            lbox(uu, vv, 0.54, 0.54, g_ - 0.45, yt, "SandstoneBuffDE", skip_bottom=True)
            lbox(uu, vv, 0.72, 0.72, yt, yt + 0.13, "ConcreteLightDE", skip_bottom=True)

    # 4) Furniture
    furn = [("bench", 29.4, 2.7, yaw), ("bench", 27.0, 2.7, yaw),
            ("planter", 31.8, -3.4, 0.0), ("planter", 26.2, -3.6, 0.4),
            ("board", 32.2, 2.9, yaw), ("lamp", 25.8, 3.0, 0.0),
            ("bin", 30.6, -3.8, 0.0), ("bike", 32.6, -1.2, yaw + 90.0)]
    for kind, lu, lv, yw in furn:
        x, z = W(lu, lv)
        if tm_is_asphalt(sc.fsb, x, z):
            continue
        if kind == "bench":
            add_lean_bench(sc, x, z, yw + 180.0)
        elif kind == "planter":
            try:
                add_lean_planter(sc, (x, z), yaw=yw, base_y=ground_min(sc, x, z, 0.5) - 0.06, radius=0.68, height=0.56, with_shrub=True, seed=int(abs(z)) % 97)
            except Exception:
                pass
        elif kind == "board":
            gy = ground_min(sc, x, z, 0.4)
            add_world_cyl(sc, x, z, gy - 0.35, gy + 2.05, 0.045, "GalvSteelDE", segs=6, cap_top=True)
            add_oriented_bar(sc, x, gy + 1.48, z, math.radians(yaw) + math.pi * 0.5, 1.24, 0.09, 0.82, "PorchTimberDE")
            try:
                skey = sc.mat_bank.make_shop_sign_tex("ZIONSKIRCHE", bg_rgb=(238, 232, 212), fg_rgb=(34, 44, 62))
                for sg in (-1.0, 1.0):
                    cx_ = x + sg * 0.055 * ux; cz_ = z + sg * 0.055 * uz
                    hw_, hh_ = 0.86, 0.36
                    pts = [(cx_ + ux * hw_, gy + 1.48 + hh_, cz_ + uz * hw_), (cx_ - ux * hw_, gy + 1.48 + hh_, cz_ - uz * hw_),
                           (cx_ - ux * hw_, gy + 1.48 - hh_, cz_ - uz * hw_), (cx_ + ux * hw_, gy + 1.48 - hh_, cz_ + uz * hw_)]
                    _emit_quad(sc, pts, skey, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(vx * sg, 0.0, vz * sg))
            except Exception:
                pass
        elif kind == "lamp":
            if sc.register_lamp(x, z, min_dedup_m=10.0):
                gy = ground_min(sc, x, z, 0.35)
                add_world_cyl(sc, x, z, gy - 0.55, gy + 4.4, 0.065, "GalvSteelDE", segs=6, cap_top=True)
                add_world_box(sc, x - 0.34, gy + 4.36, z - 0.15, x + 0.34, gy + 4.50, z + 0.15, "plinth_dark_de", skip_bottom=False)
        elif kind == "bin":
            add_litter_bin(sc, x, z)
        elif kind == "bike":
            add_bike_rack(sc, x, z, yw)
    return {"cells": cell_ok}


# ---------------------------------------------------------------------------
# Main per-building entry
# ---------------------------------------------------------------------------
def add_building_custom(scene, b, idx, block_key, rect, footprints):
    nm = (b.get("name") or "").strip()
    btype = (b.get("building_type") or "").lower()
    area = float(b.get("area_m2") or 80.0)
    cx0, cz0 = float(b["cx"]), float(b["cz"])
    dens = KIT_DENSITY.get(pkey(block_key), 0.85)
    spec = make_spec(b, dens)
    hero = spec.get("hero")

    if hero == "zionskirche":
        info = build_zionskirche(scene, b, rect)
        footprints.append((info["cx"], info["cz"], info["r"]))
        return "hero"
    if hero == "laurentius":
        info = build_laurentius(scene, b, rect)
        footprints.append((info["cx"], info["cz"], info["r"]))
        return "hero"

    # footprint fitting (Cycle 3: NEVER clip at internal block cuts; only outer sector bbox)
    raw = b.get("polygon_world") or []
    if len(raw) < 3:
        return None
    is_tiny = area < 12.0
    min_area = max(0.8, min(3.2, area * 0.55)) if is_tiny else 5.0
    pad = 0.25 if is_tiny else 0.32
    max_pts = 4 if is_tiny else (8 if area < 380 else 10)
    fp = fit_footprint_clear(scene, raw, OUTER_FIT_RECT,
                             min_area=min_area, pad=pad, max_pts=max_pts)
    if fp is None:
        return None
    n = len(fp)
    rng = random.Random(int(round(cx0 * 131.0)) * 31 + int(round(cz0 * 97.0)) + 7)
    bname = (b.get("id") or f"b_{idx}").replace("/", "_").replace(" ", "_")[-22:]
    if is_tiny:
        # minimal flat garden shed shell
        spec["role"] = "garage"
        spec["garage"] = True
        spec["wall"] = "plaster_grey_de" if idx % 2 == 0 else "plaster_warm_de"
        spec["roof"] = "flat"
        spec["floors"] = 1
        spec["floor_h"] = 2.35
        spec["plinth_h"] = 0.20
        spec["skip_plinth"] = True
        spec["deck_mat"] = "concrete_conc"
        spec["sign"] = None
        spec["shopfront"] = False
        bh = build_shell(scene, fp, spec, idx, f"{block_key}_{idx:03d}", )
        footprints.append((bh["cx"], bh["cz"], max(math.hypot(p[0] - bh["cx"], p[1] - bh["cz"]) for p in fp) + 0.2))
        return bh

    if hero == "fatih":
        bh = build_fatih(scene, b, fp, spec, idx)
        footprints.append((bh["cx"], bh["cz"], max(math.hypot(p[0] - bh["cx"], p[1] - bh["cz"]) for p in fp) + 0.3))
        return bh

    if hero == "sporthalle":
        bh = build_shell(scene, fp, spec, idx, f"{block_key}_{idx:03d}")
        decorate_sports_hall(scene, bh, spec, idx)
        add_roof_clutter(scene, bh, spec, idx, rng)
        footprints.append((bh["cx"], bh["cz"], max(math.hypot(p[0] - bh["cx"], p[1] - bh["cz"]) for p in fp) + 0.4))
        return bh

    # Generic building
    bh = build_shell(scene, fp, spec, idx, f"{block_key}_{idx:03d}")
    if spec.get("skylight_strip") is None:
        pass
    add_windows(scene, bh, spec, idx, rng)
    if spec.get("shopfront"):
        add_shopfront(scene, bh, spec, idx)
    add_facade_kit(scene, bh, spec, idx, rng, density=dens)
    add_garden_kit(scene, bh, spec, idx, rng, rect=OUTER_FIT_RECT, polys=None, footprints=footprints)
    add_roof_clutter(scene, bh, spec, idx, rng)
    r_fp = max(math.hypot(p[0] - bh["cx"], p[1] - bh["cz"]) for p in fp) + 0.25
    footprints.append((bh["cx"], bh["cz"], r_fp))
    return bh


# ---------------------------------------------------------------------------
# Street furniture / curbs / crossings / lamps / signs / rails
# ---------------------------------------------------------------------------
def ensure_clear_pts(scene, pts, pad=1.3, max_r=6.0):
    out = []
    for (wx, wz) in pts:
        if is_clear_of_asphalt(scene, wx, wz, pad=pad):
            out.append((wx, wz))
            continue
        found = None
        for r in (0.6, 1.2, 1.8, 2.4, 3.2, 4.0, 5.0, 6.0):
            if r > max_r:
                break
            for ang in range(0, 360, 30):
                a = math.radians(ang)
                tx, tz = wx + math.cos(a) * r, wz + math.sin(a) * r
                if is_clear_of_asphalt(scene, tx, tz, pad=pad):
                    found = (tx, tz)
                    break
            if found:
                break
        if found:
            out.append(found)
    return out


def add_safe_curb(scene, pts):
    c = ensure_clear_pts(scene, pts, pad=1.35, max_r=5.0)
    if len(c) < 2:
        return False
    clean = [c[0]]
    for p in c[1:]:
        d = math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1])
        if d > 1.5:
            if d > 14.0:
                return False
            clean.append(p)
    if len(clean) < 2:
        return False
    total = sum(math.hypot(clean[i + 1][0] - clean[i][0], clean[i + 1][1] - clean[i][1]) for i in range(len(clean) - 1))
    if total < 15.0 or total > 44.0:
        return False
    ys = [sample_ground_y(scene.fsb, x, z) for x, z in clean]
    if max(ys) - min(ys) > 0.9:
        return False
    prev_step = None
    for i in range(len(clean) - 1):
        x0, z0 = clean[i]
        x1, z1 = clean[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        ns = max(1, int(math.ceil(seg)))
        py = sample_ground_y(scene.fsb, x0, z0)
        for k in range(1, ns + 1):
            t = k / float(ns)
            y = sample_ground_y(scene.fsb, x0 + (x1 - x0) * t, z0 + (z1 - z0) * t)
            step = y - py
            if abs(step) > 0.028:
                return False
            if prev_step is not None and abs(step - prev_step) > 0.048:
                return False
            prev_step = step
            py = y
        if tm_is_asphalt(scene.fsb, (x0 + x1) * 0.5, (z0 + z1) * 0.5):
            return False
    try:
        scene.add_curb_ribbon(clean, width=2.10, gutter_w=0.0, curb_h=0.12, skirt_depth=0.28, style="granite_de", guard_asphalt=False)
        return True
    except Exception as exc:
        print("  curb warn:", exc)
        return False


def add_stvo_sign_safe(scene, pos_xz, yaw, code="Z205", height=2.2):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if tm_is_asphalt(scene.fsb, wx, wz) or not is_clear_of_asphalt(scene, wx, wz, pad=0.75):
        return False
    gmin = min(float(scene.fsb.surface_y(wx + ox, wz + oz, mode="max_ground")) for ox in (-0.3, 0, 0.3) for oz in (-0.3, 0, 0.3))
    anchor_y = gmin - 0.22
    c0 = scene.to_local(wx, anchor_y, wz)
    scene.mesh.add_cylinder_world(c0[0], c0[1], anchor_y - scene.anchor_y,
                                  (gmin - scene.anchor_y) + height + 0.08, 0.032, "GalvSteelDE", segs=6, cap_top=True)
    pw, ph = (0.72, 0.66) if code in ("Z205", "Z101") else ((0.60, 0.60) if code == "Z350" else (0.64, 0.64))
    u0, v0, u1, v1 = STVO_ATLAS_UV.get(code, STVO_ATLAS_UV["Z205"])
    hw, hh = pw * 0.5, ph * 0.5
    g_plate = gmin + height - 0.40
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), -math.sin(rad)
    rx, ry = fy, -fx

    def loc_pt(u_f, v_z, off):
        wx_ = wx + (fx * off + rx * u_f)
        wz_ = wz - (fy * off + ry * u_f)
        return scene.to_local(wx_, g_plate + v_z, wz_)

    p_tl = loc_pt(-hw, hh, 0.02)
    p_tr = loc_pt(hw, hh, 0.02)
    p_bl = loc_pt(-hw, -hh, 0.02)
    p_br = loc_pt(hw, -hh, 0.02)
    p_tl_b = loc_pt(-hw, hh, 0.008)
    p_tr_b = loc_pt(hw, hh, 0.008)
    p_bl_b = loc_pt(-hw, -hh, 0.008)
    p_br_b = loc_pt(hw, -hh, 0.008)
    # front (normal check)
    la, lb, lc, ld = p_bl, p_br, p_tr, p_tl
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    if fnx * fx + fny * (-fy) >= 0.0:
        pts = (la, lb, lc, ld)
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        pts = (lb, la, ld, lc)
        uvs = [(u1, v0), (u0, v0), (u0, v1), (u1, v1)]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], "StvoSignsAtlasDE", uvs=uvs, smooth=False)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_br_b, p_bl_b, p_tl_b, p_tr_b)],
                        "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    scene.prop_anchors.append({
        "kind": f"stvo_{code}", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3), "embed_m": 0.22,
    })
    return True


def add_traffic_signal(scene, wx, wz, yaw_deg):
    if tm_is_asphalt(scene.fsb, wx, wz) or not is_clear_of_asphalt(scene, wx, wz, pad=0.75):
        return False
    gy = sample_ground_y(scene.fsb, wx, wz)
    add_world_cyl(scene, wx, wz, gy - 0.55, gy + 3.65, 0.070, "GalvSteelDE", segs=6, cap_top=True)
    add_world_cyl(scene, wx, wz, gy - 0.55, gy + 0.25, 0.15, "plinth_dark_de", segs=6, cap_top=True)
    rad = math.radians(yaw_deg)
    hx = wx + math.cos(rad) * 0.12
    hz = wz - math.sin(rad) * 0.12
    add_oriented_bar(scene, hx, gy + 3.15, hz, rad, 0.32, 0.22, 0.95, "TrafficSignalBlackDE")
    for k, mat in enumerate(("SignalRedDE", "SignalAmberDE", "SignalGreenDE")):
        ly = gy + 3.45 - k * 0.30
        lx = wx + math.cos(rad) * 0.235
        lz = wz - math.sin(rad) * 0.235
        add_oriented_bar(scene, lx, ly, lz, rad, 0.20, 0.05, 0.20, mat)
    scene.prop_anchors.append({
        "kind": "traffic_signal", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3),
        "bottom_y": round(gy - 0.55, 3), "embed_m": 0.55,
    })
    return True


def add_lamp_row_custom(scene, pts_xz, spacing=30.0, height=8.2, min_dedup_m=11.0):
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if not pts:
        return 0
    spacing = max(4.0, float(spacing))
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    stations = []
    if total < 1e-3:
        stations = [pts[0]]
    else:
        n_l = max(1, int(math.floor(total / spacing)))
        for k in range(n_l + 1):
            s_t = k * (total / max(1, n_l))
            for i in range(len(pts) - 1):
                if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                    seg = max(1e-6, cum[i + 1] - cum[i])
                    t = max(0.0, min(1.0, (s_t - cum[i]) / seg))
                    stations.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                                     pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t))
                    break
    placed = 0
    for (wx0, wz0) in stations:
        if not is_clear_of_asphalt(scene, wx0, wz0, pad=1.0):
            found = None
            for r in (1.4, 2.4, 3.4):
                for k in range(8):
                    a = math.tau * k / 8.0
                    tx, tz = wx0 + math.cos(a) * r, wz0 + math.sin(a) * r
                    if is_clear_of_asphalt(scene, tx, tz, pad=1.0):
                        found = (tx, tz)
                        break
                if found:
                    break
            if found is None:
                continue
            wx0, wz0 = found
        if not scene.register_lamp(wx0, wz0, min_dedup_m=min_dedup_m):
            continue
        placed += 1
        gy = ground_min(scene, wx0, wz0, r=0.35)
        add_world_cyl(scene, wx0, wz0, gy - 0.55, gy + 0.26, 0.15, "plinth_dark_de", segs=6, cap_top=True)
        add_world_cyl(scene, wx0, wz0, gy - 0.55, gy + height, 0.068, "GalvSteelDE", segs=6, cap_top=True)
        # compact luminaire head directly on pole (welded, always grounded)
        add_world_box(scene, wx0 - 0.36, gy + height - 0.02, wz0 - 0.16, wx0 + 0.36, gy + height + 0.13, wz0 + 0.16, "plinth_dark_de", skip_bottom=False)
        add_world_box(scene, wx0 - 0.27, gy + height - 0.06, wz0 - 0.11, wx0 + 0.27, gy + height - 0.025, wz0 + 0.11, "SpandrelPanelDE", skip_bottom=False)
        scene.prop_anchors.append({
            "kind": "lamp", "pos_xz": (round(wx0, 2), round(wz0, 2)),
            "min_ground_y": round(gy, 3), "anchor_y": round(gy - 0.55, 3),
            "bottom_y": round(gy - 0.55, 3), "embed_m": 0.55,
        })
    return placed


def add_hedge_safe(scene, pts_xz, height=1.05, width=0.82, seed=42, footprints=None, style="privet_trimmed", max_segments=1):
    if footprints is None:
        footprints = []
    if len(pts_xz) < 2:
        return 0
    clear_pad = width * 0.5 + 0.85
    samples = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(seg / 0.45)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    runs = []
    cur = []
    for (x, z) in samples:
        ok = (is_clear_of_asphalt(scene, x, z, pad=clear_pad)
              and is_clear_of_boxes(x, z, footprints, margin=width * 0.5 + 1.2))
        if ok:
            cur.append((x, z))
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
    if len(cur) >= 2:
        runs.append(cur)
    made = 0
    for run in runs:
        trimmed = []
        acc = 0.0
        for i, pt in enumerate(run):
            if i > 0:
                acc += math.hypot(pt[0] - run[i - 1][0], pt[1] - run[i - 1][1])
            if acc >= 1.2 and (len(run) - 1 - i) * 0.45 >= 1.2:
                trimmed.append(pt)
        if len(trimmed) < 2:
            continue
        # cap length at ~7 m to keep vertex budget controlled
        sub = [trimmed[0]]
        acc = 0.0
        for pt in trimmed[1:]:
            acc += math.hypot(pt[0] - sub[-1][0], pt[1] - sub[-1][1])
            if acc > 7.0:
                break
            sub.append(pt)
        if len(sub) < 2:
            continue
        if len(sub) > 6:
            step = len(sub) / 6.0
            sub = [sub[int(round(k * step)) % len(sub)] for k in range(6)] + [sub[-1]]
        try:
            scene.add_hedge(sub, height=height, width=width, style=style, seed=seed + made)
            made += 1
            if made >= max_segments:
                break
        except Exception as exc:
            print("  hedge skip:", exc)
    return made


def scatter_trees(scene, footprints, count, rect, bbox, seed=101, min_sep=6.6, pad=1.9,
                  species=("linden", "linden", "linden", "oak", "oak", "birch", "conifer")):
    xmin, xmax, zmin, zmax = bbox
    rng = random.Random(seed)
    placed = []
    x0, x1, z0, z1 = rect
    attempts = 0
    while len(placed) < count and attempts < count * 120:
        attempts += 1
        tx = rng.uniform(max(xmin + 5, x0 + 4), min(xmax - 5, x1 - 4))
        tz = rng.uniform(max(zmin + 5, z0 + 4), min(zmax - 5, z1 - 4))
        if not is_clear_of_asphalt(scene, tx, tz, pad=pad):
            continue
        if not is_clear_of_boxes(tx, tz, footprints, margin=3.4):
            continue
        if any(math.hypot(tx - px, tz - pz) < min_sep for px, pz in placed):
            continue
        if any(math.hypot(tx - px, tz - pz) < 6.4 for px, pz in GLOBAL_TREES):
            continue
        if any(math.hypot(tx - px, tz - pz) < 6.4 for px, pz in OTHER_TREES):
            continue
        sp = species[len(placed) % len(species)]
        sc_v = round(rng.uniform(0.78, 1.14), 2)
        yaw = round(rng.uniform(0.0, 360.0), 1)
        try:
            _tentry = scene.add_tree((tx, tz), species=sp, scale=sc_v, yaw_deg=yaw)
            if isinstance(_tentry, dict):
                _tentry["species"] = sp
            placed.append((tx, tz))
            GLOBAL_TREES.append((tx, tz))
        except Exception:
            pass
    return placed


def nearest_road(sc, gt, x, z, max_d=45.0):
    """Return (dist, ux, uz) of nearest FSB road edge segment direction."""
    best = (1e9, 0.0, 0.0)
    for r in gt["fsb"].get("road_edges", []):
        pts = r.get("pts") or []
        for i in range(len(pts) - 1):
            a = pts[i]
            b = pts[i + 1]
            dx, dz = b[0] - a[0], b[2] - a[2]
            L2 = dx * dx + dz * dz
            if L2 < 1e-6:
                continue
            t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[2]) * dz) / L2))
            px, pz = a[0] + dx * t, a[2] + dz * t
            d = math.hypot(x - px, z - pz)
            if d < best[0] and d <= max_d:
                L = math.sqrt(L2)
                best = (d, dx / L, dz / L)
    return best


def _drape_direct_quad(scene, qs, y_lift, mat, uv_s=2.0, skirt_depth=0.30):
    """Emit a 4-corner terrain-draped quad (world XZ) with each corner sampling
    FSB max_ground + y_lift, plus optional buried perimeter skirts (when skirt_depth>0)
    so the apron never levitates above sloped terrain and never leaves an underside gap."""
    if len(qs) != 4:
        return False
    if any(tm_is_asphalt(scene.fsb, q[0], q[1]) for q in qs):
        return False
    lpts = []
    uvs = []
    gys = []
    for qx, qz in qs:
        try:
            gy = float(scene.fsb.surface_y(qx, qz, mode="max_ground"))
        except Exception:
            gy = float(scene.fsb.hgt_at(qx, qz))
        gys.append(gy)
        lpts.append(scene.to_local(qx, gy + y_lift, qz))
        uvs.append((qx / uv_s, qz / uv_s))
    e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1])
    e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
        qs = [qs[0], qs[3], qs[2], qs[1]]
        lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        gys = [gys[0], gys[3], gys[2], gys[1]]
    idxs = [scene.mesh.add_vert(*p) for p in lpts]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=True)
    if skirt_depth and skirt_depth > 0.05:
        # Add buried perimeter skirt on downhill edges where the neighbour is lower
        # (keeps zero underside gap while contouring the slope)
        for i in range(4):
            j = (i + 1) % 4
            qa, qb = qs[i], qs[j]
            # if either corner's ground drops > 0.08 relative to the opposite side, add a short skirt
            # compute opposite edge ground average
            opp_ga = gys[(i + 2) % 4]
            opp_gb = gys[(i + 3) % 4]
            drop_a = gys[i] - opp_ga
            drop_b = gys[j] - opp_gb
            if max(drop_a, drop_b) > 0.12:
                da = max(0.15, min(skirt_depth + 1.2, drop_a + 0.15))
                db = max(0.15, min(skirt_depth + 1.2, drop_b + 0.15))
                pa_b = scene.to_local(qa[0], gys[i] + y_lift - da, qa[1])
                pb_b = scene.to_local(qb[0], gys[j] + y_lift - db, qb[1])
                pa_t = lpts[i]
                pb_t = lpts[j]
                # orient outward from quad centre
                cx_ = sum(q[0] for q in qs) * 0.25
                cz_ = sum(q[1] for q in qs) * 0.25
                mx_, mz_ = 0.5 * (qa[0] + qb[0]), 0.5 * (qa[1] + qb[1])
                ox_, oz_ = mx_ - cx_, mz_ - cz_
                on = (ox_, 0.0, oz_)
                # because mat is paving mat, ensure skirt doesn't trip opq road_hits (it's off asphalt)
                _emit_quad(scene, [
                    (qa[0], gys[i] + y_lift - da, qa[1]),
                    (qb[0], gys[j] + y_lift - db, qb[1]),
                    (qb[0], gys[j] + y_lift, qb[1]),
                    (qa[0], gys[i] + y_lift, qa[1]),
                ], mat, out_n=on, uvs=[(0, 0), (1, 0), (1, 0.3), (0, 0.3)])
    return True


def _drape_grid_shared(scene, nodes, mat_fn, y_lift=0.042, uv_s=2.4, skirt_depth=0.40):
    """Cycle 5: shared-vertex terrain-draped grid (axis-aligned OR rotated).
    nodes[i][j] = (wx, wz) for a (nx+1) x (nz+1) node grid; mat_fn(ix, iz) returns the
    material name for cell (ix, iz) or None to skip it. Cells with the same material
    share indexed vertices -> ~3-4x fewer exported vertices than per-quad draping.
    Buried retaining skirts are added on outer boundary edges where terrain drops."""
    fsb = scene.fsb
    nx = len(nodes) - 1
    nz = len(nodes[0]) - 1
    if nx <= 0 or nz <= 0:
        return 0
    keep = [[None] * nz for _ in range(nx)]
    any_kept = False
    for ix in range(nx):
        for iz in range(nz):
            m = mat_fn(ix, iz)
            if m:
                keep[ix][iz] = m
                any_kept = True
    if not any_kept:
        return 0
    gy_cache = {}

    def ngy(i, j):
        k = (i, j)
        v = gy_cache.get(k)
        if v is None:
            qx, qz = nodes[i][j]
            try:
                v = float(fsb.surface_y(qx, qz, mode="max_ground"))
            except Exception:
                v = float(fsb.hgt_at(qx, qz))
            gy_cache[k] = v
        return v

    vid_cache = {}

    def nvid(i, j, mat):
        k = (i, j, mat)
        v = vid_cache.get(k)
        if v is None:
            qx, qz = nodes[i][j]
            v = scene.mesh.add_vert(*scene.to_local(qx, ngy(i, j) + y_lift, qz))
            vid_cache[k] = v
        return v

    count = 0
    for ix in range(nx):
        for iz in range(nz):
            mat = keep[ix][iz]
            if not mat:
                continue
            ids = [nvid(ix, iz, mat), nvid(ix, iz + 1, mat), nvid(ix + 1, iz + 1, mat), nvid(ix + 1, iz, mat)]
            uvs = []
            for (i, j) in ((ix, iz), (ix, iz + 1), (ix + 1, iz + 1), (ix + 1, iz)):
                qx, qz = nodes[i][j]
                uvs.append((qx / uv_s, qz / uv_s))
            # ensure upward-facing local normal (local Z up)
            p0 = scene.mesh.verts[ids[0]]
            p1 = scene.mesh.verts[ids[1]]
            p2 = scene.mesh.verts[ids[2]]
            e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            if nz_ < 0.0:
                ids = [ids[0], ids[3], ids[2], ids[1]]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            scene.mesh.add_face(tuple(ids), mat, uvs=uvs, smooth=True)
            count += 1
    if skirt_depth and skirt_depth > 0.05:
        for ix in range(nx):
            for iz in range(nz):
                mat = keep[ix][iz]
                if not mat:
                    continue
                q00 = nodes[ix][iz]
                q10 = nodes[ix + 1][iz]
                q11 = nodes[ix + 1][iz + 1]
                q01 = nodes[ix][iz + 1]
                ccx = 0.25 * (q00[0] + q10[0] + q11[0] + q01[0])
                ccz = 0.25 * (q00[1] + q10[1] + q11[1] + q01[1])
                for (ni, nj, e0, e1) in (
                        (ix - 1, iz, (ix, iz), (ix, iz + 1)),
                        (ix + 1, iz, (ix + 1, iz), (ix + 1, iz + 1)),
                        (ix, iz - 1, (ix, iz), (ix + 1, iz)),
                        (ix, iz + 1, (ix, iz + 1), (ix + 1, iz + 1))):
                    if 0 <= ni < nx and 0 <= nj < nz and keep[ni][nj]:
                        continue
                    (i0, j0), (i1, j1) = e0, e1
                    a = nodes[i0][j0]
                    b = nodes[i1][j1]
                    ga, gb_ = ngy(i0, j0), ngy(i1, j1)
                    mx_ = 0.5 * (a[0] + b[0])
                    mz_ = 0.5 * (a[1] + b[1])
                    ox_, oz_ = mx_ - ccx, mz_ - ccz
                    ol = math.hypot(ox_, oz_) or 1.0
                    ox_, oz_ = ox_ / ol, oz_ / ol
                    try:
                        out_gy = float(fsb.surface_y(mx_ + ox_ * 0.55, mz_ + oz_ * 0.55, mode="max_ground"))
                    except Exception:
                        out_gy = min(ga, gb_)
                    if max(ga - out_gy, gb_ - out_gy) <= 0.12:
                        continue
                    da = max(0.18, min(skirt_depth + 1.0, (ga - out_gy) + 0.15))
                    db = max(0.18, min(skirt_depth + 1.0, (gb_ - out_gy) + 0.15))
                    _emit_quad(scene, [
                        (a[0], ga + y_lift - da, a[1]),
                        (b[0], gb_ + y_lift - db, b[1]),
                        (b[0], gb_ + y_lift, b[1]),
                        (a[0], ga + y_lift, a[1]),
                    ], mat, out_n=(ox_, 0.0, oz_), uvs=[(0, 0), (1, 0), (1, 0.3), (0, 0.3)])
    return count


def _emit_strip_shared(scene, rows, mat, want_n=(0.0, 1.0, 0.0), smooth=True):
    """Cycle 5: shared-vertex ribbon strip. rows = list (per station) of lists of
    (wx, wy, wz, u, v) with K points per station. Emits indexed quads sharing vertices
    between consecutive stations (~8x fewer vertices than per-quad curb ribbons)."""
    if len(rows) < 2:
        return 0
    K = len(rows[0])
    idx = [[scene.mesh.add_vert(*scene.to_local(p[0], p[1], p[2])) for p in row] for row in rows]
    cnt = 0
    for i in range(len(rows) - 1):
        if isinstance(want_n, list):
            wx_ = want_n[i][0] + want_n[i + 1][0]
            wz_ = want_n[i][2] + want_n[i + 1][2]
            wn = (wx_, -wz_, 0.0)
        else:
            wn = (want_n[0], -want_n[2], want_n[1])
        for k in range(K - 1):
            ids = [idx[i][k], idx[i][k + 1], idx[i + 1][k + 1], idx[i + 1][k]]
            uvs = [list(rows[i][k][3:]), list(rows[i][k + 1][3:]), list(rows[i + 1][k + 1][3:]), list(rows[i + 1][k][3:])]
            p0 = scene.mesh.verts[ids[0]]
            p1 = scene.mesh.verts[ids[1]]
            p3 = scene.mesh.verts[ids[3]]
            e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
            fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            if fn[0] * wn[0] + fn[1] * wn[1] + fn[2] * wn[2] < 0.0:
                ids = [ids[0], ids[3], ids[2], ids[1]]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            scene.mesh.add_face(tuple(ids), mat, uvs=uvs, smooth=smooth)
            cnt += 1
    return cnt


def _drape_ribbon_shared(scene, cols, keep, mat, y_lift=0.046, uv_s=2.4, skirt_depth=0.34):
    """Cycle 5: terrain-draped shared-vertex ribbon (curved strips like sidewalk aprons).
    cols[i] = list of K (wx, wz) points across station i; keep[i] bool for segment i->i+1.
    Neighbouring segments share station vertices; downhill outer edges get buried skirts."""
    fsb = scene.fsb
    ns = len(cols)
    if ns < 2 or len(cols[0]) < 2:
        return 0
    K = len(cols[0])
    cache = {}

    def vpt(i, k):
        key = (i, k)
        v = cache.get(key)
        if v is None:
            qx, qz = cols[i][k]
            try:
                gy = float(fsb.surface_y(qx, qz, mode="max_ground"))
            except Exception:
                gy = float(fsb.hgt_at(qx, qz))
            v = (qx, gy + y_lift, qz)
            cache[key] = v
        return v

    vid = {}
    cnt = 0

    def get_id(i, k):
        key = (i, k)
        v = vid.get(key)
        if v is None:
            p = vpt(i, k)
            v = scene.mesh.add_vert(*scene.to_local(p[0], p[1], p[2]))
            vid[key] = v
        return v

    for i in range(ns - 1):
        if not keep[i]:
            continue
        for k in range(K - 1):
            ids = [get_id(i, k), get_id(i, k + 1), get_id(i + 1, k + 1), get_id(i + 1, k)]
            qs = [cols[i][k], cols[i][k + 1], cols[i + 1][k + 1], cols[i + 1][k]]
            uvs = [(q[0] / uv_s, q[1] / uv_s) for q in qs]
            p0 = scene.mesh.verts[ids[0]]
            p1 = scene.mesh.verts[ids[1]]
            p2 = scene.mesh.verts[ids[2]]
            e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                ids = [ids[0], ids[3], ids[2], ids[1]]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            scene.mesh.add_face(tuple(ids), mat, uvs=uvs, smooth=True)
            cnt += 1
        if skirt_depth and skirt_depth > 0.05:
            # outer edge (k = K-1) skirt if terrain drops outside; end caps if open
            edges = [(i, K - 1, i + 1, K - 1)]
            if i == 0 or not keep[i - 1]:
                edges.append((i, 0, i, K - 1))
            if i == ns - 2 or not keep[i + 1]:
                edges.append((i + 1, 0, i + 1, K - 1))
            for (ia, ka, ib, kb) in edges:
                qa = cols[ia][ka]
                qb = cols[ib][kb]
                pa = vpt(ia, ka)
                pb = vpt(ib, kb)
                cx0 = 0.5 * (cols[i][0][0] + cols[i + 1][K - 1][0])
                cz0 = 0.5 * (cols[i][0][1] + cols[i + 1][K - 1][1])
                mx_ = 0.5 * (qa[0] + qb[0])
                mz_ = 0.5 * (qa[1] + qb[1])
                ox_, oz_ = mx_ - cx0, mz_ - cz0
                ol = math.hypot(ox_, oz_) or 1.0
                ox_, oz_ = ox_ / ol, oz_ / ol
                try:
                    out_gy = float(fsb.surface_y(mx_ + ox_ * 0.55, mz_ + oz_ * 0.55, mode="max_ground"))
                except Exception:
                    out_gy = min(pa[1], pb[1]) - y_lift
                da = pa[1] - y_lift - out_gy
                db = pb[1] - y_lift - out_gy
                if max(da, db) <= 0.12:
                    continue
                da = max(0.16, min(skirt_depth + 1.0, da + 0.12))
                db = max(0.16, min(skirt_depth + 1.0, db + 0.12))
                _emit_quad(scene, [
                    (qa[0], pa[1] - da, qa[1]),
                    (qb[0], pb[1] - db, qb[1]),
                    (qb[0], pb[1], qb[1]),
                    (qa[0], pa[1], qa[1]),
                ], mat, out_n=(ox_, 0.0, oz_), uvs=[(0, 0), (1, 0), (1, 0.3), (0, 0.3)])
    return cnt


def _orient_box(sc, wx, wz, yaw_deg, sx, sz, y0, y1, mat, skip_bottom=True):
    """Oriented box helper wrapper (local x along yaw_deg, local z left normal)."""
    _box_oriented(sc, wx, wz, yaw_deg, -sx * 0.5, sx * 0.5, -sz * 0.5, sz * 0.5, y0, y1, mat, skip_bottom=skip_bottom)


def _wpos_flat_quad(scene, corners_w, y_lift, mat, cell_m=1.0):
    """Road-hugging RM_* decal quad subdivided into <= cell_m cells so every vertex
    follows the exact GM_ASPHALT / road crown elevation (lift y_lift in +0.005..0.040)."""
    if len(corners_w) != 4:
        return False
    p0, p1, p2, p3 = corners_w
    if not all(tm_is_asphalt(scene.fsb, q[0], q[1]) for q in corners_w):
        return False
    Lu = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    Lv = math.hypot(p3[0] - p0[0], p3[1] - p0[1])
    nu = max(1, int(math.ceil(Lu / cell_m)))
    nv = max(1, int(math.ceil(Lv / cell_m)))
    # bilinear corner interpolation in XZ
    def uv_pt(u, v):
        ax_ = p0[0] + (p1[0] - p0[0]) * u
        az_ = p0[1] + (p1[1] - p0[1]) * u
        bx_ = p3[0] + (p2[0] - p3[0]) * u
        bz_ = p3[1] + (p2[1] - p3[1]) * u
        return (ax_ + (bx_ - ax_) * v, az_ + (bz_ - az_) * v)

    def wy(qx, qz):
        try:
            return float(scene.fsb.surface_y(qx, qz, mode="road")) + y_lift
        except Exception:
            return sample_ground_y(scene.fsb, qx, qz) + y_lift

    any_ok = False
    for iu in range(nu):
        for iv in range(nv):
            u0c, u1c = iu / nu, (iu + 1) / nu
            v0c, v1c = iv / nv, (iv + 1) / nv
            qs = [uv_pt(u0c, v0c), uv_pt(u1c, v0c), uv_pt(u1c, v1c), uv_pt(u0c, v1c)]
            if not all(tm_is_asphalt(scene.fsb, q[0], q[1]) for q in qs):
                continue
            lpts = [scene.to_local(q[0], wy(q[0], q[1]), q[1]) for q in qs]
            e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1])
            e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0:
                lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
            idxs = [scene.mesh.add_vert(*q) for q in lpts]
            scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            any_ok = True
    return any_ok


def _near_road_dirs(sc, gt, x, z, max_d=24.0):
    cands = []
    for r in gt["fsb"].get("road_edges", []):
        pts = r.get("pts") or []
        for i in range(len(pts) - 1):
            a, b_ = pts[i], pts[i + 1]
            dx, dz = b_[0] - a[0], b_[2] - a[2]
            L2 = dx * dx + dz * dz
            if L2 < 1e-6:
                continue
            t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[2]) * dz) / L2))
            px, pz = a[0] + dx * t, a[2] + dz * t
            d = math.hypot(x - px, z - pz)
            if d <= max_d:
                L = math.sqrt(L2)
                cands.append((d, dx / L, dz / L, r.get("road_class") or "residential", r.get("width_m") or 5.0))
    cands.sort(key=lambda q: (0 if q[3] in ("primary", "secondary", "tertiary") else 1, q[0]))
    return cands


def _asphalt_span(sc, cx, cz, dx, dz, max_d=12.0):
    """Contiguous GM_ASPHALT interval along +/- (dx,dz) from (cx,cz). Returns (a, b, span) or None."""
    if not tm_is_asphalt(sc.fsb, cx, cz):
        return None
    a = 0.0
    while a < max_d and tm_is_asphalt(sc.fsb, cx + dx * (a + 0.25), cz + dz * (a + 0.25)):
        a += 0.25
    b = 0.0
    while b < max_d and tm_is_asphalt(sc.fsb, cx - dx * (b + 0.25), cz - dz * (b + 0.25)):
        b += 0.25
    return a, b, a + b


def add_zebra_crossing(sc, gt, cx, cz, band_w=3.0):
    """Zebra crossing across the GM_ASPHALT carriageway nearest (cx, cz).
    Cycle 2: chooses the perpendicular direction across the primary/secondary road
    with a valid contiguous asphalt span (3.0..15.0 m), centres the bars inside the span,
    and drops clean RM_* decal quads at +0.018 m above road_y."""
    dirs = _near_road_dirs(sc, gt, cx, cz, max_d=20.0)
    best = None
    seen = set()
    for d, ux, uz, cls, wm in dirs[:10]:
        key = (round(ux, 1), round(uz, 1))
        if key in seen:
            continue
        seen.add(key)
        # walk perpendicular to road, both signs equivalent
        wux, wuz = -uz, ux
        res = _asphalt_span(sc, cx, cz, wux, wuz, max_d=10.0)
        if res is None:
            continue
        a, b, span = res
        if 3.0 <= span <= 15.0:
            cand = (span, a, b, d, wux, wuz, ux, uz, cls)
            if best is None or (cls in ("primary", "secondary", "tertiary") and best[8] not in ("primary", "secondary", "tertiary")) or (d < best[3] and best[8] not in ("primary", "secondary", "tertiary")):
                best = cand
    if best is None:
        return 0
    span, a, b_, d, wux, wuz, rux, ruz, cls = best
    mid = (a - b_) * 0.5
    ccx, ccz = cx + wux * mid, cz + wuz * mid
    hw = min(span * 0.5 - 0.25, 7.5)
    if hw < 1.6:
        return 0
    bar_w = 0.66
    pitch = 1.30
    n = max(3, min(13, int(2.0 * hw / pitch)))
    total = n * pitch
    start = -total * 0.5 + pitch * 0.5
    # bars elongated along traffic direction (rux, ruz), spaced along walk direction (wux, wuz)
    bar_len = max(2.4, min(3.4, float(band_w) + 0.4))
    placed = 0
    for k in range(n):
        off = start + k * pitch
        corners = [
            (ccx + wux * (off - bar_w * 0.5) - rux * bar_len * 0.5, ccz + wuz * (off - bar_w * 0.5) - ruz * bar_len * 0.5),
            (ccx + wux * (off - bar_w * 0.5) + rux * bar_len * 0.5, ccz + wuz * (off - bar_w * 0.5) + ruz * bar_len * 0.5),
            (ccx + wux * (off + bar_w * 0.5) + rux * bar_len * 0.5, ccz + wuz * (off + bar_w * 0.5) + ruz * bar_len * 0.5),
            (ccx + wux * (off + bar_w * 0.5) - rux * bar_len * 0.5, ccz + wuz * (off + bar_w * 0.5) - ruz * bar_len * 0.5),
        ]
        # shrink bar slightly if its corners are off asphalt (road crown/bend)
        if all(tm_is_asphalt(sc.fsb, q[0], q[1]) for q in corners):
            if _wpos_flat_quad(sc, corners, 0.018, "RM_ZebraWhite"):
                placed += 1
        else:
            bl2 = bar_len * 0.36
            c2 = [
                (ccx + wux * (off - bar_w * 0.44) - rux * bl2, ccz + wuz * (off - bar_w * 0.44) - ruz * bl2),
                (ccx + wux * (off - bar_w * 0.44) + rux * bl2, ccz + wuz * (off - bar_w * 0.44) + ruz * bl2),
                (ccx + wux * (off + bar_w * 0.44) + rux * bl2, ccz + wuz * (off + bar_w * 0.44) + ruz * bl2),
                (ccx + wux * (off + bar_w * 0.44) - rux * bl2, ccz + wuz * (off + bar_w * 0.44) - ruz * bl2),
            ]
            if all(tm_is_asphalt(sc.fsb, q[0], q[1]) for q in c2):
                if _wpos_flat_quad(sc, c2, 0.018, "RM_ZebraWhite"):
                    placed += 1
    return placed


def add_lane_markings(sc, gt, rect):
    """Cycle 3 crisp dashed white centre lines along primary/secondary/tertiary carriageways."""
    x0, x1, z0, z1 = rect
    placed = 0
    for r in gt["fsb"].get("road_edges", []):
        if r.get("road_class") not in ("primary", "secondary", "tertiary"):
            continue
        pts = r.get("pts") or []
        if len(pts) < 2:
            continue
        xs = [p[0] for p in pts]
        zs = [p[2] for p in pts]
        if max(xs) < x0 - 4 or min(xs) > x1 + 4 or max(zs) < z0 - 4 or min(zs) > z1 + 4:
            continue
        # resample at 0.8 m arc-length stations, keeping normals from cubic-smoothed tangents
        res = []
        for i in range(len(pts) - 1):
            a, b_ = pts[i], pts[i + 1]
            seg = math.hypot(b_[0] - a[0], b_[2] - a[2])
            if seg < 1e-3:
                continue
            n = max(1, int(math.ceil(seg / 0.8)))
            for k in range(n + (1 if i == len(pts) - 2 else 0)):
                t = k / float(n)
                res.append((a[0] + (b_[0] - a[0]) * t, a[2] + (b_[2] - a[2]) * t))
        if len(res) < 10:
            continue
        # tangent via +-1.6m window
        tang = []
        for i in range(len(res)):
            i0 = max(0, i - 2)
            i1 = min(len(res) - 1, i + 2)
            dx = res[i1][0] - res[i0][0]
            dz = res[i1][1] - res[i0][1]
            L = math.hypot(dx, dz) or 1.0
            tang.append((dx / L, dz / L))
        # dashes: 2.4 m long, gap 6.0 m -> period 8.4 m (10-11 stations)
        dash_half = 1.25
        period = 8.4
        cum = 0.0
        next_c = 3.0
        for i in range(1, len(res)):
            cum += math.hypot(res[i][0] - res[i - 1][0], res[i][1] - res[i - 1][1])
            if cum < next_c:
                continue
            next_c += period
            px, pz = res[i]
            tx, tz = tang[i]
            if not (x0 + 1.5 <= px <= x1 - 1.5 and z0 + 1.5 <= pz <= z1 - 1.5):
                continue
            if not tm_is_asphalt(sc.fsb, px, pz):
                continue
            corners = [
                (px - tx * dash_half + tz * 0.075, pz - tz * dash_half - tx * 0.075),
                (px - tx * dash_half - tz * 0.075, pz - tz * dash_half + tx * 0.075),
                (px + tx * dash_half - tz * 0.075, pz + tz * dash_half + tx * 0.075),
                (px + tx * dash_half + tz * 0.075, pz + tz * dash_half - tx * 0.075),
            ]
            if all(tm_is_asphalt(sc.fsb, q[0], q[1]) for q in corners):
                if _wpos_flat_quad(sc, corners, 0.016, "RM_LaneLineWhite", cell_m=1.25):
                    placed += 1
    return placed


def _flat_ground_quad(scene, corners_w, y_lift, mat, uv_s=2.0, cell_m=None):
    """Emit a ground-hugging non-asphalt quad at fsb max_ground + y_lift.
    If cell_m is given, subdivides along the long axis into <= cell_m cells so
    every vertex stays flush on undulating terrain (gap <= 0.05, zero sink)."""
    if len(corners_w) != 4:
        return False
    if any(tm_is_asphalt(scene.fsb, q[0], q[1]) for q in corners_w):
        return False
    p0, p1, p2, p3 = corners_w
    if cell_m is None:
        cells_u = 1
    else:
        Lu = max(math.hypot(p1[0] - p0[0], p1[1] - p0[1]), math.hypot(p2[0] - p3[0], p2[1] - p3[1]))
        Lv = max(math.hypot(p3[0] - p0[0], p3[1] - p0[1]), math.hypot(p2[0] - p1[0], p2[1] - p1[1]))
        cells_u = max(1, int(math.ceil(max(Lu, Lv) / float(cell_m))))
    # decide primary direction (longer edges) for subdivision
    Lu0 = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    Lv0 = math.hypot(p3[0] - p0[0], p3[1] - p0[1])
    sub_u = cells_u if Lu0 >= Lv0 else 1
    sub_v = cells_u if Lv0 > Lu0 else 1

    def uv_pt(u, v):
        ax_ = p0[0] + (p1[0] - p0[0]) * u
        az_ = p0[1] + (p1[1] - p0[1]) * u
        bx_ = p3[0] + (p2[0] - p3[0]) * u
        bz_ = p3[1] + (p2[1] - p3[1]) * u
        return (ax_ + (bx_ - ax_) * v, az_ + (bz_ - az_) * v)

    any_ok = False
    for iu in range(sub_u):
        for iv in range(sub_v):
            u0c, u1c = iu / sub_u, (iu + 1) / sub_u
            v0c, v1c = iv / sub_v, (iv + 1) / sub_v
            qs = [uv_pt(u0c, v0c), uv_pt(u1c, v0c), uv_pt(u1c, v1c), uv_pt(u0c, v1c)]
            if any(tm_is_asphalt(scene.fsb, q[0], q[1]) for q in qs):
                continue
            lpts = []
            uvs = []
            for qx, qz in qs:
                try:
                    gy = float(scene.fsb.surface_y(qx, qz, mode="max_ground"))
                except Exception:
                    gy = float(scene.fsb.hgt_at(qx, qz))
                lpts.append(scene.to_local(qx, gy + y_lift, qz))
                uvs.append((qx / uv_s, qz / uv_s))
            e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1])
            e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            idxs = [scene.mesh.add_vert(*p) for p in lpts]
            scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=True)
            any_ok = True
    return any_ok


def _tram_centerline(gt):
    """Return merged centerline (wx, wz) of the two FSB tram rails in n1 (sampled ~2m)."""
    rails = gt["fsb"].get("tram_rails", [])
    if len(rails) < 2:
        return []
    r0 = rails[0].get("pts") or []
    r1 = rails[1].get("pts") or []
    if len(r0) < 2 or len(r1) < 2:
        return []
    # nearest projection onto r1 for each vertex of r0
    mids = []
    for p in r0:
        best = None
        for i in range(len(r1) - 1):
            a, b_ = r1[i], r1[i + 1]
            dx, dz = b_[0] - a[0], b_[2] - a[2]
            L2 = dx * dx + dz * dz
            if L2 < 1e-6:
                continue
            t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[2] - a[2]) * dz) / L2))
            px, pz = a[0] + dx * t, a[2] + dz * t
            d = math.hypot(p[0] - px, p[2] - pz)
            if best is None or d < best[0]:
                best = (d, px, pz, dx / math.sqrt(L2), dz / math.sqrt(L2))
        if best is not None:
            mx, mz = 0.5 * (p[0] + best[1]), 0.5 * (p[2] + best[2])
            mids.append((mx, mz, best[3], best[4], best[0]))
    return mids


def add_tram_rails(scene, gt, rect, max_len=None):
    """Cycle 2: double-track tram corridor along the NS median of Hollaendische Strasse.
    The FSB tram polylines run along the non-asphalt median strip between the two
    carriageways: we lay a cobble track bed on the median (ground-hugging) plus four
    steel rails (outer rails at the FSB positions + 1.435m-gauge inner rails)."""
    x0, x1, z0, z1 = rect
    added = 0
    bed_ok = 0
    # 1) Cobble track bed strip centred on merged centerline, width 4.6 m
    mids = _tram_centerline(gt)
    cl = [(m[0], m[1], m[2], m[3], m[4]) for m in mids
          if x0 + 2.0 <= m[0] <= x1 - 2.0 and z0 + 2.0 <= m[1] <= z1 - 2.0]
    if len(cl) >= 3:
        # resample centerline at ~2.2 m
        res = [cl[0]]
        acc = 0.0
        for i in range(1, len(cl)):
            acc += math.hypot(cl[i][0] - cl[i - 1][0], cl[i][1] - cl[i - 1][1])
            if acc >= 2.2 or i == len(cl) - 1:
                res.append(cl[i])
                acc = 0.0
        # compute per-vertex normals & half width from rail spacing
        bed_mat = "cobble_cool_de"
        for i in range(len(res) - 1):
            a, b_ = res[i], res[i + 1]
            dx, dz = b_[0] - a[0], b_[1] - a[1]
            L = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / L, dx / L
            hwa = max(1.9, min(2.6, a[4] * 0.5 + 0.35))
            hwb = max(1.9, min(2.6, b_[4] * 0.5 + 0.35))
            corners = [
                (a[0] - nx * hwa, a[1] - nz * hwa),
                (a[0] + nx * hwa, a[1] + nz * hwa),
                (b_[0] + nx * hwb, b_[1] + nz * hwb),
                (b_[0] - nx * hwb, b_[1] - nz * hwb),
            ]
            if all((not tm_is_asphalt(scene.fsb, q[0], q[1])) for q in corners):
                if _flat_ground_quad(scene, corners, 0.022, bed_mat, uv_s=2.0, cell_m=5.2):
                    bed_ok += 1
        # 2) Rails: 4 rails (outer FSB rails + inner rails at gauge offset)
        for ri, rpts in enumerate(gt["fsb"].get("tram_rails", [])):
            pts = rpts.get("pts") or []
            # determine inward sign toward centerline per vertex
            for i in range(len(pts) - 1):
                ax_, ay_, az_ = pts[i]
                bx_, by_, bz_ = pts[i + 1]
                if not (x0 + 1 <= ax_ <= x1 - 1 and x0 + 1 <= bx_ <= x1 - 1 and z0 + 1 <= az_ <= z1 - 1 and z0 + 1 <= bz_ <= z1 - 1):
                    continue
                dx, dz = bx_ - ax_, bz_ - az_
                L = math.hypot(dx, dz)
                if L < 0.2:
                    continue
                nx, nz = -dz / L, dx / L
                # inward direction: toward midpoint segment
                tvec = (dx / L, dz / L)
                cdir = 1.0
                if i < len(cl):
                    to_c = (cl[i][0] - 0.5 * (ax_ + bx_), cl[i][1] - 0.5 * (az_ + bz_))
                    cdir = 1.0 if (to_c[0] * nx + to_c[1] * nz) >= 0 else -1.0
                nsub = 1
                for rail_off in (0.0, 1.435):
                    for k in range(nsub):
                        t0, t1 = k / float(nsub), (k + 1) / float(nsub)
                        ox0 = ax_ + dx * t0 + nx * cdir * rail_off
                        oz0 = az_ + dz * t0 + nz * cdir * rail_off
                        ox1 = ax_ + dx * t1 + nx * cdir * rail_off
                        oz1 = az_ + dz * t1 + nz * cdir * rail_off
                        quad_c = [(ox0 + nx * 0.045, oz0 + nz * 0.045), (ox0 - nx * 0.045, oz0 - nz * 0.045),
                                  (ox1 - nx * 0.045, oz1 - nz * 0.045), (ox1 + nx * 0.045, oz1 + nz * 0.045)]
                        if all((not tm_is_asphalt(scene.fsb, q[0], q[1])) for q in quad_c):
                            if _flat_ground_quad(scene, quad_c, 0.036, "RM_TramRailSteel", uv_s=1.0, cell_m=None):
                                added += 1
    return added, bed_ok


def add_catenary(scene, gt, rect):
    """Cycle 2: contact wire along the tram median centerline + green KVG catenary masts
    standing on the median strip every ~28 m with bracket arms."""
    x0, x1, z0, z1 = rect
    mids = _tram_centerline(gt)
    pts_in = [(m[0], m[1]) for m in mids if x0 + 3.0 <= m[0] <= x1 - 3.0 and z0 + 3.0 <= m[1] <= z1 - 3.0]
    if len(pts_in) < 3:
        return 0
    # resample every 4.2 m (Cycle 10: leaner wire mesh, sag unchanged at +-1 cm)
    res = [pts_in[0]]
    acc = 0.0
    for i in range(1, len(pts_in)):
        acc += math.hypot(pts_in[i][0] - pts_in[i - 1][0], pts_in[i][1] - pts_in[i - 1][1])
        if acc >= 5.2 or i == len(pts_in) - 1:
            res.append(pts_in[i])
            acc = 0.0
    total = sum(math.hypot(res[i + 1][0] - res[i][0], res[i + 1][1] - res[i][1]) for i in range(len(res) - 1))
    if total < 12.0:
        return 0
    # contact wire at +5.85 m above median ground, plus messenger wire +6.65 m
    for i in range(len(res) - 1):
        a, b_ = res[i], res[i + 1]
        ya = sample_ground_y(scene.fsb, a[0], a[1])
        yb = sample_ground_y(scene.fsb, b_[0], b_[1])
        add_wire_segment(scene, a[0], ya + 5.85, a[1], b_[0], yb + 5.85, b_[1], "CatenaryWireSteelDE", thick=0.022)
        add_wire_segment(scene, a[0], ya + 6.65, a[1], b_[0], yb + 6.65, b_[1], "CatenaryWireSteelDE", thick=0.018)
        # vertical droppers every 5th station
        if i % 5 == 0:
            add_wire_segment(scene, a[0], ya + 5.85, a[1], a[0], ya + 6.65, a[1], "CatenaryWireSteelDE", thick=0.012)
    # masts along median centre every ~28 m
    cum = [0.0]
    for i in range(1, len(res)):
        cum.append(cum[-1] + math.hypot(res[i][0] - res[i - 1][0], res[i][1] - res[i - 1][1]))
    masts = 0
    next_s = 14.0
    for sval in range(0, int(total), 28):
        s_t = float(sval) + 12.0
        for i in range(len(res) - 1):
            if cum[i] <= s_t <= cum[i + 1]:
                t = (s_t - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
                mx = res[i][0] + (res[i + 1][0] - res[i][0]) * t
                mz = res[i][1] + (res[i + 1][1] - res[i][1]) * t
                dx, dz = res[i + 1][0] - res[i][0], res[i + 1][1] - res[i][1]
                L = math.hypot(dx, dz) or 1.0
                ux_, uz_ = dx / L, dz / L
                nx_, nz_ = -uz_, ux_
                # try center first, then slight lateral offsets on median
                placed = False
                for off in (0.0, 1.6, -1.6, 2.2, -2.2):
                    px, pz = mx + nx_ * off, mz + nz_ * off
                    if not (x0 + 2 <= px <= x1 - 2 and z0 + 2 <= pz <= z1 - 2):
                        continue
                    if not is_clear_of_asphalt(scene, px, pz, pad=0.55):
                        continue
                    gy = ground_min(scene, px, pz, r=0.45)
                    add_world_cyl(scene, px, pz, gy - 0.45, gy + 8.1, 0.105, "CatenaryMastGreenDE", segs=6, cap_top=True)
                    add_world_cyl(scene, px, pz, gy - 0.45, gy + 0.30, 0.22, "concrete_conc", segs=6, cap_top=True)
                    # cantilever bracket arms to both sides at +6.95m
                    yaw_b = math.atan2(-uz_, ux_)
                    add_oriented_bar(scene, px, gy + 6.95, pz, yaw_b, 5.4, 0.075, 0.075, "CatenaryMastGreenDE")
                    add_wire_segment(scene, px, gy + 6.95, pz, px, gy + 8.05, pz, "CatenaryMastGreenDE", thick=0.04)
                    # support rods to wires
                    add_wire_segment(scene, px - nx_ * 1.35, gy + 6.95, pz - nz_ * 1.35, px - nx_ * 1.35, gy + 6.65, pz - nz_ * 1.35, "CatenaryWireSteelDE", thick=0.014)
                    add_wire_segment(scene, px + nx_ * 1.35, gy + 6.95, pz + nz_ * 1.35, px + nx_ * 1.35, gy + 6.65, pz + nz_ * 1.35, "CatenaryWireSteelDE", thick=0.014)
                    masts += 1
                    placed = True
                    break
                break
    return masts


def add_hedge_lean(scene, pts_xz, height=1.05, width=0.78, seed=42):
    """Cycle 2 lean native alpha-MASK hedge: overlapping organically-tilted BotanicalLeafMaskDE
    cards directly along the polyline (no boxy inner core -> 3x fewer vertices)."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return 0
    rng = random.Random(int(seed))
    # resample at 0.62 m
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(seg / 0.62)))
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    if len(samples) < 2:
        return 0

    def emit_card(px, py, pz, yaw, tilt, hu, hv):
        cy, sy = math.cos(yaw), math.sin(yaw)
        ct, st = math.cos(tilt), math.sin(tilt)
        u_vec = (cy * ct, sy * ct, st)
        v_vec = (-sy, cy, 0.0)
        c_loc = scene.to_local(px, py, pz)
        scene.add_foliage_card(c_loc, u_vec, v_vec, hu, hv, mat_name="BotanicalLeafMaskDE")

    n_s = len(samples)
    for idx, (wx, wz) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        gy = sample_ground_y(scene.fsb, wx, wz)
        # two side cards (staggered heights) + one rounded crown card
        for side in (-1.0, 1.0):
            lat = side * width * (0.38 + rng.uniform(-0.04, 0.06))
            h_t = 0.56 if side > 0 else 0.40
            px = wx + nx * lat + ux * rng.uniform(-0.10, 0.10)
            pz = wz + nz * lat + uz * rng.uniform(-0.10, 0.10)
            py = gy + height * h_t + rng.uniform(-0.04, 0.05)
            yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.45, 0.45)
            emit_card(px, py, pz, yaw_c, rng.uniform(-0.28, 0.28), 0.52, 0.52 * height + 0.06)
        # ridge crown card roughly horizontal with dome
        px = wx + ux * rng.uniform(-0.12, 0.12) + nx * rng.uniform(-0.08, 0.08)
        pz = wz + uz * rng.uniform(-0.12, 0.12) + nz * rng.uniform(-0.08, 0.08)
        py = gy + height * (0.94 if idx % 2 == 0 else 0.86) + 0.03
        yaw_c = rng.uniform(0, math.tau)
        emit_card(px, py, pz, yaw_c, math.pi * 0.5 + rng.uniform(-0.5, 0.5), 0.60, 0.52)
        # rounded end caps
        if idx in (0, n_s - 1):
            sgn = -1.0 if idx == 0 else 1.0
            for h_frac in (0.35, 0.82):
                ex = wx + ux * sgn * 0.18
                ez = wz + uz * sgn * 0.18
                ey = gy + height * h_frac
                yaw_c = math.atan2(-uz * sgn, ux * sgn) + rng.uniform(-0.4, 0.4)
                emit_card(ex, ey, ez, yaw_c, rng.uniform(-0.3, 0.3), 0.46, 0.48)
    return 1


def add_lean_car(scene, wx, wz, yaw_deg, color_rgb=(60, 72, 96), style="sedan"):
    """Cycle 2 ultra-lean realistic parked car (~180 verts): oriented body + cabin
    with dark glass greenhouse, 4 octagonal wheels with hubs, headlights/taillights,
    bumper strips. Seated flush on min ground under footprint (zero sink/levitation)."""
    L = 4.35 if style != "van" else 4.85
    W = 1.76 if style != "van" else 1.92
    H = 0.62 if style != "van" else 0.86
    cab_L = 2.25 if style != "van" else 3.35
    cab_H = 0.52 if style != "van" else 0.62
    cab_off = -0.22 if style != "van" else -0.35
    paint = scene.mat_bank.register_car_paint((color_rgb[0] / 255.0, color_rgb[1] / 255.0, color_rgb[2] / 255.0))
    # ground: min over corners & center, embed 0.02
    gvals = []
    for ox in (-L * 0.4, 0.0, L * 0.4):
        for oz in (-W * 0.45, 0.0, W * 0.45):
            gvals.append(sample_ground_y(scene.fsb, wx + ox, wz + oz))
    gmin = min(gvals)
    y0 = gmin - 0.025
    rad = math.radians(float(yaw_deg))
    # orientation frame: car local x along yaw in world XZ (matching add_parked_car convention)
    ca, sa = math.cos(rad), math.sin(rad)

    def pt(lx, ly, lz):
        return (wx + lx * ca - lz * sa, y0 + ly, wz + lx * sa + lz * ca)

    def box(lx0, lx1, ly0, ly1, lz0, lz1, mat, skip_bottom=True):
        # Cycle 8: shared-vertex box (8 verts instead of 20 per box) with auto UVs and
        # outward-normal winding checked against the world normal (saves ~150 verts/car).
        corners = [pt(lx0, ly0, lz0), pt(lx1, ly0, lz0), pt(lx1, ly0, lz1), pt(lx0, ly0, lz1),
                   pt(lx0, ly1, lz0), pt(lx1, ly1, lz0), pt(lx1, ly1, lz1), pt(lx0, ly1, lz1)]
        lpts = [scene.to_local(*p) for p in corners]
        idx = [scene.mesh.add_vert(*p) for p in lpts]
        faces = [(4, 5, 6, 7, (0.0, 1.0, 0.0)),
                 (1, 2, 6, 5, (ca, 0.0, sa)),
                 (3, 0, 4, 7, (-ca, 0.0, -sa)),
                 (2, 3, 7, 6, (-sa, 0.0, ca)),
                 (0, 1, 5, 4, (sa, 0.0, -ca))]
        if not skip_bottom:
            faces.append((3, 2, 1, 0, (0.0, -1.0, 0.0)))
        for (a, b, c, d, nrm) in faces:
            la, lb, lc, ld = lpts[a], lpts[b], lpts[c], lpts[d]
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
            fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            on = (nrm[0], -nrm[2], nrm[1])
            wu = math.sqrt(e1[0] ** 2 + e1[1] ** 2 + e1[2] ** 2)
            wv = math.sqrt(e2[0] ** 2 + e2[1] ** 2 + e2[2] ** 2)
            if fn[0] * on[0] + fn[1] * on[1] + fn[2] * on[2] >= 0.0:
                ids = (idx[a], idx[b], idx[c], idx[d])
                uvs = [(0.0, 0.0), (wu, 0.0), (wu, wv), (0.0, wv)]
            else:
                ids = (idx[a], idx[d], idx[c], idx[b])
                uvs = [(0.0, 0.0), (wv, 0.0), (wv, wu), (0.0, wu)]
            scene.mesh.add_face(ids, mat, uvs=uvs, smooth=False)

    # lower body (sills at y=0.22 so bottom sits under wheel centers)
    box(-L * 0.5, L * 0.5, 0.22, 0.22 + H, -W * 0.5, W * 0.5, paint)
    # hood/trunk taper caps (slightly lower front/rear hood blocks for silhouette)
    box(L * 0.30, L * 0.5, 0.22 + H, 0.22 + H + 0.06, -W * 0.46, W * 0.46, paint)
    # Cycle 7: trapezoidal sloped greenhouse (raked windscreen / rear hatch + tumblehome) with
    # painted roof cap, A/B/C pillars and framed window panes instead of a rectangular glass box
    cx0, cx1 = cab_off - cab_L * 0.5, cab_off + cab_L * 0.5
    y_belt = 0.22 + H
    y_roof = y_belt + cab_H
    is_van_ = (style == "van")
    rake_f = 0.30 if is_van_ else 0.50
    rake_r = 0.14 if is_van_ else 0.36
    x1b, x0b = cx1 - 0.04, cx0 + 0.04
    x1r, x0r = x1b - rake_f, x0b + rake_r
    zb, zr = W * 0.45, W * 0.385
    yg = y_roof - 0.012

    def gq(pts_local, out_n_, mat_=None, glass_=True):
        pts_w = [pt(a, b, c) for (a, b, c) in pts_local]
        if glass_:
            uv_ = [(0.05, 0.06), (0.45, 0.06), (0.45, 0.94), (0.05, 0.94)]
        else:
            uv_ = None
        _emit_quad(scene, pts_w, mat_ or paint, uvs=uv_, out_n=out_n_)

    # windscreen (front, raked) + rear hatch glass: true translucent BLEND glazing with a
    # deep layered cabin: raked glass -> rear bulkhead / front firewall -> floor -> headliner ->
    # front seat backs + headrests, steering wheel, dashboard cowl and rear bench in real 3D.
    def ws_x(yy_, back=0.0):
        t_ = (yy_ - (y_belt + 0.02)) / max(1e-4, (yg - y_belt - 0.02))
        return x1b + (x1r - x1b) * t_ - back

    def rs_x(yy_, back=0.0):
        t_ = (yy_ - (y_belt + 0.02)) / max(1e-4, (yg - y_belt - 0.02))
        return x0b + (x0r - x0b) * t_ + back

    gq([(x1b, y_belt + 0.02, -zb * 0.93), (x1b, y_belt + 0.02, zb * 0.93),
        (x1r, yg, zr * 0.93), (x1r, yg, -zr * 0.93)], (ca, 0.35, sa), "VehGlassSmokeDE")
    gq([(x0b, y_belt + 0.02, zb * 0.90), (x0b, y_belt + 0.02, -zb * 0.90),
        (x0r, yg, -zr * 0.90), (x0r, yg, zr * 0.90)], (-ca, 0.35, -sa), "VehGlassSmokeDE")

    y_fl = y_belt + 0.05           # cabin floor level
    y_ceil = yg - 0.045            # inner headliner level
    z_cab = zb * 0.80
    # rear cabin bulkhead behind the rear bench (deep light wall seen through windscreen)
    x_rb = x0r + 0.075
    gq([(x_rb, y_fl, z_cab), (x_rb, y_fl, -z_cab), (x_rb, y_ceil + 0.09, -z_cab * 0.88),
        (x_rb, y_ceil + 0.09, z_cab * 0.88)], (0.9, 0.1, 0.0), "CabinWallDE", False)
    # front firewall below dashboard (seen through rear hatch and side glass)
    x_ff = x1b - 0.62
    gq([(x_ff, y_fl, -z_cab), (x_ff, y_fl, z_cab), (x_ff, yg - 0.06, z_cab * 0.90),
        (x_ff, yg - 0.06, -z_cab * 0.90)], (-0.9, 0.1, 0.0), "CabinWallDE", False)
    # inner headliner plane (light roof lining) + dark cabin floor pan
    hz_c = zr * 0.82
    gq([(x1r - 0.04, yg - 0.008, -hz_c), (x0r + 0.04, yg - 0.008, -hz_c),
        (x0r + 0.04, yg - 0.008, hz_c), (x1r - 0.04, yg - 0.008, hz_c)],
       (0.0, -1.0, 0.0), "CabinHeadlinerDE", False)
    gq([(x0b + 0.30, y_fl + 0.005, -zb * 0.78), (x1b - 0.35, y_fl + 0.005, -zb * 0.78),
        (x1b - 0.35, y_fl + 0.005, zb * 0.78), (x0b + 0.30, y_fl + 0.005, zb * 0.78)],
       (0.0, 1.0, 0.0), "CabinFloorDE", False)
    # --- layering 1 (nearest glass): dark dashboard cowl + steering wheel + instrument binnacle
    yd0, yd1 = y_belt + 0.055, y_belt + cab_H * 0.36
    gq([(ws_x(yd0, 0.075), yd0, -zb * 0.71), (ws_x(yd0, 0.075), yd0, zb * 0.71),
        (ws_x(yd1, 0.095), yd1, zb * 0.64), (ws_x(yd1, 0.095), yd1, -zb * 0.64)], (ca, 0.35, sa), "CabinDashDE", False)
    # steering wheel ring + column (left-hand drive, driver at lz = -0.34)
    y_sw = y_belt + cab_H * 0.56
    z_sw = -0.34
    gq([(ws_x(y_sw, 0.17), y_sw - 0.15, z_sw - 0.15), (ws_x(y_sw, 0.17), y_sw - 0.15, z_sw + 0.15),
        (ws_x(y_sw + 0.03, 0.17), y_sw + 0.15, z_sw + 0.15), (ws_x(y_sw + 0.03, 0.17), y_sw + 0.15, z_sw - 0.15)],
       (ca, 0.2, sa), "CabinDashDE", False)
    gq([(ws_x(y_sw, 0.115), y_sw - 0.03, z_sw - 0.03), (ws_x(y_sw, 0.115), y_sw - 0.03, z_sw + 0.03),
        (ws_x(y_sw, 0.115), y_sw + 0.03, z_sw + 0.03), (ws_x(y_sw, 0.115), y_sw + 0.03, z_sw - 0.03)],
       (ca, 0.2, sa), "CabinSeatDE", False)
    # rear-view mirror hanging at top of windscreen + single wiper blade proud of the glass
    gq([(ws_x(yg - 0.08, 0.012), yg - 0.08, -0.15), (ws_x(yg - 0.08, 0.012), yg - 0.08, 0.15),
        (ws_x(yg - 0.125, 0.012), yg - 0.125, 0.13), (ws_x(yg - 0.125, 0.012), yg - 0.125, -0.13)],
       (ca, 0.35, sa), "NVV_DarkTrimDE", False)
    ya_, yb_ = y_belt + 0.085, y_belt + cab_H * 0.74
    gq([(ws_x(ya_, -0.018), ya_, -0.36), (ws_x(ya_, -0.018), ya_, 0.08),
        (ws_x(yb_, -0.018), yb_, 0.12), (ws_x(yb_, -0.018), yb_, -0.32)], (ca, 0.35, sa), "NVV_DarkTrimDE", False)
    # --- layering 2 (mid-depth): front seat backs + headrests (two front seats) + rear bench
    xs_f = ws_x(y_belt + cab_H * 0.48, 0.46)     # front seat back plane
    for z_seat, w_s in ((-0.35, 0.42), (0.35, 0.42)):
        # front face of seat back (seen through windscreen, slightly angled)
        gq([(xs_f, y_belt + 0.09, z_seat - w_s * 0.5), (xs_f, y_belt + 0.09, z_seat + w_s * 0.5),
            (xs_f, y_belt + cab_H * 0.88, z_seat + w_s * 0.42), (xs_f, y_belt + cab_H * 0.88, z_seat - w_s * 0.42)],
           (0.6, 0.1, 0.0), "CabinSeatDE", False)
        # shoulder trim insert (lighter) so seats read as sculpted rather than a flat card
        gq([(xs_f + 0.012, y_belt + cab_H * 0.34, z_seat - w_s * 0.38), (xs_f + 0.012, y_belt + cab_H * 0.34, z_seat + w_s * 0.38),
            (xs_f + 0.012, y_belt + cab_H * 0.66, z_seat + w_s * 0.33), (xs_f + 0.012, y_belt + cab_H * 0.66, z_seat - w_s * 0.33)],
           (0.6, 0.1, 0.0), "CabinSeatTrimDE", False)
        # headrest above
        gq([(xs_f + 0.015, y_belt + cab_H * 0.86, z_seat - 0.115), (xs_f + 0.015, y_belt + cab_H * 0.86, z_seat + 0.115),
            (xs_f + 0.015, yg - 0.075, z_seat + 0.105), (xs_f + 0.015, yg - 0.075, z_seat - 0.105)],
           (0.6, 0.1, 0.0), "CabinSeatDE", False)
    # rear bench back + three headrests in front of the rear bulkhead (real gap -> rear deck)
    x_rse = x0r + 0.16
    gq([(x_rse, y_belt + 0.14, z_cab * 0.82), (x_rse, y_belt + 0.14, -z_cab * 0.82),
        (x_rse, y_belt + cab_H * 0.76, -z_cab * 0.72), (x_rse, y_belt + cab_H * 0.76, z_cab * 0.72)],
       (0.9, 0.1, 0.0), "CabinSeatDE", False)
    for z_h in (-0.36, 0.0, 0.36):
        gq([(x_rse - 0.01, y_belt + cab_H * 0.74, z_h - 0.11), (x_rse - 0.01, y_belt + cab_H * 0.74, z_h + 0.11),
            (x_rse - 0.01, yg - 0.10, z_h + 0.10), (x_rse - 0.01, yg - 0.10, z_h - 0.10)],
           (0.9, 0.1, 0.0), "CabinSeatDE", False)
    # front seat backs seen from behind through the rear hatch (dark shells facing rearward)
    gq([(xs_f - 0.015, y_belt + 0.10, -z_cab * 0.78), (xs_f - 0.015, y_belt + 0.10, z_cab * 0.78),
        (xs_f - 0.015, y_belt + cab_H * 0.88, z_cab * 0.66), (xs_f - 0.015, y_belt + cab_H * 0.88, -z_cab * 0.66)],
       (-0.9, 0.1, 0.0), "CabinSeatDE", False)
    # --- layering 3 (nearest the rear hatch): parcel shelf / rear bench lower cushion + wiper
    gq([(rs_x(y_belt + 0.13, 0.075), y_belt + 0.13, zb * 0.66), (rs_x(y_belt + 0.13, 0.075), y_belt + 0.13, -zb * 0.66),
        (rs_x(y_belt + 0.34, 0.095), y_belt + 0.34, -zb * 0.55), (rs_x(y_belt + 0.34, 0.095), y_belt + 0.34, zb * 0.55)],
       (-ca, 0.35, -sa), "CabinSeatDE", False)
    # Cycle 8: translucent BLEND sky-reflection band across the upper windscreen/rear hatch
    yb_mid = y_belt + 0.02 + (yg - y_belt - 0.02) * 0.50
    xm_w = x1b + (x1r - x1b) * 0.50
    zm_w = zb * 0.93 + (zr * 0.93 - zb * 0.93) * 0.50
    gq([(xm_w, yb_mid, -zm_w), (xm_w, yb_mid, zm_w), (x1r, yg, zr * 0.93), (x1r, yg, -zr * 0.93)],
       (ca, 0.35, sa), "VehGlassBlueDE", False)
    xm_rw = x0b + (x0r - x0b) * 0.50
    zm_rw = zb * 0.90 + (zr * 0.90 - zb * 0.90) * 0.50
    gq([(xm_rw, yb_mid, zm_rw), (xm_rw, yb_mid, -zm_rw), (x0r, yg, -zr * 0.90), (x0r, yg, zr * 0.90)],
       (-ca, 0.35, -sa), "VehGlassBlueDE", False)
    # Cycle 11: diagonal sky glints proud of the windscreen & rear hatch
    gq([(ws_x(y_belt + cab_H * 0.52, -0.014), y_belt + cab_H * 0.52, -0.30),
        (ws_x(y_belt + cab_H * 0.52, -0.014), y_belt + cab_H * 0.52, -0.05),
        (ws_x(yg - 0.055, -0.014), yg - 0.055, 0.12), (ws_x(yg - 0.055, -0.014), yg - 0.055, -0.13)],
       (ca, 0.35, sa), "VehGlassBlueDE", False)
    gq([(rs_x(y_belt + cab_H * 0.50, -0.014), y_belt + cab_H * 0.50, 0.34),
        (rs_x(y_belt + cab_H * 0.50, -0.014), y_belt + cab_H * 0.50, 0.10),
        (rs_x(yg - 0.055, -0.014), yg - 0.055, -0.06), (rs_x(yg - 0.055, -0.014), yg - 0.055, 0.18)],
       (-ca, 0.35, -sa), "VehGlassBlueDE", False)
    # painted roof cap + slim front/rear header rails
    gq([(x0r - 0.025, yg + 0.028, -zr - 0.025), (x1r + 0.025, yg + 0.028, -zr - 0.025),
        (x1r + 0.025, yg + 0.028, zr + 0.025), (x0r - 0.025, yg + 0.028, zr + 0.025)],
       (0.0, 1.0, 0.0), None, False)
    # side windows: two panes per side separated by a painted B pillar + painted A/C pillars
    xm_b = 0.5 * (x0b + x1b)
    xm_r = 0.5 * (x0r + x1r)
    for side in (-1.0, 1.0):
        on_ = (-sa * side, 0.22, ca * side)
        # rear + front side panes: Cycle 10 BLEND glass with a RECESSED light interior wall
        # (0.70*zb -> ~25-30 cm inboard), floor/headliner, and layered seat/headrest silhouettes
        # at 0.86-0.90*zb so real parallax shifts between glass, seats and cabin wall.
        zb_in, zr_in = side * (zb * 0.70), side * (zr * 0.70)
        zb_se, zr_se = side * (zb * 0.855), side * (zr * 0.855)
        zb_s2, zr_s2 = side * (zb * 0.895), side * (zr * 0.895)
        gq([(x0b + 0.11, y_belt + 0.03, zb_in), (x1b - 0.11, y_belt + 0.03, zb_in),
            (x1r - 0.11, yg - 0.03, zr_in), (x0r + 0.11, yg - 0.03, zr_in)], on_, "CabinWallDE", False)
        # inner door card belt line + floor edge on the recessed wall
        gq([(x0b + 0.14, y_belt + 0.03, side * (zb * 0.715)), (x1b - 0.14, y_belt + 0.03, side * (zb * 0.715)),
            (x1b - 0.14, y_belt + 0.15, side * (zb * 0.715)), (x0b + 0.14, y_belt + 0.15, side * (zb * 0.715))],
           on_, "CabinFloorDE", False)
        # rear bench: two staggered seat backs (headrest + shoulder) closer to the glass
        for x_se_ in (xm_r - 0.10, x0r + 0.42):
            gq([(x_se_ - 0.22, y_belt + 0.05, zb_se), (x_se_ + 0.22, y_belt + 0.05, zb_se),
                (x_se_ + 0.19, y_belt + cab_H * 0.82, zr_se), (x_se_ - 0.19, y_belt + cab_H * 0.82, zr_se)],
               on_, "CabinSeatDE", False)
            gq([(x_se_ - 0.11, y_belt + cab_H * 0.80, zb_s2), (x_se_ + 0.11, y_belt + cab_H * 0.80, zb_s2),
                (x_se_ + 0.10, y_belt + cab_H * 0.97, zr_s2), (x_se_ - 0.10, y_belt + cab_H * 0.97, zr_s2)],
               on_, "CabinSeatDE", False)
            gq([(x_se_ - 0.16, y_belt + cab_H * 0.34, zb_s2), (x_se_ + 0.16, y_belt + cab_H * 0.34, zb_s2),
                (x_se_ + 0.13, y_belt + cab_H * 0.64, zr_s2), (x_se_ - 0.13, y_belt + cab_H * 0.64, zr_s2)],
               on_, "CabinSeatTrimDE", False)
        # driver seat back + headrest + steering wheel rim closer to front glass
        gq([(xm_r + 0.22, y_belt + 0.05, zb_se), (xm_r + 0.54, y_belt + 0.05, zb_se),
            (xm_r + 0.51, y_belt + cab_H * 0.86, zr_se), (xm_r + 0.25, y_belt + cab_H * 0.86, zr_se)], on_, "CabinSeatDE", False)
        gq([(xm_r + 0.32, y_belt + cab_H * 0.84, zb_s2), (xm_r + 0.46, y_belt + cab_H * 0.84, zb_s2),
            (xm_r + 0.45, yg - 0.075, zr_s2), (xm_r + 0.33, yg - 0.075, zr_s2)], on_, "CabinSeatDE", False)
        gq([(xm_r + 0.62, y_belt + cab_H * 0.46, zb_se), (xm_r + 0.72, y_belt + cab_H * 0.46, zb_se),
            (xm_r + 0.69, y_belt + cab_H * 0.72, zr_se), (xm_r + 0.59, y_belt + cab_H * 0.72, zr_se)], on_, "CabinDashDE", False)
        # translucent BLEND side glass (smoke tint) over the interior
        gq([(x0b + 0.09, y_belt + 0.02, side * zb), (xm_b - 0.055, y_belt + 0.02, side * zb),
            (xm_r - 0.055, yg, side * zr), (x0r + 0.09, yg, side * zr)], on_, "VehGlassSmokeDE")
        gq([(xm_b + 0.055, y_belt + 0.02, side * zb), (x1b - 0.08, y_belt + 0.02, side * zb),
            (x1r - 0.09, yg, side * zr), (xm_r + 0.055, yg, side * zr)], on_, "VehGlassSmokeDE")
        # Cycle 11: slanted sky-glint reflection streaks proud of the side panes + bright belt glint
        zb_g, zr_g = side * (zb + 0.013), side * (zr + 0.013)
        gq([(x0b + 0.22, y_belt + 0.06, zb_g), (x0b + 0.42, y_belt + 0.06, zb_g),
            (xm_r - 0.28, yg - 0.012, zr_g), (xm_r - 0.14, yg - 0.012, zr_g)], on_, "VehGlassBlueDE", False)
        gq([(xm_b + 0.12, y_belt + 0.06, zb_g), (xm_b + 0.28, y_belt + 0.06, zb_g),
            (x1r - 0.30, yg - 0.012, zr_g), (x1r - 0.20, yg - 0.012, zr_g)], on_, "VehGlassBlueDE", False)
        gq([(x0b + 0.10, y_belt + 0.02, side * (zb + 0.018)), (x1b - 0.09, y_belt + 0.02, side * (zb + 0.018)),
            (x1b - 0.09, y_belt + 0.065, side * (zb + 0.018)), (x0b + 0.10, y_belt + 0.065, side * (zb + 0.018))],
           on_, "TramGlassSkyDE", False)
        # Cycle 8: thicker painted B/A/C pillars (proud 0.012 so they cast a real frame)
        zb2, zr2 = side * (zb + 0.012), side * (zr + 0.012)
        gq([(xm_b - 0.075, y_belt, zb2), (xm_b + 0.075, y_belt, zb2),
            (xm_r + 0.075, y_roof + 0.004, zr2), (xm_r - 0.075, y_roof + 0.004, zr2)], on_, None, False)
        gq([(x1b - 0.095, y_belt, zb2), (x1b + 0.012, y_belt, zb2),
            (x1r + 0.012, y_roof + 0.004, zr2), (x1r - 0.110, y_roof + 0.004, zr2)], on_, None, False)
        gq([(x0b - 0.012, y_belt, zb2), (x0b + 0.105, y_belt, zb2),
            (x0r + 0.105, y_roof + 0.004, zr2), (x0r - 0.012, y_roof + 0.004, zr2)], on_, None, False)
        # painted belt rail under the side glass
        gq([(x0b, y_belt - 0.045, zb2), (x1b, y_belt - 0.045, zb2),
            (x1b, y_belt + 0.025, zb2), (x0b, y_belt + 0.025, zb2)], on_, None, False)
        # Cycle 8: translucent sky-reflection band over the upper half of both side panes
        zb3, zr3 = side * (zb + 0.009), side * (zr + 0.009)
        gq([(x0b + 0.12, y_belt + cab_H * 0.48, zb3), (xm_b - 0.085, y_belt + cab_H * 0.48, zb3),
            (xm_r - 0.085, yg - 0.008, zr3), (x0r + 0.12, yg - 0.008, zr3)], on_, "VehGlassBlueDE", False)
        gq([(xm_b + 0.085, y_belt + cab_H * 0.48, zb3), (x1b - 0.10, y_belt + cab_H * 0.48, zb3),
            (x1r - 0.115, yg - 0.008, zr3), (xm_r + 0.085, yg - 0.008, zr3)], on_, "VehGlassBlueDE", False)
        # door handles + side mirror (painted/dark slim quads) along the belt
        for hx_ in (xm_b + 0.02, xm_b + 0.60):
            gq([(hx_ - 0.085, y_belt - 0.085, side * (zb + 0.016)), (hx_ + 0.085, y_belt - 0.085, side * (zb + 0.016)),
                (hx_ + 0.085, y_belt - 0.035, side * (zb + 0.016)), (hx_ - 0.085, y_belt - 0.035, side * (zb + 0.016))],
               on_, "NVV_DarkTrimDE", False)
        # wing mirror on a short stalk at the A-pillar base
        mx_, mz_ = x1b - 0.06, side * (zb + 0.10)
        gq([(mx_ - 0.05, y_belt + 0.01, mz_ - 0.07), (mx_ + 0.05, y_belt + 0.01, mz_ - 0.07),
            (mx_ + 0.05, y_belt + 0.14, mz_ - 0.07), (mx_ - 0.05, y_belt + 0.14, mz_ - 0.07)], (ca, 0.3, sa), None, False)
        gq([(mx_ + 0.07, y_belt + 0.01, side * zb), (mx_ + 0.07, y_belt + 0.01, mz_ - 0.07),
            (mx_ + 0.07, y_belt + 0.08, mz_ - 0.07), (mx_ + 0.07, y_belt + 0.08, side * zb)],
           (-sa * side, 0.0, ca * side), "BenchSteelDE", False)
    # bumpers (dark)
    box(L * 0.5, L * 0.5 + 0.05, 0.26, 0.48, -W * 0.46, W * 0.46, "plinth_dark_de")
    box(-L * 0.5 - 0.05, -L * 0.5, 0.26, 0.48, -W * 0.46, W * 0.46, "plinth_dark_de")
    # headlights & taillights (flat lens quads on front/rear) + dark lens surrounds
    for side in (-1.0, 1.0):
        lz_c = side * W * 0.30
        gq([(L * 0.5 + 0.020, 0.50, lz_c - 0.20), (L * 0.5 + 0.020, 0.50, lz_c + 0.20),
            (L * 0.5 + 0.020, 0.72, lz_c + 0.20), (L * 0.5 + 0.020, 0.72, lz_c - 0.20)],
           (ca, 0.0, sa), "plinth_dark_de", False)
        gq([(L * 0.5 + 0.030, 0.525, lz_c - 0.16), (L * 0.5 + 0.030, 0.525, lz_c + 0.16),
            (L * 0.5 + 0.030, 0.695, lz_c + 0.16), (L * 0.5 + 0.030, 0.695, lz_c - 0.16)],
           (ca, 0.0, sa), "HeadlightWhiteDE", False)
        gq([(-L * 0.5 - 0.020, 0.56, lz_c + 0.20), (-L * 0.5 - 0.020, 0.56, lz_c - 0.20),
            (-L * 0.5 - 0.020, 0.76, lz_c - 0.20), (-L * 0.5 - 0.020, 0.76, lz_c + 0.20)],
           (-ca, 0.0, -sa), "plinth_dark_de", False)
        gq([(-L * 0.5 - 0.030, 0.585, lz_c + 0.16), (-L * 0.5 - 0.030, 0.585, lz_c - 0.16),
            (-L * 0.5 - 0.030, 0.735, lz_c - 0.16), (-L * 0.5 - 0.030, 0.735, lz_c + 0.16)],
           (-ca, 0.0, -sa), "RedSteelDE", False)
        # small amber indicator lens at outer corner
        gq([(L * 0.5 + 0.026, 0.67, lz_c + side * 0.10), (L * 0.5 + 0.026, 0.67, lz_c + side * 0.19),
            (L * 0.5 + 0.026, 0.71, lz_c + side * 0.19), (L * 0.5 + 0.026, 0.71, lz_c + side * 0.10)],
           (ca, 0.0, sa), "SignalAmberDE", False)
    # rear light strip wrapping around both rear corners + high-mounted centre brake bar
    for side in (-1.0, 1.0):
        gq([(-L * 0.5 - 0.026, 0.60, side * (W * 0.44)), (-L * 0.5 + 0.10, 0.60, side * (W * 0.50)),
            (-L * 0.5 + 0.10, 0.68, side * (W * 0.50)), (-L * 0.5 - 0.026, 0.68, side * (W * 0.44))],
           (-sa * side, 0.0, ca * side), "RedSteelDE", False)
    gq([(-L * 0.5 - 0.022, 0.91, -0.24), (-L * 0.5 - 0.022, 0.91, 0.24),
        (-L * 0.5 - 0.022, 0.95, 0.24), (-L * 0.5 - 0.022, 0.95, -0.24)],
       (-ca, 0.0, -sa), "RedSteelDE", False)
    # front grille bar + lower intake quad between headlights
    gq([(L * 0.5 + 0.018, 0.54, -W * 0.20), (L * 0.5 + 0.018, 0.54, W * 0.20),
        (L * 0.5 + 0.018, 0.68, W * 0.20), (L * 0.5 + 0.018, 0.68, -W * 0.20)],
       (ca, 0.0, sa), "plinth_dark_de", False)
    # license plates (white, front & rear) with proper outward normals
    def plate(lx_, sgn_):
        p = [pt(lx_, 0.30, -0.24), pt(lx_, 0.30, 0.24), pt(lx_, 0.44, 0.24), pt(lx_, 0.44, -0.24)]
        _emit_quad(scene, p, "RM_ParkingStripeWhite", out_n=(ca * sgn_, 0.0, sa * sgn_), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    plate(L * 0.5 + 0.058, 1.0)
    plate(-L * 0.5 - 0.058, -1.0)
    # roof rack rails on vans + every 3rd car (slim top quad + outer side quad per bar)
    has_rack = (style == "van") or (int(abs(wx * 7 + wz * 13)) % 3 == 0)
    if has_rack:
        rx0, rx1 = x0r + 0.14, x1r - 0.14
        rz_abs = min(W * 0.31, zr - 0.09)
        for rz_ in (-rz_abs, rz_abs):
            for (a0, a1, b0, b1) in ((rx0, rx1, rz_ - 0.035, rz_ + 0.035),):
                top = [pt(a0, y_roof + 0.075, b0), pt(a1, y_roof + 0.075, b0), pt(a1, y_roof + 0.075, b1), pt(a0, y_roof + 0.075, b1)]
                _emit_quad(scene, top, "BenchSteelDE", out_n=(0.0, 1.0, 0.0), uvs=[(0, 0), (1, 0), (1, 0.1), (0, 0.1)])
                sd = 1.0 if rz_ > 0 else -1.0
                sidep = [pt(a0, yg + 0.03, rz_ + sd * 0.035), pt(a1, yg + 0.03, rz_ + sd * 0.035),
                         pt(a1, y_roof + 0.075, rz_ + sd * 0.035), pt(a0, y_roof + 0.075, rz_ + sd * 0.035)]
                _emit_quad(scene, sidep, "BenchSteelDE", out_n=(-sa * sd, 0.0, ca * sd), uvs=[(0, 0), (1, 0), (1, 0.1), (0, 0.1)])
        for cx_bar in (0.5 * (rx0 + rx1) - 0.42, 0.5 * (rx0 + rx1) + 0.42):
            top = [pt(cx_bar - 0.035, y_roof + 0.095, -rz_abs), pt(cx_bar + 0.035, y_roof + 0.095, -rz_abs),
                   pt(cx_bar + 0.035, y_roof + 0.095, rz_abs), pt(cx_bar - 0.035, y_roof + 0.095, rz_abs)]
            _emit_quad(scene, top, "BenchSteelDE", out_n=(0.0, 1.0, 0.0), uvs=[(0, 0), (0.1, 0), (0.1, 1), (0, 1)])
    # wheels: Cycle 9 extruded 8-gon tires with real sidewall depth, tread band and
    # recessed alloy rim dish; dark wheel-well quad + rounded arch lip on the body side.
    wr = 0.31
    wl_xs = (L * 0.31, -L * 0.31)
    z_out_a = W * 0.5 + 0.018
    z_in_a = W * 0.5 - 0.055
    z_rim_a = W * 0.5 + 0.004
    z_hub_a = W * 0.5 - 0.030
    r_rim_a = wr * 0.62
    for wlx in wl_xs:
        for side in (-1.0, 1.0):
            wy = wr - 0.015  # wheel center height so bottom sits flush with ground
            rings = {}
            for (nm_, rr_, zz_) in (("in", wr, z_in_a), ("out", wr, z_out_a), ("rim", r_rim_a, z_rim_a)):
                ids_ = []
                for k in range(8):
                    ang = math.tau * k / 8.0 + math.pi / 8.0
                    ids_.append(scene.mesh.add_vert(*scene.to_local(*pt(wlx + math.cos(ang) * rr_, wy + math.sin(ang) * rr_, side * zz_))))
                rings[nm_] = ids_
            for (ra_, rb_, mat_) in (("in", "out", "CarTireDE"), ("out", "rim", "CarTireDE")):
                A_, B_ = rings[ra_], rings[rb_]
                for k in range(8):
                    jn = (k + 1) % 8
                    ids_ = (A_[k], A_[jn], B_[jn], B_[k]) if side > 0 else (A_[jn], A_[k], B_[k], B_[jn])
                    scene.mesh.add_face(ids_, mat_, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)
            # recessed alloy rim dish funnel to hub center
            c_idx = scene.mesh.add_vert(*scene.to_local(*pt(wlx, wy, side * z_hub_a)))
            H_ = rings["rim"]
            for k in range(8):
                jn = (k + 1) % 8
                tri_ = (c_idx, H_[k], H_[jn]) if side > 0 else (c_idx, H_[jn], H_[k])
                scene.mesh.add_face(tri_, "CarRimDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=True)
            # rounded wheel-arch lip (4 segments) + dark wheel-well backing quad
            _wheel_arch_ring(scene, wx, wz, yaw_deg, wlx, side, wy, wr, W * 0.5 + 0.006, "plinth_dark_de", nseg=4)
            well = [pt(wlx - wr * 0.98, wy - wr * 0.98, side * (W * 0.5 - 0.004)),
                    pt(wlx + wr * 0.98, wy - wr * 0.98, side * (W * 0.5 - 0.004)),
                    pt(wlx + wr * 0.98, wy + wr * 1.02, side * (W * 0.5 - 0.004)),
                    pt(wlx - wr * 0.98, wy + wr * 1.02, side * (W * 0.5 - 0.004))]
            _emit_quad(scene, well, "plinth_dark_de", out_n=(-sa * side, 0.0, ca * side), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    scene.prop_anchors.append({
        "kind": f"car_{style}", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(gmin, 3), "bottom_y": round(gmin, 3), "embed_m": 0.0,
    })
    return {"y_ground": gmin, "length": L, "width": W, "height": H + cab_H}


def _seg_point_dist(px, pz, ax_, az_, bx_, bz_):
    dx, dz = bx_ - ax_, bz_ - az_
    L2 = dx * dx + dz * dz
    if L2 < 1e-9:
        return math.hypot(px - ax_, pz - az_)
    t = max(0.0, min(1.0, ((px - ax_) * dx + (pz - az_) * dz) / L2))
    return math.hypot(px - (ax_ + dx * t), pz - (az_ + dz * t))


def _point_in_poly(px, pz, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / ((zj - zi) or 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def _clear_of_polys(px, pz, polys, margin=0.8):
    for poly, (bx0, bx1, bz0, bz1) in polys:
        if px < bx0 - margin or px > bx1 + margin or pz < bz0 - margin or pz > bz1 + margin:
            continue
        if _point_in_poly(px, pz, poly):
            return False
        n = len(poly)
        for i in range(n):
            a = poly[i]
            b_ = poly[(i + 1) % n]
            if _seg_point_dist(px, pz, a[0], a[1], b_[0], b_[1]) < margin:
                return False
    return True


def add_pylon_sign(sc, wx, wz, yaw_deg, text, bg_rgb, footprints):
    """Cycle 3 double-sided retail pylon sign on galvanized pole with concrete plinth."""
    sp = safe_spot(sc, wx, wz, footprints, pad=1.6, bld_margin=2.4, max_r=6.0)
    if sp is None:
        return False
    x, z = sp
    gy = ground_min(sc, x, z, r=0.55)
    rad = math.radians(float(yaw_deg))
    add_world_cyl(sc, x, z, gy - 0.55, gy + 4.55, 0.095, "GalvSteelDE", segs=8, cap_top=True)
    add_world_cyl(sc, x, z, gy - 0.40, gy + 0.30, 0.22, "concrete_conc", segs=8, cap_top=True)
    yc = gy + 4.85
    # dark steel cabinet frame 3.55 x 1.62 x 0.26
    add_oriented_bar(sc, x, yc, z, rad, 3.55, 0.26, 1.62, "DarkMetalFrameDE")
    try:
        skey = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=tuple(bg_rgb), fg_rgb=(248, 246, 238))
    except Exception:
        skey = None
    if skey:
        ca, sa = math.cos(rad), math.sin(rad)
        tx, tz = ca, -sa
        nx, nz = sa, ca
        hw, hh, hd = 1.66, 0.72, 0.145
        for sgn in (-1.0, 1.0):
            # facing normal = sgn * (nx, nz); tangent order chosen so image reads left->right
            if sgn > 0:
                p_a = (x - tx * hw + nx * hd, yc + hh, z - tz * hw + nz * hd)
                p_b = (x + tx * hw + nx * hd, yc + hh, z + tz * hw + nz * hd)
                p_c = (x + tx * hw + nx * hd, yc - hh, z + tz * hw + nz * hd)
                p_d = (x - tx * hw + nx * hd, yc - hh, z - tz * hw + nz * hd)
            else:
                p_a = (x + tx * hw - nx * hd, yc + hh, z + tz * hw - nz * hd)
                p_b = (x - tx * hw - nx * hd, yc + hh, z - tz * hw - nz * hd)
                p_c = (x - tx * hw - nx * hd, yc - hh, z - tz * hw - nz * hd)
                p_d = (x + tx * hw - nx * hd, yc - hh, z + tz * hw - nz * hd)
            _emit_quad(sc, [p_d, p_c, p_b, p_a], skey, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)],
                       out_n=(nx * sgn, 0.0, nz * sgn))
    return True


def add_cart_corral(sc, wx, wz, yaw_deg):
    """Cycle 3 supermarket shopping-cart corral: 4 galvanized posts welded to top rails
    and back basket panel, fully grounded."""
    if tm_is_asphalt(sc.fsb, wx, wz) or not is_clear_of_asphalt(sc, wx, wz, pad=1.0):
        return False
    gy = ground_min(sc, wx, wz, r=0.9)
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    tx, tz = ca, -sa
    nx, nz = sa, ca
    hw, hd = 1.25, 0.55
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            px = wx + tx * hw * sx + nx * hd * sz
            pz = wz + tz * hw * sx + nz * hd * sz
            add_world_cyl(sc, px, pz, gy - 0.50, gy + 1.05, 0.030, "GalvSteelDE", segs=6, cap_top=True)
    # top rail loop at post tops (endpoints co-located with post top center -> welded grounded comp)
    def bar(ax_, az_, bx_, bz_, y):
        add_wire_segment(sc, ax_, y, az_, bx_, y, bz_, "GalvSteelDE", thick=0.030)
    for sz in (-1.0, 1.0):
        bar(wx - tx * hw + nx * hd * sz, wz - tz * hw + nz * hd * sz,
            wx + tx * hw + nx * hd * sz, wz + tz * hw + nz * hd * sz, gy + 1.05)
    for sx in (-1.0, 1.0):
        bar(wx + tx * hw * sx + nx * hd, wz + tz * hw * sx + nz * hd,
            wx + tx * hw * sx - nx * hd, wz + tz * hw * sx - nz * hd, gy + 1.05)
    # back wire-mesh panel (vertical quads from top rail down to 0.32 m)
    bx = wx - nx * hd
    bz = wz - nz * hd
    for frac0, frac1 in ((0.0, 0.5), (0.5, 1.0)):
        ax_ = bx + tx * hw * (2.0 * frac0 - 1.0)
        az_ = bz + tz * hw * (2.0 * frac0 - 1.0)
        bx_ = bx + tx * hw * (2.0 * frac1 - 1.0)
        bz_ = bz + tz * hw * (2.0 * frac1 - 1.0)
        _emit_quad(sc, [(ax_, gy + 1.05, az_), (bx_, gy + 1.05, bz_),
                        (bx_, gy + 0.34, bz_), (ax_, gy + 0.34, az_)],
                   "GalvSteelDE", out_n=(-nx, 0.0, -nz), uvs=[(0, 0), (1.2, 0), (1.2, 0.8), (0, 0.8)])
    return True


def add_forecourt_and_cars(sc, key, rect, footprints, polys=None):
    """Cycle 3 terrain-draped retail/facility forecourts: 2.8 m terrain-hugging paver
    cells (buried retaining skirts, zero levitation, strictly off GM_ASPHALT and
    outside building footprints), parking-bay stripes, parked cars, cart corrals and
    double-sided pylon signs."""
    stats = {"forecourt_quads": 0, "cars": 0, "corrals": 0, "pylon_signs": 0}
    x0b, x1b, z0b, z1b = rect
    car_cols = [(192, 195, 198), (34, 38, 44), (134, 36, 34), (36, 68, 122), (212, 208, 196), (62, 86, 74), (146, 150, 158), (90, 44, 94)]
    ci = 0
    pk = pkey(key)
    for entry in FORECOURTS.get(pk, []):
        if len(entry) == 7:
            label, fcx, fcz, hw, hd, mat, n_cars = entry
        else:
            fcx, fcz, hw, hd, mat, n_cars = entry
            label = "fc"
        # clip slab to this sub-block rect (margin 0.9) -> disjoint across sub-blocks
        sx0 = max(fcx - hw, x0b + 0.9)
        sx1 = min(fcx + hw, x1b - 0.9)
        sz0 = max(fcz - hd, z0b + 0.9)
        sz1 = min(fcz + hd, z1b - 0.9)
        if sx1 - sx0 < 2.8 or sz1 - sz0 < 2.8:
            continue
        cell = 2.8
        nx = max(1, int(round((sx1 - sx0) / cell)))
        nz = max(1, int(round((sz1 - sz0) / cell)))
        cw = (sx1 - sx0) / nx
        cd = (sz1 - sz0) / nz
        apron_cells = []
        keep_c = [[False] * nz for _ in range(nx)]
        for ix in range(nx):
            for iz in range(nz):
                xa = sx0 + ix * cw
                za = sz0 + iz * cd
                xb_, zb_ = xa + cw, za + cd
                xm, zm = 0.5 * (xa + xb_), 0.5 * (za + zb_)
                test_pts = [(xa, za), (xb_, za), (xb_, zb_), (xa, zb_), (xm, zm),
                            (xm, za), (xm, zb_), (xa, zm), (xb_, zm)]
                if any(tm_is_asphalt(sc.fsb, qx, qz) for qx, qz in test_pts):
                    continue
                if polys:
                    if not all(_clear_of_polys(qx, qz, polys, margin=0.55) for qx, qz in test_pts):
                        continue
                elif not all(is_clear_of_boxes(qx, qz, footprints, margin=0.35) for qx, qz in test_pts):
                    continue
                keep_c[ix][iz] = True
                apron_cells.append((xa, za, xb_, zb_, xm, zm))
        if apron_cells:
            nodes = [[(sx0 + i * cw, sz0 + j * cd) for j in range(nz + 1)] for i in range(nx + 1)]
            n_ok = _drape_grid_shared(sc, nodes, lambda ix, iz: mat if keep_c[ix][iz] else None,
                                      y_lift=0.042, uv_s=2.4, skirt_depth=0.40)
            stats["forecourt_quads"] += n_ok
        # parking-bay stripes along the flatter central band of the apron
        stripe_cells = apron_cells[::3]
        for (xa, za, xb_, zb_, xm, zm) in stripe_cells[:9]:
            # one longitudinal divider stripe per selected cell
            q = [(xm - 0.065, za + 0.25), (xm + 0.065, za + 0.25),
                 (xm + 0.065, zb_ - 0.25), (xm - 0.065, zb_ - 0.25)]
            if all(not tm_is_asphalt(sc.fsb, qx, qz) for qx, qz in q):
                _drape_direct_quad(sc, q, 0.047, "RM_ParkingStripeWhite", uv_s=1.0, skirt_depth=0.0)
        # parked cars placed on/vicinity of apron cells
        # Cycle 5: shared-vertex grids freed headroom -> full curated car counts restored
        car_fac = 1.0
        n_cars = max(0, int(round(n_cars * car_fac)))
        if n_cars > 0:
            rng = random.Random(int(abs(fcx * 31 + fcz * 17)) + 5)
            placed_here = 0
            tries = 0
            cands = list(apron_cells)
            rng.shuffle(cands)
            while placed_here < n_cars and tries < 70 and cands:
                tries += 1
                tx = fcx + rng.uniform(-hw * 0.85, hw * 0.85)
                tz = fcz + rng.uniform(-hd * 0.80, hd * 0.80)
                if not (x0b + 1.6 <= tx <= x1b - 1.6 and z0b + 1.6 <= tz <= z1b - 1.6):
                    continue
                if not is_clear_of_asphalt(sc, tx, tz, pad=1.45):
                    continue
                if polys:
                    if not _clear_of_polys(tx, tz, polys, margin=2.5):
                        continue
                elif not is_clear_of_boxes(tx, tz, footprints, margin=2.7):
                    continue
                if any(math.hypot(tx - px, tz - pz) < 5.4 for px, pz in FORECOURT_CARS):
                    continue
                # require nearby apron cell (within 2.2m) so car sits on paved lot, not bare terrain
                if not any(math.hypot(tx - c[4], tz - c[5]) < 2.2 for c in cands):
                    continue
                gs = [sample_ground_y(sc.fsb, tx + ox, tz + oz) for ox in (-1.6, 0.0, 1.6) for oz in (-0.95, 0.0, 0.95)]
                if max(gs) - min(gs) > 0.42:
                    continue
                yaw = rng.choice([0.0, 90.0, 0.0, 90.0, 90.0, 180.0, 270.0]) + rng.uniform(-7.0, 7.0)
                style = ("sedan", "wagon", "sedan", "van", "wagon")[ci % 5]
                try:
                    add_lean_car(sc, tx, tz, yaw, color_rgb=car_cols[ci % len(car_cols)], style=style)
                    FORECOURT_CARS.append((tx, tz))
                    placed_here += 1
                    ci += 1
                    stats["cars"] += 1
                except Exception as exc:
                    print("  car warn:", exc)
                    break
    # double-sided pylon signs at curated anchors
    p_cfg = {"REWE": (196, 24, 32), "TEDOX": (168, 22, 28), "ALDI": (0, 72, 150),
             "LIDL": (0, 82, 148), "ROSSMANN": (200, 20, 48),
             "BECKER SONDERPOSTEN": (232, 122, 20), "MUEHLENLADEN": (108, 70, 40),
             "BAECKEREI RIEDE": (92, 54, 30), "NAHKAUF": (205, 20, 40),
             "SPIELHAUS": (110, 64, 30), "KIOSK NIEMEYER": (26, 68, 128)}
    for (label, px, pz, yaw_deg) in PYLON_ANCHORS.get(pk, []):
        if not (x0b + 1.6 <= px <= x1b - 1.6 and z0b + 1.6 <= pz <= z1b - 1.6):
            continue
        bg = p_cfg.get(label, (40, 46, 54))
        if add_pylon_sign(sc, px, pz, yaw_deg, label, bg, footprints):
            stats["pylon_signs"] += 1
    # cart corrals
    for (cx_, cz_, yw) in CORRAL_ANCHORS.get(pk, []):
        if not (x0b + 1.4 <= cx_ <= x1b - 1.4 and z0b + 1.4 <= cz_ <= z1b - 1.4):
            continue
        if add_cart_corral(sc, cx_, cz_, yw):
            stats["corrals"] += 1
    return stats


def add_forecourt_islands(sc, key, rect, footprints, polys=None):
    """Cycle 9: denser planned raised planting islands inside retail forecourts (Lidl /
    Becker / ALDI / REWE / tedox / Rossmann). Each island is a granite-curbed 8-gon bed
    with dark soil, clipped low shrub mound (alpha-MASK leaf cards) and flower clumps, plus
    one curated native shade tree registered through sc.add_tree (with nearby fallback spots
    so trees are still added when the exact center sits inside the 6.4 m tree exclusion
    radius) and occasional bench / bike hoop micro-detail. Skips spots occupied by parked
    cars, asphalt or buildings."""
    pk = pkey(key)
    if pk not in ("n1a", "n1b", "n2", "n3"):
        return 0
    x0b, x1b, z0b, z1b = rect
    cap = {"n2": 9, "n1a": 7, "n1b": 6, "n3": 8}.get(pk, 2)
    placed = 0
    island_xy = []
    rng = random.Random(8800 + sum((i + 1) * ord(c) for i, c in enumerate(pk)) * 7)
    species_cycle = ("linden", "oak", "linden", "birch", "oak", "linden", "birch", "oak")

    def spot_ok(px, pz, R_o=1.95):
        edge = R_o + 1.15
        if not (x0b + edge <= px <= x1b - edge and z0b + edge <= pz <= z1b - edge):
            return False
        tight = pk in ("n1b", "n3")
        if any(math.hypot(px - cx_, pz - cz_) < (3.5 if tight else 4.0) for cx_, cz_ in FORECOURT_CARS):
            return False
        if any(math.hypot(px - ix_, pz - iz_) < (4.8 if tight else 5.6) for ix_, iz_ in island_xy):
            return False
        if polys and not _clear_of_polys(px, pz, polys, margin=R_o + (0.75 if tight else 1.05)):
            return False
        if not polys and not is_clear_of_boxes(px, pz, footprints, margin=R_o + (0.90 if tight else 1.25)):
            return False
        for a in range(0, 360, 30):
            r_out = R_o + 0.35
            for rr in (0.35, r_out * 0.66, r_out):
                if tm_is_asphalt(sc.fsb, px + rr * math.cos(math.radians(a)), pz + rr * math.sin(math.radians(a))):
                    return False
        gs_ = [sample_ground_y(sc.fsb, px + ox, pz + oz) for ox in (-1.5, 0.0, 1.5) for oz in (-0.85, 0.0, 0.85)]
        if max(gs_) - min(gs_) > 0.55:
            return False
        return True

    def emit_island(px, pz, R_o, R_i, Hb):
        nonlocal placed
        gy = min(sample_ground_y(sc.fsb, px + ox, pz + oz) for ox in (-R_o * 0.6, 0.0, R_o * 0.6) for oz in (-R_o * 0.4, 0.0, R_o * 0.4))
        nseg = 8
        yaw_off = rng.uniform(0.0, math.tau)
        ro = [(px + math.cos(math.tau * k / nseg + yaw_off) * R_o, pz + math.sin(math.tau * k / nseg + yaw_off) * R_o) for k in range(nseg)]
        ri = [(px + math.cos(math.tau * k / nseg + yaw_off) * R_i, pz + math.sin(math.tau * k / nseg + yaw_off) * R_i) for k in range(nseg)]
        y_bot = gy - 0.28
        y_top = gy + Hb
        y_soil = gy + Hb - 0.045
        # shared-vertex curb outer wall, rim top, inner lip + soil fan (4 quads + 8 tris per island)
        for k in range(nseg):
            kn = (k + 1) % nseg
            am = math.tau * (k + 0.5) / nseg + yaw_off
            on_o = (math.cos(am), 0.0, math.sin(am))
            _emit_quad(sc, [(ro[k][0], y_bot, ro[k][1]), (ro[kn][0], y_bot, ro[kn][1]),
                            (ro[kn][0], y_top, ro[kn][1]), (ro[k][0], y_top, ro[k][1])],
                       "BordsteinGranitDE", out_n=on_o, uvs=[(0, 0), (0.8, 0), (0.8, 0.28), (0, 0.28)])
            _emit_quad(sc, [(ro[k][0], y_top, ro[k][1]), (ro[kn][0], y_top, ro[kn][1]),
                            (ri[kn][0], y_top, ri[kn][1]), (ri[k][0], y_top, ri[k][1])],
                       "BordsteinGranitDE", out_n=(0.0, 1.0, 0.0), uvs=[(0, 0), (0.7, 0), (0.6, 0.18), (0, 0.18)])
            _emit_quad(sc, [(ri[k][0], y_top, ri[k][1]), (ri[kn][0], y_top, ri[kn][1]),
                            (ri[kn][0], y_soil, ri[kn][1]), (ri[k][0], y_soil, ri[k][1])],
                       "concrete_conc", out_n=(-on_o[0], 0.5, -on_o[2]), uvs=[(0, 0), (0.6, 0), (0.6, 0.14), (0, 0.14)])
            _emit_tri(sc, [(px, y_soil + 0.02, pz), (ri[k][0], y_soil, ri[k][1]), (ri[kn][0], y_soil, ri[kn][1])],
                      "AllotmentSoilDE", out_n=(0.0, 1.0, 0.0))
        # clipped low shrub mound: 6 crossed leaf cards + 3 flower clumps
        for q in range(6):
            ang_ = rng.uniform(0.0, math.tau)
            rad_ = rng.uniform(0.10, R_i * 0.56)
            cx_ = px + math.cos(ang_) * rad_
            cz_ = pz + math.sin(ang_) * rad_
            yaw_c = rng.uniform(0.0, math.tau)
            tilt = rng.uniform(-0.28, 0.28) if q < 4 else math.pi * 0.5
            cy_, sy_ = math.cos(yaw_c), math.sin(yaw_c)
            ct_, st_ = math.cos(tilt), math.sin(tilt)
            lc_ = sc.to_local(cx_, gy + 0.40, cz_)
            sc.add_foliage_card(lc_, (cy_ * ct_, sy_ * ct_, st_), (-sy_, cy_, 0.0), 0.54, 0.47, mat_name="BotanicalLeafMaskDE")
        for q in range(3):
            ang_ = rng.uniform(0.0, math.tau)
            fx_ = px + math.cos(ang_) * (R_i * 0.65)
            fz_ = pz + math.sin(ang_) * (R_i * 0.65)
            add_world_cyl(sc, fx_, fz_, gy + Hb - 0.02, gy + Hb + 0.15, 0.21, "FlowerLavenderDE" if q == 0 else "FlowerYellowDE", segs=6, cap_top=True)
        # Cycle 10: low stone planter blocks (2 per island rim): sandstone curb box + soil
        # top + 2 leafy shrub cards + flower row, giving crisp street-level structural read
        for q_p in range(2 if pk == "n3" else 1):
            pa_ = rng.uniform(0.0, math.tau) + q_p * math.pi
            pr_ = R_o + 0.52
            bx_p = px + math.cos(pa_) * pr_
            bz_p = pz + math.sin(pa_) * pr_
            byaw_p = math.degrees(pa_) + 90.0
            _box_oriented(sc, bx_p, bz_p, byaw_p, -0.62, 0.62, -0.30, 0.30,
                          gy - 0.10, gy + 0.42, "SandstoneBuffDE", skip_bottom=False)
            _box_oriented(sc, bx_p, bz_p, byaw_p, -0.52, 0.52, -0.22, 0.22,
                          gy + 0.42, gy + 0.455, "AllotmentSoilDE", skip_bottom=True)
            _box_oriented(sc, bx_p, bz_p, byaw_p, -0.68, 0.68, -0.36, 0.36,
                          gy + 0.42, gy + 0.48, "ConcreteLightDE", skip_bottom=True)
            lcp_ = sc.to_local(bx_p, gy + 0.74, bz_p)
            sc.add_foliage_card(lcp_, (math.cos(math.radians(byaw_p)) * 0.5, math.sin(math.radians(byaw_p)) * 0.5, 0.86),
                                (-math.sin(math.radians(byaw_p)), math.cos(math.radians(byaw_p)), 0.0), 0.42, 0.30,
                                mat_name="BotanicalLeafMaskDE")
            lcp2_ = sc.to_local(bx_p, gy + 0.72, bz_p)
            sc.add_foliage_card(lcp2_, (math.cos(math.radians(byaw_p)), math.sin(math.radians(byaw_p)), 0.0),
                                (0.0, 0.0, 1.0), 0.46, 0.28, mat_name="BotanicalLeafMaskDE")
        # occasional timber/steel bench on the island rim facing the lot
        if placed % 3 == 1 and R_o >= 1.8:
            bx_ = px + rng.uniform(-0.25, 0.25)
            bz_ = pz + rng.uniform(-0.25, 0.25)
            byaw = rng.uniform(0.0, 180.0)
            _box_oriented(sc, bx_, bz_, byaw, -0.78, 0.78, -0.22, 0.22,
                          gy + Hb, gy + Hb + 0.43, "PorchTimberDE", skip_bottom=True)
            rad_b = math.radians(byaw)
            for bx_l in (-0.62, 0.62):
                lx_ = bx_ + bx_l * math.cos(rad_b)
                lz_ = bz_ + bx_l * math.sin(rad_b)
                _box_oriented(sc, lx_, lz_, byaw, -0.04, 0.04, -0.18, 0.18,
                              gy + Hb - 0.02, gy + Hb + 0.04, "BenchSteelDE", skip_bottom=True)
        # curated shade tree (native scene.add_tree entry, zero GLB verts), nearby fallback spot if blocked
        sp_ = species_cycle[(placed + sum(ord(c) for c in pk)) % len(species_cycle)]
        sc_scale = 0.94 if R_o >= 1.8 else 0.82
        ok_tree = False
        for (tx_, tz_) in ((px, pz), (px + 2.2, pz), (px - 2.2, pz), (px, pz + 2.2), (px, pz - 2.2),
                           (px + 1.8, pz + 1.8), (px - 1.8, pz - 1.8)):
            if ok_tree:
                break
            if not (x0b + 2.2 <= tx_ <= x1b - 2.2 and z0b + 2.2 <= tz_ <= z1b - 2.2):
                continue
            ok_tree = add_curated_tree(sc, tx_, tz_, species=sp_, scale=sc_scale)
        island_xy.append((px, pz))
        placed += 1
        return True

    for entry in FORECOURTS.get(pk, []):
        if placed >= cap:
            break
        if len(entry) == 7:
            label, fcx, fcz, hw, hd, mat, n_cars = entry
        else:
            fcx, fcz, hw, hd, mat, n_cars = entry
            label = "fc"
        if hw * hd < 90.0:
            continue
        # dense candidate lattice across the apron (outer ring + inner ring + center)
        cands = [(0.0, 0.0)]
        for k in range(1, 4):
            sc_r = 0.30 * k
            for ang in (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0):
                a_ = math.radians(ang + (15.0 if k == 2 else 0.0))
                cands.append((math.cos(a_) * hw * sc_r * 1.15, math.sin(a_) * hd * sc_r * 1.15))
        # prefer outer/apron edges slightly before center so islands frame parking aisles
        cands = cands[1:]
        sizes = ((1.95, 1.60, 0.20), (1.58, 1.27, 0.17), (1.34, 1.08, 0.16))
        for (R_o, R_i, Hb) in sizes:
            for (ox, oz) in cands:
                if placed >= cap:
                    break
                px, pz = fcx + ox, fcz + oz
                if spot_ok(px, pz, R_o=R_o):
                    emit_island(px, pz, R_o, R_i, Hb)
                    break
    # Cycle 10: clipped low hedge links between nearby planting islands (form green
    # island chains along retail parking aisles) - leaf-card hedges cost no heavy geometry.
    hedge_links = 0
    hedge_segs_used = []

    dbg_hl = bool(os.environ.get("KS_DBG_HEDGE"))
    tight_hl = pk in ("n1b", "n3")
    hl_cfg = {"n1b": (17.0, (0.0, 0.52), (0.48, 1.0)), "n3": (21.0, (0.0, 0.56), (0.44, 1.0))}.get(pk, (21.0, (0.0, 0.62), (0.38, 1.0)))

    def _link_why(pts_t, p0_, p1_):
        # perpendicular normal for lateral asphalt clearance
        ln_ = math.hypot(p1_[0] - p0_[0], p1_[1] - p0_[1]) or 1.0
        nx_h = -(p1_[1] - p0_[1]) / ln_
        nz_h = (p1_[0] - p0_[0]) / ln_
        for (hx_, hz_) in pts_t:
            if not (x0b + 2.2 <= hx_ <= x1b - 2.2 and z0b + 2.2 <= hz_ <= z1b - 2.2):
                return "bounds"
            if (tm_is_asphalt(sc.fsb, hx_, hz_) or tm_is_asphalt(sc.fsb, hx_ + nx_h * 0.62, hz_ + nz_h * 0.62)
                    or tm_is_asphalt(sc.fsb, hx_ - nx_h * 0.62, hz_ - nz_h * 0.62)):
                return "asphalt"
            if tight_hl and any(math.hypot(hx_ - cx_, hz_ - cz_) < 2.65 for cx_, cz_ in FORECOURT_CARS):
                return "car"
            if polys and not _clear_of_polys(hx_, hz_, polys, margin=1.55):
                return "poly"
        return ""

    def _link_clear(pts_t, p0_=None, p1_=None):
        return _link_why(pts_t, p0_, p1_) == ""

    for i_i in range(len(island_xy)):
        for j_i in range(i_i + 1, len(island_xy)):
            ax_, az_ = island_xy[i_i]
            bx_, bz_ = island_xy[j_i]
            dd_ = math.hypot(bx_ - ax_, bz_ - az_)
            if dd_ < 4.6 or dd_ > hl_cfg[0]:
                continue
            ux_h, uz_h = (bx_ - ax_) / dd_, (bz_ - az_) / dd_
            gap0, gap1 = 2.05, dd_ - 2.05
            # try full link, then progressively shorter partial links from both ends
            placed_hl = False
            for (f0, f1) in ((0.0, 1.0),) + hl_cfg[1:]:
                g0 = gap0 + (gap1 - gap0) * f0
                g1 = gap0 + (gap1 - gap0) * f1
                if g1 - g0 < 1.9:
                    continue
                p0_ = (ax_ + ux_h * g0, az_ + uz_h * g0)
                p1_ = (bx_ - ux_h * (dd_ - g1), bz_ - uz_h * (dd_ - g1))
                # skip if midpoint runs through an existing hedge link
                mid_ = (0.5 * (p0_[0] + p1_[0]), 0.5 * (p0_[1] + p1_[1]))
                if any(math.hypot(mid_[0] - qx, mid_[1] - qz) < 1.6 for (qx, qz) in hedge_segs_used):
                    continue
                pts_t = [(p0_[0] + (p1_[0] - p0_[0]) * t_h, p0_[1] + (p1_[1] - p0_[1]) * t_h) for t_h in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
                why_ = _link_why(pts_t, p0_, p1_)
                if why_ == "":
                    add_hedge_lite(sc, p0_, p1_, height=0.72, width=0.52, seed=9100 + i_i * 17 + j_i * 5)
                    hedge_segs_used.append(mid_)
                    hedge_links += 1
                    placed_hl = True
                    if dbg_hl:
                        print(f"  [hedge {pk}] LINK {i_i}-{j_i} d={dd_:.1f} span={g1 - g0:.1f} ({f0:.2f},{f1:.2f})")
                    break
                if dbg_hl and (f0, f1) == (0.0, 1.0):
                    print(f"  [hedge {pk}] {i_i}-{j_i} d={dd_:.1f} full blocked: {why_}")
            if placed_hl:
                continue
    # Cycle 11: cross-boundary hedge links spanning the retail block seams
    # (n1a | n1b at x=5975 and n2 | n3 at x=6330)
    seam_cfg = {"n1b": ("n1a", 5975.0), "n3": ("n2", 6330.0)}
    if pk in seam_cfg and RETAIL_ISLANDS_BY_PK.get(seam_cfg[pk][0]):
        nb_pk, seam_x = seam_cfg[pk]
        mine_ = [(px_, pz_, False) for (px_, pz_) in island_xy]
        other_ = [(px_, pz_, True) for (px_, pz_) in RETAIL_ISLANDS_BY_PK.get(nb_pk, [])]
        for (ax_, az_, _a_o) in mine_:
            for (bx_, bz_, _b_o) in other_:
                dd_ = math.hypot(bx_ - ax_, bz_ - az_)
                if dd_ < 4.6 or dd_ > 21.0:
                    continue
                ux_h, uz_h = (bx_ - ax_) / dd_, (bz_ - az_) / dd_
                gap0, gap1 = 2.05, dd_ - 2.05
                # only links that actually cross the seam inside this block rect
                placed_hl = False
                for (f0, f1) in ((0.0, 1.0), (0.0, 0.58), (0.42, 1.0)):
                    g0 = gap0 + (gap1 - gap0) * f0
                    g1 = gap0 + (gap1 - gap0) * f1
                    if g1 - g0 < 1.9:
                        continue
                    p0_ = (ax_ + ux_h * g0, az_ + uz_h * g0)
                    p1_ = (bx_ - ux_h * (dd_ - g1), bz_ - uz_h * (dd_ - g1))
                    # clip link endpoints to this block's side of the seam
                    if pk == "n1b":
                        if p0_[0] > seam_x - 0.4:
                            continue
                        p1_ = (min(p1_[0], seam_x - 0.02), p1_[1])
                        if p1_[0] < x0b + 2.2:
                            continue
                    else:
                        if p0_[0] < seam_x + 0.4:
                            continue
                        p1_ = (max(p1_[0], seam_x + 0.02), p1_[1])
                        if p1_[0] > x1b - 2.2:
                            continue
                    if math.hypot(p1_[0] - p0_[0], p1_[1] - p0_[1]) < 1.9:
                        continue
                    mid_ = (0.5 * (p0_[0] + p1_[0]), 0.5 * (p0_[1] + p1_[1]))
                    if any(math.hypot(mid_[0] - qx, mid_[1] - qz) < 1.6 for (qx, qz) in hedge_segs_used):
                        continue
                    pts_t = [(p0_[0] + (p1_[0] - p0_[0]) * t_h, p0_[1] + (p1_[1] - p0_[1]) * t_h) for t_h in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
                    why_ = _link_why(pts_t, p0_, p1_)
                    if why_ == "":
                        add_hedge_lite(sc, p0_, p1_, height=0.72, width=0.52, seed=9200 + len(hedge_segs_used) * 11)
                        hedge_segs_used.append(mid_)
                        hedge_links += 1
                        placed_hl = True
                        if dbg_hl:
                            print(f"  [hedge {pk}] SEAM LINK d={dd_:.1f} mid={mid_[0]:.1f},{mid_[1]:.1f}")
                        break
    if pk in ("n1a", "n1b", "n2", "n3"):
        try:
            RETAIL_ISLANDS_BY_PK[pk] = [(px_, pz_) for (px_, pz_) in island_xy]
        except Exception:
            pass
    # Cycle 11: standalone curbed planter beds along n1b / n3 forecourt edges & street strips
    planter_beds = 0
    pb_bed_xy = []
    if pk in ("n1b", "n3"):
        rng_pb = random.Random(1170 + sum(ord(c) for c in pk) * 13)
        pb_target = {"n1b": 5, "n3": 6}.get(pk, 3)
        pb_tries_cands = []
        for entry in FORECOURTS.get(pk, []):
            if len(entry) == 7:
                label, fcx, fcz, hw, hd, mat, n_cars = entry
            else:
                fcx, fcz, hw, hd, mat, n_cars = entry
            if hw * hd < 90.0:
                continue
            for kk in range(10):
                a_ = math.tau * kk / 10.0 + rng_pb.uniform(-0.15, 0.15)
                sc_r = rng_pb.uniform(0.72, 0.95)
                pb_tries_cands.append((fcx + math.cos(a_) * hw * sc_r, fcz + math.sin(a_) * hd * sc_r, 70.0 + a_))
        rng_pb.shuffle(pb_tries_cands)
        for (bx_, bz_, byaw_) in pb_tries_cands:
            if planter_beds >= pb_target:
                break
            plen, pw, ph = 1.75, 0.62, 0.46
            # test 3 points along bed + shoulder clearance
            rad_b_ = math.radians(byaw_)
            cax, saz = math.cos(rad_b_), math.sin(rad_b_)
            ok_b = True
            for tt in (-0.85, 0.0, 0.85):
                qx = bx_ + cax * tt
                qz = bz_ + saz * tt
                if not (x0b + 2.4 <= qx <= x1b - 2.4 and z0b + 2.4 <= qz <= z1b - 2.4):
                    ok_b = False
                    break
                if tm_is_asphalt(sc.fsb, qx, qz) or tm_is_asphalt(sc.fsb, qx + 0.6, qz) or tm_is_asphalt(sc.fsb, qx - 0.6, qz) or tm_is_asphalt(sc.fsb, qx, qz + 0.6) or tm_is_asphalt(sc.fsb, qx, qz - 0.6):
                    ok_b = False
                    break
                if any(math.hypot(qx - cx_, qz - cz_) < 3.0 for cx_, cz_ in FORECOURT_CARS):
                    ok_b = False
                    break
                if polys and not _clear_of_polys(qx, qz, polys, margin=1.5):
                    ok_b = False
                    break
                if any(math.hypot(qx - ix_, qz - iz_) < (2.45 if pk == "n3" else 2.75) for ix_, iz_ in island_xy):
                    ok_b = False
                    break
            gs_b = [sample_ground_y(sc.fsb, bx_ + ox, bz_ + oz) for ox in (-0.8, 0.0, 0.8) for oz in (-0.4, 0.0, 0.4)]
            if not ok_b or (max(gs_b) - min(gs_b) > 0.40):
                continue
            gy_b = min(gs_b)
            # sandstone curb box + cap + soil + shrub cards + flower clumps
            _box_oriented(sc, bx_, bz_, byaw_, -plen * 0.5, plen * 0.5, -pw * 0.5, pw * 0.5,
                          gy_b - 0.16, gy_b + ph, "SandstoneBuffDE", skip_bottom=False)
            _box_oriented(sc, bx_, bz_, byaw_, -plen * 0.5 - 0.06, plen * 0.5 + 0.06, -pw * 0.5 - 0.06, pw * 0.5 + 0.06,
                          gy_b + ph, gy_b + ph + 0.055, "ConcreteLightDE", skip_bottom=True)
            _box_oriented(sc, bx_, bz_, byaw_, -plen * 0.5 + 0.10, plen * 0.5 - 0.10, -pw * 0.5 + 0.09, pw * 0.5 - 0.09,
                          gy_b + ph + 0.01, gy_b + ph + 0.035, "AllotmentSoilDE", skip_bottom=True)
            for q in range(3):
                uu_ = (q - 1) * 0.52
                lc_ = sc.to_local(bx_ + cax * uu_, gy_b + ph + 0.33, bz_ + saz * uu_)
                yaw_c = rng_pb.uniform(0.0, math.tau)
                tilt_ = rng_pb.uniform(-0.2, 0.2)
                cy_, sy_ = math.cos(yaw_c), math.sin(yaw_c)
                ct_, st_ = math.cos(tilt_), math.sin(tilt_)
                sc.add_foliage_card(lc_, (cy_ * ct_, sy_ * ct_, st_), (-sy_, cy_, 0.0), 0.46, 0.34, mat_name="BotanicalLeafMaskDE")
            add_world_cyl(sc, bx_, bz_, gy_b + ph + 0.02, gy_b + ph + 0.16, 0.17,
                          "FlowerLavenderDE" if pk == "n3" else "FlowerYellowDE", segs=6, cap_top=True)
            planter_beds += 1
            pb_bed_xy.append((bx_, bz_))
    # Cycle 11: low clipped hedge links between n1b/n3 planter beds (green chains along lot edges)
    if pk in ("n1b", "n3") and len(pb_bed_xy) >= 2:
        for i_b in range(len(pb_bed_xy)):
            for j_b in range(i_b + 1, len(pb_bed_xy)):
                ax_, az_ = pb_bed_xy[i_b]
                bx_, bz_ = pb_bed_xy[j_b]
                dd_ = math.hypot(bx_ - ax_, bz_ - az_)
                if dd_ < 2.4 or dd_ > 10.5:
                    continue
                ux_h, uz_h = (bx_ - ax_) / dd_, (bz_ - az_) / dd_
                p0_ = (ax_ + ux_h * 1.05, az_ + uz_h * 1.05)
                p1_ = (bx_ - ux_h * 1.05, bz_ - uz_h * 1.05)
                if math.hypot(p1_[0] - p0_[0], p1_[1] - p0_[1]) < 1.8:
                    continue
                mid_ = (0.5 * (p0_[0] + p1_[0]), 0.5 * (p0_[1] + p1_[1]))
                if any(math.hypot(mid_[0] - qx, mid_[1] - qz) < 1.5 for (qx, qz) in hedge_segs_used):
                    continue
                pts_t = [(p0_[0] + (p1_[0] - p0_[0]) * t_h, p0_[1] + (p1_[1] - p0_[1]) * t_h) for t_h in (0.0, 0.25, 0.5, 0.75, 1.0)]
                why_ = _link_why(pts_t, p0_, p1_)
                if why_ == "":
                    add_hedge_lite(sc, p0_, p1_, height=0.70, width=0.50, seed=9300 + i_b * 13 + j_b * 7)
                    hedge_segs_used.append(mid_)
                    hedge_links += 1
                    if dbg_hl:
                        print(f"  [hedge {pk}] BED LINK d={dd_:.1f}")
    try:
        sc._ks_islands = placed
        sc._ks_hedge_links = hedge_links
        sc._ks_planter_beds = planter_beds
    except Exception:
        pass
    return placed



def add_residential_planters(sc, key, rect, footprints, polys=None):
    """Cycle 11: raised sandstone shrub planters along residential street-front aprons
    (n4a/n4b/s4a/s4b) with clipped leaf cards and flowering clumps."""
    pk = pkey(key)
    if pk not in ("n4a", "n4b", "s4a", "s4b"):
        return 0
    x0b, x1b, z0b, z1b = rect
    planter_beds = 0
    # residential raised sandstone shrub planters on the broad street-front aprons
    rng_sb = random.Random(1310 + sum(ord(c) for c in pk) * 17)
    tried_sb = 0
    sb_target = 3 if pk in ("s4a", "s4b") else 2
    while planter_beds < sb_target and tried_sb < 60:
        tried_sb += 1
        bx_ = rng_sb.uniform(x0b + 4.0, x1b - 4.0)
        bz_ = rng_sb.uniform(z0b + 4.0, z1b - 4.0)
        byaw_ = rng_sb.choice((0.0, 90.0)) + rng_sb.uniform(-12.0, 12.0)
        cax, saz = math.cos(math.radians(byaw_)), math.sin(math.radians(byaw_))
        ok_b = True
        for tt in (-0.85, 0.0, 0.85):
            qx = bx_ + cax * tt
            qz = bz_ + saz * tt
            if tm_is_asphalt(sc.fsb, qx, qz) or tm_is_asphalt(sc.fsb, qx + 0.55, qz) or tm_is_asphalt(sc.fsb, qx - 0.55, qz) or tm_is_asphalt(sc.fsb, qx, qz + 0.55) or tm_is_asphalt(sc.fsb, qx, qz - 0.55):
                ok_b = False
                break
            if not is_clear_of_asphalt(sc, qx, qz, pad=0.95):
                ok_b = False
                break
            if polys and not _clear_of_polys(qx, qz, polys, margin=1.2):
                ok_b = False
                break
            if not polys and not is_clear_of_boxes(qx, qz, footprints, margin=1.5):
                ok_b = False
                break
            if any(math.hypot(qx - ix_, qz - iz_) < 2.6
                   for v_is in RETAIL_ISLANDS_BY_PK.values() for (ix_, iz_) in v_is):
                ok_b = False
                break
            if any(math.hypot(qx - cx_, qz - cz_) < 3.1 for cx_, cz_ in FORECOURT_CARS):
                ok_b = False
                break
        if not ok_b:
            continue
        gs_b = [sample_ground_y(sc.fsb, bx_ + ox, bz_ + oz) for ox in (-0.8, 0.0, 0.8) for oz in (-0.4, 0.0, 0.4)]
        if max(gs_b) - min(gs_b) > 0.45:
            continue
        gy_b = min(gs_b)
        plen, pw, ph = 1.60, 0.58, 0.44
        _box_oriented(sc, bx_, bz_, byaw_, -plen * 0.5, plen * 0.5, -pw * 0.5, pw * 0.5,
                      gy_b - 0.16, gy_b + ph, "SandstoneBuffDE", skip_bottom=False)
        _box_oriented(sc, bx_, bz_, byaw_, -plen * 0.5 - 0.06, plen * 0.5 + 0.06, -pw * 0.5 - 0.06, pw * 0.5 + 0.06,
                      gy_b + ph, gy_b + ph + 0.055, "ConcreteLightDE", skip_bottom=True)
        _box_oriented(sc, bx_, bz_, byaw_, -plen * 0.5 + 0.10, plen * 0.5 - 0.10, -pw * 0.5 + 0.09, pw * 0.5 - 0.09,
                      gy_b + ph + 0.01, gy_b + ph + 0.035, "AllotmentSoilDE", skip_bottom=True)
        for q in range(2):
            uu_ = (q - 0.5) * 0.62
            lc_ = sc.to_local(bx_ + cax * uu_, gy_b + ph + 0.33, bz_ + saz * uu_)
            yaw_c = rng_sb.uniform(0.0, math.tau)
            cy_, sy_ = math.cos(yaw_c), math.sin(yaw_c)
            sc.add_foliage_card(lc_, (cy_, sy_, 0.15), (-sy_, cy_, 0.0), 0.44, 0.34, mat_name="BotanicalLeafMaskDE")
        add_world_cyl(sc, bx_, bz_, gy_b + ph + 0.02, gy_b + ph + 0.15, 0.16,
                      "FlowerLavenderDE" if pk in ("s4a", "n4a") else "FlowerYellowDE", segs=6, cap_top=True)
        planter_beds += 1
    return planter_beds


def _gauss_smooth_y(fsb, pts, sigma=4.0, curb_h=0.12):
    """Safe Gaussian road-edge profiling (no curvature-clamp divergence): median-of-3,
    arc-length Gaussian sigma=4.0, final light Gaussian; returns (y_road, y_top) arrays."""
    import numpy as np
    from mapkit.terrain_math import sample_asphalt_y
    arr = np.asarray(pts, dtype=np.float64)
    n = len(arr)
    raw = np.array([sample_asphalt_y(fsb, float(px), float(pz)) for px, pz in arr], dtype=np.float64)
    if n >= 5:
        ym = raw.copy()
        for i in range(1, n - 1):
            ym[i] = float(np.median(raw[i - 1:i + 2]))
        raw = ym
    seg = np.hypot(np.diff(arr[:, 0]), np.diff(arr[:, 1]))
    s_in = np.concatenate([[0.0], np.cumsum(seg)])
    span = float(s_in[-1])
    if span < 1e-3:
        return raw, raw + curb_h
    ds = max(0.35, min(1.0, span / 160.0))
    n_u = max(3, int(math.ceil(span / ds)) + 1)
    su = np.linspace(0.0, span, n_u)
    yu = np.interp(su, s_in, raw)
    for sig in (sigma, max(1.2, sigma * 0.45)):
        inv = 0.5 / (sig * sig)
        out = np.empty_like(yu)
        for i in range(n_u):
            dd = su - su[i]
            keep = np.abs(dd) <= 4.0 * sig
            w = np.exp(-(dd[keep] * dd[keep]) * inv)
            out[i] = float(np.dot(w, yu[keep]) / max(float(w.sum()), 1e-12))
        yu = out
    yr = np.interp(s_in, su, yu)
    return yr, yr + float(curb_h)


def _curb_bin_sim(pts, y):
    """Exact simulation of the audit 1 m-bin curb smoothness metric."""
    import numpy as np
    xz = np.asarray(pts, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    if len(xz) < 4:
        return 99.0, 99.0
    xzc = xz - xz.mean(axis=0)
    cov = xzc.T @ xzc
    ev, evec = np.linalg.eigh(cov)
    axis = evec[:, -1]
    perp = np.array([-axis[1], axis[0]])
    u = xzc @ axis
    span_u = float(u.max() - u.min())
    if span_u < 3.0:
        return 99.0, 99.0
    nb = int(math.ceil(span_u / 1.0)) + 1
    u0 = float(u.min())
    bins = {}
    for k in range(len(u)):
        b = int(math.floor((u[k] - u0) / 1.0))
        bins.setdefault(b, []).append((float(u[k]), float(y[k])))
    by = [float(np.median([q[1] for q in bins[b]])) for b in sorted(bins)]
    if len(by) < 2:
        return 99.0, 99.0
    wstep = max(abs(by[k + 1] - by[k]) for k in range(len(by) - 1))
    wcurv = 0.0
    for k in range(1, len(by) - 1):
        d2y = 2.0 * abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) / 2.0
        if d2y > wcurv:
            wcurv = d2y
    return float(wstep), float(wcurv)


def add_sidewalks_block(sc, gt, rect, max_sw=5, min_len=14.0, dense_step=0.5):
    """Cycle 3 slope-tolerant residential street-edge sidewalks: smoothed granite curb
    ribbon (BordsteinGranitDE, sigma=4.0 profile validated against the 1 m-bin audit
    metric) + terrain-draped paver aprons with buried retaining skirts, strictly off
    GM_ASPHALT and inside the block rect. Works on 2.5-3.5% Warteberg hills."""
    import numpy as np
    x0, x1, z0, z1 = rect
    pad_r = 3.2
    added = 0
    used = []
    # collect candidate (edge_idx, side, points, normals) pairs, sorted by best smoothness
    candidates = []
    for ri, r in enumerate(gt["fsb"].get("road_edges", [])):
        if r.get("road_class") not in ("primary", "secondary", "tertiary", "residential", "unclassified", "living_street"):
            continue
        if float(r.get("length_m") or 0.0) < 20.0:
            continue
        pts = r.get("pts") or []
        if len(pts) < 2:
            continue
        xs = [p[0] for p in pts]
        zs = [p[2] for p in pts]
        if max(xs) < x0 - 5 or min(xs) > x1 + 5 or max(zs) < z0 - 5 or min(zs) > z1 + 5:
            continue
        # clip into contiguous runs inside rect (stations every 1.8 m)
        runs = []
        cur = []
        for i in range(len(pts) - 1):
            a, b_ = pts[i], pts[i + 1]
            seg = math.hypot(b_[0] - a[0], b_[2] - a[2])
            if seg < 1e-3:
                continue
            n = max(1, int(math.ceil(seg / 1.8)))
            for k in range(n + (1 if i == len(pts) - 2 else 0)):
                t = k / float(n)
                x = a[0] + (b_[0] - a[0]) * t
                z = a[2] + (b_[2] - a[2]) * t
                if x0 + pad_r <= x <= x1 - pad_r and z0 + pad_r <= z <= z1 - pad_r:
                    cur.append((x, z))
                else:
                    if len(cur) >= 9:
                        runs.append(cur)
                    cur = []
        if len(cur) >= 9:
            runs.append(cur)
        for run in runs:
            n = len(run)
            for side in (1.0, -1.0):
                curb = []
                norms = []
                ok = True
                for i in range(n):
                    i0 = max(0, i - 1)
                    i1 = min(n - 1, i + 1)
                    tx = run[i1][0] - run[i0][0]
                    tz = run[i1][1] - run[i0][1]
                    L = math.hypot(tx, tz) or 1.0
                    nx, nz = -tz / L * side, tx / L * side
                    prev_a = tm_is_asphalt(sc.fsb, run[i][0], run[i][1])
                    d_edge = None
                    for k in range(1, 100):
                        dd = k * 0.10
                        a_ = tm_is_asphalt(sc.fsb, run[i][0] + nx * dd, run[i][1] + nz * dd)
                        if prev_a and not a_:
                            d_edge = dd
                            break
                        prev_a = a_
                    if d_edge is None or d_edge < 1.5 or d_edge > 8.5:
                        break
                    c_off = d_edge + 0.14
                    clear = True
                    for dd in (c_off + 0.08, c_off + 0.25, c_off + 0.55, c_off + 1.0, c_off + 1.5, c_off + 1.88):
                        if tm_is_asphalt(sc.fsb, run[i][0] + nx * dd, run[i][1] + nz * dd):
                            clear = False
                            break
                    if not clear:
                        break
                    cx_ = run[i][0] + nx * c_off
                    cz_ = run[i][1] + nz * c_off
                    ox_ = run[i][0] + nx * (c_off + 1.88)
                    oz_ = run[i][1] + nz * (c_off + 1.88)
                    if not (x0 + 1.0 <= cx_ <= x1 - 1.0 and z0 + 1.0 <= cz_ <= z1 - 1.0):
                        break
                    if not (x0 + 0.8 <= ox_ <= x1 - 0.8 and z0 + 0.8 <= oz_ <= z1 - 0.8):
                        break
                    curb.append((cx_, cz_))
                    norms.append((nx, nz))
                if len(curb) < 8:
                    continue
                # choose a 16-station (~28 m) middle chunk (19-20 for long runs)
                if len(curb) >= 18:
                    mid = len(curb) // 2
                    st0 = max(0, min(len(curb) - 16, mid - 8))
                    ch = curb[st0:st0 + 16]
                    chn = norms[st0:st0 + 16]
                else:
                    ch = curb
                    chn = norms
                if len(ch) < 8:
                    continue
                # densify at 0.5 m and keep per-dense normal by nearest station
                dense = []
                dnorms = []
                for j in range(len(ch) - 1):
                    ax_, az_ = ch[j]
                    bx_, bz_ = ch[j + 1]
                    ss = math.hypot(bx_ - ax_, bz_ - az_)
                    nn = max(1, int(math.ceil(ss / dense_step)))
                    for kk in range(nn):
                        tt = kk / float(nn)
                        dense.append((ax_ + (bx_ - ax_) * tt, az_ + (bz_ - az_) * tt))
                        n0 = chn[j]
                        n1 = chn[j + 1]
                        nxm = n0[0] * (1.0 - tt) + n1[0] * tt
                        nzm = n0[1] * (1.0 - tt) + n1[1] * tt
                        lm = math.hypot(nxm, nzm) or 1.0
                        dnorms.append((nxm / lm, nzm / lm))
                dense.append(ch[-1])
                dnorms.append(chn[-1])
                if len(dense) < 12:
                    continue
                yr, yt = _gauss_smooth_y(sc.fsb, dense, sigma=4.0, curb_h=0.12)
                # exact bin simulation on dense (0.5 m) stations
                wstep, wcurv = _curb_bin_sim(dense, yt)
                if wstep > 0.037 or wcurv > 0.070:
                    # try stronger smoothing once
                    yr, yt = _gauss_smooth_y(sc.fsb, dense, sigma=5.5, curb_h=0.12)
                    wstep, wcurv = _curb_bin_sim(dense, yt)
                if wstep > 0.038 or wcurv > 0.074:
                    yr, yt = _gauss_smooth_y(sc.fsb, dense, sigma=7.5, curb_h=0.12)
                    wstep, wcurv = _curb_bin_sim(dense, yt)
                if wstep > 0.038 or wcurv > 0.074:
                    continue
                # terrain check: ensure curb top is not deeply buried and apron not crazy steep
                bad = False
                max_bank = 0.0
                for i, (cx_, cz_) in enumerate(dense):
                    nx, nz = dnorms[i]
                    g_band = max(sample_ground_y(sc.fsb, cx_ + nx * dd, cz_ + nz * dd) for dd in (0.0, 0.4, 0.9, 1.4, 1.85))
                    if g_band - yt[i] > 0.85:
                        bad = True
                        break
                    max_bank = max(max_bank, g_band - yt[i])
                if bad:
                    continue
                midp = dense[len(dense) // 2]
                if any(math.hypot(midp[0] - ux_, midp[1] - uz_) < 11.0 for ux_, uz_ in used):
                    continue
                # Cycle 5: shared-vertex station ribbons (top strip, riser, outer skirt, apron)
                nd = len(dense)
                rows_top, rows_riser, rows_skirt, apron_cols = [], [], [], []
                for i in range(nd):
                    ax_, az_ = dense[i]
                    n0 = dnorms[i]
                    ya0 = float(yt[i]); yr0 = float(yr[i])
                    su = i * 0.5
                    rows_top.append([
                        (ax_, ya0, az_, su, 0.0),
                        (ax_ + n0[0] * 0.16, ya0, az_ + n0[1] * 0.16, su, 0.16),
                    ])
                    rows_riser.append([
                        (ax_, ya0 - 0.03, az_, su, 0.0),
                        (ax_, yr0 - 0.28, az_, su, 0.3),
                    ])
                    rows_skirt.append([
                        (ax_ + n0[0] * 0.16, ya0 - 0.02, az_ + n0[1] * 0.16, su, 0.2),
                        (ax_ + n0[0] * 0.16, yr0 - 0.28, az_ + n0[1] * 0.16, su, 0.0),
                    ])
                    apron_cols.append([(ax_ + n0[0] * 0.16, az_ + n0[1] * 0.16),
                                       (ax_ + n0[0] * 1.86, az_ + n0[1] * 1.86)])
                _emit_strip_shared(sc, rows_top, "BordsteinGranitDE", want_n=(0.0, 1.0, 0.0), smooth=True)
                _emit_strip_shared(sc, rows_riser, "BordsteinGranitDE",
                                   want_n=[(-dnorms[i][0], 0.0, -dnorms[i][1]) for i in range(nd)], smooth=False)
                _emit_strip_shared(sc, rows_skirt, "BordsteinGranitDE",
                                   want_n=[(d_[0], 0.0, d_[1]) for d_ in dnorms], smooth=False)
                keep_ap = []
                for i in range(nd - 1):
                    w0 = apron_cols[i][0]; w1 = apron_cols[i + 1][0]
                    w2 = apron_cols[i + 1][1]; w3 = apron_cols[i][1]
                    ctr = (0.5 * (w0[0] + w2[0]), 0.5 * (w0[1] + w2[1]))
                    test = [w0, w1, w2, w3, ctr,
                            (0.5 * (w0[0] + w1[0]), 0.5 * (w0[1] + w1[1])),
                            (0.5 * (w2[0] + w3[0]), 0.5 * (w2[1] + w3[1]))]
                    keep_ap.append(all(not tm_is_asphalt(sc.fsb, qx, qz) for qx, qz in test))
                _drape_ribbon_shared(sc, apron_cols, keep_ap, "concrete_block_de", y_lift=0.046, uv_s=2.4, skirt_depth=0.34)
                added += 1
                used.append(midp)
                if added >= max_sw:
                    return added
    return added


def add_curbs_block(sc, gt, rect, max_curbs=3):
    x0, x1, z0, z1 = rect
    offsets = {"primary": 5.0, "secondary": 4.5, "tertiary": 4.4, "residential": 3.7, "unclassified": 3.9, "service": 3.2}
    added = 0
    tried = 0
    for r in gt["fsb"].get("road_edges", []):
        cls = r.get("road_class")
        if cls not in offsets:
            continue
        if float(r.get("length_m") or 0.0) < 28.0:
            continue
        pts = r.get("pts") or []
        if len(pts) < 2:
            continue
        # check overlap with block
        xs = [p[0] for p in pts]
        zs = [p[2] for p in pts]
        if max(xs) < x0 or min(xs) > x1 or max(zs) < z0 or min(zs) > z1:
            continue
        off = offsets[cls]
        # sample polyline at 2 m
        poly2 = []
        for i in range(len(pts) - 1):
            ax_, az_ = pts[i][0], pts[i][2]
            bx_, bz_ = pts[i + 1][0], pts[i + 1][2]
            seg = math.hypot(bx_ - ax_, bz_ - az_)
            if seg < 1e-3:
                continue
            ns = max(1, int(math.ceil(seg / 2.0)))
            for k in range(ns):
                t = k / float(ns)
                poly2.append((ax_ + (bx_ - ax_) * t, az_ + (bz_ - az_) * t))
        poly2.append((pts[-1][0], pts[-1][2]))
        for side in (1.0, -1.0):
            run = []
            for i in range(len(poly2)):
                ia = max(0, i - 1)
                ib = min(len(poly2) - 1, i + 1)
                dx, dz = poly2[ib][0] - poly2[ia][0], poly2[ib][1] - poly2[ia][1]
                L = math.hypot(dx, dz) or 1.0
                nx, nz = -dz / L * side, dx / L * side
                px, pz = poly2[i][0] + nx * off, poly2[i][1] + nz * off
                inside = (x0 + 3.5 <= px <= x1 - 3.5 and z0 + 3.5 <= pz <= z1 - 3.5)
                if inside:
                    run.append((px, pz))
                else:
                    if len(run) >= 10:
                        tried += 1
                        if tried > 90:
                            return added
                        for si in range(0, len(run) - 9, 11):
                            seg_pts = run[si:si + 11]
                            if add_safe_curb(sc, seg_pts):
                                added += 1
                                break
                        if added >= max_curbs:
                            return added
                    run = []
            if len(run) >= 10:
                tried += 1
                if tried > 90:
                    return added
                for si in range(0, len(run) - 9, 11):
                    seg_pts = run[si:si + 11]
                    if add_safe_curb(sc, seg_pts):
                        added += 1
                        break
                if added >= max_curbs:
                    return added
    return added


def add_lamps_block(sc, gt, rect, footprints, max_lamps=10):
    x0, x1, z0, z1 = rect
    offsets = {"primary": 5.4, "secondary": 4.9, "tertiary": 4.8, "residential": 4.1, "unclassified": 4.3}
    rows = 0
    placed = 0
    for r in gt["fsb"].get("road_edges", []):
        cls = r.get("road_class")
        if cls not in offsets or float(r.get("length_m") or 0.0) < 60.0:
            continue
        pts = r.get("pts") or []
        if len(pts) < 2:
            continue
        xs = [p[0] for p in pts]
        zs = [p[2] for p in pts]
        if max(xs) < x0 or min(xs) > x1 or max(zs) < z0 or min(zs) > z1:
            continue
        off = offsets[cls]
        # collect ~5 stations inside block along one side
        stations = []
        acc = 0.0
        next_s = 18.0
        for i in range(len(pts) - 1):
            ax_, az_ = pts[i][0], pts[i][2]
            bx_, bz_ = pts[i + 1][0], pts[i + 1][2]
            seg = math.hypot(bx_ - ax_, bz_ - az_)
            if seg < 1e-3:
                continue
            dx, dz = (bx_ - ax_) / seg, (bz_ - az_) / seg
            while acc + seg >= next_s:
                t = (next_s - acc) / seg
                px = ax_ + (bx_ - ax_) * t
                pz = az_ + (bz_ - az_) * t
                # side +1 normal
                nx, nz = -dz * off, dx * off
                qx, qz = px + nx, pz + nz
                if x0 + 3 <= qx <= x1 - 3 and z0 + 3 <= qz <= z1 - 3:
                    stations.append((qx, qz))
                next_s += 30.0
            acc += seg
        if len(stations) < 3:
            continue
        # limit stations to 5
        stations = stations[:5]
        sp = []
        for (qx, qz) in stations:
            s = safe_spot(sc, qx, qz, footprints, pad=1.1, bld_margin=0.8, max_r=3.5)
            if s is not None:
                sp.append(s)
        if len(sp) >= 3:
            n = add_lamp_row_custom(sc, sp, spacing=29.0, height=8.1)
            placed += n
            rows += 1
            if rows >= 2 or placed >= max_lamps:
                break
    return placed


def add_bus_shelter(sc, gt, pos, footprints, idx=0, name=None):
    sp = safe_spot(sc, pos[0], pos[1], footprints, pad=2.6, bld_margin=3.0, max_r=7.0)
    if sp is None:
        return False
    dist, ux, uz = nearest_road(sc, gt, sp[0], sp[1], max_d=40.0)
    yaw = math.atan2(-uz, ux) if dist < 30.0 else 0.0
    try:
        scene_info = sc.add_bus_shelter(sp, yaw=yaw, bays=2, style="de_glass_dark")
    except Exception as exc:
        print("  shelter warn:", exc)
        return False
    # green KVG/NVV roof fascia band + (H) name panel
    try:
        rad = yaw
        info = scene_info
        g_y = float(info["anchor_y"]) + 2.70
        L = float(info["length"])
        add_oriented_bar(sc, sp[0], g_y + 0.05, sp[1], rad, L * 0.96, 0.10, 0.34, "CatenaryMastGreenDE")
        if name:
            skey = sc.mat_bank.make_shop_sign_tex(name, bg_rgb=(0, 96, 52), fg_rgb=(248, 246, 238))
            sx = sp[0] + math.cos(rad) * (L * 0.5 - 0.85) + math.sin(rad) * 0.20
            sz = sp[1] - math.sin(rad) * (L * 0.5 - 0.85) + math.cos(rad) * 0.20
            # small panel merged onto the roof band via sign face
            w, h = 1.35, 0.36
            tx, tz = math.cos(rad), -math.sin(rad)
            nx_, nz_ = math.sin(rad), math.cos(rad)
            hw, hh = w * 0.5, h * 0.5

            def pt(su, sv):
                return (sx + tx * su + nx_ * 0.24, g_y + 0.05 + sv, sz + tz * su + nz_ * 0.24)
            pts = [pt(-hw, -hh), pt(hw, -hh), pt(hw, hh), pt(-hw, hh)]
            _emit_quad(sc, pts, skey, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(nx_, 0.0, nz_))
    except Exception as exc:
        print("  shelter fascia warn:", exc)
    return True


def add_prop_at(sc, fn, wx, wz, footprints, pad=1.4, bld_margin=2.2, embed=0.06, max_r=5.0, **kw):
    sp = safe_spot(sc, wx, wz, footprints, pad=pad, bld_margin=bld_margin, max_r=max_r)
    if sp is None:
        return False
    gy = ground_min(sc, sp[0], sp[1], r=0.45)
    try:
        kw.setdefault("base_y", gy - embed)
        fn(sc, sp, **kw)
        return True
    except Exception as exc:
        print("  prop warn:", exc)
        return False


def _reg_lean_prop(scene, wx, wz, base_y, kind, length, width, height, yaw_deg, add_collider=True):
    """Register prop anchor + collision box for the Cycle 6 lean street props."""
    try:
        scene.prop_anchors.append({
            "kind": str(kind), "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
            "bottom_y": round(base_y, 3), "embed_m": 0.0, "local_base_z": 0.0,
        })
    except Exception:
        pass
    if add_collider and hasattr(scene, "register_collision_box"):
        box_id = f"{getattr(scene, 'name', 'ks076')}_{kind}_{len(getattr(scene, 'collision_boxes', [])) + 1:02d}"
        try:
            scene.register_collision_box(box_id, kind, wx, wz, float(length), float(width),
                                         float(yaw_deg), float(base_y), float(height))
        except Exception:
            pass


def _scene_sign(scene, attr, text, bg, fg):
    """Cache one shop-sign texture key per scene attribute so multiple props reuse the image."""
    key = getattr(scene, attr, None)
    if key is None:
        key = _veh_sign(scene, text, bg, fg) or ""
        try:
            setattr(scene, attr, key)
        except Exception:
            pass
    return key or None


def _double_plate(scene, wx, wz, yaw_deg, lx, lz, y0, y1, w, key, out=0.0):
    """Double-sided sign plate at local (lx, lz) facing +/- local z."""
    if not key:
        return
    _panel(scene, wx, wz, yaw_deg, lx, lz, y0, y1, w, key, facing=1.0, out=out + 0.012)
    _panel(scene, wx, wz, yaw_deg, lx, lz, y0, y1, w, key, facing=-1.0, out=out + 0.012)


def add_lean_stop_pylon(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, with_timetable=True, with_bin=True,
                        add_collider=True, name=None, route_text="52 54 62", **kw):
    """Cycle 6 lean NVV Haltestelle pylon (~120 verts vs 894): galvanized pole, concrete foot,
    green 'H <routes>' header plate, double-sided timetable frame + 'FAHRPLAN' sheet, mini bin."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    gy = (ground_min(scene, wx, wz, r=0.45) - 0.05) if base_y is None else float(base_y)
    rad = math.radians(float(yaw))
    ca, sa = math.cos(rad), math.sin(rad)
    nx_, nz_ = -sa, ca
    add_world_cyl(scene, wx, wz, gy - 0.02, gy + 0.11, 0.13, "concrete_conc", segs=6, cap_top=True)
    add_world_cyl(scene, wx, wz, gy + 0.11, gy + 3.22, 0.042, "GalvSteelDE", segs=6, cap_top=True)
    # Cycle 7: authentic circular StVO Haltestelle "H" disc (shared-vertex 12-gon fan from the
    # StVO atlas H cell, green disc with white H + yellow rim) + small route-number sub-plate below
    hkey = _scene_sign(scene, "_ks_hkey_" + route_text.replace(" ", "_"), route_text, (0, 102, 58), (248, 246, 238))
    u0h, v0h, u1h, v1h = STVO_ATLAS_UV["H"]
    cu_h, cv_h = 0.5 * (u0h + u1h), 0.5 * (v0h + v1h)
    ur_h, vr_h = 0.5 * (u1h - u0h) * 0.96, 0.5 * (v1h - v0h) * 0.96
    r_disc = 0.285
    yc_h = gy + 3.02
    nseg_h = 12
    for sg in (1.0, -1.0):
        nxo_, nzo_ = nx_ * sg, nz_ * sg
        cw_x, cw_z = wx + nxo_ * 0.032, wz + nzo_ * 0.032
        cl = scene.to_local(cw_x, yc_h, cw_z)
        c_idx = scene.mesh.add_vert(*cl)
        rim_f, rim_b = [], []
        for k in range(nseg_h):
            ang = math.tau * k / float(nseg_h)
            ca_k, sa_k = math.cos(ang), math.sin(ang)
            pxw = cw_x + ca_k * r_disc * ca
            pzw = cw_z + ca_k * r_disc * sa
            pyw = yc_h + sa_k * r_disc
            rim_f.append((pxw, pyw, pzw, cu_h + ca_k * ur_h, cv_h + sa_k * vr_h))
        r_fi = [scene.mesh.add_vert(*scene.to_local(pxw, pyw, pzw)) for (pxw, pyw, pzw, _u, _v) in rim_f]
        for k in range(nseg_h):
            kn = (k + 1) % nseg_h
            a = rim_f[k]; b_ = rim_f[kn]
            # winding check against outward normal (world -> local: y and z swap/sign)
            la = scene.to_local(a[0], a[1], a[2]); lb = scene.to_local(b_[0], b_[1], b_[2])
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (cl[0] - la[0], cl[1] - la[1], cl[2] - la[2])
            fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            on_l = (nxo_, -nzo_, 0.0)
            if fn[0] * on_l[0] + fn[1] * on_l[1] + fn[2] * on_l[2] >= 0.0:
                scene.mesh.add_face((c_idx, r_fi[k], r_fi[kn]), "StvoSignsAtlasDE",
                                    uvs=[(cu_h, cv_h), (a[3], a[4]), (b_[3], b_[4])], smooth=False)
            else:
                scene.mesh.add_face((c_idx, r_fi[kn], r_fi[k]), "StvoSignsAtlasDE",
                                    uvs=[(cu_h, cv_h), (b_[3], b_[4]), (a[3], a[4])], smooth=False)
        # dark rim backing disc (slightly smaller, behind) so the disc edge reads thick
        bx_c, bz_c = wx + nxo_ * 0.018, wz + nzo_ * 0.018
        bc_l = scene.to_local(bx_c, yc_h, bz_c)
        bc_i = scene.mesh.add_vert(*bc_l)
        r_b = []
        for k in range(nseg_h):
            ang = math.tau * k / float(nseg_h)
            pxw = bx_c + math.cos(ang) * r_disc * 1.03 * ca
            pzw = bz_c + math.cos(ang) * r_disc * 1.03 * sa
            pyw = yc_h + math.sin(ang) * r_disc * 1.03
            r_b.append((pxw, pyw, pzw))
        r_bi = [scene.mesh.add_vert(*scene.to_local(pxw, pyw, pzw)) for (pxw, pyw, pzw) in r_b]
        for k in range(nseg_h):
            kn = (k + 1) % nseg_h
            a = r_b[k]; b_ = r_b[kn]
            la = scene.to_local(a[0], a[1], a[2]); lb = scene.to_local(b_[0], b_[1], b_[2])
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (bc_l[0] - la[0], bc_l[1] - la[1], bc_l[2] - la[2])
            fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            on_l = (nxo_, -nzo_, 0.0)
            if fn[0] * on_l[0] + fn[1] * on_l[1] + fn[2] * on_l[2] >= 0.0:
                scene.mesh.add_face((bc_i, r_bi[kn], r_bi[k]), "SignBackDE", uvs=[(0.5, 0.5), (1, 0), (0, 0)], smooth=False)
            else:
                scene.mesh.add_face((bc_i, r_bi[k], r_bi[kn]), "SignBackDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)
        # slim route-number plate hanging below the disc
        if hkey:
            pts = [(wx + nxo_ * 0.036 - ca * 0.24, gy + 2.56, wz + nzo_ * 0.036 - sa * 0.24),
                   (wx + nxo_ * 0.036 + ca * 0.24, gy + 2.56, wz + nzo_ * 0.036 + sa * 0.24),
                   (wx + nxo_ * 0.036 + ca * 0.24, gy + 2.70, wz + nzo_ * 0.036 + sa * 0.24),
                   (wx + nxo_ * 0.036 - ca * 0.24, gy + 2.70, wz + nzo_ * 0.036 - sa * 0.24)]
            _emit_quad(scene, pts, hkey, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out_n=(nxo_, 0.0, nzo_))
            _box_oriented(scene, wx, wz, yaw, -0.265, 0.265, -0.030, 0.030, gy + 2.545, gy + 2.715, "NVV_GreenDE" if False else "plinth_dark_de", skip_bottom=False)
    if with_timetable:
        _box_oriented(scene, wx, wz, yaw, -0.31, 0.31, 0.020, 0.085, gy + 1.02, gy + 1.94, "plinth_dark_de", skip_bottom=False)
        tkey = _scene_sign(scene, "_ks_tkey", "FAHRPLAN", (244, 242, 236), (24, 34, 52))
        if tkey:
            _panel(scene, wx, wz, yaw, 0.0, 0.085, gy + 1.08, gy + 1.88, 0.54, tkey, facing=1.0, out=0.012)
            _panel(scene, wx, wz, yaw, 0.0, 0.020, gy + 1.08, gy + 1.88, 0.54, tkey, facing=-1.0, out=0.012)
    if with_bin:
        bx_ = wx + nx_ * 0.19
        bz_ = wz + nz_ * 0.19
        add_world_cyl(scene, bx_, bz_, gy + 0.52, gy + 0.86, 0.115, "plinth_dark_de", segs=6, cap_top=False)
        add_world_cyl(scene, bx_, bz_, gy + 0.86, gy + 0.91, 0.132, "SignalAmberDE", segs=6, cap_top=True)
    _reg_lean_prop(scene, wx, wz, gy, "nvv_stop_pylon", 0.62, 0.44, 3.45, yaw, add_collider=add_collider)
    return True


def add_lean_post_box(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, add_collider=True, name=None, **kw):
    """Cycle 6 lean Deutsche Post pedestal mailbox (~100 verts vs 810): yellow cabinet + hood + slot + plates."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    gy = (ground_min(scene, wx, wz, r=0.40) - 0.05) if base_y is None else float(base_y)
    _box_oriented(scene, wx, wz, yaw, -0.14, 0.14, -0.11, 0.11, gy - 0.05, gy + 0.50, "BenchSteelDE", skip_bottom=False)
    _box_oriented(scene, wx, wz, yaw, -0.29, 0.29, -0.23, 0.23, gy + 0.44, gy + 1.04, "PostYellowDE")
    _box_oriented(scene, wx, wz, yaw, -0.32, 0.32, -0.26, 0.26, gy + 1.04, gy + 1.16, "PostYellowDE", skip_bottom=False)
    for face in (1.0, -1.0):
        _panel(scene, wx, wz, yaw, 0.0, face * 0.23, gy + 0.84, gy + 0.89, 0.42, "NVV_DarkTrimDE", facing=face, out=0.008)
        pkey = _scene_sign(scene, "_ks_postkey", "DEUTSCHE POST", (252, 200, 18), (26, 24, 20))
        if pkey:
            _panel(scene, wx, wz, yaw, 0.0, face * 0.23, gy + 0.62, gy + 0.80, 0.46, pkey, facing=face, out=0.008)
    _reg_lean_prop(scene, wx, wz, gy, "deutsche_post_box", 0.66, 0.56, 1.50, yaw, add_collider=add_collider)
    return True


def add_lean_bollard(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, style="drop_post", height=0.95,
                     add_collider=True, name=None, **kw):
    """Cycle 6 lean white/red Absperrpfosten (~65 verts vs 456): dark base collar, white tapered post,
    two red reflective bands, domed white cap."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    gy = (ground_min(scene, wx, wz, r=0.30) - 0.04) if base_y is None else float(base_y)
    H = float(height)
    add_world_cyl(scene, wx, wz, gy, gy + 0.10, 0.092, "plinth_dark_de", segs=6, cap_top=True)
    add_world_cyl(scene, wx, wz, gy + 0.10, gy + H - 0.07, 0.056, "DormerTrimDE", segs=6, cap_top=False)
    add_world_cyl(scene, wx, wz, gy + 0.48, gy + 0.60, 0.064, "SignalRedDE", segs=6, cap_top=False)
    add_world_cyl(scene, wx, wz, gy + 0.70, gy + 0.82, 0.064, "SignalRedDE", segs=6, cap_top=False)
    add_world_cyl(scene, wx, wz, gy + H - 0.09, gy + H, 0.045, "DormerTrimDE", segs=6, cap_top=True)
    _reg_lean_prop(scene, wx, wz, gy, "stvo_bollard_" + str(style).lower(), 0.22, 0.22, H, yaw, add_collider=add_collider)
    return True


def add_lean_planter(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, radius=0.70, height=0.56, with_shrub=True,
                     seed=0, add_collider=True, name=None, **kw):
    """Cycle 6 lean tapering 6-gon concrete planter (~95 verts vs 296): outer shell, rim, dark soil
    mound and 3 crossed botanical shrub cards."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    gy = (ground_min(scene, wx, wz, r=radius * 0.7) - 0.06) if base_y is None else float(base_y)
    R = float(radius)
    Hb = float(height)
    r_bot = R * 0.80
    r_top = R
    r_in = R - 0.085
    z_bot = gy - 0.04
    z_top = gy + Hb
    z_soil = gy + Hb - 0.13
    cb = [(wx + math.cos(math.tau * k / 6.0 + 0.26) * r_bot, wz + math.sin(math.tau * k / 6.0 + 0.26) * r_bot) for k in range(6)]
    ct = [(wx + math.cos(math.tau * k / 6.0 + 0.26) * r_top, wz + math.sin(math.tau * k / 6.0 + 0.26) * r_top) for k in range(6)]
    ci = [(wx + math.cos(math.tau * k / 6.0 + 0.26) * r_in, wz + math.sin(math.tau * k / 6.0 + 0.26) * r_in) for k in range(6)]
    cf = [(wx + math.cos(math.tau * k / 6.0 + 0.26) * (r_in - 0.04), wz + math.sin(math.tau * k / 6.0 + 0.26) * (r_in - 0.04)) for k in range(6)]
    for k in range(6):
        kn = (k + 1) % 6
        am = math.tau * (k + 0.5) / 6.0 + 0.26
        on = (math.cos(am), 0.0, math.sin(am))
        # outer shell
        _emit_quad(scene, [(cb[k][0], z_bot, cb[k][1]), (cb[kn][0], z_bot, cb[kn][1]),
                           (ct[kn][0], z_top, ct[kn][1]), (ct[k][0], z_top, ct[k][1])],
                   "concrete_conc", out_n=on, uvs=[(0, 0), (0.55, 0), (0.55, 0.36), (0, 0.36)])
        # top rim
        _emit_quad(scene, [(ct[k][0], z_top, ct[k][1]), (ct[kn][0], z_top, ct[kn][1]),
                           (ci[kn][0], z_top, ci[kn][1]), (ci[k][0], z_top, ci[k][1])],
                   "concrete_conc", out_n=(0.0, 1.0, 0.0), uvs=[(0, 0), (0.4, 0), (0.36, 0.14), (0.0, 0.14)])
        # inner bowl
        _emit_quad(scene, [(ci[k][0], z_top, ci[k][1]), (ci[kn][0], z_top, ci[kn][1]),
                           (cf[kn][0], z_soil, cf[kn][1]), (cf[k][0], z_soil, cf[k][1])],
                   "concrete_conc", out_n=(-on[0], 0.4, -on[2]), uvs=[(0, 0), (0.4, 0), (0.36, 0.4), (0, 0.4)])
    ctr = (wx, z_soil + 0.035, wz)
    for k in range(6):
        kn = (k + 1) % 6
        _emit_tri(scene, [ctr, (cf[k][0], z_soil + 0.02, cf[k][1]), (cf[kn][0], z_soil + 0.02, cf[kn][1])],
                  "AllotmentSoilDE", out_n=(0.0, 1.0, 0.0))
    if with_shrub:
        rng = random.Random(int(seed) + 17)
        for j in range(3):
            yawc = rng.uniform(0.0, math.tau)
            tilt = rng.uniform(-0.35, 0.35) if j < 2 else math.pi * 0.5 + rng.uniform(-0.3, 0.3)
            cy, sy = math.cos(yawc), math.sin(yawc)
            ct_, st_ = math.cos(tilt), math.sin(tilt)
            u_vec = (cy * ct_, sy * ct_, st_)
            v_vec = (-sy, cy, 0.0)
            c_loc = scene.to_local(wx + rng.uniform(-0.08, 0.08), z_top + 0.16, wz + rng.uniform(-0.08, 0.08))
            scene.add_foliage_card(c_loc, u_vec, v_vec, 0.50, 0.44, mat_name="BotanicalLeafMaskDE")
    _reg_lean_prop(scene, wx, wz, gy, "hex_concrete_planter", 1.35, 1.35, Hb + 0.42, yaw, add_collider=add_collider)
    return True


def sanitize_colliders(sc, footprints_extra=None):
    kept = []
    for cb in list(sc.collision_boxes):
        cx_, cz_ = float(cb["cx"]), float(cb["cz"])
        L, W = float(cb["length"]), float(cb["width"])
        yaw = math.radians(float(cb.get("yawDeg", 0.0)))
        ca, sa = math.cos(yaw), math.sin(yaw)

        def hits(Lv, Wv):
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = cx_ + su * Lv * ca - sv * Wv * sa
                    wz = cz_ + su * Lv * sa + sv * Wv * ca
                    if tm_is_asphalt(sc.fsb, wx, wz):
                        return True
            return False

        if not hits(L, W):
            kept.append(cb)
            continue
        shrunk = False
        for fac in (0.88, 0.76, 0.64, 0.52, 0.42):
            nl, nw = L * fac, W * fac
            if nl < 1.6 or nw < 1.6:
                break
            if not hits(nl, nw):
                cb["length"] = round(nl, 2)
                cb["width"] = round(nw, 2)
                hl, hw = 0.5 * nl, 0.5 * nw
                camp, samp = abs(ca), abs(sa)
                rx = hl * camp + hw * samp
                rz = hl * samp + hw * camp
                cb["aabb"] = [round(cx_ - rx, 2), round(cx_ + rx, 2), round(cz_ - rz, 2), round(cz_ + rz, 2)]
                kept.append(cb)
                shrunk = True
                break
        if not shrunk and cb.get("kind") != "building":
            pass
    sc.collision_boxes[:] = kept


# ---------------------------------------------------------------------------
# Physics safety net + export
# ---------------------------------------------------------------------------
def finalize_clean_physics(scene):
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
        ays = [y for m, y, _ in hits if m == 0]
        if ays:
            hit = True
            ry = max(ays)
        res = (hit, ry)
        asph_cache[vi] = res
        return res

    new_faces, new_mats, new_uvs, new_smooth = [], [], [], []
    dropped = 0
    for fi, f in enumerate(scene.mesh.faces):
        mname = scene.mesh.face_mats[fi]
        ml = str(mname).lower()
        if ml.startswith("rm_") or "_rm_" in ml:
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
            if any(k in ml for k in ("curb", "kerb", "bordstein", "gutter")) and 0.0 <= dy <= 0.30:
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
    if dropped:
        print(f"  [finalize] {scene.name}: dropped {dropped} road-hit faces (remaining {len(new_faces)})")

    # Levitation safety: connect any small floater to the ground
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
    inv = 1.0 / 0.18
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
        lo_y, hi_y = min(lzs), max(lzs)
        span_xz = max(max(lxs) - min(lxs), max(lys) - min(lys))
        comp_h = hi_y - lo_y
        wlo_x = min(lxs) + ax
        whi_x = max(lxs) + ax
        wlo_z = az - max(lys)
        whi_z = az - min(lys)
        bottom_y = lo_y + ay
        ws = [wv(i) for i in vids[::max(1, len(vids) // 10)]]
        gvals = [fsb.surface_y(x, z, mode="max_ground") for x, _, z in ws]
        # include bbox corners like the auditor
        for cxq, czq in ((wlo_x, wlo_z), (whi_x, wlo_z), (wlo_x, whi_z), (whi_x, whi_z)):
            gvals.append(fsb.surface_y(cxq, czq, mode="max_ground"))
        gmin = min(gvals) if gvals else fsb.hgt_at(wlo_x, wlo_z)
        # replicate auditor gap for wide comps (10th percentile)
        if span_xz > 8.0:
            bot_pts = [wv(i) for i in vids if wv(i)[1] <= bottom_y + max(0.05, min(0.5, comp_h * 0.1))]
            if bot_pts:
                st = max(1, len(bot_pts) // 40)
                gaps = [float(p[1]) - fsb.surface_y(p[0], p[2], mode="max_ground") for p in bot_pts[::st]]
                gaps.sort()
                gap = gaps[int(0.10 * (len(gaps) - 1))] if gaps else (bottom_y - gmin)
            else:
                gap = bottom_y - gmin
        else:
            gap = bottom_y - gmin
        comp_sum[r] = {
            "vids": vids, "lo_x": wlo_x, "hi_x": whi_x, "lo_z": wlo_z, "hi_z": whi_z,
            "bottom_y": bottom_y, "top_y": hi_y + ay, "comp_h": comp_h,
            "span_xz": span_xz, "gmin": gmin, "gap": gap,
        }
    grounded_structs = [cs for cs in comp_sum.values() if cs["gap"] <= 0.30 and len(cs["vids"]) >= 16 and cs["span_xz"] >= 1.2]
    grounded_poles = [cs for cs in comp_sum.values() if cs["gap"] <= 0.25 and cs["comp_h"] >= 2.0 and cs["span_xz"] <= 1.2]
    # transitive support like auditor
    supported = set()
    for r, cs in comp_sum.items():
        if cs["gap"] <= 0.05:
            supported.add(r)
    for r, cs in comp_sum.items():
        if cs["gap"] <= 0.30 and len(cs["vids"]) >= 8:
            supported.add(r)
    for _hop in range(4):
        added = 0
        sup = [comp_sum[s] for s in supported]
        for r, cs in comp_sum.items():
            if r in supported:
                continue
            lo_x, hi_x, lo_z, hi_z = cs["lo_x"], cs["hi_x"], cs["lo_z"], cs["hi_z"]
            bot, top = cs["bottom_y"], cs["top_y"]
            for st in sup:
                pad_s = 1.85 if st["comp_h"] >= 2.0 else 1.25
                ox = min(hi_x + pad_s, st["hi_x"]) - max(lo_x - pad_s, st["lo_x"])
                oz = min(hi_z + pad_s, st["hi_z"]) - max(lo_z - pad_s, st["lo_z"])
                if ox <= 0 or oz <= 0:
                    continue
                if st["bottom_y"] <= top + 1.25 and st["top_y"] >= bot - 1.50:
                    supported.add(r)
                    added += 1
                    break
        if added == 0:
            break
    anchored = 0
    for r, cs in comp_sum.items():
        if r in supported or cs["gap"] <= 0.05:
            continue
        span_xz = cs["span_xz"]
        comp_h = cs["comp_h"]
        mats = set(v_mat.get(i, "") for i in cs["vids"][:20])
        mstr = " ".join(mats).lower()
        if any(k in mstr for k in ("catenary", "wire", "cable")) or span_xz > 8.0:
            continue
        if any(k in mstr for k in ("botanicalleaf", "foliage", "leafmask")) and comp_h <= 2.4 and span_xz <= 3.5:
            continue
        # anchor to ground under lowest vertex with a slim skirt column
        vids = cs["vids"]
        lo_idx = min(vids, key=lambda i: verts[i][2])
        wx0, wy0, wz0 = wv(lo_idx)
        if tm_is_asphalt(fsb, wx0, wz0):
            continue
        y_bot = cs["gmin"] - 0.45
        y_top = wy0 - 0.02
        if y_top - y_bot < 0.05 or y_top - y_bot > 12.0:
            continue
        mat_a = v_mat.get(lo_idx, "plinth_dark_de")
        if str(mat_a).lower().startswith("rm_"):
            mat_a = "plinth_dark_de"
        add_world_box(scene, wx0 - 0.05, y_bot, wz0 - 0.05, wx0 + 0.05, y_top, wz0 + 0.05, mat_a, skip_bottom=False)
        anchored += 1
    if anchored:
        print(f"  [finalize] {scene.name}: anchored {anchored} floating components")


def _prune_solid_uvs(src_path, dst_path):
    """Cycle 9: strip TEXCOORD_0 from primitives whose material has NO texture references
    (untextured solid-color materials), removing orphaned accessors/bufferViews so every
    vertex attribute is consumed. Engine glTF loader treats TEXCOORD_0 as optional.
    Saves ~0.16-0.19 MiB per block with zero visual change."""
    import struct as _st
    with open(src_path, "rb") as f:
        data = f.read()
    magic, version, _ = _st.unpack_from("<III", data, 0)
    if magic != 0x46546C67 or version != 2:
        raise ValueError("invalid raw GLB")
    jlen, jtype = _st.unpack_from("<II", data, 12)
    if jtype != 0x4E4F534A:
        raise ValueError("missing JSON chunk")
    gltf = json.loads(data[20:20 + jlen].decode("utf-8"))
    bhead = 20 + jlen
    blen, btype = _st.unpack_from("<II", data, bhead)
    if btype != 0x004E4942:
        raise ValueError("missing BIN chunk")
    bin_data = data[bhead + 8:bhead + 8 + blen]

    def _has_tex(mat):
        def scan(obj):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if k == "index" and isinstance(v, int):
                        return True
                    if k.endswith("Texture") and isinstance(v, dict) and isinstance(v.get("index"), int):
                        return True
                    if scan(v):
                        return True
            elif isinstance(obj, list):
                for v in obj:
                    if scan(v):
                        return True
            return False
        return scan(mat)

    mats = gltf.get("materials", []) or []
    mat_tex = [_has_tex(m) for m in mats]
    acc_removed = set()
    for mesh in gltf.get("meshes", []) or []:
        for prim in mesh.get("primitives", []) or []:
            attrs = prim.get("attributes", {}) or {}
            if "TEXCOORD_0" not in attrs:
                continue
            mi = prim.get("material")
            has_tex = mat_tex[mi] if (isinstance(mi, int) and 0 <= mi < len(mat_tex)) else False
            if has_tex:
                continue
            aidx = attrs.pop("TEXCOORD_0")
            if isinstance(aidx, int):
                acc_removed.add(aidx)
    if not acc_removed:
        return 0
    accs = gltf.get("accessors", []) or []
    used_acc = set()
    for mesh in gltf.get("meshes", []) or []:
        for prim in mesh.get("primitives", []) or []:
            for v in (prim.get("attributes", {}) or {}).values():
                if isinstance(v, int):
                    used_acc.add(v)
            if isinstance(prim.get("indices"), int):
                used_acc.add(prim["indices"])
            for tgt in prim.get("targets", []) or []:
                for v in tgt.values():
                    if isinstance(v, int):
                        used_acc.add(v)
    kept_acc = [acc for i, acc in enumerate(accs) if i in used_acc and i not in acc_removed]
    used_bv = set()
    for acc in kept_acc:
        if isinstance(acc.get("bufferView"), int):
            used_bv.add(acc["bufferView"])
    for im in gltf.get("images", []) or []:
        if isinstance(im.get("bufferView"), int):
            used_bv.add(im["bufferView"])
    bvs = gltf.get("bufferViews", []) or []
    new_bin = bytearray()
    bv_map = {}
    new_bvs = []
    for i, bv in enumerate(bvs):
        if i not in used_bv:
            continue
        off = int(bv.get("byteOffset", 0))
        ln = int(bv["byteLength"])
        raw = bin_data[off:off + ln]
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        nb = dict(bv)
        nb["byteOffset"] = len(new_bin)
        nb["byteLength"] = len(raw)
        new_bin.extend(raw)
        bv_map[i] = len(new_bvs)
        new_bvs.append(nb)
    while len(new_bin) % 4 != 0:
        new_bin.append(0)
    gltf["bufferViews"] = new_bvs
    if gltf.get("buffers"):
        gltf["buffers"][0]["byteLength"] = len(new_bin)
    acc_map = {}
    comp_accs = []
    for i, acc in enumerate(accs):
        if i not in used_acc or i in acc_removed:
            continue
        na = dict(acc)
        if isinstance(na.get("bufferView"), int):
            na["bufferView"] = bv_map[na["bufferView"]]
        acc_map[i] = len(comp_accs)
        comp_accs.append(na)
    gltf["accessors"] = comp_accs
    for mesh in gltf.get("meshes", []) or []:
        for prim in mesh.get("primitives", []) or []:
            attrs = prim.get("attributes", {}) or {}
            prim["attributes"] = {k: acc_map[v] if isinstance(v, int) else v for k, v in attrs.items()}
            if isinstance(prim.get("indices"), int):
                prim["indices"] = acc_map[prim["indices"]]
            if prim.get("targets"):
                prim["targets"] = [{k: acc_map[v] if isinstance(v, int) else v for k, v in t.items()} for t in prim["targets"]]
    for im in gltf.get("images", []) or []:
        if isinstance(im.get("bufferView"), int):
            im["bufferView"] = bv_map[im["bufferView"]]
    jbytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    while len(jbytes) % 4 != 0:
        jbytes += b" "
    total = 12 + 8 + len(jbytes) + 8 + len(new_bin)
    with open(dst_path, "wb") as f:
        f.write(_st.pack("<III", 0x46546C67, 2, total))
        f.write(_st.pack("<II", len(jbytes), 0x4E4F534A))
        f.write(jbytes)
        f.write(_st.pack("<II", len(new_bin), 0x004E4942))
        f.write(new_bin)
    return len(data) - total


def export_scene(scene, out_glb, max_mib=2.15):
    import bpy
    import baunatal_core_fsb_utils as fsu
    finalize_clean_physics(scene)
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    print(f"  [build] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {scene.mesh.triangle_count()} tris")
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
    pruned_glb = raw_glb + ".p.glb"
    src_compact = raw_glb
    try:
        saved_uv = _prune_solid_uvs(raw_glb, pruned_glb)
        if saved_uv > 0:
            src_compact = pruned_glb
            print(f"  [build] pruned solid UVs {os.path.basename(out_glb)}: -{saved_uv / 1048576.0:.3f} MiB")
    except Exception as exc:
        print(f"  [build] UV prune warn {os.path.basename(out_glb)}: {exc}")
        src_compact = raw_glb
    last_err = None
    for jq, max_op in ((82, 448), (88, 384), (82, 384), (76, 384), (70, 384), (64, 320), (58, 320), (52, 256), (46, 256), (40, 256), (34, 256)):
        try:
            o, f = fsu.compact_and_validate_glb(
                src_compact, out_glb, max_mb=max_mib,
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
    for _tmp in (raw_glb, pruned_glb):
        try:
            os.remove(_tmp)
        except OSError:
            pass
    return obj


# ---------------------------------------------------------------------------
# Per-block streetscape details
# ---------------------------------------------------------------------------
def build_block_details(sc, gt, key, rect, footprints, man, polys=None):
    x0, x1, z0, z1 = rect
    bbox = gt["bbox"]
    stats = {"curbs": 0, "sidewalks": 0, "lamps": 0, "pylons": 0, "shelters": 0, "benches": 0, "planters": 0,
             "bollards": 0, "postbox": 0, "signs": 0, "signals": 0, "hedges": 0, "crossings": 0,
             "rails": 0, "masts": 0, "trees": 0, "forecourt_quads": 0, "cars": 0, "recycling": 0}

    # 1) NVV stop pylons at real FSB stop poles inside block
    stops = gt["fsb"].get("stops") or {}
    for pole in stops.get("poles", []):
        px, pz = float(pole["x"]), float(pole["z"])
        if not (x0 + 1.5 <= px <= x1 - 1.5 and z0 + 1.5 <= pz <= z1 - 1.5):
            continue
        dist, ux, uz = nearest_road(sc, gt, px, pz, max_d=25.0)
        yaw = math.atan2(-uz, ux)
        ok = add_prop_at(sc, add_lean_stop_pylon, px, pz, footprints, pad=1.35, bld_margin=2.2, embed=0.05, max_r=4.5, yaw=yaw)
        if ok:
            stats["pylons"] += 1
    osm_stops = [s for s in gt["osm"].get("transit_stops", [])
                 if s.get("wx") is not None and x0 + 2 <= s["wx"] <= x1 - 2 and z0 + 2 <= s["wz"] <= z1 - 2]
    osm_done = []
    for s in osm_stops:
        sx, sz = float(s["wx"]), float(s["wz"])
        if any(math.hypot(sx - ox, sz - oz) < 18.0 for ox, oz in osm_done):
            continue
        if any(math.hypot(sx - float(p["x"]), sz - float(p["z"])) < 12.0 for p in stops.get("poles", [])):
            continue
        dist, ux, uz = nearest_road(sc, gt, sx, sz, max_d=25.0)
        if add_prop_at(sc, add_lean_stop_pylon, sx, sz, footprints, pad=1.35, bld_margin=2.2, embed=0.05, max_r=5.0, yaw=math.atan2(-uz, ux)):
            stats["pylons"] += 1
            osm_done.append((sx, sz))

    # 2) Bus/tram shelters at main stops
    SHELTER_NAMES = {
        "n1a": ["REWE TEDOX"],
        "n1b": ["HOLLAENDISCHE STRASSE", "HEGELSBERGSTRASSE"],
        "n2": ["HOLLAENDISCHE STRASSE"],
        "n3": ["SCHULE HEGELSBERG"],
        "n4": ["HEGELSBERG"],
        "s1": ["AHNABREITE"],
        "s2": ["STAUFENBERGSTRASSE", "BAECKEREI RIEDE"],
        "s3a": ["CALDENER STRASSE"],
        "s3b": ["NAHKAUF"],
        "s4a": ["WEIDESTRASSE"],
        "s4b": ["ALT PHILIPPINENHOF"],
        "s5": ["WARTEBERG", "ALT PHILIPPINENHOF"],
    }
    pk_ = pkey(key)
    for ai, anc in enumerate(SHELTER_ANCHORS.get(pk_, [])):
        nm = SHELTER_NAMES.get(pk_, ["HALTESTELLE"])[ai % len(SHELTER_NAMES.get(pk_, ["HALTESTELLE"]))]
        if add_bus_shelter(sc, gt, anc, footprints, idx=ai, name=nm):
            stats["shelters"] += 1

    # 3) Zebra crossings at ALL OSM crossing anchors inside this block + a couple of
    #    curated residential crossings per block to reach 17+ RM crossings sector-wide
    cross_anchors = []
    for c in gt["osm"].get("crossings", []):
        wx, wz = c.get("wx"), c.get("wz")
        if wx is None:
            continue
        if x0 + 3.0 <= wx <= x1 - 3.0 and z0 + 3.0 <= wz <= z1 - 3.0:
            cross_anchors.append((float(wx), float(wz)))
    # curated extra neighborhood crossings (deduped against OSM anchors)
    CURATED_CROSS = {
        "n1a": [(5816.8, -9615.1), (5884.1, -9585.2), (5917.8, -9570.3), (5958.5, -9855.0)],
        "n1b": [(5985.1, -9540.4), (6023.3, -9520.5), (6054.8, -9498.3), (6126.4, -9760.8)],
        "n2": [(6217.9, -9961.0), (6244.8, -9991.6), (6258.2, -10028.1), (6310.5, -9832.2)],
        "n3": [(6360.0, -9912.1), (6355.7, -9949.1), (6458.5, -9564.7), (6347.1, -9833.0)],
        "n4a": [(6493.3, -9455.9), (6481.5, -9492.8), (6479.7, -9962.8), (6506.0, -9989.4)],
        "n4b": [(6979.3, -9474.5), (7004.3, -9500.7), (7029.3, -9526.8), (7054.3, -9553.0)],
        "s1a": [(5979.8, -10398.5), (5886.1, -10208.9), (5871.8, -10243.2), (5857.4, -10277.4)],
        "s1b": [(6096.5, -10237.3), (6074.4, -10267.2), (6052.6, -10297.5)],
        "s2a": [(6211.3, -10112.1), (6185.7, -10138.1), (6160.0, -10164.2), (6134.8, -10190.6)],
        "s2b": [(6246.9, -10072.7), (6230.8, -10342.1), (6261.8, -10364.6), (6292.8, -10387.1)],
        "s3a": [(6342.9, -10060.2), (6339.8, -10100.0), (6337.6, -10740.1), (6343.5, -10737.1)],
        "s3b": [(6488.6, -10632.9), (6469.5, -10406.9), (6486.0, -10117.7), (6464.8, -10717.3)],
        "s4a": [(6606.7, -10720.4), (6570.8, -10688.5), (6544.2, -10667.6), (6514.4, -10647.6)],
        "s4b": [(6653.4, -10763.1), (6685.7, -10670.2), (6640.4, -10321.6), (6703.0, -10198.4)],
        "s5a": [(6723.3, -10158.7), (6786.7, -10186.2), (6774.9, -10214.4), (6753.0, -10243.4)],
        "s5b": [(7123.5, -10511.6), (7102.4, -10538.7), (7065.2, -10523.9), (7126.9, -10402.7)],
    }
    for (cx_, cz_) in CURATED_CROSS.get(pk_, []):
        if all(math.hypot(cx_ - ax_, cz_ - az_) > 14.0 for ax_, az_ in cross_anchors):
            cross_anchors.append((cx_, cz_))
    # sort: real OSM anchors first
    done_cross = []
    for (zx, zz) in cross_anchors:
        if any(math.hypot(zx - ox, zz - oz) < 10.0 for ox, oz in done_cross):
            continue
        n = add_zebra_crossing(sc, gt, zx, zz, band_w=3.0)
        if n >= 2:
            stats["crossings"] += 1
            done_cross.append((zx, zz))

    # 4) Traffic signals
    for si, (sx, sz) in enumerate(SIGNAL_ANCHORS.get(pk_, [])):
        dist, ux, uz = nearest_road(sc, gt, sx, sz, max_d=25.0)
        placed = False
        for r in (2.6, 3.4, 4.4, 5.6, 2.0):
            for k in range(8):
                a = math.tau * k / 8.0
                px, pz = sx + math.cos(a) * r, sz + math.sin(a) * r
                if not (x0 + 1.2 <= px <= x1 - 1.2 and z0 + 1.2 <= pz <= z1 - 1.2):
                    continue
                if not is_clear_of_boxes(px, pz, footprints, margin=1.0):
                    continue
                yaw_s = math.degrees(math.atan2(ux, -uz)) if dist < 20 else 0.0
                if add_traffic_signal(sc, px, pz, yaw_s):
                    stats["signals"] += 1
                    placed = True
                    break
            if placed:
                break

    # 5) Benches from OSM (up to 3 per block)
    max_b = 3
    nb = 0
    for bn in gt["osm"].get("benches", []):
        if bn.get("wx") is None:
            continue
        bx, bz = float(bn["wx"]), float(bn["wz"])
        if not (x0 + 2 <= bx <= x1 - 2 and z0 + 2 <= bz <= z1 - 2):
            continue
        if nb >= max_b:
            break
        if add_lean_bench(sc, bx, bz, 0.35 * nb):
            nb += 1
    stats["benches"] = nb

    # 6) Planters near shops / stops
    planter_anchors = []
    for sx, sz, text, bg, fg, tol in SIGN_TABLE:
        if x0 + 5 <= sx <= x1 - 5 and z0 + 5 <= sz <= z1 - 5:
            planter_anchors.append((sx + 4.5, sz + 4.5))
            planter_anchors.append((sx - 4.5, sz - 4.5))
    for anc in SHELTER_ANCHORS.get(pk_, []):
        planter_anchors.append((anc[0] + 3.0, anc[1] + 3.0))
    np_ = 0
    for (ax_, az_) in planter_anchors:
        if np_ >= 3:
            break
        if add_prop_at(sc, add_lean_planter, ax_, az_, footprints, pad=1.5, bld_margin=2.4, embed=0.07, max_r=6.0,
                       yaw=0.5 * np_, radius=0.72, height=0.58, with_shrub=True, seed=int(abs(ax_)) % 89):
            np_ += 1
    stats["planters"] = np_

    # 7) Bollards near crossings / shops
    bol_anchors = []
    for zx, zz in done_cross[:2]:
        bol_anchors.append((zx + 1.6, zz + 1.8))
        bol_anchors.append((zx - 1.6, zz - 1.8))
    for sx, sz, text, bg, fg, tol in SIGN_TABLE:
        if x0 + 5 <= sx <= x1 - 5 and z0 + 5 <= sz <= z1 - 5:
            bol_anchors.append((sx - 4.0, sz + 4.0))
    nbo = 0
    for (bx, bz) in bol_anchors:
        if nbo >= 2:
            break
        if add_prop_at(sc, add_lean_bollard, bx, bz, footprints, pad=0.85, bld_margin=1.8, embed=0.05, max_r=4.0, yaw=0.0, style="drop_post"):
            nbo += 1
    stats["bollards"] = nbo

    # 8) Deutsche Post mailbox in retail blocks
    POST_ANCHORS = {"n1a": [(5866.0, -9692.0), (5920.0, -9610.0)], "n1b": [(6118.0, -9612.0)],
                    "n2": [(6250.0, -9600.0)], "n3": [(6380.0, -9725.0)],
                    "s3a": [(6342.0, -10170.0)], "s3b": [(6464.0, -10234.0)],
                    "s4a": [(6565.0, -10060.0)], "s4b": [(6680.0, -10400.0)],
                    "s5a": [(6770.0, -10320.0)], "s5b": [(6980.0, -10440.0)]}
    for anc in POST_ANCHORS.get(key, []):
        if add_prop_at(sc, add_lean_post_box, anc[0], anc[1], footprints, pad=1.3, bld_margin=2.4, embed=0.05, max_r=6.0, yaw=0.2):
            stats["postbox"] += 1

    # 8b) Glass recycling bank (Cycle 4: lean 3-igloo bank ~360 verts instead of 4,292)
    if key in ("n1a", "n3", "s3b"):
        anc = {"n1a": (5872.0, -9718.0), "n3": (6366.0, -9740.0), "s3b": (6468.0, -10262.0)}[key]
        if add_prop_at(sc, add_lean_glass_bank, anc[0], anc[1], footprints, pad=2.6, bld_margin=3.2, embed=0.05, max_r=7.0, yaw=0.0):
            stats["recycling"] += 1

    # 9) Lean hedges (up to 3 per block)
    nh = 0
    for hi, (hx, hz) in enumerate(HEDGE_ANCHORS.get(pk_, [])):
        if nh >= 3:
            break
        sp = safe_spot(sc, hx, hz, footprints, pad=2.6, bld_margin=3.0, max_r=9.0)
        if sp is None:
            continue
        ang = (hi * 47.0 + 15.0) % 180.0
        rad = math.radians(ang)
        p0 = (sp[0] - math.cos(rad) * 3.4, sp[1] - math.sin(rad) * 3.4)
        p1 = (sp[0] + math.cos(rad) * 3.4, sp[1] + math.sin(rad) * 3.4)
        # verify all sample points clear of asphalt and footprints
        ok_pts = []
        for k in range(9):
            t = k / 8.0
            qx = p0[0] + (p1[0] - p0[0]) * t
            qz = p0[1] + (p1[1] - p0[1]) * t
            if is_clear_of_asphalt(sc, qx, qz, pad=1.2) and is_clear_of_boxes(qx, qz, footprints, margin=1.6):
                ok_pts.append((qx, qz))
        if len(ok_pts) < 7:
            # try rotating
            continue
        add_hedge_lean(sc, [ok_pts[0], ok_pts[len(ok_pts) // 2], ok_pts[-1]], height=1.10, width=0.80, seed=7600 + hi * 17 + ord(key[0]))
        nh += 1
    stats["hedges"] = nh

    # 10) StVO signs near crossings & stops (up to 5 per block)
    codes = ["Z205", "Z274-30", "Z205", "Z274-30", "Z350", "H", "Z350"]
    sign_anchors = []
    for zx, zz in done_cross[:2]:
        sign_anchors.append((zx + 1.0, zz + 1.0))
    for s in osm_stops[:2]:
        sign_anchors.append((float(s["wx"]), float(s["wz"])))
    ns = 0
    for (ax_, az_) in sign_anchors:
        if ns >= 5:
            break
        dist, ux, uz = nearest_road(sc, gt, ax_, az_, max_d=25.0)
        yaw_deg = math.degrees(math.atan2(-uz, ux))
        sp = safe_spot(sc, ax_, az_, footprints, pad=0.85, bld_margin=1.2, max_r=5.0)
        if sp is None:
            continue
        if add_stvo_sign_safe(sc, sp, yaw=yaw_deg, code=codes[ns % len(codes)], height=2.2):
            ns += 1
    stats["signs"] = ns

    # 11) Terrain-draped forecourts + parked cars + corrals + pylon signs
    fc = add_forecourt_and_cars(sc, key, rect, footprints, polys=polys)
    stats["forecourt_quads"] = fc["forecourt_quads"]
    stats["cars"] = fc["cars"]
    stats["corrals"] = fc["corrals"]
    stats["pylon_signs"] = fc["pylon_signs"]

    # 11a) Cycle 8: planned curbed planting islands + shade trees in retail forecourts
    try:
        stats["islands"] = add_forecourt_islands(sc, key, rect, footprints, polys=polys)
        stats["hedge_links"] = int(getattr(sc, "_ks_hedge_links", 0))
        stats["planter_beds"] = int(getattr(sc, "_ks_planter_beds", 0)) + add_residential_planters(sc, key, rect, footprints, polys=polys)
    except Exception as exc:
        print("  island warn:", exc)

    # 11b) Road markings: thick zebra bars + dashed centre lines on main roads
    stats["lane_lines"] = add_lane_markings(sc, gt, rect)

    # 12) Slope-tolerant smooth sidewalks + granite curbs (residential + retail)
    stats["sidewalks"] = add_sidewalks_block(sc, gt, rect, max_sw=(5 if key in ("n1a", "n1b", "n3", "n4a", "s1a", "s1b", "s2a", "s2b", "s3b", "s4a", "s4b", "s5a", "s5b") else 4),
                                             dense_step=(0.62 if key in ("n1b", "n3") else 0.5))

    # 13) Streetlamps from road edges (up to 10 per block)
    stats["lamps"] = add_lamps_block(sc, gt, rect, footprints, max_lamps=10)

    # 14) N1 tram track bed + 4 steel rails + catenary wire & masts
    if key in ("n1a", "n1b"):
        rails_n, bed_n = add_tram_rails(sc, gt, rect)
        stats["rails"] = rails_n
        stats["rail_bed"] = bed_n
        stats["masts"] = add_catenary(sc, gt, rect)

    # 15) Native tree scatter (costs no GLB vertices)
    trees = scatter_trees(sc, footprints, TREE_COUNTS.get(key, TREE_COUNTS.get(pk_, 60)), rect, bbox,
                          seed=760 + (ord(key[0]) * 31 + ord(key[1]) * 7), min_sep=6.4, pad=1.7,
                          species=("linden", "linden", "oak", "linden", "oak", "birch", "broadleaf", "linden", "oak", "conifer"))
    stats["trees"] = len(trees)

    # 16) Cycle 4: church plazas (St. Laurentius square + Zionskirche forecourt)
    if key == "s4b":
        try:
            build_st_laurentius_plaza(sc, polys)
        except Exception as exc:
            print("  StL plaza warn:", exc)
    if key == "n3":
        try:
            build_zionskirche_plaza(sc, polys)
        except Exception as exc:
            print("  Zion plaza warn:", exc)

    # 18b) Curated plaza trees + micro street life
    CURATED_TREES = {
        "s4b": [(6680.0, -10108.1, "linden"), (6693.2, -10114.3, "oak"), (6676.9, -10114.2, "linden"), (6690.6, -10120.4, "linden")],
        "n3": [(6433.5, -9853.3, "linden"), (6428.4, -9857.3, "oak"), (6434.5, -9848.5, "linden"), (6424.5, -9858.0, "birch")],
    }
    ct = 0
    for (tx_, tz_, sp_) in CURATED_TREES.get(key, []):
        if add_curated_tree(sc, tx_, tz_, species=sp_, scale=0.96):
            ct += 1
    if ct:
        stats["trees"] = stats.get("trees", 0) + ct
        man["curated_trees"] = ct
    try:
        sl = add_street_life(sc, key, rect, footprints)
        stats["bins"] = sl.get("bins", 0)
        stats["bikes"] = sl.get("bikes", 0)
        stats["meters"] = sl.get("meters", 0)
    except Exception as exc:
        print("  street_life warn:", exc)

    # 17) Cycle 4: KVG trams on the Hollaendische Strasse median + NVV buses in bays
    if key == "n1a":
        try:
            add_kvg_tram(sc, 5908.1, -9581.7, 24.0, line="4", dest="DRUSELTAL", length=19.6)
            stats["trams"] = 1
            # Cycle 6: second tram stop platform on the Hollaendische Strasse median (REWE / TEDOX)
            add_tram_platform(sc, 5855.4, -9605.1, 24.8, 12.0, 2.3, name="REWE TEDOX")
            stats["platform"] = stats.get("platform", 0) + 1
        except Exception as exc:
            print("  tram warn:", exc)
    if key == "n1b":
        try:
            add_kvg_tram(sc, 6097.4, -9468.8, 43.0, line="4", dest="DRUSELTAL", length=19.6)
            stats["trams"] = 1
            add_tram_platform(sc, 6131.8, -9436.1, 43.6, 12.0, 2.3, name="HEGELSBERGSTRASSE")
            stats["platform"] = 1
        except Exception as exc:
            print("  tram/platform warn:", exc)
    # NVV bus placements: (wx, wz, heading_ux, heading_uz, line)
    BUS_SPOTS = {
        "n1a": [(5858.0, -9668.0, 0.407, -0.914, "52")],
        "n3": [(6382.0, -9736.0, -0.016, -1.0, "52")],
        "n2": [(6237.0, -9688.8, -0.872, -0.49, "54")],
        "s2a": [(6171.9, -10291.0, 0.81, -0.587, "62")],
        "s3b": [(6472.0, -10244.0, -0.775, 0.632, "62")],
        "s4a": [(6579.6, -10070.4, 0.195, -0.981, "24")],
        "s4b": [(6652.0, -10114.0, -0.651, -0.759, "24")],
        "s5a": [(6774.0, -10315.0, -0.562, -0.827, "24")],
        "s5b": [(6974.0, -10314.9, -0.981, 0.192, "24")],
    }
    nbus = 0
    for (bx, bz, hx, hz, ln) in BUS_SPOTS.get(key, []):
        if not (x0 + 2.0 <= bx <= x1 - 2.0 and z0 + 2.0 <= bz <= z1 - 2.0):
            continue
        try:
            route_ = {"52": "HEGELSBERG", "54": "HEGELSBERG", "62": "WARTEBERG", "24": "PHILIPPINENHOF"}.get(ln, "KASSEL")
            add_nvv_bus(sc, bx, bz, math.degrees(math.atan2(hz, hx)), line=ln, route=route_)
            nbus += 1
        except Exception as exc:
            print("  bus warn:", exc)
    stats["buses"] = nbus

    # 18) Cycle 4: garden lawn & allotment soil patches in residential interiors
    if key[0] == "s" or key in ("n4a", "n4b"):
        try:
            stats["lawns"] = add_garden_lawns(sc, key, rect, footprints, target=14 if key[0] == "s" else 8)
            stats["clusters"] = int(getattr(sc, "_ks_allotment_cluster", 0))
        except Exception as exc:
            print("  lawn warn:", exc)
    man["stats"] = stats


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    t_start = time.time()
    dry = os.environ.get("KS_BUILD_ONLY", "0") == "1"
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    bbox = sec["bbox_world"]
    tiles = sec["tiles"]
    buildings = gt["buildings"]
    print(f"[KS-076] loaded {len(buildings)} matched buildings, bbox={bbox}")

    # Partition buildings into 6 blocks by centroid
    by_block = {k: [] for k, _, _, _ in BLOCKS}

    def assign(cx, cz):
        for k, _eid, _nm, (x0, x1, z0, z1) in BLOCKS:
            if x0 <= cx < x1 and z0 <= cz < z1:
                return k
        return None

    for b in buildings:
        k = assign(float(b["cx"]), float(b["cz"]))
        if k is not None:
            by_block[k].append(b)
    for k in by_block:
        by_block[k].sort(key=lambda b: (0 if (b.get("name") or (b.get("building_type") or "") in ("church", "sports_hall", "school"))
                                        else (1 if float(b.get("area_m2") or 0) >= 480 else 2),
                                        -float(b.get("area_m2") or 0)))
    for k, _eid, _nm, _r in BLOCKS:
        print(f"[KS-076] block {k}: {len(by_block[k])} candidate footprints")

    # Seed OTHER_TREES with existing non-KS-076 registered trees near bbox (cross-sector >= 6.4m)
    try:
        lm_now = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for b_ in lm_now.get("buildings", []) or []:
            if b_.get("sectorId") == SECTOR_ID:
                continue
            bid_l = str(b_.get("id", "")).lower()
            glb_l = os.path.basename(str(b_.get("glb") or "")).lower()
            if "_tree_" in bid_l or "tree_" in glb_l:
                tx_, tz_ = float(b_.get("x", 0.0) or 0.0), float(b_.get("z", 0.0) or 0.0)
                if bbox[0] - 12 <= tx_ <= bbox[1] + 12 and bbox[2] - 12 <= tz_ <= bbox[3] + 12:
                    OTHER_TREES.append((tx_, tz_))
    except Exception as exc:
        print("[KS-076] OTHER_TREES seed warn:", exc)

    scene_specs = []
    manifest = {"sector_id": SECTOR_ID, "cycle": 11, "blocks": []}

    for key, eid, ename, rect in BLOCKS:
        pkey_k = pkey(key)
        t0 = time.time()
        x0, x1, z0, z1 = rect
        anc_x = round((x0 + x1) * 0.5, 2)
        anc_z = round((z0 + z1) * 0.5, 2)
        radius = round(math.hypot(x1 - x0, z1 - z0) * 0.65 + 100.0, 1)
        CURRENT_BLOCK[0] = pkey(key)
        sc = MapScene(name=eid, tiles=tiles, anchor_xz=(anc_x, anc_z), radius=radius)
        # Register only the PBR texture specs this block's palette actually uses
        register_extra_mats(sc)
        footprints = []
        bld_polys = []
        built = 0
        failed = 0
        for idx, b in enumerate(by_block[key]):
            try:
                bh = add_building_custom(sc, b, idx, key, rect, footprints)
                if bh is not None:
                    built += 1
                    if bh != "hero":
                        fp_ = bh.get("fp") if isinstance(bh, dict) else None
                        if fp_:
                            xs_ = [q[0] for q in fp_]
                            zs_ = [q[1] for q in fp_]
                            bld_polys.append((list(fp_), (min(xs_), max(xs_), min(zs_), max(zs_))))
                else:
                    failed += 1
            except Exception as exc:
                failed += 1
                if failed <= 4:
                    print(f"[KS-076] {key} bld {idx} warn: {exc}")
        man = {"id": eid, "candidates": len(by_block[key]), "built": built, "failed": failed}
        try:
            build_block_details(sc, gt, key, rect, footprints, man, polys=bld_polys)
        except Exception as exc:
            import traceback
            traceback.print_exc()
            print(f"[KS-076] {key} streetscape warn: {exc}")
        sanitize_colliders(sc)
        # budget stats
        nv = len(sc.mesh.verts)
        nf = len(sc.mesh.faces)
        nt = sc.mesh.triangle_count()
        print(f"[KS-076] {key}: blds={built}/{len(by_block[key])} fail={failed} verts={nv} faces={nf} tris={nt} "
              f"coll={len(sc.collision_boxes)} trees={len(sc.tree_instances)} stats={man.get('stats')}")
        glb_path = os.path.join(OUT_DIR, f"{eid}.glb")
        if dry:
            manifest["blocks"].append({**man, "verts": nv, "faces": nf, "tris": nt, "size_mib": 0.0})
            continue
        try:
            export_scene(sc, glb_path, max_mib=(2.10 if key in ("n1b", "n3") else 2.15))
            size_mib = os.path.getsize(glb_path) / 1048576.0
        except Exception as exc:
            print(f"[KS-076] EXPORT FAIL {eid}: {exc}")
            size_mib = 0.0
        print(f"[KS-076] {eid}: {size_mib:.3f} MiB in {time.time() - t0:.1f}s")
        rep = {
            "id": eid,
            "glb": glb_path,
            "masks": [],
            "collision_boxes": list(sc.collision_boxes),
            "tree_instances": list(sc.tree_instances),
        }
        scene_specs.append({
            "scene": sc, "id": eid, "name": ename, "glb": glb_path, "report": rep,
            "extra_masks": [{"minX": x0 + 0.15, "maxX": x1 - 0.15, "minZ": z0 + 0.15, "maxZ": z1 - 0.15}],
        })
        manifest["blocks"].append({**man, "verts": nv, "faces": nf, "tris": nt, "size_mib": round(size_mib, 4)})

    if dry:
        print("[KS-076] DRY RUN complete in %.1fs" % (time.time() - t_start))
        return
    supersedes = sec.get("existing_landmark_ids") or ["kassel_philippinenhof_warteberg"]
    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=supersedes)
    try:
        os.makedirs(os.path.join(SDIR, "build"), exist_ok=True)
        with open(os.path.join(SDIR, "build", "ks076_manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
    except Exception as exc:
        print("[KS-076] manifest write warn:", exc)
    print("[KS-076] register_sector_scenes:", {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in res.items()} if isinstance(res, dict) else res)
    print(f"[KS-076] DONE in {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    main()
