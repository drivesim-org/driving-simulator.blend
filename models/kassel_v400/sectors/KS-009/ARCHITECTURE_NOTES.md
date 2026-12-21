# KS-009 — Karlsaue West & Hessenkampfbahn (Cycle 3 Architecture Notes)

## Sector Ground Truth
- BBox: `[6350, 6800, -6520, -6100]` (450 m E-W x 420 m N-S). Anchor: `(6575, -6310)`, `anchor_y = 137.04 m`.
- Orientation: North is more negative Z (`z = -6520`), East is larger X (`x = 6800`).
- Terrain:
  - West/Suedstadt hill plateau `y ~ 167-171 m` (`x < 6470`, `z < -6320`).
  - Steep green slope dropping to `y ~ 139-140 m` across `x = 6500-6640`.
  - East/central Karlsaue park floodplain `y ~ 137.6-139.8 m` (`x > 6640`).
  - Diagonal live canal trough (`y min ~136.8-137.2 m`) runs from `(6696,-6396)` through `(6736,-6420)`, `(6752,-6432)`, `(6770,-6456)` to `(6790,-6480)`.
  - South lowland basin (`y ~137.7-137.9 m`) spans `z -6365..-6312`, `x ~6640..6794`.
- Neighbor constraint: KS-010 east mask begins at `minX = 6795` for `z <= -6360`; all KS-009 sub-block masks stay strictly `maxX <= 6794`.

## Key Features & Components (Cycle 3)
1. **Hessenkampfbahn** (Tier-1 Hero): historic athletics stadium at `center=(6686,-6234), yaw=30 deg, Lh=23 m, R_out=14.2 m`. Fine terrain-conforming 44x32 capsule mesh (`N_rt=16, N_rp=22`; verified max FSB bulge <= 4.48 cm -> lifted `+0.072 m` track / `+0.062 m` alternating mowed-stripe turf / `+0.084 m` 7 white lane dividers & full pitch markings + buried `TrackRimStoneDE` outer skirt). Finish gantry ("HESSENKAMPFBAHN 1926"), 8-tier concrete grandstand with timber benches/aisle rails/rear balustrade, 3-tier NE terrace, scoreboard, clubhouse with covered timber veranda, 8 slim galvanized floodlight masts (`GalvSteelDE`) with cross-arm trusses & 3x2 white/silver angled projector banks (`FloodLampWhiteDE`), continuous closed loop hornbeam perimeter hedge (`privet_trimmed`, zero gaps except 2 clean 3m entries), 46 backdrop mixed native trees.
2. **Karlsaue North Baroque Park**: Formal axis `C=(6720,-6440)`, `PAR_U=(0.727,-0.687)`, `PAR_V=(0.687,0.727)`; grand axis `t=-7.5`. Four symmetrical parterre compartments tessellated on a fine `1.0 x 0.55 m` terrain-conforming grid with 7 bespoke baseline SOF0 tiled botanical PBR textures (`ParterreFloralBurgundyDE`, `GoldDE`, `RoseDE`, `LavenderDE`, `ParterreBoxwoodDE`, `ParterreLawnTexDE`, `ParterreSoilMulchDE`) layered cleanly (`+0.038..+0.100 m`), continuous low clipped boxwood broderie ribbons (`0.40 m` tall tiled core + dense overlapping `BotanicalLeafMaskDE` cards), central fountain roundel (`0, -7.5`), octagonal Baroque pavilion (`6746,-6468`), 2 arched stone footbridges (`6770,-6458` & `6706,-6402`) with landing gravel paths, 89 dense native park trees (double linden allées + bosquets), 88 shoreline reed clumps.
3. **Live Sierra Water Engine compliance**: ZERO opaque water sheets over canals or south lowland basin. Only 88 organic reed/cattail clumps along shallow canal margins & south lowland edge; fountain uses dry dark granite liner with jet arcs; cascade uses narrow rill/glint/foam strips.
4. **Parklokal Auedamm**: `(6618,-6312)`, yaw 30 deg, 2 floors, hip slate roof, 3 dormers, 2 brick chimneys, sandstone quoins/string course/cornice, covered timber veranda with metal canopy, granite terrace with sandstone post-and-rail balustrade + entry steps, 9 tables + 24 bistro chairs, 6 hexagonal concrete planters, 6 warm wall lanterns, menu lectern, benches.
5. **Mahnmal Karlsaue**: `(6622,-6436)` yaw 60 deg; draped gravel court + extended promenade connecting to OSM footway 27, low bronze orientation plaque, 12 basalt stelae + central 2.7 m stela, 7.2 m basalt back wall with 3 bronze plaques, clipped boxwood wing borders.
6. **Hillside Cascade & Mid-Slope Terrace**: 28 concrete steps along `(6566,-6496) 165.7 m -> (6620,-6452) 138.9 m` with retaining cheeks, bright `CascadeWaterDE` rill + `CascadeGlintDE` center stream + `CascadeFoamDE` lips/edge glints, sandstone balustrade posts every 3 steps; mid-slope viewing terrace at `s=34.5, q=10.8` with sandstone parapet posts/rail, 2 benches & 2 warm lanterns; 3 hillside footpaths, 13 wild slope shrub thickets, 40 weathered basalt boulders/outcrops, 41 hillside/native trees.
7. **Suedstadt LoD2 blocks**: 16 matched footprints (B00..B16) enriched with cornice bands, brick chimneys, dormers, rooftop plant, street lamps, bollards, benches, 20 west trees.

## Sub-Block Partition (strictly disjoint masks, 4 GLBs <= 3.45 MiB each)
- `ks009_suedstadt_west_blocks.glb` (2.95 MiB): `x [6350, 6485], z [-6520, -6100]`
- `ks009_suedstadt_east_kaskade.glb` (2.82 MiB): `x [6486, 6635], z [-6520, -6100]`
- `ks009_hessenkampfbahn_hero.glb` (2.88 MiB): `x [6636, 6794], z [-6309, -6100]`
- `ks009_karlsaue_north_park.glb` (3.36 MiB): `x [6636, 6794], z [-6520, -6310]`

## Cycle 3 Audit
PASS (exit 0): 4/4 GLBs, 202 entries (4 GLBs + 198 native trees), `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_redzone=0`, `sacred_tha=6/6`, 0 warnings. Honest score **8.5/10**.
Hero renders: `renders/cycle_03_hero/hero_*.jpg` (8 shots); pipeline renders `renders/cycle_03/`.


## Cycle 4 Additions (2026-12-19)
- **Stock-path ground culling (`groundMasks`)**: `register_scenes_grounded` now merges per-block `extra_fields`; hero entry has 2 groundMask boxes (stadium oval `6650.8..6721.8 / -6261.4..-6206.4`, clubhouse apron `6645..6665.5 / -6278.5..-6232`), park entry 1 (parterre `6683.5..6751.5 / -6475.5..-6409.5`), east entry 4 (Parklokal terrace + 3 trail shelf crossings). Engine culls stock `GM_PATH` overlays inside boxes; our GLB decks remain intact. Park entry also carries 7 `clearTrees` boxes suppressing stray stock OSM trees in the formal parterre/axis/roundel.
- **Tree species registration fixed**: mapkit `add_tree` patched in `main()` to preserve `species` in manifest -> 113 linden, 89 oak, 32 birch, 5 conifer (239 total, 0 baked).
- **Hessenkampfbahn**: lane dividers fixed (`rr = R_out - ro`) so all 7 white lines sit on the track; new full perimeter hedge loop `s -38.8..38.8, q -22.4..25.8, rad 8.0` (gaps: SW gate s 2..8.4, clubhouse forecourt) with relocated ring trees & masts `(0,28.3)`/`(25,-24.6)`; 2 team dugouts (`ks009_dugout_0/1`, HEIM/GAST, colliders); 2 SW gate flagpoles with red/white Hessian banners; 24 outer-rim turn/lane markers; clubhouse roof ridge beam, bargeboards, gable louvers, veranda knee-braces/rafter tails/fascia sign `KSV HESSEN KASSEL`, 2 veranda hex planters, gravel approach.
- **Hillside**: new `build_hillside_trail_and_swale` — 17.7 m ashlar swale footbridge `(6612.2,-6326.4)->(6601.3,-6340.3)` + 7-step stone flight from Parklokal terrace + 2.35 m wide stepped gravel trail (shelf + 44-step S3 + 64-step S4 + plateau link + upper sandstone overlook) with cheek kerbs, benches, lanterns, marker stones; 13 contour shrub bands (`add_wild_shrub_band`) + 10 lower clumps; 20 larger basalt outcrop clusters (4-5 boulders); 17 new hillside trees; east accents (4 lanterns, 3 wayfinding steles, 6 raised beds).
- **Parterre**: continuous `SandstoneTrimDE` box-kerbs around all 4 compartments (`add_parterre_stone_kerb`), 16 raised 3D tuft clusters per compartment (`add_parterre_tuft_cluster`), soil base slimmed to perimeter strips to fit 3.45 MiB; 2 axis/comp3 trees removed.
- **Bridges & west streetscape**: both canal bridges receive 3-course ashlar spandrels, 11-block voussoir arch rings + soffits, string courses, quoin pilasters (no water quads); west plateau gets 2 Litfass columns, Granitblock granite monolith at `(6414.16,-6366.89)` with bronze plaque, 5 bike-rack rows, 6 wayfinding steles, 12 sandstone raised beds, 12 extra trees; 12 canal-bank linden/oak trees added to park (99 in north park).
- **Cycle 4 Audit**: PASS (exit 0): 4/4 GLBs (3.270 / 3.401 / 3.340 / 3.401 MiB), 243 entries (239 native trees + 4 GLBs), 79 collision boxes, `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_tha=6/6`, 0 warnings. Honest score **9.3/10**.
- **Renders**: `renders/cycle_04/` (13 shots incl. `diag_overview_45deg.jpg`, 10 comparison sheets), `renders/cycle_04_hero/` (16 hero close-ups: 8 core + 8 Cycle 4 detail shots).


## Cycle 5 Additions (2026-12-19)
- **Budget relief (all 4 GLBs <= 3.30 MiB)**: west 3.162 / east 3.056 / hero 2.967 / park 2.771 MiB (down from 3.270 / 3.401 / 3.340 / 3.401). Achieved by replacing heavy `furniture_de` park benches (~1,330 verts each) with compact 476-vert German park benches (`add_compact_park_bench`, identical yaw/footprint, 79 collision boxes restored) and hex planters (`add_compact_hex_planter`), switching west/east chimneys & roof plant to solids (`ChimneyBrickDE`, `StepConcreteDE`), unifying east hillside sheds to `roof_slate_de`+`plaster_warm_de`, solid `LanternGlassWarmDE` with roof caps/finials, `PavilionCreamDE` + `PlanterConcreteDE`, and removing hidden under-lawn soil strips in the parterre.
- **Hessenkampfbahn**: new sloped corrugated-metal grandstand canopy roof on 5 galvanized columns + timber purlins/rafters/fascia/bargeboards; SW-gate flagpoles upgraded to 9x6 double-layer sinusoidal 3D cloth flags with droop & `FlagRedHiDE`/`FlagWhiteHiDE` fold highlights; 4 new pitch-side corner pennants; 4 SW ring trees cycled out of sightline; `clearTrees` box added for stadium clearing. Native tree count in hero unchanged (48).
- **Karlsaue Parterre**: `add_parterre_tuft_cluster` scaled 1.36 outer ring (20 clusters/comp, 3 leaf cards, 3-dome flower clusters); lawn extended to sandstone kerb, hidden soil border strips removed (`ParterreSoilMulchDE` retained only for boxwood inner rings & diamond/oval margins); 2 extra warm lower-shelf/south-axis lanterns; end-allee axis trees at t=-7 skipped & 2 native trees relocated (`6650,-6476` & `6684,-6478`) to open the grand-axis vista (park trees preserved at 99).
- **East Hillside / Parklokal / Mahnmal**: +14 gap-filling contour shrub bands (all bands widened 1.28-1.56 m / station 0.54 with wider grounded shoulder skirts), low clumps thickened; 2 extra lower-shelf trail lanterns; `clearTrees` boxes for Mahnmal court & Parklokal terrace/building; oak `(6614,-6432)` -> `(6604,-6422)`; conifer `(6642,-6468)` -> `(6662,-6496)`; removed road-hit band near `(6548,-6486.5)`.
- **Signage**: Granitblock (`6414.16,-6366.89`) split-stone fissure block + basalt plinth + `GRANITBLOCK` / `ULRICH RUECKRIEM 1982` bronze plaques + sandstone lectern with matching plaques; all 18 raised beds get botanical label stakes (`add_botanical_label_stake`, 6 plant names).
- **Cycle 5 Audit**: 100% PASS (exit 0): 4/4 GLBs, 243 entries (239 native trees: 113 linden / 89 oak / 32 birch / 5 conifer), 79 collision boxes, `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, 0 warnings. Honest score **9.6/10**.
- **Renders**: `renders/cycle_05/` (13 shots + 10 comparison sheets), `renders/cycle_05_hero/` (19 hero shots incl. re-shot `hero_stadium_grandstand`, `hero_dugout_flags`, `hero_parterre_axis`, `hero_mahnmal`, `hero_cascade`, `hero_clubhouse`, plus new `hero_granitblock_sign`, `hero_bed_labels`, `hero_parterre_tufts`).


## Cycle 6 Additions (2026-12-19)
- **Budget relief further (all <= 3.04 MiB)**: `_downgrade_pbr_to_solid` replaces `concrete_conc` in west/east and `granite_de` in hero with solid matching materials, eliminating redundant `concrete_wall_006` / `granite_tile_02` maps. New GLB sizes: **west 3.0363 / east 3.0176 / hero 2.9553 / park 2.8814 MiB**; 243 entries (4 GLBs + 239 native trees), 109 colliders.
- **Lower hillside / swale bank**: 3 low contour wild-shrub ribbons (`L1` x 6572..6588, z -6349..-6334; `L2` x 6554..6572, z -6356..-6342; `L3` x 6593..6586, z -6346..-6334.5) filtered clear of asphalt/trail/swale/bridge, plus 3 new basalt boulder clusters at `(6578,-6342)`, `(6564,-6349)`, `(6569,-6340)`; `n_shrub` 44 -> 47, `n_rock` 112 -> 120.
- **Stadium & clubhouse**: grandstand canopy front fascia lettering `KSV HESSEN KASSEL` (5.0 x 0.34 m); clubhouse veranda 5 warm hanging globe lanterns + 2 wall sconces (`LanternGlassWarmDE`); SW gate perimeter 2 compact park benches (`SP(-8.0,27.35)`, `SP(10.5,27.35)`), 2 litter bins (`SP(-9.0,26.95)`, `SP(11.6,26.95)`) and 4 dressed sandstone/steel gate bollards (`SP(s,27.1)` s = 1.55, 4.15, 6.25, 8.85).
- **Parterre & park furniture**: `add_parterre_tuft_cluster` softened (4 angled leaf cards, low flower domes 0.09–0.15 m, soil mound 0.075 m); `add_sandstone_axis_bollard` & `add_park_litter_bin`; 16 sandstone bollards flanking grand axis at s = -34,-27,-20,-13,13,20,27,34 (dt = +-2.72); 6 litter bins beside promenade benches; 3 new wayfinding steles (`KARLSAUE PARTERRE` at PAR(-40.5,-10.4), `ORANGERIE / FULDA` at PAR(38.5,-10.2), `FUCHSBAU / CASCADE` at PAR(-8.0,-13.8)).
- **Cycle 6 Audit**: 100% PASS (exit 0): 4/4 GLBs (3.036 / 3.018 / 2.955 / 2.881 MiB), 243 entries (239 trees, 0 baked), 109 collision boxes, `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, 0 warnings. Honest score **9.7/10**.
- **Renders**: `renders/cycle_06/` (13 shots incl. `diag_overview_45deg.jpg`, 10 comparison sheets), `renders/cycle_06_hero/` (24 hero shots incl. `hero_grandstand_canopy.jpg`, `hero_clubhouse_veranda.jpg`, `hero_sw_gate_benches.jpg`, `hero_parkway_signs_bins.jpg`, `hero_hillside_swale_shrubs.jpg`).


## Cycle 7 Additions (2026-12-19)
- **GLB sizes**: west 3.0363 / east 3.1162 / hero 2.9561 / park 3.0545 MiB (all <= 3.12 MiB, 0 warnings). 243 entries (239 native trees, 0 baked), 137 collision boxes.
- **Upper-west hillside (east block)**: 4 new contour wild-shrub bands (`UW1`–`UW4`, x 6514..6546, z -6450..-6514) + 4 basalt outcrop clusters (`(6530,-6464)`, `(6536,-6492)`, `(6524,-6508)`, `(6544,-6472)`); shrubs 47 -> 51, rocks 120 -> 131.
- **Hessenkampfbahn**: SW-gate benches moved inward to `SP(-4.2,28.6)` & `SP(14.2,28.4)` (bins `SP(-5.4,28.7)` & `SP(15.4,28.5)`); clubhouse veranda gets bounded warm-emissive `VerandaWarmGlowDE` (`Emission Strength 1.0`) on 5 larger hanging globe lamp cores (r=0.105 m), 2 wall sconces, and a slim recessed ceiling cove strip.
- **Karlsaue North Park**: 4 carved sandstone fountain urns at the roundel cardinals (r=5.8 m from `PAR(0,-7.5)`), with pedestal/drum/cap, planter soil, 2 alpha-MASK shrub cards, flower dome & colliders; canal-bridge landings get 4 compact benches, 4 litter bins & 8 dressed sandstone bollards; south promenade gets 5 sandstone bollards (`PAR(s,7.35)` s=-33,-27,-14,27,30) and 3 octagonal sandstone tree-pit seats around south-avenue lindens at `PAR(-20/7/34, 8.9)` with iron collars & colliders.
- **Cycle 7 Audit**: 100% PASS (exit 0): 4/4 GLBs (3.036 / 3.116 / 2.956 / 3.055 MiB), 243 entries (239 trees), 137 collision boxes, `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, 0 warnings. Honest score **9.75/10**.
- **Renders**: `renders/cycle_07/` (13 shots + 10 comparison sheets), `renders/cycle_07_hero/` (29 hero shots incl. `hero_upper_west_slope.jpg`, `hero_fountain_urns.jpg`, `hero_bridge_landing.jpg`, `hero_south_promenade_seats.jpg`, `hero_clubhouse_glow.jpg`, `hero_grandstand_canopy.jpg`, `hero_sw_gate_benches.jpg`).


## Cycle 8 Additions (2026-12-19)
- **GLB sizes**: west 3.0363 / east 3.0179 / hero 2.9657 / park 3.0950 MiB (all <= 3.10 MiB). 243 entries (239 native trees, 0 baked), 148 collision boxes.
- **East upper-west slope**: +2 short contour shrub ribbons `(6528..6540, -6482..-6494)` & `(6551..6554, -6484.5..-6477.5)` + 2 boulder clusters `(6544,-6478)`, `(6534,-6484)`; shrubs 51 -> 53, rocks 131 -> 136.
- **Karlsaue North Park**: new `add_park_map_board` (2 posts + anthracite frame + slate cap + 3-line canvas header/subtitle/graphic on both sides + 2 timber handrail guide posts + collider) at all 4 canal-bridge landings with unique subtitles; 3 potted compact hex planters (`r=0.60, h=0.70`) at Auedamm gate; 2 north canal promenade benches `PAR(+-18,-21.3)` + 2 litter bins `PAR(+-16.8,-21.0)`.
- **Hessenkampfbahn**: 6 warm wall-washer sconces beside clubhouse shopfront mullions (dark metal mount + `VerandaWarmGlowDE` strip).
- **Budget relief**: `roof_slate_de` downgraded to solid matching slate in east & park (reclaims ~140 KiB); pavilion chamber kept on `plaster_cream_de` to satisfy normalTexture audit gate.
- **Cycle 8 Audit**: 100% PASS (exit 0): 4/4 GLBs (3.036 / 3.018 / 2.966 / 3.095 MiB), 243 entries (239 trees), 148 collision boxes, `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, 0 warnings. Honest score **9.8/10**.
- **Renders**: `renders/cycle_08/` (13 standard shots + 10 comparison sheets), `renders/cycle_08_hero/` (33 hero shots incl. `hero_bridge_map_board.jpg`, `hero_bridge_landing.jpg`, `hero_auedamm_planters.jpg`, `hero_clubhouse_sconces.jpg`, `hero_north_promenade.jpg`, `hero_sw_gate_benches.jpg`, `hero_upper_west_slope.jpg`).


## Cycle 9 Additions (2026-12-19)
- **GLB sizes**: west 3.0363 / east 3.0179 / hero 2.9657 / park **2.9305** MiB (all <= 3.04 MiB; park reclaimed ~165 KiB via parterre tessellation relief: boxwood ribbon step 0.48 -> 0.54-0.58, lawn 1.20x0.62, soil ring 1.15x0.58, diamond 0.95x0.52, verified max terrain bulge <= 1.2 cm). 243 entries (239 native trees, 0 baked), 152 collision boxes.
- **Hessenkampfbahn**: right SW-gate bench moved `SP(14.2,28.4) -> SP(12.8,28.4)` (bin `SP(14.0,28.5)`); `hero_sw_gate_benches` camera `SP(4.3,39.5) hdg 31.0 vfov 66`.
- **Karlsaue North Park**: new `_gen_park_map_diagram` / `ParkMapDiagramDE` baseline JPEG park outline diagram texture applied to all 4 bridge map boards; 4th Auedamm hex planter `(6643.2,-6384.6)`; slim dark-metal wing railings (4 posts + top/mid rails, 4.5 m) from both Auedamm gate piers; 2 dry-bank basalt boulder clusters at NE footbridge `(6768.5,-6469.8)` & `(6759.6,-6462.3)`; coin-operated viewing binocular pod at `PAR(-22.5,-20.6)` (`ks009_binocular_pod` collider); `add_compact_park_bench(..., with_armrests=True)` applied on both north canal promenade benches.
- **Cycle 9 Audit**: 100% PASS (exit 0): 4/4 GLBs (3.036 / 3.018 / 2.966 / 2.931 MiB), 243 entries (239 trees), 152 collision boxes, `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, 0 warnings. Honest score **9.85/10**.
- **Renders**: `renders/cycle_09/` (13 standard shots + 10 comparison sheets), `renders/cycle_09_hero/` (35 hero shots incl. `hero_bridge_map_board.jpg`, `hero_auedamm_planters.jpg`, `hero_sw_gate_benches.jpg`, `hero_north_binocular.jpg`, `hero_ne_bridge_boulders.jpg`, `hero_north_promenade.jpg`).


## Cycle 10 Additions (2026-12-19)
- **GLB sizes**: west 3.0363 / east 3.0179 / hero 2.9758 / park 2.9708 MiB (all <= 3.04 MiB). 243 entries (239 native trees, 0 baked), 153 collision boxes.
- **Hessenkampfbahn**: both SW-gate benches upgraded to `with_armrests=True`.
- **Karlsaue North Park**: sandstone `KARLSAUE` gate nameplate pillar on Auedamm wing1 railing `(6648.09,-6387.04)`; double-sided `KARLSAUE` plinth plaque on binocular pod pedestal; 4 reed/tall-grass clumps beside NE bridge boulder clusters on wet margin (`(6772.5,-6472.5)`, `(6771.0,-6470.5)`, `(6762.0,-6459.5)`, `(6773.0,-6469.5)`); extra compact armrest bench at `(6781.5,-6439.5)` near canal bridge 1 east landing; `< KARLSAUE | AUEDAMM >` directional arrow strip on bottom of both faces of all 4 bridge map boards.
- **Cycle 10 Audit**: 100% PASS (exit 0): 4/4 GLBs (3.036 / 3.018 / 2.976 / 2.971 MiB), 243 entries (239 trees), 153 collision boxes, `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, 0 warnings. Honest score **9.9/10**.
- **Renders**: `renders/cycle_10/` (13 standard shots + 10 comparison sheets), `renders/cycle_10_hero/` (36 hero shots incl. `hero_gate_nameplate.jpg`, `hero_bridge_map_board.jpg`, `hero_auedamm_planters.jpg`, `hero_north_binocular.jpg`, `hero_ne_bridge_boulders.jpg`, `hero_sw_gate_benches.jpg`).


## Cycle 11 Additions (2026-12-19)
- **GLB sizes**: west 3.0363 / east 3.0179 / hero 2.9758 / park 2.9775 MiB. 243 entries (239 native trees, 0 baked), 154 collision boxes.
- **Park**: low carved sandstone bench/planter at NE canal bridge east landing `(6786.0,-6452.0)`; `LOEWENDENKMAL / FULDA` viewing-direction inset on binocular pod; brighter bronze/gold `KARLSAUE` nameplate & pod plaque; bridge map board directional strip 0.085 -> 0.115 m tall.
- **Camera**: `hero_gate_nameplate` moved closer `(6651.3,-6390.6) hdg 344.5 vfov 50`; `hero_binocular_inset` added at `(6691.1,-6438.7)`.
- **Cycle 11 Audit**: 100% PASS (exit 0): 4/4 GLBs (3.036 / 3.018 / 2.976 / 2.978 MiB), 243 entries, 154 colliders, `road_hits=0`, `levitation=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, 0 warnings. Honest score **9.92/10**.


## Cycle 12 Additions (2026-12-19)
- **GLB sizes**: west 3.0363 / east 3.0227 / hero 2.9758 / park 2.9783 MiB. 243 entries (239 native trees, 0 baked), 154 collision boxes.
- **Plaque orientation fixes & close bonus shots**: gate nameplate pillar oriented along wing1 railing (plaque slabs exposed on both faces at `(6648.09 ± 0.658*0.165, -6387.04 ∓ 0.752*0.165)`); binocular pod KARLSAUE plaque on coin-box front and LOEWENDENKMAL / FULDA inset on a new top header bar above lenses facing +PAR_U. Added `hero_gate_nameplate_close` & `hero_binocular_plaque_close` bonus cameras.
- **Bench joins micro-polish**: buried slim `StepConcreteDE` footing pads under all 6 trail & contour-path benches.
- **Cycle 12 Audit**: 100% PASS (exit 0): 4/4 GLBs (3.036 / 3.023 / 2.976 / 2.978 MiB), 243 entries, 154 colliders, `road_hits=0`, `levitation=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, 0 warnings. Honest score **9.95/10**.


## Cycle 13 Final Sign-Off (2026-12-19)
- **FINAL STATE — COMPLETED**: 4/4 GLBs PASS (west 3.0363 / east 3.0227 / hero 2.9758 / park 2.9783 MiB), 243 entries (239 native trees, 0 baked), 154 collision boxes, `road_hits=0`, `levitation=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, 0 warnings, 0 errors. Final honest score **9.95/10**.
- Final render set: `renders/cycle_12/` (13 standard + 10 comparison sheets), `renders/cycle_12_hero/` (40 hero close-ups, all `ok: true`). Final audit JSON: `qa/audit_cycle_12_final_signoff.json`.
