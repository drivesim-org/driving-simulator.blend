# KS-027 — Schillerviertel / Kurt-Schumacher-Straße (Vorderer Westen)

## Spatial & Urban Context
- **World bbox**: `[5600, 6080, -7280, -6840]`, anchor `[5840, -7060]`, terrain elevation 176.5–198.0 m (194.0 m at anchor).
- **District**: Transition between Kassel Mitte and the Gründerzeit Schillerviertel. Dense perimeter blocks with inner courtyards, mixed ground-floor retail (tegut, NKD, TEDi, Thiele, Papeterie Zimmering, 99 Luftballons), civic/office buildings, and several churches.
- **Key corridors**: Friedrich-Ebert-Straße, Kölnische Straße, Friedrich-Engels-Straße, Karthäuserstraße (tram corridor), Bürgermeister-Brunner-Straße, Franz-Ulrich-Straße, Jordanstraße & Fünffensterstraße (Ständeplatz).
- **Transit**: 3 FSB transit stops — `Karthäuserstraße`, `Kirche Sankt Familia`, `Ständeplatz`.

## Key Landmarks (Cycle 3 Bespoke Models)
1. **Alte Hauptpost** (`ks027_n3_altpost`): ONE unified 39-vertex concave monumental sandstone complex on its true LoD2/DOP20 footprint (3,708 m²), ~25.5 m eave/parapet. Continuous plinth belt, mid stringcourse, heavy projecting cornice, vertical sandstone pilasters at bay divisions, ribbon window bands between piers, 3 glazed street portals, 2 rooftop mechanical penthouses, 3 flagpoles.
2. **St. Familia** (`ks027_s2_familia`): cruciform Gothic church in dark weathered Kasseler basalt-ashlar (`BasaltAshlarDE`) with crisp pale-sandstone (`SandstoneTrimDE`/`SandstoneLightDE`) plinth/eave stringcourses, corner buttresses with sandstone weatherings, pointed-arch lancets, gable rose windows + gable crosses, lower choir/apse, south portal porch, corner bell tower (5918.2, -7109.2) with louvered belfry, clock faces on all 4 faces, slate spire, twin gold crosses.
3. **Pauluskirche** (`ks027_n1_paulus`): Gothic Revival gabled nave + choir on true footprint in dark basalt-ashlar with pale sandstone weatherings, buttresses, lancets, corner bell tower (5694.8, -7062.8) with louvered bell openings, clock faces, slate spire, gold cross.
4. **SparkassenVersicherung AG** (`ks027_s3_sparkassen`): bespoke stepped concrete/glass office complex at 25.25 m with full-height vertical concrete fins (~4.6 m bays), cantilevered projecting upper-floor bays (1.9 m deep with `SpandrelPanelDE` balustrades), spandrel bands, ribbon glazing, 3 rooftop penthouses, mechanical louvre boxes and antenna mast.
5. **52.6 m High-Rise Tower** (`ks027_s4_tower`): 13-vertex sculptural office tower with full-height vertical concrete fins every ~4.4 m, 14 ribbon-window floors, stepped crown + twin antenna masts.
6. **All 243 LoD2 buildings modeled (100%)**: OBB quads with real gable/hip/flat roofs via mapkit BuildingHandle + concave custom polygonal shells with ear-clipped flat roofs/cornices/parapets for irregular footprints; recovered asphalt-clear polygons for 3 clipped footprints; dry rectangular wing clusters for 5 sprawling/tiny structures. Budgeted full 3D casement/shutter windows (539 total) along street-facing primary edges plus ultra-lean 8-vert flat-glass windows on courtyard/secondary faces; storefronts with stallrisers, mullions, door bays, varied-color PIL sign fascias and asphalt-safe striped canvas awnings.

## Sub-Block Decomposition (8 balanced GLBs <= 2.15 MiB, NO decimation, NO clip seams, strictly disjoint masks)
Row split Z = -7080.0; N row cuts X = 5712.9 / 5819.8 / 5955.1; S row cuts X = 5780.9 / 5920.0 / 6005.0. Each building assigned WHOLE by footprint centroid; masks inset 0.5 m from each block domain (Cycle 5 final sizes):
- `ks027_n1_paulus` (2.147 MiB, 38,866 verts, jq72/448): NW (x<5712.9, z>=-7080) — Pauluskirche, Karthäuserstraße platform + 4 windscreens/bench/totem, catenary, Gründerzeit blocks (32 blds, 4 cars, 5 hedges, 3 planters, 2 racks, ad column, 146 blinds).
- `ks027_n2_karth_ebert` (2.099 MiB, 31,490 verts, jq78/448): N (5712.9<=x<5819.8, z>=-7080) — Friedrich-Ebert / Karthäuserstraße platform + catenary, retail blocks (32 blds, 4 cars, 5 hedges, 4 planters, 2 racks, ad column, 85 blinds).
- `ks027_n3_altpost` (2.029 MiB, 36,887 verts, jq72/448): N-center (5819.8<=x<5955.1, z>=-7080) — unified Alte Hauptpost, 3041 m² Friedrich-Ebert block, 1446 m² block (25 blds, 4 cars, 4 hedges, 3 planters, 1 rack, ad column, 5 catenary masts).
- `ks027_n4_staende` (2.115 MiB, 43,779 verts, **jq66/384**): NE (x>=5955.1, z>=-7080) — Ständeplatz twin platform decks + 8 windscreens + 2 benches + 2 totems, 9 catenary masts, 46 blds, 3 cars, 3 hedges, 3 planters, 2 racks, ad column, 64 blinds.
- `ks027_s1_schiller_west` (2.039 MiB, 31,131 verts, jq78/448): SW (x<5780.9, z<-7080) — Schillerviertel Gründerzeit quarter, Unitarier church, 42 blds, 3 cars, 5 hedges, 4 planters, 2 racks, ad column, 126 blinds.
- `ks027_s2_familia` (2.120 MiB, 43,572 verts, jq66/384): S-center (5780.9<=x<5920.0, z<-7080) — St. Familia church + clock tower, Karthäuserstraße twin sidewalks, 32 blds, 3 cars, 4 hedges, 5 planters, 2 racks, ad column, 67 blinds.
- `ks027_s3_sparkassen` (2.011 MiB, 35,091 verts, jq72/448): SE (5920.0<=x<6005.0, z<-7080) — SparkassenVersicherung complex with cantilevers/fins/soffits/railings, 19 blds, 4 cars, 5 hedges, 3 planters, 2 racks, ad column, 29 blinds.
- `ks027_s4_tower` (1.893 MiB, 32,272 verts, jq78/448): SE edge (x>=6005.0, z<-7080) — 52.6 m tower, Kunst Akademie Deventer, 4 sidewalk runs, 10 blds, 5 cars, 5 hedges, 3 planters, 2 racks, ad column, 14 blinds.

## Cycle 5 Upgrades
- **Window blind richness**: 8-colour blind palette (`BlindCreamDE`, `BlindIvoryDE`, `BlindLinenDE`, `BlindPaleGreyDE`, `BlindSilverDE`, `BlindSkyDE`, `BlindWarmDE`, `CurtainRoseDE`/`BlindSlateDE`): 541 blind cards (street-facing upper lean windows 62%, secondary upper faces 34%), 43 side curtains, 179 reveal sills/lintels; lean windows and standard ribbon bands rotate `uv_rect` across the 4 atlas quadrants.
- **Catenary**: contact cross-ribbon 0.19 × 0.14 m, messenger 0.084 m, droppers 0.060 m; 16 masts.
- **Bike racks & planting**: 15 galvanized inverted-U racks across all 8 blocks (2 each except N3=1); 28 hex concrete planters; 36 organic alpha-MASK hedges; 30 parked cars.
- **Litfaßsäulen**: 8 collage poster designs (96×256: accent disc, photo blocks, serif/sans title stack, colour band) on 6-panel drums with corrected left-to-right UV tangent.
- **N4 economy**: standard commercial ribbon bands use 5.8 m mullion pitch with butt-joint ends; hedge dark core boxes shared over 3 samples; restored N4 to jq=66 / 384 px textures.

## Cycle 5 Technical Guarantees
- 0 decimation modifier (direct GLB export + baseline SOF0 JPEG compaction); all 8 GLBs 1.89–2.15 MiB (total 293,088 verts).
- Hard gates 100% PASS: 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask_overlaps, 0 Baunatal overlap, sacred THA 6/6, tree_close_outside 0; 200 registered entries (8 GLBs + 192 native `tree_*_lod1.glb`, 24/block, >=6.6 m spacing, never baked).
- Street realm: 4 tram platform decks (`PlatformDeckGraniteDE`, flush `TactileYellowDE` + `PlatformEdgeWhiteDE`, `KerbSlabGraniteDE` risers), 16 windscreens, 8 benches, 4 KVG/NVV totems, 16 catenary masts + dual wires/droppers; 22 continuous beveled granite curb/paver sidewalks (1,148.7 m); 16 zebra crossings (88 flush `RM_ZebraWhiteDE` bars); 30 parked cars; 29 shops with PIL fascias + 5 striped awnings; 8 ad columns, 15 bike racks, 28 planters, 36 hedges; streetlamps, NVV pylons, shelters, H signs, post boxes, bollards.
- Render evidence (`renders/cycle_05/`): 28 shots rendered in real DriveSim C++ EGL engine + 10 1:1 comparison sheets, including Cycle-5 details `diag_blind_facade.jpg`, `diag_ad_column_racks.jpg`, `diag_bike_racks.jpg` alongside prior hero/detail diagnostics.


## Cycle 6 Upgrades (Final)
- **All 8 blocks compact at 448 px opaque textures**, max size **2.135 MiB** (cap lowered to 2.14 MiB; ladder adds intermediate 448 px steps at jq 74/68/64/60/56).
  - Updated block sizes/verts/compaction: N1 2.136 MiB / 38,471 v (jq72/448); N2 2.086 / 31,193 (jq78/448); N3 2.121 / 38,154 (jq74/448); **N4 2.104 / 40,107 (jq64/448, was 384)**; S1 2.103 / 33,001 (jq78/448); **S2 2.135 / 38,584 (jq68/448, was 384)**; S3 2.062 / 35,095 (jq74/448); S4 1.816 / 29,598 (jq78/448). Total glTF verts 284,203; 243/243 buildings; zero decimation.
- **Roof/plinth & stop furniture trims (zero decimation)**: custom-poly lean parapet shells (omit inner parapet below 18 m, tower too); tower ribbon mullions only on ground floor + 3.6 m pitch + ground-only sill; St. Familia buttress pinnacles omitted (64 piers); N4 full-detail budget 95 -> 36; compact lean NVV stop pylon / post box / drop-post bollard / simple bench on N4/S2/N1 (N2 retains detailed pylon).
- **Catenary**: 38 dry-verified masts (N1 4, N2 9, N3 12, N4 13), 37 track spans, **17 twin-track cross-span crossties** (portal wires + vertical dropper ties); brighter `CatenaryWireDE` (0.42,0.44,0.46), contact 0.21 x 0.156 m, messenger 0.112 m, droppers 0.072 m. Global mast/span/tie tables in builder connect cleanly across block seams.
- **Litfasssäulen**: 6 posters curved as **18 wrap facets** (3 sub-quads each) + slim `plinth_dark_de` frame rings; 9 columns total (S4 +1).
- **Bike racks**: 16 total — **2 per block on all 8 blocks** (N3 extra rack at 5881.4,-964.0).
- **Cars & furniture**: 32 parked cars (S4 6, S1 4), 28 hex planters, 36 hedges, 29 shops, 544 blinds / 43 curtains / 184 reveals, 16 windscreens, 8 platform benches, 4 KVG totems, 22 sidewalk runs (1,148.7 m), 16 zebra crossings (88 bars), 192 native trees.
- **Cycle 6 evidence (`renders/cycle_06/`)**: 30 EGL shots (added `diag_ad_drum_close.jpg`, `diag_n3_rack2.jpg`) + 10 comparison sheets.
- **Audit**: `qa/audit_cycle_06.json` — 100% PASS, 0 errors/warnings, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 200 registered entries, masks disjoint, Baunatal overlap 0, sacred THA 6/6, tree_close_outside 0.


## Cycle 7 Upgrades (Final)
- **Compaction**: S4 tower reaches **512 px** (`jq=80 side=512`, 2.098 MiB) via 6.2 m fin pitch & S4 hedges 5->3; N4 lifts to `jq=70 side=448` (2.140 MiB) via single full-width office ribbon per floor, N4 ground-only mullions (9.2 m pitch) and budget 42->22; S2 `jq=68 side=448` (2.137 MiB). Ladder adds 512 px steps jq 80/78/76/74. Final sizes: N1 2.132 (72/448), N2 2.086 (78/448), N3 2.100 (76/448), N4 2.140 (70/448), S1 2.081 (78/448), S2 2.137 (68/448), S3 2.127 (72/448), S4 2.098 (80/512). Total glTF verts 281,561; 0 decimation; 243/243 buildings.
- **Catenary**: brighter/bluer `CatenaryWireDE` (0.62,0.66,0.70) rough 0.32; contact ribbon 0.30 x 0.21 m, messenger 0.144 m, droppers 0.10 m; 17 bowed portal cross-span ties (0.165 m wires, two vertical hanger rods). 38 masts / 37 spans.
- **Litfasssaeulen**: 9 columns; ad poster drum now 18-column shared-vertex smooth-shaded poster cylinder with per-corner UVs and frame rings.
- **Street life**: 36 parked cars (N4 4, S2 4, S3 6, S4 6, rest 4); 562 blinds, 47 curtains, 208 reveals, 28 planters, 34 hedges, 16 racks, 29 shops, 16 windscreens, 8 platform benches, 4 KVG totems; 22 beveled sidewalk runs (1,148.7 m), 16 zebra crossings (88 bars), 192 native trees.
- **Cycle 7 evidence (`renders/cycle_07/`)**: 32 EGL shots (added `diag_catenary_portal.jpg`, `diag_tower_crown.jpg`) + 10 comparison sheets.
- **Audit**: `qa/audit_cycle_07.json` 100% PASS, 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, 200 entries, masks disjoint, Baunatal 0, THA 6/6, tree_close_outside 0.


## Cycle 8 Upgrades (Final)
- **ALL 8 GLBs compact at 512 px opaque textures** (512-first ladder jq 82..46): N1 2.131 (64/512), N2 2.100 (68/512), N3 2.081 (66/512), N4 2.130 (56/512), S1 2.087 (68/512), S2 2.134 (56/512), S3 2.120 (64/512), S4 2.114 (80/512). Total glTF verts 284,913; 0 decimation; 243/243 buildings.
- **Catenary portal gantries**: 38 masts / 37 track spans / 17 twin-track portals; each portal has a solid `PortalSteelDE` crossarm beam (0.16 x 0.20 m, L+0.30 m) spanning opposite mast heads with diagonal knee braces, plus bowed cross-span tie wires and twin vertical hanger rods. Visible across Karthaeuserstrasse in `diag_overview_45deg.jpg` and `diag_catenary_portal.jpg`.
- **Litfasssaeulen seam polish**: 8 collage posters with dark printed frame borders + 6 slim 3D dark divider strips per drum on the smooth 18-column poster ring; 9 columns.
- **Casements restored**: N4 full-detail 3D casements 22 -> 56, S2 24 -> 58 (total 512 full-detail; 546 blinds, 45 curtains, 185 reveals).
- **Street realm**: 36 parked cars (N4 4, S2 4, S3 6, S4 6, rest 4), 16 bike racks (2/block), 28 hex planters, 34 hedges, 29 shops, 16 windscreens, 8 platform benches, 4 KVG totems, 22 beveled sidewalk runs (1,148.7 m), 16 zebra crossings (88 bars), 192 native trees.
- **Cycle 8 evidence (`renders/cycle_08/`)**: 32 EGL shots + 10 comparison sheets.
- **Audit**: `qa/audit_cycle_08.json` 100% PASS, 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, 200 entries, masks disjoint, Baunatal 0, THA 6/6, tree_close_outside 0.


## Cycle 9 Upgrades (Final)
- **Compaction**: per-block `_tex_specs` overrides on N4/S2 switch 7 rare accent materials (brick_sand_de, roof_clay_de, cobble_cool_de, block_warm_de, roof_slate_de, brick_red_de, stone_wall_de; all <550 verts) to 384 px diffuse-only. N4 jq56 -> **jq80**, S2 jq56 -> **jq72**; all 8 GLBs at 512 px (N1 62, N2 68, N3 66, N4 80, S1 68, S2 72, S3 64, S4 80), sizes 2.096-2.137 MiB. Total glTF verts 290,751; 0 decimation; 243/243 buildings.
- **Portal gantries**: `PortalSteelDE` (0.70,0.74,0.78) crossarm deepened to 0.24 x 0.40 m (L+0.40 m) + lower stiffening flange 0.30 x 0.10 m + knee braces 0.14 x 0.16 m; 38 masts / 37 spans / 17 portals; clearly visible in `diag_overview_45deg.jpg` and new `diag_gantry_close.jpg`.
- **Litfasssaeulen**: 12 mitered half-strip ribs lie on the 18-facet prism planes at each poster boundary (zero chord divergence); plinth 16-seg, drum 18-seg, eaves/roof 16-seg, frame rings 36-seg.
- **Upper-floor casements**: 3rd-floor full casements on N1/N2/S1/N4/S2; full casements carry recessed roller-blind and side-curtain cards inside the frame. Totals: 600 full windows, 678 blinds, 79 curtains, 92 reveals, 3,828 window bays.
- **Street realm**: 36 parked cars (N4 4, S2 4, S3 6, S4 6, rest 4), 16 bike racks (2/block), 28 hex planters, 34 hedges, 29 shops, 16 windscreens, 8 platform benches, 4 KVG totems, 22 beveled sidewalk runs (1,148.7 m), 16 zebra crossings (88 bars), 192 native trees.
- **Cycle 9 evidence (`renders/cycle_09/`)**: 33 EGL shots (added `diag_gantry_close.jpg`) + 10 comparison sheets.
- **Audit**: `qa/audit_cycle_09.json` 100% PASS, 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, 200 entries, masks disjoint, Baunatal 0, THA 6/6, tree_close_outside 0.


## Cycle 10 Upgrades (Final)
- **Compaction**: all 8 blocks at 512 px; 7 rare accent materials (brick_sand_de, roof_clay_de, cobble_cool_de, block_warm_de, roof_slate_de, brick_red_de, stone_wall_de; 16-464 verts each) switched to 384 px diffuse-only across all blocks. Final: N1 2.135 (jq74/512), N2 1.925 (82/512), N3 1.984 (82/512), N4 2.120 (72/512), S1 2.078 (82/512), S2 2.108 (68/512), S3 2.140 (78/512), S4 1.650 (82/512). Total glTF verts 300,313; 0 decimation; 243/243 buildings.
- **Reveals**: non-main upper lean windows emit proud sill/lintel quads again; total reveals 92 -> **733**. Full-detail 3D casements 600 with in-frame blinds/curtains (678 blinds, 79 curtains, 3,828 bays).
- **Portal gantries**: each of 17 twin-track portals now has boxed junction gusset collars (0.58 x 0.36 x 0.46 m) at both mast-head/crossarm nodes, secondary gusset cheeks (0.16 x 0.30 x 0.34 m) and knee braces 0.17 x 0.20 m under the 0.24 x 0.40 m `PortalSteelDE` crossarm + lower stiffening flange (0.30 x 0.10 m); bowed tie wires + twin hanger rods retained.
- **Litfasssaeulen**: poster ring 18 -> **24 columns** (4 facets per poster), drum/plinth/eaves/roof 24-seg, frame rings 48-seg, 12 mitered half-strip ribs on the 24-facet prism; 9 columns.
- **Street realm**: **38 parked cars** (N4 5, S2 5, S3 6, S4 6, N1/N2/N3/S1 4); 16 bike racks (2/block), 28 hex planters, 34 hedges, 29 shops, 16 windscreens, 8 platform benches, 4 KVG totems, 22 beveled sidewalk runs (1,148.7 m), 16 zebra crossings (88 bars), 192 native trees, 38 masts / 37 spans / 17 portals.
- **Cycle 10 evidence (`renders/cycle_10/`)**: 33 EGL shots + 10 comparison sheets.
- **Audit**: `qa/audit_cycle_10.json` 100% PASS, 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, 200 entries, masks disjoint, Baunatal 0, THA 6/6, tree_close_outside 0.


## Cycle 11 Upgrades (Final)
- **Compaction**: concrete_conc -> 512 px diff-only on all blocks; S3 BasaltAshlarDE/plaster_grey_de diff-only + plaster_cream_de 384; N1 plasters diff-only 512. Final: N1 2.116 (jq70/512), N2 1.919 (82/512), N3 1.924 (82/512), N4 2.123 (72/512), S1 2.118 (82/512), S2 2.122 (68/512), S3 2.000 (82/512), S4 1.827 (82/512). Total glTF verts 313,769; 0 decimation; 243/243 buildings.
- **Recessed reveals**: lean sill/lintel rebuilt as 3-face `emit_edge_box_strip` ledges (d 0.020-0.115 m) + 2 sloped recessed jamb cheeks (`emit_reveal_jambs`) per revealed window; 733 reveals, 600 full casements.
- **Courtyard blinds**: upper non-main lean window blind coverage 34% -> 50% + 13% side curtains; totals 845 blinds, 188 curtains, 188 reveals unchanged.
- **S4 budget use**: restored full PBR 512 px roof_slate_de & cobble_cool_de (normal+rough) on S4; S4 trees 24 -> 30, hedges 3 -> 5, racks 2 -> 3 (sector totals: 198 native trees, 17 racks, 36 hedges).
- **Street realm**: 38 parked cars, 28 planters, 9 ad columns, 38 masts / 37 spans / 17 portals, 16 windscreens, 8 platform benches, 4 KVG totems, 29 shops, 22 sidewalk runs (1,148.7 m), 16 zebra crossings (88 bars), 192 -> 198 native trees.
- **Cycle 11 evidence (`renders/cycle_11/`)**: 35 EGL shots (12 SV matches + 18 diag detail + 5 diag) + 12 comparison sheets.
- **Audit**: `qa/audit_cycle_11.json` 100% PASS, 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, 206 entries, masks disjoint, Baunatal 0, THA 6/6, tree_close_outside 0.
