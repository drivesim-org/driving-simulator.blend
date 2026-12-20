# KS-063 — Kirchditmold / Tram 4 & Zentrum (Architecture Notes)

## 1. Sector Identity & Ground Truth
- **Sector**: `KS-063` — Kirchditmold / Tram 4 & Zentrum (Tier 2, Kirchditmold, Kassel)
- **bbox_world**: `[2400, 3350, -8250, -7100]` (`xmin=2400, xmax=3350, zmin=-8250, zmax=-7100`; `-z` is North)
- **anchor_xz**: `[2950, -7750]` (`terrain_y` ≈ 202.6 m; relief 179.9–230.6 m)
- **supersedes**: `['kassel_kirchditmold_tram4']`
- **Ground truth**: 180 LoD2 footprints (median height 6.95 m, max 43.2 m) + 1,556 OSM footprints (1,395 matched buildings, 15 named, 23 shops, 27 POIs), 437 road segments, 190 junctions, 38 tram rail pieces (13 kind=0 street tram), 4 FSB transit stops.

## 2. Key Architectural & Urban Features
1. **Kirche Kirchditmold (Hero Landmark)** — `(2985.1, -7826.1)`, LoD2 height 43.2 m, footprint 748 m², LoD2 polygon 12 pts.
   - Classicist Saalkirche by Simon Louis du Ry (1792): white plastered nave 37.4×17.5 m with steep dark slate gable roof, sandstone plinth/pilasters/quoins/eaves cornice, 5 bays of tall round-arched windows with tracery mullions + east gable arched windows.
   - Square west tower (7.1×8.9 m) with sandstone quoins/string courses, arched windows, clocks on W/N/S faces, louvered belfry openings, chamfered slate-clad belfry stage (1910 rebuild), 4 sandstone corner finials, octagonal slate spire to ~42 m + gold cross to 43.2 m; west portal with steps, south porch, east sacristy.
   - Churchyard: low sandstone perimeter wall with coping/piers, cobbled ground-conforming paths, 15 headstones, memorial obelisk, benches, planters, bollards, hedges, linden/oak tree ring.
2. **Kirchditmold Center & Village Core**: Gemeindehaus `(3003.7,-7790.4)`, Altes Schulhaus `(3097.4,-7847.7)`, Altes Pfarrhaus `(3211.0,-7692.6)`, Turnhalle Grundschule `(3000.7,-7607.9)`, VfL Kassel `(3115.3,-7539.5)`, Umspannwerk West `(3302.9,-7132.5)`, Edeka `(2978.2,-8224.1)` + EDEKA Getraenkemarkt `(3010.5,-8228.1)`, Niva Home Concept `(3170.8,-7893.7)`. 20 real OSM/GT shopfronts mapped with sign textures + awnings.
3. **Tram 4 Corridor**: dual Kirche Kirchditmold platforms `(3135,-7815)..(3107,-7826)` & `(3098,-7823)..(3067,-7832)` + Riedwiesen platforms `(2596,-7964)..(2628,-7956)` + Teichstrasse platform; granite curb skirts, ConcreteLightDE coping, 0.58 m yellow tactile band + white safety line, double embedded `RM_TramRailSteel` rails at 1.435 m gauge, two parallel catenary mast/wire rows, KVG glass shelters with timetable panel + platform benches, NVV stop pylons at Kirchplatz, Harleshaeuser, Riedelstrasse & Teichstrasse stops.
4. **Sidewalks/Curbs**: 37 pre-scanned clear, low-curvature road-edge runs (~1.38 km) emitted with `BordsteinGranitDE` curb + 20 cm `granite_de` top + `concrete_block_de` sidewalk + outer skirt, strictly off GM_ASPHALT.
5. **Street Furniture & Vegetation**: 640 native `tree_*_lod1.glb` entries (linden/oak/birch) spaced ≥ 7 m; slope-safe custom streetlamps (buried plinth), park benches, hex concrete planters with shrubs, hedges, bollards, StVO signs (custom grounded builder), post boxes, recycling bank, crosswalks (subdivided at live road_y + 0.021), ~6 parked cars in verified flat pockets.

## 3. Cycle 2 Sub-Block Plan (8 Disjoint Sub-Blocks, <= 2.20 MiB Each)
All 8 boxes partition the full sector bbox with zero overlap (masks disjoint):
1. `ks063_west_north` — `[2400, 2720] x [-8250, -7675]` (NW residential, Riedwiesen stop platforms/shelter, stream verge) — 100 blds
2. `ks063_west_south` — `[2400, 2720] x [-7675, -7100]` (SW residential & lanes) — 104 blds
3. `ks063_north_edeka` — `[2720, 3350] x [-8250, -8050]` (EDEKA + Getraenkemarkt, Riedelstrasse stop, forecourt) — 104 blds
4. `ks063_zentrum_nw` — `[2720, 3050] x [-8050, -7750]` (Hero Kirche Kirchditmold + churchyard + Gemeindehaus) — 100 blds
5. `ks063_east_north_tram4` — `[3050, 3350] x [-8050, -7750]` (Tram 4 Kirche/Harleshaeuser stops, Kirchplatz, Altes Schulhaus) — 94 blds
6. `ks063_zentrum_sw` — `[2720, 3050] x [-7750, -7400]` (Historic village core / Wahlersaeuser Str.) — 108 blds
7. `ks063_east_south_tram4` — `[3050, 3350] x [-7750, -7400]` (Teichstrasse stop, Altes Pfarrhaus, VfL Kassel) — 96 blds
8. `ks063_south_sport` — `[2720, 3350] x [-7400, -7100]` (Turnhalle, TSG, Herkulesstube, sports grounds) — 102 blds

**Totals (Cycle 2 audit)**: 808 buildings, 330,403 verts, 8 GLBs (1.962–2.200 MiB), 640 native trees, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, 0 Cyrillic, 0 dup IDs, sacred THA 6/6 intact.

## 4. Cycle 2 Lessons Learned
- MapKit `props.add_stvo_sign` has a local/world Z offset bug that levitates mounting clamp meshes (+6.5 m) — replaced with custom grounded StVO builder.
- Sidewalk ribbons (`streets.add_sidewalk` / custom scanner) must only be emitted on road edges with bounded grade (< ~3.5%) and verified y-step < 0.03 m / 3 m station and curvature clamp, otherwise steep slopes (Zentgrafenstr. 7–10%) trigger curb_wavy or floating curbs. Pre-scanning 37 flat clear runs and emitting manual granite-curb + paver strips yielded 0 curb_wavy and 0 road hits.
- Compact custom facade windows (frame backing quad + glass quad + optional mullion/sill) cost ~18 verts per window vs ~170/mapkit's deep recess; allows ~100 buildings per 41k-vert/2.2 MiB GLB.


---

## 5. Cycle 3 Architecture & Sub-Block Upgrade (10 Disjoint Sub-Blocks, <= 2.20 MiB Each)
All 10 boxes partition the full sector bbox `[2400,3350] x [-8250,-7100]` with zero overlap:
1. `ks063_west_nw` — `[2400,2570] x [-8250,-7675]` — 103/105 blds, 80 trees, 1.849 MiB
2. `ks063_west_ne` — `[2570,2720] x [-8250,-7675]` — 119/121 blds, 80 trees, 2.183 MiB
3. `ks063_west_sw` — `[2400,2570] x [-7675,-7100]` — 99/99 blds, 80 trees, 1.931 MiB
4. `ks063_west_se` — `[2570,2720] x [-7675,-7100]` — 102/103 blds, 80 trees, 1.754 MiB
5. `ks063_north_edeka` — `[2720,3350] x [-8250,-8050]` — 111/167 blds, 80 trees, 2.192 MiB, sw=2,444 verts
6. `ks063_zentrum_nw` — `[2720,3035] x [-8050,-7750]` — 108/135 blds + Kirche Kirchditmold hero/churchyard, 80 trees, 2.093 MiB, sw=2,288 verts
7. `ks063_east_north_tram4` — `[3035,3350] x [-8050,-7750]` — 101/171 blds + Tram 4 Kirche/Harleshaeuser stops, 80 trees, 2.070 MiB, sw=5,776 verts
8. `ks063_zentrum_sw` — `[2720,3035] x [-7750,-7400]` — 115/166 blds, 80 trees, 2.151 MiB, sw=4,688 verts
9. `ks063_east_south_tram4` — `[3035,3350] x [-7750,-7400]` — 104/163 blds + Teichstrasse stop, 80 trees, 2.185 MiB, sw=476 verts
10. `ks063_south_sport` — `[2720,3350] x [-7400,-7100]` — 112/127 blds, 80 trees, 2.192 MiB, sw=1,096 verts

**Cycle 3 totals**: 974 buildings, 448,340 verts, 10 GLBs (1.754–2.192 MiB), 798 native linden trees, 52 sidewalk runs / 2,690 m, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, 0 tree-close violations outside Baunatal, sacred THA 6/6 intact, 0 Cyrillic, 0 duplicate IDs.

**Cycle 3 additions**:
- Custom materials: `RM_TramRailBedDE` (dark cobble rail bed strip, 1.95 m wide at +0.016 m), `ShutterGreenDE`, `ShutterBrownDE`, `RailIronDE`, `BalconySlabDE`, `BalconyRailPanelDE`.
- Crisp TrueType shop signs via `_apply_crisp_signs` (DejaVuSans/LiberationSans-Bold, 256x64 baseline SOF0 JPEG, `ShopSign_ks063_<hash>`), 32 pseudo-shop names + 20 real OSM shops; Tram 4 ad vitrine + LED departure textures (`KS063_AdVitrineDE`, `KS063_LedDisplayDE`) on platform shelters and pole-mounted displays.
- Kirche Kirchditmold churchyard: wrought-iron picket railings (~1.15 m) atop low sandstone walls with pier caps, 3 lawn patches, ~28 plinth-mounted headstones, 16 curated linden/oak trees at >= 6.8 m pairwise spacing; new close-up diagnostics `diag_kirche_kirchditmold.jpg` and `diag_kirche_churchyard.jpg`.
- Residential facades: balconies on 3+ story apartments, roof dormers, shutters, 4-side detailed windows, shopfront awnings.
- Slope-adaptive sidewalk scanner (step 2.0 m, exact asphalt edge + 0.35 m gap confirmation, adaptive widths full/narrow/0.46 m curb-only, 2-pass smoothing, slope <= 0.135, midpoint asphalt checks) -> 52 runs / 2,690 m.

## 6. Cycle 3 Lessons Learned
- Vertex budget is now the binding constraint in dense eastern/mid blocks: `bld_cap = VM - 7500` (40,500 verts) stops building addition early, leaving 379 smaller footprints unbuilt. Cycle 4 must cut per-building vertex cost for small/shed structures and rebalance budget, or trim low-value detail verts.
- The sidewalk scanner still only inspects 5 named roads, so all 4 west blocks got 0 sidewalk verts; next cycle extend to all `osm.streets` + footways inside bbox.
- At 10 GLBs near 2.2 MiB, image/material count (40–47 images) drives compaction to 320–384 px on core blocks; consolidating sign textures is needed to keep sharp facade detail and headroom.
- Dedicated close-up cameras are easy to render separately with `render_engine_qa.py --cameras cams_kirche_extra.json --split 2` in ~33 s.


---

## 6. Cycle 4 Architecture & Sub-Block Upgrade (13 Disjoint Sub-Blocks, <= 2.20 MiB Each)
All 13 boxes partition `[2400,3350] x [-8250,-7100]` with zero overlap:
1. `ks063_west_nw` `[2400,2570] x [-8250,-7675]` — 103/105 blds, sw=5,925 verts, 80 trees, 1.907 MiB (480px)
2. `ks063_west_ne` `[2570,2720] x [-8250,-7675]` — 119/121 blds, sw=4,760 verts, 80 trees, 2.058 MiB (480px)
3. `ks063_west_sw` `[2400,2570] x [-7675,-7100]` — 99/99 blds, sw=2,930 verts, 80 trees, 1.693 MiB (480px)
4. `ks063_west_se` `[2570,2720] x [-7675,-7100]` — 102/103 blds, sw=3,300 verts, 80 trees, 1.578 MiB (480px)
5. `ks063_north_edeka_w` `[2720,3100] x [-8250,-8050]` — 76/78 blds (Edeka/Getraenkemarkt/Scanhaus/Tankstellen), sw=4,685 verts, 80 trees, 2.075 MiB (480px)
6. `ks063_north_edeka_e` `[3100,3350] x [-8250,-8050]` — 88/89 blds, sw=3,845 verts, 80 trees, 1.867 MiB (480px)
7. `ks063_zentrum_nw` `[2720,3015] x [-8050,-7750]` — 116/117 blds + Kirche Kirchditmold hero/gates/headstones/23-tree ring, sw=2,035 verts, 96 trees, 2.030 MiB (448px)
8. `ks063_east_north_tram4` `[3015,3175] x [-8050,-7750]` — 89/92 blds (Altes Schulhaus, Niva Home Concept) + Tram 4 Kirchplatz stops + static KVG Tram 4 car, sw=1,740 verts, 64 trees, 2.053 MiB (480px)
9. `ks063_east_mid_n` `[3175,3350] x [-8050,-7750]` — 94/97 blds (Harleshaeuser commercial spine), sw=3,340 verts, 80 trees, 2.045 MiB (480px)
10. `ks063_zentrum_sw` `[2720,2900] x [-7750,-7400]` — 108/109 blds, sw=4,455 verts, 80 trees, 1.985 MiB (480px)
11. `ks063_zentrum_s` `[2900,3160] x [-7750,-7400]` — 106/108 blds (Turnhalle Grundschule, VfL Kassel), sw=4,820 verts, 80 trees, 2.163 MiB (480px)
12. `ks063_east_south_tram4` `[3160,3350] x [-7750,-7400]` — 105/112 blds (Altes Pfarrhaus, Teichstrasse stop), sw=5,085 verts, 80 trees, 2.038 MiB (448px)
13. `ks063_south_sport` `[2720,3350] x [-7400,-7100]` — 125/127 blds (TSG, Herkulesstube, Umspannwerk West), sw=8,005 verts, 80 trees, 2.093 MiB (384px)

**Cycle 4 totals**: 1,330 buildings (98.0% of 1,357 candidates), 485,682 verts, 13 GLBs (1.578–2.163 MiB), 1,038 native trees, 13/13 blocks with curbed sidewalks (388 pre-scanned runs, ~26.8 km candidate network), 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, 0 tree-close outside Baunatal, 0 Cyrillic, 0 dup IDs.

**Cycle 4 core additions**:
- `_CompactBuilding` / `_build_compact_shell`: lightweight gable/hip/flat shell (~40-50 verts) with outward walls, 1.8 m buried skirt, eave overhang/fascia, exact OBB collision box; used for non-named houses under 240 m² (mapkit BuildingHandle retained for large/named heroes).
- Shared shop signage atlas (`_ensure_shop_atlas`, `_shop_sign_uv_rect`, `ShopSign_KS063_AtlasDE`): 4×N 256×64 baseline JPEG grid loaded once per block; eliminates per-sign images/materials.
- Shared-vertex sidewalk emitter (`_add_shared_quad`, `_emit_sidewalk_strip`): contiguous per-run vertex sharing across curb riser/top/sidewalk/skirt (~2.5 verts/m vs 8 verts/m); slope scanner extended to all residential/living/tertiary/secondary/named-service OSM streets.
- Kirche Kirchditmold churchyard: perimeter walls with wrought-iron railings realigned at 3 gateways, carved sandstone gate posts + open iron double gates, connected cobble path network, 7 varied headstone families (~32 monuments including 4 granite family graves), 23 curated linden/oak ring trees (>=6.75 m pairwise), `GraniteDarkDE` material.
- Static articulated KVG Kassel Tram 4 car (`_add_kvg_tram4_car`) along Track A at Kirche stop (`s0=80 m`, `Ltot=24 m`, `shift=0.38 m`): 3 modules, bellows, green skirt/doors, red accent stripe, dark glass band, white pillars, sloped windscreens, head/tail lamps, roof HVAC pods, chrome pantograph to catenary height, 6 grounded bogie/wheel assemblies.
- Platform upgrades: shelters repositioned strictly inside exact platform polygons at yaw 157.6°, `ShelterGlassCrispDE` + `ShelterGlassSheenDE` sheen strips, enclosed side glass, green KVG posts/roof trim, transom/mullions; bolder twin-post LED departure totem (1.34×0.72 m, 256×128 atlas) inside both platforms; doubled catenary contact wire cross-section.
- Extra close-up cameras (`renders/cycle_04/cams_kirche_extra.json`): Kirche churchyard, tram4_kirchplatz, tram4_stop_side, churchyard_gate.

## 7. Cycle 4 Lessons Learned
- Pure mapkit `add_building` shells cost 116–174 verts each (mostly 20-vert plinth/box trim + gutter repeats), so 1,150+ buildings across 10 GLBs cannot fit 2.2 MiB at high tex resolution without a compact shell for ordinary houses; mapkit handles are still best reserved for large/named landmarks.
- Floor/roof geometry must cover all vertical bands: compact flat shells need wall faces up to `eave + roof_h` plus cap slab; pitched shells need side walls to `y_roof` so no gap appears under roof edge.
- Shared atlas + shared-vertex sidewalk emitters cut both texture count and block vertex cost by ~30–40%, letting 13 GLBs hold 448–480 px textures and 100% sidewalk presence across west blocks.
- `VK = 35000` verts (with `bld_cap = VM - 3800`) is the practical sweet spot for 2.20 MiB GLBs with ~0.6–0.8 MiB of textures; dense hero blocks (`zentrum_nw`) need `_room` guards on decorative hedges/benches to protect Kirche + churchyard budget.
- Dedicated `_room` guards remain essential: `_add_kirche_kirchditmold` plus gates/headstones/railings costs ~11.8k verts, so details thresholds for `zentrum_nw` must account for buildings (~24k) + Kirche (~12k) + sidewalks (~2k).
- `render_engine_qa.py --cameras cams_kirche_extra.json --split 2` is fast (~41 s) and decisive for tram/churchyard QA.


---

## 8. Cycle 5 Architecture & Sub-Block Upgrade (13 Disjoint Sub-Blocks, <= 2.108 MiB Each)
All 13 boxes partition `[2400,3350] x [-8250,-7100]` with zero overlap:
1. `ks063_west_nw` `[2400,2570] x [-8250,-7675]` — 103/105 blds, sw=5,128 v, 80 trees, 1.921 MiB (512px)
2. `ks063_west_ne` `[2570,2720] x [-8250,-7675]` — 119/121 blds, sw=3,456 v, 80 trees, 2.030 MiB (512px)
3. `ks063_west_sw` `[2400,2570] x [-7675,-7100]` — 99/99 blds, sw=2,344 v, 80 trees, 1.642 MiB (512px)
4. `ks063_west_se` `[2570,2720] x [-7675,-7100]` — 102/103 blds, sw=2,684 v, 80 trees, 1.592 MiB (512px)
5. `ks063_north_edeka_w` `[2720,3100] x [-8250,-8050]` — 77/78 blds, sw=3,816 v, 80 trees, 1.888 MiB (512px)
6. `ks063_north_edeka_e` `[3100,3350] x [-8250,-8050]` — 88/89 blds, sw=3,072 v, 80 trees, 1.674 MiB (512px)
7. `ks063_zentrum_nw` `[2720,3015] x [-8050,-7750]` — 116/117 blds + Kirche/churchyard, sw=2,056 v, 96 trees, 1.971 MiB (384px)
8. `ks063_east_north_tram4` `[3015,3175] x [-8050,-7750]` — 89/92 blds + Kirchplatz stops + sculpted KVG Tram 4 car, sw=1,564 v, 64 trees, 1.976 MiB (480px)
9. `ks063_east_mid_n` `[3175,3350] x [-8050,-7750]` — 94/97 blds, sw=3,120 v, 80 trees, 2.097 MiB (512px)
10. `ks063_zentrum_sw` `[2720,2900] x [-7750,-7400]` — 108/109 blds, sw=3,780 v, 80 trees, 1.801 MiB (512px)
11. `ks063_zentrum_s` `[2900,3160] x [-7750,-7400]` — 105/108 blds, sw=3,988 v, 80 trees, 2.092 MiB (512px)
12. `ks063_east_south_tram4` `[3160,3350] x [-7750,-7400]` — 105/112 blds, sw=4,156 v, 80 trees, 2.108 MiB (480px)
13. `ks063_south_sport` `[2720,3350] x [-7400,-7100]` — 125/127 blds, sw=3,972 v, 80 trees, 2.057 MiB (512px, restored from 384px)

**Cycle 5 totals**: 1,330 buildings, 469,050 verts, 13 GLBs (1.592–2.108 MiB), 466 images / 436 materials, 1,038 native trees, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, 0 tree-close outside Baunatal, 0 Cyrillic, 0 dup IDs.

**Cycle 5 core upgrades**:
- **Sculpted KVG Tram 4 car (`_add_kvg_tram4_car`)**: 5-station curved wrap-around fibreglass cab nose, panoramic curved wrap windscreen, red belt stripe, white roof brow, large bold `"4 MATTENBERG"` 256×128 LED header, individual framed side windows with rubber gaskets & white sash borders, split-leaf doors with yellow threshold steps & red edge cues, 4-insulator diamond pantograph with twin crossed-quad bars, detailed 6-bogie trucks (side frames, axleboxes, steel wheelsets, brake calipers, coil springs, underfloor pods), roof HVAC pods with louver strips & chrome rails (`TramRoofPodDE`, `TramInsulatorDE`).
- **Platform upgrades**: `_add_platform_shelter` switched to translucent double-sided `BusShelterGlassDE` (alpha 0.28) with interior kick-wall, bench & slim sheen bars; added `_add_timetable_totem`, `_add_platform_waste_bin`, and platform-edge safety bollards at Kirchplatz Platform A/B, Riedwiesen, and Teichstrasse.
- **Churchyard upgrades**: `_ensure_churchyard_mats` builds `ShopSign_KS063_HeadstoneAtlasDE` (4×2 weathered engraved/cross/moss/rain-streaked headstone faces) and `ShopSign_KS063_MownLawnDE` (lush tileable mown stripe lawn); `_emit_lawn_patch` clips to `_CHURCHYARD_POLY` with continuous UVs; added darker `SoilMulchDE` beds and `GravelWarmDE` path borders; `MossStoneDE` base trim on headstones.
- **Compact house & road-edge fixes**: restored gable-end windows, attic windows, gable soffit shadow trim, and varied chimneys (every 3rd) + dormers (every 3rd) on compact houses; preserved true multi-vertex LoD2 footprints for large L-shaped buildings (`n>4, area>=240 m²`, fixed Umspannwerk West); `_add_safe_hedge` segment-sampled asphalt/building guard (eliminated all ~2,000 hedge leaf-card road hits); `_in_bld_exact` exact rotated footprint check + 0.30m curb-only fallback + tighter `d_edge+0.05` in sidewalk scanner; continuous along-strip sidewalk UVs (`sa_len`). Result: 12/13 blocks drop 0 road-hit faces, only 4 remain in `zentrum_nw`.
- **Fixed close-up diagnostic cameras (`renders/cycle_05/cams_kirche_extra_v2.json`)**: corrected compass heading formula (`atan2(tx-cx, -(tz-cz))`) so Tram 4, shelters, and churchyard are directly framed; added `diag_tram4_shelter_close.jpg` and `diag_residential_gable.jpg`.

## 9. Cycle 5 Lessons Learned
- `_build_compact_shell` does not receive the variable `area` from `_build_fast_building` — use local `fp_area = abs(_poly_signed_area(pts))` inside `_build_compact_shell` (an `area` reference inside a `try/except` silently aborted ~72% of compact houses!).
- Multi-vertex footprints (`len(fp) != 4`) must use `/ len(fp)` for centroid, never `* 0.25` (which caused floating chimneys on 5–10 vertex shells in run 4).
- Go-based/OSM hedge leaf cards extend ~0.45 m beyond the centerline; checking centerline + both lateral edges + end caps along the segment eliminates 100% of `road_hits` while keeping full hedges.
- `compact_and_validate_glb` checks `total_out <= int(max_mb * 1048576)` strictly; `zentrum_nw` at 448 px was 2.21 MiB (+0.01 MiB over 2.20), dropping it to 384 px — need ~1.5k fewer verts or 1–2 fewer materials to hold 448 px.

## 10. Cycle 6 Architecture & Sub-Block Upgrade (13 Disjoint Sub-Blocks, <= 2.104 MiB Each)
1. `ks063_west_nw` `[2400,2570] x [-8250,-7675]` — 105/105 blds, 5 cars, sw=5,128 v, 80 trees, 2.071 MiB (480 px), 0 dropped
2. `ks063_west_ne` `[2570,2720] x [-8250,-7675]` — 121/121 blds, 4 cars, sw=3,456 v, 80 trees, 2.075 MiB (480 px), 0 dropped
3. `ks063_west_sw` `[2400,2570] x [-7675,-7100]` — 99/99 blds, 5 cars, sw=2,344 v, 80 trees, 1.798 MiB (480 px), 0 dropped
4. `ks063_west_se` `[2570,2720] x [-7675,-7100]` — 103/103 blds, 5 cars, sw=2,684 v, 80 trees, 1.741 MiB (480 px), 0 dropped
5. `ks063_north_edeka_w` `[2720,3100] x [-8250,-8050]` — 77/78 blds, 6 cars, sw=3,816 v, 80 trees, 2.062 MiB (480 px), 0 dropped
6. `ks063_north_edeka_e` `[3100,3350] x [-8250,-8050]` — 88/89 blds, 6 cars, sw=3,072 v, 80 trees, 1.783 MiB (480 px), 0 dropped
7. `ks063_zentrum_nw` `[2720,3015] x [-8050,-7750]` — 117/117 blds + Kirche/churchyard, 3 cars, sw=2,056 v, 96 trees, **2.083 MiB (448 px, jq=70)**, 0 dropped
8. `ks063_east_north_tram4` `[3015,3175] x [-8050,-7750]` — 91/92 blds + Kirchplatz stops + sculpted KVG Tram 4, 4 cars, sw=1,564 v, 64 trees, 2.104 MiB (480 px), 0 dropped
9. `ks063_east_mid_n` `[3175,3350] x [-8050,-7750]` — 97/97 blds, 8 cars, sw=3,120 v, 80 trees, 2.072 MiB (480 px, jq=70), 0 dropped
10. `ks063_zentrum_sw` `[2720,2900] x [-7750,-7400]` — 109/109 blds, 5 cars, sw=3,780 v, 80 trees, 1.950 MiB (480 px), 0 dropped
11. `ks063_zentrum_s` `[2900,3160] x [-7750,-7400]` — 108/108 blds, 5 cars, sw=3,988 v, 80 trees, 2.050 MiB (480 px), 0 dropped
12. `ks063_east_south_tram4` `[3160,3350] x [-7750,-7400]` — 111/112 blds, 5 cars, sw=4,156 v, 80 trees, 2.097 MiB (480 px), 0 dropped
13. `ks063_south_sport` `[2720,3350] x [-7400,-7100]` — 127/127 blds, 4 cars, sw=4,976 v, 80 trees, 2.087 MiB (480 px), 0 dropped

**Cycle 6 totals**: 1,353 buildings, 498,246 verts, 65 registered parked cars, 13 GLBs (1.741–2.104 MiB), 461 images / 601 materials, 1,038 native trees, 0 dropped road-hit faces across all 13, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact.

**Cycle 6 core upgrades**:
- **Tram 4 nose & LED header (`_add_kvg_tram4_car`)**: 6 smooth shell stations tucked behind a wider forward-bulging 5-segment fascia arc (`w_arc` ±0.86, z 0.52→0.815); 3-band sky-reflective panoramic windshield (`TramGlassDE` → `TramGlassMidDE` → `TramGlassTopDE`) + diagonal sheen streak + dark rubber gasket strips; twin wipers; headlights pushed proud (bezel/chrome/white lens/amber DRL); 3 grille slats + chrome KVG bar; red/green lower bumper & dark rub-rail; roof-cove 4:1 (384×96) LED header `"4 MATTENBERG" / "KIRCHDITMOLD 3MIN"` with dark bezel 35 mm behind LED face (inward = `- s_out * d`).
- **Tram side glazing fix**: `add_side_quad` / `add_roof_strip` subdivide long quads (~1.1 m / 1.6 m) along the curved track polyline; removed module-wide `plinth_dark_de` gasket band; allowed slim panes (`b - a >= 0.24`) beside doors; flattened 3-band gradient glass to one `halfw + 0.040` plane with sash rails at `+0.048` and door glass `+0.044` — eliminated both the dark z-fight blotch and floating highlight slivers.
- **Catenary**: contact wire 0.048/0.044 m crossed ribbons, messenger 0.038/0.036 m, thicker arms (0.075) & stay rods (0.048), 2 ceramic insulators (`CatenaryInsulatorDE`) per cantilever arm at 20%/88% span.
- **Footprint clearing**: raw LoD2 polygons normalized to physical CCW; `_fp_overhang_asphalt` checks true outward-bisector normals (both adjacent edge normals oriented outward by centroid); centroid `_shrink_to_clear` rescue for multi-vertex / compact / mapkit-pitched footprints; `_place_parked_cars` validates with `_in_bld_exact` (exact rotated footprints).
- **Street life**: `_BLOCK_STREET_LIFE` curated validated car/rack/bollard spots per block, invoked by `_place_block_street_life` right after sidewalks (and right after Kirche for `zentrum_nw`); `_cars_placed` / `_street_life_pre` guards suppress late duplicates.
- **`zentrum_nw` trims for 448 px**: headstones kept every 4th past index 24, moss cap every 2nd stone, gate-post cylinder segs 4, chimneys every 4th, dormers every 5th, rich-facade bays capped at 4/2.

## 11. Cycle 6 Lessons Learned
- `s_out` is `-1` at the front cab; "inward" along the body is `- s_out * d`. Adding `+ s_out * d` pushed the LED bezel *toward the viewer* and hid the LED face. Roof-cove placement (above the brow, `y 3.01..3.41`) guarantees the header is never occluded by the white roof shoulder; the bezel must sit at `- s_out * 0.035`.
- Long single quads on a curved track chord-bulge past the subdivided glass panels; subdividing `add_side_quad` fixed both the dark poke-through blotch and the "leaning" side silhouette (renders shot at 40–60 m distance snap all glass bands to one flat plane).
- `_fp_overhang_asphalt` must orient adjacent edge normals outward using the polygon centroid; a raw-polygon orientation flip otherwise makes compact shells build with inward-facing walls.
- `_room(sc)` uses `VM - verts` (35,000); hero details routinely push vertex counts past 35k, so late detail guards (`_room() > ...`) silently skip — place curated street life early and guard old late calls with flags.
- Camera rays blocked by new 6-storey buildings: validate diagnostic cameras against landmark building footprints (raycast) before rendering; `diag_tram4_kirchplatz` moved to (3109.9, -7814.4) hdg 16.5°, `diag_tram4_nose_front` at (3094.7, -7829.4) hdg 109.7°, `diag_tram4_nose_close` at (3097.8, -7833.1) hdg 149.5°.


## 12. Cycle 7 Architecture & Sub-Block Upgrade (13 Disjoint Sub-Blocks, <= 2.119 MiB Each)

| # | Sub-block | Box | blds | cars | sw_v | trees | MiB / q / px | dropped |
|---|---|---|---|---|---|---|---|---|
| 1 | `ks063_west_nw` | [2400,2570] x [-8250,-7675] | 105/105 | 5 | 5,128 | 80 | 2.025 / jq82 / 480 | 0 |
| 2 | `ks063_west_ne` | [2570,2720] x [-8250,-7675] | 121/121 | 4 | 3,456 | 80 | 2.030 / jq82 / 480 | 0 |
| 3 | `ks063_west_sw` | [2400,2570] x [-7675,-7100] | 99/99 | 5 | 2,344 | 80 | 1.768 / jq82 / 480 | 0 |
| 4 | `ks063_west_se` | [2570,2720] x [-7675,-7100] | 103/103 | 5 | 2,684 | 80 | 1.729 / jq82 / 480 | 0 |
| 5 | `ks063_north_edeka_w` | [2720,3100] x [-8250,-8050] | 77/78 | 6 | 3,816 | 80 | 1.998 / jq82 / 480 | 0 |
| 6 | `ks063_north_edeka_e` | [3100,3350] x [-8250,-8050] | 88/89 | 6 | 3,072 | 80 | 1.728 / jq82 / 480 | 0 |
| 7 | `ks063_zentrum_nw` | [2720,3015] x [-8050,-7750] | 117/117 + Kirche | 3 | 2,056 | 96 | 2.078 / jq70 / 480 | 0 |
| 8 | `ks063_east_north_tram4` | [3015,3175] x [-8050,-7750] | 91/92 + Tram 4 | 4 | 1,564 | 64 | 2.052 / jq78 / 448 | 0 |
| 9 | `ks063_east_mid_n` | [3175,3350] x [-8050,-7750] | 97/97 | 8 | 3,120 | 80 | 2.099 / jq78 / 480 | 0 |
| 10 | `ks063_zentrum_sw` | [2720,2900] x [-7750,-7400] | 109/109 | 5 | 3,780 | 80 | 1.928 / jq82 / 480 | 0 |
| 11 | `ks063_zentrum_s` | [2900,3160] x [-7750,-7400] | 108/108 | 7 | 3,988 | 90 | 2.119 / jq74 / 448 | 0 |
| 12 | `ks063_east_south_tram4` | [3160,3350] x [-7750,-7400] | 111/112 | 5 | 4,156 | 80 | 2.097 / jq78 / 480 | 0 |
| 13 | `ks063_south_sport` | [2720,3350] x [-7400,-7100] | 127/127 | 4 | 4,976 | 80 | 2.087 / jq78 / 480 | 0 |

**Cycle 7 totals**: 1,353 buildings, 499,885 verts, 69 registered parked cars, 13 GLBs (1.729–2.119 MiB), 469 images / 617 materials, 1,048 native trees, 0 dropped road-hit faces across all 13, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact.

**Cycle 7 core upgrades**:
- **Tram 4 LED roof fairing + slim A-pillar (`_add_kvg_tram4_car`)**: per-side white fibreglass fairing cheeks (`w ±0.74 @ y 2.93` -> `±0.99 @ y 3.04`), dark side return strips (`TramDarkRoofDE`), streamlined white roof cap sweeping back into the roof dome (`w ±0.93 @ 3.455` -> `±0.62 @ 2.94`), and sloped front lip below the LED bevel; station-0 A-pillar slimmed to 60 mm flush with wrap glass (`+0.036`).
- **Commons enrichment (`_details_zentrum_s`)**: new `_add_commons_kiosk` (plaster kiosk L3.05×W2.65×H2.62 with clay hip roof, timber fascia, serving hatch + glass + counter, dark door + glass, green/cream awning, side window, brick chimney) at (2942,-7628); 3 cobble garden paths; 3 `_add_fast_bench`; new `_add_compact_hedge` / `_emit_hedge_card` helper (~25 verts/m, 8-card clusters every 0.9 m) for 2 commons privet hedges; 2 `SoilMulchDE` beds via `_emit_lawn_patch`; 1 hex concrete planter; 5 new broadleaf `oak` trees (2952,-7634..2906,-7642 cluster); `zentrum_s` tree cap 80 -> 90.
- **Curbside cars**: +3 in `zentrum_s` (Wahlershäuser Straße: 2966,-7637 hdg60; 2973.5,-7632.5 hdg60; 2934.5,-7634 hdg30) and +2 in `zentrum_sw` (2895.5,-7687.5 hdg15; 2864,-7678.5 hdg0) -> total 69 registered vehicles.
- **Deterministic Tram 4 stop furniture**: all 4 NVV Haltestelle pylons, both platform shelters, departure displays, timetable totems, waste bins and platform-edge bollards are placed unconditionally before catenary, preventing vertex-budget dropouts.
- **Dense-block texture budget**: rich bay cadence 5.25 m max 3/2 for `zentrum_nw`, 4.35 m max 4/2 for `east_mid_n`/`east_north_tram4`/`zentrum_s`; chimney cadence `%4` (lean blocks) and dormer cadence `%5`/`%4`; churchyard railing segment length 2.35 -> 2.95 m, picket spacing 1.95 -> 2.6 m, stone piers every 4th node; headstones trimmed to 20; compaction ladder prefers 448 px jq82/78 ahead of 480 px jq74/70.
- **Residential canopies**: new `_emit_canopy_fast` helper (sloped top, timber soffit, fascia, side cheeks) on focal street-facing houses in `west_sw`, `west_se`, `north_edeka_e`, `zentrum_sw` with `_covers_asphalt`/`_in_church` tip guard.

## 13. Cycle 7 Lessons Learned
- `_room(sc)` uses `VM - verts` (35,000) while hero blocks routinely exceed 35k verts — late `if _room(sc) > 1200` guards silently drop shelters, pylons and displays when earlier geometry grows. Fix: place all deterministic hero furniture unconditionally in fixed order before the catenary loop.
- `compact_and_validate_glb` ladder ordering matters: trying 448 px jq82/78 before 480 px jq74/70 prevents a dense block from landing at jq70/480 when jq78/448 fits.
- The old `ks063` GLBs in `docs/game_assets/landmarks` are read by `render_engine_qa.py` — for intermediate partial tests always restore backups or run the full pipeline before final QA.
- For true curbside placement, scan for points 1.6–2.5 m from GM_ASPHALT with the car body oriented parallel to the curb (see `/tmp/ks063_curb_search.py`), validating the full car footprint against asphalt (pad 0.32) and building colliders (pad 0.30) — this yields genuinely grounded cars rather than lawn ornaments.
- `_add_safe_hedge` costs ~65 verts/m (core ribbon + 8-card clusters every 0.45 m); a lean `_add_compact_hedge` (~25 verts/m, 0.9 m spacing) keeps commons hedges within the zentrum_s vertex budget.


## 14. Cycle 8 Architecture & Sub-Block Upgrade (13 Disjoint Sub-Blocks, <= 2.111 MiB Each)

**Cycle 8 totals**: 1,455 buildings built (1,456 colliders incl. Kirche; 1,461 candidates = 1,353 GT + Kirche + 104 recovered FSB-only outbuildings), 503,552 verts, 453 images, 620 materials, 72 registered parked cars, 1,048 native trees, 13 GLBs (1.765–2.111 MiB), 0 dropped road-hit faces across all 13, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact.

| # | GLB | Sub-block | Built/Cand | Cars | sw verts | Trees | Size / jq / px | Dropped |
|---|---|---|---|---|---|---|---|---|
| 1 | `ks063_west_nw` | [2400,2570] x [-8250,-7675] | 107/107 | 5 | 5,128 | 80 | 2.040 / jq82 / 480 | 0 |
| 2 | `ks063_west_ne` | [2570,2720] x [-8250,-7675] | 127/127 | 4 | 3,456 | 80 | 2.041 / jq82 / 480 | 0 |
| 3 | `ks063_west_sw` | [2400,2570] x [-7675,-7100] | 125/125 | 5 | 2,344 | 80 | 1.772 / jq82 / 480 | 0 |
| 4 | `ks063_west_se` | [2570,2720] x [-7675,-7100] | 131/131 | 5 | 2,684 | 80 | 1.776 / jq82 / 480 | 0 |
| 5 | `ks063_north_edeka_w` | [2720,3100] x [-8250,-8050] | 77/78 | 6 | 3,816 | 80 | 2.006 / jq82 / 480 | 0 |
| 6 | `ks063_north_edeka_e` | [3100,3350] x [-8250,-8050] | 88/89 | 6 | 3,072 | 80 | 1.765 / jq82 / 480 | 0 |
| 7 | `ks063_zentrum_nw` | [2720,3015] x [-8050,-7750] | 121/121 + Kirche | 3 | 2,056 | 96 | 2.037 / jq82 / 480 | 0 |
| 8 | `ks063_east_north_tram4` | [3015,3175] x [-8050,-7750] | 91/92 + Tram 4 | 4 | 1,564 | 64 | 1.991 / jq82 / 480 | 0 |
| 9 | `ks063_east_mid_n` | [3175,3350] x [-8050,-7750] | 97/97 | 8 | 3,120 | 80 | 2.098 / jq78 / 480 | 0 |
| 10 | `ks063_zentrum_sw` | [2720,2900] x [-7750,-7400] | 113/113 | 7 | 3,780 | 80 | 1.916 / jq82 / 480 | 0 |
| 11 | `ks063_zentrum_s` | [2900,3160] x [-7750,-7400] | 112/112 | 10 | 3,988 | 90 | 2.055 / jq82 / 480 | 0 |
| 12 | `ks063_east_south_tram4` | [3160,3350] x [-7750,-7400] | 116/119 | 5 | 4,156 | 80 | 2.053 / jq78 / 448 | 0 |
| 13 | `ks063_south_sport` | [2720,3350] x [-7400,-7100] | 150/150 | 4 | 3,792 | 80 | 2.111 / jq82 / 480 | 0 |

**Cycle 8 core upgrades**:
- **Texture budget diet (restores 480/jq82 on all 3 dense blocks)**: pre-pack StVO sign atlas to a 512x256 binary-alpha NEAREST PNG (~8 KB vs 58 KB RGBA); procedural `ks063_cobble_paving.jpg` 256px (~1–2 KB) for `cobble_cool_de`; `_apply_block_tex_diet` sets `max_dim=256` for `concrete_block_de`/`concrete_conc` in zentrum_s/zentrum_nw/east_north_tram4; unnamed red-brick walls/chimneys in those blocks use solid `ChimneyBrickKSDE` (named `brick_red_de` stays PBR elsewhere); secondary/gable window policy relaxed for medium houses outside the densest blocks.
- **FSB-only outbuilding recovery (`build_all`)**: scan `gt["fsb"]["buildings"]` for 6–40 m², eave_h >= 1.8 m, strictly inside bbox (+1 m inset), not within 0.6 m of any GT polygon edge, > 1.5 m from GT centroid/edges, clear of existing trees and previously accepted boxes. 104 candidates recovered, appended with `_fsb_only=True`, sorted first, built as compact low sheds/garages (height clamp 2.5–3.2 m) with exact raw polygon and `_skip_fsb_checks`; explicit 0.36 m asphalt clearance loop rejects asphalt-grazing candidates before build (prevents dropped faces; 3 rejected in east_south_tram4). Result: 1,455 built (1,456 colliders incl. Kirche).
- **Commons historic kiosk upgrade (`_add_commons_kiosk`)**: stone plinth, timber base skirt, wrap-around timber side benches on steel legs, overhanging soffit/fascia/shadow strip, dark clay hip roof with raised terracotta ridge caps + iron finial, white-frame mullioned/transomed `THA7WindowAtlasDE` windows on west/east/rear, `"KIRCHDITMOLD PLATZ"` signboard above the green/cream awning, front timber bench; moved to (2941.0,-7627.2) to clear recovered shed 646.
- **Curbside parking**: +3 cars in `zentrum_s` (2961.8,-7576 hdg90; 2961.8,-7570 hdg90; 2957.4,-7598.8 hdg0) -> 72 vehicles registered (5/4/5/5/6/6/3/4/8/7/10/5/4 per block).
- **Facade relief**: school/sports_hall (Turnhalle) faces >= 3.5 m get dark eave fascia band + granite plinth cap; residential entrance canopies extended to `east_south_tram4`/`south_sport`.

## 15. Cycle 8 Lessons Learned
- `shrink_rect_clear_of_asphalt` has a hard 12 m² floor and `_fp_has_asphalt(pad=0.42)` rejects tight outbuildings: synth FSB outbuildings must bypass the OBB/shrink path (use raw polygon + dedicated 0.36 m asphalt clearance loop). Omitting the check caused 11 dropped road-hit faces in east_south_tram4 (fixed to 0).
- A helper branch must assign `fp` on every path: the first `_skip_fsb_checks` patch left `fp=None` for synth buildings and raised TypeError in `_poly_signed_area`.
- Baking separate PBR roof-tone variants per material bloated textures ~250 KB; node-Mix with `baseColorFactor` sharing base images is the correct way to vary roof tones under 2.12 MiB.
- Pre-packing the StVO sign atlas at the build stage and generating a tiny procedural cobble JPEG gives large texture savings (~80–120 KB) with no visual loss.
- Background tool tasks flood notifications when waiting in polling loops; use a single wait task and avoid duplicate looping `sleep` tasks.
# KS-063 — Kirchditmold / Tram 4 & Zentrum (Architecture Notes)

## 1. Sector Identity & Ground Truth
- **Sector**: `KS-063` — Kirchditmold / Tram 4 & Zentrum (Tier 2, Kirchditmold, Kassel)
- **bbox_world**: `[2400, 3350, -8250, -7100]` (`xmin=2400, xmax=3350, zmin=-8250, zmax=-7100`; `-z` is North)
- **anchor_xz**: `[2950, -7750]` (`terrain_y` ≈ 202.6 m; relief 179.9–230.6 m)
- **supersedes**: `['kassel_kirchditmold_tram4']`
- **Ground truth**: 180 LoD2 footprints (median height 6.95 m, max 43.2 m) + 1,556 OSM footprints (1,395 matched buildings, 15 named, 23 shops, 27 POIs), 437 road segments, 190 junctions, 38 tram rail pieces (13 kind=0 street tram), 4 FSB transit stops.

## 2. Key Architectural & Urban Features
1. **Kirche Kirchditmold (Hero Landmark)** — `(2985.1, -7826.1)`, LoD2 height 43.2 m, footprint 748 m², LoD2 polygon 12 pts.
   - Classicist Saalkirche by Simon Louis du Ry (1792): white plastered nave 37.4×17.5 m with steep dark slate gable roof, sandstone plinth/pilasters/quoins/eaves cornice, 5 bays of tall round-arched windows with tracery mullions + east gable arched windows.
   - Square west tower (7.1×8.9 m) with sandstone quoins/string courses, arched windows, clocks on W/N/S faces, louvered belfry openings, chamfered slate-clad belfry stage (1910 rebuild), 4 sandstone corner finials, octagonal slate spire to ~42 m + gold cross to 43.2 m; west portal with steps, south porch, east sacristy.
   - Churchyard: low sandstone perimeter wall with coping/piers, cobbled ground-conforming paths, 15 headstones, memorial obelisk, benches, planters, bollards, hedges, linden/oak tree ring.
2. **Kirchditmold Center & Village Core**: Gemeindehaus `(3003.7,-7790.4)`, Altes Schulhaus `(3097.4,-7847.7)`, Altes Pfarrhaus `(3211.0,-7692.6)`, Turnhalle Grundschule `(3000.7,-7607.9)`, VfL Kassel `(3115.3,-7539.5)`, Umspannwerk West `(3302.9,-7132.5)`, Edeka `(2978.2,-8224.1)` + EDEKA Getraenkemarkt `(3010.5,-8228.1)`, Niva Home Concept `(3170.8,-7893.7)`. 20 real OSM/GT shopfronts mapped with sign textures + awnings.
3. **Tram 4 Corridor**: dual Kirche Kirchditmold platforms `(3135,-7815)..(3107,-7826)` & `(3098,-7823)..(3067,-7832)` + Riedwiesen platforms `(2596,-7964)..(2628,-7956)` + Teichstrasse platform; granite curb skirts, ConcreteLightDE coping, 0.58 m yellow tactile band + white safety line, double embedded `RM_TramRailSteel` rails at 1.435 m gauge, two parallel catenary mast/wire rows, KVG glass shelters with timetable panel + platform benches, NVV stop pylons at Kirchplatz, Harleshaeuser, Riedelstrasse & Teichstrasse stops.
4. **Sidewalks/Curbs**: 37 pre-scanned clear, low-curvature road-edge runs (~1.38 km) emitted with `BordsteinGranitDE` curb + 20 cm `granite_de` top + `concrete_block_de` sidewalk + outer skirt, strictly off GM_ASPHALT.
5. **Street Furniture & Vegetation**: 640 native `tree_*_lod1.glb` entries (linden/oak/birch) spaced ≥ 7 m; slope-safe custom streetlamps (buried plinth), park benches, hex concrete planters with shrubs, hedges, bollards, StVO signs (custom grounded builder), post boxes, recycling bank, crosswalks (subdivided at live road_y + 0.021), ~6 parked cars in verified flat pockets.

## 3. Cycle 2 Sub-Block Plan (8 Disjoint Sub-Blocks, <= 2.20 MiB Each)
All 8 boxes partition the full sector bbox with zero overlap (masks disjoint):
1. `ks063_west_north` — `[2400, 2720] x [-8250, -7675]` (NW residential, Riedwiesen stop platforms/shelter, stream verge) — 100 blds
2. `ks063_west_south` — `[2400, 2720] x [-7675, -7100]` (SW residential & lanes) — 104 blds
3. `ks063_north_edeka` — `[2720, 3350] x [-8250, -8050]` (EDEKA + Getraenkemarkt, Riedelstrasse stop, forecourt) — 104 blds
4. `ks063_zentrum_nw` — `[2720, 3050] x [-8050, -7750]` (Hero Kirche Kirchditmold + churchyard + Gemeindehaus) — 100 blds
5. `ks063_east_north_tram4` — `[3050, 3350] x [-8050, -7750]` (Tram 4 Kirche/Harleshaeuser stops, Kirchplatz, Altes Schulhaus) — 94 blds
6. `ks063_zentrum_sw` — `[2720, 3050] x [-7750, -7400]` (Historic village core / Wahlersaeuser Str.) — 108 blds
7. `ks063_east_south_tram4` — `[3050, 3350] x [-7750, -7400]` (Teichstrasse stop, Altes Pfarrhaus, VfL Kassel) — 96 blds
8. `ks063_south_sport` — `[2720, 3350] x [-7400, -7100]` (Turnhalle, TSG, Herkulesstube, sports grounds) — 102 blds

**Totals (Cycle 2 audit)**: 808 buildings, 330,403 verts, 8 GLBs (1.962–2.200 MiB), 640 native trees, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, 0 Cyrillic, 0 dup IDs, sacred THA 6/6 intact.

## 4. Cycle 2 Lessons Learned
- MapKit `props.add_stvo_sign` has a local/world Z offset bug that levitates mounting clamp meshes (+6.5 m) — replaced with custom grounded StVO builder.
- Sidewalk ribbons (`streets.add_sidewalk` / custom scanner) must only be emitted on road edges with bounded grade (< ~3.5%) and verified y-step < 0.03 m / 3 m station and curvature clamp, otherwise steep slopes (Zentgrafenstr. 7–10%) trigger curb_wavy or floating curbs. Pre-scanning 37 flat clear runs and emitting manual granite-curb + paver strips yielded 0 curb_wavy and 0 road hits.
- Compact custom facade windows (frame backing quad + glass quad + optional mullion/sill) cost ~18 verts per window vs ~170/mapkit's deep recess; allows ~100 buildings per 41k-vert/2.2 MiB GLB.


---

## 5. Cycle 3 Architecture & Sub-Block Upgrade (10 Disjoint Sub-Blocks, <= 2.20 MiB Each)
All 10 boxes partition the full sector bbox `[2400,3350] x [-8250,-7100]` with zero overlap:
1. `ks063_west_nw` — `[2400,2570] x [-8250,-7675]` — 103/105 blds, 80 trees, 1.849 MiB
2. `ks063_west_ne` — `[2570,2720] x [-8250,-7675]` — 119/121 blds, 80 trees, 2.183 MiB
3. `ks063_west_sw` — `[2400,2570] x [-7675,-7100]` — 99/99 blds, 80 trees, 1.931 MiB
4. `ks063_west_se` — `[2570,2720] x [-7675,-7100]` — 102/103 blds, 80 trees, 1.754 MiB
5. `ks063_north_edeka` — `[2720,3350] x [-8250,-8050]` — 111/167 blds, 80 trees, 2.192 MiB, sw=2,444 verts
6. `ks063_zentrum_nw` — `[2720,3035] x [-8050,-7750]` — 108/135 blds + Kirche Kirchditmold hero/churchyard, 80 trees, 2.093 MiB, sw=2,288 verts
7. `ks063_east_north_tram4` — `[3035,3350] x [-8050,-7750]` — 101/171 blds + Tram 4 Kirche/Harleshaeuser stops, 80 trees, 2.070 MiB, sw=5,776 verts
8. `ks063_zentrum_sw` — `[2720,3035] x [-7750,-7400]` — 115/166 blds, 80 trees, 2.151 MiB, sw=4,688 verts
9. `ks063_east_south_tram4` — `[3035,3350] x [-7750,-7400]` — 104/163 blds + Teichstrasse stop, 80 trees, 2.185 MiB, sw=476 verts
10. `ks063_south_sport` — `[2720,3350] x [-7400,-7100]` — 112/127 blds, 80 trees, 2.192 MiB, sw=1,096 verts

**Cycle 3 totals**: 974 buildings, 448,340 verts, 10 GLBs (1.754–2.192 MiB), 798 native linden trees, 52 sidewalk runs / 2,690 m, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, 0 tree-close violations outside Baunatal, sacred THA 6/6 intact, 0 Cyrillic, 0 duplicate IDs.

**Cycle 3 additions**:
- Custom materials: `RM_TramRailBedDE` (dark cobble rail bed strip, 1.95 m wide at +0.016 m), `ShutterGreenDE`, `ShutterBrownDE`, `RailIronDE`, `BalconySlabDE`, `BalconyRailPanelDE`.
- Crisp TrueType shop signs via `_apply_crisp_signs` (DejaVuSans/LiberationSans-Bold, 256x64 baseline SOF0 JPEG, `ShopSign_ks063_<hash>`), 32 pseudo-shop names + 20 real OSM shops; Tram 4 ad vitrine + LED departure textures (`KS063_AdVitrineDE`, `KS063_LedDisplayDE`) on platform shelters and pole-mounted displays.
- Kirche Kirchditmold churchyard: wrought-iron picket railings (~1.15 m) atop low sandstone walls with pier caps, 3 lawn patches, ~28 plinth-mounted headstones, 16 curated linden/oak trees at >= 6.8 m pairwise spacing; new close-up diagnostics `diag_kirche_kirchditmold.jpg` and `diag_kirche_churchyard.jpg`.
- Residential facades: balconies on 3+ story apartments, roof dormers, shutters, 4-side detailed windows, shopfront awnings.
- Slope-adaptive sidewalk scanner (step 2.0 m, exact asphalt edge + 0.35 m gap confirmation, adaptive widths full/narrow/0.46 m curb-only, 2-pass smoothing, slope <= 0.135, midpoint asphalt checks) -> 52 runs / 2,690 m.

## 6. Cycle 3 Lessons Learned
- Vertex budget is now the binding constraint in dense eastern/mid blocks: `bld_cap = VM - 7500` (40,500 verts) stops building addition early, leaving 379 smaller footprints unbuilt. Cycle 4 must cut per-building vertex cost for small/shed structures and rebalance budget, or trim low-value detail verts.
- The sidewalk scanner still only inspects 5 named roads, so all 4 west blocks got 0 sidewalk verts; next cycle extend to all `osm.streets` + footways inside bbox.
- At 10 GLBs near 2.2 MiB, image/material count (40–47 images) drives compaction to 320–384 px on core blocks; consolidating sign textures is needed to keep sharp facade detail and headroom.
- Dedicated close-up cameras are easy to render separately with `render_engine_qa.py --cameras cams_kirche_extra.json --split 2` in ~33 s.


---

## 6. Cycle 4 Architecture & Sub-Block Upgrade (13 Disjoint Sub-Blocks, <= 2.20 MiB Each)
All 13 boxes partition `[2400,3350] x [-8250,-7100]` with zero overlap:
1. `ks063_west_nw` `[2400,2570] x [-8250,-7675]` — 103/105 blds, sw=5,925 verts, 80 trees, 1.907 MiB (480px)
2. `ks063_west_ne` `[2570,2720] x [-8250,-7675]` — 119/121 blds, sw=4,760 verts, 80 trees, 2.058 MiB (480px)
3. `ks063_west_sw` `[2400,2570] x [-7675,-7100]` — 99/99 blds, sw=2,930 verts, 80 trees, 1.693 MiB (480px)
4. `ks063_west_se` `[2570,2720] x [-7675,-7100]` — 102/103 blds, sw=3,300 verts, 80 trees, 1.578 MiB (480px)
5. `ks063_north_edeka_w` `[2720,3100] x [-8250,-8050]` — 76/78 blds (Edeka/Getraenkemarkt/Scanhaus/Tankstellen), sw=4,685 verts, 80 trees, 2.075 MiB (480px)
6. `ks063_north_edeka_e` `[3100,3350] x [-8250,-8050]` — 88/89 blds, sw=3,845 verts, 80 trees, 1.867 MiB (480px)
7. `ks063_zentrum_nw` `[2720,3015] x [-8050,-7750]` — 116/117 blds + Kirche Kirchditmold hero/gates/headstones/23-tree ring, sw=2,035 verts, 96 trees, 2.030 MiB (448px)
8. `ks063_east_north_tram4` `[3015,3175] x [-8050,-7750]` — 89/92 blds (Altes Schulhaus, Niva Home Concept) + Tram 4 Kirchplatz stops + static KVG Tram 4 car, sw=1,740 verts, 64 trees, 2.053 MiB (480px)
9. `ks063_east_mid_n` `[3175,3350] x [-8050,-7750]` — 94/97 blds (Harleshaeuser commercial spine), sw=3,340 verts, 80 trees, 2.045 MiB (480px)
10. `ks063_zentrum_sw` `[2720,2900] x [-7750,-7400]` — 108/109 blds, sw=4,455 verts, 80 trees, 1.985 MiB (480px)
11. `ks063_zentrum_s` `[2900,3160] x [-7750,-7400]` — 106/108 blds (Turnhalle Grundschule, VfL Kassel), sw=4,820 verts, 80 trees, 2.163 MiB (480px)
12. `ks063_east_south_tram4` `[3160,3350] x [-7750,-7400]` — 105/112 blds (Altes Pfarrhaus, Teichstrasse stop), sw=5,085 verts, 80 trees, 2.038 MiB (448px)
13. `ks063_south_sport` `[2720,3350] x [-7400,-7100]` — 125/127 blds (TSG, Herkulesstube, Umspannwerk West), sw=8,005 verts, 80 trees, 2.093 MiB (384px)

**Cycle 4 totals**: 1,330 buildings (98.0% of 1,357 candidates), 485,682 verts, 13 GLBs (1.578–2.163 MiB), 1,038 native trees, 13/13 blocks with curbed sidewalks (388 pre-scanned runs, ~26.8 km candidate network), 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, 0 tree-close outside Baunatal, 0 Cyrillic, 0 dup IDs.

**Cycle 4 core additions**:
- `_CompactBuilding` / `_build_compact_shell`: lightweight gable/hip/flat shell (~40-50 verts) with outward walls, 1.8 m buried skirt, eave overhang/fascia, exact OBB collision box; used for non-named houses under 240 m² (mapkit BuildingHandle retained for large/named heroes).
- Shared shop signage atlas (`_ensure_shop_atlas`, `_shop_sign_uv_rect`, `ShopSign_KS063_AtlasDE`): 4×N 256×64 baseline JPEG grid loaded once per block; eliminates per-sign images/materials.
- Shared-vertex sidewalk emitter (`_add_shared_quad`, `_emit_sidewalk_strip`): contiguous per-run vertex sharing across curb riser/top/sidewalk/skirt (~2.5 verts/m vs 8 verts/m); slope scanner extended to all residential/living/tertiary/secondary/named-service OSM streets.
- Kirche Kirchditmold churchyard: perimeter walls with wrought-iron railings realigned at 3 gateways, carved sandstone gate posts + open iron double gates, connected cobble path network, 7 varied headstone families (~32 monuments including 4 granite family graves), 23 curated linden/oak ring trees (>=6.75 m pairwise), `GraniteDarkDE` material.
- Static articulated KVG Kassel Tram 4 car (`_add_kvg_tram4_car`) along Track A at Kirche stop (`s0=80 m`, `Ltot=24 m`, `shift=0.38 m`): 3 modules, bellows, green skirt/doors, red accent stripe, dark glass band, white pillars, sloped windscreens, head/tail lamps, roof HVAC pods, chrome pantograph to catenary height, 6 grounded bogie/wheel assemblies.
- Platform upgrades: shelters repositioned strictly inside exact platform polygons at yaw 157.6°, `ShelterGlassCrispDE` + `ShelterGlassSheenDE` sheen strips, enclosed side glass, green KVG posts/roof trim, transom/mullions; bolder twin-post LED departure totem (1.34×0.72 m, 256×128 atlas) inside both platforms; doubled catenary contact wire cross-section.
- Extra close-up cameras (`renders/cycle_04/cams_kirche_extra.json`): Kirche churchyard, tram4_kirchplatz, tram4_stop_side, churchyard_gate.

## 7. Cycle 4 Lessons Learned
- Pure mapkit `add_building` shells cost 116–174 verts each (mostly 20-vert plinth/box trim + gutter repeats), so 1,150+ buildings across 10 GLBs cannot fit 2.2 MiB at high tex resolution without a compact shell for ordinary houses; mapkit handles are still best reserved for large/named landmarks.
- Floor/roof geometry must cover all vertical bands: compact flat shells need wall faces up to `eave + roof_h` plus cap slab; pitched shells need side walls to `y_roof` so no gap appears under roof edge.
- Shared atlas + shared-vertex sidewalk emitters cut both texture count and block vertex cost by ~30–40%, letting 13 GLBs hold 448–480 px textures and 100% sidewalk presence across west blocks.
- `VK = 35000` verts (with `bld_cap = VM - 3800`) is the practical sweet spot for 2.20 MiB GLBs with ~0.6–0.8 MiB of textures; dense hero blocks (`zentrum_nw`) need `_room` guards on decorative hedges/benches to protect Kirche + churchyard budget.
- Dedicated `_room` guards remain essential: `_add_kirche_kirchditmold` plus gates/headstones/railings costs ~11.8k verts, so details thresholds for `zentrum_nw` must account for buildings (~24k) + Kirche (~12k) + sidewalks (~2k).
- `render_engine_qa.py --cameras cams_kirche_extra.json --split 2` is fast (~41 s) and decisive for tram/churchyard QA.


---

## 8. Cycle 5 Architecture & Sub-Block Upgrade (13 Disjoint Sub-Blocks, <= 2.108 MiB Each)
All 13 boxes partition `[2400,3350] x [-8250,-7100]` with zero overlap:
1. `ks063_west_nw` `[2400,2570] x [-8250,-7675]` — 103/105 blds, sw=5,128 v, 80 trees, 1.921 MiB (512px)
2. `ks063_west_ne` `[2570,2720] x [-8250,-7675]` — 119/121 blds, sw=3,456 v, 80 trees, 2.030 MiB (512px)
3. `ks063_west_sw` `[2400,2570] x [-7675,-7100]` — 99/99 blds, sw=2,344 v, 80 trees, 1.642 MiB (512px)
4. `ks063_west_se` `[2570,2720] x [-7675,-7100]` — 102/103 blds, sw=2,684 v, 80 trees, 1.592 MiB (512px)
5. `ks063_north_edeka_w` `[2720,3100] x [-8250,-8050]` — 77/78 blds, sw=3,816 v, 80 trees, 1.888 MiB (512px)
6. `ks063_north_edeka_e` `[3100,3350] x [-8250,-8050]` — 88/89 blds, sw=3,072 v, 80 trees, 1.674 MiB (512px)
7. `ks063_zentrum_nw` `[2720,3015] x [-8050,-7750]` — 116/117 blds + Kirche/churchyard, sw=2,056 v, 96 trees, 1.971 MiB (384px)
8. `ks063_east_north_tram4` `[3015,3175] x [-8050,-7750]` — 89/92 blds + Kirchplatz stops + sculpted KVG Tram 4 car, sw=1,564 v, 64 trees, 1.976 MiB (480px)
9. `ks063_east_mid_n` `[3175,3350] x [-8050,-7750]` — 94/97 blds, sw=3,120 v, 80 trees, 2.097 MiB (512px)
10. `ks063_zentrum_sw` `[2720,2900] x [-7750,-7400]` — 108/109 blds, sw=3,780 v, 80 trees, 1.801 MiB (512px)
11. `ks063_zentrum_s` `[2900,3160] x [-7750,-7400]` — 105/108 blds, sw=3,988 v, 80 trees, 2.092 MiB (512px)
12. `ks063_east_south_tram4` `[3160,3350] x [-7750,-7400]` — 105/112 blds, sw=4,156 v, 80 trees, 2.108 MiB (480px)
13. `ks063_south_sport` `[2720,3350] x [-7400,-7100]` — 125/127 blds, sw=3,972 v, 80 trees, 2.057 MiB (512px, restored from 384px)

**Cycle 5 totals**: 1,330 buildings, 469,050 verts, 13 GLBs (1.592–2.108 MiB), 466 images / 436 materials, 1,038 native trees, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, 0 tree-close outside Baunatal, 0 Cyrillic, 0 dup IDs.

**Cycle 5 core upgrades**:
- **Sculpted KVG Tram 4 car (`_add_kvg_tram4_car`)**: 5-station curved wrap-around fibreglass cab nose, panoramic curved wrap windscreen, red belt stripe, white roof brow, large bold `"4 MATTENBERG"` 256×128 LED header, individual framed side windows with rubber gaskets & white sash borders, split-leaf doors with yellow threshold steps & red edge cues, 4-insulator diamond pantograph with twin crossed-quad bars, detailed 6-bogie trucks (side frames, axleboxes, steel wheelsets, brake calipers, coil springs, underfloor pods), roof HVAC pods with louver strips & chrome rails (`TramRoofPodDE`, `TramInsulatorDE`).
- **Platform upgrades**: `_add_platform_shelter` switched to translucent double-sided `BusShelterGlassDE` (alpha 0.28) with interior kick-wall, bench & slim sheen bars; added `_add_timetable_totem`, `_add_platform_waste_bin`, and platform-edge safety bollards at Kirchplatz Platform A/B, Riedwiesen, and Teichstrasse.
- **Churchyard upgrades**: `_ensure_churchyard_mats` builds `ShopSign_KS063_HeadstoneAtlasDE` (4×2 weathered engraved/cross/moss/rain-streaked headstone faces) and `ShopSign_KS063_MownLawnDE` (lush tileable mown stripe lawn); `_emit_lawn_patch` clips to `_CHURCHYARD_POLY` with continuous UVs; added darker `SoilMulchDE` beds and `GravelWarmDE` path borders; `MossStoneDE` base trim on headstones.
- **Compact house & road-edge fixes**: restored gable-end windows, attic windows, gable soffit shadow trim, and varied chimneys (every 3rd) + dormers (every 3rd) on compact houses; preserved true multi-vertex LoD2 footprints for large L-shaped buildings (`n>4, area>=240 m²`, fixed Umspannwerk West); `_add_safe_hedge` segment-sampled asphalt/building guard (eliminated all ~2,000 hedge leaf-card road hits); `_in_bld_exact` exact rotated footprint check + 0.30m curb-only fallback + tighter `d_edge+0.05` in sidewalk scanner; continuous along-strip sidewalk UVs (`sa_len`). Result: 12/13 blocks drop 0 road-hit faces, only 4 remain in `zentrum_nw`.
- **Fixed close-up diagnostic cameras (`renders/cycle_05/cams_kirche_extra_v2.json`)**: corrected compass heading formula (`atan2(tx-cx, -(tz-cz))`) so Tram 4, shelters, and churchyard are directly framed; added `diag_tram4_shelter_close.jpg` and `diag_residential_gable.jpg`.

## 9. Cycle 5 Lessons Learned
- `_build_compact_shell` does not receive the variable `area` from `_build_fast_building` — use local `fp_area = abs(_poly_signed_area(pts))` inside `_build_compact_shell` (an `area` reference inside a `try/except` silently aborted ~72% of compact houses!).
- Multi-vertex footprints (`len(fp) != 4`) must use `/ len(fp)` for centroid, never `* 0.25` (which caused floating chimneys on 5–10 vertex shells in run 4).
- Go-based/OSM hedge leaf cards extend ~0.45 m beyond the centerline; checking centerline + both lateral edges + end caps along the segment eliminates 100% of `road_hits` while keeping full hedges.
- `compact_and_validate_glb` checks `total_out <= int(max_mb * 1048576)` strictly; `zentrum_nw` at 448 px was 2.21 MiB (+0.01 MiB over 2.20), dropping it to 384 px — need ~1.5k fewer verts or 1–2 fewer materials to hold 448 px.

## 10. Cycle 6 Architecture & Sub-Block Upgrade (13 Disjoint Sub-Blocks, <= 2.104 MiB Each)
1. `ks063_west_nw` `[2400,2570] x [-8250,-7675]` — 105/105 blds, 5 cars, sw=5,128 v, 80 trees, 2.071 MiB (480 px), 0 dropped
2. `ks063_west_ne` `[2570,2720] x [-8250,-7675]` — 121/121 blds, 4 cars, sw=3,456 v, 80 trees, 2.075 MiB (480 px), 0 dropped
3. `ks063_west_sw` `[2400,2570] x [-7675,-7100]` — 99/99 blds, 5 cars, sw=2,344 v, 80 trees, 1.798 MiB (480 px), 0 dropped
4. `ks063_west_se` `[2570,2720] x [-7675,-7100]` — 103/103 blds, 5 cars, sw=2,684 v, 80 trees, 1.741 MiB (480 px), 0 dropped
5. `ks063_north_edeka_w` `[2720,3100] x [-8250,-8050]` — 77/78 blds, 6 cars, sw=3,816 v, 80 trees, 2.062 MiB (480 px), 0 dropped
6. `ks063_north_edeka_e` `[3100,3350] x [-8250,-8050]` — 88/89 blds, 6 cars, sw=3,072 v, 80 trees, 1.783 MiB (480 px), 0 dropped
7. `ks063_zentrum_nw` `[2720,3015] x [-8050,-7750]` — 117/117 blds + Kirche/churchyard, 3 cars, sw=2,056 v, 96 trees, **2.083 MiB (448 px, jq=70)**, 0 dropped
8. `ks063_east_north_tram4` `[3015,3175] x [-8050,-7750]` — 91/92 blds + Kirchplatz stops + sculpted KVG Tram 4, 4 cars, sw=1,564 v, 64 trees, 2.104 MiB (480 px), 0 dropped
9. `ks063_east_mid_n` `[3175,3350] x [-8050,-7750]` — 97/97 blds, 8 cars, sw=3,120 v, 80 trees, 2.072 MiB (480 px, jq=70), 0 dropped
10. `ks063_zentrum_sw` `[2720,2900] x [-7750,-7400]` — 109/109 blds, 5 cars, sw=3,780 v, 80 trees, 1.950 MiB (480 px), 0 dropped
11. `ks063_zentrum_s` `[2900,3160] x [-7750,-7400]` — 108/108 blds, 5 cars, sw=3,988 v, 80 trees, 2.050 MiB (480 px), 0 dropped
12. `ks063_east_south_tram4` `[3160,3350] x [-7750,-7400]` — 111/112 blds, 5 cars, sw=4,156 v, 80 trees, 2.097 MiB (480 px), 0 dropped
13. `ks063_south_sport` `[2720,3350] x [-7400,-7100]` — 127/127 blds, 4 cars, sw=4,976 v, 80 trees, 2.087 MiB (480 px), 0 dropped

**Cycle 6 totals**: 1,353 buildings, 498,246 verts, 65 registered parked cars, 13 GLBs (1.741–2.104 MiB), 461 images / 601 materials, 1,038 native trees, 0 dropped road-hit faces across all 13, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact.

**Cycle 6 core upgrades**:
- **Tram 4 nose & LED header (`_add_kvg_tram4_car`)**: 6 smooth shell stations tucked behind a wider forward-bulging 5-segment fascia arc (`w_arc` ±0.86, z 0.52→0.815); 3-band sky-reflective panoramic windshield (`TramGlassDE` → `TramGlassMidDE` → `TramGlassTopDE`) + diagonal sheen streak + dark rubber gasket strips; twin wipers; headlights pushed proud (bezel/chrome/white lens/amber DRL); 3 grille slats + chrome KVG bar; red/green lower bumper & dark rub-rail; roof-cove 4:1 (384×96) LED header `"4 MATTENBERG" / "KIRCHDITMOLD 3MIN"` with dark bezel 35 mm behind LED face (inward = `- s_out * d`).
- **Tram side glazing fix**: `add_side_quad` / `add_roof_strip` subdivide long quads (~1.1 m / 1.6 m) along the curved track polyline; removed module-wide `plinth_dark_de` gasket band; allowed slim panes (`b - a >= 0.24`) beside doors; flattened 3-band gradient glass to one `halfw + 0.040` plane with sash rails at `+0.048` and door glass `+0.044` — eliminated both the dark z-fight blotch and floating highlight slivers.
- **Catenary**: contact wire 0.048/0.044 m crossed ribbons, messenger 0.038/0.036 m, thicker arms (0.075) & stay rods (0.048), 2 ceramic insulators (`CatenaryInsulatorDE`) per cantilever arm at 20%/88% span.
- **Footprint clearing**: raw LoD2 polygons normalized to physical CCW; `_fp_overhang_asphalt` checks true outward-bisector normals (both adjacent edge normals oriented outward by centroid); centroid `_shrink_to_clear` rescue for multi-vertex / compact / mapkit-pitched footprints; `_place_parked_cars` validates with `_in_bld_exact` (exact rotated footprints).
- **Street life**: `_BLOCK_STREET_LIFE` curated validated car/rack/bollard spots per block, invoked by `_place_block_street_life` right after sidewalks (and right after Kirche for `zentrum_nw`); `_cars_placed` / `_street_life_pre` guards suppress late duplicates.
- **`zentrum_nw` trims for 448 px**: headstones kept every 4th past index 24, moss cap every 2nd stone, gate-post cylinder segs 4, chimneys every 4th, dormers every 5th, rich-facade bays capped at 4/2.

## 11. Cycle 6 Lessons Learned
- `s_out` is `-1` at the front cab; "inward" along the body is `- s_out * d`. Adding `+ s_out * d` pushed the LED bezel *toward the viewer* and hid the LED face. Roof-cove placement (above the brow, `y 3.01..3.41`) guarantees the header is never occluded by the white roof shoulder; the bezel must sit at `- s_out * 0.035`.
- Long single quads on a curved track chord-bulge past the subdivided glass panels; subdividing `add_side_quad` fixed both the dark poke-through blotch and the "leaning" side silhouette (renders shot at 40–60 m distance snap all glass bands to one flat plane).
- `_fp_overhang_asphalt` must orient adjacent edge normals outward using the polygon centroid; a raw-polygon orientation flip otherwise makes compact shells build with inward-facing walls.
- `_room(sc)` uses `VM - verts` (35,000); hero details routinely push vertex counts past 35k, so late detail guards (`_room() > ...`) silently skip — place curated street life early and guard old late calls with flags.
- Camera rays blocked by new 6-storey buildings: validate diagnostic cameras against landmark building footprints (raycast) before rendering; `diag_tram4_kirchplatz` moved to (3109.9, -7814.4) hdg 16.5°, `diag_tram4_nose_front` at (3094.7, -7829.4) hdg 109.7°, `diag_tram4_nose_close` at (3097.8, -7833.1) hdg 149.5°.


## 12. Cycle 7 Architecture & Sub-Block Upgrade (13 Disjoint Sub-Blocks, <= 2.119 MiB Each)

| # | Sub-block | Box | blds | cars | sw_v | trees | MiB / q / px | dropped |
|---|---|---|---|---|---|---|---|---|
| 1 | `ks063_west_nw` | [2400,2570] x [-8250,-7675] | 105/105 | 5 | 5,128 | 80 | 2.025 / jq82 / 480 | 0 |
| 2 | `ks063_west_ne` | [2570,2720] x [-8250,-7675] | 121/121 | 4 | 3,456 | 80 | 2.030 / jq82 / 480 | 0 |
| 3 | `ks063_west_sw` | [2400,2570] x [-7675,-7100] | 99/99 | 5 | 2,344 | 80 | 1.768 / jq82 / 480 | 0 |
| 4 | `ks063_west_se` | [2570,2720] x [-7675,-7100] | 103/103 | 5 | 2,684 | 80 | 1.729 / jq82 / 480 | 0 |
| 5 | `ks063_north_edeka_w` | [2720,3100] x [-8250,-8050] | 77/78 | 6 | 3,816 | 80 | 1.998 / jq82 / 480 | 0 |
| 6 | `ks063_north_edeka_e` | [3100,3350] x [-8250,-8050] | 88/89 | 6 | 3,072 | 80 | 1.728 / jq82 / 480 | 0 |
| 7 | `ks063_zentrum_nw` | [2720,3015] x [-8050,-7750] | 117/117 + Kirche | 3 | 2,056 | 96 | 2.078 / jq70 / 480 | 0 |
| 8 | `ks063_east_north_tram4` | [3015,3175] x [-8050,-7750] | 91/92 + Tram 4 | 4 | 1,564 | 64 | 2.052 / jq78 / 448 | 0 |
| 9 | `ks063_east_mid_n` | [3175,3350] x [-8050,-7750] | 97/97 | 8 | 3,120 | 80 | 2.099 / jq78 / 480 | 0 |
| 10 | `ks063_zentrum_sw` | [2720,2900] x [-7750,-7400] | 109/109 | 5 | 3,780 | 80 | 1.928 / jq82 / 480 | 0 |
| 11 | `ks063_zentrum_s` | [2900,3160] x [-7750,-7400] | 108/108 | 7 | 3,988 | 90 | 2.119 / jq74 / 448 | 0 |
| 12 | `ks063_east_south_tram4` | [3160,3350] x [-7750,-7400] | 111/112 | 5 | 4,156 | 80 | 2.097 / jq78 / 480 | 0 |
| 13 | `ks063_south_sport` | [2720,3350] x [-7400,-7100] | 127/127 | 4 | 4,976 | 80 | 2.087 / jq78 / 480 | 0 |

**Cycle 7 totals**: 1,353 buildings, 499,885 verts, 69 registered parked cars, 13 GLBs (1.729–2.119 MiB), 469 images / 617 materials, 1,048 native trees, 0 dropped road-hit faces across all 13, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact.

**Cycle 7 core upgrades**:
- **Tram 4 LED roof fairing + slim A-pillar (`_add_kvg_tram4_car`)**: per-side white fibreglass fairing cheeks (`w ±0.74 @ y 2.93` -> `±0.99 @ y 3.04`), dark side return strips (`TramDarkRoofDE`), streamlined white roof cap sweeping back into the roof dome (`w ±0.93 @ 3.455` -> `±0.62 @ 2.94`), and sloped front lip below the LED bevel; station-0 A-pillar slimmed to 60 mm flush with wrap glass (`+0.036`).
- **Commons enrichment (`_details_zentrum_s`)**: new `_add_commons_kiosk` (plaster kiosk L3.05×W2.65×H2.62 with clay hip roof, timber fascia, serving hatch + glass + counter, dark door + glass, green/cream awning, side window, brick chimney) at (2942,-7628); 3 cobble garden paths; 3 `_add_fast_bench`; new `_add_compact_hedge` / `_emit_hedge_card` helper (~25 verts/m, 8-card clusters every 0.9 m) for 2 commons privet hedges; 2 `SoilMulchDE` beds via `_emit_lawn_patch`; 1 hex concrete planter; 5 new broadleaf `oak` trees (2952,-7634..2906,-7642 cluster); `zentrum_s` tree cap 80 -> 90.
- **Curbside cars**: +3 in `zentrum_s` (Wahlershäuser Straße: 2966,-7637 hdg60; 2973.5,-7632.5 hdg60; 2934.5,-7634 hdg30) and +2 in `zentrum_sw` (2895.5,-7687.5 hdg15; 2864,-7678.5 hdg0) -> total 69 registered vehicles.
- **Deterministic Tram 4 stop furniture**: all 4 NVV Haltestelle pylons, both platform shelters, departure displays, timetable totems, waste bins and platform-edge bollards are placed unconditionally before catenary, preventing vertex-budget dropouts.
- **Dense-block texture budget**: rich bay cadence 5.25 m max 3/2 for `zentrum_nw`, 4.35 m max 4/2 for `east_mid_n`/`east_north_tram4`/`zentrum_s`; chimney cadence `%4` (lean blocks) and dormer cadence `%5`/`%4`; churchyard railing segment length 2.35 -> 2.95 m, picket spacing 1.95 -> 2.6 m, stone piers every 4th node; headstones trimmed to 20; compaction ladder prefers 448 px jq82/78 ahead of 480 px jq74/70.
- **Residential canopies**: new `_emit_canopy_fast` helper (sloped top, timber soffit, fascia, side cheeks) on focal street-facing houses in `west_sw`, `west_se`, `north_edeka_e`, `zentrum_sw` with `_covers_asphalt`/`_in_church` tip guard.

## 13. Cycle 7 Lessons Learned
- `_room(sc)` uses `VM - verts` (35,000) while hero blocks routinely exceed 35k verts — late `if _room(sc) > 1200` guards silently drop shelters, pylons and displays when earlier geometry grows. Fix: place all deterministic hero furniture unconditionally in fixed order before the catenary loop.
- `compact_and_validate_glb` ladder ordering matters: trying 448 px jq82/78 before 480 px jq74/70 prevents a dense block from landing at jq70/480 when jq78/448 fits.
- The old `ks063` GLBs in `docs/game_assets/landmarks` are read by `render_engine_qa.py` — for intermediate partial tests always restore backups or run the full pipeline before final QA.
- For true curbside placement, scan for points 1.6–2.5 m from GM_ASPHALT with the car body oriented parallel to the curb (see `/tmp/ks063_curb_search.py`), validating the full car footprint against asphalt (pad 0.32) and building colliders (pad 0.30) — this yields genuinely grounded cars rather than lawn ornaments.
- `_add_safe_hedge` costs ~65 verts/m (core ribbon + 8-card clusters every 0.45 m); a lean `_add_compact_hedge` (~25 verts/m, 0.9 m spacing) keeps commons hedges within the zentrum_s vertex budget.


## 14. Cycle 8 Architecture & Sub-Block Upgrade (13 Disjoint Sub-Blocks, <= 2.111 MiB Each)

**Cycle 8 totals**: 1,455 buildings built (1,456 colliders incl. Kirche; 1,461 candidates = 1,353 GT + Kirche + 104 recovered FSB-only outbuildings), 503,552 verts, 453 images, 620 materials, 72 registered parked cars, 1,048 native trees, 13 GLBs (1.765–2.111 MiB), 0 dropped road-hit faces across all 13, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact.

| # | GLB | Sub-block | Built/Cand | Cars | sw verts | Trees | Size / jq / px | Dropped |
|---|---|---|---|---|---|---|---|---|
| 1 | `ks063_west_nw` | [2400,2570] x [-8250,-7675] | 107/107 | 5 | 5,128 | 80 | 2.040 / jq82 / 480 | 0 |
| 2 | `ks063_west_ne` | [2570,2720] x [-8250,-7675] | 127/127 | 4 | 3,456 | 80 | 2.041 / jq82 / 480 | 0 |
| 3 | `ks063_west_sw` | [2400,2570] x [-7675,-7100] | 125/125 | 5 | 2,344 | 80 | 1.772 / jq82 / 480 | 0 |
| 4 | `ks063_west_se` | [2570,2720] x [-7675,-7100] | 131/131 | 5 | 2,684 | 80 | 1.776 / jq82 / 480 | 0 |
| 5 | `ks063_north_edeka_w` | [2720,3100] x [-8250,-8050] | 77/78 | 6 | 3,816 | 80 | 2.006 / jq82 / 480 | 0 |
| 6 | `ks063_north_edeka_e` | [3100,3350] x [-8250,-8050] | 88/89 | 6 | 3,072 | 80 | 1.765 / jq82 / 480 | 0 |
| 7 | `ks063_zentrum_nw` | [2720,3015] x [-8050,-7750] | 121/121 + Kirche | 3 | 2,056 | 96 | 2.037 / jq82 / 480 | 0 |
| 8 | `ks063_east_north_tram4` | [3015,3175] x [-8050,-7750] | 91/92 + Tram 4 | 4 | 1,564 | 64 | 1.991 / jq82 / 480 | 0 |
| 9 | `ks063_east_mid_n` | [3175,3350] x [-8050,-7750] | 97/97 | 8 | 3,120 | 80 | 2.098 / jq78 / 480 | 0 |
| 10 | `ks063_zentrum_sw` | [2720,2900] x [-7750,-7400] | 113/113 | 7 | 3,780 | 80 | 1.916 / jq82 / 480 | 0 |
| 11 | `ks063_zentrum_s` | [2900,3160] x [-7750,-7400] | 112/112 | 10 | 3,988 | 90 | 2.055 / jq82 / 480 | 0 |
| 12 | `ks063_east_south_tram4` | [3160,3350] x [-7750,-7400] | 116/119 | 5 | 4,156 | 80 | 2.053 / jq78 / 448 | 0 |
| 13 | `ks063_south_sport` | [2720,3350] x [-7400,-7100] | 150/150 | 4 | 3,792 | 80 | 2.111 / jq82 / 480 | 0 |

**Cycle 8 core upgrades**:
- **Texture budget diet (restores 480/jq82 on all 3 dense blocks)**: pre-pack StVO sign atlas to a 512x256 binary-alpha NEAREST PNG (~8 KB vs 58 KB RGBA); procedural `ks063_cobble_paving.jpg` 256px (~1–2 KB) for `cobble_cool_de`; `_apply_block_tex_diet` sets `max_dim=256` for `concrete_block_de`/`concrete_conc` in zentrum_s/zentrum_nw/east_north_tram4; unnamed red-brick walls/chimneys in those blocks use solid `ChimneyBrickKSDE` (named `brick_red_de` stays PBR elsewhere); secondary/gable window policy relaxed for medium houses outside the densest blocks.
- **FSB-only outbuilding recovery (`build_all`)**: scan `gt["fsb"]["buildings"]` for 6–40 m², eave_h >= 1.8 m, strictly inside bbox (+1 m inset), not within 0.6 m of any GT polygon edge, > 1.5 m from GT centroid/edges, clear of existing trees and previously accepted boxes. 104 candidates recovered, appended with `_fsb_only=True`, sorted first, built as compact low sheds/garages (height clamp 2.5–3.2 m) with exact raw polygon and `_skip_fsb_checks`; explicit 0.36 m asphalt clearance loop rejects asphalt-grazing candidates before build (prevents dropped faces; 3 rejected in east_south_tram4). Result: 1,455 built (1,456 colliders incl. Kirche).
- **Commons historic kiosk upgrade (`_add_commons_kiosk`)**: stone plinth, timber base skirt, wrap-around timber side benches on steel legs, overhanging soffit/fascia/shadow strip, dark clay hip roof with raised terracotta ridge caps + iron finial, white-frame mullioned/transomed `THA7WindowAtlasDE` windows on west/east/rear, `"KIRCHDITMOLD PLATZ"` signboard above the green/cream awning, front timber bench; moved to (2941.0,-7627.2) to clear recovered shed 646.
- **Curbside parking**: +3 cars in `zentrum_s` (2961.8,-7576 hdg90; 2961.8,-7570 hdg90; 2957.4,-7598.8 hdg0) -> 72 vehicles registered (5/4/5/5/6/6/3/4/8/7/10/5/4 per block).
- **Facade relief**: school/sports_hall (Turnhalle) faces >= 3.5 m get dark eave fascia band + granite plinth cap; residential entrance canopies extended to `east_south_tram4`/`south_sport`.

## 15. Cycle 8 Lessons Learned
- `shrink_rect_clear_of_asphalt` has a hard 12 m² floor and `_fp_has_asphalt(pad=0.42)` rejects tight outbuildings: synth FSB outbuildings must bypass the OBB/shrink path (use raw polygon + dedicated 0.36 m asphalt clearance loop). Omitting the check caused 11 dropped road-hit faces in east_south_tram4 (fixed to 0).
- A helper branch must assign `fp` on every path: the first `_skip_fsb_checks` patch left `fp=None` for synth buildings and raised TypeError in `_poly_signed_area`.
- Baking separate PBR roof-tone variants per material bloated textures ~250 KB; node-Mix with `baseColorFactor` sharing base images is the correct way to vary roof tones under 2.12 MiB.
- Pre-packing the StVO sign atlas at the build stage and generating a tiny procedural cobble JPEG gives large texture savings (~80–120 KB) with no visual loss.
- Background tool tasks flood notifications when waiting in polling loops; use a single wait task and avoid duplicate looping `sleep` tasks.


## 16. Cycle 9 Architecture & Sub-Block Upgrade (13 Disjoint Sub-Blocks, all 480 px, <= 2.112 MiB Each)

**Cycle 9 totals**: 1,457 buildings built (1,458 colliders incl. Kirche; 107 recovered FSB-only outbuildings + GT), 525,352 verts, 450 images, 632 materials, 72 registered parked cars, 1,048 native trees, 13 GLBs (1.772–2.112 MiB), **all 13 at 480 px** (11 jq82, 2 jq78), 0 dropped road-hit faces across all 13, 0 road_hits / levitation / wheel_sink / curb_wavy, 0 mask/Baunatal overlaps, sacred THA 6/6.

| # | GLB | Built/Cand | Size / jq / px | Dropped |
|---|---|---|---|---|
| 1 | `ks063_west_nw` | 107/107 | 2.072 / jq82 / 480 | 0 |
| 2 | `ks063_west_ne` | 128/128 | 2.059 / jq82 / 480 | 0 |
| 3 | `ks063_west_sw` | 125/126 | 1.957 / jq82 / 480 | 0 |
| 4 | `ks063_west_se` | 131/131 | 1.970 / jq82 / 480 | 0 |
| 5 | `ks063_north_edeka_w` | 77/78 | 2.029 / jq82 / 480 | 0 |
| 6 | `ks063_north_edeka_e` | 88/89 | 1.772 / jq82 / 480 | 0 |
| 7 | `ks063_zentrum_nw` | 121/121 + Kirche | 2.112 / jq82 / 480 | 0 |
| 8 | `ks063_east_north_tram4` | 91/92 + Tram 4 | 2.038 / jq82 / 480 | 0 |
| 9 | `ks063_east_mid_n` | 97/97 | 2.104 / jq78 / 480 | 0 |
| 10 | `ks063_zentrum_sw` | 114/114 | 2.049 / jq82 / 480 | 0 |
| 11 | `ks063_zentrum_s` | 112/112 | 2.067 / jq82 / 480 | 0 |
| 12 | `ks063_east_south_tram4` | 116/119 | **2.057 / jq78 / 480** | 0 |
| 13 | `ks063_south_sport` | 150/150 | 2.095 / jq82 / 480 | 0 |

**Cycle 9 core upgrades**:
- **east_south_tram4 to 480 px jq78**: `_apply_block_tex_diet` now also covers `east_south_tram4` and adds `concrete_layers_de`/`concrete_layers` to the 256 px key list (concrete_conc due to sidewalks/kerbs/walls).
- **Styled garden outbuildings (`_build_fast_building`)**: small sheds / recovered FSB outbuildings get granite plinth skirt, timber eave fascia band, timber corner posts, framed dark-metal timber door with glass transom and dark-framed gable barn window in `west_nw/ne/sw/se`, `north_edeka_w/e`, `zentrum_nw/sw/s` and `east_north_tram4`; tight blocks (`east_south_tram4`, `east_mid_n`, `south_sport`) get a lean main-face door + plinth skirt and skip synth shed windows so building budgets remain intact (150/150 south_sport, 97/97 east_mid_n).
- **Small-shed palette**: warm plaster/sage/ochre/cream walls; flat roofs every 5th instead of 3rd; clay/slate variant roof rotation `idx%4`.
- **FSB-only recovery v2**: GT clearance relaxed to 0.40 m edge / 0.95 m center; adjacent-synth polygon dedupe (0.45 m); in-build GT polygon overlap check (`_GT_POLYS_S`) and FSB duplicate/GT-covered neighbor check (`_FSB_BOX_S` + `_FSB_COV_S`) → 107 candidates (was 104), 1,457 built.
- **Bug fixes**: `_xs` NameError in `_build_fast_building` synth branch replaced with local `_sfp` bbox (`_sx0.._sz1`).

## 17. Cycle 9 Lessons Learned
- `_apply_block_tex_diet` is the cheapest way to shift a 448 px block to 480 px: concrete_conc + concrete_layers at 256 px saves ~50 KB with negligible visual change at street level.
- Adding per-shed facade trim across 100+ sheds costs ~25–30 verts each; in vertex-capped blocks (south_sport, east_mid_n) the trim must be lean (main face only, no shed window) or `bld_cap` silently truncates later buildings (south_sport dropped from 150/150 to 136/150 before the lean split).
- Synth-vs-neighbor overlap must be checked in two places: during the global scan (against previously accepted synth polygons) and at build time (against GT polygons and GT-covered FSB neighbors) because the FSB list contains overlapping pairs where one member is GT-matched.
- For partially re-done sectors, copy `renders/cycle_XX/cams_kirche_extra_v*.json` to the new cycle dir with `sed 's#cycle_0X#cycle_0Y#g'` before the extra `render_engine_qa.py` pass.

## 18. Cycle 10 Architecture & Sub-Block Upgrade

- **jq82/480 on `east_mid_n` and `east_south_tram4`**: Extended `_apply_block_tex_diet` with `brick_red_de` (256px) and added `east_mid_n` to the dense-block list. Contextual brick texture is retained on named houses (Altes Pfarrhaus), while reclaiming ~70 KB per block — enough to stay at jq82 with 480px side textures.
- **Quiet-lane curbside life**: `_BLOCK_STREET_LIFE` gained 13 validated parked-car slots (west_nw +3, west_ne +2, west_sw +3, west_se +2, north_edeka_e +3), each grid-probed for asphalt clearance (pad 0.13 m), building clearance (0.35 m), slope (dyl<=0.22, dyc<=0.10), near-road distance 1.5–4.0 m and tree clearance >=3.6 m. Result: **85 registered vehicles** (up from 72), wheel_sink=0, road_hits=0.
- **Compact hedges**: New `"hedges"` stream in `_place_block_street_life` emits `_add_compact_hedge(sc, [a,b], height, width, seed)` lines validated against asphalt (pad*0.55), buildings (0.22) and Kirche (0.35). 9 hedges added in west_ne (1), west_sw (3), west_se (2), north_edeka_e (1), south_sport (2).
- **Background dormers**: `_dormer_mod = 5` for zentrum_nw/zentrum_s, 3 for east_north_tram4, 2 elsewhere; `area >= 64.0`, `idx % _dormer_mod == 1`, vertex guard `len(verts) < 39200`; gable roofs fall back to any long eave face `>= 6.4 m`. Adds roofline relief across dense background rows.
- **Budget trade-off**: extra dormers + quiet-lane props pushed west_nw (2.056 MiB) and west_ne (2.057 MiB) into jq78/480 compaction; all 13 GLBs stay at 480px, 11/13 at jq82, max 2.115 MiB.

## 19. Cycle 10 Lessons Learned

- `brick_red_de` at 256px is an efficient ~35 KB/block lever with negligible visual loss at street distance, since brick is a secondary accent material.
- Dormer cadence and street-life props share the same vertex/geometry budget as texture quality; blocks with dense half-timber trim should be capped at mod-3 dormers first if jq82 must be preserved.
- Validating parked-car placements on a 4 m grid against FSB asphalt/buildings/trees before hard-coding is the fastest way to add density without triggering dropped-or-clipped props at build time.
- Render inspection is most reliable on small ~20–35 KB crops (`ovA.jpg` 440x287 q45) because the image limit in multi-read turns silently omits earlier images.
