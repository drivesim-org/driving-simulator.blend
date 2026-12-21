# KS-069 — Brasselsberg Dorf & Emmauskirche (Tier 3, Cycle 1)

BBox: `[400, 2200, -4350, -3500]`, anchor `(1300, -3925)`. Hillside village on the
Dornberg / Brasselsberg south-east slope of Kassel (elevation 194 m in the NE valley to
434 m at the Bismarckturm on the west ridge). Dense leafy village fabric (detached and
semi-detached plastered houses, 1-2 storeys, steep red clay / dark slate gable roofs)
around the historic village core at Bilsteiner Born / Nordshaeuser Strasse / Gnadenweg,
large post-war apartment blocks on the east edge (x 1900-2200) and south-east terraces,
huge forested west slope, and the open Doenche meadow/forest edge on the far east.

## Hero landmarks (exact OSM footprints, bespoke geometry)
| Feature | OSM id | Center | Size / angle | Design |
|---|---|---|---|---|
| Emmauskirche | way/163443218 | (984.3, -4019.9) | OBB 20.3 x 13.6 m, -44.6 deg, 215 m2 | 1952 plastered hall church, steep slate gable roof (~12.5 m ridge), square SW bell tower (~4.4x4.4 m, 26 m) with belfry louvers, slate pyramid spire and gold cross, tall lancet windows, NW portal facing village |
| Emmaus Gemeinde- und Vereinshaus | way/1047508545 | (999.8, -4041.9) | OBB 25.0 x 12.7 m, 145.1 deg, 317 m2 | 2-storey flat-roof community hall, cream plaster, dark metal parapet, ribbon windows, entrance facing church forecourt |
| Nahkauf | way/163443217 | (938.3, -4052.2) | OBB 22.8 x 13.0 m, -60.6 deg, 255 m2 | 2-storey flat-roof village supermarket (~7.3 m), white/cream, large shopfront glazing, red NAHKAUF fascia on street/parking faces, rooftop HVAC, parking to east |
| Bismarckturm | way/264671375 | (403.3, -4161.5) | OBB 8.6 x 8.3 m, 82.3 deg, 70.7 m2, 25.5 m | Stone tower on the west ridge (433.9 m): stepped stone base, tapering square stone shaft, gallery slab with balustrade and 4 corner pinnacles, fire bowl brazier; lookout terrace, bench, info panel |
| Hotel Nordwest | way/207836720 | (453.5, -3690.3) | OBB 66.5 x 22.9 m, -30.2 deg, 1243.6 m2, 16.3 m | Modern 4-storey L-shaped flat-roof hotel (~15.8 m), ribbon windows, balcony bands, entrance canopy, rooftop plant, parking apron |
| Schule Brasselsberg + Kita | way/318297394 | (1164.2, -3692.3) | OBB 40.7 x 16.9 m, -119.6 deg, 432 m2 | 2-storey flat-roof school (~9.6 m), sand brick/cream, ribbon windows, entrance canopy facing west |
| Vereinsheim | Building_DEHE06180000vhSi | (1617.4, -3730.7) | 254 m2, 5.1 m | 1-storey low hip/gable clubhouse, cream plaster, dark timber door, windows, terrace |
| Kaffeemuehle / Dornberg edge | - | west forest | - | forested slope, native trees, trailheads |

## Sub-block split (6 GLBs, <= 2.45 MiB each; strictly disjoint masks with 4 m gaps)
| Block id | Center rule (building cx,cz) | Count (>=25 m2) | Mask rect [minX,maxX,minZ,maxZ] | Content |
|---|---|---|---|---|
| A `ks069_bismarckturm_west` | cx < 768 | 121 | [400.5, 766, -4349.5, -3500.5] | Bismarckturm (433.9 m), NW hotel (301.8 m), west apartments, forested ridge |
| B `ks069_emmaus_kirche_nord` | 768<=cx<1048, cz>=-4032 | 151 | [770, 1046, -4030, -3500.5] | Emmauskirche (290.2 m), village core Bilsteiner Born / Nordshaeuser Str., community hall, forecourt |
| C `ks069_brasselsberg_sued` | 768<=cx<1048, cz<-4032 | 87 | [770, 1046, -4349.5, -4034] | Nahkauf (292.9 m), Gnadenweg, southern village houses/gardens |
| D `ks069_schule_nordost` | 1048<=cx<1344, cz>=-3922 | 116 | [1050, 1342, -3920, -3500.5] | Schule + Kita (256.5 m), Sandbuschweg, hillside homes |
| E `ks069_osthang_sued` | 1048<=cx<1344, cz<-3922 | 119 | [1050, 1342, -4349.5, -3924] | East slope terraces, tall LoD2 apartments (h 15.5 m), garden plots |
| F `ks069_doenche_ost` | cx >= 1344 | 124 | [1346, 2199.5, -4349.5, -3500.5] | Vereinsheim (235.2 m), allotment huts, large apartments x 1900-2200, Doenche forest edge |

Building filtering: `area_m2 >= 25` (718 of 788; 70 tiny huts/sheds skipped). LoD2 buildings use
their real `height_m`; OSM buildings use type-based realistic floors/roofs (ignoring the 10.65 m
OSM default). All buildings are safety-shrunk off asphalt (`safe_footprint`, pad 0.85 m) and
grounded by mapkit (buried 1.8 m skirt). Non-4-vertex footprints use their min-area OBB (4 verts)
so gable/hip roofs work; bespoke heroes use exact OBBs/plans.

## Architectural rules
- **Heights**: LoD2 real height -> floors/floor_h derived (gable/hip allowance 2.6 m, flat 0.55 m);
  OSM houses 2 floors (1 for area < 75 m2), apartments 3 floors, garages 1 floor flat 2.9 m.
  Floor_h 2.85-3.05 m, plinth 0.65 m.
- **Roofs**: clay tile ~55%, slate ~30%, flat dark/concrete ~15% (garages/commercial/apartments).
  Gable roof_h = clamp(0.30*short_span, 1.6, 3.6); hip likewise 0.28 / 1.5 / 3.4.
- **Walls**: plaster cream/warm dominant (~50%), plaster grey, custom solids PlasterOchreDE,
  PlasterRoseDE, PlasterSageDE, plus brick_sand/brick_red/stone_wall accents.
- **Windows**: custom lightweight proud-framed 6-quad windows (12 tris each, THA7WindowAtlasDE
  glass UV rect 0.05-0.45 / 0.05-0.95, WhiteFrameDE / DarkMetalFrameDE frames, mullion + sill).
  Budget 4-10 windows/house, 6-14/apartment; all faces (main facade 2 bays, sides 1, rear 1).
- **Roof clutter**: ridge chimneys on large gable houses, HVAC boxes on flat commercial roofs.

## Street & vegetation strategy (Cycle 1)
- Native `tree_*_lod1.glb` trees only (species linden, oak, birch, conifer; 6.2 m auto spacing):
  10-25 per village block, 30-50 in east Doenche/forest edge, off asphalt and away from buildings.
- Heroes' forecourt/garden details: park benches, concrete planters with shrubs, StVO bollards,
  NVV stop pylons, bus shelter at Emmauskirche + Sandbuschweg, post box, Hedges (10-18 m, alpha
  MASK) on flat non-asphalt garden edges with slope check.
- **Deferred to Cycle 2**: curb ribbons (mapkit curb ribbon fails road_hits / curb_wavy on 5-10%
  hillside slopes; need custom flat-profile roadside curbs), sidewalk slabs, parked cars,
  balconies on apartments, shopfront doors on village core houses, crosswalks/traffic signs.
- No baked 3D trees, no SpandrelPanelDE/GarageDoorSteelDE, 0 Cyrillic, 0 Baunatal overlap.


## Cycle 2 architectural updates
- **Curbs & sidewalks**: `emit_granite_curb_flat` (0.20 m flat-profile `BordsteinGranitDE` with
  0.12 m curb height, terrain-linear elevation, buried skirt 0.35 m, closed sidewalk-side riser)
  + `emit_flat_sidewalk` (1.55 m `concrete_block_de` paver band with outer buried skirt).
  `try_sidewalk_run` scans FSB road polylines at 2 m spacing, locates asphalt edge by 0.10 m
  outward scan, offsets curb 0.34 m beyond asphalt, verifies clear band across
  (-0.15..1.75 m) with pad 0.10 m, checks occupied bboxes at 0/0.8/1.55 m, enforces <=0.028 m
  per-station elevation step and <=1.25 m relief, and reverses chunk order when `side < 0` so
  the right-hand normal of `emit_granite_curb_flat` always points to the sidewalk side. 25 runs
  placed across 6 blocks; 0 road_hits, 0 curb_wavy.
- **Emmauskirche**: `emit_lancet_window` (stone surround, pointed arch hood, mullion, transom,
  sill; 14 tris) on nave/tower; gable oculus; stone arch portal with double timber doors,
  transom, pointed pediment, 2 granite steps; belfry stone surround + 3 louver bays/side with
  slanted dark slats; 4 clock faces at g0+12.2 (stone ring, white dial, hands, gold hub);
  steeper slate spire apex g0+26.8 with crossed-quad ridge trims; gold cross g0+26.7..30.1.
  Forecourt: `emit_paved_area` 30 cobble/granite cells (x 966.5..974.0, z -4032..-4009.5) with
  buried perimeter skirts (-0.55 m), strictly off asphalt (pad 0.45 m) and church footprint.
  `emit_bookcase` (timber cabinet, glazed doors, pitched slate roof) at (972.5,-4012.1) yaw -44.6.
- **Bismarckturm**: raised octagonal stone terrace (`add_world_cyl` 7.2 m/6.7 m radius); open
  balustrade with continuous top handrail at 18.55+0.83..1.10 and corner/intermediate piers
  leaving 3 clear openings per side; 4 pinnacles with stone finials. `emit_info_panel`
  (2 buried dark steel posts + sloped plaque table with copper-green top face) at (410.5,-4163.5)
  yaw 82.3.
- **Nahkauf**: glazed double entrance doors + rooftop HVAC units (louver grilles, fans, duct run).
  Parking bay `rect_local(945,-4040,-60,11,4.8)` (2 bays, cobble_cool_de); 2 cars + 1 van;
  `emit_cart_shelter` at (956,-4053) yaw 90 (4 posts buried 0.35 m, slate canopy, red fascia,
  galvanized rails).
- **Hotel NW**: unified 7-vertex OSM L-polygon `way/207836720` (1243.5 m2, concave L), continuous
  ribbon windows on all 7 faces, unified balconies on every bay fl 1-2 for faces >=11 m (deeper
  slab, glass balustrade, galvanized top handrail), 3 rooftop plant units, parapet trim,
  entrance canopy + glazed lobby doors at longest face midpoint. Bays at (424,-3720) yaw 30 and
  (446,-3702) yaw -30 (shifted 2 m N off asphalt), 4 cars: (422.2,-3720.4), (425.8,-3719.6),
  (445.43,-3703.0), (446.57,-3701.0).
- **Generic houses**: `emit_window_compact` (frame backing + THA7 glass pane + projecting sill
  lip = 3 quads/6 tris, optional mullion +2 tris), `emit_door` (frame + colored leaf + vision
  slit + galvanized handle + granite stoop; 5 quads), gable-end attic windows on pitched roofs,
  roof dormers on area>=88 & idx%3==0 houses (front panel, compact window, side cheeks, mini
  gable roof), ridge chimneys (0.54 m sq, slate cap slab; double on area>=190 & even idx),
  wall palette extended to 16 with 4/6 clay roof share, flat-roof fallbacks restricted to true
  LoD2 flat roofs / small low structures.
- **Parked cars & props**: `add_parked_car_lite` (lofted 7-station body shell, 4-panel cabin
  greenhouse with THA7 glass + roof, octagonal wheels with rims; ~260-320 tris; tires sit at
  min local terrain + 0.004 m for 0 wheel-sink/0 levitation); 14 cars total (Nahkauf 3, Hotel 4,
  Doenche 5, School 2). `emit_stvo_sign_clean` uses mapkit 4x2 `STVO_ATLAS_UV` atlas (Z205,
  Z101, Z350, Z274-30, H) on 8-seg galvanized pole buried 0.45 m below local min ground
  (samples 8 points radius 0.45 m). `add_crosswalk_rm` emits `RM_zebra_stripe` at asphalt +0.019 m
  (clamped to local road surface, within RM decal +0.005..+0.040 m tolerance).
- **Grounding & decimation**: `try_prop` now computes `base_y = min(max_ground over r=0/0.45/
  0.85 m samples) - 0.03` so NVV pylons/benches/planters/posts pass levitation on slopes;
  StVO poles buried -0.45 m. `export_scene` uses vertex-group `BudgetDecimate` protecting all
  hero vertices (`0..hero_end_verts`) and all detail/props (`detail_start_verts..end`), decimating
  only generic house vertices to target ~18.6k tris; uniform fallback if no group; `use_collapse_
  triangulate=True`; `max_mib=2.18` (all GLBs 1.88-2.14 MiB).
- **Trees**: native `tree_*_lod1.glb` entries expanded 189 -> 416 (6.2 m spacing, off asphalt,
  away from buildings): west 96, emmaus 52, sued 54, schule 48, osthang 48, doenche 118.


## Cycle 3 architectural updates (8 disjoint sub-blocks, <= 2.18 MiB build budget)
- **Partition**: 8 strictly disjoint blocks (mask gap 1 m at cuts): South row z in [-4350,-3870)
  x cuts 880/1080/1280 -> `ks069_bismarckturm_sw`, `ks069_emmaus_kirche_sued` (church + hall + Nahkauf),
  `ks069_osthang_sued`, `ks069_doenche_sued`; North row z in [-3870,-3500] x cuts 760/1000/1240 ->
  `ks069_hotel_nordwest`, `ks069_dorf_nord`, `ks069_schule_west`, `ks069_doenche_nord` (Vereinsheim).
  Anchors at block centres, registry radius 960 m (x1.5 engine = 1440 m). Old 6 GLBs retired and removed.
- **Smooth grade-following sidewalks**: `add_smooth_sidewalks` scans all FSB roads cls<=13 width>=4.5 on
  both sides (2 m stations, asphalt edge +0.24 m, 1.75 m clear band check pad 0.05, domain margin 1.5 m,
  building bbox pad 0.40 m), Gaussian-smooths ground profile (w=[0.08,0.18,0.48,0.18,0.08], linear edge
  extrapolation), rejects drift>0.105 / 2 m step>0.046, replicates audit gate 6d on emitted triangulation
  (`quad (p0,p1,b1,b0) -> (p0,p1,b1)+(p0,b1,b0)`) requiring step<=0.031 / curv<=0.060, rejects chunks within
  0.55 m of previously emitted curb points (prevents welded multi-chunk curb_wavy components), and selects
  candidate chunks round-robin per (road, side) up to per-block triangle budgets (452-3588 tris). Emission
  `emit_sidewalk_chunk_smooth`: 20 cm BordsteinGranitDE curb (riser + top + skirt = 4 tris/seg, 0.12 m high,
  0.30/0.45 m buried) + 1.55 m concrete_block_de pavers + outer buried skirt (4 tris/seg). 206 chunks,
  3,736 m total, 15,768 tris.
- **Emmauskirche**: deep recessed portal (projecting stone jambs uc+-1.14..2.00, 0.56 m proud, impost +
  0.62 m lintel, doors/planks/iron hinges/fanlight at d=0.04..0.068, tympanum cross), 3 stone buttress
  pilasters per long nave side, 5 tower string-course bands, 4 lower tower lancets, 0.54 m corner pilasters,
  ConcreteLightDE string-course + SlateDark cornice, 4 stone spire-corner pinnacles, pale hip ribs on all
  4 spire hips, apex g0+27.05, cross to g0+30.35.
- **Forecourt**: `emit_paved_area` extended with `avoid_polys` (exact hero polygons + pad) and
  `low_wall_sides` (0.60 m stone wall w/ coping inset on W/S boundary). Emmaus forecourt 958.2..977.4 x
  -4042.2..-4005.6, step 1.9 -> 105 cells (~380 m2), 3 lite benches, 3 lanterns, 2 bike racks, 4 planters,
  4 bollards, bookcase.
- **Bismarckturm**: 4-step SE (yaw+48) granite stairway, bronze plaque on doorway-right stone backing.
- **Nahkauf**: 3-bay parking bay rect_local(946,-4041.5,-60,14.5,4.8) with 3 flush lite cars + van on apron;
  freestanding 4.3 m double-sided NAHKAUF totem at (950.8,-4037.8); 2 bike racks (4+3 hoops);
  `emit_retail_sign_panel` canopy sign + opening-hours strips; 2 extra rooftop units.
- **Hotel NW**: courtyard (5.3 m face) gets 2 compact glass balconies on fl 1-2; courtyard planters,
  3 lite benches, bike rack; entrance canopy sign + parking-face name fascia.
- **Schule**: SCHULE BRASSELSBERG sign on west face, glazed foyer entrance, 4 skylight strips, rooftop cap;
  forecourt lite benches, planter, bollards, 2 bike racks, bus shelter at (1176,-3688).
- **Generic houses**: trimmed budgets to 5 windows (apt 7), mullions 1/6, single gable window (2/3),
  dormers 1/4, chimneys 2/3 (double only area>=240 & 1/4) -> generic tris 120k -> 101k; 7 of 8 blocks
  export undecimated (max block pre-decimate 21.2k, only emmaus block collapsed 21.2k -> 17.6k).
- **Props/helpers**: `emit_park_bench_lite` (~46 tris), `emit_bike_rack` (~24 tris/hoop),
  `emit_retail_totem`, `emit_retail_sign_panel`. 40 custom props, 15 parked cars, 3 bus shelters.
- **Trees**: 668 registered native tree_*_lod1.glb entries (west block 156, doenche N/S 118 each,
  dorf N 46, schule W 46, osthang S 46, emmaus S 42; min sep 6.71 m, 0 close pairs).
- **Diagnostics**: 22 cameras incl. diag_bismarckturm, diag_bismarckturm_close, diag_emmauskirche,
  diag_emmauskirche_forecourt, diag_nahkauf_totem, diag_hotel_courtyard, diag_school_entrance.


## Cycle 4 architectural updates (coordinator-rejection hero repairs + budget/atlas tightening)
- **Bismarckturm**: 19 m summit tree-exclusion (`TREE_EXCLUDES`) + engine `clearTrees` boxes
  (`[384..422.5,-4181..-4142]`, `[397..425,-4186..-4138]`); 8 perimeter framing trees r=23-38 m;
  shaft/base UV scale 0.52-0.75; 6.9 m gallery slab, 3 wide bays/side; SE stairs corrected to
  yaw-30 + 4 granite steps + flagstone trail + 6-post handrail; textured bronze plaque
  (`ShopSign_BismarckPlaqueDE`, 384x272 PIL JPEG). Both diag cameras moved to SE ridge
  (419.5,-4147 hdg 311.8 pitch 22 fov 72; 416,-4150 hdg 312.2 pitch 22.5 fov 78).
- **Emmauskirche**: split into 4 functions (nave/chor, tower, Pfarrhaus, hall + Nahkauf). Nave/chor:
  `roof_clay_de` terracotta gable roofs, `FLOOR_TARGET=291.86`, portal at u=8.55 (0.52 m proud
  sandstone jambs, 2.38 m timber doors from threshold, fanlight, pediment/cross, 2 welded granite
  slabs); 4 nave front lancets + 3 back + chancel amber window + extension/gable lancets via
  `emit_church_lancet` (blue/amber leaded diamond-glass atlas `ShopSign_EmmausHeroAtlasDE` 256px
  quartiles + stone hood/mullion/transoms/sill). Tower moved to u=0.35,d=1.85 (world 975.98,-4017.62),
  concrete base + white shaft, full-height ground door, 1.02 m clock faces w/ ticks+hands+gold hub,
  verdigris copper atlas spire (apex g0+25.75, cross ~+28.2) with seam ribs/band/pinnacles/4 downpipes.
  Pfarrhaus (way/1047508544) all-face white-framed windows, gable attic windows, glazed entrance +
  timber canopy, copper gutter/downpipes, ridge chimney. New 1.5 m clearances between tower and portal.
- **Emmaus forecourt**: `paved_local_grid` welded node grid in church local frame, 181 cells =
  L-plaza (-12.25..19.25 x -12.25..0 plus -12.25..0 x 0..12.25) + welded approach walk
  (6.45..10.65 x -17.5..-12.25); perimeter buried skirts only; `emit_wall_runs_local` level-coped
  sandstone panels (4.5 m, 0.64 m high, 0.26 m thick, square piers + ConcreteLight cap) with gaps
  at portal/west bus stop/east passage; `emit_local_threshold` granite pads; relocated bookcase/
  benches/planters/bollards/racks/lanterns.
- **Other heroes**: Schule Brasselsberg rebuilt as 4 stepped volumes inside the 22-vertex OSM polygon
  with ribbon windows, skylights/HVAC, foyer portal + canopy + SCHULE BRASSELSBERG sign, 45-cell
  welded forecourt + restored east walkway (`emit_paved_strip` tuple-unpack fix). Hotel NW: 3 storeys
  over street-seated concrete podium (`FLOOR_TARGET_H=304.78`, floor_h 3.35 -> roof ~315.4 m), podium
  ribbon windows + heel band, two welded courtyard terraces (54 cells: Terrace A concrete_block_de
  s4.2-27.4/t1.1-3.3, Terrace B block_warm_de s6.8-25.6/t4.4-6.3) + level-coped retaining walls + 3
  granite stair steps + planters/benches/bike rack, enlarged entrance canopy (1.95 m, steel columns,
  sliding glass doors, HOTEL NORDWEST sign). Nahkauf totem yaw -48; rack moved to (954.5,-4043.5).
  Emmaus 2-bay glass shelter added at (984.5,-3993.6) yaw -45 (correct block); Sandbusch shelter yaw
  corrected; both verified in dedicated diagnostics.
- **Generic stock/atlas**: removed brick_sand/red/stone from generic pool (hero-only textures),
  `WALL_MATS` = plasters only; rich windows (apt 8/6, houses 6/4), balconies (`emit_balcony_lite`)
  on 3+ storey apts, gable double windows & dormers & all chimneys restored; vertex-group decimation
  threshold 22,600 tris (target 21,600); 8 blocks 1.52-2.13 MiB. Added 14 verified understory hedge
  lines (alpha MASK) across bismarck/osthang/doenche S+N/hotel/schule.
- **Diagnostics Cycle 4**: 25 cameras (10 SV + 15 diag) incl. new diag_hotel_entrance,
  diag_bus_shelter_emmaus, diag_bus_shelter_sandbusch; diag cameras defined via
  `/tmp/ks069_add_cams_c4.py` into `qa/cameras_cycle_04.json`.
- **Audit Cycle 4**: 100% PASS — 8 GLBs, entries=688 (680 native trees), global entries 38,915,
  mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6, road_hits=0, levitation=0, wheel_sink=0,
  curb_wavy=0; 706 buildings built (9 heroes), 3,732 m sidewalk (206 chunks), 15 parked cars, 277
  paving cells (181 emmaus + 54 hotel + 45 school minus removed), 42 custom props.


## Cycle 5 architectural updates (6 coordinator targets + audit PASS)
- **Emmaus forecourt camera**: moved to (946.0,-4005.0) hdg 60.5 / pitch 12.5 / fov 68, removing the
  right-edge apartment (way/1222509080) from frame. Nave/chancel/Pfarrhaus roofs use new lazy PBR
  variant `roof_clay_weathered_de` (clay tiles tinted 0.70/0.68/0.64, roughness 0.84) -> brick-red roof.
- **Bismarckturm**: new lazy PBR `sandstone_light_de` (stone_wall_de tinted 1.12/1.06/0.94):
  continuous corner pilasters (0.48 m) + alternating long/short quoin blocks per shaft tier + 4
  string-course bands + gallery handrail. Plaque texture brightened (bronze plate 132/104/50, gold
  lettering 255/238/168, 1.06 m plate). Brazier rebuilt with `BronzeFireBowlDE` bowl + 8 radial
  flame fins + flame spire to g0+25.98; all parts overlap the pedestal/pier chain so audit
  levitation = 0 (15 -> 0).
- **Generic houses**: shutters + flowerboxes in `emit_window_compact` (optional params); concrete
  plinth belt on all faces; richer windows (5/7/8); all-face upper side windows; side balconies and
  service doors; street-facing ground-floor shopfronts (glazed display + sign band) on 5 blocks.
- **Hotel NW**: podium cladding (TerraceWoodDE piers, concrete crown belt, dark spandrel/sill bands),
  alternating glazed terrace doors + windows, courtyard-face garden terrace door, extra planters and
  terrace-B hedge.
- **Sidewalks & junctions**: relaxed fallback pass (`SIDEWALK_RELAX_CAPS`: dorf_nord 2100,
  schule_west 1500, doenche_sued 900; max_len 16, sw_width 1.28, bld_pad 0.15, asp_pad 0.02) ->
  230 chunks / 3,874 m. New `emit_junction_fillet` (welded terrain-conforming corner apron) across
  blocks; new `emit_zebra_ramp` + `add_crosswalk_with_ramps` at all zebra crossings.
- **Bus shelters**: new `emit_nvv_flag` (H flag panel + NVVBlueDE timetable box on steel pole) at
  Emmaus and Sandbusch shelters.
- **Diagnostics Cycle 5**: 28 cameras (10 SV + 18 diag) incl. new `diag_hotel_podium`,
  `diag_junction_fillet`, `diag_crosswalk_dorf`; updated forecourt camera.
- **Audit Cycle 5**: 100% PASS — 8 GLBs 1.714-2.051 MiB (all <= 2.15 MiB), entries=688 (680 native
  trees), global entries 41,613, masks 20,462, mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6,
  road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; 706 buildings (9 heroes), 6,345 windows,
  230 sidewalk chunks (3,874 m), 15 cars, 280 paving cells, 46 props.


## Cycle 5 — Technical notes (2026-12-20T10:30:37Z)
- **New materials**: `sandstone_light_de` (lazy PBR variant of `stone_wall_de`, tint 1.12,1.06,0.94),
  `roof_clay_weathered_de` (lazy PBR variant of `roof_clay_de`, tint 0.70,0.68,0.64, rough 0.84),
  `BronzeFireBowlDE` (0.22,0.155,0.095, metal 0.55), `TerraceWoodDE`, `NVVBlueDE`.
- **New helpers**: `_near_road(cx,cz,r)` (cached road polyline proximity for main-row shopfronts),
  `emit_nvv_flag(scene,wx,wz,yaw_deg)`, `emit_junction_fillet(...)` and `emit_zebra_ramp(...)` +
  `add_crosswalk_with_ramps(...)` (currently gated off by `_ENABLE_CORNER_PAVING_PADS=False` after visual QA found
  detached slabs / one 0.18 m asphalt intrusion).
- **Sidewalks**: `add_smooth_sidewalks` now takes `bld_pad`, `asp_pad`, `min_run`, `sw_width`, tracks
  `scene._sw_placed_pts` to prevent overlapping chunks across passes; `SIDEWALK_RELAX_CAPS` adds a second pass for
  dorf_nord/schule_west/doenche_sued. Totals: 230 chunks / 3,874 m.
- **Generic builder**: `lean_dno = (key=="ks069_doenche_nord")` keeps C4 window envelope in that block (prevents
  decimation-induced curb_wavy); shutters/flowerboxes/plinth belt/shopfronts active elsewhere.
- **Bismarckturm**: upper-tower parts (pinnacles, pedestal, brazier rings, flame fins, central spire) deliberately
  overlap 0.08-0.20 m vertically so the audit's connected-component support chain links crown -> pedestal -> shaft -> ground.
  Plaque enlarged to 1.00 x 0.76 m on a pale sandstone backing; double-check plaque side faces SE camera.
- **Hotel**: podium loop adds terrace doors (THA7WindowAtlasDE), `TerraceWoodDE` piers (`emit_face_box`),
  dark spandrels, concrete crown belt; 5 new planters + hedge line `wh(6.9..25.3, 6.55)` in `add_block_details`.
- **Export cap** tightened to `max_mib=2.15` (parent gate); all blocks <= 2.064 MiB.
- **Audit/timeline note**: an orphan /tmp/ks069_build_c5c.log appeared from a resumed background write; final
  canonical build is `c5f` (sizes bismarck 2.064, emmaus 1.869, osthang 1.898, doenche_sued 2.052, hotel 2.017,
  dorf_nord 1.708, schule 1.966, doenche_nord 1.976) audited in `qa/audit_cycle_05.json` (100% PASS).
- **Metrics**: 706 buildings built (2 skipped), 9 heroes, 6,357 windows, 680 native trees, 15 cars, 277 paving cells.


## Cycle 6 — Technical notes (2026-12-20T13:56:31Z)
- **Roof mute**: in `register_extra_mats`, `roof_clay_de` overridden to tint=(0.72,0.64,0.60), rough=0.82;
  `roof_clay_weathered_de` tint=(0.64,0.58,0.56), rough=0.86 (derived from roof_clay_de spec). No new textures.
- **Fillet/ramp rewrite (disabled)**: `emit_junction_fillet(..., occupied)` now radially scans asphalt from each
  angular sample (step 0.05 m, reject if ra<0.9 or ra>4.8, clamp jump 0.45 m), builds 3-ring fan + buried skirts;
  `emit_zebra_ramp(..., occupied=())` traces road edge at 0.035 m steps per lateral column, 3x3 grid.
  `add_crosswalk_with_ramps(scene,p0,p1,width=3.0,occupied=occupied)` emits zebra + both ramps.
  `_ENABLE_CORNER_PAVING_PADS = False` in final build after visual QA still read as detached wedge patches.
- **Hotel hedges**: `add_block_details` hotel block adds `ha_pts = wh(4.6..12.4, 3.56)` (h=0.88,w=0.74,seed=203)
  and `ha2_pts = wh(16.8..27.0, 3.56)` (h=0.85,w=0.72,seed=204).
- **Flags**: `emit_nvv_flag` calls moved to (987.8,-3990.5, yaw 129.0) Emmaus and (1179.6,-3690.4, yaw 131.0)
  Sandbusch.
- **Generic detail budget**: `EXTRA_DETAIL_REDUCE` = {bismarckturm_sw, osthang_sued, doenche_sued, doenche_nord}
  sets `trim_blk=True` in `build_generic_building` (skips shutters/flowerboxes/plinth belt/side balconies/side
  service doors, narrower side floors, 2-bay sides only for L>=8.6/floors>=2/idx%4==0). `lean_dno` allows a
  main-face shutter subset (idx%5==1) and 2-bay side windows (idx%4==0).
- **Audit Cycle 6**: 100% PASS — 8 GLBs 1.730-2.017 MiB (all <= 2.15 MiB), entries=688 (680 native trees),
  global entries 41,771, mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6, road_hits=0, levitation=0,
  wheel_sink=0, curb_wavy=0; 706 buildings (9 heroes), 6,109 windows, 230 sidewalk chunks, 15 cars, 280 paving cells.
- **Per-block sizes/tris**: bismarck 2.006/26,672; emmaus 1.861/27,982; osthang 1.973/22,998;
  doenche_sued 1.839/20,396; hotel 2.017/24,297; dorf_nord 1.730/19,052; schule 1.978/23,220;
  doenche_nord 1.971/22,146. Audit confirmed 8/8 PASS.


## Cycle 7 — Technical notes (2026-12-20T17:37:30Z)
- **Corner sidewalk arcs**: `emit_junction_fillet(scene, domain, occupied, jx, jz, ang_deg, ..., half_deg=22.0, sw_width=1.45)`
  now radial-scans asphalt (k=0..120 step 0.05 m, reject if d>0.8 before first asphalt or last<0.55 or >4.6),
  clamps edge jump 0.42 m, offsets arc at edge+0.24 m, rejects any of (0,0.10,0.20,0.55,1.0,sw_width) sample covering
  asphalt (pad 0.03) or inside occupied ±0.40, gaussian smooths ground (dmax<=0.044, drift<=0.10), verifies
  `_chunk_curb_audit_ok`, emits `emit_sidewalk_chunk_smooth(..., sidewalk_w=1.45)`. Flags:
  `_ENABLE_CORNER_PAVING_PADS=True`, `_ENABLE_ZEBRA_RAMPS=False` (checked at top of `emit_zebra_ramp`).
  Tries half_deg in (hd, hd*1.25, hd*0.8, hd*1.5), segs=6.
- **Hedge helper**: `add_hedge_safe_poly(scene, pts, domain, polys, height, width, seed, min_poly_dist=1.25)` uses
  `_pt_poly_dist` against exact polygons instead of AABB. Hotel block defines `hotel_fp_poly_` (raw L-footprint) and
  emits 6 segments at h=0.95/0.88/0.86, w=0.78/0.74/0.72, seeds 195,208 (terrace B t=6.55) and 203,205,206,207
  (terrace A t=3.42; segments 4.5-8.4, 8.4-12.4, 16.8-22.0, 22.0-27.2, ≤1.2 m sub-steps).
- **EXTRA_DETAIL_REDUCE** now `('ks069_bismarckturm_sw', 'ks069_doenche_nord')` (osthang_sued & doenche_sued restored
  to full shutters/flowerboxes/plinth/side balconies/side service doors).
- **Camera**: `diag_emmauskirche_forecourt` reverted to C5 pose (950.5,-4004.5, hdg 62.5, pitch 13, fov 68) in
  `qa/cameras_cycle_07.json`; Z205 at (948.5,-4033.5) no longer in left frame edge.
- **Audit Cycle 7**: 100% PASS — 8 GLBs 1.743-2.050 MiB (all <= 2.15 MiB), entries=688 (680 native trees),
  global entries 41,865, masks 20,620, mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6, road_hits=0,
  levitation=0, wheel_sink=0, curb_wavy=0; 706 buildings (9 heroes), 6,280 windows, 15 cars, 280 paving cells.
- **Per-block sizes/tris**: bismarck 2.004/26,708; emmaus 1.863/27,774; osthang 1.882/26,008;
  doenche_sued 2.050/22,694; hotel 1.899/26,399; dorf_nord 1.743/19,252; schule 1.975/23,324;
  doenche_nord 1.986/22,368.


## Cycle 8 — Technical notes (2026-12-20T20:22:25Z)
- **Zebra taper stubs**: `emit_zebra_ramp(scene, p_end, out_x, out_z, width=3.0, sw_width=1.45, occupied=(), domain=None, nst=6, lift=0.126)`
  traces the asphalt edge at 6 stations across the crossing width (d = -0.9..+4.1 step 0.05), offsets edge+0.24,
  clamps station jump 0.30 m, gaussian-smooths ground (dmax<=0.044, drift<=0.10), offsets yt by +0.126, validates
  `_chunk_curb_audit_ok`, emits `emit_sidewalk_chunk_smooth(..., sidewalk_w=1.45)`. `_ENABLE_ZEBRA_RAMPS = True`.
  `add_crosswalk_with_ramps(scene,p0,p1,width=3.0,occupied=(),domain=None)` passes domain through.
- **Corner arcs**: `emit_junction_fillet` retry ladder `(hd, 1.25hd, 0.8hd, 1.5hd, 0.64hd, 0.5hd)`; new terrain-gap
  guard rejects arc when `yt[j] - gnd(q) > 0.25` at dd 0.35/0.90/1.45 m. Logs `[arc] ... OK/MISS/float-guard skip`.
  Final emitted (9): hotel 672.4,-3622.6; dorf 829.6,-3842.2 & 881.9,-3794.9; emmaus 911.9,-3967.5;
  osthang 1115.2,-3891.2, 1175.7,-3985.2, 1123.2,-4187.1; doenche_sued 1324.8,-3916.6; schule 1146.1,-3822.4.
  Guard-skipped: bismarck 590,-3877.4; emmaus 939.9,-4323.4; doenche_sued 1524.3,-3872.0; dno 1401.2,-3637.3,
  1965.4,-3566.1, 2141.0,-3707.2.
- **Generic facade fixes**: `face_order = [main_ei] + sorted(others, key=-lens)` for window loop; `max_w`:
  apartments 10 if area>280 else 8 if area>220 else 6; non-lean/trim houses floors<=1 -> 5, area>=240 -> 10,
  area>=140 -> 8, else 7. Windows 6,280 -> 6,667.
- **Cameras C8**: 32 cams / 22 diags; added `diag_hotel_hedge_oblique` (474,-3660, hdg 313.6, eye 5.2),
  `diag_osthang_facades` (1176.8,-4332.9, hdg 191), `diag_doenche_sued_facades` (1370.1,-4080.2, hdg 283.9),
  `diag_crosswalk_bism` (678.5,-3961.5, hdg 209.9). Forecourt/others unchanged from C7.
- **Audit Cycle 8**: 100% PASS — 8 GLBs 1.778-2.146 MiB (all <= 2.15 MiB), entries=688 (680 native trees),
  global entries 42,018, masks 20,619, mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6, road_hits=0,
  levitation=0, wheel_sink=0, curb_wavy=0; 706 buildings (9 heroes), 6,667 windows, 15 cars, 280 paving cells.
- **Per-block sizes/tris/windows**: bismarck 1.994/26,962/792; emmaus 2.146/28,490/867; osthang 1.873/26,178/924;
  doenche_sued 2.036/23,376/872; hotel 1.911/26,595/786; dorf_nord 1.778/19,772/832; schule 1.957/24,032/868;
  doenche_nord 1.979/22,268/726. NOTE: emmaus 2.146 MiB is within 0.004 MiB of the 2.15 cap.
