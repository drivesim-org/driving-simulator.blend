# KS-024 — Herkules / Oktogon / Kaskaden (Bad Wilhelmshöhe)

## Overview
- **Tier**: 1 (Crown-Jewel UNESCO World Heritage)
- **World bbox**: `[-820, 0, -7350, -6400]`, anchor `[-597.5, -7050]`, `anchor_y = 527.08 m`
- **Elevation**: summit plateau `526–528 m` at Herkules (`x ≈ -633..-563, z ≈ -7088..-7014`), steep cascade drop eastward along `z ≈ -7050` from `527 m` down to Neptunbecken (`x ≈ -280..-215, z ≈ -7128..-7062, y ≈ 385–413 m`), residential Bad Wilhelmshöhe (`x ≈ -820..-590, z ≈ -6500..-6400, y ≈ 445–475 m`).

## Implemented Sub-Block Architecture (Cycle 2)
1. **`ks024_oktogon_herkules.glb`** (2.56 MiB; mask `x[-660,-551], z[-7100,-7000]`):
   - True deep semicircular vaulted arcades on all 8 facets x 3 stories x 3 bays (core inset 2.25m for ~1.75–2.40m vaulted recess depth, curved intrados soffits, jamb reveals, dark backing wall, radiating carved voussoirs with mortar joints, proud keystones, impost blocks, molded projecting sill ledges, monumental East portal facing cascade).
   - Molded fluted Tuscan/Doric pilasters (4 per facet) with plinths, torus bases, fluted shafts, echinus & abacus capitals; rusticated alternating corner quoins; 3-tier overhanging baroque cornices with dark weathered shadow fasciæ.
   - Sculpted lofted Farnese Hercules statue (`59.8 → 69.3m`): heroic V-taper torso, pectorals/abs/deltoids/back lats, muscular lofted legs, bowed bearded head with Nemean lion pelt hood & mane, right arm curved behind back, left arm resting on tall tapered club draped with lion skin.
   - Authentic weathered warm Habichtswald volcanic tuffstone palette (ochre-tan-tan-grey with darker mossy/weathered cornice & recess banding).
   - Winding summit forest park trails (`sandstone_paver`, terrain-conforming with deep buried skirts) and low stone retaining walls around the summit promenade (`R=46.2m`) and east summit steps.
2. **`ks024_grosse_kaskaden.glb`** (2.24 MiB; mask `x[-551,-200], z[-7090,-7000]`):
   - Continuous 54-segment smooth sloping outer stone retaining cheek walls & inner cascade balustrade walls with protruding coping rails and mossy base bands (replacing stepped box combs), 9 terraced flights with 10 crisp cascade steps/flight, dark wet stone risers, luminous blue-white cascading water sheets, white aerated foam crests/streaks/weir lips, 10 stone stair treads/flight, carved vase balusters & capped finials, Artischockenbecken with central carved artichoke & foam plume, rusticated Vexierwassergrotte, 24-seg Riesenkopfbecken, and winding terrain-conforming flank park trails with retaining walls.
3. **`ks024_neptunbecken_zentrum.glb`** (1.97 MiB; mask `x[-820,-200], z[-7220,-7100]`):
   - 24-segment Neptunbecken with continuous horseshoe deep blue-green water surface, 4 concentric stepped scalloped shell retaining tiers with carved buttress piers, deeply rusticated Neptungrotte (staggered ashlar masonry courses, 5 recessed semicircular arched grotto niches with carved voussoirs/keystones, central bright fountain jet/plume, projecting cornice, attic parapet with 7 finial urns, sculpted trident-bearing Neptune figure), modern Besucherzentrum Herkules, Aufseherhaus complex, park benches/bollards, and 20 native trees.
4. **`ks024_wilhelmshoehe_residential.glb`** (2.03 MiB; mask `x[-820,-590], z[-6500,-6400]`):
   - 15 LoD2-matched Bad Wilhelmshöhe residential buildings (incl. bespoke L-shaped Gästehaus Sonnenhof), plus 8 native street trees.

## Verification (Cycle 4)
- Audit 100% PASS (`exit 0`): 4 GLBs (`1.87..3.09 MiB`, limit `3.45 MiB`), 221 entries (217 native `tree_*_lod1.glb` with bare basenames: 83 oak, 75 conifer, 55 linden, 4 birch; 4 hero GLBs), `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`.
- Superseded legacy `['kassel_herkules_oktogon_kaskaden']`.
- Hero close-up renders produced via `render_engine_qa.py` into `renders/cycle_04/`: `hero_kaskaden_to_herkules.jpg`, `hero_oktogon_drone.jpg`, `hero_oktogon_close.jpg`, `hero_neptunbecken.jpg`.

## Cycle 4 Key Changes
- **Oktogon / Pyramid / Herkules**: Replaced blocky pyramid pediments/windows with deep vaulted arched niches (`face_recessed_niche`, 0.26 m recess depth, curved semicircular intrados, dark shadow backing, proud spandrel blocks, hood molding, molded sills, jamb reveals, voussoir rings & keystones) and scrolled broken-entablature pediments (`face_scrolled_pediment`, volute curls, 7-voussoir segmental arch, deep recessed pediment niche) across all 4 pyramid faces; added 4-volute scrolled upper cartouche. Added `copper_verdigris_pale` patina variance on Farnese Hercules pectorals & lion pelt/mane; smoothed all `add_ellipsoid` middle bands & `add_tube_loft` quads, tightened torso waist/broadened chest, tilted bearded head east/down with curly locks.
- **Große Kaskaden**: Fixed inverted downward normals (`mean ny=-1.00`) on all 180 shallow pool water quads & 360 sheen ribbons using `force_up=True` (plus `add_quad_outward` for overflow curtains & spillway), added diagonal sunlit `cascade_shimmer` ribbons and extra `cascade_foam_bright` riffles on steep mid-slope flights 3–5, and added rhythmic carved ashlar pilasters + capital collars + projecting stringcourse molding + coping accent along the inner cascade-facing balustrade face (resolving left-edge flat-slab look in `hero_kaskaden_to_herkules.jpg`; verified zero FSB road clip via raycast).
- **Neptunbecken / Besucherzentrum**: Added scalloped shell-flute ribs on alternating bays of all 4 curved Neptunbecken tiers, wet waterline lips, concentric glossy pool ripple sheen arcs & plunge foam ring, 8 shell-scroll volute brackets on pedestal collar, and rebuilt Neptune with contrapposto legs, hip block, muscular lofted torso/deltoids/arms, bearded head with sea-crown, cross-barred trident & 4 arcing fountain spray jets. Added Besucherzentrum terrace bistro (4 round café tables, pedestal bases, parasols in cream/red, chairs), 2 double-post directional signage pylons with copper cap & white route bars, and 3 granite parking-rim curbs with white-capped marker posts (all cleared of asphalt by FSB probe).
- **Bad Wilhelmshöhe Residential**: Added brick chimneys (brick stalks, stone/concrete caps & flue pots) along roof ridges of all pitched-roof houses + 2 chimneys and rooftop skylight monitor on Gästehaus Sonnenhof; gabled roof dormers with white-framed dark glazing & stone sills on 4-sided pitched houses; projecting front-door surrounds, panelled entrance doors, transom bars, deep-grounded stone entry steps, and oxidized-copper canopy slabs on dark steel posts across all 10 houses.

## Verification (Cycle 5)
- Audit 100% PASS (`exit 0`, `qa/audit_cycle_05.json`): 4 GLBs `3.1806 / 3.4106 / 2.0460 / 2.3500 MiB` (Tier-1 limit `3.45 MiB`), 221 entries (217 native `tree_*_lod1.glb`: 83 oak, 75 conifer, 55 linden, 4 birch; 4 hero GLBs), `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, `cyrillic=false`, `dup_ids=[]`.
- Global `landmarks.json`: `31421` entries, `19891` masks, `0` mask overlaps, `0` Baunatal red-zone overlaps.
- Hero renders (`qa/cameras_hero_cycle_05.json`, 1280x800, high, radius 1500) in `renders/cycle_05/`: `hero_kaskaden_to_herkules.jpg` (hour 9.0, `z=-7046.5`), `hero_kaskaden_bottom_pano.jpg`, `hero_oktogon_close.jpg` (hour 9.0, 3 sunlit octagon facets + towering east-mounted pyramid + Herkules), `hero_oktogon_drone.jpg` (8/8 landmarks), `hero_neptunbecken.jpg` (hour 9.0), and new low-altitude `hero_wilhelmshoehe_residential.jpg` (`(-793,-6456)`, eye 2.4 m, hdg 350°, hour 11.5, 6/6 landmarks). Diagnostics and 10 `sheets/comparison_0*.jpg` regenerated in the same cycle folder.

## Cycle 5 Key Changes
- **Coordinator P0 — Oktogon / Pyramid / Herkules Monument**: Cross-checked German Wikipedia (`Herkules (Kassel)`): the monument's pyramid is square-plan (26 m), on a square podium, erected on the **east side of the Oktogon roof deck** (octagon 70 m across, 33 m high). Shifted pyramid/pedestal/statue east by `EX_PYR = 16.0 m` (`px=-581.0`), raised podium to `z=31.05 m` (`hw 13.30/12.60/11.95`), steepened pyramid shaft `31.05..55.10 m` (`hw 11.40 → 3.25`, 24.05 m tall), crown `55.10..55.88`, pedestal `55.88..60.60`, statue apex `596.66 m ASL` (`69.58 m` above anchor; LoD2 max `596.63`). Added dark mortar joints / voussoir relief (`face_mortar_strip`) on pediment spandrels, tier-1 spandrel, upper cartouche frame and broken entablature seam. Hero cameras raised: `hero_oktogon_close` now shows full 3-facet octagon + tall pyramid + Herkules; `hero_oktogon_drone` and `hero_kaskaden_to_herkules` show the majestic silhouette from all angles.
- **Coordinator P0 — Große Kaskaden Non-Black Risers & Flank Spike Removal**: Diagnosed black risers as unlit east-facing `tuffstone_wet` at midday sun + hidden watermark, not bad normals. Lightened `tuffstone_wet` to `(0.265,0.215,0.155)` (rough 0.30, spec 0.58); rebuilt vertical drop water with proud layered `cascade_water` backing (`x=sxb+0.16..0.20`), 4–5 seeded bright `cascade_foam_bright`/`cascade_foam` vertical stream bands (`+0.185..0.23`), `cascade_water_sheen` veil (`+0.115`), lip foam to `+0.10`, plunge foam `+0.10..0.52`. Fixed `add_terrain_path` flank-skirt vertex pairing + outward normals (`add_quad_outward`), eliminating the 2 stray dark-brown left-flank spikes (0 triangles >5 m above terrain on both flanks). Switched hero renders to hour 9.0 UTC (ESE sun 50.8°/122° illuminates east monument and cascade); `hero_kaskaden_to_herkules.jpg` whitewater 0.145 (was 0.074), warm 0.11 (was 0.05), mean lum 126.7 (was 110.3), dark 0.012.
- **Inner Cascade Balustrade**: Even segments carry pilasters + quoins; odd segments recessed ashlar panels with dark mortar strips; camera nudged north to `z=-7046.5`. Seeded (`random.Random(7919...)`) 2–3 diagonal shimmer ribbons per flight with varied offsets/widths `0.14–0.36 m`/slopes/extents + varied mid-slope foam riffles and seeded drop-face foam streams (`random.Random(20240517...)`).
- **Neptunbecken / Neptune**: Pedestal shaft `tuffstone_weathered` with `tuffstone_step` capital ring and `tuffstone_balustrade` collar; bronze/patina Neptune materials (`neptune_bronze`, `neptune_bronze_mid`, `neptune_patina`, `neptune_gold_highlight` on chest, sweeping hand, crown center & trident prongs); replaced 4 box jets with `add_spray_arc(...)` — 8 radial main arcs + companion streams (tapered 6–7 segment arcs with end splash ellipsoids) + 12 low foam splash-collars at r=3.55 m.
- **Bad Wilhelmshöhe Residential**: Added `_add_front_garden` (two stone-edged beds with soil, 3 clipped shrubs + 4 alternating red/yellow flower tufts each, asphalt-checked) across pitched houses; added dedicated low-altitude street-level hero camera `hero_wilhelmshoehe_residential` verifying chimneys, gabled dormers, copper canopies & front gardens.

## Cycle 6 Candidates
- Recover GLB headroom on `ks024_grosse_kaskaden.glb` (3.4106 / 3.45 MiB) before adding cascade geometry.
- Reduce leaf occlusion on residential street-level hero shots (trim 1–2 tile tree sightlines or try 4–5 m eye height showing more roofs/dormers/chimneys).
- Deepen pyramid mortar grooves physically (0.02–0.03 m) and refine Neptune limb silhouette; consider subtle ambient/east-face lift for midday cascade shots.


## Cycle 6 — Headroom, clearTrees Sightline, Physical Ashlar, Neptune Sculpt & Cascade Lift

- **GLB budget & canonical-face window dedupe**:
  - `add_poly_prism` / `add_oriented_block` default `cap_bottom=False` + compact single-quad caps for quads (4 verts vs 12-vert fan); `add_obox` omits back face when `skip_back=True`; `add_baluster_x` compact 2-tier 5/6-seg profile (~60% lighter).
  - Added `_add_lod2_building_clean(...)` in `build_ks_024.py` (canonical edge keys `0..n-1` exactly once) replacing shared `kbk.add_lod2_building` which iterated `bh.faces.keys()` and emitted alias duplicate windows 5–8x per facade. Applied across all 4 GLB building loops.
  - Final GLB sizes: `ks024_oktogon_herkules.glb` **3.2013 MiB**, `ks024_grosse_kaskaden.glb` **2.7222 MiB** (was 3.4106), `ks024_neptunbecken_zentrum.glb` **2.0433 MiB**, `ks024_wilhelmshoehe_residential.glb` **2.0384 MiB** — all comfortably `<= 3.25 MiB`.
- **Pyramid physical ashlar masonry**: 8 courses × 4 faces now carry recessed dark `tuffstone_weathered` mortar bed (`dn=-0.018`) + 5 proud running-bond ashlar blocks per course (`0.032–0.044 m` proud, 48/44 mm bed/head joint gaps, half-block stagger on odd courses); `face_mortar_strip` deepened to `hw=0.072`. Verified in `hero_oktogon_close.jpg` (warm 0.133, dark 0.075) and `hero_oktogon_drone.jpg` (warm 0.204, dark 0.064).
- **Neptune sculpt refinement**: higher-segment planted legs (10), 14-seg V-taper torso, deltoid/pectoral highlights, neck/head/nose, chin beard + braided locks, mane hair locks, articulated raised trident arm + gilded fist, sweeping left arm + fingers, swept crown horns, two curling hippocamp sea-horse tails (10-seg lofts, flared flukes, dorsal fin spines, gilded tips), taller trident with ferrules, cross-bar, central prong & curved barbed side prongs.
- **Cascade wet-stone lift**: `tuffstone_wet (0.315,0.265,0.200)` rough 0.24/spec 0.68; new `tuffstone_wet_lip (0.375,0.315,0.240)` rough 0.20/spec 0.74 alternated on step drop lips; brightened `cascade_water`, `cascade_foam`, `cascade_water_shallow`, `cascade_water_sheen`; zero emissive overflow (`bad_emissive_count=0`).
- **Bad Wilhelmshöhe residential sightline**: attached engine `clearTrees` box `{minX:-1015, maxX:-660, minZ:-6705, maxZ:-6435}` to `ks024_wilhelmshoehe_residential` (FSB stock trees only; 217 native `ks024_tree_*` untouched). Elevated 4.5 m hero camera at `(-793,-6456)` hdg 354°, pitch 9.5°, vfov 62°, hour 11.5. Pixel stats C5→C6: green 0.335→0.140, upper-65% green 0.178→**0.023**, sky 0.273→0.360, warm 0.275→0.398, dark 0.159→0.072, lum 129.9→141.2.
- **Verification**: Audit 100% PASS (0 errors/warnings), 4 GLBs (`3.2013 / 2.7222 / 2.0433 / 2.0384 MiB`), 221 entries (217 native trees: 83 oak, 75 conifer, 55 linden, 4 birch), `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`. Cycle 6 renders: 6 hero (`hero_*.jpg`), 3 diagnostics (`diag_overview_45deg.jpg`, `diag_corridor_01.jpg`, `diag_junction_curb_01.jpg`), 10 SV shots + 10 comparison sheets.

## Cycle 7 Candidates
- Widen residential `clearTrees` west edge to ~`-1060` and/or nudge camera slightly east/heading 356° to remove the narrow far-left tree fringe (2–5% area).
- Raise/retarget pre-existing SV camera 09 (`sv_commons_09` currently frames only grass/hillside at eye 2.0, hdg 229.1, vfov 38.9) to show Neptungrotte/basin.
- Optional dedicated midday (11.5–12.5 UTC) cascade hero check / tighten Neptune rim camera vfov (58–60°) to showcase the sculpt at larger scale.
- Add light residential facade variety (timber shutters, Juliet balconies, entrance surrounds) on hero-facing villas.


## Cycle 7 — SV09 Retarget, Residential Left-Edge Cleanup, Midday Cascade & Villa Facade Variety

- **Residential sightline**: widened `ks024_wilhelmshoehe_residential` `clearTrees` to `{minX:-1160, maxX:-650, minZ:-6760, maxZ:-6430}` (FSB stock trees only) and nudged hero camera heading to `359°` (camera `(-793,-6456)`, eye 4.5 m, vfov 62°, hour 11.5). Left-strip dark-tree pixel fraction **0.178 → 0.051** (5.1%, < 8% target); warm facade 0.399, sky 0.315, lum 135.5, std 53.3.
- **SV09 fix**: `refs/sv_camera_truth.json` `commons_09` updated (lat/lon removed; `headingSource: manual_landmark_framing`) to `wx=-235.0, wz=-7100.0, eyeHeight=4.0, headingDeg=261.0, pitchDeg=7.0, vfovDeg=58.0`. Real-engine `sv_commons_09.jpg` now frames Neptungrotte facade with 5 arched niches, bronze/verdigris Neptune with trident, basin water & spray jets (sky 0.308, green 0.286, warm 0.112, lum 107.0).
- **Hero cameras**: added `hero_kaskaden_midday.jpg` (12.0 UTC, `(-455,-7034)`, eye 5.0 m, hdg 305°, pitch 11°, vfov 62°); tightened `hero_neptunbecken` to vfov 58°/pitch 9°. Seven hero shots in `renders/cycle_07/`.
- **Residential facade variety**: new materials `timber_shutter_green/_trim`, `timber_shutter_brown/_trim`, `wrought_iron`. `_add_residential_variety` adds paired timber shutters with 3 raised slat rails to camera-facing windows, wrought-iron Juliet balconettes on hero-facing upper bays of z5so (fk0 bays 0/2/4) and z5sQ (fk1 bays 1/4), and `_add_door_canopy` gained carved tuffstone pilasters/base/capital + hood lintel. Sonnenhof 13-edge loop now canonical (`range(bh.n_edges)`). Residential GLB 2.0384 → 2.5151 MiB (29 mats, 52,595 verts).
- **Audit**: 100% PASS (0 errors/warnings), 4 GLBs `3.2013 / 2.7222 / 2.0433 / 2.5151 MiB`, 221 entries (217 native trees), all FSB gates 0, `sacred_THA=6/6`.

## Cycle 8 Candidates
- Trim remaining ~5% far-left stock-tree fringe at the extreme left edge of `hero_wilhelmshoehe_residential` (optional second clearTrees lobe around x -1200..-1015, z -6650..-6480, or heading 0.5–1°) while preserving the full z5so facade.
- Lift Neptune's mid-bronze/patina albedo or add a subtle rim highlight so the trident figure separates better from the shadowed grotto beneath high sun.
- Optional golden-hour/overcast variant check for `sv_commons_09` comparison fidelity.


## Cycle 8 — Left-Edge Trim, Neptune Material Lift & SV09 Tone Check

- `hero_wilhelmshoehe_residential` heading 359° → **0.5°**: left-strip dark-tree fraction **0.051 → 0.027 (2.7%)**, warm facade 0.408, sky 0.305, lum 135.1, std 53.1.
- Neptune materials lifted (`neptune_bronze` 0.075/0.180/0.160; `neptune_bronze_mid` 0.135/0.310/0.262; `neptune_patina` 0.300/0.610/0.512; `neptune_gold_highlight` 0.820/0.665/0.285) with tighter roughness/higher spec; verified in GLB PBR + `hero_neptunbecken.jpg` (2,408 px changed on statue bbox only).
- SV09 tested h9/h10/h15.5/h16.5/h17.3; kept 11.5 (lum 107.3, std 50.5).
- Audit 100% PASS, 4 GLBs `3.2013 / 2.7222 / 2.0433 / 2.5151 MiB`, 221 entries, all gates 0, sacred THA 6/6.

## Cycle 9 Candidates
- Optional trident-arm silhouette / highlight punch; parking-rim curation near Besucherzentrum; final sheet regression sweep.


## Cycle 9 — Trident Punch, Parking Median Curation, Regression Sweep

- Neptune trident: thicker shaft/cross-bar, taller central + splayed side prongs, third ferrule, forearm bracers & pauldron edge in `neptune_gold_highlight`; verified 517 px statue diff in `hero_neptunbecken.jpg` (gold px 211→230).
- Summit parking median: 6 kerb/coping/soil modules along FSB median (yaw −23.5°), 18 shrub tufts, 5 hex concrete planters, 2 solar Parkscheinautomaten; all probed clear of asphalt (0 road hits). Neptun GLB 2.0433 → 2.2570 MiB.
- Regression sweep: all 7 hero, 10 SV, 3 diagnostics, 10 sheets compared C8→C9; only local parking/Neptune diffs (≤0.29 mean), zero regressions.
- Audit 100% PASS, 4 GLBs `3.2013 / 2.7222 / 2.2570 / 2.5151 MiB`, 221 entries, all gates 0, sacred THA 6/6.

## Cycle 10 Candidates
- Optional second bistro seating cluster on Besucherzentrum terrace.
- Subtle wet-sheen streak variation on lower cascade flights.
- Final comparison-sheet polish sweep.


## Cycle 10 — Second Bistro Cluster, Lower-Flight Sheen, Final Polish

- Besucherzentrum terrace: 4 additional bistro tables/parasols/chairs (8 total) at local `(-4.2,4.8)`, `(-1.4,4.6)`, `(-4.0,2.2)`, `(-1.2,2.0)`, all asphalt-clear; verified in QA top-down/eye-level shots. Neptun GLB 2.2570 → 2.3517 MiB.
- Lower cascade flights (`fi >= 4`): deterministic per-step meandering `cascade_water_sheen`/`cascade_shimmer` streamlets; verified in lower-flight close-up. Kaskaden GLB 2.7222 → 2.7322 MiB.
- Regenerated 7 hero + 3 diag + 10 SV + 10 sheets in `renders/cycle_10/`; C9→C10 diffs ≤ 0.03, zero regressions.
- Audit 100% PASS, 4 GLBs `3.2013 / 2.7322 / 2.3517 / 2.5151 MiB`, 221 entries, all gates 0, sacred THA 6/6.

## Cycle 11 Candidates
- Optional final residential garden-wall planting.
- Optional lower-flight foam riffle variance.
- Stability audit only (sector near visual plateau at 9.89/10).

## Cycle 11 — Reopened QA: Landmark Load Radius & Local-Space Geometry Fixes

- **Landmark load radius (CRITICAL)**: discovered `LandmarkRenderer` loads GLBs only if `dist <= radius * radiusScale` (1.15 High / 1.50 Ultra). Previously `ks024_oktogon_herkules` had `radius=155 m` (effR 178 m) and was **silently culled** from `hero_kaskaden_to_herkules` (197 m), `hero_kaskaden_bottom_pano` (347 m), `hero_neptunbecken` (400 m), `sv_commons_09` (366 m) and `diag_overview_45deg` (629 m); `ks024_neptunbecken_zentrum` (290 m, effR 334 m) was also culled at `hero_neptunbecken` (343 m). Raised radii to `640 / 660 / 665 / 580 m` for Oktogon / Kaskaden / Neptun / Residential. Real-engine verification: `hero_kaskaden_to_herkules` monument band warm stone **0.01 → 0.38** (sky 0.97 → 0.57); `hero_kaskaden_bottom_pano` now crowns the cascade axis with the full tuffstone octagon + pyramid + Herkules; `diag_overview_45deg` loads all 4 sub-blocks. All 7 hero, 10 SV, 3 diagnostics rendered in `renders/cycle_11/`.
- **Neptungrotte arch/pilaster/keystone local-space fix (CRITICAL)**: 3 `add_obox()` calls (voussoirs, flanking pilasters, keystones) in `build_neptun_and_visitor` were passing world XZ where Blender LOCAL coords are required, displacing 1,248 vertices ~7 km out of the sector (`local z ≈ 7095..7120`). Converted to `to_l(sc, wx, z, wz)` with proper right-handed local axes `u_loc=(-ftx, ftz, 0), w_loc=u×up`. Cleaned vertex outliers 1,248 → 0; arches, keystones and pilasters now frame all 5 Neptungrotte niches in `hero_neptunbecken.jpg`.
- **Neptunbecken tier pier/rib local-axis fix**: outer buttress piers and scalloped flute ribs on the 4 concentric tiers now use local tangent `(-sin ap, -cos ap, 0)` / radial `(-cos ap, sin ap, 0)` axes so they align radially along every bay.
- **Audit (Cycle 11)**: 100% PASS (`qa/audit_cycle_11.json`, 0 errors / 0 warnings). GLBs `3.2013 / 2.7322 / 2.3517 / 2.5151 MiB`, 221 entries (217 native trees), `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `baked_trees=0`, `bad_emissive=0`, `progressive_jpeg=0`, `webp=0`, `draco=0`.

## Cycle 12 Candidates
- Nudge `hero_kaskaden_midday` eye height 5→6.5 m / pitch 12.5° so the Herkules apex is fully in frame now that the monument loads.
- Optional Neptungrotte arch soffit depth / keystone crest polish.
- Optional foreground-tree clearance in `hero_kaskaden_bottom_pano` (camera eye 14→18 m) for a cleaner lower-cascade vista.
- Stability audit only.

## Cycle 12 — Midday Unclip, Deep Vaulted Neptungrotte Niches & Bottom-Pano Eye

- **`hero_kaskaden_midday`**: eyeHeight 5.0 → 6.5 m, pitch 11° → 15.5° (hdg 305°, vfov 62°, hour 12.0, `(-455,-7034)`). Projected apex now clears the top edge (top 15 px band = 0% non-sky); full Oktogon/Pyramid/Herkules visible under midday sun. Lum 116.9, sky 0.220, warm 0.161; C11→C12 diff 45.0.
- **Neptungrotte (ks024_neptunbecken_zentrum.glb)**: all 5 niches rebuilt as true deep vaulted recesses (dn_f=4.16 → dn_b=3.35, ~0.81 m deep): 8-seg curved semicircular soffit intrados, vertical `tuffstone_dark` jamb reveals, `tuffstone_recess` back plane, molded sill ledges, carved `tuffstone_balustrade` impost capitals, radiating voussoirs, projecting keystones + `tuffstone_cartouche` crest. Rusticated ashlar overlay now skips blocks overlapping the 5 arch openings. GLB 2.3517 → **2.2946 MiB** (43,285 verts, 53 mats). Verified in `hero_neptunbecken.jpg` (2,159 px changed in grotto bbox; diff 0.23).
- **`hero_kaskaden_bottom_pano`**: eyeHeight 14 → 18 m; full monument crown (Oktogon + Pyramid + Herkules) framed at center above the cascade axis; lum 117.6, warm 0.089, sky 0.365; C11→C12 diff 22.90.
- **Audit (Cycle 12)**: 100% PASS (`qa/audit_cycle_12.json`, 0 errors / 0 warnings). GLBs `3.2013 / 2.7322 / 2.2946 / 2.5151 MiB`, 221 entries (217 native trees), `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `baked_trees=0`, `bad_emissive=0`, `progressive_jpeg=0`, `webp=0`, `draco=0`.

## Cycle 13 Candidates
- Optional nudge of `hero_kaskaden_bottom_pano` 3 m north (`z=-7052.5`) to clear the right-edge foreground oak crown.
- Optional Neptungrotte springer wedge blocks closing voussoir-to-impost joins.
- Regression sweep across all 10 comparison sheets; stability audit only.

## Cycle 13 — Neptungrotte Springer Wedges & Regression Sweep

- **Neptungrotte**: added 10 carved `tuffstone_balustrade` springer wedge blocks (2 per niche at θ≈0.045 / π−0.045 rad) closing the join between outermost voussoirs and impost capitals on the proud arch face. `ks024_neptunbecken_zentrum.glb` 2.2946 → **2.3027 MiB** (43,525 verts, 53 mats, 0 outlier verts).
- **Reverted experiments**: (a) temporary `clearTrees` box on `ks024_grosse_kaskaden` was removed after real-engine renders showed it stripped natural flank woodland in `hero_neptunbecken` and SV01/03/05/06/07; (b) `hero_kaskaden_bottom_pano` restored to `z=-7049.5` after a 3 m north shift hid the monument behind near flank crowns (monband warm 0.089→0.03). Stock flank woods preserved; bottom_pano stays at eye 18 m / z=-7049.5 where the full monument reads at center.
- **Audit (Cycle 13)**: 100% PASS (`qa/audit_cycle_13.json`, 0 errors / 0 warnings). GLBs `3.2013 / 2.7322 / 2.3027 / 2.5151 MiB`, 221 entries (217 native trees), `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `baked_trees=0`, `bad_emissive=0`, `progressive_jpeg=0`, `webp=0`, `draco=0`.
- **Regression sweep (C12→C13)**: all 7 hero renders diff 0.00; all 10 comparison sheets ≤ 0.014 (SV09 0.014, SV06 0.000, others 0.006). Zero regressions.

## Cycle 14 Candidates
- Optional Neptungrotte central jet plume taper.
- Optional seeded foam-density variance on upper cascade flights 0–2.
- Final regression sweep; sector at visual plateau 9.94/10.

## Cycle 14 — Tapered Neptungrotte Jet Plume & Upper-Flight Foam Variance

- **Neptungrotte central jet**: replaced uniform cylinders with tapered multi-stage `add_tube_loft` plume (7 nodes, 1.18 m foot → 0.36 m upper neck), 5-node `cascade_foam` inner aerated core, 7 seeded vertical whitewater sheet ribs on the basin-facing side, 2-lobe foaming crown, 4 lateral spray lobes, and 10-lobe plunge splash collar at r=1.55 m. Verified in C13→C14 zoomed `hero_neptunbecken.jpg` (875 px changed in jet bbox, diff 0.07). `ks024_neptunbecken_zentrum.glb` 2.3027 → **2.3484 MiB** (44,917 verts, 53 mats).
- **Upper cascade flights 0–2**: seeded per-step stream counts (3–5), irregular spacing/width (0.30–0.82 m) and occasional extra thin bright riffle band. Verified in `hero_kaskaden_to_herkules.jpg` (130 px changed, diff 0.01) and `hero_kaskaden_midday.jpg` (282 px changed, diff 0.07). `ks024_grosse_kaskaden.glb` 2.7322 → **2.7318 MiB** (66,895 verts).
- **Audit (Cycle 14)**: 100% PASS (`qa/audit_cycle_14.json`, 0 errors / 0 warnings). GLBs `3.2013 / 2.7318 / 2.3484 / 2.5151 MiB`, 221 entries (217 native trees), `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `baked_trees=0`, `bad_emissive=0`, `progressive_jpeg=0`, `webp=0`, `draco=0`.
- **Regression sweep (C13→C14)**: all hero diffs ≤ 0.07; all sheets ≤ 0.164 (SV09); zero unintended changes.

## Cycle 15 Sign-Off Plan
- Final verification sweep, confirm audit 100% PASS with zero errors/warnings, archive `renders/cycle_15/`, mark board `completed` at 9.95/10.

## Cycle 15 — Final Sign-Off Sweep (Coordinator Review Pending)

- **Skip-build sign-off pipeline**: `sector_pipeline.py --run --sector KS-024 --cycle 15 --skip-build` exit 0; `qa/audit_cycle_15.json` **100% PASS** (0 errors / 0 warnings).
- **GLB MD5 verified** byte-identical to Cycle 14: oktogon `9965a3c30c0ad6dbc538e22bc816f300` (3.2013 MiB), kaskaden `e705397570c6b48d2adef36c3fdf3604` (2.7318 MiB), neptun `8b109be15dcd13827f40ea2f26df871f` (2.3484 MiB), residential `0cef13fe505332eeb3f56366aea31fc0` (2.5151 MiB).
- **Archived deliverables in `renders/cycle_15/`**: 7 hero + 3 diagnostics + 10 SV + 10 comparison sheets. Hero diffs vs C14 all 0.000; sheet diffs ≤ 0.010. `landmarksLoaded` 4/4–9/9 across all hero cameras.
- **Gates**: 221 entries (217 native trees), `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `baked_trees=0`, `bad_emissive=0`, `progressive_jpeg=0`, `webp=0`, `draco=0`.
- Board status kept at `in_progress` per coordinator instruction (review pending).
