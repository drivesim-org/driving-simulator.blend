# KS-058 — Nord-Holland Nord / Holländische Straße (Tier 2)

- `bbox_world`: `[5800, 6700, -9400, -8400]` (900 m x 1000 m), `anchor_xz`: `(6250, -8900)`.
- Terrain: `anchor=162.4 m`, range `149.76–184.44 m` (descends from south/west to low industrial/commercial corridor on east/north). 9 tiles `[411..413, 381..383]`.
- Features: Holländische Straße / Wiener Straße / Hegelsbergstraße commercial + residential corridor toward Vellmar; NVV tram/bus stops (`Struthbachweg`, `Wiener Straße`, `Hegelsbergstraße`); RGM Bildungszentrum (M60), M22 office block, Action / PENNY / dm retail strip, Continentale BKK, Krematorium Kassel, Grebensteiner/Karolinenstraße residential blocks.
- Visual findings from `refs/aerial_dop20.jpg` & street refs (`commons_01/05/07/10.jpg`):
  - `commons_01/10`: NVV glass/dark bus shelter on poured concrete/paver sidewalk beside multi-lane asphalt; metal-framed timetable pylon; mature street trees & trimmed hedges behind.
  - `commons_05`: Grebensteiner Straße — 3–4 story plaster/brick apartment rows with pitched clay/slate roofs, white-framed casement windows, ground-floor entries, sidewalk + parked curbside strip.
  - `commons_07`: Karolinenstraße / Tannenheckerweg — postwar 3–4 story residential perimeter blocks, gabled/hipped roofs, balconies, lush roadside trees.
  - Commercial core: large-footprint retail boxes (PENNY gabled, Action, dm, Woolworth) with front parking/service yards, flat gravel/low-pitch roofs; tall office towers (M22 22.5 m LoD2 30.3 m, 28.7 m slabs) in NW/Mitte corridor.
- Cycle 1 build plan: 5 spatial sub-block GLBs (`<= 2.20 MiB` each):
  1. `ks058_nw_nord_holland` (x < 6170, z < -8900): Hegelsbergstraße / Nord-Holland west, M22 office, Hegelsbergstr stop corridor.
  2. `ks058_ne_wiener` (6170 <= x < 6380, z < -8900): Wiener Straße corridor, Action/PENNY/dm, Continentale BKK, Wiener Straße NVV stop.
  3. `ks058_ne_east` (x >= 6380, z < -8900): eastern commercial & service yards, Cansu Markt, Aral, Polizeiposten, Seniorenheim.
  4. `ks058_sw_struthbach` (x < 6250, z >= -8900): RGM Bildungszentrum (M60) & Struthbachweg residential blocks.
  5. `ks058_se_kirchweg` (x >= 6250, z >= -8900): Krematorium / Hauptfriedhof edge & Grebensteiner/Karolinenstraße residential quarters.
- Cycle 1 known compromises to fix in Cycle 2: per-block building cap drops tiny <18 m² outbuildings; custom LoD2 polygonal footprints beyond oriented rectangles, tram catenary poles along Wiener Straße, and richer roof dormers/parapets to add.

## Cycle 1 Result (PASS — 5.4/10)
- 5 sub-block GLBs registered (`ks058_nw_hollaendische` 2.17 MiB, `ks058_sw_rgm_struthbach` 1.31 MiB, `ks058_nc_wiener_strasse` 2.18 MiB, `ks058_ne_service_east` 2.16 MiB, `ks058_se_karolinen_grebenstein` 2.09 MiB) + 104 native `tree_*_lod1.glb` trees. 445 buildings placed (172 LoD2 + 273 non-overlapping OSM extras).
- Audit: PASS — 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, sacred THA 6/6 intact, legacy `kassel_nord_hollaendische_vellmar` superseded.
- Key implementation notes: budget-governed lightweight 3D windows (no `kbk.add_lod2_building` deep recess overflow); custom grounded StVO sign emitter (shared `props.add_stvo_sign` had floating clamp shells); `groundAnchor` pinned to each scene anchor after registration; crosswalks disabled (shared `WhiteStripeDE` triggers road_hits; Cycle 2 will use `RM_*` decals).
- Cycle 2 priorities: RM crosswalks/lane markings, raised stop platforms + exact NVV shelter/pylon placement, tram catenary masts/wires, deeper hero facades, SW RGM densification.

## Cycle 2 Result (PASS — 7.1/10)
- 6 spatial sub-block GLBs (`<= 2.20 MiB` each):
  - `ks058_nw_hollaendische` 2.0945 MiB (30,740 verts) — M22 / Continentale BKK / KiTa Struthbachweg / Hegelsberg NVV stop + 1 catenary mast
  - `ks058_sw_rgm_struthbach` 1.5812 MiB (19,217 verts) — RGM Bildungszentrum + 5 annex buildings + 3 paved plazas + benches/planters/bollards/postbox/recycling + 39 trees
  - `ks058_nc_wiener_strasse` 2.1690 MiB (39,502 verts) — Action/PENNY/dm/Woolworth heroes + 13 catenary masts + 16 zebra crossings/lane dashes
  - `ks058_ne_service_east` 2.0677 MiB (31,041 verts) — Cansu Markt / Aral / Senioreim + Wiener Str stop + 6 masts
  - `ks058_mid_hollaendische_mitte` 2.1267 MiB (33,955 verts) — NEW block: Struthbachweg A/B stop complexes, Rosskastanien landmark trees, Clubhaus/Balkan/STARCARE, 7 masts, 116 rail segments
  - `ks058_se_karolinen_grebenstein` 2.0470 MiB (32,254 verts) — Krematorium & Grebensteiner/Karolinenstraße residential + Mid NVV stop
- 445 buildings selected; footprints: 399 exact cleaned LoD2/OSM polygons, 32 shrunk, 6 pitched rect, 1 Woolworth custom clear parallelogram, 1 PENNY oriented rect (gabled hall roof), 1 rect fallback; 440 placed (5 tiny/asphalt-clipped skipped).
- 193 native trees registered (up from 104), 6 GLBs + 193 trees = 199 entries; 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact; 0 road_hits / 0 levitation / 0 wheel_sink / 0 curb_wavy on all 6 GLBs.
- New Cycle 2 systems: raised granite NVV stop platforms (0.125 m, buried skirts, yellow tactile strip on road side) + exact photo-pocket shelters & NVV pylons; 26 catenary masts (collar/pole/cantilever/stay/dropper) + sagging `CatenaryWireDE` contact wires; 16 `RM_*` zebra crossings + 219 dashed lane markings conforming per-vertex (+0.018 m) to live FSB road surface; deeper hero windows/glazed shopfront bays/portals/canopies/fascia signs/rooftop HVAC/chimneys/downspouts/balconies; tram rails clipped per block and extended over non-asphalt tram bed in NW.
- Key guards: `_edge_clear_depth()` prevents canopies/balconies overhanging GM_ASPHALT; dense 0.55 m interior asphalt sampling + OBB 3x3 grid check per footprint; `BLOCK_TRIM` window-density trimming balances NC/NW/NE/SE budgets; SW retains ~0.6 MiB headroom for Cycle 3.
- Cycle 3 focus: NW rail/road alignment, richer residential facades (balconies/doors/dormers/roof articulation), parked cars & bike racks & fences, RM stop/turn/parking markings, RGM rooftop/solar/pergola.

## Cycle 3 Result (PASS — 7.6/10)
- **11 spatial sub-block GLBs** (all `<= 2.15 MiB`, 0 errors/warnings): `ks058_sw_rgm_struthbach` 1.786 MiB (37,814 v), `ks058_nw_m22_hegelsberg` 2.107 MiB (34,613 v), `ks058_nw_bkk_kita` 1.842 MiB (22,352 v), `ks058_nc_west_tram` 2.122 MiB (37,250 v), `ks058_nc_east_penny` 1.819 MiB (41,158 v), `ks058_ne_aral_cansu` 2.081 MiB (34,245 v), `ks058_ne_east_service` 1.756 MiB (23,657 v), `ks058_mid_west_struth` 2.069 MiB (29,268 v), `ks058_mid_east_hollaendische` 1.906 MiB (26,591 v), `ks058_se_north_grebenstein` 1.892 MiB (27,353 v), `ks058_se_south_karolinen` 1.793 MiB (39,661 v). Retired Cycle 2 GLBs (5) deleted.
- **Coverage**: 471/471 buildings placed (169 LoD2 + 302 OSM extras) — all 5 formerly skipped footprints recovered (`xmtQ` 2-box split, `xmGH` poly clip, `xmGQ` hull, `xn1z`); footprints `exact=424, shrunk=35, rect_pitched=6, split_2box=1, poly_clip=1, hull_override=1, override=1, penny_rect=1, rect_fallback=1`.
- **Trees & registration**: 203 native `tree_*_lod1.glb` trees + 11 GLBs = 214 entries; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`; 189 granite tree-pit Baumscheibe rings (`_emit_tree_pit`, terrain-conforming rim + 0.55 m buried skirt), 32 grounded parked cars (`_try_park_car` exact W3 transform; collision-box yaw `-yaw`), 63 parking T-marks, bike racks, bins, garden fences (dense 0.5 m asphalt-clear guard), 44 RGM rooftop PV modules + timber pergola + 2 bike shelters + 3 wayfinding totems.
- **Tram & markings**: dedicated NW ballast trackway (`RM_TramBallastDE` + `RM_TramSleeperDE` + `TramEdgeGraniteDE` kerbs, 136 quads nc_west + 448 quads nc_east), twin rails ±0.7175 m per track (per-vertex road/ground lift), 26 masts + wires; expanded `RM_*` paint: 326 zebra bars, 7 stop lines, 12 arrows, 17 red cycle strips, 30 bus-bay strips, 219 lane dashes.
- **Cycle 3 audit-clearing engineering**:
  - `_emit_smooth_curb` rewritten: uniform 1.0 m arc-length stations, 10 m sub-runs split at >20° bends, pure linear elevation fit |slope| <= 0.015, strict 10-point off-asphalt strip guard → Gate 6d step <= 0.015, curv = 0.
  - Tram-ballast kerbs use dedicated `TramEdgeGraniteDE` (prevents weld-merge with ballast into 158 m Gate 6d component — that was the last `curb_wavy=0.17`).
  - Every `RM_*` pan uses `_rm_poly_on_asphalt` (4 corners + 4 midpoints + centroid on GM_ASPHALT) → no RM levitation.
  - `_emit_garden_fence` tests every 0.5 m across ±0.28 m; `_try_park_car` uses exact W3 grid + diagonal ring; `_emit_bin` skirt −0.28 m; dropped steep/on-asphalt `mid_w[2]` and `nw_e[0]` curbs.
- **Visual score 7.6/10** (Cycle 2: 7.1). Remaining Cycle 4 focus: `main_fk` currently chosen as longest edge → pick road-facing face for dense multi-bay windows (`comparison_04/09` blank dark street walls); increase bays 4–6 on long rows; lighten plaster palette + add string courses/pilasters; thicken avenue tree canopy along Wiener/Karolinen/Grebensteiner; fill bare lawn wedge at Karolinen/Grebensteiner corner; more balconies/shutters (idx%2).


## Cycle 4 Result (PASS — 8.2/10)
- **11 spatial sub-block GLBs** (all `<= 2.15 MiB`, 0 errors/warnings): `ks058_sw_rgm_struthbach` 1.800 MiB (40,677 v), `ks058_nw_m22_hegelsberg` 2.139 MiB (40,645 v), `ks058_nw_bkk_kita` 1.910 MiB (26,769 v), `ks058_nc_west_tram` 1.842 MiB (43,906 v), `ks058_nc_east_penny` 1.875 MiB (45,143 v), `ks058_ne_aral_cansu` 1.805 MiB (40,646 v), `ks058_ne_east_service` 1.820 MiB (28,553 v), `ks058_mid_west_struth` 2.148 MiB (33,484 v), `ks058_mid_east_hollaendische` 2.012 MiB (32,163 v), `ks058_se_north_grebenstein` 2.009 MiB (32,723 v), `ks058_se_south_karolinen` 1.897 MiB (45,090 v).
- **Mismatched LoD2 cleanup**: `_resolve_mismatched_lod2` detected 48 LoD2 entries attached to oversized/shared OSM polygons — 13 standalone true-area fixes, 22 LoD2-hull fixes, 13 duplicate shells dropped → **458/458 buildings placed, 0 skipped**; footprints `exact=410, shrunk=28, rect_pitched=14, split_2box=1, poly_clip=1, hull_override=1, override=1, penny_rect=1, rect_fallback=1`. Removed the `xna2` 543 m² shared-polygon shell (39 m blank wall) and duplicate supermarket parts `xmDG/xmDv/xmDH`.
- **Facade & street upgrades**:
  - Road-facing `main_fk` selection via `_face_street_score(sc, bh, fk)` → primary street facade always gets dense framed windows.
  - Denser bays: residential main ≤6 @ L/4.8, second ≤4 @ L/6.4, back ≤9 `simple` @ L/4.8; commercial main ≤6/5.2, second ≤5/6.2, back ≤7/5.4; lighter plaster palette (`plaster_cream_de/plaster_warm_de/brick_red_de`).
  - `_emit_facade_bands` (plinth/string course + eave cornice + main-face pilasters); balconies on idx%2 residential + idx%4 large apartments (single stack/floor).
  - Avenue trees: +132 native trees along named road corridors → **335 total native trees**, **299 terrain-conforming granite Baumscheibe tree pits**.
  - Mid NVV stop relocated from courtyard `(6647,-8805)` to real west sidewalk platform `(6666.5,-8806.0, yaw 115)` with collision box validated off asphalt.
  - RGM campus: **60 south-facing rooftop PV modules** (5×12, 2.45×2.25 m) + rooftop safety railing posts/rails along south & east parapets; courtyard pergola/bike shelter/paving retained.
  - `BaumscheibeRimDE` dedicated rim material prevents Gate 6d weld-merge with tram ballast/granite curbs (curb_wavy=0); `sv_camera_truth.json` manually calibrated (`manual_cycle4_*`) for c01/c09/c10 street-corridor framing.
- **Markings & life totals**: 32 parked cars, 347 zebra bars, 8 stop lines, 12 arrows, 22 red cycle strips, 30 bus-bay strips, 219 lane dashes, 63 parking T-marks, 584 tram ballast quads; registration PASS 346 entries (11 GLB + 335 trees), `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`.
- **Visual score 8.2/10** (Cycle 3: 7.6). Remaining Cycle 5 targets: reclaim texture budget on 5 blocks (sw/nc_west/nc_east/ne_aral/se_south compressed to 0.32–0.39 MiB; trim back-face bays 9→7), brass Stolperstein inlay at Holländische Str. 103, 15–25 more residential kerbside cars + hedges/fences, thinner catenary wires, slatted shelter underside, colored generic shop fascias.


## Cycle 5 Result (PASS — 8.5/10)
- **11 GLBs** (1.929–2.146 MiB, all <= 2.15): sw 2.073 (35,425 v), nw_m22 2.046 (33,872 v), nw_bkk 1.948 (27,113 v), nc_west 2.099 (37,594 v), nc_east 2.146 (41,837 v), ne_aral 2.076 (37,267 v), ne_east 1.929 (31,085 v), mid_west 2.109 (34,817 v), mid_east 2.086 (33,089 v), se_north 2.055 (36,083 v), se_south 2.119 (40,535 v).
- **Texture crispness reclaimed**: all 5 previously compressed blocks reach tex ≥ 0.70 MiB (sw 0.83, nc_west 0.79, nc_east 0.70, ne_aral 0.78, se_south 0.72) via back-face bay trim 9→7, ballast 5→3 columns at 2.4 m spacing, lite furniture swap on 7 blocks, and far se_south curb-tail trimming.
- **New Cycle 5 assets**: `HouseNr_KS058_Atlas` (37-glyph 1-row baseline-SOF0 texture; all 11 GLBs), `StolpersteinBrassDE` + `StolpersteinInsetDE` inlay at (6653.83,-8834.74) (mid_east), `AwningRedDE/GreenDE/NavyDE/CreamDE` fabric awnings on generic mixed-use shopfronts, 6 generic accented fascia template styles, `lawn_muted_de` (park_grass tint 0.64/0.76/0.56, 14 terrain-hugging grid patches), `ShelterLightDiffuserDE` + 6 timber slats per NVV shelter soffit, lighter `CatenaryWireDE` (0.24,0.25,0.27) at hw 0.020.
- **Street life**: parked cars 32→55 (+23), low clipped botanical hedges (+28 strips across mid_w/se_n/se_s/mid_e/sw), 299 Baumscheibe tree pits, 335 native trees; 3rd-generation lite furniture (bench/meter/postbox/bollard/recycling) keeps vertex budgets under 2.146 MiB.
- **Audit**: 100% PASS, 0 errors/warnings, 346 entries, THA 6/6, Baunatal untouched.
- **Score 8.5/10**. Cycle 6 targets: bolden Stolperstein visibility in c09 cone + brass wall marker, RGM east-wing PV/skylight, awnings clearance check on short facades, more NW yard hedges/fences, slight widening of shelter light diffuser.


## Cycle 6 Result (PASS — 8.7/10)
- **11 GLBs** (1.758–2.146 MiB, all <= 2.15): sw 2.100 (36,225 v), nw_m22 2.143 (36,764 v), nw_bkk 2.041 (29,957 v), nc_west 2.099 (37,594 v), nc_east 2.146 (41,837 v), ne_aral 1.758 (39,971 v), ne_east 2.026 (33,997 v), mid_west 2.109 (34,817 v), mid_east 2.091 (33,209 v), se_north 2.055 (36,083 v), se_south 2.119 (40,535 v).
- **Stolperstein ensemble (mid_east)**: enlarged 0.40 m brass plaque in 0.84 m granite surround with 3 raised inscription ridges at (6654.57,-8834.50), paired with a 0.95 m bronze/brass heritage marker stele at (6653.50,-8835.50) — both in Frame 1 of the c09 eye-level street view.
- **RGM campus (sw)**: 72 south-facing PV modules total (5x12 main + 3x4 east wing), 4 skylight strips with galvanized curbs, 2 ventilation stacks, plus retained pergola, 2 bike shelters, patterned courtyard paving, 3 wayfinding totems and rope railing.
- **NW/NE yards**: +24 low clipped hedges (`HEDGE_LITE_YARDS_C6`) and +12 timber garden fences (`FENCE_YARDS_C6`) across nw_w/nw_e/ne_w/ne_e, all validated clear of asphalt.
- **Shelter soffits**: widened `ShelterLightDiffuserDE` panel 3.35x0.30 m under 6 timber slats + 3.52x0.40 m dark rim frame on all 5 NVV shelters.
- **Awning guards**: width cap 6.2 m, 0.52 m facade margins, eave/plinth height guards, reduced drop/protrusion (<= 0.78 m), keeping fabric awnings clear of sills and asphalt.
- **Budget note**: `ne_aral` (39,971 v) compressed to tex 0.37; trim back-face/ballast or lite-convert further in Cycle 7.
- **Audit**: 100% PASS, 0 errors/warnings, 346 entries, THA 6/6, Baunatal untouched.


## Cycle 7 Result (PASS — 8.9/10)
- **11 GLBs** (1.993–2.146 MiB, all <= 2.15): sw 2.110 (36,517 v), nw_m22 2.092 (35,256 v), nw_bkk 2.009 (29,005 v), nc_west 2.090 (39,518 v), nc_east 2.146 (41,837 v), ne_aral 2.123 (38,055 v), ne_east 1.993 (32,989 v), mid_west 2.135 (35,577 v), mid_east 2.091 (33,209 v), se_north 2.142 (35,475 v), se_south 2.092 (39,739 v).
- **Texture budget**: all 11 blocks crisp at tex 0.70–1.03 MiB; `ne_aral` recovered from 0.37 to 0.80 MiB (trimmed 3 ne_w hedges, ne_w bike_rack lite).
- **RGM campus**: entrance/east faces upgraded with framed windows + granite plinth + cornice + sill courses; 72 PV modules + 4 skylights + 2 vents retained.
- **West yards**: +18 low clipped hedges + 9 timber fences across sw/mid_w/nc_w; `_emit_hedge_lite` core reduced to 3 faces at 1.15 m spacing (lighter, same density).
- **Audit**: 100% PASS, 0 errors/warnings, 346 entries, THA 6/6, Baunatal untouched.
- **Score 8.9/10**. Cycle 8 targets: enrich east commercial service yards, more west shop awnings/signage variety, residential roof clutter variation.


## Cycle 8 Result (PASS — 9.1/10)
- **11 GLBs** (2.040–2.145 MiB, all <= 2.15): sw 2.134 (37,141 v), nw_m22 2.127 (36,234 v), nw_bkk 2.040 (29,903 v), nc_west 2.122 (40,479 v), nc_east 2.145 (41,809 v), ne_aral 2.138 (38,491 v), ne_east 2.139 (35,115 v), mid_west 2.080 (36,296 v), mid_east 2.132 (34,328 v), se_north 2.074 (36,637 v), se_south 2.087 (39,595 v). All 11 at crisp textures 0.70–1.03 MiB.
- **East yard details (`YARD_DETAILS_C8`, `_emit_yard_detail`)**: steel skips, pallets, concrete pipes, loading canopies (ne_e 5, ne_w 3, nc_e 1).
- **West corner shops**: `_is_corner_shop` mixed-use ground floors with generic fascia labels (16-name `GENERIC_SHOP_TEMPLATES`) + awnings, upper residential windows preserved.
- **Roof clutter**: granite chimney caps, 2nd chimneys, TV aerials, denser dormers, twin skylights; both skylights & dormers guarded against overhanging GM_ASPHALT (fixed nw_m22 road_hits=8).
- **Audit**: 100% PASS, 0 errors/warnings, 346 entries, THA 6/6, Baunatal untouched.
- **Score 9.1/10**. Cycle 9 targets: east warehouse facade variation, corner-shop fascia contrast, flat-retail roof skylights.


## Cycle 9 Result (PASS — 9.2/10)
- **11 GLBs** (1.997–2.133 MiB, all <= 2.15): sw 2.131 (37,197 v), nw_m22 2.133 (36,406 v), nw_bkk 1.997 (28,767 v), nc_west 2.098 (36,956 v), nc_east 2.075 (39,683 v), ne_aral 2.093 (37,177 v), ne_east 2.059 (35,811 v), mid_west 2.088 (36,536 v), mid_east 2.044 (35,000 v), se_north 2.073 (36,637 v), se_south 2.073 (36,995 v). All 11 crisp textures (0.70–0.99 MiB).
- **East warehouse facade detail**: non-hero industrial/warehouse/commercial ≥210 m² now get 4 granite vertical pilasters, dark eave parapet band, 1–2 steel roller loading doors (`DarkMetalFrameDE` + `GarageDoorSteelDE` + `RM_BusYellowDE` strip) on non-shop faces, and 2 louver vent panels on upper floors (`n_w_faces=2` on `ne_w`/`se_s`).
- **High-contrast fascia**: two generic fascia layouts in `_build_block_sign_atlas` (accent side panel + emblem disc + twin rules; full-width crown band + lower strip + dashed blocks), 16 shop templates, 6 west corner-shop blocks.
- **Flat-retail skylights**: 2–3 `GalvSteelDE`-curbed `THA7WindowAtlasDE` skylights on flat retail/commercial/industrial/school roofs ≥210 m², polygon-checked, skipped on `lean_roof` (`nc_e/ne_w/se_s`).
- **Dormer fix**: front gable wall carried down to `y_bot = min(eave_y - 0.22, y_front - 0.55)` and seated lower on slope (`d_front = 0.26*span`), removing the floating-slab appearance seen in `diag_corridor_03`.
- **Tuning**: trimmed `ne_w` warehouse faces 3→2 and `YARD_DETAILS_C8["ne_w"]` 5→2 to restore `ne_aral` crisp texture (0.80 MiB).
- **Audit**: 100% PASS, 0 errors/warnings, 346 entries, THA 6/6, Baunatal untouched.
- **Score 9.2/10**.
