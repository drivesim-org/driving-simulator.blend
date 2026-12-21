# KS-022 -- Schloss Wilhelmshoehe / Bergpark Core Architecture Notes

## Sector Overview
- **Tier 1 Hero UNESCO World Heritage** (Bad Wilhelmshoehe)
- `bbox_world`: `[600, 1350, -7100, -6400]`, `anchor_xz`: `[1015, -6935]`, `anchor_y`: `286.2 m`
- **Supersedes**: `['kassel_schloss_wilhelmshoehe']`
- Terrain spans `238.9 m` to `355.6 m`; palace sits on a hill terrace at `y ≈ 286.4 m` sloping steeply East (`y ≈ 261–279 m` at `x ≈ 1100`) and South.

## Real-World Architectural Observations & Cycle 2 Model
1. **Schloss Wilhelmshohe** (`commons_04`, `commons_06`, `commons_07`, `commons_10`):
   - Grand three-winged U-shaped neoclassical palace opening WEST into the **Cour d'Honneur**, with the main **Corps de Logis** facing EAST (`+X`) down the Bergpark lawn.
   - Warm golden-ochre Kassel sandstone ashlar walls (`sandstone_blocks_05` PBR) over darker rusticated plinth, horizontal string courses, projecting cornices, roof balustrade, slate PBR roofs with classical gabled dormers, chimneys & rooftop skylights.
   - **Corinthian 6-column portico** projecting East over stepped stone podium: fluted shafts, bell/volute capitals, 3-band dentil entablature, full classical triangular pediment with inset tympanum field, gilded cartouche, 6 allegorical bas-relief figures, rosettes, and apex/rake acroteria urns.
   - **Cupola dome**: octagonal pilastered drum with framed windows, smooth 16-segment verdigris copper dome with 16 standing-seam ribs & banding rings, 12-segment lantern cupola with recessed glass drum, and golden orb/finial spire (all structurally welded to main block, 0 levitation).
   - **Cour d'Honneur**: terrain-conforming patterned flagstone slab, flat upper palace podium (288.50 m) with rusticated retaining wall, central 10-step monumental staircase with cheek walls/urns, 2 formal Baroque boxwood parterre beds with sandstone curb edging, central 2-tier circular fountain, **South Wing pedimented 4-column courtyard portico**, **North loggia colonnade** (7 fluted columns), and west courtyard entrance balustrade with urn piers.
   - **West Forecourt**: formal Baroque forecourt parteres (`x=905..938`), central E-W flagstone axis promenade, gateway urn piers, mushroom park lamps, and benches.
   - Tall classical sandstone-surrounded windows with triangular pediments, mullions, transoms & engaged pilasters across ALL 4 facades (zero blank Cour d'Honneur walls).
2. **Ballhaus** (`ctr ≈ (986.6, -7085.5)`, north/upper park edge):
   - Long classical ballroom hall with hip slate PBR roof, chimneys & East roof dormers, arched tall windows, pedimented East frontispiece with fluted columns & gilded tympanum relief.
3. **Bergpark Monuments & Structures**:
   - **Grosses Gewaechshaus**: dark-green glazed iron-and-glass conservatory with pedimented sandstone central pavilion, iron ridge cresting finials, stone buttress piers on east retaining wall.
   - **Schlosshotel terrace wing**: classical sandstone hotel block with hipped roof, dormers, chimneys, gilded pedimented windows, east buttress piers; plus **grand 32-step terraced east-slope staircase** (`x=1078..1100, z=-6903..-6897`).
   - **Jussow-Tempel** (`(696, -6998.5)` 10-column fluted tholos), **Halle des Sokrates** (`(837.3, -6989.1)` octagonal pavilion), **Musikpavillon** (`(782.8, -6842.6)` shell bandstand).
4. **Schlosspark Lawns, Walks & Lush Canopy**:
   - Broad eastern parterre gravel promenades, terraced retaining walls, formal boxwood/organic hedges, benches, mushroom park lamps, bollards, and **663 native mixed-species trees** (linden/oak/conifer/birch, all >= 11.6 m) replacing sparse Cycle 1 planting.
   - Zero opaque flat water quads over Schlossteich/Lac (live Sierra Water Engine handled).
5. **NE Mulang Residential Quarter** (`x 880..1350`, `z -6700..-6400`):
   - Dense hillside villas/apartments along Mulangstrasse, Steinhofenstrasse, and Lindenstrasse; 152 matched LoD2+OSM buildings across 4 balanced sub-blocks.

## Sub-Block Split (7 GLBs, all <= 3.45 MiB)
- `ks022_schloss_hero` (3.24 MiB): Bespoke Schloss Wilhelmshoehe U-shaped palace, fluted portico, relief pediment, ribbed cupola, Cour d'Honneur podium/stairs/parterres/portico/loggia/fountain, west forecourt parterres, east parvis.
- `ks022_greenhouse_hotel` (3.02 MiB): Grosses Gewaechshaus, Schlosshotel terrace, east-slope grand staircase, eastern parterre walks/walls/hedges/benches/lamps/trees + 9 east-slope LoD2 buildings.
- `ks022_south_ballhaus_bergpark` (1.88 MiB): Ballhaus, Jussow-Tempel, Halle des Sokrates, Musikpavillon, south/west Bergpark walks, walls, lamps, benches, and dense SW park forest trees.
- `ks022_north_mulang_1..4` (2.99 / 3.36 / 2.76 / 3.04 MiB): 152 matched LoD2+OSM Mulang hillside buildings + street trees/hedges.

## Cycle 3 Upgrades (8.6/10)
- **Quoins & Rustication**: 28 proud alternating corner-quoin sets (`wih_quoin_mat`) on Corps de Logis, North/South wings, transition block, galleries and pavilions + 14 horizontal proud rustication course runs (5 bands each) wrapping East/West/outer/courtyard faces. Implemented with compact visible-face `_box_proj` and 3-face quoin emission so `ks022_schloss_hero.glb` stayed at **3.195 MiB** (85,138 verts, 43,877 tris).
- **Baroque Parterres**: Cour d'Honneur & west forecourt beds enriched with diagonal gravel cross-paths, crimson/gold/lavender `add_flower_carpet` accents, and tiered terracotta-tub `add_yew_cone` topiaries at all corners.
- **Extended West Forecourt Allée**: Formal promenade from `x=822..897.5` at `z=-6933` with circular gravel rond-point at `(829,-6933)`, boxwood borders, 8 yew cones, 8 mature linden/oak allée trees, 4 dark-green iron heritage info boards (`SCHLOSS WILHELMSHOEHE`, `UNESCO WELTERBE BERG PARK`, `COUR D'HONNEUR 1786-1798`) with PIL text faces, mushroom lamps and park benches.
- **Grosses Gewächshaus Ironwork**: 18 pitched-roof sloped cast-iron glazing bars (`add_sloped_iron_bar_w`), 10 purlins, cast-iron eave gutters, interior botanical planter silhouettes, 22-bay ridge cresting + upper filigree rail + 3 spire finials; south pavilion approach framed with boxwood, yew tubs and flower carpets.
- **Water-Safe Landscape**: Live FSB `COVER_WATER` (2 m cells) lookup (`load_cover_water_cells` / `is_water_near`) now filters all native tree placement and added paths. Native trees reduced from 663 -> **539** (173 linden, 152 oak, 146 conifer, 68 birch), **0 trees within 2 m of water**. West promenade now ends on the dry Jussow-pond bank at `(758,-6994)`; new 100% dry south-shore Schlossteich walk at `z=-6706`; 26 dry perimeter framing trees added around Schlossteich & Ballhaus; Jussow dry-bank loop `(774,-6992)..(724,-7024)`.
- **Hero QA Cameras**: 13 dedicated close-up cameras in `renders/cycle_03/hero/` covering the East Corinthian portico, Cour d'Honneur fountain & parterres, Schlossteich reflection vista (from dry notch `1277,-6763`), palace quoins, greenhouse wings, west allée and Jussow view. Camera JSONs archived in `qa/hero_cameras_cycle_03*.json`.
- **Zero opaque water quads** preserved over Schlossteich/Lac so Sierra Water 3.0.0 reflects the palace.

- **Cycle 4 Upgrades (9.0/10)**:
  - **Portico Sculpture & Coffers**: 6 articulated 3D pediment figures (2 standing, 2 winged, 2 reclining) + layered gilded cartouche/crown/swags; 3x10 deep coffered portico soffit with rosette bosses; 58-block dentil cornice + side returns; sculpted column volutes/acanthus; 9 gilded frieze medallions.
  - **Weathering**: `WIH_WeatherStreakDE` (alphaMode=BLEND RGBA PNG) rain-streak/soot curtains hung 12 mm proud below cornices, string courses, every sill on palace wings, Schlosshotel, Ballhaus and podium walls.
  - **Schlossteich Vista & Shoreline**: dry-headland flagstone overlook (1227.8..1236.1, -6753.2..-6747.0) with low sandstone parapet, corner urn, spur gravel path, heritage vista lectern, bench, lamp; 12 dry-margin boulders + 20 pebbles; 28 alpha-MASK `WIH_SedgeLeafMaskDE` sedge/reed clumps strictly off COVER_WATER; 3 framing trees added; 6 `clearTrees` boxes attached to landmark entries to keep stock tile trees out of the reflection vista; hero radius raised to 325 m with a 1225..1239.5 mask for the overlook.
  - **Schlosshotel & Ballhaus**: quoin + rustication sets on Schlosshotel terrace wing; frontispiece quoins/rustication, 4 sculpted column capitals/volutes, and 4-riser East ceremonial steps with cheek walls/urns on Ballhaus.
  - **Parterres**: `add_flower_strip_bed` (5-6 crisp alternating colored strips in soil bed + low boxwood frame) used in Cour d'Honneur, west forecourt and Greenhouse approach; solved clearances >= 1.0 m from paths/yews/urns.
  - **Budget**: west forecourt parterres & allée moved from hero into `ks022_south_ballhaus_bergpark` (proper mask), keeping hero at 3.270 MiB and south at 2.551 MiB.
  - **Trees**: 521 native trees (168 linden, 149 oak, 137 conifer, 67 birch), 0 in/near water.

## Cycle 5 Upgrades (9.15/10)
- **Hero GLB**: `ks022_schloss_hero.glb` 3.4495 MiB (92,903 verts, 48,782 tris, 34 mats, 24 imgs). `ks022_greenhouse_hotel.glb` 3.0457 MiB; `ks022_south_ballhaus_bergpark.glb` 2.6176 MiB; `north_mulang_1..4` 2.9852 / 3.3592 / 2.7547 / 3.0338 MiB. Audit `qa/audit_cycle_05.json` 100% PASS (`errors=[]`, `warnings=[]`).
- **Pediment Sculpture Micro-Detail**: `add_pediment_figure_w` extended with `_carve_head` (brow rod, nose wedge, shadowed eye sockets, mouth line, triple-lock curled beard, swept temple/nape hair, 5 gilded laurel leaf pips), `_carve_hand` (palm boss, 3 fingers, thumb) on every extended arm, `_laurel_wreath` (layered 8-pip radial leaf wreath), and 6 alternative drapery fold ribs + diagonal himation swag on standing figures / lap creases on reclining figures.
- **Weathering v5**: `build/tex/ks022_weather_streak_v5.png` (128x128 RGBA baseline PNG, 6.3 KB) — 26 fine + 9 broad darker umber streaks, alpha peak 234, mean 68.3, wide upper soot bleed + near-opaque top cornice shadow rows. Wired via `WIH_WeatherStreakDE` (alphaMode=BLEND).
- **Reeds & Dry-Bank Naturalism v5**: `build/tex/ks022_sedge_mask_v5.png` (112x112 RGBA PNG, 20.9 KB) — 56 blades + 11 feathered seed plumes; `add_sedge_tuft_w` now emits 3 crossed cards at 60°. 64 dry-validated sedge clumps (28 prior + 36 new; heights 0.94–1.22 m), 23 weathered shoreline boulders, 13 dark pebbles, all strictly off live COVER_WATER buckets and off the overlook slab/steps. Added 2 extra `clearTrees` boxes on hero entry (overlook wide-vista foreground & lakeside promontory notch -> 6 total) and widened `in_vista_corridor` with two shoreline wedge frusta.
- **Overlook Steps & Iron Handrails**: 3 terrain-hugging sandstone descent steps (`x 1229.85..1233.35`, `z -6747.42..-6745.58`, top elevations 262.25/262.40/262.55, dark anti-slip nosings) with twin cast-iron newel posts (ball finials), sloped top & mid rails. Bench repositioned to `(1234.85,-6749.35)`, mushroom lamp to `(1228.70,-6746.20)`, spur path start to `z=-6746.0`. New `diag_overlook_steps_v5` / `diag_overlook_steps_n_v5` cameras.
- **Ballhaus East Steps Framing**: cast-iron handrails (2 posts + ball finials + sloped top/mid rails + 4 balusters each) on both cheek wall outer flanks plus two flanking clipped yew cones in terracotta tubs (`height=2.05, radius=0.47`) at `(1003.75,-7091.15)` and `(1003.75,-7069.85)`; building-end pier urns preserved at scale 0.52.
- **West Forecourt Parterre Completion**: 5 new 2.0 m strip beds (4 strips, boxwood border 0.26 m) added at `(932.9,-6957.4)`, `(910.1,-6958.2)` in bed0 and `(932.9,-6898.8)`, `(910.1,-6899.6)`, `(924.5,-6914.6)` in bed1, each >= 1.4 m clear of paths/hedges/urns/yews/existing beds.
- **Cycle 5 QA Artifacts**: `qa/audit_cycle_05.json`, `qa/hero_cameras_cycle_05.json` (38 close-ups), `qa/hero_shots_cycle_05.json`, `renders/cycle_05/` (5 main diagnostics + 10 comparison sheets), `renders/cycle_05/hero/` (38 renders). Reusable versioned textures retained in `build/tex/ks022_*_v5.png`.
- **Trees**: 521 native mixed trees (168 linden, 149 oak, 137 conifer, 67 birch), 0 in/near water. All hard gates 0; `sacred_THA=6/6`.

## Cycle 6 Upgrades (9.35/10)
- **Hero Budget Diet**: `ks022_schloss_hero.glb` **3.0862 MiB** (81,140 verts, 44,816 tris, 37 mats, 24 imgs; down from 3.4495 MiB / 92,903v in Cycle 5, ~372 KiB under the 3.45 MiB cap). `ks022_greenhouse_hotel.glb` 2.8692 MiB; `ks022_south_ballhaus_bergpark.glb` 2.5224 MiB; `north_mulang_1..4` 2.9852 / 3.1623 (448px PBR cap) / 2.7547 / 3.0338 MiB. Audit `qa/audit_cycle_06.json` 100% PASS (`errors=[]`, `warnings=[]`; road=0 lev=0 sink=0 curb=0 mask_overlaps=0 baunatal=0 sacred_THA=6/6).
  - Savings: shared-ring `cone_w`/`cyl_ring_w`; `_wall_quad_w` glass quads; `_box_proj(skip_top=True)` on jambs/mullions/arches + removed duplicate arch header strip; shared-ring `add_bank_boulder_w`; courtyard slab cell 3.2 -> 4.5 m; leaner two-tone pediment figure helper.
- **Pediment Sculpture v6**: new materials `wih_statue_stone` (0.88,0.84,0.74), `wih_statue_shade` (0.44,0.37,0.26), `wih_tympanum_deep` (0.15,0.135,0.115) + `wih_ochre_deep` horizon band; recessed tympanum overlay at x=1040.232 (20 mm proud of structural inset face). Bold two-tone carving (brow bar, eye visor, nose wedge, mouth slot, conical beard/jaw plane, hair waves+bun, 3 laurel leaves, mitten hands, under-skirt + 5 alternating drapery ribs, dark/gold under-wings, layered 8-pip laurel wreaths).
- **Weathering v6**: `build/tex/ks022_weather_streak_v6.png` (160x128 RGBA baseline PNG, 7.5 KB; alpha max 239, mean 67.4). `add_weather_curtain_w` gains `v_span`, `u_off` (auto deterministic hash per wall/span), `flip_v`, `d`, and 2.65 m default repeat. New `add_soot_band_w` (top-30% V slice) on podium/parvis/roof parapet/entrance balustrades; new `add_plinth_damp_strip` (mirrored V, terrain-conforming) on 16 hero base segments + Schlosshotel (4 faces, incl. roof parapet soot) + Ballhaus (4 faces + roof soot).
- **Overlook v6**: flagstone landing pad `1229.85..1233.45 x -6744.05..-6742.55` (lift 0.075, cell 1.8); 5-riser flight `z -6747.25..-6744.15` tops 262.24/262.40/262.56/262.70/262.82 with dark nosings; 3-post handrails per side; spur path start moved to `(1231.65,-6742.45)`; lectern board at `(1235.0,-6744.6)`. `sedge_sites` 64 -> 91 (14 low west-belt clumps x 1224.2..1226.8; 8 tall 1.28–1.52 m slope stands; 3 more pebbles); reed exclusion box updated for pad/steps `1229.2..1234.6 x -6747.7..-6742.1`; avoid_rects updated.
- **Ballhaus Steps v6**: yew cones 2.42 m / r 0.56 at `(1003.75,-7091.15)` & `(1003.75,-7069.85)`; posts 0.112 m, caps 0.176 m, rails 0.048/0.032, ball finials 0.096, baluster ball collars.
- **Cycle 6 QA Artifacts**: `qa/audit_cycle_06.json`, `qa/hero_cameras_cycle_06.json` (52 cameras incl. merged `ped6_*`), `qa/hero_shots_cycle_06.json` (47) + `qa/hero_shots_cycle_06_extra.json` (5), `renders/cycle_06/` (5 diagnostics + 10 comparison sheets), `renders/cycle_06/hero/` (52 renders).
- **Trees / Water**: 521 native mixed trees (0 in/near COVER_WATER), zero opaque water quads. `total_entries=39075`, `masks=20373`.

## Cycle 7 Upgrades (9.50/10)
- **GLBs (all <= 3.25 MiB, 100% audit PASS, 0 errors/warnings)**: `ks022_schloss_hero.glb` 3.1186 MiB (81,821 v, 45,208 tris, 39 mats, 25 imgs; +1 mat `WIH_LampGlowDE`); `ks022_greenhouse_hotel.glb` 2.8731 MiB (46,476 v); `ks022_south_ballhaus_bergpark.glb` 2.5329 MiB (50,119 v); `north_mulang_1..4` 2.9852 / 3.1622 / 2.7547 / 3.0338 MiB. `total_entries=39360`, `masks=20431`; 521 native trees (0 in COVER_WATER); road=0 lev=0 sink=0 curb=0 mask_overlaps=0 baunatal=0 sacred_THA=6/6.
- **Reed Mass**: tall-stand (`height >= 1.25 m`) sedge stations now cluster 3 fuller tufts per station (offset/spread/height variations) for the 8 tall slope stations (1.28–1.52 m) alongside the 14-clump west-parapet belt; `add_sedge_tuft_w` 3-card crossed clumps unchanged.
- **Overlook West Cheek & Top Riser**: stepped pale-sandstone west cheek wall segments (`x 1229.55..1229.81`, tops 262.30 / 262.78, coping +0.14) lock the 5-riser flight into the slope; riser 5 top raised to 262.88 to meet the flagstone landing pad.
- **Weathering v6.1**: plinth damp strips extended 0.25 m past corners for clean wrap-around blending; new `WIH_WeatherMossDE` texture (`build/tex/ks022_weather_moss_v6.png`, cooler green-grey RGBA variant of v6 streak sheet) wired on north wing north roof curtain + plinth and north wing west edge curtain; `add_plinth_damp_strip`/`add_soot_band_w` accept `mat`.
- **Pediment v7**: standing-figure drapery folds 5 -> 7 (`dzf` -0.36..0.36, angular spacing 0.92, tapered radii 0.046/0.088 and 0.062/0.112); winged geniuses 4+3 -> 5+4 feathers/primaries.
- **Lamp Glow Variants**: `WIH_LampGlowDE` emissive sleeve (`Emission Strength 1.45`, warm amber `(1.0,0.84,0.58)`) via `add_wih_lamp_glow_sleeves(sc, start_idx, height, every)` on overlook lamp (every=1), greenhouse/east lamps (every=2), forecourt/Ballhaus lamps (every=3); audit `bad_emissive_count=0`.
- **Mulang Palette Variety**: `build_mulang_block` cycles existing PBR walls (`plaster_cream/warm/grey`, `brick_red`) and roofs (`roof_clay/roof_slate`) for buildings lacking explicit OSM colour tags (no new textures).
- **Cycle 7 QA Artifacts**: `qa/audit_cycle_07.json`, `qa/hero_cameras_cycle_07.json` (60 cameras), `qa/hero_shots_cycle_07.json` (60 shots), `renders/cycle_07/` (5 diagnostics + 10 comparison sheets), `renders/cycle_07/hero/` (60 hero renders + 4 `c7chk_*` verification frames).
- **Trees / Water**: 521 native mixed trees, 0 in/near water; zero opaque water quads; live Sierra Water 100% uncovered.

## Cycle 8 Upgrades (9.60/10)
- **GLBs (all <= 3.18 MiB, 100% audit PASS, 0 errors/warnings)**: `ks022_schloss_hero.glb` 3.1382 MiB (82,379 v, 45,540 tris, 40 mats, 25 imgs); `ks022_greenhouse_hotel.glb` 2.8805 MiB (46,476 v); `ks022_south_ballhaus_bergpark.glb` 2.5519 MiB (50,463 v, 27,144 tris); `north_mulang_1..4` 2.9852 / 3.1622 / 2.7547 / 3.0338 MiB. `total_entries=39360`, `masks=20432`; 521 native trees (0 in COVER_WATER); road=0 lev=0 sink=0 curb=0 mask_overlaps=0 baunatal=0 sacred_THA=6/6.
- **Pediment Rim-Light v8**: new solid material `wih_statue_rim` (0.97,0.93,0.83, rough 0.60); `add_pediment_figure_w` gains outer-skirt hem-plane vertical + foot rim rods and outer-shoulder rim highlight (standing), bright rim leading edge along outermost wing primary (winged), and `wih_statue_rim` edge rings on central cartouche volutes, pendant disc and heraldic shield (un-capped concentric rings, 262 rim tris in hero).
- **Moss/Lichen Parapet & Joint Accents**: `WIH_WeatherMossDE` extended to north-wing north & west roof-parapet soot bands, podium north balustrade band, Schlosshotel west/north parapet soot bands, and Ballhaus north/west parapet soot bands (via `_moss_bh` condition in the Ballhaus loop).
- **Far-Shore Reeds**: 6 dry-bucket-validated sedge stations added on the far eastern dry shore (`x 1283.5..1288.5, z -6734..-6728`, h 1.18–1.34 m, spread 0.68–0.74) for vista left/right balance; all 0.42 m probes dry.
- **Ballhaus Stair Apron**: terrain-conforming dark-stone landing apron (`1003.12..1005.45 x -7089.25..-7071.85`, lift 0.055, cell 1.2) with dressed `wih_sandstone_trim` kerb around east/north/south rim; outer newels upgraded to larger 7-seg ball finials (r 0.118).
- **Cycle 8 QA Artifacts**: `qa/audit_cycle_08.json`, `qa/hero_cameras_cycle_08.json` (8 cameras), `qa/hero_shots_cycle_08.json` (8 renders in `renders/cycle_08/hero/`), `renders/cycle_08/` (5 diagnostics + 10 comparison sheets).
- **Trees / Water**: 521 native mixed trees, 0 in/near water; zero opaque water quads; live Sierra Water 100% uncovered.

## Cycle 9 Upgrades (9.65/10)
- **GLBs (all <= 3.18 MiB, 100% audit PASS, 0 errors/warnings)**: `ks022_schloss_hero.glb` 3.1382 MiB (82,379 v, 45,540 tris, 40 mats, 25 imgs); `ks022_greenhouse_hotel.glb` 2.8960 MiB (46,905 v, 24,394 tris); `ks022_south_ballhaus_bergpark.glb` 2.6324 MiB (52,751 v, 28,834 tris); `north_mulang_1..4` 3.0439 / 3.1316 / 2.8141 / 3.0909 MiB. `total_entries=39584`, `masks=20434`; 521 native trees (0 in COVER_WATER); road=0 lev=0 sink=0 curb=0 mask_overlaps=0 baunatal=0 sacred_THA=6/6.
- **Schlosshotel West Canopy**: projecting sandstone hood (`x 1052.15..1054 x z -6915.75..-6910.25`, `sh_y+5.44..+5.64`), pale cornice lip, gilded fascia bead, west-facing pediment hood (`add_structural_pediment` 0.34 m deep), gilded rosette, twin gilt finials, cast-iron scroll brackets, and rusticated entrance step/pad below.
- **Cascade Wet-Stone Bank**: 26 dark `wih_wetstone_mat` boulders + paired 0.22 m pebbles along dry edges of lower cascade/basin (`x 674..755, z -6980..-6848`), 0.44 m probes validated (0 water/asphalt hits).
- **Mulang Louvered Shutters**: new `wih_shutter_mat` solid; `add_mulang_shutters(sc, bh, idx)` emits paired shutter panels + 2 louver rails matching the compact window grid on 2 faces (longest + lateral) x 2 floors of alternating compact Mulang houses (`idx % 2 == 0`); mulang_2 PBR cap 448 -> 416 px.
- **New Materials**: `wih_shutter_mat` (0.16,0.19,0.15, rough 0.78), `wih_wetstone_mat` (0.11,0.12,0.12, rough 0.44, spec 0.46).
- **Cycle 9 QA Artifacts**: `qa/audit_cycle_09.json`, `qa/hero_cameras_cycle_09.json` (4 verification cameras), `qa/hero_shots_cycle_09.json` (`renders/cycle_09/hero/c9_*.jpg`), `renders/cycle_09/` (5 diagnostics + 10 comparison sheets).
- **Trees / Water**: 521 native mixed trees, 0 in/near water; zero opaque water quads; live Sierra Water 100% uncovered.

## Cycle 10 Upgrades (9.70/10)
- **GLBs (all <= 3.18 MiB, 100% audit PASS, 0 errors/warnings)**: `ks022_schloss_hero.glb` 3.1382 MiB (82,379 v); `ks022_greenhouse_hotel.glb` 2.9143 MiB (47,433 v, 24,658 tris, 41 mats); `ks022_south_ballhaus_bergpark.glb` 2.6691 MiB (53,807 v, 29,614 tris); `north_mulang_1..4` 3.0459 / 3.1335 / 2.8144 / 3.0928 MiB. `total_entries=39617`, `masks=20448`; 521 native trees; road=0 lev=0 sink=0 curb=0 mask_overlaps=0 baunatal=0 sacred_THA=6/6.
- **Mulang Shutters v10**: `add_mulang_shutters` now uses 3 paint variants (`wih_shutter_mat`, `wih_shutter_sage_mat`, `wih_shutter_brown_mat`) and deterministic 24 deg partial-open splay on ~20% of panels with rail strips interpolated over the panel span. Cameras re-aimed at `Building_DEHE06180000ta0o` (1157.7,-6605) and `Building_DEHE06180000uggo` (1319,-6470) verify visible shutters at street distance.
- **Schlosshotel Portal v10**: dressed sandstone surround (jambs, lintel, cap), recessed dark backing, fanlight transom glass, paired panelled timber door leaves with gilded handles, and two bronze wall lanterns with `WIH_LampGlowDE` panels under the Cycle 9 canopy hood.
- **Brook Wet-Stone Rim**: 12 extra dark `wih_wetstone_mat` boulders along dry banks `x 1074..1012, z -6736..-6660` toward the Schlossteich inlet (0.44 m probes validated).
- **Cycle 10 QA Artifacts**: `qa/audit_cycle_10.json`, `qa/hero_cameras_cycle_10{,b,c}.json`, `qa/hero_shots_cycle_10{,b,c}.json`, `renders/cycle_10/hero/c10*.jpg` (12 renders), `renders/cycle_10/` (5 diagnostics + 10 comparison sheets).
- **Trees / Water**: 521 native mixed trees, 0 in/near water; zero opaque water quads; live Sierra Water 100% uncovered.

## Cycle 11 Upgrades (9.72/10)
- **GLBs (all <= 3.18 MiB, 100% audit PASS, 0 errors/warnings)**: `ks022_schloss_hero.glb` 3.1382 MiB (82,379 v); `ks022_greenhouse_hotel.glb` 2.9183 MiB (47,553 v, 24,718 tris, 41 mats); `ks022_south_ballhaus_bergpark.glb` 2.7058 MiB (54,863 v, 30,394 tris); `north_mulang_1..4` 3.0459 / 3.1335 / 2.8144 / 3.0928 MiB. `total_entries=39673`, `masks=20447`; 521 native trees; road=0 lev=0 sink=0 curb=0 mask_overlaps=0 baunatal=0 sacred_THA=6/6.
- **Schlosshotel Fanlight Mullions**: 3 vertical + 2 horizontal `iron_frame_mat` mullion/transom bars over the portal fanlight glass.
- **Tree-in-Building Fix**: 4 Mulang trees previously inside polygons (`_488` 1152,-6602; `_496` 1135,-6560; `_500` 1218,-6618; `_521` 1280,-6448) relocated 10–12 m to clear lawn (`1142,-6605`; `1128,-6567`; `1223,-6627`; `1285,-6439`), building clearance >= 6.5 m, tree spacing >= 26 m.
- **Upstream Brook Wet Stones**: 12 more `wih_wetstone_mat` boulders along dry banks `x 1072..1002, z -6734..-6650`.
- **Cycle 11 QA Artifacts**: `qa/audit_cycle_11.json`, `qa/hero_cameras_cycle_11.json`, `qa/hero_shots_cycle_11.json`, `renders/cycle_11/hero/c11_*.jpg`, `renders/cycle_11/` (5 diagnostics + 10 comparison sheets).
- **Trees / Water**: 521 native mixed trees, 0 in/near water; zero opaque water quads; live Sierra Water 100% uncovered.

## Cycle 12 Upgrades (9.74/10)
- **GLBs (all <= 3.18 MiB, 100% audit PASS, 0 errors/warnings)**: `ks022_schloss_hero.glb` 3.1585 MiB (82,962 v, 45,978 tris); `ks022_greenhouse_hotel.glb` 2.9208 MiB (47,633 v); `ks022_south_ballhaus_bergpark.glb` 2.7211 MiB (55,303 v); `north_mulang_1..4` 3.0459 / 3.1335 / 2.8144 / 3.0928 MiB. `total_entries=39726`, `masks=20447`; 521 native trees; road=0 lev=0 sink=0 curb=0 mask_overlaps=0 baunatal=0 sacred_THA=6/6.
- **Pediment Reclining Rim-Light**: outer-hip drapery rim rods (`wih_statue_rim`) on the 3 reclining figures (`c12_ped_recl` verified).
- **Grand Staircase Finials**: gilded ball finials on all 10 sloped balustrade piers.
- **Greenhouse Pavilion Weathering**: pale-wall corner curtains + pediment soot bands + base plinth damp, moss variant on north faces, placed on the true pale corner strips between 1 m-proud window bays.
- **Upstream Brook**: 5 final `wih_wetstone_mat` boulders (`x 990..1000, z -6650..-6638`).
- **Cycle 12 QA Artifacts**: `qa/audit_cycle_12.json`, `qa/hero_cameras_cycle_12.json`, `qa/hero_shots_cycle_12.json`, `renders/cycle_12/hero/c12_*.jpg`, `renders/cycle_12/` (5 diagnostics + 10 sheets).


## Cycle 13 Upgrades (9.76/10)
- **GLBs**: hero 3.1585 MiB (82,962 v, 45,978 tris); greenhouse 2.9624 MiB (48,881 v, 25,382 tris, 41 mats); south 2.7625 MiB (55,915 v, 31,025 tris, 38 mats); mulang_1..4 3.0459 / 3.1335 / 2.8144 / 3.0928 MiB. Audit PASS 0/0; road=0 lev=0 sink=0 curb=0 mask_overlaps=0 baunatal=0 sacred_THA=6/6; 521 native trees; 0 opaque water quads.
- **Cascade/Brook Dry-Margin Sedges**: 53 dry-validated stations added in south block (`cascade_brook_sedges`): 28 along lower cascade/basin margins (x 665..755, z -6987..-6858) + 25 along upstream brook banks (x 987..1077, z -6741..-6645); 51 kept after 0.42 m probes and clearance from `wet_bank_sites`.
- **Grosses Gewaechshaus Retaining Wall Articulation**: 4 horizontal `wih_sandstone_trim` string courses, 7 `wih_sandstone_pale` pilaster strips, 4 recessed `wih_sandstone_dark` blind-arcade basement niches with lintels & iron mullions on south/north retaining walls (`_rwy0 = gh_y-16.8`).
- **Vista Clearance**: second `clearTrees` box on `ks022_south_ballhaus_bergpark` (`1018..1046 x -6672..-6636`) for upstream brook banks. South entry now 2 boxes.
- **Cycle 13 QA Artifacts**: `qa/audit_cycle_13.json`, `qa/hero_cameras_cycle_13{,b}.json`, `qa/hero_shots_cycle_13{,b}.json`, `renders/cycle_13/hero/c13*.jpg`, `renders/cycle_13/` (5 diagnostics + 10 sheets).


## Cycle 14 Upgrades (9.77/10)
- **GLBs**: hero 3.1585 MiB (82,962 v, 45,978 tris); greenhouse 2.8842 MiB (55,009 v, 28,578 tris, 43 mats, 448px PBR cap); south 2.8605 MiB (58,723 v, 32,349 tris, 39 mats); mulang_1..4 3.0459 / 3.1335 / 2.8144 / 3.0928 MiB. Audit PASS 0/0; road=0 lev=0 sink=0 curb=0 mask_overlaps=0 baunatal=0 sacred_THA=6/6; 521 native trees; 0 opaque water quads.
- **Greenhouse Clerestory Niches**: south 4 blind-arcade niches gained recessed `glass_palace_mat` panes + twin `iron_frame_mat` transoms; 4 matching glazed niches added on the north wall.
- **Schlossteich Promenade Furniture**: 3 benches facing lake at `(1128/1186/1244, -6703.6)`, 4 `pilzleuchte` lamps with `WIH_LampGlowDE` sleeves (every 2nd), and `SCHLOSSTEICH PROMENADE` heritage lectern at `(1148,-6702)`.
- **Cascade-Foot Board & Benches**: `KASKADEN WASSERKUNST` lectern at `(764,-6936)`, 2 viewing benches at `(766,-6950 / -6910)`.
- **Cycle 14 QA Artifacts**: `qa/audit_cycle_14.json`, `qa/hero_cameras_cycle_14.json`, `qa/hero_shots_cycle_14.json`, `renders/cycle_14/hero/c14_*.jpg`, `renders/cycle_14/` (5 diagnostics + 10 sheets).


## Cycle 15 Final Sign-Off (9.77/10, COMPLETED)
- Final audit `qa/audit_cycle_15.json`: 100% PASS (`errors=[]`, `warnings=[]`). All 7 GLBs <= 3.1570 MiB: hero 3.1570 (82,962 v, 45,978 tris, 40 mats), greenhouse 2.8800 (55,009 v, 43 mats), south 2.8564 (58,723 v, 39 mats), mulang_1..4 3.0459 / 3.1335 / 2.8144 / 3.0928 MiB.
- Hard gates: road=0, lev=0, sink=0, curb=0, mask_overlaps=0, baunatal=0, sacred_THA=6/6, 0 baked trees, 521 native trees (0 in COVER_WATER), 0 opaque water quads; live Sierra Water 100% uncovered.
- STATUS: `completed`.
