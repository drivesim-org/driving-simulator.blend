# KS-032 Wehlheiden Sued / Wehlheider Kreuz - Architecture Notes (Cycle 5)

## Sector identity
- Bbox: `[4450, 5100, -6400, -5850]` (650 m x 550 m), Tier 2, district Wehlheiden.
- Key corridors: Sternbergstrasse (retail strip, REWE, A.T.U, Autohaus SOBAT), Ludwig-Mond-Strasse (secondary),
  Schoenfelder Strasse (secondary N-S spine), Kohlenstrasse and Tischbeinstrasse (secondary E-W spines),
  Heinrich-Heine-Strasse / Leibnizstrasse / Belgische Strasse (residential grid in NE).
- NVV stops (3 pairs, 6 poles): Sternbergstrasse (4705.8,-5983.8 / 4727.7,-5922.9), Kohlenstrasse
  (4523.3,-6308.2 / 4535.7,-6326.5), Kurt-Kersten-Platz (4911.8,-6334.3 / 4867.0,-6341.9). All with shelters, bins, waiting pads.
- LoD2/OSM fabric: ~424 selected LoD2/OSM footprints built across 8 blocks (~430+ collision boxes incl. heroes & vehicles).

## Sub-block partition (8 disjoint GLBs, each <= 2.20 MiB, 0.08 m seam gaps)
Column cuts use gap-respecting stair-step seams (`compute_seam_paths`) so NO building footprint is straddled/clipped:
- C0 (~4670): deviates around Adventsgemeinde (~4672.4) and north villas (4669.6-4670.7).
- C1 (~4840): wide steps between adjacent Heinrich-Heine villas; otherwise 4840.0.
- C2 (~4935): steps around 292 m2 house (-18 m) and north villa row.
- Row z cuts per column: col0 -6175.5, col1 -6183.5, col2 -6063.5, col3 -6143.75.
- Masks: **100 disjoint rectangles** (0 overlaps; down from 200 in C3 thanks to bounding-seam-only tiles + merge).
1. `ks032_sw_advents`: Adventsgemeinde neogothic brick church (bronze relief doors + plaque, rose window, bell turret),
   bespoke Alt Wehlheiden inn + terrace, Shaolin Kung Fu hall, Kohlenstrasse stops.
   **10 explicit curb/paver chords** (~300 m): Kohlenstr S (45+26.5+31.6 m), Kohlenstr N (45+5.6+31.8+26 m),
   Kochstr N east (34.8 m), Kochstr S diagonal east (55 m) + west (46 m). 2.087 MiB, 46,426 verts.
2. `ks032_nw_autohaus`: A.T.U, Autohaus SOBAT, REWE / Getraenkemarkt retail strip.
   **10 painted forecourt bay lots + 3 cobble apron slabs + 20 compact parked cars + 6 totem pylons + 2 cart corrals**:
   REWE S 20.8x4.4 m (7 bays, 4 cars), A.T.U N 21.4x5 m (7 bays, 4 cars), SOBAT W 32.4x5 m (10 bays, 4 cars),
   SOBAT S strip (6 bays, 1 car), ATU notch (3 bays, 1 car), REWE E/W (2 bays + 1 car each),
   Getraenkemarkt N (2 bays, 1 car), SOBAT S par (4 bays, 2 cars), Salon Volle S (2 bays, 1 car).
   1 auto sidewalk ribbon. 1.992 MiB, 41,961 verts.
3. `ks032_sc_glashaus`: Glashaus Speck, St Beauty Lounge, Wiesenstrasse quarter. 3 auto sidewalk ribbons. 2.140 MiB, 34,269 verts.
4. `ks032_nc_st_michael`: St. Michael 1960s modern church (concrete fins, tall glazing, bronze relief doors, bronze
   gable cross, granite entrance steps, ridge crest) + flat-cap campanile with slit windows, clock, louvered belfry,
   concrete cross, gold finial; Sternbergstrasse stops. 4 auto ribbons. 2.126 MiB, 34,849 verts.
5. `ks032_se_kkplatz`: Kurt-Kersten-Platz stops + plaza, tower quarter.
   **4 explicit curb/paver chords**: Tischbeinstr S (84.5 m) + N (77.5 m), KKPlatz N-S curve east (44.3 m) + west (16.2 m). 2.133 MiB, 31,165 verts.
6. `ks032_ne_hospitals`: Hospitals-Kellerei retail hall + Heinrich-Heine/Leibniz. 6 auto ribbons. 1.716 MiB, 19,162 verts.
7. `ks032_e_south`: Tischbeinstrasse residential quarter. 5 auto ribbons. 1.963 MiB, 26,797 verts.
8. `ks032_e_north`: Belgische Strasse residential quarter. 2 auto ribbons. 1.931 MiB, 26,159 verts.

## Modeling method (Cycle 4 upgrades on top of Cycle 3)
- Stair-step vertical seams computed from all LoD2/OSM + hero footprints (`compute_seam_paths`); `safe_footprint` clips
  only to outer sector bbox so every allocated building is built whole and unclipped, assigned by centroid.
- Efficient shared-vertex sidewalk emitter `_emit_sidewalk_mesh` (6 shared verts/station, ~33 verts/m) with
  road-referenced elevation fit, slope cap 0.0285, adaptive stations 1.12->0.80 m and exact Gate 6d mirror
  (`_audit_curb_piece` thresholds 0.0365 step / 0.070 curv) + automatic rollback.
- Forecourt: `add_compact_parked_car` (~430 verts vs 1112 mapkit) + mapkit `add_parking_bay` + `add_apron_slab`
  (grid-clamped <= +0.020 over FSB) + `emit_totem_sign` + `emit_cart_corral`; all lots 7x7 grid-guarded clear of
  GM_ASPHALT (0.20 pad) and building footprints (0.25 pad).
- Signage: host font paths in mapkit were missing; builder monkey-patches `_load_font`/`_draw_centered` to use verified
  `/usr/share/fonts/TTF/DejaVuSans-Bold.ttf` with exact bbox centering and compact 384x72 q68 4:2:0 textures (59 unique
  signs across 8 blocks, ~2-3 KB each).
- Awnings: 6-material fabric palette (`AwningRed/Blue/Green/Ochre/Burgundy/TealDE`) emitted via `emit_colored_awning`
  (top slope + valance + side wings), replacing generic RedSteelDE mapkit awnings.
- Facades: corner Erker bay windows (`emit_erker`) + crest-gable pediments (`emit_crest_pediment`) on corridor buildings.
- Roof enrichment (C3): dark skylights, gable dormers, brick chimneys, flat-roof HVAC.
- Native trees: 238 total (>= 6.65 m separation, 0 baked trees, 0 close pairs), organic alpha-MASK hedges, benches,
  lamps (dedup >= 16 m), NVV shelters/pylons/bins/pads, zebras.

## Audit metrics (Cycle 4)
- 8 GLBs, all PASS (`audit_cycle_04.json` RESULT: 100% PASS); sizes 1.716..2.140 MiB (all <= 2.20 MiB target);
  road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0 across all 8 GLBs;
  global mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6, tree_close_outside=0;
  registration PASS (246 entries = 8 GLBs + 238 trees; 100 disjoint masks).

## Cycle 5 upgrades delivered
- **Deep 3D recessed stone-Gewaende windows + shutters** (`emit_win_deep`, 15-19 quads each) on corridor residential/mixed facades across all 8 blocks (NE/NC double-sided, EN/ES/SC stride 1, SE stride 2, NW/SW stride 3). Local optimized texture cache (224/256px Poly Haven, 176px procedural maps, 256px NEAREST leaf mask) freed 0.11-0.74 MiB per GLB.
- **Sidewalk slivers closed**: SW 11 explicit chords (`koch_S_W_tip` z=-6228.7..-6222.0, 0.82 m), SE 5 explicit chords (`kk_west_ext` z=-6277.4..-6272.3, 0.95 m); separated endpoints so each is its own curb component, all curb_wavy=0.
- **Hero frontage**: Hospitals-Kellerei "WEIN KELLEREI" secondary sign, glazed entry canopy + posts, 2 timber/gold pillars, double glazed doorway, granite steps, brand totem at (4859,-5966) + 2 planters. Glashaus Speck main facade re-oriented to south edge 2 (Tischbeinstraße) with "GLASHAUS SPECK" + "WOHNKONZEPTE" fascia, showroom canopy, 2 deep display windows, green brand totem at (4757,-6312) + 2 planters. St. Michael forecourt bronze cross stele + parish wing canopy/"ST. MICHAEL GEMEINDE" sign + planters.
- **Courtyards & roofscape**: Low dark-metal garden boundary fences + more alpha-MASK privet hedge runs; native trees 238 -> 264. Corridor downspouts, TV antennas + vent cowls, 2nd chimney on long roofs, 3-dormer corridor roofs with mullion crosses, hip roof chimney caps.
- **Forecourt cars**: 23 parked cars across 10 lots (6 detailed tight-bay cars with wheel-arch flares, mirror glass, B-pillar, handles, grille slats, EU plates, 8-seg wheels; light-profile cars on large lots to stay <= 2.15 MiB).
- **Masks collapsed**: 6-segment C1 seam -> **30 disjoint mask tiles total** (was 100 in C4): SW 2, NW 1, SC 3, NC 5, SE 3, NE 9, ES 2, EN 5. 0 overlaps, 0 seam-building AABB collisions.

## Audit metrics (Cycle 5)
- 8 GLBs, all PASS (`audit_cycle_05.json` RESULT: 100% PASS, 0 errors/0 warnings); sizes 1.216..2.091 MiB (all <= 2.15 MiB target); road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0 across all 8 GLBs;
  global mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6, tree_close_outside=0;
  registration PASS (271 entries = 8 GLBs + 264 trees; 30 disjoint masks).

## Known limitations / Cycle 6 priorities
- Multi-edge LoD2 footprints (n=6/8) still fall back to flat roofs in mapkit (no pitched roof).
- NE (1.216 MiB), EN (1.387 MiB), ES (1.612 MiB) have 0.4-0.8 MiB unused headroom; apply deep windows to non-corridor rows and more awnings.
- NW/SW inner secondary facades and non-corridor apartments still use compact-frame windows.
- NW big-lot car count trimmed to 23 for 2.15 MiB ceiling; could restore 4-6 after trimming lower-value props.
- Hero church relief (St. Michael fins, Adventsgemeinde tracery) and close-up sign sharpness remain secondary realism gaps.

## Cycle 6 upgrades delivered
- **Multi-edge pitched roof caps**: `emit_poly_hip_roof` expands n>=5 LoD2 footprints outward 0.24 m, computes PCA dominant axis and 2-point hipped ridge (or apex for near-square), emits outward-oriented triangles (2 per slope) + eave fascia lip + optional brick chimney with concrete cap. Applied to 112 multi-edge villas across NC 37, EN 26, NE 20, SC 12, ES 7, SE 6, SW 4. Replaces mapkit's flat-parapet fallback on 6/8-edge footprints.
- **Expanded deep Gewaende windows**: `emit_win_deep` now also runs on non-corridor residential rows (NE 27, EN 16, SC 8, ES 7, SE 6, NC 4) and `deep_both_sides=True` on EN/ES/SC/SE/NE/NC (secondary gable faces get deep stone surrounds + shutters).
- **Broader retail shopfronts/awnings**: Synthetic shop generation relaxed to unnamed corridor residential/mixed buildings with per-block caps (NC 2, NE 3, EN 4, ES 3, SE 2, SC 1 = 15 new shopfronts + 6-colour awnings); EN and NC corridors now carry shopfronts.
- **Hero sign sharpness**: `_compact_sign` generates 512x96 q82 4:2:0 (~7.8-10 KB) for 9 hero sign texts (Hospitals-Kellerei, WEIN KELLEREI, Glashaus Speck, WOHNKONZEPTE, ST. MICHAEL KASSEL, ST. MICHAEL GEMEINDE, ADVENTGEMEINDE, Alt Wehlheiden, Shaolin Kung Fu); all other signs remain 384x72 q68 compact.
- **Hero frontage enrichment**: Hospitals-Kellerei (NE) wall lanterns x2, octagonal oak wine casks with iron hoops x2, A-frame chalkboard board. Glashaus Speck (SC) glazed sliding showroom doors, dark light boxes with glass lenses, 2 outdoor furniture display benches.
- **Hero church relief**: St. Michael (NC) 10 tall nave glazing strips + 2 east gable windows converted to deep recessed apertures (`emit_win_deep`, concrete architrave/transoms), 12 concrete fins deepened to 0.46 m projection x 5.62 m tall, 2 horizontal precast belt courses per side + 2 gable relief fins. Adventsgemeinde (SW) 8 nave pointed windows + 2 gable lancets upgraded to deep sandstone surrounds, stone tracery mullion + transom in each hood, 4 sandstone corner pinnacles with slate pyramidal caps.
- **NW forecourt car restore**: 23 -> 28 cars (+5 big-lot light cars: REWE S 5, A.T.U N 5, SOBAT W 5, SOBAT S strip 2, SOBAT S par 2; 8 detailed tight-bay cars kept). Paid by NW prop trims + 208px Poly Haven cap on SW/NW; SW prop trims paid for Adventsgemeinde upgrades.

## Audit metrics (Cycle 6)
- 8 GLBs, all PASS (`audit_cycle_06.json` RESULT: 100% PASS, 0 errors / 0 warnings); sizes 1.5535..2.0900 MiB (all <= 2.15 MiB target);
  road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0 across all 8 GLBs;
  global mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6, tree_close_outside=0;
  registration PASS (271 entries = 8 GLBs + 264 native trees; 30 disjoint masks).
- Bodies: SW 2.0630 MiB / 49,553 v / 25,746 t; NW 2.0900 MiB / 48,578 v / 24,497 t; SC 1.9640 MiB / 47,726 v / 24,309 t; NC 1.9778 MiB / 49,517 v / 25,093 t; SE 1.9263 MiB / 48,956 v / 25,461 t; NE 1.5535 MiB / 36,801 v / 18,892 t; ES 1.7923 MiB / 45,060 v / 23,100 t; EN 1.6219 MiB / 40,562 v / 20,697 t.

## Known limitations / Cycle 7 priorities
- SW/NW inner secondary facades and non-corridor NW/SW houses still use compact frame windows (budget-limited; 0.14-0.24 MiB spare).
- Very irregular L-shaped n>=6 footprints use simplified pyramid hip caps; compound/offset gable caps + skylights on largest caps would improve realism.
- Hero close-up relief (St. Michael concrete panel seams/door mullions; Adventsgemeinde arch trim + rose molding; Glashaus canopy/decals) can be pushed further.
- NE has 0.6 MiB spare (1.5535 MiB): can add +8 trees, more benches/planters, extra shopfronts/awnings.

## Cycle 7 upgrades delivered
- **Compound offset roof caps on irregular L/U villas + skylights**: `emit_poly_hip_roof(..., compound=True)` clusters expanded boundary edges by minor-axis side and builds two offset half-ridges (per-wing centerline offset 0.72x mean) for footprints with compactness `area/OBB < 0.80` and n>=6; new helpers `obb_compactness` + `poly_pca`. Applied to 17 irregular villas (SW 3, SC 5, EN 4, NC 2, +3 others). Added 29 dark rooftop skylights (`DarkMetalFrameDE`, 1.05x0.78 m) on large roof caps via `roof_sky_cap` (NE 10, EN 12, ES 5, SW 2).
- **DeepLite windows on SW/NW secondary facades**: New `emit_win_deep_lite` (11-13 quads: recessed THA7 glass, 3 inward reveal jambs/head, 3-quad proud stone architrave ring, projecting sill + front lip, sash mullion + transom on tall windows, louvred shutters with 1 slat groove per panel; omits outer 3D return strips and sill underside to save ~30% verts vs `emit_win_deep`). Enabled via `deep_lite_stride/cap` on SW (4 secondary faces) and NW (4) paid by prop trims (lamps 8->6, benches 5->4, planters 4->3, bollards 4->3, hedges 5->4/16->12, fences 1->0).
- **Expanded non-corridor deep windows & ES shops**: NE 27, EN 16, ES 7 (+2 synthetic shops), SC 8, SE 6, NC 4 deep non-corridor buildings.
- **Hero church close-ups**: St. Michael (NC) bronze pull handles on both door leaves, 3 vertical metal portal mullions + transom bar across glazed portal leaves, and 2 recessed travertine panel seam bands (gy+1.38, gy+6.86) per long nave side. Adventsgemeinde (SW) raised 16-segment outer sandstone rose-window molding ring (r 1.25..1.42, 9.5 cm proud, `SandstoneDarkDE`), pointed sandstone hoods over both east-gable lancet windows, signboard raised to gy+7.02 (h 0.62) to clear molding ring.
- **Glashaus Speck storefront polish**: forest-green fabric valance strip along canopy front edge + lifestyle poster display panels (white backing + warm/teal colour blocks) inside both showroom display windows.
- **NE / EN headroom use**: NE 1.5535 -> 1.6032 MiB: native trees 42->50, benches 9->16, planters 8->16, bollards 10->14, lamps 16->17, hedges 12->16/62 stations, fences 8->10, synthetic shops stride 1 cap 5, `decorate_extra_shops` helper. EN trees 36->40, benches 8->10, planters 7->10, deep noncorr cap 16->24. Registered native trees 264 -> 275 (NE 50, EN 40).

## Audit metrics (Cycle 7)
- 8 GLBs, all PASS (`audit_cycle_07.json` RESULT: 100% PASS, 0 errors / 0 warnings); sizes 1.6032..2.1259 MiB (all <= 2.15 MiB target);
  road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0 across all 8 GLBs; 0 progressive/WebP/Draco; 0 baked trees; 0 FS_COLLIDER.
- Global check PASS: mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6, tree_close_outside=0.
- Registration PASS: 283 entries = 8 GLBs + 275 native trees; 30 disjoint masks.
- Bodies: SW 2.1259 MiB / 51,386 v / 26,625 t; NW 2.1200 MiB / 49,491 v / 24,916 t; SC 1.9724 MiB / 47,942 v / 24,417 t; NC 1.9600 MiB / 48,995 v / 24,883 t; SE 1.9309 MiB / 49,094 v / 25,523 t; NE 1.6032 MiB / 37,896 v / 19,489 t; ES 1.7965 MiB / 45,186 v / 23,162 t; EN 1.6501 MiB / 41,402 v / 21,131 t.

## Known limitations / Cycle 8 priorities
- SW/NW corridor + non-corridor main faces still stride-3 deep windows; remaining non-corridor houses compact. Could trim far tiny bay counts for ~10 DeepLite faces/block.
- Glashaus Speck still lacks dedicated close-up camera coverage in the 15-shot set; add awning brackets/planter troughs/light box and verify with temporary render.
- Adventsgemeinde long sides could use stone string courses/corbel bands + gable oculus; St. Michael could use vertical travertine panel seams flanking glazing strips.
- Small n=5/6 outbuildings still flat-capped; mono-pitch roof caps and dormers on largest hip caps remain.
- NE has room to ~1.85 MiB for +3 hedges / +2 non-corridor deep windows.

## Cycle 8 upgrades delivered
- **DeepLite on SW/NW main faces + 176px SW/NW Poly Haven cap**: `deep_lite_main_stride/cap` converts remaining stride-3 compact main faces (SW 2, NW 4) + secondary DeepLite (SW 2, NW 2) to stone architrave/recessed-reveal/sill/mullion/shutter windows. Paid by SW `bays_side` 2->1 + `trim_far_sides`, NW prop trims (lamps 5, bollards 2, benches 3, hedges 2/8) and lowering SW/NW Poly Haven max_dim 208->176 (saves ~0.08-0.10 MiB/GLB). SW 2.1259 -> 2.0118 MiB; NW 2.1200 -> 2.0587 MiB (both now ~0.09-0.14 MiB headroom).
- **Small n>=5 shed roof caps + cap dormers**: New `emit_shed_roof_cap` (outward-expanded footprint, linear height field along minor PCA axis, centroid fan triangles + eave fascia lip) applied to 31 small multi-edge outbuildings (NE 12, EN 5, NC 4, SW 3, SC 3, ES 3, SE 1). New `emit_cap_dormer` (wall box + dark window + white mullion + sloped cap + dark ridge) on 5 largest non-compound hip caps (NC, SC, SE, SW, EN) via `cap_dormer_cap`.
- **Adventsgemeinde (SW)**: sandstone string-course/corbel bands per long side at gy+1.52 (`SandstoneDarkDE`) and gy+6.42 (`SandstoneBuffDE`) with dark soffit strips + 4 corbel blocks per side at buttress piers; gable oculus/trefoil above rose ring (12-gon glass + stone ring + cross bars) at gy+8.32.
- **St. Michael (NC)**: vertical travertine panel seam joints flanking each of 10 tall nave glazing strips (both sides, narrow `ConcreteLightDE` quads gy+1.54..6.76).
- **Glashaus Speck (SC)**: 4 dark-steel awning arm brackets under canopy/valance, 2 low timber planter troughs with dark metal rims + crossed leaf-card shrubs beneath display windows, projecting dark-green side sign light box (green housing + white face + dark cap). Verified via temporary real-engine renders at Glashaus forecourt (green fascia/valance 12-30% green pixels, no floating props).
- **NE/EN enrichment**: NE trees 50->58 (registered), benches 16->20, planters 16->20, bollards 14->16, lamps 17->20, hedges 16->24/92 stations, fences 10->14, synthetic shop cap 5->6, roof skylight cap 8; EN trees 36->40, 5 shed caps, 1 cap dormer, 12 skylights, 21 hip caps, 4 compound caps. Registered native trees 275 -> 282.

## Audit metrics (Cycle 8)
- 8 GLBs, all PASS (`audit_cycle_08.json` RESULT: 100% PASS, 0 errors / 0 warnings); sizes 1.6184..2.0587 MiB (all <= 2.15 MiB target, max 0.09 MiB below ceiling);
  road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0 across all 8 GLBs; 0 progressive/WebP/Draco; 0 baked trees; 0 FS_COLLIDER; 0 bad emissive.
- Global check PASS: mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6, tree_close_outside=0.
- Registration PASS: 290 entries = 8 GLBs + 282 native trees; 30 disjoint masks.
- Bodies: SW 2.0118 MiB / 49,506 v / 25,653 t; NW 2.0587 MiB / 49,209 v / 24,748 t; SC 1.9814 MiB / 48,212 v / 24,555 t; NC 1.9629 MiB / 49,082 v / 24,926 t; SE 1.9331 MiB / 49,160 v / 25,557 t; NE 1.6184 MiB / 38,339 v / 19,778 t; ES 1.7953 MiB / 45,150 v / 23,146 t; EN 1.6451 MiB / 41,252 v / 21,061 t.

## Known limitations / Cycle 9 priorities
- SW/NW now have 0.09-0.14 MiB spare: raise `deep_lite_main_cap` to ~8-10 faces each for remaining compact main faces.
- Glashaus Speck lacks a permanent street-level camera in the 15-shot set; storefront verified only via temp renders.
- Adventsgemeinde aisle walls / St. Michael glazing cross-mullions & forecourt seat remain optional refinements.
- NE has ~0.5 MiB spare; `_extra_shop_cands` fired 0 extra shopfronts (corridor unnamed candidates scarce) — relax filter or add manual extra street shopfront.

## Cycle 9 upgrades delivered
- **DeepLite main faces on SW/NW**: `deep_lite_main_cap` raised SW 2->10 (+8 faces, idx 6/9/12/15/21/24/30/33/36/39) and NW 4->8 (+4 faces, idx 9/12/18/21/24/27/33/36), converting stride-3 compact main facades (98 SW + 56 NW windows) to `emit_win_deep_lite` with stone architrave, recessed reveal, projecting sill, mullion+transom and shutters. SW 2.0118 -> 2.1414 MiB; NW 2.0587 -> 2.0939 MiB.
- **Glashaus Speck permanent camera + porch**: `build_sector_cameras` in helpers now emits `diag_glashaus_speck_forecourt` at (4751.3, -6317.6) hdg 147.4 pitch 4.0 for Cycle >= 9 (verified in EGL engine). Storefront: 6 awning arm brackets (was 4), 2 sloped steel tension struts, timber planter box with crossed leaf-card shrubs west of entrance. SC 1.9814 -> 1.9857 MiB.
- **Adventsgemeinde (SW)**: `emit_gable_coping` sloped sandstone rake coping on both east/west gable ends + soap/soffit strips + sandstone apex finial blocks; 2 solid sandstone churchyard benches (`emit_stone_bench`) flanking east entrance pad.
- **St. Michael (NC)**: upper horizontal glazing bar (gy+4.86) + full-height center vertical mullion on all 10 tall strips per side; low concrete/travertine forecourt plinth seat (`emit_plinth_seat`) beside the bronze stele.
- **NE enrichment**: `extra_shop_cap` 2->3 with `_extra_shop_cands` relaxed to commercial-adjacent houses (corridor, within 38 m of Hospitals/named retail, or within 27 m of Heinrich-Heine corridor; floors >= 1; h >= 7 m), yielding 10 NE sign materials (was 8) and new Green/Ochre awnings; hedges 24->26 runs / 92->104 stations; `deep_noncorr_both_cap=2` for 2 non-corridor deep buildings with dual-face deep windows + shutters. NE 1.6184 -> 1.6900 MiB.

## Audit metrics (Cycle 9)
- 8 GLBs, all PASS (`audit_cycle_09.json` RESULT: 100% PASS, 0 errors / 0 warnings); sizes 1.6451..2.1414 MiB (all <= 2.15 MiB ceiling);
  road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0 across all 8 GLBs; 0 progressive/WebP/Draco; 0 baked trees; 0 FS_COLLIDER; 0 bad emissive.
- Global check PASS: mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6 intact, tree_close_outside=0, cyrillic=False.
- Registration PASS: 290 entries = 8 GLBs + 282 registered native trees; 30 disjoint masks.
- Bodies: SW 2.1414 MiB / 53,394 v / 27,597 t; NW 2.0939 MiB / 50,265 v / 25,276 t; SC 1.9857 MiB / 48,340 v / 24,619 t; NC 1.9687 MiB / 49,258 v / 25,014 t; SE 1.9331 MiB / 49,160 v / 25,557 t; NE 1.6900 MiB / 40,170 v / 20,719 t; ES 1.7953 MiB / 45,150 v / 23,146 t; EN 1.6451 MiB / 41,252 v / 21,061 t.

## Known limitations / Cycle 10 priorities
- SW at 2.1414 MiB (8 KB spare); NW at 2.0939 MiB — further DeepLite main faces need prop/texture trades.
- Glashaus side light box overlaps the "GL" of the main fascia from the forecourt camera; valance partly covers "WOHNKONZEPTE"; bare grass patches between forecourt slabs and Tischbeinstrasse sidewalk.
- Fixed 10 SV cameras do not frame the new SW/NW non-corridor DeepLite faces or church close-ups; add dedicated diag cameras for Adventsgemeinde & St. Michael in Cycle 10.
- NE has ~0.46 MiB spare (1.690 MiB): add 2-3 more street trees/benches/bike racks and possibly another corridor shopfront.

## Cycle 10 upgrades delivered
- **Glashaus Speck sign layering + forecourt**: main fascia raised to `y_pl+4.02`; `WOHNKONZEPTE` moved onto the canopy valance front (out_d=1.61); side light box moved to `uc_can+4.75` (east end, clear of main fascia); green totem moved to west edge (4761.15, -6312.33); 3 terrain-conforming `concrete_block_de` apron slabs (`add_apron_slab`, lift=0.020) close the grass gaps between showroom slabs and Tischbeinstrasse (render grass fraction 9.14% -> 2.51%).
- **Dedicated diagnostic cameras (helpers, cycle >= 10)**: `diag_adventsgemeinde_east` (4677.8,-6266.2 hdg 252.9 pitch 4), `diag_st_michael_forecourt` (4756.2,-5857.2 hdg 321.5 pitch 4), `diag_deeplite_sw_main` (4464.9,-6203.7 hdg 170.8 pitch 3), `diag_deeplite_nw_main` (4641.2,-6050.1 hdg 87.7 pitch 3).
- **Sign-cache fix + SW/NW texture cap**: `_prepare_opt_tex_cache` and `_compact_sign` now remove stale symlinked / wrong-size `mk_ShopSign_*` files (pre-Cycle-4 512x96 C4 signs inherited from mapkit cache) and regenerate at compact 384x72; SW/NW Poly Haven 176->168 px. SW signs 120.5->88.5 KB, NW 159.7->88.3 KB; SW 2.1414->2.1011 MiB (-41 KiB), NW 2.0939->2.0143 MiB (-80 KiB).
- **NE detail**: hedges 26->30 runs (104->130 stations), benches 20->24, planters 20->24, bollards 16->20, lamps 20->23, fences 14->18, trees 58->62 (NE 1.690->1.703 MiB).

## Audit metrics (Cycle 10)
- 8 GLBs all PASS (`audit_cycle_10.json`: 0 errors / 0 warnings); sizes 1.6410..2.1011 MiB (max SW, 49 KiB below 2.15 ceiling);
  road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0 across all 8 GLBs; 0 progressive/WebP/Draco; 0 baked trees; 0 FS_COLLIDER; 0 bad emissive.
- Global check PASS: mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6 intact, tree_close_outside=0, cyrillic=False.
- Registration PASS: 295 entries = 8 GLBs + 287 registered native trees; 30 disjoint masks.
- Bodies: SW 2.1011 MiB / 53,394 v / 27,597 t; NW 2.0143 MiB / 50,265 v / 25,276 t; SC 1.9828 MiB / 48,362 v / 24,621 t; NC 1.9687 MiB / 49,258 v / 25,014 t; SE 1.9294 MiB / 49,160 v / 25,557 t; NE 1.7030 MiB / 40,663 v / 20,988 t; ES 1.7953 MiB / 45,150 v / 23,146 t; EN 1.6410 MiB / 41,252 v / 21,061 t.

## Known limitations / Cycle 11 priorities
- Hospitals-Kellerei frontage (`sv_commons_06`): bare green lawn under/around the portico with no hard apron; corner overlap between main and secondary "WEIN KELLEREI" signs.
- SW at 2.1011 MiB (~49 KiB spare), NW at 2.0143 MiB (~136 KiB spare): room for 1-2 more DeepLite main faces each.
- Canopy valance "WOHNKONZEPTE" sign is low-contrast at street distance; consider brighter foreground tone.
- NE ~0.45 MiB spare: more courtyard fence/hedge runs + benches near Hospitals forecourt.

## Cycle 11 upgrades delivered
- **Hospitals-Kellerei forecourt & signs**: `decorate_named` adds 3 terrain-conforming apron slabs (`add_apron_slab`: granite 4854.45..4862.27 × -5969.91..-5964.90, granite 4862.27..4870.19 × -5970.95..-5965.90, concrete_block 4870.19..4878.01 × -5971.98..-5966.90), a 2-step granite entrance stoop (4.2 m / 4.8 m wide) under the canopy and 2 flanking benches (u=3.4/21.4, d=4.15). Mapkit default auto-fascia suppressed (`sign_text=None`) for bespoke-branded heroes (Hospitals-Kellerei, Glashaus Speck, Alt Wehlheiden, Shaolin Kung Fu, Autohaus SOBAT, A.T.U, KFZ Ullrich) to eliminate overlapping lettering.
- **Glashaus WOHNKONZEPTE contrast**: valance sign now dark-green `(18,58,42)` bg + `(255,252,240)` fg, height 0.28 m at `y_pl+2.56`, `out_d=1.61`.
- **SW/NW DeepLite main faces**: NW `deep_lite_main_cap` 8→12 (+2 faces idx 39, 42), SW 10→12 (picked idx 42, 48). NW 2.0143→2.0336 MiB (+25,728 t); SW 2.1011→2.1005 MiB (sign suppression offsets +260 t).

## Audit metrics (Cycle 11)
- 8 GLBs all PASS (`audit_cycle_11.json`: 0 errors / 0 warnings); sizes 1.6410..2.1005 MiB (max SW, 49 KiB below 2.15 ceiling).
- road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; 0 progressive/WebP/Draco; 0 baked trees; 0 FS_COLLIDER; 0 bad emissive.
- Global check PASS: mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6 intact, tree_close_outside=0, cyrillic=False.
- Registration PASS: 295 entries = 8 GLBs + 287 registered native trees; 30 disjoint masks.
- Bodies: SW 2.1005 MiB / 53,914 v / 27,857 t; NW 2.0336 MiB / 51,169 v / 25,728 t; SC 1.9834 MiB / 48,362 v / 24,621 t; NC 1.9687 MiB / 49,258 v / 25,014 t; SE 1.9294 MiB / 49,160 v / 25,557 t; NE 1.6903 MiB / 40,305 v / 20,736 t; ES 1.7953 MiB / 45,150 v / 23,146 t; EN 1.6410 MiB / 41,252 v / 21,061 t.

## Known limitations / Cycle 12 priorities
- Hospitals forecourt slabs have subtle seam contrast and flat turf beyond slabs; consider 2 planter/hedge boxes at plaza corners and a dedicated `diag_hospitals_forecourt` camera.
- New SW/NW DeepLite faces (idx 39/42/48) are not framed by the two `diag_deeplite_*_main` cameras; shift or add one camera each.
- NE ~0.46 MiB spare: more courtyard fence runs + benches near Heinrich-Heine.
- SW 49 KiB spare; NW 116 KiB spare.

## Cycle 12 upgrades delivered
- **Hospitals plaza**: 2 concrete planter boxes (`concrete_conc` 1.15x0.68x1.15 with crossed BotanicalLeaf cards) at u=8.8/19.2, d=4.25 in front of main edge 2. New `diag_hospitals_forecourt` camera (4857.0, -5961.5, hdg 51.3, pitch 4.0, eye 2.4, vfov 62) added to helpers for cycle >= 12.
- **Generic fascia overlap fixed**: `build_building` now skips its own `sign_override` bold fascia for the 7 bespoke-brand heroes (Hospitals-Kellerei, Glashaus Speck Wohnkonzepte, Alt Wehlheiden, Shaolin Kung Fu Kassel e.V., Autohaus SOBAT, A.T.U, KFZ-Werkstatt Jens Ullrich) — previously a second `ShopSign_C6Hba3b65f0` sat over Hospitals' `ShopSign_C6H712426b8`. NE sign materials 10→8.
- **SW/NW DeepLite main faces**: NW `deep_lite_main_cap` 12→14, SW 12→14 (+2 faces each). Added `diag_deeplite_sw_main2` (4542.0,-6239.0, hdg 90.0) and `diag_deeplite_nw_main2` (4512.3,-5930.1, hdg 308.5).
- **NE courtyard pack**: hedges 30→36 runs (150 stations), fences 18→24, benches/planters 24→28, bollards 20→22, lamps 23→24, trees 62→66 (NE 1.690→1.712 MiB, 21,385 t).

## Audit metrics (Cycle 12)
- 8 GLBs all PASS (`audit_cycle_12.json`: 0 errors / 0 warnings); sizes 1.6410..2.0909 MiB (max SW, 60 KiB below 2.15 ceiling).
- road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; 0 progressive/WebP/Draco; 0 baked trees; 0 FS_COLLIDER; 0 bad emissive.
- Global check PASS: mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6 intact, tree_close_outside=0, cyrillic=False.
- Registration PASS: 297 entries = 8 GLBs + 289 registered native trees; 30 disjoint masks.
- Bodies: SW 2.0909 MiB / 54,186 v; NW 2.0320 MiB / 51,501 v; SC ~1.98 MiB; NC ~1.97 MiB; SE 1.9294 MiB / 49,160 v / 25,557 t; NE 1.7124 MiB / 41,462 v / 21,385 t / 66 trees; ES 1.7953 MiB / 45,150 v / 23,146 t; EN 1.6410 MiB / 41,252 v / 21,061 t.

## Known limitations / Cycle 13 priorities
- Hospitals-Kellerei awnings render bright rose/pink under midday sun (`AwningBurgundyDE` 0.46,0.13,0.19); tone down to deep wine or remove on portico bays.
- `diag_deeplite_sw_main2` / `diag_deeplite_nw_main2` crop roofs; pull back ~3 m or pitch up.
- Spare headroom: SW ~60 KiB, NW ~96 KiB, NE ~0.44 MiB -> NE street trees along Heinrich-Heine + benches; SW roof skylights on tall blocks.

## Cycle 13 upgrades delivered
- **AwningBurgundyDE** deepened from (0.46,0.13,0.19) to (0.28,0.06,0.09), rough 0.88, spec 0.12 — fixes rose-pink appearance under midday sun on Hospitals-Kellerei, E_N and SW.
- **Pulled-back DeepLite cameras** in helpers (cycle >= 12 block): `diag_deeplite_sw_main2` (4538.5,-6239.0, hdg 90.0), `diag_deeplite_nw_main2` (4515.0,-5928.0, hdg 308.5); roofs now in frame.
- **NW DeepLite main cap 14→17** (+3 faces idx 57/60/63; 25,728→26,038 t; 2.032→2.0416 MiB).
- **SW roof detail**: `roof_cap` 4→7, `roof_sky_cap` 2→5 (SW 2.0909→2.1008 MiB, 28,128 t).
- **NE pack**: hedges 36→40 runs (172 stations), benches/planters 32, trees 66→74, `roof_sky_cap` 8→12, `extra_shop_cap` 3→4 (NE 1.7076 MiB, 21,297 t).

## Audit metrics (Cycle 13)
- 8 GLBs all PASS (`audit_cycle_13.json`: 0 errors / 0 warnings); sizes 1.6410..2.1008 MiB (max SW, 49 KiB spare).
- road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; 0 progressive/WebP/Draco; 0 baked trees; 0 FS_COLLIDER; 0 bad emissive.
- Global check PASS: mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6 intact, tree_close_outside=0, cyrillic=False.
- Registration PASS: 305 entries = 8 GLBs + 297 registered native trees; 30 disjoint masks.
- Bodies: SW 2.1008 MiB / 54,485 v / 28,128 t; NW 2.0416 MiB / 51,789 v / 26,038 t; SC 1.9628 MiB / 48,326 v / 24,603 t; NC 1.9688 MiB / 49,258 v / 25,014 t; SE 1.9294 MiB / 49,160 v / 25,557 t; NE 1.7076 MiB / 41,322 v / 21,297 t / 74 trees; ES 1.7953 MiB / 45,150 v / 23,146 t; EN 1.6410 MiB / 41,252 v / 21,061 t.

## Known limitations / Cycle 14 priorities
- SW is at 2.1008 MiB (49 KiB spare) — freeze or trade props before adding more SW geometry.
- NW has 108 KiB spare: add 1 hub dormer + 2 roof caps.
- NE has ~0.44 MiB spare: 2-3 more Heinrich-Heine street trees + awnings; some mid-block open lawn patches remain.
- Re-verify <= 2.14 MiB and 100% audit PASS before scoring toward 9.54.

## Cycle 14 upgrades delivered
- **NW roofscape**: `roof_cap_stride` 0→2, `roof_cap` 0→14, `roof_sky_cap` 0→4, `cap_dormer_cap` 1→2, `shed_roof_cap` 3→4 → NW 26,038→26,668 t, 2.0416→2.0865 MiB (63 KiB spare).
- **NE street pack**: hedges 40→44 runs (192 stations), benches 36, planters 34, trees 74→82, `extra_shop_cap` 5 → NE 1.7010 MiB, 21,181 t.
- **New diag cameras in helpers (cycle >= 14)**: `diag_heinrich_heine_ne` (4856.0,-6019.5, hdg 81.2, pitch 2.0, eye 2.4) and `diag_nw_roof_caps` (4494.0,-6030.0, hdg 20.0, pitch 12.0, eye 5.5).

## Audit metrics (Cycle 14)
- 8 GLBs all PASS (`audit_cycle_14.json`: 0 errors / 0 warnings); sizes 1.6410..2.1008 MiB (max SW, 49 KiB spare).
- road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; 0 progressive/WebP/Draco; 0 baked trees; 0 FS_COLLIDER; 0 bad emissive.
- Global check PASS: mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6 intact, tree_close_outside=0, cyrillic=False.
- Registration PASS: 314 entries = 8 GLBs + 306 registered native trees; 30 disjoint masks.
- Bodies: SW 2.1008 MiB / 54,485 v / 28,128 t; NW 2.0865 MiB / 53,143 v / 26,668 t; SC 1.9628 MiB / 48,326 v / 24,603 t; NC 1.9688 MiB / 49,258 v / 25,014 t; SE 1.9294 MiB / 49,160 v / 25,557 t; NE 1.7010 MiB / 41,126 v / 21,181 t / 82 trees; ES 1.7953 MiB / 45,150 v / 23,146 t; EN 1.6410 MiB / 41,252 v / 21,061 t.

## Known limitations / Cycle 15 priorities
- `diag_heinrich_heine_ne` shows a large open lawn patch on the left (north) side between planter row and brick block — needs a 12-16 m clipped hedge + low fence + 2-3 trees.
- NE ~0.45 MiB spare: 1-2 more shopfront awnings + 2 benches facing Heinrich-Heine.
- SW 49 KiB spare (frozen); NW 63 KiB spare.
- Final pass: verify 100% PASS and renders, score toward 9.56.

## Cycle 15 upgrades delivered
- NE Heinrich-Heine north lawn-break fix (in `build_block` right after `scatter_hedges`, gated `bid == "ks032_ne_hospitals"`):
  - 2 clipped `BotanicalLeafMaskDE` hedge runs: (4860.0,-6030.5)→(4882.0,-6029.8), h=1.10, 18 stations; (4862.0,-6034.0)→(4876.0,-6033.6), h=0.92, 12 stations.
  - 7 `TimberDarkDE` low fence panels along z≈-6031.9 (x=4861..4880, 2.8 m each).
  - 3 targeted native trees (`safe_add_tree`: linden 4867/-6035.5, birch 4875.5/-6035, linden 4883/-6033.5) → NE trees 82→85.
  - 2 street benches facing Heinrich-Heine (4872,-6025.6 and 4884,-6024.6) + 2 compact planters (4866.5,-6026.2; 4878.5,-6025.4).
- `extra_shop_cap` 5→6. NE 1.701→1.746 MiB, 21,829 tris, 85 trees.

## Audit metrics (Cycle 15)
- 8 GLBs all PASS (`audit_cycle_15.json`: 0 errors / 0 warnings); sizes 1.6410..2.1008 MiB (max SW, 49 KiB spare).
- road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; 0 progressive/WebP/Draco; 0 baked trees; 0 FS_COLLIDER; 0 bad emissive.
- Global check PASS: mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6 intact, tree_close_outside=0, cyrillic=False.
- Registration PASS: 317 entries = 8 GLBs + 309 registered native trees; 30 disjoint masks.
- Bodies: SW 2.1008 MiB / 54,485 v / 28,128 t; NW 2.0865 MiB / 53,143 v / 26,668 t; SC 1.9628 MiB / 48,326 v / 24,603 t; NC 1.9688 MiB / 49,258 v / 25,014 t; SE 1.9294 MiB / 49,160 v / 25,557 t; NE 1.7458 MiB / 42,422 v / 21,829 t / 85 trees; ES 1.7953 MiB / 45,150 v / 23,146 t; EN 1.6410 MiB / 41,252 v / 21,061 t.

## Known limitations / Cycle 16 priorities
- Hedge cards along Heinrich-Heine north lawn read as round shrubs rather than a continuous tall clipped box hedge; fence lacks posts at panel joints.
- NE 0.40 MiB spare: 2-3 more street trees + bike rack row; optionally awnings; SW 49 KiB spare, NW 63 KiB spare.

## Cycle 16 upgrades delivered
- **Dense clipped box-hedge walls (NE Heinrich-Heine north lawn)**: added `add_hedge_wall_dense` (3 crossed alpha-MASK leaf cards per station at 0/60/120 deg, ~0.70 m step, no opaque core):
  - 34 stations (4860.0,-6030.5)→(4882.0,-6029.8), h=1.28, w=1.12;
  - 22 stations (4862.0,-6034.0)→(4876.0,-6033.6), h=1.02, w=0.92.
- **Fence posts**: 8 explicit `TimberDarkDE` posts (0.11x1.12 m) with `plinth_dark_de` caps at panel joints along z≈-6031.9.
- **Bike rack row**: added `add_bike_hoop_rack` (5 `GalvSteelDE` inverted-U hoops on a `concrete_block_de` pad) at (4874.0,-6024.5) yaw 3°, with collision box.
- **Extra back-of-lawn trees**: 3 more targeted `safe_add_tree` (linden 4870/-6038.5, oak 4878/-6038.0, linden 4886/-6036.0); NE trees total 85.
- NE 1.7458→1.7856 MiB, 21,829→22,425 tris.

## Audit metrics (Cycle 16)
- 8 GLBs all PASS (`audit_cycle_16.json`: 0 errors / 0 warnings); sizes 1.6410..2.1008 MiB (max SW, 49 KiB spare).
- road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; 0 progressive/WebP/Draco; 0 baked trees; 0 FS_COLLIDER; 0 bad emissive; 0 forbidden hedge-core tokens.
- Global check PASS: mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6 intact, tree_close_outside=0, cyrillic=False.
- Registration PASS: 317 entries = 8 GLBs + 309 registered native trees; 30 disjoint masks.
- Bodies: SW 2.1008 MiB / 54,485 v / 28,128 t; NW 2.0865 MiB / 53,143 v / 26,668 t; SC 1.9628 MiB / 48,326 v / 24,603 t; NC 1.9688 MiB / 49,258 v / 25,014 t; SE 1.9294 MiB / 49,160 v / 25,557 t; NE 1.7856 MiB / 43,614 v / 22,425 t / 85 trees; ES 1.7953 MiB / 45,150 v / 23,146 t; EN 1.6410 MiB / 41,252 v / 21,061 t.

## Known limitations / Cycle 17 priorities
- `diag_heinrich_heine_ne` shows ~8 generic round shrub cards from `scatter_hedges` standing on the foreground cobblestone junction/apron — filter hedge placement off paved/cobble carriageway cells.
- One foreground timber panel sits angled near the left planter.
- NE ~0.36 MiB spare: 2-3 more street trees + 1-2 awnings along Heinrich-Heine; SW 49 KiB spare, NW 63 KiB spare.
