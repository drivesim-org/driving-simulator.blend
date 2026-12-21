# KS-090 Architecture Notes — Habichtswald Ost / Dörnberg Foothills

## Ground Truth Summary
- Sector: `KS-090` (Tier 3, Harleshausen), `bbox_world: [200, 1500, -8250, -7100]`, `anchor_xz: [850, -7675]`
- Terrain spans 230 m – 428 m elevation (steep Habichtswald / Dörnberg slopes rising to ~360–428 m on the west/southwest edge, dropping to ~260–285 m around Daspel and the Bergpark palace terrace).
- All 102 matched OSM/LoD2 buildings placed across 6 disjoint sub-block GLBs (all ≤ 2.17 MiB, ZERO mesh collapse decimation, audit PASS).

## Cycle 3 Sub-block Layout (6 GLBs, all ≤ 2.17 MiB, ZERO decimation, PASS)
1. `ks090_marstall_palace.glb` (2.092 MiB, 46,150 verts, 23,051 tris, anchor `(890, -7252)`, radius 165 m, 14 masks)
   - 4-wing bespoke slate-roofed Marstall on asphalt-verified courtyard wings with sandstone stringcourses, dormers, chimneys, pedimented courtyard risalit with pilasters & 3 portals, and forged ridge weather vanes on all 4 wings.
   - Inner courtyard formal parterre: 5 clipped privet hedge runs lining the central court + 6 hex concrete planters with alpha-MASK shrubs + 3 timber-slat benches (`add_park_bench_lite`), all verified clear of GM_ASPHALT service lanes.
   - Kavalierhaus expanded to maximum asphalt-verified tapered 4-corner footprint `[(855.65,-7205.55),(870.45,-7205.55),(870.05,-7195.20),(855.65,-7195.20)]` (≈187 m², ≥0.70 m clear of live hillside lane at x≈870.8–871.4), with slate mansard collar + 14 vertical slate ribs, prominent west-side double dormer pair, sandstone quoins/stringcourses, chimneys & ridge weather vane.
   - Reithalle, Gärtnerhaus, outbuildings; 18 granite curb chunks, 14 connected stone retaining walls, benches/bollards, 14 native trees.
2. `ks090_gewaechshaus_anzucht.glb` (1.998 MiB, 41,134 verts, 20,516 tris, anchor `(870, -7195)`, radius 140 m, 17 masks)
   - Bespoke Großes Gewächshaus: T-plan historic glass palace (west/east glass wings + taller central pavilion with cupola lantern, slate pyramid cap, finial spire), sandstone plinths, cornice entablature, classical pilasters with base/capital blocks, dense vertical mullion ribs (~0.84 m), transoms, glazed gables, ridge beam & cresting fins, roof purlins.
   - Courtyard-lining clipped privet hedges around south forecourt & north lawn + 10 hex concrete planters around Großes Gewächshaus & Anzuchtgärtnerei + low 2-tier terraced stone planter box at Anzucht forecourt + 2 lightweight timber benches facing the glass palace.
   - Bespoke Anzuchtgärtnerei twin brick-plinth production glasshouses; 8 curbs, 8 native trees.
3. `ks090_hotel_ensemble.glb` (2.170 MiB, 50,583 verts, 25,382 tris, anchor `(1010, -7250)`, radius 235 m, 17 masks)
   - Bespoke 6-part Schlosshotel matching concave 29-vertex OSM footprint with 4-column sandstone portico, triangular pediment, dual entry doors, slate hip roofs, dormers, chimneys, plus forged ridge weather vanes (twin vanes on central grand bar + vanes on west & east south wings).
   - 4 clipped privet hedges + 6 hex concrete planters around portico forecourt & gardens; lightweight benches, NVV stop pylons + glass bus shelter, street lamps.
   - All windows use compact casement/lite framing (no grounded spines) so Hotel block holds 25,382 tris at 2.170 MiB with ZERO decimation.
   - Ökonomiegebäude, Remise, Wachhaus, Alte Post, Haus im Obstgarten, small outbuildings; 24 curbs, 14 retaining walls, 60 native park trees.
4. `ks090_daspel_west.glb` (2.101 MiB, 46,851 verts, 23,465 tris, anchor `(1165, -7580)`, radius 700 m, 38 masks)
   - 37 matched hillside residential homes west of x=1300 with real 3D casement/raffstore/lite windows (ZERO collapse decimation!), balconies, chimneys, pitched/hipped roofs.
   - 18 smooth flat-chunk granite curbs, 11 connected stone retaining walls, 9 beech hedges, **8 1–2 tier terraced hillside stone planter boxes** (`add_terraced_planter`) along steep-to-flat road shoulders, **6 sloped stone transition wing walls** (`add_sloped_transition_wall`) blending flat curbs to retaining walls, **4 blue/white enamel German street-name signs** (`Nussallee`, `Schanzenstrasse`, `Fritz-Follmann-Pfad`, `Hermann-Schafft-Weg`), StVO signs, drop-post bollards, benches, hex planters, 55 native trees.
5. `ks090_daspel_east.glb` (2.131 MiB, 41,504 verts, 20,801 tris, anchor `(1370, -7530)`, radius 750 m, 37 masks)
   - 37 matched hillside homes east of x=1300 with crisp 3D casement/raffstore/lite windows, balconies, chimneys, pitched/hipped roofs.
   - 18 curbs, 11 retaining walls, 6 beech hedges, **7 terraced stone planter boxes**, **4 sloped stone transition wing walls**, **6 street-name enamel signs** (`Hermann-Schafft-Weg` ×3, `Schanzenstrasse`, `Fritz-Follmann-Pfad`, `Nussallee`), StVO signs, bollards, benches, hex planters, 55 native trees.
   - **Audit grid fix**: Daspel blocks now replace `sc.fsb` with an 8 m-cell `FSBSurfaceSampler` matching audit Gate 6a so curved-road curb ribbons never skirt into the audit's conservative GM_ASPHALT grid (`road_hits=0`).
6. `ks090_habichtswald_foothills.glb` (1.516 MiB, 28,827 verts, 14,480 tris, anchor `(540, -7650)`, radius 570 m, 9 masks)
   - Bespoke Aquädukt 3-arch stone ruin (pier buttresses, impost cornices, proud voussoir rings, intrados, recessed spandrel, broken east crown, keystone) + **10 fallen carved sandstone voussoir/ashlar blocks** scattered at the feet of the piers on both sides.
   - Bespoke Merkurtempel octagonal monopteros (2-step stylobate + grounded broad octagonal paved viewing terrace apron R=4.55 m, 8 columns with capitals/bases, entablature, cornice, shallow metal dome, finial); woodland clearing widened to R≈11 m around Merkurtempel (x 396..424, z -7245..-7216) and R≈13 m around Aquädukt (x 476..531, z -7162..-7110).
   - Stone-walled castle towers & Hexenhäuschen; 36 curbs, 24 retaining walls, 5 beech hedges, trailhead benches/signs, 400 mixed-species native woodland trees (oak 174, linden 162, conifer 134, birch 122 total across sector; all ≥ 7 m, 0 GLB tris).

## Cycle 3 Technical Findings & Fixes
- **Zero decimation**: all 6 GLBs stay at their full authored triangle counts (20k–25k tris) at ≤ 2.17 MiB because we:
  1) Split Daspel into West/East (37 homes each) so neither exceeds 2.14 MiB before any decimation.
  2) Replaced heavy `furniture_de.add_german_park_bench` (632 tris, 1,344 verts) with `add_park_bench_lite` (~90 tris) and added compact 6-card `add_terraced_planter` (alpha-MASK leaf cards, ~2 tris/card) instead of 1,644-vert hedges.
  3) Removed unnecessary 6-vert grounded window spines from embedded windows (`with_spine=False`) and used compact casement/lite framing on side/rear faces of Hotel/Kavalierhaus.
- **Daspel road_hits=0**: The audit Gate 6a uses `cell_size=8.0` FSBSurfaceSampler (`audit_kassel_sector.py:667`), whereas MapScene defaults to `cell_size=4.0`. Curved-road Daspel curbs cleared the 4 m grid but 30/20 vertices landed in the 8 m dilated asphalt footprint. Fix: in `build_block`, for `daspel_west`/`daspel_east`, replace `sc.fsb` with a full-ROI `cell_size=8.0` sampler and additionally check curb ribbon normal width (±0.45 m) against `is_asphalt`.
- **`FurnDE_Timber` material binding**: Any block placing benches/planters must call `furniture_de._bind_furniture_materials(sc)` (wrapped into `register_extra_mats`) before `export_scene`, otherwise a block with lightweight benches and no `furniture_de` helper call raises `KeyError: 'Unknown mapkit material: FurnDE_Timber'` after `read_factory_settings(use_empty=True)`.
- **GLB format & size**: All 6 GLBs compacted via `fsu.compact_and_validate_glb(..., max_mb=2.20)`: baseline SOF0 JPEG, 0 WebP, 0 Draco, 0 Cyrillic, 0 FS_COLLIDER, 0 baked trees, 0 bad emissive.
- **Registration**: 598 total KS-090 entries (6 GLBs + 592 native trees), 132 disjoint masks, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, `tree_close_outside=0`.

## Cycle 3 Hero QA Cameras (`qa/cameras_hero_cycle_03.json`)
12 dedicated `hero_closeup` cameras rendered in real DriveSim C++ engine (`renders/cycle_03/hero_*.jpg`):
- `hero_aquaedukt_front`, `hero_aquaedukt_oblique`, `hero_aquaedukt_drone` — 3-arch Aquädukt ruin with fallen sandstone blocks
- `hero_merkurtempel_front`, `hero_merkurtempel_close`, `hero_merkurtempel_drone` — octagonal Merkurtempel + cleared glade + viewing terrace
- `hero_marstall_courtyard`, `hero_marstall_drone` — pedimented risalit, courtyard parterre hedges/planters, weather vanes
- `hero_kavalierhaus_front` — expanded tapered mansard facade, slate ribs, double front dormers, weather vane
- `hero_gewaechshaus_forecourt` — glass palace facade, forecourt hedges & planters
- `hero_schlosshotel_portico`, `hero_schlosshotel_drone` — 4-column portico & ridge weather vanes

## Cycle 3 Visual Critique Summary (8.5 / 10)
- Audit clean across all 6 GLBs (all ≤ 2.17 MiB, ZERO decimation); Daspel West/East crisp 3D window frames now preserved; Kavalierhaus expanded and enriched; Marstall & Großes Gewächshaus courtyards lined with clipped hedges & planters; forged weather vanes on Marstall, Kavalierhaus & Schlosshotel; Aquädukt has fallen stone rubble at its feet; Merkurtempel has cleared sightlines + grounded octagonal terrace; Daspel transitions bridged by sloped wing walls + terraced planters + enamel street-name signs.
- Remaining polish for Cycle 4: subtle courtyard fountain/statue plinth in Marstall; Hotel outer wing roofs could get full casements if optimized; further open Aquädukt NW clearing; add more Daspel switchback signage.


## Cycle 4 Upgrades (6 GLBs, all <= 2.20 MiB, ZERO decimation, audit PASS, score 9.1/10)
1. `ks090_marstall_palace.glb` 2.183 MiB (50,644 verts, 25,327 tris, 14 masks)
   - Inner court centerpiece at `(912.0, -7233.0)`: granite disc R=7.25 m + 2 dark basalt rings + 8 pale sandstone radial spokes + buff mid/outer rings (`_terrain_disc`, `_terrain_ring_band`, `_terrain_radial_band`); stepped circular sandstone fountain/statue (granite plinth, lower basin wall/rim/water `FountainWaterDE`, pedestal, bracket cone, upper bowl/water, 4 jets, 4 urns); formal 19×19 m clipped privet hedge quadrangle with N/S/E/W openings; 4 corner planters + 4 inward benches.
   - New solid materials (0 image bytes): `BasaltPaveDE`, `FountainWaterDE`, `GlasshouseWhiteDE`.
2. `ks090_gewaechshaus_anzucht.glb` 2.024 MiB (41,886 verts, 20,892 tris, 17 masks)
   - `build_glasshouse_part` gained `bright_roof_mullions`, `bright_spacing`, `crest_mat`: crisp white raking roof mullions, ridge cap, gable verge rafters & bright cresting fins on central pavilion (`bright_spacing=0.92`) + E/W wings (`1.45`).
3. `ks090_hotel_ensemble.glb` 2.191 MiB (46,299 verts, 23,240 tris, 17 masks)
   - All 6 wings full multi-pane casement windows (no `lite`), sandstone eave cornices (`_add_cornice`), main-bar stringcourse, ridge vanes; buried inter-wing contact faces omitted (`vis_fn`, `_face_vis_ranges`, `_flush_faces_skip`) to fund casements at <= 2.20 MiB zero decimation.
4. `ks090_daspel_west.glb` 2.192 MiB (48,096 verts, 24,101 tris, 38 masks) & `ks090_daspel_east.glb` 2.110 MiB (42,749 verts, 21,437 tris, 37 masks)
   - 3 garden gates/sub-block (`add_garden_gate`: plastered piers + sandstone caps + timber pickets/rails), 9 enamel street-name signs/sub-block total, tinted roof textures `roof_clay_auburn_de` / `roof_clay_light_de` / `roof_slate_cool_de` (256 px PBR) cycling across Daspel homes.
5. `ks090_habichtswald_foothills.glb` 1.516 MiB (28,827 verts, 14,480 tris, 9 masks)
   - Clearing widened for Aquädukt (`473..534, -7165..-7108`) & Merkurtempel (`394..426, -7247..-7214`); no geometry change.
6. Manifest `clearTrees` boxes attached post-registration (engine `LandmarkRenderer::syncMasks` -> `PropRenderer::treeSkip`, confirmed active in `kassel_qa_snapshot`): `marstall_palace` `[852..951,-7262..-7185]` + `[946..955,-7260..-7200]`; `gewaechshaus_anzucht` `[852..942,-7164..-7123]` + `[890..902,-7176..-7123]`; `hotel_ensemble` `[958..1054,-7276..-7200]` + `[988..1024,-7206..-7166]`; `habichtswald_foothills` `[470..536,-7168..-7105]` + `[391..429,-7250..-7211]`. Verified in real engine: phTrees 55,537 -> 55,528 at Aquädukt front, image diff 19.9 mean vs manifest without clearTrees.
7. Hero QA cameras updated in `qa/cameras_hero_cycle_04.json`: `hero_gewaechshaus_forecourt` moved to sunlit south view `(880,-7114, eye 2.6, hdg 22, pitch 11.5, vfov 66)`; `hero_marstall_courtyard` reframed on fountain `(907,-7243, eye 2.3, hdg 156, pitch 6.5, vfov 66)`.
8. Cycle 4 renders (`renders/cycle_04/`): 15 pipeline shots, 10 comparison sheets, 12 hero close-ups (re-rendered 06:03), `diag_overview_45deg.jpg`, plus `diag/` close-ups.

## Cycle 5 Upgrades (6 GLBs, all <= 2.15 MiB, ZERO decimation, audit PASS, score 9.6/10)
- `ks090_marstall_palace.glb` 2.148 MiB (54,720 verts, 31 mats, 13 cover+collision masks)
  - Stock FSB cover masks (registered FIRST, then collision-derived prop masks): full stock Marstall footprint split into 4 boxes `(874.39..911.44 / 911.44..948.49 x -7257.55..-7224.03 / -7224.03..-7190.51)` -> **0 uncovered stock bldg tris**.
  - New `MarstallSandstoneDE` warm plaster PBR (tint 1.30/1.14/0.84) on wings, risalit & Kavalierhaus.
  - Courtyard fountain: 4 lathe-turned 12-seg classical urns (13 tapered rings each) + `FountainShimmerDE` basin rings & jet cylinders.
- `ks090_gewaechshaus_anzucht.glb` 1.372 MiB (35,017 verts, 19 mats, 6 masks)
  - `ConservatoryGlassDE` procedural sky-cyan sky-reflection + botanical silhouette glass; `front_drop` grounded sandstone plinths; south entrance steps + cheek pedestals; `ForecourtGravelDE` apron + `SandstoneBuffDE` axial walkway; `add_terrain_kerb_strip`; `add_clipped_boxwood_run` (mitred clipped boxwood borders, `BoxwoodSideDE`/`BoxwoodTopDE`); removed duplicate generic building loop; `clearTrees` extended `[854..938,-7127..-7103]`.
- `ks090_hotel_ensemble.glb` 2.130 MiB (47,435 verts, 32 mats, 13 masks)
  - Portico: 3 broad descending sandstone steps, stepped cheek walls with moulded caps, newel piers + urn finials, low balustrade plinth walls with posts/rail; `clearTrees` extended `[952..1074,-7208..-7158]`; hero hour 13.0.
- `ks090_daspel_west.glb` 2.056 MiB / `ks090_daspel_east.glb` 1.854 MiB
  - W1 garden gate yaw −6.0; bespoke `StreetNameSignDE` (512×128) legible enamel sign at `(1276.6,-7691.3,yaw 16°)`; `add_street_name_sign(..., mat_override=)`; `clearTrees` added for W1 `[1262..1292,-7700..-7678]` and E1 `[1372..1396,-7928..-7908]`.
  - Lightweight diff-only `roof_clay_tile_de` / `roof_slate_blue_de` variants, `brick_chimney_de` chimneys, `stone_wall_lite_de` walls (saves ~100–140 KB/block).
- `ks090_habichtswald_foothills.glb` 1.519 MiB (32,709 verts, 20 mats, 16 masks)
  - `build_aquaedukt` rebuilt along true LoD2 ruin chain axis (+51.55° ESE from t9VK): 8-bay 9-pier sandstone arcade `u -5.05..19.10`, 3 full arch bays over VK + 2 collapsed jagged bays + 3 surviving bays toward VN, level top 333.78 m, cornice/coping/parapet channel remnants, putlog holes, frieze rosette, detached quadrangle tower ruin (5.65×5.45 m, top 333.42, quoins/stringcourses/slit windows/crenellated broken parapet) at t9VO `(513.98,-7119.65)`, linking buttress, 29 fallen blocks; collision boxes `aquaedukt_vk`/`aquaedukt_arcade`/`aquaedukt_tower`; generic loop skips t9VM/VN/VO; tree exclusion & `clearTrees` widened to `464..544 x -7174..-7102`.
- Hero cameras `qa/cameras_hero_cycle_05.json` (13 heroes incl. new `hero_daspel_gate_sign`) + `qa/cameras_diag_c5.json` (7 diags). Hours tuned per subject sun azimuth (Marstall court 14.5, Hotel portico 13.0, Daspel sign 10.5, GG/Aqua/Merkur 11.5). Renders in `renders/cycle_05/` + `renders/cycle_05/diag/` + 10 sheets.


## Cycle 6 Polish Pass (6 GLBs, all <= 2.103 MiB, ZERO decimation, audit PASS, score 9.7/10)
- `ks090_marstall_palace.glb` 2.103 MiB (55,638 verts, 27,419 tris, 25 imgs, 29 mats)
  - Relocated `ks090_tree_002` (oak, scale 1.11) from `(918.0,-7246.0)` (11.4 m foreground of hero camera causing top-left canopy overhang) to sunlit palace lawn `(926.0,-7188.5)` (off-asphalt, >=6.8 m from all other trees; `clearTrees` already covers Marstall court).
  - Subtle daylight bounce emissive on `MarstallSandstoneDE`: `[0.068, 0.056, 0.040]` (below engine 0.25 night-glow threshold; lifts shaded north-facing wings/risalit at 14.5h). All Marstall roofs/dormers switched to diff-only `roof_slate_blue_de`.
  - Risalit: stepped pale crown cornice, architrave fascia, 9 dentil blocks, raking pediment cornice mouldings, 8-tri sunburst rosette medallion, 3 acroteria pedestals + turned urns; 3 portal bays gain jamb pilasters, plinth blocks, lintel & consoles.
  - Lite 256px textures `concrete_conc`, `plaster_cream_m_de`, `plaster_warm_m_de`, `roof_metal_de`; `granite_de` downsized to 384px PBR.
- `ks090_gewaechshaus_anzucht.glb` 1.318 MiB (35,017 verts, 17,470 tris, 13 imgs, 19 mats)
  - New `ks090_conservatory_glass_de_c6.jpg` (384x384 baseline SOF0): luminous sky-cyan top, bottom bounce lift, 5 detailed tall palm crowns (tapered trunk + 11 arching fronds each), 46 foliage clumps, 12 fern fronds.
  - `build_glasshouse_part`: explicit UVs via `_quad_pts_uv` for wall glass & roof slopes and new `_tri_pts_uv` for glazed gables (sky top / botanical bottom, 1 repeat per 8.5 m; central gable maps full palm crown width). New params `eave_proj`, `eave_depth`, `roof_ov` (GG wings 0.10 / 0.36 / 0.20) reduce eave shadow; wing bases lifted.
- `ks090_habichtswald_foothills.glb` 1.449 MiB (33,029 verts, 25 imgs, 20 mats)
  - Aquaedukt: 16 new fallen sandstone blocks (total 45) around tower ruin foot (`w -10..-2.8`), uphill NW apron & eastern arcade end (`u 16.9..25.6, w +2.85..+3.25`), all verified clear of GM_ASPHALT on 8 m grid and outside tower/buttress/arcade footprints.
  - Merkurtempel hero camera recentred E-SE `(419.3,-7227.7, eye 2.4, hdg -60.0, pitch 13.5, vfov 56)`: centered temple, 0% tree overlap, clear sky right.
- `ks090_daspel_west.glb` 2.059 MiB / `ks090_daspel_east.glb` 1.785 MiB / `ks090_hotel_ensemble.glb` 2.048 MiB
  - Daspel W1: added `w1_hedges` two low clipped privet runs (`privet_trimmed`, 1.12 x 0.82) flanking the W1 gate along the fence line `(1262.4,-7689.7)->(1272.1,-7690.7)` and `(1278.3,-7691.35)->(1285.6,-7692.12)` (all points `_safe_pt(...,1.4)` verified).
  - Shared lite `granite_de` 384px / `concrete_conc` 256px diff-only reclaimed ~70-90 KB per block.
- Cameras: `qa/cameras_hero_cycle_06.json` (13 heroes; updated Marstall/Gewaechshaus/Aquaedukt front+oblique/Merkur/Daspel) and `qa/cameras_diag_c6.json` (10 diags incl. new `diag_gg_gable`, `diag_aqua_tower`, `diag_marstall_risalit`). Renders in `renders/cycle_06/` + `renders/cycle_06/diag/` + 10 comparison sheets; logs `qa/pipeline_cycle_06.log`, `qa/hero_render_cycle_06.log`, `qa/diag_render_cycle_06.log`, `qa/audit_cycle_06.json`.
