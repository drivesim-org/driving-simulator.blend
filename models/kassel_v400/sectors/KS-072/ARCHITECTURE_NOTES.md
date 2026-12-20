# KS-072 — Harleshausen Nord / Höfe & Jungfernkopf West

## Sector Overview
- **Tier**: 3 (Harleshausen, Kassel)
- **Bbox**: `[1500, 3600, -9550, -9050]` (2100m E-W x 500m N-S)
- **Anchor XZ**: `[2550, -9300]`, terrain elevation 193.4–257.3m (steep NW slope in Jungfernkopf West)
- **Supersedes**: `kassel_harleshausen_west_jungfernkopf`, `kassel_north_harleshausen_hoefe`
- **Key Features**: North Harleshausen Höfe, Harleshausen West / Jungfernkopf West, Rhönstraße, Dörnbergstraße, Wolfhager Straße, Karlshafener Straße

## Visual Observed from Aerial DOP20 & Street Refs
- **Aerial (`aerial_dop20.jpg`)**: Suburban residential fabric with pitched red-tile and slate roofs (2–4 floors), interspersed with large multi-family apartment blocks, school/civic buildings, commercial/agricultural research complexes in the east, and lush green hillside/valley tree cover in the west/north-west.
- **Street refs (`commons_01/09.jpg` — Wolfhager Str. 368–376)**: 2–3 story plastered houses with pitched clay roofs, dormers, ground-floor shopfronts/bakeries, street-front sidewalks, curbs, parked cars, street trees.
- **Street refs (`commons_02.jpg` — Karlshafener Str.)**: NVV glass/dark-metal bus shelter, stop pylon, curbside sidewalk, 3–4 story cream/beige apartment blocks with balconies, shutters, and ground-floor retail.
- **Street refs (`commons_05.jpg` — Harleshausen Kirche)**: Trimmed green privet hedges, gray/stone civic & residential facades, NVV stop pylon, sidewalks.

## Key Landmarks & Named Buildings
- **Erlöserkirche** (`way/94571166`, 556m², Harleshausen church) + **Gemeindehaus** (`way/139891976`, 445m²)
- **Turnhalle** (`way/59740142`, 695m², school) + school complexes (`way/94571163`, `way/39227188`)
- **Ärztehaus** (`way/44356789`, 540m², 13.2m, yellow-cream retail/medical building)
- **Freiwillige Feuerwehr Kassel-Harleshausen** (`way/330027796`, 345m²)
- **Landesbetrieb Landwirtschaft Hessen** (`way/156165200`, 1188m², east sector)
- **Heim & Joerges** warehouse (`way/375720617`), Kfz-Gutachten Central (`way/238103977`), parking structure (`way/235623826`)
- **Residential blocks**: Streiter, Revier, Hausschlachterei Schäfer, Matratzen Concord, 40m apartment tower (`way/235623817`), terrace housing along Jungfernkopf West

## Sub-Block Partition (4 GLBs <= 2.20 MiB each)
1. `ks072_nw_jungfernkopf_west`: `[1500, 2550, -9550, -9300]` — NW hillside residential, 115 LoD2 + OSM, Eschebergstraße, Sperberweg, valley trees
2. `ks072_ne_hoefe_north`: `[2550, 3600, -9550, -9300]` — NE North Harleshausen Höfe, LHL / research complexes, Heim & Joerges, Kfz-Gutachten, Wolfhager Str. north
3. `ks072_sw_rhonstrasse`: `[1500, 2550, -9300, -9050]` — SW Rhönstraße / Dörnbergstraße / Erlöserkirche / Gemeindehaus / Turnhalle / Feuerwehr / Am Kubergraben
4. `ks072_se_harleshausen_mitte`: `[2550, 3600, -9300, -9050]` — SE Harleshausen Mitte / Karlshafener Str. / Ärztehaus / Wolfhager Str. south / apartments & retail


---

## Cycle 2 Update (8-Strip Partition, 97.5% Building Coverage)

### Sub-Block Partition (8 GLBs <= 2.20 MiB each)
1. `ks072_01_jungfernkopf_west`: x `[1500, 1840]` — 1.318 MiB, 181/198 bldgs, 40 trees (linden/oak/birch/conifer/spruce), 1 sw + 1 curb, 6 signs, 4 hedges, 1 lamp
2. `ks072_02_jungfernkopf_mitte`: x `[1840, 2165]` — 1.518 MiB, 158/162 bldgs, 42 trees, 4 sw, 7 signs, 3 cars, 5 hedges, 3 lamps
3. `ks072_03_rhonstrasse`: x `[2165, 2405]` — 2.046 MiB, 160/165 bldgs, 42 trees, 4 sw + 2 curbs, 1 crosswalk, 1 NVV shelter, 5 hedges, 5 lamps, 3 cars
4. `ks072_04_kirche_schulen`: x `[2405, 2540]` — 2.106 MiB, 76/77 bldgs + 12 heroes (Erloeserkirche, Gemeindehaus, Turnhalle, schools, Feuerwehr), 38 trees, 6 sw, 1 crosswalk, 1 shelter, 5 hedges, 4 lamps
5. `ks072_05_aerztehaus_mitte`: x `[2540, 2725]` — 2.200 MiB, 146/147 bldgs + 6 heroes (Aerztehaus, 40m high-rise, retail halls), 42 trees, 6 sw + 3 curbs, 2 crosswalks, 4 NVV pylons, 5 hedges, 4 lamps
6. `ks072_06_carlsdorfer_hoefe`: x `[2725, 2975]` — 1.951 MiB, 134/135 bldgs + 4 heroes, 42 trees, 6 sw + 1 curb, 5 hedges, 4 lamps, 2 cars
7. `ks072_07_wolfhager_nord`: x `[2975, 3290]` — 1.788 MiB, 170/170 bldgs, 42 trees, 5 sw + 2 curbs, 8 signs, 5 hedges, 4 lamps, 3 cars
8. `ks072_08_lhl_ost`: x `[3290, 3600]` — 2.140 MiB, 169/170 bldgs + LHL hero (Versuchsstation), 44 trees, 6 sw + 8 curbs, 9 signs, 5 hedges, 4 lamps, 4 cars

### Added in Cycle 2
- Generic building generator: recessed street windows with frames/mullions/sills, shutters, balconies with glass or metal railings and flower boxes, dormers, chimneys, parapet/hip/gable roofs, shopfronts with oriented signs and awnings, flat-roof HVAC/skylights.
- Bespoke heroes (23 total): Erloeserkirche (neogothic nave + ~49.5 m tower/spire + gothic window bays), Gemeindehaus, Turnhalle, Feuerwehr, schools, Aerztehaus, 40 m tower, LHL, Heim & Joerges, parking structure, etc.
- Custom `_add_stvo_sign_fixed` (local copy with world-Y clamp boxes) replacing the buggy mapkit clamp placement.
- Custom `_build_linear_profile` / `_emit_linear_ribbon` curb+sidewalk emitter: PCA linear grade with slope clamp (0.030 max), constant single lift above FSB max_ground, 3 cm bevel + flat granite top + cobble Gosse + paver band + buried skirts; registers `curb_profiles` with `max_curv = 0.0`.
- Asphalt clearance guards (5x5 dense sampling) on concrete pads, door canopies, shop awnings (fallback depths 0.95/0.68/0.45), hero canopies (2.0/1.55/1.15/0.80), balconies (outer edge + sides).
- Tree pits use `concrete_block_de` frames (no granite pit rings welded to curb components).
- `species` field populated on `tree_instances` from GLB basename so 4 native species register: 128 linden, 81 oak, 76 birch, 47 conifer.

### Known Limits / Cycle 3 Targets
- `ks072_05` is at exactly 2.200 MiB (no headroom) -> rebalance several edge buildings into strip 06 before adding detail.
- Steep NW hillside (strip 01) yields only 1 sidewalk + 1 curb -> add short segmented ribbons and garden walls/hedges.
- Strip 01/02/03/06/07 lack NVV shelters/pylons; add stop furniture along corridor frontages.
- Erloeserkirche facade still needs pointed-arch frames, belfry louvers, buttresses; several tight-site awnings are skipped/shrunk.


---

## Cycle 3 Update (Detail Enrichment, Cut Rebalance, Hill Sidewalks)

### Strip cut changes
- `s4/s5` cut moved 2725 -> 2700: `ks072_05_aerztehaus_mitte` 2.200 -> 2.096 MiB (134/135 bldgs, 5 heroes); `ks072_06_carlsdorfer_hoefe` 143/147 bldgs, 5 heroes, 2.111 MiB.
- `s6/s7` cut moved 3290 -> 3316: `ks072_07_wolfhager_nord` 184/184 bldgs, 2.069 MiB; `ks072_08_lhl_ost` 155/156 bldgs + LHL hero, 2.045 MiB.
- All 8 GLBs now 1.553-2.111 MiB (<= 2.15 target), `max_mib=2.15` enforced in `sc.build_and_verify`.

### Added in Cycle 3
- `_make_sign_tex`: compact 256x48 baseline-SOF0 shop signs (~1.5 KiB vs ~4 KiB), freeing ~60% of sign texture bytes.
- `_synthetic_sidewalk_runs` + `_emit_pad_checked` + `_emit_garden_wall`: short FSB-aligned sidewalk windows offset 3.4-5.8 m from street centerlines, used on hill strip 01 (7 short runs) with stone garden walls (2 segs) and concrete drive aprons (4), plus wild-shrub slope hedges.
- Transit: synthetic NVV stop pylons along sidewalk runs + `_try_shelter_near` with corrected yaw (`atan2(-tz, tx)` matches `props._xform_point`); 8 glass shelters + 16 pylons (every strip has 1 shelter + 1-3 pylons).
- Erlöserkirche: string courses at plinth/eave, quatrefoil roundels above nave windows, side-wall buttresses, 7-slat belfry louvers with stone colonnettes + mullion, portal cheek piers, rose oculus over portal gable, 4 widening asphalt-checked entrance steps.
- Hero canopies: try widths `(max_cw, 0.8*max_cw, 0.62*max_cw)` and depths `(2.0, 1.55, 1.15, 0.80, 0.55, 0.36)` so Turnhalle/Ärztehaus keep canopies on tight sites.
- Corridor facades: `fx` flag in `BLOCK_CFG` -> casement/mullion windows + shutters on corridor plaster houses/apartments; awning fallback depths now include 0.48/0.34 m.
- Trees: min separation 6.7 m, street rows 11-14.5 m spacing; east strips s6/s7 use spruce/conifer mix (note: no `tree_pine_lod1.glb` asset exists; `pine` maps to conifer GLB via `register_tree`, use `spruce`/`conifer` in species pools).
- 386 native trees registered: 122 linden, 95 birch, 87 oak, 82 conifer/spruce.

### Known Limits / Cycle 4 Targets
- Generic corridor apartments still have sparse balconies; some tight-site shops still skip awnings even at 0.34 m.
- Church tower clock faces / belfry stage can take more depth; remaining generic facades could use more window-frame variety.
- `ks072_06` (2.111 MiB), `ks072_05` (2.096 MiB), `ks072_04` (2.070 MiB) near 2.15 -> use compact signs & trim curbs before adding more.


---

## Cycle 4 Update (Balconies/Awnings, Church Detail, Corridor Furniture)

### Added in Cycle 4
- Balconies: `_BALC_BUDGET[block_id]` per-strip extra budget (`balc` in `BLOCK_CFG`), widened qualification to multi-storey street blocks (apt-like: apartments/residential/terrace or yes/house >=3 floors & >=110 m2) outside the mapped corridor; non-rich balconies use 0.85-0.92 m depth. Baseline corridor balconies unchanged.
- Awnings: `_emit_shopfront` now tries full + two 62% partial widths and depths (0.95, 0.68, 0.48, 0.34, 0.28) so tight road-edge sites keep awnings with 0 road hits.
- Erlöserkirche: clock faces have 4 quadrant tick bars + angled hour/minute blades at 0.125-0.135 m depth; belfry corner pinnacles raised to 2.55 m with 4x2 crocket knobs + gold finial tips; pointed-arch windows get longer mullion, transom at spring line, diagonal head tracery bars and 0.115-0.12 m reveal; forecourt tries 5 pad placements with a rustic bench (`_emit_bench_cheap`).
- Corridor furniture (lightweight custom builders, fixed `_add_obb_box` yaw = map yaw):
  - `_emit_bench_cheap` (steel frames + 3 timber slat seat + 2 back slats), `_emit_bike_rack` (inverted-U hoops), `_emit_stop_board` (NVV timetable vitrine on steel post with `FurnDE_NVV_Timetable` faces), `_emit_bollard_cheap`.
  - Totals: 21 benches, 12 bike racks, 16 timetable boards, 36 lamps (spacing 20-26 m, 13 m dedup).
- Tree pits: `pits` config raised (8-16) -> 77 concrete-frame Baumscheibe pits under street trees.
- Hedges: longer chunk spans on s2/s5/s6 (Rhönstraße/Wolfhager); s3/s5/s6 counts trimmed to hold size budgets.
- Tiny buildings: s0/s1 allow raw_area >= 2.5 m2 with `_fit_footprint(small=True)` -> 1,206/1,224 buildings (98.5%).
- Config trims: s6 bcap 31000 / curb_max 4 / hedges 4 (2.111 -> 2.064 MiB), s5 curb_max 2, s3 curb_max 10 / hedges 2.

### Known Limits / Cycle 5 Targets
- s2 now at 2.084 MiB (second-highest); trim before adding to it. s0/s1 still have lots of headroom (1.58-1.76 MiB).
- Church forecourt planting/bollards; shopfront door surrounds; more strip-0/1 garden fences; recycling banks/post boxes in more strips.


---

## Cycle 5 Update (Church Forecourt, Shopfront Detail, Street Furniture)

- Erlöserkirche: 12 modeled hour markers per dial (r 0.43-0.51, 3 o'clock/index ticks heavier), 4 stone portal bollards (octagonal 0.82 m + cap), 2 privet forecourt hedges.
- Shopfronts (`_emit_shopfront`): glazed transom band above main glazing (`floor_h >= 2.55`), recessed glazed shop entrance with proud 0.12 m dark-metal door surround; awnings try full/62%/42% widths and 0.22-0.95 m depths.
- Balconies: non-corridor apt-like blocks with area>=120 or street-facing qualify for budgeted extra balconies; s0/s1 budgets raised to 7.
- `_emit_garden_fence`: timber picket fence bays (posts + 2 rails) along synthetic hill runs (4 bays in s0).
- Glass recycling banks: 8 clusters (3 colored domes each, materials GlassBankGreen/White/BrownDE); school/crossing galvanized bollards (`_emit_bollard_cheap`, 9); post boxes extended to strips 0,1,6,7.
- Config: s2 trimmed (curb_max 6, hedges 4, boards 2, pits 10) -> 2.084 -> 2.052 MiB; s0/s1 raised (bcap 36k/37k, trees 48/52) -> 1.667/1.821 MiB.
- 390 native trees: 127 linden, 90 oak, 88 conifer/spruce, 85 birch.


---

## Cycle 6 Update (Texture Budget, Hill Dormers/Porches, Forecourt Walk, Pocket Cars, 446 Trees)

- Texture optimization: Poly Haven / furniture max_dim 176 -> 160 px (variants 160/160/160/240/200), JPEG quality 76 -> saves ~15-20 KiB per material-rich strip; s3 2.121 -> 2.039 MiB.
- Hill strips s0/s1: `hill_dorm` adds dormers to street-facing gabled houses (widths/heights vary, 1/3 skipped deterministically); `_emit_porch` adds compact pitched entrance porches (posts, cheeks, mini roof, timber door, asphalt-checked) on compact street homes.
- Erlöserkirche forecourt: cobble-sett walkway strip (`cobble_cool_de`) from portal steps across the forecourt; school-zone bollards raised (s3 campus frontage + crossings, 13 total).
- Parked cars: synthetic pocket/curbside spots along sidewalk shoulders (offset 1.5-2.6 m) when mapped park spots are insufficient; dedup 6.5 m, `add_parked_car` (wheel_sink=0).
- Native trees: 446 registered (143 linden, 107 birch, 99 oak, 97 conifer/spruce) — all >= 6.7 m apart, tree_close_outside=0.
- Config: s3 hedges 1 / benches 1 / pits 6 / lamps 3; s4 hedges 2 / benches 2 / pits 8; s6 curb_max 2.


---

## Cycle 7 Update (Wolfhager 376 Hero, s4/s7 Headroom, 478 Trees, 32 Cars)

- Wolfhager Str. 376 (`way/556496645`, Stephan Siebert Optik & Akustik) promoted to hero: brick_sand_de, gable clay roof, white frames, shutters, AwningBlueDE, "STEPHAN SIEBERT OPTIK" sign, pad. Neighbour `way/300682440` (brick_sand_de) and `way/44356792` (brick_red_de) use `GENERIC_OPTS` (brick + white frames + shutters); `opts["frame"]` now overrides window frame material.
- Headroom: s4 = ks072_05_aerztehaus_mitte trimmed (hedges 0, benches 1, racks 0, pits 6, lamps 2, boards 1) 2.112 -> 2.024 MiB; s7 = ks072_08_lhl_ost trimmed (curb_max 2, hedges 2, racks 0, benches 1, boards 1) 2.112 -> 1.947 MiB.
- Trees: 478 native (152 linden, 118 oak, 109 conifer/spruce, 99 birch); per-strip targets s0 64, s1 68, s2 64, s7 72.
- Cars: 32 total (s0 5, s1 6, s3 4; others unchanged).
- Note: ks072_04 rose to 2.107 MiB from extra trees/car — trim before adding detail there.

---

## Cycle 8 Update (Config-Merge Fix, Facade Relief, 512 Trees, 19 Racks, Headroom)

- **Critical bug fix**: `BLOCK_CFG` was never merged into the live per-strip `cfg` in `main()` (only read inside `_add_strip_details` by `strip_key`). Added `cfg = dict(cfg); cfg.update(BLOCK_CFG.get(key, {}))` before the building pass, so `fx`=2 (shutters, casements, street-face mullions, hill dormers, pitched porches), `bcap` and `balc` now actually drive the building pass. s0/s1 previously ran at implicit `fx=0` and now run with `fx=2`; s7 also `fx=1` (was implicit 0).
- **Headroom**: `ks072_04` trimmed 2.107 -> 2.004 MiB (-103 KiB, s3 cars 4->2, bcap 44k, fx=1); `ks072_06` 2.104 -> 2.057 MiB; `ks072_03` 2.082 -> 2.057; all 8 GLBs 2.004-2.083 MiB (max 2.083).
- **Texture shrink**: privet leaf mask + planter shrub card 256 -> 128 px, glass-bank labels 320 -> 160 px (~25 KiB saved per GLB).
- **Generic residential relief**: opposite-slope/2nd dormers on pitched non-rich street roofs (`opp_idx=(sign_idx+2)%n`, L>=8.5 m, W_obb>=5.4 m, 2/3 probability); plaster street-face eave string-course band for `fx>=1` & even hash; generic shop awnings widened to `fx>=1 and area>=90`.
- **Streetscape**: native trees 478 -> 512 (+34: linden 169, birch 125, oak 115, conifer 103); bike racks 9 -> 19; benches 16 -> 20; parked cars 31; 26 hedges, 18 NVV pylons, 8 shelters, 14 boards.
- **Buildings**: 1,205/1,224 (98.4%) + 24 heroes; 0 road hits, 0 levitation, 0 wheel sink, 0 wavy curbs, 0 mask overlaps, 0 Cyrillic, 0 baked trees, THA 6/6 intact.

---

## Cycle 9 Update (Lit Shopfronts, Quoins/Oriel Bays, Forecourt Polish, 1,209 Buildings, 512 Trees)

- **Lit shopfront display glazing**: `_make_shop_display_tex(sc)` generates a 160x80 baseline JPEG (`mk_shop_display_atlas.jpg`, ~5 KiB in `tex_cache_opt`) with warm interior gradient, 4 display bays x 3 shelf rows of product blocks, lit ceiling cove, diagonal cool reflection streaks and dark frame border. `_emit_shopfront(..., display_mat="ShopSign_display_atlas")` maps the main glazing band to this tiled atlas (repeat unit ~1.85*gh) instead of THA7 panes; transom strip and door remain THA7.
- **Corner quoins**: `_emit_corner_quoin(sc, fr, u, y0, y1, w=.44, d=.055, mat)` full-height contrasting plaster pilasters on both ends of plaster street blocks (`fx>=1`, `(hv+i)%3!=2`).
- **Oriel/bay windows**: `_emit_bay_window(sc, fr, uc, base_top, floor_h, floors, eave_y, wall_mat, frame_mat, bw=1.9, bd=0.55)` shallow projecting 5-quad bay with dark cap/soffit + per-floor casement windows, asphalt-checked at 4 depths; per-strip `bays` budget (2-3) tracked in `_BAY_BUDGET`.
- **Church forecourt polish**: second cobble-sett pad extension at +6.3 m, 2 sandstone planter kerbs flanking walkway, 2 extra timber benches, 2 hexagonal concrete shrub planters at outer corners.
- **Budget/headroom**: `ks072_06` restored 142 -> 146/147 buildings (bcap 34k -> 36k) while trimming props (hedge 1, pits 6, planters 3, lamps 3) to 2.081 MiB; furniture sign PNGs shrunk (`furnde_nvv_timetable_sign` 128x192, `furnde_nvv_vitrine_sign` 96x128, `furnde_h_pylon_sign` 128).
- **Streetscape**: 32 cars (s3 +1, s5 +1), 23 bike racks (+4), 512 native trees (168 linden, 123 birch, 116 oak, 105 conifer), 25 hedges.
- **Audit**: PASS, 0 errors/warnings; 8 GLBs 2.076-2.114 MiB (max 2.114 <= 2.12), 0 road hits/levitation/wheel sink/wavy curbs/mask overlaps, THA 6/6 intact, 0 Cyrillic/baked trees/SOF2.

---

## Cycle 10 Update (144px Textures, Side-Wall Windows/Doors/Garage Doors, 522 Trees, 27 Racks/Benches)

- **Texture trim**: opaque PBR/PNG cap 160 -> 144 px in `_prepare_opt_tex_cache()` and `_register_custom_materials()` (`max_d = 144`, plaster/brick/slate/roof variants 144, sign textures 144/128/96). Frees ~65-77 KiB/GLB; funded new facade relief and extra furniture while holding all 8 GLBs at 2.062-2.115 MiB.
- **Residual plain faces**: compact non-corridor blocks now put one window column on street-facing edges outside `top2_edges` when `fx>=1`, `L>=6.0`, `(hv+i)%5==0`; compact street homes without a porch get a proud timber entry door (`_emit_face_door(... canopy=False)`) on `(hv+i)%3==0`; street-facing garages/sheds/carports get a framed ribbed `GarageDoorSteelDE` door with dark posts and lintel (20 verts, flush quads).
- **Furniture**: benches 27 (6/6/3/2/2/3/3/2), bike racks 27 (4/4/4/4/3/2/4/2), hedges 27, lamps 31 (s0 4), post box added in s5, planters 25, school bollards 11, pylons 18, shelters 8, boards 14, tree pits 66, cars 33, native trees 522 (153 linden, 127 oak, 123 conifer, 119 birch).
- **Audit**: PASS, 0 errors/warnings; 8 GLBs 2.062-2.115 MiB, 1,209/1,224 buildings (98.8%) + 24 heroes, 0 road hits/levitation/wheel sink/wavy curbs/mask overlaps, THA 6/6, 0 baked trees/Cyrillic/SOF2.
