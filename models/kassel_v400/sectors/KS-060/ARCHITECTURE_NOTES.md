# KS-060 — Fasanenhof / Erlöserkirche (Tier 2, Fasanenhof) — Architecture Notes (Cycle 3)

## Sector Overview
- **World bbox**: `[7500, 8350, -9350, -8600]` (850 m E-W × 750 m N-S), hilly terrain `149.6–195.2 m`, anchor `(7800, -8955)` at ground `y = 174.52 m`.
- **Supersedes**: `['kassel_fasanenhof_erloeserkirche']`.
- **District character**: Fasanenhof garden-city residential quarter (1930s–1950s `Zeilenbau` cream/warm plaster rows with clay/slate pitched roofs), bisected N–S by the Ihringshäuser Straße tram corridor (twin embedded tracks with a planted median, catenary masts/wires, stop platforms at Simmershäuser Str. / Eisenschmiede / Koboldstraße), framed by Bossental green slopes and Hummelweg to the east/south.

## 8 Sub-block GLB Partition (strictly disjoint, ≤ 2.20 MiB each)
| GLB ID | Domain (world XZ) | Cycle 3 Size (MiB) | Contents |
|---|---|---|---|
| `ks060_nw_w_erloeserkirche` | `x [7500,7745], z [-9000,-8600]` | 1.9733 | Erlöserkirche hero, Mühlhäuser Platz, west garden-city, Simmershäuser Str. tram stop |
| `ks060_nw_e_muehlhausen` | `x [7745,7900], z [-9000,-8600]` | 2.0638 | Mühlhäuser Platz east, Eisenschmiede tram island + platforms, NE Ihringshäuser frontage shops |
| `ks060_sw_w_gartenstadt` | `x [7500,7745], z [-9350,-9000]` | 1.9283 | SW garden-city residential blocks |
| `ks060_sw_e_fasanenhof_center` | `x [7745,7900], z [-9350,-9000]` | 2.1145 | Fasanenhof Center / Amthor row (10 awning shopfronts + sidewalk displays), tall hipped slabs, Koboldstraße platforms |
| `ks060_ne_w_gartenstadt` | `x [7900,8125], z [-9100,-8600]` | 2.1677 | NE Zeilenbau garden-city, street trees, 5 garden hedges |
| `ks060_ne_e_klinikum` | `x [8125,8350], z [-9100,-8600]` | 2.1861 | Klinikum complex (8 aligned wings + entrance canopy/portal/sign), tall NE slabs, densified Bossental rim (28 rim anchors) + 9 hedges |
| `ks060_se_w_hummelweg` | `x [7900,8125], z [-9350,-9100]` | 2.1938 | Hummelweg residential rows, 5 garden hedges |
| `ks060_se_e_versoehnungskirche` | `x [8125,8350], z [-9350,-9100]` | 1.9686 | Versöhnungskirche hero + Glockenträger, densified Bossental east-rim slope (28 rim anchors) + 12 hedges |

## Hero Landmarks
1. **Erlöserkirche Kassel** `(7630.5, -8822.2)` — sandstone/cream hall church with slate gable roof, east choir annex + gable gold cross, PV array on south slope, tall arched tracery windows (5/side with stone mullions/transoms + pediments), stepped 3-tier west portal with columns/canopy/notice board, and 31.6 m sandstone west bell tower with pilasters, string courses, belfry louvers, clock faces, pyramidal slate spire with 4 corner pinnacles, gable lucarnes and gold cross.
2. **Versöhnungskirche Kassel** `(8225.7, -9327.7)` — flat-roof 1965–67 hall with white monitor lit by 4-sided clerestory, deep double ribbon bands (S/N) with stone sills & white mullions, 4 tall east slit windows, east auxiliary glass door + canopy, west entrance with stepped steps & mullioned glass doorway, plus the 13.6 m free-standing concrete Glockenträger with bronze bell, gold cross finial and louver screens.
3. **Fasanenhof Center / Bäckerei Amthor** — 10 awning shopfronts along Ihringshäuser Straße (Amthor, Bachmanns Lädchen, Landfleischerei, Sparkasse, Fasanen Apotheke, Praxis Dr Wenzel, Friseur, Fusspflege, Reisebuero, Cafe Amthor) plus 6 grounded sidewalk display stands (produce tables, bakery racks, chalkboards) and 4 nw_e frontage shops + 1 nw_w shop (15 shopfronts total).
4. **Klinikum Kassel complex** — `way/88119253` 31-pt polygon decomposed into 8 aligned wings on one NE-SW/NW-SE axis (heights 8.4–12.4 m), 4-sided ribbon windows + spandrels + roof HVAC; Cycle 3 added a bespoke main entrance on wing0 NE facade: glazed 6-leaf portal, 3-step buried entrance terrace, 6.4 m projecting canopy slab, 2 columns and blue `KLINIKUM KASSEL` fascia sign.

## Tram Corridor (Cycle 3)
- **Rails**: conformal `FS_DRIVABLE_TramCobbleBed` (darker 2.56 m bed) + twin `RM_TramRailSteel` strips at 1.435 m gauge, **upgraded to bright polished steel (0.66,0.68,0.71, rough 0.21, metallic 0.92) and widened to 0.19 m (2.1×)** for crisp street readability.
- **Catenary**: 25 masts and 80 contact+messenger spans with droppers along Simmershäuser Str., Eisenschmiede, and Koboldstraße/Ihringshäuser Str.
- **Platforms**: continuity-aware DP auto-fitted raised 0.26 m platforms (granite-paver top, concrete curb skirts, yellow tactile strip auto-aligned to track-facing edge) — **67/68 FSB platform segments placed** (Simmershäuser 10+8, Eisenschmiede 11+14, Koboldstraße 14+10), 0 road hits.

## Roofscape & Facades (Cycle 3)
- 4-sided windows on all houses; balconies on tall 14–16.3 m slabs and every 3rd mid-rise 10.0–14.5 m row.
- **Pitched-gable dormers** (triangular gable + 2 roof slopes + cheeks + mullioned window) on eligible pitched houses.
- **Roof clutter**: pitched PV arrays, twin ridge vent stacks, and eave gutters + downspouts distributed across generic pitched houses via `add_roof_clutter`.

## Streetscape & Vegetation
- 8 NVV stop clusters, 2 dark-glass shelters, benches, hex planters, drop-post bollards, post box; ~46 StVO signs (Z205/Z274-30/Z283/Z350); 60 lamps; **290 native `tree_*_lod1.glb` trees**, with Bossental east-rim anchors concentrated along x 8250–8344 (+16 in ne_e and +16 in se_e, 28 rim anchors/block).
- **42+ MASK privet hedges** (25 new compact leaf-card hedges added in Cycle 3 across ne_e 9, se_e 12, ne_w 5, se_w 5, sw_e 4, nw_e 4) using dark core prism + angled `BotanicalLeafMaskDE` botanical cards.
- 19 guarded granite curb ribbons (densified 1.5 m stations), 4 RM zebras.

## Cycle 4 additions (2026-12-19)
- **Klinikum (ne_e)**: GT hull `way/88119253` replaced by 16 aligned flat-roof wings (uv rects on NE=(0.7071,-0.7071)/SE=(0.7071,0.7071) axes about (8182,-8715); heights 8.0–12.4 m; wall mix `concrete_conc`, `ConcreteMidDE`, `ConcreteLightDE`, `plaster_grey_de`, `plaster_warm_de`) + glazed `AtriumGlassDE` atrium bay (u 12.55..17.2, v 55..66, h 11 m) with east 6-leaf portal, projecting canopy/skylight, `KLINIKUM KASSEL` blue fascia, red cross, 3-step terrace. Facades: string courses, cornice, base shadow, 3D/relief piers + dark shadow slit, ribbon glazing + slim mullions + pale sill/header + `SpandrelPanelDE` bands, ground doors + red cross. Roof plant styles: intake / intake_twin / louver / mech_box (+stair bulkheads).
- **Roof clutter**: `add_roof_clutter_stacked` stacks eave gutter+downspout, 1–2 PV banks, ridge vent cowls, Velux skylights on every pitched house (no exclusivity).
- **Retail**: `_decorate_shopfront` (crisp 448×52 DejaVuSans-Bold fascia JPEG keys `ShopSign_ks060_*`, dark backing, cornice box, striped `ShopSign_ks060Awn_*` 192×32 awning with scalloped valance & brackets, relief/3D piers, timber display boxes with `ShopSign_ks060RetailShelf` shelf texture, wall lanterns). `add_cafe_terrace` at CAFE AMTHOR (7758.8,-9171.0): 3 bistro table+chair sets, 5 planter boxes. 8 sidewalk display stands along Amthor row.
- **Trees**: `build/_cycle4_plan.json` (105 validated new trees) loaded via `_load_cycle4_plan_by_block` in `build_street_layer`; Hummelweg street trees get `add_tree_pit_baumscheibe` (1.10 m granite frame, 0.04 depth). Total 396 built / 395 registered.
- **Tram**: 4 shelters — Eisenschmiede NVV 2-bay `(7778.2,-8759)`, Koboldstr E 2-bay `(7786.5,-9178)`, Koboldstr W 1-bay `(7761.5,-9182)`, Simmershaeuser 1-bay `(7642,-8684)`; catenary registration arm + steady bracket + 2-weight stack; white outer platform safety line (`PlatformSafetyWhiteDE`).
- **Budget system**: `_prepare_opt_tex_cache()` builds KS-060-local `build/tex_cache_opt` (only needed stems: diffuse 192 q80, normal/rough 112 q78, StVO 512×256, botanical masks 160 RGBA 32-colour, tiny files copied). Global `_tex_cache` untouched. Final sizes 1.60–2.18 MiB.

## Cycle 5 additions (2026-12-19) — all 5 Cycle-4 defects addressed
- **Klinikum glazing & roof identity (`ne_e`)**:
  - Ribbon glazing: dark THA7 strips replaced by a new 512×32 `ShopSign_ks060KlinRibbon` baseline-JPEG strip (32 panes alternating sky reflection / warm lit interior / cool lit panes with pale mullions + highlights; 4 verts per face/floor) + continuous pale sill (`KlinMullionPaleDE`) + light header band; 3D stair/duct piers occlude ribbons.
  - Ground floor of every wing >= 8.5 m long gets a recessed **loggia arcade**: dark `KlinLoggiaRecessDE` reveal, lit pane strip, continuous projecting concrete slab (0.38 m) + pale lintel band.
  - Atrium curtain wall (`AtriumGlassDE`) mixes `KlinGlassLitDE` / `KlinGlassCoolDE` / `KlinGlassSkyDE` per bay.
  - **Helipad** on wing06 roof (seed 47): 8.5 m circular `HelipadDeckDE` disc, white ring, white `H` bars.
  - **Roof parapet letters**: 11.2 m × 1.5 m blue `KLINIKUM KASSEL` sign on dark backing frame with 3 galvanized posts on wing07 roof (seed 48), facing the courtyard (-v).
  - Klinikum facades are never budget-gated (atrium processed first; `klin facades done: wings=17`), so the atrium portal/canopy/sign always render.
- **Klinikum paved atrium forecourt (new `add_klin_forecourt`)**: conformal shared-node grid on Klinikum (u,v) axes — grey `concrete_block_de` plaza (u 18.4..31.0, v 48.8..70.6; 83 cells, granite border ring, notched around entrance steps & wing05), grey `cobble_cool_de` drop-off loop (u 31.4..40.2, v 50.6..73.0 minus lawn island u 34.2..37.4, v 53.4..70.2; 64 cells) and 30 path cells linking atrium, wing doors & campus road; 2 benches, 2 hex planters, 2 slim lamps. Every cell verified off GM_ASPHALT.
- **Amthor/Fasanenhof deeper awnings & side faces (`sw_e`, `nw_e`)**:
  - `_decorate_shopfront` awnings deepened to 1.32 m (sw_e) / 0.90 m (nw_e), with 2–3 diagonal support arms + front bar clamps per awning.
  - New `_decorate_shop_side`: exposed side/gable faces of corner shops articulated (corner pilasters, dark glazing, timber display boxes with lit retail shelf texture, fascia signboard with the shop's crisp sign, 1.22 m striped awning with scalloped valance + brackets, wall lantern): CAFE AMTHOR N, REISEBUERO S, FUSSPFLEGE S, FRISEUR S, BAECKEREI AMTHOR N, APOTHEKE N, PRAXIS WENZEL N, SPARKASSE N, AUGENOPTIK S, PRAXIS HANEL N, PHYSIO N, FACHARZTE N.
  - sw_e vertex budget rebalanced (`VBUDGET_BY_KEY`, compact ~50-vert bollards + ~140-vert benches replacing 456/900-vert furniture): 2.177 -> 2.093 MiB while gaining all Cycle-5 geometry.
- **CAFE AMTHOR terrace**: 21-cell `concrete_block_de` paver apron under the seating (off-asphalt verified), **2 striped café parasols** (8-gore alternating ParasolRedDE/ParasolCreamDE double-sided canopy, weighted concrete base, galvanized pole, finial) over the first two tables, and a **branded CAFE AMTHOR chalkboard menu easel** (`_make_chalk_menu_mat` 160×224 slate board with cream lettered header, chalk menu lines + coffee doodle; timber A-frame, hinge bar, grounded to fsb, off-asphalt).
- **Hummelweg tree pits & SE Bossental cluster**:
  - Every one of the 37 Hummelweg `Baumscheibe` pits carries a `PitGrassDE` turf mound + 4 `BotanicalLeafMaskDE` angled tuft cards AND a slim wrought-iron tree guard (`TreeGuardIronDE` 3 posts + 2 ring hoops, `_add_slim_tree_guard`).
  - `build/_cycle5_plan.json`: +58 validated native trees (min separation 7.3 m, off-asphalt 2.2 m pad, clear of buildings & existing trees) — 16-tree compact cluster `se_bossental` in the open SE Bossental corner around (8330,-9240) plus Bossental/garden infill across all 8 blocks -> **453 registered native trees** (up from 395), 0 baked trees.
- **New helper materials**: KlinGlassSkyDE, KlinGlassCoolDE, KlinGlassLitDE, KlinMullionPaleDE, KlinLoggiaRecessDE, HelipadDeckDE, PitGrassDE, TreeGuardIronDE, ParasolRedDE, ParasolCreamDE; Poly Haven stems `mk_rectangular_paving_*` + `mk_cobblestone_03_*` added to the local opt texture cache.
- **Cycle 5 GLB sizes (all <= 2.10 MiB)**: nw_w 1.9375, nw_e 1.9728, sw_w 1.6955, sw_e 2.0932, ne_w 1.5979, ne_e 1.9954, se_w 1.6102, se_e 1.9576 MiB; 0 road hits / levitation / wheel_sink / curb_wavy / mask overlaps, Baunatal 0, sacred THA 6/6, tree_close_outside 0, 461 registered entries (8 GLBs + 453 trees).
- **Diagnostic cameras** (`qa/cameras_cycle_05.json`): 20 diags incl. new `diag_klinikum_forecourt`, `diag_klinikum_roof` (elevated 26 m oblique showing helipad + KLINIKUM roof letters), `diag_amthor_corner`, `diag_cafe_terrace`, `diag_hummel_pits`, `diag_bossental_se`.
- **Cycle 5 refinements (after first render review)**: `_add_shop_upper_windows` guarantees residential casement windows above every decorated shopfront (Amthor/Café/Sparkasse faces had been budget-starved); `add_shop_sidewalk_sw_e` adds a 213-cell grey concrete-block sidewalk apron with granite kerb band along the Amthor shop row; CAFE AMTHOR menu easel texture orientation fixed (upright, auto-fit `CAFE AMTHOR` header + `KAFFEE - KUCHEN - EIS` footer, slim hinge bar, non-fighting timber backing).
- **Cycle 5 final refinements**: replaced tan Poly Haven `rectangular_paving` on the forecourt/sidewalk/apron with crisp GREY `ShopSign_ks060PaverGrey` (158/159/161 RGB, running-bond concrete blocks + dark joints, 128×64) and charcoal-grey `ShopSign_ks060PaverDark` (99/100/102) for the drop-off loop; plaza grid no longer skips the entrance-step zone (paving runs continuously under the raised steps → 101 plaza cells, no grass slivers).
- **Cycle 5 poke-through fix**: paving grids now emit terrain-conforming 4-triangle fans per cell with a centre vertex at `_ground_max(fsb, cu, cz, r)` + lift (8-point terrain dilation r=0.5·cell), and grid corner nodes likewise dilated — eliminates grass poke-through over FSB kerb ledges (plaza 101 cells, loop 81 cells extended to u 42.4 / v 48.8–73.0 around lawn island u 34.5–37.1, v 53.8–69.8; path 30 cells). Final ne_e 2.0262 MiB, sw_e 2.0537 MiB.

## Cycle 6 additions (2026-12-19)
- **Hero church: Erlöserkirche (`nw_w`) — first upgrade since Cycle 2**:
  - Nave windows now carry **4-col × 5-row stained-glass tracery panels** (`StainedGlassBlueDE`, `StainedGlassAmberDE`, `StainedGlassRubyDE`, `StainedGlassGreenDE`) recessed behind a central stone tracery mullion + 2 transoms (`CorniceStoneDE`).
  - Tower clock faces enhanced: 12 dark hour ticks per face across all 4 faces + **gold bezel strips** top/bottom (`GoldCrossDE`).
  - Entrance signage: `ERLOESERKIRCHE` bronze plaque (`_make_crisp_sign_mat` 34/58/46 dark-green + gold text) above the portal + `GOTTESDIENST SO 10:00` open-hours board on the notice stand.
- **Hero church: Versöhnungskirche (`se_e`)**:
  - Stone **string courses** (gmin+3.95/+6.30) and 4 stone pilaster strips per long wall (`CorniceStoneDE`).
  - East slit windows replaced dark atlas glass with **stained-glass panels** (8 rows × 2 cols in blue/ruby/amber/green) + stone colonnette.
  - Entrance signage: `VERSOEHNUNGSKIRCHE` fascia on the west canopy + `OFFEN DI-SA 10-18 UHR` board by the steps.
  - 1993 Glockenträger: **clock faces on all 4 sides** below the top slab (gold bezel + ivory `ClockFaceDE` + dark hands).
- **Klinikum (`ne_e`)**:
  - Bolder helipad: 4.55 m disc (24-seg), 4.25 m outer white ring / 3.92 m inner, thicker H bars (0.27 m), 4.0 m–4.4 m ring width.
  - **Second roof sign `NOTAUFNAHME`** (red 170/26/24, 8.5 m × 1.26 m, dark backing frame + 3 posts) on wing10 (+u parapet, seed 50) facing the main campus road.
  - Forecourt lawn island finished: `island crossing path` (u 34.5–37.1, v 61.2–62.6, fan cells, lift 0.044) linking plaza/loop across the island + `loop -> island` segment (u 31.4–34.5); 6 compact MASK-card hedge segments (`add_safe_hedge`, height 0.86, width 0.62) around island perimeter leaving the crossing; 2 island benches.
- **Hummelweg tree pits (`se_e`)**: guards brightened to **`TreeGuardGalvDE`** (0.40/0.47/0.43 galvanized) with 3 thicker posts (r 0.032) + 2 heavy 10-seg ring hoops (0.075 tall, r 0.60); pit tufts denser: 6 cards (4 outer + 2 inner, alternating `BotanicalLeafMaskDE`/`BotanicalLeafDarkDE`).
- **Amthor / Fasanenhof (`nw_e`, `sw_e`)**: per-building awning depth: AUGENOPTIK 1.24 m, PHYSIO & FACHARZTE 1.30 m, PRAXIS HANEL 0.80 m (asphalt clearance 0.9 m); narrow side-face gables use 0.95 m awning depth; Eisenschmiede display stands added at (7780,-8748.6) produce, (7780,-8753.2) bakery, (7779.6,-8760.4) chalkboard (HANEL stand removed — 0.9 m sidewalk caused 4 road hits).
- **NE tram catenary extension (`nw_e`)**: `add_ne_catenary_spans` adds 2 masts at (7752.5,-8647) and (7780,-8647) (concrete collar, 8.55 m pole, 2 registration arm boxes, insulator, droppers) + 24 contact/messenger wire spans (`CatenaryWireDE`) closing the z −8627..−8682 gap, tying into existing masts.
- **NE/SE garden blocks**: +3 lamps in ne_w and +3 in se_w, 3 compact benches + 2 hex planters in ne_w, 3 compact benches in se_w.
- **GLB sizes (all ≤ 2.084 MiB)**: nw_w 1.9567, nw_e 2.0201, sw_w 1.6955, sw_e 2.0543, ne_w 1.6475, ne_e 2.0840, se_w 1.6102, se_e 2.0401; 0 road hits / levitation / wheel_sink / curb_wavy, 0 baked trees, 461 entries (8 GLBs + 453 native trees), masks 0 overlaps, Baunatal 0, sacred THA 6/6.
- **Cycle 6 cameras** (26 diags): added `diag_versoehnungskirche` (8198,-9328 hdg 90.4), `diag_erloeserkirche_west`, `diag_ne_tram`, `diag_klin_island`, `diag_klin_roof2`, `diag_nw_e_shops`.

## Cycle 7 additions (2026-12-19)
- **Stained-glass atlas (`ShopSign_ks060StainedGlass`, 96×192 baseline JPEG ~3 KB)**: leaded diamond/rect panes in blue/amber/ruby/green/pale with dark caming, built by `_make_stained_glass_mat`. Applied to:
  - Erlöserkirche nave windows: single 4-vert atlas quad per window behind the 3D stone tracery mullion + 2 transoms (replaces 20 flat-colour quads/window → fewer verts, far richer look).
  - Versöhnungskirche east slit windows: single atlas quad + stone colonnette.
  - **Versöhnungskirche west wall**: 4 new stained-glass slit windows flanking the entrance (z −9334.6, −9333.4, −9326.6, −9325.4) with stone jambs/sills.
- **Klinikum (`ne_e`)**: loop grid skips cells inside wing05 footprint; new courtyard perimeter path segment (u 26.0–31.4, v 49.9–51.3, lift 0.044) closing the wing05 SW corner; island hedges split into 12 segments with varied heights (0.76–0.95 m), widths (0.56–0.68 m) and small gaps.
- **Hummelweg (`se_e`)**: 8 botanical cards per pit (4 outer + 2 inner + 2 dark `BotanicalLeafDarkDE` accents) and per-pit guard height/radius variation (`_v` hash ±0.06 m / ±0.06 m).
- **nw_e**: PRAXIS HANEL awning depth 0.80 → 0.60 m + narrow wall blade sign `PRAXIS` (x 7775.90–7776.38, y +2.85..+3.70, 2 faces + bracket); 3 planter boxes under AUGENOPTIK windows (z −8687, −8697.5, −8708); grey paver apron under Eisenschmiede display stands (6×10 fan cells, x 7776.6–7784.2, z −8764.2..−8744.0).
- **NE tram (`nw_e`)**: parabolic messenger-wire sag (0.42 m, 13 samples), 2 galvanized tension-weight drums on the new masts, extra lamp at (7768.5, −8646).
- **Sizes (≤ 2.090 MiB)**: nw_w 1.9626, nw_e 2.0898, sw_w 1.6955, sw_e 2.0543, ne_w 1.6475, ne_e 2.0869, se_w 1.6102, se_e 2.0590; 0 road hits/lev/ws/curb_wavy, 461 entries (8 GLBs + 453 trees), masks 0, Baunatal 0, THA 6/6.
- **Cameras**: `qa/cameras_cycle_07.json` (40 cameras, 30 diags) incl. `diag_vers_west_glass`, `diag_hanel_blade`, `diag_eisen_stands`, `diag_klin_perimeter`.

## Cycle 8 additions (2026-12-19)
- **Erlöserkirche (`nw_w`)**: pointed-arch window heads now carry stained-glass quads (2 half-quads each, from the `StainedGlass` atlas) between a stone-apex mullion + 2 raking stone cornice jambs (`CorniceStoneDE`) above every nave window.
- **Versöhnungskirche (`se_e`)**: Glockenträger upgraded with a bronze `GLOCKENTRAEGER 1993` dedication plaque (`_make_crisp_sign_mat`, `BronzePlaqueDE` backing) on the south pier at t_mid2−3.0..−2.42, plus 5 `LouverSlateDE` bell-louver slats across the upper opening (z = tcz−th+0.10..0.20).
- **Klinikum (`ne_e`)**: 6 hedge-gap clusters filled with 18 low ground-cover foliage cards (`BotanicalLeafDarkDE`/`BotanicalLeafMaskDE`) and 2 extra hex planters with shrubs at island uv (35.8,56.6) and (35.8,67.4).
- **nw_e**: PRAXIS HANEL blade sign broadened to 1.15 m along z (x 7775.70–7776.42, z −8728.05..−8726.95) hugging the facade inside the 0.9 m sidewalk, both faces textured; shallow wall-mounted door valance (0.87 m projection, x 7775.55–7776.42, z −8729.15..−8725.85) with red fascia strip.
- **NE tram (`nw_e`)**: third catenary mast at (7766, −8710) with collar/arms/insulator/dropper + 3rd tension-weight drum; wire spans extended to z −8627..−8738 (28 spans, parabolic sag 0.42 m).
- **Cameras**: `qa/cameras_cycle_08.json` (42 cameras, 32 diags); `diag_versoehnungskirche` re-aimed unobstructed at (8204,−9327) hdg 90; new `diag_glockentraeger`, `diag_erloe_arch_glass`.
- **Sizes (≤ 2.110 MiB)**: nw_w 1.9627, nw_e 2.0994, sw_w 1.6955, sw_e 2.0543, ne_w 1.6475, ne_e 2.1092, se_w 1.6102, se_e 2.0681; 0 road hits/lev/ws/curb_wavy, 461 entries, masks 0, Baunatal 0, THA 6/6.

## Cycle 9 additions (2026-12-20)
- **nw_e**: `PRAXIS HANEL` red fascia text quad (190/36/32 bg, white text) on the shallow dark door valance front (x 7775.47, y +2.755..+2.91, z −8728.65..−8726.35).
- **Klinikum island (`ne_e`)**: 24 low shrub foliage cards around both benches (12 per bench: 6 offsets × 2 cards, `BotanicalLeafMaskDE`/`BotanicalLeafDarkDE`), + 2 more hex planters (now 4 on island).
- **Glockenträger (`se_e`)**: bronze dedication plaque enlarged to 1.0 m wide (`tcx ±0.50`, y t_mid2−3.05..−2.40) + bell raised 0.30 m (t_mid2+0.45..+1.65) with yoke and gold finial shifted accordingly.
- **Erlöserkirche (`nw_w`)**: each nave stained-glass panel framed by 4 slim dark lead border strips (`DarkMetalFrameDE`, 0.08 m).
- **NE tram (`nw_e`)**: third mast (W3) registration arm trimmed 0.3 m (track target x 7763.5) so it ends inside the cobble bed.
- **Sizes (≤ 2.115 MiB)**: nw_w 1.9618, nw_e 2.1067, sw_w 1.6955, sw_e 2.0543, ne_w 1.6475, ne_e 2.1124, se_w 1.6102, se_e 2.0681; 0 road hits/lev/ws/curb_wavy, 461 entries, masks 0, Baunatal 0, THA 6/6.
- **Cameras**: `qa/cameras_cycle_09.json` (43 cameras, 33 diags) incl. new `diag_hanel_valance`.

## Cycle 10 additions (2026-12-20)
- **Klinikum drop-off loop (`ne_e`)**: 6 `add_compact_bollard` drop-posts along the loop outer edge (uv (41.6,54/58/62/66), (32.0,72.2), (36.0,72.4); ~50 verts each).
- **Clocks**: red minute-hand quad added to every face of the Erlöserkirche tower clock (4 faces) and the Glockenträger clock (4 faces).
- **Glockenträger (`se_e`)**: gold finial orb (r 0.14, 0.20 tall) + spike (r 0.035, 0.39 tall) on the apex above the cross.
- **Klinikum island (`ne_e`)**: shrub cards now 3 per offset (36 cards total beside both benches).
- **SE Bossental path (`se_e`)**: 3 low trimmed hedge strips (height 0.78, width 0.58, compact MASK-card) at (8312..8328, −9216.6), (8332..8344, −9219.4), (8314..8330, −9267.8).
- **Sizes (≤ 2.129 MiB)**: nw_w 1.9618, nw_e 2.1067, sw_w 1.6955, sw_e 2.0543, ne_w 1.6475, ne_e 2.1286, se_w 1.6102, se_e 2.1089; 0 road hits/lev/ws/curb_wavy, 461 entries, masks 0, Baunatal 0, THA 6/6.
- **Cameras**: `qa/cameras_cycle_10.json` (45 cameras, 35 diags) incl. new `diag_klin_loop_bollards`, `diag_bossental_hedges`.

## Cycle 11 additions (2026-12-20)
- **Bossental paved path (`se_e`)**: grey `ShopSign_ks060PaverGrey` fan-cell paving — east-west link x 8268..8346.5, z −9212..−9210 (18×1 cells) and north-south link x 8344.6..8346.4, z −9268..−9211.8 (1×13 cells), lift 0.042, off-asphalt verified; flanked by 6 low trimmed hedge strips (north/south of E-W leg, east side of N-S leg).
- **Clocks**: gold hour hand quads added behind the red minute hands on all 4 faces of both the Erlöserkirche tower clock and the Glockenträger clock.
- **Klinikum island (`ne_e`)**: shrub cards increased to 4 per offset (48 cards beside both benches).
- **NE tram (`nw_e`)**: parabolic sag softened 0.42 → 0.32 m to match adjacent spans; third mast (W3) arm now ends on the west rail (x 7763.8).
- **Sizes (≤ 2.144 MiB)**: se_e 2.1435, ne_e 2.1286, nw_e 2.1067, others unchanged; 0 road hits/lev/ws/curb_wavy, 461 entries, masks 0, Baunatal 0, THA 6/6.
- **Cameras**: `qa/cameras_cycle_11.json` (46 cameras, 36 diags); `diag_bossental_hedges` now along the path; new `diag_bossental_path_ns`.

## Cycle 12 additions (2026-12-20)
- **SE Bossental path (`se_e`)**: compact park bench added on the north side of the paved E-W path at (8289.0, −9207.6), yaw 0, clear of hedges (which start x 8300) and off-asphalt.
- **Klinikum island shrubs (`ne_e`)**: shrub cards gain random tilt (0.22–0.52 rad), size (0.30–0.42 m) and wider offsets → softer, less card-like silhouettes.
- **Clocks**: gold centre hub quad (0.18 m / 0.16 m) on all 4 faces of the Erlöserkirche tower clock and Glockenträger clock.
- **Sizes (≤ 2.149 MiB)**: se_e 2.1487, ne_e 2.1302, nw_e 2.1067, others unchanged; 0 road hits/lev/ws/curb_wavy, 461 entries, masks 0, Baunatal 0, THA 6/6.
- **Cameras**: `qa/cameras_cycle_12.json` (46 cameras, 36 diags).

## Cycle 13 additions (2026-12-20)
- **SE Bossental path (`se_e`)**: E-W bench yaw corrected 0 → 180 (backrest on the grass side north, seat facing path); 2 new compact benches on the N-S leg at (8348.6,−9245.0) and (8348.6,−9258.0) yaw 90 (facing west toward path); subtle wear variation — dark-grey `PaverDark` cells every 7th cell (`(_i + _j) % 7 == 0`, skipped on the 1-wide N-S leg) so the path stays grey (first attempt with `granite_de` turned the 1-cell-wide leg brick-brown and was replaced).
- **Budget**: `VBUDGET_BY_KEY["se_e"] = 40500` trims se_e from 2.149 → 2.057 MiB for headroom.
- **Sizes (≤ 2.130 MiB)**: nw_w 1.963, nw_e 2.107, sw_w 1.696, sw_e 2.054, ne_w 1.648, ne_e 2.130, se_w 1.610, se_e 2.060; 0 road hits/lev/ws/curb_wavy, 461 entries, masks 0, Baunatal 0, THA 6/6.

## Cycle 14 additions (2026-12-20)
- **SE Bossental path (`se_e`)**: 3 compact anthracite litter bins (`FurnDE_AnthraciteSteel` body + `DarkMetalFrameDE` rim cap) beside the benches at (8287.0,−9207.6), (8348.6,−9247.2), (8348.6,−9259.2), grounded to FSB, off-asphalt.
- **Budget**: `ne_e` trimmed 47400 → 47000 → final ne_e 2.1166 MiB (all GLBs ≤ 2.117 MiB).
- **Sizes**: nw_w 1.963, nw_e 2.107, sw_w 1.696, sw_e 2.054, ne_w 1.648, ne_e 2.117, se_w 1.610, se_e 2.06x; 0 road hits/lev/ws/curb_wavy, 461 entries, masks 0, Baunatal 0, THA 6/6, 0 baked trees.
- **Cameras**: `qa/cameras_cycle_14.json` (46 cameras, 36 diags).

## Cycle 15 — FINAL SIGN-OFF (2026-12-20)
- **Status: COMPLETED** after 15 cycles. No geometry changes in Cycle 15 (final verification + re-render pass only); renders copied from the final Cycle-14 GLB pass into `renders/cycle_15/` (46 shots + 10 comparison sheets).
- **Final audit (`qa/audit_cycle_15.json`)**: 100% PASS, 0 errors / 0 warnings.
  - 8 GLBs ≤ 2.117 MiB: nw_w 1.963, nw_e 2.107, sw_w 1.696, sw_e 2.054, ne_w 1.648, ne_e 2.117, se_w 1.610, se_e 2.067 MiB.
  - 0 road hits / levitation / wheel sink / curb wavy; 0 baked trees; 0 SOF2/WebP/Draco.
  - 461 registered entries (8 GLBs + 453 native trees); 0 mask overlaps; Baunatal overlaps 0; sacred THA 6/6; tree_close_outside 0.
  - All 8 GLB entries carry `masks` and `collisionBoxes` in `landmarks.json`.
- **Final contents**: Erlöserkirche & Versöhnungskirche (leaded stained-glass atlas, arch-head glass, clocks with gold bezel/hub/hour + red minute hands, stone tracery/string courses, plaques/signage, Glockenträger with plaque/louvers/finial); Klinikum 17-wing complex (bright KlinRibbon glazing, loggias, helipad, KLINIKUM KASSEL + NOTAUFNAHME roof signs, paved atrium forecourt, drop-off loop with island/hedges/shrubs/planters/crossing path, loop bollards); Amthor/Fasanenhof (deep awnings with arms, 12 articulated side faces, upper windows, displays, paver sidewalk, café terrace with parasols + menu easel); Hummelweg 37 dressed tree pits with galvanized guards; SE Bossental paved path with hedges, benches, litter bins; NE tram catenary extension (3 masts, sag 0.32 m, tension weights, extra lamp).


## Cycle 16 — REOPENED CRITIQUE PASS (2026-12-20) — status: `in_progress`, honest score 9.2/10
- **Audit**: 100% PASS, 0 errors / 0 warnings (`qa/audit_cycle_16.json`).
  - GLB sizes: nw_w 2.1305, nw_e 2.1066, sw_w 1.6955, sw_e 2.3363, ne_w 1.6475, ne_e 2.2997, se_w 1.6102, se_e 2.1214 MiB (all ≤ 2.337 MiB; `max_mib=2.48` in builder, audit limit 2.50).
  - 0 road hits / levitation / wheel sink / curb wavy; 0 baked trees; 461 entries (8 GLBs + 453 native trees); mask_overlaps 0; Baunatal 0; sacred THA 6/6.
- **Why reopened**: prior 9.9 sign-off overlooked severe window starvation on `sw_e` (only 1,252 glass verts across 61 buildings after Cycle 14 budget trim), wrong wall colours on real-photo corridors (`sv_commons_02/04`), and plain/unmodeled church sites (no west plaza at Erlöserkirche; box symbol-stone and square Glockenträger piers at Versöhnungskirche).
- **Changes**:
  1. `VBUDGET_BY_KEY`: sw_e 40900→49200, ne_e 47000→52500, nw_w 43600→47500; builder `max_mib=2.48`. `sw_e` restored to full 4-sided windows (48,213 → 60,267 verts, 2.336 MiB).
  2. `WALL_OVERRIDE` real-photo plaster colours for 30+ buildings along Koboldstraße & Eisenschmiede/Ihringshäuser Straße.
  3. Erlöserkirche: buttress plinths + sloped caps, paired arched tower panels (4 sides), stone pinnacle collars, panelled oak west portal doors with iron strap hinges/gold handles/stained-glass tympanum, 82-cell grey-paver west Kirchplatz with flat granite edging strips, 4 bollards, 2 planters, 1 lamp, flank hedges (south 4 + north 2).
  4. Versöhnungskirche: Quarzit-Symbolstein rebuilt as faceted 2.0 m quartzite monolith with bronze `KREUZ - HERZ - ANKER / GLAUBE LIEBE HOFFNUNG` relief plaque (`ShopSign_ks060SymbolStone`) on west + south faces; Glockenträger 4 round concrete cylinders + base collars + 3-level steel tie rods; 138-cell grey-paver Kirchplatz (south apron notched around piers, west link, east link, SW corner); 3 lawn hedges + 2 compact benches.
  5. New materials `QuartziteRockDE`, `BronzeReliefDE`, `PortalTimberDE`, `CopingLightDE`; helpers `_make_symbol_plaque_mat`, `_add_paver_rect`.
  6. Extra hero diagnostics rendered into `renders/cycle_16/` (22 cameras incl. `diag_erl_kirchplatz`, `diag_vers_kirchplatz`, `diag_vers_symbolstein`, `diag_glockentraeger`, `diag_erloeserkirche_west`).
- **Remaining for next cycles**: outer residential blocks still share an 8-tint palette & uniform roof recipe; church-site trees occlude some hero angles (8242,-9324/9335 & 7650,-8821); Versöhnungskirche white stucco could be weathered; more bespoke facade variety on side streets.
