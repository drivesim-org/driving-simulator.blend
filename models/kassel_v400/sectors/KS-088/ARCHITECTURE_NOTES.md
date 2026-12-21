# KS-088 — Bettenhausen Ost / Gartenstadt Eichwald (Tier 3, Bettenhausen) — Cycle 1 Notes

## Spatial Overview
- `bbox_world`: `[9600, 11100, -6700, -5300]` (1500 m E–W x 1400 m N–S); `anchor_xz`: `[10150, -6000]`.
- Terrain: valley floor in W/NW ~138–149 m; rises steeply east/south onto the Eichwald hillside to 170–189 m in NE/SE.
- Matched ground truth: 1509 buildings (173 Hesse LoD2 + 1336 OSM), median height ~10.7 m, max 15.4 m LoD2. 10 FSB transit stop places (17 poles), 19 OSM crossings, 0 tram rails.
- Four quadrants around (x = 10350, z = -6000):
  1. **NW (`ks088_nw_gewerbe_sma`)**: Dresdener Straße commercial/industrial strip — Rewe (9913,-6000), ehem. Bahr Baumarkt (9765,-6096, 7618 m2), SMA Gebaeude 65 (9788,-6538), Musikpark A7 (9678,-6389), Wyndham Garden Kassel (10230,-6204), Netto (9949,-6221), dm (9983,-6247), McDonald's, ASB Rettungswache, Hessisches Amt (9737,-6565), Kasseler Werkstatt (10166,-6410), Speeler Weg.
  2. **NE (`ks088_ne_gartenstadt_nord`)**: Gartenstadt Eichwald north + Dahlheimer Weg + Vor dem Osterholz + Am Osterholz + Wichtelbrunnenbad (10952,-6660, 1572 m2). 151 LoD2 + 291 OSM garden-suburb houses/semi-detached/terraces with red clay & slate gable/hip roofs; tall LoD2 landmarks h=15.4 m (10883,-6366), h=13.1 m (10802,-6071), h=12.8 m (10767,-6639), 12.2 m row at (10711–10723, -6423..-6537).
  3. **SW (`ks088_sw_dresdener_ost`)**: Gecksbergstraße, Umbachsweg, Eichwaldstraße residential hillside; chapels cluster at (9710,-5680), Lasertag Kassel (9667,-5543), Rewe parking east edge; mixed detached houses & allotment gardens.
  4. **SE (`ks088_se_eichwald_schule`)**: Jakobuskirche (10476,-5638, 364 m2), Schule Am Eichwäldchen (10573,-5715) & Turnhalle (10573,-5762), Kindergarten (10596,-5814), Rastebergweg, Stellbergweg, Welleroder Straße, Eichwaldstraße; dense hillside villas & bungalows on steep terraced slopes.

## Visual Observations (DOP20 + Street Refs)
- `aerial_dop20.jpg`: West/NW is grey flat-roofed commercial/warehouse halls with large parking aprons along Dresdener Straße (Rewe, Baumarkt, SMA). East/NE/SE is classic Gartenstadt Eichwald: leafy green garden-suburb fabric with small/medium pitched-roof houses, lush private gardens, mature tree canopy, narrow winding streets (Dahlheimer Weg, Rastebergweg, Stellbergweg, Welleroder Straße).
- `commons_01.jpg` (Rastebergweg bus stop): quiet residential street with trimmed hedges, mature linden/oak trees, NVV glass bus shelter & stop pylon, single-family/row houses with light plaster and clay roofs.
- `commons_02.jpg` (Dahlheimer Weg bus stop): garden-suburb stop surrounded by green hedges, trees, cream/ochre plaster houses with pitched roofs.
- `commons_04.jpg` (Am Osterholz): leafy Eichwald roadside with wooden/glass shelter, green gardens.
- `panoramax_02d09ed6.jpg` (Dresdener Straße east, near 11042,-6124): commercial corridor edge with asphalt aprons, signage, light industrial/retail sheds.

## Cycle 1 Plan
- Split into 4 strictly disjoint sub-block GLBs (<= 2.20 MiB each):
  - `ks088_nw_gewerbe_sma.glb` — `[9600..10349, -6700..-6001]`, anchor `(9975, -6350)`
  - `ks088_ne_gartenstadt_nord.glb` — `[10351..11100, -6700..-6001]`, anchor `(10725, -6350)`
  - `ks088_sw_dresdener_ost.glb` — `[9600..10349, -6000..-5300]`, anchor `(9975, -5650)`
  - `ks088_se_eichwald_schule.glb` — `[10351..11100, -6000..-5300]`, anchor `(10725, -5650)`
- Buildings: oriented-rect / polygon matched LoD2+OSM footprints, asphalt-guarded with shrink check; lightweight 3D proud-framed `THA7WindowAtlasDE` windows on all 4 facades (no blank walls), shopfronts/signs & loading bays on named commercial sites, chimneys/dormers on pitched garden-suburb roofs, bespoke church tower/spire for Jakobuskirkche, flat roofs + HVAC for Wichtelbrunnenbad/Schule/Gewerbe halls. Strict vertex budget to keep each GLB <= 2.20 MiB.
- Streetscape: asphalt-guarded granite curb ribbons along Dresdener Straße, Speeler Weg, Dahlheimer Weg, Gecksbergstraße, Welleroder Straße, Rastebergweg; zebra crosswalks at real OSM crossings; NVV glass bus shelters + stop pylons at FSB stop poles; StVO signs, planters, benches, postbox, bollards; trimmed privet hedges (alphaMode MASK); native `tree_*_lod1.glb` trees (> 6 m spacing, off asphalt) across Gartenstadt Eichwald & commercial fringes.

## Cycle 1 Outcome (Audit PASS, Score 4.8 / 10)
- Delivered 4 disjoint GLBs: `ks088_nw_gewerbe_sma.glb` 2.1789 MiB / 46 blds / 18 trees; `ks088_ne_gartenstadt_nord.glb` 2.0379 MiB / 74 blds / 24 trees; `ks088_sw_dresdener_ost.glb` 2.0459 MiB / 84 blds / 24 trees; `ks088_se_eichwald_schule.glb` 2.1657 MiB / 87 blds / 24 trees. 291 buildings total (19.3% of 1509 deduped GT, ~50.1% of footprint area); 90 native trees; 94 registered entries; all physics counters 0; THA 6/6; `mask_overlaps=0`.
- Important map/cache constraints discovered:
  - Cached map `/home/user/.cache/drivesim-map/regions/he/map.json` has `meta.maxX = 11000`, and FSB tile `422` is missing; tile `421` ends at x=11000. Anything at x >= 11000 lies outside loaded FSB/map bounds, so the eastern ~100 m strip of the sector (x 11000–11100) cannot be grounded reliably. Builder skips footprints with any vertex x >= 10990; tree grid bounded to x <= 10980.
  - The 5 `sv_panoramax_*` cameras in `refs/sv_camera_truth.json` project to world x = 11032–11055 (outside `meta.maxX=11000`). `kassel_qa_snapshot` boots at `shots.front()`; with those first, boot fails ("surroundings ... outside") and `render_engine_qa.py` exits 1. Workaround: `qa/cameras_cycle_01_render_workaround.json` puts diagnostic cams first and replaces those 5 with explicit in-bounds `x=10980` (same z/heading); renders in `renders/cycle_01/`, sheets in `renders/cycle_01/sheets/`.
- `diag_corridor_01.jpg` is nearly black (mean luma 18/255) — investigate/replace in Cycle 2.
- Cycle 2 plan: 6–8 sub-block GLBs or lightweight ~30–50 tri background-house pass to reach 800+ buildings; cover all 30 named OSM sites (Rewe, Bahr Baumarkt, SMA Parkhaus / Geb.25, Wyndham, Musikpark, dm, Feuerwehr); 120–180 native trees; 30+ hedge segments; dormers/chimneys/garages/balconies & true LoD2 heights; more street furniture and lamps. Full defect list in `qa/critique_log.md`.

---

## Cycle 2 Outcome — 8-Block Full Coverage, Audit 100% PASS, Score 7.3 / 10

### Sub-block Grid (8 disjoint `<= 2.20 MiB` GLBs, strictly `x <= 10979.2 < 10980`)
| GLB | Bounds (x0..x1, z0..z1) | Anchor | Size MiB | Blds | Tris | Trees | Signs |
|---|---|---|---|---|---|---|---|
| `ks088_n1_gewerbe_west` | 9600..10065, -6700..-5940 | (9832,-6320) | 2.169 | 134/136 | 27,579 | 28 | 13 |
| `ks088_n2_gewerbe_mitte` | 10065..10405, -6700..-5940 | (10235,-6320) | 2.001 | 168/169 | 25,114 | 28 | 5 |
| `ks088_n3_eichwald_mitte_n` | 10405..10680, -6700..-5940 | (10542,-6320) | 1.721 | 223/223 | 21,458 | 33 | 0 |
| `ks088_n4_eichwald_ost_n` | 10680..10979.2, -6700..-5940 | (10830,-6320) | 1.566 | 203/203 | 20,220 | 33 | 1 |
| `ks088_s1_eichwald_west_s` | 9600..10065, -5940..-5300 | (9832,-5620) | 2.061 | 167/168 | 25,497 | 33 | 0 |
| `ks088_s2_eichwald_mitte_s` | 10065..10405, -5940..-5300 | (10235,-5620) | 2.086 | 167/167 | 26,652 | 31 | 0 |
| `ks088_s3_kirche_schule_s` | 10405..10680, -5940..-5300 | (10542,-5620) | 1.614 | 132/132 | 19,358 | 28 | 2 |
| `ks088_s4_eichwald_ost_s` | 10680..10979.2, -5940..-5300 | (10830,-5620) | 1.836 | 211/211 | 22,842 | 33 | 0 |
| **TOTAL** | loaded FSB world `[9600,10979.2,-6700,-5300]` | | 15.05 | **1,405 / 1,409** (99.7%) | 188,720 | **247** | 21 |

- Every GLB has one strict disjoint rectangular mask (`mask_bounds`), 0 overlaps.
- Total vertices 381,547; 1,458 collision boxes (1,351 building, 54 garage, 53 prop); 52 lamps; 10 NVV stop places; 247 mixed native trees (`91 oak, 54 conifer, 53 linden, 49 birch`) via `sc.tree_instances[i]["species"]` injection so `ksh` registers all 4 `tree_*_lod1.glb` assets.
- All 151 LoD2 buildings built with true LoD2 heights; OSM 10.65 m fallback replaced with a deterministic garden-suburb height mix (bungalow 5.7–7.5 m, 2-story 8.0–9.7 m, tall 9.9–11.3 m) and named overrides.
- Named sites: 27 named deduped GT buildings built (Rewe, ehem. Bahr Baumarkt, Musikpark A7, Wyndham Garden, dm, Kasseler Werkstatt, SMA Gebaeude 65, Wichtelbrunnenbad, Jakobuskirche, Turnhalle Schule Am Eichwaeldchen, Netto, Cafe Del Sol, Hessisches Amt, ASB, Sonepar, Euromaster, Stahlgruber, reifen.com, Kersting, McDonald's, Phoenix Wok, Landwehr+Schultz, Konrad Emmeluth, Lasertag, PWK Knoebber, Vermessungsbuero Mai, Sachverstaendigenbuero), plus 3D sign fascias. `SMA-Parkhaus` = clipped 4-bay elevated parking deck (x 9605..9710); `SMA Geb.25` owned by neighbor KS-044 (x 9563.5 < 9600); `Feuerwehr Niestetal` owned by neighbor KS-099 (z -6732.1 < -6700).
- Geometry safety upgrades: dense near-edge asphalt band scan (`[-0.26..+0.26]` every 0.36 m), `_roof_envelope_clear` OBB overhang test with ear-clipped flat polygon fallback, guarded gutters/downpipes/chimneys/dormers/balconies/canopies/lantern, `_add_stvo_sign_clean` grounded sign helper.
- Cycle 2 audit: `qa/audit_cycle_02.json` 100% PASS exit 0; `road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0`; Registration PASS entries=255; Global PASS entries=25969, masks=19208, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`.
- `diag_corridor_01` root cause: FSB stock-tree cluster at the Cycle 1 camera point (4 stock trees 4.0–8.2 m away, 14–23.6 m tall). New in-bounds camera `(10208.4,-5801.3) hdg 17.06` renders clearly (mean luma 110). All Cycle 2 cameras use `qa/cameras_cycle_02_inbounds.json` (explicit `x <= 10980`, `diag_overview_45deg` first); 15/15 shots ok in `qa/render_summary_cycle_02.json`; 10 sheets in `renders/cycle_02/sheets/`.

### Persistent Caveats
- Map cache `meta.maxX = 11000` and missing FSB tile 422 -> eastern strip `x >= 11000` unbuildable; sector geometry clipped to `x <= 10979.2`.
- 5 Panoramax reference photos project to x=11032–11055 (outside map); rendered via explicit `x=10980` clamp preserving z/heading/pitch/vfov/eyeHeight (treated as approximate framing checks only).
- Cycle 3 opportunities: richer street-level facade detail/shopfronts on hero corridors, verify/identify main Schule Am Eichwaldchen building with school sign, move `sv_commons_02/03` camera ~5 m west of the 2 m FSB stock tree, add continuous hedge runs and more fascia signs on lean blocks.

---

## Cycle 3 Outcome — Hero Detail Upgrade, Audit 100% PASS, Score 7.8 / 10

### What Changed in Cycle 3
- **Per-block vertex-budget tiers (`BLOCK_TIERS`)**: targeted deep 3D window frames (proud surround + mullion/transom + deep sill) on street-facing facades; more pitched-roof dormers with glazed casement + gable prism; capped brick chimneys; gutters/downpipes; second fascia sign on hero commercial/civic sites.
- **Jakobuskirche bell tower deepened**: 3D protruding sloped belfry louvre slats (6 per face) with sandstone jambs/lintel/sill, octagonal clock dials (dark rim + white face + 2 hands + hub), Gothic lancet windows at 2 levels, sandstone portals on N/W faces with door seam, stone string course.
- **Schule Am Eichwaeldchen main wing (`way/298414101`)**: identified the unnamed `building=school` OSM polygon; added glazed entrance canopy projecting 2.6 m on 4 white steel posts, `SCHULE AM EICHWAELDCHEN` fascia sign on canopy front + parapet, 4 steel schoolyard bike racks, benches.
- **Churchyard**: 4 terrain-draped granite stone path polylines (`_emit_path_slabs`, buried skirts, strictly asphalt-guarded) + churchyard benches.
- **Wichtelbrunnenbad**: projecting glazed entrance canopy on NW swimming-hall facade with white steel fascia beam and 2 posts buried to ground.
- **Streetscape**: `_safe_parking_bay` with cobble surface + flush `add_parked_car` (Rewe/Bahr/Musikpark/dm/Wyndham/Cafe Del Sol/Wichtelbrunnenbad/Lasertag/Schule); commercial canvas awnings (`AwningRedDE`/`BlueDE`/`OchreDE`); `_add_continuous_hedges` privet runs; `_emit_garden_fence` metal-rail and wood-panel low fences; extra bollards, StVO signs, lamps, crosswalks.
- **Cameras**: `sv_commons_02/03` shifted 5.25 m west to `(10597.5,-6245.5)` off the Cycle 2 FSB stock tree; added 5 diagnostic cameras (`diag_commons_02_clear`, `diag_dresdener_commercial`, `diag_kirche_schule`, `diag_jakobuskirche_b`, `diag_wichtelbrunnenbad`). All 20 cameras in-bounds (`x <= 10980`).

### Cycle 3 Audit & Render Results
| GLB | Size MiB | Vertices | Tris | Blds | Trees | Signs | Road hits | Lev / Wheel / Curb |
|---|---|---|---|---|---|---|---|---|
| `ks088_n1_gewerbe_west` | 2.187 | 56,052 | 27,315 | 134/136 | 28 | 23 | 0 | 0 / 0 / ok |
| `ks088_n2_gewerbe_mitte` | 2.192 | 56,688 | 28,042 | 168/169 | 28 | 8 | 0 | 0 / 0 / ok |
| `ks088_n3_eichwald_mitte_n` | 2.193 | 57,454 | 28,492 | 223/223 | 33 | 0 | 0 | 0 / 0 / ok |
| `ks088_n4_eichwald_ost_n` | 1.977 | 52,913 | 26,202 | 203/203 | 33 | 4 | 0 | 0 / 0 / ok |
| `ks088_s1_eichwald_west_s` | 2.167 | 56,834 | 28,265 | 167/168 | 33 | 2 | 0 | 0 / 0 / ok |
| `ks088_s2_eichwald_mitte_s` | 2.199 | 58,202 | 28,920 | 167/167 | 31 | 0 | 0 | 0 / 0 / ok |
| `ks088_s3_kirche_schule_s` | 2.103 | 53,422 | 26,343 | 132/132 | 28 | 2 | 0 | 0 / 0 / ok |
| `ks088_s4_eichwald_ost_s` | 2.067 | 53,291 | 26,284 | 211/211 | 33 | 0 | 0 | 0 / 0 / ok |
| **TOTAL** | **17.084** | **444,856** | **219,863** | **1,405/1,409** | **247** | **39** | **0** | **0 / 0 / ok** |

- `audit_kassel_sector.py`: **exit 0 / 100% PASS** (`qa/audit_cycle_03.json`), 0 errors, 0 warnings; all 8 GLBs `<= 2.199 MiB <= 2.20 MiB`; 0 SOF2/WebP/Draco/Cyrillic/baked trees/FS_COLLIDER.
- Registration PASS (entries=255 = 8 GLBs + 247 native trees); Global PASS: total_entries=29,359, total_masks=19,558, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`.
- Render: `qa/render_summary_cycle_03.json`, 20/20 shots `ok=True` (58.7 s, `--split 4`); 10 comparison sheets in `renders/cycle_03/sheets/`.

### Persistent Caveats
- Map cache `meta.maxX = 11000` and missing FSB tile 422 -> eastern strip `x >= 11000` unbuildable; sector geometry clipped to `x <= 10979.2`.
- 5 Panoramax cameras clamped to `x=10980` preserving z/heading/pitch/vfov/eyeHeight (approximate framing only).
- Cycle 4 priorities: hero storefront glazing/mullions on Rewe/Bahr/SMA/Wyndham/Kasseler Werkstatt; more fascia signs on lean blocks; 2-3 residential hero houses near bus stops; longer hedge/fence runs; bus stop schedule boards & schoolyard playground details.

---

## Cycle 3 Outcome — Facade Depth, School & Church Hero Detail, Commercial Polish, Clean Commons Camera; Audit 100% PASS; Score 7.8 / 10

### New in Cycle 3 (all 8 GLBs <= 2.20 MiB, 100% audit PASS)
- **Per-block budget tiers (`BLOCK_TIERS`)**: deep 3D `THA7WindowAtlasDE` windows with 4 proud surround strips + mullion + optional transom bar (wh >= 1.02) + projecting deep sill on street-facing floors; extended street-probe 6.5–11.5 m for setback garden-suburb houses. Chimneys now get dark cap plates; dormers more frequent with glazed THA7 front window + gable prism roof.
- **Continuous hedges & low garden fences**: `_safe_hedge` upgraded for multi-point polylines; `_add_continuous_hedges` placed 13 runs (6–13 m) across n3(3), n4(2), s1(1), s2(3), s3(3), s4(1); `_emit_garden_fence` added 4 grounded metal-rail/wood-panel low fences (n3, n4, s4).
- **Schule Am Eichwaeldchen** (main wing `way/298414101`, 608 m², all school wings flat roof + RoofMetalLightDE): `_build_schule_extras` adds 7 m glazed THA7 entrance canopy on 4 buried white steel posts, `SCHULE AM EICHWAELDCHEN` fascia sign on canopy valance + parapet, 4 GalvSteel bike U-hoops, 2 schoolyard benches.
- **Jakobuskirche tower deepened**: stone belfry surrounds + 6 protruding 3D louver slats/face over dark backing; octagonal clock dials (rim + white dial + 2 hands + hub); 2 Gothic lancet window slits/face with surrounds; string courses; sandstone portal + double door on north/west free faces; 4 corbel cornices. **54 churchyard stone path slabs** (`granite_de`, terrain-draped, buried skirts) on 4 verified non-asphalt polylines (east road, SE road, west lane, north lane).
- **Commercial & retail polish**: +7 SIGN_SPECS (LASERTAG, VERMESSUNGSBUERO, PWK, LANDWEHR + SCHULTZ, EMMELUTH, SACHVERSTAENDIGEN, ASB RETTUNGSWACHE) + hero secondary signs on large commercial facades (Rewe, Bahr, Hessisches Amt, Wyndham, Cafe Del Sol). **8 parking bays** (`sc.add_parking_bay`, cobble_cool_de + WhiteStripeDE stall stripes) + **4 flush-seated cars** (`base_y_override=wy`, `wheel_sink=0`, `road_hits=0`): n1 Rewe(9882,-6056,a15)/Bahr(9774,-6077,a150,1 car)/dm(9992,-6251,a60); n2 Wyndham(10234,-6230,a90,1 car)/Cafe Del Sol(10095,-6245,a75); n4 Wichtelbrunnenbad(10921,-6686,a42,2 cars)+(10936,-6684,a42); s1 Lasertag(9625,-5535,a100). Sloped canvas awnings (AwningRedDE/BlueDE/OchreDE) on Rewe/dm/Bahr/Wyndham/Cafe Del Sol/Phoenix Wok; **Wichtelbrunnenbad glazed NW entrance canopy** on 2 buried white posts + white fascia; extra bollards.
- **Clean `sv_commons_02/03` framing**: moved to `(10600.0, -6254.0)` hdg 225.83 on Dahlheimer Weg (7.3 m to nearest FSB stock tree, clear 28 m forward corridor; 25.8% pixel change vs Cycle 2).
- **New Cycle 3 diagnostic cameras** (all explicit `x <= 10980.0`, `diag_overview_45deg` first; 20 shots total): `diag_commons_02_clear`, `diag_dresdener_commercial` (9838,-6050, hdg 123.7), `diag_kirche_schule` (10570,-5685, hdg 7.3), `diag_jakobuskirche_b` (10499,-5644, hdg 279.9), `diag_wichtelbrunnenbad` (10912,-6695, hdg 140.8). Render summary `qa/render_summary_cycle_03.json`, 20/20 ok in 67.5 s with `--split 4`; 10 comparison sheets in `renders/cycle_03/sheets/`.

### Cycle 3 GLB Metrics (audit 8/8 PASS, 0 errors, 0 warnings)
| GLB | Size MiB | Tris | Verts | Blds | Trees | Signs / Extras | Physics |
|---|---|---|---|---|---|---|---|
| `ks088_n1_gewerbe_west` | 2.192 | 27,763 | 57,065 | 134/136 | 28 | 21 signs, 3 bays, 1 car, 3 awnings | all 0 |
| `ks088_n2_gewerbe_mitte` | 2.192 | 28,042 | 56,688 | 168/169 | 28 | 8 signs, 2 bays, 1 car, 3 awnings | all 0 |
| `ks088_n3_eichwald_mitte_n` | 2.193 | 28,492 | 57,454 | 223/223 | 33 | 3 cont hedges, 1 fence | all 0 |
| `ks088_n4_eichwald_ost_n` | 2.155 | 28,244 | 57,340 | 203/203 | 33 | 4 signs, 2 bays, 2 cars, 2 hedges, 1 fence | all 0 |
| `ks088_s1_eichwald_west_s` | 2.167 | 28,265 | 56,834 | 167/168 | 33 | 2 signs, 1 bay, 1 hedge | all 0 |
| `ks088_s2_eichwald_mitte_s` | 2.199 | 28,920 | 58,202 | 167/167 | 31 | 3 cont hedges | all 0 |
| `ks088_s3_kirche_schule_s` | 2.107 | 26,391 | 53,518 | 132/132 | 28 | 4 signs, 54 path slabs, 4 bike hoops, 3 hedges | all 0 |
| `ks088_s4_eichwald_ost_s` | 2.067 | 26,284 | 53,291 | 211/211 | 33 | 1 hedge, 1 fence | all 0 |
| **TOTAL** | **17.27** | **219,401** | **450,392** | **1,405/1,409** | **247** | 37 signs, 8 bays, 4 cars, 13 hedges, 4 fences | **0/0/0/0** |

- Collision boxes 1,475 (1,351 building + 108 garage + 16 prop/vehicle); 52 lamps; 10 NVV stop places; 247 native trees (`oak 91, conifer 54, linden 53, birch 49`); masks 1 per GLB strictly disjoint.
- Audit: `qa/audit_cycle_03.json` `passed: true`, 0 errors, 0 warnings; Registration PASS (entries=255); Global PASS entries=29570, masks=19910, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`.
- Persistent caveats: map cache `meta.maxX=11000` & missing FSB tile 422 → geometry clipped at `x <= 10979.2`; 5 Panoramax cameras clamped to `x=10980` (approximate framing only). New caveat: dense garden-suburb tree canopy partly screens tower base/church path and commercial strip from street-level diagnostic angles.
- Cycle 4 priorities: dedicated unobstructed hero angles for Jakobuskirche portal + churchyard slabs and for Rewe/Bahr commercial facades; Gothic pointed-arch nave windows/buttresses on Jakobuskirche; school ribbon windows + playground markings + larger fascia; hand-verified apron parking with 2–4 more cars; alternate clay/slate roof shades; more full-frontage hedges where headroom allows.


---

## Cycle 4 Outcome (Bettenhausen Ost / Gartenstadt Eichwald — Jakobuskirche)

### New in Cycle 4
- **Commercial halls (n1 Rewe, Bahr, SMA, Musikpark, Netto, dm, PWK, Hessisches Amt, Einkaufszentrum, Gaertnerei; n2 Wyndham, Kasseler Werkstatt, Phoenix Wok, Sonepar, Cafe Del Sol, EE Hotel, Moellers, Zum Osterholz; lean/pitched shops s1/s2/s3/s4/n4)**: 28 storefront boxes, 156 validated items. Continuous textured `shopband` glazed storefront per storefront edge + dark cornice/plinth strips + brand fascia band (`u_rep=round(L/17)`). Proud 3D portals (surrounds, transoms, side glazing, double glass doors, steel kick plates, columned white-lip canopies, canopy brand signs). Loading bays (dock apron, GalvSteel frame, ribbed roll-up shutter, roller hood, yellow header, rubber bumpers, bollards). Upper-floor mullioned `winband` ribbon windows up to 6 floors.
- **Signage**: 28 compact 384x64 baseline SOF0 JPEG `ShopSign_*` textures generated in `_c4_compact_sign_tex`; all 42 ShopSign materials across the 8 GLBs now have bound textures (per-block MaterialBank `_proc_files` fix in `_c4_shared_tex`/`_c4_compact_sign_tex`).
- **Hero residential houses**: 6 houses (`s3_b078, s2_b057, s2_b054, n3_b198, s3_b105, s4_b106`) with covered masonry entrance porches (plinth slab, steps, 2 columns, low side walls, hipped roof, glazed portal door, lantern) and projecting balconies with brackets, vertical-bar railings and glazed doors.
- **Bus stops**: 13 sites with custom H-flag NVV pylons (StVO atlas H, timetable vitrine, sub-sign), freestanding schedule boards, glass shelters, benches, octagonal planters, post boxes, parking meters, glass recycling banks, bollards.
- **Schule Am Eichwaeldchen playground**: red `PlayPadRedDE` pad, timber climbing tower with blue pyramid roof + slide + rungs, A-frame swing, 7.6 m flagpole with red flag, 2 benches, 3-hoop bike rack.
- **Beuys steles**: 10 basalt steles with concrete plinths and bronze plaques on 4 faces (n1 3, n2 5, n3 1, s3 1) + Eichwald info board (n3).
- **Greenery**: continuous privet hedge runs 13 -> 25; low garden fences 4 -> 17 (0.80 m lateral clearance guard, rail half-height 0.032).
- **Camera set**: 28 shots = 10 baseline diagnostic + 10 SV/commons + 8 new Cycle 4 diagnostic cameras (`diag_rewe_storefront`, `diag_bahr_storefront`, `diag_wyndham_storefront`, `diag_werkstatt_storefront`, `diag_jakobuskirche_nw`, `diag_schule_playground`, `diag_beuys_stele`, `diag_rasteberg_stop`); all explicit `x <= 10980`, `diag_overview_45deg` first. 28/28 ok (69.5 s, `--split 4`), 10 comparison sheets in `renders/cycle_04/sheets/`.

### Cycle 4 GLB Metrics (audit 8/8 PASS, 0 errors, 0 warnings)
| GLB | Size MiB | Tris | Verts | Blds | Trees | Signs / Extras | Physics |
|---|---|---|---|---|---|---|---|
| `ks088_n1_gewerbe_west` | 2.186 | 27,547 | 54,757 | 134/136 | 28 | 50 signs, 28 storefront boxes, 3 bays, 1 car, 2 hedges, 3 fences, 3 steles | all 0 |
| `ks088_n2_gewerbe_mitte` | 2.167 | 27,874 | 55,562 | 168/169 | 28 | 29 signs, 2 bays, 1 hedge, 2 fences, 5 steles | all 0 |
| `ks088_n3_eichwald_mitte_n` | 2.178 | 27,686 | 55,237 | 223/223 | 33 | 4 hedges, 2 fences, 1 info board, 1 stele | all 0 |
| `ks088_n4_eichwald_ost_n` | 2.089 | 26,646 | 53,625 | 203/203 | 33 | 5 signs, 2 bays, 1 car, 3 hedges, 2 fences | all 0 |
| `ks088_s1_eichwald_west_s` | 2.190 | 27,733 | 54,724 | 167/168 | 33 | 7 signs, 1 bay, 3 hedges, 1 fence | all 0 |
| `ks088_s2_eichwald_mitte_s` | 2.150 | 27,554 | 54,895 | 167/167 | 31 | 1 sign, 4 hedges, 1 fence | all 0 |
| `ks088_s3_kirche_schule_s` | 2.199 | 28,893 | 57,498 | 132/132 | 28 | 6 signs, 54 path slabs, playground (7 items), 5 hedges, 3 fences, 1 stele | all 0 |
| `ks088_s4_eichwald_ost_s` | 2.147 | 27,966 | 55,893 | 211/211 | 33 | 1 sign, 3 hedges, 3 fences | all 0 |
| **TOTAL** | **17.31** | **221,899** | **442,191** | **1,405/1,409** | **247** | 99 signs, 8 bays, 2 cars, 25 hedges, 17 fences, 10 steles | **0/0/0/0** |

- Collision boxes 1,560 (building 1,351 + garages 54 + steles/shelters/furniture 155); lamps 51; 13 bus-stop furniture sites; 247 native trees (`oak 91, conifer 54, linden 53, birch 49`); masks 1 per GLB strictly disjoint; images 406 total.
- Audit: `qa/audit_cycle_04.json` `passed: true`, 0 errors, 0 warnings; Registration PASS (entries=255); Global PASS entries=36616, masks=20437, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`.
- Persistent caveats: map cache `meta.maxX=11000` & missing FSB tile 422 -> geometry clipped at `x <= 10979.2`; 5 Panoramax cameras clamped to `x=10980`. `diag_jakobuskirche_nw` foreground blocked by neighbouring house wall; fascia bands repeat tenant text per ~17 m.
- Cycle 5 priorities: restore 4–5 parked cars + forecourt furniture on clear aprons; re-aim `diag_jakobuskirche_nw`; Gothic pointed-arch nave windows/buttresses/rose window; alternate clay/slate roof shades; single centered brand sign per hall instead of repeating text; 3D mullion depth on nearest hall ribbon bands; school secondary wing articulation; more full-frontage hedges/fences where headroom allows.


---

## Cycle 5 Outcome (KS-088 — Bettenhausen Ost / Gartenstadt Eichwald)

### New in Cycle 5
- **Single centered brand signs + neutral fascia**: `_emit_storefronts_for_box` now emits a neutral `FasciaNeutralDE` band with dark-metal top trim on every storefront edge, and ONE wide 768x72 (10.67:1) brand sign centered on each portal/loading edge (no more repeated REWE/BAUMARKT/WERKSTATT logos per ~17 m). Pitched-shop signs normalised to 6:1; duplicate flat-hall canopy sign removed. Added **3 n3 fascia brand signs** (`C5_N3_SIGNS`): GAERTNEREI EICHWALD (n3_b000), CAFE DAHLHEIMER WEG (n3_b011), FLORISTIK EICHWALD (n3_b003).
- **Forecourt life & parked cars**: `_c5_kerbed_island` (4 kerbed planted islands: n1 x2, n2 x2), `_c5_trolley_corral` (2 corrals: n1, n2), 7 forecourt planter pots (n1 3, n2 2, s1 2), forecourt StVO signs. Restored **5 flush parked cars** across 8 bays (Bahr n1, Wyndham n2, Wichtelbrunnenbad bay1+bay2 n4, Lasertag s1), all `wheel_sink=0, road_hits=0`.
- **Jakobuskirche Gothic nave + camera**: `_c5_jakobuskirche_nave` adds stepped sandstone buttresses along all long walls, pointed-arch Gothic lancet windows with stone surrounds/sills, west sandstone portal with steps/oak door/pointed tympanum, and 2 rose-window stone trims on the gable ends. `diag_jakobuskirche_nw` re-aimed to `(10442,-5662)` heading `116.1`, pitch `+14`, vfov `74` — clear unobstructed view.
- **3D mullion depth, parapet trim, pitched glazing**: 3D proud mullion fins + head rail on upper ribbon bands (`C5_MULLION_CAP`: n1 24, n2 12, n4 24, s1 22, s3 42 = 124 fins); projecting concrete parapet coping caps on hero storefront/hall edges; thicker proud dark frames/mullions/projecting sills on pitched small-shop glazing.
- **Roof palette, joined hedges/fences, s3 trim**: 4 tinted roof shade variants (`roof_clay_aged_de`, `roof_clay_light_de`, `roof_slate_dark_de`, `roof_slate_blue_de`) registered and assigned deterministically (7 roof materials in every GLB). Lightweight organic `_c5_add_organic_hedge` (alphaMode MASK cards + dark inner prism at ~55 % verts) and joined continuous multi-point fence/hedge polylines (`C5_FENCE_RUNS`/`C5_HEDGE_RUNS`, n3 gap crossing Dahlheimer Weg kept split). `s3` trimmed 57,498 -> 51,800 verts (-5,698); all GLBs <= 2.165 MiB (stricter internal `max_mib=2.18`).
- **New diagnostics**: `diag_n3_eichwald_shop`, `diag_rewe_forecourt_life` (30 shots total, 30/30 ok).

### Cycle 5 GLB Metrics (audit 8/8 PASS, 0 errors, 0 warnings)
| GLB | Size MiB | Tris | Verts | Blds | Trees | Signs / Extras | Physics |
|---|---|---|---|---|---|---|---|
| `ks088_n1_gewerbe_west` | 2.165 | 26,899 | 53,434 | 134/136 | 28 | 39 signs, 2 islands, 1 corral, 3 pots, 1 car, 24 fins | all 0 |
| `ks088_n2_gewerbe_mitte` | 2.157 | 27,732 | 55,485 | 168/169 | 28 | 20 signs, 2 islands, 1 corral, 2 pots, 1 car, 12 fins | all 0 |
| `ks088_n3_eichwald_mitte_n` | 2.093 | 24,964 | 49,793 | 223/223 | 33 | 3 new signs, 4 joined hedges, 3 joined fences | all 0 |
| `ks088_n4_eichwald_ost_n` | 2.016 | 24,800 | 50,109 | 203/203 | 33 | 3 signs, 2 bays, 2 cars, 24 fins | all 0 |
| `ks088_s1_eichwald_west_s` | 1.986 | 23,933 | 47,237 | 167/168 | 33 | 5 signs, 1 bay, 1 car, 2 pots, 22 fins | all 0 |
| `ks088_s2_eichwald_mitte_s` | 1.973 | 24,268 | 48,323 | 167/167 | 31 | 4 joined hedges, 1 fence | all 0 |
| `ks088_s3_kirche_schule_s` | 2.074 | 25,975 | 51,800 | 132/132 | 28 | 6 signs, 54 slabs, Gothic nave + 2 rose windows, 42 fins | all 0 |
| `ks088_s4_eichwald_ost_s` | 1.969 | 24,678 | 49,317 | 211/211 | 33 | 2 hedges, 1 fence | all 0 |
| **TOTAL** | **16.433** | **203,249** | **405,498** | **1,405/1,409** | **247** | 78 signs, 8 bays, 5 cars, 4 islands, 2 corrals, 7 pots, 124 fins, 7 roof shades | **0/0/0/0** |

- Collision boxes 1,576; lamps 48; 244 native trees; masks 1 per GLB strictly disjoint; images 443.
- Audit: `qa/audit_cycle_05.json` `passed: true`, 0 errors, 0 warnings; Registration PASS (entries=255); Global PASS entries=38,704, masks=20,560, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`.
- Render: `qa/render_summary_cycle_05.json`, 30/30 shots ok=True (72.6 s, `--split 4`), 10 sheets `renders/cycle_05/sheets/`.
- Cycle 6 targets: raise sign contrast on dark/grey halls (Werkstatt/Wyndham frame/backing), enlarge forecourt islands + add 2 cars in n1/n2, school secondary wing ribbon bands + 2nd sign, 2-3 curbside bays in s2/s4/n3, more continuous frontage hedges, better frontal n3 sign camera, pitched-shop glass reveal.


---

## Cycle 6 Outcome (KS-088)

### New in Cycle 6
- **Sign contrast**: dark `plinth_dark_de` backing + thin `WhiteAccentDE` frame on every flat-hall and pitched-shop fascia sign.
- **Forecourt life**: islands lengthened (n1 6.4/7.0 m, n2 7.0 m), 2 extra kerbed islands (n1 SMA, n2 Werkstatt) → 6 islands; 2 steel delivery cages (`_c6_delivery_cage`); 2 bike-hoop racks (`_c6_bike_hoops`); +2 flush cars (n1 SMA bay, n2 Wyndham bay) → 3 cars in n1, 3 in n2.
- **School wings + Turnhalle**: floor cladding bands, per-floor ribbon bands with sills + 32 mullion fins on wings `way/298414104` & `way/298414110`, white-framed `SCHULE AM EICHWAELDCHEN` parapet sign, `TURNHALLE` fascia sign (s3 signs -> 9).
- **Residential cars**: 4 curbside bays/cars in n3, s2 (x2), s4.
- **Pitched shops**: recessed dark shadow reveal behind each glass pane + 3 canvas awnings with steel arms (n2_b048, s2_b038, s4_b116).
- **Hedges/fences/gates**: +4 hedge runs, +4 fence runs, 6 timber yard gates (`_c6_yard_gate`) in n3/n4/s2/s3.
- **Rooftop**: parapet louvered HVAC screens + skylight frames on hero flat halls (n1 x2, n2 x3).
- **Diagnostics**: frontal `diag_n3_eichwald_shop`; new `diag_schule_wings`, `diag_forecourt_n2` (32 shots, 32/32 ok).

### Cycle 6 GLB Metrics (audit 8/8 PASS, 0 errors, 0 warnings)
| GLB | Size MiB | Verts (audit) | Extras |
|---|---|---|---|
| `ks088_n1_gewerbe_west` | 2.155 | 54,302 | 3 islands, 1 corral, 3 pots, 1 cage, 1 bike rack, 2 cars/4 bays, 2 roof extras |
| `ks088_n2_gewerbe_mitte` | 2.143 | 55,081 | 3 islands, 1 corral, 2 pots, 1 cage, 1 bike rack, 2 cars/3 bays, 1 awning, 3 roof extras |
| `ks088_n3_eichwald_mitte_n` | 2.149 | 51,251 | 3 brand signs, 4 hedges, 4 fences, 2 gates, 1 bay/1 car |
| `ks088_n4_eichwald_ost_n` | 2.067 | 51,621 | 3 hedges, 3 fences, 1 gate, 2 bays/2 cars, 24 fins |
| `ks088_s1_eichwald_west_s` | 1.948 | 46,081 | 2 hedges, 1 fence, 2 pots, 1 bay/1 car, 22 fins |
| `ks088_s2_eichwald_mitte_s` | 2.101 | 51,896 | 4 hedges, 3 fences, 2 gates, 2 bays/2 cars, 1 awning |
| `ks088_s3_kirche_schule_s` | 2.095 | 51,952 | 9 signs (incl. school wing + Turnhalle), 2 school wings w/ 32 fins, 54 slabs, Gothic nave + 2 rose, 42 fins, 1 gate |
| `ks088_s4_eichwald_ost_s` | 2.014 | 49,729 | 2 hedges, 1 fence, 1 bay/1 car, 1 awning |
| **TOTAL** | **16.672** | **411,913** | 0 road_hits / 0 levitation / 0 wheel_sink / 0 curb_wavy |

- Audit: `qa/audit_cycle_06.json` `passed: true`, 0 errors, 0 warnings; Registration PASS (entries=255); Global PASS entries=38,991, masks=20,560, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`.
- Render: `qa/render_summary_cycle_06.json`, 32/32 shots ok=True (89.1 s, `--split 4`), 10 sheets `renders/cycle_06/sheets/`.
- Score: 8.9 / 10. Cycle 7 targets: brighter/closer sign verification & picket/logo header on delivery cages, closer 3/4 school wing diagnostic, cars/gates in n4/s1, optional more ornate facades on pitched houses, vary awning count across more shops.


---

## Cycle 7 Outcome (KS-088)

- **School wings**: closer 3/4 `diag_schule_wings` at (10618,-5678) hdg 332; second parapet `SCHULE AM EICHWAELDCHEN` sign on wing `way/298414110` + `diag_wing2_sign` (s3 signs 9→10).
- **Delivery cages + bikes**: brighter double-sided white header + yellow stripe; +1 cage and +1 bike rack in s3 (school), +1 second bike rack in n2 edge 1 → 3 cages, 4 bike racks.
- **n4 / s1 life**: +1 bay/car n4, +2 bays/cars s1; yard gates in n4 and s1 → 14 parked cars / 17 bays / 8 gates across 8 blocks (no 0-car blocks).
- **Awnings + reveal**: +4 awnings (s1_b079 Red, s1_b016 Green, s3_b126 Ochre, s3_b044 Blue) → 7 total; dark glazing reveal retained (`diag_s1_awning`).
- **Hero gable trim**: timber bargeboards + attic vent slats on gable hero houses (`c7_gable_trims=3`).
- **Diagnostics**: `diag_cage_n1`, `diag_wing2_sign`, `diag_s1_awning`, updated `diag_schule_wings` → 35 shots, 35/35 ok.
- **Audit**: 8/8 GLBs PASS (0 errors, 0 warnings, 0 road_hits/levitation/wheel_sink/curb_wavy); sizes n1 2.157, n2 2.151, n3 2.151, n4 2.159, s1 2.105, s2 2.105, s3 2.125, s4 2.014 MiB (max 2.159, total 16.967 MiB).
- **Global**: PASS entries=39,079, masks=20,509, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`; registration entries=255.
- **Score**: 9.0 / 10. Cycle 8 candidates: modest cage scale-up/logo, hero gable trim on remaining 3 hero houses, more n4/s1 bays & gates, slightly lower awning height on s1_b016, optional foreground street furniture on west n1.


---

## Cycle 8 Outcome (KS-088)

- Delivery cages enlarged (4.4×2.0 m) + double-sided `PAKETSTATION` logo header (n2, s3; n1 header white/yellow for budget); `s1_b016` awning lowered 0.30 m; wide sign textures 768×72 → 640×60 px to keep n1/n3/n4 ≤ 2.16 MiB.
- n4 → 3 bays/3 cars/2 gates; s1 → 3 bays/3 cars/1 gate. Scene totals: 82 signs, 17 bays, 14 cars, 3 cages, 4 bike racks, 8 gates, 7 awnings, 3 gable trims.
- Diagnostics 37 shots (37/37 ok), 10 sheets `renders/cycle_08/sheets/`. Audit 8/8 PASS, 0 errors/0 warnings, max 2.159 MiB, total 16.979 MiB, 420,586 verts, global entries=39,208, masks=20,429, mask_overlaps=0, baunatal=0, THA=6/6.
- Score 9.1 / 10.


---

## Cycle 9 Outcome (KS-088)

- n1 delivery cage now carries `PAKETSTATION` logo header (all 3 cages have logo); `GARTENSTADT EICHWALD` info-board texture trimmed 512×360 → 384×270.
- Extra bays/cars: s4 +1 (`s4_bay2`), s2 +1 (`s2_bay3`), s1 +1 (`s1_bay5`); new yard gates n3 +1, s4 +1, s2 +1, s1 +2. Totals: **17 cars / 20 bays / 13 gates**; every residential block has cars + gates.
- Audit: 8/8 PASS (0 errors/0 warnings, physics 0, 0 baked trees, 244 native trees); sizes n1 2.154, n2 2.156, n3 2.154, n4 2.159, s1 2.154, s2 2.153, s3 2.132, s4 2.076 MiB (max 2.159, total 17.138 MiB, 429,252 verts); global entries=39,320, masks=20,430, mask_overlaps=0, baunatal=0, THA 6/6; 37/37 renders ok, 10 sheets.
- Score 9.2 / 10.


---

## Cycle 10 Outcome (KS-088)

- PNG palette optimization (48-color) for opaque sign/label sprites in tight cache (timetable, parkschein, post horn, glass bank labels, STVO atlas) freeing ~12–35 KB/GLB; stale PNGs cleared and regenerated.
- +1 bike-hoop rack on n1 west (Bahr Baumarkt edge 0, `diag_n1_west_rack`) → 5 bike racks; hip/half-hip hero houses (s3_b078, s3_b105) got projecting eave cornice + timber soffit trim (`diag_hip_hero_s3`).
- Audit 8/8 PASS (0 errors/0 warnings, physics 0, 0 baked trees, 247 native); sizes n1 2.154, n2 2.156, n3 2.154, n4 2.159, s1 2.154, s2 2.153, s3 2.136, s4 2.079 MiB (max 2.159, total 17.145 MiB, 429,252 verts); global entries=39,323, masks=20,430, mask_overlaps=0, baunatal=0, THA 6/6; 39/39 renders ok, 10 sheets.
- Score 9.3 / 10.


---

## Cycle 11 Outcome (KS-088) — Budget hardening ≤ 2.14 MiB

- Texture cuts: roster max_dim 192→160 px, roof shade variants 192→144 px, alpha cards 256→144 px, opaque label PNGs 144 px palette, wide fascia signs 640×60→512×48 px, clean tight cache regenerated.
- Geometry trims: s2/n2 deep_street reduced, s2 gardens/trees trimmed (26→23); all 10 cycles of features preserved.
- Final sizes: n1 2.134, n2 2.135, n3 2.070, n4 2.092, s1 2.110, s2 2.124, s3 2.071, s4 2.004 MiB (max 2.135 ≤ 2.14; total 16.739 MiB, 428,186 audit verts).
- Audit 8/8 PASS (0 errors/0 warnings, physics 0, 0 baked trees, 247 native); global PASS entries=39,519, masks=20,434, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0; 39/39 renders ok, 10 sheets in `renders/cycle_11/`.
- Score 9.3 / 10.


---

## Cycle 12 Outcome (KS-088) — Van + awnings, all GLBs ≤ 2.134 MiB

- Added custom white `parcel_van` (6.3×2.6 m) on concrete pad at SMA apron (9725,-6542) in n1; +2 pitched-shop awnings (`s2_b038` Ochre, `n4_b001` Green) → 8 awnings; sign JPEG q 80→72; n1 garden density trimmed.
- Sizes: n1 2.133, n2 2.134, n3 2.067, n4 2.094, s1 2.108, s2 2.124, s3 2.070, s4 2.004 MiB (max 2.134 ≤ 2.14; total 16.733 MiB, 428,200 verts); 82 signs, 17 cars + 1 van, 20 bays, 13 gates, 5 bike racks, 3 cages, 6 islands, 2 corrals, 7 pots.
- Audit 8/8 PASS (0 errors/0 warnings, physics 0, 0 baked trees, 244 native); global PASS entries=39,582, masks=20,434, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0; 39/39 renders ok, 10 sheets `renders/cycle_12/`.
- Score 9.4 / 10.


---

## Cycle 13 Outcome (KS-088) — ≤ 2.13 MiB target, s4/s3 street life

- s4: +1 bay/car (`s4_bay3` 10715,-5815), +28 m hedge `(10898,-5560)→(10926,-5560)`, +bike rack at (10810,-5880). s3: school-area bench + planter + StVO sign.
- Budget: sign JPEG q66 (`_c4_compact_sign_tex` & `_c4_shared_tex`), alpha cards 128 px, STVO atlas 320×160, builder `max_mib=2.13`, n2 trims; `shopband` restored 512×160 (0 build warnings).
- Sizes: n1 2.129, n2 2.126, n3 2.062, n4 2.085, s1 2.099, s2 2.119, s3 2.072, s4 2.111 MiB (max 2.129 ≤ 2.13; total 16.803 MiB, 431,700 verts).
- Audit 8/8 PASS (0 errors/0 warnings, physics 0, 0 baked trees, 238 native); global PASS entries=39,625, masks=20,448, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0; 39/39 renders ok, 10 sheets in `renders/cycle_13/`.
- Score 9.4 / 10.


---

## Cycle 14 Outcome (KS-088) — all 8 GLBs ≤ 2.099 MiB

- Compact-window trim on every 3rd anonymous small residential street house (area < 300 m², not named); casement framing skipped on compact windows; builder `max_mib=2.10`.
- Sizes: n1 2.087, n2 2.099, n3 2.040, n4 2.067, s1 2.083, s2 2.087, s3 2.050, s4 2.089 MiB (max 2.099 ≤ 2.10; total 16.602 MiB, 426,584 audit verts). All Cycles 4–13 features preserved; 238 native trees, 0 baked.
- Audit 8/8 PASS (0 errors/0 warnings, physics 0); global entries=39,665, masks=20,448, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0; 39/39 renders ok (84.9 s), 10 sheets in `renders/cycle_14/`.
- Score 9.4 / 10.


---

## Cycle 15 Final Outcome (KS-088) — COMPLETED

- Final QA pass on Cycle 14 GLBs (no geometry edits): audit 100% PASS, 39/39 renders ok (98.7 s), 10 sheets in `renders/cycle_15/sheets/`, dark-render scan 0 suspicious.
- Final sizes: n1 2.087, n2 2.099, n3 2.040, n4 2.067, s1 2.083, s2 2.087, s3 2.050, s4 2.089 MiB (max 2.099 ≤ 2.10; total 16.602 MiB, 426,584 audit verts).
- Hard gates: 0 errors/warnings, physics all 0, 0 baked trees (238 native), 0 SOF2/WebP/Draco/Cyrillic, global entries=39,673, masks=20,447, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0.
- Final score 9.4 / 10; STATE/board set to cycle 15 completed.


---

## Cycle 16 Outcome (KS-088) — churchyard + stop belt + residential furniture

- s3: 2 sandstone churchyard wall runs (29.4 m + 10.8 m, concrete capstones) + 12 weathered headstones (probed clear of slabs/hedges/footprints/sightline); new `diag_kirche_headstones`.
- n3: +6 native trees (33→39) + 2 privet hedge runs (18.1 m, 14.0 m; 4→6) on the bank south of Dahlheimer Weg stop.
- n4/s4/s1/s2: bench + planter + StVO Z274-30 cluster each (4 benches, 4 planters, 4 StVO); new `diag_n4_furniture`.
- Sizes: n1 2.087, n2 2.099, n3 2.088, n4 2.077, s1 2.094, s2 2.097, s3 2.094, s4 2.099 MiB (max 2.099, total 16.735 MiB, 430,572 verts).
- Audit 8/8 PASS (0 errors/0 warnings, physics 0, 0 baked trees, 244 native); global PASS entries=41,777, masks=20,577, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0; 41/41 renders ok, 10 sheets `renders/cycle_16/`.
- Score 9.5 / 10.
