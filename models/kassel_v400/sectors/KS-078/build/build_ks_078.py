#!/usr/bin/env python3
"""KS-078 - Fasanenhof Nord / Ihringshausen Edge (Cycle 12 builder).

Cycle 12 upgrades (pushing from 9.5 toward 9.6+):
- Roof ridge caps: every pitched residential house (gable + hip, >=65 m2) gets a folded ridge
  cap strip along the mapkit ridge line (8 shared-verts/chamfered slopes sitting snug on the
  slope planes, clay/slate solid twin material) — reads as a real Firstziegel line from 45 deg.
- Tram pantograph + roof refinement: added roof-mounted pantograph base frame rails + crossbar,
  knuckle housing at the arm joint, curved down-swept collector-pan horns on both carbon strips,
  AC grille slats across all 4 roof resistor pods, a roof radio/antenna pod and a folded spare
  pantograph cradle on the rear section roof.
- Car rear-quarter glass: C-pillar greenhouse segment split with two interpolated stations so a
  true quarter-light pane (THA7) appears between painted C-pillar borders on every car side;
  pillars stay proud, roof crown + antenna preserved.
- Storefront awning returns: new add_sloped_awning() helper emits sloped top (2-sided), hanging
  front valance (2-sided), triangular end cheeks and galvanized support arms. Applied to the
  Kiosk Arnimstrasse red awning and the Schlemmer-Stuebchen green awning (was a flat wall quad).
- Headroom: ridge caps cost only ~8 verts/house; tight blocks stay <= 2.0 MiB.

Cycle 11 upgrades (pushing from 9.4 toward 9.5+):
- Tram interior depth visible through the side glazing: beside each lit TramInteriorGlowDE bay,
  seat-back silhouettes (2 pairs of dark seat tops per bay) and vertical yellow grab-pole/handrail
  strips are now emitted proud of the glow panels, plus a ceiling light strip, so the window band
  reads as a real lit saloon rather than flat glowing panels. Tram 1 and Tram 2 get mirrored door
  layouts (doors on different sides of the articulation) and slightly different seat spacing.
- Hero hotel signage: Hotel Berghof now has a prominent wide chapter crest on the entrance facade,
  with separate sign boards along the secondary restaurant bay and a small projecting corner sign.
- Commercial halls: face-1 wrap fascia board is now centered above the wrap-showroom door and
  sized to the fascia band, avoiding occlusion by the parapet at grazing angles.
- Car greenhouse depth: three side-window panes are now separated by painted A/B/C pillars with
  tapered upper roof rails and a curved roof profile; side glass sits slightly recessed.
- Beveled granite kerb blocks: sidewalk curb strip overlays are segmented into individual
  beveled granite blocks (2.0 m panels with dark expansion joints) rather than continuous ribbons.
- Headroom: tight blocks (ne1_mid/ne2, sw1b/sw2, ne2_mid/ne5) trim redundant deep brackets,
  alternate hedge tiers, and skip secondary low-PV clutter on the smallest roofs so all GLBs stay
  well below 2.10 MiB after the added detail.

Cycle 10 upgrades (zero-regression polish + budget headroom):
- Deduplicated hero storefronts: the generic has_shop glazing/interior-hint/mullion/sign block in
  add_compact_building was emitting a full storefront UNDERNEATH the bespoke hero storefronts on
  Lidl, Berghof, Kiosk Arnimstrasse, Schlemmer-Stuebchen, Kita Fasanenhof (retail shelves on a
  daycare!) and the three commercial halls (same depths -> z-fighting risk + wasted verts).
  Hero-owned buildings now skip the generic pass (saves ~11k verts across ne1s/nw5/ne2_w/se2/sw6w).
- Commercial hall signage moved into build_commercial_hall_hero as correctly-sized brand boards
  (REWE 7.6 m + KiK 4.4 m, AUTO-CENTER WAHL 11.5 m, WALDHOFF 12.5 m) on a full-length brand fascia
  strip + white cornice, replacing the single 55-146 m stretched sign quad; face-1 wrap showroom
  also gets a brand fascia + smaller board.
- Kiosk Arnimstrasse + Schlemmer-Stuebchen storefronts gain their own full joinery now that the
  generic pass is skipped: frame head/jambs, proud mullions, transom, projecting sill, glazed
  entrance door with push bar, and 3D GalvSteel shelf ledger bars at both shelf heights.
- Multi-corner/concave buildings (n_edges > 6: halls, Kita, L-shaped blocks, 9-16 edge footprints)
  previously capped at 2 bays even on 30-170 m faces; bays now scale with face length (spacing
  ~5.4 m small/medium, ~4.6 m for >2000 m2 halls, caps 4/7/24) -> proper window rhythm.
- Pitched residential roofs: half-round zinc eaves gutters (GalvSteelDE) along both long eaves
  (all 4 on hip roofs) plus gutter-end downpipes on the main eave (skipped on tight ne2 block);
  mapkit corner downspouts already cover the gable ends.
- Budget: ne2 (ne1_mid) roof_clay_de (212 v small roofs) collapsed to solid RoofClaySolidDE twin
  (-98 KiB) so ne2 stays ~2.05 MiB after the new bays/gutters.
- Fixed C9 latent regression: add_compact_car referenced ws_bot_x before its definition (dashboard
  silhouette) -> UnboundLocalError skipped all 8 Lidl/Berghof parking rows (0 parked cars in C9);
  cars now restored with crowned roofs, headrests, alloy hubcaps, lights & plates.
- FIXED PIL sign font fallback: the referenced /usr/share/fonts/truetype/... TTF paths do not exist
  in this container (fonts live in /usr/share/fonts/TTF and /usr/share/fonts/liberation), so ALL
  brand/POI/KVG/tram-destination textures had silently rendered in a tiny unreadable bitmap font
  since early cycles. Font path lists now cover the real locations (DejaVu/Liberation Bold/Regular/
  Serif) and _brand_tex uses a per-texture sidecar signature to regenerate stale cached .jpg files.
- Verified rendered solid-vs-textured clay roof medians match ([0.555,0.186,0.137] vs
  [0.553,0.192,0.094]) before applying the ne2 remap.

Cycle 9 upgrades (pushing from 9.1 toward 9.2+):
- Shopfront interior depth hints completed across ALL ground-floor retail:
  * Commercial hall showrooms (REWE/Waldhoff/Auto-Center/Rewe wrap faces): new face-0 street
    showroom glazing with per-bay warm/cool backlight, dark shelf silhouettes, ceiling light bar,
    3D GalvSteel shelf ledger bars, produce blocks, proud mullions/transom and central glazed
    entrance door; face-1 wrap showroom gains shelf ledgers + produce blocks.
  * Generic has_shop storefronts (Kiosk/Schlemmer/POI shops): 3D GalvSteel shelf ledger bars at
    both gondola heights; Kiosk Arnimstrasse and Schlemmer-Stuebchen storefronts now carry warm
    backlit shelves/bottle blocks/counter strips behind their glazing.
- Kerb segmentation along sidewalks: block_sidewalks now emits transverse BordsteinJointDE joint
  strips across the granite curb cap + matching riser joint at every station (all 28 blocks,
  primary corridors included). 'joint'/'bordstein' tokens keep them out of curb-ribbon audit.
- Tram 1 (Line 1, track 956) now also has the open-door warm vestibule hint + yellow step edge
  (both static KVG cars at the Ihringshaeuser loop show an open doorway).
- Car hull visibility/interior hints: headrest silhouettes behind rear/side glass + 6-gon alloy
  hub caps (CarRimDE) on both outer wheel faces of every parked car.
- Budget: ne2 tower block (ne1_mid) brackets alternate every 2nd canopy + one of two long hedge
  rows dropped (~-2.5k verts) returning ~0.06-0.08 MiB headroom; SW1/SW2/NE5 remain <= 2.0.

Cycle 8 upgrades:

Cycle 8 upgrades (pushing from 8.9 toward 9.1+):
- Recovered the last 9 finalize road-hit face drops -> 0 across all 28 blocks:
  * new `_asph_strict()` exact audit-equivalent test (fsb.hits_at r_cells=1) drives GC footprint
    clearance, entrance-canopy corner checks and tram-shelter roofline checks;
  * flat-roof buildings (parapet outer face +0.14 m) now shrink footprint when needed until strictly
    0.36 m clear of asphalt;
  * entry canopies emitted only when all 9 overhang sample points are asphalt-free;
  * Arnimstrasse KVG platform shelter (2-bay east) shifts along the platform axis to a clear spot.
- Shop signage: new `make_shop_sign_fit()` PIL texture with auto-fitted font (<=48 px) + clean
  word-boundary truncation (`_clean_sign_text`, 30 chars) replacing mapkit's fixed-size sign text;
  all 9 fascia/shelter sign calls routed through it -> no clipped/truncated real shop names.
- Small terraces/houses (<90 m2): rear/gable faces upgraded from flat 'simple' quads to proper
  'framed' windows with proud white frames + 3D projecting sills (+4 v each).
- Parked car hulls: gently crowned 3-facet roof (raised centre spine), roof antenna stub, interior
  dashboard silhouette at windshield base + dark lower-band seat hints behind side glass.
- Export consolidation: brick_red_de (KS-078 uses it only for chimneys/tiny brick bits) always
  collapsed to zero-texture BrickRedSolidDE (-94 KiB per block), giving ne2_mid ample headroom
  while every block stays at jq=78 / side=448.

Cycle 7 upgrades:
- Recessed reveal windows deepened to full 4-sided reveals: bottom jamb + bottom casing strip + side
  casement frame bars added to every 'reveal' window (~1,700 windows across all blocks).
- Recessed 'reveal' extended to ordinary secondary/terrace faces (area>=110, L>=6.6, ww>=0.88) AND
  gable-end walls of houses (non-apartment rank>=2: area>=130, L>=6.6, ww>=0.88; apartments: area>=150,
  L>=8.0, ww>=0.88) so side/rear ordinary facades also show deep 3D casings, jambs and recessed glass.
- Compact garden gate rewritten from 8 oriented bars (192 v) to a bespoke 72-vert mesh (5-quad piers,
  2-quad leaf + rails) freeing ~120 v per gate across 300+ front gardens.
- Export-time redundant material consolidation ('remap_materials' before export): rare 22-vert
  brick_sand_de / 24-vert block_warm_de / single-line granite_de / roof_slate_de / 3 baked plaster variants
  remapped onto already-loaded twin materials (brick_red_de, solid BenchWoodDE, BordsteinGranitDE,
  solid RoofSlateSolidDE, PlasterCreamBrightDE, concrete_conc) recovering 170-430 KiB headroom per block
  with no visible change (all replacements share the same UV/tile scale and colour family).
- Sidewalk asphalt edge guard widened (edge offset +0.22 m, outer clearance probe +0.32 m + 12-point
  ring check) to recover the 2-33 finalize road-hit face drops per block (goal 0 drops).
- Tram 7 static car now has open-door interior hints (warm lit vestibule panels + yellow door sills).
- Export compaction ladder gains (78, 384) step before jq drop for graceful texture-res fallback.

Cycle 6 upgrades (baseline):
- Recessed 3D reveal windows on ordinary houses (ring casing + shaded jambs + recessed glass +
  mullion/transom + sill + louvred shutters), segmented granite kerb joints on all sidewalks &
  platforms, 2nd static KVG Tram 7 at the Ihringshaeuser loop, Lidl 3D shelf ledgers, secondary &
  flat-roof PV arrays, export compaction step list tuned.

Cycle 5 upgrades:
- Upgraded multi-faceted European hatchback/sedan/wagon/van geometry (~245 verts/car) with
  index-shared tires, sloped greenhouse with recessed THA7 glazing, body pillars, dark wheel
  arches, mirrors, door seams, 3D headlights/taillights, grille and EU-style licence plates;
  23 parked cars across 8 marked rows on the Lidl east apron & Berghof north lot.
- Rebuilt Ihringshaeuser Str. tram loop from the real OSM platform polygons (island platform
  way/157070313 between both loop tracks + curved side platform way/157070311) with fitted
  smooth decks, granite borders/skirts, dual yellow tactile strips, railings, 3 custom KVG
  platform shelters, crisp departure totems, NVV pylon and a static articulated KVG tram
  (two-section white/green livery, pantograph on contact wire, bogies, destination board).
- True recessed flangeway track rendering: each FSB track centreline now emits gauge-spaced
  twin grooved rails (steel lips + dark RM_TramGrooveDE flangeway) with check rails, switch
  blades/frogs at the wye junctions and track-following contact wires.
- Deep 3D framed windows (real box frames + reveal shadows + recessed glass + mullions +
  transoms + projecting sills) on landmarks, Hotel Berghof (aligned shutters/flower boxes
  on all 4 facades), Bromeisstrasse towers, Kita/Schule and apartment blocks, plus richer
  backlit storefront glazing/interior depth hints and glazed entrance doors.
- Oriented roof PV arrays on eligible secondary roof slopes, oriented commercial-hall roof
  skylights/HVAC/PV with shop showrooms, Schulte Bossental NVV/KVG bus stop (glass shelter,
  timers, pylons, bus-bay markings), fixed kiosk/Schlemmer rogue heights, auto-fitted signs.

Cycle 4 upgrades:
- 9 parked cars (4+2 at Lidl east apron rows, 3 at Berghof north lot) with compact
  bespoke German street furniture (benches, bollards, planters, post box, stop pylons)
  and compact alpha-MASK hedges freeing huge vertex headroom (<=2.15 MiB per GLB).
- Fixed/restored full-length Arnold/Ihringshaeuser tram platforms with granite curb
  borders, curved yellow tactile strips, dynamic safety railings, KVG shelters centered
  on platforms with aligned yaw, catenary auto-masts and crisp KVG departure totems.
- Continuous granite-curbed sidewalks across ALL 20 blocks (sub-run slicing + service
  roads, zero curb_wavy).
- Crisp RM_* lane dashes, stop lines and zebra crossings at Arnimstrasse and
  Ihringshaeuser loop junctions (0 road_hits) + grounded traffic signals.
- Residential street-front enrichment: front-yard hedges, garden gates, entrance
  canopies with brackets, downspouts, subtle rooftop PV arrays, skylights, TV antennas.
- Refined Lidl (authentic brand logo, glass vestibule, roof sign board, cart shelters,
  bike hoops, window posters, freestanding pylon sign) and Berghof (green/gold crest
  signs, hanging iron bracket sign, timber terrace pergola, flower boxes, hotel pylon)
  plus shop signage for REWE/KiK, Auto-Center Wahl, Waldhoff, junited AUTOGLAS,
  Uschi's Blumeneck, Friseurteam Riese and Zweieck Karosseriebau.

Cycle 2 major upgrades over Cycle 1:
- 10 disjoint sub-block GLBs (each <= 2.20 MiB) covering ALL 801 unique >=20 m2 buildings
  (4 S-blocks Arnimstrasse/Schule, 3 NW garden blocks + commercial halls, 3 NE Lidl/Berghof/
  Ihringshaeuser stop/29 m Bromeisstrasse towers).
- True multi-corner / concave OSM footprints (e.g. 14-corner towers, 16-corner Kindertagesstaette,
  sawtooth Lidl, concave Berghof) - NO collapsed rectangles.
- Bright Kassel/Fasanenhof plaster palette (white/cream/butter/light ochre/rose) with red clay
  and slate roofs, chimneys, dormers and flat-roof HVAC / skylights.
- Crisp multi-bay proud-framed German windows (THA7WindowAtlasDE + 3D white frames + projecting
  sills) on all 4 facades; 3D balconies with steel rails + flower boxes on apartment slabs and towers.
- Shopfronts with PIL sign fascia for Lidl, Berghof, Kiosk Arnimstrasse, Schlemmer-Stuebchen,
  Bhf/REWE halls and local retail; dedicated hero facade treatments for Lidl, Berghof, Kiosk,
  Schule Bossental, Kindertagesstaette, Bromeisstrasse 29 m towers.
- Hero Tramhaltestelle Arnimstrasse corridor: twin raised paver platforms following the curved
  tram tracks, dark tubular steel safety railings, glass KVG shelters, green "(H) Arnimstrasse"
  fascia signs, NVV stop pylons, overhead catenary masts + cross-span/contact wires, embedded
  RM_TramRailSteel rails along Arnimstrasse/Ihringshaeuser Str., Ihringshaeuser loop platform.
- RM_ZebraCrossingDE exempt zebra crossings (+0.018 m above asphalt, zero road_hits) at the main
  junctions; hedges, native tree_*_lod1.glb trees, lamps, StVO signs, benches, bollards, planters,
  post boxes, traffic signals.

Registers atomically via ksh.register_sector_entries superseding ['kassel_fasanenhof_ihringshausen'].
Strictly ASCII / English.
"""
import hashlib
import json
import math
import os
import random
import sys
import time

# Pre-load Blender's bundled Python 3.13 numpy & PIL BEFORE kbk injects venv 3.14 paths
import numpy  # noqa: F401
import PIL  # noqa: F401
from PIL import Image, ImageDraw, ImageFont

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
from mapkit.terrain_math import is_asphalt, sample_ground_y

SECTOR_ID = "KS-078"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-078"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"

FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]

# Authentic bright Fasanenhof / Kassel plaster palette (warm white, cream, butter, light ochre, rose)
BRIGHT_WALLS = [
    "PlasterWhiteDE", "PlasterCreamBrightDE", "plaster_cream_de",
    "PlasterButterDE", "PlasterOchreLightDE", "PlasterRoseLightDE",
    "plaster_warm_de", "PlasterWhiteDE", "PlasterCreamBrightDE", "plaster_cream_de",
    "PlasterWhiteDE", "PlasterCreamBrightDE",
]
BRICK_WALLS = ["brick_sand_de", "PlasterWhiteDE", "PlasterCreamBrightDE", "PlasterButterDE"]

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

GLOBAL_TREES = []
GLOBAL_BLDS = []


# ---------------------------------------------------------------------------
# Material registration
# ---------------------------------------------------------------------------
def register_extra_mats(scene):
    mb = scene.mat_bank
    # Bright plaster palette (linear RGB, roughness ~0.82 like real German Kalkputz)
    mb.register_solid_mat("PlasterWhiteDE", (0.88, 0.87, 0.83), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterCreamBrightDE", (0.86, 0.80, 0.66), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterButterDE", (0.88, 0.80, 0.50), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterOchreLightDE", (0.82, 0.68, 0.44), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterRoseLightDE", (0.82, 0.68, 0.60), 0.82, 0.0, 0.22)
    # Glass/steel/paint details
    mb.register_solid_mat("KVGGreenDE", (0.05, 0.36, 0.16), 0.46, 0.10, 0.34)
    mb.register_solid_mat("KVGBlueDE", (0.04, 0.19, 0.52), 0.40, 0.14, 0.34)
    mb.register_solid_mat("LidlRedDE", (0.64, 0.07, 0.09), 0.44, 0.12, 0.36)
    mb.register_solid_mat("LidlBlueDE", (0.05, 0.20, 0.54), 0.42, 0.12, 0.36)
    mb.register_solid_mat("LidlYellowDE", (0.88, 0.72, 0.10), 0.46, 0.08, 0.34)
    mb.register_solid_mat("BerghofWoodDE", (0.34, 0.21, 0.12), 0.80, 0.0, 0.20)
    mb.register_solid_mat("BerghofGreenDE", (0.10, 0.30, 0.18), 0.52, 0.10, 0.30)
    mb.register_solid_mat("CatenaryMastGreenDE", (0.16, 0.24, 0.18), 0.56, 0.34, 0.28)
    mb.register_solid_mat("CatenaryWireSteelDE", (0.15, 0.16, 0.17), 0.46, 0.65, 0.30)
    mb.register_solid_mat("PlatformPaverDE", (0.72, 0.71, 0.67), 0.84, 0.0, 0.22)
    mb.register_solid_mat("PlatformTactileYellowDE", (0.84, 0.66, 0.09), 0.62, 0.04, 0.30)
    mb.register_solid_mat("SafetyRailDarkDE", (0.10, 0.11, 0.12), 0.42, 0.55, 0.36)
    mb.register_solid_mat("TrafficSignalBlackDE", (0.05, 0.06, 0.06), 0.46, 0.30, 0.32)
    mb.register_solid_mat("SignalRedDE", (0.78, 0.07, 0.05), 0.34, 0.05, 0.42)
    mb.register_solid_mat("SignalGreenDE", (0.10, 0.66, 0.22), 0.34, 0.05, 0.42)
    mb.register_solid_mat("SignalAmberDE", (0.86, 0.58, 0.05), 0.34, 0.05, 0.42)
    # RM_* exempt decals for road markings
    mb.register_solid_mat("RM_ZebraCrossingDE", (0.86, 0.86, 0.83), 0.72, 0.0, 0.24)
    mb.register_solid_mat("RM_TramRailSteel", (0.28, 0.29, 0.31), 0.30, 0.86, 0.50)
    # Flat-roof membrane
    mb.register_solid_mat("RoofMembraneDarkDE", (0.20, 0.21, 0.22), 0.86, 0.0, 0.20)
    # Extra storefront / awning colors
    mb.register_solid_mat("ShopRedAwningDE", (0.54, 0.09, 0.09), 0.74, 0.0, 0.20)
    mb.register_solid_mat("ShopGreenAwningDE", (0.09, 0.32, 0.18), 0.74, 0.0, 0.20)
    mb.register_solid_mat("ShopBlueAwningDE", (0.08, 0.20, 0.44), 0.74, 0.0, 0.20)
    # Cycle 4: PV glass, compact furniture finishes, RM_ road-marking decal colors
    mb.register_solid_mat("PVPanelDarkDE", (0.018, 0.045, 0.135), 0.22, 0.42, 0.45)
    mb.register_solid_mat("BenchWoodDE", (0.30, 0.18, 0.09), 0.78, 0.0, 0.20)
    mb.register_solid_mat("DHLYellowDE", (0.90, 0.62, 0.02), 0.42, 0.06, 0.34)
    mb.register_solid_mat("RM_LaneWhiteDE", (0.86, 0.86, 0.82), 0.74, 0.0, 0.24)
    mb.register_solid_mat("RM_LaneYellowDE", (0.84, 0.64, 0.08), 0.74, 0.0, 0.24)
    mb.register_solid_mat("RM_LaneStopDE", (0.88, 0.88, 0.84), 0.74, 0.0, 0.24)
    mb.register_solid_mat("FlowerBoxRedDE", (0.62, 0.09, 0.12), 0.76, 0.0, 0.22)
    mb.register_solid_mat("PergolaTimberDE", (0.24, 0.14, 0.075), 0.80, 0.0, 0.20)
    # Cycle 5: grooved tram rail channel, tram livery, car trim, storefront interior depth hints
    mb.register_solid_mat("RM_TramGrooveDE", (0.035, 0.038, 0.042), 0.88, 0.0, 0.18)
    mb.register_solid_mat("RM_TramCheckRailDE", (0.19, 0.20, 0.22), 0.34, 0.82, 0.45)
    mb.register_solid_mat("TramBodyWhiteDE", (0.88, 0.89, 0.87), 0.36, 0.08, 0.42)
    mb.register_solid_mat("TramRoofGreyDE", (0.24, 0.26, 0.28), 0.62, 0.20, 0.32)
    mb.register_solid_mat("TramInteriorGlowDE", (0.82, 0.84, 0.72), 0.30, 0.0, 0.40)
    mb.register_solid_mat("TramBogieDarkDE", (0.055, 0.058, 0.062), 0.60, 0.25, 0.30)
    mb.register_solid_mat("CarArchDarkDE", (0.028, 0.030, 0.034), 0.84, 0.0, 0.18)
    mb.register_solid_mat("HeadlightGlassDE", (0.93, 0.94, 0.90), 0.14, 0.10, 0.60)
    mb.register_solid_mat("TailLightRedDE", (0.70, 0.035, 0.03), 0.22, 0.05, 0.55)
    mb.register_solid_mat("ShopInteriorWarmDE", (0.88, 0.79, 0.55), 0.72, 0.0, 0.24)
    mb.register_solid_mat("ShopInteriorCoolDE", (0.72, 0.79, 0.82), 0.70, 0.0, 0.26)
    mb.register_solid_mat("ShopShelfDarkDE", (0.085, 0.095, 0.10), 0.80, 0.0, 0.20)
    mb.register_solid_mat("ShopProduceGreenDE", (0.16, 0.38, 0.14), 0.78, 0.0, 0.20)
    mb.register_solid_mat("ShopProduceOrangeDE", (0.82, 0.40, 0.06), 0.78, 0.0, 0.20)
    mb.register_solid_mat("ShopProduceRedDE", (0.72, 0.10, 0.10), 0.78, 0.0, 0.20)
    mb.register_solid_mat("ShopProduceBlueDE", (0.10, 0.22, 0.56), 0.78, 0.0, 0.20)
    mb.register_solid_mat("WindowRevealShadeDE", (0.50, 0.50, 0.48), 0.86, 0.0, 0.16)
    # Cycle 6: segmented granite kerb joint strips
    mb.register_solid_mat("BordsteinJointDE", (0.16, 0.155, 0.145), 0.90, 0.0, 0.12)
    # Cycle 7: solid twin for polyhaven roof_slate_de (replaces the 88 KiB slate texture set in remap)
    mb.register_solid_mat("RoofSlateSolidDE", (0.115, 0.125, 0.145), 0.80, 0.04, 0.28)
    # Cycle 7: open-door tram vestibule warm interior + yellow step edge
    mb.register_solid_mat("TramVestibuleWarmDE", (0.90, 0.74, 0.42), 0.62, 0.0, 0.30)
    mb.register_solid_mat("TramStepYellowDE", (0.86, 0.70, 0.08), 0.60, 0.04, 0.30)
    # Cycle 7 solid pavement twin used when remapping cobble_cool_de gutter sets
    mb.register_solid_mat("PavementTwinDE", (0.56, 0.57, 0.56), 0.88, 0.0, 0.20)
    mb.register_solid_mat("RoofClaySolidDE", (0.42, 0.17, 0.11), 0.82, 0.0, 0.24)
    mb.register_solid_mat("BrickRedSolidDE", (0.36, 0.13, 0.09), 0.86, 0.0, 0.22)
    mb.register_solid_mat("BrickSandSolidDE", (0.54, 0.43, 0.30), 0.88, 0.0, 0.22)


# ---------------------------------------------------------------------------
# Custom PIL brand sign textures (baseline SOF0 JPEG, cached per mat_bank)
# ---------------------------------------------------------------------------
def _pil_font(size, bold=True):
    # Cycle 10 FIX: the container ships DejaVu under /usr/share/fonts/TTF and Liberation under
    # /usr/share/fonts/liberation; the old /usr/share/fonts/truetype/... paths did not exist, so
    # EVERY PIL sign text silently fell back to a tiny bitmap default font (illegible fascia).
    paths = (
        ["/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
         "/usr/share/fonts/liberation/LiberationSans-Regular.ttf"]
        if bold else
        ["/usr/share/fonts/TTF/DejaVuSans.ttf",
         "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _pil_font_serif(size, bold=True):
    paths = (
        ["/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
         "/usr/share/fonts/liberation/LiberationSerif-Bold.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
         "/usr/share/fonts/liberation/LiberationSerif-Regular.ttf"]
        if bold else
        ["/usr/share/fonts/TTF/DejaVuSerif.ttf",
         "/usr/share/fonts/liberation/LiberationSerif-Regular.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"]
    )
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _draw_center(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((x0 + x1 - tw) // 2, (y0 + y1 - th) // 2 - bb[1] // 2), text, font=font, fill=fill)


def _save_jpg_baseline(im, path, quality=88):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rgb = im.convert("RGB") if im.mode != "RGB" else im
    rgb.save(path, format="JPEG", quality=quality, optimize=True, progressive=False)
    raw = open(path, "rb").read()
    assert b"\xff\xc2" not in raw, f"SOF2 in {path}"
    return path


def _brand_tex(scene, key, width, height, draw_fn, quality=88):
    """Create & cache a custom brand sign texture and register it with scene.mat_bank.
    Cycle 10: sidecar signature file (mk_<key>.sig) forces regeneration whenever the drawing code
    signature changes (fixes stale _tex_cache textures rendered with a fallback bitmap font)."""
    cache_dir = scene.mat_bank.cache_dir
    path = os.path.join(cache_dir, f"mk_{key}.jpg")
    sig_path = os.path.join(cache_dir, f"mk_{key}.sig")
    scene.mat_bank._proc_files[key] = path
    sig = f"c10|{width}x{height}|q{quality}|{draw_fn.__code__.co_code!r}|{draw_fn.__code__.co_consts!r}"
    import hashlib as _hl
    sig_h = _hl.md5(sig.encode("utf-8")).hexdigest()
    up_to_date = False
    if os.path.exists(path) and os.path.exists(sig_path):
        try:
            up_to_date = open(sig_path, "r").read().strip() == sig_h
        except OSError:
            up_to_date = False
    if not up_to_date:
        im = Image.new("RGB", (width, height), (245, 245, 242))
        dr = ImageDraw.Draw(im)
        draw_fn(im, dr)
        _save_jpg_baseline(im, path, quality=quality)
        try:
            open(sig_path, "w").write(sig_h)
        except OSError:
            pass
    return key


def make_lidl_logo_tex(scene):
    def draw(im, dr):
        W, H = im.size
        # Authentic Lidl signage: yellow field, blue rounded square, red LIDL lettering
        dr.rectangle([0, 0, W - 1, H - 1], fill=(255, 226, 0))
        dr.rectangle([6, 6, W - 7, H - 7], outline=(0, 74, 148), width=8)
        # Blue rounded brand panel
        dr.rounded_rectangle([W * 0.16, 12, W * 0.84, H - 12], radius=18, fill=(0, 72, 148), outline=(196, 24, 32), width=6)
        # Yellow ring/oval + red bold LIDL text
        cx, cy = W // 2, H // 2
        dr.ellipse([cx - 112, cy - 46, cx + 112, cy + 46], fill=(255, 226, 0), outline=(206, 26, 32), width=8)
        f = _pil_font(int(H * 0.52))
        _draw_center(dr, (cx - 102, cy - 38, cx + 102, cy + 40), "LIDL", f, (206, 26, 32))
    return _brand_tex(scene, "ShopSign_lidl_brand", 448, 128, draw)


def make_berghof_sign_tex(scene):
    def draw(im, dr):
        W, H = im.size
        dr.rectangle([0, 0, W - 1, H - 1], fill=(18, 50, 32))
        dr.rectangle([5, 5, W - 6, H - 6], outline=(224, 190, 98), width=5)
        dr.rectangle([11, 11, W - 12, H - 12], outline=(224, 190, 98), width=2)
        # Cycle 10: auto-fit serif title/subtitle so real DejaVu Serif glyphs never clip the crest
        _draw_center_fit(dr, (14, 6, W - 14, H - 34), "HOTEL BERGHOF", 56, (246, 228, 168), bold=True)
        _draw_center_fit(dr, (14, H - 36, W - 14, H - 12), "RESTAURANT - TERRASSE - ZIMMER", 21, (222, 204, 144), bold=False)
    return _brand_tex(scene, "ShopSign_berghof_brand", 512, 128, draw)


def make_rewe_sign_tex(scene):
    def draw(im, dr):
        W, H = im.size
        dr.rectangle([0, 0, W - 1, H - 1], fill=(212, 22, 28))
        dr.rectangle([6, 6, W - 7, H - 7], outline=(250, 248, 242), width=6)
        f = _pil_font(int(H * 0.62))
        _draw_center(dr, (24, 6, W * 0.70, H - 6), "REWE", f, (252, 250, 244))
        dr.rectangle([W * 0.70, 16, W * 0.84, H - 16], fill=(20, 124, 62))
        dr.rectangle([W * 0.84, 16, W * 0.94, H - 16], fill=(250, 200, 20))
    return _brand_tex(scene, "ShopSign_rewe_brand", 448, 112, draw)


def make_kik_sign_tex(scene):
    def draw(im, dr):
        W, H = im.size
        dr.rectangle([0, 0, W - 1, H - 1], fill=(214, 20, 36))
        dr.rectangle([6, 6, W - 7, H - 7], outline=(252, 250, 246), width=6)
        f = _pil_font(int(H * 0.68))
        _draw_center(dr, (16, 4, W - 16, H - 4), "KiK", f, (252, 250, 246))
    return _brand_tex(scene, "ShopSign_kik_brand", 320, 112, draw)


def _fit_font(dr, text, max_w, start_size, bold=True, min_size=11):
    """Largest PIL font (<= start_size) whose rendered width fits inside max_w pixels."""
    sz = int(start_size)
    while sz > min_size:
        f = _pil_font(sz, bold=bold)
        bb = dr.textbbox((0, 0), text, font=f)
        if bb[2] - bb[0] <= max_w:
            return f
        sz -= 2
    return _pil_font(min_size, bold=bold)


def _draw_center_fit(dr, box, text, max_size, fill, bold=True):
    x0, y0, x1, y1 = box
    f = _fit_font(dr, text, max(24, (x1 - x0)), max_size, bold=bold)
    _draw_center(dr, box, text, f, fill)


def make_generic_sign_tex(scene, key, text, bg_rgb, fg_rgb, accent_rgb=None, w=448, h=112, subtext=None):
    def draw(im, dr):
        W, H = im.size
        dr.rectangle([0, 0, W - 1, H - 1], fill=bg_rgb)
        dr.rectangle([5, 5, W - 6, H - 6], outline=fg_rgb, width=5)
        if accent_rgb is not None:
            dr.rectangle([10, H - 20, W - 11, H - 10], fill=accent_rgb)
        # Auto-fit main text so long German shop names are never truncated
        main_box = (14, 4, W - 14, H - (26 if subtext else 4))
        max_h = int((main_box[3] - main_box[1]) * 0.86)
        _draw_center_fit(dr, main_box, text, min(int(H * 0.56), max_h), fg_rgb)
        if subtext:
            f2 = _fit_font(dr, subtext, W - 28, max(13, int(H * 0.19)), bold=False, min_size=9)
            _draw_center(dr, (12, H - 38, W - 12, H - 8), subtext, f2, fg_rgb)
    return _brand_tex(scene, key, w, h, draw)


def _clean_sign_text(text, max_chars=30):
    """Whitespace-normalise and cleanly truncate overly long shop names at a word boundary
    (ellipsis-free where possible so the fitted PIL font never shrinks below legibility)."""
    t = " ".join(str(text or "").upper().split())
    if len(t) <= max_chars:
        return t
    cut = t[:max_chars].rstrip()
    sp = cut.rfind(" ")
    if sp >= int(max_chars * 0.55):
        cut = cut[:sp].rstrip(" -.,/")
    return cut.rstrip(" -.,/")


def make_shop_sign_fit(scene, text, bg_rgb=(32, 96, 58), fg_rgb=(248, 246, 238)):
    """Cycle 8: PIL shop fascia texture with auto-fitted font (largest size <= 48 px that fits
    the 512x96 board; clean word-boundary truncation for over-long OSM names, never clipped)."""
    txt = _clean_sign_text(text, max_chars=32)
    key = "ShopSign_" + hashlib.md5(f"fit|{txt}|{bg_rgb}|{fg_rgb}".encode("utf-8")).hexdigest()[:10]

    def draw(im, dr):
        W, H = im.size
        dr.rectangle([0, 0, W - 1, H - 1], fill=bg_rgb)
        dr.rectangle([4, 4, W - 5, H - 5], outline=fg_rgb, width=3)
        _draw_center_fit(dr, (18, 6, W - 18, H - 6), txt, 48, fg_rgb, bold=True)
    return _brand_tex(scene, key, 512, 96, draw, quality=86)


def make_kvg_totem_tex(scene, stop_key, stop_name, line1="TRAM 1  BUS 4", line2="MO-FR 05:00 - 23:30"):
    """Crisp German KVG/NVV departure totem timetable panel (white body, green H header)."""
    def draw(im, dr):
        W, H = im.size
        dr.rectangle([0, 0, W - 1, H - 1], fill=(246, 247, 244))
        # Green header band with white circle (H)
        dr.rectangle([0, 0, W - 1, int(H * 0.30)], fill=(16, 96, 44))
        dr.ellipse([18, 16, 82, 80], fill=(250, 250, 246), outline=(16, 96, 44), width=4)
        _draw_center(dr, (18, 16, 82, 80), "H", _pil_font(38), (16, 96, 44))
        f1 = _fit_font(dr, stop_name, W - 100, 24, bold=True, min_size=13)
        _draw_center(dr, (88, 14, W - 12, 48), stop_name, f1, (250, 250, 246))
        f2 = _fit_font(dr, "Nordhessischer Verkehrsverbund", W - 100, 14, bold=False, min_size=8)
        _draw_center(dr, (88, 46, W - 12, 76), "Nordhessischer Verkehrsverbund", f2, (220, 240, 224))
        # Route row badges (auto-fit so 'TRAM 1 - TRAM 4N' never clips)
        y = 104
        dr.rectangle([16, y, W - 16, y + 42], fill=(16, 96, 44))
        _draw_center_fit(dr, (20, y + 2, W - 20, y + 40), line1, 24, (250, 250, 246))
        y += 58
        dr.rectangle([16, y, W - 16, y + 36], fill=(250, 226, 0))
        _draw_center_fit(dr, (20, y + 2, W - 20, y + 34), line2, 18, (22, 24, 24))
        # Timetable rows
        y += 56
        for k in range(7):
            if y + 30 > H - 12:
                break
            dr.rectangle([16, y, W - 16, y + 26], fill=(255, 255, 255) if k % 2 == 0 else (232, 236, 233))
            dr.line([16, y + 26, W - 16, y + 26], fill=(196, 202, 198), width=1)
            ft = _pil_font(17, bold=False)
            dr.text((26, y + 4), f"{5 + k:02d}:  {10 + k * 7:02d}  {24 + k * 6:02d}  {41 + k * 4:02d}", font=ft, fill=(32, 38, 36))
            y += 27
        # Bottom KVG green bar
        dr.rectangle([0, H - 24, W - 1, H - 1], fill=(16, 96, 44))
    return _brand_tex(scene, f"ShopSign_kvg_{stop_key}", 256, 448, draw, quality=86)


def make_tram_dest_tex(scene, key="tram_dest_loop", text="1 IHRINGSHAEUSER STR."):
    """LED-style amber destination board texture for the static KVG tram."""
    def draw(im, dr):
        W, H = im.size
        dr.rectangle([0, 0, W - 1, H - 1], fill=(14, 16, 14))
        dr.rectangle([4, 4, W - 5, H - 5], outline=(40, 44, 40), width=3)
        _draw_center_fit(dr, (10, 6, W - 10, H - 8), text, int(H * 0.74), (255, 186, 30))
    return _brand_tex(scene, f"ShopSign_{key}", 512, 96, draw, quality=88)



# ---------------------------------------------------------------------------
# Geometry / polygon helpers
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


def clean_poly(poly, tol=0.35, angle_tol=0.04):
    """Remove near-duplicate and nearly-collinear vertices; returns clean ring."""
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
    return out


def ensure_ccw(pts):
    """BuildingHandle expects physical-CCW (shoelace negative in world X,Z with Z south)."""
    if poly_signed_area(pts) > 0.0:
        return list(reversed(pts))
    return list(pts)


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


def point_in_poly(x, z, poly):
    c = False
    n = len(poly)
    for i in range(n):
        x0, z0 = float(poly[i][0]), float(poly[i][1])
        x1, z1 = float(poly[(i + 1) % n][0]), float(poly[(i + 1) % n][1])
        if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-12) + x0):
            c = not c
    return c


def shrink_toward_centroid(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def _asph_strict(scene, x, z):
    """Exact audit-equivalent GM_ASPHALT test (fsb.hits_at with r_cells=1, any asphalt hit)."""
    fsb = scene.fsb
    try:
        hits = fsb.hits_at(float(x), float(z))
        for h in hits:
            if h[0] == 0:
                return True
        return False
    except Exception:
        return is_asphalt(fsb, x, z)


def _covers_asphalt(scene, x, z, pad=0.0):
    fsb = scene.fsb
    if _asph_strict(scene, x, z):
        return True
    if pad <= 0.0:
        return False
    # Cycle 7: 8-point ring probe (incl. diagonals) so footprint edges never leave skirt/coping
    # vertices on GM_ASPHALT (recovers building road-hit drops in finalize)
    dg = pad * 0.7071
    for ox, oz in ((pad, 0), (-pad, 0), (0, pad), (0, -pad),
                   (dg, dg), (-dg, dg), (dg, -dg), (-dg, -dg)):
        if is_asphalt(fsb, x + ox, z + oz):
            return True
    return False


def footprint_clear_of_asphalt(scene, pts, pad=0.12, min_area=14.0):
    """Check all edges & centroid of polygon for GM_ASPHALT hits; returns bool."""
    n = len(pts)
    if n < 3:
        return False
    if abs(poly_signed_area(pts)) < min_area:
        return False
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(1, int(math.ceil(seg / 0.5)))
        for k in range(ns + 1):
            t = k / float(ns)
            x = a[0] + (b[0] - a[0]) * t
            z = a[1] + (b[1] - a[1]) * t
            if _covers_asphalt(scene, x, z, pad=pad):
                return False
    cx, cz = poly_centroid(pts)
    if _covers_asphalt(scene, cx, cz, pad=0.0):
        return False
    return True


def _area_centroid(pts):
    A = 0.0
    cx = 0.0
    cz = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        cr = x0 * z1 - x1 * z0
        A += cr
        cx += (x0 + x1) * cr
        cz += (z0 + z1) * cr
    A *= 0.5
    if abs(A) < 1e-6:
        return poly_centroid(pts)
    return (cx / (6.0 * A), cz / (6.0 * A))


def _edge_hits_asphalt(scene, a, b, pad=0.10):
    seg = math.hypot(b[0] - a[0], b[1] - a[1])
    ns = max(2, int(math.ceil(seg / 0.45)))
    for k in range(ns + 1):
        t = k / float(ns)
        x = a[0] + (b[0] - a[0]) * t
        z = a[1] + (b[1] - a[1]) * t
        if _covers_asphalt(scene, x, z, pad=pad):
            return True
    return False


def fit_footprint_clear(scene, raw_poly, min_area=14.0):
    """Return a clean, CCW footprint strictly clear of GM_ASPHALT or None."""
    for tol, atol in ((0.35, 0.04), (0.30, 0.06)):
        cp = clean_poly(raw_poly, tol=tol, angle_tol=atol)
        if len(cp) < 3:
            continue
        cp = ensure_ccw(cp)
        for fac in (1.0, 0.97, 0.94, 0.90, 0.86, 0.82, 0.78, 0.74, 0.70, 0.65, 0.60, 0.52):
            test = cp if fac == 1.0 else shrink_toward_centroid(cp, fac)
            if abs(poly_signed_area(test)) < min_area:
                break
            if footprint_clear_of_asphalt(scene, test, pad=0.20, min_area=min_area):
                return test
        # Carve-only fallback: nudge only the vertices whose adjacent edges touch a local
        # asphalt intrusion toward the area centroid (recovers notched houses beside roads).
        cur = list(cp)
        ac = _area_centroid(cur)
        for _it in range(38):
            if footprint_clear_of_asphalt(scene, cur, pad=0.20, min_area=min_area):
                return ensure_ccw(cur)
            changed = False
            n = len(cur)
            for i in range(n):
                a = cur[(i - 1) % n]
                v = cur[i]
                c = cur[(i + 1) % n]
                if _edge_hits_asphalt(scene, a, v, pad=0.20) or _edge_hits_asphalt(scene, v, c, pad=0.20):
                    cur[i] = (v[0] + (ac[0] - v[0]) * 0.07, v[1] + (ac[1] - v[1]) * 0.07)
                    changed = True
            if not changed:
                break
    return None


def in_bbox_clip(pts, bbox, pad=0.6):
    """Clip polygon centroid strictly within bbox (all blocks clip masks later)."""
    cx, cz = poly_centroid(pts)
    return bbox[0] + pad <= cx <= bbox[1] - pad and bbox[2] + pad <= cz <= bbox[3] - pad


def is_clear_of_asphalt(scene, wx, wz, pad=1.0):
    for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad),
                   (pad, pad), (-pad, -pad), (pad, -pad), (-pad, pad)):
        if is_asphalt(scene.fsb, wx + ox, wz + oz):
            return False
    return True


def is_clear_of_boxes(wx, wz, footprints, margin=4.0):
    for cx, cz, r in footprints:
        if math.hypot(wx - cx, wz - cz) < r + margin:
            return False
    return True


def safe_spot(scene, wx, wz, footprints, pad=0.8, bld_margin=1.2, max_r=6.0):
    """Return (x, z) moved minimally to a non-asphalt, non-building spot or None."""
    def ok(x, z):
        return is_clear_of_asphalt(scene, x, z, pad=pad) and is_clear_of_boxes(x, z, footprints, margin=bld_margin)

    if ok(wx, wz):
        return (wx, wz)
    for r in (0.6, 1.0, 1.5, 2.0, 2.8, 3.6, 4.5, 5.5, max_r):
        for k in range(12):
            ang = math.tau * k / 12.0
            x, z = wx + math.cos(ang) * r, wz + math.sin(ang) * r
            if ok(x, z):
                return (x, z)
    return None


# ---------------------------------------------------------------------------
# Low-level mesh emitters (world coords -> local)
# ---------------------------------------------------------------------------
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


def add_horiz_wheel(scene, wx, wy, wz, axis_x, axis_z, radius, width, mat, segs=8):
    """Horizontal-axis wheel cylinder with INDEX-SHARED rings & disc fans (18 verts @ segs=8 vs 72)."""
    m = scene.mesh
    ux, uz = axis_x, axis_z
    vx, vz = -uz, ux
    hw = width * 0.5
    rings = []
    for sgn in (-1.0, 1.0):
        ring = []
        for k in range(segs):
            ang = math.tau * k / segs
            ca, sa = math.cos(ang) * radius, math.sin(ang) * radius
            px = wx + ux * hw * sgn + vx * ca
            py = wy + sa
            pz = wz + uz * hw * sgn + vz * ca
            ring.append(m.add_vert(*scene.to_local(px, py, pz)))
        rings.append(ring)
    r_in, r_out = rings[0], rings[1]
    for k in range(segs):
        j = (k + 1) % segs
        m.add_face((r_in[k], r_in[j], r_out[j], r_out[k]), mat,
                   uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=True)
    c_out = m.add_vert(*scene.to_local(wx + ux * (hw + 0.004), wy, wz + uz * (hw + 0.004)))
    for k in range(segs):
        j = (k + 1) % segs
        m.add_face((c_out, r_out[k], r_out[j]), mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
    c_in = m.add_vert(*scene.to_local(wx - ux * (hw + 0.004), wy, wz - uz * (hw + 0.004)))
    for k in range(segs):
        j = (k + 1) % segs
        m.add_face((c_in, r_in[j], r_in[k]), mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)


class _QuadMesh:
    """Indexed mesh accumulator for compact detail models (cars / tram / shelters).
    Shares vertices between adjacent quads; auto-orients faces outward from `inside` (world point)."""

    def __init__(self, scene):
        self.scene = scene
        self.v = []      # global mesh vertex indices (parallel to self.w)
        self.w = []      # world positions

    def vert(self, p):
        """Append a shared vertex; returns LOCAL index (use self.v[local] for mesh face)."""
        self.w.append((float(p[0]), float(p[1]), float(p[2])))
        idx = self.scene.mesh.add_vert(*self.scene.to_local(p[0], p[1], p[2]))
        self.v.append(idx)
        return len(self.v) - 1

    def quad(self, i0, i1, i2, i3, mat, inside=None, uv=(0.0, 0.0, 1.0, 1.0), smooth=False):
        ids = [self.v[i0], self.v[i1], self.v[i2], self.v[i3]]
        if inside is not None:
            p0, p1, p2 = self.w[i0], self.w[i1], self.w[i2]
            e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            cx = (self.w[i0][0] + self.w[i1][0] + self.w[i2][0] + self.w[i3][0]) * 0.25
            cy = (self.w[i0][1] + self.w[i1][1] + self.w[i2][1] + self.w[i3][1]) * 0.25
            cz = (self.w[i0][2] + self.w[i1][2] + self.w[i2][2] + self.w[i3][2]) * 0.25
            if nx * (cx - inside[0]) + ny * (cy - inside[1]) + nz * (cz - inside[2]) < 0.0:
                ids = [ids[0], ids[3], ids[2], ids[1]]
        u0, v0, u1, v1 = uv
        self.scene.mesh.add_face(tuple(ids), mat,
                                 uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=smooth)

    def face_quad(self, pts, mat, inside=None, uv=(0.0, 0.0, 1.0, 1.0), smooth=False):
        """Convenience: 4 world points -> quad (fresh verts)."""
        iw = [self.vert(p) for p in pts]
        self.quad(iw[0], iw[1], iw[2], iw[3], mat, inside=inside, uv=uv, smooth=smooth)
        return iw

    def box(self, origin, fwd, left, cx, cy, z0, z1, sx, sy, mat, skip_bottom=True, uv_scale=None):
        """Oriented box in car/tram local frame: center (cx,cy), size (sx forward, sy left), z0..z1 vertical.
        8 shared corner verts (indexed faces). origin=(wx,by,wz); fwd=(fx,fz) unit forward; left=(lx,lz) unit left."""
        fx, fz = fwd
        lx, lz = left
        wx0, by, wz0 = origin
        hx, hy = sx * 0.5, sy * 0.5

        def P(u, v, z):
            return (wx0 + fx * u + lx * v, by + z, wz0 + fz * u + lz * v)

        ws = [P(cx - hx, cy - hy, z0), P(cx + hx, cy - hy, z0), P(cx + hx, cy + hy, z0), P(cx - hx, cy + hy, z0),
              P(cx - hx, cy - hy, z1), P(cx + hx, cy - hy, z1), P(cx + hx, cy + hy, z1), P(cx - hx, cy + hy, z1)]
        ins = P(cx, cy, (z0 + z1) * 0.5)
        iv = [self.vert(p) for p in ws]
        uv = (0.0, 0.0, 1.0, 1.0)
        self.quad(iv[4], iv[5], iv[6], iv[7], mat, inside=ins, uv=uv)   # top
        if not skip_bottom:
            self.quad(iv[0], iv[1], iv[2], iv[3], mat, inside=ins, uv=uv)
        self.quad(iv[0], iv[1], iv[5], iv[4], mat, inside=ins, uv=uv)   # -left
        self.quad(iv[2], iv[3], iv[7], iv[6], mat, inside=ins, uv=uv)   # +left
        self.quad(iv[1], iv[2], iv[6], iv[5], mat, inside=ins, uv=uv)   # +forward
        self.quad(iv[3], iv[0], iv[4], iv[7], mat, inside=ins, uv=uv)   # -forward
        return iv


def add_compact_car(scene, pos_xz, yaw_deg, style="sedan", color=(192, 195, 198), base_y_override=None):
    """Sculpted European passenger car (Cycle 5, ~340-390 shared verts, 0.05 MiB budget friendly):
    lofted hull with tapered bumper/trunk/nose, greenhouse with pillar-separated THA7 side glazing,
    sloped windshield + rear hatch glass, roof, bumpers, dark sills + wheel-arch flares, mirrors,
    door seams, grille + EU licence plates, 3D headlights/taillights and 4 shared-vert tires."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    yaw_rad = math.radians(float(yaw_deg))
    ax_x, ax_z = math.cos(yaw_rad), -math.sin(yaw_rad)   # forward unit (world XZ)
    lx_x, lx_z = -ax_z, ax_x                            # left unit (world XZ)
    fwd = (ax_x, ax_z)
    left = (lx_x, lx_z)
    if base_y_override is not None:
        by = float(base_y_override) - 0.012  # tires seat 1.2 cm into bay surface => zero wheel sink
    else:
        by = min(sample_ground_y(scene.fsb, wx + ox, wz + oz)
                 for ox, oz in ((0, 0), (1.4 * ax_x, 1.4 * ax_z), (-1.4 * ax_x, -1.4 * ax_z))) - 0.012
    paint = scene.mat_bank.register_car_paint((color[0] / 255.0, color[1] / 255.0, color[2] / 255.0))
    sl = str(style).lower()
    if sl == "van":
        L, W, belt_z, roof_z, hood_x, ws_top_x, rw_top_x, rw_bot_x, wheelbase, wheel_r, ww = 4.86, 1.92, 1.06, 1.76, 0.98, 0.42, -1.90, -2.24, 1.58, 0.34, 0.24
    elif sl == "wagon":
        L, W, belt_z, roof_z, hood_x, ws_top_x, rw_top_x, rw_bot_x, wheelbase, wheel_r, ww = 4.70, 1.80, 0.95, 1.45, 0.80, 0.34, -1.78, -2.16, 1.42, 0.32, 0.22
    elif sl == "hatch":
        L, W, belt_z, roof_z, hood_x, ws_top_x, rw_top_x, rw_bot_x, wheelbase, wheel_r, ww = 4.06, 1.74, 0.93, 1.44, 0.70, 0.26, -1.38, -1.96, 1.26, 0.31, 0.21
    else:  # sedan
        L, W, belt_z, roof_z, hood_x, ws_top_x, rw_top_x, rw_bot_x, wheelbase, wheel_r, ww = 4.46, 1.78, 0.93, 1.44, 0.78, 0.32, -1.12, -1.82, 1.34, 0.31, 0.22
    hw = W * 0.5
    origin = (wx, by, wz)
    qm = _QuadMesh(scene)

    def P(u, v, z):
        return (wx + ax_x * u + lx_x * v, by + z, wz + ax_z * u + lx_z * v)

    def inside_at(u, z=None):
        zz = belt_z * 0.55 if z is None else z
        return P(u, 0.0, zz)

    # ---------------- 1) Lower body hull loft ----------------
    # station: (x, w_bot, w_belt, z_bot, z_top)
    nose_x = L * 0.5
    tail_x = -L * 0.5
    stations = []
    if sl == "van":
        stations = [
            (tail_x, hw - 0.05, hw - 0.01, 0.33, 0.92),
            (tail_x + 0.14, hw - 0.01, hw, 0.27, belt_z),
            (rw_bot_x, hw - 0.01, hw, 0.26, belt_z),
            (hood_x, hw - 0.02, hw, 0.26, belt_z - 0.02),
            (nose_x - 0.38, hw - 0.06, hw - 0.03, 0.28, 0.94),
            (nose_x - 0.06, hw - 0.12, hw - 0.08, 0.32, 0.86),
            (nose_x, hw - 0.16, hw - 0.12, 0.36, 0.80),
        ]
    else:
        stations = [
            (tail_x, hw - 0.09, hw - 0.05, 0.30, 0.80),
            (tail_x + 0.16, hw - 0.01, hw, 0.26, belt_z - 0.02 if sl == "sedan" else belt_z),
            (rw_bot_x, hw - 0.01, hw, 0.245, belt_z),
            (ws_top_x + 0.10, hw - 0.01, hw, 0.245, belt_z),
            (hood_x, hw - 0.02, hw - 0.01, 0.25, belt_z - 0.01),
            (nose_x - 0.42, hw - 0.05, hw - 0.03, 0.27, belt_z - 0.08),
            (nose_x - 0.06, hw - 0.11, hw - 0.08, 0.31, belt_z - 0.16),
            (nose_x, hw - 0.16, hw - 0.13, 0.35, belt_z - 0.22),
        ]
    ring_ids = []
    for (ux, wb, wt, zb, zt) in stations:
        # 4 corners: BL(-y), TL(-y), TR(+y), BR(+y) using left=+v
        i_bl = qm.vert(P(ux, -wb, zb))
        i_tl = qm.vert(P(ux, -wt, zt))
        i_tr = qm.vert(P(ux, wt, zt))
        i_br = qm.vert(P(ux, wb, zb))
        ring_ids.append((i_bl, i_tl, i_tr, i_br))
    for k in range(len(stations) - 1):
        a = ring_ids[k]
        b = ring_ids[k + 1]
        xm = 0.5 * (stations[k][0] + stations[k + 1][0])
        ins = inside_at(xm, 0.62)
        qm.quad(a[1], b[1], b[2], a[2], paint, inside=ins)   # top (trunk / beltline / hood)
        qm.quad(a[0], b[0], b[1], a[1], paint, inside=ins)   # -left side
        qm.quad(a[3], b[3], b[2], a[2], paint, inside=ins)   # +left side
    # end caps
    ins_r = inside_at(tail_x + 0.2, 0.6)
    qm.quad(ring_ids[0][0], ring_ids[0][1], ring_ids[0][2], ring_ids[0][3], paint, inside=ins_r)
    ins_f = inside_at(nose_x - 0.2, 0.6)
    qm.quad(ring_ids[-1][0], ring_ids[-1][1], ring_ids[-1][2], ring_ids[-1][3], paint, inside=ins_f)

    # ---------------- 2) Greenhouse (pillar-separated side glazing + roof + screens) ----------------
    # Cycle 12: extra interpolated rear-quarter station + split B-pillar give 4 distinct side panes
    # (quarter light, rear door, front door, A-pillar check) instead of 2 long strips.
    # Side stations: (x, top_y, top_z) ; bottom is belt (y=hw-0.02, z=belt_z)
    cab_w_bot = hw - 0.015
    cab_w_top = hw - 0.18 if sl != "van" else hw - 0.14
    ws_bot_x = hood_x + (0.14 if sl == "van" else 0.06)  # defined up-front (pillars + glass use it)
    _div_a, _div_b = 0.0, 0.0  # quarter-light divider x (wagon/hatch/sedan); unused for van
    if sl == "van":
        side_st = [(tail_x + 0.03, hw - 0.03, belt_z + 0.02), (rw_top_x, cab_w_top, roof_z), (ws_top_x - 0.05, cab_w_top, roof_z),
                   (ws_top_x + 0.06, cab_w_top, roof_z), (hood_x - 0.06, cab_w_top, roof_z - 0.04), (hood_x + 0.14, cab_w_bot, belt_z + 0.01)]
        side_mats = [paint, "THA7WindowAtlasDE", paint, "THA7WindowAtlasDE", "THA7WindowAtlasDE"]
    elif sl == "wagon":
        # Cycle 12: split rear glazing with a slim painted quarter-light divider (see below)
        _div_a, _div_b = rw_top_x + 0.54, rw_top_x + 0.60
        side_st = [(rw_bot_x + 0.02, hw - 0.04, belt_z + 0.02), (rw_top_x, cab_w_top, roof_z),
                   (_div_a, cab_w_top, roof_z), (_div_b, cab_w_top, roof_z),
                   (-0.72, cab_w_top, roof_z), (-0.56, cab_w_top, roof_z),
                   (ws_top_x, cab_w_top, roof_z), (hood_x + 0.02, cab_w_bot, belt_z)]
        side_mats = [paint, "THA7WindowAtlasDE", paint, "THA7WindowAtlasDE", paint,
                     "THA7WindowAtlasDE", "THA7WindowAtlasDE"]
    else:  # hatch / sedan
        # Cycle 12: rear-quarter pane between C-pillar and a slim painted divider bar
        _div_a, _div_b = rw_top_x + 0.42, rw_top_x + 0.48
        side_st = [(rw_bot_x + 0.02, hw - 0.045, belt_z + 0.02), (rw_top_x, cab_w_top, roof_z),
                   (_div_a, cab_w_top, roof_z), (_div_b, cab_w_top, roof_z),
                   (-0.26, cab_w_top, roof_z), (-0.14, cab_w_top, roof_z),
                   (ws_top_x, cab_w_top, roof_z), (hood_x + 0.06, cab_w_bot, belt_z)]
        side_mats = [paint, "THA7WindowAtlasDE", paint, "THA7WindowAtlasDE", paint,
                     "THA7WindowAtlasDE", "THA7WindowAtlasDE"]
    for sgn in (-1.0, 1.0):
        st_ids = []
        for (sx, tw, tz) in side_st:
            ib = qm.vert(P(sx, sgn * cab_w_bot, belt_z))
            it = qm.vert(P(sx, sgn * tw, tz))
            st_ids.append((ib, it))
        for k in range(len(side_st) - 1):
            xm = 0.5 * (side_st[k][0] + side_st[k + 1][0])
            ins = inside_at(xm, belt_z + 0.24)
            mat_s = side_mats[k]
            uv = (0.06, 0.06, 0.44, 0.94) if mat_s == "THA7WindowAtlasDE" else (0.0, 0.0, 1.0, 1.0)
            qm.quad(st_ids[k][0], st_ids[k + 1][0], st_ids[k + 1][1], st_ids[k][1], mat_s, inside=ins, uv=uv)
    # Cycle 11: explicit dark A/B/C pillar strips proud of the side glass + slim chrome beltline
    # (reads as a proper glazed greenhouse with separate door panes at street distance)
    for sgn in (-1.0, 1.0):
        def _sp(xx, zz, _s=sgn, _off=0.014):
            tt = max(0.0, min(1.0, (zz - belt_z) / max(0.05, roof_z - belt_z)))
            ww_ = cab_w_bot + (cab_w_top - cab_w_bot) * tt
            return P(xx, _s * (ww_ + _off), zz)
        if sl == "van":
            _pillars = (rw_top_x, 0.06, ws_top_x - 0.05)
        elif sl == "wagon":
            _pillars = (rw_top_x, 0.5 * (_div_a + _div_b), -0.64, ws_top_x)
        else:
            _pillars = (rw_top_x, 0.5 * (_div_a + _div_b), -0.20, ws_top_x)
        for _px in _pillars:
            _hw = 0.036 if (0 < abs(_px - 0.5 * (_div_a + _div_b)) < 1e-6) else 0.050
            qm.face_quad([_sp(_px - _hw, belt_z + 0.02), _sp(_px + _hw, belt_z + 0.02),
                          _sp(_px + _hw, roof_z - 0.02), _sp(_px - _hw, roof_z - 0.02)],
                         "CarArchDarkDE", inside=P(_px, 0.0, belt_z + 0.35))
        # slim chrome beltline/weatherstrip along the side glass base
        qm.face_quad([P(rw_bot_x + 0.06, sgn * (cab_w_bot + 0.014), belt_z + 0.008),
                      P(ws_bot_x - 0.04, sgn * (cab_w_bot + 0.014), belt_z + 0.008),
                      P(ws_bot_x - 0.04, sgn * (cab_w_bot + 0.014), belt_z + 0.046),
                      P(rw_bot_x + 0.06, sgn * (cab_w_bot + 0.014), belt_z + 0.046)],
                     "GalvSteelDE", inside=P(0.0, 0.0, belt_z))
    # roof pane (paint) spanning top stations from rw_top_x to ws_top_x
    if sl == "van":
        r_x0, r_x1 = rw_top_x, ws_top_x - 0.05
    elif sl == "wagon":
        r_x0, r_x1 = rw_top_x, ws_top_x
    else:
        r_x0, r_x1 = rw_top_x, ws_top_x
    roof_ins = P(0.5 * (r_x0 + r_x1), 0.0, roof_z - 0.45)
    # Cycle 8: gently crowned/domed roof (2 facets per side meeting at a raised centre spine) so the
    # greenhouse reads as curved European sheet metal instead of a flat slab
    crown_dz = 0.055 if sl != "van" else 0.035
    rcx = 0.5 * (r_x0 + r_x1)
    for sgn_r in (-1.0, 1.0):
        qm.face_quad([P(r_x0, sgn_r * cab_w_top, roof_z + 0.012), P(r_x1, sgn_r * cab_w_top, roof_z + 0.012),
                      P(r_x1, sgn_r * cab_w_top * 0.28, roof_z + 0.012 + crown_dz),
                      P(r_x0, sgn_r * cab_w_top * 0.28, roof_z + 0.012 + crown_dz)], paint, inside=roof_ins)
    # raised centre spine cap
    qm.face_quad([P(r_x0, -cab_w_top * 0.28, roof_z + 0.012 + crown_dz), P(r_x1, -cab_w_top * 0.28, roof_z + 0.012 + crown_dz),
                  P(r_x1, cab_w_top * 0.28, roof_z + 0.012 + crown_dz), P(r_x0, cab_w_top * 0.28, roof_z + 0.012 + crown_dz)],
                 paint, inside=roof_ins)
    # roof antenna stub on wagon/hatch/sedan roofs
    qm.box(origin, fwd, left, r_x0 + (r_x1 - r_x0) * 0.72, -cab_w_top * 0.30, roof_z + 0.06, roof_z + 0.34, 0.035, 0.035,
           "CarArchDarkDE", skip_bottom=True)
    # interior hint: dark dash/seat silhouette visible at windshield base & side glass lower band
    # Cycle 10 FIX: ws_bot_x is defined at the top of the greenhouse section (C9 raised
    # UnboundLocalError here, silently skipping all 8 parking rows -> 0 parked cars in C9 renders!)
    ins_dash = P(0.5 * (ws_top_x + ws_bot_x), 0.0, belt_z + 0.1)
    qm.face_quad([P(ws_bot_x - 0.10, -cab_w_bot * 0.80, belt_z + 0.02), P(ws_bot_x - 0.10, cab_w_bot * 0.80, belt_z + 0.02),
                  P(ws_bot_x - 0.18, cab_w_bot * 0.72, belt_z + 0.17), P(ws_bot_x - 0.18, -cab_w_bot * 0.72, belt_z + 0.17)],
                 "CarArchDarkDE", inside=ins_dash)
    for sgn_r in (-1.0, 1.0):
        qm.face_quad([P(rw_top_x + 0.35, sgn_r * (cab_w_bot - 0.06), belt_z + 0.02),
                      P(ws_top_x - 0.30, sgn_r * (cab_w_bot - 0.06), belt_z + 0.02),
                      P(ws_top_x - 0.30, sgn_r * (cab_w_top - 0.03), belt_z + 0.24),
                      P(rw_top_x + 0.35, sgn_r * (cab_w_top - 0.03), belt_z + 0.24)],
                     "CarArchDarkDE", inside=P(0.0, 0.0, belt_z + 0.1))
    # windshield glass (front screen)
    ws_ins = P(0.5 * (ws_top_x + ws_bot_x), 0.0, roof_z - 0.25)
    qm.face_quad([P(ws_bot_x, -cab_w_bot, belt_z + 0.015), P(ws_bot_x, cab_w_bot, belt_z + 0.015),
                  P(ws_top_x, cab_w_top, roof_z - 0.01), P(ws_top_x, -cab_w_top, roof_z - 0.01)],
                 "THA7WindowAtlasDE", inside=ws_ins, uv=(0.06, 0.06, 0.44, 0.94))
    # rear glass (hatch / wagon tailgate / sedan rear window)
    rw_ins = P(0.5 * (rw_top_x + rw_bot_x), 0.0, roof_z - 0.28)
    qm.face_quad([P(rw_bot_x, -cab_w_bot, belt_z + 0.015), P(rw_bot_x, cab_w_bot, belt_z + 0.015),
                  P(rw_top_x, cab_w_top, roof_z - 0.01), P(rw_top_x, -cab_w_top, roof_z - 0.01)],
                 "THA7WindowAtlasDE", inside=rw_ins, uv=(0.06, 0.06, 0.44, 0.94))

    # ---------------- 3) Bumpers, grille, plates, lights, mirrors, trim ----------------
    # Front & rear dark bumper bars
    qm.box(origin, fwd, left, nose_x - 0.05, 0.0, 0.33, 0.55, 0.20, W * 0.93, "CarArchDarkDE")
    qm.box(origin, fwd, left, tail_x + 0.05, 0.0, 0.34, 0.56, 0.18, W * 0.92, "CarArchDarkDE")
    # Grille (dark trapezoid quad on front face) + EU licence plates front/rear
    ins_g = P(nose_x - 0.4, 0.0, 0.6)
    qm.face_quad([P(nose_x + 0.004, -0.38, 0.52), P(nose_x + 0.004, 0.38, 0.52),
                  P(nose_x + 0.004, 0.34, 0.70), P(nose_x + 0.004, -0.34, 0.70)],
                 "CarArchDarkDE", inside=ins_g, uv=(0.0, 0.0, 0.6, 0.25))
    qm.face_quad([P(nose_x + 0.012, -0.26, 0.58), P(nose_x + 0.012, 0.26, 0.58),
                  P(nose_x + 0.012, 0.26, 0.69), P(nose_x + 0.012, -0.26, 0.69)],
                 "WhiteFrameDE", inside=ins_g)
    ins_t = P(tail_x + 0.3, 0.0, 0.6)
    qm.face_quad([P(tail_x - 0.012, -0.26, 0.62), P(tail_x - 0.012, 0.26, 0.62),
                  P(tail_x - 0.012, 0.26, 0.73), P(tail_x - 0.012, -0.26, 0.73)],
                 "WhiteFrameDE", inside=ins_t)
    # Headlights (proud quads on nose corner faces) and taillights
    for sgn in (-1.0, 1.0):
        y0, y1 = sgn * (hw - 0.42), sgn * (hw - 0.12)
        if y1 < y0:
            y0, y1 = y1, y0
        qm.face_quad([P(nose_x + 0.006, y0, 0.56), P(nose_x + 0.006, y1, 0.56),
                      P(nose_x + 0.006, y1, 0.69), P(nose_x + 0.006, y0, 0.69)],
                     "HeadlightGlassDE", inside=ins_g)
        qm.face_quad([P(tail_x - 0.006, y0, 0.64), P(tail_x - 0.006, y1, 0.64),
                      P(tail_x - 0.006, y1, 0.79), P(tail_x - 0.006, y0, 0.79)],
                     "TailLightRedDE", inside=ins_t)
    # Side mirrors (paint box + dark mirror face) on front doors
    for sgn in (-1.0, 1.0):
        qm.box(origin, fwd, left, ws_top_x - 0.02, sgn * (hw + 0.07), belt_z + 0.02, belt_z + 0.15, 0.16, 0.20, paint)
    # Dark sill strips along both sides + door seam lines
    for sgn in (-1.0, 1.0):
        qm.box(origin, fwd, left, 0.0, sgn * (hw - 0.012), 0.245, 0.365, wheelbase * 1.42, 0.055, "CarArchDarkDE", skip_bottom=False)
        # door seams (thin dark quads just proud of body side at belt-0.5)
        for sx_d in ((-0.10, -0.98) if sl != "van" else (-0.35, -1.35, 0.35)):
            qm.face_quad([P(sx_d - 0.012, sgn * (hw + 0.004), 0.40), P(sx_d + 0.012, sgn * (hw + 0.004), 0.40),
                          P(sx_d + 0.012, sgn * (hw + 0.004), belt_z - 0.02), P(sx_d - 0.012, sgn * (hw + 0.004), belt_z - 0.02)],
                         "CarArchDarkDE", inside=inside_at(sx_d, 0.6))
        # dark wheel-arch flares around both wheels (proud trapezoid quads)
        for sx_w in (-wheelbase, wheelbase):
            qm.face_quad([P(sx_w - 0.44, sgn * (hw + 0.006), 0.30), P(sx_w - 0.38, sgn * (hw + 0.006), 0.66),
                          P(sx_w + 0.38, sgn * (hw + 0.006), 0.66), P(sx_w + 0.44, sgn * (hw + 0.006), 0.30)],
                         "CarArchDarkDE", inside=inside_at(sx_w, 0.5))
    # Roof rails for wagon/van
    if sl in ("wagon", "van"):
        for sgn in (-1.0, 1.0):
            qm.box(origin, fwd, left, 0.5 * (r_x0 + r_x1), sgn * (cab_w_top - 0.16), roof_z + 0.012, roof_z + 0.055,
                   abs(r_x1 - r_x0) * 0.86, 0.045, "DarkMetalFrameDE", skip_bottom=False)
    # Cycle 9: headrest/seat-top silhouettes visible through rear & side glass (interior depth hint)
    for sy_h in (-1.0, 1.0):
        hx_r = rw_top_x + (ws_top_x - rw_top_x) * 0.24
        qm.face_quad([P(hx_r, sy_h * 0.34 - 0.13, belt_z + 0.06), P(hx_r, sy_h * 0.34 + 0.13, belt_z + 0.06),
                      P(hx_r - 0.03, sy_h * 0.34 + 0.11, belt_z + 0.42), P(hx_r - 0.03, sy_h * 0.34 - 0.11, belt_z + 0.42)],
                     "CarArchDarkDE", inside=P(0.5 * (rw_top_x + ws_top_x), 0.0, belt_z + 0.05))
    # ---------------- 4) Wheels (shared-vert) + alloy hub caps ----------------
    for sx in (-wheelbase, wheelbase):
        for sgn in (-1.0, 1.0):
            cxw = wx + ax_x * sx + lx_x * sgn * (hw - ww * 0.5 - 0.02)
            czw = wz + ax_z * sx + lx_z * sgn * (hw - ww * 0.5 - 0.02)
            add_horiz_wheel(scene, cxw, by + wheel_r, czw, lx_x, lx_z, wheel_r, ww, "CarTireDE", segs=8)
            # hub cap / alloy disc on the visible outer wheel face (CarRimDE, 8-gon fan)
            c_hub = P(sx, sgn * (hw - 0.015), wheel_r + 0.004)
            lc_hub = scene.to_local(*c_hub)
            vc_hub = scene.mesh.add_vert(*lc_hub)
            rim_ring = []
            for kr in range(6):
                ang = math.tau * kr / 6.0
                pr = (c_hub[0] + ax_x * math.cos(ang) * wheel_r * 0.56 + lx_x * sgn * 0.004,
                      c_hub[1] + math.sin(ang) * wheel_r * 0.56,
                      c_hub[2] + ax_z * math.cos(ang) * wheel_r * 0.56 + lx_z * sgn * 0.004)
                rim_ring.append(scene.mesh.add_vert(*scene.to_local(*pr)))
            for kr in range(6):
                jn = (kr + 1) % 6
                scene.mesh.add_face((vc_hub, rim_ring[kr], rim_ring[jn]), "CarRimDE",
                                    uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
    return 1


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat, uv_scale=None):
    """Axis-aligned-in-local oriented box centered at (wx, wy, wz) with yaw rotation around vertical.
    yaw in radians: local +X -> world (cos yaw, -sin yaw)."""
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


def add_flat_ribbon(scene, pts_xz, width, y_lift, mat, edge_mat=None, edge_w=0.0,
                    step=2.0, avoid_asphalt=True, pad_asph=0.10, skirts=True):
    """Grounded flat top ribbon following polyline centerline strictly off GM_ASPHALT.
    Top at ground_y + y_lift; emits optionally edge strips + buried side skirts (skirt 0.55 m)."""
    if len(pts_xz) < 2:
        return 0
    samples = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(seg / step)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    if len(samples) < 2:
        return 0
    hw = width * 0.5
    left, right = [], []
    for idx, (wx, wz) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(len(samples) - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        lx, lz = wx + nx * hw, wz + nz * hw
        rx, rz = wx - nx * hw, wz - nz * hw
        ly = sample_ground_y(scene.fsb, lx, lz) + y_lift
        ry = sample_ground_y(scene.fsb, rx, rz) + y_lift
        left.append((lx, ly, lz))
        right.append((rx, ry, rz))

    def _ok(px, pz):
        if not avoid_asphalt:
            return True
        if is_asphalt(scene.fsb, px, pz):
            return False
        if pad_asph > 0:
            for ox, oz in ((pad_asph, 0), (-pad_asph, 0), (0, pad_asph), (0, -pad_asph)):
                if is_asphalt(scene.fsb, px + ox, pz + oz):
                    return False
        return True

    made = 0
    skirt = 0.55
    for i in range(len(left) - 1):
        if avoid_asphalt:
            if not (_ok(left[i][0], left[i][2]) and _ok(right[i][0], right[i][2]) and
                    _ok(left[i + 1][0], left[i + 1][2]) and _ok(right[i + 1][0], right[i + 1][2])):
                continue
        p0 = scene.to_local(*left[i])
        p1 = scene.to_local(*right[i])
        p2 = scene.to_local(*right[i + 1])
        p3 = scene.to_local(*left[i + 1])
        scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, force_up=True)
        if skirts:
            for a, b in ((left[i], left[i + 1]), (right[i + 1], right[i])):
                la = scene.to_local(*a)
                lb = scene.to_local(*b)
                la_b = (la[0], la[1], la[2] - skirt)
                lb_b = (lb[0], lb[1], lb[2] - skirt)
                scene.mesh.add_quad_auto_uv(la_b, lb_b, lb, la, mat)
        if edge_mat and edge_w > 0:
            # Inner edge line near road-facing side (left edge)
            for a, b in ((left[i], left[i + 1]),):
                # offset inward by edge_w/2?
                la = scene.to_local(a[0], a[1] + 0.008, a[2])
                lb = scene.to_local(b[0], b[1] + 0.008, b[2])
                dx_, dz_ = b[0] - a[0], b[2] - a[2]
                Lseg = math.hypot(dx_, dz_) or 1.0
                nx_, nz_ = -dz_ / Lseg * edge_w, dx_ / Lseg * edge_w
                la2 = scene.to_local(a[0] + nx_, a[1] + 0.008, a[2] + nz_)
                lb2 = scene.to_local(b[0] + nx_, b[1] + 0.008, b[2] + nz_)
                scene.mesh.add_quad_auto_uv(la, la2, lb2, lb, edge_mat, force_up=True)
        made += 1
    return made


def quad_face(scene, fr, u0, u1, y0, y1, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    la = scene.to_local(*pt(u0, y0))
    lb = scene.to_local(*pt(u1, y0))
    lc = scene.to_local(*pt(u1, y1))
    ld = scene.to_local(*pt(u0, y1))
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * nx + cny * (-nz) >= 0.0:
        pts = (la, lb, lc, ld)
    else:
        pts = (lb, la, ld, lc)
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])


def add_sign_quad(scene, wx, wy, wz, yaw, w, h, mat, backing="DarkMetalFrameDE"):
    """Signboard centered at (wx, wy, wz), facing local +Z-equivalent (normal from -sin/-cos yaw).
    Emitted with exact 0..1 UVs so the PIL sign texture maps once; includes dark frame backing."""
    rad = math.radians(yaw) if False else float(yaw)
    # Tangent along sign width: local +X -> world (cos yaw, -sin yaw); normal faces world (sin yaw, cos yaw)? 
    # Use outward normal = (sin(rad), cos(rad)) for yaw=0 facing +Z(south)... keep consistent with add_oriented_bar.
    tx, tz = math.cos(rad), -math.sin(rad)
    nx_, nz_ = math.sin(rad), math.cos(rad)
    hw, hh = w * 0.5, h * 0.5
    # Front face at +0.05m normal offset
    def pt(su, sv, off):
        return (wx + tx * su + nx_ * off, wy + sv, wz + tz * su + nz_ * off)
    front = [pt(-hw, -hh, 0.05), pt(hw, -hh, 0.05), pt(hw, hh, 0.05), pt(-hw, hh, 0.05)]
    la, lb, lc, ld = [scene.to_local(*p) for p in front]
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    # outward normal in local coords: world normal (nx_, 0, nz_) -> local (nx_, -nz_, 0)
    loc_nx, loc_ny = nx_, -nz_
    if cnx * loc_nx + cny * loc_ny >= 0.0:
        pts = (la, lb, lc, ld)
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    else:
        pts = (lb, la, ld, lc)
        uvs = [(1, 0), (0, 0), (0, 1), (1, 1)]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)
    # Back face at -0.05 with same 0..1 UVs (readable from both sides)
    back = [pt(-hw, -hh, -0.05), pt(hw, -hh, -0.05), pt(hw, hh, -0.05), pt(-hw, hh, -0.05)]
    lb2, la2, ld2, lc2 = [scene.to_local(*q) for q in back]
    bp = (la2, lb2, lc2, ld2) if (cnx * loc_nx + cny * loc_ny < 0.0) else (lb2, la2, ld2, lc2)
    buvs = [(0, 0), (1, 0), (1, 1), (0, 1)] if (cnx * loc_nx + cny * loc_ny < 0.0) else [(1, 0), (0, 0), (0, 1), (1, 1)]
    bidx = [scene.mesh.add_vert(*q) for q in bp]
    scene.mesh.add_face(bidx, mat, uvs=buvs, smooth=False)
    # Backing box (thin, between the two faces)
    add_oriented_bar(scene, wx, wy, wz, rad, w + 0.08, 0.07, h + 0.08, backing)


def add_eave_gutter(scene, fr, eave_y):
    """Cycle 10: zinc eaves gutter along a pitched-roof eave: outer lip face (GalvSteelDE) proud
    of the mapkit fascia box (d 0.26..0.36, y eave-0.18..eave-0.03) + dark open channel top
    (upward quad), 8 verts total, welded into the roof overhang."""
    L = fr["L"]
    u0, u1 = -0.26, L + 0.26
    # outer lip face (vertical, GalvSteelDE) hanging 2 cm proud of the roof fascia overhang
    quad_face(scene, fr, u0, u1, eave_y - 0.205, eave_y - 0.020, 0.378, "GalvSteelDE")
    # dark open channel top quad (upward) from outer lip back toward the roof slope
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def P(uu, yy, dd):
        return (p0x + ux * uu + nx * dd, yy, p0z + uz * uu + nz * dd)

    pts = [P(u0, eave_y - 0.022, 0.305), P(u0, eave_y - 0.022, 0.378),
           P(u1, eave_y - 0.022, 0.378), P(u1, eave_y - 0.022, 0.305)]
    la, lb, lc, ld = [scene.to_local(*q) for q in pts]
    scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "DarkMetalFrameDE", force_up=True)


def add_sloped_awning(scene, fr, u0, u1, y_wall_top, y_front, depth_front=0.80, valance=0.28,
                      mat="ShopRedAwningDE"):
    """Cycle 12: complete fabric shop awning with returns: sloped top (2-sided), hanging front
    valance (2-sided), triangular end cheeks and two galvanized wall-to-front support arms."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    d_wall = 0.08

    def PT(uu, yy, dd):
        return (p0x + ux * uu + nx * dd, yy, p0z + uz * uu + nz * dd)

    def add_q(p_list):
        lq = [scene.to_local(*p) for p in p_list]
        scene.mesh.add_quad_auto_uv(lq[0], lq[1], lq[2], lq[3], mat)
        scene.mesh.add_quad_auto_uv(lq[3], lq[2], lq[1], lq[0], mat)

    # sloped top fabric + underside
    add_q([PT(u0, y_wall_top, d_wall), PT(u1, y_wall_top, d_wall),
           PT(u1, y_front, depth_front), PT(u0, y_front, depth_front)])
    # hanging front valance
    yv = y_front - valance
    add_q([PT(u0, yv, depth_front), PT(u1, yv, depth_front),
           PT(u1, y_front, depth_front), PT(u0, y_front, depth_front)])
    # triangular end cheeks closing the gap to the wall
    for ue_, sgn_ in ((u0, -1.0), (u1, 1.0)):
        tri_pts = [PT(ue_, y_wall_top, d_wall), PT(ue_, y_front, depth_front), PT(ue_, y_front - 0.02, d_wall)]
        lt = [scene.to_local(*q) for q in tri_pts]
        i0, i1, i2 = [scene.mesh.add_vert(*q) for q in lt]
        scene.mesh.add_face((i0, i1, i2), mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)
        scene.mesh.add_face((i0, i2, i1), mat, uvs=[(0.0, 0.0), (0.5, 1.0), (1.0, 0.0)], smooth=False)
    # galvanized support arms from wall below the awning to the front corners
    for ue_ in (u0 + 0.10, u1 - 0.10):
        wa = PT(ue_, y_wall_top - 0.58, 0.06)
        wb = PT(ue_, y_front - 0.01, depth_front - 0.04)
        add_wire_segment(scene, wa[0], wa[1], wa[2], wb[0], wb[1], wb[2], "GalvSteelDE", thick=0.022)


def _roof_ridge_world(bh, roof):
    """Exact mapkit ridge endpoints (r0, r1, y_r, short_span) for 4-edge gable/hip roofs."""
    try:
        if len(bh.footprint) != 4:
            return None
        f = [bh.faces[str(i)] for i in range(4)]
        L = [float(fr["L"]) for fr in f]
        fp = bh.footprint
        if roof == "gable":
            if L[0] >= L[1]:
                fr0 = f[0]
                m1 = (0.5 * (fp[1][0] + fp[2][0]), 0.5 * (fp[1][1] + fp[2][1]))
                m3 = (0.5 * (fp[3][0] + fp[0][0]), 0.5 * (fp[3][1] + fp[0][1]))
                r0 = (m3[0] - fr0["ux"] * 0.05, m3[1] - fr0["uz"] * 0.05)
                r1 = (m1[0] + fr0["ux"] * 0.05, m1[1] + fr0["uz"] * 0.05)
                short = L[1]
            else:
                r0 = (0.5 * (fp[0][0] + fp[1][0]), 0.5 * (fp[0][1] + fp[1][1]))
                r1 = (0.5 * (fp[2][0] + fp[3][0]), 0.5 * (fp[2][1] + fp[3][1]))
                short = L[0]
        elif roof == "hip":
            pts_w = []
            for i in range(4):
                fr = f[i]; fprev = f[(i - 1) % 4]
                px, pz = fr["p0"]
                pts_w.append((px + (fr["nx"] + fprev["nx"]) * 0.32, pz + (fr["nz"] + fprev["nz"]) * 0.32))
            cx = 0.25 * sum(p[0] for p in pts_w)
            cz = 0.25 * sum(p[1] for p in pts_w)
            half_r = max(0.0, (max(L[0], L[1]) * 0.5 - min(L[0], L[1]) * 0.5 + 0.4))
            if L[0] >= L[1]:
                fr0 = f[0]
                r0 = (cx - fr0["ux"] * half_r, cz - fr0["uz"] * half_r)
                r1 = (cx + fr0["ux"] * half_r, cz + fr0["uz"] * half_r)
            else:
                fr1 = f[1]
                r0 = (cx - fr1["ux"] * half_r, cz - fr1["uz"] * half_r)
                r1 = (cx + fr1["ux"] * half_r, cz + fr1["uz"] * half_r)
            short = min(L[0], L[1])
        else:
            return None
        return (r0, r1, bh.eave_y + bh.roof_h, short)
    except Exception:
        return None


def add_ridge_cap(scene, r0, r1, y_r, short_span, roof_h, mat="RoofClaySolidDE", half_w=0.42):
    """Cycle 12: folded Firstziegel ridge cap: two slope quads meeting on a raised centre line
    and widening down onto the roof slope planes (8 verts per house)."""
    dx, dz = r1[0] - r0[0], r1[1] - r0[1]
    L = math.hypot(dx, dz)
    if L < 2.2:
        return 0
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    rise = roof_h / max(1.0, 0.5 * short_span + 0.32)
    y_edge = y_r - half_w * rise - 0.02
    y_ap = y_r + 0.075
    for sgn in (1.0, -1.0):
        w_pts = [
            (r0[0], y_ap, r0[1]), (r1[0], y_ap, r1[1]),
            (r1[0] + nx * sgn * half_w, y_edge, r1[1] + nz * sgn * half_w),
            (r0[0] + nx * sgn * half_w, y_edge, r0[1] + nz * sgn * half_w),
        ]
        lq = [scene.to_local(*q) for q in w_pts]
        scene.mesh.add_quad_auto_uv(lq[0], lq[1], lq[2], lq[3], mat, uv_scale=1.0, force_up=True)
    return 1


def emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="framed", shutters=None):
    """Crisp German window emitters:
    - 'simple'  : white frame plate + dark THA7 glass pane (8 verts)
    - 'framed'  : + projecting 3D sill (12 verts)
    - 'casement': + centre white mullion + transom (20 verts)
    - 'reveal'  : Cycle 7 full 3D recess: 4-strip proud casing ring, 4 shaded reveal jambs (incl.
                  bottom) sloping back to a recessed THA7 glass pane, side casement bars + centre
                  mullion/transom sitting inside the reveal + projecting sill (56-60 verts);
                  optional flanking louvred shutters (2 plates + slat lines = +16 verts)
    - 'deep'    : full 3D Gewaende surround (proud casing + 4 shaded reveal jambs + mullion/transom
                  + projecting sill, 40 verts)
    - 'deep2'   : same as deep with multi-leaf mullions (44 verts, wide apartment windows)"""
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
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])], smooth=False)

    def jamb(u_a, u_b, y_a, y_b, d_out, d_in, mat):
        """Reveal jamb quad connecting outer aperture (at d_out) to inner aperture (at d_in).
        Oriented toward the window centre line (visible from outside)."""
        pa = scene.to_local(*pt(u_a, y_a, d_out))
        pb = scene.to_local(*pt(u_b, y_b, d_out))
        pc = scene.to_local(*pt(u_b, y_b, d_in))
        pd = scene.to_local(*pt(u_a, y_a, d_in))
        # cavity target point slightly inside/outward of window centre
        tc = scene.to_local(*pt(uc, 0.5 * (y0 + y1), 0.5 * (d_out + d_in)))
        ca = ((pa[0] + pb[0] + pc[0] + pd[0]) * 0.25, (pa[1] + pb[1] + pc[1] + pd[1]) * 0.25,
              (pa[2] + pb[2] + pc[2] + pd[2]) * 0.25)
        e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
        e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        # want normal pointing toward (cavity centre + outward slightly) => use tc + outward normal
        tx, ty, tz = tc[0] + nx * 0.2, tc[1], tc[2] + (-nz) * 0.2
        if cnx * (tx - ca[0]) + cny * (ty - ca[1]) + cnz * (tz - ca[2]) >= 0.0:
            pts = (pa, pb, pc, pd)
        else:
            pts = (pb, pa, pd, pc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (0.5, 0.0), (0.5, 0.6), (0.0, 0.6)], smooth=False)

    if style in ("deep", "deep2", "reveal"):
        # Cycle 6 FIX: the proud outer casing is a RING of 4 strips around an open aperture
        # (Cycle 5 emitted one solid plate that occluded the recessed glass + jambs!).
        is_rev = (style == "reveal")
        if is_rev:
            ow, o_in, d_case, d_glass = 0.105, 0.022, 0.076, 0.016
            case_mat = frame_mat
        else:
            ow, o_in, d_case, d_glass = 0.125, 0.032, 0.088, 0.014
            case_mat = "PlasterWhiteDE"
        # 4-strip casing ring (top / bottom / left / right)
        quad(u0 - ow, u1 + ow, y1 + o_in, y1 + ow + 0.02, d_case, case_mat)
        quad(u0 - ow, u1 + ow, y0 - ow - 0.01, y0 - o_in, d_case, case_mat)
        quad(u0 - ow, u0 - o_in, y0 - o_in, y1 + o_in, d_case, case_mat)
        quad(u1 + o_in, u1 + ow, y0 - o_in, y1 + o_in, d_case, case_mat)
        # Shaded reveal jambs sloping from the outer aperture rim back to the recessed glass edges
        rev_mat = "WindowRevealShadeDE"

        def jamb2(oa, ob, ia, ib):
            pa = scene.to_local(*pt(*oa)); pb = scene.to_local(*pt(*ob))
            pc = scene.to_local(*pt(*ib)); pd = scene.to_local(*pt(*ia))
            tc = scene.to_local(*pt(uc, 0.5 * (y0 + y1), 0.5 * (d_case + d_glass)))
            ca = tuple((pa[k] + pb[k] + pc[k] + pd[k]) * 0.25 for k in range(3))
            tx_, ty_, tz_ = tc[0] + nx * 0.28, tc[1], tc[2] + (-nz) * 0.28
            e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
            e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
            cnx = e1[1] * e2[2] - e1[2] * e2[1]
            cny = e1[2] * e2[0] - e1[0] * e2[2]
            cnz = e1[0] * e2[1] - e1[1] * e2[0]
            if cnx * (tx_ - ca[0]) + cny * (ty_ - ca[1]) + cnz * (tz_ - ca[2]) >= 0.0:
                pts = (pa, pb, pc, pd)
            else:
                pts = (pb, pa, pd, pc)
            idxs = [scene.mesh.add_vert(*p) for p in pts]
            scene.mesh.add_face(idxs, rev_mat, uvs=[(0.0, 0.0), (0.5, 0.0), (0.5, 0.6), (0.0, 0.6)], smooth=False)

        # left / right / lintel / bottom sill-reveal jambs (Cycle 7: full 4-sided shaded reveal)
        jamb2((u0 - o_in, y0 - o_in, d_case), (u0 - o_in, y1 + o_in, d_case), (u0, y0, d_glass), (u0, y1, d_glass))
        jamb2((u1 + o_in, y0 - o_in, d_case), (u1 + o_in, y1 + o_in, d_case), (u1, y0, d_glass), (u1, y1, d_glass))
        jamb2((u0 - o_in, y1 + o_in, d_case), (u1 + o_in, y1 + o_in, d_case), (u0, y1, d_glass), (u1, y1, d_glass))
        jamb2((u0 - o_in, y0 - o_in, d_case), (u1 + o_in, y0 - o_in, d_case), (u0, y0, d_glass), (u1, y0, d_glass))
        # Recessed reflective glass pane
        quad(u0, u1, y0, y1, d_glass, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
        # 3D mullions + transom sitting proud of the glass (inside the reveal)
        d_bar = d_glass + 0.026
        # side casement frame bars on every style (Cycle 7: budget reveal now fully framed)
        quad(u0, u0 + 0.046, y0, y1, d_bar, frame_mat)
        quad(u1 - 0.046, u1, y0, y1, d_bar, frame_mat)
        if style == "deep2":
            if ww >= 1.72:
                nmul = 3 if ww < 2.35 else 4
            elif ww >= 1.12:
                nmul = 2
            else:
                nmul = 1
            for k_m in range(1, nmul + 1):
                um_ = u0 + (u1 - u0) * k_m / float(nmul + 1)
                quad(um_ - 0.030, um_ + 0.030, y0, y1, d_bar, frame_mat)
        else:
            quad(uc - 0.030, uc + 0.030, y0, y1, d_bar, frame_mat)
        if (not is_rev) or wh > 1.26:
            quad(u0, u1, y0 + wh * 0.48, y0 + wh * 0.48 + 0.044, d_bar + 0.004, frame_mat)
        # Projecting 3D stone sill beyond casing
        quad(u0 - ow - 0.052, u1 + ow + 0.052, y0 - ow - 0.085, y0 - ow - 0.008, 0.150, frame_mat)
        # Optional flanking louvred shutters (proud of casing, single slat line each = 16 verts)
        if shutters:
            sw_ = max(0.30, min(0.46, ww * 0.42))
            for sgn in (-1.0, 1.0):
                if sgn < 0.0:
                    su0, su1 = u0 - ow - sw_ - 0.02, u0 - ow - 0.015
                else:
                    su0, su1 = u1 + ow + 0.015, u1 + ow + sw_ + 0.02
                quad(su0, su1, y0 - 0.03, y1 + 0.03, 0.062, shutters)
                ys_ = y0 + (y1 - y0) * 0.50
                quad(su0 + 0.025, su1 - 0.025, ys_ - 0.018, ys_ + 0.018, 0.068, "DarkMetalFrameDE")
        return

    if False and style in ("deep", "deep2"):
        # Proud outer Gewaende casing (stone/plaster surround)
        ow = 0.125
        d_case = 0.088
        quad(u0 - ow, u1 + ow, y0 - ow - 0.01, y1 + ow + 0.02, d_case - 0.012, "PlasterWhiteDE")
        # Reveal jambs sloping from outer opening back to the recessed glass
        o_in = 0.028
        d_glass = 0.012
        rev_mat = "WindowRevealShadeDE"
        jamb(u0 - o_in, u0 - o_in, y0 - o_in, y1 + o_in, d_case, d_glass, rev_mat)      # left jamb (vertical)
        jamb(u1 + o_in, u1 + o_in, y0 - o_in, y1 + o_in, d_case, d_glass, rev_mat)      # right jamb
        jamb(u0 - o_in, u1 + o_in, y0 - o_in, y0 - o_in, d_case, d_glass, rev_mat)      # bottom
        jamb(u0 - o_in, u1 + o_in, y1 + o_in, y1 + o_in, d_case, d_glass, rev_mat)      # lintel
        # Recessed glass pane
        quad(u0, u1, y0, y1, d_glass, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
        # 3D mullions + transom sitting proud of the glass (inside the reveal)
        d_bar = d_glass + 0.022
        # side casement frames
        quad(u0, u0 + 0.05, y0, y1, d_bar, frame_mat)
        quad(u1 - 0.05, u1, y0, y1, d_bar, frame_mat)
        if style == "deep2":
            # multi-leaf German casement rhythm scaled to window width
            if ww >= 1.72:
                nmul = 3 if ww < 2.35 else 4
            elif ww >= 1.12:
                nmul = 2
            else:
                nmul = 1
            for k_m in range(1, nmul + 1):
                um_ = u0 + (u1 - u0) * k_m / float(nmul + 1)
                quad(um_ - 0.030, um_ + 0.030, y0, y1, d_bar, frame_mat)
        else:
            quad(uc - 0.032, uc + 0.032, y0, y1, d_bar, frame_mat)
        quad(u0, u1, y0 + wh * 0.48, y0 + wh * 0.48 + 0.045, d_bar + 0.004, frame_mat)
        # Projecting 3D stone sill beyond casing
        quad(u0 - ow - 0.055, u1 + ow + 0.055, y0 - ow - 0.085, y0 - ow - 0.012, 0.165, frame_mat)
        return

    # White proud frame plate (reveals as crisp border around the glass pane)
    fw = 0.095
    quad(u0 - fw, u1 + fw, y0 - 0.075, y1 + 0.075, 0.040, frame_mat)
    # Dark reflective glass pane slightly further proud
    quad(u0, u1, y0, y1, 0.058, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
    if style == "simple":
        return
    # Projecting 3D stone sill
    quad(u0 - fw - 0.05, u1 + fw + 0.05, y0 - 0.125, y0 - 0.075, 0.135, frame_mat)
    if style == "framed":
        return
    # Mullion + transom bars
    um = uc
    quad(um - 0.032, um + 0.032, y0, y1, 0.070, frame_mat)
    if wh > 1.18:
        quad(u0, u1, y0 + wh * 0.48, y0 + wh * 0.48 + 0.048, 0.068, frame_mat)


def bh_edges(bh):
    """Return canonical [(str_index, face_length)] sorted by descending length (dedup str/int keys!)."""
    idxs = sorted({int(k) for k in bh.faces.keys() if str(k).isdigit()})
    return sorted([(str(i), bh.faces[str(i)]["L"]) for i in idxs], key=lambda t: -t[1])


def add_roof_clutter(scene, bh, seed=1, roof="gable", area=100.0, cx=0.0, cz=0.0, w=8.0, d=8.0, roof_h=2.0, eave_y=0.0):
    """Chimney + optional dormer for pitched roofs; HVAC / skylight for flat roofs.
    All pieces overlap roof volume so they are structurally welded (zero levitation)."""
    rng = random.Random(int(seed) + 7)

    if roof in ("gable", "hip"):
        # Brick chimney with cap, base buried into roof slope
        px = cx + rng.uniform(-w * 0.18, w * 0.18)
        pz = cz + rng.uniform(-d * 0.18, d * 0.18)
        base_y = eave_y + roof_h * 0.25
        top_y = eave_y + roof_h + rng.uniform(0.55, 0.95)
        add_world_box(scene, px - 0.36, base_y, pz - 0.36, px + 0.36, top_y, pz + 0.36, "brick_red_de", skip_bottom=False)
        add_world_box(scene, px - 0.44, top_y, pz - 0.44, px + 0.44, top_y + 0.16, pz + 0.44, "plinth_dark_de", skip_bottom=False)
    elif roof == "flat":
        if area >= 70.0:
            n_hvac = max(1, min(4, int(area / 260.0)))
            for k in range(n_hvac):
                hx = cx + rng.uniform(-w * 0.26, w * 0.26)
                hz = cz + rng.uniform(-d * 0.26, d * 0.26)
                ww = rng.uniform(1.0, 1.9)
                dd = rng.uniform(0.8, 1.4)
                hh = rng.uniform(0.65, 1.15)
                base_y = eave_y + 0.10
                add_world_box(scene, hx - ww * 0.5, base_y, hz - dd * 0.5, hx + ww * 0.5, base_y + hh, hz + dd * 0.5,
                              "GalvSteelDE", skip_bottom=False)
                add_world_box(scene, hx - ww * 0.42, base_y + hh, hz - dd * 0.42, hx + ww * 0.42, base_y + hh + 0.10,
                              hz + dd * 0.42, "DarkMetalFrameDE", skip_bottom=False)


def _face_slope_depth(bh, fr):
    """Perpendicular depth from face `fr` inward across the footprint (for gable roof slope calc)."""
    nx, nz = fr["nx"], fr["nz"]
    mx = fr["p0"][0] + fr["ux"] * fr["L"] * 0.5
    mz = fr["p0"][1] + fr["uz"] * fr["L"] * 0.5
    dmax = 0.0
    for pt_p in bh.footprint:
        d = (float(pt_p[0]) - mx) * (-nx) + (float(pt_p[1]) - mz) * (-nz)
        if d > dmax:
            dmax = d
    return dmax


def add_roof_dormer(scene, bh, fr, uc, dmax, wall_mat="PlasterCreamBrightDE", frame_mat="WhiteFrameDE"):
    """Compact German roof dormer welded into a gable roof slope: plaster cheek box,
    white frame + THA7 glass front pane, and dark slate cap overhanging the box."""
    roof_h = float(getattr(bh, "roof_h", 2.0) or 2.0)
    if roof_h < 1.35 or dmax < 5.4:
        return False
    L = fr["L"]
    uc = max(0.95, min(L - 0.95, uc))
    d_front = dmax * 0.26
    if d_front + 0.95 >= dmax * 0.48:
        return False
    roof_y = bh.eave_y + roof_h * 0.52
    y_c = roof_y + 0.12
    dw = 1.28
    dz = 0.95
    d_center = d_front + dz * 0.5
    yaw_f = math.atan2(-fr["uz"], fr["ux"])
    fx = fr["p0"][0] + fr["ux"] * uc
    fz = fr["p0"][1] + fr["uz"] * uc
    wx_c = fx - fr["nx"] * d_center
    wz_c = fz - fr["nz"] * d_center
    # Dormer cheek/front box (welded into roof slope)
    add_oriented_bar(scene, wx_c, y_c, wz_c, yaw_f, dw, dz, 0.96, wall_mat)
    # Projecting front face: white frame plate + glass pane (negative offset = inward from eave plane)
    d_fr = -d_front + 0.03
    d_gl = -d_front + 0.052
    quad_face(scene, fr, uc - dw * 0.40, uc + dw * 0.40, y_c - 0.36, y_c + 0.34, d_fr, frame_mat)
    quad_face(scene, fr, uc - dw * 0.31, uc + dw * 0.31, y_c - 0.30, y_c + 0.27, d_gl, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
    quad_face(scene, fr, uc - 0.035, uc + 0.035, y_c - 0.30, y_c + 0.27, d_gl + 0.015, frame_mat)
    # Overhanging slate cap
    add_oriented_bar(scene, wx_c, y_c + 0.50, wz_c, yaw_f, dw + 0.26, dz + 0.22, 0.11, "plinth_dark_de")
    return True


# ---------------------------------------------------------------------------
# Building typology helpers
# ---------------------------------------------------------------------------
def _effective_spec(bld):
    """Derive realistic height/floors/roof from OSM metadata + Fasanenhof building typology."""
    nm = (bld.get("name") or "").lower()
    shop = (bld.get("shop_name") or "").lower()
    btype = (bld.get("building_type") or "").lower()
    rshape = (bld.get("roof_shape") or "").lower()
    area = float(bld.get("area_m2") or 100.0)
    h_gt = float(bld.get("height_m") or 10.65)
    levels = bld.get("levels")

    is_garage = btype in ("garages", "garage", "shed", "hut", "carport")
    is_kita = "kindertages" in nm or btype == "kindergarten"
    is_schule = "schule" in nm or btype == "school"
    is_lidl = "lidl" in nm or "lidl" in shop
    is_berghof = "berghof" in nm or btype == "hotel"
    is_kiosk = "kiosk" in nm or "kiosk" in shop
    is_schlemmer = "schlemmer" in nm or "schlemmer" in shop
    is_commercial = btype == "commercial" or area >= 1000.0
    is_office = btype == "office"
    is_tower = h_gt >= 20.0 or (levels is not None and float(levels) >= 6.0)

    # Wall material: bright Fasanenhof plaster by default, brick/sand for commercial / school
    if is_garage:
        wall = "plaster_grey_de" if (int(abs(bld.get("cx", 0.0) * 3)) % 2 == 0) else "concrete_conc"
    elif is_schule:
        wall = "brick_sand_de"
    elif is_kita:
        wall = "PlasterCreamBrightDE"
    elif is_lidl:
        wall = "PlasterWhiteDE"
    elif is_berghof:
        wall = "PlasterCreamBrightDE"
    elif is_kiosk:
        wall = "PlasterButterDE"
    elif is_schlemmer:
        wall = "PlasterCreamBrightDE"
    elif is_commercial:
        wall = ["concrete_conc", "plaster_grey_de", "PlasterWhiteDE", "brick_sand_de"][
            int(abs(bld.get("cx", 0.0) * 1.7)) % 4]
    elif is_tower:
        wall = ["PlasterWhiteDE", "PlasterCreamBrightDE", "plaster_grey_de", "PlasterCreamBrightDE"][
            int(abs(bld.get("cx", 0.0) * 2.3)) % 4]
    elif (bld.get("building_material") or "").lower().find("brick") >= 0:
        wall = "brick_sand_de"
    else:
        idx = int(abs((bld.get("cx", 0.0) * 7.3 + bld.get("cz", 0.0) * 3.1)))
        wall = BRIGHT_WALLS[idx % len(BRIGHT_WALLS)] if idx % 9 != 0 else BRICK_WALLS[idx % len(BRICK_WALLS)]

    # Roof shape & height
    if is_garage:
        roof = "flat"
        roof_mat = "concrete_conc"
        floors = 1
        floor_h = max(2.35, min(3.0, h_gt - 0.45))
        plinth_h = 0.45
    elif is_tower:
        roof = "flat"
        roof_mat = "RoofMembraneDarkDE" if int(abs(bld.get("cz", 0.0))) % 2 == 0 else "roof_slate_de"
        floors = max(6, min(9, int(round(h_gt / 3.35))))
        floor_h = max(2.75, (h_gt - 0.65 - 0.55) / floors)
        plinth_h = 0.65
    elif is_lidl:
        roof = "gable"
        roof_mat = "roof_metal_de"
        floors = 1
        floor_h = max(3.0, h_gt - 0.55 - 1.3)
        plinth_h = 0.55
    elif is_berghof:
        roof = "hip"
        roof_mat = "roof_clay_de"
        plinth_h = 0.65
        env = 2.7
        floor_h = 3.05
        floors = max(2, int(round((h_gt - plinth_h - env) / floor_h)))
        floor_h = (h_gt - plinth_h - env) / max(1, floors)
    elif is_kiosk:
        roof = "flat"
        roof_mat = "roof_metal_de"
        floors = 1
        floor_h = max(2.65, min(3.15, h_gt - 0.55 - 0.55)) if h_gt < 5.0 else 2.95
        plinth_h = 0.45
    elif is_schlemmer:
        roof = "gable"
        roof_mat = "roof_clay_de"
        floors = 1
        floor_h = max(2.9, min(3.35, h_gt - 0.65 - 1.9)) if h_gt < 6.5 else 3.05
        plinth_h = 0.55
    elif is_schule:
        roof = "flat"
        roof_mat = "RoofMembraneDarkDE"
        floors = max(1, min(3, int(round((h_gt - 0.65 - 0.55) / 3.2))))
        floor_h = max(2.8, (h_gt - 0.65 - 0.55) / floors)
        plinth_h = 0.65
    elif is_kita:
        roof = "flat"
        roof_mat = "roof_metal_de"
        floors = max(1, min(3, int(round((h_gt - 0.65 - 0.55) / 3.1))))
        floor_h = max(2.8, (h_gt - 0.65 - 0.55) / floors)
        plinth_h = 0.60
    elif is_commercial:
        roof = "flat"
        roof_mat = ["roof_metal_de", "RoofMembraneDarkDE", "roof_slate_de"][int(abs(bld.get("cx", 0.0))) % 3]
        floors = max(1, min(3, int(round(h_gt / 3.6))))
        floor_h = max(3.0, (h_gt - 0.65 - 0.55) / floors)
        plinth_h = 0.60
    elif is_office:
        roof = "flat" if rshape == "flat" or h_gt > 7 else "gable"
        roof_mat = "roof_metal_de" if roof == "flat" else "roof_slate_de"
        floors = max(1, min(3, int(round(h_gt / 3.1))))
        floor_h = max(2.7, (h_gt - 0.65 - (0.55 if roof == "flat" else 1.8)) / floors)
        plinth_h = 0.55
    else:
        # Residential houses, terraces, apartments, detached
        if h_gt <= 4.0:
            roof = "flat"
            roof_mat = "concrete_conc"
            floors = 1
            floor_h = max(2.4, h_gt - 0.9)
            plinth_h = 0.40
        elif "flat" in rshape or (h_gt >= 12.5 and area >= 180.0):
            roof = "flat"
            roof_mat = ["RoofMembraneDarkDE", "roof_slate_de", "roof_metal_de"][int(abs(bld.get("cz", 0.0))) % 3]
            # Cycle 5: 7.0 m flat-roofed Fasanenhof Zeilenbau slabs are 2 full storeys (was wrongly 3 x 2.65)
            floors = max(2, min(6, int(round((h_gt - 1.2) / 3.05))))
            floor_h = max(2.65, (h_gt - 0.65 - 0.55) / floors)
            plinth_h = 0.65
        else:
            # pitched German house / terrace / apartment slab with gable or hip roof
            if "hip" in rshape:
                roof = "hip"
            else:
                roof = "gable" if int(abs(bld.get("cx", 0.0) * 13.0)) % 7 != 0 else "hip"
            roof_mat = "roof_clay_de" if int(abs(bld.get("cx", 0.0) * 5.0)) % 5 != 0 else "roof_slate_de"
            roof_add = min(3.1, max(1.5, min(12.0, area / 28.0) * 0.24))
            plinth_h = 0.65 if h_gt > 8.5 else 0.45
            if h_gt <= 7.4:
                floors = max(1, min(2, int(round((h_gt - plinth_h - roof_add) / 2.85))))
                floor_h = max(2.55, (h_gt - plinth_h - roof_add) / max(1, floors))
            else:
                floors = max(2, min(5, int(round((h_gt - plinth_h - roof_add) / 2.95))))
                floor_h = max(2.6, (h_gt - plinth_h - roof_add) / max(1, floors))
    return {
        "wall": wall, "roof": roof, "roof_mat": roof_mat, "floors": floors, "floor_h": floor_h,
        "plinth_h": plinth_h, "is_garage": is_garage, "is_kita": is_kita, "is_schule": is_schule,
        "is_lidl": is_lidl, "is_berghof": is_berghof, "is_kiosk": is_kiosk, "is_schlemmer": is_schlemmer,
        "is_commercial": is_commercial, "is_tower": is_tower, "h_gt": h_gt, "area": area,
    }


def add_roof_pv_and_mast(scene, bh, fr, roof_h, dmax, rng, area=100.0, roof_kind="gable",
                         p_pv=None, pv_only=False, rows=2, cols=2):
    """Subtle rooftop PV solar array / skylight / TV antenna on pitched roofs welded into the slope.
    Cycle 5: supports secondary-slope PV arrays (pv_only=True, custom rows/cols/p_pv)."""
    if roof_h < 1.25 or dmax < 4.0:
        return
    L_face = fr["L"]
    pv_prob = 0.72 if p_pv is None else float(p_pv)
    if area >= 78.0 and L_face >= 6.5 and rng.random() < pv_prob:
        # PV array tilted along the roof slope (lying flush +0.05 m above slope)
        frac_u = rng.choice((0.20, 0.32, 0.68, 0.80)) if L_face >= 10.0 else rng.choice((0.26, 0.74))
        uc = L_face * frac_u
        d_slope = dmax * 0.44
        slope_ang = math.atan2(roof_h, dmax * 0.5)
        pw = 1.05
        ph = 1.35
        for r_i in range(rows):
            for c_i in range(cols):
                du = (c_i - (cols - 1) * 0.5) * (pw + 0.06)
                acc_d = d_slope + (r_i - (rows - 1) * 0.5) * 0.78
                acc_d = max(dmax * 0.16, min(dmax * 0.44, acc_d))
                # For gable roof ridge at d = dmax*0.5, eave at d=0: y = eave + roof_h*(d / (dmax*0.5))
                y_sl = bh.eave_y + roof_h * min(1.0, acc_d / max(0.5, dmax * 0.5))
                uc_cur = uc + du
                if uc_cur < 0.55 or uc_cur > L_face - 0.55:
                    continue
                wx = fr["p0"][0] + fr["ux"] * uc_cur - fr["nx"] * acc_d
                wz = fr["p0"][1] + fr["uz"] * uc_cur - fr["nz"] * acc_d
                # corners along u and along slope inward-up
                slope_in_x, slope_in_z = -fr["nx"], -fr["nz"]
                din = ph * math.cos(slope_ang)
                dyin = ph * math.sin(slope_ang)
                p_b_l = (wx - fr["ux"] * pw * 0.5, y_sl + 0.05, wz - fr["uz"] * pw * 0.5)
                p_b_r = (wx + fr["ux"] * pw * 0.5, y_sl + 0.05, wz + fr["uz"] * pw * 0.5)
                p_t_r = (p_b_r[0] + slope_in_x * din, p_b_r[1] + dyin, p_b_r[2] + slope_in_z * din)
                p_t_l = (p_b_l[0] + slope_in_x * din, p_b_l[1] + dyin, p_b_l[2] + slope_in_z * din)
                la, lb, lc, ld = [scene.to_local(*p) for p in (p_b_l, p_b_r, p_t_r, p_t_l)]
                scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "PVPanelDarkDE", force_up=True)
    elif (not pv_only) and area >= 60.0 and L_face >= 5.5 and rng.random() < 0.45:
        # Small flat skylight window near ridge
        uc = L_face * rng.choice((0.30, 0.50, 0.70))
        acc_d = dmax * 0.38
        y_sl = bh.eave_y + roof_h * min(0.95, acc_d / max(0.5, dmax * 0.5))
        wx = fr["p0"][0] + fr["ux"] * uc - fr["nx"] * acc_d
        wz = fr["p0"][1] + fr["uz"] * uc - fr["nz"] * acc_d
        yaw_f = math.atan2(-fr["uz"], fr["ux"])
        # thin dark frame + glass bar
        add_oriented_bar(scene, wx, y_sl + 0.10, wz, yaw_f, 1.10, 1.05, 0.08, "DarkMetalFrameDE")
        add_oriented_bar(scene, wx - fr["nx"] * 0.02, y_sl + 0.145, wz - fr["nz"] * 0.02, yaw_f, 0.92, 0.88, 0.04, "THA7WindowAtlasDE")
    # Slender TV antenna mast on ~28% of larger roofs
    if (not pv_only) and area >= 110.0 and roof_kind in ("gable", "hip") and rng.random() < 0.28:
        uc = L_face * rng.uniform(0.32, 0.68)
        acc_d = dmax * 0.44
        y_sl = bh.eave_y + roof_h * min(0.95, acc_d / max(0.5, dmax * 0.5))
        wx = fr["p0"][0] + fr["ux"] * uc - fr["nx"] * acc_d
        wz = fr["p0"][1] + fr["uz"] * uc - fr["nz"] * acc_d
        top_y = y_sl + 2.15
        # Mast pole (buried into roof by 0.35 m)
        add_world_cyl(scene, wx, wz, y_sl - 0.35, top_y, 0.022, "GalvSteelDE", segs=5, cap_top=True)
        # 3-element Yagi cross boom + horizontal elements
        yaw_f = math.atan2(-fr["uz"], fr["ux"])
        add_oriented_bar(scene, wx, top_y - 0.16, wz, yaw_f, 1.15, 0.025, 0.025, "GalvSteelDE")
        for k, off in enumerate((-0.45, 0.0, 0.45)):
            ex = wx + math.cos(yaw_f) * off
            ez = wz - math.sin(yaw_f) * off
            add_oriented_bar(scene, ex, top_y - 0.16, ez, yaw_f + math.pi * 0.5, 0.62 - k * 0.08, 0.022, 0.022, "GalvSteelDE")


def add_house_street_details(scene, bh, bld, idx, area, main_fk, second_fk, roof, roof_h, rng, _is_tight_block=False):
    """Residential street-front enrichment: downspouts, entrance canopy with brackets,
    garden gate + front-yard hedge along side/front verge."""
    if bh.floors < 2 and roof == "flat" and area < 55.0:
        return
    faces = bh_edges(bh)
    if not faces:
        return
    # 1) Aluminum/zinc downspouts (Regenrohre) at corners of 2 main faces on thicker houses (>= 65 m2)
    if area >= 65.0 and main_fk is not None:
        fr0 = bh.faces[main_fk]
        for uc_d in (0.16, fr0["L"] - 0.16):
            g_y = bh.ground_y_min
            tx = fr0["p0"][0] + fr0["ux"] * uc_d + fr0["nx"] * 0.105
            tz = fr0["p0"][1] + fr0["uz"] * uc_d + fr0["nz"] * 0.105
            add_world_cyl(scene, tx, tz, g_y - 0.35, bh.eave_y - 0.10, 0.038, "GalvSteelDE", segs=5, cap_top=False)
    # 2) Entrance canopy + supporting brackets on secondary face (entry door is centered there)
    if second_fk is not None and bh.floors >= 2 and area >= 62.0:
        fr2 = bh.faces[second_fk]
        L2 = fr2["L"]
        if L2 >= 5.0:
            u_mid = L2 * 0.5
            yaw_f = math.atan2(-fr2["uz"], fr2["ux"])
            wy_d = bh.plinth_top_y + 2.36
            cx_p = fr2["p0"][0] + fr2["ux"] * u_mid + fr2["nx"] * 0.46
            cz_p = fr2["p0"][1] + fr2["uz"] * u_mid + fr2["nz"] * 0.46
            # Do not protrude onto asphalt
            if is_clear_of_asphalt(scene, cx_p, cz_p, pad=0.55):
                add_oriented_bar(scene, cx_p, wy_d, cz_p, yaw_f, 1.75, 0.92, 0.10, "DarkMetalFrameDE" if idx % 2 else "concrete_conc")
                # Thin diagonal steel/braces under canopy (in the densest tower block, brackets are
                # alternate-only to save verts near the 2.1 MiB ceiling)
                if (not _is_tight_block) or (idx % 2 == 0):
                    for sgn in (-0.68, 0.68):
                        bx = cx_p + math.cos(yaw_f) * sgn
                        bz = cz_p - math.sin(yaw_f) * sgn
                        add_oriented_bar(scene, bx, wy_d + 0.08, bz, yaw_f, 0.06, 0.86, 0.05, "GalvSteelDE")
    # 3) Front-yard hedge strip + garden gate (entrance path) beside the entry face for single/row houses <= 250 m2
    btype = (bld.get("building_type") or "").lower()
    is_house = btype in ("house", "detached", "terrace", "residential", "yes") and 45.0 <= area <= 240.0 and bh.floors <= 4
    if is_house and second_fk is not None:
        fr2 = bh.faces[second_fk]
        L2 = fr2["L"]
        if L2 >= 6.2:
            # Keep strip 1.5 m off wall toward street side
            off_d = 1.55
            u_a, u_b = 0.55, L2 - 0.55
            p_a = (fr2["p0"][0] + fr2["ux"] * u_a + fr2["nx"] * off_d, fr2["p0"][1] + fr2["uz"] * u_a + fr2["nz"] * off_d)
            p_b = (fr2["p0"][0] + fr2["ux"] * u_b + fr2["nx"] * off_d, fr2["p0"][1] + fr2["uz"] * u_b + fr2["nz"] * off_d)
            # Only emit if both ends are off asphalt & reasonably clear
            if (is_clear_of_asphalt(scene, p_a[0], p_a[1], pad=0.75)
                    and is_clear_of_asphalt(scene, p_b[0], p_b[1], pad=0.75)):
                # Garden gate centered on path to entry door
                u_mid = L2 * 0.5
                gate_yaw = math.atan2(-fr2["uz"], fr2["ux"])
                gx = fr2["p0"][0] + fr2["ux"] * u_mid + fr2["nx"] * 1.15
                gz = fr2["p0"][1] + fr2["uz"] * u_mid + fr2["nz"] * 1.15
                if (is_clear_of_asphalt(scene, gx, gz, pad=0.58)
                        and rng.random() < 0.82):
                    # Gate anchored to lowest local ground so piers & leaf sit flush with zero levitation
                    gate_gy = min(sample_ground_y(scene.fsb, gx + ox, gz + oz) for ox in (-0.45, 0.45) for oz in (-0.45, 0.45))
                    add_garden_gate(scene, gx, gz, gate_yaw, gate_gy, width=1.02, height=1.16)
                # Left & right front-yard hedge segments flanking the gate
                gate_hw = 0.85
                if (u_mid - gate_hw - 0.8 > 0.4):
                    hb0 = (u_mid - gate_hw - 1.4, u_mid - gate_hw - 0.2)
                    ha = (fr2["p0"][0] + fr2["ux"] * hb0[0] + fr2["nx"] * off_d, fr2["p0"][1] + fr2["uz"] * hb0[0] + fr2["nz"] * off_d)
                    hb = (fr2["p0"][0] + fr2["ux"] * hb0[1] + fr2["nx"] * off_d, fr2["p0"][1] + fr2["uz"] * hb0[1] + fr2["nz"] * off_d)
                    add_hedge_safe(scene, [ha, hb], height=0.95, width=0.72, seed=9000 + idx * 13, footprints=[])
                if (L2 - gate_hw - u_mid - 0.8 > 0.4) and not _is_tight_block:
                    # Cycle 11: densest blocks (ne1_mid/ne2, sw1b/sw2, ne2_mid/ne5) keep one crisp
                    # front-yard hedge per gate (left side) to recover ~100-250 KiB of headroom
                    hb0 = (u_mid + gate_hw + 0.2, u_mid + gate_hw + 1.4)
                    ha = (fr2["p0"][0] + fr2["ux"] * hb0[0] + fr2["nx"] * off_d, fr2["p0"][1] + fr2["uz"] * hb0[0] + fr2["nz"] * off_d)
                    hb = (fr2["p0"][0] + fr2["ux"] * hb0[1] + fr2["nx"] * off_d, fr2["p0"][1] + fr2["uz"] * hb0[1] + fr2["nz"] * off_d)
                    add_hedge_safe(scene, [ha, hb], height=0.95, width=0.72, seed=9500 + idx * 13, footprints=[])


def add_compact_building(scene, bld, idx, block_id, hero=False):
    """Build a crisp 4-sided mapkit building with true multi-corner footprint, bright plaster walls,
    multi-bay framed windows on ALL facades, entry door, optional balconies/shopfront and roof clutter."""
    raw = bld.get("polygon_world") or []
    fp = fit_footprint_clear(scene, raw, min_area=14.0)
    if fp is None:
        return None
    sp = _effective_spec(bld)
    area = sp["area"]
    h_gt = sp["h_gt"]
    n_edges = len(fp)
    cx, cz = poly_centroid(fp)
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    w_span = max(xs) - min(xs)
    d_span = max(zs) - min(zs)

    # For gable/hip roofs BuildingHandle only supports 4-edge footprints.
    # - Small house/terrace multi-corner polygons: use oriented bounding rect so they keep pitched roofs.
    # - Lidl & Berghof: use oriented rect so their iconic gable/hip roofs & dormers are modelled.
    roof = sp["roof"]
    roof_mat = sp["roof_mat"]
    if n_edges != 4 and roof in ("gable", "hip"):
        small_pitched = (area < 320.0 and not sp["is_commercial"] and not sp["is_tower"]
                         and not sp["is_kita"] and not sp["is_schule"] and not sp["is_berghof"])
        if small_pitched or sp["is_lidl"] or sp["is_berghof"]:
            try:
                rect, _ = kbk.oriented_rect_from_poly([(p[0], p[1]) for p in fp])
                rect_fp = fit_footprint_clear(scene, rect, min_area=14.0)
                if rect_fp is not None:
                    fp = rect_fp
                    n_edges = len(fp)
                    cx, cz = poly_centroid(fp)
                    xs = [p[0] for p in fp]
                    zs = [p[1] for p in fp]
                    w_span = max(xs) - min(xs)
                    d_span = max(zs) - min(zs)
            except Exception:
                pass
        if n_edges != 4:
            roof = "flat"
            roof_mat = "RoofMembraneDarkDE" if sp["is_commercial"] or sp["is_tower"] else "roof_slate_de"

    # Cycle 8: flat-roof buildings emit a parapet outer face +0.14 m outside the footprint;
    # ensure the footprint is strictly clear of GM_ASPHALT by that margin (audit r_cells=1 strict)
    if roof == "flat" and n_edges == 4:
        for fac_p in (1.0, 0.97, 0.94, 0.90, 0.86, 0.82, 0.78, 0.74):
            test_p = fp if fac_p == 1.0 else shrink_toward_centroid(fp, fac_p)
            if footprint_clear_of_asphalt(scene, test_p, pad=0.36, min_area=9.0):
                fp = ensure_ccw(test_p)
                cx, cz = poly_centroid(fp)
                xs = [p[0] for p in fp]
                zs = [p[1] for p in fp]
                w_span = max(xs) - min(xs)
                d_span = max(zs) - min(zs)
                break

    bname = (bld.get("id") or f"b_{idx}").replace("/", "_").replace(" ", "_")[-24:]
    try:
        bh = scene.add_building(
            fp, floors=sp["floors"], floor_h=round(sp["floor_h"], 3), roof=roof,
            roof_mat=roof_mat, wall_mat=sp["wall"], plinth_h=sp["plinth_h"],
            mask=False, collider=True, name=f"{block_id}_{idx:03d}_{bname}",
        )
    except Exception as exc:
        print(f"[KS-078] warn building {bld.get('id')}: {exc}")
        return None

    # -----------------------------------------------------------------------
    # Special hero facade treatments
    # -----------------------------------------------------------------------
    nm_l = (bld.get("name") or "").lower()
    shop_l = (bld.get("shop_name") or "").lower()

    if sp["is_garage"]:
        faces = [k for k, _L in bh_edges(bh)]
        if faces:
            long_fk = max(faces, key=lambda k: bh.faces[k]["L"])
            fr = bh.faces[long_fk]
            if fr["L"] >= 2.4 and bh.floors >= 1:
                u0, u1 = fr["L"] * 0.10, fr["L"] * 0.90
                ya = bh.plinth_top_y + 0.08
                yb = bh.plinth_top_y + min(2.30, bh.floor_h - 0.15)
                quad_face(scene, fr, u0, u1, ya, yb, 0.045, "GarageDoorSteelDE")
        bh.flush_faces_manual = True
        return bh

    faces = [k for k, _L in bh_edges(bh)]
    face_lens = sorted([(k, bh.faces[k]["L"]) for k in faces], key=lambda t: -t[1])
    main_fk = face_lens[0][0] if face_lens else None
    second_fk = face_lens[1][0] if len(face_lens) > 1 else main_fk
    main_len = face_lens[0][1] if face_lens else 0.0

    has_shop = bool(bld.get("shop_name")) or sp["is_lidl"] or sp["is_berghof"] or sp["is_kiosk"] or sp["is_schlemmer"]
    # OSM shop POI signage mapping for key commercial/retail buildings near Ihringshaeuser Str.
    _bid = str(bld.get("id") or "")
    _SHOP_POI_BY_BID = {
        "way/202308370": ("REWE", "rewe"),
        "way/202308358": ("AUTO-CENTER WAHL", "auto"),
        "way/273311598": ("WALDHOFF", "wholesale"),
        "way/154559751": ("JUNITED AUTOGLAS", "autoglas"),
        "way/145473136": ("USCHI'S BLUMENECK", "florist"),
        "way/145180649": ("FRISEURTEAM RIESE", "friseur"),
        "way/273311611": ("ZWEIECK KAROSSERIE", "zweieck"),
        "way/154559765": ("ECKARDT", "eckardt"),
    }
    _shop_poi = _SHOP_POI_BY_BID.get(_bid)
    if _shop_poi is not None:
        has_shop = True
    # Cycle 10: buildings whose bespoke hero builder emits its own storefront/signage (same depths
    # as the generic pass -> z-fighting + duplicated verts) skip the generic shopfront emission.
    _is_big_hall = (str(bld.get("building_type") or "").lower() == "commercial"
                    and float(bld.get("area_m2") or 0.0) >= 600.0)
    _hero_shopfront = (sp["is_lidl"] or sp["is_berghof"] or sp["is_kiosk"] or sp["is_schlemmer"]
                       or (sp["is_kita"] and sp["area"] >= 280.0) or _is_big_hall)
    has_shop_emit = has_shop and not _hero_shopfront
    _small_part = area < 90.0  # tiny OSM building-part polygons should never get landmark detail
    is_landmark = hero or sp["is_tower"] or sp["is_lidl"] or sp["is_berghof"] or sp["is_kiosk"] or sp["is_schlemmer"] or _shop_poi is not None or ((sp["is_kita"] or sp["is_schule"]) and area >= 300.0)

    # Window layout: generous multi-bay on main & secondary faces ("Kassel houses with 3-5 bays")
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    max_fl_win = bh.floors
    # keep apartment towers full height (all floors), cap small houses naturally
    for rank, (fk, L) in enumerate(face_lens):
        fr = bh.faces[fk]
        if L < 3.6:
            continue
        # Heroes with bespoke facades emit their own deep-framed windows / shopfronts
        if sp["is_lidl"] or sp["is_berghof"] or sp["is_kiosk"] or sp["is_schlemmer"] or sp["is_tower"]:
            continue
        if sp["is_kita"] and sp["area"] >= 280.0:
            continue
        if sp["is_schule"] and sp["area"] >= 400.0:
            continue
        is_main = (fk == main_fk)
        is_sec = (fk == second_fk)
        # Bays per face
        if _small_part:
            nb = 1 if L < 7.0 else 2
        elif n_edges > 6:
            # Cycle 10: multi-corner/concave footprints (halls, Kita, L-shaped blocks) previously
            # capped at 2 bays even on 30-170 m faces -> scale bays with face length.
            if area >= 2000.0:
                nb = max(2, min(24, int(round(L / 4.6)))) if L >= 5.4 else 1
            elif area >= 250.0:
                nb = max(2, min(7, int(round(L / 5.4)))) if L >= 5.4 else 1
            else:
                nb = max(2, min(4, int(round(L / 5.4)))) if L >= 5.4 else 1
        elif sp["is_lidl"]:
            bay_target = 5.0 if is_main else 7.0
            nb = max(2, min(7, int(round(L / bay_target))))
        elif is_landmark and is_main:
            nb = max(2, min(5, int(round(L / 4.4))))
        elif is_landmark and is_sec:
            nb = max(2, min(4, int(round(L / 4.8))))
        elif is_main:
            nb = max(1, min(4, int(round(L / 4.8))))
        elif is_sec:
            nb = max(1, min(3, int(round(L / 5.4))))
        else:
            nb = max(1, min(3, int(round(L / 5.0)))) if L >= 8.0 else 1
        u_off = 0.75
        usable = max(0.8, L - 2.0 * u_off)
        ww = min(1.42, usable / nb * 0.52)
        wh = min(1.42, max(0.85, bh.floor_h - 1.18))
        wy_base = 0.88
        start_fl = 1 if (has_shop and (is_main or is_sec) and bh.floors >= 2) else 0
        # For very large commercial halls keep ribbon-like sparse windows only on upper band
        if sp["is_commercial"] and bh.floors == 1:
            # Clerestory ribbon windows near eave
            if L >= 6.0:
                y0c = bh.plinth_top_y + bh.floor_h * 0.62
                y1c = min(bh.eave_y - 0.45, y0c + 1.15)
                if y1c - y0c > 0.6:
                    nseg = max(2, min(6, int(round(L / 5.5))))
                    for b in range(nseg):
                        uc = u_off + usable * (b + 0.5) / nseg
                        emit_window(scene, fr, uc, y0c, min(2.8, usable / nseg * 0.72), y1c - y0c, frame_mat, style="simple")
            continue
        if bh.floors <= start_fl:
            continue
        # Cycle 6: genuine 3D recessed 'reveal' windows (ring casing + shaded jambs + recessed THA7
        # glass + mullion/transom + projecting sill) extended to ALL ordinary houses (main faces and
        # secondary faces on larger houses); small OSM building-parts keep cheap framed/simple.
        bt_l = (bld.get("building_type") or "").lower()
        bt_is_res = bt_l in ("yes", "house", "detached", "terrace", "residential", "apartments", "semidetached_house", "bungalow", "dormitory", "villa", "")
        is_apt = bt_l == "apartments" and bh.floors >= 3
        if is_landmark and is_main:
            wstyle = "deep2" if ww >= 1.05 else "deep"
        elif is_landmark and is_sec:
            wstyle = "deep" if not _small_part else "framed"
        elif is_landmark:
            wstyle = "framed"
        elif is_apt and is_main:
            wstyle = "deep" if (area >= 70.0 and L >= 5.2 and ww >= 0.95) else "reveal"
        elif is_apt and is_sec:
            wstyle = "reveal" if ((area >= 115.0 and L >= 7.2) or (area >= 110.0 and L >= 6.6 and ww >= 0.88)) else "framed"
        elif is_main:
            wstyle = "reveal" if (bt_is_res and area >= 62.0 and ww >= 0.84) else "casement"
        elif is_sec:
            # Cycle 7: recessed reveal windows extended to ordinary side/terrace faces
            wstyle = "reveal" if (bt_is_res and not _small_part and area >= 110.0 and L >= 6.6 and ww >= 0.88) else "framed"
        else:
            # Cycle 7: gable-end / rear ordinary faces get recessed reveals on eligible houses & slabs
            _oth_thr = (185.0, 13.0, 0.92) if block_id == "ne2_mid" else (150.0, 9.0, 0.90)
            if is_apt and bt_is_res and area >= 170.0 and L >= 12.0 and ww >= 0.92:
                wstyle = "reveal"
            elif bt_is_res and bt_l != "apartments" and (not _small_part) and area >= _oth_thr[0] and L >= _oth_thr[1] and ww >= _oth_thr[2]:
                wstyle = "reveal"
            elif bt_is_res and bt_l in ("terrace", "house", "detached", "residential", "yes") and area < 90.0:
                # Cycle 8: small terraces/houses get proper framed rear/gable windows with 3D sills
                wstyle = "framed"
            else:
                wstyle = "simple"
        # Cycle 6: flanking louvred shutters on ~12% of ordinary 2-storey residential main windows
        use_shut = None
        if wstyle == "reveal" and is_main and bt_is_res and (not is_landmark) and bh.floors <= 3 and area >= 78.0:
            if (idx * 7 + int(abs(bld.get("cx", 0.0) * 3.0))) % 10 < 1:
                use_shut = ("BerghofGreenDE" if (idx % 2 == 0) else "BerghofWoodDE")
        for fl in range(start_fl, max_fl_win):
            fl_y0 = bh.plinth_top_y + fl * bh.floor_h
            wy0 = fl_y0 + wy_base
            if wy0 + wh > bh.eave_y - 0.20:
                wy0 = max(fl_y0 + 0.35, bh.eave_y - 0.20 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, style=wstyle, shutters=use_shut)

    # -----------------------------------------------------------------------
    # Shopfronts / signage on hero commercial buildings
    # -----------------------------------------------------------------------
    if has_shop_emit and main_fk is not None:
        fr = bh.faces[main_fk]
        L = fr["L"]
        if L >= 5.0:
            u0, u1 = L * 0.07, L * 0.93
            gy = bh.plinth_top_y
            gh = min(3.05, max(2.15, (bh.eave_y - gy) - 0.30 if bh.floors == 1 else bh.floor_h - 0.35))
            # Glazed storefront band (THA7)
            quad_face(scene, fr, u0, u1, gy + 0.12, gy + gh, 0.05, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
            # Cycle 5: backlit interior depth hints between mullions (warm/cool glow, shelf
            # silhouettes, produce blocks, ceiling light strip) so shopfronts read as living interiors
            n_int = max(2, int(round((u1 - u0) / 3.0)))
            bay_w = (u1 - u0) / n_int
            door_bay = n_int // 2
            glow_mats = ("ShopInteriorWarmDE", "ShopInteriorCoolDE")
            produce_mats = ("ShopProduceGreenDE", "ShopProduceOrangeDE", "ShopProduceRedDE", "ShopProduceBlueDE")
            for kb_i in range(n_int):
                if kb_i == door_bay:
                    continue
                bu0 = u0 + bay_w * kb_i
                bu1 = bu0 + bay_w
                gi0, gi1 = bu0 + 0.26, bu1 - 0.26
                if gi1 - gi0 < 0.7:
                    continue
                iy0, iy1 = gy + 0.36, gy + gh - 0.24
                glow = glow_mats[(kb_i + idx) % 2]
                quad_face(scene, fr, gi0, gi1, iy0, iy1, 0.056, glow)
                # ceiling light strip (bright warm) & dark interior ceiling edge
                quad_face(scene, fr, gi0, gi1, iy1 - 0.30, iy1 - 0.12, 0.060, "ShopInteriorWarmDE")
                # shelving silhouette (dark band with shelf lines)
                sh_top = iy0 + (iy1 - iy0) * 0.50
                quad_face(scene, fr, gi0, gi1, iy0, sh_top, 0.060, "ShopShelfDarkDE")
                quad_face(scene, fr, gi0, gi1, iy0 + 0.42, iy0 + 0.50, 0.062, "DarkMetalFrameDE")
                quad_face(scene, fr, gi0, gi1, iy0 + 0.86, iy0 + 0.94, 0.062, "DarkMetalFrameDE")
                # goods / produce blocks along shelves + 3D GalvSteel shelf ledgers (Cycle 9)
                nb_l = 3 if (gi1 - gi0) < 2.2 else 4
                yaw_gs = math.atan2(-fr["uz"], fr["ux"])
                for ys_g in (iy0 + 0.50, iy0 + 0.94):
                    lx_g = fr["p0"][0] + fr["ux"] * (0.5 * (gi0 + gi1)) + fr["nx"] * 0.078
                    lz_g = fr["p0"][1] + fr["uz"] * (0.5 * (gi0 + gi1)) + fr["nz"] * 0.078
                    add_oriented_bar(scene, lx_g, ys_g + 0.02, lz_g, yaw_gs, max(0.4, gi1 - gi0 - 0.10), 0.07, 0.034, "GalvSteelDE")
                for sb_i in range(nb_l):
                    gu = gi0 + (gi1 - gi0) * (sb_i + 0.5) / nb_l
                    gw_ = (gi1 - gi0) / nb_l * 0.36
                    pm = produce_mats[(sb_i + kb_i + idx) % len(produce_mats)]
                    quad_face(scene, fr, gu - gw_, gu + gw_, iy0 + 0.96, iy0 + 0.96 + (iy1 - iy0) * 0.16, 0.063, pm)
                    quad_face(scene, fr, gu - gw_, gu + gw_, iy0 + 0.02, iy0 + 0.40, 0.063, "ShopShelfDarkDE")
            fmat = "DarkMetalFrameDE"
            quad_face(scene, fr, u0, u1, gy + gh, gy + gh + 0.20, 0.085, fmat)
            quad_face(scene, fr, u0, u0 + 0.12, gy + 0.12, gy + gh, 0.085, fmat)
            quad_face(scene, fr, u1 - 0.12, u1, gy + 0.12, gy + gh, 0.085, fmat)
            # Mullions (proud of interior hints) + transom bar
            n_m = max(2, int(round((u1 - u0) / 2.2)))
            for k in range(1, n_m):
                um = u0 + (u1 - u0) * k / n_m
                quad_face(scene, fr, um - 0.045, um + 0.045, gy + 0.12, gy + gh, 0.089, fmat)
            quad_face(scene, fr, u0, u1, gy + gh * 0.78, gy + gh * 0.78 + 0.06, 0.088, fmat)
            # Glass entrance door in the door bay (recessed dark frame + glazed leaf + push bar)
            dbu0 = u0 + bay_w * door_bay + 0.18
            dbu1 = u0 + bay_w * (door_bay + 1) - 0.18
            quad_face(scene, fr, dbu0, dbu1, gy + 0.14, gy + min(2.42, gh - 0.08), 0.092, "DarkMetalFrameDE")
            quad_face(scene, fr, dbu0 + 0.12, dbu1 - 0.12, gy + 0.30, gy + min(2.28, gh - 0.22), 0.096, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
            quad_face(scene, fr, dbu0 + 0.12, dbu1 - 0.12, gy + 1.02, gy + 1.10, 0.104, "GalvSteelDE")
            # Sign fascia band
            sign_txt = _clean_sign_text(bld.get("shop_name") or bld.get("name") or "", 30)
            if sign_txt or _shop_poi is not None:
                try:
                    if sp["is_lidl"]:
                        skey = make_lidl_logo_tex(scene)
                    elif sp["is_berghof"]:
                        skey = make_berghof_sign_tex(scene)
                    elif sp["is_kiosk"]:
                        skey = make_shop_sign_fit(scene, "KIOSK ARNIMSTR.", bg_rgb=(176, 36, 30), fg_rgb=(252, 246, 230))
                    elif sp["is_schlemmer"]:
                        skey = make_shop_sign_fit(scene, "SCHLEMMER-STUEB.", bg_rgb=(92, 44, 22), fg_rgb=(250, 236, 200))
                    elif _shop_poi is not None:
                        _stxt, _skind = _shop_poi
                        if _skind == "rewe":
                            skey = make_rewe_sign_tex(scene)
                        elif _skind == "auto":
                            skey = make_generic_sign_tex(scene, "ShopSign_autocenter", "AUTO-CENTER WAHL", (22, 42, 86), (248, 250, 252), accent_rgb=(210, 36, 36), subtext="FORD SERVICE - IHRINGSHAEUSER STR. 153-159")
                        elif _skind == "wholesale":
                            skey = make_generic_sign_tex(scene, "ShopSign_waldhoff", "WALDHOFF", (20, 82, 52), (248, 246, 238), accent_rgb=(230, 190, 40), subtext="GROSSHANDEL - FOOD SERVICE")
                        elif _skind == "autoglas":
                            skey = make_generic_sign_tex(scene, "ShopSign_autoglas", "JUNITED AUTOGLAS", (18, 54, 122), (250, 250, 252), accent_rgb=(220, 44, 44), subtext="KASSEL - STEINSCHLAGSCHUTZ")
                        elif _skind == "florist":
                            skey = make_generic_sign_tex(scene, "ShopSign_blumeneck", "USCHI'S BLUMENECK", (26, 104, 48), (252, 250, 236), accent_rgb=(228, 180, 42), subtext="BLUMEN - PFLANZEN - DEKO")
                        elif _skind == "friseur":
                            skey = make_generic_sign_tex(scene, "ShopSign_friseur", "FRISEURTEAM RIESE", (74, 24, 72), (250, 246, 252), accent_rgb=(206, 168, 60), subtext="AM FELSENKELLER 10")
                        elif _skind == "zweieck":
                            skey = make_generic_sign_tex(scene, "ShopSign_zweieck", "ZWEIECK KAROSSERIE", (60, 64, 72), (250, 250, 246), accent_rgb=(200, 32, 32), subtext="WIELANDSTRASSE 28 - KAROSSERIEBAU")
                        else:
                            skey = make_generic_sign_tex(scene, "ShopSign_eckardt", "ECKARDT", (38, 42, 48), (248, 244, 232), accent_rgb=(196, 28, 32), subtext="AUTOHAUS - IHRINGSHAEUSER STR. 206")
                    else:
                        skey = make_shop_sign_fit(scene, sign_txt, bg_rgb=(30, 60, 46), fg_rgb=(246, 242, 232))
                    fy0 = gy + gh + 0.18
                    quad_face(scene, fr, u0, u1, fy0, fy0 + 0.58, 0.11, skey)
                    quad_face(scene, fr, u0 - 0.05, u1 + 0.05, fy0 - 0.05, fy0 + 0.63, 0.085, fmat)
                    # Add small red KiK brand fascia beside REWE on way/202308370 if face is long enough
                    if _shop_poi and _shop_poi[1] == "rewe" and (u1 - u0) >= 22.0:
                        kik_key = make_kik_sign_tex(scene)
                        ku0 = u0 + (u1 - u0) * 0.62
                        ku1 = u0 + (u1 - u0) * 0.90
                        quad_face(scene, fr, ku0, ku1, fy0, fy0 + 0.58, 0.115, kik_key)
                except Exception as exc:
                    print("[KS-078] sign skip:", exc)

    # -----------------------------------------------------------------------
    # Entry door on secondary face for non-shop residential buildings
    # -----------------------------------------------------------------------
    if (not has_shop) and (not sp["is_commercial"]) and main_fk is not None and second_fk is not None:
        fr2 = bh.faces[second_fk]
        L2 = fr2["L"]
        if L2 >= 5.0:
            u_mid = L2 * 0.5
            yaw_f = math.atan2(-fr2["uz"], fr2["ux"])
            wx_d = fr2["p0"][0] + fr2["ux"] * u_mid + fr2["nx"] * 0.06
            wz_d = fr2["p0"][1] + fr2["uz"] * u_mid + fr2["nz"] * 0.06
            wy_d = bh.plinth_top_y + 1.06
            # Door leaf + frame bars + small canopy (only for compact houses; larger houses get rich canopy + brackets in add_house_street_details)
            add_oriented_bar(scene, wx_d, wy_d, wz_d, yaw_f, 1.10, 0.12, 2.08, "plinth_dark_de")
            add_oriented_bar(scene, wx_d, wy_d + 1.12, wz_d, yaw_f, 1.42, 0.20, 0.10, frame_mat)
            if bh.floors >= 2 and idx % 2 == 0 and (area < 62.0 or sp["is_kiosk"] or sp["is_schlemmer"]):
                cnx = wx_d + fr2["nx"] * 0.42
                cnz = wz_d + fr2["nz"] * 0.42
                # Cycle 8: canopy only if its overhang & corners stay strictly off GM_ASPHALT
                c_clear = True
                for du_ in (-0.86, 0.0, 0.86):
                    for dn_ in (-0.43, 0.0, 0.43):
                        qx = cnx + fr2["ux"] * du_ + fr2["nx"] * dn_
                        qz = cnz + fr2["uz"] * du_ + fr2["nz"] * dn_
                        if _asph_strict(scene, qx, qz):
                            c_clear = False
                            break
                    if not c_clear:
                        break
                if c_clear:
                    add_oriented_bar(scene, cnx, wy_d + 1.28, cnz,
                                     yaw_f, 1.72, 0.86, 0.11, "concrete_conc")

    # -----------------------------------------------------------------------
    # 3D Balconies on apartment slabs & towers (lightweight slab + steel rail)
    # -----------------------------------------------------------------------
    want_balcony = (
        bh.floors >= 3 and area >= 150.0 and main_len >= 9.0
        and not (sp["is_commercial"] or sp["is_schule"] or sp["is_kita"] or sp["is_lidl"] or sp["is_berghof"])
        and (sp["is_tower"] or idx % 2 == 0)
    )
    if want_balcony and main_fk is not None:
        _balcony_faces = [main_fk]
        if second_fk is not None and second_fk != main_fk and bh.faces[second_fk]["L"] >= 8.0:
            _balcony_faces.append(second_fk)
        for bfk in _balcony_faces:
            fr_m = bh.faces[bfk]
            yaw_f = math.atan2(-fr_m["uz"], fr_m["ux"])
            L_m = fr_m["L"]
            is_main_b = (bfk == main_fk)
            n_bcols = (2 if L_m < 20.0 else 3) if is_main_b else (1 if L_m < 16.0 else 2)
            n_fl_b = min(bh.floors - 1, 8)
            bcols = [L_m * (0.24 + 0.52 * (k + 0.5) / n_bcols) for k in range(n_bcols)] if is_main_b else [L_m * (0.5 - 0.16 + 0.32 * (k + 0.5) / n_bcols) for k in range(n_bcols)]
            for fl in range(1, n_fl_b):
                wy_b = bh.plinth_top_y + fl * bh.floor_h
                for uc in bcols:
                    wx_b = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 0.62
                    wz_b = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 0.62
                    add_oriented_bar(scene, wx_b, wy_b - 0.08, wz_b, yaw_f, 2.35, 1.08, 0.15, "PlasterWhiteDE")
                    add_oriented_bar(scene, wx_b + fr_m["nx"] * 0.48, wy_b + 0.88, wz_b + fr_m["nz"] * 0.48,
                                     yaw_f, 2.35, 0.07, 0.86, "SafetyRailDarkDE")

    # -----------------------------------------------------------------------
    # Roof clutter: chimney + dormers on pitched roofs, HVAC on flat roofs
    # -----------------------------------------------------------------------
    roof_h = getattr(bh, "roof_h", 2.0)
    rng_b = random.Random(int(idx * 131 + abs(bld.get("cx", 0.0) * 17.0) + abs(bld.get("cz", 0.0) * 11.0)))
    if roof == "flat":
        if area >= 60.0 and idx % 2 == 0:
            add_roof_clutter(scene, bh, seed=idx * 97 + 5, roof="flat", area=area, cx=cx, cz=cz,
                             w=w_span, d=d_span, roof_h=roof_h, eave_y=bh.eave_y)
    else:
        if idx % 2 == 0:
            add_roof_clutter(scene, bh, seed=idx * 97 + 5, roof=roof, area=area, cx=cx, cz=cz,
                             w=w_span, d=d_span, roof_h=roof_h, eave_y=bh.eave_y)
        fr_d = bh.faces[main_fk] if main_fk is not None else None
        dmax = _face_slope_depth(bh, fr_d) if fr_d is not None else 0.0
        if roof == "gable" and area >= 85.0 and not is_landmark and fr_d is not None:
            if dmax >= 5.4 and roof_h >= 1.35 and fr_d["L"] >= 6.5:
                d_wall = sp["wall"] if sp["wall"] in ("PlasterWhiteDE", "PlasterCreamBrightDE", "plaster_cream_de", "PlasterButterDE", "PlasterOchreLightDE", "PlasterRoseLightDE", "plaster_warm_de") else "PlasterCreamBrightDE"
                if area >= 135.0 and fr_d["L"] >= 10.0:
                    for frac in (0.30, 0.70):
                        add_roof_dormer(scene, bh, fr_d, fr_d["L"] * frac, dmax, wall_mat=d_wall, frame_mat=frame_mat)
                else:
                    add_roof_dormer(scene, bh, fr_d, fr_d["L"] * 0.5, dmax, wall_mat=d_wall, frame_mat=frame_mat)
        # Subtle PV arrays / skylights / TV antennas on gabled & hip roofs (non-landmark residential)
        if fr_d is not None and not is_landmark and not sp["is_commercial"] and roof in ("gable", "hip") and dmax >= 4.5:
            add_roof_pv_and_mast(scene, bh, fr_d, roof_h, dmax, rng_b, area=area, roof_kind=roof)
            # Cycle 5: eligible secondary (opposite) roof slope PV expansion
            nb1 = bh.faces.get(second_fk) if second_fk is not None else None
            if nb1 is not None and area >= 85.0 and nb1["L"] >= 6.8:
                # opposite face must be roughly anti-parallel to main slope
                dot = fr_d["nx"] * nb1["nx"] + fr_d["nz"] * nb1["nz"]
                if dot < -0.8:
                    dmax2 = _face_slope_depth(bh, nb1)
                    if dmax2 >= 4.2:
                        # Cycle 6: deterministic secondary PV on large roofs, probabilistic on mid roofs
                        if (area >= 120.0 and nb1["L"] >= 9.0) or rng_b.random() < 0.72:
                            add_roof_pv_and_mast(scene, bh, nb1, roof_h, dmax2, rng_b, area=area,
                                                 roof_kind=roof, p_pv=0.90, pv_only=True, rows=1, cols=3)
        # Cycle 6: flat-roof residential / commercial houses -> rooftop PV rows + parapet HVAC
        if fr_d is not None and roof == "flat" and not is_landmark and area >= 100.0 and idx % 3 == 0:
            yrt = bh.eave_y + 0.06
            try:
                npan = max(2, min(5, int(round(area / 60.0))))
                pw_flat, ph_flat = 1.62, 1.04
                for k_p in range(npan):
                    off_u = (k_p - (npan - 1) * 0.5) * (pw_flat + 0.10)
                    cxp = fr_d["p0"][0] + fr_d["ux"] * (fr_d["L"] * 0.5 + off_u) - fr_d["nx"] * 1.6
                    czp = fr_d["p0"][1] + fr_d["uz"] * (fr_d["L"] * 0.5 + off_u) - fr_d["nz"] * 1.6
                    if is_asphalt(scene.fsb, cxp, czp):
                        continue
                    add_oriented_bar(scene, cxp, yrt + 0.06, czp, math.atan2(-fr_d["uz"], fr_d["ux"]),
                                     pw_flat, ph_flat, 0.085, "PVPanelDarkDE")
                    # low tilt frame behind the panel
                    add_oriented_bar(scene, cxp - fr_d["nx"] * 0.42, yrt + 0.12, czp - fr_d["nz"] * 0.42,
                                     math.atan2(-fr_d["uz"], fr_d["ux"]), pw_flat, 0.06, 0.20, "GalvSteelDE")
            except Exception as exc:
                print("[KS-078] flat PV skip:", exc)

        # Cycle 10: zinc eaves gutters along the pitched roof's eave edges (both long eaves on
        # gables, all 4 on hip roofs) — reads as a continuous metal line under the overhang
        if roof in ("gable", "hip") and not sp["is_commercial"] and not sp["is_garage"] and area >= 65.0 and bh.floors >= 2:
            try:
                if roof == "hip":
                    _gfks = list(faces[:4])
                else:
                    f0, f1 = bh.faces.get("0"), bh.faces.get("1")
                    _gfks = ["0", "2"] if (f0 is not None and f1 is not None and f0["L"] >= f1["L"]) else ["1", "3"]
                for _gfk in _gfks:
                    _gfr = bh.faces.get(_gfk)
                    if _gfr is None or _gfr["L"] < 4.5:
                        continue
                    # emit only when the eave sits clearly above ground (no low-eave road-hit risk)
                    _hi_ok = True
                    for _uf in (0.25, 0.75):
                        _ex = _gfr["p0"][0] + _gfr["ux"] * (_gfr["L"] * _uf) + _gfr["nx"] * 0.36
                        _ez = _gfr["p0"][1] + _gfr["uz"] * (_gfr["L"] * _uf) + _gfr["nz"] * 0.36
                        if bh.eave_y - sample_ground_y(scene.fsb, _ex, _ez) < 5.45:
                            _hi_ok = False
                            break
                    if _hi_ok:
                        add_eave_gutter(scene, _gfr, bh.eave_y)
                # Cycle 12: folded ridge cap along the gable/hip ridge line (clay/slate solid twin)
                _rd = _roof_ridge_world(bh, roof)
                if _rd is not None:
                    _rmat = "RoofClaySolidDE" if roof_mat == "roof_clay_de" else (
                        "RoofSlateSolidDE" if roof_mat == "roof_slate_de" else "plinth_dark_de")
                    add_ridge_cap(scene, _rd[0], _rd[1], _rd[2], _rd[3], roof_h, mat=_rmat)
            except Exception as exc:
                print("[KS-078] gutter skip:", exc)

    # Residential street-front enrichment (downspouts, entrance canopies, garden gates, front hedges)
    if not is_landmark and not sp["is_commercial"] and not sp["is_garage"] and not has_shop:
        add_house_street_details(scene, bh, bld, idx, area, main_fk, second_fk, roof, roof_h, rng_b,
                                 _is_tight_block=(block_id in ("ne1_mid", "sw1b", "ne2_mid")))
    return bh


# ---------------------------------------------------------------------------
# Hero bespoke landmarks
# ---------------------------------------------------------------------------
def build_berghof_hero(scene, bh, bld):
    """Hotel Berghof (8104,-9784): hip roof with dormers, warm cream plaster, green shutters,
    full-height hotel entrance canopy, ornate HOTEL BERGHOF crest sign, wrought-iron hanging sign,
    timber terrace pergola with red flower boxes, and freestanding hotel pylon."""
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in bh.footprint])
    gy = bh.y_base
    y0 = bh.plinth_top_y
    ye = bh.eave_y
    faces = bh_edges(bh)
    b_key = make_berghof_sign_tex(scene)
    # Cycle 5: deep-framed windows on ALL 4 facades (aligned with shutters/flower boxes)
    for rank, (fk, L) in enumerate(faces):
        fr = bh.faces[fk]
        if L < 4.0:
            continue
        yaw_f = math.atan2(-fr["uz"], fr["ux"])
        nb_b = max(2, min(4, int(round(L / 4.5))))
        ww_b = min(1.34, (L - 2.4) / nb_b * 0.50)
        wh_b = min(1.44, max(1.05, bh.floor_h - 1.95))
        for fl in range(1, bh.floors):
            wy0 = y0 + fl * bh.floor_h + 0.95
            for b in range(nb_b):
                uc = 0.9 + (L - 1.8) * (b + 0.5) / nb_b
                emit_window(scene, fr, uc, wy0, ww_b, wh_b, "WhiteFrameDE", style="deep2" if ww_b >= 1.05 else "deep")
                # Green timber shutters flanking each upper window
                for sgn in (-1.0, 1.0):
                    wx_s = fr["p0"][0] + fr["ux"] * (uc + sgn * (ww_b * 0.5 + 0.33)) + fr["nx"] * 0.055
                    wz_s = fr["p0"][1] + fr["uz"] * (uc + sgn * (ww_b * 0.5 + 0.33)) + fr["nz"] * 0.055
                    add_oriented_bar(scene, wx_s, wy0 + wh_b * 0.5, wz_s, yaw_f, 0.46, 0.06, wh_b + 0.10, "BerghofGreenDE")
                # Small red flower box under upper-floor windows on the 2 main faces
                if rank < 2:
                    wx_fb = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.20
                    wz_fb = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.20
                    add_oriented_bar(scene, wx_fb, wy0 - 0.16, wz_fb, yaw_f, ww_b + 0.24, 0.24, 0.22, "FlowerBoxRedDE")
                    add_oriented_bar(scene, wx_fb, wy0 + 0.01, wz_fb, yaw_f, ww_b + 0.14, 0.20, 0.10, "ShopGreenAwningDE")
        # Ground-floor windows on the non-glazed faces (face 1 + face 3)
        if rank in (1, 3):
            for b in range(nb_b):
                uc = 0.9 + (L - 1.8) * (b + 0.5) / nb_b
                wy0 = y0 + 0.95
                emit_window(scene, fr, uc, wy0, ww_b, wh_b, "WhiteFrameDE", style="deep2")
                for sgn in (-1.0, 1.0):
                    wx_s = fr["p0"][0] + fr["ux"] * (uc + sgn * (ww_b * 0.5 + 0.33)) + fr["nx"] * 0.055
                    wz_s = fr["p0"][1] + fr["uz"] * (uc + sgn * (ww_b * 0.5 + 0.33)) + fr["nz"] * 0.055
                    add_oriented_bar(scene, wx_s, wy0 + wh_b * 0.5, wz_s, yaw_f, 0.46, 0.06, wh_b + 0.10, "BerghofGreenDE")
    # Secondary faces (north/east parking side): hotel-side glazed restaurant bay + HOTEL BERGHOF sign
    for rank, (fk, L) in enumerate(faces[2:4]):
        fr = bh.faces[fk]
        if L < 6.0:
            continue
        yaw_f = math.atan2(-fr["uz"], fr["ux"])
        if rank == 0:
            u0s, u1s = L * 0.14, L * 0.86
            ghs = min(2.95, bh.floor_h - 0.32)
            quad_face(scene, fr, u0s, u1s, y0 + 0.10, y0 + ghs, 0.05, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
            # warm backlit dining-room depth hints behind glazing
            ns_b = max(2, int(round((u1s - u0s) / 2.6)))
            for kb_i in range(ns_b):
                bu0 = u0s + (u1s - u0s) * kb_i / ns_b + 0.30
                bu1 = u0s + (u1s - u0s) * (kb_i + 1) / ns_b - 0.30
                quad_face(scene, fr, bu0, bu1, y0 + 0.45, y0 + ghs - 0.35, 0.056, "ShopInteriorWarmDE")
                quad_face(scene, fr, bu0, bu1, y0 + 0.45, y0 + 0.95, 0.059, "ShopShelfDarkDE")
                quad_face(scene, fr, bu0, bu1, y0 + ghs - 0.55, y0 + ghs - 0.42, 0.060, "ShopInteriorWarmDE")
            quad_face(scene, fr, u0s, u1s, y0 + ghs, y0 + ghs + 0.22, 0.09, "BerghofGreenDE")
            quad_face(scene, fr, u0s, u0s + 0.14, y0 + 0.10, y0 + ghs, 0.09, "BerghofWoodDE")
            quad_face(scene, fr, u1s - 0.14, u1s, y0 + 0.10, y0 + ghs, 0.09, "BerghofWoodDE")
            nm_s = max(2, int(round((u1s - u0s) / 2.1)))
            for k in range(1, nm_s):
                ums = u0s + (u1s - u0s) * k / nm_s
                quad_face(scene, fr, ums - 0.05, ums + 0.05, y0 + 0.10, y0 + ghs, 0.089, "BerghofWoodDE")
            try:
                sxs = fr["p0"][0] + fr["ux"] * (L * 0.5) + fr["nx"] * 0.14
                szs = fr["p0"][1] + fr["uz"] * (L * 0.5) + fr["nz"] * 0.14
                _sw2 = min(5.4, L * 0.44)
                add_sign_quad(scene, sxs, y0 + ghs + 0.52, szs, yaw_f, _sw2, _sw2 / 4.0, b_key)
            except Exception as exc:
                print("[KS-078] berghof sec sign skip:", exc)
    # Ground-floor glazed wintergarden / restaurant front on longest face
    fr0 = bh.faces[faces[0][0]]
    L0 = fr0["L"]
    u0, u1 = L0 * 0.10, L0 * 0.90
    gh = min(3.0, bh.floor_h - 0.32)
    quad_face(scene, fr0, u0, u1, y0 + 0.10, y0 + gh, 0.05, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
    # warm backlit restaurant interior depth hints between mullions on main wintergarden
    nw_b = max(3, int(round((u1 - u0) / 2.5)))
    for kb_i in range(nw_b):
        if kb_i == nw_b // 2:
            continue  # central glazed hotel entrance door
        bu0 = u0 + (u1 - u0) * kb_i / nw_b + 0.28
        bu1 = u0 + (u1 - u0) * (kb_i + 1) / nw_b - 0.28
        quad_face(scene, fr0, bu0, bu1, y0 + 0.42, y0 + gh - 0.36, 0.056, "ShopInteriorWarmDE")
        quad_face(scene, fr0, bu0, bu1, y0 + 0.42, y0 + 0.92, 0.059, "BerghofWoodDE")
        quad_face(scene, fr0, bu0, bu1, y0 + gh - 0.62, y0 + gh - 0.50, 0.060, "ShopInteriorWarmDE")
    # Glazed entrance door (central bay)
    du0 = u0 + (u1 - u0) * (nw_b // 2) / nw_b + 0.35
    du1 = u0 + (u1 - u0) * (nw_b // 2 + 1) / nw_b - 0.35
    quad_face(scene, fr0, du0, du1, y0 + 0.12, y0 + min(2.48, gh - 0.05), 0.090, "BerghofWoodDE")
    quad_face(scene, fr0, du0 + 0.16, du1 - 0.16, y0 + 0.28, y0 + min(2.30, gh - 0.20), 0.096, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
    fmat = "BerghofWoodDE"
    quad_face(scene, fr0, u0, u1, y0 + gh, y0 + gh + 0.24, 0.09, "BerghofGreenDE")
    quad_face(scene, fr0, u0, u0 + 0.14, y0 + 0.10, y0 + gh, 0.09, fmat)
    quad_face(scene, fr0, u1 - 0.14, u1, y0 + 0.10, y0 + gh, 0.09, fmat)
    nm = max(2, int(round((u1 - u0) / 2.1)))
    for k in range(1, nm):
        um = u0 + (u1 - u0) * k / nm
        quad_face(scene, fr0, um - 0.05, um + 0.05, y0 + 0.10, y0 + gh, 0.089, fmat)
    # Entrance porch / terrace pergola (timber posts + beams + slats + entrance canopy)
    yaw0 = math.atan2(-fr0["uz"], fr0["ux"])
    um = L0 * 0.5
    ex = fr0["p0"][0] + fr0["ux"] * um + fr0["nx"] * 1.15
    ez = fr0["p0"][1] + fr0["uz"] * um + fr0["nz"] * 1.15
    if is_clear_of_asphalt(scene, ex, ez, pad=0.85):
        gy_p = sample_ground_y(scene.fsb, ex, ez)
        # Timber pergola framing terrace (3 pairs of posts + cross slats)
        for sgn in (-3.2, -1.5, 1.5, 3.2):
            px_ = ex + math.cos(yaw0) * sgn
            pz_ = ez - math.sin(yaw0) * sgn
            gy_post = sample_ground_y(scene.fsb, px_, pz_)
            add_oriented_bar(scene, px_, gy_post + 1.22, pz_, yaw0, 0.13, 0.13, 2.62, "PergolaTimberDE")
            add_oriented_bar(scene, px_ + fr0["nx"] * 1.35, gy_post + 1.22, pz_ + fr0["nz"] * 1.35,
                             yaw0, 0.13, 0.13, 2.62, "PergolaTimberDE")
        for dep in (0.0, 0.68, 1.35):
            add_oriented_bar(scene, ex + fr0["nx"] * dep, gy_p + 2.56, ez + fr0["nz"] * dep,
                             yaw0, 6.9, 0.14, 0.18, "PergolaTimberDE")
        for sgn in (-2.8, -2.0, -1.2, -0.4, 0.4, 1.2, 2.0, 2.8):
            px_ = ex + math.cos(yaw0) * sgn
            pz_ = ez - math.sin(yaw0) * sgn
            add_oriented_bar(scene, px_ + fr0["nx"] * 0.68, gy_p + 2.74, pz_ + fr0["nz"] * 0.68,
                             yaw0 + math.pi * 0.5, 1.75, 0.08, 0.10, "PergolaTimberDE")
        # Flagstone terrace deck flush under pergola (0.10 m thick concrete slab, buried)
        add_oriented_bar(scene, ex + fr0["nx"] * 0.65, gy_p - 0.02, ez + fr0["nz"] * 0.65,
                         yaw0, 6.8, 1.55, 0.12, "granite_de")
        # Central green entry canopy over door
        add_oriented_bar(scene, ex, y0 + 2.75, ez, yaw0, 3.4, 1.9, 0.16, "BerghofGreenDE")
    # Main hotel sign board with ornate crest above entrance (Cycle 11: full 4:1 crest board +
    # dark green backplate & slim gold trim so the serif lettering is readable from the street)
    try:
        fy = y0 + bh.floor_h * (bh.floors - 1) + 0.15
        sx = fr0["p0"][0] + fr0["ux"] * um + fr0["nx"] * 0.15
        sz = fr0["p0"][1] + fr0["uz"] * um + fr0["nz"] * 0.15
        _bw = min(7.8, L0 * 0.56)
        _bh = _bw / 4.0
        quad_face(scene, fr0, um - _bw * 0.5 - 0.16, um + _bw * 0.5 + 0.16, fy - _bh * 0.5 - 0.12, fy + _bh * 0.5 + 0.12, 0.085, "BerghofGreenDE")
        quad_face(scene, fr0, um - _bw * 0.5 - 0.08, um + _bw * 0.5 + 0.08, fy + _bh * 0.5 + 0.04, fy + _bh * 0.5 + 0.10, 0.105, "LidlYellowDE")
        add_sign_quad(scene, sx, fy, sz, yaw0, _bw, _bh, b_key)
    except Exception as exc:
        print("[KS-078] berghof sign skip:", exc)
    # Wrought-iron hanging bracket sign on corner (projecting from face 0 toward street)
    hx_b = fr0["p0"][0] + fr0["ux"] * (L0 * 0.16) + fr0["nx"] * 0.42
    hz_b = fr0["p0"][1] + fr0["uz"] * (L0 * 0.16) + fr0["nz"] * 0.42
    add_oriented_bar(scene, hx_b, y0 + 2.72, hz_b, yaw0, 0.08, 0.95, 0.08, "DarkMetalFrameDE")
    add_sign_quad(scene, hx_b + fr0["nx"] * 0.56, y0 + 2.32, hz_b + fr0["nz"] * 0.56, yaw0 + math.pi * 0.5, 1.05, 0.78, b_key)
    # 3 hip-roof dormers
    for k in (-0.28, 0.0, 0.28):
        dx_ = fr0["p0"][0] + fr0["ux"] * (L0 * (0.5 + k)) + fr0["nx"] * 1.05
        dz_ = fr0["p0"][1] + fr0["uz"] * (L0 * (0.5 + k)) + fr0["nz"] * 1.05
        if is_asphalt(scene.fsb, dx_, dz_):
            continue
        add_oriented_bar(scene, dx_, ye + getattr(bh, "roof_h", 2.4) * 0.42, dz_, yaw0, 1.55, 1.35, 1.45, "PlasterCreamBrightDE")
        add_oriented_bar(scene, dx_ + fr0["nx"] * 0.68, ye + getattr(bh, "roof_h", 2.4) * 0.42 + 0.06, dz_ + fr0["nz"] * 0.68,
                         yaw0, 0.86, 0.10, 0.90, "THA7WindowAtlasDE")
    # Chimneys on hip roof
    add_world_box(scene, cx - 2.4, ye + getattr(bh, "roof_h", 2.4) * 0.55, cz - 0.6,
                  cx - 1.6, ye + getattr(bh, "roof_h", 2.4) + 0.65, cz + 0.2, "brick_red_de", skip_bottom=False)
    add_world_box(scene, cx + 1.8, ye + getattr(bh, "roof_h", 2.4) * 0.55, cz + 1.8,
                  cx + 2.5, ye + getattr(bh, "roof_h", 2.4) + 0.55, cz + 2.5, "brick_red_de", skip_bottom=False)
    # Freestanding hotel pylon sign at parking-lot entrance
    px_h, pz_h = 8085.5, -9800.5
    if is_clear_of_asphalt(scene, px_h, pz_h, pad=0.55):
        gy_h = min(sample_ground_y(scene.fsb, px_h + ox, pz_h + oz) for ox in (-0.5, 0, 0.5) for oz in (-0.4, 0, 0.4))
        add_world_box(scene, px_h - 0.90, gy_h - 0.4, pz_h - 0.32, px_h + 0.90, gy_h + 0.50, pz_h + 0.32, "concrete_conc", skip_bottom=False)
        add_oriented_bar(scene, px_h, gy_h + 1.95, pz_h, yaw0, 1.95, 0.24, 2.95, "BerghofGreenDE")
        add_oriented_bar(scene, px_h, gy_h + 3.45, pz_h, yaw0, 2.05, 0.30, 0.12, "BerghofWoodDE")
        for sgn_n in (1.0, -1.0):
            add_sign_quad(scene, px_h + math.sin(yaw0) * sgn_n * 0.15, pz_h + math.cos(yaw0) * sgn_n * 0.15,
                          gy_h + 2.35, yaw0 if sgn_n > 0 else yaw0 + math.pi, 1.82, 1.25, b_key, backing="BerghofWoodDE")


def build_lidl_hero(scene, bh, bld):
    """Lidl supermarket (7956,-9797): white walls, gable metal roof, blue-yellow fascia with
    authentic LIDL brand logo, glazed shopfront + glass entrance vestibule, roof HVAC array ON ridge,
    roof sign board, cart shelter bay, bike hoops, freestanding Lidl pylon sign."""
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in bh.footprint])
    y0 = bh.plinth_top_y
    ye = bh.eave_y
    roof_h = float(getattr(bh, "roof_h", 3.0) or 3.0)
    faces = bh_edges(bh)
    fr0 = bh.faces[faces[0][0]]
    L0 = fr0["L"]
    yaw0 = math.atan2(-fr0["uz"], fr0["ux"])
    lidl_key = make_lidl_logo_tex(scene)
    fmat = "DarkMetalFrameDE"
    gh = min(3.0, bh.floor_h * 0.94)

    def _storefront(fr, L, is_main):
        u0, u1 = L * 0.08, L * 0.92
        quad_face(scene, fr, u0, u1, y0 + 0.15, y0 + gh, 0.05, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
        # Cycle 5: backlit supermarket interior depth hints (cold-white ceiling glow, gondola
        # shelving with colourful produce/dairy blocks, freezer glow behind the glazing)
        n_int = max(4, int(round((u1 - u0) / 3.0)))
        bay_w = (u1 - u0) / n_int
        door_bay = int(round(n_int * 0.48)) if is_main else -99
        produce = ("ShopProduceGreenDE", "ShopProduceOrangeDE", "ShopProduceRedDE", "ShopProduceBlueDE", "ShopProduceGreenDE")
        seed_i = 0 if is_main else 2
        for kb_i in range(n_int):
            if kb_i == door_bay:
                continue
            bu0 = u0 + bay_w * kb_i
            bu1 = bu0 + bay_w
            gi0, gi1 = bu0 + 0.24, bu1 - 0.24
            if gi1 - gi0 < 0.75:
                continue
            iy0, iy1 = y0 + 0.34, y0 + gh - 0.16
            quad_face(scene, fr, gi0, gi1, iy0, iy1, 0.056, "ShopInteriorCoolDE")
            # bright ceiling light bar
            quad_face(scene, fr, gi0 + 0.15, gi1 - 0.15, iy1 - 0.26, iy1 - 0.10, 0.060, "ShopInteriorWarmDE")
            # mid-height gondola shelf silhouettes (two rows: back + front)
            sh_mid = iy0 + (iy1 - iy0) * 0.52
            quad_face(scene, fr, gi0, gi1, iy0, iy0 + (iy1 - iy0) * 0.30, 0.061, "ShopShelfDarkDE")
            quad_face(scene, fr, gi0, gi1, sh_mid, sh_mid + (iy1 - iy0) * 0.26, 0.061, "ShopShelfDarkDE")
            # Cycle 6: real 3D shelf ledger bars proud of the glazing (catch light + cast depth)
            yaw_sf = math.atan2(-fr["uz"], fr["ux"])
            for ys_led in (iy0 + (iy1 - iy0) * 0.30, sh_mid + (iy1 - iy0) * 0.26):
                lx_ = fr["p0"][0] + fr["ux"] * (0.5 * (gi0 + gi1)) + fr["nx"] * 0.085
                lz_ = fr["p0"][1] + fr["uz"] * (0.5 * (gi0 + gi1)) + fr["nz"] * 0.085
                add_oriented_bar(scene, lx_, ys_led + 0.022, lz_, yaw_sf, gi1 - gi0 - 0.10, 0.085, 0.040, "GalvSteelDE")
            nb_l = 3 if (gi1 - gi0) < 2.3 else 4
            for sb_i in range(nb_l):
                gu = gi0 + (gi1 - gi0) * (sb_i + 0.5) / nb_l
                gw_ = (gi1 - gi0) / nb_l * 0.36
                pm = produce[(sb_i + kb_i + seed_i) % len(produce)]
                quad_face(scene, fr, gu - gw_, gu + gw_, iy0 + (iy1 - iy0) * 0.30 + 0.05, iy0 + (iy1 - iy0) * 0.47, 0.063, pm)
                quad_face(scene, fr, gu - gw_, gu + gw_, sh_mid + (iy1 - iy0) * 0.26 + 0.04, iy1 - 0.32, 0.063, pm)
        # Promo poster panels on glazing (yellow/red/blue) — kept at the outer mullion bays
        for frac, mat_p in ((0.17, "LidlYellowDE"), (0.83, "LidlRedDE"), (0.60, "LidlYellowDE")):
            up = u0 + (u1 - u0) * frac
            quad_face(scene, fr, up - 0.46, up + 0.46, y0 + 0.62, y0 + 2.05, 0.068, mat_p)
            quad_face(scene, fr, up - 0.54, up + 0.54, y0 + 0.54, y0 + 2.13, 0.064, "WhiteFrameDE")
        # Frame head, jambs, proud mullions & continuous transom
        fmat_l = "DarkMetalFrameDE"
        quad_face(scene, fr, u0, u1, y0 + gh, y0 + gh + 0.16, 0.085, fmat_l)
        quad_face(scene, fr, u0, u0 + 0.14, y0 + 0.15, y0 + gh, 0.085, fmat_l)
        quad_face(scene, fr, u1 - 0.14, u1, y0 + 0.15, y0 + gh, 0.085, fmat_l)
        quad_face(scene, fr, u0, u1, y0 + gh * 0.80, y0 + gh * 0.80 + 0.07, 0.084, fmat_l)
        nmull = max(4, int(round((u1 - u0) / 3.1)))
        for k in range(1, nmull):
            um = u0 + (u1 - u0) * k / nmull
            quad_face(scene, fr, um - 0.055, um + 0.055, y0 + 0.15, y0 + gh, 0.090, fmat_l)
        # Glass sliding entrance doors on main face (in the automatic door bay)
        if is_main:
            dbu0 = u0 + bay_w * door_bay + 0.20
            dbu1 = u0 + bay_w * (door_bay + 1) - 0.20
            quad_face(scene, fr, dbu0, dbu1, y0 + 0.15, y0 + gh - 0.02, 0.072, "DarkMetalFrameDE")
            quad_face(scene, fr, dbu0 + 0.14, dbu1 - 0.14, y0 + 0.24, y0 + gh * 0.94, 0.078, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
            quad_face(scene, fr, dbu0 + 0.14, (dbu0 + dbu1) * 0.5 - 0.02, y0 + 0.24, y0 + gh * 0.94, 0.082, "ShopInteriorCoolDE")
            quad_face(scene, fr, (dbu0 + dbu1) * 0.5 + 0.02, dbu1 - 0.14, y0 + 0.24, y0 + gh * 0.94, 0.082, "ShopInteriorCoolDE")
            quad_face(scene, fr, (dbu0 + dbu1) * 0.5 - 0.03, (dbu0 + dbu1) * 0.5 + 0.03, y0 + 0.20, y0 + gh - 0.06, 0.086, fmat_l)
            quad_face(scene, fr, dbu0 + 0.22, dbu1 - 0.22, y0 + 0.92, y0 + 1.00, 0.090, "GalvSteelDE")
        # Blue fascia + yellow stripe wrap
        quad_face(scene, fr, L * 0.04, L * 0.96, ye - 1.02, ye - 0.16, 0.11, "LidlBlueDE")
        quad_face(scene, fr, L * 0.04, L * 0.96, ye - 1.20, ye - 1.02, 0.125, "LidlYellowDE")
        quad_face(scene, fr, L * 0.04, L * 0.96, ye - 1.30, ye - 1.20, 0.125, "LidlRedDE")
        # Large LIDL brand logo board centered on fascia
        sx = fr["p0"][0] + fr["ux"] * (L * 0.5) + fr["nx"] * 0.17
        sz = fr["p0"][1] + fr["uz"] * (L * 0.5) + fr["nz"] * 0.17
        add_sign_quad(scene, sx, ye - 0.58, sz, math.atan2(-fr["uz"], fr["ux"]), min(5.8, L * 0.40), 0.92, lidl_key)

    _storefront(fr0, L0, True)
    # Red entrance portal canopy + steel posts on parking side (face 0)
    um = L0 * 0.48
    ex = fr0["p0"][0] + fr0["ux"] * um + fr0["nx"] * 1.25
    ez = fr0["p0"][1] + fr0["uz"] * um + fr0["nz"] * 1.25
    if is_clear_of_asphalt(scene, ex, ez, pad=0.9):
        add_oriented_bar(scene, ex, y0 + 2.86, ez, yaw0, 5.2, 2.5, 0.20, "LidlRedDE")
        add_oriented_bar(scene, ex, y0 + 2.72, ez, yaw0, 5.35, 2.65, 0.09, "LidlBlueDE")
        for k in (-2.2, 2.2):
            px_ = ex + math.cos(yaw0) * k
            pz_ = ez - math.sin(yaw0) * k
            gy_ = sample_ground_y(scene.fsb, px_, pz_)
            add_world_cyl(scene, px_, pz_, gy_ - 0.5, gy_ + 2.74, 0.08, "GalvSteelDE", segs=8)
        # Glazed entrance vestibule box (protruding 1.8 m)
        vx_ = fr0["p0"][0] + fr0["ux"] * um + fr0["nx"] * 0.95
        vz_ = fr0["p0"][1] + fr0["uz"] * um + fr0["nz"] * 0.95
        if is_clear_of_asphalt(scene, vx_, vz_, pad=0.6):
            add_oriented_bar(scene, vx_, y0 + 1.45, vz_, yaw0, 3.6, 1.55, 2.72, "THA7WindowAtlasDE")
            for k in (-1.75, 0.0, 1.75):
                px2 = vx_ + math.cos(yaw0) * k
                pz2 = vz_ - math.sin(yaw0) * k
                add_oriented_bar(scene, px2 + fr0["nx"] * 0.72, y0 + 1.45, pz2 + fr0["nz"] * 0.72,
                                 yaw0, 0.11, 0.11, 2.72, fmat)
    # Roof HVAC array straddling the roof ridge line (must be ABOVE roof surface = ye + roof_h)
    rtop = ye + roof_h
    ux0, uz0 = fr0["ux"], fr0["uz"]
    if roof_h > 1.2:
        for k, t_off in enumerate((-5.4, -1.8, 1.8, 5.4)):
            hx = cx + ux0 * t_off
            hz = cz + uz0 * t_off
            if is_asphalt(scene.fsb, hx, hz):
                continue
            add_world_box(scene, hx - 1.45, rtop - 0.25, hz - 1.05, hx + 1.45, rtop + 0.66, hz + 1.05,
                          "GalvSteelDE", skip_bottom=False)
            add_world_box(scene, hx - 1.28, rtop + 0.66, hz - 0.88, hx + 1.28, rtop + 0.78, hz + 0.88,
                          "DarkMetalFrameDE", skip_bottom=False)
            # Circular fan grille disc on top
            add_world_cyl(scene, hx, hz, rtop + 0.76, rtop + 0.84, 0.62, "DarkMetalFrameDE", segs=10, cap_top=True)
    # Roof skylight strips on both slopes
    for k in (-0.24, 0.02, 0.26):
        for sgn in (-1.0, 1.0):
            sd = 3.2
            sx_ = cx + ux0 * (L0 * k) - fr0["nx"] * sgn * sd
            sz_ = cz + uz0 * (L0 * k) - fr0["nz"] * sgn * sd
            if roof_h > 1.0:
                y_sk = ye + roof_h * (sd / max(1.0, 0.5 * 23.3))
                add_oriented_bar(scene, sx_, y_sk + 0.08, sz_, yaw0, 3.4, 1.05, 0.10, "THA7WindowAtlasDE")
                add_oriented_bar(scene, sx_, y_sk + 0.04, sz_, yaw0, 3.56, 1.20, 0.07, "DarkMetalFrameDE")
    # Cycle 5: large flush-mounted rooftop PV arrays on BOTH eligible gable slopes (south + north)
    if roof_h > 1.2:
        h_half = 11.64
        slope_ang = math.atan2(roof_h, h_half)
        for s_side in (-1.0, 1.0):
            # offset from ridge toward each eave along s_side * n
            for row_i in (0, 1):
                acc_d = 5.6 + row_i * 1.05
                y_sl = ye + roof_h * (1.0 - acc_d / h_half) + 0.07
                upx, upz = -s_side * fr0["nx"], -s_side * fr0["nz"]
                for col_i in range(5):
                    uci = L0 * (0.18 + 0.64 * col_i / 4.0) + (0.0 if row_i == 0 else 0.85)
                    if uci > L0 * 0.93:
                        continue
                    wx_ = cx + ux0 * (uci - L0 * 0.5) + s_side * fr0["nx"] * acc_d
                    wz_ = cz + uz0 * (uci - L0 * 0.5) + s_side * fr0["nz"] * acc_d
                    pw_, ph_ = 1.62, 1.02
                    din, dyin = ph_ * math.cos(slope_ang), ph_ * math.sin(slope_ang)
                    pb_l = (wx_ - ux0 * pw_ * 0.5, y_sl, wz_ - uz0 * pw_ * 0.5)
                    pb_r = (wx_ + ux0 * pw_ * 0.5, y_sl, wz_ + uz0 * pw_ * 0.5)
                    pt_r = (pb_r[0] + upx * din, pb_r[1] + dyin, pb_r[2] + upz * din)
                    pt_l = (pb_l[0] + upx * din, pb_l[1] + dyin, pb_l[2] + upz * din)
                    la, lb_, lc, ld = [scene.to_local(*p) for p in (pb_l, pb_r, pt_r, pt_l)]
                    scene.mesh.add_quad_auto_uv(la, lb_, lc, ld, "PVPanelDarkDE", force_up=True)
    # Roof standing sign frame ("LIDL" board above ridge, like real Kassel store)
    rs_fr = fr0
    rsx = cx + fr0["nx"] * 0.0
    rsz = cz + fr0["nz"] * 0.0
    if roof_h > 1.5:
        add_oriented_bar(scene, rsx, rtop + 1.65, rsz, yaw0, 4.6, 0.16, 1.08, "LidlBlueDE")
        add_oriented_bar(scene, rsx, rtop + 1.12, rsz, yaw0, 4.8, 0.20, 0.18, "LidlYellowDE")
        # 4 short pedestal posts into roof ridge
        for k in (-1.9, -0.65, 0.65, 1.9):
            pxr = rsx + ux0 * k
            pzr = rsz + uz0 * k
            add_oriented_bar(scene, pxr, rtop + 1.15, pzr, yaw0, 0.12, 0.12, 2.30, fmat)
        try:
            for sgn_n in (1.0, -1.0):
                sxn = rsx + fr0["nx"] * sgn_n * 0.11
                szn = rsz + fr0["nz"] * sgn_n * 0.11
                # Face along ±n: yaw for sign normal +n vs -n
                yaw_s = yaw0 if sgn_n > 0 else yaw0 + math.pi
                add_sign_quad(scene, sxn, rtop + 1.65, szn, yaw_s, 4.3, 0.88, lidl_key)
        except Exception as exc:
            print("[KS-078] lidl roof sign skip:", exc)
    # Cart shelter bay outside parking side (face 0) with canopy + trolley return rail
    fr_cx = fr0["p0"][0] + fr0["ux"] * (L0 * 0.74) + fr0["nx"] * 4.2
    fr_cz = fr0["p0"][1] + fr0["uz"] * (L0 * 0.74) + fr0["nz"] * 4.2
    if is_clear_of_asphalt(scene, fr_cx, fr_cz, pad=1.4):
        gy_c = sample_ground_y(scene.fsb, fr_cx, fr_cz)
        for sgn in (-2.5, 0.0, 2.5):
            for dep in (-0.9, 0.9):
                add_world_cyl(scene, fr_cx + math.cos(yaw0) * sgn - fr0["nx"] * dep,
                              fr_cz - math.sin(yaw0) * sgn - fr0["nz"] * dep,
                              gy_c - 0.45, gy_c + 2.38, 0.065, "GalvSteelDE", segs=6)
        add_oriented_bar(scene, fr_cx, gy_c + 2.45, fr_cz, yaw0, 5.8, 2.2, 0.13, "LidlBlueDE")
        add_oriented_bar(scene, fr_cx, gy_c + 2.53, fr_cz, yaw0, 5.9, 2.3, 0.05, "LidlYellowDE")
        # Shopping cart return rail (yellow steel)
        add_oriented_bar(scene, fr_cx + fr0["nx"] * 1.25, gy_c + 0.86, fr_cz + fr0["nz"] * 1.25,
                         yaw0, 4.0, 0.07, 0.07, "LidlYellowDE")
    # 3 Bike hoops near north-east apron corner (clear of asphalt/buildings)
    for k, bx in enumerate((7972.5, 7975.0, 7977.5)):
        bz = -9767.0
        if is_clear_of_asphalt(scene, bx, bz, pad=0.45):
            gy_b = sample_ground_y(scene.fsb, bx, bz)
            for sgn in (-0.38, 0.38):
                add_world_cyl(scene, bx + sgn, bz, gy_b - 0.35, gy_b + 0.86, 0.028, "GalvSteelDE", segs=5)
            add_oriented_bar(scene, bx, gy_b + 0.88, bz, 0.0, 0.80, 0.055, 0.055, "GalvSteelDE")
    # Freestanding LIDL pylon sign at apron entrance (mount on 0.8 m concrete base)
    px_l, pz_l = 7972.5, -9762.0
    if is_clear_of_asphalt(scene, px_l, pz_l, pad=0.6):
        gy_p = min(sample_ground_y(scene.fsb, px_l + ox, pz_l + oz) for ox in (-0.5, 0, 0.5) for oz in (-0.4, 0, 0.4))
        add_world_box(scene, px_l - 0.95, gy_p - 0.4, pz_l - 0.36, px_l + 0.95, gy_p + 0.55, pz_l + 0.36, "concrete_conc", skip_bottom=False)
        add_oriented_bar(scene, px_l, gy_p + 2.20, pz_l, yaw0, 2.05, 0.28, 3.25, "GalvSteelDE")
        add_oriented_bar(scene, px_l, gy_p + 3.86, pz_l, yaw0, 2.15, 0.34, 0.14, "LidlBlueDE")
        for sgn_n in (1.0, -1.0):
            # Use explicit quad for clean pylon logo face (2 sides)
            tx, tz = math.cos(yaw0), -math.sin(yaw0)
            nx_, nz_ = math.sin(yaw0) * sgn_n, math.cos(yaw0) * sgn_n
            off = 0.155 * sgn_n
            hw_, hh_ = 0.96, 0.88
            cy_ = gy_p + 2.48
            p_bl = (px_l - tx * hw_ + nx_ * off, cy_ - hh_, pz_l - tz * hw_ + nz_ * off)
            p_br = (px_l + tx * hw_ + nx_ * off, cy_ - hh_, pz_l + tz * hw_ + nz_ * off)
            p_tr = (px_l + tx * hw_ + nx_ * off, cy_ + hh_, pz_l + tz * hw_ + nz_ * off)
            p_tl = (px_l - tx * hw_ + nx_ * off, cy_ + hh_, pz_l - tz * hw_ + nz_ * off)
            la, lb, lc, ld = [scene.to_local(*p) for p in (p_bl, p_br, p_tr, p_tl)]
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
            cnx = e1[1] * e2[2] - e1[2] * e2[1]
            cny = e1[2] * e2[0] - e1[0] * e2[2]
            if cnx * nx_ + cny * (-nz_) >= 0.0:
                pts, uvs = (la, lb, lc, ld), [(0, 0), (1, 0), (1, 1), (0, 1)]
            else:
                pts, uvs = (lb, la, ld, lc), [(1, 0), (0, 0), (0, 1), (1, 1)]
            idxs = [scene.mesh.add_vert(*p) for p in pts]
            scene.mesh.add_face(idxs, lidl_key, uvs=uvs, smooth=False)

    # -----------------------------------------------------------------------
    # Secondary long face (faces[1], toward Ihringshaeuser Str.): storefront + fascia + logo
    # + rear/end-face loading bay rolling doors (3rd face) + wrap-around fascia
    # -----------------------------------------------------------------------
    if len(faces) > 1:
        fr1 = bh.faces[faces[1][0]]
        L1 = fr1["L"]
        _storefront(fr1, L1, False)
        # Delivery/loading bay rolling steel doors on 3rd face (north end)
        if len(faces) > 2:
            fr2 = bh.faces[faces[2][0]]
            L2 = fr2["L"]
            if L2 >= 14.0:
                n_bay = max(1, min(2, int(L2 / 12.0)))
                for k in range(n_bay):
                    um2 = L2 * (0.28 + 0.44 * k)
                    quad_face(scene, fr2, um2 - 1.45, um2 + 1.45, y0 + 0.08, y0 + min(2.90, bh.floor_h - 0.22), 0.05, "GarageDoorSteelDE")
                    # Yellow/black dock bumper bollards beside bay
                    for sgn in (-1.0, 1.0):
                        bx_ = fr2["p0"][0] + fr2["ux"] * (um2 + sgn * 1.85) + fr2["nx"] * 0.55
                        bz_ = fr2["p0"][1] + fr2["uz"] * (um2 + sgn * 1.85) + fr2["nz"] * 0.55
                        if not is_asphalt(scene.fsb, bx_, bz_):
                            gy_d = sample_ground_y(scene.fsb, bx_, bz_)
                            add_world_cyl(scene, bx_, bz_, gy_d - 0.35, gy_d + 0.95, 0.075, "LidlYellowDE", segs=6)
            quad_face(scene, fr2, L2 * 0.03, L2 * 0.97, ye - 1.02, ye - 0.16, 0.10, "LidlBlueDE")
            quad_face(scene, fr2, L2 * 0.03, L2 * 0.97, ye - 1.20, ye - 1.02, 0.115, "LidlYellowDE")
            quad_face(scene, fr2, L2 * 0.03, L2 * 0.97, ye - 1.30, ye - 1.20, 0.115, "LidlRedDE")


def build_kiosk_hero(scene, bh, bld):
    """Kiosk Arnimstrasse (7873,-9531): small bright kiosk with red awning, glazed front, sign."""
    faces = bh_edges(bh)
    fr0 = bh.faces[faces[0][0]]
    L0 = fr0["L"]
    y0 = bh.plinth_top_y
    ye = bh.eave_y
    yaw0 = math.atan2(-fr0["uz"], fr0["ux"])
    quad_face(scene, fr0, L0 * 0.10, L0 * 0.90, y0 + 0.35, ye - 0.75, 0.05, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
    # Cycle 9: warm kiosk interior depth hints (backlit shelves, snacks, counter strip)
    n_k = max(2, int(round(L0 * 0.80 / 1.6)))
    for kb_i in range(n_k):
        bu0 = L0 * 0.10 + (L0 * 0.80) * kb_i / n_k + 0.14
        bu1 = L0 * 0.10 + (L0 * 0.80) * (kb_i + 1) / n_k - 0.14
        if bu1 - bu0 < 0.35:
            continue
        iy0, iy1 = y0 + 0.48, ye - 0.95
        quad_face(scene, fr0, bu0, bu1, iy0, iy1, 0.056, "ShopInteriorWarmDE" if kb_i % 2 == 0 else "ShopInteriorCoolDE")
        quad_face(scene, fr0, bu0, bu1, iy0, iy0 + 0.42, 0.060, "ShopShelfDarkDE")
        quad_face(scene, fr0, bu0, bu1, iy1 - 0.14, iy1 - 0.04, 0.060, "ShopInteriorWarmDE")
        for sb_i in range(3):
            gu = bu0 + (bu1 - bu0) * (sb_i + 0.5) / 3.0
            gw_ = (bu1 - bu0) / 3.0 * 0.32
            pm = ("ShopProduceGreenDE", "ShopProduceOrangeDE", "ShopProduceRedDE", "ShopProduceBlueDE")[(sb_i + kb_i) % 4]
            quad_face(scene, fr0, gu - gw_, gu + gw_, iy0 + 0.46, iy0 + 0.78, 0.063, pm)
    # Cycle 10: bespoke kiosk shopfront joinery (the generic pass is skipped for heroes):
    # frame head/jambs, proud mullions, transom, projecting sill, 3D shelf ledgers + glazed door.
    _gu0, _gu1 = L0 * 0.10, L0 * 0.90
    _gy0, _gy1 = y0 + 0.35, ye - 0.75
    quad_face(scene, fr0, _gu0, _gu1, _gy1, _gy1 + 0.14, 0.085, "DarkMetalFrameDE")
    quad_face(scene, fr0, _gu0, _gu0 + 0.10, _gy0 - 0.11, _gy1 + 0.14, 0.085, "DarkMetalFrameDE")
    quad_face(scene, fr0, _gu1 - 0.10, _gu1, _gy0 - 0.11, _gy1 + 0.14, 0.085, "DarkMetalFrameDE")
    quad_face(scene, fr0, _gu0 - 0.07, _gu1 + 0.07, _gy0 - 0.20, _gy0 - 0.11, 0.145, "DarkMetalFrameDE")
    for _k in range(1, n_k):
        _um = L0 * 0.10 + (L0 * 0.80) * _k / n_k
        quad_face(scene, fr0, _um - 0.045, _um + 0.045, _gy0, _gy1, 0.088, "DarkMetalFrameDE")
    quad_face(scene, fr0, _gu0, _gu1, _gy0 + (_gy1 - _gy0) * 0.74, _gy0 + (_gy1 - _gy0) * 0.74 + 0.055, 0.087, "DarkMetalFrameDE")
    # 3D GalvSteel shelf ledger bars at both shelf heights
    for _ys in (y0 + 0.48 + 0.42, y0 + 0.48 + 0.78):
        _lx = fr0["p0"][0] + fr0["ux"] * (0.5 * (_gu0 + _gu1)) + fr0["nx"] * 0.082
        _lz = fr0["p0"][1] + fr0["uz"] * (0.5 * (_gu0 + _gu1)) + fr0["nz"] * 0.082
        add_oriented_bar(scene, _lx, _ys + 0.022, _lz, yaw0, (_gu1 - _gu0) - 0.18, 0.075, 0.036, "GalvSteelDE")
    # central glazed entrance door (frame + THA7 leaf + push bar)
    _du0 = L0 * 0.10 + (L0 * 0.80) * (n_k // 2) / n_k + 0.16
    _du1 = L0 * 0.10 + (L0 * 0.80) * (n_k // 2 + 1) / n_k - 0.16
    quad_face(scene, fr0, _du0, _du1, _gy0, _gy1 + 0.02, 0.092, "DarkMetalFrameDE")
    quad_face(scene, fr0, _du0 + 0.10, _du1 - 0.10, _gy0 + 0.12, _gy1 - 0.14, 0.097, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
    quad_face(scene, fr0, _du0 + 0.10, _du1 - 0.10, _gy0 + 0.82, _gy0 + 0.89, 0.104, "GalvSteelDE")
    # Cycle 12: full sloped red awning with front valance, end cheeks and steel support arms
    add_sloped_awning(scene, fr0, L0 * 0.08, L0 * 0.92, ye - 0.72, ye - 1.02,
                      depth_front=0.85, valance=0.26, mat="ShopRedAwningDE")
    # slim awning cassette box against the wall
    add_oriented_bar(scene, fr0["p0"][0] + fr0["ux"] * (L0 * 0.5) + fr0["nx"] * 0.13,
                     ye - 0.70, fr0["p0"][1] + fr0["uz"] * (L0 * 0.5) + fr0["nz"] * 0.13,
                     yaw0, L0 * 0.86, 0.14, 0.18, "ShopRedAwningDE")
    try:
        skey = make_shop_sign_fit(scene, "KIOSK ARNIMSTRASSE", bg_rgb=(176, 36, 30), fg_rgb=(252, 246, 230))
        sx = fr0["p0"][0] + fr0["ux"] * (L0 * 0.5) + fr0["nx"] * 0.16
        sz = fr0["p0"][1] + fr0["uz"] * (L0 * 0.5) + fr0["nz"] * 0.16
        _sw_k = min(3.3, L0 * 0.70)
        add_sign_quad(scene, sx, ye - 0.44, sz, yaw0, _sw_k, _sw_k / 5.333, skey)
    except Exception as exc:
        print("[KS-078] kiosk sign skip:", exc)


def build_schule_hero(scene, bh, bld):
    """Schule Bossental (8225,-9442): sand-brick school, tall multipane classroom windows
    with deep stone surrounds, brick string courses, entrance canopy + sign."""
    y0 = bh.plinth_top_y
    ye = bh.eave_y
    faces = bh_edges(bh)
    for rank, (fk, L) in enumerate(faces[:4]):
        fr = bh.faces[fk]
        if L < 4.0:
            continue
        yaw_f = math.atan2(-fr["uz"], fr["ux"])
        # Banded string courses
        for frac in (0.36, 0.72):
            if bh.floors >= 2:
                yy = y0 + (ye - y0) * frac
                quad_face(scene, fr, 0.0, L, yy - 0.11, yy + 0.11, 0.06, "PlasterCreamBrightDE")
        # Tall multi-leaf classroom windows (deep 3D frames, 2 rows, wide bays)
        nb_w = max(2, min(6, int(round(L / 3.4))))
        usable = max(1.2, L - 1.6)
        ww = min(2.25, usable / nb_w * 0.66)
        for fl in range(bh.floors):
            fy0 = y0 + fl * bh.floor_h + 0.84
            fh = min(2.05, bh.floor_h - 1.12)
            for b in range(nb_w):
                uc = 0.8 + usable * (b + 0.5) / nb_w
                emit_window(scene, fr, uc, fy0, ww, fh, "WhiteFrameDE" if rank % 2 == 0 else "DarkMetalFrameDE",
                            style="deep2")
        if rank == 0 and L >= 6.0:
            try:
                skey = make_shop_sign_fit(scene, "SCHULE BOSSENTAL", bg_rgb=(30, 54, 92), fg_rgb=(248, 246, 240))
                sx = fr["p0"][0] + fr["ux"] * (L * 0.5) + fr["nx"] * 0.15
                sz = fr["p0"][1] + fr["uz"] * (L * 0.5) + fr["nz"] * 0.15
                add_sign_quad(scene, sx, ye - 0.55, sz, yaw_f, min(5.6, L * 0.42), 0.60, skey)
            except Exception as exc:
                print("[KS-078] schule sign skip:", exc)
            # Entrance canopy + glazed double door
            um = L * 0.5
            ex = fr["p0"][0] + fr["ux"] * um + fr["nx"] * 1.1
            ez = fr["p0"][1] + fr["uz"] * um + fr["nz"] * 1.1
            if not is_asphalt(scene.fsb, ex, ez):
                add_oriented_bar(scene, ex, y0 + 2.75, ez, yaw_f, 4.0, 2.0, 0.16, "concrete_conc")
                for sgn in (-1.65, 1.65):
                    add_world_cyl(scene, ex + math.cos(yaw_f) * sgn, ez - math.sin(yaw_f) * sgn,
                                  y0 - 0.3, y0 + 2.68, 0.085, "GalvSteelDE", segs=8)
                quad_face(scene, fr, um - 0.95, um + 0.95, y0 + 0.08, y0 + 2.34, 0.095, "DarkMetalFrameDE")
                quad_face(scene, fr, um - 0.80, um + 0.80, y0 + 0.22, y0 + 2.20, 0.102, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
                quad_face(scene, fr, um - 0.035, um + 0.035, y0 + 0.16, y0 + 2.28, 0.108, "GalvSteelDE")
    # Rooftop ventilation units + skylight band so flat school roof reads detailed from 45 deg
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in bh.footprint])
    for k in (-1, 1):
        hx = cx + k * 4.5
        hz = cz + k * 1.5
        if not is_asphalt(scene.fsb, hx, hz):
            add_world_box(scene, hx - 1.2, ye + 0.10, hz - 0.9, hx + 1.2, ye + 0.95, hz + 0.9, "GalvSteelDE", skip_bottom=False)


def build_kita_hero(scene, bh, bld):
    """Kindertagesstaette (8172,-9358): flat-roof 2-storey bright cream daycare with wide colourful
    deep-framed ribbon windows, timber-slat accent panels, playful colour blocks and canopy."""
    y0 = bh.plinth_top_y
    ye = bh.eave_y
    faces = bh_edges(bh)
    col_mats = ["LidlYellowDE", "KVGGreenDE", "ShopBlueAwningDE", "BerghofWoodDE"]
    for rank, (fk, L) in enumerate(faces[:4]):
        fr = bh.faces[fk]
        if L < 4.0:
            continue
        # Wide deep-framed ribbon windows per floor (multi-mullion casements)
        for fl in range(bh.floors):
            fy0 = y0 + fl * bh.floor_h + 0.78
            fh = min(1.55, bh.floor_h - 1.15)
            nseg = max(2, min(5, int(round(L / 4.4))))
            for b in range(nseg):
                uc = 0.8 + (L - 1.6) * (b + 0.5) / nseg
                ww = min(2.65, (L - 1.6) / nseg * 0.68)
                emit_window(scene, fr, uc, fy0, ww, fh, "WhiteFrameDE", style="deep2")
        # Colour accent band on short end walls
        if rank >= 2:
            cm = col_mats[rank % len(col_mats)]
            quad_face(scene, fr, 0.4, max(0.8, L - 0.4), ye - 0.95, ye - 0.35, 0.09, cm)
        if rank == 0 and L >= 8.0:
            um = L * 0.5
            yaw_f = math.atan2(-fr["uz"], fr["ux"])
            ex = fr["p0"][0] + fr["ux"] * um + fr["nx"] * 1.35
            ez = fr["p0"][1] + fr["uz"] * um + fr["nz"] * 1.35
            if not is_asphalt(scene.fsb, ex, ez):
                add_oriented_bar(scene, ex, y0 + 2.7, ez, yaw_f, 5.2, 2.1, 0.18, "BerghofWoodDE")
                for sgn in (-2.2, 2.2):
                    add_world_cyl(scene, ex + math.cos(yaw_f) * sgn, ez - math.sin(yaw_f) * sgn, y0 - 0.3, y0 + 2.64, 0.08, "GalvSteelDE", segs=7)
                # timber slat detail on canopy fascia
                for kk in range(9):
                    sxk = ex + math.cos(yaw_f) * (-2.3 + kk * 0.575)
                    szk = ez - math.sin(yaw_f) * (-2.3 + kk * 0.575)
                    add_oriented_bar(scene, sxk, y0 + 2.82, szk, yaw_f + math.pi * 0.5, 1.95, 0.06, 0.08, "PergolaTimberDE")
            try:
                skey = make_shop_sign_fit(scene, "KITA FASANENHOF", bg_rgb=(228, 160, 26), fg_rgb=(40, 34, 24))
                sx = fr["p0"][0] + fr["ux"] * um + fr["nx"] * 0.14
                sz = fr["p0"][1] + fr["uz"] * um + fr["nz"] * 0.14
                add_sign_quad(scene, sx, ye - 0.55, sz, yaw_f, 5.2, 0.62, skey)
            except Exception as exc:
                print("[KS-078] kita sign skip:", exc)
    # Rooftop play equipment / vents + PV strip
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in bh.footprint])
    for k in (-1, 1):
        hx = cx + k * 5.0
        hz = cz + k * 2.5
        if not is_asphalt(scene.fsb, hx, hz):
            add_world_box(scene, hx - 1.1, ye + 0.08, hz - 0.85, hx + 1.1, ye + 0.82, hz + 0.85, "GalvSteelDE", skip_bottom=False)
    if not is_asphalt(scene.fsb, cx + 3.5, cz - 2.2):
        add_world_box(scene, cx + 1.2, ye + 0.10, cz - 4.2, cx + 7.8, ye + 0.22, cz - 1.6, "PVPanelDarkDE", skip_bottom=False)


def build_tower_hero(scene, bh, bld):
    """Bromeisstrasse 28-29 m high-rise apartment towers: white-grey concrete slabs with
    continuous balcony stacks (deep-framed French doors + flower boxes), intervening deep-framed
    casement windows, stairwell glazing strip and roof penthouse."""
    y0 = bh.plinth_top_y
    ye = bh.eave_y
    n_edges = len(bh.footprint)
    faces = bh_edges(bh)
    frame_m = "WhiteFrameDE" if len(faces) % 2 == 0 else "DarkMetalFrameDE"
    # Two longest faces: continuous stacked balconies + deep French doors + intervening deep windows
    for rank, (fk, L) in enumerate(faces[:4]):
        fr = bh.faces[fk]
        yaw_f = math.atan2(-fr["uz"], fr["ux"])
        if L < 5.5:
            continue
        if rank < 2:
            ncols = max(2, min(4, int(round(L / 4.2))))
            cols_u = [L * (0.14 + 0.72 * (k + 0.5) / ncols) for k in range(ncols)]
            bw_ = 2.55
            # intervening standard bays between balcony columns
            gap_cols = []
            for k_g in range(ncols - 1):
                gap_u = 0.5 * (cols_u[k_g] + cols_u[k_g + 1])
                if (cols_u[k_g + 1] - cols_u[k_g]) >= 3.0:
                    gap_cols.append(gap_u)
            if cols_u[0] >= 2.9:
                gap_cols.append(cols_u[0] * 0.5)
            if (L - cols_u[-1]) >= 2.9:
                gap_cols.append(0.5 * (cols_u[-1] + L))
            dh_fr = min(2.22, bh.floor_h - 0.52)
            for fl in range(bh.floors):
                wy_b = y0 + fl * bh.floor_h
                if fl >= 1:
                    for uc in cols_u:
                        wx_b = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.72
                        wz_b = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.72
                        add_oriented_bar(scene, wx_b, wy_b - 0.10, wz_b, yaw_f, bw_, 1.30, 0.17, "PlasterWhiteDE")
                        add_oriented_bar(scene, wx_b + fr["nx"] * 0.58, wy_b + 0.82, wz_b + fr["nz"] * 0.58,
                                         yaw_f, bw_, 0.08, 0.98, "SafetyRailDarkDE")
                        # Flower box strip on top of rail
                        add_oriented_bar(scene, wx_b + fr["nx"] * 0.56, wy_b + 1.36, wz_b + fr["nz"] * 0.56,
                                         yaw_f, bw_ - 0.25, 0.22, 0.20, "ShopGreenAwningDE")
                        # Deep-framed French balcony door + flanking glazing behind the balcony
                        emit_window(scene, fr, uc, wy_b + 0.12, 1.72, dh_fr, frame_m, style="deep2")
                    for uc_g in gap_cols:
                        emit_window(scene, fr, uc_g, wy_b + 0.88, 1.22, min(1.42, bh.floor_h - 1.18), frame_m, style="deep2")
                else:
                    # Ground floor: entrance glazing bay in middle, deep windows at other columns
                    for k_c, uc in enumerate(cols_u):
                        if k_c == ncols // 2:
                            quad_face(scene, fr, uc - 0.85, uc + 0.85, wy_b + 0.12, wy_b + 2.34, 0.085, "DarkMetalFrameDE")
                            quad_face(scene, fr, uc - 0.72, uc + 0.72, wy_b + 0.24, wy_b + 2.20, 0.092, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
                            quad_face(scene, fr, uc - 0.035, uc + 0.035, wy_b + 0.18, wy_b + 2.28, 0.098, frame_m)
                        else:
                            emit_window(scene, fr, uc, wy_b + 0.90, 1.32, min(1.44, bh.floor_h - 1.25), frame_m, style="deep2")
        else:
            # Secondary end faces: deep-framed stairwell/flank windows
            ncols = max(2, min(3, int(round(L / 4.6))))
            for fl in range(bh.floors):
                wy_b = y0 + fl * bh.floor_h
                for k_c in range(ncols):
                    uc = L * (0.5 + (k_c - (ncols - 1) * 0.5) * (0.62 / max(1, ncols - 1)) if ncols > 1 else 0.5)
                    if abs(uc - L * 0.5) < 1.0:
                        continue  # central stairwell strip emitted below
                    emit_window(scene, fr, uc, wy_b + 0.92, 1.14, min(1.36, bh.floor_h - 1.22), frame_m, style="deep")
    # Narrow end faces (rank >= 4): vertical glazed stairwell strip
    for k in range(4, min(7, len(faces))):
        fk, L = faces[k]
        fr = bh.faces[fk]
        if L < 3.2:
            continue
        yaw_f = math.atan2(-fr["uz"], fr["ux"])
        uc = L * 0.5
        wx_s = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.07
        wz_s = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.07
        # Vertical glazed stairwell strip with landing transoms
        add_oriented_bar(scene, wx_s, (y0 + ye) * 0.5, wz_s, yaw_f, 1.55, 0.09, ye - y0 - 0.6, "THA7WindowAtlasDE")
        add_oriented_bar(scene, wx_s + fr["nx"] * 0.03, (y0 + ye) * 0.5, wz_s + fr["nz"] * 0.03, yaw_f, 0.12, 0.10, ye - y0 - 0.5, "WhiteFrameDE")
        add_oriented_bar(scene, wx_s + fr["nx"] * 0.045, (y0 + ye) * 0.5, wz_s + fr["nz"] * 0.045, yaw_f, 1.72, 0.14, 0.16, "WhiteFrameDE")
        for fl in range(1, bh.floors):
            add_oriented_bar(scene, wx_s + fr["nx"] * 0.045, y0 + fl * bh.floor_h, wz_s + fr["nz"] * 0.045, yaw_f, 1.72, 0.14, 0.12, "WhiteFrameDE")
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in bh.footprint])
    if not is_asphalt(scene.fsb, cx, cz):
        add_world_box(scene, cx - 2.2, ye + 0.10, cz - 2.0, cx + 2.2, ye + 2.25, cz + 2.0, "plaster_grey_de", skip_bottom=False)
        # Rooftop PV strip beside penthouse
        add_world_box(scene, cx - 4.2, ye + 0.16, cz - 1.4, cx - 2.6, ye + 0.26, cz + 2.2, "PVPanelDarkDE", skip_bottom=False)


def build_commercial_hall_hero(scene, bh, bld):
    """Large flat-roof commercial/industrial halls (Ihringshaeuser Str.): parapet band, oriented
    rooftop skylight rows + HVAC + PV, loading dock doors on non-shop faces, and showroom glazing
    wrap on street sides. Uses face basis (ux, uz) so roof arrays align with the real hall."""
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in bh.footprint])
    y0 = bh.plinth_top_y
    ye = bh.eave_y
    faces = bh_edges(bh)
    area = float(bld.get("area_m2") or 500.0)
    fr0 = bh.faces[faces[0][0]]
    L0 = fr0["L"]
    ux, uz, nx, nz = fr0["ux"], fr0["uz"], fr0["nx"], fr0["nz"]
    yaw0 = math.atan2(-uz, ux)
    bid = str(bld.get("id") or "")
    is_shop_hall = bid in ("way/202308370", "way/202308358", "way/273311598")
    # Parapet accent band around the top of the hall
    for fk, Lf in faces[:4]:
        if Lf >= 6.0:
            quad_face(scene, bh.faces[fk], 0.3, Lf - 0.3, ye - 0.62, ye - 0.20, 0.09, "PlasterWhiteDE" if not is_shop_hall else "LidlBlueDE")
            if is_shop_hall:
                quad_face(scene, bh.faces[fk], 0.3, Lf - 0.3, ye - 0.78, ye - 0.62, 0.10, "LidlRedDE")
    # Cycle 9: main street-facing showroom (face 0) interior depth hints for shop halls — glazed band
    # with per-bay warm/cool backlight, dark shelf silhouettes, ceiling light bar and 3D shelf ledgers
    if is_shop_hall and L0 >= 8.0:
        u0_s, u1_s = L0 * 0.07, L0 * 0.93
        gh_s = min(3.0, bh.floor_h - 0.42)
        quad_face(scene, fr0, u0_s, u1_s, y0 + 0.14, y0 + gh_s, 0.05, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
        n_s = max(4, int(round((u1_s - u0_s) / 3.1)))
        bw_s = (u1_s - u0_s) / n_s
        door_b_s = n_s // 2
        prod_s = ("ShopProduceGreenDE", "ShopProduceOrangeDE", "ShopProduceRedDE", "ShopProduceBlueDE")
        for kb_i in range(n_s):
            if kb_i == door_b_s:
                continue
            bu0 = u0_s + bw_s * kb_i + 0.24
            bu1 = u0_s + bw_s * (kb_i + 1) - 0.24
            if bu1 - bu0 < 0.7:
                continue
            gi0, gi1 = bu0, bu1
            iy0, iy1 = y0 + 0.34, y0 + gh_s - 0.20
            glow = "ShopInteriorWarmDE" if (kb_i + len(bid)) % 2 == 0 else "ShopInteriorCoolDE"
            quad_face(scene, fr0, gi0, gi1, iy0, iy1, 0.056, glow)
            quad_face(scene, fr0, gi0, gi1, iy1 - 0.28, iy1 - 0.12, 0.060, "ShopInteriorWarmDE")
            sh_top = iy0 + (iy1 - iy0) * 0.50
            quad_face(scene, fr0, gi0, gi1, iy0, sh_top, 0.060, "ShopShelfDarkDE")
            quad_face(scene, fr0, gi0, gi1, iy0 + 0.40, iy0 + 0.48, 0.062, "DarkMetalFrameDE")
            quad_face(scene, fr0, gi0, gi1, iy0 + 0.84, iy0 + 0.92, 0.062, "DarkMetalFrameDE")
            # 3D GalvSteel shelf ledger bars proud of the glazing
            yaw_s0 = math.atan2(-fr0["uz"], fr0["ux"])
            for ys_led in (iy0 + 0.48, iy0 + 0.92):
                lx_ = fr0["p0"][0] + fr0["ux"] * (0.5 * (gi0 + gi1)) + fr0["nx"] * 0.085
                lz_ = fr0["p0"][1] + fr0["uz"] * (0.5 * (gi0 + gi1)) + fr0["nz"] * 0.085
                add_oriented_bar(scene, lx_, ys_led + 0.02, lz_, yaw_s0, gi1 - gi0 - 0.10, 0.075, 0.036, "GalvSteelDE")
            nb_s = 3 if (gi1 - gi0) < 2.2 else 4
            for sb_i in range(nb_s):
                gu = gi0 + (gi1 - gi0) * (sb_i + 0.5) / nb_s
                gw_ = (gi1 - gi0) / nb_s * 0.34
                pm = prod_s[(sb_i + kb_i + len(bid)) % len(prod_s)]
                quad_face(scene, fr0, gu - gw_, gu + gw_, iy0 + 0.94, iy0 + 0.94 + (iy1 - iy0) * 0.15, 0.063, pm)
                quad_face(scene, fr0, gu - gw_, gu + gw_, iy0 + 0.02, iy0 + 0.38, 0.063, "ShopShelfDarkDE")
        fmat_s = "DarkMetalFrameDE"
        quad_face(scene, fr0, u0_s, u1_s, y0 + gh_s, y0 + gh_s + 0.18, 0.085, fmat_s)
        quad_face(scene, fr0, u0_s, u0_s + 0.12, y0 + 0.14, y0 + gh_s, 0.085, fmat_s)
        quad_face(scene, fr0, u1_s - 0.12, u1_s, y0 + 0.14, y0 + gh_s, 0.085, fmat_s)
        nm_s = max(4, int(round((u1_s - u0_s) / 2.3)))
        for k in range(1, nm_s):
            um = u0_s + (u1_s - u0_s) * k / nm_s
            quad_face(scene, fr0, um - 0.048, um + 0.048, y0 + 0.14, y0 + gh_s, 0.089, fmat_s)
        quad_face(scene, fr0, u0_s, u1_s, y0 + gh_s * 0.78, y0 + gh_s * 0.78 + 0.06, 0.088, fmat_s)
        # glazed showroom entrance door in central bay
        dbu0 = u0_s + bw_s * door_b_s + 0.20
        dbu1 = u0_s + bw_s * (door_b_s + 1) - 0.20
        quad_face(scene, fr0, dbu0, dbu1, y0 + 0.14, y0 + min(2.42, gh_s - 0.06), 0.092, "DarkMetalFrameDE")
        quad_face(scene, fr0, dbu0 + 0.12, dbu1 - 0.12, y0 + 0.30, y0 + min(2.28, gh_s - 0.20), 0.096, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
        quad_face(scene, fr0, dbu0 + 0.12, dbu1 - 0.12, y0 + 1.02, y0 + 1.10, 0.104, "GalvSteelDE")
        # Cycle 10: brand fascia band + correctly-sized shop board (replaces the generic pass'
        # single face-length stretched sign; board aspect matches the PIL texture aspect)
        try:
            fy0 = y0 + gh_s + 0.30
            if bid == "way/202308370":
                strip_mat = "ShopRedAwningDE"
                boards = ((0.34, 5.6, 1.40, make_rewe_sign_tex(scene)),
                          (0.76, 3.4, 1.19, make_kik_sign_tex(scene)))
            elif bid == "way/202308358":
                strip_mat = "LidlBlueDE"
                boards = ((0.42, 7.2, 1.80, make_generic_sign_tex(scene, "ShopSign_autocenter", "AUTO-CENTER WAHL", (22, 42, 86), (248, 250, 252), accent_rgb=(210, 36, 36), subtext="FORD SERVICE - IHRINGSHAEUSER STR. 153-159")),)
            else:
                strip_mat = "KVGGreenDE"
                boards = ((0.40, 7.2, 1.80, make_generic_sign_tex(scene, "ShopSign_waldhoff", "WALDHOFF", (20, 82, 52), (248, 246, 238), accent_rgb=(230, 190, 40), subtext="GROSSHANDEL - FOOD SERVICE")),)
            # full-length brand fascia strip + slim white cornice line above it
            quad_face(scene, fr0, u0_s, u1_s, fy0 - 0.10, fy0 + 0.82, 0.10, strip_mat)
            quad_face(scene, fr0, u0_s, u1_s, fy0 + 0.82, fy0 + 0.90, 0.108, "PlasterWhiteDE")
            quad_face(scene, fr0, u0_s, u1_s, fy0 - 0.20, fy0 - 0.10, 0.108, "PlasterWhiteDE")
            for _bfrac, _bw, _bh, _bmat in boards:
                _uc = u0_s + (u1_s - u0_s) * _bfrac
                quad_face(scene, fr0, _uc - _bw * 0.5 - 0.10, _uc + _bw * 0.5 + 0.10,
                          fy0 - 0.07, fy0 + 0.79, 0.112, "DarkMetalFrameDE")
                quad_face(scene, fr0, _uc - _bw * 0.5, _uc + _bw * 0.5,
                          fy0 - 0.02, fy0 + 0.74, 0.120, _bmat)
        except Exception as exc:
            print("[KS-078] hall sign skip:", exc)
    # Loading bay rolling doors: on 3rd face for shop halls (keeps main showroom faces clear),
    # longest face otherwise.
    load_fk = faces[2][0] if (is_shop_hall and len(faces) > 2) else faces[0][0]
    fr_ld = bh.faces[load_fk]
    Ll = fr_ld["L"]
    n_bays = max(1, min(5, int(Ll / 14.0)))
    for k in range(n_bays):
        uc = 3.0 + (Ll - 6.0) * (k + 0.5) / n_bays
        u0, u1 = uc - 1.5, uc + 1.5
        quad_face(scene, fr_ld, u0, u1, y0 + 0.05, y0 + min(3.6, bh.floor_h - 0.3), 0.045, "GarageDoorSteelDE")
        quad_face(scene, fr_ld, u0 - 0.12, u0, y0 + 0.05, y0 + min(3.6, bh.floor_h - 0.3), 0.055, "DarkMetalFrameDE")
        quad_face(scene, fr_ld, u1, u1 + 0.12, y0 + 0.05, y0 + min(3.6, bh.floor_h - 0.3), 0.055, "DarkMetalFrameDE")
    # Second showroom bay on face 1 for shop halls (wrap-around glazing + awning + entrance)
    if is_shop_hall and len(faces) > 1:
        fr1 = bh.faces[faces[1][0]]
        L1 = fr1["L"]
        if L1 >= 8.0:
            u0, u1 = L1 * 0.08, L1 * 0.92
            gh = min(3.0, bh.floor_h - 0.45)
            quad_face(scene, fr1, u0, u1, y0 + 0.14, y0 + gh, 0.05, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
            n_int = max(3, int(round((u1 - u0) / 3.2)))
            for kb_i in range(n_int):
                bu0 = u0 + (u1 - u0) * kb_i / n_int + 0.28
                bu1 = u0 + (u1 - u0) * (kb_i + 1) / n_int - 0.28
                quad_face(scene, fr1, bu0, bu1, y0 + 0.36, y0 + gh - 0.30, 0.056, "ShopInteriorWarmDE" if kb_i % 2 == 0 else "ShopInteriorCoolDE")
                quad_face(scene, fr1, bu0, bu1, y0 + 0.36, y0 + 0.86, 0.059, "ShopShelfDarkDE")
                quad_face(scene, fr1, bu0, bu1, y0 + gh - 0.52, y0 + gh - 0.40, 0.060, "ShopInteriorWarmDE")
                # Cycle 9: shelf ledger + produce hint on the wrap-around showroom
                yaw_s1 = math.atan2(-fr1["uz"], fr1["ux"])
                for ys_l1 in (y0 + 0.86,):
                    lx1 = fr1["p0"][0] + fr1["ux"] * (0.5 * (bu0 + bu1)) + fr1["nx"] * 0.083
                    lz1 = fr1["p0"][1] + fr1["uz"] * (0.5 * (bu0 + bu1)) + fr1["nz"] * 0.083
                    add_oriented_bar(scene, lx1, ys_l1 + 0.02, lz1, yaw_s1, max(0.4, bu1 - bu0 - 0.10), 0.07, 0.034, "GalvSteelDE")
                for sb1 in range(2):
                    gu1 = bu0 + (bu1 - bu0) * (sb1 + 0.5) / 2.0
                    gw1 = (bu1 - bu0) / 2.0 * 0.34
                    pm1 = ("ShopProduceGreenDE", "ShopProduceOrangeDE", "ShopProduceRedDE", "ShopProduceBlueDE")[(sb1 + kb_i) % 4]
                    quad_face(scene, fr1, gu1 - gw1, gu1 + gw1, y0 + 0.92, y0 + 0.92 + max(0.14, (gh - 1.5) * 0.16), 0.063, pm1)
            fmat = "DarkMetalFrameDE"
            quad_face(scene, fr1, u0, u1, y0 + gh, y0 + gh + 0.18, 0.085, fmat)
            nm = max(3, int(round((u1 - u0) / 2.4)))
            for k in range(1, nm):
                um = u0 + (u1 - u0) * k / nm
                quad_face(scene, fr1, um - 0.05, um + 0.05, y0 + 0.14, y0 + gh, 0.088, fmat)
            # Cycle 10: wrap-around brand fascia + compact board on the secondary showroom face
            try:
                _fy = y0 + gh + 0.26
                _wmat = "ShopRedAwningDE" if bid == "way/202308370" else ("LidlBlueDE" if bid == "way/202308358" else "KVGGreenDE")
                quad_face(scene, fr1, u0, u1, _fy - 0.06, _fy + 0.54, 0.10, _wmat)
                quad_face(scene, fr1, u0, u1, _fy + 0.54, _fy + 0.60, 0.106, "PlasterWhiteDE")
                if bid == "way/202308370":
                    _sm, _sw_, _sh_ = make_rewe_sign_tex(scene), 4.2, 1.05
                elif bid == "way/202308358":
                    _sm, _sw_, _sh_ = make_generic_sign_tex(scene, "ShopSign_autocenter", "AUTO-CENTER WAHL", (22, 42, 86), (248, 250, 252), accent_rgb=(210, 36, 36), subtext="FORD SERVICE - IHRINGSHAEUSER STR. 153-159"), 5.4, 1.35
                else:
                    _sm, _sw_, _sh_ = make_generic_sign_tex(scene, "ShopSign_waldhoff", "WALDHOFF", (20, 82, 52), (248, 246, 238), accent_rgb=(230, 190, 40), subtext="GROSSHANDEL - FOOD SERVICE"), 5.4, 1.35
                _uc1 = u0 + (u1 - u0) * 0.50
                quad_face(scene, fr1, _uc1 - _sw_ * 0.5 - 0.08, _uc1 + _sw_ * 0.5 + 0.08, _fy - 0.03, _fy + 0.57, 0.112, "DarkMetalFrameDE")
                quad_face(scene, fr1, _uc1 - _sw_ * 0.5, _uc1 + _sw_ * 0.5, _fy + 0.01, _fy + 0.53, 0.120, _sm)
            except Exception as exc:
                print("[KS-078] hall wrap sign skip:", exc)
    # Rooftop oriented strip skylights + HVAC + PV array along the hall's long axis
    rtop = ye + 0.16
    n_sky = max(2, min(6, int(area / 450.0)))
    half_len = min(L0 * 0.36, 22.0)
    for k in range(n_sky):
        t_off = -half_len + (2.0 * half_len) * (k + 0.5) / n_sky
        lat = 3.4 if (k % 2 == 0) else -3.4
        hx = cx + ux * t_off + nx * lat
        hz = cz + uz * t_off + nz * lat
        if is_asphalt(scene.fsb, hx, hz):
            continue
        add_oriented_bar(scene, hx, rtop + 0.07, hz, yaw0, 3.2, 1.10, 0.16, "THA7WindowAtlasDE")
        add_oriented_bar(scene, hx, rtop + 0.03, hz, yaw0, 3.45, 1.30, 0.10, "DarkMetalFrameDE")
    for k in range(2):
        t_off = (-half_len * 0.5 + k * half_len)
        lat = -5.6 if k == 0 else 5.6
        hx = cx + ux * t_off + nx * lat
        hz = cz + uz * t_off + nz * lat
        if is_asphalt(scene.fsb, hx, hz):
            continue
        add_oriented_bar(scene, hx, rtop + 0.45, hz, yaw0, 2.4, 1.7, 0.90, "GalvSteelDE", uv_scale=1.0)
        add_oriented_bar(scene, hx, rtop + 0.96, hz, yaw0, 2.1, 1.4, 0.10, "DarkMetalFrameDE")
        add_world_cyl(scene, hx, hz, rtop + 0.94, rtop + 1.04, 0.56, "DarkMetalFrameDE", segs=10, cap_top=True)
    # PV array rows near the south edge of the roof
    for row_i in range(2):
        lat = 7.2 + row_i * 2.2
        for col_i in range(6):
            if half_len * 2.0 < 8.0:
                break
            t_off = -half_len + (2.0 * half_len) * (col_i + 0.5) / 6.0
            hx = cx + ux * t_off + nx * lat
            hz = cz + uz * t_off + nz * lat
            if is_asphalt(scene.fsb, hx, hz):
                continue
            add_oriented_bar(scene, hx, rtop + 0.12, hz, yaw0, 3.4, 1.75, 0.10, "PVPanelDarkDE")


# ---------------------------------------------------------------------------
# Tram corridor: embedded rails, catenary, platforms, railings, shelters
# ---------------------------------------------------------------------------
def _wpos_flat_quad(scene, corners_w, y_lift, mat, lift_base="road"):
    """Emit upward-facing quad hugging asphalt at +y_lift; corners_w are 4 world (x,z) in order."""
    pts = []
    for cx_, cz_ in corners_w:
        if not is_asphalt(scene.fsb, cx_, cz_):
            return False
        if lift_base == "road":
            ry = scene.fsb.surface_y(cx_, cz_, mode="road")
        else:
            ry = sample_ground_y(scene.fsb, cx_, cz_)
        pts.append(scene.to_local(cx_, ry + y_lift, cz_))
    # ensure up normal
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
    e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
    scene.mesh.add_quad_auto_uv(pts[0], pts[1], pts[2], pts[3], mat, force_up=True)
    return True


def _track_corridor_pts(fsb, pts, width, step=2.0):
    """Return list of (x, z, asph_frac) samples along an FSB track centreline, plus width.
    (Kept for debugging / catenary sampling.)"""
    out = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i][0], pts[i][2]
        x1, z1 = pts[i + 1][0], pts[i + 1][2]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.05:
            continue
        n = max(1, int(math.ceil(L / step)))
        dx, dz = x1 - x0, z1 - z0
        nx, nz = -dz / L, dx / L
        for k in range(n):
            t0, t1 = k / float(n), (k + 1) / float(n)
            ax_, az_ = x0 + dx * t0, z0 + dz * t0
            bx_, bz_ = x0 + dx * t1, z0 + dz * t1
            mxp, mzp = 0.5 * (ax_ + bx_), 0.5 * (az_ + bz_)
            a_pts = [(mxp + nx * o, mzp + nz * o) for o in (-width * 0.5, 0.0, width * 0.5)]
            f = sum(1 for q in a_pts if is_asphalt(fsb, q[0], q[1])) / 3.0
            out.append((mxp, mzp, nx, nz, f))
    return out


def _emit_quad_ground(scene, corners_w, mat, lift=0.010, road_lift=0.016, force_rm=False):
    """Emit a flat quad hugging either asphalt (+road_lift, RM_*) or live ground (+lift)."""
    asph = [is_asphalt(scene.fsb, q[0], q[1]) for q in corners_w]
    if all(asph):
        if _wpos_flat_quad(scene, corners_w, road_lift, mat):
            return 1
        return 0
    if any(asph):
        return 0
    lpts = []
    for cx_, cz_ in corners_w:
        yy = sample_ground_y(scene.fsb, cx_, cz_) + lift
        lpts.append(scene.to_local(cx_, yy, cz_))
    e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1])
    e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0:
        lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
    scene.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, force_up=True)
    return 1


def add_tram_rails(scene, tram_rails, box=None, track_gauge=1.435):
    """Cycle 5: TRUE recessed flangeway track rendering along every FSB track centreline.
    For railhead half-distance hh:
      - two polished steel railheads (RM_TramRailSteel) at +/- hh, each 0.075 m wide
      - dark recessed flangeway groove (RM_TramGrooveDE) inside each railhead (0.05 m)
      - optional outer concrete/tarmac shoulder strips are skipped (real embedded track flushes to paving)
      - check rails (RM_TramCheckRailDE) inside the gauge on sharp curves / junction approaches
      - turnout blades + frog diagonal bars computed in add_tram_turnouts()
    All quads over GM_ASPHALT use RM_* materials lifted +0.016 m => audit-clean (wheel_sink == 0, road_hits == 0).
    Geometry collapses to 1 quad when far outside `box`, and is clipped to block box to avoid duplication."""
    added = 0
    hh = track_gauge * 0.5
    for rail in tram_rails:
        pts = rail.get("pts") or []
        rid = rail.get("rail_idx")
        for i in range(len(pts) - 3):
            x0, _, z0 = pts[i]
            x1, _, z1 = pts[i + 1]
            dx, dz = x1 - x0, z1 - z0
            L = math.hypot(dx, dz)
            if L < 0.2:
                continue
            if box is not None:
                mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
                if not (box[0] - 1.0 <= mx <= box[1] + 1.0 and box[2] - 1.0 <= mz <= box[3] + 1.0):
                    continue
            # local tangent/normal; also average with neighbouring segment to smooth bends
            nx, nz = -dz / L, dx / L
            # curvature estimate for check rails: angle between segment i and i+1
            x2, _, z2 = pts[i + 2]
            dx2, dz2 = x2 - x1, z2 - z1
            L2 = math.hypot(dx2, dz2)
            turn = abs(dx * dz2 - dz * dx2) / max(1e-6, L * L2)
            nsub = max(1, int(math.ceil(L / 3.2)))
            for k in range(nsub):
                t0, t1 = k / float(nsub), (k + 1) / float(nsub)
                ax_, az_ = x0 + dx * t0, z0 + dz * t0
                bx_, bz_ = x0 + dx * t1, z0 + dz * t1
                if box is not None:
                    mx, mz = 0.5 * (ax_ + bx_), 0.5 * (az_ + bz_)
                    if not (box[0] - 0.5 <= mx <= box[1] + 0.5 and box[2] - 0.5 <= mz <= box[3] + 0.5):
                        continue
                def strip(off_a, off_b, mat, lift_g=0.010, lift_r=0.016):
                    nonlocal added
                    qa = [(ax_ + nx * off_a, az_ + nz * off_a), (ax_ + nx * off_b, az_ + nz * off_b),
                          (bx_ + nx * off_b, bz_ + nz * off_b), (bx_ + nx * off_a, bz_ + nz * off_a)]
                    added += _emit_quad_ground(scene, qa, mat, lift=lift_g, road_lift=lift_r)
                # Left railhead pair (head + inner groove) and right railhead pair
                for sgn in (-1.0, 1.0):
                    base = sgn * hh
                    # steel railhead 0.078 m wide
                    strip(base - 0.039, base + 0.039, "RM_TramRailSteel", lift_g=0.011, lift_r=0.016)
                    # dark flangeway groove on gauge side of the railhead (0.052 m)
                    groove_off = base - sgn * 0.039
                    strip(groove_off, groove_off - sgn * 0.052, "RM_TramGrooveDE", lift_g=0.008, lift_r=0.011)
                # check rails inside the gauge only on tight curves / wye approaches
                if turn > 0.075 or rid in (1012, 1013):
                    for sgn in (-1.0, 1.0):
                        chk = sgn * (hh - 0.20)
                        strip(chk - 0.026, chk + 0.026, "RM_TramCheckRailDE", lift_g=0.011, lift_r=0.016)
    print(f"  [tram] embedded grooved flangeway track: {added} RM_ quads (gauge {track_gauge})")
    return added


def add_tram_turnouts(scene, fsb_j, box=None):
    """Switch blades, frog diamonds and crossover link rails at the tram wye junctions:
    - Arnimstrasse junction (7949.9,-9601.4): rails 914/960 splitting into 915 (loop) and 959 (return)
    - Ihringshaeuser loop west wye (7981.9,-9656.3): approach tails 1012/1013 merging from loop rails 700/956
    - Loop east apex (8070.9,-9688.6): 700/956 U-turn junction.
    Emitted as RM_TramRailSteel / RM_TramGrooveDE strips following the real FSB rails (lift gates hold)."""
    rails = {r["rail_idx"]: r["pts"] for r in fsb_j.get("tram_rails", [])}
    def zx(pts, x):
        res = []
        for i in range(len(pts) - 1):
            x0, x1 = pts[i][0], pts[i + 1][0]
            if min(x0, x1) <= x <= max(x0, x1) and abs(x1 - x0) > 1e-6:
                t = (x - x0) / (x1 - x0)
                res.append(pts[i][2] + (pts[i + 1][2] - pts[i][2]) * t)
        return res[0] if res else None

    def zz_x(pts, z):
        res = []
        for i in range(len(pts) - 1):
            z0, z1 = pts[i][2], pts[i + 1][2]
            if min(z0, z1) <= z <= max(z0, z1) and abs(z1 - z0) > 1e-6:
                t = (z - z0) / (z1 - z0)
                res.append(pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t)
        return res[0] if res else None

    made = 0
    def link_strip(p0, p1, w, mat, lift_g=0.011, lift_r=0.017):
        nonlocal made
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 0.15:
            return
        nx, nz = -dz / L * w * 0.5, dx / L * w * 0.5
        qa = [(p0[0] + nx, p0[1] + nz), (p0[0] - nx, p0[1] - nz), (p1[0] - nx, p1[1] - nz), (p1[0] + nx, p1[1] + nz)]
        made += _emit_quad_ground(scene, qa, mat, lift=lift_g, road_lift=lift_r)

    # 1) Ihringshaeuser loop wye: diagonal crossover bars between 1012 (north tail) & 1013 (south tail)
    #    and connecting to the loop rails 700/956 at x ~ 7984..8014.
    r1012, r1013, r700, r956 = rails.get(1012, []), rails.get(1013, []), rails.get(700, []), rails.get(956, [])
    if r1012 and r1013:
        for x_sw in (7983.4, 7985.2, 7987.4):
            z12 = zx(r1012, x_sw)
            z13 = zx(r1013, x_sw)
            if z12 is not None and z13 is not None:
                # frog diamond: two diagonal crossing bars
                zmid = 0.5 * (z12 + z13)
                link_strip((x_sw - 0.55, z12), (x_sw + 0.55, z13), 0.075, "RM_TramRailSteel")
                link_strip((x_sw - 0.55, z13), (x_sw + 0.55, z12), 0.075, "RM_TramRailSteel")
                # centre point frog plate
                link_strip((x_sw, zmid - 0.40), (x_sw, zmid + 0.40), 0.16, "RM_TramCheckRailDE")
        # switch point blades along 1012/1013 converging toward the shared tip (7981.9,-9656.3)
        for x_sw in (7982.6, 7983.6, 7984.6):
            for rr in (r1012, r1013):
                zc = zx(rr, x_sw)
                if zc is None:
                    continue
                link_strip((x_sw, zc), (x_sw + 0.85, zc), 0.045, "RM_TramCheckRailDE")
    # 2) Link rails between 700 -> 1012 and 956 -> 1013 on the north approach (x 7995..8014)
    if r700 and r1012:
        for x_lk in range(7996, 8014, 3):
            z7 = zx(r700, x_lk); z12 = zx(r1012, x_lk)
            if z7 is not None and z12 is not None:
                d = abs(z7 - z12)
                if 0.6 < d < 4.2:
                    zm = 0.5 * (z7 + z12)
                    link_strip((x_lk - 0.5, zm - 0.04), (x_lk + 0.5, zm + 0.04), 0.06, "RM_TramGrooveDE", lift_g=0.008, lift_r=0.011)
    # 3) Arnimstrasse junction: 914/960 splitting into 915/959 around (7949.9,-9601.4)
    r914, r960, r915, r959 = rails.get(914, []), rails.get(960, []), rails.get(915, []), rails.get(959, [])
    if r915 and r959:
        for z_sw in (-9604.5, -9607.5, -9611.0):
            xa = zz_x(r915, z_sw); xb = zz_x(r959, z_sw)
            if xa is not None and xb is not None:
                xm = 0.5 * (xa + xb)
                link_strip((xa, z_sw), (xb, z_sw + 0.01), 0.07, "RM_TramRailSteel")
                link_strip((xm, z_sw - 0.32), (xm, z_sw + 0.32), 0.16, "RM_TramCheckRailDE")
            # point blades
            for rr in (r915, r959):
                xc = zz_x(rr, z_sw)
                if xc is not None:
                    link_strip((xc, z_sw), (xc, z_sw - 0.85), 0.045, "RM_TramCheckRailDE")
    # 4) Loop east apex U-turn: short radial tie bars between 700 and 956 near x 8064..8070
    if r700 and r956:
        for x_ap in (8064.0, 8066.5, 8069.0):
            z7 = zx(r700, x_ap); z9 = zx(r956, x_ap)
            if z7 is not None and z9 is not None and abs(z7 - z9) < 6.0:
                link_strip((x_ap, z7), (x_ap, z9), 0.07, "RM_TramGrooveDE", lift_g=0.008, lift_r=0.011)
    print(f"  [tram] turnouts / crossover blades: {made} RM_ quads")
    return made


def fit_loop_platform_edges(scene, poly_pts, edge_dirs, offset=0.30, step=2.0, n_side=3):
    """Generate a smooth multi-lane station grid fitted INSIDE an OSM platform polygon.
    poly_pts: ordered boundary polygon [(x,z),...]. edge_dirs: list of seed unit normals pointing
    to the principal curb edge(s). Returns (lanes, stations) where lanes is a list of
    (len(stations)) polylines from one curb side (index 0) to the other (index n_side-1)."""
    # centroid of polygon
    cx = sum(p[0] for p in poly_pts) / len(poly_pts)
    cz = sum(p[1] for p in poly_pts) / len(poly_pts)

    def ray_hit(px, pz, dx, dz):
        best = None
        for i in range(len(poly_pts)):
            ax_, az_ = poly_pts[i]
            bx_, bz_ = poly_pts[(i + 1) % len(poly_pts)]
            ex, ez = bx_ - ax_, bz_ - az_
            den = dx * ez - dz * ex
            if abs(den) < 1e-9:
                continue
            t = ((ax_ - px) * ez - (az_ - pz) * ex) / den
            s = ((ax_ - px) * dz - (az_ - pz) * dx) / den
            if t >= 0.0 and -1e-6 <= s <= 1.0 + 1e-6:
                if best is None or t < best:
                    best = t
        return best

    # principal axis from longest boundary edge
    best_e = max(range(len(poly_pts) - 1), key=lambda i: (poly_pts[i + 1][0] - poly_pts[i][0]) ** 2 + (poly_pts[i + 1][1] - poly_pts[i][1]) ** 2)
    ex, ez = poly_pts[best_e + 1][0] - poly_pts[best_e][0], poly_pts[best_e + 1][1] - poly_pts[best_e][1]
    el = math.hypot(ex, ez)
    tx, tz = ex / el, ez / el
    # ensure tangent points roughly +x
    if tx < 0:
        tx, tz = -tx, -tz
    nx_s, nz_s = -tz, tx  # one side normal
    if edge_dirs:
        sd = edge_dirs[0]
        if nx_s * sd[0] + nz_s * sd[1] < 0:
            nx_s, nz_s = -nx_s, -nz_s
    # sample stations along axis through centroid
    best_t0, best_t1 = 1e9, -1e9
    for p in poly_pts:
        tp = (p[0] - cx) * tx + (p[1] - cz) * tz
        best_t0 = min(best_t0, tp)
        best_t1 = max(best_t1, tp)
    # shrink ends by margin so end caps stay inside polygon
    end_m = 0.55
    t_a, t_b = best_t0 + end_m, best_t1 - end_m
    span = t_b - t_a
    n_st = max(2, int(round(span / step)) + 1)
    lanes = [[None] * n_st for _ in range(n_side)]
    for i in range(n_st):
        tt = t_a + span * i / float(n_st - 1)
        px, pz = cx + tx * tt, cz + tz * tt
        d_pos = ray_hit(px, pz, nx_s, nz_s)
        d_neg = ray_hit(px, pz, -nx_s, -nz_s)
        if d_pos is None or d_neg is None:
            continue
        d_pos = min(d_pos, d_neg + 0.0) if False else d_pos
        lo = -d_neg + offset
        hi = d_pos - offset
        if hi - lo < 0.5:
            mid = 0.5 * (lo + hi)
            lo, hi = mid - 0.25, mid + 0.25
        for j in range(n_side):
            u = lo + (hi - lo) * j / float(n_side - 1)
            lanes[j][i] = (px + nx_s * u, pz + nz_s * u)
    return lanes, (tx, tz, nx_s, nz_s, cx, cz)


def emit_poly_platform(scene, poly_pts, edge_dirs, name="island", deck_h=0.22, skirt=0.55,
                       tactile_sides=(0,), railing_sides=(), edge_mat="BordsteinGranitDE"):
    """Emit a raised granite-edged paver platform fitted inside an OSM platform polygon:
    - smooth 3-lane deck grid (elevation sampled from inner lanes, 3-pass moving average => curb_wavy=0)
    - granite border strips along the track-facing & outer edges + buried granite skirts all around
    - 3D granite curb face (0.22 m riser above ground)
    - yellow tactile strip inset 0.28 m from tactile_side curb edge
    - optional dark tubular safety railings on railing_sides (0/1 lane edges)
    Returns dict with lane centerline points (for shelter/bench placement) and deck top heights."""
    n_side = 3
    lanes, (tx, tz, nx_s, nz_s, cx, cz) = fit_loop_platform_edges(scene, poly_pts, edge_dirs, offset=0.34, step=2.6, n_side=n_side)
    n_st = len(lanes[0])
    # elevation per station from interior lanes (j=1 centre + neighbours) using median of sorted samples
    ys_raw = [None] * n_st
    for i in range(n_st):
        vals = []
        for j in range(n_side):
            q = lanes[j][i]
            if q is None:
                continue
            vals.append(sample_ground_y(scene.fsb, q[0], q[1]))
        if vals:
            vals.sort()
            ys_raw[i] = vals[len(vals) // 2] + deck_h
    # fill gaps + smooth 3 passes
    last = None
    for i in range(n_st):
        if ys_raw[i] is None:
            ys_raw[i] = last if last is not None else (min(v for v in ys_raw if v is not None) if any(v is not None for v in ys_raw) else 203.0)
        last = ys_raw[i]
    ys_c = list(ys_raw)
    for _ in range(3):
        ys_sm = list(ys_c)
        for i in range(n_st):
            lo_i, hi_i = max(0, i - 2), min(n_st, i + 3)
            ys_sm[i] = sum(ys_c[lo_i:hi_i]) / float(hi_i - lo_i)
        ys_c = ys_sm
    # force ends to match neighbours if within 6 cm (avoid end-step on curb PCA check)
    for idx_e in (0, 1):
        a, b = (0, 1) if idx_e == 0 else (n_st - 2, n_st - 1)
        if abs(ys_c[a] - ys_c[b]) > 0.03:
            ys_c[a] = ys_c[b] + max(-0.025, min(0.025, ys_c[a] - ys_c[b]))
    L3 = [[(lanes[j][i][0], ys_c[i], lanes[j][i][1]) if lanes[j][i] is not None else None for i in range(n_st)] for j in range(n_side)]
    # fill any missing lane points from neighbours
    for j in range(n_side):
        for i in range(n_st):
            if L3[j][i] is None:
                ref = L3[1][i] if L3[1][i] is not None else (L3[0][i] if L3[0][i] is not None else L3[n_side - 1][i])
                if ref is not None:
                    L3[j][i] = (ref[0], ys_c[i], ref[2])
    # 1) top deck quads across interior lanes (avoid asphalt strictly)
    def ok_off(q):
        return (not is_asphalt(scene.fsb, q[0], q[2])) and all(
            not is_asphalt(scene.fsb, q[0] + ox, q[2] + oz) for ox, oz in ((0.16, 0), (-0.16, 0), (0, 0.16), (0, -0.16)))
    made = 0
    for j in range(n_side - 1):
        for i in range(n_st - 1):
            q = (L3[j][i], L3[j + 1][i], L3[j + 1][i + 1], L3[j][i + 1])
            if any(p is None for p in q):
                continue
            if all(ok_off(p) for p in q):
                la, lb, lc, ld = [scene.to_local(*p) for p in q]
                scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "PlatformPaverDE", force_up=True)
                made += 1
    # 2) granite border strips on both outer lanes (curb edge width 0.22 m) + 3D outer skirt + end caps
    bw = 0.20
    for side_j, sign in ((0, 1.0), (n_side - 1, -1.0)):
        for i in range(n_st - 1):
            a = L3[side_j][i]; b = L3[side_j][i + 1]
            if a is None or b is None:
                continue
            # get adjacent interior lane to derive inward direction
            j_in = 1 if side_j == 0 else n_side - 2
            ai = L3[j_in][i]; bi = L3[j_in][i + 1]
            if ai is None or bi is None:
                continue
            def inward(p, pi):
                vx_, vz_ = pi[0] - p[0], pi[2] - p[2]
                vl = math.hypot(vx_, vz_) or 1.0
                return vx_ / vl, vz_ / vl
            ux0, uz0 = inward(a, ai)
            ux1, uz1 = inward(b, bi)
            a_in = (a[0] + ux0 * bw, a[1] + 0.018, a[2] + uz0 * bw)
            b_in = (b[0] + ux1 * bw, b[1] + 0.018, b[2] + uz1 * bw)
            if ok_off(a) and ok_off(b) and ok_off(a_in) and ok_off(b_in):
                la, lb, lc, ld = [scene.to_local(*p) for p in (a, a_in, b_in, b)]
                scene.mesh.add_quad_auto_uv(la, lb, lc, ld, edge_mat, force_up=True)
            # Cycle 6: segmented granite kerb stones — transverse joint gap every station (~2.6 m)
            # across the cap top + matching vertical joint on the curb riser face
            if i > 0 and ok_off(a) and ok_off(a_in):
                tx_, tz_ = b[0] - a[0], b[2] - a[2]
                tl_ = math.hypot(tx_, tz_) or 1.0
                jt = 0.020
                jx, jz = tx_ / tl_ * jt, tz_ / tl_ * jt
                ca_ = (a[0] - jx, a[1] + 0.024, a[2] - jz); cb_ = (a[0] + jx, a[1] + 0.024, a[2] + jz)
                ci_ = (a_in[0] + jx, a_in[1] + 0.024, a_in[2] + jz); cj_ = (a_in[0] - jx, a_in[1] + 0.024, a_in[2] - jz)
                l1, l2, l3, l4 = [scene.to_local(*p) for p in (ca_, cb_, ci_, cj_)]
                scene.mesh.add_quad_auto_uv(l1, l2, l3, l4, "BordsteinJointDE", force_up=True)
                # vertical joint on riser (double-sided thin strip to guarantee visibility)
                ta_ = (a[0] - jx, a[1] + 0.016, a[2] - jz); tb_ = (a[0] + jx, a[1] + 0.016, a[2] + jz)
                ba_ = (ta_[0], ta_[1] - skirt, ta_[2]); bb_ = (tb_[0], tb_[1] - skirt, tb_[2])
                p1, p2, p3, p4 = [scene.to_local(*p) for p in (ba_, bb_, tb_, ta_)]
                scene.mesh.add_quad_auto_uv(p1, p2, p3, p4, "BordsteinJointDE")
                scene.mesh.add_quad_auto_uv(p4, p3, p2, p1, "BordsteinJointDE")
            # outer vertical skirt: top at deck, bottom buried 0.55 m (top flush with deck+0.018)
            la, lb = scene.to_local(a[0], a[1] + 0.018, a[2]), scene.to_local(b[0], b[1] + 0.018, b[2])
            la_b = (la[0], la[1], la[2] - skirt)
            lb_b = (lb[0], lb[1], lb[2] - skirt)
            if sign > 0:
                scene.mesh.add_quad_auto_uv(la_b, lb_b, lb, la, edge_mat)
            else:
                scene.mesh.add_quad_auto_uv(lb_b, la_b, la, lb, edge_mat)
        # end skirts
        for idx_e, flip in ((0, False), (n_st - 1, True)):
            a = L3[0][idx_e]; b = L3[n_side - 1][idx_e]
            if a is None or b is None:
                continue
            la, lb = scene.to_local(a[0], a[1] + 0.018, a[2]), scene.to_local(b[0], b[1] + 0.018, b[2])
            la_b = (la[0], la[1], la[2] - skirt)
            lb_b = (lb[0], lb[1], lb[2] - skirt)
            if flip:
                scene.mesh.add_quad_auto_uv(la_b, lb_b, lb, la, edge_mat)
            else:
                scene.mesh.add_quad_auto_uv(lb_b, la_b, la, lb, edge_mat)
    # 3) yellow tactile strips inset 0.24 m from each tactile-side curb edge (0.38 m wide)
    for tactile_side in tactile_sides:
        tj = 0 if tactile_side == 0 else n_side - 1
        j_in = 1 if tj == 0 else n_side - 2
        t_in_a, t_in_b = [], []
        for i in range(n_st):
            a = L3[tj][i]; ai = L3[j_in][i]
            if a is None or ai is None:
                t_in_a.append(None); t_in_b.append(None)
                continue
            vx_, vz_ = ai[0] - a[0], ai[2] - a[2]
            vl = math.hypot(vx_, vz_) or 1.0
            ux, uz = vx_ / vl, vz_ / vl
            t_in_a.append((a[0] + ux * (bw + 0.04), a[1] + 0.022, a[2] + uz * (bw + 0.04)))
            t_in_b.append((a[0] + ux * (bw + 0.04 + 0.38), a[1] + 0.022, a[2] + uz * (bw + 0.04 + 0.38)))
        for i in range(n_st - 1):
            q = (t_in_a[i], t_in_b[i], t_in_b[i + 1], t_in_a[i + 1])
            if any(p is None for p in q):
                continue
            if ok_off(t_in_a[i]) and ok_off(t_in_b[i + 1]):
                la, lb, lc, ld = [scene.to_local(*p) for p in q]
                scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "PlatformTactileYellowDE", force_up=True)
    # 4) optional railings on lane edges (decks 0.22 raised); skip asphalt points
    for side_j in railing_sides:
        rail_pts = [(L3[side_j][i][0], L3[side_j][i][2]) for i in range(n_st) if L3[side_j][i] is not None]
        # thin inner offset so railing sits just inside curb
        add_platform_railing(scene, rail_pts, base_lift=deck_h, height=0.98, post_step=2.5)
    center = [(L3[1][i][0], L3[1][i][2], L3[1][i][1]) for i in range(n_st) if L3[1][i] is not None]
    print(f"  [loop] platform '{name}': {made} deck quads, {n_st} stations, centre {len(center)}")
    return {"center": center, "lanes": L3, "deck_y": ys_c, "axis": (tx, tz, nx_s, nz_s)}


def build_kvg_platform_shelter(scene, pos_xz, yaw_deg, bays=2, name_text="H IHRINGSHAEUSER STR.",
                               base_y=None, deck_h=0.22):
    """Cycle 5 bespoke glass KVG tram platform shelter (~640 shared verts) seated on a raised
    platform deck: slim anthracite steel posts, cantilevered galvanized roof slab, thick back
    glass screen with mid rails, end glass wind-screen, 2-bay timber bench, ad lightbox,
    green KVG (H) fascia box + name board and buried concrete plinths."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    # local +X along shelter length -> world (cos, -sin); local +Y (depth, back side) -> world (sin, cos)
    def W(lx, ly, y, base=0.0):
        return (wx + lx * ca + ly * sa, (base if base else gy0) + y, wz - lx * sa + ly * ca)
    if base_y is None:
        gy0 = min(sample_ground_y(scene.fsb, wx + ox, wz + oz) for ox in (-1.8, 0, 1.8) for oz in (-0.9, 0, 0.9))
    else:
        gy0 = float(base_y)
    L = bays * 2.65
    D = 1.65
    H = 2.55
    hx = L * 0.5 - 0.12
    hy_back = D * 0.5 - 0.08
    hy_front = -D * 0.5 + 0.30
    qm = _QuadMesh(scene)
    fwd = (ca, -sa)
    left = (sa, ca)
    origin = (wx, gy0, wz)
    frame_mat = "DarkMetalFrameDE"
    # 1) Gently sloped roof slab (back slightly higher) + fascia box
    roof_pts_back_l = W(-hx - 0.26, hy_back + 0.30, H + 0.15)
    roof_pts_back_r = W(hx + 0.26, hy_back + 0.30, H + 0.15)
    roof_pts_front_r = W(hx + 0.26, hy_front - 0.32, H + 0.04)
    roof_pts_front_l = W(-hx - 0.26, hy_front - 0.32, H + 0.04)
    roof_ins = W(0.0, 0.0, H - 0.6)
    # top slab (GalvSteel), underside (dark), front & end fascia strips
    qm.face_quad([roof_pts_front_l, roof_pts_front_r, roof_pts_back_r, roof_pts_back_l], "GalvSteelDE", inside=roof_ins)
    # underside offset down 0.075
    und = [(p[0], p[1] - 0.075, p[2]) for p in (roof_pts_front_l, roof_pts_front_r, roof_pts_back_r, roof_pts_back_l)]
    qm.face_quad(und, frame_mat, inside=(roof_ins[0], roof_ins[1] + 0.4, roof_ins[2]))
    for a_w, b_w in ((roof_pts_front_l, roof_pts_front_r), (roof_pts_back_l, roof_pts_back_r),
                     (roof_pts_front_l, roof_pts_back_l), (roof_pts_front_r, roof_pts_back_r)):
        a_b = (a_w[0], a_w[1] - 0.075, a_w[2]); b_b = (b_w[0], b_w[1] - 0.075, b_w[2])
        qm.face_quad([a_b, b_b, b_w, a_w], frame_mat, inside=(roof_ins[0], roof_ins[1] + 0.9, roof_ins[2]))
    # 2) Posts (box-section steel posts with buried foot plinths) — 2 bays = 3 posts
    post_xs = [-hx, 0.0, hx] if bays >= 2 else [-hx, hx]
    for px in post_xs:
        for py in (hy_back, hy_front):
            qm.box(origin, fwd, left, px, py, -0.30, H + 0.08, 0.085, 0.085, frame_mat, skip_bottom=False)
        # cross beam at top
        qm.box(origin, fwd, left, px, 0.0, H - 0.05, H + 0.06, 0.09, D + 0.06, frame_mat, skip_bottom=False)
    # 3) Back glass wall (2 panes per bay, thin index-shared double-sided boxes) + mid rail
    gb0, gb1 = 0.38, H - 0.14
    n_panes = bays * 2
    pane_w = (L - 0.28) / n_panes
    for k in range(n_panes):
        pcx = -hx + 0.14 + pane_w * (k + 0.5)
        qm.box(origin, fwd, left, pcx, hy_back, gb0, gb1, pane_w - 0.16, 0.028, "BusShelterGlassDE", skip_bottom=False)
        # thin frame stiles at pane edges (only between panes)
        if k > 0:
            qm.box(origin, fwd, left, pcx - pane_w * 0.5, hy_back, gb0, gb1, 0.05, 0.06, frame_mat, skip_bottom=False)
    # horizontal rails on back wall (bottom/top/mid)
    for yy_r in (gb0, gb0 + (gb1 - gb0) * 0.52, gb1):
        qm.box(origin, fwd, left, 0.0, hy_back, yy_r - 0.032, yy_r + 0.032, L - 0.22, 0.065, frame_mat, skip_bottom=False)
    # 4) End glass wind screen on -X end
    qm.box(origin, fwd, left, -hx, (hy_back + hy_front) * 0.5 + 0.10, gb0, gb1, 0.028, D - 0.42, "BusShelterGlassDE", skip_bottom=False)
    qm.box(origin, fwd, left, -hx, (hy_back + hy_front) * 0.5 + 0.10, gb0 - 0.03, gb0 + 0.03, 0.05, D - 0.36, frame_mat, skip_bottom=False)
    qm.box(origin, fwd, left, -hx, (hy_back + hy_front) * 0.5 + 0.10, gb1 - 0.03, gb1 + 0.03, 0.05, D - 0.36, frame_mat, skip_bottom=False)
    # 5) Timber bench along back wall (seat slat + 2 steel supports)
    qm.box(origin, fwd, left, 0.0, hy_back - 0.34, 0.44, 0.50, L - 0.85, 0.40, "BenchWoodDE", skip_bottom=False)
    for bx in (-hx + 0.65, hx - 0.65):
        qm.box(origin, fwd, left, bx, hy_back - 0.34, 0.0, 0.44, 0.07, 0.32, frame_mat, skip_bottom=False)
    # 6) Ad lightbox / departure screen on +X bay
    if bays >= 2:
        qm.box(origin, fwd, left, hx - 0.62, hy_back - 0.02, 1.05, 1.98, 0.58, 0.13, frame_mat, skip_bottom=False)
        qm.box(origin, fwd, left, hx - 0.62, hy_back + 0.06, 1.13, 1.90, 0.48, 0.02, "ShopInteriorCoolDE", skip_bottom=False)
        qm.box(origin, fwd, left, hx - 0.62, hy_back - 0.10, 1.13, 1.90, 0.48, 0.02, "KVGGreenDE", skip_bottom=False)
    # 7) Concrete plinths under back posts (buried deck anchors)
    for px in post_xs:
        qm.box(origin, fwd, left, px, hy_back, -0.22, 0.06, 0.30, 0.30, "concrete_conc", skip_bottom=False)
    # 8) KVG green fascia box + white name board + side (H) roundel
    fy = gy0 + H + 0.20
    add_oriented_bar(scene, wx, fy, wz, rad, L + 0.18, 0.15, 0.42, "KVGGreenDE")
    try:
        skey = make_shop_sign_fit(scene, name_text, bg_rgb=(16, 96, 44), fg_rgb=(250, 250, 246))
    except Exception:
        skey = "KVGGreenDE"
    for sgn_n in (1.0, -1.0):
        add_oriented_bar(scene, wx + math.sin(rad) * sgn_n * 0.085, fy, wz + math.cos(rad) * sgn_n * 0.085,
                         rad, min(L - 0.3, 3.8), 0.03, 0.34, skey)
    scene.register_collision_box(f"{scene.name}_kvg_shelter", "bus_shelter", wx, wz, L, D, float(yaw_deg), gy0, H + 0.4)
    scene.prop_anchors.append({
        "kind": "kvg_shelter", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy0, 3), "anchor_y": round(gy0 - 0.30, 3),
        "bottom_y": round(gy0 - 0.30, 3), "embed_m": 0.30,
    })
    return {"anchor_y": gy0, "length": L, "depth": D}


def add_static_kvg_tram(scene, x0=8022.0, x1=8048.0, track_pts=None,
                        dest_key="tram_dest_loop", dest_text="1 IHRINGSHAEUSER STR.",
                        line_label="1", suffix="", open_doors=False, mirror_doors=False):
    """Static articulated KVG Kassel tram (2-section GT6M/N8C-style low-floor car, ~900 verts)
    standing on an FSB tram track. White/green KVG livery, continuous THA7 window band with lit
    warm interior panels, 2 double doors per side, roof equipment pods, articulation bellows,
    end caps with windshields/headlights/taillights/bumpers/couplers, textured LED destination
    boards + side line-number boards, 4 bogies / 16 wheels and a raised single-arm pantograph
    reaching the +5.60 m contact wire. Centreline follows the supplied track polyline."""
    if not track_pts:
        return 0

    def z_at_x(pts, x):
        res = []
        for i in range(len(pts) - 1):
            xa, xb = pts[i][0], pts[i + 1][0]
            if min(xa, xb) <= x <= max(xa, xb) and abs(xb - xa) > 1e-6:
                t = (x - xa) / (xb - xa)
                res.append(pts[i][2] + (pts[i + 1][2] - pts[i][2]) * t)
        return res[0] if res else None
    # corridor centreline: slightly south of track 956 (between island south edge and side platform north edge)
    def cur_z(xq):
        z956 = z_at_x(track_pts, xq)
        return z956 if z956 is not None else None
    car_w = 2.18
    hw = car_w * 0.5
    body_bot = 0.36
    body_top = 3.12
    roof_y = 3.24
    qm = _QuadMesh(scene)
    # trim along track so both ends are clear of the platforms end caps
    x_a0, x_b0 = x0, x1
    cx_mid = 0.5 * (x_a0 + x_b0)
    cz_mid = cur_z(cx_mid)
    if cz_mid is None:
        return 0
    body_len = (x_b0 - x_a0) - 0.6
    half = body_len * 0.5
    x_a, x_b = cx_mid - half, cx_mid + half
    za, zb = cur_z(x_a), cur_z(x_b)
    dx, dz = x_b - x_a, zb - za
    LL = math.hypot(dx, dz)
    fx, fz = dx / LL, dz / LL
    lx, lz = -fz, fx   # left normal (points north-ish when heading east)
    gy = min(sample_ground_y(scene.fsb, cx_mid + ox, cz_mid + oz) for ox in (-2.0, 0, 2.0) for oz in (-1.4, 0, 1.4))
    origin = (cx_mid, gy, cz_mid)
    fwd = (fx, fz); left = (lx, lz)

    def P(u, v, z):
        return (cx_mid + fx * u + lx * v, gy + z, cz_mid + fz * u + lz * v)
    # ---- Side profiles (lofted along stations): each side has lower body skirt, window band, upper livery band ----
    # stations along u: (u, height scale / roof tilt for end caps)
    sec_stations = [(-half, 0.88), (-half + 0.55, 1.0), (-0.65, 1.0), (0.0, 1.0), (0.65, 1.0), (half - 0.55, 1.0), (half, 0.88)]
    z_belt = 1.18
    z_wtop = 2.46
    for sgn in (-1.0, 1.0):
        prev = None
        for (u_s, sc_h) in sec_stations:
            zt_ = body_top if sc_h >= 1.0 else body_top - 0.14
            ring = [
                qm.vert(P(u_s, sgn * hw, body_bot)),              # 0 skirt bottom
                qm.vert(P(u_s, sgn * hw, z_belt)),                # 1 beltline
                qm.vert(P(u_s, sgn * (hw + 0.03), z_wtop)),       # 2 window top
                qm.vert(P(u_s, sgn * (hw - 0.06), zt_)),           # 3 roof edge
                qm.vert(P(u_s, sgn * (hw - 0.06), body_top - 0.18)),
            ]
            if prev is not None:
                ins = P(0.5 * (prev[5] + u_s), 0.0, 1.6)
                # lower white body band
                qm.quad(prev[0], ring[0], ring[1], prev[1], "TramBodyWhiteDE", inside=ins)
                # green KVG skirt stripe along the lower body
                # window band (dark THA7 continuous strip)
                qm.quad(prev[1], ring[1], ring[2], prev[2], "THA7WindowAtlasDE", inside=ins, uv=(0.06, 0.06, 0.44, 0.94))
                # upper white band above windows
                qm.quad(prev[2], ring[2], ring[3], prev[3], "TramBodyWhiteDE", inside=ins)
            prev = ring + [u_s]
        # KVG green stripe + interior lit panels on the side windows
        # stripe below beltline handled below
    # ---- Window interior glow strips (proud 1.5 cm inside window band) + doors + green livery band ----
    for sgn in (-1.0, 1.0):
        # green livery band (KVG green) along lower body from belt-0.42 to belt-0.06
        p_a = qm.vert(P(-half + 0.50, sgn * (hw + 0.012), z_belt - 0.44))
        p_b = qm.vert(P(half - 0.50, sgn * (hw + 0.012), z_belt - 0.44))
        p_c = qm.vert(P(half - 0.50, sgn * (hw + 0.012), z_belt - 0.06))
        p_d = qm.vert(P(-half + 0.50, sgn * (hw + 0.012), z_belt - 0.06))
        qm.quad(p_a, p_b, p_c, p_d, "KVGGreenDE", inside=P(0.0, 0.0, 1.0))
        # Cycle 11: the side window band is inclined (hw at belt -> hw+0.03 at window top); all
        # glass/interior overlays now follow that plane so the lit band fills the full window
        # height instead of half-sinking behind the upper glass.
        def WG(z, extra=0.0, _s=sgn):
            return _s * (hw + 0.03 * (z - z_belt) / (z_wtop - z_belt) + extra)
        # interior warm lit panels (painted on the glazing plane) in 5 window bays + saloon silhouettes
        for k in range(5):
            ua = -half + 1.6 + k * 4.6
            ub = ua + 3.4
            if ub > half - 1.0:
                continue
            _gz0, _gz1 = z_belt + 0.12, z_wtop - 0.12
            ia = qm.vert(P(ua, WG(_gz0, 0.008), _gz0))
            ib = qm.vert(P(ub, WG(_gz0, 0.008), _gz0))
            ic = qm.vert(P(ub, WG(_gz1, 0.008), _gz1))
            id_ = qm.vert(P(ua, WG(_gz1, 0.008), _gz1))
            qm.quad(ia, ib, ic, id_, "TramInteriorGlowDE", inside=P(0.0, 0.0, 1.6))
            # saloon interior silhouettes: seat-back pairs, vertical grab pole, overhead rail
            _seat_h = 0.58 + (0.06 if mirror_doors else 0.0)
            for _us in (ua + 0.62, ub - 0.62):
                _s0 = qm.vert(P(_us - 0.22, WG(_gz0 + 0.02, 0.014), _gz0 + 0.02))
                _s1 = qm.vert(P(_us + 0.22, WG(_gz0 + 0.02, 0.014), _gz0 + 0.02))
                _s2 = qm.vert(P(_us + 0.18, WG(_gz0 + 0.02 + _seat_h, 0.014), _gz0 + 0.02 + _seat_h))
                _s3 = qm.vert(P(_us - 0.18, WG(_gz0 + 0.02 + _seat_h, 0.014), _gz0 + 0.02 + _seat_h))
                qm.quad(_s0, _s1, _s2, _s3, "CarArchDarkDE", inside=P(_us, 0.0, 1.5))
            _pu = ua + 0.16
            _p0 = qm.vert(P(_pu - 0.024, WG(_gz0, 0.016), _gz0))
            _p1 = qm.vert(P(_pu + 0.024, WG(_gz0, 0.016), _gz0))
            _p2 = qm.vert(P(_pu + 0.024, WG(_gz1 - 0.02, 0.016), _gz1 - 0.02))
            _p3 = qm.vert(P(_pu - 0.024, WG(_gz1 - 0.02, 0.016), _gz1 - 0.02))
            qm.quad(_p0, _p1, _p2, _p3, "GalvSteelDE", inside=P(_pu, 0.0, 1.6))
            _rz0, _rz1 = _gz1 - 0.19, _gz1 - 0.145
            _r0 = qm.vert(P(ua + 0.10, WG(_rz0, 0.016), _rz0))
            _r1 = qm.vert(P(ub - 0.10, WG(_rz0, 0.016), _rz0))
            _r2 = qm.vert(P(ub - 0.10, WG(_rz1, 0.016), _rz1))
            _r3 = qm.vert(P(ua + 0.10, WG(_rz1, 0.016), _rz1))
            qm.quad(_r0, _r1, _r2, _r3, "DarkMetalFrameDE", inside=P(0.0, 0.0, 1.6))
        # doors: 2 double doors per side (dark frames + two glazed leaves); tram 2 mirrors the
        # door bays so the two articulated cars are not carbon copies
        _door_us = (-5.0, 6.2) if mirror_doors else (-6.2, 5.0)
        def WD(z, extra=0.0, _s=sgn):
            # wall/door plane just proud of body side and of the inclined window band
            zb = min(z, z_belt)
            base = hw if z <= z_belt else hw + 0.03 * (z - z_belt) / (z_wtop - z_belt)
            return _s * (base + extra)
        for du in _door_us:
            _dz0, _dz1 = body_bot + 0.06, z_wtop - 0.04
            da = qm.vert(P(du - 0.68, WD(_dz0, 0.012), _dz0))
            db = qm.vert(P(du + 0.68, WD(_dz0, 0.012), _dz0))
            dc = qm.vert(P(du + 0.68, WD(_dz1, 0.012), _dz1))
            dd = qm.vert(P(du - 0.68, WD(_dz1, 0.012), _dz1))
            qm.quad(da, db, dc, dd, "DarkMetalFrameDE", inside=P(du, 0.0, 1.6))
            is_open = open_doors and abs(du - _door_us[-1]) < 0.1
            for leaf in (-0.33, 0.05):
                if is_open:
                    # Cycle 7: door-open vestibule hint — warm lit interior recess + yellow sill
                    _vz0, _vz1 = body_bot + 0.14, z_wtop - 0.24
                    va = qm.vert(P(du + leaf, WD(_vz0, 0.014), _vz0))
                    vb = qm.vert(P(du + leaf + 0.24, WD(_vz0, 0.014), _vz0))
                    vc = qm.vert(P(du + leaf + 0.24, WD(_vz1, 0.014), _vz1))
                    vd = qm.vert(P(du + leaf, WD(_vz1, 0.014), _vz1))
                    qm.quad(va, vb, vc, vd, "TramVestibuleWarmDE", inside=P(du, 0.0, 1.6))
                _lz0, _lz1 = body_bot + 0.18, z_wtop - 0.20
                la = qm.vert(P(du + leaf, WD(_lz0, 0.022), _lz0))
                lb = qm.vert(P(du + leaf + 0.28, WD(_lz0, 0.022), _lz0))
                lc = qm.vert(P(du + leaf + 0.28, WD(_lz1, 0.022), _lz1))
                ld = qm.vert(P(du + leaf, WD(_lz1, 0.022), _lz1))
                qm.quad(la, lb, lc, ld, "THA7WindowAtlasDE", inside=P(du, 0.0, 1.6), uv=(0.06, 0.06, 0.44, 0.94))
            if is_open:
                _sz0 = body_bot + 0.035
                sa_ = qm.vert(P(du - 0.70, WD(_sz0, 0.030), _sz0))
                sb_ = qm.vert(P(du + 0.70, WD(_sz0, 0.030), _sz0))
                sc_ = qm.vert(P(du + 0.70, WD(_sz0, 0.030), _sz0 + 0.09))
                sd_ = qm.vert(P(du - 0.70, WD(_sz0, 0.030), _sz0 + 0.09))
                qm.quad(sa_, sb_, sc_, sd_, "TramStepYellowDE", inside=P(du, 0.0, 1.6))
    # ---- Roof: curved white roof cap + equipment pods + pantograph ----
    for sgn in (-1.0, 1.0):
        # roof shoulder panels sloping slightly from roof edge to centre
        a0 = qm.vert(P(-half + 0.30, sgn * (hw - 0.07), body_top - 0.02))
        a1 = qm.vert(P(half - 0.30, sgn * (hw - 0.07), body_top - 0.02))
        a2 = qm.vert(P(half - 1.2, sgn * 0.42, roof_y))
        a3 = qm.vert(P(-half + 1.2, sgn * 0.42, roof_y))
        qm.quad(a0, a1, a2, a3, "TramRoofGreyDE", inside=P(0.0, 0.0, 2.2))
    # centre roof strip
    qm.face_quad([P(-half + 1.2, -0.42, roof_y), P(half - 1.2, -0.42, roof_y),
                  P(half - 1.2, 0.42, roof_y), P(-half + 1.2, 0.42, roof_y)],
                 "TramRoofGreyDE", inside=P(0.0, 0.0, 2.2))
    # rooftop HVAC / resistor pods (+ Cycle 12: louvre slats on top, roof cable conduit, rear
    # folded spare-pantograph cradle)
    for pu in (-8.2, -2.6, 2.8, 8.0):
        qm.box(origin, fwd, left, pu, 0.0, roof_y - 0.02, roof_y + 0.26, 2.4, 1.35, "TramRoofGreyDE", skip_bottom=True)
        qm.box(origin, fwd, left, pu, 0.0, roof_y + 0.26, roof_y + 0.31, 2.1, 1.1, "GalvSteelDE", skip_bottom=True)
        for _sv in (-0.33, 0.0, 0.33):
            qm.box(origin, fwd, left, pu, _sv, roof_y + 0.305, roof_y + 0.345, 1.94, 0.085, "DarkMetalFrameDE", skip_bottom=True)
    # roof cable conduit along the centre line linking the equipment pods
    qm.box(origin, fwd, left, 0.0, 0.0, roof_y - 0.02, roof_y + 0.085, body_len - 3.0, 0.16, "DarkMetalFrameDE", skip_bottom=True)
    # folded spare-pantograph frame on the rear section (two longitudinal rails + cross heads)
    for _pv in (-0.42, 0.42):
        qm.box(origin, fwd, left, -6.6, _pv, roof_y + 0.31, roof_y + 0.40, 2.5, 0.075, "CatenaryWireSteelDE", skip_bottom=True)
    for _pu2 in (-7.7, -5.5):
        qm.box(origin, fwd, left, _pu2, 0.0, roof_y + 0.31, roof_y + 0.38, 0.075, 0.95, "CatenaryWireSteelDE", skip_bottom=True)
    # ---- End caps ----
    for sgn_u in (-1.0, 1.0):
        ue = sgn_u * half
        zt_ = body_top - 0.14
        def EP(v, z):
            # slightly tapered nose: narrow towards top
            return P(ue, v, z)
        i0 = qm.vert(EP(-hw + 0.02, body_bot)); i1 = qm.vert(EP(hw - 0.02, body_bot))
        i2 = qm.vert(EP(hw - 0.05, z_wtop)); i3 = qm.vert(EP(-hw + 0.05, z_wtop))
        i4 = qm.vert(EP(hw - 0.14, zt_)); i5 = qm.vert(EP(-hw + 0.14, zt_))
        ins_end = P(sgn_u * (half - 0.6), 0.0, 1.6)
        qm.quad(i0, i1, i2, i3, "TramBodyWhiteDE", inside=ins_end)     # lower body
        qm.quad(i3, i2, i4, i5, "TramBodyWhiteDE", inside=ins_end)     # upper band
        # green band on end
        e0 = qm.vert(EP(-hw + 0.03, z_belt - 0.42)); e1 = qm.vert(EP(hw - 0.03, z_belt - 0.42))
        e2 = qm.vert(EP(hw - 0.03, z_belt - 0.08)); e3 = qm.vert(EP(-hw + 0.03, z_belt - 0.08))
        qm.quad(e0, e1, e2, e3, "KVGGreenDE", inside=ins_end)
        # windshield (dark glass)
        w0 = qm.vert(P(ue + sgn_u * 0.02, -hw + 0.16, z_belt + 0.10)); w1 = qm.vert(P(ue + sgn_u * 0.02, hw - 0.16, z_belt + 0.10))
        w2 = qm.vert(P(ue + sgn_u * 0.02, hw - 0.22, z_wtop - 0.06)); w3 = qm.vert(P(ue + sgn_u * 0.02, -hw + 0.22, z_wtop - 0.06))
        qm.quad(w0, w1, w2, w3, "THA7WindowAtlasDE", inside=ins_end, uv=(0.06, 0.06, 0.44, 0.94))
        # destination LED board above windshield (front face only gets textured sign quad later)
        db0 = qm.vert(P(ue + sgn_u * 0.03, -0.85, z_wtop + 0.10)); db1 = qm.vert(P(ue + sgn_u * 0.03, 0.85, z_wtop + 0.10))
        db2 = qm.vert(P(ue + sgn_u * 0.03, 0.85, z_wtop + 0.40)); db3 = qm.vert(P(ue + sgn_u * 0.03, -0.85, z_wtop + 0.40))
        qm.quad(db0, db1, db2, db3, "TramInteriorGlowDE", inside=ins_end)
        # headlights / taillights + bumper
        for lv in (-0.72, 0.72):
            hl0 = qm.vert(P(ue + sgn_u * 0.035, lv - 0.16, 0.62)); hl1 = qm.vert(P(ue + sgn_u * 0.035, lv + 0.16, 0.62))
            hl2 = qm.vert(P(ue + sgn_u * 0.035, lv + 0.16, 0.80)); hl3 = qm.vert(P(ue + sgn_u * 0.035, lv - 0.16, 0.80))
            qm.quad(hl0, hl1, hl2, hl3, "HeadlightGlassDE" if sgn_u > 0 else "TailLightRedDE", inside=ins_end)
        # anti-climber bumper skirt
        qm.box(origin, fwd, left, ue + sgn_u * 0.06, 0.0, body_bot - 0.06, body_bot + 0.26, 0.22, car_w - 0.10, "CarArchDarkDE", skip_bottom=False)
        # coupler
        if True:
            qm.box(origin, fwd, left, ue + sgn_u * 0.26, 0.0, 0.42, 0.62, 0.34, 0.20, "TramBogieDarkDE", skip_bottom=False)
    # ---- Destination board textured quads on both ends + side line-number boards ----
    try:
        dkey = make_tram_dest_tex(scene, dest_key, dest_text)
        for sgn_u in (1.0, -1.0):
            centers = [P(sgn_u * (half + 0.035), -0.80, z_wtop + 0.40), P(sgn_u * (half + 0.035), 0.80, z_wtop + 0.40),
                       P(sgn_u * (half + 0.035), 0.80, z_wtop + 0.12), P(sgn_u * (half + 0.035), -0.80, z_wtop + 0.12)]
            la, lb, lc, ld = [scene.to_local(*p) for p in centers]
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
            cnx = e1[1] * e2[2] - e1[2] * e2[1]
            cny = e1[2] * e2[0] - e1[0] * e2[2]
            wn_x, wn_z = fx * sgn_u, fz * sgn_u
            loc_nx, loc_ny = wn_x, -wn_z
            if cnx * loc_nx + cny * loc_ny >= 0.0:
                pts, uvs = (la, lb, lc, ld), [(0, 1), (1, 1), (1, 0), (0, 0)]
            else:
                pts, uvs = (lb, la, ld, lc), [(1, 1), (0, 1), (0, 0), (1, 0)]
            idxs = [scene.mesh.add_vert(*p) for p in pts]
            scene.mesh.add_face(idxs, dkey, uvs=uvs, smooth=False)
        if line_label:
            lkey = make_tram_dest_tex(scene, f"tram_line_{dest_key}", line_label)
            for sgn in (-1.0, 1.0):
                for sgn_u in (1.0, -1.0):
                    # small lit line-number board beside the front door, just below the window band
                    ub_ = sgn_u * (half - 1.15)
                    uc_ = ub_ - sgn_u * 0.31
                    uc2_ = ub_ + sgn_u * 0.31
                    centers = [P(uc_, sgn * (hw + 0.034), 1.86), P(uc2_, sgn * (hw + 0.034), 1.86),
                               P(uc2_, sgn * (hw + 0.034), 2.22), P(uc_, sgn * (hw + 0.034), 2.22)]
                    la, lb, lc, ld = [scene.to_local(*p) for p in centers]
                    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
                    cnx = e1[1] * e2[2] - e1[2] * e2[1]
                    cny = e1[2] * e2[0] - e1[0] * e2[2]
                    wn_x, wn_z = lx * sgn, lz * sgn
                    loc_nx, loc_ny = wn_x, -wn_z
                    if cnx * loc_nx + cny * loc_ny >= 0.0:
                        pts, uvs = (la, lb, lc, ld), [(0, 1), (1, 1), (1, 0), (0, 0)]
                    else:
                        pts, uvs = (lb, la, ld, lc), [(1, 1), (0, 1), (0, 0), (1, 0)]
                    idxs = [scene.mesh.add_vert(*p) for p in pts]
                    scene.mesh.add_face(idxs, lkey, uvs=uvs, smooth=False)
    except Exception as exc:
        print("[KS-078] tram dest sign skip:", exc)
    # ---- Articulation bellows (dark ribbed accordion between the two sections around u=0) ----
    for k_b in range(5):
        ub = -0.55 + k_b * 0.27
        qm.box(origin, fwd, left, ub, 0.0, body_bot + 0.04, body_top - 0.10, 0.16, car_w - 0.20,
               "TramBogieDarkDE" if k_b % 2 == 0 else "DarkMetalFrameDE", skip_bottom=False)
    # ---- Bogies + wheels (grounded, bury 8 cm into track bed => zero levitation / wheel sink ok on median) ----
    for bu in (-8.6, -3.2, 3.2, 8.6):
        qm.box(origin, fwd, left, bu, 0.0, 0.04, body_bot + 0.02, 2.5, 1.9, "TramBogieDarkDE", skip_bottom=False)
        for wu in (-0.95, 0.95):
            for wv in (-0.72, 0.72):
                cw_x = cx_mid + fx * (bu + wu) + lx * wv
                cw_z = cz_mid + fz * (bu + wu) + lz * wv
                add_horiz_wheel(scene, cw_x, gy + 0.34, cw_z, lx, lz, 0.34, 0.18, "TramBogieDarkDE", segs=9)
    # ---- Pantograph on front section roof (single-arm, raised to ~5.60 m contact wire) ----
    pu = 4.6
    base_pts = []
    for pv in (-0.62, 0.62):
        for p_s in (-0.5, 0.5):
            pass
    # Cycle 12: pantograph base frame (two skid rails + crossbar) with ribbed insulator bells
    for _bv in (-0.55, 0.55):
        qm.box(origin, fwd, left, pu, _bv, roof_y + 0.30, roof_y + 0.365, 1.55, 0.11, "DarkMetalFrameDE", skip_bottom=True)
    for _bu in (-0.66, 0.66):
        qm.box(origin, fwd, left, pu + _bu, 0.0, roof_y + 0.30, roof_y + 0.365, 0.11, 1.22, "DarkMetalFrameDE", skip_bottom=True)
    # insulator bases (stepped ceramic bells: wide base + narrow neck + cap)
    for pv in (-0.55, 0.55):
        qm.box(origin, fwd, left, pu, pv, roof_y + 0.36, roof_y + 0.41, 0.26, 0.22, "GalvSteelDE", skip_bottom=True)
        qm.box(origin, fwd, left, pu, pv, roof_y + 0.41, roof_y + 0.44, 0.16, 0.14, "DarkMetalFrameDE", skip_bottom=True)
    # knuckle housing box where the lower arm meets the upper arm
    qm.box(origin, fwd, left, pu - 0.85, 0.0, 4.29, 4.41, 0.26, 0.62, "DarkMetalFrameDE", skip_bottom=True)
    qm.box(origin, fwd, left, pu - 0.85, 0.0, 4.31, 4.39, 0.34, 0.14, "GalvSteelDE", skip_bottom=True)
    # lower arm rising backwards from insulators to knuckle
    knuckle = P(pu - 0.85, 0.0, 4.35)
    top_bar_z = 5.56
    for pv in (-0.55, 0.55):
        a = P(pu, pv, roof_y + 0.44)
        b = P(pu - 0.85, pv * 0.45, 4.35)
        c = P(pu + 0.35, pv * 0.16, top_bar_z - 0.06)
        for (p0, p1) in ((a, b), (b, c)):
            # thin arm as a quad pair (2 crossed quads for visibility)
            dvx, dvy, dvz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
            lseg = math.sqrt(dvx * dvx + dvy * dvy + dvz * dvz) or 1.0
            ux_, uy_, uz_ = dvx / lseg, dvy / lseg, dvz / lseg
            # perpendicular vector 1 (mostly lateral)
            px_, py_, pz_ = 0.032 * lz * 0 + 0.03 * (-uz_), 0.0, 0.03 * ux_ * 0 + 0.03 * (ux_)
            # simpler: use lateral left vector * 0.032 and vertical cross * 0.032
            w1x, w1y, w1z = lx * 0.032, 0.0, lz * 0.032
            w2x, w2y, w2z = (uy_ * lz - uz_ * 0.0) * 0.03, (uz_ * lx - ux_ * lz) * 0.03, (ux_ * 0.0 - uy_ * lx) * 0.03
            for (wx_, wy_, wz_) in ((w1x, w1y, w1z), (w2x, w2y, w2z)):
                q0 = (p0[0] - wx_, p0[1] - wy_, p0[2] - wz_); q1 = (p0[0] + wx_, p0[1] + wy_, p0[2] + wz_)
                q2 = (p1[0] + wx_, p1[1] + wy_, p1[2] + wz_); q3 = (p1[0] - wx_, p1[1] - wy_, p1[2] - wz_)
                qm.face_quad([q0, q1, q2, q3], "CatenaryWireSteelDE", inside=(0.5 * (p0[0] + p1[0]) + 0.5, 0.5 * (p0[1] + p1[1]), 0.5 * (p0[2] + p1[2])))
    # collector pan head: two carbon strip bars + curved down-swept pan horns + dropper yoke
    pan_l = P(pu + 0.45, -0.82, top_bar_z)
    pan_r = P(pu + 0.45, 0.82, top_bar_z)
    add_wire_segment(scene, pan_l[0], pan_l[1], pan_l[2], pan_r[0], pan_r[1], pan_r[2], "CatenaryWireSteelDE", thick=0.055)
    pan_l2 = P(pu + 0.20, -0.78, top_bar_z - 0.03)
    pan_r2 = P(pu + 0.20, 0.78, top_bar_z - 0.03)
    add_wire_segment(scene, pan_l2[0], pan_l2[1], pan_l2[2], pan_r2[0], pan_r2[1], pan_r2[2], "CatenaryWireSteelDE", thick=0.045)
    # pan side yoke connecting the two strips
    for _pv in (-0.82, 0.82):
        y_a = P(pu + 0.45, _pv, top_bar_z)
        y_b = P(pu + 0.20, _pv * 0.95, top_bar_z - 0.03)
        add_wire_segment(scene, y_a[0], y_a[1], y_a[2], y_b[0], y_b[1], y_b[2], "DarkMetalFrameDE", thick=0.035)
    # down-swept collector horns at both ends of each carbon strip (2-segment bend per horn)
    for _pv in (-0.82, 0.82):
        for _hx, _sgn in ((pu + 0.45, 1.0), (pu + 0.20, -1.0)):
            h0 = P(_hx, _pv, top_bar_z)
            h1 = P(_hx + _sgn * 0.17, _pv, top_bar_z - 0.035)
            h2 = P(_hx + _sgn * 0.31, _pv, top_bar_z - 0.15)
            add_wire_segment(scene, h0[0], h0[1], h0[2], h1[0], h1[1], h1[2], "CatenaryWireSteelDE", thick=0.032)
            add_wire_segment(scene, h1[0], h1[1], h1[2], h2[0], h2[1], h2[2], "CatenaryWireSteelDE", thick=0.026)
    # boom arm from knuckle to pan (two thin arms)
    for pv in (-0.55, 0.55):
        k_pt = P(pu - 0.85, pv * 0.45, 4.35)
        head = P(pu + 0.38, pv * 0.9, top_bar_z - 0.04)
        add_wire_segment(scene, k_pt[0], k_pt[1], k_pt[2], head[0], head[1], head[2], "CatenaryWireSteelDE", thick=0.028)
    scene.register_collision_box(f"{scene.name}_kvg_tram{suffix}", "tram", cx_mid, cz_mid, body_len + 0.8, car_w + 0.4,
                                 math.degrees(math.atan2(-fz, fx)), gy, 3.6)
    scene.prop_anchors.append({
        "kind": "kvg_tram", "pos_xz": (round(cx_mid, 2), round(cz_mid, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3),
        "bottom_y": round(gy, 3), "embed_m": 0.0,
    })
    print(f"  [loop] static articulated KVG tram placed at ({cx_mid:.1f},{cz_mid:.1f}) len={body_len:.1f}")
    return 1


def add_bus_stop_bossental(scene, box, footprints):
    """Schule Bossental NVV/KVG bus stop (FSB place 1301, poles 8142.4,-9496.5 & 8142.1,-9481.9):
    glass shelter with green fascia, timetable totem, NVV H-pylon, bench, bin, bus-bay markings."""
    # Strict containment of the shelter anchor: se2a/se2s share the z=-9490 split edge, so
    # the loose _in_box margin matched both blocks and duplicated the stop. Gate on the exact box.
    if not (box[0] <= 8142.6 <= box[1] and box[2] <= -9491.4 <= box[3]):
        return 0
    made = 0
    # Marks on the two real poles (northbound & southbound kerb sides of the road z -9489..-9483)
    # Shelter placed on the south pole side (z ~ -9491.2, clear apron, faces road to the north)
    sh_x, sh_z = 8142.6, -9491.4
    if is_clear_of_asphalt(scene, sh_x, sh_z, pad=1.1):
        add_kvg_shelter(scene, (sh_x, sh_z), -8.0, bays=1, name_text="H SCHULE BOSSENTAL")
        made += 1
    # KVG departure totem flanking the shelter
    add_kvg_departure_totem(scene, (8138.6, -9491.8), 8.0, "bossental", "SCHULE BOSSENTAL",
                            line1="BUS 4 - BUS 10", line2="MO-FR 05:30 - 22:30")
    made += 1
    # NVV H-stop pylons at the two OSM pole positions (offset onto the clear kerb edge)
    for sx, syaw in (((8142.4, -9496.5), 178.0), ((8142.1, -9481.9), 2.0)):
        if is_clear_of_asphalt(scene, sx[0], sx[1], pad=0.55):
            try:
                by = min(scene.fsb.surface_y(sx[0] + ox, sx[1] + oz, mode="max_ground")
                         for ox, oz in ((0, 0), (0.55, 0), (-0.55, 0), (0, 0.55), (0, -0.55))) - 0.04
                furniture_de.add_nvv_stop_pylon(scene, sx, yaw=syaw, base_y=by)
                add_world_cyl(scene, sx[0], sx[1], by - 0.55, by + 1.2, 0.07, "GalvSteelDE", segs=7)
                made += 1
            except Exception as exc:
                print("[KS-078] bossental nvv skip:", exc)
    # Bench + bin beside shelter + StVO signs
    for pos, yaw in (((8146.6, -9491.6), 182.0),):
        sp = safe_spot(scene, pos[0], pos[1], footprints, pad=0.8, bld_margin=1.0, max_r=3.0)
        if sp:
            add_compact_bench(scene, sp[0], sp[1], math.radians(yaw))
            made += 1
    for sx, sz, syaw, code in ((8142.5, -9498.6, 178.0, "H"), (8142.3, -9479.6, 2.0, "H")):
        add_stvo_sign_safe(scene, (sx, sz), syaw, code=code, height=2.5)
        made += 1
    # Bus stop bay marking (RM_LaneYellowDE zig-zag dashes along kerb at z -9485.2)
    for k in range(6):
        xb = 8135.0 + k * 3.2
        if is_clear_of_asphalt(scene, xb + 0.8, -9485.0, pad=0.2):
            add_lane_markings(scene, (xb, -9485.0), 0.0, length=2.4, spacing=2.8, dash_len=2.0, width=0.14,
                              mat="RM_LaneYellowDE")
    return made


def rail_x_at(rail_pts, z):
    """Interpolate rail x at given z from FSB rail pts [x,y,z]."""
    for i in range(len(rail_pts) - 1):
        z0, z1 = rail_pts[i][2], rail_pts[i + 1][2]
        if (z0 - z) * (z1 - z) <= 0.0 and abs(z1 - z0) > 1e-6:
            t = (z - z0) / (z1 - z0)
            return rail_pts[i][0] + (rail_pts[i + 1][0] - rail_pts[i][0]) * t
    return None


def _median_interval_at(fsb, xc, z):
    if is_asphalt(fsb, xc, z):
        return None
    x0 = xc
    while x0 > xc - 15.0 and not is_asphalt(fsb, x0 - 0.15, z):
        x0 -= 0.15
    x1 = xc
    while x1 < xc + 15.0 and not is_asphalt(fsb, x1 + 0.15, z):
        x1 += 0.15
    return (x0 + 0.15, x1 - 0.15)


def add_arnim_platforms(scene, fsb_j, z0=-9578.0, z1=-9535.0, side="west"):
    """Raised paver tram platforms along the median edges between rails 914/960 and the flanking
    asphalt carriageways, computed dynamically so every vertex stays off GM_ASPHALT.
    Cycle 4: directional lateral clearance check (was rejecting entire median due to opposite-side
    asphalt check!), full 2.04-2.18 m median width, yellow tactile strip + dark safety rail."""
    rails = {r["rail_idx"]: r["pts"] for r in fsb_j.get("tram_rails", [])}
    r914 = rails.get(914, [])
    r960 = rails.get(960, [])
    if not r914 or not r960:
        return 0
    stations = []
    z = z1
    while z >= z0 - 0.01:
        a = rail_x_at(r914, z)
        b = rail_x_at(r960, z)
        if a is not None and b is not None:
            xm = 0.5 * (a + b)
            iv = _median_interval_at(scene.fsb, xm, z)
            if iv is not None:
                x0, x1 = iv
                rmin, rmax = min(a, b), max(a, b)
                if side == "west":
                    avail = rmin - 0.13 - (x0 + 0.11)
                    w = min(2.18, avail)
                    cx = x0 + 0.11 + w * 0.5
                else:
                    avail = (x1 - 0.11) - (rmax + 0.13)
                    w = min(2.18, avail)
                    cx = x1 - 0.11 - w * 0.5
                if w >= 1.50:
                    # Directional lateral clearance only (never probe across tracks/asphalt to opposite curb)
                    if all(not is_asphalt(scene.fsb, cx + dx, z) for dx in (-w * 0.5 - 0.02, 0.0, w * 0.5 + 0.02)):
                        stations.append((cx, z, w))
        z -= 1.5
    if len(stations) < 2:
        return 0
    made = 0
    run = []
    for cx, zz, w in stations:
        run.append((cx, zz, w))
    if len(run) >= 2:
        made += _emit_platform_run(scene, run, side=side)
    return made


def _emit_platform_run(scene, run, side="west"):
    """Emit full platform paver deck + granite border + yellow tactile strip + safety railing
    using direct directional clearance (avoiding add_flat_ribbon's isotropic asphalt probe)."""
    pts = [(r[0], r[1]) for r in run]
    width = min(r[2] for r in run)
    hw = width * 0.5
    skirt = 0.55
    # Build per-station perpendiculars
    n_st = len(pts)
    lpts, rpts = [], []   # track-facing (T) and road-facing (R)
    for i, (cx, zz) in enumerate(pts):
        i0, i1 = max(0, i - 1), min(n_st - 1, i + 1)
        dx, dz = pts[i1][0] - pts[i0][0], pts[i1][1] - pts[i0][1]
        Ld = math.hypot(dx, dz) or 1.0
        # tangent goes from z1 down to z0 (negative z) -> dx>0; track-facing normal points toward tracks (+x west / -x east)
        nx, nz = -dz / Ld, dx / Ld
        if side == "west" and nx < 0:
            nx, nz = -nx, -nz
        elif side == "east" and nx > 0:
            nx, nz = -nx, -nz
        tx, tz = cx + nx * hw, zz + nz * hw
        rx, rz = cx - nx * hw, zz - nz * hw
        # Sample deck elevation from the inner median (40 cm inset from both edges) so the raised
        # roadside curb lip (+0.15 m) at the outer edge does not kink/wave the platform profile.
        inset = min(0.42, hw * 0.45)
        y_samples = [
            sample_ground_y(scene.fsb, cx, zz),
            sample_ground_y(scene.fsb, cx + nx * (hw - inset), zz + nz * (hw - inset)),
            sample_ground_y(scene.fsb, cx - nx * (hw - inset), zz - nz * (hw - inset)),
        ]
        y_samples.sort()
        ty = y_samples[1] + 0.22
        ry = ty
        lpts.append((tx, ty, tz))
        rpts.append((rx, ry, rz))
    # Light 3-point longitudinal smoothing of deck elevation to keep curb profile perfectly smooth
    if n_st >= 3:
        ys_s = [p[1] for p in lpts]
        ys_sm = list(ys_s)
        for i in range(1, n_st - 1):
            ys_sm[i] = sorted((ys_s[i - 1], ys_s[i], ys_s[i + 1]))[1]
        ys_sm[0] = ys_s[0] if abs(ys_s[0] - ys_sm[1]) < 0.05 else ys_sm[1]
        ys_sm[-1] = ys_s[-1] if abs(ys_s[-1] - ys_sm[-2]) < 0.05 else ys_sm[-2]
        lpts = [(p[0], ys_sm[i], p[2]) for i, p in enumerate(lpts)]
        rpts = [(p[0], ys_sm[i], p[2]) for i, p in enumerate(rpts)]
    # 1) Top paver deck quads (all strictly off asphalt)
    made = 0
    for i in range(n_st - 1):
        p0, p1 = scene.to_local(*lpts[i]), scene.to_local(*rpts[i])
        p2, p3 = scene.to_local(*rpts[i + 1]), scene.to_local(*lpts[i + 1])
        scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "PlatformPaverDE", force_up=True)
        made += 1
    # 2) Granite border strips along both long edges (3D 0.16 m granite curb cap + 0.20 m riser down)
    bw = 0.16
    # Compute inset border points
    b_lt, b_rt = [], []
    for i, (cx, zz) in enumerate(pts):
        # vector T -> R normalized
        vx_, vz_ = rpts[i][0] - lpts[i][0], rpts[i][2] - lpts[i][2]
        vl = math.hypot(vx_, vz_) or 1.0
        ux_, uz_ = vx_ / vl, vz_ / vl
        b_lt.append((lpts[i][0] + ux_ * bw, lpts[i][1] + 0.02, lpts[i][2] + uz_ * bw))
        b_rt.append((rpts[i][0] - ux_ * bw, rpts[i][1] + 0.02, rpts[i][2] - uz_ * bw))
    for i in range(n_st - 1):
        # Track-side and road-side granite borders
        for a, b, c, d in (
            (lpts[i], b_lt[i], b_lt[i + 1], lpts[i + 1]),
            (b_rt[i], rpts[i], rpts[i + 1], b_rt[i + 1]),
        ):
            la, lb, lc, ld = [scene.to_local(*p) for p in (a, b, c, d)]
            scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "BordsteinGranitDE", force_up=True)
        # Vertical outer skirt faces (buried 0.55 m so zero levitation & crisp 3D curb riser)
        for a, b in ((lpts[i], lpts[i + 1]), (rpts[i + 1], rpts[i])):
            la, lb = scene.to_local(*a), scene.to_local(*b)
            la_b = (la[0], la[1], la[2] - skirt)
            lb_b = (lb[0], lb[1], lb[2] - skirt)
            scene.mesh.add_quad_auto_uv(la_b, lb_b, lb, la, "BordsteinGranitDE")
        # Cycle 6: segmented granite kerb joints across both caps + risers at every station (1.5 m)
        if i > 0:
            for a_e, a_in_e in ((lpts[i], b_lt[i]), (rpts[i], b_rt[i])):
                tx_, tz_ = lpts[i][0] - lpts[i - 1][0], lpts[i][2] - lpts[i - 1][2]
                tl_ = math.hypot(tx_, tz_) or 1.0
                jx, jz = tx_ / tl_ * 0.022, tz_ / tl_ * 0.022
                c0 = (a_e[0] - jx, a_e[1] + 0.024, a_e[2] - jz); c1 = (a_e[0] + jx, a_e[1] + 0.024, a_e[2] + jz)
                c2 = (a_in_e[0] + jx, a_in_e[1] + 0.024, a_in_e[2] + jz); c3 = (a_in_e[0] - jx, a_in_e[1] + 0.024, a_in_e[2] - jz)
                q1, q2, q3, q4 = [scene.to_local(*p) for p in (c0, c1, c2, c3)]
                scene.mesh.add_quad_auto_uv(q1, q2, q3, q4, "BordsteinJointDE", force_up=True)
                t0 = (c0[0], c0[1] - 0.008, c0[2]); t1 = (c1[0], c1[1] - 0.008, c1[2])
                b0 = (t0[0], t0[1] - skirt, t0[2]); b1 = (t1[0], t1[1] - skirt, t1[2])
                r1, r2, r3, r4 = [scene.to_local(*p) for p in (b0, b1, t1, t0)]
                scene.mesh.add_quad_auto_uv(r1, r2, r3, r4, "BordsteinJointDE")
                scene.mesh.add_quad_auto_uv(r4, r3, r2, r1, "BordsteinJointDE")
    # End caps
    for idx_e, flip in ((0, False), (n_st - 1, True)):
        a, b = lpts[idx_e], rpts[idx_e]
        la, lb = scene.to_local(*a), scene.to_local(*b)
        la_b = (la[0], la[1], la[2] - skirt)
        lb_b = (lb[0], lb[1], lb[2] - skirt)
        if flip:
            scene.mesh.add_quad_auto_uv(la_b, lb_b, lb, la, "BordsteinGranitDE")
        else:
            scene.mesh.add_quad_auto_uv(lb_b, la_b, la, lb, "BordsteinGranitDE")
    # 3) Yellow tactile safety strip inset 0.28 m from track-facing edge (width 0.42 m)
    l_in = []
    for i, (cx, zz) in enumerate(pts):
        vx_, vz_ = rpts[i][0] - lpts[i][0], rpts[i][2] - lpts[i][2]
        vl = math.hypot(vx_, vz_) or 1.0
        ux_, uz_ = vx_ / vl, vz_ / vl
        l_in.append((lpts[i][0] + ux_ * 0.28, lpts[i][1] + 0.025, lpts[i][2] + uz_ * 0.28))
    l_out = b_lt
    for i in range(n_st - 1):
        a, b, c, d = l_in[i], l_out[i], l_out[i + 1], l_in[i + 1]
        la, lb, lc, ld = [scene.to_local(*p) for p in (a, b, c, d)]
        scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "PlatformTactileYellowDE", force_up=True)
    # 4) Dark tubular safety railing along road-facing edge (every 2.2 m)
    r_rail = [(r[0] - (r[0] - l[0]) / max(1e-6, math.hypot(r[0] - l[0], r[2] - l[2])) * 0.05,
               r[2] - (r[2] - l[2]) / max(1e-6, math.hypot(r[0] - l[0], r[2] - l[2])) * 0.05) for l, r in zip(lpts, rpts)]
    # raise railing on top of 0.22 m platform deck
    add_platform_railing(scene, r_rail, base_lift=0.22, height=0.96, post_step=2.2)
    return made


def add_platform_railing(scene, pts_xz, base_lift=0.20, height=1.02, post_step=2.2, mat="SafetyRailDarkDE"):
    """Dark tubular steel railing mounted on top of raised tram platform (posts grounded through deck)."""
    if len(pts_xz) < 2:
        return
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.5:
            continue
        nseg = max(1, int(math.ceil(L / post_step)))
        for k in range(nseg + 1):
            t = k / float(nseg)
            px, pz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            if is_asphalt(scene.fsb, px, pz):
                continue
            gy = sample_ground_y(scene.fsb, px, pz)
            add_world_cyl(scene, px, pz, gy - 0.35, gy + base_lift + height + 0.04, 0.034, mat, segs=8, cap_top=True)
        for k in range(nseg):
            t0, t1 = k / float(nseg), (k + 1) / float(nseg)
            ax_, az_ = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0
            bx_, bz_ = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
            if any(is_asphalt(scene.fsb, qx, qz) for qx, qz in ((ax_, az_), (bx_, bz_), (0.5 * (ax_ + bx_), 0.5 * (az_ + bz_)))):
                continue
            g0 = sample_ground_y(scene.fsb, ax_, az_)
            g1 = sample_ground_y(scene.fsb, bx_, bz_)
            for hh in (base_lift + height, base_lift + height * 0.54):
                add_wire_segment(scene, ax_, g0 + hh, az_, bx_, g1 + hh, bz_, mat, thick=0.030)


def add_catenary_corridor(scene, masts_xz, wire_routes):
    """Green catenary masts with concrete collars + bracket arms + span/contact wires.
    Cycle 4: adds droppers, brighter steel, and thicker contact/span wires for crisp street-level visibility."""
    ok_masts = []
    for mx, mz, yaw_deg in masts_xz:
        if is_asphalt(scene.fsb, mx, mz) or not is_clear_of_asphalt(scene, mx, mz, pad=0.45):
            continue
        gy = sample_ground_y(scene.fsb, mx, mz)
        add_world_cyl(scene, mx, mz, gy - 0.65, gy + 8.0, 0.125, "CatenaryMastGreenDE", segs=10, cap_top=True)
        add_world_cyl(scene, mx, mz, gy - 0.65, gy + 0.30, 0.26, "concrete_conc", segs=10, cap_top=True)
        yaw = math.radians(yaw_deg)
        add_oriented_bar(scene, mx + math.cos(yaw) * 1.65, gy + 7.15, mz - math.sin(yaw) * 1.65,
                         yaw, 3.3, 0.10, 0.10, "CatenaryMastGreenDE")
        add_wire_segment(scene, mx, gy + 6.25, mz,
                         mx + math.cos(yaw) * 3.0, gy + 7.15, mz - math.sin(yaw) * 3.0,
                         "CatenaryWireSteelDE", thick=0.044)
        ok_masts.append((mx, mz, gy, yaw))
    for route in wire_routes:
        pts = route if isinstance(route[0], (tuple, list)) else []
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            ya = sample_ground_y(scene.fsb, a[0], a[1]) + 5.60
            yb = sample_ground_y(scene.fsb, b[0], b[1]) + 5.60
            add_wire_segment(scene, a[0], ya, a[1], b[0], yb, b[1], "CatenaryWireSteelDE", thick=0.048)
    for i in range(len(ok_masts) - 1):
        ax_, az_, ag, ayaw = ok_masts[i]
        bx_, bz_, bg, byaw = ok_masts[i + 1]
        if math.hypot(bx_ - ax_, bz_ - az_) <= 42.0:
            add_wire_segment(scene, ax_, ag + 6.95, az_, bx_, bg + 6.95, bz_, "CatenaryWireSteelDE", thick=0.038)
            # Vertical dropper wire connecting span wire to contact wire
            mx_, mz_ = 0.5 * (ax_ + bx_), 0.5 * (az_ + bz_)
            my_g = sample_ground_y(scene.fsb, mx_, mz_)
            add_wire_segment(scene, mx_, my_g + 5.60, mz_, mx_, my_g + 6.95, mz_, "CatenaryWireSteelDE", thick=0.028)
    print(f"  [tram] placed {len(ok_masts)} catenary masts")


def add_kvg_shelter(scene, pos_xz, yaw_deg, bays=2, name_text="H ARNIMSTRASSE"):
    """Glass KVG tram shelter (mapkit shelter) + aligned green KVG (H) fascia sign box on the roof."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    try:
        info = scene.add_bus_shelter((wx, wz), yaw=yaw_deg, bays=bays, style="de_glass_dark")
    except Exception as exc:
        print("[KS-078] shelter skip:", exc)
        return False
    rad = float(yaw_deg)
    rad_r = math.radians(rad)
    g_y = float(info["anchor_y"]) + 2.72
    L = float(info["length"])
    try:
        skey = make_shop_sign_fit(scene, name_text, bg_rgb=(16, 96, 44), fg_rgb=(250, 250, 246))
    except Exception:
        skey = "KVGGreenDE"
    # Align KVG fascia band & white name panel with shelter local +X (radial = yaw_deg for bus shelter!)
    add_oriented_bar(scene, wx, g_y, wz, rad_r, L + 0.15, 0.14, 0.42, "KVGGreenDE")
    add_oriented_bar(scene, wx + math.sin(rad_r) * 0.62, g_y, wz + math.cos(rad_r) * 0.62, rad_r, min(L - 0.3, 3.5), 0.10, 0.36, skey)
    return True


def add_kvg_departure_totem(scene, pos_xz, yaw_deg, stop_key, stop_name, line1="TRAM 1 - BUS 4", line2="MO-FR 05:00 - 23:30"):
    """Crisp KVG/NVV double-sided departure totem (timetable panel + green H header + steel post)."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz) or not is_clear_of_asphalt(scene, wx, wz, pad=0.40):
        return 0
    try:
        tkey = make_kvg_totem_tex(scene, stop_key, stop_name, line1=line1, line2=line2)
    except Exception:
        tkey = "KVGGreenDE"
    rad = math.radians(float(yaw_deg) + 90.0)
    gmin = min(sample_ground_y(scene.fsb, wx + ox, wz + oz) for ox in (-0.3, 0, 0.3) for oz in (-0.3, 0, 0.3))
    add_compact_pylon(scene, wx, wz, rad, tkey, base_y=gmin, height=2.55, wide=0.74)
    return 1


def add_safety_railing(scene, pts_xz, height=1.05, post_step=2.2, mat="SafetyRailDarkDE"):
    """Dark tubular steel tram platform safety railing following polyline (grounded posts)."""
    if len(pts_xz) < 2:
        return
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.4:
            continue
        nseg = max(1, int(math.ceil(L / post_step)))
        yaw = math.atan2(-(z1 - z0), x1 - x0)
        for k in range(nseg + 1):
            t = k / float(nseg)
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            if is_asphalt(scene.fsb, px, pz):
                continue
            gy = sample_ground_y(scene.fsb, px, pz)
            add_world_cyl(scene, px, pz, gy - 0.35, gy + height + 0.05, 0.032, mat, segs=8, cap_top=True)
        # Horizontal rails
        for k in range(nseg):
            t0, t1 = k / float(nseg), (k + 1) / float(nseg)
            ax_, az_ = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0
            bx_, bz_ = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
            g0 = sample_ground_y(scene.fsb, ax_, az_)
            g1 = sample_ground_y(scene.fsb, bx_, bz_)
            if is_asphalt(scene.fsb, ax_, az_) or is_asphalt(scene.fsb, bx_, bz_):
                continue
            for hh in (height, height * 0.55):
                add_wire_segment(scene, ax_, g0 + hh, az_, bx_, g1 + hh, bz_, mat, thick=0.028)


def add_platform_ribbon(scene, pts_xz, width=2.3, lift=0.20, edge_tactile=True):
    """Raised paver tram platform ribbon complying strictly with live GM_ASPHALT:
    top at max_ground + lift with granite kerb edging and optional yellow tactile edge strip."""
    # Top surface (paver) hugging non-asphalt ground strictly
    n = add_flat_ribbon(scene, pts_xz, width=width, y_lift=lift, mat="PlatformPaverDE", step=2.0,
                        avoid_asphalt=True, pad_asph=0.06, skirts=True)
    # Yellow tactile safety strip along one side (inner road-facing edge)
    if edge_tactile and len(pts_xz) >= 2:
        off_pts = []
        for i in range(len(pts_xz)):
            i0 = max(0, i - 1)
            i1 = min(len(pts_xz) - 1, i + 1)
            dx = pts_xz[i1][0] - pts_xz[i0][0]
            dz = pts_xz[i1][1] - pts_xz[i0][1]
            L = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / L, dx / L
            # shift toward road side (left of direction)
            off_pts.append((pts_xz[i][0] + nx * (width * 0.5 - 0.36), pts_xz[i][1] + nz * (width * 0.5 - 0.36)))
        add_flat_ribbon(scene, off_pts, width=0.42, y_lift=lift + 0.012, mat="PlatformTactileYellowDE", step=2.0,
                        avoid_asphalt=True, pad_asph=0.04, skirts=False)
    return n


def add_zebra_crossing(scene, center_xz, walk_axis_deg, road_width=7.5, band_w=3.2, n_bars=7):
    """RM_ZebraCrossingDE exempt zebra crossing lying +0.018 m over GM_ASPHALT.
    walk_axis_deg: direction pedestrians walk (crossing the road); bars are perpendicular."""
    cx, cz = center_xz
    wa = math.radians(walk_axis_deg)
    ux, uz = math.cos(wa), -math.sin(wa)        # walk direction
    vx, vz = -uz, ux                            # along road
    hw = road_width * 0.5
    bar_w = 0.50
    n = max(3, int(min(12, round(road_width / 1.05))))
    pitch = road_width / n
    placed = 0
    for k in range(n):
        off_u = -hw + (k + 0.5) * pitch
        # two halves along walk direction so it hugs crown
        for seg in (-1, 1):
            u_a = off_u - bar_w * 0.5
            u_b = off_u + bar_w * 0.5
            v_a = seg * 0.25 * band_w - band_w * 0.25
            v_b = v_a + band_w * 0.5
            corners = [
                (cx + ux * u_a + vx * v_a, cz + uz * u_a + vz * v_a),
                (cx + ux * u_b + vx * v_a, cz + uz * u_b + vz * v_a),
                (cx + ux * u_b + vx * v_b, cz + uz * u_b + vz * v_b),
                (cx + ux * u_a + vx * v_b, cz + uz * u_a + vz * v_b),
            ]
            if all(is_asphalt(scene.fsb, q[0], q[1]) for q in corners):
                if _wpos_flat_quad(scene, corners, 0.018, "RM_ZebraCrossingDE"):
                    placed += 1
    return placed


def add_lane_markings(scene, center_xz, axis_deg, length=16.0, spacing=5.2, dash_len=2.4, width=0.14,
                      mat="RM_LaneWhiteDE", stop_line_at=None, stop_width=3.0):
    """RM_* exempt road lane dashes and optional stop line at +0.017 m over GM_ASPHALT (0 road_hits)."""
    cx, cz = center_xz
    a = math.radians(axis_deg)
    ux, uz = math.cos(a), -math.sin(a)
    vx, vz = -uz, ux
    n_dash = max(1, int(length / spacing))
    placed = 0
    for k in range(n_dash):
        off = -length * 0.5 + (k + 0.5) * (length / n_dash)
        if stop_line_at is not None and abs(off - stop_line_at) < 2.2:
            continue
        mid_x, mid_z = cx + ux * off, cz + uz * off
        hw = width * 0.5
        hl = dash_len * 0.5
        corners = [
            (mid_x - ux * hl - vx * hw, mid_z - uz * hl - vz * hw),
            (mid_x + ux * hl - vx * hw, mid_z + uz * hl - vz * hw),
            (mid_x + ux * hl + vx * hw, mid_z + uz * hl + vz * hw),
            (mid_x - ux * hl + vx * hw, mid_z - uz * hl + vz * hw),
        ]
        mid_c = (mid_x, mid_z)
        edge_mids = [(0.5 * (corners[i][0] + corners[(i + 1) % 4][0]), 0.5 * (corners[i][1] + corners[(i + 1) % 4][1])) for i in range(4)]
        lo_x_, hi_x_ = min(q[0] for q in corners), max(q[0] for q in corners)
        lo_z_, hi_z_ = min(q[1] for q in corners), max(q[1] for q in corners)
        bb_pts = [(lo_x_, lo_z_), (hi_x_, lo_z_), (lo_x_, hi_z_), (hi_x_, hi_z_)]
        probe_pts = corners + [mid_c] + edge_mids + bb_pts
        if all(is_asphalt(scene.fsb, q[0], q[1]) for q in probe_pts):
            rys = [scene.fsb.surface_y(q[0], q[1], mode="road") for q in probe_pts]
            # Warp 4 corners to follow exact FSB road elevation so no corner floats > 0.04 m over sloped asphalt
            if max(rys) - min(rys) <= 0.12:
                c_pts = []
                for qx, qz in corners:
                    ry_ = scene.fsb.surface_y(qx, qz, mode="road") + 0.017
                    c_pts.append(scene.to_local(qx, ry_, qz))
                e1 = (c_pts[1][0] - c_pts[0][0], c_pts[1][1] - c_pts[0][1])
                e2 = (c_pts[3][0] - c_pts[0][0], c_pts[3][1] - c_pts[0][1])
                if e1[0] * e2[1] - e1[1] * e2[0] < 0:
                    c_pts = [c_pts[0], c_pts[3], c_pts[2], c_pts[1]]
                scene.mesh.add_quad_auto_uv(c_pts[0], c_pts[1], c_pts[2], c_pts[3], mat, force_up=True)
                placed += 1
    if stop_line_at is not None:
        mid_x, mid_z = cx + ux * stop_line_at, cz + uz * stop_line_at
        sw = stop_width * 0.5
        sl = 0.19
        corners = [
            (mid_x - ux * sl - vx * sw, mid_z - uz * sl - vz * sw),
            (mid_x + ux * sl - vx * sw, mid_z + uz * sl - vz * sw),
            (mid_x + ux * sl + vx * sw, mid_z + uz * sl + vz * sw),
            (mid_x - ux * sl + vx * sw, mid_z - uz * sl + vz * sw),
        ]
        lo_x_, hi_x_ = min(q[0] for q in corners), max(q[0] for q in corners)
        lo_z_, hi_z_ = min(q[1] for q in corners), max(q[1] for q in corners)
        bb_pts = [(lo_x_, lo_z_), (hi_x_, lo_z_), (lo_x_, hi_z_), (hi_x_, hi_z_)]
        probe_pts = corners + [(mid_x, mid_z)] + bb_pts
        if all(is_asphalt(scene.fsb, q[0], q[1]) for q in probe_pts):
            rys = [scene.fsb.surface_y(q[0], q[1], mode="road") for q in probe_pts]
            if max(rys) - min(rys) <= 0.12:
                c_pts = []
                for qx, qz in corners:
                    ry_ = scene.fsb.surface_y(qx, qz, mode="road") + 0.017
                    c_pts.append(scene.to_local(qx, ry_, qz))
                e1 = (c_pts[1][0] - c_pts[0][0], c_pts[1][1] - c_pts[0][1])
                e2 = (c_pts[3][0] - c_pts[0][0], c_pts[3][1] - c_pts[0][1])
                if e1[0] * e2[1] - e1[1] * e2[0] < 0:
                    c_pts = [c_pts[0], c_pts[3], c_pts[2], c_pts[1]]
                scene.mesh.add_quad_auto_uv(c_pts[0], c_pts[1], c_pts[2], c_pts[3], "RM_LaneStopDE", force_up=True)
                placed += 1
    return placed


def add_traffic_signal(scene, wx, wz, yaw_deg):
    """Grounded German traffic signal pole with 3-lamp head (red/amber/green)."""
    if is_asphalt(scene.fsb, wx, wz) or not is_clear_of_asphalt(scene, wx, wz, pad=0.4):
        return False
    gy = sample_ground_y(scene.fsb, wx, wz)
    add_world_cyl(scene, wx, wz, gy - 0.55, gy + 3.65, 0.070, "GalvSteelDE", segs=8, cap_top=True)
    add_world_cyl(scene, wx, wz, gy - 0.55, gy + 0.25, 0.16, "plinth_dark_de", segs=8, cap_top=True)
    rad = math.radians(yaw_deg)
    # Housing box (facing yaw direction, offset from pole top)
    hx = wx + math.cos(rad) * 0.16
    hz = wz - math.sin(rad) * 0.16
    add_oriented_bar(scene, hx, gy + 3.15, hz, rad, 0.34, 0.24, 0.98, "TrafficSignalBlackDE")
    for k, mat in enumerate(("SignalRedDE", "SignalAmberDE", "SignalGreenDE")):
        ly = gy + 3.45 - k * 0.30
        lx = wx + math.cos(rad) * 0.285
        lz = wz - math.sin(rad) * 0.285
        add_oriented_bar(scene, lx, ly, lz, rad, 0.21, 0.06, 0.21, mat)
    scene.prop_anchors.append({
        "kind": "traffic_signal", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3),
        "bottom_y": round(gy - 0.55, 3), "embed_m": 0.55,
    })
    return True


def add_stvo_sign_safe(scene, pos_xz, yaw, code="Z205", height=2.2):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if scene.is_asphalt(wx, wz) or not is_clear_of_asphalt(scene, wx, wz, pad=0.25):
        return
    gmin = min(scene.ground_y(wx + ox, wz + oz) for ox in (-0.3, 0, 0.3) for oz in (-0.3, 0, 0.3))
    anchor_y = gmin - 0.22
    c0 = scene.to_local(wx, anchor_y, wz)
    scene.mesh.add_cylinder_world(c0[0], c0[1], anchor_y - scene.anchor_y,
                                  (gmin - scene.anchor_y) + height + 0.08, 0.032, "GalvSteelDE", segs=8, cap_top=True)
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

    p_tl = loc_pt(-hw, hh, 0.02); p_tr = loc_pt(hw, hh, 0.02)
    p_bl = loc_pt(-hw, -hh, 0.02); p_br = loc_pt(hw, -hh, 0.02)
    p_tl_b = loc_pt(-hw, hh, 0.008); p_tr_b = loc_pt(hw, hh, 0.008)
    p_bl_b = loc_pt(-hw, -hh, 0.008); p_br_b = loc_pt(hw, -hh, 0.008)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_bl, p_br, p_tr, p_tl)],
                        "StvoSignsAtlasDE", uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=False)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_br_b, p_bl_b, p_tl_b, p_tr_b)],
                        "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    scene.prop_anchors.append({
        "kind": f"stvo_{code}", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3), "embed_m": 0.22,
    })


def add_compact_hedge(scene, pts_xz, height=1.08, width=0.85, seed=42, step=0.85):
    """Compact organic alpha-MASK hedge (~26 verts/m vs 230 verts/m for scene.add_hedge):
    - inner dark BotanicalLeafDarkDE core ribbon (buried 0.18 m, recessed 12% so cards overhang)
    - alternating angled BotanicalLeafMaskDE leaf cards along both sides + top crown (~0.95 m cards
      overlapping every 0.85 m). Visually lush & continuous at street level, ~9x cheaper in verts."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return 0
    rng = random.Random(int(seed))
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        if seg < 1e-4:
            continue
        n = max(1, int(math.ceil(seg / step)))
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    if len(samples) < 2:
        return 0
    n_s = len(samples)
    hw = width * 0.44  # inner core half-width (cards overhang outward)
    core_h = height * 0.86
    # 1) Inner dark ribbon core (left side, right side, top) along consecutive samples
    left_c, right_c, top_y = [], [], []
    tangents = []
    for idx, (wx, wz) in enumerate(samples):
        i0, i1 = max(0, idx - 1), min(n_s - 1, idx + 1)
        dx, dz = samples[i1][0] - samples[i0][0], samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        tangents.append((ux, uz, nx, nz))
        gy = sample_ground_y(scene.fsb, wx, wz)
        yb = gy - 0.16
        yt = gy + core_h
        top_y.append((gy, yt))
        left_c.append(((wx + nx * hw, yb, wz + nz * hw), (wx + nx * hw * 0.86, yt, wz + nz * hw * 0.86)))
        right_c.append(((wx - nx * hw, yb, wz - nz * hw), (wx - nx * hw * 0.86, yt, wz - nz * hw * 0.86)))
    for i in range(n_s - 1):
        # Left & right dark core walls
        l0b, l0t = left_c[i]
        l1b, l1t = left_c[i + 1]
        r0b, r0t = right_c[i]
        r1b, r1t = right_c[i + 1]
        for quad in ((l0b, l1b, l1t, l0t), (r1b, r0b, r0t, r1t)):
            ql = [scene.to_local(*p) for p in quad]
            scene.mesh.add_quad_auto_uv(ql[0], ql[1], ql[2], ql[3], "BotanicalLeafDarkDE", uv_scale=1.2)
        # Dark top strip bridging left & right core tops
        tq = [l0t, l1t, r1t, r0t]
        ql = [scene.to_local(*p) for p in tq]
        scene.mesh.add_quad_auto_uv(ql[0], ql[1], ql[2], ql[3], "BotanicalLeafDarkDE", uv_scale=1.2, force_up=True)
    # 2) Leaf cards wrapping sides & top at every station
    card_w = max(0.85, min(1.35, step * 1.18))
    for idx, (wx, wz) in enumerate(samples):
        ux, uz, nx, nz = tangents[idx]
        gy, yt = top_y[idx]
        h_cur = core_h * rng.uniform(0.95, 1.04)
        yaw_t = math.atan2(-uz, ux)
        # Left & right side cards facing outward (tangent-horizontal + vertical planes, slight organic curve)
        for side in (-1.0, 1.0):
            for tier_frac in (0.42, 0.83):
                px = wx + nx * side * (hw - 0.02) + ux * rng.uniform(-0.08, 0.08)
                pz = wz + nz * side * (hw - 0.02) + uz * rng.uniform(-0.08, 0.08)
                py = gy + h_cur * tier_frac + rng.uniform(-0.03, 0.03)
                yaw_c = yaw_t + rng.uniform(-0.16, 0.16) * side
                tilt_c = rng.uniform(-0.10, 0.12)
                cy_, sy_ = math.cos(yaw_c), math.sin(yaw_c)
                ct, st = math.cos(tilt_c), math.sin(tilt_c)
                u_vec = (cy_ * ct, sy_ * ct, st)
                v_vec = (-sy_ * 0.32, cy_ * 0.32, 0.94)
                c_loc = scene.to_local(px, py, pz)
                mat_c = "BotanicalLeafMaskDE" if ((idx + int(side + 2)) % 4 != 0) else "BotanicalLeafDarkDE"
                scene.add_foliage_card(c_loc, u_vec, v_vec, card_w * 0.52, min(0.50, height * 0.44), mat_name=mat_c)
        # Top crown cards (mostly horizontal leafy canopy spanning tangent & width, slight dome)
        for kt in (-1, 1):
            px = wx + nx * kt * (hw * 0.42) + ux * rng.uniform(-0.08, 0.08)
            pz = wz + nz * kt * (hw * 0.42) + uz * rng.uniform(-0.08, 0.08)
            py = gy + h_cur + 0.015 + rng.uniform(-0.02, 0.025)
            yaw_c = yaw_t + kt * 0.14 + rng.uniform(-0.18, 0.18)
            cy_, sy_ = math.cos(yaw_c), math.sin(yaw_c)
            u_vec = (cy_, sy_, 0.16)
            v_vec = (-sy_, cy_, 0.16)
            c_loc = scene.to_local(px, py, pz)
            scene.add_foliage_card(c_loc, u_vec, v_vec, card_w * 0.54, width * 0.44, mat_name="BotanicalLeafMaskDE")
    return 1


def add_compact_bench(scene, wx, wz, yaw_rad, base_y=None):
    """Grounded German park bench (~84 verts): 2 buried steel leg frames, timber slat seat + backrest."""
    if base_y is None:
        base_y = min(sample_ground_y(scene.fsb, wx + ox, wz + oz)
                     for ox, oz in ((0, 0), (0.75, 0), (-0.75, 0), (0, 0.25), (0, -0.25))) - 0.03
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    for sx in (-0.78, 0.78):
        lx, lz = wx + sx * ca, wz - sx * sa
        add_world_cyl(scene, lx, lz, base_y - 0.32, base_y + 0.44, 0.045, "DarkMetalFrameDE", segs=6, cap_top=True)
        # Back support riser
        bx, bz = lx - 0.21 * sa, lz - 0.21 * ca
        add_world_cyl(scene, bx, bz, base_y + 0.38, base_y + 0.96, 0.036, "DarkMetalFrameDE", segs=6, cap_top=True)
    add_oriented_bar(scene, wx, base_y + 0.47, wz, yaw_rad, 1.86, 0.46, 0.075, "BenchWoodDE")
    add_oriented_bar(scene, wx - 0.22 * sa, base_y + 0.80, wz - 0.22 * ca, yaw_rad, 1.86, 0.065, 0.40, "BenchWoodDE")
    scene.prop_anchors.append({
        "kind": "bench", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y - 0.32, 3),
        "bottom_y": round(base_y - 0.32, 3), "embed_m": 0.32,
    })
    return 1


def add_compact_bollard(scene, wx, wz, base_y=None):
    """Grounded German drop-post / StVO bollard (~44 verts) with reflective collar."""
    if base_y is None:
        base_y = sample_ground_y(scene.fsb, wx, wz) - 0.03
    add_world_cyl(scene, wx, wz, base_y - 0.30, base_y + 0.84, 0.062, "DarkMetalFrameDE", segs=6, cap_top=True)
    add_world_cyl(scene, wx, wz, base_y + 0.56, base_y + 0.74, 0.066, "WhiteFrameDE", segs=6, cap_top=False)
    add_world_cyl(scene, wx, wz, base_y - 0.30, base_y + 0.06, 0.13, "plinth_dark_de", segs=6, cap_top=True)
    return 1


def add_compact_planter(scene, wx, wz, yaw_rad, base_y=None):
    """Grounded hexagonal concrete planter (~60 verts) with soil bed & organic shrub cards."""
    if base_y is None:
        base_y = min(sample_ground_y(scene.fsb, wx + ox, wz + oz)
                     for ox, oz in ((0, 0), (0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5))) - 0.03
    add_world_cyl(scene, wx, wz, base_y - 0.30, base_y + 0.58, 0.56, "concrete_conc", segs=6, cap_top=True)
    add_world_cyl(scene, wx, wz, base_y + 0.30, base_y + 0.61, 0.48, "BotanicalLeafDarkDE", segs=6, cap_top=True)
    # 3 crossed botanical shrub cards
    for k in range(3):
        ang = yaw_rad + k * (math.pi / 3.0)
        u_vec = (math.cos(ang), math.sin(ang), 0.15)
        v_vec = (-math.sin(ang), math.cos(ang), 0.85)
        c_loc = scene.to_local(wx, base_y + 0.92, wz)
        scene.add_foliage_card(c_loc, u_vec, v_vec, 0.40, 0.36, mat_name="BotanicalLeafMaskDE")
    scene.prop_anchors.append({
        "kind": "planter", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y - 0.30, 3),
        "bottom_y": round(base_y - 0.30, 3), "embed_m": 0.30,
    })
    return 1


def add_compact_postbox(scene, wx, wz, yaw_rad, base_y=None):
    """Grounded German Deutsche Post yellow pillar/box (~76 verts) on steel pedestal."""
    if base_y is None:
        base_y = sample_ground_y(scene.fsb, wx, wz) - 0.03
    add_world_cyl(scene, wx, wz, base_y - 0.32, base_y + 0.74, 0.075, "DarkMetalFrameDE", segs=6, cap_top=True)
    add_oriented_bar(scene, wx, base_y + 0.98, wz, yaw_rad, 0.52, 0.34, 0.44, "DHLYellowDE")
    add_oriented_bar(scene, wx + math.sin(yaw_rad) * 0.18, base_y + 0.98, wz + math.cos(yaw_rad) * 0.18,
                     yaw_rad, 0.34, 0.04, 0.07, "DarkMetalFrameDE")
    add_oriented_bar(scene, wx, base_y + 1.22, wz, yaw_rad, 0.57, 0.38, 0.05, "WhiteFrameDE")
    scene.prop_anchors.append({
        "kind": "post_box", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y - 0.32, 3),
        "bottom_y": round(base_y - 0.32, 3), "embed_m": 0.32,
    })
    return 1


def add_compact_pylon(scene, wx, wz, yaw_rad, tex_key, base_y=None, height=2.55, wide=0.78):
    """Crisp grounded KVG/NVV departure totem or brand pylon with 2-sided timetable/logo texture."""
    if base_y is None:
        base_y = min(sample_ground_y(scene.fsb, wx + ox, wz + oz)
                     for ox in (-0.3, 0, 0.3) for oz in (-0.3, 0, 0.3)) - 0.22
    # Galvanized pedestal + dark frame box
    add_world_cyl(scene, wx, wz, base_y - 0.35, base_y + 0.32, 0.085, "DarkMetalFrameDE", segs=6, cap_top=True)
    add_world_cyl(scene, wx, wz, base_y + 0.28, base_y + height - 0.06, 0.045, "GalvSteelDE", segs=6, cap_top=True)
    add_oriented_bar(scene, wx, base_y + 1.35, wz, yaw_rad, wide, 0.10, height - 0.55, "KVGGreenDE")
    tx, tz = math.cos(yaw_rad), -math.sin(yaw_rad)
    nx_, nz_ = math.sin(yaw_rad), math.cos(yaw_rad)
    hw = wide * 0.46
    y0, y1 = base_y + 0.56, base_y + 2.16
    for sgn in (1.0, -1.0):
        off = 0.056 * sgn
        p_bl = (wx - tx * hw + nx_ * off, y0, wz - tz * hw + nz_ * off)
        p_br = (wx + tx * hw + nx_ * off, y0, wz + tz * hw + nz_ * off)
        p_tr = (wx + tx * hw + nx_ * off, y1, wz + tz * hw + nz_ * off)
        p_tl = (wx - tx * hw + nx_ * off, y1, wz - tz * hw + nz_ * off)
        la, lb, lc, ld = [scene.to_local(*p) for p in (p_bl, p_br, p_tr, p_tl)]
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        wx_n = nx_ * sgn
        loc_nx, loc_ny = wx_n, -nz_ * sgn
        if cnx * loc_nx + cny * loc_ny >= 0.0:
            pts, uvs = (la, lb, lc, ld), [(0, 0), (1, 0), (1, 1), (0, 1)]
        else:
            pts, uvs = (lb, la, ld, lc), [(1, 0), (0, 0), (0, 1), (1, 1)]
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, tex_key, uvs=uvs, smooth=False)
    scene.prop_anchors.append({
        "kind": "pylon", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y - 0.35, 3),
        "bottom_y": round(base_y - 0.35, 3), "embed_m": 0.35,
    })
    return 1


def add_garden_gate(scene, wx, wz, yaw_rad, base_y, width=1.05, height=1.18):
    """Front-yard German entrance gate (~72 verts): 2 concrete piers + dark metal gate leaf & rails.
    Cycle 7: bespoke compact mesh (4-quad piers without buried underside, 1-quad coping caps, 1-quad
    leaf plates front+back + top rail strip) instead of 8 oriented bars (192 v) -> saves ~120 v/gate."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    ax0, ax1 = ca, -sa      # gate width axis (world x, z)
    az0, az1 = sa, ca       # gate thickness axis (world x, z)

    def gp(su, sv, y):
        return (wx + ax0 * su + az0 * sv, y, wz + ax1 * su + az1 * sv)

    def quad_w(pts_w, mat, inside):
        p0, p1, p2, p3 = pts_w
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        cx_ = 0.25 * (p0[0] + p1[0] + p2[0] + p3[0])
        cy_ = 0.25 * (p0[1] + p1[1] + p2[1] + p3[1])
        cz_ = 0.25 * (p0[2] + p1[2] + p2[2] + p3[2])
        if nx * (cx_ - inside[0]) + ny * (cy_ - inside[1]) + nz * (cz_ - inside[2]) < 0.0:
            pts_w = (p0, p3, p2, p1)
        idxs = [scene.mesh.add_vert(*scene.to_local(*p)) for p in pts_w]
        scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)

    def pier(su, sv, hx, sz, y0, y1, mat, cap=False):
        c = [(su - hx, sv - sz), (su + hx, sv - sz), (su + hx, sv + sz), (su - hx, sv + sz)]
        ins = gp(su, sv, 0.5 * (y0 + y1))
        if not cap:
            for i in range(4):
                j = (i + 1) % 4
                quad_w([gp(c[i][0], c[i][1], y0), gp(c[j][0], c[j][1], y0),
                        gp(c[j][0], c[j][1], y1), gp(c[i][0], c[i][1], y1)], mat, ins)
        quad_w([gp(c[0][0], c[0][1], y1), gp(c[1][0], c[1][1], y1),
                gp(c[2][0], c[2][1], y1), gp(c[3][0], c[3][1], y1)], mat, ins)

    for sgn in (-1.0, 1.0):
        s_p = sgn * (width * 0.5 + 0.16)
        pier(s_p, 0.0, 0.12, 0.12, base_y - 0.10, base_y + height, "PlasterCreamBrightDE")
        pier(s_p, 0.0, 0.155, 0.155, base_y + height, base_y + height + 0.08, "plinth_dark_de", cap=True)
    # Gate leaf (two halves: dark steel picket plates front+back, grounded flush at bottom, + top rail)
    leaf_h = height + 0.10
    for sgn in (-1.0, 1.0):
        su_c = sgn * width * 0.24
        hw_ = width * 0.23
        y0 = base_y + 0.44 * height - 0.05 - leaf_h * 0.5
        y1 = y0 + leaf_h
        ins = gp(su_c, 0.0, 0.5 * (y0 + y1))
        for sv in (-0.0225, 0.0225):
            quad_w([gp(su_c - hw_, sv, y0), gp(su_c + hw_, sv, y0),
                    gp(su_c + hw_, sv, y1), gp(su_c - hw_, sv, y1)], "SafetyRailDarkDE", ins)
        # top rail strip (proud cap over the leaf)
        yr = base_y + 0.91 * height
        quad_w([gp(su_c - hw_, -0.032, yr), gp(su_c + hw_, -0.032, yr),
                gp(su_c + hw_, 0.032, yr), gp(su_c - hw_, 0.032, yr)], "SafetyRailDarkDE",
               gp(su_c, 0.0, yr - 0.1))
    return 1


def add_hedge_safe(scene, pts_xz, height=1.05, width=0.82, seed=42, footprints=None, style="privet_trimmed"):
    """Organic alpha-MASK hedge routed through compact emitter (samples kept strictly off asphalt/buildings)."""
    if footprints is None:
        footprints = []
    if len(pts_xz) < 2:
        return 0
    clear_pad = width * 0.5 + 0.72
    samples = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(seg / 0.8)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    runs = []
    cur = []
    for (x, z) in samples:
        ok = (is_clear_of_asphalt(scene, x, z, pad=clear_pad)
              and is_clear_of_boxes(x, z, footprints, margin=width * 0.5 + 1.1))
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
        if len(run) <= 4:
            trimmed = list(run)
        else:
            # Trim only one end sample when clear_pad already protects card overhang
            trimmed = run[1:-1]
        if len(trimmed) < 2:
            trimmed = list(run)
        if len(trimmed) < 2:
            continue
        if len(trimmed) > 9:
            step_i = (len(trimmed) - 1) / 8.0
            trimmed = [trimmed[int(round(k * step_i))] for k in range(9)]
        try:
            add_compact_hedge(scene, trimmed, height=height, width=width, seed=seed + made, step=0.90)
            made += 1
        except Exception as exc:
            print("[KS-078] hedge skip:", exc)
    return made


def add_lamp_row_custom(scene, pts_xz, spacing=26.0, height=8.2, min_dedup_m=11.0):
    """Own grounded LED street lamp row with a single fully-welded mesh component:
    buried pole + overlapping arm + overlapping luminaire head (never levitates)."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if not pts:
        return 0
    spacing = max(4.0, float(spacing))
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < 1e-3:
        stations = [pts[0]]
    else:
        n_l = max(1, int(math.floor(total / spacing)))
        stations = []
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
        sp = safe_spot(scene, wx0, wz0, [], pad=1.1, bld_margin=0.0, max_r=3.5)
        if sp is None:
            sp = (wx0, wz0)
        wx, wz = sp
        if is_asphalt(scene.fsb, wx, wz):
            continue
        if not scene.register_lamp(wx, wz, min_dedup_m=min_dedup_m):
            continue
        placed += 1
        gy = min(sample_ground_y(scene.fsb, wx + ox, wz + oz) for ox in (-0.35, 0, 0.35) for oz in (-0.35, 0, 0.35))
        # 1) Buried concrete foot collar
        add_world_cyl(scene, wx, wz, gy - 0.55, gy + 0.28, 0.16, "plinth_dark_de", segs=8, cap_top=True)
        # 2) Galvanized pole (buried -0.55)
        add_world_cyl(scene, wx, wz, gy - 0.55, gy + height, 0.070, "GalvSteelDE", segs=8, cap_top=True)
        # 3) Overlapping horizontal arm: spans wx-0.10..wx+1.65 -> welds into pole & head (<=0.15m)
        add_oriented_bar(scene, wx + 0.775, gy + height - 0.01, wz, 0.0, 1.75, 0.085, 0.085, "GalvSteelDE")
        # 4) Luminaire head overlapping arm end by ~0.36 m
        add_oriented_bar(scene, wx + 1.60, gy + height - 0.01, wz, 0.0, 0.66, 0.26, 0.14, "DarkMetalFrameDE")
        scene.prop_anchors.append({
            "kind": "lamp", "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(gy, 3), "anchor_y": round(gy - 0.55, 3),
            "bottom_y": round(gy - 0.55, 3), "embed_m": 0.55,
        })
    return placed


def add_tree_safe(scene, wx, wz, footprints, species="linden", scale=0.9, min_sep=8.0, pad=1.3):
    sp = safe_spot(scene, wx, wz, footprints, pad=pad, bld_margin=2.2, max_r=6.0)
    if sp is None:
        return None
    tx, tz = sp
    if scene.is_asphalt(tx, tz):
        return None
    if any(math.hypot(tx - px, tz - pz) < min_sep for px, pz in GLOBAL_TREES):
        return None
    scene.add_tree((tx, tz), species=species, scale=scale, yaw_deg=round((tx * 37.0 + tz * 17.0) % 360.0, 1))
    GLOBAL_TREES.append((tx, tz))
    return (tx, tz)


def scatter_trees(scene, footprints, count, x_range, z_range, bbox, seed=101, min_sep=9.5, pad=1.4,
                  species=("linden", "linden", "oak", "birch")):
    xmin, xmax, zmin, zmax = bbox
    rng = random.Random(seed)
    placed = 0
    attempts = 0
    while placed < count and attempts < count * 60:
        attempts += 1
        tx = rng.uniform(max(xmin + 4, x_range[0]), min(xmax - 4, x_range[1]))
        tz = rng.uniform(max(zmin + 4, z_range[0]), min(zmax - 4, z_range[1]))
        sp = species[placed % len(species)]
        res = add_tree_safe(scene, tx, tz, footprints, species=sp, scale=round(rng.uniform(0.80, 1.10), 2),
                            min_sep=min_sep, pad=pad)
        if res is not None:
            placed += 1
    return placed


def add_detail_props(scene, footprints, items, pad=0.9):
    """Place list of (fn, pos, kwargs) props safely off asphalt/buildings."""
    n = 0
    for fn, pos, kwargs in items:
        sp = safe_spot(scene, pos[0], pos[1], footprints, pad=pad, bld_margin=1.0, max_r=4.0)
        if sp is None:
            continue
        try:
            by = min(scene.fsb.surface_y(sp[0] + ox, sp[1] + oz, mode="max_ground")
                     for ox, oz in ((0, 0), (0.6, 0), (-0.6, 0), (0, 0.6), (0, -0.6))) - 0.04
            fn(scene, sp, base_y=by, **kwargs)
            n += 1
        except Exception as exc:
            print("[KS-078] prop skip:", exc)
    return n


# ---------------------------------------------------------------------------
# Block definitions (10 disjoint sub-blocks)
# ---------------------------------------------------------------------------
BLOCKS = [
    # key, id, name, anchor, radius, mask box (xmin, xmax, zmin, zmax)
    ("n1", "ks078_nw1_simmershaeuser_gardens",
     "KS-078 NW Simmershaeuser Str. Gardens",
     (7560.0, -9760.0), 320.0, (7401.0, 7614.5, -10049.0, -9656.0)),
    ("n2a", "ks078_nw2_brentanostrasse_north",
     "KS-078 NW Brentanostrasse Terraces North",
     (7690.0, -9700.0), 300.0, (7614.5, 7767.8, -9744.5, -9656.0)),
    ("n2s", "ks078_nw2s_brentanostrasse_mid",
     "KS-078 NW Brentanostrasse Terraces Mid",
     (7690.0, -9800.0), 300.0, (7614.5, 7767.8, -9850.0, -9744.5)),
    ("n2b", "ks078_nw3_brentanostrasse_south",
     "KS-078 NW Brentanostrasse South & Simmershaeuser Hall",
     (7685.0, -9950.0), 360.0, (7614.5, 7767.8, -10049.0, -9850.0)),
    ("n3a", "ks078_nw4_wielandstrasse",
     "KS-078 NW Wielandstrasse & Quellbach",
     (7850.0, -9715.0), 300.0, (7767.8, 7935.2, -9770.0, -9656.0)),
    ("n3s", "ks078_nw4s_wielandstrasse_south",
     "KS-078 NW Wielandstrasse South",
     (7850.0, -9810.0), 300.0, (7767.8, 7935.2, -9850.0, -9770.0)),
    ("n3b", "ks078_nw5_ihringshausen_gewerbe",
     "KS-078 NW Ihringshaeuser Str. Gewerbegebiet West",
     (7850.0, -9980.0), 380.0, (7767.8, 7935.2, -10049.0, -9850.0)),
    ("sw1a", "ks078_sw1_fasanenhof_west_north",
     "KS-078 SW Fasanenhof West North",
     (7510.0, -9425.0), 320.0, (7401.0, 7614.5, -9500.0, -9351.0)),
    ("sw1b", "ks078_sw2_fasanenhof_west_south",
     "KS-078 SW Fasanenhof West South",
     (7515.0, -9580.0), 320.0, (7401.0, 7614.5, -9656.0, -9500.0)),
    ("sw2a", "ks078_sw3_arnimstrasse_west_north",
     "KS-078 SW Arnimstrasse West North",
     (7690.0, -9425.0), 320.0, (7614.5, 7767.8, -9500.0, -9351.0)),
    ("sw2b", "ks078_sw4_arnimstrasse_west_south",
     "KS-078 SW Arnimstrasse West South",
     (7690.0, -9552.0), 300.0, (7614.5, 7767.8, -9605.0, -9500.0)),
    ("sw2c", "ks078_sw4s_arnimstrasse_far_south",
     "KS-078 SW Arnimstrasse Far South",
     (7690.0, -9630.0), 300.0, (7614.5, 7767.8, -9656.0, -9605.0)),
    ("sw3a", "ks078_sw5_arnimstrasse_kiosk_north",
     "KS-078 SW Arnimstrasse Kiosk & North Corridor",
     (7850.0, -9425.0), 320.0, (7767.8, 7935.2, -9500.0, -9351.0)),
    ("sw3w", "ks078_sw6w_arnimstrasse_west",
     "KS-078 SW Arnimstrasse Terrace Houses West",
     (7820.0, -9580.0), 320.0, (7767.8, 7875.0, -9656.0, -9500.0)),
    ("sw3b", "ks078_sw6_arnimstrasse_tram_stop",
     "KS-078 SW Tramhaltestelle Arnimstrasse Corridor",
     (7905.0, -9580.0), 300.0, (7875.0, 7935.2, -9656.0, -9500.0)),
    ("se1", "ks078_se1_ihringshausen_loop_north",
     "KS-078 SE Ihringshaeuser Loop North & Shops",
     (7995.0, -9425.0), 320.0, (7935.2, 8060.0, -9500.0, -9351.0)),
    ("se1s", "ks078_se1s_ihringshausen_loop_south",
     "KS-078 SE Ihringshaeuser Loop South Slabs",
     (7995.0, -9580.0), 320.0, (7935.2, 8060.0, -9656.0, -9500.0)),
    ("se2a", "ks078_se2_kita_fasanenhof",
     "KS-078 SE Kita Fasanenhof & Bromeisstrasse North",
     (8125.0, -9420.0), 320.0, (8060.0, 8185.0, -9490.0, -9351.0)),
    ("se2s", "ks078_se2s_bromeisstrasse_south_slabs",
     "KS-078 SE Bromeisstrasse South Slabs",
     (8125.0, -9575.0), 320.0, (8060.0, 8185.0, -9656.0, -9490.0)),
    ("se2b", "ks078_se3_schule_bossental",
     "KS-078 SE Schule Bossental & East Edge",
     (8230.0, -9470.0), 360.0, (8185.0, 8349.0, -9656.0, -9351.0)),
    ("ne1_lidl", "ks078_ne1_lidl_berghof_loop",
     "KS-078 NE Ihringshaeuser Tram Loop & Apartments",
     (8035.0, -9690.0), 300.0, (7935.2, 8115.0, -9730.0, -9656.0)),
    ("ne1_south", "ks078_ne1s_lidl_berghof_south",
     "KS-078 NE Lidl & Hotel Berghof",
     (8030.0, -9795.0), 300.0, (7935.2, 8115.0, -9850.0, -9730.0)),
    ("ne1_mid", "ks078_ne2_bromeisstrasse_towers",
     "KS-078 NE Bromeisstrasse 29m High-Rise Towers & Slabs",
     (8165.0, -9760.0), 360.0, (8115.0, 8211.3, -9850.0, -9656.0)),
    ("ne1_east", "ks078_ne3_fasanenhof_east_edge",
     "KS-078 NE Fasanenhof East Edge North",
     (8280.0, -9700.0), 300.0, (8211.3, 8349.0, -9740.0, -9656.0)),
    ("ne1_es", "ks078_ne3s_fasanenhof_east_south",
     "KS-078 NE Fasanenhof East Edge South",
     (8280.0, -9795.0), 300.0, (8211.3, 8349.0, -9850.0, -9740.0)),
    ("ne2_w", "ks078_ne4_ihringshausen_gewerbe_west",
     "KS-078 NE Ihringshaeuser Str. South Commercial West",
     (8020.0, -9960.0), 380.0, (7935.2, 8100.0, -10049.0, -9850.0)),
    ("ne2_mid", "ks078_ne5_ihringshausen_gewerbe_mid",
     "KS-078 NE Ihringshaeuser Str. South Commercial Mid",
     (8230.0, -9905.0), 360.0, (8100.0, 8349.0, -9955.0, -9850.0)),
    ("ne2_e", "ks078_ne6_ihringshausen_gewerbe_east",
     "KS-078 NE Ihringshaeuser Str. South Commercial East",
     (8230.0, -10002.0), 360.0, (8100.0, 8349.0, -10049.0, -9955.0)),
]


def assign_block(cx, cz):
    if cz <= -9656.0:
        if cx < 7614.5:
            return "n1"
        if cx < 7767.8:
            if cz > -9744.5:
                return "n2a"
            return "n2s" if cz > -9850.0 else "n2b"
        if cx < 7935.2:
            if cz <= -9850.0:
                return "n3b"
            return "n3a" if cz > -9770.0 else "n3s"
        if cz > -9850.0:
            if cx < 8115.0:
                return "ne1_lidl" if cz > -9730.0 else "ne1_south"
            if cx < 8211.3:
                return "ne1_mid"
            return "ne1_east" if cz > -9740.0 else "ne1_es"
        else:
            if cx < 8100.0:
                return "ne2_w"
            if cz > -9955.0:
                return "ne2_mid"
            return "ne2_e"
    else:
        if cx < 7614.5:
            return "sw1a" if cz > -9500.0 else "sw1b"
        if cx < 7767.8:
            if cz > -9500.0:
                return "sw2a"
            if cz > -9605.0:
                return "sw2b"
            return "sw2c"
        if cx < 7935.2:
            if cz > -9500.0:
                return "sw3a"
            return "sw3b" if cx >= 7875.0 else "sw3w"
        if cx < 8060.0:
            return "se1" if cz > -9500.0 else "se1s"
        if cx < 8185.0:
            return "se2a" if cz > -9490.0 else "se2s"
        return "se2b"


def load_and_dedupe_buildings(gt):
    """Load >=20 m2 buildings, remove a handful of exact duplicate polygons."""
    raw = [b for b in gt["buildings"] if float(b.get("area_m2") or 0.0) >= 20.0]
    kept = []
    for b in sorted(raw, key=lambda x: -(float(x.get("area_m2") or 0))):
        skip = False
        for k in kept:
            if (math.hypot(b["cx"] - k["cx"], b["cz"] - k["cz"]) < 8.0
                    and float(b.get("area_m2") or 0) < 0.85 * float(k.get("area_m2") or 0)
                    and point_in_poly(b["cx"], b["cz"], k["polygon_world"])):
                skip = True
                break
        if not skip:
            kept.append(b)
    return kept, len(raw) - len(kept)


# ---------------------------------------------------------------------------
# Block-scoped streetscape details (disjoint per block box)
# ---------------------------------------------------------------------------
def _in_box(px, pz, box, margin=3.0):
    return box[0] - margin <= px <= box[1] + margin and box[2] - margin <= pz <= box[3] + margin


def _clip_run(pts, box):
    """Keep polyline points inside block box (with 2 m margin)."""
    out = [p for p in pts if _in_box(p[0], p[1], box, margin=2.0)]
    return out if len(out) >= 2 else []


def _arnim_plat_center(scene, fsb_j, z, side):
    rails = {r["rail_idx"]: r["pts"] for r in fsb_j.get("tram_rails", [])}
    a = rail_x_at(rails.get(914, []), z)
    b = rail_x_at(rails.get(960, []), z)
    if a is None or b is None:
        return None
    iv = _median_interval_at(scene.fsb, 0.5 * (a + b), z)
    if iv is None:
        return None
    x0, x1 = iv
    rmin, rmax = min(a, b), max(a, b)
    if side == "west":
        avail = rmin - 0.13 - (x0 + 0.11)
        w = min(2.18, avail)
        return (x0 + 0.11 + w * 0.5, w) if w >= 1.50 else None
    else:
        avail = (x1 - 0.11) - (rmax + 0.13)
        w = min(2.18, avail)
        return (x1 - 0.11 - w * 0.5, w) if w >= 1.50 else None


def _auto_catenary_masts(scene, fsb_j, box, step_m=26.0, rail_ids=(914, 915, 960)):
    """Find asphalt-free, building-free mast positions along the FSB rail centerlines inside box."""
    rails = {r["rail_idx"]: r["pts"] for r in fsb_j.get("tram_rails", [])}
    fsb = scene.fsb
    blds = [(float(b.get("cx", 0.0)), float(b.get("cz", 0.0)), math.sqrt(max(float(b.get("area_m2") or 20.0), 9.0) / math.pi))
            for b in GLOBAL_BLDS]

    def clear_bld(x, z, pad=1.3):
        return all(math.hypot(x - cx, z - cz) >= r + pad for cx, cz, r in blds)

    out = []
    for rid in rail_ids:
        pts = rails.get(rid)
        if not pts:
            continue
        acc = 0.0
        nxt = 7.0
        for i in range(len(pts) - 1):
            a = pts[i]
            b = pts[i + 1]
            dx, dz = b[0] - a[0], b[2] - a[2]
            L = math.hypot(dx, dz)
            if L < 0.2:
                continue
            if acc >= nxt:
                ux, uz = dx / L, dz / L
                found = None
                for off in (4.2, 5.2, 6.5, 8.0):
                    for side in (1, -1):
                        px = a[0] - uz * side * off
                        pz = a[2] + ux * side * off
                        if not _in_box(px, pz, box, margin=-1.5):
                            continue
                        if is_asphalt(fsb, px, pz):
                            continue
                        if any(is_asphalt(fsb, px + ox, pz + oz) for ox in (-0.45, 0, 0.45) for oz in (-0.45, 0, 0.45)):
                            continue
                        if not clear_bld(px, pz, 1.4):
                            continue
                        if any(math.hypot(px - mx, pz - mz) < 9.0 for mx, mz, _ in out):
                            continue
                        # yaw points bracket arm toward the rail
                        yaw_deg = math.degrees(math.atan2(uz * side * -1.0, -ux * side)) if False else math.degrees(math.atan2(uz, ux))
                        found = (px, pz, yaw_deg)
                        break
                    if found:
                        break
                if found:
                    out.append(found)
                    nxt = acc + step_m
            acc += L
    return out


def block_tram_corridor_west(scene, fsb_j, box, footprints):
    """Tramhaltestelle Arnimstrasse corridor: full twin curved raised paver platforms (z -9578..-9535,
    2.0-2.18 m wide, granite curb borders, yellow tactile strips, anchored dark tubular railings),
    KVG glass shelters with aligned green (H) fascia, crisp departure totems, NVV pylons,
    catenary masts + thicker wires + droppers, embedded rails, zebra crossings, lane markings,
    grounded traffic signals and StVO signs."""
    add_tram_rails(scene, fsb_j.get("tram_rails", []), box=box)
    add_tram_turnouts(scene, fsb_j, box=box)
    add_arnim_platforms(scene, fsb_j, z0=-9578.0, z1=-9535.0, side="west")
    add_arnim_platforms(scene, fsb_j, z0=-9578.0, z1=-9535.0, side="east")
    # KVG glass shelters centered on median platforms with accurate yaw (~58 deg along track)
    west_c = _arnim_plat_center(scene, fsb_j, -9564.0, "west") or (7925.8, 2.0)
    east_c = _arnim_plat_center(scene, fsb_j, -9548.0, "east") or (7924.6, 2.0)
    # Cycle 5: bespoke KVG glass platform shelters (1 bay west platform, 2 bays east platform)
    # yaw 58 deg so the open front faces the nearest track and the glazed back faces the roadway.
    for pos, yaw, bays_n, nm in (
        ((west_c[0], -9564.0), 58.0, 1, "H ARNIMSTRASSE"),
        ((east_c[0], -9548.0), 58.0, 2, "H ARNIMSTRASSE"),
    ):
        if _in_box(pos[0], pos[1], box) and is_clear_of_asphalt(scene, pos[0], pos[1], pad=0.55):
            # Cycle 8: shift shelter along the platform axis until all roof/posts corners are
            # strictly clear of GM_ASPHALT (audit hits_at r_cells=1); skip if none fits
            rad_sh = math.radians(yaw)
            ax_s, az_s = math.cos(rad_sh), -math.sin(rad_sh)
            hx_r = bays_n * 2.65 * 0.5 + 0.26
            chosen = None
            for shift_s in (0.0, -0.6, -1.1, -1.6, 0.6, 1.1, -2.0, -2.5, -3.0):
                px_s = pos[0] + ax_s * shift_s
                pz_s = pos[1] + az_s * shift_s
                ok_s = True
                for lx_c in (-hx_r, -hx_r * 0.5, 0.0, hx_r * 0.5, hx_r):
                    for ly_c in (-1.12, 0.0, 1.12):
                        qx = px_s + lx_c * ax_s + ly_c * (-az_s)
                        qz = pz_s + lx_c * az_s + ly_c * (ax_s)
                        if _asph_strict(scene, qx, qz):
                            ok_s = False
                            break
                    if not ok_s:
                        break
                if ok_s:
                    chosen = (px_s, pz_s)
                    break
            if chosen is not None:
                gy_sh = sample_ground_y(scene.fsb, chosen[0], chosen[1]) + 0.20
                try:
                    build_kvg_platform_shelter(scene, chosen, yaw, bays=bays_n, name_text=nm, base_y=gy_sh)
                except Exception as exc:
                    print("[KS-078] arnim shelter warn:", exc)
            else:
                print("  [KS-078] arnim shelter skipped (overhangs asphalt)")
    # Crisp KVG departure totems beside both platforms (grounded, clear of asphalt)
    for tot_pos, tot_yaw, tkey_nm, l1, l2 in (
        ((7943.5, -9505.6), 59.0, "arnim_n", "TRAM 1 - TRAM 7 - BUS 4", "MO-FR 05:00 - 23:30"),
        ((7914.5, -9536.8), 59.0, "arnim_s", "TRAM 1 - TRAM 7 - BUS 4N", "MO-FR 05:00 - 23:30"),
        ((7936.5, -9583.2), 59.0, "arnim_w", "TRAM 1 - TRAM 7 - BUS 4", "SA 06:00 - 22:30"),
    ):
        if _in_box(tot_pos[0], tot_pos[1], box):
            add_kvg_departure_totem(scene, tot_pos, tot_yaw, tkey_nm, "ARNIMSTRASSE", line1=l1, line2=l2)
    # Grounded NVV stop pylons (kept alongside totems)
    for sx, syaw in (((7938.5, -9559.2), 58.0),):
        if not _in_box(sx[0], sx[1], box):
            continue
        if is_clear_of_asphalt(scene, sx[0], sx[1], pad=0.65):
            try:
                by = min(scene.fsb.surface_y(sx[0] + ox, sx[1] + oz, mode="max_ground")
                         for ox, oz in ((0, 0), (0.55, 0), (-0.55, 0), (0, 0.55), (0, -0.55))) - 0.04
                furniture_de.add_nvv_stop_pylon(scene, sx, yaw=syaw, base_y=by)
                add_world_cyl(scene, sx[0], sx[1], by - 0.55, by + 1.2, 0.07, "GalvSteelDE", segs=8)
            except Exception as exc:
                print("[KS-078] nvv skip:", exc)
    # Catenary masts + thickened contact/span wires + vertical droppers along Arnimstrasse corridor
    masts = [
        (7874.8, -9468.2, 52.0), (7886.2, -9490.0, 52.0), (7904.2, -9514.0, 58.0), (7911.2, -9530.0, 58.0),
        (7924.5, -9549.0, 58.0), (7936.5, -9568.0, 58.0), (7948.0, -9586.0, 58.0),
    ]
    # Also auto-detect extra corridor masts along rail 914/960 inside box
    auto_m = _auto_catenary_masts(scene, fsb_j, box, step_m=27.0, rail_ids=(914, 960))
    masts = masts + auto_m
    rails = {r["rail_idx"]: r["pts"] for r in fsb_j.get("tram_rails", [])}
    wire_a = []
    wire_b = []
    zz = -9350.0
    while zz >= -9600.0:
        xa = rail_x_at(rails.get(914, []), zz)
        xb = rail_x_at(rails.get(960, []), zz)
        if xa is not None and xb is not None:
            wire_a.append((0.5 * (xa + xb), zz))
            wire_b.append((0.5 * (xa + xb) + 1.1, zz))
        zz -= 18.0
    wires = [wire_a, wire_b] if len(wire_a) >= 2 else []
    add_catenary_corridor(scene, [m for m in masts if _in_box(m[0], m[1], box)], wires)
    # RM_ZebraCrossingDE exempt zebra crossings at Arnimstrasse junction (tested clear spots)
    if _in_box(7920.1, -9518.6, box):
        add_zebra_crossing(scene, (7920.1, -9518.6), 120.0, road_width=7.5, band_w=3.0)
    if _in_box(7907.7, -9538.6, box):
        add_zebra_crossing(scene, (7907.7, -9538.6), 120.0, road_width=7.5, band_w=3.0)
    if _in_box(7897.2, -9530.4, box):
        add_zebra_crossing(scene, (7897.2, -9530.4), 120.0, road_width=7.5, band_w=3.0)
    # RM_* lane dashes & stop lines along primary tramway/carriageway approach roads
    for cxz, axis_deg, ln, stop_at in (
        ((7882.6, -9462.7), 124.0, 26.0, None),
        ((7916.5, -9521.0), 121.0, 10.0, -4.2),
        ((7926.0, -9558.0), 58.0, 18.0, None),
        ((7935.5, -9584.0), 58.0, 18.0, None),
    ):
        if _in_box(cxz[0], cxz[1], box):
            add_lane_markings(scene, cxz, axis_deg, length=ln, spacing=4.6, dash_len=2.2, width=0.14,
                              mat="RM_LaneWhiteDE", stop_line_at=stop_at, stop_width=3.2)
    # Yellow curb-side no-stopping zigzag/line along tram median edge
    for cxz, axis_deg in (((7898.0, -9504.0), 124.0), ((7908.0, -9523.0), 124.0)):
        if _in_box(cxz[0], cxz[1], box):
            add_lane_markings(scene, cxz, axis_deg + 90.0, length=14.0, spacing=3.5, dash_len=2.8, width=0.13,
                              mat="RM_LaneYellowDE")
    # Traffic signals at the Arnimstrasse crossroads (OSM positions) + extra clear spot signals
    for sx, sz, syaw in ((7909.1, -9541.1, 155.0), (7924.3, -9516.3, 330.0), (7894.0, -9532.1, 60.0),
                         (7908.1, -9509.1, 240.0), (7920.5, -9531.8, 120.0), (7910.5, -9518.5, 300.0)):
        if _in_box(sx, sz, box):
            add_traffic_signal(scene, sx, sz, syaw)
    # StVO signs
    for sx, sz, syaw, code in ((7908.0, -9514.0, 33.0, "Z205"), (7920.0, -9510.0, 215.0, "Z205"),
                               (7884.0, -9520.0, 200.0, "Z283"), (7900.0, -9540.0, 30.0, "Z274-30"),
                               (7928.0, -9558.0, 240.0, "Z274-30")):
        if _in_box(sx, sz, box):
            add_stvo_sign_safe(scene, (sx, sz), syaw, code=code, height=2.2)


def block_arnim_west_props(scene, box, footprints):
    """SW/W households corridor: lamps, hedges, benches, planters, bollards, signs, street trees."""
    for pts in (
        [(7454.0, -9470.0), (7470.0, -9500.0), (7485.0, -9530.0), (7500.0, -9560.0)],
        [(7580.0, -9460.0), (7600.0, -9495.0), (7618.0, -9530.0)],
        [(7690.0, -9480.0), (7668.0, -9515.0), (7648.0, -9550.0), (7630.0, -9585.0)],
        [(7760.0, -9450.0), (7780.0, -9485.0)],
    ):
        cp = _clip_run(pts, box)
        if len(cp) >= 2:
            try:
                add_lamp_row_custom(scene, cp, spacing=26.0, height=8.2)
            except Exception as exc:
                print("[KS-078] lamp skip:", exc)
    hedge_runs = [
        ([(7500.0, -9585.0), (7530.0, -9576.0), (7558.0, -9568.0)], 105),
        ([(7535.0, -9450.0), (7565.0, -9442.0), (7590.0, -9432.0)], 106),
        ([(7640.0, -9615.0), (7668.0, -9607.0), (7695.0, -9598.0)], 107),
        ([(7680.0, -9460.0), (7705.0, -9452.0), (7730.0, -9442.0)], 108),
        ([(7755.0, -9575.0), (7782.0, -9566.0), (7808.0, -9557.0)], 109),
    ]
    for hr, sd in hedge_runs:
        cp = _clip_run(hr, box)
        if len(cp) >= 2:
            add_hedge_safe(scene, cp, height=1.05, width=0.85, seed=sd, footprints=footprints)
    for pos, yaw in (((7552.0, -9485.0), 18.0), ((7688.0, -9480.0), 18.0), ((7590.0, -9520.0), 60.0)):
        if not _in_box(pos[0], pos[1], box):
            continue
        sp = safe_spot(scene, pos[0], pos[1], footprints, pad=1.0, bld_margin=1.2, max_r=4.0)
        if sp:
            try:
                add_compact_bench(scene, sp[0], sp[1], math.radians(yaw))
            except Exception as exc:
                print("[KS-078] bench skip:", exc)
    for fn_pos in (("planter", (7648.0, -9442.0), 15.0), ("planter", (7770.0, -9462.0), 40.0),
                   ("bollard", (7626.0, -9480.0), 0.0), ("bollard", (7631.0, -9485.0), 0.0)):
        if not _in_box(fn_pos[1][0], fn_pos[1][1], box):
            continue
        sp = safe_spot(scene, fn_pos[1][0], fn_pos[1][1], footprints, pad=0.9, bld_margin=1.0, max_r=4.0)
        if not sp:
            continue
        try:
            if fn_pos[0] == "planter":
                add_compact_planter(scene, sp[0], sp[1], math.radians(fn_pos[2]))
            else:
                add_compact_bollard(scene, sp[0], sp[1])
        except Exception as exc:
            print("[KS-078] prop skip:", exc)
    for sx, sz, syaw, code in ((7650.0, -9412.0, 18.0, "Z205"), (7708.0, -9460.0, 198.0, "Z274-30"),
                               (7818.0, -9428.0, 18.0, "Z205"), (7884.0, -9412.0, 198.0, "Z205")):
        if _in_box(sx, sz, box):
            add_stvo_sign_safe(scene, (sx, sz), syaw, code=code, height=2.2)


def block_nw_gardens_props(scene, box, footprints):
    """NW garden blocks: lamps, hedges, benches, planters, signs, abundant street/garden trees."""
    for pts in (
        [(7520.0, -9790.0), (7545.0, -9818.0), (7570.0, -9848.0)],
        [(7640.0, -9870.0), (7665.0, -9905.0), (7690.0, -9940.0)],
        [(7715.0, -9760.0), (7698.0, -9800.0), (7680.0, -9840.0)],
        [(7790.0, -9880.0), (7815.0, -9915.0), (7840.0, -9950.0)],
        [(7778.0, -9700.0), (7800.0, -9740.0), (7822.0, -9780.0)],
    ):
        cp = _clip_run(pts, box)
        if len(cp) >= 2:
            try:
                add_lamp_row_custom(scene, cp, spacing=28.0, height=8.2)
            except Exception as exc:
                print("[KS-078] lamp skip:", exc)
    hedge_runs = [
        ([(7645.0, -9785.0), (7675.0, -9776.0), (7704.0, -9767.0)], 205),
        ([(7700.0, -9890.0), (7730.0, -9880.0), (7758.0, -9870.0)], 206),
        ([(7780.0, -9815.0), (7810.0, -9806.0), (7840.0, -9797.0)], 207),
        ([(7825.0, -9930.0), (7855.0, -9920.0), (7882.0, -9910.0)], 208),
        ([(7545.0, -9780.0), (7572.0, -9771.0), (7598.0, -9762.0)], 209),
        ([(7800.0, -9745.0), (7830.0, -9736.0), (7858.0, -9728.0)], 210),
    ]
    for hr, sd in hedge_runs:
        cp = _clip_run(hr, box)
        if len(cp) >= 2:
            add_hedge_safe(scene, cp, height=1.15, width=0.85, seed=sd, footprints=footprints)
    for pos, yaw in (((7552.0, -9735.0), 18.0), ((7688.0, -9780.0), 18.0), ((7590.0, -9810.0), 60.0),
                     ((7812.0, -9762.0), 18.0)):
        if not _in_box(pos[0], pos[1], box):
            continue
        sp = safe_spot(scene, pos[0], pos[1], footprints, pad=1.0, bld_margin=1.2, max_r=4.0)
        if sp:
            try:
                add_compact_bench(scene, sp[0], sp[1], math.radians(yaw))
            except Exception as exc:
                print("[KS-078] bench skip:", exc)
    for pos, yaw in (((7648.0, -9742.0), 15.0), ((7790.0, -9795.0), 40.0), ((7560.0, -9805.0), 60.0)):
        if not _in_box(pos[0], pos[1], box):
            continue
        sp = safe_spot(scene, pos[0], pos[1], footprints, pad=0.9, bld_margin=1.0, max_r=4.0)
        if sp:
            try:
                add_compact_planter(scene, sp[0], sp[1], math.radians(yaw))
            except Exception as exc:
                print("[KS-078] prop skip:", exc)
    for sx, sz, syaw, code in ((7650.0, -9722.0, 18.0, "Z205"), (7708.0, -9760.0, 198.0, "Z274-30"),
                               (7820.0, -9835.0, 18.0, "Z205"), (7880.0, -9850.0, 198.0, "Z205"),
                               (7810.0, -9715.0, 18.0, "Z205")):
        if _in_box(sx, sz, box):
            add_stvo_sign_safe(scene, (sx, sz), syaw, code=code, height=2.2)
    for pos, yaw in (((7640.0, -9762.0), 0.0), ((7645.0, -9766.0), 0.0)):
        if _in_box(pos[0], pos[1], box):
            sp = safe_spot(scene, pos[0], pos[1], footprints, pad=0.8, bld_margin=1.0, max_r=4.0)
            if sp:
                try:
                    add_compact_bollard(scene, sp[0], sp[1])
                except Exception:
                    pass


def _fit_loop_platforms(scene):
    """Return fitted deck info for the two Ihringshaeuser Str. loop platforms (OSM polygons)."""
    ISLAND = [(8042.66, -9665.90), (8012.04, -9669.99), (8012.40, -9672.33), (8042.92, -9668.14),
              (8047.88, -9671.74 + 4.05), (8047.71, -9666.29), (8047.61, -9665.51)]
    # NOTE: keep exact OSM ring (the 5th vertex below is the true OSM value -9667.74)
    ISLAND = [(8042.66, -9665.90), (8012.04, -9669.99), (8012.40, -9672.33), (8042.92, -9668.14),
              (8047.88, -9667.74), (8047.71, -9666.29), (8047.61, -9665.51)]
    SIDE = [(8048.50, -9672.56), (8045.12, -9673.65), (8026.59, -9679.60), (8015.36, -9683.21),
            (8013.78, -9683.41), (8012.84, -9676.96), (8012.72, -9675.02), (8043.09, -9670.96),
            (8048.25, -9670.53), (8048.38, -9671.59)]
    # island: tactile strips on both track-facing long edges, railing on north curb
    isl = emit_poly_platform(scene, ISLAND, edge_dirs=[(0.13, 1.0), (-0.13, -1.0)], name="island",
                             deck_h=0.22, skirt=0.55, tactile_sides=(0, 2), railing_sides=(0,))
    # side platform: tactile along track-facing north edge (lane 0), railing on south/outer lane (lane 2)
    side = emit_poly_platform(scene, SIDE, edge_dirs=[(0.10, 1.0)], name="side",
                              deck_h=0.22, skirt=0.55, tactile_sides=(0,), railing_sides=(2,))
    return isl, side


def block_se_loop_props(scene, fsb_j, box, footprints):
    """Ihringshaeuser Str. tram loop around (8022,-9674): Cycle 5 rebuild from real OSM platform
    polygons (island way/157070313 + curved side platform way/157070311), grooved steel flangeway
    track with turnouts, 3 bespoke KVG glass platform shelters, departure totems, NVV pylon,
    loop catenary masts + track-following contact wires, a static articulated KVG tram standing
    at the island platform, plus RM_* zebra crossings, lane dashes, stop lines, signals, signs."""
    add_tram_rails(scene, fsb_j.get("tram_rails", []), box=box)
    add_tram_turnouts(scene, fsb_j, box=box)
    isl = side = None
    if _in_box(8028.0, -9670.0, box):
        try:
            isl, side = _fit_loop_platforms(scene)
        except Exception as exc:
            print("[KS-078] loop platform rebuild warn:", exc)
    # ---- KVG platform shelters on the fitted decks (tactile/running edges left clear) ----
    if isl is not None and _in_box(8030.0, -9668.0, box):
        c = isl["center"]
        # island centreline runs ~x 8014..8044; pick two shelter anchors clear of edges
        def center_at(xq):
            for (x0, z0, y0), (x1, z1, y1) in zip(c[:-1], c[1:]):
                if min(x0, x1) <= xq <= max(x0, x1) and abs(x1 - x0) > 1e-6:
                    t = (xq - x0) / (x1 - x0)
                    return (xq, z0 + (z1 - z0) * t, y0 + (y1 - y0) * t)
            return None
        # axis yaw from centreline
        ax_dx = c[-1][0] - c[0][0]; ax_dz = c[-1][1] - c[0][1]
        yaw_isl = math.degrees(math.atan2(-ax_dz, ax_dx))  # world angle -> blender yaw
        # place single-bay shelter at west end + 2-bay at east third, shifted toward north (track 700) edge
        for xq, bays, nm in ((8021.5, 1, "H IHRINGSHAEUSER STR."), (8038.0, 2, "H IHRINGSHAEUSER STR.")):
            pt = center_at(xq)
            if pt is None:
                continue
            # back wall on the south edge (towards side platform/rail 956), open front facing track 700 (north)
            # own footprint is fitted inside the deck polygon (not raw FSB asphalt tests)
            sx_, sz_ = pt[0], pt[1] + 0.02
            by = pt[2] - 0.02
            try:
                build_kvg_platform_shelter(scene, (sx_, sz_), yaw_isl, bays=bays, name_text=nm, base_y=by)
            except Exception as exc:
                print("[KS-078] island shelter warn:", exc)
    if side is not None and _in_box(8030.0, -9680.0, box):
        c2 = side["center"]
        ax_dx = c2[-1][0] - c2[0][0]; ax_dz = c2[-1][1] - c2[0][1]
        yaw_side = math.degrees(math.atan2(-ax_dz, ax_dx))
        # side platform is ~7 m wide at west end tapering to 2 m east: place 2-bay shelter at x~8022, z~-9678.5
        try:
            # find centreline point nearest x=8024
            pt = min(c2, key=lambda q: abs(q[0] - 8024.0))
            build_kvg_platform_shelter(scene, (pt[0], pt[1] + 0.2), yaw_side, bays=2,
                                       name_text="H IHRINGSHAEUSER STR.", base_y=pt[2] - 0.02)
        except Exception as exc:
            print("[KS-078] side shelter warn:", exc)
    # ---- KVG departure totems + NVV pylons ----
    for tot_pos, tot_yaw, tkey_nm, l1, l2 in (
        ((8044.6, -9669.9), -8.0, "loop_e", "TRAM 1 - TRAM 5 - TRAM 7", "MO-FR 05:00 - 23:30"),
        ((8014.6, -9674.2), -8.0, "loop_w", "TRAM 1 - TRAM 7", "SA 06:00 - 22:30"),
        ((8033.5, -9678.0), -8.0, "loop_s", "TRAM 1 - TRAM 5 - TRAM 7", "MO-FR 05:00 - 23:30"),
    ):
        if _in_box(tot_pos[0], tot_pos[1], box):
            add_kvg_departure_totem(scene, tot_pos, tot_yaw, tkey_nm, "IHRINGSHAEUSER STR.", line1=l1, line2=l2)
    for sx, syaw in (((8037.5, -9680.4), 6.0), ((8018.5, -9678.0), 186.0)):
        if not _in_box(sx[0], sx[1], box):
            continue
        if is_clear_of_asphalt(scene, sx[0], sx[1], pad=0.55):
            try:
                by = min(scene.fsb.surface_y(sx[0] + ox, sx[1] + oz, mode="max_ground")
                         for ox, oz in ((0, 0), (0.55, 0), (-0.55, 0), (0, 0.55), (0, -0.55))) - 0.04
                furniture_de.add_nvv_stop_pylon(scene, sx, yaw=syaw, base_y=by)
                add_world_cyl(scene, sx[0], sx[1], by - 0.55, by + 1.2, 0.07, "GalvSteelDE", segs=8)
            except Exception as exc:
                print("[KS-078] nvv skip:", exc)
    # ---- Static articulated KVG trams on loop tracks (Cycle 6: 2 trams) ----
    rails = {r["rail_idx"]: r["pts"] for r in fsb_j.get("tram_rails", [])}
    # Tram 1 (Line 1) on track 956 between island south edge & side platform north edge
    if _in_box(8035.0, -9669.5, box):
        try:
            add_static_kvg_tram(scene, x0=8022.6, x1=8047.4, track_pts=rails.get(956),
                                dest_key="tram_dest_loop", dest_text="1 IHRINGSHAEUSER STR.",
                                line_label="1", suffix="_1", open_doors=True)
        except Exception as exc:
            print("[KS-078] static tram warn:", exc)
    # Tram 2 (Line 7) on the north track 700 — outer side at the island platform (full 1.09 m
    # half-width sits clear of the island north kerb, verified in FSB)
    if _in_box(8029.0, -9666.4, box):
        try:
            add_static_kvg_tram(scene, x0=8015.8, x1=8042.2, track_pts=rails.get(700),
                                dest_key="tram_dest_line7", dest_text="7 IHRINGSHAEUSER STR.",
                                line_label="7", suffix="_2", open_doors=True, mirror_doors=True)
            # Cycle 6: dropper arms from tram-2 pantograph pan down onto the +5.60 m contact wire
            r700_ = rails.get(700, [])

            def _z700(xq):
                res_ = []
                for i_ in range(len(r700_) - 1):
                    xa_, xb_ = r700_[i_][0], r700_[i_ + 1][0]
                    if min(xa_, xb_) <= xq <= max(xa_, xb_) and abs(xb_ - xa_) > 1e-6:
                        t_ = (xq - xa_) / (xb_ - xa_)
                        res_.append(r700_[i_][2] + (r700_[i_ + 1][2] - r700_[i_][2]) * t_)
                return res_[0] if res_ else None
            x_pan = 8029.0 + 4.6 + 0.42
            z_pan = _z700(x_pan)
            if z_pan is not None:
                g_y = sample_ground_y(scene.fsb, x_pan, z_pan)
                for dxp in (-0.70, 0.70):
                    px_ = x_pan + dxp
                    pz_ = (_z700(px_) or z_pan)
                    add_wire_segment(scene, px_, g_y + 5.60, pz_, px_, g_y + 5.80, pz_,
                                     "CatenaryWireSteelDE", thick=0.032)
                # carbon pan bar riding on the contact wire
                za_ = _z700(x_pan - 0.72) or z_pan
                zb_ = _z700(x_pan + 0.72) or z_pan
                add_wire_segment(scene, x_pan - 0.72, g_y + 5.625, za_, x_pan + 0.72, g_y + 5.625, zb_,
                                 "CatenaryWireSteelDE", thick=0.050)
        except Exception as exc:
            print("[KS-078] static tram 2 warn:", exc)
    # ---- Loop catenary masts (asphalt-free, off decks) + track-following contact wires ----
    masts = [
        (8066.0, -9690.0, 60.0), (8062.0, -9706.4, 120.0), (8039.8, -9711.8, 155.0),
        (8022.8, -9695.3, 120.0), (7996.0, -9684.9, 30.0), (8005.0, -9660.0, 300.0),
        (8020.0, -9659.0, 300.0), (8040.0, -9660.0, 300.0), (8060.0, -9662.0, 60.0),
        (8072.0, -9670.0, 20.0), (8074.0, -9700.0, 60.0),
    ]
    def _dec(p):
        # check not under decks
        if isl is not None:
            for cx_, cz_, _ in isl["center"]:
                if math.hypot(p[0] - cx_, p[1] - cz_) < 2.6:
                    return False
        if side is not None:
            for cx_, cz_, _ in side["center"]:
                if math.hypot(p[0] - cx_, p[1] - cz_) < 4.4:
                    return False
        return True
    masts_ok = [m for m in masts if _in_box(m[0], m[1], box) and _dec(m)]
    wires = []
    r700, r956, r915 = rails.get(700, []), rails.get(956, []), rails.get(915, [])
    def _z_at(pts, x):
        res = []
        for i in range(len(pts) - 1):
            xa, xb = pts[i][0], pts[i + 1][0]
            if min(xa, xb) <= x <= max(xa, xb) and abs(xb - xa) > 1e-6:
                t = (x - xa) / (xb - xa)
                res.append(pts[i][2] + (pts[i + 1][2] - pts[i][2]) * t)
        return res[0] if res else None
    wa, wb, wc = [], [], []
    for xx in range(8014, 8072, 6):
        z7 = _z_at(r700, xx); z9 = _z_at(r956, xx)
        if z7 is None or z9 is None or abs(z7 - z9) < 0.6:
            continue
        # contact wire above track 700, track 956 and the tram corridor centreline
        wa.append((xx, z7))
        wb.append((xx, z9 - 0.42))
        wc.append((xx, 0.5 * (z7 + z9)))
    for arr in (wa, wb, wc):
        if len(arr) >= 2:
            wires.append(arr)
    # approach tails 1012/1013 from west wye into loop
    r1012, r1013 = rails.get(1012, []), rails.get(1013, [])
    if r1012 and r1013:
        wt = []
        for xx in range(7984, 8015, 6):
            z1 = _z_at(r1012, xx); z2 = _z_at(r1013, xx)
            if z1 is not None and z2 is not None:
                wt.append((xx, 0.5 * (z1 + z2)))
        if len(wt) >= 2:
            wires.append(wt)
    # 915 loop south curve wire
    if r915:
        wl = [(p[0], p[2]) for p in r915 if 7985 <= p[0] <= 8045 and -9718 <= p[2] <= -9675][::5]
        if len(wl) >= 2:
            wires.append(wl)
    add_catenary_corridor(scene, masts_ok, wires)
    # ---- RM_* zebras, lane dashes, stop lines, signals, signs ----
    if _in_box(8000.1, -9680.3, box):
        add_zebra_crossing(scene, (8000.1, -9680.3), 125.0, road_width=8.0, band_w=3.2)
    if _in_box(7989.8, -9685.7, box):
        add_zebra_crossing(scene, (7989.8, -9685.7), 130.0, road_width=7.5, band_w=3.0)
    if _in_box(8017.0, -9722.0, box):
        add_zebra_crossing(scene, (8017.0, -9722.0), 110.0, road_width=8.5, band_w=3.2)
    for cxz, axis_deg, ln, stop_at in (
        ((7992.0, -9676.0), 148.0, 26.0, None),
        ((8012.0, -9702.0), 155.0, 24.0, -5.2),
        ((8018.0, -9732.0), 162.0, 20.0, 4.8),
        ((8048.0, -9728.0), 204.0, 22.0, None),
        ((8005.0, -9652.0), 148.0, 18.0, None),
    ):
        if _in_box(cxz[0], cxz[1], box):
            add_lane_markings(scene, cxz, axis_deg, length=ln, spacing=4.6, dash_len=2.2, width=0.14,
                              mat="RM_LaneWhiteDE", stop_line_at=stop_at, stop_width=3.4)
    for cxz, axis_deg in (((7996.0, -9684.0), 148.0), ((8014.0, -9714.0), 160.0)):
        if _in_box(cxz[0], cxz[1], box):
            add_lane_markings(scene, cxz, axis_deg + 90.0, length=14.0, spacing=3.5, dash_len=2.8, width=0.13,
                              mat="RM_LaneYellowDE")
    for sx, sz, syaw in ((8016.9, -9712.2, 170.0), (8017.4, -9734.1, 330.0), (7991.5, -9688.5, 80.0),
                         (7986.9, -9655.5, 250.0), (8000.5, -9678.5, 150.0), (7998.0, -9682.8, 330.0)):
        if _in_box(sx, sz, box):
            add_traffic_signal(scene, sx, sz, syaw)
    for sx, sz, syaw, code in ((8000.0, -9705.0, 72.0, "Z205"), (8034.0, -9686.0, 252.0, "Z205"),
                               (7975.0, -9640.0, 68.0, "Z274-30"), (8010.0, -9656.0, 250.0, "Z205")):
        if _in_box(sx, sz, box):
            add_stvo_sign_safe(scene, (sx, sz), syaw, code=code, height=2.2)


def block_lidl_berghof_props(scene, box, footprints):
    """Lidl / Berghof / Ihringshaeuser stop corridor: 9 parked cars across compact parking rows
    (Lidl east apron 4 + 2, Berghof north lot 3) with white stall stripes, south corridor catenary
    masts, compact street furniture, lamps, hedges, and Ihringshaeuser stop departure totems."""
    # South corridor catenary masts along Ihringshaeuser Str. (asphalt-free spots, within block)
    south_masts = [
        (8070.0, -9694.0, 60.0), (8085.0, -9730.0, 60.0),
        (8095.0, -9760.0, 60.0), (8112.0, -9798.0, 60.0),
    ]
    add_catenary_corridor(scene, [m for m in south_masts if _in_box(m[0], m[1], box, margin=-1.0)], [])

    # Compact parking rows near Lidl east apron & Berghof north lot (4 + 2 + 3 = 9 parked cars)
    # Each row: (p0 baseline, p1 baseline along long axis, depth to right normal, bays, angle, car colors)
    rows = [
        # Lidl east apron row A: 4 perpendicular bays along z -9807.2..-9797.2, depth 5.2 east
        ((7983.4, -9807.2), (7983.4, -9797.2), 5.2, 4, 90, [(192, 195, 198), (34, 38, 44), (134, 36, 34), (36, 68, 122)]),
        # Lidl east apron row C: 2 perpendicular bays z -9794.8..-9788.4
        ((7983.6, -9794.8), (7983.6, -9788.4), 5.2, 2, 90, [(212, 208, 196), (36, 68, 122)]),
        # Lidl east apron row E1: 3 bays z -9800..-9791, x 7993.6 -> depth WEST 5.2 (baseline east, right normal west)
        ((7993.6, -9800.0), (7993.6, -9791.0), 5.2, 3, 90, [(56, 60, 66), (224, 222, 214), (28, 86, 64)]),
        # Lidl east apron row E2: 2 bays z -9804..-9799, x 7990.4 -> depth WEST
        ((7990.4, -9804.0), (7990.4, -9799.0), 5.2, 2, 90, [(150, 36, 34), (30, 44, 92)]),
        # Lidl east apron row F: 4 bays z -9803..-9789, baseline x 8008.5 -> depth WEST 5.2
        ((8008.5, -9803.0), (8008.5, -9789.0), 5.2, 4, 90, [(194, 196, 198), (72, 74, 78), (190, 186, 170), (34, 60, 110)]),
        # Lidl apron row H (south shopping row): 3 bays z -9780..-9768, baseline x 7990 -> depth WEST
        ((7990.0, -9780.0), (7990.0, -9768.0), 5.2, 3, 90, [(38, 70, 120), (188, 190, 192), (128, 34, 32)]),
        # Berghof north lot row A: 3 perpendicular bays along E-W baseline z=-9802.2 (x 8095 -> 8087.4, right normal north)
        ((8095.0, -9802.2), (8087.4, -9802.2), 4.8, 3, 90, [(134, 36, 34), (192, 195, 198), (34, 38, 44)]),
        # Berghof north lot row E: 2 bays west of row A (x 8084.5 -> 8079.2)
        ((8084.5, -9802.2), (8079.2, -9802.2), 4.8, 2, 90, [(214, 210, 196), (30, 82, 60)]),
    ]
    for (p0, p1, depth, nbays, ang, cols) in rows:
        if not _in_box(p0[0], p0[1], box, margin=1.0) or not _in_box(p1[0], p1[1], box, margin=1.0):
            continue
        try:
            corners = scene.add_parking_bay([p0, p1], bays=nbays, angle_deg=ang, surface="cobble_cool_de",
                                            with_cars=False, depth=depth, car_colors=cols)
            # Compute bay axes & place compact cars flush on bay surface (+0.020)
            c_arr = [tuple(map(float, c[:2])) for c in corners]
            e_len = [(math.hypot(c_arr[(i + 1) % 4][0] - c_arr[i][0], c_arr[(i + 1) % 4][1] - c_arr[i][1]), i) for i in range(4)]
            e_len.sort(reverse=True)
            li = e_len[0][1]
            a0, a1 = c_arr[li], c_arr[(li + 1) % 4]
            b0 = c_arr[(li + 3) % 4]
            L_u = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
            L_v = math.hypot(b0[0] - a0[0], b0[1] - a0[1])
            ux, uz = (a1[0] - a0[0]) / L_u, (a1[1] - a0[1]) / L_u
            vx, vz = (b0[0] - a0[0]) / L_v, (b0[1] - a0[1]) / L_v
            styles = ("sedan", "wagon", "van", "hatch", "wagon", "sedan")
            bay_len = L_u / nbays
            for bi_c in range(nbays):
                u_mid = (bi_c + 0.5) * bay_len
                v_mid = 0.5 * L_v
                wx = a0[0] + ux * u_mid + vx * v_mid
                wz = a0[1] + uz * u_mid + vz * v_mid
                gy = sample_ground_y(scene.fsb, wx, wz)
                wy = gy + 0.020
                # Car nose along +v (depth direction)
                yaw_world = math.atan2(vz, vx)
                yaw_blender_deg = math.degrees(math.atan2(-math.sin(yaw_world), math.cos(yaw_world)))
                col = cols[bi_c % len(cols)]
                # shorter bays (4.8 m Berghof rows) skip the 4.86 m van so bumpers stay inside the bay
                _st_var = styles[bi_c % len(styles)]
                if depth < 5.0 and _st_var == "van":
                    _st_var = "wagon"
                add_compact_car(scene, (wx, wz), yaw_blender_deg, style=_st_var,
                                color=col, base_y_override=wy)
        except Exception as exc:
            print("[KS-078] parking bay skip:", exc)

    # Compact benches, planters, bollards, post box
    for pos, yaw in (((7950.0, -9768.0), 12.0), ((8100.0, -9762.0), 102.0)):
        if not _in_box(pos[0], pos[1], box, margin=1.0):
            continue
        sp = safe_spot(scene, pos[0], pos[1], footprints, pad=1.0, bld_margin=1.2, max_r=4.0)
        if sp:
            try:
                add_compact_bench(scene, sp[0], sp[1], math.radians(yaw))
            except Exception as exc:
                print("[KS-078] bench skip:", exc)
    items = [
        ("planter", (7980.0, -9770.0), 12.0), ("planter", (8070.0, -9780.0), 30.0),
        ("post", (7904.0, -9788.0), 12.0), ("bollard", (7941.0, -9775.0), 12.0),
        ("bollard", (7947.0, -9773.0), 12.0), ("planter", (8044.0, -9684.0), 20.0),
        ("bollard", (8010.0, -9676.0), 0.0), ("bollard", (8014.0, -9675.0), 0.0),
        ("bollard", (7985.0, -9769.5), 12.0), ("bollard", (7986.5, -9771.5), 12.0),
        ("planter", (8087.0, -9799.5), 15.0), ("bollard", (7976.5, -9808.0), 0.0),
    ]
    for kind, pos, yaw in items:
        if not _in_box(pos[0], pos[1], box, margin=1.5):
            continue
        sp = safe_spot(scene, pos[0], pos[1], footprints, pad=0.9, bld_margin=1.0, max_r=4.0)
        if not sp:
            continue
        try:
            if kind == "planter":
                add_compact_planter(scene, sp[0], sp[1], math.radians(yaw))
            elif kind == "post":
                add_compact_postbox(scene, sp[0], sp[1], math.radians(yaw))
            else:
                add_compact_bollard(scene, sp[0], sp[1])
        except Exception as exc:
            print("[KS-078] prop skip:", exc)
    for sx, sz, syaw, code in ((8090.0, -9855.0, 14.0, "Z205"), (8112.0, -9842.0, 194.0, "Z205"),
                               (7935.0, -9772.0, 12.0, "Z274-30"), (8080.0, -9722.0, 195.0, "Z274-30")):
        if _in_box(sx, sz, box):
            add_stvo_sign_safe(scene, (sx, sz), syaw, code=code, height=2.2)
    for pts in (
        [(7985.0, -9740.0), (8012.0, -9785.0), (8040.0, -9830.0), (8068.0, -9872.0)],
        [(8090.0, -9780.0), (8062.0, -9740.0)],
    ):
        cp = _clip_run(pts, box)
        if len(cp) >= 2:
            try:
                add_lamp_row_custom(scene, cp, spacing=26.0, height=8.2)
            except Exception as exc:
                print("[KS-078] lamp skip:", exc)
    for hr, sd in (
        ([(7992.0, -9700.0), (8020.0, -9706.0), (8050.0, -9710.0)], 305),
        ([(8098.0, -9732.0), (8125.0, -9736.0), (8152.0, -9738.0)], 306),
    ):
        cp = _clip_run(hr, box)
        if len(cp) >= 2:
            add_hedge_safe(scene, cp, height=1.05, width=0.85, seed=sd, footprints=footprints)


def block_ne_towers_props(scene, box, footprints, tight=False):
    """Bromeisstrasse towers & slab apartments: hedges, lamps, benches, planters, signs."""
    for pts in (
        [(8130.0, -9728.0), (8160.0, -9732.0), (8190.0, -9736.0)],
        [(8220.0, -9742.0), (8250.0, -9744.0), (8280.0, -9744.0)],
    ):
        cp = _clip_run(pts, box)
        if len(cp) >= 2:
            try:
                add_lamp_row_custom(scene, cp, spacing=26.0, height=8.2)
            except Exception as exc:
                print("[KS-078] lamp skip:", exc)
    _hedge_rows = (
        ([(8124.0, -9746.0), (8152.0, -9750.0), (8180.0, -9754.0)], 325),
        ([(8228.0, -9730.0), (8256.0, -9732.0), (8284.0, -9734.0)], 326),
    )
    for hi_, (hr, sd) in enumerate(_hedge_rows):
        if tight and hi_ == 1:
            continue  # densest tower block: keep one lush hedge row, save ~2.2k verts
        cp = _clip_run(hr, box)
        if len(cp) >= 2:
            add_hedge_safe(scene, cp, height=1.05, width=0.85, seed=sd, footprints=footprints)
    for pos, yaw in (((8150.0, -9738.0), 10.0), ((8250.0, -9740.0), 10.0)):
        if not _in_box(pos[0], pos[1], box):
            continue
        sp = safe_spot(scene, pos[0], pos[1], footprints, pad=0.9, bld_margin=1.0, max_r=4.0)
        if sp:
            try:
                add_compact_planter(scene, sp[0], sp[1], math.radians(yaw))
            except Exception:
                pass


def block_school_kita_props(scene, box, footprints, school_area=False):
    """SE Kita Fasanenhof / Schule Bossental area: lamps, benches, planters, bollards, signs, hedges
    + Schule Bossental NVV/KVG bus stop (glass shelter, totem, pylons, signs, bay marking)."""
    try:
        add_bus_stop_bossental(scene, box, footprints)
    except Exception as exc:
        print("[KS-078] bossental bus stop warn:", exc)
    for pts in (
        [(8128.0, -9420.0), (8158.0, -9412.0), (8188.0, -9406.0)],
        [(8072.0, -9485.0), (8048.0, -9528.0), (8032.0, -9570.0)],
        [(8208.0, -9520.0), (8214.0, -9560.0), (8212.0, -9600.0)],
        [(7968.0, -9382.0), (7992.0, -9418.0), (8018.0, -9452.0)],
    ):
        cp = _clip_run(pts, box)
        if len(cp) >= 2:
            try:
                add_lamp_row_custom(scene, cp, spacing=26.0, height=8.2)
            except Exception as exc:
                print("[KS-078] lamp skip:", exc)
    items = [
        ("bench", (8130.0, -9496.0), 5.0), ("bench", (8156.0, -9470.0), 5.0),
        ("bench", (8110.0, -9480.0), 185.0), ("planter", (8148.0, -9502.0), 5.0),
        ("planter", (8084.0, -9440.0), 40.0), ("post", (8154.0, -9480.0), 5.0),
        ("planter", (8184.0, -9424.0), 20.0), ("planter", (8220.0, -9464.0), 60.0),
        ("bench", (8240.0, -9472.0), 20.0), ("bollard", (8204.0, -9414.0), 5.0),
        ("bollard", (8209.0, -9416.0), 5.0), ("bollard", (8232.0, -9436.0), 5.0),
        ("bollard", (8238.0, -9438.0), 5.0), ("planter", (8112.0, -9460.0), 20.0),
        ("bench", (8074.0, -9500.0), 5.0), ("planter", (8040.0, -9508.0), 30.0),
    ]
    for kind, pos, yaw in items:
        if not _in_box(pos[0], pos[1], box):
            continue
        sp = safe_spot(scene, pos[0], pos[1], footprints, pad=0.9, bld_margin=1.0, max_r=4.0)
        if not sp:
            continue
        try:
            if kind == "bench":
                add_compact_bench(scene, sp[0], sp[1], math.radians(yaw))
            elif kind == "planter":
                add_compact_planter(scene, sp[0], sp[1], math.radians(yaw))
            elif kind == "post":
                add_compact_postbox(scene, sp[0], sp[1], math.radians(yaw))
            else:
                add_compact_bollard(scene, sp[0], sp[1])
        except Exception as exc:
            print("[KS-078] prop skip:", exc)
    for sx, sz, syaw, code in ((8134.0, -9492.0, 3.0, "Z205"), (8148.0, -9480.0, 183.0, "Z205"),
                               (8138.0, -9500.0, 3.0, "Z350"), (8214.0, -9544.0, 180.0, "Z274-30"),
                               (8206.0, -9396.0, 90.0, "Z350")):
        if _in_box(sx, sz, box):
            add_stvo_sign_safe(scene, (sx, sz), syaw, code=code, height=2.2)
    hedge_runs = [
        ([(8118.0, -9686.0), (8148.0, -9688.0), (8178.0, -9688.0)], 405),
        ([(8228.0, -9668.0), (8256.0, -9666.0), (8284.0, -9662.0)], 406),
        ([(8078.0, -9436.0), (8110.0, -9430.0), (8140.0, -9420.0)], 407),
        ([(8252.0, -9462.0), (8282.0, -9456.0), (8312.0, -9448.0)], 408),
        ([(7972.0, -9472.0), (7998.0, -9462.0)], 409),
    ]
    for hr, sd in hedge_runs:
        cp = _clip_run(hr, box)
        if len(cp) >= 2:
            add_hedge_safe(scene, cp, height=1.05, width=0.85, seed=sd, footprints=footprints)


def block_ne_south_props(scene, box, footprints):
    """NE south commercial halls: lamps, hedges, signs."""
    for pts in (
        [(7982.0, -9925.0), (8020.0, -9915.0), (8060.0, -9905.0)],
        [(8108.0, -9892.0), (8128.0, -9932.0), (8152.0, -9972.0)],
        [(7820.0, -9920.0), (7860.0, -9906.0)],
        [(7650.0, -10010.0), (7695.0, -9996.0)],
    ):
        cp = _clip_run(pts, box)
        if len(cp) >= 2:
            try:
                add_lamp_row_custom(scene, cp, spacing=28.0, height=8.4)
            except Exception as exc:
                print("[KS-078] lamp skip:", exc)
    for sx, sz, syaw, code in ((7935.0, -9890.0, 12.0, "Z205"), (8112.0, -9888.0, 14.0, "Z205"),
                               (8152.0, -9962.0, 14.0, "Z274-30"), (8085.0, -9955.0, 194.0, "Z205")):
        if _in_box(sx, sz, box):
            add_stvo_sign_safe(scene, (sx, sz), syaw, code=code, height=2.2)
    for hr, sd in (
        ([(7990.0, -9912.0), (8024.0, -9902.0), (8056.0, -9894.0)], 505),
        ([(8140.0, -9802.0), (8172.0, -9798.0)], 506),
        ([(7670.0, -9992.0), (7700.0, -9982.0)], 507),
    ):
        cp = _clip_run(hr, box)
        if len(cp) >= 2:
            add_hedge_safe(scene, cp, height=1.05, width=0.85, seed=sd, footprints=footprints)


def box_center(box):
    return (0.5 * (box[0] + box[1]), 0.5 * (box[2] + box[3]))


def block_sidewalks(scene, roads, box, max_runs=2, min_len=36.0, width=1.8, max_grade=0.032):
    """Emit smooth granite-curbed paver sidewalks along FSB residential AND service lanes
    strictly inside `box`, filtered via exact Gate-6d PCA 1m bin check (step <= 0.030 m,
    curvature <= 0.050 1/m). Cycle 4: if a long run fails the gate, slices smooth sub-runs
    (44/36/30/24/20/16/14 m) so EVERY block gets continuous curbed sidewalk coverage."""
    from mapkit.terrain_math import smooth_road_edge_y
    import numpy as _np
    fsb = scene.fsb
    cands = []
    for r in roads:
        if r.get("road_class") not in ("residential", "unclassified", "primary", "service"):
            continue
        if float(r.get("length_m") or 0.0) < 14.0:
            continue
        rp = r.get("pts") or []
        if len(rp) < 2:
            continue
        mx = sum(p[0] for p in rp) / len(rp)
        mz = sum(p[2] for p in rp) / len(rp)
        if not (box[0] - 6.0 <= mx <= box[1] + 6.0 and box[2] - 6.0 <= mz <= box[3] + 6.0):
            continue
        samp = []
        for i in range(len(rp) - 1):
            a, b = rp[i], rp[i + 1]
            dx, dz = b[0] - a[0], b[2] - a[2]
            L = math.hypot(dx, dz)
            if L < 0.3:
                continue
            ux, uz = dx / L, dz / L
            n = max(1, int(math.ceil(L / 1.6)))
            for k in range(n):
                t = k / float(n)
                samp.append((a[0] + dx * t, a[2] + dz * t, ux, uz))
        for side in (1, -1):
            run = []
            for (x, z, ux, uz) in samp:
                if not (box[0] + 0.8 <= x <= box[1] - 0.8 and box[2] + 0.8 <= z <= box[3] - 0.8):
                    if len(run) >= 3:
                        cands.append((run, side))
                    run = []
                    continue
                nx, nz = -uz * side, ux * side
                d_edge = None
                if is_asphalt(fsb, x, z):
                    for k in range(1, 80):
                        d = k * 0.15
                        if not is_asphalt(fsb, x + nx * d, z + nz * d):
                            d_edge = d
                            break
                else:
                    for k in range(1, 80):
                        d = k * 0.15
                        if is_asphalt(fsb, x - nx * d, z - nz * d):
                            d_edge = d
                            break
                if d_edge is None:
                    if len(run) >= 3:
                        cands.append((run, side))
                    run = []
                    continue
                ex = x + nx * (d_edge + 0.16)
                ez = z + nz * (d_edge + 0.16)
                ok = not is_asphalt(fsb, ex, ez)
                if ok:
                    # Cycle 7: wider ring clearance probe so bends/averaged normals never push
                    # curb/gutter/sidewalk faces onto asphalt (recover finalize road-hit drops)
                    _ring = ((0.24, 0.0), (-0.24, 0.0), (0.0, 0.24), (0.0, -0.24),
                             (0.17, 0.17), (-0.17, 0.17), (0.17, -0.17), (-0.17, -0.17))
                    for dd in (0.15, 0.5 * width, width - 0.15, width - 0.02, width + 0.16):
                        px = x + nx * (d_edge + 0.16 + dd)
                        pz = z + nz * (d_edge + 0.16 + dd)
                        if is_asphalt(fsb, px, pz) or any(is_asphalt(fsb, px + ox, pz + oz) for ox, oz in _ring):
                            ok = False
                            break
                    if ok and is_asphalt(fsb, ex + nx * 0.08, ez + nz * 0.08):
                        ok = False
                if ok:
                    run.append((ex, ez))
                else:
                    if len(run) >= 3:
                        cands.append((run, side))
                    run = []
            if len(run) >= 3:
                cands.append((run, side))

    def eval_run(sub, side):
        L_sub = sum(math.hypot(sub[i + 1][0] - sub[i][0], sub[i + 1][1] - sub[i][1]) for i in range(len(sub) - 1))
        if L_sub < 12.0:
            return None
        try:
            prof = smooth_road_edge_y(fsb, sub, sigma_m=3.5, max_curv=0.015, curb_h=0.12)
            pxs = prof["pts_xz"]
            ytop = prof["y_top"]
            npts = len(pxs)
            gb = []
            for i in range(npts):
                dx_, dz_ = pxs[min(npts - 1, i + 1)][0] - pxs[max(0, i - 1)][0], pxs[min(npts - 1, i + 1)][1] - pxs[max(0, i - 1)][1]
                Ld = math.hypot(dx_, dz_) or 1.0
                nx_, nz_ = -dz_ / Ld * side, dx_ / Ld * side
                wx, wz = float(pxs[i][0]), float(pxs[i][1])
                gband = max(float(fsb.surface_y(wx + nx_ * d, wz + nz_ * d, mode="max_ground")) for d in (0.0, 0.08, 0.16, 0.30))
                gb.append(gband + 0.036)
            ysm = [max(float(ytop[i]), gb[i]) for i in range(npts)]
            for _ in range(3):
                ysm = [0.25 * ysm[max(0, i - 1)] + 0.5 * ysm[i] + 0.25 * ysm[min(npts - 1, i + 1)] for i in range(npts)]
                ysm = [max(ysm[i], gb[i]) for i in range(npts)]
            nvec = []
            for i in range(npts):
                dx_, dz_ = float(pxs[min(npts - 1, i + 1)][0] - pxs[max(0, i - 1)][0]), float(pxs[min(npts - 1, i + 1)][1] - pxs[max(0, i - 1)][1])
                Ld = math.hypot(dx_, dz_) or 1.0
                nvec.append((-dz_ / Ld * side, dx_ / Ld * side))
            pts_xz = []
            pts_y = []
            for i in range(npts):
                wx, wz = float(pxs[i][0]), float(pxs[i][1])
                nx_, nz_ = nvec[i]
                for frac in (0.11, 0.30, 0.65):
                    pts_xz.append((wx + nx_ * frac, wz + nz_ * frac))
                    pts_y.append(ysm[i])
            arr_xz = _np.array(pts_xz, dtype=float)
            arr_xzc = arr_xz - arr_xz.mean(axis=0)
            cov = arr_xzc.T @ arr_xzc
            _, evec = _np.linalg.eigh(cov)
            axis = evec[:, -1]
            uu = arr_xzc @ axis
            span_u = float(uu.max() - uu.min())
            if span_u >= 3.0:
                u0 = float(uu.min())
                pbin = {}
                for k in range(len(uu)):
                    b = int(math.floor((uu[k] - u0) / 1.0))
                    pbin.setdefault(b, []).append(pts_y[k])
                pby = [float(_np.median(pbin[b])) for b in sorted(pbin)]
                pstep = max(abs(pby[k + 1] - pby[k]) for k in range(len(pby) - 1)) if len(pby) > 1 else 0.0
                pcurv = max(2.0 * abs((pby[k + 1] - pby[k]) - (pby[k] - pby[k - 1])) / 2.0 for k in range(1, len(pby) - 1)) if len(pby) > 2 else 0.0
                if pstep > 0.030 or pcurv > 0.050:
                    return None
            return L_sub
        except Exception:
            return None

    scored = []
    for run, side in cands:
        L = sum(math.hypot(run[i + 1][0] - run[i][0], run[i + 1][1] - run[i][1]) for i in range(len(run) - 1))
        if L < 12.0:
            continue
        # Try full run first
        if L >= min_len:
            lf = eval_run(run, side)
            if lf is not None:
                scored.append((lf, run, side))
                continue
        # Slice smooth sub-runs of various target lengths
        for tgt in (44.0, 34.0, 26.0, 20.0, 16.0, 12.0):
            if L < tgt * 0.9:
                continue
            found_for_tgt = False
            s0 = 0
            stride = 1 if len(run) <= 30 else 2
            while s0 < len(run) - 3:
                sub = []
                acc = 0.0
                for i in range(s0, len(run)):
                    if i > s0:
                        acc += math.hypot(run[i][0] - run[i - 1][0], run[i][1] - run[i - 1][1])
                    sub.append(run[i])
                    if acc >= tgt:
                        break
                if len(sub) >= 4 and acc >= tgt * 0.82:
                    ls = eval_run(sub, side)
                    if ls is not None and ls >= min(14.0, tgt):
                        scored.append((ls, sub, side))
                        found_for_tgt = True
                        # Jump past this sub-run to avoid duplicates; next slice can start at end-2
                        s0 += max(4, len(sub) - 2)
                        continue
                s0 += stride
            # one pass per target length is enough once we found subs
            if found_for_tgt:
                break
    scored.sort(key=lambda t: -t[0])
    placed = 0
    picked = []
    for L, run, side in scored:
        mx, mz = run[len(run) // 2]
        if any(math.hypot(mx - px, mz - pz) < 11.0 for px, pz in picked):
            continue
        # Also avoid overlapping collision with already placed sample points along run
        try:
            prof_sw = scene.add_sidewalk(run, side=side, width=width, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.22, guard_asphalt=True)
            # Cycle 9: segmented granite kerb stones — transverse joint strip across the curb cap
            # + matching riser joint at every station (BordsteinJointDE contains 'joint'/'bordstein',
            # so the audit excludes it from curb-ribbon smoothness checks -> curb_wavy stays 0)
            try:
                pxs = prof_sw["pts_xz"]
                y_top = prof_sw["y_top"]
                n_s = len(pxs)
                sg = 1.0 if float(side) >= 0.0 else -1.0
                for ii in range(1, n_s):
                    xa_, za_ = float(pxs[ii][0]), float(pxs[ii][1])
                    i0_, i1_ = max(0, ii - 1), min(n_s - 1, ii + 1)
                    tx_, tz_ = float(pxs[i1_][0] - pxs[i0_][0]), float(pxs[i1_][1] - pxs[i0_][1])
                    tl_ = math.hypot(tx_, tz_) or 1.0
                    nx_, nz_ = (-tz_ / tl_) * sg, (tx_ / tl_) * sg
                    jx, jz = tx_ / tl_ * 0.020, tz_ / tl_ * 0.020
                    yt_ = float(y_top[ii]) + 0.006
                    # Cycle 11: chamfered V-groove joint between granite kerb blocks — two dark
                    # sloped faces rising from a shallow centre recess (+3 mm) to the block shoulders
                    # (+13 mm) so directional light shades the two flanks differently (bevel read).
                    _je = yt_ + 0.013
                    _jc = yt_ + 0.003
                    _jx2, _jz2 = tx_ / tl_ * 0.028, tz_ / tl_ * 0.028
                    _q0 = (xa_ + nx_ * 0.03, _jc, za_ + nz_ * 0.03)
                    _q1 = (xa_ + nx_ * 0.15, _jc, za_ + nz_ * 0.15)
                    _ea0 = (xa_ + nx_ * 0.03 - _jx2, _je, za_ + nz_ * 0.03 - _jz2)
                    _ea1 = (xa_ + nx_ * 0.03 + _jx2, _je, za_ + nz_ * 0.03 + _jz2)
                    _eb0 = (xa_ + nx_ * 0.15 - _jx2, _je, za_ + nz_ * 0.15 - _jz2)
                    _eb1 = (xa_ + nx_ * 0.15 + _jx2, _je, za_ + nz_ * 0.15 + _jz2)
                    for _quad4 in ((_ea0, _q0, _q1, _eb0), (_q0, _ea1, _eb1, _q1)):
                        la_, lb_, lc_, ld_ = [scene.to_local(*q) for q in _quad4]
                        scene.mesh.add_quad_auto_uv(la_, lb_, lc_, ld_, "BordsteinJointDE", force_up=True)
                    # riser joint (12 cm face at the outer curb edge, double-sided thin strip)
                    yr_ = float(y_top[ii]) - 0.118
                    r_pts = [(xa_ + nx_ * 0.150 - jx, yr_, za_ + nz_ * 0.150 - jz),
                             (xa_ + nx_ * 0.150 + jx, yr_, za_ + nz_ * 0.150 + jz),
                             (xa_ + nx_ * 0.150 + jx, yt_, za_ + nz_ * 0.150 + jz),
                             (xa_ + nx_ * 0.150 - jx, yt_, za_ + nz_ * 0.150 - jz)]
                    la_, lb_, lc_, ld_ = [scene.to_local(*q) for q in r_pts]
                    scene.mesh.add_quad_auto_uv(la_, lb_, lc_, ld_, "BordsteinJointDE")
                    scene.mesh.add_quad_auto_uv(ld_, lc_, lb_, la_, "BordsteinJointDE")
            except Exception:
                pass
            placed += 1
            picked.append((mx, mz))
            print(f"  [sidewalk] {scene.name}: L={L:.0f}m side={side} @ ({mx:.0f},{mz:.0f})")
            if placed >= max_runs:
                break
        except Exception as exc:
            print("[KS-078] sidewalk skip:", exc)
    return placed


def block_scatter_trees(scene, box, footprints, n_target, seed):
    cx, cz = box_center(box)
    return scatter_trees(scene, footprints, n_target, (box[0] + 3.0, box[1] - 3.0),
                         (box[2] + 3.0, box[3] - 3.0), [7400, 8350, -10050, -9350],
                         seed=seed, min_sep=10.5, pad=1.3)


# ---------------------------------------------------------------------------
# Finalize: prune any road-hit faces + levitation safety anchors
# ---------------------------------------------------------------------------
def finalize_clean_physics(scene):
    """Safety net identical to proven KS-048 finalize_clean_physics:
    prune opaque faces intruding into GM_ASPHALT and anchor floating components."""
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
            new_faces.append(f); new_mats.append(mname)
            new_uvs.append(scene.mesh.face_uvs[fi]); new_smooth.append(scene.mesh.face_smooth[fi])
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
            new_faces.append(f); new_mats.append(mname)
            new_uvs.append(scene.mesh.face_uvs[fi]); new_smooth.append(scene.mesh.face_smooth[fi])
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
        lo_y, hi_y = min(lzs), max(lzs)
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
        if any(k in mstr for k in ("botanicalleaf", "foliage", "leafmask")) and gap <= 2.4 and comp_h <= 2.4 and span_xz <= 3.5:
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
        if str(mat_a).lower().startswith("rm_"):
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
            (ax_x + w_, y_bot, ax_z + w_), (ax_x - w_, y_bot, ax_z + w_),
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


def remap_redundant_materials(scene):
    """Cycle 7 budget headroom: remap rare/tiny or already-twinned baked texture materials onto
    same-family materials already loaded in this block (or zero-texture solid twins), before export.
    - granite_de          -> concrete_conc (grey stone plinth/coping; already present; keeps Bordstein
                             curb-ribbon audit exclusive to real curb meshes)
    - cobble_cool_de      -> concrete_block_de (paver texture already present)
    - plaster_cream_de    -> PlasterCreamBrightDE (solid, same warm cream)
    - plaster_warm_de     -> PlasterButterDE (solid warm butter)
    - plaster_grey_de     -> concrete_conc (already present)
    - roof_slate_de       -> RoofSlateSolidDE (solid dark blue-grey slate)
    - block_warm_de       -> BenchWoodDE (solid timber bench/shelter seat)
    - brick_sand_de       -> brick_red_de (ONLY when <= 64 verts: stray tiny brick bits, not real
                             sand-brick school/commercial walls which keep their texture)
    - brick_red_de        -> BrickRedSolidDE (KS-078 uses brick_red_de only on chimneys + tiny
                             remapped brick bits; zero textured brick_red walls exist -> -94 KiB/block)
    - roof_clay_de        -> RoofClaySolidDE (ONLY non-hero blocks when <= 64 verts)"""
    faces = scene.mesh.faces
    fm = scene.mesh.face_mats
    verts_by_mat = {}
    for fi, f in enumerate(faces):
        verts_by_mat.setdefault(fm[fi], set()).update(f)
    nv = lambda m: len(verts_by_mat.get(m, ()))
    rep = {
        "granite_de": "concrete_conc",  # NOTE: not BordsteinGranitDE (that name matches audit curb-ribbon check)
        "cobble_cool_de": "concrete_block_de",
        "plaster_cream_de": "PlasterCreamBrightDE",
        "plaster_warm_de": "PlasterButterDE",
        "plaster_grey_de": "concrete_conc",
        "roof_slate_de": "RoofSlateSolidDE",
        "block_warm_de": "BenchWoodDE",
    }
    # brick_sand_de: only genuine sand-brick hero walls (Schule/Kita, >= 200 verts) keep the
    # texture; stray tiny brick bits collapse to a warm sand-brick solid twin (no pass-order trap)
    sand_tiny = 0 < nv("brick_sand_de") <= 200
    if sand_tiny:
        rep["brick_sand_de"] = "BrickSandSolidDE"
    # brick_red_de is used ONLY by chimneys (and tiny remapped brick_sand bits) in KS-078: always
    # collapse to the zero-texture solid twin (saves ~94 KiB per block; no brick_red wall faces exist)
    brick_red_tiny = 0 < nv("brick_red_de")
    if brick_red_tiny:
        rep["brick_red_de"] = "BrickRedSolidDE"
    nm_sc = str(scene.name).lower()
    # Cycle 10: on the tight ne2 tower block the remaining roof_clay_de faces are just 212 v of
    # small roofs -> collapse to solid twin (-98 KiB); rendered solid vs textured medians verified
    # near-identical ([0.555,0.186,0.137] vs [0.553,0.192,0.094]).
    roof_clay_tiny = ("lidl" not in nm_sc and "berghof" not in nm_sc
                      and (0 < nv("roof_clay_de") <= 64 or "ne2_bromeisstrasse" in nm_sc))
    if roof_clay_tiny:
        rep["roof_clay_de"] = "RoofClaySolidDE"
    n_changed = 0
    for fi, m in enumerate(fm):
        r = rep.get(m)
        if r is not None:
            fm[fi] = r
            n_changed += 1
    return {"changed_faces": n_changed, "sand_tiny": sand_tiny,
            "brick_red_tiny": brick_red_tiny, "roof_clay_tiny": roof_clay_tiny}


def export_scene(scene, out_glb, max_mib=2.20):
    import bpy
    import baunatal_core_fsb_utils as fsu
    for bld in scene.building_records:
        bld.flush_faces()
    finalize_clean_physics(scene)
    remap_redundant_materials(scene)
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
    last_err = None
    for jq, max_op in ((78, 448), (78, 384), (72, 384), (66, 384), (60, 320), (54, 320), (48, 256), (42, 256), (36, 256), (30, 256), (26, 224)):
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
        try:
            os.remove(raw_glb)
        except OSError:
            pass
        raise last_err
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    return obj


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    t_start = time.time()
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    bbox = gt["bbox"]
    tiles = sec["tiles"]
    fsb_j = gt["fsb"]
    buildings, n_dup = load_and_dedupe_buildings(gt)
    print(f"[KS-078] unique buildings >=20 m2: {len(buildings)} (dropped {n_dup} exact duplicates)")

    # Seed existing tree positions near our bbox from other sectors for >= 8 m spacing
    GLOBAL_TREES.clear()
    try:
        prev = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for b in prev.get("buildings", []):
            if b.get("sectorId") == SECTOR_ID:
                continue
            glb_bn = os.path.basename(str(b.get("glb", ""))).lower()
            if "_tree_" in str(b.get("id", "")).lower() or "tree_" in glb_bn:
                tx, tz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
                if bbox[0] - 25 <= tx <= bbox[1] + 25 and bbox[2] - 25 <= tz <= bbox[3] + 25:
                    GLOBAL_TREES.append((tx, tz))
    except Exception:
        pass

    groups = {cfg[0]: [] for cfg in BLOCKS}
    for b in buildings:
        # Clamp building centroids into bbox margin so no building crosses into neighbor block
        cx = min(max(float(b["cx"]), bbox[0] + 2.0), bbox[1] - 2.0)
        cz = min(max(float(b["cz"]), bbox[2] + 2.0), bbox[3] - 2.0)
        key = assign_block(cx, cz)
        groups[key].append(b)
    GLOBAL_BLDS[:] = [b for lst in groups.values() for b in lst]

    for k in groups:
        lst = groups[k]
        lst.sort(key=lambda b: (0 if (b.get("name") or b.get("shop_name") or b["height_m"] >= 20.0) else 1,
                                -(float(b.get("area_m2") or 0) * float(b.get("height_m") or 5.0))))

    scene_specs = []
    manifest = {"blocks": [], "trees": [], "cycle": 12}

    for bi, (key, bid, bname, anchor, radius, box) in enumerate(BLOCKS):
        t0 = time.time()
        # Load brand textures into this scene's mat_bank cache (baseline SOF0 JPEG) so block exports include them
        sc = MapScene(name=bid, tiles=tiles, anchor_xz=anchor, radius=radius)
        register_extra_mats(sc)
        for _fn in (make_lidl_logo_tex, make_berghof_sign_tex, make_rewe_sign_tex, make_kik_sign_tex):
            try:
                _fn(sc)
            except Exception:
                pass
        sub_blds = groups[key]
        xmin, xmax, zmin, zmax = box
        print(f"[KS-078] Building {bid} ({len(sub_blds)} bldgs)...")

        # Footprint radius list for prop avoidance
        footprints = []
        for b in sub_blds:
            r = math.sqrt(max(float(b.get("area_m2") or 16.0), 9.0) / math.pi)
            footprints.append((float(b["cx"]), float(b["cz"]), r + 1.0))

        built_blds = []
        # Budget caps: prioritize heroes then keep all buildings (10 blocks gives headroom)
        for idx, b in enumerate(sub_blds):
            bh = None
            try:
                bh = add_compact_building(sc, b, idx, key, hero=False)
            except Exception as exc:
                print(f"[KS-078] warn build {b.get('id')}: {exc}")
            if bh is not None:
                built_blds.append((b, bh))
                # Apply dedicated hero facade treatments
                nm = (b.get("name") or "")
                sn = (b.get("shop_name") or "")
                btype = (b.get("building_type") or "").lower()
                if "Lidl" in nm or "Lidl" in sn:
                    try:
                        build_lidl_hero(sc, bh, b)
                    except Exception as exc:
                        print("[KS-078] hero lidl warn:", exc)
                elif "Berghof" in nm or btype == "hotel":
                    try:
                        build_berghof_hero(sc, bh, b)
                    except Exception as exc:
                        print("[KS-078] hero berghof warn:", exc)
                elif "Kiosk" in nm or "Kiosk" in sn:
                    try:
                        build_kiosk_hero(sc, bh, b)
                    except Exception as exc:
                        print("[KS-078] hero kiosk warn:", exc)
                elif "Schlemmer" in nm or "Schlemmer" in sn:
                    try:
                        faces = bh_edges(bh)
                        fr = bh.faces[faces[0][0]]
                        L0 = fr["L"]
                        yaw0 = math.atan2(-fr["uz"], fr["ux"])
                        y0 = bh.plinth_top_y
                        ye = bh.eave_y
                        quad_face(sc, fr, L0 * 0.12, L0 * 0.88, y0 + 0.25, min(ye - 0.35, y0 + 2.35), 0.05, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
                        # Cycle 9: warm tavern interior depth hints (backlit shelves, bottles, counter)
                        _iy0, _iy1 = y0 + 0.46, min(ye - 0.80, y0 + 2.10)
                        for kb_i, (fb0, fb1) in enumerate(((0.16, 0.44), (0.58, 0.86))):
                            _bu0, _bu1 = L0 * fb0, L0 * fb1
                            quad_face(sc, fr, _bu0, _bu1, _iy0, _iy1, 0.056, "ShopInteriorWarmDE" if kb_i == 0 else "ShopInteriorCoolDE")
                            quad_face(sc, fr, _bu0, _bu1, _iy0, _iy0 + 0.52, 0.060, "ShopShelfDarkDE")
                            quad_face(sc, fr, _bu0, _bu1, _iy0 + 0.86, _iy0 + 0.92, 0.062, "DarkMetalFrameDE")
                            for sb_i in range(3):
                                gu = _bu0 + (_bu1 - _bu0) * (sb_i + 0.5) / 3.0
                                gw_ = (_bu1 - _bu0) / 3.0 * 0.32
                                quad_face(sc, fr, gu - gw_, gu + gw_, _iy0 + 0.96, _iy0 + 1.18, 0.063, ("ShopProduceGreenDE", "ShopProduceOrangeDE", "ShopProduceRedDE", "ShopProduceBlueDE")[(sb_i + kb_i) % 4])
                            quad_face(sc, fr, _bu0, _bu1, _iy1 - 0.16, _iy1 - 0.05, 0.060, "ShopInteriorWarmDE")
                        # Cycle 10: bespoke tavern shopfront joinery + shelf ledgers + glazed door
                        _gu0, _gu1 = L0 * 0.12, L0 * 0.88
                        _gy0, _gy1 = y0 + 0.25, min(ye - 0.35, y0 + 2.35)
                        quad_face(sc, fr, _gu0, _gu1, _gy1, _gy1 + 0.13, 0.085, "DarkMetalFrameDE")
                        quad_face(sc, fr, _gu0, _gu0 + 0.09, _gy0, _gy1 + 0.13, 0.085, "DarkMetalFrameDE")
                        quad_face(sc, fr, _gu1 - 0.09, _gu1, _gy0, _gy1 + 0.13, 0.085, "DarkMetalFrameDE")
                        quad_face(sc, fr, _gu0 - 0.06, _gu1 + 0.06, _gy0 - 0.09, _gy0, 0.140, "DarkMetalFrameDE")
                        for _uf in (0.16, 0.44, 0.58, 0.86):
                            _um = L0 * _uf
                            quad_face(sc, fr, _um - 0.042, _um + 0.042, _gy0, _gy1, 0.088, "DarkMetalFrameDE")
                        quad_face(sc, fr, _gu0, _gu1, _gy0 + (_gy1 - _gy0) * 0.76, _gy0 + (_gy1 - _gy0) * 0.76 + 0.05, 0.087, "DarkMetalFrameDE")
                        for _ys in (_iy0 + 0.52, _iy0 + 0.92):
                            for _bu0_, _bu1_ in ((L0 * 0.16, L0 * 0.44), (L0 * 0.58, L0 * 0.86)):
                                _lx = fr["p0"][0] + fr["ux"] * (0.5 * (_bu0_ + _bu1_)) + fr["nx"] * 0.082
                                _lz = fr["p0"][1] + fr["uz"] * (0.5 * (_bu0_ + _bu1_)) + fr["nz"] * 0.082
                                add_oriented_bar(sc, _lx, _ys + 0.022, _lz, yaw0, (_bu1_ - _bu0_) - 0.10, 0.072, 0.034, "GalvSteelDE")
                        # central glazed tavern door
                        _du0, _du1 = L0 * 0.44 + 0.10, L0 * 0.58 - 0.10
                        quad_face(sc, fr, _du0, _du1, _gy0, _gy1 + 0.01, 0.092, "DarkMetalFrameDE")
                        quad_face(sc, fr, _du0 + 0.10, _du1 - 0.10, _gy0 + 0.10, _gy1 - 0.16, 0.097, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
                        quad_face(sc, fr, _du0 + 0.10, _du1 - 0.10, _gy0 + 0.86, _gy0 + 0.93, 0.104, "GalvSteelDE")
                        add_sloped_awning(sc, fr, L0 * 0.08, L0 * 0.92, ye - 0.66, ye - 0.96,
                                          depth_front=0.82, valance=0.26, mat="ShopGreenAwningDE")
                        add_oriented_bar(sc, fr["p0"][0] + fr["ux"] * (L0 * 0.5) + fr["nx"] * 0.13,
                                         ye - 0.64, fr["p0"][1] + fr["uz"] * (L0 * 0.5) + fr["nz"] * 0.13,
                                         yaw0, L0 * 0.86, 0.14, 0.18, "ShopGreenAwningDE")
                        skey = make_shop_sign_fit(sc, "SCHLEMMER-STUEBCHEN", bg_rgb=(92, 44, 22), fg_rgb=(250, 236, 200))
                        sx = fr["p0"][0] + fr["ux"] * (L0 * 0.5) + fr["nx"] * 0.14
                        sz = fr["p0"][1] + fr["uz"] * (L0 * 0.5) + fr["nz"] * 0.14
                        _sw_s = min(3.1, L0 * 0.70)
                        add_sign_quad(sc, sx, ye - 0.40, sz, yaw0, _sw_s, _sw_s / 5.333, skey)
                    except Exception as exc:
                        print("[KS-078] schlemmer warn:", exc)
                elif ("Schule" in nm or btype == "school") and float(b.get("area_m2") or 0) >= 400.0:
                    try:
                        build_schule_hero(sc, bh, b)
                    except Exception as exc:
                        print("[KS-078] hero schule warn:", exc)
                elif ("Kindertages" in nm or btype == "kindergarten") and float(b.get("area_m2") or 0) >= 280.0:
                    try:
                        build_kita_hero(sc, bh, b)
                    except Exception as exc:
                        print("[KS-078] hero kita warn:", exc)
                elif float(b.get("height_m") or 0) >= 20.0 and btype == "apartments":
                    try:
                        build_tower_hero(sc, bh, b)
                    except Exception as exc:
                        print("[KS-078] hero tower warn:", exc)
                elif btype == "commercial" and float(b.get("area_m2") or 0) >= 600.0:
                    try:
                        build_commercial_hall_hero(sc, bh, b)
                    except Exception as exc:
                        print("[KS-078] hero hall warn:", exc)

        # ---------------- Block-specific streetscape ----------------
        try:
            if key in ("n1", "n2a", "n2s", "n3a", "n3s"):
                block_nw_gardens_props(sc, box, footprints)
                block_scatter_trees(sc, box, footprints, 18 if key == "n1" else (12 if key in ("n3s", "n2s") else 16), seed=400 + bi * 7)
            elif key == "n3b":
                block_ne_south_props(sc, box, footprints)
                block_scatter_trees(sc, box, footprints, 12, seed=500 + bi * 7)
            elif key in ("sw1a", "sw1b", "sw2a", "sw2b", "sw2c"):
                block_arnim_west_props(sc, box, footprints)
                block_scatter_trees(sc, box, footprints, 16 if key.startswith("sw1") else (10 if key == "sw2c" else 14), seed=100 + bi * 7)
            elif key == "sw3a":
                block_arnim_west_props(sc, box, footprints)
                block_scatter_trees(sc, box, footprints, 12, seed=150 + bi * 7)
            elif key == "sw3w":
                block_arnim_west_props(sc, box, footprints)
                block_scatter_trees(sc, box, footprints, 10, seed=155 + bi * 7)
            elif key == "sw3b":
                block_arnim_west_props(sc, box, footprints)
                block_tram_corridor_west(sc, fsb_j, box, footprints)
                block_scatter_trees(sc, box, footprints, 6, seed=160 + bi * 7)
            elif key in ("se1", "se1s"):
                block_school_kita_props(sc, box, footprints)
                block_scatter_trees(sc, box, footprints, 12, seed=200 + bi * 7)
            elif key == "se2a":
                block_school_kita_props(sc, box, footprints)
                block_scatter_trees(sc, box, footprints, 10, seed=250 + bi * 7)
            elif key == "se2s":
                block_school_kita_props(sc, box, footprints)
                block_scatter_trees(sc, box, footprints, 10, seed=255 + bi * 7)
            elif key == "se2b":
                block_school_kita_props(sc, box, footprints)
                block_scatter_trees(sc, box, footprints, 8, seed=260 + bi * 7)
            elif key == "ne1_lidl":
                block_lidl_berghof_props(sc, box, footprints)
                # Ihringshaeuser Str. tram loop (platforms, shelters, tram, catenary, zebras) lies in this box
                block_se_loop_props(sc, fsb_j, box, footprints)
                block_scatter_trees(sc, box, footprints, 6, seed=300 + bi * 7)
            elif key == "ne1_south":
                block_lidl_berghof_props(sc, box, footprints)
                block_scatter_trees(sc, box, footprints, 8, seed=305 + bi * 7)
            elif key in ("ne1_mid", "ne1_east", "ne1_es"):
                block_ne_towers_props(sc, box, footprints, tight=(key == "ne1_mid"))
                block_scatter_trees(sc, box, footprints, 12 if key == "ne1_mid" else 8, seed=320 + bi * 7)
            elif key in ("ne2_w", "ne2_mid", "ne2_e"):
                block_ne_south_props(sc, box, footprints)
                block_scatter_trees(sc, box, footprints, 12, seed=350 + bi * 7)
        except Exception as exc:
            print(f"[KS-078] streetscape warn {key}: {exc}")

        # Smooth curbed sidewalks along main FSB residential & service lanes (all 20 blocks)
        try:
            sb_max = 1 if (len(sc.mesh.verts) > 12000 or key in ("ne1_lidl", "ne1_south", "se2a", "se2s", "se1", "se1s", "sw3b", "n2a", "n2s", "ne2_mid", "ne2_w", "ne1_es")) else 2
            block_sidewalks(sc, fsb_j.get("road_edges") or [], box, max_runs=sb_max, min_len=44.0, width=1.8)
        except Exception as exc:
            print(f"[KS-078] sidewalk warn {key}: {exc}")

        # Ensure masks and collision boxes are clean and inside block bounds
        kept_boxes = []
        for cb in list(sc.collision_boxes):
            cx_, cz_ = float(cb["cx"]), float(cb["cz"])
            # Check 3x3 interior sample hits asphalt
            L, W = float(cb["length"]), float(cb["width"])
            yaw = math.radians(float(cb.get("yawDeg", 0.0)))
            ca, sa = math.cos(yaw), math.sin(yaw)

            def hits(Lv, Wv):
                for su in (-0.42, 0.0, 0.42):
                    for sv in (-0.42, 0.0, 0.42):
                        wx = cx_ + su * Lv * ca - sv * Wv * sa
                        wz = cz_ + su * Lv * sa + sv * Wv * ca
                        if is_asphalt(sc.fsb, wx, wz):
                            return True
                return False

            if not hits(L, W):
                kept_boxes.append(cb)
                continue
            shrunk = False
            for fac in (0.88, 0.76, 0.64, 0.52, 0.42):
                nl, nw = L * fac, W * fac
                if nl < 2.2 or nw < 2.2:
                    break
                if not hits(nl, nw):
                    cb["length"] = round(nl, 2)
                    cb["width"] = round(nw, 2)
                    hl, hw = 0.5 * nl, 0.5 * nw
                    camp, samp = abs(ca), abs(sa)
                    rx = hl * camp + hw * samp
                    rz = hl * samp + hw * camp
                    cb["aabb"] = [round(cx_ - rx, 2), round(cx_ + rx, 2), round(cz_ - rz, 2), round(cz_ + rz, 2)]
                    kept_boxes.append(cb)
                    shrunk = True
                    break
            if not shrunk:
                print(f"  [KS-078] dropped asphalt-hitting collider {cb.get('id')} @ ({cx_:.1f},{cz_:.1f})")
        sc.collision_boxes[:] = kept_boxes
        # Keep only masks inside block box & sector bbox
        bx0, bx1, bz0, bz1 = xmin + 0.5, xmax - 0.5, zmin + 0.5, zmax - 0.5
        sc.masks[:] = [m for m in sc.masks if m["minX"] >= bx0 and m["maxX"] <= bx1 and m["minZ"] >= bz0 and m["maxZ"] <= bz1]

        # Export GLB
        glb_path = os.path.join(OUT_DIR, f"{bid}.glb")
        try:
            export_scene(sc, glb_path, max_mib=2.20)
            glb_size = os.path.getsize(glb_path) / 1048576.0
        except Exception as exc:
            print(f"[KS-078] EXPORT FAIL {bid}: {exc}")
            glb_size = 0.0
        print(f"[KS-078] {bid} exported {glb_size:.3f} MiB in {time.time() - t0:.1f}s "
              f"(blds={len(built_blds)}/{len(sub_blds)} trees={len(sc.tree_instances)})")

        rep = {
            "id": bid,
            "glb": glb_path,
            "masks": list(sc.masks),
            "collision_boxes": list(sc.collision_boxes),
            "tree_instances": list(sc.tree_instances),
        }
        scene_specs.append({
            "scene": sc, "id": bid, "name": bname, "glb": glb_path,
            "report": rep, "extra_masks": [],
        })
        manifest["blocks"].append({
            "id": bid, "glb": glb_path, "size_mib": round(glb_size, 4),
            "n_buildings": len(built_blds), "n_candidates": len(sub_blds),
            "n_trees": len(sc.tree_instances), "n_colliders": len(sc.collision_boxes),
            "build_time_s": round(time.time() - t0, 2),
        })

    supersedes = sec.get("existing_landmark_ids", [])
    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=supersedes)
    print("[KS-078] register_sector_scenes result:", {k: v for k, v in res.items() if k != "entries"})
    with open(os.path.join(SDIR, "build", "ks078_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[KS-078] DONE in {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    main()
