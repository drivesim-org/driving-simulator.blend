# KS-015 — Friedrich-Ebert-Straße / Vorderer Westen & Goethestern

**Cycle 1 Architecture Notes** (Tier 1 Hero, district Vorderer Westen, Kassel)
**World bbox:** `[4950, 5600, -7480, -6840]` · **Anchor:** `[5530, -6975]` · **Terrain:** 174.3–207.7 m (FSB live surface)

## 1. District character (from refs/aerial_dop20.jpg, street_refs/commons_08–10.jpg and DOP20 crops)
- **Friedrich-Ebert-Straße** is the vibrant Gründerzeit tram boulevard running west–east across the north half of the sector (z ≈ -7060 at x 4950 rising to z ≈ -6965 at x 5600; double track embedded in asphalt with catenary masts, NVV stops, continuous ground-floor shops/cafés, tree-lined sidewalks).
- **Goethestern** at world `(5305.6, -7010.9)` is a radial star junction where Friedrich-Ebert-Straße, Goethestraße (from SW), Annastraße (running south) and footways meet. Buildings are set back from the asphalt star, leaving broad corner sidewalks/aprons for street furniture, signs, trees and café spill-out.
- **Goethestraße** (west arm) curves SW–NE from (4950,-6906) through (5100,-6906) to Goethestern; mixed 4–5F Gründerzeit residential/commercial blocks with café (Café Fuchs at 5093,-6884), kiosk/retail pavilions and courtyard infill.
- **Annastraße** runs south from Goethestern at x ≈ 5312–5330; tram platforms with shelters sit at (5392,-6996) and (5394,-7005) on the Friedrich-Ebert boulevard just east of the star; Parkstraße crosses at z ≈ -7090; Kölnische Straße crosses at z ≈ -7202..-7277.
- **Building stock:** ~546 unique footprints (LoD2 + OSM), mostly 3–5F plaster/sandstone/brick Gründerzeit perimeter blocks with pitched clay/slate roofs, gables, dormers, balconies and shopfronts; newer 25–37 m towers/hotel-school-office slabs on the west, north-west (Fraunhofer IEE, Westendturm 37 m at 5447,-6876) and south-east; a large flat-roof DB/ver.di office block at Kölnische Str 81 (5 600 m², 13.2 m, `relation/2890556`); schools at (5413,-7187) and (5457,-7132); church complex Ev.-Freik. Gemeinde Kassel-West (4964,-7081, 21.8 m) plus Logenhaus (5098,-6973); large retail/office block `way/121562190` (PENNY/Amplifon, 5524,-7001).

## 2. Key hero landmarks modeled in Cycle 1
| Landmark | Location (world XZ) | Treatment |
|---|---|---|
| **Goethestern radial hub** | (5305.6, -7010.9) | Bespoke granite compass/star medallion pavement on the SW corner apron (5291,-7022), radial accent paving bands, grounded "GOETHESTERN" street monolith, StVO sign cluster, bollards, linden trees, benches, planters |
| **Friedrich-Ebert boulevard tram corridor** | x 4950–5600, z ≈ -7060..-6965 | Embedded steel tram rails (FSB `tram_rails` active lines, `RM_TramRailSteelDE` flush decals at +0.020 m on asphalt), catenary masts + contact wires, smooth granite curbs + paver sidewalks, RM zebra crossings, lamps, NVV pylons, hedges |
| **ver.di Gewerkschaftshaus / DB office** | Kölnische Str 81, `relation/2890556` (5536,-7171) | Real cleaned polygon, 4F flat roof with parapet & HVAC, ribbon windows, glazed main entrance, "GEWERKSCHAFTSHAUS" + "ver.di" + "DB" signage, forecourt trees/benches |
| **PENNY / Amplifon retail block** | `way/121562190` (5524,-7001) | Real cleaned polygon, flat roof, large glazed shopfront band with PENNY + AMPLIFON signs, parking apron, roof HVAC |
| **Ev.-Freik. Gemeinde Kassel-West church** | `Building_DEHE06180000tliX` (4964,-7081) | Bespoke gabled nave + belfry tower (21.8 m), arched dark glazing, plaster/stone trim, Schwälmer Brotladen shopfront, quiet forecourt |
| **Café Lange pavilion & terrace** | (5265,-7035) / `xocD` (5274,-7043) | Stepped kiosk/café pavilion with "CAFE LANGE" + "STEY" signs, burgundy awning, 6 outdoor tables/chairs, 3 cream parasols |
| **Logenhaus** | `way/39522343` (5098,-6973) | Stone historic hall with tall arched windows, hip roof, cornice |
| **Westendturm / Fraunhofer IEE / tall offices** | (5447,-6876), (5005,-6872) | Modern 9–11F flat-roof towers with ribbon glazing, balconies, rooftop plant |

## 3. Sub-block GLB plan (5 disjoint mask rectangles partitioning sector bbox, ≤ 3.45 MiB each)
1. `ks015_friedrich_ebert_goethestern` — NW/north-mid: x 4950.25..5225, z -7095..-6840.25 (Goethestraße west, Fraunhofer IEE, Logenhaus, church, Café Fuchs; ~97 blds + tram/catenary/Goethestern-park hero).
2. `ks015_goethestern_annastrasse` — N-centre: x 5225..5425, z -7095..-6840.25 (Goethestern star, Café Lange terrace, west Friedrich-Ebert frontage, tall north towers; ~61 blds + NVV Annastraße stop + rails/crossings/curbs).
3. `ks015_penny_westend_ost` — NE: x 5425..5599.75, z -7095..-6840.25 (PENNY/Amplifon, Westendturm, schools, east F-E frontage; ~68 blds + PENNY forecourt).
4. `ks015_suedwest_parkstrasse` — SW: x 4950.25..5245, z -7479.75..-7095 (Parkstraße, AWO, south Gründerzeit quarter; ~181 blds + trees/hedges/lamps).
5. `ks015_gewerkschaftshaus_koelnische` — SE: x 5245..5599.75, z -7479.75..-7095 (ver.di Gewerkschaftshaus, schools, Kölnische Straße, Altes Sudhaus; ~139 blds + GV forecourt).

*(Exact split constants tuned in builder so each group ≈ balanced; masks share edges → zero overlap area.)*

## 4. Materials & assets
- Period palettes from mapkit Poly Haven sets (`plaster_cream_de`, `plaster_warm_de`, `plaster_grey_de`, `brick_red_de`, `brick_sand_de`, `stone_wall_de`, `roof_clay_de`, `roof_slate_de`, `granite_de`, `concrete_block_de`).
- Custom solids: `SandstoneTrimDE`, `TimberDarkDE`, `AwningRed/Green/Blue/CreamDE`, `CanvasCreamDE`, `WireDarkDE`, `CatenaryWireDE`, `SlateMansardDE`, `TactileYellowDE`, `KvgBlueDE`, `KvgYellowDE`, `RM_ZebraStripeDE`, `RM_TramRailSteelDE`, `RM_WhiteStripeDE`, `FS_DRIVABLE_TramCobbleBed`, `RoofDarkMembraneDE`, `CompassBrassDE`.
- Sign textures via `mat_bank.make_shop_sign_tex` (baseline SOF0 JPEG, ASCII only): CAFE LANGE, PENNY, AMPLIFON, GEWERKSCHAFTSHAUS, ver.di, DB, BROTLADEN, CAFE FUCHS, etc.
- All building geometry: 4-sided/perimeter mapkit shells + low-tri quad windows (`THA7WindowAtlasDE` + `WhiteFrameDE`/`DarkMetalFrameDE` frames/sills), shopfronts with fascia signs and awnings, balcony stacks on street faces, chimneys/HVAC; 4 facades detailed everywhere. Roof shapes gable/hip/flat per LoD2 with slate/clay; polygon heroes flat with parapet.
- Native trees only (`scene.add_tree` -> `tree_*_lod1.glb` manifest entries, no baked geometry), ≥7 m spacing and ≥7 m from neighbouring sector trees.
- Physics safety finalizer renames `WhiteStripeDE` to `RM_WhiteStripeDE`, prunes any asphalt-intruding opaque faces, trims colliders.

---

## 5. Cycle 2 Architecture Update (6 sub-block split + hero craft upgrades)

**Sub-block GLB plan (final, 6 disjoint mask rectangles):**
Cuts: `X1 = 5180.0`, `X2 = 5410.0`, `ZCUT = -7120.0`; sector bbox `[4950, 5600, -7480, -6840]`.
1. `ks015_nw_goethe_west` — x 4950.25..5180, z -7120..-6840.25 — 3.224 MiB, 76,403 verts, 15 trees (church complex, Logenhaus, Café Fuchs, Querallee raised platform, west F-E tram).
2. `ks015_goethestern_hero` — x 5180..5410, z -7120..-6840.25 — 3.389 MiB, 82,371 verts, 15 trees (Goethestern star + NE island, Café Lange pavilion + 12 tables, 14 bespoke corners, twin Annastraße tram platforms, 7 catenary masts).
3. `ks015_ne_east_penny` — x 5410..5599.75, z -7120..-6840.25 — 2.716 MiB, 45,595 verts, 13 trees (PENNY/Amplifon polygon, Westendturm, recovered footprints, east F-E corridor).
4. `ks015_sw_parkstrasse` — x 4950.25..5180, z -7479.75..-7120 — 2.994 MiB, 53,706 verts, 15 trees (Parkstraße sloped curbs/sidewalks, Gründerzeit blocks).
5. `ks015_s_central` — x 5180..5410, z -7479.75..-7120 — 2.914 MiB, 51,379 verts, 13 trees (Kölnische Straße curbs, school, south quarter).
6. `ks015_se_gewerkschaft` — x 5410..5599.75, z -7479.75..-7120 — 2.216 MiB, 30,217 verts, 13 trees (ver.di Gewerkschaftshaus/DB polygon, Kölnische east curbs).

**New helpers in `build/build_ks_015.py`:**
- `_emit_recessed_window`: 3-slope reveal + inset glass + projecting stone sill + mullion (6 quads/win, used on 9 Goethestern hero corners).
- `_add_oriel_erker`: corbelled Gründerzeit oriel — 3-sided casement glazing, corner ribs, spandrels, copper/slate pyramid cap.
- `_add_dormer_row`: 1–2 roof dormers (Gaupe) on the primary roof slope with window + pyramid cap.
- `_drape_ring` / `_drape_ray` / `_drape_arc`: terrain-draped concentric paving, radial rays and fan arcs (follow FSB `ground_y`).
- `_add_tram_platform`: raised 0.20 m tram stop slab with granite rim, paver top, `TactileYellowDE` strips, white safety line, buried curb risers and collision box.
- `_add_rm_cycle_band`: brick-red `RM_CycleRedBandDE` cycle crossing (+0.020 m) with white edge dashes, loop-safe physics.
- `_try_horiz_sidewalk` + `_horiz_asph_edge_z`: sloped E-W street edge tracing for Parkstraße / Kölnische Straße linear curb+sidewalk ribbons.
- `_recover_footprint` + `RECOVER_OVERRIDES`: recovers 6 asphalt-straddling footprints with verified clear-wing boxes (xoaa, xo8K garages; way/37288777, 186355502, 186355505, 1357797095).
- `GOETHESTERN_CORNER_OPT`: 14 hand-tuned bespoke hero corner building configs (Erker, wrap shops, pitched roofs, signs).

**Materials added:** `RM_CycleRedBandDE`, `WarmLitWindowDE`, `PavingCreamDE`; existing `TactileYellowDE`, `CompassBrassDE`, `DarkGraniteDE`, `VerdigrisCopperDE`, `SlateMansardDE` reused extensively.
**Sign textures:** cap raised to 12/GLB with per-scene dedup cache; 65+ OSM shop names mapped.
**Build log facts:** 0 skipped footprints; 20 catenary masts; 12 café table sets; 84 cumulative native trees registered (`ks015_tree_001..084`).


---

## 6. Cycle 3 Architecture Update (8 sub-block split + Parkstraße 43 bespoke hero)

**Sub-block GLB plan (final, 8 strictly disjoint mask rectangles, 118 entries incl. 110 native trees):**
Cuts: `X_N1 = 5120`, `X_N2 = 5235`, `X_S2 = 5260`, `X2 = 5410`, `ZCUT = -7132`; sector bbox `[4950, 5600, -7480, -6840]`.
1. `ks015_nw_goethe_west` — x 4950.25..5120, z -7132..-6840.25 — 3.441 MiB, 94,951 v, 14 trees (church, Logenhaus, Café Fuchs, Querallee platform, west F-E tram).
2. `ks015_querallee_parkstrasse43` — x 5120..5235, z -7132..-6840.25 — 2.943 MiB, 79,161 v, 17 trees (bespoke Parkstraße 43 hero, Parkstraße north frontage, 7 parked cars, Querallee corridor).
3. `ks015_goethestern_hero` — x 5235..5410, z -7132..-6840.25 — 3.427 MiB, 94,135 v, 15 trees (Goethestern star + NE island, Café Lange pavilion + 12 tables, 14 bespoke corners, twin Annastraße platforms).
4. `ks015_ne_east_penny` — x 5410..5599.75, z -7132..-6840.25 — 2.698 MiB, 73,151 v, 13 trees (PENNY/Amplifon, Westendturm, east F-E corridor).
5. `ks015_sw_parkstrasse` — x 4950.25..5120, z -7479.75..-7132 — 2.790 MiB, 75,417 v, 14 trees (Parkstraße & Kölnische sloped curbs/sidewalks).
6. `ks015_s_central` — x 5120..5260, z -7479.75..-7132 — 2.411 MiB, 64,606 v, 13 trees (Parkstraße/Kölnische central quarter).
7. `ks015_s_east_koelnische` — x 5260..5410, z -7479.75..-7132 — 2.167 MiB, 57,318 v, 13 trees (Kölnische Straße east & school quarter).
8. `ks015_se_gewerkschaft` — x 5410..5599.75, z -7479.75..-7132 — 1.911 MiB, 48,810 v, 12 trees (ver.di Gewerkschaftshaus/DB polygon + forecourt plaza).

**New helpers / structures in `build/build_ks_015.py` (Cycle 3):**
- `_prepare_opt_tex_cache`: sector-local 256 px Poly Haven + downscaled alpha PNG texture cache (`build/tex_cache_opt`), freeing ~0.8–0.9 MiB image bytes per GLB.
- `_add_parkstrasse43_hero`: bespoke 4F+mansard Gründerzeit corner house (`Building_DEHE06180000xoij`) with octagonal slate-cupola turret, carved gable, stacked loggias/iron balconies, recessed windows, sandstone courses, front-yard hedge + fence.
- `_add_tram_platform` upgrades: sloped end ramps + tactile bands, granite wedge skirts, reflective edge lines, `STEIG 1`/`STEIG 2` number plates.
- `_add_ticket_machine`: KVG/NVV ticket vending machine (cabinet, warm screen, keypad, `FAHRKARTEN` header) — implemented, to be placed in Cycle 4.
- `_add_parked_car_safe`, `_add_parkstrasse_streetscape`: verified clear-kerb parked cars, linden/oak trees, lamps, benches, bollards, StVO signs, front-yard hedges along Parkstraße.
- `_add_gewerkschaft_forecourt`: pale-granite apron, steel entrance canopy, green/red flagpoles, benches, planters, bollard row, lamps, `ver.di` pylon.
- `_add_cafe_pavilion` upgrades: timber corner pilasters, dark slate parapet band, timber hedge planter borders, A-frame street menu board.
- `_ensure_shop_atlas` / `_shop_atlas_uv`: 4×5 (20-cell) crisp baseline SOF0 JPEG German shop/transit sign atlas (`FRISEUR`..`BACKSHOP`, `STEIG 1/2/Q`, `FAHRKARTEN`).
- `CORRIDOR_BUILDING_OPT`: 20 hand-tuned Parkstraße/Kölnische/modern-tower building overrides (plaster palette, roof shape/material, sandstone trim, corner shops).
- `DUP_SKIP_IDS`: 17 exact-duplicate LoD2 footprints skipped to eliminate Z-fighting.

**Build log facts:** 0 skipped footprints; 110 cumulative native trees (`ks015_tree_001..110`); 26 catenary masts; 12 café table sets; 8 parked cars; 0 audit errors / 0 warnings.


---

## 7. Cycle 4 Architecture Update (camera truth fix, Parkstraße 43 front-and-center, Goethestern stepped plaza, ticket machines, awnings, budget rebalance)

**Sub-block GLB plan (8 strictly disjoint mask rectangles, 133 entries incl. 125 native trees):**
Revised cuts: `X_N1 = 5100.0` (was 5120), `X_N2 = 5235.0`, `X2N = 5365.0` (north, was 5410), `X_S1 = 5120.0`, `X_S2 = 5215.0` (was 5260), `X2E = 5385.0` (south, was 5410), `ZCUT = -7132.0`.
1. `ks015_nw_goethe_west` — x 4950.25..5100, z -7132..-6840.25 — **3.286 MiB**, 87,773 v (43,648 tris), 14 trees.
2. `ks015_querallee_parkstrasse43` — x 5100..5235, z -7132..-6840.25 — **2.785 MiB**, 74,289 v (37,142 tris), 17 trees (Parkstraße 43 hero + 45/41/39/37/35).
3. `ks015_goethestern_hero` — x 5235..5365, z -7132..-6840.25 — **3.332 MiB**, 89,361 v (44,276 tris), 23 trees.
4. `ks015_ne_east_penny` — x 5365..5599.75, z -7132..-6840.25 — **3.082 MiB**, 84,473 v (42,038 tris), 13 trees.
5. `ks015_sw_parkstrasse` — x 4950.25..5120, z -7479.75..-7132 — **2.813 MiB**, 76,171 v (37,938 tris), 20 trees.
6. `ks015_s_central` — x 5120..5215, z -7479.75..-7132 — **1.657 MiB**, 41,643 v (20,736 tris), 13 trees.
7. `ks015_s_east_koelnische` — x 5215..5385, z -7479.75..-7132 — **2.797 MiB**, 76,076 v (37,882 tris), 13 trees (+ 5 Stolpersteine).
8. `ks015_se_gewerkschaft` — x 5385..5599.75, z -7479.75..-7132 — **2.011 MiB**, 51,792 v (25,722 tris), 12 trees.
All ≤ 3.45 MiB; audit 0 errors/0 warnings; 0 road_hits / 0 levitation / 0 wheel_sink / 0 curb_wavy / 0 mask_overlaps / 0 Baunatal / sacred THA 6/6 / 0 Cyrillic / tree_close_outside=0.

**Reference camera truth (`refs/sv_camera_truth.json`, manual override `manual_cycle4_landmark_framing`):**
- `commons_09` (Parkstraße 43): wx 5187.45, wz -7141.74, heading **234.0°** (was 78.22° toward_sector_center), pitch +2.0, vfov 55, eye 2.0.
- `commons_10` (Parkstraße 34): wx 5172.88, wz -7131.63, heading **329.8°** (was 74.48°), pitch +2.0, vfov 55.
- `commons_08` (Annastraße 11): 5332.65, -7201.85, heading 234.02°, pitch +2.0.
- `commons_01..07` (Stolpersteine): low close-ups (eye 1.6–1.8, pitch -30..-35°, vfov 36–44°) aimed at the Annastraße 11 sidewalk plaques.
Precedent: KS-013 manual camera override. Backup at `/tmp/sv_camera_truth_ks015_cycle3_backup.json`.

**New helpers / changes in `build/build_ks_015.py` (Cycle 4):**
- `_drape_step_ring(...)`: terrain-draped raised terrace ring with vertical stone riser (0.19 m / 0.09 m) + optional buried skirt; used for the SW star (r 6.42→6.86→7.14 m) and NE island (r 4.15→4.36→4.48 m) stepped granite aprons.
- `_add_sloped_awning(...)`: real projecting sloped striped fabric shop awning (1.15–1.25 m projection, hanging valance stripes), verified clear of live GM_ASPHALT.
- `_add_ticket_machine(...)` now CALLED on Annastraße P1/P2 + Querallee platforms (KVG-blue header, screen, keypad, FAHRKARTEN atlas cell).
- `_add_stolpersteine(...)`: five flush brass memorial cobbles in the Annastraße 11 sidewalk (s_east block).
- `KS015_CAM_KEEPOUT` + `_in_camera_keepout`: keeps native trees/benches out of calibrated street-view sightlines.
- `_fit_footprint`: exact cleaned 4-corner polygon fallback when the oriented rect isn't asphalt-clear (fixes Parkstraße 41/28/24/22 parallelogram footprints).
- `_make_building`: `modern` no longer triggered by `h_total >= 21` when the LoD2 roof is pitched (fixes Parkstraße 45 and other tall Gründerzeit apartments).
- `_add_linear_curb_walk`: guard rejects spans whose linear grade sits >0.55 m above true ground (eliminates mis-traced floating curb ribbons across junctions).
- `_add_parkstrasse_streetscape`: all kerbside/sidewalk cars REMOVED; only verified OFF-STREET OSM-lot / PENNY-forecourt cars remain; Parkstraße trees curated clear of P43/P34 sightlines.
- `_near_placed_car`: benches/planters/lamps skip spots within ~3.2 m of a placed car.
- `tools/kassel_sector_helpers.py`: added 3 Cycle-4 close-up diagnostic cameras for `KS-015` (`diag_goethestern_star_close`, `diag_annastrasse_platform_tvm`, `diag_querallee_platform_tvm`).

**Build log facts:** 125 native trees (49 linden, 40 oak, 36 birch), 0 close pairs; 5 Stolpersteine; ticket machines on all 3 platforms; 0 skipped footprints; 100% audit PASS.


---

## 8. Cycle 5 Architecture Update (shadow-side brightness, Goethestern basalt/brass/seat blocks, Parkstrasse 43 craft, awnings, towers, sidewalks, cars & stall stripes)

**Sub-block GLB plan (8 strictly disjoint masks, 141 entries incl. 133 native trees):**
Cuts revised: `X_N1 = 5096.0` (moves `way/39522343`/`way/1358616962` into querallee_hero), `X_N2 = 5248.0` (moves `Building_DEHE06180000xobL`, `way/51783112`? etc. into goethestern_hero to relieve it), `X2 = 5365.0`, `X_S1 = 5120.0`, `X_S2 = 5215.0`, `X2E = 5385.0`, `ZCUT = -7132.0`. `GOETHESTERN_CORNER_OPT` now honored in `goethestern_hero`, `ne_east_penny`, `querallee_hero`.
1. `ks015_nw_goethe_west` — **3.260 MiB**, 87,021 v (43,274 tris), 14 trees.
2. `ks015_querallee_parkstrasse43` — **3.298 MiB**, 88,786 v (44,404 tris), 19 trees.
3. `ks015_goethestern_hero` — **3.296 MiB**, 88,256 v (43,646 tris), 26 trees.
4. `ks015_ne_east_penny` — **3.295 MiB**, 89,967 v (44,740 tris), 14 trees.
5. `ks015_sw_parkstrasse` — **2.844 MiB**, 76,939 v (38,322 tris), 20 trees.
6. `ks015_s_central` — **1.667 MiB**, 41,835 v (20,832 tris), 13 trees.
7. `ks015_s_east_koelnische` — **2.848 MiB**, 77,484 v (38,586 tris), 14 trees (+ 5 Stolpersteine).
8. `ks015_se_gewerkschaft` — **2.079 MiB**, 53,683 v (26,672 tris), 12 trees.
All <= 3.35 MiB (parent cap; audit max 3.45); total 141 registered entries = 8 GLBs + 133 native trees (14/19/26/14/20/13/14/12); audit 0 errors/0 warnings; 0 road_hits / 0 levitation / 0 wheel_sink / 0 curb_wavy / 0 mask_overlaps / 0 Baunatal / sacred THA 6/6 / 0 Cyrillic / tree_close_outside=0.

**New materials (Cycle 5):** `BrightCreamStuccoDE` (0.95,0.91,0.82), `WarmIvoryStuccoDE` (0.92,0.85,0.70), `BrightSashDE` (0.98,0.98,0.96, rough 0.40), `BlackBasaltDE` (0.030,0.032,0.042, rough 0.70, metal 0.05).

**New/changed helpers in `build/build_ks_015.py` (Cycle 5):**
- `_span_projection_clear(sc, fr, u0, u1, proj, pad)`: clearance check only along the actual awning span; `_add_sloped_awning` probes projection tiers (proj, 1.05, 0.88, 0.74) and shrinks drop to `0.36*proj`; one awning panel min; wrap-face second awning for shop corners.
- `frame_mat`: `BrightSashDE` for `hero_style or corridor or force_recess is True` periods; corridor palette maps cream/warm plaster to bright stuccoes.
- `is_modern_tower` flagship set (`way/711240676` Westendturm, `way/50915413` Fraunhofer IEE, `relation/2890556` ver.di/DB): thicker anodized mullions 0.075, twin intermediate mullions when ww>1.30 on primary/secondary faces, bright projecting ribbon sills (`BrightSashDE`), light bay piers (`WhiteTrimStuccoDE`), spandrel banding starting 0.06 below floor line. Roof plant: Westendturm penthouse + 3 HVAC louver banks + parapet coping + solar panel + 5.0 m mast + red beacon box; Fraunhofer twin solar arrays + 2 HVAC louver boxes + penthouse + coping; generic modern tower branch retained for other buildings. `_add_gewerkschaftshaus` builds `relation/2890556` through `_make_building`, which now auto-applies the `is_modern_tower` ribbon-glazing treatment for that id.
- `_add_parkstrasse43_hero`: hollow wrought-iron loggia balustrade (13 open slats @17 mm, bottom shoe rail, mid twist band, end scroll brackets, handrail), 3-tier scroll corbels (0.84/0.66/0.48 m projections), gable 5 cornice/string bands + scroll volutes + 2 framed attic windows with bright sash mullions + pediment cap; turret 7 belt courses incl. rusticated base drum 0.46 m; turret windows get stone lintel hoods + pediments; fence extends 20 posts (pad 0.12 beyond post 13) + stone terminal gate piers both ends; keeps one modest linden at west garden edge.
- `_add_goethestern_hero`: SW star: `BlackBasaltDE` ring 4.35..6.42 + 8 primary rays (hw 0.50->0.92) + 8 secondary (0.28->0.54) + outer fan arcs/rays black basalt; 16 brass rays widened (0.105->0.185, lift 0.134), inner points widened (0.155->0.052); 7 two-tier pale-granite/DarkGranite seat blocks at r=7.80 (tangent 1.95 m, 0.66 m high); NE island rings 3.00..4.15 & 0..1.42 and 8 rays in `BlackBasaltDE`, brass rays widened 0.095->0.170.
- `_add_stolpersteine`: cobble 0.155 m, bright `GoldFinialDE` face plate 0.132 m at gy+0.036 top, 4 dark micro-relief bars at gy+0.043.
- `_add_parkstrasse_streetscape`: off-street cars: nw 1 `(5006.4,-6914.9)`, querallee 2 `(5144.3,-7001.2)`/`(5150.6,-7004.9)`, goethe 2 `(5273.4,-6924.1)`/`(5268.0,-6927.0)`? (count printed goethe 2; third `(5270.7,-6921.3)` may be rejected by tree/car spacing), ne 3 `(5436.6,-7050.5)`/`(5448.2,-7054.2)`/`(5510.0,-7070.0)`; `stall_lines_by_block` emits RM_WhiteStripeDE decals (querallee 6 lines, ne 2 lines) as terrain-following quads at +0.032 m.
- Parkstrasse trees: querallee adds `(5215,-7128.2)`, `(5231,-7125.5)`, `(5143,-7148.8)`; goethe adds `(5279,-7118.9)`, `(5295,-7117.2)`, `(5310,-7115.1)`, `(5330,-7110.2)`, `(5344,-7110.3)`; ne adds `(5358,-7108.4)`; s_east adds `(5255,-7133.4)`, `(5271,-7132.2)`. No trees in the bbox x 5150..5205, z -7146..-7136 (camera foreground) — removed after first visual QA pass caught P45 occlusion.
- `block_hsidewalks`: 60+ short 14-16 m spans across all Parkstrasse/Koelnische blocks, each individually verified against live GM_ASPHALT (probe script `/tmp/c5_verify_h.py`).

**Build log facts (final run):** 133 native trees total (0 close pairs), 0 skipped footprints, off-street cars nw 1 / querallee 2 / goethe 2 / ne 3, stall lines querallee 6 / ne 2, 5 Stolpersteine, 100% audit PASS (0 errors / 0 warnings).

---

## 8) Cycle 6 — Parkstrasse 45 relief, roof-seated Gaupen, Parkstrasse shop awnings, NE seat ring, Stolperstein apron, tower ribbon banding

**Score 8.7/10 · 100% audit PASS (0 errors / 0 warnings) · 8 GLBs <= 3.328 MiB · 141 entries (133 native trees)**

### Builder changes (`build/build_ks_015.py`)
- **Materials:** added `EngravedBrassDE` (0.97,0.83,0.38, rough 0.24, metal 0.72, spec 0.55) for freshly engraved Stolperstein face plates.
- **`_add_gaupe_on_face` (fixed):** window + white surround + crossbars + sandstone sill now emitted on the dormer FRONT plane (`proj+0.014..0.036`, depth = box half-depth 0.5 -> placed at proj/2 box front) with projecting pediment triangle and cornice (previously the window sat at the wall plane, hidden inside the box).
- **`_add_dormer_row` (small roofs):** white surround + crossbars + sandstone sill on dormer front.
- **`_add_slope_dormer` (new):** Gaupen dormer set INTO a pitched roof slope: front face `inset` m behind the wall plane, box extending `depth` m uphill, slate cap pyramid flush with box head, projecting gable pediment + cornice, white-framed crossbar window + projecting sill on the front plane. Used by `cornice_hero` (Parkstrasse 45) with `inset=min(2.05, half_span*0.32)`, hip-zone restriction `u in [half_span*0.62+1.0, L - half_span*0.62 - 1.0]`; 2 front + 2 rear dormers (verified box y 210.61..212.53 vs hip roof slope 211.03..213.2).
- **`_make_building` new kwargs:** `park_shop` (forces has_shop, ray-marches outward 0.4..13 m per edge to live GM_ASPHALT, picks the nearest street-facing facade even when it is the short gable/staggered side, wraps a genuinely street-side corner, skips generic second-face wrap unless `force_corner_shop` or `nz*sgn >= 0.35`), `cornice_hero` (3-step projecting entablature y_top-0.68..-0.32, corner quoins at both ends, belt courses on floors 3-5, top-floor sill course, roof-seated Gaupen dormers).
- **Modern towers:** per-floor `SpandrelPanelDE` band moved out of the `for bi in range(bays)` loop (was duplicated `bays`x per face; emitted once at `bi == 0`); `is_modern_tower` towers now emit the full-width band on every face every floor (from floor 0) with `AnodizedMullionDE` shadow reveal under it, a `BrightSashDE` 0.09 m horizontal fin at band top, and a head fin above the windows; flagship primary/secondary faces also get a thicker projecting `BrightSashDE` sill rail + dark underside strip.
- **`_add_sloped_awning`:** refactored into `_pick_and_emit(u0, u1)`; tries full span first, then clear left/right half-spans (>= 4.4 m) so kerbside shopfronts receive awnings.
- **CORRIDOR_BUILDING_OPT:** `park_shop=True` added to all 16 Parkstrasse townhouses (45781981, xoe5, 45781983/84/85, xoin, 45741560, 37826060, 37043880, xnxe, 45935210, 46193487/88, xnx2, xnLN, 46193798); `xoin` gets `cornice_hero=True` and roof changed to `roof_slate_de` (hip).
- **`_add_goethestern_hero` NE island:** 4 outer two-tier seat blocks at r=5.55 m (k=0,3,4,5), placed after bollards; clash-tested against benches/planters/stele/obelisk/trees/bollards/signs with 5-point tangent clearance, flatness <= 0.24, `_point_rect_dist_ok(...,0.9)`.
- **`_add_stolpersteine`:** 0.165 m bronze cobble, `EngravedBrassDE` face plate 0.148 m, raised GoldFinialDE 4-strip bevel frame, 8-point DarkGraniteDE compass-star glyph (2 crossed strips, 0.108/0.084 m, 45 deg) + gilt centre boss; terrain-draped PaleGranitePavingDE paving apron 5314.6..5319.8 x -7190.6..-7188.8 (9.36 m2, 6x4 grid at +0.028 m) with DarkGraniteDE 0.12 m edge frame at +0.036 m (asphalt-clear verified).
- **`_add_parkstrasse_streetscape`:** NE off-street cars now 4 (`5448.2,-7054.2` sedan; `5510.0,-7070.0` sedan; new `5502.4,-6973.6` 90 sedan; new `5513.6,-6972.0` 90 wagon — dropped `5436.6,-7050.5`); NE stall lines 2 -> 12 (10 new verified lines in the PENNY north bay).
- **`block_hsidewalks["se_gewerkschaft"]`:** +6 far-east spans (side +1: 5394-5410, 5410-5426, 5504-5520, 5524-5540; side -1: 5398-5414, 5524-5540) and 4 span z-guesses shifted -0.10 m (s_east 5234/5312/5342, se_gewerkschaft 5480..5500 +1). All 64 spans verified (0 failures).
- **`block_green`:** `ne_east_penny` scattered benches 3 -> 2 to keep NE <= 3.35 MiB after adding 2 north-bay cars + 10 stall lines (final 3.3278 MiB).
- **`refs/sv_camera_truth.json` shots:** commons_01-04,06: start pos lat/lon unchanged, `headingDeg 313, pitchDeg -36, vfovDeg 36, eyeHeight 1.5` (headingSource `manual_cycle6_stolperstein_close`); commons_05 `298/-26/42/1.8`; commons_07 `262/-14/44/1.8`. Calibrated against engine eye height (engine cam groundY 196.00 at the lat/lon vs FSB 196.48) so all 5 stones project mid-frame clear of the first-person hand overlay.

### Final GLB sizes / verts / trees
| key | GLB | size MiB | verts | tris | trees |
|---|---|---|---|---|---|
| nw_goethe_west | ks015_nw_goethe_west | 3.2361 | 86,141 | 42,834 | 14 |
| querallee_hero | ks015_querallee_parkstrasse43 | 3.2621 | 87,758 | 43,880 | 20 |
| goethestern_hero | ks015_goethestern_hero | 3.2955 | 88,188 | 43,612 | 26 |
| ne_east_penny | ks015_ne_east_penny | 3.3278 | 90,955 | 45,242 | 14 |
| sw_parkstrasse | ks015_sw_parkstrasse | 2.8504 | 77,103 | 38,404 | 20 |
| s_central | ks015_s_central | 1.6670 | 41,787 | 20,808 | 13 |
| s_east | ks015_s_east_koelnische | 2.8548 | 77,740 | 38,714 | 14 |
| se_gewerkschaft | ks015_se_gewerkschaft | 2.1384 | 55,383 | 27,522 | 12 |

Total 141 entries (8 GLBs + 133 native trees); audit 0 errors/0 warnings; 0 road_hits / 0 levitation / 0 wheel_sink / 0 curb_wavy / 0 mask_overlaps / 0 Baunatal / sacred THA 6/6 / 0 Cyrillic / tree_close_outside=0.
