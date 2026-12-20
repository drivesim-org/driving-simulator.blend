# KS-034 — Auestadion / Eissporthalle / Damaschke (Tier 2, Südstadt)

## Sector Bounds & Terrain
- `bbox_world`: `[5300.0, 6000.0, -5450.0, -4850.0]` (700 m × 600 m), anchor `[5650.0, -5150.0]`, terrain anchor Y = 141.56 m ASL.
- Relief: 137.2 m–162.92 m. The stadium bowl interior sits flat at ~141.92–142.20 m ASL. The eastern hillside rises to ~148.2 m just behind Osttribüne (x ≈ 5805–5820), and the northwest corner rises up to 162.9 m.
- Supersedes: `['kassel_auestadion_tram_hub', 'kassel_eissporthalle_damaschke']`.

## Reference Analysis (DOP20 + Street Refs)
1. **Auestadion (Hero — Block 1)**:
   - Iconic Kassel football/athletics stadium (~18,600 capacity) set in the Auepark bowl.
   - **Pitch & running track (Cycle 2 flat raised deck)**: 60×100 m mown football pitch (10 light/dark grass stripes) inside a 400 m 8-lane terracotta athletics track (R_out=43.0 m, R_in=34.6 m, L_half=33.0 m, centered at 5734.0,-5159.0) on a clean flat apron deck at y=142.32 m / track 142.38 m / pitch 142.415 m (+0.12–0.22 m above verified max terrain 142.20 m) with full buried edge skirts — zero terrain Z-fighting. Crisp white 9-line track lanes, start/finish line, pitch touchlines, halfway line, center circle/spot, penalty boxes, goal boxes, penalty arcs, corner arcs and goalposts.
   - **Grandstands**: 10 stepped concrete terraces (Haupttribüne/Osttribüne) & 9/7 tiers (Nord/Süd/corners) lined with warm terracotta-orange & KSV red-white striped seating rows, front/mid concourse steel handrails, cantilevered roofs with standing-seam cladding ribs, full underside roof truss bracing (chords, V-web diagonals, purlins), and deep solid hillside retaining walls behind Osttribüne plunging to 139.0 m.
   - **Floodlight pylons**: 4 tall 32.5 m steel lattice masts with 2×5 lamp banks aimed at pitch center.
2. **Eissporthalle Kassel / Probonio Arena (Block 2)**:
   - Barrel-vault ice arena (centered 5627,-5076, yaw -24°, 74×56 m, 14.4 m height) with uniform continuous ribbed `ArenaRoofGreyDE` vault (14×14 quad mesh, 14 transverse steel arch ribs, 15 longitudinal standing-seam ribs, white gable arch capping rings), 3-band articulated facades (dark plinth, white mid-wall with continuous ribbon glazing + mullions, blue-grey fascia band, concrete pilasters & eave cornice), glazed protruding SW entrance foyer with mullions & blue canopy, and `PROBONIO ARENA` / `EISSPORTHALLE` signage on canopy, gable and Frankfurter-Straße fascia.
3. **Auestadion Tram Hub & Vorplatz (Block 2)**:
   - Raised platforms A/B along Frankfurter Straße and C/D at Vorplatz with yellow tactile paving strips; glass shelters (4 total incl. second Vorplatz shelter); NVV stop pylons; benches; StVO bollards; U-shaped steel bike racks; two transverse catenary termination portals; overhead contact wires; flush `RM_ZebraWhiteDE` crosswalks; continuous granite curb + sett gutter + concrete-block paver sidewalk + streetlamp rows along Frankfurter Straße and Vorplatz spur.
4. **Südstadt & Damaschke Residential/Government Fronts (Blocks 4 & 5, plus Block 3 Auepark)**:
   - Continuous offset street corridors (granite curbs, sett gutters, paver sidewalks, grounded Galv LED streetlamp rows) along 9 road segments across Blocks 2, 4, 5.
   - Flush `RM_ZebraWhiteDE` crosswalks across Ludwig-Mond-Straße and Frankfurter Straße south.
   - 3D projecting apartment balconies with concrete slabs, metal railings & side posts on residential blocks.
   - Concave/L-shaped footprints (xo3d, XwjG, SVLFG, etc.) recovered via road/block-masked rectangular wing decomposition (clear asphalt-free rectangular wings built with full windows, shopfronts, balconies & roofs).
   - Authentic local shop fascia signage on support posts: `SIEMES SCHUHCENTER`, `EDEKA ASCHOFF`, `KAMPS`, `OEKO BAU ZENTRUM`, `HOT GRILL`, `UHREN HECK`.
   - Auepark Großsporthalle (Block 3) with portal-frame arch roof, clerestory glazing, glazed SW lobby & `AUEPARK` sign; 47 native trees + hedges.

## Cycle 2 Sub-block Partition (5 disjoint GLBs, all <= 2.145 MiB)
1. `ks034_auestadion_arena.glb` — 2.118 MiB, 16,790 tris, 38 mats, `[5664, 5860] x [-5300, -5020]`
2. `ks034_eissporthalle_hub.glb` — 2.131 MiB, 22,596 tris, 49 mats, `[5540, 5664] x [-5300, -5020]`
3. `ks034_auepark_north.glb` — 1.459 MiB, 13,538 tris, 25 mats, `[5540, 6000] x [-5020, -4850]` + eastern strip
4. `ks034_suedstadt_west_government.glb` — 2.112 MiB, 14,000 tris, 30 mats, `[5300, 5540] x [-5450, -5150]`
5. `ks034_damaschke_south.glb` — 2.145 MiB, 24,358 tris, 43 mats, `[5300, 5540] x [-5150, -4850]` + `[5540, 5860] x [-5450, -5300]`

## Cycle 3 Updates (all 5 requested upgrades completed, 100% audit PASS, score 8.3/10)
- **Block 1 (`ks034_auestadion_arena.glb` — 1.929 MiB, 22,512 tris, 42 mats, 35 imgs):**
  - Procedural baseline SOF0 JPEG pitch turf textures (`PitchTurfLightDE`/`PitchTurfDarkDE`, 192×192, ~5.5 KB each) with seamless multi-scale blade grain, mown roller stripes & cross-mow sheen; procedural terracotta rubber track wear texture (`TrackTerracottaTexDE`).
  - Seat-tier depth: darkened concrete risers (`TerraceRiserDarkDE`), +0.22 m vertical seat-back shadow lips behind each row, and vertical stair aisles (`StadiumConcreteDarkDE`) at `sa in (-0.5, 0.0, 0.5)` on W/E stands and `(-0.5, 0.5)` on N/S stands + corner wedges.
  - Outer stadium perimeter galvanized post-and-rail barriers (N rim `z=-5256`, E hillside shoulder `x=5823`, S rim `z=-5062`) and 5 hex planters (`add_planter_safe`).
- **Block 2 (`ks034_eissporthalle_hub.glb` — 2.177 MiB, 23,538 tris, 54 mats, 56 imgs):**
  - Alternating metallic panel sheen bays across the Eissporthalle barrel vault (`ArenaRoofGreyDE` / `ArenaRoofLightDE` / `ArenaRoofDarkDE`) + light metallic crown ridge cap.
  - Annex top fascia alternating metallic panels; 3 SW ribbed roller dock doors (`GarageDoorSteelDE`) with dark steel jambs/lintels and yellow corner bollards; 2 NE service/spawn steel doors with metal rain hoods.
  - Glazed foyer ticket/cloakroom kiosk at `P(9.5,-36.5)` (`4.9×3.5 m`, `yaw=-24°`): concrete plinth, white walls, blue corner columns, 3 glazed ticket windows + counter sills, blue/white overhanging roof, `PROBONIO ARENA` mini sign.
  - 3 crosswalk connector stub sidewalks (curb + paver, width 1.9 m) + 2 planters + 2 StVO signs.
- **Block 3 (`ks034_auepark_north.glb` — 1.712 MiB, 17,150 tris, 29 mats, 25 imgs):**
  - `add_park_footpath()` terrain-conforming paver footpaths (`ParkPathSlabDE`, 2.0–2.1 m wide, buried skirts, 0 asphalt hits): eastern promenade (~188 m), task-Halle loop (~78 m), and NE spur; 3 benches, 3 park signs, 3 bollards along paths.
- **Block 4 (`ks034_suedstadt_west_government.glb` — 1.594 MiB, 15,120 tris, 35 mats, 45 imgs):**
  - Bespoke L-shaped Siemes Schuhcenter (`add_siemes_schuhcenter`, `Building_DEHE06180000tp0m`) built as 3 disjoint asphalt-free wings inside the concave OSM/LoD2 polygon: `se_front` (56.3×4.9 m, 278 m²), `cen_hall` (27.4×10.2 m, 279 m²), `ne_ret` (8.4×15.8 m, 132 m²) — ~689 m² total. Full retail showcase glazing, blue/red fascia bands, clerestory ribbons, parapet caps, roof HVAC/skylights, collision boxes, and bold `SIEMES SCHUHCENTER` signs.
  - 3 crosswalk connector stub sidewalks + 2 planters + 2 StVO signs.
- **Block 5 (`ks034_damaschke_south.glb` — 2.151 MiB, 24,442 tris, 43 mats, 53 imgs):**
  - 3 crosswalk connector stub sidewalks along Frankfurter Straße south + StVO sign. (Hex planters trimmed to stay <= 2.20 MiB.)

## Notes for Cycle 4+
- Individual seat-shell micro-fins every ~0.6 m inside grandstands if triangle budget permits.
- Block 2 (`2.177 MiB`) and Block 5 (`2.151 MiB`) are near the `2.20 MiB` ceiling; prune redundant props/textures before adding new geometry.
- Remaining wide central asphalt corridors on Frankfurter Straße / Ludwig-Mond-Straße need localized bus-bay / refuge island details that stay strictly outside `GM_ASPHALT`.

## Cycle 4 Updates (all 5 requested upgrades completed, 100% audit PASS, score 8.8/10)
- **Block 1 (`ks034_auestadion_arena.glb` — 2.144 MiB, 25,686 tris, 47 mats, 27 trees):**
  - Added diagonal X-bracing between all 4 rings on all 4 32.5 m floodlight lattice pylons.
  - Added 11 grounded trackside LED perimeter boards (`SignBoardKSVDE` / `SignBoardAuestDE`) along West & East straights with dark steel housings, steel top cap rails and buried concrete footings.
  - Built a twin-mast North grandstand video scoreboard (`SignScoreboardDE`, `11.8×4.35 m`) behind Nordtribüne on twin-tube steel columns with concrete pedestals, rear braces, cross-braced truss beams & rain hood.
  - Added 3 infield team dugouts along the West touchline with cantilevered metal roofs, bench & backboard.
  - Added lightweight MASK transition hedges (`add_light_hedge` with grounded dark foliage spines) and 6 native transition trees along stadium north rim.
- **Block 2 (`ks034_eissporthalle_hub.glb` — 2.158 MiB, 22,610 tris, 55 mats, 20 trees):**
  - Eissporthalle SW entrance plaza: 2 terrain-conforming concrete-paver aprons (`terrain_quad_oriented`, buried skirts) west & east of foyer; 5 lightweight timber-and-steel benches (`add_light_bench`); 2 hex concrete planters; 4 pedestrian lamps; 2 StVO signs; 2 U-shaped bike racks; 3 plaza-framing native trees.
  - Replaced bulky 32 m south hedge with lightweight MASK privet hedge and deduplicated 9 stacked LoD2/OSM duplicate footprints (`dedup_polys=True`, keeping named/tallest representative).
  - Added lightweight MASK transition hedges along Block 2 north edge + 2 transition trees toward Auepark.
- **Block 3 (`ks034_auepark_north.glb` — 1.806 MiB, 18,584 tris, 29 mats, 64 trees):**
  - Added 4 lightweight MASK transition hedges along Auepark south rim & promenade borders + 17 new native transition trees (47 -> 64 trees).
- **Block 4 (`ks034_suedstadt_west_government.glb` — 1.844 MiB, 18,592 tris, 48 mats, 23 trees):**
  - Siemes Schuhcenter customer forecourt: 3-bay marked cobble parking bay (`add_parking_bay`) with 3 sculpted detailed German parked cars (`0` wheel sink, 0.03–0.04 m terrain variance), `P SIEMES KUNDENPARKPLATZ` totem sign, Parkscheinautomat (`add_parking_meter_de`), `Z205` StVO sign, and 3 lot-framing native trees.
- **Block 5 (`ks034_damaschke_south.glb` — 2.156 MiB, 23,758 tris, 43 mats, 11 trees):**
  - Deduplicated 22 stacked duplicate LoD2/OSM footprint polygons (`dedup_polys=True`, keeping all shop-sign buildings & tallest/named representatives), tightening geometry from 24,442 -> 23,758 tris.

## Cycle 5 Updates (all 4 coordinator upgrades completed, 100% audit PASS, score 9.2/10)
- **Block 1 (`ks034_auestadion_arena.glb` — 1.978 MiB, 24,996 tris, 48 mats, 21 trees):**
  - Vibrant KSV red / warm orange / crisp white / blue VIP seat tiers on all 4 grandstands & corner wedges; pale concrete terrace risers (`StadiumConcreteDE`); widened pale concrete vertical stair aisles (`StairAisleConcreteDE`, 0.68 m) with yellow safety handrails (`StairHandrailYellowDE`).
  - West VIP/press-box glazed frontage under Haupttribüne roof eaves (29 white mullions, sill/header rails, lit interior ceiling strip) + interior canopy soffit LED lighting strips (`RoofSoffitLightStripDE`) on all 4 stands.
  - Relocated east parking strip to Block 6 `[5664,5860]x[-5050,-5020]`, removed overlapping orphan arches `xo22`/`xo2m` and bulky full hedge -> clean bowl, ~165 KB budget headroom.
- **Block 6 (`ks034_eiss_parking_lot.glb` — NEW disjoint split, mask `[5664,5860]x[-5050,-5020]`, anchor `(5770,-5025)`, 2.187 MiB, 24,842 tris, 34 mats, 18 trees):**
  - 4 marked cobble parking bays (24 stalls, `add_parking_bay`, white stall lines) with 23 sculpted detailed German parked cars (sedan/wagon/van, `wheel_sink=0`) + 1 smaller north-west bay with 3 cars (total 26 cars).
  - 2 bespoke sculpted team/charter buses (`add_team_bus`, 11.3×2.48 m, panoramic glass, pillars, AC pod, 6 wheels, team lettering): blue KSV Hessen coach `(5779,-5026.5)` & green charter coach `(5810,-5024)`.
  - 3 terrain-conforming paver footpaths (`add_lot_footpath`, buried skirts), 18 native tree-grid shade trees, 2 light benches, 2 StVO signs, blue `P` totem sign, rebuilt maintenance shed `Building_DEHE061800017FNa`.
- **Block 2 (`ks034_eissporthalle_hub.glb` — 2.002 MiB, 20,384 tris, 59 mats, 20 trees):**
  - Added `EISSPORTHALLE KASSEL` header fascia across glazed SW foyer top, `KASSEL HUSKIES` fascia sign on west gable, lit ticket-booth header sign, illuminated ticket-window/counter LED strips, 2 extra plaza lamp posts & 2 queue bollards.
  - Replaced 3 bulky benches with lightweight timber benches (`add_light_bench`) and retinted 14 flat roofs to gravel/bitumen grey.
- **Block 3 (`ks034_auepark_north.glb` — 1.810 MiB, 18,632 tris, 30 mats, 64 -> 97 trees):**
  - Added 33 new native Auepark / Karlsaue transition trees across 4 zones (0 extra GLB bytes; >= 6.9 m spacing; `tree_close_outside=0`), ceiling sector total at 187 native trees.
- **Block 4 (`ks034_suedstadt_west_government.glb` — 1.769 MiB, 17,568 tris, 50 mats, 23 trees):**
  - Retinted 21 dark matte concrete flat roofs to weathered gravel/bitumen grey (`RoofGravelGreyDE`/`RoofBitumenGreyDE`, 0 extra bytes); added skylight strips & second HVAC/chiller boxes on flat roofs >= 320 m²; lightweight benches.
- **Block 5 (`ks034_damaschke_south.glb` — 2.134 MiB, 23,474 tris, 46 mats, 11 trees):**
  - Retinted 44 dark matte concrete flat roofs to weathered gravel/bitumen grey; added skylight strips & second HVAC boxes on large flat roofs; lightweight bench.

## Cycle 6 Updates (all 4 coordinator upgrades completed, 100% audit PASS, score 9.5/10)
- **Block 1 (`ks034_auestadion_arena.glb` — `2.139 MiB`, `27,330 tris`, `48 mats`, `21 trees`):**
  - Split all grandstand terrace risers (W/E/N/S + 4 corner wedges) into pale concrete step kerb + tall (~0.76 m) inward pitch-facing vertical colored seat-back walls + dark upper shadow slots, added 3D seat-shell micro-fins (4 per segment across all 4 grandstands, 2 per wedge angle segment), and grounded yellow stair-rail vertical posts.
  - **Fixed inverted N/S inward normal bug (`inp_n = sign_face_n[1]`)**: North & South grandstands now face pitch with roofs cantilevering 8 m toward the field, bright forward-facing seat backs, handrails & soffit lights.
  - Added 4 new outer stadium rim understory hedges (`add_understory_hedge` at N rim, S rim, E hillside shoulder) under native rim trees.
- **Block 6 (`ks034_eiss_parking_lot.glb` — `1.788 MiB` (down from `2.187 MiB`), `19,032 tris`, `18 trees`):**
  - Added 27 terrain-conforming grey asphalt parking aisle patches (`add_parking_aisle_patch`, ~2,180 m² total, buried skirts, `0` road hits) + 18 4-corner terrain-fitted tree-pit grates (`add_tree_pit_grate`, buried -0.22 m skirts, `0` levitation).
  - Upgraded both team/charter coaches (`add_team_bus`) to smooth 11-point lofted rounded-roof tour coaches with raked windshields, recessed dark wheel-arch surrounds, horizontal-axle 6 wheels, wing mirrors, roof AC pods, and 6 horizontal rear engine-cooling louvres; fixed `_xform_point` yaw sign (`lyaw = -yaw_deg`) and placed at verified flat clear east lots `(5810,-5024,0°)` & `(5837,-5025,-6°)`.
  - Added `_add_compact_wheel` (8/10-seg single outer rim + arch backing quad) & `add_parked_car_compact`, reclaiming ~400 KB while keeping smooth lofted car bodies/glass/pillars/mirrors and `0` wheel sink.
- **Block 4 (`ks034_suedstadt_west_government.glb` — `1.700 MiB`, `16,514 tris`, `51 mats`, `23 trees`):**
  - Added `add_institutional_rooftop_upgrades()` to 9 tall flat-roof towers (`h>=17m`, span `>=9m`): crisp pale `RoofCopingPaleDE` parapet caps, curved/raised roof access hatches with steel service ladders, and secondary curbed skylight strips; replaced heavy hedge with `add_understory_hedge`.
- **Block 3 (`ks034_auepark_north.glb` — `1.199 MiB`, `9,476 tris`, `30 mats`, `97 trees`):**
  - Replaced heavier hedges with `add_understory_hedge()` and added 7 new east Auepark promenade / east belt privet/hornbeam understory hedge segments beneath native trees (freed ~611 KB, 0 road hits, 0 levitation).
- **Block 2 (`ks034_eissporthalle_hub.glb` — `1.998 MiB`, `20,302 tris`, `20 trees`) & Block 5 (`ks034_damaschke_south.glb` — `1.969 MiB`, `21,010 tris`, `11 trees`):**
  - Updated remaining hedge calls to `add_understory_hedge()`; added `add_beam_world()` segs LOD tuning (thin poles/handrails use 3-seg prisms), reducing Block 5 from `2.134 -> 1.969 MiB` and Block 2 from `2.002 -> 1.998 MiB`.

## Cycle 7 Updates (all 5 coordinator upgrades completed, 100% audit PASS, score 9.65/10)
- **Block 1 (`ks034_auestadion_arena.glb` — `2.129 MiB`, `27,138 tris`, `53,118 verts`, `51 mats`, `32 imgs`, `21 trees`):**
  - Added subtle sun-bleached per-bay-block seat tone alternation across all 4 grandstands and 4 corner wedges using 3 new texture-free solid materials (`StadiumSeatKsvRedBleachedDE`, `StadiumSeatRedSunDE`, `StadiumSeatOrangePaleDE`) hashed across circumferential bay blocks & tiers — richer aerial and pitch-level seating patchwork with 0 texture bytes.
  - Deduplicated 20 overlapping segment-seam standing-seam roof ribs on East/South stands (`n_seg=8` shares seam rib vertices), freeing ~10 KB to keep Block 1 comfortably at `2.129 MiB`.
- **Block 6 (`ks034_eiss_parking_lot.glb` — `1.844 MiB`, `19,648 tris`, `40,314 verts`, `38 mats`, `21 imgs`, `18 trees`):**
  - Painted 3 tour-coach staging bays around the 2 sculpted coaches `(5810,-5024)` & `(5837,-5025)` plus spare east Bay 3 `[5845.5,5857.5]x[-5031.0,-5027.6]` (`add_coach_bay_markings`: crisp yellow perimeter frames, white dashed center axis & transverse nose/tail bars, corner yellow hatch ticks) over 5 terrain-conforming asphalt coach apron patches.
  - Added double-post yellow German engine-idling sign `REISEBUS PARKPLATZ / MOTOR AUS . LEERLAUF VERBOTEN` (`SignCoachIdleDE`, double-sided 2.55×0.95 m with concrete footings, rain hood & collision box) at `(5824.7,-5022.6)` plus blue `P REISEBUSSE` totem (`SignCoachPDE`) beside spare Bay 3 at `(5843.8,-5031.8)`.
- **Block 2 (`ks034_eissporthalle_hub.glb` — `2.097 MiB`, `21,736 tris`, `42,533 verts`, `61 mats`, `58 imgs`, `20 trees`):**
  - Added 6 terrain-conforming yellow tactile crossing landing pads with raised tactile guidance rib bars (`add_tactile_landing_pad`, buried -0.22 m skirts, `0` levitation, `0` road hits) at Hub A/B & Vorplatz crosswalk landings.
  - Added 4 crisp double-sided NVV departure timetable boards (`make_nvv_board_tex` + `add_nvv_departure_board`: NVV blue header, 5 rows of lines/destinations/minutes, twin galvanized posts with concrete footings & dark steel rain hoods) around Hub B shelters and Vorplatz.
  - Added 5 galvanized post-and-rail `BusShelterGlassDE` glass windbreak railing runs (`add_hub_glass_railing`, buried posts -0.40 m, top/bottom rails, translucent glass panels) off Hub B & Vorplatz shelters; added 2 timber-and-steel benches, 3 octagonal planted concrete bowl planters (`add_light_planter`, zero new 35 KB texture), and 2 StVO signs.
- **Block 4 (`ks034_suedstadt_west_government.glb` — `1.797 MiB`, `17,940 tris`, `35,688 verts`, `53 mats`, `50 imgs`, `23 trees`):**
  - Added `B4_S_E` 2-stall parallel cobble curbside bay `[5377.0,5387.4]x[-5415.75,-5413.4]` with 2 grounded sculpted cars (`add_curbside_parallel_bay`, `wheel_sink=0`), paired curb-stub sidewalk `(5376.2,-5417.55)->(5392.0,-5417.55)`, grounded bench, and planted bowl planter.
- **Block 5 (`ks034_damaschke_south.glb` — `2.119 MiB`, `23,126 tris`, `45,297 verts`, `52 mats`, `53 imgs`, `11 trees`):**
  - Added 2 curbside parallel cobble parking bays (`B5_haydn_E [5745.0,5755.4]x[-5379.8,-5377.45]` with 2 sculpted cars & `B5_parkS_1 [5350.0,5360.4]x[-4880.0,-4877.65]` with 1 sculpted car), paired granite curb + paver sidewalk curb stubs on north edges, 2 timber benches, and 1 planted bowl planter (`add_light_planter`, zero new 35 KB texture); trimmed bay count to stay within 2.14 MiB comfort budget.
- **Block 3 (`ks034_auepark_north.glb` — `1.340 MiB`, `11,582 tris`, `22,834 verts`, `35 mats`, `27 imgs`, `97 trees`):**
  - Added 7 German park steel trash bins (`add_park_trash_bin`: dark green drums, steel rims/lids, galvanized band, buried posts) along the east promenade & south spur.
  - Added 3 U-shaped galvanized bicycle rack clusters (10 hoops total via `add_u_bike_rack_cluster`, buried legs & mid braces along the promenade and spur).
  - Added 4 crisp timber Auepark walking-trail signpost clusters (`add_auepark_signpost`: treated timber posts with steel caps + 4 fanned directional fingerboards `AUEPARK RUNDWEG 1.2 km / KARLS-AUE 650 m . SPORTHALLE 180 m` + pointed forest-green arrow tips) and 2 angled timber/steel park map lecterns (`add_auepark_map_lectern`, `SignAueMapDE`), plus 2 extra promenade benches beneath the 97 native trees (`0` baked trees).

## Cycle 8 Updates (All 4 Cycle 7 Targets + Close-Up Verification Completed, 100% audit PASS, score 9.75/10)
- **Block 1 (`ks034_auestadion_arena.glb` — `2.1293 MiB`, `27,138 tris`, `53,118 verts`, `51 mats`, `32 imgs`, `21 trees`):** Kept cleanly `<= 2.14 MiB` comfort target; verified pitch-level patchwork seating, pylons, scoreboard, dugouts & rim hedges/trees unchanged with 0 errors/warnings.
- **Block 2 (`ks034_eissporthalle_hub.glb` — `2.1535 MiB`, `23,588 tris`, `46,181 verts`, `65 mats`, `59 imgs`, `20 trees`):**
  - Added `add_eissporthalle_annex_rooftop_details()`: 4 pale-curbed blue-tinted skylight strips with center dividers, 4 mushroom roof exhaust vents, 1 louvered rooftop HVAC chiller box, and a 2nd exposed SW loading-dock roller door (`u=48.0,v=-16.0`) with jambs/lintel & yellow bollards.
  - Added Vorplatz C/D transit accents: 2 tactile connector pads linking `tact_Vor_E` toward Platform C/D, 6 anthracite `urban_bollard` curb accents, and `add_vorplatz_led_indicator()` (`SignVorplatzLedDE` dark-matrix DFI board `C / D VORPLATZ / RT 4 DRUSELTAL 2 min / RT 5 BAUNATAL 6 min` on twin galvanized posts with dark steel rain hood & solid non-emissive amber beacon bar).
- **Block 3 (`ks034_auepark_north.glb` — `1.4963 MiB`, `13,740 tris`, `27,105 verts`, `47 mats`, `28 imgs`, `97 trees`):**
  - Added 3 sculpted lightweight locked bikes/e-scooter (`add_bike_or_scooter`) at existing promenade U-bike racks (`(5900.92,-5139.5)` blue commuter bike, `(5902.68,-5139.5)` teal e-scooter, `(5901.56,-5068.0)` red commuter bike).
  - Added compact `add_ebike_rental_dock()` at `(5901.8,-5102.0)`: terrain-conforming 5.4×2.4 m paver pad + buried skirts, 4 teal charging pedestals with status displays & green LEDs, gantry rails, yellow dock-end bumpers, 2 docked e-bikes, and upright `AUEPARK E-BIKE / LEIHSTATION . 24 H LADEN` totem sign (`SignEbikeDockDE`).
- **Block 4 (`ks034_suedstadt_west_government.glb` — `1.7969 MiB`) & Block 5 (`ks034_damaschke_south.glb` — `2.1188 MiB`, `<= 2.14 MiB`):** Kept clean with 0 errors/warnings; verified Haydn/Damaschke curbside parallel bay cars & curb stub via new close-up camera.
- **Block 6 (`ks034_eiss_parking_lot.glb` — `1.8511 MiB`, `19,760 tris`, `40,538 verts`, `38 mats`, `21 imgs`, `18 trees`):**
  - Added terrain-conforming painted white `"BUS"` apron stencils (`add_bus_road_stencil`) at `(5824.7,-5027.4)` and spare Bay 3 `(5851.5,-5029.2)`.
- **Diagnostic cameras (`kassel_sector_helpers.py`):** Added 5 Cycle 8 close-up diagnostic cameras: `diag_c8_coach_lot_close`, `diag_c8_damaschke_bays`, `diag_c8_eiss_annex_roof`, `diag_c8_vorplatz_led`, `diag_c8_auepark_ebike`.

## Cycle 9 Updates (Polish & Budget Consolidation, 100% audit PASS, score 9.80/10)
- **Signage (`add_fascia_sign`):** Fixed viewer's-right tangent to `(nz, -nx)` in world (X East, Z South) so all fascia signs (stadium, Eissporthalle, NVV, retail shop signs, trail signs) read left-to-right without mirroring.
- **Block 2 (`ks034_eissporthalle_hub.glb` — `2.1542 MiB`, `22,704 tris`, `44,015 verts`, `65 mats`, `59 imgs`, `20 trees`):**
  - Replaced heavy `urban_bollard` calls on Vorplatz C/D with lean 8-seg `add_urban_bollard_light` (anthracite base + white reflective collar + cap, ~64 verts vs 799), saving ~2,166 verts.
  - Removed 2 occluded SW loading-dock doors (`du_d=-9,0`) inside main hall volume, retaining exposed SW dock door at `du_d=9` (`u=43`).
- **Block 6 (`ks034_eiss_parking_lot.glb` — `1.8876 MiB`, `19,764 tris`, `40,546 verts`, `39 mats`, `22 imgs`, `18 trees`):**
  - Added un-mirrored crisp amber-on-black front destination header boards (`SignCoachDestDE`: `KASSEL . TEAMBUS / KSV HESSEN 1893`) above both coaches' raked front windshields.
- **Blocks 1, 4, 5 (`ks034_auestadion_arena.glb` `2.1096 MiB`, `ks034_suedstadt_west_government.glb` `1.6744 MiB` / `32,828 verts`, `ks034_damaschke_south.glb` `2.0631 MiB` / `43,791 verts`):**
  - Geometry consolidation reduced GLB sizes cleanly below `2.15 MiB` target while keeping all Cycle 1–8 content and 0 audit errors/warnings.
- **Diagnostic Cameras:** Widened `diag_c8_coach_lot_close` (hdg `75.2°`, vfov `84°`), raised `diag_c8_eiss_annex_roof` (`eyeHeight=20 m`), refined `diag_c8_vorplatz_led` (`5644.2,-5215.8`, hdg `161°`).
- **Cycle 9 Build Summary:** `build/cycle9_build_summary.json` (193 registered entries = 6 GLBs + 187 native trees, 0 road/lev/sink/curb/mask/Baunatal issues, THA 6/6 intact).
