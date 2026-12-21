# KS-071 — Harleshausen / Erloeserkirche (Tier 3, Harleshausen) — Architecture Notes

## 1. Ground-Truth Geometry & Terrain (live `.fsb` + LoD2 + OSM + DOP20)
- **BBox world**: `[1500, 3600, -9050, -8250]` (2100 m E-W x 800 m N-S), `anchor_xz = (2550, -8650)`, `anchor_y = 206.6 m`.
- **Relief**: `183.8 m .. 256.4 m` (72.6 m total). Steep wooded hillside rising to the west/north-west (`x < 1850`, up to 256 m), descending gently eastward to the Fulda/valley basin around `x = 3000..3500` (~195–200 m). Central Harleshausen ridge (`x = 2400..2900`) sits ~204–207 m.
- **FSB roads**: 419 edges (16 primary, 18 secondary, 30 tertiary, 208 residential, 124 service, 13 track), 192 junctions, 3 transit stops (`Bahnhof Harleshausen`, `Haroldplatz`, `Kassel-Harleshausen` + `Lerchenfeldstrasse`, `Todenhaeuser Strasse`, `Wilhelmshoeher Weg`), 0 tram rails, 313 traffic signs.
- **Road corridors**:
  - **Ahnatalstrasse** (tertiary/residential): E-W spine across the entire south edge of the district from `x=1523, z=-9009` east through `(2391.6,-8994.8)` -> `(2816.7,-8978.2)` -> `(3151,-8966)` (Haroldplatz) -> junction with Wolfhager Strasse.
  - **Harleshaeuser Strasse** (secondary): N-S spine from `(2701,-9071)` -> `(2743.6,-8870.1)` -> `(2790.2,-8621.8)` -> `(2811.3,-8550.9)` -> `(2874.4,-8418.4)`.
  - **Igelsburgstrasse** (residential): cross-connector `(2743.6,-8870.1)` -> `(2969.7,-8856.2)` -> `(3056.8,-8964.0)`.
  - **Wolfhager Strasse** (primary, B 251): SE diagonal `(3669,-8774)` -> `(3409,-8827)` -> `(3155,-9001)`.
  - **Todenhaeuser Strasse** (residential): W-E connector `(2167,-8672)` -> `(2529,-8628)` -> `(2811,-8551)`.
  - **Karlshafener Strasse**: N-S `(2529,-9218)` -> `(2391.6,-8994.8)` -> `(2383,-8872)` -> `(2375.7,-8648)`.
  - **Lerchenfeldstrasse**: NW residential `(1744,-8748)` -> `(1747,-8980)`.

## 2. Building Inventory (Hesse INSPIRE LoD2 + OSM)
- **1,462 matched buildings** in sector bbox (174 LoD2 matched in the western third + 1,288 unmatched OSM; total footprint ~106,560 m2). Median height 6.3 m, max 14.4 m (LoD2) / 27 m (OSM tower `way/222842980`).
- **Key landmarks & named buildings**:
  - **Harleshausen historic church core / Erlöserkirche legacy footprint**: legacy landmark `kassel_harleshausen_erloeserkirche` at `(2815,-8895)` (mask `[2650,2965] x [-9030,-8765]`) was the Wave14 multi-block placeholder. Real OSM church polygons for Harleshausen are: **Herz-Mariae-Kirche** (Ahnatalstr. 29, `way/219642355`, ctr `(2688.2,-8941.0)`, 564 m2, h=15 m, 1954–57 Josef Bieling postwar trapezoid concrete hall with free-standing 27 m campanile + 8 m cross) and **Neuapostolische Kirche** (`way/193717483`, ctr `(3250.4,-8939.6)`, 397 m2, h=10.65 m). Note: real Geoportal address of Ev. Erlöserkirche is Karlshafener Str. 4 (just south of KS-071 in KS-072 bbox `way/94571166` at `(2514.4,-9259.5)` built by KS-072). KS-071 keeps a bespoke **Herz-Mariae + free-standing campanile hero** at `(2688,-8941)` and a **Gemeindezentrum/Kirchhof plaza** around `(2782,-8891)` instead of generic boxes.
  - **Harleshausen Center / Nahkauf retail block** `way/219636542` `(2151,-8985)` 369 m2 h=10.65 retail; **Nahkauf Getraenkemarkt** `way/219714032` `(2181,-9032)`; **Eberwein** `(2195,-8992)`; retail block `way/193044887` `(2726,-8762)` 599 m2 (Jacques Wein-Depot area).
  - **Gemeinschaftshaus Harleshausen** `way/93114044` `(2985.8,-8591.3)` 642 m2 h=10.65 public; **Kita Harleshausen** `way/93114029` `(2849,-8577)` 891 m2 flat 1-story; **Binder Automobiltechnik** `way/88583158` `(2859,-8387)` 230 m2 h=7 commercial.
  - **Landesbetrieb Hessisches Landeslabor (LHL)** `way/156164519` `(3379.5,-9018.1)` 3,122 m2 h=10.65 large research campus; **Sporthalle Harleshausen** `way/93114036` `(3258,-8826)` 2,370 m2; **Ernst-Leinius-Schule** `relation/13807776` `(3256.6,-8715)` 1,849 m2 + `way/1228744804` `(3237.4,-8774)` 1,443 m2.
  - **Staedtische Kindertagesstaette Kirchditmold** `way/197707865` `(3564.2,-8514)` 876 m2.
  - **Steinbildhauer Betz** `way/222722839` `(2666.4,-9028)` 172 m2 flat industrial.
  - Dense 3–4 story apartment blocks (13.2 m gabled) along Karlshafener Str. / Igelsburgstrasse / Lippoldsberger Strasse (`way/193031724..193032588`, `way/244989862..244990182`) — classic 1950s–60s Harleshausen cream/ochre/warm plaster gabled apartment Zeilen with balconies.

## 3. Real Street Photo Findings (`refs/street_refs/`)
- `commons_01/02/04/05`: Harleshausen/Kirchditmold fringe along Im Todenhausen / Rehwiesen — lush green hillside gardens and Kleingarten plots, 2–3 story plastered homes with clay pitched roofs, hedges, narrow residential lanes, steep wooded/tree-covered slope.
- `panoramax_50e941bb`: Panoramax capture near `(2920,-7598)` (north of sector, Kirchditmold residential edge) — generic German residential street.
- `aerial_dop20.jpg`: Clear west-to-east contrast: dark-green wooded hill in the far west (`x=1500..1800`), grid of red-clay gabled apartments and detached homes across the middle (`x=1800..2950`), large flat-roof public/school/LHL complexes in the east (`x=3150..3500`). Harleshaeuser Strasse runs roughly N-S through the center of the sector; Ahnatalstrasse runs E-W across the south.

## 4. Sub-block Split (4 GLBs <= 2.20 MiB each, strictly disjoint masks)
Partition rects strictly inside `[1500, 3600, -9050, -8250]` (no remaining external masks inside KS-071 bbox):
1. `ks071_west_hillside_harleshausen.glb` — `[1500, 2200] x [-9050, -8250]` (700 x 800 m), anchor `(1850, -8650)`: wooded hillside west, all 174 LoD2 buildings, Ahnatalstrasse west commercial strip (Nahkauf, Kuehlmer, Eberwein), Lerchenfeldstrasse & Wilhelmshoeher Weg stops, Karlshafener Str. west residential, hillside native trees & hedges.
2. `ks071_erloeserkirche_core_center.glb` — `[2200, 2950] x [-9050, -8650]` (750 x 400 m), anchor `(2575, -8850)`: **Herz-Mariae-Kirche bespoke hero** (trapezoid concrete nave, ribbon clerestory, free-standing 27 m campanile + 8 m cross, covered walkway) at `(2688,-8941)`; **Kirchhof / Gemeindezentrum plaza** with bespoke community hall & open green plaza at `(2782,-8891)`; Harleshausen Center retail block `way/193044887` (Jacques Wein-Depot) at `(2726,-8762)`; Steinbildhauer Betz `(2666,-9028)`; dense 13.2 m gabled apartment rows; Harleshaeuser Str. central curbs, stop shelter, hedges, street trees.
3. `ks071_east_campus_wolfhager.glb` — `[2950, 3600] x [-9050, -8650]` (650 x 400 m), anchor `(3275, -8850)`: LHL research campus (`way/156164519`, 3,122 m2 flat ribbon-window complex), Sporthalle Harleshausen, Ernst-Leinius-Schule blocks, Neuapostolische Kirche (`way/193717483`), Haroldplatz stop, Bahnhof Harleshausen stop, Wolfhager Strasse (B 251) sidewalks/curbs/lamp rows, campus parking bays & street trees.
4. `ks071_south_todenhausen_harleshausen_str.glb` — `[2200, 3600] x [-8650, -8250]` (1400 x 400 m), anchor `(2900, -8450)`: south band along Todenhaeuser Strasse / Harleshaeuser Strasse south, Gemeinschaftshaus Harleshausen (`way/93114044`), Kita (`way/93114029`), Binder Automobiltechnik (`way/88583158`), Kita Kirchditmold (`way/197707865`), EDEKA area, Todenhaeuser Str. stop shelter + pylon, Schlossaeckerstrasse residential rows, hedges & trees.

## 5. Cycle 1 Fidelity Targets & Known Gaps to Track
- Use real LoD2 heights (`height_m`) and OSM polygons for every building; OBBs clipped/shrunk clear of live `GM_ASPHALT`; buried -1.8 m skirt from `add_building`.
- Lightweight 4-sided 3D proud-framed casement windows (`THA7WindowAtlasDE` glass + frames + mullions/sills) on all 4 facades so 4 GLBs stay <= 2.20 MiB each; shopfront glazing + signage bands on Nahkauf / Jaques Wein-Depot / Binder / commercial facades; balconies on 13.2 m apartment blocks.
- **Herz-Mariae-Kirche hero**: bespoke trapezoidal concrete hall (nave `~26 m x 18 m`, tapering toward altar), continuous clerestory ribbon window band, colored flank windows, shallow folded/gable roof, detached 27 m campanile with open belfry louvers and 8 m tall slender cross (total ~36 m) linked by covered colonnade arcade, church forecourt cobble apron & trees.
- **Gemeindezentrum / Kirchhof plaza**: bespoke warm-plaster community hall with gable clay roof + covered entrance canopy + open paved Kirchhof plaza + benches + hedges + trees in the open parcel at `(2782,-8891)`.
- Sidewalks, granite curbs, zebra crosswalks, NVV bus shelters + pylons + benches + bollards + post box + recycling banks + hex planters along Ahnatalstrasse / Harleshaeuser Strasse / Wolfhager Strasse / Todenhaeuser Strasse; organic `alphaMode="MASK"` privet hedges; native `tree_linden/oak/birch_lod1.glb` trees (>= 6 m separation, no masks).
- Watch list for Cycle 2: verify all 4 GLBs <= 2.20 MiB & audit exit 0; check density coverage (383 building cap across ~1,462 total — many small OSM buildings will need denser LOD2/lightweight shells in Cycle 2 if budget allows); check Herz-Mariae hero silhouette & campanile visibility from Ahnatalstrasse; check Kirchhof plaza scale vs DOP20; verify road_hits == 0, levitation == 0, mask_overlaps == 0.

---

## 6. Cycle 2 Update (8-Block Partition, 99% Building Coverage)

### 6.1 Cycle 2 Sub-block Split (8 GLBs <= 2.20 MiB, strictly disjoint masks)
| # | GLB ID | Rect `[x0,x1] x [z0,z1]` | Anchor | Blds | Tris | Size |
|---|--------|--------------------------|--------|------|------|------|
| 1 | `ks071_nw_west_hillside` | `[1500,2000] x [-9050,-8650]` | `(1750,-8850)` | 245/248 | 20,875 | 1.861 MiB |
| 2 | `ks071_nw_ahnatal_karlshafen` | `[2000,2530] x [-9050,-8650]` | `(2265,-8850)` | 231/231 | 19,034 | 2.176 MiB |
| 3 | `ks071_core_herz_mariae` | `[2530,3050] x [-9050,-8650]` | `(2790,-8850)` | 196/196 + 2 heroes | 21,938 | 2.093 MiB |
| 4 | `ks071_ne_campus_wolfhager` | `[3050,3600] x [-9050,-8650]` | `(3325,-8850)` | 187/187 | 20,531 | 1.924 MiB |
| 5 | `ks071_sw_forest_hillside` | `[1500,2000] x [-8650,-8250]` | `(1750,-8450)` | 50/50 | 11,454 | 1.658 MiB |
| 6 | `ks071_south_todenhausen_west` | `[2000,2530] x [-8650,-8250]` | `(2265,-8450)` | 166/166 | 20,807 | 2.163 MiB |
| 7 | `ks071_south_gemeinschaftshaus` | `[2530,3050] x [-8650,-8250]` | `(2790,-8450)` | 153/154 | 20,894 | 1.959 MiB |
| 8 | `ks071_se_kirchditmold` | `[3050,3600] x [-8650,-8250]` | `(3325,-8450)` | 217/217 | 19,886 | 2.169 MiB |

- Total: **1,445 / 1,459 generic OSM/LoD2 (99.0%)** + 3 bespoke hero structures; 424 native trees; 77 verified curb+sidewalk runs; 14 validated off-street parking bays; 94 lamp stations.
- All 8 GLBs pass audit: `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`.

### 6.2 Cycle 2 Architecture & Upgrades
- **Buildings**: exact cleaned OSM/LoD2 polygons (`safe_footprint`, shrink-to-clear GM_ASPHALT pad 0.50), per-building `height_m`, 4 detail tiers (`hero`/`detailed`/`mid`/`small`) with adaptive `tri_cap=15500`; custom lightweight shells with buried -1.1 m skirt, plinth, gable/hip/flat roofs, gable triangles, chimneys, proud-framed `THA7WindowAtlasDE` windows, shopfronts with PIL signage (`SHOP_OVERRIDES`), balconies; hero 4-edge buildings via `BuildingHandle` + `flush_faces`.
- **Herz-Mariae-Kirche hero** (`build_herz_mariae_kirche`, core `(2688,-8941)`): OSM-matched trapezoid nave (L -10.6..10.6, W 9.1 -> 6.3 m, eave 9.0 m, ridge 13.1 m), dark plinth band, vertical concrete fins (6 pairs flanks + 4 front), glazed portal + dark frame + canopy + bronze `HERZ-MARIAE-KIRCHE` plaque + 8-seg rose window, gable gold cross, dark corrugated roof (overhang 0.85 m, 8 rib pairs, dark fascia/ridge), 8-pane clerestory ribbon + white banding, 4 tall colored lancets (amber/blue/ruby/green), south side entrance with canopy, altar apse with amber/THA7 cross window + gold cross, 4-post arcade, 27.5 m campanile (4.0 m sq) with slate belfry + 12 louvers + white band + concrete piers + gold clock discs + parapet cap, 8.3 m gold cross (3.6 m crossbar + disc), forecourt cobble slab `[2678..2698.5]x[-8966.5..-8955.5]` + stone walls + 2 benches + 2 planters + flagpole.
- **Kirchhof plaza + community hall** (`build_kirchhof_plaza_and_hall`, `(2782,-8891)`): terrain-conforming `cobble_blue_de` slab `[2769..2789]x[-8904..-8879]` (grid + granite border + buried skirt), 4 low stone walls + north wall with gap, 3 south granite steps, community hall `11.2 x 6.6 m` (`BuildingHandle` gable clay roof, framed windows, entry door + canopy, gold cross, 2 steps), flagpole with finial, wayside monument cross, 2 benches, 2 planters.
- **Curbs & sidewalks** (`add_road_sidewalks_block`, `add_sidewalks_along_road`, `_build_curb_sidewalk_run`): scans live GM_ASPHALT edge outward from FSB road centerlines inside each block rect (up to 6 major roads/block); median+Gaussian smoothed edge & road elevation; 30 cm beveled `BordsteinGranitDE` (0.18 m curb width) + `concrete_block_de` 1.85 m sidewalk + buried skirt; curb top subdivided <= 0.62 m; `_check_curb_wavy_scene` exact audit Gate 6d replica (global 0.15 m weld components + 1.0 m PCA median-y bins) gates every run with rollback + recursive splitting (`run[mid+2:]`, depth <= 3). 77 runs total.
- **Parking + street furniture** (`add_block_furniture`): `add_auto_parking` focus + road-aligned scan with strict `block_rect` containment, asphalt-pad check 0.72 m, footprint/bbox check, `max_above_fsb_m <= 0.026` and road-hit rollback; parked cars only on validated bays + road-hit rollback; custom `add_stvo_sign_grounded()` (fixes mapkit clamp-lift bug); 5 bus shelters, 8 NVV pylons, 94 lamp stations, benches, bollards, post boxes, glass recycling banks (non-core), 10 zebra crosswalks (`RM_ZebraStripeDE`), hedges via segment-shift + road-hit rollback (`add_hedge_safe`).
- **Trees**: 424 native lod1 trees (`tree_linden/oak/birch/conifer_lod1.glb`, >= 6.8 m separation, 0 baked tris, 0 masks), including western hillside mixed belt (nw_west 104 + sw_west 96 = 200 trees in `x=1506..1870`).

### 6.3 Cycle 3 Update (Facade Enrichment, Core Parking, SW Lamps, 84 Curbs, Hero Plaza Detail)

| # | GLB ID | Size (MiB) | Tris | Curbs | Parking | Lamps | Trees |
|---|--------|-----------|------|-------|---------|-------|-------|
| 1 | `ks071_nw_west_hillside` | 2.113 | 25,203 | 6 | 2 (+2 cars) | 18 | 104 |
| 2 | `ks071_nw_ahnatal_karlshafen` | 2.004 | 23,754 | 5 | 2 (+2 cars) | 10 | 29 |
| 3 | `ks071_core_herz_mariae` | 2.153 | 23,644 | 6 | 2 (+3 cars) | 24 | 31 |
| 4 | `ks071_ne_campus_wolfhager` | 2.022 | 23,699 | 11 | 2 (+2 cars) | 13 | 36 |
| 5 | `ks071_sw_forest_hillside` | 1.784 | 13,356 | 15 | 2 (+2 cars) | 9 | 96 |
| 6 | `ks071_south_todenhausen_west` | 1.845 | 22,501 | 13 | 2 (+2 cars) | 23 | 26 |
| 7 | `ks071_south_gemeinschaftshaus` | 1.948 | 21,894 | 17 | 2 (+2 cars) | 12 | 32 |
| 8 | `ks071_se_kirchditmold` | 1.898 | 22,614 | 11 | 2 (+2 cars) | 7 | 32 |

- **Total**: 1,445/1,459 buildings (~99.0%) + 2 bespoke hero complexes; 84 validated curb+sidewalk runs (up from 77); 16 off-street parking bays with 17 flush-seated parked cars (`wheel_sink=0`, `road_hits=0`); 116 street lamps (up from 94); 424 native trees; 100% audit PASS.

#### Cycle 3 Key Additions
- **Facade/roof enrichment**: slanted 3D window sills (`emit_window`), residential entrance doors with canopy slab, brackets and concrete threshold steps (`add_entry_canopy_step` with `_entry_zone_clear` GM_ASPHALT guard), chimney stacks with cap slabs, pitched roof dormers with glazed windows, rear and small-tier windows. `BLOCK_RICHNESS` per block keeps core_herz=0.15, nw_ahn=0.68, south_gem=0.72, others=1.0 for <=2.20 MiB compliance.
- **Core parking**: explicit validated bays along Ahnatalstr. at `(2750.0,-8974.3)` and `(2909.7,-8981.1)` (yaw 4.1 deg, 3 stalls, `cobble_cool_de`), plumbed with 3 flush parked cars; parking block moved before furniture in `add_block_furniture`.
- **SW lamps**: 4 new lamp rows in south_todenhausen_west -> 23 lamps (from 0).
- **Curbs**: grade-aware road sorting (`add_road_sidewalks_block`, <=4.6% grade preferred, 8-10 roads/block) + `m_sub` 0.94 m curb-top subdivision -> 84 clean runs with `curb_wavy=0`.
- **Herz-Mariae & Kirchhof micro-detail**: 3 roofed parish notice boards, 3 bronze plaques (`KS071BronzeDE`), 2 wrought-iron pedestrian gates with stone piers & gold spear finials, extra seasonal shrub planters, lite 110-tri steel/timber benches (`add_bench_lite`); forecourt slab switched to existing `cobble_blue_de` + `concrete_block_de` to free texture budget.

### 6.4 Cycle 4 Watch List
- Recover richer facade detail in `core_herz` (currently 0.15 richness) via texture/material consolidation or procedural window-atlas-only trim.
- Add deterministic offset-curb sidewalk ribbons along Wolfhager Str. east where FSB GM_ASPHALT is missing.
- Extend gentle curb runs on remaining western hillside lanes; add dedicated close-up church forecourt camera QA.

### 6.5 Cycle 4 Update (10 Sub-Blocks, Rebuilt Herz-Mariae Church, Offset Curbs, 522 Trees, 84 Parked Cars)

#### Sub-block Partition (10 disjoint GLBs, all <= 2.081 MiB)
| # | GLB ID | Rect (x0..x1, z0..z1) | Size (MiB) | Tris | Blds | Curbs | Bays (+cars) | Trees |
|---|--------|------------------------|-----------|------|------|-------|--------------|-------|
| 1 | `ks071_nw_west_hillside` | 1500..1753, -9050..-8650 | 1.789 | 19,838 | 130/133 | 18 | 2 (+6) | 130 |
| 2 | `ks071_nw_west_lerchenfeld` | 1753..2000, -9050..-8650 | 1.954 | 16,585 | 115/115 | 13 | 3 (+9) | 26 |
| 3 | `ks071_nw_ahnatal_karlshafen` | 2000..2530, -9050..-8650 | 1.986 | 23,508 | 231/231 | 2 | 3 (+9) | 36 |
| 4 | `ks071_core_west_herz_mariae` | 2530..2738, -9050..-8650 | 1.955 | 19,046 | 83/83 | 6 | 3 (+9) | 12 |
| 5 | `ks071_core_east_kirchhof` | 2738..3050, -9050..-8650 | 2.053 | 21,863 | 113/113 | 0 | 3 (+9) | 25 |
| 6 | `ks071_ne_campus_wolfhager` | 3050..3600, -9050..-8650 | 2.081 | 24,579 | 187/187 | 18 | 3 (+6) | 50 |
| 7 | `ks071_sw_forest_hillside` | 1500..2000, -8650..-8250 | 1.849 | 14,386 | 50/50 | 15 | 3 (+9) | 114 |
| 8 | `ks071_south_todenhausen_west` | 2000..2530, -8650..-8250 | 1.847 | 22,613 | 166/166 | 13 | 3 (+9) | 38 |
| 9 | `ks071_south_gemeinschaftshaus` | 2530..3050, -8650..-8250 | 2.009 | 22,778 | 153/154 | 17 | 3 (+9) | 44 |
| 10 | `ks071_se_kirchditmold` | 3050..3600, -8650..-8250 | 1.901 | 22,726 | 217/217 | 11 | 3 (+9) | 47 |
- Retired: `ks071_core_herz_mariae.glb`, `ks071_east_campus_wolfhager.glb`, `ks071_erloeserkirche_core_center.glb`, `ks071_south_todenhausen_harleshausen_str.glb`, `ks071_west_hillside_harleshausen.glb` (unreferenced, deleted).
- **Totals**: 1,445/1,449 generic buildings + 2 bespoke heroes; 113 validated curb runs; 29 parking bays / 84 flush parked cars; 108 lamp stations; 522 native trees; 531 registered sector entries; 0 mask overlaps; 0 road_hits/levitation/wheel_sink/curb_wavy; audit 100% PASS with 0 errors/warnings.

#### Cycle 4 Key Additions
- **Herz-Mariae-Kirche rebuild** (`build_herz_mariae_kirche`): full curved-egg OSM footprint way/219642355 (11 knots along principal axis), `KS071ChurchConcrete` plinth/walls + protruding fins/pilasters + black reveal bands, `KS071CopperRoof` standing-seam roof with ridge caps + clerestory, 9 lancets per flank, west gable portal with rose window, `HERZ-MARIAE-KIRCHE` plaque, gold gable cross, metal entrance canopy with 2 steel posts, granite steps, north barrier-free timber portal with canopy + steps, bronze plaque, Laubengang arcade stub. Campanile in OSM way/222842980 (5.85 x 4.45 m, 27.5 m): concrete shaft, dark base/plinth band, slate belfry with louver openings, concrete corner piers, white band, clock discs, gold cross + sphere. Bespoke hero ~3,998 tris.
- **Forecourt / parvis**: cobble_blue_de slab + granite promenade, low stone boundary walls with gate gap, 2 roofed PFARRAMT/KIRCHHOF notice boards, 2 bronze plaques, 2 ornamental wrought-iron gates with stone piers + gold spear finials, 2 granite-edged flowerbeds with soil + organic foliage cards, 4 lite steel/timber benches, 4 hex concrete planters, flagpole, 4 bronze-topped bollards, 2 collision boxes.
- **Curbs**: `add_explicit_offset_curbs` (Wolfhager east edges 90790/90791/10834/90795/72193/72194/105085/103482/78326/78325) with resampled FSB centerline, live GM_ASPHALT edge scan, upper-quartile road deck elevation, median+Gaussian smoothing, road-hit rollback; `add_hillside_lanes_curbs` (steep western lanes 235/762/763/52848). `_add_ribbon_scan_run` returns emitted `edge_pts` so `curb_profiles` register actual vertices; all 10 blocks `ok=True road_hits=0`.
- **Residential life**: `add_lean_parked_car` (~260 tris) on validated bays (3 stalls/bay) -> 84 cars; `add_tree_checked` dedup + expanded species counts -> 522 native trees (0 GLB tris), wild shrub slope belts + Wolfhager pit bank screening.
- **Camera QA**: dedicated `diag_herz_mariae_hero`, `diag_herz_mariae_portal`, `diag_herz_mariae_campanile`, `diag_herz_kirchhof_plaza`, `diag_wolfhager_east_curb`, `diag_hillside_lerchenfeld`.

#### Cycle 5 Watch List
- Subdue neon colored lancet reveal frames on Herz-Mariae facade; brighten glazing to stained-glass / dark slate.
- Extend cobble/granite apron from forecourt up to north portal steps and campanile plinth (remove grass gap in portal close-up).
- Enrich windowless flank/gable walls of large corridor buildings (`corridor_02` beige wall, `corridor_01` slate box).
- Re-aim `diag_wolfhager_east_curb` to street-level sidewalk view (current camera looks up at engine-generated Wolfhager bridge fascia/railing from off-road slope) and `diag_hillside_lerchenfeld` to lane centerline (foreground brown wedge is valid steep sidewalk ribbon near eye height).
- Add rear/annex facade detail near Herz-Mariae east side.

### 6.6 Cycle 5 Update (True Wall Normals, Subdued Stained Glass, Forecourt Apron, Facade Enrichment, Outbuilding Heights)

| # | GLB ID | Size (MiB) | Tris | Curbs | Bays (+cars) | Trees | Lamps |
|---|--------|-----------|------|-------|--------------|-------|-------|
| 1 | `ks071_nw_west_hillside` | 1.817 | 21,228 | 18 | 2 (+6) | 130 | 10 |
| 2 | `ks071_nw_west_lerchenfeld` | 2.029 | 17,997 | 13 | 3 (+9) | 26 | 4 |
| 3 | `ks071_nw_ahnatal_karlshafen` | 2.057 | 25,264 | 5 | 3 (+9) | 36 | 10 |
| 4 | `ks071_core_west_herz_mariae` | 1.973 | 20,548 | 6 | 3 (+9) | 12 | 6 |
| 5 | `ks071_core_east_kirchhof` | 1.995 | 21,429 | 12 | 3 (+9) | 25 | 14 |
| 6 | `ks071_ne_campus_wolfhager` | 2.057 | 23,863 | 21 | 3 (+9) | 50 | 13 |
| 7 | `ks071_sw_forest_hillside` | 1.827 | 15,214 | 15 | 3 (+9) | 114 | 9 |
| 8 | `ks071_south_todenhausen_west` | 1.903 | 24,131 | 11 | 3 (+9) | 38 | 23 |
| 9 | `ks071_south_gemeinschaftshaus` | 2.033 | 23,852 | 17 | 3 (+9) | 44 | 12 |
| 10 | `ks071_se_kirchditmold` | 2.011 | 25,050 | 11 | 3 (+9) | 47 | 4 |
- **Totals**: 1,445/1,449 generic buildings + 2 bespoke heroes; 129 validated curb runs; 29 bays / 87 flush cars; 108 lamps; 522 native trees; 531 registered entries; 0 mask overlaps; 0 road_hits/levitation/wheel_sink/curb_wavy; audit 100% PASS (0 errors/warnings).

#### Cycle 5 Key Changes
- **Church geometry correctness**: `wnorm(side,u)` computes the true outward normal of each curved flank station (tangent-derived) for walls, reveal bands, fins, lancets and sills — fixes east-half faces being turned edge-on by the old radial approximation.
- **Glass & lancets**: `KS071GlassAmber/Blue/Ruby/Green` desaturated to antique tones; lancets rebuilt with `KS071SlateDark` recessed reveal frame + narrow muted glass border + `THA7WindowAtlasDE` glazing + dark mullion and transom bars (no neon outlines).
- **Forecourt apron**: 23×3 terrain-following `cobble_blue_de` grid swept from `z=-8953.7` to the curved north wall base (`_wall_z_at(x)-0.30`) + `granite_de` threshold band + 4×4 `concrete_block_de` campanile apron; `build_ground_slab` now enforces `nx,nz>=3` when `edge_w>0`.
- **Facade enrichment**: rank>=1/2 multi-bay windows on detailed/mid tiers and second-face windows on small houses; garage side doors added; `BLOCK_RICHNESS` rebalanced (core_w/nw_west/nw_east/south_toden_w/sw/se = 1.0; nw_ahn 0.60, south_gem 0.62, core_e 0.50, ne_campus 0.50).
- **Outbuilding heights**: OSM garages/sheds/huts/carports without levels clamped to 3.1 m / 2.9 m and `roof` to 4.2 m (previously 10.65 m fallback → giant blank boxes).
- **Cameras**: `diag_wolfhager_east_curb` street-level `(3505.0,-8802.2,281°,-1°)`; `diag_hillside_lerchenfeld` lane-centerline `(1738.0,-8813.4,271.5°,0°)`; `diag_herz_mariae_portal` `(2687.6,-8958.5,180°,8°)`. New south wild-shrub hedge on Wolfhager pit bank.

#### Cycle 6 Watch List
- Even bay distribution on long re-entrant faces of complex polygons (11+ vertex apartments).
- Plain annex/community-hall concrete wall at left edge of `diag_herz_kirchhof_plaza` — add windows/plinth rhythm or re-aim camera.
- Add low garden fences/hedges and trees along open meadow edges (corridor_03 left, Wolfhager bridge bank).
- Vary copper roof tone/patina and concrete board-marking contrast for close-ups.

### 6.7 Cycle 6 Update (Concave Normals, LoD2/OSM Footprint Repair, Board Concrete & Patina Copper, Plaza Paving, Fences)

| # | GLB ID | Size (MiB) | Tris | Blds | Trees | Lamps | Bays (+cars) |
|---|--------|-----------|------|------|-------|-------|--------------|
| 1 | `ks071_nw_west_hillside` | 1.798 | 20,829 | 123/127 | 134 | 10 | 2 (+6) |
| 2 | `ks071_nw_west_lerchenfeld` | 2.028 | 17,664 | 107/107 | 26 | 4 | 3 (+9) |
| 3 | `ks071_nw_ahnatal_karlshafen` | 2.065 | 25,370 | 231/231 | 36 | 10 | 3 (+9) |
| 4 | `ks071_core_west_herz_mariae` | 2.017 | 20,722 | 83/83 | 12 | 6 | 3 (+9) |
| 5 | `ks071_core_east_kirchhof` | 2.033 | 21,985 | 113/113 | 27 | 14 | 3 (+9) |
| 6 | `ks071_ne_campus_wolfhager` | 2.075 | 24,117 | 186/186 | 55 | 13 | 3 (+9) |
| 7 | `ks071_sw_forest_hillside` | 1.841 | 15,236 | 50/50 | 114 | 9 | 3 (+9) |
| 8 | `ks071_south_todenhausen_west` | 1.903 | 24,119 | 166/166 | 38 | 23 | 3 (+9) |
| 9 | `ks071_south_gemeinschaftshaus` | 2.044 | 23,994 | 154/154 | 44 | 12 | 3 (+9) |
| 10 | `ks071_se_kirchditmold` | 1.978 | 24,542 | 217/217 | 47 | 7 | 3 (+9) |
- **Totals**: 1,430/1,434 generic buildings + 2 bespoke heroes; 127 validated curb runs; 29 bays / 87 cars; 108 lamps; 532 registered native trees (162 linden, 144 oak, 124 conifer, 102 birch); 542 sector entries; 0 mask overlaps; 0 baunatal overlaps; sacred THA 6/6; 0 road_hits/levitation/wheel_sink/curb_wavy; audit 100% PASS (0 errors/warnings); max GLB 2.075 MiB.

#### Cycle 6 Key Changes
- **Winding-based outward normals**: `emit_building` now derives `nx,nz` from `poly_signed_area(pts)` instead of the centroid test; fixes 244 inverted/edge-on faces on 155 concave polygons.
- **Building list repair (`_prepare_buildings`)**: swaps 55 LoD2 records to their own convex hull, restores 21 orphaned OSM buildings, drops 35 nested duplicates -> 1,434 clean records (raw 1,462). Also propagates `entry["species"]` into `scene.tree_instances` before `register_sector_scenes`, making registered trees genuinely mixed species.
- **Surface & roof realism**: `KS071ChurchConcrete` uses tinted `concrete_wall_006` PBR maps; `KS071CopperRoof` + new `KS071CopperPatina` use tinted `corrugated_iron` maps with alternating patina strips/eave streaks; convex 5-12 vertex gable/hip buildings get a hipped pavilion roof fan (34 buildings).
- **Paving**: `build_ground_slab` now paves all cells (no skipped border ring) and lifts border bands 6 mm; Kirchhof plaza gets block-paver path from steps; new plaza camera `(2787.4,-8878.0,330.4 deg, 5.5 deg)`.
- **Planting**: split-rail garden fences (new `add_garden_fence_safe`) + hedges + 6 trees in nw_west meadow; 2 wild-shrub belts + 6 bank trees in ne_campus; 2 plaza-corner trees.
- **Outbuildings**: `min_area=2.5` with shrink factors down to 0.34 recovers tiny garages/sheds; garage footprint in south_gem shrinks cleanly clear of asphalt.

#### Cycle 7 Watch List
- Recover 2 lost curb runs (south_todenhausen_west, se_kirchditmold) by raising `sw_cap` ~600 tris or trimming optional enrichment.
- Place remaining 4 tiny nw_west footprints (<2.5 m2 or asphalt-tight) or document them.
- Enrich the last lightly fenestrated gable ends on corridor_02 adjacent blocks; consider a subtle campanile-pullback hero framing tweak.
- Optional micro-detail: gable plaque/cross lighting contrast, plaza notice-board glass text legibility.
