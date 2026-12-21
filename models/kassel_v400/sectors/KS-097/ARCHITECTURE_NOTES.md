# KS-097 — Wolfsanger Ost / Fulda Valley Architecture Notes

- **World bbox**: `[10400, 11800, -10200, -8800]` (1400 m × 1400 m)
- **Anchor**: `[11100, -9500]`, terrain `y = 139.56..258.56 m` (mean ~213 m; ~119 m relief)
- **District / Features**: Wolfsanger-Hasenhecke (Tier 3), Wolfsanger East, Fulda Valley slopes, Hasenhecke East.
- **Ground truth summary**:
  - `74` matched LoD2+OSM buildings (59 with area ≥ 10 m²).
  - Settlement is concentrated in the western ~260 m (`x = 10400..10515`):
    - **North (`z > -9500`)**: 39 buildings along *Auf der Hasenhecke* (2-storey terraced houses with gabled clay roofs, ~8–11 m), *Enkebergweg* (detached houses / outbuildings), and *Fuldatalstraße* (1 residential building at `10636.7, -8810.1`, h=9.4 m). One extended detached house at `10503.1, -9446.0` (h=8.65 m, area 113.9 m²) anchors Hasenhecke East.
    - **Southwest (`z <= -9500`)**: 30 buildings — historic slate/saltbox-roofed terraced row along *Am Enkeberg* (#32–#46, 2–3 storey, ~10 m tall, ~68 m² each) on the steep eastern slope of the Quelberg / Wolfsanger-Hasenhecke hillside, plus larger skillion-roofed utility/shed structures around `Am Enkeberg #37–#50` (up to 185 m², h=7.6–11.5 m) and service yard sheds in the far SW (`~10405, -9955`, largest 451 m², h=11.2 m).
    - **East (`x >= 10650`)**: 5 buildings — isolated Staufenberg residential houses on *Am Hopfenberg* (`way/619185777` 209 m², `way/619185779` 171 m² at `x ~ 11440–11474, z ~ -10158..-10192`, h=10.65 m) and two tiny LoD2 sheds/points near `(10955..11022, -9989..-10008)`.
  - **Road network**: 34 FSB roads (predominantly `track` forest/field ways `cls=14`, `residential` in west settlement, `service` in SW yard); 10 junctions; no tramways. Elevation drops steeply E/NE towards the Fulda Valley floor (~140–205 m) from the Quelberg ridge (~255–258 m) in the SW.
  - **Fulda valley corridor**: The wide eastern & north-eastern expanse of the sector is largely open Fulda Valley meadow/woodland and slopes (`commons_02/04/05`: LSG 378517 Quelberg / LSG 378631 Mittleres Fuldatal), with benches, picnic site at `(10838, -9713)`, hunting stand at `(10674, -9262)`, and a viewpoint at `(11729, -9507)`.
- **Visual references**:
  - `aerial_dop20.jpg`: dense forested ridge west (`Quelberg`), narrow linear village ribbon of red/grey gabled roofs along *Auf der Hasenhecke* & *Am Enkeberg*, broad green Fulda Valley meadows stretching east with tree lines and forest edges.
  - `commons_02/04/05.jpg`: protected Fulda Valley landscape (LSG Mittleres Fuldatal / Quelberg), green valley slopes, hedgerows, mixed deciduous forest.
  - `panoramax_e65c8fbb.jpg`: rural/edge road with hedges, field margin, scattered trees (captured east at 12177, -8525 — outside KS-097, useful tone/lighting reference only).

## Cycle 1 Build Plan (3 sub-block GLBs, <= 2.20 MiB each)
1. **`ks097_hasenhecke_north`** (`x 10400..10650, z -9500..-8800`): 39 matched LoD2/OSM village buildings along *Auf der Hasenhecke*, *Enkebergweg*, *Fuldatalstraße*; custom street details (curbs, hedges, lamps, StVO signs, benches, trees, residential mailboxes/bins) strictly off asphalt; ~10503, -9446 landmark detached farmhouse.
2. **`ks097_enkeberg_hillside`** (`x 10400..10650, z -10200..-9500`): 30 buildings — *Am Enkeberg* saltbox/slate-roofed terraces, skillion utility sheds, large SW depot hall + yard concrete apron, curbs/hedges/lamps/trees; all with buried foundations on steep slopes.
3. **`ks097_fulda_valley_east`** (`x 10650..11800, z -10200..-8800`): 5 LoD2 buildings (*Am Hopfenberg* houses + east sheds), Fulda valley trail/access guardrails & curbs, field-margin hedges, native trees (`linden`, `oak`, `birch`, `conifer`) along valley slopes & field lines, park benches + NVV/StVO signposts + viewpoint marker at `(11729, -9507)`, valley footpath gravel ribbon strictly off asphalt.


## Cycle 2 Build Plan (5 sub-block GLBs, <= 2.20 MiB each)
1. **`ks097_hasenhecke_west`** (`mask_bounds 10400..10520, -9535..-9428`, 16 buildings, 2.136 MiB, 25,336 verts): Hasenhecke terraced row #116–#132 incl. recovered #130 + backyard sheds/garages; hero farmhouse #134 `(10503.1,-9446.0)` with half-timber gable trim, 3 dormers, 2 brick chimneys, sandstone plinth/trim, canopy entry door, front garden wall + gate posts + gravel path, hex planter; continuous concrete-block sidewalk + granite curb + sett gutter along road 14 (both sides curb), 6 street trees in Baumscheiben, 3 lamps, 2 benches, post box, 3 hedges, 11 yard trees.
2. **`ks097_enkeberg_terraces`** (`10400..10520, -9870..-9536`, 14 buildings, 2.020 MiB, 24,261 verts): all 8 saltbox terraces #32–#46 (3 floors, slate roofs, chimneys every house, half-timbering, sandstone trim, attic windows, garden walls/gate + paths, rear hedges), 4 skillion buildings (`sQOL`/`way/277443433`/`sQKY`/`sQL2` with custom single-slope roofs, roller doors, entry doors), 2 garages (`bIhL` + OSM `way/909373779`); road 28 + loop-ring paver sidewalks (chord segments <=7.4 m for smooth curb profiles), 4 ring tree pits + central island linden + 2 road-28 pits, 3 lamps, 2 benches, 4 real FSB StVO signs, hedges, 8 hillside trees.
3. **`ks097_south_depot`** (`10400..10520, -10200..-9871`, 4 buildings, 0.587 MiB, 3,928 verts): SW depot hall `sQBd` (3-bay loading roller doors, steel loading canopy, rooftop HVAC), `sQBc`, `bM4U` (clipped to sector), OSM hut `way/922232485`; curb, lamps, H sign, hedge, 8 trees.
4. **`ks097_north_edge`** (`10400..10700, -9424..-8800`, 2 buildings, 1.320 MiB, 16,884 verts): Enkebergweg #20 `sQPP` (dormers, 2 chimneys, garden wall/path), Fuldatalstrasse #221 `sQQ3`; OSM benches (10571.29,-9387.02 & 10403.48,-9225.44), 4 lamps, 3 FSB signs, 2 bollards, bespoke elevated timber hunting stand at OSM (10674.2,-9261.92), 4 hedges (2 trimmed + 2 wild field-margin), mixed oak/birch/conifer/linden slope trees.
5. **`ks097_fulda_valley_east`** (`10700..11800, -10200..-8800`, 5 buildings + tower, 2.174 MiB, 42,493 verts): Am Hopfenberg #24 `way/619185777` & #22 `way/619185779` hero (dormers, chimneys, trim, timber, garden walls/paths), `way/971918052`, OSM shed `way/1035054126`, OSM `sQBx` hut; 31.1 m lattice observation tower at LoD2 point (10955.1,-9988.6); 3 gravel trail ribbons (August-Fischmann-Weg loop legs + Hopfenberg access); 6 organic MASK hedgerows; 3 OSM parking gravel pads; 8 OSM valley benches (+1 nudge off live asphalt at picnic site 10836.84,-9714.97), viewpoint post + bench (11728.95,-9506.72), picnic table; dense mixed native tree belts (oak/birch/conifer/linden) across S/E/N valley blocks + field margin lines + Hopfenberg clearing ring.
- **Registered**: 5 GLBs + 531 native trees = 536 KS-097 entries; species verified: oak 157, birch 138, conifer 134, linden 102.
- **Cycle 2 Audit**: `qa/audit_cycle_02.json` — `passed=True`, `100% PASS — KS-097`, 5/5 GLBs PASS (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `baked_tree_count=0`, `sof2=0`), registration PASS, global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `tree_close_outside=0`).
- **Cycle 2 Renders**: `renders/cycle_02/` (10 in-cache cameras + `sheets/comparison_commons_03.jpg`).


## Cycle 3 Build Plan & Results (5 sub-block GLBs, all <= 2.20 MiB)
- **Enkeberg saltbox roofs (hero)**: all 8 Am Enkeberg terrace houses #32–#46 rebuilt with `replace_saltbox_roof` — asymmetric saltbox profile (ridge shifted 31–34% depth toward street, front rise 2.05–2.18 m, long shallow rear slope), scalene gable walls on the two long side faces with king posts/braces/collar beams, eave fascia and sloped rake boards, chimneys placed on the shifted ridge, attic windows centered on the scalar gable apex.
- **Enkeberg ring sidewalk**: replaced short chord pieces with 9 smooth 18-point arcs traced from live FSB asphalt outer boundary (`add_ring_sidewalk_dynamic`, angular chunks <=40°, 2.6° expansion joints, `curb_wavy=0`). Road 28 lower sidewalk extension (`boundary_edge_pts`) + opposite granite curb around bend to loop mouth; 2 new Baumscheiben trees + 1 lamp.
- **Enkebergweg**: 201 segmented granite curb runs both sides (2.8 m runs, `add_segmented_curb`), 3 Baumscheiben street trees, 3 extra lamps, north-slope mixed woodland infill (+ ~500 trees potential, min spacing 7.05 m).
- **Village zebra crossings**: 6 flush `RM_ZebraStripeDE` crossings at +0.018 m — Auf der Hasenhecke t=0.36/0.62/0.86; road 28 t=0.30; Enkeberg loop east + mouth.
- **Am Hopfenberg**: clipped OSM barn `way/619185780` (21 m² wedge at z >= -10199.2); gravel turnaround pad (12-gon 10.3×6.5 m at 11468.5,-10194.8) + spur from access track; 2 post-and-rail fence lines; 2 bollards; 1 Z274-30 sign; 5 yard trees. Total structures = 43 (39 unique LoD2 + 4 OSM-only).
- **Fulda valley woodland densified**: 9 second-pass DOP20-matched woodland parcel boxes + 6 field-boundary tree lines; total 1,848 registered mixed native trees (`oak 539, conifer 501, birch 474, linden 334`, min pair distance 7.063 m, 0 on asphalt/gravel); `safe_pt` now excludes FSB mat-4 gravel tracks too.
- **Registered**: 5 GLBs + 1,848 trees = 1,853 KS-097 entries.
- **GLB metrics (cycle 3)**: `hasenhecke_west` 2.097 MiB / 25,432 v; `enkeberg_terraces` 2.070 MiB / 26,693 v; `south_depot` 0.557 MiB / 3,928 v; `north_edge` 1.544 MiB / 23,085 v; `fulda_valley_east` 1.859 MiB / 44,119 v.
- **Cycle 3 Audit**: `qa/audit_cycle_03.json` — `passed=True`, `100% PASS — KS-097`, 5/5 GLBs (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `sof2=0`, `baked_tree_count=0`), registration PASS, global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`).
- **Cycle 3 Renders**: `renders/cycle_03/` — 15 in-cache cameras (`render_engine_qa.py --split 3`, rc=0) + sheet `sheets/comparison_00_sv_commons_03.jpg`.


## Cycle 4 Build Plan & Results (5 sub-block GLBs, all <= 2.20 MiB)
- **Zebra crossing streetscape (all 6)**: added `add_crossing_details` at 3 Hasenhecke crossings (t=0.36/0.62/0.86) and 3 Enkeberg crossings (road 28 t=0.30 + loop east + loop mouth): dropped-kerb concrete ramps with buried outer/end skirts, 2x2 tactile paving pads (`ks097_tactile_de`) with perimeter skirts, StVO `Z350` crossing signs facing oncoming traffic, and compact white/red reflective drop-post bollards (`add_bollard_compact`, 4 cylinders, 6 segs) at crossing ends.
- **Hero facade upgrades**: paired shutters (`ks097_shutter_green` / `ks097_shutter_wood`) on all 8 Am Enkeberg saltboxes, Hasenhecke #134, Hasenhecke terrace houses, Enkebergweg #20, Fuldalstrasse #221, and Am Hopfenberg #22/#24/#971918052; box gutters + zinc corner downspouts; sloped roof skylights (white frame + `THA7WindowAtlasDE` glass) on rear slopes of saltboxes & gable heroes.
- **Driveway curb-cuts**: `add_driveway_curbcut` concrete paver aprons for #134 farmhouse gate → Auf der Hasenhecke sidewalk (`width=2.15 m`) and Enkebergweg #20 gate → Enkebergweg `+3.52` line (`width=2.35 m`, with matching curb-cut opening in the segmented curb run: 198 runs total).
- **Am Enkeberg**: 6-arc granite inner retaining curb around central island (traced from live FSB inner asphalt edge, `curb_wavy=0`); 2-bay parallel parking apron (`cobble_cool_de` + painted `WhiteStripeDE` dividers) outside loop SE at deg=48° r=14.4 m + 1 parked red estate car (flush on live terrain, 0 wheel sink); ring sidewalk 9 arcs kept with 2.6° open angular gap (~0.35 m) so arcs never weld into a closed-loop component.
- **Enkebergweg / North edge**: #20 back-garden timber garden shed `(10447.0,-9132.0)`, #221 (`sQQ3`) back-garden wall built on safe face 3 (`offset=2.15`, `with_path=True`) away from live asphalt road 42191, 2 extra Baumscheiben street trees (5 total), 1 extra lamp + 1 bench at `(10550.5,-9334.6)`, 3 post-and-rail fences, extra boundary hedge; #20 concrete driveway curb-cut from gate to Enkebergweg.
- **SW Depot yard**: blue 6.0x2.4x2.55 m shipping container + red 3.2x2.1x2.15 m compactor container at `(10442,-9970)` / `(10442,-9964.2)`, 3 pallet/crate stacks, 10 m floodlight mast with twin LED heads, rear perimeter post-rail fences, 4-bay cobble parking apron (`cobble_cool_de` + stripes, `depth=5.2`) + 2 parked service vans (white van + blue estate, 0 wheel sink).
- **Fulda Valley East / Hopfenberg**: 3-chunk granite kerb rim around 270° of turnaround pad (`5.14 x 3.24 m` 16-gon), merged gravel entrance neck polygon, hay/tool timber garden shed at `(11473.0,-10136.0)` (4.2x2.8 m); 4 new field-boundary hedgerows (`11488,-9704`.., `11618,-9962`.., `11214,-9432`.., `11500,-9046`..), valley meadow bench at `(11240,-9668)`, timber fingerpost at August-Fischmann-Weg junction `(10831,-9706)`, 2 eastern rim tree lines (south-east + east) → 1,865 registered trees.
- **GLB budget & audit**: replaced `sQLT` and `sQKu` `stone_wall_de` (expensive 200 KB textures) with `plaster_grey_de` / `plaster_cream_de` to stay under cap; all 5 GLBs PASS (`2.143 / 2.122 / 0.881 / 1.912 / 2.170 MiB`, `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`). Audit: `qa/audit_cycle_04.json` — `passed=True`, `100% PASS — KS-097`, registration PASS (`1,870` entries), global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`).
- **Tree species**: oak 544, conifer 503, birch 477, linden 341 (total 1,865, min pair spacing 7.063 m).
- **Cycle 4 Renders**: `renders/cycle_04/` — 25 cameras via `render_engine_qa.py --split 4` (rc=0, including elevated east observation shots `diag_c4_east_aerial.jpg`, `diag_c4_hopf_from_west.jpg`) + comparison sheet `sheets/comparison_00_sv_commons_03.jpg`. Direct street-level EGL at x>11050 remains blocked by missing local tile cache columns 422–423.


## Cycle 5 Build Plan & Results (5 sub-block GLBs, all <= 2.15 MiB)
- **Enkeberg ring sidewalk flush joint fillers**: 8 flush filler strips bridge the 2.6° seams between the 9 smooth 18-pt arcs — top = `concrete_block_de` paver continuation + slim dark `ks097_joint_filler` expansion seam, buried sides/bottom; overlap search constrained to 0.20–0.56 m against the 0.15 m vertex weld grid so fillers never weld curb chunks together (`curb_wavy=0`, `levitation=0`, `road_hits=0`).
- **3D hero roof & facade detailing**: `_emit_roof_skylight` rebuilds skylights as true 3D units (4 sloped aluminium flashing aprons, 0.125 m raised curb ring, inner well reveals, twin glazed panes at +0.020 m, centre mullion + transom). `add_window_shutters` builds 46 mm thick louvered leaves (2 side returns, 3 tilted louver slats, forged hinge strap) on #134, all 8 Am Enkeberg saltboxes, Hasenhecke terraces, Enkebergweg #20, Fuldalstrasse #221 and Am Hopfenberg #22/#24/#971918052. `emit_facade_windows` adds 0.12 m projecting stone sills with 0.05 m drip lip.
- **Saltbox attic-window fix**: attic windows now sit on the two long scalene-gable side faces (primary+1 / primary+3) under the shifted ridge apex, fitted inside the triangle height (0.70 x 0.78 m); previously placed on mapkit's eave-slope pair `['0','2']` where they poked through the rear slope as floating grey tabs.
- **SW Depot (`0.73 -> 1.12 MiB`, huge headroom used)**: `add_iso_container` — blue 6.0x2.4x2.55 m ISO at (10442,-9970) + red 3.2x2.1x2.15 m compactor at (10442,-9964.2): corner posts + 8 castings, top/bottom rails, alternating corrugation ribs on both long faces, roof ribs, double steel end doors with gasket, recessed panels, 2 galvanised locking bars per leaf with cams/handles/keepers, 3 hinges per leaf, header/threshold beams. 6 detailed pallet/crate stacks (3-stringer + 3-deck pallets, 1–2 layers), 3 wooden cable drums with dark hubs/slats/cable coils/chocks, gate posts + crisp double-sided `SW DEPOT / BAUHOF · LAGER · LOGISTIK` fascia (custom TrueType 512x96 baseline SOF0 texture, 0..1 UVs correct on north & south faces, galvanised frame rails), 2 red/white bollards. Restored Cycle 4 yard items lost by an earlier patch: 10 m floodlight mast, rear post-rail fence, 4-bay cobble `add_parking_bay` apron with white stripes and 3 parked service vehicles (white van, blue estate, white van).
- **Fulda Valley East & hedgerows**: `RIVER_CENTER` 15-pt polyline traced from DOP20 + `RIVER_CLEAR_HALF_W = 20 m` keeps the Fulda swath tree-free (rejected in `add_tree_safe` at x > 11150); 8 Cycle 5 densification boxes (NE corner, E rim, NE mid valley, E central, SE corner, Hopfenberg rim, S rim, south-central edge) + 4 SW/south-rim hedgerows (seeds 521–524). Lean alpha-MASK hedge cards (`_emit_lean_hedge_cards`): `BotanicalLeafMaskDE` cards only, lowest 3x3 footprint ground sample − 0.12 m, per-side root stabiliser card dipping into slopes. HAS block remaps `cobble_cool_de` -> `concrete_block_de` (saves 164 KiB); east GLB 2.170 -> 1.928 MiB — all 5 GLBs <= 2.15 MiB.
- **GLB metrics (cycle 5)**: `hasenhecke_west` 2.024 MiB / 29,386 v / 1065 comps; `enkeberg_terraces` 2.147 MiB / 32,612 v / 1041 comps; `south_depot` 1.122 MiB / 15,231 v / 455 comps; `north_edge` 1.615 MiB / 19,154 v / 887 comps; `fulda_valley_east` 1.928 MiB / 45,636 v / 3790 comps. 0 baked trees, 0 progressive JPEG, 0 WebP/Draco.
- **Trees**: 2,509 native `tree_*_lod1.glb` entries — oak 719, conifer 695, birch 645, linden 450; min pair distance 7.05 m; 0 within 20 m of river centerline.
- **Cycle 5 Audit**: `qa/audit_cycle_05.json` — `passed=True`, `100% PASS — KS-097`, 5/5 GLBs (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`), registration PASS (`2,514` entries), global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`).
- **Cycle 5 Renders**: `renders/cycle_05/` — 34 cameras via `render_engine_qa.py --split 4` (rc=0) + comparison sheet `sheets/comparison_00_sv_commons_03.jpg`. Corrected camera poses for 10 previously mis-aimed/inside-building shots (ring joint, skylight closeup, #134 shutters, depot containers/gate/yard, east aerials). Far-east x > 11000 ground still unrenderable (tile columns 422–423 absent).


## Cycle 6 Build Plan & Results (5 sub-block GLBs, all <= 2.15 MiB)
- **Enkeberg ring sidewalk → 2 continuous half-rings**: `emit_ring_half_sidewalk` custom outward-normal emitter (beveled 16 cm BordsteinGranitDE_RA / _RB curb aliases, 20 cm sett gutter, concrete_block_de pavers, buried outer skirt, end caps, anti-wave `smooth_road_edge_y` profile). Half A deg 124.5–277.65 (56 pts), Half B deg 278.35–446.5 (64 pts); single 0.074 m seam bridged by `ks097_joint_filler` strip (open band ~0.034 m). `curb_wavy=0`, `road_hits=0`, computed per-half PCA steps 0.034/0.032.
- **Deeper louvered shutters + fresher Hessian paints**: 64 mm thick leaves, 5 tilted louver slats with dark shadow backing + 6 cm underside returns, 2 forged hinge straps, 29 cm width; brighter silk paints `ks097_shutter_green/wood/red`; new PBR plaster tints `ks097_plaster_chalk/ochre/terracotta/sage` on #134, Hasenhecke terraces, 8 saltboxes, #20/#221, Hopfenberg #22/#24/#971918052.
- **SW Depot containers & fascia**: `make_ks097_sign_tex` + `quad_uv01` add side logo banners, door unit plates (4092 / 217), red/white reflective safety tape bands, corner chevrons, door-end reflective strips; neat mitred galvanised `SW DEPOT` fascia frame with end caps, drip hood and 4 post cleats. Texture helper verified in isolated empty cache dir (baseline SOF0 writes).
- **Far-east fallback terrain + canopy**: `add_far_east_terrain_fallback` — smoothstep seam strip from live tile-421 ground at x=10999.3 (193–232 m) onto low plateau y≈208.1–208.4, coarse far meadow grid (zero texture bytes, below 208.601 fallback & below east plinths), 84 low-poly 5-sided canopy clusters in 3 matte greens; Fulda corridor ±27 m kept open meadow, 0 water quads, Hopfenberg clearing/trails/hedges/viewpoint kept clear. EAS GLB anchor moved in-cache to (10968.0, -9500.0).
- **GLB metrics (cycle 6)**: `hasenhecke_west` 1.894 MiB / 43,906 v; `enkeberg_terraces` 2.112 MiB / 35,348 v; `south_depot` 1.111 MiB / 15,619 v; `north_edge` 1.615 MiB / 20,834 v; `fulda_valley_east` 2.125 MiB / 53,002 v. 0 baked trees, 0 SOF2, 0 WebP/Draco.
- **Trees**: 2,509 native `tree_*_lod1.glb` entries — oak 719, conifer 695, birch 645, linden 450; min pair 7.05 m; 0 within 20 m of river centerline.
- **Cycle 6 Audit**: `qa/audit_cycle_06.json` — `passed=True`, `100% PASS — KS-097`, 5/5 GLBs (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`), registration PASS (`2,514` entries), global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`).
- **Cycle 6 Renders**: `renders/cycle_06/` — 43 cameras via `render_engine_qa.py --split 4` (rc=0) + sheet `sheets/comparison_00_sv_commons_03.jpg`.


## Cycle 7 Build Plan & Results (5 sub-block GLBs, all <= 2.15 MiB)
- **Far-east canopy fallback rework**: `add_far_east_terrain_fallback` now builds a smooth-shaded rolling closed-canopy heightfield (30×29 grid, smooth vertex normals; `_forest_mask`/`_canopy_wave` noise fields; zones: `ks097_far_meadow_tan` FSB-khaki blend at seam → meadow green → deep uniform `ks097_far_forest` with wavy bounds), 168 smooth-shaded 6-sided crown domes (close canopy greens), and ~96 native `tree_*_lod1.glb` accents on the seam slope x 11002..11074. River corridor / Hopfenberg clearing / trails kept open; 0 water quads; EAS anchor stays in-cache at (10968,-9500).
- **Hero gables + rich frames**: `shutters_all=True` extends shutters to remaining gable faces on #134, #20, #221 (+ fixed shutter condition for saltbox/opposite faces); `emit_facade_windows(rich_frame=True)` adds proud white centre mullion + transom quads on all shuttered faces.
- **Container banner backing plates**: 12 mm dark steel backing plate + slim galvanised top/bottom edge trims behind both long-side SW DEPOT banners (blue ISO + red compactor).
- **Budget & seam polish**: ENK remapped `cobble_cool_de` → `granite_de` (drops 148 KiB cobblestone set); lean hedge cards step 1.62/1.30 cap 112 with stabiliser every 2nd station; gravel ribbons 5-column cross-section; new `ks097_far_meadow_tan` material.
- **GLB metrics (cycle 7)**: `hasenhecke_west` 1.984 MiB / 46,618 v; `enkeberg_terraces` 2.066 MiB / 35,272 v; `south_depot` 1.116 MiB / 15,763 v; `north_edge` 1.732 MiB / 24,314 v; `fulda_valley_east` 2.134 MiB / 53,338 v. 0 baked trees, 0 SOF2, 0 WebP/Draco.
- **Trees**: 2,605 native `tree_*_lod1.glb` entries (5 GLB + 2,605 trees = 2,610 registered entries); min pair distance >= 7.05 m; 0 within 20 m of river centerline.
- **Cycle 7 Audit**: `qa/audit_cycle_07.json` — `passed=True`, `100% PASS — KS-097`, 5/5 GLBs (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`), registration PASS, global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`).
- **Cycle 7 Renders**: `renders/cycle_07/` — 48 cameras via `render_engine_qa.py --split 4` (rc=0) + sheet `sheets/comparison_00_sv_commons_03.jpg`.


## Cycle 8 Build Plan & Results (5 sub-block GLBs, all <= 2.15 MiB)
- **Far-east spiky treeline**: `emit_lobe(spike=True)` — taller narrow pointed crowns (mid ring 38% height, 46% radius, tighter apex); crest lobes (`_canopy_wave > 0.56`) become tall fingers; dedicated treeline pass adds 54 tall spires along the west-facing forest edge (`_forest_bound(z)+10..26 m`) and east skyline rim (x 11716..11774, skipping parking pad). 148 canopy lobes + 54 spires total.
- **Narrower tan seam**: `_meadow_bound(z)` tightened to `11026 + 7.5 sin + 3.2 cos` (~21 m band vs ~42 m), seam strip 10 columns [10999.3..11071.3]; green meadow begins within ~15 m of x=11000.
- **Wider container banner shots**: `diag_c8_banner_wide.jpg`, `diag_c8_banner_south.jpg` verify dark steel backing plate, galvanised trims and red/white reflective tape.
- **Budget**: long gravel trails step 6.0 -> 7.8 to fund spires; EAS GLB 2.139 MiB.
- **GLB metrics (cycle 8)**: `hasenhecke_west` 1.984 MiB / 46,618 v; `enkeberg_terraces` 2.066 MiB / 35,272 v; `south_depot` 1.116 MiB / 15,763 v; `north_edge` 1.732 MiB / 24,314 v; `fulda_valley_east` 2.139 MiB / 54,734 v. 0 baked trees, 0 SOF2, 0 WebP/Draco, 0 opaque water quads.
- **Trees**: 2,609 native `tree_*_lod1.glb` entries (5 GLB + 2,609 trees = 2,614 registered entries); min pair 7.05 m.
- **Cycle 8 Audit**: `qa/audit_cycle_08.json` — `passed=True`, `100% PASS — KS-097`, 5/5 GLBs (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`), registration PASS, global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`).
- **Cycle 8 Renders**: `renders/cycle_08/` — 53 cameras via `render_engine_qa.py --split 4` (rc=0) + sheet `sheets/comparison_00_sv_commons_03.jpg`.


## Cycle 9 Build Plan & Results (5 sub-block GLBs, all <= 2.15 MiB)
- **Interior canopy spires**: ~42% of interior canopy lobes become pointed crowns of varied height/width (radius ×0.42–0.64, height ×1.25–2.05 + 1.0–4.5 m) in close canopy greens; crest fingers and 54 ridge spires retained.
- **Mottled grass-tint seam**: `ks097_far_grass_w` / `ks097_far_grass_l` materials + `_grass_mottle` two-octave noise (~14–34 m) create ragged feathery patches across the tan seam and meadow; seam strip 10 cols × 40 z-rows (no brick staggering).
- **Budget**: lean hedge cards step 1.80/1.46 cap 98; EAS GLB 2.129 MiB.
- **GLB metrics (cycle 9)**: `hasenhecke_west` 1.982 MiB / 46,574 v; `enkeberg_terraces` 2.065 MiB / 35,256 v; `south_depot` 1.115 MiB / 15,751 v; `north_edge` 1.728 MiB / 24,202 v; `fulda_valley_east` 2.129 MiB / 54,402 v. 0 baked trees, 0 SOF2, 0 WebP/Draco, 0 opaque water quads.
- **Trees**: 2,590 native `tree_*_lod1.glb` entries (5 GLB + 2,590 trees = 2,595 registered entries); min pair 7.05 m.
- **Cycle 9 Audit**: `qa/audit_cycle_09.json` — `passed=True`, `100% PASS — KS-097`, 5/5 GLBs (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`), registration PASS, global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`).
- **Cycle 9 Renders**: `renders/cycle_09/` — 56 cameras via `render_engine_qa.py --split 4` (rc=0) + sheet `sheets/comparison_00_sv_commons_03.jpg`.


## Cycle 10 Build Plan & Results (5 sub-block GLBs, all <= 2.15 MiB)
- **Seam subdivision & soft mottle**: seam strip 13 cols × 56 z-rows (~7–9 m × 25 m cells); `_grass_mottle` frequency raised (~9–22 m); `ks097_far_grass_w` (0.365,0.385,0.160) and `ks097_far_grass_l` (0.285,0.352,0.136) pulled halfway toward tan/meadow tones.
- **Budget-neutral rebalance**: canopy heightfield 30×29 → 26×25, `MAX_DOMES` 148 → 126, `SPIRE_CAP` 54 → 44; EAS GLB 2.139 MiB.
- **GLB metrics (cycle 10)**: `hasenhecke_west` 1.982 MiB / 46,574 v; `enkeberg_terraces` 2.065 MiB / 35,256 v; `south_depot` 1.115 MiB / 15,751 v; `north_edge` 1.728 MiB / 24,202 v; `fulda_valley_east` 2.139 MiB / 53,426 v. 0 baked trees, 0 SOF2, 0 WebP/Draco, 0 opaque water quads.
- **Trees**: 2,606 native `tree_*_lod1.glb` entries (5 GLB + 2,606 trees = 2,611 registered entries); min pair 7.05 m.
- **Cycle 10 Audit**: `qa/audit_cycle_10.json` — `passed=True`, `100% PASS — KS-097`, 5/5 GLBs (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`), registration PASS, global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`).
- **Cycle 10 Renders**: `renders/cycle_10/` — 58 cameras via `render_engine_qa.py --split 4` (rc=0) + sheet `sheets/comparison_00_sv_commons_03.jpg`.


## Cycle 11 Build Plan & Results (5 sub-block GLBs, all <= 2.15 MiB)
- **3-tone seam mosaic**: added `ks097_far_grass_m` (0.324,0.367,0.147); `far_mat` restricts grass_w/m/l+tan mosaic to the narrow seam band, uniform meadow beyond.
- **Valley meadow pocket**: `_forest_mask` now carves an inverted feathered pocket (x~11060..11430, z~-9755..-9375, 34 m rim) matching the DOP20 pasture corridor; shelter, info board and trail fork sit in open meadow.
- **Trail micro-polish**: `add_trail_shelter` (4-post timber Wald-Schutzhütte, mono-pitch slate roof, plank back wall, log bench) at ~(11250,-9646); `add_trail_info_board` (timber posts + pitched slate cap + white map panel) near picnic site; `add_trail_waymark` ×3 (red/white blaze posts) along the August-Fischmann-Weg loop. All feet buried >=1.05 m below plateau.
- **Budget-neutral**: canopy heightfield 25×24, 120 lobes, 42 spires, hedge cap 92. GLB sizes: 1.982 / 2.065 / 1.115 / 1.728 / 2.128 MiB.
- **Trees**: 2,607 native `tree_*_lod1.glb` entries (linden 481, oak 743, birch 675, conifer 708), total 2,612 entries.
- **Cycle 11 Audit**: `qa/audit_cycle_11.json` — `passed=True`, `100% PASS — KS-097`, 0 errors/warnings, registration PASS, global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`).


## Cycle 12 Build Plan & Results (5 sub-block GLBs, all <= 2.15 MiB)
- **Valley-pocket rim scatter**: 28 native `tree_*_lod1.glb` accents (sp_margin species mix, min_d 7.6 m) along west/north/south/east rims of the Fulda meadow pocket + 2 short lean-hedge strips (`privet_trimmed` north rim, `wild_shrub_slope` east rim). Trail/river/rect clearances respected.
- **Soft meadow rim gradient**: `far_mat` feathered `m<0.30/0.52` thresholds darken the forest-edge skirt so pasture dissolves into canopy.
- **Budget**: canopy lobes 120->112, spires 42->38; EAS 2.137 MiB; other 4 GLBs byte-identical.
- **GLB metrics (cycle 12)**: `hasenhecke_west` 1.982 MiB / 46,574 v; `enkeberg_terraces` 2.065 MiB / 35,256 v; `south_depot` 1.115 MiB / 15,751 v; `north_edge` 1.728 MiB / 24,202 v; `fulda_valley_east` 2.137 MiB / 54,666 v. 0 baked trees, 0 SOF2, 0 WebP/Draco, 0 opaque water quads.
- **Trees**: 2,625 native entries, total 2,630 registered entries.
- **Cycle 12 Audit**: `qa/audit_cycle_12.json` — `passed=True`, `100% PASS — KS-097`, registration PASS, global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`).
- **Cycle 12 Renders**: `renders/cycle_12/` — 6 key cameras + `sv_commons_03.jpg`; sheet `sheets/comparison_00_sv_commons_03.jpg`. (One camera at x=11020 outside tiles failed `settle` — replaced by diag_c12_rim_north from x=11020,-9280 which rendered ok.)


## Cycle 13 Polish (5 sub-block GLBs, all <= 2.15 MiB)
- Added 3-block granite trail cairn (~11236,-9642) + 2-arm timber fingerpost (~10944,-9846); canopy lobes 112->108; EAS GLB 2.136 MiB.
- Audit `qa/audit_cycle_13.json`: 100% PASS, 0 errors/warnings, 5/5 GLBs, THA 6/6, Baunatal untouched, 2,628 registered entries (2,623 native trees).
- Renders: `renders/cycle_13/` (5 key views + sheet `sheets/comparison_00_sv_commons_03.jpg`).


## Cycle 14 Maintenance Polish (5 sub-block GLBs, all <= 2.15 MiB)
- South-rim hedge strip (~160 m) added (3 rim hedges total, 28 rim trees); 4th cairn capstone + flanking Wanderstein with red blaze; lobes 102->88, spires 38->34; EAS 2.147 MiB.
- Audit `qa/audit_cycle_14.json`: 100% PASS, 0 errors/warnings, 2,629 entries (2,624 native trees), THA 6/6, Baunatal untouched, 0 water quads.
- Renders: `renders/cycle_14/` (4 key views + sheet `sheets/comparison_00_sv_commons_03.jpg`).


## Cycle 15 FINAL SIGN-OFF
- Final state held from Cycle 14 with full re-audit: `qa/audit_cycle_15.json` 100% PASS, 5/5 GLBs (1.982, 2.065, 1.115, 1.728, 2.147 MiB), 0 errors/warnings, 0 road hits/levitation/wheel sink/curb wavy/mask overlaps, THA 6/6, Baunatal untouched, 0 water quads, 0 baked trees, 2,629 entries (2,624 native trees).
- Sign-off renders: `renders/cycle_15/` (4 key views + sheet `sheets/comparison_00_sv_commons_03.jpg`).


## Cycle 16 Polish (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Smooth lobe faces re-oriented outward via Newell normal (fixes backface-culled canopy holes); `far_mat` canopy floor switched from contour-parallel mask bands to `_canopy_wave`-driven organic mottled greens (`forest_d` / `forest` / `canopy_d`).
- Lobes 88->80; GLB sizes 1.984, 2.067, 1.117, 1.729, 2.137 MiB. Audit `qa/audit_cycle_16.json`: 100% PASS, 0 errors/warnings, 2,620 entries (2,615 native trees), THA 6/6.
- Renders: `renders/cycle_16/` (8 cameras + sheet `sheets/comparison_00_sv_commons_03.jpg`).


## Cycle 17 Polish (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Canopy lobes: flat outward normals via Newell orientation (`smooth=False`); far canopy heightfield 28x29 flat-shaded with raised relief `y += m*(7.5+5.5*cw^1.25)`; lobes 60, spires 31.
- GLB sizes 1.984, 2.067, 1.117, 1.729, 2.139 MiB (EAS 2.139 MiB). Audit `qa/audit_cycle_17.json`: 100% PASS, 0 errors/warnings, 2,620 entries (2,615 native trees), THA 6/6, Baunatal untouched, 0 water quads.
- Renders: `renders/cycle_17/` (8 cameras + sheet `sheets/comparison_00_sv_commons_03.jpg`).


## Cycle 18 Polish (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Raised far-east canopy roof `y += m*(13.0+5.2*cw^1.25)`; east tree scales 0.78..0.98; `ks097_far_riparian` floodplain tone for rv<20; lobes 58.
- GLB sizes 1.984, 2.067, 1.117, 1.729, 2.137 MiB. Audit `qa/audit_cycle_18.json`: 100% PASS, 0 errors/warnings, 2,620 entries (2,615 native trees), THA 6/6, Baunatal untouched.
- Renders: `renders/cycle_18/` (8 cameras + sheet `sheets/comparison_00_sv_commons_03.jpg`).


## Cycle 19 Polish (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Far-canopy crest tone variation via slow secondary wave (canopy_l/m/d on crests cw>0.62); no geometry changes (lobes 58, spires 31).
- GLB sizes 1.984/2.067/1.117/1.729/2.136 MiB. Audit `qa/audit_cycle_19.json`: 100% PASS, 0 errors/warnings, 2,620 entries (2,615 native trees), THA 6/6, Baunatal untouched.
- Renders: `renders/cycle_19/` (8 cameras + sheet `sheets/comparison_00_sv_commons_03.jpg`).


## Cycle 20 Polish (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Crest contrast narrowed (canopy_l >0.58, canopy_m >0.02) and canopy_l darkened to (0.072,0.128,0.048); no geometry change.
- GLB sizes 1.984/2.067/1.117/1.729/2.136 MiB. Audit `qa/audit_cycle_20.json`: 100% PASS, 0 errors/warnings, 2,620 entries (2,615 native trees), THA 6/6, Baunatal untouched.
- Renders: `renders/cycle_20/` (3 key views).


## Cycle 21 Polish (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- 4 new native tree scatter lines along far-east canopy edges/clearings (SW/N/pocket SE/NE clearing) -> 44 rim trees + 3 hedges; GLBs unchanged (1.984/2.067/1.117/1.729/2.136 MiB).
- Audit `qa/audit_cycle_21.json`: 100% PASS, 0 errors/warnings, 2,622 entries (2,617 native trees), THA 6/6, Baunatal untouched.
- Renders: `renders/cycle_21/` (4 key views).


## Cycle 22 Polish (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- 4 new valley-pocket corner shrub/grove hedges (7 rim hedges total); budget trims: lobes 42, spires 26, lean-hedge cap 74.
- GLB sizes 1.984/2.067/1.117/1.729/2.131 MiB. Audit `qa/audit_cycle_22.json`: 100% PASS, 0 errors/warnings, 2,614 entries (2,609 native trees), THA 6/6, Baunatal untouched.
- Renders: `renders/cycle_22/` (3 key views).


## Cycle 23 Polish (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Far grid: diagonal split per-triangle materials (custom flat-upward `_emit_far_tri`), 23x24 grid; 3-step noise-driven meadow tones with new `ks097_far_meadow_m` and tightened palette; lobes 38, spires 24.
- GLB sizes 1.984/2.067/1.117/1.729/2.123 MiB. Audit `qa/audit_cycle_23.json`: 100% PASS, 0 errors/warnings, 2,618 entries (2,613 native trees), THA 6/6, Baunatal untouched.
- Renders: `renders/cycle_23/` (3 key views).


## Cycle 24 Polish (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Far grid 25x26 per-triangle diagonal materials; lobes 34, spires 20; GLB sizes 1.984/2.067/1.117/1.729/2.131 MiB.
- Audit `qa/audit_cycle_24.json`: 100% PASS, 0 errors/warnings, 2,628 entries (2,623 native trees), THA 6/6, Baunatal untouched.
- Renders: `renders/cycle_24/` (3 key views).


## Cycle 25 Polish (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Hash-dithered 3-tone meadow (`_tri_hash`), closer meadow palette; removed pale `canopy_l` from canopy floor (m/forest/d only); 2 new margin shrub clumps along tan->green verge (11 rim hedges total).
- Budget: lobes 12, spires 12, lean-hedge cap 64. GLB sizes 1.983/2.066/1.117/1.727/2.136 MiB.
- Audit `qa/audit_cycle_25.json`: 100% PASS, 0 errors/warnings, 2,637 entries (2,632 native trees), THA 6/6, Baunatal untouched.
- Renders: `renders/cycle_25/` (3 key views).


## Cycle 26 Stability Check (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- No geometry changes. Audit `qa/audit_cycle_26.json`: 100% PASS, 0 errors/warnings, sizes 1.983/2.066/1.117/1.727/2.136 MiB, 2,637 entries (2,632 native trees), THA 6/6.
- Renders: `renders/cycle_26/` (3 cameras + sheet `sheets/comparison_00_sv_commons_03.jpg`).


## Cycle 27 Polish (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Tan seam branch: high-frequency hash-dithered straw/grass swatches (`ks097_far_meadow_tan2` added, `tan` slightly toned, grass_w/m/l gated by hash).
- GLB sizes 1.983/2.066/1.117/1.727/2.137 MiB. Audit `qa/audit_cycle_27.json`: 100% PASS, 0 errors/warnings, 2,637 entries (2,632 native trees), THA 6/6.
- Renders: `renders/cycle_27/` (3 cameras + sheet `sheets/comparison_00_sv_commons_03.jpg`).


## Cycle 28 Polish (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Green meadow branches in `far_mat` upgraded to 4-step hash-dithered tones (meadow/m/d/grass_l) with slightly deeper d/grass_l swatches.
- GLB sizes 1.983/2.066/1.117/1.727/2.137 MiB. Audit `qa/audit_cycle_28.json`: 100% PASS, 0 errors/warnings, 2,637 entries (2,632 native trees), THA 6/6.
- Renders: `renders/cycle_28/` (3 cameras + sheet `sheets/comparison_00_sv_commons_03.jpg`).


## Cycle 29 Tone Polish + High-Altitude Critique (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Darkened pale far canopy facets and deepened 4-step meadow tones slightly; sizes 1.983/2.066/1.117/1.727/2.137 MiB.
- High-altitude finding: fallback slab has hard rectangular boundary at SUB_EAS edge against sky + sawtooth seam along x≈11000; score 9.92.
- Audit `qa/audit_cycle_29.json`: 100% PASS, 0 errors/warnings, 2,637 entries (2,632 native trees), THA 6/6.


## Cycle 30 High-Altitude Fallback Polish (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Seam strip 13x64 rows, first column matched to cached edge; far slab 75 m edge roll-off + 160 m hash border feather (forest->meadow); interior canopy calmed to dominant forest tone; lobes 10, spires 10.
- GLB sizes 1.983/2.066/1.117/1.727/2.142 MiB. Honest finding: rectangular slab against sky + zigzag border quilt + seam serration persist at 45° high altitude; score 9.88.
- Audit `qa/audit_cycle_30.json`: 100% PASS, 0 errors/warnings, 2,630 entries (2,625 native trees), THA 6/6.


## Cycle 31 Fallback Review (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Far canopy floor: smooth noise tones (forest_d/forest/canopy_d); border smooth rim bands (<48 m meadow, <118 m meadow_d); wavy slab inset (22 m E, 16 m N/S); 135 m roll-off 6 m deep. Sizes 1.983/2.066/1.117/1.727/2.142 MiB.
- Honest finding at 45°: fallback slab still appears as a raised pale-green panel detached from cached foggy terrain, stair-stepped L forest block; structural limit without FSB tiles 422–423. Score 9.55.
- Audit `qa/audit_cycle_31.json`: 100% PASS, 0 errors/warnings, 2,630 entries (2,625 native trees), THA 6/6.


## Cycle 32 Attempted Organic Fallback + Revert (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Tried radial-clearings mask, fog-matched palette, lower 5.8+3.4 m canopy roll, 28x29 grid -> audit FAIL `levitation_count=1` (lowered surface left a grounded prop floating); reverted to Cycle 31 build, rebuilt, re-audited 100% PASS.
- Honest high-altitude read: far-east fallback is a raised green slab with stair-stepped forest block; score 9.50. Sizes 1.983/2.066/1.117/1.727/2.142 MiB.
- Audit `qa/audit_cycle_32.json`: 100% PASS, 0 errors/warnings, 2,630 entries (2,625 native trees), THA 6/6.


## Cycle 33 Organic Fallback (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Fixed inverted `_blob_cut` blend; radial wavy clearings + curved forest edge; fog-matched palette; canopy roll lowered 9+4 m on unchanged base surface (levitation=0); 28x29 grid; EAS 2.144 MiB.
- GLB sizes 1.983/2.066/1.117/1.727/2.144 MiB. Audit `qa/audit_cycle_33.json`: 100% PASS, 0 errors/warnings, 2,633 entries (2,628 native trees), THA 6/6.
- Honest high-altitude read: organic outline works, but large ~45-65 m sawtooth boundary triangles + washed-out fog palette still read artificial; score 9.45.


## Cycle 34 Palette Balance + Boundary Dither (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Far palette re-tinted to mid saturation; forest-mask jitter + fringe-band speckle mixes (meadow_d/hillside/forest_d and hillside/forest_d/forest). GLB sizes 1.983/2.066/1.117/1.727/2.144 MiB.
- Audit `qa/audit_cycle_34.json`: 100% PASS, 0 errors/warnings, 2,633 entries (2,628 native trees), THA 6/6.
- High-altitude read: better blends; sawtooth teeth, small water sliver, sky boundary remain; score 9.50.


## Cycle 35 Canopy Sliver Fix (status in_progress, 5 sub-block GLBs <= 2.15 MiB)
- Canopy bump 9.0+4.0 -> 11.5+4.6 m (base untouched, levitation=0); east-belt tree scales 0.74-0.92; sliver pixels 42 -> 8. GLB sizes 1.983/2.066/1.117/1.727/2.144 MiB.
- Audit `qa/audit_cycle_35.json`: 100% PASS, 0 errors/warnings, 2,633 entries (2,628 native trees), THA 6/6. Score 9.52.
