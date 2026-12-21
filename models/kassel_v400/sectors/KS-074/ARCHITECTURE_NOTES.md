# KS-074 — Jungfernkopf Nord / Am Kirschrain (Tier 3)

## Geography & Terrain
- `bbox_world`: `[2600, 4200, -10700, -10100]` (1600m E-W × 600m N-S), anchor `[3400, -10400]`.
- Significant hillside: terrain ranges from ~273.8m in the north (Jungfernkopf ridge, Z near -10100) down to ~207.4m in the south/southeast toward Geilebachtal / Erlenloch valley.
- Northern & central band: suburban residential neighborhood (Am Kirschrain, Goldsternweg, Fingerhutweg, Kornblumenweg, Emdener Straße).
- Southern band (Z ~ -10500..-10700, Erlenloch / Geilebachtal): steep green slope, allotment gardens, tree belts, quiet valley edge.

## Visual Reference Observations (aerial_dop20 + street_refs)
- `commons_03` (Goldsternweg): Quiet residential collector street with concrete curb/sidewalk, detached 1–2 story plastered houses with pitched clay/slate roofs, green privet hedges, street trees, H-stop pole.
- `commons_04` (Am Kirschrain): Curved neighborhood street, concrete sidewalk/curb, trimmed hedges, detached houses with pitched roofs & roof windows, street tree (pine/linden).
- `commons_07` (Kornblumenweg): Open green lawns, mature street trees, sidewalks, detached houses.
- `commons_08` (Emdener Straße): Road descending toward Vellmar-West valley with open meadow slope, bus stop pole & bench, perimeter vegetation.
- `aerial_dop20`: Strong neighborhood fabric of detached & semi-detached single/two-family homes (mostly 1–3 stories, 6–12m tall per LoD2; 180 LoD2 buildings + ~1079 OSM structures including garages/garden sheds), curving residential roads with dead-end / loop steeper contours, allotment garden clusters in Erlenloch (south), dense tree canopy along slopes and private gardens.

## Architectural Palette & Details
- Walls: `plaster_cream_de`, `plaster_warm_de`, `plaster_grey_de`, occasional `brick_red_de` / `brick_sand_de`.
- Roofs: predominantly `roof_clay_de` (terracotta) and `roof_slate_de` (dark grey/slate), occasional `roof_metal_de`.
- Heights: LoD2 median 4.4m (1–2 floors incl. garages/sheds), tall residential up to 10–12m (3–4 floors near northern edge).
- Details: 3D recessed windows on all 4 facades, balconies on multi-family blocks, hedges (`alphaMode=MASK`), native LoD1 trees along gardens/valley, street lamps, StVO signs, bus stop pylons (`furniture_de.add_nvv_stop_pylon`), benches, curbs & sidewalks conforming to live `.fsb` terrain.
- Key named OSM landmarks in sector: Bürgerhaus Vellmar-West, Seniorenzentrum Jungfernkopf, Kinderkrippe Vellmar-West, Schwälmer Brotladen + local shops (tegut, PENNY, etc.).

## Cycle 1 Build Summary & Architecture
- 4 disjoint quadrant GLBs (`ks074_nw_slope_valley`, `ks074_ne_am_kirschrain`, `ks074_sw_goldsternweg`, `ks074_se_rheinstahlring`), 2.00–2.13 MiB each, 14.6–15.6k tris each.
- Lightweight `MapScene.add_building` shells (4–26-pt footprints shrunk strictly clear of GM_ASPHALT) + 4-tri proud-frame `THA7WindowAtlasDE` window quads + simple shopfront glazing/sign fascia textures (`Buergerhaus`, `Seniorenzentrum`, `Schwaelmer Brotladen`, `tegut`, `PENNY`, `Vellmarkt`, `Kinderkrippe`, `Casa Optica`, `Salon Fuhrmann`, `Getraenkemarkt`, `Pluecker`).
- Hero footprints: Bürgerhaus (full 26-pt polygon, flat 3-floor 11.4m, warm plaster); Seniorenzentrum (18-pt shrunk flat 3-floor 10.7m, red brick); tegut 18-pt retail hall (5.2m), PENNY 12-pt (5.6m), Rheinstahlring retail gabled 4-floor blocks (16.3m), NE/SE apartment towers 19.4–28.7m flat roofs.
- Finalizer converts WhiteStripeDE→RM_WhiteStripeDE, prunes asphalt-intruding opaque faces, drops floating non-attached subcomponents, trims/drops collision boxes straddling asphalt (tegut concave OBB trimmed).
- 3 verified gentle-slope granite curb ribbons, 4–16 lamps, 1–2 NVV pylons + bus shelter (NE/SW/SE), 1 bench/planter/post box, 2 grounded StVO signs, 1 privet hedge and 26–36 native `tree_*_lod1.glb` trees per block.
- Known gaps for Cycle 2: only 362/895 candidate buildings placed; flat 2-quad windows; few sidewalks/hedges/furniture; NE/SE sparse vs DOP20.

## Cycle 2 Build Summary & Architecture (FINAL 100% PASS)
- **8 strictly disjoint sub-block GLBs** (Cuts at x=3120/3520/3820, z=-10350/-10310/-10320/-10420, 0.04 m mask gutters; all 1.805–2.184 MiB, <= 2.20 MiB target):
  - `ks074_0_nw_kiefern_valley` (108 blds, 2.184 MiB) — NW Kieferweg hillside + valley canopy (60 trees, 320 m sidewalk)
  - `ks074_1_nw_retail_brotladen` (114 blds, 1.834 MiB) — Schwälmer Brotladen, tegut/PENNY retail cluster, 38 zebra bars, 19 signs
  - `ks074_2_goldstern_west` (111 blds, 2.100 MiB) — Goldsternweg west, 54 trees, 320 m sidewalk
  - `ks074_3_seniorenzentrum_goldsternweg` (108 blds, 1.820 MiB) — Seniorenzentrum Jungfernkopf, 5 pylons, 3 shelters
  - `ks074_4_emdener_towers_kinderkrippe` (112 blds, 1.872 MiB) — Emdener Str. towers + Kinderkrippe, 1 luxury vitrine shelter
  - `ks074_5_am_kirschrain_towers` (117 blds, 1.887 MiB) — Am Kirschrain towers, 1 luxury vitrine shelter
  - `ks074_6_rheinstahlring_buergerhaus` (113 blds, 1.810 MiB) — Bürgerhaus Vellmar-West + Rheinstahlring retail gabled blocks, 4 shelters, 4 pylons
  - `ks074_7_kiefernweg_east` (112 blds, 1.805 MiB) — Kiefernweg east residential, 3 pylons
- **Coverage**: **895/895 candidate buildings placed (0 rejected)** — up from 362/895 (40%) in Cycle 1 to 100%; all 4 facades detailed.
- **Facade/roof detail**: 2,976 proud-framed `THA7WindowAtlasDE` windows with 3D frames/sills/mullions/shutters; lean entry doors with canopies; garage roll-up doors (`GarageDoorSteelDE`); retail storefront glazing (`THA7` + `DarkMetalFrame`); PIL shop sign fascias (Buergerhaus Vellmar-West, Seniorenzentrum, tegut, Pluecker, PENNY, Casa Optica, Salon Fuhrmann, Getraenkemarkt, Schwaelmer Brotladen, Kinderkrippe Vellmar-West, Kindergarten, Kindergarten Kirschrain, Coiffeur M. Giese, Vellmarkt); fabric awnings (`AwningRedDE`/`AwningGreenDE`); concrete-parapet balconies with French doors on all 19–29 m towers + Rheinstahlring + mid apartments + Seniorenzentrum; roof dormers, `THA7` skylights, chimneys + caps, flat-roof HVAC units, tower stair bulkhead/antenna, tilted PV banks.
- **Sidewalks/curbs**: terrain-hugging granite `BordsteinGranitDE` Hochbordstein (linear grade ±1.8%, 0.32 m trim separation) + `concrete_block_de` paver strips — **2,146 m / 226 runs** across all 8 blocks (237–320 m per block), all strictly clear of GM_ASPHALT and 0 wavy under audit.
- **Transit & signs**: 16 NVV stop pylons (all GT stops), 11 bus shelters (2 luxury vitrine at Emdener Str. + Am Kirschrain, 9 simple glass canopy, oriented to road normal), 61 grounded StVO signs, 55 `RM_ZebraStripeDE` zebra bars at crossings.
- **Greenery**: 344 native `tree_*_lod1.glb` trees (oak/linden/birch/conifer staggered, NW valley/garden bias), 67 ground-hugging alpha-MASK leaf-card hedges (BotanicalLeafDarkDE core + BotanicalLeafMaskDE cards). Note: `ks074_6` has 0 hedges due to vertex budget consumed by 4 shelters + 42 trees (fix in Cycle 3).
- **Grounding/finalizer**: collision-box asphalt cleanup; all props grounded (`hard_gates.ok=True` all blocks, road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0).
- **Remaining gaps for Cycle 3**: partial sidewalk coverage on steep roads (2.1 km vs 1600x600 m sector), 9 simple shelters, s3_low hedges=0, coarse trim on small homes (gutters/downpipes), sparse benches/planters/bollards, Erlenloch canopy density.


## Cycle 3 Build Summary & Architecture (100% PASS)
- **8 strictly disjoint sub-block GLBs** (2.095-2.197 MiB, all <= 2.20 MiB at lowest compaction ladder step 62/384; 191,653 tris total, 895/895 buildings = 100%):
  - `ks074_0_nw_kiefern_valley` (2.097 MiB, 23,833 tris, 98 trees, 558 m / 89 sidewalk runs, 34 gutters, 2 cars, 2 bike racks, 5 slim bollards, 12 hedges)
  - `ks074_1_nw_retail_brotladen` (2.186 MiB, 24,550 tris, 44 trees, 440 m / 70 runs, 18 gutters, 3 cars, 2 bike racks, 4 bollards, 7 hedges, 19 signs, 38 zebra bars)
  - `ks074_2_goldstern_west` (2.095 MiB, 24,487 tris, 88 trees, 560 m / 89 runs, 33 gutters, 3 cars, 2 bike racks, 5 bollards, 11 hedges)
  - `ks074_3_seniorenzentrum_goldsternweg` (2.121 MiB, 22,760 tris, 44 trees, 380 m / 61 runs, 17 gutters, 2 bike racks, 4 bollards, 9 hedges, 5 pylons, 3 shelters [1 vitrine])
  - `ks074_4_emdener_towers_kinderkrippe` (2.118 MiB, 23,363 tris, 72 trees, 419 m / 67 runs, 25 gutters, 1 car, 2 bike racks, 5 bollards, 9 hedges, 2 pylons, 2 vitrine shelters)
  - `ks074_5_am_kirschrain_towers` (2.187 MiB, 24,792 tris, 44 trees, 400 m / 64 runs, 23 gutters, 2 cars, 2 bike racks, 8 hedges, 2 pylons, 2 vitrine shelters)
  - `ks074_6_rheinstahlring_buergerhaus` (2.197 MiB, 23,996 tris, 54 trees, 310 m / 52 runs, 9 hedges, 2 cars, 2 slim bollards, 4 pylons, 4 simple shelters)
  - `ks074_7_kiefernweg_east` (2.135 MiB, 23,872 tris, 48 trees, 419 m / 67 runs, 28 gutters, 2 cars, 2 bike racks, 5 bollards, 10 hedges, 3 pylons)
- **Sidewalk/curb expansion**: `generate_sidewalks` segmentation refined from ~9.5 m to ~6.2 m chords, lower minimum chord 3.0 m, relaxed half/quarter split slope limits (0.10/0.18/0.27), and pairwise segment-distance rejection (>=1.25 m) to prevent ribbon overlap/welding. Total 3,485 m / 559 runs (up from 2,146 m / 226), linear +/-1.8% grade profiles, 0 wavy.
- **Transit**: 16 NVV pylons; 11 shelters (5 upgraded `add_baunatal_bus_shelter` vitrine style with timetable cases/benches/bins in s1_high/s2_low/s2_high; 6 simple glass canopy in s1_high/s3_low). Budget flags `vitrine_shelters` / `simple_shelters` per block.
- **Greenery**: 492 native `tree_*_lod1.glb` trees (+148; valley bias 0.52 on low blocks); 75 hedges with `add_hedges_block` vertex cap reservation and shared avoid-radius so s3_low gets 9 hedges (fixing Cycle 2 gap) while other passes keep clear of hedge cores.
- **Streetscape micro-detail**: new `add_micro_block` places road-side bike racks (`emit_tube_world` 4-sided steel hoops, 14 total), slim 5-segment steel bollards (`BollardWhiteDE`/`BollardRedDE`/`BikeRackSteelDE` materials, 30 total), hex concrete planters with alpha-MASK shrubs (19), park benches (8), Deutsche Post boxes (4), StVO drop-posts (6), all footprint-aware grounded with slope checks; all avoid sidewalk band and asphalt.
- **Rainwater details**: `_add_gutter_rec` / `add_gutters_pass` add galvanized eave gutter boxes + grounded downpipe cylinders on pitched houses facing roads, capped by `gutter_cap` and vertex budget; 178 houses covered (all blocks except s3_low).
- **Parked cars**: `place_cars_block` / `_car_spot_ok` place flush-seated sculpted cars (`add_parked_car` with base_y_override = min ground - 0.012) in OSM parking polygons and retail bays, with 26 boundary asphalt points + 9-point building check + sidewalk band overlap check + 9-point slope check (<=0.075 m); collision boxes widened to 2.02 m and yaw converted to box convention. 15 cars placed (0 wheel_sink, 0 road_hits).
- **Hard gates**: `qa/audit_cycle_03.json` passed=true, exit 0; 500 registered entries; 0 mask_overlaps, 0 baunatal_overlaps, sacred_THA 6/6, tree_close_outside=0; 0 progressive JPEG/WebP/Draco/Cyrillic/baked trees/FS_COLLIDER/bad emissive.
- **Remaining gaps for Cycle 4**: s3_low budget starvation (0 vitrines/gutters/bike racks), parked-car sparsity (0 in s1_high), hero bespoke entrances/plaza, steep-road sidewalk gaps, ~35% gutter coverage, s2_high bollards=0.
