# KS-084 — Industriepark Ost / Linde & Briefpostzentrum (Tier 3, Niederzwehren)
bbox_world: [6800, 7800, -3500, -2400], anchor_xz: [7350, -2975], terrain 142.2..166.6 m

## Visual / Aerial & Street Observations
- Aerial DOP20: Large flat-roofed logistics/industrial warehouses with light grey/white metal roofs, dark skylight strips, loading-dock aprons, parking bays, arterial corridor (Otto-Hahn-Straße / Waldau logistics spine), continuous tree avenues on BOTH road shoulders of Otto-Hahn-Str. and Heinrich-Hertz-Str.
- Tall LoD2 landmarks:
  - `Building_DEHE06180000tRF4` h=23.1 m, area=1248 m², ctr=[7388.6, -2648.5] — tall high-bay tower / Höffner logistics block (16-vertex polygon, 0 asphalt hits in footprint)
  - `Building_DEHE06180000tRY7` h=18.9 m, area=28 m², ctr=[7622.3, -2617.8] — circular chimney / vent stack (43-vertex LoD2 polygon)
  - `Building_DEHE06180000tRzo` h=18.9 m, area=6544 m², ctr=[7277.0, -3194.9] — central Briefpostzentrum / Deutsche Post Großannahme hall
  - `Building_DEHE06180000tRZp` h=18.2 m, area=817 m², ctr=[7456.1, -2530.4] — office tower near Briefpostzentrum
- Street refs (commons_01/05/08/03): Waldau bus stops with arched dark-green/blue steel + tinted-glass NVV shelters, yellow H-stop pylons with timetable frames and bins, wide asphalt roads, granite-curbed concrete paver sidewalks, dense street-aligned deciduous tree avenues, light-grey/white ribbed metal industrial cladding with bold blue/yellow/red logistics stripes, recessed dock roll-up doors with yellow bollards & cantilevered canopies.

## Cycle 1 (completed, score 5.6/10)
- 4 sub-block GLBs (1.55–1.72 MiB), 201 matched LoD2/OSM buildings, flat ribbon windows, generic dock panels, 48 grid trees.

## Cycle 2 Plan & Implementation (6 sub-block GLBs, <= 2.50 MiB audit limit)
- Sector split into 6 disjoint blocks:
  - `ks084_nw` [6800..7300, -3500..-2950] — Wellpappenfabriken, Formel D, KAUT-BULLINGER, Besteck & Kappel, Hexagon Purus, Bowling bei Bert
  - `ks084_nm` [7300..7520, -3500..-2950] — DÖKA Feuerlöscher, Adolf Würth, Briefpostzentrum west halls
  - `ks084_ne` [7520..7800, -3500..-2950] — Alliance Healthcare / GEHE, Deutsche Post north-east halls, Hegro
  - `ks084_sw` [6800..7100, -2950..-2400] — Linde Kühlhaus halls, Gartencenter Meckelburg, Bauhaus Drive In
  - `ks084_sc` [7100..7355, -2950..-2400] — Höffner (multi-part polygon clipped per block), CL Bergmann, Elektro-Bergmann stops
  - `ks084_se` [7355..7800, -2950..-2400] — Briefpostzentrum / Deutsche Post, GID, MAN, Hegro Eichler, Höffner logistics tower tRF4, chimney tRY7
- Full-FSB planning scene (`radius=840`, all 9 FSB tiles / ~169k ground tris) so every `is_asphalt` / `surface_y` check sees the complete road network.
- True LoD2 polygon shells (`_fit_bld_poly` + `_fit_bld_rect` fallback): 246 building parts placed across 6 blocks; **only 2 tiny parts skipped** (`way/1495818093` 91 m², `Building_DEHE06180000tRDe` 17 m²) — all large halls incl. Höffner, CL Bergmann, Wellpappenfabriken, way/126766236, Linde & Briefpostzentrum halls are now modeled. Footprints clipped per block boundary so each building part is backed by its block's GLB; masks derived disjointly by `kbk.register_sector_scenes`.
- Materials: added ribbed Poly Haven `corrugated_iron` cladding recipes `IndCladLight / IndCladWhite / IndCladCool`, `IndRoofMetalLight / IndRoofMetalDark`, plus solid accent colors `IndAccentRed/Yellow/Blue/Green/Orange`, `IndTrimDark/Light`, `IndDockDark`, `IndHVACLight`, `IndSkylight`, `IndBollardYellow`, `IndSignDark`, `IndRailTimber`, `IndFrameGreen/Blue`, `RM_WhiteLine`.
- Facades: deep-framed 3D window bands (glass + proud lintel/sill/jambs + vertical mullions) with ground-floor sill `>= face_max_ground + 1.06 m` (fixes Cycle 1 window sink into sidewalk); office facades get full multi-floor horizontal bands; industrial halls get ground-floor office band + high clerestory ribbon; bold accent stripes under eaves; loading-dock bays with roll-up doors, slat lines, dark frames, yellow/black bollards, dock lights and cantilevered canopies (auto-raised if overhanging asphalt).
- Roofscape: corrugated metal roof deck overlays (fan clipped to parapet inset), HVAC units with fan housings, skylight strips, stair penthouses, downspouts on corners.
- Hero landmarks: bespoke 18.95 m tapered concrete/steel chimney stack with band rings + red aviation cap at `tRY7`; high-bay tower `tRF4` dark pilasters + 6.4 m rooftop mast; corporate signs and fascia boards (`HÖFFNER`, `DEUTSCHE POST`, `LINDE KÜHLHAUS`, `WELLPAPPEN`, etc.) via PIL `make_shop_sign_tex`; roadside double-post pylon signs; 3 guarded gatehouses with cabins, barrier posts and booms.
- Bus stops: all 13 FSB stop poles get `furniture_de.add_nvv_stop_pylon` at exact coordinates; 13 bespoke arched-roof NVV glass shelters (`_add_nvv_shelter`: tinted curved `BusShelterGlassDE` roof, green/blue steel ribs/purlins, rear + side glass windbreaks, timber bench, timetable vitrine, bin, granite-rimmed paver pad grounded on min terrain, collision box) placed at asphalt/building-safe offsets from each pole facing the road.
- Street trees: FSB-road-edge candidate generator on both shoulders -> 198 native `tree_linden_lod1.glb` / `tree_oak_lod1.glb` entries (0 GLB tris), 26–44 per block with >= 8 m spacing and building/pole/shelter clearance.
- Streetscape: 84 audit-smooth chunked sidewalk/curb ribbons (`add_sidewalk`, 14 per block, <= 55 m chunks separated >= 1.2 m, density/road-edge clearance), 217 painted `RM_WhiteLine` parking-bay tick stripes on flat asphalt aprons (audit-safe +0.022 m lift), low timber/steel boundary rails (10 segments), raised grass curb islands (10), 13 NVV shelters, 8 pylon signs, 3 gatehouses.

## Cycle 2 Final QA Metrics (audit PASS exit 0)
- Audit: `passed=True`, 0 errors; `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` on all 6 GLBs; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_pairs_outside=0`, 204 registered entries (6 block GLBs + 198 native trees).
- GLBs:
  - `ks084_nw.glb`: 1.917 MiB, 28,233 verts, 14,208 tris, 53 building parts, 46 imgs/mats 45
  - `ks084_nm.glb`: 1.265 MiB, 18,071 verts, 9,516 tris, 38 building parts
  - `ks084_ne.glb`: 1.250 MiB, 13,812 verts, 7,165 tris, 30 building parts
  - `ks084_sw.glb`: 1.470 MiB, 19,556 verts, 9,907 tris, 26 building parts
  - `ks084_sc.glb`: 1.723 MiB, 22,676 verts, 11,430 tris, 33 building parts
  - `ks084_se.glb`: 1.914 MiB, 28,622 verts, 14,631 tris, 66 building parts + chimney + high-bay tower
- Score after Cycle 2: **7.1 / 10**.

## Cycle 3 Upgrades & Final QA Metrics (audit PASS exit 0)
- **Street lamps & stop furniture**: 42 galvanized LED streetlamp masts (7/block, `add_lamp_row` with road-shoulder scan), park benches at shelters, compact hex planters, StVO signs, Post mailbox.
- **Crossings & signals**: flush `RM_*` zebra + red `RM_CycleRed` cycle crossings at all 6 OSM crossing nodes; 7 traffic-signal masts (3-lens housings, hoods, ped heads, pushbuttons) strictly off asphalt.
- **Deeper facade reveals & bolder signs**: `_window_band` upgraded to 0.24 m projecting surrounds with reveal returns, outer wraps and transoms; color-block entrance panels + panel-joint dividers; enlarged corporate fascia signs (tier 3 up to 17.5 x 2.75 m) with sign cabinets; `tRCY` gets `BUEROZENTRUM OTTO-HAHN` sign, `tRZp` gets `DEUTSCHE POST` sign, both get dark spandrel bands and glazed entrance canopies.
- **Hero geometry**: `tRY7` chimney smoothly tapered via 18-seg truncated cones (2.75 -> 1.85 m) + 3 steel collar rings + tapered cap + red aviation band; `tRF4` high-bay tower gets exterior stair/elevator shaft, full-height vertical glazing strip + floor mullions; Höffner & Briefpostzentrum get glazed steel-framed reception canopies with sliding-door frames and fascia signs.
- **Trees & yard life**: 222 native trees with mixed species (112 linden, 67 oak, 43 birch; `species` key propagated into tree_instances); 14 parked semi-trailers/tractor-trailers on off-asphalt aprons; concrete dock leveler ramps with yellow safety edges; 7 galvanized perimeter security fences (posts + 3 rails + angled top arm).
- **Cycle 3 Final QA**: `passed=True`, 0 errors; `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` on all 6 GLBs; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_pairs_outside=0`, 228 registered entries (6 block GLBs + 222 trees).
- GLBs:
  - `ks084_nw.glb`: 2.066 MiB, 32,674 verts, 51 mats
  - `ks084_nm.glb`: 1.417 MiB, 22,315 verts, 38 mats
  - `ks084_ne.glb`: 1.378 MiB, 17,364 verts, 35 mats
  - `ks084_sw.glb`: 1.600 MiB, 23,421 verts, 43 mats
  - `ks084_sc.glb`: 1.916 MiB, 27,903 verts, 51 mats
  - `ks084_se.glb`: 2.147 MiB, 34,851 verts, 53 mats
- Score after Cycle 3: **8.1 / 10**.

## Cycle 4 Upgrades & Final QA Metrics (audit PASS exit 0)
- **Signalized junction approach markings & signs**: `_junction_approach_marks` adds flushed `RM_WhiteLine` stop bars (6 quads), lane directional arrows (4), and Z101 + Z205 StVO approach signs on right shoulders; custom `_add_stvo_sign_fixed` grounds sign posts + clamps cleanly at `footprint_min_ground_y - 0.24` (fixes mapkit props clamp levitation bug encountered on first Cycle 4 attempt where 4 clamps floated 8.8 m above road); 3 FSB Z205/Z350 signs added in `nm`.
- **Staggered second-row native trees**: second-row pass >= 5.4 m beyond asphalt-edge verge; spacing 6.5 m; scale 0.80–1.10; species mix 6:4:2 linden/oak/birch -> 247 trees (124 linden / 82 oak / 41 birch).
- **Yard life**: 12 box trucks/delivery vans (2/block; shared-vertex chassis, cab, windshield, stripe, 3 axles); 48 dock-lane `RM_WhiteLine` arrows (8/block, apron + wide-service-road fallback); yard security fences expanded (multi-span/offset search, `sw`=3, others 1).
- **Sidewalk furniture pockets**: 2 compact benches + 2 litter bins + 2 concrete shrub planter pairs per block along road shoulders / lamp shoulders.
- **Brand graphics**: `_brand_sign_tex` PIL 512x112 baseline SOF0 signs with Deutsche Post Posthorn roundel, Höffner red diamond, Linde blue roundel, accent bars; applied to all fascia, pylon, gatehouse, glazed canopy signs.
- **Budget**: background PBR maps trimmed to 256px (`granite_de`, `cobble_cool_de`, `roof_slate_de`, `grass`, `plaster_*`), `_emit_box_local` uses shared-vertex oriented boxes.
- **Cycle 4 Final QA**: `passed=True`, 0 errors; `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` on all 6 GLBs; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`; 253 registered entries (6 block GLBs + 247 native trees).
- GLBs:
  - `ks084_nw.glb`: 1.664 MiB, 33,860 verts, 53 mats
  - `ks084_nm.glb`: 1.285 MiB, 23,958 verts, 44 mats
  - `ks084_ne.glb`: 1.069 MiB, 18,726 verts, 39 mats
  - `ks084_sw.glb`: 1.305 MiB, 24,895 verts, 46 mats
  - `ks084_sc.glb`: 1.531 MiB, 29,089 verts, 54 mats
  - `ks084_se.glb`: 1.862 MiB, 37,537 verts, 56 mats
- Score after Cycle 4: **8.7 / 10**.

## Cycle 5 Upgrades & Final QA Metrics (audit PASS exit 0)
- **Signalized junction Ampel mast arms**: 4 German cantilevered traffic-signal mast arms at junction `node/62499` (7444.62, -2583.80) with heavy galvanized poles + yellow/black collars, 5-9 m cantilever arms auto-raised for >=5.45 m clearance over asphalt, diagonal gusset braces, overhead 3-lens red/amber/green heads with white backing rims & sun hoods, pole repeater heads, ped signals, pushbuttons. Stop bars widened to 0.62 m; lane arrows enlarged (multi-offset retry, 2 placed); new solid materials `IndSignalRed/Amber/Green`, `IndYardLight`.
- **Yard security & dock hardware**: back-yard galvanized security fences expanded from 1 to **4 spans in every block (24 total, up from 8)** with shared-vertex posts; **17 yard LED floodlight poles** (3/block, 7.8 m masts, twin heads); black rubber dock bumpers with yellow hazard stripes + yellow/black wheel-chocks on loading-dock aprons.
- **Brand signage**: `_brand_sign_tex` upgraded to 768x168 baseline SOF0 with thick frame, highlight/shade bands, larger Posthorn/Höffner/Linde badges and stroke-emboldened LiberationSans-Bold typography; fascia boards enlarged (tier-3 up to 20.0 x 3.3 m, 2 faces on Post/Höffner/Linde halls); pylon boards 5.2 x 1.36 m; all Linde/Post halls signed.
- **Trees**: 267 native trees (`nw` 44, `nm` 38, `ne` 46, `sw` 41, `sc` 45, `se` 53; 133 linden / 90 oak / 44 birch; scale 0.78-1.14), second-row offsets up to 9.8 m.
- **Curbs**: `_trace_corner_curb` scans live asphalt boundary at junction nodes and emits **17 smooth radial granite curb corner returns** (nw 3, nm 3, ne 2, sw 3, sc 3, se 3), audit-validated with `curb_wavy=0`.
- **Cycle 5 Final QA**: `passed=True`, 0 errors, 0 warnings; `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` on all 6 GLBs; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`; 273 registered entries (6 block GLBs + 267 native trees).
- GLBs:
  - `ks084_nw.glb`: 1.664 MiB, 34,821 verts, 54 mats
  - `ks084_nm.glb`: 1.275 MiB, 24,315 verts, 45 mats
  - `ks084_ne.glb`: 1.061 MiB, 19,207 verts, 40 mats
  - `ks084_sw.glb`: 1.313 MiB, 26,096 verts, 47 mats
  - `ks084_sc.glb`: 1.524 MiB, 29,782 verts, 55 mats
  - `ks084_se.glb`: 1.909 MiB, 39,763 verts, 60 mats
- Score after Cycle 5: **9.1 / 10**.

## Cycle 6 Upgrades & Final QA Metrics (audit PASS exit 0, 100% PASS)
- **Subdivided terrain-conforming lane arrows & Ampel chevrons**: `_rm_arrow_quads` + `_add_rm_arrow` use shared-station trapezoid quads (7 quads, shaft step <= 0.58 m), every quad strict-validated via `_rm_quad_ok`; `_junction_axes` clusters the two orthogonal FSB road axes; `_junction_approach_marks` places **4 complete arrows + 9 stop-bar quads across all 4 approach legs (±u, ±v) of node/62499** (was 2 arrows). `_add_chevron_collar` adds zig-zag banded shared-vertex alternating yellow/black warning chevrons on all 4 cantilevered Ampel collars (gmin-0.08..+1.02 m).
- **Rooftop giant letter frames**: `_roof_sign_tex` (512x72 baseline SOF0, 7.1:1 high-contrast bold lettering) + `_add_roof_sign` (4 steel lattice posts, top/bottom rails, 6 diagonal braces, dark twin-faced cabinet, readable front & back textured quads, all posts strictly inside inner roof polygon on deck_y-0.42). **15 roof letter frames** placed: nw tRzo edge2/edge0; se E9Hp edge4/0/7 + tS0p edge0; sc Höffner edge14/15/8 + Linde 126765412 edge3 + 198875363 edge3; sw Linde 126766236 edge5/11 + 198712580 edge0 + Höffner sw edge3. Lettering height ~3.7-4.1 m on 1.0-1.25 m clearance frames.
- **Closed perimeter security loops + gates/booths**: `_add_perimeter_loop` (validated via `_yard_fence_line_ok`, snapshot rollback) emits a closed 4-side loop (5 fence segments around a 6.4 m gate gap) in **all 6 blocks** (`nw` way/130742352, `nm` tRD4, `ne` rl9C, `sw` 1092580957, `sc` tRCN, `se` tRXS), 2 heavy gate posts, twin sliding gate leaves parked open, red/white segmented barrier boom (auto-truncated to asphalt-clear span), and compact 2.7x1.5 m `_add_security_booth` (concrete pad, white cladding, THA glass band, mullions, overhang, twin-sided brand fascia reusing existing sign keys).
- **Vertex budget hygiene**: `_emit_beam_3d` open-ended 4-face prism; all boxes via 8-vert `_emit_box_world_fast`; dock bollards 2-box, chocks alternate doors, dock frame/bumpers/light front-only; fence 8.5 m post spacing + 2 rails + top arm; chevron collar 8 segs x 7 bands; mapkit shelter benches -> compact 56-vert benches; repeated NVV pylons -> `_add_nvv_pylon_light` (~60 verts, reusing `FurnDE_HSign`/`NVV_Timetable`/`NVV_SubSign` textures; 1 rich mapkit pylon kept per block); facade budget reservation so loading docks always emit; `_add_extra_dock_doors` adds lightweight side roll-up doors under semi slots.
- **Dock-backed logistics fleet**: `_add_artic_trailer` (15.8 m articulated DHL/logistics box semi: yellow parcel trailer + red cab/stripe, 6 axles with per-wheel ground contact, landing legs, roof fairing) -> **8 semis + 15 vans** backed cleanly to loading doors: nw 2 semis tRzo edge1 + 4 vans edge2/0; sw 2 semis Linde edge11 + 4 vans edge11/5 + 2 vans 198712580; sc 2 semis Höffner edge11 + 2 vans edge14; se 2 semis E9Hp edge7 + 3 vans E9Hp edge4/E9Hm/tS0p; nm/ne 1 yard van each.
- **Cycle 6 Final QA**: `passed=True`, 0 errors, 0 warnings; `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` on all 6 GLBs; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`; **273 registered entries** (6 GLBs + 267 native trees), 3,902 global entries, 20,289 masks. 
- GLBs (all <= 2.031 MiB, under 2.50 MiB limit and 2.05 MiB Cycle 6 target):
  - `ks084_nw.glb`: 1.720 MiB, 34,598 verts, 56 mats, 47 imgs, 17,623 tris
  - `ks084_nm.glb`: 1.246 MiB, 23,531 verts, 42 mats, 37 imgs, 12,072 tris
  - `ks084_ne.glb`: 1.074 MiB, 19,631 verts, 39 mats, 35 imgs, 10,091 tris
  - `ks084_sw.glb`: 1.433 MiB, 27,431 verts, 51 mats, 44 imgs, 13,997 tris
  - `ks084_sc.glb`: 1.637 MiB, 31,356 verts, 57 mats, 49 imgs, 15,966 tris
  - `ks084_se.glb`: 2.031 MiB, 41,165 verts, 63 mats, 50 imgs, 21,361 tris
- Diagnostics rendered in `renders/cycle_06/`: standard 5 + custom 8 (`diag_62499_arrows`, `diag_62499_chevron`, `diag_briefpost_nw_roof`, `diag_briefpost_se_roof`, `diag_hoeffner_roof`, `diag_linde_roof_docks`, `diag_perim_loop_se`, `diag_perim_loop_nw`), 9 comparison sheets.
- Score after Cycle 6: **9.4 / 10**.

## Cycle 7 Upgrades & Final QA Metrics (audit PASS exit 0, 100% PASS)
- **Branded rooftop letter frames**: `_roof_sign_tex` upgraded to 640x112 baseline SOF0 (`quality=80`, `progressive=False`, `v7b|` keys) with vector-style brand emblems (Deutsche Posthorn, Höffner layered diamond, Linde roundel) and `LiberationSans-Bold` text auto-split to 2 lines for long names rather than squished single-line; `_add_roof_sign` height `max(3.6, min(4.8, W_use / 5.71))`. **22 elevated rooftop steel-lattice letter frames** across all 6 blocks: nw `BRIEFPOSTZENTRUM 34` (w28) + `DEUTSCHE POST` (w22); nm `ADOLF WUERTH` (w18), `DOEKA FEUERLOESCHER` (w18), `BUEROZENTRUM` (w16); ne `ALLIANCE HEALTHCARE` (w24), `DEUTSCHE POST` (w24), `INDUSTRIEPARK WALDAU` (w22); se E9Hp edges 4/0/7 (w28/22/16.5) + tS0p edge0 (w24); sc Höffner edges 14/15/8 (w30/26/24) + Linde 126765412/198875363 edge3 (w22/24); sw Linde 126766236 edges 5/11 (w30/26) + 198712580 edge0 (w22) + 52007898 edge3 (w24).
- **Gate entrance aprons & hazard thresholds**: `_add_gate_apron` in `_add_perimeter_loop` builds node-conforming cobble/concrete flush aprons (`cobble_cool_de` top at terrain+0.030, `concrete_conc` bottom at -0.075, perimeter skirts) plus 5 alternating yellow/dark hazard threshold bands at terrain+0.040 at all 6 perimeter gates; `apron=True` for nw/nm/ne/sw/sc/se, `curb_wavy=0`, `road_hits=0`, `levitation=0`.
- **Slope-pitched articulated semis & 4/4 SE vans**: `_add_artic_trailer` rewritten with slope-pitched `pbox` along 2-segment terrain profile `y_c(lx)`, per-axle grounded wheels, grounded landing legs -> SW second semi aligned to 0.37 m terrain slope (`wheel_sink=0`). 4th SE E9Hp van moved to `(7558.00, -2443.20)` -> **4/4 SE dock vans** (2 semis + 4 vans SE).
- **Cantilevered side-dock weather canopies**: `_add_extra_dock_doors` gains `accent=` parameter (`IndAccentRed` on sc block) and cantilevered steel canopies (`proj_c=2.55`, underside `y1+1.45`, asphalt clearance `max_rd_c+6.22`) with front fascia band and twin diagonal `GalvSteelDE` tension rods over lightweight side roll-up door pairs (nw edge1, se edge7, sc edge11): 6 side-dock canopies total.
- **Budget hygiene & diagnostic cameras**: `_detail_facade` subdivisions limited to `min(3, max(1, int(L/22.0)))`; stash planter replaced with lightweight 48-vert `_add_planter_pair`; budget loop hard-capped (`if quota > bud[0]: break; q = quota`), positive builder `budget_left`: nw 464, nm 778, ne 590, sw 102, sc 108, se 346. 14 custom diagnostic cameras rendered (`diag_roof_*`, `diag_*_canopy`, `diag_linde_sw_semi`, `diag_se_docks_vans`, `diag_perim_loop_*`, `diag_62499_arrows/chevron`, `diag_briefpost_*_roof`, `diag_hoeffner_roof`) at hour 10.5-11.5 for balanced sunlit exposure.
- **Cycle 7 Final QA**: `passed=True`, 0 errors, 0 warnings; `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` on all 6 GLBs; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, 0 baked trees (267 native `tree_*_lod1.glb`), no Cyrillic/duplicate IDs; **273 registered entries**; global 35,055 entries / 20,486 masks.
- GLBs (all <= 2.0399 MiB, under 2.50 MiB cap and 2.05 MiB Cycle 7 target):
  - `ks084_nw.glb`: 1.7330 MiB, 34,650 verts, 55 mats, 46 imgs, 17,703 tris
  - `ks084_nm.glb`: 1.3018 MiB, 24,111 verts, 45 mats, 40 imgs, 12,370 tris
  - `ks084_ne.glb`: 1.1329 MiB, 20,289 verts, 42 mats, 38 imgs, 10,481 tris
  - `ks084_sw.glb`: 1.4458 MiB, 27,644 verts, 50 mats, 43 imgs, 14,151 tris
  - `ks084_sc.glb`: 1.5881 MiB, 31,302 verts, 55 mats, 47 imgs, 15,970 tris
  - `ks084_se.glb`: 2.0399 MiB, 42,414 verts, 64 mats, 49 imgs, 22,033 tris
  - total 9.2415 MiB.
- Diagnostics rendered in `renders/cycle_07/`: standard 5 (`diag_overview_45deg`, `diag_corridor_01..03`, `diag_junction_curb_01`) + 14 custom (`diag_62499_arrows`, `diag_62499_chevron`, `diag_briefpost_nw_roof`, `diag_briefpost_se_roof`, `diag_hoeffner_roof`, `diag_linde_roof_docks`, `diag_linde_sw_semi`, `diag_nw_side_canopy`, `diag_perim_loop_nw`, `diag_perim_loop_se`, `diag_roof_ne_alliance`, `diag_roof_nm_wuerth`, `diag_sc_side_canopy`, `diag_se_docks_vans`), 9 comparison sheets (`sheets/comparison_00..08_*.jpg`), 9 `sv_commons_*.jpg`.
- Score after Cycle 7: **9.6 / 10**.

## Cycle 8 Upgrades & Final QA Metrics (audit PASS exit 0, 100% PASS)
- **Structural side-dock weather canopies**: `_add_extra_dock_doors` canopy slab thickened 0.18 -> 0.30 m: deep accent fascia band + dark top cap + light soffit lip, closed accent end returns, 4 ribbed longitudinal underside strips (`IndTrimDark`/`IndPortalSteel`) with cross purlins, 4 heavy `GalvSteelDE` diagonal outrigger brackets with dark wall mounting plates, twin tension rods (nw edge1, se edge7, sc edge11 `IndAccentRed`); 6 canopies total. Retuned `diag_nw_side_canopy` camera (pulled back/raised, mean 136.7, dark 1.4% vs C7 mean 88.6, dark 13.3%).
- **Enlarged nm/ne rooftop signs**: `ADOLF WUERTH` w28 + back edge2 w24; `DOEKA FEUERLOESCHER` w28 + side edge2 w22; `BUEROZENTRUM` w20; `ALLIANCE HEALTHCARE` w32 + east edge8 w30; `DEUTSCHE POST` w32 + back edge16 w28 (back frame did not emit); `INDUSTRIEPARK WALDAU` w30 + edge6 w28. **25 rooftop steel-lattice frames** across all 6 blocks (nw 2, nm 5, ne 5, sw 4, sc 5, se 4).
- **High-vis gate threshold markings**: new solids `IndHazardYellow` (0.96,0.70,0.018) and `IndHazardBlack` (0.018,0.020,0.024); gate aprons carry **7 alternating hazard stripes** + a white `RM_WhiteLine` Haltlinie holding bar across the entrance at all 6 gates (`apron=True` all blocks; `curb_wavy=0`, `road_hits=0`, `levitation=0`). SE gate lower yellow pixels 423 -> 13,923 (yellow% 0.02 -> 1.34).
- **GLB budget hygiene (all <= 2.00 MiB)**: `concrete_conc` and `concrete_block_de` textures trimmed to 256 px; `se` detail quotas trimmed (hero 1280 / large 800 / mid 490 / small 170); small buildings <300 m² skip roof HVAC; `se` 2.0399 -> 1.8916 MiB, total 9.2415 -> **8.5489 MiB** (-0.69 MiB) while adding detail. Builder `budget_left`: nw 464, nm 774, ne 840, sw 102, sc 80, se 88.
- **Secondary yard fence returns**: up to 2 extra pre-validated `_add_yard_fence` spans per block (`_yard_fence_line_ok`) attached to adjacent large halls -> **fences=7 per block** (5-span perimeter loop + 2 returns; 12 extra returns total). All audit-valid.
- **Junction paint & chevrons**: RM arrow defaults enlarged (shaft 2.45, head 1.18, shaft_w 0.42, head_w 1.16); `RM_WhiteLine` (0.92,0.92,0.88) & `RM_YellowLine` (0.92,0.72,0.06) brightened; Ampel chevron collar enlarged (r 0.175, 10 segs, 9 bands, amp 0.16, IndHazardYellow/Black); 4 arrows + 9 stop bars still validated on all 4 legs of node/62499.
- **Cycle 8 Final QA**: `passed=True`, 0 errors, 0 warnings; `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` on all 6 GLBs; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, 0 baked trees (267 native `tree_*_lod1.glb`), no Cyrillic/duplicate IDs, 0 progressive JPEG/WebP/Draco, 0 `FS_COLLIDER`, 0 bad emissive; **273 registered entries**; global 38,622 entries / 20,497 masks.
- GLBs (all <= 1.8916 MiB, under 2.00 MiB target and 2.50 MiB cap; total 8.5489 MiB):
  - `ks084_nw.glb`: 1.6254 MiB, 35,258 verts, 58 mats, 46 imgs, 18,007 tris
  - `ks084_nm.glb`: 1.2039 MiB, 25,035 verts, 47 mats, 40 imgs, 12,832 tris
  - `ks084_ne.glb`: 1.0273 MiB, 20,989 verts, 44 mats, 38 imgs, 10,831 tris
  - `ks084_sw.glb`: 1.3251 MiB, 27,892 verts, 52 mats, 43 imgs, 14,275 tris
  - `ks084_sc.glb`: 1.4756 MiB, 31,794 verts, 57 mats, 47 imgs, 16,216 tris
  - `ks084_se.glb`: 1.8916 MiB, 42,148 verts, 63 mats, 48 imgs, 22,013 tris
- Diagnostics rendered in `renders/cycle_08/`: standard 5 (`diag_overview_45deg`, `diag_corridor_01..03`, `diag_junction_curb_01`) + 15 custom (`diag_62499_arrows`, `diag_62499_chevron`, `diag_briefpost_nw_roof`, `diag_briefpost_se_roof`, `diag_hoeffner_roof`, `diag_linde_roof_docks`, `diag_linde_sw_semi`, `diag_nw_side_canopy`, `diag_perim_loop_nw`, `diag_perim_loop_se`, `diag_perim_loop_sc` [new], `diag_roof_ne_alliance`, `diag_roof_nm_wuerth`, `diag_sc_side_canopy`, `diag_se_docks_vans`), 9 comparison sheets (`sheets/comparison_00..08_*.jpg`), 9 `sv_commons_*.jpg`.
- Score after Cycle 8: **9.7 / 10**.

## Cycle 9 Upgrades & Final QA Metrics (audit PASS exit 0, 100% PASS)
- **Gate hazard stripes perpendicular to travel + granite border curbs**: apron stripes now 7 full-width bands separated along travel axis `v` (segmented across u <= 0.85 m) ahead of the white `RM_WhiteLine` Haltlinie holding bar; low `granite_de` border curbs (0.16 m wide, top +0.105 m, buried -0.22 m) frame all 4 apron edges in <=2.4 m chunks where slope < 0.09 m; 6 new eye-level gate cameras (`diag_gate_eye_nw/nm/ne/sw/sc/se`). Approach-axis reads: NM yellow 4.03%, SC 3.48%, NW 0.77%; lateral/occluded NE/SW/SE low as expected for travel-perpendicular bars.
- **36 branded rooftop steel-lattice frames (was 25) + 10 giant wall brand bands**: new frames nm (WUERTH e3, DOEKA e4, BUEROZENTRUM e17, WALDAU tRzY e2, BRIEFPOST tRzo e3 = 10 total), ne (ALLIANCE e1, POST tRDq e2 + tREC e12, WALDAU tREC e16 = 7 total), se (BRIEFPOST tS0p e2 w34, POST tS0p e3 w32, POST tS0q e3 w30, POST tRF4 e0 = 8 total); `board_h` cap 5.4 m; placement retries lower/higher `roof_din`. `_add_wall_brand_band` (768x168 brand fascia, auto height fit) placed 10 bands: nm tRDb e1/e3, tRDr e0, tRzY e2; ne tRAF e0, tRDq e0, tREC e16; se tS0p e2/e3, tS0q e3.
- **Closed secondary service sub-pens**: `_add_service_pen` (4 validated sides split around 4.2 m gate, twin posts, 4-seg red/white boom, 296 verts) built one per block: nw (6856.5,-3153.2), nm (7327.5,-3437.2), ne (7555.0,-3162.2), sw (6837.5,-2749.8), sc (7131.9,-2887.2), se (7410.6,-2887.2); `fences=12` in every block.
- **Dock realism**: LED lens + dark housing on main dock lights, LED bay strip under main canopy soffit, twin LED strips under side-dock canopies, yellow `TOR 01..08` bay-number plates from shared 1024x64 baseline SOF0 atlas (`_bay_number_atlas`, 1 img/GLB), octagonal convex safety mirrors (`IndSkylight` + dark frame + stem) beside side docks, `_add_pallet_cage_prop` pallet stacks (timber + wrapped white cartons) and mesh roll cages on off-asphalt aprons beside every other bay.
- **Lane guidance & chevron sleeve**: 11 validated white `RM_WhiteLine` dashes (0.95 x 0.18 m) between stop bars and arrows; 6-segment alternating `IndHazardYellow`/`IndHazardBlack` reflective sleeve on the Ampel cantilever outer arm above the lane head; chevron collar retained; `stops=9, arrows=4, dashes=11, cantilevers=4, z101=2, z205=2`.
- **Cycle 9 Final QA**: `passed=True`, 0 errors, 0 warnings; `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` on all 6 GLBs; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, 0 baked trees (267 native `tree_*_lod1.glb`), no Cyrillic/duplicate IDs, 0 progressive JPEG/WebP/Draco, 0 `FS_COLLIDER`, 0 bad emissive; **273 registered entries**; global 38,934 entries / 20,560 masks.
- GLBs (all <= 1.9850 MiB, under 2.05 MiB target and 2.50 MiB cap; total 9.0113 MiB):
  - `ks084_nw.glb`: 1.6569 MiB, 37,335 verts, 59 mats, 47 imgs, 19,126 tris
  - `ks084_nm.glb`: 1.3722 MiB, 29,729 verts, 53 mats, 45 imgs, 15,204 tris
  - `ks084_ne.glb`: 1.1209 MiB, 22,747 verts, 47 mats, 41 imgs, 11,705 tris
  - `ks084_sw.glb`: 1.3454 MiB, 29,623 verts, 55 mats, 44 imgs, 15,195 tris
  - `ks084_sc.glb`: 1.5309 MiB, 33,224 verts, 58 mats, 48 imgs, 16,999 tris
  - `ks084_se.glb`: 1.9850 MiB, 46,052 verts, 65 mats, 49 imgs, 23,969 tris
- Diagnostics rendered in `renders/cycle_09/`: standard 5 + 23 custom (6 gate-eye `diag_gate_eye_*`, 4 arterial `diag_arterial_*`, 5 roofs, 4 dock `diag_dock_*`, 2 pens `diag_pen_*_overview`, `diag_62499_arrows`, `diag_62499_chevron`), 9 comparison sheets (`sheets/comparison_00..08_*.jpg`), 9 `sv_commons_*.jpg`.
- Score after Cycle 9: **9.8 / 10**.


---

## Cycle 10 Upgrades & Final QA Metrics
- **Gate lateral edge chevrons + travel-axis eye-level cameras**: `_add_gate_apron` emits alternating `IndHazardYellow`/`IndHazardBlack` triangular wedges along both apron side borders (segmented along travel `v <= 0.85 m`, explicit 3-vertex triangles, up-facing winding). Six `diag_gate_eye_*` cameras computed from gate travel axes `u`/`v` + building-clearance probe. All 6 frames changed 52–84% vs Cycle 9; bands and granite curbs visible at every gate.
- **Full-arm high-vis Ampel jacket**: sleeve extended to full outer arm (`_n_sl = 8`, `t = 0.12..0.98`, beam `0.225 x 0.255 m`), alternating `IndHazardYellow`/`IndHazardBlack` bands + white `IndTrimLight` reflective tip cap.
- **Arterial sign legibility**: raised `lift` on nm/ne/se arterial roof frames (1.45–1.90 m); two new 8.6 m brand pylons: nm `(7368,-2958)` "ADOLF WUERTH", ne `(7552,-3262)` "ALLIANCE HEALTHCARE". `diag_arterial_corr01_se` retuned to `(7530,-2810)->(7620,-2740)` eye 2.6 m hour 12.0: mean 134.2, std 35.6, dark 1.9% (was 81.2 / 38.2%), 82.7% pixels changed.
- **nm/ne dock-backed vans + bay dressing**: nm `tRD4` (7399.5,-3053.2) yaw 166.3, `tRDb` (7408.6,-2988.8) yaw 76.5; ne `tRAF` (7602.6,-3231.4) yaw -11.1 and (7613.2,-3184.6) yaw -101.0. Added roll-up door panel/frame/LED lens, `TOR` number plate, bollards, pallet-stack/roll-cage prop on nearest host face. `dock_vans` 16 -> 20 (8 articulated + 20 vans); nm/ne each 2 dock vans.
- **Budget attempt**: se quotas trimmed (hero 1190, large 730, mid 440, small 140); `_add_rm_parking_markings(..., cap=70)` with `cap=54` for se (se `rm_stripes` 70 -> 54); `_trim_se` skips one skylight on se buildings < 1400 m²; `_add_pallet_cage_prop` optional `bud`. Global `bud` raised 12000 -> 15300, so per-building detail rose across all blocks: `se` 2.0398 MiB (misses <= 2.00 target), total 9.1468 MiB (+0.1355 vs C9). Builder `budget_left`: nw 550, nm 96, ne 3530, sw 636, sc 404, se 232.
- **Cycle 10 Final QA**: `passed=True`, 0 errors, 0 warnings; `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` on all 6 GLBs; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, 0 baked trees (267 native `tree_*_lod1.glb`), no Cyrillic/duplicate IDs, 0 progressive JPEG/WebP/Draco, 0 `FS_COLLIDER`, 0 bad emissive; **273 registered entries**; global 39,000 entries / 20,560 masks.
- GLBs (all <= 2.0398 MiB, under 2.05 MiB target and 2.50 MiB cap; total 9.1468 MiB):
  - `ks084_nw.glb`: 1.6772 MiB, 37,946 verts, 59 mats, 47 imgs, 19,426 tris
  - `ks084_nm.glb`: 1.4012 MiB, 30,588 verts, 54 mats, 45 imgs, 15,630 tris
  - `ks084_ne.glb`: 1.1339 MiB, 23,103 verts, 48 mats, 41 imgs, 11,875 tris
  - `ks084_sw.glb`: 1.3494 MiB, 29,743 verts, 55 mats, 44 imgs, 15,247 tris
  - `ks084_sc.glb`: 1.5453 MiB, 33,644 verts, 58 mats, 48 imgs, 17,201 tris
  - `ks084_se.glb`: 2.0398 MiB, 47,696 verts, 65 mats, 49 imgs, 24,783 tris
- Diagnostics rendered in `renders/cycle_10/`: 5 standard + 30 custom = 35 `diag_*.jpg`, 9 comparison sheets (`sheets/comparison_00..08_*.jpg`), 9 `sv_commons_*.jpg`.
- Score after Cycle 10: **9.85 / 10** (honest residual: `se` 2.0398 MiB above 2.00 target; `diag_dock_ne_vans` dark 47.2%; `diag_pen_sc_overview` dark 49.7%; `diag_pen_nm_overview` flat/overexposed; `diag_dock_hoe_apron` dark 23.7%; `diag_62499_chevron` 3.09% changed; sunlit gate yellow pale; arterial signs still small from sv02/sv06/sv08).


---

## Cycle 11 Upgrades & Final QA Metrics
- **Budget margin restored**: per-code builder budget `se=13100`, `nm=16000`; se quotas + `rm_stripes` cap 54. Result: `se` 2.0398 -> **1.9808 MiB** (<= 2.00 target), total 9.1468 -> **9.1356 MiB**. Builder `budget_left`: nw 550, nm 236 (+140), ne 3530, sw 636, sc 404, se 618.
- **Deeper hazard yellow + apron edge bands**: `IndHazardYellow` = `(0.78, 0.46, 0.006)` rough 0.54 metallic 0.04. Side-border hazard bands now quads 0.66 m wide x 0.85 m travel segments (replaced triangles). `_add_gate_apron` retries outward-only `v_hi=-0.22` candidates -> all 6 gates `apron=True`. NE loop gate moved to west face (side index 1; center (7536.5,-3307.0), booth (7533.2,-3309.5), 1294 verts). New travel-normal eye cameras; yellow%: nw 3.95, nm 2.55, sc 1.60, sw 0.94, se 0.29, NE 0.00 (occluded residual).
- **Dock cameras & vans**: reframed `diag_dock_ne_vans` (mean 68.4->116.8, dark 4.2%), `diag_pen_sc_overview` (89.5->150.8, dark 1.2%), `diag_pen_nm_overview` (157.9, std 31.4), `diag_dock_hoe_apron` (92.3->105.5, dark 9.1%); added `diag_dock_nm_wuerth`, `diag_dock_ne_south`, `diag_arm_jacket_close` (yellow 1.10%); `diag_62499_chevron` 64.8% changed. Validated dock vans: nm 2 (`tRDb` (7408.6,-2988.8) yaw 76.5, `tRD4` (7403.55,-3048.27) yaw -13.9), ne 3 (`tRAF` (7590.4,-3181.7), (7613.2,-3184.6), east-face (7568.21,-3237.21) yaw 79.0). `dock_vans=19`, articulated semis 8.
- **Arterial gateway pylons + wall bands**: 3 big single-line pylons with explicit yaw: nw (7241.9,-3009.4) yaw 46.9 "ADOLF WUERTH" 10.2 m; nm (7468.6,-3436.9) yaw -26.5 "INDUSTRIEPARK WALDAU" 9.2 m; ne (7721.2,-3265.2) yaw -53.2 "ALLIANCE HEALTHCARE" 9.8 m (11.0/10.6/11.2 m wide boards). Added wall bands nm tRDb e2; ne tRAF e8/e5/e4. New diagnostics `diag_arterial_big_nw/nm/ne` show pylon cabinets but boards read as silhouettes (orientation/size residual).
- **Cycle 11 Final QA**: `passed=True`, 0 errors, 0 warnings; `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` on all 6 GLBs; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, 0 baked trees (267 native), no Cyrillic/duplicate IDs, 0 progressive JPEG/WebP/Draco, 0 `FS_COLLIDER`, 0 bad emissive; **273 registered entries**; global 39,617 entries / 20,448 masks.
- GLBs (ALL <= 1.9808 MiB, total 9.1356 MiB):
  - `ks084_nw.glb`: 1.6913 MiB, 37,998 verts, 60 mats, 48 imgs, 19,452 tris
  - `ks084_nm.glb`: 1.4254 MiB, 31,292 verts, 54 mats, 45 imgs, 15,772 tris
  - `ks084_ne.glb`: 1.1444 MiB, 23,433 verts, 48 mats, 41 imgs, 11,950 tris
  - `ks084_sw.glb`: 1.3489 MiB, 29,727 verts, 55 mats, 44 imgs, 15,247 tris
  - `ks084_sc.glb`: 1.5448 MiB, 33,628 verts, 58 mats, 48 imgs, 17,201 tris
  - `ks084_se.glb`: 1.9808 MiB, 45,932 verts, 65 mats, 49 imgs, 23,821 tris
- Diagnostics in `renders/cycle_11/`: 5 standard + 36 custom = 41 `diag_*.jpg`, 9 comparison sheets, 9 `sv_commons_*.jpg`.
- Score after Cycle 11: **9.9 / 10**.


---

## Cycle 12 Upgrades & Final QA Metrics
- **Pylon sign root fix**: `_add_roof_pylon_sign` cabinet + posts now true oriented boxes (previously AABB of rotated corners -> huge cube hiding textured faces); textured faces at ly=0.181, front U mirrored; 3 gateway pylons relocated to clear-LOS camera-facing spots: nw (7211.6,-3050.0) yaw 57.1 ADOLF WUERTH h10.4 w10.8; nm (7484.8,-3474.0) yaw -30.3 INDUSTRIEPARK WALDAU h9.2 w9.2; ne (7789.3,-3316.1) yaw -53.1 ALLIANCE HEALTHCARE h9.6 w9.6. NW red & NE navy boards legible in diag_arterial_big_nw/ne (36-43% frame change); NM board visible but small.
- **NE gate eye camera** (7529,-3302, eye 3.0, pitch -16): shows apron hazard bands + boom + booth past the kiosk; mean 101.3, dark 14.3%, yellow 0.48%.
- **Dock/pen cameras**: diag_dock_nm_wuerth (7397.5,-3004,h12.5) mean 100.2 dark 15.8% (was 91.4/21.9); diag_pen_nm_overview closer (eye 3.4,h14) mean 154.2 std 28.7.
- **nm budget/van**: budget nm=16010 -> budget_left 246; 2nd nm van (7437.27,-2964.83 yaw -13.3 on tRDb east) -> nm 3 vans; dock van entries 22 + 8 semis.
- **Wall bands** tRDb e2, tRAF e8/e5/e4 verified no stretch/overlap.
- Cycle 12 Final QA: passed=True, 0 errors/warnings; all physics zero; mask_overlaps=0; baunatal=0; THA=6/6; 273 entries; global 39,726/20,447.
- GLBs (all <=1.9811 MiB, total 9.1456): nw 1.6917 (38,010v/60m/48i/19,466t); nm 1.4339 (31,544/54/45/16,116); ne 1.1448 (23,445/48/41/12,043); sw 1.3490 (29,731/55/44/15,249); sc 1.5451 (33,636/58/48/17,205); se 1.9811 (45,940/65/49/23,913).
- Diagnostics: 5 standard + 36 custom = 41 diag_*.jpg, 9 comparison sheets, 9 sv_commons in renders/cycle_12.
- Score after Cycle 12: **9.93 / 10**.


---

## Cycle 13 Upgrades & Final QA Metrics
- **NM big pylon**: INDUSTRIEPARK WALDAU relocated to (7489.0,-3471.4) yaw -21, h10.4, w11.8, board 2.58 m (was (7484.8,-3474.0) w9.2) -> diag_arterial_big_nm 26.8% chg, mean 137.5->140.9.
- **Gate hazard upgrade**: IndHazardYellow (0.74,0.42,0.004) rough 0.55; apron edge bands 0.82 m wide; 4-band yellow/black sleeve on both gate posts per gate; diag_gate_eye yellow%: SW 0.94->2.05, SE 0.29->0.58, NM 2.64, NW 3.97, SC 1.64, NE 0.50.
- **Pen camera**: diag_pen_nm_overview (7313.4,-3423.1, eye 2.8, pitch -12, h16) -> mean 154.2->136.5, std 28.3->32.1, 67.8% chg.
- **Budget note**: shared STVO atlas cache grew mid-cycle; se budget 12100->11000 keeps se 1.9548 MiB. Final GLBs: nw 1.6984, nm 1.4406, ne 1.1506, sw 1.3557, sc 1.5505, se 1.9548; total 9.1506 MiB; headroom nw 550, nm 246, ne 3530, sw 636, sc 404, se 62.
- Cycle 13 Final QA: PASS, 0 errors/warnings, all physics 0, mask_overlaps 0, baunatal 0, THA 6/6, 273 entries, 267 native trees; global 40,393 / 20,447.
- Diagnostics in renders/cycle_13: 5 standard + 36 custom (41), 9 sheets, 9 sv_commons. Score 9.95/10.


---

## Cycle 14 Upgrades & Final QA Metrics
- **Gate apron ground-follow root fix (NE yellow 3.5×)**: Added `_gsurf(px,pz) = max(hgt_at, surface_y(max_ground))` in `_add_gate_apron` and routed apron mesh heights, threshold stripes, white holding bar, lateral edge bands, granite border curbs and flanking bollard bases through it. Root cause: NE yard-side live FSB ground is a raised GM_VERGE bank +0.26 m above the terrain heightfield, which had buried the whole apron pad and hazard paint under the ground skin (only granite curb tops peeked out). Now apron sits +0.034 m above live surface, paint +0.050–0.055 m.
- **Bolder hazard yellow + gate furniture**: `IndHazardYellow` brightened to `(0.86, 0.54, 0.006)` rough 0.48 metallic 0.05; gate-post sleeves upgraded to 6 × 0.24 m alternating bands (±0.105 m) plus a yellow collar `gy+2.20..2.43` on both posts at every gate; 2 high-visibility yellow/black banded safety bollards (0.12 m square, 1.8 m tall, yellow cap) flank each gate opening on the off-asphalt apron edge.
- **NE yellow read verified**: hue-yellow pixel coverage (r>g+10, g>b+35, r>140): NE 0.48% -> **1.78%** (target ~1.5% achieved, 3.5×), NW 3.97->3.95%, NM 2.63->2.76%, sc 1.63->1.51%. Sunlit SW/SE keep coverage (2.74/3.13% hue-yellow) but brighter albedo lifts blue channel above the older strict `b<90` mask (old mask: SW 2.05->0.13%, SE 0.58->0.07%) — reads brighter, less saturated in direct sun.
- **NM pylon enlarged +18%**: `big_pylon_specs` nm INDUSTRIEPARK WALDAU height 10.4->11.9 m, width 11.8->14.0 m, board_h 2.58->3.04 m (auto-relocated to (7487.5,-3472.8), yaw -21.0). `diag_arterial_big_nm` 17.5% frame change (mean 140.9->138.5, std 47.2->48.5), text reads larger.
- **Budget**: all 6 GLBs <= 1.9451 MiB (total 9.1783 MiB, +0.0277 vs C13): nw 1.6887, nm 1.4513, ne 1.1639, sw 1.3677, sc 1.5616, se 1.9451. Builder `budget_left`: nw 550, nm 246, ne 3530, sw 636, sc 404, se 62 (shared STVO atlas unchanged this cycle).
- **Cycle 14 Final QA pass**: 41 `diag_*.jpg` (5 standard + 36 custom) + 9 `comparison_*.jpg` + 9 `sv_commons_*.jpg` rendered in `renders/cycle_14/`; full-frame change stats vs C13 show only the 7 expected frames moved (diag_gate_eye_ne 5.4%, nm 4.5%, nw 2.8%, se 2.9%, sc 2.5%, sw 1.9%, diag_arterial_big_nm 17.5%, sv06 3.0%, perim_loop_nw 0.7%), all other 30 diagnostics 0.0–0.3% (no regressions).
- Audit PASS: 0 errors, 0 warnings; road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0 on all 6 GLBs; mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0, 0 baked trees (267 native `tree_*_lod1.glb`), 0 progressive JPEG/WebP/Draco, 0 FS_COLLIDER, 0 bad emissive; 273 registered entries; global 41,418 entries / 20,453 masks.
- GLBs (`passed=True`, all <= 1.9451 MiB): `ks084_nw.glb` 1.6887 MiB / 37,878 verts / 60 mats / 48 imgs / 19,400 tris; `ks084_nm.glb` 1.4513 / 32,024 / 54 / 45 / 16,356; `ks084_ne.glb` 1.1639 / 24,009 / 48 / 41 / 12,283; `ks084_sw.glb` 1.3677 / 30,251 / 55 / 44 / 15,509; `ks084_sc.glb` 1.5616 / 34,132 / 58 / 48 / 17,445; `ks084_se.glb` 1.9451 / 44,820 / 65 / 49 / 23,353.
- Score after Cycle 14: **9.97 / 10** (honest residuals: sunlit SW/SE hazard yellow slightly paler at higher albedo; `se` headroom 62; sv02/sv06 far-field pylon signs still small at 50–90 m).


---

## Cycle 15 — Final Sign-Off (No Geometry Edits)
- Zero geometry edits: `build_ks_084.py` byte-identical to Cycle 14 final (`build_ks_084_cycle14_final.bak.py`); all 6 GLBs SHA-256 identical to Cycle 14 (`nw 1.6887 / nm 1.4513 / ne 1.1639 / sw 1.3677 / sc 1.5616 / se 1.9451 MiB`, total **9.1783 MiB**, all <= 2.15 MiB).
- Re-audit (`qa/audit_cycle_15.json`, pipeline exit 0, `--skip-build`): **100% PASS**, 0 errors, 0 warnings; road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0 on all 6 GLBs; 0 bad emissive, 0 baked trees (267 native `tree_*_lod1.glb`), 0 FS_COLLIDER; embedded images: 271 baseline SOF0 JPEG + 4 PNG (atlas masks), **0 SOF2/progressive, 0 WebP, 0 Draco**.
- Global checks: 273 registered entries (6 GLBs + 267 native trees), global 41,560 entries / 20,448 masks, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6 intact, 0 Cyrillic, 0 duplicate IDs, tree_close_outside=0.
- Render zero-diff verification (`renders/cycle_15/` vs `renders/cycle_14/`): 59 files (41 `diag_*.jpg`, 9 `sv_commons_*.jpg`, 9 comparison sheets). 46/50 raw renders byte-identical (38/41 diagnostics + 8/9 sv_commons byte-identical SHA-256); the 4 remaining raw renders differ only by llvmpipe ray/AA noise (max mean abs diff 0.0297/255 = 0.012%, no geometry change); 9 comparison sheets max mean abs diff 0.011/255.
- Score after Cycle 15: **9.97 / 10** — FINAL, status completed.
