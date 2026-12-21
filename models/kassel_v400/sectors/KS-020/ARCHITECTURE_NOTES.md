# KS-020 — Wilhelmshöher Allee West / Wahlershausen Architecture Notes

## Identity & Setting
- **District**: Bad Wilhelmshöhe, Kassel (Tier 1 Hero) — western grand axial approach of **Wilhelmshöher Allee** toward Schloss Wilhelmshöhe & Herkules.
- **BBox**: `[1900, 2750, -7100, -6480]` (850 m x 620 m), terrain 189.7 m to 231.2 m (climbs steadily westward).
- **Key corridors**:
  1. **Wilhelmshöher Allee** (E-W axial boulevard, z ≈ -6835 to -6865): 4-lane dual carriageway + central KVG tram median (tracks along FSB `tram_rails` 2/4/7/8), flanked by continuous row of mature linden trees, granite curbs, concrete-block sidewalks, zebra crossings, NVV/KVG tram stops at **Hessischer Rundfunk** (x≈2060..2105, z≈-6855..-6873) and **Kunoldstraße** (x≈2606..2711, z≈-6806..-6824).
  2. **Lange Straße** (Wahlershausen historic town center, SW quadrant): narrow winding village street from (2296,-6852) south-southeast through (2330,-6901), (2352,-6933), (2413,-6956), (2475,-6997) to (2624,-6965) → dense cluster of 1–3 story historic half-timbered / stucco houses with clay gable/hip roofs.
  3. **Nord / West (Campus & clinics)**: Orthopädische Klinik complex (x 1930–2076, z -6690..-6580, heights 10–28.7 m), Mundus Senioren-Residenzen (x 2184–2236, z -6824..-6729, 22.5 m flat), Christuskirche & Gemeindepavillon (x 2177–2240, z -6614..-6593).
  4. **East / North-East**: Boarding House Wilhelmshöhe (x 2681–2728, z -6901..-6842, 13.8 m), commercial row along Kunoldstraße & Lange Straße (Sanitätshaus Wilhelmshöhe, Kasselerrad, Optic am Bergpark, Mandala Mode & Accessoires, Westour Erlebnisreisen).
  5. **Landeskirchenamt** (x 2228–2328, z -6931..-6863, 3162 m², 10.7 m) and **Alte Schule** (x 2588–2605, z -6984..-6973), **Geburtshaus Kassel** (x 2243–2261, z -6988..-6974) — historic Wahlershausen core landmarks.

## Architectural Character (from DOP20 & Panoramax/Commons photos)
- **Wilhelmshöher Allee**: grand wide avenue with green tree-lined central median carrying twin KVG tram tracks; pale granite curbs, block-paved sidewalks; 4–5 story 1900s Gründerzeit/Jugendstil apartment & villa blocks in cream/warm ochre plaster and sandstone, red clay gable/hip roofs, recessed casement windows, metal-railed balconies with flowers, ground-floor retail/dental/hotel signage.
- **Wahlershausen / Lange Straße**: intimate historic village core with 2–3 story pitched-roof houses, timber-frame/gabled facades (Zum Rammelsberg, Geburtshaus Kassel, Alte Schule), narrow sidewalks, red clay and dark slate roofs, dormers & chimneys.
- **Institutional / Modern infill**: Orthopaedische Klinik and Mundus Senioren-Residenzen are large 20–28 m flat-roofed/institutional blocks with ribbon/raffstore windows, pale plaster/grey concrete, roof HVAC.
- **Street furniture & vegetation**: KVG/NVV tram pylon stops, glass shelters at Hessischer Rundfunk and Kunoldstraße, park benches, StVO bollards & zebra crossings at Kunoldstraße/Lange Straße/Hessischer Rundfunk, mature linden avenue trees, trimmed privet hedges around villa gardens and clinic grounds.

## Cycle 2 Implemented Architecture (17 GLBs, all <= 3.45 MiB)
Builder: `build/build_ks_020.py` (plus `build/ks020_wings.json` multi-wing split table).

### Sub-block GLB layout
- **16 balanced building zones** (`ks020_wahlershausen_sw_00`, `ks020_campus_nw_01`, `ks020_wahlershausen_sm_02`, `ks020_allee_nm_03`, `ks020_campus_nw_04`, `ks020_campus_nw_05`, `ks020_allee_north_nm_06`, `ks020_allee_north_nm_07`, `ks020_wahlershausen_se_08`, `ks020_wahlershausen_se_09`, `ks020_allee_se_10`, `ks020_allee_se_11`, `ks020_allee_north_ne_12`, `ks020_allee_north_ne_13`, `ks020_allee_north_ne_14`, `ks020_allee_north_ne_15`) — 1.92–2.16 MiB each, ~38–42k verts each, 12–18 materials, 520 source buildings -> 555 pieces (multi-wing splits for Landeskirchenamt, Orthopädische Klinik, Mundus, Klinik Psychiatrie, ugAr, ugC7, Boarding House etc.), 25 tiny/asphalt-conflicted footprints skipped.
- **1 streetscape hero GLB** (`ks020_allee_streetscape.glb`, 3.350 MiB, 76.8k verts): Christuskirche 25 m stone shaft + 13.5 m slate spire + belfry/clock/cross; 1,800 tram rail/bed strip quads from FSB `tram_rails`; catenary masts/wires; Hessischer Rundfunk & Kunoldstraße platform slabs/shelters/NVV pylons; 19 continuous Allee sidewalk ribbon segments (rolling-median road edges on live FSB asphalt, solid `GraniteStoneDE` curb); 234 avenue + 42 side-street `RM_ZebraWhiteDE` zebra quads; benches, bollards, planters, postboxes, StVO signs, lamps; 8/10 hedges; 220 native mixed-species trees (`tree_linden/oak/birch/conifer_lod1.glb`).

### Facade & roof detailing
- Every building face uses monkey-patched compact true-3D recessed windows (`arch._emit_window_recessed = compact_recessed_window`, ~40 verts/window: recessed glass at `-rec`, 4 reveal jambs, projecting sill, mullion + transom).
- Adaptive multi-bay grids (2–3 bays on wide facades); OSM-driven `add_shopfront` glazed ground floors with awnings and fascia signs along Kunoldstr./Lange Str./Wilhelmshöher Allee; `add_balcony_stack` on selected mid-rise blocks; cheap proud Haustür portals on secondary faces; pitched-roof chimneys and flat-roof HVAC/stair bulkheads.
- Footprint engine: pathological OSM polygon hull fallback, DP simplification to convex quads/polygons, OBB fallback, live-asphalt clearance + collision-OBB clearance check (sampled 3x3 like audit).

## Cycle 2 Audit Summary (PASS)
- 17/17 GLBs pass format/physics; 0 errors, 0 warnings, 0 mask overlaps, 0 road hits, 0 levitation, 0 wheel sink, 0 curb wavy; sacred THA 6/6 intact; tree_close_outside=0.
- Registered entries: 237 (17 GLBs + 220 native trees); supersedes Cycle-1 `kassel_wilhelmshoeher_allee_west` entries; stale Cycle-1 GLBs/manifests removed.
- Score: 8.0 / 10 (Cycle 1: 6.2 / 10).

## Cycle 3 Focus (remaining improvements)
1. Recover remaining 25 tiny infill footprints where possible (micro boxes / shed geometry clear of asphalt) and add cornices/bay-window ornament.
2. Bespoke shop branding/lettering variety and richer historic plaster/roof color palette.
3. Roof dormers, skylights, parapet variation/railings on flat roofs.
4. Sidewalk ribbons/curb ramps for Lange Straße & Kunoldstraße side streets; tactile strips at zebra crossings.
5. Photo-matched tree species/pit spacing along Allee median.

## Cycle 3 Implemented (2026-12-18)
- Flat roofs: `cycle3_flat_roof` override (`roof_gravel_de`/`roof_gravel_warm_de`/`roof_bitumen_de` PBR deck + tonal patches + `ParapetCopingDarkDE` dark projecting copings) and `add_flat_roof_details` (mechanical penthouses w/ louvers+caps, HVAC units, skylight monitors, ducts, perimeter railings 2 bars + posts on roofs >= 320 m2).
- Footprints: area-matched `_choose_source_poly` (LOD2/LoD1 hull vs true polygon) + `_precompute_suppression` (53 suppressed: 37 style duplicates + explicit 2/23/189/264/408 + auto 5/11/14/17/18/19/22/24/27/29/30) + tiny detached infill OBB recovery (13, 28, 41, 75, 81, 91, 104, 116, 124, 125, 127, 150, 153, 157, 158, 161).
- Ornament: 152 projecting cornice/belt bands + eave cornices, 87 3-sided Erker bay windows, 219 gable dormers, twin terracotta chimney pots, 7 bronze institutional plaques; `plaster_sand_de`/`plaster_ochre_de`/`roof_clay_dark_de` PBR variants registered in `MaterialBank._tex_specs`.
- Shops: 36 bespoke `make_shop_sign_tex` fascia signs (brand bg/fg colors, OSM + curated names) on POI-facing face, 8 new `Awning*DE` colors, awning asphalt clearance auto-skip.
- Streetscape: `_emit_compact_sidewalk` + `add_side_street_sidewalks` (12 km granite-curb ribbons along Lange/Kunold/Rammelsberg/Alt Wahlershausen/Bach/Schul/Stephan/Heinrich-Wimmer), `GranitKanteDE` granite PBR curb material, tactile crossing pads (`TactileYellowDE`), compact LED lamps (`_add_compact_lamp`), compact alpha-MASK hedges (`add_hedge_compact`), 407 native trees (69 avenue lindens >=7.6m + 338 bin-capped garden) + 37 `add_tree_pit_baumscheibe` pits.
- Christuskirche: stepped corner buttresses, string/eave cornices, 4 copper-capped corner pinnacles, tall belfry louvres + lancets, copper spire lucarnes, clock dials w/ hands, copper cross finial; nave 436 copper ridge crest/cross.

## Cycle 3 Audit & Score (PASS)
- Audit `qa/audit_cycle_03.json`: 17/17 GLBs PASS (max 2.900 MiB zones, streetscape 3.217/3.45 MiB), 780,984 verts total, 424 entries (17 GLBs + 407 trees), road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, baunatal_overlaps=0, sacred THA 6/6, tree_close_outside=0.
- Renders `renders/cycle_03/` (12 diagnostics incl. Christuskirche/clinic/Mundus/Lange/Kunold + 10 comparison sheets).
- Score: 8.9 / 10 (Cycle 2: 8.0; Cycle 1: 6.2).

## Cycle 4 Focus
1. Bespoke storefront logos/hanging blade signs + deeper shopfront retrofits on tight-Allee facades; institutional entry canopies.
2. Photo-matched flat-roof mechanical placement (stair bulkheads near cores, clustered chillers/skylight grids) and less noisy gravel tiling at grazing angles.
3. Gothic arched windows + copper roof/low transept detail on Christuskirche nave 436; additional dormers/balconies on Wahlershausen cottages & Allee apartments.
4. Grade-clamped `BordsteinGranitDE` curbs on selected flat street segments + driveway curb-cut aprons and junction sidewalk corner closures.
5. Photo-matched tree species clusters (oak/linden in clinic parks, birch/conifer on slopes) + targeted tree-crown shading/understory shrubs in Wahlershausen gardens.

## Cycle 4 Implemented (2026-12-19)
- **Christuskirche (hero)**: `add_christuskirche_nave()` replaces generic bld 436 with bespoke Neo-Gothic sandstone ashlar nave + 2 lean-to side aisles, 4 steep slate roof slopes + stone gable triangles, 14 clerestory paired lancets + 12 aisle lancets + east choir lancet/oculus, 16 stepped buttresses with granite set-offs/gablets, 12 clerestory pilasters, carved Gothic south portal (oak double door, archivolts, tympanum, 3 granite steps), west vestry + pointed oak portal, copper eave gutters/downspouts/ridge crest/cross/flèche; 7.2k verts; collider + 2 masks. **UV-winding fix in `emit_world_quad`** restored proper meter-scaled UVs on all flipped wall faces (stone_wall_de constant-UV tris 11% -> 0.0%). `fixed_pitched_roof` monkey-patch fixes mapkit hip-roof hole bug (house 370 green eave patch).
- **Churchyard**: `add_christuskirche_churchyard()` — south aisle promenade, east choir walk, north garden walk, tower forecourt, portal landing, portal approach, east-west cross walk + radial link, 55 paved slabs (`ChurchyardPavingDE`), 37 low stone edging pieces (`ChurchStoneEdgingDE`/granite), 2 bespoke stone-and-oak benches facing the church, 3 granite bollards, oak-tree keep-outs, 4 shrub borders (all off GM_ASPHALT).
- **Storefronts**: double-sided hanging blade signs + logos (`ShopSign_BladeAtlasKS020`, 16 kinds, shop_kind propagated), glazing decals, slim fallback canopies, and 185-unique house-number atlas (`ShopSign_HouseNumAtlasKS020`, `HouseNumberPlateDE`) on 357 addressed buildings.
- **Streetscape**: 18 driveway curb-cut aprons + 7 junction sidewalk corner closures; tactile pads raised to curb-apron top (`gy-0.18..gy+0.148`, 24 placed); 15/18 understory hedges; 407 native trees with photo-matched species clusters (clinic parks oak/linden, slopes birch/conifer, Wahlershausen mixed linden/oak/birch/conifer).
- **Roofs & facades**: `add_flat_roof_details` core-clustered headhouse/plant room/chillers/skylight rows/ducts/railings; calmer gravel (rough 0.97, normal 0.24); expanded dormers/balconies/entry portals; hinged wooden shutter pairs (`ShutterGreenDE`) on historic facades.
- **Curbs**: grade-clamp audit (`_curb_audit_ok`) implemented but `BordsteinGranitDE` ribbons still tripped the auditor PCA-bin step heuristic on curved/beveled sidewalks; emission kept on `GranitKanteDE` (granite PBR) to hold `curb_wavy=0`.

## Cycle 4 Audit & Score (FINAL — PASS)
- `qa/audit_cycle_04.json` (09:37 UTC): 17/17 GLBs PASS, 0 errors/warnings, 840,772 total verts, 424 entries (17 GLBs + 407 trees), sizes 2.554–3.160 MiB zones + streetscape 3.422/3.45 MiB, `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`.
- Renders `renders/cycle_04/` (15 pipeline diagnostics incl. Christuskirche/clinic/Mundus/Lange/Kunold/overview, 10 comparison sheets, plus 13 extra diagnostics: church nave/SE/west, Allee storefronts x2, targeted shop rows x3, aerial, sidewalks, roofs, corridor, circle).
- Score: 9.3 / 10 (Cycle 3: 8.9; Cycle 2: 8.0; Cycle 1: 6.2).

## Cycle 5 Focus
1. Rebalance `ks020_allee_streetscape` (3.422/3.45 MiB) before adding anything: trim curb station count / churchyard slab seg / move props into zone GLBs.
2. Revisit `BordsteinGranitDE` on strictly linear, non-beveled flat runs only if a synthetic clamp satisfies the PCA-bin audit.
3. Auto-nudge the 3 rejected understory hedge lines; add more garden hedges + churchyard close-up diagnostics (bench/bollard/slab joints).
4. Expand shopfront retrofits + blade-sign coverage on remaining Wahlershausen north-side shops; verify per-shop logo kind atlas.
5. Further DOP20-matched flat-roof placement on Landeskirchenamt/Orthopaedische Klinik/Mundus (parapet & HVAC core alignment) and more Wahlershausen dormers/shutters.

## Cycle 5 Audit & Score (FINAL — PASS)
- `qa/audit_cycle_05.json` (06:57 UTC): 17/17 GLBs PASS, 0 errors/warnings, **859,035** verts, **504** entries (17 GLBs + 487 native trees, +80 garden trees), sizes 2.618–3.204 MiB zones (`campus_nw_05` 3.204 max) + streetscape **3.3236/3.45 MiB** (0.126 MiB headroom), `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0` on all 17, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`.
- Key Cycle 5 changes: exact Gate-6d rehearsal `_curb_audit_ok()` (margin 0.030/0.060) => parser-exact `BordsteinGranitDE` on 3 flat Allee runs (S x2306-2510, S x2604-2649, N x2288-2351); side-street chunks stay `GranitKanteDE` (welding across chunks makes per-chunk rehearsal unsafe). Churchyard: portal approach/landing aligned to x 2190.65-2193.45, low wrought-iron rail on granite posts at z=-6618.45 (3 runs), 5 hex concrete planters, oak/slate notice board, +east border hedge. 5 new OSM shops (Schloss-Apotheke 226, Edna 402, Il Divo 34, Matterhorn-Stuebli 164, Hotel Schweizer Hof 71) + 4x5 blade atlas with HOTEL cell + pharmacy/hotel awning styles. 7 institution steel/glass entrance canopies on faces chosen by `choose_institution_entry_face()` (corridor clearance sampling). DOP20-matched flat-roof profiles for clinic/mundus/landesk/psych. Shutters `idx%2==0` (146), dormers 368, balconies 37, hedges 20/20.
- Renders `renders/cycle_05/`: 15 pipeline renders + 10 comparison sheets + 34 diagnostic renders (including new churchyard portal/rail/planter, curb_bordstein, 7 canopy close-ups, 5 new shop closes).
- Score: 9.5 / 10 (C4 9.3, C3 8.9, C2 8.0, C1 6.2).

## Cycle 6 Focus
1. Extend `BordsteinGranitDE` to remaining flat Allee runs / side-street chunks using full per-component audit simulation.
2. Polish churchyard lawn strip between cross walk and rail (low bollard lights / flower beds) and notice-board typography.
3. Refine Landeskirchenamt/Mundus roof skylight columns vs DOP20 and check `diag_canopy_psych` street-side facade dressing.
4. More Wahlershausen dormers/shutters/understory within 3.18–3.20 MiB zone headroom.

## Cycle 6 Implemented (2026-12-20)
- **Curbs**: `_curb_profile` / `_curb_span_metric` / `_curb_pick_span` full-run Gate-6d rehearsal; `_emit_compact_sidewalk(..., prof=, bord_ranges=)` selects BordsteinGranitDE per quad range. Allee: 3 whole + 5 sub-spans (8 total). Side streets: whole cleared runs emitted as single full-profile ribbons; 11 runs carry BordsteinGranitDE (5 WHOLE + 6 SUB). Side pitch 3.2 -> 3.4 m.
- **Churchyard**: 4 low bollard lights (`BollardLensDE`), 3 raised stone-kerbed flower beds (`BotanicalLeafMaskDE` + `FlowerBloomRose/Yellow/LilacDE`), notice board texture `ShopSign_ChurchNoticeKS020v2` (384x186) with real DejaVu typography, double-sided.
- **Signage font fix**: mapkit `_load_font` returned PIL 10 px default in this container; added `_ttf`/`_fit_font`/`_make_sign_tex_ks020` bound to `mat_bank.make_shop_sign_tex`; regenerated house-number atlas v2 and blade atlas v2. All shop fascias, LANDMARK_PLAQUES, Psychiatrie pylon now use readable DejaVu Sans/Serif Bold.
- **Psychiatrie frontage**: `add_psychiatrie_frontage()` — 2 hex planters, double-sided roadside pylon sign (`ShopSign_PsychPylonKS020v2`, frames thinned so printed faces are +1.2 cm proud), 1 bollard light. Bronze plaques aligned beside entry portals on all 7 institutions.
- **Flat roofs**: Landeskirchenamt 5 skylights; Mundus 3 skylights + central glazed atrium lantern.
- **Shutters/hedges/rails**: want_shutter adds odd-indexed Wahlershausen houses without shops (+37 -> 183); +6 garden hedges (26/26); tram rails RDP-simplified (600 -> 324 segments, kept wheel-sink 0 thanks to per-segment surface lifting).

## Cycle 6 Audit & Score (FINAL — PASS)
- `qa/audit_cycle_06.json` (13:21 UTC): 17/17 GLBs PASS, 0 errors/warnings, **867,021** verts, 504 entries (487 trees), sizes 2.667-3.230 MiB zones + streetscape **3.3074 MiB**, all FSB checks 0, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, 0 Cyrillic / SOF2 / WebP / Draco / baked trees.
- Renders `renders/cycle_06/`: 15 pipeline + 10 sheets + 40 diagnostics.
- Score: 9.7 / 10.

## Cycle 7 Focus
1. Optional remaining Allee `GranitKanteDE` curved runs: could test intermediate station pitch 2.8 with per-span rehearsal for 2-3 more short spans without losing budget.
2. Psychiatrie frontage: add wall-mounted institutional lettering / window light-box decals on face 2 + refine pylon sign readability (larger panel).
3. Verify blade-sign legibility at 384 px tier; consider fewer unique sign textures per GLB (shared sign atlas) to keep q74/512 tier in streetscape.
4. Roofs: tune Mundus atrium lantern centre toward DOP20 u~0.57 / v~0.53; verify Landeskirchenamt row vs DOP strip.
5. More Wahlershausen balconies/shutters on remaining odd-indexed shop houses if zone budget permits; replace pylon/planter relative coords with frontage-derived offsets.

## Cycle 7 Implemented (2026-12-20)
- **Curbs**: `_curb_span_metric` threshold tuned to 0.0375/0.075 (verified exact vs audit exported components). Allee BordsteinGranitDE: 11 runs/sub-spans (4 whole + 7 sub). Side streets: 16 runs (11 WHOLE + 5 SUB) across 54 ribbons / 963 stations; 18 curb-cut aprons + 7 junction closures.
- **Psychiatrie frontage**: pylon enlarged `hw=1.22`, `y=gy+1.88..2.53`, condensed DejaVu texture `ShopSign_PsychPylonKS020v3` (512x136); new `ShopSign_PsychWallKS020v1` (1024x84) wall lettering band on face 2 at `gy+4.28..4.75` with dark backing and two DarkMetalFrameDE support legs to `gy-0.22` (grounded, levitation=0).
- **Blade atlas v3**: 480x480 (4x5 cells 120x96), condensed TTF fit, q90; `_emit_shop_blade_and_decal` plate 0.92x0.78 m.
- **Mundus roof**: skylight monitors 3x (`s_ou_off=0.34, s_ov0=0.34, s_span=0.56, s_su=1.00, s_sv=0.46`); central glazed atrium lantern relocated to `uv_to_w(0.18, 0.28)` (~world 2212, -6789), 3.9x2.8 m kerb, 1.82x1.27 m glass deck+0.30..0.74, 3 cross mullions + ridge bar. C6 lantern had been blocked by equipment clearance; C7 verified visible.
- **Audit**: `qa/audit_cycle_07.json` 17/17 PASS, 0 errors/warnings, 867,211 verts, 504 entries (487 trees), zones 2.6673-3.2303 MiB, streetscape 3.3151 MiB, all FSB checks 0, THA 6/6, Baunatal 0 overlaps.
- **Renders**: `renders/cycle_07/` 15 pipeline + 10 sheets + 45 diagnostics (5 new).
- **Score**: 9.8 / 10.

## Cycle 8 Focus
1. Reclaim ~30-50 KiB in streetscape (e.g. trim redundant diagnostic-only textures / simplify tram catenary or distant hedges) to bring streetscape comfortably under 3.35 MiB while keeping all 11 Allee + 16 side runs.
2. Split long blade-sign labels (HOTEL SCHWEIZER HOF, etc.) into 2 lines or widen plate to 1.05 m for 384 px clarity; check `diag_blade_legibility_apo`/`diag_shops_north_row`.
3. Psychiatrie south wing ground floor: add glazed window band / entrance signage variation so forecourt alcove isn't the only dressed spot.
4. Test adding 2-3 more side-street BordsteinGranitDE runs at pitch 3.2 (18 pass rehearsal) if budget reclaimed; visually verify each new span.
5. Optional: check remaining 15 curved Allee GranitKanteDE runs for any short flat sub-span newly passing at 0.0375/0.075.
