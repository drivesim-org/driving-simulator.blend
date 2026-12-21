# KS-067 — Habichtswald / Dörnberg Foothills (Tier 3, Bad Wilhelmshöhe)

- **bbox_world**: `[-820, 400, -6400, -4300]` | **anchor_xz**: `[-210, -5350]` | **tiles**: `398..400 x 387..391`
- **Terrain**: live `.fsb` elevation spans 339 m (SE Druseltal valley) to 522 m (SW Habichtswald ridge), relief ~183 m. Only ~16% of the sector has LoD2/OSM buildings; the majority is steep forested Habichtswald ridge & valley slopes.
- **Landmark note on refs**: All 10 `refs/street_refs/commons_01..10.jpg` are Wikimedia ISS Earth/Netherlands/Denmark photos (bad geolocation match by `fetch_sector_refs.py`). None depict KS-067. Visual QA therefore relies on `aerial_dop20.jpg` + live `.fsb` terrain + custom real-engine hero renders (`renders/cycle_07/check_*.jpg`, `hero_*.jpg`, `aerial_*.jpg`, `valley_druseltal.jpg`).

## Data Pipeline Note (Cycle 2 Fix)
- `kbk.load_sector_gt` substitutes an OSM polygon when the nearest OSM building is within 14 m, which caused 49 small LoD2 houses (and all 6 Neu Holland parcel hulls: `z5sH/z5sK/z5sL/z5sM/z5sN/z5sO`) to receive oversized neighbouring polygons in Cycle 1.
- **Cycle 2 fix**: `prepare_buildings()` reads `lod2_ground_truth.json` convex hulls directly for all 109 standard houses, and only copies OSM `building`/`roof_shape`/metadata when polygon area matches LoD2 `footprint_area_m2` within 38%. Individual Neu Holland outbuildings now use their real small footprints (`z5sK` 12.2×3.5 m, `z5sL` 8.2×2.8 m, `z5sM` 6.3×2.6 m). The 0.9 m flat terrace `z5wa` is excluded.

## Real Geography & Clusters (from LoD2 + OSM + DOP20)
1. **Neu Holland / Hüttenbergstraße (SW, x -820..-710, z -6400..-6250)**:
   - **Neu Holland** historic guesthouse/restaurant (LoD2 `z5sH`, 151.7 m², 15.9 m): 3-floor gabled slate roof, half-timber Fachwerk upper facade + gable triangles, 2-floor timber gallery balcony, bold 3D road-facing `GASTHAUS NEU HOLLAND` dark-red/gold fascia + TTF PIL sign + 3 gooseneck lamps, 2 scalloped/pleated red fabric awnings with cream trim pleats & support arms, side-hung wrought-iron `NEU HOLLAND` bracket sign, pitched entrance porch on 2 timber posts with half-timber Fachwerk gable (tie-beam, king post, diagonal struts, raking bargeboards, timber Kopfband brackets), 3 granite entrance steps, stone forecourt apron, 2 stone chimneys, roof dormer, gutters/downspouts, stone garden walls.
   - Outbuildings `z5sK` (42.3 m², 2 fl), `z5sL` (22.8 m², 2 fl), `z5sM` (16.2 m², 1 fl) with real small footprints + chimneys.
   - Adjacent apartment houses along Krähhahnstraße (`9RMP`, `9RMQ`, `9RMO`, `z5uR`, `z5sa`, etc.) and Hüttenbergstraße.
   - NVV bus stop **Neuholland** (2 poles: `-673.6,-6198.2` & `-753.3,-6252.5`, shelter at `-668.4,-6199.9` rotated yaw 158° so open front faces road + granite boarding pad, 4-panel 512px NVV/Bergpark/Habichtswald poster atlas, interior & exterior glazed shelter poster vitrines, two-post glazed timetable display case with rain hood, 4-hoop galvanized cycle rack + parked bicycle), recycling bank, Deutsche Post box, benches, bollards, guidepost, 3 parked cars, 5 lamps, 4 StVO signs, guardrails.
2. **Kleine Waldvilla (SW ridge, `-752.6, -6074.4`)**: LoD2 `z5Bs` (107.8 m², 1 level, 4.1 m, OSM chalet): alpine chalet with ~1.17 m roof overhangs, exposed timber purlins, fascia boards, timber gable accents, wide chalet balcony, stone plinth terrace; surrounded by dense conifer/oak/birch woods.
3. **Im Druseltal / Alte Drusel Corridor (center, x -580..-200, z -6150..-5900)**:
   - **MountainPark Kassel** hotel complex (OSM `way/320018733`, `building=hotel`, LoD2 `z5AU` 1068.7 m²): 3 grounded bespoke UV-axis wings (`mp_nw_wing` gable, `mp_mid_link` gable + shopfront, `mp_east_wing` hip) clear of `GM_ASPHALT`; east hip wing roof monitor/lantern cupola with slate ridge cap tiles, end caps, 2 turned `GalvSteelDE` finials, 4 galvanized roof vent stacks, gable louvers, articulated monitor & upper-floor window mullions/sills; mid-link skylights, dormers, chimneys, porte-cochere entrance canopy on 2 steel columns, balconies, galvanized valley box gutters with lead upstands at NW-Mid and Mid-East junctions, stone forecourt terrace, cobble parking bay (3 stalls) + parked cars.
   - **Alte Drusel** NVV stop (`-423.5,-6087.3`, pylons `-423.26,-6097.88` & `-427.6,-6076.8`, shelter at `-425.7,-6076.8` + boarding pad), benches, 37 stone retaining-wall segments, 5 StVO signs, lamps, culvert boulders at Drusel ruins (`z5AT/z5AS`).
   - Hillside residential villas/apartments along *Im Druseltal*: `z5Bv` (Im Druseltal 97, 322 m², 20.6 m, 6 floors, 2 balcony stacks, 2 chimneys, 1.5 m downhill retaining wall).
   - **Tree anomalies**: LoD2 `z5qR/z5qS/z5qT/vc/Bz/BC/By/BD` tiny hulls with 14–24 m DEM-noise heights -> not modeled as towers; replaced by native forest edge trees.
   - **LoD2 DEM-vs-ground artifact**: blocks `z5Bo/z5Bg/z5Bc/z5Bk/z5Br/z5Bj` report 22–44 m; corrected via `roof_z_m - live_ground_y` (~9.8 m, 3 floors).
4. **Neue Drusel / Im Druseltal East (x 40..140, z -5920..-5865)**:
   - Large hillside apartment blocks `z5w0` (319 m², 18.9 m), `z5w8` (313 m², 18.1 m), `z5w4` (146 m², 11.2 m), garages/hotel annex `z5qU`.
   - NVV stop **Neue Drusel** (pylons `58.13,-5883.23` & `90.84,-5864.89` + boarding pad), post box, 5 benches, 3 guideposts, 4-bay granite parking strip `x49.4..53.8, z-5889.4..-5863.6` with painted white stall stripes strictly off asphalt, 4 cars seated flush on bay `y_fn` + 2 roadside cars, StVO Z286 sign, 3 waste bins, 5 StVO signs, lamps, guardrails, retaining walls, dense Neue Drusel hill forest.
5. **Zeche-Marie-Weg / Apolloberg Foothills (NE, x -280..-210, z -4870..-4805)**:
   - Hillside lodges at 392–398 m: `z5zg` (202 m², 14.9 m, 4 floors, 2 balcony stacks, 2 chimneys), `z5z6` (133 m², 11.0 m), `z5za/zf/zd/zk` + forest edge cottages.
   - Picnic site at `-246.7,-4774.5` (bench + hex concrete planter), guidepost at Bilsteinklippen board (`-208.6,-4617.3`), 7 parked cars, 3 waste bins, bollards, 19 wall segs, lamps, dense forest canopy + 473 trees.

## Sub-block Partition (8 GLBs, all <= 2.1156 MiB, Cycle 6)
- **Z1 `ks067_west_neu_holland`** (2.116 MiB, 50,263 verts, 472 trees): Neu Holland inn hero (scalloped awnings + Fachwerk porch gable) + 3 outbuildings + 5 full-detail village houses, rotated road-facing bus shelter + NVV 4-panel atlas vitrines + two-post timetable case + 4-hoop cycle rack & bicycle, recycling bank, post box, benches, bollards, guidepost, guardrail, walls, 3 parked cars, 3 waste bins, 8 varied-height hedges, 3 timber fences, grooved-stone garden planter + 2 linden garden trees behind `b_100`, 4 signs, 5 lamps, 472 raw trees.
- **Z2 `ks067_west_waldvilla`** (1.628 MiB, 38,132 verts, 258 raw / 231 kept trees): Kleine Waldvilla hero (alpine chalet with overhangs, purlins, east balcony) + 14 standard houses (paver walkways, driveway aprons, letterboxes, eave fascia, hip vents), 32 wall segs, 58 guardrail posts, **6 hedges incl. 3 new Cycle-6 front-yard privet hedges, 2 low stone garden planters**, 2 bins, 7 lamps, 3 curbside cars, 3 garden lindens, +2 Cycle-6 forest boxes closing W/SW DOP gaps (`(-680,-5835,55,95,72)`, `(-680,-5720,50,70,44)`).
- **Z3 `ks067_center_mountainpark`** (2.026 MiB, 46,662 verts, 208 trees): MountainPark 3-wing hero (east wing monitor with ridge tiles/finials/vents/mullions; NW-wing SE gable now glazed `HOTEL EINGANG` lobby storefront + upper mullions + 2 gable louver vents; rebuilt SE forecourt two-tier granite terrace, riser, 8 m approach walkway, 4 shrub-filled planter walls, `SCHLOSSHOTEL / MOUNTAINPARK` monument sign, 6 bollard lamps) + Im Druseltal 97 hero + 13 standard blds, 30 wall segs, 4 culvert boulders, Alte Drusel stop + pad, cobble parking bay, 3 parked cars, 2 benches, 5 signs, 3 lamps, 1 hedge, 208 raw trees.
- **Z4 `ks067_center_north`** (1.545 MiB, 34,298 verts, 523 raw / 509 kept trees): 27 hillside houses (yard walkways/letterboxes/hip vents), 33 wall segs, **5 hedges incl. 3 new Cycle-6 front-yard hedges, 2 low weathered-stone planters**, 7 lamps, 5 signs, 3 cars, 4 garden lindens, 8 Cycle-5 ridge boxes closing mid-north Habichtswald canopy (323 trees in x -350..-50, z -5400..-4900), 523 raw trees.
- **Z5 `ks067_east_neue_drusel`** (2.115 MiB, 50,830 verts, 261 raw / 260 kept trees): 11 buildings (z5w0/z5w8 lush flower-box balcony stacks, chamfered planters, portals/mullions; z5w4/z5qU), Neue Drusel stop + pad, 4-bay painted granite parking strip + 6 cars + Z286 sign + 4 galvanized bay-end bollards, post box, 5 benches, 3 guideposts, guardrail (26 posts), 18 wall segs, 3 bins, 4 lamps, 3 hedges, 5 signs, 261 raw trees.
- **Z6 `ks067_north_apolloberg`** (1.810 MiB, 39,907 verts, 642 raw / 637 kept trees): Apolloberg lodge hero (hip attic vents) + 4 buildings, picnic bench/planter, 2 guideposts, 7 parked cars, 3 waste bins, bollards, 19 wall segs, 4 lamps, 3 hedges, **5 new Cycle-6 N/NE & east forest boxes** (`(-470,-4890,55,105,70)`, `(230,-5450,60,70,40)`, `(330,-5350,60,70,36)`, `(360,-4960,38,80,36)`, `(30,-4850,60,55,34)`) closing sparse DOP cells.
- **Z7 `ks067_south_village_east`** (1.727 MiB, 39,345 verts, 47 raw / 35 kept trees): 21 Krähhahnstraße village houses (garage doors/canopies/aprons, walkways/driveways/letterboxes/eave fascia), 29 wall segs, 2 benches, 3 bollards, guidepost, guardrail (15 posts), 4 cars, 3 bins, 5 lamps, **5 hedges incl. 3 new Cycle-6 front-yard hedges, 2 low stone garden planters**, 1 sign, 47 raw trees.
- **Z8 `ks067_south_village_west`** (1.409 MiB, 31,153 verts, 27 raw / 19 kept trees): 12 Hüttenbergstraße west houses (full-detail portals/walkways/driveways/letterboxes/dormers/balconies/mullions/eave fascia/hip vents; garages `om5y`/`z5sB` with ribbed `GarageDoorSteelDE` doors/canopies/ridge caps/aprons), 22 wall segs, 9 hedges, 3 timber fences, stone garden planter behind `(-801.4,-6357)`, 3 linden trees, 2 parked cars, 3 lamps, 27 raw trees.

**Total (Cycle 6)**: 8 GLBs (**14.375 MiB** combined, max 2.1156 MiB), **2378 entries** (8 GLBs + **2370 registered native trees**: conifer 711, oak 678, birch 601, linden 380; scale 0.84–1.32 ≈ 9.7–19.3 m tall; 0 GLB tris), 330,590 verts, ~1,600 collision boxes. Sector-local `build/tex_cache_opt` + per-block PBR max_dim caps (Z1 200, Z3/Z5 240, Z2/Z4/Z7/Z8 256, Z6 320).
**Custom QA cameras**: `qa/custom_cameras_cycle_06.json` (22 hero/aerial/check cameras incl. relocated `hero_waldvilla`, `hero_apolloberg`, `hero_neuedrusel`, new `check_mp_lobby`, `check_neuedrusel_hero`) rendered to `renders/cycle_06/*.jpg` (`custom_summary.json`: 22/22 ok, 1280x800).

## Hard-Gate Strategy
- True LoD2 convex hulls + DEM-corrected heights (`roof_z_m - live_ground_y` when anomaly > 4 m) + `h >= 1.9 m` filter (drops flat terrace `z5wa`).
- Windows via compact 6-tri framed `THA7WindowAtlasDE` + 3D sills on all 4 faces + articulated 3D mullions/transoms on large/hero buildings; balconies use `bh.add_balcony_stack` with overlapping compact windows suppressed via `skip_floors_by_face`; entry portals skip ground window on their face.
- Roof details built winding-safe (`_quad_out`/`_tri_out`), grounded or seated on roofs (chimneys pierce ridge; dormers/skylights sit on slope; gutters wrap eaves; monitor ridge caps/finials/vents seated).
- Garages use `GarageDoorSteelDE` (emissiveFactor == [0,0,0], `add_garage_details`).
- All props strictly off `GM_ASPHALT` (`is_asphalt` checks + `poly_clear`), grounded with buried skirts (`-0.30..-0.45 m`), StVO signs authored world-space (`add_stvo_sign_grounded`).
- 0 baked 3D tree tris; 0 forbidden hedge tokens; 0 FS_COLLIDER; 0 emissive Spandrel/Garage; 0 progressive JPEG/WebP/Draco; 0 Cyrillic; 0 mask overlaps; sacred THA 6/6 intact.

## Cycle 7 Delta (2026-12-20)
- **Neu Holland bus stop**: relocated `check_nh_busstop` camera to (-660,-6215) facing shelter (dark 0.488->0.232, meanRGB 83/98/78); added timber bench at (-656,-6197.5), privet hedge (-667.5,-6194.6)->(-663,-6191.6), and 2 low stone planters ((-665,-6192.8)->(-662.2,-6192.8), (-660.5,-6192.2)->(-657.7,-6192.2)).
- **Z2/Z4/Z7 hillside yards**: +2 timber garden benches (compact helper `add_garden_bench_compact`), +2 ground-verified timber yard fences and +2 low stone planters per zone; all clear of asphalt/buildings/hedges (audit 0 road hits/0 levitation).
- **MountainPark forecourt**: +2 visitor cars along approach walkway (yaw 336.6°), +2 shrub planters flanking walkway, framed 512px PIL `SCHLOSSHOTEL MOUNTAINPARK` directory/site-plan board beside entrance monument sign (`add_mp_directory_mat`, `add_terrace_planter` helper added for deck-seated planters); new `check_mp_forecourt` (from (-367.5,-6047.0)) & `check_z2_yard` cameras.
- **Forest (+155 trees -> 2525)**: +5 Z6 boxes closing x[380,400] z[-5000,-4880] (5->21) and x[180,280] z[-5200,-5100] (8->76).
- **Headroom**: Z1 PBR cap 152 px (2.1101 MiB), Z3 cap 188 px (2.1286 MiB); all 8 GLBs <= 2.1286 MiB; total 342,425 verts, 14.715 MiB; 24/24 custom cameras rendered; audit 100% PASS.

## Cycle 8 Delta (2026-12-20)
- **Headroom**: Z3 PBR cap 188->176 (2.1286->2.0918 MiB), Z5 cap 240->216 (2.1150->2.0907 MiB); max GLB now Z1 2.0951 MiB (all 8 <= 2.0951 MiB).
- **Z5/Z6 mid-hill yard props**: compact benches at (118.68,-5903.74) & (84.49,-5903.74) (Z5) and (-246.72,-4842.33) & (-254.20,-4849.01) (Z6); stone planters at (126.64,-5859.56)->(128.84,-5859.56), (138.13,-5884.31)->(138.13,-5882.11) (Z5) and (-240.45,-4863.04)->(-238.25,-4863.04), (-240.45,-4841.93)->(-238.25,-4841.93) (Z6).
- **Forest (+189 -> 2714)**: +3 Z6 boxes `(395,-5180,42,120,200)`, `(395,-5395,38,70,80)`, `(180,-4380,560,95,170)` closing far-east seam x[350,400] z[-5300,-5050] (3->63) & far-N belt z[-4500,-4300] (14->116).
- **New cameras**: `check_z5_yard` (129,-5910 -> 116,-5898) and `aerial_far_east` (360,-5000 -> 300,-5250); 26/26 custom renders ok, audit 100% PASS, 343,865 verts, 14.684 MiB.

## Cycle 9 Delta (2026-12-20)
- **Headroom**: Z1 cap 140 px (2.0977 MiB), Z3 cap 168 px (2.0919 MiB), Z5 cap 206 px (2.0898 MiB); all 8 GLBs <= 2.0977 MiB (total 14.840 MiB, 348,321 verts).
- **Forest (+671 -> 3385)**: Z5 +4 boxes `(-85,-6060,85,55,150)`, `(240,-6070,130,65,260)`, `(355,-6160,42,80,120)`, `(80,-6180,62,60,120)` -> SE band 1->358 trees; Z4 +4 boxes `(-330,-5510,72,68,200)`, `(-205,-5560,68,55,140)`, `(-300,-5430,70,50,120)`, `(-165,-5470,55,55,95)` -> mid-south 6->228 trees.
- **Yard & trail polish**: +4 front-yard timber fences (Z2 z5zP, Z4 z5zu, Z7 z5vd, Z8 z5sx), +4 privet hedges (Z2 z5zP, Z4 z5zu, Z6 z5z6, Z8 z5sA), +5 waymark guideposts (Z1 -781,-6246; Z2 -650,-6180; Z3 -433,-6086; Z4 -452,-6010; Z5 -164,-6068; Z8 -806,-6338).
- **New cameras**: `check_z8_yard` (-802,-6378) & `aerial_se_forest` (110,-6020 -> 150,-6180); 28/28 custom renders ok; audit 100% PASS.

## Cycle 10 Delta (2026-12-20)
- **Headroom**: Z1 cap 128 px (2.0873 MiB), Z3 cap 156 px (2.0771 MiB), Z5 cap 192 px (2.0582 MiB); all 8 GLBs <= 2.0873 MiB (total 14.793 MiB, 348,947 verts).
- **Trailside / yard details**: compact timber bench in Z1 (-762,-6264); weathered-stone shrub planter in Z2 (-649,-6207)->(-646,-6207) beside Druseltal road; +3 Habichtswaldsteig waymark posts (Z3 -540,-6135; Z6 -248,-4770; Z7 -618,-6395).
- **New camera**: `check_z2_planter` (-642,-6212 -> -647.5,-6207); 29/29 custom renders ok; audit 100% PASS.

## Cycle 11 Delta (2026-12-20)
- **Headroom**: Z5 cap 192->184 px (2.0896 MiB); all 8 GLBs <= 2.0896 MiB (total 14.861 MiB, 349,535 verts).
- **Neue Drusel wayfinding stele**: `add_wayfinding_stele("55.5,-5877.0", yaw=323°, height=2.10)` with granite plinth, dark steel body, galvanized cap and 384px PIL double-sided `HABICHTSWALDSTEIG / Neue Drusel / Bergpark / Herkules / Schlosshotel / Bus 110-114` map panel (`add_nd_wayfinding_mat`).
- **Z8 village benches**: +2 compact timber benches at z5sx (-793.19,-6385.66) & z5sA (-818.34,-6341.88).
- **New camera**: `check_nd_stele` (46,-5868 -> 55.5,-5877, look down over parking bay & stele); 30/30 custom renders ok; audit 100% PASS.

## Cycle 12 Delta (2026-12-20)
- **Headroom**: Z5 cap 184->172 px (2.0798 MiB); all 8 GLBs <= 2.0873 MiB (total 14.866 MiB, 350,243 verts).
- **New props/walls**: second compact timber bench at Neue Drusel clearing (46.0,-5870.0, yaw 180°); extra granite-capped dry-stone wall segments in Z2 (-615,-6175)->(-602,-6169) & Z6 (-266,-4866)->(-254,-4872).
- **Forest (+50 -> 3435)**: Z6 box `(385,-4460,20,150,120)` fills far-NE corner x[350,400] z[-4600,-4300] (8->60 trees).
- **New camera**: `check_z6_wall` (-256,-4876 -> -262,-4866); 31/31 custom renders ok; audit 100% PASS.

## Cycle 13 Delta (2026-12-20)
- **Gable attic vents**: `add_gable_louver_vent` applied to every other Z2/Z4/Z7/Z8 gable house (area>=55 m2, roof_h>=1.65m, 2 gable faces) — adds anthracite/galvanized louvered attic vents to plain gable triangles.
- **Planters**: +1 stone planter Z4 beside z5B5 (-278,-6006)->(-271,-6003); +1 stone planter Z7 beside z5v5 (-690,-6360)->(-684,-6359).
- **New camera**: `check_z4_gable` (-240,-5944 -> -262.1,-5946.7, pitch 6°): frames gable house, brick apartment block, hedge, bench, road & parked bicycles (meanRGB 80/92/80, dark 0.265). 32/32 custom renders ok; audit 100% PASS; max GLB 2.0873 MiB, total 14.921 MiB, 351,899 verts.

## Cycle 14 Delta (2026-12-20)
- **Z5 attic vents**: small gable louver vents applied to Z5 large gable houses (z5w8 30m gable block, z5w4), Z5 PBR cap 172->164 px (2.0841 MiB); all 8 GLBs <= 2.0873 MiB (total 14.926 MiB, 352,347 verts).
- **New camera**: `check_z5_vents` elevated (150,-5928, eye 24 m, pitch -8°) -> z5w8 apartment block/road/bus stop/forest; 33/33 custom renders ok; audit 100% PASS.

## Cycle 15 Final QA Sweep (2026-12-20)
- No geometry changes; re-ran audit (`--skip-build`) + pipeline renders: 100% PASS, 0 errors/warnings, all 8 GLBs <= 2.0873 MiB (total 14.926 MiB, 352,347 verts), 3443 entries incl. 3435 native trees, 0 overlaps/road/lev/sink/curb_wavy, THA 6/6, 0 baked trees, SOF0 only.
- C15 vs C14 diagnostics stable (diff 0.000–0.007); 33/33 custom renders ok; 10 comparison sheets in `renders/cycle_15/sheets/`. Status kept `in_progress`.
