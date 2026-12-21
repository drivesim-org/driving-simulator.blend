# KS-070 — Nordshausen / Klosterkirche — Architecture Notes

## Sector Overview
- **Tier 3**, Kassel district Nordshausen. `bbox_world: [400, 2600, -3500, -2500]` (2.2 km W-E x 1.0 km N-S). Anchor `[1500, -3000]`, anchor_y ~215.4 m.
- **Topography**: western third (x=400..1700) is the steep forested Habichtswald foothill (terrain rises 180 -> 324 m); eastern ~60% is the Nordshausen village basin sitting around 178-212 m, with gentle slopes descending east towards Hallenbad Sued (~176 m).
- **Orientation**: aerial DOP20 top = north (z=-3500), bottom = south (z=-2500), left = west (x=400), right = east (x=2600).
- **Strict rule**: all geometry and masks inside `z <= -2500`, completely clear of Baunatal.

## Hero Landmark: Klosterkirche Nordshausen
- OSM footprint `way/122056896`: oriented rectangle 32.8 m long (E-W, slight tilt yaw ~177 deg; north face normal (-0.117,-0.993)), 9.25 m wide, center (2195.85, -3084.57), ground ~177.9-179.5 m (slopes down to east).
- History/typology (web research): Cistercian nunnery church first recorded ~1257; Romanesque-Fruehgotik. **Wide rectangular West tower (querrechteckiger Westturm)** of beige sandstone ashlar from ~1247 with two-part sound arcades / early-Gothic Plattenmasswerk belfry; 1905 neo-Gothic **Staffelgiebel** (stepped gable) + **Dachreiter** (slender ridge turret) by Hermann Gerhardt. **Single-nave, five-bay Langhaus** (einschiffig, fuenfjochig) of Bruchstein masonry raised to tower height ~1467 with Kreuzrippengewoelbe (cross-rib vaults); **straight east end (gerade abgeschlossener Chor, no separate apse)**.
- Bespoke model plan: stone nave (face keys "0"=north long, "2"=south long, "1"=west, "3"=east) with 5 tall pointed-arch Gothic windows per nave side separated by buttresses, straight east wall with a large 3-lancet Gothic east window, steep slate roof; wide sandstone west tower at the west end (~6.2 x 5.4 m, top ~19.5 m) with corner quoins, louvred paired belfry sound arches on 4 sides, stepped gable (Staffelgiebel) parapets at west/east faces, lantern Dachreiter + octagonal spire + finial, arched west portal with steps. Supported by a small churchyard apron/hedges and OSM bench (2211.93,-3053.71).

## Village Core & Blocks (4 sub-block GLBs, disjoint rectangles)
| Block ID | Rect x0..x1 / z0..z1 | Anchor | Content |
|---|---|---|---|
| `ks070_west_forest_hill` | x 400..1710, z -3500..-2500 | (1050, -3000) | Habichtswald forested hillside: Schwälmer Haus (481.7,-2790.2), Pfadfinder huts (564,-3100), scattered hillside houses along Konrad-Adenauer-Str / Hohefeldstr, dense conifer/oak/linden native trees, few curbs/hedges. |
| `ks070_klosterkirche_core` | x 1710..2240, z -3180..-2500 | (2050, -3000) | Klosterkirche, Ev. Gemeindehaus (2224.5,-3093.5), Buergerhaus Nordshausen (1993,-3050), Freiwillige Feuerwehr (1986,-3032), Nordshausen Linde hero linden (1962.2,-3020.45), village shops (Meyers Cafe 1931,-3041; Knittel & Knittel 1994,-3055; Gabriels Boddel Shop 1916,-3206; Friseurteam Schlett 2185,-3226; Naturkost Quer Beet 2211,-3226), zebra crossing (1972.8,-3047), bus stops Linde + Klosterkirche + Buellchenweg. |
| `ks070_south_gaenseweide` | x 1710..2240, z -3500..-3180 | (1980, -3340) | Residential south: Gaenseweide, Dornlaenderweg, Obere Bornwiesenstrasse, Blumen Geidies (1669,-3208), Perfect Archery (2077,-3327), Heilpraxis (2074,-3491), bus stops Dornlaenderweg + Obere Bornwiesenstrasse. |
| `ks070_east_hallenbad` | x 2240..2600, z -3500..-2500 | (2420, -3000) | East sports/leisure: Hallenbad Sued (2585.7,-2939.9, 1987 m2), TSV 1891 Kassel (2541,-2578), Tennisverein (2555,-3487), Pflanzenhof Nordshausen (2599,-3401), Aenderungsschneiderei (2435,-3392), Klosterwiese + Korbacher Strasse east. |

## Material & Style Palette (Kassel village / Nordshausen)
- Walls: `plaster_cream_de` (dominant), `plaster_warm_de`, `plaster_grey_de`, `brick_red_de`, occasional `brick_sand_de`; church tower/nave `stone_wall_de` + custom solid `K070SandstoneTrim` (warm beige sandstone) quoins/cornices; plinths via mapkit default `plinth_dark_de`/`concrete_conc`.
- Roofs: ~62% `roof_clay_de` (red-brown clay tiles, classic Nordshausen village), ~30% `roof_slate_de` (grey slate, incl. church), small sheds/garages `roof_metal_de`, big public/bath/sports halls `flat` + `roof_metal_de`/`roof_slate_de` parapet.
- Windows: `THA7WindowAtlasDE` glass + `WhiteFrameDE` frames/sills via compact 6-tri/facade emitter (25000 tri budget per 2.20 MiB GLB).
- Bespoke solid mats: `K070SandstoneTrim` (0.72,0.62,0.46), `K070GothicLead` (0.16,0.18,0.20), `K070DarkTimber` (0.22,0.15,0.10), `K070ShopGreen` (0.10,0.32,0.18), `K070ShopRed` (0.48,0.10,0.08), `K070ShopBlue` (0.08,0.18,0.42), `K070ShopWarm` (0.72,0.50,0.12).

## Streetscape / Props
- Curbs: `add_curb_ribbon(style="granite_de", curb_h=0.12, width=0.18, skirt_depth=0.30)` along quiet residential streets within each block (avoids footway/path/steps; asphalt-guarded).
- Crosswalk: zebra at (1972.81,-3046.9) across Korbacher Strasse.
- Bus stops (NVV pylons + glass shelters where clear): Klosterkirche (2293.8,-3154.6), Nordshausen Linde (1990.1,-3071.9), Buellchenweg (1768,-3116.5), Dornlaenderweg (1653.4,-3278.7), Obere Bornwiesenstrasse (2172.5,-3235.9).
- Benches at OSM bench nodes; planters, bollards, Deutsche Post box, glass recycling bank near village centre/Linde; StVO signs (Z205 zebra, Z274-30, Z350); LED lamp rows along main streets.
- Trimmed hedges (`privet_trimmed`, alphaMode MASK `BotanicalLeafMaskDE`) along garden frontages in all blocks; native `tree_*_lod1.glb` trees (linden/oak/birch/conifer/pine) via `sc.add_tree`, >= 10 m spacing, concentrated on hillside/creeklines/parks (never baked).

## Ground-Truth Data Facts
- 779 matched buildings (179 LoD2 real heights 1.2-14.8 m; 600 OSM-only mostly default 10.65 m -> re-estimated: garages/huts 3.2 m, houses 7.5-8.5 m, apartments 11 m). Only 1 building > 900 m2 (Hallenbad Sued 1987 m2).
- GT building types: yes 486, house 41, detached 14, garage/garages 40, semidetached 10, apartments 9, school 5, residential 4, public 2, kindergarten 2, hut 2, church 1, fire_station 1.
- Triangle budget: ~70 B/tri + ~0.35 MiB textures -> <= 2.20 MiB/GLB. Per-block tri cap ~24,000; buildings selected by priority (all LoD2/named -> largest OSM area -> close-to-church), compact windows only for area >= 45 m2.

## Cycle 1 As-Built Summary (actual rects & counts)
- Final 4 disjoint sub-block rectangles (cover full bbox):
  - `ks070_west_forest_hill`: x 400..1550, z -3500..-2500 — 33 blds, 124 trees, 1.795 MiB.
  - `ks070_klosterkirche_core`: x 1550..2300, z -3150..-2500 — 42 blds (incl. bespoke Klosterkirche + tower), 59 trees, 1.818 MiB.
  - `ks070_south_gaenseweide`: x 1550..2300, z -3500..-3150 — 49 blds, 51 trees, 2.139 MiB.
  - `ks070_east_hallenbad`: x 2300..2600, z -3500..-2500 — 63 blds, 57 trees, 1.879 MiB.
- Total registered entries 295 (4 GLBs + 291 native trees). Audit 100% PASS, Cycle 1 score 5.8.
- West tower geometry: wide (8.0 m) false transept tower straddling nave west wall (5.8 m deep), top ~14.4 m above plinth + 3.1 m Staffelgiebel/saddle roof + 2.7 m Dachreiter + 5 m octagonal spire; aligned to `_ensure_ccw` west face frame.

## Cycle 2 As-Built Summary (7 disjoint sub-block GLBs, 100% PASS)
- Final 7 disjoint sub-block rectangles cover `[400, 2600] x [-3500, -2500]` with zero overlap:
  - `ks070_west_forest_hill`: x 400..1550, z -3500..-2500 — 35 blds (Schwaelmer Haus Fachwerk, Pfadfinder huts), 300 native trees (44% conifer / 28% oak / 18% linden / 10% birch), 8 sidewalk/curb runs, 2 parking spots (2 vehicles), 3 NVV pylons + 1 shelter, 9 lamps — 1.982 MiB.
  - `ks070_northwest_village`: x 1550..1930, z -3150..-2500 — 96 lean shells, 72 native trees, 9 sidewalk/curb runs, 1 marked bay (2 vehicles), 1 NVV pylon + 1 shelter, 10 lamps — 1.830 MiB. Anchor (1740, -2825).
  - `ks070_klosterkirche_core`: x 1930..2300, z -3150..-2500 — HERO Klosterkirche (deep Gothic lancets, 4 clocks, Staffelgiebel, Dachreiter, timber portal + lantern), churchyard stone wall/gate piers/iron gates/paved walks/22 gravestones/2 notice boards, Feuerwehr (3 red framed GarageDoorSteelDE bays + sign + apron), Buergerhaus/Gemeindehaus, Linde hero linden + Linde bus stop pair + shelter, 7 shop signs (Apotheke/Meyers/La Piazza/Knittel/Buergerhaus/Gemeindehaus...), zebra crossing, 115 other lean shells (116 total), 70 trees, 13 sidewalk/curb runs, 11 lamps — 1.926 MiB. Anchor (2115, -2825).
  - `ks070_southwest_gaenseweide`: x 1550..1930, z -3500..-3150 — 140 lean shells, Gabriels Boddel Shop + Blumen Geidies shopfronts, Dornlaenderweg & Buehlchenweg(S) bus stops + shelter, 1 marked bay (2 vehicles), 74 trees, 12 sidewalk/curb runs, 9 lamps — 1.847 MiB. Anchor (1740, -3325).
  - `ks070_southeast_korbacher`: x 1930..2300, z -3500..-3150 — 141 lean shells, KLOSTERKIRCHE BUS STOP (pylons 2290.23,-3150.9 & 2297.28,-3158.21 + 2-bay shelter 2278,-3154), Obere Bornwiesenstrasse pylon pair, Perfect Archery, Friseurteam Schlett, Naturkost Quer Beet, Gutes vom Land, Heilpraxis, 2 marked bays (6 vehicles), 74 trees, 13 sidewalk/curb runs, 12 lamps — 2.145 MiB. Anchor (2115, -3325).
  - `ks070_east_hallenbad`: x 2300..2600, z -3150..-2500 — HERO Hallenbad Sued (blue glass curtain band, ribbon glazing, glazed entrance + HALLENBAD SUED sign, cantilevered canopy on 3 columns, 2 roof skylight strips, 3 rooftop HVAC units), TSV 1891 Kassel, schools/kita, 3 marked parking bays (6 vehicles), Hallenbad Sued bus stop + shelter, 62 trees, 11 sidewalk/curb runs, 11 lamps — 2.013 MiB. Anchor (2450, -2825).
  - `ks070_east_south`: x 2300..2600, z -3500..-3150 — 92 lean shells (Tennisverein, Pflanzenhof Nordshausen, Aenderungsschneiderei, 3 shop signs), 6 vehicles across bays/spots, 66 trees, 10 sidewalk/curb runs, 9 lamps — 1.903 MiB. Anchor (2450, -3325).
- Total: 650 buildings + 1 Klosterkirche + 1 Hallenbad Sued = **650 built standard + 2 bespoke = 650+ (691 building collision boxes incl. 2 bespoke)**, 718 native trees, 725 registered entries, 22 shop sign materials, 76 sidewalk/curb runs, 24 vehicles, 13 NVV pylons, 6 bus shelters, 71 lamps, 11 benches, 24 planters, 10 bollards, 3 post boxes.
- Lean shell implementation (`build_shell`): 1 `fp` true OSM/LoD2 polygon -> 1 quad per edge buried to `gmin-1.35`, OBB-fitted gable (2 slopes + 2 gable tris) / hip (4 slope tris) / flat (deck fan) roof, chimney on ~1/3 + all tier-2, OBB collision box. Pass 2 (`emit_lean_window`, `emit_lean_door`) budgeted per GLB so every block fits <= 2.20 MiB after GLB compaction.
- Curb/sidewalk pipeline: `street_runs_in_rect` clips OSM streets to rect, subdivides to <= 22 m chunks, offsets 3.0..6.2 m, pre-validates clearance from GM_ASPHALT/buildings, densifies to 1 m stations, pre-checks `smooth_road_edge_y` recursion and `_check_new_curbs` exact audit-equivalent 1 m-bin centroid step (<= 0.024 m) / curvature (<= 0.046), then commits `scene.add_sidewalk` transactionally.
- Physics: `finalize_clean_physics` prunes rare asphalt-grazing faces, drops floating stray components while exempting facade attachments (`_FACADE_EXEMPT`) and grounded leaf clusters (`botanicalleaf/foliage/leafmask`), trims collision boxes.
- Material palette additions: solid-color zero-byte mats (`K070WhiteFrame`, `K070PlinthDark`, `K070DoorTimber`, `K070Chimney`, `K070WallWarm/Grey/Ochre/Sage/Rose/SlateBlue`, `K070FachwerkCream`, `K070BrickRed`, `K070Awn*`, `K070SteelGrey`, `K070GraveStone/Dark`, `K070ClockFace/GoldDial`, `K070GateIron`, `K070LanternWarm`, `K070RoofEdge`) + existing THA7/Spandrel/GarageDoor/StVO/ShopSign/leaf-mask materials.
- Deterministic seeds per block (`seed` 70070..70076 + 71) for trees/hedges.

## Cycle 3 Additions (score 8.3)
- **Building detail**: 1,587 recessed window reveals w/ stone sills & lintels (124 blds), 22 stacked balconies, 170 pitched-roof dormers, 3 PBR roof variants (`K070RoofAgedClay`, `K070RoofTerracotta`, `K070RoofWeatheredSlate`), downspouts/hoppers, eave cornice bands, gable attic windows, deterministic per-building style hash; 26 seam-stitched continuation shells for boundary-straddling buildings; dedupe of duplicate GT rows in N2/EN/ES (net 661 building shells incl. 2 bespoke heroes).
- **Streetscape**: 98 curb/sidewalk runs (22 new short terrain-following connectors), 15 flush `RM_ZebraWhiteDE` crosswalks (57 bars across all 7 blocks).
- **Transit & lot**: 6 enriched NVV burgundy/glass shelters (`add_baunatal_bus_shelter`, curved roof + vitrine + bench + bin), 6 double-sided timetable boards (`FurnDE_NVV_Timetable`), 6 waste bins, lean slatted benches; Hallenbad Sued lot expanded to 7 striped bays / 14 flush parked cars + 4 U-hoop bike racks + parking meter + 2 info totems (`HALLENBAD SUED`, `SCHWIMMHALLE`) + 2 urban bollards; lean car wheel-sink clamp fixes N1 slope.
- **QA**: 3 new hero close-up diagnostics (`diag_klosterkirche`, `diag_hallenbad`, `diag_schwaelmer_haus`) rendered in real C++ EGL engine; audit 100% PASS (0 errors; 725 registered entries, 7 GLBs 2.032–2.198 MiB, road_hits=0, lev=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, baunatal=0, sacred_THA=6/6).

## Cycle 4 Additions (score 8.9)
- **Klosterkirche**: warm weathered Hessian sandstone `stone_wall_de` (0.64,0.57,0.47, rough 0.91, nor 0.88), `K070SandstoneDamp`/`K070SandstoneMoss` plinth & buttress weathering on all tower/nave faces; triple-lancet Gothic tracery (mullions, pointed sub-arches, quatrefoil oculus + lead infill, layered drip sill); portal third outer archivolt order + engaged jamb colonnettes; 3 extra paved churchyard walks; darker/mossier grave palette, 22 graves with sculpted iron crosses (plinth + finial, cross relief).
- **Hallenbad Sued**: 3 kerbed planted lot islands (`emit_planted_island`, granite `K070LotEdging` + recessed lawn/soil + `Baumscheibe` tree pits), alpha-MASK shrub clusters (`emit_lot_shrub_cluster`), 3 native linden trees, 3 lot lamps, 2 extra perpendicular 2-bay lot strips -> 18 lot cars (EN block 23 vehicles); pale sandstone stringcourses + dark reveal + white-framed mullioned upper window ribbons + clerestory strip on all secondary Hallenbad faces.
- **Parking/traffic**: sector vehicles 25 -> 70 (W8, N1 5, N2 6, S1 6, S2 10, EN 23, ES 12) via 30 validated 1-bay kerbside striped bays + lot bays; lean car emitter wheel geometry shares ring vertices.
- **Streetscape**: `emit_zebra_curb_ramp` dropped-kerb concrete ramp aprons (`K070SlabRampDE`) + flush yellow tactile pads (`K070TactileYellow`) at all 15 zebras (30 ramps); junction connector ribbons 18 -> 33 (110 total curb/sidewalk runs); 14 roadside flower beds (`emit_flower_bed`: soil bed + kerb edging + cushion clumps + leaf cards).
- **Roofs & headroom**: world-meter UVs (`uv_m=2.0`, U along eave / V up slope) on all gable/hip slopes and stone gables; dropped unused roof-variant specs + remapped low-count PBR mats (`granite_de`, `plaster_warm_de`, `concrete_conc`, `brick_sand_de`, `brick_red_de`, `WhiteStripeDE`); dormer width/depth variation (`emit_gable_dormer(dw, dd)`, 157 dormers); balconies expanded to 24; GLBs now 1.911–2.179 MiB (W 1.911 MiB, -287 KiB).
- **QA**: 6 diag cameras incl. `diag_hallenbad_islands`, `diag_kerbside_n2`, `diag_zebra_ramp_n1`; all 21 shots rendered in real C++ EGL engine + 10 comparison sheets; audit 100% PASS (0 errors; 725 entries; road_hits=0/lev=0/wheel_sink=0/curb_wavy=0; mask_overlaps=0; baunatal=0; sacred_THA=6/6).
