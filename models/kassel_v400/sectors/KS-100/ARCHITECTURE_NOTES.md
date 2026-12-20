# KS-100 — Waldau Ost / Wahlebach Logistics Strip / Lohfelden (Cycle 2 Notes)

## Spatial & Architectural Summary
- **Bounds**: `[9100, 9715, -3600, -2200]`, anchor `[9407, -2900]`, elevation ~156–204 m (west toward Wahlebach / A7 corridor lower ~162 m, rising north toward Crumbach / Lohfelden village & Hauptfriedhof ~187–200 m).
- **6 Sub-blocks** (strictly disjoint 1 m-gutter rectangular masks, clipped inside sector bbox):
  1. `ks100_south_logistics` (`z < -3200`, 28 blds): Schenker, Winkler, Technoform, Geilert & Kanstein, ATC Autoteile, Fressnapf store, big flat-roof distribution halls. Light-grey / silver steel cladding (`CladdingSilverDE`, `CladdingLightGreyDE`, `roof_metal_de`), cantilevered loading-dock canopies with galvanized posts, ribbed roll-up `GarageDoorSteelDE` doors, office glazing, low roof skylight strips (`SkyGlassBlueDE`), compact rooftop HVAC boxes (`HVACGreyDE`), company sign fascia (`ShopSign_` PIL textures), yard hedges and native trees along Otto-Hahn-Straße.
  2. `ks100_west_north` (`x < 9407, z >= -2585`, 75 blds): Crumbach north — Bachstraße / Schwarze Gasse / Crumbacher Straße housing, Alte Schule Lohfelden (hip clay roof, cream plaster), Wahlebach west-edge riparian tree belt + wild shrub patches, crosswalks, clipped sidewalks, NVV stops & shelter (Bachstraße).
  3. `ks100_west_south` (`x < 9407, -3200 <= z < -2585`, 67 regular + 1 bespoke Tankstelle): Wahlebach strip, Gemeinde Bauhof, big commercial way/49939568 & warehouse way/198872804, Tankstelle canopy (white slab, red fascia, 4 galvanized columns, price pylon), A7 noise barrier runs (564 m), dense Wahlebach native tree belt, crosswalks, clipped sidewalks.
  4. `ks100_east_south` (`x >= 9407, -3200 <= z < -2760`, 87 blds): Talstraße south & apartment cluster (10.7 m / 14.6 m), Friedhofsverwaltung Lohfelden (hip clay roof, cream plaster), warehouse way/375942405, crosswalks, picket fences/hedges, A7 noise barrier tail (180 m), native trees.
  5. `ks100_east_mid` (`x >= 9407, -2760 <= z < -2470`, 85 regular + 1 bespoke Friedhofskapelle): Crumbach/Lohfelden core, Hauptfriedhof Lohfelden chapel (steep slate roof ridge 4.55 m, ridge turret + pointed slate spire + finial/cross, 10 sandstone buttresses, arched windows, sandstone portal + steps, low stone cemetery perimeter wall with sandstone coping, two gate pillars + double-leaf iron gate on the asphalt forecourt side), crosswalks, fences, hedges, trees.
  6. `ks100_east_north` (`x >= 9407, z >= -2470`, 77 blds): Hauptstraße north, Schwaelmer Brotladen (mapkit shopfront + sign), Schöne Aussicht stops & shelter, cream plaster houses with slate/clay gabled & hipped roofs, dormers, modest chimneys, roller shutter boxes, white window frames, dark criss-cross picket fences, hedges, native trees.

## Cycle 2 Strategy (Upgrading from 5.8/10)
- **Removed the giant "black smokestack" artifacts**: Cycle 1 passed world-absolute `dock_y` (~174) as bar height to `add_oriented_bar` on logistics dock frames, producing 45 ~166 m tall dark bars. Replaced by bespoke bounded dock doors (3.3 × 3.55 m), cantilevered canopies with strict asphalt-clearance checks, skylights and low HVAC boxes. Max height above ground in `ks100_south_logistics.glb` is now 13.7 m (was 246 m world Y).
- **6 clean disjoint sub-blocks** (`ks100_south_logistics`, `ks100_west_north`, `ks100_west_south`, `ks100_east_south`, `ks100_east_mid`, `ks100_east_north`) with **NO DECIMATE modifier** — every building keeps crisp roofs/windows; GLBs fit <= 2.20 MiB through lean geometry and the compaction ladder (jq 80→72, max opaque side 384→320).
- **Residential authenticity**: bright warm plaster palette (solid PBR `plaster_cream_solid_de`, `plaster_white_solid_de`, `plaster_ochre_solid_de`, `plaster_rose_solid_de`, `plaster_sage_solid_de`, `plaster_sand_solid_de` + existing bright warm/cream plasters; dark brick/grey only for commercial/special), white window frames + THA7 glass + 3D sills + grey roller-shutter boxes above every window, crisp main doors, dormers (gabled with small window), modest brick/anthracite chimneys, compact balconies on apartment blocks, criss-cross dark timber garden picket fences, compact hedges & wild Wahlebach shrubs.
- **Friedhofskapelle** rebuilt bespoke (see block 5 above) and registered with collision box.
- **A7 noise barriers**: concrete base + light-grey acoustic panels + anthracite posts, auto-fitted along the neighborhood-facing side of A7 motorway/links on the Wahlebach boundary (validated off asphalt/buildings; ~972 m total across west_south, south, east_south).
- **Wahlebach corridor**: continuous native `tree_*_lod1.glb` belt (7 staggered x-columns in x 9104–9235, >= 7.05 m spacing) + extra clusters; 669 native trees registered sector-wide (0 GLB tris).
- **Crosswalks**: `RM_ZebraWhiteDE` (solid material, +0.018 m lift on live asphalt) German zebra bars generated directly from live FSB GM_ASPHALT span at 8 street sites (Talstraße ×2, Bergstraße, Hauptstraße, Bachstraße, Crumbacher Straße, Justus-Liebig-Straße, Am Feldrain).
- **Sidewalks/curbs**: custom shared-vertex compact Hochbord curb + paver sidewalk ribbons (1.55 m stations, Gaussian-smoothed, grade- and asphalt-guarded) limited to the highest-priority clipped runs near reference camera anchors.
- **StVO signs**: compact grounded signs (`emit_stvo_sign`, valid atlas keys Z205/Z274-30).

## Cycle 2 Results (PASS 100%)
- 6 GLBs: `ks100_south_logistics.glb` 1.417 MiB (24,635 verts), `ks100_west_north.glb` 2.162 MiB (46,018), `ks100_west_south.glb` 2.071 MiB (48,596), `ks100_east_south.glb` 2.143 MiB (51,784), `ks100_east_mid.glb` 2.121 MiB (49,394), `ks100_east_north.glb` 2.065 MiB (48,832).
- 419 regular buildings + bespoke Friedhofskapelle + bespoke Tankstelle canopy (1 tiny 8 m² footprint rejected: `Building_DEHE06180000bhYZ`).
- Audit PASS: `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` on all 6 GLBs; registration 675 entries (6 sub-blocks + 669 native trees); 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `tree_close_outside=0`, 0 Cyrillic, 0 progressive JPEG / WebP / Draco, 0 baked tree tris.
- Build log stats: zebra bars 7/5/7/4/4/0; picket fences 0/5/5/4/6/7; hedges 2/4/5/2/2/6; Wahlebach shrubs 0/6/6/0/0/0; trees 16/288/299/22/22/22; NVV pylons 4/2/1/1/0/2 + 2 shelters; barrier runs 1/0/4/2/0/0.

## Cycle 3 Priorities
1. Add crosswalk in `ks100_east_north` (the two planned Hauptstraße sites fell just south of z=-2470 into `east_mid`; add one at ~z=-2430 / -2380).
2. Street-level cameras near Friedhofskapelle, Schenker/Otto-Hahn-Straße, and A7 barrier (current photo set has no close shot of chapel or logistics docks) — verify bespoke builds read clearly from street.
3. More garden fences/hedges + parking bays along Hauptstraße/Talstraße/Bachstraße; stronger tree presence in east blocks (currently 22 trees/block).
4. Improve south-hall facade variety (container/yard edge, fence along Otto-Hahn-Straße, roof seams, solar panels) and check readability of hall signage.
5. Windows on secondary/gable faces are still sparse on slim houses; consider occasional closed roller shutters (grey panel) on facing gables.

## Cycle 3 Results (PASS 100%)
- 6 GLBs: `ks100_south_logistics.glb` 2.187 MiB (57,006 verts), `ks100_west_north.glb` 2.117 MiB (45,922), `ks100_west_south.glb` 2.181 MiB (48,992), `ks100_east_south.glb` 2.163 MiB (56,338), `ks100_east_mid.glb` 2.127 MiB (53,600), `ks100_east_north.glb` 2.199 MiB (56,102). All <= 2.20 MiB builder cap, zero DECIMATE.
- Audit PASS: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0 on all 6 GLBs; registration 702 entries (6 sub-blocks + 696 native trees); 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, tree_close_outside=0, 0 Cyrillic, 0 progressive JPEG/WebP/Draco, 0 baked trees.
- Cycle 3 additions: conforming vertex-exact RM zebra decals incl. 10 bars in east_north (Hauptstrasse z=-2426 & -2396); 12 curbside parking bays (2 stalls x 2.45 m) + 7 parked cars + 6 parking meters + 3 benches + 13 bollards; extended smooth sidewalks (east_south/mid/north cap 5/4/4); 5 galvanized perimeter security fence runs (~228 m) + 15 ISO containers + 8 semi-trailers in south yard; hall standing-seam ribs, rooftop solar PV arrays, cladding trim bands and exterior ladders; big street-facing company fascia signs on SCHENKER/WINKLER/TECHNOFORM/GEILERT & KANSTEIN/ATC AUTOTEILE/FRESSNAPF; brighter solid plaster tints + hinged shutters + closed roller shutters + attic gable-face windows; east trees raised to 28-32/block with mixed species (696 native trees total); 12 new KS-100 detail diagnostic cameras (27 shots total, 17 diagnostics, 10 comparison sheets).

## Cycle 4 Strategy (12 Half-Block Partition, Score 8.6/10)
- **12 balanced disjoint half-block GLBs** (`max_mib=2.10` builder cap, zero DECIMATE): split along CUT_SX=9378 (south), CUT_WS=-2755 / CUT_WN=-2417 (west), CUT_ES=-2892 / CUT_EM=-2592 / CUT_EN=9534 (east). Kept buildings assigned by union-find clustering of overlapping 0.45 m-padded AABBs to the half-block holding max total area; masks per block = base rect minus foreign building islands + own islands (157 masks total, strictly disjoint, 0 overlaps).
- **Collider-clean placement**: bay/container/trailer/prop lists curated against building AABBs and asphalt; parked-car collision box orientation corrected (`yaw = car_yaw` aligned to mesh +X instead of `-car_yaw` + 90 mismatch); `find_spot` checks AABB + scene colliders + bays/yard; bus shelter uses full 5.3 x 1.65 m footprint scanner. Result: 0 prop/building AABB overlaps across all 12 manifests.
- **Industrial detail**: ISO containers get both-end door frames + 3 lock rods + cam-keep lugs and 3 double-stacked units; trailers get mudguards, under-run rails, A-frame kingpin, corrugated ribs, alternating red/white reflective rear strips & 4 tail lights; halls vary across 6 cladding tints; multi-row PV arrays (2-4 rows x up to 8 panels).
- **Friedhofskapelle**: thicker stone wall (0.42 m), base course, stepped 2-tier Sandstein coping, taller gate piers with stepped caps + ball finials, double-sided 4-rail wrought-iron leaves with alternating spear tips.
- **Residential & signage**: `SPECIAL_RES_STYLE` expanded to 26 IDs around commons_02/commons_04 with bright plaster + shutters; bold DejaVuSans-Bold `/usr/share/fonts/TTF/DejaVuSans-Bold.ttf` repaint (640x120 baseline SOF0) for hall signs and shopfront fascia (Schwaelmer Brotladen / ATC / Fressnapf).
- **New diagnostic cameras**: `diag_sign_schenker_east_01`, `diag_sign_geilert_south_01`, `diag_sign_technoform_east_01`, `diag_yard_stack_01`, `diag_yard_west_01` (27 diagnostics / 10 comparison sheets total).

## Cycle 4 Results (PASS 100%)
- 12 GLBs (all <= 2.10 MiB builder cap): `ks100_south_w` 1.783 MiB (36,105 verts), `ks100_south_e` 2.020 (52,689), `ks100_west_north_n` 1.288 (23,565), `ks100_west_north_s` 1.398 (26,147), `ks100_west_south_s` 1.285 (22,453), `ks100_west_south_n` 1.458 (28,911), `ks100_east_south_s` 2.031 (41,512), `ks100_east_south_n` 1.460 (28,054), `ks100_east_mid_s` 1.641 (31,895), `ks100_east_mid_n` 1.310 (26,057), `ks100_east_north_w` 1.849 (35,420), `ks100_east_north_e` 1.450 (28,477). Total ~188,872 tris / 381,285 GLB verts.
- Audit PASS: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0 on all 12 GLBs; registration 742 entries (12 sub-blocks + 730 native trees); 157 masks, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, tree_close_outside=0, 0 Cyrillic, 0 progressive JPEG/WebP/Draco, 0 baked trees, 0 FS_COLLIDER.
- Build summary: 419 regular buildings + Friedhofskapelle + Tankstelle canopy (1 tiny 8 m2 rejected); 24 parking bays (5 per 6 blocks) with 14 parked cars; 20 containers (3 stacked), 5 trailers, 5 security fence runs (~228 m); 52 zebra bars; 20 garden fences + 28 hedges + 36 Wahlebach shrubs; 730 native trees; 2 bus shelters + 10 NVV pylons; 17 planters, 5 benches, 6 parking meters, 3 post boxes, 8 StVO bollards.

## Cycle 5 Strategy (Sign Contrast, All-12 jq=80/384, Slim Shelters, Lychgate, Score 9.1/10)
- **Headroom & all-12 full compaction**: Replaced the lone clay-tile residential roof in south_e with texture-free `roof_tile_solid_de` (-80 KiB), switched yard security fence rails/pickets to single double-sided quads (FenceGalvDE is doubleSided), trimmed hall PV/skylight/standing-seam & container rib/cam counts, and generated a sector-local 224px binary-alpha crisp palette leaf mask (`build/tex_cache_opt/mk_botanical_privet_leaf_mask.png`, ~14.2 KiB vs 128 KiB 384px LANCZOS). `ks100_south_e` fell 2.020 -> **1.869 MiB**; all 12/12 blocks now compact at `jq=80 / side=384`.
- **High-contrast non-emissive signage**: `HALL_SIGNS` / `COMPANY_SIGN_SPECS` carry bright white/silver panel RGB (242–246) with bold brand-colored lettering, dark bezel, bottom accent stripe, and a new light brushed-aluminum `SignFrameAlumDE` box frame + sun-shade lip + brackets. Textures are 640x120 baseline SOF0 repainted with DejaVuSans-Bold (extracted 384x72 tiles: panel lum 159–185, p95 ~250, lettering contrast 235–240). Rendered panel medians rose SCHENKER 17->74, Geilert 39->184, Technoform 32->80 (0 emissive).
- **Transit stops**: New `add_slim_bus_shelter` builds a 2.60 x 1.15 m, 2.45 m-high 1-bay shelter (buried granite pad, 4 anthracite posts, galvanized roof with `BusShelterGlassDE` skylight, rear+end glass windbreaks, red/white NVV stripe, timber bench, timetable lightbox, collision box). 7 shelters placed road-parallel at validated stops: Schöne Aussicht ost/west, Talstraße, Freibad, Bachstraße ost/west, Justus-Liebig-Straße. Shelters register colliders before the OSM/extra pylon `find_spot` pass; 18 NVV H-stop pylons total (added 8 in west_north_n / east_mid_s / east_mid_n / east_north_e).
- **Friedhofskapelle**: Stepped 2-tier sandstone buttress piers (~5 m spacing) added along all 5 cemetery boundary wall runs (skipping near gate piers); pitched slate/timber **lychgate roof** (tie beam, eave plates, two overhanging `roof_slate_de` slopes, sloped rafters, ridge cap, gable triangles/finials, diagonal knee braces) replaced the old ball finials atop the gate pillars. `diag_friedhofskapelle_01` pitch changed -3 -> +5 to frame the lychgate; new `diag_friedhofskapelle_gate_01`.
- **Residential, bays & gardens**: 3 new solid plasters (`plaster_amber_solid_de`, `plaster_brick_solid_de`, `plaster_terracotta_solid_de`), deterministic warm palette within 46 m of all 5 commons anchors; curated `CURATED_HEDGES` placed before street-scan garden loop (hedges 28 -> 40, fences 20 -> 35, `south_e` 0 -> 3 hedges, 6th south_e security fence run, 4th stacked accent container at 9536,-3497); `Ernst-Reuter-Straße` added to scanned streets; parking bays switched to `basalt_cobble` with dark tint (0.52, 0.55, 0.62) for clear contrast vs concrete sidewalk pavers; `emit_compact_sidewalk` closes both run ends with granite end-caps.
- **New cameras**: `diag_friedhofskapelle_gate_01` (gate/lychgate dead-center), `diag_shelter_talstrasse_01`, `diag_shelter_bachstrasse_01`; re-aimed SCHENKER (`9380,-3540` hdg 270.4 pitch 12.6), GEILERT (`9467.5,-3466.5` hdg 23.3 pitch 19.0), TECHNOFORM (`9663.2,-3498.3` hdg 226.9 pitch 21.1 vfov 64). 25 diagnostics + 10 comparison sheets.

## Cycle 5 Results (PASS 100%)
- 12 GLBs (all <= 2.08 MiB builder cap, 12/12 at jq=80/side=384): `ks100_south_w` 1.523, `ks100_south_e` 1.869, `ks100_west_north_n` 1.279, `ks100_west_north_s` 1.310, `ks100_west_south_s` 1.226, `ks100_west_south_n` 1.383, `ks100_east_south_s` 1.995, `ks100_east_south_n` 1.336, `ks100_east_mid_s` 1.688, `ks100_east_mid_n` 1.295, `ks100_east_north_w` 1.739, `ks100_east_north_e` 1.539 MiB; total 389,586 GLB verts.
- Audit PASS (0 errors, 0 warnings): road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0 on all 12; 742 registered entries (12 blocks + 730 native trees); 157 disjoint masks (0 overlaps); 0 Baunatal overlaps; sacred THA 6/6; tree_close_outside=0; 0 Cyrillic/SOF2/WebP/Draco; 0 baked trees; 0 FS_COLLIDER; bad_emissive_count=0.
- Collider integrity: 524 boxes across 12 manifests -> 0 prop-vs-prop / prop-vs-building AABB overlaps.
- Build summary: 419 regular + 2 bespoke; 30 basalt bays (14 cars); 20 containers (4 stacked), 5 trailers, 6 security fence runs; 35 garden fences, 40 hedges, 24 Wahlebach shrubs, 730 native trees; 7 slim bus shelters, 18 NVV H-stop pylons; 17 planters, 5 benches, 6 meters, 3 post boxes, 8 StVO bollards.

## Cycle 6 Strategy (East-South Headroom, 8th Slim Shelter + H Header, Lychgate Wing Piers, Roof Hatches, Score 9.3/10)
- **Headroom in tightest blocks**: `ks100_east_south_s` textured roofs swapped for `roof_tile_solid_de`/`roof_slate_solid_de` and per-scene `max_dim=256` on `granite_de`/`concrete_conc`/`basalt_cobble`/`concrete_block_de` (and `basalt_cobble`/`concrete_conc` in `south_e`), shrinking `east_south_s` 1.995 -> 1.967 MiB despite 2 extra parked cars (14 -> 16 total) and the new shelter header. All 12 GLBs now `< 2.0 MiB` at `jq=80/side=384`.
- **Slim shelters v2**: Every slim shelter (now 8) gained an integrated roof-edge circular NVV H-sign lightbox (`FurnDE_HSign` 0.86 m disc, both faces, 0 new textures) + frosted eye-height manifestation band (`FurnDE_GlassManifest`, BLEND) on both faces of rear glass and end screen. New 8th shelter `talstrasse_sued` at `(9620,-2884, yaw 130)` in `east_south_n` flanked by 2 NVV H-stop pylons `(9615.2,-2881.1)` and `(9602,-2881)`, bench and 2 planters.
- **East_south_n greenery & stop coverage**: Curated hedges `(9440.54,-2867.28..9437.46,-2868.72)` and `(9671.85,-2805.47..9670.15,-2802.53)` added (+2, total 41 hedges). Pillars/props expanded: extra NVV pylon in `west_south_n` (0 -> 1) and `east_north_e` (2 -> 3), 9 new park benches and 6 planters across `west_north_n`, `west_north_s`, `west_south_n`, `east_mid_n`, `east_mid_s`, `east_north_e`, `east_north_w`, `east_south_n`, `east_south_s`.
- **South hall roofs**: Large flat south-district halls (area >= 1400 m2) gained a 1.95x1.45 m rooftop access hatch (light-grey box + galvanized cap + dark door seam) and up to 3 cylindrical galvanized exhaust stacks with cowl caps; new elevated diagnostic `diag_roof_south_halls_01` (eyeHeight 22 m from `(9610,-3530)`, hdg 185.4, pitch -5.8, vfov 68). Trailers got 5 distinct liveries (`TrailerSilverDE`, `TrailerRedDE`, `TrailerGreenDE` added) and lean 5-rib sides.
- **Friedhofskapelle lychgate**: Two carved stepped sandstone wing piers at `gate_u0-1.08` / `gate_u1+1.08` with tiered buff finials; sandstone cross finials at both gable peaks; warm lighter `TimberSoffitDE` soffit, fascia, rafters, underside purlin strips and gable triangles; new close camera `diag_friedhofkapelle_gate_close_01` (9525.5,-2613.0, hdg 42.4, pitch 5.6).
- **Sign & storefront fix**: Secondary mapkit shopfront strip tiles on ATC/Fressnapf repainted bright brand colors with accent stripe (384x72 embedded mean lum from ~46 to ~170).

## Cycle 6 Results (PASS 100%)
- 12 GLBs (all <= 2.08 MiB builder cap, all 12 at jq=80/side=384 and all < 2.0 MiB): `ks100_south_w` 1.578, `ks100_south_e` 1.924, `ks100_west_north_n` 1.357, `ks100_west_north_s` 1.375, `ks100_west_south_s` 1.226, `ks100_west_south_n` 1.492, `ks100_east_south_s` 1.967, `ks100_east_south_n` 1.495, `ks100_east_mid_s` 1.746, `ks100_east_mid_n` 1.353, `ks100_east_north_w` 1.796, `ks100_east_north_e` 1.613 MiB; total 416,680 GLB verts.
- Audit PASS (0 errors, 0 warnings): road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0 on all 12; 742 registered entries (12 blocks + 730 native trees); 157 disjoint masks (0 overlaps); 0 Baunatal overlaps; sacred THA 6/6; tree_close_outside=0; 0 Cyrillic/SOF2/WebP/Draco; 0 baked trees; 0 FS_COLLIDER; bad_emissive_count=0.
- Collider integrity: 546 boxes across 12 manifests -> 0 prop-vs-prop / prop-vs-building AABB overlaps.
- Build summary: 419 regular + 2 bespoke; 30 basalt bays (16 cars); 20 containers (4 stacked), 5 trailers (5 liveries), 6 security fence runs; 35 garden fences, 41 hedges, 24 Wahlebach shrubs, 730 native trees; 8 slim bus shelters, 22 NVV H-stop pylons; 23 planters, 14 benches, 6 parking meters, 3 post boxes, 8 StVO bollards.
- 28 diagnostics + 10 comparison sheets rendered in Cycle 6 (`renders/cycle_06/`).

## Cycle 7 Additions (2026-12-20)
- **Station boards**: 8 enlarged NVV blue name boards (2.40 x 0.72 m, 768x208 SOF0) at Schöne Aussicht (x2), Bachstraße (x2), Talstraße (x2), Freibad, Justus-Liebig-Str.; double-sided crisp lettering.
- **Catenary**: 10 galv masts (0.082 m shaft, stepped cap, porcelain insulators) with 4 paired sagging span wires/droppers (Schöne Aussicht, Bachstraße, Freibad, Justus-Liebig) + 2 single-stop cantilever arms/contact stubs (Talstraße, Talstraße-Süd); all >=5.6 m road clearance.
- **Baumscheiben**: 8 granite-framed tree pits flush on flat west street-side trees (west_south_s x3, west_south_n x2, west_north_s x1, west_north_n x2).
- **Shop display**: eye-level display strips/poster panels behind Fressnapf / ATC / Schwaelmer storefront glazing + retail side display windows.
- **Other**: relocated blue yard trailer to (9290.5,-3460) clearing diag_fressnapf_01; sandstone wayside cross at Friedhofskapelle forecourt; right-quadrant 25 m camera tree guard; 5 new diagnostic cameras.
- **Audit**: PASS 100%, 12/12 GLBs <= 2.001 MiB, 0 errors/warnings, road_hits=0 lev=0 sink=0 curb=0, THA 6/6.


## Cycle 8 Additions (2026-12-20)
- **Goods plinths**: 5 timber pallet displays with branded crates (Fressnapf x3, ATC x2) + 2 Fressnapf A-frame promo stands.
- **Street-name signs**: 4 double-sided German white/black plates on galvanized posts (Talstrasse, Justus-Liebig-Str., Schoene Aussicht, Bachstrasse).
- **Bike racks**: 8 galvanized U-hoop units beside stops/retail frontages.
- **Diagnostics**: 2 new Cycle 8 cameras (goods plinth, Talstrasse sign). Audit PASS 100%, max GLB 2.028 MiB, 0 errors/warnings.


## Cycle 9 Additions (2026-12-20)
- 8 hex concrete stop planters with shrubs at all stop hubs; 4 slim DFI departure-info totems (Schoene Aussicht x2, Bachstrasse, Talstrasse); Fressnapf shopping-cart corral with 4 nested carts; 2 delivery vans in south_w yard with vehicle colliders. Audit PASS 100%, max GLB 2.067 MiB.


## Cycle 10 Additions (2026-12-20)
- 8 slim stop litter bins at all stop hubs; 3 parked cars in Fressnapf front lot (vehicle colliders, clear of cameras); 2 timber park benches inside Friedhofskapelle cemetery wall forecourt; 192px paving trim on east_north_w/south_e. Audit PASS 100%, max GLB 2.074 MiB.


## Cycle 11 Additions (2026-12-20)
- Relocated 2 sloped bike racks (Bachstrasse, Schoene Aussicht) onto flat paved spots (ground twist <=0.06 m); 2 timber pallet stacks in south_w yard; 192px roof texture trim on south_e/south_w. Audit PASS 100%, max GLB 2.074 MiB.


## Cycle 12 Additions (2026-12-20)
- 2 timber park benches at stop sidewalks (Schoene west, Talstrasse); 256px planter shrub-card PNG downscale recovering ~90 KB/block (south_e 2.016, south_w 2.025, east_south_s 2.050, max 2.050 MiB). Audit PASS 100%.


## Cycle 13 Additions (2026-12-20)
- 4 cast-iron curb gutter grates along Talstrasse curb (east_south_s). Audit PASS 100%, max GLB 2.069 MiB (east_south_s tight).


## Cycle 14 Additions (2026-12-20)
- 2 more German street-name signs at Talstrasse-Sued & Freibad (6 total). Audit PASS 100%, max GLB 2.069 MiB.


## Cycle 15 Final (2026-12-20)
- Final full rebuild + audit PASS 100% (0 errors, 0 warnings): 12/12 GLBs <= 2.069 MiB, 440,472 verts, road_hits=0 levitation=0 wheel_sink=0 curb_wavy=0, 0 mask overlaps, THA 6/6 intact, Baunatal untouched.
- All 10 SV comparison sheets and diagnostic set refreshed in `renders/cycle_15/`. Ready for coordinator review.
