# KS-062 — Wahlershausen / Bad Wilhelmshöhe Süd — Architecture Notes (Cycle 5)

**Sector:** `KS-062` (Tier 2, Bad Wilhelmshöhe, Kassel)
**BBox:** `[1900, 3350, -6480, -5650]` (1450 m × 830 m)
**Anchor XZ:** `[2600, -6060]` (ground ≈ 213.7 m ASL)
**Relief:** 186.9 – 262.2 m ASL; hillside falls steadily from NW (~250 m) to SE (~190 m).
**Neighbors:** KS-019, KS-020, KS-021, KS-061, KS-066, KS-068.

## 1. Urban Character (Ground Truth + Reference Photos)

- **West half (x < 2360):** hillside residential quarter above Bad Wilhelmshöhe (Oderweg, Ederweg, Werraweg, Moselweg, Neckarweg, Heideweg, Weichselweg, Neißweg, Druseltalstraße). 1–3 storey detached/semi-detached plastered houses and villas with pitched gable/hip roofs, shutters, gabled dormers, chimneys and porches in private gardens. Institutional anchors:
  - **Fatima-Kirche (Maria Königin des Friedens)** at ~(2001, -5982): 17.82 m nave + 43.45 m square concrete campanile, on a steep slope (246–251 m). Cycle 3 upgrades: 20 stepped sandstone-capped buttresses, south side aisle with lean-to slate roof + arrow-slit windows, west portal porch with pitched slate gable roof + gold cross + stepped piers + granite steps, sculpted 16-segment sandstone rose-window ring with 8 radial mullions on west gable, campanile string courses, 4 textured Roman-numeral clock dials (`ks062_clock_roman.jpg`) with 3D dark/gold hands, belfry X-bracing, pinnacles and gold cross.
  - **EAM office campus** (`Monteverdistraße 2`, ~(1961, -5661), 8558 m² comb-shaped 3-storey office): full 40-vertex OSM polygon split into 4 terrain-stepped flat-roof strips (~262/260/256/253 m ground), each dressed in Cycle 3 with HVAC chillers (louvered + fan housing + skid), THA7-glass rooftop skylights, inner parapet bright coping accents, and galvanized safety walkway railings along the 2 longest edges.
  - **Schule Heideweg** (~1974, -6125, 17.1 m) and **Café Wilhelmshöhe** (~1927, -6314).
- **Centre-west (2360–2680):** **Westfalenstraße** residential corridor, 22 houses facing each other (x≈2571–2620, z=-6074..-6323), all ~10.65 m high, mixed hipped/gabled roofs, small front gardens. Continuous granite-curbed paver sidewalks on both sides; Cycle 3 upgraded front-garden hedges to near-continuous privet runs (west 100%, east ~85%) with timber/iron fence posts + top rails and stone-wall accents at driveways; louvered green/slate shutters on main + secondary faces; true pitched-gable dormers in 4-pattern varied rhythm. Also Immovation AG, Freie Schule + Kita Rasselbande, Frankenstraße with bus stop.
- **Centre-east (2680–3080):** **Marbachshöhe** contemporary eco-quarter core (terracotta/ochre/timber-clad townhouses and apartments around Hildegard-von-Bingen-, Bertha-von-Suttner-, Marie-Calm-, Amalie-Wündisch-Straße, Backmeisterweg, Hasselweg). Commercial spine: bespoke **Tegut** supermarket (glazed shopfronts, TEGUT fascia, west canopy, 12 roof skylights, HVAC, paved forecourts + 5 parked cars), GZM, Tischlerei Prüfer, Kurhessische Landesbank, Sporthalle, Zollfahndungsamt, FiDT, K+S IT, BfIA, AWO, Micromata. Marbachshöhe & Hasselweg tram stops now feature platform strips with yellow tactile guidance strips (`TactileYellowDE`), 7 blue KVG/NVV stop totems (`ks062_kvg_marbach.jpg`, `ks062_kvg_hasselweg.jpg`), island slab, shelters, NVV pylons, StVO signs, benches; trees regenerated from canopy-clear positions (>= 8.2 m spacing, no facade overhang).
- **East strip (3080–3350):** Druseltalstraße / Bertha-von-Suttner-Straße office belt: **kpluss** star-shaped 7-storey HQ (22.5 m), Airbus U-plan offices, Burger King, Sagaflor, Heeresmusikkorps, enco, MicroNova, Bundespolizeidirektion 11, Chattensaal, Trondesign, schuh Architekten, Feldner Holz.

## 2. Sub-block Decomposition (11 disjoint GLBs ≤ 2.20 MiB)

| GLB | Rect (x0,x1,z0,z1) | Focus | Blds | Tris | Size (MiB) |
|---|---|---|---|---|---|
| `ks062_nw_fatima_heideweg` | 1900–2360, -6080–-5860 | Fatima-Kirche hero (C5 deepened rose + medallion), Heideweg stops, hillside houses | 98 | 21,075 | 2.048 |
| `ks062_nw_eam_labor` | 1900–2360, -5860–-5650 | Stepped EAM campus + roof details + 4 EAM plates, Landeslabor, villas | 49 | 19,591 | 1.813 |
| `ks062_sw_cafe_wilhelmsh` | 1900–2360, -6480–-6250 | Café Wilhelmshöhe, southern garden suburb, mono-pitch sheds | 91 | 19,596 | 1.792 |
| `ks062_sw_schule_fernseh` | 1900–2360, -6250–-6080 | Schule Heideweg, Fernseh Chakraborty, sheds | 70 | 19,073 | 1.807 |
| `ks062_west_westfalen_south` | 2360–2680, -6480–-6208 | Westfalenstraße south (10 houses), sidewalks, stone wall + sandstone coping | 100 | 24,406 | 2.035 |
| `ks062_west_westfalen_north` | 2360–2680, -6208–-5650 | Westfalenstraße north (12 houses), Frankenstr., Immovation | 103 | 24,483 | 2.000 |
| `ks062_marb_tegut_north` | 2680–3080, -5950–-5650 | Bespoke Tegut, Marbachshöhe stop + tactile + H-beam catenary | 68 | 24,463 | 2.103 |
| `ks062_marb_mitte_zoll` | 2680–3080, -6120–-5950 | FiDT, K+S IT, Landesbank, Zollfahndungsamt | 48 | 15,950 | 1.454 |
| `ks062_marb_south_sporthalle` | 2680–2880, -6480–-6120 | Sporthalle, Büchnerstraße/Elsässer Straße housing | 60 | 16,919 | 1.520 |
| `ks062_marb_south_hasselweg` | 2880–3080, -6480–-6120 | Hasselweg platform tactile + totems, H-beam catenary, flower boxes | 73 | 23,685 | 2.132 |
| `ks062_se_campus_druseltal` | 3080–3350, -6480–-5650 | kpluss HQ, Airbus, Bundespolizei, MicroNova, Sagaflor, campus belt | 60 | 23,480 | 2.116 |

Totals (Cycle 5): **11 GLBs, 232,721 tris, 820 buildings placed, 341 native `tree_*_lod1.glb` trees, 352 registered entries, 0 audit errors, max GLB 2.1324 MiB.**

## 3. Modeling Strategy (Cycle 3)

- **Custom lightweight building shells** with framed 3D windows + sills on all 4 facades; louvered green/grey shutters (textures `ks062_louver_green/grey.jpg`) on main + secondary Westfalen/corner faces.
- **True gabled dormers** (`_add_dormer`): gable wall triangle, two pitched roof slopes with overhang, raised ridge cap, framed window — 4-pattern rhythm along Westfalenstraße.
- **Continuous hedges + fence posts:** `_safe_light_hedge` single continuous run per side on Westfalenstraße with `_add_fence_posts` (timber east / galvanized west) + low stone walls at driveways.
- **Tactile paving + KVG totems:** `_add_tactile_strip` lays `TactileYellowDE` guidance bands flush on platform tops (Marbachshöhe 3 platforms, Hasselweg 5 platform/island strips); `_add_kvg_totem` builds blue KVG/NVV stop totems with stop name, green H badge, tram/bus routes and timetable panel.
- **Fatima-Kirche:** stepped buttresses, gabled portal porch, sculpted rose ring, Roman-numeral clock dials + 3D hands, belfry X-bracing, golden cross.
- **EAM:** 4 terrain-following flat strips + `_eam_roof_details` (HVAC chillers, skylights, coping accents, walkway railings).
- **Tegut & kpluss:** preserved bespoke footprints, shopfronts, TEGUT fascia, canopies, roof skylights/HVAC, parking forecourts.
- **Canopy-clear native trees:** `_add_tree_safe` enforces `canopy_radius * scale + 0.85 m` clearance from every building footprint; all 4 Marbach blocks use freshly computed clear positions (>= 8.2 m spacing, outside tram corridors).
- **Masks & registration:** 11 strictly disjoint rect masks inside sector bbox; atomic registration via `kbk.register_sector_scenes`; 0 overlaps, sacred THA 6/6 intact.
- **Budget control:** `tight_tex=True` (256 px maps) for the 6 densest blocks; all 11 GLBs 1.53–1.96 MiB (<= 2.20 MiB).

## 3b. Cycle 4 Additions (verified in real-engine renders)

- **Tram catenary system:** `_add_tram_catenary` places grounded steel `CatenaryMastDE` poles (0.55 m buried skirt + concrete base collar, 8.1 m top) at 1.9 m outside both tracks on every station along Marbachshöhe (13 stations north block, 13 stations Mitte block, 5 stations south-west crossing), Hasselweg (13 stations) and Druseltal (5 stations); each station has cantilever bracket arms, brown ceramic `CatenaryInsulatorDE`, vertical registration dropper + steady arm, and cross-span wires between paired mast tops (`CatenaryWireDE`). Continuous twin-track overhead contact wires (5.90 m above rail) + upper messenger wires (7.20 m) + 8 m droppers follow exact FSB rail polylines 843/866 clipped per block. 0 road_hits, 0 levitation, 0 curb_wavy.
- **EAM campus articulation:** `_articulate_office_face` adds horizontal `SandstoneTrimDE` stringcourses (0.24 m high, 0.22 m proud) at both floor lines + vertical `plaster_cream_de` pilaster/brise-soleil fins on camera-facing/main faces of all 4 strips. Strip 3 gets `_add_entrance_canopy` (glazed `GlassCanopyDE` canopy on galvanized steel columns with base collars, 3-bay THA7 glazed doorway, 3 concrete steps), green `EAM` fascia sign, and bold `EAM` facade plates on east face e5 (9.2 x 1.95 m), south face e11 (8.6 x 1.85 m) and east e10 above canopy; paved east apron `concrete_block_de` (z -5703.8..-5682.0) + entrance walkway; 3 parked campus cars, 2 bike racks, 2 bins.
- **SE campus articulation & signage:** target named office/industrial buildings (`way/182262363` Airbus, `way/124730311`, `way/184918069`, `way/55532894`, `way/250262805` Sagaflor AG, `way/182262366` Bundespolizei, `way/154243731` Trondesign, `way/183028960` Chattensaal) get 2-face stringcourse bands, main-face pilaster fins, 5 glazed entrance canopies on steel columns with doors, and 7 `make_shop_sign_tex` corporate facade signs (`AIRBUS`, `BUNDESPOLIZEI`, `SAGAFLOR`, `MICRONOVA`, `TRONDESIGN`, `CHATTENSAAL`, `HEERESMUSIKKORPS`) as proud 0.18 m dark-backed plates.
- **Fatima-Kirche west approach (root-cause fixes + rebuild):**
  - Fixed west-facing winding of rose-window ring/bevel/glass disc/mullions with `_emit_quad_out`/`_emit_tri_out` (Cycle 3 rose faced east into the nave and was invisible); added 0.20 m proud sandstone rim, `ConcreteLightDE` inner bevel, 8 radial mullions proud 0.25 m, centre hub.
  - Root-caused Cycle 3 tree occlusion: FSB stock trees at (1982.9,-5965.7) h=8.6 and (2001.1,-5964.7) h=5.6 blocked the gable. Attached `clearTrees` boxes to registered `ks062_nw_fatima_heideweg` (3 boxes: 1976–1991 x -5973..-5959, 1996–2007 x -5969.5..-5960, 2004–2012 x -5962..-5954) and `ks062_nw_eam_labor` (1 box: 2034–2047 x -5696..-5683 clearing 19.2 m stock tree at 2040.3,-5689.9). Verified: all green tree pixels at the west-gable crop vanished vs Cycle 3; rose center pixel (882,342) reads dark glass (60,60,58) with 61% non-wall disc coverage.
  - Rebuilt west portal porch at true west forecourt ground `gy_w ~250.80 m` (Cycle 3 porch was at gy 246.62, buried 4 m): stepped stone piers/capitals, low flanking stone parapets with sandstone caps, pitched slate gable roof (ridge ~256.6 m), raking sandstone cornice bars, gold cross, carved sandstone portal surround, two-leaf timber door with bronze pulls & THA7 transom, 3 granite steps.
  - Added carved portal-tympanum medallion (r_out 0.92 / r_in 0.66 m) on porch west gable: proud 0.16 m moulded sandstone rim, inner bevel, 16-segment THA7 glass disc (west-facing), 8 radial sandstone rosette petals proud 0.13 m, centre boss, sandstone spandrel brackets.
  - West forecourt: terrain-hugging church-aligned 7x7 `cobble_cool_de` grid spanning du 1.35..9.2 m x dv ±4.35 m; two flanking `stone_wall_de` cheek walls (0.38 m thick, 0.76 m high + 0.50 m `SandstoneTrimDE` coping slabs, end piers) along dv ±4.55 m for 6.9 m; 4 dark lantern posts with `GlassCanopyDE` lanterns + gold finials at mouth & portal piers. West end buttresses repositioned to v=-10.8, +2.0 and raised from `gy_w-0.45` to eave-0.35 (flanking portal).
- **Westfalenstrasse:** fixed west hedge x-formula sign bug (now `ex - (off - 0.28)` = true off 2.25 m; continuous 100.1 / 120.8 m runs). East hedge narrowed to 0.55 m at off 1.86 m (`ring_pad 0.405`, `bld_pad 0.26`) -> single continuous 100.1 / 120.8 m runs with 0 gaps. Added continuous weathered low stone garden wall (`stone_wall_de`, 0.56 m high, 0.22 m thick) at off 1.84 m under east hedge + short west driveway low wall. Fence posts 20/20 and 24/24.
- **Pitched sheds > 20 m²:** `_build_shed` computes actual `_poly_area(fp)`; polygons >= 20 m² with 4 corners build pitched slate/clay gable/hip roofs via `_build_shell` (0.30 m eaves overhangs, ridge cap strip, framed windows/doors for >= 70 m² house-scale roofs). 6 real sheds/houses upgraded: sw_cafe `way/278601986` 37 m², `Building_DEHE06180001ajvw` 25 m², `Building_DEHE06180001ajvv` 23.8 m², `way/1381160200` 22 m²; sw_schule `Building_DEHE06180000uiwM` 104.5 m², `Building_DEHE06180000uhVv` 126.5 m²; marb_hassel `way/1527638808` 25.5 m².
- **Curbside life:** 25 grounded `add_parked_car` vehicles across all 11 blocks with strict flatness check (`max-min <= 0.055 m`, guarantees `wheel_sink=0`), 18 galvanized 3-hoop bike rack groups (`_safe_bike_rack`), 18 litter bins (`_safe_bins`), plus extra benches/planters/lamps.
- **Budget:** `tight_tex=True` on all 11 blocks; GLBs 1.39–2.13 MiB, 230,387 tris, 464,227 verts, 0 audit errors.

## 3c. Cycle 5 Additions (verified in real-engine renders `renders/cycle_05/`)

- **Catenary H-beam masts + tensioners (`_add_tram_catenary`):** replaced 6-segment cylinders with 4-flange H-beam box profiles (two 0.24 m flanges + web + base collar, yaw aligned to track normal), earth grounding conductor on alternate poles, inline cross-span tensioning turnbuckle bodies + ceramic end insulators on alternate spans. Verified in `diag_marbach_tram.jpg` (2,624 px changed) and `diag_hasselweg_tram.jpg` (10,923 px changed); 0 road_hits/levitation.
- **SE canopy company signs + MicroNova:** `way/182262484` MicroNova added to `SE_ART_IDS`; all SE glazed entrance canopies now receive `sign_text/sign_bg/sign_fg` (fascia sign widened to 3.2 m). Verified `BUNDESPOLIZEI` blue canopy fascia text in `diag_se_bundespolizei.jpg` (band dark/blue pixels 37% -> 73%, 7,042 px changed); 6 sign materials present in GLB (AIRBUS, BUNDESPOLIZEI, SAGAFLOR, MICRONOVA, TRONDESIGN, CHATTENSAAL).
- **EAM extra signage:** `_eam_facade_details` now adds large `EAM` plates on strip 2 east e8 (9.2 x 1.95 m), strip 2 east end e10 (8.8 x 1.85 m), strip 3 south e7 (8.4 x 1.85 m). Verified `diag_eam_campus.jpg` new plate at x 424..487, y 265..281 (crop mean lum 76->63, dark frac 8%->27%).
- **Fatima west gable rose/medallion deepening:** rose glass radius 1.18 -> 1.25 m (rim 1.64 m), rim proud 0.20 -> 0.34 m + outer chamfer, inner bevel + `DarkMetalFrameDE` dark reveal step to glass at 0.04 m, 16 proud sandstone voussoir accent blocks, mullions proud 0.36 m, boss 0.42 m; medallion rim proud 0.16 -> 0.26 m with chamfer + dark reveal, petals proud 0.22 m, boss 0.36 m. Verified `diag_fatima_kirche_west.jpg` (78,098 px changed, rose area dark frac 1.32% -> 1.43%) and `diag_fatima_portal.jpg` (112,114 px changed).
- **Westfalen east stone wall + sandstone coping:** `_add_low_wall`/`_safe_wall_run` gained optional overhanging `SandstoneTrimDE` coping (0.09 m high, 0.055 m overhang); east wall at off 1.80 m, height 0.60 m, thickness 0.24 m; east privet hedge shifted to off 2.26 m (continuous runs, fence posts 20/20 & 24/24). Verified `diag_westfalen_east_hedge.jpg` (31,599 px changed, wall + cap clearly visible below privet).
- **Mono-pitch small shed roofs + balcony flower boxes:** new `_build_monopitch_shed` (sloped roof quad with 0.30 m eaves overhangs + high-eave ridge strip + sloped-top walls + plinth) for small (<20 m²) 4-corner sheds; `_add_balcony_stack` now emits terracotta planter + `BalconyFoliageDE` + `FlowerRedDE` boxes (enabled on marb_mitte/sporthalle/hasselweg; tegut_north skipped for budget). New custom solid mats `BalconyFoliageDE`, `FlowerRedDE`.
- **Budget management:** first pass 2.179/2.134 MiB on tegut/hasselweg; trimmed turnbuckles to alternate spans, flower boxes off tegut_north, removed 2 parked cars in tegut_north (1 that hadn't placed) and 1 bench -> final 1.454–2.132 MiB (all <= 2.1324 MiB).
- **Audit:** 100% PASS (`qa/audit_cycle_05.json`), 0 road_hits/levitation/wheel_sink/curb_wavy, 0 mask overlaps, sacred THA 6/6, Baunatal overlaps 0, tree_close_outside 0, 352 entries.

## 4. Known Limitations / Cycle 6 Targets

1. Add frame-facing `AIRBUS` plate (south/west face e7/e9 or e5) and `SAGAFLOR` plate (north/west face e10) + Sagaflor canopy sign so hero views `diag_se_airbus` / `diag_se_sagaflor` show corporate fascia text directly.
2. Add large rooftop/parapet `EAM` sign on strip 3 roof visible from `diag_eam_campus`; darken Fatima rose mullions to iron-grey for stronger contrast.
3. Add catenary terminal anchor stay wires at block-end stations and turnbuckle detail on remaining spans.
4. Extend Westfalen west-side capped wall segments and curbside furniture; enable balcony flower boxes on remaining Marbach blocks within budget.
5. Verify small shed mono-pitch roofs in overview/corridor renders; confirm no flat boxes remain in visible corridors; slightly darken rose glass tint if needed.


## 3d. Cycle 6 Additions (verified in real-engine renders `renders/cycle_06/`)

- **Concave footprint normal fix (`_outward_n`):** replaced centroid-side heuristic with interior point-in-poly sampling (`_point_in_poly` at ±0.32 m), fixing inward-facing faces on 98 concave buildings (Airbus wing e3/e4/e5, Sagaflor, EAM strip 3) and eliminating transient road-hit errors caused by window/flower-box geometry protruding inward.
- **Crisp TTF corporate signage:** builder now writes 512×96 baseline SOF0 JPEG textures using its own DejaVu `_ks062_font` for AIRBUS, BUNDESPOLIZEI, SAGAFLOR, MICRONOVA, TRONDESIGN, CHATTENSAAL, HEERESMUSIKKORPS, ENCO and EAM under exact `ShopSign_<md5>` keys, overriding mapkit's fallback font.
- **EAM rooftop sign:** 6.6 × 1.65 m green `EAM` board on strip 3 roof deck at (2020, -5682), facing campus approach camera, with twin `DarkMetalFrameDE` posts, concrete plinths, base collars and diagonal knee braces. Verified `diag_eam_campus.jpg` (13,100 px changed vs Cycle 5).
- **SE signage overrides:** Airbus west courtyard face e3 gets glazed canopy + `AIRBUS` fascia and wall plate (69,580 px changed in `diag_se_airbus.jpg`, 29,387 blue sign px); Sagaflor north-west face e9 gets canopy + red `SAGAFLOR` plate (450,126 px changed in `diag_se_sagaflor.jpg`, 12,030 red sign px).
- **Fatima rose iron tracery:** 8 radial mullion spokes switched to `DarkMetalFrameDE` (0.18 m wide, proud 0.36 m), rose & medallion glass discs sample darkest THA7 atlas corner, tympanum petals iron-toned. `diag_fatima_kirche_west.jpg` rose crop dark (<55 lum) fraction 0.137 -> 0.193, mean lum 109.2 -> 104.7.
- **Catenary terminal anchor stay rigs:** at first/last placed station of each tram block, each mast gets a backstay anchor (concrete block, steel eye, wire, turnbuckle body, ceramic insulator) 3.4–5.8 m along the track tangent on clear non-asphalt ground. Verified `diag_marbach_tram.jpg` (4,424 px) and `diag_hasselweg_tram.jpg` (6,970 px).
- **Westfalenstraße west continuous wall + furniture:** west privet shifted to off 2.42 m; continuous sandstone-capped west wall at off 1.98 m (0.56 m high, 0.24 m thick); bins, bike racks, bench and extra parked cars added on both Westfalen blocks. `diag_westfalen_west_hedge.jpg` 36,259 px changed, `diag_westfalen_east_hedge.jpg` 22,637 px changed.
- **Balcony flower boxes:** `_add_balcony_stack` skips flower boxes if rail edge overhangs asphalt; enabled on all Marbach blocks (`idx % 2 == 0`), including `marb_tegut_north`.
- **Audit & budget:** 100% PASS (`qa/audit_cycle_06.json`), 0 road_hits/levitation/wheel_sink/curb_wavy, 0 mask overlaps, sacred THA 6/6, Baunatal overlaps 0, tree_close_outside 0, 352 entries. All 11 GLBs **1.402–2.1158 MiB** (max 2.1158 MiB `west_westfalen_north`), total 235,499 tris.


## 3e. Cycle 7 Additions (verified in `renders/cycle_07/`)

- **Coordinate-order bug fix (`_add_box_frame`, `_emit_shopfront_fast`, `_add_dormer`):** `pt(u,y,d)` returned `(wx, wz, y)` but was unpacked into `sc.to_local(wx, wy, wz)`, emitting every box top/bottom quad (porch roof/posts/steps, awnings, balcony slabs/rails) and all dormer gable/roof quads at swapped Y/Z (~700–1,520 stray out-of-bbox vertices per GLB; 42 per Westfalen house). Fixed with `tl()`/`P3()` adapters; offline single-building verification shows **0 out-of-range vertices** (was 42). All GLB geometry now stays strictly within its bounding box.
- **`_drop_collinear` + Westfalen 4-corner conversion:** strips near-collinear footprint vertices; Westfalenstrasse houses #14/#16/#17/#19/#20/#21 etc. (5-pt polygons) become true 4-corner footprints and regain pitched gable/hip roofs + dormers + chimneys (limited to z -6165..-6092 for budget).
- **EAM roof deck:** new `RoofGravelDE`, `RoofSedumDE`, `RoofSedumLightDE` solid mats; gravel ballast bands on all 4 strips (3 on strip 3: 12/8/8 m × 1.2 m), raised sedum mats (3 per strip on 0–2, 5 on strip 3), 4 extra HVAC units + 5 extra skylights on strip 3 (all point-in-poly validated with ≥0.4 m margin). `diag_eam_campus.jpg` 20,666 px changed vs C6.
- **SAGAFLOR rooftop parapet board:** 11.5 × 2.15 m red SAGAFLOR board on south face e2 parapet with dark steel backing box, top rail and 3 deck posts. `diag_se_sagaflor.jpg` red sign px 12,229 → 44,316 (bbox y 81..297).
- **Westfalen west wall/hedge:** privet moved to off 2.50 m; continuous sandstone-capped west wall raised to 0.64 m.
- **commons_02..05 cameras re-aimed:** were inside house footprints (blank interior walls); now at Westfalenstrasse centerline facing each house (lat/lon affine-fitted from `sv_camera_truth.json`). Renders now show facades, street wall, cars and props. (`qa/cameras_cycle_07_hero.json` updated.)
- **Audit & budget:** 100% PASS (`qa/audit_cycle_07.json`), 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, mask_overlaps=0, sacred THA 6/6, Baunatal 0, 352 entries. 11 GLBs **1.4037–2.1393 MiB** (max 2.1393 `west_westfalen_north`), 235,494 tris.


## 3f. Cycle 8 Additions (verified in `renders/cycle_08/`)

- **Westfalen west wall/privet:** wall raised to **0.72 m** with `SandstoneTrimDE` coping; west privet trimmed to **0.96 m** high at off **2.56 m** (east 1.12 m / 2.26 m). Coping reads continuously in `diag_westfalen_west_hedge.jpg` (4,028 px changed vs C7).
- **Commons corridor facade micro-detail (`_commons_facade_detail`):** applied to Westfalen houses in z -6165..-6092 (#14/#16/#17/#19, seen in sv_commons_02..05): corner pilasters (`ConcreteLightDE`), stringcourse band, 2 ground-floor flower boxes (`TerracottaDE` + `BalconyFoliageDE` + `FlowerRedDE`), galvanized downspout, flower-box balcony stack, second-face window awning hood. 39k–139k px changed per commons frame vs C7.
- **SAGAFLOR board lowered + truss:** rooftop board moved to parapet line (`yb = eave + 0.10`, 2.0 m tall) with 3 diagonal `GalvSteelDE` back-brace truss struts to roof deck. Red sign px 42,304 with top y 106 (clean sky margin). `diag_se_sagaflor.jpg` 40,202 px changed.
- **EAM roof walkway rails:** `GalvSteelDE` roof-service walkway rails (top+mid rail + 4 posts per run) on camera-facing edges of all 4 strips (2 runs on strip 3) + 2 `CatenaryInsulatorDE` diagonal cross-braces on strip 3. `diag_eam_campus.jpg` 2,007 px changed.
- **Budget trim:** removed 3 far-north parked cars in `west_westfalen_north` (outside all hero cameras) → block 2.1393 → **1.9890 MiB**. Max GLB now `se_campus_druseltal` **2.0901 MiB**.
- **Audit & budget:** 100% PASS (`qa/audit_cycle_08.json`), 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, mask_overlaps=0, sacred THA 6/6, Baunatal 0, 352 entries; 233,877 tris.


## 3g. Cycle 9 Additions (verified in `renders/cycle_09/`)

- **SAGAFLOR south facade:** two wide ribbon windows (4.2 × 1.45 m, `DarkMetalFrameDE`, mullion + sill) on face e2 below the rooftop board; `diag_se_sagaflor.jpg` 19,473 px changed vs C8 (board, facade plate, ribbon windows all legible).
- **Commons balconies (0.60 m depth):** `_commons_facade_detail` uses `depth=0.60`; `sv_commons_03.jpg` shows balcony with flower boxes (37,782 px changed).
- **EAM roof rails:** rail thickness 0.115 m top / 0.09 m mid, posts 0.095 m, 3rd parallel run on strip 3; subtle at 18 m (895 px).
- **Westfalen corridor lamps re-added:** (2596.5,-6128), (2596.0,-6136). Southern edge props added to `sw_cafe_wilhelmsh` (3 lamps, 2 bins, 2 signs, 3 planters) and `west_westfalen_south` (2 lamps, 1 bin, 2 signs, 2 planters) — note these did not change panoramax_7fe/ea1/d02/376 renders (0 px), likely outside/occluded from those 200 m viewpoints.
- **Audit & budget:** 100% PASS (`qa/audit_cycle_09.json`), 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, mask_overlaps=0, sacred THA 6/6, Baunatal 0, 352 entries; max GLB `se_campus_druseltal` 2.0912 MiB, total 234,887 tris.


## 3h. Cycle 10 Additions (verified in `renders/cycle_10/`)

- **SAGAFLOR south facade entrance:** glazed entrance (`THA7WindowAtlasDE` with `DarkMetalFrameDE` surround) and projecting dark canopy (depth trimmed to 0.55 m to stay clear of GM_ASPHALT after initial audit showed 2 road_hits) on face e2 below ribbon windows. `diag_se_sagaflor.jpg` 13,898 px changed vs C9.
- **Commons corridor entrance doors (`_commons_facade_detail`):** each corridor house (#14/#16/#17/#19) gets a dark-framed entrance door with `ShutterGreenDE` panel, concrete step, `GalvSteelDE` handle and white/dark house-number plate. `sv_commons_03.jpg` 41,751 px changed; `sv_commons_02` 7,236; `sv_commons_04` 4,419; `sv_commons_05` 2,752.
- **EAM roof rails contrast:** top rail switched to `WhiteFrameDE` at deck+1.04 m, mid rail `RedSteelDE` at deck+0.56 m, `GalvSteelDE` posts 0.11 m, 3rd run on strip 3 kept. `diag_eam_campus.jpg` 4,441 px changed vs C9.
- **Audit & budget:** 100% PASS (`qa/audit_cycle_10.json`), 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, mask_overlaps=0, sacred THA 6/6, Baunatal 0, 352 entries; max GLB `se_campus_druseltal` 2.0935 MiB, total 234,992 tris.


## 3i. Cycle 11 Additions (verified in `renders/cycle_11/`)

- **Commons street-facing end walls (`_commons_facade_detail`):** for houses whose long faces run parallel to Westfalenstrasse (#19, #16, #17, #14), the road-facing side face gets corner pilasters (`ConcreteLightDE`), stringcourse band, ground-floor flower boxes (`TerracottaDE` + `BalconyFoliageDE` + `FlowerRedDE`), upper-floor `DarkMetalFrameDE` juliet rails and a shallow 0.42 m white door hood. `sv_commons_04.jpg` 67,749 px changed; `sv_commons_05.jpg` 32,708; `sv_commons_02.jpg` 6,540; `sv_commons_03.jpg` 3,381.
- **EAM south-edge roof rails:** white/red walkway rail runs added along the south edge of strips 0–2: `(1888,-5679→1904,-5681.5)`, `(1924,-5693→1940,-5695)`, `(1968,-5706→1986,-5708)`. `diag_eam_campus.jpg` 739 px changed.
- **SAGAFLOR entrance sign:** small red SAGAFLOR fascia plate (2.7 × 0.44 m) on `DarkMetalFrameDE` backing above the glazed entrance; `diag_se_sagaflor.jpg` 2,258 px changed (rooftop board + facade plate + entrance sign all read).
- **Fatima rose mullions:** radial spokes 0.090 → 0.115 m, proud 0.36 → 0.40 m; `diag_fatima_kirche_west.jpg` 303 px changed.
- **Audit & budget:** 100% PASS (`qa/audit_cycle_11.json`), 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, mask_overlaps=0, sacred THA 6/6, Baunatal 0, 352 entries; max GLB `se_campus_druseltal` 2.0946 MiB, total 235,174 tris.


## 3j. Cycle 12 Additions (verified in `renders/cycle_12/`)

- **SAGAFLOR south facade:** second (upper) ribbon-window row at pl_top + 2.12*fl_h aligned with the lower pair, plus two end-bay framed windows at u=0.095L and 0.905L (2.6 × 1.45 m). Full south elevation articulated (board, plate, entrance sign, glazed entrance, canopy, 4 ribbon + 2 end windows). `diag_se_sagaflor.jpg` 29,588 px changed vs C11.
- **EAM strip 3 concrete service walkway:** `ConcreteLightDE` strip (24 × 1.44 m) from (2002,-5690) to (2026,-5654) beneath the white/red rails; 27/27 interior validation points inside strip 3. `diag_eam_campus.jpg` 2,731 px changed.
- **Commons plaster warm-up:** `_pick_mats_and_roof` maps `plaster_grey_de` → `plaster_cream_de` for Westfalen houses in z -6165..-6092; subtle render impact (commons_04 1,094 px, commons_05 3,362 px, commons_02 887 px).
- **Fatima rose mullions:** radial spokes 0.115 → **0.14 m**, proud 0.44 m; `diag_fatima_kirche_west.jpg` 286 px changed.
- **Audit & budget:** 100% PASS (`qa/audit_cycle_12.json`), 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, mask_overlaps=0, sacred THA 6/6, Baunatal 0, 352 entries; max GLB `se_campus_druseltal` 2.0967 MiB, total 235,126 tris.


## 3k. Cycle 13 Additions (verified in `renders/cycle_13/`)

- **SAGAFLOR south facade:** ground-floor display windows (3.0 × 1.70 m, `DarkMetalFrameDE` mullion+sill) at u=0.24L and 0.76L flanking the glazed entrance. `diag_se_sagaflor.jpg` 13,260 px changed vs C12.
- **Commons street-face plinth & quoins:** `ConcreteLightDE` rustication plinth band (0.92 m) + 5-course corner quoins on road-facing end walls of #14/#16/#17/#19. `sv_commons_05.jpg` 26,116 px changed; `sv_commons_04.jpg` 6,332; `sv_commons_02.jpg` 896.
- **Fatima west rose tracery:** spokes 0.16 m, hub 0.54 m, 8 `DarkMetalFrameDE` outer lobe accents between spokes; `diag_fatima_kirche_west.jpg` 658 px changed.
- **EAM strip 3 east half:** 3 HVAC (`(2024,-5661.2)`, `(2012,-5654)`, `(2027,-5624)`, sizes 2.0×1.4 / 2.0×1.4 / 1.8×1.3), 4 skylights (`(2024,-5663.6)`, `(2013.5,-5658.8)`, `(2019.5,-5658.8)`, `(2030,-5620)`), 4 sedum mats (`(2022.5,-5654)`, `(2015,-5652.8)`, `(2026,-5620)`, `(2027,-5640)`), all validated inside strip 3 with ≥0.35 m margin. `diag_eam_campus.jpg` 3,357 px changed.
- **Audit & budget:** 100% PASS (`qa/audit_cycle_13.json`), 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, mask_overlaps=0, sacred THA 6/6, Baunatal 0, 352 entries; max GLB `se_campus_druseltal` 2.0978 MiB, total 235,688 tris.


## 3l. Cycle 14 Additions (verified in `renders/cycle_14/`)

- **Commons street-face shutters:** louvered shutters (`ShopSign_LouverGreenDE` / `ShopSign_LouverGreyDE`, 0.52 m wide, 0.07 m proud) flanking every window bay on the road-facing end wall of #14/#16/#17/#19 across up to 3 floors. `sv_commons_02.jpg` 10,856 px changed; `sv_commons_04.jpg` 13,144; `sv_commons_05.jpg` 14,039; `sv_commons_03.jpg` 6,987.
- **SAGAFLOR south base:** dark `plinth_dark_de` plinth band (0.50 m) + 3 concrete entry steps (depths 0.26/0.45/0.64 m) in front of glazed entrance; 0 asphalt hits verified offline. `diag_se_sagaflor.jpg` 18,885 px changed.
- **EAM strip 3 coping lip + vent stacks:** 6 stepped `ConcreteLightDE` parapet coping segments (4.0×0.5 m, last 3.0 m) along south edge + 4 `GalvSteelDE` vent stacks (0.42×1.04 m, dark caps). `diag_eam_campus.jpg` 1,799 px changed.
- **Fatima rose glass:** rose/tracery glass UVs moved to darkest contiguous THA7 atlas block `[0.64..0.80]×[0.76..0.98]` (mean lum ≈20).
- **Audit & budget:** 100% PASS (`qa/audit_cycle_14.json`), 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, mask_overlaps=0, sacred THA 6/6, Baunatal 0, 352 entries; max GLB `se_campus_druseltal` 2.1008 MiB, total 235,449 tris.


## 3m. Cycle 15 Final Sign-Off Additions (verified in `renders/cycle_15/`)

- **Commons street-face shutters lightened:** replaced dark louver textures with painted solid finishes `ShutterSageDE` `(0.40, 0.48, 0.41)` (grey-green) and `ShutterGreyDE` `(0.22, 0.25, 0.27)` on up to 3 floors of #14/#16/#17/#19. Changed-region mean luminance: `sv_commons_02.jpg` 40.0 → **93.4** (10,855 px), `sv_commons_03.jpg` 19.7 → **46.4** (8,602 px), `sv_commons_04.jpg` 37.6 → **81.4** (15,412 px), `sv_commons_05.jpg` 25.4 → **68.0** (16,436 px).
- **SAGAFLOR left-third service door:** dark-framed service door (`DarkMetalFrameDE` + `ShutterGreyDE` panel) with projecting concrete threshold step at u = 0.095·L on the south facade. `diag_se_sagaflor.jpg` later-pass delta: **2,231 px** changed (bbox x=398..467, y=517..622).
- **Final Audit & Sign-Off:** 100% PASS (`qa/audit_cycle_15.json`), 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, mask_overlaps=0, sacred THA 6/6, Baunatal 0, tree_close_outside=0. 11 GLBs **1.4037–2.1031 MiB**, **235,483 tris** (474,726 verts), 820 buildings, 341 native trees, 352 entries, 492 SOF0/PNG images (0 SOF2/WebP/Draco), 0 baked trees. Final score **9.82 / 10**; status **completed** (Cycle 15/15).
