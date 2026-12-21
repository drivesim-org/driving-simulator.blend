# KS-066 — Mulang / Druseltal Nord (Bad Wilhelmshöhe) Architecture Notes

## Sector Identity & Topography
- **Sector**: KS-066 (`bbox_world: [400, 1900, -6400, -5650]`, `anchor_xz: [1150, -6025]`, Tier 3, 8 terrain tiles `[[400..403, 387..388]]`).
- **Terrain**: Strong hillside gradient from Druseltal valley floor (~236–280 m on the NE/E) up to the Bergpark / Mulang hillside in the SW (~310–437 m).
- **Matched Buildings**: 517 LoD2+OSM matched structures; 180 LoD2 footprints (median h 5.9 m, max 24.9–25.6 m for modern hillside/apartment blocks and CVJM-Hochschule at 23.9 m).
- **Key Named Landmarks in GT**:
  - `CVJM-Hochschule` (879, -5676, h=23.9 m, 1516 m²) — NW institutional complex.
  - `Freie evangelische Gemeinde Kassel-Wilhelmshöhe` (1592, -6083, h=12.9 m, 486 m²) — church in NE.
  - `Claar Zahnärzte` (1352, -5693, h=7.0 m, 567 m²) — commercial building on Druseltalstraße.
  - `Kleine Stromer` kindergarten (1831, -5651, h=10.7 m).
  - `Diana Aderhold` shop/apartments (1620, -5919, h=12.5 m).
- **Historic Mulang & Chinoiserie Heritage**:
  - **Mulang / Chinoiserie Village** (historic Chinoiserie village next to Bergpark Wilhelmshöhe): SW hillside around `Mulangstraße` / `Anthoniweg` / `Hugo-Preuß-Straße` (x≈850–1100, z≈-6150..-6400). Open hillside clearing around `(945, -6140)` (gy≈307 m) and `(1100, -6205)` (gy≈289 m) clear of asphalt & buildings.
  - **Stieleiche (ND 611.052)** natural monument oak near `(1026, -6143)` (see `commons_05.jpg`).
  - **Drusel stream & footbridge** near Waldorfschule / Brabanter Straße (`wx≈1120–1152, wz≈-6078`, see `commons_01/02.jpg`).
- **Transit Spine**:
  - Kassel tramway (2 electrified tracks, ~250 points in bbox) enters at `(970, -5650)` (Hugo-Preuß-Straße), sweeps SE along Brabanter Straße past **Waldorfschule** stop `(1048, -6065)`, through **Brabanter Straße** stop `(1443, -6327)`, exiting at `(1834, -6400)`.
  - Key stops: `Hugo-Preuß-Straße` (978.9, -5720.1), `Waldorfschule` (1048.9, -6065.4), `Brabanter Straße` (1443.2, -6326.9), `Dönche` (1725.7, -5687.1), `Freibad Wilhelmshöhe` (1703.2, -6063.3).
- **Street Character (from street refs)**:
  - `panoramax_c31bb199.jpg` / `panoramax_8f6ccf34.jpg`: Druseltalstraße/Brabanter Straße area near Dönche — 3–4 story plastered & modern residential/commercial blocks with balconies, mansard/gable roofs, street trees, parked curbs.
  - `commons_02/03.jpg`: Drusel stream bridge, Waldorfschule tram stop platforms & shelters along tree-lined hillside street.

## Sub-Block Partition (4 disjoint GLBs, <= 2.20 MiB each)
Split at `x = 1250.0`, `z = -6080.0`:
1. `ks066_sw_mulang_chinoiserie` — `[400, 1250] x [-6400, -6080]` (107 buildings): Mulang / Chinoiserie Village hillside, bespoke Chinoiserie Teehaus/Pagoda Pavilion & village cluster, Mulangstraße historic gabled houses, Stieleiche oak monument, Waldorfschule hillside residential villas, Drusel footbridge, gardens & hedges.
2. `ks066_se_druseltal_south` — `[1250, 1900] x [-6400, -6080]` (85 buildings): Druseltal Süd apartments, Brabanter Straße tram stop shelters/pylons/catenary, Max-Planck-Straße & Freibad Wilhelmshöhe edge, hillside trees & hedges.
3. `ks066_nw_druseltal_nord` — `[400, 1250] x [-6080, -5650]` (95 buildings): Druseltal Nord NW villas, CVJM-Hochschule complex, Hugo-Preuß-Straße tram corridor & stop, hillside slopes, dense trees & hedges.
4. `ks066_ne_wilhelmshoehe_kur` — `[1250, 1900] x [-6080, -5650]` (230 buildings): Bad Wilhelmshöhe South Edge core — Kurhausstraße & Druseltalstraße urban blocks, Freie evangelische Gemeinde church enhancement, Claar Zahnärzte, Kleine Stromer, Dönche & Freibad stops, commercial shopfronts, dense street trees & street furniture.

## Cycle 1 Construction Plan
- Use `kbk.add_lod2_building` on every matched building with realistic Hessian villa / Druseltal material palette.
- Add bespoke Chinoiserie Village / Teehaus Pagoda hero in SW clearing (vermilion columns, dark glazed eave roof, stone plinth, garden lanterns, ornamental balustrade).
- Add tram platform aprons, KVG glass shelters, NVV pylons, catenary masts/wires along the real tram alignment (strictly `not is_asphalt`).
- Add native `tree_*_lod1.glb` trees (linden, oak, birch), hedges, planters, benches, bollards, lamps, crosswalks, post boxes, glass recycling banks.
- Register all 4 scenes + native trees atomically via `kbk.register_sector_scenes("KS-066", ..., supersedes=[])`.

## Cycle 1 Results (2026-12-17) — Audit PASS, Score 5.6/10
### Final GLB Metrics (Tier-3 limit 2.20 MiB)
| Sub-block GLB | Size (MiB) | Verts | Mats | Imgs | Buildings | Native trees | road/lev/ws/curb |
|---|---|---|---|---|---|---|---|
| `ks066_sw_mulang_chinoiserie.glb` | 2.100 | 37,546 | 33 | 35 | 14 / 46 prioritized | 20 | 0 / 0 / 0 / 0 |
| `ks066_se_druseltal_south.glb` | 2.155 | 50,793 | 43 | 46 | 18 / 42 prioritized | 18 | 0 / 0 / 0 / 0 |
| `ks066_nw_druseltal_nord.glb` | 1.907 | 45,490 | 35 | 39 | 16 / 42 prioritized | 20 | 0 / 0 / 0 / 0 |
| `ks066_ne_wilhelmshoehe_kur.glb` | 2.007 | 47,722 | 41 | 41 | 16 / 46 prioritized | 19 | 0 / 0 / 0 / 0 |

- Registration: 81 entries (`4` sub-block GLBs + `77` native `tree_*_lod1.glb` entries, linden/oak/birch), 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, 0 baked tree nodes, 0 bad emissive, 0 SOF2 JPEG, 0 WebP, 0 Draco, 0 Cyrillic.
- Total matched buildings built: 64 of 420 candidates (budget-limited fast 3D-window builder).
- Bespoke structures: 2-tier Chinoiserie Pagoda (945,-6140), 2 Chinoiserie gates (1100,-6205 & 958,-6116), Drusel timber footbridge (1110,-6090), CVJM-Hospitality portal canopy (879,-5676), Evangelical church sandstone portal + slate belfry cupola + gold cross (attached to built church at 1592,-6083 in SE block).
- Transit & furniture: 7 tram stop platforms/shelters/pylons (Brabanter Str., Waldorfschule, Hugo-Preuß-Str., Dönche, Freibad), catenary corridors with masts/arms/wires, crosswalks as clipped `RM_WhiteStripeDE` decals, benches, planters, bollards, post boxes, glass recycling banks, hedges, lamps.

### Key Technical Fixes Discovered in Cycle 1
- Only `RM_*` materials are exempt from the `road_hits`/`wheel_sink` audit; `scene.add_crosswalk(style="zebra")` emits `WhiteStripeDE` which triggers road hits → replaced with custom clipped `RM_WhiteStripeDE` quads sampled at `sc.road_y + 0.018`.
- Any freestanding furniture/bench/planter/pylon must be cleared against `GM_ASPHALT` across its full rotated footprint (not just center) and grounded with `base_y = footprint_min_ground_y(...)` on sloped hillside terrain.
- Tram stop platform yaw conventions differ between builder `_add_box_local_rot`, `verify.py` collision sampling, and collision-box geometry; `_rect_clear` must test both rotation sign conventions.
- Catenary mast arms must overlap the mast cylinder (`arm_len = side_offset + 0.6`, centered at midpoint) so audit component support links them and they sit ≥ 6.2 m above the road.
- The Evangelical church footprint spans the SE sub-block (`cz=-6082.8 < -6080`), so its belfry/portal enhancement had to be attached to the built church handle in the SE block, not placed standalone in NE.

### Cycle 1 Critique / Cycle 2 Priorities
See `qa/critique_log.md`: thin building coverage (~15% of GT), sparse facades/balconies, Mulang pagoda & Drusel bridge not framed in QA shots, tram platforms nudged 2–11 m from rails, missing Drusel stream/quay, reduced furniture density, no hillside retaining walls.

---

## Cycle 2 Results (2026-12-17) — Audit PASS, Score 7.6/10

### Sub-Block Partition Upgraded to 7 Disjoint GLBs (all <= 2.18 MiB)
| Sub-block GLB | Rect `[x0,x1] x [z0,z1]` | Size (MiB) | Verts | Mats | Imgs | Buildings | Native trees |
|---|---|---|---|---|---|---|---|
| `ks066_sw_mulang_chinoiserie.glb` | `[400,1040] x [-6400,-6080]` | 2.048 | 33,530 | 43 | 31 | 43 / 43 | 36 |
| `ks066_nw_cvjm_hillside.glb` | `[400,1040] x [-6080,-5650]` | 2.174 | 36,681 | 56 | 42 | 22 / 22 | 38 |
| `ks066_sc_drusel_quay.glb` | `[1040,1320] x [-6400,-6030]` | 1.821 | 41,898 | 50 | 37 | 60 / 60 | 32 |
| `ks066_nc_druseltal.glb` | `[1040,1320] x [-6030,-5650]` | 2.155 | 41,268 | 41 | 30 | 71 / 71 | 34 |
| `ks066_se_brabanter.glb` | `[1320,1900] x [-6400,-6080]` | 1.914 | 43,119 | 59 | 46 | 71 / 71 | 34 |
| `ks066_ne_kurhaus_west.glb` | `[1320,1610] x [-6080,-5650]` | 2.152 | 41,084 | 41 | 31 | 95 / 95 | 32 |
| `ks066_ne_kurhaus_ost.glb` | `[1610,1900] x [-6080,-5650]` | 1.865 | 42,335 | 51 | 43 | 98 / 98 | 34 |

- **Totals**: 460 matched buildings built (up from 64 in Cycle 1, +619% — 99.1% of all 464 candidates >= 18 m2), 240 native trees (up from 77), 247 registered entries (7 GLBs + 240 trees), 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, 0 road_hits / levitation / wheel_sink / curb_wavy across all 7 GLBs.
- **Custom builder upgrades**: Replaced heavy `scene.add_building` shell with compact direct-emitter `_build_compact_building()` supporting 3D framed THA7 windows, projecting sills, doors, balconies (slab + parapet + coping), shopfronts with PIL sign fascias + awnings, gable/hip/flat roofs, chimneys, dormers, penthouses/HVAC/skylights, and dynamic LOD (`normal`/`compact`/`low`) based on remaining vertex budget. Footprint simplification keeps true polygon for CVJM and uses oriented rect when area inflation <= 1.58x, with strict asphalt clearance margin.
- **Mulang Chinoiserie hero**:
  - Two-tier octagonal pagoda at `(945,-6140)` rebuilt on a level octagonal stone terrace podium sampled across the 16x16 m footprint (gmin..gmax ~3 m slope, deck at gmax+0.14), 16-step downhill stone staircase on local +X side, stair cheek walls, 4 corner stone lanterns, 8-column vermilion colonnade, glazed octagonal bays/French doors, twin upturned green imperial-tile roofs with corner ribs, and a grounded golden finial spire extending from inside the upper core (verified in `renders/cycle_02/hero_mulang_pagoda.jpg` & `hero_mulang_pagoda_side.jpg`).
  - 3 triple-bay Chinoiserie gates: `(958,-6116)` yaw 42°, `(980,-6188)` yaw -18°, `(1100,-6205)` yaw 68°, with vermilion columns, golden plaques, multi-tier roofs and hanging lantern glows.
- **Drusel stream & footbridge** (`ks066_sc_drusel_quay`):
  - 12-point winding stream centerline from `(1115,-6076)` to `(1159.6,-6031)` with `DruselWaterDE` water ribbon + embedded side skirts (0 levitation), stone quay walls (`stone_wall_de`) with `SandstoneTrimDE` coping on both banks, low stone weir, bank steps, and a timber footbridge at `(1123.5,-6069.5)` spanning 8.6 m with stone abutments, approach aprons, posts, double handrails and cross braces (verified in `hero_drusel_quay.jpg`, `hero_drusel_stream_up.jpg`, `hero_drusel_footbridge.jpg`).
- **Tram infrastructure**:
  - Embedded `RM_TramRailSteel` strips at exact asphalt elevation `+0.018 m` (or max_ground `+0.014 m` off asphalt) along all FSB tram rails inside NW/SC/SE blocks.
  - Track-aligned raised platforms with block paving, concrete walking surface, sandstone coping, yellow tactile strips, dark steel safety railings, KVG 2-bay glass shelters, NVV stop pylons: Hugo-Preuß-Straße `(978.9,-5719.2)` offset 4.6 m, Waldorfschule `(1049.1,-6065.5)` offset 5.2 m, Brabanter Straße `(1443.2,-6326.9)` offset 2.2 m, Freibad Wilhelmshöhe `(1703.2,-6063.3)`, Dönche `(1725.7,-5687.1)`. Green catenary masts with arms, hangers and contact wires along the rail corridors.
- **Other hero enhancements**: Evangelical church sandstone portal, 3 steps, rose window, slate belfry cupola, grounded gold cross; CVJM-Hochschule glazed entrance portal, cantilever canopy, sign fascia, stair tower, rooftop penthouse; Kleine Stromer color accent panels + sign.
- **Hillside retaining walls & furniture**: `_add_retaining_wall()` terrain-hugging segmented walls with sandstone coping placed across all 7 blocks; restored benches, hex planters, bollards, post boxes, glass recycling banks, lamps, hedges (privet + wild shrub slope), and clipped `RM_WhiteStripeDE` zebra crossings.
- **Hero QA cameras**: 13 curated cameras saved in `qa/hero_cameras_cycle_02.json` and rendered via `render_engine_qa.py --view-radius 1500 --quality high` to `renders/cycle_02/hero_*.jpg`.

### Technical Lessons in Cycle 2
- `sc.mesh.verts` grows quickly with furniture/hedges/lamps (hedges ~700+ verts each, recycling banks ~1800, lamps ~250 each), so track and budget them BEFORE emitting them; raising per-block `V_CAP` to 45000 allowed all 460 buildings to fit while keeping every GLB <= 2.18 MiB (textures compress to ~0.5–0.9 MiB).
- Orientation of `add_bus_shelter` and `furniture_de` / `_add_box_local_rot` differ in yaw sign conventions; platform geometry was checked under both rotation conventions (`_rect_clear` tests conv 0 & 1).
- Collision boxes near curved roads can graze live `GM_ASPHALT` at one corner even when the footprint clears it; shrink collision box iteratively (0.94..0.54) until 3x3 interior samples clear asphalt.
- Roof/retaining wall overhang vertices must also clear asphalt (`_add_retaining_wall` checks center + both ends + oriented rect).
- `hero_cameras_cycle_02.json` lives in `qa/` and is rendered separately after `sector_pipeline.py` since `sector_pipeline.py` only builds standard `ksh.build_sector_cameras` shots.

---

## Cycle 3 Results (2026-12-18) — Audit PASS, Score 8.5/10

### Sub-Block Partition Upgraded to 16 Disjoint GLBs (all <= 2.18 MiB, max 48 blds/block)
| Sub-block GLB | Rect `[x0,x1] x [z0,z1]` | Size (MiB) | Verts | Imgs | Mats | Buildings | Native trees |
|---|---|---|---|---|---|---|---|
| `ks066_sw_mulang_chinoiserie.glb` | `[800,1040] x [-6260,-6080]` | 2.173 | 36,033 | 30 | 40 | 17 / 17 | 24 |
| `ks066_sw_anthoni_hillside.glb` | `[400,1040] x [-6400,-6260]` | 1.501 | 18,845 | 32 | 36 | 26 / 26 | 38 |
| `ks066_nw_cvjm_hillside.glb` | `[400,1040] x [-6080,-5650]` | 2.113 | 34,128 | 44 | 59 | 22 / 22 | 34 |
| `ks066_sc_linden_south.glb` | `[1040,1320] x [-6400,-6215]` | 1.623 | 23,124 | 31 | 39 | 31 / 31 | 24 |
| `ks066_sc_drusel_quay.glb` | `[1040,1320] x [-6215,-6030]` | 1.871 | 41,274 | 41 | 65 | 29 / 29 | 18 |
| `ks066_nc_druseltal_s.glb` | `[1040,1320] x [-6030,-5840]` | 1.569 | 21,570 | 27 | 30 | 32 / 32 | 24 |
| `ks066_nc_druseltal_n.glb` | `[1040,1320] x [-5840,-5650]` | 1.755 | 26,515 | 29 | 35 | 39 / 39 | 28 |
| `ks066_se_brabanter_n.glb` | `[1320,1610] x [-6400,-6240]` | 1.779 | 21,740 | 39 | 53 | 17 / 17 | 14 |
| `ks066_se_brabanter_s.glb` | `[1320,1610] x [-6240,-6080]` | 1.615 | 21,489 | 33 | 48 | 26 / 26 | 18 |
| `ks066_se_kurhaus_sued.glb` | `[1610,1900] x [-6400,-6080]` | 1.801 | 26,777 | 30 | 43 | 28 / 28 | 22 |
| `ks066_ne_kurhaus_west.glb` | `[1320,1610] x [-6080,-5930]` | 1.652 | 23,363 | 33 | 38 | 47 / 47 | 22 |
| `ks066_ne_kw_mid.glb` | `[1320,1610] x [-5930,-5780]` | 1.678 | 22,283 | 36 | 50 | 29 / 29 | 18 |
| `ks066_ne_kw_nord.glb` | `[1320,1610] x [-5780,-5650]` | 1.570 | 19,348 | 34 | 47 | 19 / 19 | 14 |
| `ks066_ne_kurhaus_ost_s.glb` | `[1610,1900] x [-6080,-5930]` | 2.177 | 36,964 | 45 | 56 | 48 / 48 | 22 |
| `ks066_ne_kurhaus_ost_m.glb` | `[1610,1900] x [-5930,-5780]` | 2.022 | 31,957 | 38 | 55 | 36 / 36 | 16 |
| `ks066_ne_kurhaus_ost_n.glb` | `[1610,1900] x [-5780,-5650]` | 1.304 | 12,799 | 31 | 44 | 14 / 14 | 12 |

- **Totals**: 460/460 matched buildings built (100%), 348 native trees (up from 240), 364 registered entries (16 GLBs + 348 trees), 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, 0 road_hits / levitation / wheel_sink / curb_wavy across all 16 GLBs.
- **Partition rule**: 15x15 m grid split at x=800/1040/1320/1610/1900 and z=-6400/-6260/-6240/-6215/-6080/-6030/-5930/-5840/-5780/-5650 (all rectangles tile the sector bbox with zero gaps; assignment `x0 <= cx < x1 and z0 < cz <= z1`).

### Cycle 3 Construction Details
- **Street-priority facade builder**: `_build_compact_building` computes `face_asp` (nearest live asphalt distance per facade), `street_edge`, and per-edge `bay_layout`. Normal tier: street facade gets 3–4 bays with rich window detail (outer frame + THA7 glass + mullion + casement transom + projecting sill + sill lip + head trim) on alternate bays/lower floors, medium on rest; main/secondary get medium frames; rear gets single plain bay only on area >= 120 m². Compact tier holds 2–3 street bays. Shutters, balcony stacks aligned to bay layout, stringcourses, corner quoins, and in-roof gable dormers added.
- **Mulang Chinoiserie**: pagoda podium `_add_chinoiserie_pagoda` updated with 5 dressed sandstone course bands, octagonal stone balustrade (corner+mid posts, top/lower rails, 3 balusters per side, front side open), terrain-following long stairs (up to 48 steps) with 3-segment cheek walls and carved lantern newels. Added `_add_mulang_chinoiserie_village`: two `_add_tea_pavilion` kiosks at (962,-6168) & (951,-6123), three `_add_chinoiserie_fence` runs, six `_add_stone_garden_lantern`.
- **Drusel**: `_add_stream_boulder` (15 wet-slate/mossy boulders), `_add_stream_reeds` (15 reed clumps using `BotanicalLeafMaskDE`/`BotanicalLeafDarkDE` cards + reed stalks), 2 `FoamWaterDE` riffle streaks. FSB confirmed zero water/COVER_WATER materials, so opaque dark `DruselWaterDE` ribbon is required.
- **New furniture**: `_add_stvo_sign_local` (direct local-coordinate StVO sign avoiding mapkit clamp bug), `_add_traffic_signal`/`_safe_signals`, `_add_waste_bin`/`_safe_bins`, `_add_bike_rack`/`_safe_bike_racks`, `_add_street_hillside_walls`, `_add_garden_fences`, `_safe_fsb_signs` (mapping real FSB sign codes 205/274-30/283/350/286/101/215 into atlas).
- **Hero QA cameras**: 20 curated cameras in `qa/hero_cameras_cycle_03.json` rendered via `render_engine_qa.py --split 4` to `renders/cycle_03/hero_*.jpg`.
- **Known mapkit bug worked around**: `mapkit.props.add_stvo_sign` mixes `anchor_y` (world) with local z in `_add_oriented_box_world` for its mounting clamps; on high-hillside blocks this drops 2 floating GalvSteel clamps ~10 m above the terrain. Our local builder stores everything in `(lx, ly, lz)` local space so no floating components occur.

### Technical Lessons in Cycle 3
- `sc.mesh.verts` after buildings was ~12k–26k per block; keeping `V_CAP = 43500`, `v_bld_cap = v_cap - 4200` allowed all 16 blocks to export <= 2.18 MiB while retaining rich facade tiers.
- Avoiding `scene.add_stvo_sign` also eliminated the only source of levitation components (all 48 levitations across 11 blocks were from those two floating clamps per sign).
- Dormers must be offset **inward** (`-fr["nx"] * x_in`) with `x_in < half_span_d` so they sit inside the sloped roof prism; previously they were placed outward along +normal and yaw-mirrored.
- Opaque geometry must be checked against live asphalt with `_face_out_clear` / `_rect_clear` (blade signs and narrow garden fence bays near curved hillside roads can graze `GM_ASPHALT` corners).

---

## Cycle 4 Results (2026-12-18) — Audit PASS, Score 8.9/10

### Sub-Block Partition (16 Disjoint GLBs, all <= 2.20 MiB)
| Sub-block GLB | Size (MiB) | Verts | Tris | Imgs | Mats | Buildings | Trees | Cars |
|---|---|---|---|---|---|---|---|---|
| `ks066_sw_mulang_chinoiserie.glb` | 1.882 | 42,169 | 21,668 | 30 | 45 | 17/17 | 24 | 2 |
| `ks066_sw_anthoni_hillside.glb` | 1.488 | 17,989 | 9,310 | 32 | 41 | 26/26 | 38 | 1 |
| `ks066_nw_cvjm_hillside.glb` | 2.105 | 32,402 | 16,752 | 44 | 63 | 22/22 | 34 | 0 |
| `ks066_sc_linden_south.glb` | 1.559 | 21,052 | 10,814 | 30 | 41 | 31/31 | 24 | 0 |
| `ks066_sc_drusel_quay.glb` | 2.185 | 38,498 | 19,586 | 40 | 69 | 29/29 | 18 | 0 |
| `ks066_nc_druseltal_s.glb` | 1.498 | 19,382 | 9,896 | 26 | 32 | 32/32 | 24 | 0 |
| `ks066_nc_druseltal_n.glb` | 1.801 | 26,853 | 13,946 | 29 | 43 | 39/39 | 28 | 3 |
| `ks066_se_brabanter_n.glb` | 1.751 | 20,124 | 10,724 | 38 | 58 | 17/17 | 14 | 1 |
| `ks066_se_brabanter_s.glb` | 1.626 | 21,189 | 11,001 | 33 | 55 | 26/26 | 18 | 1 |
| `ks066_se_kurhaus_sued.glb` | 1.841 | 27,255 | 14,136 | 30 | 49 | 28/28 | 22 | 1 |
| `ks066_ne_kurhaus_west.glb` | 1.642 | 22,797 | 11,494 | 33 | 41 | 47/47 | 22 | 0 |
| `ks066_ne_kw_mid.glb` | 1.654 | 21,043 | 10,963 | 36 | 53 | 29/29 | 18 | 1 |
| `ks066_ne_kw_nord.glb` | 1.492 | 16,800 | 8,704 | 33 | 51 | 19/19 | 14 | 0 |
| `ks066_ne_kurhaus_ost_s.glb` | 2.198 | 33,240 | 16,980 | 43 | 59 | 48/48 | 22 | 1 |
| `ks066_ne_kurhaus_ost_m.glb` | 2.115 | 34,015 | 17,434 | 37 | 61 | 36/36 | 16 | 2 |
| `ks066_ne_kurhaus_ost_n.glb` | 1.428 | 14,699 | 7,742 | 32 | 53 | 14/14 | 12 | 1 |

- **Totals**: 460/460 matched buildings (100%), 348 native trees, 364 registered entries (16 GLBs + 348 native trees), 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, 0 road_hits/levitation/wheel_sink/curb_wavy across all 16 GLBs, 409,507 verts, 211,150 tris, 28.26 MiB.
- **Cycle 4 upgrades**:
  - **Mulang Chinoiserie polish**: `_safe_bollard` gated via `_find_curb_site` (`0.30..r+1.95 m` from live asphalt) removing the modern drop-post from the historic lawn; sightline-corridor tree exclusions cleared the center-blocking Linde along `(972,-6118)->(945,-6140)`; `_add_tea_pavilion` windows now use warm `ChinoiserieGlazeWarmDE` glazing + crisp vermilion/wood fretwork + gilded fret bosses; octagonal podium decorated with recessed blind arches (3-seg elliptical arch ring, spandrels, keystone, cross-lattice) and vermilion lattice panels; extended to 6 ornamental fence runs & 8 stone lanterns with lighter 2-face pickets.
  - **Parked cars**: lean 8-seg wheel patch `_add_wheel_lean` (1112 -> 900 verts/car) + 14 pre-validated flat curbside car sites placed via `_add_safe_parked_cars` (min wheel/body ground + 0.002 -> 0 levitation/sink/hits).
  - **Drusel creek**: 33 wet-slate / wet-basalt / mossy half-submerged boulders, 31 crossed-card reed/sedge clumps, 7 riffle foam lines with wake collars (`RiffleFoamLightDE`).
  - **Palette/roofs**: rich ochre/rose/muted-sage/historic brick solids + selective `brick_red_de`; real 2-slope `mansard` roof construction (steep lower slope + sandstone cornice break + shallow upper hip).
  - **Catenary**: dual contact + messenger wires, droppers, cross-corridor span wires, ceramic `InsulatorCeramicDE` stacks & span insulators.
  - **Furniture**: compact `_add_park_bench_lean` (~160 verts), extra hillside understory hedges, extra planters/benches in headroom blocks.
  - **QA**: 25 hero cameras in `qa/hero_cameras_cycle_04.json` rendered to `renders/cycle_04/hero_*.jpg` (+ 5 diag shots & 10 comparison sheets).


---

## Cycle 5 Results (2026-12-18) — Audit PASS, Score 9.2/10

### Sub-Block Partition (16 Disjoint GLBs, ALL <= 2.121 MiB)
| Sub-block GLB | Size (MiB) | Verts | Tris | Imgs | Mats | Buildings | Trees | Cars |
|---|---|---|---|---|---|---|---|---|
| `ks066_sw_mulang_chinoiserie.glb` | 1.953 | 46,368 | 23,832 | 29 | 58 | 17/17 | 24 | 5 |
| `ks066_sw_anthoni_hillside.glb` | 1.414 | 19,012 | 9,876 | 31 | 46 | 26/26 | 38 | 2 |
| `ks066_nw_cvjm_hillside.glb` | 1.840 | 33,516 | 17,432 | 35 | 67 | 22/22 | 34 | 1 |
| `ks066_sc_linden_south.glb` | 1.560 | 23,296 | 12,016 | 32 | 49 | 31/31 | 24 | 1 |
| `ks066_sc_drusel_quay.glb` | 2.121 | 41,527 | 21,366 | 37 | 80 | 29/29 | 18 | 1 |
| `ks066_nc_druseltal_s.glb` | 1.709 | 26,704 | 13,988 | 34 | 54 | 32/32 | 24 | 4 |
| `ks066_nc_druseltal_n.glb` | 1.837 | 33,910 | 17,960 | 32 | 59 | 39/39 | 28 | 8 |
| `ks066_se_brabanter_n.glb` | 1.489 | 19,880 | 10,606 | 33 | 63 | 17/17 | 14 | 1 |
| `ks066_se_brabanter_s.glb` | 1.570 | 22,161 | 11,585 | 36 | 63 | 26/26 | 18 | 2 |
| `ks066_se_kurhaus_sued.glb` | 1.814 | 29,828 | 15,540 | 27 | 52 | 28/28 | 22 | 2 |
| `ks066_ne_kurhaus_west.glb` | 1.922 | 32,135 | 16,610 | 38 | 54 | 47/47 | 22 | 4 |
| `ks066_ne_kw_mid.glb` | 1.688 | 24,979 | 13,153 | 35 | 55 | 29/29 | 18 | 3 |
| `ks066_ne_kw_nord.glb` | 1.526 | 20,741 | 10,884 | 32 | 58 | 19/19 | 14 | 2 |
| `ks066_ne_kurhaus_ost_s.glb` | 1.970 | 38,175 | 19,540 | 39 | 66 | 48/48 | 22 | 2 |
| `ks066_ne_kurhaus_ost_m.glb` | 2.001 | 37,357 | 19,350 | 40 | 68 | 36/36 | 16 | 5 |
| `ks066_ne_kurhaus_ost_n.glb` | 1.557 | 20,919 | 10,994 | 33 | 63 | 14/14 | 12 | 2 |

- **Totals**: 460/460 matched buildings (100%), 348 native trees, 364 registered entries (16 GLBs + 348 native trees), **45 parked cars**, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, 0 road_hits/levitation/wheel_sink/curb_wavy across all 16 GLBs, 470,508 verts, 244,732 tris, 27.97 MiB.
- **Cycle 5 upgrades**:
  - **Mulang Chinoiserie**: `_add_mulang_garden_path` formal terraced gravel/stone walkway (1.76 m wide, sandstone kerbs, sandstone cross-steps every ~4.5 m, 6 flanking carved stone lanterns) from Gate 2 `(980,-6188)` to pagoda stair foot `(973.36,-6149.21)`; intermediate lanterns on stair cheek walls; 4 carved stone newel lanterns on Drusel footbridge corners; upper pagoda drum got warm glazed `ChinoiserieGlazeWarmDE` + vermilion/wood fretwork + gold fillet panels on all 8 faces, lower side faces got warm glaze + THA7 inset with vermilion mullions/transom/gold boss.
  - **Parked cars & retail/furniture**: `PARKED_CAR_SITES` expanded 14 -> 45 validated curbside cars across all 16 blocks (all audits 0 hits/sink/levitation); expanded corridor/secondary shopfront triggers + corner second shopfronts/awnings; dense curbside hex planters, benches, lamps, bins in Freibad/Dönche and core blocks; `_in_block` guards on all furniture/flag helpers fixed out-of-block drops in `ne_kurhaus_west`/`sc_linden_south`.
  - **Drusel creek**: `DruselWaterShallowDE` inner-bend shallow strips (248 verts), weir crest coping + 3 stepped stone sills + 2-row vertical cascade foam sheets + 3 downstream foam-pool rings, footbridge corner newel lanterns.
  - **Budget & roofs**: solid PBR equivalents for low-vertex heavy Poly Haven sets (`concrete_conc`, `granite_de`, `plaster_grey_de`, `block_warm_de`) + `RoofClaySolidDE` in tight blocks (`sc_drusel_quay`, `ne_kurhaus_ost_m/s`, `nc_druseltal_n`, `nw_cvjm_hillside`) freed ~120–260 KiB/GLB; all 16 GLBs now `<= 2.121 MiB`; higher mansard/hip share & warm ochre/rose/sage/brick palette across residential blocks.
  - **Tram**: `_add_tram_platform` extended offset & `lx_shifts` search so **Waldorfschule** and **Dönche** platforms + KVG glass shelters now place (5/5 stops); added KVG green/white stop flags (`KVGFlagGreenDE`) and F0/F1 trackside tram signals at platform ends plus extra NVV pylons/flags.
  - **QA**: 31 hero cameras in `qa/hero_cameras_cycle_05.json` rendered to `renders/cycle_05/hero_*.jpg` (31/31 ok) + 5 diag shots & 10 comparison sheets.

---

## Cycle 6 Results (2026-12-20) — Audit PASS, Score 9.4/10

### Sub-Block Partition (16 Disjoint GLBs, ALL <= 2.118 MiB)
| Sub-block GLB | Size (MiB) | Verts | Tris | Buildings | Trees | Cars |
|---|---|---|---|---|---|---|
| `ks066_sw_mulang_chinoiserie.glb` | 1.889 | 47,795 | 23,782 | 17/17 | 24 | 5 |
| `ks066_sw_anthoni_hillside.glb` | 1.354 | 19,758 | 9,884 | 26/26 | 38 | 2 |
| `ks066_nw_cvjm_hillside.glb` | 2.115 | 42,672 | 21,290 | 22/22 | 34 | 7 |
| `ks066_sc_linden_south.glb` | 1.747 | 31,375 | 15,617 | 31/31 | 24 | 5 |
| `ks066_sc_drusel_quay.glb` | 2.118 | 46,542 | 23,323 | 29/29 | 18 | 4 |
| `ks066_nc_druseltal_s.glb` | 2.115 | 42,365 | 20,824 | 32/32 | 24 | 12 |
| `ks066_nc_druseltal_n.glb` | 2.062 | 42,231 | 20,808 | 39/39 | 28 | 12 |
| `ks066_se_brabanter_n.glb` | 1.583 | 25,134 | 12,716 | 17/17 | 14 | 4 |
| `ks066_se_brabanter_s.glb` | 1.875 | 34,361 | 16,959 | 26/26 | 18 | 10 |
| `ks066_se_kurhaus_sued.glb` | 1.986 | 37,610 | 18,742 | 28/28 | 22 | 7 |
| `ks066_ne_kurhaus_west.glb` | 2.046 | 39,454 | 19,466 | 47/47 | 22 | 8 |
| `ks066_ne_kw_mid.glb` | 1.635 | 27,267 | 13,721 | 29/29 | 18 | 3 |
| `ks066_ne_kw_nord.glb` | 1.847 | 33,532 | 16,568 | 19/19 | 14 | 10 |
| `ks066_ne_kurhaus_ost_s.glb` | 2.065 | 39,665 | 19,826 | 48/48 | 22 | 2 |
| `ks066_ne_kurhaus_ost_m.glb` | 2.048 | 38,942 | 19,368 | 36/36 | 16 | 5 |
| `ks066_ne_kurhaus_ost_n.glb` | 1.530 | 23,039 | 11,582 | 14/14 | 12 | 2 |

- **Totals**: 460/460 matched buildings (100%), 348 native trees, 364 registered entries (16 GLBs + 348 native trees), **98 parked cars** (up from 45), 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, 0 road_hits/levitation/wheel_sink/curb_wavy across all 16 GLBs, 571,742 verts, 284,476 tris, 30.02 MiB.
- **Cycle 6 upgrades**:
  - **Drusel live-water alignment**: removed all fake off-channel water/shallow/foam quads; added live `.fsb` `cov` (`COVER_WATER == 17`) lookup `_load_live_water` / `_is_live_water`; rebuilt weir as a curved bar of ~7 irregular embedded wet-slate/basalt boulders at `(1153.0,-6084.6)` with narrow white-water lip/ripple wisps strictly inside live water (0 outside-water verts on all foam mats; 0 near-white pixels in `hero_drusel_weir.jpg`); welded continuous sandstone/stone quay walls + coping strictly outside live water on SC segments z in [-6089,-6069] and [-6063,-6039]; timber footbridge moved to `(1130.5,-6073.2)` across the real stream; cleared native trees along live stream; true concave footprints for stream-adjacent buildings.
  - **Mulang Chinoiserie**: 3-tone alternating flagstone slabs in 2 lanes with gravel joints + sandstone thresholds on `_add_mulang_garden_path`; added `_add_chinoiserie_garden_arch` at `(978.91,-6174.5)` and `_add_chinoiserie_rest_stop` pavilion at `(981.1,-6165.6)`; re-aimed `hero_mulang_garden_path` camera and cleared blocking tree.
  - **Parked cars**: 98 validated curbside cars with flush dark gravel-bitumen aprons (`ParkingApronDarkDE` 0.075/0.080/0.090, +0.03 m proud, skipping GM_ASPHALT within 0.30 m).
  - **Shared sign atlas & roofs**: 2x12 PIL-shared shop-sign atlas (`ShopSignAtlasDE`) + 2-cell KVG route atlas (`ShopSign_KVGRouteAtlas`); restored textured `roof_clay_de` in 15/16 blocks (`nc_druseltal_n`, `ne_kurhaus_ost_m/s`, `nw_cvjm_hillside`, etc.).
  - **Tram & retail**: crisp KVG route-number plates (4 / 52) at all 5 stop flags/corridors; 10 blocks with grounded hanging flower-basket stands (wicker baskets + leaf/red-petal clusters) and projecting steel shop-sign brackets.
  - **QA**: 31 hero cameras in `qa/hero_cameras_cycle_06.json` rendered to `renders/cycle_06/hero_*.jpg` (31/31 ok) + 5 diag shots & 10 comparison sheets.

## Cycle 7 Results (2026-12-20)

- **Audit**: `qa/audit_cycle_07.json` - 100% PASS, 0 errors, 0 warnings; 16/16 GLBs <= **2.036 MiB** (`sw_mulang_chinoiserie`), total **27.81 MiB**, **642,477 verts**, **318,518 tris**; 0 road_hits / levitation / wheel_sink / curb_wavy across all 16 GLBs; 364 registered entries, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, 460/460 matched buildings, 348 native trees, 144 parked cars, 0 baked trees.
- **Per-block sizes (MiB)**:
  - `ks066_sw_mulang_chinoiserie.glb` 2.036 | `ks066_sc_drusel_quay.glb` 2.008 | `ks066_nc_druseltal_s.glb` 1.907 | `ks066_nc_druseltal_n.glb` 1.887 | `ks066_nw_cvjm_hillside.glb` 1.859 | `ks066_ne_kurhaus_ost_s.glb` 1.853 | `ks066_ne_kurhaus_ost_m.glb` 1.821 | `ks066_ne_kw_nord.glb` 1.785 | `ks066_se_kurhaus_sued.glb` 1.735 | `ks066_se_brabanter_s.glb` 1.716 | `ks066_ne_kurhaus_west.glb` 1.704 | `ks066_se_brabanter_n.glb` 1.586 | `ks066_ne_kw_mid.glb` 1.578 | `ks066_ne_kurhaus_ost_n.glb` 1.549 | `ks066_sc_linden_south.glb` 1.450 | `ks066_sw_anthoni_hillside.glb` 1.335
- **Cycle 7 upgrades**:
  - **Parked cars 98 -> 144**: 46 new validated curbside sites across all 16 blocks; `_emit_parking_apron` widened on sloped pockets (skirt +0.38/+0.28 plus up to +0.24 from corner ground spread; 0.34/0.26 fallback near GM_ASPHALT with 0.30 m guard).
  - **Drusel**: sandstone quay/coping extended to z -6092..-6069, -6063..-6036 and new south ravine -6176..-6096 (both banks); 3 rock clusters (11 boulders) strictly inside live COVER_WATER with bases at ground_y - 0.15; 4 sandstone balustrade mid-span lantern posts on the Drusel timber footbridge; 0 foam verts outside live water (WeirSpillDE 8, FoamWaterDE 8, RiffleFoamLightDE 28 all contained).
  - **Texture LOD & roofs (16/16 textured clay)**: per-block LOD in `_register_custom_mats` (stone/plaster 320 px; roof 320 px in sc_drusel_quay & sw_mulang_chinoiserie, 384 px elsewhere; Poly Haven 320 px in 13 tight blocks); removed RoofClaySolidDE override; `sc_drusel_quay` 2.118 -> 2.008 MiB.
  - **Mulang Chinoiserie**: 3 bamboo screen/fence runs (sandstone plinth, dark timber frame, warm bamboo slats), 5 sandstone-kerbed flower beds with soil/leaf/yellow+rose blossom clusters along pagoda stairs/path, 3 extra garden lanterns, pagoda terrace balustrade lanterns on corner + mid posts, tree exclusions updated.
  - **Secondary retail**: Berlin-style advertising columns (Litfasssäule) confirmed in 5 blocks (ne_kw_nord, ne_kurhaus_ost_m/n/s, se_brabanter_n; 4 other sites rejected by clear-site search); bike racks expanded to 10 blocks; Cycle 5 corner shopfronts/awnings retained.
  - **QA**: 31 hero cameras in `qa/hero_cameras_cycle_07.json` rendered to `renders/cycle_07/hero_*.jpg` (31/31 ok, `hero_summary.json`) + 5 diag shots + 10 comparison sheets.

## Cycle 8 Results (2026-12-20)

- **Audit**: `qa/audit_cycle_08.json` — 100% PASS, 0 errors, 0 warnings; 16/16 GLBs <= **2.102 MiB** (`ne_kw_nord`), total **30.14 MiB**, **712,767 verts**, **353,024 tris**; 0 road_hits / levitation / wheel_sink / curb_wavy; 364 registered entries; 0 mask overlaps; 0 Baunatal overlaps; sacred THA 6/6 intact; 460/460 matched buildings; 348 native trees; 0 baked trees; **183 parked cars** (up from 144); 16/16 textured `roof_clay_de`.
- **Per-block sizes (MiB)**:
  - `ks066_ne_kw_nord.glb` 2.102 | `ks066_nc_druseltal_n.glb` 2.067 | `ks066_nc_druseltal_s.glb` 2.059 | `ks066_se_kurhaus_sued.glb` 2.046 | `ks066_sc_drusel_quay.glb` 2.039 | `ks066_ne_kurhaus_west.glb` 1.977 | `ks066_sw_mulang_chinoiserie.glb` 1.975 | `ks066_ne_kw_mid.glb` 1.965 | `ks066_se_brabanter_s.glb` 1.943 | `ks066_ne_kurhaus_ost_s.glb` 1.870 | `ks066_nw_cvjm_hillside.glb` 1.859 | `ks066_ne_kurhaus_ost_m.glb` 1.854 | `ks066_se_brabanter_n.glb` 1.823 | `ks066_ne_kurhaus_ost_n.glb` 1.660 | `ks066_sc_linden_south.glb` 1.525 | `ks066_sw_anthoni_hillside.glb` 1.374
- **Cycle 8 upgrades**:
  - **Parked cars 144 -> 183**: 46 newly scanned/FSB-validated curbside sites (oriented overlap dedup vs 166 existing): `nc_druseltal_s` 17, `nc_druseltal_n` 18, `se_brabanter_n` 16, `se_brabanter_s` 19, `se_kurhaus_sued` 13, `ne_kurhaus_west` 12, `ne_kw_mid` 16, `ne_kw_nord` 21, `ne_kurhaus_ost_n` 10 — 0 road_hits / wheel_sink / levitation.
  - **Retail street furniture**: advertising columns now confirmed in **9 blocks** (`sc_drusel_quay`, `se_brabanter_n`, `ne_kurhaus_west`, `ne_kw_mid`, `ne_kw_nord`, `ne_kurhaus_ost_s/m/n`, `se_kurhaus_sued` via wider ring search & 0.90 m footprint); wicker flower-basket poles + sign brackets in **12 blocks**; bike racks in **11 blocks**.
  - **Corner shopfronts/awnings**: expanded second-corner shopfront eligibility to compact-tier buildings on `SECONDARY_RETAIL_BLOCKS` and added standalone side-street corner shopfronts (`_sec_ret`), verified in `hero_retail_corner_sued.jpg`.
  - **`sw_mulang_chinoiserie` headroom**: 256 px roof/plaster LOD for `sw_mulang_chinoiserie` + fence picket spacing 0.44 -> 0.52 m; block dropped **2.036 -> 1.975 MiB**; all 16 blocks keep textured `roof_clay_de`.
  - **Drusel wet-rock highlights**: new `WetRockSheenDE` solid PBR mat (0.19/0.24/0.27, rough 0.11, spec 0.72) + 2 glistening crown facets per boulder in `_add_stream_boulder(..., sheen=True)` for weir stones, basin/bend clusters and bank boulders (r >= 0.46 m); 0 foam verts outside live `COVER_WATER`; 0 near-white pixels in `hero_drusel_weir.jpg`.
  - **QA**: 34 hero cameras (`qa/hero_cameras_cycle_08.json`: 31 retained + `hero_adcol_kw_mid`, `hero_retail_corner_sued`, `hero_drusel_weir_sheen`) rendered 34/34 ok to `renders/cycle_08/hero_*.jpg` (`hero_summary.json`) + 5 diagnostics + 10 comparison sheets.

## Cycle 9 Results (2026-12-20)

- **Audit**: `qa/audit_cycle_09.json` — 100% PASS, 0 errors, 0 warnings; 16/16 GLBs <= **2.103 MiB** (`ne_kw_mid`), total **31.35 MiB**, **748,755 verts**, **370,908 tris**; 0 road_hits / levitation / wheel_sink / curb_wavy; 364 registered entries; 0 mask overlaps; 0 Baunatal overlaps; sacred THA 6/6; 460/460 matched buildings; 348 native trees; 0 baked trees; **205 parked cars**; 16/16 textured `roof_clay_de`.
- **Per-block sizes (MiB)**:
  - `ks066_ne_kw_mid.glb` 2.103 | `ks066_ne_kw_nord.glb` 2.102 | `ks066_nc_druseltal_n.glb` 2.088 | `ks066_nc_druseltal_s.glb` 2.067 | `ks066_se_brabanter_s.glb` 2.064 | `ks066_sc_drusel_quay.glb` 2.055 | `ks066_se_kurhaus_sued.glb` 2.046 | `ks066_ne_kurhaus_west.glb` 2.041 | `ks066_ne_kurhaus_ost_m.glb` 2.034 | `ks066_ne_kurhaus_ost_s.glb` 2.006 | `ks066_sw_mulang_chinoiserie.glb` 1.960 | `ks066_nw_cvjm_hillside.glb` 1.903 | `ks066_se_brabanter_n.glb` 1.823 | `ks066_sw_anthoni_hillside.glb` 1.781 | `ks066_ne_kurhaus_ost_n.glb` 1.705 | `ks066_sc_linden_south.glb` 1.570
- **Cycle 9 upgrades**:
  - **Ad columns 9 -> 16/16 blocks**: added clear sidewalk sites for `sw_mulang_chinoiserie`, `sw_anthoni_hillside`, `nw_cvjm_hillside`, `sc_linden_south`, `nc_druseltal_s/n`, `se_brabanter_s`; `_safe_ad_columns` cap lifted to `V_CAP + 1500` so full blocks still place furniture.
  - **Bike racks 11 -> 12 blocks**: `ne_kurhaus_west` retry at `(1323.0,-6050.0)` & `(1323.0,-6068.0)` placed.
  - **Parked cars 183 -> 205**: added validated sites in `sw_anthoni_hillside`, `se_brabanter_s`, `ne_kw_mid`, `ne_kurhaus_ost_m/s/n`, `ne_kurhaus_west`, `se_brabanter_n`.
  - **Drusel weir sheen**: `WetRockSheenDE` brightened (0.23/0.29/0.34, rough 0.08, metal 0.14, spec 0.82) with 3 crown facets per boulder; 0 foam outside live `COVER_WATER`; 0 near-white px in `hero_drusel_weir.jpg`.
  - **Mulang details**: hanging vermilion/gold lanterns under side bays of both gates, 4 hanging gold-capped eave-corner lanterns per tea pavilion, 2 extra flower beds below Gate 2; `sw_mulang` 1.960 MiB.
  - **QA**: 37 hero cameras (`qa/hero_cameras_cycle_09.json`: 34 + `hero_drusel_weir_crest`, `hero_mulang_tea_lanterns`, `hero_adcol_linden`) rendered 37/37 ok + 5 diagnostics + 10 comparison sheets.

## Cycle 10 Results (2026-12-20)

- **Audit**: `qa/audit_cycle_10.json` — 100% PASS, 0 errors, 0 warnings; 16/16 GLBs <= **2.103 MiB** (`ne_kw_mid`), total **31.60 MiB**, **756,577 verts**, **374,650 tris**; 0 road_hits / levitation / wheel_sink / curb_wavy; 364 registered entries; 0 mask overlaps; 0 Baunatal overlaps; sacred THA 6/6; 460/460 matched buildings; 348 native trees; 0 baked trees; **208 parked cars**; 16/16 textured `roof_clay_de`; 16/16 blocks with wicker flower baskets.
- **Per-block sizes (MiB)**:
  - `ks066_ne_kw_mid.glb` 2.103 | `ks066_ne_kw_nord.glb` 2.102 | `ks066_nc_druseltal_n.glb` 2.088 | `ks066_nw_cvjm_hillside.glb` 2.077 | `ks066_nc_druseltal_s.glb` 2.067 | `ks066_ne_kurhaus_ost_m.glb` 2.066 | `ks066_se_brabanter_s.glb` 2.064 | `ks066_sc_drusel_quay.glb` 2.055 | `ks066_se_kurhaus_sued.glb` 2.046 | `ks066_ne_kurhaus_west.glb` 2.041 | `ks066_ne_kurhaus_ost_s.glb` 2.006 | `ks066_sw_mulang_chinoiserie.glb` 1.946 | `ks066_se_brabanter_n.glb` 1.881 | `ks066_sw_anthoni_hillside.glb` 1.781 | `ks066_ne_kurhaus_ost_n.glb` 1.705 | `ks066_sc_linden_south.glb` 1.570
- **Cycle 10 upgrades**:
  - **Wicker flower baskets 12 -> 16/16 blocks**: added `ne_kurhaus_ost_m`, `se_brabanter_n`, `sw_mulang_chinoiserie`, `nw_cvjm_hillside` curb sites; `_safe_baskets` cap raised to `V_CAP + 1700`.
  - **Mulang upper-terrace lantern ring**: balustrade lanterns on every accessible corner + mid post (`k in 0..6`, skipping open stair front `k==7`).
  - **Parked cars 205 -> 208**: added fresh validated sites across low-size blocks (`nw_cvjm_hillside` 10, etc.); 3 net added after build-time clear-site checks.
  - **QA**: 39 hero cameras (`qa/hero_cameras_cycle_10.json`: 37 + `hero_mulang_terrace_ring`, `hero_baskets_ost_m`) rendered 39/39 ok + 5 diagnostics + 10 comparison sheets.
