#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-089 -- Forstfeld / Lindenberg & Fuldaauen (Tier 3, Forstfeld) Cycle 14 Builder.

Splits KS-089 ([9100, 10800] x [-5300, -3650]) into 12 strictly disjoint balanced spatial sub-block GLBs
(all <= 2.15 MiB) and targets ~100% of matched LoD2/OSM building candidates using a 4-tier
architectural vocabulary:
  - Tier A: hero / named shops / commercial halls with 3D windows, loading doors, fascia, HVAC/solar.
  - Tier B: near-road residential houses / medium blocks with compact 4-facade windows.
  - Tier C: framed lean back-lot / alley homes, sheds & garages (~60-110 verts) with valid colliders,
    crisp white window backing frames + stone sills, and zero blank walls.
  - Tier S: iconic 4-6 storey Lindenberg balcony slabs with continuous balconies, upper-floor window
    rhythm above the railing, glazed stairwell bays, recessed loggia shadow boxes & bright frames.
Unique Cycle 14 upgrades:
  1. YardPanelDE moved to bright warm-neutral white (0.93, 0.93, 0.91), rough 0.55, metal 0.05 so
     shadowed fence panels read light/white; added an E-W sunlit-angle fence run in S1 WTL yard
     (x 9539.5..9548.0 @ z=-3731.5) cross-lighting the existing N-S fence.
  2. New `_emit_crate_stack` (2 strapped timber/tarp crates, ~28 verts, grounded, off-asphalt):
     S1 WTL yard (9537.0,-3730.0); S2 Firststop yard (9614.0,-3690.0).
  3. Confirmed the 2 excluded micro-footprints genuinely straddle live GM_ASPHALT: way/1225385176
     21.7 m2 (31% interior asphalt, no clear in-footprint quad) and way/699040915 26.4 m2 (19%
     asphalt, max in-footprint clear quad only 9.5 m2 < 14 m2 min_area) -> both remain excluded.

Unique Cycle 13 upgrades:
  1. Raised YardPanelDE albedo to (0.87, 0.88, 0.90), rough 0.52, metal 0.12 so screen-fence infill
     panels read light galvanised in noon shadow instead of muted blue-grey.
  2. S1 headroom trim: dock bollards/bay stripes capped at 3 bays (was 4) on S1 halls (~-120 verts),
     S1 WTL fence shortened to 8.4 m (-30 verts) and S1 Tier B second-face HVAC gated to area >= 9000
     (-24 verts) -> S1 2.1456 -> ~2.133 MiB.
  3. S2 headroom trim: S2 `tier_b_cap` reduced 34 -> 32 (2 road-front Tier B -> framed Tier C,
     ~-360 verts) while keeping 222/222 buildings -> S2 2.1443 -> ~2.13 MiB.
  4. Extra yard touch within headroom: S1 2nd steel drum cluster beside Wermas pallet/shed yard.

Unique Cycle 12 upgrades:
  1. S1 headroom trim: dropped one industrial lamp coordinate (~129 verts), shortened S1 WTL yard
     fence 14 -> 9.8 m (-48 verts) and merged one overlapping S1 pallet stack (-25 verts) -> S1
     drops from 2.1463 MiB toward ~2.140 MiB for safe headroom.
  2. Brighter yard screen fence: new solid `YardPanelDE` (0.74, 0.76, 0.78, rough 0.46, metal 0.20)
     replaces dark-reading `GalvSteelDE` infill panels (posts/rails stay dark steel contrast).
  3. Extra yard touches within reclaimed headroom: pallet stack by the S1 WTL fence at
     (9529.5,-3731.0), pallet stack at S2 Firststop yard (9613.5,-3676.0), and a 2nd wall-HVAC
     unit per main facade when nb >= 4 (S1 way/198873007/004, S2 Firststop, N2/N3/M3/S3 halls).

Unique Cycle 11 upgrades:
  1. Stronger HVAC contrast: new bright galvanized `HvacUnitDE` cabinet solid (0.78, 0.80, 0.82) with dark
     louver grille + slats (larger 1.32 x 0.86 x 0.44 m box), plus main-facade wall HVAC units on the
     largest halls (S1 way/198873007 & way/198873004, S2 Firststop, N2 Peugeot etc., N3, M3, S3) placed
     in the clear gap between floor-0 and floor-1 window rows.
  2. Industrial yard detail touches: steel storage-drum clusters (`_emit_drum_cluster`, 3 drums x 17
     verts) in S1 (WTL yard + Wermas yard) and S2 (Firststop yard), plus slope-following corrugated
     yard screen fences (`_emit_yard_fence`: dark steel posts + bright galvanised panels) in S1 WTL
     yard (x=9534, z -3748..-3732) and S2 Firststop yard (x=9619.6, z -3694..-3668).
  3. All pads/lines FSB-off-asphalt, building-tree-prop clear; S1/S2/N1 stay <= 2.15 MiB.

Unique Cycle 10 upgrades:
  1. N1 headroom trim (~540-720 verts): second-face dock bollards & bay stripes on small compact halls
     (area < 900 m2) gated to main faces only -> N1 2.1461 -> ~2.127 MiB while keeping all 143 bldgs,
     14 hedges & 4 cars (lamps stay budget-blocked so N1 does not re-fill).
  2. Wall-mounted HVAC condenser boxes (`_emit_wall_hvac`, ~32 verts each, 5-face GalvSteelDE cabinet +
     dark louver grille) on second faces of large industrial halls in S1 (way/198873007, WTL,
     way/198873004, way/198872619), S2 (Firststop), N2, N3, M3 & S3, slotted in the free wall band
     between floor-0 and floor-1 window rows.
  3. S1/S2 yard detail touches: 2nd rust ISO container at (9256.0,-3918.0) & extra pallet stack at
     (9388.0,-3834.0) in S1; stacked blue/rust container at (9624.0,-3678.0) + 2 pallet stacks at
     (9628.0,-3686.0)/(9622.0,-3670.0) west of Firststop in S2 (all FSB+building+tree probed).
  4. Refreshed diagnostics: corrected S1 container-yard camera, new diag_s2_yard_01.

Unique Cycle 9 upgrades:
  1. N1 hedge restoration (10 -> 13): N1 mid-B cap 48 -> 46 and total_cap 46000 -> 47000 so 3 more
     front-yard hedges fit while keeping all 143 buildings.
  2. M05 headroom: M2 road-B cap 48 -> 45 + total_cap 49800 -> 49500 trims ~500 verts (~2.12 MiB)
     while keeping 100% coverage (243/243).
  3. Shadowed S1/S2 industrial walls (way/198873007 north/north-west faces): pale HallCladdingDE wall
     skin + concrete base band applied behind windows/doors on ALL halls (incl. Tier A halls, previously
     omitted) + Tier B compact halls; clerestory ribbons raised to eave-1.12 clear of top-floor bands.
  4. Industrial yard accent props: stacked 20-ft ISO containers (blue/rust) + timber pallet stacks on
     probed flat off-asphalt pads in S1 (WTL / way-131703897 yards) and S2 (west of Firststop).

All footprints/heights follow Hesse INSPIRE LoD2 + OSM ground truth, verified strictly clear of live GM_ASPHALT.
Native trees are separate tree_*_lod1.glb entries (0 baked trees). Strictly ASCII / English.
"""
from __future__ import annotations

import io
import math
import os
import random
import sys

# Pre-import Blender-native C extensions before ksh prepends venv site-packages
try:
    import numpy as _np_preload  # noqa: F401
    import PIL as _pil_preload  # noqa: F401
    from PIL import Image  # noqa: F401
    from PIL import ImageDraw  # noqa: F401
    from PIL import ImageFont  # noqa: F401
except Exception:
    pass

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
from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
from mapkit.terrain_math import footprint_min_ground_y

SECTOR_ID = "KS-089"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-089"
BUILD_DIR = os.path.join(SDIR, "build")
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
_ROAD_SAMPLER_GT = None
_BL_POLYS_S1_CACHE = []

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "brick_sand_de",
    "plaster_grey_de", "plaster_cream_de", "brick_red_de", "plaster_warm_de",
]
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]

# 12 strictly disjoint rectangular sub-blocks (z seams -4730 / -4200, staggered x seams)
BLOCKS = [
    {
        "key": "N1",
        "id": "ks089_01_forstfeld_nw_w",
        "name": "KS-089 Forstfeld NW West",
        "district": "A0",
        "bounds": (9100.0, 9540.0, -5300.0, -4730.0),
        "anchor": (9320.0, -5015.0),
        "radius": 455.0,
        "grade": "Residential pitched-roof fabric + Leipziger Str retail row (Action, Pit Stop, Glinicke).",
        "budget": 34500,
        "total_cap": 47000,
        "tier_b_cap": 48,
        "tier_a_cap": 7,
        "slab_quota": 0,
        "mid_b_cap": 46,
    },
    {
        "key": "N2",
        "id": "ks089_02_forstfeld_nw_e",
        "name": "KS-089 Forstfeld NW East & Messinghof",
        "district": "A1",
        "bounds": (9540.0, 9896.0, -5300.0, -4730.0),
        "anchor": (9718.0, -5015.0),
        "radius": 430.0,
        "grade": "Messinghof / Peugeot / Spiel-in commercial strip + backyard sheds & garages.",
        "budget": 36500,
        "total_cap": 49400,
        "tier_b_cap": 72,
        "tier_a_cap": 6,
        "slab_quota": 0,
        "mid_b_cap": 65,
    },
    {
        "key": "N3",
        "id": "ks089_03_lindenberg_tram_hub",
        "name": "KS-089 Lindenberg Tram Hub & NE Hillside",
        "district": "A2",
        "bounds": (9896.0, 10800.0, -5300.0, -4730.0),
        "anchor": (10348.0, -5015.0),
        "radius": 600.0,
        "grade": "FULL Lindenberg tram hub: raised S+N platforms, enlarged 0.50 m KVG LINDENBERG fascia, tram pictogram + route blades (1, 4, 6, K100), paved south island link to east bus shelter/zebra/totem, 20 portal masts, twin wires, rails; A.T.U, Carglass, WK Knierim + fuel canopy, Prosol, iconic 6-storey slabs way/252334908/916/925.",
        "budget": 31000,
        "total_cap": 45200,
        "tier_b_cap": 10,
        "tier_a_cap": 4,
        "slab_quota": 3,
        "mid_b_cap": 9,
    },
    {
        "key": "M1",
        "id": "ks089_04_forstfeld_mid_w0",
        "name": "KS-089 Forstfeld Mid West 0",
        "district": "B0",
        "bounds": (9100.0, 9342.0, -4730.0, -4200.0),
        "anchor": (9221.0, -4465.0),
        "radius": 400.0,
        "grade": "Wahlebach-Siedlung compact terraced homes + front-yard hedges, walls & curbside cars.",
        "budget": 36500,
        "total_cap": 48900,
        "tier_b_cap": 58,
        "tier_a_cap": 6,
        "slab_quota": 0,
        "mid_b_cap": 62,
    },
    {
        "key": "M2",
        "id": "ks089_05_forstfeld_kirche_w",
        "name": "KS-089 Forstfeld Mid West & Immanuel-Kirche",
        "district": "B1",
        "bounds": (9342.0, 9626.0, -4730.0, -4200.0),
        "anchor": (9484.0, -4465.0),
        "radius": 410.0,
        "grade": "Enriched Immanuel-Kirche hero (slate-clad dormer cheeks + lead flashing, 4.2 m churchyard cross with carved relief & steps, aligned buttresses, forecourt wall), Windhukstrasse villas & garden hedges.",
        "budget": 43000,
        "total_cap": 49500,
        "tier_b_cap": 45,
        "tier_a_cap": 5,
        "slab_quota": 0,
        "mid_b_cap": 100,
    },
    {
        "key": "M3",
        "id": "ks089_06_forstfeld_center",
        "name": "KS-089 Forstfeld Center & Gedenkstein",
        "district": "B1",
        "bounds": (9626.0, 9980.0, -4730.0, -4200.0),
        "anchor": (9803.0, -4465.0),
        "radius": 410.0,
        "grade": "Forstfeld centre: Grundschule + Turnhalle, EDEKA/Getraenkemarkt, Sparkasse, Haus Forstbachweg, enlarged Gedenkstein + angled bronze lectern plaque, upgraded Tier B street fronts (absorbed east M4 block seam), Ahornweg stop/shelter.",
        "budget": 38500,
        "total_cap": 47100,
        "tier_b_cap": 48,
        "tier_a_cap": 7,
        "slab_quota": 1,
        "mid_b_cap": 74,
    },
    {
        "key": "M4",
        "id": "ks089_07_lindenberg_mid_e",
        "name": "KS-089 Lindenberg Mid East & Feuerwehr",
        "district": "B2",
        "bounds": (9980.0, 10414.0, -4730.0, -4200.0),
        "anchor": (10197.0, -4465.0),
        "radius": 440.0,
        "grade": "Freiwillige Feuerwehr Forstfeld, Kupferhammerstrasse stop/shelter, Seniorenwohnanlage, Feuerwehr school, hillside balcony slabs + full framed Tier C back-lot coverage.",
        "budget": 39500,
        "total_cap": 48800,
        "tier_b_cap": 28,
        "tier_a_cap": 2,
        "slab_quota": 8,
        "mid_b_cap": 38,
    },
    {
        "key": "M5",
        "id": "ks089_08_lindenberg_se_hill",
        "name": "KS-089 Lindenberg SE Hillside North",
        "district": "B3",
        "bounds": (10414.0, 10800.0, -4730.0, -4200.0),
        "anchor": (10607.0, -4465.0),
        "radius": 440.0,
        "grade": "Lindenberg Suedhang northern hillside: iconic 4-6 storey apartment slabs with articulated balconies, stairwell bays & upper windows; stepped retaining walls along terraced hedge runs; full framed Tier C tails.",
        "budget": 39200,
        "total_cap": 48500,
        "tier_b_cap": 28,
        "tier_a_cap": 0,
        "slab_quota": 15,
        "mid_b_cap": 32,
    },
    {
        "key": "S1",
        "id": "ks089_09_forstfeld_south_sw",
        "name": "KS-089 Forstfeld South SW & Polizei",
        "district": "B0",
        "bounds": (9100.0, 9618.0, -4200.0, -3650.0),
        "anchor": (9359.0, -3925.0),
        "radius": 470.0,
        "grade": "Polizeirevier Ost, Wermas, WTL Group, Fehr und Sohn, Wahlebachweg stop/shelter, large industrial halls & terraced homes.",
        "budget": 26500,
        "total_cap": 38000,
        "tier_b_cap": 32,
        "tier_a_cap": 7,
        "slab_quota": 0,
        "mid_b_cap": 80,
    },
    {
        "key": "S2",
        "id": "ks089_10_forstfeld_south_c1",
        "name": "KS-089 Forstfeld South Center 1",
        "district": "B0",
        "bounds": (9618.0, 9964.0, -4200.0, -3650.0),
        "anchor": (9791.0, -3925.0),
        "radius": 440.0,
        "grade": "Firststop, Wahlebach-Siedlung north rows, Kastanienweg stop/shelter facing street, front-yard hedges & parked cars; full frame-framed Tier C coverage.",
        "budget": 39500,
        "total_cap": 44900,
        "tier_b_cap": 32,
        "tier_a_cap": 4,
        "slab_quota": 0,
        "mid_b_cap": 76,
    },
    {
        "key": "S3",
        "id": "ks089_11_lindenberg_south_c2",
        "name": "KS-089 Lindenberg South Center 2 & Aldi",
        "district": "B2",
        "bounds": (9964.0, 10324.0, -4200.0, -3650.0),
        "anchor": (10144.0, -3925.0),
        "radius": 440.0,
        "grade": "Aldi, Heidenkopfstrasse / Eisenhammerstrasse stops, Panoramax cone 4-5 storey balcony slabs with upper windows & stairwell bays, hillside homes with hedges & cars.",
        "budget": 32000,
        "total_cap": 44500,
        "tier_b_cap": 54,
        "tier_a_cap": 1,
        "slab_quota": 6,
        "mid_b_cap": 78,
    },
    {
        "key": "S4",
        "id": "ks089_12_lindenberg_south_se",
        "name": "KS-089 Lindenberg South SE Hillside",
        "district": "B3",
        "bounds": (10324.0, 10800.0, -4200.0, -3650.0),
        "anchor": (10562.0, -3925.0),
        "radius": 460.0,
        "grade": "Lindenberg Suedhang SE: Steinbruchweg & Sophie-Scholl-Ring / Triftweg stops, hillside slab cluster & LoD2 homes, stepped retaining walls along steep hillside hedges.",
        "budget": 36500,
        "total_cap": 47100,
        "tier_b_cap": 62,
        "tier_a_cap": 2,
        "slab_quota": 4,
        "mid_b_cap": 100,
    },
]

# Key named / iconic slabs that receive bespoke 4-6 storey continuous-balcony treatment
ICONIC_SLAB_IDS = {
    "way/252334908", "way/252334916", "way/252334943",
    "way/314465284", "way/314465289", "way/314465336", "way/314465259", "way/314465263",
    "way/314465186", "way/314465315", "way/314465313", "way/314465264", "way/314465201",
    "way/314465158", "way/314465170", "way/314465175", "way/314465317",
    "way/314606115", "way/319293766", "way/314606086", "way/314606040", "way/314606073",
    "way/314606118", "way/314606036", "way/314606017", "way/314606021",
    "way/303255217", "way/314466478", "way/314466483", "way/252334925",
    "way/282124017", "way/282124009", "way/282124011", "way/282124026", "way/282124031",
    "way/282124013", "way/692753358",
}

KEY_TYPES = {
    "church", "school", "retail", "commercial", "industrial", "office",
    "fire_station", "sports_hall", "supermarket", "warehouse", "civic", "police",
    "apartments",
}
HALL_TYPES = {
    "retail", "supermarket", "commercial", "industrial", "office",
    "warehouse", "civic", "sports_hall", "fire_station",
}
NON_SLAB_NAMES = (
    "schule", "turnhalle", "feuerwehr", "sparkasse", "polizei", "kirche",
    "edeka", "aldi", "action", "pit stop", "at.u", "a.t.u", "carglass",
    "messinghof", "peugeot", "glinicke", "spiel", "knierim", "prosol",
    "wtl", "wermas", "fehr", "firststop", "haus forstbachweg",
    "grunewald", "sofran", "schneider",
)
DISTRICT_BY_KEY = {
    "N1": "A0", "N2": "A1", "N3": "A2",
    "M1": "B0", "M2": "B1", "M3": "B1", "M4": "B2", "M5": "B3",
    "S1": "B0", "S2": "B0", "S3": "B2", "S4": "B3",
}

# Cycle 3 building vertex envelopes. GLB compaction target is <= 2.15 MiB:
# per block ~37-42k verts + ~0.46-0.50 MB images. Keep detail phase inside total budget.
BLD_VERT_BUDGET = 36000
DETAIL_VERT_CAP = 46600
TOTAL_VERT_CAP = 46200

# ---------------------------------------------------------------------------
# Cycle 3 pre-verified curbside parked car candidates per block
# Format: (wx, wz, yaw_deg_world_ccw, style, paint_mat)
# All verified: 5x3 footprint grid off GM_ASPHALT, ground range <= 0.024 m,
# >= 1.1 m clear of OSM building footprints, >= 6.2 m spacing.
# ---------------------------------------------------------------------------
CAR_MATS = [
    "CarSilverLiteDE", "CarWhiteLiteDE", "CarRedLiteDE", "CarBlueLiteDE", "CarGraphiteLiteDE",
]
CAR_STYLES = ["sedan", "wagon", "sedan", "van", "wagon", "sedan"]

# Cycle 3 curbside parked car spots: (wx, wz, yaw_deg_world_ccw)
# Embedded directly from the 12-block scan (all 15-pt footprint samples off GM_ASPHALT, ground
# range <= 0.024 m, >= 1.1 m clear of OSM buildings). 12-16 per block -> 45-55 parked cars.
CAR_SPOTS = {
    "N1": [
        (9148.27, -5244.06, 116.4), (9480.68, -4762.98, 198.6), (9433.32, -5020.37, 192.6),
        (9481.88, -4784.79, 289.0), (9153.74, -4894.99, 304.6), (9311.71, -4984.74, 230.6),
        (9436.12, -4980.10, 111.2), (9197.68, -4954.93, 303.5), (9320.52, -4777.37, 297.7),
        (9484.32, -4903.96, 111.8), (9260.50, -5142.02, 200.1), (9398.60, -5252.10, 18.0),
    ],
    "N2": [
        (9599.53, -4907.49, 123.5), (9832.69, -4845.16, 328.8), (9639.97, -4773.26, 194.3),
        (9601.58, -4915.09, 98.4), (9671.36, -4832.75, 121.0), (9619.59, -4823.75, 10.9),
        (9571.90, -4865.85, 212.4), (9770.02, -4884.89, 121.3), (9690.43, -4849.74, 301.0),
        (9820.78, -4839.25, 3.4), (9853.59, -4867.30, 299.8), (9655.61, -4896.00, 305.3),
        (9712.40, -5128.60, 285.0), (9802.10, -5022.80, 345.0),
    ],
    "N3": [
        (10717.10, -5156.29, 215.6), (10189.99, -4916.33, 185.4), (10162.93, -4889.75, 276.6),
        (10164.07, -4883.50, 276.6), (10059.21, -4779.22, 200.4), (10101.61, -4850.88, 299.3),
        (10647.59, -4736.27, 15.1), (10454.70, -4956.15, 108.5), (10050.55, -4782.45, 200.4),
        (9944.72, -4869.66, 217.9), (10034.89, -4825.57, 199.8), (10656.82, -4734.51, 15.1),
        (10312.60, -5232.40, 62.0), (10564.30, -5018.70, 205.0),
    ],
    "M1": [
        (9265.09, -4500.60, 19.7), (9177.15, -4440.18, 112.5), (9154.84, -4347.36, 292.8),
        (9278.66, -4686.61, 105.5), (9241.72, -4508.96, 19.7), (9308.16, -4720.02, 201.4),
        (9269.02, -4372.26, 110.4), (9190.87, -4437.77, 292.5), (9152.73, -4394.17, 204.5),
        (9274.34, -4630.92, 220.9), (9161.77, -4407.34, 112.5), (9226.40, -4530.60, 20.0),
    ],
    "M2": [
        (9597.53, -4676.23, 47.5), (9446.33, -4648.63, 24.5), (9455.71, -4698.32, 285.5),
        (9378.20, -4316.40, 22.5), (9528.90, -4576.20, 118.0), (9402.50, -4418.60, 30.0),
        (9506.40, -4468.20, 120.0), (9418.60, -4548.40, 26.0),
    ],
    "M3": [
        (9798.66, -4474.73, 151.0), (9811.09, -4693.58, 77.5), (9686.30, -4378.40, 62.0),
        (9756.40, -4588.20, 140.0), (9702.80, -4252.60, 155.0), (9802.40, -4542.60, 146.0),
        (9638.40, -4658.40, 66.0), (9666.20, -4572.40, 144.0),
        (9957.07, -4557.29, 316.9), (9944.69, -4574.94, 136.9), (9966.20, -4492.60, 322.0),
    ],
    "M4": [
        (10068.79, -4667.51, 320.5),
        (10108.20, -4328.40, 74.0), (10258.60, -4548.90, 285.0),
        (10158.40, -4334.60, 76.0), (9984.60, -4462.80, 142.0),
    ],
    "M5": [
        (10637.82, -4541.18, 198.3), (10667.51, -4418.37, 21.2), (10656.89, -4626.01, 192.8),
        (10722.40, -4298.60, 218.0), (10512.30, -4378.50, 24.0), (10564.50, -4284.20, 26.0),
        (10704.60, -4588.20, 196.0), (10586.40, -4318.60, 22.0),
    ],
    "S1": [
        (9299.37, -3970.21, 43.4), (9430.40, -3689.45, 117.7), (9204.20, -3816.50, 19.8),
        (9364.80, -3892.60, 204.0), (9524.60, -4068.30, 78.0), (9345.79, -3692.19, 89.9),
        (9539.66, -3878.83, 114.0), (9542.90, -3867.41, 294.0), (9260.40, -3752.60, 22.0),
        (9464.20, -3722.40, 114.0),
    ],
    "S2": [
        (9764.42, -3750.63, 55.9), (9787.63, -3870.33, 323.4), (9762.94, -3852.01, 323.4),
        (9778.09, -3883.17, 143.4), (9718.49, -3701.76, 217.0), (9746.00, -3859.36, 143.4),
        (9792.63, -3662.46, 189.3), (9791.31, -3654.41, 9.3), (9759.51, -3673.81, 217.3),
        (9868.74, -3837.30, 234.5), (9736.99, -3680.01, 37.3), (9755.53, -3846.51, 323.4),
    ],
    "S3": [
        (9996.60, -3917.53, 67.7), (10140.04, -3654.66, 319.0), (10014.57, -3907.80, 251.7),
        (10138.29, -3666.52, 139.0), (10012.61, -3913.73, 251.7), (10003.62, -3897.60, 71.7),
    ],
    "S4": [
        (10749.26, -4178.11, 208.8), (10380.40, -3777.80, 246.4), (10664.64, -3794.62, 307.4),
        (10388.37, -3758.17, 246.4), (10375.19, -3765.62, 66.4), (10440.14, -3809.87, 252.3),
        (10328.62, -3707.39, 63.0), (10336.96, -3711.63, 243.0), (10430.14, -3806.68, 72.3),
        (10331.45, -3701.83, 63.0), (10757.32, -4173.67, 208.8), (10424.35, -3821.02, 72.3),
    ],
}

# Cycle 3 front-yard privet hedge runs: (mx, mz, yaw_deg_tangent, length, kind)  kind: "wall" | "fence"
# Every run verified: +/-0.55 m lateral & sample points off GM_ASPHALT, ground flat <= 0.16 m,
# >= 1.55 m clear of OSM footprints, >= 8 m spacing. 14 per block -> ~150 hedge runs paired with walls/fences.
HEDGE_SPOTS = {
    "N1": [
        (9126.0, -4849.4, 36.1, 5.4, "wall"), (9140.3, -4839.1, 36.1, 5.0, "fence"),
        (9131.4, -4823.2, 36.1, 5.2, "wall"), (9148.6, -4835.6, 36.1, 5.2, "fence"),
        (9138.9, -4818.5, 36.1, 5.0, "wall"), (9155.8, -4830.4, 36.1, 5.4, "fence"),
        (9145.6, -4812.8, 36.1, 5.2, "wall"), (9163.2, -4825.7, 36.1, 5.0, "fence"),
        (9224.0, -4966.0, 128.0, 5.0, "wall"), (9276.0, -5162.0, 24.0, 5.4, "fence"),
        (9392.0, -5210.0, 150.0, 5.0, "wall"), (9448.0, -5064.0, 115.0, 5.2, "fence"),
        (9238.0, -4882.0, 14.0, 5.0, "wall"), (9476.0, -4956.0, 110.0, 5.0, "fence"),
    ],
    "N2": [
        (9761.1, -5148.8, 39.7, 5.2, "wall"), (9759.0, -5136.0, 39.7, 5.0, "fence"),
        (9765.8, -5130.4, 39.7, 5.2, "wall"), (9777.4, -5137.5, 39.7, 5.0, "fence"),
        (9772.6, -5124.8, 39.7, 5.4, "wall"), (9784.2, -5131.9, 39.7, 5.0, "fence"),
        (9784.5, -5118.4, 39.7, 5.2, "wall"), (9791.3, -5112.8, 39.7, 5.0, "fence"),
        (9801.1, -5114.3, 39.7, 5.4, "wall"), (9797.7, -5106.9, 39.7, 5.0, "fence"),
        (9807.8, -5108.7, 39.7, 5.2, "wall"), (9648.0, -4962.0, 96.0, 5.0, "fence"),
        (9694.0, -4884.0, 22.0, 5.4, "wall"), (9776.0, -4772.0, 28.0, 5.0, "fence"),
    ],
    "N3": [
        (10406.3, -5287.8, 21.5, 5.0, "wall"), (10411.3, -5294.4, 21.5, 4.8, "fence"),
        (10414.5, -5284.6, 21.5, 5.0, "wall"), (10419.5, -5291.2, 21.5, 4.8, "fence"),
        (10422.7, -5281.4, 21.5, 5.0, "wall"), (10427.7, -5287.9, 21.5, 4.8, "fence"),
        (10430.9, -5278.2, 21.5, 5.0, "wall"), (10435.9, -5284.7, 21.5, 4.8, "fence"),
        (10439.3, -5275.4, 21.5, 5.0, "wall"), (10444.3, -5282.1, 21.5, 4.8, "fence"),
        (10162.0, -5212.0, 110.0, 5.2, "wall"), (10304.0, -5054.0, 34.0, 5.0, "fence"),
        (10524.0, -5248.0, 152.0, 5.4, "wall"), (10608.0, -5182.0, 24.0, 5.0, "fence"),
        (9932.4, -5272.8, 0.0, 5.4, "wall"), (9932.4, -5242.5, 0.0, 5.4, "fence"),
        (9932.4, -5212.2, 0.0, 5.4, "wall"), (9932.4, -5181.8, 0.0, 5.4, "fence"),
    ],
    "M1": [
        (9127.6, -4283.5, 20.7, 5.4, "wall"), (9149.2, -4259.8, 20.7, 5.0, "fence"),
        (9157.4, -4256.7, 20.7, 5.2, "wall"), (9206.5, -4342.0, 26.0, 5.0, "fence"),
        (9268.4, -4386.0, 114.0, 5.4, "wall"), (9302.2, -4452.0, 28.0, 5.0, "fence"),
        (9184.6, -4562.0, 122.0, 5.2, "wall"), (9246.2, -4628.0, 20.0, 5.0, "fence"),
        (9292.8, -4694.0, 146.0, 5.4, "wall"), (9136.4, -4412.0, 34.0, 5.0, "fence"),
        (9318.6, -4548.0, 108.0, 5.2, "wall"), (9172.8, -4234.0, 22.0, 5.0, "fence"),
        (9264.4, -4312.0, 128.0, 5.2, "wall"), (9208.4, -4404.8, 24.0, 5.0, "fence"),
    ],
    "M2": [
        (9349.6, -4302.2, 21.3, 5.4, "fence"), (9357.8, -4299.0, 21.3, 5.0, "wall"),
        (9366.0, -4313.8, 21.3, 5.0, "fence"), (9412.8, -4368.0, 42.0, 5.2, "wall"),
        (9488.4, -4294.0, 116.0, 5.0, "fence"), (9532.6, -4392.0, 48.0, 5.4, "wall"),
        (9462.2, -4526.0, 138.0, 5.0, "fence"), (9374.4, -4612.0, 24.0, 5.2, "wall"),
        (9428.8, -4698.0, 152.0, 5.0, "fence"), (9512.4, -4642.0, 38.0, 5.4, "wall"),
        (9558.2, -4708.0, 116.0, 5.0, "fence"), (9398.6, -4472.0, 30.0, 5.2, "wall"),
        (9568.4, -4258.0, 64.0, 5.0, "fence"), (9478.2, -4428.0, 122.0, 5.0, "wall"),
        (9361.2, -4675.8, 0.0, 5.4, "wall"), (9361.2, -4647.7, 0.0, 5.4, "fence"),
        (9361.2, -4535.3, 0.0, 5.4, "wall"), (9361.2, -4479.1, 65.0, 5.4, "wall"),
        (9361.2, -4394.7, 0.0, 5.4, "fence"), (9361.2, -4366.6, 0.0, 5.4, "wall"),
    ],
    "M3": [
        (9640.3, -4472.0, 55.1, 5.4, "fence"), (9630.9, -4460.0, 55.1, 5.0, "wall"),
        (9645.4, -4464.7, 55.1, 5.2, "fence"), (9692.8, -4552.0, 30.0, 5.0, "wall"),
        (9764.4, -4268.0, 124.0, 5.4, "fence"), (9812.6, -4388.0, 36.0, 5.0, "wall"),
        (9842.2, -4542.0, 112.0, 5.2, "fence"), (9718.4, -4672.0, 44.0, 5.0, "wall"),
        (9668.2, -4702.0, 138.0, 5.4, "fence"), (9788.6, -4582.0, 28.0, 5.0, "wall"),
        (9828.4, -4252.0, 66.0, 5.2, "fence"), (9684.6, -4632.0, 118.0, 5.0, "wall"),
        (9907.8, -4430.8, 60.1, 5.4, "wall"), (9902.4, -4437.8, 60.1, 5.0, "fence"),
        (9897.6, -4445.2, 60.1, 5.2, "wall"), (9944.2, -4628.0, 114.0, 5.0, "fence"),
    ],
    "M4": [
        (9996.4, -4502.0, 28.0, 5.4, "wall"), (10034.6, -4348.0, 136.0, 5.0, "fence"),
        (10082.2, -4592.0, 42.0, 5.2, "wall"), (10126.4, -4508.0, 120.0, 5.0, "fence"),
        (10176.8, -4258.0, 34.0, 5.4, "wall"), (10218.2, -4412.0, 108.0, 5.0, "fence"),
        (10286.4, -4528.0, 46.0, 5.2, "wall"), (10348.6, -4308.0, 130.0, 5.0, "fence"),
        (10376.2, -4652.0, 28.0, 5.0, "wall"),
    ],
    "M5": [
        (10768.8, -4464.2, 28.1, 5.4, "fence"), (10762.6, -4489.9, 28.1, 5.0, "wall"),
        (10749.4, -4474.6, 28.1, 5.0, "fence"), (10706.4, -4528.0, 118.0, 5.2, "wall"),
        (10644.2, -4388.0, 36.0, 5.0, "fence"), (10588.6, -4582.0, 142.0, 5.4, "wall"),
        (10526.4, -4284.0, 44.0, 5.0, "fence"), (10662.8, -4668.0, 22.0, 5.2, "wall"),
        (10572.4, -4422.0, 110.0, 5.0, "fence"), (10462.6, -4512.0, 38.0, 5.4, "wall"),
        (10484.2, -4218.0, 128.0, 5.0, "fence"), (10742.6, -4318.0, 52.0, 5.2, "wall"),
        (10436.1, -4675.8, 0.0, 5.4, "wall"), (10436.1, -4619.6, 0.0, 5.4, "wall"),
    ],
    "S1": [
        (9348.9, -4184.5, 20.7, 5.4, "fence"), (9366.4, -4193.5, 20.7, 5.0, "wall"),
        (9381.8, -4172.1, 20.7, 5.2, "fence"), (9390.0, -4169.0, 20.7, 5.0, "wall"),
        (9403.4, -4179.5, 20.7, 5.4, "fence"), (9411.7, -4176.4, 20.7, 5.0, "wall"),
        (9426.1, -4152.4, 20.7, 5.2, "fence"), (9434.3, -4167.9, 20.7, 5.0, "wall"),
        (9430.9, -3657.0, 278.7, 5.2, "fence"), (9415.7, -3661.5, 278.7, 5.0, "wall"),
        (9417.4, -3670.1, 297.7, 5.4, "fence"), (9433.8, -3666.4, 297.7, 5.0, "wall"),
        (9244.2, -3908.0, 124.0, 5.0, "wall"), (9292.4, -3768.0, 36.0, 5.2, "fence"),
    ],
    "S2": [
        (9948.6, -4033.3, 67.7, 5.4, "wall"), (9959.4, -4044.8, 67.7, 5.0, "fence"),
        (9944.4, -4041.0, 67.7, 5.2, "wall"), (9957.0, -4053.3, 67.7, 5.0, "fence"),
        (9941.9, -4049.5, 67.7, 5.2, "wall"), (9908.7, -4173.9, 67.7, 5.0, "fence"),
        (9874.9, -4050.1, 60.4, 5.4, "wall"), (9888.6, -4050.2, 60.4, 5.0, "fence"),
        (9893.0, -4039.4, 90.0, 5.2, "wall"), (9814.5, -3997.7, 150.7, 5.0, "fence"),
        (9794.4, -4001.9, 150.7, 5.4, "wall"), (9784.2, -3997.6, 150.7, 5.0, "fence"),
        (9789.5, -3983.7, 150.7, 5.2, "wall"), (9781.9, -3979.3, 150.7, 5.0, "fence"),
    ],
    "S3": [
        (10009.2, -3879.4, 71.7, 5.4, "wall"), (10001.7, -3895.4, 71.7, 5.0, "fence"),
        (10015.9, -3911.7, 71.7, 5.2, "wall"), (9994.3, -3916.5, 67.7, 5.0, "fence"),
        (9992.9, -3925.4, 67.7, 5.4, "wall"), (10005.4, -3932.9, 67.7, 5.0, "fence"),
        (9989.6, -3933.5, 67.7, 5.2, "wall"), (9986.2, -3941.7, 67.7, 5.0, "fence"),
        (9997.9, -3951.2, 67.7, 5.4, "wall"), (9982.9, -3949.8, 67.7, 5.0, "fence"),
        (9994.5, -3959.4, 67.7, 5.2, "wall"), (9979.5, -3958.0, 67.7, 5.0, "fence"),
        (9991.2, -3967.5, 67.7, 5.4, "wall"), (9976.2, -3966.1, 67.7, 5.0, "fence"),
    ],
    "S4": [
        (10509.0, -4150.3, 323.7, 5.4, "fence"), (10498.1, -4168.9, 323.7, 5.0, "wall"),
        (10505.2, -4174.1, 323.7, 5.2, "fence"), (10523.1, -4157.2, 323.7, 5.0, "wall"),
        (10512.3, -4179.3, 323.7, 5.4, "fence"), (10532.3, -4167.8, 318.3, 5.0, "wall"),
        (10519.6, -4185.4, 318.3, 5.2, "fence"), (10552.2, -4181.9, 318.3, 5.0, "wall"),
        (10725.1, -3880.6, 226.0, 5.4, "fence"), (10546.9, -4097.7, 303.0, 5.0, "wall"),
        (10551.7, -4105.1, 303.0, 5.2, "fence"), (10565.6, -4106.7, 317.9, 5.0, "wall"),
        (10560.1, -4116.0, 317.9, 5.4, "fence"), (10571.8, -4113.0, 317.9, 5.0, "wall"),
        (10348.6, -4114.9, 35.0, 5.4, "wall"), (10348.6, -3998.1, 0.0, 5.4, "wall"),
    ],
}


# ---------------------------------------------------------------------------
# Material registration (lean solid mats; standard THA7/Spandrel/Garage auto)
# ---------------------------------------------------------------------------
def _register_mats(sc: MapScene) -> None:
    mb = sc.mat_bank
    for name, rgb, rough, metal, spec in (
        ("SlateDarkDE", (0.15, 0.16, 0.18), 0.62, 0.08, 0.28),
        ("ChurchTrimDE", (0.36, 0.33, 0.29), 0.86, 0.0, 0.16),
        ("CrossGoldDE", (0.72, 0.56, 0.18), 0.35, 0.75, 0.40),
        ("BronzePlaqueDE", (0.42, 0.30, 0.14), 0.42, 0.68, 0.38),
        ("SolarPanelDE", (0.05, 0.09, 0.15), 0.24, 0.35, 0.55),
        ("RM_ZebraWhiteDE", (0.86, 0.86, 0.84), 0.72, 0.0, 0.20),
        ("RM_TramRailSteel", (0.14, 0.15, 0.17), 0.55, 0.55, 0.14),
        ("CanopyRedDE", (0.52, 0.07, 0.07), 0.48, 0.18, 0.34),
        ("BalconyFlowerDE", (0.28, 0.11, 0.10), 0.82, 0.0, 0.16),
        ("TrackBedDE", (0.22, 0.22, 0.23), 0.88, 0.02, 0.14),
        ("TactileYellowDE", (0.70, 0.56, 0.10), 0.78, 0.0, 0.20),
        ("PlatformConcreteDE", (0.56, 0.55, 0.53), 0.86, 0.0, 0.18),
        ("CatenaryWireDE", (0.14, 0.15, 0.17), 0.55, 0.55, 0.14),
        ("CarSilverLiteDE", (0.58, 0.60, 0.63), 0.28, 0.42, 0.42),
        ("CarWhiteLiteDE", (0.78, 0.78, 0.75), 0.30, 0.28, 0.40),
        ("CarRedLiteDE", (0.42, 0.045, 0.055), 0.28, 0.36, 0.42),
        ("CarBlueLiteDE", (0.055, 0.14, 0.32), 0.28, 0.38, 0.42),
        ("CarGraphiteLiteDE", (0.09, 0.10, 0.12), 0.30, 0.40, 0.40),
        ("CarRoofLiteDE", (0.36, 0.38, 0.41), 0.34, 0.34, 0.38),
        ("CarRimDE", (0.56, 0.58, 0.60), 0.36, 0.68, 0.42),
        ("TimberDarkDE", (0.28, 0.19, 0.12), 0.78, 0.0, 0.30),
        ("GardenWallDE", (0.52, 0.50, 0.46), 0.88, 0.0, 0.16),
        ("KVGSignGreenDE", (0.04, 0.24, 0.15), 0.46, 0.10, 0.32),
        ("LeadFlashingDE", (0.42, 0.44, 0.46), 0.42, 0.55, 0.40),
        ("HallCladdingDE", (0.84, 0.83, 0.79), 0.82, 0.0, 0.16),
        ("HallBaseDE", (0.46, 0.45, 0.42), 0.90, 0.0, 0.14),
        ("HvacUnitDE", (0.78, 0.80, 0.82), 0.40, 0.35, 0.35),
        ("YardPanelDE", (0.93, 0.93, 0.91), 0.55, 0.05, 0.28),
        ("ContainerBlueDE", (0.09, 0.26, 0.42), 0.68, 0.18, 0.24),
        ("ContainerRustDE", (0.42, 0.20, 0.10), 0.78, 0.12, 0.20),
    ):
        mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)


# ---------------------------------------------------------------------------
# Polygon helpers
# ---------------------------------------------------------------------------
def _poly_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def _poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _ensure_ccw(pts):
    if _poly_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def _clean_poly(pts, eps=0.25, max_pts=9):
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


def _clip_poly_rect(poly, xmin, xmax, zmin, zmax):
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
    clean = []
    for p in pts:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.12:
            clean.append(p)
    if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) <= 0.12:
        clean.pop()
    return clean


def _poly_clear_of_asphalt(sc, pts, pad=0.62, interior_grid=4):
    """Verify all polygon edges (+outward pad) and interior grid samples are strictly off GM_ASPHALT."""
    n = len(pts)
    if n < 3:
        return False
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    cx0, cz0 = _poly_centroid(pts)

    def point_in_poly(px, pz):
        inside = False
        j = n - 1
        for i in range(n):
            xi, zi = pts[i]
            xj, zj = pts[j]
            if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / (zj - zi + 1e-12) + xi):
                inside = not inside
            j = i
        return inside

    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        dl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / dl, dx / dl
        ns = max(1, int(math.ceil(dl / 1.0)))
        for k in range(ns + 1):
            t = k / float(ns)
            ex, ez = a[0] + dx * t, a[1] + dz * t
            if (sc.is_asphalt(ex, ez)
                    or sc.is_asphalt(ex + nx * pad, ez + nz * pad)
                    or sc.is_asphalt(ex - nx * pad, ez - nz * pad)):
                return False
    try:
        _, metrics = kbk.oriented_rect_from_poly(pts)
        ca, sa = math.cos(metrics["yaw_rad"]), math.sin(metrics["yaw_rad"])
        for su in (-0.43, -0.21, 0.0, 0.21, 0.43):
            for sv in (-0.43, 0.0, 0.43):
                wx = metrics["cx"] + su * metrics["length"] * ca - sv * metrics["width"] * sa
                wz = metrics["cz"] + su * metrics["length"] * sa + sv * metrics["width"] * ca
                if sc.is_asphalt(wx, wz):
                    return False
        # Longest-edge OBB (mapkit collision box check 3x3)
        best = None
        for i in range(n):
            dx = pts[(i + 1) % n][0] - pts[i][0]
            dz = pts[(i + 1) % n][1] - pts[i][1]
            L = math.hypot(dx, dz)
            if L < 1e-4:
                continue
            ux, uz = dx / L, dz / L
            vx, vz = -uz, ux
            pu = [p[0] * ux + p[1] * uz for p in pts]
            pv = [p[0] * vx + p[1] * vz for p in pts]
            u0, u1, v0, v1 = min(pu), max(pu), min(pv), max(pv)
            area = (u1 - u0) * (v1 - v0)
            if best is None or area < best[0]:
                best = (area, (u0 + u1) * 0.5, (v0 + v1) * 0.5, u1 - u0, v1 - v0, ux, uz, vx, vz)
        if best is not None:
            _, cu, cv, lu, lv, ux, uz, vx, vz = best
            ocx = cu * ux + cv * vx
            ocz = cu * uz + cv * vz
            for su in (-0.42, -0.21, 0.0, 0.21, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = ocx + su * lu * ux + sv * lv * vx
                    wz = ocz + su * lu * uz + sv * lv * vz
                    if sc.is_asphalt(wx, wz):
                        return False
        for su in (-0.52, 0.52):
            for sv in (-0.52, 0.52):
                wx = metrics["cx"] + su * metrics["length"] * ca - sv * metrics["width"] * sa
                wz = metrics["cz"] + su * metrics["length"] * sa + sv * metrics["width"] * ca
                if sc.is_asphalt(wx, wz):
                    return False
    except Exception:
        pass
    for ix in range(interior_grid):
        for iz in range(interior_grid):
            px = x0 + (x1 - x0) * (ix + 0.5) / interior_grid
            pz = z0 + (z1 - z0) * (iz + 0.5) / interior_grid
            if point_in_poly(px, pz) and sc.is_asphalt(px, pz):
                return False
    return not sc.is_asphalt(cx0, cz0)


def _safe_footprints(sc, poly, bounds, min_area=18.0, pad=0.95):
    """Return list of CCW footprints clipped to bounds and strictly clear of asphalt by `pad`."""
    x0b, x1b, z0b, z1b = bounds
    raw = _clean_poly(poly, eps=0.25, max_pts=24)
    raw = _clip_poly_rect(raw, x0b + 0.30, x1b - 0.30, z0b + 0.30, z1b - 0.30)
    if len(raw) < 3:
        return []

    def try_clean(cl, pad_m, max_p=8):
        cl2 = _clean_poly(cl, eps=0.25, max_pts=max_p)
        if len(cl2) < 3 or abs(_poly_area(cl2)) < min_area:
            return None
        pts = _ensure_ccw(cl2)
        cx0, cz0 = _poly_centroid(pts)
        for fac in (1.0, 0.97, 0.93, 0.88, 0.83, 0.77, 0.70, 0.62, 0.54, 0.46, 0.38, 0.32):
            test = [(cx0 + (p[0] - cx0) * fac, cz0 + (p[1] - cz0) * fac) for p in pts]
            if abs(_poly_area(test)) < min_area:
                return None
            if _poly_clear_of_asphalt(sc, test, pad=pad_m):
                return test
        return None

    full = try_clean(raw, pad, max_p=8)
    if full is not None:
        return [full]

    # Large concave building straddling interior lanes: split into two wings
    xs = [p[0] for p in raw]
    zs = [p[1] for p in raw]
    mx = 0.5 * (min(xs) + max(xs))
    mz = 0.5 * (min(zs) + max(zs))
    cand_pieces = []
    for (xa, xb, za, zb) in (
        (min(xs) - 0.1, mx, min(zs) - 0.1, mz),
        (mx, max(xs) + 0.1, min(zs) - 0.1, mz),
        (min(xs) - 0.1, mx, mz, max(zs) + 0.1),
        (mx, max(xs) + 0.1, mz, max(zs) + 0.1),
        (min(xs) - 0.1, max(xs) + 0.1, min(zs) - 0.1, mz),
        (min(xs) - 0.1, max(xs) + 0.1, mz, max(zs) + 0.1),
        (min(xs) - 0.1, mx, min(zs) - 0.1, max(zs) + 0.1),
        (mx, max(xs) + 0.1, min(zs) - 0.1, max(zs) + 0.1),
    ):
        cl = _clip_poly_rect(raw, xa, xb, za, zb)
        if len(cl) >= 3 and abs(_poly_area(cl)) >= min_area:
            cand_pieces.append((abs(_poly_area(cl)), cl))
    cand_pieces.sort(key=lambda t: -t[0])
    out = []
    for _, cl in cand_pieces:
        t = try_clean(cl, pad, max_p=8)
        if t is None:
            continue
        tc = _poly_centroid(t)
        if any(math.hypot(tc[0] - _poly_centroid(o)[0], tc[1] - _poly_centroid(o)[1]) < 4.2 for o in out):
            continue
        out.append(t)
        if len(out) >= 2:
            break
    return out


def _obb_rect_footprint(sc, fp_poly, bounds, min_area=18.0, pad=0.72):
    """Convert an irregular small-footprint polygon into a clean 4-corner OBB rectangle clear of asphalt."""
    try:
        corners, _ = kbk.oriented_rect_from_poly(fp_poly)
    except Exception:
        return None
    cx = sum(p[0] for p in corners) / 4.0
    cz = sum(p[1] for p in corners) / 4.0
    x0b, x1b, z0b, z1b = bounds
    cur = list(corners)
    for fac in (1.0, 0.94, 0.88, 0.82, 0.76, 0.70, 0.64, 0.58, 0.50, 0.42):
        cand = []
        for p in cur:
            px = cx + (p[0] - cx) * fac
            pz = cz + (p[1] - cz) * fac
            px = max(x0b + 0.35, min(x1b - 0.35, px))
            pz = max(z0b + 0.35, min(z1b - 0.35, pz))
            cand.append((px, pz))
        if abs(_poly_area(cand)) < min_area:
            return None
        if _poly_clear_of_asphalt(sc, cand, pad=pad, interior_grid=3):
            return _ensure_ccw(cand)
    return None


# ---------------------------------------------------------------------------
# Normal-aware quad helper & facade details
# ---------------------------------------------------------------------------
def _emit_quad_oriented(sc, pts_world, mat, out_local, uv_scale=None, uv_rect=None, double_sided=False):
    l_pts = [sc.to_local(*p) for p in pts_world]
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    if cnx * out_local[0] + cny * out_local[1] + cnz * out_local[2] < 0.0:
        l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        sc.mesh.add_face(idxs, mat, uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=False)
    else:
        # Compute world-scaled UVs (bypass local-axis auto UV so text never mirrors)
        p0, p1, p2, p3 = pts_world
        sc_m = float(uv_scale) if uv_scale is not None else (1.0 / sc.mesh.uv_meters)
        du = math.hypot(p1[0] - p0[0], p1[2] - p0[2]) * sc_m
        dv = math.hypot(p3[0] - p0[0], p3[2] - p0[2]) * sc_m
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)], smooth=False)
    if double_sided:
        l_pts2 = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
        if uv_rect is not None:
            u0, v0, u1, v1 = uv_rect
            idxs = [sc.mesh.add_vert(*p) for p in l_pts2]
            sc.mesh.add_face(idxs, mat, uvs=[(u1, v0), (u0, v0), (u0, v1), (u1, v1)], smooth=False)
        else:
            p0, p1, p2, p3 = pts_world
            sc_m = float(uv_scale) if uv_scale is not None else (1.0 / sc.mesh.uv_meters)
            du = math.hypot(p1[0] - p0[0], p1[2] - p0[2]) * sc_m
            dv = math.hypot(p3[0] - p0[0], p3[2] - p0[2]) * sc_m
            idxs = [sc.mesh.add_vert(*p) for p in l_pts2]
            sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)], smooth=False)


def _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style="simple"):
    """Tier-A 3D German window: THA7 glass pane + projecting sill + frame strips (~20-24 verts)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    out_l = (nx, -nz, 0.0)

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        pts = [pt(ua, ya, d), pt(ub, ya, d), pt(ub, yb, d), pt(ua, yb, d)]
        _emit_quad_oriented(sc, pts, mat, out_l, uv_rect=uv)

    quad(u0, u1, y0, y1, 0.028, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    if style == "simple":
        quad(u0 - 0.06, u1 + 0.06, y0 - 0.10, y0, 0.11, frame_mat)
        quad(u0, u1, y1, y1 + 0.07, 0.07, frame_mat)
        quad(u0 - 0.06, u0, y0, y1, 0.07, frame_mat)
        quad(u1, u1 + 0.06, y0, y1, 0.07, frame_mat)
        return
    fw, fd = 0.085, 0.07
    quad(u0, u0 + fw, y0, y1, fd, frame_mat)
    quad(u1 - fw, u1, y0, y1, fd, frame_mat)
    quad(u0, u1, y1 - fw, y1, fd, frame_mat)
    quad(u0, u1, y0, y0 + fw, fd, frame_mat)
    if style != "casement":
        quad(uc - 0.032, uc + 0.032, y0 + fw, y1 - fw, 0.06, frame_mat)
    if style == "raffstore":
        quad(u0 + fw, u1 - fw, y1 - wh * 0.26, y1 - fw, 0.045, "RedSteelDE")
        quad(u0 - 0.05, u1 + 0.05, y1 + 0.02, y1 + 0.16, fd + 0.02, "RedSteelDE")
    quad(u0 - 0.06, u1 + 0.06, y0 - 0.11, y0 - 0.08, 0.13, frame_mat)


def _emit_lod_window(sc, fr, uc, wy0, ww, wh, frame_mat):
    """Ultra-lean 2-quad facade window for LOD background houses: frame backing + THA7 glass (8 verts)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    out_l = (nx, -nz, 0.0)

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    _emit_quad_oriented(sc, [pt(u0 - 0.075, y0 - 0.070, 0.018), pt(u1 + 0.075, y0 - 0.070, 0.018),
                             pt(u1 + 0.075, y1 + 0.075, 0.018), pt(u0 - 0.075, y1 + 0.075, 0.018)],
                        frame_mat, out_l, uv_scale=0.5)
    _emit_quad_oriented(sc, [pt(u0, y0, 0.032), pt(u1, y0, 0.032),
                             pt(u1, y1, 0.032), pt(u0, y1, 0.032)],
                        "THA7WindowAtlasDE", out_l, uv_rect=(0.05, 0.05, 0.45, 0.95))


def _emit_compact_window(sc, fr, uc, wy0, ww, wh, frame_mat, mullion=False):
    """Tier-B lean German window: frame backing + glass pane + projecting sill (+optional mullion) = 12-16 verts."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    out_l = (nx, -nz, 0.0)

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv_rect=None, uv_scale=None):
        pts = [pt(ua, ya, d), pt(ub, ya, d), pt(ub, yb, d), pt(ua, yb, d)]
        _emit_quad_oriented(sc, pts, mat, out_l, uv_scale=uv_scale, uv_rect=uv_rect)

    quad(u0 - 0.075, u1 + 0.075, y0 - 0.070, y1 + 0.075, 0.016, frame_mat, uv_scale=0.5)
    quad(u0, u1, y0, y1, 0.030, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    quad(u0 - 0.09, u1 + 0.09, y0 - 0.115, y0 - 0.070, 0.095, frame_mat, uv_scale=0.5)
    if mullion:
        quad(uc - 0.028, uc + 0.028, y0, y1, 0.042, frame_mat, uv_scale=0.5)


def _emit_balcony_band(sc, fr, u0, u1, y0, depth=1.12, rail_h=0.98,
                       slab_mat="concrete_conc", rail_mat="DarkMetalFrameDE",
                       accent_mat="RedSteelDE", bays=2, with_flowers=True):
    """Lean 3D continuous balcony band on a facade (slab + dark infill + handrail + dividers + flowers)."""
    if u1 - u0 < 2.2 or depth < 0.6:
        return
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    out_l = (nx, -nz, 0.0)
    up_l = (0.0, 0.0, 1.0)
    dn_l = (0.0, 0.0, -1.0)

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(pts_w, mat, out, uv_scale=0.5, dbl=False):
        _emit_quad_oriented(sc, pts_w, mat, out, uv_scale=uv_scale, double_sided=dbl)

    quad([pt(u0, y0, 0.02), pt(u1, y0, 0.02), pt(u1, y0, depth), pt(u0, y0, depth)],
         slab_mat, up_l, uv_scale=0.4)
    quad([pt(u0, y0 - 0.14, 0.02), pt(u1, y0 - 0.14, 0.02), pt(u1, y0 - 0.14, depth), pt(u0, y0 - 0.14, depth)],
         slab_mat, dn_l, uv_scale=0.4)
    quad([pt(u0, y0 - 0.14, depth), pt(u1, y0 - 0.14, depth), pt(u1, y0, depth), pt(u0, y0, depth)],
         slab_mat, out_l, uv_scale=0.4)
    quad([pt(u0, y0, depth), pt(u1, y0, depth), pt(u1, y0 + 0.28, depth), pt(u0, y0 + 0.28, depth)],
         slab_mat, out_l, uv_scale=0.5)
    quad([pt(u0, y0 + 0.28, depth - 0.03), pt(u1, y0 + 0.28, depth - 0.03),
          pt(u1, y0 + rail_h - 0.08, depth - 0.03), pt(u0, y0 + rail_h - 0.08, depth - 0.03)],
         rail_mat, out_l, uv_scale=0.7)
    quad([pt(u0, y0 + rail_h - 0.10, depth + 0.02), pt(u1, y0 + rail_h - 0.10, depth + 0.02),
          pt(u1, y0 + rail_h, depth + 0.02), pt(u0, y0 + rail_h, depth + 0.02)],
         "WhiteFrameDE", out_l, uv_scale=0.5)
    for u_end, sgn in ((u0, -1.0), (u1, 1.0)):
        side_n = (ux * sgn, -uz * sgn, 0.0)
        quad([pt(u_end, y0, 0.02), pt(u_end, y0, depth), pt(u_end, y0 + rail_h, depth), pt(u_end, y0 + rail_h, 0.02)],
             rail_mat, side_n, uv_scale=0.7)
    nb = max(1, min(4, int(bays)))
    for k in range(1, nb):
        uk = u0 + (u1 - u0) * k / float(nb)
        quad([pt(uk - 0.09, y0, depth - 0.02), pt(uk + 0.09, y0, depth - 0.02),
              pt(uk + 0.09, y0 + rail_h, depth - 0.02), pt(uk - 0.09, y0 + rail_h, depth - 0.02)],
             "WhiteFrameDE", out_l, uv_scale=0.5)
    if with_flowers and (u1 - u0) > 6.0:
        quad([pt(u0 + 0.6, y0 + 0.44, depth + 0.09), pt(u1 - 0.6, y0 + 0.44, depth + 0.09),
              pt(u1 - 0.6, y0 + 0.62, depth + 0.09), pt(u0 + 0.6, y0 + 0.62, depth + 0.09)],
             accent_mat, out_l, uv_scale=0.5)


def _emit_slab_upper_windows(sc, fr, u0, u1, bay_u_list, fy0, rail_h=0.98, floor_h=2.86):
    """Cycle 3: bright-backed French-door/fenestration rhythm above continuous balcony railings.
    White frame backing plate + THA7 glass pane reaching from behind the railing up to fy0+2.28 (8 verts/bay)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    out_l = (nx, -nz, 0.0)

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    wh = min(2.22, floor_h - 0.42)
    y0 = fy0 + 0.10
    y1 = min(fy0 + wh, fy0 + floor_h - 0.30)
    if y1 - y0 < 1.2:
        return
    for uc in bay_u_list:
        ww = 1.42
        ua, ub = max(u0 + 0.35, uc - ww * 0.5), min(u1 - 0.35, uc + ww * 0.5)
        if ub - ua < 0.7:
            continue
        # Bright white frame backing plate (+0.022), slightly wider than glass -> crisp contrast above rail
        _emit_quad_oriented(sc, [pt(ua - 0.10, y0 - 0.04, 0.022), pt(ub + 0.10, y0 - 0.04, 0.022),
                                 pt(ub + 0.10, y1 + 0.10, 0.022), pt(ua - 0.10, y1 + 0.10, 0.022)],
                            "WhiteFrameDE", out_l, uv_scale=0.5)
        # Glass pane (+0.036)
        _emit_quad_oriented(sc, [pt(ua, y0, 0.036), pt(ub, y0, 0.036),
                                 pt(ub, y1, 0.036), pt(ua, y1, 0.036)],
                            "THA7WindowAtlasDE", out_l, uv_rect=(0.05, 0.05, 0.45, 0.95))
        # Central mullion bar
        um = 0.5 * (ua + ub)
        _emit_quad_oriented(sc, [pt(um - 0.035, y0, 0.048), pt(um + 0.035, y0, 0.048),
                                 pt(um + 0.035, y1, 0.048), pt(um - 0.035, y1, 0.048)],
                            "WhiteFrameDE", out_l, uv_scale=0.5)


def _emit_slab_stairwell(sc, fr, uc, gmin, plinth_top, eave_y, floor_h, floors, width=2.35, frame_mat="WhiteFrameDE"):
    """Cycle 3: lean glazed stairwell bay articulated on a slab end/secondary facade.
    Continuous tall glass strip (THA7) + white frame side piers + floor spandrel bands + roof parapet cap."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]
    out_l = (nx, -nz, 0.0)
    ua = max(0.4, uc - width * 0.5)
    ub = min(L - 0.4, uc + width * 0.5)
    if ub - ua < 1.3:
        return
    y0 = plinth_top - 0.15
    y1 = eave_y - 0.05

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # Glass strip (slightly proud of wall)
    _emit_quad_oriented(sc, [pt(ua, y0, 0.055), pt(ub, y0, 0.055), pt(ub, y1, 0.055), pt(ua, y1, 0.055)],
                        "THA7WindowAtlasDE", out_l, uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Side piers + head sill (white)
    for ua_, ub_ in ((ua - 0.14, ua), (ub, ub + 0.14)):
        _emit_quad_oriented(sc, [pt(ua_, y0 - 0.1, 0.085), pt(ub_, y0 - 0.1, 0.085),
                                 pt(ub_, y1 + 0.12, 0.085), pt(ua_, y1 + 0.12, 0.085)],
                            frame_mat, out_l, uv_scale=0.5)
    _emit_quad_oriented(sc, [pt(ua - 0.14, y1, 0.085), pt(ub + 0.14, y1, 0.085),
                             pt(ub + 0.14, y1 + 0.16, 0.085), pt(ua - 0.14, y1 + 0.16, 0.085)],
                        frame_mat, out_l, uv_scale=0.5)
    # Horizontal floor spandrel bands + center mullion
    um = 0.5 * (ua + ub)
    for fl in range(0, floors + 1):
        yf = plinth_top + fl * floor_h - 0.12
        if yf < y0 + 0.1 or yf > y1 - 0.1:
            continue
        _emit_quad_oriented(sc, [pt(ua, yf, 0.075), pt(ub, yf, 0.075),
                                 pt(ub, yf + 0.26, 0.075), pt(ua, yf + 0.26, 0.075)],
                            "PlatformConcreteDE", out_l, uv_scale=0.5)
    _emit_quad_oriented(sc, [pt(um - 0.045, y0, 0.075), pt(um + 0.045, y0, 0.075),
                             pt(um + 0.045, y1, 0.075), pt(um - 0.045, y1, 0.075)],
                        frame_mat, out_l, uv_scale=0.5)
    # Small concrete entry hood over stairwell ground door
    _emit_quad_oriented(sc, [pt(ua - 0.25, plinth_top + 0.15, 0.95), pt(ub + 0.25, plinth_top + 0.15, 0.95),
                             pt(ub + 0.25, plinth_top + 0.34, 0.95), pt(ua - 0.25, plinth_top + 0.34, 0.95)],
                        "concrete_conc", (0.0, 0.0, 1.0), uv_scale=0.4)
    # Entry door under stairwell glass (dark leaf)
    _emit_quad_oriented(sc, [pt(um - 0.55, plinth_top + 0.02, 0.09), pt(um + 0.55, plinth_top + 0.02, 0.09),
                             pt(um + 0.55, plinth_top + 2.12, 0.09), pt(um - 0.55, plinth_top + 2.12, 0.09)],
                        "plinth_dark_de", out_l, uv_scale=0.6)


def _emit_slab_loggia(sc, fr, u0, u1, fy0, depth=1.05, rail_h=0.98, floors_dark_mat="DarkMetalFrameDE"):
    """Cycle 3: recessed loggia shadow box on a secondary facade: darker inset opening with concrete frame,
    half-height wall + railing, giving deep articulation beside the continuous balconies."""
    if u1 - u0 < 2.4 or depth < 0.65:
        return
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    out_l = (nx, -nz, 0.0)

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # Dark recessed back plane (simulates deep open loggia cut)
    _emit_quad_oriented(sc, [pt(u0 + 0.15, fy0 + 0.05, 0.028), pt(u1 - 0.15, fy0 + 0.05, 0.028),
                             pt(u1 - 0.15, fy0 + 2.30, 0.028), pt(u0 + 0.15, fy0 + 2.30, 0.028)],
                        floors_dark_mat, out_l, uv_scale=0.45)
    # White top lintel + side reveals
    _emit_quad_oriented(sc, [pt(u0, fy0 + 2.28, 0.06), pt(u1, fy0 + 2.28, 0.06),
                             pt(u1, fy0 + 2.46, 0.06), pt(u0, fy0 + 2.46, 0.06)],
                        "WhiteFrameDE", out_l, uv_scale=0.5)
    # Projecting loggia slab + outer half-parapet wall + handrail
    _emit_quad_oriented(sc, [pt(u0, fy0, 0.02), pt(u1, fy0, 0.02), pt(u1, fy0, depth), pt(u0, fy0, depth)],
                        "concrete_conc", (0.0, 0.0, 1.0), uv_scale=0.4)
    _emit_quad_oriented(sc, [pt(u0, fy0 - 0.14, 0.02), pt(u1, fy0 - 0.14, 0.02),
                             pt(u1, fy0 - 0.14, depth), pt(u0, fy0 - 0.14, depth)],
                        "concrete_conc", (0.0, 0.0, -1.0), uv_scale=0.4)
    _emit_quad_oriented(sc, [pt(u0, fy0 - 0.14, depth), pt(u1, fy0 - 0.14, depth),
                             pt(u1, fy0, depth), pt(u0, fy0, depth)],
                        "concrete_conc", out_l, uv_scale=0.4)
    # Half-height masonry parapet + open-rail above
    _emit_quad_oriented(sc, [pt(u0, fy0, depth), pt(u1, fy0, depth),
                             pt(u1, fy0 + 0.52, depth), pt(u0, fy0 + 0.52, depth)],
                        "PlatformConcreteDE", out_l, uv_scale=0.45)
    _emit_quad_oriented(sc, [pt(u0, fy0 + 0.52, depth - 0.03), pt(u1, fy0 + 0.52, depth - 0.03),
                             pt(u1, fy0 + rail_h - 0.08, depth - 0.03), pt(u0, fy0 + rail_h - 0.08, depth - 0.03)],
                        "DarkMetalFrameDE", out_l, uv_scale=0.65)
    _emit_quad_oriented(sc, [pt(u0, fy0 + rail_h - 0.10, depth + 0.02), pt(u1, fy0 + rail_h - 0.10, depth + 0.02),
                             pt(u1, fy0 + rail_h, depth + 0.02), pt(u0, fy0 + rail_h, depth + 0.02)],
                        "WhiteFrameDE", out_l, uv_scale=0.5)
    # Return sides
    for u_end, sgn in ((u0, -1.0), (u1, 1.0)):
        side_n = (ux * sgn, -uz * sgn, 0.0)
        _emit_quad_oriented(sc, [pt(u_end, fy0, 0.02), pt(u_end, fy0, depth),
                                 pt(u_end, fy0 + rail_h, depth), pt(u_end, fy0 + rail_h, 0.02)],
                            "PlatformConcreteDE", side_n, uv_scale=0.5)


def _emit_loading_door(sc, fr, uc, wy0, ww=3.4, wh=3.1, frame_mat="plinth_dark_de"):
    """Roll-up steel commercial/industrial loading door using GarageDoorSteelDE."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    out_l = (nx, -nz, 0.0)

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv_rect=(0.0, 0.0, 1.0, 1.0), uv_scale=None):
        pts = [pt(ua, ya, d), pt(ub, ya, d), pt(ub, yb, d), pt(ua, yb, d)]
        _emit_quad_oriented(sc, pts, mat, out_l, uv_scale=uv_scale, uv_rect=uv_rect)

    quad(u0 - 0.18, u1 + 0.18, y0 - 0.02, y1 + 0.22, 0.035, frame_mat, uv_scale=0.5)
    quad(u0, u1, y0, y1, 0.060, "GarageDoorSteelDE", uv_rect=(0.0, 0.0, 1.0, 1.0))
    quad(u0 - 0.1, u1 + 0.1, y1 + 0.22, y1 + 0.32, 0.11, "DarkMetalFrameDE", uv_scale=0.5)


def _emit_door(sc, fr, uc, floor_h, frame_mat="DarkMetalFrameDE"):
    """Lean 3D entrance door: dark plinth leaf + jambs + shallow projecting canopy (~20 verts)."""
    ww, wh = 1.12, min(2.18, floor_h - 0.62)
    if wh < 1.4:
        return
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0 = 0.66
    y1 = y0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    out_l = (nx, -nz, 0.0)

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv_scale=0.5):
        pts = [pt(ua, ya, d), pt(ub, ya, d), pt(ub, yb, d), pt(ua, yb, d)]
        _emit_quad_oriented(sc, pts, mat, out_l, uv_scale=uv_scale)

    quad(u0, u1, y0, y1, 0.06, "plinth_dark_de")
    quad(u0 - 0.10, u0, y0, y1 + 0.10, 0.10, frame_mat)
    quad(u1, u1 + 0.10, y0, y1 + 0.10, 0.10, frame_mat)
    quad(u0, u1, y1, y1 + 0.11, 0.10, frame_mat)
    quad(u0 - 0.24, u1 + 0.24, y1 + 0.14, y1 + 0.24, 0.36, frame_mat)


def _emit_fascia_band(sc, fr, u0, u1, y0, h=0.62, mat="SpandrelPanelDE"):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    out_l = (nx, -nz, 0.0)

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    pts = [pt(u0, y0, 0.085), pt(u1, y0, 0.085), pt(u1, y0 + h, 0.085), pt(u0, y0 + h, 0.085)]
    _emit_quad_oriented(sc, pts, mat, out_l, uv_scale=0.5)


def _emit_wall_hvac(sc, fr, u, y, w=1.32, h=0.86, depth=0.44, mat="HvacUnitDE", dark="DarkMetalFrameDE"):
    """Cycle 10/11: wall-mounted HVAC condenser box (~32 verts): 5-face bright galvanised cabinet
    (front/top/bottom/2 cheeks, back against wall) + dark louver grille plate + 2 slats. Verifies the
    protruding front corners are strictly off GM_ASPHALT (road_hits guard). Returns True on success."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    out_l = (nx, -nz, 0.0)
    up_l = (0.0, 0.0, 1.0)
    dn_l = (0.0, 0.0, -1.0)
    u0, u1 = u - w * 0.5, u + w * 0.5
    y0, y1 = y - h * 0.5, y + h * 0.5
    d0, d1 = 0.08, 0.08 + depth

    def pt(uu, yy, dd):
        return (p0x + ux * uu + nx * dd, yy, p0z + uz * uu + nz * dd)

    for uu in (u0, u, u1):
        qx, _, qz = pt(uu, y, d1 + 0.20)
        if sc.is_asphalt(qx, qz):
            return False
    # cabinet faces
    _emit_quad_oriented(sc, [pt(u0, y0, d1), pt(u1, y0, d1), pt(u1, y1, d1), pt(u0, y1, d1)], mat, out_l, uv_scale=0.55)
    _emit_quad_oriented(sc, [pt(u0, y1, d0), pt(u1, y1, d0), pt(u1, y1, d1), pt(u0, y1, d1)], mat, up_l, uv_scale=0.55)
    _emit_quad_oriented(sc, [pt(u0, y0, d0), pt(u1, y0, d0), pt(u1, y0, d1), pt(u0, y0, d1)], dark, dn_l, uv_scale=0.55)
    _emit_quad_oriented(sc, [pt(u0, y0, d0), pt(u0, y0, d1), pt(u0, y1, d1), pt(u0, y1, d0)], mat, (-ux, uz, 0.0), uv_scale=0.55)
    _emit_quad_oriented(sc, [pt(u1, y0, d0), pt(u1, y0, d1), pt(u1, y1, d1), pt(u1, y1, d0)], mat, (ux, -uz, 0.0), uv_scale=0.55)
    # dark louver grille plate + 2 light slats
    gw, gh = w * 0.72, h * 0.58
    _emit_quad_oriented(sc, [pt(u - gw * 0.5, y - gh * 0.5, d1 + 0.015), pt(u + gw * 0.5, y - gh * 0.5, d1 + 0.015),
                             pt(u + gw * 0.5, y + gh * 0.5, d1 + 0.015), pt(u - gw * 0.5, y + gh * 0.5, d1 + 0.015)],
                        dark, out_l, uv_scale=0.55)
    for k_s in (0.18, 0.62):
        ys = y - gh * 0.5 + gh * k_s
        _emit_quad_oriented(sc, [pt(u - gw * 0.5, ys, d1 + 0.035), pt(u + gw * 0.5, ys, d1 + 0.035),
                                 pt(u + gw * 0.5, ys + 0.07, d1 + 0.035), pt(u - gw * 0.5, ys + 0.07, d1 + 0.035)],
                            mat, out_l, uv_scale=0.55)
    return True


def _add_box_rot(sc, cx, cy, cz, sx, sy, sz, yaw_rad, mat, uv_scale=None):
    """Oriented box. yaw_rad follows mapkit convention: local +X maps to world (cos y, -sin y),
    local +Y (Blender) maps to world south (+z). To align local +X with world direction (dx,dz), pass atan2(-dz, dx)."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2l(lx, ly, lz):
        wx = cx + lx * c + lz * s
        wz = cz - lx * s + lz * c
        return sc.to_local(wx, cy + ly, wz)

    b0 = w2l(-hx, -hy, -hz)
    b1 = w2l(hx, -hy, -hz)
    b2 = w2l(hx, -hy, hz)
    b3 = w2l(-hx, -hy, hz)
    t0 = w2l(-hx, hy, -hz)
    t1 = w2l(hx, hy, -hz)
    t2 = w2l(hx, hy, hz)
    t3 = w2l(-hx, hy, hz)
    # Custom UVs scaled in world meters so textures never stretch along rotated axes
    u0 = float(uv_scale) if uv_scale is not None else (1.0 / sc.mesh.uv_meters)
    du_x, du_z, dv_y = sx * u0, sz * u0, sy * u0

    def q(p0, p1, p2, p3, uw, vh):
        idxs = [sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (uw, 0.0), (uw, vh), (0.0, vh)], smooth=False)

    q(t0, t1, t2, t3, du_x, du_z)
    q(b3, b2, b1, b0, du_x, du_z)
    q(b0, b1, t1, t0, du_x, dv_y)
    q(b1, b2, t2, t1, du_z, dv_y)
    q(b2, b3, t3, t2, du_x, dv_y)
    q(b3, b0, t0, t3, du_z, dv_y)


def _add_world_box(sc, x0, y0, z0, x1, y1, z1, mat, uv_scale=None):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = sc.anchor_x, sc.anchor_y, sc.anchor_z
    sc.mesh.add_box_world((x0 - ax, -(z1 - az), y0 - ay), (x1 - ax, -(z0 - az), y1 - ay), mat, uv_scale=uv_scale)


def _tile_clear(sc, x0, x1, z0, z1):
    for ix in range(3):
        for iz in range(3):
            px = x0 + (x1 - x0) * (ix + 0.5) / 3.0
            pz = z0 + (z1 - z0) * (iz + 0.5) / 3.0
            if sc.is_asphalt(px, pz):
                return False
    for px in (x0, 0.5 * (x0 + x1), x1):
        for pz in (z0, 0.5 * (z0 + z1), z1):
            if sc.is_asphalt(px, pz):
                return False
    return True


def _add_terrain_surface(sc, bounds, xa, xb, za, zb, nx=2, nz=2, mat="grass", lift=0.035):
    x0b, x1b, z0b, z1b = bounds
    xa, xb = max(x0b + 0.5, xa), min(x1b - 0.5, xb)
    za, zb = max(z0b + 0.5, za), min(z1b - 0.5, zb)
    if xb - xa < 4.0 or zb - za < 4.0:
        return
    dx, dz = (xb - xa) / nx, (zb - za) / nz
    for ix in range(nx):
        for iz in range(nz):
            x0, x1 = xa + ix * dx, xa + (ix + 1) * dx
            z0, z1 = za + iz * dz, za + (iz + 1) * dz
            if not _tile_clear(sc, x0, x1, z0, z1):
                continue
            p00 = sc.to_local(x0, sc.ground_y(x0, z0) + lift, z0)
            p10 = sc.to_local(x1, sc.ground_y(x1, z0) + lift, z0)
            p11 = sc.to_local(x1, sc.ground_y(x1, z1) + lift, z1)
            p01 = sc.to_local(x0, sc.ground_y(x0, z1) + lift, z1)
            sc.mesh.add_quad_auto_uv(p00, p01, p11, p10, mat, uv_scale=0.25, force_up=True)


# ---------------------------------------------------------------------------
# Safe placement helpers
# ---------------------------------------------------------------------------
def _in_any_poly(px, pz, polys, margin=1.5):
    for poly in polys:
        n = len(poly)
        if n < 3:
            continue
        xs = [p[0] for p in poly]
        zs = [p[1] for p in poly]
        if not (min(xs) - margin <= px <= max(xs) + margin and min(zs) - margin <= pz <= max(zs) + margin):
            continue
        inside = False
        j = n - 1
        for i in range(n):
            xi, zi = poly[i]
            xj, zj = poly[j]
            if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / (zj - zi + 1e-12) + xi):
                inside = not inside
            dx, dz = xi - xj, zi - zj
            L2 = dx * dx + dz * dz
            if L2 > 1e-9:
                t = max(0.0, min(1.0, ((px - xj) * dx + (pz - zj) * dz) / L2))
                if math.hypot(px - (xj + dx * t), pz - (zj + dz * t)) < margin:
                    return True
            j = i
        if inside:
            return True
    return False


def _spot_clear(sc, cx, cz, bounds, pad_off=1.0, radius_check=1.4, polys=None, bld_margin=1.6):
    x0, x1, z0, z1 = bounds
    if not (x0 + pad_off + radius_check < cx < x1 - pad_off - radius_check and
            z0 + pad_off + radius_check < cz < z1 - pad_off - radius_check):
        return False
    for r in (0.0, radius_check * 0.55, radius_check):
        for a in range(8):
            if sc.is_asphalt(cx + r * math.cos(a * math.pi / 4.0), cz + r * math.sin(a * math.pi / 4.0)):
                return False
    if polys and _in_any_poly(cx, cz, polys, margin=bld_margin):
        return False
    return True


def _safe_spot(sc, wx, wz, bounds, pad_off=1.0, radius_check=1.4, polys=None, bld_margin=1.6):
    for rad in (0.0, 0.9, 1.8, 2.8, 4.0, 5.5, 7.0, 9.5, 12.0):
        for kk in range(12 if rad > 0 else 1):
            ang = kk * math.pi / 6.0
            cx, cz = wx + rad * math.cos(ang), wz + rad * math.sin(ang)
            if _spot_clear(sc, cx, cz, bounds, pad_off=pad_off, radius_check=radius_check,
                           polys=polys, bld_margin=bld_margin):
                return (round(cx, 2), round(cz, 2))
    return None


def _prop_base_y(sc, x, z, radius=0.8):
    return footprint_min_ground_y(sc.fsb, x, z, footprint_r=radius) - 0.08


def _safe_prop(sc, fn, wx, wz, bounds, radius_check=1.5, polys=None, ground_r=None, **kwargs):
    if len(sc.mesh.verts) > TOTAL_VERT_CAP + 300:
        return None
    p = _safe_spot(sc, wx, wz, bounds, radius_check=radius_check, polys=polys)
    if p is None:
        return None
    try:
        if ground_r is not None:
            kwargs["base_y"] = _prop_base_y(sc, p[0], p[1], ground_r)
        return fn(sc, p, **kwargs)
    except Exception:
        return None


def _safe_tree(sc, wx, wz, bounds, placed_trees, polys, species="linden", scale=0.95, yaw=0.0, min_sep=7.0):
    p = _safe_spot(sc, wx, wz, bounds, pad_off=2.5, radius_check=1.6, polys=polys, bld_margin=2.4)
    if p is None:
        return False
    g0 = sc.ground_y(p[0], p[1])
    if abs(sc.ground_y(p[0] + 1.8, p[1]) - g0) > 0.19 or abs(sc.ground_y(p[0], p[1] + 1.8) - g0) > 0.19:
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


def _place_street_row_trees(sc, bounds, key, gt, built_polys, placed_trees, max_n=10, seed=1, min_sep=7.0):
    """Formal corridor street-tree rows along FSB primary/secondary/tertiary/living streets
    (Leipziger Strasse, Lindenberg corridor, Forstbachweg, Unter dem Steinbruch)."""
    x0, x1, z0, z1 = bounds
    class_prio = {"primary": 0, "secondary": 1, "tertiary": 2, "living_street": 3,
                  "residential": 4, "unclassified": 5, "service": 6}
    roads = []
    for re_item in gt["fsb"].get("road_edges", []):
        rcls = str(re_item.get("road_class") or "")
        if rcls not in class_prio:
            continue
        pts = re_item.get("pts") or []
        if len(pts) < 2:
            continue
        if not any(x0 - 25.0 <= p[0] <= x1 + 25.0 and z0 - 25.0 <= p[2] <= z1 + 25.0 for p in pts):
            continue
        roads.append((class_prio[rcls], -float(re_item.get("length_m") or 0.0), int(re_item.get("edge_id") or 0), re_item))
    roads.sort()
    species_row = ["linden", "linden", "oak", "linden", "birch", "oak", "linden", "conifer"]
    added = 0
    for _, _, eid, re_item in roads:
        if added >= max_n:
            break
        pts = re_item.get("pts") or []
        w = float(re_item.get("width_m") or 6.0)
        for i in range(len(pts) - 1):
            if added >= max_n:
                break
            ax, az = float(pts[i][0]), float(pts[i][2])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][2])
            seg_l = math.hypot(bx - ax, bz - az)
            if seg_l < 6.0:
                continue
            tx, tz = (bx - ax) / seg_l, (bz - az) / seg_l
            nx, nz = -tz, tx
            n_steps = max(1, int(seg_l // 10.8))
            for k in range(n_steps):
                t = (k + 0.5) / float(n_steps)
                sx, sz = ax + (bx - ax) * t, az + (bz - az) * t
                if not (x0 + 6.0 < sx < x1 - 6.0 and z0 + 6.0 < sz < z1 - 6.0):
                    continue
                for side, off in ((1, w * 0.5 + 2.1), (-1, w * 0.5 + 2.1),
                                  (1, w * 0.5 + 3.1), (-1, w * 0.5 + 3.1),
                                  (1, w * 0.5 + 1.3), (-1, w * 0.5 + 1.3)):
                    px, pz = sx + nx * side * off, sz + nz * side * off
                    if not _spot_clear(sc, px, pz, bounds, pad_off=2.5, radius_check=1.6,
                                       polys=built_polys, bld_margin=2.3):
                        continue
                    g0 = sc.ground_y(px, pz)
                    if abs(sc.ground_y(px + 1.7, pz) - g0) > 0.20 or abs(sc.ground_y(px, pz + 1.7) - g0) > 0.20:
                        continue
                    if any(math.hypot(px - qx, pz - qz) < min_sep for qx, qz in placed_trees):
                        continue
                    sp = species_row[(added + seed) % len(species_row)]
                    scl = round(0.86 + 0.03 * ((added + seed) % 4), 2)
                    try:
                        sc.add_tree((round(px, 2), round(pz, 2)), species=sp, scale=scl,
                                    yaw_deg=float((added * 67 + seed * 19) % 360))
                        placed_trees.append((px, pz))
                        added += 1
                        break
                    except Exception:
                        pass
    return added


def _add_catenary_mast(sc, wx, wz, bounds, arm_yaw, arm_len, polys):
    """Concrete base + tapered steel mast + cantilever arm; returns (gy, mx, mz, tip_x, tip_y, tip_z) or None."""
    p = _safe_spot(sc, wx, wz, bounds, pad_off=1.6, radius_check=0.65, polys=polys, bld_margin=1.2)
    if p is None:
        return None
    mx, mz = p
    gy = sc.ground_y(mx, mz)
    lx, ly, lz = sc.to_local(mx, gy, mz)
    sc.mesh.add_cylinder_world(lx, ly, lz - 1.0, lz + 0.32, 0.22, "concrete_conc", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.28, lz + 7.9, 0.095, "DarkMetalFrameDE", segs=6, cap_top=True)
    ax = mx + 0.5 * arm_len * math.cos(arm_yaw)
    az = mz + 0.5 * arm_len * math.sin(arm_yaw)
    _add_box_rot(sc, ax, gy + 6.95, az, arm_len, 0.07, 0.07, math.atan2(-math.sin(arm_yaw), math.cos(arm_yaw)), "DarkMetalFrameDE")
    tipx = mx + arm_len * math.cos(arm_yaw)
    tipz = mz + arm_len * math.sin(arm_yaw)
    return (gy, mx, mz, tipx, 6.95, tipz)


def _add_wire(sc, p0_world, p1_world, thick=0.045):
    """Thin vertical dark steel ribbon between two world points (y in world meters)."""
    ax, ay, az = p0_world
    bx, by, bz = p1_world
    if math.hypot(bx - ax, bz - az) > 85.0:
        return
    w0 = sc.to_local(ax, ay, az)
    w1 = sc.to_local(bx, by, bz)
    sc.mesh.add_quad_auto_uv(
        (w0[0], w0[1] - thick * 0.5, w0[2]),
        (w1[0], w1[1] - thick * 0.5, w1[2]),
        (w1[0], w1[1] + thick * 0.5, w1[2]),
        (w0[0], w0[1] + thick * 0.5, w0[2]),
        "CatenaryWireDE", uv_scale=0.3,
    )


def _safe_lamps(sc, pts, bounds, polys, height=7.8):
    placed = 0
    for x, z in pts:
        if len(sc.mesh.verts) > TOTAL_VERT_CAP:
            break
        p = _safe_spot(sc, x, z, bounds, pad_off=1.0, radius_check=1.2, polys=polys, bld_margin=1.4)
        if p is None:
            continue
        try:
            r = sc.add_lamp_row([p], spacing=30.0, style="de_galv_led", min_dedup_m=18.0, height=height)
            if r:
                placed += 1
        except Exception:
            pass
    return placed


# ---------------------------------------------------------------------------
# Building style + builders (Tier A / B / C / Slab)
# ---------------------------------------------------------------------------
def _is_iconic_slab(bld, district):
    bid = str(bld.get("id") or "")
    nm = (bld.get("name") or "").lower()
    bt = (bld.get("building_type") or "").lower()
    area = float(bld.get("area_m2") or 0.0)
    h = float(bld.get("height_m") or 0.0)
    is_lod2 = bid.startswith("Building_")
    if bid in ICONIC_SLAB_IDS:
        return True
    if any(k in nm for k in NON_SLAB_NAMES):
        return False
    if "senioren" in nm:
        return True
    if district in ("A2", "A3", "B2", "B3", "A1"):
        if bt == "apartments" and area >= 100.0:
            return True
        if district in ("A3", "B2", "B3") and is_lod2 and h >= 10.2 and area >= 115.0 and bld.get("cx", 0.0) >= 10350.0:
            return True
    return False


def _pick_style(bld, idx, district, is_slab=False):
    nm = (bld.get("name") or "").lower()
    bt = (bld.get("building_type") or "").lower()
    rs = (bld.get("roof_shape") or "").lower()
    area = float(bld.get("area_m2") or 0.0)
    h = float(bld.get("height_m") or 0.0)
    bid = str(bld.get("id") or "")

    if "schule" in nm or bt == "school" or bt == "sports_hall":
        return ("plaster_cream_de" if idx % 2 == 0 else "plaster_warm_de"), "flat", "roof_slate_de"
    if bt == "fire_station" or "feuerwehr" in nm:
        return "brick_red_de", "gable", "roof_clay_de"
    if "sparkasse" in nm or "polizei" in nm or bt == "police":
        return "plaster_grey_de", "flat", "roof_slate_de"
    if "senioren" in nm:
        return "plaster_cream_de", "flat", "roof_slate_de"
    if "kirche" in nm or bt == "church":
        return "plaster_cream_de", "gable", "roof_slate_de"

    if is_slab:
        if bid in ("way/252334908", "way/252334916", "way/252334943", "way/282124017") or idx % 3 == 0:
            wall = "plaster_cream_de"
        elif idx % 3 == 1:
            wall = "plaster_warm_de"
        else:
            wall = "plaster_cream_de" if idx % 2 == 0 else "plaster_grey_de"
        return wall, "flat", "roof_slate_de"

    if bt in HALL_TYPES or "flat" in rs or area >= 520.0:
        # Cycle 9: bright cladding-toned walls on halls so noon-shadowed northern/western walls
        # (e.g. way/198873004 / way/198873007) read as light industrial cladding rather than near-black.
        if district in ("A2", "B0", "B1", "B2") and idx % 5 == 0:
            wall = "plaster_grey_de"
        elif idx % 3 == 0:
            wall = "brick_sand_de"
        elif idx % 3 == 1:
            wall = "plaster_warm_de"
        else:
            wall = "plaster_cream_de"
        return wall, "flat", ("roof_slate_de" if h > 9.5 else "roof_metal_de")

    if bt in ("garages", "garage", "shed", "roof", "hut", "kindergarten"):
        return "concrete_conc", "flat", "roof_metal_de"

    if district in ("B3", "B2", "A3", "A2"):
        wall = ["plaster_cream_de", "plaster_warm_de", "brick_sand_de", "plaster_cream_de", "brick_red_de"][idx % 5]
        roof = "gable" if idx % 4 != 0 else "hip"
        roof_mat = "roof_clay_de" if idx % 3 != 0 else "roof_slate_de"
        return wall, roof, roof_mat
    wall = WALL_MATS[idx % len(WALL_MATS)]
    roof = "gable" if idx % 3 != 2 else "hip"
    roof_mat = "roof_clay_de" if idx % 2 == 0 else "roof_slate_de"
    return wall, roof, roof_mat


def _effective_height(bld, district, is_slab=False):
    """Authentic Hesse suburban / hillside heights; iconic slabs at 4-6 stories (13.5-18.5 m)."""
    bid = str(bld.get("id") or "")
    nm = (bld.get("name") or "").lower()
    bt = (bld.get("building_type") or "").lower()
    area = float(bld.get("area_m2") or 60.0)
    h = float(bld.get("height_m") or 9.5)
    is_lod2 = bid.startswith("Building_")

    if "immanuel" in nm or bid == "way/204722397":
        return 10.5
    if is_slab:
        if bid in ("way/252334908", "way/252334916"):
            return 18.0
        if bid in ("way/252334943", "way/282124017"):
            return 16.2
        if district == "B3":
            return 15.8 if _idx_parity_hint(bid, area) else 14.4
        return 15.2
    if bt == "school" or bt == "sports_hall":
        return 9.6
    if bt in HALL_TYPES:
        if area >= 1000.0 or bt in ("industrial", "warehouse"):
            return 9.8 if bt != "warehouse" else 9.2
        return 9.2
    if nm or bt in ("civic", "church", "fire_station", "police"):
        if "feuerwehr" in nm or "fire_station" == bt:
            return 8.8
        if "polizei" in nm:
            return 9.4
        return 8.8
    if is_lod2:
        return max(4.2, min(12.6, h))
    if district in ("A2", "A3", "B2", "B3"):
        if area >= 150.0:
            return 10.6
        if area >= 95.0:
            return 9.6
        return 8.0
    if area < 90.0:
        return 6.8
    if area < 150.0:
        return 7.8
    if area < 280.0:
        return 8.8
    return 9.6


def _idx_parity_hint(bid, area):
    try:
        return (int(bid[-1]) + int(area)) % 2 == 0
    except Exception:
        return True


def _build_fast_building(sc, bld, bounds, idx, district, block_id, built_polys, tier="B", is_slab=False, street_face=False):
    poly = bld.get("polygon_world") or []
    if len(poly) < 3:
        return None
    pad = 0.92 if tier != "C" else 0.80
    fps = _safe_footprints(sc, poly, bounds, min_area=18.0, pad=pad)
    if not fps:
        fps = _safe_footprints(sc, poly, bounds, min_area=18.0, pad=0.72)
    if not fps:
        fps = _safe_footprints(sc, poly, bounds, min_area=18.0, pad=0.52)
    if not fps:
        fps = _safe_footprints(sc, poly, bounds, min_area=18.0, pad=0.38)
    if not fps:
        fps = _safe_footprints(sc, poly, bounds, min_area=14.0, pad=0.26)
    if not fps:
        return None
    last_bh = None
    for w_i, fp in enumerate(fps[:2]):
        idx_w = idx * 2 + w_i
        bt = (bld.get("building_type") or "").lower()
        nm = (bld.get("name") or "").lower()
        area_fp = abs(_poly_area(fp))
        if len(fp) != 4 and area_fp < 340.0 and not is_slab and not nm and bt not in ("school", "commercial", "retail", "industrial"):
            rect = _obb_rect_footprint(sc, fp, bounds, min_area=18.0, pad=0.58)
            if rect is not None:
                fp = rect
        if tier == "C":
            last_bh = _build_lean_building(sc, bld, fp, idx_w, district, block_id, built_polys, street_face=street_face)
        else:
            last_bh = _build_one_wing(sc, bld, fp, idx_w, district, block_id, built_polys,
                                      tier=tier, is_slab=is_slab, allow_door=(tier == "A" and pad >= 0.85))
    return last_bh


def _build_lean_building(sc, bld, fp, idx, district, block_id, built_polys, street_face=False):
    """Tier C framed lean back-lot house/shed/garage: ~55-115 verts.
    Grounded -0.9 m skirt, walls, gable/flat roof, 4-facade THA7 windows with crisp white
    frame backing quads + granite sills, valid OBB collider. Supports 4-vert and N-gon footprints."""
    n = len(fp)
    if n < 3:
        return None
    cx, cz = _poly_centroid(fp)
    area = abs(_poly_area(fp))
    btype = (bld.get("building_type") or "").lower()
    bid = str(bld.get("id") or "")
    h_total = _effective_height(bld, district, is_slab=False)
    wall_mat, roof, roof_mat = _pick_style(bld, idx, district, is_slab=False)
    is_shed = btype in ("garages", "garage", "shed", "roof", "hut")
    if n != 4:
        roof, roof_mat = "flat", ("roof_metal_de" if is_shed else "roof_slate_de")

    # Edge frames (footprint is CCW in world XZ -> outward normal = (-uz, ux))
    edges = []
    for i in range(n):
        p0, p1 = fp[i], fp[(i + 1) % n]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 1e-3:
            return None
        ux, uz = dx / L, dz / L
        edges.append({"i": i, "p0": p0, "p1": p1, "ux": ux, "uz": uz, "nx": -uz, "nz": ux, "L": L})
    edges.sort(key=lambda e: -e["L"])
    e_long0 = edges[0]
    e_long1 = edges[1]

    # Lowest ground at corners + centroid (skirt 0.9 m)
    gmin = sc.ground_y(cx, cz)
    for p in fp:
        g = sc.ground_y(p[0], p[1])
        if g < gmin:
            gmin = g
    base = gmin - 0.9

    roof_h = 0.30 if (roof == "flat" or is_shed) else min(2.7, max(1.35, min(e_long0["L"], edges[2]["L"]) * 0.30))
    eave = max(base + 2.4, gmin + (min(h_total, 4.2) if is_shed else max(4.4, min(h_total, 11.5))))
    if roof != "flat" and not is_shed:
        eave = gmin + max(4.4, min(h_total - roof_h + 0.6, 11.2))
    mesh = sc.mesh
    uvm = float(mesh.uv_meters)

    def emit_wall(e, y0, y1, mat, out_d=0.0):
        p0w = (e["p0"][0] + e["nx"] * out_d, y1, e["p0"][1] + e["nz"] * out_d)
        p1w = (e["p1"][0] + e["nx"] * out_d, y1, e["p1"][1] + e["nz"] * out_d)
        p2w = (e["p1"][0] + e["nx"] * out_d, y0, e["p1"][1] + e["nz"] * out_d)
        p3w = (e["p0"][0] + e["nx"] * out_d, y0, e["p0"][1] + e["nz"] * out_d)
        out_l = (e["nx"], -e["nz"], 0.0)
        _emit_quad_oriented(sc, [p0w, p1w, p2w, p3w], mat, out_l, uv_scale=0.5)

    # 4+ walls (outward oriented)
    for e in edges:
        emit_wall(e, base, eave, wall_mat)

    def emit_tri_up(p0w, p1w, p2w, mat):
        l0 = sc.to_local(*p0w)
        l1 = sc.to_local(*p1w)
        l2 = sc.to_local(*p2w)
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l2[0] - l0[0], l2[1] - l0[1], l2[2] - l0[2])
        # local Z is world up; e1 x e2 Z component:
        upz = e1[0] * e2[1] - e1[1] * e2[0]
        if upz < 0:
            mesh.add_tri_world(l0, l2, l1, mat)
        else:
            mesh.add_tri_world(l0, l1, l2, mat)

    # Roof
    if roof == "flat" or is_shed:
        ov = 0.18
        q = []
        for p in fp:
            vx_, vz_ = p[0] - cx, p[1] - cz
            dl = math.hypot(vx_, vz_) or 1.0
            q.append((p[0] + vx_ / dl * ov, p[1] + vz_ / dl * ov))
        if n == 4:
            lpts = [sc.to_local(q[0][0], eave + roof_h, q[0][1]), sc.to_local(q[1][0], eave + roof_h, q[1][1]),
                    sc.to_local(q[2][0], eave + roof_h, q[2][1]), sc.to_local(q[3][0], eave + roof_h, q[3][1])]
            mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], roof_mat, uv_scale=0.5, force_up=True)
            # Fascia rim quads on the two long edges only (visual edge thickness)
            for e in (e_long0, e_long1):
                emit_wall(e, eave - 0.14, eave + roof_h, "plinth_dark_de" if "plinth" in wall_mat else wall_mat, out_d=0.03)
        else:
            c_top = (cx, eave + roof_h, cz)
            for i in range(n):
                emit_tri_up(c_top, (q[i][0], eave + roof_h, q[i][1]), (q[(i + 1) % n][0], eave + roof_h, q[(i + 1) % n][1]), roof_mat)
    else:
        # Gable roof (n==4): ridge runs along long axis (midpoint of e_long0 -> midpoint of e_long1)
        e_short0, e_short1 = edges[2], edges[3]
        pA0, pA1 = e_short0["p0"], e_short0["p1"]
        pB0, pB1 = e_short1["p0"], e_short1["p1"]
        rm0 = (0.5 * (pA0[0] + pA1[0]), 0.5 * (pA0[1] + pA1[1]))
        rm1 = (0.5 * (pB0[0] + pB1[0]), 0.5 * (pB0[1] + pB1[1]))
        ridge_y = eave + roof_h
        ov = 0.28
        for e_sh, rm in ((e_short0, rm0), (e_short1, rm1)):
            out_l = (e_sh["nx"], -e_sh["nz"], 0.0)
            la = sc.to_local(e_sh["p0"][0], eave, e_sh["p0"][1])
            lb = sc.to_local(e_sh["p1"][0], eave, e_sh["p1"][1])
            lr = sc.to_local(rm[0], ridge_y, rm[1])
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (lr[0] - la[0], lr[1] - la[1], lr[2] - la[2])
            cn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            if cn[0] * out_l[0] + cn[1] * out_l[1] + cn[2] * out_l[2] < 0:
                mesh.add_tri_world(la, lr, lb, wall_mat)
            else:
                mesh.add_tri_world(la, lb, lr, wall_mat)

        def slope(e, rm_far, rm_near):
            a0 = (e["p0"][0] + e["nx"] * ov, eave - 0.06, e["p0"][1] + e["nz"] * ov)
            a1 = (e["p1"][0] + e["nx"] * ov, eave - 0.06, e["p1"][1] + e["nz"] * ov)
            rdx, rdz = rm_near[0] - rm_far[0], rm_near[1] - rm_far[1]
            rl = math.hypot(rdx, rdz) or 1.0
            rdx /= rl
            rdz /= rl
            d0 = (rm_far[0] - e["p0"][0]) * e["ux"] + (rm_far[1] - e["p0"][1]) * e["uz"]
            if d0 < 0:
                nr0 = (rm_far[0] - rdx * ov, ridge_y, rm_far[1] - rdz * ov)
                nr1 = (rm_near[0] + rdx * ov, ridge_y, rm_near[1] + rdz * ov)
            else:
                nr0 = (rm_near[0] + rdx * ov, ridge_y, rm_near[1] + rdz * ov)
                nr1 = (rm_far[0] - rdx * ov, ridge_y, rm_far[1] - rdz * ov)
            pts = [a0, a1, nr1, nr0]
            out_up = (e["nx"] * 0.65, 0.65, -e["nz"] * 0.65)
            _emit_quad_oriented(sc, pts, roof_mat, out_up, uv_scale=0.5)

        slope(e_long0, rm0, rm1)
        slope(e_long1, rm1, rm0)

    built_polys.append([(float(p[0]), float(p[1])) for p in fp])

    # Cycle 4: framed 4-facade windows (4-vert white frame backing + glass + granite stone sills on long edges)
    if not is_shed:
        floors = 1 if (eave - gmin) < 7.2 else 2
        frame_c = "WhiteFrameDE" if (idx % 4 != 0) else "DarkMetalFrameDE"

        def emit_c_window(e, uc, fy0, ww, wh, with_sill, is_long_win=True, is_street_win=False):
            u0, u1 = uc - ww * 0.5, uc + ww * 0.5
            out_l = (e["nx"], -e["nz"], 0.0)

            def pt(u, y, d):
                return (e["p0"][0] + e["ux"] * u + e["nx"] * d, y, e["p0"][1] + e["uz"] * u + e["nz"] * d)

            # crisp 4-vert white frame backing (Cycle 5/6: thicker 0.105 m border for 40-60 m contrast)
            _emit_quad_oriented(sc, [pt(u0 - 0.105, fy0 - 0.095, 0.016), pt(u1 + 0.105, fy0 - 0.095, 0.016),
                                     pt(u1 + 0.105, fy0 + wh + 0.100, 0.016), pt(u0 - 0.105, fy0 + wh + 0.100, 0.016)],
                                frame_c, out_l, uv_scale=0.5)
            # THA7 glass pane
            _emit_quad_oriented(sc, [pt(u0, fy0, 0.034), pt(u1, fy0, 0.034),
                                     pt(u1, fy0 + wh, 0.034), pt(u0, fy0 + wh, 0.034)],
                                "THA7WindowAtlasDE", out_l, uv_rect=(0.05, 0.05, 0.45, 0.95))
            # 4-vert stone sill under ground-floor C windows (long + street-face secondary faces)
            if with_sill:
                _emit_quad_oriented(sc, [pt(u0 - 0.095, fy0 - 0.120, 0.072), pt(u1 + 0.095, fy0 - 0.120, 0.072),
                                         pt(u1 + 0.095, fy0 - 0.074, 0.072), pt(u0 - 0.095, fy0 - 0.074, 0.072)],
                                    "granite_de", out_l, uv_scale=0.65)
            # Cycle 6: transom + vertical mullion on street-facing C windows only (keeps back-lot C lean ~78-86 verts)
            if is_street_win and is_long_win:
                ym = fy0 + wh * 0.54
                _emit_quad_oriented(sc, [pt(u0, ym - 0.040, 0.054), pt(u1, ym - 0.040, 0.054),
                                         pt(u1, ym + 0.040, 0.054), pt(u0, ym + 0.040, 0.054)],
                                    frame_c, out_l, uv_scale=0.6)
                if ww >= 0.90:
                    _emit_quad_oriented(sc, [pt(uc - 0.038, fy0, 0.056), pt(uc + 0.038, fy0, 0.056),
                                             pt(uc + 0.038, fy0 + wh, 0.056), pt(uc - 0.038, fy0 + wh, 0.056)],
                                        frame_c, out_l, uv_scale=0.6)

        for e in edges:
            L = e["L"]
            if L < 3.2:
                continue
            is_long = (e is e_long0 or e is e_long1)
            nb = 1
            if e is e_long0 and L >= 13.5:
                nb = 2
            ww = min(1.24, (L / max(1, nb)) * 0.36)
            wh = 1.26 if nb == 1 else 1.16
            for fl in range(floors):
                # upper floor: only the two long facades get one window each (keeps 2-storey C <= ~86 verts)
                if (not is_long) and floors == 2 and fl > 0:
                    continue
                fy0 = gmin + (fl * (eave - gmin) / floors) + (eave - gmin) / floors * 0.42
                if fy0 + wh > eave - 0.25:
                    fy0 = eave - 0.25 - wh
                if fy0 < gmin + 0.35:
                    continue
                for b in range(nb):
                    uc = L * (b + 0.5) / nb
                    # Cycle 6: ground-floor sills on all C houses; secondary-face & upper-floor sills only on
                    # street-adjacent C houses (street_face) to keep back-lot cottages lean (~82-88 verts).
                    with_s = (is_long and (fl == 0 or street_face)) or (street_face and fl == 0)
                    emit_c_window(e, uc, fy0, ww, wh, with_sill=with_s, is_long_win=is_long, is_street_win=street_face)

    # Collision box (longest-edge OBB, exactly like mapkit buildings)
    try:
        ux, uz = e_long0["ux"], e_long0["uz"]
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in fp]
        pv = [p[0] * vx + p[1] * vz for p in fp]
        lu = max(pu) - min(pu)
        lv = max(pv) - min(pv)
        uc, vc = 0.5 * (min(pu) + max(pu)), 0.5 * (min(pv) + max(pv))
        ocx = uc * ux + vc * vx
        ocz = uc * uz + vc * vz
        if lu >= lv:
            yaw_d = math.degrees(math.atan2(uz, ux))
            blen, bw = lu, lv
        else:
            yaw_d = math.degrees(math.atan2(vz, vx))
            blen, bw = lv, lu
        sc.register_collision_box(
            f"{block_id}_{idx:03d}", "building", ocx, ocz, blen, bw, yaw_d, gmin,
            (eave + roof_h) - gmin,
            footprint_xz=[(float(p[0]), float(p[1])) for p in fp],
        )
    except Exception:
        pass
    return True


def _build_one_wing(sc, bld, fp, idx, district, block_id, built_polys, tier="B", is_slab=False, allow_door=True):
    n_edges = len(fp)
    cx, cz = _poly_centroid(fp)
    h_total = _effective_height(bld, district, is_slab=is_slab)
    area = abs(_poly_area(fp))
    btype = (bld.get("building_type") or "").lower()
    shop_name = (bld.get("shop_name") or "").strip()
    bld_name = (bld.get("name") or "").strip()
    bid = str(bld.get("id") or "")

    wall_mat, roof, roof_mat = _pick_style(bld, idx, district, is_slab=is_slab)
    if n_edges != 4 and not is_slab and roof != "flat":
        roof, roof_mat = "flat", "roof_slate_de"

    if is_slab:
        roof = "flat"
        roof_mat = "roof_slate_de"
        if bid in ("way/252334908", "way/252334916"):
            floors, floor_h = 6, 2.80
        elif bid in ("way/252334943", "way/282124017"):
            floors, floor_h = 5, 2.96
        else:
            floors, floor_h = (5, 2.86) if h_total >= 15.0 else (4, 3.18)
        plinth_h = 0.72
    elif roof == "flat":
        roof_add = 0.55
        if btype in HALL_TYPES or area >= 350.0:
            floor_h = 3.45 if h_total > 9.0 else 3.05
            floors = max(1, min(4, int(round((h_total - 0.65 - roof_add) / floor_h))))
        else:
            floor_h = 3.05 if h_total > 8.8 else 2.85
            floors = max(1, min(5, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.75, (h_total - 0.65 - roof_add) / floors)
        plinth_h = 0.65
    else:
        roof_add = min(2.8, max(1.35, min(15.0, area / max(1.0, n_edges * 4.0)) * 0.26))
        floor_h = 2.90 if h_total > 8.0 else 2.72
        floors = max(1, min(4, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.50, (h_total - 0.65 - roof_add) / floors)
        plinth_h = 0.65

    try:
        bld_h = sc.add_building(
            footprint_xz=fp,
            floors=floors,
            floor_h=round(floor_h, 3),
            roof=roof,
            roof_mat=roof_mat,
            wall_mat=wall_mat,
            plinth_h=plinth_h,
            mask=False,
            collider=True,
            name=f"{block_id}_{idx:03d}",
        )
    except Exception:
        return None
    built_polys.append([(float(p[0]), float(p[1])) for p in fp])

    edge_lens = [(i, bld_h.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
    third_edge = edge_lens[2][0] if len(edge_lens) > 2 else second_edge

    # Shopfronts (named shops on Tier A)
    has_shop = bool(shop_name) and tier == "A" and floors >= 2 and edge_lens[0][1] >= 7.5
    if has_shop:
        try:
            bld_h.add_shopfront(
                str(main_edge),
                ground_h=min(3.40, floor_h * 1.03),
                sign_text=shop_name[:22],
                awning_color=None,
                frame_mat="DarkMetalFrameDE",
                margin_ratio=0.07,
            )
        except Exception:
            has_shop = False

    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    is_hall = (roof == "flat") and (area >= 300.0 or btype in HALL_TYPES)
    is_compact_hall = is_hall and (tier != "A")

    def _safe_balcony_depth(fr_x, u0_x, u1_x, want_depth):
        ux_, uz_, nx_, nz_ = fr_x["ux"], fr_x["uz"], fr_x["nx"], fr_x["nz"]
        p0x_, p0z_ = fr_x["p0"]
        for d_try in (want_depth, 0.80, 0.58):
            ok_d = True
            for k_u in range(5):
                uu = u0_x + (u1_x - u0_x) * k_u / 4.0
                for frac_d in (0.25, 0.6, 1.0):
                    dd = d_try * frac_d
                    px_ = p0x_ + ux_ * uu + nx_ * dd
                    pz_ = p0z_ + uz_ * uu + nz_ * dd
                    if sc.is_asphalt(px_, pz_):
                        ok_d = False
                        break
                if not ok_d:
                    break
            if ok_d:
                return d_try
        return 0.0

    # Continuous balconies + upper-floor windows + glazed stairwell bay + loggias on iconic apartment slabs
    if is_slab and n_edges in (4, 5, 6):
        try:
            fr_m = bld_h.faces[str(main_edge)]
            Lm = fr_m["L"]
            gmin_slab = bld_h.ground_y_min
            if Lm >= 7.5:
                u0 = max(0.7, Lm * 0.07)
                u1 = Lm - u0
                dep_m = _safe_balcony_depth(fr_m, u0, u1, 1.10)
                bays = max(1, min(4, int(round((u1 - u0) / 4.8))))
                if dep_m > 0.0:
                    for fl in range(1, floors):
                        fy0 = bld_h.plinth_top_y + fl * floor_h
                        _emit_balcony_band(sc, fr_m, u0, u1, fy0, depth=dep_m, rail_h=0.98,
                                           slab_mat="concrete_conc",
                                           rail_mat="DarkMetalFrameDE" if idx % 2 == 0 else "SpandrelPanelDE",
                                           accent_mat="BalconyFlowerDE" if idx % 3 == 0 else "RedSteelDE",
                                           bays=bays, with_flowers=(idx % 2 == 0))
                # Cycle 3: upper-floor French-door/window rhythm above the railing on main face
                bay_us = [u0 + (u1 - u0) * (b + 0.5) / float(bays) for b in range(bays)]
                for fl in range(1, floors):
                    fy0 = bld_h.plinth_top_y + fl * floor_h
                    _emit_slab_upper_windows(sc, fr_m, u0, u1, bay_us, fy0, rail_h=0.98, floor_h=floor_h)
            fr_s = bld_h.faces[str(second_edge)]
            Ls = fr_s["L"]
            if Ls >= 6.5 and (Lm >= 13.0 or floors <= 4):
                u0 = max(0.6, Ls * 0.10)
                u1 = Ls - u0
                dep_s = _safe_balcony_depth(fr_s, u0, u1, 1.02)
                if dep_s > 0.0:
                    bays = max(1, min(3, int(round((u1 - u0) / 4.5))))
                    # cycle 3: on the secondary face alternate between recessed loggia bays and balcony bands
                    if idx % 2 == 1 and (u1 - u0) >= 5.4:
                        log_u0 = u1 - min((u1 - u0) * 0.46, 3.1)
                        log_u1 = u1
                        for fl in range(1, floors):
                            fy0 = bld_h.plinth_top_y + fl * floor_h
                            _emit_slab_loggia(sc, fr_s, log_u0, log_u1, fy0, depth=dep_s, rail_h=0.96)
                        bal_u0, bal_u1 = u0, log_u0 - 0.55
                        if bal_u1 - bal_u0 >= 2.6 and dep_s > 0.0:
                            nb2 = max(1, min(2, int(round((bal_u1 - bal_u0) / 4.2))))
                            for fl in range(1, floors):
                                fy0 = bld_h.plinth_top_y + fl * floor_h
                                _emit_balcony_band(sc, fr_s, bal_u0, bal_u1, fy0, depth=dep_s, rail_h=0.96,
                                                   slab_mat="concrete_conc", rail_mat="DarkMetalFrameDE",
                                                   accent_mat="BalconyFlowerDE", bays=nb2, with_flowers=False)
                            # windows above loggia-adjacent balcony
                            for fl in range(1, floors):
                                fy0 = bld_h.plinth_top_y + fl * floor_h
                                _emit_slab_upper_windows(sc, fr_s, bal_u0, bal_u1,
                                                         [bal_u0 + (bal_u1 - bal_u0) * (b + 0.5) / float(nb2) for b in range(nb2)],
                                                         fy0, rail_h=0.96, floor_h=floor_h)
                        # dark recess already opaque; add upper window strips on loggia back too
                    else:
                        for fl in range(1, floors):
                            fy0 = bld_h.plinth_top_y + fl * floor_h
                            _emit_balcony_band(sc, fr_s, u0, u1, fy0, depth=dep_s, rail_h=0.96,
                                               slab_mat="concrete_conc", rail_mat="DarkMetalFrameDE",
                                               accent_mat="BalconyFlowerDE", bays=bays, with_flowers=False)
                        bay_us_s = [u0 + (u1 - u0) * (b + 0.5) / float(bays) for b in range(bays)]
                        for fl in range(1, floors):
                            fy0 = bld_h.plinth_top_y + fl * floor_h
                            _emit_slab_upper_windows(sc, fr_s, u0, u1, bay_us_s, fy0, rail_h=0.96, floor_h=floor_h)
            # Glazed stairwell bay on a gable end / third face (where the entrance lives)
            st_edge = third_edge if n_edges >= 3 else second_edge
            fr_t = bld_h.faces[str(st_edge)]
            if fr_t["L"] >= 3.2 and not sc.is_asphalt(fr_t["p0"][0] + fr_t["nx"] * 0.4, fr_t["p0"][1] + fr_t["nz"] * 0.4):
                _emit_slab_stairwell(sc, fr_t, fr_t["L"] * 0.5, gmin_slab, bld_h.plinth_top_y,
                                     bld_h.eave_y, floor_h, floors, width=min(2.35, fr_t["L"] * 0.52))
            # Ground-floor arcade/shopfront glazing on way/252334908 & main slabs
            if bid in ("way/252334908", "way/252334916", "way/252334943") and Lm >= 10.0:
                gh = min(2.9, floor_h * 0.95)
                try:
                    bld_h.add_shopfront(str(main_edge), ground_h=gh, sign_text=None,
                                        awning_color=None, frame_mat="DarkMetalFrameDE", margin_ratio=0.08)
                    has_shop = True
                except Exception:
                    pass
        except Exception:
            pass
        if len(sc.mesh.verts) > TOTAL_VERT_CAP + 300:
            return bld_h
    else:
        # Standard 4-facade windows (zero blank rear walls)
        for ei in range(n_edges):
            fr = bld_h.faces[str(ei)]
            L = fr["L"]
            if L < 3.0:
                continue
            is_main = (ei == main_edge)
            is_second = (ei == second_edge)
            u_off = 0.75 if tier == "A" else 0.85
            usable = max(1.0, L - 2.0 * u_off)

            if is_compact_hall:
                start_fl = 1 if (has_shop and is_main) else 0
                if floors <= start_fl:
                    continue
                for fl in range(start_fl, floors):
                    fl_y0 = bld_h.plinth_top_y + fl * floor_h
                    wy0 = fl_y0 + floor_h * 0.26
                    wh = min(1.65, floor_h * 0.50)
                    if wy0 + wh > bld_h.eave_y - 0.25:
                        wy0 = max(fl_y0 + 0.25, bld_h.eave_y - 0.25 - wh)
                    ua, ub = u_off, L - u_off
                    nb = max(2, min(7, int(round((ub - ua) / 2.9))))
                    _emit_compact_window(sc, fr, u_off + usable * 0.5, wy0, usable * 0.98, wh, frame_mat, mullion=False)
                    for mb in range(1, nb):
                        um = ua + (ub - ua) * mb / float(nb)
                        _emit_lod_window(sc, fr, um, wy0, 0.18, wh, frame_mat)
                if L >= 9.0 and (is_main or is_second or ei == third_edge):
                    n_doors = min(3, max(1, int((L - 2.0) / 7.5)))
                    for di in range(n_doors):
                        uc = u_off + 1.6 + (usable - 3.2) * (di + 0.5) / n_doors if usable > 4.2 else L * 0.5
                        _emit_loading_door(sc, fr, uc, bld_h.plinth_top_y + 0.08, ww=min(3.4, usable * 0.5), wh=min(3.0, floor_h * 0.86))
                if (is_main or is_second) and L >= 7.0 and (idx + ei) % 2 == 0:
                    f_mat = "RedSteelDE" if (idx % 3 == 0) else ("SpandrelPanelDE" if idx % 3 == 1 else "DarkMetalFrameDE")
                    if not (has_shop and is_main):
                        _emit_fascia_band(sc, fr, u_off, L - u_off, bld_h.plinth_top_y + floor_h * 0.78, h=0.56, mat=f_mat)
                # Cycle 6/7 industrial wall details: eave gutter band, high clerestory strip on rear faces,
                # GalvSteelDE downpipes at facade ends, dock bollards & bay stripes on S1/S2 halls.
                # Cycle 7: applied to 100% of flat hall facades (no (idx+ei)%2 skip), with off-asphalt guards.
                ux_, uz_, nx_, nz_ = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                p0x_, p0z_ = fr["p0"]
                out_l_ = (nx_, -nz_, 0.0)

                def pt_hall(u, y, d):
                    return (p0x_ + ux_ * u + nx_ * d, y, p0z_ + uz_ * u + nz_ * d)

                if L >= 6.5 and (is_main or is_second):
                    # eave gutter fascia band right below roofline on every main/secondary hall facade
                    _emit_quad_oriented(sc, [pt_hall(u_off, bld_h.eave_y - 0.30, 0.09), pt_hall(L - u_off, bld_h.eave_y - 0.30, 0.09),
                                             pt_hall(L - u_off, bld_h.eave_y - 0.12, 0.09), pt_hall(u_off, bld_h.eave_y - 0.12, 0.09)],
                                        "GalvSteelDE", out_l_, uv_scale=0.5)
                # Cycle 9: pale HallCladdingDE wall skin + concrete base-band placed BEHIND all window/door
                # layers (d=0.011/0.013 vs frame backing 0.016+), so shadowed industrial walls (e.g.
                # way/198873007 north/north-west wall at noon) read bright/articulated without occluding glazing.
                # Gated to long hall walls (L >= 10 m) to conserve vertex budget on small sheds.
                if L >= 10.0:
                    y_base_top = bld_h.plinth_top_y + 0.34
                    _emit_quad_oriented(sc, [pt_hall(u_off, bld_h.plinth_top_y - 0.15, 0.013), pt_hall(L - u_off, bld_h.plinth_top_y - 0.15, 0.013),
                                             pt_hall(L - u_off, y_base_top, 0.013), pt_hall(u_off, y_base_top, 0.013)],
                                        "HallBaseDE", out_l_, uv_scale=0.4)
                    y_skin_lo = bld_h.plinth_top_y + 0.36
                    y_skin_hi = bld_h.eave_y - 0.95
                    if y_skin_hi - y_skin_lo > 0.8:
                        _emit_quad_oriented(sc, [pt_hall(u_off, y_skin_lo, 0.011), pt_hall(L - u_off, y_skin_lo, 0.011),
                                                 pt_hall(L - u_off, y_skin_hi, 0.011), pt_hall(u_off, y_skin_hi, 0.011)],
                                            "HallCladdingDE", out_l_, uv_scale=0.4)
                if (not is_main) and L >= 7.0:
                    # Cycle 8/9: high clerestory ribbon on EVERY non-main (rear/side) hall wall, split into
                    # 2-3 panes with intermediate DarkMetalFrameDE mullions and lighter upper-sky THA7 UV slice.
                    # Cycle 9: anchored just below the eave (eave-1.12) so it clears top-floor ribbon windows.
                    wy_hi = bld_h.eave_y - 1.12
                    rw = min(0.78, L * 0.70)
                    uc_r = L * 0.5
                    ok_c = True
                    for uu_c in (uc_r - rw * 0.5, uc_r + rw * 0.5):
                        cx_c, _, cz_c = pt_hall(uu_c, 0.0, 0.09)
                        if sc.is_asphalt(cx_c, cz_c):
                            ok_c = False
                            break
                    if ok_c:
                        n_panes = 3 if (rw * 2.0) >= 3.0 else 2
                        mull_w = 0.12
                        pane_w = max(0.5, (rw * 2.0 - (n_panes - 1) * mull_w) / n_panes)
                        # outer dark frame plate behind all panes
                        _emit_quad_oriented(sc, [pt_hall(uc_r - rw - 0.09, wy_hi - 0.08, 0.045), pt_hall(uc_r + rw + 0.09, wy_hi - 0.08, 0.045),
                                                 pt_hall(uc_r + rw + 0.09, wy_hi + 0.72, 0.045), pt_hall(uc_r - rw - 0.09, wy_hi + 0.72, 0.045)],
                                            "DarkMetalFrameDE", out_l_, uv_scale=0.5)
                        for pi in range(n_panes):
                            pu0 = uc_r - rw + pi * (pane_w + mull_w)
                            pu1 = pu0 + pane_w
                            _emit_quad_oriented(sc, [pt_hall(pu0, wy_hi, 0.060), pt_hall(pu1, wy_hi, 0.060),
                                                     pt_hall(pu1, wy_hi + 0.64, 0.060), pt_hall(pu0, wy_hi + 0.64, 0.060)],
                                                "THA7WindowAtlasDE", out_l_, uv_rect=(0.05, 0.05, 0.45, 0.52))
                if (is_main or is_second) and L >= 8.5:
                    # two galvanized rainwater downpipes at facade corners (guarded off asphalt)
                    for u_dp in (0.38, L - 0.38):
                        dp_x, _, dp_z = pt_hall(u_dp, 0.0, 0.11)
                        if sc.is_asphalt(dp_x, dp_z) or sc.is_asphalt(dp_x + nx_ * 0.12, dp_z + nz_ * 0.12):
                            continue
                        dp_gy = sc.ground_y(dp_x, dp_z)
                        dp_w = pt_hall(u_dp, dp_gy, 0.11)
                        dp_l = sc.to_local(dp_w[0], dp_w[1], dp_w[2])
                        sc.mesh.add_cylinder_world(dp_l[0], dp_l[1], dp_l[2] - 0.35, dp_l[2] + (bld_h.eave_y - dp_gy) + 0.20,
                                                   0.055, "GalvSteelDE", segs=4, cap_top=True)
                if area >= 260.0 and L >= 10.0 and (is_main or (is_second and area >= 900.0)):
                    # Cycle 7: industrial dock bollards + bay stripe markings along ground apron (S1/S2/etc.)
                    # Cycle 10: second-face bollards/stripes gated to area >= 900 m2 -> trims ~540-720 verts in N1.
                    # Cycle 13: capped at 3 bays (was 4) on S1 to reclaim ~120 verts of headroom.
                    k_bays = min(3 if block_id == "S1" else 4, max(1, int((L - 3.0) / 6.5)))
                    u_base = (L - k_bays * 4.6) * 0.5
                    for bi_b in range(k_bays + 1):
                        ub = u_base + bi_b * 4.6
                        bx_b, _, bz_b = pt_hall(ub, 0.0, 0.62)
                        if sc.is_asphalt(bx_b, bz_b):
                            continue
                        b_gy = sc.ground_y(bx_b, bz_b)
                        bl_b = sc.to_local(bx_b, b_gy, bz_b)
                        sc.mesh.add_cylinder_world(bl_b[0], bl_b[1], bl_b[2] - 0.15, bl_b[2] + 0.78, 0.075, "TactileYellowDE", segs=5, cap_top=True)
                    # white bay divider stripes on apron (strictly off asphalt, ground-conformed)
                    for bi_b in range(k_bays + 1):
                        ub = u_base + bi_b * 4.6
                        p_a = pt_hall(ub - 0.06, 0.0, 0.85)
                        p_b = pt_hall(ub + 0.06, 0.0, 0.85)
                        p_c = pt_hall(ub + 0.06, 0.0, 4.2)
                        p_d = pt_hall(ub - 0.06, 0.0, 4.2)
                        if any(sc.is_asphalt(pt_[0], pt_[2]) for pt_ in (p_a, p_b, p_c, p_d)):
                            continue
                        ys_ = [sc.ground_y(pt_[0], pt_[2]) for pt_ in (p_a, p_b, p_c, p_d)]
                        if max(ys_) - min(ys_) > 0.12:
                            continue
                        l_a = sc.to_local(p_a[0], sc.ground_y(p_a[0], p_a[2]) + 0.032, p_a[2])
                        l_b = sc.to_local(p_b[0], sc.ground_y(p_b[0], p_b[2]) + 0.032, p_b[2])
                        l_c = sc.to_local(p_c[0], sc.ground_y(p_c[0], p_c[2]) + 0.032, p_c[2])
                        l_d = sc.to_local(p_d[0], sc.ground_y(p_d[0], p_d[2]) + 0.032, p_d[2])
                        sc.mesh.add_quad_auto_uv(l_a, l_b, l_c, l_d, "RM_ZebraWhiteDE", uv_scale=1.0, force_up=True)
                # Cycle 10/11: wall-mounted HVAC condenser box on main & second faces of large halls
                # (S1/S2/N2/N3/M3/S3). Second faces sit above ground-floor windows; main faces sit in
                # the clear gap between the floor-0 and floor-1 window rows (floors >= 2).
                if is_second and L >= 18.0:
                    _want_hvac = (
                        (block_id == "S1" and area >= 9000.0)
                        or (block_id == "S2" and area >= 500.0)
                        or (block_id in ("N2", "N3", "M3", "S3") and area >= 1000.0)
                    )
                    if _want_hvac:
                        _emit_wall_hvac(sc, fr, u_off + (L - 2.0 * u_off) * 0.34,
                                        bld_h.plinth_top_y + 0.78 * floor_h + 1.00)
                if is_main and floors >= 2 and L >= 18.0 and not has_shop:
                    _want_hvac_m = (
                        (block_id == "S1" and area >= 5000.0)
                        or (block_id == "S2" and area >= 500.0)
                        or (block_id in ("N2", "N3", "M3", "S3") and area >= 1000.0)
                    )
                    if _want_hvac_m:
                        _emit_wall_hvac(sc, fr, u_off + usable * 0.10,
                                        bld_h.plinth_top_y + floor_h * 1.01)
                continue

            # Cycle 9: lightweight pale cladding skin + concrete base-band on long Tier A hall walls
            # (way/198873007 etc. were skipped before and read near-black in noon shadow).
            if is_hall and not is_slab and L >= 10.0:
                ux_, uz_, nx_, nz_ = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                p0x_, p0z_ = fr["p0"]
                out_l_ = (nx_, -nz_, 0.0)

                def pt_ht(u, y, d):
                    return (p0x_ + ux_ * u + nx_ * d, y, p0z_ + uz_ * u + nz_ * d)

                _emit_quad_oriented(sc, [pt_ht(u_off, bld_h.plinth_top_y - 0.15, 0.013), pt_ht(L - u_off, bld_h.plinth_top_y - 0.15, 0.013),
                                         pt_ht(L - u_off, bld_h.plinth_top_y + 0.34, 0.013), pt_ht(u_off, bld_h.plinth_top_y + 0.34, 0.013)],
                                    "HallBaseDE", out_l_, uv_scale=0.4)
                y_s_lo = bld_h.plinth_top_y + 0.36
                y_s_hi = bld_h.eave_y - 0.95
                if y_s_hi - y_s_lo > 0.8:
                    _emit_quad_oriented(sc, [pt_ht(u_off, y_s_lo, 0.011), pt_ht(L - u_off, y_s_lo, 0.011),
                                             pt_ht(L - u_off, y_s_hi, 0.011), pt_ht(u_off, y_s_hi, 0.011)],
                                        "HallCladdingDE", out_l_, uv_scale=0.4)
            # Cycle 10: wall-mounted HVAC condenser on second face of large Tier A halls (S1/S2/N2/N3/M3/S3)
            if is_hall and not is_slab and is_second and L >= 18.0:
                _want_hvac_a = (
                    (block_id == "S1" and area >= 3000.0)
                    or (block_id == "S2" and area >= 500.0)
                    or (block_id in ("N2", "N3", "M3", "S3") and area >= 1000.0)
                )
                if _want_hvac_a:
                    _nb_est = max(2, min(5, int(round(usable / 6.8))))
                    _emit_wall_hvac(sc, fr, u_off + usable * (1.0 / _nb_est),
                                    bld_h.plinth_top_y + 0.78 * floor_h + 1.00)
            # Cycle 11: main-facade wall HVAC in the gap between floor-0 and floor-1 window rows
            if is_hall and not is_slab and is_main and floors >= 2 and L >= 18.0 and not shop_name:
                _want_hvac_ma = (
                    (block_id == "S1" and area >= 5000.0)
                    or (block_id == "S2" and area >= 500.0)
                    or (block_id in ("N2", "N3", "M3", "S3") and area >= 1000.0)
                )
                if _want_hvac_ma:
                    _nb_ma = max(1, min(5, int(round(usable / 6.8))))
                    _y_hv = bld_h.plinth_top_y + 0.5 * floor_h + 1.56
                    _emit_wall_hvac(sc, fr, u_off + usable * (1.0 / _nb_ma), _y_hv)
                    if _nb_ma >= 4 and (block_id not in ("S1", "S2") or area >= 9000.0):
                        # Cycle 12: second HVAC unit spaced one bay along the main facade (only on very large halls; S1/S2 kept lean)
                        _emit_wall_hvac(sc, fr, u_off + usable * (2.0 / _nb_ma), _y_hv)

            # Residential / Tier A / small commercial
            if tier == "A":
                bay_w = 6.8 if (is_main and is_hall) else (6.5 if is_main else (7.5 if is_second else 8.8))
                max_bays = 5 if (is_main and is_hall) else (4 if is_main else 3)
            else:
                bay_w = 6.6 if (is_main and is_hall) else (6.2 if is_main else (7.0 if is_second else 8.0))
                max_bays = 4 if is_main else (3 if is_second else 2)
            nb = max(1, min(max_bays, int(round(usable / bay_w))))
            start_fl = 1 if (has_shop and is_main) else 0
            if floors <= start_fl:
                continue
            ww = min(1.46 if (is_main and is_hall) else (1.32 if is_main else 1.16), (usable / max(1, nb)) * 0.52)
            wh = min(1.48, floor_h - 1.00)
            if wh < 0.62:
                continue
            wstyle = "casement" if (is_main and idx % 2 == 0) else ("simple" if not is_main else ("raffstore" if idx % 7 == 0 else "casement"))
            for fl in range(start_fl, floors):
                fl_y0 = bld_h.plinth_top_y + fl * floor_h
                wy0 = fl_y0 + (0.82 if tier == "A" else 0.78)
                if wy0 + wh > bld_h.eave_y - 0.22:
                    wy0 = max(fl_y0 + 0.28, bld_h.eave_y - 0.22 - wh)
                if wy0 < bld_h.plinth_top_y - 0.05:
                    continue
                for b in range(nb):
                    uc = u_off + usable * (b + 0.5) / nb
                    if tier == "A":
                        _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style=wstyle)
                    elif is_main or is_second:
                        use_mull = is_main and (nb <= 3) and (idx % 2 == 0)
                        _emit_compact_window(sc, fr, uc, wy0, ww, wh, frame_mat, mullion=use_mull)
                    else:
                        _emit_lod_window(sc, fr, uc, wy0, ww, wh, frame_mat)

    # Tier A details: entry door, commercial hull extras
    if tier == "A":
        if allow_door and (not has_shop) and floors >= 2 and edge_lens[1][1] >= 7.0 and idx % 2 == 0:
            try:
                fr2 = bld_h.faces[str(second_edge)]
                _emit_door(sc, fr2, fr2["L"] * 0.5, floor_h, frame_mat="DarkMetalFrameDE")
            except Exception:
                pass
        if is_hall and edge_lens[0][1] >= 10.0 and not shop_name:
            try:
                fr_m = bld_h.faces[str(main_edge)]
                n_doors = min(3, max(1, int((fr_m["L"] - 2.0) / 8.0)))
                for di in range(n_doors):
                    uc = 2.4 + (fr_m["L"] - 4.8) * (di + 0.5) / n_doors
                    _emit_loading_door(sc, fr_m, uc, bld_h.plinth_top_y + 0.08, ww=3.3, wh=min(3.1, floor_h * 0.86))
                _emit_fascia_band(sc, fr_m, 1.2, fr_m["L"] - 1.2,
                                  bld_h.plinth_top_y + floor_h * 0.78, h=0.64,
                                  mat="RedSteelDE" if idx % 2 == 0 else "SpandrelPanelDE")
            except Exception:
                pass

    # Roof details: HVAC + solar + Cycle 5 industrial skylight strips/smoke vents on flat roofs
    roof_top = bld_h.eave_y + (0.18 if roof == "flat" else max(0.7, roof_add))
    if roof == "flat" and area >= 85.0:
        try:
            if is_hall or is_slab or idx % 2 == 0:
                w_b = min(3.2, max(1.3, area * 0.035))
                h_b = 1.05 if is_hall else 0.78
                _add_world_box(sc, cx - w_b * 0.5, roof_top, cz - w_b * 0.42,
                               cx + w_b * 0.5, roof_top + h_b, cz + w_b * 0.42, "plaster_grey_de")
                if is_hall and area >= 220.0:
                    # Cycle 5 industrial roofscape: 2 linear skylight strips (GalvSteelDE) aligned with ridge
                    tx_r, tz_r = e_long0["ux"], e_long0["uz"]
                    nx_r, nz_r = -tz_r, tx_r
                    slen = min(9.5, max(3.6, e_long0["L"] * 0.34))
                    for k_sky, lat in enumerate((-w_b * 1.1 - 0.6, w_b * 1.1 + 0.6)):
                        yaw_r = math.atan2(-tz_r, tx_r)
                        _add_box_rot(sc, cx + nx_r * lat, roof_top + 0.10, cz + nz_r * lat,
                                     slen, 0.16, 1.05, yaw_r, "GalvSteelDE", uv_scale=0.5)
                    # roof exhaust stack / smoke vent box
                    vx_r = cx - tx_r * (min(4.0, e_long0["L"] * 0.24)) + nx_r * (w_b * 0.45)
                    vz_r = cz - tz_r * (min(4.0, e_long0["L"] * 0.24)) + nz_r * (w_b * 0.45)
                    _add_world_box(sc, vx_r - 0.36, roof_top, vz_r - 0.36, vx_r + 0.36, roof_top + 0.95, vz_r + 0.36, "DarkMetalFrameDE")
                    _add_world_box(sc, vx_r - 0.46, roof_top + 0.92, vz_r - 0.46, vx_r + 0.46, roof_top + 1.04, vz_r + 0.46, "GalvSteelDE")
                if is_hall and area >= 420.0:
                    _add_world_box(sc, cx + w_b * 0.35, roof_top, cz - w_b * 1.35,
                                   cx + w_b * 1.25, roof_top + 0.75, cz - w_b * 0.75, "GalvSteelDE")
                    if idx % 2 == 0:
                        _add_world_box(sc, cx - w_b * 1.4, roof_top + 0.08, cz + 1.2,
                                       cx + w_b * 1.4, roof_top + 0.22, cz + 3.7, "SolarPanelDE")
                elif (not is_slab) and area >= 130.0 and idx % 3 == 0:
                    # lean single roof monitor / skylight on mid-size commercial flat roofs
                    _add_world_box(sc, cx - 2.0, roof_top + 0.05, cz + 0.9,
                                   cx + 2.0, roof_top + 0.22, cz + 2.0, "GalvSteelDE")
                elif is_slab and idx % 2 == 0:
                    _add_world_box(sc, cx - 2.2, roof_top + 0.06, cz - 1.8,
                                   cx + 2.2, roof_top + 0.20, cz + 1.8, "SolarPanelDE")
        except Exception:
            pass
    elif roof in ("gable", "hip") and floors >= 2 and idx % 3 == 0:
        try:
            _add_world_box(sc, cx - 0.30, bld_h.eave_y + roof_add * 0.18,
                           cz - 0.30, cx + 0.30, bld_h.eave_y + roof_add + 0.62, cz + 0.30, "brick_red_de")
        except Exception:
            pass

    return bld_h


# ---------------------------------------------------------------------------
# HERO 1: Immanuel-Kirche (enhanced Gothic church + churchyard, Cycle 3)
# ---------------------------------------------------------------------------
def _make_gedenk_plaque_tex(sc: MapScene) -> str:
    """Crisp PIL engraved bronze dedication plaque texture (baseline SOF0 JPEG, real TTF bold)."""
    key = "ShopSign_ks089_gedenkstein_tafel_c4"
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        W, H = 512, 320
        im = Image.new("RGB", (W, H), (42, 31, 19))
        dr = ImageDraw.Draw(im)
        # Brushed bronze frame border (double rule)
        dr.rectangle([8, 8, W - 9, H - 9], outline=(206, 170, 92), width=7)
        dr.rectangle([24, 24, W - 25, H - 25], outline=(150, 118, 58), width=3)
        # Subtle patina speckles inside frame
        rng = random.Random(1945)
        for _ in range(90):
            px = rng.randint(34, W - 36)
            py = rng.randint(34, H - 36)
            c = rng.choice([(58, 46, 28), (36, 58, 46), (70, 54, 30)])
            dr.rectangle([px, py, px + rng.randint(2, 7), py + rng.randint(1, 4)], fill=c)
        # Engraved lettering (real system TTF bold + dark shadow offset for chiselled bronze look)
        f_title = _c4_font(58)
        f_mid = _c4_font(34)
        f_small = _c4_font(26)
        lines = [
            ("GEDENKSTEIN", f_title, 48),
            ("AM FORSTBACHWEG", f_mid, 122),
            ("KASSEL - FORSTFELD", f_small, 180),
            ("ERINNERUNG 1945", f_small, 230),
        ]
        for txt, font, cy in lines:
            _c4_draw_centered(dr, (24, cy + 3, W - 24, cy + 55), txt, font, (22, 15, 8))
            _c4_draw_centered(dr, (24, cy, W - 24, cy + 52), txt, font, (228, 196, 118))
        # Small bronze wreath emblem at bottom
        cxw, cyw = W // 2, 282
        dr.ellipse([cxw - 26, cyw - 16, cxw + 26, cyw + 16], outline=(198, 164, 90), width=4)
        dr.line([cxw - 10, cyw, cxw + 10, cyw], fill=(198, 164, 90), width=4)
        dr.line([cxw, cyw - 10, cxw, cyw + 10], fill=(198, 164, 90), width=4)
        _save_baseline_jpeg(im, path, quality=90)
    return key


def _build_immanuel_kirche(sc: MapScene):
    """Bespoke white-rendered parish church: slate gable nave with Cycle 3 roof dormers, aligned stepped
    buttresses, pointed-arch nave windows, bell tower with corner pinnacles + spire + clock dials,
    west portal + steps, churchyard forecourt/wall/gate piers + Cycle 3 churchyard cross & memorial."""
    cx, cz = 9609.35, -4452.5
    ux, uz = 0.8146, -0.5805
    vx, vz = 0.5805, 0.8146
    gy = sc.ground_y(cx, cz)
    base = gy - 1.6
    eave = gy + 8.3
    ridge = gy + 14.8
    mesh = sc.mesh

    def W(a, b, wy):
        return (cx + ux * a + vx * b, wy, cz + uz * a + vz * b)

    def L(a, b, wy):
        return sc.to_local(cx + ux * a + vx * b, wy, cz + uz * a + vz * b)

    def wquad(p_world_list, mat, out_l, uv_scale=0.30, double=False):
        _emit_quad_oriented(sc, p_world_list, mat, out_l, uv_scale=uv_scale, double_sided=double)

    a0, a1, b0, b1 = -9.4, 9.4, -5.2, 5.2

    def wp(a, b, wy):
        return (cx + ux * a + vx * b, wy, cz + uz * a + vz * b)

    # Nave walls
    wquad([wp(a0, b1, base), wp(a1, b1, base), wp(a1, b1, eave), wp(a0, b1, eave)], "plaster_cream_de", (vx, -vz, 0.0))
    wquad([wp(a1, -b1, base), wp(a0, -b1, base), wp(a0, -b1, eave), wp(a1, -b1, eave)], "plaster_cream_de", (-vx, vz, 0.0))
    wquad([wp(a0, -b1, base), wp(a0, b1, base), wp(a0, b1, eave), wp(a0, -b1, eave)], "plaster_cream_de", (-ux, uz, 0.0))
    wquad([wp(a1, b1, base), wp(a1, -b1, base), wp(a1, -b1, eave), wp(a1, b1, eave)], "plaster_cream_de", (ux, -uz, 0.0))

    # East & West gable triangles
    mesh.add_tri_world(L(a0, -b1, eave), L(a0, b1, eave), L(a0, 0.0, ridge), "plaster_cream_de")
    mesh.add_tri_world(L(a1, b1, eave), L(a1, -b1, eave), L(a1, 0.0, ridge), "plaster_cream_de")

    # Slate gable roof slopes with 0.65 m overhang
    ov = 0.65
    wquad([wp(a0 - 0.7, b1 + ov, eave - 0.15), wp(a1 + 0.7, b1 + ov, eave - 0.15),
           wp(a1 + 0.7, 0.0, ridge), wp(a0 - 0.7, 0.0, ridge)],
          "roof_slate_de", (vx * 0.7, -vz * 0.7, 0.7), uv_scale=0.26)
    wquad([wp(a1 + 0.7, -b1 - ov, eave - 0.15), wp(a0 - 0.7, -b1 - ov, eave - 0.15),
           wp(a0 - 0.7, 0.0, ridge), wp(a1 + 0.7, 0.0, ridge)],
          "roof_slate_de", (-vx * 0.7, vz * 0.7, 0.7), uv_scale=0.26)

    # Cycle 3 FIX: _add_box_rot local +X maps to (cos y, -sin y) -> align with +u need atan2(-uz, ux)
    yaw_u = math.atan2(-uz, ux)
    yaw_v = math.atan2(-vz, vx)

    # Slate ridge cap (now correctly aligned with nave axis)
    _add_box_rot(sc, cx, ridge + 0.12, cz, 19.8, 0.22, 0.32, yaw_u, "SlateDarkDE", uv_scale=0.4)

    # Gold cross on east gable apex
    ep_ridge = wp(a0 - 0.35, 0.0, ridge + 0.15)
    epl = sc.to_local(ep_ridge[0], ep_ridge[1], ep_ridge[2])
    mesh.add_cylinder_world(epl[0], epl[1], epl[2], epl[2] + 1.45, 0.05, "CrossGoldDE", segs=6, cap_top=True)
    # Cross arm aligned along nave width (v axis)
    _add_box_rot(sc, ep_ridge[0], ep_ridge[1] + 0.95, ep_ridge[2], 0.72, 0.07, 0.07, math.atan2(-vz, vx), "CrossGoldDE")

    # --- Cycle 3: Slate roof dormers (3 per slope on the long nave slopes) ---
    def emit_dormer(side, a_d, dorm_w=1.35, dorm_h=1.25, dorm_d=1.45):
        # Roof plane: from eave at |b|=b1 up to ridge at |b|=0; slope = (ridge-eave)/b1 = 1.25
        slope = (ridge - eave) / b1
        # Front of dormer sits on roof slope 1.15 m above eave line (inside roof footprint)
        d_in = 1.15
        b_front = side * (b1 - d_in)
        y_roof_front = eave + slope * d_in
        y_front_base = y_roof_front - 0.05
        y_eave_d = y_front_base + 1.80
        y_apex_d = y_eave_d + 1.15
        out_d = (vx * side, -vz * side, 0.0)
        # Front dormer cheek walls (white) + slate gable roof
        def dp(a, d_off, wy):
            return (cx + ux * a + vx * (b_front + side * d_off), wy, cz + uz * a + vz * (b_front + side * d_off))
        # Front face plaster + THA7 window
        wquad([dp(a_d - dorm_w * 0.5, 0.0, y_front_base), dp(a_d + dorm_w * 0.5, 0.0, y_front_base),
               dp(a_d + dorm_w * 0.5, 0.0, y_eave_d), dp(a_d - dorm_w * 0.5, 0.0, y_eave_d)],
              "plaster_cream_de", out_d, uv_scale=0.4)
        # Triangular gable front
        l0 = sc.to_local(*dp(a_d - dorm_w * 0.5, 0.0, y_eave_d))
        l1 = sc.to_local(*dp(a_d + dorm_w * 0.5, 0.0, y_eave_d))
        la = sc.to_local(*dp(a_d, 0.0, y_apex_d))
        n_front = (out_d[0], out_d[1], 0.0)
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (la[0] - l0[0], la[1] - l0[1], la[2] - l0[2])
        cn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        if cn[0] * n_front[0] + cn[1] * n_front[1] + cn[2] * n_front[2] < 0:
            mesh.add_tri_world(l0, la, l1, "plaster_cream_de")
        else:
            mesh.add_tri_world(l0, l1, la, "plaster_cream_de")
        # Window (frame + glass) on dormer front
        wquad([dp(a_d - 0.44, 0.05, y_front_base + 0.14), dp(a_d + 0.44, 0.05, y_front_base + 0.14),
               dp(a_d + 0.44, 0.05, y_eave_d - 0.10), dp(a_d - 0.44, 0.05, y_eave_d - 0.10)],
              "WhiteFrameDE", out_d, uv_scale=0.5)
        _emit_quad_oriented(sc, [dp(a_d - 0.34, 0.08, y_front_base + 0.24), dp(a_d + 0.34, 0.08, y_front_base + 0.24),
                                 dp(a_d + 0.34, 0.08, y_eave_d - 0.20), dp(a_d - 0.34, 0.08, y_eave_d - 0.20)],
                            "THA7WindowAtlasDE", out_d, uv_rect=(0.05, 0.05, 0.45, 0.95))
        # Back ridge point 1.45 m further up the slope (toward ridge) where it merges into main roof
        back_c = (dp(a_d, -1.45, y_apex_d)[0], y_apex_d - 0.10, dp(a_d, -1.45, y_apex_d)[2])
        front_l = dp(a_d - dorm_w * 0.5 - 0.08, 0.06, y_eave_d - 0.06)
        front_r = dp(a_d + dorm_w * 0.5 + 0.08, 0.06, y_eave_d - 0.06)
        front_a = dp(a_d, 0.06, y_apex_d + 0.04)
        back_ld = (back_c[0] - ux * (dorm_w * 0.5 + 0.08), back_c[1], back_c[2] - uz * (dorm_w * 0.5 + 0.08))
        back_rd = (back_c[0] + ux * (dorm_w * 0.5 + 0.08), back_c[1], back_c[2] + uz * (dorm_w * 0.5 + 0.08))
        up = (out_d[0] * 0.5, 0.8, out_d[2] * 0.5)
        # Left & right roof planes (triangles or quads) in slate
        for sgn, fl, bl in ((-1.0, front_l, back_ld), (1.0, front_r, back_rd)):
            side_n = (ux * sgn * 0.5 + out_d[0] * 0.3, 0.75, uz * sgn * 0.5 + out_d[2] * 0.3)
            l_pts = [sc.to_local(front_a[0], front_a[1], front_a[2]),
                     sc.to_local(fl[0], fl[1], fl[2]),
                     sc.to_local(bl[0], bl[1], bl[2]),
                     sc.to_local(back_c[0], back_c[1], back_c[2])]
            e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
            e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
            cn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            if cn[0] * side_n[0] + cn[1] * side_n[1] + cn[2] * side_n[2] < 0:
                l_pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
            uvm = float(mesh.uv_meters)
            du = math.hypot(fl[0] - front_a[0], fl[2] - front_a[2]) / uvm
            dv = math.hypot(back_c[0] - front_a[0], back_c[2] - front_a[2]) / uvm
            mesh.add_face([mesh.add_vert(*pp) for pp in l_pts], "roof_slate_de",
                          uvs=[(0, 0), (du, 0), (du, dv), (0, dv)], smooth=False)
        # Cycle 4: slate-clad dormer cheeks (vertical triangular side planes in SlateDarkDE)
        # + lead flashing strip along roof-dormer junction and gable ridge.
        uvm = float(mesh.uv_meters)
        for sgn, fl, bl in ((-1.0, front_l, back_ld), (1.0, front_r, back_rd)):
            ch_n = (ux * sgn * 0.85 + out_d[0] * 0.20, 0.10, uz * sgn * 0.85 + out_d[2] * 0.20)
            # vertical triangular cheek from eave level up to dormer roof slope edge
            c_top_a = dp(a_d + sgn * (dorm_w * 0.5), 0.02, y_eave_d)
            c_top_b = dp(a_d + sgn * (dorm_w * 0.5), -1.42, y_apex_d - 0.08)
            c_bot_a = dp(a_d + sgn * (dorm_w * 0.5), 0.02, y_front_base - 0.15)
            c_bot_b = dp(a_d + sgn * (dorm_w * 0.5), -1.42, y_front_base + 0.55)
            pts_ch = [c_bot_a, c_bot_b, c_top_b, c_top_a]
            _emit_quad_oriented(sc, pts_ch, "SlateDarkDE", ch_n, uv_scale=0.45)
        # Lead flashing collar along dormer front eave & apron
        fl_l = dp(a_d - dorm_w * 0.5 - 0.10, 0.09, y_eave_d + 0.02)
        fl_r = dp(a_d + dorm_w * 0.5 + 0.10, 0.09, y_eave_d + 0.02)
        _emit_quad_oriented(sc,
                            [dp(a_d - dorm_w * 0.5 - 0.10, 0.07, y_eave_d - 0.14),
                             dp(a_d + dorm_w * 0.5 + 0.10, 0.07, y_eave_d - 0.14),
                             dp(a_d + dorm_w * 0.5 + 0.10, 0.11, y_eave_d + 0.01),
                             dp(a_d - dorm_w * 0.5 - 0.10, 0.11, y_eave_d + 0.01)],
                            "LeadFlashingDE", out_d, uv_scale=0.6)
        # Gable apex finial cross on dormer front (small dark metal finial)
        fin_a = sc.to_local(*dp(a_d, 0.10, y_apex_d))
        mesh.add_cylinder_world(fin_a[0], fin_a[1], fin_a[2] - 0.05, fin_a[2] + 0.38, 0.028, "SlateDarkDE", segs=5, cap_top=True)
        _add_box_rot(sc, dp(a_d, 0.10, y_apex_d + 0.24)[0], dp(a_d, 0.10, y_apex_d + 0.24)[1],
                     dp(a_d, 0.10, y_apex_d + 0.24)[2], 0.24, 0.045, 0.045, math.atan2(-vz, vx), "SlateDarkDE")

    for sgn in (1, -1):
        for a_d in (-5.4, 0.0, 5.4):
            emit_dormer(sgn, a_d)

    # Side aisle / choir annex on NE side (b 5.2 .. 7.25, a -2.2 .. 5.8)
    sa0, sa1, sb1 = -2.2, 5.8, 7.25
    sae = gy + 5.8
    wquad([wp(sa0, sb1, base), wp(sa1, sb1, base), wp(sa1, sb1, sae), wp(sa0, sb1, sae)], "plaster_cream_de", (vx, -vz, 0.0))
    wquad([wp(sa0, b1, base), wp(sa0, sb1, base), wp(sa0, sb1, sae), wp(sa0, b1, sae)], "plaster_cream_de", (-ux, uz, 0.0))
    wquad([wp(sa1, sb1, base), wp(sa1, b1, base), wp(sa1, b1, sae), wp(sa1, sb1, sae)], "plaster_cream_de", (ux, -uz, 0.0))
    wquad([wp(sa0 - 0.35, sb1 + 0.4, sae + 0.95), wp(sa1 + 0.35, sb1 + 0.4, sae + 0.95),
           wp(sa1 + 0.35, b1, eave + 0.30), wp(sa0 - 0.35, b1, eave + 0.30)],
          "roof_slate_de", (vx * 0.55, -vz * 0.55, 0.82), uv_scale=0.26)

    # Bell tower at SE corner: a in [5.1, 9.7], b in [1.3, 5.9]
    ta0, ta1, tb0, tb1 = 5.1, 9.7, 1.3, 5.9
    t_top = gy + 17.2
    spire_top = gy + 25.2
    for pa, pb, qa, qb, out_n in (
        (ta0, tb1, ta1, tb1, (vx, -vz, 0.0)),
        (ta1, tb0, ta0, tb0, (-vx, vz, 0.0)),
        (ta1, tb1, ta1, tb0, (ux, -uz, 0.0)),
        (ta0, tb0, ta0, tb1, (-ux, uz, 0.0)),
    ):
        wquad([wp(pa, pb, base), wp(qa, qb, base), wp(qa, qb, t_top), wp(pa, pb, t_top)], "plaster_cream_de", out_n)
    tc = ((ta0 + ta1) * 0.5, (tb0 + tb1) * 0.5)
    tcx, tcz = cx + ux * tc[0] + vx * tc[1], cz + uz * tc[0] + vz * tc[1]
    for cy_band, hw in ((t_top - 0.45, 2.85), (gy + 10.2, 2.65)):
        _add_world_box(sc, tcx - hw, cy_band, tcz - hw, tcx + hw, cy_band + 0.26, tcz + hw, "ChurchTrimDE")
    phw = (ta1 - ta0) * 0.5
    phd = (tb1 - tb0) * 0.5
    for sa in (-1, 1):
        for sb in (-1, 1):
            pa, pb = tc[0] + sa * (phw - 0.32), tc[1] + sb * (phd - 0.32)
            px, pz = cx + ux * pa + vx * pb, cz + uz * pa + vz * pb
            _add_world_box(sc, px - 0.26, t_top - 0.15, pz - 0.26, px + 0.26, t_top + 1.55, pz + 0.26, "ChurchTrimDE")
            ap_l = sc.to_local(px, t_top + 2.75, pz)
            base_y = t_top + 1.55
            for ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
                p1x, p1z = px + 0.38 * math.cos(ang), pz + 0.38 * math.sin(ang)
                p2x, p2z = px + 0.38 * math.cos(ang + math.pi * 0.5), pz + 0.38 * math.sin(ang + math.pi * 0.5)
                mesh.add_tri_world(sc.to_local(p1x, base_y, p1z), sc.to_local(p2x, base_y, p2z), ap_l, "roof_slate_de")

    # Belfry louver screens + gold clock dials on all 4 tower faces
    for pa, pb, qa, qb in ((ta0, tb1, ta1, tb1), (ta1, tb0, ta0, tb0), (ta1, tb1, ta1, tb0), (ta0, tb0, ta0, tb1)):
        du_a, du_b = qa - pa, qb - pb
        dl = math.hypot(du_a, du_b) or 1.0
        nu_a, nu_b = (du_b / dl), (-du_a / dl)
        mid_a, mid_b = 0.5 * (pa + qa), 0.5 * (pb + qb)
        if nu_a * (mid_a - tc[0]) + nu_b * (mid_b - tc[1]) < 0:
            nu_a, nu_b = -nu_a, -nu_b
        out_l = (ux * nu_a + vx * nu_b, -(uz * nu_a + vz * nu_b), 0.0)

        def T(u, wy, out=0.08):
            return W(mid_a + (du_a / dl) * u + nu_a * out, mid_b + (du_b / dl) * u + nu_b * out, wy)

        _emit_quad_oriented(sc, [T(-1.0, gy + 12.6), T(1.0, gy + 12.6), T(1.0, gy + 15.9), T(-1.0, gy + 15.9)],
                            "DarkMetalFrameDE", out_l, uv_scale=0.6)
        for k in range(4):
            yy = gy + 13.2 + k * 0.68
            _emit_quad_oriented(sc, [T(-0.92, yy, 0.11), T(0.92, yy, 0.11), T(0.92, yy + 0.14, 0.12), T(-0.92, yy + 0.14, 0.12)],
                                "SlateDarkDE", out_l, uv_scale=0.6)
        _emit_quad_oriented(sc, [T(-0.82, gy + 9.2), T(0.82, gy + 9.2), T(0.82, gy + 10.9), T(-0.82, gy + 10.9)],
                            "DarkMetalFrameDE", out_l, uv_scale=0.7)
        _emit_quad_oriented(sc, [T(-0.58, gy + 9.42), T(0.58, gy + 9.42), T(0.58, gy + 10.68), T(-0.58, gy + 10.68)],
                            "CrossGoldDE", out_l, uv_scale=0.9)
        _emit_quad_oriented(sc, [T(-0.05, gy + 9.5, 0.11), T(0.05, gy + 9.5, 0.11), T(0.05, gy + 10.58, 0.11), T(-0.05, gy + 10.58, 0.11)],
                            "DarkMetalFrameDE", out_l, uv_scale=0.7)
        _emit_quad_oriented(sc, [T(-0.42, gy + 10.02, 0.12), T(0.42, gy + 10.02, 0.12), T(0.42, gy + 10.12, 0.12), T(-0.42, gy + 10.12, 0.12)],
                            "DarkMetalFrameDE", out_l, uv_scale=0.7)

    # Slate pyramidal spire + gold finial + cross
    s_hw = (ta1 - ta0) * 0.5 + 0.25
    s_hd = (tb1 - tb0) * 0.5 + 0.25
    apex = W(tc[0], tc[1], spire_top)
    c_tl = W(tc[0] - s_hw, tc[1] - s_hd, t_top + 0.05)
    c_tr = W(tc[0] + s_hw, tc[1] - s_hd, t_top + 0.05)
    c_br = W(tc[0] + s_hw, tc[1] + s_hd, t_top + 0.05)
    c_bl = W(tc[0] - s_hw, tc[1] + s_hd, t_top + 0.05)
    for p0, p1 in ((c_tl, c_tr), (c_tr, c_br), (c_br, c_bl), (c_bl, c_tl)):
        mesh.add_tri_world(sc.to_local(*p0), sc.to_local(*p1), sc.to_local(*apex), "roof_slate_de")
    fin = sc.to_local(tcx, spire_top, tcz)
    mesh.add_cylinder_world(fin[0], fin[1], fin[2] - 0.3, fin[2] + 2.1, 0.065, "CrossGoldDE", segs=8, cap_top=True)
    _add_box_rot(sc, tcx, spire_top + 1.35, tcz, 1.15, 0.09, 0.09, 1.0, "CrossGoldDE")
    _add_box_rot(sc, tcx, spire_top + 1.35, tcz, 1.15, 0.09, 0.09, 0.3, "CrossGoldDE")

    # Stepped Gothic buttresses along both long nave faces + aisle (now aligned with nave axis)
    for side in (1, -1):
        for a_pos in (-8.6, -5.4, -1.8, 1.8, 5.2, 8.6):
            bx = cx + ux * a_pos + vx * (side * (b1 + 0.36))
            bz = cz + uz * a_pos + vz * (side * (b1 + 0.36))
            _add_box_rot(sc, bx, (base + gy + 3.6) * 0.5, bz, 0.88, (gy + 3.6) - base, 0.78, yaw_u, "ChurchTrimDE", uv_scale=0.4)
            _add_box_rot(sc, bx, gy + 4.65, bz, 0.62, 2.1, 0.54, yaw_u, "ChurchTrimDE", uv_scale=0.4)
            _add_box_rot(sc, bx, gy + 5.85, bz, 0.42, 0.42, 0.36, yaw_u, "ChurchTrimDE", uv_scale=0.4)
    for a_pos in (-2.0, 1.8, 5.4):
        bx = cx + ux * a_pos + vx * (sb1 + 0.32)
        bz = cz + uz * a_pos + vz * (sb1 + 0.32)
        _add_box_rot(sc, bx, (base + gy + 2.9) * 0.5, bz, 0.72, (gy + 2.9) - base, 0.62, yaw_u, "ChurchTrimDE", uv_scale=0.4)

    # Tall pointed-arch nave windows along both long faces (5 bays each)
    for side in (1, -1):
        b_face = side * b1
        for a_pos in (-7.2, -4.1, -1.0, 1.9, 4.7):
            def wp2(a, wy, out=0.07, bf=b_face, sd=side):
                return (cx + ux * a + vx * (bf + sd * out),
                        wy, cz + uz * a + vz * (bf + sd * out))
            out_l = (vx * side, -vz * side, 0.0)
            u_a, u_b = a_pos - 0.64, a_pos + 0.64
            _emit_quad_oriented(sc, [wp2(u_a - 0.18, gy + 2.25), wp2(u_b + 0.18, gy + 2.25),
                                     wp2(u_b + 0.18, gy + 6.75), wp2(u_a - 0.18, gy + 6.75)],
                                "ChurchTrimDE", out_l, uv_scale=0.6)
            mesh.add_tri_world(sc.to_local(*wp2(u_a - 0.18, gy + 6.75)), sc.to_local(*wp2(u_b + 0.18, gy + 6.75)),
                               sc.to_local(*wp2(a_pos, gy + 7.65)), "ChurchTrimDE")
            _emit_quad_oriented(sc, [wp2(u_a, gy + 2.45, 0.09), wp2(u_b, gy + 2.45, 0.09),
                                     wp2(u_b, gy + 6.35, 0.09), wp2(u_a, gy + 6.35, 0.09)],
                                "THA7WindowAtlasDE", out_l, uv_rect=(0.05, 0.05, 0.45, 0.95))
            mesh.add_tri_world(sc.to_local(*wp2(u_a, gy + 6.35, 0.09)), sc.to_local(*wp2(u_b, gy + 6.35, 0.09)),
                               sc.to_local(*wp2(a_pos, gy + 7.15, 0.09)), "THA7WindowAtlasDE")
            _emit_quad_oriented(sc, [wp2(a_pos - 0.05, gy + 2.45, 0.11), wp2(a_pos + 0.05, gy + 2.45, 0.11),
                                     wp2(a_pos + 0.05, gy + 6.35, 0.11), wp2(a_pos - 0.05, gy + 6.35, 0.11)],
                                "DarkMetalFrameDE", out_l, uv_scale=0.6)
            _emit_quad_oriented(sc, [wp2(u_a, gy + 4.45, 0.11), wp2(u_b, gy + 4.45, 0.11),
                                     wp2(u_b, gy + 4.58, 0.11), wp2(u_a, gy + 4.58, 0.11)],
                                "DarkMetalFrameDE", out_l, uv_scale=0.6)

    # Aisle windows (3)
    for a_pos in (-0.9, 1.8, 4.5):
        def ap(a, wy, out=0.08):
            return (cx + ux * a + vx * (sb1 + out), wy, cz + uz * a + vz * (sb1 + out))
        out_l = (vx, -vz, 0.0)
        _emit_quad_oriented(sc, [ap(a_pos - 0.66, gy + 1.95), ap(a_pos + 0.66, gy + 1.95),
                                 ap(a_pos + 0.66, gy + 5.05), ap(a_pos - 0.66, gy + 5.05)],
                            "ChurchTrimDE", out_l, uv_scale=0.6)
        _emit_quad_oriented(sc, [ap(a_pos - 0.50, gy + 2.15, 0.10), ap(a_pos + 0.50, gy + 2.15, 0.10),
                                 ap(a_pos + 0.50, gy + 4.85, 0.10), ap(a_pos - 0.50, gy + 4.85, 0.10)],
                            "THA7WindowAtlasDE", out_l, uv_rect=(0.05, 0.05, 0.45, 0.95))

    # West entrance portal with recessed double doors, portal gable, rose window and 3 granite steps
    out_w = (-ux, uz, 0.0)

    def ep(b, wy, out=0.10):
        return (cx + ux * (a0 - out) + vx * b, wy, cz + uz * (a0 - out) + vz * b)

    _emit_quad_oriented(sc, [ep(-1.75, gy + 0.0), ep(1.75, gy + 0.0), ep(1.75, gy + 3.55), ep(-1.75, gy + 3.55)],
                        "ChurchTrimDE", out_w, uv_scale=0.5)
    mesh.add_tri_world(sc.to_local(*ep(-1.75, gy + 3.55)), sc.to_local(*ep(1.75, gy + 3.55)), sc.to_local(*ep(0.0, gy + 5.0)), "ChurchTrimDE")
    _emit_quad_oriented(sc, [ep(-1.22, gy + 0.12, 0.14), ep(1.22, gy + 0.12, 0.14), ep(1.22, gy + 3.05, 0.14), ep(-1.22, gy + 3.05, 0.14)],
                        "DarkMetalFrameDE", out_w, uv_scale=0.7)
    _emit_quad_oriented(sc, [ep(-0.06, gy + 0.12, 0.17), ep(0.06, gy + 0.12, 0.17), ep(0.06, gy + 3.05, 0.17), ep(-0.06, gy + 3.05, 0.17)],
                        "CrossGoldDE", out_w, uv_scale=0.8)
    _emit_quad_oriented(sc, [ep(-0.55, gy + 1.15, 0.18), ep(-0.42, gy + 1.15, 0.18), ep(-0.42, gy + 1.32, 0.18), ep(-0.55, gy + 1.32, 0.18)],
                        "CrossGoldDE", out_w, uv_scale=0.8)
    _emit_quad_oriented(sc, [ep(0.42, gy + 1.15, 0.18), ep(0.55, gy + 1.15, 0.18), ep(0.55, gy + 1.32, 0.18), ep(0.42, gy + 1.32, 0.18)],
                        "CrossGoldDE", out_w, uv_scale=0.8)
    _emit_quad_oriented(sc, [ep(-0.95, gy + 6.0, 0.10), ep(0.95, gy + 6.0, 0.10), ep(0.95, gy + 8.2, 0.10), ep(-0.95, gy + 8.2, 0.10)],
                        "ChurchTrimDE", out_w, uv_scale=0.6)
    _emit_quad_oriented(sc, [ep(-0.72, gy + 6.22, 0.14), ep(0.72, gy + 6.22, 0.14), ep(0.72, gy + 7.98, 0.14), ep(-0.72, gy + 7.98, 0.14)],
                        "THA7WindowAtlasDE", out_w, uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Rose window stone mullion cross
    _emit_quad_oriented(sc, [ep(-0.045, gy + 6.22, 0.16), ep(0.045, gy + 6.22, 0.16), ep(0.045, gy + 7.98, 0.16), ep(-0.045, gy + 7.98, 0.16)],
                        "ChurchTrimDE", out_w, uv_scale=0.6)
    _emit_quad_oriented(sc, [ep(-0.72, gy + 7.06, 0.16), ep(0.72, gy + 7.06, 0.16), ep(0.72, gy + 7.15, 0.16), ep(-0.72, gy + 7.15, 0.16)],
                        "ChurchTrimDE", out_w, uv_scale=0.6)
    # Portal steps (aligned with yaw_u so long side spans width across doorway)
    for st in range(3):
        sx_c = cx + ux * (a0 - 0.35 - st * 0.42)
        sz_c = cz + uz * (a0 - 0.35 - st * 0.42)
        _add_box_rot(sc, sx_c, gy + 0.06 - st * 0.14, sz_c, 0.50, 0.22 + st * 0.12, 3.3 + st * 0.45, yaw_u, "granite_de", uv_scale=0.4)

    # Churchyard paved forecourt (west & south rings, strictly off asphalt)
    def add_pave_rect(a_lo, a_hi, b_lo, b_hi, mat="concrete_block_de", lift=0.045):
        na = max(1, int(math.ceil((a_hi - a_lo) / 3.0)))
        nb = max(1, int(math.ceil((b_hi - b_lo) / 3.0)))
        for ia in range(na):
            for ib in range(nb):
                a2, a3 = a_lo + (a_hi - a_lo) * ia / na, a_lo + (a_hi - a_lo) * (ia + 1) / na
                b2, b3 = b_lo + (b_hi - b_lo) * ib / nb, b_lo + (b_hi - b_lo) * (ib + 1) / nb
                pts = [(cx + ux * a2 + vx * b2, cz + uz * a2 + vz * b2),
                       (cx + ux * a3 + vx * b2, cz + uz * a3 + vz * b2),
                       (cx + ux * a3 + vx * b3, cz + uz * a3 + vz * b3),
                       (cx + ux * a2 + vx * b3, cz + uz * a2 + vz * b3)]
                if any(sc.is_asphalt(px, pz) for px, pz in pts):
                    continue
                mpx = sum(p[0] for p in pts) * 0.25
                mpz = sum(p[1] for p in pts) * 0.25
                if sc.is_asphalt(mpx, mpz):
                    continue
                ys = [sc.ground_y(px, pz) + lift for px, pz in pts]
                l_pts = [sc.to_local(pts[k][0], ys[k], pts[k][1]) for k in range(4)]
                mesh.add_quad_auto_uv(l_pts[0], l_pts[1], l_pts[2], l_pts[3], mat, uv_scale=0.28, force_up=True)

    add_pave_rect(-14.6, -9.6, -6.4, 6.4, mat="granite_de")
    add_pave_rect(-9.4, 5.5, -9.2, -5.4, mat="concrete_block_de")

    # Low churchyard wall along west forecourt edge (with opening for west steps)
    for b_start, b_end in ((-6.8, -1.7), (1.7, 6.8)):
        blen = b_end - b_start
        b_mid = 0.5 * (b_start + b_end)
        wx = cx + ux * (-14.9) + vx * b_mid
        wz = cz + uz * (-14.9) + vz * b_mid
        wgy = sc.ground_y(wx, wz)
        # wall runs along v (cross-wise) -> yaw for +X along v axis
        _add_box_rot(sc, wx, wgy + 0.32, wz, blen, 1.75, 0.42, yaw_v, "ChurchTrimDE", uv_scale=0.4)
        _add_box_rot(sc, wx, wgy + 1.26, wz, blen + 0.12, 0.14, 0.52, yaw_v, "granite_de", uv_scale=0.4)
    for b_side in (-1.9, 1.9):
        wx = cx + ux * (-14.9) + vx * b_side
        wz = cz + uz * (-14.9) + vz * b_side
        wgy = sc.ground_y(wx, wz)
        _add_box_rot(sc, wx, wgy + 0.72, wz, 0.66, 2.6, 0.66, yaw_u, "ChurchTrimDE", uv_scale=0.4)
        _add_box_rot(sc, wx, wgy + 2.12, wz, 0.82, 0.18, 0.82, yaw_u, "granite_de", uv_scale=0.4)

    # --- Cycle 3/4: Churchyard stone cross (late-Gothic Friedhofskreuz, raised to ~4.2 m with relief & steps) ---
    crx, crz = cx + ux * (-16.6) + vx * (-4.15), cz + uz * (-16.6) + vz * (-4.15)
    crgy = sc.ground_y(crx, crz)
    # 3-step octagonal-ish sandstone plinth (buried skirt + 3 visible ascending steps)
    _add_world_box(sc, crx - 1.20, crgy - 0.45, crz - 1.20, crx + 1.20, crgy + 0.22, crz + 1.20, "granite_de")
    _add_world_box(sc, crx - 0.96, crgy + 0.20, crz - 0.96, crx + 0.96, crgy + 0.44, crz + 0.96, "ChurchTrimDE")
    _add_world_box(sc, crx - 0.74, crgy + 0.42, crz - 0.74, crx + 0.74, crgy + 0.66, crz + 0.74, "granite_de")
    _add_world_box(sc, crx - 0.54, crgy + 0.64, crz - 0.54, crx + 0.54, crgy + 0.92, crz + 0.54, "ChurchTrimDE")
    # Tapered stepped shaft (lower plinth block -> shaft -> upper cross)
    _add_world_box(sc, crx - 0.26, crgy + 0.90, crz - 0.26, crx + 0.26, crgy + 1.42, crz + 0.26, "granite_de")
    _add_world_box(sc, crx - 0.21, crgy + 1.40, crz - 0.21, crx + 0.21, crgy + 3.42, crz + 0.21, "ChurchTrimDE")
    # Carved relief panel on west face (recessed darker stone plaque + small relief cross)
    w_cx = crx - ux * 0.215
    w_cz = crz - uz * 0.215
    _emit_quad_oriented(sc, [(w_cx + vx * 0.36, crgy + 1.52, w_cz + vz * 0.36),
                             (w_cx - vx * 0.36, crgy + 1.52, w_cz - vz * 0.36),
                             (w_cx - vx * 0.36, crgy + 2.42, w_cz - vz * 0.36),
                             (w_cx + vx * 0.36, crgy + 2.42, w_cz + vz * 0.36)],
                        "SlateDarkDE", (-ux, uz, 0.0), uv_scale=0.6)
    # Engraved raised relief cross + INRI scroll on west relief panel
    _add_box_rot(sc, w_cx - ux * 0.03, crgy + 2.10, w_cz - uz * 0.03, 0.07, 0.62, 0.04,
                 math.atan2(-uz, ux), "granite_de", uv_scale=0.8)
    _add_box_rot(sc, w_cx - ux * 0.03, crgy + 2.18, w_cz - uz * 0.03, 0.36, 0.07, 0.04,
                 math.atan2(-vz, vx), "granite_de", uv_scale=0.8)
    _add_box_rot(sc, w_cx - ux * 0.035, crgy + 2.33, w_cz - uz * 0.035, 0.42, 0.11, 0.04,
                 math.atan2(-vz, vx), "CrossGoldDE", uv_scale=0.8)
    # Upper cross arms (1.86 m span), cross centre at ~3.52 m, apex cap ~4.20 m
    _add_box_rot(sc, crx, crgy + 3.12, crz, 1.86, 0.25, 0.25, yaw_v, "ChurchTrimDE", uv_scale=0.4)
    _add_box_rot(sc, crx, crgy + 3.24, crz, 0.64, 0.24, 0.64, yaw_u, "granite_de", uv_scale=0.4)
    # Trefoil / finial cap rising to ~4.22 m
    _add_world_box(sc, crx - 0.28, crgy + 3.36, crz - 0.28, crx + 0.28, crgy + 3.68, crz + 0.28, "ChurchTrimDE")
    _add_world_box(sc, crx - 0.17, crgy + 3.66, crz - 0.17, crx + 0.17, crgy + 4.02, crz + 0.17, "granite_de")
    _add_world_box(sc, crx - 0.09, crgy + 4.00, crz - 0.09, crx + 0.09, crgy + 4.22, crz + 0.09, "ChurchTrimDE")
    # Flanking low sandstone post markers + bronze plaque on shaft
    _emit_quad_oriented(sc, [(crx - ux * 0.225 + vx * 0.15, crgy + 0.98, crz - uz * 0.225 + vz * 0.15),
                             (crx - ux * 0.225 - vx * 0.15, crgy + 0.98, crz - uz * 0.225 - vz * 0.15),
                             (crx - ux * 0.225 - vx * 0.15, crgy + 1.42, crz - uz * 0.225 - vz * 0.15),
                             (crx - ux * 0.225 + vx * 0.15, crgy + 1.42, crz - uz * 0.225 + vz * 0.15)],
                        "BronzePlaqueDE", (-ux, uz, 0.0), uv_scale=0.8)

    # Collision box for church + tower
    sc.register_collision_box(
        "immanuel_kirche_hero", "building", cx, cz, 21.0, 17.5,
        math.degrees(math.atan2(uz, ux)), gy - 1.6, 26.8,
        footprint_xz=[(cx - 10.5, cz - 9.0), (cx + 10.5, cz - 9.0), (cx + 10.5, cz + 9.0), (cx - 10.5, cz + 9.0)],
    )


# ---------------------------------------------------------------------------
# HERO 2: Gedenkstein am Forstbachweg (Cycle 3 enlarged boulder + engraved plaque)
# ---------------------------------------------------------------------------
def _build_gedenkstein(sc: MapScene, bounds):
    """Enlarged granite memorial boulder/stele (~2.05 m tall, 1.72 m wide, 0.82 m deep) + tapered cap,
    flanking rough boulders, crisp PIL engraved bronze plaque texture, bronze wreath plinth & base pad."""
    cx, cz = 9837.0, -4478.0
    gy = sc.ground_y(cx, cz)
    plaque_key = _make_gedenk_plaque_tex(sc)
    # 3-tier concrete/granite base pad (buried skirt)
    _add_world_box(sc, cx - 1.70, gy - 0.45, cz - 1.18, cx + 1.70, gy + 0.16, cz + 1.18, "concrete_conc")
    _add_world_box(sc, cx - 1.36, gy + 0.14, cz - 0.90, cx + 1.36, gy + 0.36, cz + 0.90, "granite_de")

    def wquad(pts, mat, out_l, uv_scale=0.5, uv_rect=None):
        _emit_quad_oriented(sc, pts, mat, out_l, uv_scale=uv_scale, uv_rect=uv_rect)

    # Main rough-hewn granite boulder-stele: slightly battered trapezoid profile (wider base, tapered crown)
    y_b, y_m, y_t = gy + 0.30, gy + 1.55, gy + 2.06
    hw_b, hw_t, hd_b, hd_t = 0.84, 0.72, 0.41, 0.33
    # West face (-x, facing Forstbachweg camera)
    wquad([(cx - hw_b, y_b, cz + hd_b), (cx - hw_b, y_b, cz - hd_b), (cx - hw_t, y_t, cz - hd_t), (cx - hw_t, y_t, cz + hd_t)],
          "stone_wall_de", (-1.0, 0.0, 0.0), uv_scale=0.42)
    # East face (+x)
    wquad([(cx + hw_b, y_b, cz - hd_b), (cx + hw_b, y_b, cz + hd_b), (cx + hw_t, y_t, cz + hd_t), (cx + hw_t, y_t, cz - hd_t)],
          "stone_wall_de", (1.0, 0.0, 0.0), uv_scale=0.42)
    # South (+z) and North (-z) faces
    wquad([(cx + hw_b, y_b, cz + hd_b), (cx - hw_b, y_b, cz + hd_b), (cx - hw_t, y_t, cz + hd_t), (cx + hw_t, y_t, cz + hd_t)],
          "stone_wall_de", (0.0, 1.0, 0.0), uv_scale=0.42)
    wquad([(cx - hw_b, y_b, cz - hd_b), (cx + hw_b, y_b, cz - hd_b), (cx + hw_t, y_t, cz - hd_t), (cx - hw_t, y_t, cz - hd_t)],
          "stone_wall_de", (0.0, -1.0, 0.0), uv_scale=0.42)
    # Rough granite crown cap (slightly overhanging, beveled peaks)
    _add_world_box(sc, cx - 0.78, gy + 2.02, cz - 0.38, cx + 0.78, gy + 2.20, cz + 0.38, "granite_de")
    _add_world_box(sc, cx - 0.52, gy + 2.18, cz - 0.26, cx + 0.44, gy + 2.36, cz + 0.24, "stone_wall_de")
    # Flanking natural boulders (larger, stepped)
    _add_world_box(sc, cx - 1.22, gy + 0.22, cz + 0.52, cx - 0.58, gy + 1.02, cz + 1.04, "stone_wall_de")
    _add_world_box(sc, cx - 1.06, gy + 0.98, cz + 0.64, cx - 0.64, gy + 1.30, cz + 0.96, "granite_de")
    _add_world_box(sc, cx + 0.50, gy + 0.22, cz - 1.02, cx + 1.16, gy + 0.96, cz - 0.48, "stone_wall_de")
    _add_world_box(sc, cx + 0.64, gy + 0.92, cz - 0.94, cx + 1.02, gy + 1.22, cz - 0.56, "granite_de")
    # Engraved bronze plaque mounted on west face (dark frame + PIL plaque with text)
    # Cycle 4 FIX: anchor to world cx (Cycle 3 had relative pw=-0.875 floating off-sector in the void!)
    pw = cx - 0.84 - 0.035
    wquad([(pw, gy + 0.66, cz + 0.60), (pw, gy + 0.66, cz - 0.60),
           (pw, gy + 1.50, cz - 0.60), (pw, gy + 1.50, cz + 0.60)],
          "DarkMetalFrameDE", (-1.0, 0.0, 0.0), uv_scale=0.5)
    wquad([(pw - 0.035, gy + 0.72, cz + 0.52), (pw - 0.035, gy + 0.72, cz - 0.52),
           (pw - 0.035, gy + 1.44, cz - 0.52), (pw - 0.035, gy + 1.44, cz + 0.52)],
          plaque_key, (-1.0, 0.0, 0.0), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Side dedication bronze band on south face too (visible along street)
    wquad([(cx + 0.34, gy + 0.88, cz + hd_b + 0.02), (cx - 0.34, gy + 0.88, cz + hd_b + 0.02),
           (cx - 0.32, gy + 1.46, cz + hd_t + 0.02), (cx + 0.32, gy + 1.46, cz + hd_t + 0.02)],
          "BronzePlaqueDE", (0.0, 1.0, 0.0), uv_scale=0.8)
    # Low bronze wreath/plinth in front of plaque
    _add_world_box(sc, cx - 1.12, gy + 0.36, cz - 0.34, cx - 0.86, gy + 0.72, cz + 0.34, "BronzePlaqueDE")
    # Small engraved stone marker behind
    _add_world_box(sc, cx + 0.98, gy + 0.20, cz + 0.30, cx + 1.52, gy + 1.12, cz + 0.80, "granite_de")
    # Low dark-leaf hedge bed behind/around base (lean cards via helper below)
    _emit_lean_hedge(sc, [(9834.6, -4481.6), (9839.4, -4481.2)], sx=0, seed=603, height=0.92, width=0.66, wall_kind="none")
    # --- Cycle 4: Angled bronze lectern plaque beside Gedenkstein facing the east-looking commons_02 camera ---
    # Camera at (9815.56, -4479.02) looks east (+x) straight at the stele; lectern sits SW-front at
    # (9835.0, -4479.25), tilted ~38 deg toward the viewer so multi-line bronze text reads in commons_02.
    lx_c, lz_c = 9835.0, -4479.25
    lgy = sc.ground_y(lx_c, lz_c)
    # Grounded dark-metal pedestal post + concrete footing pad (buried skirt)
    _add_world_box(sc, lx_c - 0.34, lgy - 0.45, lz_c - 0.30, lx_c + 0.34, lgy + 0.10, lz_c + 0.30, "concrete_conc")
    _add_world_box(sc, lx_c - 0.075, lgy + 0.08, lz_c - 0.075, lx_c + 0.075, lgy + 1.02, lz_c + 0.075, "DarkMetalFrameDE")
    # Angled lectern slab dimensions
    W_l, H_l, T_l = 1.06, 0.72, 0.075
    tilt_rad = math.radians(38.0)
    # Viewer stands to the West (-x) looking East (+x): screen up = world up, screen right = South (+z).
    # eu = horizontal left-to-right seen by viewer (world +z); ev = up-slope toward top/back of lectern (+x, +y);
    # en = plate normal facing viewer up-and-west (-cos*t, +sin*t, 0). Orthonormal: ev . en = 0.
    eu = (0.0, 0.0, 1.0)
    ev = (math.sin(tilt_rad), math.cos(tilt_rad), 0.0)
    en = (-math.cos(tilt_rad), math.sin(tilt_rad), 0.0)
    # Plate center sits on top of the pedestal post, raised along ev
    lc_top = (lx_c + ev[0] * 0.22, lgy + 1.02 + ev[1] * 0.22, lz_c)

    def LP(u, v, n_off=0.0):
        return (lc_top[0] + eu[0] * u + ev[0] * v + en[0] * n_off,
                lc_top[1] + eu[1] * u + ev[1] * v + en[1] * n_off,
                lc_top[2] + eu[2] * u + ev[2] * v + en[2] * n_off)

    # World normal (wx, wy, wz) -> Blender local out (wx, -wz, wy)
    out_en = (en[0], -en[2], en[1])
    out_ev = (ev[0], -ev[2], ev[1])

    hw_l, hh_l = W_l * 0.5, H_l * 0.5
    # Back/bottom slab in bronze/dark frame + rim edges
    _emit_quad_oriented(sc, [LP(-hw_l, -hh_l, -T_l), LP(hw_l, -hh_l, -T_l), LP(hw_l, hh_l, -T_l), LP(-hw_l, hh_l, -T_l)],
                        "DarkMetalFrameDE", (-out_en[0], -out_en[1], -out_en[2]), uv_scale=0.5)
    _emit_quad_oriented(sc, [LP(-hw_l, -hh_l, 0.0), LP(hw_l, -hh_l, 0.0), LP(hw_l, hh_l, 0.0), LP(-hw_l, hh_l, 0.0)],
                        "BronzePlaqueDE", out_en, uv_scale=0.6)
    _emit_quad_oriented(sc, [LP(-hw_l, hh_l, -T_l), LP(hw_l, hh_l, -T_l), LP(hw_l, hh_l, 0.0), LP(-hw_l, hh_l, 0.0)],
                        "BronzePlaqueDE", out_ev, uv_scale=0.6)
    _emit_quad_oriented(sc, [LP(-hw_l, -hh_l, 0.0), LP(hw_l, -hh_l, 0.0), LP(hw_l, -hh_l, -T_l), LP(-hw_l, -hh_l, -T_l)],
                        "BronzePlaqueDE", (-out_ev[0], -out_ev[1], -out_ev[2]), uv_scale=0.6)
    # Crisp PIL engraved plaque texture on tilted reading surface, facing viewer (normal en)
    _emit_quad_oriented(sc, [LP(-hw_l + 0.055, -hh_l + 0.045, 0.008), LP(hw_l - 0.055, -hh_l + 0.045, 0.008),
                             LP(hw_l - 0.055, hh_l - 0.045, 0.008), LP(-hw_l + 0.055, hh_l - 0.045, 0.008)],
                        plaque_key, out_en, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Small hood rail / lip along bottom edge
    _add_box_rot(sc, lx_c, lgy + 0.94, lz_c, 0.72, 0.05, 0.09, 0.0, "DarkMetalFrameDE", uv_scale=0.5)
    # Collision box
    sc.register_collision_box("gedenkstein_forstbachweg", "structure", cx, cz, 3.2, 2.3, 0.0, gy - 0.45, 2.5)


# ---------------------------------------------------------------------------
# HERO 3: WK Knierim fuel-station canopy (Block N3)
# ---------------------------------------------------------------------------
def _build_knierim_canopy(sc: MapScene, bounds):
    """Steel column fuel canopy + 2 dispenser islands + concrete apron north of WK Knierim building."""
    cx, cz = 10042.0, -4884.0
    gy = sc.ground_y(cx, cz)
    _add_world_box(sc, cx - 6.2, gy - 0.55, cz - 3.6, cx + 6.2, gy + 0.06, cz + 3.6, "concrete_conc")
    for sx in (-3.8, 3.8):
        for sz in (-1.9, 1.9):
            col_x, col_z = cx + sx, cz + sz
            cgy = sc.ground_y(col_x, col_z)
            lx, ly, lz = sc.to_local(col_x, cgy, col_z)
            sc.mesh.add_cylinder_world(lx, ly, lz - 0.8, lz + 4.35, 0.16, "DarkMetalFrameDE", segs=6, cap_top=True)
    _add_world_box(sc, cx - 6.8, gy + 4.35, cz - 4.0, cx + 6.8, gy + 4.70, cz + 4.0, "GalvSteelDE")
    _add_world_box(sc, cx - 6.88, gy + 4.28, cz - 4.08, cx + 6.88, gy + 4.78, cz + 4.08, "CanopyRedDE")
    _add_world_box(sc, cx - 4.5, gy + 4.78, cz - 2.2, cx + 4.5, gy + 4.92, cz + 2.2, "WhiteFrameDE")
    for sx in (-2.1, 2.1):
        ix = cx + sx
        _add_world_box(sc, ix - 0.95, gy + 0.02, cz - 1.35, ix + 0.95, gy + 0.20, cz + 1.35, "granite_de")
        _add_world_box(sc, ix - 0.42, gy + 0.20, cz - 0.55, ix + 0.42, gy + 1.75, cz + 0.55, "CanopyRedDE")
        _add_world_box(sc, ix - 0.46, gy + 1.75, cz - 0.60, ix + 0.46, gy + 1.98, cz + 0.60, "WhiteFrameDE")
        for bz in (-0.95, 0.95):
            lx, ly, lz = sc.to_local(ix, gy, cz + bz)
            sc.mesh.add_cylinder_world(lx, ly, lz - 0.3, lz + 0.95, 0.075, "GalvSteelDE", segs=6, cap_top=True)
    sc.register_collision_box("wk_knierim_canopy", "structure", cx, cz, 11.5, 6.4, 0.0, gy - 0.5, 5.0)


# ---------------------------------------------------------------------------
# HERO 4: Lindenberg Tram Hub (Block N3, Cycle 3: tactile strips + KVG signs + fixed shelters)
# ---------------------------------------------------------------------------
def _interp_rail(rail_pts, x):
    """Interpolate (y, z) along a rail polyline sorted by increasing x."""
    pts = sorted(rail_pts, key=lambda p: p[0])
    if x <= pts[0][0]:
        return pts[0][1], pts[0][2]
    if x >= pts[-1][0]:
        return pts[-1][1], pts[-1][2]
    lo, hi = 0, len(pts) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if pts[mid][0] <= x:
            lo = mid
        else:
            hi = mid
    a, b = pts[lo], pts[hi]
    t = (x - a[0]) / max(1e-6, b[0] - a[0])
    return a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])


def _track_frame(rail_pts, x):
    """Return (x, rail_y, rail_z, tx, tz, nx, nz) where n=(-tz,tx) points roughly South (+z)."""
    ry, rz = _interp_rail(rail_pts, x)
    _, za = _interp_rail(rail_pts, x - 2.0)
    _, zb = _interp_rail(rail_pts, x + 2.0)
    tx, tz = 4.0, zb - za
    L = math.hypot(tx, tz) or 1.0
    tx /= L
    tz /= L
    return x, ry, rz, tx, tz, -tz, tx


def _add_tram_rails_ne(sc: MapScene, gt, bounds):
    """Embed `RM_TramRailSteel` double-track rails across ALL 5 FSB tram polylines in NE bounds.
    On GM_ASPHALT: flush RM decals at asphalt+0.020. Off asphalt: flush steel rails at ground+0.028
    plus slim dark trackbed strips strictly off asphalt."""
    x0, x1, z0, z1 = bounds
    added_rails = 0
    added_beds = 0
    for rail_i, rail in enumerate(gt["fsb"].get("tram_rails", [])):
        raw = sorted(rail.get("pts") or [], key=lambda p: (p[0], p[2]))
        pts = []
        for i in range(len(raw) - 1):
            a, b = raw[i], raw[i + 1]
            if not (x0 - 4.0 < a[0] < x1 + 4.0 and z0 - 4.0 < a[2] < z1 + 4.0):
                continue
            if not (x0 - 4.0 < b[0] < x1 + 4.0 and z0 - 4.0 < b[2] < z1 + 4.0):
                continue
            seg_l = math.hypot(b[0] - a[0], b[2] - a[2])
            if seg_l < 0.15:
                continue
            ns = max(1, int(math.ceil(seg_l / 6.2)))
            for k in range(ns + (1 if i == len(raw) - 2 else 0)):
                t = k / float(ns)
                pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t))
        if len(pts) < 2:
            continue

        def surf_pt(px, pz, lift_off, lift_asp):
            hits = sc.fsb.hits_at(px, pz)
            asp_ys = [y for m, y, _ in hits if m == 0]
            if asp_ys:
                return max(asp_ys) + lift_asp
            return sc.ground_y(px, pz) + lift_off

        for i in range(len(pts) - 1):
            ax0, _, az0 = pts[i]
            ax1, _, az1 = pts[i + 1]
            mx, mz = 0.5 * (ax0 + ax1), 0.5 * (az0 + az1)
            if not (x0 + 0.8 < mx < x1 - 0.8 and z0 + 0.8 < mz < z1 - 0.8):
                continue
            dx, dz = ax1 - ax0, az1 - az0
            L = math.hypot(dx, dz)
            if L < 0.2:
                continue
            ux, uz = dx / L, dz / L
            nx, nz = -uz, ux
            for side_off in (-0.7175, 0.7175):
                ox, oz = nx * side_off, nz * side_off
                hw = 0.042
                cxs = [ax0 + ox - nx * hw, ax0 + ox + nx * hw, ax1 + ox + nx * hw, ax1 + ox - nx * hw]
                czs = [az0 + oz - nz * hw, az0 + oz + nz * hw, az1 + oz + nz * hw, az1 + oz - nz * hw]
                locs = []
                for px, pz in zip(cxs, czs):
                    py = surf_pt(px, pz, 0.028, 0.020)
                    locs.append(sc.to_local(px, py, pz))
                sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "RM_TramRailSteel",
                                         uv_scale=1.0, force_up=True)
                added_rails += 1
            if rail_i in (2, 3):
                hw_b = 1.30
                bxs = [ax0 - nx * hw_b, ax0 + nx * hw_b, ax1 + nx * hw_b, ax1 - nx * hw_b]
                bzs = [az0 - nz * hw_b, az0 + nz * hw_b, az1 + nz * hw_b, az1 - nz * hw_b]
                if not any(sc.is_asphalt(px, pz) for px, pz in zip(bxs, bzs)) and not sc.is_asphalt(mx, mz):
                    locs_b = [sc.to_local(px, sc.ground_y(px, pz) + 0.016, pz) for px, pz in zip(bxs, bzs)]
                    sc.mesh.add_quad_auto_uv(locs_b[0], locs_b[1], locs_b[2], locs_b[3], "TrackBedDE",
                                             uv_scale=0.5, force_up=True)
                    added_beds += 1
    return added_rails, added_beds


def _shelter_roof_frame(pos, yaw_deg, bays):
    """Return world center + frame vectors of a mapkit bus shelter's canopy roof.
    In props._xform_point: lx along local +X (length), ly along local +Y (back side), lz up.
    World dir for local +X: (cos y, -sin y); local +Y: (-sin y, -cos y) = back side."""
    wx, wz = float(pos[0]), float(pos[1])
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    ux, uz = c, -s          # along length
    bx, bz = -s, -c         # toward back glass
    L = bays * 2.65
    D = 1.65
    hx = L * 0.5 - 0.15
    hy = D * 0.5 - 0.12
    return {"wx": wx, "wz": wz, "ux": ux, "uz": uz, "bx": bx, "bz": bz, "L": L, "D": D, "hx": hx, "hy": hy}


def _c4_font(size):
    """Load a real system TrueType bold font (OS paths differ from mapkit core's default fallback list)."""
    from PIL import ImageFont
    for p in (
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, int(size))
            except Exception:
                pass
    return ImageFont.load_default()


def _c4_draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((x0 + x1 - tw) // 2, (y0 + y1 - th) // 2 - bb[1] // 2), text, font=font, fill=fill)


def _make_kvg_stop_tex(sc: MapScene, text: str):
    """Crisp deep-green KVG stop-name fascia texture with real bold white TTF lettering + tram pictogram."""
    import hashlib
    key = "ShopSign_kvg_" + hashlib.md5(text.encode("utf-8")).hexdigest()[:10]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    W, H = 768, 128
    bg = (8, 66, 44)
    fg = (255, 255, 255)
    im = Image.new("RGB", (W, H), bg)
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W - 1, H - 1], fill=bg)
    dr.rectangle([4, 4, W - 5, H - 5], outline=fg, width=4)
    dr.rectangle([10, 10, W - 11, H - 11], outline=(214, 174, 38), width=2)
    # left white badge with deep-green tram/bus pictogram
    dr.rectangle([16, 16, 116, H - 16], fill=(248, 250, 247))
    _draw_tram_icon(dr, 66, 66, 78, bg, (248, 250, 247), bus=("STR" not in text and len(text) <= 6))
    # fit bold title to remaining width (~624 px)
    max_w = W - 140
    fsize = 76
    while fsize > 28:
        font = _c4_font(fsize)
        bb = dr.textbbox((0, 0), text, font=font)
        if (bb[2] - bb[0]) <= max_w:
            break
        fsize -= 4
    font = _c4_font(fsize)
    _c4_draw_centered(dr, (122, 6, W - 14, H - 2), text, font, (4, 34, 22))
    _c4_draw_centered(dr, (120, 2, W - 16, H - 6), text, font, fg)
    _save_baseline_jpeg(im, path, quality=90)
    return key


def _draw_tram_icon(dr, cx, cy, size, fg, bg, bus=False):
    """Crisp side-profile tram (or bus) pictogram drawn with PIL primitives."""
    s = float(size)
    if bus:
        x0, y0, x1, y1 = cx - s * 0.38, cy - s * 0.26, cx + s * 0.38, cy + s * 0.22
        dr.rectangle([x0, y0, x1, y1], fill=fg)
        win_w = (x1 - x0 - 4 * s * 0.06) / 3.0
        for k in range(3):
            wx0 = x0 + s * 0.05 + k * (win_w + s * 0.015)
            dr.rectangle([wx0, y0 + s * 0.07, wx0 + win_w, y0 + s * 0.25], fill=bg)
        for wx_ in (cx - s * 0.22, cx + s * 0.22):
            dr.ellipse([wx_ - s * 0.08, cy + s * 0.17, wx_ + s * 0.08, cy + s * 0.33], fill=fg)
            dr.ellipse([wx_ - s * 0.035, cy + s * 0.215, wx_ + s * 0.035, cy + s * 0.285], fill=bg)
        return
    dr.line([(cx - s * 0.16, cy - s * 0.27), (cx, cy - s * 0.44), (cx + s * 0.16, cy - s * 0.27)],
            fill=fg, width=max(2, int(s * 0.06)))
    x0, y0, x1, y1 = cx - s * 0.36, cy - s * 0.28, cx + s * 0.36, cy + s * 0.20
    dr.rectangle([x0, y0, x1, y1], fill=fg)
    win_w = (x1 - x0 - 4 * s * 0.07) / 3.0
    for k in range(3):
        wx0 = x0 + s * 0.05 + k * (win_w + s * 0.025)
        dr.rectangle([wx0, y0 + s * 0.08, wx0 + win_w, y0 + s * 0.24], fill=bg)
    dr.ellipse([x1 - s * 0.13, y1 - s * 0.15, x1 - s * 0.04, y1 - s * 0.06], fill=bg)
    for wx_ in (cx - s * 0.20, cx + s * 0.20):
        dr.ellipse([wx_ - s * 0.08, cy + s * 0.17, wx_ + s * 0.08, cy + s * 0.33], fill=fg)
        dr.ellipse([wx_ - s * 0.035, cy + s * 0.215, wx_ + s * 0.035, cy + s * 0.285], fill=bg)
    dr.line([(cx - s * 0.34, cy + s * 0.36), (cx + s * 0.34, cy + s * 0.36)],
            fill=fg, width=max(2, int(s * 0.045)))


def _make_kvg_lindenberg_textures(sc: MapScene):
    """Cycle 4: deep-green bold white KVG LINDENBERG fascia texture + 4-tile route blade atlas (real TTF font)."""
    cache_dir = sc.mat_bank.cache_dir
    key_main = "ShopSign_ks089_kvg_lind_c4"
    p_main = os.path.join(cache_dir, f"mk_{key_main}.jpg")
    sc.mat_bank._proc_files[key_main] = p_main
    W, H = 896, 128
    im = Image.new("RGB", (W, H), (8, 66, 44))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W - 1, H - 1], fill=(8, 66, 44))
    dr.rectangle([4, 4, W - 5, H - 5], outline=(255, 255, 255), width=4)
    dr.rectangle([10, 10, W - 11, H - 11], outline=(214, 174, 38), width=2)
    # left white badge with deep-green tram pictogram
    dr.rectangle([16, 16, 124, H - 16], fill=(248, 250, 247))
    _draw_tram_icon(dr, 70, 66, 84, (8, 66, 44), (248, 250, 247))
    # big bold white station title with dark shadow for contrast
    f_title = _c4_font(74)
    _c4_draw_centered(dr, (130, 8, 692, H - 4), "LINDENBERG", f_title, (4, 34, 22))
    _c4_draw_centered(dr, (128, 4, 690, H - 8), "LINDENBERG", f_title, (255, 255, 255))
    # right 2x2 route chips 1, 4, 6, K100
    chips = [("1", 700, 16, 84, 44), ("4", 794, 16, 84, 44),
             ("6", 700, 68, 84, 44), ("K100", 794, 68, 84, 44)]
    f_chip = _c4_font(34)
    f_k100 = _c4_font(24)
    for txt, x0, y0, cw, ch in chips:
        dr.rectangle([x0, y0, x0 + cw, y0 + ch], fill=(248, 250, 247), outline=(214, 174, 38), width=2)
        _c4_draw_centered(dr, (x0 + 2, y0 - 2, x0 + cw - 2, y0 + ch - 2), txt,
                          f_k100 if len(txt) > 1 else f_chip, (8, 66, 44))
    _save_baseline_jpeg(im, p_main, quality=90)

    key_blades = "ShopSign_ks089_kvg_blades_c4"
    p_blades = os.path.join(cache_dir, f"mk_{key_blades}.jpg")
    sc.mat_bank._proc_files[key_blades] = p_blades
    Wb, Hb = 512, 128
    imb = Image.new("RGB", (Wb, Hb), (8, 66, 44))
    drb = ImageDraw.Draw(imb)
    for i, lab in enumerate(("1", "4", "6", "K100")):
        x0 = i * 128
        drb.rectangle([x0 + 3, 3, x0 + 124, Hb - 4], fill=(8, 66, 44), outline=(255, 255, 255), width=3)
        drb.rectangle([x0 + 8, 8, x0 + 119, 15], fill=(216, 176, 40))
        _draw_tram_icon(drb, x0 + 64, 44, 56, (255, 255, 255), (8, 66, 44), bus=(i == 3))
        f_lab = _c4_font(52 if len(lab) == 1 else 30)
        _c4_draw_centered(drb, (x0 + 4, 70, x0 + 124, Hb - 2), lab, f_lab, (255, 255, 255))
    _save_baseline_jpeg(imb, p_blades, quality=90)

    # Cycle 6: dedicated KVG LINDENBERG timetable + analog clock board for the island pylon (384x416)
    key_tt = "ShopSign_ks089_kvg_tt_c6v3"
    p_tt = os.path.join(cache_dir, f"mk_{key_tt}.jpg")
    sc.mat_bank._proc_files[key_tt] = p_tt
    Wt, Ht = 384, 416
    imt = Image.new("RGB", (Wt, Ht), (248, 250, 247))
    drt = ImageDraw.Draw(imt)
    drt.rectangle([0, 0, Wt - 1, Ht - 1], fill=(248, 250, 247), outline=(8, 66, 44), width=6)
    # Deep-green header bar with station name + tram pictogram
    drt.rectangle([6, 6, Wt - 7, 66], fill=(8, 66, 44))
    _draw_tram_icon(drt, 40, 37, 46, (255, 255, 255), (8, 66, 44))
    _c4_draw_centered(drt, (72, 8, 274, 64), "LINDENBERG", _c4_font(30), (255, 255, 255))
    # Analog clock face in top-right of header (white disc, gold rim, hands at ~11:35)
    ccx, ccy, cr = 342, 36, 23
    drt.ellipse([ccx - cr, ccy - cr, ccx + cr, ccy + cr], fill=(252, 252, 250), outline=(214, 174, 38), width=3)
    for ang in range(0, 360, 30):
        a_r = math.radians(ang)
        drt.line([(ccx + math.sin(a_r) * (cr - 5), ccy - math.cos(a_r) * (cr - 5)),
                  (ccx + math.sin(a_r) * (cr - 2), ccy - math.cos(a_r) * (cr - 2))], fill=(8, 66, 44), width=1)
    drt.line([(ccx, ccy), (ccx + math.sin(math.radians(-15)) * 11, ccy - math.cos(math.radians(-15)) * 11)],
             fill=(8, 66, 44), width=3)
    drt.line([(ccx, ccy), (ccx + math.sin(math.radians(210)) * 15, ccy - math.cos(math.radians(210)) * 15)],
             fill=(8, 66, 44), width=2)
    # Timetable grid: column headers + 4 route rows (1, 4, 6, K100)
    x_cols = [10, 82, 198, 256, 314, 374]
    y_hdr = 74
    drt.rectangle([8, y_hdr, Wt - 9, y_hdr + 28], fill=(8, 66, 44))
    f_h = _c4_font(13)
    f_r = _c4_font(17)
    for txt, ci, cx0 in (("LINIE", 0, x_cols[0]), ("ZIEL", 1, x_cols[1]), ("ABFAHRT", 2, x_cols[2]), ("+10", 3, x_cols[3]), ("+20", 4, x_cols[4])):
        _c4_draw_centered(drt, (cx0 + 1, y_hdr - 2, x_cols[ci + 1] - 1, y_hdr + 28), txt, f_h, (255, 255, 255))
    rows = [
        ("1", "Wilhelmsh.", "06:12", "06:22", "06:32"),
        ("4", "Bhf. Wilh.", "06:08", "06:18", "06:28"),
        ("6", "Brueckenh.", "06:15", "06:25", "06:35"),
        ("K100", "Lindenberg", "06:20", "06:40", "07:00"),
    ]
    row_h = 50
    for ri, (lin, dst, t0, t1, t2) in enumerate(rows):
        y0 = y_hdr + 30 + ri * row_h
        bg_r = (238, 243, 238) if ri % 2 == 0 else (250, 252, 250)
        drt.rectangle([8, y0, Wt - 9, y0 + row_h - 2], fill=bg_r, outline=(180, 196, 186), width=1)
        # green route chip
        drt.rectangle([x_cols[0] + 4, y0 + 8, x_cols[1] - 5, y0 + row_h - 10], fill=(8, 66, 44))
        _c4_draw_centered(drt, (x_cols[0] + 4, y0 + 6, x_cols[1] - 5, y0 + row_h - 10), lin,
                          _c4_font(21 if len(lin) == 1 else 14), (255, 255, 255))
        # destination cell (auto-shrunk so it never touches departure columns)
        f_dst = _c4_font(14)
        for sz in (14, 13, 12, 11):
            f_dst = _c4_font(sz)
            bb = drt.textbbox((0, 0), dst, font=f_dst)
            if (bb[2] - bb[0]) <= (x_cols[2] - x_cols[1] - 10):
                break
        _c4_draw_centered(drt, (x_cols[1] + 2, y0 + 4, x_cols[2] - 3, y0 + row_h - 6), dst, f_dst, (18, 34, 26))
        for ci, tt_s in ((2, t0), (3, t1), (4, t2)):
            _c4_draw_centered(drt, (x_cols[ci] + 1, y0 + 2, x_cols[ci + 1] - 1, y0 + row_h - 4), tt_s, f_r, (8, 66, 44))
    # Footer bar (auto-fit font so text never clips at board edges)
    fy = Ht - 30
    drt.rectangle([8, fy, Wt - 9, Ht - 7], fill=(8, 66, 44))
    footer_txt = "KVG  Linien 1  4  6  K100  -  Lindenberg"
    f_ft = _c4_font(12)
    for sz in (12, 11, 10, 9):
        f_ft = _c4_font(sz)
        if drt.textbbox((0, 0), footer_txt, font=f_ft)[2] <= (Wt - 28):
            break
    _c4_draw_centered(drt, (12, fy - 2, Wt - 12, Ht - 6), footer_txt, f_ft, (255, 255, 255))
    _save_baseline_jpeg(imt, p_tt, quality=90)
    return key_main, key_blades, key_tt


def _emit_route_blade(sc, wx, wy, wz, yaw_deg, atlas_key, tile_idx, size=0.52):
    """Double-sided square route-number blade (1, 4, 6, K100) on dark sleeve housing."""
    a = math.radians(yaw_deg)
    ux, uz = math.cos(a), -math.sin(a)
    nx, nz = -uz, ux
    _add_box_rot(sc, wx, wy, wz, size + 0.05, size + 0.05, 0.05, a, "KVGSignGreenDE", uv_scale=0.5)
    u0, u1 = tile_idx * 0.25, (tile_idx + 1) * 0.25
    hw = size * 0.5
    for sgn, n_w in ((1.0, (nx, nz)), (-1.0, (-nx, -nz))):
        px = wx + nx * sgn * 0.032
        pz = wz + nz * sgn * 0.032
        if sgn > 0:
            p0 = (px - ux * hw, wy - hw, pz - uz * hw)
            p1 = (px + ux * hw, wy - hw, pz + uz * hw)
            p2 = (px + ux * hw, wy + hw, pz + uz * hw)
            p3 = (px - ux * hw, wy + hw, pz - uz * hw)
        else:
            p0 = (px + ux * hw, wy - hw, pz + uz * hw)
            p1 = (px - ux * hw, wy - hw, pz - uz * hw)
            p2 = (px - ux * hw, wy + hw, pz - uz * hw)
            p3 = (px + ux * hw, wy + hw, pz + uz * hw)
        _emit_quad_oriented(sc, [p0, p1, p2, p3], atlas_key, (n_w[0], -n_w[1], 0.0), uv_rect=(u0, 0.0, u1, 1.0))


def _emit_shelter_stop_sign(sc, pos, yaw_deg, bays, gmin, text_key, roof_h=2.55, sign_h=0.50, sign_w=None):
    """Cycle 4: crisp deep-green KVG stop-name fascia sign board (default 0.50 m high) mounted along
    the front (open) edge of the shelter canopy roof, visible from both sides of the street."""
    fr = _shelter_roof_frame(pos, yaw_deg, bays)
    wx, wz = fr["wx"], fr["wz"]
    ux, uz, bx, bz = fr["ux"], fr["uz"], fr["bx"], fr["bz"]
    hx, hy = fr["hx"] + 0.10, fr["hy"]
    front_y = -(hy + 0.20)
    sign_h = float(sign_h)
    if sign_w is None:
        sign_w = min(3.5, max(2.6, fr["L"] * 0.74))
    else:
        sign_w = float(sign_w)
    y_mid = gmin + roof_h - 0.10 + sign_h * 0.55

    def pt(lx, ly, wy):
        return (wx + ux * lx + bx * ly, wy, wz + uz * lx + bz * ly)

    yaw_rad = math.atan2(-uz, ux)
    _add_box_rot(sc, *pt(0.0, front_y, y_mid), sign_w + 0.16, sign_h + 0.10, 0.10, yaw_rad, "KVGSignGreenDE", uv_scale=0.5)
    x_l, x_r = -sign_w * 0.5, sign_w * 0.5
    y_lo, y_hi = y_mid - sign_h * 0.5, y_mid + sign_h * 0.5
    n_front = (-bx, -bz)
    out_f = (n_front[0], -n_front[1], 0.0)
    p_bl = (pt(x_l, front_y, y_lo)[0] - bx * 0.06, y_lo, pt(x_l, front_y, y_lo)[2] - bz * 0.06)
    p_br = (pt(x_r, front_y, y_lo)[0] - bx * 0.06, y_lo, pt(x_r, front_y, y_lo)[2] - bz * 0.06)
    p_tr = (pt(x_r, front_y, y_hi)[0] - bx * 0.06, y_hi, pt(x_r, front_y, y_hi)[2] - bz * 0.06)
    p_tl = (pt(x_l, front_y, y_hi)[0] - bx * 0.06, y_hi, pt(x_l, front_y, y_hi)[2] - bz * 0.06)
    _emit_quad_oriented(sc, [p_bl, p_br, p_tr, p_tl], text_key, out_f, uv_rect=(0.0, 0.0, 1.0, 1.0))
    p_bl2 = (pt(x_l, front_y, y_lo)[0] + bx * 0.06, y_lo, pt(x_l, front_y, y_lo)[2] + bz * 0.06)
    p_br2 = (pt(x_r, front_y, y_lo)[0] + bx * 0.06, y_lo, pt(x_r, front_y, y_lo)[2] + bz * 0.06)
    p_tr2 = (pt(x_r, front_y, y_hi)[0] + bx * 0.06, y_hi, pt(x_r, front_y, y_hi)[2] + bz * 0.06)
    p_tl2 = (pt(x_l, front_y, y_hi)[0] + bx * 0.06, y_hi, pt(x_l, front_y, y_hi)[2] + bz * 0.06)
    out_b = (bx, -bz, 0.0)
    _emit_quad_oriented(sc, [p_br2, p_bl2, p_tl2, p_tr2], text_key, out_b, uv_rect=(0.0, 0.0, 1.0, 1.0))
    for lxx in (-sign_w * 0.32, sign_w * 0.32):
        bx_c = pt(lxx, front_y + 0.08, y_mid + sign_h * 0.5 + 0.10)
        _add_box_rot(sc, bx_c[0], bx_c[1], bx_c[2], 0.06, 0.24, 0.06, yaw_rad, "DarkMetalFrameDE", uv_scale=0.5)


def _build_lindenberg_hub(sc: MapScene, gt, bounds, built_polys):
    """Full Lindenberg tram stop hub: raised south + north platforms with Cycle 3 TactileYellowDE
    platform-edge guidance strips, 4-bay & 3-bay tram shelters with KVG 'LINDENBERG' signage,
    3-bay east bus shelter, 20 portal/cantilever catenary masts, twin wires, NVV pylons, planters,
    bollards, StVO signs, zebra crossing."""
    rails = gt["fsb"].get("tram_rails", [])
    r2 = rails[2]["pts"]   # north track
    r3 = rails[3]["pts"]   # south track
    mesh = sc.mesh
    x0, x1, z0, z1 = bounds

    def build_platform(rail_pts, side, x_start, x_end, width=2.55, step=3.2):
        """Emit a raised platform strip with smooth graded top, inner/outer retaining walls, buried skirt
        and a Cycle 3 TactileYellowDE danger line along the platform edge."""
        stations = []
        x = x_start
        while x <= x_end + 1e-6:
            cx, ry, rz, tx, tz, nx, nz = _track_frame(rail_pts, x)
            d_in, d_out = 1.55, 1.55 + width
            xi, zi = x + nx * side * d_in, rz + nz * side * d_in
            xo, zo = x + nx * side * d_out, rz + nz * side * d_out
            gi = sc.ground_y(xi, zi)
            go = sc.ground_y(xo, zo)
            ytop = max(ry + 0.30, go + 0.025, gi + 0.025)
            stations.append({
                "x": x, "ry": ry, "tx": tx, "tz": tz, "nx": nx, "nz": nz,
                "side": side, "xi": xi, "zi": zi, "xo": xo, "zo": zo,
                "gi": gi, "go": go, "ytop": ytop,
            })
            x += step

        ys = [s["ytop"] for s in stations]
        for _ in range(2):
            ys = [ys[0]] + [0.25 * ys[i - 1] + 0.5 * ys[i] + 0.25 * ys[i + 1] for i in range(1, len(ys) - 1)] + [ys[-1]]
            for i, s in enumerate(stations):
                ys[i] = max(ys[i], s["ry"] + 0.30, s["go"] + 0.022, s["gi"] + 0.022)
        for i, s in enumerate(stations):
            s["ytop"] = ys[i]

        def out_face_dir(s):
            return (s["nx"] * s["side"], -s["nz"] * s["side"], 0.0)

        def interp_edge(s, frac_in_to_out):
            return (s["xi"] + (s["xo"] - s["xi"]) * frac_in_to_out,
                    s["zi"] + (s["zo"] - s["zi"]) * frac_in_to_out)

        for i in range(len(stations) - 1):
            a, b = stations[i], stations[i + 1]
            pts_check = [(a["xi"], a["zi"]), (a["xo"], a["zo"]), (b["xi"], b["zi"]), (b["xo"], b["zo"])]
            if any(sc.is_asphalt(px, pz) for px, pz in pts_check):
                continue
            deck_fracs = [(0.0, 0.12, "granite_de"), (0.12, 0.86, "PlatformConcreteDE"), (0.86, 1.0, "granite_de")]
            if i % 2 == 0:
                deck_fracs[1] = (0.12, 0.86, "concrete_block_de")
            for f0, f1, mat_d in deck_fracs:
                ax0, az0 = interp_edge(a, f0)
                ax1, az1 = interp_edge(a, f1)
                bx0, bz0 = interp_edge(b, f0)
                bx1, bz1 = interp_edge(b, f1)
                l0 = sc.to_local(ax0, a["ytop"], az0)
                l1 = sc.to_local(ax1, a["ytop"], az1)
                l2 = sc.to_local(bx1, b["ytop"], bz1)
                l3 = sc.to_local(bx0, b["ytop"], bz0)
                mesh.add_quad_auto_uv(l0, l1, l2, l3, mat_d, uv_scale=0.35, force_up=True)
            # Cycle 3: TactileYellowDE platform-edge guidance strip (0.30 m wide, 8 mm raised)
            tf0, tf1 = 0.015, 0.125
            tax0, taz0 = interp_edge(a, tf0)
            tax1, taz1 = interp_edge(a, tf1)
            tbx0, tbz0 = interp_edge(b, tf0)
            tbx1, tbz1 = interp_edge(b, tf1)
            # Verify tactile strip corners are strictly off asphalt
            tact_pts = [(tax0, taz0), (tax1, taz1), (tbx1, tbz1), (tbx0, tbz0)]
            if not any(sc.is_asphalt(px, pz) for px, pz in tact_pts):
                tl0 = sc.to_local(tax0, a["ytop"] + 0.008, taz0)
                tl1 = sc.to_local(tax1, a["ytop"] + 0.008, taz1)
                tl2 = sc.to_local(tbx1, b["ytop"] + 0.008, tbz1)
                tl3 = sc.to_local(tbx0, b["ytop"] + 0.008, tbz0)
                mesh.add_quad_auto_uv(tl0, tl1, tl2, tl3, "TactileYellowDE", uv_scale=0.8, force_up=True)
            # Inner retaining wall (from top down to rail bed -0.55)
            in_dir = out_face_dir(a)
            in_dir = (-in_dir[0], -in_dir[1], 0.0)
            _emit_quad_oriented(sc, [(a["xi"], a["ry"] - 0.55, a["zi"]), (b["xi"], b["ry"] - 0.55, b["zi"]),
                                     (b["xi"], b["ytop"], b["zi"]), (a["xi"], a["ytop"], a["zi"])],
                                "concrete_conc", in_dir, uv_scale=0.35)
            _emit_quad_oriented(sc, [(a["xo"], a["go"] - 0.55, a["zo"]), (b["xo"], b["go"] - 0.55, b["zo"]),
                                     (b["xo"], b["ytop"], b["zo"]), (a["xo"], a["ytop"], a["zo"])],
                                "concrete_conc", out_face_dir(a), uv_scale=0.35)
        if len(stations) >= 2:
            for s, yaw_sgn in ((stations[0], -1.0), (stations[-1], 1.0)):
                ta = _track_frame(rail_pts, s["x"] + yaw_sgn * 0.1)
                cap_dir = (ta[3] * yaw_sgn, -ta[4] * yaw_sgn, 0.0)
                _emit_quad_oriented(sc, [(s["xi"], s["ry"] - 0.55, s["zi"]), (s["xo"], s["go"] - 0.55, s["zo"]),
                                         (s["xo"], s["ytop"], s["zo"]), (s["xi"], s["ytop"], s["zi"])],
                                    "concrete_conc", cap_dir, uv_scale=0.35)
        # Platform name / timetable totem post at mid platform (lean)
        return stations

    st_south = build_platform(r3, +1.0, 10042.0, 10112.2, width=2.55, step=3.2)
    st_north = build_platform(r2, -1.0, 10050.0, 10111.0, width=2.05, step=3.2)

    # --- Cycle 4: Smooth paved south platform island link (x 10110.5..10113.2, z -4771..-4743.5)
    # ties south tram platform -> zebra crossing -> east bus shelter (10110,-4750) -> station totem.
    # Every quad is strictly off GM_ASPHALT, ground-conforming, with buried concrete skirt edges.
    island_key_main, island_key_blades, island_key_tt = _make_kvg_lindenberg_textures(sc)
    island_z_rows = [-4771.0, -4767.5, -4764.0, -4760.5, -4757.0, -4753.5, -4750.0, -4746.5, -4743.5]
    for iz in range(len(island_z_rows) - 1):
        za, zb = island_z_rows[iz], island_z_rows[iz + 1]
        xa, xb = 10110.6, 10112.55
        corners = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
        if any(sc.is_asphalt(px, pz) for px, pz in corners):
            continue
        # confirm center + lateral margins off asphalt
        if any(sc.is_asphalt(qx, qz) for qx, qz in ((0.5 * (xa + xb), 0.5 * (za + zb)),
                                                     (xb + 0.35, 0.5 * (za + zb)), (xa - 0.35, 0.5 * (za + zb)))):
            continue
        g_vals = [sc.ground_y(px, pz) for px, pz in corners]
        y_top = max(g_vals) + 0.032
        l_pts = [sc.to_local(px, y_top, pz) for px, pz in corners]
        mat_is = "PlatformConcreteDE" if iz % 2 == 0 else "granite_de"
        mesh.add_quad_auto_uv(l_pts[0], l_pts[1], l_pts[2], l_pts[3], mat_is, uv_scale=0.40, force_up=True)
        # raised flush tactile guiding strip down island center (slightly brighter granite/blocks)
        if za <= -4745.0 and iz % 2 == 1:
            xm0, xm1 = 10111.3, 10111.85
            tc = [(xm0, za + 0.2), (xm1, za + 0.2), (xm1, zb - 0.2), (xm0, zb - 0.2)]
            if not any(sc.is_asphalt(px, pz) for px, pz in tc):
                tl = [sc.to_local(px, y_top + 0.008, pz) for px, pz in tc]
                mesh.add_quad_auto_uv(tl[0], tl[1], tl[2], tl[3], "TactileYellowDE", uv_scale=0.8, force_up=True)

    # --- B) Catenary portals & cantilever masts ---
    portal_xs = [10036, 10050, 10064, 10078, 10092, 10106, 10120, 10150, 10164, 10178, 10192, 10206,
                 10220, 10236, 10252, 10268, 10284, 10300, 10316, 10330]
    contact_pts = {0: [], 1: []}
    blade_masts = {
        10050: (0, 1), 10064: (2, 3), 10078: (1, 2), 10092: (3, 0),
        10106: (0, 3), 10120: (2, 1), 10150: (2, 0), 10164: (1, 3),
        10178: (0, 2), 10206: (3, 1), 10220: (1, 0), 10252: (0, 2),
    }

    for x_p in portal_xs:
        y2, z2 = _interp_rail(r2, x_p)
        y3, z3 = _interp_rail(r3, x_p)
        zc = 0.5 * (z2 + z3)
        _, _, _, tx, tz, nx, nz = _track_frame(r2, x_p)
        yaw_track = math.atan2(-tz, tx)
        yaw_norm = math.atan2(-nz, nx)

        def find_mast_foot(off_candidates):
            for off in off_candidates:
                px, pz = x_p + nx * off, zc + nz * off
                if _spot_clear(sc, px, pz, bounds, pad_off=0.9, radius_check=0.62,
                               polys=built_polys, bld_margin=0.9) or (
                        x0 + 1.5 < px < x1 - 1.5 and z0 + 1.5 < pz < z1 - 1.5
                        and not sc.is_asphalt(px, pz)
                        and not any(sc.is_asphalt(px + 0.55 * math.cos(a * math.pi / 3),
                                                  pz + 0.55 * math.sin(a * math.pi / 3)) for a in range(6))
                        and not _in_any_poly(px, pz, built_polys, margin=0.8)):
                    return (px, pz, off)
            return None

        south = find_mast_foot((5.2, 5.8, 6.4, 7.0, 4.8, 7.6, 8.2))
        north = find_mast_foot((-6.2, -6.8, -7.4, -5.8, -8.2, -11.0, -13.0, -14.0))

        def emit_mast_post(px, pz, h=7.6):
            gy_m = sc.ground_y(px, pz)
            lx, ly, lz = sc.to_local(px, gy_m, pz)
            mesh.add_cylinder_world(lx, ly, lz - 0.85, lz + 0.30, 0.21, "concrete_conc", segs=6, cap_top=True)
            mesh.add_cylinder_world(lx, ly, lz + 0.26, lz + h, 0.092, "DarkMetalFrameDE", segs=6, cap_top=True)
            return gy_m

        base_gy = min(y2, y3) - 0.3
        if south is not None:
            gy_s = emit_mast_post(south[0], south[1], h=7.65)
            base_gy = gy_s
            if x_p in blade_masts:
                # Cycle 4: mast-mounted KVG route blades facing along the track corridor
                for bi, tile_i in enumerate(blade_masts[x_p]):
                    a_bl = math.degrees(math.atan2(-tx, -tz))
                    _emit_route_blade(sc, south[0], gy_s + 3.55 - bi * 0.62, south[1], a_bl,
                                      island_key_blades, tile_i, size=0.54)
            if north is not None:
                gy_n = emit_mast_post(north[0], north[1], h=7.65)
                bx_c, bz_c = 0.5 * (south[0] + north[0]), 0.5 * (south[1] + north[1])
                span_l = math.hypot(south[0] - north[0], south[1] - north[1])
                beam_y = min(gy_s, gy_n) + 7.15
                _add_box_rot(sc, bx_c, beam_y, bz_c, span_l + 0.6, 0.13, 0.13, yaw_norm, "DarkMetalFrameDE", uv_scale=0.5)
                _add_box_rot(sc, bx_c, beam_y + 0.38, bz_c, span_l * 0.55, 0.08, 0.08, yaw_norm, "DarkMetalFrameDE", uv_scale=0.5)
            else:
                arm_y = gy_s + 7.05
                arm_reach = 5.4 if south[2] < 6.0 else 5.0
                ax_c = south[0] - nx * (arm_reach * 0.5)
                az_c = south[1] - nz * (arm_reach * 0.5)
                _add_box_rot(sc, ax_c, arm_y, az_c, arm_reach, 0.075, 0.075, yaw_norm, "DarkMetalFrameDE", uv_scale=0.5)
        else:
            sp = _safe_spot(sc, x_p + nx * 5.6, zc + nz * 5.6, bounds, pad_off=1.0, radius_check=0.5,
                            polys=built_polys, bld_margin=0.7)
            if sp is not None:
                base_gy = emit_mast_post(sp[0], sp[1], h=7.65)

        for ti, (y_t, z_t) in enumerate(((y2, z2), (y3, z3))):
            wx_t, wz_t = x_p, z_t
            g_t = max(base_gy + 5.95, sc.ground_y(wx_t, wz_t) + 5.65)
            contact_pts[ti].append((wx_t, g_t, wz_t))
            hang_top = max(g_t + 1.25, sc.ground_y(wx_t, wz_t) + 6.95)
            _add_wire(sc, (wx_t, g_t, wz_t), (wx_t, hang_top, wz_t), thick=0.055)

    for ti in (0, 1):
        pts_t = contact_pts[ti]
        for i in range(len(pts_t) - 1):
            a, b = pts_t[i], pts_t[i + 1]
            _add_wire(sc, a, b, thick=0.042)
            a_m = (a[0], a[1] + 0.55, a[2])
            b_m = (b[0], b[1] + 0.55, b[2])
            _add_wire(sc, a_m, b_m, thick=0.035)

    # --- C) Large tram shelters on south platform with enlarged 0.50 m KVG "LINDENBERG" signage ---
    sign_key_lin = island_key_main
    for sh_station_x, sh_bays in ((10055.0, 4), (10095.0, 3)):
        _, _, rz_s, tx_s, tz_s, nx_s, nz_s = _track_frame(r3, sh_station_x)
        sh_x = sh_station_x + nx_s * 2.82
        sh_z = rz_s + nz_s * 2.82
        sh_yaw_deg = math.degrees(math.atan2(-nx_s, -nz_s))
        need_r = 5.7 if sh_bays >= 4 else 4.6
        sp = _safe_spot(sc, sh_x, sh_z, bounds, pad_off=1.8, radius_check=need_r,
                        polys=built_polys, bld_margin=2.0)
        if sp is not None:
            try:
                info = sc.add_bus_shelter(sp, yaw=sh_yaw_deg, bays=sh_bays, style="de_glass_dark")
                _emit_shelter_stop_sign(sc, sp, sh_yaw_deg, sh_bays, info["min_ground_y"], sign_key_lin,
                                        sign_h=0.52, sign_w=3.45)
            except Exception as exc:
                print(f"[KS-089][warn] tram shelter ({sh_x:.1f},{sh_z:.1f}): {exc}", flush=True)

    # East Lindenberg bus stop (3-bay shelter, open front facing east toward service road)
    sp_e = (10110.0, -4750.0)
    if not _spot_clear(sc, sp_e[0], sp_e[1], bounds, pad_off=2.0, radius_check=3.8, polys=built_polys, bld_margin=1.8):
        sp_e = _safe_spot(sc, sp_e[0], sp_e[1], bounds, pad_off=2.0, radius_check=4.4, polys=built_polys, bld_margin=1.8)
    if sp_e is not None:
        try:
            info_e = sc.add_bus_shelter(sp_e, yaw=93.9, bays=3, style="de_glass_dark")
            _emit_shelter_stop_sign(sc, sp_e, 93.9, 3, info_e["min_ground_y"], sign_key_lin,
                                    sign_h=0.50, sign_w=3.25)
        except Exception as exc:
            print(f"[KS-089][warn] east bus shelter: {exc}", flush=True)

    # Freestanding double-sided KVG 'LINDENBERG' station name totems at both platform ends + island end
    try:
        _emit_station_totem(sc, 10045.0, -4788.4, 90.0, sign_key_lin)
        _emit_station_totem(sc, 10110.0, -4778.0, 270.0, sign_key_lin)
        _emit_station_totem(sc, 10112.25, -4766.8, 90.0, sign_key_lin)
    except Exception as exc:
        print(f"[KS-089][warn] station totem: {exc}", flush=True)

    # Cycle 5: double-sided KVG platform timetable pylon on island walkway + 3-hoop bike rack
    try:
        tp_x, tp_z = 10111.65, -4755.9
        tp_gy = sc.ground_y(tp_x, tp_z)
        for dz_p in (-0.62, 0.62):
            lx_p, ly_p, lz_p = sc.to_local(tp_x, tp_gy, tp_z + dz_p)
            sc.mesh.add_cylinder_world(lx_p, ly_p, lz_p - 0.35, lz_p + 0.18, 0.14, "concrete_conc", segs=6, cap_top=True)
            sc.mesh.add_cylinder_world(lx_p, ly_p, lz_p + 0.14, lz_p + 2.35, 0.048, "DarkMetalFrameDE", segs=6, cap_top=True)
        _add_box_rot(sc, tp_x, tp_gy + 1.58, tp_z, 1.42, 1.52, 0.085, 1.5708, "DarkMetalFrameDE", uv_scale=0.5)
        for sgn_n in (-1.0, 1.0):
            px_t = tp_x + sgn_n * 0.05
            y0_t, y1_t = tp_gy + 0.82, tp_gy + 2.34
            z_l, z_r = tp_z - 0.71, tp_z + 0.71
            if sgn_n > 0:
                p0, p1, p2, p3 = (px_t, y0_t, z_l), (px_t, y0_t, z_r), (px_t, y1_t, z_r), (px_t, y1_t, z_l)
                out_n = (1.0, 0.0, 0.0)
            else:
                p0, p1, p2, p3 = (px_t, y0_t, z_r), (px_t, y0_t, z_l), (px_t, y1_t, z_l), (px_t, y1_t, z_r)
                out_n = (-1.0, 0.0, 0.0)
            _emit_quad_oriented(sc, [p0, p1, p2, p3], island_key_tt, out_n, uv_rect=(0.0, 0.0, 1.0, 1.0))
        _emit_bike_rack(sc, 10111.65, -4762.55, 90.0, hoops=3)
    except Exception as exc:
        print(f"[KS-089][warn] timetable pylon/island rack: {exc}", flush=True)

    # --- D) Tram hub fixtures (lean subset preserving budget: NVV pylons, planters, bollards, signs) ---
    for px, pz, yaw in ((10050.0, -4783.8, 0.3), (10093.0, -4777.0, 0.3)):
        _safe_prop(sc, furniture_de.add_nvv_stop_pylon, px, pz, bounds, radius_check=1.0,
                   polys=built_polys, ground_r=0.4, yaw=yaw)
    for px, pz in ((10046.31, -4783.16), (10068.0, -4780.0), (10113.09, -4750.09)):
        _emit_lean_planter(sc, px, pz, seed=int(px))
    _emit_lean_bench(sc, 10060.0, -4780.6, yaw_deg=162.0)
    _emit_lean_bench(sc, 10111.7, -4758.0, yaw_deg=0.0)
    for px, pz in ((10052.0, -4782.8), (10106.0, -4741.5)):
        _safe_prop(sc, furniture_de.add_stvo_bollard, px, pz, bounds, radius_check=0.8,
                   polys=built_polys, ground_r=0.4, yaw=0.0, style="drop_post")
    for sx, sz, syaw, code in ((10046.0, -4781.0, 290.0, "H"), (10075.0, -4784.0, 260.0, "Z205"),
                               (10126.0, -4752.0, 180.0, "Z274-30"), (10130.0, -4785.0, 90.0, "H")):
        _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.85,
                   polys=built_polys, yaw=math.radians(syaw), code=code, height=2.2)
    _add_zebra_rm(sc, 10133.5, -4766.8, 0.985, 0.174, bars=6)
    # Cycle 4: flush RM zebra bars bridging the south platform island / totem directly to the east bus shelter side
    _add_zebra_rm(sc, 10114.8, -4766.8, 0.997, 0.080, bars=4)


# ---------------------------------------------------------------------------
# Ground decals: zebra crossings
# ---------------------------------------------------------------------------
def _add_zebra_rm(sc: MapScene, cx, cz, ux, uz, bars=6):
    """German zebra crossing as flush RM_ZebraWhiteDE decal strips conforming vertex-exact to asphalt."""
    vx, vz = -uz, ux
    total_span = bars * 0.50 + (bars - 1) * 0.50
    start = -0.5 * total_span + 0.25
    placed = 0
    for b_i in range(bars):
        uc = start + b_i * 1.0
        for v_off in (-1.6, 0.0, 1.6):
            corners = [
                (cx + ux * (uc - 0.25) + vx * (v_off - 0.5), cz + uz * (uc - 0.25) + vz * (v_off - 0.5)),
                (cx + ux * (uc + 0.25) + vx * (v_off - 0.5), cz + uz * (uc + 0.25) + vz * (v_off - 0.5)),
                (cx + ux * (uc + 0.25) + vx * (v_off + 0.5), cz + uz * (uc + 0.25) + vz * (v_off + 0.5)),
                (cx + ux * (uc - 0.25) + vx * (v_off + 0.5), cz + uz * (uc - 0.25) + vz * (v_off + 0.5)),
            ]
            if not all(sc.fsb.has_asphalt(px, pz) for px, pz in corners):
                continue
            pts_l = []
            ok = True
            for px, pz in corners:
                ry = sc.fsb.surface_y(px, pz, mode="road")
                hits = [y for m, y, _ in sc.fsb.hits_at(px, pz) if m == 0]
                if not hits:
                    ok = False
                    break
                dy = (ry + 0.016) - max(hits)
                if not (0.005 <= dy <= 0.038):
                    ok = False
                    break
                pts_l.append(sc.to_local(px, ry + 0.016, pz))
            if not ok:
                continue
            sc.mesh.add_quad_auto_uv(pts_l[0], pts_l[1], pts_l[2], pts_l[3], "RM_ZebraWhiteDE", force_up=True)
        placed += 1
    return placed


# ---------------------------------------------------------------------------
# Smooth sidewalks (audit-validated, anti-wavy) & curbs
# ---------------------------------------------------------------------------
def _offset_polyline(pts, off):
    out = []
    n = len(pts)
    for i in range(n):
        if i == 0:
            dx, dz = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]
        elif i == n - 1:
            dx, dz = pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1]
        else:
            dx, dz = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        out.append((pts[i][0] + nx * off, pts[i][1] + nz * off))
    return out


def _is_curb_mat_name(name):
    n = name.lower()
    return any(k in n for k in ("curb", "kerb", "bordstein", "gutter"))


def _strict_try_sidewalk(sc, edge_pts, side, width=1.8, curb_h=0.12):
    """Add smooth curb+sidewalk run with exact rollback if any road hit or wavy curb would fail audit."""
    if len(sc.mesh.verts) > TOTAL_VERT_CAP + 250:
        return False
    for x, z in edge_pts:
        if sc.is_asphalt(x, z):
            return False
    v0 = len(sc.mesh.verts)
    f0 = len(sc.mesh.faces)
    fm0 = len(sc.mesh.face_mats)
    fu0 = len(sc.mesh.face_uvs)
    fs0 = len(sc.mesh.face_smooth)
    cp0 = len(sc.curb_profiles)
    try:
        sc.add_sidewalk(edge_pts, side=side, width=width, curb_h=curb_h,
                        paver="concrete_block_de", sett_gutter=0.0,
                        curb_style="granite_de", guard_asphalt=True)
    except Exception:
        return False
    bad = False
    if len(sc.curb_profiles) <= cp0:
        bad = True
    else:
        cp = sc.curb_profiles[-1]
        if cp["max_curv"] > min(cp["max_curv_allowed"], 0.011):
            bad = True
        else:
            pxz = cp["pts_xz"]
            step_s = max(1, len(pxz) // 20)
            for px, pz in pxz[::step_s]:
                if sc.is_asphalt(float(px), float(pz)):
                    bad = True
                    break
    if not bad:
        curb_top_pts = []
        for fi in range(f0, len(sc.mesh.faces)):
            mat = sc.mesh.face_mats[fi]
            is_curb = _is_curb_mat_name(mat)
            for vi in sc.mesh.faces[fi]:
                if vi < v0:
                    continue
                lx, ly, lz = sc.mesh.verts[vi]
                wx, wy, wz = lx + sc.anchor_x, lz + sc.anchor_y, sc.anchor_z - ly
                if is_curb:
                    curb_top_pts.append((wx, wy, wz))
                if not sc.fsb.has_asphalt(wx, wz):
                    continue
                hits = [y for m, y, _ in sc.fsb.hits_at(wx, wz) if m == 0]
                if not hits:
                    continue
                dy = wy - max(hits)
                if is_curb:
                    if not (0.0 <= dy <= 0.30):
                        bad = True
                        break
                else:
                    if -0.35 <= dy < 5.20:
                        bad = True
                        break
            if bad:
                break
        if not bad and len(curb_top_pts) >= 12:
            xs = [p[0] for p in curb_top_pts]
            zs = [p[2] for p in curb_top_pts]
            xc_m, zc_m = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
            xzc = [(p[0] - xc_m, p[2] - zc_m, p[1]) for p in curb_top_pts]
            cov_xx = sum(p[0] * p[0] for p in xzc)
            cov_zz = sum(p[1] * p[1] for p in xzc)
            cov_xz = sum(p[0] * p[1] for p in xzc)
            tr = cov_xx + cov_zz
            det = cov_xx * cov_zz - cov_xz * cov_xz
            disc = max(0.0, tr * tr * 0.25 - det) ** 0.5
            lam = tr * 0.5 + disc
            if abs(cov_xz) > 1e-9:
                ax_x, ax_z = lam - cov_zz, cov_xz
            elif cov_xx >= cov_zz:
                ax_x, ax_z = 1.0, 0.0
            else:
                ax_x, ax_z = 0.0, 1.0
            al = math.hypot(ax_x, ax_z) or 1.0
            ax_x /= al
            ax_z /= al
            us = [p[0] * ax_x + p[1] * ax_z for p in xzc]
            u_min = min(us)
            bins = {}
            for u, p in zip(us, xzc):
                bi = int(math.floor(u - u_min))
                bins.setdefault(bi, []).append(p[2])
            vals = []
            for bi in sorted(bins.keys()):
                arr = sorted(bins[bi])
                vals.append(arr[len(arr) // 2])
            if len(vals) >= 3:
                for k in range(len(vals) - 1):
                    if abs(vals[k + 1] - vals[k]) > 0.035:
                        bad = True
                        break
                if not bad:
                    for k in range(1, len(vals) - 1):
                        d2 = abs(vals[k + 1] - 2.0 * vals[k] + vals[k - 1])
                        if d2 > 0.055:
                            bad = True
                            break
    if bad:
        del sc.mesh.verts[v0:]
        del sc.mesh.faces[f0:]
        del sc.mesh.face_mats[fm0:]
        del sc.mesh.face_uvs[fu0:]
        del sc.mesh.face_smooth[fs0:]
        del sc.curb_profiles[cp0:]
        return False
    return True


def _add_sidewalks_for_block(sc, bounds, gt, built_polys, max_runs=4, width=1.8, seed=1):
    """Scan FSB road_edges inside bounds and add smooth validated curb+sidewalk runs."""
    x0b, x1b, z0b, z1b = bounds
    cands = []
    for re_item in gt["fsb"].get("road_edges", []):
        rcls = str(re_item.get("road_class") or "")
        if rcls not in ("residential", "unclassified", "tertiary", "service", "primary", "secondary"):
            continue
        pts = re_item.get("pts") or []
        if len(pts) < 2:
            continue
        w = float(re_item.get("width_m") or 5.5)
        poly = []
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            L = math.hypot(b[0] - a[0], b[2] - a[2])
            if L < 0.5:
                continue
            nseg = max(1, int(math.ceil(L / 9.0)))
            for k in range(nseg + (1 if i == len(pts) - 2 else 0)):
                t = k / float(nseg)
                poly.append((a[0] + (b[0] - a[0]) * t, a[2] + (b[2] - a[2]) * t))
        cur = []
        for p in poly:
            inside = (x0b + 4.0 < p[0] < x1b - 4.0 and z0b + 4.0 < p[1] < z1b - 4.0)
            if inside:
                cur.append(p)
            else:
                if len(cur) >= 3:
                    cands.append((re_item.get("edge_id", 0), len(cur), w, cur))
                cur = []
        if len(cur) >= 3:
            cands.append((re_item.get("edge_id", 0), len(cur), w, cur))
    cands.sort(key=lambda t: ((t[0] or 0) * 13.7 + t[1] * 7.1 + seed * 19.3) % 101.0)
    placed = 0
    used_mid = []
    for eid, nlen, w, run in cands:
        if placed >= max_runs or len(sc.mesh.verts) > TOTAL_VERT_CAP - 150:
            break
        seg = run[:8]
        trimmed = [seg[0]]
        for p in seg[1:]:
            cur_len = sum(math.hypot(trimmed[i + 1][0] - trimmed[i][0], trimmed[i + 1][1] - trimmed[i][1]) for i in range(len(trimmed) - 1))
            if cur_len + math.hypot(p[0] - trimmed[-1][0], p[1] - trimmed[-1][1]) > 64.0:
                break
            trimmed.append(p)
        if len(trimmed) < 3:
            continue
        midx = sum(p[0] for p in trimmed) / len(trimmed)
        midz = sum(p[1] for p in trimmed) / len(trimmed)
        if any(math.hypot(midx - ux_, midz - uz_) < 38.0 for ux_, uz_ in used_mid):
            continue
        for off_m in (w * 0.5 + 0.45, -(w * 0.5 + 0.45)):
            edge = _offset_polyline(trimmed, off_m)
            ys = [sc.ground_y(x, z) for x, z in edge]
            if max(ys) - min(ys) > 4.2:
                continue
            side = 1 if off_m > 0 else -1
            if _strict_try_sidewalk(sc, edge, side=side, width=width):
                placed += 1
                used_mid.append((midx, midz))
                break
    return placed


def _safe_curb(sc, pts, bounds, polys):
    if len(sc.mesh.verts) > TOTAL_VERT_CAP - 50:
        return False
    x0b, x1b, z0b, z1b = bounds
    clean = []
    for x, z in pts:
        if not (x0b + 1.0 < x < x1b - 1.0 and z0b + 1.0 < z < z1b - 1.0 and not sc.is_asphalt(x, z)):
            return False
        if polys and _in_any_poly(x, z, polys, margin=1.6):
            return False
        clean.append((float(x), float(z)))
    total_len = sum(math.hypot(clean[i + 1][0] - clean[i][0], clean[i + 1][1] - clean[i][1]) for i in range(len(clean) - 1))
    if total_len < 8.0 or total_len > 38.0:
        return False
    span_y = [sc.ground_y(clean[0][0], clean[0][1])]
    for i in range(len(clean) - 1):
        ax, az = clean[i]
        bx, bz = clean[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 2.0:
            continue
        n = max(2, int(round(L / 1.5)))
        ux, uz = (bx - ax) / L, (bz - az) / L
        nx, nz = -uz, ux
        for k in range(1, n + 1):
            px, pz = ax + ux * (L * k / n), az + uz * (L * k / n)
            for d in (-0.55, 0.0, 0.55):
                if sc.is_asphalt(px + nx * d, pz + nz * d):
                    return False
            span_y.append(sc.ground_y(px, pz))
    if max(span_y) - min(span_y) > 0.30:
        return False
    try:
        sc.add_curb_ribbon(clean, curb_h=0.12, width=0.16, skirt_depth=0.30,
                           style="granite_de", guard_asphalt=True)
        return True
    except Exception:
        return False


def _scan_curbs(sc, bounds, polys, count=2, seed=1):
    x0, x1, z0, z1 = bounds
    found = []
    for ix in range(13):
        for iz in range(13):
            x = x0 + 32.0 + (x1 - x0 - 84.0) * (ix + 0.5) / 13.0
            z = z0 + 32.0 + (z1 - z0 - 84.0) * (iz + 0.5) / 13.0
            for dx, dz in ((24.0, 0.0), (0.0, 24.0)):
                pts = [(x + dx * k / 4.0, z + dz * k / 4.0) for k in range(5)]
                ok = True
                for px, pz in pts:
                    for off in (-0.55, 0.0, 0.55):
                        ox, oz = (px, pz + off) if dx else (px + off, pz)
                        if sc.is_asphalt(ox, oz):
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    continue
                ys = [sc.ground_y(px, pz) for px, pz in pts]
                if max(ys) - min(ys) > 0.26:
                    continue
                if polys and any(_in_any_poly(px, pz, polys, margin=1.8) for px, pz in pts):
                    continue
                found.append((round(pts[0][0], 1), round(pts[0][1], 1), round(pts[-1][0], 1), round(pts[-1][1], 1)))
    found.sort(key=lambda t: ((t[0] * 7.1 + t[1] * 3.7 + seed * 13.0) % 71.0))
    placed = 0
    used = []
    for a, b, c, d in found:
        if placed >= count or len(sc.mesh.verts) > TOTAL_VERT_CAP - 60:
            break
        if any(math.hypot(0.5 * (a + c) - ux_, 0.5 * (b + d) - uz_) < 55.0 for ux_, uz_ in used):
            continue
        if _safe_curb(sc, [(a, b), (c, d)], bounds, polys):
            placed += 1
            used.append((0.5 * (a + c), 0.5 * (b + d)))
    return placed


# ---------------------------------------------------------------------------
# Cycle 3: Lean alpha-MASK hedges, garden walls/fences, parked cars, lean bench
# ---------------------------------------------------------------------------
def _emit_lean_hedge(sc, pts_xz, sx, seed=1, height=1.08, width=0.74, wall_kind="wall", wall_side=1):
    """Low-poly organic alpha-MASK privet hedge run (~70-95 verts for 5.4 m) paired with an optional
    low garden wall or timber fence. Every card vertex is verified strictly off GM_ASPHALT and each
    station has a grounded bottom card so Gate 6b levitation never trips."""
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    if len(pts) < 2:
        return False
    rng = random.Random(int(seed))
    # Build stations at ~1.15 m spacing
    stations = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg_l = math.hypot(x1 - x0, z1 - z0)
        ns = max(1, int(math.ceil(seg_l / 1.15)))
        for k in range(ns + (1 if i == len(pts) - 2 else 0)):
            t = k / float(ns)
            stations.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    if len(stations) < 2:
        return False
    if len(sc.mesh.verts) > TOTAL_VERT_CAP - 40:
        return False

    def card_ok(cx, cy, cz, uvec, vvec, hu, hv):
        """Check the 4 world-space corners of a card are off asphalt."""
        pts_c = []
        for su in (-1.0, 1.0):
            for sv in (-1.0, 1.0):
                wx = cx + uvec[0] * hu * su + vvec[0] * hv * sv
                wy = cy + uvec[1] * hu * su + vvec[1] * hv * sv
                wz = cz + uvec[2] * hu * su + vvec[2] * hv * sv
                pts_c.append((wx, wy, wz))
        for wx, wy, wz in pts_c:
            if sc.is_asphalt(wx, wz):
                return None
        return [sc.to_local(wx, wy, wz) for wx, wy, wz in pts_c]

    def emit_card(cx, cy, cz, uvec, vvec, hu, hv, mat):
        lp = card_ok(cx, cy, cz, uvec, vvec, hu, hv)
        if lp is None:
            return False
        ul = math.sqrt(sum(v * v for v in uvec)) or 1.0
        vl = math.sqrt(sum(v * v for v in vvec)) or 1.0
        un = (uvec[0] / ul, uvec[1] / ul, uvec[2] / ul)
        vn = (vvec[0] / vl, vvec[1] / vl, vvec[2] / vl)
        sc.add_foliage_card(lp[0], un, vn, hu, hv, mat_name=mat)
        return True

    n_st = len(stations)
    emitted = 0
    for idx, (wx, wz) in enumerate(stations):
        # keep cards clear of the garden wall strip (0.64 m offset): LATERAL_OK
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
        # Only emit when hedge sample points are clear of GM_ASPHALT (center +/- 0.34 m lateral, +/- 0.42 m tangent)
        lateral_ok = True
        for lat_chk in (-0.22, 0.0, 0.22):
            for fwd in (0.0,):
                if sc.is_asphalt(wx + nx * lat_chk + tx * fwd, wz + nz * lat_chk + tz * fwd):
                    lateral_ok = False
                    break
            if not lateral_ok:
                break
        if not lateral_ok:
            continue
        u_vec = (tx, 0.0, tz)
        v_vec = (nx, 0.0, nz)
        lateral_ok = True
        for lat_chk in (-0.30, 0.0, 0.30):
            if sc.is_asphalt(wx + nx * lat_chk + tx * 0.42, wz + nz * lat_chk + tz * 0.42) or sc.is_asphalt(wx + nx * lat_chk - tx * 0.42, wz + nz * lat_chk - tz * 0.42):
                lateral_ok = False
                break
        if not lateral_ok:
            continue
        # check off-asphalt corners in world space before adding via world helper
        def add_card_local(center_w, u_w, v_w, hu, hv, mat):
            nonlocal emitted
            # corners world
            corners = []
            for su in (-1.0, 1.0):
                for sv in (-1.0, 1.0):
                    corners.append((center_w[0] + u_w[0] * hu * su + v_w[0] * hv * sv,
                                    center_w[1] + u_w[1] * hu * su + v_w[1] * hv * sv,
                                    center_w[2] + u_w[2] * hu * su + v_w[2] * hv * sv))
            for cxw, cyw, czw in corners:
                if sc.is_asphalt(cxw, czw):
                    return False
            # add directly in local space: u_w/v_w are world dirs; convert point offsets via to_local delta
            cl = sc.to_local(center_w[0], center_w[1], center_w[2])
            ul = math.hypot(u_w[0], u_w[1], u_w[2]) or 1.0
            vl = math.hypot(v_w[0], v_w[1], v_w[2]) or 1.0
            # world (dx,dy,dz) -> local (dx, -dz, dy)
            uloc = (u_w[0] / ul, -u_w[2] / ul, u_w[1] / ul)
            vloc = (v_w[0] / vl, -v_w[2] / vl, v_w[1] / vl)
            sc.add_foliage_card(cl, uloc, vloc, hu, hv, mat_name=mat)
            emitted += 1
            return True

        # Bottom grounding card (vertical, along tangent, buried below ground)
        add_card_local((wx, gy + 0.14, wz), u_vec, v_vec, 0.62, 0.30, "BotanicalLeafDarkDE")
        # Left & right flank cards (vertical along tangent at lateral offsets, slight tilt)
        for sgn in (-1.0, 1.0):
            lat = sgn * (0.5 * w_cur * 0.56)
            cy = gy + h_cur * 0.56
            tilt = sgn * 0.14
            add_card_local((wx + nx * lat, cy, wz + nz * lat),
                           (tx, 0.0, tz), (nx * tilt, 1.0, nz * tilt),
                           cs * 0.86, h_cur * 0.42, mat_l)
        # Crown card (angled off horizontal across top)
        add_card_local((wx, gy + h_cur * 0.92, wz),
                       (tx, 0.0, tz), (nx * 0.86, 0.50, nz * 0.86),
                       cs * 0.82, 0.40, mat_l)
        # Occasional front-facing filler toward road side (visible from street)
        if (idx + seed) % 2 == 0:
            lat = wall_side * (0.5 * w_cur * 0.45)
            add_card_local((wx + nx * lat, gy + h_cur * 0.60, wz + nz * lat),
                           (nx, 0.0, nz), (tx * 0.55, 0.80, tz * 0.55),
                           0.30, 0.38, "BotanicalLeafMaskDE")
        # End caps on first & last station
        if idx == 0 or idx == n_st - 1:
            add_card_local((wx, gy + h_cur * 0.55, wz), (nx, 0.0, nz), (tx * 0.35, 0.90, tz * 0.35),
                           0.30, h_cur * 0.40, mat_l)

    if emitted < 4:
        return False

    # Paired garden wall / stepped retaining wall or timber fence set 0.54 m in front of the hedge
    if wall_kind in ("wall", "fence") and len(stations) >= 2:
        x_a, z_a = stations[0]
        x_b, z_b = stations[-1]
        dx, dz = x_b - x_a, z_b - z_a
        ll = math.hypot(dx, dz) or 1.0
        tx, tz = dx / ll, dz / ll
        nx, nz = -tz, tx
        # On slopes place wall on downhill side so it reads as a stepped retaining wall hugging the terrace
        g_plus = sc.ground_y(x_a + nx * 0.60, z_a + nz * 0.60)
        g_minus = sc.ground_y(x_a - nx * 0.60, z_a - nz * 0.60)
        side_try = wall_side
        if abs(g_plus - g_minus) > 0.05:
            side_try = 1 if g_plus <= g_minus else -1
        for cand_side in (side_try, -side_try):
            if (not sc.is_asphalt(x_a + nx * 0.66 * cand_side, z_a + nz * 0.66 * cand_side)
                    and not sc.is_asphalt(x_b + nx * 0.66 * cand_side, z_b + nz * 0.66 * cand_side)):
                wall_side = cand_side
                break
        off = 0.54 * wall_side
        ax, az = x_a + nx * off, z_a + nz * off
        bx, bz = x_b + nx * off, z_b + nz * off
        ga = sc.ground_y(ax, az)
        gb = sc.ground_y(bx, bz)
        steep_run = abs(gb - ga) > 0.16 or abs(gb - ga) / max(1.0, ll) > 0.04
        if wall_kind == "wall":
            # Stepped retaining wall: short segments on steep slopes, each top stepped to local high ground
            # (+0.48 m) and bottom buried deep below local low ground (-0.62 m) -> levitation=0 guaranteed.
            seg_target = 1.25 if steep_run else 1.85
            seg_n = max(1, int(round(ll / seg_target)) if ll >= 1.2 else 1)
            segs = []
            for k in range(seg_n):
                t0, t1 = k / float(seg_n), (k + 1) / float(seg_n)
                sx0, sz0 = ax + (bx - ax) * t0, az + (bz - az) * t0
                sx1, sz1 = ax + (bx - ax) * t1, az + (bz - az) * t1
                mx_, mz_ = 0.5 * (sx0 + sx1), 0.5 * (sz0 + sz1)
                if any(sc.is_asphalt(qx, qz) for qx, qz in (
                        (sx0, sz0), (sx1, sz1), (mx_, mz_),
                        (mx_ - nx * 0.18, mz_ - nz * 0.18), (mx_ + nx * 0.18, mz_ + nz * 0.18),
                        (sx0 - nx * 0.12, sz0 - nz * 0.12), (sx0 + nx * 0.12, sz0 + nz * 0.12),
                        (sx1 - nx * 0.12, sz1 - nz * 0.12), (sx1 + nx * 0.12, sz1 + nz * 0.12))):
                    continue
                bx_lo, bx_hi = min(sx0, sx1) - 0.22, max(sx0, sx1) + 0.22
                bz_lo, bz_hi = min(sz0, sz1) - 0.22, max(sz0, sz1) + 0.22
                g_grid = []
                bad_g = False
                for fx in (0.0, 0.5, 1.0):
                    for fz in (0.0, 0.5, 1.0):
                        qx = bx_lo + (bx_hi - bx_lo) * fx
                        qz = bz_lo + (bz_hi - bz_lo) * fz
                        if sc.is_asphalt(qx, qz):
                            bad_g = True
                            break
                        g_grid.append(sc.ground_y(qx, qz))
                    if bad_g:
                        break
                if bad_g or not g_grid:
                    continue
                g_lo, g_hi = min(g_grid), max(g_grid)
                if (g_hi - g_lo) > 0.85:
                    continue
                top_s = (g_hi + 0.48) if (steep_run or (g_hi - g_lo) > 0.18) else (g_lo + 0.50)
                bot_s = g_lo - 0.62
                segs.append({"sx0": sx0, "sz0": sz0, "sx1": sx1, "sz1": sz1, "top": top_s, "bot": bot_s})
            for k, sg in enumerate(segs):
                sx0, sz0, sx1, sz1 = sg["sx0"], sg["sz0"], sg["sx1"], sg["sz1"]
                top_s, bot_s = sg["top"], sg["bot"]
                for side_n, out_l in (((nx, 0.0, nz), (nx * wall_side, -nz * wall_side, 0.0)),
                                      ((-nx, 0.0, -nz), (-nx * wall_side, nz * wall_side, 0.0))):
                    ox_, oz_ = side_n[0] * 0.10, side_n[2] * 0.10
                    _emit_quad_oriented(sc,
                                        [(sx0 + ox_, bot_s, sz0 + oz_), (sx1 + ox_, bot_s, sz1 + oz_),
                                         (sx1 + ox_, top_s, sz1 + oz_), (sx0 + ox_, top_s, sz0 + oz_)],
                                        "GardenWallDE", out_l, uv_scale=0.45)
                _emit_quad_oriented(sc,
                                    [(sx0 - nx * 0.11, top_s, sz0 - nz * 0.11), (sx1 - nx * 0.11, top_s, sz1 - nz * 0.11),
                                     (sx1 + nx * 0.11, top_s, sz1 + nz * 0.11), (sx0 + nx * 0.11, top_s, sz0 + nz * 0.11)],
                                    "granite_de", (0.0, 0.0, 1.0), uv_scale=0.5)
                # vertical step closure between adjacent steps with different top heights
                if k + 1 < len(segs):
                    nxt = segs[k + 1]
                    if abs(nxt["top"] - top_s) > 0.03:
                        jx, jz = sx1, sz1
                        ya, yb = min(top_s, nxt["top"]), max(top_s, nxt["top"])
                        _emit_quad_oriented(sc,
                                            [(jx - nx * 0.10, ya, jz - nz * 0.10), (jx + nx * 0.10, ya, jz + nz * 0.10),
                                             (jx + nx * 0.10, yb, jz + nz * 0.10), (jx - nx * 0.10, yb, jz - nz * 0.10)],
                                            "GardenWallDE", (tx, -tz, 0.0), uv_scale=0.45)
                if k == 0:
                    _emit_quad_oriented(sc,
                                        [(sx0 - nx * 0.10, bot_s, sz0 - nz * 0.10), (sx0 + nx * 0.10, bot_s, sz0 + nz * 0.10),
                                         (sx0 + nx * 0.10, top_s, sz0 + nz * 0.10), (sx0 - nx * 0.10, top_s, sz0 - nz * 0.10)],
                                        "GardenWallDE", (-tx, tz, 0.0), uv_scale=0.45)
                if k == len(segs) - 1:
                    _emit_quad_oriented(sc,
                                        [(sx1 - nx * 0.10, bot_s, sz1 - nz * 0.10), (sx1 + nx * 0.10, bot_s, sz1 + nz * 0.10),
                                         (sx1 + nx * 0.10, top_s, sz1 + nz * 0.10), (sx1 - nx * 0.10, top_s, sz1 - nz * 0.10)],
                                        "GardenWallDE", (tx, -tz, 0.0), uv_scale=0.45)
        else:
            # Lean timber garden fence: 4-6 double-sided post quads + 2 continuous double-sided rail quads
            seg_n = max(1, int(round(ll / 1.8)))
            post_xs = [ax + (bx - ax) * k / float(seg_n) for k in range(seg_n + 1)]
            post_zs = [az + (bz - az) * k / float(seg_n) for k in range(seg_n + 1)]
            ok_pts = True
            for px, pz in zip(post_xs, post_zs):
                if sc.is_asphalt(px, pz) or sc.is_asphalt(px + nx * 0.1, pz + nz * 0.1) or sc.is_asphalt(px - nx * 0.1, pz - nz * 0.1):
                    ok_pts = False
                    break
            if ok_pts:
                for ry, rh in ((0.36, 0.11), (0.76, 0.11)):
                    g_a = sc.ground_y(ax, az)
                    g_b = sc.ground_y(bx, bz)
                    _emit_quad_oriented(sc,
                                        [(ax, g_a + ry, az), (bx, g_b + ry, bz),
                                         (bx, g_b + ry + rh, bz), (ax, g_a + ry + rh, az)],
                                        "TimberDarkDE", (nx * wall_side, -nz * wall_side, 0.0),
                                        uv_scale=0.5, double_sided=True)
                for px, pz in zip(post_xs, post_zs):
                    gy_p = sc.ground_y(px, pz)
                    _emit_quad_oriented(sc,
                                        [(px - tx * 0.05, gy_p - 0.24, pz - tz * 0.05),
                                         (px + tx * 0.05, gy_p - 0.24, pz + tz * 0.05),
                                         (px + tx * 0.05, gy_p + 1.04, pz + tz * 0.05),
                                         (px - tx * 0.05, gy_p + 1.04, pz - tz * 0.05)],
                                        "TimberDarkDE", (nx, -nz, 0.0), uv_scale=0.5, double_sided=True)
    return True


def _emit_lean_planter(sc, wx, wz, size=1.05, seed=0):
    """Lean concrete street planter with shrub foliage cards (~70 verts, 0 extra textures).
    Strictly validates all footprint corners/midpoints off GM_ASPHALT and ground range <= 0.14 m."""
    h = size * 0.5
    chk = [(0, 0), (h, 0), (-h, 0), (0, h), (0, -h), (h, h), (h, -h), (-h, h), (-h, -h),
           (h + 0.12, 0), (-h - 0.12, 0), (0, h + 0.12), (0, -h - 0.12)]
    gs = []
    for dx, dz in chk:
        qx, qz = wx + dx, wz + dz
        if sc.is_asphalt(qx, qz):
            return False
        gs.append(sc.ground_y(qx, qz))
    gr = max(gs) - min(gs)
    if gr > 0.22:
        return False
    gy = min(gs) - 0.03
    x0, x1, z0, z1 = wx - h, wx + h, wz - h, wz + h
    # Concrete tub sides (4 wall quads, buried 0.25 m) + soil top
    for (pa, pb, out_l) in (((x0, z0), (x1, z0), (0.0, -1.0, 0.0)),
                            ((x1, z1), (x0, z1), (0.0, 1.0, 0.0)),
                            ((x1, z0), (x1, z1), (1.0, 0.0, 0.0)),
                            ((x0, z1), (x0, z0), (-1.0, 0.0, 0.0))):
        _emit_quad_oriented(sc, [(pa[0], gy - 0.45, pa[1]), (pb[0], gy - 0.45, pb[1]),
                                 (pb[0], gy + 0.48, pb[1]), (pa[0], gy + 0.48, pa[1])],
                            "GardenWallDE", out_l, uv_scale=0.5)
    _emit_quad_oriented(sc, [(x0 + 0.08, gy + 0.49, z0 + 0.08), (x1 - 0.08, gy + 0.49, z0 + 0.08),
                             (x1 - 0.08, gy + 0.49, z1 - 0.08), (x0 + 0.08, gy + 0.49, z1 - 0.08)],
                        "plinth_dark_de", (0.0, 0.0, 1.0), uv_scale=0.5)
    # 3 crossed foliage cards (privacy shrub)
    rng = random.Random(int(seed))
    for ci, ang in enumerate((0.0, 1.05, 2.1)):
        ca, sa = math.cos(ang + seed * 0.37), math.sin(ang + seed * 0.37)
        cw = (wx, gy + 0.86, wz)
        u_w = (ca, 0.0, sa)
        v_w = (-sa * 0.25, 0.92, ca * 0.25)
        corners = []
        hu, hv = 0.46, 0.40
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


def _emit_lean_bench(sc, wx, wz, yaw_deg=0.0):
    """Lean 14-vert park bench (seat + backrest + 2 dark legs) - replaces 1344-vert furniture bench."""
    gy = sc.ground_y(wx, wz)
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    # seat slab 1.8 x 0.48 at +0.45, backrest 1.8 x 0.40 at +0.78 tilted back
    _add_box_rot(sc, wx, gy + 0.44, wz, 1.8, 0.07, 0.46, -a, "TimberDarkDE", uv_scale=0.5)
    bx = wx - sa * 0.21
    bz = wz - ca * 0.21
    _add_box_rot(sc, bx, gy + 0.76, bz, 1.8, 0.34, 0.06, -a, "TimberDarkDE", uv_scale=0.5)
    for lx in (-0.72, 0.72):
        px, pz = wx + lx * ca, wz + lx * sa
        _add_box_rot(sc, px, gy + 0.22, pz, 0.08, 0.62, 0.42, -a, "DarkMetalFrameDE", uv_scale=0.5)


def add_parked_car_lite(scene, wx, wz, yaw_deg, style="sedan", paint_mat="CarSilverLiteDE",
                        block_id="blk", car_idx=0):
    """Compact sculpted German passenger car (~250-310 verts, 8-seg flush wheels).
    Bottom of all tires sits at y_ground = min local terrain + 0.004 -> 0 levitation, 0 wheel sink.
    Registers car prop_anchor + collision box aligned with actual car footprint (all vertices off asphalt)."""
    style = str(style).lower()
    if style == "van":
        L, W, H, r_w, w_w = 4.85, 1.90, 1.90, 0.34, 0.20
        belt = 0.96
        stations = [
            (-2.42, 0.76, 0.32, 0.78), (-2.18, 0.90, 0.24, 0.98),
            (-0.80, 0.95, 0.22, 1.06), (0.60, 0.95, 0.22, 1.06),
            (1.25, 0.93, 0.23, 1.02), (2.05, 0.88, 0.26, 0.88), (2.40, 0.78, 0.30, 0.74),
        ]
        roof_z = 1.88
        glass_x0, glass_x1 = -2.05, 1.18
        wheel_x = (-1.52, 1.52)
    elif style == "wagon":
        L, W, H, r_w, w_w = 4.65, 1.82, 1.50, 0.32, 0.19
        belt = 0.86
        stations = [
            (-2.32, 0.72, 0.30, 0.70), (-2.10, 0.86, 0.24, 0.86),
            (-0.70, 0.90, 0.22, 0.94), (0.55, 0.90, 0.22, 0.94),
            (1.32, 0.88, 0.24, 0.88), (2.02, 0.82, 0.26, 0.78), (2.30, 0.72, 0.30, 0.66),
        ]
        roof_z = 1.48
        glass_x0, glass_x1 = -1.95, 1.20
        wheel_x = (-1.42, 1.44)
    else:
        L, W, H, r_w, w_w = 4.45, 1.78, 1.44, 0.31, 0.19
        belt = 0.84
        stations = [
            (-2.20, 0.70, 0.30, 0.70), (-2.02, 0.84, 0.24, 0.84),
            (-0.95, 0.88, 0.22, 0.92), (0.45, 0.88, 0.22, 0.92),
            (1.15, 0.86, 0.24, 0.86), (1.82, 0.80, 0.26, 0.74), (2.18, 0.70, 0.30, 0.64),
        ]
        roof_z = 1.42
        glass_x0, glass_x1 = -1.45, 1.05
        wheel_x = (-1.35, 1.36)

    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def min_ground():
        ys = [scene.ground_y(wx, wz)]
        for lx in (-1.8, 0.0, 1.8):
            for lz in (-0.85, 0.85):
                ys.append(scene.ground_y(wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
        return min(ys) + 0.004

    yg = min_ground()

    def WL(lx, y, lz):
        return scene.to_local(wx + lx * ca - lz * sa, y + yg, wz + lx * sa + lz * ca)

    def quad(pts, mat, uv=(0.0, 0.0, 0.5, 0.4), exp_c=None, up=False):
        lp = [WL(*pt) for pt in pts]
        if up:
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
        elif exp_c is not None:
            ec = WL(*exp_c)
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            qx = sum(p[0] for p in lp) * 0.25 - ec[0]
            qy = sum(p[1] for p in lp) * 0.25 - ec[1]
            qz = sum(p[2] for p in lp) * 0.25 - ec[2]
            if nx * qx + ny * qy + nz * qz < 0:
                lp = [lp[3], lp[2], lp[1], lp[0]]
        idxs = [scene.mesh.add_vert(*p) for p in lp]
        scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    rings = []
    for (sx, hw_b, yb, hw_s) in stations:
        rings.append({
            "b_r": (sx, yb + 0.02, -hw_b), "b_l": (sx, yb + 0.02, hw_b),
            "s_r": (sx, belt, -hw_s), "s_l": (sx, belt, hw_s),
            "t_r": (sx, belt + 0.055, -hw_s * 0.96), "t_l": (sx, belt + 0.055, hw_s * 0.96),
        })
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        mid_x = 0.5 * (stations[i][0] + stations[i + 1][0])
        for key_a, key_b, mat in (
            ("b_r", "s_r", paint_mat), ("s_r", "t_r", paint_mat),
            ("b_l", "t_l", paint_mat), ("t_l", "s_l", paint_mat),
            ("t_l", "t_r", paint_mat),
        ):
            ref = (mid_x, 0.45, 0.0)
            quad((r0[key_a], r1[key_a], r1[key_b], r0[key_b]), mat, exp_c=ref)
    for r_end, sx_end in ((rings[0], stations[0][0] - 0.4), (rings[-1], stations[-1][0] + 0.4)):
        for ka, kb in (("b_r", "s_r"), ("s_r", "t_r"), ("t_r", "t_l"), ("t_l", "s_l"), ("s_l", "b_r")):
            quad((r_end[ka], r_end[kb], (sx_end, r_end[kb][1] * 0.85 + 0.25, 0.0), (sx_end, r_end[ka][1] * 0.8 + 0.1, 0.0)),
                 paint_mat, exp_c=(sx_end, 0.6, 0.0))
    gl = []
    for gx, hw_c, zt in ((glass_x0, 0.66, roof_z), (glass_x0 + 0.42, 0.76, roof_z),
                         (glass_x1 - 0.55, 0.76, roof_z), (glass_x1, 0.66, roof_z - 0.06)):
        gl.append(((gx, belt + 0.02, -0.78 if abs(gx) < 1.9 else -0.70),
                   (gx, belt + 0.02, 0.78 if abs(gx) < 1.9 else 0.70),
                   (gx, zt, -hw_c), (gx, zt, hw_c)))
    for i in range(len(gl) - 1):
        a0, a1 = gl[i], gl[i + 1]
        mx_ = 0.5 * (a0[0][0] + a1[0][0])
        for side_idx in (0, 1):
            if side_idx == 0:
                pts = (a0[0], a1[0], a1[2], a0[2])
            else:
                pts = (a0[1], a0[3], a1[3], a1[1])
            quad(pts, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(mx_, belt + 0.4, (-1.0 if side_idx == 0 else 1.0)))
        quad((a0[2], a1[2], a1[3], a0[3]), "CarRoofLiteDE", up=True)
    quad((gl[0][2], gl[0][3], gl[1][3], gl[1][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x0 - 1.0, 1.1, 0.0))
    quad((gl[-1][2], gl[-1][3], gl[-2][3], gl[-2][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x1 + 1.0, 1.1, 0.0))
    quad((gl[0][2], gl[1][2], gl[1][3], gl[0][3]), "CarRoofLiteDE", up=True)
    quad((gl[-2][2], gl[-1][2], gl[-1][3], gl[-2][3]), "CarRoofLiteDE", up=True)
    # 4 octagonal wheels + rims
    for wx_l in wheel_x:
        for wz_l in (-W * 0.5 + 0.09, W * 0.5 - 0.09):
            segs = 8
            outer, inner = [], []
            for k in range(segs):
                ang = math.tau * k / segs
                cx = wx_l + math.cos(ang) * r_w
                cy = math.sin(ang) * r_w + r_w
                outer.append((cx, cy, wz_l + 0.10 * (1 if wz_l > 0 else -1)))
                inner.append((cx, cy, wz_l - 0.10 * (1 if wz_l > 0 else -1)))
            for k in range(segs):
                kn = (k + 1) % segs
                quad((outer[k], outer[kn], inner[kn], inner[k]), "CarTireDE", exp_c=(wx_l, r_w * 2, wz_l))
            for cap_pts in (outer, inner):
                lpts = [WL(*pp) for pp in cap_pts]
                idxs = [scene.mesh.add_vert(*pp) for pp in (lpts[0], lpts[2], lpts[4], lpts[6])]
                idxs2 = [scene.mesh.add_vert(*pp) for pp in (lpts[2], lpts[4], lpts[6], lpts[0])]
                scene.mesh.add_face(idxs, "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
                scene.mesh.add_face(idxs2, "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
                rl = []
                for k in range(4):
                    ang = math.tau * k / 4 + math.pi * 0.25
                    px_ = wx_l + math.cos(ang) * r_w * 0.56
                    py_ = math.sin(ang) * r_w * 0.56 + r_w
                    zc = wz_l + 0.104 * (1 if wz_l > 0 else -1)
                    rl.append((px_, py_, zc))
                quad((rl[0], rl[1], rl[2], rl[3]), "CarRimDE", exp_c=(wx_l, r_w * 2, wz_l))

    # Telemetry: prop anchor (wheel bottom = min terrain + 0.004) + collision box aligned with car footprint
    scene.prop_anchors.append({
        "kind": f"car_{style}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(yg, 3),
        "anchor_y": round(yg, 3),
        "bottom_y": round(yg, 3),
        "embed_m": 0.0,
        "overridden_base": False,
    })
    # Collision box: verify its 3x3 interior grid is strictly off asphalt before registering
    yaw_col = float(yaw_deg)  # standard world CCW angle: verify uses (cos,sin) along length
    cr, sr = math.cos(math.radians(yaw_col)), math.sin(math.radians(yaw_col))
    box_ok = True
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            qx = wx + su * (L * 0.96) * cr - sv * (W * 0.92) * sr
            qz = wz + su * (L * 0.96) * sr + sv * (W * 0.92) * cr
            if scene.is_asphalt(qx, qz):
                box_ok = False
                break
        if not box_ok:
            break
    if box_ok:
        scene.register_collision_box(
            f"{scene.name}_car_{block_id}_{car_idx:02d}", "vehicle",
            wx, wz, round(L * 0.96, 2), round(W * 0.92, 2), yaw_col, yg, H,
        )
    return yg


def _point_seg_dist(px, pz, x0, z0, x1, z1):
    dx, dz = x1 - x0, z1 - z0
    L2 = dx * dx + dz * dz
    if L2 < 1e-9:
        return math.hypot(px - x0, pz - z0)
    t = max(0.0, min(1.0, ((px - x0) * dx + (pz - z0) * dz) / L2))
    return math.hypot(px - (x0 + dx * t), pz - (z0 + dz * t))


def _road_dist(px, pz, road_pts):
    md2 = 1e12
    for rx, rz in road_pts:
        dx, dz = px - rx, pz - rz
        d2 = dx * dx + dz * dz
        if d2 < md2:
            md2 = d2
    return math.sqrt(md2)


def _curb_points(sc):
    pts = []
    for cp in getattr(sc, "curb_profiles", []) or []:
        raw = cp.get("pts_xz")
        if raw is None:
            continue
        try:
            for p in raw:
                pts.append((float(p[0]), float(p[1])))
        except Exception:
            pass
    return pts


def _road_sampler(gt, bounds, step=11.0, max_roads=90):
    x0, x1, z0, z1 = bounds
    prio = {"primary": 0, "secondary": 1, "tertiary": 2, "living_street": 3,
            "residential": 4, "unclassified": 5, "service": 6}
    roads = []
    for re_item in gt["fsb"].get("road_edges", []):
        rcls = str(re_item.get("road_class") or "")
        if rcls not in prio:
            continue
        pts = re_item.get("pts") or []
        if len(pts) < 2:
            continue
        if not any(x0 - 18.0 <= p[0] <= x1 + 18.0 and z0 - 18.0 <= p[2] <= z1 + 18.0 for p in pts):
            continue
        roads.append((prio[rcls], -float(re_item.get("length_m") or 0.0),
                      int(re_item.get("edge_id") or 0), re_item))
    roads.sort()
    out = []
    for _, _, eid, re_item in roads[:max_roads]:
        w = float(re_item.get("width_m") or 5.5)
        pts = re_item.get("pts") or []
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][2])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][2])
            L = math.hypot(bx - ax, bz - az)
            if L < 3.0:
                continue
            tx, tz = (bx - ax) / L, (bz - az) / L
            nx, nz = -tz, tx
            yaw_deg = math.degrees(math.atan2(tz, tx))
            ns = max(1, int(L // step))
            for k in range(ns):
                t = (k + 0.5) / float(ns)
                sx, sz = ax + (bx - ax) * t, az + (bz - az) * t
                if not (x0 + 4.0 < sx < x1 - 4.0 and z0 + 4.0 < sz < z1 - 4.0):
                    continue
                out.append((sx, sz, nx, nz, w, yaw_deg))
    return out


def _car_spot_valid(sc, wx, wz, yaw_d, bounds, built_polys, placed_cars, placed_hedges, curb_pts, style="sedan", rack_pts=None):
    x0, x1, z0, z1 = bounds
    if not (x0 + 3.0 < wx < x1 - 3.0 and z0 + 3.0 < wz < z1 - 3.0):
        return False
    if rack_pts:
        for rx_, rz_ in rack_pts:
            if math.hypot(wx - rx_, wz - rz_) < 4.4:
                return False
    a = math.radians(yaw_d)
    ca, sa = math.cos(a), math.sin(a)
    L_half = 2.72 if style == "van" else 2.55
    W_half = 1.02 if style == "van" else 0.94
    # 0.12 m shoulder ring off-asphalt check
    for fx in (-1.08, 0.0, 1.08):
        for fz in (-1.10, 0.0, 1.10):
            qx = wx + fx * L_half * ca - fz * W_half * sa
            qz = wz + fx * L_half * sa + fz * W_half * ca
            if sc.is_asphalt(qx, qz):
                return False
    gys = []
    for fx in (-1.0, -0.5, 0.0, 0.5, 1.0):
        for fz in (-1.0, 0.0, 1.0):
            qx = wx + fx * L_half * ca - fz * W_half * sa
            qz = wz + fx * L_half * sa + fz * W_half * ca
            if sc.is_asphalt(qx, qz):
                return False
            gys.append(sc.ground_y(qx, qz))
    if (max(gys) - min(gys)) > 0.024:
        return False
    if _in_any_poly(wx, wz, built_polys, margin=1.15):
        return False
    for fx in (-1.0, 1.0):
        for fz in (-1.0, 1.0):
            qx = wx + fx * L_half * ca - fz * W_half * sa
            qz = wz + fx * L_half * sa + fz * W_half * ca
            if _in_any_poly(qx, qz, built_polys, margin=0.95):
                return False
    for cx_, cz_ in placed_cars:
        if math.hypot(wx - cx_, wz - cz_) < 6.2:
            return False
    for (hx0, hz0, hx1, hz1) in placed_hedges:
        if _point_seg_dist(wx, wz, hx0, hz0, hx1, hz1) < 2.1:
            return False
    if curb_pts:
        for cpx, cpz in curb_pts:
            if math.hypot(wx - cpx, wz - cpz) < 3.2:
                return False
    return True


def _place_cars_for_block(sc, bounds, key, built_polys, placed_cars, placed_hedges, curb_pts, max_cars=6, seed=1, rack_pts=None):
    """Place pre-verified + auto-scanned curbside parked cars strictly off GM_ASPHALT on flat ground."""
    x0, x1, z0, z1 = bounds
    cands = CAR_SPOTS.get(key) or []
    placed = 0
    for ci, (wx, wz, yaw_d) in enumerate(cands):
        if placed >= max_cars:
            break
        if len(sc.mesh.verts) > TOTAL_VERT_CAP - 300:
            break
        if not (x0 + 3.0 < wx < x1 - 3.0 and z0 + 3.0 < wz < z1 - 3.0):
            continue
        style = CAR_STYLES[(ci + len(key)) % len(CAR_STYLES)]
        paint = CAR_MATS[(ci * 2 + len(key)) % len(CAR_MATS)]
        if not _car_spot_valid(sc, wx, wz, yaw_d, bounds, built_polys, placed_cars, placed_hedges, curb_pts, style=style, rack_pts=rack_pts):
            # try sedan dims if a van failed tight spot
            if style == "van":
                style = "sedan"
                if not _car_spot_valid(sc, wx, wz, yaw_d, bounds, built_polys, placed_cars, placed_hedges, curb_pts, style=style, rack_pts=rack_pts):
                    continue
            else:
                continue
        try:
            add_parked_car_lite(sc, wx, wz, yaw_d, style=style, paint_mat=paint, block_id=key, car_idx=placed + 1)
            placed += 1
            placed_cars.append((wx, wz))
        except Exception as exc:
            print(f"[KS-089][warn] car {key} #{placed}: {exc}", flush=True)
    # Auto-scan roadside shoulders for additional grounded curbside cars along corridors
    if placed < max_cars:
        samples = _road_sampler(_ROAD_SAMPLER_GT, bounds, step=9.0 if placed < 2 else 12.5)
        for (sx, sz, nx, nz, w, yaw_deg) in samples:
            if placed >= max_cars or len(sc.mesh.verts) > TOTAL_VERT_CAP - 300:
                break
            for side in (1, -1):
                for off in (w * 0.5 + 1.55, w * 0.5 + 2.25, w * 0.5 + 2.95, w * 0.5 + 1.15, w * 0.5 + 3.7):
                    wx = sx + nx * side * off
                    wz = sz + nz * side * off
                    if not (x0 + 3.0 < wx < x1 - 3.0 and z0 + 3.0 < wz < z1 - 3.0):
                        continue
                    if sc.is_asphalt(wx, wz):
                        continue
                    if _in_any_poly(wx, wz, built_polys, margin=1.15):
                        continue
                    style = CAR_STYLES[(placed + len(key) + 2) % len(CAR_STYLES)]
                    if not _car_spot_valid(sc, wx, wz, yaw_deg, bounds, built_polys, placed_cars,
                                           placed_hedges, curb_pts, style=style, rack_pts=rack_pts):
                        continue
                    paint = CAR_MATS[(placed * 2 + len(key)) % len(CAR_MATS)]
                    try:
                        add_parked_car_lite(sc, wx, wz, round(yaw_deg, 1), style=style, paint_mat=paint,
                                            block_id=key, car_idx=placed + 1)
                        placed += 1
                        placed_cars.append((wx, wz))
                        break
                    except Exception:
                        pass
                if placed >= max_cars:
                    break
    return placed


def _place_hedges_for_block(sc, bounds, key, built_polys, placed_hedges, placed_trees=None, seed=1, target=14):
    """Place curated + auto-scanned front-yard privet hedge runs paired with stepped retaining walls / fences."""
    x0, x1, z0, z1 = bounds
    cands = list(HEDGE_SPOTS.get(key) or [])
    steep_keys = ("M4", "M5", "S4")
    placed = 0
    placed_trees = placed_trees or []

    def try_emit(mx, mz, yaw_d, run_len, kind, hi, reserve=2200):
        nonlocal placed
        if placed >= target or len(sc.mesh.verts) > TOTAL_VERT_CAP - reserve:
            return False
        a = math.radians(yaw_d)
        tx, tz = math.cos(a), math.sin(a)
        nx, nz = -tz, tx
        pts = [(mx - tx * run_len * 0.5 + tx * run_len * i / 4.0,
                mz - tz * run_len * 0.5 + tz * run_len * i / 4.0) for i in range(5)]
        ok = True
        gs = []
        for qx, qz in pts:
            if not (x0 + 2.8 < qx < x1 - 2.8 and z0 + 2.8 < qz < z1 - 2.8):
                ok = False
                break
            if any(sc.is_asphalt(qx + nx * lat, qz + nz * lat) for lat in (-0.62, 0.0, 0.62)):
                ok = False
                break
            if _in_any_poly(qx, qz, built_polys, margin=0.85):
                ok = False
                break
            gs.append(sc.ground_y(qx, qz))
        if not ok:
            return False
        gr = max(gs) - min(gs)
        if gr > (0.72 if key in steep_keys else 0.50):
            return False
        for (hx0, hz0, hx1, hz1) in placed_hedges:
            hcx, hcz = 0.5 * (hx0 + hx1), 0.5 * (hz0 + hz1)
            if math.hypot(mx - hcx, mz - hcz) < 8.0:
                return False
        use_kind = "wall" if (key in steep_keys or gr > 0.13) else kind
        side = 1
        if sc.is_asphalt(mx + nx * 0.90, mz + nz * 0.90) or sc.is_asphalt(mx + nx * 0.66, mz + nz * 0.66):
            side = -1
        elif sc.is_asphalt(mx - nx * 0.66, mz - nz * 0.66) and sc.is_asphalt(mx + nx * 0.66, mz + nz * 0.66):
            return False
        try:
            if _emit_lean_hedge(sc, pts, sx=hi, seed=seed * 131 + hi, height=1.00 + 0.05 * (hi % 3),
                                width=0.72 + 0.04 * (hi % 2), wall_kind=use_kind, wall_side=side):
                placed_hedges.append((pts[0][0], pts[0][1], pts[-1][0], pts[-1][1]))
                placed += 1
                return True
        except Exception as exc:
            print(f"[KS-089][warn] hedge {key} #{hi}: {exc}", flush=True)
        return False

    for hi, (mx, mz, yaw_d, run_len, kind) in enumerate(cands):
        if placed >= target:
            break
        try_emit(mx, mz, yaw_d, run_len, kind, hi)

    # Extra auto-scanned runs in remaining clear front-yards to reach 140+ hedge runs across sector
    if placed < target and len(sc.mesh.verts) < TOTAL_VERT_CAP - 2200:
        scan_cands = []
        for ix in range(18):
            for iz in range(18):
                mx = x0 + 7.0 + (x1 - x0 - 14.0) * (ix + 0.5) / 18.0
                mz = z0 + 7.0 + (z1 - z0 - 14.0) * (iz + 0.5) / 18.0
                if sc.is_asphalt(mx, mz) or _in_any_poly(mx, mz, built_polys, margin=1.5):
                    continue
                for ang in (0.0, 45.0, 90.0, 135.0):
                    hval = (mx * 17.3 + mz * 9.7 + ang * 0.37 + seed * 23.1) % 97.0
                    scan_cands.append((hval, mx, mz, ang))
        scan_cands.sort(key=lambda t: t[0])
        for hi, (_, mx, mz, ang) in enumerate(scan_cands):
            if placed >= target or len(sc.mesh.verts) > TOTAL_VERT_CAP - 2200:
                break
            kind = "wall" if (key in steep_keys or (hi + seed) % 2 == 0) else "fence"
            try_emit(mx, mz, ang, 4.6, kind, 500 + hi)
    return placed


def _emit_bike_rack(sc, wx, wz, yaw_deg, hoops=3, mat="DarkMetalFrameDE"):
    """Grounded steel Anlehnbuegel bike rack (hoops inverted-U hoops, 0 extra textures).
    Validates all corners/midpoints off GM_ASPHALT and flat-ish ground; legs buried below lowest ground."""
    hx_tot = 0.72 * (hoops - 1) * 0.5
    a = math.radians(yaw_deg)
    ux, uz = math.cos(a), math.sin(a)   # rack row direction (tangent)
    nx, nz = -uz, ux                     # hoop span direction (normal)
    chk = []
    for u in (-hx_tot - 0.35, 0.0, hx_tot + 0.35):
        for v in (-0.42, 0.0, 0.42):
            chk.append((wx + ux * u + nx * v, wz + uz * u + nz * v))
    gs = []
    for qx, qz in chk:
        if sc.is_asphalt(qx, qz):
            return False
        gs.append(sc.ground_y(qx, qz))
    g_lo, g_hi = min(gs), max(gs)
    if (g_hi - g_lo) > 0.16:
        return False
    y_bot = g_lo - 0.16
    y_top = g_hi + 0.80
    # yaw_rad for _add_box_rot: local +X maps to (cos y, -sin y) -> to align +X with (dx,dz): atan2(-dz, dx)
    yaw_along_n = math.atan2(-nz, nx)
    yaw_along_u = math.atan2(-uz, ux)
    # Longitudinal base rail
    _add_box_rot(sc, wx, g_hi + 0.045, wz, (hoops - 1) * 0.72 + 0.14, 0.06, 0.06, yaw_along_u, mat, uv_scale=0.5)
    for i in range(hoops):
        off = (i - (hoops - 1) * 0.5) * 0.72
        cx = wx + ux * off
        cz = wz + uz * off
        # two vertical legs
        for sgn in (-1.0, 1.0):
            lx = cx + nx * sgn * 0.30
            lz = cz + nz * sgn * 0.30
            _add_box_rot(sc, lx, (y_bot + y_top) * 0.5, lz, 0.055, y_top - y_bot, 0.055, yaw_along_u, mat, uv_scale=0.5)
        # top bar across normal
        _add_box_rot(sc, cx, y_top, cz, 0.66, 0.055, 0.055, yaw_along_n, mat, uv_scale=0.5)
    return True


def _emit_container_stack(sc, wx, wz, yaw_deg, container_mat="ContainerBlueDE", seed=0):
    """Lean 20-ft ISO shipping container (6.0 x 2.45 x 2.58 m) + optional upper 2nd container offset (~70 verts).
    Grounded below lowest corner; all 9 ground sample points verified strictly off GM_ASPHALT."""
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    hl, hw = 3.02, 1.24
    pts_c = []
    for lx in (-hl, 0.0, hl):
        for lz in (-hw, 0.0, hw):
            pts_c.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    gs = []
    for qx, qz in pts_c:
        if sc.is_asphalt(qx, qz) or _in_any_poly(qx, qz, _BL_POLYS_S1_CACHE, margin=1.2):
            return False
        gs.append(sc.ground_y(qx, qz))
    g_lo, g_hi = min(gs), max(gs)
    if (g_hi - g_lo) > 0.22:
        return False
    h_c = 2.58
    # yaw_rad for _add_box_rot: local +X = (cos y, -sin y); to align +X with (ca, sa) use atan2(-sa, ca)
    yaw_rad = math.atan2(-sa, ca)
    y_bot = g_lo - 0.18
    y1 = g_hi + h_c
    _add_box_rot(sc, wx, (y_bot + y1) * 0.5, wz, 6.0, y1 - y_bot, 2.45, yaw_rad, container_mat, uv_scale=0.35)
    # corrugated edge ribs (dark frame strips at top/bottom corners)
    _add_box_rot(sc, wx, y1 + 0.04, wz, 6.06, 0.09, 2.51, yaw_rad, "DarkMetalFrameDE", uv_scale=0.5)
    # Optional stacked second container slightly offset (seed parity)
    if seed % 2 == 0:
        ox = ca * 0.15 - sa * 0.18
        oz = sa * 0.15 + ca * 0.18
        mat2 = "ContainerRustDE" if container_mat == "ContainerBlueDE" else "ContainerBlueDE"
        _add_box_rot(sc, wx + ox, y1 + 0.06 + h_c * 0.5, wz + oz, 6.0, h_c, 2.45, yaw_rad, mat2, uv_scale=0.35)
        _add_box_rot(sc, wx + ox, y1 + 0.06 + h_c + 0.04, wz + oz, 6.06, 0.09, 2.51, yaw_rad, "DarkMetalFrameDE", uv_scale=0.5)
    return True


def _emit_pallet_stack(sc, wx, wz, yaw_deg, seed=0):
    """Lean pallet stack (timber pallets + wrapped goods box, ~22 verts, grounded, off-asphalt)."""
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts_c = [(wx + lx * ca - lz * sa, wz + lx * sa + lz * ca) for lx in (-0.85, 0, 0.85) for lz in (-0.65, 0, 0.65)]
    gs = []
    for qx, qz in pts_c:
        if sc.is_asphalt(qx, qz) or _in_any_poly(qx, qz, _BL_POLYS_S1_CACHE, margin=0.9):
            return False
        gs.append(sc.ground_y(qx, qz))
    g_lo, g_hi = min(gs), max(gs)
    if (g_hi - g_lo) > 0.18:
        return False
    yaw_rad = math.atan2(-sa, ca)
    y0 = g_lo - 0.10
    _add_box_rot(sc, wx, y0 + 0.14, wz, 1.20, 0.20, 1.00, yaw_rad, "TimberDarkDE", uv_scale=0.5)
    _add_box_rot(sc, wx, y0 + 0.62 + 0.10, wz, 1.12, 0.78, 0.94, yaw_rad, "HallCladdingDE" if seed % 2 == 0 else "ContainerBlueDE", uv_scale=0.45)
    return True


def _emit_crate_stack(sc, wx, wz, yaw_deg=0.0, seed=0):
    """Cycle 14: strapped timber/tarp crate stack (2 crates, ~28 verts): lower timber pallet base +
    lower crate + offset upper crate + dark strap band. Verified off GM_ASPHALT, flat <= 0.16 m."""
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts_c = [(wx + lx * ca - lz * sa, wz + lx * sa + lz * ca) for lx in (-0.76, 0.0, 0.76) for lz in (-0.72, 0.0, 0.72)]
    gs = []
    for qx, qz in pts_c:
        if sc.is_asphalt(qx, qz) or _in_any_poly(qx, qz, _BL_POLYS_S1_CACHE, margin=0.9):
            return False
        gs.append(sc.ground_y(qx, qz))
    g_lo, g_hi = min(gs), max(gs)
    if (g_hi - g_lo) > 0.16:
        return False
    yaw_rad = math.atan2(-sa, ca)
    y0 = g_lo - 0.08
    # timber skid base
    _add_box_rot(sc, wx, y0 + 0.06, wz, 1.34, 0.12, 1.26, yaw_rad, "TimberDarkDE", uv_scale=0.5)
    # lower crate (timber)
    _add_box_rot(sc, wx, y0 + 0.12 + 0.36, wz, 1.24, 0.72, 1.16, yaw_rad, "TimberDarkDE", uv_scale=0.45)
    # strap band
    _add_box_rot(sc, wx, y0 + 0.48, wz, 1.28, 0.09, 1.20, yaw_rad, "DarkMetalFrameDE", uv_scale=0.5)
    # upper crate (blue tarp) slightly offset
    ox = ca * 0.12 - sa * 0.10
    oz = sa * 0.12 + ca * 0.10
    up_mat = "ContainerBlueDE" if seed % 2 == 0 else "HallCladdingDE"
    _add_box_rot(sc, wx + ox, y0 + 0.12 + 0.72 + 0.30, wz + oz, 1.02, 0.60, 0.98, yaw_rad, up_mat, uv_scale=0.45)
    return True


def _emit_drum_cluster(sc, wx, wz, yaw_deg=0.0, seed=0, mat="ContainerBlueDE", r=0.29, h=0.88):
    """Cycle 11: lean steel storage-drum cluster (3 drums x 13 verts = 39 verts). Every drum centre and
    4 cardinal rim points verified off GM_ASPHALT + inside a 0.16 m ground range; bottoms buried -0.08 m."""
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    offs = ((0.0, 0.0), (2.05 * r, 0.45 * r), (0.75 * r, 1.95 * r))
    pts = []
    for ox, oz in offs:
        cx = wx + ox * ca - oz * sa
        cz = wz + ox * sa + oz * ca
        pts.append((cx, cz))
    gs = []
    for cx, cz in pts:
        for dx, dz in ((0.0, 0.0), (r, 0.0), (-r, 0.0), (0.0, r), (0.0, -r)):
            if sc.is_asphalt(cx + dx, cz + dz):
                return False
        gs.append(sc.ground_y(cx, cz))
    if max(gs) - min(gs) > 0.16:
        return False
    mats = (mat, "ContainerRustDE" if mat == "ContainerBlueDE" else "ContainerBlueDE", mat)
    for i, (cx, cz) in enumerate(pts):
        gy = gs[i]
        lx, ly, lz = sc.to_local(cx, gy, cz)
        sc.mesh.add_cylinder_world(lx, ly, lz - 0.08, lz + h, r, mats[(i + seed) % 3], segs=6, cap_top=True)
    return True


def _emit_yard_fence(sc, pts_xz, post_step=2.6, height=1.75, panel_mat="YardPanelDE", post_mat="DarkMetalFrameDE"):
    """Cycle 11: lean slope-following industrial yard screen fence (~80-95 verts per 16-26 m run):
    per-station double-sided steel posts + double-sided galvanised infill panels, each station grounded
    (post buried -0.25 m, panel bottom -0.15 m) with every station verified strictly off GM_ASPHALT."""
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    if len(pts) < 2:
        return False
    stations = []
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.5:
            continue
        n = max(1, int(round(L / post_step)))
        for k in range(n + (1 if (x0, z0) == pts[-2] and (x1, z1) == pts[-1] else 0)):
            t = k / float(n)
            stations.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    if len(stations) < 2:
        return False
    gys = []
    for (sx, sz) in stations:
        if sc.is_asphalt(sx, sz) or sc.is_asphalt(sx + 0.18, sz) or sc.is_asphalt(sx - 0.18, sz) or sc.is_asphalt(sx, sz + 0.18) or sc.is_asphalt(sx, sz - 0.18):
            return False
        gys.append(sc.ground_y(sx, sz))
    for i in range(len(stations) - 1):
        x0, z0 = stations[i]
        x1, z1 = stations[i + 1]
        g0, g1 = gys[i], gys[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz) or 1.0
        tx, tz = dx / L, dz / L
        nx, nz = -tz, tx
        out_l = (nx, -nz, 0.0)
        # infill panel (double-sided galvanised sheet, sloped to follow ground)
        _emit_quad_oriented(sc, [(x0, g0 - 0.15, z0), (x1, g1 - 0.15, z1),
                                 (x1, g1 + height - 0.10, z1), (x0, g0 + height - 0.10, z0)],
                            panel_mat, out_l, uv_scale=0.45, double_sided=True)
        # top rail
        _emit_quad_oriented(sc, [(x0, g0 + height - 0.10, z0), (x1, g1 + height - 0.10, z1),
                                 (x1, g1 + height, z1), (x0, g0 + height, z0)],
                            post_mat, out_l, uv_scale=0.5, double_sided=True)
    # posts at every station (dark steel, 0.10 m wide, buried -0.25 m)
    for (sx, sz), gy in zip(stations, gys):
        _emit_quad_oriented(sc, [(sx - 0.05, gy - 0.25, sz - 0.05), (sx + 0.05, gy - 0.25, sz + 0.05),
                                 (sx + 0.05, gy + height + 0.08, sz + 0.05), (sx - 0.05, gy + height + 0.08, sz - 0.05)],
                            post_mat, (1.0, 0.0, 0.0), uv_scale=0.5, double_sided=True)
    return True


def _try_stop_bike_rack(sc, bounds, built_polys, sx, sz, hoops=2, radius_max=15.0):
    """Cycle 7: place a compact 2-hoop rack near a secondary KVG stop (searches ring offsets)."""
    x0, x1, z0, z1 = bounds
    if len(sc.mesh.verts) > TOTAL_VERT_CAP - 140:
        return False
    for rad in (3.4, 5.0, 6.8, 8.8, 11.0, 13.5, radius_max):
        for k in range(12):
            ang = k * math.pi / 6.0 + 0.3
            wx, wz = sx + rad * math.cos(ang), sz + rad * math.sin(ang)
            if not (x0 + 4.0 < wx < x1 - 4.0 and z0 + 4.0 < wz < z1 - 4.0):
                continue
            if sc.is_asphalt(wx, wz) or _in_any_poly(wx, wz, built_polys, margin=1.6):
                continue
            for yaw_try in (0.0, 90.0, 45.0, 135.0):
                if _emit_bike_rack(sc, wx, wz, yaw_try, hoops=hoops):
                    return True
    return False


def _place_bike_racks_for_block(sc, bounds, key, built_polys, placed_racks, placed_hedges, max_racks=2, seed=1):
    """Place grounded steel bike racks along main corridors / stops / shops (3-hoop, falling back to compact 2-hoop)."""
    x0, x1, z0, z1 = bounds
    placed = placed_racks
    if max_racks <= 0 or _ROAD_SAMPLER_GT is None:
        return 0
    samples = _road_sampler(_ROAD_SAMPLER_GT, bounds, step=14.0, max_roads=60)
    for (sx, sz, nx, nz, w, yaw_deg) in samples:
        if len(placed) >= max_racks or len(sc.mesh.verts) > TOTAL_VERT_CAP - 170:
            break
        for side in (1, -1):
            for off in (w * 0.5 + 2.3, w * 0.5 + 3.1, w * 0.5 + 1.9):
                wx = sx + nx * side * off
                wz = sz + nz * side * off
                if not (x0 + 4.5 < wx < x1 - 4.5 and z0 + 4.5 < wz < z1 - 4.5):
                    continue
                if sc.is_asphalt(wx, wz) or _in_any_poly(wx, wz, built_polys, margin=1.4):
                    continue
                if any(math.hypot(wx - cx_, wz - cz_) < 3.4 for cx_, cz_ in placed_racks):
                    continue
                if any(_point_seg_dist(wx, wz, hx0, hz0, hx1, hz1) < 1.8 for (hx0, hz0, hx1, hz1) in placed_hedges):
                    continue
                if any(math.hypot(wx - px_, wz - pz_) < 14.0 for px_, pz_ in placed):
                    continue
                hoops_list = (3, 2) if len(sc.mesh.verts) <= TOTAL_VERT_CAP - 290 else (2,)
                for hoops_n in hoops_list:
                    for yaw_try in (yaw_deg, yaw_deg + 90.0):
                        if _emit_bike_rack(sc, wx, wz, yaw_try, hoops=hoops_n):
                            placed_racks.append((wx, wz))
                            break
                    if len(placed_racks) and placed_racks[-1] == (wx, wz):
                        break
                if len(placed_racks) >= max_racks:
                    break
            if len(placed_racks) >= max_racks:
                break
    return len(placed_racks)


# ---------------------------------------------------------------------------
# Trees, benches, stops, parking bays
# ---------------------------------------------------------------------------
def _add_osm_benches(sc, bounds, polys, used_pts, benches, max_n=1):
    x0, x1, z0, z1 = bounds
    n = 0
    for bn in benches:
        if n >= max_n:
            break
        wx, wz = bn.get("wx"), bn.get("wz")
        if wx is None or wz is None:
            continue
        if not (x0 + 6.0 < wx < x1 - 6.0 and z0 + 6.0 < wz < z1 - 6.0):
            continue
        if any(math.hypot(wx - ux_, wz - uz_) < 8.0 for ux_, uz_ in used_pts):
            continue
        p = _safe_spot(sc, wx, wz, bounds, radius_check=1.1, polys=polys, bld_margin=1.5)
        if p is not None:
            try:
                _emit_lean_bench(sc, p[0], p[1], yaw_deg=float((n * 47 + 15) % 360))
                used_pts.append((wx, wz))
                _ = p
                n += 1
            except Exception:
                pass
    return n


def _scan_trees(sc, bounds, polys, placed_trees, target=24, seed=1, min_sep=7.0):
    """Place native tree_*_lod1 instances per block (mixed linden/oak/birch/conifer)."""
    x0, x1, z0, z1 = bounds
    species_pool = ["linden", "oak", "linden", "birch", "linden", "oak", "conifer", "linden", "birch", "oak"]
    cands = []
    for nx, nz, pad_g in ((24, 24, 18.0), (16, 16, 25.0), (28, 28, 12.0)):
        for ix in range(nx):
            for iz in range(nz):
                x = x0 + pad_g + (x1 - x0 - 2 * pad_g) * (ix + 0.5) / nx
                z = z0 + pad_g + (z1 - z0 - 2 * pad_g) * (iz + 0.5) / nz
                if pad_g > 20.0:
                    x += 6.7 * math.sin(ix * 2.1 + iz * 1.3 + seed)
                    z += 6.7 * math.cos(ix * 1.7 - iz * 1.9 + seed)
                if sc.is_asphalt(x, z):
                    continue
                if polys and _in_any_poly(x, z, polys, margin=2.2):
                    continue
                g0 = sc.ground_y(x, z)
                if abs(sc.ground_y(x + 1.8, z) - g0) > 0.22 or abs(sc.ground_y(x, z + 1.8) - g0) > 0.22:
                    continue
                cands.append((x, z))
    cands.sort(key=lambda p: ((p[0] * 13.7 + p[1] * 7.3 + seed * 31.1) % 97.0))
    added = 0
    for i, (x, z) in enumerate(cands):
        if added >= target:
            break
        sp = species_pool[(i + seed) % len(species_pool)]
        scl = 0.84 + 0.035 * ((i + seed) % 5)
        if _safe_tree(sc, x, z, bounds, placed_trees, polys, species=sp, scale=round(scl, 2),
                      yaw=float((i * 67 + seed * 19) % 360), min_sep=min_sep):
            added += 1
    return added


def _add_nvv_stops_for_block(sc, bounds, gt, built_polys, max_stops=1):
    """Place NVV stop pylons at FSB transit stop coordinates inside this block."""
    x0, x1, z0, z1 = bounds
    placed = 0
    places = gt["fsb"].get("stops", {}).get("places", [])
    for pl in places:
        if placed >= max_stops or len(sc.mesh.verts) > TOTAL_VERT_CAP - 50:
            break
        px, pz = float(pl.get("x", 0.0)), float(pl.get("z", 0.0))
        if not (x0 + 4.0 < px < x1 - 4.0 and z0 + 4.0 < pz < z1 - 4.0):
            continue
        res = _safe_prop(sc, furniture_de.add_nvv_stop_pylon, px, pz, bounds, radius_check=0.95,
                         polys=built_polys, ground_r=0.4, yaw=1.5 if "strasse" in str(pl.get("name", "")).lower() else 0.4)
        if res is not None:
            placed += 1
    return placed


def _add_parking_bay_clear(sc, corners, bays=5, surface="concrete_block_de", angle_deg=90, depth=4.8):
    """Add parking bay surface/stripes strictly on non-asphalt, building-free clear apron."""
    if len(sc.mesh.verts) > TOTAL_VERT_CAP - 40:
        return False
    cx = sum(p[0] for p in corners) * 0.25
    cz = sum(p[1] for p in corners) * 0.25
    for cb in sc.collision_boxes:
        if cb.get("kind") == "building":
            a = cb.get("aabb")
            if a and a[0] - 0.6 <= cx <= a[1] + 0.6 and a[2] - 0.6 <= cz <= a[3] + 0.6:
                return False
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        for k in range(5):
            t = k / 4.0
            px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if sc.is_asphalt(px, pz):
                return False
    for ix in (-0.25, 0.0, 0.25):
        for iz in (-0.25, 0.0, 0.25):
            px = cx + ix * (max(p[0] for p in corners) - min(p[0] for p in corners))
            pz = cz + iz * (max(p[1] for p in corners) - min(p[1] for p in corners))
            if sc.is_asphalt(px, pz):
                return False
    try:
        sc.add_parking_bay(corners, bays=bays, angle_deg=angle_deg, surface=surface,
                           with_cars=False, depth=depth)
        return True
    except Exception:
        return False


def _place_stop_shelter(sc, pos_xz, yaw_deg, bays, text_key, bounds, built_polys, label=""):
    """Place a properly-oriented (degrees!) mapkit bus shelter open toward the street + KVG stop sign."""
    wx, wz = pos_xz
    need_r = 2.9 * bays + 0.9
    sp = None
    if _spot_clear(sc, wx, wz, bounds, pad_off=1.4, radius_check=need_r, polys=built_polys, bld_margin=1.6):
        sp = (wx, wz)
    if sp is None:
        sp = _safe_spot(sc, wx, wz, bounds, pad_off=1.4, radius_check=need_r, polys=built_polys, bld_margin=1.6)
    if sp is None:
        return False
    try:
        info = sc.add_bus_shelter(sp, yaw=float(yaw_deg), bays=int(bays), style="de_glass_dark")
        _emit_shelter_stop_sign(sc, sp, yaw_deg, bays, info["min_ground_y"], text_key)
        _ = label
        return True
    except Exception as exc:
        print(f"[KS-089][warn] shelter {label}: {exc}", flush=True)
        return False


# ---------------------------------------------------------------------------
# Per-block hero & streetscape dispositions (12 blocks N1..S4)
# ---------------------------------------------------------------------------
def _details_block(sc, blk, bounds, built_polys, placed_trees, gt, used_bt):
    key = blk["key"]
    seed_map = {"N1": 101, "N2": 202, "N3": 303, "M1": 404, "M2": 505, "M3": 606,
                "M4": 707, "M5": 808, "S1": 909, "S2": 1010, "S3": 1111, "S4": 1212}
    seed = seed_map[key]
    x0, x1, z0, z1 = bounds
    stats = {"cars": 0, "hedges": 0, "trees": 0, "sidewalks": 0, "curbs": 0, "bike_racks": 0}
    placed_hedges = []

    # ---- A) Essential streetscape FIRST (trees, hedges+walls, sidewalks/curbs, parked cars, bike racks)
    # so the vertex budget always prioritizes street-life over decorative lamps & signs. ----
    tree_targets = {"N1": 22, "N2": 24, "N3": 24, "M1": 25, "M2": 24, "M3": 24,
                    "M4": 24, "M5": 26, "S1": 24, "S2": 26, "S3": 26, "S4": 24}
    t_target = tree_targets.get(key, 24)
    if key == "N3":
        for tx, tz in ((10044.0, -4770.0), (10052.0, -4768.0), (10038.0, -4766.0)):
            _safe_tree(sc, tx, tz, bounds, placed_trees, built_polys, species="linden", scale=0.90,
                       yaw=(tx * 7) % 360, min_sep=7.0)
    row_t = _place_street_row_trees(sc, bounds, key, gt, built_polys, placed_trees, max_n=8, seed=seed, min_sep=7.2)
    stats["trees"] = row_t + _scan_trees(sc, bounds, built_polys, placed_trees, target=t_target, seed=seed, min_sep=7.0)
    if key not in ("N3",):
        stats["sidewalks"] = _add_sidewalks_for_block(sc, bounds, gt, built_polys, max_runs=3, seed=seed)
        stats["curbs"] = _scan_curbs(sc, bounds, built_polys, count=2, seed=seed)
    else:
        stats["sidewalks"] = _add_sidewalks_for_block(sc, bounds, gt, built_polys, max_runs=2, seed=seed)
        stats["curbs"] = 0
    curb_pts = _curb_points(sc)
    hedge_target = 4 if key == "N3" else 15
    stats["hedges"] = _place_hedges_for_block(sc, bounds, key, built_polys, placed_hedges, placed_trees, seed=seed, target=hedge_target)
    placed_cars_by_blk = []
    placed_racks_by_blk = []
    stats["bike_racks"] = _place_bike_racks_for_block(sc, bounds, key, built_polys, placed_racks_by_blk, placed_hedges, max_racks=2, seed=seed)
    stats["cars"] = _place_cars_for_block(sc, bounds, key, built_polys, placed_cars_by_blk, placed_hedges, curb_pts,
                                          max_cars=(4 if key == "N3" else 8), seed=seed, rack_pts=placed_racks_by_blk)

    # ---- B) Fixed street furniture / signage / lighting (props respect remaining vertex headroom) ----
    if key == "N3":
        _add_nvv_stops_for_block(sc, bounds, gt, built_polys, max_stops=1)
        # Commercial forecourt parking bays off asphalt
        _add_parking_bay_clear(sc, [(10014.0, -4892.0), (10054.0, -4892.0), (10054.0, -4886.5), (10014.0, -4886.5)], bays=8)
        _add_parking_bay_clear(sc, [(10006.0, -4822.0), (10042.0, -4822.0), (10042.0, -4816.5), (10006.0, -4816.5)], bays=7)
        # Unter dem Steinbruch stop shelter (open front facing south toward street) + NVV pylon
        sign_key_usb = _make_kvg_stop_tex(sc, "STEINBRUCH")
        _place_stop_shelter(sc, (10549.5, -4755.0), 172.5, 2, sign_key_usb, bounds, built_polys, label="Unter dem Steinbruch")
        _add_nvv_stops_for_block(sc, bounds, gt, built_polys, max_stops=1)
        _safe_prop(sc, furniture_de.add_deutsche_post_box, 10008.0, -4878.0, bounds, radius_check=1.0,
                   polys=built_polys, ground_r=0.5, yaw=0.0)
        _safe_lamps(sc, [(10003.0, -4876.0), (10062.0, -4878.0), (10098.0, -4882.0), (10038.0, -4796.0),
                         (10086.0, -4788.0), (10142.0, -4770.0), (10215.0, -4775.0), (10290.0, -4792.0)],
                    bounds, built_polys, height=8.2)
    elif key == "M2":
        # Windhukstrasse stop shelter + Forstbachweg stop shelter (properly rotated to face street)
        sign_key_whk = _make_kvg_stop_tex(sc, "WINDHUKSTRASSE")
        sign_key_fbw = _make_kvg_stop_tex(sc, "FORSTBACHWEG")
        _place_stop_shelter(sc, (9556.1, -4382.4), 119.9, 2, sign_key_fbw, bounds, built_polys, label="Forstbachweg W")
        _safe_prop(sc, furniture_de.add_nvv_stop_pylon, 9560.9, -4379.6, bounds, radius_check=1.0,
                   polys=built_polys, ground_r=0.4, yaw=1.2)
        _add_nvv_stops_for_block(sc, bounds, gt, built_polys, max_stops=1)
        _emit_lean_planter(sc, 9592.0, -4440.0, seed=512)
        for sx, sz, syaw, code in ((9554.0, -4374.0, 70.0, "H"), (9552.0, -4318.0, 250.0, "Z205")):
            _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.85,
                       polys=built_polys, yaw=math.radians(syaw), code=code, height=2.2)
        _safe_lamps(sc, [(9558.0, -4374.0), (9398.0, -4352.0), (9520.0, -4560.0), (9420.0, -4610.0),
                         (9480.0, -4720.0)], bounds, built_polys, height=7.8)
    elif key == "M3":
        sign_key_ah = _make_kvg_stop_tex(sc, "AHORNWEG")
        # Ahornweg bus stop in commons_01 camera view: shelter open front faces road (WNW) via yaw_deg=299.9
        _place_stop_shelter(sc, (9864.0, -4494.0), 299.9, 2, sign_key_ah, bounds, built_polys, label="Ahornweg")
        # Far-side Ahornweg stop shelter (open front facing east toward road)
        _place_stop_shelter(sc, (9864.1, -4477.0), 119.9, 2, sign_key_ah, bounds, built_polys, label="Ahornweg W")
        for px, pz, yaw in ((9866.5, -4489.5, 0.4), (9862.0, -4474.5, 1.2)):
            _safe_prop(sc, furniture_de.add_nvv_stop_pylon, px, pz, bounds, radius_check=1.0,
                       polys=built_polys, ground_r=0.4, yaw=yaw)
        # Bench near Gedenkstein & StVO signs
        _safe_spot_b = _safe_spot(sc, 9832.0, -4475.4, bounds, radius_check=1.0, polys=built_polys, bld_margin=1.4)
        if _safe_spot_b is not None:
            _emit_lean_bench(sc, _safe_spot_b[0], _safe_spot_b[1], yaw_deg=95.0)
        # Schoolyard lawn patches (south-west of school building)
        _add_terrain_surface(sc, bounds, 9632.0, 9712.0, -4648.0, -4618.0, nx=2, nz=1, mat="grass")
        _emit_lean_planter(sc, 9780.0, -4417.1, seed=606)
        _safe_prop(sc, furniture_de.add_deutsche_post_box, 9776.0, -4418.0, bounds, radius_check=1.0,
                   polys=built_polys, ground_r=0.5, yaw=0.0)
        _add_parking_bay_clear(sc, [(9762.0, -4380.0), (9798.0, -4380.0), (9798.0, -4374.5), (9762.0, -4374.5)], bays=6)
        _add_nvv_stops_for_block(sc, bounds, gt, built_polys, max_stops=2)
        # Memorial garden border trees near Gedenkstein
        for tx, tz, sp, scl in ((9842.0, -4468.0, "linden", 0.88), (9822.0, -4488.0, "birch", 0.84)):
            _safe_tree(sc, tx, tz, bounds, placed_trees, built_polys, species=sp, scale=scl, yaw=(tx * 3) % 360, min_sep=8.0)
        for sx, sz, syaw, code in ((9828.0, -4484.0, 270.0, "Z205"), (9860.0, -4486.0, 90.0, "H")):
            _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.85,
                       polys=built_polys, yaw=math.radians(syaw), code=code, height=2.2)
        _safe_lamps(sc, [(9860.0, -4488.0), (9834.0, -4484.0), (9700.0, -4460.0),
                         (9640.0, -4320.0), (9780.0, -4280.0), (9760.0, -4060.0)],
                    bounds, built_polys, height=7.8)
    elif key == "M4":
        sign_key_kup = _make_kvg_stop_tex(sc, "KUPFERHAMMERSTR.")
        sign_key_eis = _make_kvg_stop_tex(sc, "EISENHAMMERSTR.")
        # Kupferhammerstrasse stop in commons_04 camera view: open front faces east toward road (yaw 91.7)
        _place_stop_shelter(sc, (10216.0, -4424.0), 91.7, 2, sign_key_kup, bounds, built_polys, label="Kupferhammerstrasse")
        _place_stop_shelter(sc, (10218.6, -4442.0), 271.7, 2, sign_key_kup, bounds, built_polys, label="Kupferhammerstrasse W")
        # Cycle 8: hand-probed compact 2-hoop rack beside Kupferhammerstrasse W stop (commons_04 corridor)
        if _emit_bike_rack(sc, 10218.6, -4438.0, 0.0, hoops=2):
            stats["bike_racks"] = int(stats.get("bike_racks", 0)) + 1
        # Eisenhammerstrasse stop shelter (S3 block actually; kept pylon here only if inside bounds)
        _safe_prop(sc, furniture_de.add_deutsche_post_box, 10236.0, -4412.0, bounds, radius_check=1.0,
                   polys=built_polys, ground_r=0.5, yaw=0.0)
        for sx, sz, syaw, code in ((10219.0, -4414.0, 90.0, "H"), (10229.0, -4446.0, 260.0, "Z205")):
            _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.85,
                       polys=built_polys, yaw=math.radians(syaw), code=code, height=2.2)
        _safe_lamps(sc, [(10218.0, -4420.0), (10222.0, -4446.0), (10270.0, -3980.0),
                         (10342.0, -4036.0), (10320.0, -4272.0), (9960.0, -4480.0)],
                    bounds, built_polys, height=7.8)
    elif key == "M5":
        _add_nvv_stops_for_block(sc, bounds, gt, built_polys, max_stops=2)
        for px, pz, yaw in ((10544.4, -4473.2, 0.4), (10599.7, -4593.5, 0.6)):
            _safe_prop(sc, furniture_de.add_nvv_stop_pylon, px, pz, bounds, radius_check=1.0,
                       polys=built_polys, ground_r=0.4, yaw=yaw)
        _emit_lean_planter(sc, 10539.36, -4480.64, seed=808)
        for sx, sz, syaw, code in ((10546.0, -4478.0, 270.0, "Z205"), (10430.0, -4270.0, 90.0, "H")):
            _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.85,
                       polys=built_polys, yaw=math.radians(syaw), code=code, height=2.2)
        _safe_lamps(sc, [(10544.0, -4476.0), (10525.0, -4360.0), (10640.0, -4330.0),
                         (10720.0, -4450.0), (10560.0, -4100.0)],
                    bounds, built_polys, height=7.8)
    elif key == "S1":
        sign_key_wah = _make_kvg_stop_tex(sc, "WAHLEBACHWEG")
        # Wahlebachweg stop shelter: open front faces NE toward road (yaw 47.7)
        _place_stop_shelter(sc, (9427.0, -4148.0), 47.7, 2, sign_key_wah, bounds, built_polys, label="Wahlebachweg")
        for px, pz, yaw in ((9431.5, -4143.0, 0.5), (9132.3, -3941.5, 0.4)):
            _safe_prop(sc, furniture_de.add_nvv_stop_pylon, px, pz, bounds, radius_check=1.0,
                       polys=built_polys, ground_r=0.4, yaw=yaw)
        for px, pz in ((9423.1, -4140.0), (9320.0, -3960.0)):
            _emit_lean_planter(sc, px, pz, seed=int(px))
        # Cycle 9/10/12: industrial yard accent props (stacked ISO containers + pallet stacks) at probed clear pads
        _BL_POLYS_S1_CACHE[:] = list(built_polys)
        if len(sc.mesh.verts) < TOTAL_VERT_CAP - 420:
            _emit_container_stack(sc, 9525.4, -3751.8, 118.0, "ContainerBlueDE", seed=0)
            _emit_container_stack(sc, 9256.0, -3918.0, 32.0, "ContainerRustDE", seed=1)
            _emit_pallet_stack(sc, 9393.2, -3827.3, 45.0, seed=0)
            _emit_pallet_stack(sc, 9388.0, -3834.0, 45.0, seed=0)
            # Cycle 11/12: steel storage-drum clusters + bright-panel yard screen fence (WTL yard)
            _emit_drum_cluster(sc, 9536.0, -3740.0, 15.0, seed=0, mat="ContainerBlueDE")
            _emit_drum_cluster(sc, 9386.0, -3818.0, 40.0, seed=1, mat="ContainerRustDE")
            _emit_yard_fence(sc, [(9534.0, -3743.7), (9534.0, -3734.5)], post_step=2.9, height=1.75)
            # Cycle 12: extra pallet stack beside the WTL fence (reclaimed headroom)
            _emit_pallet_stack(sc, 9529.5, -3731.0, 20.0, seed=1)
            # Cycle 13: steel storage-drum cluster beside the Wermas shed yard
            _emit_drum_cluster(sc, 9543.0, -3736.0, 40.0, seed=2, mat="ContainerBlueDE")
            # Cycle 14: E-W sunlit-angle fence run + strapped crate stack (S1 kept lean to stay at 512px tex budget)
            _emit_yard_fence(sc, [(9539.5, -3731.5), (9548.0, -3731.5)], post_step=2.85, height=1.75)
            _emit_crate_stack(sc, 9537.0, -3730.0, 12.0, seed=0)
        for sx, sz, syaw, code in ((9424.0, -4138.0, 70.0, "H"), (9410.0, -4156.0, 250.0, "Z205"),
                                   (9198.0, -4020.0, 180.0, "Z274-30")):
            _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.85,
                       polys=built_polys, yaw=math.radians(syaw), code=code, height=2.2)
        _safe_lamps(sc, [(9430.0, -4140.0), (9320.0, -4050.0), (9280.0, -3950.0),
                         (9220.0, -3780.0), (9460.0, -4300.0), (9180.0, -4320.0)], bounds, built_polys, height=7.8)
    elif key == "S2":
        sign_key_kast = _make_kvg_stop_tex(sc, "KASTANIENWEG")
        # Kastanienweg stop in commons_03 camera view (cam 9971.6,-4199.58 looking north):
        # shelter at (9976.9,-4196.7) open front faces west toward road (yaw -79.0)
        _place_stop_shelter(sc, (9976.9, -4196.7), -79.0, 2, sign_key_kast, bounds, built_polys, label="Kastanienweg")
        # Cycle 8: hand-probed compact 2-hoop rack beside Kastanienweg stop (commons_03 corridor)
        if _emit_bike_rack(sc, 9980.6, -4195.17, 0.0, hoops=2):
            stats["bike_racks"] = int(stats.get("bike_racks", 0)) + 1
        # Cycle 9/10: stacked blue/rust ISO container + 2 pallet stacks on the flat clear yard west of Firststop
        _BL_POLYS_S1_CACHE[:] = list(built_polys)
        if len(sc.mesh.verts) < TOTAL_VERT_CAP + 300:
            _emit_container_stack(sc, 9624.0, -3678.0, 12.0, "ContainerBlueDE", seed=0)
            _emit_pallet_stack(sc, 9628.0, -3686.0, 20.0, seed=0)
            _emit_pallet_stack(sc, 9622.0, -3670.0, 20.0, seed=1)
            # Cycle 11/12: steel storage-drum cluster + bright-panel yard screen fence (Firststop yard)
            _emit_drum_cluster(sc, 9632.0, -3690.0, 20.0, seed=2, mat="ContainerBlueDE")
            _emit_yard_fence(sc, [(9619.6, -3692.0), (9619.6, -3670.0)], post_step=2.75, height=1.75)
            # Cycle 12: extra pallet stack on the flat yard pad west of the container
            _emit_pallet_stack(sc, 9613.5, -3676.0, 20.0, seed=0)
            # Cycle 14: strapped crate stack in the Firststop yard
            _emit_crate_stack(sc, 9614.0, -3690.0, 15.0, seed=0)
        for px, pz, yaw in ((9979.5, -4190.5, 0.8), (9800.9, -3909.3, 0.5)):
            _safe_prop(sc, furniture_de.add_nvv_stop_pylon, px, pz, bounds, radius_check=1.0,
                       polys=built_polys, ground_r=0.4, yaw=yaw)
        _emit_lean_planter(sc, 9969.51, -4190.97, seed=1011)
        for sx, sz, syaw, code in ((9978.0, -4190.0, 100.0, "H"), (9966.0, -4192.0, 280.0, "Z205")):
            _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.85,
                       polys=built_polys, yaw=math.radians(syaw), code=code, height=2.2)
        _safe_lamps(sc, [(9976.0, -4194.0), (9920.0, -3900.0), (9800.0, -3950.0), (9700.0, -3780.0)],
                    bounds, built_polys, height=7.8)
    elif key == "S3":
        sign_key_eis = _make_kvg_stop_tex(sc, "EISENHAMMERSTR.")
        sign_key_hei = _make_kvg_stop_tex(sc, "HEIDENKOPFSTR.")
        _place_stop_shelter(sc, (10225.6, -4064.5), 180.0, 2, sign_key_eis, bounds, built_polys, label="Eisenhammerstrasse")
        _place_stop_shelter(sc, (10050.1, -3926.0), 180.0, 2, sign_key_hei, bounds, built_polys, label="Heidenkopfstrasse")
        for px, pz, yaw in ((10225.6, -4074.5, 1.2), (10050.1, -3934.9, 1.0), (10121.4, -3684.0, 0.4)):
            _safe_prop(sc, furniture_de.add_nvv_stop_pylon, px, pz, bounds, radius_check=1.0,
                       polys=built_polys, ground_r=0.4, yaw=yaw)
        _safe_prop(sc, furniture_de.add_deutsche_post_box, 10130.0, -3690.0, bounds, radius_check=1.0,
                   polys=built_polys, ground_r=0.5, yaw=0.0)
        _add_parking_bay_clear(sc, [(10150.0, -3702.0), (10184.0, -3702.0), (10184.0, -3696.5), (10150.0, -3696.5)], bays=6)
        _emit_lean_planter(sc, 10120.0, -3682.0, seed=1111)
        for sx, sz, syaw, code in ((10190.0, -3690.0, 180.0, "Z274-30"), (10228.0, -4068.0, 90.0, "H")):
            _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.85,
                       polys=built_polys, yaw=math.radians(syaw), code=code, height=2.2)
        _safe_lamps(sc, [(10222.0, -4068.0), (10054.0, -3930.0), (10160.0, -3684.0), (10280.0, -3740.0)],
                    bounds, built_polys, height=7.8)
    elif key == "S4":
        sign_key_sop = _make_kvg_stop_tex(sc, "SOPHIE-SCHOLL-RING")
        _place_stop_shelter(sc, (10655.0, -3674.0), 0.0, 2, sign_key_sop, bounds, built_polys, label="Sophie-Scholl-Ring")
        for px, pz, yaw in ((10662.4, -3662.1, 0.6), (10777.3, -3812.3, 0.6), (10498.9, -4276.7 if False else -4172.0, 0.5)):
            _safe_prop(sc, furniture_de.add_nvv_stop_pylon, px, pz, bounds, radius_check=1.0,
                       polys=built_polys, ground_r=0.4, yaw=yaw)
        for px, pz in ((10490.9, -3772.0), (10660.0, -3680.0)):
            _emit_lean_planter(sc, px, pz, seed=int(px))
        for sx, sz, syaw, code in ((10658.0, -3670.0, 180.0, "H"), (10740.0, -3820.0, 70.0, "Z205")):
            _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.85,
                       polys=built_polys, yaw=math.radians(syaw), code=code, height=2.2)
        _safe_lamps(sc, [(10658.0, -3668.0), (10742.0, -3814.0), (10540.0, -3990.0), (10460.0, -3800.0)],
                    bounds, built_polys, height=7.8)
    else:
        # N1, N2, M1: residential / mixed commercial fabrics with StVO signs, lamps, planters
        _add_nvv_stops_for_block(sc, bounds, gt, built_polys, max_stops=1)
        if key == "N1":
            for px, pz, yaw in ((9507.2, -5181.7, 1.6), (9145.0, -4780.0, 0.2)):
                _safe_prop(sc, furniture_de.add_nvv_stop_pylon, px, pz, bounds, radius_check=1.0,
                           polys=built_polys, ground_r=0.4, yaw=yaw)
            _emit_lean_planter(sc, 9496.0, -5172.0, seed=101)
            _add_parking_bay_clear(sc, [(9400.0, -5108.0), (9436.0, -5108.0), (9436.0, -5102.5), (9400.0, -5102.5)], bays=6)
            for sx, sz, syaw, code in ((9502.0, -5178.0, 270.0, "H"), (9340.0, -5248.0, 90.0, "Z205")):
                _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.85,
                           polys=built_polys, yaw=math.radians(syaw), code=code, height=2.2)
            _safe_lamps(sc, [(9504.0, -5184.0), (9360.0, -5256.0), (9290.0, -5040.0), (9420.0, -4880.0),
                             (9180.0, -4800.0), (9460.0, -4780.0), (9240.0, -4620.0)], bounds, built_polys, height=7.8)
        elif key == "N2":
            for px, pz, yaw in ((9733.0, -5076.0, 0.5), (9660.0, -4770.0, 0.4)):
                _safe_prop(sc, furniture_de.add_nvv_stop_pylon, px, pz, bounds, radius_check=1.0,
                           polys=built_polys, ground_r=0.4, yaw=yaw)
            _emit_lean_planter(sc, 9724.0, -5072.0, seed=202)
            _safe_prop(sc, furniture_de.add_deutsche_post_box, 9762.0, -5068.0, bounds, radius_check=1.0,
                       polys=built_polys, ground_r=0.5, yaw=0.2)
            _add_parking_bay_clear(sc, [(9780.0, -5096.0), (9814.0, -5096.0), (9814.0, -5090.5), (9780.0, -5090.5)], bays=5)
            for sx, sz, syaw, code in ((9734.0, -5072.0, 250.0, "Z205"), (9822.0, -4862.0, 170.0, "H")):
                _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.85,
                           polys=built_polys, yaw=math.radians(syaw), code=code, height=2.2)
            _safe_lamps(sc, [(9780.0, -5075.0), (9660.0, -5060.0), (9810.0, -4900.0), (9620.0, -4880.0),
                             (9840.0, -4820.0), (9650.0, -5180.0)], bounds, built_polys, height=7.8)
        else:  # M1
            for px, pz, yaw in ((9353.1, -4551.4, 0.5), (9220.0, -4340.0, 0.3)):
                _safe_prop(sc, furniture_de.add_nvv_stop_pylon, px, pz, bounds, radius_check=1.0,
                           polys=built_polys, ground_r=0.4, yaw=yaw)
            _emit_lean_planter(sc, 9250.0, -4420.0, seed=404)
            for sx, sz, syaw, code in ((9260.0, -4460.0, 90.0, "H"), (9170.0, -4660.0, 270.0, "Z205")):
                _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.85,
                           polys=built_polys, yaw=math.radians(syaw), code=code, height=2.2)
            _safe_lamps(sc, [(9250.0, -4430.0), (9170.0, -4610.0), (9300.0, -4700.0), (9160.0, -4290.0),
                             (9290.0, -4360.0)], bounds, built_polys, height=7.8)

    # ---- C) OSM benches + top-up native trees if under 22 ----
    _add_osm_benches(sc, bounds, built_polys, used_bt, gt["osm"].get("benches", []), max_n=1)
    if len(sc.tree_instances) < 22:
        _topup_trees(sc, bounds, built_polys, placed_trees, need=22 - len(sc.tree_instances), seed=seed)
        stats["trees"] = len(sc.tree_instances)
    return stats


def _topup_trees(sc, bounds, polys, placed_trees, need=4, seed=1):
    """Dense built fabric fallback: place native street trees along residual gaps with >=7.0 m spacing."""
    x0, x1, z0, z1 = bounds
    species_pool = ["linden", "oak", "birch", "linden", "conifer", "oak"]
    cands = []
    nx, nz = 28, 28
    for ix in range(nx):
        for iz in range(nz):
            x = x0 + 8.0 + (x1 - x0 - 16.0) * (ix + 0.5) / nx
            z = z0 + 8.0 + (z1 - z0 - 16.0) * (iz + 0.5) / nz
            if sc.is_asphalt(x, z):
                continue
            if polys and _in_any_poly(x, z, polys, margin=1.7):
                continue
            g0 = sc.ground_y(x, z)
            if abs(sc.ground_y(x + 1.5, z) - g0) > 0.22 or abs(sc.ground_y(x, z + 1.5) - g0) > 0.22:
                continue
            cands.append((x, z))
    cands.sort(key=lambda p: ((p[0] * 17.3 + p[1] * 9.1 + seed * 23.7) % 83.0))
    added = 0
    for i, (x, z) in enumerate(cands):
        if added >= need:
            break
        sp = species_pool[(i + seed) % len(species_pool)]
        scl = 0.84 + 0.03 * ((i + seed) % 4)
        if _safe_tree(sc, x, z, bounds, placed_trees, polys, species=sp, scale=round(scl, 2),
                      yaw=float((i * 53 + seed * 13) % 360), min_sep=7.0):
            added += 1
    return added


# ---------------------------------------------------------------------------
# Road-proximity helper (keeps street-front facades crisp Tier B/A while back-lot stays lean Tier C)
# ---------------------------------------------------------------------------
def _road_samples_for_block(gt, bounds, step=4.0):
    x0, x1, z0, z1 = bounds
    pts = []
    for re_item in gt["fsb"].get("road_edges", []):
        rcls = str(re_item.get("road_class") or "")
        if rcls in ("motorway", "track"):
            continue
        for a, b in zip(re_item.get("pts") or [], (re_item.get("pts") or [])[1:]):
            if not (x0 - 35.0 < a[0] < x1 + 35.0 and z0 - 35.0 < a[2] < z1 + 35.0):
                continue
            L = math.hypot(b[0] - a[0], b[2] - a[2])
            if L < 0.2:
                continue
            n = max(1, int(math.ceil(L / step)))
            for k in range(n + (1 if b is (re_item.get("pts") or [])[-1] else 0)):
                t = k / float(n)
                pts.append((a[0] + (b[0] - a[0]) * t, a[2] + (b[2] - a[2]) * t))
    return pts


def _near_road(px, pz, road_pts, max_dist=17.5):
    md2 = max_dist * max_dist
    for rx, rz in road_pts:
        dx, dz = px - rx, pz - rz
        if dx * dx + dz * dz <= md2:
            return True
    return False


def _emit_station_totem(sc, wx, wz, yaw_deg, sign_key, gy_override=None, height=2.72):
    """Double-sided freestanding KVG station-name totem (two steel posts + 0.52 m high green sign board
    with bold white LINDENBERG + route chips 1/4/6/K100 + tram pictogram)."""
    gy = sc.ground_y(wx, wz) if gy_override is None else gy_override
    a = math.radians(yaw_deg)
    ux, uz = math.cos(a), -math.sin(a)
    nx, nz = -uz, ux
    for s_off in (-0.92, 0.92):
        px = wx + ux * s_off
        pz = wz + uz * s_off
        lx, ly, lz = sc.to_local(px, sc.ground_y(px, pz), pz)
        sc.mesh.add_cylinder_world(lx, ly, lz - 0.55, lz + height, 0.060, "DarkMetalFrameDE", segs=6, cap_top=True)
    b_w, b_h = 2.64, 0.56
    y_c = gy + height - 0.44
    _add_box_rot(sc, wx, y_c, wz, b_w + 0.10, b_h + 0.08, 0.075, a, "KVGSignGreenDE", uv_scale=0.5)
    for sgn, n_w in ((1.0, (nx, nz)), (-1.0, (-nx, -nz))):
        px = wx + nx * sgn * 0.045
        pz = wz + nz * sgn * 0.045
        x_l = -b_w * 0.5
        x_r = b_w * 0.5
        y_lo, y_hi = y_c - b_h * 0.5, y_c + b_h * 0.5
        if sgn > 0:
            p0 = (px + ux * x_l, y_lo, pz + uz * x_l)
            p1 = (px + ux * x_r, y_lo, pz + uz * x_r)
            p2 = (px + ux * x_r, y_hi, pz + uz * x_r)
            p3 = (px + ux * x_l, y_hi, pz + uz * x_l)
        else:
            p0 = (px + ux * x_r, y_lo, pz + uz * x_r)
            p1 = (px + ux * x_l, y_lo, pz + uz * x_l)
            p2 = (px + ux * x_l, y_hi, pz + uz * x_l)
            p3 = (px + ux * x_r, y_hi, pz + uz * x_r)
        _emit_quad_oriented(sc, [p0, p1, p2, p3], sign_key, (n_w[0], -n_w[1], 0.0), uv_rect=(0.0, 0.0, 1.0, 1.0))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def _sort_key(b, key):
    nm = b.get("name") or ""
    sh = b.get("shop_name") or ""
    am = b.get("amenity") or ""
    bt = (b.get("building_type") or "").lower()
    district = DISTRICT_BY_KEY[key]
    is_slab = _is_iconic_slab(b, district)
    is_named = 0 if (nm or sh or am or bt in KEY_TYPES) else 1
    is_lod2 = 0 if str(b.get("id", "")).startswith("Building_") else 1
    area = float(b.get("area_m2") or 0.0)
    return (0 if is_slab else 1, is_named, is_lod2, -area, -float(b.get("height_m") or 0.0))


def main() -> None:
    global TOTAL_VERT_CAP, _ROAD_SAMPLER_GT
    os.makedirs(BUILD_DIR, exist_ok=True)
    os.makedirs(LANDMARKS_DIR, exist_ok=True)

    gt = kbk.load_sector_gt(SECTOR_ID)
    _ROAD_SAMPLER_GT = gt
    buildings = gt["buildings"]
    tiles = gt["sector"]["tiles"]
    supersedes = list(gt["sector"].get("existing_landmark_ids") or [])

    by_key = {b["key"]: [] for b in BLOCKS}
    for b in buildings:
        cx, cz = float(b["cx"]), float(b["cz"])
        for blk in BLOCKS:
            x0, x1, z0, z1 = blk["bounds"]
            if x0 <= cx < x1 and z0 <= cz < z1:
                by_key[blk["key"]].append(b)
                break

    scene_specs = []
    total_blds = 0
    total_trees = 0

    for blk in BLOCKS:
        key = blk["key"]
        district = blk["district"]
        bounds = blk["bounds"]
        x0, x1, z0, z1 = bounds
        total_cap_blk = int(blk["total_cap"])
        TOTAL_VERT_CAP = total_cap_blk
        sc = MapScene(name=blk["id"], tiles=tiles, anchor_xz=blk["anchor"], radius=blk["radius"])
        _register_mats(sc)
        bld_budget = int(blk["budget"])

        # --- Hero pre-build before buildings where hero occupies big share (N3 hub) ---
        hero_verts = 0
        if key == "N3":
            hv0 = len(sc.mesh.verts)
            n_r, n_b = _add_tram_rails_ne(sc, gt, bounds)
            _build_lindenberg_hub(sc, gt, bounds, [])
            _build_knierim_canopy(sc, bounds)
            hero_verts = len(sc.mesh.verts) - hv0
            print(f"[KS-089][hub] N3 rails={n_r} trackbeds={n_b} hero_verts={hero_verts}", flush=True)

        # --- Building phase: prioritized Tier S/A/B fronts until bld_budget, then framed Tier C tail up to bld_stop ---
        cands = [b for b in by_key[key] if float(b.get("area_m2") or 0.0) >= 18.0
                 and not (key == "M2" and ("immanuel" in (b.get("name") or "").lower() or b.get("id") == "way/204722397"))]
        cands.sort(key=lambda b: _sort_key(b, key))
        road_pts = _road_samples_for_block(gt, bounds)
        near_road_cache = {}
        for b in cands:
            near_road_cache[str(b.get("id") or id(b))] = _near_road(float(b["cx"]), float(b["cz"]), road_pts, max_dist=17.5)
        tier_a_cap = int(blk.get("tier_a_cap", 7))
        road_tier_b_cap = int(blk.get("tier_b_cap", 42))
        mid_b_cap = int(blk.get("mid_b_cap", 42))
        road_tier_b_used = 0
        mid_b_used = 0
        slab_quota = int(blk.get("slab_quota", 6))
        hero_reserve = 3400 if key in ("M2", "M3") else 0
        detail_reserve = 3800 if key != "N3" else 3800
        bld_stop = total_cap_blk - hero_reserve - detail_reserve
        n3_hero_v = hero_verts if key == "N3" else 0

        built_polys = []
        added = 0
        skipped = 0
        tier_a_count = 0
        tier_b_count = 0
        tier_c_count = 0
        slab_count = 0
        idx = 0
        for b in cands:
            if len(sc.mesh.verts) - n3_hero_v >= bld_stop:
                break
            bid_b = str(b.get("id") or "")
            bt = (b.get("building_type") or "").lower()
            nm = (b.get("name") or "").lower()
            area_b = float(b.get("area_m2") or 0.0)
            is_iconic = _is_iconic_slab(b, district)
            is_slab = is_iconic and (slab_count < slab_quota or bid_b in ("way/252334908", "way/252334916", "way/252334943", "way/282124017"))
            is_named = bool(b.get("name") or b.get("shop_name"))
            tier = "B"
            is_shed_b = bt in ("garages", "garage", "shed", "roof", "hut")
            near_rd = near_road_cache.get(str(b.get("id") or id(b)), False)
            rem = bld_budget - (len(sc.mesh.verts) - n3_hero_v)
            if is_slab:
                tier = "B"
            elif rem <= 0:
                # Budget exhausted: every remaining building enters as lean framed Tier C
                tier = "C"
            elif tier_a_count < tier_a_cap and (is_named or bt in HALL_TYPES or bt in ("school", "church", "sports_hall")):
                tier = "A"
            elif tier_a_count < min(tier_a_cap + 1, 8) and idx < 6 and not is_named and area_b >= 165.0:
                tier = "A"
            elif is_shed_b or area_b < 55.0:
                tier = "C"
            elif area_b < 135.0:
                if near_rd and area_b >= 72.0 and road_tier_b_used < road_tier_b_cap and not _is_iconic_slab(b, district):
                    tier = "B"
                    road_tier_b_used += 1
                else:
                    tier = "C"
            else:
                # Cycle 5: cap mid-size (135-320 m2) Tier B stock so dense hillside blocks (M4/M5) stay
                # within <= 2.15 MiB while adding the last back-lot candidates as framed Tier C.
                if mid_b_used < mid_b_cap and (near_rd or area_b >= 170.0):
                    tier = "B"
                    mid_b_used += 1
                else:
                    tier = "C"
            # If budget remaining is low, downgrade to Tier C to squeeze in more small buildings
            if tier == "A" and rem < 700 and not is_slab:
                tier = "B" if area_b >= 135.0 else "C"
            elif tier == "B" and rem < 400 and not is_slab:
                tier = "C"
            try:
                bh = _build_fast_building(sc, b, bounds, idx, district, key, built_polys, tier=tier, is_slab=is_slab,
                                          street_face=(near_rd or tier == "B"))
                if bh:
                    added += 1
                    if is_slab:
                        slab_count += 1
                    elif tier == "A":
                        tier_a_count += 1
                    elif tier == "B":
                        tier_b_count += 1
                    elif tier == "C":
                        tier_c_count += 1
                else:
                    skipped += 1
            except Exception as exc:
                skipped += 1
                if skipped <= 3:
                    print(f"[KS-089][warn] {blk['id']} bld {idx}: {exc}", flush=True)
            idx += 1

        # --- Heroes hosted here (after buildings for M2/M3 to allow building distance; N3 hub already built) ---
        if key == "M2":
            _build_immanuel_kirche(sc)
        elif key == "M3":
            _build_gedenkstein(sc, bounds)
        TOTAL_VERT_CAP = total_cap_blk

        tris_b = sc.mesh.triangle_count()
        print(f"[KS-089] {blk['id']}: built={added} skipped={skipped} cands={len(cands)} slabs={slab_count} tierA={tier_a_count} "
              f"tierB={tier_b_count} tierC={tier_c_count} verts_b={len(sc.mesh.verts)} tris={tris_b} cap={total_cap_blk}", flush=True)

        placed_trees = []
        used_bt = []
        dstats = _details_block(sc, blk, bounds, built_polys, placed_trees, gt, used_bt)
        print(f"[KS-089] {blk['id']}: verts_final={len(sc.mesh.verts)} tris_final={sc.mesh.triangle_count()} "
              f"trees={len(sc.tree_instances)} cars={dstats['cars']} hedges={dstats['hedges']} racks={dstats.get('bike_racks', 0)} "
              f"sw={dstats['sidewalks']} curbs={dstats['curbs']}", flush=True)

        glb_path = os.path.join(LANDMARKS_DIR, f"{blk['id']}.glb")
        man_path = os.path.join(BUILD_DIR, f"{blk['id']}_manifest.json")
        ok, rep = sc.build_and_verify(glb_path, max_mib=2.15, out_manifest_json=man_path, raise_on_fail=False)
        print(
            f"[KS-089] {blk['id']}: ok={ok} size={rep.get('size_mib')} MiB tris={rep.get('tris')} "
            f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation_m')} "
            f"wheel_sink={rep.get('wheel_sink_m')} curb_ok={rep.get('wavy_curb_ok')} "
            f"curb_curv={rep.get('wavy_curb_max_curv')} trees={len(rep.get('tree_instances', []))}",
            flush=True,
        )
        if not ok:
            print(f"[KS-089][WARN] {blk['id']} verify errors: {rep.get('errors')}", flush=True)

        total_blds += added
        total_trees += len(sc.tree_instances)
        scene_specs.append({
            "scene": sc,
            "id": blk["id"],
            "name": blk["name"],
            "glb": glb_path,
            "report": rep,
            "extra_masks": [{"minX": x0, "maxX": x1, "minZ": z0, "maxZ": z1}],
        })

    print(f"[KS-089] TOTAL buildings_built={total_blds} native_trees={total_trees}", flush=True)
    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=supersedes)
    print("[KS-089] Registered:",
          {k: res.get(k) for k in ("registered", "replaced_sector_entries", "removed_legacy_superseded") if isinstance(res, dict)},
          flush=True)


if __name__ == "__main__":
    main()
