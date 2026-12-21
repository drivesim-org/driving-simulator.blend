# KS-013 Architecture Notes — Altmarkt Leipziger Gateway / Platz der Einheit (Tier 1, Bettenhausen)

## Scope & World Bounds
- `bbox_world`: `[7850, 8500, -7150, -6400]`, `anchor_xz`: `[7860, -6520]`, terrain elevation `133.5–140.3 m` (anchor `138.32 m`).
- Supersedes: `['kassel_altmarkt_leipziger_gateway', 'kassel_platz_einheit_salzmann']`.
- 221 matched LoD2+OSM building entries (177 unique polygons; 2 large duplicate/super-block entries filtered: `way/193484858` super-block wrapper and `Building_DEHE06180000X76k` duplicate overlay of OBI).
- 5 disjoint sub-block GLBs:
  1. `ks013_pde_leipziger_nw`: Platz der Einheit junction island + Leipziger Straße tram corridor, NVV stops, sidewalks/curbs, Hallenbad Ost, KfZ-Zulassungsstelle, TÜV Hessen, Auto Seiler, high-rise apartment `way/193980102`.
  2. `ks013_salzmann_factory`: Historic Salzmannfabrik / Hafenstraße red-brick industrial complex, bespoke brick halls with arched industrial windows, pilasters, sawtooth glazed shed roofs, brick stair/drying towers, and tall round brick chimney (`~30 m`).
  3. `ks013_scharnhorst_south`: Commercial/industrial blocks along Scharnhorststraße / Hafenstraße / Sommerweg plus Hafenstraße high-rise towers (`xfDW`, `xfDP`, `xfMn`, `xfMR`, `xfMU`).
  4. `ks013_bettenhausen_ne`: Leipziger Straße / Sandershäuser Straße commercial-residential perimeter blocks, Raiffeisen Waren GmbH, Freie Evangelische Gemeinde church, Buntpapierfabrik Ludwig Bähr industrial heritage.
  5. `ks013_obi_se`: Bespoke OBI big-box home-improvement store (Hafenstraße 56, flat roof, red OBI fascia, rooftop HVAC/skylights), Raiffeisen commercial hall, industrial retail/service halls.

## Visual References Inspected
- `refs/aerial_dop20.jpg`: Sparse low-rise industrial/commercial fabric around Hafenstraße/Scharnhorststraße; dense perimeter blocks along Leipziger Straße; Platz der Einheit multi-arm roundabout junction; OBI big-box with surrounding parking.
- `commons_01.jpg`, `commons_03.jpg`: Red-brick industrial halls of the former Binding/Salzmann factory zone with arched windows, pilasters, sawtooth/gabled roofs and tall brick chimney.
- `commons_02.jpg`: Hallenbad Ost — modern horizontal glazed facade with light steel/architectural framing on Leipziger Straße.
- `commons_05.jpg`: Hafenbrücke NVV stop and surrounding mixed commercial/industrial streetscape.
- `commons_08.jpg`: Ölmühlenweg / Platz der Deutschen Einheit street trees, curbs and planted sidewalk edges.

## Cycle 1 Goals
- Zero audit violations: 0 road hits, 0 mask overlaps, 0 levitation, 0 wheel sink, 0 baked trees, 0 progressive JPEG/WebP/Draco, 0 Cyrillic, <= 3.45 MiB per GLB.
- Complete 4-sided detailing on all LoD2 buildings, bespoke Salzmannfabrik red-brick halls/chimney, Hallenbad Ost, OBI big-box, Platz der Einheit roundabout, NVV tram/bus stops, catenary masts/wires, organic hedges, and native `tree_*_lod1.glb` trees.

## Cycle 1 Outcome (PASS, Score 5.4/10)
- 100% audit PASS on all 5 sub-block GLBs (`3.280 / 3.280 / 3.044 / 3.108 / 3.060 MiB`) + 6 native trees; `road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6`.
- Builder uses explicit `groundAnchor` registration (matching `ksh`/audit placement) and checks against the 9-tile 8m-grid FSB sampler in addition to the 4m scene grid.
- Key lesson for Cycle 2: mapkit `add_building` with `collider=True` fails verify if its 3x3 collision sample hits asphalt -> register reduced-footprint collider manually; sidewalk polylines must be densified (~0.8m) along gentle terrain slopes to pass `curb_wavy`; hero sightlines are currently obscured by oversized trees and Salzmannfabrik/roundabout need major scale/detail upgrade.


## Cycle 2 Outcome (100% PASS, Score 6.8/10)
- Rebuilt all 5 sub-block GLBs with Cycle 2 hero upgrades:
  `2.9778 / 2.5379 / 2.2676 / 2.5640 / 1.7448 MiB`, tris `23676 / 22221 / 14986 / 21366 / 11018`.
- 100% audit PASS: `road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0`, 0 progressive JPEG/WebP/Draco,
  0 Cyrillic, 0 baked trees, 0 colliders, 0 bad emissive; registration PASS (11 entries); global PASS
  (30,686 entries, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6).
- Key Cycle 2 architectural upgrades:
  - **Hallenbad Ost**: exact 22-pt LoD2 footprint, red Klinker walls (`KlinkerRotDE`) + warm limestone
    bands/pilasters, continuous horizontal ribbon glazing (`RibbonGlassBlueDE`), twin octagonal corner
    stair towers (`KlinkerRotDE`, limestone crowns, vertical glazing), grand glazed portal + 5-step stairs
    + `HALLENBAD OST` sign, rooftop skylights/HVAC, concrete-block forecourt pad.
  - **Salzmannfabrik**: red Klinker hero halls (`xfN6`, `xfNd`, `xfLv`), arched industrial window rhythm,
    stone trims, brick pilasters, glazed sawtooth roof lanterns, octagonal stair/drying tower, 30m brick
    chimney with limestone crown rings and ladder rungs; clear sightline via `clearTrees` + tree thinning.
  - **Platz der Einheit**: enlarged island (r=3.55 + 1.05m apron), two planted medians (0.5m densified
    profiles), 6 zebra crossings, 11 catenary masts w/ arms+wires, NVV stops/shelters, benches, planters,
    StVO signs, hedges, straight sidewalks.
  - **OBI**: exact 16-pt footprint, wrap-around `FasciaRedOrangeDE` fascia + `OBI` / `OBI MARKT` signs on
    all long faces, glazed portals, clerestory glazing, 7 HVAC + 7 skylights.
  - **Commercial split wings**: `xfCp` -> 2 halls (A), `xfNB` -> 3 wings (C), `xfOt` -> 3 wings (C);
    exact simplified LoD2 clear-polygon footprints used for 181 buildings; 10 duplicate wrappers dropped.
  - **Engine `clearTrees` boxes** attached to 4 sub-block entries (7 boxes) to suppress stock FSB
    ambient tile trees blocking hero facades/forecourts/sightlines (Salzmann, Hallenbad, PDE, OBI).
- Technical fixes learned:
  - Cylinder helper local z0 must be `lz` (not 0) for grounded towers/chimneys/catenary masts.
  - Catenary arms must sit at pole top and poles buried >= 1.5m to avoid levitation; median/sidewalk
    polylines must be densified (~0.5–0.8m) before `smooth_road_edge_y` to keep audit `curb_wavy=0`.
  - LoD2 exact polygon clearance needs `pad=0.48m` to cover mapkit roof overhang (`0.32m`), avoiding
    accidental road_hits on diagonal corners.
  - For low-saturation PBR textures, ensure hero wall materials use sufficiently saturated custom solid
    materials (`KlinkerRotDE`, `RibbonGlassBlueDE`, `FasciaRedOrangeDE`, `LimestoneWarmDE`) so buildings
    read correctly under the engine's overcast daylight.
  - Camera truth (`sv_camera_truth.json`) now frames hero landmarks; `commons_01` (8101.8,-7092.5, hdg 193.0,
    vfov 50, pitch 5), `commons_02` (8100.0,-6451.0, hdg 143.7, vfov 58, pitch 4), `commons_03`
    (7952.0,-6949.3, hdg 30.0, vfov 54, pitch 7), `commons_04` (8096.0,-6447.0, hdg 132.3, vfov 60, pitch 3.5).
- Next Cycle 3 priorities: see `qa/critique_log.md` Cycle 2 section (commons_01 framing/Sudhaus tone,
  Hallenbad partial screening by `way/252175757`, chimney framing + roof edge detail, larger multi-island
  plaza, bigger OBI wordmark, crosswalk visibility).
