# KS-028 — Südstadt Nord / Weinbergstraße (Cycle 2 Architecture Notes)

- **Sector**: Tier 2, Südstadt, Kassel; `bbox_world = [5100, 5760, -6480, -6000]` (660 m × 480 m), `anchor_xz = [5430, -6240]`.
- **Terrain**: Strong west-to-east slope (terrain_y 143.2–188.9 m, anchor 150.48 m). Western hillside (Weinberg / Schönfelder Straße area) is green slope with scattered trees and detached/stepped villas; eastern half flattens toward Tischbeinstraße (~145–148 m) with dense perimeter residential blocks.
- **Ground truth**: 444 matched LoD2+OSM buildings (62,661 m² total footprint; 180 strict LoD2 buildings, max height 27.8 m). 134 fsb road segments, 46 junctions, 2 bus stop poles at *Philosophenweg* (NVV), 35 OSM crossings (21 inside bbox, 17 on live asphalt).
- **Key streets**: Tischbeinstraße (secondary E-W through center-east), Philosophenweg (E-W at z ≈ -6285), Schlangenweg (curving E-W at z ≈ -6341..-6400), Terrasse (z ≈ -6431), Humboldtstraße, Weinbergstraße / Emilienstraße, Stillingstraße (with steps), Heckerstraße (E-W at z ≈ -6100), Heinrich-Heine-Straße, Rubensstraße, Frans-Hals-Straße, Rembrandtstraße, Behringstraße, Esmarchstraße, Pfannkuchstraße.
- **Hero / named buildings**:
  - `Kirche Jesu Christi der Heiligen der Letzten Tage` (5522.9, -6227.6; ~1133 m², light plaster, gabled) with paved plaza + spire tower and gold angel finial.
  - `St. Michaelis` (5447.0, -6211.8; ~329 m², stone/plaster, gabled nave + corner bell tower + cobble forecourt).
  - `Netto Marken-Discount` (5555.0, -6199.2; ~1230 m², flat-roof retail with entrance canopy, cart bay, roof HVAC, customer apron).
  - `Dialog-Institut Dr. Kilian` (5688.9, -6202.3; ~778 m², flat-roof office).
  - `Prüfungsamt des Hessischen Rechnungshofs` (5708.4, -6228.8; ~346 m², 19.6 m tall public building with vertical mullion fins).
  - `VCP Bundeszentrale` (5270.5, -6374.1; ~231 m², hipped roof, NW).
  - `Sophienstraße 1` construction site (5402.5, -6444.6; ~276 m², 34.9 m, scaffolding + hoarding + tower crane).
  - `Galerie Karin Melchior` (5474.2, -6414.3; 159 m², 19.55 m hipped block with gallery shopfront).
  - Large NE apartment perimeter block `way/182259197` (5756.4, -6315.2; ~1701 m²) and adjacent parking `way/191125659`.

## Sub-block GLB split (7 blocks, each <= 2.20 MiB, strictly disjoint rects)
1. `ks028_nw_weinberg` — `x < 5430.15, z < -6320.0`: 65 generics + VCP + Sophienstr. 1 (scaffold + crane), Emilienstraße/Pfannkuchstraße/Tischbeinstraße/Schlangenweg curbs, 3 OSM zebras, 8 lamps, 4 hedges, 52 trees.
2. `ks028_nw_mitte` — `x < 5430.15, -6320.0 <= z < -6160.0`: 66 generics, Heckerstraße/Behringstraße/Esmarchstraße curbs, 1 zebra, 6 lamps, 4 hedges, 42 trees.
3. `ks028_sw_hecker` — `x < 5430.15, z >= -6160.0`: 68 generics, Heinrich-Heine-Straße/Esmarchstraße/Hellmut-von-Gerlach-Straße curbs, 2 zebras, 9 lamps, 4 hedges, 54 trees.
4. `ks028_ne_schlangenweg` — `x >= 5430.15, z < -6285.0`: 70 generics + Galerie Melchior + Block 182 + Parkhaus 191, Schlangenweg/Terrasse/Philosophenweg curbs, 3 OSM zebras, 3 Stolpersteine, 8 lamps, 4 hedges, 43 trees.
5. `ks028_zentrum_west` — `5430.15 <= x < 5590.0, -6285.0 <= z < -6160.0`: 19 generics + St. Michaelis (lancets/rose/buttresses/forecourt/tower) + LDS Kirche (arched halls, portico, low sign, plaza, spire with angel) + Netto (canopy/doors/cart bay/apron), 2 NVV pylons, 3 OSM zebras, 29 trees.
6. `ks028_zentrum_ost` — `5590.0 <= x <= 5760, -6285.0 <= z < -6160.0`: 19 generics + Prüfungsamt (mullion fins) + Dialog-Institut + Rümenapp + East office + vacant kiosk, Tischbeinstraße/Philosophenweg curbs, 1 zebra, 24 trees.
7. `ks028_se_nord` — `x >= 5430.15, z >= -6160.0`: 62 generics + carports, Stillingstraße/Heckerstraße/Rubensstraße/Rembrandtstraße/Frans-Hals-Straße curbs, 1 zebra, 15 lamps, 4 hedges, 50 trees.

## Cycle 2 build result
- 7 GLBs exported & registered via `kbk.register_sector_scenes` (301 entries: 7 GLBs + 294 native `tree_*_lod1.glb` trees), audit 100% PASS (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `sacred_THA=6/6`).
- Total buildings: **385** (369 generic + 16 hero structures) vs 192 in Cycle 1 (~87% of 444 matched / ~91% of 422 non-garage buildings).
- Total file size: 13.589 MiB across 7 GLBs (max 2.189 MiB `ks028_ne_schlangenweg`, min 1.753 MiB `ks028_zentrum_ost`).
- Street-scape: 39 distinct OBB-aware curb+sidewalk runs totaling 2,091.1 m across all named streets; 14 RM_* zebra crossings aligned to OSM crossing coords & road tangents; 50 lamps; 23 hedges; 2 NVV pylons; 3 Stolpersteine; 11 benches, 16 bollards, 19 planters, 4 postboxes, 10 recycling banks, 19 StVO signs.
- Key fixes vs Cycle 1: `add_street_runs` no longer emits geometry for rejected runs (screens slope/OBB/asphalt before `_make_run`); sign Y coordinates made plinth-relative on VCP/LDS/Netto/kiosk; roof chimneys placed at true rotated OBB ridge center; van/truck? none; scaffolding & tower crane built at Sophienstr. 1; lancet/rose/buttress/portico architecture on St. Michaelis & LDS; Netto entrance canopy + doors + cart bay + HVAC.
- Known issues (see `qa/critique_log.md`): Philosophenweg bus shelters blocked by LDS Hall A OBB in merged `zentrum_west` block (0 shelters placed vs 2 pylons); zentrum_west/ost lamp count low (2 each); irregular L/U polygons still single OBB; Netto forecourt lacks painted parking bays; some blocks have only 1 OSM zebra.

---

## Cycle 3 upgrades (2026-12-18)
- **GT dedupe**: 444 LoD2+OSM building-part records grouped by identical footprint polygon -> 397 unique buildings (hero/tallest/largest record kept per building; drops 47 duplicate loop/part records that previously produced triple-stacked collision boxes at `ks028_b0_071/072/073`, `b3_028/066/071`, `b2_051/063/074`).
- **True multi-wing splits**: `split_poly_wings()` decomposes irregular L/U/stepped polygons into two abutting OBB wings with road/asphalt clearance checks. 23 generic buildings split into 2 wings each (`ks028_b*_###_b`), plus `ks028_block182_wing_b` (SE tail covering previously unbuilt 88 m2 remainder) and `ks028_tischbein_office_east_a/_b` (L-shaped `way/186496856`).
- **Philosophenweg transit**: both glass bus shelters restored at verified OBB- and asphalt-clear spots: stop1 `(5536.31,-6243.89)` yaw 154.5 deg, stop2 `(5481.04,-6282.16)` yaw -22.2 deg; NVV pylons placed beside both at `(5533.2,-6244.3)` and `(5477.1,-6283.4)`.
- **Street furniture**: +12 street lamps in zentrum_west (2->9) and zentrum_ost (2->7) = 62 lamps total; adaptive shopfront awnings (0.98/0.78/0.62 m depth fallback) on zentrum blocks; 3 explicit hedges in zentrum_west/ost (1 west + 2 ost) clearing OBB/asphalt; 30 new white lane stop lines flanking new zebras.
- **Netto forecourt**: replaced oversized blocked apron with asphalt-clear 48x14 m `basalt_cobble` apron at `(5575.75,-6189.50)` yaw -68.67 deg; 11 painted perpendicular stalls (`RM_WhiteStripeDE`, 7 left block + 4 right block, entrance kept clear); 6 `add_parked_car` vehicles (sedan/wagon, 6 car paints) flush on apron (0 wheel_sink, 0 road_hits, corrected vehicle collision yawDeg/AABB).
- **Junction zebras & signs**: +10 zebra crossings at verified junction sites: `sw_hecker` 2 (`5245.9,-6079.4`, `5195.6,-6095.8`), `zentrum_ost` 2 (`5733.1,-6258.2`, `5709.8,-6178.5`), `se_nord` 6 (`5478.2,-6144.6`, `5555.8,-6126.6`, `5647.4,-6051.8`, `5659.2,-6109.3`, `5694.5,-6103.6`, `5750.1,-6095.2`); total 24 zebras + 30 stop-line quads; StVO Z350 signs attempted at flanking clear spots.
- **Avenue trees**: named-street avenue row generator (Tischbeinstraße, Philosophenweg, Schlangenweg, Heckerstraße, Heinrich-Heine-Straße, Emilienstraße, Pfannkuchstraße at 10.2 m pitch, offsets 5.6-12 m checked clear of asphalt/OBBs) plus denser run rows (11.5 m) with per-block caps -> 436 native trees total (294 -> 436).
- **Cycle 3 audit**: 100% PASS. 7 GLBs (1.709-2.166 MiB, 13.220 MiB total, 267,356 verts). 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask_overlaps, global entries 28,419, sacred THA 6/6.
- **Known limitations**: `ne_schlangenweg` at 2.166 MiB (near 2.20 cap) limited splits to largest-excess polygons; `way/182259197` remains 2 wings + tail; Netto stalls on sloped south end (t>42, >9 cm ground delta) left unassigned; only 1 shopfront awning per shop building; roof shapes still limited to gable/hip/flat (no curved/round roofs in mapkit).


---

## Cycle 4 upgrades (2026-12-18)
- **14 disjoint sub-block GLBs** (all <= 2.20 MiB, 26.568 MiB / 335,793 verts / 560 entries incl. 546 native trees). New partition: NW split into 3 X/Z blocks (`nw_weinberg`, `nw_weinberg_c`, `nw_weinberg_ne`), NW Mitte into 2 X blocks (`nw_mitte_w/e`), SW into 2 X blocks (`sw_hecker_w/e`), NE Schlangenweg into 3 X blocks (`ne_schlangenweg_w/m/e`), SE Nord into 2 X blocks (`se_w/e`); `zentrum_west` and `zentrum_ost` unchanged. Every cut verified to have zero building centroids in the gap.
- **True multi-wing geometry**: `_poly_multiwings()` exact planar recursive decomposition (OBB-frame clipping, 2–3 wings, fill>=0.62, clearance-checked wings) + 0.80 error-reduction acceptance rule -> **42 two-wing + 8 three-wing = 50 multi-wing generic buildings** (58 wing colliders, vs 23 in C3). Target irregulars resolved: `way/213727213` (3 wings), `way/148251242` (2 wings), `way/250821877` (3 wings).
- **3D recessed window reveals**: `_window_recessed()` with 0.13 m jamb depth, trim surround, recessed THA7 glass, projecting 3D stone sill, mullion. Full reveal on hero main-facade ground floor in center blocks (50% also fl 1 compact) and office heroes; compact reveal on main ground floor for detailed street buildings (`recessed_all` on NW/NE blocks, `hid%3==0` elsewhere).
- **Corner shopfronts & signage**: `_corner_shopfront()` projecting double-sided blade sign; dual-face `second_shop` on 50% commercial corners; explicit `way/160475946` = TISCHBEIN OPTIK + AUGENOPTIK.
- **Material variation**: 10 tinted Poly Haven presets registered per scene (`roof_clay_red/brown/rose`, `roof_slate_dark/light`, `roof_metal_green`, `plaster_ochre/rose/sage/white`), chosen by crc32(id) + OSM `roof:colour`/`roof:shape`/`building:material`.
- **Gründerzeit details**: hip-roof projecting bay/stairwell risalits, entrance porticos (posts + slab + soffit + pediment), roof skylights, garage rows with `GarageDoorSteelDE`.
- **Netto**: 3 leveled granite wheel pads (0.35 m skirt) at south bays t=42.3/44.9/47.5; 8 parked cars (2 on south pads); 4 bike racks; cart corral + yellow rail + EINKAUFSWAGEN sign; 5 red bollards; 3 bins; 2 KUNDENPARKPLATZ signposts.
- **Heritage fences**: terrain-following sandstone piers + 3 rails + pickets + diamond finials -> 8 fences / 350.1 m along Philosophenweg (NE) and Heinrich-Heine-Straße (SW).
- **Audit**: 100% PASS — 14/14 GLBs <=2.20 MiB (1.483–2.200), 0 road_hits/levitation/wheel_sink/curb_wavy, 0 mask_overlaps, sacred THA 6/6, tree_close_outside=0. Renders: `renders/cycle_04/` (15 shots + 10 sheets).
- **Known Cycle 5 gaps**: `ks028_nw_weinberg_c` 0 runs/lamps/hedges + missing Stillingstraße in `zentrum_*` due to hard-coded 0.085 slope check inside `_make_run()`; central-block fences trimmed for budget; upper-floor reveals only on center blocks; several blocks at 2.17–2.20 MiB cap with 49–80 texture slots each.


---

## Cycle 5 upgrades (2026-12-19)
- **14 disjoint GLBs, ALL <= 2.11 MiB** (1.499–2.108 MiB, total **25.252 MiB**, 471,877 audit verts): shared-diff PBR rebalance (`ShaderNodeMix` + `ShaderNodeRGB` baseColorFactor; secondary mats 256 px, slate rough 192 px) + lean 10-seg car wheels cut 0.3–0.5 MiB/block; every Cycle 4 tight block relaxed (nw_mitte_e 2.200 -> 1.755, nw_mitte_w 2.181 -> 1.646, sw_hecker_w 2.175 -> 1.753, zentrum_west 2.169 -> 2.108).
- **Sidewalk network restored**: `_make_run(max_slope=...)` honors limit; `add_street_runs` 8 offsets, per-block max_slope 0.125–0.135, 70 runs / **3,127.6 m** (was 49 / 1,963.1 m): nw_weinberg_c 0 -> 50.1 m (3 runs, 6 lamps, 3 hedges); zentrum_ost 7 runs / 388.7 m; zentrum_west 6 runs / 304.3 m; se_w 405.3 m; se_e 397.8 m; sw_hecker_w 438.6 m.
- **Heritage fences in all 14 blocks**: 26 fences / **870.7 m** (was 8 / 350.1 m), incl. Philosophenweg in zentrum_west 78.6 m / zentrum_ost 74.5 m, Tischbein in NW, Hecker/Rembrandt in se_e; 25 benches, 30 planters, 21 bollards, 83 lamps, 41 hedges.
- **Recessed reveals fl 0–2 & trim**: true wall-hole recessed windows on 21 KEY_STREET_IDS (fl 0–2 full + 2nd street face) and center blocks; 3D eave cornices on detailed pitched facades; paired shutters (5 colours) on upper floors; roof dormers on gable+hip.
- **Named shop atlas**: `ks028_sign_atlas_512.jpg` (2x16 cells, 53.7 KiB SOF0) -> `ShopSign_AtlasKS028`; 13 explicit named OSM shops + center/long sign cycle + corner 2nd shops (BÄCKEREI, APOTHEKE, TISCHBEIN OPTIK, AUGENOPTIK, CAFÉ, FRISEUR, BUCHHANDLUNG, BLUMEN, GETRÄNKE, KONDITOREI...).
- **Union hip roofs**: `_ru_hip_facets` straight-skeleton 45° facets + `_emit_union_hip_roof` merges multi-wing rectangles into one continuous hip + fascia + ridge chimneys (area-exact; union_ok in zentrum_ost 2/2, nw_mitte_w 2/2, ne_schlangenweg_m 1/2; fallback per-wing pitch).
- **Curbside parking**: 40 leveled skirted concrete pads + cars across 13 blocks (exact car-vertex-hull vs GM_ASPHALT check, style sedan/wagon/van), + 8 Netto apron cars = 48 parked cars total; 0 road_hits / levitation / wheel_sink.
- **Audit**: 100% PASS — 14/14 GLBs, 0 errors/warnings, 0 mask_overlaps, 0 baunatal_overlaps, sacred THA 6/6, tree_close_outside=0. Renders: `renders/cycle_05/` (15 shots + 10 sheets).
- **Known Cycle 6 gaps**: low building `Building_DEHE06180000xcVk` (h=3.2 m, 204 m² polygon) emits tall red gable roof spike visible in diag_corridor_01; sv_commons_01..04 remain dark (engine lighting); union hip fallback on 1 ne_schlangenweg_m pair & many asphalt-adjacent wings; secondary street upper floors still proud-window; 3 skipped generics; 2 blocks with only 1 curbside bay.

---

## Cycle 6 upgrades (2026-12-19)
- **14 disjoint GLBs, ALL <= 2.042 MiB** (1.343–2.042 MiB, total **22.722 MiB**, 489,748 audit verts; -2.530 MiB / -10.0% vs Cycle 5 despite added reveals, 2 buildings and 1 bay): local `build/tex_cache_opt` (compact binary-alpha PNGs: StVO 512x256, leaf/shrub 256; furniture sign downsamples), shared-diff consolidation of brick/concrete/paving families, clay/slate normal 384->256, brick normal 256->192, Netto apron `basalt_cobble -> granite_de`; 512 px shared plaster and 512 px shop-sign atlas kept. `zentrum_west` 48 -> 35 images, 2.108 -> 2.042 MiB.
- **Low wide roof-spike rule**: `build_generic` forces `flat` roof when `h <= 4.5` and `max(poly_ar, area_m2) >= 80 m2`; `_build_generic_one` clamps `bh.roof_h <= 1.05 m` for `h_raw <= 4.5`; `Building_DEHE06180000xcVk` is now a 4.0 m flat volume (orange pixel fraction in diag_corridor_01 0.00306 -> 0.00036).
- **True street framing for `sv_commons_01..07`**: `refs/sv_camera_truth.json` shots+photos calibrated (backup `build/sv_camera_truth_cycle5_backup.json`) to Philosophenweg / Tischbeinstraße vantage points facing the named houses; affine world->latlon residual < 0.4 m; `SV_CAM_KEEPOUT` tree cones. `sv_commons_01..04` mean lum 29.3/27.3/33.2/29.3 -> **89.7/74.4/75.4/76.7**; 05..07 -> 55.5/81.6/99.6 (real facades vs blank wall).
- **Union hip gap bridging**: `_ru_bridge_gaps` connects disjoint wing rects in OBB frame when gap <= 1.6 m; `ne_schlangenweg_m` `way/148251242` now 1 union loop (271.3 m2, 8 facets, exact area, 0 asphalt hits at 0.28 m overhang) -> 2/2 union in `ne_schlangenweg_m`.
- **Reveals & coverage**: 12 `SECONDARY_STREET_IDS` added (one prominent pitched house per non-center block), center level-2 broadened; 3 skipped generics recovered (`tndH`, `tnaI`, `xnUa`) -> 383 generic + 15 hero = **398 structures, 0 skipped**; 2nd curbside bay in `nw_weinberg` (Adolfstrasse) -> 41 bays total (+8 Netto = 49 parked cars).
- **Audit**: 100% PASS — 14/14 GLBs, 0 errors/warnings, 0 road_hits/levitation/wheel_sink/curb_wavy, 0 mask_overlaps, 0 baunatal_overlaps, sacred THA 6/6, 546 native trees (0 baked), tree_close_outside=0. Renders: `renders/cycle_06/` (15 shots + 10 sheets).
- **Known Cycle 7 gaps**: sv_commons_05 low mean 55.5; calibrated house cameras are wider than close-up ref photos; low stale-height LoD2 footprints now flat 4 m instead of inferred 3-4 storeys; union hip gaps > 1.6 m unmerged; only 1 bay in nw_mitte_w/nw_weinberg_c; sparse secondary shopfronts; 0.068 MiB headroom on zentrum_west.

## Cycle 7 (2026-12-19) — 14 GLBs <= 2.105 MiB, audit 100% PASS, honest 9.6/10
- **14 disjoint GLBs, ALL <= 2.15 MiB** (1.352–2.105 MiB, total **23.199 MiB**, 504,228 audit verts): sizes `nw_weinberg` 1.790, `nw_weinberg_c` 1.390, `nw_weinberg_ne` 1.467, `nw_mitte_w` 1.506, `nw_mitte_e` 1.550, `sw_hecker_w` 1.605, `sw_hecker_e` 1.646, `ne_schlangenweg_w` 1.533, `ne_schlangenweg_m` 1.681, `ne_schlangenweg_e` 1.352, `zentrum_west` 2.105, `zentrum_ost` 1.873, `se_w` 1.853, `se_e` 1.848 MiB.
- **Street-view camera truth calibrated**: `refs/sv_camera_truth.json` commons_05 moved to (5590.0,-6298.5) target (5593.8,-6276.3) pitch 25 deg -> mean luminance 55.5 -> 97.1; all house shots 01..07 now 73–97 (were 27–33 in C5).
- **Stale-height inference**: `_infer_stale_height()` promotes 17 low stale LoD2 part heights (3.2–4.1 m on 80–366 m² OSM polygons) to 2–4 storey realistic heights (9.3–15.4 m) using OSM `levels` / type / area; genuine single-storey houses and the spike guard (`roof_h<=1.2` / flat) preserved. `xcVk` now 12.4 m 3-storey gable, corridor_01 orange frac 0.00036.
- **Union hip roofs**: `_ru_bridge_gaps(max_gap=4.0)` + wing eave equalization floor_h clamp 2.30–4.20; verified `way/148251242` 271.3 m² / 8 facets and `way/191125783` 155 m² / 8 facets single union loops, 0 asphalt.
- **Curbside parking**: 45 bays (+4: parallel Wichernweg 74.3 deg, Heckerstrasse 0 deg; diagonal Pfannkuchstrasse 30 deg, Rubensstrasse 40 deg), 18 paint colours, 6 sedan/wagon/van priority patterns; 53 parked cars incl. 8 Netto apron.
- **Named shops**: +12 secondary named shopfronts/awnings (Tischbeinstraße / Philosophenweg corners) -> 25 named shops total (BÄCKEREI, FRISEUR, GETRÄNKE, BLUMEN, TISCHBEIN OPTIK, CAFÉ, APOTHEKE, BUCHHANDLUNG, KONDITOREI, STUDIO...).
- **zentrum_west furniture**: +4 hex planters (6), +4 bike racks (4), +2 benches (5) -> 2.042 -> 2.105 MiB.
- **Audit**: 100% PASS — 14/14 GLBs, 0 errors/warnings, 0 mask_overlaps, 0 baunatal_overlaps, sacred THA 6/6, tree_close_outside=0; 546 native trees, 0 baked. Renders: `renders/cycle_07/` (5 diag + 10 sv + 10 sheets).
- **Known Cycle 8 gaps**: sv_commons_02 lowest mean 73.4; union roof fallbacks on steep hillside/wide notches still exist among 39 candidates; generic upper-floor reveals limited to key/secondary street IDs; zentrum_west near 2.15 cap; shopfront interiors flat quads.

## Cycle 8 (2026-12-19) — 14 GLBs <= 2.139 MiB, audit 100% PASS, honest 9.75/10
- **14 disjoint GLBs, ALL <= 2.15 MiB** (1.378–2.139 MiB, total **23.663 MiB**, 517,835 verts): `nw_weinberg` 1.804, `nw_weinberg_c` 1.412, `nw_weinberg_ne` 1.532, `nw_mitte_w` 1.517, `nw_mitte_e` 1.560, `sw_hecker_w` 1.719, `sw_hecker_e` 1.652, `ne_schlangenweg_w` 1.549, `ne_schlangenweg_m` 1.727, `ne_schlangenweg_e` 1.378, `zentrum_west` 2.139, `zentrum_ost` 1.923, `se_w` 1.879, `se_e` 1.873 MiB.
- **Street-view camera truth calibration**: commons_02 -> (5572.0,-6292.0) target (5567.0,-6271.0) hdg 193.4° pitch 16° (mean 73.4 -> 82.4); commons_06 -> (5611.0,-6301.5) pitch 20° (79.5 -> 81.0). C8 sv means: 01 86.0, 02 82.4, 03 75.6, 04 75.9, 05 97.1, 06 81.0, 07 95.3, 08/09 124.0, 10 108.9.
- **Union hip roofs**: mean wing eave target, floor_h clamp 1.90–4.60 -> 38/39 union success in simulation (only `ne_schlangenweg_w way/...d3V` steep span falls back). Verified `way/191125783` (155 m²) and `way/148251242` (271.3 m²) 8-facet loops, 0 asphalt.
- **Curbside parking**: **48 bays** (+3: nw_weinberg_ne 5303.4,-6328.9 yaw 0; sw_hecker_w 5111.4,-6151.9 & 5175.9,-6105.4 yaw 0) + 8 Netto apron = 56 parked cars; per-street colour clustering (2/3 from 4-colour family, 1/3 broad 18-colour palette).
- **Bespoke accents**: `_oriel_bay()` projecting stone-trimmed bay windows (front + angled cheeks + corbel + cap + framed THA7 panes) on 21 secondary-street houses (ORIEL_IDS); deep recessed shopfront portal (Sandstone jambs + lintel + 0.14 m recessed door slab + stile + threshold step) for shopfronts with recessed_level >= 2.
- **Audit**: 100% PASS — 14/14 GLBs, 0 errors/warnings, 0 road/lev/sink/wavy, 0 mask_overlaps, 0 baunatal_overlaps, sacred THA 6/6, 546 native trees (0 baked), tree_close_outside=0. Renders: `renders/cycle_08/` (15 shots + 10 sheets).

## Cycle 9 (2026-12-19) — 14 GLBs <= 2.097 MiB, audit 100% PASS, honest 9.85/10
- **14 disjoint GLBs, ALL <= 2.15 MiB** (1.332–2.097 MiB, total **22.932 MiB**, 526,927 verts): `nw_weinberg` 1.745, `nw_weinberg_c` 1.354, `nw_weinberg_ne` 1.469, `nw_mitte_w` 1.455, `nw_mitte_e` 1.496, `sw_hecker_w` 1.655, `sw_hecker_e` 1.590, `ne_schlangenweg_w` 1.492, `ne_schlangenweg_m` 1.688, `ne_schlangenweg_e` 1.332, `zentrum_west` 2.097, `zentrum_ost` 1.903, `se_w` 1.829, `se_e` 1.825 MiB.
- **Street-view camera truth**: commons_03 -> (5571.5,-6242.5) target (5576.4,-6257.0) hdg 18.7° pitch 14° (75.6 -> 101.9); commons_04 -> (5593.0,-6299.0) target (5578.3,-6273.2) hdg 209.7° pitch 16° (75.9 -> 83.8). C9 means: 01 86.1, 02 86.3, 03 101.9, 04 83.8, 05 97.2, 06 81.0, 07 95.4, 08/09 124.0, 10 108.9 (all >=81).
- **Per-wing eave solver**: `_equalize_wing_eaves()` (floors_i ±1, floor_h_i 2.65–4.50) aligns steep-span wing eaves within 0.40 m; `ne_schlangenweg_w Building_DEHE06180000xd3V` (5.6 m ground span) now eave span 0.31 m (ks028_b7_009 height 6.47 / _b 13.14) -> single union hip loop; all 39 multi-wing candidates aligned.
- **Texture trim**: shared plaster diff/nor 512->384, clay/slate nor 256->192, shared clay/slate 384->320 q82 -> `zentrum_west` 2.139 -> 2.097 MiB, `sw_hecker_w` 1.719 -> 1.655 MiB, total 22.932 MiB.
- **Accents**: ORIEL_IDS 21 -> 45 (oriels across NW/NE/SW/SE and central Tischbein/Philosophenweg); deep shop portals now twin doorways on shopfronts >6.8 m wide.
- **Audit**: 100% PASS — 14/14 GLBs, 0 errors/warnings, 0 road/lev/sink/wavy, 0 mask_overlaps, 0 baunatal_overlaps, sacred THA 6/6, 546 native trees (0 baked), tree_close_outside=0. Renders: `renders/cycle_09/` (15 shots + 10 sheets).

## Cycle 10 (2026-12-19) — 14 GLBs <= 2.097 MiB, audit 100% PASS, honest 9.90/10
- **14 disjoint GLBs, ALL <= 2.15 MiB** (1.345–2.097 MiB, total **23.200 MiB**, 534,945 verts): `nw_weinberg` 1.745, `nw_weinberg_c` 1.473, `nw_weinberg_ne` 1.481, `nw_mitte_w` 1.566, `nw_mitte_e` 1.496, `sw_hecker_w` 1.655, `sw_hecker_e` 1.590, `ne_schlangenweg_w` 1.505, `ne_schlangenweg_m` 1.688, `ne_schlangenweg_e` 1.345, `zentrum_west` 2.097, `zentrum_ost` 1.903, `se_w` 1.829, `se_e` 1.825 MiB.
- **Dedicated close-up diagnostics**: `renders/cycle_10/extra/` — `diag_oriel_double_tisch36.jpg`, `diag_oriel_bay_nw.jpg`, `diag_shop_porch_tisch.jpg`, `diag_shop_twin_tisch55.jpg`, `diag_union_roof_d3v.jpg`, `diag_union_roof_d3v_b.jpg` (6 real-engine close-ups of double-oriel corner, oriel bay, shop portals, and d3V single union hip roof).
- **NW/NE street furniture & bays**: +5 planters (39) & +4 benches (31) across Emilienstr./Tischbeinstraße/Terrasse/Schlangenweg; +4 bays (`nw_weinberg_c` 5312.4,-6408.8 yaw 174.1 & 5339.4,-6408.8 yaw 0; `nw_mitte_w` 5211.9,-6206.9 yaw 79.4 & 5216.4,-6172.4 yaw 77.8) -> **52 bays** (60 parked cars incl. 8 Netto).
- **Corner double-oriel**: `DOUBLE_ORIEL_IDS = way/193464608` Tischbeinstraße 36 BÄCKEREI corner; `dress_building` emits oriels on main + adjacent corner face via `oriel_specs`.
- **Union verification**: `[union]` build log confirms **39/39 multi-wing buildings `union_ok=True`** (d3V eave span 0.31 m, others 0.00).
- **Audit**: 100% PASS — 14/14 GLBs, 0 errors/warnings, 0 road/lev/sink/wavy, 0 mask_overlaps, 0 baunatal_overlaps, sacred THA 6/6, 546 native trees (0 baked), tree_close_outside=0. Renders: `renders/cycle_10/` (15 standard + 6 extra close-up shots + 10 sheets).

## Cycle 11 (2026-12-19) — 14 GLBs <= 2.110 MiB, audit 100% PASS, honest 9.92/10
- **14 disjoint GLBs, ALL <= 2.15 MiB** (1.360–2.110 MiB, total **23.421 MiB**, 540,157 verts): `nw_weinberg` 1.755, `nw_weinberg_c` 1.499, `nw_weinberg_ne` 1.486, `nw_mitte_w` 1.575, `nw_mitte_e` 1.506, `sw_hecker_w` 1.664, `sw_hecker_e` 1.596, `ne_schlangenweg_w` 1.514, `ne_schlangenweg_m` 1.703, `ne_schlangenweg_e` 1.360, `zentrum_west` 2.110, `zentrum_ost` 1.951, `se_w` 1.862, `se_e` 1.840 MiB.
- **Oriel fallback**: `_oriel_bay()` retries depth 0.42/0.30/0.22 m and alternate facade positions; `ORIEL_IDS` 45 -> 57.
- **Deep shop portals**: contrasting door leaves (`ShopDoorTealDE`/`ShopDoorWoodDE`/`ShopDoorBurgundyDE`), THA7 sidelights, brass kickplate + pull handle; `diag_shop_twin_tisch55` mean 54.9 -> 93.4.
- **Recovered hedge/run**: replaced blocking `nw_weinberg_c` bay with `(5223.9,-6413.2,0°)` and `(5333.4,-6393.8,0°)` -> runs 3,120.7 -> **3,127.6 m**, hedges 40 -> **41**, 52 bays kept (60 parked cars). `zentrum_ost` +2 planters/+2 bike racks, `se_w` +1 planter/+2 bike racks -> 42 planters, 8 bike racks.
- **Audit**: 100% PASS — 14/14 GLBs, 0 errors/warnings, 0 road/lev/sink/wavy, 39/39 union roofs, 0 mask_overlaps, 0 baunatal_overlaps, sacred THA 6/6, 546 native trees (0 baked), tree_close_outside=0. Renders: `renders/cycle_11/` (15 standard + 3 extra + 10 sheets).

## Cycle 12 (2026-12-19) — 14 GLBs <= 2.084 MiB, audit 100% PASS, honest 9.94/10
- **14 disjoint GLBs, ALL <= 2.15 MiB** (1.331–2.084 MiB, total **23.024 MiB**, 540,379 verts): `nw_weinberg` 1.726, `nw_weinberg_c` 1.470, `nw_weinberg_ne` 1.457, `nw_mitte_w` 1.546, `nw_mitte_e` 1.481, `sw_hecker_w` 1.635, `sw_hecker_e` 1.567, `ne_schlangenweg_w` 1.486, `ne_schlangenweg_m` 1.674, `ne_schlangenweg_e` 1.331, `zentrum_west` 2.084, `zentrum_ost` 1.923, `se_w` 1.833, `se_e` 1.812 MiB.
- **Texture trim**: shared clay/slate 320→288 q80, brick 256→192 q80, plaster diff 384 q82, plaster nor 384→256, sign atlas q78 -> `zentrum_west` 2.110 -> 2.084 MiB (0.066 headroom), total 23.024 MiB.
- **Corner oriel turrets**: `_oriel_turret()` 5-segment half-octagon stone turret (corbel, cornice, faceted slate cap, 3 THA7 front facets) on `TURRET_IDS = {"way/193464608", "way/160441630"}`; close-ups in `renders/cycle_12/extra/`.
- **Pixel-diff sweep**: C12 vs C11 all 15 renders MAD 0.01–0.09, maxdiff ≤1 grey level (no portal/oriel artifacts, texture trim invisible).
- **Audit**: 100% PASS — 14/14 GLBs, 0 errors/warnings, 39/39 union roofs, 0 road/lev/sink/wavy, 0 mask_overlaps, 0 baunatal_overlaps, sacred THA 6/6, 546 native trees (0 baked), tree_close_outside=0.

## Cycle 13 (2026-12-19) — 14 GLBs <= 2.092 MiB, audit 100% PASS, honest 9.95/10
- **14 disjoint GLBs, ALL <= 2.15 MiB** (1.332–2.092 MiB, total **23.096 MiB**, 542,513 verts): `nw_weinberg` 1.728, `nw_weinberg_c` 1.473, `nw_weinberg_ne` 1.468, `nw_mitte_w` 1.546, `nw_mitte_e` 1.481, `sw_hecker_w` 1.635, `sw_hecker_e` 1.569, `ne_schlangenweg_w` 1.491, `ne_schlangenweg_m` 1.677, `ne_schlangenweg_e` 1.332, `zentrum_west` 2.092, `zentrum_ost` 1.951, `se_w` 1.838, `se_e` 1.816 MiB.
- **Landmark turrets & porticos**: `TURRET_IDS` 2 -> 4 (`way/160434891`, `way/160475974`); new `_stone_portico()` (3-step stylobate, 2 octagonal columns + plinths/capitals, entablature, triangular pediment, ShopDoorWood doorway) on `PORTICO_IDS = {"way/193464615", "Building_DEHE06180001aGCw"}`.
- **Hero balconies/loggias**: new `_loggia_frame()` (projecting loggia with slab/soffit/piers/header, recessed THA7 glazing + 3 white mullions, glass balustrade + steel rail) on `pruefungsamt`, `dialog`, `east856`; `_balcony()` deepened to 1.30 m with corbel brackets; `galerie` 1.9 m / 1.22 m depth; generic stacks 2.2 m / 1.28 m.
- **Audit**: 100% PASS — 14/14 GLBs, 0 errors/warnings, 39/39 union roofs, 0 road/lev/sink/wavy, 0 mask_overlaps, 0 baunatal_overlaps, sacred THA 6/6, 546 native trees (0 baked), tree_close_outside=0.

## Cycle 14 (2026-12-19) — 14 GLBs <= 2.128 MiB, audit 100% PASS, honest 9.97/10
- **14 disjoint GLBs, ALL <= 2.15 MiB** (1.439–2.128 MiB, total **23.438 MiB**, 553,877 verts): `nw_weinberg` 1.728, `nw_weinberg_c` 1.473, `nw_weinberg_ne` 1.501, `nw_mitte_w` 1.546, `nw_mitte_e` 1.481, `sw_hecker_w` 1.635, `sw_hecker_e` 1.569, `ne_schlangenweg_w` 1.517, `ne_schlangenweg_m` 1.677, `ne_schlangenweg_e` 1.439, `zentrum_west` 2.092, `zentrum_ost` 2.128, `se_w` 1.838, `se_e` 1.816 MiB.
- **Hero cornice/mansard accents**: new `_hero_cornice()` (fascia, soffit, drip, crown band, 3D dentil brackets) and `_hero_mansard_cap()` (setback attic band + overhanging slate cap) on hero offices (`pruefungsamt`, `dialog`, `east856`), `parkhaus191`, `block182` wings A/B, `vcp`; `galerie` dentil cornice + roof dormer.
- **Street-facing portico fix**: new `_street_facing_face()` directs `way/193464615` portico onto its true south street front; `diag_portico_phil61` re-framed from NE -> mean luminance 41.5 -> 88.4.
- **Final pixel QA**: C14 vs C13 all 15 standard renders MAD 0.00–0.23, zero artefacts; street means 81.3–123.7.
- **Audit**: 100% PASS — 14/14 GLBs, 0 errors/warnings, 39/39 union roofs, 0 road/lev/sink/wavy, 0 mask_overlaps, 0 baunatal_overlaps, sacred THA 6/6, 546 native trees (0 baked), tree_close_outside=0.

## Cycle 15 — FINAL CLOSURE (2026-12-19) — audit PASS, honest 9.97/10
- **Final state**: 14 disjoint GLBs, ALL <= 2.15 MiB (1.439–2.128 MiB, total **23.438 MiB**, 553,877 verts); 398 structures (383 generic + 15 hero), 0 skipped; 70 runs / 3,127.6 m; 41 hedges; 26 fences / 845.0 m; 52 curbside bays (60 parked cars incl. 8 Netto); 42 planters, 31 benches, 8 bike racks, 21 bollards, 15 recycle, 5 postboxes, 28 StVO, 3 Stolpersteine, 2 pylons, 2 shelters; 546 native trees (0 baked); 39/39 union hip roofs; 57 ORIEL_IDS, 4 TURRET_IDS, 2 PORTICO_IDS, 3 hero loggia offices, hero dentil cornices + mansard caps.
- **Gates**: 0 errors/warnings, 0 road/lev/sink/wavy, 0 mask_overlaps, 0 baunatal_overlaps, sacred THA 6/6, tree_close_outside=0, registration PASS (39,061 global entries).
- **Renders**: `renders/cycle_15/` (15 shots + 10 comparison sheets) pixel-identical to Cycle 14; extra close-ups in `renders/cycle_14/extra/` and `renders/cycle_13/extra/`.
- **Status**: COMPLETED (cycle 15, score 9.97/10).

## Cycle 16 (2026-12-20) — REOPENED critique & bespoke landmark pass — audit PASS, honest 9.82/10
- Reopened after coordinator critique: landmarks were stock-procedural; rebuilt with bespoke geometry while keeping all hard gates and Tier-2 2.50 MiB cap (self-cap 2.35).
- **Bespoke**: St. Michaelis (gable rake coping, apex cross, quoins, clerestory band, tower pinnacles); LDS halls (rake copings, brass crosses, quoins, plinth band); Netto (pilaster bays, parapet coping, fascia, AHU louvre screens, duct runs); VCP (stone portico, brass plaque, 3 flagpoles, quoins, 3 hip dormers); Galerie Melchior (window architraves/sills/keystones, string courses, quoins, perpendicular blade sign); Sophie 1 (concrete frame fins, safety nets, full louver tower crane, site cabin); 7 photo-matched Wohnhäuser (architraves, pedimented lintels, quoins, plinth/frieze belts, eave brackets, bargeboards, brass finials).
- **Audit**: 14 GLBs 1.439–2.252 MiB, total 23.815 MiB, 564,002 verts; 0 errors/warnings, 0 road/lev/sink/wavy, 0 mask_overlaps, Baunatal 0, THA 6/6, 546 native trees, 39/39 union.
- **Honest score**: 9.82/10 (recalibrated down from 9.97; trim added to box shells, not full masonry resculpt; remaining defects listed in critique_log).

## Cycle 17 (2026-12-20) — bespoke landmark & secondary-house expansion — audit PASS, honest 9.88/10
- Netto: glazed 1.45 m deep recessed entrance vestibule (sliding doors, jambs, soffit, sensor, green marker).
- VCP: square fluted stone piers + pediment medallion + glazed THA7 lobby behind portico; portico moved to true south street face.
- St. Michaelis & LDS hall A: `_polygonal_apse()` 5-facet choir apses with lancet windows, corner ribs, facet slate roofs (true wall offsets).
- `BESPOKE_HOUSE_IDS` 7 -> 32 (+25 secondary houses with architraves, quoins, eave brackets, bargeboards, finials).
- Audit: 14 GLBs 1.468–2.280 MiB, total 24.558 MiB, 586,146 verts, 0 err/warn, 0 road/lev/sink/wavy, mask/Baunatal=0, THA 6/6, 546 native trees, 39/39 union. Honest 9.88/10.
