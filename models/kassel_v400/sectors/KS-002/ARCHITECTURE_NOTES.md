# KS-002 — Scheidemannplatz / Treppenstraße / Lutherplatz (Tier 1 Hero, Mitte)

## 1. Ground-Truth Geometry & Terrain (live `.fsb` + LoD2 + DOP20 + OSM)
- **BBox world**: `[6180, 6500, -7280, -6910]` (320 m E-W x 370 m N-S), `anchor_xz = (6312, -7118)`, `anchor_y = 180.24 m`.
- **Relief**: `166.92 m .. 187.38 m` (20.46 m total). Strong eastward/north-eastward downhill grade along **Treppenstraße** from Scheidemannplatz `(6374, -7093, h=179.5 m)` down to Obere Königsstraße `(6502, -6965, h=169.3 m)` — an iconic ~10 m terraced drop over ~179 m.
- **Roads / corridors**:
  - Ständeplatz diagonal residential corridor `(6181.5,-6938.2) -> (6276.2,-7029.9) -> (6332.0,-7098.9)` with tram median and `GM_VERGE` promenade.
  - Scheidemannplatz / Rudolf-Schwander-Straße / Kurfürstenstraße junction around `(6312,-7118)` with tram track loop (`tram_rails` 18 pieces).
  - Treppenstraße pedestrian/steps corridor along fitted axis `mean=(6427.9,-7039.3), axis=(0.7077,0.7066)` from `s=-75` to `s=+104` — strictly `GM_PAVING` (0 `GM_ASPHALT` within `|w|<=8.5`).
- **Transit stops**: `Scheidemannplatz` stop with 4 poles and 2 diagonal platform polygons `(6248,-7037)->(6320,-7106)` & `(6255,-7030)->(6326,-7099)`.
- **Traffic signs**: 42 FSB signs (`205`, `306`, `201-50`, `267`).

## 2. Building Inventory (Hesse INSPIRE LoD2 + OSM attributes)
- **99 cleaned LoD2 buildings** (`area >= 60 m2`, `h >= 2.5 m`) plus **30 uncovered OSM buildings** (Treppenstraße Kammbauten, Jugendamt, Königs-Galerie, Theaterstraße/Wolfsschlucht blocks).
- **Key landmarks**:
  - **Ständehaus / Ständeplatz 6-10** `(6204.0,-7052.6)`, h=23.6 m (`z=181.0..204.6`): bespoke Neo-Renaissance hero — warm plaster + sandstone plinth, corner pilasters, string courses, 4-column central portico with pediment & `STAENDEHAUS` plaque, piano-nobile pedimented windows, custom two-stage slate mansard roof, 5 dormers, chimneys.
  - **Raiffeisenhaus / Ständeplatz 1-3 (Kasseler Bank)** `(6330.3,-7054.7)`, h=29.4 m, footprint ~574 m² (OSM `xaVO`): bespoke 1953 post-war modern hero — sage-green cladding (`RaiffeisenGreenDE`), glazed ground-floor shopfronts with `KASSELER BANK` / `RAIFFEISENHAUS` signs, 7 office floors of high-portrait windows with pale concrete vertical piers, continuous top staff-floor ribbon window band, overhanging flat roof slab, rooftop penthouses/HVAC, granite forecourt plaza with bollards & bench.
  - **Jugendamt / Scheidemannplatz 1** `(6381.3,-7109.9)`, 10 stories, h=31.8 m (`way/117759125`): bespoke modern high-rise with light stone base, `JUGENDAMT` shopfront, continuous ribbon window bands on all 4 faces, rooftop elevator penthouse.
  - **Lutherkirche** `(6412.0,-7240.5)`, hw=4.5 m, ~53 m tall: red-brick + sandstone Neo-Gothic tower with 4 stepped corner buttresses + pinnacles, 3 tiers of deep pointed sandstone-framed lancets, South & West pointed portals, 4 clock faces, paired louvered belfry lancets, octagonal drum, steep slate spire and golden cross; preserved stepped red-brick ruin wall fragment with pointed sandstone arch at `(6428,-7274.5)`, octagonal modern concrete chapel at `(6463,-7271)`; Lutherplatz landscaped with granite plaza patches, green lawn, benches, hedges.
  - **Treppenstraße 2, 4, 5, 9, 10, 12-14 + Kammbauten** (OSM polygons): 1950s post-war modernist strip buildings lining both sides of Treppenstraße, plus **Königs-Galerie** `(6475,-6930)` clipped to bbox.
  - **NW Kurfürstenstraße / IHK district** `(6285,-7200)` and **SW Theaterstraße / Kölnische Straße** `(6295,-6975)`: dense mid-rise perimeter blocks with DOP20-informed roof variety.

## 3. Real Street Photo Findings (`refs/street_refs/commons_01..10.jpg`)
- `commons_01/02` (Kurfürstenstraße 1 & 2): post-war commercial facades with light stone base bands, ground-floor glazed shopfronts, ribbon windows, flat roofs.
- `commons_03/07/10` (Scheidemannplatz tram hub): raised light-paver platforms with yellow tactile edges, dark steel KVG glass shelters, embedded rails, catenary masts/wires, dense commercial blocks.
- `commons_05` (Treppenstraße): 1953 pedestrian staircase boulevard with quantized granite flights, warm terrazzo landings, granite planter troughs with botanical shrubs, metal handrails, cantilevered shop canopies, slim 4-5 story modernist Kammbauten with ribbon windows and colorful shopfronts.
- `commons_08` (Ständeplatz 1-3 / Raiffeisenhaus): 1953 post-war modern office building with pale sage-green cladding, vertical pier rhythm, glazed ground floor, continuous top staff ribbon band, overhanging flat roof.
- `commons_04/09`: mid-rise residential/commercial blocks with pitched clay/slate roofs and street trees.

## 4. Sub-block Split (6 GLBs <= 3.45 MiB each, strictly disjoint masks, 0 seam splits on hero buildings)
1. `ks002_staendehaus_west.glb` — mask `[6184,6240] x [-7277,-6913]` (anchor `6214,-7085`): Ständehaus hero + 17 LoD2 buildings + Ständeplatz promenade ribbon, benches, lamps, bollards, hedge.
2. `ks002_nw_kurfuersten.glb` — mask `[6242,6331] x [-7277,-7122]` (anchor `6285,-7200`): 14 NW LoD2 buildings + sidewalk, lamps, benches, StVO signs, hedge.
3. `ks002_scheidemannplatz_hub.glb` — masks `[6242,6331]x[-7122,-7112]` + `[6242,6361]x[-7112,-7028]` (anchor `6298,-7068`): Raiffeisenhaus hero + 7 LoD2 + 1 OSM extra + 2 raised tram platforms, 5 KVG glass shelters, 8 catenary masts + portal beams + 5 double contact/messenger wire runs, embedded rails, StVO signs, bollards, benches, planters, post box, NVV pylon, crosswalks, lamps, Raiffeisenhaus forecourt.
4. `ks002_sw_theater.glb` — mask `[6242,6361] x [-7028,-6913]` (anchor `6295,-6975`): 29 SW LoD2 + 1 OSM extra + sidewalk, curbs, lamp rows, benches, StVO signs, parking meter.
5. `ks002_lutherplatz_kirche.glb` — mask `[6332,6497] x [-7277,-7112]` (anchor `6412,-7195`): Lutherkirche tower + ruin wall + modern chapel + Lutherplatz plaza/lawn/benches/hedges + 29 LoD2 + 4 OSM extras + paths, lamps.
6. `ks002_treppenstrasse_steps.glb` — mask `[6362,6497] x [-7112,-6913]` (anchor `6430,-7012`): Treppenstraße 8-flight terraced staircase + terrazzo landings + bronze trim + planter troughs/hedges + handrails + lamps + twin entry sign portals + canopies + 2 LoD2 + 24 OSM extras (all Kammbauten, Jugendamt, Königs-Galerie).

## 5. Native Trees & Registration
- 20 native tree instances (`tree_linden/oak/birch_lod1.glb`) registered with NO masks, minimum separation 9.22 m, all strictly off asphalt and outside building footprints.

## 6. Cycle 2/3 Audit Snapshot & Cycle 4 Watch List
- **Cycle 2 Audit**: 6/6 GLBs PASS (0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy); 26 entries registered; 0 global mask overlaps; sacred THA 6/6.
- **Cycle 3 Upgrades (delivered)**:
  - Treppenstraße: 26 facade-mounted striped awnings, 6 pavement café sets, 3 hex shrub planters, 2 bronze info steles, 3 timber benches, 6 bollards, 150+55 paver apron cells along Kammbauten.
  - Scheidemannplatz hub: brighter `ShelterRoofTrimDE` shelter fascia, white mullions, `KVG` roof headers & ad posters, thicker catenary wires (0.044/0.036 m), 110 paver apron cells, info stele, timber bench, 2 hex planters, glass bank, bollards, 1 parked car.
  - Raiffeisenhaus: rooftop 4-panel solar PV bank, perimeter guardrail, antenna mast, dark-steel/bronze cantilevered entrance canopy.
  - Lutherkirche: tower total raised to ~54.8 m (drum +40.0 m, steep concave 6-stage spire 11.8 m), 4 sandstone spire gablets with slate oculi, 8 spire corner ribs, `LouvreShadowDE` belfry backing + light louver slats.
  - All blocks: terrain-conformed paver aprons, 13 timber benches, 9 hex planters, 6 glass banks, 15 drop-post bollards, 4 parked cars (SW + hub + NW), native trees expanded 20 → 37.
- **Cycle 3 Audit**: 6/6 GLBs PASS (2.339–3.268 MiB); 43 entries (6 GLBs + 37 native trees); 0 global mask overlaps (20,447 masks); Baunatal 0 overlaps; sacred THA 6/6; **score 7.7/10**.
- **Cycle 4 targets**: close residual raw-green terrain gaps around apron cells; brighten `sv_commons_08` ground-floor storefront band & add lamps; add eye-level retail awnings/signs on Kurfürstenstraße corner blocks; verify Lutherkirche gablet/silhouette close-up; add 1–2 more Lutherplatz benches/lamps.
