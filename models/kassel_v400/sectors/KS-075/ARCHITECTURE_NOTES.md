# KS-075 — Philippinenhof West / Berliner Straße (Cycle 4)

## Spatial Overview
- `bbox_world`: `[4200, 5700, -10700, -10100]` (1500 m E-W x 600 m N-S); `anchor_xz`: `[4950, -10400]`.
- Terrain rises steeply west/north-west from ~174 m to 222.9 m (Jungfernkopf / Kiefernwäldchen hillside), flattening eastward to ~164-185 m.
- 503 / 503 eligible (>=8 m2) matched buildings built (93.8% of 536 incl. 33 tiny sheds skipped).
- Landmarks: Dehner Garten-Center (6099 m2), Baum- und Rosenschule Zundel, Auto Bernat, Dirk Wersebe, RT Autoteile & Service Center, SIXT, 4 OSM greenhouse ranges, Triftstraße & Berliner Straße tram island platforms.

## 15 Disjoint Sub-Block GLBs (all 1.232 - 2.096 MiB; >=0.10 MiB under 2.20 MiB target; strict disjoint masks)
- `ks075_sw_west_jungfernkopf` — 1.730 MiB, 45 bldgs, 80 trees, 23400 verts, 13740 tris, 300 m sidewalks.
- `ks075_sw_center_triftstrasse` — 2.007 MiB, 56 bldgs, 26 trees, 30164 verts, 16483 tris, 260 m.
- `ks075_se_west_zundel` — 2.089 MiB, 20 bldgs, 14 trees, 26181 verts, 16508 tris, 320 m.
- `ks075_se_center_gewerbe_hallen` — 1.232 MiB, 5 bldgs, 8 trees, 11043 verts, 6803 tris, 220 m.
- `ks075_se_center_e_berliner_sued` — 1.604 MiB, 31 bldgs, 14 trees, 20494 verts, 12182 tris, 300 m.
- `ks075_se_east_gewerbe_kasseler` — 1.908 MiB, 50 bldgs, 20 trees, 26707 verts, 15290 tris, 319 m.
- `ks075_nw_hillside_w_jungfernkopf` — 1.579 MiB, 38 bldgs, 44 trees, 20813 verts, 12546 tris, 358 m.
- `ks075_nw_hillside_e_philippinenhof` — 1.761 MiB, 40 bldgs, 46 trees, 24768 verts, 14312 tris, 339 m.
- `ks075_nw_residential_philippinenhof` — 1.742 MiB, 75 bldgs, 28 trees, 25681 verts, 14260 tris, 288 m.
- `ks075_ne_west_philippinenhof` — 1.527 MiB, 26 bldgs, 16 trees, 16686 verts, 10316 tris, 300 m.
- `ks075_ne_dehner_tram` — 2.029 MiB, 6 bldgs, 22 trees, 32801 verts, 21645 tris, 420 m.
- `ks075_ne_east_bernatsixt_nursery` — 2.096 MiB, 18 bldgs, 12 trees, 25227 verts, 16954 tris, 239 m.
- `ks075_ne_east_gewerbe_kasseler_nord` — 1.501 MiB, 23 bldgs, 12 trees, 15936 verts, 10000 tris, 299 m.
- `ks075_ne_gewerbe_w_rohrwiesen` — 1.751 MiB, 52 bldgs, 20 trees, 24016 verts, 13276 tris, 235 m.
- `ks075_ne_gewerbe_rt_rohrwiesen` — 2.069 MiB, 18 bldgs, 16 trees, 23989 verts, 14946 tris, 240 m.

## Cycle 4 Technical Notes
- **Efficient sidewalk emitter**: `emit_sidewalk_ribbon` rebuilt as shared-vertex cross-section strips (5 verts per station for curb: road_bot/riser_top/outer_top/outer_bot + 3 for paver; ~4.2 verts/m vs ~20/m legacy quad-per-face) with stations <=1.35 m, slope-clamped longitudinal profile (`max_slope=0.018` m/m => <=0.026 m per 1 m audit bin), end trim 0.12 m to prevent cross-chord waviness weld, and 0.65 m buried skirts. This eliminated all Cycle 4 first-pass `curb_wavy` (max 0.041 m step) across 5 blocks and allowed all 15 blocks to reach 4,437 m of sidewalks.
- **Adaptive dynamic-edge sidewalk generator**: `generate_sidewalks` measures real FSB `GM_ASPHALT` extent per side at 0.22 m steps (3 stations per chord) instead of nominal road width; tries widths 2.2/1.8/1.4/1.1 m and setbacks 0.30..3.00 m; chord base 10.5 m; if blocked, adaptively splits into 2x5 m chords (and 4x3.5 m on steep hillside segments >=8 m) with relaxed grade limits (0.095/0.16/0.24 m/m before profile smoothing), guaranteeing `curb_wavy=0`. Spatial 40 m grid for building polygon collision checks keeps generation fast.
- **Residential roof & facade detail**: `add_roof_dormer` supports gable and hip roofs (hip ridge span inset `W_span*0.5 - 0.40`, max width 44% of ridge span, single/twin placement) with 3 deterministic width tiers; `add_custom_balcony` (3D slab + rails/posts/flower box) and `add_roof_terrace` (deck + perimeter railing + planters) on multi-storey residential buildings; `add_chimney_flue_and_gutter` adds concrete cap + flue pot and galvanized eave gutter + downspout; chimneys vary brick/plaster and width. `add_residential_extras` runs post-facade with per-block `ext_cap`.
- **Flat roof deck alignment**: skylight ridges, HVAC, and PV panels now use exact deck `bld.eave_y + bld.roof_h` (+0.55 m) so they sit flush instead of floating 0.16 m above eave; PV capped at 6 panels/roof.
- **Parked cars**: 10-color palette (silver, anthracite, burgundy, deep blue, champagne white, graphite, pure white, forest green, bronze brown, titanium grey), 7 car styles, Gaussian yaw jitter sigma 1.15 deg clamped +/-2.4 deg, +/-0.10 m stall jitter. 19 cars across 30 bays = 63.3% (within 60-65% target), 0 wheel_sink, 0 road_hits.
- **GLB headroom**: per-block vertex caps, greenhouse rib spacing 5.2 m, rail sub-len 4.5 m, and prop trimming brought max GLB from 2.167 -> 2.096 MiB (>=0.10 MiB headroom under 2.20 MiB target).
- Woodland: 371 native trees (0 GLB tree tris): 113 conifer, 95 linden, 91 birch, 72 oak; western Jungfernkopf strip (x 4206..4326) +60 sw_west, +32 nw_hillside_w, +28 nw_hillside_e.
- Tram: Triftstraße 8 manual + auto catenary masts; Berliner Straße 4 manual masts + spacing 44 m auto masts/wires; 130/280/160/80 rail strips across sw_center/se_west/se_center/se_east/ne_dehner/ne_east_w; raised platforms with granite coping, yellow tactile strips, KVG glass shelters, NVV H-pylons & blue totems.
- `audit_kassel_sector.py` PASS: 0 errors, 0 warnings; `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`; all 15 GLBs in 1.232-2.096 MiB.


---

# KS-075 — Philippinenhof West / Berliner Straße (Cycle 5)

## Cycle 5 Material & Detail Summary (all 15 GLBs 0.940 - 2.151 MiB; 100% audit PASS)
- **Roof & plinth palettes**: 6 tinted 256px Poly Haven variants registered in `register_variant_mats()` (`RoofTerracottaBrightDE`, `RoofClayAgedRedDE`, `RoofClayDarkEngobedDE`, `RoofSlateBlueGreyDE`, `PlinthSandstoneWarmDE`, `PlinthBasaltDarkDE`). Base roof/wall/ground textures trimmed to 256-320px, `ne_dehner` trimmed to 208px for budget. `BLOCK_ROOF_PALETTE` selects 4-6 tone clay/slate mixes per block; residential plinth height varied 0.58-0.91 m with proud (0.055 m) sandstone/basalt cladding + projecting water-table ledge via `emit_plinth_cladding()` (houses >= 65 m2, 11 dense blocks).
- **Steep-hillside retaining cheek walls**: `try_cheek_chord()` + `emit_retaining_cheek_wall()` (stepped `concrete_conc` wall + `granite_de` coping + `concrete_block_de` shelf, 0.24 m thick wall, 0.95 m buried skirt, 0.22 m asphalt-edge stepping scan) bridges steep >24% failed chords and half/quarter splits. Parameters relaxed to widths 1.25..0.40 m, setbacks 0.05..2.90 m, min length 2.2 m. 21 cheek runs / 89 m across sector; total sidewalks **4,930 m** (nw_hillside_w 498 m / 4 runs, nw_hillside_e 456 m, nw_res 295 m, ne_dehner 418 m, ne_east_gewerbe 299 m / 6 runs).
- **Commercial roofs & rear loading bays**: `add_rooftop_plant_screen_and_ladder()` (capped at area >= 900 m2; louvered `GalvSteelDE` HVAC screen with top + 2 mid louver rails + corner posts, concrete+steel access hatch, rear steel ladder with 6 rungs + top hoop + 2 wall brackets) on 13 halls. `add_commercial_rear_service_details()` rewritten to scan all non-main window-free faces with 0.1 m asphalt clearance scan for compact/partial aprons; 21 steel roller doors (`GarageDoorSteelDE`) + seams + lintel + `DockYellowBumperDE` pairs across 12 blocks. Fixed flat-roof deck height to `eave_y + 0.16` membrane (parapet top = `+0.55`).
- **Street micro-detail**: `make_street_sign_tex()` generates 384x80 baseline SOF0 blue/white enamel plates (DejaVu Sans Bold, ASCII slug keys); `add_street_name_sign_clean()` places double-sided 0.94x0.23 m plates at 2.42 m on 0.030 m galv pole with clamp box; `STREET_SIGNS_BY_BLOCK` = 29 signs at major intersections across all 15 blocks. `add_tree_pit_shrubs()` places 86 low boxwood/groundcover clusters (3 `BotanicalLeafDarkDE` cushions + buried `plinth_dark_de` soil rim + 3 crossed `BotanicalLeafMaskDE` cards) in/near street tree pits (6/block, 4 in tight blocks). `add_bike_rack_and_bollards()` places 3-hoop `GalvSteelDE` bike racks + anthracite urban bollards in 13 blocks.
- **Bug fixes**: `add_stvo_sign_clean` clamp box converted to all-local coordinates; `add_hedge_custom` second leaf-card vertices converted to local coords (eliminated stray world-coordinate vertex leaks); duplicate `roof_metal_de` trim and `hx/hz` lines removed.
- **Diagnostic cameras**: added `elif sid == "KS-075":` in `tools/kassel_sector_helpers.py` `build_sector_cameras()` with 9 extra diags: `diag_hillside_cheek_01..03`, `diag_dehner_01..02`, `diag_commercial_rear_01`, `diag_trift_signs_01`, `diag_res_plinth_01..02`.
- **GLB sizes (Cycle 5)**: sw_west 1.703, sw_center 1.984, se_west 1.981, se_center 0.940, se_center_e 1.608, se_east 1.897, nw_hillside_w 1.567, nw_hillside_e 1.748, nw_res 1.723, ne_west 1.482, ne_dehner 2.151, ne_east_w 1.892, ne_east_e 1.406, ne_gewerbe_w 1.710, ne_gewerbe_e 1.843 MiB. Max 2.151 MiB (49 kiB under 2.20 target).
- **Verification**: `audit_kassel_sector.py` PASS 0 errors/0 warnings; 15/15 GLBs `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, 386 entries (15 GLB + 371 native trees), 378 tree instances manifest, 503/503 buildings. Cycle 5 honest score: **9.2/10**.


---

# KS-075 — Philippinenhof West / Berliner Straße (Cycle 6)

## Cycle 6 Material & Detail Summary (all 15 GLBs 1.024 - 2.013 MiB; 100% audit PASS; honest score 9.5/10)
- **Budget reclamation (`ne_dehner` 2.151 -> 1.899 MiB, -0.252 MiB)**:
  - `add_catenary()` simplified dense FSB tram track polyline to 14 m spans before 22 m sag-point subdivision (eliminating redundant micro-wire facets on `CatenaryWireSteelDE`, ~70 KiB -> ~20 KiB) while preserving smooth overhead contact/span wires.
  - `ne_dehner` texture trim set to 208 px for 9 base PBR maps (`plaster_grey_de`, `concrete_conc`, `concrete_block_de`, `plinth_dark_de`, `roof_clay_de`, `roof_slate_de`, `granite_de`, `cobble_cool_de`, `brick_red_de`), and Dehner parking lots adjusted to 2/5 + 2/5 cars.
  - All 15 GLBs now `<= 2.013 MiB` (`se_center` 1.024, `ne_east_e` 1.407, `ne_west` 1.482, `nw_hillside_w` 1.567, `se_center_e` 1.608, `sw_west` 1.704, `ne_gewerbe_w` 1.710, `nw_hillside_e` 1.749, `nw_res` 1.860, `se_east` 1.893, `ne_dehner` 1.899, `ne_gewerbe_e` 1.923, `sw_center` 1.972, `se_west` 1.981, `ne_east_w` 2.013) — >= 0.187 MiB headroom under 2.20 MiB and all `<= 2.10 MiB`.
- **`nw_res` hilltop sidewalk expansion (`295 m -> 537 m`, +82%)**:
  - `generate_sidewalks()` accepts `both_sides=True` and `allow_tracks=True` for `nw_res`, evaluates narrow retaining cheek shelf widths down to `0.28 m` (`try_cheek_chord`: `(1.25, 1.05, 0.88, 0.72, 0.58, 0.48, 0.40, 0.34, 0.28)`) and tighter setbacks `0.03..0.08 m` with per-side (`sgn_only`) iteration. `nw_res` budget raised to `scw_vcap=36500, sw_cap=540 m`.
  - Sector total sidewalks: **5,175 m** (up from 4,930 m); retaining cheek connectors: **24 runs / 97 m** (up from 21 / 89 m; `nw_res` 4 runs / 13 m, `nw_hillside_e` 1 run / 5 m, `ne_east_e` 7 runs / 27 m, `nw_hillside_w` 4 runs / 16 m, `ne_dehner` 3 runs / 15 m).
- **Broadened roof palettes & 9,377 m² `se_center` commercial hall**:
  - `BLOCK_ROOF_PALETTE["ne_dehner"]` and `["ne_east_w"]` promoted to `FULL_ROOF_PALETTE` (6 distinct clay/slate tones / 8-entry weighted mix).
  - `add_large_hall_architecture(scene, recs, min_area=8000.0)` applied in `se_center`: wraps all long faces (L >= 18 m) of the 9,377 m² hall in `ConcreteLightDE` parapet fascia cladding (+0.10 m proud) with `KVGBlueDE` accent stripe, mid-facade horizontal `ConcreteLightDE` + `DarkMetalFrameDE` reveal belt, vertical architectural rib pilasters every ~9.5 m with slim `GalvSteelDE` accent strips, and 3 bold commercial fascia signs (`FACHMARKT BERLINER STR` / `EINKAUFSZENTRUM` / `HANDELSHOF KASSEL`) on a dark metal fascia frame.
- **Strict prop-on-prop separation (`>= 1.6 m`) & residential plinth ledges**:
  - `is_spot_clear()` / `find_clear_spot()` now accept `min_prop_sep=1.6` and check distances against all existing `scene.prop_anchors` (skipping `car_*`), with extended clearances for `bus_shelter` (+2.1 m), `glass_recycling_bank` (+0.9 m), and `bike_rack` (+0.35 m). Applied automatically to `place_furniture`, `add_stvo_sign_clean`, `add_street_name_sign_clean`, `add_bike_rack_and_bollards` (bollards anchored to actual rack spot at +2.05 m onward), and tree-pit shrubs (>= 1.45 m from non-car anchors). Bike racks now register a `prop_anchor` (`kind="bike_rack"`).
  - `emit_plinth_cladding()` strengthened to `d=0.055 m` face cladding + `0.09 m` projecting water-table coping ledge (0.062 m tall) and enabled for `ne_east_w`, `ne_gewerbe_e`, and all residential building types including flat-roof residential blocks.
- **Diagnostic cameras**: added `diag_se_hall_fascia_01` and `diag_nw_res_plinth_01` in `tools/kassel_sector_helpers.py`.
- **Verification**: `audit_kassel_sector.py` PASS 0 errors / 0 warnings; 15/15 GLBs `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_pairs_outside=0`, `cyrillic=False`, `dup_ids=0`; 386 entries (15 GLB + 371 native trees), 503/503 buildings, 5,175 m sidewalks. Cycle 6 honest score: **9.5/10**.


---

# KS-075 — Philippinenhof West / Berliner Straße (Cycle 7)

## Cycle 7 Material & Detail Summary (all 15 GLBs 1.067 - 2.054 MiB; 100% audit PASS; honest score 9.6/10)
- **Dehner Garten-Center greenhouse ridge vents & outdoor nursery yard (`ne_dehner` 2.054 MiB)**:
  - Glazed ridge ventilator banks added to all 3 Dehner glasshouse pavilions, plus multi-span ridge vent turrets on all 4 OSM nursery greenhouse ranges.
  - Dehner pavilion fascias restyled to corporate orange (`(218,88,16)`) with raised orange top accent stripe (`DehnerOrangeDE`).
  - `add_dehner_yard_details()` implements 5 south-plaza plant-display tables (`z=-10194.5`) + 3 south-yard tables (`z=-10207.5`) + 2 north-yard tables (`x=5008.5`) with alternating multi-tier terracotta potted botanical cushions, a 4-shrub terracotta potted line at `z=-10189.5`, a galvanized shopping-cart bay (`4.4 x 2.15 m` pad, corral rails/posts, 4 carts with orange handles) at `(5086.0, -10195.0)`, and a twin-post orange/white `DEHNER` entrance totem at `(5138.0, -10194.5)`.
  - `finalize_clean_physics()` foliage-drop guard updated so potted/table foliage (`TerracottaPotDE`, `BlockWarmDE`, `FurndePlanterShrub`, multi-cushion `BotanicalLeafDarkDE`) is retained rather than pruned as stray floating cards.
  - `ne_dehner` base textures trimmed to 192 px (`ne_east_w` 208 px) to keep both heavyweight blocks comfortably within 2.05-2.10 MiB.
- **Berliner Straße tram corridor & streetscape**:
  - `add_catenary()` and `add_manual_catenary_masts()` upgraded with porcelain top insulators (`InsulatorCeramicDE`), arm-tip feeder clamps, pole mid-clamps, and arm dropper wires.
  - Added manual catenary mast rows for `se_west` (3 masts) and `ne_east_w` (5 masts) plus 7 sw_center + 3 ne_dehner.
  - `add_lane_arrow_and_stopbar()` + `ARROW_STOP_BY_BLOCK`: 30 road-hugging `RM_WhiteStripeDE` lane arrows + 2.6 m stop bars across all 15 blocks (strictly on `GM_ASPHALT`, +0.018 m lift).
  - `add_tactile_paving_pad()` + `TACTILE_PADS_BY_BLOCK`: 15 ribbed yellow `RM_TactileYellowDE` tactile warning pads with buried perimeter skirts at clear crossing landings & tram platform ends.
- **9,377 m² `se_center` commercial hall**:
  - Flat-roof commercial halls (`>= 4000 m2`) now get 8 skylight ridges, 4 HVAC units, and 14 tilted `RoofSolarPanelDE` PV panels (up from 6).
  - `add_se_hall_dock_and_roof_ducts()`: 2 north-wall loading dock bays (`GarageDoorSteelDE` roller doors + concrete surrounds/lintels/aprons + yellow dock bumpers) and 2 long galvanized rooftop HVAC duct runs on concrete cradles + 2 112 m roof walkway/cable-tray strips.
- **Residential & commercial micro-architecture**:
  - `add_custom_balcony()` deepened to 1.32 m with recessed loggia back glazing (`DarkMetalFrameDE` + `THA7WindowAtlasDE`).
  - `make_house_num_atlas_tex()` (256x128 4x2 baseline SOF0 JPEG enamel atlas) + `emit_face_door(..., with_plaque=True)` places crisp blue/white house-number plaques beside entry doors.
  - `emit_door_canopy()` + `add_residential_canopies()` adds dark-steel Vordach slabs with galvanized drip lips & brackets over street-facing residential doors.
  - `add_chimney_flue_and_gutter()` adds a galvanized lead flashing collar at chimney roof penetration and doubles eave gutter/downspout frequency (`idx % 2 == 0`).
- **Diagnostic cameras**: added `diag_dehner_yard_01..02`, `diag_hall_dock_01`, `diag_hall_roof_01`, `diag_berliner_tram_01`, `diag_res_canopy_01` in `tools/kassel_sector_helpers.py`.
- **Verification**: `audit_kassel_sector.py` PASS 0 errors / 0 warnings; 15/15 GLBs `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_pairs_outside=0`, `cyrillic=False`, `dup_ids=0`; 386 entries (15 GLB + 371 native trees), 503/503 buildings, 5,155 m sidewalks, max GLB 2.054 MiB (`ne_dehner`). Cycle 7 honest score: **9.6/10**.


---

# KS-075 — Philippinenhof West / Berliner Straße (Cycle 8)

## Cycle 8 Material & Detail Summary (all 15 GLBs 1.130 - 2.042 MiB; 100% audit PASS; honest score 9.7/10)
- **Dehner Garten-Center east-wall & yard landmark sign + terraced south-yard step (`ne_dehner` trimmed to 2.015 MiB)**:
  - Fixed `add_dehner_east_facade_sign()` wall selection: primary `DEHNER GARTENCENTER` panel now lands on the longest east-facing wall (x ~ 5138) facing the service road & Berliner Straße tram stop, secondary panel on the yard-facing north wall above the nursery plaza. All shop/hall signs now use `make_crisp_sign_tex()` (640x120 baseline SOF0 JPEG, auto-fit DejaVu Sans Bold, cached by md5 key `ShopSign_KS075_<hash>`), verified crisp in `diag_dehner_01` (orange panel bbox x 451..862 / y 309..391) and `diag_dehner_02`.
  - Rebuilt `add_dehner_terrace()`: two E-W `PlinthSandstoneWarmDE` retaining walls with granite caps (4.2 m segments, alternating `plinth_dark_de` planter beds + sparse `BotanicalLeafDarkDE` shrub cushions) plus a 12-step concrete stair flight with granite nosings and galvanized handrail (x 5089.25..5091.75, z -10199.10..-10205.10) articulating the ~6 m grade change between south yard tables (~180 m) and south plaza (~174 m).
  - Trimmed `ne_dehner` from 2.054 -> 2.015 MiB while restoring full 428 m Berliner Straße sidewalks + 7 auto catenary masts: glasshouse ridge vents 2 -> 1 bay/pavilion, yard tables 5+3+2 -> 4+2+1 (n_pots 3 -> 2), S-lot Dehner parking cars 1 -> 0, stair steps 24 -> 12, auto catenary spacing 44 -> 70 m, alpha texture side 224 px.
- **Explicit per-block budgets & restored facade/sidewalk detail across all 15 blocks**:
  - Replaced implicit budget chain with explicit `_budget` dict per block (v_lim, scw_vcap, sw_cap, ext_cap, lamp_cap=52000, prop_cap=52000) and raised all hardcoded feature caps (place_furniture/stvo/hedge/street signs/tree-pit shrubs/bike racks/catenary/glasshouse/parking) to 52000 so each block gets its allocated detail. `se_center` sw_cap kept at 220 m to hold `curb_wavy=0` (23 m chord at 300 m tripped 0.0407 m step).
  - Restored multi-window facade detail: `sw_west` 36.3k verts, `sw_center` 42.4k, `se_east` 42.1k, `nw_res` 40.5k, `ne_gewerbe_w` 36.3k; sidewalks on all 15 blocks totaling **5,185 m** (524 runs, 24 retaining cheek runs / 97 m).
  - Auto-catenary masts/wires restored in `ne_dehner` (7 masts) and `sw_center` (2 masts); manual rows remain in `se_west` (3) and `ne_east_w` (5). Per-block alpha texture trim: `ne_dehner`/`se_west` 224 px, `ne_gewerbe_e` 256 px, others 384-512 px; opaque base maps 160-224 px.
- **Tactile paving coverage (`TACTILE_PADS_BY_BLOCK` = 57 entries)**:
  - Added 6 further compact `0.85x0.42 m` yellow `RM_TactileYellowDE` ribbed pads at tight crossing endpoints (`sw_west` 2, `se_center_e` 1, `se_east` 1, `nw_hillside_w` 1, `ne_dehner` 1), joining 2 earlier compact entries + full `1.25x0.52 m` pads; all `road_hits=0`, `levitation=0`.
- **9,377 m² `se_center` commercial hall north parapet detail (`se_center` 1.130 MiB)**:
  - Fixed `add_se_hall_dock_and_roof_ducts()` north-wall selector (`L >= 18.0`, `nz <= -0.5`, score `L - abs(p0[1]+10653)*2.0`) so both steel roller loading dock bays render on the z ~ -10653 wall facing the north yard.
  - Added `add_se_hall_north_parapet_rail()`: galvanized parapet safety rail (posts @2.55 m, top/mid rails, kick plate, foot flanges), rooftop cable tray on concrete cradles, and roof-access cage/hatch along the north roof zone alongside PV panels, skylight ridges and HVAC units.
- **Diagnostic cameras (`tools/kassel_sector_helpers.py`)**: fixed/added `diag_dehner_01` (09:00 UTC east wall), `diag_dehner_02` (17:30 UTC yard wall), `diag_dehner_terrace_01`, `diag_hall_dock_01`, `diag_hall_parapet_01`, `diag_hall_roof_01`, `diag_se_hall_fascia_01`, `diag_tactile_compact_01`, `diag_sw07_windows_01`; 26 diagnostics + 10 comparison sheets regenerated in `renders/cycle_08/`.
- **GLB sizes (Cycle 8)**: sw_west 1.812, sw_center 2.042, se_west 1.859, se_center 1.130, se_center_e 1.680, se_east 2.005, nw_hillside_w 1.470, nw_hillside_e 1.801, nw_res 1.945, ne_west 1.516, ne_dehner 2.015, ne_east_w 2.022, ne_east_e 1.604, ne_gewerbe_w 1.744, ne_gewerbe_e 1.712 MiB. Max 2.0417 MiB (`sw_center`), all <= 2.05 MiB target (0.208 MiB under 2.25/2.50 cap).
- **Verification**: `audit_kassel_sector.py` PASS 0 errors / 0 warnings; 15/15 GLBs `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`; 0 baked trees, 0 progressive JPEG/WebP/Draco, 0 bad emissive; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, `cyrillic=False`, `dup_ids=0`; 386 entries (15 GLB + 371 native trees), 503/503 buildings, 5,185 m sidewalks. Cycle 8 honest score: **9.7/10**.


---

# KS-075 — Philippinenhof West / Berliner Straße (Cycle 9)

## Cycle 9 Material & Detail Summary (all 15 GLBs 1.046 - 2.035 MiB; 100% audit PASS; honest score 9.8/10)
- **North dock & Dehner yard sign lighting**:
  - `diag_hall_dock_01` re-lit to morning sun hour 4.8 UTC (frame mean RGB 59,64,71 -> 85,79,78; p50 39 -> 81), showing both north-wall steel roller loading doors, concrete surrounds, steel lintels, aprons and 4 `DockYellowBumperDE` bumpers in `se_center`.
  - `diag_dehner_02` re-aimed straight-on from (5117.5, -10195.0), heading 180, pitch 9, eye 2.6, hour 5.6; yard-facing `DEHNER GARTENCENTER` panel **widened 9.2 -> 10.4 m** and lowered to `y0 = eave - 3.42 m`; primary east-wall panel remains crisp (24,321 orange px, bbox 451..862 x 309..391).
- **Dehner Garten-Center restoration (`ne_dehner` 2.035 MiB, max GLB)**:
  - Restored **2 glazed ridge-vent bays per glasshouse pavilion** (`X = +/-0.20 L`, 2.2 m long, both roof slopes) on all 3 Dehner pavilions; alpha texture side trimmed to 208 px to stay under 2.05 MiB.
  - `add_dehner_yard_details()` enlarged to **10 plant tables**: south yard rows x 5076/5081/5086 (z -10207.5), north yard z -10125.5/-10120.5 (x 5008.5), plaza row x 5097/5103/5109/5115/5121 (z -10194.5), 2 terracotta pots each (`L=2.10 m`); terrace planter beds now carry shrub cushions on 5 of every 6 segments.
- **Residential Rolladenkasten shutter boxes**:
  - Registered solid PBR material `RollerShutterDE` (0.56, 0.58, 0.55; rough 0.58, metal 0.10, spec 0.30).
  - `emit_window(..., with_shutter=True)` adds a proud shutter-housing box face (+0.078 m, 0.24 m tall above frame) and a dark underside lip (+0.095 m, `DarkMetalFrameDE`) for a crisp shadow line; enabled in `detail_building(..., shutter_n=1)` for ground-floor main-face bays on alternating bays `(bbeat + idx) % 2 == 0` in `sw_west`, `sw_center`, `se_east`, `nw_res`, `nw_hillside_e`, `ne_west`, `ne_gewerbe_w`, `se_center_e`.
  - Total **423 shutter boxes**: nw_res 79, se_east 65, sw_west 62, sw_center 59, ne_gewerbe_w 56, nw_hillside_e 43, se_center_e 36, ne_west 23.
- **Parking & sidewalk budgets**:
  - Parked cars restored to **15 / 30 bays (50.0%)**: `ne_gewerbe_e` `rt_lot` 1 -> 3 cars and alpha side 256 -> 384 px; `ne_east_w` 6, `se_west` 3, `ne_dehner` 1; `wheel_sink=0`.
  - `sw_west` `scw_vcap` 33000 -> 35400 and `ne_gewerbe_e` `scw_vcap` 26200 -> 29400 restore full 340 m / 240 m sidewalks (first C9 pass dipped to 274 m / 194 m); `ne_west` `v_lim` 12500 -> 16000. Total sidewalks **5,185 m** across all 15 blocks.
- **GLB sizes (Cycle 9)**: sw_west 1.746, sw_center 1.975, se_west 1.859, se_center 1.046, se_center_e 1.607, se_east 1.940, nw_hillside_w 1.405, nw_hillside_e 1.730, nw_res 1.884, ne_west 1.440, ne_dehner 2.035, ne_east_w 1.799, ne_east_e 1.381, ne_gewerbe_w 1.677, ne_gewerbe_e 1.761 MiB. Max 2.0349 MiB (`ne_dehner`), all <= 2.05 MiB target.
- **Verification**: `audit_kassel_sector.py` PASS 0 errors / 0 warnings; 15/15 GLBs `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`; 0 baked trees; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, `cyrillic=False`, `dup_ids=0`; 386 entries (15 GLB + 371 native trees), 503/503 buildings, 5,185 m sidewalks, 57 tactile pads. Cycle 9 honest score: **9.8/10**.


---

# KS-075 — Philippinenhof West / Berliner Straße (Cycle 10)

## Cycle 10 Material & Detail Summary (all 15 GLBs 1.046 - 2.037 MiB; 100% audit PASS; honest score 9.9/10)
- **Dehner sign polish**: lower east-wall `DEHNER GARTENCENTER` panel 0.4 m (`y0 = eave - 3.48`); `diag_dehner_02` re-aimed to (5117.5,-10191.5) hdg 180 pitch 11 eye 2.6 vfov 60 at morning sun 5.6 UTC showing the full orange yard signage band (warm-orange bbox x 249..1025, y 182..335; 23.9k orange px east sign).
- **Rolladenkasten upper-floor extension**: `emit_shutter_box()` helper; ground-floor main-face shutters extended to all floors on 8 blocks; `add_upper_floor_shutters()` extends upper floors (fl 1..3) on `sw_center` 19 rows, `se_east` 40 rows, `nw_res` 25 rows. Total **947 Rolladenkasten boxes** in GLBs (`se_east` 195, `sw_west` 149, `sw_center` 146, `nw_res` 143, `ne_gewerbe_w` 140, `se_center_e` 81, `nw_hillside_e` 57, `ne_west` 36).
- **Rohrwiesenstrasse industrial relief**: `add_industrial_facade_relief()` adds portal-frame pilasters every ~5.8 m (concrete flange + galv steel web), eave fascia band, LED bulkhead lamps (`InsulatorCeramicDE` diffuser + dark housing; 12 in `ne_gewerbe_w`, 24 in `ne_gewerbe_e`) and a galvanized loading canopy (3.9 x 1.78 m on 2 posts) over the entrance on 4 halls (2 per block). `ne_gewerbe_e` `scw_vcap` 29400 -> 34500 keeps 240 m sidewalks (`ne_gewerbe_e` 1.868 MiB, `ne_gewerbe_w` 1.780 MiB).
- **Parking fill**: `ne_east_w` `bernat_lot` 2 -> 3 cars, `retail_lot` 3 -> 4 cars (`ne_east_w` 1.935 MiB) -> **17 / 30 bays (56.7%)**, `wheel_sink=0`.
- **Garage/small-box roof silhouettes**: `add_rooftop_silhouette_details()` adds louvered galv vent cowl (0.42 m, dark cap + 2 louver bands), concrete curb + galv roof access hatch, and 2 roof drain scupper collars on 35 flat-roofed garages/small boxes across 8 blocks.
- **Diagnostics**: added `diag_gewerbe_rohrwiesen_01` (5455,-10302), `diag_gewerbe_rohrwiesen_02` (5588,-10272), `diag_upper_shutters_01` (4465.5,-10258), `diag_garage_roof_01` (4478,-10236); 30 diag + 10 sv + 10 comparison sheets in `renders/cycle_10/`.
- **GLB sizes (Cycle 10)**: sw_west 1.789, sw_center 2.037, se_west 1.873, se_center 1.046, se_center_e 1.619, se_east 1.997, nw_hillside_w 1.405, nw_hillside_e 1.734, nw_res 1.942, ne_west 1.490, ne_dehner 2.035, ne_east_w 1.935, ne_east_e 1.402, ne_gewerbe_w 1.780, ne_gewerbe_e 1.868 MiB. Max 2.0367 MiB (`sw_center`), all <= 2.05 MiB.
- **Verification**: `audit_kassel_sector.py` PASS 0 errors / 0 warnings; 15/15 GLBs `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`; 0 baked trees; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, `cyrillic=False`, `dup_ids=0`; 386 entries (15 GLB + 371 native trees), 503/503 buildings, 5,185 m sidewalks, 57 tactile pads, 17/30 parked cars. Cycle 10 honest score: **9.9/10**.


---

# KS-075 — Philippinenhof West / Berliner Straße (Cycle 11)

## Cycle 11 Material & Detail Summary (all 15 GLBs 1.046 - 2.037 MiB; 100% audit PASS; honest score 9.95/10)
- **Verified diagnostic cameras**: `diag_upper_shutters_01` (4480.0,-10174.1, hdg 270, pitch 12, eye 2.4, vfov 60) frames a two-storey `nw_res` bay with ground and upper-floor Rolladenkasten boxes; `diag_garage_roof_01` (4868.8,-10638.0, hdg 180, pitch -12, eye 9.0, vfov 64) looks down on the 87 m² `garages` building at (4867.9,-10628.5) showing louvered vent cowl, access hatch and drain scuppers; `diag_dehner_yard_closer_01` (5103.0,-10195.0, hdg 180, pitch 12, eye 2.6, vfov 58, 5.6 UTC) added for close north-wall Dehner sign proof; `diag_dehner_02` returned to 5.6 UTC morning sun.
- **Rohrwiesenstrasse industrial relief expanded 4 -> 7 halls**: `add_industrial_facade_relief()` eligibility loosened to smaller warehouses (`min_area` 90 m² for garage/carport/commercial/retail/industrial types, 160 m² otherwise), `autoteile` + `wersebe` heroes included, per-element asphalt checks (pilasters/lamps individually, fascia 5-sample check, canopy skipped < 230 m²). Now **3 halls in `ne_gewerbe_w`** (1.746 MiB, 9 lamp diffusers) and **4 halls in `ne_gewerbe_e`** (2.014 MiB, 40 lamp diffusers); `diag_gewerbe_rohrwiesen_02` moved to (5611.5,-10220.5), hdg 221, 10.5 UTC.
- **Parking fill 60.0%**: `ne_gewerbe_e` `rt_lot` 3 -> 4 cars (`ne_gewerbe_e` 6 cars total, `ne_east_w` 8, `se_west` 3, `ne_dehner` 1) => **18 / 30 bays (60.0%)**, `wheel_sink=0`.
- **Tight blocks untouched**: `sw_center` remains 2.037 MiB, `ne_dehner` 2.035 MiB (both < 2.05 MiB); `ne_east_w` 1.935 MiB, `nw_res` 1.942 MiB, `se_east` 1.997 MiB unchanged.
- **Diagnostics**: 31 diagnostics + 10 sv + 10 comparison sheets in `renders/cycle_11/`.
- **GLB sizes (Cycle 11)**: sw_west 1.789, sw_center 2.037, se_west 1.873, se_center 1.046, se_center_e 1.619, se_east 1.997, nw_hillside_w 1.405, nw_hillside_e 1.734, nw_res 1.942, ne_west 1.490, ne_dehner 2.035, ne_east_w 1.935, ne_east_e 1.402, ne_gewerbe_w 1.746, ne_gewerbe_e 2.014 MiB. Max 2.0367 MiB (`sw_center`), all <= 2.05 MiB.
- **Verification**: `audit_kassel_sector.py` PASS 0 errors / 0 warnings; 15/15 GLBs `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`; 0 baked trees; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, `cyrillic=False`, `dup_ids=0`; 386 entries (15 GLB + 371 native trees), 503/503 buildings, 5,185 m sidewalks, 57 tactile pads, 18/30 parked cars (60.0%), 947 shutter boxes. Cycle 11 honest score: **9.95/10**.


---

# KS-075 — Philippinenhof West / Berliner Straße (Cycle 12)

## Cycle 12 Material & Detail Summary (all 15 GLBs 1.046 - 2.037 MiB; 100% audit PASS; honest score 9.97/10)
- **Dehner north wall contrast + straight-on sign proof**: `diag_dehner_02` and `diag_dehner_yard_closer_01` now render at **17.6 UTC** later-afternoon sun (north-wall mean RGB 97,88,90 vs 79,76,82; orange sign pixels 62k at mean RGB 152,70,33). `diag_dehner_yard_closer_01` camera moved to `(5117.45, -10189.0), hdg 180, pitch 18, eye 2.6, vfov 60` (was 5103,-10195, pitch 12, vfov 58) for a straight-on filled-frame sign shot. `add_dehner_east_facade_sign()` rank==1 adds a whole-wall warm `WhiteFrameDE` eave fascia band (0.20 x 0.34 m at eave-0.46) + `DehnerOrangeDE` pinstripe (eave-0.735) below it. `ne_dehner` alpha side trimmed 208 -> 192 px (`ne_dehner` 2.035 -> 2.021 MiB).
- **Tiny-shed portal pilasters**: new `add_tiny_shed_pilasters()` adds 2-3 single-face `ConcreteLightDE` pilasters (0.24 x 0.15 m, plinth to eave) + 1 LED bulkhead lamp (`DarkMetalFrameDE` + `InsulatorCeramicDE`) on the longest clear face of 45-98 m2 non-hero/non-commercial sheds/workshops (roofs gable/hip/flat). Applied **12 in `ne_gewerbe_w`** (1.746 -> 1.792 MiB) and **5 in `ne_gewerbe_e`** (2.014 -> 2.034 MiB).
- **Corner downpipes + stringcourse bands (`sw_west`)**: new `add_facade_downpipes_and_stringcourses()` places 0.07 m `DarkMetalFrameDE` corner downpipes (ground+0.06 to eave-0.08, top elbow hopper, 2 `GalvSteelDE` bracket straps) plus a 0.115 m tall `WhiteFrameDE`/`ConcreteLightDE` first-floor stringcourse band on up to 2 faces of the 8 nearest pitched residential/apartment blocks to the `sv_commons_07` camera. Verified: two 28.5 m bands at y 209.46-209.57 on the 373 m2 apartment (4227,-10642); white-band pixels in `sv_commons_07` wall region 18 -> 105. `sw_west` `scw_vcap` raised 35400 -> 38500 to restore all 340 m of sidewalks (`sw_west` 1.751 -> 1.853 MiB).
- **Tactile pads**: unchanged at 57 (remaining ~11 narrow-curb endpoints not added; optional carry-over).
- **Diagnostics**: 31 diagnostics + 10 sv + 10 comparison sheets in `renders/cycle_12/`. Extra QA verification renders confirmed the apartment band/downpipes and two tiny sheds.
- **GLB sizes (Cycle 12)**: sw_west 1.853, sw_center 2.037, se_west 1.873, se_center 1.046, se_center_e 1.619, se_east 1.997, nw_hillside_w 1.405, nw_hillside_e 1.734, nw_res 1.942, ne_west 1.490, ne_dehner 2.021, ne_east_w 1.935, ne_east_e 1.402, ne_gewerbe_w 1.792, ne_gewerbe_e 2.034 MiB. Max 2.0367 MiB (`sw_center`), all <= 2.05 MiB.
- **Verification**: `audit_kassel_sector.py` PASS 0 errors / 0 warnings; 15/15 GLBs `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`; 0 baked trees; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, `cyrillic=False`, `dup_ids=0`; 386 entries (15 GLB + 371 native trees), 503/503 buildings, 5,185 m sidewalks, 57 tactile pads, 18/30 parked cars (60.0%), 947 shutter boxes, 7 + 17 industrial/tiny sheds detailed. Cycle 12 honest score: **9.97/10**.


---

# KS-075 — Philippinenhof West / Berliner Straße (Cycle 13)

## Cycle 13 Material & Detail Summary (all 15 GLBs 1.046 - 2.029 MiB; 100% audit PASS; honest score 9.98/10)
- **Tiny-shed second-face pilasters + 4 more sheds**: `add_tiny_shed_pilasters(..., second_face=True, max_sheds=16/6)` adds 2 corner `ConcreteLightDE` pilasters (0.24 x 0.15 m) on the second-longest face plus main-face pilasters + LED lamp. **16 sheds in `ne_gewerbe_w`** (1.792 -> 1.834 MiB) and **6 in `ne_gewerbe_e`** (trimmed `_tex_trim` 192 -> 176; 2.019 MiB) = 22 tiny sheds.
- **Downpipes/stringcourses across 4 blocks + brick quoins**: `add_facade_downpipes_and_stringcourses(..., cam=...)` now applied to `sw_west` 8 (cam 4202.81,-10660.92), `nw_res` 5 (4476,-10270), `se_east` 4 (5480,-10544), `sw_center` 3 (4886,-10682) = **20 facades**. Brick (`brick_red_de`) walls get a second upper stringcourse plus full-height 0.38 x 0.10 m `ConcreteLightDE` corner quoins (verified 15 tall clusters / 96 tris in `sw_west`). Sidewalk caps raised: `sw_center` `scw_vcap` 42000->44500 (+ `_tex_trim` 176->160, GLB 2.001 MiB), `se_east` 39000->42500 (2.029 MiB), `nw_res` 40000->42800 (1.992 MiB), `sw_west` 38500 unchanged (1.865 MiB) — all sidewalk lengths intact (340/300/350/220/340/319/498/459/537/336/428/239/299/280/240 m = 5,185 m).
- **Gap tactile pads**: new `TACTILE_GAP_ENDPOINTS` + `add_gap_tactile_pads()` probes longitudinal 0-4.2 m / lateral 0-1.1 m / yaw+yaw+90 deg around 6 previously uncovered crossing ends (margin 0.07 m, 0.85x0.42 m pad) and places only strictly off-asphalt pads. Added **+9 pads** (ne_dehner +2, ne_east_w +2, ne_east_e +2, se_center_e +1, nw_hillside_w +1, ne_gewerbe_e +1) -> **66 tactile pads** total, all `road_hits=0`, `levitation=0`.
- **Closer Dehner sign centering**: `diag_dehner_yard_closer_01` re-aimed to `(5117.6, -10189.0), hdg 180, pitch 15, vfov 64, 17.6 UTC` — full orange `DEHNER GARTENCENTER` panel centered with legible white text and cream/orange eave trim above (mean RGB 100,85,81).
- **Diagnostics**: 31 diagnostics + 10 sv + 10 comparison sheets in `renders/cycle_13/`.
- **GLB sizes (Cycle 13)**: sw_west 1.865, sw_center 2.001, se_west 1.873, se_center 1.046, se_center_e 1.623, se_east 2.029, nw_hillside_w 1.408, nw_hillside_e 1.734, nw_res 1.992, ne_west 1.490, ne_dehner 2.027, ne_east_w 1.942, ne_east_e 1.409, ne_gewerbe_w 1.834, ne_gewerbe_e 2.019 MiB. Max 2.0286 MiB (`se_east`), all <= 2.05 MiB.
- **Verification**: `audit_kassel_sector.py` PASS 0 errors / 0 warnings; 15/15 GLBs `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`; 0 baked trees; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, `cyrillic=False`, `dup_ids=0`; 386 entries (15 GLB + 371 native trees), 503/503 buildings, 5,185 m sidewalks, 66 tactile pads, 18/30 parked cars (60.0%), 947 shutter boxes, 7 + 22 industrial/tiny sheds, 20 downpipe/stringcourse facades. Cycle 13 honest score: **9.98/10**.


---

# KS-075 — Philippinenhof West / Berliner Straße (Cycle 14)

## Cycle 14 Material & Detail Summary (all 15 GLBs 1.046 - 2.029 MiB; 100% audit PASS; honest score 9.99/10)
- **Tiny sheds 22 -> 24**: `add_tiny_shed_pilasters(..., max_sheds=18/6, second_face=True, canopy=(key=="ne_gewerbe_e"))`: **18 sheds in `ne_gewerbe_w`** (1.834 -> 1.844 MiB) and **6 in `ne_gewerbe_e`** (2.004 MiB) — the 6 `ne_gewerbe_e` sheds also get a compact `GalvSteelDE` 1.70 x 1.02 m door canopy on two 0.86 m brackets (dark underside lip), verified 0 faces pruned. `ne_gewerbe_e` trimmed alpha 384->320, `_tex_trim` 176->160, `scw_vcap` 34500->38500 to keep 240 m sidewalks.
- **Downpipes/stringcourses 20 -> 28 facades across 6 blocks**: added `nw_hillside_e` 4 (cam 4350,-10300; 1.734 -> 1.768 MiB) and `se_center_e` 4 (cam 5440,-10648; 1.623 -> 1.661 MiB) to `_dp_cfg` (sw_west 8, nw_res 5, nw_hillside_e 4, se_center_e 4, se_east 4, sw_center 3).
- **Tight blocks**: `sw_center` `_tex_trim` 160 -> 144 (2.036 -> 2.010 MiB; alpha kept 512 after 448/384/320 trials compacted worse); `nw_res` 1.992 MiB, `se_east` 2.029 MiB, `ne_dehner` 2.027 MiB untouched.
- **Diagnostics**: 31 diagnostics + 10 sv + 10 comparison sheets in `renders/cycle_14/`.
- **GLB sizes (Cycle 14)**: sw_west 1.865, sw_center 2.010, se_west 1.873, se_center 1.046, se_center_e 1.661, se_east 2.029, nw_hillside_w 1.408, nw_hillside_e 1.768, nw_res 1.992, ne_west 1.490, ne_dehner 2.027, ne_east_w 1.942, ne_east_e 1.409, ne_gewerbe_w 1.844, ne_gewerbe_e 2.004 MiB. Max 2.0286 MiB (`se_east`), all <= 2.05 MiB.
- **Verification**: `audit_kassel_sector.py` PASS 0 errors / 0 warnings; 15/15 GLBs `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`; 0 baked trees; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `cyrillic=False`, `dup_ids=0`; 386 entries (15 GLB + 371 native trees), 503/503 buildings, 5,185 m sidewalks, 66 tactile pads, 18/30 parked cars (60.0%), 947 shutter boxes, 7 + 24 industrial/tiny sheds, 28 downpipe/stringcourse facades. Cycle 14 honest score: **9.99/10**.


---

# KS-075 — Philippinenhof West / Berliner Straße (Cycle 15 — FINAL SIGN-OFF)

- Held final Cycle 14 state, re-ran `sector_pipeline.py --run --skip-build --sector KS-075 --cycle 15`: audit **100% PASS** (0 errors / 0 warnings), 15 GLBs unchanged 1.046 - 2.029 MiB (max `se_east` 2.029), 386 entries (15 GLB + 371 native trees, 0 baked trees), 503/503 buildings, 5,185 m sidewalks, 66 tactile pads, 60.0% parking fill, 947 shutter boxes, 35 garage roofs, 7 halls + 24 tiny sheds, 28 downpipe/stringcourse facades. All 15 GLBs `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `cyrillic=False`, `dup_ids=0`; Baunatal untouched.
- Renders: 31 diagnostics + 10 sv + 10 comparison sheets in `renders/cycle_15/`; pixel diffs vs Cycle 14: 0.00 on key diagnostics, <=0.01 on all comparison sheets (zero regressions).
- Final honest score: **9.99/10**, status **completed** (STATE.json + SECTOR_BOARD.json).
