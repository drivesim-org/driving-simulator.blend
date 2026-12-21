# KS-036 — TÜV Hessen / Auefeld (Tier 2, Südstadt)

## Extent & Context
- `bbox_world`: `[4700, 5400, -4850, -4250]`
- `anchor_xz`: `[5050, -4550]` (terrain ~144–172 m, rolling southward/valley slope toward Frankfurter Straße)
- `supersedes`: `['kassel_tuev_hessen_pruefstelle']` (old `kassel_tuev_v300` model centered at `5395, -4415`)
- Neighbors: `KS-034`, `KS-035`, `KS-037`, `KS-039`.

## Key Features & Visual References
- **TÜV Hessen Prüfstelle & TÜV EMV Messhalle**: bespoke drive-through Prüfstelle hall at `x[5158..5184], z[-4278..-4258]` (3 inspection bays, status LEDs, canopy, glazed annex, blue roof mast/sign, totem); **TÜV EMV Messhalle** at `(5338,-4339)` exact 7-vertex footprint with blue TÜV base band, `TUEV HESSEN / EMV MESSHALLE` fascia signs, rooftop blue TÜV emblem mast, skylights/HVAC, forecourt totem/flag mast, painted bays & flush parked cars.
- **BUEROHAUS KASSEL 25.6 m Office Slab** (`5351,-4374`, gi=225): bespoke flat-roof office slab with concrete base/slab bands, 7-floor ribbon windows, glazed ground lobby, cantilevered entrance canopy, `BUEROHAUS KASSEL` fascia signs, roof mechanical penthouse/HVAC/antenna.
- **Frankfurter Straße commercial spine & tram corridor**: flush steel tram rails (`RM_RailSteelDE`), overhead catenary masts + cantilever arms + contact wires, **12 symmetric lattice cross-span wire portals**, smooth granite curbs, and flush `RM_ZebraWhiteDE` crosswalks. Bespoke full-footprint **LIDL** (`5083,-4289`, blue/yellow fascia + roof lantern + skylights + HVAC + totem + painted bay lines + cart corral + parked cars), **PREMIO REIFEN** (`5047,-4458`, red band/canopy + service bays + signage + totem + painted bays + parked cars), **REIFEN OCHS** (`5285,-4542`, yellow band + 3 roll-up bays + canopy + roof skylights + forecourt totem), **Verlag Dierichs / HNA Presse+Druck** (`5168,-4758`, 38-vertex exact shell, HNA signs, loading docks, sawtooth skylights, HVAC), **PreMotel** (`5378,-4673`, red signage + canopy), and **THW Ortsverband Kassel** (`5386,-4514`, blue band + THW signage + docks).
- **Bahnhof Niederzwehren tram/bus interchange** (`5205,-4565`): twin raised platforms with tactile strips, glass shelters, NVV H-stop pylons, KVG ticket automatons, double-sided KVG timetable vitrines, blue KVG info/departure totems, BAHNHOF NIEDERZWEHREN station sign, waste bins, benches, bike racks, and symmetric overhead cross-span portals.
- **Residential (Leuschnerstr / Credéstr / Auefeld / Schönfeld)**: 4-sided 3D windows, balconies, **gable roof dormers & brick ridge chimneys**, expanded warm plaster (cream/terracotta/ochre/rose/sage) & roof (clay/warm terracotta/brown/slate) palettes, **6 smooth granite-curbed paver sidewalks** on flat segments (`curb_wavy=0`, `road_hits=0`), granite `Baumscheibe` tree pits (slope-guarded), hooped steel bike racks, 8-color striped shop awnings, safe LED streetlamps, hedges, planters, bollards, StVO signs, and **312 native trees**.

## Cycle 3 Split & Outputs (PASS 100% — Score 8.4 / 10)
Split into **9 disjoint sub-block GLBs** (5 West + 4 East, all `<= 2.18 MiB`):
1. `ks036_w1_leuschner_n.glb` (`x < 5000, z >= -4345`): Leuschnerstr north, 42/42 blds, 2.177 MiB, 42 trees.
2. `ks036_w2_credestr_n.glb` (`x < 5000, -4490 <= z < -4345`): Credestrasse north, 63/63 blds, 2.157 MiB, 44 trees.
3. `ks036_w3_auefeld_n.glb` (`x < 5000, -4615 <= z < -4490`): Auefeld north & Credestrasse south, 69/69 blds, 1.949 MiB, 42 trees.
4. `ks036_w4_schoenfeld.glb` (`x < 5000, -4725 <= z < -4615`): Auefeld/Schoenfeld + flat Auefeld sidewalks/tree pits, 64/64 blds, 1.973 MiB, 44 trees.
5. `ks036_w5_sued.glb` (`x < 5000, z < -4725`): Southern residential & recovered sheds, 53/53 blds, 1.891 MiB, 38 trees.
6. `ks036_e1_tuev_north.glb` (`x >= 5000, z >= -4335`): TÜV Prüfstelle, LIDL + Lidl forecourt + north tram corridor, 11/11 blds, 1.768 MiB, 22 trees.
7. `ks036_e2_lidl_emv.glb` (`x >= 5000, -4440 <= z < -4335`): TÜV EMV Messhalle, BUEROHAUS KASSEL 25.6 m office slab, mid tram corridor, 25/25 blds, 1.703 MiB, 26 trees.
8. `ks036_e3_frankfurter_bahnhof.glb` (`x >= 5000, -4610 <= z < -4440`): Bahnhof Niederzwehren + platform furniture + 4 portals, PREMIO REIFEN, REIFEN OCHS, THW, + recovered gi=187 lobes, 35/35 blds, 2.113 MiB, 30 trees.
9. `ks036_e4_south_hna.glb` (`x >= 5000, z < -4610`): Verlag Dierichs/HNA, PreMotel, + recovered gi=333 lobes + 4 portals, 18/17 blds, 1.501 MiB, 24 trees.

All 9 masks strictly clipped inside `[4700.5, 5399.5] x [-4849.5, -4250.5]`, disjoint (`mask_overlaps = 0`), `baunatal_overlaps = 0`, `sacred_THA = 6/6`. All physics gates pass (`road_hits = 0`, `levitation = 0`, `wheel_sink = 0`, `curb_wavy = 0`). Total registered: 9 sub-block GLBs + 312 native trees = 321 entries in `landmarks.json`.

## Cycle 4 Updates (PASS 100% — Score 9.1 / 10)
- **Bahnhof Niederzwehren**: PIL-rendered KVG Kassel timetable poster decals (`SignKvgTt1DE`/`SignKvgTt2DE`) on all twin-sided platform vitrines; glass shelters upgraded with framed steel/glass pitched canopies (2x4 glazing panels, dark box-beam rafters + center ridge, gutter fascia, 4 corner posts), KVG blue header fascia signs and double-sided KVG timetable end lightboxes; overlapping ticket automatons & waste bin relocated off shelter footprints.
- **Paver pads**: 216 flat raised paver pad segments (8.5 cm `concrete_block_de` tops + buried `granite_de` skirts, no `BordsteinGranitDE` -> `curb_wavy=0`/`road_hits=0`) dynamically placed along Credestrasse, upper Leuschnerstrasse, Auefeld and southern road edges (28 W1, 32 W2, 54 W3, 42 W4, 60 W5).
- **Forecourts**: Lidl/TÜV/Premio got flush `RM_ZebraWhiteDE`/`RM_BayYellowDE` directional arrows & stop lines, 8 grounded galvanized twin-arm parking-lot light poles with concrete collars and LED heads, and 5 nested Lidl wire shopping trolleys (blue handles, casters) inside the cart corral.
- **Carwash canopy gi=364 `(5085.7,-4531.5)`**: Recovered as an elevated steel/glass roof canopy at `Y>=164.80 m` (>5.5 m clearance over ALL asphalt below) supported on 5 grounded off-asphalt (`v=+2.05` NW strip) concrete/steel piers; glass deck, steel soffit, perimeter/rib beams, blue eaves trim, `SignCarwashDE` (`AUTO WASCH / KASSEL CARWASH`) fascia signs. No road collider registered (drivable underneath).
- **West residential architecture**: 4-color shutters on main + secondary edges (ground+1st floor), 4 window rhythm classes (paired/narrow/std/ribbon), plaster stringcourse bands, `chamfered_concrete`/metal balcony stacks with up to 2 bays on top 2 apartment buildings per west block, and grounded entrance steps + granite cheeks + proud stone portal surround + brown door + fanlight + Vordach hood on top 5 buildings per west block.
- **Catenary**: 14 symmetric cross-span portals total — added E2 `z=-4367.0` and E4 `z=-4755.0` at verified asphalt-clear stations (1 E1, 4 E2, 4 E3, 5 E4).

### Cycle 4 Final GLB Metrics (all PASS, 9/9 <= 2.142 MiB)
1. `ks036_w1_leuschner_n.glb`: 1.984 MiB, 40,396 verts, 42/42 blds, 42 trees
2. `ks036_w2_credestr_n.glb`: 2.087 MiB, 45,367 verts, 63/63 blds, 44 trees
3. `ks036_w3_auefeld_n.glb`: 2.142 MiB, 40,082 verts, 69/69 blds, 42 trees
4. `ks036_w4_schoenfeld.glb`: 2.092 MiB, 38,379 verts, 64/64 blds, 44 trees
5. `ks036_w5_sued.glb`: 2.030 MiB, 35,557 verts, 53/53 blds, 38 trees
6. `ks036_e1_tuev_north.glb`: 1.849 MiB, 33,329 verts, 11/11 blds, 22 trees
7. `ks036_e2_lidl_emv.glb`: 1.744 MiB, 32,943 verts, 25/25 blds, 26 trees
8. `ks036_e3_frankfurter_bahnhof.glb`: 1.960 MiB, 41,443 verts, 36/35 blds (incl. carwash canopy gi=364), 30 trees
9. `ks036_e4_south_hna.glb`: 1.511 MiB, 25,169 verts, 18/17 blds, 24 trees

All physics gates pass (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`), `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, 312 native trees, 381/379 buildings.

## Cycle 5 Updates (PASS 100% — honest score 8.2 / 10)
- **Photoreal THA7 atlas**: `install_photo_window_atlas()` overrides `MaterialBank._ensure_tha7_window_tex` to `docs/game_assets/textures/window_atlas_de.jpg`; `THA7_UV` cells vary per bay/floor; `add_sill_ledge()` adds single-quad granite sills; `normalize_tha7_uvs()` maps auto-UV THA7 faces to `THA7_SHOP_UV` (0.598,0.035,0.660,0.455).
- **GDW 227b hero (KS-037 `add_gdw_villa_227b`)**: white gable villa on true K5qr OBB with clay roof/dormer/velux/Erker/arched porch/balcony/chimney/downpipes, timber annex with clerestory ribbon, picket fence+gate, utility boxes, GDW cube (`SignGdwCubeDE`), `227b` plaque (`SignHouse227bDE`), hedges, 10 backdrop trees; camera `commons_05`/`commons_06` calibrated (hdg 149.33, pitch 3.96, vfov 17.474, eye 2.38).
- **Bahnhof Niederzwehren**: asphalt-free lateral offsets give full 10-segment raised decks per platform + dual-edge continuous yellow tactile strips; shelter canopies have warren-truss lower chord/diagonals/mid purlins; LED departure display `SignDepBoardDE` on twin posts at (5206.4,-4564.0).
- **Carwash gi=364**: profiled galv pier capitals, 2 vacuum stations on NW strip, `LampStripWarmDE` soffit LED strips, hanging bay-divider frames above 5.2 m.
- **Paver pads**: sloped end ramps (0.65 m) appended to each run end.
- **Forecourts**: hatched keep-clear boxes (TUEV 2, Lidl 2, Premio 1) + extra far-row cars (TUEV +4, Lidl +7).
- **Re-rendered** after KS-037 GDW rebuild so `renders/cycle_05/` reflects the new villa.
### Cycle 5 Final GLB Metrics (all PASS, 9/9 <= 2.147 MiB)
1. `ks036_w1_leuschner_n.glb`: 2.054 MiB, 42,188 verts, 51 imgs, 42/42 blds, 42 trees
2. `ks036_w2_credestr_n.glb`: 2.034 MiB, 48,583 verts, 41 imgs, 63/63 blds, 44 trees
3. `ks036_w3_auefeld_n.glb`: 1.934 MiB, 41,658 verts, 40 imgs, 69/69 blds, 42 trees
4. `ks036_w4_schoenfeld.glb`: 2.147 MiB, 39,575 verts, 42 imgs, 64/64 blds, 44 trees
5. `ks036_w5_sued.glb`: 2.088 MiB, 36,837 verts, 40 imgs, 53/53 blds, 38 trees
6. `ks036_e1_tuev_north.glb`: 2.117 MiB, 47,753 verts, 44 imgs, 11/11 blds, 22 trees
7. `ks036_e2_lidl_emv.glb`: 2.038 MiB, 41,247 verts, 39 imgs, 25/25 blds, 26 trees
8. `ks036_e3_frankfurter_bahnhof.glb`: 2.141 MiB, 45,554 verts, 57 imgs, 36/35 blds, 30 trees
9. `ks036_e4_south_hna.glb`: 1.522 MiB, 25,041 verts, 38 imgs, 18/17 blds, 24 trees
Total 18.075 MiB, 368,436 verts, 312 trees, 381/379 buildings; road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, bad_emissive=0, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0.

## Cycle 6 Updates (PASS 100% — honest score 8.9 / 10)
- **E3 Frankfurter Str row houses**: `E3_WALLS` plaster hue cycle (cream-white, sage, warm, rose, cream, ochre, warm-cream, slate-blue, terracotta); stringcourse band on every E3 main facade; ground-floor glazed shopfronts with PIL fascias + striped awnings on `E3_SHOP_IDX = {4,10,11,18,19,27}` (min area 100 m2; awning skipped if the 1.05 m clearance line touches asphalt).
- **Bahnhof Niederzwehren**: second double-sided amber LED departure board at `(5195.0,-4557.5, yaw 43)`; 3 slim LED-totem lamp posts per platform (`t=0.06/0.50/0.94`); warm LED strip under each shelter front fascia.
- **Carwash gi=364**: vacuum stations moved to the open SE apron (4 at u=-5.6/-3.1/+3.1/+5.6, v=-2.95); new `add_carwash_tunnel_portal()` blue entry gantry at `u=-6.05` with pylons on the off-asphalt edges (`v=+2.12` / `-2.62`), drive lane (`v=-2.2..+1.6`) kept clear, blue header gantry at 5.52-6.24 m above road with AUTO WASCH fascia both faces, two blue foam-brush columns, overhead wrap brush under the soffit (underside >5.25 m).
- **Tree streaming**: `_boost_tree_radius()` re-registers KS-036 entries via `ksh` with `radius: 110.0` on all 312 native `tree_*_lod1` entries (`kbk.register_sector_scenes` default is 24 m => effR 27.6 m at High). `sv_commons_01` lm=40/40, `sv_commons_05` lm=63/63.
- **Budgets**: `BLOCK_MAX_MIB` (2.08 x8, 2.04 e4) + compaction fallbacks; total 17.483 MiB (was 18.075), max 2.0793 MiB.
- **GDW 227b hero (in KS-037)**: HDR `_GDW_BOOST` baseColorFactor + compact dormer roof/cheeks + tree-radius boost; engine wall (169,168,164) vs ref (166,166,162), roof (158,98,65), annex (80,79,70).
### Cycle 6 Final GLB Metrics (all PASS, 9/9 <= 2.079 MiB)
1. `ks036_w1_leuschner_n.glb`: 2.017 MiB, 42,188 verts, 51 imgs, 42/42 blds, 42 trees
2. `ks036_w2_credestr_n.glb`: 1.996 MiB, 48,583 verts, 41 imgs, 63/63 blds, 44 trees
3. `ks036_w3_auefeld_n.glb`: 1.916 MiB, 41,658 verts, 40 imgs, 69/69 blds, 42 trees
4. `ks036_w4_schoenfeld.glb`: 1.852 MiB, 39,575 verts, 42 imgs, 64/64 blds, 44 trees
5. `ks036_w5_sued.glb`: 2.051 MiB, 36,837 verts, 40 imgs, 53/53 blds, 38 trees
6. `ks036_e1_tuev_north.glb`: 2.079 MiB, 47,753 verts, 44 imgs, 11/11 blds, 22 trees
7. `ks036_e2_lidl_emv.glb`: 2.038 MiB, 41,247 verts, 39 imgs, 25/25 blds, 26 trees
8. `ks036_e3_frankfurter_bahnhof.glb`: 2.031 MiB, 47,728 verts, 60 imgs, 80 mats, 36/35 blds, 30 trees
9. `ks036_e4_south_hna.glb`: 1.504 MiB, 25,041 verts, 38 imgs, 18/17 blds, 24 trees
Total 17.483 MiB, 370,610 audit verts, 312 trees (radius 110 m), 381/379 buildings, 321 entries; road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, bad_emissive=0, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0, cyrillic=False.

## Cycle 7 Updates (PASS 100% — honest score 9.0 / 10)
- **E3 shopfronts**: `E3_SHOP_IDX = {4,5,6,7,10,11,18,19,27}`, `E3_SHOPS` extended (12 names), E3 shopfront margin 0.05, ground_h min(3.60, 1.14*floor_h), awnings guarded against asphalt.
- **Bahnhof**: `add_platform_clock()` (`make_clock_tex`, `SignClockDE` both faces) at (5202.6,-4560.2); +2 bins (5201.2,-4557.4; 5210.5,-4572.5), +2 bike racks (5199.5,-4552.5; 5216.5,-4585.0).
- **Carwash**: 3 RM apron arrows along the lane (u=-7.9/-2.9/+1.9), two `WASCHBAHN 1/2` bay plates (`SignBay1DE`/`SignBay2DE`) both sides under soffit at u=-1.05/+1.05.
- **West variation**: balconies 3/block, entrances 7/block, shutters `idx%4 != 3` with per-floor colour, extra stringcourse (`idx%5==2`), corner pilasters on `idx%4==1`.
- **GDW (KS-037 c8)**: roof (160,94,73), cube sign [1.60], 227b [1.40], fence t->16.4 + bollards/lamp/bin/sign pole, hedge 0.95 m.
### Cycle 7 Final GLB Metrics (all PASS, 9/9 <= 2.079 MiB)
1. `ks036_w1_leuschner_n.glb`: 2.051 MiB, 43,196 verts, 51 imgs, 42/42 blds, 42 trees
2. `ks036_w2_credestr_n.glb`: 2.051 MiB, 53,835 verts, 41 imgs, 63/63 blds, 44 trees
3. `ks036_w3_auefeld_n.glb`: 1.989 MiB, 43,842 verts, 40 imgs, 69/69 blds, 42 trees
4. `ks036_w4_schoenfeld.glb`: 1.964 MiB, 42,939 verts, 42 imgs, 64/64 blds, 44 trees
5. `ks036_w5_sued.glb`: 2.068 MiB, 37,353 verts, 40 imgs, 53/53 blds, 38 trees
6. `ks036_e1_tuev_north.glb`: 2.079 MiB, 47,753 verts, 44 imgs, 11/11 blds, 22 trees
7. `ks036_e2_lidl_emv.glb`: 2.038 MiB, 41,247 verts, 39 imgs, 25/25 blds, 26 trees
8. `ks036_e3_frankfurter_bahnhof.glb`: 1.979 MiB, 49,501 verts, 63 imgs, 83 mats, 36/35 blds, 30 trees
9. `ks036_e4_south_hna.glb`: 1.504 MiB, 25,041 verts, 38 imgs, 18/17 blds, 24 trees
Total 17.723 MiB, 384,707 audit verts, 312 trees (r=110 m), 381/379 buildings, 321 entries; road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, bad_emissive=0, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0, cyrillic=False.
