# KS-023 — Löwenburg & Bergpark West — Architecture Notes

## Sector Context
- **BBox**: `[0, 600, -7100, -6400]`, anchor `(488, -6540)`, terrain 297–437 m ASL.
- **Supersedes**: `kassel_loewenburg_bergpark`.
- **Tier**: 1 Hero UNESCO World Heritage (Bergpark Wilhelmshöhe West).
- **Key features read from DOP20 & street refs**:
  1. **Löwenburg Romantic medieval-revival castle** (center ~`(488..506, -6544)`, plateau ~359 m ASL, steep eastern/southern ravine drop to ~350 m):
     - Warm brown-grey tuffstone ashlar walls with lighter sandstone quoins/buttresses/merlons.
     - Restored tall square **Bergfried keep** (`~29.5 m eaves + ~13 m steep slate spire`, total ~43 m above ground, dominates skyline).
     - **Palas** L-shaped main halls (3–4 storeys, steep dark slate roofs, dormers, chimneys, tall Gothic mullioned/tracery windows, deep reveals).
     - **North Chapel wing** with tall pointed Gothic lancet/tracery windows, buttresses, small ridge bell-turret.
     - **Twin-tower gatehouse** on west/southwest approach (`z -6546..-6562`, strictly clear of `GM_ASPHALT` diagonal path along `x 448..462, z -6542..-6496`) with arched portal, portcullis teeth, bridge across dry moat & deep retaining walls buried 2–3 m into slope.
     - **Crenellated curtain walls** with individual merlons/embrasures, wall-walk, overhanging machicolation corbels, round corner bastions (`east tower`, `SE tower`, `SW corner turret`) with slate conical roofs.
     - Cobbled inner courtyard, stone steps, courtyard well/lantern, tuff terrace retaining walls + buttresses buried 2–3 m into eastern slope.
  2. **Roman Aquädukt & Steinhöfer Wasserfall** (`x 324..430, z -7016..-6975`, terrain drops from 354 m to ~337 m):
     - Row of 9 tall semicircular stone Roman arches (~90 m span, ~10–12.5 m tall) with piers, voussoir rings, cornice, top spillway trough, buried abutments.
     - Stepped basalt/tuff cascade waterfall & grotto basin (`Steinhöfer Wasserfall`) at `(365..430, -6990..-7045)` with tiered rock outcrops, white-water ribbons, timber/stone viewing terrace.
  3. **Teufelsbrücke (Devil's Bridge)** (`(261,-6937) -> (275,-6924)`):
     - Stone pointed/rough arch bridge (~14 m long, 3.8 m wide, 5.5 m tall) with heavy tuff parapets and rocky gorge/stream bed below (matches commons_02–05, 07).
  4. **Plutogrotte** (`~(246, -6988)`, footprint ~475 m², terrain ~350 m):
     - Massive vaulted stone grotto retaining arch complex with deep vault niches, heavy rough rubble walls, stone steps & iron gate.
  5. **Monuments**:
     - **Cestiuspyramide** (`(516.4, -6908.7)`): stepped stone podium + steep pyramid (~13 m total) on 322 m slope edge.
     - **Grabmal des Vergil** (`(522.5, -7017.2)`): Roman-style stone mausoleum with obelisk/pyramidion (~7.5 m) on 354 m terrace.
     - **Eremitage des Sokrates** (`(355, -6810.4)`): semicircular classical stone hermitage niche & columns (~4–5 m) on 345.5 m slope.
     - **Apolloberg / Apollotempel** (`(445, -6645)`): circular classical stone monopteros colonnade ruin on rounded knoll overlooking the western meadow.
  6. **Park West & Midpark** (`x 0..230` and `x 230..560, z -6785..-6585`):
     - Winding gravel/cobble footpaths following OSM `Neuer Burgweg`, `Kirschweg`, and footway networks (flat stone ribbons `0.10 m` thick, `+0.03 m` above terrain, buried edges, strictly off `GM_ASPHALT`).
     - Organic `alphaMode=MASK` park hedges, German park benches, historic park lanterns, timber boundary fences / stone markers, native `tree_oak/linden/conifer` instances via `scene.add_tree(...)`.

## Cycle 2 Architectural Upgrades
- **Custom PBR Material Palette (`register_custom_mats`)**: Registered Poly Haven PBR recipes on `MaterialBank._tex_specs`:
  - `LoewTuffWallDE` (`sandstone_blocks_05`, tint 0.45/0.40/0.36, rough 0.92, nor 0.96): dark warm brown-grey basalt-tuff castle walls.
  - `LoewTuffMidDE` (`sandstone_blocks_05`, tint 0.54/0.49/0.44): outer curtain walls, corner bastions, terraces.
  - `LoewTuffTrimDE` (`sandstone_blocks_05`, tint 0.72/0.64/0.55): dressed sandstone quoins, cornices, merlons, window surrounds.
  - `LoewRoofSlateDE` (`roof_slates_02`, tint 0.28/0.27/0.29): weathered dark slate roofs.
  - `AqueductStoneDE` (`sandstone_blocks_05`, tint 0.68/0.61/0.52): warm Roman travertine/limestone for Aquädukt & Teufelsbrücke.
  - `RockGorgeDE` / `RockGorgeLightDE` (`concrete_wall_006`, tint 0.40/0.37/0.34 & 0.66/0.59/0.50): sculpted wet basalt canyon & sunlit rock ledges.
  - `ParkWallMossDE` (`sandstone_blocks_05`, tint 0.42/0.46/0.37): mossy park boundary walls.
- **Löwenburg Hero (`ks023_loewenburg_hero.glb`)**:
  - Closed, snapped curtain-wall ring with every endpoint anchored at bastion/tower centers (`t2 -> SW tower -> SE tower -> East round tower -> NE square bastion -> Chapel rear corners -> NW bastion -> West mid round turret (469.6,-6538.6) -> t1`).
  - Protruding machicolation corbel brackets on both faces + continuous wall-walk parapet string-course.
  - 5 hanging red/white heraldic banners with gilded rods on Palas courtyard and Chapel facades.
- **Roman Aquädukt & Steinhöfer Wasserfall (`ks023_aqueduct_waterfall.glb`)**:
  - 10-bay tall open semicircular arcade from `(321.0,-7020.5)` to `(429.5,-6961.5)` on high nearly constant channel grade `356.8 -> 354.4 m`, `arch_rise = 4.90 m`, `spandrel_h = 2.32 m`, slim 1.80 m piers with impost capitals & buttress ribs, continuous specus trough, west headwall, and 6-step east spillway white-water cascade.
  - 8-tier sculpted basalt ravine chute from `(378,-6994)` to `(410,-7036)` with 16 sloped canyon walls, 14 flanking crags, 7 sloped central white-water ribbons + 7 secondary oblique braids + 7 vertical frothy fall curtains, plunge pool basin ringed by wet basalt rocks, and 6 outflow stream ribbons.
  - Teufelsbrücke raised deck (+1.55 m), `arch_rise = 4.45 m`, `spandrel_h = 1.20 m`, heavy irregular coping stones (9 blocks/parapet), battered abutment buttresses, and 6 large jagged basalt crag outcrops around the gorge stream.
- **Apolloberg (`ks023_apolloberg_midpark.glb`)**:
  - 7-step travertine approach stair flight SW of Apollotempel rotunda + cleared 12–14 m tree sightline corridor around `(418,-6664)`, `(402,-6682)`, `(436.8,-6662)`.
- **Sightline Preservation**: Excluded trees along hero camera corridors to Aquädukt, Wasserfall and Teufelsbrücke for clean close-up QA renders (`qa/cameras_hero_cycle_02.json`).

## Cycle 3 Architectural Upgrades
- **Coordinator QA & Material Polish**:
  - Lifted Löwenburg volcanic tuff albedo (`LoewTuffWallDE` 0.58/0.54/0.50, `LoewTuffMidDE` 0.64/0.60/0.56, `LoewTuffTrimDE` 0.78/0.72/0.64) + lifted solid shadow recesses so ashlar masonry & window reveals remain legible in shade.
  - Added `AqueductIntradosDE` (0.46/0.40/0.34), `TeufelIntradosDE` (0.35/0.29/0.24), `RockWetDarkDE` (0.21/0.215/0.23), `WaterSplashDE`, `WaterMistDE`, `LoewSlateWeatherDE`, `TravertineWarmDE`.
  - Rewrote `add_arch_bay_w` intrados winding with explicit normal verification (soffit faces inward/downward toward arch center & sky bounce) + keystone blocks, archivolt frieze grooves, and specus water-trough lips.
- **Real North-Edge Aquädukt Alignment**:
  - Re-aligned 10-bay Roman arcade to real Kassel Aquädukt alignment near the KS-022 border: `(516.5,-7085.0) -> (594.5,-7065.0)` (heading 104°, 80.4 m span, 314.8 -> 312.4 m channel grade), sitting strictly inside KS-023 bbox (`x <= 597.1`, `z >= -7087.5`) with zero overlap against KS-022 masks (`minX >= 650`).
  - Added 4-bay stepped western headwall embankment `(484,-7092) -> (515.5,-7085.4)`, east spillway chute cascade toward `(583,-7046)`, and expanded `ks023_aqueduct_waterfall` mask to `[209.0, 599.0, -7099.0, -6786.0]`.
- **Steinhöfer Wasserfall Wet Basalt & Mist**:
  - 21 glossy wet dark basalt ledges (`RockWetDarkDE`) piercing the 7 main cascade ribbons + frothy `WaterSplashDE` splash fans + crossed `WaterMistDE` soft mist plumes at alternating steps & plunge pool.
  - Added low 6-step boulder cascade (`x 303.5..307.5, z -6974..-6962`) framing the right third of `sv_commons_09` with wet basalt shelves, white ribbons, splash & mist while leaving the camera center clear.
- **Löwenburg Gothic Ornament Depth**:
  - `add_gothic_hood_mold_w`: carved projecting pointed stone gablets with recessed dark tympanum, raking copings & crocket apexes over all 4 Palas dormers and 7 upper Palas south Gothic windows.
  - `add_gothic_cross_finial_w`: carved stone gable cross-finials on Palas south/East wing & Chapel gable peaks and ridge fleurons.
  - Bergfried keep spire: 4 weathered slate stringcourse bands (`LoewSlateWeatherDE`), 4 corner hip-ribs, and 4 pointed belfry lucarnes with gilded fleurons.
- **Teufelsbrücke Soffit Contrast & Under-Arch Ledges**:
  - `TeufelIntradosDE` warm-brown arch soffit, 5 jagged wet basalt crag ledges tucked directly beneath the arch crown, rough voussoir chips, SE gorge wet boulders, and a 6-step SW bank stone stair flight with rough-tuff cheek walls.
- **Monuments Enrichment & Hero Close-Up QA (`qa/cameras_hero_cycle_03.json`, 11 cameras)**:
  - **Cestiuspyramide**: 3-tier travertine podium, corner pilasters, arched west/north doorways, weathered travertine stringcourses, hip edge blocks & gold finial.
  - **Grabmal des Vergil**: 2-step travertine podium, Roman cella with corner pilasters, arched west/north niches, overhanging cornice, corner acroteria & gilded urn finials.
  - **Plutogrotte**: Monumental east-facing vaulted facade with 3 Roman semicircular arch niches, travertine jambs/archivolts, warm `LoewTuffShadowDE` vaulted interiors with dark inner doorway & altar plinth, rock pillars, crenellated parapet, and 8-step east stone stair flight.
  - Added dedicated hero renders: `hero_cestiuspyramide.jpg`, `hero_grabmal_vergil.jpg`, `hero_plutogrotte.jpg`, plus `hero_aqueduct_waterfall.jpg` and `hero_waterfall_commons09.jpg`.

## Sub-block GLB Partition (4 GLBs, disjoint masks)
1. `ks023_loewenburg_hero.glb` — Löwenburg Castle complex & ridge (`x 430..545, z -6588..-6485`).
2. `ks023_aqueduct_waterfall.glb` — Aquädukt, Steinhöfer Wasserfall, Teufelsbrücke, Plutogrotte, Vergil, Cestius, Sokrates, park paths & trees (`x 210..550, z -7050..-6790`).
3. `ks023_bergpark_west.glb` — Western meadow/ridge, Urwald/Kirschweg paths, hedges, benches, lamps, native trees (`x 0..205, z -7100..-6400`).
4. `ks023_apolloberg_midpark.glb` — Central ridge, Apolloberg temple, Neuer Burgweg paths & forest belt (`x 230..560, z -6785..-6590`).

## Key Technical Findings
- `MapScene` tiles `[(400,385),(400,386),(400,387),(401,385),(401,386),(401,387)]` load accurate terrain (`anchor_y = 359.096` at `(488,-6540)`). Always pass all 6 tiles or use `kbk.load_sector_gt`.
- `GM_ASPHALT` near Löwenburg is a narrow diagonal path `x 448..462, z -6542..-6496`; keep gatehouse/bridge/hedges strictly clear (`z <= -6546` for `x < 462`).
- Zero retained masks intersect KS-023 bbox after superseding `kassel_loewenburg_bergpark`.
- All walls/structures use buried foundation skirts (`ground_y - 1.8..2.8 m`) for 0 levitation on steep terrain.

## Cycle 4 Architectural Upgrades
- **Coordinator Visual QA Fixes (All 4 Severe Defects Resolved)**:
  - **Material Palette Recalibration**:
    - Lifted Löwenburg tuff to light warm-grey/buff Habichtswald tuff: `LoewTuffWallDE` (`sandstone_blocks_05`, tint `0.96/1.02/1.10`), `LoewTuffMidDE` (`1.00/1.05/1.13`), `LoewTuffTrimDE` (`1.08/1.10/1.15`), `ParkWallTuffDE` (`1.02/1.05/1.10`).
    - Lifted shadow recess solids: `LoewTuffShadowDE` (`0.125/0.110/0.095`), `LoewTuffDarkDE` (`0.042/0.038/0.033`), new `PlutoDoorwayDE` (`0.175/0.155/0.135`) and `LoewTuffVaultDE` (tint `0.94/0.88/0.80`).
    - Cool weathered grey/ochre/mossy basalt geology: `RockGorgeDE` (tint `1.26/1.38/1.54`), `RockGorgeLightDE` (`concrete_layers_02`, tint `1.12/1.08/1.02`), `RockBasaltDarkDE` (`0.94/1.04/1.18`), `RockMossBasaltDE` (`0.86/1.02/0.78`), `RockWetDarkDE` (`0.22/0.235/0.26`, rough 0.42).
    - Blue-white cascading water materials: `WaterFallDE` (`0.58/0.72/0.82`), `WaterFallBlueDE` (`0.34/0.56/0.70`), `WaterFallFrothDE` (`0.86/0.92/0.95`), `WaterPoolDE` (`0.045/0.135/0.165`, rough 0.06).
  - **Sculpted Basalt Geology & Draped Water Chutes (`build_ks_023.py`)**:
    - Added `add_sculpted_rock_w`: irregular polygonal 3-tier tapered rock formation with jittered vertices and tilted apex (zero boxes).
    - Added `add_draped_water_chute` & `add_draped_stream_ribbon`: smooth curved multi-segment cascading water sheets draping over rock sills with blue-white core strips, upper froth crest, and low saucer impact foam (zero flat vertical/mist paper cards).
    - Rebuilt Steinhöfer Wasserfall main ravine, commons_09 brook cascade, plunge pool (4 concentric gently-rippled water rings + broken foam ripple arcs + 6 sculpted basalt rim boulders), outflow stream, Teufelsbrücke gorge crags/stream, and Aquädukt spillway cascade.
  - **Camera & Engine Culling Fixes (Cycle 4 QA cameras)**:
    - `ks023_aqueduct_waterfall` `radius: 155.0 -> 255.0`, anchor `(375.0,-6960.0)` so `effR = 287.25m` keeps Aquädukt loaded at all hero camera positions.
    - `hero_teufelsbruecke_gorge` relocated to open downstream gorge `(285.0,-6952.0)` eye `+3.8m`, `hdg=219.2°`, `pitch=11.5°`, `vfov=62°` (~27m back, zero rock occlusion).
    - `hero_aqueduct_oblique` at `(580.0,-7034.0)` eye `+8.5m`, `hdg=321.8°`, `pitch=-1.5°` and `hero_aqueduct_waterfall` at `(589.0,-7031.0)` eye `+6.5m`, `hdg=348.0°`, `pitch=-1.0°` unobstructed views of all 10 Roman arcade bays.
    - `hero_waterfall_cascade` at `(356.0,-6988.0)` eye `+5.5m`, `hdg=58.0°`, `pitch=-2.0°`, `vfov=62°`.
  - **Löwenburg Retaining Wall & Stock Struct Cleanup**:
    - Added curved weathered grey-tuff low retaining wall (`ParkWallTuffDE` + `LoewTuffTrimDE` coping) along SW moat approach `(457.5,-6585.5)->(487.2,-6570.2)`.
    - Added `clearStruct` boxes on `ks023_loewenburg_hero` entry suppressing procedural FSB `struct` wall tris on SW moat (`400_386.fsb`) and right background hillside (`400_387.fsb`/`401_387.fsb`).
  - **Plutogrotte Vault Lighting**:
    - Rebuilt east facade vault niches with flush `LoewTuffVaultDE` back planes, projecting `AqueductStoneDE`/`LoewTuffTrimDE` arch rings, jambs, keystones, lifted `PlutoDoorwayDE` inner doorways, and sculpted `RockGorgeLightDE` basalt pillars (dark pixels <25 lum dropped 28.5% -> 8.0%, p5 0 -> 23).


## Cycle 5 Architectural Upgrades (2026-12-19)
- **Loewenburg culling fix**: `ks023_loewenburg_hero` radius `95 -> 145 m`; mask extended `[392,544,-6588,-6484]`; `clearTrees` 2 boxes (hero); 19 framing trees with per-tree load radii `dist(c06)+16 m`.
- **Camera truth**: all 10 SV cameras use `refs/sv_camera_truth.json` world positions/headings/pitch + aspect-matched engine vfov (c01 16.2, c02 39.7, c03 36.6, c04 11.5, c05 37.8, c06 41.9, c07 46.9, c08 7.7, c09 45.8, c10 37.2); c06 photo-fitted `103.0/8.25/41.9`, c10 `87.5/10.75/37.2`.
- **South meadow foreground (c06/c10)**: curved low tuff retaining wall (`ParkWallTuffDE`, h 0.52 m) + clipped beech hedge + curved gravel path (`ParkGravelDE`) + clipped hedge belt along south curtain wall + red clay-tile-roofed Kavalierhaus (`KarClayRoofDE`/`KarPlasterDE`) with chimney, windows, gate piers & garden wall (collision box `loew_kavalierhaus`).
- **Aquaedukt**: alternating grey-buff ashlar bays/piers (`AqueductStoneDE` / `AqueductStoneMidDE`); 3-tier stepped chamfered rusticated pier plinths (`AqueductMossDE` waterline, mid ashlar, trim lip, 45° chamfer quoins, 4 sculpted moss-basalt boulder skirts); Teufelsbruecke mossy abutment bases.
- **Wasserfall & gorge**: 14 new stepped wet-basalt splash shelves (`RockWetDarkDE`/`RockBasaltDarkDE`), 4 extra sunlit NW/viewer-right gorge crag terraces, lifted rock tints (`RockGorgeDE 1.38/1.50/1.66`, `RockGorgeLightDE 1.20/1.16/1.10`, `RockBasaltDarkDE 1.06/1.16/1.30`), `clearTrees` 6 boxes on aqueduct entry, blocking native trees relocated, 2 tall native conifers at Eremitage c01 viewpoint (`(389.19,-6785.04)`, `(395.79,-6799.20)`, radius 60 m).
- **Classical ruins**: Apollotempel 7 travertine column stubs + 12 kerb stones; Eremitage 6 peristyle column stubs + 2 fallen drums + 10 kerb stones.
- **Tree load-radius policy** (`register_all`): hero framing trees keep per-tree radius; explicitly overridden framing conifers keep theirs; all other native trees compact 24 m (radius*1.15=27.6 m) so active landmark slots stay <= 16/72 at every QA camera.
- **Cycle 5 audit metrics**: 4 GLBs 2.425 / 2.447 / 2.059 / 1.487 MiB (tris 21260 / 19861 / 23902 / 14818); road_hits 0, levitation 0, wheel_sink 0, curb_wavy 0, mask_overlaps 0, baunatal_overlaps 0, sacred_THA 6/6, tree_close_outside 0, Cyrillic/SOF2/WebP/Draco 0.
- **Dark<25 lum headline fixes**: `hero_teufelsbruecke_gorge` 19.8% -> 4.0%; `hero_waterfall_cascade` 19.0% -> 2.6%; `sv_commons_06` mean lum 116 (keep spire silhouette at (0.44, 0.24) vs photo (0.40, 0.23)); `sv_commons_10` spire at (0.53, 0.17) vs photo (0.53, 0.14).

## Cycle 6 Architectural Upgrades (2026-12-20)
- **Warm buff/taupe Loewenburg stone**: `LoewTuffWallDE 1.07/1.02/0.93`, `LoewTuffMidDE 1.08/1.03/0.94`, `LoewTuffTrimDE 1.14/1.09/0.99`, `LoewTuffVaultDE 0.98/0.91/0.82`, `ParkWallTuffDE 1.06/1.01/0.93`; `AqueductStoneDE 1.07/1.05/1.01`, `AqueductStoneMidDE 0.90/0.89/0.87`. Rendered wall R-B: c10 keep 143,125,101 (+42), c06 keep 113,98,79 (+34), oblique tower +43.
- **Sector-owned autumn golden-beech asset**: `build/make_autumn_beech_glb.py` generates `docs/game_assets/landmarks/ks023_tree_autumn_beech_lod1.glb` (0.464 MiB) from `tree_broadleaf_lod1.glb`: recoloured foliage PNG (R 145-265 / G 117-217 / B 46-112 sRGB before clamp; warm vertex colours `COLOR_0` multiplier 1.00/0.86/0.54); materials `AutumnCanopyDE` (MASK, doubleSided, rough 0.88) + `AutumnTrunkDE`; audit passes with 0 baked-tree tokens.
- **Hero framing tree layout** (`build_loewenburg_hero` `tree_pts`, 24 trees): left framing linden/oak (5), right golden-beech wall 13 `autumn_beech` instances at (460,-6496 s2.0), (488,-6482 s1.95), (496,-6466 s2.15), (502,-6490 s1.85), (518,-6496 s1.75), (508,-6474 s2.0), (524,-6462 s2.15), (438,-6502 s1.55), (458,-6490 s1.65), (436,-6510 s1.55), (465,-6485 s1.65), (498,-6495 s1.6), (466,-6499 s1.75); tall eastern-ridge conifer (471,-6505 s2.0); low ridge trees (528,-6510 conifer, 529,-6560 oak, 533,-6535 linden, 539,-6548 conifer, 426,-6602 oak). Removed old dense right-wall trees (444,-6527),(450,-6521),(462,-6518).
- **`clearTrees` extended on `ks023_loewenburg_hero`** (6 boxes total): added `[408..421,-6540..-6527]`, `[464..476,-6516..-6504]`, `[500..545,-6512..-6480]`, `[510..542,-6480..-6455]`.
- **`register_all` species fix + autumn mapping**: derive species from GLB basename; `autumn_beech` -> `landmarks/ks023_tree_autumn_beech_lod1.glb`. Registered tree mix now 95 linden / 112 oak / 49 conifer / 13 autumn_beech = 269 trees; 273 sector entries total.
- **Cycle 6 QA cameras**: c02/c03/c04/c05/c07 hour 7.5; c06 vfov 41.9 -> 39.5; `hero_loewenburg_oblique` (432.0,-6572.0) eye 20.0, hdg 110.0, pitch 2.0, vfov 56.0, hour 15.5.
- **Cycle 6 audit metrics**: 4 main GLBs 2.403 / 2.426 / 2.038 / 1.466 MiB (verts 42,671 / 40,849 / 48,832 / 28,555; tris 21,260 / 19,861 / 23,902 / 14,818); road_hits 0, levitation 0, wheel_sink 0, curb_wavy 0, mask_overlaps 0, baunatal_overlaps 0, sacred_THA 6/6, tree_close_outside 0, Cyrillic/SOF2/WebP/Draco 0, baked trees 0; extra sector GLB `ks023_tree_autumn_beech_lod1.glb` 0.464 MiB (13 instances verified road/lev/sink/curb = 0).
- **Headline metrics**: c04 mean 43.8 -> 95.9; c05 dark<25 10.9% -> 1.9%; c06 right band green 26% -> 3%, olive/ochre 8% -> 41%, dark<25 8.9% -> 7.5%; c10 right band sky 1% -> 25%, green 65% -> 0%, dark<25 25% -> 7%; hero_loewenburg_oblique dark<25 14.2% -> 4.3%.

### Cycle 7 Additions (2026-12-20)
- **Autumn Beech GLB**: brighter golden-ochre foliage ramp (r 242+13t, g 174+56t, b 72+66t), alphaCutoff 0.56, spherical crown normals pre-baked (0.35–0.65 outward radial), PBR roughness 0.88; file size 0.4183 MiB.
- **Loewenburg ridge trees**: far-right beech shifted (465,-6492 s1.85); c06/c10 afternoon lighting hour 15.0.
- **Teufelsbruecke corridor**: SE flank crags moved outside downstream viewing corridor (|u|>=10 m), NW crags lowered below deck skyline; bridge SV c04 camera (298.0,-6965.0) eye 1.4 hdg 222.0 p 10.0 vfov 11.5.
- **Eremitage c01**: foreground oak (382,-6790) removed, framing conifer at (388,-6782), 4 apolloberg foreground trees excluded in x 394..411, z -6784..-6767.
- **Root counts (Cycle 7)**: 264 trees (93 linden, 109 oak, 49 conifer, 13 autumn_beech) + 4 GLBs = 268 entries.

### Cycle 8 Additions (2026-12-20)
- **Teufelsbruecke under-arch**: removed 5 large RockWetDark/RockBasaltDark blocks; 3 tapered stream-level splash shelves remain (g_gy+0.9..1.05); riverbed ledge 21x5.4 -> 14.5x4.2 (taper 0.60); lifted RockWetDarkDE (0.27/0.285/0.305), RockBasaltDarkDE (1.24/1.34/1.46), TeufelIntradosDE (0.88/0.84/0.76).
- **Autumn/cool beech GLBs**: autumn ramp r 244+11t, g 164+54t, b 68+62t (0.4148 MiB, 10 instances); new cool grey-green `ks023_tree_cool_beech_lod1.glb` (0.4162 MiB, cool ramp r 148+36t, g 162+42t, b 132+48t, 3 instances at (502,-6490),(518,-6496),(498,-6495)).
- **Loewenburg slate & gorge lifts**: LoewRoofSlateDE 0.30/0.29/0.31 -> 0.42/0.41/0.43; LoewSlateDarkDE 0.030/0.036/0.047 -> 0.058/0.066/0.080; RockGorgeDE tint (1.52,1.64,1.78); TeufelIntradosDE 0.88/0.84/0.76.
- **hero_aqueduct_oblique**: added aqueduct clearTrees box [545..565,-7074..-7046] removing 4 stock trees; camera unchanged (580,-7034 eye 8.5 hdg 321.8).
- **hero_teufelsbruecke_gorge**: eye 3.8 -> 4.2 m (285.0,-6952.0); closer position rejected (darker).
- **Root counts (Cycle 8)**: 264 trees (93 linden, 109 oak, 49 conifer, 10 autumn_beech, 3 cool_beech) + 4 GLBs = 268 entries.

### Cycle 9 Additions (2026-12-20)
- **Wasserfall foreground cascade (`build_aqueduct_waterfall`, `wf_side`)**: rebuilt as 8-station terrain-hugging riffle from (306.9,-6967.4) to (305.2,-6978.6); each station = 3 wide low overlapping ledges (flank `RockGorgeLightDE`/`RockMossBasaltDE` + central `RockWetDarkDE`/`RockBasaltDarkDE`, tops gy+0.05..0.25, skirt 1.5-1.9 m) + 2 smaller toe stones; two curved white-water braids per step (main `WaterFallDE`/froth + side `WaterFallFrothDE`), final sheet into pond at gy 340.72. Base waterfall chute walls/sills also narrowed & tapered (`n_sides` 6-8). `sv_commons_09` hour 7.5.
- **Loewenburg ridge trees**: tall conifer shifted (471,-6505 s2.0) → (480,-6493 s1.80); 10 autumn_beech at (465,-6492 s1.85), (488,-6482 s1.95), (496,-6466 s2.15), (508,-6474 s2.00), (524,-6462 s2.15), (438,-6502 s1.55), (458,-6490 s1.65), (436,-6510 s1.55), (465,-6485 s1.65), (466,-6499 s1.75); 3 cool_beech at (502,-6490 s1.95), (518,-6496 s1.85), (498,-6495 s1.70).
- **Sector-owned beech GLBs**: autumn ramp r 244+11t, g 157+52t, b 64+58t (0.4123 MiB); cool ramp r 138+34t, g 162+40t, b 166+42t with vertex colours 0.86/0.98/1.00 (0.4114 MiB); both retain alphaCutoff 0.56, roughness 0.88, spherical crown normals.
- **Gorge / rock material lifts**: TeufelIntradosDE (1.04,0.99,0.90); RockGorgeDE (1.63,1.75,1.89); RockGorgeLightDE (1.29,1.25,1.18); RockBasaltDarkDE (1.37,1.47,1.58); RockMossBasaltDE (0.98,1.13,0.90); RockWetDarkDE solid (0.31,0.325,0.345).
- **Apolloberg valley detail (`build_apolloberg_midpark`)**: new `ValleyPlasterDE` solid mat (0.95,0.84,0.68); 3 valley farmhouses at (478.5,-6737 yaw18), (489.5,-6744.5 yaw-14), (503.0,-6726 yaw26) (~3.8x3.0, walls 2.8-3.0 m, KarClayRoofDE gables, dark window strips, collision boxes) + 9 registered valley trees on ridge crests x 462..516.
- **Root counts (Cycle 9)**: 273 trees (98 linden, 113 oak, 49 conifer, 10 autumn_beech, 3 cool_beech) + 4 GLBs = 277 entries. GLBs: 2.4115 / 2.5404 / 2.0384 / 1.6085 MiB (verts 42671 / 43041 / 48832 / 28897; tris 21260 / 20877 / 23902 / 14986).
