# KS-055 — Nord-Holland / Schillerstraße (Tier 2) Architecture Notes

## Sector Extent & Terrain
- `bbox_world: [6000, 6700, -8400, -7480]` (700 m E-W x 920 m N-S), anchor `(6350, -7940)`, anchor_y `157.72 m`.
- Terrain rises ~33.5 m from SE/S (~149.5–158 m) toward the steep NW plateau (~166–183 m). Every sub-block uses its own local anchor + pinned `groundAnchor` so audit/render placement matches `MapScene.anchor_y` exactly; buildings bury a -1.8 m foundation skirt via `scene.add_building`.
- Live FSB has 342 road segments, 153 junctions, 7 tram rail polylines and 3 transit stop records (`Erzbergerstraße` has 2 real platform polygons at x 6286–6330, z -7560..-7533; `Reuterstraße` stop at x 6166–6174, z -7854; `Jobcenter` stop near x 6439–6480, z -7849/-7769).

## Visual Reference Summary (aerial DOP20 + street photos)
- **Aerial DOP20**: Dense Gründerzeit/20th-century perimeter blocks throughout Nord-Holland / Schillerviertel. Large pitched clay/slate roofs along Schillerstraße, Erzbergerstraße, Reuterstraße and Wolfhager Straße; large flat-roofed institutional blocks (Jobcenter Kassel, Berufsschulzentrum Bauteile A–D, Sporthalle, Julius-von-Reuter-Schule, ASB Rettungswache) dominate the eastern and mid-south sectors. A clear green void forms **Nordstadtpark** around x 6040–6220, z -7990..-7880, ringed by Mombachstraße / Schöfferhofstraße / Lewinskistraße.
- **Street refs (`commons_04..10`)**: Classic Kassel 3–4 storey Gründerzeit facades with cream/ochre/rose/warm plaster and red/sandstone brick, rhythmic sash/stucco windows, ground-floor shopfronts with dark frames/awnings, wall-mounted house numbers, close-set street trees, cobble/concrete-block sidewalks, steel-caged street lamps, bus/tram platforms with modern glass shelters and NVV H-stop pylons. Erzbergerstraße carries the KVG tram corridor with twin tracks embedded in asphalt and catenary overhead.

## 5 Disjoint Sub-Block Plan (each GLB <= 2.20 MiB)
1. `ks055_schiller_west` — `[6000, 6268] x [-7860, -7480]` (anchored ~6134, -7670; steep NW slope): Schillerstraße West, Joseph-Beuys-Str, Ottostr, Altmüllerstr, Grüner Weg, Reuterstraße stop (shelter, NVV pylon, benches, bollards, StVO signs), large office block, Auto-Norgall, Erva Motors, Brillux, Autohaus Häfner & Strunk, Club Bar BamBoo, 21 m Gründerzeit apartment blocks, street trees & narrow safe hedges.
2. `ks055_nord_holland_center` — `[6268, 6452] x [-7860, -7480]`: Nord-Holland Center and **Erzbergerstraße KVG tram hub** (twin embedded `RM_TramRailSteel` tracks from FSB polylines, granite platform slabs aligned to FSB stop polygons, glass shelter, NVV pylons, catenary masts + catenary wires, `RM_CrosswalkWhiteDE` zebra crosswalks at +0.020 m, StVO H/30 signs), ASB Rettungswache Kassel-Mitte (vehicle-bay glazing), Safran Markt, 11 Teamsports, Film-Shop, Fit & Sicher, Vitos Reha, Rothernditmolder Str, Gründerzeit blocks & native trees.
3. `ks055_schillertor_east` — `[6452, 6700] x [-7860, -7480]`: Schule am Schillertor, Berufsschulzentrum Bauteile A/B/C/D, Sporthalle 1. Berufsschulzentrum, Julius-von-Reuter-Schule (18 m), Hartmann & Schröder, Fabrik Chassalla, large courtyard perimeter blocks, S&S Bäckerei, bft, Jobcenter bus stop area, street trees, planters, benches, safe hedges.
4. `ks055_nordstadtpark_mid` — `[6000, 6700] x [-8082, -7860]`: **Nordstadtpark** lawns & winding walkway strips + dense native tree grove (linden/oak/birch), park benches, lamps, planters, safe hedges; **Jobcenter Kassel** (3098 m² civic block with ribbon windows, entrance glazing, rooftop HVAC), large commercial/industrial halls, Lewinskistraße & Mombachstraße residential blocks, Reuterstraße bus stop near west edge (clear of asphalt).
5. `ks055_south_mombach` — `[6000, 6700] x [-8400, -8082]`: South Mombachstraße / Heckershäuser Straße / Ziegenhainer Straße / Grüner Weg workshops, garage courts and residential blocks, street trees, planters, bollards, post box, benches.

## Key Technical Safeguards
- `RM_TramRailSteel` embedded at `road_y + 0.014 m` and `RM_CrosswalkWhiteDE` bars at `road_y + 0.020 m` (exempt from road hits, within RM decal 0.005–0.040 m lift).
- All opaque props/hedges/curbs/planters placed only where >= 2–4.5 m clear of live `GM_ASPHALT`, then final physics pass drops any stray face over asphalt < 5.2 m.
- Native `tree_*_lod1.glb` instances only (no baked 3D trees), >= 7 m apart, off asphalt, registered with `groundAnchor`.
- Custom welded grounded street lamps + StVO signs so no disconnected floating components trigger levitation.
- All glass uses `THA7WindowAtlasDE` (roughness 0.34); 4-sided fenestration on all buildings with ground-floor shopfront glazing on commercial/street frontages.

## Cycle 2 Update (2026-12-18) — Streetscape, Park & Facade Enrichment
- **Data precompute**: `build/ks055_cycle2_data.json` holds live-FSB-validated `sidewalk_built` (9 runs, 178 pts), `hedges` (24 segs), `lamps` (59), `zebras` (22 sites), `lawn_quads` (378 clear 6 m cells) and `park_trees` (143 anchors).
- **Nordstadtpark**: `_emit_merged_lawn` merges `lawn_quads` into 37 smooth terrain-hugging rectangles (lift +0.040 m); `_emit_gravel_paths` builds 153 ribbon quads on 3 validated winding walkways using custom solid mat `KS055_GravelPathDE`. Park receives all 143 park tree anchors + 14 scatter (mixed linden/oak/birch/conifer), total 157 native trees in `mid`, 313 sector-wide.
- **Streetscape**: 9 continuous `add_sidewalk` ribbons (width 1.95 m + 0.24 m cobble gutter + 2.35 m incl. curb in north blocks; width 1.10 m south) with `guard_asphalt=False` because polylines were pre-snapped >= 0.12 m off asphalt on every chord. Lamps placed 1:1 at validated anchors (12/12/11/12/12 = 59). 22 validated `RM_CrosswalkWhiteDE` sites emit 260 bars with levitation gap filter.
- **Tram hub**: Twin-gauge `RM_TramRailSteel` rails (±0.7175 m, 0.11 m wide, lift +0.018 m, metallic 0.62/0.94); 8 platform slabs with widened 0.42 m `TactilePavingDE` + `StuccoTrimDE` nosing lip; 7 glass shelters (west 2, center 3, east 2); 66 cross-span `CatenaryWireDE` gantry wires + droppers (height 6.80 m, dropper to 5.86 m) over rail lines 613/692/614/1168/691/617/761.
- **Gründerzeit detailing**: `is_gruender` heuristic (pitched roof, 2–5 floors, non-hero/school/jobcenter, >= 55 m2, stride 2; stride 3 in center). Adds `StuccoTrimDE` eave cornice, main-face string courses + `StuccoShadowDE` drip, window lintels, and compact balconies (`BalconySlabDE`/`BalconyRailDE`, asphalt-cleared projection). Sign atlas expanded to 18 fascias + secondary-facade shopfront band.
- **Hedges & budget**: 24 lightweight `_add_hedge_light` hedges (buried `BotanicalLeafDarkDE` core + `BotanicalLeafMaskDE` cards, ~150–190 verts each) replace heavy mapkit hedges. Center block recycling bank removed to fit 2.196 MiB; all 5 GLBs pass audit at <= 2.20 MiB.
- **Audit**: 100% PASS — road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, registration 318 entries (5 GLBs + 313 trees).

## Cycle 3 Update (2026-12-19) — 6-Block Split, Full Gründerzeit, Hub/Park/Sidewalk Upgrade
- **Six disjoint sub-block GLBs** (retired `ks055_nord_holland_center.glb`):
  1. `ks055_schiller_west` `[6000,6256] x [-7860,-7480]`, anchor `(6134,-7670)`, 2.181 MiB
  2. `ks055_nh_center_west` `[6256,6344] x [-7860,-7480]`, anchor `(6300,-7670)`, 2.115 MiB (two hub platforms, both shelters, hub furniture, 8 catenary masts)
  3. `ks055_nh_center_east` `[6344,6472] x [-7860,-7480]`, anchor `(6408,-7670)`, 2.086 MiB
  4. `ks055_schillertor_east` `[6472,6700] x [-7860,-7480]`, anchor `(6586,-7670)`, 2.071 MiB
  5. `ks055_nordstadtpark_mid` `[6000,6700] x [-8062,-7860]`, anchor `(6350,-7940)`, 2.029 MiB
  6. `ks055_south_mombach` `[6000,6700] x [-8400,-8062]`, anchor `(6350,-8241)`, 1.969 MiB
- **Data precompute**: `build/ks055_cycle3_run.json` from `build/prep_ks055_c3run.py` — live-FSB validated sidewalks (35 runs), 304 native trees, 59 lamps, 54 hedges, 12 cars, 12 bike racks, 8 park paths, 9 park benches, 16 flower beds, 378 lawn cells, 2 hub platform station ribbons (29+14 stations), 2 shelters, 2 prep benches (+1 builder plat0 bench), 4 bins, 2 totems, 16 masts (west 8, center_w 4 pairs, center_e 4 pairs), zebras split 6 boxes.
- **New materials**: `RM_TramRailSteel`, `RM_CrosswalkWhiteDE`, `CatenaryWireDE`, `TactilePavingDE`, `StuccoTrimDE`, `StuccoShadowDE`, `BalconySlabDE`, `BalconyRailDE`, `KS055_GravelPathDE`.
- **Gründerzeit**: `tier="full"` on primary street frontages (7 street keys), `lite` on secondary/even-center, `none` else. Full = cornice+soffit, base/mid string courses, corner pilasters, lintel+sill on street floors, 3-quad casement/shutter windows, compact 11-quad balcony, single roof dormer, brick chimney on even blocks. Lite = eave + pilasters (+ occasional balcony/dormer).
- **Tram hub**: `_add_platform_ribbon` builds asymmetric slabs from FSB stop polygon `hw_pos/hw_neg`, clean `+0.022 m` nosing strip with riser, tactile `+0.010 m` strip; shelters via `furniture_de.add_baunatal_bus_shelter(bays=1)`; `_add_hub_bin`; hub benches via `add_german_park_bench(length=1.65)` (plat0 bench at `6318.26,-7545.54` verified clear of asphalt and within slab). `_add_cross_span_wires` anchors to nearest grounded mast-arm tips within 16 m, adds ceramic insulator cylinders + galvanized hanger rod to arm tip, skips only if same anchor both sides or no anchors.
- **Park**: `_add_lawn_conform` emits 2 tris/patch with 4-corner FSB max_ground sampling, 2x2 subdivision for dy > 0.90 m, skip dy > 3.6 m -> 789 patches. Gravel paths 273 segs. Park gets 4 benches, 9 flower beds (raised stone rim + `FurnDE_Soil` + flower cards), 16 hedges.
- **Sidewalk curb smoothing**: targeted mid/east runs uniformly resampled to 2.0 m; steep runs (max slope > 0.032) filtered; all other runs 3.2 m resample. Result: `curb_wavy=0` across all 6 GLBs.
- **Budget control**: full-tier ornament limited to primary streets; secondary faces skip alternate floors; simple windows on lite/none; mid budget trimmed (removed recycling/meter/pylon, 4 benches, 9 flowers, 2 tiny sidewalk fragments, cheaper hedge cadence). All GLBs <= 2.18 MiB with `build_and_verify(max_mib=2.20)`.
- **Registration**: `kbk.register_sector_scenes` then repinned `groundAnchor` to scene anchor; 310 entries total (6 GLBs + 304 native trees, species preserved linden/oak/birch/conifer); `mask_overlaps=0`; `supersedes=[]` (old center entry removed as previous sectorId; old GLB/manifest deleted). Audit: PASS, road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, sacred_THA=6/6.


## Cycle 4 update (2026-12-20)
- All 6 GLBs rebalanced to <= 2.178 MiB (west 2.178, cw 2.177, ce 2.171, east 2.172, mid 2.144, south 2.156).
- Added per-side oriented-rect inset recovery `_fit_rect_clear` (with duplicate/tiny filter) -> placed counts west 90/100, east 82/85, mid 45/50, cw 61/61, ce 70/71, south 90/90.
- `add_lite_building`: mid tier (eave cornice + base string + pilasters + second-face ornaments + alternate balconies/dormers), shop awnings (`AwningClothDE` sloped canopy, valance, cheeks), secondary-face windows from 8.0 m for full/mid.
- Hub (`center_w`): helper `_add_station_sign` (2 boards "ERZBERGERSTRASSE"), `_add_timetable_board` (2 double-sided FurnDE_NVV_Timetable vitrines), `_add_platform_light` (7 warm diffuser bollards). Shelter orientation verified toward tracks.
- Catenary: west 4 pairs/8 masts/18 spans, center_w 5 pairs/10 masts/24 spans, center_e 6 pairs/12 masts/32 spans; pole-top anchors + insulators.
- Nordstadtpark: cliff cells dy>3.6 filled with 2x2 sub-patches (921 pieces), `GrassSunlitDE` sunlit variation, 9th trail link (295 segs), 6 benches, 4 flower beds.
- Steep sidewalks split into <=0.030 slope segments: mid 17 runs, south 3 runs. 20 parked cars, 21 bike racks across 6 boxes.
- Hard gates: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, sacred_THA=6/6, 304 native trees.


## Cycle 5 update (2026-12-20)
- All 6 GLBs 2.021-2.067 MiB (texture max_dim 256 on roof_clay/roof_slate/brick_red/concrete_conc/cobble_cool, plaster 384 at compaction); ~130 KiB headroom per GLB.
- `_add_cross_span_wires`: `max_d=26`, terminal spans at clipped rail ends (7.5/14 m dedupe), `terminal=False` for west; west 10 masts/30 ends, center_w 12 masts/32 ends, center_e 14 masts/38 ends.
- `_fit_poly_clear` polygon-clipped footprint recovery (n-gon, tier lite, OBB 3x3 asphalt check + shrink fallback, min_area 125 m2 / 900 m2 for halls); placed west 92/100, center_w 61/61, center_e 71/71, east 84/85, mid 46/50, south 90/90.
- Awnings: 5 colour variants; tier-none rear window strips every 3rd block L>=9 m.
- Park: cliff 3x3 for dy>5 m, 2x2 for 3.6-5 m (971 patches); 16 rough-stone retaining blocks on uphill side of steep paths (311 segs).
- 18 tree-pit grates (Baumscheibe), 22 parked cars, 21 bike racks.
- Hard gates: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, sacred_THA=6/6, 304 native trees.


## Cycle 6 update (2026-12-20)
- All 6 GLBs 2.070-2.140 MiB; roof_clay restored to 384 px in west/east; other heavy textures 256 px.
- `_add_catenary_portal` adds twin-post lattice portal with insulators + contact dropper at center_w `(6258,-7552)-(6254,-7562)` and center_e `(6440.5,-7482)-(6446.5,-7497)` seams.
- Hub: `_add_hanging_shelter_sign` (double-sided ERZBERGERSTRASSE plaque on rods under both shelter roofs); `_add_tall_platform_light` (2.65 m column + warm diffuser at plat0 st 0/28 and plat1 st 12).
- Nordstadtpark: 6 flower beds (2 new on west trail link), 16 retaining blocks, 971 lawn patches (3x3 cliff > 5 m).
- Tier-none rear window strips on all L>=8.5 m blocks; 32 tree-pit grates; 23 parked cars; 21 bike racks.
- Hard gates: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, sacred_THA=6/6, 304 native trees.


## Cycle 7 update (2026-12-20)
- All 6 GLBs 2.094-2.148 MiB (<= 2.15 MiB target); roof_clay 384 px west/east + roof_slate 384 px center_e/east verified in embedded images.
- `_add_cross_span_wires` accepts `margin` (0.8 for center_w/center_e) and receives portal posts as extra anchors; center_w adds portal-anchored span `(6257,-7553)` (portal posts 6256,-7568 / 6256,-7544 + mast 6258,-7562); center_e re-anchors its terminal 22 m span to portal post `(6440.5,-7482)` + mast `(6462,-7486.5)` at `(6451.2,-7484.2)`. Tram rails physically end at `(6457.9,-7480)`, closing the corridor.
- Hub: `_add_departure_display` at plat1 st 9 `(6308.82,-7539.60)` — anthracite post, burgundy hood, blue `ABFAHRTEN` header + NVV timetable faces (both sides), collision box `departure_display`.
- Nordstadtpark: `_add_fountain` at `(6120,-7938)` (octagonal concrete/granite basin, `FountainWaterDE` disc, central pedestal + dish + jet) and `_add_park_totem` at `(6068,-7910)` (burgundy `NORDSTADTPARK` board on anthracite post). Benches now 8 (`benches[:8]`, new at 6138.55,-7957.77 and 6150.25,-7963.31). Mid sidewalk sampling coarsened except steep `edge69283s1`/`edge116550s1` to keep curb smooth (curb_wavy=0).
- Hard gates: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, sacred_THA=6/6, 304 native trees.


## Cycle 8 update (2026-12-20)
- All 6 GLBs 2.111-2.147 MiB (<= 2.15 MiB target); roof_slate 384 px in cw/mid/south/ce/east (west stays 256 px); secondary cobble/brick/concrete 160 px + granite 320 px in west/cw/mid/south.
- center_e: grounded rail-end mast at `(6444.5,-7481.0)` -> 5.6 m bracket span `(6442.1,-7482.4)` + 18.3 m span `(6453.2,-7483.8)` to mast `(6462.0,-7486.5)`.
- Hub: `_add_ticket_cabinet` at plat0 st 4 non-track edge `(6322.36,-7543.91)` (anthracite body, burgundy cap, screen/tactile/coin-slot strips, collision box `ticket_cabinet`).
- Nordstadtpark: waste bin `(6118,-7936)` beside fountain; east-exit NORDSTADTPARK totem `(6240,-7900)` yaw 56.4; path lamp `(6118,-7932)`; trees south 40->42 with pits at `(6516,-8108)`/`(6542,-8116)` (total native trees 306, entries 312).
- Water: `FountainWaterDE` exported as alphaMode=BLEND (0.12,0.42,0.56, alpha 0.62) via MatBank.get wrapper + `_ensure_fountain_water_mat`; dark `plinth_dark_de` basin floor 0.24 m under water.
- Street life: west 4th parked car at `(6065.8,-7651.9)` -> 28 cars total.
- Hard gates: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, sacred_THA=6/6, 0 baked trees, SOF0 only.


## Cycle 9 update (2026-12-20)
- All 6 GLBs 2.119-2.148 MiB (<= 2.15 MiB target); `granite_de` restored to 384 px in west/south (plus ce/east); `center_w` roof_clay 224 + granite 320; `mid` compacted grass 256 / GrassSunlitDE 224 / roof_clay 224 / concrete 320 / granite 256 / plaster 320 / brick 128.
- center_e: removed single stub mast; added twin-post lattice gantry `_add_catenary_portal(sc, 6444.5,-7481.0, 6448.0,-7492.0, beam_h=8.15, contact_drop=1.62)`, posts added to `_span_anc` -> 5.6 m stub + 11.5 m gantry span `(6446.2,-7486.5)` + 18.3 m span `(6453.2,-7483.8)` to `(6462,-7486.5)`.
- Hub: `_add_ticket_cabinet` adds burgundy overhanging rain visor (1.58-1.66), anthracite under-lip (1.66-1.69), double-sided blue `NVV` header plate (`sign_texts['nvv']` = (14,68,152)/(250,250,250)).
- Nordstadtpark: `_add_fountain` adds bronze spout arm + drip tip + valve knob + jet collar (`BronzeSpoutDE` (0.42,0.28,0.12) rough 0.35 metallic 0.85); east bench at `(6234.0,-7900.0)` yaw 326.3 (mid bench slice `[:9]`, 9 placed); 312 entries / 306 native trees.
- Hard gates: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, sacred_THA=6/6, 0 baked trees, FountainWaterDE BLEND, SOF0 only.


## Cycle 10 update (2026-12-20)
- All 6 GLBs 2.126-2.145 MiB (<= 2.15 MiB target); granite 384 px and roof_slate 384 px now in ALL 6 GLBs (roof_clay 384 west/east, 224 cw). Trims: west/cw cobble 96 / brick 96 / plinth 160; mid grass 192 / GrassSunlitDE 192 / brick 96 / concrete_conc 128 / cobble 128 / plinth 192.
- center_e: gantry beam_h set to 7.98 to match portal beam world Y (171.84 m); `_add_facade_bracket` cantilevered 5.0 m twin-chord truss arm on b_069 north facade `(6447.33,-7502.18)` normal `(-0.41,0.91)` -> tip `(6452.37,-7497.62)` added to `_span_anc` (cross-span wires anchor to grounded bracket/post pairs).
- Hub: `_add_ticket_cabinet` now builds 4-sided sloped burgundy hood (1.58-1.74 m) + anthracite cap, proud blue NVV header plate, and 192 px `_make_nvv_roundel_tex` roundels on both side panels (collision height 1.74 m).
- Nordstadtpark: `_add_park_totem` 3rd instance at north trail exit `(6099.0,-7899.0)` yaw 62.0; `_add_fountain_plaque` (TRINKBRUNNEN blue board 0.62 m, 1.08 m tall) at `(6122.0,-7938.0)` yaw 56.0.
- Street: `DATA["bikes"]["east"]` +2 racks `(6542.5,-7711.5,90,157.738)` and `(6533.5,-7690.5,90,157.898)` -> 23 bike racks (east 6), 28 cars, 34 tree pits, 306 native trees (312 entries).
- Hard gates: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, sacred_THA=6/6, 0 baked trees, FountainWaterDE BLEND, SOF0 only.


## Cycle 11 update (2026-12-20)
- All 6 GLBs 2.127-2.145 MiB (strict `max_mib=2.15` enforced in `build_and_verify`); granite 384 px & roof_slate 384 px in ALL 6 GLBs; mid grass restored to **256 px** (`grass 256`, `GrassSunlitDE 256`) funded by shared-4-vertex lawn terrain patches in `_add_lawn_conform` (~62 KiB saved over 971 patches) + trims (mid plaster 256, paving 288, clay 192, cobble 112, brick 96, concrete_conc 96, plinth 160, concrete_block 288).
- center_e: facade wall bracket gains 4 galvanized anchor bolts + diagonal `_emit_rod` guy wire from high wall anchor (y~174.3) to upper arm chord (0.62*arm_len) with anthracite clevis block.
- Hub: `_add_ticket_cabinet` adds low granite base step (0.74x0.60 rim, top +0.035), raised anthracite bezel around GalvSteel plate, dark coin-return recess + GalvSteel instruction strip; collision 0.76x0.62 h1.76.
- Nordstadtpark: bench slice fixed so east-exit full bench `(6234,-7900)` yaw 320.1 base 162.975 is placed alongside core 9 (mid total 11 benches incl compact `_add_park_bench_lite` north-trail bench at `(6108.5,-7909.5)` yaw 100.0 base 165.024); new north-trail lamp `(6093.5,-7901.0)` (mid lamps 13).
- Street: east curb linden + Baumscheibe at `(6540.94,-7708.17)` -> east 39 trees / 6 pits, sector 307 native trees (313 entries), 35 tree pits, 23 bike racks, 28 cars.
- Hard gates: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, 0 baked trees, FountainWaterDE BLEND, SOF0 only.


## Cycle 12 update (2026-12-20)
- All 6 GLBs 2.112-2.146 MiB (strict 2.15 MiB cap); granite 384 & roof_slate 384 in ALL 6 GLBs, mid grass 256, mid roof_clay restored to 224 px. Mid trims: plaster 224, paving 256, cobble 96, brick 80, concrete_layers 144, plinth 144 -> ~39 KiB headroom in mid.
- center_e: `_add_facade_bracket` guy wire gains mid-span anthracite turnbuckle sleeve (0.42 m, r0.050) + 2 galvanized end collars (r0.068).
- Hub: `_add_ticket_cabinet` adds double-sided `NVV KONTAKTLOS` 384x72 decal + schematic Liniennetz/platform map board (StuccoTrimDE backing, NVVBlueDE header/route bars, TactilePavingDE vertical, RedSteelDE/GalvSteelDE ticks) on side panels; new solid mat `NVVBlueDE`.
- Nordstadtpark: 7th flower bed `(6101.0,-7902.5)` r0.85 base 164.86; `_add_rockery_block` places 6 rough-stone boulder/cap blocks along uphill edge of north path 7 (offset 1.48 m); mid benches 11, lamps 13, totems 3, plaque 1, rockery 6, flower beds 7.
- East: 3rd hex concrete planter with shrub placed `(6555.5,-7700.4)` (base 157.73) -> east hex planters 3.
- Hard gates: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, 0 baked trees, FountainWaterDE BLEND, SOF0 only.


## Cycle 13 update (2026-12-20)
- All 6 GLBs 2.120-2.145 MiB (strict 2.15 MiB cap); granite 384 & roof_slate 384 in ALL 6 GLBs; mid plaster restored 256, paving 288, brick 96 with clay 224 & grass 256 (mid 2.120 MiB, ~31 KiB headroom). center_w plaster/paving trimmed to 320 to fund the map texture (cw 2.144 MiB).
- Hub: `_make_nvv_liniennetz_tex` (176x235 baseline SOF0 JPEG) labelled `NVV LINIENNETZ` board with route badges 1/4/5/6/7, `Erzbergerstr.` station box and footer mapped to both cabinet side panels below the NVV roundel.
- Nordstadtpark: `_add_small_boulder` adds 3 varied off-path rough boulders at `(6104.0,-7898.5)`, `(6100.0,-7905.5)`, `(6096.5,-7906.0)` alongside the 6 rockery blocks; 7 flower beds, 11 benches, 13 lamps, 3 totems, 1 plaque.
- East: 2nd curb linden + Baumscheibe pit at `(6535.33,-7695.12)` -> east 40 trees / 7 pits; sector 308 native trees (314 entries), 36 pits, 23 bike racks, 28 cars, 3 hex planters.
- Hard gates: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, 0 baked trees, FountainWaterDE BLEND, SOF0 only.


## Cycle 14 update (2026-12-20)
- All 6 GLBs 2.126-2.145 MiB (strict 2.15 MiB cap); granite 384 & roof_slate 384 in ALL 6 GLBs; mid plaster 256 / paving 288 / brick 96 / clay 224 / grass 256 (mid 2.126 MiB, ~24 KiB headroom); center_w cobble/brick 80 px + plinth 144 (cw 2.144 MiB).
- Hub: `_add_ticket_cabinet` adds 4 anthracite bezel rails + 4 galvanized corner fastener plates framing the labelled `NVV LINIENNETZ` side map on both panels.
- Nordstadtpark: `_add_rockery_slab` adds 4 flat embedded rough slabs at `(6090.0,-7904.5)`, `(6102.5,-7905.0)`, `(6095.5,-7898.5)`, `(6091.5,-7907.5)` alongside 6 rockery blocks + 3 boulders; 7 flower beds, 11 benches, 13 lamps, 3 totems, 1 plaque.
- East: 8th `Baumscheibe` pit at existing oak `(6558.71,-7640.06)` -> east 40 trees / 8 pits, sector 37 pits, 308 native trees (314 entries), 23 bike racks, 28 cars, 3 hex planters.
- Hard gates: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, 0 baked trees, FountainWaterDE BLEND, SOF0 only.
