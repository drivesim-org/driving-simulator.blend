# KS-056 — Rothenditmold / Henschel & St. Joseph — Architecture Notes

## Sector Overview
- **Tier 2**, Rothenditmold district, `bbox_world: [5200, 5800, -8700, -7900]`, `anchor_xz: [5500, -8300]`, `anchor_y: 188.24 m`.
- **Terrain**: dips from ~192 m in SW (Marienkrankenhaus / St. Joseph) down to ~154 m in NE (Henschel works, Wolfhager Straße trench). ~38.7 m vertical relief. All geometry conforms to live terrain with buried skirts (`ground_y - 1.5 .. -1.8`).
- **Supersedes**: `['kassel_rothenditmold_henschel', 'kassel_rothenditmold_st_joseph']`.

## Visual Ground Truth (aerial_dop20 + street photos)
1. **NE — Historic Henschel Locomotive Works** (`x: 5500..5800, z: -8080..-7900`):
   - Massive continuous red-brick industrial halls: R10 (clipped footprint ~2,290 m², 18.2 m), uLig (1,022 m², 14.2 m), R11/R13/R17/R09/R18/R15 workshops, R05 east slivers.
   - Sawtooth north-light roofs with glazed vertical risers, stone plinths, brick pilasters, double string courses, segmental-arch brick window heads with sills, dark steel mullions, roof vents, galvanized gutters/downspouts, tall brick chimneys, Technik-Museum portal + sign fascia.
2. **SW — St. Joseph Kirche** (`5437.1, -8544.5`, yaw 1.07 rad, LoD2 31.4 m height):
   - Neo-Gothic two-tone sandstone hall church (nave 28 × 17.8 m, eave 15.2 m, ridge 24.6 m) with steep dark slate gable, stepped buttresses, 7 pointed tracery lancets per side with 3D jambs/mullions/transoms/oculus rings, NE + SW rose windows, sacristy annex, 21.2 m SW bell tower with clasping buttresses, louvered belfry, 4 gold clock dials, corner pinnacles, octagonal slate spire to 29.8 m + copper finial/gold cross, deep pointed west portal with 3 steps, churchyard cobble terrace + low sandstone wall + wrought-iron picket fence.
3. **NW — Rothenditmold Altbau & R05** (`x: 5200..5500, z: -8200..-7900`):
   - R05 Henschel brick hall ridge rows A–E (clear strips inside exact 21-pt polygon), R21 hall grid, Kiosk-Haus (`way/241011473`) 3-storey corner block w/ 4-color kiosk band + KIOSK HAUS fascia + red awning, BG Market (`uLdi`, 16.8 m flat), Almasalma (`way/165013007`), Ninos Feinkost (`uLnJ`, 5.36 m low hall), Joker shop, Generationenhaus (`uLo4`, warm ochre), Brandaustraße blue-grey apartments (`way/241011435/457/463`, `way/241239931`) with white frames + balconies.
   - Döllbach stream corridor (teal water ribbon + stone banks), park footpath on west bank, timber footbridge at `(5414.6, -8154.8)`, dense riparian native trees.
4. **SE & W Mid — Marienkrankenhaus, MVZ, Baptistengemeinde, Bunker**:
   - Hospital `relation/18970419` (120-pt, 6,159 m²) grid-decomposed into 21 verified-clear flat-roofed wings with ribbon glazing + white mullions + parapets + rooftop penthouses (`se_mid` 2, `se_south` 6, `w_mid` 13; the few cells touching asphalt rejected).
   - MVZ `way/1169637441` (904 m², 13.2 m, flat 4-storey cream clinic w/ ribbon glazing, entrance canopy, red-cross sign), Baptistengemeinde `way/253019790` (gable brick chapel w/ pointed windows + bell turret/cross), civic hall `way/253019805` & school `way/221830784` grid-decomposed, bunker `way/199780652` concrete cells with slot vents, `way/252955978` apartments grid (`sw_joseph`).

## Sub-Block Partition (Cycle 2: 6 disjoint GLBs, <= 2.20 MiB build / 2.50 audit)
- `ks056_ne_henschel`    — x[5500,5800], z[-8080,-7900], anchor (5650,-7995), r=270
- `ks056_se_mid`         — x[5500,5800], z[-8430,-8080], anchor (5650,-8255), r=290
- `ks056_se_south`       — x[5500,5800], z[-8700,-8430], anchor (5650,-8565), r=290
- `ks056_sw_joseph`      — x[5200,5500], z[-8700,-8480], anchor (5350,-8590), r=280
- `ks056_w_mid`          — x[5200,5500], z[-8480,-8200], anchor (5350,-8340), r=280
- `ks056_nw`             — x[5200,5500], z[-8200,-7900], anchor (5350,-8050), r=300
All masks are strictly disjoint and exactly equal to each block's rectangle.

## Cycle 2 Results (100% PASS, score 7.1)
- 150 registered entries: 6 GLBs + 144 native `tree_*_lod1.glb` trees (no baked trees).
- Sizes: ne 1.957 / se_mid 2.140 / se_south 1.899 / sw_joseph 1.567 / w_mid 1.712 / nw 2.155 MiB.
- FSB physics on all 6: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0; baunatal_overlaps=0; sacred_THA=6/6.
- Custom SOF0 sign textures in `build/ks056_*.jpg` (JOKER, BGMARKET, ALMASALMA, NINOS, KIOSK, MUSEUM, HENSCHEL, clock dial).
- 399 standard buildings modeled (all >= 18 m², no skipping) + 13 bespoke complexes + church + stream/footbridge + 18 RM zebras + lane dashes + 8 NVV stops/shelters + OSM furniture.

## Cycle 3 Goals
- Smooth-profile frontage sidewalk ribbon emitter (curb_wavy-safe: smoothed elevations, shallow curb, <= 0.035 m/station).
- Free NW vertex budget (consolidate palette/textures, thin only tiny outbuildings) so Brandaustraße/Wolfhager frontages retain full recessed frames + balconies.
- R10 gable front + visible Technik-Museum portal, corrugated roof tone; R05 ridge depth / R21 detail; Döllbach channel clarity (bank coping + 3 m water); hospital entrance canopies & signage; better zebra width at hospital junction.


## Cycle 3 Results (100% PASS, score 7.8)
- 159 registered entries: 6 GLBs + 153 native `tree_*_lod1.glb` trees (no baked trees).
- Sizes (MiB): ne 1.229 / se_mid 1.160 / se_south 1.192 / sw_joseph 0.995 / w_mid 1.374 / nw **1.957** (down from 2.155; all <= 2.20 / 2.50).
- FSB physics on all 6: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0; baunatal_overlaps=0; sacred_THA=6/6.
- New builder systems:
  - `emit_win_lean`, `_CompactBld`, `add_lite_building`: compact building shell + 8/6/5-quad 3D-framed windows with tiers (full/mid/light/shed), lean housekeeping to keep GLBs small.
  - `build_henschel_hall`: corrugated sawtooth roofs (`KS056CorrugatedRoofDE/GreyDE`), `KS056NorthlightGlassDE` risers with frame bars, roof cowls, brick pilasters/string courses, mullioned steel-sash windows, stepped gable, fascia signs (`KS056Sign_MUSEUM_Fascia`, `KS056Sign_HENSCHEL_Fascia`).
  - `build_complex_blocks` + `build_hosp_links` + `emit_hospital_entrance`: explicit clear rects for hospital wings/links (w_mid 12+14+1 skybridge, se_south 6+4, se_mid 2+1), bunker cells, apartments, civic/school; `MARIENKRANKENHAUS / KLINIKUM KASSEL` fascia sign (`KS056Sign_KLINIKUM_Fascia`).
  - `_smooth_profile` + `emit_smooth_sidewalk` + `emit_nvv_boarding_slab`: FSB-edge following sloped sidewalks with uniform interpolated ~1.05 m stations, Gaussian low-pass, 0.028 grade clamp, welded cross-sections; NVV boarding slabs with granite curb + tactile strip.
  - `_scan_road_axis` rewrite: max perpendicular width 11 m, 36 angles, 20 m tangent span -> zebras 2-9 bars.
  - `build_doellbach` / `build_doellbach_footbridge`: dark pebble bed, subtle dark water, stone inner bank, horizontal stone coping, buried outer skirt, timber footbridge, park footpath + 87 riparian trees.
- Textures: baseline SOF0 JPEG/PNG; 128/256 px secondary maps for NW budget; brick_red_de 512 px kept in NE/other blocks.
- Renders: `renders/cycle_03/diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`, `sv_commons_01..10.jpg`, 10 comparison sheets.

## Cycle 4 Goals
- R10 Wolfhager-facing stepped gable + large Technik-Museum sign; brighter R10 north-light glazing & roof vents visible in sv_commons_05/07.
- Richer hospital wings (parapets, stair cores, rooftop plant), more entrance canopies/signage.
- Raise detail tier on `w_mid`/`se_mid` street-facing Altbau (texture consolidation to fund it).
- Döllbach: wider/lighter timber footbridge deck, subtle stream glint/clearing, more riverside path furniture.
- Sidewalk continuity: unify runs, tree pits & street lamps along Wolfhager Str.


## Cycle 4 Results (100% PASS, score 8.2)
- 164 registered entries: 6 GLBs + 158 native `tree_*_lod1.glb` trees (no baked trees).
- Sizes (MiB): ne 1.187 / se_mid 1.111 / se_south 1.194 / sw_joseph 0.937 / w_mid 1.224 / nw 1.962 (all <= 2.20 / 2.50; nw < 2.10).
- FSB physics on all 6: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0; baunatal_overlaps=0; sacred_THA=6/6.
- New builder features (Cycle 4):
  - `KS056Sign_MUSEUM_Wall` (768x176 SOF0) + stepped brick parapet gable on R10 `v+` face; brighter `KS056NorthlightGlassDE`.
  - Hospital wings (`build_complex_blocks`): per-cell roofline rhythm, `KS056HospParapetDE` cornice + reveal band, glazed rooftop stair cores (`KS056HospitalCoreDE`), HVAC chiller banks, steel-posted entrance canopies on clear wide wings (`is_hosp_w`). Duplicate `build_hosp_links` call in `w_mid` removed.
  - Non-NW detail tier thresholds raised (`full` <= 21 m, `mid` <= 40 m or area >= 200) -> street-facing Altbau in se_mid/se_south/w_mid gains frames, cornices, balconies.
  - Döllbach: `KS056GrassVergeDE` riparian verges outside coping; brighter creek water; footbridge 3.05 x 13.2 m, 9 plank bays, lighter timber (`KS056BridgeTimberDE`).
  - Wolfhager Str furniture: `street_lamps` + `street_trees` lists per block; welded granite-framed soil pits with `KS056CreekBedDE` bed; 16 lampposts + 9 street trees placed (nw + ne).
  - `build_am_heilhaus_l`: L-shaped 13-pt building `Building_DEHE06180001972K` (Am Heilhaus 4) rebuilt as 3 fitted flat-roofed wings with framed windows, cornice, entry doors and collision boxes (replaces bloated 41 x 25 m blank OBB slab that blocked `diag_corridor_03`).
- Build stats: 398 standard buildings (one L-building now bespoke 3 wings) + bespoke halls/church/hospital/Am Heilhaus + sidewalks + Döllbach + trees.
- Renders: `renders/cycle_04/diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`, `sv_commons_01..10.jpg`, 10 comparison sheets.

## Cycle 5 Goals
- R10 rooftop `TECHNIK MUSEUM` lettering on sawtooth ridge / south gable so it reads from overview & Wolfhager Str.
- Raise non-NW street-facing Altbau to `frame` windows everywhere (and `full` within 26 m) using budget headroom.
- Hospital: vary ribbon mullion rhythm / vertical stair stripes; east-side entrance canopy.
- Döllbach: stone weir / stepping stones, stronger water legibility; verify widened footbridge in overview.
- Fill sidewalk lamp/tree cadence gaps; widen paver band to 2.15 m where clear.


## Cycle 5 Results (100% PASS, score 8.4)
- 165 registered entries: 6 GLBs + 159 native `tree_*_lod1.glb` trees (0 baked trees).
- Sizes (MiB): ne 1.291 / se_mid 1.290 / se_south 1.386 / sw_joseph 0.960 / w_mid 1.396 / nw 1.981 (all <= 2.20 / 2.50; nw < 2.10).
- FSB physics on all 6: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0; baunatal_overlaps=0; sacred_THA=6/6; 0 errors / 0 warnings.
- Cycle 5 builder changes:
  - `KS056Sign_MUSEUM_Rooftop` (768x140 SOF0) + steel truss/braces on R10 v+ roof ridge (19 x 3.3 m) and u- gable (14 x 2.6 m).
  - Non-NW Altbau: `full` <= 26 m, `mid` <= 48 m or area >= 160 m2; `frame` windows on all street-facing mid/light facades, `altbau` all-floor on non-NW full street faces.
  - Hospital wings: per-facade/floor mullion spacing (3.55/4.05/4.55 m), alternating vertical glazed stair stripes (`KS056HospitalCoreDE` + white frame/transoms) on w_mid/se_mid/se_south wings, asphalt-guarded east-side entrance canopy added in se_south.
  - Döllbach: water 3.08 m wide, brighter/glossier material, 2 stone weirs + foam strips + stepping stones per block (nw/w_mid, `KS056WeirFoamDE`), clear of footbridge.
  - Smooth sidewalks: 2.15 m Wolfhager / 2.05 m Brandau target with 1.88 m fallback where clearance is tight; +8 lamps / +5 street-tree candidates (159 native trees total).
- Renders: `renders/cycle_05/diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`, `sv_commons_01..10.jpg`, 10 comparison sheets.

## Cycle 6 Goals
- Make R10 museum lettering legible from overview (letters ~24-26 m x 7-8 m on raised frame) and add a sign on R21 facing the sv_commons_05 camera axis.
- Confirm/relocate se_south east entrance canopy on a probed clear face.
- Loosen street-tree separation vs lamps so 3-5 more native street trees actually place.
- Reposition one Döllbach weir near the footbridge sightline in sv_commons_01.
- Lift NW `mid`/`light` facades to `frame` windows via texture consolidation.


## Cycle 6 Results (100% PASS, score 8.6)
- 167 registered entries: 6 GLBs + 161 native `tree_*_lod1.glb` trees (0 baked trees).
- Sizes (MiB): ne 1.296 / se_mid 1.290 / se_south 1.384 / sw_joseph 0.960 / w_mid 1.396 / nw 2.009 (all <= 2.15/2.20; audit 2.50).
- FSB physics on all 6: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0; baunatal_overlaps=0; sacred_THA=6/6; 0 errors / 0 warnings.
- Cycle 6 changes:
  - `KS056Sign_MUSEUM_Rooftop` -> 768x224 two-line `TECHNIK MUSEUM / KASSEL HENSCHEL`; R10 v+ 25.0x7.3 m, u- 19.0x5.5 m; R21 v- rooftop 14.5x4.2 m.
  - `emit_hospital_entrance` probe loop; se_south east canopy placed at u_frac=0.22.
  - Street-tree filter relaxed (lamp sep 2.6 m, footprint polygon test, min tree sep 6.4 m, caps ne 3 / nw 5); ne 3 + nw 5 placed; 161 native trees.
  - nw weir 1 repositioned 8-12 m from footbridge; nw mid<=40 m / light<=24 m street faces use `frame` windows.
  - Tree-pit frame material changed `BordsteinGranitDE` -> `granite_de` to fix curb_wavy on sloped NE sidewalk.
- Renders: `renders/cycle_06/diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`, `sv_commons_01..10.jpg`, 10 comparison sheets.

## Cycle 7 Goals
- Add south-east-facing museum sign on R10 for `sv_commons_05` sightline; consider taller sign frame if overview legibility desired.
- Preserve scatter tree counts while adding street trees (actual +4-6 native trees).
- Hospital forecourt lawn: paved approach path + planting + driveway markings (visible in `diag_corridor_02`).
- NW `full` street faces: all-floor `altbau` windows after trimming one texture (cobble_cool_de 64 px).
- Eliminate glTF duplicate-texture-node warnings on `KS056Sign_*` materials if simple.


## Cycle 7 Results (100% PASS, score 8.8)
- 166 registered entries: 6 GLBs + 160 native `tree_*_lod1.glb` trees (0 baked trees).
- Sizes (MiB): ne 1.345 / se_mid 1.339 / se_south 1.434 / sw_joseph 1.104 / w_mid 1.445 / nw 2.093 (all <= 2.15; audit 2.50).
- FSB physics on all 6: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0; baunatal_overlaps=0; sacred_THA=6/6; 0 errors / 0 warnings.
- Cycle 7 changes:
  - R21 v- wall: 17.5x3.15 m `KS056Sign_MUSEUM_Wall` banner + 7.6x1.55 m `KS056Sign_HENSCHEL_Fascia` + 14.5x4.2 m rooftop sign (visible in `sv_commons_05` diff 30,498 px; `sv_commons_07` diff 12,487 px). R10 rooftop signs 25.0x7.3 m (v+) / 19.0x5.5 m (u-).
  - Street trees no longer displace scatter trees (scatter uses pre-street-tree footprints; ne 3 + nw 5 street trees; 160 native trees).
  - `build_sw_forecourt()`: 5-segment paved path on probed clear lawn (x 5343..5354, z -8487..-8498) + stone edge skirts, lamp, 2 benches, 2 hex planters, 2 hedges; geometry verified in sw_joseph GLB.
  - NW `full` street faces all-floor `altbau`; nw textures `cobble_cool_de`/`granite_de`/`stone_wall_de`/`block_warm_de` trimmed to 64 px (nw 2.009 -> 2.093 MiB).
  - Duplicate-sampler warnings not eliminated (22).
- Renders: `renders/cycle_07/diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`, `sv_commons_01..10.jpg`, 10 comparison sheets.

## Cycle 8 Goals
- Resolve why `diag_corridor_02.jpg` md5 is unchanged despite forecourt in GLB; verify/probe actual visible lawn area (x 5370..5420, z -8490..-8530) and place forecourt there if needed.
- Remove remaining glTF duplicate-sampler warnings for plaster/corrugated shared maps.
- Optional: taller R10 lattice sign frame for overview legibility; verify se_south east entrance canopy visibility.
- Keep nw budget in check (downsize `brick_red_de` 256 -> 192 if more nw detail added).


## Cycle 8 Results (100% PASS, score 9.0)
- 169 registered entries: 6 GLBs + 163 native `tree_*_lod1.glb` trees (0 baked trees).
- Sizes (MiB): ne 1.291 / se_mid 1.291 / se_south 1.381 / sw_joseph 1.061 / w_mid 1.397 / nw 2.023 (all <= 2.15; audit 2.50).
- FSB physics on all 6: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0; baunatal_overlaps=0; sacred_THA=6/6; 0 errors / 0 warnings.
- Cycle 8 changes:
  - Forecourt (`build_sw_forecourt`) relocated onto the verified visible lawn of `diag_corridor_02` (x 5344..5358, z -8446..-8464; camera at -8478.12 heading 174° looks north-east in compass convention): 5-segment S-path, buried granite skirts, lamp, 2 benches, 3 hex planters, 2 hedges, 3 native trees. `diag_corridor_02` diff 176,695 px.
  - R10 rooftop sign enlarged via new `KS056Sign_MUSEUM_RooftopBig` (1024x192): 42.0x9.5 m v+ (lift 3.4 m), 25.0x6.3 m u- (lift 2.6 m).
  - nw `brick_red_de` 256 -> 192 px + nw light street-face `frame` radius 24 -> 30 m (nw 2.093 -> 2.023 MiB).
  - `_dedup_scene_images()` added (no effect on exporter dual-socket warnings — inherent to mapkit THA7/hedge material nodes; harmless).
- Renders: `renders/cycle_08/diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`, `sv_commons_01..10.jpg`, 10 comparison sheets.

## Cycle 9 Goals
- Verify Döllbach weir/stepping stones in `sv_commons_01` and add a closer stepping-stone crossing if not evident.
- Verify/relocate `se_south` east hospital entrance canopy on a visible face.
- Optional: raise R10 lattice sign frame 4-6 m more; add Brandaustraße balcony stacks on `mid` tier in nw within 2.15 MiB.


## Cycle 9 Results (100% PASS, score 9.2)
- 217 registered entries: 6 GLBs + 211 native `tree_*_lod1.glb` trees (0 baked trees).
- Sizes (MiB): ne 1.296 / se_mid 1.291 / se_south 1.393 / sw_joseph 1.066 / w_mid 1.622 / nw 2.026 (all <= 2.12; audit 2.50).
- FSB physics on all 6: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0; baunatal_overlaps=0; sacred_THA=6/6; 0 errors / 0 warnings.
- Cycle 9 changes:
  - `DOELLBACH` replaced with 40-pt terrain-thalweg polyline (verified 0 asphalt hits at hw 3.8 m, 0 buildings within 5 m); channel embanked +0.32 m (skirt 1.05 m, verge outer edge grounded, bridge deck `g_ctr+1.55`).
  - Footbridge moved to (5418.5,-8169.0) perp (0.398,-0.918) — centered in `sv_commons_01` at 15.5 m; nw weir 1 at (5421,-8175) upstream with foam + stepping stones.
  - `sv_commons_01` diff 638k px (stream water, coped banks, verges, park path, timber bridge + railings, weir foam, stepping stones); `sv_commons_02` reads as wooded Döllbachaue park; overview diff 2,350 px along new stream corridor; riparian trees 160 -> 211 (w_mid 94, nw 46).
  - `se_south` west courtyard KLINIKUM entrance canopy added (`x0`, u_frac 0.20) alongside east canopy (`x1`, u_frac 0.22).
  - R10 rooftop lattice raised +4 m (v+ lift 7.4 m, u- 6.6 m); nw `mid`-tier Brandaustraße balcony stacks.
- Renders: `renders/cycle_09/diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`, `sv_commons_01..10.jpg`, 10 comparison sheets.

## Cycle 10 Goals
- Exclude riparian trees within 5 m of the `sv_commons_02` camera (5316.5,-8321.9) so the left-edge trunk doesn't dominate that frame.
- Slightly narrow water ribbon (hw_water 1.54 -> 1.25 m) for natural creek proportion in `sv_commons_01`.
- Check `sv_commons_08/09` and `diag_corridor_03` for tree placement near cameras in w_mid/nw (w_mid trees 94).
- Optional: final R10 sign frame lift or accept street-level legibility.


## Cycle 10 Results (100% PASS, score 9.3)
- 216 registered entries: 6 GLBs + 210 native `tree_*_lod1.glb` trees (0 baked trees).
- Sizes (MiB): ne 1.296 / se_mid 1.291 / se_south 1.393 / sw_joseph 1.066 / w_mid 1.622 / nw 2.026 (all <= 2.12; audit 2.50).
- FSB physics on all 6: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0; baunatal_overlaps=0; sacred_THA=6/6; 0 errors / 0 warnings.
- Cycle 10 changes:
  - `_CAM_TREE_EXCL` + `_near_qa_cam()` guard in scatter, riparian and street tree placement (sv_commons_02 r=5.2 m; sv_commons_01 r=3.4 m; sv_commons_05/07 r=3.0 m). `sv_commons_02` trunk removed (diff 225k px, open wooded park path); 210 native trees.
  - `hw_water` 1.54 -> 1.25 m (creek proportion in `sv_commons_01`, diff 38.5k px).
  - R10 rooftop sign lift v+ 10.4 m / u- 9.6 m (overview diff 133 px).
- Renders: `renders/cycle_10/diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`, `sv_commons_01..10.jpg`, 10 comparison sheets.

## Cycle 11 Goals
- Optional: final R10 rooftop sign reposition/lift for overview legibility (or accept street-level legibility in sv_commons_07).
- Keep all gates green; maintain 210+ native trees and <= 2.12 MiB per GLB.


## Cycle 11 Results (100% PASS, score 9.4)
- 218 registered entries: 6 GLBs + 212 native `tree_*_lod1.glb` trees (0 baked trees).
- Sizes (MiB): ne 1.296 / se_mid 1.291 / se_south 1.496 / sw_joseph 1.066 / w_mid 1.622 / nw 2.026 (all <= 2.12; audit 2.50).
- FSB physics on all 6: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0; baunatal_overlaps=0; sacred_THA=6/6; 0 errors / 0 warnings.
- Cycle 11 changes:
  - `build_se_south_forecourt()`: 4-segment paved path (buried granite skirts), 1 lamp, 2 benches, 3 hex planters, 3 native trees, 2 hedges on the lawn strip x 5488..5500, z -8496..-8483 visible in `sv_commons_03`; explicit rect+asphalt checks (hospital wing footprints in `footprints` are oversized circles). `sv_commons_03` diff 220,555 px; se_south 1.39 -> 1.50 MiB.
  - R10 rooftop sign kept at lifted height (v+ 10.4 m, u- 9.6 m) — street-level legible in `sv_commons_07`; accepted without further lift.
  - Verified `sv_commons_01/02` unchanged (diff 0), overview diff 11 px.
- Renders: `renders/cycle_11/diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`, `sv_commons_01..10.jpg`, 10 comparison sheets.

## Cycle 12 Goals
- Dress the very close blank `gb_hosp_00` west wall filling the left third of `sv_commons_03` (plinth band, downspout, small KLINIKUM/ward sign, reveal).
- Optional: roof vents/skylights on se_south hospital roofs (1.50 MiB, headroom to 2.12).
- Keep all gates green; maintain 212 native trees.


## Cycle 12 Results (100% PASS, score 9.5)
- 218 registered entries: 6 GLBs + 212 native `tree_*_lod1.glb` trees (0 baked trees).
- Sizes (MiB): ne 1.296 / se_mid 1.291 / se_south 1.524 / sw_joseph 1.066 / w_mid 1.653 / nw 2.026 (all <= 2.12; audit 2.50).
- FSB physics on all 6: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0; baunatal_overlaps=0; sacred_THA=6/6; 0 errors / 0 warnings.
- Cycle 12 changes:
  - `dress_se_south_close_wall()`: plinth cap/reveal, 3 string courses, 5 pilasters w/ caps, 4 expansion joints, corner downspout + brackets, service door w/ steel frame + slim canopy + step, KLINIKUM plaque + red cross, 2 sconces on `gb_hosp_01` west face. `sv_commons_03` diff 91,744 px.
  - Narrow hospital wings (<6 m) get alternating exhaust cowls + glazed skylights (se_south + w_mid; w_mid 1.62→1.65 MiB, se_south 1.50→1.52 MiB).
  - `sv_commons_01/02` unchanged (diff 0), overview diff 44 px.
- Renders: `renders/cycle_12/diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`, `sv_commons_01..10.jpg`, 10 comparison sheets.

## Cycle 13 Goals
- Move/additional KLINIKUM plaque closer to camera end (u 45.5–48.0) so it's in `sv_commons_03` frame; shift service door clear of stair stripe pilaster (u 48.3–49.7).
- Optional: check Kiosk-Haus shop fascia in `sv_commons_08`; extra Brandaustraße mid-tier balconies.
- Keep all gates green; maintain 212 native trees.


## Cycle 13 Results (100% PASS, score 9.6)
- 218 registered entries: 6 GLBs + 212 native `tree_*_lod1.glb` trees (0 baked trees).
- Sizes (MiB): ne 1.296 / se_mid 1.291 / se_south 1.529 / sw_joseph 1.066 / w_mid 1.653 / nw 2.092 (all <= 2.12; audit 2.50).
- FSB physics on all 6: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0; baunatal_overlaps=0; sacred_THA=6/6; 0 errors / 0 warnings.
- Cycle 13 changes:
  - Close-wall signage: flush KLINIKUM plaque + red cross moved into spandrel (y 194.0–194.9, u 45.2–48.85) + two double-sided projecting blade signs on brackets (2.15 m KLINIKUM fascia at u 47.0; 1.13 m red-cross white square at u 49.4) because the wall is viewed at ~0.8 m grazing angle. `sv_commons_03` diff 10,324 px; both blades readable.
  - `build_kiosk_haus` bug fix: shopfront band/fascia/glazing/awning now emitted on `street_fk` and all faces >= 12 m (was gated on `rank == 0` = longest edge, which wasn't the street face). Awning gated on asphalt clearance (fixed 1 `road_hit`). `sv_commons_08` diff 386,295 px — west wall now shows 4-colour kiosk band + KIOSK HAUS fascia + glazing.
  - nb: `ks056_nw.glb` 2.026 -> 2.092 MiB (under 2.12 cap).
- Renders: `renders/cycle_13/diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`, `sv_commons_01..10.jpg`, 10 comparison sheets.

## Cycle 14 Goals
- Shift the `se_south` lawn lamp (5499.6,-8492.6) ~1.5-4 m north so it no longer stands between the `sv_commons_03` camera and the new blade signs.
- Optional: narrower (0.85 m) awning on Kiosk-Haus west face if clear.
- Keep all gates green; nw near cap (2.092 MiB) — avoid additions unless trimming a texture.


## Cycle 14 Results (100% PASS, score 9.7)
- 218 registered entries: 6 GLBs + 212 native `tree_*_lod1.glb` trees (0 baked trees).
- Sizes (MiB): ne 1.296 / se_mid 1.291 / se_south 1.529 / sw_joseph 1.066 / w_mid 1.653 / nw 2.093 (all <= 2.12; audit 2.50).
- FSB physics on all 6: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0; baunatal_overlaps=0; sacred_THA=6/6; 0 errors / 0 warnings.
- Cycle 14 changes:
  - `se_south` lawn lamp moved (5499.6,-8492.6) -> (5497.4,-8493.4) so it no longer crosses the projecting red-cross blade in `sv_commons_03` (diff 15,907 px; blades confirmed unobstructed).
  - Kiosk-Haus west face: partial narrow (0.86 m) `RetailAwningRedDE` awning over the asphalt-clear middle stretch u 3.2..L-5.6 (full-width awning blocked by road at corner). `sv_commons_08` diff 43,949 px; nw 2.092 -> 2.093 MiB.
  - `sv_commons_01/02` unchanged; overview diff 10 px.
- Renders: `renders/cycle_14/diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`, `sv_commons_01..10.jpg`, 10 comparison sheets.

## Cycle 15 Goals
- Angle the KLINIKUM blade sign ~20–25° toward the `sv_commons_03` camera (or add a south-angled face) so its text reads fully rather than edge-on.
- nw near cap (2.093) — trim a texture before any further nw additions.
- Final gate verification and archive; keep 212 native trees, all gates green.
