# KS-086 — Oberzwehren Gewerbe Süd / Hügelweg (Tier 3)

- **bbox_world**: `[3550, 4450, -2150, -1650]`, `anchor_xz`: `[4000, -1900]`, terrain `169.9–197.7 m` (rolling slope ~28 m relief).
- **Features**: Oberzwehren Gewerbe, Am Goldbach, Wintertalstraße/Oberzwehrener Straße; strict z <= -1650 (clear of Baunatal).
- **Ground truth**: 200 raw matched LoD2/OSM polygons → 98 unique building cores (med ~5 m, max ~14.8 m); 1 named OSM building: Verein für Deutsche Schäferhunde (SV) e.V. OG Kassel at `[4002.6, -1824.3]`.
- **Visual observations**:
  - DOP20 aerial: A49 Autobahn corridor cutting diagonally through sector, Gewerbe halls in NW/center, Goldbach green stream valley / LSG in SW/SE (`commons_01..05`), apartment/residential blocks in north/west.
  - Panoramax street refs: mixed commercial sheds, beige/grey plaster & brick industrial offices/warehouses, asphalt service yards, trimmed hedges, scattered mature trees along Oberzwehrener Str./Am Keisberg.
  - Commons refs: Goldbach spring basin (mossy), wooded riparian valley / LSG; photo headings in `sv_camera_truth.json` are `toward_sector_center` (point uphill, not along Goldbach), so verify valley geometry with custom QA cameras.
- **Sub-block split (6 disjoint GLBs, <= 2.20 MiB actual / 2.50 MiB T3 limit)**:
  1. `ks086_a_nw_richtweg` `[3550..3700, -1805..-1650]` — NW Richtweg & Odenbergstrasse residential/commercial (24 buildings)
  2. `ks086_b_west_oberzwehren` `[3550..3700, -1935..-1805]` — West Oberzwehrener Strasse (22 buildings)
  3. `ks086_c_sw_huegelweg` `[3550..3700, -2150..-1935]` — SW Huegelweg & Felsburgstrasse (17 buildings)
  4. `ks086_d_ne_gewerbe` `[3700..4450, -1845..-1650]` — NE Gewerbe & SV Schaeferhunde hero halls/annexes (13 cores)
  5. `ks086_e_a49_goldbach_mitte` `[3700..4450, -2020..-1845]` — A49 & Goldbach Valley Mid (3 buildings, corridor)
  6. `ks086_f_se_huegelweg_sued` `[3700..4450, -2150..-2020]` — SE Gewerbe Sued & Goldbach LSG (17 buildings, spring basin)
- **Cycle 2 strategy**:
  - Corrugated metal industrial halls + brick/plaster office annexes, cantilevered loading-dock canopies/roll-up doors, rooftop skylights/HVAC/vents, yard granite curbs, painted parking bays + parked cars, commercial fascia signboards (`make_shop_sign_tex`).
  - Street-facing residential deep 3D recessed windows (`add_window_grid`), entry doors, chimneys, front-yard privet/wild hedges (budget-capped per block; rest compact windows).
  - Continuous Goldbach LSG belt across D/E/F: water ribbon (`GoldbachWater086`), gravel banks, grass buffers, footpath (`GoldbachTrail086`), alphaMode=MASK bank shrubs (1.75 m asphalt margin check), mixed native bank trees, mossy spring basin at `(3837.5,-2036.0)`.
  - A49 embankment treeline via native `tree_*_lod1.glb` entries (`>= 7.2 m` spacing, 0 GLB tris).
  - Site-specific furniture: 5 bus shelters + 3 NVV pylons, 13 FSB StVO signs, benches (incl. OSM at `(3620.7,-2134.9)`), 5 hex planters, 2 post boxes, 1 bollard, glass recycling bank `(3718,-2035)`, 5 guardrails, road-edge-sampled lamp rows.
  - Native tree species restored on registration (linden 103, oak 99, birch 86, conifer 32 = 320 trees total).
- **Cycle 2 audit**: 6/6 GLBs PASS, sizes 1.227–2.185 MiB, 201,017 verts / 100,496 tris; `road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0`; registration 326 entries; global `mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0, cyrillic=False`. Score 6.8/10.

- **Cycle 3 split (8 disjoint GLBs, all <= 2.20 MiB actual / 2.50 MiB T3 limit)**:
  1. `ks086_a_nw_richtweg` `[3550..3610, -1820..-1650]` — NW Richtweg/Odenbergstrasse residential (21 buildings)
  2. `ks086_b_west_odenberg` `[3610..3700, -1820..-1650]` — West Odenbergstrasse & Mitte (22 buildings)
  3. `ks086_c_sw_felsburg` `[3550..3610, -1970..-1820]` — SW Felsburgstrasse (9 buildings)
  4. `ks086_g_west_mitte` `[3610..3700, -1970..-1820]` — West Mitte Oberzwehren (18 buildings)
  5. `ks086_h_ws_huegelweg` `[3550..3700, -2150..-1970]` — SW Huegelweg & Oberzwehrener Str (16 buildings)
  6. `ks086_d_ne_gewerbe` `[3700..4450, -1845..-1650]` — NE Gewerbe & SV Schaeferhunde hero halls/annexes (14 cores)
  7. `ks086_e_a49_goldbach_mitte` `[3700..4450, -2061..-1845]` — A49 & Goldbach Valley Mid (8 buildings + E corridor + spring basin + E yard)
  8. `ks086_f_se_gewerbe_sued` `[3700..4450, -2150..-2061]` — SE Gewerbe Sued & Goldbach LSG (12 buildings + F corridor + F yard)
- **Cycle 3 strategy**:
  - Reclaimed 24 small residential/garage LoD2 sub-hulls (hull_world polygons for multi-hull LoD2 + SAT-clear extras) -> 120 building cores (96 -> 120, +22 delta, skipped=0); stale Cycle-2 GLBs (`b_west_oberzwehren`, `c_sw_huegelweg`, `f_se_huegelweg_sued`) moved to `/tmp/ks086_cycle2_glbs_backup/`.
  - Goldbach canopy: `GOLDBACH_E` extended via `(3830,-2036)->(3838.5,-2050)->(3847.6,-2061)`, `GOLDBACH_F` from `(3847.6,-2061)` to `(3878,-2146)`; foliage step 1.45 m, prob 0.88, 1–2 layers/station, heights 1.45–2.85 m, hw 1.25–1.95 m, 2 cross cards + 55% third crown card; native bank trees step 2.6 m, prob 0.96–0.98, 5 offset candidates, 10-species cycle, min_sep 7.2 m, r_asph 1.35. Spring basin at `(3834.0,-2039.5)`; E wild hedge west-bank `(3825.8,-2027)->(3837.2,-2044)`; F wild hedges `seed 72/74/75`.
  - Builder FSB sampler upgraded to audit-identical 8 padded tiles (`FULL_TILES`, `roi=None`, `cell_size=8.0`) so `sc.is_asphalt()` and `ground_y()` match audit across all edge tiles (fixed E road_hits=42 and basin clearance).
  - Industrial yard complexes on E/F sightlines: corr03 & junc01 parking bays, ribbed ISO containers (`ContainerBlue086`/`Red086`/`Green086`), parked semi-trailers (tandem axles + landing gear), commercial pylon totems (`LANDHANDEL NORD`, `KASSEL LOGISTIK LAGER`, `AM GOLDBACH DEPOT`, `GEWERBE SUED LKW`, `AM ESELSGRABEN DEPOT`), `_add_yard_curb` segmented to <=2.2 m following terrain, 3 parked vans with `base_y_override`.
  - Deep windows: residential blocks `max_deep=20, max_entry=10, max_chimney=24, max_hedge=4`; D `10/7`; E `2/2`; F `7/5/12/4`; added `raffstore_burgundy` roller-shutter style on ~24% residential windows. Added bike racks (`_add_bike_rack`), litter bins (`_add_litter_bin`), benches along Hügelweg/Felsburg/Eselsgraben/Goldbach trail.
  - Avoided open-yard `add_stvo_sign` calls where mapkit mounting clamps float (double-offset anchor_y bug in props.py); kept only enclosed/transit-supported StVO signs.
- **Cycle 3 audit**: 8/8 GLBs PASS, sizes 1.399–2.186 MiB, 285,836 verts; `road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0` all GLBs; registration 354 entries (8 GLBs + 346 native trees: linden 120, oak 111, birch 83, conifer 32); global `entries=23781, masks=18269, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0, cyrillic=False`. Score 7.8/10.

- **Cycle 4 split (9 disjoint GLBs, every GLB <= 2.12 MiB enforced via `max_mib=2.12`)**:
  1. `ks086_a_nw_richtweg` `[3550..3610, -1820..-1650]` — 21 buildings (2.0616 MiB)
  2. `ks086_b_west_odenberg` `[3610..3700, -1820..-1650]` — 22 buildings (1.9446 MiB)
  3. `ks086_c_sw_felsburg` `[3550..3610, -1970..-1820]` — 9 buildings (1.3091 MiB)
  4. `ks086_g_west_mitte` `[3610..3700, -1970..-1820]` — 18 buildings (2.0722 MiB)
  5. `ks086_h_ws_huegelweg` `[3550..3700, -2150..-1970]` — 16 buildings (2.1121 MiB)
  6. `ks086_d_ne_gewerbe` `[3700..4450, -1845..-1650]` — 14 cores + D corr03 foreground yard (2.0926 MiB)
  7. `ks086_e_a49_goldbach_mitte` `[3700..4450, -2061..-1845]` — 8 buildings + A49 + Goldbach mid + spring (1.8568 MiB)
  8. `ks086_i_goldbach_sw_sued` `[3700..3920, -2150..-2061]` — NEW split from old F: 12 residential buildings + Goldbach F corridor + footbridge (2.0734 MiB)
  9. `ks086_f_se_gewerbe_sued` `[3920..4450, -2150..-2061]` — East Gewerbe yard above junc01, 0 GT buildings (0.7680 MiB)
- **Cycle 4 strategy**:
  - SE block split along x=3920 (no building crosses) so every GLB sits under the 2.12 MiB target; `build_and_verify(..., max_mib=2.12)` forces automatic texture re-budgeting on tight residential blocks.
  - Secondary residential facades: `_emit_framed_windows_mid` (recessed glass + 4 wall-colored reveal jambs + 3D frame bars + center mullion + projecting sill), `_add_garage_door` (GarageDoorSteelDE panel + seams + trim + side door), `_add_dormer` (pitched gable dormer with glazed front, cheeks, mini roof), and varied roof tones (tinted 256px `roof_clay_rust/ochre/umber_de` presets + solid `RoofClayDark086/Ochre086/RoofClayBrown086/RoofSlateDark086`).
  - Goldbach LSG: `_emit_shrub_cluster`/`_add_wild_shrub_row` (5 small multi-angled cards per curved cluster, 2.15 m station step), `_add_goldbach_stones` (43 mossy boulders), `_add_footbridge` (F at `(3852.3,-2078.4)`, E at `(3796.6,-1982.8)`), `_add_timber_rail` along both banks, 353 native trees. No opaque water quads over any live FSB COVER_WATER cell (301 cells all in D NE pond, far-west sliver, SE pond).
  - Industrial yards: D/E corr03 containers/vans/bays/fences/masts/pallets at `x=4368..4401, z=-1806..-1846` (broadside obox yaw -26.42); F east junc01 upper-terrace containers/trailer/vans/bays/fences/masts/pallets at `x=4256..4317, z=-2103..-2112` (broadside obox yaw 39.82, car yaw -39.82); lower-terrace hidden props removed.
  - `_add_stvo_grounded`: custom single-component grounded StVO sign (post buried 0.28 m below min footprint ground, plate/back/rim/clamps) replaces mapkit's floating clamps; 17 grounded signs across 7 GLBs.
  - `_add_sidewalk_runs` + `_emit_sidewalk_diy`: 20 granite curb+paver runs (17 cm curb + 2.0 m pavers, terrain-band smoothed, strictly off asphalt/buildings) along Richtweg, Odenbergstrasse, Altenburgstrasse, Oberzwehrener Strasse, Felsburgstrasse, Hinter der Bruecke, Am Eselsgraben. Uses `granite_de` curb instead of `BordsteinGranitDE` to pass curb_wavy=0 on 2–6% grades.
- **Cycle 4 audit**: 9/9 GLBs PASS, sizes 0.768–2.112 MiB (all <= 2.12 target; 315,501 verts total); `road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0` all GLBs; registration 362 entries (9 GLBs + 353 trees: oak 117, linden 113, birch 90, conifer 33); global `entries=30076, masks=19887, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0, cyrillic=false`. Score 8.5/10.

- **Cycle 5 (2026-12-19) — 9 GLBs, max 2.0752 MiB, 348,815 verts; all `<= 2.08 MiB` via local compaction cascade (op 320..160px).**
  - New in C5: branded procedural container/trailer textures (`ContainerBlueDE/RedDE/OchreDE`, `TrailerSideDE`, `TrailerRearDoor086`, `DockRubber086`, `YardStripeYellow086`, `PalletTopDE`), 3 RGB-tinted alpha-mask leaf variants (`BotanicalLeafOliveDE/SageDE/WarmDE`, 128px RGBA PNGs).
  - `COVER_WATER` guard: `_load_cover_tile/_is_water/_near_water` decode FSB `cov==17` (250x250 grid, 2m cells) for tiles 407/408-395/396; all new Goldbach belt quads/stones/reeds/shrubs/spring basin and f_se placements skip live water cells (0 opaque overlaps).
  - d_ne/e_mid halls: widened dock canopies, 3-seam `GarageDoorSteelDE` roll-ups, rubber bumpers, leveler lips, yellow hazard jambs/fascia; north-light monitors (non-emissive `SpandrelPanelDE`) + HVAC fan discs + galvanized duct runs; PIL business fascia signs >=160 m2. Budget kept <=2.08 by trimming D bay cars 4->2, corr03 vans 2->1, canopy outrigger loops, container ribs/roof ribs.
  - f_se (0.768 -> 1.583 MiB): 3 synthetic collider buildings — 16x9 m depot `fse_depot` at (4304,-2136) yaw 39.9, 10x7 m `east_ws` at (4364,-2143), 4x2.2 m `gate_cabin` at (4270,-2088.8); 2 new branded containers (4250.5,-2125.5 & 4281.5,-2130.5 height 2.82), 3 new vans (4289,-2122 / 4285,-2138 / 4344,-2136), junc01 foreground planters/bench/bins/StVO signs/2 lamps/2 curbs.
  - diag_corridor_02: 4 right-shoulder Leitpfosten (`_add_delineator`, buried 0.30 m), 3 grounded StVO signs facing camera, LED lamp at (3798,-1773), granite shoulder curb. b_west sidewalk switched to side=+1 (1 run). Dormers now support hip roofs & road-visible slope on end-gables with fascia/eave returns; side-faced framed mid windows added (`max_side_win`).
  - Goldbach: 10-12 facet irregular mossy boulders (`_add_irregular_boulder`), 5-tone shrub clusters (5-7 cards), `_add_bank_reeds` (49 clumps D/E/F).
  - Audit: 9/9 PASS, road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; registration 362 entries (9 GLBs + 353 native trees: oak 122, linden 108, birch 91, conifer 32); global entries=36,316, masks=20,422, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0, cyrillic=false. Honest score 8.9/10.

- **Cycle 6 (2026-12-20) — 9 GLBs, max 2.0793 MiB, 358,479 verts / 179,146 tris; all audit gates PASS.**
  - Mirroring fix: `_add_stvo_grounded` & new `_add_direction_board` now use local viewer-right `(-fy, fx)` so all grounded StVO plates and the new Wegweiser read left-to-right.
  - New helpers: `_add_direction_board` (3.3x2.0 m blue double-post board, `DirSignKasselDE` 384x224 baseline JPEG, collision box), `_add_horiz_wheel` (horizontal-axle tire+rim discs for trailers), `_add_forklift` (yellow body, counterweight, guard, mast, forks, beacon, 4 wheels), `_add_roof_parapet_trim` (GalvSteelDE parapet coping + concrete base band), `_add_dock_number` (yellow TOR 1/2 stencils), `_add_spring_boulders` (8 primary + companion 12/10-seg rocks around spring basin).
  - Branding: livery textures regenerated (`ks086c6_Container*.jpg`, `ks086c6_TrailerSideDE.jpg`) with auto-fit text; d_ne removed 2 hidden SV-bay cars -> container/trailer textures compact at 384x168 (not 192x84); leaf tone PNGs now 256px binary-alpha quantized (`ks086_leaf2_*`, 13 KiB each).
  - Corridor_02 (d_ne): blue direction board (3809.53,-1771.97), left 30-zone sign (3789.47,-1802.17), left guardrail (3783.68,-1796.58)->(3791.17,-1805.96), right guardrail (3804.18,-1769.26)->(3809.39,-1775.33), 10 delineators (near-right/far-side/far-left), extended curb -> (3803.4,-1779.6).
  - f_se: depot wall `plaster_grey_de`, parapet trim on depot/east_ws/gate cabin, `TOR 1`/`TOR 2` stencils, blue fascia (14,66,142) 0.94 m, 2nd box trailer (4345,-2143), forklift (4316,-2122), pallets (4314,-2125)/(4288,-2132), upper-terrace StVO signs moved to (4256,-2098.5)/(4304,-2095), 5 far-east native trees (4378,-2132)...(4405,-2138).
  - Sidewalks: slope gate 0.046 m/m, curvature 0.075 -> b_west 3 runs (Odenberg + Rengershaeuser side -1), c_sw 2 runs (Altenburg both sides), a_nw 3, e_mid 6, h_ws 3 (h_ws GLB dropped 1.921 -> 1.844 MiB). c_sw Felsburg bay 2 parked cars via `car_styles` lean path. Dormer budget +2 on west residential blocks.
  - Audit: 9/9 PASS, 367 entries (9 GLBs + 358 native trees: oak 124, linden 110, birch 92, conifer 32), global entries=39,594, masks=20,447, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0, cyrillic=False. Honest score 9.2/10.


- **Cycle 7 (2026-12-20) — 9 GLBs, max 2.0799 MiB, 354,511 verts / 177,232 tris; all audit gates PASS (0 errors/warnings).**
  - Aspect-true signage: new `_ks086_sign_tex` (PIL baseline SOF0, pixel aspect = board aspect, balanced 2-line wrap option) used by `_add_fascia_sign` (capped at 7:1; depot 6.58x0.94 -> 512x73), `_add_commercial_pylon` (2.52x1.37 -> 256x137 wrapped, both faces emitted in local outward×up viewer-right so each side reads L->R), and `_add_dock_number` (192 px).
  - f_se depot NW apron: `_add_depot_apron` emits 96 terrain-following quads (6 concrete rows to 3.32 m + 2 compacted-gravel rows to 4.82 m) on depot face "0", 3 yellow bay divider lines + front stop line (`YardStripeYellow086`), segmented granite outer curb; all vertices validated off asphalt/water/buildings.
  - Roofs: dormer defaults 1.62x0.98 m (hip 1.32x0.88 m), new `_add_skylight` (GalvSteelDE frame + non-emissive `SpandrelPanelDE` 2x2 pane + mullion cross on exact roof slope plane, hip trapezoid clearance check); wired to a_nw/b_west/g_west/h_ws (`max_skylight` 7/9/8/9).
  - Sidewalk fix: `_emit_sidewalk_diy` paver strip now slopes from curb top down to smoothed `y_out` (up to 24 cm cross-fall) with buried skirt; station step 1.55 -> 1.85 m, `min_run_pts` 7 -> 6; a_nw 4 runs, b_west 4, c_sw 2, g_west 4, h_ws 3, d_ne 2, e_mid 6, i_sw 3.
  - Budget trims: a_nw hedge 4->3; d_ne stones 7->6, reeds 9->7, wheel segs 14->12; e_mid stones 16->14, reeds 22->18, chimney 3->2, spring boulders 8 primary 11-seg; i_sw bay1 lean 2-car path.
  - Sizes (MiB): a_nw 2.0488, b_west 2.0114, c_sw 1.5662, d_ne 2.0525, e_mid 2.0452, f_se 1.6193, g_west 2.0294, h_ws 1.8357, i_goldbach_sw 2.0799. Audit 9/9 PASS, road_hits=0 levitation=0 wheel_sink=0 curb_wavy=0; 367 entries (9 GLBs + 358 trees: oak 124, linden 110, birch 92, conifer 32); global entries=41,789, masks=20,577, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0, cyrillic=False. Honest score 9.4/10.
