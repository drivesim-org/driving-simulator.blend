# KS-037 — DEZ Einkaufszentrum / Niederzwehren Nord

## Sector Summary
- **Tier**: 2 | **District**: Niederzwehren
- **bbox_world**: `[4400, 5350, -4250, -3700]` | **anchor_xz**: `[4950, -3975]` | **terrain_y**: 143.2–175.8 m
- **Supersedes**: `['kassel_dez_einkaufszentrum', 'kassel_niederzwehren_north_frankfurter']`
- **Key features**: DEZ Einkaufszentrum (38,503 m2 U-shaped mall), Leuschnerstraße, Frankfurter Straße B3 tram corridor, NE/SE commercial & retail halls (ekom21, GDW, Burger King, Möbel Schaumann, KiK, TEDi), SW schools/retail (Comenius-Schule, Stadtteilbibliothek, PENNY, dm).

## Reference Analysis
- **Aerial DOP20 & street photos (commons_01/03/05/06)**:
  - **DEZ Einkaufszentrum**: Dominant U-shaped shopping center occupying x=[5005..5222], z=[-4055..-3782] (~217x277m, height 10.65m). Flat roof with long glazed skylight ridges and rooftop HVAC deck; west wing faces Frankfurter Straße B3; north wing along the northern perimeter; east wing extends south to z=-4005 around an open south-east courtyard/plaza.
  - **DEZ facades**: Light cream/warm-grey cladding bands, continuous glazed shopfront ribbons, aluminum mullions, red/white "DEZ" entrance signage, projecting glazed entrance canopy/rotunda, inner courtyard with paving, planters, benches, trees and DEZ pylon.
  - **Frankfurter Straße B3 / tram corridor**: Diagonal NW–SE across the sector from (4729,-3701) to (5001,-4240), with KVG tram tracks, overhead catenary, NVV stops and bus shelters.
  - **Leuschnerstraße / Credéstraße**: East–west corridor near z=-4150..-4230 connecting to Frankfurter Straße, serving NVV stops (Leuschnerstraße, DEZ-Einkaufszentrum).
  - **West & NW residential fabric**: Dense 2–4 story plastered apartment houses, gabled/hipped roofs, balconies, ground-floor shopfronts along Frankfurter Straße.
  - **SW schools/retail**: Johann-Amos-Comenius-Schule (108x34m gabled), Turnhalle & Schwimmbecken, Stadtteilbibliothek, PENNY (gabled retail), dm (flat).

## Cycle 1 Build Partition (5 sub-block GLBs <= 2.20 MiB each)
1. `ks037_dez_mall_core.glb`: Bespoke DEZ U-shaped mall (north main block, west wing, east wing), glazed entrance rotunda, north & west & courtyard entrances, red/white DEZ signage, rooftop skylights & HVAC, south-east courtyard plaza, parking bays, NVV pylon, hedges, trees + remaining NE buildings (`x>=4960, z>=-4085`).
2. `ks037_se_commercial.glb`: SE commercial blocks (`x>=4960, z<-4085`) — ekom21 KGRZ Hessen, GDW, Burger King, Möbel Schaumann, retail warehouses, Credéstraße/Leuschnerstraße curbs, NVV stops, shelters, crossings, trees.
3. `ks037_nw_b3_corridor.glb`: NW residential & Frankfurter Straße north corridor (`x<4960, z>=-3910`), curbs, lamp rows, StVO signs, crossings, hedges, trees.
4. `ks037_w_central_commercial.glb`: West-central blocks (`x<4960, -4075<=z<-3910`) — Elan, commercial blocks, Frankfurter Straße mid-section, NVV stops, trees.
5. `ks037_sw_leuschnerstrasse.glb`: SW blocks (`x<4960, z<-4075`) — Comenius-Schule, Turnhalle, Stadtteilbibliothek, PENNY, dm, Leuschnerstraße curbs, stops, trees.

## Cycle 1 QA Results (PASS, score 5.9/10)
- 5 GLBs, all audit PASS (`exit 0`), Tier-2 size limit 2.50 MiB: 1.689 / 1.732 / 2.038 / 2.123 / 2.094 MiB (total 9.68 MiB, 184,648 verts, ~91k tris, 438 buildings, 90 native trees).
- FSB checks across all 5 GLBs: `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`; components 1415 / 1166 / 2214 / 2076 / 1649.
- Registration: PASS — 95 sector entries (5 GLBs + 90 native `tree_*_lod1.glb` entries), supersedes `kassel_dez_einkaufszentrum` + `kassel_niederzwehren_north_frankfurter`. Global: 12,296 entries, 16,054 masks, 0 overlaps, Baunatal 0 overlaps, sacred THA 6/6.
- Settled tiers below Tier-2 audit limit: all `<= 2.20 MiB` compact target (nw/w/sw near cap; Cycle 2 must free vertex budget by trimming side-face window detail on residential blocks before adding tram/curb/tree geometry).

## Cycle 2 Build & QA Results (PASS, score 6.9/10)
- All 5 GLBs rebuilt and compacted strictly under the 2.20 MiB target: `ks037_dez_mall_core.glb` 2.195 MiB (44 trees), `ks037_se_commercial.glb` 2.144 MiB (46 trees), `ks037_nw_b3_corridor.glb` 2.197 MiB (52 trees), `ks037_w_central_commercial.glb` 2.134 MiB (46 trees), `ks037_sw_leuschnerstrasse.glb` 2.145 MiB (50 trees). Total 10.816 MiB, 231,658 build verts, ~126,961 tris, 438 buildings, **238 native trees** (up from 90).
- Audit PASS (`audit_cycle_02.json`): `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, registration PASS (243 entries incl. 238 trees), global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`).
- Cycle 2 architectural upgrades delivered:
  1. **DEZ Mall Core**: south/west wings upgraded with charcoal arcade base piers, dark recessed shopfront panels, projecting aluminum canopy slabs, upper multi-bay ribbon glazing with deep shadow reveals & mullions, vertical pilasters; east wing differentiated as darker graphite service/cinema wing with `GarageDoorSteelDE` loading docks, vent louver bays, dark canopy & 4 rooftop cooling towers; tall glazed entrance rotunda (r=4.1m, 8.25m drum) with two-story curtain glazing, floor spandrel ring, bold red brand band, ribbed conical glass skylight, curved glass/steel entrance canopy with columns & large `DEZ EINKAUFSZENTRUM` fascia.
  2. **Frankfurter Straße B3 Transit Corridor**: flush standard-gauge `RM_TramRailSteel` rail pairs for all FSB `tram_rails` (lift +0.016 m), `CatenaryMastDE` masts + cantilever arms + diagonal braces + `CatenaryWireDE` contact/span wires along Frankfurter Straße & Lossetalbahn, 2 raised Leuschnerstraße tram platforms (`block_warm_de` deck, yellow tactile safety edge, granite skirts), 10 `RM_ZebraStripeDE` zebra crossings across all blocks, and smooth road-edge curbs validated via `smooth_road_edge_y` (step <= 0.016 m, curvature <= 0.06 1/m).
  3. **ekom21 Crescent**: continuous 2-story blue-tinted curtain wall ribbon (`DezGlassBlueDE` + dark shadow reveals + aluminum mullions/transoms), full-perimeter `KomEkomBlueDE` brand fascia, vertical blue corner fins, dual `ekom21` signs, rooftop HVAC & skylight banks.
  4. **Parking & Cars**: `add_parking_cars_auto` scans verified flat asphalt-free 16x5.2 m aprons and places across all 5 blocks 10 marked parking bays with 24 detailed parked cars (`sedan/wagon/van`, 0 wheel sink).
  5. **Residential Upgrade**: balconies (slab, parapets, handrail) on ~12% of multi-floor apartments; gabled roof dormers on ~30% of eligible houses; denser native tree canopy (238 trees, min_sep=6.9m, 1.5m off asphalt).
  6. **NVV SW Shelter**: relocated to verified clear `(4910.6, -4126.4, yaw=60°)`.

## Cycle 2 Critique Focus (for Cycle 3)
- DEZ rotunda/south atrium: widen into integrated multi-bay glazed atrium with recessed entrance doors & lit shop interiors; broaden curved canopy glass.
- Catenary: denser symmetric masts, thicker/more visible contact wire + registration arms.
- Sidewalk aprons: add 1.6–2.2 m lightweight paver sidewalk strips behind smooth curbs along Frankfurter Str. & Leuschnerstr.
- DEZ roof: brighter continuous skylight/white membrane bands to match DOP20 brightness; verify NE roof extensions.
- ekom21 SE corner projecting entrance portico with glass doors + blue canopy sign.
- Residential side-face window count polish on visible corridor houses within 2.20 MiB cap.
- Perpendicular parking rows + 10–15 more cars in DEZ north/east aprons.
- Tram platform furniture: compact glass shelter, low bench & stop H-sign on raised platforms.

## Cycle 3 Build & QA Results (PASS, score 7.7/10)
- All 5 GLBs rebuilt and strictly under the 2.20 MiB compact Tier-2 target: `ks037_dez_mall_core.glb` 2.135 MiB (44 trees, 43,108 verts, 26,952 tris), `ks037_se_commercial.glb` 2.175 MiB (46 trees, 39,126 verts, 22,380 tris), `ks037_nw_b3_corridor.glb` 2.169 MiB (52 trees, 53,199 verts, 27,834 tris), `ks037_w_central_commercial.glb` 2.127 MiB (46 trees, 47,192 verts, 24,834 tris), `ks037_sw_leuschnerstrasse.glb` 2.155 MiB (50 trees, 48,829 verts, 25,377 tris). Total 10.761 MiB, 231,454 build verts, ~127,377 tris, 438 buildings, **238 native trees**.
- Audit PASS (`audit_cycle_03.json`): `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` on all 5 GLBs; registration PASS (243 entries incl. 238 trees), global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`).
- Cycle 3 architectural upgrades delivered:
  1. **DEZ South Atrium & Curved Canopy**: Replaced small conical rotunda with a 42 m-wide 5-bay recessed multi-story glazed atrium (`x 5078..5120, z -3794..-3789.4`) integrated into the main south facade: dark recessed arcade backing, 5 bays of 2-story curtain glazing with aluminum transoms and sub-mullions, red header brand frieze, 3 central bays with double glass entrance doors + pull handles, glazed pitched clerestory ridge skylight, skyline DEZ fascia, paved entry plinth, and a 56 m-wide curved glass-and-steel canopy projecting 9.6 m south on 4 slender support columns with DEZ main fascia.
  2. **Dense Symmetric Tram Catenary**: Doubled mast density to 36 masts across 5 blocks (`B1=7, B2=8, B3=7, B4=8, B5=6`) placed symmetrically on both sides of Frankfurter Str. & Lossetalbahn where clear; added registration bars, droppers, thickened diagonal steady arms, and dual thick contact (+5.85 m, 0.11 m ribbon) & messenger (+7.20 m, 0.084 m ribbon) wires plus cross-span wires.
  3. **Granite/Paver Sidewalk Aprons**: Smooth road-edge curbs (`max_edges=10/12`, `curb_wavy=0`) now emit 1.75 m `granite_de` paver sidewalk aprons with buried outer skirts behind the curb along asphalt-free segments (12 smooth curbs + partial aprons across B1–B5).
  4. **Bright DEZ Roof & Double-Row Skylight Banks**: Main/west DEZ roofs upgraded to bright `DezRoofBrightDE` membrane (`RGB 0.78`) with double-row wide `DezSkylightWhiteDE` white-framed skylight banks and brighter `DezGlassSkyDE` glazing, matching DOP20 roof brightness while east wing remains dark graphite/cooling towers.
  5. **ekom21 SE Entrance Portico**: Added projecting SE-corner glazed entrance portico on edge16 near v11 `(5300.8,-4235.8)` with blue-tinted glass vestibule walls, aluminum mullions, central double glass entrance doors + pull handles, projecting blue canopy slab and bold `ekom21` canopy sign.
  6. **Vertex Budget Compression**: Merged DEZ mullion strips and trimmed non-hero window emitters to main + longest side face on `<240 m²` buildings, keeping all 5 GLBs strictly `<= 2.20 MiB`.

## Cycle 3 Critique Focus (for Cycle 4)
- DEZ south atrium: add brighter interior shop glow / display backing behind entrance bays and slightly larger/higher-profile DEZ canopy fascia.
- Sidewalk aprons: increase coverage along Leuschnerstr. (B2 had only 1 smooth curb) & Frankfurter Str. primary edges by trimming further unused secondary window/pilaster vertices.
- ekom21 SE portico: fix minor grade step at north tip of portico (per-corner ground max), enlarge blue canopy sign to ~5.8×1.35 m with interior vestibule backlight.
- Residential side-face windows: restore 1-bay top-floor windows on corridor-facing houses (`area >= 140 m²`) within 2.20 MiB cap.
- Tram platform furniture & parking: add compact glass shelter, bench & H-stop sign on raised Leuschnerstr. platforms; add perpendicular bays + 10–12 cars in DEZ north/east aprons.
- Catenary contrast: slightly brighten mast/wire contrast and ensure continuous bilateral mast spacing along full corridor.

## Cycle 4 Build & QA Results (PASS, score 8.6/10)
- **Root Cause Fixed (`radius` streaming cull at overview)**: C++ `LandmarkRenderer::update` uses `effR = radius * radiusScale` (`radiusScale=1.15` on High). Cycle 3 had `radius=285 m` (effR 328 m) for DEZ vs overview camera distance 667.9 m and 827.6 m for SE commercial — so 4 of 5 KS-037 GLBs were unloaded in the 45° overview, exposing the stock pale-grey FSB box `idx=457`. Cycle 4 sets `HDR_RADIUS = 1050.0` (effR 1207.5 m > max district distance 828 m) on all 6 GLBs, so ALL 6 stream in at overview distance while LRU still keeps nearest 72/96 active in gameplay.
- **Split to 6 Disjoint GLBs (edge-to-edge, 0 gaps/overlaps, all <= 2.20 MiB)**:
  - `ks037_dez_mall_core.glb` — 1.838 MiB, 64 mats, 38,516 audit verts (~19,282 tris), 1,740 comps, 15 native trees, mask `x 4990..5235, z -4065..-3768`
  - `ks037_ne_b3_forecourt.glb` — 1.371 MiB, 46 mats, 21,096 audit verts (~10,646 tris), 539 comps, 34 native trees, 4 disjoint masks covering remainder of old B1
  - `ks037_se_commercial.glb` — 2.155 MiB, 69 mats, 45,601 audit verts (~22,464 tris), 1,447 comps, 46 native trees
  - `ks037_nw_b3_corridor.glb` — 2.164 MiB, 48 mats, 56,057 audit verts (~27,994 tris), 1,923 comps, 52 native trees
  - `ks037_w_central_commercial.glb` — 2.149 MiB, 69 mats, 50,685 audit verts (~25,380 tris), 1,904 comps, 46 native trees
  - `ks037_sw_leuschnerstrasse.glb` — 2.117 MiB, 67 mats, 50,589 audit verts (~25,039 tris), 1,522 comps, 50 native trees
- Total: 6 GLBs, **11.79 MiB**, 262,544 audit verts, **243 native trees**, **49 parked cars** (33 in DEZ hero lot/courtyard + 16 across other blocks), 425 building boxes.
- Audit PASS (`audit_cycle_04.json`): `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` on all 6 GLBs; registration PASS (249 entries), global PASS (`mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`).
- Cycle 4 architectural upgrades:
  1. **DEZ Roof Architecture & Overview Visibility**: Bright `DezRoofBrightDE` center fields with dark `DezRoofGravelDE` perimeter frames + `DezRoofZoneDE` margin strips; pitched gabled blue-tinted `DezGlassSkyDE` skylight ridges on deep `DezPanelDarkDE` steel plinths with white ridge caps, white gable ends & cross ribs; dark `DezHvacGreyDE` rooftop penthouses + red rooftop `DEZ` sign frames; east wing dark graphite roof with 2 louvered cooling-tower banks (3 fan stacks each) + roof penthouse + narrow monitors.
  2. **DEZ Parking Lot, Courtyard & Forecourt Life**: 24 explicit FSB-verified parking bays (3 stalls each) across south forecourt, inner courtyard and east apron; **33 parked cars** (compact + detailed hero cars, zero wheel sink); 4 steel cart corrals; 6 double-head parking-lot light poles; 3 granite-curbed planted tree islands; 3 DEZ directional totems; 3 forecourt zebra crosswalks toward the South Atrium.
  3. **DEZ South Atrium Interior**: Warm lit shop display planes & concourse frieze behind lower curtain glass, backlit entrance sidelights, widened main `DEZ EINKAUFSZENTRUM` canopy fascia (14.8×2.05 m) & skyline sign (13.0×1.95 m).
  4. **ekom21 SE Portico**: Terrain-conformant per-corner floor slab, buried step skirts, grade-safe glazed walls, warm lit interior vestibule backing, frame stiles/rails, enlarged 5.8×1.35 m blue `ekom21` sign.
  5. **Commercial & Residential Depth**: `enrich_commercial_building` ribbon glazing + asphalt-clear canopies + brand signs on NE/W-central commercial halls; 1-bay top-floor windows on secondary faces of >=170 m² residential buildings; brightened `CatenaryMastDE`/`CatenaryWireDE`.
- Dedicated DEZ aerial diagnostics rendered: `renders/cycle_04/diag_dez_hero_aerial.jpg` and `renders/cycle_04/diag_dez_courtyard_aerial.jpg` (confirm `lm=8/8` and `10/10` active landmarks).

## Cycle 4 Critique Focus (for Cycle 5)
- Overview 45° DEZ skylights: enlarge 2-3 central skylight ridge banks to ~3 m width & bigger rooftop `DEZ` lettering for even stronger 790 m readability.
- Smooth curb coverage on Leuschnerstr. (B2 only 1 smooth curb, B3/B4/B5 2 each): add explicit verified-flat curb runs along named residential/secondary edges.
- Tram platform furniture: ultra-narrow 1-bay shelter/bench/H-sign sitting strictly inside pad=0.15 clear platform strip (previous 2.65 m shelter overhung asphalt → road_hits=51, reverted).
- NE east lot (x 5310..5345) cross-forecourt cars & signage.
- Dusk emissive/spec contrast on DEZ signage & atrium interior.

## Cycle 5 Build & QA Results (PASS, score 9.0/10)
- **6 Disjoint GLBs (all <= 2.20 MiB, edge-to-edge masks unchanged, 0 gaps/overlaps)**:
  - `ks037_dez_mall_core.glb` — 1.853 MiB, 67 mats, 38,568 audit verts (19,308 tris), 1,760 comps, 15 trees
  - `ks037_ne_b3_forecourt.glb` — 1.5648 MiB, 65 mats, 26,232 audit verts (13,276 tris), 795 comps, 34 trees
  - `ks037_se_commercial.glb` — 2.1108 MiB, 69 mats, 44,177 audit verts (21,838 tris), 1,428 comps, 59 trees
  - `ks037_nw_b3_corridor.glb` — 2.1679 MiB, 48 mats, 56,181 audit verts (28,056 tris), 1,925 comps, 52 trees
  - `ks037_w_central_commercial.glb` — 2.1598 MiB, 69 mats, 51,009 audit verts (25,542 tris), 1,904 comps, 46 trees
  - `ks037_sw_leuschnerstrasse.glb` — 2.1519 MiB, 67 mats, 51,649 audit verts (25,569 tris), 1,523 comps, 68 trees
- **Totals**: 12.0082 MiB, 267,816 audit verts (~133.6k tris), 385 mats, 9,335 comps, 435 assigned buildings (+ bespoke DEZ), **274 native trees**, **69 parked cars** (35 marked bays + scatter), 8 explicit flat curbs + 8 smooth curbs, 2 tram platforms with 1-bay deck furniture.
- Audit PASS (`audit_cycle_05.json`): `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `bad_emissive_count=0` on all 6 GLBs; registration PASS (280 entries = 6 GLBs + 274 trees), global PASS (`mask_overlaps=0`, `baunatal_redzone_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, `cyrillic=false`).
- Cycle 5 architectural upgrades delivered:
  1. **DEZ Skylight & Signage Legibility**: 2 central gabled skylight ridge banks widened to ~3.2 m span (`xs±14.2`, ridge `ry+1.98`) using bright `DezSkylightBrightDE` (`0.86,0.93,0.97`) with thicker white caps/ribs; higher-contrast roof/glass materials; new bold 512x256 `SignDezRoofDE`/`SignDezRoofKasselDE` maps (190 px "DEZ" + subtext) on 3 rooftop fascia signs (10.8x2.30 m) + 2 flat roof-plane lettering quads (15.0x7.0 m).
  2. **Explicit Verified-Flat Granite Curbs**: `add_explicit_flat_curbs()` samples FSB `road_edges` and re-validates `smooth_road_edge_y` (`pad_clear=0.10`, `max_step=0.014`, `max_curv=0.055`) before emitting smooth `granite_de`/`BordsteinGranitDE` curb runs + optional 1.55 m granite apron; 8 explicit runs across SE (2), NW (2), W-central (2), SW (2) + 8 smooth curbs, vertex budgets split 1550/1550 to stay <= 2.20 MiB.
  3. **Tram Platform Deck Furniture**: `add_deck_tram_shelter_and_furniture()` seats 2 ultra-narrow 1-bay glass tram shelters (body 2.30x1.04 m, roof 2.62x1.34 m, glass back/end panels, steel rails, timber bench, timetable panel), standalone bench, and slim NVV H-stop pylon strictly inside the 1.8 m deck clear strip (`|dn|<=0.90`, `pad=0.15`, PLAT 0 origin `(4987.57,-4231.36)`, PLAT 1 origin `(4959.30,-4193.30)`, su≈15.8–21.9) with 0 asphalt overhang; tactile strip moved to road-facing edge; removed legacy skewed shelter/pylon/bench coords.
  4. **NE East Parking Forecourt**: 3 explicit validated bays (`NE_E1`, `NE_R2`, `NE_E3` -> 9 cars) + 11 flat scatter compact cars with wheel-footprint sampling (`y0=gmin+0.020`, 0 sink/levitation); 4 directional DEZ totems, 4 steel cart corrals, 2 double-head lot lamps; `occ` reserved.
  5. **Dusk Emissive Polish & Outer Trees**: GLB material `emissiveFactor` patched and verified in exported JSON: DEZ main/entrance/corner/park signs, roof signs (1.15,0.09,0.09), REWE green, `DezInteriorWarmDE`/`DezInteriorLightDE`, `DezGlassBlueDE`/`DezGlassSkyDE`/`DezSkylightBrightDE` subtle blue-white glow, `ShopSign_ks037_ekom21` blue; `SpandrelPanelDE`/`GarageDoorSteelDE` non-emissive (`bad_emissive_count=0`). Added 13 outer Leuschnerstr. trees in NE/forecourt + 18 in SW (+31 -> 274 native trees).
- Dedicated Cycle 5 renders: `renders/cycle_05/diag_dez_hero_aerial.jpg`, `diag_dez_courtyard_aerial.jpg`, `diag_ne_east_lot_aerial.jpg`, `diag_tram_platform_01.jpg`, `diag_tram_platform_02.jpg`, `diag_dez_dusk_street.jpg`, `diag_dez_dusk_aerial.jpg` (all `ok`).

## Cycle 5 Critique Focus (for Cycle 6)
- Boost roof-plane DEZ lettering legibility from low 45° overview angles (larger/higher-contrast roof bands or dimensional parapet steel letters).
- Extend dusk emissives to secondary retail fascias (Möbel Schaumann, GDW, Burger King, PENNY, dm), retail ground-floor shop-window glow planes, and street/lot lamp heads.
- Consider a slightly longer 2-bay low-profile (<=1.3 m deep) tram shelter canopy with brighter frame/glass and illuminated departure totem face strictly within `|dn|<=0.90`.
- NE east lot: add painted aisle/arrow markings and additional flat-seated rows near x 5310..5325; verify totem/corral bases at slope transitions.
- Widen sidewalk aprons to ~1.8–2.0 m where budget allows and add curb returns at the 3 main Leuschnerstr. intersections.
- Add residential facade variation (dormers, balconies, pilasters, palette diversity) on corridor-facing west houses within 2.20 MiB cap.
- Refine DEZ south atrium canopy soffit brightness and column profile vs commons_05 reference.

## Cycle 6 (2026-12-19)
**Audit**: PASS (100%, `audit_cycle_06.json`). 6 GLBs / 280 entries incl. 274 native trees; `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `bad_emissive_count=0` on all 6; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, `cyrillic=false`.
- **GLBs (all <= 2.20 MiB)**:
  - `ks037_dez_mall_core.glb` — 2.089 MiB, 79 mats, 43,021 verts (21,676 tris), 1,935 comps, 15 trees
  - `ks037_ne_b3_forecourt.glb` — 1.6633 MiB, 70 mats, 28,462 verts (14,386 tris), 956 comps, 34 trees
  - `ks037_se_commercial.glb` — 2.1758 MiB, 71 mats, 45,409 verts (22,480 tris), 1,468 comps, 59 trees
  - `ks037_nw_b3_corridor.glb` — 2.1554 MiB, 49 mats, 53,303 verts (26,564 tris), 1,912 comps, 52 trees
  - `ks037_w_central_commercial.glb` — 2.0913 MiB, 71 mats, 48,702 verts (24,354 tris), 1,925 comps, 46 trees
  - `ks037_sw_leuschnerstrasse.glb` — 2.1448 MiB, 69 mats, 47,633 verts (23,597 tris), 1,630 comps, 68 trees
- **Totals**: 12.3196 MiB, 266,530 audit verts (~133.1k tris), 409 mats, 9,826 comps, 435 assigned buildings (+ bespoke DEZ), **274 native trees**, **76 parked cars**, 9 explicit flat curbs + 8 smooth curbs, 2 tram platforms with 2-bay low-profile deck canopies.
- Cycle 6 architectural upgrades delivered:
  1. **Rebuilt Iconic DEZ Main Entrance Portal (`add_dez_main_portal`, east face of west wing x≈5066–5069, z -3995.6..-4029.0)**: calibrated sloping roofline (4.15 m at south wall edge → 13.15 m north graphite pylon); south light-grey panel wing with 3 tall dark-framed recessed cutout bays (blue glass, warm-lit retail display, stone sills) + purple `GERRY WEBER` fascia (`SignGerryWeberDE`); dark chocolate-brown horizontal HPL-slatted portal wall (`ShopSign_ks037_dez_portal_wood`, 16 slats/4 m, brightened wood tones) with corner fins; twin bold bright-yellow diagonal accent stripes (0.42 m thick, slope ~0.27); giant 3D sky-blue oval `d|e|z` medallion (Rx 2.46, Ry 3.22 = 4.9×6.4 m, textured 32-seg fan + solid blue rear/rim + white ring, 0.34 m proud); peaked/chevron bright-yellow cantilevered canopy (z -4005.2..-4015.8, depth 2.0→4.5→2.0 m, top 2.15→2.90→2.15 m, 0.56 m thick, LED soffit strips) on 3 slim dark columns; 4-bay sliding glass entrance with warm-lit interior panels proud of glass, anthracite frames/transom/mid-rail, aluminum handles, LED threshold; 4 granite plaza aprons; 4 flagpoles with DEZ flags.
  2. **Sign Font Fix**: builder-local `_load_font` probes `/usr/share/fonts/TTF/DejaVuSans-Bold.ttf` (+ Liberation/Roboto) instead of mapkit's missing path (which fell back to 10 px bitmap) — all sign textures regenerated with bold legible lettering; new `make_dez_disc_tex` (212/196/206 px white d/e/z + slanted slash bars on sky-blue radial field).
  3. **Dusk Emissive Upgrade**: `finalize_block` now sets `emissiveTexture = baseColorTexture` on all `ShopSign_*` materials so artwork glows in true colour at dusk; extended `_auto_dusk_emissive_for` to secondary retail fascias (Möbel Schaumann, GDW, Burger King, PENNY, dm, REWE, ekom21, GERRY WEBER, etc.), `ShopWindowGlowDE` lit display planes in `emit_shopfront`, `LampHeadLEDDE` lenses on street lamps/double lot poles, `DezRoofLetterRedDE`, portal yellow/disc/interior; `SpandrelPanelDE`/`GarageDoorSteelDE` strictly 0.
  4. **Dimensional Rooftop DEZ Steel Letters**: `add_dez_parapet_letters` 3D red block letters on west, south, north parapets for 45° overview.
  5. **2-Bay Low-Profile Tram Canopies**: 5.72×1.24 m glass/aluminum roof on 6 posts, glass back/end/wind screens, integrated bench, departure totem, NVV pylon inside `|dn|<=0.90`.
  6. **NE East Lot & Corridor Variety**: bays `NE_E4..NE_E8` (x 5313..5343; `NE_E6` at 5328), 5 painted directional arrows, 12 scatter cars; extended explicit flat curbs (Leuschnerstr. junction returns); residential palette diversity (idx%5/7), balconies (idx%12), gable dormers (idx%9).
- **Cycle 7 Focus**: detailed sculpted cars in front of portal, disc cyan brightness + GERRY WEBER fascia size, colorful banner flags, remaining curb/apron runs, residential pilasters/roofline rhythm within MiB caps, atrium canopy soffit polish.

## Cycle 6 Addendum — GDW Frankfurter Strasse 227b Hero (KS-036 Cycle 5 QA)
- `add_gdw_villa_227b(scene, occ)` in `build_ks_037.py` builds the GDW villa on the real `Building_DEHE06180000K5qr` OBB (centre 5011.114,-4203.695; `GDW_T` along facade C->B, `GDW_N` toward street; `Pw(t,n)` helper; eave +6.40 m, ridge +12.52 m at n=-5.265). Skipped in the generic loop via `GDW_SKIP_IDS`.
- Photoreal THA7 atlas override + `normalize_tha7_uvs()` added to KS-037 `register_custom_materials` / `finalize_block`.
- Backdrop trees appended to `ALL_TREES` in block 2; 2 blocking trees removed.
- `refs/sv_camera_truth.json` `commons_06` calibrated (hdg 149.33, pitch 3.96, vfov 17.474, eye 2.38).
- Final GLBs: dez_mall_core 2.040, ne_b3_forecourt 1.612, se_commercial 2.084 (70 trees), nw_b3_corridor 2.186, w_central_commercial 2.145, sw_leuschnerstrasse 2.129 MiB; 285 native trees; all physics gates 0; audit 100% PASS.

## Cycle 7 Updates (PASS 100% — sector score 9.1 / 10; GDW view ~8.7)
- **GDW 227b tonality**: `finalize_block` patches HDR `baseColorFactor` via `_GDW_BOOST` (plaster [2.85,2.30,1.62], roof_clay_de [2.95,4.90,6.80], timber [0.94,0.72,0.44], ridge [0.62,0.36,0.28], balcony rail, fence steel, warm timber). Engine render: wall (169,168,164), roof (158,98,65), annex (80,79,70) vs reference (166,166,162)/(171,114,100)/(77,73,61).
- **Dormer fix**: compact arched dormer cheeks + clay cap sloping DOWN (`dm_cap_slope=0.50`) to meet the main roof 0.8-2.4 m behind (`dm_n_back`), replacing the twisted wedge to the ridge.
- **Tree streaming**: `_boost_tree_radius_ks037()` re-registers KS-037 entries with `radius: 110.0` on all 285 native `tree_*_lod1` entries (kbk default was 24 m => effR 27.6 m at High). sv_commons_06 now loads `lm=48/48`; backdrop foliage fraction 0.119 -> 0.208.
- **Budgets**: `BLOCK_TARGET_MIB` = 2.08 / 1.65 / 2.12 / 2.10 / 2.10 / 2.10 with extra fallbacks (44px q224, 40px q192).
### Cycle 7 Final GLB Metrics (all PASS)
1. `ks037_dez_mall_core.glb`: 2.0324 MiB, 43,021 audit verts (39,768 struct), 48 imgs, 79 mats, 15 trees
2. `ks037_ne_b3_forecourt.glb`: 1.6137 MiB, 28,462 (23,911), 41 imgs, 70 mats, 34 trees
3. `ks037_se_commercial.glb`: 2.0856 MiB, 49,559 (42,532), 60 imgs, 83 mats, 70 trees
4. `ks037_nw_b3_corridor.glb`: 2.0797 MiB, 53,303 (50,905), 41 imgs, 49 mats, 52 trees
5. `ks037_w_central_commercial.glb`: 2.0155 MiB, 48,702 (46,264), 55 imgs, 71 mats, 46 trees
6. `ks037_sw_leuschnerstrasse.glb`: 2.0720 MiB, 47,633 (45,269), 50 imgs, 69 mats, 68 trees
Total 11.899 MiB, 270,680 audit verts, 285 native trees (radius 110 m), 291 entries; road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, bad_emissive=0, mask_overlaps=0, baunatal=0, sacred_THA=6/6, tree_close_outside=0, cyrillic=False.

## Cycle 8 Updates (PASS 100% — sector score 9.2 / 10; GDW view ~8.9)
- **GDW 227b roof**: `roof_clay_de` boost [3.05,4.50,8.80] -> engine roof (160,94,73) vs photo (171,114,100).
- **Signs**: `ShopSign_ks037_gdw_cube` [1.60,1.60,1.58], `ShopSign_ks037_227b` [1.40,1.40,1.40].
- **Kerbside**: fence t -> 16.4; drop bollards (13.75/16.05, 7.55), kerb lamp post (15.05, 8.15, `LampStripWarmDE` registered here), bin (13.05, 7.95), GDW street sign pole (16.80, 7.75); hedge h 0.95 m.
- **Budgets**: `BLOCK_TARGET_MIB` se 2.09 / nw 2.09 -> final 1.6137 / 2.0155 / 2.0411 / 2.0720 / 2.0797 / 2.0830 MiB; total 11.905 MiB, 271,382 audit verts, 285 trees (r=110).
