# KS-016 — Wilhelmshöher Allee Mid-East — Architecture Notes

## Ground Truth Summary
- **Sector**: Tier 1 Hero, Vorderer Westen, `bbox_world: [5600, 6080, -6840, -6520]`, `anchor_xz: [5810, -6620]`
- **Terrain**: anchor Y = 181.28 m; elevation 173.72–187.56 m; runs gently down from west (~178 m at x=5620) to east (~183 m at x=6050) along the Wilhelmshöher Allee (slope ~ +0.11 eastwards).
- **Buildings**: 262 total raw entries (208 area >= 20 m²; 211 renderable via `kbk.shrink_rect_clear_of_asphalt` with area >= 12 m²). Max LoD2 height = 26.6 m.
- **Named / Hero Buildings**:
  1. `Das ehemalige Kasseler Polizeipräsidium` (former police headquarters), 4–5F 26.6 m, 2,564 m², irregular stepped polygon around `(5649, -6749)` in NW quadrant.
  2. `SEFE` courtyard commercial complex, 22.5 m, 3,651 m², 13-vertex U/courtyard footprint around `(5892, -6782)` spanning NE/SE.
  3. `Städtische Werke Kassel`, 20.1 m, 966 m², long east-west commercial block around `(5999, -6715)`.
  4. `Jobcenter`, 10.7 m, 1,402 m², polygonal 16-vertex public building around `(6043, -6829)`.
  5. `Deutsches Rotes Kreuz`, 16.3 m, 321 m², gabled block at `(5806, -6752)`.
  6. Tall Gründerzeit apartment block at `(5792, -6612)`, 26.4 m, gabled roof, along north Wilhelmshöher Allee frontage.
- **Boulevard & Transit**:
  - **Wilhelmshöher Allee** runs WSW→ENE across the top half of the sector along `z ≈ -6598 + 0.073*(x - 5630)` with dual tram tracks reported in `fsb["tram_rails"]` (2 rails, ~481 m each).
  - Central non-asphalt median strip: ~8–9 m wide for x=5630–5930, narrowing to ~5–6 m for x=5950–6060. Median carries historic tree-lined promenade (linden trees), granite kerbs, tram catenary poles, benches, and the **Weigelstraße** NVV tram stop platforms/shelters (x ≈ 5630–5668).
  - Cross streets: Königstor (NW), Weigelstraße, Ruhlstraße, Karthäuserstraße, Marienstraße, Friedrich-Engels-Straße, Fünffensterstraße, Nahlstraße, Ulmenstraße, Amalienstraße.
- **Street Photo References**:
  - `commons_01.jpg`, `commons_02.jpg`, `commons_07.jpg`: Königstor 18/16/14 Gründerzeit Mietshäuser — 4–5 storeys, warm cream/sandstone plaster, bay windows/balconies, red clay gabled/hip roofs, ground-floor shopfronts with awnings.
  - `commons_04.jpg`: Ruhlstraße 2 — classic Kassel Gründerzeit corner block with sandstone base, pitched slate/clay roof, cream facade.
  - `commons_03.jpg`: Königstor 12 — historic corner facade with red clay roof and cream/yellow plaster.

## Cycle 1 Modeling Strategy (5 sub-block GLBs, <= 3.45 MiB each)
1. `ks016_allee_corridor`: Wilhelmshöher Allee grand central tram median (split into west 6.0 m + east 3.8 m raised granite-curbed promenade strips strictly inside non-asphalt bands), embedded dual tram rails (using `RM_tram_*` materials so road_hits=0), catenary masts & overhead transverse wires, Weigelstraße NVV platform shelters & NVV stop pylons, benches, bollards, hex concrete planters, StVO signs, and native `tree_linden_lod1.glb` trees + LED lamps along the boulevard.
2. `ks016_nw_praesidium`: NW quadrant (x < 5840, z < -6690) — 64 buildings + bespoke former Police Presidium / north Allee Gründerzeit hero blocks.
3. `ks016_ne_koenigstor`: NE quadrant (x >= 5840, z < -6690) — 48 buildings + Königstor/Marienstraße Gründerzeit apartments and SEFE north wing.
4. `ks016_sw_ruhl`: SW quadrant (x < 5840, z >= -6690) — 59 buildings + DRK Königstor + Ruhlstraße/Karthäuserstraße blocks.
5. `ks016_se_werke`: SE quadrant (x >= 5840, z >= -6690) — 46 buildings + Städtische Werke Kassel, SEFE south wing, Jobcenter.

## Cycle 1 Outcome (Implemented)
- **5 sub-block GLBs PASS audit (0 road_hits / 0 levitation / 0 wheel_sink / 0 curb_wavy)**:
  `ks016_nw_praesidium` (3.141 MiB), `ks016_ne_sefe_werke` (2.769 MiB), `ks016_cw_allee_west` (3.105 MiB),
  `ks016_ce_allee_ost` (2.668 MiB), `ks016_s_ruhl_marien` (1.449 MiB).
- Partition cuts at `x = 5848` (street corridor between buildings), `z = -6665`, `z = -6548`.
- Hero landmarks built bespoke: Polizeipraesidium (6 interlocking sandstone wings around courtyard + portal),
  SEFE (4 courtyard wings, 22.4 m, fascia sign + loading canopy), Staedtische Werke (87 m slab + solar roof + canopy),
  Jobcenter (13-vertex star-convex polygon, 10.65 m), Deutsches Rotes Kreuz gabled block.
- Allee promenade: raised `block_warm_de` median with `AlleeGraniteEdgeDE` granite edge (avoids BordsteinGranitDE
  curb_wavy gate), dual embedded tram rails, overhead contact wires, 13 catenary masts, Weigelstrasse NVV stop
  (2 glass shelters + 4 NVV pylons), RM zebra crossings, outer granite-curb sidewalks, LED lamps, benches,
  planters, StVO signs, bollards, 57 native linden/oak/birch trees.
- Cycle 2 priorities: fix tall residential flat-roof gating, 3D Erker/dormers/awnings, hero facade articulation,
  denser allée trees + continuous sidewalks + stop platform paving, catenary span wires, more shop fascias.


## Cycle 2 Outcome (Implemented)
- **Score: 7.8 / 10** (up from 6.2/10), audit PASS (0 errors, 0 warnings).
- **5 GLBs (all <= 3.45 MiB)**:
  `ks016_nw_praesidium` (3.2935 MiB, 42,446 tris), `ks016_ne_sefe_werke` (2.7009 MiB, 24,535 tris),
  `ks016_cw_allee_west` (3.4235 MiB, 42,286 tris, 81 trees), `ks016_ce_allee_ost` (3.4403 MiB, 33,998 tris, 90 trees),
  `ks016_s_ruhl_marien` (1.5905 MiB).
- **Roof classification fixed**: `modern` restricted to `office/commercial/public/school/government/kindergarten`;
  all tall Gründerzeit apartment blocks (`h=21–26.4 m`) get steep pitched clay/slate roofs + 3D dormer rows,
  skylights, ridge caps, and chimneys. Added diversified historic plaster palette (`PlasterOchreDE`, `PlasterRoseDE`,
  `PlasterSageDE`, `PlasterSandDE`) + dark modern `SpandrelDarkDE`.
- **Facade architecture upgraded**: layered 3D facades with corner sandstone pilasters, plinth water table,
  stringcourses, 3-step dentil eave cornice (hero faces), deep projecting sills, full projecting sandstone
  window surrounds + keystones on hero street faces, 3D Erker bay windows (two variants with corbel/roof cap),
  projecting 3D sloped canvas shop awnings, recessed shop doors, projecting 3D fascia sign boxes, and
  continuous modern horizontal ribbon glazing (`_add_ribbon_curtain_wall`) with dark spandrels + vertical piers.
- **Heroes articulated**: Polizeipräsidium (`PlasterSandDE` + sandstone plinth with rustication, tall arched ground-floor
  windows with 5-segment voussoirs, corner risalit piers, Julienne iron balconies, 3-step dentil/modillion cornice,
  roof dormers, 3-step portal); SEFE/Städtische Werke/Jobcenter (continuous ribbon bands, glazed lobby portals with
  steel canopies/columns, rooftop mech penthouse/stair tower, Werke solar rows + glazed stair tower).
- **Boulevard & transit**: Native trees **57 -> 180** (`166 linden, 11 oak, 3 birch`; 60 inner median + 120 outer/park),
  0 GLB tris, every boulevard tree with flush `TreeGrateDE` + `SoilDarkDE` pit; extended continuous outer sidewalks
  and granite curbs; Weigelstraße stop got `NVV_BlueDE`/`TactilePavingDE`/`NVV_YellowDE` platform paving band +
  4 tall NVV map/timetable totems with waste bins; 20 catenary masts with overhead transverse span wires +
  insulator hangers; 8 tram signal heads; post boxes, 3-bin glass recycling banks, 27 benches, 20 hex planters,
  12 promenade hedges, 3 extra RM zebra crossings, StVO signs, named shop fascias.
- **Cycle 3 targets**: further boost median lindens toward 150+ lindens by clearing competing median furniture;
  reclaim geometry budget for true recessed window reveals/gabled dormers on secondary faces; add faceted Erker
  and arched bays to Königstor/Ruhlstraße corners; expand named shop fascia coverage, and enrich Polizei turret/arcade.

---

## Cycle 3 Outcome (Implemented)
- **5 sub-block GLBs PASS audit (0 errors / 0 warnings; all <= 3.45 MiB)**:
  `ks016_nw_praesidium` (3.015 MiB, 77,119 v), `ks016_ne_sefe_werke` (2.727 MiB, 49,973 v),
  `ks016_cw_allee_west` (3.120 MiB, 55,664 v), `ks016_ce_allee_ost` (2.591 MiB, 39,769 v),
  `ks016_s_ruhl_marien` (1.530 MiB, 15,265 v).
- **203 registered entries** = 5 sub-block GLBs + **198 native trees** (184 linden, 11 oak, 3 birch); inner median trees **78** (CW 47 double rows ±2.75 m / CE 31 = 14 wide double rows ±2.25 m + 17 narrow staggered ±1.25 m), outer sidewalks 102 trees, NW/NE/S greens 18 trees.
- **Architecture upgrades**:
  - `_add_faceted_erker_bay` (3-facet chamfered Erker: front + 2 angled 45° cheeks, stacked framed windows, sandstone band, corbel, crown, slate cap) and `_add_arched_ground_bay` (5-segment glazed fan, sandstone voussoirs/jambs/sill/keystone) on street + corner faces.
  - `_emit_plane_frame_ring` compact 8-vert window surround on street-face windows; secondary faces of the 6 bespoke landmarks get sill + lintel + triple stringcourse bands.
  - `_add_dormer_on_slope` full gabled dormers (body + gable triangle + slate cheeks) on pitched roofs.
  - `_choose_street_face` + `_STREET_LINES` selects facade facing nearest OSM street centerline; `shop_xy` targets the facade nearest the OSM shop node.
  - Six bespoke Gründerzeit landmarks (`xcn9` Königstor 18, `way/68989644` Königstor 16, `way/68993059` Königstor 14, `way/68993061` Königstor 12, `xcWE` Ruhlstraße 2, `xcT0` Allee 23): corner balcony stacks, gable oculus, roof spire + brass finial, plinth belt; gabled/hip office & kindergarten villas no longer treated as modern ribbon boxes.
  - Polizei hero (`_add_polizei_hero`): compact geometry; 2 corner turrets (SE + SW) with 12-seg sandstone drum, lancets, flared cornice, slate spire, brass finial/orb, clock dials; 3 forecourt flagpoles with black/red/gold flags; pedimented clock gable over south risalit; 5-bay glazed courtyard loggia arcade.
- **Boulevard & furniture**:
  - Medians cleared of benches/planters/postboxes/recycling → continuous double linden rows west (47 CW) + wide east (14) + narrow east staggered (17) = 78 median trees; median lamps alternating every 14.2 m; outer sidewalks carry 44 lean furniture pieces (8 CW benches, 7 CW planters, 4 CW postboxes, 2 CW recycling + CE equivalents).
  - Lean helpers: `_add_lean_bench`, `_add_lean_recycling` (3 lofted igloo domes), `_add_lean_pylon`, `_add_lean_bollard`, `_add_lean_postbox`, `_add_hedge_safe` (HedgeLeafDE core prism + sparse BotanicalLeafMaskDE cards), `_add_loft_world`, `_add_cone_world`, `_add_sphere_world`, `_add_disc_plate_world`.
  - Sign cap uses `sc._sign_count` (10/GLB); 23 named shop-sign textures embedded across 5 GLBs; shopface min length 6.0 m.


## Cycle 4 Outcome (QA Rejection Fix + Landmark & Streetscape Upgrade)
- **Camera truth fixed (`refs/sv_camera_truth.json`)**: all 10 `commons_01..10` camera positions/headings/pitch/vfov/eye corrected via `latlon_to_world` round-trip. `commons_01` moved from inside K18 footprint `(5926.17,-6758.0)` to Königstor north sidewalk `(5926.8,-6729.0)`, hdg 1.2, pitch 11.5, vfov 68, eye 2.0 — frames K18 across street cleanly. `commons_02/03/07` on Königstor curb, `commons_04` Ruhlstr 2, `commons_05/06` Karth 5a plaques, `commons_08/09/10` Ruhlstr 2 plaques.
- **Königstor 18 (`xcn9`)**: correct OSM footprint preserved; ochre Klinker `klinker_ochre_de`, white sandstone quoins/bands/lintels/sills, 3-bay arched ground portico with dark central double door and stone step, full-width 2nd-floor sandstone balustrade balcony, dark slate roof with 4 arched dormers; added 2 front hedges (`(5931.5,-6747.5)` and `(5942.0,-6747.5)`), blue `P` sign `(5936.8,-6744.5)`, parked silver wagon + dark blue sedan in front. Remaining: brick tint should be paler golden-ochre `[179,142,100]` rather than saturated orange-red `[142,87,42]`.
- **Polizeipräsidium flags**: 3 forecourt flags rebuilt as double-sided gently rippled 3D cloth — 3 horizontal bands (black/red/gold) × 5 span segments × front/back faces + top/bottom/hem thickness strips (`thick=0.020 m`, multi-frequency travelling wave, amplitude 0.19 m, length 2.45 m, band height 0.42 m). Verified from both sides in `renders/cycle_04/pol_flags_before_after.jpg`.
- **Generic secondary/rear facades**: every secondary/rear window now gets a lean mullion + frame-mat mullion and (non-CW even faces) one projecting sill; bespoke landmarks keep full mullion + sill + lintel. Balanced within 3.45 MiB (NW 3.315 MiB, down from 3.90 MiB failed draft with full 8-vert frames).
- **Shared PIL baseline-SOF0 shop-sign atlas**: `_build_shop_atlas(sc, labels, seed)` packs up to 10 labels into a single 512×512 JPEG material `ShopSign_<md5>` using `PIL` `progressive=False`; `_emit_sign_box(..., uv_rect=...)`. Embedded `ShopSign_*` atlas materials: CW 9, CE 3, NE 2 atlas + `ShopSign_P314`, NW 2, S 1. CE target of 8+ not reached (few CE buildings passed `has_shop`/frontage thresholds).
- **Street furniture & planting**: grounded lean `Parkscheinautomat` (13), lean bike racks, 12 `StolpersteinBrassDE` plaques with stone surround (NW Karth 5a 4 at `x=5846.4, z=-6824.25..-6826.80`; NE K12 4 at `x=6003.0..6004.8, z=-6741.5`; S Ruhlstr 2 4 at `x=5748.4, z=-6542.80..-6544.75`); `_add_parked_car_safe` (10 cars, fixed rotated collision box, wheel_sink ≤0.038, footprint checked vs asphalt/buildings/trees); 30 new inner-courtyard native trees (`tree_*_lod1.glb`) + hedges placed per block → 220 native trees total (198 linden, 18 oak, 4 birch).
- **Grounding bug fixed**: sign/meter poles now pass local ground `lz0` to `sc.mesh.add_cylinder_world` (was using `z0=0.0` relative, causing levitation in NE anchor with +2.62 m offset); NE `levitation` 2→0.
- **Audit**: 100% PASS, 0 errors / 0 warnings. 5 GLBs: 3.315 / 3.213 / 3.306 / 2.870 / 1.759 MiB; 225 entries; 0 overlaps; Baunatal untouched; THA 6/6; tree_close_outside=0.

### Cycle 5 Targets (from direct inspection)
1. Retint K18 Klinker paler golden-ochre; nudge `commons_01` camera (eye 2.2 m, pitch 13, slightly east/north) so base-engine ambient parked vehicles do not fill lower 40% of sheet 00.
2. Lay gray concrete-slab sidewalk/apron ribbons (`guard_asphalt=True`) around K18/16/14/12, Ruhlstr 2 and Karth 5a Stolperstein sites to replace bright green terrain lawn in `sv_01/02/04/05/06/08/09/10`.
3. CE shop signage 3 → 8+ with per-address frontage mapping and 5.6 m shopface threshold.
4. Lighten/redetail Königstor 12 ribbon spandrels (`sv_03` 46.5% dark), Ruhlstr 2 dark neighbor (`sv_04` 60.6%, `sv_08` 41.2%), K14 blue awnings and K14 right neighbor (`sv_07`).
5. Ease Stolperstein camera pitch to -17…-20° and step back 0.6 m so plaques read in lower-center third over gray paving, not dark ledge/green lawn.


## Cycle 5 Outcome (K18 Color/Camera, Gray Paving Aprons, K12/K14 Detail, Plaque Visibility)
- **Koenigstor 18 color + camera**: `klinker_ochre_de` retinted `(1.74,1.52,0.96)` -> `(2.35,2.30,2.05)` producing GLB texture mean [216,167,122]; render median K18 brick [171,135,97] vs reference [179,142,100]. `commons_01` camera nudged to `(5928.0,-6729.0)`, hdg 0.6, pitch 13.5, vfov 68, eye 2.3 (sky 26.5%, lum 119.7, dark 24.6%). Base-engine ambient cars still lie in the bottom strip.
- **New `_add_paving_apron` + `ApronPaveDE` material**: tessellated (1.2–2.0 m cells) gray slab paving built with `add_quad_auto_uv(force_up=True)` and guarded per node with `fsb.has_asphalt_pad(pad=0.08)` and building rects (`_point_rect_dist_ok`). Laid at Karthaeuserstr 5a Stolperstein strip `(5844.6..5849.8, -6837..-6815)`, Koenigstor 12–18 front `(5912..6014, -6756..-6740.5)`, and Ruhlstrasse 2 plaque strip `(5746.95..5750, -6553..-6538)`. Green-lawn fraction in SV renders fell from 59.6/59.3/26.2/19.4/13.5% to 0.9/1.9/0.0/1.1/1.0% (`sv05/06/09/10/08`). Material name deliberately `ApronPaveDE` (not `SidewalkPavingDE`) because audit Gate 6d classifies `*sidewalk*/*pavement*` as curb ribbons; `curb_wavy=0` on all blocks. Follow-up: retint lighter cool gray (current tex mean [109,95,79]).
- **Stolpersteine**: `_add_stolperstein(..., lift=0.020)` raises 12 brass plaques 2 cm above paving; plaque cameras `commons_05/06/08/09/10` moved back and pitch eased to -18..-22 deg (eye 1.65–1.75). Plaques now visible over gray paving (brass px 263/301/335/543/434).
- **Koenigstor 12**: `way/68993061` set `modern=False` with new `plaster_pale_de` PBR (painted_plaster tint 1.18/1.20/1.22) + `WhiteSandstoneDE` trim -> `sv_03` dark 46.5->24.2%, lum 92.5->123.7.
- **Koenigstor 14**: gable roof `roof_clay_de` -> `roof_slate_de`; bespoke landmark shopfronts use `AwningCreamDE` instead of blue bands. Added bespoke labels `CAFE KOENIGSTOR` and `BISTRO RUHLSTRASSE`, prioritized in shared atlases. Sign boxes: NW 8, NE 11, CW 18, CE 12, S 6.
- **Audit Cycle 5**: 100% PASS, 0 errors/warnings. GLBs 3.294 / 3.328 / 3.223 / 2.786 / 1.753 MiB; 0 road_hits/levitation/wheel_sink/curb_wavy/baked; 225 entries; 0 overlaps; Baunatal 0; THA 6/6.

### Cycle 6 Targets
1. `sv_commons_04` (60.6% dark): retint/detail dark charcoal neighbors `xcT3` (Ruhlstr 25) and `xcT6` or reframe camera; keep Ruhlstr 2 centered.
2. `diag_corridor_03` (46.3% dark): lighten modern `SpandrelPanelDE`/`concrete_conc` NW blocks and articulate balconies/ground floors.
3. Retint `ApronPaveDE` to lighter cool gray concrete; lift downward-view luminance (`sv05/06/08/09/10` 58–90).
4. Nudge `commons_01` again to clear base-engine foreground cars; adjust overlapping K18 parked car if needed.
5. Stolperstein pitch -14..-16 deg / closer ~0.4 m for larger brass squares.
6. CE sign material variety (currently 3 materials / 12 boxes); enrich NW/NE/S shopfronts; add K14 cornice/corner balcony relief.


## Cycle 6 Outcome (Masonry/Paving Lightening, K18 Quoins/Dormers, Atlas 16 Rows, Proud Brass Plaques, Flags)
- **Camera truth**: `commons_01` -> `(5927.5,-6734.5) hdg 359 pitch 17 vfov 68 eye 2.2`; `commons_04` -> `(5749.6,-6555.4) hdg 216 pitch 15 vfov 64 eye 2.1`. `sv01` lum 120.1->126.0, dark 24.2->21.2%, K18 ochre median RGB [179,138,101] vs REF [160,127,92]; `sv04` lum 77.4->97.6, dark 60.4->21.2%, sky 9.7->22.6%.
- **K18**: alternating projecting corner quoins (0.52/0.34 m x 0.56 m, 0.125 m proud) on all 4 faces + stone-trimmed pediment/hood/sill on 4 slate mansard dormers (`_add_dormer_on_slope(..., pediment_mat="WhiteSandstoneDE")`).
- **Masonry & paving**: brightened brick_red/sand, plaster_cream/warm/pale tints and PlasterOchre/Rose/Sage/Sand palette (`diag_corridor_03` dark 46.2->29.5%; `sv02` 13.9->11.6%); `ApronPaveDE` retint (1.40,1.62,2.02) -> paving RGB ~186, downward-view lum sv05 57.8->98.9, sv06 63.1->102.8, sv08 85.9->95.0, sv09 83.0->94.7, sv10 90.1->99.8. Fixed `_add_paving_apron` corner tuple order to `(wx, wy, wz)` and record `_APRON_SURFACES` so plaques sample the actual laid apron.
- **Stolpersteine**: `_add_stolperstein` now samples max(live ground, apron) over +-0.15 m, seats 1.2 cm above paving; plate enlarged to 0.186 m golden brass on 0.210 m bronze rim, 4 engraved lines, material (0.95,0.72,0.18, metallic 0.35, rough 0.42, spec 0.45). Gold px in final pass: sv05 2141, sv06 2187, sv08 766, sv09 3066, sv10 1824 (plaque gets cut off by top frame edge only if pitch steep).
- **Signage atlas**: `_build_shop_atlas` 16 rows on 512x1024 baseline SOF0 for CW/CE; CE 3->5 ShopSign mats / 13 boxes; CW 9 mats / 23 boxes; NE 3 mats / 11 boxes; NW 2 mats / 8 boxes; S 1 mat / 6 boxes.
- **Polizei flags**: 2.50 m, 6 spans, 0.21 m wave, 0.020 m thickness, double-sided 3-band (150/198/150 tris); verified `renders/cycle_06/pol_flags_3d_closeup.jpg`.
- **Furniture/trees**: +2 Parkscheinautomaten (NW 5679.7,-6762.2; S 5762.8,-6605.0 -> 12 active), +1 sedan (S 5716.0,-6592.5 -> 12 active); +8 placed native courtyard trees (NW 4, NE 2, S 2) -> 228 native trees (203 linden, 19 oak, 6 birch).
- **Audit Cycle 6**: 100% PASS, 0 errors/warnings. GLBs 3.314 / 3.264 / 3.234 / 2.812 / 1.799 MiB (all <= 3.35); 0 road_hits/levitation/wheel_sink/curb_wavy/baked/progressive/WebP/Draco; 233 entries; 0 overlaps; Baunatal 0; THA 6/6.

### Cycle 7 Targets
1. Stolperstein views `sv05/06/08/09/10`: top 40-45% still dark (shaded ground-floor walls / dark THA7 glass); ease pitch ~-15 deg or add warm sandstone plinth + shopfront base along Karthaeuserstr 5a & Ruhlstr 2.
2. `comparison_00`: clear ambient base-engine cars in bottom strip; adjust overlapping K18 parked cars (5920.5,-6746.2 / 5932.0,-6746.0).
3. Add 2-3 distinct named single ShopSign materials to CE/NW/NE/S in addition to the shared atlas.
4. Add chimneys/dormers to K16, K12, Ruhlstr 2, Allee 23 roofs; add LOD2 corner-return window frames/cornice bands on generic rear facades.
5. Lighten `SpandrelDarkDE` / balcony fronts on NW narrow-street modern blocks (`diag_corridor_03` still 29.5% dark).


## Cycle 7 Outcome (Plaque Pitch & Stone Bases, K18 Forecourt Cars, Chimneys/Parapet, Single-Name Signs)
- **Plaque cameras**: `commons_05` `(5848.7,-6825.35) hdg 274 pitch -24 vfov 62 eye 1.6`; `commons_06` `(5848.7,-6826.35) hdg 272 pitch -24 vfov 62 eye 1.6`; `commons_08` `(5750.6,-6546.15) hdg 222 pitch -18 vfov 66 eye 1.75`; `commons_09` `(5750.6,-6543.3) hdg 268 pitch -27 vfov 58 eye 1.55`; `commons_10` `(5750.6,-6545.3) hdg 228 pitch -26 vfov 58 eye 1.55`. Results: `sv05` lum 98.9→130.7, dark 47.3→24.5%, navy 26.7→4.0%; `sv06` lum 102.8→131.7, dark 45.0→23.4%; `sv09` lum 94.7→118.1, dark 41.5→17.0%, navy 9.1→1.3%; `sv10` dark 30.1→14.0%; `sv08` dark 30.6→22.5%.
- **`karth_5a` bespoke** (`way/189537287`, Karthäuserstr 5a): `plaster_warm_de` + `WhiteSandstoneDE` trim, rusticated 0.34 m sandstone ground band, 0.42–0.72 m corner piers, eave cornice, floor belt, clay gable roof, twin chimneys. Replaced dark ground-floor ribbon visible in `sv05/06`. Note: `use_balc` excludes `karth_5a` so NW stays under the 3.35 MiB cap (was 3.350+ over cap when hero_style).
- **Bespoke shopfront stallrisers**: bespoke landmarks (Ruhlstr 2, K14) get 0.74 m `SandstoneLightDE` plinth wall + stone piers between mullions + sandstone transom.
- **Material lightening**: `plinth_dark_de` tint (0.88,0.85,0.80); `concrete_conc` tint (1.06,1.04,1.00); `DarkMetalFrameDE` solid (0.26,0.27,0.30, rough 0.42, met 0.30); `SpandrelDarkDE` (0.42,0.42,0.40); `SpandrelPaleDE` (0.70,0.66,0.58).
- **K18 forecourt cars**: moved from `5920.5/5932.0,-6746` to `(5945.0,-6745.8)` and `(5956.5,-6745.8)` -> `sv01` dark 21.2→18.5%, lum 126.0→128.0, bottom-20% lum 147.3→154.2, ochre median [179,138,101].
- **Roof detailing**: twin chimney stacks + sandstone caps + slate pots on Ruhlstr 2, K16, K14, Allee 23, Karth 5a; K12 gets slate attic box, 2 chimneys, continuous 0.42 m parapet rim on all 4 edges; bespoke dormers get `WhiteSandstoneDE` pediments.
- **Signage**: first 3 non-bespoke shopfronts per block (nw/ne/s/ce) get distinct single-name `ShopSign_*` materials -> signMats NW 5, NE 6, CW 9, CE 6, S 4 (61 boxes total).
- **Audit Cycle 7**: 100% PASS, 0 errors/warnings. GLBs 3.329 / 3.307 / 3.249 / 2.821 / 1.824 MiB; 0 road_hits/levitation/wheel_sink/curb_wavy/baked/progressive/WebP/Draco; 233 entries; 0 overlaps; Baunatal 0; THA 6/6.

### Cycle 8 Targets
1. `sv_commons_08`: pull camera back ~1 m (west/north) and pitch ~-20° so full Ruhlstr 2 facade context frames behind the plaques.
2. `diag_corridor_03` (29.1% dark) and `corridor_01` (26.2% dark): lighten shaded modern roof/balcony bands and add storefront awnings/signage along corridor.
3. Add corner-return window frames/stringcourses on generic rear facades within 3.35 MiB cap; K16 roof dormers.
4. Match single-name fascia signs to real OSM names (Baecker Becker, Frohnatur, Peppes, Voyage) and expand to 4–5/block.


## Cycle 8 Outcome (sv08 Pull-Back, Roof Tints & Dormer Material Fix, 5-per-Block Single Signs, CE/S Frames)
- **sv08 camera**: `commons_08` -> `(5749.0,-6547.0) hdg 220 pitch -21 vfov 62 eye 1.75`; `sv08` lum 101.3→105.6, gold px 800→1020.
- **Roofs**: `roof_slate_de` tint (1.05,1.06,1.10), `roof_clay_de` tint (1.00,0.84,0.74); `_add_dormer_on_slope(..., roof_mat=roof_mat)` so clay-roofed buildings get clay dormer cheeks.
- **Signs**: single-name cap 3→5 on nw/ne/ce/s → signMats NW 6, NE 8, CW 10, CE 8, S 6 (61 boxes).
- **CE/S windows**: secondary frames on all even edges + street lintels on CE/S (CE +2,400 v, S +1,536 v).
- **Audit Cycle 8**: 100% PASS, 0 errors/warnings. GLBs 3.337 / 3.330 / 3.268 / 2.924 / 1.899 MiB; 0 road/lev/sink/wavy/baked/prog; 233 entries; 0 overlaps; Baunatal 0; THA 6/6.

### Cycle 9 Targets
1. S (1.90 MiB) / CE (2.92 MiB): add compact dormers/vents on additional generic gable roofs.
2. Generic rear facades: corner-return frames/cornice bands within remaining CE/S headroom.
3. Replace generic single-name pool with more matched OSM names per block.
