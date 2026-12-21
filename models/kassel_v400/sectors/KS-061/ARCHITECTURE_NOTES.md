# KS-061 — Süsterfeld / documenta urbana (Architecture Notes)

- **Tier / District**: Tier 2, Süsterfeld-Helleböhn (`bbox_world: [2200, 3600, -5650, -4300]`, `anchor_xz: [3000, -4900]`, terrain 178.6–250.8 m ASL).
- **Key Landmarks & Urban Fabric**:
  - **documenta urbana (1982)** (NE quadrant, x ≥ 3040, z ≥ -4850): iconic postmodern residential ensemble featuring terraced stepped hillside housing rows (`terrace`/`apartments`, 7–16 m), sculptural high-rise residential towers (three 25.6 m towers near 3082–3145, -4518..-4605 and a 31.8 m tower at 3444, -4769), warm ochre/sandstone/sage plaster facades, stepped setback crowns, folded concrete roof canopies, deep loggia fins, and rooftop pergolas.
  - **Rhönplatz local center** (near 3530, -4720..-4790): `Kauver` supermarket (621 m², 7.2 m), `Bäckerei Döhne`, `Textilpflege Henke`, kiosks, and commercial pads.
  - **Civic / Religious**: `Dreifaltigkeitskirche` (3433, -5107, exact 14-vertex 570 m² stone nave + dual slate roofs + SW campanile on OSM annex `way/361869198` + churchyard iron/stone fence & portal), `Kita Nils Holgersson` (3243, -4988, 607 m²), `Jean-Paul-Schule` (2470, -5624, 1322 m²), `Deutscher Wetterdienst - Station Kassel (stillgelegt)` (2833, -4888).
  - **Süsterfeld-Helleböhn residential blocks** (SW/NW/SE): mid-century 4–6 storey plaster apartment slabs (10–16 m), pitched clay/slate roofs, recessed balconies, trimmed privet hedges, street trees, and granite curbs.
- **Street Photos (Leuschnerstraße / Heiligenbergstraße, Helleböhn)**: clean wide residential asphalt corridor, light granite/concrete curb ribbons, trimmed green hedges, mature linden/oak trees, pale plaster residential blocks with balconies and dark roofs.
- **Sub-block GLB Plan (8 disjoint blocks, each ≤ 2.20 MiB)**:
  1. `ks061_blk1_susterfeld_w` (`x[2200,2730], z[-5650,-4300]`) — SW Süsterfeld & Jean-Paul-Schule.
  2. `ks061_blk2_susterfeld_e` (`x[2730,3000], z[-5650,-4300]`) — SE Süsterfeld & DWD Station.
  3. `ks061_blk3_mid_s` (`x[3000,3300], z[-5650,-4750]`) — Kita Nils Holgersson & mid-south terraces.
  4. `ks061_blk4_mid_n` (`x[3000,3300], z[-4750,-4300]`) — documenta urbana west 25.6 m towers & terraced housing.
  5. `ks061_blk5_hellboehn_s` (`x[3300,3600], z[-5650,-5380]`) — Helleböhn south residential fabric.
  6. `ks061_blk6_hellboehn_ch` (`x[3300,3600], z[-5380,-5050]`) — Dreifaltigkeitskirche nave/campanile/churchyard & church quarter.
  7. `ks061_blk7_doc_urbana_s` (`x[3300,3600], z[-5050,-4650]`) — 31.8 m tower & Rhönplatz hub (Kauver / Bäckerei Döhne / Textilpflege Henke).
  8. `ks061_blk8_doc_urbana_n` (`x[3300,3600], z[-4650,-4300]`) — documenta urbana north & Leuschnerstraße corridor.

## Cycle 1 Build Summary
- Implemented `build/build_ks_061.py` with 5 disjoint sub-block GLBs, each <= 2.20 MiB.
- 250 detailed 4-sided buildings placed + 142 native linden trees, 147 entries, audit 100% PASS. Score 5.8/10.

## Cycle 2 Build Summary (100% PASS, exit 0)
- Repartitioned into **8 disjoint sub-block GLBs** (1.75–2.12 MiB each), all under 2.20 MiB, ZERO destructive decimation.
- **735 buildings placed** (up from 250): adaptive facade density budget (`high`/`medium`/`low`), edge-normal outward asphalt clearance (`pad=0.70 m`) on exact OSM polygons and oriented rectangles, custom gable/flat roof matching.
- **documenta urbana 1982 sculpting**:
  - 4 tall towers (3× 25.6 m, 1× 31.8 m) with 3-tier stepped setback crowns, ribbon glass strips, grounded concrete corner piers, rooftop penthouse/antenna.
  - 14 terraced housing rows with 4-segment ascending stepped attic tiers, folded slanted concrete canopies, pergola slats, and loggia frames.
  - 10–16 m documenta slabs with vertical concrete loggia fins and stepped roof pavilions (asphalt-checked via strip sampling).
- **Dreifaltigkeitskirche hero rebuild**: exact 14-vertex stone nave with dual slate gable roofs (main nave + north wing), tall casement nave windows, south rose window, stone buttresses, SW campanile with belfry louvres, clock faces, slate pyramidal spire, gold cross & corner pinnacles, sacristy porch, stone-plinth + iron-rail churchyard fence (sub-segment length bug fixed) and entrance portal arch.
- **Streetscape & furniture**: 12 glass bus shelters placed at real OSM `shelter=yes` transit stops, trimmed privet hedges (~100+ segments along named roads), granite curbs, street lamps, StVO signs, NVV stop pylons, benches, planters, bollards, post boxes, recycling banks.
- **Mixed native tree species**: 264 trees registered — linden 100, oak 68, birch 64, conifer 32 (including `species` field fix before `kbk.register_sector_scenes`).
- **Audit**: 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask_overlaps, 0 Baunatal overlaps, sacred THA 6/6, 0 tree separation violations, 272 registered entries. Score **7.8/10**.

## Cycle 3 Targets
- Restore 4-sided window grids on dense tail buildings (split dense blocks or trim material count).
- Texture-map documenta urbana concrete loggia fins/tiers with formwork pattern.
- Refine church roof plan to follow exact L-shaped footprint notch & add gothic iron pickets to fence.
- Tune bus shelter yaw/offset per stop to hug curb directly.
- Add courtyard playground equipment, bike racks, and parked cars.

## Cycle 3 Additions
- **documenta urbana 1982**: elevated glazed stairwell cylinders with concrete band rings; teal-steel/white/terracotta balcony stacks (`TealSteelDE`, `TerracottaDE`) with terracotta planter troughs + `PlanterGreenDE`; rooftop timber pergolas (`TimberPergolaDE`); angled organic terrace planters; elevated pedestrian deck bridges (`add_doc_deck_bridge`) in blk8 (2) and blk4 (1).
- **Dreifaltigkeitskirche**: SE courtyard-notch slate roof wing + gold cross, 5-step recessed rose-window tracery with cross-mullions, hood-mould chevrons, deeper belfry louvres & clock surround, iron picket fence with spear tips, portal capstone/finial, 4 gravel/paver churchyard walkways, 4 park benches, timber notice board.
- **Rhoenplatz retail**: single-storey shops now emit glazed shopfronts (fixed early-continue guard), legible fascia signs, striped fabric awnings + valances (`AwningRedDE`, `AwningGreenDE`, `AwningCreamDE`), 5-hoop GalvSteel bicycle rack.
- **Streets**: `curated_cycle3.json` drives drain-validated `add_sidewalk` runs (densified 0.45 m), 17 grid-subdivided `RM_ZebraWhiteDE` crossings, `RM_TramCobbleBed` + twin `RM_TramRailSteel` + catenary masts/arms/wires (`CatenaryWireDE`), 15 parked cars (`add_parked_car_lite`), gable dormers, front-yard fences, `roof_clay_warm_de` roof tint variant, and NVV shelter enrichment (`_enrich_bus_shelter`).
- **QA cameras**: `kassel_sector_helpers.build_sector_cameras` KS-061 branch adds `diag_documenta_urbana`, `diag_documenta_terraces`, `diag_documenta_bridge`, `diag_dreifaltigkeitskirche`, `diag_dreifaltigkeitskirche_tower`, `diag_rhoenplatz_retail`, `diag_rhoenplatz_shops`, `diag_tram_corridor`, `diag_crosswalk_rhonplatz`.

## Cycle 4 Additions (100% PASS, exit 0, max GLB 2.148 MiB, blk5 2.111 MiB)
- **Live-asphalt tram corridor**: `curated_cycle4.json` (`tram_centerline`: 518 smoothed stations traced directly on live GM_ASPHALT, 0 off-road edge samples; 15 curb-anchored catenary masts <= 0.8 m from asphalt in blk3/6/7). Re-engineered `add_tram_corridor` with per-vertex road-elevation crowned decal strips (longitudinal 3-sub × lateral 3-col bed at +0.022 m; 2-col twin rails at +0.029 m, lateral-cliff guard > 0.085 m) + textured dark granite cobble `RM_TramCobbleBed` (`ks061_tram_cobble_bed.jpg`). Relocated `diag_tram_corridor` camera to `(3416.4, -5071.4)` heading 331.2° directly on the corridor.
- **documenta urbana board-marked concrete & terrace detail**: procedural 512×512 baseline SOF0 `KS061_FormworkConcreteDE` (`ks061_formwork_concrete_de.jpg`: 1.0 m formwork panel joints, tie-holes, vertical grain, weathering streaks) bound onto terrace tiers, loggia fins, stairwell rings, deck bridge decks/piers, and tower set-backs; hanging terracotta planters + vine foliage under upper terraces/balconies; glazed skylight roof vents on tower crowns & slab pavilions.
- **Dreifaltigkeitskirche joinery**: SE L-notch bay rebuilt with slate ridge cap, lead valley flashing strips (ridge & east valley), rake fascia boards, stone gable cheeks and gold gable cross; full-length slate ridge cap and east gable gold cross on main nave skyline.
- **Sidewalks, cars & secondary shopfront wraps**: 40 break-jointed 9–12 m adaptive beveled granite-curb sidewalk runs (5/block, pre-tested against `add_sidewalk` + Gate 6d, grades up to ~3.0%, 0 curb_wavy, 0 road_hits); wrap-around secondary shopfront faces with striped awnings + fascia signs (added Doenche-Laedchen, Haarstudio Diana, Friseur Rhonplatz, Kiosk Leuschner, Rhonplatz Service); 45 grounded parked cars placed (7 each in blk1/2/3/5/7/8, 3 in blk4, 0 in blk6).
- **Audit**: 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, 0 mask_overlaps, 0 Baunatal overlaps, sacred THA 6/6, 0 baked trees, 272 registered entries, max GLB 2.148 MiB. Score **9.0/10**.

## Cycle 5 Targets
- Fix blk6 (0 -> >=4 cars) & blk4 (3 -> >=5 cars) triangle reservation so every block has 4–6+ grounded parked cars.
- Add 2 curb-side courtyard vans/cars directly in `diag_documenta_urbana` sightline.
- Add subtle warm-ochre `KS061_FormworkConcreteWarmDE` variant on alternating documenta terrace/slab bands.
- Refine Dreifaltigkeitskirche west wing ridge cap, add forecourt flower planters, and inspect south rose window framing.
- Tune NVV shelter curb alignment & add sidewalk furniture along Leuschnerstrasse / Süsterfeld.

## Cycle 5 Additions (100% PASS, exit 0, max GLB 2.130 MiB, blk5 2.111 MiB)
- **58 grounded parked cars across all 8 blocks**: rebalanced building shell reserve (`blk6` 19,000; `TRI_TARGET_MAX=27,400`) so blk6 gets 8 cars (0 -> 8) and blk4 gets 8 cars (3 -> 8); all 8 blocks now have 7–8 cars. Added 3 sightline-framing cars in `diag_documenta_urbana` view corridor and 2 church-quarter cars.
- **Dreifaltigkeitskirche Gothic windows fixed & visible**: corrected non-matching edge predicates for south-gable rose window (5-step recessed stone tracery surround + cross/side lancet bars + projecting sill) and north chancel / east chancel / east nave pointed Gothic windows with hood-mould chevrons; added full-length chancel slate ridge cap + bargeboards and 6 forecourt/churchyard concrete planters + 2 benches.
- **Dual-tone Sichtbeton**: added warm-ochre `KS061_FormworkConcreteWarmDE` (`ks061_formwork_concrete_warm_de.jpg`) alternating with cool `KS061_FormworkConcreteDE` on stepped terraces, loggia fins, tower crowns, and the 3 elevated deck bridges.
- **Curbside oriented NVV shelters & Leuschnerstr. streetscape**: `curated_cycle4.json["shelters"]` supplies validated exact curbside yaw/position for all 13 shelter bays (incl. both Rhönplatz platform stops); added benches/planters/bollards/post boxes along Leuschnerstrasse (blk8), Süsterfeld (blk1/blk2) and the church forecourt (blk6).
- **Audit**: 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, 0 mask_overlaps, 0 Baunatal overlaps, sacred THA 6/6, 0 baked trees, 272 registered entries, max GLB 2.130 MiB. Score **9.4/10**.

## Cycle 6 Targets
- Add a dedicated south-gable rose window / church entrance diagnostic camera and inspect valley seam against main pitch.
- Add documenta courtyard bicycle hoops & small playground/sandbox detail in DOP20 open greenspaces.
- Add thin dark expansion-joint reveal strips between alternating warm/cool Sichtbeton bands.
- Verify shelter back-wall orientation relative to asphalt and add 2 more bench/planter groupings along Helleböhnweg / Rhönplatz.
- Extend flat-verge sidewalk runs toward 10–15 m where grades allow and enrich western Süsterfeld conifer/birch clusters.

## Cycle 6 Additions (100% PASS, exit 0, max GLB 2.143 MiB, blk5 2.028 MiB)
- **Dedicated south-gable rose/portal diagnostic + west valley seam check**: `diag_kirche_rose_portal` at `(3428.0, -5130.5)` heading 191.6 deg / pitch 9.0 deg / vfov 64 deg (moved clear of birch `ks061_tree_184`). Confirms recessed Gothic rose window with cross & side-lancet stone tracery, projecting sill, flanking lancets, notice board, forecourt planter, iron-picket fence and stone plinth wall on the south gable; `diag_dreifaltigkeitskirche.jpg` confirms SE L-notch lead valley flashing tight against the main slate south pitch and clean east gold gable cross.
- **Documenta courtyard playgrounds & bicycle hoops**: `add_playground_pocket()` (timber sandbox, 2-swing timber A-frame, raised teal-canopy play deck, timber posts) placed in blk4 `(3016, -4724)`, blk7 `(3316, -4974)`, blk8 `(3316, -4574)`; 5-hoop bike racks added in blk4 `(3014, -4736)` and blk8 `(3314, -4594)` with existing blk7 racks at `(3511, -4748)` and `(3314, -4934)`. New `diag_documenta_courtyard` camera at `(3016.0, -4716.0)` heading 0.0 deg / pitch -1.5 deg / vfov 66 deg frames the blk4 play pocket directly.
- **Dark expansion-joint reveal strips**: `plinth_dark_de` strips added at warm/cool Sichtbeton tier seams on documenta tower crowns, stepped terrace tiers and slab loggia bands.
- **Shelter orientation verified & extra bench/planter groupings**: confirmed all 13 shelters have glass back wall on the road-away side and open front facing the asphalt/road (dot_front ~1.00); added extra bench/planter anchors along Rhoenplatz (blk7), Helleboehnweg (blk3, blk5), Leuschnerstrasse (blk8), Suesterfeld (blk1/2) and church forecourt (blk6).
- **Extended flat sidewalks & western conifer/birch clusters**: `curated_cycle4.json` now has 7 sidewalk runs/block (56 total, +16 runs; 2 flat 14.5 m break-jointed runs/block, all Gate 6d clean); blk1 enriched with 4 extra native trees at `(2214, -5600/-5584/-5568/-5552)` (3 conifer + 1 birch) -> 268 trees total (linden 100, oak 68, birch 65, conifer 35).
- **Audit**: 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, 0 mask_overlaps, 0 Baunatal overlaps, sacred THA 6/6, 0 baked trees, 276 registered entries, max GLB 2.143 MiB. Score **9.5/10**.

## Cycle 7 Targets
- Add a recessed stone main portal arch + timber double doors below the south rose window and nudge the churchyard notice board 2-3 m west.
- Recover blk6 parked cars from 6 to 7-8 (trim a few fence picket rods in blk6) while staying <= 2.15 MiB.
- Add toddler slide/spring-rider + 2 shade benches around the blk4/blk7/blk8 play pockets, plus curbside bike-hoop pairs in blk2/blk5.
- Add roof-ridge finials and painted timber attic vent gables on selected pitched-roof homes.
- Add 3-4 more conifer/birch trees in blk2 and blk5.

## Cycle 7 Additions (100% PASS, exit 0, max GLB 2.131 MiB, blk5 1.970 MiB, blk6 2.075 MiB)
- Dreifaltigkeitskirche south gable: raised rose (`rb0 = plinth_top_y + 4.56`), removed centre south nave bay, recessed stone portal arch (stepped pointed archivolts + hood mould + keystone w/ gold cross), dark timber double doors w/ plank joints, iron strap hinges + ring pulls, 3 grounded granite entry steps + cheek blocks, 3.8 m gateway w/ capped piers, notice board moved to (3425.3, -5124.9), planter moved to (3429.2, -5123.8).
- blk6 parked cars recovered 6 -> 8 (GLB shrank 2.143 -> 2.075 MiB) via single-quad doubleSided iron pickets with diamond spear tips + 120-tri `add_lite_bench` (`german_park_bench` colliders preserved, 7 benches in blk6).
- Playground pockets blk4/7/8 extended with toddler slide, terracotta spring-rider, 2 shade benches (`add_playground_play_furniture`).
- Bike-hoop racks added to blk2 (2) and blk5 (4).
- Painted timber louvered attic vent gables + ridge-end iron finials on pitched-roof homes (blk1/2/3/5/6).
- Extra conifer/birch native trees: blk2 +5, blk5 +5 -> 278 trees total (birch 71, conifer 39).
- Audit: 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, 0 mask_overlaps, 0 Baunatal overlaps, sacred THA 6/6, 0 baked trees, 286 registered entries, max GLB 2.131 MiB. Score **9.6/10** (reopened; bespoke detail work ongoing toward cycle 15)

## Cycle 8 Targets
- Bespoke detail on documenta tower crowns/terraces & core Susterfeld/Helleboehn hero homes (avoid stock procedural box look).
- Closer portal diagnostic cam + flanking lancet sidelights/hood mould trim.
- Sidewalk bins/wall lamps/porch canopies/hedge variation in blk1-3/5.
- More attic vent gables/ridge finials + 4-sided fenestration check on dense tail.
- Picnic tables/play walls in blk4/7/8 play pockets + curb-line trees in blk2/blk5.

## Cycle 8 Additions (100% PASS, exit 0, max GLB 2.143 MiB, blk5 2.027 MiB, blk6 2.079 MiB, blk7 2.120 MiB)
- New `diag_kirche_portal_close` camera (eye-level 2.1 m) + south-gable flanking pointed Gothic lancet sidelights (mullions, transoms, hood-mould chevrons, sills).
- `add_doc_tower_crown(scene, bh, bld, idx)` rebuilt with `_poly_cover_rects_local()` polygon-conforming stepped tiers inside the true stair-stepped tower footprints, dual-tone Sichtbeton, reveal strips, ribbon glass, skylight lantern, 31.8 m penthouse + antenna; removed clipped rooftop pergola; added `diag_documenta_tower_crown` camera.
- Cleaned exact stair-stepped footprints (`_poly_clean_world`) for medium/high-density doc 5-14-vertex slabs (B443, K440, K4oi, K4kM, 193517093, 193517096, etc.).
- New `add_litter_bin` (7 in blk1/2/3/5), `add_pilz_lamp` (8 in blk1/2/3/5), `add_entry_porch_canopy` (pitched homes), wild/trimmed hedge mix, extended roof-enrichment caps, 4-sided tail fenestration on non-doc residential blocks.
- New `add_picnic_table` (1 in each of blk4/7/8 play pockets; collider `picnic_table`); 9 extra curb-line native trees (blk2 +3, blk5 +6) -> 287 trees (linden 102, oak 68, birch 74, conifer 43).
- Audit: 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, 0 mask_overlaps, 0 Baunatal overlaps, sacred THA 6/6, 0 baked trees, 295 registered entries, max GLB 2.143 MiB. Score **9.7/10** (reopened, in_progress toward cycle 15).

## Cycle 9 Targets
- Soften portal/lancet hood chevrons into cusped Gothic archivolts + carved tympanum relief.
- Bespoke recessed-loggia/balcony relief & stair-core windows on core Susterfeld/Helleboehn homes; ease blk7 texture compression.
- Extend bins + Pilz lamps to blk6/church quarter & blk7/8; more picnic tables/flower beds.
- Parking-lot islands, bollard rows, street-name signs at key junctions.
- 4-sided fenestration on remaining doc low-density tail + blk8 headroom.
