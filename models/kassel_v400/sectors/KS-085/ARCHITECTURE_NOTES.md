# KS-085 — Niederzwehren Ost / Gleisachse — Architecture Notes

## Sector Overview
- **World bbox**: `x ∈ [4450, 5400]`, `z ∈ [-3050, -2350]` (950 m × 700 m), 9 DEM tiles (`408..410 × 393..395`).
- **Terrain**: anchor `(4925, -2700)` at `y = 172.0 m`; overall relief `159.08 m – 200.16 m` (slope rising from east/north-east open fields down toward the built-up western corridor).
- **Key features**: Niederzwehren East residential/commercial edge (west & south-west), Jesus Centrum Kassel + open park/Grillplatz (south-center), Das Feldlager / Unternehmenspark industrial-commercial axis (east), and north-east open agricultural strip along Eselsgraben / Wartekuppe.

## DOP20 Aerial & Street Reference Analysis
- **Aerial (`refs/aerial_dop20.jpg`)**: Dense urban fabric concentrated in the western third and southern band (Karlsbader Straße, Dittershäuser Straße, Reichenberger Straße, Graf-Haeseler-Straße): 3–5 storey multifamily resi blocks with gabled/hip roofs + large flat-roof commercial/industrial halls (La Dolce Vita / Dittershäuser Straße area, southern commercial belt, Unternehmenspark east). Center-north and east are dominated by green fields, tree lines, railway/open corridor and the open Eselsgraben landscape.
- **Street refs (`commons_01..05`)**: Open meadow/field borders, hedgerows and tree lines, suburban road edges; no historic altstadt ornamentation — utilitarian Hessian post-war residential + commercial/industrial architecture.
- **OSM / LoD2**: 110 LoD2 footprints matched into 99 detailed buildings (62 OSM buildings). Key landmarks:
  - **Jesus Centrum Kassel** (`way/310852906` / Lod2 idx 0 & 2): large flat-roofed pentecostal church hall complex at `(4969.5, -3019.8)` with surrounding surface parking (`way/310852908`) and bicycle parking.
  - **La Dolce Vita** (`way/350326303` / Lod2 idx 60 & 97): Italian restaurant / commercial complex on Dittershäuser Straße `(4602, -2806)`.
  - **omniStone GmbH** (`Lod2 idx 86`): commercial building at `(5057, -2995)`.
  - **Grillplatz Niederzwehren** (`way/223046616`): public BBQ/park lawn at `(4880, -2923)` with bench & meadow trees.
  - **Multi-storey parking garage** (`way/316250937`, building ref 15, 5 floors) near `(4457, -2653)`.

## Material & Architectural Palette
- **Residential walls**: `plaster_cream_de`, `plaster_warm_de`, `brick_sand_de`, `plaster_grey_de`; roofs `roof_clay_de`, `roof_slate_de`; casement / raffstore windows.
- **Commercial / industrial halls**: `concrete_conc`, `plaster_grey_de`, `brick_red_de`; flat `roof_metal_de` / `roof_slate_de`; ribbon windows.
- **Ground & landscape**: granite/concrete curbs, native `tree_linden/birch/oak_lod1.glb` trees, alpha-masked privacy hedges, German street furniture (park benches, glass recycling container, StVO bollards, planters, post box).

## Sub-block Partition (4 disjoint GLBs, each ≤ 2.20 MiB)
Strictly partitioned by world `cx` so no building/mask straddles a sub-block:
1. `ks085_west_a` — `cx < 4628` (west multifamily/industrial/La Dolce Vita, multi-storey parking)
2. `ks085_west_b` — `4628 ≤ cx < 4790` (west-central residential/garden blocks)
3. `ks085_center_rail` — `4790 ≤ cx < 5085` (Jesus Centrum, Grillplatz park, central commercial/Outlier tower)
4. `ks085_east_business` — `cx ≥ 5085` (Unternehmenspark South commercial/garages/industrial halls)

## Cycle 1 Plan
- Build all matched LoD2/OSM buildings via `kassel_builder_kit.add_lod2_building` with 4-sided 3D windows, shopfronts, balconies, entries; flat roofs on large low industrial/commercial halls.
- Add asphalt-safe curbs, hedges, native LoD1 trees, benches, glass recycling, planters, bollards, parking bays.
- Export & verify all 4 GLBs, register atomically via `kbk.register_sector_scenes("KS-085", ..., supersedes=[])`.

## Cycle 2 Implementation (6 disjoint GLBs <= 2.20 MiB)
- `build_ks_085.py` rebuilt with full geometry generation (data tables `ks085_plan_c2.json` + `ks085_clear_map_c2.json`).
- **Partition**: `ks085_west_nw` (Dittershaeuser/La Dolce Vita/Jesus Centrum/garage), `ks085_west_sw` (Karlsbader residential), `ks085_west_s` (south residential), `ks085_west_b` (Wartekuppe), `ks085_center` (Grillplatz + central halls), `ks085_east` (Unternehmenspark).
- **Facades**: mapkit `add_building` shells (plinth/collision/roof) + `flush_faces()`, custom compact framed windows capped per block (`WIN_TARGET`) respecting CLEAR categories (`B/S/T/X/x`), own-wing `ovs` and annex `PARENT_SKIP`; attached 6x4 m annexes keys 2/22/24/60/90; balconies, stairwell bays, entries, hall doors with canopies, shopfronts + fabric awnings, fascias/roof signs, dormers, chimneys, gutters, penthouse, antenna, flat-roof HVAC/skylights.
- **Heroes**: Jesus Centrum glazed foyer/cross/parapet/skylights; La Dolce Vita timber deck + pergola + tables/chairs + planters; custom open-concrete parking garage (key 27) with 4 slabs, 44 columns, exterior ramp + piers, stair core, PARKHAUS signs, stall stripes, core collision box.
- **Streetscape**: custom `_emit_sidewalk_diy` smooth granite curb + paver ribbons with buried skirts (replaces mapkit `add_sidewalk` to satisfy curb_wavy audit), filtered lamp stations (26 m spacing), StVO signs, RM zebra decal bars (+0.018 m), bus shelters + NVV pylons, split parking bays with parked cars, furniture props with `base_y = footprint_min_ground_y - 0.06`, alpha-MASK hedges via `sc.add_hedge`, mixed native trees via `add_tree` (linden/oak/birch/conifer, 7.2 m spacing) capped to 133 total.
- **Registration**: `verify_scene(max_mib=2.20)` per block -> `kbk.register_sector_scenes` -> enrich y/rotY/groundAnchor/yawDeg + restore tree species via `ksh.register_sector_entries`.
- **Cycle 2 result**: 100% PASS audit, 139 registered entries, all physics gates 0.


## Cycle 3 Implementation (6 disjoint GLBs <= 2.20 MiB)
- **Facade depth**: custom `_emit_deep_window` (casing tunnel + 4 wall-material reveal jambs + recessed THA7 glass + mullion/transom + projecting sill) selected on `DEEP_WIN_FACES` (up to 18/block, 6 per face); native mapkit recessed `add_window_grid` (11 cm recess) on clean street faces `NATIVE_WIN_FACES` (keys 97/24/40/44/86/90/84, ~81 openings).
- **Jesus Centrum**: fixed dead-code guard — `_emit_jesus_extras` now runs in the `center` block (key 2), with `PARENT_SKIP ("2",0,1): [19.4,30.4]` hiding compact windows behind the foyer; roof sign widened to 15.0 x 2.0 m.
- **East industrial halls**: 22 raised concrete loading-dock aprons (`EAST_DOCKS`) with granite lips, steel leveler plates, rubber bumpers; 6 roof-access ladders (`EAST_LADDERS`); new canopied doors on 88/91/92; new fascias PARKHAUS SUD (84), SPEDITIONSHOF (91), UNTERNEHMENSPARK (92).
- **Street furniture**: 49 sidewalk street trees with flush `add_tree_pit_baumscheibe` pits (granite frame, dark soil, 0.04 m recess, buried granite skirt ring for slope safety); `furniture_de.add_glass_recycling_bank` (6 banks); custom `_emit_bike_racks` (9 galvanized tube racks on pads); custom `_emit_litter_bin` (9); `add_parking_meter_de` (6); 15 additional StVO signs (28 total); new west_b zebra at (4635,-2974.3) with paired signs.
- **Vegetation**: street trees add 45 native entries -> 178 total (64 linden, 58 oak, 46 birch, 10 conifer; >= 6.2 m spacing, 0 warnings); hedgerows 20 (alpha-MASK).
- **Cycle 3 result**: 100% PASS audit, 184 registered entries (6 GLBs + 178 trees), 0 road_hits/levitation/wheel_sink/curb_wavy/mask_overlaps, GLB sizes 1.860–2.161 MiB. Score 8.2/10.


## Cycle 4 Implementation (6 disjoint GLBs, 1.879-2.096 MiB)
- **Recessed windows**: `_emit_deep_window(..., light=True)` compact variant (casing collar + 4 reveal jambs + recessed THA7 glass + mullion/transom + sill quad, ~68 v/window); expanded `DEEP_WIN_FACES` + caps 52/64/72/84/58/40 per block -> ~370 deep-recessed windows across corridor-facing faces.
- **Garage**: crash rails on all deck parapets, slab strip luminaires (SpandrelPanelDE diffusers), painted P1-P4 bay numbers + directional arrows per deck, red/galv barrier arm + barrier control cabinet at north gate.
- **Rooftops**: `_emit_roof_arrays` adds solar PV arrays (SolarPanelDE, registered solid mat), mushroom vents, access hatches, satellite dishes — 16 groups on flat roofs.
- **Street extras**: `_emit_street_extras` adds 6 street-name signs (shop-sign textures) and 6 free-standing NVV timetable vitrines (FurnDE_NVV_Vitrine + AnthraciteSteel frames, grounded posts).
- **East**: 17 belt trees -> 195 native trees total (68 linden, 63 oak, 50 birch, 14 conifer); 7 fabric awnings on 88/84 commercial bays + CAFE NORD fascia.
- **Cycle 4 result**: 100% PASS audit, 201 registered entries, 0 road_hits/levitation/wheel_sink/curb_wavy/mask_overlaps. Score 8.6/10.


## Cycle 5 Implementation (6 disjoint GLBs, 1.909-2.110 MiB)
- Recessed windows extended to ~540 (DEEP_WIN_CAP 96/100/108/116/96/40, DEEP_WIN_QUOTA 8, additional camera-facing faces incl. key 2 wing0, 12, 20, 24, 44, 51, 56, 76, 86, 87, 90, 92).
- East belt furniture: extra planter at (5056,-2916) and bin at (5072,-2964); trimmed one planter/bin + east deep cap 40 to hold east at 2.110 MiB.
- Cycle 5 result: 100% PASS audit, 201 entries, 0 road_hits/levitation/wheel_sink/curb_wavy/mask_overlaps. Score 8.8/10.
