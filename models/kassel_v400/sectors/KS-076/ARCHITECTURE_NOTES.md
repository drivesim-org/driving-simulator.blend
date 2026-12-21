# KS-076 — Philippinenhof-Warteberg / Warteberg — Architecture Notes

- **Sector**: KS-076, Tier 3, district Philippinenhof-Warteberg, Kassel
- **bbox_world**: `[5800, 7400, -10850, -9400]` (1600 m E-W × 1450 m N-S)
- **anchor_xz**: `[6550, -10125]`
- **Supersedes**: `kassel_philippinenhof_warteberg` (legacy single entry removed)
- **Terrain**: FSB heights roughly 150–227 m. North half (Philippinenhof, Holländische Straße retail plain) sits ~152–175 m; the southern half climbs the Warteberg / Hegelsberg ridge to ~200–227 m. Buildings sample `max_ground` around each footprint and bury their base 1.3 m below the lowest sampled corner so nothing floats on the slope.
- **Reference imagery**: `refs/aerial_dop20.jpg` (DOP20 orthophoto + LoD2 height overlay), `refs/street_refs/commons_01..10` (Wikimedia Commons street views along Holländische Straße, Philippinenhöfer Weg, Warteberg, Weidestraße).

## Ground Truth (matched LoD2 / OSM)
- **1408 matched building footprints** inside the bbox (`gt["buildings"]`):
  - 174 with LoD2-measured heights (`Building_*`), 1234 OSM-only default height (~10.65 m)
  - 92 real non-default heights, 95 with OSM `levels`
  - Typology mix: ~931 generic houses, 126 residential, 55 apartments, 31 house, 20 garages, 19 semidetached, 17 detached, 14 greenhouse, 5 school, 5 retail, 3 commercial, 2 church
  - Footprint areas: median ~104 m², p75 ~141 m², p95 ~485 m²
- **Retail / commercial anchors** (Holländische Straße & Hegelsbergstraße, north strip):
  - tedox (5943, -9625, 5728 m²), REWE (5817, -9715, 2168 m²), Lidl (6215, -9677, 1569 m²), Aldi (6118, -9605, 1909 m²), Rossmann (6362, -9716, 788 m²), Werner Stange (5920, -9839, 246 m²), Outlaw Kassel GmbH (6169, -9569, 460 m²), Nahkauf (6471, -10222, 791 m²), Bäckerei Riede (6313, -10136), Kiosk Niemeyer (6708, -10320), Spar Express (6069, -9570), Becker Sonderposten (6269, -9579), Mühlenladen (5814, -10153), Anka Lebensmittelmarkt (6117, -9415), Fräulein Klecks (6139, -9460), plus wholesale halls along Holländische Straße.
- **Hero landmarks**:
  - **Zionskirche** (6406, -9824, 774 m², 16-pt OSM polygon): Otto Bartning 1949 Notkirche — rectangular nave with shallow gable, continuous eave-height clerestory ribbon on both long sides, tall gable-end windows, white-plastered community hall wings on the uphill flank, and the tapered 1950s bell tower with saddle slate cap + gold cross at the NW corner. Modelled bespoke via PCA-frame box decomposition matching the 16-pt LoD2 outline.
  - **Sporthalle Hegelsberg** (6561, -9818, 1318 m²) + Schule Hegelsberg (6532, -9805 / 6557, -9759 / 6565, -10421 / 6588, -10481): large flat-roof school complex with clerestory glazing strips.
  - **St. Laurentius** (unnamed OSM church way/266534111, 6695, -10099, 443 m², 6-pt polygon): Josef Bieling 1962 hall church in red Dutch clinker, tall narrow slit windows with concrete fins, concrete entrance portal on the street-facing side, large east-gable cross window, and a free-standing red-brick campanile with concrete cap and cross on the SW flank. Footprint derived from the real OSM polygon (OBB yaw -23.4°).
  - **Fatih Camii** (6013, -9560, 212 m²): 2-storey cream-plaster community building with mullioned shopfront/entrance, arched heads and copper-green octagonal cupola with crescent finial (community mosque on Holländische Straße; modest dome only — no large Ottoman mosque volume exists here).
- **Transit / streets**:
  - Holländische Straße carries KVG tram tracks (FSB `tram_rails` rails 793 & 870, ~80 pts each, from ~(5800, -9628) NE to ~(6173, -9400)); modelled as `RM_TramRailSteel` steel ribbons +0.016 m above asphalt plus contact wire + green catenary masts. (Note `rails` stat shows 3 track pieces because 2 FSB rails + 1 OSM tramway line.)
  - 14 FSB stop poles → NVV stop pylons at real positions; extra OSM tram-stop pylon/shelter at Hegelsbergstraße in N1.
  - 2–4 glass/dark bus shelters at main stops (REWE/tedox, Nahkauf, St. Laurentius, Hegelsberg), zebra crossings at 4 OSM zebra anchors in N1, 1 traffic signal, benches/planters/bollards/post boxes/signs from OSM anchors.

## Sub-block GLB Split (6 GLBs, all ≤ 2.20 MiB when built; audit cap 2.50 MiB)
| ID | File | Rect (x0,x1,z0,z1) | Built / Cand | Verts | Size (MiB) | Trees |
|---|---|---|---|---|---|---|
| n1 | `ks076_n1_hollaendische_zentrum.glb` | 5800–6360, -10050–-9400 | 232 / 232 | 49,009 | 2.121 | 40 |
| n2 | `ks076_n2_hegelsberg_zionskirche.glb` | 6360–7400, -10050–-9400 | 245 / 246 | 43,212 | 2.097 | 92 |
| s1 | `ks076_s1_ahnabreite_west.glb` | 5800–6200, -10850–-10050 | 254 / 255 | 36,953 | 2.083 | 86 |
| s2 | `ks076_s2_caldener_warteberg.glb` | 6200–6500, -10850–-10050 | 299 / 306 | 45,966 | 2.086 | 84 |
| s3 | `ks076_s3_weidestrasse_laurentius.glb` | 6500–6760, -10850–-10050 | 234 / 234 | 43,904 | 2.094 | 84 |
| s4 | `ks076_s4_alt_philippinenhof_ost.glb` | 6760–7400, -10850–-10050 | 135 / 135 | 23,557 | 1.382 | 78 |
| **Total** | 6 GLBs | 1600 × 1450 m | **1399 / 1408** | 242,601 | 11.86 | 464 |

(9 candidates dropped: 9 failed footprint-clear-of-asphalt after shrinking to ≥9/12 m².)

## Implementation (build/build_ks_076.py)
- **Custom ultra-light shell emitter** (`build_shell`): buried wall quads (base `gmin_all - 1.3`), proud plinth band, gable/hip roofs for 4-pt footprints with 0.30 m overhang on tall buildings, generic ridge/hip roof for convex n-gons (`ridge_poly`), flat deck with parapet + fan for everything else (incl. all commercial halls & schools, matching actual roof type in most halls).
- **Footprints** come straight from `gt["buildings"][i]["polygon_world"]`, cleaned (`clean_poly` simplifies near-collinear vertices), clipped to the block rect (0.8 m margin), and shrunk toward the centroid in steps (1.0 → 0.52) until no sample covers `GM_ASPHALT` (pad 0.25–0.32 m).
- **Windows**: `add_windows` lays out per-face frame + THA7WindowAtlasDE glass quads (+ sills), role-dependent bay counts: apartments get a stairwell glazing strip + a single balcony band, schools/large public get wide ribbon glazing, residential gets regular bays on all 4 faces; garage/shed doors on tiny sheds. All glass uses the single `THA7WindowAtlasDE` material.
- **Shopfronts** (`add_shopfront`): ground-floor glazing band + mullions + branded solid-colour fascia + textured sign board (`make_shop_sign_tex`) + canopy for the 20 named shops in `SIGN_TABLE`.
- **Roof clutter**: chimneys on 1-of-3 pitched roofs, skylights, flat-roof HVAC boxes + stair bulkheads + skylight strips on commercial halls.
- **Bespoke heroes**: `build_zionskirche`, `build_laurentius` (+ `_add_tower`), `build_fatih`, `decorate_sports_hall`.
- **Streetscape per block**: NVV pylons at real FSB poles, OSM tram stop, bus shelters (glass_dark, green KVG/NVV fascia), zebra crossings via `RM_ZebraCrossingDE` flat quads +0.018 m over `surface_y(mode="road")`, StVO signs at OSM anchors (5/block max), benches/hex planters/bollards/post box from `furniture_de`, clipped hedges (`add_hedge_safe`, 7–9 m segments, clear of asphalt), granite curbs (`add_safe_curb`, 15–44 m runs filtered for slope ≤0.028 m & low curvature, `add_curb_ribbon` style `granite_de`), lamps (`add_lamp_row_custom` compact welded pole+head, dedup 11 m), zebra signals, tram rails + catenary in N1.
- **Trees**: native `tree_*_lod1.glb` entries via `sc.tree_instances` (234 linden, 115 oak, 115 birch), 464 total, min separation 8.8 m within sector and seeded cross-sector ≥6.2 m, 4.2 m footprint margin, 2.1 m asphalt pad. (Note: `mapkit.register_tree` does not persist a `species` key on the returned entry, so the builder explicitly sets `entry["species"] = sp` for `register_sector_scenes`; otherwise everything falls back to linden.)
- **Physics finalize**: `sanitize_colliders` shrinks/drops collision boxes grazing asphalt; `finalize_clean_physics` prunes opaque faces whose vertices lie over asphalt in dy [-0.35, 5.20) and anchors floating components with a thin skirt column (or leaves hedge-leaf cards exempt).
- **Export**: raw Blender glTF export then `compact_and_validate_glb` loop from (jq 82, side 448) down to (34, 256) until ≤2.20 MiB. Three blocks ended at jq=76/384 (~2.09–2.10 MiB), two at jq=82/448, s4 at jq=82/448 (1.38 MiB).
- **Registration**: `kbk.register_sector_scenes("KS-076", scene_specs, supersedes=['kassel_philippinenhof_warteberg'])` with explicit disjoint `extra_masks` (block rect inset 0.15 m). Result: 470 sector entries (6 GLBs + 464 trees), 0 mask overlaps, sacred THA 6/6 intact.

## Cycle 1 Audit
- **PASS 100%** (`qa/audit_cycle_01.json`): all 6 GLBs format PASS, road_hits 0, levitation 0, wheel_sink 0, curb_wavy 0 on every GLB; registration PASS; global mask_overlaps 0, baunatal_overlaps 0, sacred_THA 6/6, tree_close_outside 0.
- 9 of 1408 footprints skipped (failed clearance); 32 road-hit faces auto-pruned in s3; a few floating components anchored by finalize (2 n1, etc.).

## Known Weaknesses / Cycle 2 Queue
1. **Hero fidelity**: Zionskirche & St. Laurentius are decomposed OBB-box approximations of curved/irregular plans — no Bartning timber-truss roof silhouette, tower parapet detail crude, St. Laurentius has no folded concrete/wood ceiling relief, campanile very plain.
2. **Residential detail**: box walls with regular windows only; no balconies (except 1 band on apartments), no bay windows, dormers (except skylights), gutters/downpipes, fences/garden walls — the Warteberg hillside reads as clean repeated boxes.
3. **Material/color monoculture**: wall palette is a small set of solid/polyhaven plaster + brick mats; roof colours mostly slate/clay; little per-building variation, so the aerial reads uniform.
4. **Vegetation density**: only 464 native trees across 2.32 km² (real Warteberg/Kassel has far more private garden trees); hedges tiny (1–2 per block), no garden allotments interior planting.
5. **Streetscape sparsity**: 14 real NVV stops mostly without shelters (4 shelters total); tram only in N1 along Holländische Straße; no visible tram vehicle, parked cars, bins, bike racks; most OSM crossings lack markings (only 4 zebras); curbs only ~18 short runs across 1600×1450 m; lamps sparse.
6. **Ground/terrain**: no parking-lot aprons/driveways (buildings sit directly on raw terrain/sidewalk-less ground); flat terrain skirt around buildings on the slope can leave gaps at downhill corners.
7. **Signage**: 20 sign boards ± small; brand fascia colours approximated; some OSM shop names lack exact facade correspondence.

---

## Cycle 2 Upgrade (9 sub-block GLBs, 721 entries = 9 GLBs + 712 trees)

- **Block split (9 disjoint X-strips, 0 mask overlaps):**
  - n1 `ks076_n1_hollaendische_west`: x[5800,6175] z[-10050,-9400] — Hollaendische Str. West retail axis, tedox, REWE, Aldi, Fatih Camii, Werner Stange, tram corridor (123/123 built, 2.186 MiB, 51,943 v, 58 trees)
  - n2 `ks076_n2_hollaendische_mitte`: x[6175,6330] — Lidl, Outlaw, Becker Sonderposten, greenhouses (84/84, 1.294 MiB, 18,926 v, 72 trees)
  - n3 `ks076_n3_hegelsberg_zionskirche`: x[6330,6470] — Zionskirche, Rossmann, Hegelsbergstr. housing (91/91, 2.110 MiB, 28,490 v, 78 trees)
  - n4 `ks076_n4_hegelsberg_ost`: x[6470,7400] — Sporthalle Hegelsberg, Schule Hegelsberg, east housing (179/180, 1.956 MiB, 38,432 v, 102 trees)
  - s1 `ks076_s1_ahnabreite_west`: x[5800,6112] z[-10850,-10050] (189/190, 2.087 MiB, 34,480 v, 74 trees)
  - s2 `ks076_s2_staufenberg`: x[6112,6322] (183/190, 1.941 MiB, 36,253 v, 80 trees)
  - s3 `ks076_s3_caldener_nahkauf`: x[6322,6504] — Nahkauf, Buergerhaus (182/185, 2.006 MiB, 42,109 v, 76 trees)
  - s4 `ks076_s4_weidestrasse_laurentius`: x[6504,6712] — St. Laurentius, Spielhaus, Kita, Kiosk Niemeyer (200/200, 2.155 MiB, 45,725 v, 80 trees)
  - s5 `ks076_s5_alt_philippinenhof_ost`: x[6712,7400] (165/165, 2.071 MiB, 37,579 v, 92 trees)
- **Cycle 2 changes in `build/build_ks_076.py`:**
  1. **Per-block curated tinted PBR palettes**: 5 wall PBRs (3 base + 2–3 tinted 256px plaster/brick; 20 wall tones sector-wide) + 3 roof PBRs + metal roofs; `BLOCK_WALLS`/`BLOCK_ROOFS`.
  2. **Residential facade kit** (`add_facade_kit`): shutters (4 colours), projecting sills, 1–2 dormers with tiny gable caps, 3D balcony slab + parapet + rails, entrance porches with posts + roof, bay windows (Erker), eaves gutters + downpipes, chimneys on pitched house roofs, roof windows, solar panels; gable vents/louvres.
  3. **Heroes rebuilt**:
     - `build_zionskirche`: Bartning 1949 Notkirche — raised ridge spine + 14 exposed timber roof fins, 8 projecting buttresses + slat panels on long sides, clerestory ribbon + multipane gables, rubble-brick east chancel apse with cross window, masonry entrance porch, stepped tower plinth + clock plates + saddle slate cap.
     - `build_laurentius`: Josef Bieling 1962 red clinker hall — 5 tall slit windows per side with chunky 3D folded concrete fins (0.62 m proud), 6 saw-tooth folded ceiling monitors with glazed faces, massive concrete entrance portal + cantilevered cross + steps + forecourt apron, east cross window with concrete tracery, stepped red-brick campanile with 4 concrete corner fins + tall concrete cross.
     - `build_fatih`: simplified to authentic 2-storey cream-plaster VIKZ community centre — flat roof, small parapet finial, arched upper-window trim, glazed ground-floor loggia with piers + canopy, rooftop HVAC; NO copper dome.
  4. **Retail & forecourts**: 24 signs (+KITA AHNABREITE, KITA PHILIPPINENHOF, SCHULE AM WARTEBERG, BUERGERHAUS), 4 shop-band controls, 23 curated forecourt sites tiled in 4m paver cells with polygon-accurate clearance, 24 lean parked cars (`add_lean_car`: ~260 verts, oriented body + glass greenhouse + 6-gon wheels + lights/bumpers).
  5. **Streets & crossings**: 45 OSM + curated crossing anchors -> zebra bars on all OSM crossings (surface subdividing at <=1.0 m so every vertex hugs road crown at +0.018 m); 6 traffic signals; 10 named shelters with green NVV fascia; 34 sidewalk + granite curb strips (slope-gated <=1.9%, 15-pt chunks); 22 curb ribbons; 76 lamps; 29 StVO signs; 1 glass recycling bank; 23 lean alpha-MASK hedges (3 cards/station only, no inner core, -66% verts).
  6. **Tram corridor (n1)**: merged centerline of both FSB tram rails; cobble median track bed (75 cells) + 4 steel rails (298 quads, 1.435m gauge) + contact + messenger wires + droppers + 15 green KVG catenary masts with bracket arms.
  7. **Trees**: 712 native `tree_*_lod1.glb` (linden 315, oak 200, birch 99, conifer 98), min_sep 6.6 m, cross-block/cross-sector >=6.4 m.
- **Audit**: `qa/audit_cycle_02.json` 100% PASS, 0 road_hits / 0 levitation / 0 wheel_sink / 0 curb_wavy across all 9 GLBs.
- **Visual score**: 6.9 / 10 (Cycle 1: 5.8). See `qa/critique_log.md` Cycle 2 section for remaining defects.

---

## Cycle 3 Upgrade (16 sub-block GLBs, 758 entries = 16 GLBs + 742 trees)

- **Block split (16 strictly disjoint sub-blocks, all <= 2.20 MiB build target):**
  - `ks076_n1a_hollaendische_west_retail` x[5800,5975] z[-10050,-9400] — tedox, REWE, Werner Stange (41/41, 1.929 MiB, 40,131 v, 26 trees)
  - `ks076_n1b_hollaendische_west_ost` x[5975,6175] — ALDI, Fatih Camii, Spar Express, Outlaw, KITA Ahnabreite, tram corridor east (82/82, 2.192 MiB, 50,515 v, 44 trees)
  - `ks076_n2_hollaendische_mitte` x[6175,6330] — Lidl, Becker Sonderposten forecourts (84/84, 2.009 MiB, 46,924 v, 76 trees, 717 forecourt cells / 26 cars / 3 corrals)
  - `ks076_n3_hegelsberg_zionskirche` x[6330,6470] — Zionskirche, Rossmann (91/91, 2.183 MiB, 47,289 v, 80 trees)
  - `ks076_n4a_hegelsberg_nord` x[6470,6680] — Sporthalle Hegelsberg, Schule Hegelsberg (115/115, 1.878 MiB, 43,262 v, 58 trees)
  - `ks076_n4b_hegelsberg_ost` x[6680,7400] — east housing (65/65, 1.485 MiB, 29,617 v, 44 trees)
  - `ks076_s1a_ahnabreite_west` x[5800,5990] z[-10850,-10050] (119/119, 1.937 MiB, 40,646 v, 48 trees)
  - `ks076_s1b_ahnabreite_ost` x[5990,6112] — Kita Ahnabreite, housing (71/71, 1.324 MiB, 25,046 v, 30 trees)
  - `ks076_s2a_staufenberg_west` x[6112,6220] (79/79, 1.672 MiB, 32,764 v, 32 trees)
  - `ks076_s2b_staufenberg_ost` x[6220,6322] — Baeckerei Riede (111/111, 1.926 MiB, 42,512 v, 48 trees)
  - `ks076_s3a_caldener_nahkauf_west` x[6322,6385] — Buergerhaus west (93/93, 1.520 MiB, 30,492 v, 62 trees)
  - `ks076_s3b_nahkauf` x[6385,6504] — Nahkauf, Buergerhaus (92/92, 2.110 MiB, 46,609 v, 18 trees)
  - `ks076_s4a_weidestrasse_kita_schule` x[6504,6620] — Spielhaus, Kita, Schule am Warteberg (98/98, 2.137 MiB, 46,753 v, 46 trees)
  - `ks076_s4b_laurentius` x[6620,6712] — St. Laurentius, Kiosk Niemeyer (102/102, 2.086 MiB, 42,410 v, 36 trees)
  - `ks076_s5a_alt_philippinenhof` x[6712,6920] (87/87, 1.764 MiB, 36,079 v, 50 trees)
  - `ks076_s5b_philippinenhof_ost` x[6920,7400] (78/78, 1.719 MiB, 34,558 v, 44 trees)

- **Cycle 3 changes in `build/build_ks_076.py`:**
  1. **100% building recovery**: footprints assigned by polygon centroid to 16 sub-blocks, never clipped at internal cuts (only outer sector bbox `OUTER_FIT_RECT`); tiny-garden-shed fit down to 0.8 m2 with shrink floor 0.16 -> **1,408/1,408 built, 0 failed**.
  2. **Slope-tolerant sidewalks/curbs**: `_gauss_smooth_y` (median-of-3 + arc-length Gaussian sigma=4.0/5.5/7.5, NO curvature-clamp divergence) validated against exact 1 m-bin audit simulation `_curb_bin_sim` (step <= 0.038 m, curv <= 0.074); emits `BordsteinGranitDE` top strip + riser + outer skirt + terrain-draped `concrete_block_de` 1.7 m apron with buried retaining skirt, strictly clear of GM_ASPHALT -> **74 runs across all 16 sub-blocks (10/10 southern hilly sub-blocks covered, 3-5 runs each)**.
  3. **Hilly commercial forecourts**: 2.8 m terrain-draped paver cells w/ 0.40 m skirts (`_drape_direct_quad`) clipped to sub-block rect & cleared of asphalt/buildings (9-point test) -> **2,954 cells**, plus parking-bay stripes (`RM_ParkingStripeWhite`), **122 parked cars**, `add_cart_corral` (8 corrals: 4 posts + rail loop + mesh back panel, welded/grounded), `add_pylon_sign` (6 double-sided 3.55 x 1.62 m pylon signs on galvanized pole + concrete plinth).
  4. **Residential garden kit** (`add_garden_kit`): terrain-hugging 3.6 m paved driveways (2 patches max per house), pleated timber front fences (panel slats + top rail + mid batten + post quads), low stone/concrete retaining walls w/ concrete coping on south slopes (`cz < -10050`); facade kit density raised (KIT_DENSITY 1.05-1.25) -> dormer/porch/balcony/bay coverage >50%; dormers now built on gable AND hip roofs with cheeks/glazing/mullion/pitched cap; double-eave gutters + downpipes + fascia shadow strip; gable vent louvres.
  5. **Road markings**: `RM_ZebraWhite` bars thickened to 0.66 x 3.4 m (pitch 1.30) across 50 crossing anchors (OSM + curated per sub-block); `add_lane_markings` emits 211 dashed 2.5 x 0.15 m centre-line dashes (`RM_LaneLineWhite`) along primary/secondary/tertiary roads using smoothed tangents.
  6. **Heroes**: Zionskirche (`roof_zion_slate_de` + `roof_zion_charcoal_de` folded ridge monitor w/ raised clerestory slots, ridge cap, 9 bold 3D timber roof fins projecting past eaves; taller 21.4 m tower, corner posts, clocks). St. Laurentius (`roof_laurentius_slate_de`; 8 large 2.0 m saw-tooth monitors +1.38 m with concrete cheeks/glazing/flashing; campanile concrete gallery rings, 4 corner posts, dark belfry recesses + 6 horizontal louvers/face, concrete cross).
  7. **Asset budget**: all PBR base presets capped at 256 px in `register_extra_mats`; 12 ROOF/WALL PBR variants 256 px; 16 GLBs all <= 2.192 MiB.
- **Audit**: `qa/audit_cycle_03.json` 100% PASS — 16/16 GLBs PASS, road_hits 0, levitation 0, wheel_sink 0, curb_wavy 0, registration PASS (758 entries), global PASS (29,410 entries, 19,569 masks, 0 overlaps, 0 Baunatal overlaps, sacred THA 6/6).
- **Visual score**: 7.8 / 10 (Cycle 2: 6.9). See `qa/critique_log.md` Cycle 3 section for remaining defects for Cycle 4.


---

## Cycle 4 Upgrade (16 sub-block GLBs, 1,034 entries = 16 GLBs + 1,018 native trees)

- **Cycle 4 changes in `build/build_ks_076.py`:**
  1. **Pitched roofs for nonconvex n>4 footprints**: `build_shell` now generates a PCA-axis ridge/hip roof for all n>4 houses (not just convex), validates that the clamped ridge sits inside every edge (dot <= -0.08) and falls back to flat only for awkward concave outlines -> **206 of 263 nonconvex pitched houses recovered** (Cycle 3: 0).
  2. **New NVV/KVG transit vehicles** (`add_nvv_bus`, `add_kvg_tram`, `add_tram_platform`, `_box_oriented`, `_panel`): 2 KVG trams on Hollaendische median tracks (n1a 5887.2,-9589.5 yaw 23.9; n1b 6097.4,-9468.8 yaw 43.0; 19.6 m, white/green/blue livery, articulated bellows, pantograph, destination "LINIE 4 DRUSELTAL"), 9 NVV buses (n1a, n2, n3, s2a, s3b, s4a, s4b, s5a, s5b; 11.6 x 2.45 m, white/blue/green, doors, roof pods, destination "LINIE 52 ..."), raised tram stop platform at Hegelsbergstrasse (n1b, centered 6131.8,-9436.1 yaw 43.6, 12 x 1.9 m, granite edge + tactile strip + H board).
  3. **Church plazas**: `build_st_laurentius_plaza` (s4b, paved apron in church local frame u[-5..6.2] v[-20.2..-13.0] + granite landing strip + stone retaining wall + 2 timber benches + 2 hex planters + notice board "ST. LAURENTIUS" + lamp + bin + bike hoop), `build_zionskirche_plaza` (n3, SE gable forecourt + entrance walk + stone wall + 2 benches + 2 planters + notice board "ZIONSKIRCHE" + lamp + bin + bike hoop); 8 curated native trees (4 per church, via `add_curated_tree`).
  4. **Garden lawns & allotment patches** (`add_garden_lawns`): 156 terrain-draped patches (14 per south sub-block, 8 in n4a/n4b), 3.2–3.0 m sub-cells using existing `grass` PBR (256 px) or `AllotmentSoilDE` solid.
  5. **Street life**: `add_lean_bench` (~110 verts timber-slat bench replacing 1,344-vert `add_german_park_bench` on OSM benches), `add_lean_glass_bank` (~340 verts Altglas bank replacing 4,292-vert furniture bank), `add_litter_bin`, `add_bike_rack`, `add_street_life` (bins/bike hoops near shelters & shops, parking-meter anchors defined though meters mostly skipped due placement clearance).
  6. **Trees**: `TREE_COUNTS` raised 742 -> 1,018 (+276) and species mix broadened (linden/oak/birch/broadleaf/conifer), min_sep 6.4 m; 6.4 m cross-sector guard retained.
  7. **Facade & budget tuning**: per-bay window aspect variation (±10–15 %) and loft sills on main faces; KIT_DENSITY n3 1.15 -> 1.05; forecourt cell 2.8 -> 3.3 m; parked cars scaled down 20–45 % in dense retail blocks (122 -> 94) to hold every GLB <= 2.19 MiB.
- **Audit**: `qa/audit_cycle_04.json` 100% PASS — 16/16 GLBs format+physics PASS, road_hits 0, levitation 0, wheel_sink 0, curb_wavy 0, registration PASS (1,034 entries), global PASS (37,902 entries, 20,497 masks, 0 overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, tree_close_outside 0).
- **Sizes**: max 2.188 MiB (s4b), all 16 <= 2.188 MiB; total 29.96 MiB, 624,293 verts.
- **Visual score**: 8.2 / 10 (Cycle 3: 7.8). See `qa/critique_log.md` Cycle 4 section for Cycle 5 queue.

---

## Cycle 5 Upgrade (16 GLBs all <= 2.15 MiB, 1,034 entries = 16 GLBs + 1,018 native trees)

- **Cycle 5 changes in `build/build_ks_076.py`:**
  1. **Vehicle detail**: `add_nvv_bus` / `add_kvg_tram` split glass band into dark lower + `TramGlassReflectDE` upper pane, seat-headrest silhouettes (`TramInteriorDE`), recessed doors with dark jambs + step + leaf split, front/side/rear destination displays, "NVV"/"KVG" logo plates, 8-gon wheels via new `_wheel_disc` (buses 4, trams 6 bogie wheels); bus route labels by line (52/54 HEGELSBERG, 62 WARTEBERG, 24 PHILIPPINENHOF).
  2. **Platform**: `add_tram_platform` (n1b Hegelsbergstrasse) upgraded with compact 3.3 x 0.9 m glass halt canopy (posts, 3-pane glass back + side panes, roof, green fascia), timber bench (`base_y` at deck top), litter bin, double-sided destination/timetable pylon (2 FAHRPLAN panels + 4|52 header), H name board; deck/edges/tactile strips rebuilt as shared strips.
  3. **Church plazas**: `build_st_laurentius_plaza` rebuilt with 12x8 shared-grid ~0.94 m paving (warm axial runner + cross band, concrete/cobble rows), real 4-step granite stair flight (landing v=-10.60..-11.78, 4 x 0.40 m treads, 4 risers, nosing strips, sloping stone cheek walls + top/bottom piers with caps) anchored via new `PORTAL_INFO["laurentius"]` captured in `build_laurentius`; running walls rebuilt as shared strips with 7/3 piers + overhanging cap stones. `build_zionskirche_plaza` rebuilt with 8x8 shared-grid paving + warm runner, 2-step gable stoop with cheek piers, shared-strip walls with 5 piers each.
  4. **Nonconvex roof clutter**: `build_shell` stores actual ridge height (`roof_h_out`) + `roof_is_flat` + `ridge` metadata (PCA frame, vc, width, y_r, rh). `add_roof_clutter` rewritten to place chimneys (with concrete cap slabs), skylights, solar panels on the true roof plane of all pitch roofs (`ridge` interpolation) and hatches/vents on flat fallback decks. `add_facade_kit` now gives gutters + downpipes + fascia to all n>4 ridge roofs and a single dormer (reduced w/h/prot/mid-slope) where `spec["dormers"] > 0` and not flat-fallback; gable vents still restricted to n==4.
  5. **Shared-vertex emitters** (new): `_drape_grid_shared` (axis/rotated node grids, per-cell material, boundary skirts), `_drape_ribbon_shared` (curved curved-station strips), `_emit_strip_shared` (per-station K-point strips, list normals supported), `_wheel_disc`, `_orient_box`. Applied to forecourts, church plazas, sidewalks (granite top strip/riser/skirt shared ribbons + apron ribbon), garden lawns and border beds, platform deck.
  6. **Headroom restored**: forecourt `cell` 3.3 -> 2.8 m (2,024 -> 2,954 cells), all parked-car factors 1.0 (94 -> 122 cars), `KIT_DENSITY["n3"]` 1.05 -> 1.15. Total mesh verts 599,381 (Cycle 4: 624,293); all 16 GLBs <= 2.15 MiB (`export_scene max_mib=2.15`), max 2.144 MiB (s4b), total 29.01 MiB.
  7. **Landscaping**: `add_garden_lawns` uses shared grids per patch + 0.42 m soil / yellow / lavender flower border beds around all 4 edges + clipped screening hedge on 1/3 of patches.
  8. **Materials**: added `TramGlassReflectDE`, `TramInteriorDE`, `NVV_DarkTrimDE`, `FlowerYellowDE`, `FlowerLavenderDE` solids (zero texture bytes).
- **Audit**: `qa/audit_cycle_05.json` 100% PASS — 16/16 GLBs format+FSB physics PASS, road_hits 0, levitation 0, wheel_sink 0, curb_wavy 0, registration PASS (1,034 entries), global PASS (38,791 entries, 20,560 masks, 0 overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, tree_close_outside 0, dup_ids 0, cyrillic false).
- **Renders**: `renders/cycle_05/` 5 diagnostics + 10 SV + 10 comparison sheets; close-up QA in scratch `crops_c5/` (`v6_*.jpg`).
- **Visual score**: 8.7 / 10 (Cycle 4: 8.2). See `qa/critique_log.md` Cycle 5 section for remaining defects for Cycle 6.

---

## Cycle 6 Upgrade (16 GLBs, max 2.124 MiB, 1,034 entries, 595,389 verts)

- **Cycle 6 changes in `build/build_ks_076.py`:**
  1. **Lean street props** (cut 4,165 verts for headroom, same collision/anchors): `add_lean_stop_pylon` (H header plate + timetable frame + FAHRPLAN + mini bin), `add_lean_post_box` (yellow cabinet/hood/slot/plates), `add_lean_bollard` (drop-post with two red rings), `add_lean_planter` (6-gon tapering shell + soil mound + 3 botanical cards), plus `_reg_lean_prop`, `_scene_sign` (cached sign keys), `_double_plate`.
  2. **Vehicles**: buses/trams gain glass mullion grids (2 per pane + transom), interior bench-back/seat/handrail bands, dark lens surrounds + amber strips + grille bars; `add_lean_car` gains grille, dark lamp surrounds, white license plates and steel roof racks (vans + every 3rd car).
  3. **Stairs**: St. Laurentius stair cheeks gained sloped stone balustrade + concrete coping + galvanized handrail (3 faces) + two balusters/side; Zionskirche stoop gained granite nosing strips and two-post sloped steel handrails both sides.
  4. **Roofs**: `build_shell` multi-axis ridge search (PCA major/minor, OBB long/short, two longest edge axes at thresholds -0.08 then 0.0) + star-shaped apex roof fallback (`ridge kind="apex"`); `add_roof_clutter` supports apex interpolation; n>4 dormers perform ridge-distance checks and mid-slope placement.
  5. **Landscaping**: `add_garden_lawns` reshapes 40 patches into beveled octagons with continuous beveled border beds, adds `add_hedge_lite` (lean 40-vert low hedge) on >100 patches, and places 8 `add_allotment_cluster` sites (3.2x2.2 m glazed gable greenhouse + 2.15x1.7 m timber tool shed + raised soil bed, collision boxes).
  6. **Platforms**: `add_tram_platform` canopy widened to 4.6 x 0.9 m with full-depth end windscreens + front return glass, 6 posts, mullions, LED soffit strip, illuminated timetable case + Liniennetz map board; n1b platform width 1.9->2.3 m; second platform added in n1a at (5855.4,-9605.1) yaw 24.8, 12 x 2.1 m, name "REWE TEDOX".
  7. **Budget**: max 2.124 MiB (n3), min 1.316 (n4b), total 28.79 MiB, 595,389 mesh verts (Cycle 5: 599,381). All GLBs <= 2.15 MiB with jq=82 side=448 (no forced degradation).
- **Audit**: `qa/audit_cycle_06.json` 100% PASS — 16/16 PASS, road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, registration 1,034 entries, global 39,077 entries / 20,373 masks / 0 overlaps / Baunatal untouched / THA 6/6 / tree_close_outside 0 / dup_ids 0.
- **Renders**: `renders/cycle_06/` (5 diag + 10 SV + 10 sheets); QA close-ups in scratch `crops_c6/`.
- **Visual score**: 9.0 / 10 (Cycle 5: 8.7).

---

## Cycle 7 Upgrade (16 GLBs, max 2.128 MiB, 1,034 entries, 622,079 verts)

- **Cycle 7 changes in `build/build_ks_076.py`:**
  1. **Vehicles**: new solid `TramGlassSkyDE` + `LampGlowWarmDE`; `_streak_panel` slanted reflection streaks; buses and trams get a bright sky-reflection crown band + two diagonal streaks per side pane and door, plus front/rear windscreen sky bands and rear glass reflection, with interior silhouettes/mullions moved proud of the glass. `add_lean_car` rewritten with a trapezoidal sloped greenhouse (raked windscreen/hatch, two side panes separated by painted B pillar, A/C pillars, belt rail, painted roof cap) and 8-gon wheels; roof racks re-fitted to the narrower roof.
  2. **Church stairs**: St. Laurentius cheek walls, balustrades, newel piers and retaining-wall pier shafts -> `SandstoneBuffDE`; 4 cast-iron stair lanterns (pole, base collar, cage frame, glowing `LampGlowWarmDE` core, pyramid cap + finial) on the newel piers; Zion stoop cheeks warm sandstone.
  3. **Roofs**: `n == 4` dormers clamped below ridge (`dy0 + dh <= ridge_y - 0.42`, min 0.55 m, cap_rise fitted). Nonconvex ridge search now 14 axes at thresholds -0.08/0/0.12/0.26/0.42 plus a max-clearance apex grid search for strongly concave footprints (d0 >= 0.03) -> flat-fallback decks 27 -> 16.
  4. **Landscaping**: beveled octagon reshape extended to ~86% of lawn patches (`bevel = made not in (7, 13)`); greenhouse -lz wall split to a real open doorway with slid-open glazed leaf, lintel/jambs, two interior timber benches with soil trays + potted flowers/leaf cards, tall staked plants, blue water butt and raised-bed vegetable clumps.
  5. **Stops/roofs**: `add_lean_stop_pylon` has a shared-vertex 12-gon circular StVO H disc (H atlas cell + dark SignBack backing disc) and green route sub-plate. Commercial flat roofs: 2-5 alternating box HVAC/AHU units with louvre band and 8-gon exhaust stacks, two duct runs, extra vent stacks, rooftop solar rows on >= 850 m2 halls. n1a tram platform widened 2.3 m (canopy/timetable already present).
  6. **Budget/export**: target `max_mib=2.13`, manifest cycle 7. Max 2.128 MiB (s4b), total 28.908 MiB, 622,079 verts; n1b/n3 at jq=76/384 (2.056/2.059), others jq=82/448.
- **Audit**: `qa/audit_cycle_07.json` 100% PASS — 16/16 PASS, 0 errors/warnings, road_hits/levitation/wheel_sink/curb_wavy = 0, registration 1,034 entries, global 39,328 entries / 20,430 masks / 0 overlaps / Baunatal 0 overlaps / THA 6/6 / cyrillic false.
- **Renders**: `renders/cycle_07/` (5 diag + 10 SV + 10 sheets); QA close-ups in scratch `crops_c7/` (22 shots + 6 contact sheets `c7_sheet_0..5.jpg`).
- **Visual score**: 9.2 / 10 (Cycle 6: 9.0).

---

## Cycle 8 Upgrade (16 GLBs, max 2.088 MiB, 1,045 entries, 669,795 verts)

- **Cycle 8 changes in `build/build_ks_076.py`:**
  1. **Translucent vehicle glass**: `register_extra_mats` lazily hooks `mat_bank.get` to build glTF `BLEND` materials `VehGlassBlueDE` (0.34/0.46/0.60, alpha 0.42) and `VehGlassSmokeDE` (0.10/0.13/0.17, alpha 0.50) with coat (Blender wipes `bpy.data` per export reset, so they are created on demand). New solid `CabinWallDE`. `add_nvv_bus` / `add_kvg_tram` rebuilt glass stacks: opaque cabin wall at +0.004, interior bench/seat/handrail silhouettes at +0.007..+0.011, BLEND smoke lower + blue upper panes at +0.018..+0.020, crown band/streaks + slimmer mullions at +0.024..+0.030 (side panes, doors, windscreen/rear glass with driver/dash silhouettes). New shared-vertex `_wheel_arch_ring` (14 verts) + wheels moved proud (`W*0.5+0.052` bus, `+0.050` tram).
  2. **Cars**: thicker pillars, BLEND upper sky bands on side panes + windscreen/rear hatch, door handles, wing mirrors, rounded wheel-arch lip + well recess, tire discs flushed to body side; `box()` rewritten as shared 8-vertex box (saves ~150 verts/car).
  3. **Roofs**: per-corner ridge UVs `(0,0),(w_u,0),(w_u,vb),(0,va)`; fallback branch builds a pitched gable "tent" roof (2 slopes + 2 gable triangles + ridge metadata) over the largest inscribed OBB rectangle (scale search 0.86..0.38) with the remaining footprint as a low skirt deck.
  4. **Greenhouses/allotments**: glazing bars on side + gable walls; interior 2-tier seed shelf with 8 soil trays/seedlings, trellis with climbing leaf cards, two hanging baskets, floor pots, glazed cold frame with lettuce rows; `CLUSTER_BLOCKS` expanded to 12 (added s1b, s3b, s5b, n4b).
  5. **Commercial roofs + islands**: planned axis-aligned roof plant (oriented AHU louvre row, round exhaust stacks, duct main + cross-overs, hatch with railing cage, solar rows, parapet rails); new `add_forecourt_islands` places 11 curbed 8-gon granite planting islands with soil, shrub leaf cards, flower clumps and one native shade tree (via `sc.add_tree`) in n1a/n1b/n2/n3 forecourts.
  6. **Headroom**: shared wheel-arch rings, shared car boxes, catenary resample 3.4 m; export target `max_mib=2.12`. Max 2.088 MiB (n3), min 1.418 (n4b), total 30.177 MiB, 669,795 verts.
- **Audit**: `qa/audit_cycle_08.json` 100% PASS - 16/16 PASS, 0 errors/warnings, road_hits/levitation/wheel_sink/curb_wavy = 0, registration 1,045 entries, global 39,833 entries / 20,447 masks / 0 overlaps / Baunatal 0 overlaps / THA 6/6 / cyrillic false. GLB probe confirms `VehGlassBlueDE`/`VehGlassSmokeDE` export as `alphaMode=BLEND`.
- **Renders**: `renders/cycle_08/` (5 diag + 10 SV + 10 sheets); QA close-ups in scratch `crops_c8/` (19 shots incl. `zoom_bus_car_c8.jpg`, `zoom_gh_s1b.jpg`).
- **Visual score**: 9.3 / 10 (Cycle 7: 9.2).

---

## Cycle 9 Upgrade (16 GLBs all <= 2.10 MiB, max 2.068 MiB, 1,060 entries, 687,447 verts)

- **Cycle 9 changes in `build/build_ks_076.py`:**
  1. **Vehicle glass/interior**: `CabinWallDE` lightened to (0.52, 0.55, 0.58); new dark solids `CabinSeatDE`, `CabinDashDE`, `CabinFloorDE`; BLEND glazing tuned (`VehGlassBlueDE` 0.42/0.56/0.70 alpha 0.34, `VehGlassSmokeDE` 0.16/0.21/0.27 alpha 0.42). Buses/trams have 3D seat/headrest rows, stanchions, handrails, warm ceiling lamp, floor, driver seat + dash + steering wheel behind windscreen, rear benches; cars rebuilt with BLEND windscreen/hatch/side panes over light cabin walls + dark seat/dash/steering/wiper silhouettes using raked-plane helpers.
  2. **Wheels**: `_wheel_disc` now builds 3 extruded 8-gon rings (inner/outer tread + recessed rim dish to hub center) for buses/trams/trams; inline car wheel loop builds tire tread + sidewall annulus + recessed rim dish + wheel-well backing quad; car lights/grille converted from boxes to flat lens quads, arch ring 4 segments.
  3. **Fallback roofs**: new `_poly_margin`, `_tent_ray_extent`, `_hist_max_rect`, `_find_tent_rects` (greedy multi-tent inscribed rectangle decomposition up to 4 bands). `build_shell` builds pitched gable bands spanning the polygon cross-section with slopes, gable ends, ridge cap ribbons, zinc gutters + fascia + corner downpipes, ridge skylights; flat skirt decks removed. `add_roof_clutter` handles `kind=="tent"` on main band mid-slope.
  4. **Retail roof plant**: per-retailer configs for LIDL, ALDI, REWE, TEDOX, BECKER SONDERPOSTEN, ROSSMANN (AHU/stack/duct/skylight/solar/hatch/rail counts + accent materials `RetailOrangeDE`, `RetailRedDE`, existing brand solids); generic hall layout retained.
  5. **Islands**: `add_forecourt_islands` expanded to dense 25-point apron lattice, caps n2 9 / n1a 7 / n1b 5 / n3 7, two island radii (1.95/1.60 and 1.58/1.27), tree fallback spots, flower clumps, occasional timber bench; placed 26 islands (n1a 6, n1b 5, n2 9, n3 6).
  6. **Headroom/export**: `_prune_solid_uvs` removes TEXCOORD_0 from untextured solid-material primitives before `compact_and_validate_glb` (-0.10..-0.27 MiB/block). Export cap `max_mib=2.10`, manifest `cycle: 9`. Max 2.068 MiB (n3), min 1.342 MiB (s1b), total 28.717 MiB, 687,447 verts.
- **Audit**: `qa/audit_cycle_09.json` 100% PASS - 16/16 PASS, 0 errors/warnings, road_hits/levitation/wheel_sink/curb_wavy = 0, registration 1,060 entries, global 41,795 entries / 20,577 masks / 0 overlaps / Baunatal 0 overlaps / THA 6/6 / cyrillic false.
- **Renders**: `renders/cycle_09/` (5 diag + 10 SV + 10 sheets); QA close-ups in scratch `crops_c9/` (22 shots + 6 contact sheets + montages).
- **Visual score**: 9.4 / 10 (Cycle 8: 9.3).

---

## Cycle 10 Upgrade (16 GLBs <= 2.15 MiB, max 2.148 MiB, 1,060 entries, 704,865 verts)

- **Cycle 10 changes in `build/build_ks_076.py`:**
  1. **Materials**: new solids `CabinHeadlinerDE`, `CabinSeatTrimDE`, `RoofBallastDE`, `RoofPaverDE`; BLEND alphas `VehGlassBlueDE` 0.30, `VehGlassSmokeDE` 0.36.
  2. **Car cabins (`add_lean_car`)**: recessed interior wall at 0.70*zb, front firewall + rear bulkhead, headliner + floor pan, 2 front seats with trim inserts + separate headrests, steering wheel/column, dash cowl, rear bench with 3 headrests, parcel shelf, corner-wrapped rear lights + high brake bar.
  3. **Tent bands**: `_band_overlap_interval` clips secondary bands at main-band overlap (slopes/ridge/gable/gutters), triangular valley flashing strips, secondary skylights, bigger main gutter outlet heads.
  4. **Retail roof plant**: duct elbows + accent flange collars, perimeter paver/ballast trays, ballast pads under AHU/stack rows, paved walkway strips, twin-bay glass skylight strips vs BECKER heavy mushroom vents.
  5. **Islands**: sandstone planter blocks + MASK shrub cards on every island, hedge links between neighbouring islands (8 total), n3 cap 8.
  6. **StL stairs**: 3 intermediate balusters/coping, inner twin-bar dark iron handrail on brackets with scroll finials; Zionskirche stoop centre post + ball finials.
  7. **Headroom**: tram bed/rails cell_m 2.8-2.9, catenary resample 4.8 m / droppers 1-in-4 -> n1b back to jq=82/448 (2.148 MiB). Export `max_mib=2.15`, manifest cycle 10. Total 29.288 MiB, 704,865 verts.
- **Audit**: `qa/audit_cycle_10.json` 100% PASS - 16/16 PASS, 0 errors/warnings, road_hits/levitation/wheel_sink/curb_wavy = 0, registration 1,060 entries, global 41,789 entries / 20,577 masks / 0 overlaps / Baunatal 0 overlaps / THA 6/6 / cyrillic false.
- **Renders**: `renders/cycle_10/` (5 diag + 10 SV + 10 sheets); QA close-ups in scratch `crops_c10/` (14 shots + montages).
- **Visual score**: 9.5 / 10 (Cycle 9: 9.4).

---

## Cycle 11 Upgrade (16 GLBs <= 2.10 MiB, max 2.100 MiB, 1,063 entries, 697,663 verts)

- **Cycle 11 changes in `build/build_ks_076.py`:**
  1. **Headroom trims**: chimney cap slab only on even `idx`; residential window sills 1-in-5 (was 1-in-3); `add_tram_rails` bed cell 5.2 m, rail strips unsplit (`cell_m=None`); `add_catenary` resample 5.2 m + droppers 1-in-5; `build_zionskirche_plaza` paving 7x7; `add_sidewalks_block(dense_step=0.62)` on n1b/n3. Compaction ladder adds `(88,384)` and `(82,384)` steps; per-block cap `max_mib=2.10` for n1b/n3 (others 2.15).
  2. **St. Laurentius stairs**: per-riser + top-landing `SandstoneBuffDE` granite nosing strips with 0.015 m overhang, matching 0.13 m top-edge tread strip, and `plinth_dark_de` drip-groove shadow reveal under each nosing.
  3. **Roof plant**: BECKER heavy vents rebuilt (dark louvre collar, r=0.46/0.53 cowl rings, mushroom cap, accent stub, 4 diagonal support struts via `add_wire_segment`); unnamed commercial halls get `RoofBallastDE` pad under plant row, 4 `RoofPaverDE`+`RoofBallastDE` edge trays, and duct-end elbow boxes with dark flange collars.
  4. **Car glazing**: `add_lean_car` adds 2 slanted `VehGlassBlueDE` sky-glint quads per side over the side panes, a `TramGlassSkyDE` belt-line glint strip, and diagonal `VehGlassBlueDE` glints proud of the windscreen and rear hatch.
  5. **Islands / hedges / planters**: `add_forecourt_islands` third tile size `(1.34, 1.08, 0.16)`, relaxed `spot_ok` on n1b/n3, hedge links rewritten with `_link_why` clearance (bounds, perpendicular asphalt shoulder 0.62 m, car dist 2.65 tight, poly margin 1.55), partial-link variants, cross-block seam links via module global `RETAIL_ISLANDS_BY_PK` (n1a|n1b x=5975, n2|n3 x=6330), planter-bed-to-bed hedge links; standalone `SandstoneBuffDE` planter beds for n1b (5) and n3 (6), plus new `add_residential_planters` for n4a/n4b/s4a/s4b (s4a 3, s4b 3). Totals: islands 30, hedge links 23, planter beds 17, 122 cars, 2 trams, 9 buses, 1,018 scatter trees.
  6. Docstring/manifest `cycle: 11`; builder ASCII-only (0 non-ASCII bytes, 0 Cyrillic).
- **Audit**: `qa/audit_cycle_11.json` 100% PASS - 16/16 PASS, 0 errors/warnings, road_hits/levitation/wheel_sink/curb_wavy = 0, registration 1,063 entries, global 41,930 entries / 20,620 masks / 0 overlaps / Baunatal 0 overlaps / THA 6/6 / cyrillic false / 0 SOF2 / 0 WebP / 0 Draco / 0 baked trees. Sizes (MiB): n1a 1.775, n1b 2.058 (jq 76/384), n2 2.100 (jq 82/448), n3 2.064 (jq 76/384), n4a 1.901, n4b 1.400, s1a 1.795, s1b 1.337, s2a 1.613, s2b 1.913, s3a 1.510, s3b 2.002, s4a 2.079, s4b 2.052, s5a 1.701, s5b 1.669; total 28.969 MiB, 697,663 verts.
- **Renders**: `renders/cycle_11/` (5 diag + 10 SV + 10 sheets); QA close-ups in scratch `crops_c11/` (12 shots + montages `mont_c11_a/b/c.jpg`).
- **Visual score**: 9.55 / 10 (Cycle 10: 9.5).
