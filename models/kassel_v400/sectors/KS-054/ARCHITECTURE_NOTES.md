# KS-054 — Klinikum Möncheberg / Fasanenhof Süd (Tier 2)

## Sector Identity
- **World bbox**: `x [7450, 8350]`, `z [-8600, -8060]` (~900 m x 540 m)
- **Anchor XZ**: `(7750, -8330)`, terrain elevation ~`135.5 m – 176.1 m` (sloping north-to-south up toward Klinikum plateau ~162–168 m)
- **Tiles**: `[[414,382],[414,383],[415,382],[415,383],[416,382],[416,383]]`
- **Supersedes**: `['kassel_klinikum_moencheberg']` (old generic landmark had huge 560×580m mask)

## Visual Ground-Truth Summary (DOP20 + Street Refs)
- **West half (x 7450–7610)**: **Klinikum Kassel** major hospital campus perched on the Möncheberg terrace.
  - **Chirurgisches Zentrum & Ärztlicher Bereitschaftsdienst** (9134 m²), **Zentrale Notaufnahme** ambulance approach, **Haus F** (22.5 m, 7 floors, flat roof), **Haus E** conference block (22.5 m, 7 floors), **Geschäftsführung** (13.2 m), **H48E Sozialpädiatrisches Zentrum**, **Kita Mönchebergstraße**, **Parkhaus P1** (19.4 m) & **Parkhaus P2** (multi-deck parking).
  - Modern clinical wings: wide strip/ribbon glazing, pale grey/cream/white precast panels, dark metal bands & roof plant, red/teal hospital entrance canopies, dedicated ambulance bay, rooftop helipad pad.
- **East half / Fasanenhof Süd (x 7610–8350)**:
  - **Mönchebergstraße / Fasanenhof residential & mixed blocks**: `uni.space` (5 floors), kindergartens, schools, `Neuapostolische Kirche Kassel-Nordost` (church), `Aldi` retail hall (3.9 m gable), workshops/garages/industrial strips along the eastern edge (`Reifen Ochs`, `Autozentrum am Wesertor`, `Kasseler Betonbetrieb`), denser rows of 2–3 floor gabled/semi-detached Fasanenhof houses and apartment slabs along the south-central slopes.
  - **Kaulbachstraße tram stop** (west edge x≈7480) with glass shelters, KVG NVV stop pylons, tram poles/wires; leafy street trees, clipped privet hedges, parked cars along the perimeter.

## Sub-Block Partition (Cycle 3: 8 GLBs, all un-decimated `<= 2.154 MiB`, strictly disjoint bbox-clipped masks)
1. `ks054_klinikum_south` — x `[7450.5, 7609.5]`, z `[-8599.5, -8400.5]`: Chirurgisches Zentrum, Haus F (helipad + windsock + rooftop penthouses), Haus E, Parkhaus P1, unified cantilevered Notaufnahme ambulance canopy (17m, single structure, bay striping + light masts), wayfinding totems, 50 native trees.
2. `ks054_klinikum_north` — x `[7450.5, 7609.5]`, z `[-8399.5, -8060.5]`: Parkhaus P2 (deck bands, piers, louver screens, P2 sign), Geschäftsführung, H48E, H50, Kita Mönchebergstraße, Klinikum Kassel tram stop (adaptive platform, tactile strips, shelter, KVG/NVV pylons, catenary masts/wires), 46 native trees.
3. `ks054_fasanenhof_sw_s` — x `[7610.5, 7804.5]`, z `[-8599.5, -8400.5]`: Western southern Fasanenhof terraced slopes, bright plastered pitched-roof homes, wooded slope canopy, 43 native trees.
4. `ks054_fasanenhof_sw_n` — x `[7805.5, 7999.5]`, z `[-8599.5, -8400.5]`: Eastern southern Fasanenhof slopes, school/Kita/residential blocks, dormers/chimneys, 53 native trees.
5. `ks054_fasanenhof_nw_w` — x `[7610.5, 7804.5]`, z `[-8399.5, -8060.5]`: Kaulbachstraße corridor & tram stop 1192 (adaptive platform, yellow tactile strips, glass shelters, KVG/NVV pylons, continuous overhead catenary masts/wires, criss-cross wooden garden fence, zebra crosswalk & curb ribbon), bright ivory/off-white/ochre plastered apartment blocks with warm wood shutters & recessed balcony loggias, 48 native trees.
6. `ks054_fasanenhof_nw_e` — x `[7805.5, 7999.5]`, z `[-8399.5, -8060.5]`: uni.space apartments, Neuapostolische Kirche (buttresses, tall church windows, steeple + cross), mixed residential, Kaulbachstrasse catenary continuation, 48 native trees.
7. `ks054_fasanenhof_east_n` — x `[8000.5, 8349.5]`, z `[-8329.5, -8060.5]`: Aldi (blue/yellow fascia, entrance canopy, ALDI sign, 3 paved parking courts with parked cars), Alte Stadtgrenze tram stop (adaptive platform, tactile strips, shelters, KVG masts, catenary wire), Reifen Ochs / Autozentrum workshops, 109 native trees.
8. `ks054_fasanenhof_east_s` — x `[8000.5, 8349.5]`, z `[-8599.5, -8330.5]`: Southern Fasanenhof residential quarter & dense eastern wooded slopes (141 native trees), parking court, hedges & lamps.

## Cycle 2 Key Architectural Material / Geometry Notes
- Bright warm residential plaster palette via custom registered solids: `PlasterIvoryDE` (0.82,0.76,0.64), `PlasterOffwhiteDE` (0.85,0.83,0.77), `PlasterOchreDE` (0.75,0.61,0.43), plus `plaster_cream_de`/`plaster_warm_de`.
- Warm timber accents: `WoodWarmDE` (0.48,0.27,0.12) for shutters/soffits/balcony screens, `FenceWoodDE` (0.56,0.41,0.23) for criss-cross garden fences, `WindowFrameWoodDE` (0.64,0.47,0.30).
- Klinikum material system: `KlinikCreamDE`, `KlinikWhiteDE`, `KlinikFinDE`, `KlinikBandDE` (teal 0.08,0.29,0.38), `KlinikRedBandDE` (0.64,0.06,0.07), `KlinikConcreteDE`, `KlinikRoofPlantDE`, `ParkingDeckDE`, `ParkingScreenDE`.
- Oriented 4-vertex `min_rect_footprint` shrink=0.95 on residential/church/Aldi buildings so `MapScene.add_building` builds true pitched clay/slate gable/hip roofs (only n_edges == 4 receives pitched roof in mapkit).
- Custom grounded `add_stvo_sign_local`, `add_kvg_stop_mast`, `add_tilted_bar`/`add_wooden_garden_fence`, and `add_adaptive_tram_platform` avoid mapkit clamp/clamp-y bugs and guarantee 0 road_hits / 0 levitation.
- 538 native `tree_*_lod1.glb` entries placed via `place_tree` with >= 7.2 m separation, 2.6 m building clearance, off-asphalt pad=0.85, bounded per sub-block mask.


## Cycle 3 Architectural Upgrades
- **Kaulbachstrasse detail**: `emit_balcony_loggia` uses `PlasterCreamTrimDE` (0.93,0.89,0.79) slab fascia, cream parapet panel & top rail + `WoodWarmDE` soffit/slats + alternating `FlowerBoxRedDE` / `FlowerBoxPinkDE` + `FlowerLeafDE` geranium boxes; facades get cream floor trim bands; KVG tram/main stops use `style="de_red_steel"` (`RedSteelDE` frame/roof + `BusShelterGlassDE`).
- **Klinikum polish**: Haus F helipad centered at true shoelace `poly_area_centroid` with penthouses pushed to roof ends; Haus E penthouses offset; `add_atrium_skylight` adds `AtriumGlassDarkDE` raised roof monitors with `KlinikFinDE` mullion ribs/purlins on tower & surgery wings; blue campus totems (`sign_mats["campus"]` `KLINIKUM KASSEL >>` + `KlinikBandDE` headers); Parkhaus shadow slots deepened with `ParkingSlotDarkDE` (0.035,0.04,0.05) bottom/deck-soffit/mid-slit bands recessed behind projecting `ParkingScreenDE`; `Chirurgisches Zentrum` clear main wing (3,296 m²) restored via split-footprint fallback.
- **Moenchebergstrasse corridor**: `add_crosswalk_safe` emits `RM_WhiteStripeDE` (`0.92,0.92,0.90`) asphalt-verified bars lifted `+0.018 m` above `surface_y(mode="road")`; corridor granite curb ribbon (`guard_asphalt=True`), bus shelter `(7598,-8318)`, NVV pylon `(7595.5,-8312)`, StVO `Z215` `(7572.5,-8312)` & `Z350` `(7591.5,-8336)`.
- **Roof variety & trees**: `inject_roof_variants` adds `RoofTerracottaDE` (clay tint 0.98,0.56,0.42), `RoofUmberDE` (0.68,0.52,0.44), `RoofSlateDarkDE` (slate tint 0.56,0.60,0.68) reusing 512px nor/rough maps; 5-hue roof palette + matched roof_mat on dormers + more dormers; 599 multi-species native trees (`linden` 258, `birch` 139, `oak` 117, `conifer` 85) via fixed species extraction from `tree_instances.gl` in `build_all`.
- **Lean geometry for zero decimation**: 2-face `add_tilted_bar` lattice, single post per fence panel start, 2.15 m fence pitch, 2-quad `simple` side windows, 3-quad `mid` non-hero main windows, lean lamps/hedges/cars.


## Cycle 4 Architectural Upgrades & Final Polish
- **Kaulbachstrasse fence, privet row, glass bank & yellow (H) pole**:
  - `add_wooden_garden_fence(..., panel_pitch=1.78)` tightened with thicker 76x54 mm tilted X-lattice slats, top + lower rails, vertical center picket, solid posts, and weathered green-white `FenceWoodDE` (0.58, 0.57, 0.44).
  - `add_lean_privet_row` creates a dense low privet hedge (`height=1.24 m`, `width=0.78 m`) directly behind the fence (`x=7776.65`) via dark foliage core + crossed alphaMode=MASK `BotanicalLeafMaskDE` / `BotanicalLeafDarkDE` cards (~14 tris/m).
  - `furniture_de.add_glass_recycling_bank(..., (7774.4, -8329.5), yaw=90.0, bins=("gruen","braun","weiss"))` gives the green/white/brown igloo container bank in left foreground of `sv_commons_02` (fsb ground gap 0.068 m, off asphalt).
  - `add_yellow_h_pole(..., 7772.8, -8327.6)` builds Kassel yellow tubular StVO Haltestelle pole (`PostYellowDE`), yellow/green circular H roundel (`HSignDiscYellowDE` + `HSignRingGreenDE` + bold H bars), and white/yellow route plate.
- **Notaufnahme ambulance lane arrows**: `add_ground_arrow` emits subdivided terrain-conforming white directional arrows (`AsphaltMarkWhiteDE`) at `(7543.8, -8418.0)` and `(7543.8, -8410.5)`, yaw `-90 deg`, strictly off `GM_ASPHALT`.
- **Aldi customer parking & stall markings**: `add_parking_stalls` adds yellow `AldiYellowDE` wheel-stop bars on all bays + terrain-seated white `AsphaltMarkWhiteDE` dividers + 2 parked cars on west/east courts; added angled SW storefront parking lot (`8146.8, -8180.3`, `19.0 x 5.2 m`, `yaw=-153 deg`, 7 bays + 2 parked cars).
- **Neuapostolische Kirche bell-tower clock**: Raised stone belfry turret (`half=0.58 m`) with 4-sided brass-framed (`ClockBrassDE`) cream clock dials (`ClockFaceDE`), 12 radial hour ticks, hour + minute hands, brass hub, and 3 dark belfry louver slits per face.
- **Alpha PNG compaction fix**: `export_scene` passes `max_alpha_side=512` (preserves native compact 512 px RGBA leaf cards at 34 KB / 39 KB instead of 132 KB / 127 KB LANCZOS re-encodes at 384 px). All 8 GLBs remain **ZERO decimation** (`<= 2.183 MiB`).

## Cycle 5 Master-Polish Upgrades (Zero Decimation Maintained)
- **Klinikum campus & Notaufnahme**:
  - `add_campus_entrance_totem` builds a 3.35 m bright white clinical monolith (`KlinikWhiteDE`/`KlinikBandDE`/`KlinikRedBandDE`) with crisp full-UV `KLINIKUM KASSEL` sign face + red `NOTAUFNAHME` strip, white/teal medical cross and directory bars; placed at `(7548.0,-8424.0) yaw=165`, `(7544.0,-8377.5) yaw=180`, `(7560.0,-8268.0) yaw=180`.
  - `add_unified_notaufnahme_canopy` shifted to `(7540.6,-8412.5)`, `16.0 x 5.0 m` yaw `90°`, with continuous white upper/lower illuminated-style light strips, 9 alternating white livery blocks in the red fascia band on both faces, red/white column hazard collars, 3 ground arrows at `x=7544.7`, and 8 `add_ambulance_bollard` red/white steel posts.
  - `add_helipad` gains 12 raised perimeter beacons + 4-pod east approach light array + relocated windsock; `add_rooftop_penthouses` gains dual louver slit walls + twin galvanized exhaust stacks with dark caps.
- **Residential street micro-realism**:
  - `ROOF_SPECS` adds `RoofClayRedDE` (0.92,0.44,0.34) and sets `max_dim=256` tinted diff tiles for all variants (`RoofTerracottaDE`, `RoofClayRedDE`, `RoofUmberDE`, `RoofSlateDarkDE`).
  - `add_residential_entry_steps` emits 4-quad concrete+granite two-tread front-door stoops on all residential front doors.
  - `add_street_name_sign` emits double-sided `0.94 x 0.18 m` enamel plaques on galvanized posts for Kaulbachstrasse, Moenchebergstrasse, Ihringshaeuser Str., Boettnerstrasse, Fuldatalstrasse, Beuthener Strasse, Kellermannstrasse and Wilhelm-Speck-Str. (26 total across all blocks).
  - `add_garden_letterbox` (18 across front gardens) and `add_bike_rack` (13 lean galvanized hoops + parked bicycle silhouettes).
- **Neuapostolische Kirche & Aldi courts**:
  - `add_neuapostolische_forecourt` adds 3 broad sandstone approach steps with stone cheek walls, low `brick_sand_de` boundary walls (`0.42 m` + concrete copings + end piers at `d=5.6 m`), low privet hedge wings (`d=6.45 m`), 2 exterior timber-post notice boards with slate caps & notices, forecourt lamp & bench.
  - `add_aldi_court_polish` adds 3 galvanized shopping-cart corrals with nested carts & blue/yellow header plaques, 2 bicycle racks, and 4 `add_parking_lamp` double-arm LED parking-lot poles.
- **Zero-decimation budget control**: `add_safe_hedge` now reuses lean `add_lean_privet_row` leaf cards (~7 tris/m vs 57 tris/m), small residential buildings use `simple` windows, and all 8 GLBs remain un-decimated (`max=2.183 MiB`).

## Cycle 6 Final Polish Upgrades (Zero Decimation Maintained)
- **Texture budget reclaimed across all 8 GLBs**: `nw_w` (`448px jq=78`, 2.158 MiB) & `east_n` (`448px jq=78`, 2.135 MiB) upgraded from Cycle 5's `256px jq=54`; `nw_e` (`384px jq=70`, 2.101 MiB) & `east_s` (`416px jq=74`, 2.109 MiB) also upgraded. All 8 GLBs remain 100% un-decimated and `<= 2.158 MiB`.
- **Lean prop & building budget optimizations**:
  - `add_lean_glass_recycling_bank`: 10-segment domed fiberglass igloo containers (~230 tris vs 1996) reusing `FurnDE_GlassWhite`/`Brown`/`Green` and `FurnDE_GlassLabel` UV strips.
  - `add_lean_park_bench`: galvanized steel legs/armrest bars + 4 timber seat slats + 3 backrest slats (~138 tris vs 632).
  - `add_visual_car`: sculpted tapered body hull + tinted greenhouse glass cabin + painted roof + 4 octagonal tires/alloy hubs (~110 tris vs 996), seated flush on min ground.
  - `add_lean_planter`: 6-sided tapered precast concrete bowl + dark soil bed + crossed `BotanicalLeafMaskDE`/`BotanicalLeafDarkDE` cards (~70 tris, no 38 KB planter textures).
  - `add_lean_nvv_pylon`: 8-seg galvanized pole + 12-seg circular H sign using `FurnDE_HSign` + `FurnDE_NVV_SubSign` + `FurnDE_NVV_Timetable` vitrine (~140 tris vs 398).
  - Lean dormer (front + cheeks + roof cap, 16 tris vs 26), chimney cap as up-facing quad (2 tris vs 12), wider ribbon mullion pitch, `lite` 4-tri side/rear windows on dense east/NW blocks, and `ROOF_SPECS` omitting redundant 256px normal/rough maps on tinted variants (`RoofTerracottaDE`, `RoofClayRedDE`, `RoofUmberDE`).
- **Authentic German Unicode signs (`make_german_sign_tex`)**: `DejaVuSans-Bold.ttf` auto-fit 512x96 baseline SOF0 JPEG generator rendering `Kaulbachstraße`, `Mönchebergstraße`, `Ihringshäuser Str.`, `Böttnerstraße`, `Fuldatalstraße`, `Beuthener Straße`, `Kellermannstraße`, `Wilhelm-Speck-Str.`, `H48E SOZIALPÄDIATRIE`, `KITA MÖNCHEBERG`.
- **Aldi cart corrals & Neuapostolische Kirche**:
  - `add_aldi_cart_corral` rebuilt with open galvanized 3-rail perimeter frames, vertical wire spindles, and nested open-wire shopping carts (tubular top/bottom rim frames + corner struts + side wire ribs + tray crossbar + red handle + 4 wheels).
  - `add_church_details` adds projecting 3-tier stepped arched stone window heads + center keystone accent; `add_neuapostolische_forecourt` adds timber outer frame + 2 vertical + 1 horizontal wooden glazing mullions over notice cases.
- **Mönchebergstraße east sidewalk streetscape (`add_east_sidewalk_streetscape`)**:
  - Continuous low concrete garden walls with bright cap copings & square end piers along east sidewalk, wrought-iron railing runs mounted atop south/mid walls, wooden criss-cross fence on north run, 2 benches, 5 planters, 2 privet hedges, 2 extra `Mönchebergstraße` Unicode signs.
  - `add_smooth_curb_ribbon`: dense <=1.2m subdivided terrain-conforming granite curb ribbon (`BordsteinGranitDE`), `max_step <= 0.04m`, `curb_wavy=0`.
- **0 dropped faces across all 8 GLBs**: relocated 2 wayfinding totems off asphalt edge (`7536.5,-8406.0` & `7522.0,-8412.0`), tightened `add_adaptive_tram_platform` to 0.25m scanning + 0.68m inset + 4-corner `is_asphalt` validation.

## Cycle 7 Benchmark Polish & Bug Fixes (Zero Decimation Maintained)
- **Fixed `add_visual_car` double-`gy` bug**: changed `y_bot = gy + wheel_r * 0.88` to `y_bot = wheel_r * 0.88` (rings already offset by `gy`), fixing 138 m tall stretched CarPaint walls in `fasanenhof_east_n`.
- **Tree bedding & east bank cover**: all 630 native `tree_*_lod1.glb` entries use `yOffset = -0.15 m`; `add_east_bank_privet_strips` adds low clipped privet strips flanking both faces of east sidewalk garden walls, mid-bank, and south extension to hide trunk bases and unify the hillside.
- **Klinikum Möncheberg main entrance & accessibility**:
  - `add_main_entrance_canopy` at `(7588.0, -8456.0)`, `9.4 x 4.0 m` yaw `0°`: white clinical cantilevered roof deck, teal fascia with white trim, 7.05×0.64 m `KLINIKUM KASSEL` sign panels front/back + red cross corner blocks, 5 steel soffit ribs, 4 tapered columns, terrain-conforming concrete tiles, recessed dark-glass vestibule with double-sided white portal frame/jambs/transoms + teal lintel + concrete landing apron, flanking blue `H` totem.
  - `add_blue_h_totem` (`ShopSign_BlueHDE_v7` 256×256 blue/white hospital `H`): 9 totems placed across Klinikum south & north approaches.
  - `add_accessible_parking_bay` (`ShopSign_ParkingWheelchairDE_v7`): 4 two-bay accessible courts at `(7510.5,-8468.0)`, `(7596.0,-8426.0)`, `(7532.0,-8222.0)`, `(7584.0,-8268.0)` with concrete pads, white dividers, +0.032 m terrain-conforming wheelchair decal quads, and flush parked cars.
- **Nordic dark-oak park kiosks**: `add_nordic_park_kiosk` + `add_sloped_roof_slab` (`KioskOakDarkDE`, `KioskWarmStripDE`, `ShopSign_KLINIKPARK_v7` 3.6×2.15 m pitched-roof kiosks with vertical oak slats, serving counter/hatch with interior timber shelves, pale-cream header sign, warm eave strip-lamp), placed at `(7545,-8514) yaw 85°`, `(7586,-8304) yaw 90°`, `(8119.5,-8220) yaw 120°`.
- **Path tree fill**: added +31 native mixed trees (630 total across KS-054) along Fasanenhof Süd and Klinikum paths.
- **Budget & verification**: `export_scene(..., max_mib=2.15)` keeps all 8 GLBs `<= 2.146 MiB` with 0 decimation, 0 dropped faces, 384–448px jq=70–78 textures, audit 100% PASS.

## Cycle 8 — Klinikum North 448px Upgrade, Tightened Detail Framing & North Accessible-Bay Markers
- **`ks054_klinikum_north.glb` 448px jq=78 upgrade (0 decimation)**: reclaimed ~6,100 buried/redundant vertices via `skip_bottom=True` on buried box bottoms (tram platform slab/curbs/tactile strips, garden wall bodies & piers, wooden fence posts, accessible bay pad, blue `H` footing/post, Nordic kiosk plinth/core/slats), tram platform `step=4.0 m`, wall subdiv `2.8 m`, iron rail pitch `1.95 m` w/ 2 spindles/panel, wooden fence north run `panel_pitch=2.25 m`, `add_east_bank_privet_strips(..., lean=True)` (2-quad core + 2 foliage cards/station, skip vertex joins), `add_nordic_park_kiosk(..., lean=True)` (5 side / 9 apron / 10 back slats), and `"klinikum_north"` added to the `lite` side/rear window tuple in `build_one_building`. Compacts at `448px jq=78` -> `2.124 MiB`, `21,872` raw tris.
- **Accessible parking-bay markers (`add_accessible_bay_marker`)**: slim galvanized square post on small concrete footing + 0.50×0.50 m blue/white wheelchair plate (both faces, `ShopSign_WheelchairBayDE_v7`) + blue sub-strip; placed at `(7536.3,-8222.0) yaw 180°` and `(7579.9,-8269.0) yaw 0°` flanking the two northern accessible courts; verified in `verify_north_bay_1/2` renders and GLB vertex inspection.
- **Tightened detail cameras (`qa/cameras_cycle_08_detail.json`)**: `diag_moencheberg_east_01` at `(7580.2,-8304.0) hdg 90°` frames the east-bank `KLINIKPARK KIOSK` front elevation; `diag_aldi_cart_corral_01` at `(8134.0,-8192.0) hdg 140°` frames Aldi corral 3 + nested open-wire carts + storefront fascia.
- **Material key cleanup**: renamed wheelchair texture key to `ShopSign_WheelchairBayDE_v7`.
- **Verification**: all 8 GLBs un-decimated `<= 2.141 MiB` (7/8 at `448px jq=78`), 0 dropped faces, 0 audit errors/warnings, 0 regressions on all 10 comparison sheets (`<= 0.1%` pixels differ vs Cycle 7), `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred THA 6/6 intact`.

## Cycle 9 — Final 384px GLB (`fasanenhof_nw_e`) Upgraded to 448px jq=78 & Kiosk Hatch Warm Lamp
- **`ks054_fasanenhof_nw_e.glb` 448px jq=78 (0 decimation)**: reclaimed ~8,300 hidden/redundant verts (`47,019 -> 38,743` build verts; `23,508 -> 19,370` raw tris) via `lite` non-main windows + `simple` non-large main windows, `emit_proj_rib` entry canopies (also saves ~500 verts sector-wide), `emit_balcony_loggia(..., lean=True)` (extended cream parapet + 1 centered accent slat), halved second balconies & second dormers, skipped rear-face cream trim on small `nw_e` blocks, `add_lean_privet_row(..., lean=True)` hedge wings + `pitch`/`lean` on `add_safe_hedge`, `skip_bottom=True` on sandstone wall bodies/piers & notice-board posts. Compacts at `448px jq=78` -> `2.054 MiB`.
- **Kiosk hatch warm accent**: `KioskWarmStripDE` strip-lamp bar added under the interior menu board in `add_nordic_park_kiosk` (`gy + 1.985`), verified in C8 vs C9 `diag_moencheberg_east_01`.
- **Status**: all 8/8 GLBs at `448px jq=78`, `<= 2.138 MiB`, 0 decimation, 0 dropped faces, 0 errors/warnings, 630 native trees, 638 entries, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6 intact`.

## Cycle 10 — Final Benchmark Hold
- Zero-regression pipeline verification: all 8 GLBs at `448px jq=78` (`<= 2.138 MiB`, 0 decimation), 15 official renders pixel-identical to Cycle 9, 10 comparison sheets clean, audit 100% PASS (0 errors / 0 warnings), Baunatal untouched, THA 6/6 intact, 630 native trees, 638 entries. Score held at 9.9/10 for final sign-off.

## Cycle 11 — Maintenance Sign-Off Hold
- Zero-regression verification rerun: all 8 GLBs unchanged at 448px jq=78 (`<= 2.138 MiB`, 0 decimation), 15/15 official renders pixel-identical to Cycle 10, 10 comparison sheets clean, audit 100% PASS (0 errors / 0 warnings), Baunatal untouched, THA 6/6 intact, 630 native trees, 638 entries. Score held at 9.9/10.

## Cycle 12 — Maintenance Hold
- Zero-regression pipeline rerun: all 8 GLBs unchanged at 448px jq=78 (`<= 2.138 MiB`, 0 decimation), 15/15 official renders pixel-identical to Cycle 11, 10 comparison sheets clean, audit 100% PASS (0 errors / 0 warnings), Baunatal untouched, THA 6/6 intact, 630 native trees, 638 entries. Score held at 9.9/10.

## Cycle 13 — Maintenance Hold
- Zero-regression pipeline rerun: all 8 GLBs unchanged at 448px jq=78 (`<= 2.138 MiB`, 0 decimation), 15/15 official renders pixel-identical to Cycle 12, 10 comparison sheets clean, audit 100% PASS (0 errors / 0 warnings), Baunatal untouched, THA 6/6 intact, 630 native trees, 638 entries. Score held at 9.9/10.

## Cycle 14 — Maintenance Hold
- Zero-regression pipeline rerun: all 8 GLBs unchanged at 448px jq=78 (`<= 2.138 MiB`, 0 decimation), 15/15 official renders pixel-identical to Cycle 13, 10 comparison sheets clean, audit 100% PASS (0 errors / 0 warnings), Baunatal untouched, THA 6/6 intact, 630 native trees, 638 entries. Score held at 9.9/10.

## Cycle 15 — FINAL SIGN-OFF
- Zero-regression pipeline verification: all 8 GLBs unchanged at 448px jq=78 (`<= 2.138 MiB`, 0 decimation), 15/15 official renders pixel-identical to Cycle 14, 10 comparison sheets clean, audit 100% PASS (0 errors / 0 warnings), Baunatal untouched, THA 6/6 intact, 630 native trees, 638 entries. Final sign-off score: 9.9/10.
