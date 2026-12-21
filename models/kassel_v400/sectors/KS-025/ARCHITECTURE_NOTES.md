# KS-025 — Universität Kassel / Holländischer Platz (Nord-Holland, Tier 1 Hero)

## Spatial Context
- `bbox_world`: `[6700, 7450, -8060, -7480]`, `anchor_xz`: `[7130, -7750]`, terrain 141.1–161.1 m (anchor 145.96 m).
- Neighbors: KS-004, KS-052, KS-053, KS-055. Supersedes `['kassel_uni_hollaendischer_platz']`.
- Ground truth: 324 matched LoD2+OSM buildings (316 modeled; 25 contained duplicates detected, 8 tiny contained sheds skipped), 3 FSB stops, 2 tram platform polygons at Holländischer Platz, 34 OSM shops.

## Cycle 1 Sub-Block Architecture (5 disjoint GLBs <= 3.45 MiB each)
1. `ks025_nw_tram_hauptpost.glb` (3.380 MiB, 43,469 tris, 31 trees, 43 records) — NW (`x < 7050, z >= -7780`):
   Holländischer Platz tram hub (granite/tactile boarding tiles on clear islands, 2 glass shelters, 4 NVV pylons, 7 catenary masts with arms/droppers/contact wires, 4 RM zebra clusters, StVO signs, bollards, benches, planters, trees, lamps), Hauptpost (auto clear-rect decomposition, 3–4 ribbon-band slabs 22–36 m), Feuerwache (decomposed brick fire station + cream hose tower), Synagoge (pale brick), Lutherstraße perimeter blocks, west high-rises, forecourt paving, bike rack.
2. `ks025_sw_west_quarter.glb` (2.819 MiB, 29,265 tris, 30 trees, 63 records) — SW (`x < 7050, z < -7780`):
   Rewe supermarket (glazed hero + sign), novostar hotel (glazed hero 16.3 m + sign), Incon-Gebäude (glazed), Moenchebergstraße / SW residential blocks, sidewalks/paving patches, bike rack, lamps, trees, benches, planters.
3. `ks025_central_campus_north.glb` (2.921 MiB, 29,991 tris, 33 trees, 6 records) — Central-North (`7050 <= x < 7315, z >= -7790`):
   Universitätsbibliothek Kassel (22-pt brick shell 13.2 m + glazed reading atrium box 14.6 m + sign), ING I "Glaskasten" (26.8 m glazed curtain-wall tower, 6 bands), FB 6 Architektur (red brick Henschel-style hall + sign), Schule am Wall (22.5 m brick), Geistes- und Kulturwissenschaften (23.4 m glazed), Wiso A, Hörsaalzentrum I, Betriebstechnik, Uni-comp.eu, campus plaza paving, open book cabinet, brick/steel glass arcade, bike racks, hedges, benches, planters, bollards, lamps.
4. `ks025_central_campus_south.glb` (2.628 MiB, 25,720 tris, 36 trees, 21 records) — Central-South (`7050 <= x < 7315, z < -7790`):
   Campus Center (13.2 m glazed foyer + white undulating entrance canopy on 4 columns), Zentralmensa (7.2 m glazed low hall + sign), Henschelschornstein (30 m tapered octagonal red-brick chimney, iron bands), Wiso B/C, Hörsaalzentrum II, Max Kade, K 19, Werkstattgebäude, HoPla Kinderhaus, Campus Center west forecourt paving, bike racks, benches, planters, hedges, bollards, lamps, trees.
5. `ks025_east_henschel_giesshaus.glb` (2.628 MiB, 25,733 tris, 30 trees, 32 records) — East (`x >= 7315`):
   ING III (9544 m² dark-red clinker Henschel studio hall, pilasters, 2 tiers of studio windows, sawtooth roof + skylights, sign), Giesshaus (16-facet brick drum, patina copper dome + lantern, radius 11.5 m), IT Servicecentrum (glazed 10.1 m), Institut für Musik, Campus Carree, ING II, Zentrale Universitätsverwaltung, east paving, hedges, benches, planters, bike racks, bollards, lamps, trees.

## Known Cycle 1 Limitations (see qa/critique_log.md for Cycle 2 targets)
- Hauptpost and Feuerwache fragmented into clear-rect slabs due to live FSB asphalt pads inside footprints.
- Library atrium overlaps main brick shell; no skylight monitors / big reading-room glazing yet.
- Tram hub platforms only short tiles (asphalt-free strips are narrow); shelters 1-bay; catenary spans short.
- Standard blocks are compact rectangles with flat quad windows, no shopfronts/awnings/balconies; complex footprints simplified.
- Sparse plaza paving tiles, no continuous sidewalk/curb ribbons or retaining walls/terraces.

---

## Cycle 2 Updates (see qa/critique_log.md for full Cycle 2 critique, score 7.6/10)
- **Hauptpost**: replaced auto clear-rect slabs with 3 massive ribbon-band wings (36/34.5 m, 5 bands) clipped clear of live internal asphalt, joined by 3 slender glazed bridge bars spanning the road corridor at 6.2 m soffit clearance, 2 red `HAUPTPOST` signs and concrete entrance pylons.
- **Feuerwache**: unified L-shape from raw OSM `polygon_world` clipped margin 3.0 east of live asphalt spur, cream hose tower with pitched roof and `FEUERWACHE` fascia.
- **Universitaetsbibliothek**: 24-pt brick shell 13.4 m with banded windows, 3 sloped glazed skylight roof monitors (aluminium mullions) on roof deck, separate south glazed reading-room pavilion (11.8 m, `BIBLIOTHEK` sign), zero overlap/asphalt.
- **Tram hub (Hollaendischer Platz)**: continuous raised granite boarding island 0 from FSB platform polygon (yellow tactile strip, granite curb sides), two 2-bay glass shelters at verified roof-clear spots, 4 KVG/NVV branded totems, catenary masts with cantilever/strut/droppers/contact wires + 2 cross-span overhead wire pairs + vertical droppers, flush `RM_TramRailSteelDE` rails along `fsb_sector.json["tram_rails"]`, 5 RM zebra clusters, StVO signs, bollards, benches, planters, 6 trees, lamps. Platform island 1 skipped (FSB tip touches asphalt; trim to `p1[:8]+p1[10:14]` in Cycle 3).
- **Roofs & landmarks**: `add_henschel_brick_hall` now watertight standing-seam cap + sawtooth glass monitors (ING III) or closed shallow gable (FB 6); `add_pitched_roof_poly` gables on Schule am Wall, Wiso C, Hoersaalzentrum II, Feuerwache tower; Giesshaus dome radius 11.5 -> 9.1 m.
- **Street-level**: OSM shopfronts/awnings/named signs on 25 host buildings (`build_shop_host_map`), balconies on residential/Wohnheim blocks (`balconies_for`), extra plaza paving, 3rd hedges, more planters/benches; native trees 160 -> 166. All `scene.add_sidewalk` calls removed to preserve `curb_wavy=0`.
- **Cycle 2 audit**: 100% PASS, all 5 GLBs <= 3.323 MiB (Tier 1 <= 3.45 MiB), 171 entries, `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, global `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`.

## Cycle 2 Known Limitations (addressed in Cycle 3)
- Platform island 1 not built (FSB tip on asphalt); shelter interiors minimal; only 2 catenary cross-span pairs.
- No continuous sidewalk/curb ribbons (curb_wavy gate on 141-161 m slopes); plaza paving still fragmented near kerbs; steep boundary retaining walls/terraces absent.
- Hauptpost wings/bridge bars plain boxes with bands; no stepped cornice/roof plant/portal. Library reading room plain box + simple roof monitors.
- 280+ background blocks remain 4-sided rect shells with flat quad windows; mapkit awning color hard-coded red; balconies and named shops partial.
- Giesshaus plain 16-facet brick drum; Henschel chimney lacks octagonal fire-brick crown; ING I / academic roofs lack HVAC/chimneys.

---

## Cycle 3 Updates (see qa/critique_log.md for full Cycle 3 critique, score 8.4/10)
- **Tram hub island 1**: built from verified trimmed FSB platform polygon `p1[:8]+p1[10:14]` (101.7 m2, 0 asphalt interior samples) with granite deck, yellow tactile strip, 2 extra KVG totems (6 total) and a third 2-bay glass shelter at `(6991.16, -7605.0)` yaw 69.3 deg (props convention; 0 bad vertices).
- **Granite curb runs & stepped terraces**: added `add_granite_curb_run` (terrain-following flat chords, slope clamped 0.030 m/m, buried `granite_de` kerbs, `curb_wavy=0`) and `add_stepped_terrace_wall` (stone retaining walls with overhanging caps + inset stairs) across all 5 blocks: Campus Center west forecourt (`7098,-7898 -> 7132,-7902.2` + 2 stair flights), Moenchebergstrasse (`7042,-7932..-7978`, `7052,-7934..-7972`, `6962,-7964..-8004`), library frontage (`7118,-7694..7150,-7694`, `7112,-7712..-7736`), east campus slopes (`7420,-7642..-7684`, `7318,-7724..-7342,-7724`), plus hub/Lutherstrasse/SW runs.
- **Hauptpost**: 2-tier stepped attic cornice per wing, central roof monitor + 2 HVAC units + brick chimney pairs, NW facade fins; 3 glazed bridges upgraded with vertical piers, transom and roof coping; monumental recessed stone/glass entrance portal on wing 0 SE facade with canopied bronze double doors and 9.4 m `HAUPTPOST` frieze sign.
- **Universitaetsbibliothek**: 3 roof monitors now have brick base curbs, pitched standing-seam caps and 5 aluminium mullions; south reading-room pavilion wrapped with 9 brick pilaster piers + recessed brick portal/pediment/arcade mullions/white canopy/`BIBLIOTHEK` frieze sign; main brick shell got proud brick pilasters on 3 longest wings + rooftop HVAC/chimney + north fascia.
- **Giesshaus & Henschel chimney**: Giesshaus rebuilt as 32-facet smooth brick drum with pilaster fins, 2-step cornice, 8 studio + 8 clerestory windows, west entrance portal (brick/stone surround, steps, copper canopy visor, `GIESSHAUS` sign), 5-ring ribbed copper dome with 8 standing-seam ribs and 16-facet lantern; Henschel chimney crown upgraded to stepped octagonal fire-brick corbelled tiers with 4 iron bands + lightning rod.
- **Academic roofscape & shopfronts**: `add_roof_plant_kit` + `add_rooftop_skylight_strips` on ING I, Wiso A/B/C, HSZ I, Library, Campus Center, Campus Carree, ING II; replaced hard-coded red mapkit awnings with multi-colored 3D fabric awnings (`AwningGreenDE`/`BlueDE`/`BurgundyDE`/`CreamDE`/`TealDE`/`YellowDE`/`RedDE`) via `add_fabric_awning` on all 25 shop hosts; broadened residential balconies in `balconies_for`.
- **Cycle 3 audit**: 100% PASS, all 5 GLBs <= 3.4264 MiB (Tier 1 <= 3.45 MiB), 171 entries, `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, global `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, 0 SOF2/WebP/Draco/Cyrillic.

## Cycle 3 Known Limitations (Cycle 4 targets)
- 280+ background blocks remain 4-sided rect shells with flat quad windows; only 25 shop hosts have awnings/shopfronts.
- Curb runs are 15-40 m flat chords on clear islands rather than long continuous street ribbons; retaining walls are localized focal segments.
- Hauptpost road corridor gap still visible from oblique angles; bridge glass reads as dark boxes at distance.
- GLB budgets tight: Block 1 3.380 MiB, Block 2 3.426 MiB (near 3.45 MiB ceiling, limiting extra hedge/street furniture in Block 1).


---

## Cycle 4 Updates (see qa/critique_log.md for full Cycle 4 critique, score 8.9/10)
- **7 strictly disjoint sub-block GLBs** (split 5 -> 7, all <= 3.1524 MiB, 0.30 MiB under Tier-1 3.45 MiB limit):
  1. `ks025_nw_hauptpost.glb` (1A: x<6945, z>=-7780; 3.152 MiB, 15 trees) — Hauptpost monumental rebuild (3 wings, stepped attic cornices, roof monitor/HVAC/chimneys, ground-floor recessed glazed arcade with stone piers, rooftop `HAUPTPOST` crown sign, 3 reflective multi-bay skybridges, SE portal), Feuerwache L-shape + hose tower, 14 walk ribbons, restored compact hedges.
  2. `ks025_nw_tram_hub.glb` (1B: 6945<=x<7050, z>=-7780; 2.665 MiB, 22 trees) — Hollaendischer Platz tram hub (2 raised islands with grooved platform edge strips, 3 two-bay glass shelters, 6 KVG totems, 4 DFI departure boards + 2 KVG ticket vending machines on decks, catenary masts/cross-span wires, tram rails, RM zebras), Synagoge, Uni-comp.eu, 14 walk ribbons.
  3. `ks025_sw_west_retail.glb` (2A: x<6900, z<-7780; 2.286 MiB, 8 trees) — Rewe supermarket, Elvan Market, 6 walk ribbons, compact hedges.
  4. `ks025_sw_hollstrasse.glb` (2B: 6900<=x<7050, z<-7780; 2.919 MiB, 19 trees) — novostar hotel, Incon-Gebaeude, 13 walk ribbons, Moenchebergstrasse terrace walls + stairs.
  5. `ks025_central_campus_north.glb` (3: 2.861 MiB, 31 trees) — Universitaetsbibliothek, ING I Glaskasten, FB 6, Schule am Wall, Geistes-/Kulturwissenschaften, Wiso A, HSZ I, Betriebstechnik, arcade, 9 walk ribbons, compact hedges.
  6. `ks025_central_campus_south.glb` (4: 2.815 MiB, 34 trees) — Campus Center + wave canopy, Zentralmensa, Wiso B/C, HSZ II, Max Kade, K 19, Werkstatt, Kinderhaus, 14 walk ribbons, expanded stepped terrace walls + stair flights around CC forecourt/Max Kade/Moenchebergstrasse.
  7. `ks025_east_henschel_giesshaus.glb` (5: 2.756 MiB, 30 trees) — ING III, Giesshaus 32-facet drum + portal + ribbed dome, IT Servicecentrum, Musik, Campus Carree, ING II, Verwaltung, Henschelschornstein relocated here, 26 walk ribbons, terraces.
- **Continuous sidewalk/curb ribbons**: `add_walk_ribbons` builds adaptive-chord granite-kerbed terrain-following ribbons for 96 verified asphalt-free street-edge walks (`sidewalk_walks_c4.json`, ~4.9 km); all props/trees dodge active ribbons via `walk_dist_xz`; `curb_wavy=0` on all 7 GLBs.
- **Street-tiered facade enrichment**: `compute_street_tiers` selects 91 street-facing `RICH_BLDS` (5-6 window bays, sills with returns, lintel hoods, eave cornice, belt course) and 16 non-OSM `GEN_SHOPS` generic shopfronts in addition to 25 OSM shop hosts; compact alpha-mask hedges (`add_hedge_compact`, ~28 verts/m) across all blocks.
- **Cycle 4 audit**: 100% PASS (0 errors, 0 warnings), 7 GLBs 2.286-3.152 MiB, 166 entries (7 GLBs + 159 native trees), `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, global `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, 0 SOF2/WebP/Draco/Cyrillic.

## Cycle 4 Known Limitations (Cycle 5 targets)
- Close-up diagnostic cameras `diag_tram_platform` & `diag_hauptpost_bridge` are too close to dark panels/glass -> re-frame ~10-12 m back.
- ~230 standard background blocks still basic rect shells without sills/cornices; complex footprints simplified.
- Skybridge glazing lacks visible mullion/transom grid at distance; Hauptpost corridor gap still open at oblique angles.
- Native trees 166 -> 159; restore 12-18 trees and add planted median/promenade strips.
- No parked cars/parking bays yet; retaining walls still have slope gaps; check seams at x=6945 and x=6900.


---

## Cycle 5 Updates (see qa/critique_log.md, score 9.2/10; all 7 GLBs 2.691-3.196 MiB, 0 errors/warnings)
- **Camera diagnostics fixed**: `diag_tram_platform` -> (6952,-7580) hdg 57.3; `diag_hauptpost_bridge` -> (6791,-7580.6) hdg 113.2; added `diag_promenade_strip`, `diag_parking_bay`, `diag_seam_heinrich`.
- **Planted strips**: `add_planted_strip` (granite-kerbed mulch soil bed + buried skirts + low alpha-mask box hedge, registered in `ACTIVE_WALLS` so props dodge) — 13 strips (~250 m): 1A (6850..6866,-7660); 2A (6804..6832,-7842); 2B (6988..7016,-7894); 3 (7186..7248,-7652 & 7094..7112,-7524); 4 (7186..7276,-7942, 7164..7192,-7846, 7240..7264,-7960); 5 (7360..7388,-7750).
- **Off-street parking bays**: `add_offstreet_bay` (11 x 4.8 m, 2 cars/bay, `add_parking_bay` angle 90) — 8 bays / 16 cars: 1B (7029..7040,-7758.1..-7753.3); 2A (6708.2..6719.2,-8050.3..-8044.7), (6716.2..6727.2,-7795.3..-7789.7); 2B (7015..7026,-8054.8..-8050.1); 3 (7066..7077,-7528.1..-7523.3); 4 (7102..7113,-7987.3..-7981.7); 5 (7323..7334,-7522.3..-7516.7), (7387..7398,-7516.3..-7510.7).
- **Sills/cornices**: rich street-facing facades 91 -> 121 (5-6 bays, projecting sills, lintels, eave cornice, belt course); 15 generic shopfronts (40 shop hosts).
- **Skybridge gallery**: `SkybridgeGlassDE` brightened; continuous 3-bay skybridge (`u -52..-33, -33..-14, -14..4`) with warm-lit face ribbons, denser mullions, raised roof monitor (2.25 m), HVAC (2.05 m), chimneys (4.2 m).
- **Trees**: 159 -> 219 native `tree_*_lod1.glb` instances (still 0 baked 3D trees), 226 total registered entries.
- **Terraces/seams**: 13 new terraced retaining-wall segments (28+ total) with stairs; 8 seam sidewalk connectors bridging x=6945 & x=6900.
- **Cycle 5 audit**: 100% PASS (0 errors/warnings), 7 GLBs 2.691-3.196 MiB (all <=3.20), `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, global `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`.

## Cycle 5 Known Limitations (Cycle 6 targets)
- `diag_hauptpost_bridge` could be nearer SE oblique for a stronger gallery read; gallery still flat at 45+ m distance.
- ~210 standard blocks still basic rect shells; complex footprints simplified.
- More planted strips along Moenchebergstrasse/Lutherstrasse & boulevard median planting; on-street parking bays with cars.
- Budgets tight (2B 3.196, 4 3.167, 3 3.129 MiB) — trim redundant textures before more geometry.
- Hauptpost low-level corridor gap remains at oblique angles; steep east slope terracing incomplete.
