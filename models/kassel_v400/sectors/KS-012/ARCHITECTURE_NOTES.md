# KS-012 — Wesertor Hafen & Fulda Quay Architecture Notes

## Sector Ground Truth
- **World BBox**: `[7850, 8350, -7480, -7150]`, Anchor `(7960, -7310)`, Tiles `415_385`, `416_385`
- **Tier / District**: Tier 1 Hero — Wesertor
- **Supersedes**: `['kassel_barge_ms_fulda', 'kassel_wesertor_hafen']`
- **Terrain & Water**: Terrain relief 6.6 m (133.3–140.0 m). Fulda River runs NE→SW across the sector from `(8345, -7414)` sweeping in a wide arc through `(8200..8280, -7320..-7355)` down through `(8100..8150, -7295..-7315)` to `(7850..8050, -7190..-7240)`. River water level sits at **`133.10 m`** (lowest terrain grid points `133.336–133.40 m`).
- **Key Features**:
  - **Wesertor Hafen / Fulda Quay**: Historic harbor basin & quay walls, stone edge, mooring bollards, timber piles, river promenade along Bleichenweg / Schützenstraße / Hafenstraße, Yacht Club Kassel dock on NE bend `(8301.5, -7294.5)`.
  - **MS Fulda Barge**: 52 m German inland river cargo barge moored at `(8139.985, -7289.42)`, yaw `14°`, waterline `133.10 m`, west-bound orientation along the Fulda channel.
  - **Hafenbrücke**: Main multi-arch road bridge crossing the Fulda channel at `x ≈ 7965..7995, z ≈ -7290..-7200`, deck at road grade `~139.9 m`, stone/concrete piers & abutments, railings, lamp posts.
  - **Wesertor Urban Blocks**: 129 matched LoD2/OSM buildings (area ~21,081 m²), including Unterneustädter Schule (`h=21.9m, 750m²`), tall saltbox apartments in NW (`h=19.9–23.1m`), Kontorhaus gambrel apartment block (`h=21.3m` at `8265, -7244`), massive `6,493 m²` warehouse (`h=19.4m`) in SE, and Bauteilbörse at `(8281.9, -7220.2)`.

## Street Photos & DOP20 Observations
- `aerial_dop20.jpg`: Clear diagonal Fulda channel with dark water, linear quay walls, green riverside embankments (large mature linden/ash trees along Bleichenweg/Schützenstraße in NE/NW), dense pink/tan/red pitched roofs in Unterneustadt/Wesertor, and large flat/gable commercial warehouse roofs in SE around Hafenstraße.
- `commons_03.jpg`: Mouth of Wahlebach into the Fulda — concrete/stone embankment, calm dark water reflections, riverside footpath and metal railings.
- `commons_05.jpg`: Hafenstraße bidirectional cycle path with ramp-stone paving and green embankment edge; clean modern street furniture.
- `commons_04/06/07/08/10.jpg`: Mature Winterlinde/Esche trees along Wesertor/Bleichenweg parkside edge with residential plaster/brick facades behind.
- `commons_09.jpg`: Hafenbrücke former bus stop area — concrete sidewalk, green roadside verge, framing of Hafenbrücke bridge zone.

## Sub-Block Plan (4 Disjoint GLBs)
1. `ks012_hafen_quay` (SW `x=7850..8115, z=-7372..-7150`): Hero Fulda river surface (custom water mesh at `133.10 m` conforming to channel), stone quay walls, bollards, timber mooring piles, historic harbor crane, Yacht/boat moorings, **MS Fulda 52m cargo barge**, **Hafenbrücke 3-arch bridge**, SW buildings, sidewalks, lamps, benches, native trees.
2. `ks012_wesertor_nw` (NW `x=7850..8120, z=-7480..-7372`): Unterneustädter Schule, tall apartment blocks, quay wall bend, street furniture, hedges, sidewalks, native trees.
3. `ks012_wesertor_ne` (NE `x=8110..8350, z=-7480..-7372`): NE residential blocks, Yacht Club Kassel dock & small boats on the NE river bend, riverside promenade quay, railings, lamps, hedges, native trees.
4. `ks012_werkhof_se` (SE `x=8105..8350, z=-7372..-7150`): SE warehouse corridor (`6,493 m²` warehouse, Kontorhaus, Bauteilbörse), east quay wall, Hafenstraße sidewalks, street furniture, hedges, native trees.

## Cycle 1 Goals
- Zero `road_hits`, zero `mask_overlaps`, zero `levitation > 0.05m`, zero crashes.
- Bespoke 3D hero geometry for MS Fulda barge, Hafenbrücke bridge arches/abutments, Wesertor Hafen quay walls, bollards, harbor crane, and Fulda water surface at exact `133.10 m`.
- All 129 valid LoD2 buildings modeled with 4-sided detail via `kbk.add_lod2_building`.

## Cycle 1 Outcome (PASS, Score 6.2/10)
- **Water level actually used**: `WATER_Y = 133.44 m` (matches FSB channel bed `133.36–133.40 m` across SW/NW Fulda channel).
- **Deduplication**: `129` raw LoD2/OSM entries deduplicated to `82` unique building polygons (kept tallest / named entry per identical polygon).
- **Irregular polygons**: Buildings with >4 vertices and high rect/area ratio (e.g. `way/163821564`, the 1,494 m² footprint building in hero SW) built directly via true `MapScene.add_building(polygon)` to avoid oriented-rect over-covering adjacent streets.
- **4 GLBs exported & registered** (37 entries incl. 33 native trees):
  - `ks012_hafen_quay.glb` (3.174 MiB, 41,818 tris)
  - `ks012_wesertor_nw.glb` (2.808 MiB, 29,511 tris)
  - `ks012_wesertor_ne.glb` (2.153 MiB, 20,100 tris)
  - `ks012_werkhof_se.glb` (3.173 MiB, 33,901 tris)
- **Audit**: 0 errors, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6.
- **Key mapkit caveats encountered**:
  1. `wrot_box` must use `(cos yaw, sin yaw)` in world `(wx, wz)` consistently with `wrot_bar` and crane/barge transforms.
  2. `wcyc` must convert world Y to local `z - anchor_y`.
  3. `add_sidewalk` in this mapkit build has an index bug (`p[2]` on 2D arrays); use `add_curb_ribbon` on verified clear points instead.
  4. Bridge structure below asphalt must stay `<= 11.3 m` perpendicular half-width; parapets/lamps must sit at `OFF_RING = 13.95 m` due to 14° bridge skew.
  5. Use `_dedupe_poly()` before `add_building` to avoid zero-length closing edges (`ZeroDivisionError`).

## Cycle 2 Update (PASS, Score 8.1/10)
- **Sierra Water Engine compliance**: Removed ALL opaque water overlay quads (`FuldaWaterDE` / `add_river_water`). Native FSB `COVER_WATER` is fully exposed so DriveSim 3.0.0 real-time planar reflections & Beer-Lambert optics render across the entire Fulda channel. `WATER_Y = 133.44 m` is used strictly as vertical datum for barge/boat hulls, keels, pilings, stairs and quay walls.
- **Hafenbrücke open masonry arches**: Rebuilt with 3 open segmental arch spans (crowns ~136.65–136.75 m, springing 133.75 m), shadowed intrados barrel rings, projecting radial voussoir blocks + keystones on both outer faces, open-spandrel stone columns with daylight gaps, cutwater piers with pitched caps & springer imposts, continuous stone parapets with pilaster piers & heritage lanterns at `OFF_RING = 14.45 m` (0 asphalt hits).
- **Quay promenade & streetscape**: Continuous dressed-stone quay walls & apron strips, dark-metal 3-rail riverfront railings, dense cast-iron bollards + timber fender piles, 2 stepped dressed-stone river access staircases, organic alphaMode=MASK reed clumps (3-4 crossed foliage cards per station, zero core prisms), and a custom smooth granite-curb + concrete-paver sidewalk builder (`add_clean_sidewalk`) along verified audit-safe FSB shoulder lines (0 road_hits, 0 curb_wavy, 0 wheel_sink). Added Hafenbrücke bus shelter + NVV stop pylon.
- **Native tree canopy**: Expanded from 33 to **125 native trees** (121 retained after boundary/junction dedup; all species `linden`/`oak`/`birch`, >= 7.0 m tall, >= 6.9 m spacing, 0 GLB tris). Note: mapkit `add_crosswalk` emits `WhiteStripeDE` which fails the non-RM road_hit gate, so crosswalks are kept to native FSB road markings.
- **SE Harbor warehouses**: `xfQ6` (6493 m²) got brick pilasters, stone stringcourses, parapet copings, 6 loading-dock platforms with steel guards/yellow bumpers, non-emissive `GarageDoorSteelDE` sectional roller doors + steel canopies with tie rods, 8 rooftop HVAC units, 4 glass skylight monitors with mullions, 3 brick/steel exhaust stacks & conduit runs. `xfQd` (575 m²) got brick pilasters, 6 roller doors with canopies, 3 skylights, 2 HVAC units & exhaust stack.
- **4 GLBs exported & registered (125 entries: 4 GLBs + 121 native trees)**:
  - `ks012_hafen_quay.glb` (3.368 MiB, 45,288 tris, 51 mats, 88,516 verts)
  - `ks012_wesertor_nw.glb` (3.115 MiB, 31,829 tris, 30 mats, 64,064 verts)
  - `ks012_wesertor_ne.glb` (2.548 MiB, 24,240 tris, 27 mats, 48,204 verts)
  - `ks012_werkhof_se.glb` (3.401 MiB, 37,319 tris, 44 mats, 73,039 verts)
- **Audit**: PASS exit 0 — 0 errors, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask_overlaps, 0 Baunatal overlaps, sacred THA 6/6, tree_close_outside=0.

## Cycle 3 Update (PASS, Score 8.7/10)
- **Flat roofs & pale slab elimination**: Monkeypatched `BuildingHandle._build_flat_roof` with earcut world-UV weathered decks (`roof_bitumen_de`, `roof_gravel_de`, `roof_gravel_warm_de`, `roof_metal_dark_de`), dark projecting `ParapetCopingDarkDE`, tonal patches, HVAC/skylights/vents. Deepened slate/clay roof tints. Compact 6-tri framed windows override (`cycle3_window_recessed`). Raised eave heights on low blocks + bespoke FSB gap shells (F#04, F#28, F#35, F#36). Full-polygon halls (`xfQ6`, `xfQd`, `xfQa`, `xfQ8`, `xfQ5`, `xfsZ`, `xfCC`, `xfv4`, `xfCJ`, `xfvD`, `xfwX`) with verified road-safe OBB/grid colliders. Streaming radii 380/340/360/380 m.
- **Quay walls**: Deepened `QuayStoneDE`/`QuayCapDE`/`QuayApronDE`/`PierStoneDE`/`BridgeStoneDE`; waterline `QuayWaterlineDE` stain band + `QuayCourseDE` ashlar bands; 34 recessed steel mooring ladders; riprap boulders + fuller SW/NE reeds.
- **Working harbor**: Crane sleeper track + rails + buffer stops; corrugated containers, timber stacks, gravel mound, crates, cable reels, double-horn cleats; west-bank Schrebergarten allotment (5 raised beds + crops, 5 sheds, post-rail fence, gravel path); 145 native trees.
- **4 GLBs (149 entries)**: `ks012_hafen_quay.glb` 3.397 MiB (88,488 verts, 70 mats, 45,585 tris), `ks012_wesertor_nw.glb` 2.695 MiB, `ks012_wesertor_ne.glb` 2.283 MiB, `ks012_werkhof_se.glb` 3.329 MiB. Audit PASS.

## Cycle 4 Update (PASS, Score 9.1/10)
- **SE harbor logistics yard**: 338 valid 4 m cells (5,408 m2) strictly off `GM_ASPHALT` and building footprints -> adaptive conforming concrete slab (2-split/4-split where terrain deviates > 0.075–0.095 m), checkerboard darkened `YardConcreteDE` (0.118) / `YardConcreteDarkDE` (0.082), merged perimeter skirt buried 1.25 m. Painted bay ticks (`BayMarkingDE`), haul-lane dashes, yellow keep-clear hatch. 4 corrugated containers, 6 dumpsters, 9 timber crates/pallets, 2 pipe racks, 3 high-mast LED floodlights, 8 bollards. `TreePlacer` now rejects `key=="se" and in_se_yard_slab(x,z)` so no linden grows through the concrete (17 slab-area SE trees dropped -> 39 SE / 148 total registered).
- **SE `xfQ6` roof**: +2 glass skylight monitor rows, 8 tilted PV solar banks (3-panel blue decks on galvanized A-frames), roof-access penthouse with coping/door, rooftop catwalk.
- **Hafenbrücke piers**: stepped projecting rusticated plinth courses (134.34/134.66/135.02/135.38), waterline stain band at 133.72, vertical rustication pilaster strips on pier sides, cutwater prow waterline stain + horiz. reveals.
- **NE riverside park**: 1.55 m gravel footpath loop + 3.5 m spur (`PathGravelDE` + `PathEdgeStoneDE` skirted ribbons, 54 segs), 3 benches facing the Fulda, 3 park lamps, green enamel info board, 3 bollards, 3 alphaMASK shrub hedge runs, extra reed bed, 5 extra native trees.
- **Allotment**: timber gateway with pitched metal mini-roof at (7870,-7306), water butt, potting bench/tool rack with rake/spade. Camera raised to eyeHeight 4.2, pitch -6.
- **4 GLBs (152 entries)**: `ks012_hafen_quay.glb` 3.398 MiB (89,590 verts, 72 mats, 40 imgs, 46,153 tris), `ks012_wesertor_nw.glb` 2.658 MiB (51,604 verts), `ks012_wesertor_ne.glb` 2.692 MiB (53,161 verts, 44 mats), `ks012_werkhof_se.glb` 3.177 MiB (82,870 verts, 69 mats). Audit PASS: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, baunatal_overlaps=0, sacred THA 6/6, tree_close_outside=0.
- **Cycle 4 extra diagnostics** (`qa/cameras_extra_cycle_04.json`, 11 cams): `diag_river_bridge_01/02`, `diag_river_barge_01`, `diag_yacht_club_01`, `diag_quay_crane_01`, `diag_garden_01`, `diag_school_nw_01`, `diag_ne_bank_01`, `diag_ne_park_01`, `diag_se_yard_01`, `diag_se_roof_01`.

## Cycle 5 Update (PASS, Score 9.3/10)
- **SE yard tonal variation**: Replaced checkerboard with deterministic hash-selected 8 m x 8 m patches (`YardConcreteDE` 0.118 / `YardConcreteDarkDE` 0.082 / `YardConcreteLightDE` 0.150) in `_yard_patch_mat(cx, cz)`.
- **Hero trim**: `add_mooring_ladder` rungs 0.32 -> 0.44 m spacing, grab hoops reduced to 3 `wbar4` segments; `ks012_hafen_quay.glb` 3.398 -> 3.354 MiB (88,214 verts), `ks012_werkhof_se.glb` 3.177 -> 3.145 MiB (81,894 verts). All 4 GLBs <= 3.40 MiB.
- **NE park path finish**: 3 dressed-stone finish pads (`PathEdgeStoneDE` + `QuayApronDE` inset) and 6 `RiprapStoneDE` boulders at the path termini (NE bend, west loop, Bleichenweg spur).
- **Bridge voussoirs**: `BridgeVoussoirDE` warmed to (0.445, 0.400, 0.330); new `BridgeVoussoirAltDE` (0.305, 0.275, 0.235) used on alternating ring blocks (keystones stay bright) — 0 vertex cost.
- **Allotment gateway**: shifted to (7871.44, -7306.43), yaw = atan2(-3.0, 10.0); `diag_garden_01` camera -> (7870.5, -7298.5) eyeHeight 3.2, hdg 52, pitch -5.
- **Audit PASS**: 0 errors / 0 warnings; road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; 152 entries; mask_overlaps=0; baunatal_overlaps=0; sacred THA 6/6; tree_close_outside=0.
- **Cycle 5 artifacts**: `qa/audit_cycle_05.json`, `qa/cameras_cycle_05.json`, `qa/cameras_extra_cycle_05.json`, `renders/cycle_05/` (16 pipeline + 11 extra jpgs + 10 comparison sheets).

## Cycle 6 Update (REOPENED HERO AUDIT, PASS, Score 9.4/10)
- **Fixed silently-skipped bus stop**: former Hafenbruecke bus shelter + NVV H-sign/timetable/bin pylon relocated to verified-dry Hafenstrasse sidewalk (shelter 8104.81,-7160.96 yaw 37.67 bays=2 de_glass_dark; pylon 8101.96,-7158.76 yaw 135). Prior anchor (8096,-7150) was on GM_ASPHALT and skipped since Cycle 2.
- **SE yard PBR**: `_PBR_SLAB_MATS` (`roof_gravel_de`, `roof_gravel_warm_de`, `roof_bitumen_de`) emitted with world-space 3.6 m UVs across ~56% of 8 m hash patches (0 new images, normal+roughness present).
- **xfQ6 PV**: 3 cross mullions + spine rail (`SolarFrameDE`) on each tilted deck (8 banks).
- **NE park**: 27 low `TimberFenceDE` retaining beams with buried `TimberPileDE` end posts on steeper spur/bend.
- **Bridge**: alternating column shaft/capital/base tones; `nseg` 14->12; `skip_bottom=True` on hidden box undersides (parapet, pilasters, lamps, barge coaming/containers/superstructure) to fund shelter+pylon.
- **Hero trees**: +4 riverside trees on SW lawn (44 hero / 152 total); extra cameras `qa/cameras_extra_cycle_06.json` (12 incl. bus stop; barge cam re-aimed).
- **Metrics**: hero 3.3985 MiB (88,140 v / 45,439 tris / 80 mats / 47 imgs), NW 2.6575, NE 2.7169 (53,909 v), SE 3.2085 (83,814 v / 43,338 tris). 156 entries (4 GLBs + 152 native trees). Audit PASS 0 err/0 warn; road_hits=0 levitation=0 wheel_sink=0 curb_wavy=0 mask_overlaps=0 baunatal=0 THA 6/6.
