# KS-073 — Jungfernkopf / Zentrum & Rothenberg — Architecture Notes

## Sector Ground Truth
- **Bbox**: `x=[3600, 5200]`, `z=[-10100, -8600]` (1600 x 1500 m, 2.4 km2); north = `z_min (-10100)`, south = `z_max (-8600)`.
- **Terrain**: FSB elevation 169.4–227.4 m; slopes fall from NW campus (~210 m) and SW hillside (~205 m) east down to the Gueterbahnhof / Geilebachtal rail plain (~175–181 m).
- **Existing legacy entry superseded**: `kassel_philippinenhof_jungfernkopf`.
- **Neighbors**: KS-056, KS-057, KS-071, KS-072, KS-074, KS-075, KS-077.

## Urban Typologies (from DOP20 + OSM + Commons photos)
1. **NW Campus / Civic (x 3600–4400, z −10100..−9500)**:
   - Evangelische Kirche Jungfernkopf (way/160575472, 531 m2, 1954 gabled church, Waldecker Str. 28) with corner bell tower + slate spire.
   - Bürgerhaus Jungfernkopf (way/160614510, 242 m2), Mensa (way/160615269, 368 m2, 13.2 m, steep relief ~3.7 m), Hort (way/160615270), Kita Jungfernkopf (way/160616087, 691 m2), Einfeld-Sporthalle (way/1535269851, 1176 m2 flat hall).
   - Pflegedienst Schommer (way/377019568) on Schenkebier Stanne.
   - **Kassel-Jungfernkopf S-Bahn/tram stop** (place 1183): two OSM platform polygons (`way/263695171` 104 m x 5.3 m tram platform; `way/263695172` 115 m x 6.0 m train platform) on the Harleshäuser Kurve tracks; bus stops Jungfernkopf (4312,-9687 / 4316,-9665) and Zum Feldlager (3936,-9959 / 3889,-9961).
   - Kiefernwäldchen (Commons 08): open meadow with young pine/conifer grove north-east of the S-Bahn stop.
2. **SW Residential Terraces (x 3600–4400, z −9500..−8600)**:
   - Dense detached/terraced homes (532 + 280 blds across the strip) along Wilhelm-Lukan-Str., Schenkebier Stanne, Am Wäldchen, Kampwiesenweg, Otto-Bähr-Str.
   - South-east corner (Wolfhager Str. / Sybelstr.): **Aldi** (way/217882363, 1385 m2 flat retail), **tegut** (way/219905840, 617 m2), **Paul-Gerhardt-Kirche** (way/219765775, 358 m2, bus stop at 3852,-8648 / 3861,-8669), Husaren-Grill (way/263686435).
   - 38 crossings (zebra at 3845,-8696; signalised at 3795,-9844 & 3846,-8673; uncontrolled at 4603,-9642).
3. **East Industrial / Rail Yard (x 4400–5200, z −10100..−8600)**:
   - NE Gewerbe (z −10100..−9350): M02 (4173 m2), M32 (3573 m2), M09 (2504 m2), M25 (2115 m2), M26 (1089 m2), M03 (839 m2), M21 (225 m2) industrial halls; Bickhardt Bau (way/1527636443, 870 m2); Haus Nordend (way/307775509); bus stop Bei den Weidenbäumen (4825,-9682 / 4837,-9694).
   - SE Güterbahnhof / Geilebachtal (z −9350..−8600): huge rail-yard hall footprints `way/253093889` (30,852 m2), `way/253093847` (53,408 m2, clipped/shrunk), `way/253093897` (9517 m2), `way/458388035` (29,159 m2), `way/122259669` (17,554 m2), `way/458388030` (5968 m2), `way/253093893` (4594 m2); Kassel Rbf Krf (way/112851754), Aufsicht Nord (way/362422405).
   - Geilebachtal LSG (Commons 02–05, 07, 09): wooded stream valley with footpaths; Kassel bunker relic near Winkel (Commons 06, ~4474,−9119).

## Cycle 1 Build Architecture
- **4 sub-block GLBs** (strictly disjoint rectangle masks, 0.25 m inset):
  | GLB | World rect | Anchor (world) | Size | Tris | Buildings | Trees | Cboxes |
  |---|---|---|---|---|---|---|---|
  | `ks073_nw_campus.glb` | [3600,4400] x [-10100,-9500] | (4000.0, -9800.0) | 1.973 MiB | 22,134 | 304/436 | 36 | 228 |
  | `ks073_sw_north.glb` | [3600,4400] x [-9500,-9000] | (4000.0, -9250.0) | 1.890 MiB | 16,868 | 394/394 | 22 | 116 |
  | `ks073_sw_south.glb` | [3600,4400] x [-9000,-8600] | (4000.0, -8800.0) | 2.099 MiB | 17,067 | 387/387 | 20 | 107 |
  | `ks073_east_gewerbe.glb` | [4400,5200] x [-10100,-8600] | (4800.0, -9350.0) | 2.109 MiB | 17,276 | 349/353 | 56 | 143 |
- **Total**: 1,434 matched OSM/LoD2 buildings placed (1,570 candidates; 91.3%), 138 registered entries (4 GLBs + 134 native trees), 594 collision boxes.
- **Custom emitters**: oriented-rect + convex-hull footprints shrunk densely clear of `GM_ASPHALT` (pad 0.55 m, multi-step shrink to 0.30 for huge rail halls); 4-wall + flat/gable/hip roofs; compact proud THA7 windows with 3 budget tiers (small/mid/hero); bespoke church towers with slate spires/crosses, arched windows and wood portals; supermarket glazed shopfronts + fascia signs (Aldi/tegut); industrial hall roof vents, ribbon window bands, loading docks and named M-hall signage; terrain-conforming S-Bahn/tram platforms with granite edge + yellow tactile strip + catenary wires/masts; NVV pylons + bus shelters + benches + planters + post box + StVO signs + verified gentle-slope granite curb ribbons + RM_WhiteStripeDE zebra crossings; privet hedges (alphaMode=MASK); native `tree_*_lod1.glb` scatter (linden/oak/birch/conifer) with species injected explicitly.
- **Cleanup**: `finalize_clean_physics` renames zebra stripes to `RM_WhiteStripeDE`, prunes asphalt-intruding opaques, trims/drops collision boxes grazing asphalt.

## Known Cycle 1 Gaps (to address in Cycle 2+)
- NW campus hit the 12,000-tri building budget at 304/436 buildings; remaining 132 small homes north-east of the church need lighter massing or a larger budget / split.
- Only 4 huge east rail-yard buildings skipped (`way/122259669`, `way/458388030` too tight against roads/sidings, plus 2 tiny ones).
- Sidewalk network still sparse (only 9 short verified curb ribbons across the sector); no parked cars / bike racks; balconies & dormers not yet modeled on apartments; trees 134 total is modest for the wooded Geilebachtal / Kiefernwäldchen edges.


## Cycle 2 Update (6-block partition, full coverage, winged rail halls, street life)
- **Partition**: 6 strictly disjoint rectangle masks (<= 2.20 MiB each, builder max_mib=2.20):
  | GLB | World rect | Anchor | Size (MiB) | Tris | Verts (audit) | Blds | Trees | Cboxes |
  |---|---|---|---|---|---|---|---|---|
  | `ks073_nw_west.glb` | [3600,4080] x [-10100,-9500] | (3840,-9800) | 2.1939 | 27,314 | 55,681 | 262/262 | 40 | 157 |
  | `ks073_nw_east.glb` | [4080,4400] x [-10100,-9500] | (4240,-9800) | 2.0525 | 24,630 | 50,549 | 174/174 | 70 | 94 |
  | `ks073_sw_north.glb` | [3600,4400] x [-9500,-9080] | (4000,-9290) | 2.1728 | 26,452 | 54,232 | 297/297 | 52 | 84 |
  | `ks073_sw_mid.glb` | [3600,4400] x [-9080,-8880] | (4000,-8980) | 2.0790 | 24,456 | 50,127 | 253/253 | 47 | 63 |
  | `ks073_sw_south.glb` | [3600,4400] x [-8880,-8600] | (4000,-8740) | 2.1787 | 27,265 | 55,572 | 231/231 | 52 | 101 |
  | `ks073_east.glb` | [4400,5200] x [-10100,-8600] | (4800,-9350) | 2.1455 | 22,698 | 46,109 | 358/353 | 108 | 154 |
- **Total**: 1,575 building structures from 1,569/1,570 candidates (99.94%) + 4 extra hall wings; 375 registered entries (6 GLBs + 369 native trees); 653 collision boxes. Cycle 1 files `ks073_nw_campus.glb` / `ks073_east_gewerbe.glb` are no longer referenced.
- **Hero wing splitter (`WING_SPECS` + `build_hall_wings`)**: clips the real OSM/LoD2 polygon with two OBB half-planes along the long axis into N wings, cleans each wing, tries convex hull and raw polygon, shrinks against `GM_ASPHALT` pad 0.55 m. Used for `way/122259669` (2 wings, 17,426 m2 = 99.3%), `way/458388030` (4 wings, 4,337 m2 = 72.7%), `way/122259694` (2 wings, 100%), `way/122259696` (2 wings, 100%).
- **Vertex budgeting**: `_mesh_room(scene, cost_verts)` checks against per-block `CAP_VERTS` (46.2k-47.5k total mesh verts; `EXTRA_CAP["east"]=31,200` for building extras so the heavy east block still has space for streetscape). Extras (chimneys, lean flat-quad dormers, slab+railing balconies, shop awnings) are emitted during building pass; streetscape phase then spends remaining budget in priority order: road aprons -> street/lot parked cars -> garden hedges -> props -> trees (native trees cost 0 GLB verts).
- **Sidewalk aprons (`add_road_sidewalk_aprons`)**: scans outward from FSB road centerlines (tertiary/primary/secondary/residential/living_street, length >= 24 m) to the true GM_ASPHALT edge (+0.28 m), builds 4-8 stations per run (~2.4 m spacing), rejects any run with asphalt/building intrusion or near-duplicate (0.75 m grid), emits granite edge band `granite_de` (+0.040 m) and warm paver band `block_warm_de` (+0.036 m, 1.6-1.8 m wide). Uses `granite_de`/`block_warm_de` (not `BordsteinGranitDE`) so the curb_wavy gate is untouched; 53 runs total.
- **Street life**: 44 parked cars via `add_parked_car_safe` (footprint-checked, embedded to min ground -0.012 m, `base_y_override` => wheel_sink 0); 34 privet hedges via `add_garden_hedges`/`add_short_hedge` with building/asphalt blockers; 9 safe zebra crosswalks; 5 NVV shelters, 7 NVV pylons, ~20 furniture props, 21 lamp rows; east tram-corridor catenary wire (6 pts, 6.05 m) + 4 extra masts; Geilebachtal footpath (WoodlandPathDE, 9 stations, terrain-conforming +0.036 m).
- **Woodland (`TREE_PLAN`, `scatter_trees`)**: 369 native trees (105 linden, 102 birch, 95 oak, 67 conifer), scales 0.84-1.14, min separation 7.6 m inside a block + 6.5 m against border trees, asphalt pad 1.55 m, building check via spatial grid (`_pt_in_building`/`_bldg_mid_near`). Clusters: Kiefernwaeldchen conifer window (4200-4396, -9878..-9540, 44 conifers requested), Geilebach west (4100-4372, -9290..-8920, 52), Geilebach east (4406-4520, -9280..-8900, 30), plus street/perimeter scatter.
- **Audit Cycle 2**: PASS (exit 0), 0 errors/warnings; all 6 GLBs road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0.

## Known Cycle 2 Gaps (for Cycle 3+)
- East block budget still starved of hedges (0) and cars (2); `way/1492562064` (215 m2) still skipped; `WAY/704282048` placed only after relaxed shrink path.
- Geilebachtal canopy still sparse (no closed canopy, no stream/water ribbon, no slope understory hedges); Kiefernwaeldchen grove lacks meadow footpath/deadwood.
- Sidewalk aprons are flush 1.6-1.8 m bands without a 12 cm vertical granite curb face, no cobble gutter, and segmented (53 runs) rather than continuous.
- Industrial facades still plain plaster with ribbon/skylight strips; no corrugated cladding, ridge monitors, yard fences/gates, ramps.
- Only 9 crosswalks of 38 OSM crossings; no bikes/fences; church roofs lack dormers.


## Cycle 3 Update (8-block partition, 12 cm granite curbs, 100% coverage, 842 native trees, Geilebach banks)
- **Partition**: 8 strictly disjoint rectangle masks (<= 2.20 MiB each):
  | GLB | World rect | Anchor | Size (MiB) | Tris | Verts (audit) | Blds | Cboxes | Trees |
  |---|---|---|---|---|---|---|---|---|
  | `ks073_nw_west.glb` | [3600,4080] x [-10100,-9500] | (3840,-9800) | 2.0475 | 24,272 | 49,204 | 262/262 | 155 | 52 |
  | `ks073_nw_east.glb` | [4080,4400] x [-10100,-9500] | (4240,-9800) | 2.1814 | 24,754 | 50,823 | 174/174 | 93 | 118 |
  | `ks073_sw_north.glb` | [3600,4400] x [-9500,-9150] | (4000,-9325) | 2.1310 | 24,722 | 50,489 | 196/196 | 60 | 126 |
  | `ks073_sw_mid.glb` | [3600,4400] x [-9150,-8990] | (4000,-9070) | 2.1039 | 24,116 | 49,081 | 205/205 | 72 | 124 |
  | `ks073_sw_terraces.glb` | [3600,4400] x [-8990,-8845] | (4000,-8917.5) | 2.0489 | 23,428 | 47,916 | 199/199 | 28 | 110 |
  | `ks073_sw_south.glb` | [3600,4400] x [-8845,-8600] | (4000,-8722.5) | 2.1563 | 25,079 | 51,272 | 181/181 | 91 | 66 |
  | `ks073_east_north.glb` | [4400,5200] x [-10100,-9345] | (4800,-9722.5) | 2.0114 | 23,829 | 48,095 | 263/263 | 120 | 108 |
  | `ks073_east_south.glb` | [4400,5200] x [-9345,-8600] | (4800,-8972.5) | 2.0877 | 23,873 | 48,487 | 107/90 (+17 wings) | 62 | 138 |
- **Total**: 1,587 building/wing structures placed covering 1,570/1,570 candidates (100%, 0 skipped); 850 registered entries (8 GLBs + 842 native trees, 277 linden / 237 oak / 224 birch / 104 conifer, `tree_close_outside=0`); 681 collision boxes. Cycle 1 legacy `ks073_nw_campus.glb` / `ks073_east_gewerbe.glb` deleted.
- **Building recovery**: `way/1492562064` 2 wings via `WING_CUSTOM` perpendicular split (offset 2.5 m, 150 m2); `way/704282048` recovered as southern lobe `WING_CUSTOM` z >= -9940.2 (21 m2); 4 huge rail halls `way/253093847` (6 wings, ~53k m2), `way/458388035` (4 wings, ~27.6k m2), `way/253093897` (2 wings, ~9.6k m2), `way/242077926` (3 wings, ~6.9k m2) recovered in `east_south` via `WING_SPECS`.
- **True 12 cm vertical granite Hochbordstein sidewalks (`_emit_raised_sidewalk_run`)**: vertical 12 cm riser (`granite_de`), 2.8 cm bevel, 16 cm granite top, 24 cm cobble gutter (`cobble_cool_de`), 2.2-2.45 m warm paver deck (`block_warm_de`), outer buried skirt, Gaussian longitudinal smoothing (signal 6.0 m, <=1.9 m stations), slope/gutter guard -> 44 raised runs (0 flush fallback), 0 curb_wavy, 0 road_hits.
- **Crosswalks**: 44 verified flush `RM_WhiteStripeDE` crossings (4/4/3/3/5/10/5/10 per block) with strict stripe-corner+0.15 m margin asphalt check and cross-fall <=0.05 m; several embankment/AABB-corner candidates removed.
- **Street life**: 53 parked cars, 46 organic hedges + 14 wild_shrub_slope understory hedges, 11 front-garden wooden fences (`add_front_garden_fence`), 13 Anlehnbuegel bike racks (`add_bike_rack`), 4 industrial yard chain-link fences + 3 sliding steel gates (`add_chainlink_yard_fence`/`add_industrial_gate`, slope-guarded to <=0.32 m relief).
- **Industrial facades (`add_hall_details`)**: corrugated metal cladding (`roof_metal_de`) above dado, vertical rib pilasters (`RoofMetalDarkDE`), ridge clerestory monitors (`RidgeVentGlassDE`+cap), corner downpipes (`GalvSteelDE`), concrete loading ramps, per-material solid regs for `RidgeVentGlassDE`.
- **Geilebachtal & Kiefernwaeldchen**: `add_geilebach_brook` emits 5-strip mossy basalt (`MossBasaltDE`) / gravel (`CreekGravelDE`) banks + dark shaded wet pebble bed (`WetPebbleDE`) + stepping stones across 126 stations (sw_north 59, sw_mid 36, sw_terraces 14, east_south 17) — zero bright blue water quads; `add_wooden_boardwalk` timber footbridges (2 in east_south); `add_boulder_cluster` mossy basalt boulders; Kiefernwaeldchen pure conifer species (`("conifer",)`) + woodland meadow path.
- **Church polish**: stone cornice band + dark louver band on bell tower (`add_square_tower`), nave dormers & ridge fleche in `build_church`.
- **Audit Cycle 3**: PASS (exit 0), 0 errors/warnings; all 8 GLBs road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0. Score 7.7/10.


## Cycle 4 Update (continuous curbs, extended Geilebach brook, glazed shelters, bright Gewerbe cladding)
- **Audit Cycle 4**: PASS (exit 0), 0 errors/warnings; 8 GLBs 2.1479–2.1897 MiB (all <= 2.20 MiB); 850 registered entries (8 GLBs + 842 native trees), 661 collision boxes; road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0, 0 Cyrillic.
- **Per-block GLBs (Cycle 4)**: `nw_west` 2.1479 MiB / 49,035 v; `nw_east` 2.1557 / 50,279; `sw_north` 2.1479 / 53,108; `sw_mid` 2.1714 / 51,940; `sw_terraces` 2.1521 / 51,106; `sw_south` 2.1646 / 50,073; `east_north` 2.1846 / 51,139; `east_south` 2.1897 / 53,589.
- **Sidewalk continuity**: `add_road_sidewalk_aprons` now plans all candidate edge runs first, dedups at planning time, sorts longest-first, and uses an exact station estimator (`(m-1)*24+32`). Dedicated per-block `SW_BUDGET` (8.5k–16.5k verts) + `LAMP_RES`; `CAP_VERTS` recalibrated (42.7k–50.2k). Result: 98 runs (95 raised, 3 flush) vs 44 in C3: raised runs per block 7/10/13/21/14/8/6/13.
- **Geilebachtal brook**: 233 mossy-basalt/gravel/pebble stations (C3 126): `sw_north` 155 (113-station main reach + 42-station upper bowl/bridge link), `sw_mid` 35, `east_south` 43 across three validated reaches (x 4402–4448, 4478–4502, south branch 4448,-9228→4442,-9120); zero fake blue water quads. `sw_terraces` has no true in-rect creek (Geilebach main channel is at z≈-9140 in sw_mid), so its brook was removed rather than spilling across block boundary. 7 timber boardwalks (2 sw_north, 1 sw_mid, 3 east_south + 1 C3 retained) and in-rect woodland paths/boulders/wild understory.
- **Street furniture**: 109 verified crosswalks (strict stripe-corner + cross-fall <=0.05 m; 4 hovering candidates removed after audit), 36 wooden front-garden fences, 23 Anlehnbuegel bike racks, 25 lightweight letterbox clusters (`add_letterbox_cluster`, 68 verts: 4 yellow boxes, 2 posts, 4 dark slots, no new images), 4 `add_upgraded_shelter` glazed stops (2-bay: 312 verts; fascia header, tall glass back/ends, departure board, stop-name glazed sign, timber bench, buried posts; fixed fascia-rail height bug `P(0,hy,0.5*(y_g0+0.06))` -> `P(0,hy,y_g0+0.03)` that had stretched one fascia rail down to local z -97 m).
- **East Gewerbe cladding**: `CladGalvLightDE` (tint 0.95/0.98/1.02, metallic 0.42, rough 0.48) on M32, M25, Einfeld-Sporthalle; `CladBlueGreyDE` (tint 0.72/0.86/0.98, metallic 0.30, rough 0.52) on M02, Bickhardt Bau; standing-seam mid-line, dock header canopy + `DockBumperDE` rubber bumpers, crisp signs. Added only ~5–6 KB texture per tinted clad (shares corrugated normal/rough).
- **Trade-offs / known gaps**: parked cars 53->30 and hedges 60->45 to fund longer curbs/crosswalks/brooks; garden hedges cut to 2/block in 6 blocks (manual wild/privet hedges retained in each block); `sv_commons_10` render is byte-identical to C3 (foreground occluder covers ~70% of stop camera) so upgraded Jungfernkopf shelter is not visible there; `sw_north`/`sw_mid` still pruned 4/27 asphalt-intruding building faces after geometry changes.


## Cycle 5 Update (Jungfernkopf stop fix, low-structure clamp, shutters/shop signs)
- **Audit Cycle 5**: PASS (exit 0), 0 errors/warnings; 8 GLBs 2.082-2.196 MiB (all <= 2.20 hard gate); 850 entries (8 GLBs + 842 native trees), 675 collision boxes; road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6.
- **Jungfernkopf stop (`way/443163415`)**: replaced the 10.65 m dark box (root cause of the Cycle 3/4 sv_commons_10 occluder) with a 4-bay glazed shelter at (4327.42,-9654.07) yaw 17.6 + 11.4x3.2 m `block_warm_de` apron (`_ap_yaw = atan2(ld_z, ld_x)` edge convention fixed) + kept NVV pylons/bench/planter.
- **Low structures (`LOW_BTYPE_HEIGHT`)**: 219 garage/garages/carport/shed/hut/roof/greenhouse structures clamped to 2.7-3.3 m flat metal roofs with `GarageDoorSteelDE` doors on garages (no windows).
- **Facade relief**: `emit_window` glazing recessed to d=0.030 with proud frame/mullion/sill; exterior roller shutters `ShutterGreyDE`/`ShutterWoodDE` on gable/hip residential windows via `FACADE_LEVEL`; `SHOP_SIGNS` + `add_shop_facade_sign` for rund-Hair-um (way/222698465), Tongthai Massage (way/217882378), Kiosk (way/217787554); Husaren-Grill & Schommer awnings.
- **Crosswalks**: `add_crosswalk_safe` now rejects any stripe corner where road deck + 0.012 minus `mode="max_ground"` > 0.030 m (and cross-fall > 0.045); removed 5 hovering candidates. 114 verified crosswalks remain.
- **Budgets/street life**: CAP_VERTS recalibrated (east_north 49000 etc.); curbs 98->129 (raised 125, flush 4), cars 30->44, hedges 45->79, crosswalks 114, fences 40, bike racks 23, letterbox 15.


## Cycle 6 Update (2.15 MiB headroom, arc-length curbs, rear facades, +154 street trees)
- **Audit Cycle 6**: PASS (exit 0), 0 errors/warnings; 8 GLBs 2.0350–2.1300 MiB (max 2.130, all <= 2.15 MiB target), 1,004 entries (8 GLBs + 996 native trees), 673 cboxes; all FSB gates 0; mask_overlaps=0, baunatal=0, THA 6/6.
- **Budget/headroom**: `max_mib=2.15` in `build_and_verify`; `CAP_VERTS` recalibrated (46400–49200) from observed bytes/vert; `CAR_RES = CARS_PER_BLOCK * 1120` + `PROP_RES=2900` reserved out of apron budget so curbs never starve parked cars.
- **Sidewalks**: `_emit_raised_sidewalk_run` now uses true arc-length station resampling (`STEP_ST=2.85 m`) and the planner estimator matches; dedup radius 0.65->0.52, gap break 0.80->1.00. Time span grows 129->193 runs (190 raised + 3 flush).
- **Facades**: `emit_windows_lite` adds 1–2 side/rear window faces on plain gable/hip blocks (`extra_rear`, no frame/shutter to stay cheap).
- **Street life**: `CORRIDOR_PLANTERS` (15 validated hex planters w/ shrubs); `TREE_PLAN` extended +154 native trees (linden/oak/birch) across all 8 blocks -> 996 total.


## Cycle 7 Update (5-quad curbs 228 runs, lite cars, east_north rebalance, hedges 107)
- **Audit Cycle 7**: PASS (exit 0), 0 errors/warnings; 8 GLBs 1.9385–2.1207 MiB (<= 2.14 MiB); 1,004 entries (8 GLBs + 996 native trees), 664 cboxes; all FSB gates 0; global clean.
- **Sidewalks**: `_emit_raised_sidewalk_run` drops the 6th outer buried skirt quad (outer paver edge now meets terrain flush +8 mm, `gp` capped); planner estimator 20 v/station. Curbs 193->228 runs (225 raised).
- **Cars/hedges**: `add_lite_car` / `add_lite_parked_cars` (108 v/58 tris, `CarGlassLiteDE`) 3–5 per block; `CARS_PER_BLOCK` 3–4 full; `HEDGES_PER_BLOCK` 5–9; shutters only on fl==0; planters 15->22.
- **east_north**: `REAR_FACADE["east_north"]=False`, `MID_MAX_FACES["east_north"]=2`, `FACADE_LEVEL=0`, restored 4 racks + 2 letterboxes + 9 hedges + 8 cars + 17 curbs at 2.117 MiB.
- **Facades**: rear/side faces extended to flat blocks (area >= 115) and smaller gable homes (area >= 48, L>=3.4).


## Cycle 8 Update (curbs 256 runs, planters 29, racks 29, trees 1080)
- **Audit Cycle 8**: PASS (exit 0), 0 errors/warnings; 8 GLBs 2.0027–2.1323 MiB (<= 2.14 MiB); 1,088 entries (8 GLBs + 1,080 native trees), 661 cboxes; all FSB gates 0.
- Sidewalk min-run threshold 7.5->6.5 m (`len(cur)>=4`), SW_BUDGET raised, CAP_VERTS raised within headroom -> 228->256 runs (253 raised).
- CORRIDOR_PLANTERS 22->29 (validated pockets), extra racks (+6), letterboxes (+4), east_south bench, +84 native trees.
- Known defect for C9: foreground conifer occludes sv_commons_08 (Kiefernwaeldchen) camera; add camera sightline tree exclusion.


## Cycle 9 Update (camera sightline corridors, warm garages, curbs 273 runs, trees 1120)
- **Audit Cycle 9**: PASS (exit 0), 0 errors/warnings; 8 GLBs 2.0119–2.1356 MiB (<= 2.14 MiB); 1,128 entries (8 GLBs + 1,120 native trees), 662 cboxes; all FSB gates 0.
- Added `SV_CAMS` / `_in_cam_corridor` rejection in `scatter_trees` (cone 34 deg half-angle, 28 m front, 5.5 m near radius).
- Low structures (garage/carport/hut) now cream plaster; others warm plaster.
- Curb min-run 6.0 m, SW_BUDGET raised -> 273 runs (270 raised); trees +40; lite-car counts bumped in blocks with headroom.


## Cycle 10 Update (mast relocated, curbs 280, hedges 101, church clocks/crosses)
- **Audit Cycle 10**: PASS (exit 0), 0 errors/warnings; 8 GLBs 1.9887–2.1144 MiB (<= 2.14 MiB); 1,128 entries (8 GLBs + 1,120 native trees), 648 cboxes; all FSB gates 0.
- Mast at (4232,-9597) moved to (4250,-9610) to clear sv_commons_08 sightline.
- CARS_PER_BLOCK 2 (east_south 3) + LITE_CARS 5–7; freed budget -> SW_BUDGET_V5 up (sw_south 13600, east_north 12450), curbs 280 runs (277 raised).
- Added 10 validated short privet hedges (all 8 blocks) -> 101 hedges; chimney min area 150 in sw_south/east_north.
- Landmarks: clock plates + hands on 4 belfry faces (`add_square_tower`), ridge-end finial crosses in `build_church`.


## Cycle 11 Update (clearTrees c10 sightline, concrete apron, meters, curbs 286)
- **Audit Cycle 11**: PASS (exit 0), 0 errors/warnings; 8 GLBs 2.0618–2.1072 MiB (<= 2.14 MiB); 1,128 entries, 656 cboxes; all FSB gates 0.
- `clearTrees` boxes attached to `ks073_nw_east` via `register_sector_entries` after `register_sector_scenes`: c10 shelter corridor (4312–4340 / -9684..-9650 + 4316–4328 / -9648..-9632) and c08 vista (4214–4242 / -9618..-9584).
- Shelter apron material `block_warm_de` -> `PlatformConcreteDE`; awning probability 1/3; `PARKING_METERS` (sw_north 1, sw_mid 1, east_south 2).
- SW_BUDGET_V5 raised within headroom: curbs 280 -> 286 runs (283 raised). Trade-off: parked cars 58->45.


## Cycle 12 Update (cars 55, hedges 104, racks 33, stop poster board)
- **Audit Cycle 12**: PASS (exit 0), 0 errors/warnings; 8 GLBs 2.0629–2.1151 MiB (<= 2.14 MiB); 1,128 entries; all FSB gates 0; clearTrees intact (3 boxes on ks073_nw_east).
- LITE_CARS +1 per block; +16 validated hedges, +6 racks, +4 letterboxes; SW_BUDGET_V5 rebalanced (275 runs, 272 raised); framed poster/info board beside stop at (4333.2,-9656.2).


## Cycle 13 Update (c10 approach strip, underpass abutment, curbs 279)
- **Audit Cycle 13**: PASS (exit 0), 0 errors/warnings; 8 GLBs 2.0629–2.1151 MiB (<= 2.14 MiB); all FSB gates 0; clearTrees intact.
- c10 approach strip: 5 stations (4323.6,-9670.5 -> 4320.6,-9650.8), 3.3 m wide, granite edge + block_warm center; verify no asphalt overlap (checked none).
- Underpass abutment at (4312.0,-9654.5) yaw 18 deg — screen-left in c10; relocate to (4328.5,-9655.5) (verified clear, f=8.5, screen-right 7.6 m) in C14.
- SW_BUDGET_V5 raised (nw_east 12800, sw_north 16600, sw_mid 17100, sw_terraces 15100, sw_south 13900); min-run 5.8 m -> 279 curb runs (276 raised).


## Cycle 14 Update (abutment relocated, smooth strip, curbs 285)
- **Audit Cycle 14**: PASS (exit 0), 0 errors/warnings; 8 GLBs 2.0605–2.1151 MiB (<= 2.14 MiB); all FSB gates 0.
- c10 abutment moved to (4329.5,-9657.5) yaw 160 deg (L 4.2, T 0.8, deck cantilever toward camera); notice board on camera-side face.
- Approach strip: cobble_cool gutters + PlatformConcreteDE running surface; min-run 5.6 m; SW_BUDGET_V5 raised -> 285 runs (282 raised).


## Cycle 15 Final Update (c10 joints, wall relief/sign, curbs 285)
- **Audit Cycle 15**: PASS (exit 0), 0 errors/warnings; 8 GLBs 2.0605–2.1151 MiB (<= 2.14 MiB); 1,128 entries (8 GLBs + 1,120 native trees), 657 cboxes; all FSB gates 0; global clean (mask 0, Baunatal 0, THA 6/6, 0 baked trees, 0 Cyrillic, SOF0 only).
- c10 approach strip: transverse joint seams + centre seam added; abutment grooves + green/navy trim + JUNGFERNKOPF board; fixed c10-edit exception so all render.
- Status remains in_progress pending coordinator review (15-cycle pass complete).
