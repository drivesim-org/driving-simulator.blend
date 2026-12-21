# KS-053 — Universität Nord / Nord-Holland (Tier 2, Nord-Holland)

## Spatial Context
- `bbox_world`: `[6700, 7450, -8600, -8060]`, `anchor_xz`: `[7075, -8330]`, terrain 144.7–177.9 m (anchor 147.96 m).
- Neighbors: KS-025 (south, Universität Kassel / Holländischer Platz), KS-054 (east), KS-055, KS-058, KS-059.
- Supersedes: `['kassel_north_uni_hollaendischer_platz']` (old 2.69 MiB monolithic GLB).
- Ground truth: 321 matched LoD2+OSM buildings (180 LoD2, 27,137 m²), 170 FSB roads, 70 junctions, 3 FSB stops (Halitplatz at 6831,-8320), 2 tram rails along Holländische Strasse / Halitplatz, 258 OSM streets, 19 shops, 48 benches, 21 crossings.

## Visual Reference Analysis (`aerial_dop20.jpg` + `commons_02/03/05/08.jpg`)
- **West flank — Holländische Strasse / Halitplatz / Nord-Holland**: Dense 4–5 story Gründerzeit / post-war residential & Händler blocks lining the primary N–S corridor along Holländische Strasse and Halitplatz (x 6760–6900). Red/sandstone plaster with gabled/hipped roofs, ground-floor shops (Kiosk 22, Blumenhaus Carle, Tipico, Claus, Bistrorante K1 / Flip Out). **Auferstehungskirche** (`6716,-8222`, 1126 m²) is a landmark church with steep gable roof and tower; **Internat des BBW Nordhessen** (`6896,-8144`); **Philipp-Scheidemann-Haus** (`6917,-8296` & `6888,-8329`, public hall).
- **Central corridor — Möncheberg / Campus West / ASL**: Dense residential fabric interwoven with University of Kassel art/architecture ASL buildings: **ASL 3 Fachwerkhaus** (`7127,-8198`), **ASL 5 Torhaus A** (`7117,-8086`), **ASL 6 Torhaus B** (`7122,-8125`), **ASL 7 HaFeKa** (`7121,-8159`), **Auto Stegmann** (`6957,-8211`), school complex at (`7003,-8343`, 7553 m², 16.3 m), and tall 20–23 m apartment slabs (`6955,-8453`, 2518 m², 21.5 m; `6824,-8472`, 23.0 m).
- **East Campus Core — Uni Nord / Studierendenhaus / Science Park**: Modern university campus on lower terrain (~148 m) east of Gottschalkstrasse: **Studierendenhaus** (Studihaus, `7221,-8123`, 13.2 m) — red-brick/glass modern hub seen in `commons_05.jpg` and `commons_08.jpg` with warm brick/timber cladding and large glazed curtain walls; **Science Park Kassel** (`7199,-8173`, 3141 m², 7.0 m flat roof); **ASL 1 Architektur Stadtplanung** (`7160,-8110`, 1112 m², 16.3 m); **ASL 2 Kolben-Seeger** (`7152,-8201`, 16.3 m gabled); **ASL 4 Produktionshalle** (`7144,-8072`, 1061 m² gabled); **ZUB** (`7166,-8188`, 13.2 m); residential apartments along Gottschalkstrasse/Mittelring (`7153,-8257` 22.5 m).
- **Far East — Klinikum / Philipp-Scheidemann / Pathologie**: Rising steeply to 170–176 m elevation (`7340–7450`), hospital campus with **Innere Medizin** (`7385,-8409`, 22.5 m brick flat), **Zentrale Notaufnahme** (`7408,-8476`, 4571 m² flat), **Radiologie I** (`7419,-8432`), **Onkologie IV** (`7326,-8412`), **Klinikkapelle** (`7352,-8490`), **Apotheke/Zentrallager** (`7332,-8338`, 4424 m²), **Pathologie** (`7380,-8153`), **Akademie für Bildung** (`7355,-8518`).

## Cycle 1 Sub-Block Architecture (5 GLBs <= 2.20 MiB each)
Spatial partition covering all 321 matched buildings with 0 overlaps:
1. `ks053_nord_holland_nw.glb` — NW quadrant (`x < 6940, z < -8330`, 80/85 bldgs, 12,608 m²): Halitplatz transit stop (NVV pylon, glass shelter, benches, StVO signs), Holländische Strasse / Möncheberg blocks, Kassel Solidarisch, Claus, Bistrorante K1, Blumenhaus Carle, Kiosk 22, hedges, trees.
2. `ks053_nord_holland_sw.glb` — SW quadrant (`x < 6940, z >= -8330`, 47/52 bldgs, 13,214 m²): Auferstehungskirche (gable church + bespoke 22.5m bell tower with copper patina hip spire), Internat BBW Nordhessen, Philipp-Scheidemann-Haus, K&T Gebäudemanagement, benches, planters, hedges, trees.
3. `ks053_mitte_moencheberg.glb` — North-central (`6940 <= x < 7135, z < -8330`, 23/39 bldgs, 16,381 m²): large school complex (`7003,-8343`, 7553 m² flat-roof academic block), tall 21.5 m residential slab (`6955,-8453`), industrial/service hall (`7067,-8396`), benches, hedges, trees.
4. `ks053_campus_south_asl.glb` — South-central (`6940 <= x < 7135, z >= -8330`, 78/80 bldgs, 15,435 m²): Auto Stegmann, ASL 3 Fachwerkhaus, ASL 5 Torhaus A, ASL 6 Torhaus B, ASL 7 HaFeKa, dense Möncheberg / Gottschalk residential blocks, benches, hedges, trees.
5. `ks053_uni_klinikum_east.glb` — East (`x >= 7135`, 61/65 bldgs, 35,516 m²): University Nord Campus (Studihaus bespoke red-brick hub + entrance canopy/sign, Science Park Kassel glass atrium + sign, ASL 1 Architektur flat-roof slab, ASL 2 Kolben-Seeger, ASL 4 Produktionshalle, ZUB) + Klinikum campus (Innere Medizin 22.5 m brick, Zentrale Notaufnahme + grounded emergency canopy/sign, Radiologie I, Onkologie IV, Pathologie, Apotheke/Zentrallager, Klinikkapelle), campus plaza pavers, benches, hedges, trees.

## Cycle 1 Finisher Resolution Notes
- FSB tile set updated to the full 3x3 sector tile grid `[(413..415, 382..384)]` and MapScene ROI radius expanded (`ks053_uni_klinikum_east` 520 m, `ks053_nord_holland_sw` 280 m) to eliminate 52 `road_hits` caused by ROI truncation on the eastern Klinikum slopes.
- All signage (`studihaus`, `sciencepark`, `notaufnahme`) fused to grounded vertical supports to achieve 0 levitation components.
- All 5 GLBs passed Hard-Gate Audit (exit code 0): 2.033–2.192 MiB each, road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, 70 registered entries (5 GLBs + 65 native trees).

## Key Architectural Decisions
- All 321 matched LoD2+OSM buildings built via `kbk.add_lod2_building` with hand-tuned material/roof overrides for named institutions (brick for Klinikum halls & Studihaus, flat modern concrete/plaster for university departments & hospital pavilions, gable tile/slate for historical Nord-Holland residential & churches).
- Bespoke hero additions via `scene.mesh` / `MapScene`: Auferstehungskirche tower & steeple, Studierendenhaus red-brick glazed front pavilion, Halitplatz NVV stop pylon + glass shelter, campus pedestrian plaza & plaza pavers.
- Street furniture: German park benches (`furniture_de.add_german_park_bench`), NVV stop pylons, StVO bollards, hex concrete planters, native `tree_*_lod1.glb` trees, trimmed privet hedges (`alphaMode=MASK`), granite curbs (`guard_asphalt=True`), zebra crosswalks.
- Strictly separate GLB per spatial block (5 GLBs <= 2.20 MiB each), zero mask overlap via `kbk.register_sector_scenes(..., supersedes=['kassel_north_uni_hollaendischer_platz'])`.


## Cycle 2 Architecture & Streetscape Additions
- **Infrastructure**: Smooth granite Hochbordstein curbs + segmented paver sidewalks (`add_sidewalk`, `guard_asphalt=True`, densified 0.9 m stations, verified through curvature/step safety gate) across all 5 blocks; 30 RM_ZebraStripeDE crosswalks oriented automatically across live asphalt spans; Hollaendische Strasse `RM_TramRailSteelDE` flush rail strips + galvanized catenary masts (concrete footings, cantilever arms, stay braces) + `WireDarkDE` overhead contact wires on NW/SW blocks.
- **Hero landmarks**:
  - `Studihaus` (east): full-height glazed curtain-wall hubs on major facade edges (dark frame surround + THA7WindowAtlasDE grid), timber slat eave band + alu overhang, west entrance timber-soffit canopy with dark timber beams and grounded alu columns, wide granite entry steps descending into slope, STUDIERENDENHAUS fascia sign anchored above canopy.
  - `Science Park Kassel` (east): ribbed glazed sawtooth atrium (11 teeth, alu ribs/frames, spandrel gables) inside roof polygon, 5 roof-top HVAC units verified inside polygon, grounded west monolith sign with concrete plinth and steel posts.
  - `Auferstehungskirche`: gold cross anchored atop copper hip spire.
  - Klinikum rooftops: glazed stair-tower penthouse on Innere Medizin + mechanical boxes on major hospital halls.
- **Gruenderzeit facade relief**: on historic plaster/brick 3-5 story perimeter blocks: eave crown cornices with soffit, floor stringcourses, corner pilasters, taller Altbau window proportions, gabled roof dormers with framed windows, lean ~20-tri shopfronts with OSM-matched shop names and 3-color fabric awnings, lean granite entry portals with canopies/steps.
- **Budget control**: gentle protected Decimate (`protect_dec` vertex group keeps curbs, sidewalks, tram rails, crosswalks, and hero geometry intact) trims dense block meshes to ~21.4k tris; GLB compaction runs at jq 74–80 / 320–384 px textures.
- **Registered entries**: 257 (5 GLBs + 252 native `tree_*_lod1.glb` trees), 0 mask overlaps, 0 road hits, 0 levitation, 0 wheel sink, 0 curb wavy, 6/6 sacred THA intact.
