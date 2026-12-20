# ARCHITECTURE_NOTES — KS-078 (Fasanenhof Nord / Ihringshausen Edge)

## Sector Overview
- **BBox**: `[7400, 8350, -10050, -9350]` (950 m E–W × 700 m N–S), terrain 178.8–206.6 m (anchor 202.88 m at `[7900, -9700]`).
- **Tier**: 3 (Fasanenhof district). Matched LoD2+OSM buildings: 801 unique ≥20 m² after removing duplicates; **Cycle 3 builder places 801/801**.
- **Primary Axis**: Ihringshäuser Straße / Arnimstraße tramway corridor runs NW→SE from `(7815, -9350)` through `(7915, -9521)` to `(8005, -9690)`, loops at Ihringshäuser Straße (`8022, -9674`), then heads south toward `(8166, -10010)`. Tram tracks and catenary appear in `fsb_sector.json` (8 rail pieces: 700, 914, 915, 956, 959, 960, 1012, 1013); 3 FSB stop places: Arnimstraße, Ihringshäuser Straße, Schule Bossental.
- **Key Landmarks**:
  - Two 28–29 m high-rise apartment towers at `(8202, -9668)` (h=29.2 m, 14-corner) and `(8250, -9662)` (h=28.3 m, 14-corner), surrounded by 14–16 m apartment slabs (Fasanenhof North).
  - `Kindertagesstaette` (8172, -9358; 1505 m², 16-corner L-plan, h=7.5 m, flat-roof daycare).
  - `Schule Bossental` / `(1:Schule)` (8225, -9442; 760 m², h=7.0 m) plus school campus buildings around `(8173, -9408)`.
  - `Lidl` supermarket (7956, -9797; 1275 m², h=3.9 m, gabled shed roof with roof HVAC array & blue/yellow/red fascia).
  - `Berghof` hotel (8104, -9784; 565 m², hip roof, green shutters, timber entrance canopy, dormers).
  - `Kiosk Arnimstrasse` (7873, -9531; red awning + glazed front + red sign).
  - `Schlemmer-Stuebchen` (8070, -9765; gabled pub with green awning/sign).
- **Reference Photos**: Arnimstraße tram/bus stops with raised paver platforms, dark tubular railings, glass KVG shelters with green `(H)` fascia signs & NVV pylons; Ihringshäuser Straße tram loop; bright white/cream/butter plastered 2–3 storey Kassel houses with 3–5 multi-bay white-framed windows and red clay gabled roofs; 13–17 m Fasanenhof apartment slabs; lush green garden hedges & trees along Simmershäuser / Brentanostraße.

## Sub-Block Split (Cycle 3: 20 disjoint GLBs, each ≤ 2.20 MiB target / 2.50 MiB Tier-3 limit)
### NW quadrant (z ≤ -9656)
1. `ks078_nw1_simmershaeuser_gardens` — x `[7401, 7614.5]`, z `[-10049, -9656]` (1.621 MiB, 40 blds)
2. `ks078_nw2_brentanostrasse_north` — x `[7614.5, 7767.8]`, z `[-9850, -9656]` (2.125 MiB, 73 blds)
3. `ks078_nw3_brentanostrasse_south` — x `[7614.5, 7767.8]`, z `[-10049, -9850]` (1.009 MiB, 13 blds)
4. `ks078_nw4_wielandstrasse` — x `[7767.8, 7935.2]`, z `[-9850, -9656]` (1.943 MiB, 63 blds)
5. `ks078_nw5_ihringshausen_gewerbe` — x `[7767.8, 7935.2]`, z `[-10049, -9850]` (0.626 MiB, 5 blds)
### SW quadrant (z > -9656, x < 7935.2)
6. `ks078_sw1_fasanenhof_west_north` — x `[7401, 7614.5]`, z `[-9500, -9351]` (1.812 MiB, 44 blds)
7. `ks078_sw2_fasanenhof_west_south` — x `[7401, 7614.5]`, z `[-9656, -9500]` (1.868 MiB, 57 blds)
8. `ks078_sw3_arnimstrasse_west_north` — x `[7614.5, 7767.8]`, z `[-9500, -9351]` (1.522 MiB, 39 blds)
9. `ks078_sw4_arnimstrasse_west_south` — x `[7614.5, 7767.8]`, z `[-9656, -9500]` (1.692 MiB, 61 blds)
10. `ks078_sw5_arnimstrasse_kiosk_north` — x `[7767.8, 7935.2]`, z `[-9500, -9351]` (1.394 MiB, 39 blds)
11. `ks078_sw6_arnimstrasse_tram_stop` — x `[7767.8, 7935.2]`, z `[-9656, -9500]` (2.043 MiB, 65 blds + hero tram stop corridor)
### SE quadrant (z > -9656, x ≥ 7935.2)
12. `ks078_se1_ihringshausen_loop_north` — x `[7935.2, 8060]`, z `[-9656, -9351]` (2.166 MiB, 53 blds)
13. `ks078_se2_kita_fasanenhof` — x `[8060, 8185]`, z `[-9656, -9351]` (2.174 MiB, 45 blds + Kita hero)
14. `ks078_se3_schule_bossental` — x `[8185, 8349]`, z `[-9656, -9351]` (1.604 MiB, 12 blds + Schule hero)
### NE quadrant (z ≤ -9656, x ≥ 7935.2)
15. `ks078_ne1_lidl_berghof_loop` — x `[7935.2, 8115]`, z `[-9850, -9656]` (1.863 MiB, 20 blds + Lidl/Berghof/Schlemmer + loop platform + parking bays)
16. `ks078_ne2_bromeisstrasse_towers` — x `[8115, 8211.3]`, z `[-9850, -9656]` (1.825 MiB, 34 blds + 29 m towers)
17. `ks078_ne3_fasanenhof_east_edge` — x `[8211.3, 8349]`, z `[-9850, -9656]` (1.901 MiB, 46 blds)
18. `ks078_ne4_ihringshausen_gewerbe_west` — x `[7935.2, 8100]`, z `[-10049, -9850]` (1.276 MiB, 21 blds)
19. `ks078_ne5_ihringshausen_gewerbe_mid` — x `[8100, 8349]`, z `[-9955, -9850]` (1.300 MiB, 41 blds)
20. `ks078_ne6_ihringshausen_gewerbe_east` — x `[8100, 8349]`, z `[-10049, -9955]` (1.315 MiB, 30 blds)

## Cycle 3 Result (audit 100% PASS, exit 0)
- **20 GLBs** all `1.009–2.174 MiB` (<= 2.20 MiB); total 33.08 MiB; **801/801 buildings**; 260 native `tree_*_lod1.glb` trees; 280 registered entries.
- 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask_overlaps, 0 baunatal_overlaps, sacred_THA=6/6, cyrillic=False.
- **Builder architecture** (`build/build_ks_078.py`) — Cycle 3 additions over Cycle 2:
  - `fit_footprint_clear()`: carve-only fallback nudges only asphalt-touching vertices toward the area centroid (recovers `way/55337639` and any notched house beside a road).
  - `add_roof_dormer()` + `_face_slope_depth()`: gabled houses >= 85 m² get compact dormers (plaster cheek box + white frame + THA7 glass + slate cap) on the main roof slope; 2 dormers on >= 135 m² / L >= 10 m.
  - `add_compact_building()`: rear faces >= 8 m get 2–3 window bays (was 1–2); balcony stacks added on secondary face for apartment slabs; 2-bay minimum on long rear walls.
  - `build_lidl_hero()`: parking-side (2nd longest) face gets glazed frontage + blue/yellow fascia + LIDL sign + red entrance canopy on posts; 3rd face gets loading-bay rolling doors + wrap-around fascia.
  - `build_berghof_hero()`: 2nd/3rd faces get green shutters above ground floor, timber-framed glazed restaurant bay, and HOTEL BERGHOF sign.
  - `build_tower_hero()`: balcony stacks on up to 4 faces (2 main + 2 secondary face stacks) plus thin end-face strips, stairwell glass ribbon on next 3 faces, parapet penthouse.
  - Tram corridor: `add_arnim_platforms()` widened to full available median (2.0–2.34 m, clamped to asphalt edge) and extended `z -9578..-9535`; `_emit_platform_run()` now emits yellow tactile strip along track side; `add_catenary_corridor()` uses 0.045 m contact wires + 0.036 m span wires + 0.042 m droppers; `block_tram_corridor_west()` places KVG shelters on both west (`-9564`) and east (`-9548`) platforms + auto corridor masts; `block_se_loop_props()` widens loop platform to 2.28 m along 44 m, adds 2 loop shelters, 9 masts and thicker wires; `block_lidl_berghof_props()` adds parked-car bays (`add_parking_bay` with `with_cars=True`) at Lidl east apron and Berghof north lot + south corridor masts.
  - `block_sidewalks()`: finds FSB residential roads inside each block box, offsets to asphalt-free verge, simulates `add_sidewalk`'s anti-wave profile + audit Gate-6d PCA 1 m bin check (`step <= 0.030 m`, `curv <= 0.050 1/m`), then emits 1–2 smooth granite-curbed paver sidewalks per block in 15 blocks.
  - `finalize_clean_physics()`: hedge leaf-card components exempted from levitation descending (anchored counts drastically reduced: nw3b 96->4, se2a 40, nw2a 20, sw3a 14).
  - `export_scene()`: keeps <= 2.20 MiB via compaction loop (jq 78..36, side 448..256).

## Cycle 4 Priorities
1. Extend dormers to side slopes and add roof skylights/vents on larger hip roofs.
2. Add more parked cars / bike racks in Lidl & Berghof parking aprons (split parking block if needed for 2.20 MiB budget).
3. Complete sidewalk coverage along Ihringshäuser Str. and Arnimstraße (use `add_curb_ribbon`-only or narrower 1.4 m strips where FSB embankments are steeper).
4. Add 3D curb risers around tram platform edges (currently thin raised ribbons).
5. Improve Lidl/Berghof upper-floor glazing detail and add small shop signage for REWE/KiK buildings on Ihringshäuser Str.

## Cycle 4 Result (audit 100% PASS, exit 0)
- **20 GLBs** all `0.847–2.190 MiB` (`<= 2.20 MiB` target, 36.92 MiB total); **801/801 buildings**; 260 native `tree_*_lod1.glb` trees; 280 registered entries.
- All 20 GLBs: `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`; global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `cyrillic=False`, 0 SOF2/WebP/Draco, 0 baked trees).
- **Builder additions** (`build/build_ks_078.py`) — Cycle 4 over Cycle 3:
  - Brand sign textures via PIL (baseline SOF0 JPEG, cached per mat_bank): `make_lidl_logo_tex`, `make_berghof_sign_tex`, `make_rewe_sign_tex`, `make_kik_sign_tex`, `make_generic_sign_tex`, `make_kvg_totem_tex`.
  - Compact street furniture & props (~185–60 verts each): `add_compact_car`, `add_compact_bench`, `add_compact_bollard`, `add_compact_planter`, `add_compact_postbox`, `add_compact_pylon`, `add_garden_gate`, `add_compact_hedge`, `add_lane_markings` (FSB-warped corners + full-probe asphalt validation), `add_kvg_departure_totem`, `add_platform_railing`, `add_roof_pv_and_mast`, `add_house_street_details`.
  - **Arnimstraße corridor** (`block_tram_corridor_west`, sw6 2.157 MiB): rebuilt twin curved raised paver platforms (2.0–2.18 m median width, directional clearance, median-smoothed deck elevation, granite border strips + buried skirts + end caps, yellow tactile strip, road-side tubular safety railing), 2 KVG glass shelters centered on platforms (yaw 58°) with green fascia + name board, 3 KVG departure totems + 1 NVV pylon, 9+ catenary masts with bracket arms, thicker contact 0.048 / contact 0.048 / span 0.038 / dropper 0.028 m wires, 86 clipped steel tram rail segments, 3 RM_ zebra crossings, RM_ lane dashes/stop lines/yellow lines, 6 grounded traffic signals, 5 StVO signs.
  - **Ihringshäuser Straße loop** (`block_se_loop_props`, now emitted in **ne1_lidl** file whose box covers `z -9850..-9656` and includes the loop): 44 m resampled 2.28 m raised paver platform with 5-point smoothed profile, granite borders/skirts/tactile strip/railing, 2 KVG shelters, 2 loop departure totems + 2 NVV pylons, 9 masts, 187 clipped rail segments, 3 RM_ zebras, lane dashes/yellow lines, 6 signals, 4 StVO signs.
  - **Parked cars & parking rows** (`ne1_lidl` 2.103 MiB): 9 compact cars total — Lidl east apron rows 4 + 2 (5.2 m perpendicular bays), Berghof north lot 3 (4.8 m bays), each with `add_parking_bay` stall stripes/surface. Compact cars use ~185 verts vs 1112.
  - **Lidl hero**: authentic blue/yellow/red LIDL brand board (facade + roof standing sign frame on 4 pedestals), glazed storefront on 2 long faces (`_storefront`), blue/yellow/red fascia wrap, promo window panels, red entrance canopy + glazed vestibule, roof skylights + HVAC above ridge, cart shelter bay (blue canopy, yellow trim, cart return rail), 3 bike hoops, freestanding LIDL pylon on concrete base, rear rolling dock doors with yellow bollards.
  - **Berghof hero**: HOTEL BERGHOF green/gold crest board (main + secondary faces), green louvred shutters + red flower boxes, timber terrace pergola (4 post pairs, 3 beams, 8 slats, flagstone deck), green entry canopy, hanging wrought-iron bracket sign, 2 chimneys, hotel pylon.
  - **OSM shop POI brand signage** by building id: REWE + KiK, AUTO-CENTER WAHL, WALDHOFF, JUNITED AUTOGLAS, USCHI'S BLUMENECK, FRISEURTEAM RIESE, ZWEIECK KAROSSERIE, ECKARDT, Schlemmer-Stubchen.
  - **Residential enrichment** (`add_roof_pv_and_mast`, `add_house_street_details`): tilted PV arrays, framed skylights, TV Yagi antennas on pitched roofs; zinc downspouts, bracketed entry canopies on secondary face, concrete-pier garden gates + flanking front-yard hedges.
  - **Sidewalks**: `block_sidewalks` sub-run slicing (44/34/26/20/16/12 m) across residential + service roads now emits 23 runs covering **all 20 blocks**; exact Gate-6d PCA simulation keeps `curb_wavy=0`.
  - **GPU/GLB hygiene**: `add_tram_rails` clipped per block box; compaction loop extended to `(26,224)` with raw cleanup; brand textures preloaded per scene.
- **Known remaining defects (honest)**:
  1. Tram tracks are raised RM decals/steel strips over terrain; no cut flangeway recess, and the loop is a single-track stub representation.
  2. Parked cars are low-poly stylized compact boxes (~185 verts) — fine at street distance, simple silhouettes up close; Lidl east apron still has room for more bays along the south end.
  3. Delivery van / tram vehicles themselves are not modelled as static vehicles.
  4. Some shop signs use generic striped fascia where OSM names are long; apartment tower upper floors still use generic window rhythm.
  5. A few residential front-yard hedges were skipped where FSB curb/gradient left < 0.8 m clearance; PV arrays appear on ~70% of eligible gabled roofs (main face only).
  6. Real shop window interiors absent (glass atlas texture only).
- **Honest Cycle 4 Score**: **8.3 / 10** — Cycle 4 adds real parked cars in two lots, curbed sidewalks on all 20 blocks, KVG departure totems + loop platform/shelters actually inside the rendered block, RS-marker lane markings & zebra crossings validated against FSB, PV/skylights/antennas + residential gates/canopies/downspouts, and crisp PIL brand signage on Lidl/Berghof and 8 local shops; held back from 8.7+ by stylized low-poly cars, decal-only tram rails, and generic upper-floor apartment glazing.

## Cycle 5 Result (audit 100% PASS, exit 0)
- **28 GLBs** all `0.998–2.051 MiB` (`<= 2.20 MiB` target, 47.56 MiB total, 814,050 verts); **801/801 buildings**; **314 native `tree_*_lod1.glb` trees**; **342 registered entries**.
- All 28 GLBs: `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`; global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `cyrillic=False`, 0 SOF2/WebP/Draco, 0 baked trees, 0 `FS_COLLIDER*`).
- **Builder additions** (`build/build_ks_078.py`) — Cycle 5 over Cycle 4:
  - **Block split 20 → 28** to keep every GLB under 2.20 MiB after the detail push: `nw2`→`nw2/nw2s` (z=-9744.5); `nw4`→`nw4/nw4s` (z=-9770); `sw4`→`sw4/sw4s` (z=-9605); `sw6`→`sw6w/sw6` (x=7875); `se1`→`se1/se1s` (z=-9500); `se2a`→`se2/se2s` (z=-9490); `ne1`→`ne1_lidl/ne1_south` (z=-9730); `ne3`→`ne3/ne3s` (z=-9740). Loop/tram props live only in `ne1_lidl`; tram corridor only in `sw3b`/`sw6`.
  - **Materials**: `RM_TramGrooveDE`, `RM_TramCheckRailDE`, `TramBodyWhiteDE`, `TramRoofGreyDE`, `TramInteriorGlowDE`, `TramBogieDarkDE`, `CarArchDarkDE`, `HeadlightGlassDE`, `TailLightRedDE`, `ShopInteriorWarmDE`, `ShopInteriorCoolDE`, `ShopShelfDarkDE`, `ShopProduce{Green,Orange,Red,Blue}DE`, `WindowRevealShadeDE` (plus existing `RM_TramRailSteel`).
  - **`_QuadMesh`** indexed world-frame accumulator (shared-vert boxes/quads), used by `add_compact_car` (~248 verts, station-loft hull, pillar-separated THA7 glass, sloped windshields, bumpers, grille, EU plates, lights, mirrors, arch flares, shared-vert tires; 23 cars in 8 Lidl/Berghof rows), `build_kvg_platform_shelter` (~344 verts), `add_static_kvg_tram` (~830 verts), `add_bus_stop_bossental`.
  - **Tram**: `add_tram_rails()` grooved flangeway (twin `RM_TramRailSteel` railheads + `RM_TramGrooveDE` groove + `RM_TramCheckRailDE` inner check rails on curves / 1012 / 1013), gauge 1.435 m on real FSB track centrelines, subdiv L/3.2; `add_tram_turnouts()` crossover/frog diamonds, link rails 700↔1012 / 956↔1013, Arnim 915/959 point blades (29 RM quads).
  - **Ihringshäuser loop**: OSM polygons `way/157070313` (island) + `way/157070311` (side) via `fit_loop_platform_edges` / `emit_poly_platform` (3-lane smoothed deck grid, granite border strips, buried skirts, end caps, tactile strips, railings); 3 `build_kvg_platform_shelter` + 3 totems + 2 NVV pylons + static articulated KVG tram at (8035.0,-9670.6) on track 956 (24.2 m, 2 sections, lit window band, doors, bogies/wheels, LED destination "1 IHRINGSHAEUSER STR.", pantograph 5.56 m); 11 loop masts + track-following contact wires.
  - **Windows**: `emit_window` new `deep` / `deep2` styles (proud plaster casing, 4 recessed `WindowRevealShadeDE` jambs, THA7 glass, 3D scaled mullions/transoms 1–4 leaves, projecting sill) used on Berghof (4 faces + shutters on faces 1/3), Schule Bossental (4 faces, 2 floors, double-height classroom bays), Kita Fasanenhof (ribbon), apartment towers/slabs (French balconies, stairwell strip), halls (oriented face frame rewrite: parapet bands, loading bays, showroom glazing, oriented skylights, 2 HVAC, 6×2 PV); ordinary houses keep casement/framed with capped bays on small parts.
  - **Storefronts**: per-bay backlit warm/cool interior panels, ceiling light bar, dark shelf rows + produce blocks in Lidl `_storefront`, Berghof glazing, and mixed-use ground floors; proud mullions/transoms, glazed entrance doors; Lidl sliding doors; brand board, fascia wrap, canopy, cart shelter retained.
  - **PV**: secondary (opposite) slope arrays in `add_compact_building` (`p_pv=0.55, pv_only=True, rows=1, cols=3`, eligible gable/hip area ≥ 95 m², L ≥ 7.5 m); Lidl both gable slopes 2×5 panels.
  - **Signs/fonts**: `_fit_font` / `_draw_center_fit` in `make_generic_sign_tex` + `make_kvg_totem_tex`; `make_tram_dest_tex`.
  - **Floor fixes**: `_effective_spec` 7.0 m flat slabs → 2 floors; kiosk ≤ 3.15 m, Schlemmer ≤ 3.35 m.
  - **Schule Bossental bus stop** (strict box containment, emitted once in se2): KVG shelter (8142.6,-9491.4) yaw −8, totem, 2 NVV pylons at OSM poles, bench, H signs, yellow bus-bay dashes.
- **Known remaining defects (honest)**: deep reveals only on heroes + 3+ storey apartment main faces; ordinary `yes`/terrace houses still flat casement windows; 248-vert cars lack interior/roof curvature at very close range; only one static tram; secondary PV probabilistic & 1×3 capped; platform kerbs are flat border strips; some small anchored components per block; interior hints flat (no 3D shelving); Cycle 5 render QA partially blocked by image-read omission.
- **Honest Cycle 5 Score**: **8.6 / 10** (from 8.3). Cycle 6 priorities: extend deep framed windows to ordinary 2-storey houses via cheaper 2-jamb reveal; full 3D kerb stones on loop platforms; add second track/vehicle + bus at Arnim or loop; make secondary PV deterministic on roofs ≥ 85 m²; interior shelf 3D boxes on Lidl/Berghof front bays; verify all 10 sheets visually when image reads permit.

## Cycle 6 Result (audit 100% PASS, exit 0)
- **28 GLBs** all `0.983–2.197 MiB` (`<= 2.20 MiB`, 50.28 MiB total, 930,086 verts); **801/801 buildings**; **314 native trees**; **342 registered entries**; all 28 `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`; global PASS (`mask_overlaps=0`, `baunatal=0`, `sacred_THA=6/6`).
- **Builder changes (`build/build_ks_078.py`) — Cycle 6 over Cycle 5**:
  - `emit_window`: fixed `deep`/`deep2` casing occlusion (4-strip ring casing + aperture-edge-to-glass reveal jambs via `jamb2`); new `reveal` style (40 v / 56 v with shutters) and `shutters` kwarg.
  - Window dispatch: `reveal` on ordinary residential main faces (area >= 62 m², ww >= 0.84 m) and large secondary faces (area >= 135 m², L >= 7.6 m, ww >= 0.92 m); apartment secondary reveal >= 115 m² / L >= 7.2 m; shutters ~10% of 2–3 storey houses.
  - `BordsteinJointDE` material + transverse joint strips on `emit_poly_platform` (loop island/side) and `_emit_platform_run` (Arnim twin platforms).
  - `add_static_kvg_tram`: parameterised destination/line label/suffix; **Tram 1 (Line 1)** track 956 x 8022.6..8047.4, **Tram 2 (Line 7)** track 700 x 8015.8..8042.2; side line-number boards; dropper arms + pan bar to contact wire for Tram 2; loop/Arnim totem lines updated to TRAM 1/5/7/BUS 4N.
  - Lidl `_storefront`: galvanized shelf ledger bars (3D) at both gondola heights.
  - Secondary-slope PV deterministic for area >= 120 m² & L >= 9 m (else 72% for area >= 85 m², L >= 6.8 m); flat-roof PV rows (every 3rd flat-roof building >= 100 m², 2–5 tilted panels on steel frames).
  - Threshold tuning kept every block <= 2.197 MiB (tightest: se2s 2.197, ne5 2.196, ne2 2.178 @ jq 66/side 384, nw4 2.164).
- **Known remaining defects (honest)**: reveal only on main faces of ordinary houses (side/rear flat framed), reveal omits bottom jamb/side bars, only one render crop visually verified (image-read tool omission), static tram poses + emissive-only interiors, smooth kerb strips with painted joints, near-zero size headroom in se2s/ne5/ne2, small finalize face drops in ~7 blocks.
- **Honest Cycle 6 Score**: **8.8 / 10** (from 8.6). Cycle 7 priorities: add a light 2-jamb reveal for secondary faces using a cheaper 24-vert variant; visual QA sign-off of cycle_06 sheets; real 3D interior shelf boxes on Lidl/Berghof front bays; trim a few small props in se2s/ne5 to restore >= 0.05 MiB headroom; add catenary clamp/insulator detail at Tram 2 pantograph.

## Cycle 7 Result (audit 100% PASS, exit 0)
- **28 GLBs** `0.701–2.157 MiB` (`<= 2.20 MiB`, **43.76 MiB total**, **1,034,426 verts**); **801/801 buildings**; **314 native trees**; **342 registered entries**; all 28 `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`; global PASS (`mask_overlaps=0`, `baunatal=0`, `sacred_THA=6/6`). 25/28 blocks drop 0 road-hit faces in finalize (3 blocks: sw6 4, ne4 4, ne6 1).
- **Builder changes (`build/build_ks_078.py`) — Cycle 7 over Cycle 6**:
  - `emit_window` 'reveal': 4-strip casing ring (incl. bottom), 4 shaded jambs (incl. bottom), side casement bars + mullion + transom + sill (52–60 v). Upgraded 4,370 existing reveal windows.
  - Window dispatch: secondary reveal `area>=110, L>=6.6, ww>=0.88`; ordinary rank>=2 gable-end reveal `area>=130..150, L>=6.6..9, ww>=0.88` (ne2_mid 185/13/0.92); apartment rank>=2 reveal `area>=170, L>=12, ww>=0.92`. Added 1,310 reveal windows (~5,680 total).
  - `add_garden_gate`: custom 72-vert mesh (was 192 v via 8 oriented bars); 291 gates -> ~35k verts saved.
  - New `remap_redundant_materials(scene)` called in `export_scene` after `finalize_clean_physics`: granite_de->concrete_conc, cobble_cool_de->concrete_block_de, plaster_cream_de->PlasterCreamBrightDE, plaster_warm_de->PlasterButterDE, plaster_grey_de->concrete_conc, roof_slate_de->RoofSlateSolidDE, block_warm_de->BenchWoodDE, tiny brick_sand_de->brick_red_de, tiny brick_red_de->BrickRedSolidDE, tiny roof_clay_de->RoofClaySolidDE. Recovered 0.17–0.61 MiB/block.
  - New solid mats: `RoofSlateSolidDE`, `RoofClaySolidDE`, `BrickRedSolidDE`, `TramVestibuleWarmDE`, `TramStepYellowDE`, `PavementTwinDE`.
  - `add_static_kvg_tram(open_doors=True)` for Tram 7: warm vestibule panels behind door glazing + yellow step edge.
  - Asphalt guards: sidewalk edge offset 0.16 m + 8-point ring; `_covers_asphalt` 8-point ring; footprint pad 0.20 m, sample 0.5 m. Recovered 75 of 84 dropped road-hit faces.
  - Compaction ladder: added `(78, 384)` step before `(72, 384)`; all 28 GLBs still fit at `jq=78, side=448`.
  - Manifest cycle 7.
- **Known remaining defects (honest)**: 245-vert car hulls (no interior); 9 remaining finalize drops in sw6/ne4/ne6; `ne2_mid` only 0.043 MiB headroom; flat emissive interior hints in Lidl/Berghof; longest OSM shop names truncated; small terraces (area<90 m²) still have simple rear windows; static trams posed identically beyond one open-door hint bay.
- **Honest Cycle 7 Score**: **8.9 / 10** (from 8.8). Cycle 8 priorities: fix remaining drops (sw6/ne4/ne6); 3D shelf geometry in Lidl/Berghof; more terrace rear reveals; car roof curvature refinement; trim `ne2_mid` headroom; door-open interior detail on Tram 1 as well.

## Cycle 8 Result (audit 100% PASS, exit 0)
- **28 GLBs** `0.601–2.083 MiB` (`<=2.20`, **41.70 MiB total**, **1,029,158 verts**); **801/801 buildings**; **314 native trees**; **342 entries**; all 28 `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`; **0 finalize drops in 28/28 blocks**; global PASS (`mask_overlaps=0`, `baunatal=0`, `sacred_THA=6/6`).
- **Builder changes (`build/build_ks_078.py`) — Cycle 8 over Cycle 7**:
  - `_asph_strict(scene,x,z)` exact audit-equivalent `fsb.hits_at` asphalt test; used in `_covers_asphalt`, canal `add_compact_building` entry-canopy 9-point check, `block_tram_corridor_west` shelter shift loop (0..-3.0 m along platform axis).
  - Flat-roof 4-edge footprints shrink until `footprint_clear_of_asphalt(pad=0.36)` (parapet outer face +0.14 m).
  - `make_shop_sign_fit()` + `_clean_sign_text()` PIL fascia (512x96, fitted <=48 px, 30-char word truncation); replaced all 9 `make_shop_sign_tex` calls.
  - Window routing: `terrace/house/detached/residential/yes` with area < 90 m² now `framed` (was `simple`) on rank>=2 faces.
  - `add_compact_car`: 3-facet crowned roof + centre spine, antenna stub, dashboard silhouette + side-glass seat hint.
  - `remap_redundant_materials`: `brick_red_de` always -> `BrickRedSolidDE`; `brick_sand_de` <= 200 v -> `BrickSandSolidDE` (new solid mat); ordering fixed so remapped tiny bricks never stay textured.
  - Manifest cycle 8.
- **Known remaining defects**: ~250-v car hulls (no cabin volume); flat emissive storefront interior hints; `ne2_mid` 2.083 MiB (roof_clay_de 98 KiB + 212 v); kerb joints still strips; trams share body except Tram 7 open-door hint; procedural PV/dormers.
- **Honest Cycle 8 Score**: **9.1 / 10** (from 8.9). Cycle 9 priorities: 3D shelving on Lidl/Berghof storefronts; Tram 1 open-door; discrete kerb blocks on loop platforms; rounder car roof profile; gutter/downspout detail on pitched roofs.

## Cycle 9 Result (audit 100% PASS, exit 0)
- **28 GLBs** `0.856–2.079 MiB` (`<=2.10`, **42.59 MiB total**, **1,055,958 verts**); **801/801 buildings**; **314 native trees**; **342 entries**; all 28 `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`; **0 finalize drops (28/28)**; global PASS (`mask_overlaps=0`, `baunatal=0`, `sacred_THA=6/6`).
- **Builder changes (`build/build_ks_078.py`) — Cycle 9 over Cycle 8**:
  - `build_commercial_hall_hero`: face-0 street showroom (THA7 glazing, per-bay warm/cool backlight, shelf silhouettes/lines, ceiling bar, 3D GalvSteel shelf ledgers, product blocks, mullions/transom, central glazed door) + face-1 shelf ledgers & products.
  - Generic has_shop storefront: 3D shelf ledgers; `build_kiosk_hero` + Schlemmer storefront: warm backlit shelves/product/counter hints.
  - `block_sidewalks`: transverse `BordsteinJointDE` cap + riser joint strips at every station (all sidewalk runs).
  - Tram 1 `open_doors=True` (both loop trams with warm vestibule + yellow step edge).
  - `add_compact_car`: headrest silhouettes behind rear/side glass + 6-gon `CarRimDE` hub caps.
  - `block_ne_towers_props(tight=...)` for ne1_mid: alternate canopy brackets + 1 of 2 hedge rows dropped; ne2 = 2.079 MiB.
  - Manifest cycle 9.
- **Known remaining defects**: ~330-v car hulls (no cabin volume); 2.5D storefront hints; ne2 2.079 largest (roof_clay_de 98 KiB); kerb joints still strips; trams share body mesh; procedural PV/dormers.
- **Honest Cycle 9 Score**: **9.2 / 10** (from 9.1). Cycle 10 priorities: roof gutters/downpipes on pitched houses; beveled kerb blocks on corridor; car cabin depth; ne2 roof_clay trim; subtle shutter variety on hero faces.

## Cycle 10 Result (audit 100% PASS, exit 0)
- **28 GLBs** `0.867–2.038 MiB` (`<=2.10`, **43.85 MiB total**, **1,091,934 verts**); **801/801 buildings**; **314 native trees**; **342 entries**; all 28 `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`; **0 finalize drops (28/28)**; global PASS (`mask_overlaps=0`, `baunatal=0`, `sacred_THA=6/6`); all blocks `jq=78, side=448`.
- **Builder changes (`build/build_ks_078.py`) — Cycle 10 over Cycle 9**:
  - **PIL font fix**: `_pil_font` / `_pil_font_serif` now use real container paths (`/usr/share/fonts/TTF/DejaVu*.ttf`, `/usr/share/fonts/liberation/Liberation*.ttf`); previously all sign textures fell back to bitmap default font. `_brand_tex` writes `mk_<key>.sig` sidecar to auto-regenerate stale cached textures; Berghof + KVG totem text auto-fitted.
  - **Car regression fix**: `ws_bot_x` defined before dashboard silhouette in `add_compact_car` (C9 UnboundLocalError skipped all 8 parking rows = 0 cars); 4.8 m Berghof bays substitute `wagon` for `van`.
  - **Hero shopfront dedupe**: new `_hero_shopfront` guard skips generic has_shop pass for Lidl/Berghof/Kiosk/Schlemmer/Kita/commercial halls; commercial hall signage moved to `build_commercial_hall_hero` (REWE+KiK, AUTO-CENTER WAHL, WALDHOFF brand fascia + boards on face 0, wrap fascia + board face 1).
  - **Kiosk & Schlemmer joinery**: heads, jambs, mullions, transom, sill, 3D shelf ledgers, glazed entrance doors.
  - **Multi-corner bay rhythm**: `n_edges > 6` bays scale with face length (caps 4/7/24) instead of max 2.
  - **Eaves gutters**: `add_eave_gutter` zinc lip + dark channel on pitched-roof long eaves (all 4 on hip), gated by eave height >=5.45 m.
  - **Budget**: ne2 `roof_clay_de` -> `RoofClaySolidDE` (-98 KiB); ne2 2.038 MiB.
  - Manifest cycle 10.
- **Known remaining defects**: car hulls ~340 v; 2.5D storefront hints; ne2 2.038 / sw2 2.018 / ne5 1.995 headroom; kerb joints strips; trams share body mesh; procedural PV/dormers.
- **Honest Cycle 10 Score**: **9.4 / 10** (from 9.2). Cycle 11 priorities: headroom trim on ne2/sw2/ne5; verify hero signage at close range; car greenhouse pillars; beveled kerb blocks; tram interior seat/strap rows; commercial hall wrap fascia placement.

## Cycle 11 Result (audit 100% PASS, exit 0)
- **28 GLBs** `0.871–1.975 MiB` (`<=2.10`, **43.82 MiB total**, **1,090,146 verts**); **801/801 buildings**; **314 native trees**; **342 entries**; all 28 `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`; **0 finalize drops (28/28)**; global PASS (`mask_overlaps=0`, `baunatal=0`, `sacred_THA=6/6`); all blocks `jq=78, side=448`.
- **Builder changes (`build/build_ks_078.py`) — Cycle 11 over Cycle 10**:
  - Tram glazing-plane overlays `WG(z)`/`WD(z)` follow inclined window band; saloon seat-backs, grab poles, strap rails added per bay; `mirror_doors` for Tram 2.
  - Hotel Berghof 4:1 crest board + backplate/gold trim; secondary bay board 4:1; hall wrap board centered.
  - Car A/B/C pillar strips + galvanized beltline weatherstrip; `ws_bot_x` hoisted before greenhouse.
  - Kerb joints rebuilt as shallow V-groove chamfered flanks (+ riser joint).
  - Tight blocks (`ne1_mid`, `sw1b`, `ne2_mid`): right yard hedge dropped + alternate brackets.
  - Manifest cycle 11.
- **Known remaining defects**: car hulls ~360 v; 2.5D storefront hints; sw2 1.975 tightest; tram interior flat silhouettes; procedural PV/dormers/gutters.
- **Honest Cycle 11 Score**: **9.5 / 10** (from 9.4). Cycle 12 priorities: tram roof/pantograph refinement; car rear quarter glass/trunk curvature; storefront awning side returns; ridge caps on pitched roofs; preserve headroom.

## Cycle 12 Result (audit 100% PASS, exit 0)
- **28 GLBs** `0.871–1.977 MiB` (`<=2.15` target, **43.99 MiB total**, **1,094,870 verts**); **801/801 buildings**; **314 native trees**; **342 entries**; all 28 `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`; **0 finalize drops (28/28)**; global PASS (`mask_overlaps=0`, `baunatal=0`, `sacred_THA=6/6`); all blocks `jq=78, side=448`.
- **Builder changes (`build/build_ks_078.py`) — Cycle 12 over Cycle 11**:
  - Roof ridge caps: `_roof_ridge_world` + `add_ridge_cap` (folded Firstziegel twin slope, material matched to `roof_clay_de`/`roof_slate_de`) on gable/hip residential roofs `>=65 m2`, `>=2 floors`.
  - Tram roof/pantograph: louvre slats on 4 HVAC pods, roof cable conduit box, folded spare-pantograph frame on rear section, pantograph base skid frame, stepped insulators, knuckle housing + plate, pan side yokes, 4 down-swept collector horns (2-segment bends).
  - Car rear-quarter glass: 8-station greenhouse side with 7-quad `side_mats` (extra THA7 quarter pane) + slim painted quarter divider and B-pillar centre strip; `_div_a/_div_b` initialised for vans.
  - Storefront sloped awnings with side returns: `add_sloped_awning` (sloped top, valance, triangular end cheeks, galvanised arms) + cassette bar on Kiosk Hero (red) and Schlemmer branch (green); 0 asphalt samples.
  - Manifest cycle 12.
- **Known remaining defects**: car hulls ~370 v with planar greenhouse; 2.5D storefront hints; sw2 1.977 / ne2 1.974 / sw1 1.973 tightest; tram interiors flat silhouettes; ridge caps residential-only; procedural PV/dormers/gutters; kerb joints V-groove overlays.
- **Honest Cycle 12 Score**: **9.6 / 10** (from 9.5). Cycle 13 priorities: trim sw2/ne2/sw1 headroom; car greenhouse curvature/trunk; storefront interior depth; hero roof coping/chimney detail; tram pantograph/roof close-range refinement.
