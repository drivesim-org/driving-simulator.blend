# KS-038 — Bugasee / Fuldaaue (Tier 2, Waldau) Architectural Notes

## Ground Truth Summary
- **Bounding Box**: `[6600, 7500, -4850, -4250]` (900 m × 600 m), anchor `[7215, -4475]`, terrain_y anchor `140.16 m`, relief `136.2 m` (Bugasee lakebed) to `155.77 m` (East Fuldaaue hill at `7398, -4584`).
- **Existing landmark superseded**: `['kassel_bugasee_fuldaaue']`.
- **Roads**: 28 FSB road segments; primary roads along NE/E border (Sandershaeuser Strasse / Waldau industrial edge), park service roads around Seglerheim (`7150..7225, -4500..-4370`), hill park road (`7309,-4367 -> 7402,-4516`).
- **Buildings**: 39 LoD2/OSM matched buildings:
  - **East shore Seglerheim complex** (`7130..7190, -4503..-4434`): 6 multipolygon members (`index 2,8,23,24,26,28`, 59-pt outer ring) plus adjacent boathouses/club buildings (`4,7,9,10,15,16,17,19,20,25,27,30,31,32,33,34`), heights 3.2–13.2 m. Real site is Seglergaststaette / Kassel Palast (Fuldaaue 9) with lakeside terrace.
  - **NW Bugasee shore** (`6762..6776, -4761..-4741`): wooden weather shelter + WC/utility building.
  - **North / NE Waldau edge** (`7348..7490, -4344..-4254`): commercial/industrial halls including POLYMA Energiesysteme GmbH Werk 2 (`7490.3, -4280.4`, 1304 m2, 9.3 m), large halls at `7409,-4289` (825 m2) and `7449,-4284` (212 m2).
- **Open Space**: Bugasee occupies the central-west basin (`x < ~7190`, `z -4840..-4500`, water/lakebed ~136.2–137.5 m, shoreline ~138.5–139.5 m). East Fuldaaue rises steeply to a wooded 155 m viewpoint hill (`7385, -4590`). Fuldaseen NVV bus stops at `(7323, -4395)` and `(7298, -4352)`.

## Reference Photo Findings
- `commons_01.jpg` ("Buga See" im Maerz): sunset lakeside vista, calm reflective water, reed/hedge margins, low timber shoreline edge, distant flat park horizon and tree silhouettes.
- `commons_03.jpg` (Buga-See, Waldau): wide open lake basin under blue sky with green Fuldaaue park banks, mature trees, shoreline walking paths.
- `commons_06.jpg` (Waitzstrasse 2a, Waldau): light plaster/industrial commercial building with ribbon-like windows / yard edge near Waldau north border.
- `aerial_dop20.jpg`: Bugasee open water basin west/center-west; dense green parkland east & south; Seglerheim pavilion cluster at east shore; rectilinear industrial/commercial roofs in NE corner; park road winding NE-SW through hill.

## Cycle 1 Sub-Block Plan (3 GLBs, <= 2.20 MiB each, disjoint masks)
1. **`ks038_bugasee_north_shore.glb`** (mask `[6600.5, 7005.0, -4849.5, -4250.5]`):
   - NW wooden weather shelter & WC pavilion (`6763, -4759`), NW timber viewing pier (`6785, -4740`), reed-margin organic hedges, lakeside park benches, native `tree_*_lod1` trees.
2. **`ks038_bugasee_seglerheim.glb`** (mask `[7005.5, 7379.5, -4849.5, -4410.5]`):
   - Bespoke Seglerheim Pavilion + lakeside terrace (`7156, -4459`), boathouse cluster via `kbk.add_lod2_building`, West T-pier (`7120, -4464`), South observation pier with roofed lookout (`7048, -4522`), Lake Outlet timber footbridge (`7020, -4528`), South lakeside sundowner deck (`7245, -4575`), wooden boardwalk, benches, organic hedges, trees.
3. **`ks038_fuldaaue_waldau.glb`** (masks `[7005.5, 7499.5, -4409.5, -4250.5]` and `[7380.5, 7499.5, -4849.5, -4410.5]`):
   - Fuldaseen bus stops (NVV pylons + shelters), Fuldaaue park entrance, East hill viewpoint pavilion (`7385, -4590`), NE Waldau industrial/commercial buildings via `kbk.add_lod2_building`, park paths, benches, hedges, trees.

## Cycle 1 Defect Log
- Shorelines are too mown/clean vs. lush reed belts in `commons_01.jpg`/`commons_03.jpg`.
- Seglerheim slip and NW bay pier lack moored dinghies/buoys and stronger glazed restaurant facade/terrace detail.
- NE Waldau halls (POLYMA etc.) need cladding variation, roof monitors, loading docks, and yard hedges.
- East hill slope around timber stairs is under-vegetated.
- Fuldaseen stops need bike racks, bins, and trail signage.
- All 3 GLBs pass format & FSB checks (sizes 1.51 / 2.19 / 2.06 MiB, road_hits=0, levitation=0, wheel_sink=0); global audit flags are external KS-003/KS-026 entries.

---

## Cycle 2 Update (6 Sub-Block GLBs, all <= 2.20 MiB)
- **Sub-block layout (strictly disjoint masks inside `[6600,7500,-4850,-4250]`):**
  1. `ks038_bugasee_north_shore.glb` — mask `[6600.5,7004.5] x [-4849.5,-4250.5]` (1.820 MiB): NW shore shelter/WC/pier/pier2 + NEW lush MASK reed/willow belts (NW bay, north bank, west margin, SW shore) + 7 moored curved-hull sailing/rowing dinghies + 12 marker buoys.
  2. `ks038_seglerheim_hero.glb` — mask `[7005.5,7315.0] x [-4478.2,-4410.5]` (2.165 MiB): Seglerheim north clubhouse cluster + NEW bespoke glazed conservatory veranda (2 bays) with `SEGLERGASTSTAETTE` fascia signage + NEW timber pergola dining deck (3 tables, parasols, rails) + upgraded lower lakeside terrace (4 tables, conical parasols, planters) + West T-pier + 6 moored boats + 8 buoys + Park entrance sign + East shore reed belts.
  3. `ks038_bugasee_south_bay.glb` — mask `[7005.5,7315.0] x [-4849.5,-4479.2]` (2.109 MiB): South boathouses/club halls + slip-pier + 6 moored boats + 10 buoys + South observation pier/gazebo + arched south-bay footbridge + NEW SE/E shoreline wild_shrub_slope reed belts (5 runs).
  4. `ks038_fuldaaue_hill.glb` — mask `[7316.0,7499.5] x [-4849.5,-4410.5]` (0.551 MiB): Hill viewpoint pavilion + hillside stairs + NEW 15 organic hillside shrub clusters + NEW mid-slope lower terrace viewing bench pad.
  5. `ks038_fuldaaue_stops.glb` — mask `[7005.5,7359.5] x [-4409.5,-4250.5]` (1.174 MiB): Fuldaseen toilets + 2 NVV stops with NEW waiting aprons, 4-loop bike racks, waste bins, trail markers, benches, recycling bank, lamp rows, trees.
  6. `ks038_waldau_industry.glb` — mask `[7360.5,7499.5] x [-4409.5,-4250.5]` (1.823 MiB): NE Waldau industrial halls (POLYMA Werk 2 idx 5, 38, 37, 3, 12) with NEW contrasting brick/metal cladding bands & pilasters, roof monitors with glazed skylights + ventilators, loading dock doors/ramps/canopies/bollards, yard hedges, trees.
- **Water & grounding conventions**: `WATER_Y=136.78 m` (exact Bugasee surface matching wave43 preview plane); boats/buoys sink via submerged keel/chain + concrete sinkers to `<=135.82 m` -> strictly 0 levitation. Vegetation belts use `BotanicalLeafMaskDE`/`BotanicalLeafDarkDE` foliage cards (alphaMode="MASK", no opaque hedge cores).
- **Cycle 2 Audit**: 100% PASS, 6/6 GLBs, 73 entries (incl. native trees), road_hits=0, levitation=0, wheel_sink=0, mask_overlaps=0. Honest score 7.9/10.

---

## Cycle 3 Update (6 Sub-Block GLBs, all <= 2.20 MiB; Sierra Water Engine clean)
- **Sierra Water Engine compliance**: Confirmed **zero opaque flat blue water overlay sheets** in builder; native FSB `COVER_WATER` is fully exposed so DriveSim 3.0.0 real-time planar reflections, Beer-Lambert depth optics, caustics, and dusk golden glint show around all 19 moored dinghies and 30 marker buoys. `WATER_Y = 136.78 m` remains the vertical datum for hulls/buoys/submerged sinkers.
- **Cycle 3 sub-block sizes & features (same strictly disjoint masks):**
  1. `ks038_bugasee_north_shore.glb` — **1.847 MiB** (36,715 verts / 20,278 tris): lower second-row interleaved waterline marsh-grass/reed cards closing 2.35 m station gaps; 7 moored dinghies upgraded with 8-scheme varied hull/trim/tarp palette.
  2. `ks038_seglerheim_hero.glb` — **1.888 MiB** (41,483 verts / 23,398 tris): main glazed veranda relocated to true lake-facing facade of Seglerheim wing `idx 32` (`u=13.0..24.5`, floor 139.64 m, eave 148.66 m, ridge 150.30 m) with true triangular transom glazing (`add_tri_world`), king-post mullions, timber bargeboards & apex finial; 5-bay timber pergola dining deck (`u=13.0..24.5`, `v=3.62..7.90`, deck 139.40 m); compact secondary glazed bay on `idx 28` west facade clear NW bay (`u=35.6..39.25`, floor 140.36 m); `idx 28` hip roof upgraded with 2 shed dormers (`uc=12.0, 26.5`), 3 west-slope framed skylights (`u=17.6, 20.7, 23.8`), and 2 brick chimneys with stone caps & dual terracotta flue pots; 6 moored boats with varied palette; lower second reed row.
  3. `ks038_bugasee_south_bay.glb` — **2.178 MiB** (41,698 verts / 23,116 tris): bespoke timber dinghy launch rack near slip-pier `(7146.6,-4492.3,-37.7)` (4x2 buried posts, 2-tier transverse cradles with chocks, 3-level rails, knee braces, sleeper skids, 2 dinghies + 2 oars); varied boat palette; lower second reed row along SE/E shoreline. *Note: near 2.20 MiB cap — trim before Cycle 4 additions.*
  4. `ks038_fuldaaue_hill.glb` — **0.584 MiB** (11,989 verts / 6,088 tris): organic hill shrub clusters (inherit safely grounded default `lower_row=True`), 27 native trees.
  5. `ks038_fuldaaue_stops.glb` — **1.218 MiB** (17,616 verts / 8,974 tris): flush `TactilePavingDE` tactile guidance strip + 3 raised ribs along roadside edge of both waiting aprons; `add_timetable_vitrine()` (timber/steel post frame, rain hood, baseline SOF0 NVV timetable texture `ShopSign_ks038_timetable`, reflective `SkylightGlassDE` cover) at stop0 `(7330.8,-4397.2)` and stop1 `(7305.0,-4346.6)`; 8 extra native street-side trees (`birch`/`linden`/`oak`) around Fuldaseen stops (Block 5 trees: 16 total).
  6. `ks038_waldau_industry.glb` — **2.062 MiB** (48,782 verts / 25,484 tris): `add_waldau_rooftop_hvac()` on all 5 industrial halls (2 HVAC casings/hall with skid rails, fan shrouds/grilles, intake louvers, electrical box + 2–3 galvanized vent stacks with flashing curbs, conical rain cowls & caps); 4 shipping containers (blue/rust/green/ochre, 8 corrugated side ribs, end doors with 4 lock bars, corner castings on buried sleepers) + 6 pallet stacks (stacked Euro pallets, shrink-wrapped strapped cargo, sacks on concrete pads).
  - **Cycle 3 Audit**: 100% PASS (exit 0), 6/6 GLBs <= 2.20 MiB, 81 entries (6 GLBs + 75 native trees), road_hits=0, levitation=0, wheel_sink=0, mask_overlaps=0, 0 warnings. Honest score **8.6/10**.

---

## Cycle 4 Update (6 Sub-Block GLBs, all <= 2.20 MiB; 8K60 Sierra Water Showcase Ready)
- **Sierra Water Engine compliance**: Confirmed **zero opaque flat water overlay sheets** in builder; native FSB `COVER_WATER` is fully exposed so DriveSim 3.0.0 planar reflections, caustics, and dusk glint render cleanly. Open central lake basin (`x=6820..7120, z=-4780..-4450`) remains completely unobstructed by piers, boats, or reed belts.
- **Cycle 4 sub-block sizes & features (same strictly disjoint masks):**
  1. `ks038_bugasee_north_shore.glb` — **1.831 MiB** (36,715 verts / 20,278 tris): NW bay overlapping buoy moved `(6812,-4698)->(6790,-4688)` and dinghy `(6816,-4676)->(6800,-4680)` clear of shoreline reeds.
  2. `ks038_seglerheim_hero.glb` — **1.912 MiB** (42,429 verts / 23,890 tris): `add_veranda_pergola_stairs_and_ramp()` closed 2-riser timber stair flight bridging 0.24 m veranda-to-pergola step (`u=13.0..24.5`) + south-edge accessible 10% timber transition ramp (`u=24.5..27.40`, landing pad at 139.70 m, opening in south perimeter rail `v=5.35..7.05`).
  3. `ks038_bugasee_south_bay.glb` — **2.068 MiB** (38,216 verts / 21,840 tris; compact 6-tri/window framed THA7 facades with 3D sills on all 4 faces): 6 timber slip-edge mooring bollards (`add_mooring_bollard`: buried oak piling, iron cap & ring loop, coiled hemp rope wrap + tail) along Seglerheim slip-pier edge.
  4. `ks038_fuldaaue_hill.glb` — **0.701 MiB** (14,461 verts / 7,324 tris): `add_hill_map_board()` trailside park-map & interpretive signboard at lower stair landing `(7328.8,-4558.0)` (`SignHillMapDE` map poster, twin buried timber posts, sloped lectern panel, dark timber frame, protective rain cap); **fixed Cycle 2/3 hillside shrub elevation** (`ground_offset=1.0` anchors foliage flush to 145–156 m hillside terrain rather than hidden at 136.78 m), relocated H01 clear of bench pad + 20 new woodland-edge thickets ringing summit pavilion (35 clusters, 75 native trees total).
  5. `ks038_fuldaaue_stops.glb` — **1.443 MiB** (23,368 verts / 11,774 tris): timetable vitrines upgraded with `SignRouteBladeDE` (`NVV 10 | 16 BUSLINIEN / FULDASEEN WALDAU`) double-sided header blades above rain hood + full-height dark ribbed rear cladding (`DockDoorDE` panel, `PavilionRoofDE` horizontal ribs, `PlaqueMetalDE` seam battens); road-parallel waiting aprons (Stop0 yaw 96°, Stop1 yaw 114°) with full 2-bay NVV glass bus shelters (`add_baunatal_bus_shelter`, yaw 84°/66°, 0 asphalt hits/0 levitation).
  6. `ks038_waldau_industry.glb` — **2.123 MiB** (50,356 verts / 26,496 tris): painted yard parking bays (`add_yard_bay_zone` x4: white dividers `PaintLineWhiteDE`, yellow edge lines `PaintLineYellowDE`, blue diagonal hatched strips `PaintHatchBlueDE`) + 2 blue/white hatched pedestrian safety corridors (`add_yard_hatch_corridor`) + 6 galvanized LED yard lamps (`de_galv_led`, 7.2 m) clear of asphalt pads and containers.
- **Cycle 4 Audit**: 100% PASS (exit 0), 6/6 GLBs <= 2.20 MiB, 81 entries (6 GLBs + 75 native trees), road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, 0 warnings. Honest score **9.1/10**.

---

## Cycle 5 Update (6 Sub-Block GLBs, all <= 2.20 MiB; 250 Mixed Native Trees & SE Sandstrand Hero Complex)
- **Sierra Water Engine compliance**: Confirmed **zero opaque flat water overlay sheets** in builder; native FSB `COVER_WATER` fully exposed. Central lake basin (`x=6820..7120, z=-4780..-4450`) completely unobstructed for 8K60 planar reflections & caustics.
- **Cycle 5 sub-block sizes & features (same strictly disjoint masks):**
  1. `ks038_bugasee_north_shore.glb` — **1.931 MiB** (42,087 audit verts / 21,894 tris): 50 mixed native trees (oak/linden/birch/conifer); 2 floating berth lanterns, 2 red/green channel nav buoys, 5 pier cleats with coiled rope, 5 shoreline boulder clusters, 2 driftwood logs.
  2. `ks038_seglerheim_hero.glb` — **2.172 MiB** (52,825 audit verts / 28,096 tris): 23 mixed native trees; lower terrace expanded to 6 dining tables + 4 lantern posts; new 2-post oak ramp gateway portal (`SEGLERGASTSTAETTE` double-sided sign + warm hanging lantern); 2 `TAGESKARTE` A-frame menu boards; 2 bollard lanterns; `SEGLERHEIM STEG` pier-entry sign; 3 moored tender dinghies with mooring lines/fenders/outboards; 5 west T-pier cleats, 3 pier lantern posts, 3 floating berth lights, 2 channel nav buoys (red/green) at west T-pier mouth.
  3. `ks038_bugasee_south_bay.glb` — **2.174 MiB** (44,679 audit verts / 23,558 tris): 36 mixed native trees; 2 channel nav buoys at south slip-bay mouth; 3 floating berth lights (including observation pier); 3 slip-pier cleats; lifebuoy station at observation gazebo; 5 shoreline boulder clusters, 2 driftwood logs.
  4. `ks038_fuldaaue_hill.glb` — **1.492 MiB** (34,379 audit verts / 17,320 tris): 92 mixed native trees; **NEW Bugasee SE Sandstrand & DLRG / Strandbar hero complex**: terrain-draped warm/wet sand apron (`BeachSandWarmDE`/`BeachSandWetDE`), beach volleyball court + match balls + scoreboard, DLRG lifeguard watchtower, bespoke red/white DLRG hut (`SignDlrgDE`), `STRANDBAR BUGASEE` kiosk with sun sails/festoon lights/bar stools/menu A-frames, 4 picnic tables (3 parasols), 2 changing cabins, 2 windbreak screens, freshwater shower post, `SignBeachRulesDE` rules board, 4 red/yellow flagpoles, 10 boulder clusters, 4 driftwood logs, cove-flanking reed belts, 3 benches.
  5. `ks038_fuldaaue_stops.glb` — **1.663 MiB** (29,291 audit verts / 14,358 tris): 35 mixed native trees; 3 extra park benches, 3 planters, waste bin, 2 trail markers.
  6. `ks038_waldau_industry.glb` — **2.123 MiB** (51,704 audit verts / 26,496 tris): 14 mixed native trees on industrial perimeter.
- **Cycle 5 Audit**: 100% PASS (exit 0), 6/6 GLBs <= 2.20 MiB, **256 entries** (6 GLBs + 250 native trees: 87 oak, 79 linden, 55 birch, 29 conifer), road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, tree_close_outside=0, 0 warnings. Honest score **9.4/10**.

---

## Cycle 6 Update (All 6 Sub-Block GLBs <= 2.12 MiB; 280 Entries / 274 Native Trees; Golden PBR Sandstrand, Strandbar Pergola/Festoons, Seglerheim Sky-Windows & Awning, 11.7 m Buoy Gate, clearTrees)
- **Builder**: `sectors/KS-038/build/build_ks_038.py` (now calls `_prepare_ks038_tex_cache()` at start of `main()`, prunes `BuildingHandle.faces` aliases in `add_kbk_bld`, and attaches engine `clearTrees` via `_apply_clear_trees()` after `kbk.register_sector_scenes`).
- **Local texture cache**: `sectors/KS-038/build/tex_cache_opt/` (40 files, ~640 KiB): 256 px max-dim PBR cap; bright sky-reflective 2x2 `mk_tha7_windows_dark_de.jpg` (6.8 KiB); custom `sand_warm/sand_damp/sand_wet/sand_edge` diffuse+normal PBR maps; `gravel` PBR; RGBA `foam_mask.png` (4.6 KiB); downscaled alpha cutouts; tiny placeholder for unused `mk_cycle_crossing_red_de.jpg`.
- **Custom material recipes**: `BeachSandWarmTexDE`, `BeachSandDampTexDE`, `BeachSandWetTexDE`, `BeachSandEdgeDE`, `TerraceGravelTexDE` (Principled PBR), `BeachSwashFoamDE` (alpha clip GREATER_THAN 0.35, roughness 0.30 / spec 0.36, non-emissive, double-sided).
- **Cycle 6 sub-block sizes & features (same strictly disjoint masks):**
  1. `ks038_bugasee_north_shore.glb` — **1.719 MiB** (42,339 verts / 22,152 tris): 70 mixed native trees (incl. 20 new far-west rim trees `x=6603..6635, z=-4764..-4686`); 8 `clearTrees` boxes suppressing stock FSB water trees; unchanged piers, reed belts, boats, buoys, berth lanterns, cleats.
  2. `ks038_seglerheim_hero.glb` — **2.113 MiB** (48,821 verts / 26,094 tris; reclaimed 60 KiB): 23 native trees; idx28 generic shopfront removed, idx28/32 facades now deduplicated single-pass framed windows with bright sky THA7 glass; glazed veranda fascia sign enlarged (8.6 x 0.86 m, 1024x128 texture, raised to eave top, double-sided) + burgundy-red & cream 8-stripe Markise awning with cassette, valance, drop bar & folding arms above the pergola roof; channel nav-buoy gate widened to 11.7 m: red `(7120,-4484)` & green `(7109,-4480)` in open bay water; marker buoy `(7118,-4482)` relocated to `(7128,-4487)`. `diag_seglerheim_01` camera moved to `(7106,-4486,hdg 136,pitch -3.5,vfov 66)`.
  3. `ks038_bugasee_south_bay.glb` — **1.743 MiB** (41,600 verts / 22,160 tris; reclaimed 441 KiB): 36 native trees; 12 `clearTrees` boxes suppressing 12 stock FSB water trees; unchanged slip-pier, bollards, boats, observation pier/gazebo, footbridge, reeds.
  4. `ks038_fuldaaue_hill.glb` — **1.972 MiB** (42,663 verts / 22,174 tris): 96 native trees (4 new cove-perimeter trees); **Sandstrand & Strandbar Cycle 6 overhaul**: terrain-draped organic golden beach apron (`add_terrain_draped_beach_apron`, 14 cols, smooth Catmull boundary, warm/damp/wet/pebble bands, 26 dune-grass tufts), alpha-MASK swash foam ribbon (`add_foam_strip_quads`), 5 towels (`add_beach_towel`), 4 sunshades (`add_beach_sunshade`), timber windsurf/SUP & kayak rack (`add_watersports_rack` at `7412.5,-4782.0`), 5 rounded curved driftwood logs (`add_tube_world` + rewritten `add_driftwood_log`); Strandbar roof sign double-sided 4.0 x 0.62 m with 3 gooseneck lamps, 8x8 scalloped `TerraceGravelTexDE` pad, 6-post timber pergola with footings/cap lanterns, 6 festoon swags with warm bulbs, chalkboard A-frame easel (`SignChalkboardDE`); 3 `clearTrees` boxes (full beach/Strandbar cove, kiosk core, SW water-tip tree).
  5. `ks038_fuldaaue_stops.glb` — **1.415 MiB** (29,075 verts / 14,250 tris): 35 native trees; unchanged NVV stops, shelters, vitrines, aprons, furniture.
  6. `ks038_waldau_industry.glb` — **1.950 MiB** (47,164 verts / 24,226 tris): 14 native trees; unchanged halls, roof monitors, docks, yard bays, lamps.
- **Cycle 6 Audit**: 100% PASS (exit 0), 6/6 GLBs <= 2.12 MiB, **280 entries** (6 GLBs + 274 native trees: 95 oak, 86 linden, 61 birch, 32 conifer), road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, Baunatal overlaps=0, sacred THA 6/6 intact, 0 warnings, 0 baked trees/colliders/SOF2/WebP/Draco. Honest score **9.6/10**.
- **Cycle 6 diagnostics**: `renders/cycle_06/diag_sandstrand_01.jpg`, `diag_sandstrand_02.jpg`, `diag_sandstrand_03.jpg`, `diag_strandbar_01.jpg`, `diag_seglerheim_01.jpg`, `diag_sandstrand_aerial.jpg` (cams in `qa/extra_diags_cycle_06.json`), plus standard 11 renders and 7 comparison sheets.

- **Cycle 7 updates (honest score 9.7/10)**:
  - **GLB sizes** (all <= 2.02 MiB, generous headroom under 2.50 Tier-2 / 2.12 target): north_shore **1.6435 MiB** (39,371 v / 22,620 tris), seglerheim_hero **2.0125 MiB** (43,183 v / 26,194 tris), south_bay **1.6377 MiB** (37,005 v / 22,160 tris), fuldaaue_hill **1.9930 MiB** (41,872 v / 23,308 tris), fuldaaue_stops **1.2645 MiB** (28,301 v / 14,250 tris), waldau_industry **1.9002 MiB** (45,816 v / 24,226 tris). Audit 100% PASS, 0 errors/warnings, **280 entries** (6 GLBs + 274 native trees).
  - **Seglerheim**: new `MarkiseRedDE`/`MarkiseCreamDE`/`MarkiseTealDE` mats; 10-stripe crimson/cream Markise extended to v=8.25 with bold 0.35 m striped valance; fascia sign enlarged to 10.4 x 1.04 m (1280x128) raised above eave with 3 downlight globes; new close camera `diag_seglerheim_veranda_01` (7124.9,-4461.8, hour 16.0).
  - **Strandbar**: roof sign 5.2 x 0.82 m (800x128) + new `SignStrandbarSideDE` side fascia sign on `-u` end wall.
  - **Sandstrand**: terrain-envelope apron (`z_step=1.25, x_cols=16, lift=0.038`, 3x3 +/-0.55 m max), SW extended to z=-4860; warmer sand palette, glossy wet band (rough 0.22/spec 0.50), rewritten denser lacy foam mask, 2.5 m foam strip, 38 dune-grass tufts; SW green slivers eliminated.
  - **clearTrees & radii**: MapScene radii north_shore/hero/hill -> 300 m; north_shore clearTrees 8 -> 13 (+5 lake-edge boxes) -> total 28 boxes (hill 3, north 13, south 12).
  - **Far-west sailboats**: 2 tiny sail dinghies at (6680,-4822) & (6668,-4806); new diag cam `diag_west_bay_01` (6742,-4776, hdg 302).
  - **Cycle 7 diagnostics**: `diag_sandstrand_01..03`, `diag_sandstrand_sw_01`, `diag_strandbar_01`, `diag_seglerheim_01`, `diag_seglerheim_veranda_01`, `diag_west_bay_01`, `diag_sandstrand_aerial` + standard renders & 7 comparison sheets.

- **Cycle 8 updates (honest score 9.8/10)**:
  - **GLB sizes** (ALL 6 <= 2.08 MiB): north_shore **1.6435 MiB** (43,221 GLB verts / 22,620 tris, radius 420 m, clearTrees 13), seglerheim_hero **2.0125 MiB** (48,985 verts / 26,194 tris, radius 360 m), south_bay **1.6377 MiB** (41,600 verts / 22,160 tris, radius 270 m, clearTrees 13), fuldaaue_hill **2.0728 MiB** (47,373 verts / 24,674 tris, radius 380 m, clearTrees 3), fuldaaue_stops **1.2658 MiB** (29,075 verts / 14,250 tris, radius 240 m), waldau_industry **1.9002 MiB** (47,164 verts / 24,226 tris, radius 240 m). Audit 100% PASS, 0 errors/warnings, **280 entries** (6 GLBs + 274 native trees).
  - **Sandstrand**: cover-aligned apron inner edge (`_beach_cov_xw_table` reading FSB `cov` COVER_WATER=17 boundary), dual-diagonal poke-relaxation (4x4+4 grid, 28 iters, +4 mm envelope margin) -> zero grass poke-through (central-sand green px 117 -> 10); 3-column swash foam ribbon + denser/brighter lacy foam mask (rough 0.20/spec 0.50, cutoff 0.30); wet-sand micro specular streaks (rough 0.16/spec 0.60); dune-grass tufts rooted on apron surface; 11 towels (+5 new), 7 sunshades (+3 new), 8 striped beach balls (+6 new `add_beach_ball`).
  - **Strandbar**: 3 roof-eave-to-pergola-beam festoon spans with warm bulbs & eye-bolt brackets; side fascia sign mounting rails, 4 brackets, gooseneck wash lamp; new diag cam `diag_strandbar_side_01`.
  - **Seglerheim**: warmer/brighter `MarkiseRedDE` (1.00,0.165,0.095) & `MarkiseCreamDE` (0.99,0.94,0.80); `diag_seglerheim_veranda_01` (hour 16.0) red mean RGB (210,99,76) vs C7 (204,77,64).
  - **clearTrees far-LOD**: verified C++ radiusScale 1.15/1.50 streaming with probe renders at 305-420 m (no tree leakage); radii 420/360/380/270/240/240; added lone SW open-water stock-tree box (7198.9,-4591.1) -> 29 total boxes.
  - **Cycle 8 diagnostics**: `diag_sandstrand_01..03`, `diag_sandstrand_sw_01`, `diag_sandstrand_aerial`, `diag_strandbar_01`, `diag_strandbar_side_01`, `diag_seglerheim_01`, `diag_seglerheim_veranda_01`, `diag_west_bay_01` + standard renders & 7 comparison sheets.

- **Cycle 9 updates (honest score 9.85/10)**:
  - **GLB sizes** (ALL <= 2.08 MiB): north_shore 1.6435 MiB, seglerheim_hero 2.0116 MiB, south_bay 1.6689 MiB (42,505 GLB verts / 22,647 tris, +2 east-cove rowboats & marker buoy), fuldaaue_hill **2.0770 MiB** (48,402 verts / 25,276 tris; +rescue-ring stand, +2 sandcastles, 192px gravel & q78-84 signs), stops 1.2658 MiB, waldau_industry 1.9002 MiB.
  - **Sandstrand**: `add_beach_rescue_ring_stand` (yellow DLRG board, red frame, orange/white lifebuoy torus, concrete footing) at `(7381.6,-4809.0)`; `add_sandcastle` (stepped plinth, 4 bastions, keep, red pennant, red bucket, yellow spade, warm golden `SandCastleDE` 0.88/0.63/0.33) at `(7387.8,-4834.2)` & `(7388.9,-4833.3)`.
  - **South Bay**: 2 moored wooden rowboats at `(7296,-4788)` & `(7307.5,-4779.5)` + `BuoyOrangeDE` marker buoy `(7301.8,-4784.2)` in open far-east cove water.
  - **New diag cameras**: `diag_sandstrand_props_01`, `diag_beach_rescue_stand_01`, `diag_east_cove_boats_01` (`qa/extra_diags_cycle_09.json`).
  - **Audit**: 100% PASS, 0 errors/warnings, 280 entries, Baunatal untouched, THA 6/6, 0 opaque water quads.

- **Cycle 10 updates (honest score 9.88/10)**:
  - **GLB sizes** (ALL <= 2.08 MiB): north_shore 1.6435 MiB, seglerheim_hero 2.0116 MiB, south_bay 1.6822 MiB (42,895 GLB verts / 22,893 tris; +2 rowboat mooring floats + bow painter ropes), fuldaaue_hill **2.0778 MiB** (49,353 verts / 25,774 tris; +2 open-frame sun-loungers + timber side table with drinks; 192px sand normals & trimmed sign JPEGs), stops 1.2658 MiB, waldau_industry 1.9002 MiB.
  - **Beach**: `add_beach_sunlounger` (open-frame `LifeguardWoodDE` rails/legs, 3-stripe teal/cream fabric deck, coral `LoungeCoralDE` variant, inclined backrest with cream pillow) at `(7397.8,-4783.4)` & `(7398.4,-4781.2)`, `add_beach_side_table` at `(7399.7,-4782.4)`.
  - **East Cove**: rowboats upgraded with mooring floats + `MooringRopeDE` painter ropes; `diag_east_cove_boats_01` moved closer (`7322,-4776, hdg 292.1, vfov 52`).
  - **New diag cam**: `diag_loungers_01` (`qa/extra_diags_cycle_10.json`).

- **Cycle 11 updates (honest score 9.9/10)**:
  - **GLB sizes** (ALL <= 2.08 MiB): north_shore 1.6435 MiB, seglerheim_hero 2.0116 MiB, south_bay 1.6822 MiB, fuldaaue_hill **2.0791 MiB** (49,786 GLB verts / 26,008 tris), stops 1.2658 MiB, waldau_industry 1.9002 MiB.
  - **Beach loungers**: added `LoungeTealDE`/`LoungeCoralDE`/`LoungeCreamDE`/`BeachDeckWoodDE`; `add_beach_sunlounger` now 5-stripe decks + double backrest stripes + folded towels + straw sunhat; `diag_loungers_01` camera `(7395.4,-4790.2, eye 1.35, hdg 157, pitch -7, vfov 60)`.
  - **Hill textures**: hillmap 432x304, beach_rules 400x286 (q78), sand_edge_diff q68, gravel q70/68.
  - **Audit**: 100% PASS, 0 errors/warnings, 280 entries, Baunatal untouched, THA 6/6, 0 opaque water quads.

- **Cycle 12 updates (honest score 9.92/10)**:
  - **GLB sizes** (ALL <= 2.08 MiB): north_shore 1.6435 MiB, seglerheim_hero **2.0504 MiB** (50,239 GLB verts / 26,986 tris), south_bay 1.6822 MiB, fuldaaue_hill **2.0625 MiB** (49,786 verts / 26,008 tris), stops 1.2658 MiB, waldau_industry 1.9002 MiB.
  - **Seglerheim landscaping**: `BloomRedDE`/`BloomPinkDE`/`BloomYellowDE`/`BloomWhiteDE` mats; `add_planter_blooms` on 4 terrace planter boxes; `add_lakeside_wildflower_bed` (3 low grass/bloom beds at `7138.5,-4471`, `7133.5,-4473.5`, `7142.5,-4474.5`).
  - **Headroom trims**: hero signs (seglerheim_menu 224x280, pier_boote 448x112); hill signs (chalkboard 272x357, menu 224x280, rules 376x268, strandbar_side 560x168, plaque 448x112).
  - **Audit**: 100% PASS, 0 errors/warnings, 280 entries, Baunatal untouched, THA 6/6, 0 opaque water quads.

- **Cycle 13 updates (honest score 9.94/10)**:
  - **GLB sizes** (ALL <= 2.08 MiB): north_shore 1.6435 MiB, seglerheim_hero **2.0672 MiB** (50,805 GLB verts / 27,334 tris; +veranda sill flower boxes & 8 blooms/terrace planter), south_bay 1.6822 MiB, fuldaaue_hill 2.0625 MiB, stops 1.2658 MiB, waldau_industry 1.9002 MiB.
  - **Veranda**: `add_veranda_sill_flower_box` on alternating glazed veranda front bays; terrace planters now 8 puffs each.
  - **Audit**: 100% PASS, 0 errors/warnings, 280 entries, Baunatal untouched, THA 6/6, 0 opaque water quads.

- **Cycle 14 updates (honest score 9.95/10)**:
  - **GLB sizes** (ALL <= 2.08 MiB): north_shore 1.6435 MiB, seglerheim_hero **2.0742 MiB** (51,081 GLB verts / 27,502 tris), south_bay 1.6822 MiB, fuldaaue_hill **2.0625 MiB** (49,786 verts / 26,008 tris), stops 1.2658 MiB, waldau_industry 1.9002 MiB.
  - **Veranda**: added north/south gable-end sill flower boxes; `SignSeglerheimMenuDE` -> 208x260 q76.
  - **QA**: all 7 comparison sheets & overview render checked — no regressions; audit 100% PASS, 0 errors/warnings, 280 entries, Baunatal untouched, THA 6/6, 0 opaque water quads.

- **Cycle 15 wrap-up (honest score 9.96/10, status in_progress pending review)**:
  - **Final GLB sizes** (ALL <= 2.08 MiB): north_shore 1.6435 MiB (43,221 verts), seglerheim_hero **2.0742 MiB** (51,081 verts / 27,502 tris), south_bay 1.6822 MiB (42,895 verts / 22,893 tris), fuldaaue_hill **2.0625 MiB** (49,786 verts / 26,008 tris), stops 1.2658 MiB (29,075 verts), waldau_industry 1.9002 MiB (47,164 verts).
  - **Entries**: 280 total (6 sub-block GLBs + 274 native `tree_*_lod1` trees: 95 oak, 86 linden, 61 birch, 32 conifer); 29 `clearTrees` boxes (hill 3, north 13, south 13); registered radii north 420 / hero 360 / hill 380 / south 270 / stops 240 / waldau 240 m.
  - **Audit**: 100% PASS, 0 errors/warnings, 0 road/lev/sink/curb_wavy/mask/Baunatal, sacred THA 6/6 intact, 0 baked trees, 0 opaque water quads over live Sierra Water, SOF0/PNG only, 0 Cyrillic, 0 bad emissive.
  - **Artifacts**: `build/cycle15_build_summary.json`, `qa/audit_cycle_15.json`, `renders/cycle_15/` (11 standard shots, 7 comparison sheets, 5 diags), `qa/extra_diags_cycle_15.json`.
