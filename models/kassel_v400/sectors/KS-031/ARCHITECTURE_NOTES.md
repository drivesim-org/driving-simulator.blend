# KS-031 — Wehlheiden Zentrum / Schönfelder Straße (Tier 2)

## Spatial Structure & Ground Truth
- **BBox**: `[3500, 4450] × [-6400, -5850]` (950m × 550m), terrain ~177m (164–190m), 605 OSM/LoD2 buildings (495 filtered candidates), 274 OSM streets, 4 FSB bus stop places.
- **Wehlheider Kirche / Neuapostolische Kirche Kassel-West** (`3526, -6369.5`, OSM `Building_DEHE06180000tlYE`): bespoke Gothic Revival church hero, nave 26×15.5 m, eave +9.6 m, ridge +16.2 m, tower +27.0 m, octagonal slate spire +38.6 m, copper finial + gold cross +3.55 m above spire. Dedicated builder `build_wehlheider_kirche`.
- **Named landmarks** (all bespoke multi-wing/multi-material): Lidl (`way/243512331`), Autohaus Hermann (`way/160540918`), Starke+Reichert (`way/814650112`), Aral (`way/703476092`), Esso (`way/160425031`), Friedhofsverwaltung (`Building_DEHE06180000tmzq`), Fröbelseminar schools (`way/182560933`, `way/163994386`), Landkreis Kassel (`Building_DEHE06180000tlOR`), Tapetenpassage (`way/160425040`), Kita Kohlestiftchen (`way/205764321`), Jung Spedition (`way/152027524`), Betz Grabmale (`way/163994567`), garage row (`way/182709398`).

## Cycle 2 Partition — 13 Strictly Disjoint Sub-Blocks (all ≤ 2.20 MiB, PASS)
| GLB | Rect [x0,x1]×[z0,z1] | Blds | Tris | Size MiB | Trees | Cars |
|---|---|---|---|---|---|---|
| ks031_kirche_sw | 3500–3715 × -6400–-6235 | 36 + church | 24774 | 2.120 | 12 | 2 |
| ks031_west_landkreis | 3500–3715 × -6235–-6060 | 37 | 19154 | 1.862 | 15 | 4 |
| ks031_west_nw | 3500–3715 × -6060–-5850 | 41 | 13844 | 1.936 | 12 | 4 |
| ks031_sw_lidl | 3715–3935 × -6400–-6235 | 40 | 16285 | 2.159 | 12 | 3 |
| ks031_west_autohaus | 3715–3935 × -6235–-6060 | 27 | 16024 | 2.163 | 15 | 3 |
| ks031_west_ne | 3715–3935 × -6060–-5850 | 51 | 17197 | 2.193 | 12 | 3 |
| ks031_mid_south | 3935–4200 × -6400–-6200 | 50 | 22378 | 1.912 | 12 | 3 |
| ks031_mid_center | 3935–4200 × -6200–-6025 | 27 | 14460 | 2.068 | 15 | 2 |
| ks031_mid_north_w | 3935–4065 × -6025–-5850 | 30 | 15307 | 2.043 | 15 | 4 |
| ks031_mid_north_e | 4065–4200 × -6025–-5850 | 45 | 13842 | 2.099 | 12 | 4 |
| ks031_center_se | 4200–4450 × -6400–-6280 | 40 | 20200 | 1.863 | 12 | 3 |
| ks031_center_mid | 4200–4450 × -6280–-6070 | 24 | 20346 | 1.876 | 15 | 3 |
| ks031_center_n | 4200–4450 × -6070–-5850 | 46 | 19709 | 1.775 | 12 | 4 |
Total: 495 buildings + bespoke church, 184 registered entries (13 GLBs + 171 native trees), 42 parked cars, 23 sidewalk runs (1412 m).

## Technical Notes (Cycle 2)
- **Footprint recovery (495/495)**: `clean_poly` (corner-preserving vertex decimation) → `clip_rect` to bbox → polygon-first `resolve_footprint`: 4-vert rect if `env_poly_clear(pts, pad=0.14, out=0.36/0.52)`; else OBB from `kbk.oriented_rect_from_poly` (uses `yaw_rad`!) if fill≥0.86 & aspect≤5 & clear; else kept poly ≤26 verts; else centroid shrink 0.97..0.83 on OBB or poly; looser fallback pad 0.10/out 0.20. `env_poly_clear` checks boundary samples (0.9 m), centroid, interior grid with `fa.pad`, and outward 0.36 m air-gap against exact `fa.has` (roof overhang 0.32 m). `collision_grid_clear` must use `meta["yaw_rad"]` (not `meta["yaw"]`), because `kbk` returns `yaw_rad`; relying on fallback 0.0 rad caused 1 road hit (`ks031_west_autohaus_garages`).
- **Fast exact asphalt lookup**: `FastAsphalt` builds a cell→tri index over `fsb.tris[tri_mats==0]` and replicates `has_asphalt` barycentric test (0 mismatches / 2000 probes, ~4.7× faster). `has_asphalt_pad` = exact + 8 offsets at `pad`.
- **Sidewalk/curb ribbons**: `build_sidewalk_plan` finds candidate edge polylines along 25 named streets: densify centerline 2 m, march lateral 0..18 m in 0.4 m steps to last asphalt station, offset +0.45/0.65/0.85 m, require entire 2.34 m band exact-asphalt-free and edge `pad(0.06)` clear. Runs clipped to block rect (margin 0.40), filtered against buildings with 1.0 m vertex spacing, validated by `validate_sidewalk_run` (emulates mapkit `smooth_road_edge_y(sigma=3.5,max_curv=0.015)` + audit 1 m-bin median step ≤0.0392 / curv ≤0.078; needs ≥8 bins). At emit time, `check_curb_profile_exact` re-checks the actual emitted `y_top` profile and rolls back the mesh faces if wavy (`[sw rollback]`). Emitted runs: 23, total 1412 m. WAVY-skipped long runs: Kohlenstrasse mid-south (184 m), Am Heimbach (92–96 m), Pettenkofer (37 m), Robert-Laugs (125 m), Sternberg (53 m), Anna-Seghers (27–95 m), Strindberg (34–62 m).
- **Trees**: 171 native tree entries (linden/oak/birch/conifer only — `broadleaf` GLB missing on disk). Street trees offset 3.35 m outside sidewalk edge; tree pits only when `pad(0.60)` & box clear (mapkit pit frames `BordsteinGranitDE` upward tris at ground+0.036 over asphalt would trip road_hits, and under trees inside building collision AABBs would be excluded as floating components). Scatter trees min sep 6.8 m; `_tree_pts` tracks same-scene tree spacing.
- **Parked cars**: `scan_car_spots` scans interior of each block rect (2.4 m grid, yaw 0/90) for exact-asphalt-free body envelope (+0.30 m), verify collision-grid clear (yaw+90 swapped by mapkit `add_parked_car`), `spread = max(max_ground at 7 samples) - footprint_min_ground_y(r=2.05) ≤ 0.078`. Results cached in `build/car_spots_cache.json` (avoids ~3 min scan). `add_car_safe` recomputes and passes `base_y_override=footprint_min_ground_y(r=2.05)` -> mapkit verify sink=0 and audit wheel_sink=0 + zero levitation. Cap per block 2–4 (42 total).
- **Custom StVO sign emitter** `add_sign_safe`: mapkit `add_stvo_sign` computes `gmin` with `footprint_min_ground_y(r=0.45)` but `anchor_y = ground_prop_safely(...)`; on steep spots `gmin` can be clamped to hgt while anchor is much higher → two 24-vert GalvSteel clamp components levitated 4.8–6.9 m (caught by audit). Our replacement uses identical pole/plate geometry but clamps sit at `plate_cz` (always within pole vertical extent → connected) and avoids `height` offsets relative to gmin.
- **Audit-gate lessons**:
  * `env_poly_clear` only checks building walls/plinth/roof overhang; door canopies (`emit_face_box` 0.72–0.80 m) and Esso canopy/pumps need explicit `face_envelope_free`/`pts_free` checks against `fa.has` (plinth_dark_de & plaster_cream_de road_hits at 4011.6,-6243.5 and 4230.3,-6257.8 in v4).
  * `add_sidewalk` profile `check_curb_profile_exact` must be applied post-emit because `guard_asphalt`/nudge can change edge points after our pre-validation (one `BordsteinGranitDE` curb_wavy at 0.377 m step in `ks031_west_nw` v4).
  * Balcony/shop awnings/roof dormers trust `collision_boxes` support chain in audit; roof boxes/skylights overlap building components.
- **Sign textures**: `make_shop_sign_tex(text,bg,fg)` caches `mk_ShopSign_*.jpg`; per-block image counts 36–53 (~0.5–1.3 MiB), compaction falls back to 512→384 px, JPEG q 84→62, keeping ≤2.20 MiB. If texture bloat appears, reuse texts across blocks / reduce unique landmarks texts per block.
- **Pipeline**: `python3 tools/sector_pipeline.py --sector KS-031 --cycle 2 --run --builder .../build_ks_031.py` → Blender build (drivesim-run) → audit --check-registered (100% PASS) → cameras → real C++ EGL render → comparison sheets. Total runtime ~9.5 min cold (first run builds car-spot cache ~3 min), ~4.5 min warm.

## Cycle 3 Targets
- Split WAVY sidewalk corridors into 12–20 m segments (target ≥2.8 km); cover Kohlenstrasse mid-south & Am Heimbach.
- Consider consolidating 13 blocks toward 4–6 GLBs while staying ≤2.20 MiB (trim sign textures / per-block cars).
- Dress Lidl/Autohaus/Aral/Starke+Reichert/Aral/Esso lots: painted bay RM decals, cart corrals, railings, EV chargers/price boards, loading dock bumpers.
- Enrich residential roofs/facades (hip/mansard variety, shutters, rear-courtyard detail) and churchyard perimeter wall/railing/lamps.
- Add junction traffic-light masts, parking meters, bike shelters; validate sidewalk/tree/car mutual non-overlap.

---

## Cycle 3 Partition — 10 Consolidated Strictly Disjoint Sub-Blocks (all ≤ 2.20 MiB, 100% PASS)
| GLB | Rect [x0,x1]×[z0,z1] | Blds | Tris | Size MiB | Trees | Cars | Sidewalks |
|---|---|---|---|---|---|---|---|
| ks031_west_south | 3500–3680 × -6400–-6160 | 39 + church | 27800 | 2.185 | 14 | 6 | 4 runs / 287 m |
| ks031_west_north | 3500–3680 × -6160–-5850 | 61 | 20496 | 1.681 | 11 | 8 | 2 runs / 97 m |
| ks031_autohaus | 3680–3860 × -6400–-6160 | 36 | 20146 | 1.685 | 13 | 11 (5 fc) | 7 runs / 303 m |
| ks031_west_ne | 3680–3860 × -6160–-5850 | 57 | 23266 | 1.696 | 11 | 6 | 6 runs / 385 m |
| ks031_lidl_south | 3860–4070 × -6400–-6160 | 44 | 26831 | 2.094 | 11 | 11 (4 fc) | 8 runs / 311 m |
| ks031_mid_center | 3860–4070 × -6160–-5850 | 70 | 27854 | 2.104 | 11 | 6 | 5 runs / 383 m |
| ks031_aral_starke | 4070–4305 × -6400–-6160 | 43 | 27924 | 2.167 | 11 | 15 (8 fc) | 5 runs / 264 m |
| ks031_mid_north | 4070–4305 × -6160–-5850 | 75 | 29622 | 2.193 | 11 | 6 | 4 runs / 230 m |
| ks031_center_south | 4305–4450 × -6400–-6160 | 48 | 27902 | 2.141 | 11 | 7 | 4 runs / 203 m |
| ks031_center_north | 4305–4450 × -6160–-5850 | 21 | 13869 | 1.189 | 13 | 6 | 6 runs / 264 m |
Total: 495 buildings + bespoke church, **127 registered entries** (10 GLBs + **117 native trees**), **82 parked cars** (18 forecourt compact), **51 sidewalk runs / 2727 m**, **11 signals**, **14 parking meters**, 19.13 MiB total (down from 26.07 MiB), 488,774 verts.

## Technical Notes (Cycle 3 Additions)
- **Consolidation & budgets**: merged 13 blocks into 10 by shifting the `aral_starke`/`mid_north` east boundary to x=4305 and folding former `kirche_sw`/`west_landkreis` into `west_south`/`west_north`, etc. `register_mats` caps PBR texture dimensions (plaster 192, plinth 160, roof_metal 128, else 160), per-block images 33–45 (~0.11–0.28 MiB/block). Tight blocks: `mid_north` 2.193, `west_south` 2.185, `aral_starke` 2.167, `center_south` 2.141.
- **Overview culling fix**: `build_block` now uses `radius = 1150.0` (effective engine radius 1.15×–1.50× = 1322–1725 m), so `diag_overview_45deg.jpg` includes all 10 blocks; earlier radii (263–350 m) culled the center/east fabric.
- **Sidewalk splitting engine**: `emit_block_sidewalks` splits invalid WAVY runs into sliding 12/14/16/18/20 m pieces (1 m gap), `try_emit_piece` retries vertex spacings `(1.5, 1.25, 2.0, 1.0)` with exact `check_curb_profile_exact` rollback, then slides 12–16 m subwindows on failure. Per-block `SW_BUDGET` caps emitted length (west_south 287, lidl_south 312, mid_center 385, aral_starke 275, mid_north 230). Result 51 runs / 2727 m; `center_north` still failed 5 pieces (22 spacing trials).
- **Forecourt dressing** (`dress_forecourts` by block key, `emit_ground_strip` + `add_parking_bay_row` for `RM_BayWhiteDE`/`RM_BayYellowDE`/`RM_BayBlueDE` painted bays, `add_cart_corral`, `add_ev_charger`, `add_steel_railing`, `add_bollard_compact` yellow bollards, `add_compact_car` forecourt cars): Lidl south apron, Autohaus forecourt, Aral west strip/canopy, Starke east/south yards. Banked ground strips use `_rm_ground_y`/hgt_at clamping to stay on terrain (`road_hits=0`).
- **Loading docks**: `add_dock_leveler` (steel deck + hinged lip + yellow safety edges + twin guide tracks + rubber bumpers) wired at Starke+Reichert west loading doors (`du in (L-30, L-34)`) and Lidl rear loading doors (`nz < -0.7`), gated by `pts_free` with `pad_asph=0.18..0.20` and building-collider `ignore_id`. Verified `DockRubberDE`/`DockYellowDE`/`GalvSteelDE` export in `ks031_aral_starke.glb` and `ks031_lidl_south.glb`.
- **Churchyard & junction**: `decorate_churchyard` (continuous 5 m low sandstone wall segments + double-sided picket railing quads, heritage courtyard lamps via `add_heritage_lamp`, shrub/flowerbeds via `add_flowerbed` on `SoilBedDE` + `FlowerRedDE/YellowDE/WhiteDE` + `ShrubDarkDE/MidDE`); `place_traffic_signals` (11 masts: 3 west_south, 8 aral_starke; 3-lens/pedestrian heads, optional cantilever arm ≥6.35 m clearance); `place_parking_meters` (14 Parkscheinautomaten along shopping curbs).
- **Facades & roofs**: `detail=2` for all blocks; `emit_lean_window` quad-based framed window (glass atlas 4-way variation + sill + head + jambs + mullion/transom + optional `raffstore`/shutters/blind bands) used on all 4 faces (2 bays/face, 3 on rich long faces); `add_roof_dormer` real gable dormers + `add_dormer_or_skylight` slope skylights; `add_chimney` solid `BrickChimneyDE`; wall palette (`WallTerracottaDE/BrickRedDE/SageDE/SlateBlueDE/SandDE/RoseDE/CreamDE`) + roof palette (`RoofClayDarkDE/ClayLightDE/SlateDarkDE/SlateBlueDE`) mixed in `add_generic_building_v2`; `resolve_footprint` sets `pitched_ok=True` for 4-vert OBB when `env_poly_clear` passes.
- **Parked cars**: Cycle 2 `car_spots_cache.json` remapped in `main()` to Cycle 3 block keys by coordinates (min sep 6.8 m); `cars_cap` 4–5/block, detail cap 0 + compact cars filling to 6–15/block (82 total, 18 forecourt).
- **Render/QA**: pipeline outputs `renders/cycle_03/` 10 SV shots + `diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`, and 10 comparison sheets. 11 extra detail diagnostics rendered manually via `render_engine_qa.py --split 4 --view-radius 1500 --quality high --cameras /tmp/ks031_c3_extra_cams.json` (not in `cameras_cycle_03.json`). `diag_aral_forecourt_02.jpg` framing is broken (28 KB, camera inside geometry) — re-aim in Cycle 4.
- **Known issues / Cycle 4 debts**: tree count regressed 171 -> 117; sidewalk 2727 m vs 2.8 km target; compact cars low-poly boxy; ~50 non-4-vert polygons stay flat-roofed (unused `upgrade_flat_to_pitched` helper always gables); shared shop-sign atlas not yet implemented (408 images total).

---

## Cycle 4 — Shared Sign Atlas, Sculpted Cars, Stepped Starke & Pitched Roofs (10 GLBs, 100% PASS)
| GLB | Size MiB | Tris | Verts | Blds | Cars | Trees | Road / Lev / Sink / Curb |
|---|---|---|---|---|---|---|---|
| ks031_west_south | 2.055 | 27114 | 53536 | 39 + church | 6 | 27 | 0 / 0 / 0 / 0 |
| ks031_west_north | 1.452 | 18626 | 36684 | 61 | 8 | 22 | 0 / 0 / 0 / 0 |
| ks031_autohaus | 1.577 | 20378 | 39230 | 36 | 15 | 22 | 0 / 0 / 0 / 0 |
| ks031_west_ne | 1.610 | 22170 | 43581 | 57 | 6 | 24 | 0 / 0 / 0 / 0 |
| ks031_lidl_south | 2.098 | 28480 | 54874 | 44 | 21 | 26 | 0 / 0 / 0 / 0 |
| ks031_mid_center | 1.868 | 25144 | 49901 | 70 | 6 | 25 | 0 / 0 / 0 / 0 |
| ks031_aral_starke | 2.100 | 28616 | 54848 | 43 | 21 | 25 | 0 / 0 / 0 / 0 |
| ks031_mid_north | 1.958 | 26284 | 51652 | 75 | 6 | 26 | 0 / 0 / 0 / 0 |
| ks031_center_south | 1.799 | 24006 | 47289 | 48 | 7 | 19 | 0 / 0 / 0 / 0 |
| ks031_center_north | 1.101 | 13767 | 27104 | 21 | 6 | 18 | 0 / 0 / 0 / 0 |
Total: **17.62 MiB** (was 19.13), 458,699 verts, 495 buildings + bespoke church, **244 registered entries** (10 GLBs + **234 native trees**), **102 parked cars** (30 forecourt), **56 sidewalk runs / 2763 m**, 11 signals, 14 parking meters. Audit: 0 errors, 0 warnings, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0.

### Cycle 4 Technical Notes
- **Shared shop-sign atlas**: `setup_sign_atlas(scene)` overrides `mat_bank.make_shop_sign_tex` to cache up to 8 unique `(text,bg,fg)` tuples into `_SIGN_UV[key] = (u0,v0,u1,v1)` cells of a 2x4 grid (256x48 each) on a 512x192 PNG (`build/_compact_tex/signs_<scene>.png`, PIL baseline, DejaVuSans-Bold auto-fit). `emit_poly_w` intercepts any `mat in _SIGN_UV`, rewrites `uv_rect` and material to `ShopSign_ATLAS`; `finalize_sign_atlas(scene)` writes the PNG, registers `mb._proc_files["ShopSign_ATLAS"]` and restores the original sign generator. Zero legacy `ShopSign_*` materials remain in any GLB. Sign/totem UV projection now maps u along viewer-right `(nz,-nx)` so text reads left-to-right from outside on every orientation (west/north faces were mirrored before). `_totem_sign` places the logo in a 1.15 m top band plus three price strips.
- **Vertex budget recovery**: `decorate_windows` rich faces limited to the main street face; non-rich faces use `lean2` (glass + head lintel only, 8 verts). `add_compact_car` rewritten with shared per-vertex UVs along the loft, one outboard tyre disc (inner hidden disc dropped), 4-vert quad wheel-arch eyebrows and mirror quads (24 verts -> 4 each). `_make_compact_textures()` produces compact `stvo_512x256.png`, `leaf_256.png`, `shrub_256.png`. Result: all 10 blocks <= 2.100 MiB, `lidl_south` forecourt car cap 14 -> 10 (still 21 cars total), `mid_north` 2.193 -> 1.958, `west_south` 2.185 -> 2.055.
- **Trees**: `add_extra_native_trees` grid-scans each block for street/courtyard-candidate spots (asphalt pad 1.15 m, collision AABBs padded 1.15 m, exclusion rects for dressed forecourts, 8-ray street proximity ranking), enforces >= 6.8 m separation within sector and against other-sector/other-block trees (`ALL_NEW_TREE_PTS`, `GLOBAL_TREE_PTS`), and adds up to +26 per block (`TREE_TARGET_BY_KEY` 18..27). `add_tree_safe` now annotates each `tree_instances` entry with `species` so `kassel_builder_kit` registers mixed linden/oak/birch/conifer GLBs (previously all defaulted to linden).
- **Compact cars**: 6-point cross-section loft (botL/beltL/roofL/roofR/beltR/botR) across 9 longitudinal stations per style (sedan/wagon/van) with sloped hood/trunk, glasshouse side strips (`CarGlassTintDE`), windshield/backlight overlay quads, 6-sided wheel drums + `CarRimDE` hubcap fans, dark quad wheel-arch eyebrows, mirror quads, `CarLightWhiteDE`/`CarLightRedDE` head/tail lamps; 11 pastel/metallic paints. 102 total cars (was 82), 30 forecourt (Lidl 14, Autohaus 9, Aral 7 + 6 Starke-yard, Esso 1).
- **ARAL (`way/703476092`)**: two rotated footprint wings (S wing 22.4x9.3 m, N wing 16.8x14.6 m, yaw ~176 deg), forecourt-facing face chosen by maximizing outward-normal dot toward canopy centre (4187.6,-6308.6), `_glass_grid` storefront + shared-atlas ARAL signs + blue roof fascia; price totem placed; 7 new forecourt cars around canopy/wings. `diag_aral_forecourt_02` camera moved to (4180.5,-6318.5) heading 147.4 pitch -2.5 fov 66 -> clean 266 KB framing.
- **Starke+Reichert (`way/814650112`)**: 4 z-band stepped segments (-6250..-6232, -6232..-6210, -6210..-6188, -6188..-6162), 3 floors x 3.05 m, adaptive plinths; west glazing + shared-atlas STARKE+REICHERT sign on bands 0/1; loading docks on the full west face of band0 (face 7, 8.7 m) and band1 (face 0, 22.2 m) with `GarageDoorSteelDE` panels, 6 horizontal rib boxes, yellow bottom hazard strip, galvanised side guides, overhead door frame + roller-box canopy (`GalvSteelDE` + `RedSteelDE` trim), yellow door-number plate with black insert, `DockRubberDE`/`DockYellowDE` jamb bumpers and `add_dock_leveler` when the apron is clear. New `diag_starke_dock_close.jpg` camera (4182,-6229) heading 86 pitch 2 fov 62.
- **Roofs & plinths**: `try_pitched_footprint` converts eligible non-commercial, non-flat-tag footprints (h>=5.2, area<=680) to 4-vert OBBs that clear the +0.32 m eave overhang and collision grid (72 conversions; roof tone sampled from DOP20 via `dop_rgb`); `adaptive_plinth` raises `plinth_top_y` to the uphill max ground across the footprint (+0.36 m margin, cap 3.4 m) so sloped sites no longer bury ground-floor windows. Lidl rooftop HVAC/hatch are now gated by `point_in_poly(fp, ...)` so no plant overhangs the stepped 8-vert footprint (fixed 3 levitation components found by the first Cycle 4 audit).
- **Sidewalks**: `emit_block_sidewalks` reprof pass rebuilt: required profile `need[i] = max ground across 0..0.30 m outward band + 0.036 m`, then an exact Lipschitz majorant `y(s) = max_j(need[j] - b*s_ij)` tried at `b = 0.036..0.010` until `check_curb_profile_exact` passes; pieces whose raise above ground exceeds 0.36 m (skirt reach) are rejected to avoid floating curbs. `try_emit_piece` tries 1.0 m spacing first. `center_north` now emits 9 runs / 308 m (12/12 candidates, 0 fails); sector total **56 runs / 2763 m**.
- **QA renders**: `renders/cycle_04/`: 10 SV shots, 10 1:1 comparison sheets, and 18 diagnostics including re-aimed `diag_aral_forecourt_02.jpg` (266 KB), new `diag_starke_dock_close.jpg` (118 KB), `diag_overview_45deg.jpg`, `diag_lidl_forecourt_01/02`, `diag_autohaus_forecourt_01/02`, `diag_aral_forecourt_01`, `diag_starke_yard_01`, `diag_lidl_roof_01`, `diag_kirche_hero_01/02`, `diag_kirche_churchyard_01`, `diag_signal_junction_01`, `diag_corridor_01..03`, `diag_junction_curb_01`.
- **Remaining debts (Cycle 5 targets)**: sidewalk 2763 m -> 2.8 km+; Starke dock camera more frontal + Lidl rear-dock close-up; true mansard roofs; close-range car pillars/grille; secondary-street awnings/balconies/downspouts.

## Cycle 5 Notes (Score 9.1/10, 100% PASS, all 10 GLBs <= 2.108 MiB, total 17.39 MiB)
- **Sidewalks > 2.8 km**: raised per-block `SW_BUDGET` (west_ne 435, mid_center 418, aral_starke 300, mid_north 272, center_south 262) -> 57 runs / **2913 m** (+150 m). Rewrote `check_curb_profile_exact(pts_xz, y_top, side)` to emulate audit Gate 6d on actual emitted curb-top triangles `(a0,a1,b1,b0)` (3-vertex centroids + centroid PCA 1 m bins, thresholds 0.036 step / 0.068 curv) so dry-run mid_north wavy curb (1) was caught and eliminated (`curb_wavy=0` all 10 GLBs).
- **Roof system**: `add_mansard_roof(scene, bh, idx, roof_add, roof_mat)` replaces flat fallback on eligible 4-vert residential blocks with a double-slope roof (steep slate brisis from eave_y+0.46 to 74% height, shallow terrasson plateau, hip roof quads, exposed plaster copings, 2-3 lucarne dormers per long slope). `add_hip_cap(scene, bh, idx, mat)` adds low-pitch hipped parapet caps (rise <= 1.20 m, lifted lips 0.18-0.42 m, recessed deck) with a supported HVAC box. Applied 28 mansard + 22 hip-cap roofs across all 10 blocks. Mansard blocks use fixed 3-4 floors so windows never clip roofs.
- **Polished lofted cars (102)**: `add_compact_car` profile bottom raised to 0.48-0.58 m for vertical bow/stern fascias; all 102 cars now lofted (`detail_cap=0`, removes 9 heavy mapkit showcase cars); added painted A/B/C pillar quads on side glasshouse, inset front dark bumper valance + grille + white plate (`CarPlateDE`), rear bumper + plate, headlight fascia quads on hood/windshield slope, tail-lamp stern cap quads; wheel arches reshaped to trapezoids (4 verts).
- **Budget reclamation**: PBR texture cap lowered (plaster 160, roofs/walls 128, roof_metal 96), furniture_de procedural sign/timber textures resized to <=128 px (`c5_*` compact cache) — offsetting all Cycle 5 additions while holding max GLB 2.1078 MiB.
- **Streetscape life**: `add_fast_shopfront` adaptive-depth awning search (depths 1.0/0.82/0.64/0.48 m, full width then halves, `pts_free` pad_asph 0.10), shop-street restoration flags for mid_north/mid_center/center_south; `add_balcony_stack` lean 1-quad rail panels (36 verts/floor, adaptive depth 1.04/0.86/0.70); `add_gutter_downspouts` (eave gutter strips + corner downspouts to ground) on ~half of pitched roofs; `add_courtyard_clutter` (2 clusters/block = 20 total: wheelie bins, pallets, dumpsters with collision boxes).
- **ARAL apron + pump islands**: `emit_apron_grid` emits 110 terrain-conforming concrete paver quads (`concrete_block_de`, 3 m grid, lift 0.022 m, boundary skirt, strictly off live asphalt & buildings) over x4175.5-4217.5 / z -6336.5..-6295.5 and south shop pad; pump islands upgraded with yellow end kerb guards, bins/squeegee boxes, blue price headers, white price-strip quads and forecourt painted lane guides (`RM_BayWhiteDE`/`RM_BayYellowDE` lift 0.034 m).
- **Diagnostics (21)**: re-aimed `diag_starke_dock_close` (4179.0,-6219.5, hdg 51.69, pitch -2.4, fov 60 -> 188 KB, dark clip 43.1%->18.2%); added `diag_lidl_dock_close` (3940.4,-6246.95, hdg 300.09, pitch 3.2 -> 288 KB), `diag_car_close_01` (3906.2,-6281.2, hdg 185.37, pitch -3.8, eye 1.6 -> 207 KB), `diag_aral_pumps_close` (4179.5,-6316.5, hdg 134.28, pitch -5.8 -> 234 KB).
- **Remaining debts (Cycle 6)**: Lidl east lot + Esso/Autohaus aprons still grass; secondary facades lean; more street furniture/tree rows/awnings; dock placards/yard fencing.

## Cycle 6 Notes (Score 9.3/10, 100% PASS, all 10 GLBs <= 2.1048 MiB, total 17.33 MiB)
- **Apron paving system**: `emit_apron_grid(rects, step, mat, lift, tint_mat, dark_mat, joints, joint_every, joint_mat, stains, stain_mat, pad, max_slope)` now supports paver slab tint/dark variety (mostly PBR `concrete_block_de`, occasional solid tint/dark), contiguous-run expansion joints (~8 m runs, 0.035 m wide, lift +0.004), and dark oil/wear stain quads, strictly clear of live asphalt (`fa.pad(pad)`) and building footprints. Emitted 740 quads + 17 stains: Esso 58, Autohaus 217, Lidl 328, ARAL 110, Starke yard 27. Added `add_wheel_stop` (5-quad grounded concrete block) at 18 parking bay heads.
- **Car bay layout fix**: Lidl east rows now all perpendicular (yaw 90), dividers z±2.35, wheel stops at z-2.45; Autohaus display row wheel stop +2.45; east customer row wheel stop z-2.45; Esso bays +2.45.
- **Sidewalk engine**: candidate/resample spacing 1.0 -> 1.25 m (validator min 10 pts / 7 bins, `reproj` slide windows 14/12/10/8, `try_emit_piece` spacings 1.25/1.42/1.58/2.0), tree station stride 7, lamp stride 21 -> **72 runs / 2920 m**; fixed a genuine `curb_wavy` audit failure in mid_center caused by a ground-level `add_tree_pit_baumscheibe` frame welding onto a reprofiled raised curb strip (mixed-height component read as a 0.36 m step) — now only place pits when emitted `y_top[i]` matches `max_ground+0.036` within 2.5 cm. `check_curb_profile_exact` now mirrors mapkit's exact curb-strip winding (`nz = e1x*e2y - e1y*e2x` in local coords).
- **Dock detail**: Starke & Lidl loading doors now carry overhead logistics placards (blue/red/white or yellow/white band boxes + solid glyph bars) and loading-bay lamp arms (galvanised bracket, black head, warm diffuser quad); Lidl doors gained bottom yellow hazard strips + galvanised side guides.
- **Facades/roofs**: `decorate_windows` upgrades one street-facing secondary face (`street_pts` within 12 m) to framed `lean` windows on all blocks except `aral_starke`; mansard cap raised per block (`_mcap` 4 except aral/lidl 2, west_south 3) and selector `% 3 == 0` -> **35 mansard roofs**; gable dormer condition `(idx%2==0 or (idx%3==0 and L>=9))`; second skylight quad on hip slopes `L>=9`. Hip caps remain 22.
- **Streetscape**: `place_sidewalk_amenities` seats `add_lean_bench` (slab + 2 legs, ~40 verts) and `add_lean_planter` (6-seg concrete bowl + soil tris + 2 crossed `BotanicalLeafMaskDE` cards) on emitted sidewalk paver bands (39 total). Native trees 234 -> **245**. Projecting blade/plaque wall signs (`WallSignBlueDE`/`WallSignRedDE` + white/yellow bands) on shop and commercial street faces (gated by `face_envelope_free`).
- **Starke yard**: 27-quad concrete yard slab + `add_lean_fence` post-and-rail perimeter fence (3 runs: (4136.6,-6241.4)-(4159.2,-6244.6), -(4183.6,-6220.6), -(4141.0,-6220.4); 4-sided posts, double-sided 2-rail quads, skips asphalt / step >0.45 m).
- **Diagnostics (23)**: added `diag_lidl_lot_01` (3941.5,-6216.0, hdg 16.4, pitch -5.0, fov 68 -> 366 KB), `diag_streetside_shops_01` (3910.0,-5880.5, hdg 87.0, pitch -1.0, fov 66 -> 247 KB); refreshed all others. 10 comparison sheets.
- **Budget**: leaf/shrub compact textures 256 -> 128 px, furniture sign/timber textures <=128 px (`FurnDE_PlanterShrub` skipped to avoid PNG bloat, fixing a C5 21 KB regression); car end-cap bottom quads dropped. All 10 GLBs <= 2.1048 MiB (total 17.33 MiB).
- **Pending Cycle 7**: apron border grass gaps, textured sign/placard glyphs, framed windows for aral_starke secondary faces, door seals/status lights, lane arrows.

## Cycle 7 Notes (Score 9.45/10, 100% PASS, max GLB 2.1429 MiB, total 17.47 MiB)
- **Apron border infill**: `emit_apron_grid(..., border_fill=True, border_pad=0.026)` subdivides rejected cells bordering valid paver cells into 2x2 half-cells and emits those strictly clear of asphalt (`fa.pad(bp)`), footprints and slope cap. Result: 1226 paver quads total (Lidl 515, Autohaus 336, ARAL 214, Esso 98, Starke 63) + 17 stains.
- **Painted markings**: new `emit_lane_arrow(scene, fsb, x, z, yaw_deg, length, width)` (stem + triangular head, lift 0.032, skips if any vertex on asphalt) plus yellow threshold bars at Lidl lot, Autohaus, Esso, ARAL and Starke yard lane guide strips.
- **Sign atlas & dock glyphs**: `setup_sign_atlas` / `finalize_sign_atlas` expanded 8 -> 10 cells (512x240, cell 256x48, v-step 0.20); dock placards use `make_shop_sign_tex("WARENEINGANG" / "ANLIEFERUNG")` with `_SIGN_UV` UV rects; blade wall signs project glyph atlas quads on both side faces; door status pods (black box + SignalGreenDE lens) and `DockRubberDE` bottom seal strips on all 18 loading doors.
- **Facades/shopfronts**: `_win_enh_mod` (aral_starke = 2, others 1) enables framed secondary windows in aral_starke; corner-building second shopfront on shop streets (`idx % 3 == 0`, 10 m street radius, no awning, `glass_mullions=False`).
- **Amenities**: `place_sidewalk_amenities(max_items=5)` stride 17 -> 49 benches/planters (with GalvSteelDE bollard option).
- **New materials**: `PlinthDarkDE`, `TintRoughPatchDE`, `LeafTintedYellowDE`.
- **Budget compaction**: leaf/shrub 96 px 40 colors, furniture H-sign 96 px jpg q72 (`c7_*` cache), skip `FurnDE_HSign`/`FurnDE_NVV_SubSign`/`FurnDE_PlanterShrub` re-encode.
- **Known issue for Cycle 8**: `add_tree_pit_baumscheibe` emitted 0 pits (pit_ok gate too strict — revisit `_last_repro`/CP distance + height checks); max GLB 2.1429 MiB (Tier 2 cap 2.50, self-target 2.10). 23 diagnostics + 10 sheets rendered in `renders/cycle_07/`.

## Cycle 8 Notes (Score 9.55/10, 100% PASS, max GLB 2.103 MiB, total 17.21 MiB)
- **Tree pits**: fixed unbound `fsb` → `scene.fsb` in `emit_block_sidewalks` pit gate; added `_PIT_DBG` diagnostics; flat tolerance 0.32, CP-line clear 1.10 m, `box_hit(...,0.12)`. Pits now emitted on all blocks.
- **Dock/yard**: `DockYellowDE` hazard segments (6 alternating blocks per door) on Starke+Lidl door bottoms; `add_yard_lamp_post` (concrete/steel pole + arm + LED head, ~60 verts) ×2 in Starke yard.
- **Amenities**: `place_sidewalk_amenities(max_items=7)` cycles bench / bol
lard / planter / 2-hoop bike rack (`_sw_bike_ok` on 8 blocks except aral_starke & lidl_south).
- **Compaction**: leaf/shrub 48 px 24c, STVO 384x192 q32, sign atlas 32c PNG, `_bordstein` hook compacts BordsteinGranitDE diff/nor/rough to 96 px (`c8_bordstein_*.jpg`), `roof_clay_de`/`roof_slate_de` 96 px, `FurnDE_HSign` 80 px q68 (`c8_*` cache), Lidl `border_sub=1`.
- **Known minor debt**: grass lawn strips around residential blocks still plain; Starke dock slat lines could be richer. All 10 GLBs ≤ 2.103 MiB; 255 entries / 245 native trees / 0 baked trees.

## Cycle 9 Notes (Score 9.60/10, 100% PASS, max GLB 2.103 MiB, total 17.48 MiB)
- **Trees**: `TREE_TARGET_BY_KEY` raised to 24–30/block -> **274 native trees** (linden 158 / oak 60 / birch 32 / conifer 24), 284 total entries, 0 baked trees.
- **Roof/gutter enhancement** (`_roof_enh` on 6 roomy blocks): second gutter+downspout via `add_gutter_downspouts(face_idx=alt_face)` on every 2nd pitched building + lean galvanised roof vent pipe clusters (2 boxes each) near ridge on every 3rd pitched building.
- **Amenities**: `place_sidewalk_amenities(max_items=9 for _ROOFY_BLOCKS else 7)` -> 75 benches/bollards/planters/bike racks.
- **Gates**: 0 errors/warnings, all 10 GLBs road_hits=0 / lev=0 / wheel_sink=0 / curb_wavy=0, mask_overlaps=0, baunatal_redzone_overlaps=0, sacred THA 6/6, tree_close_outside=0; max GLB 2.103 MiB. 23 diagnostics + 10 sheets in `renders/cycle_09/`.

## Cycle 10 Notes (Score 9.65/10, 100% PASS, max GLB 2.103 MiB, total 17.51 MiB)
- **Trees**: `TREE_TARGET_BY_KEY` raised to 25–38/block -> **314 native trees** (linden 178 / oak 70 / birch 36 / conifer 30), 324 entries, 0 baked trees.
- **Pits/amenities**: `pits_max` 13 on `_ROOFY_BLOCKS` else 9; `place_sidewalk_amenities` max_items 12 on `_BIG_ROOMY_BLOCKS`, 9 on `_ROOFY_BLOCKS`, 7 elsewhere -> 107 amenities.
- **Gates**: 0 errors/warnings, all 10 GLBs road_hits=0 / lev=0 / wheel_sink=0 / curb_wavy=0, mask_overlaps=0, baunatal_redzone_overlaps=0, sacred THA 6/6, tree_close_outside=0; max GLB 2.103 MiB. 23 diagnostics + 10 sheets in `renders/cycle_10/`.

## Cycle 11 Notes (Score 9.68/10, 100% PASS, max GLB 2.096 MiB, total 17.45 MiB)
- `finalize_sign_atlas` downscales the 512x240 atlas to 384x180 via LANCZOS before 32-color PNG save; embedded JPEG per block reduced to <=17 KB, so every GLB is now <= 2.096 MiB. 0 audit errors/warnings, all FSB gates 0, 314 native trees, 0 baked trees.

## Cycle 12 Notes (Score 9.70/10, 100% PASS, max GLB 2.0968 MiB, total 17.49 MiB)
- Trees 314 -> 330 (linden 188/oak 74/birch 37/conifer 31), 340 entries, 0 baked trees.
- `_mcap` raised -> 38 mansard roofs + 22 hip-cap roofs; `pits_max` 15 on roomy blocks; amenities 91 (up to 14/block on roomy blocks).
- Lidl door bottom alternating black/yellow hazard chevron blocks; all 10 GLBs ≤ 2.0968 MiB; 23 diagnostics + 10 sheets in `renders/cycle_12/`.

## Cycle 13 Notes (Score 9.72/10, 100% PASS, max GLB 2.0968 MiB, total 17.74 MiB)
- `_roof_enh` blocks: second gutter+downspout on all pitched bldgs, ridge vents every 2nd, balcony n_stacks threshold 10.5 m, 3rd courtyard clutter cluster. All gates 0; 340 entries / 330 native trees / 0 baked trees.

## Cycle 14 Notes (Score 9.75/10, 100% PASS, max GLB 2.097 MiB, total 17.75 MiB)
- Lidl east wall: framed strip glazing (THA7WindowAtlasDE + WhiteFrameDE sill/head + mullions every 6.2 m) and east LIDL sign quad (`make_shop_sign_tex("LIDL")` with uv 0..1). Mullion count relaxed to hold lidl_south at 2.096 MiB; all 10 GLBs <= 2.097 MiB. Gates all 0; 340 entries / 330 native trees / 0 baked trees.

## Cycle 15 Final Sign-off (9.75/10, 100% PASS, max GLB 2.0968 MiB, total 17.75 MiB)
- Clean rebuild reproduced C14 identical sizes; 10/10 PASS, 0 errors/warnings, all FSB/global gates 0, 340 entries / 330 native trees / 0 baked trees. Mission complete across 15 cycles.
